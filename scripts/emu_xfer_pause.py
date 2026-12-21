"""The transfer pause (csrc/sampler/pause.c; 2026-11-28) in the ColdFire emulator: the gate step `xferpause`.

    emu_xfer_pause.py --build BUILD.syx --snapshot SNAP --work DIR

The User: "the unit cannot cope with transfer plus daily duties" (!CPU lit, the UI stalled while the web manager sent
samples). A transfer is active while a message with the "pause engine" bit (bit 15 of its u16 seq, Multitone's
protocol-7d03 section 1; our 7D 01 and Multitone's 7D 03) came within the last 2 s; while it is, TRANSFER: ENGINE PAUSED
is over the page and our UI work that can wait is skipped. On the build and its own snapshot, from a SYN page (the
panel's clock moving FRAMES, 1,500 a second):
 1. negative control: the same transfer messages (WRITE, a library WRITE) and HELLO without the bit, one every half
    second for 3 s: no pause, the polls run, the screen as before;
 2. WRITE (2) messages of a pool send with the bit, one every half second for 3 s: the pause starts at the first (ps_on, ps_starts),
    the message drawn (ps_draws; the screen differs from before), and none of the skipped polls ran while it lasted
    (mv_poll, scope_poll, mxp_poll, ldp_poll, mix_poll, wish_poll, mx_poll: their counts unchanged; mtr_poll ran and did
    nothing: the CPU window's start unchanged), the sequencer's playing word untouched;
 3. a library sample's BEGIN / WRITE / END (18, 19, 20) and a Multitone 7D 03 message, with the bit: the pause the same;
 4. the messages stopped: still paused at 1.5 s; by 2.5 s it has ended by itself (ps_ends), the polls run again, the
    screen exactly as before the transfer;
 5. the install pause (2026-12-01, docs/design/multitone/install-pause.md): a slot install holds the same pause for
    its whole length, whatever the host sends. Multitone's receiver (guestrx.c) gets a BEGIN2 WITHOUT the bit (a 1 MiB
    image and one 512-byte range, slot INSTALL_SLOT; the replies read at stock's sender): status 0, the pause on (phase
    1, ip_starts), the polls skipped, the box with TRANSFER: ENGINE PAUSED and INSTALLING SLOT n  p%; the WRITEs, in
    batches with the UI running between: still paused, the percent redrawn as it moves; then 10 s of silence: still
    paused at 9 s, released by 11 s (the screen exactly as before), and the next WRITE takes it again (nothing
    latched); the rest of the WRITEs and END: CHECKING (phase 2) during END's read-back (the phase read at every
    +Drive read END makes), END's status 1 (the checks refuse a synthetic image: no header written), INSTALL FAILED
    shown, still paused 1.5 s after END, released by 2.5 s, the screen exactly as before; INSTALLED SLOT n (phase 3, the
    receiver's own ip_set called as END calls it for a firmware that passes) shown for 2 s the same way; the sequencer's
    word untouched throughout.
 and no fault. Exit 0 and "XFER PAUSE OK" when every fact holds (WORK/xferpause.json, PNGs).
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
import emu_mix_overview as MO  # noqa: E402  (its Rig, rows, diff)

SYN = (0, 1)
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01])
SEQ_PLAYING = 0x42C5B918
TICKS_S = 121                              # panel ticks a second
SKIPPED = ("mv_poll", "scope_poll", "mxp_poll", "ldp_poll", "mix_poll", "wish_poll", "mx_poll")
SYSEX_SEND = 0x401236D2                    # stock's SysEx sender (the receiver's replies)
DRIVE_READ = 0x4012C87A                    # stock's +Drive block read (END's read-back)
DRIVE_WRITE = 0x4012CA60                   # stock's +Drive block write (a WRITE's sector)
INSTALL_SLOT = 9
IMG_LEN = 0x100000                         # mt.h MT_IMG_MIN: the smallest image a BEGIN2 takes
RANGES = 4                                 # mt.h MT_RANGES
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def pack7(b: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(b), 7):
        g = b[i:i + 7]
        out.append(sum(0x40 >> k for k, x in enumerate(g) if x & 0x80))
        out += bytes(x & 0x7F for x in g)
    return bytes(out)


def msg(seq: int, cmd: int, args: bytes = b"", sub: int = 0x01) -> bytes:
    return HDR[:5] + bytes([sub]) + pack7(struct.pack(">HB", seq, cmd) + args) + b"\xf7"


class Calls:
    """how many times each function was entered"""

    def __init__(self, m, lay, names):
        from unicorn import UC_HOOK_CODE
        self.n = {k: 0 for k in names}
        for k in names:
            m.uc.hook_add(UC_HOOK_CODE, lambda uc, ad, sz, us, k=k: self.n.__setitem__(k, self.n[k] + 1),
                          begin=lay[k], end=lay[k])

    def snap(self):
        return dict(self.n)


def send(r, buf_va, m_bytes: bytes) -> None:
    r.m.write(buf_va, m_bytes)
    r.m.flush()
    MO.EM.guest(r.m, r.lay["smp_rx"], buf_va, len(m_bytes), 2)


def feed(r, buf_va, cmds, seconds: float, bit: int = 0x8000) -> None:
    """one message every half second for SECONDS, the UI running between (BIT: the pause bit in seq, or 0)"""
    k = 0
    for _ in range(int(seconds * 2)):
        c = cmds[k % len(cmds)]
        send(r, buf_va, msg(bit | (0x100 + k), c[0], c[1], c[2] if len(c) > 2 else 0x01))
        k += 1
        r.p.run_ticks(TICKS_S // 2)


def unpack7(b: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(b), 8):
        top = b[i]
        for k, x in enumerate(b[i + 1:i + 8]):
            out.append(x | ((top << (k + 1)) & 0x80))
    return bytes(out)


class Replies:
    """the 7D 03 replies stock's sender is handed: (seq, cmd, status, data)"""

    def __init__(self, m):
        from unicorn import UC_HOOK_CODE
        from unicorn.m68k_const import UC_M68K_REG_A7
        self.got: list[tuple] = []

        def at_send(uc, ad, sz, us):
            sp = uc.reg_read(UC_M68K_REG_A7)
            b, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
            raw = bytes(uc.mem_read(b, n))
            if raw[:6] == HDR[:5] + b"\x03" and raw.endswith(b"\xf7"):
                body = unpack7(raw[6:-1])
                if len(body) >= 4:
                    self.got.append((body[0] << 8 | body[1], body[2] & 0x7F, body[3], body[4:]))
        m.uc.hook_add(UC_HOOK_CODE, at_send, begin=SYSEX_SEND, end=SYSEX_SEND)

    def last(self, cmd: int):
        return next((g for g in reversed(self.got) if g[1] == cmd), None)


class PyDrive:
    """the +Drive played from Python while ON (as scripts/emu_erase.py's and emu_mt_route.py's harnesses play it): stock's
    block read and write return at once, the sectors kept here. Why not the snapshot's card model: the receiver reads
    into its own sector buffer (guestrx.c sec, the C chunk's state), which the model fills by eSDHC DMA, and the RAM guard
    fails every DMA into a chunk the build places; this step checks the pause, not the card. Every read records the
    install's phase (ip_phase) at that moment."""

    def __init__(self, m, lay):
        from unicorn import UC_HOOK_CODE
        from unicorn import m68k_const as K
        self.on, self.s, self.phases, self.writes = False, {}, [], 0

        def blk(uc, ad, sz, us):
            if not self.on:
                return
            sp = uc.reg_read(K.UC_M68K_REG_A7)
            ret, sec, nbytes, buf = struct.unpack(">4I", bytes(uc.mem_read(sp, 16)))
            if ad == DRIVE_READ:
                self.phases.append(int.from_bytes(bytes(uc.mem_read(lay["ip_phase"], 4)), "big"))
                uc.mem_write(buf, b"".join(self.s.get(sec + k, bytes(512)) for k in range(nbytes // 512)))
            else:
                data = bytes(uc.mem_read(buf, nbytes))
                for k in range(nbytes // 512):
                    self.s[sec + k] = data[512 * k:512 * k + 512]
                self.writes += 1
            uc.reg_write(K.UC_M68K_REG_D0, 0)                  # (0: done)
            uc.reg_write(K.UC_M68K_REG_A7, sp + 4)             # rts
            uc.reg_write(K.UC_M68K_REG_PC, ret)
        for va in (DRIVE_READ, DRIVE_WRITE):
            m.uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)


def install_payload() -> tuple[bytes, bytes]:
    """a synthetic v2 payload (a 1 MiB image, one 512-byte range at the container's start) -> (BEGIN2's args, payload);
    s1.h mt1_slot2_room takes it, END's install checks refuse it (no ELE3 header)"""
    import zlib
    img = bytes((i * 7 + (i >> 9)) & 0xFF for i in range(IMG_LEN))
    rng = bytes((i * 13) & 0xFF for i in range(512))
    payload = img + rng
    ranges = [(0, len(rng), zlib.crc32(rng))] + [(0, 0, 0)] * (RANGES - 1)
    args = (struct.pack(">4I", INSTALL_SLOT, len(payload), zlib.crc32(payload), 0x0112) + bytes(32)
            + struct.pack(">3I", IMG_LEN, zlib.crc32(img), 1) + b"".join(struct.pack(">3I", *r) for r in ranges)
            + struct.pack(">I", 0xFFFFFFFF) + bytes(32))
    return args, payload


def paused_after(r, calls) -> None:
    """run until the pause is on and the meter has passed once under it (at most 24 ticks; past that the checks that follow fail).
    2026-12-17 (the 1.1.1 batch, f752d90a): the UI passes come about every 3.5 ticks here, so a fixed 4 ticks could end just
    before the pass that applies the message (ps_on 0 at tick 3, 1 at tick 4; 21042747: 1 at tick 3, the same pass rate).
    2026-12-19 (389ce72f): the install case still had the fixed 4 ticks and failed the same way"""
    at = meter = None
    for k in range(24):
        r.p.run_ticks(1)
        if at is None and r.long("ps_on") == 1:
            at, meter = k + 1, calls.snap()["mtr_poll"]
        elif at is not None and calls.snap()["mtr_poll"] > meter:
            break
    print(f"      the pause on {'never, in 24 ticks' if at is None else f'after {at} ticks'}", flush=True)


def install_case(r, lay, calls, pre, play0, drive) -> None:
    """5. the install pause (the docstring's)"""
    rep = Replies(r.m)
    drive.on = True
    buf = r.m.alloc(1024)
    args, payload = install_payload()
    seq = [0x0400]

    def mt(cmd: int, a: bytes = b"") -> None:
        seq[0] += 1                                         # (bit 15 clear: the receiver pauses on its own)
        send(r, buf, msg(seq[0], cmd, a, 0x03))

    def writes(frm: int, to: int) -> None:
        for off in range(frm, to, 512):
            mt(3, struct.pack(">I", off) + payload[off:off + 512])

    i0, d0, s0 = r.long("ip_starts"), r.long("ps_draws"), r.long("ps_starts")
    mt(8, args)
    b = rep.last(8)
    paused_after(r, calls)
    c0 = calls.snap()
    fact("install: BEGIN2 without the bit taken (status 0), the pause on (phase 1, started once)",
         b is not None and b[2] == 0 and r.long("ip_phase") == 1 and r.long("ip_starts") == i0 + 1
         and r.long("ps_on") == 1 and r.long("ps_starts") == s0 + 1, f"reply {b} phase {r.long('ip_phase')}")
    half = (len(payload) // 2) & ~511
    step = (len(payload) // 8) & ~511
    shots = []
    for frm in range(0, half, step):
        writes(frm, min(frm + step, half))
        r.p.run_ticks(TICKS_S // 4)
        shots.append(r.shot(f"x_inst_{frm // step}"))
    c1 = calls.snap()
    w = rep.last(3)
    fact("... the WRITEs taken (the last: status 0, next = the half), the pause held, the polls skipped",
         w is not None and w[2] == 0 and struct.unpack(">I", w[3][:4])[0] == half and r.long("ps_on") == 1
         and all(c1[k] == c0[k] for k in SKIPPED), f"{w} { {k: c1[k] - c0[k] for k in SKIPPED} }")
    fact("... the box (TRANSFER: ENGINE PAUSED and INSTALLING SLOT n  p%) drawn, the percent redrawn as it moved",
         r.long("ps_draws") >= d0 + 3 and MO.diff(shots[0], pre) > 300 and MO.diff(shots[-1], shots[0]) > 0,
         f"draws {r.long('ps_draws') - d0}, {MO.diff(shots[0], pre)} px, {MO.diff(shots[-1], shots[0])} px moved")
    e0 = r.long("ps_ends")
    r.p.run_ticks(TICKS_S * 9)
    at9 = r.long("ps_on")
    r.p.run_ticks(TICKS_S * 2)
    r.p.run_ticks(TICKS_S // 2)
    quiet = r.shot("x_inst_quiet")
    fact("... 10 s without a message: still paused at 9 s, released by 11 s, the screen exactly as before",
         at9 == 1 and r.long("ps_on") == 0 and r.long("ps_ends") == e0 + 1 and MO.diff(quiet, pre) == 0,
         f"at 9 s {at9}, now {r.long('ps_on')}, {MO.diff(quiet, pre)} px")
    writes(half, half + 512)
    paused_after(r, calls)
    fact("... the next WRITE of the same install takes it again (nothing latched)",
         r.long("ps_on") == 1 and r.long("ip_phase") == 1)
    writes(half + 512, len(payload))
    drive.phases.clear()
    n0 = r.long("ip_ends")
    mt(4)
    phases = list(drive.phases)
    e = rep.last(4)
    fact("... END: CHECKING (phase 2) at every +Drive read of its read-back, then status 1 (the checks refuse the "
         "synthetic image), INSTALL FAILED (phase 4)",
         len(phases) >= len(payload) // 512 and set(phases) == {2} and e is not None and e[2] == 1
         and r.long("ip_phase") == 4 and r.long("ip_ends") == n0 + 1,
         f"reads {len(phases)} phases {sorted(set(phases))} reply {e and e[:3]} phase {r.long('ip_phase')}")
    show_end("INSTALL FAILED", r, pre, "x_inst_failed")
    MO.EM.guest(r.m, lay["ip_set"], 3, INSTALL_SLOT)
    show_end("INSTALLED SLOT n (phase 3, ip_set as END calls it)", r, pre, "x_inst_done")
    fact("install: the sequencer's word untouched", r.m.long(SEQ_PLAYING) == play0)


def show_end(what: str, r, pre, png: str) -> None:
    """after END: the result shown with the pause for 2 s, then everything back"""
    e0 = r.long("ps_ends")
    r.p.run_ticks(4)
    on = r.long("ps_on")
    shot = r.shot(png)
    r.p.run_ticks(int(TICKS_S * 1.5))
    mid = r.long("ps_on")
    r.p.run_ticks(TICKS_S)
    after = r.shot(png + "_after")
    fact(f"... {what}: shown (the screen changed), still paused 1.5 s after, released by 2.5 s, the screen exactly as "
         "before",
         on == 1 and MO.diff(shot, pre) > 300 and mid == 1 and r.long("ps_on") == 0 and r.long("ps_ends") == e0 + 1
         and MO.diff(after, pre) == 0, f"on {on} mid {mid} now {r.long('ps_on')} {MO.diff(after, pre)} px")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    need = [k for k in ("ps_on", "ps_starts", "ps_ends", "ps_draws", "ps_msgs", "smp_rx", "mtr_poll", "mtr_ram",
                        "mtr_start_done", "ip_phase", "ip_starts", "ip_ends", "ip_set", *SKIPPED) if k not in lay]
    if need:
        print(f"XFER PAUSE FAILED: not in the layout: {need}")
        return 1
    work = pathlib.Path(a.work)
    try:
        r = MO.Rig(a.build, a.snapshot, work / "ours", lay)
        r.m.write(lay["mtr_start_done"], (1).to_bytes(4, "big"))
        calls = Calls(r.m, lay, SKIPPED + ("mtr_poll",))
        drive = PyDrive(r.m, lay)                       # (off until the install case)
        buf = r.m.alloc(256)
        r.p.press_for(SYN, 8)
        r.p.release_for(SYN, 40)
        r.p.run_ticks(4 * TICKS_S)          # (past the page's title message: stock slides the pattern's name back)
        pre = r.shot("x_pre")
        play0 = r.m.long(SEQ_PLAYING)

        # 1. negative control
        c0, s0 = calls.snap(), r.long("ps_starts")
        feed(r, buf, [(2, struct.pack(">I", 0) + bytes(64)), (19, bytes(68)), (1, b"")], 3, bit=0)
        c1 = calls.snap()
        fact("negative control: WRITE, a library WRITE and HELLO without the bit for 3 s: no pause, the polls run, the "
             "screen as before",
             r.long("ps_on") == 0 and r.long("ps_starts") == s0 and all(c1[k] > c0[k] for k in ("mv_poll", "mix_poll", "wish_poll", "mx_poll"))
             and MO.diff(r.shot("x_ctl"), pre) == 0, f"{ {k: c1[k] - c0[k] for k in c1} } ps_on {r.long('ps_on')}")

        # 2. a pool send's WRITEs
        d0 = r.long("ps_draws")
        send(r, buf, msg(0x8200, 2, struct.pack(">I", 0) + bytes(64)))
        paused_after(r, calls)                          # the next UI pass applies it, its draw follows
        c2 = calls.snap()
        w0 = r.m.long(lay["mtr_ram"] + 4 * 12)         # MTR_W_AT: the CPU window's start
        feed(r, buf, [(2, struct.pack(">I", 0) + bytes(64))], 3)
        c3 = calls.snap()
        during = r.shot("x_during")
        fact("WRITE (2): the pause starts at the first message (ps_on, started once)",
             r.long("ps_on") == 1 and r.long("ps_starts") == s0 + 1, f"on {r.long('ps_on')} starts {r.long('ps_starts')}")
        fact("... TRANSFER: ENGINE PAUSED drawn over the page", r.long("ps_draws") > d0 and MO.diff(during, pre) > 300,
             f"draws {r.long('ps_draws') - d0}, {MO.diff(during, pre)} px")
        fact("... for 3 s none of the skipped polls ran (" + ", ".join(SKIPPED) + "); the meter's poll ran and did nothing",
             all(c3[k] == c2[k] for k in SKIPPED) and c3["mtr_poll"] > c2["mtr_poll"]
             and r.m.long(lay["mtr_ram"] + 4 * 12) == w0 == 0, f"{ {k: c3[k] - c2[k] for k in c3} } w_at {w0}")
        fact("... the sequencer's word untouched", r.m.long(SEQ_PLAYING) == play0)

        # 3. a library sample's BEGIN / WRITE / END
        feed(r, buf, [(18, bytes(12)), (19, bytes(68)), (20, bytes(4)), (0x7E, b"", 0x03)], 2)
        c4 = calls.snap()
        fact("a library send (18, 19, 20) and a Multitone 7D 03 message, with the bit: still paused, the polls still "
             "skipped",
             r.long("ps_on") == 1 and r.long("ps_starts") == s0 + 1 and all(c4[k] == c2[k] for k in SKIPPED))

        # 4. the messages stopped
        e0 = r.long("ps_ends")
        r.p.run_ticks(int(TICKS_S * 1.5))
        mid = r.long("ps_on")
        r.p.run_ticks(TICKS_S)
        r.p.run_ticks(TICKS_S)
        c5 = calls.snap()
        after = r.shot("x_after")
        fact("stopped: still paused at 1.5 s, ended by itself by 2.5 s", mid == 1 and r.long("ps_on") == 0
             and r.long("ps_ends") == e0 + 1, f"at 1.5 s {mid}, now {r.long('ps_on')}")
        fact("... the polls run again", all(c5[k] > c4[k] for k in ("mv_poll", "mix_poll", "wish_poll", "mx_poll")),
             f"{ {k: c5[k] - c4[k] for k in c5} }")
        fact("... the screen exactly as before the transfer", MO.diff(after, pre) == 0, f"{MO.diff(after, pre)} px")

        # 5. the install pause
        install_case(r, lay, calls, pre, play0, drive)
        faults = list(getattr(r.m, "faults", []))
        fact("no fault (no guest exception)", not faults, str(faults[:3]))
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ran to the end ({type(e).__name__}: {e})", False)
    good = bool(FACTS) and all(FACTS.values())
    work.mkdir(parents=True, exist_ok=True)
    (work / "xferpause.json").write_text(json.dumps({"facts": FACTS}, indent=1))
    print("XFER PAUSE OK" if good else "XFER PAUSE FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
