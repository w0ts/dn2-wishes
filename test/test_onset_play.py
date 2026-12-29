"""ONSET (2.1.1) as it plays, in the voice's own model (dnfw.sampler.onsetplay): once its table is built, a slowed voice lands on each
of the table's attacks at its time, its splices are the leash's (no search), its limit is the table's, and the output stays finite."""

import pathlib
import sys

import numpy as np

from dnfw.sampler import hitsbuild as HB
from dnfw.sampler import hitsrun as HR
from dnfw.sampler import hitstab as HT
from dnfw.sampler import onsetplay as O
from dnfw.sampler import stretch as ST

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_hits_play as HP
import test_hits_store as T

N, SLOWER = HP.N, HP.SLOWER


def play(x: list[float], algo: str) -> tuple[np.ndarray, list[int], list[int], int]:
    """the voice's output, the search's owner and the voice's table (0: none yet) each block, at half the source's speed; its
    table's count of the peak rule's hits"""
    h = T.harness(x, algo=algo)
    T.tempo(h, 480 * 24000 / N / SLOWER)
    tab = h.L.hits + HR.VOICE_AT + 4 * HR.vw("tab")
    y, owners, tabs = [], [], []
    for b in range(int(N * SLOWER) // 32 - 40):
        y += h.block(T.STRETCH, 60.0, b == 0)
        owners.append(h.mem.get(ST.JOB["owner"]))
        tabs.append(h.mem.get(tab))
    return np.array(y), owners, tabs, h.mem.get(tabs[-1] + 4 * HB.H_PEAKS) if tabs[-1] else -1


def test_onset_lands_on_each_attack_at_its_time():
    x = HP.noisy(N)
    y, owners, tabs, peaks = play(x, "ONSET")
    assert np.isfinite(y).all() and np.abs(y).max() < 1.5
    ready = next(k for k, v in enumerate(tabs) if v)            # (the first block with its table)
    assert ready < len(tabs) // 2
    assert peaks == len(HT.peak_hits(np.array(x))) <= O.MANY  # (its limit: O.LIMIT_FEW)
    assert not any(owners[ready + 1:])                          # no search once the leash plays
    env = np.abs(y)
    src = np.abs(np.array(x))
    late = 0
    for at in range(2400, N, HP.EVERY):
        want = round(at * SLOWER)
        if want < 32 * ready + 4800:
            continue
        late += 1
        assert env[want - 96:want + 192].max() > 0.5 * src[at:at + 96].max(), want
    assert late >= 2


def test_onset_without_its_table_is_beats():
    x = HP.noisy(N)
    onset, _, tabs, _ = play(x, "ONSET")
    beats, _, _, _ = play(x, "BEATS")
    ready = next(k for k, v in enumerate(tabs) if v)
    assert np.array_equal(onset[:32 * ready], beats[:32 * ready])
    assert not np.array_equal(onset, beats)
