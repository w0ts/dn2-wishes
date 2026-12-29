"""HITS (2.1.1) as it plays, in the voice's own model (dnfw.sampler.hitsplay): once its table is built, a slowed voice's noisy tails are
soft grains, its tonal tails stay the search's head, the expander pulls the tails down, and the output stays finite."""

import math
import pathlib
import sys

import numpy as np

from dnfw.perc.dsl import flt
from dnfw.sampler import hitsrun as HR

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_hits_store as T

N, EVERY, SLOWER = 19200, 4800, 2.0              # four hits, played at half speed


def noisy(n: int, every: int = EVERY, seed: int = 3) -> list[float]:
    """a noise hit at each, with a long tail (to 0.05 of its peak)"""
    g = np.random.default_rng(seed)
    x = np.zeros(n)
    for at in range(2400, n, every):
        m = min(4500, n - at)
        x[at:at + m] += 0.6 * np.exp(-np.arange(m) / 1500) * g.uniform(-1, 1, m)
    return [float(v) for v in x]


def tonal(n: int, every: int = EVERY) -> list[float]:
    """a decaying 220 Hz tone at each hit: every tail is pitched"""
    x = np.zeros(n)
    for at in range(2400, n, every):
        m = min(4000, n - at)
        j = np.arange(m)
        x[at:at + m] += 0.6 * np.exp(-j / 1500) * np.sin(2 * math.pi * 220 * j / 48000)
    return [float(v) for v in x]


def play(x: list[float], algo: str) -> tuple[np.ndarray, list[float]]:
    """the voice's output and its grains' share (the voice word x) each block, at half the source's speed"""
    h = T.harness(x, algo=algo)
    T.tempo(h, 480 * 24000 / N / SLOWER)
    share = h.L.hits + HR.VOICE_AT + 4 * HR.vw("x")
    y, xs = [], []
    for b in range(int(N * SLOWER) // 32 - 40):
        y += h.block(T.STRETCH, 60.0, b == 0)
        xs.append(flt(h.mem.get(share)))
    return np.array(y), xs


def tails(y: np.ndarray) -> float:
    """the output's level in the middle half of each played hit's span after the second (its tail, far from both attacks)"""
    span = round(EVERY * SLOWER)
    parts = [y[at + span // 4:at + 3 * span // 4] for at in range(round(2400 * SLOWER) + 2 * span, len(y) - span, span)]
    return float(np.sqrt(np.mean(np.concatenate(parts) ** 2)))


def test_noisy_tails_are_grains_and_quieter():
    x = noisy(N)
    hits, xs = play(x, "HITS")
    beats, _ = play(x, "BEATS")
    assert np.isfinite(hits).all() and np.abs(hits).max() < 1.5
    assert sum(1 for v in xs if v > 0) > len(xs) // 4          # (grains in the tails once the table is in)
    assert tails(hits) < 0.9 * tails(beats)


def test_tonal_tails_stay_the_head():
    y, xs = play(tonal(N), "HITS")
    assert np.isfinite(y).all()
    assert max(xs) == 0.0


def test_a_turn_to_and_from_hits_is_no_click():
    """a stereo sine under HITS with its table, ALGO turned away and back every 25 blocks: the largest step from one sample to the next
    stays the sine's own (the grains' and the expander's share fades: hitsplay.WET_STEP; the expander's gains move sample by sample)"""
    import test_sampler_stretch as S

    from dnfw.sampler import machines as SM
    n = 2 * S.BAR
    x = list(zip(S.sine(n, 90.0), S.sine(n, 60.0), strict=True))
    p = S.Player(x, S.I16S, bpm=120.0)
    turns = ("HITS", "SMOOTH", "HITS", "BEATS", "HITS", "PADS", "HITS", "ONSET")
    p.h.set_word(SM.ALGO_REC, SM.algo_word("HITS"))
    out = []
    for b in range(1600):
        if b >= 1000 and b % 25 == 0:
            p.h.set_word(SM.ALGO_REC, SM.algo_word(turns[(b // 25) % len(turns)]))
        out += p.block(b == 0)
    a = np.array(out[64:])
    step = 2 * math.pi * 90 / 48000 * 0.5
    assert np.abs(np.diff(a)).max() < 1.25 * step * np.abs(a).max() / 0.5
