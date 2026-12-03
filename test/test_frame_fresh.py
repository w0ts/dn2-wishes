"""2026-11-26 (t9): the frame guard's model (dnfw.perc.fresh): a note-on of ours in a frame copy equal to the last
block's is dropped, once per block, ours only; a new frame keeps it; the SPI page counters.
2026-11-26 (link-wd): the frame counter (+42): the same counter is a frame seen already whatever its header, a new one
keeps the note-on; 0 (no counter) is the header compare alone; T_BLOCKS blocks with no new counter release our slots
(faded over FADE_BLOCKS by fade(), a ramp a sample, then silent until their next note-on, faded in over that block);
stock's slots and buffers never touched."""

from __future__ import annotations

import struct

from dnfw.perc import fresh as F
from dnfw.perc import program as PP
from dnfw.perc.dsl import Mem, Prog

DRUM, STOCK = 56, 0                      # DRUM (ours: OURS_RANGE); FM TONE (stock)


def frame_mem(types: dict[int, int], note: int = 0x3C00, on: int = 0, cnt: int = 0) -> dict[int, int]:
    """the frame copy's header words: slot t's type (148 + 2t), its note (2 + 2t), the note-on bits ON (+34), the
    ColdFire's frame counter CNT (+42; 0: none)"""
    b = bytearray(4 * F.HEAD_WORDS)
    for t in range(16):
        struct.pack_into("<H", b, 148 + 2 * t, types.get(t, STOCK))
        struct.pack_into("<H", b, 2 + 2 * t, note)
    struct.pack_into("<H", b, 34, on)
    struct.pack_into("<H", b, 42, cnt)
    return {F.FRAME + 4 * k: struct.unpack_from("<I", b, 4 * k)[0] for k in range(F.HEAD_WORDS)}


def block(mem: Mem, words: dict[int, int], spi_page: int = 0) -> int:
    """one block: the stock copy writes the header (as the receive page holds it), then the guard; -> TRIG_WORD"""
    for a, v in words.items():
        mem.put(a, v)
    mem.put(F.SPI_PAGE_DM, spi_page)
    p = Prog("run", mem=mem)
    PP.frame_guard(p)
    return mem.get(F.TRIG_WORD) >> 16


def test_frozen_frame_hits_once():
    mem = Mem()
    w = frame_mem({8: DRUM}, on=1 << 8)
    got = [block(mem, frame_mem({8: DRUM})), block(mem, w)] + [block(mem, w) for _ in range(20)]
    assert got[1] == 1 << 8                              # the new frame: the note-on kept
    assert got[2:] == [0] * 20                           # the same frame again: dropped every block
    assert mem.get(F.DROPS) == 20 and mem.get(F.DROP_MASK) == 1 << 8


def test_stock_slots_untouched():
    mem = Mem()
    w = frame_mem({8: DRUM, 3: STOCK}, on=1 << 8 | 1 << 3)
    block(mem, frame_mem({8: DRUM}))
    block(mem, w)
    assert [block(mem, w) for _ in range(3)] == [1 << 3] * 3   # the stock slot's bit stays (stock's own business)


def test_new_frames_keep_every_note():
    mem = Mem()
    for k in range(12):                                   # a note-on every other block, the note changing
        assert block(mem, frame_mem({8: DRUM}, note=0x3000 + k, on=(1 << 8) if k % 2 else 0)) == ((1 << 8) if k % 2 else 0)
    assert mem.get(F.DROPS) == 0


def test_types_ours():
    mem = Mem()
    for t in sorted(set(PP.OURS_TYPES)) + [0, 1, 2, 3, 4, 31, 32, 49, 57, 200]:
        ours = t in PP.OURS_TYPES
        w = frame_mem({0: t}, on=1)
        block(mem, frame_mem({0: t}, note=0x1234))
        block(mem, w)
        assert block(mem, w) == (0 if ours else 1), t


def test_spi_page_counters():
    mem = Mem()
    w = frame_mem({})
    pages = [0, 1, 0, 1, 1, 1, 1, 0, 1]
    for pg in pages:
        block(mem, w, spi_page=pg)
    assert mem.get(F.SPI_NEW) == 5                       # 0->1, 1->0, 0->1, 1->0, 0->1
    assert mem.get(F.SPI_RUN_MAX) == 3 and mem.get(F.SPI_RUN) == 0


def test_emits():
    p = Prog("emit", prefix="t")
    PP.frame_guard(p)
    text = "\n".join(p.lines)
    assert "DM(0x25c4ac)" in text.lower() or "0x25c4ac" in text.lower()


# -- 2026-11-26 (link-wd): the frame counter and the release -----------------------------------------------------------
BUF0 = 0x300000                                          # the model's voice buffers: slot t's 32 floats at BUF0 + 0x80 t


def fbits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def ffloat(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]


def faded_block(mem: Mem, words: dict[int, int]) -> list[list[float]]:
    """one block: the guard at PERC's entry, the voices write 1.0 everywhere, then fade() (wr_f2's exit); -> buffers"""
    block(mem, words)
    for t in range(16):
        mem.put(F.BUFFERS + 4 * t, BUF0 + 0x80 * t)
        for i in range(32):
            mem.put(BUF0 + 0x80 * t + 4 * i, fbits(1.0))
    p = Prog("run", mem=mem)
    F.fade(p)
    return [[ffloat(mem.get(BUF0 + 0x80 * t + 4 * i)) for i in range(32)] for t in range(16)]


def test_counter_same_is_seen_whatever_the_header():
    mem = Mem()
    block(mem, frame_mem({8: DRUM}, cnt=5))
    assert block(mem, frame_mem({8: DRUM}, note=0x3000, on=1 << 8, cnt=6)) == 1 << 8     # a new push: kept
    assert block(mem, frame_mem({8: DRUM}, note=0x3100, on=1 << 8, cnt=6)) == 0          # the same push: dropped
    assert mem.get(F.STALE) == 1 and mem.get(F.CNT_RUN) == 1


def test_counter_new_keeps_an_identical_frame():
    mem = Mem()                                          # the same header twice, two pushes: both note-ons kept
    block(mem, frame_mem({8: DRUM}, cnt=9))
    assert block(mem, frame_mem({8: DRUM}, on=1 << 8, cnt=10)) == 1 << 8
    assert block(mem, frame_mem({8: DRUM}, on=1 << 8, cnt=11)) == 1 << 8
    assert mem.get(F.DROPS) == 0


def test_counter_zero_is_the_header_compare():
    mem = Mem()
    w = frame_mem({8: DRUM}, on=1 << 8)
    block(mem, frame_mem({8: DRUM}))
    assert [block(mem, w), block(mem, w)] == [1 << 8, 0]
    assert mem.get(F.STALE) == 0 and mem.get(F.CNT_RUN) == 0


def test_release_after_t_blocks_fade_then_silent_then_back_on_a_note():
    mem = Mem()
    types = {8: DRUM, 3: STOCK}
    for c in range(1, 5):                                # a healthy link
        bufs = faded_block(mem, frame_mem(types, cnt=c))
        assert all(x == 1.0 for b in bufs for x in b)
    frozen = frame_mem(types, on=1 << 8 | 1 << 3, cnt=4)
    for k in range(1, F.T_BLOCKS):                       # stale, under T: nothing faded
        bufs = faded_block(mem, frozen)
        assert all(x == 1.0 for b in bufs for x in b), k
    assert mem.get(F.FADE_MASK) == 0
    gains = []
    for k in range(F.FADE_BLOCKS + 5):                   # T reached: slot 8 faded, slot 3 (stock) untouched
        bufs = faded_block(mem, frozen)
        assert all(x == 1.0 for t in range(16) if t != 8 for x in bufs[t])
        gains += bufs[8]
    assert mem.get(F.FADES) == 1 and mem.get(F.FADE_MASK) == 1 << 8
    steps = [a - b for a, b in zip([1.0] + gains, gains)]
    assert all(-1e-6 <= d <= 1.0 / (F.FADE_BLOCKS * 32) + 1e-6 for d in steps)     # down, a small step a sample
    assert abs(gains[F.FADE_BLOCKS * 32 - 1]) < 1e-6 and all(x == 0.0 for x in gains[F.FADE_BLOCKS * 32:])
    # the link back: new pushes, no note-on: slot 8 stays silent
    for c in range(5, 9):
        bufs = faded_block(mem, frame_mem(types, cnt=c))
        assert all(x == 0.0 for x in bufs[8]) and all(x == 1.0 for x in bufs[3])
    # its next note-on: faded in over the block, then full
    bufs = faded_block(mem, frame_mem(types, on=1 << 8, cnt=9))
    assert bufs[8] == [(i + 1) / 32 for i in range(32)]
    assert mem.get(F.FADE_MASK) == 0
    bufs = faded_block(mem, frame_mem(types, cnt=10))
    assert all(x == 1.0 for b in bufs for x in b)
    assert ffloat(mem.get(F.FADE_G)) == 1.0


def test_release_never_marks_a_stock_slot():
    mem = Mem()
    frozen = frame_mem({0: STOCK, 5: 1}, cnt=7)
    block(mem, frame_mem({0: STOCK, 5: 1}, cnt=6))
    for _ in range(F.T_BLOCKS + F.FADE_BLOCKS + 3):
        bufs = faded_block(mem, frozen)
        assert all(x == 1.0 for b in bufs for x in b)
    assert mem.get(F.FADE_MASK) == 0


def test_fade_idle_costs_nothing_but_the_test():
    p = Prog("emit", prefix="t")
    F.fade(p)
    assert "DM(" in "\n".join(p.lines)


def test_link_packet_when_due_carries_the_words():
    """2026-11-26 (link-wd): the DSP's link record on the TDM link (dnfw.sampler.program tdm_tx, LK_MAGIC): the idle
    packet after the guard set LK_DUE (every LK_EVERY blocks), units 1..LK_UNITS the words DROPS .. IN_MASK as they
    lie, each held at 0xFFFF; LK_DUE cleared; a levels or clip packet leaves it for the next idle one"""
    from dnfw.perc import guard as G
    from dnfw.sampler import live as SL
    from dnfw.sampler import machines as SM
    from dnfw.sampler import program as SP

    def unit(mem: Mem, i: int) -> int:
        page = SM.TDM_TX + ((mem.get(SM.TDM_PAGE) & 1) << 11)
        w = mem.get(page + 4 * (16 * (i >> 1) + 14 + (i & 1)))
        return (w >> 8) & 0xFFFF if (w >> 24) == SM.TDM_TAG else w & 0xFFFF
    assert SM.LK_MAGIC not in (SM.TX_MAGIC, SM.POS_MAGIC, SM.LV_MAGIC, SM.RX_MAGIC, SM.CLIP_MAGIC)
    assert SM.LK_EVERY == F.LK_EVERY
    mem = Mem(lambda a: 0)
    words = [7, 1 << 8, 70000, 1, 1234, 3, 99, 0x4321, 55, 60, 0x12345, 2, 1 << 8, 0]
    for k, v in enumerate(words):
        mem.put(F.DROPS + 4 * k, v)
    SP.tdm_tx(Prog("run", mem=mem), SL.layout())
    assert unit(mem, 0) == SM.POS_MAGIC
    mem.put(F.LK_DUE, 1)
    mem.put(G.CLIPMASK, 1 << 3)                          # a clip packet first: the link's waits
    SP.tdm_tx(Prog("run", mem=mem), SL.layout())
    assert unit(mem, 0) == SM.CLIP_MAGIC and mem.get(F.LK_DUE) == 1
    SP.tdm_tx(Prog("run", mem=mem), SL.layout())
    assert unit(mem, 0) == SM.LK_MAGIC and mem.get(F.LK_DUE) == 0
    assert [unit(mem, 1 + k) for k in range(SM.LK_UNITS)] == [min(v, 0xFFFF) for v in words]
    SP.tdm_tx(Prog("run", mem=mem), SL.layout())
    assert unit(mem, 0) == SM.POS_MAGIC


def test_the_guard_sets_lk_due_every_64_blocks():
    mem = Mem()
    due = []
    for b in range(3 * F.LK_EVERY):
        block(mem, frame_mem({8: DRUM}, cnt=1 + b))
        if mem.get(F.LK_DUE):
            due.append(b)
            mem.put(F.LK_DUE, 0)                         # (tdm_tx takes it)
    assert due == [0, F.LK_EVERY, 2 * F.LK_EVERY]
