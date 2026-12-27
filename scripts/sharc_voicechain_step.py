# SPDX-License-Identifier: AGPL-3.0-or-later
"""Our voice chain (dnfw.voicechain) against Elektron's, in the SHARC runner: stock 1.12's image with wr_vc patched in at
the chain's take-over point, and the untouched image, on the same frames; every output word, every voice's block and every
word of the engine's L1 state must be the same, every block (docs/design/dsp-load/voice-chain.md).

The stereo cases run all 16 voices with a right side:
- "stereo same": the right input is the left's: every output word must still be stock's;
- "stereo alone": the left input is silenced after the right took it: each voice's right output must still be stock's
  (the right side's own history, none of it the left's); "alone control": one bit of one right input flipped;
- "stereo same mixed": other voices are stereo every block, so voices turn mono and stereo while they sound (no combs: a right
  comb then starts with an empty delay); "comb mixed stereo": all combs, short delays: no right lane may play
  more of its delay's old sound than stock's comb does;
- "comb places stereo": all combs; from block 3 on each comb's write place, old read place, delay and "filled" word are set, at
  the ends of the delay above all, the two sides at different places; the right side is compared with a second stock run
  whose combs have the right side's places;
- "comb places note stereo": the same, and a second note in frame AGAIN, on sounding voices whose two sides stand at different places;
  in frame SWAP each COMB - turns to COMB + and back. Stock clears the comb in the block after either, all but its old read place:
  nothing is set in that block and the next, so each side must keep its own.
- "rates alone": as "stereo alone", another amount of bit and rate reduction every block, 0 and the smallest and largest too;
- "pairs ...": 16 mono voices, two at a time: every word stock's, state included. "wild": random filter types and routings every block, so
  partners change and voices stay alone; "odd": random routing bytes and filter numbers, most of them none of stock's (poked into
  both images); "pairs control": one lane's address a bit wrong; "pan control": one bit of one voice's left gain; "rings control": as
  "pairs combs", voice 15's left delay on voice 14's (2026-12-25: the delays COMB_SPACING apart, wr_vc's 16 pointers);
- wherever two at a time run, the pan is ours too (dnfw.voicechain.ramps): every voice's left and right outputs are compared;
- "... moves": both, with another filter type and routing every block; "... R": both, on random frames.

    DNFW_SELAS=selas python scripts/sharc_voicechain_step.py --image STOCK.syx --digikit DIR [--case NAME ...]

The cases run in parallel (--jobs). A control flips one bit of one lane's state address: it must be seen.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import random
import struct
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

CODE_AT, LANES_AT, DATA_AT, RINGS_AT = 0x200B2000, 0x200B6000, 0x2DE000, 0x84800000
# L2, L1 and DDR stock's stream leaves empty: the prototype's own places, no build's
# (the right sides' states in L1, as stock's: the runner steps a long-word access through an L2 index by twice the words,
# sharc_dn2_fixups G14 covers L1 and DDR only: the equalizer and lowpass 4 then read other words)
AGAIN, SWAP = 4, 7                              # "comb places note stereo": the frames of the second note and of COMB - <-> COMB +
CASES = {"plain": 0, "routes": 0, "random A": 11, "random B": 16, "random C": 13, "control": 0, "stereo same": 0,
         "stereo alone": 0, "stereo same R": 16, "stereo alone R": 13, "alone control": 0, "stereo same moves": 0, "stereo alone moves": 0, "stereo same mixed": 0, "comb mixed stereo": 0,
         "comb places stereo": 0, "comb places note stereo": 0, "rates alone": 0,
         "pairs": 0, "pairs routes": 0, "pairs moves": 0, "pairs wild": 0, "pairs odd": 0, "pairs A": 11, "pairs B": 16, "pairs C": 13,
         "pairs rates": 0, "pairs combs": 0, "pairs control": 0, "pan control": 0, "rings control": 0}
AMP_OPEN = {81: 0, 82: 0x7F00, 83: 0x7F00, 84: 0x7F00, 85: 0x4000, 90: 0x6400}     # attack 0, the rest long, volume up
EFFECTS, FREQ = (95, 96, 98), 67                # bit reduction, rate reduction, overdrive; the filter's FREQ
# what every comb's delay holds at first (0.9), both images' left ones too: stock's comb lets one sample of an old delay through
# after its clear, so the same old sound must give the same words
OLD_SOUND = 0x3F666666
MASKS = (0x5A3C, 0xFFFF, 0x0FF0, 0xA5C3, 0x0000, 0x3C5A)   # the stereo voices of "mixed", block by block
ROUTING = (78, 97, 99)                          # the frame's routing switches: base-width, rate reduction, overdrive


def right_at():
    """where the prototype's right sides live"""
    from dnfw.voicechain import design as D
    lanes = LANES_AT + D.VOICES * D.LANE_BYTES
    return D.Right(mask=DATA_AT, lanes=lanes, memory=DATA_AT + 0x1000, blocks=DATA_AT + 0x100, rings=RINGS_AT,
                   work=DATA_AT + 0x900, match=DATA_AT + 0xB00, left15=D.left15_at(RINGS_AT))


def patched(stock: bytes, control: bool = False, pairs: bool = False, rings_control: bool = False) -> tuple[bytes, dict]:
    """STOCK's section 7 with wr_vc, its lane table and the take-over JUMP. RINGS_CONTROL: voice 15's left delay on voice 14's"""
    import sharc_resolve_jumps as R
    import sharc_waverider_m3 as m3

    from dnfw.image import bootstream
    from dnfw.image.sharc_object import load_bytes
    from dnfw.voicechain import design as D
    from dnfw.voicechain import driver, ramps
    from dnfw.waverider import dsp
    sw = 0xB80000 + (CODE_AT - 0x20000000) // 2
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        right = right_at() if pairs else None
        if rings_control:
            right = right._replace(left15=D.left_ring(right, D.VOICES - 2))
        text, code, offs = R.resolve(driver.program(LANES_AT, right, pan=pairs), sw, work)
        jumps = [(D.TAKE_SW, D.TAKE_BACK_SW, sw)]
        if pairs:
            jumps.append((D.TAIL_SW, D.TAIL_BACK_SW, sw + offs[R.labels(text)["wr_vt"]] // 2))
            jumps.append((ramps.PAN_SW, ramps.PAN_LOOP_SW, sw + offs[R.labels(text)["wr_vp"]] // 2))
        jump = {site: m3._selas_line(f"JUMP {to:#x};", work)[0] for site, _back, to in jumps}
    lanes = bytearray(D.lane_table() + (D.right_table(right) if right else b""))
    if control:
        lanes[4 * D.DC] ^= 0x70                 # voice 0's DC blocker on voice 1's state
    at = dsp.sw_to_load(D.TAKE_SW)
    if bootstream.read_span(stock, at, len(dsp.ENTRY_STOCK)) != dsp.ENTRY_STOCK:
        raise SystemExit("the take-over point does not hold stock's instructions")
    out = bytearray(bootstream.insert_before_final(stock, bootstream.block(CODE_AT, load_bytes(code))
                                                       + bootstream.block(LANES_AT, bytes(lanes))))
    for site, back, _to in jumps:
        new = load_bytes(jump[site]) + (dsp.NOP16 if back - site > 3 else b"")
        if len(new) != 2 * (back - site):
            raise SystemExit(f"the patch at {site:#x} is {len(new)} bytes")
        bootstream.write_span(out, dsp.sw_to_load(site), new)
    return bytes(out), {"bytes": len(code), "code_instructions": len(offs)}


def frames(case: str, sound, machines, blocks: int):
    """frame(b) of a case. random: stockout's stock frames. The others: 16 voices on WAVETONE, FM DRUM and SWARMER
    with random machine pages (FM TONE renders silence in the runner with these frames: 2026-12-24), the amp open, the six filter types, notes on blocks 1
    and 3; routes: every effect on too, each voice another routing"""
    import prof_voice_chain as P
    import sharc_stockout_step as SO

    from dnfw.waverider import frame as FR
    if CASES[case]:
        return SO.scenario(sound, machines, CASES[case], blocks, globals_random=case != "random A", silence=None)
    rnd = random.Random(5)
    pages = [{i: rnd.randrange(0, 0x7F01) for i in SO.INDICES} for _ in range(P.VOICES)]

    def frame(b: int) -> bytes:
        f = FR.Frame()
        wild = random.Random(100 + b)
        moved = b if "moves" in case else int("note" in case and b >= SWAP)     # every block another filter type and routing, notes sounding
        for o in SO.FX_TYPE_OFFSETS:
            f.put(o, 0x1000)                    # stock's reverb and delay
        for t in range(P.VOICES):
            f.header(FR.MACHINE, t, 1 + t % 3)
            kinds = {"stereo same mixed": (0, 1, 2, 4), "comb mixed stereo": (3, 5), "comb places stereo": (3, 5), "comb places note stereo": (3, 5), "pairs combs": (3, 5), "rings control": (3, 5)}.get(case, range(len(FR.FILTER_NAMES)))
            f.header(FR.FILTER, t, kinds[(t + t // 6 + moved) % len(kinds)])
            f.header(FR.NOTE, t, (40 + 2 * t) << 8)
            f.header(FR.LEVEL, t, 0x6400)
            f.sound(t, {**machines.get(1 + t % 3, {}), **pages[t], **AMP_OPEN, **dict.fromkeys(EFFECTS, 0), FREQ: 0x5000})
            if case in ("comb mixed stereo", "comb places stereo", "comb places note stereo", "pairs combs", "rings control"):
                f.param(t, FREQ, 0x7000)
            if case in ("routes", "pairs routes", "pairs wild", "pairs odd") or "moves" in case:
                for index, value in P.CASES["full"].items():
                    f.param(t, index, value)
                for k, index in enumerate(ROUTING):
                    f.param(t, index, 0x100 * ((t + moved) >> k & 1))
            if case == "pairs wild":
                f.header(FR.FILTER, t, wild.randrange(len(FR.FILTER_NAMES)))
                for index in ROUTING:
                    f.param(t, index, 0x100 * wild.randrange(2))
            if case in ("rates alone", "pairs rates"):
                own = random.Random(100 * b + t)
                for index in EFFECTS[:2]:
                    f.param(t, index, own.choice((0, 1, 0x100, 0x7F00, 0x7E80, own.randrange(0x7F01), own.randrange(0x7F01))))
                f.param(t, ROUTING[1], 0x100 * (t & 1))
            if b in {"comb places stereo": (1,), "pairs combs": (1,), "rings control": (1,), "comb places note stereo": (1, AGAIN)}.get(case, (1, 3)):
                f.trigger(t)
        return f.to_bytes()
    return frame


def places(seed: int, b: int, v: int) -> dict[int, int]:
    """a comb's place in its delay for block B, voice V, by state word: 13 the old read place, 14 the write, 15 the delay (the same
    for both sides: a setting), 17 no sound in it yet. SEED: the side"""
    import random
    both, own = random.Random(1000 * b + v), random.Random(7919 * (seed + 1) + 1000 * b + v)
    delay = both.choice((1.0, 1.25, 2.0, 2.5, 17.3, 31.0, 33.0, 8190.5, 8191.0, both.uniform(1, 400), both.uniform(1, 8191)))
    pos = own.choice((0, 1, 8191, 8190, own.randrange(8150, 8192), own.randrange(0, 40), own.randrange(0, 8192)))
    old = own.choice((pos - 1.0, pos - 0.5, float(pos), pos + 0.25, 8191.5, 8191.0, 8190.75, 0.0, pos - delay, own.uniform(0, 8192))) % 8192
    return {13: struct.unpack("<I", struct.pack("<f", old % 8192))[0], 14: pos,
            15: struct.unpack("<I", struct.pack("<f", delay))[0], 17: own.randrange(2)}


def loudest(words) -> float:
    """the largest size of WORDS as floats (a NaN: infinite)"""
    values = [abs(x) for x in struct.unpack(f"<{len(words)}f", struct.pack(f"<{len(words)}I", *words))]
    return float("inf") if any(x != x for x in values) else max(values)


def run_case(job: tuple) -> dict:
    """both images over one case's frames -> what differs, the instructions a block, the routes taken"""
    case, image, digikit, blocks = job
    blocks += 5 * (case in ("comb places stereo", "comb places note stereo", "rates alone", "pairs combs", "pairs rates", "rings control"))    # (the strongest bit reduction makes a soft voice silent for a block)
    import prof_stock_hotspots as H
    import sharc_stockout_step as SO

    from dnfw.voicechain import design as D
    from dnfw.voicechain import match, ramps
    H.M5.OUT.mkdir(parents=True, exist_ok=True)
    bench = H.Bench(image, digikit)
    bench.undo()                                # (its memory counter: not used here)
    m2 = H.M5.m2
    stereo, alone = "stereo" in case or "alone" in case, "alone" in case
    by_two = stereo or "pairs" in case or case in ("pan control", "rings control")
    ours, size = patched(bench.stock.stream, control=case in ("control", "pairs control"), pairs=by_two,
                          rings_control=case == "rings control")
    right = right_at()

    def word(st, at: int) -> int:
        return (m2.word(st, at) or 0) & 0xFFFFFFFF

    def blocks_of(st) -> tuple:
        ptr = [word(st, D.BUFFERS + 4 * v) for v in range(D.VOICES)]
        return tuple(word(st, a + 4 * k) for a in ptr for k in range(D.BLOCK))
    make = frames(case, bench.sound, bench.machines, blocks)
    runs, routes, given = {}, set(), 0
    moved: set[tuple[int, int]] = set()         # (block, voice): its left gain on the move in it
    types: list[int] = []
    jobs: tuple[int, ...] = ()
    images = {"stock": SO.fresh(bench.stock), "ours": H.M5.Image(bench.dk, ours)}
    if "places" in case:
        images["stock at the right's places"] = SO.fresh(bench.stock)
    for which, img in images.items():
        state, caps = H.M5.init_on(bench.snap, bench.m2mach, img), []
        rings = [word(state.state, D.FILTERS[4].state + D.FILTERS[4].stride * v + D.COMB_RING_WORD) for v in range(D.VOICES)]
        if stereo:
            ours_at = [D.left_ring(right, v) for v in range(D.VOICES)] * by_two + [D.right_ring(right, v) for v in range(D.VOICES)]
            for at in rings + ours_at * (which == "ours"):
                if not at:
                    raise SystemExit("a comb's delay has no address yet")
                for a in range(at, at + D.COMB_RING_BYTES, 4):
                    m2.poke(state.state, a, OLD_SOUND)
        if by_two and which == "ours":
            data: dict[int, int] = {}
            data |= {right.memory + D.R_BYTES * v + D.R_STATE[4] + D.COMB_RING_WORD: D.right_ring(right, v) for v in range(D.VOICES)}
            zero = range(right.memory, right.memory + D.R_BYTES * D.VOICES, 4)
            for a in zero:
                m2.poke(state.state, a, data.get(a, 0))
            for a in range(right.match, right.match + match.MATCH_BYTES, 4):
                m2.poke(state.state, a, 0)
            m2.poke(state.state, right.mask, 0xFFFF if stereo else 0)
        for b in range(blocks):
            reply: dict[str, int | None] = {}
            seen: dict = {}

            def at_out(r, reply=reply) -> None:
                reply["at"] = m2.word_reg(r, "R12")
                SO.mark_tx(m2, r.state)

            def at_give(r, seen=seen, which=which) -> None:
                seen["right lane"] = tuple(word(r.state, right.blocks + 4 * k)
                                           for k in range(D.VOICES * D.BLOCK)) if which == "ours" else blocks_of(r.state)
                seen["regs"] = tuple((m2.word_reg(r, n) or 0) & 0xFFFFFFFF for n in ("R9", "R11", "R13", "I9", "I6", "I7"))
                seen["routes"] = [(word(r.state, D.FILTER_TYPES + 4 * v), *(word(r.state, t + (v & ~3)) >> 8 * (v & 3) & 0xFF for t in (
                    D.OVER_ROUTE, D.SRR_ROUTE, D.BW_ROUTE))) for v in range(D.VOICES)]
                seen["blocks"] = blocks_of(r.state)
                if which == "ours" and by_two:
                    found = match.read([word(r.state, right.match + match.JOBS + 4 * k) for k in range(D.VOICES + 1)])
                    if found != match.plan(seen["routes"], word(r.state, right.mask)):
                        raise SystemExit(f"{case}: the voices are not matched as they should be: {found}")
                    seen["jobs"] = len(found), sum(a == b for a, b in found)

            def at_take(r, b=b, which=which) -> None:
                if case in ("pairs combs", "rings control") and b > 2:
                    for v in range(D.VOICES):
                        for w, value in places(0, b, v).items():
                            m2.poke(r.state, D.FILTERS[4].state + D.FILTERS[4].stride * v + 4 * w, value)
                if "places" in case and b > 2 and not ("note" in case and b in (AGAIN + 1, AGAIN + 2, SWAP + 1, SWAP + 2)):    # (a note's start clears the right side in blocks 1 and 2)
                    comb = D.FILTERS[4]
                    for v in range(D.VOICES):
                        side = int(which not in ("stock", "ours"))
                        for w, value in places(side, b, v).items():
                            m2.poke(r.state, comb.state + comb.stride * v + 4 * w, value)
                        for w, value in places(1, b, v).items() if which == "ours" else ():
                            m2.poke(r.state, right.memory + D.R_BYTES * v + D.R_STATE[4] + 4 * w, value)
                if case == "pairs odd":
                    odd = random.Random(b)
                    for a in range(D.SRR_ROUTE, D.FILTER_TYPES, 4):
                        m2.poke(r.state, a, sum(odd.choice((0, 0, 1, 1, 2, 0x81)) << 8 * k for k in range(4)))
                    for v in range(D.VOICES):
                        if odd.random() < 0.3:
                            m2.poke(r.state, D.FILTER_TYPES + 4 * v, odd.choice((0, 7, 8, 0x80000001)))
                if which == "ours" and "mixed" in case:
                    m2.poke(r.state, right.mask, MASKS[b % len(MASKS)])
                if which == "ours" and stereo:      # the right input: the machines' block; alone: the left's gone after
                    for v in range(D.VOICES):
                        left = word(r.state, D.BUFFERS + 4 * v)
                        for k in range(D.BLOCK):
                            w = word(r.state, left + 4 * k)
                            if case == "alone control" and (v, k, b) == (0, 5, 2):
                                w ^= 0x00400000
                            m2.poke(r.state, right.blocks + 128 * v + 4 * k, w)
                            if alone:
                                m2.poke(r.state, left + 4 * k, 0)

            def at_tail(r, seen=seen) -> None:      # after the pan (and wr_vt): each voice's right output
                table = word(r.state, word(r.state, m2.word_reg(r, "I6") + 4 * D.OUT_FRAME) + 4 * D.OUT_WORD)
                for name, side in (("left", 0), ("right", 4)):
                    seen[name] = tuple(word(r.state, word(r.state, table + 8 * v + side) + 4 * k)
                                       for v in range(D.VOICES) for k in range(D.BLOCK))

            def at_pan(r, b=b, which=which) -> None:
                moved.update((b, v) for v in range(D.VOICES) if word(r.state, ramps.PAN_L + v * D.RAMP_STRIDE + 8) & 0x7FFFFFFF)
                if case == "pan control" and which == "ours" and b == 2:    # one bit of one voice's left gain
                    a = ramps.PAN_L + 5 * D.RAMP_STRIDE
                    m2.poke(r.state, a, word(r.state, a) ^ 0x00400000)
            r = H.m4.unpack_call(state, make(b))
            res = H.fx.run(r, 40_000_000, H.M5.fixups({
                SO.OUTPUT_CALL_SW: at_out, D.GIVE_SW: at_give, D.TAKE_SW: at_take, D.TAIL_BACK_SW: at_tail, ramps.PAN_SW: at_pan}))
            if res[0] != "halt" or res[1].pc_sw != H.m4.UNPACK_RETURN:
                return {"case": case, "halt": f"{which}, block {b}: {res[0]} {getattr(res[1], 'reason', res[1])}"}
            state, st = r, r.state
            o = SO.outputs(m2, st, reply.get("at"))
            o["track buffers"], o["before the amp"] = blocks_of(st), seen.get("blocks")
            mm = D.FILTERS[1]
            unread = {mm.state + mm.stride * v + 4 * k for v in range(D.VOICES) for k in D.MM_SCRATCH} if by_two else set()
            # (2026-12-25, the combs' delays COMB_SPACING apart) the 16 comb pointers: ours wr_vc's places, stock's its boot's; else the same
            comb = D.FILTERS[4]
            pointers = {comb.state + comb.stride * v + D.COMB_RING_WORD: v for v in range(D.VOICES)} if by_two else {}
            o["comb pointers"] = tuple(word(st, a) == (D.left_ring(right, v) if which == "ours" else rings[v]) for a, v in pointers.items())
            o["state"] = tuple(0 if a in unread or a in pointers else word(st, a) for a in range(SO.STATE_L1[0], SO.STATE_L1[1], 4))
            if stereo and case != "stereo same mixed":
                mask = MASKS[b % len(MASKS)] if "mixed" in case and which == "ours" else 0xFFFF
                o["right lane"] = tuple(w if mask >> i // D.BLOCK & 1 else 0 for i, w in enumerate(seen.get("right lane", ())))
            o["registers"], o["right outputs"] = seen.get("regs"), seen.get("right")
            o["left outputs"] = seen.get("left")
            caps.append((o, res[2]))
            jobs = seen.get("jobs", jobs)
            if which == "ours":
                types = [row[0] for row in seen.get("routes", [])]
                routes |= set(seen.get("routes", []))
                given += "regs" in seen
        runs[which] = caps
    if "places" in case:                        # the left side's words, and the right's from the run at its places
        keep = ("before the amp", "track buffers", "registers")
        other = runs.pop("stock at the right's places")
        runs["stock"] = [({**{k: x[k] for k in ("main", "left outputs", *keep)}, **{k: z[k] for k in ("right lane", "right outputs")}}, n)
                         for (x, n), (z, _) in zip(runs["stock"], other, strict=True)]
        runs["ours"] = [({**y, "main": x["main"]}, n) for (x, _), (y, n) in zip(runs["stock"], runs["ours"], strict=True)]
    diff: dict[str, list] = {}
    for b, ((x, _), (y, _)) in enumerate(zip(runs["stock"], runs["ours"], strict=True)):
        if case == "comb mixed stereo" and loudest(y["right lane"]) > 1.1 * loudest(x["right lane"]):
            diff.setdefault("old sound", []).append((b, 0, [], [f"{loudest(y['right lane']):g} against {loudest(x['right lane']):g}"]))
        for key in ("right lane", "right outputs") if alone else ("before the amp",) if case == "comb mixed stereo" else x:
            if x[key] != y[key]:
                pairs = [(i, p, q) for i, (p, q) in enumerate(zip(x[key] or (), y[key] or ())) if p != q]
                voices = sorted({i // D.BLOCK for i, _p, _q in pairs}) if len(x[key] or ()) == D.VOICES * D.BLOCK else []
                diff.setdefault(key, []).append((b, len(pairs), voices, [f"{i}:{p:x}/{q:x}" for i, p, q in pairs[:2]]))
    sounding = sum(1 for o, _ in runs["stock"] if any(w & 0x7FFFFFFF for w in o["main"]))
    heard = {v for o, _ in runs["stock"] for v in range(D.VOICES)
             if any((w & 0x7FFFFFFF) > 0x33800000 for w in o["before the amp"][v * D.BLOCK:(v + 1) * D.BLOCK])}
    panned = [{i // D.BLOCK for o, _ in runs["stock"] for i, w in enumerate(o[side] or ()) if (w & 0x7FFFFFFF) > 0x33800000}
              for side in ("left outputs", "right outputs")]
    return {"case": case, "diff": diff, "heard": len(heard), "panned": [len(x) for x in panned], "moved": len(moved), "sounding blocks": sounding, "given back": given, "blocks": blocks,
            "instructions": {k: [n for _, n in v] for k, v in runs.items()}, "routes": sorted(routes),
            "types": types, "jobs": jobs, **size}


def rules(image: pathlib.Path, skill: pathlib.Path) -> int:
    """the hardware rules (gate_hwrules.py's, the same checkout) on the chain's code and the stock code round its jumps"""
    import sharc_waverider_m5 as M

    from dnfw.voicechain import design as D
    from dnfw.voicechain import ramps
    stock = M.m1.dn2_section7(image)
    ours, size = patched(stock, pairs=True)
    with tempfile.TemporaryDirectory() as tmp:
        at = pathlib.Path(tmp)
        (at / "repos").mkdir()
        (at / "repos" / "dnfw").symlink_to(ROOT)
        (at / "extracted").mkdir()
        (at / "extracted" / "section_7.bin").write_bytes(stock)
        os.environ["DN2_WORKSPACE"] = tmp
        sys.path.insert(0, str(skill / "skills" / "digitone-2-modding-skill" / "scripts"))
        import dn2frame
        import hwrules
        sw = 0xB80000 + (CODE_AT - 0x20000000) // 2
        spans = [(sw, sw + size["bytes"] // 2), (D.TAKE_SW, D.TAKE_SW + 48), (ramps.PAN_SW, D.TAIL_SW + 48)]
        new, old = dn2frame.image_from_sec7(ours), dn2frame.image_from_sec7(stock)
        bad = hwrules.new_violations(new, old, spans)
        n = sum(1 for i in new.linear(spans[0][0], end=spans[0][1], stop_invalid=False) if i.sw < spans[0][1])
    print(f"{'FAIL' if bad else 'PASS'}: {n} instructions of the chain, {len(bad)} hardware-rule violations")
    for row in bad[:20]:
        print(f"     {row}")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--case", choices=sorted(CASES), action="append")
    ap.add_argument("--blocks", type=int, default=5)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--rules", type=pathlib.Path, metavar="SKILL_DIR", help="the hardware rules on the chain's code, instead of the cases")
    a = ap.parse_args()
    if a.rules:
        return rules(a.image, a.rules)
    jobs = [(c, a.image, a.digikit, a.blocks) for c in a.case or CASES]
    failed = False
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(run_case, jobs):
            if a.out:
                (a.out / f"{r['case'].replace(' ', '_')}.json").write_text(json.dumps(r) + "\n", encoding="utf-8")
            if "halt" in r:
                print(f"FAIL {r['case']}: {r['halt']}")
                failed = True
                continue
            same = not r["diff"]
            # the fixed cases: all 16 voices heard (a silent voice proves nothing); random ones hold MIDI slots too
            ok = r["heard"] >= (8 if CASES[r["case"]] else 16) and r["given back"] == r["blocks"] and same != ("control" in r["case"])
            ok &= r["case"] != "pan control" or "left outputs" in r["diff"]
            ok &= r["case"] != "rings control" or bool(set(r["diff"]) - {"comb pointers", "state"})    # (the sound, not only the pointer)
            failed |= not ok
            print(f"{'PASS' if ok else 'FAIL'} {r['case']}: {'every word the same' if same else 'differs'}, "
                  f"{r['sounding blocks']}/{r['blocks']} blocks sound, {r['heard']} voices heard ({r['panned'][0]} left, {r['panned'][1]} right after the pan, {r['moved']} ramps moving), {len(r['routes'])} type/routing sets, "
                  f"instructions a block stock {r['instructions']['stock'][-1]} ours {r['instructions']['ours'][-1]}, "
                  f"code {r['bytes']} B" + (", last block {} jobs, {} of one voice".format(*r["jobs"]) if r["jobs"] else ""))
            if "types" in r and not same:
                print(f"     filter types by voice: {r['types']}")
            for key, rows in r["diff"].items():
                print(f"     {key}: {json.dumps(rows[:3])}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
