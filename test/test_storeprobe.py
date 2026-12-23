"""2.0's store probe (dnfw.waverider.storeprobe, a test build): its words, its window, its ops and its DMA settings. The DSP
code itself is held by scripts/sharc_loader_step.py's `store` case (the runner), the DN2 by tools/dn2storeprobe.py."""
from __future__ import annotations

import re

from dnfw.waverider import loader as LD
from dnfw.waverider import mbx
from dnfw.waverider import stockfx
from dnfw.waverider import storeprobe as SP


def test_the_words_sit_between_the_loaders_and_its_save_area():
    SP.check_layout()
    assert max(v for v in SP.probe_build_words() if LD.LDS <= v < LD.SAVE) < SP.RES < SP.GO < SP.GO_END <= LD.SAVE
    assert {LD.S[n] for n in LD.LOU_WORDS} & set(SP.A.values())     # (load on use's words: never in a probe build)
    assert len(set(SP.A.values())) == len(SP.WORDS)


def test_a_go_word_is_never_a_result_word():
    gos = {SP.GO + 4 * k for k in range(len(SP.OPS))}
    assert not gos & set(SP.A.values())


def test_the_window_is_stock_fx_s_unused_allotment():
    assert not stockfx.ENABLED
    lo, hi = stockfx.FX_ALLOT
    assert lo <= SP.WIN_DM and SP.WIN_DM + SP.WIN_BYTES <= hi
    assert SP.WIN_DM % SP.BURST == 0 and SP.src_dm() % SP.BURST == 0


def test_every_piece_stays_inside_the_window():
    for _name, nbytes, _how in SP.OPS:
        pos = 0
        while pos < nbytes // 4:
            n = min(nbytes // 4 - pos, SP.CHUNK_W)
            start = pos % SP.WIN_W
            assert start + n <= SP.WIN_W
            assert (4 * n) % SP.BURST == 0                    # whole MDMA elements
            pos += n


def test_the_ops_core_first_then_mdma_the_background_last():
    hows = [h for _n, _b, h in SP.OPS]
    assert hows[:SP.FIRST_MDMA - 1] == ["core"] * (SP.FIRST_MDMA - 1)
    assert hows[SP.OP_BG - 1] == "bg" and SP.OP_BG == len(SP.OPS)
    assert {b for _n, b, _h in SP.OPS} == {SP.BIG, SP.SMALL}


def test_the_mdma_settings_follow_adi_s_headers():
    assert SP.CFG_SRC == 0x521 and SP.CFG_DST == 0x523            # EN, PSIZE 4 B, MSIZE 32 B (+ WNR)
    assert (SP.CFG_SRC >> 20) & 3 == 0 and (SP.CFG_SRC >> 12) & 7 == 0   # no interrupt, FLOW STOP
    assert SP.reg(SP.SRC_CH, "CFG") == 0x310A7108 and SP.reg(SP.DST_CH, "STAT") == 0x310A71B0


def test_the_probe_s_lines_name_only_its_own_and_wr_ld_s_labels():
    p = SP.init_lines("ld_wait") + SP.program()
    labels = {lab for lab, _t, _g in p if lab}
    targets = {g for _l, _t, g in p if g}
    assert targets <= labels | {"ld_out", "ld_cp", "ld_sm"}
    assert all(lab.startswith("sp_") for lab in labels - {"ld_wait"})


def test_the_request_words_are_the_monitor_s():
    text = "\n".join(t for _l, t, _g in SP.init_lines("ld_wait") + SP.program())
    assert f"DM({mbx.pool_ddr():#x})" in text and f"DM({mbx.pool_ddr() + 4:#x})" in text


def test_every_dma_register_written_is_mdma1_s():
    text = "\n".join(t for _l, t, _g in SP.program())
    written = {int(a, 16) for a in re.findall(r"DM\((0x31[0-9a-f]+)\) = ", text)}
    assert written and all(SP.SRC_CH <= a < SP.DST_CH + 0x80 for a in written)


def test_off_by_default():
    assert not SP.ENABLED or LD.ENABLED
