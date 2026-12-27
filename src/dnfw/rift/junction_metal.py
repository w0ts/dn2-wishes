# SPDX-License-Identifier: AGPL-3.0-or-later
"""JUNCTION's METAL layer in packed code (junction.program JG.metal_sample: one sample), for dnfw.rift.junction_render: the same
operations on the same operands in the same order a value. The six oscillators' sum is an exact small integer, so it is counted
(-6, +2 for each in its first half) and their product is read from it."""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from ..perc.dsl import imm
from .junction import live as LV
from .junction.program import MET, VOICE
from .junction_edges import lit

MID = 32                                   # I3 stands here: words 0..63 are in reach beside a compute
assert MET["qg"] - MID < 32


def at(name: str, j: int = 0) -> str:
    return f"DM({MET[name] + j - MID}, I3)"


def oscillators() -> list[str]:
    """F8 = the sum (F12 1.0, F13 0.5, F7 2.0)"""
    n = LV.M_OSC
    assert n % 2 == 0
    out = [f"R12 = {lit(1.0)}", f"R13 = {lit(0.5)}", f"R7 = {lit(2.0)}", f"R8 = {lit(-float(n))}", f"F4 = {at('mph')}",
           f"F1 = {at('minc')}"]
    for i in range(n):
        more = i + 1 < n
        out += ["F0 = F4 + F1" + (f", F1 = {at('minc', i + 1)}" if more else ""),
                "F2 = F0 - F12" + (f", F4 = {at('mph', i + 1)}" if more else ""),
                "IF GE F0 = PASS F2", f"F3 = F0 - F13, {at('mph', i)} = F0", "IF LT F8 = F8 + F7"]
    return out


def noise(first: str = "", second: str = "", third: str = "") -> list[str]:
    """F5 = the generator's next, -1 to 1; the arguments: a move beside each step"""
    mv = [f", {x}" if x else "" for x in (first, second, third)]
    return [f"R10 = {at('mrng')}", "R9 = LSHIFT R10 BY 13", f"R10 = R10 XOR R9{mv[0]}", "R9 = LSHIFT R10 BY -17",
            f"R10 = R10 XOR R9{mv[1]}", "R9 = LSHIFT R10 BY 5", f"R10 = R10 XOR R9{mv[2]}", "R12 = -0x1f",
            f"F5 = FLOAT R10 BY R12, {at('mrng')} = R10"]


def filters() -> list[str]:
    """F12 = m, the sum and the noise under the envelopes; F8 = x, the high-pass and the band-pass's"""
    return ["F1 = F1 * F8, F3 = " + at("fenv"), "F2 = F2 * F5, F4 = " + at("mk"), "F1 = F1 + F2, F5 = " + at("fk"),
            "F9 = F0 + F3, F8 = " + at("mf", 1), "F12 = F9 * F1, F13 = " + at("mf", 0),
            "F0 = F0 * F4, F8 = F8 + F12, F4 = " + at("ha1"), "F3 = F3 * F5, F8 = F8 - F13, F15 = " + at("mf", 5),
            "F13 = F8 * F4, F8 = " + at("mf", 3), "F8 = F8 + F13, F14 = " + at("mf", 2), "F8 = F8 - F14, F5 = " + at("ha2"),
            f"F10 = F8 * F5, {at('menv')} = F0", "F9 = F12 - F15, F4 = " + at("bb"), "F9 = F9 * F4, F1 = " + at("mf", 6),
            "F5 = " + at("ba1"), "F14 = F1 * F5, F2 = " + at("mf", 7), "F9 = F9 - F14, F6 = " + at("ba2"),
            "F14 = F2 * F6, F7 = " + at("mf", 4), f"F9 = F9 - F14, {at('mf', 0)} = F12", "F4 = " + at("hw"),
            "F2 = F10 * F4, F5 = " + at("bw"), f"F8 = F9 * F5, {at('mf', 4)} = F12", f"F8 = F2 + F8, {at('mf', 7)} = F1"]


def layer(base: int, y: str, burst: Callable[[], Any], after: str) -> list[Any]:
    """F0 = the network's sample -> with the layer; to AFTER. BASE: METAL's words, Y: a word to keep F0 in"""
    return [
        "LAYER:", f"{y} = F0", f"I3 = {imm(base + 4 * MID)}", f"R0 = DM({VOICE['n']}, I0)", f"R1 = {at('snx')}", "COMP(R0, R1)",
        "IF EQ JUMP BURST",
        "TONE:", f"R1 = {at('mosc')}", "R1 = PASS R1", "R8 = 0x0", "IF EQ JUMP NOISE",
        *oscillators(),
        f"F1 = {at('qg')}", "R5 = TRUNC F8", f"F1 = PASS F1, F2 = {at('rmx')}", "IF NE JUMP FEWER",
        "RING:", "F2 = PASS F2", "IF NE JUMP CHAOS",
        "NOISE:", f"R1 = {at('hold')}", "R1 = R1 - 1", "IF NE JUMP HOLD",
        *noise(f"F1 = {at('mgs')}", f"F2 = {at('mgn')}", f"F0 = {at('menv')}"),
        "SHAPE:", *filters(),
        f"F4 = {at('dw')}", f"F4 = PASS F4, {at('mf', 6)} = F9", "IF NE JUMP DIRECT",
        "SLEWED:", f"F4 = {at('slw')}", f"F4 = PASS F4, {at('mf', 1)} = F13", "IF NE JUMP SLEW",
        "CRUSHED:", f"R1 = {at('crush')}", f"R1 = R1 - 1, {at('mf', 2)} = F13", "IF NE JUMP CRUSH",
        "MIX:", f"{at('mf', 5)} = F7", f"F0 = {y}", f"F4 = {at('ng')}", f"F0 = F0 * F4, F5 = {at('gb')}",
        f"F8 = F8 * F5, {at('mf', 3)} = F10", f"F0 = F0 + F8, {at('fenv')} = F3", f"JUMP {after}",
        # -- what most samples do not do
        "BURST:", burst, f"I3 = {imm(base + 4 * MID)}", "JUMP TONE",
        "FEWER:", f"F4 = {at('qa')}", "F8 = F8 + F4", "F8 = F8 * F1", "JUMP RING",
        "CHAOS:", "R6 = 0x2", "R5 = R5 AND R6", f"R1 = {lit(6.0)}", f"R4 = {lit(-6.0)}", "R5 = PASS R5", "IF EQ F1 = PASS F4",
        "F1 = F1 - F8", "F1 = F2 * F1", "F8 = F8 + F1", "JUMP NOISE",
        "HOLD:", f"R1 = {at('hc')}", "R1 = PASS R1", "IF NE JUMP KEPT", *noise(), f"{at('mz')} = F5",
        "KEPT:", f"R13 = {at('hc')}", "R13 = R13 + 1", f"R1 = {at('hold')}", "R2 = 0x0", "COMP(R13, R1)", "IF GE R13 = PASS R2",
        f"{at('hc')} = R13", f"F5 = {at('mz')}", f"F1 = {at('mgs')}", f"F2 = {at('mgn')}", f"F0 = {at('menv')}", "JUMP SHAPE",
        "DIRECT:", "F4 = F12 * F4", "F8 = F8 + F4", "JUMP SLEWED",
        "SLEW:", f"F1 = {at('sly')}", "F8 = F8 - F1", "F8 = F4 * F8", "F8 = F1 + F8", f"{at('sly')} = F8", "JUMP CRUSHED",
        "CRUSH:", f"R13 = {at('chc')}", "R13 = PASS R13", "IF NE JUMP SAME", f"{at('chx')} = F8",
        "SAME:", f"F8 = {at('chx')}", "R13 = R13 + 1", f"R1 = {at('crush')}", "R2 = 0x0", "COMP(R13, R1)", "IF GE R13 = PASS R2",
        f"{at('chc')} = R13", "JUMP MIX"]
