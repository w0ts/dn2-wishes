"""Multitone stage 1's debug channel (csrc/multitone/s1dbg.c: Wishes' test channel, 7D 01, on stage 1's stock 1.12) in
the ColdFire emulator, driven by tools/dn2tools itself (TestChannel over an emulator Unit), so the tools are proven to
work unchanged against "1.12 + MULTITONE". Emulator only: nothing is flashed.

    (in the dn2mk2-bench container)
    python scripts/emu_s1debug.py STAGE1.syx --json OUT [--png OUT.png]

The machine is scripts/emu_multitone_rx.py's: the stock 1.12 UI snapshot (ui1200M) put in the state stage 1 leaves at
its UI: the build's two UI-time edits (the SysEx router's 0x4012197a -> `jsr mt1_rx_hook`, the UI loop's 0x4002e464 ->
`jsr mt1_poll`) written over stock's bytes, the build's kernel chunk and debug chunk copied to their load addresses (the
loader's job), mt1_state.why NO_PICK (pick 0: stock goes on). Requests arrive as USB MIDI delivers them (stock's USB
MIDI receive callback, the MIDI task, the SysEx router, the hook); replies are captured at stock's sender. The UI task's
loop does not run in the snapshot, so the UI loop's poll is called as mt1_poll calls it (mt1_dbg_poll), with the panel
tick running (Panel.tick_clock).

  1  the build's debug chunk is multitone_code.json's; its head (MTDB, version 3, the four entries inside the chunk: rx, poll, the header recorder hlog, the install box's screen)
  2  BUILDINFO: protocol 1, OS 1.12, label mt-stage1, PEEK SCREEN ARM KEY STATE COUNTERS TRACE, no PROFILE / MONITOR;
     the identity (the chunk's CRC, computed by the UI loop's poll in slices) = zlib's CRC of the chunk's bytes
  3  PEEK: mt112_state, mt112_asked, mt1_mem and the boot flags word equal the machine's bytes; a peripheral register
     (outside the whitelist) refused with status 6
  4  SCREEN: a whole frame, its hash checked by dn2tools, equal to stock's BACK buffer (the frame on the glass)
  5  KEY unarmed: status 3; ARM: armed, not destructive; SETTINGS: status 4 (refused) and counted; NO pressed: accepted,
     played by the UI loop's poll through stock's panel entry 0x4011fc8c (channel 1, bit 3 down, then up), the trace's
     DOWN and UP; DISARM: disarmed; a key after it: status 3
  6  the firmware receiver (7D 03) still answers INFO through the same hook, and every 7D 01 request got exactly one
     reply, ours (stock's RPC handler never ran for one)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parent / "tools" / "dn2tools" / "src"))

PANEL_BUTTONS = 0x4011FC8C
FB_BACK_PTR = 0x402A10CC
MAIN_VIEW = 0x44648980                            # MainScreenView's shared_ptr (boot112.c Q_MAIN_VIEW)
BOOT_FLAGS = 0x40287A60
TIMER_REG = 0xFC07000C                            # DMA timer 0's counter: a peripheral, never on the whitelist
WHY_NO_PICK = 6
NO_CODE, SETTINGS_CODE = 12, 8
RELEASE = next(ln.split('"')[1] for ln in (HERE.parent / "csrc/multitone/s1.h").read_text().splitlines()
               if ln.startswith("#define MT1_RELEASE"))

failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def chunks_of(build: pathlib.Path):
    """-> (kernel, debug chunk) of a stage-1 build (CodeChunks)"""
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    from dnfw.mods import multitone as M, platform
    sec3 = load(read_image(build)).container.find(3).unpack()
    _, chunks = platform.split(sec3)
    codes = {c.load: c for c in (platform.area.CodeChunk.unpack(d) for cid, d in chunks if cid == platform.area.CODE)}
    return codes.get(M.SPEC["load"]), codes.get(M.SPEC["dbg"]["load"])


def make_unit(lk, panel, poll, bad: list):
    """a dn2tools Unit over the emulator: each request through stock's USB MIDI receive path; wait() runs the machine
    with the UI loop's poll"""
    from dn2tools import protocol as P
    from dn2tools.unit import Unit
    from emulib.panel import CLOCK_CHUNK

    class EmuUnit(Unit):
        seq = 0x200

        def _note(self, on, ch, note, vel):
            raise RuntimeError("no notes here")

        def _cc(self, ch, cc, value):
            raise RuntimeError("no controllers here")

        def _exchange(self, cmd, payload):
            EmuUnit.seq += 1
            got, hits = lk.send(P.encode(EmuUnit.seq, cmd, payload), poll=poll)
            mine = [r for r in (P.decode(g) for g in got) if r is not None]
            if len(got) != 1 or len(mine) != 1 or mine[0].seq != EmuUnit.seq or hits["rpc_entry"]:
                bad.append({"cmd": cmd, "replies": [g[:24].hex() for g in got], "hits": hits})
            return mine[0] if mine else None

        def wait(self, seconds):
            for _ in range(max(1, int(seconds * 40))):        # (~25 ms of panel ticks a slice)
                panel.settle(CLOCK_CHUNK)
                poll()

    return EmuUnit()


def main() -> int:
    from dnfw.mods import multitone as M
    from emulib.machine import SNAP, Machine
    from emulib.panel import Panel
    from emu_erase import guest_call
    from emu_multitone_rx import POLL_SITE, POLL_STOCK, RX_SITE, RX_STOCK, Link, edit_bytes, mt_decode, mt_request
    from dn2tools import protocol as P
    from dn2tools import screen as S
    from dn2tools.channel import TestChannel
    from dn2tools.unit import StatusError

    ap = argparse.ArgumentParser()
    ap.add_argument("build", type=pathlib.Path)
    ap.add_argument("--snapshot", default=SNAP)
    ap.add_argument("--json", type=pathlib.Path)
    ap.add_argument("--png", type=pathlib.Path)
    a = ap.parse_args()
    sym, dspec = M.SPEC["symbols"], M.SPEC["dbg"]
    out: dict = {}

    k, d = chunks_of(a.build)
    if k is None or k.image[8:64] != bytes.fromhex(M.SPEC["code"])[8:64]:
        raise SystemExit("the build's kernel is not multitone_code.json's: rebuild it from this tree")
    check("1 the build carries the debug chunk of multitone_code.json", d is not None
          and d.image[:len(dspec["code"]) // 2] == bytes.fromhex(dspec["code"]), f"at 0x{dspec['load']:08x}")
    if d is None:
        return finish(a, out)
    magic, ver, rx, poll_fn, hlog, screen = struct.unpack(">6I", d.image[:24])
    check("1 its head: MTDB, version 3 (2026-11-30: the header recorder; 2026-12-05, 1.0.1: the install box's screen), "
          "its four entries inside the chunk",
          magic == 0x4D544442 and ver == 3 and all(d.load <= x < dspec["end"] for x in (rx, poll_fn, hlog, screen)),
          f"rx 0x{rx:08x}, poll 0x{poll_fn:08x}, hlog 0x{hlog:08x}, screen 0x{screen:08x}")

    machine = Machine(a.snapshot)
    for va, stock, what in ((RX_SITE, RX_STOCK, "the SysEx router's lea"), (POLL_SITE, POLL_STOCK, "the UI loop's test")):
        if machine.read(va, 6) != stock:
            raise SystemExit(f"the snapshot's {what} at 0x{va:08x} is not stock 1.12's")
        machine.write(va, edit_bytes(a.build, va))
    for c in (k, d):                                                  # as the loader copies them
        machine.write(c.load, c.image + bytes(c.bss))
    machine.write(sym["mt1_state"], struct.pack(">I", WHY_NO_PICK))  # pick 0: stock went on
    machine.flush()
    panel = Panel(machine, png_dir="out/s1debug")
    panel.tick_clock(0x4058F8D4)
    panel.settle(20_000_000)
    lk = Link(machine, panel)

    buttons: list[tuple[int, int]] = []
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A7

    def at_buttons(uc, address, size, user):
        sp = uc.reg_read(UC_M68K_REG_A7)
        buttons.append(struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8))))
    machine.uc.hook_add(UC_HOOK_CODE, at_buttons, begin=PANEL_BUTTONS, end=PANEL_BUTTONS)
    polls = [0]
    # (2026-12-01) mt1_poll passes the UI loop's screen (a 0 screen is mt1_member_late's boot call: the type guard's
    # sites, no keys): the main view's, as the UI loop has it on the main page
    screen = struct.unpack(">I", machine.read(struct.unpack(">I", machine.read(MAIN_VIEW, 4))[0] + 44, 4))[0]
    if not screen:
        raise SystemExit("the snapshot's main view has no screen: the poll cannot be called as mt1_poll calls it")

    def poll() -> None:
        polls[0] += 1
        guest_call(machine, sym["mt1_dbg_poll"], screen, limit=50_000_000)

    bad: list = []
    unit = make_unit(lk, panel, poll, bad)
    ch = TestChannel(unit)

    # 2 BUILDINFO and the identity
    info = ch.info()
    out["info"] = {"label": info.label, "os": info.os, "caps": hex(info.caps), "tps": info.ticks_per_s}
    check("2 BUILDINFO: protocol 1, OS 1.12, label mt-stage1", info.proto == 1 and info.os == "1.12"
          and info.label == "mt-stage1", f"{info.label} {info.os} caps {info.caps:#x}")
    want = ("BUILDINFO", "SWITCH", "PEEK", "COUNTERS", "TRACE", "STATE", "SCREEN", "ARM", "KEY")
    check("2 the capabilities: the reads, ARM and KEY; no PROFILE, no MONITOR", all(info.has(c) for c in want)
          and not info.has("PROFILE") and not info.has("TLM"), f"{info.caps:#x}")
    try:
        ident = ch.identity(timeout_s=30.0)
        crc = zlib.crc32(d.image[ident.code_lo - d.load:ident.code_lo - d.load + ident.code_len]) if ident else None
        check("2 the identity: the chunk's own CRC, Multitone's version", ident is not None and ident.code_lo == d.load
              and ident.crc == crc and ident.mod_version == RELEASE,
              f"0x{ident.crc:08x} over {ident.code_len:,} B, version {ident.mod_version!r}" if ident else "none")
    except (TimeoutError, StatusError) as e:
        check("2 the identity: the chunk's own CRC", False, repr(e))

    # 3 PEEK
    for name, va, n in (("mt112_state", sym["mt112_state"], 4), ("mt112_asked", sym["mt112_asked"], 4),
                        ("mt1_mem", sym["mt1_mem"], 64), ("the boot flags", BOOT_FLAGS, 4)):
        got = ch.peek(va, n)
        check(f"3 PEEK {name} = the machine's bytes", got == machine.read(va, n), got.hex()[:32])
    try:
        ch.peek(TIMER_REG, 4)
        check("3 PEEK of a peripheral register refused (status 6)", False, "it answered")
    except StatusError as e:
        check("3 PEEK of a peripheral register refused (status 6)", e.status == P.RANGE, f"status {e.status}")

    # 4 SCREEN
    frame = ch.screen()
    back = machine.read(machine.long(FB_BACK_PTR), 1024)
    check("4 SCREEN: a whole frame (dn2tools checked its hash) = stock's BACK buffer", frame == back,
          f"{sum(1 for b in frame if b)} non-zero bytes")
    if a.png:
        S.write_png(frame, a.png)
        out["png"] = str(a.png)

    # 5 keys
    ev = lambda code, hold=1: P.Event(1, code, 0, hold)                # noqa: E731
    try:
        ch.send_events([ev(NO_CODE)])
        check("5 KEY unarmed refused (status 3)", False, "accepted")
    except StatusError as e:
        check("5 KEY unarmed refused (status 3)", e.status == P.UNARMED, f"status {e.status}")
    arm = ch.arm()
    check("5 ARM: armed, not destructive", arm.armed and not arm.destructive, f"timeout {arm.timeout_s} s")
    try:
        ch.send_events([ev(SETTINGS_CODE)])
        check("5 SETTINGS refused (status 4)", False, "accepted")
    except StatusError as e:
        check("5 SETTINGS refused (status 4)", e.status == P.REFUSED, f"status {e.status}")
    c0 = ch.counters()
    since, _ = ch.trace(0)
    buttons.clear()
    n = ch.send_events([ev(NO_CODE, 1)])
    for _ in range(40):
        unit.wait(0.1)
        if ch.counters()["keys_up"] > c0["keys_up"]:
            break
    c1 = ch.counters()
    _, tr = ch.trace(since)
    kinds = [(t.kind, t.a) for t in tr]
    out["no_press"] = {"accepted": n, "buttons": buttons[:8], "trace": kinds, "counters": c1}
    check("5 NO accepted and played: down then up, through stock's panel entry (channel 1, bit 3)", n == 1
          and c1["keys_down"] == c0["keys_down"] + 1 and c1["keys_up"] == c0["keys_up"] + 1
          and any(ch_ == 1 and m & 0x08 for ch_, m in buttons) and buttons and buttons[-1][0] == 1
          and not buttons[-1][1] & 0x08, f"buttons {buttons[:4]}")
    check("5 the trace: DOWN NO, UP NO", ("DOWN", NO_CODE) in kinds and ("UP", NO_CODE) in kinds, str(kinds))
    check("5 SETTINGS counted as refused", c1["refused"] >= 1, f"refused {c1['refused']}")
    dis = ch.disarm()
    check("5 DISARM: disarmed", not dis.armed)
    try:
        ch.send_events([ev(NO_CODE)])
        check("5 KEY after DISARM refused (status 3)", False, "accepted")
    except StatusError as e:
        check("5 KEY after DISARM refused (status 3)", e.status == P.UNARMED, f"status {e.status}")

    # 6 the receiver beside it
    got, hits = lk.send(mt_request(0x0777, 1))
    r = [mt_decode(g) for g in got]
    check("6 the firmware receiver (7D 03) still answers INFO", len(r) == 1 and r[0] and r[0].get("status") == 0
          and hits["mt_rx"] == 1 and hits["rpc_entry"] == 0, str(r)[:120])
    check("6 every 7D 01 request got exactly one reply, ours", not bad, json.dumps(bad)[:300])
    faults = list(getattr(machine.m, "faults", []))
    check("6 no fault", not faults, repr(faults)[:200])
    out["polls"] = polls[0]
    return finish(a, out)


def finish(a, out: dict) -> int:
    out["failures"] = failures
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, default=str))
    print(f"RESULT: {'PASS' if not failures else 'FAIL'} ({len(failures)} failed)")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
