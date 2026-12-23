"""Write test/data/fxports_golden.npz: Optimist's own C for the effects the FX 1/3 swaps took from it (2026-12-12,
fx-ports; the User's own code, GPL-3.0-only), compiled and run on the host at its own rate (44.1 kHz) with its integers,
so the tests can hold dnfw.inserts.ref's RECT / FLNG / FILT and postref's WIDE AP to it without Optimist's tree
(docs/design/effects/fx-ports-plan.md "A reference per effect").

    python scripts/gen_fxports_golden.py [OPTIMIST_ROOT]

The functions are taken from Optimist's sources as they are (each by its name, the text between its braces), with the
few shims they need (AINL, clamp, the tables from Optimist's tools/gen_tables.py formulas):
  - FLNG: insfx.c ifx_fl_side (its share full; feedback 0 and 14144 = 0.43, Q15), a -20 dBFS signal, 0.44 s from the
    phase FL_PH0;
  - FILT: fx.c tflt_block + tflt_run (TFLT_FINE) with dsp.c tsvf_coef, reso 40 and 60: off, LP at v -34, HP at v +36,
    back to 0 (the glide open, then off); the input at sh 3;
  - WIDE AP: insfx.c ifx_width (WIDE_FINE) at amount 127: its d (= y - x) of a -20 dBFS signal, sh 4, from the phase of
    block 3000 (the sweep near its middle);
  - RECT: insfx.c ifx_drive's RECT lines (r from the amount, the blend), over u -32767 .. 32767 and the amounts 0 .. 64.
Out: int32 (each case's own scale, in the arrays' names), the sources' sha256.
"""

from __future__ import annotations

import hashlib
import math
import pathlib
import re
import subprocess
import sys
import tempfile

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "test" / "data" / "fxports_golden.npz"
FS = 44100
CTL = 32
FL_BLOCKS, FILT_BLOCKS, WD_BLOCKS = 600, 170, 400
FL_PH0 = 0x40000000                                 # FLNG's phase at the start: the triangle at 1/2 (d 63 at 44.1 kHz)
WD_BLOCK0 = 3000
FL_FBK = (0, 14144)
FILT_RESO = (40, 60)
FILT_SH, WD_SH, FL_SH = 3, 4, 2
FILT_V = [(0, 10), (-34, 50), (36, 50), (0, 60)]           # (knob - 64, blocks)


def tables() -> str:
    """LFO_INC, SVF_G, TANH_Q15 by Optimist's tools/gen_tables.py formulas (FS 44.1 kHz, CTL 32)"""
    hz = [0.05 * (800 ** (v / 127)) for v in range(128)]
    inc = [int(h * CTL / FS * 2 ** 32) for h in hz]
    fc = [30.0 * ((16000 / 30) ** (v / 127)) for v in range(128)]
    g = [int(4096 * math.tan(math.pi * min(f, 0.45 * FS) / FS)) for f in fc]
    th = [int(32767 * math.tanh(i / 256 * 2)) for i in range(257)]

    def arr(ctype, name, vals):
        return f"static const {ctype} {name}[{len(vals)}] = {{{', '.join(str(v) for v in vals)}}};"
    return "\n".join([arr("uint32_t", "LFO_INC", inc), arr("uint16_t", "SVF_G", g), arr("int16_t", "TANH_Q15", th)])


def lfo_inc(rate: int) -> int:
    """Optimist's IFX_INC(rate): LFO_INC[rate] >> CTL_LOG2, a sample's phase step"""
    return int(0.05 * (800 ** (rate / 127)) * CTL / FS * 2 ** 32) >> 5


def func(src: str, name: str) -> str:
    """the definition of NAME in SRC: from the start of its line to its closing brace"""
    m = re.search(r"^[^\n;{}]*\b" + re.escape(name) + r"\([^;{]*\)\s*(/\*.*?\*/\s*)?\{", src, re.M)
    assert m, name
    k, depth = src.index("{", m.start()), 0
    for j in range(k, len(src)):
        depth += {"{": 1, "}": -1}.get(src[j], 0)
        if depth == 0:
            return src[m.start():j + 1]
    raise AssertionError(name)


def typedef(src: str, name: str) -> str:
    m = re.search(r"typedef struct \{[^}]*\} " + re.escape(name) + ";", src)
    assert m, name
    return m.group(0)


def array(src: str, name: str) -> str:
    m = re.search(r"static const \w+ " + re.escape(name) + r"\[\w+\] = \{[^}]*\};", src)
    assert m, name
    return m.group(0)


def rect_lines(src: str) -> str:
    """ifx_drive's RECT: its r (from the amount) and its blend, as the source has them"""
    r = re.search(r"r = \(a > 64 \? 64 : a\) << 9;", src)
    body = re.search(r"\(FELUCCA_INS_RECT && shp == IFX_RECT\) \{\n(.*?)\n\s*y = softclip\(y\);", src, re.S)
    assert r and body
    return r.group(0) + "\n" + body.group(1)


HEAD = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define AINL static inline
#define HOT
#define FAST2(x)
#define FELUCCA_TFLT_FINE 1
#define CTL_LOG2 5
#define IFX_AP 4u
#define IFX_SLOPE 256
#define IFX_WD_RATE 13
#define IFX_FL_LEN 256u
#define IFX_FL_RATE 31
#define IFX_QUIET 64u
#define IFX_WD_MAX 3000000
#define IFX_INC(r) (LFO_INC[r] >> CTL_LOG2)
#define IFX_WD_AP(px, py, c, x, sh) ifx_ap_w(px, py, c, clamp(x, -IFX_WD_MAX, IFX_WD_MAX))
typedef int64_t tflt_acc_t;
static inline int32_t clamp(int32_t v, int32_t lo, int32_t hi) { return v < lo ? lo : v > hi ? hi : v; }
static inline int fx_any(const int32_t *b, uint32_t n) { for (uint32_t i = 0; i < n; i++) if (b[i]) return 1; return 0; }
"""

MAIN = r"""
static int32_t rect_blend(int32_t u, int32_t a)
{
    int32_t y, r;
    RECT_LINES
    return y;
}
int main(int argc, char **argv)
{
    static int32_t buf[32], d[32];
    int32_t v;
    const char *mode = argv[1];
    if (!strcmp(mode, "rect")) {
        for (int32_t a = 0; a <= 64; a++)
            for (int32_t u = -32767; u <= 32767; u += 127) {
                int32_t y = rect_blend(u, a);
                fwrite(&y, 4, 1, stdout);
            }
        return 0;
    }
    int32_t arg = argc > 2 ? atoi(argv[2]) : 0;
    static int16_t line[2 * IFX_FL_LEN];
    ifx_fl_t fl;
    memset(&fl, 0, sizeof fl);
    fl.line = line;
    uint32_t ph = FL_PH0, wp = 0;
    int32_t w = 32768;
    tflt_t f;
    memset(&f, 0, sizeof f);
    ifx_wd_t wd;
    memset(&wd, 0, sizeof wd);
    wd.ph = (uint32_t)(argc > 3 ? strtoul(argv[3], 0, 10) : 0);
    while (fread(&v, 4, 1, stdin) == 1 && fread(buf, 4, 32, stdin) == 32) {
        if (!strcmp(mode, "flng")) {
            ifx_fl_side(&fl, 0, buf, 32, FL_SH, 32768, arg, &ph, &w, &wp);
            fwrite(buf, 4, 32, stdout);
        } else if (!strcmp(mode, "filt")) {
            tsvf_t c;
            if (tflt_block(&f, v, &c, arg))
                tflt_run(&f, &c, buf, 32, 0, FILT_SH);
            fwrite(buf, 4, 32, stdout);
        } else {
            memset(d, 0, sizeof d);
            ifx_width(&wd, 127, buf, d, 32, WD_SH);
            fwrite(d, 4, 32, stdout);
        }
    }
    return 0;
}
"""


def golden_input(n: int, scale: float) -> np.ndarray:
    """the int32 test signal at -20 dBFS of SCALE: two detuned saws and a sine (gen_juno_golden's mix, 0.1 peak)"""
    t = np.arange(n, dtype=np.float64) / FS

    def saw(f: float) -> np.ndarray:
        return 2.0 * ((t * f) % 1.0) - 1.0
    x = 0.22 * saw(220.0) + 0.18 * saw(331.5) + 0.15 * np.sin(2 * np.pi * 97.0 * t)
    x = x / np.max(np.abs(x)) * 0.1
    return np.round(x * scale).astype(np.int32)


def run(exe: pathlib.Path, args: list[str], knobs: list[int], x: np.ndarray) -> np.ndarray:
    blocks = x.reshape(-1, 32)
    stream = b"".join(np.int32(k).tobytes() + b.astype("<i4").tobytes() for k, b in zip(knobs, blocks))
    out = subprocess.run([str(exe)] + args, input=stream, capture_output=True, check=True).stdout
    return np.frombuffer(out, "<i4").copy()


def main(argv: list[str]) -> int:
    root = pathlib.Path(argv[0] if argv else pathlib.Path.home() / "GitHub" / "optimist") / "firmware/src"
    files = {k: root / p for k, p in (("insfx", "fx/insfx/insfx.c"), ("fx", "fx/fx.c"), ("dsp", "dsp/dsp.c"))}
    src = {k: p.read_text() for k, p in files.items()}
    ins, fx, dsp = src["insfx"], src["fx"], src["dsp"]
    parts = [HEAD.replace("FL_SH", str(FL_SH)), tables(),
             func(dsp, "mulq15"), func(dsp, "mulq16"), func(dsp, "softclip"), typedef(dsp, "tsvf_t"),
             func(dsp, "tsvf_coef_k"), func(dsp, "tsvf_coef"),
             func(ins, "ifx_mix"), func(ins, "ifx_tri"), func(ins, "ifx_zero"), func(ins, "ifx_quiet"),
             array(ins, "IFX_PH_A"), func(ins, "ifx_ap_coef"), func(ins, "ifx_ap_w"),
             typedef(ins, "ifx_wd_t"), func(ins, "ifx_width"),
             typedef(ins, "ifx_fl_t"), func(ins, "ifx_fl_side"),
             typedef(fx, "tflt_t"), func(fx, "tflt_clear"), func(fx, "tflt_tick_e"), func(fx, "tflt_block"),
             func(fx, "tflt_run"),
             MAIN.replace("RECT_LINES", rect_lines(ins)).replace("FL_SH", str(FL_SH)).replace("FL_PH0", f"{FL_PH0}u").replace("FILT_SH", str(FILT_SH))
             .replace("WD_SH", str(WD_SH))]
    out: dict[str, np.ndarray] = {}
    with tempfile.TemporaryDirectory() as tmp:
        c, exe = pathlib.Path(tmp) / "host.c", pathlib.Path(tmp) / "host"
        c.write_text("\n\n".join(parts) + "\n")
        subprocess.run(["cc", "-O2", "-std=gnu11", "-w", "-o", str(exe), str(c)], check=True)
        n = 32 * FL_BLOCKS
        out["fl_in"] = golden_input(n, 32768 << FL_SH)
        for fb in FL_FBK:
            out[f"fl_out_{fb}"] = run(exe, ["flng", str(fb)], [0] * FL_BLOCKS, out["fl_in"])
        knobs = [v for v, nb in FILT_V for _ in range(nb)]
        assert len(knobs) == FILT_BLOCKS
        out["ft_in"] = golden_input(32 * FILT_BLOCKS, 32768 << FILT_SH)
        out["ft_knobs"] = np.array(knobs, np.int32)
        for reso in FILT_RESO:
            out[f"ft_out_{reso}"] = run(exe, ["filt", str(reso)], knobs, out["ft_in"])
        out["wd_in"] = golden_input(32 * WD_BLOCKS, 32768 << WD_SH)
        ph0 = (WD_BLOCK0 * 32 * lfo_inc(13)) & 0xFFFFFFFF
        out["wd_d"] = run(exe, ["wide", "0", str(ph0)], [0] * WD_BLOCKS, out["wd_in"])
        rect = subprocess.run([str(exe), "rect"], capture_output=True, check=True).stdout
        out["rect"] = np.frombuffer(rect, "<i4").reshape(65, -1).copy()
    out["consts"] = np.array([FL_SH, FILT_SH, WD_SH, WD_BLOCK0, lfo_inc(13), lfo_inc(31), FL_PH0], np.int64)
    out["sha256"] = np.array([f"{k} {hashlib.sha256(files[k].read_bytes()).hexdigest()}" for k in sorted(files)])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, **out)
    print(f"{OUT}: {', '.join(f'{k} {v.shape}' for k, v in out.items())}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
