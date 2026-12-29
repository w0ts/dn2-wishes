"""csrc/inserts/ins.c compiled for the host with a harness of its neighbours, driven through ctypes: the inserts' live
values (test/test_ins_live_c.py) and the SHARC runner's insstop step (scripts/sharc_insstop_step.py), which feeds the
DSP the packets this C makes. Its hardware words are the harness's: host_track (UI_TRACK), host_frames (INS_FRAMES),
host_stop_all (INS_STOP_ALL, stock's stop-all word).

(2.0 stage 3 item 3) ins.c reads the insert genies' descriptions from csrc/inserts/genies.c, which reads the lamps'
(csrc/sampler/lamps.c's smp_lamps_desc): GENIE_FLAGS and genie_sources add genies.c and a stub for lamps.c. Every
genie's description (dnfw.waverider.lampdesc.GENIES) is in, as with the "wishes" lamp installed, unless the environment
has HOST_NO_LAMP=1 (no lamp: no genie listed, a slot holding one kept as loaded and sent as OFF; no_lamp())."""

from __future__ import annotations

import ctypes
import os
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


GENIES = ROOT / "csrc" / "inserts" / "genies.c"
_LAMP_STUB = """#include <stdlib.h>
#include <string.h>
unsigned char smp_lamps_desc[64][%(bytes)d];   /* lamps.c DESC_MAX */
unsigned int smp_lamps_ndesc;
static const unsigned char host_desc[%(n)d][%(bytes)d] = {%(desc)s};
__attribute__((constructor)) static void host_lamp(void)
{
    const char *e = getenv("HOST_NO_LAMP");
    if (e && e[0] == '1')
        return;
    memcpy(smp_lamps_desc, host_desc, sizeof host_desc);
    smp_lamps_ndesc = %(n)d;
}
/* (2.0 stage 3 item 7) csrc/msel/mgenie.c's mg_title, which ins_page_title asks: no machine genie on the host, the
   page's title kept as stock made it */
const char *mg_title(const char *t) { (void)t; return 0; }
/* (stage 4 family 2) csrc/fxpage/fxp.c's chorus send TYPE (1: JUNO), which genies.c fxg_wants_global asks: HOST_CHORUS_JUNO=1 */
int fxp_chorus_type(void) { const char *e = getenv("HOST_CHORUS_JUNO"); return e && e[0] == '1'; }
/* (stage 4 family 4) csrc/filter2/f2.c's FILTER 2 TYPE a track, which genies.c fxg_wants_track reads */
unsigned char f2_type[16];
/* (2.2.0) csrc/cmp3/cmp3.c's cmp3_on, which genies.c fxg_wants_global asks: HOST_CMP3=1 */
int cmp3_on(void) { const char *e = getenv("HOST_CMP3"); return e && e[0] == '1'; }
/* (2.2.0) csrc/cmp3/cmp3.c's cmp3_hook, which ins_page_title asks first: no CMP3 module on the host */
int cmp3_hook(unsigned int op, unsigned int a, unsigned int b) { (void)op; (void)a; (void)b; return 0; }
/* (2026-12-19) csrc/sampler/lou.c's lou_ins_refused: bit Y, the pool has no room for insert genie Y */
unsigned int host_ins_refused;
int lou_ins_refused(int y) { return (int)(host_ins_refused >> y & 1u); }
"""


def a2f_defines() -> dict[str, str]:
    """(stage 4 family 4) genies.c's A2 model constants: the filter types whose model is a genie (loader.FILT_UNITS), and
    lou.FILT_KEY (a model's key: FILT_KEY + its type)"""
    from ..engines.analog2.filters import design as AD
    from ..waverider import lou, loader as LD
    mask = sum(1 << t for t, m in AD.TYPES.items() if m in LD.FILT_UNITS)
    f2 = lou.F2_KEY if LD.F2_UNITS else 0         # (family 5) FILTER 2's unit key (0: FILTER 2 built in)
    return {"A2F_GENIE_MASK": f"{mask:#x}u", "A2F_FILT_KEY": f"{lou.FILT_KEY:#x}u", "F2_GENIE_KEY": f"{f2:#x}u"}


def cmp3_key() -> int:
    """(2.2.0) genies.c's INS_CMP3_KEY: CMP3's unit key (lou.CMP3_KEY), 0 without the unit"""
    from ..waverider import lou, loader as LD
    return lou.CMP3_KEY if LD.CMP3_UNITS else 0


def genie_flags() -> list[str]:
    """the compile line's defines for genies.c: the base's insert genie types, a description's bytes"""
    from . import design as D
    from ..waverider import lampdesc as LDS
    return [f"-DINS_GENIE_MASK={sum(1 << y for y in D.GENIE):#x}u", f"-DINS_GDESC_MASK={sum(1 << y for y in D.GDESC):#x}u",
            f"-DINS_DESC_BYTES={LDS.BYTES}u", 
            *(f"-DINS_{n}_KEY={0x100 + y if y in D.GENIE else 0:#x}u" for n, y in (("JUNO", D.JUNO), ("FDN8", D.FDN8),
                                                                                  ("XDLY", D.XDLY))),
            f"-DINS_CMP3_KEY={cmp3_key():#x}u",
            *(f"-D{k}={v}" for k, v in a2f_defines().items())]


def genie_sources(d: pathlib.Path) -> list[str]:
    """genies.c and the lamps stub (written into D): add them to the compile line"""
    from ..waverider import lampdesc as LDS
    bs = [LDS.pack(x) for x in LDS.GENIES]
    stub = d / "lamps_host.c"
    stub.write_text(_LAMP_STUB % {"n": len(bs), "bytes": LDS.BYTES,
                                  "desc": ", ".join("{" + ", ".join(map(str, b)) + "}" for b in bs)})
    return [str(GENIES), str(stub)]


def no_lamp() -> dict[str, str]:
    """the environment of a run with no lamp installed"""
    return {**os.environ, "HOST_NO_LAMP": "1"}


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
                        *genie_flags(), "-I", str(ROOT / "csrc" / "inserts"), "-o", str(out), str(d / "h.c"),
                        str(d / "ins_host.c"), *genie_sources(d)],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-3000:])
    L = ctypes.CDLL(str(out))
    L.ins_take.restype = ctypes.POINTER(ctypes.c_uint32)
    return L
