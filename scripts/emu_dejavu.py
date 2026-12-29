"""Digiwerk's Deja vu LFO waves (WAVE 14..23) on the build, in the ColdFire emulator (docs/design/modulation/dejavu-tm.md).

    emu_dejavu.py --build BUILD.syx [--snapshot SNAP] [--frames N] [--json OUT]

Voice row 0's LFO1 through the frame's own path (the smoother, then the build's mod_eval: lfo_fast, which calls
dv_wave_s for WAVE 14..23 and dv_quant_s at the first route's DEST write), as emu_lfowaves.py runs it.

loop      FREQ (not a tuning row), DEP a quarter: on DV-F (14) and every scale wave each LFO step holds one of the
          loop's values: MODE 0 (a loop of 2) gives exactly 2 values, MODE 2 (8) at most 8 and the steps repeat every
          8; SPH 64 never changes the loop, SPH 0 always does (more than 2 values on MODE 0). On FREQ the scale
          waves play DV-F's values (no rounding off a tuning row). Between half-rate turns the value holds. The
          control: WAVE 13 (WTB3, what main plays for 14..23: lfowaves' clamp) fails the loop checks, and runs no
          Deja vu step (the counter dv_steps).
scale     a WAVETONE track (its kit type byte 1), DEST TUN1 (25), DEP full: on PMAJ .. OCTA (16..22) every value on
          the semitone grid (TUNE 0 = 0x4000, 256 a semitone) and in the wave's scale from TUNE 0; KEY (23) on the
          grid. The controls: DV-F on TUN1 is off the grid, PMAJ with the track's type 4 (MIDI) too.
names     the three WAVE records' formatter and the short-name twin's: DV-F .. KEY for 14..23, lfowaves' names for
          7..13 unchanged; WAVE's max 23 in records 79, 89, 99.
Last line PASS or FAIL.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_modulation as M                                      # noqa: E402

FREQ, TUN1 = 67, 25
DV_F, PMAJ, KEY = 14, 16, 23
NAMES = ["DV-F", "DV-T", "PMAJ", "PMIN", "HIRA", "WTON", "DORI", "LYDI", "OCTA", "KEY"]
SHORT = ["DVF", "DVT", "MAJ", "MIN", "HIR", "WTN", "DOR", "LYD", "OCT", "KEY"]
SCALES = (0x295, 0x4A9, 0x18D, 0x555, 0x6AD, 0xAD5, 0x6DB)     # PMAJ PMIN HIRA WTON DORI LYDI OCTA from TUNE 0
WAVE_RECS = (79, 89, 99)
SHORT_FMT = (0x401D1B7C, 0x401D1D98)
QUARTER = 0x5000

checks: list[tuple[str, bool, str]] = []


def check(what: str, ok: bool, detail: str = "") -> None:
    checks.append((what, bool(ok), detail))
    print(("  ok    " if ok else "  FAIL  ") + what + (f" -- {detail}" if detail else ""), flush=True)


def run(build, snapshot, sym, wave, frames, dest=FREQ, mode=0, sph=0x4000, dep=QUARTER, mtype=None):
    """-> (the values LFO1 leaves in DEST each frame, the Deja vu steps the build ran)"""
    m = M.machine(build, snapshot)
    frac = m.alloc(len(M.SET_FRAC))
    m.write(frac, M.SET_FRAC)
    m.flush()
    m.call(frac)
    if mtype is not None:                           # voice row 0's track: its machine type in the playing kit
        t = m.read(M.OWNER, 4)[3] & 15
        m.write(m.long(M.KIT) + 52 + 1163 * t + 0xDE, bytes([mtype]))
    v, s = 0, M.slot
    setting = {s(1, "SPD"): 0x7000, s(1, "MULT"): 6 << 8, s(1, "FADE"): 0x4000, s(1, "DEST"): dest << 8,
               s(1, "WAVE"): wave << 8, s(1, "SPH"): sph, s(1, "MODE"): mode << 8, s(1, "DEP"): dep,
               s(2, "DEP"): 0x4000, s(3, "DEP"): 0x4000, dest: 0x4000}
    for sl, val in setting.items():
        M.w16(m, M.SRC + 2 * M.idx(v, sl), val)
        m.write(M.STATE + 4 * M.idx(v, sl), struct.pack(">I", val << 16))
        M.w16(m, M.OUT + 2 * M.idx(v, sl), val)
    m.flush()
    rate = m.long(M.RATE)
    o1, o2 = m.alloc(256), m.alloc(256)
    steps0 = m.long(sym["dv_steps"])
    out = []
    for _ in range(frames):
        m.call(M.SMOOTHER, M.SRC)
        m.call(sym["mod_eval"], M.OUT, rate, 1, 1, o1, o2, 0, limit=2_000_000)
        out.append(M.u16(m, M.OUT + 2 * M.idx(v, dest)))
    return out, m.long(sym["dv_steps"]) - steps0


def runs_of(seq: list[int]) -> list[int]:
    """the values in order, one per run of equal frames"""
    return [x for k, x in enumerate(seq) if k == 0 or seq[k - 1] != x]


def repeats(steps: list[int], p: int) -> bool:
    tail = steps[1:]                                # (the first run may be the start value)
    return len(tail) >= 2 * p and all(tail[k] == tail[k + p] for k in range(len(tail) - p))


def scenario_loop(a, sym, rep):
    seqs, counts = {}, {}
    for w in (DV_F, 13) + tuple(range(PMAJ, KEY + 1)):
        for mode in (0, 2):
            seqs[(w, mode)], counts[(w, mode)] = run(a.build, a.snapshot, sym, w, a.frames, mode=mode)
    s0, _ = run(a.build, a.snapshot, sym, DV_F, a.frames, mode=0, sph=0)
    bad = [k for k, q in seqs.items() if any(x > 0x7F00 for x in q)]
    check("every value in 0..0x7f00", not bad, f"{bad}")
    two = runs_of(seqs[(DV_F, 0)])
    check("DV-F, MODE 0 (a loop of 2), SPH 64: exactly 2 values, alternating", len(set(two[1:])) == 2
          and repeats(two, 2), f"{len(two)} steps, values {sorted(set(two))[:6]}")
    eight = runs_of(seqs[(DV_F, 2)])
    check("DV-F, MODE 2 (a loop of 8), SPH 64: at most 8 values, at least 4, the steps repeating every 8",
          4 <= len(set(eight[1:])) <= 8 and repeats(eight, 8), f"{len(eight)} steps, {len(set(eight))} values")
    check("DV-F, MODE 0, SPH 0 (always new): more than 2 values", len(set(runs_of(s0))) > 2,
          f"{len(set(runs_of(s0)))} values")
    same = [w for w in range(PMAJ, KEY + 1) if seqs[(w, 0)] != seqs[(DV_F, 0)] or seqs[(w, 2)] != seqs[(DV_F, 2)]]
    check("on FREQ (not a tuning row) PMAJ .. KEY play DV-F's values", not same, f"differ: {same}")
    check("Deja vu steps ran for 14..23", all(counts[(w, md)] > 0 for (w, md) in counts if w != 13),
          str({f"{w}/{md}": n for (w, md), n in counts.items()}))
    ctl = runs_of(seqs[(13, 2)])
    check("the control, WAVE 13 (what main plays for 14..23): fails the loop check, no Deja vu step",
          not (len(set(ctl[1:])) <= 8 and repeats(ctl, 8)) and counts[(13, 0)] == 0 and counts[(13, 2)] == 0,
          f"{len(set(ctl))} values")
    if M.halfrate_in():
        held = [k for k, q in seqs.items() if not all(q[i] == q[i - 1] for i in range(2, len(q), 2))]
        check("half-rate LFOs: between turns the value holds", not held, f"moved: {held}")
    rep["loop"] = {"dvf_mode0": two[:8], "dvf_mode2_steps": len(eight)}


def on_grid(seq):
    return all((x - 0x4000) % 256 == 0 for x in seq)


def scenario_scale(a, sym, rep):
    got = {}
    for w in range(PMAJ, KEY + 1):
        q, _ = run(a.build, a.snapshot, sym, w, a.frames, dest=TUN1, mode=3, dep=M.TOP, mtype=1)
        got[w] = q
        if w < KEY:
            cls = SCALES[w - PMAJ]
            off = sorted({x for x in q if (x - 0x4000) % 256 or not cls >> (((x - 0x4000) // 256) % 12) & 1})
            check(f"WAVETONE TUN1, WAVE {w} ({NAMES[w - DV_F]}): every value a note of its scale",
                  not off and len(set(q)) >= 3, f"{len(set(q))} values, off the scale {[hex(x) for x in off[:4]]}")
        else:
            check("WAVETONE TUN1, KEY: every value on the semitone grid", on_grid(q) and len(set(q)) >= 3,
                  f"{len(set(q))} values")
    dvf, _ = run(a.build, a.snapshot, sym, DV_F, a.frames, dest=TUN1, mode=3, dep=M.TOP, mtype=1)
    check("the control: DV-F on TUN1 is not rounded (off the grid)", not on_grid(dvf))
    midi, _ = run(a.build, a.snapshot, sym, PMAJ, a.frames, dest=TUN1, mode=3, dep=M.TOP, mtype=4)
    check("the control: PMAJ on a MIDI track (type 4) is not rounded", not on_grid(midi))
    rep["scale"] = {str(w): sorted({(x - 0x4000) // 256 for x in q}) for w, q in got.items()}


def scenario_names(a, sym, rep):
    from unicorn.m68k_const import UC_M68K_REG_A0 as A0
    m = M.machine(a.build, a.snapshot)
    buf = m.alloc(32)

    def text(fn, v):
        m.write(buf, bytes(32))
        M.guest(m, fn, v, buf)
        return m.read(buf, 16).split(b"\0")[0].decode("latin1")
    lw = json.loads((HERE.parent / "src/dnfw/mods/lfowaves_code.json").read_text())["waves"]
    for rid in WAVE_RECS:
        rec = M.RECORDS + 60 * rid
        fmt = struct.unpack(">I", m.read(rec + 0x34, 4))[0]
        new = [text(fmt, w << 8) for w in range(DV_F, KEY + 1)]
        old = [text(fmt, w << 8) for w in range(7, DV_F)]
        check(f"record {rid}: WAVE 14..23 named DV-F .. KEY", new == NAMES, f"{new}")
        check(f"record {rid}: lfowaves' 7..13 named as before", [x.upper() for x in old] == [n.upper() for n in lw]
              or all(n.upper() in x.upper() for x, n in zip(old, lw)), f"{old}")
    for site in SHORT_FMT:
        fn = struct.unpack(">I", m.read(site, 4))[0]
        got = [text(fn, w << 8) for w in range(DV_F, KEY + 1)]
        check(f"the short name ({site:#x}): DVF .. KEY", got == SHORT, f"{got}")
    # (2.2.0) the list popup's names (popup_stock.c wpop_stock_name, LFO 1..3's and LFO 4's WAVE lists): our formatter
    # taken as a stock one (it refused code outside the OS image, and then called through 0)
    fn = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]["wpop_stock_name"]
    for rid in WAVE_RECS:
        got = []
        for w in (0, 13, DV_F, KEY):
            m.call(fn, w, rid)                          # (a pointer: gcc returns it in a0)
            p = m.uc.reg_read(A0) & 0xFFFFFFFF
            got.append(m.read(p, 16).split(b"\0")[0].decode("latin1") if p else None)
        check(f"record {rid}: the list popup names WAVE 14 and 23 DV-F and KEY, 0 and 13 as the formatter",
              got[2:] == ["DV-F", "KEY"] and got[0] == text(struct.unpack(">I", m.read(M.RECORDS + 60 * rid + 0x34, 4))[0], 0)
              and (got[1] or "").upper() == lw[-1].upper(), f"{got}")
    tops = [m.read(M.RECORDS + 60 * rid + 0x0E, 1)[0] for rid in WAVE_RECS]
    check("WAVE's max is 23 in records 79, 89, 99 (lfowaves' 13 raised)", tops == [KEY] * 3, f"{tops}")
    rep["names"] = {"tops": tops}


def frame_cost(build, snapshot, sym, wave, dest, mtype=1, frames=8):
    """(a measurement, not a check: --scenario cost) the most instructions of the frame's mod_eval over FRAMES frames,
    all 16 voice rows' LFO1..3 on WAVE aimed at DEST, full depth, every track's machine type MTYPE, the matrix's share
    out (emu_modulation.eval_cost's way)"""
    m = M.machine(build, snapshot)
    frac = m.alloc(len(M.SET_FRAC))
    m.write(frac, M.SET_FRAC)
    m.flush()
    m.call(frac)
    kit = m.long(M.KIT)
    for t in range(16):
        m.write(kit + 52 + 1163 * t + 0xDE, bytes([mtype]))
    for v in range(16):
        for k in (1, 2, 3):
            for f, val in (("SPD", 0x7F00), ("MULT", 11 << 8), ("FADE", 0x4000), ("DEST", dest << 8), ("WAVE", wave << 8),
                           ("SPH", 0), ("MODE", 4 << 8), ("DEP", M.TOP)):
                s = M.slot(k, f)
                M.w16(m, M.SRC + 2 * M.idx(v, s), val)
                m.write(M.STATE + 4 * M.idx(v, s), struct.pack(">I", val << 16))
    m.flush()
    rate = m.long(M.RATE)
    o1, o2 = m.alloc(256), m.alloc(256)
    for _ in range(2):
        m.call(M.SMOOTHER, M.SRC)
        m.call(sym["mod_eval"], M.OUT, rate, 0xFFFF, 0, o1, o2, 0)
    worst = 0
    for _ in range(frames):
        m.call(M.SMOOTHER, M.SRC)
        _, n = m.cost(sym["mod_eval"], M.OUT, rate, 0xFFFF, 0, o1, o2, 0)
        if "mx_eval" in sym:
            _, k = m.cost(sym["mx_eval"], M.OUT)
            n -= k
        worst = max(worst, n)
    return worst


def scenario_cost(a, sym, rep):
    got = {}
    for label, wave, dest in (("WAVE 0 (TRI) on TUN1", 0, TUN1), ("WAVE 6 (RAND) on TUN1", 6, TUN1),
                              ("WAVE 13 (WTB3) on TUN1", 13, TUN1), ("DV-F on TUN1", DV_F, TUN1),
                              ("PMAJ on TUN1 (rounded)", PMAJ, TUN1), ("KEY on TUN1 (rounded)", KEY, TUN1),
                              ("PMAJ on FREQ", PMAJ, FREQ)):
        got[label] = frame_cost(a.build, a.snapshot, sym, wave, dest)
        print(f"  cost: {label}: {got[label]} instructions a frame (48 LFOs)", flush=True)
    rep["cost"] = got


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", default=M.SNAP)
    p.add_argument("--frames", type=int, default=600)
    p.add_argument("--scenario", default="names,loop,scale")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    sym = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    rep: dict = {}
    for sc in a.scenario.split(","):
        {"loop": scenario_loop, "scale": scenario_scale, "names": scenario_names, "cost": scenario_cost}[sc](a, sym, rep)
    rep["checks"] = [{"what": w, "ok": o, "detail": d} for w, o, d in checks]
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    bad = [w for w, o, _ in checks if not o]
    print("PASS" if not bad else f"FAIL: {bad[0]}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
