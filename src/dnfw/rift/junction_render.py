# SPDX-License-Identifier: AGPL-3.0-or-later
"""A block of JUNCTION in packed code (junction.program JG.render's samples), for dnfw.rift.junction_fast. n, the voice's sample
count, is a multiple of 32 at a block's start: n's low bits say where a group of 4 (the deadline's) and the block end. Here I0 is the voice and I2 the branches' records, not I2
the voice as everywhere else: I0 and I3 are never post-modified, as in DN2-Rift (their lengths may not be 0 on the DSP)."""
from __future__ import annotations

from typing import Any

from ..perc.dsl import imm
from . import junction_edges as JE
from . import junction_metal as JM
from .junction import live as LV
from .junction import program as JP
from .junction.program import MET, VOICE, k
from .junction_edges import (
    FOUR,
    HALF,
    REC,
    RECORDS,
    RV,
    SEED,
    STRIDE,
    TWO,
    V0,
    lit,
    newton,
)
from .organ.live import TWO_PI
from .organ.program import SIN_C
from .packed import run

N, INJ, SH, PV = VOICE["n"], VOICE["inj"] - V0, VOICE["sh"] - V0, VOICE["pv"] - V0
END = JP.BLOCK - 1
QUIET_FROM = 4800                          # samples: a voice may end after these


def inject() -> list[str]:
    """v += inj x wv, a raised half sine over the first ilen samples: wv = sin(pi (n + 0.5) / ilen)^2 w_inj. The phase is under
    half a turn, so its floor (sin_turns takes ph - floor(ph + 0.5)) is 0"""
    poly: list[str] = [f"F13 = {lit(SIN_C[-1])}"]
    for c in SIN_C[-2::-1]:
        poly += ["F13 = F13 * F14", f"F12 = {lit(c)}", "F13 = F13 + F12"]
    return ["R1 = 0x0", "F0 = FLOAT R0 BY R1", f"F4 = {lit(0.5)}", "F0 = F0 + F4", "F1 = {rilen}", "F0 = F0 * F1", "F15 = F0 * F4",
            f"F1 = {lit(0.25)}", "COMP(F15, F1)", "IF GT F15 = F4 - F15",
            f"F1 = {lit(TWO_PI)}", "F15 = F15 * F1", "F14 = F15 * F15", *poly, "F14 = F15 * F14", "F14 = F14 * F13",
            "F15 = F15 + F14", "F15 = F15 * F15", f"F4 = DM({VOICE['w_inj']}, I0)", "F4 = F15 * F4",
            "I1 = {v}", f"R7 = DM({VOICE['N']}, I0)", f"F0 = DM({INJ}, I1)",
            "GIVE:", "F12 = F0 * F4, F8 = DM(0, I1)", f"F8 = F8 + F12, F0 = DM({INJ + 1}, I1)", "R7 = R7 - 1, DM(I1, M6) = F8",
            "IF NE JUMP GIVE"]


def probe() -> list[str]:
    """F8 = o = flow pf, then each node's leak (v x= sh) and share (o += v pv), then each branch's (o += j pj). The nodes go two a
    turn: every type has an even number"""
    pj = REC["pj"] - REC["j"] - STRIDE
    return [f"F4 = DM({VOICE['pf']}, I0)", "F8 = F14 * F4",
            "I1 = {v}", f"R7 = DM({VOICE['N']}, I0)", "R7 = LSHIFT R7 BY -1", "F0 = DM(0, I1)", f"F4 = DM({SH}, I1)",
            "NODES:",
            f"F0 = F0 * F4, F5 = DM({PV}, I1)", "F12 = F0 * F5, DM(I1, M6) = F0",
            "F8 = F8 + F12, F0 = DM(0, I1)", f"F4 = DM({SH}, I1)",
            f"F0 = F0 * F4, F5 = DM({PV}, I1)", "F12 = F0 * F5, DM(I1, M6) = F0",
            "F8 = F8 + F12, F0 = DM(0, I1)", f"R7 = R7 - 1, F4 = DM({SH}, I1)", "IF NE JUMP NODES",
            "I1 = {j}", f"R7 = DM({VOICE['E']}, I0)", "F0 = DM(I1, M4)", f"F4 = DM({pj}, I1)", "F12 = -0x80000000",
            "SUM:", "F12 = F0 * F4, F8 = F8 + F12, F0 = DM(I1, M4)", f"R7 = R7 - 1, F4 = DM({pj}, I1)", "IF NE JUMP SUM",
            "F8 = F8 + F12"]                               # (the first turn adds -0: any o as it is)


def soft(tag: str) -> list[str]:
    """F0 = live._sat(F0): +-1 past 3, else x (27 + x2) / (27 + 9 x2). F14 3.0, F7 27.0, F5 9.0, F6 2.0, R11 the seed"""
    return ["F8 = ABS F0", "COMP(F8, F14)", f"IF GE JUMP FLAT{tag}",
            "F1 = F0 * F0", "F8 = F7 + F1", "F12 = F1 * F5", "F12 = F7 + F12", "F8 = F0 * F8", "R1 = R11 - R12",
            *newton(12, 1, 13, 6), "F0 = F8 * F1", f"SOFT{tag}:"]


def flat(tag: str) -> list[str]:
    """(out of the way) soft past 3"""
    return [f"FLAT{tag}:", "F0 = PASS F0", f"R1 = {lit(-1.0)}", f"R0 = {lit(1.0)}", "IF LT F0 = PASS F1", f"JUMP SOFT{tag}"]


SOFT_WORDS = [f"R14 = {lit(3.0)}", f"R7 = {lit(27.0)}", f"R5 = {lit(9.0)}", f"R6 = {lit(2.0)}", f"R11 = {SEED}"]


def samples(g: Any) -> list[Any]:
    """the block, from its first group's test of the clock to its last sample"""
    s, m = g.s, g.m
    vl1 = g.L.vl1
    put = {"{rilen}": s("rilen"), "{v}": imm(vl1 + 4 * V0), "{j}": imm(vl1 + 4 * (RECORDS + REC["j"]))}

    def fill(lines: list[str]) -> list[str]:
        for a, b in put.items():
            lines = [ln.replace(a, b) for ln in lines]
        return lines

    def clock() -> None:
        if not g.p.run:
            g.deadline()

    def held(name: str) -> str:                # a word of METAL's, by I3 (at its start)
        return f"DM({MET[name]}, I3)"
    dcr = f"R4 = {lit(LV.DC_R)}"
    met = f"I3 = {imm(vl1 + 4 * JP.VOICE_WORDS)}"
    ratio = [f"F9 = {s('ratio')}", "F8 = ABS F0", "F9 = MAX(F9, F8)", f"{s('ratio')} = F9"]
    return [
        "GROUP:", f"R0 = DM({N}, I0)", f"{s('cnt0')} = R0", clock, f"R0 = {m('dead')}", "R0 = PASS R0", "IF NE JUMP DEAD",
        "SAMPLE:", f"R2 = {s('special')}", "R2 = PASS R2", f"R0 = DM({N}, I0)", "IF NE JUMP SPECIAL",
        "NET:", f"R1 = DM({VOICE['ilen']}, I0)", "COMP(R0, R1)", "IF GE JUMP BRANCHES", *fill(inject()),
        "BRANCHES:", *JE.start(s("entry"), vl1), *JE.kinds({"": s("off"), "d": s("offd")}),
        "TRANS:", *JE.rv(), f"I12 = {s('first')}", JE.GO,
        "EXIT:", f"{JE.own('j')} = F0", f"DM({VOICE['rng']}, I0) = R10", *fill(probe()),
        f"F9 = DM({VOICE['dcx']}, I0)", f"F9 = F8 - F9, F0 = DM({VOICE['dcy']}, I0)", dcr,
        f"F12 = F0 * F4, DM({VOICE['dcx']}, I0) = F8", f"F9 = F9 + F12, F0 = DM({VOICE['sat']}, I0)", "F0 = F9 * F0",
        f"DM({VOICE['dcy']}, I0) = F9", *SOFT_WORDS, *soft("N"),
        f"F1 = DM({VOICE['n_sat']}, I0)", f"F0 = F0 * F1, F1 = DM({VOICE['gain']}, I0)", "F0 = F0 * F1",
        f"I12 = {s('after')}", JE.GO,
        "SOFTEN:", *SOFT_WORDS,
        "LIMIT:", f"F1 = {lit(LV.OUT_IN)}", "F0 = F0 * F1", *soft("O"), f"F1 = {lit(LV.OUT_CEIL)}", "F0 = F0 * F1",
        f"R1 = {s('fade')}", "R1 = PASS R1", "IF NE JUMP FADE",
        "OUT:", "DM(I4, M6) = F0", f"R13 = DM({N}, I0)", "R13 = R13 + 1", f"DM({N}, I0) = R13", "R12 = 0x3", "R12 = R13 AND R12",
        "IF NE JUMP SAMPLE", f"{m('dl')} = F0", f"R12 = {END:#x}", "R12 = R13 AND R12", "IF NE JUMP GROUP", "JUMP DONE",
        *_seldom(g, met, held, ratio)]


def _seldom(g: Any, met: str, held: Any, ratio: list[str]) -> list[Any]:
    """what most samples do not do, and the clock's end of a block"""
    s, m, vl1 = g.s, g.m, g.L.vl1
    return [
        *flat("N"), *flat("O"),
        "SPECIAL:", "R1 = 0x1", "R2 = R2 AND R1", "F0 = 0x0", "IF NE JUMP ALONE",       # (bit 0: the network rests under METAL)
        f"R0 = DM({N}, I0)", "R2 = R0 AND R1", "IF EQ JUMP NET",                         # (bit 1: it runs every other sample)
        met, f"F0 = {held('np1')}", f"F1 = {held('np2')}", "F0 = F0 + F1", f"F1 = {lit(LV.H_IN)}", "F0 = F1 * F0",
        f"F2 = {held('np0')}", f"F1 = {held('np3')}", "F2 = F2 + F1", f"F1 = {lit(LV.H_OUT)}", "F2 = F1 * F2", "F0 = F0 - F2",
        "ALONE:", f"R1 = {m('mon')}", "R1 = PASS R1", "IF EQ JUMP SOFTEN", "JUMP LAYER",
        "SHIFT:", *ratio, met, f"F1 = {held('np1')}", f"{held('np0')} = F1", f"F2 = {held('np2')}", f"{held('np1')} = F2",
        f"F1 = {held('np3')}", f"{held('np2')} = F1", f"{held('np3')} = F0", "F0 = PASS F2", "JUMP ALONE",
        "METAL:", *ratio,
        *JM.layer(vl1 + 4 * JP.VOICE_WORDS, s("y"), g.burst, "SOFTEN"),
        "FADE:", met, f"R1 = {held('fpend')}", "R1 = PASS R1", "IF EQ JUMP FADING",
        f"F1 = {held('fd')}", "F1 = F1 - F0", f"{held('fd')} = F1", f"F2 = {lit(1.0 / LV.SUB)}", "F1 = F1 * F2", f"{held('fst')} = F1",
        "R1 = 0x0", f"{held('fpend')} = R1",
        "FADING:", f"F2 = {held('fst')}", "F2 = PASS F2", "IF EQ JUMP OUT",
        f"F1 = {held('fd')}", "F1 = F1 - F2", f"{held('fd')} = F1", "F0 = F0 + F1", f"F1 = {lit(-LV.OUT_CEIL)}", "F0 = MAX(F0, F1)",
        f"F1 = {lit(LV.OUT_CEIL)}", "F0 = MIN(F0, F1)", "JUMP OUT",
        "DEAD:", met, f"F0 = {held('dl')}", f"F1 = {lit(JP.TAIL_K)}", "R12 = 0x1f",     # (the deadline: the last sample dies away)
        "DYING:", "F0 = F0 * F1", "DM(I4, M6) = F0", f"R13 = DM({N}, I0)", "R13 = R13 + 1", f"DM({N}, I0) = R13",
        "R2 = R13 AND R12", "IF NE JUMP DYING", f"{held('dl')} = F0",
        "DONE:", f"{s('y')} = F0", f"I2 = {imm(vl1)}"]


def render(g: Any) -> None:
    p = g.p
    V, Vi, M, c = g.V, g.Vi, g.M, g.c

    g.icmp(M("mnq", isint=True), "EQ", 0, lambda: g.icmp(M("fixc", isint=True), "EQ", 0, g.coefs))
    p.ld(0, g.L.C["trig"])
    p.ifz(0, "NE", g.settle)
    if not p.run:
        assert JP.DEADLINE and JP.DEAD_TAIL and LV.HALF and LV.RETRIG_FADE
    run(p, [*_setup(g), *samples(g)])
    g.icmp(M("dead", isint=True), "NE", 0, lambda: g.iset(M("dst", isint=True), 1))
    g.set(M("xl"), c("y"))

    def nrest() -> None:
        g.icmp(M("mnq", isint=True), "EQ", 0, lambda: g.cmp(c("ratio"), "LT", k(LV.IDLE), lambda: g.iset(M("mnq", isint=True), 1)))

    def rest() -> None:
        g.iset(V("on"), 0)

    def quiet() -> None:
        g.icmp(M("mon", isint=True), "EQ", 0, rest, lambda: g.icmp(M("snx", isint=True), "EQ", -1, rest))

    def late() -> None:
        g.icmp(M("mon", isint=True), "NE", 0, nrest)
        run(p, [f"R0 = {g.s('outp')}", "I1 = R0", "R13 = 0x0", f"R7 = {JP.BLOCK:#x}", "F8 = DM(I1, M6)",
                "PEAK:", "F8 = ABS F8", "F13 = MAX(F13, F8), F8 = DM(I1, M6)", "R7 = R7 - 1", "IF NE JUMP PEAK",
                f"{g.s('peak')} = F13"])
        g.cmp(c("peak"), "LT", k(LV.IDLE), quiet)
    g.icmp(Vi("n"), "GT", QUIET_FROM, late)


def _setup(g: Any) -> list[str]:
    """the block's words: the output's place (I4), the constants before the voice, what a sample does beside the network, each
    branch's code"""
    L, s, m = g.L, g.s, g.m
    M, k_ = g.M, k
    vl1 = L.vl1

    def morph() -> None:                       # HAT's MORPH
        for i in range(LV.M_OSC):
            g.set(M("minc", i), JP.mn(M("minc", i) * M("msw"), k_(LV.M_INC_MAX)))
    g.icmp(M("mon", isint=True), "NE", 0, lambda: g.cmp(M("msw"), "NE", k_(0.0), morph))
    g._slot_word(JP.BUFFERS)
    at = {n: L.C[_word(n)] for n in ("first", "entry")}
    return [f"I0 = {imm(vl1)}", "R0 = DM(0, I1)", "I4 = R0", f"{s('outp')} = R0", "R0 = 0x0", f"{s('ratio')} = R0", f"{m('fst')} = R0", f"{m('dead')} = R0",
            f"R0 = {m('fpend')}", f"{s('fade')} = R0",
            f"R0 = {lit(0.5)}", f"DM({HALF}, I0) = R0", f"R0 = {lit(4.0)}", f"DM({FOUR}, I0) = R0", f"R0 = {lit(2.0)}",
            f"DM({TWO}, I0) = R0", "R0 = 0x0", f"DM({RV}, I0) = R0",
            # special: 1 the network rests, else 2 when it runs at half the rate; after: what the network's sample goes to
            f"R2 = {m('mon')}", "R9 = &LIMIT", "R1 = &METAL", "R2 = PASS R2", "IF NE R9 = PASS R1",
            f"R3 = {m('hlf')}", "R1 = &SHIFT", "R3 = PASS R3", "IF NE R9 = PASS R1", f"{s('after')} = R9",
            f"R1 = {m('mnq')}", "R3 = LSHIFT R3 BY 1", "R1 = PASS R1", "IF NE R3 = PASS R1", f"{s('special')} = R3",
            f"R0 = DM({VOICE['ilen']}, I0)", "R1 = 0x0", "F12 = FLOAT R0 BY R1", f"R11 = {SEED}", "R1 = R11 - R12", f"R6 = {lit(2.0)}",
            *newton(12, 1, 13, 6), f"{s('rilen')} = F1",
            f"R13 = {imm(vl1 + 4 * (RECORDS + REC['NEXT']))}", f"R5 = {imm(vl1 + 4 * V0)}", f"M4 = {STRIDE:#x}",
            *JE.link(s("entry"), at["first"], at["entry"], {"": s("off"), "d": s("offd")})]


def _word(name: str) -> str:
    from .junction_fast import WORD
    return WORD[name]
