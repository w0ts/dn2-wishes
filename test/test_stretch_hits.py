"""HITS (2.1.1; docs/design/sampling/stretch-capicola.md section 15): the table's reference (dnfw.sampler.hitstab) and the player's
model (scripts/stretch_hits_model.py), on synthetic sounds whose hits and tails are known."""

import importlib.util
import pathlib
import sys

import numpy as np

from dnfw.sampler import hitstab as HT

ROOT = pathlib.Path(__file__).resolve().parent.parent
FS = 48000


def load(name):
    sys.path.insert(0, str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


MODEL = load("stretch_hits_model")


def drums(seconds: float = 1.6, every: int = 9600, tonal: bool = False) -> tuple[np.ndarray, list[int]]:
    """a hit every EVERY frames: noise (or a 220 Hz tone) decaying in 60 ms, from silence"""
    g = np.random.default_rng(3)
    n = int(seconds * FS)
    x = np.zeros(n)
    at = list(range(4800, n - 4800, every))
    for h in at:
        k = np.arange(min(n - h, 9600))
        body = np.sin(2 * np.pi * 220 * k / FS) if tonal else g.uniform(-1, 1, len(k))
        x[h:h + len(k)] += 0.5 * body * np.exp(-k / 2880)
    return np.stack((x, x), 1), at


def test_every_hit_found_within_a_millisecond_and_none_more():
    x, at = drums()
    t = HT.build(x)
    got = [h.start + HT.PRE for h in t.hits[1:]]
    assert len(got) == len(at)
    assert all(abs(g - a) <= HT.MS for g, a in zip(got, at, strict=True))


def test_a_tone_tail_is_tonal_and_a_noise_tail_is_not():
    for tonal in (True, False):
        t = HT.build(drums(tonal=tonal)[0])
        assert all(h.tonal == tonal for h in t.hits[1:])


def test_an_attack_is_20_to_40_ms_and_at_most_half_its_segment():
    t = HT.build(drums()[0])
    for h, nxt in zip(t.hits, [*t.hits[1:], None], strict=True):
        end = nxt.start if nxt else 1 << 30
        assert HT.ATTACK_MIN <= h.attack <= HT.ATTACK_MAX or h.attack == (end - h.start) // 2


def test_the_log_is_within_a_hundredth():
    p = np.geomspace(1e-9, 1.0, 2000)
    assert np.max(np.abs(HT.log2_approx(p) - np.log2(p))) < 0.01


def test_the_words_are_the_header_the_hits_then_a_word_a_millisecond():
    t = HT.build(drums()[0])
    w = HT.words(t)
    assert w[:3] == [t.frames, len(t.hits), len(t.levels)]
    assert len(w) == HT.HEADER + HT.HIT_WORDS * len(t.hits) + len(t.levels)
    assert all(0 <= v < 1 << 32 for v in w)


def test_hits_plays_slower_to_its_length_with_each_attack_at_its_time():
    x, at = drums()
    for s in (1.5, 2.0):
        y = MODEL.hits(x, s)
        assert len(y) == int(round(len(x) * s)) and np.all(np.isfinite(y))
        env = np.abs(y[:, 0])
        for a in at:                                   # (the attack's first 2 ms, where it should be: as loud as the source's)
            want = int(round((a - HT.PRE) * s)) + HT.PRE
            assert env[want:want + 96].max() > 0.5 * np.abs(x[a:a + 96, 0]).max()


def test_at_its_own_speed_hits_is_the_source():
    x, _ = drums()
    y = MODEL.hits(x, 1.0)
    assert np.max(np.abs(y[200:-200] - x[200:-200])) < 1e-9
