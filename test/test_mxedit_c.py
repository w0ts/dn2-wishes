"""MATRIX EDIT's C (csrc/matrix/routes.c's edits, csrc/matrix/mxedit.c; docs/design/modulation/matrix-edit.md), compiled for
the host with the wishes record's C and driven through ctypes: the one set of edit rules the DEST popup, the routes popup
and link command 88 share (the limits, the first route, the destinations offered), and 88's wire (the queue, LIST, the
generations, NOTICES and the 89 push).

The stock side is faked (MXR_HOST): a track's DEST and DEP cells, the parameter set's entries, the DEST lists, the
inserts' ROUTE_OK. That stock's setValue, parameter set and lists answer as these fakes do on OS 1.12 is the
emulator's check (scripts/emu_mx_edit.py)."""

from __future__ import annotations

import ctypes
import pathlib
import shutil
import struct
import subprocess

import pytest

from .test_wishes_c import HARNESS as WISH_HARNESS, HOST_H, SOURCES as WISH_SOURCES

ROOT = pathlib.Path(__file__).resolve().parent.parent
MATRIX = ROOT / "csrc" / "matrix"
TAG, LFO_TAG = 0x0010, 0x0013
KIT = 0x10000
NONE, TOP = 0x4000, 0x7FFE
DEST_REC, DEP_REC = (78, 88, 98), (83, 93, 103)
E_BASE = 500                            # the fake parameter set: slot S is entry 500 + S
FIRST, MUTED, SILENT = 0x40, 0x80, 0x20
# reasons (routes.h MXE_*)
DONE, MIDI, DEST, CTRL, SELF, FULL, EXISTS, NOROUTE, NOMUTE, WANT, LOCKED, ROOM, POPUP, STALE, DROPPED, NOTNOW = range(16)
W_WANT, W_LOCKED = 4, 16
FRAMES_S = 1500

HARNESS = WISH_HARNESS + r"""
#include "routes.h"
u32 host_kit = 0x10000, host_frames_unused;
u8 host_ui_track;
u16 host_cell[16][400];
u8 host_midi[16], host_l4[16];
u32 host_entry[101], host_page[101], host_offer[101];    /* by slot: the entry (0 none), its page, the sources it lists */
u16 host_ins[16];                                        /* ROUTE_OK by knob i */
int host_conv;
u32 host_ldp = 0xFF, host_mxp = 0xFF;
int smp_er_req, smp_er_state;
u8 host_push[64];
u32 host_push_n, host_push_ok = 1, host_pushes;
u32 host_sets;

u32 mxr_sound(u32 t) { return host_kit && t < 16u ? host_kit + 52u + 1163u * t : 0u; }
u32 mxr_stock(u32 t, u32 rid) { return mxr_sound(t) ? host_cell[t][rid] : 0u; }
void mxr_stock_set(u32 t, u32 rid, u32 v) { host_sets++; host_cell[t][rid] = (u16)v; }
u32 mxr_midi(u32 t) { return !mxr_sound(t) || host_midi[t]; }
u32 mxr_entry_at(u32 t, u32 s) { (void)t; return s <= 100u ? host_entry[s] : 0u; }
u32 mxr_lfo_offers(u32 e, u32 src) { return e >= 500u && e <= 600u && (host_offer[e - 500u] >> src & 1u); }
u32 mxr_rec_page(u32 e) { return e >= 500u && e <= 600u ? host_page[e - 500u] : 99u; }
int ins_route_ok(u32 t, u32 i) { return t < 16u && i < 14u && (host_ins[t] >> i & 1u); }
int mxa_is_converted(u32 s) { (void)s; return host_conv; }
int env2_lfo4(u32 t) { return t < 16u && host_l4[t]; }
u32 ldp_track(void) { return host_ldp; }
u32 mxp_track(void) { return host_mxp; }
u32 lc_irq_off(void) { return 0; }
void lc_irq_on(u32 sr) { (void)sr; }
u32 lc_push(u8 *b, u32 n)
{
    if (!host_push_ok)
        return 0;
    for (u32 k = 0; k < n && k < sizeof host_push; k++)
        host_push[k] = b[k];
    host_push_n = n;
    host_pushes++;
    return 1;
}
u32 host_rx(const u8 *rq, u32 n, u8 *rp, u8 *st)       /* link.c's call: the reply's 4 bytes before */
{
    extern u32 mxe_rx(const u8 *, u32, u8 *, u32, u8 *);
    *st = 0;
    return mxe_rx(rq, n, rp, 4u, st);
}
int host_flags(u32 t, int set)                           /* the track's entry's flags: read, or OR'd in */
{
    struct wish *w = wish_find(mxr_sound(t));
    if (!w)
        return -1;
    w->flags |= (u8)set;
    return w->flags;
}
"""


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("mxedit")
    (d / "host.h").write_text(HOST_H + "\n#define REC_BASE 0u\n")
    (d / "harness.c").write_text(HARNESS)
    out = d / "libmxedit.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror",
                        "-DWISH_HOST", "-DMXR_HOST", "-DMXE_HOST", "-include", str(d / "host.h"),
                        f"-I{WISH_SOURCES[0].parent}", f"-I{MATRIX}",
                        *map(str, WISH_SOURCES), str(MATRIX / "routes.c"), str(MATRIX / "mxedit.c"),
                        str(d / "harness.c"), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    for name in ("mxr_dest_ok", "mxr_add", "mxr_depth", "mxr_mute", "mxr_remove", "mxr_turn", "mxr_pool",
                 "mxr_editable", "host_rx"):
        getattr(L, name).restype = ctypes.c_uint32
    L.mxr_add_kind.restype = ctypes.c_int
    return L


def cvar(lib, name, kind=ctypes.c_uint32):
    return kind.in_dll(lib, name)


@pytest.fixture()
def m(lib):
    lib.host_erase()
    lib.host_reboot()
    lib.host_zero()
    lib.mxe_host_reset()
    cvar(lib, "host_kit").value = KIT
    cvar(lib, "host_frames", ctypes.c_uint).value = 100
    cvar(lib, "host_ui_track", ctypes.c_uint8).value = 0
    for name, size in (("host_cell", 16 * 400 * 2), ("host_midi", 16), ("host_l4", 16), ("host_entry", 101 * 4),
                       ("host_page", 101 * 4), ("host_offer", 101 * 4), ("host_ins", 32), ("host_push", 64)):
        ctypes.memset(ctypes.addressof(ctypes.c_uint8.in_dll(lib, name)), 0, size)
    for name, v in (("host_conv", 0), ("smp_er_req", 0), ("smp_er_state", 0)):
        cvar(lib, name, ctypes.c_int).value = v
    for name, v in (("host_ldp", 0xFF), ("host_mxp", 0xFF), ("host_push_ok", 1), ("host_push_n", 0),
                    ("host_pushes", 0), ("host_sets", 0)):
        cvar(lib, name).value = v
    entries = (ctypes.c_uint32 * 101).in_dll(lib, "host_entry")
    pages = (ctypes.c_uint32 * 101).in_dll(lib, "host_page")
    offers = (ctypes.c_uint32 * 101).in_dll(lib, "host_offer")
    for s in range(1, 101):                 # every slot a parameter: 1..24 the LFOs' (page 20, on every LFO's list),
        entries[s] = E_BASE + s             # 25..100 a sound page's (page 1), listed by no LFO
        pages[s] = 20 if s <= 24 else 1
        offers[s] = 0b111 if s <= 24 else 0
    return lib


def cell(lib, t, rid, v=None):
    arr = (ctypes.c_uint16 * 400).from_address(ctypes.addressof(ctypes.c_uint16.in_dll(lib, "host_cell")) + 800 * t)
    if v is not None:
        arr[rid] = v
    return arr[rid]


def sound(t):
    return KIT + 52 + 1163 * t


def put(lib, t, rec: bytes) -> int:
    return lib.wish_put(ctypes.c_uint32(sound(t)), ctypes.c_uint32(TAG), rec, len(rec))


def get(lib, t) -> bytes:
    buf = ctypes.create_string_buffer(256)
    n = lib.wish_get(ctypes.c_uint32(sound(t)), ctypes.c_uint32(TAG), buf, 256)
    return buf.raw[:max(n, 0)]


def routes(*r) -> bytes:
    return b"".join(struct.pack(">BBH", s, d, dep) for s, d, dep in r)


def dest(lib, t, l):
    return cell(lib, t, DEST_REC[l]) >> 8


# --- the edit rules (routes.c) --------------------------------------------------------------------------------------

def test_add_first_route_when_dest_free(m):
    assert m.mxr_add(0, 0, 40, 0x6000) == DONE
    assert dest(m, 0, 0) == 40 and cell(m, 0, DEP_REC[0]) == 0x6000      # not converted: DEP is its depth
    assert get(m, 0) == b""
    assert m.mxr_add(0, 0, 40, 0x6000) == EXISTS
    assert m.mxr_add(0, 0, 41, 0x5000) == DONE                           # DEST in use: the record's
    assert get(m, 0) == routes((0, 41, 0x5000))


def test_add_refuses_no_depth_and_clamps_top(m):
    assert m.mxr_add(0, 1, 30, NONE) == NOROUTE
    assert m.mxr_add(0, 1, 30, 0x7FFF) == DONE and cell(m, 0, DEP_REC[1]) == TOP


def test_lfo_control_only_as_first_route(m):
    assert m.mxr_add(0, 0, 12, 0x5000) == DONE and dest(m, 0, 0) == 12   # LFO2's control, LFO1's DEST free
    assert m.mxr_add(0, 0, 13, 0x5000) == CTRL
    assert m.mxr_add(0, 1, 40, 0x5000) == DONE
    assert m.mxr_add(0, 1, 5, 0x5000) == CTRL


def test_pool_of_eleven(m):
    for l in range(3):
        assert m.mxr_add(0, l, 30 + l, 0x5000) == DONE
    for k in range(8):
        assert m.mxr_add(0, k % 3, 50 + k, 0x5000) == DONE
    assert m.mxr_pool(0) == 11
    assert m.mxr_add(0, 0, 70, 0x5000) == FULL
    assert m.mxr_add(0, 3, 70, 0x5000) == DONE                           # an envelope's own four


def test_eight_heard_with_a_dest_in_use(m):
    """the routes popup's old gap: with DESTs in use, the 9th LFO route of the record (heard by none) is refused"""
    assert m.mxr_add(0, 0, 30, 0x5000) == DONE
    for k in range(8):
        assert m.mxr_add(0, 0, 40 + k, 0x5000) == DONE
    assert m.mxr_pool(0) == 9
    assert m.mxr_add(0, 1, 60, 0x5000) == DONE                           # LFO2's DEST: free, the first route
    assert m.mxr_add(0, 1, 61, 0x5000) == FULL                           # the record's 9th LFO route


def test_envelope_four_and_record_sixteen(m):
    for k in range(4):
        assert m.mxr_add(0, 3, 30 + k, 0x5000) == DONE
    assert m.mxr_add(0, 3, 40, 0x5000) == FULL
    assert m.mxr_add(0, 3, 10, 0x5000) in (DEST, FULL)                   # never an LFO control from an envelope
    put(m, 0, routes(*[(k % 3, 30 + k, 0x5000) for k in range(8)], *[(3, 50 + k, 0x5000) for k in range(4)],
                     *[(4, 60 + k, 0x5000) for k in range(4)]))
    assert m.mxr_add(0, 4, 70, 0x5000) == FULL


def test_followers_routes_go_to_the_record_in_the_lfos_pool(m):
    """(2.2.0) FOL1 / FOL2 (sources 5, 6): always the record's, never into an LFO's controls, counted in the 11 and the 8"""
    assert m.mxr_add(0, 5, 40, 0x6000) == DONE and m.mxr_add(0, 6, 41, 0x3000) == DONE
    assert get(m, 0) == routes((5, 40, 0x6000), (6, 41, 0x3000))
    assert dest(m, 0, 0) == 0                                            # no LFO's DEST taken
    assert m.mxr_add(0, 5, 10, 0x5000) in (DEST, CTRL) and m.mxr_dest_ok(0, 5, 10) == DEST
    assert m.mxr_pool(0) == 2
    for k in range(6):
        assert m.mxr_add(0, 5 + k % 2, 50 + k, 0x5000) == DONE
    assert m.mxr_add(0, 5, 70, 0x5000) == FULL                           # the record's 8 LFO-pool routes
    assert m.mxr_add(0, 3, 70, 0x5000) == DONE                           # ENV1's own four stay


def test_env2_never_into_itself(m):
    assert m.mxr_add(0, 4, 0xE1, 0x5000) == SELF
    assert m.mxr_add(0, 3, 0xE1, 0x5000) == DONE
    assert m.mxr_dest_ok(0, 4, 0xE1) == SELF and m.mxr_dest_ok(0, 0, 0xE7) == DONE


def test_depth_and_remove_first_route_promotes_the_next(m):
    assert m.mxr_add(0, 0, 40, 0x6000) == DONE
    assert m.mxr_add(0, 0, 41, 0x5000) == DONE
    assert m.mxr_depth(0, 0, 40, 0x4800) == DONE and cell(m, 0, DEP_REC[0]) == 0x4800
    assert m.mxr_depth(0, 0, 41, 0x4900) == DONE and get(m, 0) == routes((0, 41, 0x4900))
    assert m.mxr_remove(0, 0, 40) == DONE
    assert dest(m, 0, 0) == 41 and cell(m, 0, DEP_REC[0]) == 0x4900 and get(m, 0) == b""
    assert m.mxr_depth(0, 0, 41, NONE) == DONE                           # turned to 0: gone
    assert dest(m, 0, 0) == 0 and cell(m, 0, DEP_REC[0]) == NONE
    assert m.mxr_depth(0, 0, 41, 0x5000) == NOROUTE and m.mxr_remove(0, 0, 41) == NOROUTE


def test_turn_makes_a_route(m):
    assert m.mxr_turn(0, 2, 33, NONE) == NOROUTE
    assert m.mxr_turn(0, 2, 33, 0x4100) == DONE and dest(m, 0, 2) == 33
    assert m.mxr_turn(0, 2, 33, 0x4200) == DONE and cell(m, 0, DEP_REC[2]) == 0x4200


def test_mute(m):
    changed = ctypes.c_int()
    assert m.mxr_add(0, 0, 40, 0x6000) == DONE and m.mxr_add(0, 0, 41, 0x5000) == DONE
    assert m.mxr_mute(0, 0, 41, 1, ctypes.byref(changed)) == DONE and changed.value == 1
    assert get(m, 0) == routes((0 | MUTED, 41, 0x5000))
    assert m.mxr_mute(0, 0, 41, 1, ctypes.byref(changed)) == DONE and changed.value == 0
    assert m.mxr_mute(0, 0, 40, 1, ctypes.byref(changed)) == DONE and changed.value == 1
    rec = get(m, 0)
    assert dest(m, 0, 0) == 40 and routes((0xC0, 40, 0x6000)) in [rec[i:i + 4] for i in range(0, len(rec), 4)]
    assert m.mxr_mute(0, 0, 40, 0, ctypes.byref(changed)) == DONE and changed.value == 1
    assert m.mxr_mute(0, 0, 77, 1, ctypes.byref(changed)) == NOROUTE
    assert m.mxr_add(0, 1, 3, 0x5000) == DONE                            # LFO2's first route into LFO1's control
    assert m.mxr_mute(0, 1, 3, 1, ctypes.byref(changed)) == NOMUTE


def test_record_route_at_no_depth_cannot_be_muted(m):
    changed = ctypes.c_int()
    cell(m, 0, DEST_REC[0], 30 << 8)
    put(m, 0, routes((0, 41, NONE)))
    assert m.mxr_mute(0, 0, 41, 1, ctypes.byref(changed)) == NOROUTE


def test_record_locked_or_not_read(m):
    assert m.mxr_add(0, 0, 30, 0x5000) == DONE and m.mxr_add(0, 0, 31, 0x5000) == DONE
    assert m.mxr_editable(0) == DONE
    m.host_flags(0, W_LOCKED)
    assert m.mxr_editable(0) == LOCKED
    assert m.mxr_add(0, 0, 32, 0x5000) == LOCKED                          # the record's put refused: said, not lost


def test_midi_track(m):
    (ctypes.c_uint8 * 16).in_dll(m, "host_midi")[2] = 1
    assert m.mxr_editable(2) == MIDI and m.mxr_add(2, 0, 30, 0x5000) == MIDI


def test_dest_ok(m):
    ins = (ctypes.c_uint16 * 16).in_dll(m, "host_ins")
    offers = (ctypes.c_uint32 * 101).in_dll(m, "host_offer")
    pages = (ctypes.c_uint32 * 101).in_dll(m, "host_page")
    entries = (ctypes.c_uint32 * 101).in_dll(m, "host_entry")
    ins[0] = 1 << 2 | 1 << 6
    assert m.mxr_dest_ok(0, 0, 0xC2) == DONE and m.mxr_dest_ok(0, 0, 0xC3) == DEST and m.mxr_dest_ok(0, 0, 0xC6) == DONE
    assert m.mxr_dest_ok(0, 0, 0xCE) == DEST and m.mxr_dest_ok(0, 0, 0xDB) == DEST     # FILTER 2's TYPE, the pad
    assert all(m.mxr_dest_ok(0, 3, d) == DONE for d in range(0xCF, 0xDB))
    assert m.mxr_dest_ok(0, 4, 0xDC) == DONE                                           # SPREAD
    assert m.mxr_dest_ok(0, 0, 0) == DEST and m.mxr_dest_ok(0, 0, 101) == DEST and m.mxr_dest_ok(0, 0, 0xBF) == DEST
    assert m.mxr_dest_ok(0, 7, 40) == DEST                                              # (2.2.0) 5, 6 the followers
    assert m.mxr_dest_ok(0, 0, 40) == DONE and m.mxr_dest_ok(0, 3, 40) == DONE          # a sound page's
    pages[40] = 21
    assert m.mxr_dest_ok(0, 0, 40) == DEST
    offers[40] = 1 << 0
    assert m.mxr_dest_ok(0, 0, 40) == DONE and m.mxr_dest_ok(0, 1, 40) == DEST          # on LFO1's list only
    assert m.mxr_dest_ok(0, 0, 3) == DEST                                              # its own control
    assert m.mxr_dest_ok(0, 0, 9) == DONE and m.mxr_dest_ok(0, 3, 9) == DEST            # LFO2's: LFOs only
    offers[9] = 0
    assert m.mxr_dest_ok(0, 0, 9) == DEST
    entries[50] = 0
    assert m.mxr_dest_ok(0, 0, 50) == DEST
    entries[51] = 19                                                                   # stock's "None"
    entries[52] = 88                                                                   # LFO2's DEST record
    assert m.mxr_dest_ok(0, 0, 51) == DEST and m.mxr_dest_ok(0, 0, 52) == DEST


# --- command 88 (mxedit.c) --------------------------------------------------------------------------------------------

def rx(m, op, *args, seq=7):
    rq = struct.pack(">HBB", seq, 88, op) + bytes(args)
    rp = ctypes.create_string_buffer(200)
    st = ctypes.c_uint8()
    n = m.host_rx(rq, len(rq), rp, ctypes.byref(st))
    return st.value, rp.raw[4:n]


def edit(m, op, t, src, d, *rest):
    return rx(m, op, t, src, d, *rest)


def dep(v):
    return (v >> 8, v & 0xFF)


def poll(m, n=1):
    for _ in range(n):
        m.mxe_poll()
        cvar(m, "host_frames", ctypes.c_uint).value += 10


def listed(m, t):
    st, d = rx(m, 0, t)
    if st == 5:
        poll(m)
        st, d = rx(m, 0, t)
    assert st == 0, st
    hdr = d[:27]
    n = hdr[26]
    rts = [tuple(struct.unpack(">BBH", d[27 + 4 * k:31 + 4 * k])) for k in range(n)]
    assert len(d) == 27 + 4 * n
    return {"ver": hdr[0], "op": hdr[1], "track": hdr[2], "gen": hdr[3], "flags": hdr[4], "queued": hdr[5],
            "pool": hdr[6], "lfo": hdr[7], "env1": hdr[8], "env2": hdr[9],
            "results": [(hdr[10 + 2 * k], hdr[11 + 2 * k]) for k in range(8)], "routes": rts}


def test_list_asks_again_then_answers(m):
    st, d = rx(m, 0, 3)
    assert st == 5 and d == b""
    poll(m)
    L = listed(m, 3)
    assert (L["ver"], L["op"], L["track"], L["routes"], L["pool"]) == (1, 0, 3, [], 0)
    cvar(m, "host_ui_track", ctypes.c_uint8).value = 3
    assert listed(m, 255)["track"] == 3


def test_add_queued_then_applied_and_listed(m):
    st, d = edit(m, 1, 2, 0, 40, *dep(0x6000), 0xFF)
    assert st == 0 and d[0] == 1 and d[1] == 1 and d[2] != 0 and d[3] == 1 and d[4] == 2
    ticket = d[2]
    poll(m)
    L = listed(m, 2)
    assert L["results"][0] == (ticket, DONE) and L["queued"] == 0
    assert L["routes"] == [(0 | FIRST, 40, 0x6000)] and L["pool"] == 1
    st, d = edit(m, 1, 2, 0, 41, *dep(0x5000), L["gen"])
    poll(m)
    L2 = listed(m, 2)
    assert L2["results"][0] == (d[2], DONE) and L2["results"][1] == (ticket, DONE)
    assert L2["routes"] == [(0 | FIRST, 40, 0x6000), (0, 41, 0x5000)] and L2["gen"] != L["gen"]
    assert L2["lfo"] == 1


def test_bad_arguments(m):
    assert rx(m, 9)[0] == 2
    assert edit(m, 1, 16, 0, 40, *dep(0x5000), 0xFF)[0] == 2             # track
    assert edit(m, 1, 0, 7, 40, *dep(0x5000), 0xFF)[0] == 2              # source (2.2.0: 5, 6 the followers)
    assert edit(m, 1, 0, 0, 0, *dep(0x5000), 0xFF)[0] == 2               # destination 0
    assert edit(m, 1, 0, 0, 40, *dep(NONE), 0xFF)[0] == 2                # ADD at no depth
    assert edit(m, 2, 0, 0, 40, *dep(0x7FFF), 0xFF)[0] == 2              # past the top
    assert edit(m, 3, 0, 0, 40, 2, 0xFF)[0] == 2                         # MUTE on 2
    assert edit(m, 4, 0, 0, 40)[0] == 2                                  # short
    assert rx(m, 5, 0x0E, 0x11)[0] == 2                                  # lease past 3600 s
    assert rx(m, 0, 16)[0] == 2


def test_dest_not_offered_is_a_reason(m):
    st, d = edit(m, 1, 0, 0, 0xCE, *dep(0x5000), 0xFF)
    assert st == 0
    poll(m)
    assert listed(m, 0)["results"][0] == (d[2], DEST)


def test_queue_of_eight(m):
    listed(m, 0)                                                         # the snapshot follows track 0 from here
    tickets = [edit(m, 1, 0, 3, 30 + k, *dep(0x5000), 0xFF) for k in range(9)]
    assert [s for s, _ in tickets[:8]] == [0] * 8 and tickets[8][0] == 5
    assert [d[3] for _, d in tickets[:8]] == list(range(1, 9))
    poll(m)                                                              # four a pass
    L = listed(m, 0)
    assert L["queued"] == 4
    poll(m)
    L = listed(m, 0)
    assert L["queued"] == 0 and [r for _, r in L["results"]] == [FULL] * 4 + [DONE] * 4


def test_tickets_never_zero(m):
    seen = set()
    for k in range(300):
        st, d = edit(m, 4, 0, 0, 40, 0xFF)
        assert st == 0
        seen.add(d[2])
        poll(m)
    assert 0 not in seen and len(seen) == 255


def test_stale_generation_and_a_run_of_own_edits(m):
    poll(m)
    g = listed(m, 0)["gen"]
    tk = [edit(m, 1, 0, 3, 30 + k, *dep(0x5000), g)[1][2] for k in range(3)]   # three edits on one LIST
    poll(m)
    L = listed(m, 0)
    assert [r for r in L["results"][:3]] == [(tk[2], DONE), (tk[1], DONE), (tk[0], DONE)]
    edit(m, 1, 0, 3, 40, *dep(0x5000), g)                               # the same base, still our run
    poll(m)
    assert listed(m, 0)["results"][0][1] == DONE
    cell(m, 0, DEST_REC[0], 50 << 8)                                     # someone else: the DN2's knob
    poll(m)
    st, d = edit(m, 1, 0, 3, 41, *dep(0x5000), g)
    poll(m)
    assert listed(m, 0)["results"][0] == (d[2], STALE)


def test_popup_kit_and_erase(m):
    cvar(m, "host_mxp").value = 1
    st, d = edit(m, 1, 1, 0, 40, *dep(0x5000), 0xFF)
    poll(m)
    L = listed(m, 1)
    assert L["results"][0] == (d[2], POPUP) and L["flags"] & 0x10
    cvar(m, "host_mxp").value = 0xFF
    st, d = edit(m, 1, 1, 0, 40, *dep(0x5000), 0xFF)
    cvar(m, "host_kit").value = KIT + 0x8000                             # the project switched
    poll(m)
    assert listed(m, 1)["results"][0] == (d[2], DROPPED)
    cvar(m, "host_kit").value = KIT
    st, d = edit(m, 1, 1, 0, 40, *dep(0x5000), 0xFF)
    cvar(m, "smp_er_state", ctypes.c_int).value = 1
    poll(m)
    assert edit(m, 1, 1, 0, 40, *dep(0x5000), 0xFF)[0] == 6
    cvar(m, "smp_er_state", ctypes.c_int).value = 0
    assert listed(m, 1)["results"][0] == (d[2], NOTNOW)


def test_silent_and_flags(m):
    cell(m, 0, DEST_REC[0], 30 << 8)
    cell(m, 0, DEP_REC[0], NONE)
    put(m, 0, routes(*[(k % 3, 40 + k, 0x5000) for k in range(9)], (4, 0xE1, 0x5000)))
    (ctypes.c_uint8 * 16).in_dll(m, "host_l4")[0] = 1
    L = listed(m, 0)
    assert L["routes"][0] == (FIRST, 30, NONE)
    srcs = [r[0] for r in L["routes"][1:]]
    assert srcs[:8] == [k % 3 for k in range(8)] and srcs[8] == (8 % 3) | SILENT and srcs[9] == 4 | SILENT
    assert L["flags"] & 1 and L["lfo"] == 9 and L["env2"] == 1


def test_notices(m):
    st, d = rx(m, 5, 0, 2)
    assert st == 0 and d == bytes([1, 5, 0, 2, 1])
    poll(m)
    assert cvar(m, "host_pushes").value == 1
    body = bytes((ctypes.c_uint8 * 64).in_dll(m, "host_push"))[:cvar(m, "host_push_n").value]
    assert body[2:7] == bytes([0xD9, 0, 1, 0xFF, 0xFF]) and len(body) == 23
    m.mxr_add(4, 3, 30, 0x5000)                                          # a change of track 4, by the DN2
    poll(m)
    assert cvar(m, "host_pushes").value == 1                             # within 200 ms: held
    cvar(m, "host_frames", ctypes.c_uint).value += 300
    poll(m)
    assert cvar(m, "host_pushes").value == 2
    body = bytes((ctypes.c_uint8 * 64).in_dll(m, "host_push"))[:23]
    assert body[5:7] == bytes([0, 1 << 4])
    cvar(m, "host_push_ok").value = 0                                    # no room: tried again later
    m.mxr_add(5, 3, 30, 0x5000)
    cvar(m, "host_frames", ctypes.c_uint).value += 400
    poll(m)
    assert cvar(m, "host_pushes").value == 2
    cvar(m, "host_push_ok").value = 1
    poll(m)
    assert cvar(m, "host_pushes").value == 3
    assert listed(m, 0)["flags"] & 0x40
    cvar(m, "host_frames", ctypes.c_uint).value += 3 * FRAMES_S          # the lease ran out
    m.mxr_add(6, 3, 30, 0x5000)
    poll(m)
    assert cvar(m, "host_pushes").value == 3


def test_notices_keep_running_through_the_lease_without_requests(m):
    rx(m, 5, 0, 60)
    poll(m)
    n = cvar(m, "host_pushes").value
    cvar(m, "host_frames", ctypes.c_uint).value += 20 * FRAMES_S          # past the 10 s window, inside the lease
    m.mxr_add(7, 3, 30, 0x5000)
    poll(m)
    assert cvar(m, "host_pushes").value == n + 1
    body = bytes((ctypes.c_uint8 * 64).in_dll(m, "host_push"))[:23]
    assert body[5:7] == bytes([0, 1 << 7])


def test_idle_costs_nothing(m):
    poll(m)
    scans = cvar(m, "mxe_scans").value
    cvar(m, "host_frames", ctypes.c_uint).value += 20 * FRAMES_S
    m.mxr_add(0, 3, 30, 0x5000)
    poll(m, 5)
    assert cvar(m, "mxe_scans").value == scans
