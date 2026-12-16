"""csrc/inserts/ins.c compiled for the host with a harness of its neighbours, driven through ctypes: the inserts' live
values (test/test_ins_live_c.py) and the SHARC runner's insstop step (scripts/sharc_insstop_step.py), which feeds the
DSP the packets this C makes. Its hardware words are the harness's: host_track (UI_TRACK), host_frames (INS_FRAMES),
host_stop_all (INS_STOP_ALL, stock's stop-all word)."""

from __future__ import annotations

import ctypes
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[3]
SRC = ROOT / "csrc" / "inserts" / "ins.c"
HARNESS = r"""
typedef unsigned int u32;
typedef unsigned char u8;
unsigned char host_track = 0;
unsigned int host_frames = 0;
unsigned int host_stop_all = 0;
void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on) { (void)cv; (void)x0; (void)y0; (void)x1; (void)y1; (void)on; }
typedef unsigned int u32;
/* (2026-12-05) one copy in the chunk outside ins.c (room): sampler/rec.c's ram_ok; no RAM is walked here */
int ram_ok(u32 a) { (void)a; return 0; }
/* (2026-12-05) one copy in the chunk outside ins.c (room): waverider/md_page.c's wg_label; never drawn here */
void wg_label(void *c, int s, const char *name) { (void)c; (void)s; (void)name; }
void *wr_screen_obj = 0;
int smp_overlay_dirty = 0;
/* (2026-11-28, fx1-swap) the swaps' neighbours */
unsigned char fxs_pick[16][3];
int fxs_migrate(int t, int y, int k1) { (void)t; (void)y; (void)k1; return 0; }
int f2_title_type(void) { return 0; }
const char *mu_ins(int type, int knob, int k) { (void)type; (void)knob; (void)k; return 0; }
int smp_values_held(void) { return 0; }
/* (2026-11-21, fx-icons) the FX icons' neighbours (csrc/msel/msel.c): no icon, INSERT SEL never up here */
const unsigned char *msel_icon_of(int kind, int type) { (void)kind; (void)type; return 0; }
const unsigned char *msel_fx_icon(int type) { (void)type; return 0; }
int isel_up(void) { return 0; }
void isel_draw(void *c) { (void)c; }
int ovw_fx_held(void) { return 0; }
unsigned int ovw_pass = 0;
void wpop_offer_mv(int slot, const char *label, int n, int cur, const char *(*name)(int, int), const char *(*tag)(int, int),
                   int arg, void (*move)(int, int)) { (void)slot; (void)label; (void)n; (void)cur; (void)name; (void)tag;
                   (void)arg; (void)move; }
const unsigned char *(*wpop_icons)(int, int);   /* (2026-11-30: the popup's next icons, popup.c) */
const char *const amp_title1 = "ENV1/AMP";
unsigned int sl_ins_held(unsigned int k, unsigned int j) { (void)k; (void)j; return 0x10000u; }
int sl_ins_set(unsigned int k, unsigned int j, unsigned int v) { (void)k; (void)j; (void)v; return 0; }
unsigned int host_routes[16];
unsigned int mx_ins_routes(unsigned int t) { return host_routes[t & 15]; }
unsigned char host_pool[258 * 80];
int host_pool_on = 0;
unsigned char *sl_ui_pool(void) { return host_pool_on ? host_pool : 0; }
const unsigned char *sl_ins_record(const unsigned char *tb, unsigned int t, unsigned int k)
{
    for (int i = 0; i < 80; i++)
        if (tb[258 * i] == 0x5B + k && tb[258 * i + 1] == (0x20 | t))
            return tb + 258 * i;
    return 0;
}
void mv_own_knob(void *c, int x, int y, int w, unsigned int key, unsigned int slot) { (void)c; (void)x; (void)y; (void)w;
                 (void)key; (void)slot; }
"""


def build_lib(d: pathlib.Path, cc: str):
    """ins.c and the harness compiled for the host in folder D (cc: the compiler) -> the library (ctypes)"""
    src = SRC.read_text()
    line = "#define UI_TRACK  (*(volatile u8 *)0x42432A6Cu)"
    assert line in src
    (d / "ins_host.c").write_text(src.replace(line, "extern unsigned char host_track;\nextern unsigned int host_frames;\n"
                                                    "extern unsigned int host_stop_all;\n#define UI_TRACK host_track"))
    (d / "h.c").write_text(HARNESS)
    out = d / "libinslive.so"
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-w", "-Dsection(x)=aligned(4)", "-DINS_FRAMES=host_frames", "-DINS_STOP_ALL=host_stop_all", "-DINS_CELL_HOST",
                        "-I", str(ROOT / "csrc" / "inserts"), "-o", str(out), str(d / "h.c"), str(d / "ins_host.c")],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-3000:])
    L = ctypes.CDLL(str(out))
    L.ins_take.restype = ctypes.POINTER(ctypes.c_uint32)
    return L
