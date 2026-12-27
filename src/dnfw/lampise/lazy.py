"""(2.1, 2026-12-26) A string's line cleared where it is read, not at the note (docs/design/dsp-load/lampise.md 4, 5).

digikit's adapter clears a module's `state_clear_bytes` at each note-on. For PLUCK that is 16,512 B (4,128 words: a row of
32 words, then a delay line of 4,096 samples), some 6,200 instructions in the note's block (and on a DN2, where the voices
live in L2, it held PLUCK at 4 voices: 16 once it went, 2026-12-26). Read in pluck.s (vendored, its sha256 pinned
below), what a note really needs is less:

- the row: note_on (with _pk_coef) writes words 0 to 19 before any read of them, and nothing reads words 20 to 31;
- the line: note_on fills its last N0 + 1 samples (S = 4095 - N0 .. 4095) before it reads them, and each block of render
  writes the 32 samples at w and reads the 33 at w - N - 1 .. w + 31 - N (mod 4096), N its own block's period. Since the
  note, render has written 0 .. w - 1, so the only samples not yet written by this note are U = [w, S - 1]. A read lands in
  U only when N > N0 + w (the pitch went down, or BRIGHT moved): then the block reads x' = w + 4095 - N and up to 32 after,
  and the samples of U among them must read zero, as the adapter's clear leaves them.

So the note clears nothing, and render, after it has its block's N (at _pk_run, where _pk_coef has run), zeroes the samples
of U its block reads: lo = w + 4095 - N, hi = min(lo + 32, S - 1), when lo <= hi (33 stores at most, none at a steady
pitch). Zeroing a sample of U is always safe: it is either the old note's (stale) or zero already, and render writes it
before it reads it again. Once w + 32 >= S, every sample is this note's: the shim's word "lz" (S) is set to 0 and the hook
stops until the next note. Every read of the module is then of a word this note wrote or zeroed, as with the adapter's
clear: the same floats, bit for bit (scripts/lampise_check.py, with the voice poisoned before its first note).

Each plan is pinned to its source's sha256: a new vendored pluck.s is refused until it is read again.
"""
from __future__ import annotations

import dataclasses
import hashlib


@dataclasses.dataclass(frozen=True)
class LineClear:
    """a ring line read N behind its write pointer, cleared lazily (the module docstring)"""
    sha256: str                     # the module's DSP source this plan was read from
    after: str                      # the label (unprefixed) the hook goes after: the block's N is known there
    line_at: int                    # bytes from the state to the line
    line_words: int                 # the line's samples (a power of two)
    w_word: int                     # the row word holding w (bytes, masked to the line)
    n_word: int                     # the row word holding N (samples)
    note_clear_bytes: int = 0       # what the note path still zeroes (the row needs nothing)


PLANS = {
    "digikit/pluck": LineClear(sha256="825d7c95466e2fe9bcfa7ba9f1fda1cb2e315f2b03a8adf97bc88910a9b106cc",
                               after="_pk_run", line_at=128, line_words=4096, w_word=0, n_word=11),
}


class LazyError(ValueError):
    """a module's source is not the one its plan was read from"""


def plan_of(m) -> LineClear | None:
    """M's plan, checked against its DSP source (None: the adapter's clear, as digikit does)"""
    p = PLANS.get(m.id)
    if p is None:
        return None
    got = hashlib.sha256(b"".join(f.read_bytes() for f in m.dsp)).hexdigest()
    if got != p.sha256:
        raise LazyError(f"{m.id}: its DSP source changed ({got[:12]}), read it again before its line is cleared lazily")
    if m.desc["state_clear_bytes"] != m.desc["state_bytes"]:
        raise LazyError(f"{m.id}: a lazy line needs the whole state cleared at note-on (the plan covers all of it)")
    return p


def hook(p: LineClear, lz_word: int) -> list[str]:
    """the hook's lines, in the module's own syntax (prefixed and made near with it): I3 = the row, as render keeps it.
    LZ_WORD: the shim's word S (the shim sets it after note_on: lz_note), words from the row. Clobbers R0-R2, R4-R7,
    R9-R15, I0 and the flags, which render sets again before it reads them. No `Rn = Rn op Rm` but the shim's own counted
    loop's `R10 = R10 - 1`: selas may write one as a 16-bit short compute that digikit's decoder reads as a Type 2b's
    first parcel (asm.short_adds; 2026-12-26, `R6 = R6 + R9` here)"""
    last = p.line_words - 1
    return [
        "    // lampise lazy line clear (dnfw.lampise.lazy): the samples of this block's reads not yet written by this note",
        f"    R1 = DM({lz_word}, I3);              // S; 0: every sample is this note's",
        "    R1 = PASS R1;",
        "    IF EQ JUMP _lz_done;",
        f"    R0 = DM({p.w_word}, I3);",
        "    R13 = LSHIFT R0 BY -2;                // w (samples)",
        f"    R2 = DM({p.n_word}, I3);               // N of this block",
        f"    R4 = {last};",
        "    R11 = R4 + R13;",
        "    R12 = R11 - R2;                       // lo = w + last - N: x', the block's first read",
        "    R5 = 32;",
        "    R14 = R12 + R5;                       // lo + 32: its last",
        "    R9 = 1;",
        "    R7 = R1 - R9;                         // S - 1: U's last sample",
        "    R15 = MIN(R14, R7);                   // hi",
        "    R6 = R15 - R12;",
        "    IF LT JUMP _lz_end;                   // no read in U",
        "    R10 = R6 + R9;                        // hi - lo + 1 samples",
        "    R4 = LSHIFT R12 BY 2;",
        "    R7 = I3;",
        "    R11 = R4 + R7;",
        f"    R7 = {p.line_at};",
        "    R4 = R11 + R7;",
        "    I0 = R4;                              // the line's sample lo",
        "    R4 = 0;",
        "_lz_zero:",
        "    DM(I0, M6) = R4;",
        "    R10 = R10 - 1;",
        "    IF NE JUMP _lz_zero;",
        "_lz_end:",
        "    R0 = R13 + R5;                        // w + 32",
        "    COMP(R0, R1);",
        "    IF LT JUMP _lz_done;",
        "    R1 = 0;",
        f"    DM({lz_word}, I3) = R1;              // this block writes U's last sample: no more",
        "_lz_done:",
    ]


def insert(text: str, p: LineClear, lz_word: int) -> str:
    """TEXT (the module's, labels split, not yet prefixed) with the hook after P.after's label line"""
    lines = text.split("\n")
    at = [k for k, ln in enumerate(lines) if ln.split("//", 1)[0].strip() == f"{p.after}:"]
    if len(at) != 1:
        raise LazyError(f"the label {p.after} is defined {len(at)} times: the hook needs it once")
    return "\n".join(lines[:at[0] + 1] + hook(p, lz_word) + lines[at[0] + 1:])


def lz_note(p: LineClear, lz_off: int) -> list[str]:
    """the shim's lines after note_on returns (R4 = the voice): S = last - N0 into its word LZ_OFF (bytes from the voice).
    Clobbers R12, R13, I0"""
    return ["      I0 = R4;",
            f"      R12 = DM({p.n_word}, I0);              // N0: the period note_on filled", f"      R13 = {p.line_words - 1};",
            "      R13 = R13 - R12;", f"      R12 = {lz_off};", "      R12 = R12 + R4;", "      I0 = R12;",
            "      DM(0, I0) = R13;                      // S: the first sample note_on wrote (lazy.py)"]
