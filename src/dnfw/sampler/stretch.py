# SPDX-License-Identifier: AGPL-3.0-or-later
"""2026-12-25: STRETCH with a search (docs/design/sampling/stretch-capicola.md section 11), in place of the DT2's grains.

One head reads the region at the note's pitch. The grid is where the tempo says the head should be. Every GRAIN output samples the head may
go on somewhere else, at most REACH frames from the grid: there, where the next 1,024 frames are most like those it was about to
play. The two heads cross over FADE samples. No jump when the head is within REACH of the grid already, so x1.0 at the own pitch is the
sample itself. A note starts on its own head alone.

Everything is counted in frames along the play direction from the region's start (u): frame lo + u forward, hi - 1 - u backward. So the
four PLAY modes, the loop's wrap and the sample's end are one code. Every index is held inside the slot before it becomes an address.

**The search** (`stage`) reads the mean of a stereo sample's two sides, so both sides share each splice and a stereo voice searches at a
mono one's cost. It is one job at a time for all 16 voices, in STAGES stages, one stage a block over all voices: 16 voices that splice in
the same block have asked from their grain's start on, and 16 x 3 blocks fit the 64 of a grain. A job that comes late only makes its
grain longer.

1. coarse: every DEC-th frame (POINTS of them) of what the head would play against LAGS places DEC apart round the grid;
2. and 3. fine: every frame within DEC of the best, on the same POINTS, half of them a block.

The score is n |n| / (Et Ez) (the normalised correlation's square, with its sign), less NEAR at the reach's edge; compared as fractions,
no division. **The reader** (`head`) is one path for every format, pitch and edge, so it has one cost: 32 x 2 taps, linear.

**ALGO** (knob C, machines.ALGOS; `_algo` reads it every block, so it may change under a note): SMOOTH is the above. PADS is the same with
PADS_GRAIN and PADS_FADE. BEATS (section 13) looks for the attacks up to LOOK frames ahead of the grid (`_scan_at`, `_beats`), 32 points a
block, and jumps LAND samples before one so that it sounds once, whole, at its time; `target` keeps the ordinary splices off it. The fade a
voice is in keeps its own length (V walive: 1 / its samples), whatever ALGO says by then.

Its larger subroutines are in the spans of smp.asm that have the room (`homes`)."""

from __future__ import annotations

from ..perc import machines as PM
from ..perc import program as PP
from ..perc.dsl import Prog
from . import fastread as FR
from . import machines as SM
from . import packed as PK
from . import pair
from . import program as P

GRAIN, FADE, REACH = 2048, 1024, 768            # output samples, output samples, frames
DEC, POINTS = 16, 64                            # the search: every DEC-th frame, POINTS of them (1,024 frames)
LAGS = 2 * REACH // DEC // 4 * 4                # the coarse search's places
FINE = 2 * DEC + 2                              # the fine search's: DEC before the coarse one's best to DEC + 1 after
HALF = POINTS // 2                              # its points a block
NEAR = 0.1                                      # the score's loss at REACH from the grid
ASK = 256                                       # samples into a grain: the search may start (56 blocks before its end)
STAGES = 3
T_MIN, T_MAX = 0.125, 4.0                       # frames a sample, clamped (the DT2's 0x3e000000 .. 0x40800000)
RATE_MAX = 31.0                                 # frames a sample the head may move
LEAST = 32.0                                    # frames between the search's ends, below which there is none
FLOOR = 1e-6
PADS_GRAIN, PADS_FADE = 2560, 2048
# 2.1.1: the ALGOs that play as BEATS (their own analysis is not there yet: a note plays BEATS until its table is ready)
AS_BEATS = ("BEATS", "HITS", "ONSET")
BEATS_K = {"HITS": 2, "ONSET": 3}               # K['beats'] (not 0: BEATS' finder and jumps); 2 and more also keep a table (hitsrun)
# BEATS (scripts/stretch_algo_model.py): the finder's points a block (the first is the last block's last), its frames ahead of the grid
SCAN, LOOK = 32, 4096
OVER, HOLD = 2.0, 0.93                          # an attack: this much over the largest of late, which counts HOLD times less a block
STEP_LEAST, SIZE_LEAST, ONSET = 0.01, 0.02, 0.3
APART, EARLY = 2400, 24                         # frames between attacks; it is taken before the point that shows it
LAND, AFTER = 128, 960                          # samples of the fade that ends on it; frames after it a head does not go back into
ALONE = GRAIN + FADE + LAND + 64                # the longest a head plays on before its next jump is over
TOP = 0xFFFF0000 - (1 << 32)                    # a word's upper half

# -- the code's and the job's memory: L2 0x200A0000..0x200A1800 (free since the interpolator's coefficients went to L1) ------
SPAN = "smpsr"                                  # csrc/waverider/sharc/smpsr.asm, a span of smp.asm's program
AT, ROOM = 0x200A0000, 0x1800
# 2.1.1: hran, HITS' table job has had its step this block (dnfw.sampler.hitsrun; new_block clears it: smp.asm cannot reach the unit's areas)
JOB_WORDS = ("owner", "ran", "stage", "a", "low", "high", "start", "et", "hran")
JOB_ROOM = 0x40
JOB = {w: AT + ROOM - JOB_ROOM + 4 * k for k, w in enumerate(JOB_WORDS)}  # owner: the voice + 1, 0 none; ran: a stage ran this block
assert 4 * len(JOB_WORDS) <= JOB_ROOM
SUMS = AT + ROOM - JOB_ROOM - 8 * FINE - 0x10       # the first half's sums: a pair of numerators, a pair of energies
TEMPLATE = SUMS - 4 * POINTS
CODE_ROOM = TEMPLATE - AT
TAIL = 64                                       # zeros kept after the code (the last branch's prefetch)

# -- the voice's words, by today's names (program.V) ---------------------------------------------------------------------------
BIG, SOME = 1e9, 1e8                            # an attack that is none, and what is less than one
TURNED = -1.0
W = dict(ph="ph0",                              # samples into the grain
         gd="gp0",                              # the grid less the head, frames
         new="jj", ready="seg",                 # the next jump (whole frames), 1 when the search has it; -1: a new note
         old="dg",                              # the last jump: the old head is that far behind; 0 none
         fi="walive",                           # 1 / the samples of the last splice's fade (WERP's word; cleared with V['on'])
         # BEATS, frames from the grid: the next attack, the one after it, the last one, where the finder reads next
         a0="spos", a1="last", past="ph1", scan="gp1",
         hstep="wacc", hsize="rel")             # the largest step and point of late; the step < 0: the finder has not begun: -BIG a new note, TURNED

# -- the L1 scratch (Layout.fast, written before read in each block), in words -----------------------------------------------
T_AT, Z_AT = 0, POINTS                          # the coarse search: the template, the places' frames
NZ = LAGS + POINTS
PART_AT = Z_AT + NZ                             # a pass's sums, a pair a place
NUM_AT = PART_AT + LAGS
E_AT = NUM_AT + LAGS
FZ_AT = HALF                                    # the fine search's frames, after half the template; then its sums (as SUMS)
NFZ = (DEC * (HALF - 1) + FINE + 3) // 4 * 4
FS_AT = FZ_AT + NFZ
OUT_AT = pair.OUT_OFF // 4                      # the reader: the output pairs (pair.split's), the taps
TAPS_AT = OUT_AT + 64                           # a sample: two frames, then their two weights
K_AT = 780
K_WORDS = ("p0", "p1", "p2", "p3", "span", "wrap", "last", "step", "org", "least", "rate", "t", "u", "f", "gb", "inv", "near", "floor",
           "beats", "grain", "fade", "fi", "every")
assert E_AT + LAGS <= K_AT and FS_AT + 2 * FINE <= K_AT and TAPS_AT + 128 <= K_AT and 4 * (K_AT + len(K_WORDS)) <= FR.BYTES
assert NZ % 4 == 0 and LAGS % 4 == 0 and POINTS % 4 == 0


def scratch(L) -> dict[str, int]:
    return {w: L.fast + 4 * (K_AT + k) for k, w in enumerate(K_WORDS)}


def code_sw() -> int:
    return 0xB80000 + (AT - 0x20000000) // 2


def l2_span(code: bytes) -> tuple[str, int, bytes]:
    """(what, DM address, bytes): the code, zeros, the job's words (zeros); (2.1) with the engines in their lamp
    (dnfw.sampler.dt2lamp) the job's words alone: the code is the unit's, its room the lamp pool's (block A)"""
    from . import dt2lamp
    if dt2lamp.ENABLED:
        assert not code, "STRETCH is the dt2 unit's"
        return ("STRETCH's search's words, in L2 (zeros; STRETCH is the dt2 lamp's)", TEMPLATE, bytes(AT + ROOM - TEMPLATE))
    if len(code) + TAIL > CODE_ROOM:
        raise ValueError(f"{SPAN}.asm ({len(code)} bytes) leaves fewer than {TAIL} bytes of its {CODE_ROOM}")
    return (f"{SPAN}.asm (STRETCH), then its search's words, in L2", AT, code + bytes(ROOM - len(code)))


MAIN = ("st_algo", "st_clock", "st_bounds", "st_scan_at", "st_beats")     # subroutines in smp.asm's own span
BY_STEREO = ("st_due", "st_when")               # and, in a build that has it, in the stereo reader's


def homes(p: Prog) -> dict[str, str]:
    """subroutine -> its span, for Prog.emit_subs: the span that alone calls it, but for those that go where the room is"""
    from . import stereo
    two = stereo.SPAN in p.spans
    out = {n: s for n, by in p.sub_callers.items() for s in (stereo.SPAN, SPAN) if by == {s} and n not in MAIN}
    return {**out, **dict.fromkeys(BY_STEREO, stereo.SPAN)} if two else out


def new_block(p: Prog) -> None:
    """before any voice: no stage has run; a job whose voice did not run in the last block is dropped. Clobbers R0, R1"""
    p.ld(0, JOB["ran"])
    p.iconst(1, 0)
    p.ifz(0, "EQ", lambda: p.st(JOB["owner"], 1))
    p.iconst(1, 0)
    p.st(JOB["ran"], 1)
    p.st(JOB["hran"], 1)


def _v(p: Prog, d: int, w: str) -> None:
    P.v(p, d, W[w])


def _vs(p: Prog, w: str, s: int) -> None:
    P.vs(p, W[w], s)


def _at(p: Prog, i: int, addr: int) -> None:
    p.iconst(12, addr)
    p.seti(i, 12)


def _lanes(p: Prog, d: int, x: float, y: float) -> None:
    """Fd = X on PEx, Y on PEy"""
    p.fconst(d, y)
    p.dup(d)
    p.fconst(d, x)


# -- the frames -----------------------------------------------------------------------------------------------------------------
def _lshift(p: Prog, d: int, s: int) -> None:
    from ..engines.analog2.filters.program import lshr
    lshr(p, d, d, s)


def _loads(p: Prog, L) -> None:
    """R13 times: four addresses at I0 (M3 words from the second to the third, M0 back from the last to the first) become the words
    there; of int16 frames the half that is the frame, in the low half (its other half is anything). Four index registers, so that
    none is used right after it is set. One copy (a leaf). Clobbers R0..R4, R6, R8..R13, I0, I1, I3, I4, I5"""
    p.call("words", lambda: _words(p, L))


def _words(p: Prog, L) -> None:
    index = (1, 3, 4, 5)
    steps = ("M6", "M3", "M6", "M0")
    P.v(p, 0, "fmt")
    p.iconst(12, -4)
    p.iconst(6, 16)
    p.iconst(4, 0)

    def four(half):
        for d, m in enumerate(steps):
            PK.issue(p, (f"R{d} = DM(I0, {m})",))
        for d, i in enumerate(index):
            if half:
                p.iop(8 + d, d, "AND", 12)
            p.seti(i, 8 + d if half else d)
        for d, i in enumerate(index):
            p.ldi(8 + d, 0, i)
        if half:
            for d in range(4):
                p.lsh(d, d, 3)
                p.iop(d, d, "AND", 6)            # 16 for the upper half
                p.iop(d, 4, "-", d)
                _lshift(p, 8 + d, d)
        for d in range(4):
            PK.issue(p, (f"DM(I0, {steps[d % 2]}) = R{8 + d}",))
    p.iconst(1, SM.FMT_I16)
    p.if_(0, "EQ", 1, lambda: p.loop_hw(None, lambda: four(True), cnt=13), lambda: p.loop_hw(None, lambda: four(False), cnt=13), kind="i")


def _by_format(p: Prog, L, mono, stereo, flt) -> None:
    """one of the three by V['fmt']: int16, the stereo pair (only in a build that has it), float32. Clobbers R0, R12"""
    P.v(p, 0, "fmt")

    def packed():
        if not L.right:
            mono()
            return
        p.iconst(12, SM.FMT_I16S)
        p.if_(0, "EQ", 12, stereo, mono, kind="i")
    p.ifz(0, "NE", packed, flt)


def _index_consts(p: Prog, K: dict) -> None:
    for d, w in ((2, "span"), (3, "wrap"), (6, "last"), (5, "step"), (7, "org")):
        p.ld(d, K[w])


def _address(p: Prog) -> None:
    """R12 = the address of the frame at R9, wrapped (both lanes)"""
    p.comp_iop_if(9, 2, "GE", 9, 9, "-", 3)
    p.iop(12, 9, "MIN", 6)
    p.mul_ssi(12, 12, 5)
    p.iop(12, 12, "+", 7)


def gather(p: Prog, L) -> None:
    """R15 (a multiple of 4) frames as floats to R14 on (L1, on a pair): u = R9, then R1 further each; a stereo frame as its sides' mean.
    Clobbers R0..R13, I0, I1, I3, I4, I5"""
    p.call("places", lambda: _places(p, L))
    _loads(p, L)
    p.call("floats", lambda: _floats(p, L))


def _places(p: Prog, L) -> None:
    _index_consts(p, scratch(L))
    p.lsh(4, 1, 1)
    p.lsh(8, 15, -1)
    p.dup(1, 2, 3, 4, 5, 6, 7, 8, 9)
    p.iconst(1, 0)                               # (the second lane is one step on)
    p.seti(3, 14)

    def addresses():
        p.iop(9, 9, "+", 1)

        def one():
            _address(p)
            p.iop(9, 9, "+", 4)
            p.stpost(3, 12, step=2)
        p.loop_hw(None, one, cnt=8)
    p.pair(addresses, keep=tuple(range(1, 10)))
    p.seti(0, 14)
    p.lsh(13, 15, -2)
    PK.step(p, 3, 1)
    PK.step(p, 0, -3)


def _floats(p: Prog, L) -> None:
    def loop(body):
        p.dup(5, 6, 7, 8)
        p.seti(0, 14)
        p.seti(3, 14)
        p.pair(lambda: p.loop_hw(None, body, cnt=8), keep=(5, 6, 7, 8))

    def one_i16():
        p.ldpost(0, 0, step=2)
        p.mul_ssi(2, 0, 5)
        p.float_(2, 2, 7)
        p.stpost(3, 2, step=2)

    def one_stereo():
        p.ldpost(0, 0, step=2)
        p.mul_ssi(2, 0, 5)
        p.iop(3, 0, "AND", 6)
        p.float_(2, 2, 7)
        p.float_(3, 3, 7)
        p.fop(2, 2, "+", 3)
        p.stpost(3, 2, step=2)
    p.iconst(5, 0x10000)
    p.iconst(6, TOP)
    p.iconst(7, -31)
    p.lsh(8, 15, -1)
    _by_format(p, L, lambda: loop(one_i16), lambda: (p.iconst(7, -32), loop(one_stereo)), lambda: None)


def head(p: Prog, L) -> None:
    """the block's 32 samples of a head at u = R9 + the fraction (K f), times the gain F15, which steps by F13: added to OUT (a mono
    sample's two taps apart on the two lanes, a stereo one's sides). K p0, p1: the place and the fraction after the block, not wrapped yet.
    Clobbers R0..R15, I0, I1, I3, I4, I5"""
    p.call("taps", lambda: _taps(p, L))
    _loads(p, L)
    p.call("products", lambda: _products(p, L))


def _taps(p: Prog, L) -> None:
    """a sample: its two frames' addresses, their two weights"""
    K = scratch(L)
    _index_consts(p, K)
    p.ld(10, K["f"])
    p.ld(14, K["rate"])
    _lanes(p, 4, -1.0, 1.0)
    _lanes(p, 8, 1.0, 0.0)
    p.iconst(1, 1)
    p.dup(1)
    p.iconst(1, 0)
    p.iconst(11, 32)
    p.dup(2, 3, 5, 6, 7, 9, 10, 11, 13, 14, 15)
    _at(p, 3, L.fast + 4 * TAPS_AT)
    p.seti(0, 12)

    def index():
        p.iop(9, 9, "+", 1)

        def one():
            _address(p)
            p.fop(1, 10, "*", 4)
            p.stpost(3, 12, step=2)
            p.fop(1, 8, "+", 1)                  # 1 - f, f
            p.fop(1, 1, "*", 15)
            p.fop(10, 10, "+", 14)
            p.stpost(3, 1, step=2)
            p.trunc(0, 10)
            p.float0(1, 0)
            p.fop(10, 10, "-", 1)
            p.iop(9, 9, "+", 0)
            p.fop(15, 15, "+", 13)
        p.loop_hw(None, one, cnt=11)
    p.pair(index, keep=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 14, 15))
    p.st(K["p0"], 9)
    p.st(K["p1"], 10)
    p.iconst(13, 16)
    PK.step(p, 3, 3)
    PK.step(p, 0, -5)


def _products(p: Prog, L) -> None:
    """the taps' words times their weights into OUT"""
    p.iconst(6, TOP)
    p.iconst(7, -31)
    p.iconst(11, 32)
    p.iconst(5, 1)
    p.dup(5, 6, 7, 11)                           # (a right side is on top of its word already)
    p.iconst(5, 0x10000)
    _at(p, 3, L.fast + 4 * OUT_AT)
    p.iconst(12, L.fast + 4 * TAPS_AT)
    p.seti(0, 12)
    p.seti(1, 12)

    def loop(body):
        def one():
            body(p)
            p.ldi(3, 0, 3)
            p.fop(3, 3, "+", 2)
            p.stpost(3, 3, step=2)
        p.pair(lambda: p.loop_hw(None, one, cnt=11), keep=(5, 6, 7, 11))
    _by_format(p, L, lambda: (p.dup(5), loop(_one_i16)), lambda: loop(_one_stereo), lambda: loop(_one_float))


def _one_i16(p: Prog) -> None:
    p.ldpost(0, 0, step=2)
    p.mul_ssi(2, 0, 5)
    p.float_(2, 2, 7)
    p.ldpost(4, 0, step=2)
    p.fop(2, 2, "*", 4)


def _one_float(p: Prog) -> None:
    p.ldpost(0, 0, step=2)
    p.ldpost(4, 0, step=2)
    p.fop(2, 0, "*", 4)


def _one_stereo(p: Prog) -> None:                # (I1: each tap to both lanes)
    p.ldpost(0, 1)
    p.ldpost(1, 1)
    p.mul_ssi(2, 0, 5)
    p.ldpost(4, 1)
    p.iop(2, 2, "AND", 6)
    p.ldpost(8, 1)
    p.float_(2, 2, 7)
    p.mul_ssi(9, 1, 5)
    p.iop(9, 9, "AND", 6)
    p.float_(9, 9, 7)
    p.fop(2, 2, "*", 4)
    p.fop(9, 9, "*", 8)
    p.fop(2, 2, "+", 9)


# -- the search ------------------------------------------------------------------------------------------------------------------
def pick(p: Prog, L) -> None:
    """F13 = the place (from 0) with the best score of 2 R8 places: their numerators at I0, their energies at I3, pairs M3 words apart;
    the loss of the first two at K p0, p1, F14 its step (a pair's), F11 added to each energy. The first of equals. One copy (a leaf).
    Clobbers R0..R15, I0, I3, I4"""
    p.call("pick", lambda: _pick(p, L))


def _pick(p: Prog, L) -> None:
    K = scratch(L)
    _lanes(p, 9, 0.0, 1.0)
    p.fconst(1, 2.0)
    p.fconst(5, 1.0)                             # the best energy, F7 its numerator, F13 its place
    p.fconst(7, -1e12)
    p.fconst(13, 0.0)
    p.dup(1, 5, 7, 8, 11, 13, 14)
    _at(p, 4, K["p0"])

    def body():
        p.ldi(10, 0, 4)

        def one():
            PK.issue(p, ("F0 = DM(I0, M3)",))
            p.fabs_(2, 0)
            p.fop(2, 0, "*", 2)
            PK.issue(p, ("F4 = DM(I3, M3)",))
            p.fop(4, 4, "+", 11)
            p.fabs_(3, 10)
            p.fop(3, 3, "*", 4)
            p.fop(2, 2, "-", 3)                  # n |n| less the loss, both times Et; over F4
            p.fop(6, 2, "*", 5)
            p.fop(12, 7, "*", 4)
            for d, a in ((7, 2), (5, 4), (13, 9)):
                p.fop(15, 6, "-", 12)
                p.fop_if("GT", d, a, "PASS")
            p.fop(9, 9, "+", 1)
            p.fop(10, 10, "+", 14)
        p.loop_hw(None, one, cnt=8)
        p.sti(0, 4, 13)
        p.sti(2, 4, 7)
    p.pair(body, keep=(1, 5, 7, 8, 9, 11, 13, 14))
    _at(p, 3, L.fast)                            # (the template's first words: used)
    p.pair(lambda: p.sti(0, 3, 5), keep=(5,))
    p.ld(4, L.fast + 4)
    p.ld(13, K["p0"])
    p.ld(3, K["p1"])
    p.ld(6, K["p2"])
    p.ld(7, K["p3"])
    p.fop(0, 7, "*", 5)
    p.fop(1, 6, "*", 4)
    p.if_(0, "GT", 1, lambda: p.fpass(13, 3))


def _place(p: Prog, K: dict) -> None:
    """R9 = the frame R9 inside the region: round a loop, else held to its ends. One copy (a leaf). Clobbers R0, R1, R12"""
    p.call("place", lambda: _place_leaf(p, K))


def _place_leaf(p: Prog, K: dict) -> None:
    p.ld(1, K["span"])

    def loop():
        P.tofloat(p, 0, 9)
        p.ld(12, K["inv"])
        p.fop(0, 0, "*", 12)
        p.trunc(0, 0)
        p.mul_ssi(0, 0, 1)
        p.iop(9, 9, "-", 0)
        p.ifz(9, "LT", lambda: p.iop(9, 9, "+", 1))
        p.if_(9, "GE", 1, lambda: p.iop(9, 9, "-", 1), kind="i")

    def once():
        p.ld(12, K["least"])
        p.iop(9, 9, "MAX", 12)
        p.ld(12, K["last"])
        p.iop(9, 9, "MIN", 12)
    p.ld(0, K["wrap"])
    p.ifz(0, "NE", loop, once)


def _copy(p: Prog, src: int, dst: int, n: int) -> None:
    """N words. Clobbers R0, R12, R13, I0, I3"""
    _at(p, 0, src)
    _at(p, 3, dst)
    p.loop_hw(n, lambda: (p.ldpost(0, 0), p.stpost(3, 0)), cnt=13)


def _squares(p: Prog, src: int, n: int) -> None:
    """F8 = the sum of N words' squares. Clobbers R0, R1, R12, R13, I0"""
    _at(p, 0, src)
    p.fconst(8, 0.0)

    def one():
        p.ldpost(0, 0)
        p.fop(1, 0, "*", 0)
        p.fop(8, 8, "+", 1)
    p.loop_hw(n, one, cnt=13)


def coarse(p: Prog, L) -> None:
    """stage 1 (K gb the grid): JOB start = DEC before the best of the LAGS places"""
    K, F = scratch(L), L.fast
    p.ld(9, JOB["a"])
    p.iconst(1, DEC)
    p.iconst(14, F + 4 * T_AT)
    p.iconst(15, POINTS)
    gather(p, L)
    _copy(p, F + 4 * T_AT, TEMPLATE, POINTS)
    p.ld(9, JOB["a"])
    p.ld(0, JOB["low"])
    p.iop(9, 9, "+", 0)
    _place(p, K)
    p.iconst(1, DEC)
    p.iconst(14, F + 4 * Z_AT)
    p.iconst(15, NZ)
    gather(p, L)
    _energies(p, L)
    # the numerators: the even places, then, every frame one word down, the odd ones
    for odd in (0, 1):
        if odd:
            _copy(p, F + 4 * (Z_AT + 1), F + 4 * Z_AT, NZ - 1)
        p.call("correlate", lambda: _correlate(p, L))
        _at(p, 0, F + 4 * PART_AT)
        _at(p, 3, F + 4 * (NUM_AT + odd))

        def total():
            p.ldpost(0, 0)
            p.ldpost(1, 0)
            p.fop(0, 0, "+", 1)
            p.stpost(3, 0, step=2)
        p.loop_hw(LAGS // 2, total, cnt=13)
    _losses(p, K)
    p.ld(0, JOB["low"])
    p.ld(9, JOB["high"])
    p.iop(9, 9, "-", 0)
    p.lsh(9, 9, -5)                              # the pairs of places up to high: LAGS / 2 at most
    p.iconst(12, 1)
    p.iop(8, 12, "+", 9)
    p.iconst(12, LAGS // 2)
    p.iop(8, 8, "MIN", 12)
    p.ld(11, K["floor"])
    _at(p, 0, F + 4 * NUM_AT)
    _at(p, 3, F + 4 * E_AT)
    PK.step(p, 3, 2)
    pick(p, L)
    p.trunc(9, 13)
    p.lsh(9, 9, 4)
    p.iconst(12, -DEC)
    p.iop(9, 12, "+", 9)
    p.ld(0, JOB["low"])
    p.iop(9, 9, "+", 0)

    def once():                                  # not before the region's start
        p.ld(1, JOB["a"])
        p.iconst(12, 0)
        p.iop(1, 12, "-", 1)
        p.iop(9, 9, "MAX", 1)
    p.ld(0, K["wrap"])
    p.ifz(0, "EQ", once)
    p.st(JOB["start"], 9)


def _energies(p: Prog, L) -> None:
    """JOB et the template's energy, E each place's (a running sum), K floor what keeps a silent place from winning"""
    K, F = scratch(L), L.fast
    _squares(p, F + 4 * T_AT, POINTS)
    p.st(JOB["et"], 8)
    _squares(p, F + 4 * Z_AT, POINTS)
    p.fpass(9, 8)                                # all the frames'
    _at(p, 0, F + 4 * Z_AT)
    _at(p, 1, F + 4 * (Z_AT + POINTS))
    _at(p, 3, F + 4 * E_AT)

    def one():
        p.ldpost(0, 0)
        p.stpost(3, 8)
        p.fop(2, 0, "*", 0)
        p.ldpost(1, 1)
        p.fop(3, 1, "*", 1)
        p.fop(8, 8, "-", 2)
        p.fop(8, 8, "+", 3)
        p.fop(9, 9, "+", 3)
    p.loop_hw(LAGS, one, cnt=13)
    p.ld(10, JOB["et"])
    p.fconst(12, 1e-3)
    p.fop(11, 10, "*", 12)
    p.fconst(12, 1e-4)
    p.fop(9, 9, "*", 12)
    p.fop(11, 11, "+", 9)
    p.fconst(12, FLOOR)
    p.fop(11, 11, "+", 12)
    p.st(K["floor"], 11)


def _losses(p: Prog, K: dict) -> None:
    """K p0, p1, F14 for `pick`: NEAR Et at REACH from the grid"""
    p.ld(10, JOB["et"])
    p.fconst(12, FLOOR)
    p.fop(10, 10, "+", 12)
    p.fconst(12, NEAR * DEC / REACH)
    p.fop(14, 10, "*", 12)                       # a place's
    p.ld(0, JOB["low"])
    P.tofloat(p, 1, 0)
    p.ld(2, K["gb"])
    p.fop(1, 1, "-", 2)
    p.fconst(12, 1.0 / DEC)
    p.fop(1, 1, "*", 12)
    p.fop(1, 1, "*", 14)
    p.st(K["p0"], 1)
    p.fop(1, 1, "+", 14)
    p.st(K["p1"], 1)
    p.fop(14, 14, "+", 14)


def _correlate(p: Prog, L) -> None:
    """PART = the template with the frames from each even word on, a pair of sums a place. Two places at once: a template pair with the
    frames' pair and the next one, which the next step uses again: a pair of products an instruction"""
    F = L.fast
    p.iconst(14, F + 4 * Z_AT)
    p.iconst(10, F + 4 * PART_AT)
    p.iconst(2, F + 4 * T_AT)
    p.iconst(3, POINTS // 4)
    p.fconst(7, 0.0)
    p.dup(3, 7)
    PK.step(p, 3, 2)

    def two():
        p.seti(0, 2)
        p.seti(3, 14)
        p.seti(5, 10)

        def body():
            p.fpass(8, 7)
            p.ldpost(0, 0, step=2)
            p.fpass(9, 7)
            p.ldpost(4, 3, step=2)
            p.fpass(13, 7)
            p.loop_hw(None, lambda: PK.run(p, (
                ("F12 = F0 * F4", "F9 = F9 + F13", "F5 = DM(I3, M3)"), ("F13 = F0 * F5", "F8 = F8 + F12", "F0 = DM(I0, M3)"),
                ("F12 = F0 * F5", "F9 = F9 + F13", "F4 = DM(I3, M3)"), ("F13 = F0 * F4", "F8 = F8 + F12", "F0 = DM(I0, M3)"))), cnt=3)
            p.fop(9, 9, "+", 13)
            p.sti(0, 5, 8)
            p.sti(2, 5, 9)
        p.pair(body, keep=(3, 7))
        p.iconst(12, 16)
        p.iop(14, 14, "+", 12)
        p.iop(10, 10, "+", 12)
    p.loop_r(15, LAGS // 4, two, one=11)


def fine(p: Prog, L) -> None:
    """stages 2 and 3 (JOB stage 1 and 2): half the points each; the second makes the voice's next jump"""
    K, F = scratch(L), L.fast
    p.ld(9, JOB["stage"])
    p.iconst(12, -1)
    p.iop(9, 9, "+", 12)
    p.lsh(0, 9, 2 + HALF.bit_length() - 1)
    p.iconst(12, TEMPLATE)
    p.iop(12, 12, "+", 0)
    p.seti(0, 12)
    _at(p, 3, F + 4 * T_AT)
    p.loop_hw(HALF, lambda: (p.ldpost(0, 0), p.stpost(3, 0)), cnt=13)
    p.lsh(9, 9, (DEC * HALF).bit_length() - 1)
    p.ld(0, JOB["a"])
    p.iop(9, 9, "+", 0)
    p.ld(0, JOB["start"])
    p.iop(9, 9, "+", 0)
    _place(p, K)
    p.iconst(1, 1)
    p.iconst(14, F + 4 * FZ_AT)
    p.iconst(15, NFZ)
    gather(p, L)
    _fine_sums(p, L)
    p.ld(9, JOB["stage"])
    p.iconst(12, 1)
    p.iop(9, 9, "+", 12)
    p.st(JOB["stage"], 9)
    p.iconst(12, STAGES)
    p.if_(9, "LT", 12, lambda: _copy(p, F + 4 * FS_AT, SUMS, 2 * FINE), lambda: _chosen(p, L), kind="i")


def _fine_sums(p: Prog, L) -> None:
    """FS = two places' sums at a time: a point to both lanes, their frames"""
    F = L.fast
    p.iconst(14, F + 4 * FZ_AT)
    p.iconst(10, F + 4 * FS_AT)
    p.iconst(2, F + 4 * T_AT)
    p.iconst(3, HALF)
    p.fconst(7, 0.0)
    p.dup(3, 7)
    PK.step(p, 3, DEC)

    def two():
        p.seti(1, 2)
        p.seti(3, 14)
        p.seti(5, 10)

        def body():
            p.fpass(8, 7)
            p.ldpost(0, 1)
            p.fpass(9, 7)
            p.fpass(13, 7)
            PK.issue(p, ("F4 = DM(I3, M3)",))
            p.loop_hw(None, lambda: PK.run(p, (
                ("F12 = F0 * F4", "F9 = F9 + F13", "F0 = DM(I1, M6)"), ("R1 = PASS R4",),
                ("F13 = F1 * F4", "F8 = F8 + F12", "F4 = DM(I3, M3)"))), cnt=3)
            p.fop(9, 9, "+", 13)
            p.sti(0, 5, 8)
            p.sti(2, 5, 9)
        p.pair(body, keep=(3, 7))
        p.iconst(12, 8)
        p.iop(14, 14, "+", 12)
        p.iconst(12, 16)
        p.iop(10, 10, "+", 12)
    p.loop_r(15, FINE // 2, two, one=11)


def _chosen(p: Prog, L) -> None:
    """both halves' sums, the best place, the voice's next jump"""
    K, F = scratch(L), L.fast
    _at(p, 0, SUMS)
    _at(p, 3, F + 4 * FS_AT)

    def add():
        p.ldpost(0, 0)
        p.ldi(1, 0, 3)
        p.fop(1, 1, "+", 0)
        p.stpost(3, 1)
    p.loop_hw(2 * FINE, add, cnt=13)
    p.iconst(0, 0)
    p.st(K["p0"], 0)
    p.st(K["p1"], 0)
    p.st(JOB["owner"], 0)
    p.fconst(14, 0.0)
    p.ld(10, JOB["et"])
    p.fconst(12, 1e-3)
    p.fop(11, 10, "*", 12)
    p.fconst(12, FLOOR)
    p.fop(11, 11, "+", 12)
    p.iconst(8, FINE // 2)
    _at(p, 0, F + 4 * FS_AT)
    _at(p, 3, F + 4 * (FS_AT + 2))
    PK.step(p, 3, 4)
    pick(p, L)
    p.trunc(9, 13)
    p.ld(0, JOB["start"])
    p.iop(9, 9, "+", 0)
    p.ld(0, JOB["high"])
    p.iop(9, 9, "MIN", 0)
    _vs(p, "new", 9)
    p.iconst(0, 1)
    _vs(p, "ready", 0)


def _when(p: Prog, K: dict) -> None:
    """for `target`: F5 the samples to the splice, F6 the head, F7 its rate, F8 the span. Clobbers R0, R1, R3, R4, R9, R12, R13"""
    _v(p, 0, "ph")
    P.tofloat(p, 0, 0)
    p.ld(5, K["grain"])
    p.fop(5, 5, "-", 0)
    p.ld(6, K["u"])
    P.tofloat(p, 6, 6)
    p.ld(0, K["f"])
    p.fop(6, 6, "+", 0)
    p.ld(7, K["rate"])
    p.ld(8, K["span"])
    P.tofloat(p, 8, 8)
    PM._recip_inline(p, 9, 7, 13)
    p.ld(4, K["fade"])
    p.fconst(12, 64.0)
    p.fop(4, 4, "+", 12)

    def early():                                 # the head's end comes first: a fade's length before it
        p.fop(1, 8, "-", 6)
        p.fop(1, 1, "*", 9)
        p.fop(1, 1, "-", 4)
        p.fop(5, 5, "MIN", 1)
    p.ld(3, K["wrap"])
    p.ifz(3, "EQ", early)

    def beats():                                 # the head comes to the attack before the grid does: the fade over by then
        _v(p, 0, "a0")
        _v(p, 1, "gd")
        p.fop(1, 1, "+", 0)
        p.ld(3, K["t"])
        p.fop(3, 3, "*", 1)
        p.fop(0, 0, "*", 7)
        p.if_(3, "LT", 0, lambda: (p.fop(1, 1, "*", 9), p.fop(1, 1, "-", 4), p.fop(5, 5, "MIN", 1)))
    p.ld(3, K["beats"])
    p.ifz(3, "NE", beats)


def _bounds(p: Prog, K: dict) -> None:
    """for `target`, BEATS: the attacks as they stand when the splice comes (F5) hold its places F0 .. F1 round the grid F2: the head comes
    to the next one at its time or later, and does not go back into the last one. Clobbers R3, R4, R6, R8, R9, R11, R12, R13"""
    _v(p, 3, "past")
    _v(p, 4, "a0")
    _v(p, 6, "a1")
    p.ld(9, K["t"])
    p.ld(8, K["fade"])
    p.fop(8, 8, "+", 5)
    p.fop(8, 8, "*", 9)                          # F8 the grid's way till the fade is over

    def second():
        p.fpass(3, 4)
        p.fpass(4, 6)
        p.if_(4, "LE", 8, lambda: (p.fpass(3, 4), p.fconst(4, BIG)))
    p.if_(4, "LE", 8, second)
    p.fop(11, 9, "*", 5)
    p.fop(11, 2, "-", 11)                        # + F11: from the grid now to a jump from the head then
    p.fop(3, 3, "+", 11)
    p.fconst(12, float(AFTER))
    p.fop(3, 3, "+", 12)
    p.fconst(12, REACH / 2.0)
    p.fop(12, 12, "+", 2)
    p.fop(3, 3, "MIN", 12)
    p.fop(0, 0, "MAX", 3)
    PM._recip_inline(p, 8, 9, 13)
    p.fop(8, 8, "*", 4)
    p.fop(8, 8, "-", 5)
    p.fconst(12, 0.0)
    p.fop(8, 8, "MAX", 12)
    p.fconst(12, float(ALONE))
    p.fop(8, 8, "MIN", 12)
    p.fop(8, 8, "*", 7)
    p.fop(4, 4, "+", 11)
    p.fop(4, 4, "-", 8)
    p.fop(1, 1, "MIN", 4)


def target(p: Prog, L, search) -> None:
    """The next splice of a voice that has none ready: when (F5 samples from now) and where to (JOB low .. high round K gb, as jumps from
    the head, which is at JOB a then). SEARCH when there is something to look for; else the jump is known already (0: the head goes on)"""
    K = scratch(L)
    p.call("st_when", lambda: _when(p, K))
    p.fconst(12, 0.0)
    p.fop(5, 5, "MAX", 12)
    p.fop(1, 7, "*", 5)
    p.fop(1, 1, "+", 6)
    p.trunc(9, 1)
    _place(p, K)
    p.st(JOB["a"], 9)
    P.tofloat(p, 10, 9)                          # F10 the head at the splice
    p.ld(4, K["t"])
    p.fop(1, 4, "-", 7)
    p.fop(1, 1, "*", 5)
    _v(p, 2, "gd")
    p.fop(2, 2, "+", 1)                          # F2 the grid then, from the head
    p.ld(3, K["wrap"])

    def round_():                                # round the loop the short way
        p.ld(0, K["inv"])
        p.fop(0, 0, "*", 2)
        p.iconst(1, 0)
        p.fix_by(0, 0, 1)
        P.tofloat(p, 0, 0)
        p.fop(0, 0, "*", 8)
        p.fop(2, 2, "-", 0)
        _v(p, 1, "gd")
        p.fop(1, 1, "-", 0)
        _vs(p, "gd", 1)
    p.ifz(3, "NE", round_)
    p.st(K["gb"], 2)
    p.fconst(12, float(REACH))
    p.fop(0, 2, "-", 12)                         # F0 low
    p.fop(1, 2, "+", 12)                         # F1 high (F10: no jump goes further back)

    def short():                                 # nothing of it is by the grid: the last places before that end, still searched
        p.fconst(12, float(REACH))
        p.fop(0, 1, "-", 12)
        p.fop(0, 0, "MAX", 10)
        p.fop(1, 1, "MAX", 10)

    def region():                                # two fades before the end, or what the grid has left
        PM._recip_inline(p, 9, 4, 13)
        p.fop(11, 8, "-", 10)
        p.fop(3, 11, "-", 2)
        p.fop(3, 3, "*", 9)
        p.fconst(12, 128.0)
        p.ld(6, K["fade"])
        p.fop(6, 6, "+", 6)
        p.fop(6, 6, "+", 12)                     # (a new head's fade in and its fade out, and a little)
        p.fop(3, 3, "MIN", 6)
        p.fconst(12, 0.0)
        p.fop(3, 3, "MAX", 12)
        p.fop(10, 12, "-", 10)                   # the region's start
        p.fop(3, 3, "*", 7)
        p.fop(11, 11, "-", 3)
        p.fop(1, 1, "MIN", 11)
        p.fop(0, 0, "MAX", 10)
    p.ld(3, K["wrap"])
    p.ifz(3, "EQ", region, lambda: p.fconst(10, -BIG))
    p.ld(3, K["beats"])
    p.ifz(3, "NE", lambda: p.call("st_bounds", lambda: _bounds(p, K)))
    p.if_(1, "LT", 0, short)

    def known():                                 # R9 the jump
        _vs(p, "new", 9)
        p.iconst(0, 1)
        _vs(p, "ready", 0)

    def move():
        p.trunc(9, 1)
        p.st(JOB["high"], 9)
        p.trunc(2, 0)
        p.st(JOB["low"], 2)
        p.fop(3, 1, "-", 0)
        p.fconst(12, LEAST)
        p.if_(3, "GE", 12, search, known)

    def go_on():
        p.iconst(9, 0)
        known()
    p.fconst(12, 0.0)                            # is the head outside of what is allowed, on either side? (by a rounding: no)
    p.fop(3, 12, "-", 1)
    p.fop(3, 3, "MAX", 0)
    p.fconst(12, 1.0)
    p.if_(3, "GT", 12, move, go_on)


def stage(p: Prog, L) -> None:
    """this block's part of the search, if it is this voice's turn"""
    C = L.C

    def search():
        p.ld(0, C["t"])
        p.iconst(12, 1)
        p.iop(0, 12, "+", 0)
        p.st(JOB["owner"], 0)
        p.iconst(0, 1)
        p.st(JOB["ran"], 0)
        p.st(JOB["stage"], 0)
        coarse(p, L)

    def ask():
        _v(p, 0, "ph")
        p.iconst(12, ASK)
        p.if_(0, "GE", 12, lambda: target(p, L, search), kind="i")

    def idle():
        _v(p, 0, "ready")
        p.ifz(0, "EQ", ask)

    def free():
        p.ld(0, JOB["ran"])
        p.ifz(0, "EQ", lambda: (p.ld(0, JOB["owner"]), p.ifz(0, "EQ", idle)))

    def run():
        p.iconst(0, 1)
        p.st(JOB["ran"], 0)
        fine(p, L)
    p.ld(0, C["t"])
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.ld(1, JOB["owner"])
    p.if_(0, "EQ", 1, run, free, kind="i")


# -- the block -------------------------------------------------------------------------------------------------------------------
def _drop(p: Prog, L) -> None:
    """no jump is ready, and a search of this voice's is no one's. Clobbers R0, R1, R12"""
    p.iconst(0, 0)
    _vs(p, "ready", 0)
    p.ld(0, L.C["t"])
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.ld(1, JOB["owner"])
    p.if_(0, "EQ", 1, lambda: (p.iconst(0, 0), p.st(JOB["owner"], 0)), kind="i")


def _fresh(p: Prog, L) -> None:
    """a new note's grain begins: on its own head, no second one; the old note's search is no one's, its attacks neither"""
    _drop(p, L)
    p.iconst(0, 0)
    _vs(p, "old", 0)
    p.fconst(0, -BIG)
    _vs(p, "hstep", 0)


def _algo(p: Prog, L) -> None:
    """ALGO's word (any but BEATS' and PADS' own: SMOOTH) into the block's K words. A voice on another one begins BEATS' finder anew when it
    comes to it"""
    C, K = L.C, scratch(L)
    p.ld(9, C["t"])
    PP.t146(p, 10, 9)
    PP.half(p, 8, PM.frame_offset(SM.RECORDS[SM.ALGO_REC][0]), 10)
    p.iconst(5, 0)
    p.fconst(6, float(GRAIN))
    p.fconst(7, float(FADE))
    p.fconst(9, 1.0 / FADE)
    p.iconst(12, SM.algo_word("PADS"))
    p.if_(8, "EQ", 12, lambda: (p.fconst(6, float(PADS_GRAIN)), p.fconst(7, float(PADS_FADE)), p.fconst(9, 1.0 / PADS_FADE)), kind="i")
    for name in AS_BEATS:
        p.iconst(12, SM.algo_word(name))
        p.if_(8, "EQ", 12, lambda name=name: p.iconst(5, BEATS_K.get(name, 1)), kind="i")
    p.ifz(5, "EQ", lambda: (p.fconst(0, TURNED), _vs(p, "hstep", 0)))
    for w, d in (("beats", 5), ("grain", 6), ("fade", 7), ("fi", 9)):
        p.st(K[w], d)


def setup(p: Prog, L) -> None:
    """the block's K words from the voice"""
    C, K = L.C, scratch(L)
    _v(p, 0, "ready")
    p.ifz(0, "LT", lambda: _fresh(p, L))
    p.call("st_algo", lambda: _algo(p, L))
    # LEV, with a take's make-up (as program.render's; no other: the two taps' weights sum to 1)
    p.ld(0, C["lev"])
    P.v(p, 9, "sla")
    p.lsh(9, 9, 1)
    p.ifz(9, "LT", lambda: (p.fconst(12, SM.TAKE_HEAD), p.fop(0, 0, "*", 12)))
    P.main_makeup(p, L, 0)
    p.st(C["tmp"], 0)
    P.v(p, 4, "lo")
    P.v(p, 5, "hi")
    p.iop(6, 5, "-", 4)
    p.st(K["span"], 6)
    P.tofloat(p, 10, 6)
    PM._recip_inline(p, 9, 10, 13)
    p.st(K["inv"], 9)
    p.iconst(12, -1)
    p.iop(0, 12, "+", 6)
    p.st(K["last"], 0)
    P.v(p, 7, "mode")
    p.iconst(8, 0)
    for loops in (1, 2):
        p.iconst(12, loops)
        p.if_(7, "EQ", 12, lambda: p.ipass(8, 6), kind="i")
    p.st(K["wrap"], 8)
    # a frame's bytes (R0), the region's first frame (R2), the head's place (R9), the slot's first frame from there (R1)
    p.iconst(0, 4)
    P.v(p, 1, "fmt")
    p.iconst(12, SM.FMT_I16)
    p.if_(1, "EQ", 12, lambda: p.iconst(0, 2), kind="i")
    P.v(p, 9, "pos")

    def fwd():
        p.iop(9, 9, "-", 4)
        p.iconst(12, 0)
        p.iop(1, 12, "-", 4)
        p.mul_ssi(2, 4, 0)

    def rev():
        p.iconst(12, -1)
        p.iop(2, 12, "+", 5)
        p.iop(9, 2, "-", 9)
        P.v(p, 1, "frames")
        p.iop(1, 5, "-", 1)
        p.mul_ssi(2, 2, 0)
        p.iconst(12, 0)
        p.iop(0, 12, "-", 0)
    p.iconst(12, 2)
    p.if_(7, "GE", 12, fwd, rev, kind="i")
    p.st(K["least"], 1)
    p.st(K["step"], 0)
    P.v(p, 12, "base")
    p.iop(2, 12, "+", 2)
    p.st(K["org"], 2)
    p.iop(9, 9, "MAX", 1)
    p.st(K["u"], 9)
    p.ld(8, K["wrap"])                         # (a loop made shorter under its note)
    p.ld(1, K["span"])
    p.ifz(8, "NE", lambda: p.if_(9, "GE", 1, lambda: (_place(p, K), p.st(K["u"], 9)), kind="i"))
    P.v(p, 0, "frac")
    p.st(K["f"], 0)
    # frames a sample: the head's (never past the region in one step), the grid's
    p.ld(0, C["rate"])
    p.fconst(12, 1e-3)
    p.fop(0, 0, "MAX", 12)
    p.fconst(12, RATE_MAX)
    p.fop(0, 0, "MIN", 12)
    p.fop(0, 0, "MIN", 10)
    p.st(K["rate"], 0)
    p.ld(0, C["sr"])
    p.fconst(12, T_MIN)
    p.fop(0, 0, "MAX", 12)
    p.fconst(12, T_MAX)
    p.fop(0, 0, "MIN", 12)
    p.st(K["t"], 0)


def ends(p: Prog, L) -> None:
    """V['fade'] = 1 when this block is the voice's last: a retrigger's old note, or, not looping, the head or the grid at the region's end
    within 64 samples (the DT2's look-ahead). K near = 1 when the head's end is so near that a waiting jump should come now"""
    C, K = L.C, scratch(L)
    p.fconst(0, 1.0)
    P.vs(p, "fg", 0)
    p.ld(0, C["kill"])
    P.vs(p, "fade", 0)
    p.iconst(0, 0)
    p.st(K["near"], 0)

    def once():
        p.ld(8, K["u"])
        P.tofloat(p, 8, 8)
        p.ld(0, K["f"])
        p.fop(8, 8, "+", 0)
        p.ld(6, K["span"])
        P.tofloat(p, 6, 6)
        p.ld(1, K["rate"])
        p.fconst(2, 64.0)
        p.fop(3, 1, "*", 2)
        p.fop(3, 3, "+", 8)

        def last():
            p.iconst(0, 1)
            P.vs(p, "fade", 0)
        p.if_(3, "GE", 6, last)
        _v(p, 0, "gd")
        p.fop(3, 8, "+", 0)
        p.ld(0, K["t"])
        p.fop(0, 0, "*", 2)
        p.fop(3, 3, "+", 0)
        p.if_(3, "GE", 6, last)
        p.ld(4, K["fade"])
        p.fop(2, 4, "+", 2)
        p.fop(3, 1, "*", 2)
        p.fop(3, 3, "+", 8)
        p.if_(3, "GE", 6, lambda: (p.iconst(0, 1), p.st(K["near"], 0)))
    p.ld(0, K["wrap"])
    p.ifz(0, "EQ", once)


def _scan_at(p: Prog, L) -> None:
    """BEATS: R15 the points the finder reads this block (SCAN; 0: far enough ahead, or two attacks wait), R9 the frame of the first, R10
    the frames from one to the next (8 above two frames a sample), R14 where they go"""
    K = scratch(L)

    def begin():
        p.fconst(1, BIG)
        for w in ("a0", "a1"):
            _vs(p, w, 1)
        _vs(p, "past", 0)                        # (a new note's: none; turned on under a note: here, so APART frames only listened to)
        p.fconst(1, 0.0)
        _vs(p, "scan", 1)
    _v(p, 0, "hstep")
    p.ifz(0, "LT", begin, kind="f")
    p.iconst(15, 0)
    p.iconst(14, L.fast)
    _v(p, 4, "scan")
    _v(p, 5, "a1")
    _v(p, 0, "gd")
    p.fop(0, 0, "+", 4)
    p.ld(1, K["f"])
    p.fop(0, 0, "+", 1)
    p.trunc(9, 0)
    p.ld(0, K["u"])
    p.iop(9, 9, "+", 0)
    p.iconst(10, 4)
    p.ld(0, K["t"])
    p.fconst(12, 2.0)
    p.if_(0, "GT", 12, lambda: p.iconst(10, 8))
    p.st(K["every"], 10)
    p.fconst(12, float(LOOK))
    p.fconst(6, SOME)
    p.if_(4, "LE", 12, lambda: p.if_(5, "GT", 6, lambda: p.iconst(15, SCAN)))


def _scanned(p: Prog, L) -> None:
    """the finder on the points at R14: the largest step between two and the largest point against the largest of late. R14 = 1: an attack
    is the next one now"""
    K = scratch(L)
    p.seti(0, 14)
    p.fconst(5, 0.0)
    p.fconst(6, 0.0)
    p.ldpost(1, 0)

    def most():
        p.ldpost(0, 0)
        p.fop(2, 0, "-", 1)
        p.fabs_(2, 2)
        p.fop(5, 5, "MAX", 2)
        p.fabs_(3, 0)
        p.fop(6, 6, "MAX", 3)
        p.fpass(1, 0)
    p.loop_hw(SCAN - 1, most, cnt=12)
    _v(p, 7, "hstep")
    _v(p, 8, "hsize")
    p.ifz(7, "LT", lambda: (p.fpass(7, 5), p.fpass(8, 6)), kind="f")     # (the first: its start is the note's own)
    p.iconst(15, 0)

    def over(most_, late, least, g):
        p.fconst(12, OVER)
        p.fop(9, late, "*", 12)
        p.fconst(12, least)
        p.fop(9, 9, "+", 12)
        p.if_(most_, "GT", 9, lambda: (p.iconst(15, 1), p.fconst(3, g), p.fpass(4, most_)))
    over(6, 8, SIZE_LEAST, 0.0)
    over(5, 7, STEP_LEAST, 1.0)
    _v(p, 9, "a0")
    p.fconst(12, SOME)
    p.if_(9, "GT", 12, lambda: _v(p, 9, "past"))
    _v(p, 11, "scan")
    p.fop(9, 11, "-", 9)
    p.fconst(12, float(APART))
    p.if_(9, "LE", 12, lambda: p.iconst(15, 0))
    p.ld(10, K["every"])
    P.tofloat(p, 10, 10)
    p.iconst(12, 4 * (SCAN - 1))
    p.iop(14, 14, "+", 12)
    p.seti(0, 14)
    p.iconst(14, 0)

    def hit():                                   # from the last point back: the first over ONSET of the largest
        p.fconst(12, ONSET)
        p.fop(4, 4, "*", 12)
        p.fconst(9, float(SCAN - 1))
        p.fpass(13, 9)
        p.fconst(15, 1.0)
        p.ldpost(0, 0, step=-1)

        def back():
            p.ldpost(1, 0, step=-1)
            p.fop(2, 1, "*", 3)
            p.fop(2, 0, "-", 2)
            p.fabs_(2, 2)
            p.fop(2, 2, "-", 4)
            p.fop_if("GT", 13, 9, "PASS")
            p.fpass(0, 1)
            p.fop(9, 9, "-", 15)
        p.loop_hw(SCAN - 1, back, cnt=12)
        p.fop(13, 13, "*", 10)
        p.fop(13, 13, "+", 11)
        p.fconst(12, float(EARLY))
        p.fop(13, 13, "-", 12)
        _v(p, 0, "a0")
        p.fconst(12, SOME)
        p.if_(0, "GT", 12, lambda: (_vs(p, "a0", 13), p.iconst(14, 1)), lambda: _vs(p, "a1", 13))
    p.ifz(15, "NE", hit)
    p.fconst(12, HOLD)
    for w, most_, late in (("hstep", 5, 7), ("hsize", 6, 8)):
        p.fop(late, late, "*", 12)
        p.fop(late, late, "MAX", most_)
        _vs(p, w, late)
    p.fconst(12, SCAN - 1.0)
    p.fop(10, 10, "*", 12)
    p.fop(10, 10, "+", 11)
    _vs(p, "scan", 10)


def _beats(p: Prog, L) -> None:
    """BEATS, a block: the finder's points (R15 of them at R14), the attack that has passed, the jump that lands on the one that comes. R15
    = 1: that jump is now, R8 frames, F13 1 / its fade"""
    K = scratch(L)
    p.ifz(15, "NE", lambda: _scanned(p, L), lambda: p.iconst(14, 0))
    _v(p, 4, "a0")

    def passed():
        _vs(p, "past", 4)
        _v(p, 4, "a1")
        _vs(p, "a0", 4)
        p.fconst(1, BIG)
        _vs(p, "a1", 1)
        p.iconst(14, 1)
    p.ifz(4, "LE", passed, kind="f")
    p.iconst(15, 0)
    p.ld(7, K["t"])

    def near():
        PM._recip_inline(p, 5, 7, 13)
        p.fop(5, 5, "*", 4)                      # F5 the samples till then
        p.ld(1, K["rate"])
        p.fop(1, 1, "*", 5)
        _v(p, 0, "gd")
        p.fop(0, 0, "+", 4)
        p.fop(0, 0, "-", 1)
        p.iconst(1, 0)
        p.fix_by(8, 0, 1)
        p.fconst(13, 1.0 / LAND)
        p.fconst(12, float(LAND))
        p.if_(5, "LT", 12, lambda: p.fconst(13, 1.0 / 32))
        p.iop(0, 8, "MAX", 1)
        p.iop(1, 1, "-", 8)
        p.iop(0, 0, "MAX", 1)                    # as far as that, either way
        p.iconst(12, 1)
        p.if_(0, "GT", 12, lambda: (p.iconst(15, 1), p.iconst(14, 1)), kind="i")
    p.fconst(12, LAND + 32.0)
    p.fop(5, 7, "*", 12)
    p.fconst(12, 48.0)
    p.fop(6, 7, "*", 12)
    _v(p, 0, "old")
    p.ifz(0, "EQ", lambda: p.if_(4, "LT", 5, lambda: p.if_(4, "GE", 6, near)))
    p.ifz(14, "NE", lambda: _drop(p, L))         # (a jump found without knowing of the next attack is no use)


def _due(p: Prog, L) -> None:
    """R15 = 1: the grain is over and its jump is ready, R8 frames, F13 1 / its fade; else 0"""
    K = scratch(L)
    p.iconst(15, 0)
    _v(p, 8, "new")
    _v(p, 4, "ph")
    P.tofloat(p, 4, 4)


    def faded():
        p.ld(5, K["near"])
        p.ld(6, K["grain"])
        p.if_(4, "GE", 6, lambda: p.iconst(5, 1))

        def beats():                             # the head at an attack before its time: now. No time for a fade before it: go on to it
            _v(p, 4, "a0")
            _v(p, 0, "gd")
            p.fop(0, 0, "+", 4)
            p.ld(7, K["fade"])
            p.fconst(12, 64.0)
            p.fop(1, 7, "+", 12)
            p.ld(6, K["rate"])
            p.fop(1, 1, "*", 6)
            p.if_(0, "LE", 1, lambda: p.iconst(5, 1))
            p.fconst(12, LAND + 32.0)
            p.fop(7, 7, "+", 12)
            p.ld(6, K["t"])
            p.fop(7, 7, "*", 6)
            p.if_(4, "LT", 7, lambda: p.ifz(8, "NE", lambda: p.iconst(5, 0)))
        p.ld(0, K["beats"])
        p.ifz(0, "NE", beats)
        p.ifz(5, "NE", lambda: p.iconst(15, 1))
    _v(p, 0, "ready")
    _v(p, 1, "old")
    p.ld(7, K["fade"])
    p.ld(13, K["fi"])
    p.ifz(0, "GT", lambda: p.if_(4, "GE", 7, lambda: p.ifz(1, "EQ", faded)))


def jump(p: Prog, L) -> None:
    """a jump, when one is due (BEATS: on to an attack; the grain's end, when its jump is ready): the head goes on there, the old one fades"""
    K = scratch(L)

    def finder():
        p.call("st_scan_at", lambda: _scan_at(p, L))
        p.ifz(15, "NE", lambda: (_place(p, K), p.ipass(1, 10), gather(p, L)))

    def beats():
        if L.hits:                               # 2.1.1: HITS with its table: the attacks are the table's (dnfw.sampler.hitsplay)
            from . import hitsplay
            hitsplay.forward(p, L, 0)
            p.ifz(0, "NE", lambda: p.call("st_hits_attacks", lambda: hitsplay.attacks(p, L)), finder)
        else:
            finder()
        p.call("st_beats", lambda: _beats(p, L))

    def go():
        _vs(p, "fi", 13)
        p.ld(9, K["u"])
        p.ipass(7, 9)
        p.iop(9, 9, "+", 8)
        _place(p, K)
        p.st(K["u"], 9)
        p.iop(0, 9, "-", 7)
        p.ld(1, K["wrap"])
        p.ifz(1, "NE", lambda: p.ipass(0, 8))    # (round a loop: as far as it went)
        _vs(p, "old", 0)
        P.tofloat(p, 0, 0)
        _v(p, 1, "gd")
        p.fop(1, 1, "-", 0)
        _vs(p, "gd", 1)
        p.iconst(0, 0)
        _vs(p, "ph", 0)
        _vs(p, "ready", 0)
    def due():
        p.call("st_due", lambda: _due(p, L))

    def next_():                                 # 2.1.1: ONSET with its table: its leash, not the search's jump
        from . import onsetplay
        onsetplay.on(p, L, 0)
        p.ifz(0, "NE", lambda: onsetplay.leash(p, L), due)
    p.iconst(15, 0)
    p.ld(0, K["beats"])
    p.ifz(0, "NE", beats)
    p.ifz(15, "EQ", next_ if L.hits else due)
    p.ifz(15, "NE", go)


def _clock(p: Prog, K: dict) -> None:
    """the block is over: the grain's clock (at its fade's end the old head goes), the grid, BEATS' places from it"""
    _v(p, 4, "ph")
    p.iconst(12, 32)
    p.iop(4, 12, "+", 4)
    _vs(p, "ph", 4)
    P.tofloat(p, 4, 4)
    _v(p, 0, "fi")
    p.fop(4, 4, "*", 0)
    p.fconst(12, 1.0)
    p.if_(4, "GE", 12, lambda: (p.iconst(0, 0), _vs(p, "old", 0)))
    p.ld(4, K["t"])
    p.ld(1, K["rate"])
    p.fop(0, 4, "-", 1)
    p.fconst(12, 32.0)
    p.fop(0, 0, "*", 12)
    _v(p, 1, "gd")
    p.fop(1, 1, "+", 0)
    _vs(p, "gd", 1)

    def beats():
        p.fop(4, 4, "*", 12)
        for w in ("a0", "a1", "past", "scan"):
            _v(p, 1, w)
            p.fop(1, 1, "-", 4)
            _vs(p, w, 1)
    p.ld(0, K["beats"])
    p.ifz(0, "NE", beats)


def read(p: Prog, L) -> None:
    """OUT = the head, and the old one while it fades; the head's place after the block"""
    K = scratch(L)
    _at(p, 3, L.fast + 4 * OUT_AT)
    p.fconst(0, 0.0)
    p.fconst(1, 0.0)
    p.loop_hw(32, lambda: (p.stpost(3, 0), p.stpost(3, 1)), cnt=13)

    def gain():                                  # F15 the head's at the block's first sample
        _v(p, 4, "ph")
        P.tofloat(p, 4, 4)
        p.fconst(12, 0.5)
        p.fop(4, 4, "+", 12)
        _v(p, 13, "fi")
        p.fop(15, 4, "*", 13)

    def both():
        gain()
        p.fconst(12, 1.0)
        p.fop(15, 12, "-", 15)
        p.ld(9, K["u"])
        _v(p, 0, "old")
        p.iop(9, 9, "-", 0)
        p.ld(1, K["wrap"])
        p.ifz(1, "NE", lambda: _place(p, K))
        p.ld(12, K["least"])
        p.iop(9, 9, "MAX", 12)
        p.fconst(12, 0.0)
        _v(p, 13, "fi")
        p.fop(13, 12, "-", 13)
        head(p, L)
        gain()
    p.fconst(15, 1.0)
    p.fconst(13, 0.0)
    _v(p, 0, "old")
    p.ifz(0, "NE", both)
    p.ld(9, K["u"])
    head(p, L)
    p.ld(9, K["p0"])
    p.ld(0, K["p1"])
    P.vs(p, "frac", 0)
    p.ld(1, K["span"])
    p.ld(0, K["wrap"])
    p.ifz(0, "NE", lambda: p.if_(9, "GE", 1, lambda: p.iop(9, 9, "-", 1), kind="i"))

    def rev():
        P.v(p, 8, "hi")
        p.iconst(12, -1)
        p.iop(8, 8, "+", 12)
        p.iop(9, 8, "-", 9)
    P.v(p, 7, "mode")
    p.iconst(12, 2)
    p.if_(7, "GE", 12, lambda: (P.v(p, 0, "lo"), p.iop(9, 9, "+", 0)), rev, kind="i")
    P.vs(p, "pos", 9)
    p.call("st_clock", lambda: _clock(p, K))


def out(p: Prog, L) -> None:
    """OUT with LEV into the track's buffer, as the other machines' (their fades, a retrigger's sum, a stereo sample's right side)"""
    C, o = L.C, L.fast + 4 * OUT_AT
    P.buffer(p, L)
    p.ld(2, C["tmp"])
    p.iconst(6, 32)

    def mono():
        p.geti(10, 4)
        p.ld(9, C["add"])
        p.ifz(9, "NE", lambda: p.iconst(10, L.fast + FR.W_OFF))
        p.st(C["n"], 10)
        p.seti(3, 10)
        _at(p, 0, o)

        def one():
            p.ldpost(0, 0)
            p.ldpost(1, 0)
            p.fop(0, 0, "+", 1)
            p.fop(0, 0, "*", 2)
            p.stpost(3, 0)
        p.loop_hw(None, one, cnt=6)
        PK.step(p, 4, 1)
        FR.shared(p, L, "tail", lambda: FR.tail(p, L))

    def stereo():
        p.dup(2, 6)
        _at(p, 0, o)
        _at(p, 3, o)

        def one():
            p.ldpost(0, 0, step=2)
            p.fop(0, 0, "*", 2)
            p.stpost(3, 0, step=2)
        p.pair(lambda: p.loop_hw(None, one, cnt=6), keep=(2, 6))
        FR.shared(p, L, "split", lambda: pair.split(p, L))
    if not L.right:
        mono()
        return
    P.v(p, 0, "fmt")
    p.iconst(12, SM.FMT_I16S)
    p.if_(0, "EQ", 12, stereo, mono, kind="i")


def tables(p: Prog, L) -> None:
    """2.1.1: a HITS or ONSET voice's table, kept and built (dnfw.sampler.hitsrun), after its output (its L1 scratch is the builder's
    then)"""
    from . import hitsrun
    p.ld(0, scratch(L)["beats"])
    p.iconst(12, BEATS_K["HITS"])
    p.if_(0, "GE", 12, lambda: hitsrun.table(p, L), kind="i")


def hits_play(p: Prog, L) -> None:
    """2.1.1: a HITS voice's grains and expander on OUT, and a voice's fading out of them after a turn of ALGO (hitsplay.play)"""
    from . import hitsplay
    hitsplay.play(p, L)


def searched(p: Prog, L) -> None:
    """the search's stage (`stage`), but for an ONSET voice with its table (2.1.1: its leash has no search)"""
    if not L.hits:
        stage(p, L)
        return
    from . import onsetplay
    onsetplay.on(p, L, 0)
    p.ifz(0, "EQ", lambda: stage(p, L))


def render(p: Prog, L) -> None:
    """the voice's block"""
    def block():
        setup(p, L)
        p.call("st_ends", lambda: ends(p, L))
        p.ld(0, L.C["kill"])
        p.ifz(0, "EQ", lambda: (jump(p, L), searched(p, L)))
        read(p, L)
        if L.hits:
            hits_play(p, L)
        out(p, L)
        if L.hits:
            tables(p, L)
        p.iconst(0, 0)
        P.vs(p, "fin", 0)
        P.v(p, 0, "fade")
        p.ifz(0, "NE", lambda: (p.iconst(0, 0), P.vs(p, "on", 0)))
    pair.out_of_line(p, "stretch", block, SPAN)
