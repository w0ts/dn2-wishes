# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2 with one of Elektron's six filters (2026-11-26, the User: "the same as filter 1, plus OFF"): stock's own
setup and render functions run a second time on the voice slot, on a state of FILTER 2's own (worktrees/f2stock-study/
REPORT.md, read in section 7 = 1.11's, sha256 336e340a...).

What stock does for a slot's filter 1 (the chain 0x1c8ef1, read 2026-11-26):
  - its filter envelope stepped (0xb809cb), which returns ENVO = 2 (ENV - 0.5) x (-level);
  - the cutoff law 0x1c9158..0x1c919f: a = note - 48; x = a / 12 (one Newton step: x = a k, r = (x 12 - a) k, x - r,
    k = 1/12); cut = clamp(ENVO + FREQ + KEY.T x 0.0826 x, 0, 1);
  - the type's setup arm (jump table 0x8052dba4), its setup function on the type's state, then, when the slot's type
    changed, its reset function;
  - later, per type, the render function (jump table 0x8052dbc0) in place on the slot's 32 floats.
The record floats (dnfw.waverider.frame.RECORD_FIELDS) are the ColdFire's 16-bit words scaled as the unpack does it:
FREQ, RESO, ENV value / 32768 (exact), TYPE / Q / LPF value x 0x38010204 (1/32512), KEY.T value / 25600 (one Newton
step, as 0x1c2b56..0x1c2b73).

FILTER 2 makes the same floats from its 7-bit knobs (k << 8; FREQ its 15-bit word), its envelope's level (design.ELVL,
stock's law bit for bit: the f2env step), the same law, the same arm, the same functions, on its own state in DDR
(design.STOCK_DDR): initialised by the type's own init as stock's boot does it when the slot takes the type (a comb:
the init without its ring clear: the rings are zero from the DSP image's load, as stock's boot clears its own,
and never cleared again, 2026-12-10), then stock's reset, as stock does it on a
change of type. LEGACY renders into design.LEG_SCR, then stock's crossfade into X. Proof: the f2stock step holds
FILTER 2's filtered block and state to filter 1's, bit for bit, with the same values and input.
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import design as D

C = D.C
ENGINE = 0x241298                               # the chain's I9: stock's DSP engine block
RECORDS, RECORD_STRIDE = 0x2554B8, 0x234        # the slots' records (as the A2 pass reads them)
LP4_CUT = 15                                    # (2026-12-29) LOWPASS 4's state word: its setup's cutoff (follows the slot's)
R_D8 = 0x1D8                                    # the record word the Multi-Mode's setup takes last (0 in every frame seen)
REC_SCALE = 0x38010204                          # 1 / 32512
U_SCALE = 0x38000000                            # 1 / 32768 (2^-15)
KT_INV, KT_K = 0x3823D70A, 25600.0              # KEY.T: value / 25600
LAW_KT = 0x3DA92A30                             # 0.0826, the law's key tracking per octave
COMB_K, COMB_INV = 0x3F810204, 0x3C010204       # 128 / 127, 1 / 127
# FILTER 2 TYPE 1..6 (ColdFire 0..5): stock's functions and filter 1's state array (engine offset, stride = size)
TYPES = {
    1: dict(name="MULTI-MODE", init=0xB81FA4, setup=0xB82096, render=0xB82342, reset=0xB81D6D, state=0xF308, stride=0xCC),
    2: dict(name="LOWPASS 4", init=0xB81278, setup=0xB81144, render=0xB80F2E, reset=0xB811F1, state=0x11288, stride=0xEC),
    3: dict(name="EQUALIZER", init=0xB81CC0, setup=0xB81B45, render=0xB81A16, reset=0xB81C8D, state=0xFFC8, stride=0x12C),
    4: dict(name="COMB -", init=0xB80575, setup=0xB80607, render=0xB806F5, reset=0xB805D8, state=0x12348, stride=0x48),
    5: dict(name="LEGACY LP/HP", init=0xB8191B, setup=0xB81734, render=0xB81526, reset=0xB818C7, state=0x127C8, stride=0xD4),
    6: dict(name="COMB +", init=0xB80575, setup=0xB80607, render=0xB806F5, reset=0xB805D8, state=0x12348, stride=0x48),
}
BUILT = (1, 2, 3, 4, 5, 6)                      # the types this build runs (the rest: the slot left dry)
assert max(t["stride"] for t in TYPES.values()) <= D.STOCK_STRIDE and TYPES[5]["stride"] <= D.LEG_XF
COMB_UPDATE = 0xB80E82                          # the comb's init after its ring clear in stock's (b80575: (state, FS))
LEG_K_FRAME = -21                               # the chain's frame word whose pointer holds LEGACY's ramp factor (the
                                                # arm's F14 = DM(DM(I6 - 21)), 0x1c981b)


def _ccall(p: Prog, target: int, pushes=(), reserve: bool = False) -> None:
    """a call into stock's C code as the chain makes it: (a reserved word,) the stack arguments pushed in order, CJUMP
    with the frame and the return address pushed in its delay slots, the arguments popped after"""
    if reserve:
        p.raw("      DM(I7, M7) = R0;")
    for r in pushes:
        p.raw(f"      DM(I7, M7) = R{r};")
    ret = p.label("cret")
    p.raw(f"      CJUMP {target:#x} (DB);".ljust(40) + "// stock's C")
    p.raw("      DM(I7, M7) = R2;")
    p.raw("      DM(I7, M7) = 0x0;".ljust(40) + f"// return address - 1: {ret}. - 1")
    p.place(ret)
    for _ in range(len(pushes) + (1 if reserve else 0)):
        p.raw("      R0 = DM(I7, M6);")


def _rec(p: Prog, d: int, w: str, shift: int, mask: int, scale: int, lsh8: bool = True) -> None:
    """Fd = float(((word >> shift) & mask) << 8) x SCALE (the unpack's float of a 7-bit knob); mask 0x7FFF: the FREQ word"""
    p.ld(d, C[w])
    if shift:
        p.lsh(d, d, -shift)
    p.iconst(12, mask)
    p.iop(d, d, "AND", 12)
    if lsh8:
        p.lsh(d, d, 8)
    p.float0(d, d)
    p.iconst(12, scale)
    p.fop(d, d, "*", 12)


def floats(p: Prog) -> None:
    """the record floats from the slot's words (design.REC_SH, the record's places): FREQ RESO G ENV KEY.T; ENVO into
    C[eo] (FILTER 2's own envelope's level: the stock types' cutoff)"""
    _rec(p, 0, "w0", 0, 0x7FFF, U_SCALE, lsh8=False)
    p.st(C["fq"], 0)
    _rec(p, 0, "w0", 15, 0x7F, U_SCALE)
    p.st(C["rs"], 0)
    _rec(p, 0, "w0", 22, 0x7F, REC_SCALE)
    p.st(C["gv"], 0)
    # KEY.T: v / 25600 as the unpack: x = v k; r = (x 25600 - v) k; x - r
    p.ld(7, C["w1"])
    p.lsh(7, 7, -7)
    p.iconst(12, 0x7F)
    p.iop(7, 7, "AND", 12)
    p.lsh(7, 7, 8)
    p.float0(7, 7)
    p.iconst(4, KT_INV)
    p.fop(12, 7, "*", 4)
    p.fconst(9, KT_K)
    p.fop(9, 12, "*", 9)
    p.fop(9, 9, "-", 7)
    p.fop(9, 9, "*", 4)
    p.fop(12, 12, "-", 9)
    p.st(C["kt"], 12)
    # ENVO: 2 (ENV - 0.5) x -(level), as 0xb809cb (the level stored negated: its sign flipped)
    _rec(p, 2, "w1", 0, 0x7F, U_SCALE)
    p.st(C["renv"], 2)
    p.fconst(12, 0.5)
    p.fop(2, 2, "-", 12)
    p.ld(8, C["sp"])
    p.seti(1, 8)
    p.ldi(1, D.ELVL, 1)
    p.iconst(12, 0x80000000)
    p.iop(1, 1, "XOR", 12)
    p.fop(2, 2, "+", 2)
    p.fop(0, 2, "*", 1)
    p.st(C["eo"], 0)


def analog_floats(p: Prog) -> None:
    """the ANALOG types' other record floats (filter 1's ANALOG machine's places, dnfw.engines.analog2.filters.program):
    ATK DEC from w2 (stock's ATK DEC places), DEL from w3's bits 0..6, x 1/32512 as the unpack. (2026-12-20, the User:
    one ANALOG filter, DEL its envelope's delay; until then FRQ2 RES2 in w2's SUS REL bits and MOD2 in DEL's fed the
    second filter)"""
    for n, w, sh in (("ratk", "w2", 0), ("rdec", "w2", 7), ("rdel", "w3", 0)):
        _rec(p, 0, w, sh, 0x7F, REC_SCALE)
        p.st(C[n], 0)


def _law(p: Prog) -> None:
    """C[cut] = stock's cutoff (0x1c9158..0x1c919f), C[xn] = note - 48 (the comb arms take it). In: C[eo fq kt]"""
    p.ld(0, C["s"])
    p.lsh(1, 0, 2)
    p.iconst(12, D.NOTES)
    p.iop(1, 12, "+", 1)
    p.seti(1, 1)
    p.ldi(12, 0, 1)                              # the note
    p.fconst(8, 48.0)
    p.fop(15, 12, "-", 8)
    p.st(C["xn"], 15)
    p.fconst(14, 1.0 / 12.0)
    p.fop(8, 15, "*", 14)
    p.fconst(7, 12.0)
    p.fop(12, 8, "*", 7)
    p.fop(12, 12, "-", 15)
    p.fop(12, 12, "*", 14)
    p.fop(8, 8, "-", 12)
    p.iconst(14, LAW_KT)
    p.fop(12, 8, "*", 14)
    p.ld(1, C["kt"])
    p.fop(12, 1, "*", 12)
    p.ld(0, C["eo"])
    p.ld(2, C["fq"])
    p.fop(4, 0, "+", 2)
    p.fop(12, 4, "+", 12)
    p.fconst(11, 0.0)
    p.fop(12, 12, "MAX", 11)
    p.fconst(7, 1.0)
    p.fop(8, 12, "MIN", 7)
    p.st(C["cut"], 8)


def _comb_arm(p: Prog) -> None:
    """0x1c977b (COMB -, SIGN -1) / 0x1c984e (COMB +, +1): its own cutoff from (note - 48) / 127, FDBK x 128/127 clamped
    0..1, then setup(state, cut, fdbk; LPF, SIGN)"""
    p.ld(6, C["rs"])
    p.iconst(4, COMB_K)
    p.fop(6, 6, "*", 4)
    p.fconst(12, 0.0)
    p.fop(12, 6, "MAX", 12)
    p.fconst(5, 1.0)
    p.fop(12, 12, "MIN", 5)                      # R12: the fdbk, untouched until the setup's call
    # 2026-12-10 (the User's DN2: FILTER 2 COMB - / COMB + exactly -180 dBFS on FM TONE, every note): the fdbk was kept
    # in C[gout] a moment, the output gain _mix reads after the filter: the comb's output was X x FDBK, 0.0 at FDBK 0
    # (scripts/sharc_f2switch_step.py, slots 7 and 8). Kept in R12, which nothing below writes
    p.ld(15, C["xn"])
    p.iconst(8, COMB_INV)
    p.fop(8, 15, "*", 8)
    p.fconst(13, 127.0)
    p.fop(13, 8, "*", 13)
    p.fop(13, 13, "-", 15)
    p.iconst(9, COMB_INV)
    p.fop(9, 13, "*", 9)
    p.fop(8, 8, "-", 9)
    p.ld(2, C["fq"])
    p.fop(2, 2, "*", 4)
    p.ld(0, C["eo"])
    p.fop(2, 0, "+", 2)
    p.ld(1, C["kt"])
    p.fop(1, 1, "*", 8)
    p.fop(2, 1, "+", 2)
    p.fconst(11, 0.0)
    p.fop(2, 2, "MAX", 11)
    p.fconst(13, 1.0)
    p.fop(8, 2, "MIN", 13)
    p.ld(4, C["st"])
    p.ld(1, C["lvl"])                            # the sign
    p.ld(3, C["gv"])
    _ccall(p, TYPES[4]["setup"], pushes=(1, 3))


def _comb(p: Prog) -> None:
    """TYPE 4 or 6: one arm, the sign -1 (COMB -) or +1 (COMB +) (R5: the type)"""
    def arm():
        p.fconst(1, -1.0)
        p.ld(5, C["typ"])
        p.iconst(12, 6)
        p.if_(5, "EQ", 12, lambda: p.fconst(1, 1.0), kind="i")
        p.st(C["lvl"], 1)
        _comb_arm(p)
    p.iconst(12, 2)
    p.iop(0, 5, "OR", 12)                        # 4 | 2 = 6, 6 | 2 = 6: COMB - or COMB +
    p.iconst(12, 6)
    p.if_(0, "EQ", 12, arm, kind="i")


def _setup(p: Prog, t: int) -> None:
    """type T's arm: its setup on C[st] (stock's argument order and stack words)"""
    p.ld(4, C["st"])
    p.ld(8, C["cut"])
    if t == 1:                                   # 0x1c9253: (state, cut, RESO; TYPE, the record's +0x1d8)
        p.ld(12, C["rs"])
        p.ld(0, C["s"])
        p.iconst(1, RECORD_STRIDE)
        p.mul_ssi(1, 0, 1)
        p.iconst(12, RECORDS + R_D8)
        p.iop(1, 12, "+", 1)
        p.seti(1, 1)
        p.ldi(2, 0, 1)
        p.ld(12, C["rs"])
        p.ld(3, C["gv"])
        _ccall(p, TYPES[1]["setup"], pushes=(2, 3))
    elif t == 2:                                 # 0x1c9753: (state, cut, RESO)
        p.ld(12, C["rs"])
        _ccall(p, TYPES[2]["setup"])
    elif t == 3:                                 # 0x1c9722: (state, cut, Q; GAIN)
        p.ld(12, C["gv"])
        p.ld(1, C["rs"])
        _ccall(p, TYPES[3]["setup"], pushes=(1,), reserve=True)
    elif t == 5:
        _legacy_arm(p)


def _legacy_arm(p: Prog) -> None:
    """0x1c97d9: LEGACY's TYPE trunc(clamp(G x 128, 0, 2)) -> the crossfade's gains a (the render's output) and b (its
    input): 0 -> (1, 0), 1 -> (-1, 1), 2 -> (0, 1); the last block's kept as this block's start, the steps
    (new - start) x K a sample, K = DM(DM(I6 - 21)) (the chain's frame); then setup(state, cut, RESO)"""
    p.ld(2, C["gv"])
    p.fconst(1, 128.0)
    p.fop(2, 2, "*", 1)
    p.fconst(11, 0.0)
    p.fop(2, 2, "MAX", 11)
    p.fconst(0, 2.0)
    p.fop(2, 2, "MIN", 0)
    p.trunc(2, 2)
    p.fconst(5, 0.0)
    p.fconst(6, 1.0)

    def t0():
        p.fconst(5, 1.0)
        p.fconst(6, 0.0)

    def t12():
        p.iconst(12, 1)
        p.if_(2, "EQ", 12, lambda: p.fconst(5, -1.0), kind="i")
    p.ifz(2, "EQ", t0, t12)
    p.raw(f"      R0 = DM({LEG_K_FRAME}, I6);".ljust(40) + "// the chain's frame: the ramp factor's pointer")
    p.seti(1, 0)
    p.ldi(14, 0, 1)
    p.ld(0, C["st"])
    p.iconst(12, D.LEG_XF)
    p.iop(0, 12, "+", 0)
    p.seti(3, 0)
    p.ldi(4, 1, 3)                               # the last block's a and b
    p.ldi(13, 8, 3)
    p.sti(1, 3, 5)
    p.sti(8, 3, 6)
    p.sti(0, 3, 4)
    p.sti(7, 3, 13)
    p.fop(2, 5, "-", 4)
    p.fop(2, 2, "*", 14)
    p.sti(2, 3, 2)
    p.fop(0, 6, "-", 13)
    p.fop(0, 0, "*", 14)
    p.sti(9, 3, 0)
    p.ld(4, C["st"])
    p.ld(8, C["cut"])
    p.ld(12, C["rs"])
    _ccall(p, TYPES[5]["setup"])


def _legacy_xf(p: Prog) -> None:
    """0x1c9c0f..0x1c9c44, stock's own instructions (its registers I5 -> I3): X = a(i) x the render's output (LEG_SCR) +
    b(i) x X, a and b stepped a sample from their start (n = 32: the n = 0 and n = 1 exits left out)"""
    p.ld(0, C["st"])
    p.iconst(12, D.LEG_XF)
    p.iop(0, 12, "+", 0)
    p.seti(0, 0)
    p.iconst(0, D.LEG_SCR)
    p.seti(1, 0)
    p.iconst(0, D.X)
    p.seti(3, 0)
    p.seti(4, 0)
    for ln in ("R12 = DM(2, I0);", "R0 = DM(9, I0);", "R2 = DM(0, I0);", "R8 = DM(7, I0);", "F1 = F0 + F8;",
               "R4 = DM(I1, M6);", "F4 = F2 * F4, R3 = DM(I3, M6);", "F8 = F8 * F3;"):
        p.raw(f"      {ln}")

    def body():
        for ln in ("F8 = F4 + F8, R4 = DM(I3, M6);", "F2 = F12 + F2, DM(I4, M6) = R8;", "F8 = F1 * F4, R4 = DM(I1, M6);",
                   "F4 = F2 * F4;", "F1 = F0 + F1;"):
            p.raw(f"      {ln}")
    p.loop_hw(31, body, cnt=6)
    p.raw("      F2 = F4 + F8;")
    p.raw("      DM(I4, M6) = R2;")


def _init(p: Prog, t: int) -> None:
    """type T's init on C[st] with stock's arguments (the boot's loop 0x1c8b6d, 0x1c8d26..0x1c8d73): FS = the engine's
    first word (48000.0)"""
    p.ld(4, C["st"])
    p.ld(1, ENGINE)
    if t == 1:                                   # (state, FS)
        p.ipass(8, 1)
        _ccall(p, TYPES[1]["init"])
    elif t == 2:                                 # (state, 1.0, 0; FS)
        p.fconst(8, 1.0)
        p.iconst(12, 0)
        _ccall(p, TYPES[2]["init"], pushes=(1,), reserve=True)
        # (2026-12-29, F2ATK, the User's DN2: LOWPASS 4 with a slow ATK, each voice's first note a burst of -39 dBFS for
        # ~150 ms) the init leaves the setup's cutoff, state word LP4_CUT, at 1.0 (wide open: stock's boot), and the setup
        # follows the slot's cutoff from there 24 samples a step (0.26 a block): a slot taking the type on a note's first
        # block let ~5 blocks through nearly open, ringing out at the low cutoff (the runner: 14 dB over a settled slot).
        # Here the word starts at the slot's own cutoff: settled from the first block
        p.ld(4, C["st"])
        p.seti(1, 4)
        p.ld(0, C["cut"])
        p.sti(LP4_CUT, 1, 0)
    elif t == 3:                                 # (state; FS, FS)
        _ccall(p, TYPES[3]["init"], pushes=(1, 1))
    elif t == 5:                                 # (state; FS)
        _ccall(p, TYPES[5]["init"], pushes=(1,), reserve=True)


def _ring(p: Prog) -> None:
    """R0 = design.ring(s): RING_DDR + s x RING_STRIDE (s << 15 + s << 9), slot 15's moved by RING15_STEP (2026-12-25). Uses R2, R12"""
    assert D.RING_STRIDE == (1 << 15) + (1 << 9)
    p.ld(2, C["s"])
    p.lsh(12, 2, 9)
    p.lsh(0, 2, 15)
    p.iop(0, 12, "+", 0)
    p.iconst(12, D.RING_DDR)
    p.iop(0, 12, "+", 0)
    p.iconst(12, -15)
    p.iop(2, 12, "+", 2)

    def last() -> None:
        p.iconst(12, D.RING15_STEP)
        p.iop(0, 12, "+", 0)
    p.ifz(2, "EQ", last)


def _comb_init(p: Prog) -> None:
    """the comb's init 0xb80575 on C[st] without its ring clear (0xb80546's loop: our rings are zero from the DSP
    image's load, dsp._f2_rings, and keep what the voice's comb last wrote, as stock's do), FS the engine's first word: its ring (word 16) ours, words 10 12 14 0, 11 = 2000.0, then
    b80e82(state, FS), then 5 = 0, 3 = 4 = word 10, 7 = 8 = 32, 6 = 0.995, 9 = 1/32. (0xb80546 also zeroes the word
    68 words on, past the comb's 18: in our slot's 0x130 B, unused, left out.)"""
    _ring(p)
    p.ld(4, C["st"])
    p.seti(1, 4)
    p.sti(16, 1, 0)
    p.iconst(0, 0)
    p.ld(8, ENGINE)
    for k in (10, 14, 0):
        p.sti(k, 1, 0)
    p.sti(12, 1, 8)
    p.iconst(0, 0x44FA0000)
    p.sti(11, 1, 0)
    _ccall(p, COMB_UPDATE)
    p.ld(4, C["st"])
    p.seti(1, 4)
    p.ldi(2, 10, 1)
    p.iconst(0, 0)
    p.sti(5, 1, 0)
    p.sti(3, 1, 2)
    p.sti(4, 1, 2)
    p.iconst(0, 32)
    p.sti(8, 1, 0)
    p.sti(7, 1, 0)
    p.iconst(0, 0x3F7EB852)
    p.sti(6, 1, 0)
    p.iconst(0, 0x3D000000)
    p.sti(9, 1, 0)


def _tcall(p: Prog, key: str, pushes=(), reserve: bool = False) -> None:
    """_ccall of the slot's type's function KEY (reset, render): the arguments pushed once, then per BUILT type a
    test and a direct CJUMP returning right after itself, then a jump on (the runner pairs every return with its
    CJUMP's next instruction, as a CALL's: no indirect call, no shared return)"""
    if reserve:
        p.raw("      DM(I7, M7) = R0;")
    for r in pushes:
        p.raw(f"      DM(I7, M7) = R{r};")
    ret = p.label("tret")
    p.ld(5, C["typ"])
    for t in BUILT:
        def call(t=t):
            back = p.label("cret")
            p.raw(f"      CJUMP {TYPES[t][key]:#x} (DB);".ljust(40) + f"// stock's {key}: {TYPES[t]['name']}")
            p.raw("      DM(I7, M7) = R2;")
            p.raw("      DM(I7, M7) = 0x0;".ljust(40) + f"// return address - 1: {back}. - 1")
            p.place(back)                        # (each call returns right after itself, as a CALL)
            p.jump("", ret)
        p.iconst(9, t)                           # (R4 R8 R12: the arguments)
        p.if_(5, "EQ", 9, call, kind="i")
    p.place(ret)
    for _ in range(len(pushes) + (1 if reserve else 0)):
        p.raw("      R0 = DM(I7, M6);")


def run(p: Prog) -> bool:
    """the slot's stock filter (TYPE 1..6 in C[typ]; the record floats made, stock.floats) over design.X (its input
    there already): emit mode only (-> True); run mode leaves the slot (-> False). A jump to DRY leaves the slot as it
    is. The slot's state at STOCK_DDR + 0x130 s, then one path: on a new type its init (a comb: without its ring's clear,
    the rings zero from the DSP image's load), the setup arm, on a new type or a block after a note stock's
    reset, the render (LEGACY: into LEG_SCR, then its crossfade into X)"""
    if p.run:
        return False
    settings(p)
    _render(p)
    return True


def settings(p: Prog) -> None:
    """run()'s first half: the slot's state (C[st]) ready for this block's audio. C[hcnt]: not 0 when its history was made
    afresh (a new type, or a note a block ago)"""
    p.ld(0, C["s"])
    p.lsh(8, 0, 8)
    p.lsh(9, 0, 5)
    p.iop(8, 8, "+", 9)
    p.lsh(9, 0, 4)
    p.iop(8, 8, "+", 9)
    p.iconst(12, D.STOCK_DDR)
    p.iop(1, 12, "+", 8)
    p.st(C["st"], 1)
    _law(p)
    p.iconst(0, 0)
    p.st(C["hcnt"], 0)
    p.ld(8, C["sp"])
    p.seti(2, 8)
    p.ldi(9, D.TTAG, 2)
    p.ld(12, C["typ"])

    def changed():                               # a new type: its state initialised as stock's boot does it
        p.sti(D.TTAG, 2, 12)
        # 2026-12-10 (the User's DN2: the whole unit silent after FILTER 2 SEL's preview passed LEGACY LP/HP): stock's
        # inits write only some of a type's words and its render reads others its boot left zero (LEGACY's crossfade
        # start words, LEG_XF + 4 and + 0x20; a comb's, word 13 among them, not pinned word by word). Here they held
        # whatever the slot's DDR held (another type's words, or the unit's memory): one NaN there, one block of NaN
        # on the track, and the send FX kept it. The slot's whole state is zeroed first, as stock's is when its boot
        # inits it (scripts/sharc_f2switch_step.py)
        p.ld(8, C["st"])
        p.seti(3, 8)
        p.iconst(0, 0)
        p.loop_r(11, D.STOCK_STRIDE // 4, lambda: p.stpost(3, 0))
        p.iconst(0, 1)
        p.st(C["hcnt"], 0)
        p.ld(5, C["typ"])
        for t in (1, 2, 3, 5):
            p.iconst(12, t)
            p.if_(5, "EQ", 12, lambda t=t: _init(p, t), kind="i")
            p.ld(5, C["typ"])
        p.iconst(12, 2)
        p.iop(0, 5, "OR", 12)
        # 2026-12-10 (the User's DN2: FILTER 2 COMB - / + clicked on each voice's first note after the type was taken:
        # the slot was left dry 16 blocks, 10.7 ms, while its ring was cleared, then the comb cut in). As stock: its
        # rings are zero from the DSP image's load at power-on (dsp.ddr_spans) and are never cleared again; a voice
        # taking a comb type runs the comb's init (without the clear) at once
        p.iconst(12, 6)
        p.if_(0, "EQ", 12, lambda: _comb_init(p), kind="i")
    p.if_(9, "NE", 12, changed, kind="i")
    p.ld(0, C["tn"])                             # a note on the slot a block ago: stock reset its filters (0x1c9642)
    p.ld(1, C["s"])
    p.iconst(12, 0)
    p.iop(1, 12, "-", 1)
    from ..engines.analog2.filters import program as AP
    AP.lshr(p, 2, 0, 1)
    p.iconst(12, 1)
    p.iop(2, 2, "AND", 12)
    p.ld(10, C["hcnt"])
    p.iop(10, 10, "OR", 2)
    p.st(C["hcnt"], 10)
    p.ld(5, C["typ"])
    for t in BUILT:
        if t == 6:
            continue                             # (COMB + shares COMB -'s arm: the sign from the type)
        if t == 4:
            _comb(p)
        else:
            p.iconst(12, t)
            p.if_(5, "EQ", 12, lambda t=t: _setup(p, t), kind="i")
        p.ld(5, C["typ"])
    p.ld(10, C["hcnt"])

    def reset():
        p.ld(4, C["st"])
        _tcall(p, "reset")
    p.ifz(10, "NE", reset)


def _render(p: Prog) -> None:
    """stock's render of the slot's type over X (LEGACY: into LEG_SCR, then its crossfade into X)"""
    p.ld(5, C["typ"])
    p.iconst(12, D.X)
    p.iconst(9, 5)
    p.if_(5, "EQ", 9, lambda: p.iconst(12, D.LEG_SCR), kind="i")
    p.ld(4, C["st"])
    p.iconst(8, D.X)
    p.iconst(0, 32)
    _tcall(p, "render", pushes=(0,), reserve=True)
    p.ld(5, C["typ"])
    p.iconst(9, 5)
    p.if_(5, "EQ", 9, lambda: _legacy_xf(p), kind="i")
