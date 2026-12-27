# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2 of two mono voices at once (dnfw.filter2.twos) against today's FILTER 2, in the SHARC runner, bit for bit
(docs/design/dsp-load/voice-chain.md, section 22).

Two copies of one machine state (sharc_f2stereo_step's rig), then block by block wr_f2cap and wr_f2 alone, on the same blocks,
notes, triggers and FILTER 2 words: today's code, and the code with pairs patched in through FILTER 2's own entry. Every block:
the 16 voices' blocks, FILTER 2's own words and the registers the chain gets back are the same; at the end the combs' delays. The
pairs that ran are counted, and are as many as the block's words ask for (`wanted`). Two controls must be seen to fail: one bit of
one voice's input, one bit of one voice's history.

Stereo voices and pairs in one build: sharc_f2stereo_step.py --twos.

    DNFW_SELAS=selas python scripts/sharc_f2pairs_step.py --image STOCK.syx --digikit DIR [--case NAME ...] [--cost]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import sharc_f2stereo_step as S

# case: (blocks, what it does)
CASES: dict[str, tuple[int, str]] = {
    "types serial": (6, "Elektron's six types, their voices far apart, fixed settings, notes on blocks 1 and 4"),
    "types parallel": (6, "the same in PAR"),
    "one in parallel": (6, "every second voice in PAR: unlike partners"),
    "partners": (16, "each voice its type; which voices are ON changes every block, so the partners do"),
    "settings move": (8, "each voice its type, random settings, BW.RT, series or parallel every block"),
    "all moves": (24, "types (the ANALOG ones too), settings, series or parallel, ON, notes, at random"),
    "one type": (11, "all 16 voices on one type, another one every block"),
    "ANALOG serial": (10, "the ANALOG types in every MODE, their voices far apart, notes on blocks 1 and 4, loud from block 6"),
    "ANALOG parallel": (10, "the same in PAR"),
    "ANALOG partners": (24, "one ANALOG type a block, random settings, a third of the voices off, so the partners change every block"),
    "silence": (12, "ANALOG voices with no input: some never had one, some fall silent beside a partner that plays"),
    "refused": (24, "the deadline refuses everything for two blocks, then the holds run out"),
    "not finite": (6, "infinities and NaNs in some inputs"),
    "ANALOG refused": (24, "the same, the ANALOG types"),
    "ANALOG not finite": (6, "the same, the ANALOG types"),
    "input control": (4, "one bit of one input turned"),
    "history control": (4, "one bit of one filter's history turned"),
    "ANALOG input control": (4, "the same, an ANALOG voice's input"),
    "ANALOG history control": (4, "the same, an ANALOG voice's state"),
}
FIXED = ("types serial", "types parallel", "one in parallel", "settings move", "one type", "ANALOG serial", "ANALOG parallel")      # every voice must be heard
TYPES = (1, 2, 3, 4, 5, 6, 1, 3, 2, 5, 4, 6, 1, 1, 3, 2)        # by voice
ANALOG = (7, 8, 9, 10, 11, 7, 7, 8, 9, 10, 11, 7, 8, 9, 10, 11)
MODES = (0, 30, 60, 85, 127)                    # a knob in each fifth: every MODE
QUIET = {0: 0, 1: 0, 2: 3, 7: 3, 8: 0, 9: 5, 12: 4}             # "silence": by voice, the block its input stops


def voice(case: str, b: int, v: int) -> S.Voice:
    rnd, slow = random.Random(f"pairs {case} {b} {v}"), random.Random(f"pairs {case} {b // 2} {v}")
    trig, note, on = b in (1, 4), 40.0 + 3 * v, True
    par = case == "types parallel" or case == "one in parallel" and bool(v & 1)
    knobs = {**S.fixed(v), "typ": TYPES[v]}
    if case == "one type":
        knobs["typ"] = 1 + b % 11
    if case.startswith("ANALOG") or case == "silence":
        knobs = {**knobs, "typ": ANALOG[v], "g": MODES[(v // 5 + b // 2) % 5], "mix": 127 - 3 * v, "freq": 75.0 + v, "key": 0}
        par = case == "ANALOG parallel"
    if case == "ANALOG partners":
        knobs = S.anyknobs(rnd, 7 + b % 5)
        on, par, trig = rnd.random() < 0.7, rnd.random() < 0.5, rnd.random() < 0.2
    if case == "partners":
        on = rnd.random() < 0.7
    if case == "settings move":
        knobs = {**S.anyknobs(rnd, TYPES[v]), "mix": 100, "freq": rnd.uniform(60, 127), "wdth": 127, "base": rnd.randrange(30)}
        par = rnd.random() < 0.5
    if case == "all moves":
        knobs = S.anyknobs(rnd, slow.choice((0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 9, 11, 12, 15)))
        par, trig, note, on = rnd.random() < 0.5, rnd.random() < 0.3, rnd.uniform(12, 108), slow.random() < 0.85
    return S.Voice(knobs, on, par, note, trig, False)


def wanted(vs: list[S.Voice]) -> int:
    """the pairs of a block nothing refuses: two of the ON slots with the same loop and BW.RT, as often as there are two"""
    from dnfw.filter2 import right as RT

    def loop(k: dict[str, Any]) -> tuple[str, int]:
        if k["typ"] < 7:
            return "stock", RT.LOOP_OF[k["typ"]]
        return "LP24" if k["typ"] == 7 and 5 * k["g"] // 127 == 1 else "ANALOG", k["typ"]
    kinds = Counter((loop(x.knobs), x.knobs["bwrt"]) for x in vs if x.on and 1 <= x.knobs["typ"] <= 11)
    return sum(n // 2 for n in kinds.values())


def go(c: S.Copy, pc: int, stop: int, pair_at: int) -> tuple[int, int]:
    """PC to STOP from the captured registers -> instructions, pairs run"""
    r = c.r.fresh_call(pc)
    r.state.uregs.clear()
    r.state.uregs.update(c.regs)
    seen: list[int] = []
    M = c.rig.M
    res = M.fx.run(r, 4_000_000, M.fixups({pair_at: lambda _r: seen.append(1)}), stop_at={stop})
    if res[0] != "stop":
        raise RuntimeError(f"from {pc:#x}: {res[0]} {getattr(res[1], 'reason', res[1])} at {getattr(res[1], 'pc_sw', 0):#x}")
    c.r = r
    return int(res[2]), len(seen)


def signal(case: str, b: int, v: int, raw: bool) -> list[int]:
    out = S.signal("", b, v, 0, raw)
    if case == "silence" and b >= QUIET.get(v, 99):
        return [0] * S.BLOCK
    if (case.startswith("ANALOG") and "control" not in case and b >= 6) or case == "loud":     # over the SVF's knees, the clips
        out = [S.f2w(8 * S.w2f(w)) for w in out]
    if case.endswith("not finite") and b in (2, 3) and v % 3 == 0:
        out[7 + v] = (0x7F800000, 0x7FC00000, 0xFF800000)[(v // 3 + b) % 3]
    return out


def play(rig: S.Rig, case: str) -> dict[str, Any]:
    from dnfw.perc import guard
    from dnfw.voicechain import design as VD
    D = rig.D
    was, ours = rig.warm(rig.today), rig.warm(rig.stereo)
    words = S.own_words(D)
    # MULTI-MODE's scratch, and nothing else of a state (the pairs keep it in registers)
    scratch = {D.STOCK_DDR + D.STOCK_STRIDE * v + 4 * k for v in range(S.VOICES) for k in VD.MM_SCRATCH}
    rows: dict[str, list] = {}
    heard: set[int] = set()
    pairs, want, counts, clips = 0, 0, (0, 0), 0
    for b in range(CASES[case][0]):
        vs = [voice(case, b, v) for v in range(S.VOICES)]
        for c in (was, ours):
            S.give(c, case, b, vs)
            c.put(guard.INS_DEADLINE, [1 if case.endswith("refused") and b in (2, 3) else 0])
            c.put(guard.MARK0, [0])
        if case == "history control" and b == 3:      # (a note on block 1: stock clears the histories in block 2)
            a = D.STOCK_DDR + VD.HISTORY[1][0]
            ours.put(a, [ours.word(a) ^ 0x00400000])
        if case == "ANALOG history control" and b == 3:
            ours.put(D.A2_STATE, [ours.word(D.A2_STATE) ^ 0x00400000])
        n = [0, 0]
        for raw in (True, False):
            for v in range(S.VOICES):
                x = signal(case, b, v, raw)
                was.put(was.bufs[v], x)
                turned = 0x00400000 if case.endswith("input control") and (b, v, raw) == (2, 0, False) else 0
                ours.put(ours.bufs[v], [w ^ turned if k == 5 else w for k, w in enumerate(x)])
            pc, stop = (D.CAP_SW, rig.next) if raw else (D.F2_SW, rig.back)
            n[0] += go(was, pc, stop, 0)[0]
            m, k = go(ours, pc, stop, rig.size["pair at"])
            n[1] += m
            pairs += k
        want += wanted(vs)
        counts = (n[0], n[1])
        blocks = [[w for a in c.bufs for w in c.words(a, S.BLOCK)] for c in (was, ours)]
        S.off_at(rows, "blocks", b, blocks[0], blocks[1], S.BLOCK)
        S.off_at(rows, "registers", b, was.registers(), ours.registers())
        if not case.endswith("not finite"):     # (a NaN's own bits may differ in a state; the blocks are compared)
            S.off_at(rows, "FILTER 2's own words", b, [0 if a in scratch else was.word(a) for a in words],
                     [0 if a in scratch else ours.word(a) for a in words])
        S.off_at(rows, "refused slots", b, [was.word(guard.INS_SKIPS)], [ours.word(guard.INS_SKIPS)])
        S.off_at(rows, "a clip seen", b, [bool(was.word(guard.CLIP_HIT))], [bool(ours.word(guard.CLIP_HIT))])
        clips += bool(was.word(guard.CLIP_HIT))
        for c in (was, ours):
            c.put(guard.CLIP_HIT, [0])
        heard |= {i // S.BLOCK for i, w in enumerate(blocks[1]) if (w & 0x7FFFFFFF) > S.f2w(S.HEARD)}
    for v in range(S.VOICES):
        a = D.ring(v)
        S.off_at(rows, "a comb's delay", v, was.words(a, D.RING_WORDS), ours.words(a, D.RING_WORDS))
    return {"case": case, "diff": rows, "heard": len(heard), "pairs": pairs, "wanted": want, "counts": counts, "clips": clips, **rig.size}


def cost(rig: S.Rig, part: int, of: int, only: str) -> list[dict[str, Any]]:
    """instructions of wr_f2 a steady block, by type: 2 and 16 voices ON over none, today's and in pairs; all 16 of four types.
    The ANALOG types loud at RES 120 (the SVF's knees), the SVF in LP24 and in HP.
    Every OFth row from PART on, of those whose name has ONLY"""
    rows = []
    sets: list[tuple[str, tuple[int, ...]]] = [(f"type {t}, {n} voices", (t,) * n) for t in range(1, 7) for n in (2, 16)]
    sets += [("four types, 16 voices", (1, 2, 3, 5) * 4), ("no two alike, 5 voices", (1, 2, 3, 4, 5)), ("one voice", (1,))]
    sets += [(f"ANALOG {name}, {n} voices", (t,) * n) for name, t in (("SVF LP24", 7), ("SVF HP", 7), ("LADR", 8), ("OTA", 9), ("DIOD", 10), ("MS20", 11))
             for n in (1, 2, 16)]
    todo = [(par, name, types) for par in (False, True) for name, types in sets if only in name]
    for par, name, types in todo[part::of]:
        row: dict[str, Any] = {"set": name, "par": par}
        analog = name.startswith("ANALOG")
        knobs = {"g": 85 if "HP" in name else 40, "res": 120} if analog else {"g": 40}
        for what, stream in (("today", rig.today), ("pairs", rig.stereo)):
            c = rig.warm(stream)
            got = []
            for b in range(8):
                on = b < 6
                vs = [S.Voice({**S.fixed(3), "typ": types[v] if v < len(types) else 1, **knobs, "base": 0, "wdth": 127, "bwrt": 0},
                              on and v < len(types), par and on and v < len(types), 60.0, b == 0, False) for v in range(S.VOICES)]
                S.give(c, "cost", b, vs)
                for v in range(S.VOICES):
                    c.put(c.bufs[v], signal("loud" if analog else "cost", b, v, False))
                    c.put(rig.D.F2_IN + 4 * S.BLOCK * v, signal("loud" if analog else "cost", b, v, True))
                got.append(go(c, rig.D.F2_SW, rig.back, 0)[0])
            row[what] = got[5] - got[7]
        rows.append(row)
    return rows


def run_case(job: tuple[str, pathlib.Path, pathlib.Path, int, int, str]) -> dict[str, Any]:
    case, image, digikit, part, of, only = job
    rig = S.Rig(image, digikit, right=False, twos=True)
    if case == "cost":
        return {"case": case, "rows": cost(rig, part, of, only), **rig.size}
    try:
        return play(rig, case)
    except RuntimeError as e:
        return {"case": case, "halt": str(e)}


def verdict(r: dict[str, Any]) -> bool:
    case, (blocks, what) = r["case"], CASES[r["case"]]
    # (refused: two blocks have none, and the slots with a hold are the mono pass's until it runs out)
    paired = 0 < r["pairs"] < r["wanted"] if case.endswith("refused") else r["pairs"] == r["wanted"] > 0
    ok = bool(r["diff"]) == ("control" in case) and paired and (case not in FIXED or r["heard"] == S.VOICES)
    ok = ok and (case != "ANALOG serial" or r["clips"] > 0)
    print(f"{'PASS' if ok else 'FAIL'} {case} ({what}): {'differs' if r['diff'] else 'every word the same'}, {blocks} blocks, {r['pairs']} pairs of {r['wanted']}, "
          f"{r['heard']} voices heard, instructions in the last block: today {r['counts'][0]}, ours {r['counts'][1]}", flush=True)
    for key, rows in r["diff"].items():
        print(f"     {key}: {json.dumps(rows[:3])}", flush=True)
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--case", choices=list(CASES), action="append")
    ap.add_argument("--cost", nargs="?", const="", metavar="NAME", help="the instructions by type (those with NAME in them), instead of the cases")
    ap.add_argument("--rules", type=pathlib.Path, metavar="SKILL_DIR", help="the hardware rules on the code, instead of the cases")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    if a.rules:
        return S.rules(a.image, a.rules, right=False, twos=True)
    failed = False
    with ProcessPoolExecutor(a.jobs) as pool:
        jobs = [("cost", k) for k in range(a.jobs)] if a.cost is not None else [(c, 0) for c in a.case or list(CASES)]
        for r in pool.map(run_case, [(c, a.image, a.digikit, k, a.jobs, a.cost or "") for c, k in jobs]):
            if "halt" in r:
                print(f"FAIL {r['case']}: {r['halt']}", flush=True)
                failed = True
            elif r["case"] == "cost":
                for row in r["rows"]:
                    print(json.dumps(row))
            else:
                failed |= not verdict(r)
            if "unit bytes" in r and r["case"] in ("cost", list(CASES)[-1]):
                print(f"code: the unit {r['unit bytes']} bytes, {r['unit instructions']} instructions")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
