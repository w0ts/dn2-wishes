"""A PARA chord's level into the pre pass's inserts (2026-12-22, dnfw.inserts.paragain; the User: a PARA chord drove FOLD
much harder than one note): the SHARC runner's `parains` step, this build's DSP. test/test_para_insgain.py holds the
model to dnfw.inserts.ref the same way.

ANALOG 2 on slot 0 (track 0, PARA as sharc_para_step plays it: the row in the slot's frame words), FOLD (ins.c's
power-on knobs, MIX 127) as track 0's INSERT 1. Runs:
  ONE:  PARA ON, the row holding the leader's own note alone (a chord of one);
  FOUR: PARA ON, the leader's note and +4 +7 +11 from block 1, held;
  OFF:  the same frames and row, PARA OFF (the slot plays its own note: one voice's level into FOLD);
  STEP: PARA ON, the leader alone, the other three join at block JOIN and fade out at LEAVE (n 1 -> 4 -> 1).
Each block, at the pass's entry and after it (PING's entry), every slot's buffer, the route, slot 0's ROLE and OWN words
and the note-ons. Checks:
  every run, every block, every slot after the pass is dnfw.inserts.ref's on the pass's input, slot 0's input times
    paragain's ramp in (n from ROLE / OWN, paragain.count; the last block's n unless a note-on) and its output times
    the ramp out (bit for bit); ONE and OFF with no gain at all (n 1 every block: the plain copies, as before);
  FOUR: the RMS into FOLD (the input times the gain) within 25 % of OFF's (one voice), the chord's own sum above 1.4 x
    (measured 2026-12-22: one voice 0.346, the chord's sum 0.531 (1.54 x: ANALOG 2's knee holds the sum below 2 x), gained
    0.265 (0.77 x));
  STEP: n moves 1 -> 4 -> 1, and the largest sample step of slot 0's output in the blocks round each change is no
    larger than 1.1 x the largest in the steady blocks before or between them (no click).
Run by scripts/sharc_waverider_m5.py (--steps parains).
"""

from __future__ import annotations

import math
import struct

BLOCKS = 48
JOIN, LEAVE = 16, 32
FOLD = (80, 64, 0, 100, 100, 0)                 # ins.c DEFAULT[FOLD], K1..K6; MIX 127
CHORD = {0: 0, 1: 4, 2: 7, 3: 11}


def _bf(w: int):
    import numpy as np
    return np.float32(struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0])


def _fb(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def _par() -> bytes:
    from dnfw.inserts import design as D
    rows = bytearray(128)
    rows[0:8] = bytes([D.field0_of(D.FOLD), 127, *FOLD])
    return bytes(rows)


def _run(M, init, sound, machines, para: int, sched: dict) -> dict:
    import sharc_para_step as SP
    from dnfw.engines.analog2 import para as PA
    from dnfw.inserts import design as D
    from dnfw.perc import program as PP
    from dnfw.waverider import dsp
    m2 = M.m2
    par = _par()
    caps, cur = [], {}

    def at_ins(r):
        for k, w in enumerate(D.pack(D.records(par), 1)):
            m2.poke(r.state, D.GEN + 4 * k, w)
        for k, w in enumerate(D.pack2(D.records(par), 1)):
            m2.poke(r.state, D.GEN2 + 4 * k, w)
        cur.clear()
        cur["tempo"] = m2.word(r.state, D.TEMPO) or 0
        cur["ptr"] = [m2.word(r.state, D.BUFFERS + 4 * t) for t in range(16)]
        cur["in"] = [[m2.word(r.state, cur["ptr"][t] + 4 * j) or 0 for j in range(32)] for t in range(16)]
        cur["route"] = [((m2.word(r.state, D.ROUTE + 4 * (s // 2)) or 0) >> (16 * (s & 1))) & 0xFFFF for s in range(16)]
        cur["role"] = m2.word(r.state, PA.ROLE) or 0
        cur["own"] = m2.word(r.state, PA.OWN) or 0
        cur["on"] = ((m2.word(r.state, PP.TRIG_WORD) or 0) >> 16) & 1

    def at_ping(r):
        cur["out"] = [[m2.word(r.state, cur["ptr"][t] + 4 * j) or 0 for j in range(32)] for t in range(16)]
        caps.append(dict(cur))
    out = M.run_blocks(init, SP._frames(M, sound, machines, para, "ANALOG2", sched), BLOCKS,
                       extra_hooks={dsp.INS_SW: at_ins, dsp.PING_SW: at_ping})
    return {"ok": bool(out.get("ok", True)) and len(caps) == BLOCKS, "caps": caps}


def _held(M, caps) -> dict:
    """each block against the reference with paragain's ramp: (exact, n per block, insert inputs of slot 0)"""
    import numpy as np
    from dnfw.inserts import design as D
    from dnfw.inserts import paragain as PG
    from dnfw.inserts import ref as R
    ref, par, prev = R.Ref(), D.records(_par()), 1
    exact, ns, ins, outs = True, [], [], []
    for c in caps:
        n = PG.count(c["role"], c["own"])
        start = n if c["on"] else prev
        gi, go = PG.ramp(start, n)
        bufs = [[_bf(w) for w in c["in"][t]] for t in range(16)]
        bufs[0] = [x * np.float32(g) for x, g in zip(bufs[0], gi)]
        ins.append([float(x) for x in bufs[0]])
        ref.block(par, bufs, c["route"], tempo=c["tempo"], clk=0)
        bufs[0] = [x * np.float32(g) for x, g in zip(bufs[0], go)]
        exact &= c["out"] == [[_fb(x) for x in bufs[t]] for t in range(16)]
        ns.append(n)
        outs.extend(float(_bf(w)) for w in c["out"][0])
        prev = n
    return {"exact": exact, "n": ns, "ins": ins, "out": outs}


def _rms(blocks) -> float:
    v = [x for b in blocks for x in b]
    return math.sqrt(sum(x * x for x in v) / max(1, len(v)))


def step(M, init, sound, machines) -> dict:
    import sharc_para_step as SP
    from dnfw.inserts import paragain as PG
    alone = {1: SP._row({0: (0, True)})}
    four = {1: SP._row({k: (o, True) for k, o in CHORD.items()})}
    step_ = {1: SP._row({0: (0, True)}), JOIN: SP._row({k: (o, True) for k, o in CHORD.items()}),
             LEAVE: SP._row({0: (0, True)} | {k: (o, False) for k, o in CHORD.items() if k})}
    runs = {"ONE": (3, alone), "FOUR": (3, four), "OFF": (0, four), "STEP": (3, step_)}
    got = {k: _run(M, init, sound, machines, para, sched) for k, (para, sched) in runs.items()}
    c, numbers = {"every run, every block returns": all(g["ok"] for g in got.values())}, {}
    if not c["every run, every block returns"]:
        return {"ok": False, "checks": c, "numbers": {k: g["ok"] for k, g in got.items()}}
    held = {k: _held(M, g["caps"]) for k, g in got.items()}
    c["every run, every block, every slot after the pass: the reference with paragain's ramp on slot 0, bit for bit"] = \
        all(h["exact"] for h in held.values())
    c["ONE and OFF: n 1 every block (no gain: the plain copies, as before)"] = \
        set(held["ONE"]["n"]) == {1} and set(held["OFF"]["n"]) == {1}
    one, four_ = _rms(held["OFF"]["ins"][8:]), _rms(held["FOUR"]["ins"][8:])
    nf = held["FOUR"]["n"]
    gi = [PG.gain_in(n) for n in nf]
    sum_ = _rms([[x / g for x in blk] for blk, g in zip(held["FOUR"]["ins"][8:], gi[8:])])
    c["FOUR: n 4 while held, its RMS into FOLD within 25 % of one voice's (OFF), the chord's own sum above 1.4 x"] = \
        set(nf[4:]) == {4} and abs(four_ / one - 1) < 0.25 and sum_ / one > 1.4
    ns = held["STEP"]["n"]
    y = held["STEP"]["out"]
    st = [abs(y[k + 1] - y[k]) for k in range(len(y) - 1)]
    edge = max(st[32 * (JOIN - 1):32 * (JOIN + 3)] + st[32 * (LEAVE - 1):32 * (LEAVE + 5)])
    steady = max(max(st[32 * 6:32 * (JOIN - 2)]), max(st[32 * (JOIN + 4):32 * (LEAVE - 2)]))
    c["STEP: n 1 -> 4 -> 1, no sample step round the changes above 1.1 x the steady blocks' largest"] = \
        ns[JOIN - 2] == 1 and 4 in ns[JOIN:LEAVE] and ns[-1] == 1 and edge <= 1.1 * steady
    numbers.update({"RMS into FOLD: one voice (OFF), the chord gained, the chord's own sum": (one, four_, sum_),
                    "STEP n per block": ns, "STEP largest sample step: round the changes, steady": (edge, steady),
                    "FOUR n per block": nf})
    print(f"    RMS into FOLD: one voice {one:.4f}, the 4-note chord gained {four_:.4f}, its own sum {sum_:.4f}; "
          f"largest step round the changes {edge:.4f}, steady {steady:.4f}; STEP n {ns}", flush=True)
    return {"ok": all(c.values()), "checks": c, "numbers": numbers}
