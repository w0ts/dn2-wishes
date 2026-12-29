"""USB TRANSFER, a USB mode of our own with raw blocks (docs/design/system/usb-transfer-mode.md, 2026-12-25): `usbxfer`.

    emu_usb_xfer.py --build BUILD.syx --snapshot SNAP --work DIR [--parts mode,desc,send,stereo,bad1,bad2,ends,reconnect,read]

emu_usb_tmp.py's host and device. This script is the USB controller of EP2 OUT (each posted descriptor filled and its
callback called, as stock's bottom half does), of EP2 IN (each posted descriptor's bytes taken, in order) and the +Drive
(stock's block read and write, by sector).

  mode   87 SWITCH 18 from USB MIDI and from OVERBRIDGE, and back: the entry, stock's mode word, a new enumeration
  desc   the device, configuration, BOS and Microsoft OS 2.0 descriptors parsed; stock's own requests as before; with
         the mode off a BOS request is left to stock (the control)
  send   BEGIN, START, blocks, END: the +Drive holds the bytes and nothing else is written before END; both buffers full:
         nothing posted; a START that only receives (dry) writes nothing
  stereo a stereo sample keeps its two sides; a build without stereo samples refuses it
  bad1,2 a wrong magic, order, length, sum, a refused write: the error named, EP2 stalled, nothing more written; END refused
  ends   the mode left, or STOP, inside a block: END refused, the library still works
  reconnect  a host gone without an unplug (10 s idle), the DN2 enumerated again inside a block, a lease run out over an
         unstarted BEGIN: no send left open, the next send works (2026-12-28)
  read   101 READ: sectors of the library back on EP2 IN as blocks (header, then data), byte for byte, the sums right, two
         blocks ahead and no more, nothing written; READ 11's bounds and busy; STOP, idle 10 s and a refused read end it with
         EP2 IN stalled and empty, and the next READ works (2026-12-28)
Exit 0 and "USBXFER OK" when every fact holds (WORK/usbxfer.json)."""

from __future__ import annotations

import argparse
import gc
import importlib
import json
import os
import pathlib
import random
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
os.environ["DNFW_DDR_ALIAS"] = "1"       # RAM and its uncached view are one memory, as on the chip: USB fills the uncached one
UT = importlib.import_module("emu_usb_tmp")
ST = importlib.import_module("emu_usb_stall")
FACTS, NOTES, fact, note = UT.FACTS, UT.NOTES, UT.fact, UT.note

BLK_READ, BLK_WRITE, READY, SECTORS = 0x4012C87A, 0x4012CA60, 0x4461C68C, 0x4461C6B0
DRIVE_SECTORS = 0x3A00000                              # about 30 GB, as the DN2's
LIB_FIRST = 0x6E0000                                   # below the library's extension: nothing of a send goes under it
BLOCK, HDR, CTRL2 = 0x10000, 32, 0xFC0B01C8
PIPE_IN, STALL_IN = 6, 0x10000                         # stock's pipe of EP2 IN; ENDPTCTRL2's TXS
DTD_FREE = 0x40005878                                   # stock's: a descriptor back into the pool (usbxfer.c DTD_FREE)
IDLE, RUN, DONE, ERROR = 0, 1, 2, 3


class Xfer(UT.Dev):
    def __init__(self, a, lay, mode=2, setting=0):
        super().__init__(a, lay, mode=mode, setting=setting)
        from unicorn import UC_HOOK_CODE
        K, uc = self.r.K, self.m.uc
        self.drive: dict[int, bytes] = {}
        self.writes: list[tuple[int, int]] = []
        self.refuse = False
        self.refuse_read = False

        def block(uc_, address, size, user):
            sp = uc_.reg_read(K.UC_M68K_REG_A7)
            ret, sector, n, buf = struct.unpack(">IIII", bytes(uc_.mem_read(sp, 16)))
            rc = 0
            if address == BLK_READ and self.refuse_read:
                rc = 0xFFFFFFFF
            elif address == BLK_READ:
                uc_.mem_write(buf, b"".join(self.drive.get(sector + i, bytes(512)) for i in range(n // 512)))
            elif self.refuse:
                rc = 0xFFFFFFFF
            else:
                self.writes.append((sector, n))
                data = bytes(uc_.mem_read(buf, n))
                for i in range(n // 512):
                    self.drive[sector + i] = data[512 * i:512 * i + 512]
            uc_.reg_write(K.UC_M68K_REG_D0, rc)
            uc_.reg_write(K.UC_M68K_REG_PC, ret)
            uc_.reg_write(K.UC_M68K_REG_A7, sp + 4)
        for va in (BLK_READ, BLK_WRITE):
            uc.hook_add(UC_HOOK_CODE, block, begin=va, end=va)
        self.w32(READY, 1)
        self.w32(SECTORS, DRIVE_SECTORS)

    def cmd(self, cmd, args=b""):
        """a command of our link -> (status, data)"""
        req = ST.ours(self.next_seq(), cmd, args)
        self.m.write(self.r.buf, req)
        self.m.flush()
        n0 = len(self.r.sent)
        self.r.run(self.lay["smp_rx"], self.r.buf, len(req), 2, budget=60_000_000)
        rep = self.r.sent[-1] if len(self.r.sent) > n0 else b""
        body = ST.unpack7(rep[6:-1]) if rep[:6] == ST.HDR else b""
        return (body[3], body[4:]) if len(body) >= 4 else (None, b"")

    def enter(self):
        ok = self.switch(18).status == 0
        self.settle()
        self.tick_down()
        self.h.get_descriptor(1, 18)
        self.h.set_config(1)
        self.h.queued.clear()
        return ok and self.sym("xf_on") == 1

    def request(self, req: bytes):
        self.h.served.clear()
        self.h.setup(req)
        return self.h.served[-1][2] if self.h.served else None

    def status(self):
        st, b = self.cmd(101, b"\x00")
        return dict(zip(("ver", "state", "err", "flags", "total", "asked", "done", "ticks", "worst", "block", "now"),
                        struct.unpack("<BBBBIIIIIII", b[:32]))) if st == 0 and len(b) >= 32 else {}

    def sym_busy(self):
        """USB MODE's reason to refuse a switch now (0: none)"""
        self.quiet()
        return self.read().busy

    def ep2(self):
        return [q for q in self.h.queued if q["pipe"] == 2]

    def give(self, data: bytes):
        """the host's bulk transfer: the first posted descriptors filled with DATA; False: nothing posted (a NAK)"""
        while True:
            q = next((x for x in self.h.queued if x["pipe"] == 2), None)
            if q is None:
                return False
            self.h.queued.remove(q)
            part, data = data[:q["len"]], data[q["len"]:]
            if part:
                self.m.uc.mem_write(q["buf"], part)
            self.r.run(q["cb"], len(part), q["buf"], budget=2_000_000)
            if not data:
                return True

    def ins(self):
        return [q for q in self.h.queued if q["pipe"] == PIPE_IN]

    def take(self, n=1):
        """the host's reads on EP2 IN: the first N posted descriptors' bytes, each callback called as the transfer ends"""
        out = []
        for _ in range(n):
            q = next((x for x in self.h.queued if x["pipe"] == PIPE_IN), None)
            if q is None:
                break
            self.h.queued.remove(q)
            out.append(bytes(self.m.uc.mem_read(q["buf"], q["len"])))
            self.r.run(q["cb"], q["len"], q["buf"], budget=2_000_000)
            self.free(q)
        return out

    def free(self, q):
        """what stock does with a descriptor once it completed or its pipe was flushed (RETIRE): the controller cleared its
        active bit, the pool takes it back. The rig records descriptors instead of queueing them, so without this a part
        that posts many runs the pool (32) dry"""
        tok = self.L(q["dtd"] + 4)
        self.m.uc.mem_write(q["dtd"] + 4, struct.pack(">I", tok & ~0x80))
        self.r.run(DTD_FREE, q["dtd"], budget=200_000)

    def retire_in(self):
        """EP2 IN's descriptors left after a flush, freed as RETIRE frees them on the DN2"""
        for q in self.ins():
            self.h.queued.remove(q)
            self.free(q)

    def read_back(self, sector, count):
        return self.cmd(101, b"\x03" + struct.pack("<II", sector, count))[0]

    def work(self):
        return self.r.run(self.lay["xf_work"], budget=60_000_000)

    def begin(self, frames, name=b"FAST", fmt=1):
        return self.cmd(18, struct.pack("<IBBI", frames, fmt, 1, 0) + name)

    def start(self, flags=0):
        self.h.queued.clear()
        return self.cmd(101, bytes([1, flags]))[0]

    def end(self, data):
        return self.cmd(20, struct.pack("<I", zlib.adler32(data)))


def header(data, seq, at, magic=b"WX01", kind=1, bad_sum=0, length=None):
    p = data + bytes(-len(data) % 4)
    a = b = 0
    for w in struct.unpack(f">{len(p) // 4}I", p):
        a = (a + w) & 0xFFFFFFFF
        b = (b + a) & 0xFFFFFFFF
    return magic + struct.pack("<IIIIIII", kind, seq, at, len(data) if length is None else length, a ^ bad_sum, b, 0)


def part_mode(a, lay):
    for mode, setting, name in ((2, 0, "USB MIDI"), (6, 1, "OVERBRIDGE")):
        d = Xfer(a, lay, mode=mode, setting=setting)
        r = d.switch(18)
        fact(f"mode: SWITCH 18 from {name}: taken, a re-enumeration announced, nothing changed yet", r.status == 0 and r.action == 1
             and d.sym("xf_on") == 0 and d.mode() == mode, repr(r))
        d.settle()
        again = d.L(UT.COUNTDOWN)
        d.tick_down()
        d.h.get_descriptor(1, 18)
        fact(f"mode: {name} -> TRANSFER: detached and attached again, stock's word 2, our entry", again > 0 and d.mode() == 2
             and d.sym("xf_on") == 1 and d.L(UT.ENTRY) == lay["xf_entry"], f"{again} {d.mode()} {d.L(UT.ENTRY):#x}")
        d.quiet()
        rd = d.read()
        fact(f"mode: READ says 18, temporary, saved {mode}", rd.mode == 18 and rd.flags & 1 and rd.saved == mode, repr(rd))
        d.h.set_config(1)
        d.quiet()
        b = d.back()
        d.settle()
        again = d.L(UT.COUNTDOWN)
        d.tick_down()
        d.h.get_descriptor(1, 18)
        fact(f"mode: SWITCH BACK: {name} with stock's entry, enumerated again", b.status == 0 and again > 0 and d.mode() == mode
             and d.sym("xf_on") == 0 and d.L(UT.ENTRY) == UT.entry_of(mode) and d.L(CTRL2) == 0,
             f"{b} {d.mode()} {d.L(UT.ENTRY):#x} ctrl2 {d.L(CTRL2):#x}")
        del d
        gc.collect()


def part_desc(a, lay):
    d = Xfer(a, lay)
    bos_req, ms_req = bytes([0x80, 6, 0, 15, 0, 0, 0xFF, 0]), bytes([0xC0, 0x20, 0, 0, 7, 0, 0xB2, 0])
    fact("desc: mode off: BOS and the vendor request are left to stock (not answered)", d.request(bos_req) is None
         and d.request(ms_req) is None)
    off = d.request(bytes([0x80, 6, 0, 1, 0, 0, 18, 0]))
    fact("desc: mode off: stock's USB MIDI device descriptor", off is not None and off[10:12] == bytes.fromhex("0401")[::-1] or
         off == bytes.fromhex("120100020000004035193401010001020301"), str(off and off.hex()))
    fact("desc: the mode entered", d.enter())
    dev = d.request(bytes([0x80, 6, 0, 1, 0, 0, 18, 0])) or b""
    fact("desc: device: 18 bytes, USB 2.01, EF/02/01, a product ID stock never uses", len(dev) == 18 and dev[2:7] ==
         bytes([1, 2, 0xEF, 2, 1]) and struct.unpack("<H", dev[10:12])[0] not in (0x0134, 0x0B34, 0x1034), dev.hex())
    cfg = d.request(bytes([0x80, 6, 0, 2, 0, 0, 0xFF, 0])) or b""
    at, seen = 0, []
    while at < len(cfg) and cfg[at]:
        seen.append(cfg[at:at + cfg[at]])
        at += cfg[at]
    ifs = [x for x in seen if x[1] == 4]
    eps = [(x[2], x[3], x[4] | x[5] << 8) for x in seen if x[1] == 5]
    fact("desc: configuration: its length right, 3 interfaces, MIDI's 0 and 1, ours 2 (FF), endpoints 01 81 02 82 bulk 512",
         at == len(cfg) == struct.unpack("<H", cfg[2:4])[0] and cfg[4] == 3 and [x[2] for x in ifs] == [0, 1, 2]
         and ifs[2][5] == 0xFF and ifs[2][4] == 2 and sorted(eps) == [(1, 2, 512), (2, 2, 512), (0x81, 2, 512), (0x82, 2, 512)],
         f"{cfg.hex()} {eps}")
    bos = d.request(bos_req) or b""
    fact("desc: BOS: 33 bytes, one platform capability, Microsoft's UUID, Windows 8.1, the set's length and request",
         len(bos) == 33 and bos[:5] == bytes([5, 15, 33, 0, 1]) and bos[5:9] == bytes([28, 16, 5, 0])
         and bos[9:25] == bytes.fromhex("df60ddd88945c74c9cd2659d9e648a9f") and bos[25:] == bytes([0, 0, 3, 6, 178, 0, 0x20, 0]), bos.hex())
    head = d.request(bytes([0x80, 6, 0, 15, 0, 0, 5, 0])) or b""
    fact("desc: BOS asked for 5 bytes: 5", head == bos[:5])
    ms = d.request(ms_req) or b""
    ok = len(ms) == 178 and struct.unpack("<HHIH", ms[:10]) == (10, 0, 0x06030000, 178) \
        and struct.unpack("<HHBBH", ms[10:18]) == (8, 1, 0, 0, 168) and struct.unpack("<HHBBH", ms[18:26]) == (8, 2, 2, 0, 160)
    at, feats = 26, []
    while ok and at < len(ms):
        n, t = struct.unpack("<HH", ms[at:at + 4])
        if not n:
            break
        feats.append((t, ms[at + 4:at + n]))
        at += n
    name = feats[1][1] if len(feats) == 2 else b""
    fact("desc: the Microsoft set: lengths add up, interface 2, WINUSB, DeviceInterfaceGUIDs", ok and at == 178 and len(feats) == 2
         and feats[0] == (3, b"WINUSB" + bytes(10)) and feats[1][0] == 4 and name[:4] == struct.pack("<HH", 7, 42)
         and name[4:46] == "DeviceInterfaceGUIDs\0".encode("utf-16-le") and name[46:48] == struct.pack("<H", 80)
         and name[48:].decode("utf-16-le").endswith("}\0\0"), ms.hex())
    st = d.request(bytes([0xC1, 0x21, 0, 0, 2, 0, 32, 0]))
    fact("desc: our status request: 32 bytes, idle", st is not None and len(st) == 32 and st[0] == 1 and st[1] == IDLE)
    fact("desc: SET_CONFIGURATION: EP2 both ways, bulk and enabled; the queue heads 512 bytes", d.L(CTRL2) == 0x00C800C8
         and d.L(0x80000100) == d.L(0x80000140) == 0x22000000, f"{d.L(CTRL2):#x}")
    del d
    gc.collect()


def ready(a, lay, n, flags=0, seed=1, d=None):
    """a send begun and started, on a new machine or on D"""
    if d is None:
        d = Xfer(a, lay)
        if not d.enter():
            raise RuntimeError("the mode was not entered")
    else:
        d.request(bytes([0x02, 1, 0, 0, 2, 0, 0, 0]))       # the host's clearHalt: CLEAR_FEATURE(ENDPOINT_HALT) on EP2 OUT
        note(f"clearHalt: ENDPTCTRL2 {d.L(CTRL2):#x}", "")
    d.quiet()
    data = random.Random(seed).randbytes(n)
    st, b = d.begin(n // 2)
    if st != 0:
        raise RuntimeError(f"BEGIN: status {st}")
    k, sector = struct.unpack("<II", b[:8])
    d.writes.clear()
    return d, data, sector, d.start(flags)


def part_send(a, lay):
    n = 3 * BLOCK + 20_002
    d, data, sector, st = ready(a, lay, n)
    fact("send: START taken, one 32-byte descriptor posted", st == 0 and [q["len"] for q in d.ep2()] == [HDR], f"{st} {d.ep2()}")
    fact("send: while it runs an old WRITE is refused, a LIST answered", d.cmd(19, struct.pack("<I", 0) + bytes(64))[0] == 4
         and d.cmd(21, b"\0\0")[0] == 0)
    blocks = [data[i:i + BLOCK] for i in range(0, n, BLOCK)]
    for i in (0, 1):
        d.give(header(blocks[i], i, i * BLOCK))
        posted = [(q["len"], q["buf"] & 0xFFF) for q in d.ep2()]
        d.give(blocks[i])
        if i == 0:
            fact("send: a block's data: four 16 KB descriptors on page boundaries", posted == [(0x4000, 0)] * 4, str(posted))
    fact("send: both buffers full: nothing posted, nothing written yet", not d.ep2() and not d.writes)
    d.work()
    fact("send: the task writes both, a header is posted again", len(d.ep2()) == 1 and d.writes ==
         [(sector, BLOCK), (sector + 128, BLOCK)], f"{d.ep2()} {d.writes}")
    for i in (2, 3):
        d.give(header(blocks[i], i, i * BLOCK))
        d.give(blocks[i])
        d.work()
    s = d.status()
    fact("send: all done, no error, nothing posted after the last block", s.get("state") == DONE and s["done"] == n and not s["err"]
         and not d.ep2(), str(s))
    got = b"".join(d.drive.get(sector + i, b"") for i in range((n + 511) // 512))
    fact("send: the +Drive holds the bytes, zeros to the sector's end", got[:n] == data and not any(got[n:]))
    fact("send: only the sample's sectors were written before END", all(sector <= s0 and s0 + b // 512 <= sector + (n + 511) // 512
         for s0, b in d.writes) and sector > LIB_FIRST, str(d.writes))
    st, _ = d.end(data)
    lst = d.cmd(21, b"\0\0")[1]
    fact("send: END taken, the sample listed", st == 0 and struct.unpack("<I", lst[:4])[0] == 1 and b"FAST" in lst, f"{st} {lst[:40].hex()}")
    d.begin(300, b"OLD")
    old = random.Random(9).randbytes(600)
    ok = all(d.cmd(19, struct.pack("<I", i) + old[i:i + 256])[0] == 0 for i in range(0, 600, 256))
    fact("send: a send by MIDI still works in this mode", ok and d.end(old)[0] == 0)
    d.begin(300, b"OLD")
    d.cmd(19, struct.pack("<I", 0) + old[:256])
    fact("send: START after a first WRITE by MIDI is refused", d.start() == 4)
    del d
    gc.collect()
    d, data, sector, st = ready(a, lay, BLOCK, flags=1)
    d.give(header(data, 0, 0))
    d.give(data)
    d.work()
    s = d.status()
    fact("send: dry: received and checked, nothing written", s["state"] == DONE and s["done"] == BLOCK and not d.writes
         and not d.writes, f"{s} {d.writes}")
    held = d.read().busy
    d.cmd(101, b"\x02")                                     # the DN2, 2026-12-25: SWITCH BACK refused (reason 5) after a dry send
    d.quiet()
    back = d.back()
    fact("send: dry: the open send holds the mode; STOP drops it, then SWITCH BACK is taken", held == 5 and back.status == 0
         and d.end(data)[0] == 1 and not d.writes, f"{held} {back}")
    del d
    gc.collect()


def part_stereo(a, lay):
    """a stereo sample (format 2, 4 bytes a frame: left, right) is never made mono. A stereo build (DN2_STEREO) stores both sides
    and lists it as stereo; another build stops at a size it does not expect and keeps nothing"""
    stereo = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text()).get("stereo", False)
    d = Xfer(a, lay)
    d.enter()
    d.quiet()
    frames = BLOCK // 4 + 1001
    data = random.Random(5).randbytes(4 * frames)
    st, b = d.begin(frames, b"WIDE", 2)
    if st != 0:
        fact("stereo: BEGIN refused by a mono build", not stereo, str(st))
        return
    sector = struct.unpack("<I", b[4:8])[0]
    d.writes.clear()
    d.start()
    blocks = [data[i:i + BLOCK] for i in range(0, len(data), BLOCK)]
    for i, x in enumerate(blocks):
        if d.sym("xf_state") == RUN:
            d.give(header(x, i, i * BLOCK))
        if d.sym("xf_state") == RUN:
            d.give(x)
            d.work()
    s, (st, _) = d.status(), d.end(data)
    lst = d.cmd(21, b"\0\0")[1]
    note("stereo: this build", "stereo" if stereo else "mono")
    if not stereo:
        fact("stereo: a mono build: error 2 (length), END refused, nothing listed", s["state"] == ERROR and s["err"] == 2 and st == 1
             and struct.unpack("<I", lst[:4])[0] == 0 and not d.writes, f"{s} END {st} {lst[:8].hex()}")
        return
    got = b"".join(d.drive.get(sector + i, b"") for i in range((len(data) + 511) // 512))[:len(data)]
    fact("stereo: every frame's left and right on the +Drive as sent", s["state"] == DONE and got == data, str(s))
    fact("stereo: END taken, listed with format 2", st == 0 and struct.unpack("<I", lst[:4])[0] == 1 and b"WIDE" in lst
         and len(lst) > 128 and lst[-4] == 2, f"{st} {lst.hex()}")


def part_bad(a, lay, half=None):
    """one machine for every case: a new BEGIN and START must work after each error"""
    n, d = 2 * BLOCK, None
    cases = (
            ("a wrong magic", 1, lambda b: header(b, 0, 0, magic=b"WX02"), 0), ("an unknown kind", 1, lambda b: header(b, 0, 0, kind=9), 0),
            ("a wrong sequence", 2, lambda b: header(b, 1, 0), 0), ("a wrong offset", 2, lambda b: header(b, 0, 512), 0),
            ("a length over a block", 2, lambda b: header(b, 0, 0, length=BLOCK + 512), 0),
            ("a length of 0", 2, lambda b: header(b, 0, 0, length=0), 0),
            ("a short header", 1, lambda b: header(b, 0, 0)[:20], 0), ("a short block", 3, lambda b: header(b, 0, 0), 512),
            ("a wrong sum", 4, lambda b: header(b, 0, 0, bad_sum=1), 0), ("a write the +Drive refuses", 5, lambda b: header(b, 0, 0), 0))
    for what, err, h, short in cases if half is None else cases[half::2]:
        d, data, sector, st = ready(a, lay, n, d=d)
        fact(f"bad: before {what}: START taken, EP2 not stalled", st == 0 and not d.L(CTRL2) & 1 and d.sym("xf_state") == RUN,
             f"{st} ctrl2 {d.L(CTRL2):#x}")
        d.refuse = err == 5
        d.give(h(data[:BLOCK]))
        if d.sym("xf_state") == RUN:
            d.give(data[:BLOCK - short] if short else data[:BLOCK])
            d.work()
        s = d.status()
        d.refuse = False
        fact(f"bad: {what}: error {err}, EP2 stalled, nothing written, END refused", s["state"] == ERROR and s["err"] == err
             and d.L(CTRL2) & 1 and not d.writes and d.end(data)[0] == 1, f"{s} ctrl2 {d.L(CTRL2):#x} {d.writes}")


def part_ends(a, lay):
    for what in ("STOP", "unplug"):
        d, data, sector, _ = ready(a, lay, 2 * BLOCK)
        d.give(header(data[:BLOCK], 0, 0))
        if what == "STOP":
            d.cmd(101, b"\x02")
        else:
            UT.suspend(d)
        s = d.status()
        fact(f"ends: {what} inside a block: error 7, nothing written, END refused", s["state"] == ERROR and s["err"] == 7
             and not d.writes and d.end(data)[0] == 1, f"{s} {d.writes}")
        fact(f"ends: {what}: no send left open", d.sym_busy() == 0)
        if what == "unplug":
            fact("ends: unplug: the mode is off, the saved USB MIDI", d.sym("xf_on") == 0 and d.mode() == 2)
        st, _ = d.begin(300, b"NEXT")
        x = bytes(600)
        ok = st == 0 and all(d.cmd(19, struct.pack("<I", i) + x[i:i + 256])[0] == 0 for i in range(0, 600, 256))
        fact(f"ends: {what}: the next send by MIDI works", ok and d.end(x)[0] == 0)
        del d
        gc.collect()


def bus_reset(d):
    """the host enumerates the DN2 again (a computer waking, a hub, a driver's reset): stock's bus reset, then the enumeration"""
    d.m.write(0xFC0B0144, struct.pack(">I", d.L(0xFC0B0144) | 0x40))
    d.m.flush()
    d.r.interrupt(0x40)
    d.h.get_descriptor(1, 18)
    d.h.set_config(1)
    d.h.queued.clear()


def whole(d, data, sector, what):
    """the rest of a send that just STARTed on D: every block given and written, END taken, the bytes on the +Drive"""
    for i, at in enumerate(range(0, len(data), BLOCK)):
        d.give(header(data[at:at + BLOCK], i, at))
        d.give(data[at:at + BLOCK])
        d.work()
    s, (st, _) = d.status(), d.end(data)
    got = b"".join(d.drive.get(sector + i, b"") for i in range((len(data) + 511) // 512))[:len(data)]
    fact(f"reconnect: {what}: the next send lands whole", s.get("state") == DONE and st == 0 and got == data, f"{s} END {st}")


def part_reconnect(a, lay):
    """2026-12-28, the User: "the browser could be disconnected, or pc go to sleep. better to try to reconnect cleanly". A host
    that went away without an unplug (a closed page, a crashed browser), or that enumerated the DN2 again (a computer waking,
    a bus reset), leaves no send open: the next START is taken and works, and the lease can still switch back"""
    d, data, sector, _ = ready(a, lay, 2 * BLOCK)
    d.give(header(data[:BLOCK], 0, 0))
    d.advance(14_000)
    d.poll()
    fact("reconnect: idle 9 s: the send still runs", d.sym("xf_state") == RUN)
    d.advance(1_100)
    d.poll()
    s = d.status()
    fact("reconnect: idle 10 s: the send ends (error 8), EP2 stalled, nothing written, END refused", s.get("state") == ERROR
         and s["err"] == 8 and d.L(CTRL2) & 1 and not d.writes and d.end(data)[0] == 1, f"{s} ctrl2 {d.L(CTRL2):#x} {d.writes}")
    fact("reconnect: idle: no send left open (USB MODE could switch back)", d.sym_busy() == 0)
    d, data, sector, st = ready(a, lay, BLOCK + 778, seed=2, d=d)
    fact("reconnect: idle: a new page's START (after its clearHalt) is taken", st == 0 and d.sym("xf_state") == RUN, str(st))
    whole(d, data, sector, "idle")
    del d
    gc.collect()

    d, data, sector, _ = ready(a, lay, 3 * BLOCK, seed=3)
    d.give(header(data[:BLOCK], 0, 0))
    d.give(data[:BLOCK])
    d.give(header(data[BLOCK:2 * BLOCK], 1, BLOCK))
    bus_reset(d)
    s = d.status()
    fact("reconnect: enumerated again inside a block: error 9, the mode still on, no send open, EP2 ready", s.get("state") == ERROR
         and s["err"] == 9 and d.sym("xf_on") == 1 and d.L(CTRL2) == 0x00C800C8 and d.sym_busy() == 0,
         f"{s} on {d.sym('xf_on')} ctrl2 {d.L(CTRL2):#x}")
    d.work()
    fact("reconnect: enumerated again: what was received before is not written", not d.writes and d.end(data)[0] == 1, str(d.writes))
    d.quiet()
    st, b = d.begin(len(data) // 2, b"AGAIN")
    sector = struct.unpack("<I", b[4:8])[0] if st == 0 else 0
    d.writes.clear()
    fact("reconnect: enumerated again: BEGIN and START taken at once", st == 0 and d.start() == 0, str(st))
    whole(d, data, sector, "enumerated again")
    del d
    gc.collect()

    d = Xfer(a, lay)
    d.quiet()
    ok = d.switch(18, lease=10).status == 0
    d.settle()
    d.tick_down()
    d.h.get_descriptor(1, 18)
    d.h.set_config(1)
    d.quiet()
    st, _ = d.begin(1000, b"LEFT")
    d.advance(10 * 1500 + 1)
    d.poll()
    d.settle()
    d.tick_down()
    fact("reconnect: the lease runs out with a BEGIN never started: the BEGIN dropped, back to USB MIDI", ok and st == 0
         and d.sym("xf_on") == 0 and d.sym("ut_mode") == 0 and d.mode() == 2 and d.sym_busy() == 0,
         f"on {d.sym('xf_on')} ut_mode {d.sym('ut_mode')} mode {d.mode()} busy {d.sym_busy()}")
    del d
    gc.collect()


def check_block(h, data, seq, at):
    """a read block's header as the host checks it: magic, kind, number, place, length, both sums"""
    if len(h) != HDR:
        return False
    return h == header(data, seq, at)


def drive_fill(d, sector, n, seed):
    data = random.Random(seed).randbytes(512 * n)
    for i in range(n):
        d.drive[sector + i] = data[512 * i:512 * i + 512]
    return data


def read_all(d, total):
    """the host's side of a whole READ: header, then the block's data, the task woken after each block -> (bytes, all ok)"""
    got, ok, seq = b"", True, 0
    while len(got) < total:
        d.work()
        h = d.take(1)
        if not h:
            return got, False
        n = min(BLOCK, total - len(got))
        body = b"".join(d.take(-(-n // 0x4000)))
        ok = ok and check_block(h[0], body, seq, len(got)) and len(body) == n
        got += body
        seq += 1
    return got, ok


def part_read(a, lay):
    """2026-12-28, the User: fast mode for the big things, samples read back. The DN2 reads; nothing is written"""
    d = Xfer(a, lay)
    if not d.enter():
        raise RuntimeError("the mode was not entered")
    d.quiet()
    first, count = LIB_FIRST + 0x1000, 3 * 128 + 37
    data = drive_fill(d, first, count, 5)
    d.writes.clear()
    st = d.read_back(first, count)
    d.work()
    posted = [q["len"] for q in d.ins()]
    fact("read: READ taken; two blocks posted ahead (a header, four 16 KB pieces, each), nothing on EP2 OUT", st == 0
         and posted == [HDR] + [0x4000] * 4 + [HDR] + [0x4000] * 4 and not d.ep2(), f"{st} {posted}")
    fact("read: while it runs a library write is refused, a LIST answered", d.cmd(18, struct.pack("<IBBI", 100, 1, 1, 0) + b"NO")[0] == 4
         and d.cmd(21, b"\0\0")[0] == 0)
    d.work()
    fact("read: no third block before the host takes one", len(d.ins()) == 10, str(len(d.ins())))
    got, ok = read_all(d, 512 * count)
    s = d.status()
    fact("read: the host gets every sector byte for byte, each block's header and sums right", ok and got == data,
         f"{len(got)} of {len(data)}")
    fact("read: done, no error, nothing left posted, nothing written", s.get("state") == DONE and s["done"] == 512 * count
         and not s["err"] and s["flags"] & 4 and not d.ins() and not d.writes, f"{s} {len(d.ins())} {d.writes}")
    fact("read: over: nothing open (USB MODE could switch back)", d.sym_busy() == 0)
    refused = {"below our region": d.read_back(0x5FFFFF, 2), "no sector": d.read_back(first, 0),
               "past the device": d.read_back(DRIVE_SECTORS - 1, 2)}

    for what in ("STOP", "idle", "refused"):
        d.retire_in()
        d.writes.clear()
        if d.read_back(first, 2 * 128) != 0:
            fact(f"read: {what}: READ taken", False)
            continue
        if what == "refused":
            d.refuse_read = True
        d.work()
        d.take(1)
        if what == "STOP":
            d.cmd(101, b"\x02")
        elif what == "idle":
            d.advance(15_100)
            d.poll()
        d.refuse_read = False
        s, want = d.status(), {"STOP": 7, "idle": 8, "refused": 10}[what]
        stalled = what == "STOP" or d.L(CTRL2) & STALL_IN
        fact(f"read: {what} inside a read: error {want}, EP2 IN stalled, nothing open, nothing written", s.get("state") == ERROR
             and s["err"] == want and stalled and d.sym_busy() == 0 and not d.writes, f"{s} ctrl2 {d.L(CTRL2):#x}")
        d.request(bytes([0x02, 1, 0, 0, 0x82, 0, 0, 0]))     # the host's clearHalt on EP2 IN
        d.retire_in()
        st = d.read_back(first + 7, 3)
        got, ok = read_all(d, 3 * 512)
        fact(f"read: {what}: the next READ works", st == 0 and ok and got == data[7 * 512:10 * 512], f"{st} {len(got)}")
    d.quiet()
    d.begin(300, b"OPEN")
    refused["a BEGIN open"] = d.read_back(first, 1)
    fact("read: refused out of bounds (1) and while a BEGIN is open (4)", list(refused.values()) == [1, 1, 1, 4], str(refused))
    del d
    gc.collect()


PARTS = {"mode": part_mode, "desc": part_desc, "send": part_send, "stereo": part_stereo, "bad1": lambda a, lay: part_bad(a, lay, 0),
         "bad2": lambda a, lay: part_bad(a, lay, 1), "ends": part_ends, "reconnect": part_reconnect, "read": part_read}


def main() -> int:
    p = argparse.ArgumentParser()
    for o in ("--build", "--snapshot", "--work"):
        p.add_argument(o, required=True)
    p.add_argument("--parts", default=",".join(PARTS))
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    for n in [x for x in a.parts.split(",") if x]:
        print(f"[{n}]", flush=True)
        try:
            PARTS[n](a, lay)
        except Exception as e:  # a guest fault or a harness error: the step fails with it
            import traceback
            traceback.print_exc()
            fact(f"{n}: ran to the end ({type(e).__name__}: {e})", False)
        gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "usbxfer.json").write_text(json.dumps({"facts": FACTS, "notes": NOTES}, indent=1, default=str))
    print("USBXFER OK" if good else "USBXFER FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
