"""HITS (2.1.1): the table the DSP builds (dnfw.sampler.hitsbuild, hitsfind, hitsseg: run mode, the code's own model) is hitstab's,
word for word, on synthetic sounds; and each block's step stays within its budget."""

import numpy as np

from dnfw.perc.dsl import Mem, Prog
from dnfw.sampler import hitsbuild as HB
from dnfw.sampler import hitskeys as HK
from dnfw.sampler import hitsseg as HS
from dnfw.sampler import hitstab as HT
from dnfw.sampler import machines as SM

SAMPLE, TABLE = 0x41000000, 0x40000000
WHERE = HB.Where(job=0x002E0000, fast=0x2E5400)
BUDGET = 17000                                  # instructions a block (docs/design/sampling/stretch-capicola.md section 15; ONSET's counts
                                                # take ~6,000 of a noisy chunk's)


def sound(seconds: float, tonal: bool) -> np.ndarray:
    """a hit every 200 ms, noise or a 220 Hz tone decaying in 60 ms, after a quiet start"""
    g = np.random.default_rng(5)
    n = int(seconds * HT.FS)
    x = 0.001 * g.uniform(-1, 1, n)
    for h in range(4800, n - 4800, 9600):
        k = np.arange(min(n - h, 9600))
        body = np.sin(2 * np.pi * 220 * k / HT.FS) if tonal else g.uniform(-1, 1, len(k))
        x[h:h + len(k)] += 0.5 * body * np.exp(-k / 2880)
    return x


def build(x: np.ndarray, fmt: int) -> tuple[Mem, int]:
    mem = Mem()
    if fmt == SM.FMT_I16:
        q = np.clip(np.round(x * 32768), -32768, 32767).astype(np.int16)
        words = np.concatenate((q, np.zeros(len(q) % 2, np.int16))).view(np.uint32)
    else:
        words = x.astype(np.float32).view(np.uint32)
    for k, v in enumerate(words):
        mem.put(SAMPLE + 4 * k, int(v))
    for name, v in (("base", SAMPLE), ("frames", len(x)), ("fmt", fmt), ("table", TABLE)):
        mem.put(WHERE.j(name), v)
    HB.start(Prog("run", mem=mem, fast=True), WHERE)
    worst = 0
    for _ in range(20000):
        if mem.get(WHERE.j("state")) == HB.F_READY:
            break
        p = Prog("run", mem=mem, fast=True)
        HS.block(p, WHERE)
        worst = max(worst, p.steps)
    assert mem.get(WHERE.j("state")) == HB.F_READY
    return mem, worst


def table(mem: Mem) -> tuple[list, np.ndarray]:
    nh, nms, at = mem.get(TABLE + 4), mem.get(TABLE + 8), mem.get(TABLE + 12)
    hits = []
    for k in range(nh):
        w1 = mem.get(at + 16 * k + 4)
        hits.append((mem.get(at + 16 * k), w1 & 0x7FFFFFFF, bool(w1 >> 31), mem.get(at + 16 * k + 8)))
    return hits, np.array([mem.get(TABLE + 4 * HB.HEADER + 4 * k) for k in range(nms)])


def check(x: np.ndarray, fmt: int, ref_in: np.ndarray) -> None:
    mem, worst = build(x, fmt)
    assert worst <= BUDGET, worst
    hits, levels = table(mem)
    ref = HT.build(ref_in)
    assert mem.get(TABLE) == len(x)
    assert hits == [(h.start, h.attack, h.tonal, HT.pack(*h.peaks)) for h in ref.hits]
    assert levels.tolist() == [HT.pack(*row) for row in ref.levels]
    assert len(hits) > 3
    assert mem.get(TABLE + 4 * HB.H_PEAKS) == len(HT.peak_hits(ref_in))
    at = mem.get(TABLE + 4 * HB.H_KEYS_AT)
    assert at == TABLE + 4 * HB.keys_word(len(x))
    got = np.array([mem.get(at + 4 * k) for k in range(HK.count_words(len(x)))])
    want = HK.counts(ref_in)
    assert np.all(np.diff(got) >= 0) and np.abs(got - want).max() <= max(8, want[-1] // 1000), np.abs(got - want).max()


def test_noise_float():
    x = sound(1.0, False)
    check(x, SM.FMT_F32, x.astype(np.float32).astype(np.float64))


def test_tone_int16():
    x = sound(0.9, True)
    q = np.clip(np.round(x * 32768), -32768, 32767).astype(np.int16)
    check(x, SM.FMT_I16, q.astype(np.float64) / 32768)
    hits, _ = table(build(x, SM.FMT_I16)[0])
    assert all(h[2] for h in hits[1:])                 # the tone's tails are tonal


def test_room():
    """the job's words and the means fit its area; a table's words bound every write the finder makes"""
    assert HB.JOB_BYTES <= 5 * 1024
    for frames in (100, 4800, 48000 * 8 + 7):
        assert HB.table_words(frames) >= 4 + 2 * (frames // HT.MS) + 5 * HB.cands_max(frames)
