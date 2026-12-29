# SPDX-License-Identifier: AGPL-3.0-or-later
"""GROOVE in the ColdFire emulator (csrc/groove, docs/design/modulation/groove.md): the sequencer playing, ticked
through stock's own timer ISR as emu_jump.py does, every built step's queue time checked.

    DT2_SECTIONS=../sec112 DNFW_EMU_FLAGS='{"weakptr": false}' python -u scripts/emu_groove.py \\
        --build out/groove-build --snapshot SNAP/ui1200M.snap --scenario on [--stock] --json OUT

The playing pattern: 16 steps, stock swing 10, a trig on every step of tracks 1..4; `--per-track` makes it per track
(tracks 16, 5, 16, 16 steps at 1x, 1x, 3/4x, 3/2x). For every step a track builds, the harness reads at the hook's
address 0x400da0e0 (before it runs: stock's swing 96(%sp), the micro timing 92(%sp), %d4, %d5 the record, now, the
global position) and at the queue's insert 0x400da184 (the record and its time) and the record's base time (+ 8).

- `off`: no GROOVE field. Its trace (every queue time, base time and record) must be the same as `--stock`'s.
- `on`: [PTN] held + [TEMPO] opens the page (gr_opens, a screen), knob F to S62, knob G DRIFT +20, [NO] closes; then
  PLAY. Every step's time must be dnfw.groove.offset's (in stock swing's place), at least one step must move off
  stock's time, and the negative control must fail: the same trace checked against a wrong groove (S54) must
  mismatch. At the end the page again, F back to OFF: no table (gr_cur 0).
- `clamp`: `--per-track`, the field put through wish_put directly: LEN 2, weights 1 and 95 (the second step nearly a
  step early), so the clamp (never before now) is reached (gr_clamped > 0), checked as `on`.

Prints one JSON line `emu_groove <scenario>: {...}` with `pass`; `--json` keeps it with the trace.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from emulib import bounded
from emulib.cpu import kept
from emulib.image import differences
from emulib.machine import Machine
from emulib.panel import NO, Panel
from dnfw import groove as G

PLAY, PTN, TEMPO = (2, 3), (2, 6), (1, 0)                       # codes 20, 23, 9
KNOB_F, KNOB_G = 5, 6                                           # encoders A..H = 0..7
SEQ_ISR, SEQ_VECTOR = 0x400D99DE, 121
STACK_TOP, SENTINEL = 0x46A20000, 0x46A20400
HOOK = 0x400DA0E0                                               # the hook site (before it runs)
INSERT, QUEUE_RET = 0x40138E3C, 0x400DA18A                      # the queue's insert (record, time), the tick's call
SCHED, CALLBACK_RET = 0x40138D82, 0x400DA15A                    # the step callback's scheduler (time, fn, track)
FREE = 0x40138CEC                                               # stock's free of a record
P0, PSTRIDE = 0x4121998C, 122478
LEN, MODE, SCALE, SWING, TRK, TLEN = 122196, 122201, 122202, 122200, 1701, 1164
NOW, GLOBAL, GSUB, MSCALE, PLAYPAT = 0x42C4F900, 0x42C5B9D0, 0x42C5B9D4, 0x42C5B9D8, 0x42C5B9A0
FAULT_REPORTER = 0x4011ED4A
BLK_READ, BLK_WRITE = 0x4012C87A, 0x4012CA60
BLK_READY, BLK_SECTORS = 0x4461C68C, 0x4461C6B0
TRACKS = 4
ENTRIES, UI_EVERY, UI_RUN = 1600, 8, 500_000                          # ISR entries (4 a tick here: 66 steps), the UI between
STOCK_SWING = 10
PT_LEN, PT_SCALE = (16, 5, 16, 16), (2, 2, 1, 3)
ON_PRESET, WRONG_PRESET, DRIFT = 4, 2, 20                       # S62; the control S54


def s32(x: int) -> int:
    return x - (1 << 32) if x & 0x80000000 else x


def setup_pattern(m, pat: int, per_track: bool) -> None:
    m.write(pat + LEN, struct.pack(">h", 16))
    m.write(pat + MODE, bytes([1 if per_track else 0]))
    m.write(pat + SCALE, b"\x02")
    m.write(pat + SWING, bytes([STOCK_SWING]))
    for t in range(TRACKS):
        if per_track:
            m.write(pat + TRK * t + TLEN, struct.pack(">h", PT_LEN[t]))
            m.write(pat + TRK * t + TLEN + 3, bytes([PT_SCALE[t]]))
        for s in range(16):
            f = m.word(pat + TRK * t + 2 * s)
            m.write(pat + TRK * t + 2 * s, struct.pack(">H", (f | 1) & ~4 & 0xFFFF))
    m.flush()


def check(rows: list[dict], g: G.Groove | None) -> dict:
    """every paired step's queue time against dnfw.groove (G None: stock's own, swing + micro)"""
    bad, moved, n = [], 0, 0
    for r in rows:
        if r.get("time") is None:
            continue
        n += 1
        if g is None:
            off = r["v96"]
        else:
            tps = G.TPS[r["msc"]]
            off = G.offset(g, r["g"] * tps + r["gs"] + r["d4"], tps, r["d4"], r["v92"])
        base = ((r["d4"] - 1) * G.TIME_A_TICK + r["now"] + off) & 0xFFFFFFFF
        want = (base + r["v92"]) & 0xFFFFFFFF
        if want != r["time"] or base != r["base"] or r.get("cb") not in (None, want):
            bad.append(dict(t=r["t"], d4=r["d4"], g=r["g"], gs=r["gs"], want=want, got=r["time"], base=r["base"]))
        moved += off != r["v96"]
    return dict(steps=n, bad=len(bad), first_bad=bad[:4], moved=moved)


def section3(build: pathlib.Path) -> bytes:
    """the build's MAIN OS: a directory's section_3_MAIN_OS.bin, or the .syx's section 3 (as ship_gate passes it)"""
    if build.is_dir():
        return (build / "section_3_MAIN_OS.bin").read_bytes()
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    return load(read_image(build)).container.find(3).unpack()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True, help="the build (.syx), or a directory with its section_3_MAIN_OS.bin")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--scenario", required=True, choices=("off", "on", "clamp"))
    p.add_argument("--stock", action="store_true", help="install nothing: the control")
    p.add_argument("--json", default=None)
    p.add_argument("--work", default=None, help="where the screens go (default: the build directory)")
    a = p.parse_args()

    m = Machine(a.snapshot)
    uc = m.uc
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    stock = open(os.path.join(os.environ["DT2_SECTIONS"], "section_3_MAIN_OS.bin"), "rb").read()
    snap_img = pathlib.Path(a.snapshot + ".section_3_MAIN_OS.bin")
    if snap_img.exists():
        m.apply([(va, stock[va - 0x40000400:va - 0x40000400 + len(b)])
                 for va, b in differences(stock, snap_img.read_bytes()) if va + len(b) <= 0x40000400 + len(stock)])
    syms: dict[str, int] = {}
    if not a.stock:
        image = section3(pathlib.Path(a.build))
        m.apply(differences(stock, image))
        if len(image) > len(stock):
            from dnfw.mods import platform
            for va, blob in platform.runtime(image):
                m.write(va, blob)
            from emulib import attkit
            attkit.store_kit(m)
        lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
        syms = {k: v for k, v in lay.items() if k.startswith(("gr_", "wish_put"))}
    m.flush()

    disk: dict[int, bytes] = {}

    def blk(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        sector, n, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        if address == BLK_READ:
            uc.mem_write(buf, b"".join(disk.get(sector + k, bytes(512)) for k in range(n // 512)))
        else:
            data = bytes(uc.mem_read(buf, n))
            for k in range(n // 512):
                disk[sector + k] = data[512 * k:512 * k + 512]
    for va in (BLK_READ, BLK_WRITE):
        m.write(va, bytes.fromhex("70004e75"))
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    m.write(BLK_READY, struct.pack(">I", 1))
    m.write(BLK_SECTORS, struct.pack(">I", 0x3A00000))
    m.flush()
    faults: list[str] = []
    uc.hook_add(UC_HOOK_CODE, lambda u, ad, sz, us: faults.append(f"{u.reg_read(K.UC_M68K_REG_PC):#x}"),
                begin=FAULT_REPORTER, end=FAULT_REPORTER)

    png = pathlib.Path(a.work or a.build) / "groove-screens"
    panel = Panel(m, png_dir=str(png))
    panel.settle(20_000_000)

    def sym(name: str, n: int = 4) -> int | None:
        return int.from_bytes(m.read(syms[name], n), "big") if name in syms else None

    def guest(fn: int, *args: int) -> int:
        with kept(uc):
            sp = STACK_TOP - 0x100
            m.write(sp, struct.pack(">I", SENTINEL) + b"".join(struct.pack(">I", x) for x in args))
            m.write(SENTINEL, bytes.fromhex("4e714e71"))
            uc.reg_write(K.UC_M68K_REG_A7, sp)
            bounded.run(uc, m.m, fn, SENTINEL, 5_000_000)
            return uc.reg_read(K.UC_M68K_REG_D0)

    def isr() -> None:
        with kept(uc):
            sp = STACK_TOP - 0x100
            m.write(sp, struct.pack(">HHI", 0x4000 | (SEQ_VECTOR << 2), 0x2000, SENTINEL))
            m.write(SENTINEL, bytes.fromhex("4e714e71"))
            uc.reg_write(K.UC_M68K_REG_A7, sp)
            bounded.run(uc, m.m, SEQ_ISR, SENTINEL, 3_000_000)

    pat = m.long(PLAYPAT)
    setup_pattern(m, pat, a.scenario == "clamp")
    out: dict = dict(scenario=a.scenario, stock=a.stock, pattern=(pat - P0) // PSTRIDE)

    def page(turns: list[tuple[int, int]], name: str) -> None:
        panel.hold(PTN)
        panel.tap(TEMPO)
        panel.let_go(PTN)
        for enc, d in turns:
            for _ in range(abs(d)):
                m.pc = panel.panelin.encoder(m.m, panel.profile, enc, 1 if d > 0 else -1)
                panel.settle(2_000_000)
        panel.settle(20_000_000)
        panel.screen(name)
        panel.tap(NO)

    want: G.Groove | None = None
    if a.scenario == "on" and not a.stock:
        page([(KNOB_F, ON_PRESET), (KNOB_G, DRIFT)], "groove-on")
        want = G.of_preset(ON_PRESET, DRIFT)
        out["page"] = dict(opens=sym("gr_opens"), puts=sym("gr_puts"), refused=sym("gr_refused"), cur=sym("gr_cur"))
    elif a.scenario == "on":
        want = G.of_preset(ON_PRESET, DRIFT)
    elif a.scenario == "clamp":
        want = G.Groove(2, (1, 95) * 8, 0, G.CUSTOM)
        if not a.stock:
            buf = 0x46A1F000
            m.write(buf, want.encode())
            m.flush()
            out["put"] = s32(guest(syms["wish_put"], pat, G.TAG, buf, G.FIELD))
            panel.settle(20_000_000)            # the UI pass lays it out (gr_poll)
            out["page"] = dict(cur=sym("gr_cur"), layouts=sym("gr_layouts"))

    rows: list[dict] = []
    pend: dict[int, dict] = {}

    def hk(u, ad, sz, us):
        def r(n):
            return u.reg_read(getattr(K, f"UC_M68K_REG_{n}"))
        sp, d5 = r("A7"), r("D5")
        if not d5:
            return
        pend[d5] = dict(t=r("D2") & 0xFF, d4=s32(r("D4")), now=m.long(NOW), g=m.long(GLOBAL), gs=m.long(GSUB),
                        msc=m.read(MSCALE, 1)[0], v96=s32(m.long(sp + 96)), v92=s32(m.long(sp + 92)))

    # No audio interrupt runs here to take the queued records off when they are due, so stock's record pool (0x44645234)
    # is empty after ~24 steps (the step-change records take it too) and the builders make no more. So in this harness the
    # queue's insert frees what it is given at once (a jmp to stock's free, 0x40138cec) and the step callback's scheduler
    # returns at once, both for the build and for --stock; the hooks at their entries keep what they were given
    m.write(INSERT, bytes.fromhex("4ef9") + struct.pack(">I", FREE))
    m.write(SCHED, bytes.fromhex("4e75"))
    m.flush()
    cb: list[int] = []

    def hcb(u, ad, sz, us):
        sp = u.reg_read(K.UC_M68K_REG_A7)
        if m.long(sp) == CALLBACK_RET:
            cb.append(m.long(sp + 4))           # its first argument: the step's time

    def hq(u, ad, sz, us):
        sp = u.reg_read(K.UC_M68K_REG_A7)
        ret, rec, tm = struct.unpack(">III", bytes(u.mem_read(sp, 12)))
        if ret != QUEUE_RET:
            return
        row = pend.pop(rec, None) or dict(t=None)
        row.update(time=tm, base=m.long(rec + 8), rec=rec, cb=cb.pop() if cb else None)
        cb.clear()
        rows.append(row)
    uc.hook_add(UC_HOOK_CODE, hk, begin=HOOK, end=HOOK)
    uc.hook_add(UC_HOOK_CODE, hcb, begin=SCHED, end=SCHED)
    uc.hook_add(UC_HOOK_CODE, hq, begin=INSERT, end=INSERT)

    panel.tap(PLAY)
    for k in range(ENTRIES):
        isr()
        if k % UI_EVERY == UI_EVERY - 1:
            panel.settle(UI_RUN)

    paired = [r for r in rows if r.get("t") is not None]
    trace = [(r["t"], r["time"], r["base"]) for r in rows]
    out["queued"] = len(rows)
    out["paired"] = len(paired)
    out["callbacks"] = sum(r.get("cb") is not None for r in paired)
    out["digest"] = hashlib.sha256(json.dumps(trace).encode()).hexdigest()[:16]
    out["faults"] = faults[:4]
    ok = not faults and len(paired) >= 3 * TRACKS * 8
    if a.scenario == "off":
        out["check"] = check(paired, None)
        ok = ok and out["check"]["bad"] == 0
    else:
        out["check"] = check(paired, want)
        wrong = G.of_preset(WRONG_PRESET, DRIFT) if a.scenario == "on" else G.Groove(2, (24, 24) * 8, 0, 1)
        out["control"] = check(paired, wrong)
        out["clamped"] = sym("gr_clamped")
        ok = (ok and out["check"]["bad"] == 0 and out["check"]["moved"] > 0 and out["control"]["bad"] > 0
              and (out.get("page", {}).get("cur") or 0) != 0)
        if a.scenario == "on":
            ok = ok and out["page"]["opens"] == 1 and out["page"]["refused"] == 0
            page([(KNOB_F, -(ON_PRESET + 2))], "groove-off")
            out["after_off"] = dict(cur=sym("gr_cur"), opens=sym("gr_opens"))
            ok = ok and out["after_off"]["cur"] == 0
        else:
            ok = ok and (out["clamped"] or 0) > 0 and out["put"] == 0
    out["pass"] = bool(ok)
    print(f"emu_groove {a.scenario}{' stock' if a.stock else ''}: {json.dumps(out)}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(dict(out, trace=trace)))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
