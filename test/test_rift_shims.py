"""The shims RIFT's vendored engines import (dnfw.rift.perc, dnfw.rift.ping): our PERC's words and code, as ours.

The engines import without the Machinedrum ROM; the comparison with our PERC needs it (our dnfw.perc reads it)."""
from __future__ import annotations

import pytest

from dnfw.md import rom
from dnfw.rift import genie as GN
from dnfw.rift.perc import dsl as RD
from dnfw.rift.perc import program as RP


def test_the_engines_import_without_the_rom():
    from dnfw.rift.contour import program as CP
    assert CP.TYPE == 41 and CP.VOICE_WORDS == 15


def test_rels_follow_rests():
    assert RP.RELS_OFF == RP.RESTS_OFF + 0x80 == 0x3180


def _text(fn, *args) -> list[str]:
    p = RD.Prog("emit", prefix="t")
    fn(p, *args)
    return [ln.split("//")[0].strip() for ln in p.text().splitlines() if ln.split("//")[0].strip()]


def test_half_without_leaf_is_one_read():
    lines = _text(RP.half, 4, 168, 10)
    assert any("LSHIFT" in ln for ln in lines) and not any("JUMP" in ln and "half" in ln for ln in lines)


@pytest.mark.skipif(not rom.available(), reason="our dnfw.perc reads the Machinedrum ROM (MD_OS_BIN), not here")
class TestOurs:
    def test_words(self):
        from dnfw.perc import machines as M
        from dnfw.perc import program as P
        assert (RP.FRAME, RP.MNM_SCRATCH, RP.ORDER_OFF, RP.ORDER, RP.RESTS_OFF, RP.STRIKES_OFF) == (
            M.FRAME, P.MNM_SCRATCH, P.ORDER_OFF, P.ORDER, P.RESTS_OFF, P.STRIKES_OFF)
        assert (RP.MNM_QUIET_LEVEL, RP.MNM_QUIET_BLOCKS) == (P.MNM_QUIET_LEVEL, P.MNM_QUIET_BLOCKS)
        assert (GN.AMP_LEVEL, GN.AMP_STRIDE) == (P.AMP_LEVEL, P.AMP_STRIDE)

    def test_code(self):
        from dnfw.perc import dsl as OD
        from dnfw.perc import program as P

        def ours(fn, *args):
            p = OD.Prog("emit", prefix="t")
            fn(p, *args)
            return [ln.split("//")[0].strip() for ln in p.text().splitlines() if ln.split("//")[0].strip()]
        assert _text(RP.half, 4, 168, 10) == ours(P.half, 4, 168, 10)
        assert _text(RP.raw_type, 2) == ours(P.raw_type, 2)
        assert _text(RP.t146, 10, 9) == ours(P.t146, 10, 9)
        assert _text(RP._shift_by, 1, 9) == ours(P._shift_by, 1, 9)

    def test_ping_is_ours(self):
        from dnfw import ping
        from dnfw.rift import ping as rping
        assert rping.live is ping.live
