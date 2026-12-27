# SPDX-License-Identifier: AGPL-3.0-or-later
"""CHORUS's quicker clearing of its line (dnfw.rift.chorus_fast) against DN2-Rift's own program: the samples and every word of the track's
room, the line included, when a room is set up over garbage and when a note comes after a gap."""
from __future__ import annotations

import random

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import chorus_fast as CF
from dnfw.rift import genie as GN
from dnfw.rift.chorus import program as HP

NAME, TRACK = "CHORUS", 5
ROOM = HP.LINE_OFF + 4 * CF.LINE_WORDS


def played(seed: int, gap: int, wild: bool = False) -> tuple[bool, int]:
    """(both alike at every block, our dearest block's instructions). Notes at the first block and after GAP blocks that no one rendered;
    WILD: the feedback's low pass runs away before the second"""
    ours, his = B.GenieDsp(NAME, True), B.GenieDsp(NAME, False)
    r, knobs = random.Random(seed), B.words(NAME, B.panel(NAME, FB=100, MIX=127, DEP=90))
    noise = np.random.default_rng(seed)
    rooms = [d.L.rooms + TRACK * HP.STATE_STRIDE for d in (ours, his)]
    for a in range(0, ROOM, 4):
        x = r.getrandbits(32)
        for d, room in zip((ours, his), rooms):
            d.mem.put(room + a, x)
    most = 0
    for k in range(12):
        if k == 8:
            for d, room in zip((ours, his), rooms):
                d.base[B.W.BLOCKS] += gap
                if wild:
                    d.mem.put(room + 4 * HP.CH.S["lpL"], 0x7F800000)
        f = B.Frame()
        f.slot(3, GN.ENGINES[NAME].program.TYPE, B.rides(NAME), knobs, 60.0, k in (0, 8), 127, TRACK)
        sound = [noise.normal(0, 4, 32).astype(np.float32) for _ in range(2)]
        out = []
        for d in (ours, his):
            B.source(d, B.src_of(NAME, knobs), *sound)
            out.append(d.block(f, [3])[3].view(np.uint32))
        most = max(most, ours.steps)
        words = [[d.mem.get(room + a) for a in range(0, ROOM, 4)] for d, room in zip((ours, his), rooms)]
        if not np.array_equal(*out) or words[0] != words[1]:
            return False, most
    return True, most


@pytest.mark.parametrize("gap, wild", ((0, False), (1, False), (2, False), (50, False), (0, True), (50, True)))
def test_the_room_is_rifts_word_for_word(gap, wild):
    same, most = played(gap + 1, gap, wild)
    assert same and most < 9_500               # (14,983 with DN2-Rift's own loop)


def test_a_line_not_cleared_to_its_end_is_caught(monkeypatch):
    whole = CF.Fast.zero_words
    monkeypatch.setattr(CF.Fast, "zero_words", lambda self, words: whole(self, words - 4))
    assert not played(1, 50)[0]
