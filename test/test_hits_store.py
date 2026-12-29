"""HITS (2.1.1): the tables kept for the samples HITS plays (dnfw.sampler.hitsrun), in the voice's own model: a HITS note gets its
sample's table built in the store (hitstab's, word for word), once; BEATS builds none; a full store drops its oldest table, and
writes nothing outside itself."""

import math
import random

import numpy as np

from dnfw.perc import machines as PM
from dnfw.perc.dsl import Prog, flt
from dnfw.sampler import hitsbuild as HB
from dnfw.sampler import hitsrun as HR
from dnfw.sampler import hitstab as HT
from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import program as P
from dnfw.sampler import stretch

STRETCH = SM.TYPE_OF["STRETCH"]
FWD = 127                                         # PLAY: forward, no loop
HITS_L2, STORE = 0x20098300, 0x81600000           # test places (the runner's: the lamp pool's, free without lamps)


def drums(n: int, every: int = 4800, seed: int = 3) -> list[float]:
    g = random.Random(seed)
    x = np.zeros(n)
    for at in range(2400, n, every):
        m = min(3000, n - at)
        x[at:at + m] += [0.6 * math.exp(-j / 500) * g.uniform(-1, 1) for j in range(m)]
    return [float(v) for v in x]


def tempo(h: SL.Harness, bpm: float) -> None:
    """the frame's tempo word, its neighbour (a track's TUNE) kept"""
    a = (PM.FRAME + P.TEMPO_OFFSET) & ~3
    h.mem.put(a, h.mem.get(a) & 0xFFFF0000 | round(bpm * 120))


def harness(x: list[float], algo: str = "HITS", t: int = 0) -> SL.Harness:
    h = SL.Harness(t, samples=[x], rates=[1.0], fmts=[0])
    h.L.hits, h.L.hstore = HITS_L2, STORE
    h.defaults()
    h.set(SM.BARS_REC, 0)
    h.set_word(SM.ALGO_REC, SM.algo_word(algo))
    tempo(h, 240)
    return h


def run(h: SL.Harness, blocks: int, writes: list | None = None) -> None:
    if writes is not None:
        put = h.mem.put

        def spy(a, v):
            writes.append(a & 0xFFFFFFFF)
            put(a, v)
        h.mem.put = spy
    for b in range(blocks):
        h.block(STRETCH, 60.0, b == 0)


def entries(h: SL.Harness) -> list[dict]:
    out = []
    for k in range(HR.ENTRIES):
        at = HITS_L2 + HR.INDEX_AT + k * HR.ESTRIDE
        out.append({w: h.mem.get(at + 4 * j) for j, w in enumerate(HR.E_WORDS)})
    return out


def table_of(h: SL.Harness, at: int) -> list[tuple]:
    nh, hits_at = h.mem.get(at + 4), h.mem.get(at + 12)
    return [(h.mem.get(hits_at + 16 * k), h.mem.get(hits_at + 16 * k + 4)) for k in range(nh)]


def test_a_hits_note_builds_its_table_once():
    x = drums(19200)
    h = harness(x)
    writes: list[int] = []
    run(h, 900, writes)
    used = [e for e in entries(h) if e["use"]]
    assert len(used) == 1 and used[0]["built"] == 1
    e = used[0]
    assert e["frames"] == len(x) and e["at"] == STORE and e["bytes"] == 4 * HB.table_words(len(x))
    ref = HT.build(np.array(x, np.float32).astype(np.float64))
    assert table_of(h, e["at"]) == [(r.start, r.attack | (r.tonal << 31)) for r in ref.hits]
    stray = [a for a in writes if (0x80000000 <= a < 0xA0000000) and not (STORE <= a < STORE + e["bytes"]) and a < 0x90000000]
    assert not stray, [hex(a) for a in stray[:4]]
    assert h.mem.get(HITS_L2 + HB.JOB_WORDS.index("state") * 4) == HB.F_IDLE


def test_beats_builds_none():
    h = harness(drums(9600), algo="BEATS")
    run(h, 60)
    assert not any(e["use"] for e in entries(h))


def test_the_job_steps_once_a_block():
    h = harness(drums(9600))
    run(h, 3)
    assert h.mem.get(stretch.JOB["hran"]) == 1
    stretch.new_block(Prog("run", mem=h.mem, fast=True))
    assert h.mem.get(stretch.JOB["hran"]) == 0


def test_hits_plays_each_hit_once_at_its_time():
    """once its table is built, the head passes every hit once, at the tempo's time (the hit's attack: its start + PRE)"""
    n, every, speed = 38400, 4800, 0.5
    x = drums(n, every)
    h = harness(x)
    h.set(SM.PLAY_REC, FWD)
    tempo(h, 480 * speed * 24000 / n)
    v = h.L.state + 128 * h.t
    heads = []
    for b in range(int(n / speed) // 32 - 60):
        h.block(STRETCH, 60.0, b == 0)
        pos = h.mem.get(v + 4 * 2)
        heads.append(pos + flt(h.mem.get(v + 4 * 3)))
    e = [e for e in entries(h) if e["use"]][0]
    assert e["built"]
    ready = next(b for b in range(len(heads)) if b * 32 * speed > 12000)        # (the table is built by then: 0.5 s of frames)
    passed = []
    for start, _att in table_of(h, e["at"])[1:]:
        at = start + HT.PRE
        if at / speed < 32 * ready or at >= n - every:     # (the last one: the head to its end, as BEATS' test)
            continue
        times = [32 * (k + 1) - (u - at) for k, u in enumerate(heads) if u - 32 < at <= u]
        assert len(times) == 1, (at, times)
        passed.append(times[0] - at / speed)
    assert len(passed) >= 3 and max(map(abs, passed)) < 60, passed
