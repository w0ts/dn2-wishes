# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2 of two mono voices at once (dnfw.filter2.twos): no build has it unless it asks; what the scan makes of a slot's words."""

from __future__ import annotations

from dnfw.filter2 import analogs as AN, design as D, program as P, right as RT, twos as TW
from dnfw.engines.analog2.filters import models as M, program as AP, twos as AT2
from dnfw.voicechain import design as VD, pairs as PR

SLOT, OUT, HALF = 0xBC0000, 0xBC1000, 0xBC2000
DRY = (D.DATA_END + 0x1F) & ~0x1F
VOICE = VD.Right(mask=0x304000, lanes=0, memory=0, blocks=0x304100, rings=0, work=0x304900, match=0)
RIGHT = RT.Right(voice=VOICE, dry=DRY, states=0x82C82A00, inputs=0x82C83200, analog=0x82C83A00, rings=0x84800000)
AT = TW.Twos(work=VOICE.work, dry=DRY)


def test_only_a_build_that_asks_gets_the_pairs():
    mono, twos = P.unit_program(SLOT, OUT), P.unit_program(SLOT, OUT, twos=AT, half_sw=HALF)
    assert TW.PAIR not in mono and "0x200000" not in mono
    assert twos.count(f"{TW.PAIR}.:") == 1 and RT.VOICES not in twos


def test_with_stereo_voices_the_loops_are_there_once():
    both = P.unit_program(SLOT, OUT, right=RIGHT, twos=AT, half_sw=HALF)
    assert f"{RT.VOICES}.:" in both and f"{TW.PAIR}.:" in both
    assert both.count(f"_sub_{RT.STOCK_SUB}.:") == 1


def test_its_memory_is_filter_2s_own_and_apart():
    assert AT.dry % 8 == 0 and AT.dry + TW.BYTES <= D.RUN_END
    words = [*TW.AT.values(), *(a + 4 for a in TW.AT.values()), TW.SIDE, TW.PARALLEL, TW.SCAN,
             *(TW.WAITING + 4 * k for k in range(TW.CLASSES))]
    assert len(set(words)) == len(words) and min(words) >= RT.DRY_BYTES and max(words) + 4 == TW.BYTES
    assert all(a % 8 == 0 for a in TW.AT.values()), "a pair of words read in dual-data mode"


def test_lp24_is_the_knobs_second_fifth():
    lo, hi = AN.LP24_KNOBS
    assert [g for g in range(128) if min(4, 5 * g // 127) == 1] == list(range(lo, hi + 1))


def test_the_models_pair_words_are_a2fs_own_and_free():
    """each word on 8 bytes, after a2f's tables, before its return words, and zeros when loaded"""
    at = [AT2.COUNT, *AT2.W.values(), *(a for m in M.MODELS for a in AT2._own(m).values())]
    assert min(at) >= AP.STATE + len(AP.state_bytes(M.MODELS)) and max(at) + 8 <= AT2.END <= AP.SLOT_RET
    assert all(a % 8 == 0 for a in at)
    for m in M.MODELS:
        assert len(set(AT2._own(m).values())) == len(AT2._own(m))


def test_a_models_unit_has_the_second_arm_only_with_the_voice_chain(monkeypatch):
    from dnfw.voicechain import live
    for on in (False, True):
        monkeypatch.setattr(live, "chain_on", lambda on=on: on)
        for m in M.MODELS:
            assert ("BIT SET MODE1 0x200000;" in AP.unit_program(AP.ctx(M.MODELS), m)) == on


def test_every_class_has_its_own_word():
    """no two loops share a class, and none is class 0 or 1 (never cleared)"""
    loops = {*RT.LOOP_OF.values(), TW.LP24, *range(AN.FIRST, D.N_TYPES)}
    classes = {2 * key + bwrt for key in loops for bwrt in (0, 1)}
    assert len(classes) == 2 * (len(set(RT.LOOP_OF.values())) + 1 + AN.NO_MODEL) and min(classes) >= 2 and max(classes) < TW.CLASSES
    assert max(RT.LOOP_OF.values()) < 16 and max(RT.LOOP_OF) < 8, "four bits a type in one word"
    assert set(RT.LOOP_OF.values()) <= set(PR.LOOPS)
