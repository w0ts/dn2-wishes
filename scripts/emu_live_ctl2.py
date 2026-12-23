"""Live control's stage 2 on the emulator (csrc/livectl/edit.c, docs/design/live-control/live-control.md "Stage 2"): STEP, TRACK, ERASE.

The ColdFire alone on the coupled emulator (as emu_live_ctl.py). Two runs from the same snapshot, compared by the gate:

    (build)   LIVE ON; the pattern written through STEP (48: track 1 steps 1, 5, 9, 13 with notes, track 3 steps 3
              and 11 plain trigs); SET TRACK (49) to track 3 and back; PLAY one loop; ERASE track 1 (44 sub 3);
              play on; STOP. Checked here: a write before LIVE ON is refused (status 4); every track-1 step the tick
              reaches after ERASE builds no record (it never plays on that pass) and is not pushed, while track 3
              plays on; LIVE STATUS counts 4 erased, 4 cleared by stock's trig removal, none skipped.
    --stock   the stock image: the same pattern written through stock's own trig toggle (0x40054850, GRID
              RECORDING's [TRIG]) and the entry's bytes, the track selected through stock's select (0x400717f8),
              the same PLAY, then after STOP track 1's four trigs removed by stock's toggle.

The pattern after the writes and after the run is hashed (the whole pattern up to its length word, pool allocation map
included): the gate requires the build's two hashes to equal stock's. The cost of our code (lc_pre, lc_erase in the
sequencer's ISR; lc_edit_poll in the UI pass) is counted by instruction.

Usage (bench): python -u scripts/emu_live_ctl2.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock]
              [--json OUT]"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_jump as J                                    # noqa: E402
from emu_live_ctl import (Paced, unpack7, SEQ_PATTERN, SEQ_PLAYING, UI_TRACK, SYSEX_SEND, TICK_SITE, START_SITE,  # noqa: E402
                          USB_STATE, USB_HW, SX_ON, USB_QUEUED, USB_WOFF, FRAMES, STRIDE, P_POOL, P_FIRST, P_LEN,
                          T_LEN, K_PLAY, K_STOP, SCRATCH)

APP, TRK_BASE, TRIG_SET, TRACK_SELECT = 0x4018AC5A, 0x4003EFA8, 0x40054850, 0x400717F8
PRE_SITE = 0x400DA036
P_END = 0x1DD54                                         # the pattern's data up to its length word
STEPS = 16
# track -> {step: (note, vel, len) or None (a plain trig: the entry stock's toggle makes)}
PLAN = {0: {0: (60, 100, 10), 4: (62, 90, 20), 8: (64, 80, 30), 12: (65, 70, 40)}, 2: {2: None, 10: None}}
ERASE_TRK = 0
USB_FAKE: dict = {}                                     # what our code reads at USB's words (setup)


def setup(c, stock):
    """the +Drive served, every SysEx captured at stock's sender, USB 'up' for our code's reads only"""
    m, uc = c.machine, c.uc
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UcError
    from unicorn import m68k_const as K
    disk: dict[int, bytes] = {}
    c.drive = disk                                      # (2026-12-19) sector -> its 512 bytes, for a script that puts something on it

    def blk(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        sector, n, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
        held = [disk.get(sector + k, bytes(512)) for k in range(-(-n // 512))]      # (2026-12-19) the last sector in part, too: a
        if address == J.BLK_READ:                                                   # project image ends 4 bytes into one, its end mark
            uc.mem_write(buf, b"".join(held)[:n])
        else:
            data = bytes(uc.mem_read(buf, n)) + b"".join(held)[n:]
            for k in range(len(held)):
                disk[sector + k] = data[512 * k:512 * k + 512]
    for va in (J.BLK_READ, J.BLK_WRITE):
        m.write(va, bytes.fromhex("70004e75"))
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    m.write(J.BLK_READY, struct.pack(">I", 1))
    m.write(J.BLK_SECTORS, struct.pack(">I", 0x3A00000))
    sent: list[bytes] = []

    def on_send(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        buf, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
        sent.append(bytes(uc.mem_read(buf, n)))
    m.write(SYSEX_SEND, bytes.fromhex("70004e75"))
    uc.hook_add(UC_HOOK_CODE, on_send, begin=SYSEX_SEND, end=SYSEX_SEND)
    syms = {} if stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    if not stock:
        order = sorted(syms.items(), key=lambda x: x[1])
        lo, hi = syms["put_note"], next(v for k, v in order if v > syms["lc_start"])
        USB_FAKE.clear()                                # (stage 5's check turns USB down through it)
        USB_FAKE.update({USB_STATE: 1, USB_HW: 1, SX_ON: 1, USB_QUEUED: 0, USB_WOFF: 0})
        fake = USB_FAKE
        orig = {}
        for va in fake:
            try:
                orig[va] = bytes(uc.mem_read(va, 4))
            except UcError:
                m.write(va, bytes(4))
                orig[va] = bytes(4)

        def on_usb(uc_, access, address, size, value, user):
            va = address & ~3
            if va in fake:
                pc = uc_.reg_read(K.UC_M68K_REG_PC)
                uc_.mem_write(va, struct.pack(">I", fake[va]) if lo <= pc < hi else orig[va])
        for va in fake:
            uc.hook_add(UC_HOOK_MEM_READ, on_usb, begin=va, end=va + 3)
    return sent, syms


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--max-periods", type=int, default=20000)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    c = Paced(a.stock_image if a.stock else a.build, a.snapshot, a.stock_image, dsp=False)
    m, uc = c.machine, c.uc
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    sent, syms = setup(c, a.stock)
    lay = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    fails: list[str] = []
    rep = {"stock": a.stock, "fails": fails}

    seq_log: list[list[int]] = []                       # [src, track, step, record made]

    def on_site(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        trk, _pat, _kit, step = struct.unpack(">4I", bytes(uc.mem_read(sp, 16)))
        seq_log.append([int(address == START_SITE), trk, step & 0xFF, int(uc.reg_read(K.UC_M68K_REG_D0) != 0)])
    for va in (TICK_SITE, START_SITE):
        uc.hook_add(UC_HOOK_CODE, on_site, begin=va, end=va)
    # our instructions, by function: the ISR's (lc_pre, lc_erase) and the UI pass's (lc_edit_poll, its own code;
    # the stock calls it makes are stock's trig removal, counted apart)
    cost = {"pre_calls": 0, "pre": 0, "erase": 0, "edit_poll": 0, "edit_poll_max": 0}
    if not a.stock:
        order = sorted(syms.items(), key=lambda x: x[1])

        def span(name):
            lo = syms[name]
            return lo, next(v for k, v in order if v > lo)
        cur = {"poll": 0}
        depth = {"stock": 0}

        def counter(key):
            def f(uc_, address, size, user):
                if depth["stock"]:
                    return
                cost[key] += 1
                if key == "edit_poll":
                    cur["poll"] += 1
            return f
        for name, key in (("lc_pre", "pre"), ("lc_erase", "erase"), ("lc_edit_poll", "edit_poll"),
                          ("track_obj", "edit_poll"), ("apply_op", "edit_poll")):
            if name in syms:
                lo, hi = span(name)
                uc.hook_add(UC_HOOK_CODE, counter(key), begin=lo, end=hi - 1)

        def on_pre(uc_, address, size, user):
            cost["pre_calls"] += 1
        uc.hook_add(UC_HOOK_CODE, on_pre, begin=syms["lc_pre"], end=syms["lc_pre"])

        def on_poll(uc_, address, size, user):
            cost["edit_poll_max"] = max(cost["edit_poll_max"], cur["poll"])
            cur["poll"] = 0
        uc.hook_add(UC_HOOK_CODE, on_poll, begin=syms["lc_edit_poll"], end=syms["lc_edit_poll"])
    m.flush()

    def key(code):
        return divmod(code - 1, 8)

    def rx(cmd, args: bytes):
        rq = bytes([0x12, 0x34, cmd]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        r, _pc = c.call(lay["lc_rx"], cmd, SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, r)
        return out[3], out[4:]

    def tobj(t):
        app = c.call(APP)[0] & 0xFFFFFFFF
        return (c.call(TRK_BASE, app)[0] & 0xFFFFFFFF) + 112 + 132 * t

    def flags(t, s):
        return struct.unpack(">H", c.read(pat + STRIDE * t + 2 * s, 2))[0]

    def pat_hash():
        return hashlib.sha256(c.read(pat, P_END)).hexdigest()[:24]

    c.periods(8)
    pat = c.long(SEQ_PATTERN)
    if c.long(tobj(0) + 16) != pat:
        fails.append(f"track 1's object {tobj(0):#x} does not hold the pattern {pat:#x}")
    # a clean pattern: every trig removed through stock's toggle (its entries freed), STEPS long
    for t in range(16):
        for s in range(128):
            if flags(t, s) & 1:
                c.call(TRIG_SET, tobj(t), s, 0)
    c.poke(pat + P_LEN, struct.pack(">h", STEPS))
    for t in range(16):
        c.poke(pat + STRIDE * t + T_LEN, struct.pack(">h", STEPS))
    c.periods(4)
    rep["clean_hash"] = pat_hash()

    # the writes
    if a.stock:
        for t, steps in PLAN.items():
            for s, nv in steps.items():
                c.call(TRIG_SET, tobj(t), s, 1)
                if nv:
                    idx = struct.unpack(">h", c.read(pat + P_FIRST + 256 * t + 2 * s, 2))[0]
                    c.poke(pat + P_POOL + 6 * idx + 2, bytes(nv))
        c.periods(4)
        c.call(TRACK_SELECT, 2)
        c.periods(4)
        rep["track_after_select"] = c.read(UI_TRACK, 1)[0]
        c.call(TRACK_SELECT, 0)
        c.periods(4)
    else:
        st, _ = rx(48, bytes([0, 0, 2, 60, 100, 10]))
        if st != 4:
            fails.append(f"STEP before LIVE ON: status {st}, not 4")
        st, _ = rx(49, bytes([2]))
        if st != 4:
            fails.append(f"TRACK before LIVE ON: status {st}, not 4")
        st, _ = rx(44, bytes([3, 0, 1]))
        if st != 4:
            fails.append(f"ERASE before LIVE ON: status {st}, not 4")
        st, d = rx(44, bytes([1, 1]))
        if st != 0 or d[0] != 24 or len(d) != 131:
            fails.append(f"LIVE ON: status {st}, protocol {d[:1].hex()} (24 expected), {len(d)} bytes (131 expected)")
        # (op 3 ADD and 4 REMOVE are STEP ops since stage 14, 29cba126; 5 / 6 are STEP MUTE's queue ops, which STEP refuses)
        for bad in (bytes([16, 0, 1, 0, 0, 0]), bytes([0, 0, 5, 0, 1, 1]), bytes([0, 0, 2, 128, 1, 1]),
                    bytes([0, 0, 2, 60, 0, 1]), bytes([0, 0, 2])):
            st, _ = rx(48, bad)
            if st != 2:
                fails.append(f"STEP {bad.hex()}: status {st}, not 2")
        for t, steps in PLAN.items():
            for s, nv in steps.items():
                st, d = rx(48, bytes([t, s, 2 if nv else 1]) + (bytes(nv) if nv else bytes([0, 0xFF, 0xFF])))
                if st != 0 or d[:3] != bytes([t, s, 2 if nv else 1]):
                    fails.append(f"STEP track {t + 1} step {s + 1}: status {st}, {d.hex()}")
        c.periods(4)
        st, d = rx(49, bytes([2]))
        if st != 0 or d != bytes([2]):
            fails.append(f"TRACK 3: status {st}, {d.hex()}")
        c.periods(4)
        rep["track_after_select"] = c.read(UI_TRACK, 1)[0]
        rx(49, bytes([0]))
        c.periods(4)
    rep["written_hash"] = pat_hash()
    if rep["track_after_select"] != 2 or c.read(UI_TRACK, 1)[0] != 0:
        fails.append(f"SET TRACK: active track {rep['track_after_select']} after selecting 3, "
                     f"{c.read(UI_TRACK, 1)[0]} after selecting 1")
    for t, steps in PLAN.items():
        for s in steps:
            if not flags(t, s) & 1:
                fails.append(f"track {t + 1} step {s + 1}: no trig after the write")
    print(f"  pattern {pat:#x}: clean {rep['clean_hash']}, written {rep['written_hash']}, select -> track "
          f"{rep['track_after_select'] + 1}", flush=True)

    def play():
        c.panel.tap(key(K_PLAY))
        for _ in range(60):
            c.periods(1)
            if c.long(SEQ_PLAYING) == 1:
                break

    def tick_calls(t):
        return [e for e in seq_log if not e[0] and e[1] == t]

    play()
    if c.long(SEQ_PLAYING) != 1:
        fails.append("PLAY did not start the sequencer")
    last_lease = c.long(FRAMES)

    def run_until(n_track1):
        nonlocal last_lease
        for _ in range(a.max_periods):
            if not c.period():
                break
            if not a.stock and c.long(FRAMES) - last_lease > 6000:
                rx(44, bytes([0]))
                last_lease = c.long(FRAMES)
            if len(tick_calls(ERASE_TRK)) >= n_track1:
                break
    run_until(STEPS)
    at = len(seq_log)
    n_sent = len(sent)
    if not a.stock:
        st, d = rx(44, bytes([3, 0, 1 << ERASE_TRK]))
        if st != 0 or d[31:33] != bytes([0, 1 << ERASE_TRK]):
            fails.append(f"ERASE track 1: status {st}, mask {d[31:33].hex()}")
        # the notes made before ERASE go out: since protocol 16 a step's record, built a step ahead, is pushed when it
        # sounds, at the next step's build (then its MIDI-out pass); then LIVE STATUS: sent = made
        k1 = len(tick_calls(ERASE_TRK)) + 1
        for _ in range(a.max_periods):
            if len(tick_calls(ERASE_TRK)) >= k1 or not c.period():
                break
        c.periods(20)
        for _ in range(40):
            d = rx(44, bytes([0]))[1]
            if d[5:9] == d[9:13]:
                break
            c.periods(1)
        n_sent = len(sent)
    run_until(len(tick_calls(ERASE_TRK)) + STEPS + STEPS // 2)
    c.panel.tap(key(K_STOP))
    c.periods(30)
    before, after = seq_log[:at], seq_log[at:]
    rep["seq"] = seq_log
    made_t1_before = sum(1 for e in before if not e[0] and e[1] == ERASE_TRK and e[3])
    if made_t1_before < len(PLAN[ERASE_TRK]):
        fails.append(f"track 1 played {made_t1_before} trigs before ERASE, {len(PLAN[ERASE_TRK])} expected")
    t1_after = [e for e in after if not e[0] and e[1] == ERASE_TRK]
    t3_after = [e for e in after if not e[0] and e[1] == 2 and e[2] in PLAN[2]]
    reached = sorted({e[2] for e in t1_after if e[2] in PLAN[ERASE_TRK]})
    rep["t1_after"] = t1_after
    if not a.stock:
        if any(e[3] for e in t1_after):
            fails.append(f"track 1 made a record after ERASE: {[e for e in t1_after if e[3]]}")
        if reached != sorted(PLAN[ERASE_TRK]):
            fails.append(f"track 1's trig steps reached after ERASE: {reached}")
        if not t3_after or not all(e[3] for e in t3_after):
            fails.append("track 3 did not play on under track 1's ERASE")
        # pushes: none for track 1 once the first erased step was reached
        events = []
        for x in sent[n_sent:]:
            b = unpack7(x[6:-1])
            events += [tuple(b[7 + 6 * j:13 + 6 * j]) for j in range(b[4])]
        rep["pushed_after"] = events
        if any(e[0] == ERASE_TRK for e in events):
            fails.append(f"track 1 pushed after ERASE: {[e for e in events if e[0] == ERASE_TRK]}")
        st, d = rx(44, bytes([0]))
        erased, cleared, eskip, ops, refused = struct.unpack(">5I", d[33:53])
        rep["status"] = {"erased": erased, "cleared": cleared, "skipped": eskip, "ops": ops, "refused": refused}
        print(f"  LIVE STATUS stage 2: {rep['status']}", flush=True)
        if (erased, cleared, eskip) != (len(PLAN[ERASE_TRK]),) * 2 + (0,):
            fails.append(f"erased {erased}, cleared {cleared}, skipped {eskip}")
        if ops != sum(len(v) for v in PLAN.values()) + 2 or refused:
            fails.append(f"ops {ops}, refused {refused}")
        st, d = rx(44, bytes([2]))
        if st != 0 or d[31:33] != bytes(2):
            fails.append("LIVE OFF did not turn ERASE off")
        rep["cost"] = cost
        print(f"  our instructions: {cost}", flush=True)
    else:
        for s in PLAN[ERASE_TRK]:
            c.call(TRIG_SET, tobj(ERASE_TRK), s, 0)
        c.periods(4)
    for s in PLAN[ERASE_TRK]:
        if flags(ERASE_TRK, s) & 1:
            fails.append(f"track 1 step {s + 1} still has its trig")
    rep["final_hash"] = pat_hash()
    print(f"  {len(seq_log)} builder calls; track 1 after ERASE: {len(t1_after)} calls, steps reached {reached}; "
          f"final pattern {rep['final_hash']}", flush=True)
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl2 {'stock' if a.stock else 'build'}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
