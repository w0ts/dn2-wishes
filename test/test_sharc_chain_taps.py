# SPDX-License-Identifier: AGPL-3.0-or-later
"""sharc_chain_taps: the points a runner step watches in the assembled voice chain, and the voices of its block of pairs."""

import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import sharc_chain_taps as T  # noqa: E402

from dnfw.voicechain import live as L, match as M, pairs as PR  # noqa: E402

RECORD = 1 << M.RECORD


def test_the_points_are_in_the_chains_code_in_its_order():
    t = T.taps()
    lo = int(__import__("json").loads((T.SHARC / "voicechain.json").read_text())["load_sw"], 16)
    assert lo < t.before.start < t.filter_in < t.filter_out < t.after.end < L.spec()["labels"]["wr_vt"]


def test_filter_2s_pairs_are_watched_at_their_own_calls():
    got = T.twos_labels((T.SHARC / "u_filter2.asm").read_text())
    assert got.band != got.filters and got.before != got.after


def test_a_lanes_samples_are_every_other_word_of_the_work_block():
    a, b = T.lane_words(0), T.lane_words(1)
    assert len(a) == len(b) == 32 and b[0] - a[0] == 4 and a[1] - a[0] == 8


def test_a_pairs_voices_and_a_voice_alone():
    assert T.voices(RECORD | 3 | 9 << M.SECOND) == (3, 9)
    assert T.voices(RECORD | 5 | 5 << M.SECOND | 1 << M.ALONE) == (5,)


def test_a_stereo_job_is_refused():
    with pytest.raises(ValueError):
        T.voices(RECORD | 3 | 1 << M.STEREO)


def test_the_block_of_pairs_is_dealt_to_its_voices():
    work = L.right().work
    mem = {work + PR.SAVE: [RECORD | 2 | 7 << M.SECOND], work + PR.BLOCK: list(range(64))}
    got = T.lanes(lambda at, n: mem[at][:n])
    assert got == {2: list(range(0, 64, 2)), 7: list(range(1, 64, 2))}
