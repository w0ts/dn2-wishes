"""The inserts' live values (csrc/inserts/ins.c, 2026-11-20; scratch/mod-live-design.md C): p-locks and the matrix's slow
modulation of each track's 14 knobs. ins.c compiled for the host and driven through ctypes:

- the round-robin: one group of 4 records packed a block (ins_period), every group every 8 blocks, a packet due once
  every 8 blocks after the last group; its change word moves only when the words differ from the last packet's;
- bit-exact: with no lock and no route the packet's words are ins_words' (dnfw.inserts.design.pack's), every packet;
- a trig's locks (ins_trig: a byte a slot, INSERT 1 low, INSERT 2 high) take the knobs' place until the next trig, pack
  their group at once and make the packet due in the same block;
- the routes' offsets (ins_moff, the matrix's) add to SET on the knobs the slot's type routes (ROUTE_OK), clamped;
- MIX 0 = OFF only when no MIX route or lock keeps the slot running (ins_keep);
- TAPE's PGAIN has its own change word (ins_tpg_gen): a knob turned elsewhere does not move it;
- (2026-12-14) stock's stop-all (a double STOP): XDLY's FDBK and MIX 0, FDN8's SIZE 0 and MIX x 127/128 a frame, the
  kit's values at PLAY; a plain STOP changes nothing."""

from __future__ import annotations

import ctypes
import shutil

import pytest

from dnfw.inserts import design as D
from dnfw.inserts.host_c import build_lib


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        pytest.skip("no host C compiler")
    return build_lib(tmp_path_factory.mktemp("inslive"), cc)


def u32(L, name):
    return ctypes.c_uint32.in_dll(L, name)


def arr(L, name, ctype, n):
    return (ctype * n).in_dll(L, name)


def load(L, recs):
    arr(L, "host_routes", ctypes.c_uint32, 16)[:] = [0] * 16
    ctypes.c_int.in_dll(L, "host_pool_on").value = 0
    for i, r in enumerate(recs):
        L.ins_set_record(i >> 1, i & 1, (ctypes.c_uint8 * 8)(*r))
    L.ins_loaded()
    arr(L, "ins_moff", ctypes.c_int16, 16 * 14)[:] = [0] * (16 * 14)


SAVED = 2 * D.TRACKS                            # the records as saved: INSERT 1 and the old INSERT 2, 2 t + j


def words(L):
    """(2026-11-28) both areas as one list: area 1's change word, 0, then the 112 packed words (D.unpack(w[2:]): the 64
    records)"""
    w = (ctypes.c_uint32 * 58)()
    w2 = (ctypes.c_uint32 * 58)()
    L.ins_words_area(0, w)
    L.ins_words_area(1, w2)
    return list(w) + list(w2)[2:]


def block(L):
    """one DSP block as link.c runs it: ins_period, then the packets taken if due (area 1, then area 2: link.c sends them
    in two blocks; here at once) -> area 1's change word, 0, both areas' 112 words, or None"""
    L.ins_period()
    if ctypes.c_int.in_dll(L, "ins_due").value:
        off = ctypes.c_uint32()
        p = L.ins_take(ctypes.byref(off))
        a = [p[k] for k in range(58)]
        assert off.value == 0xF18
        p = L.ins_take(ctypes.byref(off))
        b = [p[k] for k in range(58)]
        assert off.value == D.AREA2_OFFSET and b[1] == D.AREA2_MAGIC
        return a + b[2:]
    return None


def recs_plain():
    """records every test starts from: FUZZ, CHOR, FDN8, TAPE, ... at MIX 100, knobs spread"""
    types = [D.FUZZ, D.CHOR, D.FDN8, D.TAPE, D.DIST, D.WIDE, D.XDLY, D.SUB]
    return [[types[i % len(types)], 100] + [(7 * i + 11 * k) % 128 for k in range(6)] for i in range(SAVED)]


def test_round_robin_one_packet_every_8_blocks_after_the_last_group(lib):
    load(lib, recs_plain())
    for _ in range(16):                                         # settle: the headers, every group packed once
        block(lib)
    sent = [block(lib) is not None for _ in range(64)]
    assert sum(sent) == 8
    first = sent.index(True)
    assert all(s == ((k - first) % 8 == 0) for k, s in enumerate(sent))


def test_bit_exact_without_locks_or_routes(lib):
    """the DSP sees the same words as ins_words (dnfw.inserts.design.pack's) in every packet"""
    import random
    rnd = random.Random(7)
    for _ in range(4):
        recs = [[rnd.choice(range(len(D.NAMES)))] + [rnd.choice((0, 0x80, rnd.randrange(256)))]
                + [rnd.randrange(128) for _ in range(6)] for _ in range(SAVED)]
        load(lib, recs)
        want = words(lib)
        pk = [p for p in (block(lib) for _ in range(40)) if p]
        assert len(pk) >= 4
        for p in pk[1:]:
            assert p[2:] == want[2:] and p[1] == 0


def test_change_word_moves_only_when_the_words_differ(lib):
    load(lib, recs_plain())
    pk = [p for p in (block(lib) for _ in range(48)) if p]
    chg = [p[0] for p in pk]
    assert len(set(chg[1:])) == 1                               # nothing changed: the same change word every packet
    host_track = ctypes.c_ubyte.in_dll(lib, "host_track")
    host_track.value = 3
    ctypes.c_int.in_dll(lib, "ins_up").value = 1
    lib.ins_pop((ctypes.c_uint8 * 12)(1, 0, 0, 0, 0, 0, 0, 2, 5, 0, 0, 0))   # knob B (K1) of track 4's INSERT 1, +5
    pk2 = [p for p in (block(lib) for _ in range(24)) if p]
    assert pk2[0][0] == chg[-1] + 1 and all(p[0] == pk2[0][0] for p in pk2)
    t = D.unpack(pk2[0][2:])
    assert t[8 * D.rec(3, 0) + 2] == (recs_plain()[6][2] + 5)  # track 4's INSERT 1 (saved 6): K1 + 5


def lk_words(slot1=None, slot2=None):
    """a trig's 7 lock words (K1..K6, MIX): dicts {kind: value} for INSERT 1 (low byte) and INSERT 2 (high byte)"""
    out = []
    for k in range(7):
        a = (slot1 or {}).get(k, 0xFF)
        b = (slot2 or {}).get(k, 0xFF)
        out.append(a | b << 8)
    return (ctypes.c_uint16 * 7)(*out)


def test_a_trig_lock_is_sent_in_the_next_block_and_held_until_the_next_trig(lib):
    recs = recs_plain()
    load(lib, recs)
    for _ in range(20):
        block(lib)
    before = u32(lib, "ins_chg").value
    lib.ins_trig(5, lk_words({0: 99, 6: 33}, {3: 7}))          # track 6: INSERT 1 K1 99, MIX 33; INSERT 2 K4 7
    p = block(lib)
    assert p is not None, "the trig's group packed and sent in the same block"
    assert p[0] == before + 1
    t = D.unpack(p[2:])
    r1, q1 = 10, D.rec(5, 0)                                    # track 6's INSERT 1: saved 10, the DSP's 20
    assert t[8 * q1 + 2] == 99 and t[8 * q1 + 1] == 33          # (INSERT 2's lock: no slot since 2026-11-28)
    assert t[8 * q1 + 3:8 * q1 + 8] == recs[r1][3:8] and t[8 * (q1 + 1):8 * (q1 + 4)] == [0] * 24
    for _ in range(16):                                         # held until the next trig
        q = block(lib)
        if q:
            assert D.unpack(q[2:])[8 * q1 + 2] == 99
    lib.ins_trig(5, None)                                       # a trig with no lock: the knobs again
    q = block(lib)
    assert q is not None and D.unpack(q[2:])[8 * q1 + 2] == recs[r1][2] and D.unpack(q[2:])[8 * q1 + 1] == 100
    urg = u32(lib, "ins_urgents").value
    lib.ins_trig(5, None)
    lib.ins_period()
    assert u32(lib, "ins_urgents").value == urg


def test_sixteen_trigs_packed_over_four_blocks_at_most_three_groups_a_block(lib):
    """(2026-11-21, the worst frame) 16 tracks' trigs in one block: the round-robin's group and at most 2 urgent ones
    a block, so all 8 groups in 4 blocks; each block's packet sent; the last one carries every track's lock"""
    recs = recs_plain()
    load(lib, recs)
    for _ in range(20):
        block(lib)
    urg = u32(lib, "ins_urgents").value
    for t in range(16):
        lib.ins_trig(t, lk_words({0: 90 + t}))
    sent, counts = [], []
    for _ in range(4):
        u0 = u32(lib, "ins_urgents").value
        p = block(lib)
        counts.append(u32(lib, "ins_urgents").value - u0)
        sent.append(p)
    assert all(c <= 3 for c in counts) and u32(lib, "ins_urgents").value - urg == 8, counts
    assert all(p is not None for p in sent)
    t = D.unpack(sent[-1][2:])
    assert all(t[8 * D.rec(k, 0) + 2] == 90 + k for k in range(16))
    assert not any(arr(lib, "ins_urgent", ctypes.c_uint8, 8))


def test_route_offsets_on_the_knobs_the_type_routes(lib):
    recs = recs_plain()
    recs[0] = [D.CHOR, 100, 50, 50, 40, 64, 100, 10]           # track 1 slot 1: CHOR (DPTH DLY VOIC not routed)
    recs[2] = [D.FUZZ, 60, 64, 90, 0, 30, 0, 100]              # track 2's INSERT 1 (2026-11-28: INSERT 2 gone)
    load(lib, recs)
    for _ in range(16):
        block(lib)
    off = arr(lib, "ins_moff", ctypes.c_int16, 16 * 14)
    for i in range(14):
        off[i] = 0x1080                                         # +16.5 steps on every knob of track 1
    for i in range(14):
        off[14 + i] = 0x1080                                    # track 2's too
    off[14 + 6] = -0x7F00                                       # its MIX down to 0 (clamped)
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    t = D.unpack(pk[-1][2:])
    c = t[0:8]
    assert c[0] == D.CHOR and c[1] == 116                       # MIX 100 + 16 (floor of +16.5 on a whole cell)
    assert c[2] == 50 and c[4] == 40 and c[5] == 64             # DPTH DLY VOIC: not routed (14a)
    assert c[3] == 66 and c[6] == 116 and c[7] == 26            # RATE WDTH FDBK
    f = t[8 * D.rec(1, 0):8 * D.rec(1, 0) + 8]
    assert f[1] == 0                                            # a modulated 0: dry, not OFF (type kept)
    assert f[0] == D.FUZZ and f[2] == 80 and f[7] == 116


def test_mix_0_is_off_unless_a_mix_route_or_lock_keeps_it(lib):
    recs = recs_plain()
    recs[4] = [D.FUZZ, 0, 1, 2, 3, 4, 5, 6]                     # track 3 slot 1 at MIX 0: OFF (all zero)
    load(lib, recs)
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert D.unpack(pk[-1][2:])[64:72] == [0] * 8
    lib.ins_trig(2, lk_words({6: 80}))                          # a MIX lock: kept running from now on
    for _ in range(2):
        block(lib)
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert D.unpack(pk[-1][2:])[64:72] == [D.FUZZ, 80, 1, 2, 3, 4, 5, 6]
    lib.ins_trig(2, None)                                       # the next trig, no lock: MIX 0, dry, still running
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert D.unpack(pk[-1][2:])[64:72] == [D.FUZZ, 0, 1, 2, 3, 4, 5, 6]
    # the UI pass's scan: no MIX lock in the pattern, no route: OFF again
    u = ctypes.c_uint32.in_dll(lib, "host_frames")
    u.value += 1000
    lib.ins_ui_poll()
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert D.unpack(pk[-1][2:])[64:72] == [0] * 8
    # a MIX route keeps it
    arr(lib, "host_routes", ctypes.c_uint32, 16)[2] = 1 << 6
    u.value += 1000
    lib.ins_ui_poll()
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert D.unpack(pk[-1][2:])[64:72] == [D.FUZZ, 0, 1, 2, 3, 4, 5, 6]
    # a MIX lock on some step of the pattern keeps it (INSERT 1's byte: the low one)
    arr(lib, "host_routes", ctypes.c_uint32, 16)[2] = 0
    pool = arr(lib, "host_pool", ctypes.c_uint8, 258 * 80)
    pool[:] = [0xFF] * (258 * 80)
    pool[0], pool[1] = 0x5B + 6, 0x20 | 2
    import struct
    step = struct.pack("=H", 0xFF00 | 90)                       # the host's own order, as the ColdFire reads its u16
    pool[2 + 2 * 9], pool[3 + 2 * 9] = step[0], step[1]
    ctypes.c_int.in_dll(lib, "host_pool_on").value = 1
    u.value += 1000
    lib.ins_ui_poll()
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert D.unpack(pk[-1][2:])[64:72] == [D.FUZZ, 0, 1, 2, 3, 4, 5, 6]


def test_tape_pgain_has_its_own_change_word(lib):
    recs = recs_plain()
    recs[2] = [D.TAPE, 100, 1, 2, 3, 4, 5, 6]                  # track 2's INSERT 1 (2026-11-28: INSERT 2 gone)
    load(lib, recs)
    for _ in range(16):
        block(lib)
    g = u32(lib, "ins_tpg_gen").value
    ctypes.c_ubyte.in_dll(lib, "host_track").value = 0
    ctypes.c_int.in_dll(lib, "ins_up").value = 1
    lib.ins_pop((ctypes.c_uint8 * 12)(1, 0, 0, 0, 0, 0, 0, 3, 2, 0, 0, 0))   # FUZZ's TONE (C) on track 1: no TAPE change
    for _ in range(8):
        block(lib)
    assert u32(lib, "ins_tpg_gen").value == g
    ctypes.c_ubyte.in_dll(lib, "host_track").value = 1                       # track 2's INSERT 1 is TAPE
    ctypes.c_int.in_dll(lib, "ins_up").value = 1
    lib.ins_pop((ctypes.c_uint8 * 12)(1, 0, 0, 0, 0, 0, 0, 6, 3, 0, 0, 0))   # TAPE's PGAIN (F) +3 dB
    for _ in range(8):                                          # (2026-11-21) made when track 2's group is packed next
        block(lib)
    assert u32(lib, "ins_tpg_gen").value == g + 1
    w = arr(lib, "ins_tpg_w", ctypes.c_uint32, 8)
    assert (w[0] >> 8) & 0x7F == 3                              # track 2: byte 1 of word 0, +3 dB (a byte a track)


def test_constant_work_one_group_a_block(lib):
    """the same groups packed in the same blocks with or without offsets (no idle skip): ins_rr steps every block"""
    load(lib, recs_plain())
    seen = []
    for _ in range(24):
        seen.append(u32(lib, "ins_rr").value)
        block(lib)
    assert seen == [(seen[0] + k) % 8 for k in range(24)]


# ---- 2026-12-14 (the User: on a double STOP "let's do as the stock does"): stock's stop-all on our inserts ----------
# Stock 1.12's double STOP sets the stop-all word (0x4058f550) and its audio interrupt then holds its send delay at
# FEEDBACK 0, VOL 0 and its send reverb at DECAY 0, VOL x 127/128 a frame, until the next trig clears the word; nothing
# cleared, no message to the DSP. Our inserts do the same to theirs: XDLY FDBK (K3) 0 and MIX 0, FDN8 SIZE (K2) 0 and
# MIX x 127/128 a frame; every other type as it was; the type and instance kept (a MIX 0 here is dry, never OFF: the
# lines are kept). At PLAY (the word 0 again) the kit's values.

def stop_recs():
    recs = recs_plain()
    recs[0] = [D.XDLY, 127, 20, 30, 100, 40, 90, 0]            # track 1's INSERT 1: XDLY, FDBK 100
    recs[2] = [D.FDN8, 127, 10, 100, 30, 64, 0, 127]           # track 2's: FDN8, SIZE 100
    recs[4] = [D.CHOR, 100, 50, 50, 40, 64, 100, 90]           # track 3's: CHOR, its FDBK left alone
    recs[6] = [D.FUZZ, 100, 64, 90, 0, 30, 0, 100]             # track 4's: FUZZ
    return recs


def rec_of(p, t):
    q = D.rec(t, 0)
    return D.unpack(p[2:])[8 * q:8 * q + 8]


def stock_fade(n):
    """stock's VOL x 127/128 a frame, in ins.c's Q15 (ins_stopg) after N frames"""
    g = 0x8000
    for _ in range(n):
        g = g * 127 >> 7
    return g


def test_stop_all_mutes_the_delays_and_fades_the_reverbs_as_stock_its_send_fx(lib):
    stop = ctypes.c_uint32.in_dll(lib, "host_stop_all")
    stop.value = 0
    recs = stop_recs()
    load(lib, recs)
    pk = [p for p in (block(lib) for _ in range(24)) if p]
    base = pk[-1]
    x0, f0 = rec_of(base, 0), rec_of(base, 1)
    assert x0[0] & 0xF == D.XDLY and x0[1] == 127 and x0[4] == 100
    assert f0[0] & 0xF == D.FDN8 and f0[1] == 127 and f0[3] == 100
    stop.value = 2                                              # the double STOP (stock: 2, then 1 after its first frame)
    got = []
    for n in range(1, 41):
        if n == 2:
            stop.value = 1
        p = block(lib)
        if p:
            got.append((n, p))
    first = got[0]
    assert first[0] <= 4, "the stop reaches the DSP within 4 blocks (every group packed at once, 2 more a block)"
    for n, p in got:
        x, f = rec_of(p, 0), rec_of(p, 1)
        if n < 4:
            continue
        assert x[0] == x0[0] and x[1] == 0 and x[4] == 0, (n, x)          # XDLY: MIX 0, FDBK 0, type + instance kept
        assert x[2:4] == x0[2:4] and x[5:] == x0[5:]                     # its other knobs as they were
        assert f[0] == f0[0] and f[3] == 0, (n, f)                        # FDN8: SIZE 0, type + instance kept
        assert f[2] == f0[2] and f[4:] == f0[4:]
        assert rec_of(p, 2) == rec_of(base, 2) and rec_of(p, 3) == rec_of(base, 3)   # CHOR, FUZZ untouched
    mixes = [(n, rec_of(p, 1)[1]) for n, p in got]
    assert all(b <= a for (_, a), (_, b) in zip(mixes, mixes[1:])), mixes
    assert mixes[-1][1] < mixes[0][1] - 10, mixes
    # FDN8's MIX: 127 x stock's fade at the frame its group was packed (within the 8 frames before the packet)
    for n, m in mixes:
        assert 127 * stock_fade(n) >> 15 <= m <= 127 * stock_fade(max(n - 9, 0)) >> 15, (n, m)
    stop.value = 0                                              # PLAY: the kit's values again
    back = [p for p in (block(lib) for _ in range(4)) if p]
    assert back and back[-1][2:] == base[2:]
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert all(p[2:] == base[2:] for p in pk)


def test_a_plain_stop_changes_nothing(lib):
    """the control: the word 0 (a single STOP), every packet the kit's values"""
    stop = ctypes.c_uint32.in_dll(lib, "host_stop_all")
    stop.value = 0
    load(lib, stop_recs())
    pk = [p for p in (block(lib) for _ in range(24)) if p]
    base = pk[-1]
    pk = [p for p in (block(lib) for _ in range(64)) if p]
    assert len(pk) == 8 and all(p[2:] == base[2:] for p in pk)


def test_stop_all_with_locks_and_routes_held(lib):
    """a lock or a route on XDLY's FDBK / MIX or FDN8's SIZE is held at 0 too while stopped; back after"""
    stop = ctypes.c_uint32.in_dll(lib, "host_stop_all")
    stop.value = 0
    load(lib, stop_recs())
    for _ in range(20):
        block(lib)
    lib.ins_trig(0, lk_words({2: 120, 6: 110}))                 # XDLY: FDBK locked 120, MIX 110
    off = arr(lib, "ins_moff", ctypes.c_int16, 16 * 14)
    off[14 + 1] = 0x1000                                        # FDN8's SIZE routed +16
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    base = pk[-1]
    assert rec_of(base, 0)[4] == 120 and rec_of(base, 0)[1] == 110 and rec_of(base, 1)[3] == 116
    stop.value = 1
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert rec_of(pk[-1], 0)[1] == 0 and rec_of(pk[-1], 0)[4] == 0 and rec_of(pk[-1], 1)[3] == 0
    stop.value = 0
    pk = [p for p in (block(lib) for _ in range(16)) if p]
    assert pk[-1][2:] == base[2:]
    off[14 + 1] = 0
    lib.ins_trig(0, None)


def test_the_state_read_says_full_for_a_genie_the_pool_has_no_room_for(lib):
    """(2026-12-19) READ's byte 58 and the inserts overview: 0 OFF, 1 MIX 0, 2 runs, 3 FULL: no instance left, or POOL FULL
    (csrc/sampler/lou.c lou_ins_refused). At MIX 0 the slot is sent as OFF: no room is needed, so it stays 1"""
    refused = u32(lib, "host_ins_refused")
    full = D.FDN8_INSTANCES
    recs = [[0] * 8 for _ in range(SAVED)]
    for t in range(full + 1):                               # the last one finds no instance
        recs[2 * t] = [D.FDN8, 127, 1, 2, 3, 4, 5, 6]
    recs[2 * (full + 1)] = [D.TAPE, 100, 1, 2, 3, 4, 5, 6]
    load(lib, recs)

    def state(t):
        out, y = (ctypes.c_uint8 * 11)(), ctypes.c_int()
        lib.ins_host_read(t, out)
        assert lib.ins_slot_state(t, 0, ctypes.byref(y)) == out[1] and y.value == out[0]
        return out[1]
    try:
        refused.value = 0
        assert [state(t) for t in range(full + 3)] == [2] * full + [3, 2, 0]
        before = words(lib)
        refused.value = 1 << D.FDN8
        assert [state(t) for t in range(full + 3)] == [3] * full + [3, 2, 0]
        assert words(lib) == before                         # the packet is the same: the DSP passes it dry by itself
        recs[0][1] = 0                                      # MIX 0
        load(lib, recs)
        keep = arr(lib, "ins_keep", ctypes.c_uint8, 16 * 2)
        keep[0] = 0
        assert state(0) == 1 and state(1) == 3
        keep[0] = 1                                         # kept running for a MIX route or lock: it is sent, so FULL
        assert state(0) == 3
        keep[0] = 0
    finally:
        refused.value = 0
