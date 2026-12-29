"""The send pages' second page (csrc/fxpage, docs/design/effects/fxpage.md): the ColdFire's words for the DSP are
dnfw.xdly.design.derive's, bit for bit, for every knob of every parameter; the generated header is fresh; a
project that never touched the page sends exactly the engine's constants."""

from __future__ import annotations

import pathlib
import shutil
import struct
import subprocess
import sys

import pytest

from dnfw.fdn8 import design as FD
from dnfw.xdly import design as XD

ROOT = pathlib.Path(__file__).resolve().parent.parent
HARNESS = r"""
/* cv_fill lives in csrc/waverider/page.c (the firmware's one rectangle fill, 2026-11-17); the page's drawing is
 * never run here, so a stand-in only links it (as test_inserts_c) */
void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on) { (void)cv; (void)x0; (void)y0; (void)x1; (void)y1; (void)on; }
/* csrc/waverider/dots.c: the page dots' column (the send pages add one dot) */
int wr_dots_read(void *c, int *at) { (void)c; *at = 0; return 3; }
void wr_dots_draw(void *c, int n, int at) { (void)c; (void)n; (void)at; }
/* (2026-12-05) one copy in the chunk outside fxp.c (room): waverider/md_page.c's wg_label; the page is never drawn here,
 * so a stand-in only links it (as test_inserts_c, 19b67659) */
void wg_label(void *c, int s, const char *name) { (void)c; (void)s; (void)name; }

#include <stdio.h>
typedef unsigned int u32;
typedef unsigned char u8;
/* the kit wishes record (csrc/wishes): no kit has a field here */
volatile u32 wish_edits = 0;
int wish_get(u32 item, u32 tag, unsigned char *out, u32 max) { return -1; }
int wish_put(u32 item, u32 tag, const unsigned char *v, u32 vlen) { return 0; }
u32 host_kit = 0x1000;

int smp_overlay_dirty = 0;
int dlt_state = -1, rvt_state = -1;     /* csrc/xdly/ui.c, csrc/fdn8/ui.c: the send pages' TYPE is ours (1) */
u32 ins_edits = 0;
u32 mtr_func_ended = 0;                 /* csrc/meter/meter.c: this FUNC release ended the system meter */
int smp_values_held(void) { return 0; }
/* (2026-11-21, fx-icons) the FX icons' neighbours (csrc/msel/msel.c): no icon, INSERT SEL never up here */
const unsigned char *msel_icon_of(int kind, int type) { (void)kind; (void)type; return 0; }
const unsigned char *msel_fx_icon(int type) { (void)type; return 0; }
int isel_up(void) { return 0; }
void isel_draw(void *c) { (void)c; }
const char *mu_fxp(int page, int place, int k) { return 0; }
/* (2.2.0) csrc/cmp3/cmp3.c: CMP3's module, absent here (every op "not handled", as cf_stub) */
int cmp3_hook(u32 op, u32 a, u32 b) { (void)op; (void)a; (void)b; return 0; }
extern u8 fxp_v[2][8];
extern void fxp_set_record(const u8 *f);
extern void fxp_defaults(void);
extern void fxp_words(u32 *w);
int main(void)
{
    unsigned v[16];
    fxp_defaults();
    u32 w[12];
    fxp_words(w);
    for (int k = 0; k < 12; k++) printf("%u ", w[k]);
    printf("\n");
    while (scanf("%u %u %u %u %u %u %u", &v[1], &v[2], &v[3], &v[4], &v[8], &v[9], &v[10]) == 7) {
        u8 f[16] = {0};
        for (int k = 1; k <= 4; k++) f[k] = (u8)v[k];
        f[8] = (u8)v[8]; f[9] = (u8)v[9]; f[10] = (u8)v[10];
        fxp_set_record(f);
        fxp_words(w);
        for (int k = 0; k < 12; k++) printf("%u ", w[k]);
        printf("\n");
    }
    return 0;
}
"""


def fbits(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def _rec_base() -> str:
    """-D for where our C reads stock's parameter records: the build's own value (dnfw.waverider.cpage passes
    dnfw.waverider.pages.stock_bases(): stock's)"""
    from dnfw.waverider import pages
    return f"-DREC_BASE={pages.stock_bases()['REC_BASE']:#x}u"


@pytest.fixture(scope="module")
def exe(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("fxp")
    (d / "h.c").write_text(HARNESS)
    (d / "pre.h").write_text("extern unsigned int host_kit;\n")
    out = d / "h"
    r = subprocess.run([cc, "-O1", "-w", "-ffp-contract=off", "-Dsection(x)=aligned(4)", _rec_base(), "-DCHR_KIT=host_kit",
                        "-include", str(d / "pre.h"), "-o", str(out), str(d / "h.c"),
                        str(ROOT / "csrc" / "fxpage" / "fxp.c")], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr[-2000:])
    return out


def run(exe, cases):
    text = "\n".join(" ".join(map(str, c)) for c in cases)
    out = subprocess.run([str(exe)], input=text, capture_output=True, text=True, check=True).stdout.splitlines()
    return [[int(x) for x in ln.split()] for ln in out]


def test_header_is_fresh():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "gen_fxp_derive.py"), "--check"], capture_output=True)
    if r.returncode == 1 and b"numpy" in r.stderr:
        pytest.skip("no numpy for the generator")
    assert r.returncode == 0, "csrc/fxpage/fxp_derive.h is stale: python scripts/gen_fxp_derive.py"


def test_every_knob_is_the_designs_bits(exe):
    cases = []
    for k in range(128):
        cases += [(k, XD.KN_DEF, XD.WD_DEF, XD.IN_DEF), (XD.SL_DEF, k, XD.WD_DEF, XD.IN_DEF),
                  (XD.SL_DEF, XD.KN_DEF, k, XD.IN_DEF), (XD.SL_DEF, XD.KN_DEF, XD.WD_DEF, k),
                  (k, (3 * k) % 128, (5 * k) % 128, (7 * k) % 128)]
    rev = [(k, FD.WD_DEF, FD.FZ_DEF) for k in range(128)] + [(FD.DF_DEF, k, FD.FZ_DEF) for k in range(128)] \
        + [(FD.DF_DEF, FD.WD_DEF, k) for k in range(128)] + [((5 * k) % 128, (3 * k) % 128, (7 * k) % 128) for k in range(128)]
    got = run(exe, [c + rev[i % len(rev)] for i, c in enumerate(cases)] + [(58, 61, 127, 64) + r for r in rev])[1:]
    for i, g in enumerate(got):
        if i < len(cases):
            c, r = cases[i], rev[i % len(rev)]
        else:
            c, r = (58, 61, 127, 64), rev[i - len(cases)]
        assert g[1:6] == [fbits(x) for x in XD.derive(*c)], c
        assert g[7:11] == [fbits(x) for x in FD.derive(*r)], r
        assert g[0] != 0 and g[6] != 0


def test_a_project_that_never_touched_the_page_sends_the_constants(exe):
    first = run(exe, [])[0]
    assert first[1:6] == [fbits(XD.KF), fbits(XD.KNEE), fbits(1.0), fbits(0.0), fbits(0.0)]
    assert first[7:11] == [fbits(1.0), fbits(0.0), fbits(1.0), fbits(0.0)]


# 2026-12-05 (Wishes 1.0.1, the V0B crash): fxp_words was float C, and the DN2's ColdFire (MCF5441x) has no FPU: it
# trapped (Line-F) at its first FPU instruction. It is integer C now; these are the old float formulas, as v1.0's
# fxp.c had them, compiled for the host's FPU (each operation rounded to float32, no fused multiply-add), to show
# the integer code gives the same bits for every value of every knob.
OLD = r"""
#include <stdio.h>
#include <string.h>
typedef unsigned int u32;
static u32 fbits(float f) { u32 u; memcpy(&u, &f, 4); return u; }
int main(void)
{
    unsigned d1, d2, d3, d4, r0, r1, r2;
    while (scanf("%u %u %u %u %u %u %u", &d1, &d2, &d3, &d4, &r0, &r1, &r2) == 7) {
        u32 w[11];
        float kn = d2 == XD_KN_DEF ? XD_KNEE_F : (float)d2 * XD_KN_STEP_F + XD_KN_LO_F;
        w[2] = fbits(kn);
        float wl = 1.0f, wr = 0.0f;
        if (d3 != XD_WD_DEF) { float x = (float)d3 * XD_WD_K_F; wl = (1.0f + x) * 0.5f; wr = (1.0f - x) * 0.5f; }
        w[3] = fbits(wl); w[4] = fbits(wr);
        w[5] = fbits(d4 == XD_IN_DEF ? 0.0f : ((float)d4 - 64.0f) * XD_IN_K_F);
        w[7] = fbits(r0 == FD_DF_DEF ? 1.0f : (float)r0 * FD_DF_K_F);
        w[8] = fbits(r2 == FD_FZ_DEF ? 0.0f : (float)r2 * FD_FZ_K_F);
        wl = 1.0f; wr = 0.0f;
        if (r1 != FD_WD_DEF) { float x = (float)r1 * FD_WD_K_F; wl = (1.0f + x) * 0.5f; wr = (1.0f - x) * 0.5f; }
        w[9] = fbits(wl); w[10] = fbits(wr);
        printf("%u %u %u %u %u %u %u %u\n", w[2], w[3], w[4], w[5], w[7], w[8], w[9], w[10]);
    }
    return 0;
}
"""


def _old_defines() -> list[str]:
    import numpy as np

    def f(x) -> str:
        return float(np.float32(x)).hex() + "f"
    return [f"-DXD_KNEE_F={f(XD.KNEE)}", f"-DXD_KN_STEP_F={f(XD.KN_STEP)}", f"-DXD_KN_LO_F={f(XD.KN_LO)}",
            f"-DXD_WD_K_F={f(XD.WD_K)}", f"-DXD_IN_K_F={f(XD.IN_K)}", f"-DXD_KN_DEF={XD.KN_DEF}",
            f"-DXD_WD_DEF={XD.WD_DEF}", f"-DXD_IN_DEF={XD.IN_DEF}", f"-DFD_DF_K_F={f(FD.DF_K)}",
            f"-DFD_WD_K_F={f(FD.WD_K)}", f"-DFD_FZ_K_F={f(FD.FZ_K)}", f"-DFD_DF_DEF={FD.DF_DEF}",
            f"-DFD_WD_DEF={FD.WD_DEF}", f"-DFD_FZ_DEF={FD.FZ_DEF}"]


def test_every_knob_is_the_old_float_formulas_bits(exe, tmp_path):
    """each word depends on one knob: every knob 0..127 (all seven at once, then each alone at the others'
    defaults) gives the old float code's bits, and the design's"""
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    (tmp_path / "old.c").write_text(OLD)
    r = subprocess.run([cc, "-O0", "-ffp-contract=off", *_old_defines(), "-o", str(tmp_path / "old"),
                        str(tmp_path / "old.c")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    dflt = (XD.SL_DEF, XD.KN_DEF, XD.WD_DEF, XD.IN_DEF, FD.DF_DEF, FD.WD_DEF, FD.FZ_DEF)
    cases = [(k,) * 7 for k in range(128)]
    for i in range(1, 7):
        cases += [dflt[:i] + (k,) + dflt[i + 1:] for k in range(128)]
    old = run(tmp_path / "old", cases)
    new = run(exe, cases)[1:]
    assert len(old) == len(new) == len(cases)
    for c, o, n in zip(cases, old, new):
        assert [n[2], n[3], n[4], n[5], n[7], n[8], n[9], n[10]] == o, c
        assert n[2:6] == [fbits(x) for x in XD.derive(*c[:4])[1:]], c
        assert n[7:11] == [fbits(x) for x in FD.derive(*c[4:])], c


class LineF(Exception):
    """the emulated ColdFire met an FPU instruction (0xF2xx / 0xF3xx) in our code: the DN2's MCF5441x, with no FPU,
    takes EXCEPTION V0B (Line-F) there"""


class ColdFire:
    """the committed C chunk (src/dnfw/mods/waverider_code.json) in Unicorn's ColdFire, its functions called as a jsr
    would. Unicorn's core HAS an FPU: a code hook over the chunk's text traps every FPU instruction as the DN2 does.
    chr_get's wish_get is a stub answering the chorus TYPE asked (JUNO 1, STOCK no field) for the playing kit."""

    CHR_KIT = 0x42C5B9AC                        # fxp.c CHR_KIT: the kit the sequencer plays (wish.h WISH_KIT_PLAYING)
    STACK, RET, SCRATCH = 0x46A00000, 0x46A00F00, 0x46A01000

    def __init__(self, image: bytes | None = None):
        from unicorn import UC_ARCH_M68K, UC_HOOK_CODE, UC_MODE_BIG_ENDIAN, Uc
        from unicorn.m68k_const import UC_CPU_M68K_CFV4E
        spec = __import__("json").loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
        self.sym, lay = spec["c_text_symbols"], spec["layout"]
        self.wish_edits = lay["wish_edits"]
        load = spec["c_chunk"]["load"]
        self.uc = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        self.uc.ctl_set_cpu_model(UC_CPU_M68K_CFV4E)
        self.uc.mem_map(0x40000000, 0x08000000)                     # the DDR, zeroed
        self.uc.mem_write(load, image if image is not None else bytes.fromhex(spec["c_chunk"]["code"]))
        if "c_cold_chunk" in spec:                   # (2026-12-27, cfcold) the cold half: its own chunk
            self.uc.mem_write(spec["c_cold_chunk"]["load"], bytes.fromhex(spec["c_cold_chunk"]["code"]))
            self.uc.hook_add(UC_HOOK_CODE, self._fline, begin=lay["c_cold_load"], end=lay["c_cold_text_end"] - 1)
        self.uc.mem_write(self.RET, bytes.fromhex("4e71"))          # nop: the return address, never run
        self.fault = None
        self.uc.hook_add(UC_HOOK_CODE, self._fline, begin=load, end=lay["c_text_end"] - 1)
        self.juno(False)

    def _fline(self, uc, address, size, user):
        if uc.mem_read(address, 1)[0] in (0xF2, 0xF3):
            self.fault = address
            uc.emu_stop()

    def juno(self, on: bool):
        """the playing kit's chorus TYPE: wish_get(kit, tag, out, max) -> 1 with *out = 1 (JUNO), or -1 (no field)"""
        stub = "206f000c10bc00017001" if on else "70ff"             # movea.l 12(sp),a0; move.b #1,(a0); moveq #1,d0
        at = self.sym["wish_get"]
        self.uc.mem_write(at, bytes.fromhex(stub + "4e75"))
        self.uc.ctl_remove_cache(at, at + 16)      # (Unicorn would run the stub it translated before)
        self.uc.mem_write(self.CHR_KIT, struct.pack(">I", 0x40800000))
        edits = struct.unpack(">I", self.uc.mem_read(self.wish_edits, 4))[0]
        self.uc.mem_write(self.wish_edits, struct.pack(">I", edits + 1))   # a record changed: chr_get reads it again

    def call(self, name: str, *args: int) -> int:
        from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_D0
        frame = struct.pack(">I", self.RET) + b"".join(struct.pack(">I", a & 0xFFFFFFFF) for a in args)
        self.uc.mem_write(self.STACK, frame)
        self.uc.reg_write(UC_M68K_REG_A7, self.STACK)
        self.uc.emu_start(self.sym[name], self.RET, count=2_000_000)
        if self.fault is not None:
            raise LineF(f"{self.fault:#010x}: FPU instruction (EXCEPTION V0B on the DN2), in {name}")
        return self.uc.reg_read(UC_M68K_REG_D0)

    def words(self, knobs) -> list[int]:
        """fxp_set_record with the seven knobs (d1..d4 of the Delay page, r0..r2 of the Reverb page), fxp_active,
        then fxp_words: [active, w0..w11]"""
        f = bytearray(16)
        f[1:5], f[8:11] = bytes(knobs[:4]), bytes(knobs[4:])
        self.uc.mem_write(self.SCRATCH, bytes(f))
        self.call("fxp_set_record", self.SCRATCH)
        active = self.call("fxp_active")
        self.call("fxp_words", self.SCRATCH + 0x40)
        return [active] + list(struct.unpack(">12I", self.uc.mem_read(self.SCRATCH + 0x40, 48)))


def _coldfire(image: bytes | None = None) -> ColdFire:
    pytest.importorskip("unicorn")
    return ColdFire(image)


def test_the_coldfire_code_gives_the_designs_bits_for_every_knob():
    """the committed ColdFire code itself (not a host build): every knob 0..127 of the seven, STOCK and JUNO, gives
    the design's words, w11 the TYPE, fxp_active 1 off the defaults or with JUNO; no FPU instruction runs (v1.0 ran
    one here at the first call: EXCEPTION V0B on the DN2 with JUNO or any page-2 value changed)"""
    cf = _coldfire()
    dflt = (XD.SL_DEF, XD.KN_DEF, XD.WD_DEF, XD.IN_DEF, FD.DF_DEF, FD.WD_DEF, FD.FZ_DEF)
    cases = [dflt] + [(k,) * 7 for k in range(128)]
    for i in range(1, 7):
        cases += [dflt[:i] + (k,) + dflt[i + 1:] for k in range(128)]
    for juno in (False, True):
        cf.juno(juno)
        for c in cases:
            got = cf.words(c)
            assert got[2:7] == [fbits(x) for x in XD.derive(*c[:4])], (juno, c)
            assert got[8:12] == [fbits(x) for x in FD.derive(*c[4:])], (juno, c)
            assert got[12] == int(juno), (juno, c)
            assert got[0] == int(juno or c != dflt), (juno, c)


def test_the_line_f_trap_catches_an_fpu_instruction():
    """the negative control: v1.0's first FPU instruction (fmovem.d %fp2,(%sp), at fxp_words + 2 there) planted at
    fxp_words' entry is caught, with JUNO, as the DN2 caught it"""
    spec = __import__("json").loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
    image = bytearray.fromhex(spec["c_chunk"]["code"])
    at = spec["c_text_symbols"]["fxp_words"] - spec["c_chunk"]["load"]
    image[at:at + 4] = bytes.fromhex("f217f020")
    cf = _coldfire(bytes(image))
    cf.juno(True)
    dflt = (XD.SL_DEF, XD.KN_DEF, XD.WD_DEF, XD.IN_DEF, FD.DF_DEF, FD.WD_DEF, FD.FZ_DEF)
    with pytest.raises(LineF, match=f"{spec['c_text_symbols']['fxp_words']:#010x}"):
        cf.words(dflt)


def test_fxp_has_no_float():
    """the DN2's ColdFire has no FPU: no float or double in the send pages' C (fxp.c, its headers)"""
    import re
    for p in (ROOT / "csrc" / "fxpage").glob("*.[ch]"):
        code = re.sub(r"/\*.*?\*/|//[^\n]*", "", p.read_text(), flags=re.S)
        assert not re.search(r"\b(float|double)\b|\d\.\d*f?\b|0x1\.[0-9a-f]+p", code), p.name


TAP = r"""
/* cv_fill lives in csrc/waverider/page.c (the firmware's one rectangle fill, 2026-11-17); the page's drawing is
 * never run here, so a stand-in only links it (as test_inserts_c) */
void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on) { (void)cv; (void)x0; (void)y0; (void)x1; (void)y1; (void)on; }
/* csrc/waverider/dots.c: the page dots' column (the send pages add one dot) */
int wr_dots_read(void *c, int *at) { (void)c; *at = 0; return 3; }
void wr_dots_draw(void *c, int n, int at) { (void)c; (void)n; (void)at; }
/* (2026-12-05) one copy in the chunk outside fxp.c (room): waverider/md_page.c's wg_label; the page is never drawn here,
 * so a stand-in only links it (as test_inserts_c, 19b67659) */
void wg_label(void *c, int s, const char *name) { (void)c; (void)s; (void)name; }

#include <stdio.h>
typedef unsigned int u32;
typedef unsigned char u8;
int smp_overlay_dirty = 0;
int dlt_state = -1, rvt_state = -1;     /* csrc/xdly/ui.c, csrc/fdn8/ui.c: the send pages' TYPE is ours (1) */
u32 ins_edits = 0;
u32 mtr_func_ended = 0;                 /* csrc/meter/meter.c: this FUNC release ended the system meter */
int smp_values_held(void) { return 0; }
/* (2026-11-21, fx-icons) the FX icons' neighbours (csrc/msel/msel.c): no icon, INSERT SEL never up here */
const unsigned char *msel_icon_of(int kind, int type) { (void)kind; (void)type; return 0; }
const unsigned char *msel_fx_icon(int type) { (void)type; return 0; }
int isel_up(void) { return 0; }
void isel_draw(void *c) { (void)c; }
const char *mu_fxp(int page, int place, int k) { return 0; }
/* (2.2.0) csrc/cmp3/cmp3.c: CMP3's module, absent here (every op "not handled", as cf_stub) */
int cmp3_hook(u32 op, u32 a, u32 b) { (void)op; (void)a; (void)b; return 0; }
int func_down = 0;
/* the kit wishes record, faked (csrc/wishes): two kits, a field per kit, -1 when it has none */
volatile u32 wish_edits = 0;
u32 host_kit = 0x1000;
static int kit_field[2] = {-1, -1};
static int kit_boost[2] = {-1, -1};     /* (2026-12-23) the reverb BOOST's field, tag 0x0102 */
int wish_get(u32 item, u32 tag, unsigned char *out, u32 max)
{
    int k = item == 0x2000;
    int *f = tag == 0x0101 ? kit_field : tag == 0x0102 ? kit_boost : 0;
    if (!f || f[k] < 0 || max < 1) return -1;
    out[0] = (unsigned char)f[k];
    return 1;
}
int wish_put(u32 item, u32 tag, const unsigned char *v, u32 vlen)
{
    int k = item == 0x2000;
    int *f = tag == 0x0101 ? kit_field : tag == 0x0102 ? kit_boost : 0;
    if (!f) return -1;
    f[k] = vlen ? v[0] : -1;
    wish_edits++;
    return 0;
}
int host_key_held(u32 c) { return c == 17 && func_down; }
extern int fxp_up;
extern u8 fxp_v[2][8];
extern void fxp_begin(void);
extern void fxp_seen(int page, int ours);
extern int fxp_pop(u8 *it);
extern void fxp_defaults(void);
extern void fxp_cell(u32 id);
extern void fxp_words(u32 *w);
static int item(int type, int code, int flags, int delta)
{
    u8 it[16] = {0};
    it[0] = (u8)type;
    it[4] = (u8)(code >> 24); it[5] = (u8)(code >> 16); it[6] = (u8)(code >> 8); it[7] = (u8)code;
    it[8] = (u8)delta; it[9] = (u8)(flags >> 16); it[10] = (u8)(flags >> 8); it[11] = (u8)flags;
    return fxp_pop(it);
}
/* a key item: 1 press, 0 release (FUNC's own release carries no bit: flags 0) */
static void key(int code, int down) { if (code == 17) func_down = down; item(0, code, down ? 1 : 0, 0); }
int main(void)
{
    fxp_defaults();
    char c; int a, b;
    while (scanf(" %c", &c) == 1) {
        if (c == 'p') { scanf("%d %d", &a, &b); fxp_begin(); fxp_seen(a, b); }       /* the page stock drew */
        else if (c == 'd') { scanf("%d", &a); key(a, 1); }
        else if (c == 'u') { scanf("%d", &a); key(a, 0); }
        else if (c == 'k') { scanf("%d %d", &a, &b); printf("took=%d ", item(1, a, 0, b)); }
        else if (c == '?') printf("up=%d\n", fxp_up);
        else if (c == 'v') { scanf("%d %d", &a, &b); printf("v=%d\n", fxp_v[a][b]); }
        else if (c == 'c') { scanf("%d", &a); fxp_begin(); fxp_cell((u32)a); }        /* stock drew cell A */
        else if (c == 'w') { u32 w[12]; fxp_words(w); printf("w11=%u\n", w[11]); }
        else if (c == 'K') { scanf("%d", &a); host_kit = a ? 0x2000 : 0x1000; }   /* the playing kit: 0 or 1 */
        else if (c == 'f') { printf("f=%d,%d\n", kit_field[0], kit_field[1]); }
        else if (c == 'C') { scanf("%d", &a); fxp_cell((u32)a); }                     /* .. and cell A, same screen */
        else if (c == 'b') { printf("b=%d,%d\n", kit_boost[0], kit_boost[1]); }
        else if (c == 'W') { u32 w[12]; fxp_words(w); printf("w6=%u,%u\n", w[6] >> 24, w[6] & 0xFFFFFF ? 1u : 0u); }
        else if (c == 'M') { scanf("%d", &a); mtr_func_ended = (u32)a; }       /* the meter's word for the next release */
        else if (c == 'S') { scanf("%d %d", &a, &b); dlt_state = a; rvt_state = b; }   /* the TYPEs: ours 1, stock 0 */
        else if (c == 'a') { scanf("%d", &a); printf("took=%d ", item(0, a, 1, 0)); item(0, a, 0x10, 0); }   /* an arrow */
    }
    return 0;
}
"""


@pytest.fixture(scope="module")
def tap(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        pytest.skip("no host C compiler")
    d = tmp_path_factory.mktemp("tap")
    (d / "h.c").write_text(TAP)
    (d / "pre.h").write_text("extern int host_key_held(unsigned int);\nextern unsigned int host_kit;\n")
    out = d / "h"
    r = subprocess.run([cc, "-O1", "-w", "-ffp-contract=off", "-Dsection(x)=aligned(4)", _rec_base(), "-DKEY_HELD=host_key_held",
                        "-DCHR_KIT=host_kit",
                        "-include", str(d / "pre.h"), "-o", str(out), str(d / "h.c"), str(ROOT / "csrc" / "fxpage" / "fxp.c")],
                       capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr[-2000:])
    return out


def feed(tap, text):
    r = subprocess.run([str(tap)], input=text, capture_output=True, text=True, check=True)
    return r.stdout.split()


XDLY_PAGE, FDN_PAGE = "p 1 1", "p 2 1"


def test_a_func_tap_switches_the_page(tap):
    assert feed(tap, f"{XDLY_PAGE} d 17 u 17 ? ") == ["up=1"]
    assert feed(tap, f"{XDLY_PAGE} d 17 u 17 {XDLY_PAGE} d 17 u 17 ? ") == ["up=0"]
    assert feed(tap, f"{FDN_PAGE} d 17 u 17 ? ") == ["up=2"]


def test_the_tap_is_cancelled_by_anything_between(tap):
    for between, took in (("d 5 u 5", []), ("d 45 u 45", []), ("d 33 u 33", []), ("k 3 1", ["took=0"]), ("k 7 -1", ["took=0"])):
        assert feed(tap, f"{XDLY_PAGE} d 17 {between} u 17 ? ") == took + ["up=0"], between
    assert feed(tap, f"{XDLY_PAGE} d 17 d 5 u 5 u 17 ? ") == ["up=0"]           # FUNC + FX (the send pages' way in)
    assert feed(tap, f"{XDLY_PAGE} d 17 d 45 u 45 u 17 ? ") == ["up=0"]         # FUNC + a push: the mod popup


def test_the_release_that_ends_the_system_meter_is_no_tap(tap):
    """2026-11-19: FUNC tapped, then held again, shows the system meter (csrc/meter/meter.c); that hold's release ends it
    and is not a tap of its own (mtr_func_ended): the gesture's first tap switches the page once, its release not"""
    assert feed(tap, f"{XDLY_PAGE} d 17 u 17 {XDLY_PAGE} d 17 M 1 u 17 M 0 ? ") == ["up=1"]
    assert feed(tap, f"{XDLY_PAGE} d 17 u 17 {XDLY_PAGE} d 17 u 17 ? ") == ["up=0"]     # (two plain taps: back)


def test_no_page_2_on_a_stock_type_or_off_the_page(tap):
    assert feed(tap, "p 1 0 d 17 u 17 ? ") == ["up=0"]                          # the Delay page, STOCK type
    assert feed(tap, "p 0 0 d 17 u 17 ? ") == ["up=0"]                          # some other page
    # entering by FUNC + FX: FUNC down before the page is drawn, released after: no toggle
    assert feed(tap, f"d 17 d 5 u 5 {XDLY_PAGE} u 17 ? ") == ["up=0"]


def test_page_2_takes_the_knobs_and_leaves_time_to_stock(tap):
    out = feed(tap, f"{XDLY_PAGE} d 17 u 17 {XDLY_PAGE} k 1 3 k 2 5 v 0 1 v 0 2 ")
    assert out == ["took=0", "took=1", "v=63", "v=61"]        # A (TIME) passed on to stock; B SLEW 58 + 5; C untouched
    # FUNC + turn on page 2 jumps to the next of 0, the default, 127 (and is no tap)
    out = feed(tap, f"{XDLY_PAGE} d 17 u 17 {XDLY_PAGE} d 17 k 2 3 u 17 v 0 1 ? ")
    assert out == ["took=1", "v=127", "up=1"]
    out = feed(tap, f"{XDLY_PAGE} d 17 u 17 {XDLY_PAGE} d 17 k 2 -3 u 17 v 0 1 ")
    assert out == ["took=1", "v=0"]                           # down from the default: 0
    # page 1's knobs are stock's alone
    assert feed(tap, f"{XDLY_PAGE} k 2 3 v 0 1 ") == ["took=0", "v=58"]


def test_the_reverb_page_takes_all_eight(tap):
    out = feed(tap, f"{FDN_PAGE} d 17 u 17 {FDN_PAGE} k 1 2 k 2 -2 k 3 4 v 1 0 v 1 1 v 1 2 ")
    assert out == ["took=1", "took=1", "took=1", "v=66", "v=125", "v=4"]


def test_arrows_on_a_page_2_stay_among_the_page_2s(tap):
    """2026-11-20 (the User: "stays within the FUNC / no-FUNC pages: no mixing of groups"): on page 1 UP / DOWN are
    stock's (Delay -> Reverb -> Chorus); on a page 2 they go on to stock (its step) only towards a send page whose TYPE
    has a page 2 (fxp_draw then opens it), else they are taken (no step: never a page 1); FUNC + arrow stock's"""
    UP, DOWN = 11, 14
    d2, r2 = f"{XDLY_PAGE} d 17 u 17 {XDLY_PAGE}", f"{FDN_PAGE} d 17 u 17 {FDN_PAGE}"
    assert feed(tap, f"S 1 1 {XDLY_PAGE} a {DOWN} a {UP} ? ") == ["took=0", "took=0", "up=0"]      # page 1: stock's
    assert feed(tap, f"S 1 1 {d2} a {DOWN} ") == ["took=0"]                 # Delay 2 -> Reverb 2 (FDN8 / LONG)
    assert feed(tap, f"S 1 0 {d2} a {DOWN} ? ") == ["took=1", "up=1"]       # Reverb STOCK: no page 2 there, stays
    assert feed(tap, f"S 1 1 {d2} a {UP} ? ") == ["took=1", "up=1"]         # Delay is the first: stays
    assert feed(tap, f"S 1 1 {r2} a {UP} ") == ["took=0"]                   # Reverb 2 -> Delay 2 (XDLY)
    assert feed(tap, f"S 0 1 {r2} a {UP} ? ") == ["took=1", "up=2"]         # Delay STOCK: stays
    assert feed(tap, f"S 1 1 {r2} a {DOWN} ? ") == ["took=1", "up=2"]       # the Chorus has no page 2: stays
    assert feed(tap, f"S 1 1 {d2} d 17 a {DOWN} u 17 ") == ["took=0"]       # FUNC + DOWN: stock's


def test_link_has_a_word_source_for_every_packet_kind():
    """smp_tdm (csrc/sampler/link.c): every kind of packet it sends (is_cmd, is_ins, is_fxp, is_blank) has its words
    in the word select; one without it sent job data (or NULL + 0..3) as that packet's words (326ff17f's bug)"""
    import re
    src = (ROOT / "csrc" / "sampler" / "link.c").read_text()
    body = src[src.index("void smp_tdm(u32 h)"):]
    body = body[:body.index("smp_tdm_sent++;")]
    kinds = re.findall(r"\bint (is_\w+) = ", body)
    kinds = [k for k in kinds if k != "is_rt"]                  # (a kind of command: is_cmd := is_rt || ..., its words are cw[])
    # 2026-11-21 (cf-asm b2609b7b): the words are written by hooks.S tdm_units from one source picked per packet
    # (`const u32 *src = ...`); a blank packet sends no words (`u32 nn = is_blank ? 0u : ...`)
    sel = re.search(r"const u32 \*src = (.*?);", body, re.S).group(1)
    nn = re.search(r"u32 nn = (.*?);", body, re.S).group(1)
    assert "is_fxp" in kinds and "is_blank" in kinds
    assert re.match(r"\s*is_blank \? 0u? :", nn), f"a blank packet sends words: {nn!r}"
    for k in kinds:
        if k != "is_blank":
            assert k in sel, f"{k}: no word source in {sel!r}"


def test_the_mirror_page_is_not_written_and_nothing_goes_at_power_on():
    import re
    src = (ROOT / "csrc" / "sampler" / "link.c").read_text()
    body = src[src.index("void smp_tdm(u32 h)"):]
    body = body[:body.index("smp_tdm_sent++;")]
    assert "DIR + FXP_OFFSET" not in body                       # the mirror is the checksummed image
    assert "fxp_seen_gen = 0;" in body                         # no send at power-on (zero at load: BSS)
    assert "fxp_active()" in body


ACTIVE = r"""
/* cv_fill lives in csrc/waverider/page.c (the firmware's one rectangle fill, 2026-11-17); the page's drawing is
 * never run here, so a stand-in only links it (as test_inserts_c) */
void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on) { (void)cv; (void)x0; (void)y0; (void)x1; (void)y1; (void)on; }
/* csrc/waverider/dots.c: the page dots' column (the send pages add one dot) */
int wr_dots_read(void *c, int *at) { (void)c; *at = 0; return 3; }
void wr_dots_draw(void *c, int n, int at) { (void)c; (void)n; (void)at; }
/* (2026-12-05) one copy in the chunk outside fxp.c (room): waverider/md_page.c's wg_label; the page is never drawn here,
 * so a stand-in only links it (as test_inserts_c, 19b67659) */
void wg_label(void *c, int s, const char *name) { (void)c; (void)s; (void)name; }

#include <stdio.h>
typedef unsigned int u32;
typedef unsigned char u8;
/* the kit wishes record (csrc/wishes): no kit has a field here */
volatile u32 wish_edits = 0;
int wish_get(u32 item, u32 tag, unsigned char *out, u32 max) { return -1; }
int wish_put(u32 item, u32 tag, const unsigned char *v, u32 vlen) { return 0; }
u32 host_kit = 0x1000;

int smp_overlay_dirty = 0;
int dlt_state = -1, rvt_state = -1;     /* csrc/xdly/ui.c, csrc/fdn8/ui.c: the send pages' TYPE is ours (1) */
u32 ins_edits = 0;
u32 mtr_func_ended = 0;                 /* csrc/meter/meter.c: this FUNC release ended the system meter */
int smp_values_held(void) { return 0; }
/* (2026-11-21, fx-icons) the FX icons' neighbours (csrc/msel/msel.c): no icon, INSERT SEL never up here */
const unsigned char *msel_icon_of(int kind, int type) { (void)kind; (void)type; return 0; }
const unsigned char *msel_fx_icon(int type) { (void)type; return 0; }
int isel_up(void) { return 0; }
void isel_draw(void *c) { (void)c; }
const char *mu_fxp(int page, int place, int k) { return 0; }
/* (2.2.0) csrc/cmp3/cmp3.c: CMP3's module, absent here (every op "not handled", as cf_stub) */
int cmp3_hook(u32 op, u32 a, u32 b) { (void)op; (void)a; (void)b; return 0; }
extern void fxp_defaults(void);
extern void fxp_set_record(const u8 *f);
extern int fxp_active(void);
int main(void)
{
    fxp_defaults();
    printf("%d ", fxp_active());
    u8 f[16] = {0, 58, 61, 127, 64, 0, 0, 0, 64, 127, 0, 0, 0, 0, 0, 0};
    fxp_set_record(f);
    printf("%d ", fxp_active());
    f[2] = 60;
    fxp_set_record(f);
    printf("%d ", fxp_active());
    f[2] = 61; f[10] = 5;
    fxp_set_record(f);
    printf("%d\n", fxp_active());
    return 0;
}
"""


def test_active_means_not_at_the_defaults(tmp_path):
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        pytest.skip("no host C compiler")
    (tmp_path / "h.c").write_text(ACTIVE)
    (tmp_path / "pre.h").write_text("extern unsigned int host_kit;\n")
    r = subprocess.run([cc, "-O1", "-w", "-Dsection(x)=aligned(4)", _rec_base(), "-DCHR_KIT=host_kit", "-include", str(tmp_path / "pre.h"),
                        "-o", str(tmp_path / "h"), str(tmp_path / "h.c"),
                        str(ROOT / "csrc" / "fxpage" / "fxp.c")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    out = subprocess.run([str(tmp_path / "h")], capture_output=True, text=True, check=True).stdout.split()
    assert out == ["0", "0", "1", "1"]


CHORUS_PAGE = "c 105"                                       # stock drew the Chorus page's DPTH cell


def test_the_chorus_page_takes_knob_e_for_its_type(tap):
    """2026-11-12: the Chorus page's TYPE on E (knob 5): right JUNO, left STOCK, in the playing kit's wishes record
    (tag 0x0101; STOCK removes the field); the twelfth word carries it (0 until then); E is stock's (nothing there)
    off the Chorus page, and the other knobs stay stock's on it"""
    assert feed(tap, "w ") == ["w11=0"]
    assert feed(tap, f"{CHORUS_PAGE} k 5 1 f w ") == ["took=1", "f=1,-1", "w11=1"]
    assert feed(tap, f"{CHORUS_PAGE} k 5 1 {CHORUS_PAGE} k 5 -2 f w ") == ["took=1", "took=1", "f=-1,-1", "w11=0"]
    assert feed(tap, f"{CHORUS_PAGE} k 1 3 k 2 -3 k 6 2 f ") == ["took=0", "took=0", "took=0", "f=-1,-1"]
    assert feed(tap, "c 113 k 5 1 f ") == ["took=0", "f=-1,-1"]                # the Delay page: not ours
    assert feed(tap, f"{CHORUS_PAGE} c 0 k 5 1 f ") == ["took=0", "f=-1,-1"]   # the page left


def test_the_chorus_type_follows_the_playing_kit(tap):
    """JUNO set on kit 0; kit 1 plays STOCK (no field); back on kit 0, JUNO again: TYPE is the kit's, not the project's"""
    assert feed(tap, f"{CHORUS_PAGE} k 5 1 w K 1 w K 0 w f ") == ["took=1", "w11=1", "w11=0", "w11=1", "f=1,-1"]
    assert feed(tap, f"K 1 {CHORUS_PAGE} k 5 1 f K 0 w ") == ["took=1", "f=-1,1", "w11=0"]


REVERB_PAGE = "c 123"                                       # stock drew the Reverb page's PRE cell


def test_the_reverb_page_takes_knob_h_for_its_boost(tap):
    """2026-12-23 (the User: "we have knob H that is not used", "0 +12db ... increments of 3db"; then "the button moves too
    fast, it should move like other buttons"): the Reverb page's H (knob 8) is BOOST, a knob 0..127 like the others, its
    five steps (0 .. +12 dB) bands of it (knob * 5 >> 7), held at both ends, in the playing kit's wishes record (tag 0x0102;
    0 removes the field); the Reverb engine's change word carries the step in its high byte, its low part never 0"""
    assert feed(tap, "W ") == ["w6=0,1"]
    assert feed(tap, f"{REVERB_PAGE} k 8 1 b W ") == ["took=1", "b=1,-1", "w6=0,1"]            # a click: still 0 dB
    assert feed(tap, f"{REVERB_PAGE} k 8 25 b W ") == ["took=1", "b=25,-1", "w6=0,1"]          # band 0 ends at 25
    assert feed(tap, f"{REVERB_PAGE} k 8 26 b W ") == ["took=1", "b=26,-1", "w6=1,1"]          # +3 dB from 26
    out = feed(tap, f"{REVERB_PAGE} k 8 100 k 8 30 b W ")
    assert out == ["took=1"] * 2 + ["b=127,-1", "w6=4,1"]                      # +12 dB at most, the knob held at 127
    out = feed(tap, f"{REVERB_PAGE} k 8 60 k 8 -20 k 8 -50 b W ")
    assert out == ["took=1"] * 3 + ["b=-1,-1", "w6=0,1"]                       # back to 0 dB: no field
    assert feed(tap, f"{REVERB_PAGE} k 1 3 k 7 1 b ") == ["took=0", "took=0", "b=-1,-1"]   # the other knobs stock's
    assert feed(tap, f"{CHORUS_PAGE} k 8 1 b ") == ["took=0", "b=-1,-1"]        # H is stock's off the Reverb page
    assert feed(tap, f"{REVERB_PAGE} c 0 k 8 1 b ") == ["took=0", "b=-1,-1"]    # the page left


def test_the_boost_is_the_kits_and_page_2_keeps_its_h(tap):
    """BOOST follows the playing kit (kit 1 has no field: 0 dB); on the Reverb page 2 (FDN8 / LONG, a FUNC tap) H is
    page 2's empty place, not BOOST"""
    assert feed(tap, f"{REVERB_PAGE} k 8 30 k 8 30 W K 1 W K 0 W b ") == ["took=1", "took=1", "w6=2,1", "w6=0,1",
                                                                          "w6=2,1", "b=60,-1"]
    out = feed(tap, f"{FDN_PAGE} d 17 u 17 {FDN_PAGE} C 123 k 8 1 b ")
    assert out == ["took=1", "b=-1,-1"]                     # (page 2 takes the knob: its H has no parameter)


def test_a_boost_alone_makes_the_words_go(tmp_path):
    """fxp_active: BOOST off 0 dB is a value the DSP needs, so the link sends the words (every other value default)"""
    src = (ROOT / "csrc" / "fxpage" / "fxp.c").read_text(encoding="utf-8")
    assert "return chr_get() | rvb_get();" in src
