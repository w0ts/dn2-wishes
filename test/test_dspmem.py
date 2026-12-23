"""The meter's " RAM" row: the DSP's fast memory and this build's use of it before any lamp (dnfw.waverider.dspmem,
csrc/meter/meter.c dsp_mem_pct; 2026-12-17, the User: the share of all the DSP's memory in use, beside the lamp space)."""

from __future__ import annotations

import os
import pathlib

import pytest

from dnfw.waverider import dsp, dspmem, lou


def test_the_figures_add_up():
    total, static, pool = dspmem.figures()
    assert total == 640 * 1024 + 1024 * 1024
    assert pool == sum(hi - lo for lo, hi in lou.blocks()) + sum(hi - lo for lo, hi in lou.L1_POOL)
    assert 0 < static and static + pool <= total


def test_the_lamp_pool_is_not_counted_as_used():
    used = dspmem.static_used()
    for lo, hi in dspmem.lamp_pool():
        assert not any(a < hi and lo < b for a, b in used), (hex(lo), hex(hi))


def test_every_area_of_ours_outside_the_pool_is_counted():
    used = dspmem.static_used()
    for lo, hi in dspmem.minus(dspmem.ours(), dspmem.lamp_pool()):
        assert any(a <= lo and hi <= b for a, b in used), (hex(lo), hex(hi))


def test_stock_and_its_caches_are_counted():
    used = dspmem.static_used()
    for lo, hi in dspmem.STOCK_LOADED + dspmem.STOCK_RESERVED:
        assert any(a <= lo and hi <= b for a, b in used), (hex(lo), hex(hi))


def test_cpage_passes_them_to_the_meter():
    import inspect
    from dnfw.waverider import cpage
    src = inspect.getsource(cpage)
    assert 'defines["DSPM_TOTAL"]' in src and 'defines["DSPM_STATIC"]' in src


@pytest.mark.skipif(not os.environ.get("DT2_SECTIONS"), reason="needs the stock image's sections (DT2_SECTIONS)")
def test_stock_loaded_is_the_stock_stream():
    from dnfw.image import bootstream
    sec = pathlib.Path(os.environ["DT2_SECTIONS"], "section_7_BLOB.bin").read_bytes()
    spans = []
    for at, payload in bootstream.load_regions(sec):
        lo = at - dsp.LOAD_ALIAS if dsp.LOAD_ALIAS <= at < dsp.LOAD_ALIAS + 0x400000 else at
        spans.append((lo, lo + len(payload)))
    assert dspmem.clip(spans, dspmem.FAST) == list(dspmem.STOCK_LOADED)
