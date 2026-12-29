"""(2.1.x stage 1, 2026-12-27) Voyce as a Wishes genie: its engine compiled for the RIFT walk's genie contract.

Voyce (github.com/shhimhuntingrabbits/digivoice-voyce f5f3f61, AGPL-3.0-or-later) writes its engine once (vendor/vy_eng.py)
in a small language its compiler (vendor/vy_cc.py, vy_sched.py) turns into SHARC+ code; the sample loops are hand-written
(vendor/vy_asm.py). Vendored unchanged but for vy_eng.py's genie entry (vendor/NOTICE.md). Voice data: VocalSet, CC BY 4.0.

The unit is one span: the shim (`JUMP genie.` is its first instruction, `genie.` returns to the walk), then every compiled
function, then the hand-written ones, all branches in the resolver's near form. Its memory is four areas (reloc.Area, `areas()`):

  0  L1, F_FALLBACK  G (Voyce's globals, with the genie's ready / last / mine), its arrays NOTES PLACES SINGERS FREE, and the
                     compiler's spill words: what runs every sample and every pulse
  1  L2, F_FALLBACK  SHOTS: the sounds played once (64 x 5 words)
  2  DDR, F_NOZERO   the tables and the 16-bit sound (bank16): the genie unpacks them from area 3 after its load, a slice
                     a block, silent until then; read-only afterwards
  3  const           the packed bank (bank16.pack: the tables, Voyce's 4- and 8-bit codes), the lamp's data part

`build(places)` compiles it with each area at PLACES (a dict j -> DM address); at reloc's link windows it is the lamp's link
build, at any other places the build a loader would make. `relocs()` checks the two give the same code but for 32-bit
literals that move with their area, which are then the unit's data relocations.

VOICE (2.1.x stage 2, 2026-12-27): on a wide machine, knob slot 25 is WaveTone's record 238 (TUN1, range 0x400..0x7c00),
so VOICE stays on slot 25 as a choice knob of the six names (CLASSIC SCAT SCATF BASS CHOIR BIG), read by the class-4
description's own rule: k = min(word >> 8, 127), voice = min((k * 6) >> 7, 5). A choice written from the list writes the
middle k of its span (CLASSIC 0..21 -> 10, word 0x0a00; BIG 107..127 -> 117, 0x7500), inside TUN1's range, so a project
saved with TUN1 in that record reads back as a voice and never outside 0..5. Both the genie (vy_eng.voice_of) and the
bench's model (voyce_genie_check.model_of) use this rule.
"""
from __future__ import annotations

import os

import dataclasses
import pathlib
import re

from . import bank16, mix16, ref

FRAME = 0x25C48C                     # the frame copy (dnfw.waverider; Voyce's vy_pc FRAME, the same place on 1.11 and 1.12)
BUFFERS = 0x254A60                   # a pointer a track to its 32-sample buffer (dnfw.rift.walk BUFFERS)
SHOTS_BYTES = 64 * 20
PREFIX = "vy_"
UNP_SLICE = 160                      # samples (24 kHz) a block the unpack decodes: 197 cycles a sample measured, ~1.75 points
UNP_WORDS = 1024                     # table words a block it copies: 32 cycles a word measured, ~1.8 points


@dataclasses.dataclass(frozen=True)
class Built:
    text: str                        # the unit's assembly (branches unresolved)
    places: dict                     # area j -> DM address used
    layout: dict                     # name -> DM address (G, arrays, SPILL, END), SHOTS
    sizes: dict                      # area j -> bytes
    sym: dict                        # the tables' symbols (area 2)
    tables: object                   # vy_tables.Out at this place
    facts: dict
    args: dict


# the RIFT walk's words (dnfw.rift.walk: importing it reads the Machinedrum ROM; the bench checks these are its values)
WALK = dict(T_WORD=0x26FC04, RET_WORD=0x26FC08, FRESH_WORD=0x26FC0C, BLOCKS=0x2DE118)


def _walk_words():
    return WALK


def _env(R, sym: dict, state_end: int, places: dict) -> dict:
    import numpy as np
    w = _walk_words()
    return dict(FR=FRAME, K=R.K, SYM=sym, LN=R.LN, LOUD=R.LOUD, SLEW=R.SLEW, RATS=R.RATS, ms=R.ms, STATE_END=state_end,
                f=np.float32, BUFFERS=BUFFERS, T_WORD=w["T_WORD"], FRESH_WORD=w["FRESH_WORD"], BLOCKS=w["BLOCKS"],
                PK=places[3], DA=places[2], UNP_SLICE=UNP_SLICE, UNP_WORDS=UNP_WORDS)


_BANK: dict = {}


def bank() -> dict:
    """the 16-bit bank (bank16.loaded16), its raw pieces and its pack, made once"""
    if not _BANK:
        b = bank16.loaded16()
        body, facts = bank16.pack(b, bank16.raw_pieces())
        _BANK.update(b16=b, pack=body, facts=facts)
    return _BANK


def _tables(at: int):
    return bank16.tables16(at, bank()["b16"])


def _unit(R, sym: dict, g_at: int, shots_at: int, places: dict):
    import vy_asm as A
    import vy_cc as CC
    eng = ref.VENDOR / "vy_eng.py"
    tmp = CC.Unit(eng, _env(R, {}, 0, places), {})
    out, at = {"G": g_at}, g_at + 4 * tmp.recs["Glob"].words
    out["SHOTS"] = shots_at
    for n, (r, k) in tmp.arrays.items():
        if n != "SHOTS":
            out[n] = at
            at += 4 * k * tmp.recs[r].words
    u = CC.Unit(eng, _env(R, sym, at, places), out)
    glob = {f"G.{nm}": g_at + 4 * w for nm, (w, _t, _k) in u.recs["Glob"].at.items()}
    return u.compile(A.ASM), {**out, **glob}, at


def build(places: dict) -> Built:
    """the unit with area j at PLACES[j] (0: L1 state, 1: L2 shots, 2: DDR tables and sound, 3: the packed bank)"""
    ref.setup()
    import vc_ref as R
    import vy_asm as A
    import vy_cc as CC
    T = _tables(places[2])
    # the spill words' count does not depend on the places: a first pass gives it, then G follows the spill words
    u, _lay, _end = _unit(R, T.sym, places[0], places[1], places)
    spill_words = CC.to_sharc(u, places[0])[1]
    g_at = places[0] + ((4 * spill_words + 63) & ~63)
    u, lay, end = _unit(R, T.sym, g_at, places[1], places)
    fn, spill, facts, done = CC.to_sharc(u, places[0])
    assert spill == spill_words, (spill, spill_words)
    lay = {**lay, "SPILL": places[0], "END": end}
    pad = int(os.environ.get("DNFW_VOYCE_MIXPAD", "0"))       # (bench only) mix16.mix's cost pad, 0 in every build
    hand = dict(vy_mix=mix16.mix(end, pad), vy_env=A.env(), vy_fir=A.fir(), vy_zero=A.zero(), vy_same=A.same(), vy_div=A.div())
    end += 8                                       # vy_mix's two words (vy_link's MISC + 4 x 12, here after the state)
    lay["MIXKEEP"] = end - 8
    head = ["// Voyce as a Wishes genie (dnfw.voyce.genie). GENERATED from vendor/vy_eng.py and vendor/vy_asm.py.",
            "// Voyce: github.com/shhimhuntingrabbits/digivoice-voyce (AGPL-3.0-or-later). Voice data: VocalSet, CC BY 4.0.",
            ".SECTION/PM seg_pmco;", f"{PREFIX}entry:", "CALL genie.;",
            "I12 = DM(%#x);" % _walk_words()["RET_WORD"], "JUMP (M14, I12);     // back to the RIFT walk"]
    lines = head[:]
    for name in ["genie"] + [n for n in fn if n != "genie"]:
        lines += fn[name]
    for v in hand.values():
        lines += v
    text = "\n".join(_tidy(lines))
    sizes = {0: end - places[0], 1: SHOTS_BYTES, 2: 4 * len(T.words) + 2 * len(T.x16), 3: len(bank()["pack"])}
    return Built(text, dict(places), lay, sizes, dict(T.sym), T, facts, {n: d["args"] for n, d in done.items()})


def areas(b: Built) -> list:
    """the lamp's four areas (dnfw.waverider.reloc.Area), as lamps.c places them: the state (L1, zeroed by the loader,
    so boot() zeroes nothing; to L2 when L1 is full), the shots (L2, zeroed; to DDR when full), the sound (DDR,
    F_NOZERO: the unpack writes every byte of it)
    and the packed bank (const: the lamp's data part)"""
    from dnfw.waverider import reloc as R
    return [R.Area(R.A_L1, R.F_FALLBACK, 6, b.sizes[0]), R.Area(R.A_L2, R.F_FALLBACK, 6, b.sizes[1]),
            R.Area(R.A_DDR, R.F_NOZERO, 12, b.sizes[2]), R.Area(R.A_CONST, 0, 2, b.sizes[3], data=bank()["pack"])]


def _tidy(lines: list[str]) -> list[str]:
    """.GLOBAL lines dropped; instructions indented"""
    out = []
    for ln in lines:
        t = ln.split("//", 1)[0].strip()
        if t.upper().startswith(".GLOBAL"):
            continue
        out.append(ln if t.endswith(":") or t.startswith(".") else "      " + ln.strip())
    return out


_LIT = re.compile(r"0x([0-9a-fA-F]+)")
