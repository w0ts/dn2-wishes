"""WISHES EDIT's C (csrc/livectl/wedit.c; docs/design/live-control/wishes-edit.md), compiled for the host with the
wishes record's C and driven through ctypes: command 90's wire (READ, SET, NOTICES), the static ranges, the queue and its
coalescing, the refusals, the generations (a track's and the kit's) and the 91 push.

The pages' setters are faked here (WE_HOST): FILTER 2's and the swaps' through the real wishes record (so the record's
W_WANT / W_LOCKED answers are wish_put's own), ENV2 / LFO 4, the insert slot and the page 2 values as plain arrays.
That the real setters (env2_page.c, fxs.c, ins.c, fxp.c) and stock's setValue answer as these fakes do on OS 1.12 is the
emulator's check (scripts/emu_wishes_edit.py, gate step wedit)."""

from __future__ import annotations

import ctypes
import shutil
import struct
import subprocess

import pytest

from .test_wishes_c import HARNESS as WISH_HARNESS, HOST_H, ROOT, SOURCES as WISH_SOURCES

LIVECTL = ROOT / "csrc" / "livectl"
KIT = 0x10000
FLT2, ENV, FX1 = 0x0015, 0x0011, 0x0016
W_WANT, W_LOCKED = 4, 16
DONE, MIDI, NOTOFF, WANT, LOCKED, ROOM, POPUP, STALE, DROPPED, NOTNOW, SUPER, PREVIEW, STOCK = (
    0, 1, 2, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18)
GAP = 300

HARNESS = WISH_HARNESS + r"""
u32 host_kit = 0x10000;
u8 host_ui_track;
u16 host_kitfx[64];
u16 host_cell[16][400];
u8 host_midi[16];
u32 host_list = 0xFF, host_fxlist = 0xFF, host_pt = 0xFF;
u32 host_stock_ok = 1, host_stock_sets;
int smp_er_req, smp_er_state, smp_overlay_dirty;
u8 host_push[64];
u32 host_push_n, host_push_ok = 1, host_pushes;
u8 host_env[16][8];
u8 host_ins[16][11];
u8 host_fxp[17];
u32 host_f2_puts;
const u8 f2_g_top[12] = {127, 127, 0, 127, 127, 2, 127, 127, 127, 127, 127, 127};

u32 mxr_sound(u32 t) { return host_kit && t < 16u ? host_kit + 52u + 1163u * t : 0u; }
u32 mxr_midi(u32 t) { return !mxr_sound(t) || host_midi[t]; }
u32 mxr_stock(u32 t, u32 rid) { return mxr_sound(t) ? host_cell[t][rid] : 0u; }
u32 mxr_rec_flags(u32 t)
{
    const struct wish *w = wish_find(mxr_sound(t));
    return w ? w->flags & (W_WANT | W_LOCKED) : 0u;
}
u32 stock_put(u32 t, u32 rid, u32 v)
{
    if (!host_stock_ok)
        return 1u;
    host_stock_sets++;
    if (rid == 122u || rid == 131u)
        host_kitfx[rid == 122u ? 40 : 48] = (u16)v;
    else
        host_cell[t][rid] = (u16)v;
    return 0u;
}
static const u8 F2_DEF[20] = {0, 0, 0, 0, 64, 127, 0, 0, 127, 0, 0, 64, 0, 64, 0, 0, 0, 127, 0, 2};
void f2_get(u32 s, u8 *v)
{
    if (wish_get(s, 0x0015u, v, 20u) != 20)
        memcpy(v, F2_DEF, 20);
}
int f2_put(u32 s, const u8 *v) { host_f2_puts++; return wish_put(s, 0x0015u, v, memcmp(v, F2_DEF, 20) ? 20u : 0u); }
int f2_sel_row(int t) { u8 v[20]; f2_get(mxr_sound((u32)t), v); return v[0] < 12 ? v[0] : 0; }
int f2_sel_pick(int t, int row)
{
    u8 v[20];
    f2_get(mxr_sound((u32)t), v);
    if (v[0] == row)
        return 0;
    v[0] = (u8)row;
    if (v[1] > f2_g_top[row])
        v[1] = f2_g_top[row];
    f2_put(mxr_sound((u32)t), v);
    return 1;
}
void env2_get(u32 sound, u8 *v) { memcpy(v, host_env[(sound - host_kit - 52u) / 1163u], 8); }
int env2_lfo4(u32 t) { return host_env[t][6] == 2; }
u32 env2_host_set(u32 t, u32 b, u32 v)
{
    if (b == 5u && v > (host_env[t][6] == 2 ? 4u : 1u))
        return 2u;
    host_env[t][b] = (u8)(b == 7u ? 127u - v : v);
    wish_edits++;                                       /* (the real one: wish_put) */
    return 0u;
}
u32 fxs_host_pick(u32 t, u32 k, u32 y)
{
    u8 v[3] = {0, 0, 0};
    if (y == 4u || y == 5u || y == 7u || y == 8u || y == 13u)
        return 2u;
    if (wish_get(mxr_sound(t), 0x0016u, v, 3u) != 3)
        v[0] = v[1] = v[2] = 0;
    if (v[k] == y)
        return 0u;
    v[k] = (u8)y;
    int r = wish_put(mxr_sound(t), 0x0016u, v, v[0] | v[1] | v[2] ? 3u : 0u);
    return r >= 0 ? 0u : r == -2 ? 9u : r == -3 ? 10u : 11u;
}
u32 fxs_list_track(void) { return host_fxlist; }
u32 ins_host_set(u32 t, u32 f, u32 v)
{
    if (f == 0u) { host_ins[t][0] = (u8)v; host_ins[t][1] = 1; host_ins[t][2] = 0; return 0u; }
    if (f == 9u && host_ins[t][0] != 2u)
        return 2u;
    host_ins[t][f == 7u ? 2u : f == 8u ? 9u : f == 9u ? 10u : 2u + f] = (u8)v;
    return 0u;
}
void ins_host_read(u32 t, u8 *out) { memcpy(out, host_ins[t], 11); }
u32 fxp_host_set(u32 item, u32 v)
{
    if (item == 0u) { host_fxp[0] = (u8)v; return 0u; }
    host_fxp[1u + (item >= 16u ? 8u + item - 16u : item - 8u)] = (u8)v;
    return 0u;
}
void fxp_host_read(u8 *out) { memcpy(out, host_fxp, 17); }
u32 msel_list_track(void) { return host_list; }
u32 pt_track(void) { return host_pt; }
u32 lc_irq_off(void) { return 0; }
void (*host_irq)(void);                                 /* a host's request, let in as the interrupts come back on */
void lc_irq_on(u32 sr)
{
    static int in;
    (void)sr;
    if (!host_irq || in)
        return;
    in = 1;
    host_irq();
    in = 0;
}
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
    extern u32 we_rx(const u8 *, u32, u8 *, u32, u8 *);
    *st = 0;
    return we_rx(rq, n, rp, 4u, st);
}
int host_flags(u32 t, int set)
{
    struct wish *w = wish_find(mxr_sound(t));
    if (!w)
        return -1;
    w->flags |= (u8)set;
    return w->flags;
}
"""

ARRAYS = (("host_kitfx", 128), ("host_cell", 16 * 400 * 2), ("host_midi", 16), ("host_push", 64), ("host_env", 128),
          ("host_ins", 176), ("host_fxp", 17))


@pytest.fixture(scope="module")
def lib(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("wedit")
    (d / "host.h").write_text(HOST_H + "\n#define REC_BASE 0u\n")
    (d / "harness.c").write_text(HARNESS)
    out = d / "libwedit.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror",
                        "-DWISH_HOST", "-DWE_HOST", "-include", str(d / "host.h"),
                        f"-I{WISH_SOURCES[0].parent}", f"-I{ROOT / 'csrc' / 'matrix'}",
                        *map(str, WISH_SOURCES), str(LIVECTL / "wedit.c"), str(d / "harness.c"), "-o", str(out)],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    L = ctypes.CDLL(str(out))
    L.host_rx.restype = ctypes.c_uint32
    return L


def cvar(lib, name, kind=ctypes.c_uint32):
    return kind.in_dll(lib, name)


@pytest.fixture()
def m(lib):
    lib.host_erase()
    lib.host_reboot()
    lib.host_zero()
    lib.we_host_reset()
    cvar(lib, "host_kit").value = KIT
    cvar(lib, "host_frames", ctypes.c_uint).value = 100
    cvar(lib, "host_ui_track", ctypes.c_uint8).value = 0
    for name, size in ARRAYS:
        ctypes.memset(ctypes.addressof(ctypes.c_uint8.in_dll(lib, name)), 0, size)
    for name, v in (("smp_er_req", 0), ("smp_er_state", 0), ("smp_overlay_dirty", 0)):
        cvar(lib, name, ctypes.c_int).value = v
    for name, v in (("host_list", 0xFF), ("host_fxlist", 0xFF), ("host_pt", 0xFF), ("host_stock_ok", 1),
                    ("host_stock_sets", 0), ("host_push_ok", 1), ("host_push_n", 0), ("host_pushes", 0), ("host_f2_puts", 0)):
        cvar(lib, name).value = v
    kitfx = (ctypes.c_uint16 * 64).in_dll(lib, "host_kitfx")
    kitfx[40] = kitfx[48] = 0x100                       # every kit: Delay and Reverb STOCK
    for t in range(16):                                 # ENV2 on (RSET 0), H 100 %; the insert OFF, PGAIN 0 dB
        env = (ctypes.c_uint8 * 8).from_address(ctypes.addressof(ctypes.c_uint8.in_dll(lib, "host_env")) + 8 * t)
        env[:] = [0, 0, 64, 127, 64, 1, 0, 0]
        ins = (ctypes.c_uint8 * 11).from_address(ctypes.addressof(ctypes.c_uint8.in_dll(lib, "host_ins")) + 11 * t)
        ins[10] = 64
    return lib


def sound(t):
    return KIT + 52 + 1163 * t


def field(m, t, tag, n=64) -> bytes:
    buf = ctypes.create_string_buffer(n)
    k = m.wish_get(ctypes.c_uint32(sound(t)), ctypes.c_uint32(tag), buf, n)
    return buf.raw[:max(k, 0)]


def rx(m, op, *args, seq=7):
    rq = struct.pack(">HBB", seq, 90, op) + bytes(args)
    rp = ctypes.create_string_buffer(200)
    st = ctypes.c_uint8()
    n = m.host_rx(rq, len(rq), rp, ctypes.byref(st))
    return st.value, rp.raw[4:n]


def passes(m, n=1):
    for _ in range(n):
        cvar(m, "host_frames", ctypes.c_uint).value += 1
        m.we_poll()


def read(m, t=0) -> dict:
    st, d = rx(m, 0, t)
    if st == 5:
        passes(m)
        st, d = rx(m, 0, t)
    assert st == 0 and len(d) == 88 and d[:2] == b"\x01\x00"
    return {"track": d[2], "gen": d[3], "kgen": d[4], "flags": d[5], "queued": d[6],
            "results": [(d[7 + 2 * k], d[8 + 2 * k]) for k in range(8)], "f2": d[23:43], "env": d[43:51],
            "picks": d[51:54], "amts": d[54:57], "ins": d[57:68], "kit": d[68:71], "dly2": d[71:79], "rev2": d[79:87],
            "flags2": d[87]}


def set_(m, t, area, item, value, gen=0xFF):
    st, d = rx(m, 1, t, area, item, value >> 8, value & 0xFF, gen)
    return st, (d[2] if st == 0 else 0)


def result(m, t, ticket):
    passes(m)
    for tk, why in read(m, t)["results"]:
        if tk == ticket:
            return why
    return -1


# --- READ ---------------------------------------------------------------------------------------------------------

def test_read_asks_again_before_a_pass_then_answers(m):
    st, _d = rx(m, 0, 0)
    assert st == 5
    passes(m)
    r = read(m, 0)
    assert r["track"] == 0 and r["f2"][:3] == bytes(3) and r["f2"][4] == 64     # no field: FILTER 2's defaults (OFF)
    assert r["kit"] == bytes([0, 1, 1]) and r["ins"][10] == 64 and r["flags"] & 0x07 == 0


def test_read_the_active_track_and_bad_tracks(m):
    cvar(m, "host_ui_track", ctypes.c_uint8).value = 5
    passes(m)
    rx(m, 0, 255)
    passes(m)
    assert read(m, 255)["track"] == 5
    assert rx(m, 0, 16)[0] == 2


# --- SET, per area --------------------------------------------------------------------------------------------------

def test_filter2_freq_word_and_knob(m):
    passes(m)
    g0 = read(m, 0)["gen"]
    st, tk = set_(m, 0, 0, 8, 0x5A40)
    assert st == 0 and tk == 1
    assert result(m, 0, tk) == DONE
    f = field(m, 0, FLT2)
    assert len(f) == 20 and f[8:10] == b"\x5a\x40"
    r = read(m, 0)
    assert r["f2"] == f and r["gen"] == (g0 + 1) % 255 and r["flags"] & 1
    assert cvar(m, "smp_overlay_dirty", ctypes.c_int).value == 1


def test_same_value_writes_nothing(m):
    passes(m)
    set_(m, 0, 0, 2, 90)
    passes(m)
    g, puts = read(m, 0)["gen"], cvar(m, "host_f2_puts").value
    st, tk = set_(m, 0, 0, 2, 90)
    assert result(m, 0, tk) == DONE
    assert cvar(m, "host_f2_puts").value == puts and read(m, 0)["gen"] == g


def test_another_track_untouched(m):
    passes(m)
    _st, tk = set_(m, 1, 0, 5, 33)
    result(m, 1, tk)
    before = field(m, 1, FLT2)
    _st, tk = set_(m, 2, 0, 5, 44)
    assert result(m, 2, tk) == DONE
    assert field(m, 1, FLT2) == before and field(m, 2, FLT2)[5] == 44


def test_filter2_type_and_g_over_the_type_top(m):
    passes(m)
    _st, tk = set_(m, 0, 0, 0, 2)                       # LOWPASS 4: no G
    assert result(m, 0, tk) == DONE and field(m, 0, FLT2)[0] == 2
    _st, tk = set_(m, 0, 0, 1, 5)
    assert result(m, 0, tk) == NOTOFF
    _st, tk = set_(m, 0, 0, 0, 5)                       # LEGACY: G 0..2
    result(m, 0, tk)
    _st, tk = set_(m, 0, 0, 1, 2)
    assert result(m, 0, tk) == DONE and field(m, 0, FLT2)[1] == 2


def test_env2_lfo4(m):
    passes(m)
    _st, tk = set_(m, 3, 1, 7, 100)
    assert result(m, 3, tk) == DONE and read(m, 3)["env"][7] == 27      # stored 127 - knob
    _st, tk = set_(m, 3, 1, 6, 2)
    assert result(m, 3, tk) == DONE and read(m, 3)["flags2"] & 2        # LFO 4 on
    _st, tk = set_(m, 3, 1, 5, 4)
    assert result(m, 3, tk) == DONE


def test_swap_amount_insert(m):
    passes(m)
    _st, tk = set_(m, 0, 2, 1, 16)                      # B: FILT
    assert result(m, 0, tk) == DONE and field(m, 0, FX1) == bytes([0, 16, 0])
    _st, tk = set_(m, 0, 2, 0, 7)                       # FDN8 is no swap
    assert result(m, 0, tk) == NOTOFF
    _st, tk = set_(m, 0, 3, 2, 99)                      # C's amount, SRR (record 302)
    assert result(m, 0, tk) == DONE and read(m, 0)["amts"][2] == 99
    _st, tk = set_(m, 0, 4, 0, 2)                       # INSERT TAPE
    assert result(m, 0, tk) == DONE and read(m, 0)["ins"][0] == 2
    _st, tk = set_(m, 0, 4, 9, 70)                      # its PGAIN
    assert result(m, 0, tk) == DONE and read(m, 0)["ins"][10] == 70


def test_stock_setter_absent(m):
    passes(m)
    cvar(m, "host_stock_ok").value = 0
    _st, tk = set_(m, 0, 3, 0, 50)
    assert result(m, 0, tk) == STOCK and read(m, 0)["amts"][0] == 0
    _st, tk = set_(m, 0, 5, 2, 2)
    assert result(m, 0, tk) == STOCK and read(m, 0)["kit"][2] == 1


def test_kit_fx_and_its_generation(m):
    passes(m)
    r0 = read(m, 0)
    st, d = rx(m, 1, 9, 5, 2, 0, 2, 0xFF)               # Reverb LONG; the track byte ignored
    assert st == 0 and d[4] == 255
    assert result(m, 0, d[2]) == DONE
    r = read(m, 0)
    assert r["kit"][2] == 2 and r["kgen"] == (r0["kgen"] + 1) % 255 and r["gen"] == r0["gen"]
    for item, v in ((0, 1), (1, 0), (10, 77), (17, 5)):
        _st, tk = set_(m, 0, 5, item, v)
        assert result(m, 0, tk) == DONE
    r = read(m, 0)
    assert r["kit"] == bytes([1, 0, 2]) and r["dly2"][2] == 77 and r["rev2"][1] == 5


# --- the static ranges ------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("args", [
    (0, 6, 0, 0, 0, 0xFF),                              # no area 6
    (0, 0, 9, 0, 0, 0xFF), (0, 0, 19, 0, 0, 0xFF),      # FLO, VER
    (0, 0, 0, 0, 12, 0xFF), (0, 0, 3, 0, 101, 0xFF), (0, 0, 8, 0x7F, 1, 0xFF), (0, 0, 6, 0, 2, 0xFF),
    (0, 1, 8, 0, 0, 0xFF), (0, 1, 6, 0, 3, 0xFF),
    (0, 2, 3, 0, 0, 0xFF), (0, 2, 0, 0, 17, 0xFF), (0, 3, 0, 0, 128, 0xFF),
    (0, 4, 0x10, 0, 0, 0xFF), (0, 4, 10, 0, 0, 0xFF), (0, 4, 0, 0, 17, 0xFF), (0, 4, 9, 0, 31, 0xFF), (0, 4, 9, 0, 96, 0xFF),
    (0, 5, 8, 0, 0, 0xFF), (0, 5, 13, 0, 0, 0xFF), (0, 5, 19, 0, 0, 0xFF), (0, 5, 1, 0, 2, 0xFF), (0, 5, 2, 0, 3, 0xFF),
    (16, 0, 2, 0, 0, 0xFF), (0, 0, 2, 0),
])
def test_bad_arguments(m, args):
    st, d = rx(m, 1, *args)
    assert st == 2 and d == b""


def test_bad_ops_and_notices(m):
    assert rx(m, 3)[0] == 2
    assert rx(m, 2, 0x0E, 0x11)[0] == 2                  # 3601 s
    assert rx(m, 2, 0)[0] == 2


# --- refusals -------------------------------------------------------------------------------------------------------

def test_refusals_nothing_written(m):
    passes(m)
    (ctypes.c_uint8 * 16).in_dll(m, "host_midi")[4] = 1
    _st, tk = set_(m, 4, 0, 2, 10)
    assert result(m, 4, tk) == MIDI and field(m, 4, FLT2) == b""
    cvar(m, "host_list").value = 1
    _st, tk = set_(m, 1, 0, 2, 10)
    assert result(m, 1, tk) == POPUP and field(m, 1, FLT2) == b""
    assert read(m, 1)["flags"] & 0x40
    cvar(m, "host_list").value = 0xFF
    cvar(m, "host_fxlist").value = 1
    _st, tk = set_(m, 1, 4, 7, 10)
    assert result(m, 1, tk) == POPUP
    cvar(m, "host_fxlist").value = 0xFF
    cvar(m, "host_pt").value = 2
    _st, tk = set_(m, 2, 3, 0, 10)
    assert result(m, 2, tk) == PREVIEW and read(m, 2)["flags"] & 0x80
    _st, tk = set_(m, 2, 4, 7, 10)                      # the insert is the project's: no preview holds it
    assert result(m, 2, tk) == DONE


def test_record_not_read_or_locked(m):
    passes(m)
    _st, tk = set_(m, 0, 0, 2, 10)
    result(m, 0, tk)
    m.host_flags(0, W_LOCKED)
    _st, tk = set_(m, 0, 0, 2, 20)
    assert result(m, 0, tk) == LOCKED and field(m, 0, FLT2)[2] == 10
    _st, tk = set_(m, 0, 3, 0, 20)                      # a stock cell: the record does not matter
    assert result(m, 0, tk) == DONE


def test_stale_and_own_run(m):
    passes(m)
    g = read(m, 0)["gen"]
    _st, tk = set_(m, 0, 0, 2, 10, g)
    assert result(m, 0, tk) == DONE and read(m, 0)["gen"] != g
    _st, tk = set_(m, 0, 0, 7, 5, g)                    # still on the same READ: the host's own run, not stale
    assert result(m, 0, tk) == DONE
    m.wish_put(ctypes.c_uint32(sound(0)), ctypes.c_uint32(FX1), bytes([1, 0, 0]), 3)   # the DN2's own edit
    passes(m)
    _st, tk = set_(m, 0, 0, 7, 6, g)
    assert result(m, 0, tk) == STALE and field(m, 0, FLT2)[7] == 5
    _st, tk = set_(m, 0, 0, 7, 6, read(m, 0)["gen"])
    assert result(m, 0, tk) == DONE


def test_kit_switch_and_erase(m):
    passes(m)
    _st, tk = set_(m, 0, 0, 2, 10)
    cvar(m, "host_kit").value = KIT + 0x8000
    passes(m)
    cvar(m, "host_kit").value = KIT
    assert result(m, 0, tk) == DROPPED
    cvar(m, "smp_er_req", ctypes.c_int).value = 1
    assert rx(m, 1, 0, 0, 2, 0, 10, 0xFF)[0] == 6
    cvar(m, "smp_er_req", ctypes.c_int).value = 0
    _st, tk = set_(m, 0, 0, 2, 10)
    cvar(m, "smp_er_state", ctypes.c_int).value = 1
    passes(m)
    cvar(m, "smp_er_state", ctypes.c_int).value = 0
    assert result(m, 0, tk) == NOTNOW


# --- the queue ------------------------------------------------------------------------------------------------------

def test_coalescing_a_drag(m):
    passes(m)
    tks = []
    for v in range(20):
        st, d = rx(m, 1, 0, 0, 2, 0, v + 1, 0xFF)
        assert st == 0 and d[3] == 1                    # always one queued
        tks.append(d[2])
    passes(m)
    rs = dict(read(m, 0)["results"])
    assert rs[tks[-1]] == DONE and all(rs[t] == SUPER for t in tks[-8:-1])
    assert field(m, 0, FLT2)[2] == 20 and cvar(m, "we_applied").value == 1 and cvar(m, "we_supers").value == 19


def test_queue_full(m):
    passes(m)
    for t in range(8):                                  # eight different knobs: no coalescing
        assert set_(m, t, 0, 2, 5)[0] == 0
    assert set_(m, 8, 0, 2, 5)[0] == 5                  # the ninth: ask again
    assert set_(m, 3, 0, 2, 6)[0] == 0                  # ... but a knob already queued still takes its place
    passes(m)
    assert set_(m, 8, 0, 2, 5)[0] == 0


def test_four_a_pass(m):
    passes(m)
    for t in range(8):
        set_(m, t, 0, 2, 9)
    passes(m)
    assert cvar(m, "we_applied").value == 4
    passes(m)
    assert cvar(m, "we_applied").value == 8


@pytest.mark.parametrize("area,item,value,at", [(0, 2, 77, 23 + 2), (5, 10, 78, 71 + 2)])
def test_a_read_inside_the_pass_never_gives_a_result_with_the_values_before_it(m, area, item, value, at):
    read(m, 0)                                          # the snapshot of track 0 is there and good
    _st, tk = set_(m, 0, area, item, value)
    seen = []
    hook = ctypes.CFUNCTYPE(None)(lambda: seen.append(rx(m, 0, 0)))
    irq = ctypes.c_void_p.in_dll(m, "host_irq")
    irq.value = ctypes.cast(hook, ctypes.c_void_p).value
    passes(m)
    irq.value = None
    answers = [((tk, DONE) in zip(d[7:23:2], d[8:23:2]), d[at]) for st, d in seen if st == 0]
    assert len(seen) >= 4 and (False, 0) in answers    # READs came all through the pass, the first before the edit
    assert all(v == value for done, v in answers if done)
    st, d = rx(m, 0, 0)                                 # the pass made the new one itself: no second wait
    assert st == 0 and d[at] == value and (tk, DONE) in zip(d[7:23:2], d[8:23:2])


# --- NOTICES and the 91 push ----------------------------------------------------------------------------------------

def test_notices(m):
    st, d = rx(m, 2, 0, 30)
    assert st == 0 and d == bytes([1, 2, 0, 30, 1])
    passes(m)
    assert cvar(m, "host_pushes").value == 1
    p = bytes((ctypes.c_uint8 * 64).in_dll(m, "host_push"))[:cvar(m, "host_push_n").value]
    assert len(p) == 25 and p[2:8] == bytes([0xDB, 0, 1, 0xFF, 0xFF, 1])
    m.wish_put(ctypes.c_uint32(sound(6)), ctypes.c_uint32(FX1), bytes([2, 0, 0]), 3)   # the DN2's own edit
    passes(m, 5)
    assert cvar(m, "host_pushes").value == 1           # not before 200 ms
    cvar(m, "host_frames", ctypes.c_uint).value += GAP
    passes(m)
    p = bytes((ctypes.c_uint8 * 64).in_dll(m, "host_push"))[:25]
    assert cvar(m, "host_pushes").value == 2 and p[5:8] == bytes([0, 1 << 6, 0])
    assert rx(m, 2, 0, 0)[1] == bytes([1, 2, 0, 0, 0])
    m.wish_put(ctypes.c_uint32(sound(7)), ctypes.c_uint32(FX1), bytes([2, 0, 0]), 3)
    cvar(m, "host_frames", ctypes.c_uint).value += GAP
    passes(m, 3)
    assert cvar(m, "host_pushes").value == 2


def test_idle_costs_one_compare(m):
    cvar(m, "host_frames", ctypes.c_uint).value = 100000
    passes(m, 3)
    assert cvar(m, "we_scans").value == 0
