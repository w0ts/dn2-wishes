# SPDX-License-Identifier: AGPL-3.0-or-later
"""Where the voice chain (dnfw.voicechain, wr_vc) runs filter 1 and the base-width band, for a runner step that watches them: the
chain works two voices at once on one block of pairs (pairs.py), so stock's return points and track buffers show neither. And where
FILTER 2 does when it runs two slots at once (dnfw.filter2.twos), on the same work block."""

from __future__ import annotations

import json
import pathlib
import re
from collections.abc import Callable
from typing import NamedTuple

from dnfw.filter2 import right as RT, sides, twos as TW
from dnfw.voicechain import design as D, live as L, match as M, pairs as PR

SHARC = pathlib.Path(__file__).resolve().parent.parent / "csrc" / "waverider" / "sharc"


class Band(NamedTuple):
    """one of the band's two places in the chain: its first instruction, the one after it"""
    start: int
    end: int


class Taps(NamedTuple):
    """sw addresses: the filter's first instruction, the one after every way through it, the band before and after it"""
    filter_in: int
    filter_out: int
    before: Band
    after: Band


def _code(text: str, offsets: list[int], load: int) -> tuple[list[tuple[int, str]], dict[str, int]]:
    """the instructions (sw, text) and the labels (name -> sw) of an assembled TEXT"""
    code: list[tuple[int, str]] = []
    labels: dict[str, int] = {}
    waiting: list[str] = []
    for ln in text.splitlines():
        s = ln.strip()
        if m := re.fullmatch(r"(\w+)\.:", s):
            waiting.append(m.group(1))
        elif ln.startswith("      ") and s and not s.startswith(("//", ".")) and ";" in s:
            at = load + offsets[len(code)] // 2
            labels |= dict.fromkeys(waiting, at)
            waiting = []
            code.append((at, s))
    if len(code) != len(offsets):
        raise ValueError(f"voicechain.asm has {len(code)} instructions, its record {len(offsets)}")
    return code, labels


def _runs(code: list[tuple[int, str]], lines: tuple[str, ...]) -> list[int]:
    """the indices where LINES stand one after the other"""
    return [k for k in range(len(code) - len(lines) + 1)
            if all(code[k + j][1].startswith(ln) for j, ln in enumerate(lines))]


def taps() -> Taps:
    """found in the assembled chain by the lines pairs._filter and pairs._bw start with"""
    meta = json.loads((SHARC / "voicechain.json").read_text(encoding="utf-8"))
    code, labels = _code((SHARC / "voicechain.asm").read_text(encoding="utf-8"), meta["instruction_offsets"], int(meta["load_sw"], 16))
    filters = _runs(code, (f"R5 = DM({PR.TYPE_A}, I0);", f"R8 = DM({PR.TYPE_B}, I0);", "COMP(R5, R8);"))
    bands = _runs(code, (f"I2 = DM({D.BW}, I1);", f"I3 = DM({D.BW}, I5);", f"I4 = DM({D.SETTINGS_AT['BW']}, I5);"))
    outs = [at for name, at in labels.items() if re.fullmatch(r"wr_vc_filtered_\d+", name)]
    if (len(filters), len(outs), len(bands)) != (1, 1, 2):
        raise ValueError(f"the chain's filter, its end and its two bands: found {len(filters)}, {len(outs)}, {len(bands)}")

    def band(k: int) -> Band:
        skip = re.search(r"// -> (\w+)\.", code[k - 1][1])      # pairs._when: the JUMP over it goes to its end
        if not skip:
            raise ValueError(f"no JUMP over the band at {code[k][0]:#x}: {code[k - 1][1]}")
        return Band(code[k][0], labels[skip.group(1)])
    found = Taps(code[filters[0]][0], outs[0], *(band(k) for k in bands))
    if not found.before.start < found.before.end <= found.filter_in < found.filter_out <= found.after.start < found.after.end:
        raise ValueError(f"the chain's filter and bands are not in stock's order: {found}")
    return found


def voices(job: int) -> tuple[int, ...]:
    """the job's voices, lane A's first; one alone runs in both lanes"""
    if job >> M.STEREO & 1:
        raise ValueError(f"job {job:#x} is a stereo voice: lane B is its right side, not a voice")
    first, second = job & 0xF, job >> M.SECOND & 0xF
    return (first,) if job >> M.ALONE & 1 else (first, second)


def lanes(read: Callable[[int, int], list[int]]) -> dict[int, list[int]]:
    """voice -> its 32 samples in the block of pairs now; READ(address, words)"""
    work = L.right().work
    block = read(work + PR.BLOCK, 2 * D.BLOCK)
    return {v: block[side::2] for side, v in enumerate(voices(read(work + PR.SAVE, 1)[0]))}


def filter_state(render: int, voice: int) -> int:
    """where the filter with stock's function RENDER keeps VOICE's words (stock's own place: the chain keeps them there)"""
    at = {(f.state, f.stride) for f in D.FILTERS.values() if f.fn == render}
    if len(at) != 1:
        raise ValueError(f"stock's filter {render:#x} is not one of the chain's")
    state, stride = at.pop()
    return state + stride * voice


class Twos(NamedTuple):
    """labels in FILTER 2's unit: its copies of the band and of the filters' loops, where the filters' call comes back, and where the
    band's two do (before the filter, after it: each also passed by a pair with no band there)"""
    band: str
    filters: str
    filtered: str
    before: str
    after: str


def twos_labels(text: str) -> Twos:
    """found in the unit's assembled TEXT by the calls of its two subroutines: the pairs' own come first after their label (the
    stereo slots' pass calls the same two)"""
    _, found_it, pairs = text.partition(f"{TW.PAIR}.:")
    if not found_it:
        raise ValueError(f"no {TW.PAIR} in FILTER 2's unit")

    def calls(sub: str) -> tuple[str, list[str]]:
        found = re.findall(r"return address - 1: (\w+)\. - 1\n\s+JUMP 0x[0-9a-f]+;\s*// -> (\w+_sub_" + sub + r")\.", pairs)
        return found[0][1] if found else "", [back for back, _ in found]
    band, backs = calls("f2sbw")
    filters, once = calls(RT.STOCK_SUB)
    if len(backs) not in (2, 4) or len(once) != len(backs) // 2:
        raise ValueError(f"FILTER 2's pairs: {len(backs)} calls of the band, {len(once)} of the filters")
    return Twos(band, filters, once[0], *backs[:2])


def twos_lanes(read: Callable[[int, int], list[int]]) -> tuple[int, int]:
    """the slots of the pair FILTER 2 works on, lane A's first"""
    at = sides.twos()
    first, second = read(at.dry + TW.AT["slot"], 2)
    return first, second


def lane_words(side: int) -> range:
    """the addresses of lane SIDE's 32 samples in the work block"""
    at = L.right().work + PR.BLOCK + 4 * side
    return range(at, at + 8 * D.BLOCK, 8)
