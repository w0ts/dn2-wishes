"""ONSET (2.1.1): the keyframe counts in a sample's table (dnfw.sampler.hitskeys) count the listening page's keyframes
(scripts/stretch_capicola_proto.keyframes) exactly; the DSP's (run mode, the code's own model) come within a few of them
(test_hits_build holds them on its sounds)."""

import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import stretch_capicola_proto as proto
import stretch_onset_model as M

from dnfw.sampler import hitskeys as HK


def sounds():
    g = np.random.default_rng(11)
    n = 30000
    t = np.arange(n)
    yield 0.4 * np.sin(2 * np.pi * 110 * t / 48000) * np.exp(-t / 9000)
    yield 0.3 * g.uniform(-1, 1, n) * (t % 6000 < 2000)
    quiet = np.zeros(n)
    quiet[12000:12400] = 0.5 * np.sin(2 * np.pi * 300 * np.arange(400) / 48000)
    yield quiet


def test_the_counts_are_the_pages_keyframes():
    for x in sounds():
        want = M.counts(proto.keyframes(x)[0], len(x))
        assert np.array_equal(HK.counts(x), want)


def test_a_count_a_step_and_two_more():
    x = next(sounds())
    c = HK.counts(x)
    assert len(c) == HK.count_words(len(x)) == len(x) // HK.STEP + 2
    assert c[0] == 1 and np.all(np.diff(c) >= 0)
