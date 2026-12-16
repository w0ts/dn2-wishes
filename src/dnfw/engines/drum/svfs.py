"""opt16-drum (2026-12-14): the hats' and the cymbal's stmlib Svfs as straight-line multifunction code, bit for bit.

The sample loops called plaits_drumkit.svf once a filter (its words through I1, set by snare._ptr each time: four
instructions, then the call and its return), and moved the input and the outputs through registers around each call.
Here each type's filters and the products that read them are one list of operations (a template on value names) that
dnfw.mnm.sched packs into multifunction instructions, each state word read and written through I0, which the loop's
caller points at state word 40 once a half (`point`). The operations are plaits_drumkit.svf's, one for one, with the
same operands in the same order (an addition's operands may be swapped by the scheduler: IEEE addition commutes, bit
for bit), so every output and every state word is the same as the calls gave:

    a = r s1; hp = x - a; b = g s1; hp = hp - b; hp = hp - s2; hp = hp h; c = g hp; bp = c + s1; s1 = c + bp;
    d = g bp; lp = d + s2; s2 = d + lp

Independent filters (the cymbal's three on one input; the hats' high-pass and low band) interleave. The registers
of each template are a map (CYM_REGS, HAT1_REGS, HAT2_REGS) found by a search over the schedule's length
(scratch, not committed: greedy colourings of the template's interference in program order, the shortest schedule
kept); any map that respects the interference gives the same values, only the length differs.
"""

from __future__ import annotations

from ...mnm.sched import Sched
from ...md import core as MK
from ...perc.dsl import Prog

BASE = 40                                        # I0 = state word 40's address: words 8..71 within reach (-32..31)


def point(p: Prog) -> None:
    """I0 = state word BASE's address (unbiased). Clobbers R12, R13."""
    p.iconst(13, p.ioff(3, 4 * (MK.S0 + BASE)))
    p.geti(12, 3)
    p.iop(13, 12, "+", 13)
    p.seti(0, 13)


def _w(word: int) -> int:
    k = word - BASE
    assert -32 <= k < 32, word
    return k


def svf_ops(base: int, x: str, tag: str) -> list:
    """one Svf at state word BASE on the value X: plaits_drumkit.svf's operations, values named <v><TAG>"""
    n = lambda v: f"{v}{tag}"
    w = _w(base)
    return [("ld", n("g"), w + 0), ("ld", n("r"), w + 1), ("ld", n("s1"), w + 3),
            ("*", n("a"), n("r"), n("s1")),
            ("-", n("hp1"), x, n("a")),
            ("*", n("b"), n("g"), n("s1")),
            ("-", n("hp2"), n("hp1"), n("b")),
            ("ld", n("s2"), w + 4),
            ("-", n("hp3"), n("hp2"), n("s2")),
            ("ld", n("h"), w + 2),
            ("*", n("hp"), n("hp3"), n("h")),
            ("*", n("c"), n("g"), n("hp")),
            ("+", n("bp"), n("c"), n("s1")),
            ("+", n("s1n"), n("c"), n("bp")),
            ("st", w + 3, n("s1n")),
            ("*", n("d"), n("g"), n("bp")),
            ("+", n("lp"), n("d"), n("s2")),
            ("+", n("s2n"), n("d"), n("lp")),
            ("st", w + 4, n("s2n"))]


def cym_template(A: int, B: int, C: int, WA: int, WB: int) -> list:
    """the cymbal's three on x (F8): bell = bpA WA + bpB WB (F7), body = bpC rC (F4)"""
    return (svf_ops(A, "x", "A") + svf_ops(B, "x", "B") + svf_ops(C, "x", "C") +
            [("ld", "wa", _w(WA)), ("*", "bell1", "bpA", "wa"),
             ("ld", "wb", _w(WB)), ("*", "bell2", "bpB", "wb"),
             ("+", "bell", "bell1", "bell2"),
             ("*", "body", "bpC", "rC")])


CYM_FIXED = {"x": 8, "bell": 7, "body": 4}
CYM_FREE = (0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13, 14, 15)      # F8 (x) and F9 (the noise) are kept
CYM_KEEP = ("x", "bell", "body")


def hat1_template(B: int, HPG: int, BPG: int, G2: int) -> list:
    """the hats' band on pre (F8): F15 = (bp BPG + hp HPG) G2 (the soft clip's input)"""
    return (svf_ops(B, "pre", "B") +
            [("ld", "hpg", _w(HPG)), ("*", "t1", "hpB", "hpg"),
             ("ld", "bpg", _w(BPG)), ("*", "t2", "bpB", "bpg"),
             ("+", "s", "t2", "t1"),
             ("ld", "g2", _w(G2)), ("*", "clip", "s", "g2")])


HAT1_FIXED = {"pre": 8, "clip": 15}
HAT1_FREE = tuple(range(16))
HAT1_KEEP = ("clip",)


def hat2_template(H: int, L: int, TY: int, TX: int, LOWB: int) -> list:
    """the hats' high-pass on y v and low band on x after the VCA (v in F6): T_Y = hp, F4 = hp + bp LOWB v"""
    return ([("ld", "y", _w(TY)), ("*", "yv", "y", "v")] + svf_ops(H, "yv", "H") +
            [("st", _w(TY), "hpH"), ("ld", "xl", _w(TX))] + svf_ops(L, "xl", "L") +
            [("ld", "lowb", _w(LOWB)), ("*", "lb1", "bpL", "lowb"), ("*", "lb2", "lb1", "v"),
             ("+", "out", "hpH", "lb2")])


HAT2_FIXED = {"v": 6, "out": 4}
HAT2_FREE = tuple(range(16))
HAT2_KEEP = ("out",)


def live(tpl: list, keep) -> dict:
    """value -> (defined at, last read at): a value read before any write is a live-in (-1); KEEP's live to the end"""
    d, u = {}, {}
    for j, o in enumerate(tpl):
        reads = (o[2],) if o[0] == "st" else () if o[0] == "ld" else o[2:]
        for v in reads:
            d.setdefault(v, -1)
            u[v] = j
        if o[0] != "st":
            d.setdefault(o[1], j)
    end = len(tpl)
    return {v: (d[v], end if v in keep else u.get(v, d[v])) for v in d}


def check(tpl: list, regs: dict, fixed: dict, free, keep) -> None:
    """every value has a register; the fixed ones theirs; the others among FREE; no two values live at once share
    one (a value written by the instruction that last reads another may take its register)"""
    lv = live(tpl, keep)
    for v, r in fixed.items():
        assert regs[v] == r, (v, regs[v], r)
    for v in lv:
        assert v in regs, v
        assert v in fixed or regs[v] in free, (v, regs[v])
    vs = sorted(lv)
    for i, a in enumerate(vs):
        for b in vs[i + 1:]:
            if regs[a] != regs[b]:
                continue
            (da, ua), (db, ub) = lv[a], lv[b]
            assert ua <= db or ub <= da, f"{a} and {b} share F{regs[a]} while both live"


def sched(tpl: list, regs: dict, i: int = 0, pairs: bool = True) -> Sched:
    s = Sched(pairs=pairs)
    for o in tpl:
        if o[0] == "ld":
            s.ld(regs[o[1]], o[2], i)
        elif o[0] == "st":
            s.st(o[1], i, regs[o[2]])
        else:
            s.fop(regs[o[1]], regs[o[2]], o[0], regs[o[3]])
    return s


def emit(p: Prog, tpl: list, regs: dict, fixed: dict, free, keep) -> int:
    check(tpl, regs, fixed, free, keep)
    return sched(tpl, regs).emit(p)


# the maps (the search's best; check() holds each)
CYM_REGS: dict = dict(
    aA=15, aB=3, aC=10, bA=13, bB=5, bC=4, bell=7, bell1=13, bell2=6, body=4, bpA=6, bpB=2, bpC=15, cA=4, cB=0,
    cC=11, dA=13, dB=10, dC=11, gA=1, gB=13, gC=5, hA=7, hB=1, hC=0, hp1A=5, hp1B=10, hp1C=14, hp2A=11, hp2B=10,
    hp2C=4, hp3A=4, hp3B=2, hp3C=14, hpA=5, hpB=3, hpC=10, lpA=10, lpB=1, lpC=12, rA=14, rB=3, rC=1, s1A=6, s1B=4,
    s1C=3, s1nA=5, s1nB=14, s1nC=4, s2A=14, s2B=15, s2C=7, s2nA=14, s2nB=15, s2nC=3, wa=0, wb=5, x=8)
HAT1_REGS: dict = dict(
    aB=15, bB=1, bpB=5, bpg=11, cB=10, clip=15, dB=14, g2=2, gB=7, hB=4, hp1B=14, hp2B=10, hp3B=12, hpB=1, hpg=4,
    lpB=7, pre=8, rB=5, s=10, s1B=3, s1nB=8, s2B=11, s2nB=0, t1=3, t2=8)
HAT2_REGS: dict = dict(
    aH=14, aL=3, bH=10, bL=13, bpH=10, bpL=3, cH=0, cL=0, dH=0, dL=11, gH=4, gL=1, hH=10, hL=5, hp1H=1, hp1L=3,
    hp2H=1, hp2L=3, hp3H=3, hp3L=7, hpH=9, hpL=8, lb1=0, lb2=1, lowb=4, lpH=14, lpL=14, out=4, rH=3, rL=12, s1H=2,
    s1L=2, s1nH=8, s1nL=12, s2H=14, s2L=13, s2nH=0, s2nL=12, v=6, xl=10, y=8, yv=9)
