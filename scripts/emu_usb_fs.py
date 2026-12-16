"""Full-speed USB AUDIO/MIDI, stage 1 (docs/design/system/usb-fs-audio.md section 7): the gate step `usbfs`.

    emu_usb_fs.py --build BUILD.syx --snapshot SNAP --work DIR [--stock-snapshot-only]

scripts/emu_usb_stall.py's rig (stock 1.12's USB bottom half 0x40006e9a on the UI snapshot, the controller's few registers
modelled) drives a host's SETUP packets in mode 5 with PORTSC's port speed (PSPD, bits 27:26) forced to full speed, then to high
speed, on the build, and the high-speed run again on stock's own image (the control). Hook P (csrc/usbfs, 0x40006f94) must:

  full speed   serve the full-speed configuration (0x148 bytes: iso mps 392, feedback 3, MIDI bulk 64) and the device
               descriptor of stock's PID 0x1034, run our setup copy at SET_CONFIGURATION (dQH caps 392 / 3, MIDI 64), record
               PSPD and the entry it chose, and never set PFSC (PORTSC bit 24)
  high speed   serve STOCK's configuration (the bytes at 0x402fc3c3) and write, at SET_CONFIGURATION, exactly the words stock's own
               image writes (the dQH area, the dTD pools, the rate table, the controller registers): the control beside the positive
  switching    a high-speed SETUP after a full-speed one puts stock's entry back (and the reverse), as one cable move does
  other modes  mode 6 (Overbridge) and mode 2 (MIDI): the entry pointer is never touched

Exit 0 and "USBFS OK" when every fact holds (WORK/usbfs.json)."""

from __future__ import annotations

import argparse
import gc
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_usb_stall as ST  # noqa: E402

FACTS: dict[str, bool] = {}
NOTES: dict[str, object] = {}
PORTSC, ENTRY, MODE = 0xFC0B0184, 0x4058F2A4, 0x4058F2A8
STOCK5 = 0x40287AF0 + 5 * 40
SETUPBUF, SETUPSTAT, BOTTOM_UI = 0x80000028, 0xFC0B01AC, 1
GET_DESC = 0x40005BE2                                   # (len, ptr): the control-IN data of a descriptor request
FS_SETUP_WORDS = {0x80000140: 0x40030000, 0x800001C0: 0x41880000, 0x80000180: 0x41880000}
HS_SETUP_WORDS = {0x80000140: 0x40040000, 0x800001C0: 0x40380000, 0x80000180: 0x40380000}
# what a mode-5 SET_CONFIGURATION writes that depends on the speed: the three audio dQHs, the two MIDI dQHs' caps
SPEED_WORDS = {0x80000140, 0x800001C0, 0x80000180, 0x80000080, 0x800000C0}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


class Args:
    def __init__(self, build, snapshot):
        self.build, self.snapshot = build, snapshot


class Host:
    """a rig plus a host's SETUP packets"""

    def __init__(self, build, snapshot, lay, speed, mode=5, watch=None):
        self.rig = ST.Rig(Args(build, snapshot), lay)
        self.queued: list[dict] = []
        self.watch_hits: dict[int, list[int]] = {}
        if watch:
            from unicorn import UC_HOOK_MEM_WRITE
            lo, hi = watch

            def wrote(uc, access, address, size, value, user):
                pc = uc.reg_read(self.rig.K.UC_M68K_REG_PC)
                h = self.watch_hits.setdefault(pc, [0, 1 << 32, 0])
                h[0] += 1
                h[1], h[2] = min(h[1], address), max(h[2], address + size)
            self.rig.m.uc.hook_add(UC_HOOK_MEM_WRITE, wrote, begin=lo, end=hi - 1)
        self._capture()
        self.m = self.rig.m
        self.lay = lay
        self.served: list[tuple[int, int, bytes]] = []
        from unicorn import UC_HOOK_CODE

        def at_desc(uc, address, size, user):
            sp = uc.reg_read(self.rig.K.UC_M68K_REG_A7)
            ln, ptr = struct.unpack(">II", bytes(uc.mem_read(sp + 4, 8)))
            self.served.append((ln, ptr, bytes(uc.mem_read(ptr, ln)) if 0 < ln <= 0x400 else b""))
        self.m.uc.hook_add(UC_HOOK_CODE, at_desc, begin=GET_DESC, end=GET_DESC)
        self._byterev()
        self.rig.usb_up()                                # stock's own SET_CONFIGURATION path brings the dTD pool up
        self.set_mode(mode)
        self.set_speed(speed)

    def _capture(self):
        """stock's dTD queueing 0x40005a86 (pipe, dtd) replaced by a record of the dTD and a return: what the controller would be given"""
        from unicorn import UC_HOOK_CODE
        K, m = self.rig.K, self.rig.m

        def queue(uc, address, size, user):
            sp = uc.reg_read(K.UC_M68K_REG_A7)
            ret, pipe, dtd = struct.unpack(">III", bytes(uc.mem_read(sp, 12)))
            # what stock's 0x40005a86 does to the dTD before it primes the endpoint (0x40005ab0..0x40005ad4): the frame, the data
            # pointer the OUT reader copies from, and an interrupt on completion when there is a callback
            uc.mem_write(dtd + 44, struct.pack(">I", self.rig.fr & 0x3FFF))
            uc.mem_write(dtd + 48, struct.pack(">I", m.long(dtd + 8)))
            if m.long(dtd + 36) or m.long(dtd + 56):
                uc.mem_write(dtd + 4, struct.pack(">I", m.long(dtd + 4) | 0x8000))
            tok, buf, ln, cb = m.long(dtd + 4), m.long(dtd + 8), m.long(dtd + 32), m.long(dtd + 36)
            n = tok >> 16 & 0x7FFF
            try:
                data = bytes(uc.mem_read(buf, n)) if 0 < n <= 512 else b""
            except Exception:                                  # noqa: BLE001  (an unmapped alias: no data)
                data = b""
            self.queued.append({"pipe": pipe, "dtd": dtd, "tok": tok, "buf": buf, "len": ln, "cb": cb, "data": data})
            uc.reg_write(K.UC_M68K_REG_PC, ret)
            uc.reg_write(K.UC_M68K_REG_A7, sp + 4)
        m.uc.hook_add(UC_HOOK_CODE, queue, begin=0x40005A86, end=0x40005A86)

    def _byterev(self):
        """the emulator's core stops at ColdFire ISA_C's `byterev %dN` (0x02c0 + N), which the setup path reads its packet with
        (it raises the exception reporter): done here as the instruction does it, for every instruction of the USB driver"""
        from unicorn import UC_HOOK_CODE
        K = self.rig.K

        def code(uc, address, size, user):
            op = struct.unpack(">H", bytes(uc.mem_read(address, 2)))[0]
            if op & 0xFFF8 != 0x02C0:
                return
            reg = K.UC_M68K_REG_D0 + (op & 7)
            v = uc.reg_read(reg) & 0xFFFFFFFF
            uc.reg_write(reg, int.from_bytes(v.to_bytes(4, "big"), "little"))
            uc.reg_write(K.UC_M68K_REG_PC, address + 2)
        self.m.uc.hook_add(UC_HOOK_CODE, code, begin=0x40003000, end=0x40007200)
        self.m.uc.hook_add(UC_HOOK_CODE, code, begin=0x46A40000, end=0x46B00000)       # our stubs' own byterev

    def set_mode(self, mode):
        self.m.write(MODE, struct.pack(">I", mode))
        self.m.write(ENTRY, struct.pack(">I", STOCK5 if mode == 5 else 0x40287AF0 + 40 * mode))
        self.m.flush()

    def set_speed(self, pspd):
        sc = struct.unpack(">I", bytes(self.m.uc.mem_read(PORTSC, 4)))[0] & ~(3 << 26)
        self.m.write(PORTSC, struct.pack(">I", sc | pspd << 26))
        self.m.flush()

    def setup(self, req: bytes):
        """one SETUP packet through the bottom half"""
        assert len(req) == 8
        # the controller writes the packet as two little-endian words; the ColdFire stores them as native (big-endian) longs
        self.m.write(SETUPBUF, struct.pack(">II", int.from_bytes(req[:4], "little"), int.from_bytes(req[4:], "little")))
        self.m.write(SETUPSTAT, struct.pack(">I", 1))
        self.m.flush()
        self.rig.fr += 8
        self.rig.interrupt(BOTTOM_UI)

    def get_descriptor(self, kind: int, ln: int):
        self.served.clear()
        self.setup(struct.pack("<BBBBHH", 0x80, 6, 0, kind, 0, ln))
        return self.served[-1] if self.served else None

    def set_config(self, value=1):
        self.setup(struct.pack("<BBHHH", 0, 9, value, 0, 0))

    def L(self, va):
        return self.m.long(va)

    def entry(self):
        return self.L(ENTRY)

    def words(self, addrs):
        return {a: self.L(a) for a in addrs}

    def area(self):
        """what SET_CONFIGURATION leaves: the dQHs and the dTD pool heads, the audio pools, the rate table, the controller's registers"""
        rd = lambda lo, hi: bytes(self.m.uc.mem_read(lo, hi - lo))      # noqa: E731
        regs = bytearray(rd(0xFC0B0140, 0xFC0B01D0))
        regs[0x44] &= 0xF3                               # PORTSC's PSPD bits (27:26): the host speed this script sets, not a write
        return {"dqh": rd(0x80000000, 0x80000200), "pools": rd(0x80008000, 0x80009000),
                "rates": rd(0x4058EEF8, 0x4058EF08), "regs": bytes(regs)}


def part_modes(build, snap, lay, stock_cfg, ours_cfg):
    # ---- full speed
    h = Host(build, snap, lay, speed=0)
    rec = lambda: {k: h.L(lay["usbfs_rec"] + 4 * i) for i, k in enumerate(                      # noqa: E731
        ("magic", "setups", "fs", "stock", "none", "portsc", "mode_chose", "entry", "swaps"))}
    dev = h.get_descriptor(1, 18)
    # (2026-12-12) the record's counts are back (docs/design/system/usb-fs-audio.md section 16)
    fact("fs: the first SETUP records PSPD 00 and mode 5, chose ours", rec()["setups"] == 1 and rec()["fs"] == 1
         and rec()["mode_chose"] == (5 << 8 | 1) and (rec()["portsc"] >> 26) & 3 == 0 and rec()["entry"] == lay["usbfs_entry"],
         str(rec()))
    fact("fs: the entry pointer is our copy", h.entry() == lay["usbfs_entry"], f"{h.entry():#x}")
    fact("fs: the device descriptor is stock's (PID 0x1034, 18 bytes)",
         dev is not None and dev[0] == 18 and dev[2] == bytes.fromhex("12010002ef02014035193410010001020301"), str(dev))
    cfg = h.get_descriptor(2, 0x148)
    fact("fs: the configuration served is the full-speed one, 0x148 bytes", cfg is not None and cfg[0] == 0x148 and cfg[2] == ours_cfg,
         "" if cfg is None else f"len {cfg[0]:#x}, {sum(a != b for a, b in zip(cfg[2], ours_cfg))} bytes differ")
    fact("fs: ... which is not stock's", cfg is not None and cfg[2] != stock_cfg)
    iso = [cfg[2][i:i + 7] for i in range(0, len(cfg[2])) if cfg[2][i:i + 2] in (b"\x07\x05",)] if cfg else []
    mps = {e[2]: e[4] | e[5] << 8 for e in iso if e[2] in (3, 0x82, 0x83)}
    fact("fs: iso OUT 0x03 and IN 0x83 mps 392, feedback 0x82 mps 3", mps == {3: 392, 0x82: 3, 0x83: 392}, str(mps))
    bulk = [cfg[2][i + 2:i + 6] for i in range(len(cfg[2]) - 9) if cfg[2][i:i + 2] == b"\x09\x05"] if cfg else []
    fact("fs: MIDI bulk endpoints 0x01 and 0x81 mps 64", sorted((b[0], b[2] | b[3] << 8) for b in bulk) == [(1, 64), (0x81, 64)], str(bulk))
    h.set_config(1)
    got = h.words(FS_SETUP_WORDS)
    fact("fs: SET_CONFIGURATION ran our setup copy: dQH caps EP2 IN 0x40030000, EP3 IN / OUT 0x41880000", got == FS_SETUP_WORDS,
         str({hex(a): hex(v) for a, v in got.items()}))
    fact("fs: ... and the MIDI dQHs are the 64-byte ones (0x20400000)", h.words([0x80000080, 0x800000C0]) ==
         {0x80000080: 0x20400000, 0x800000C0: 0x20400000}, str({hex(a): hex(v) for a, v in h.words([0x80000080, 0x800000C0]).items()}))
    fact("fs: PFSC (PORTSC bit 24) was never set", not h.L(PORTSC) >> 24 & 1, f"{h.L(PORTSC):#x}")
    fs_area = h.area()
    # ---- a cable moved to a high-speed host: the next SETUP puts stock's entry back
    h.set_speed(2)
    h.get_descriptor(1, 18)
    fact("switch: a high-speed SETUP after a full-speed one puts stock's entry 5 back", h.entry() == STOCK5 and rec()["stock"] == 1
         and rec()["mode_chose"] == (5 << 8 | 0), str(rec()))
    back = h.get_descriptor(2, 0x148)
    fact("switch: ... and the configuration served is stock's", back is not None and back[2] == stock_cfg)
    h.set_speed(0)
    h.get_descriptor(1, 18)
    fact("switch: and full speed again takes ours again", h.entry() == lay["usbfs_entry"] and rec()["mode_chose"] == (5 << 8 | 1), str(rec()))
    del h
    gc.collect()
    # ---- high speed on the build (the positive for 'stock's exact words') and on stock (the control)
    hb = Host(build, snap, lay, speed=2)
    hb.get_descriptor(1, 18)
    fact("hs: the entry stays stock's entry 5, the record says high speed", hb.entry() == STOCK5 and
         struct.unpack(">I", bytes(hb.m.uc.mem_read(lay["usbfs_rec"] + 0x18, 4)))[0] == 5 << 8 | 0 and
         struct.unpack(">I", bytes(hb.m.uc.mem_read(lay["usbfs_rec"] + 12, 4)))[0] == 1)
    cfg_hs = hb.get_descriptor(2, 0x148)
    fact("hs: the configuration served is stock's, byte for byte", cfg_hs is not None and cfg_hs[0] == 0x148 and cfg_hs[2] == stock_cfg)
    hb.set_config(1)
    fact("hs: SET_CONFIGURATION wrote the high-speed words (0x40040000, 0x40380000 x2)", hb.words(HS_SETUP_WORDS) == HS_SETUP_WORDS)
    hs_area = hb.area()
    del hb
    gc.collect()
    hs = Host(None, snap, lay, speed=2)                  # stock's image, no mod
    hs.get_descriptor(1, 18)
    hs_cfg = hs.get_descriptor(2, 0x148)
    fact("control: stock's own image serves the same configuration", hs_cfg is not None and hs_cfg[2] == stock_cfg)
    hs.set_config(1)
    st_area = hs.area()
    for k in st_area:
        same = st_area[k] == hs_area[k]
        first = next((i for i, (x, y) in enumerate(zip(st_area[k], hs_area[k])) if x != y), None)
        fact(f"hs: the build's {k} after SET_CONFIGURATION equal stock's own image's, every byte", same,
             "" if same else f"first difference at +{first:#x}")
    diff = [i for i, (x, y) in enumerate(zip(fs_area["dqh"], st_area["dqh"])) if x != y]
    words = sorted({0x80000000 + (i & ~3) for i in diff})
    fact("fs: its dQH words differ from stock's only at the speed-dependent ones", set(words) <= SPEED_WORDS and len(words) >= 3,
         str([hex(w) for w in words]))
    for k in ("pools", "rates", "regs"):
        off = [i for i, (x, y) in enumerate(zip(fs_area[k], st_area[k])) if x != y]
        fact(f"fs: our setup copy leaves the {k} as stock's setup does, every byte", not off,
             f"differs at +{', +'.join(f'{i:#x}' for i in off[:8])}")
    NOTES["fs_dqh_words_differing_from_stock"] = [hex(w) for w in words]
    del hs
    gc.collect()


# ---- stage 2: the audio path ------------------------------------------------------------------------------------------------
FS_IN, FS_OUT, FS_END = 0x80009700, 0x8000AF80, 0x8000C800
SRAM_LO, SRAM_HI = 0x80009700, 0x8000CB40               # what the mod claims (stock clears it and uses nothing in it)
IN_FILL, OUT_READER, IN_CB = 0x40003D00, 0x40003EDE, 0x400039FE
RATE_TABLE, FB_BUF = 0x4058EEF8, 0x4E709300
# what may write the SRAM range while a mode-5 stream runs: stock's clear/memset (0x4013419c, the setup's clear and the prime's),
# and the IN fill's copy of the frames (0x40003d00 .. 0x40003ed8)
SRAM_WRITERS = ((0x40134000, 0x40135000), (0x40003D00, 0x40003ED8))


def swap32(b: bytes) -> bytes:
    return b"".join(b[i:i + 4][::-1] for i in range(0, len(b) - len(b) % 4, 4))


def frames(k0: int, n: int) -> bytes:
    """frames k0..k0+n of a counter stream: (0x10000000 + k, 0x20000000 + k) as two big-endian longs, never the reader's sentinel"""
    return b"".join(struct.pack(">II", 0x10000000 + k, 0x20000000 + k) for k in range(k0, k0 + n))


def stream(h: Host, rate_raw: int, in_calls: int, out_packets: int, tag: str = ""):
    """IN: SET_INTERFACE (interface 2, alt 1) then IN_CALLS calls of the audio interrupt's fill (32 frames each); OUT: SET_INTERFACE
    (interface 1, alt 1), then OUT_PACKETS host packets (384 / 392 bytes) completed one at a time and taken by the reader. Returns
    what was queued, the frames the reader delivered, the feedback words."""
    rig, m = h.rig, h.m
    h.set_config(1)
    for i in range(4):
        m.write(RATE_TABLE + 4 * i, struct.pack(">I", rate_raw))
    m.flush()
    h.queued.clear()
    # IN
    h.setup(struct.pack("<BBHHH", 0x01, 0x0B, 1, 2, 0))
    q_prime = [q for q in h.queued if q["pipe"] == 7]
    m.write(0x4664BF40, struct.pack(">I", 0))
    m.write(0x4664BE08, struct.pack(">I", 0))            # the SOF stamp: a phase of 0 frames, so no frame is skipped
    m.flush()
    rig.run(IN_CB)                                       # the first IN packet's completion callback: the stream may be fed
    src = rig.buf
    for c in range(in_calls):
        m.write(src, frames(32 * c, 32))
        m.flush()
        rig.run(IN_FILL, src, 32, budget=2_000_000)
    q_in = [q for q in h.queued if q["pipe"] == 7]
    # the callback's phase mask: a stamp that makes the phase 40 frames
    m.write(0x4664BE08, struct.pack(">I", 40 * 512 - 256))
    m.write(0x4058EEC4, struct.pack(">I", 0))
    m.write(0x4058EED4, struct.pack(">I", 1))
    m.flush()
    rig.run(IN_CB)
    phase = m.long(0x4058EEC4)
    m.write(0x4058EEC4, struct.pack(">I", 0))
    m.flush()
    # OUT
    h.queued.clear()
    h.setup(struct.pack("<BBHHH", 0x01, 0x0B, 1, 1, 0))
    posts = [q for q in h.queued if q["pipe"] == 3]
    fbs = [q for q in h.queued if q["pipe"] == 6]
    fb_words = [bytes(m.uc.mem_read(q["buf"], 4)) for q in fbs]
    m.write(0x4664BE08, struct.pack(">I", 0))
    m.flush()
    rig.run(0x40003A52)                                  # the first OUT packet's completion callback: the reader may take frames (phase 0)
    got, sent, k, sizes = b"", b"", 0, []
    dst = rig.buf + 0x20000
    NOTES[f"{tag}: out head, first tokens"] = [hex(m.long(0x4058EEB0))] + [hex(q["tok"]) for q in posts[:3]]

    def next_active():
        p = m.long(0x4058EEB0)
        for _ in range(48):
            if not p:
                return None
            if (m.long(p + 4) & 0xFF) == 0x80:
                return p
            p = m.long(p + 52)
        return None
    for i in range(out_packets):
        while len(sent) // 8 - len(got) // 8 < 64:       # the host has sent a packet before the interrupt wants more
            d = next_active()
            if d is None:
                break
            nmax = m.long(d + 32)                        # the dTD's length: 392 at full speed (stock 56): 49, 48, 48 frames (6, 6, 7)
            n = nmax - (8 if len(sizes) % 3 else 0)
            sizes.append(n)
            data = frames(k, n // 8)
            m.write(m.long(d + 8), data)
            m.write(d + 4, struct.pack(">I", (m.long(d + 32) - n) << 16))   # done: the bytes not sent in the high half, status 0
            sent += data
            k += n // 8
            m.flush()
        m.write(dst, b"\xAA" * 256)
        m.flush()
        rig.run(OUT_READER, dst, 32, budget=3_000_000)
        got += bytes(m.uc.mem_read(dst, 256))
    reposts = [q for q in h.queued if q["pipe"] == 3][16:] if len(posts) >= 16 else []
    fb_after = [bytes(m.uc.mem_read(q["buf"], 4)) for q in h.queued if q["pipe"] == 6]
    rec = {k_: m.long(h.lay["usbfs_rec"] + off) for k_, off in (("in_pkts", 0x64), ("in_frames", 0x68), ("in_min", 0x6C), ("in_max", 0x70),
           ("in_odd", 0x74), ("in_primes", 0x78), ("out_posts", 0x7C), ("out_done", 0x80), ("out_bytes", 0x84), ("out_odd", 0x88),
           ("fb_posts", 0x8C), ("fb_last", 0x90), ("fb_odd", 0x94))} if "usbfs_rec" in h.lay and h.lay["usbfs_rec"] else {}
    return {"prime": q_prime, "in": q_in, "phase": phase, "posts": posts, "fb": fbs, "fb_words": fb_words, "fb_after": fb_after,
            "got": got, "sent": sent, "sizes": sizes, "reposts": reposts, "rec": rec}


def state(h: Host):
    rd = lambda lo, hi: bytes(h.m.uc.mem_read(lo, hi - lo))      # noqa: E731
    return {"sram": rd(0x80008000, 0x8000DB40), "g1": rd(0x4058EE58, 0x4058EF10), "g2": rd(0x40287A78, 0x40287A98),
            "fb": rd(FB_BUF, FB_BUF + 64)}


def part_audio(build, snap, lay, stock_cfg):
    IN_CALLS, OUT_PKTS = 1500, 700
    # ---- full speed, nominal 48 kHz (6.0 frames per FRINDEX unit)
    h = Host(build, snap, lay, speed=0, watch=(SRAM_LO, SRAM_HI))
    h.get_descriptor(1, 18)
    fs = stream(h, 0x60000, IN_CALLS, OUT_PKTS, 'fs')
    hits = dict(h.watch_hits)
    fs_state = state(h)
    on = h.L(lay["usbfs_on"])
    fact("fs: usbfs_on is 1 while the full-speed entry is the host's", on == 1, str(on))
    pr, pk = fs["prime"], fs["in"]
    fact("fs IN: the start primes 2 silent packets of 384 bytes", len(pr) == 2 and all((q["tok"] >> 16 & 0x7FFF) == 384 and q["data"] == bytes(384) for q in pr),
         str([(q["tok"] >> 16 & 0x7FFF) for q in pr]))
    lens = [q["tok"] >> 16 & 0x7FFF for q in pk]
    body = pk[len(pr):] if len(pk) > len(pr) else []
    blens = [x >> 16 & 0x7FFF for x in (q["tok"] for q in body)]
    fact("fs IN: every packet is 48 or 49 frames (384 / 392 bytes), none over 392", bool(blens) and set(blens) <= {384, 392}, str(sorted(set(blens))))
    fact("fs IN: 1,000 packets carry 48,000 frames +- 1 at 6.0 frames per FRINDEX unit",
         len(body) >= 1000 and abs(sum(x // 8 for x in blens[:1000]) - 48000) <= 1, f"{len(body)} packets, {sum(x // 8 for x in blens[:1000])} frames")
    fact("fs IN: the ring slots are 392 bytes apart inside 0x80009700..0x8000af80",
         all(FS_IN <= q["buf"] < FS_OUT and (q["buf"] - FS_IN) % 392 == 0 for q in pk), str([hex(q["buf"]) for q in pk[:3]]))
    want = swap32(frames(0, 32 * IN_CALLS))
    have = b"".join(q["data"] for q in body)
    fact("fs IN: the frames sent are the frames the audio interrupt gave, in order (byte-swapped as stock's fill does), none lost or repeated",
         len(have) > 8 * 32 * (IN_CALLS - 4) and have == want[:len(have)], f"{len(have)} bytes")
    fact("fs IN: the SOF-phase mask keeps a phase of 40 frames (stock's 31 would fold it to 8)", fs["phase"] == 40, str(fs["phase"]))
    fact("fs OUT: 16 dTDs of 392 bytes at 0x8000af80 + 392 x slot", len(fs["posts"]) == 16 and all(
        (q["tok"] >> 16 & 0x7FFF) == 392 and q["len"] == 392 and q["buf"] == FS_OUT + 392 * i for i, q in enumerate(fs["posts"])),
         str([(q["tok"] >> 16 & 0x7FFF, hex(q["buf"])) for q in fs["posts"][:3]]))
    fact("fs OUT: 16 feedback dTDs of 3 bytes", len(fs["fb"]) == 16 and all((q["tok"] >> 16 & 0x7FFF) == 3 and q["len"] == 3 for q in fs["fb"]),
         str([(q["tok"] >> 16 & 0x7FFF) for q in fs["fb"][:3]]))
    fact("fs OUT: the feedback is 10.14 frames per ms: 48.0 = bytes 00 00 0C", all(w[:3] == b"\x00\x00\x0c" for w in fs["fb_words"]),
         str([w.hex() for w in fs["fb_words"][:2]]))
    n_got = len(fs["got"])
    exp = swap32(fs["sent"])
    first = next((i for i, (x, y) in enumerate(zip(fs["got"], exp)) if x != y), None)
    NOTES["fs OUT: first difference, got/expected"] = [first, fs["got"][(first or 0):(first or 0) + 16].hex(), exp[(first or 0):(first or 0) + 16].hex(), len(exp)]
    fact("fs OUT: the reader hands the audio interrupt the frames of 384 / 392 byte packets, in order",
         fs["sent"] and fs["got"][:8 * 32 * 300] == swap32(fs["sent"])[:8 * 32 * 300] and n_got >= 8 * 32 * 300, f"{n_got} bytes delivered")
    fact("fs OUT: each taken packet is posted again as a 392-byte dTD and its feedback as 3 bytes",
         len(fs["reposts"]) > 100 and all((q["tok"] >> 16 & 0x7FFF) == 392 and FS_OUT <= q["buf"] < FS_END for q in fs["reposts"]) and
         all(w[:3] == b"\x00\x00\x0c" for w in fs["fb_after"]), f"{len(fs['reposts'])} reposts")
    # (2026-12-12) the audio path's counters are back (removed 2026-12-05 for room; docs/design/system/usb-fs-audio.md section 16)
    r = fs["rec"]
    fact("fs: the record counts the IN packets (1,000 +-), 48 to 49 frames each, none odd", r["in_pkts"] >= 1000 and r["in_min"] == 48
         and r["in_max"] in (48, 49) and r["in_odd"] == 0 and r["in_primes"] == 1, str(r))
    fact("fs: the record counts the OUT packets and bytes, the feedback and its last value 0x000C0000, none odd",
         r["out_done"] > 100 and r["out_bytes"] >= 384 * r["out_done"] and r["out_odd"] == 0 and r["fb_last"] == 0xC0000 and r["fb_odd"] == 0
         and r["out_posts"] == 16 + len(fs["reposts"]), str(r))
    # the SRAM watch: what wrote the claimed range during the mode-5 setup and the streaming
    outside = {pc: v for pc, v in hits.items() if not any(lo <= pc < hi for lo, hi in SRAM_WRITERS)}
    NOTES["sram_writers"] = {hex(pc): [v[0], hex(v[1]), hex(v[2])] for pc, v in sorted(hits.items())}
    fact("sram: during SET_CONFIGURATION and streaming only stock's clear / memset and the IN fill's copy write 0x80009700..0x8000cb40",
         bool(hits) and not outside, str({hex(pc): v[0] for pc, v in outside.items()}))
    fact("sram: nothing outside the two rings was written by the fill, the prime or the posts (bytes 0x8000c800..0x8000cb40 stay as the clear left them)",
         all(v[2] <= FS_END or any(lo <= pc < hi for lo, hi in ((0x40134000, 0x40135000),)) for pc, v in hits.items()), "")
    del h
    gc.collect()
    # ---- full speed, a clock 0.01 % fast and 0.01 % slow: packets of 48 / 49 and 47 / 48 frames, the feedback follows
    for raw, tag, lo, hi in ((0x60020, "fast", 48, 49), (0x5FFDF, "slow", 47, 48)):
        hh = Host(build, snap, lay, speed=0)
        hh.get_descriptor(1, 18)
        s = stream(hh, raw, 1500, 10, tag)
        b = [q["tok"] >> 16 & 0x7FFF for q in s["in"][len(s["prime"]):]]
        fr = sum(x // 8 for x in b[:990])
        expect = 990 * 8 * raw / 65536
        fact(f"fs {tag}: 990 packets carry {expect:.1f} frames +- 1.5, every packet {lo} or {hi} frames", set(x // 8 for x in b) <= {lo, hi} and abs(fr - expect) <= 1.5,
             f"{fr} frames, {sorted(set(x // 8 for x in b))}")
        want_fb = (raw * 2).to_bytes(4, "little")[:3]
        fact(f"fs {tag}: the feedback is r x 2 in 10.14: {want_fb.hex()}", all(w[:3] == want_fb for w in s["fb_words"]), str([w.hex() for w in s["fb_words"][:2]]))
        del hh
        gc.collect()
    # ---- high speed on the build and on stock's own image: the same bytes, every one
    hb = Host(build, snap, lay, speed=2)
    hb.get_descriptor(1, 18)
    sb = stream(hb, 0x60000, IN_CALLS, OUT_PKTS, 'hs build')
    stb = state(hb)
    fact("hs: usbfs_on is 0", hb.L(lay["usbfs_on"]) == 0)
    del hb
    gc.collect()
    hs = Host(None, snap, lay, speed=2)
    hs.get_descriptor(1, 18)
    ss = stream(hs, 0x60000, IN_CALLS, OUT_PKTS, 'hs stock')
    sts = state(hs)
    fact("control: stock's image primes 11 packets of 48 bytes, then 6 frames a packet", len(ss["prime"]) == 11 and all((q["tok"] >> 16 & 0x7FFF) == 48 for q in ss["prime"]))
    key = lambda qs: [(q["pipe"], q["tok"], q["buf"], q["len"], q["cb"], q["data"]) for q in qs]      # noqa: E731
    for what in ("prime", "in", "posts", "fb", "reposts"):
        fact(f"hs: the build's {what} dTDs equal stock's own image's, every field and byte", key(sb[what]) == key(ss[what]),
             f"{len(sb[what])} / {len(ss[what])}")
    fact("hs: the frames the reader delivered equal stock's own image's", sb["got"] == ss["got"] and len(sb["got"]) > 0)
    fact("hs: the feedback words equal stock's own image's", sb["fb_words"] == ss["fb_words"] and sb["fb_after"] == ss["fb_after"])
    for k in stb:
        off = next((i for i, (x, y) in enumerate(zip(stb[k], sts[k])) if x != y), None)
        fact(f"hs: the build's {k} memory after the whole run equals stock's own image's, every byte", off is None, f"first difference at +{off:#x}" if off is not None else "")
    fact("hs: the record counted nothing (flag off)", all(v in (0, 0xFFFFFFFF) for v in sb["rec"].values()), str(sb["rec"]))
    del hs
    gc.collect()


def part_auto(build, snap, lay):
    """2026-11-30: the automatic switch. A full-speed host on mode 6 or 2 gets mode 5 through stock's own mode switch (0x40006c16);
    unplug / suspend, a high-speed SETUP and a menu change put the saved mode back or forget it; a high-speed host is never touched"""
    saved_at, rec = lay["usbfs_saved"], lay["usbfs_rec"]
    for mode in (6, 2):
        stock_entry = 0x40287AF0 + 40 * mode
        h = Host(build, snap, lay, speed=0, mode=mode)
        h.get_descriptor(1, 18)
        fact(f"auto, mode {mode}, full speed: the first SETUP switches to mode 5", h.L(MODE) == 5, f"mode {h.L(MODE)}")
        fact(f"auto, mode {mode}: the mode to go back to is kept", h.L(saved_at) == mode, str(h.L(saved_at)))
        fact(f"auto, mode {mode}: stock's own switch set mode 5's entry", h.entry() == STOCK5, f"{h.entry():#x}")
        fact(f"auto, mode {mode}: one switch recorded", h.L(rec + 0x24) == 1 and h.L(rec + 0x2C) == mode, f"{h.L(rec + 0x24)} {h.L(rec + 0x2C)}")
        h.get_descriptor(1, 18)                              # the host re-enumerates: now mode 5 at full speed
        fact(f"auto, mode {mode}: the re-enumeration SETUP gets the full-speed entry", h.entry() == lay["usbfs_entry"] and h.L(MODE) == 5, f"{h.entry():#x}")
        fact(f"auto, mode {mode}: no second switch while switched", h.L(rec + 0x24) == 1 and h.L(MODE) == 5 and h.L(saved_at) == mode)
        h.m.write(0xFC0B0144, struct.pack(">I", h.L(0xFC0B0144) | 0x100))
        h.rig.interrupt(0x100)                               # the host went away: suspend
        fact(f"auto, mode {mode}: unplug puts the saved mode back", h.L(MODE) == mode and h.entry() == stock_entry and h.L(saved_at) == 0,
             f"mode {h.L(MODE)} entry {h.entry():#x} saved {h.L(saved_at)}")
        fact(f"auto, mode {mode}: one restore recorded", h.L(rec + 0x28) == 1, str(h.L(rec + 0x28)))
        del h
        gc.collect()
        h = Host(build, snap, lay, speed=0, mode=mode)       # a high-speed host appears while switched
        h.get_descriptor(1, 18)
        h.set_speed(2)
        h.get_descriptor(1, 18)
        fact(f"auto, mode {mode}: a high-speed SETUP while switched puts the saved mode back", h.L(MODE) == mode and h.L(saved_at) == 0 and h.entry() == stock_entry,
             f"mode {h.L(MODE)} saved {h.L(saved_at)} entry {h.entry():#x}")
        del h
        gc.collect()
        h = Host(build, snap, lay, speed=0, mode=mode)       # the menu picks another mode while switched
        h.get_descriptor(1, 18)
        h.set_mode(2 if mode == 6 else 6)
        h.set_speed(2)
        h.get_descriptor(1, 18)
        fact(f"auto, mode {mode}: a menu choice wins (nothing switched back over it)", h.L(saved_at) == 0 and h.L(MODE) == (2 if mode == 6 else 6),
             f"mode {h.L(MODE)} saved {h.L(saved_at)}")
        del h
        gc.collect()
        h = Host(build, snap, lay, speed=2, mode=mode)       # control: a high-speed host is never touched
        before = h.entry()
        h.get_descriptor(1, 18)
        h.get_descriptor(2, 0x40)
        fact(f"auto, mode {mode}: a high-speed host changes nothing", h.L(MODE) == mode and h.entry() == before and h.L(saved_at) == 0
             and h.L(rec + 0x24) == 0,
             f"mode {h.L(MODE)} entry {h.entry():#x}")
        del h
        gc.collect()
    # every connect is detected again, no restart: jank, then the Mac (no unplug event seen), then jank again, then unplug, then jank again
    h = Host(build, snap, lay, speed=0, mode=6)
    seen = []
    for what, speed, unplug in (("jank", 0, False), ("jank re-enumerates", 0, False), ("the Mac", 2, False), ("the Mac again", 2, False),
                                ("jank again", 0, False), ("jank re-enumerates", 0, False), ("unplug", 0, True), ("the Mac", 2, False),
                                ("jank a third time", 0, False)):
        h.set_speed(speed)
        if unplug:
            h.m.write(0xFC0B0144, struct.pack(">I", h.L(0xFC0B0144) | 0x100))
            h.rig.interrupt(0x100)
        else:
            h.get_descriptor(1, 18)
        seen.append((what, h.L(MODE), h.L(saved_at)))
    want = [("jank", 5, 6), ("jank re-enumerates", 5, 6), ("the Mac", 6, 0), ("the Mac again", 6, 0), ("jank again", 5, 6),
            ("jank re-enumerates", 5, 6), ("unplug", 6, 0), ("the Mac", 6, 0), ("jank a third time", 5, 6)]
    fact("auto: jank, the Mac, jank, unplug, the Mac, jank: every connect detected again, the saved mode (6) back each time, no restart",
         seen == want, f"{seen}")
    del h
    gc.collect()
    # the switch is stock's own: the same memory as a direct call of 0x40006c16(5) (the menu's way), in stock's USB state
    ra = Host(build, snap, lay, speed=0, mode=6)
    ra.get_descriptor(1, 18)
    rb = Host(build, snap, lay, speed=2, mode=6)         # the same SETUP, served in mode 6 untouched (a high-speed host), then the menu's switch
    rb.get_descriptor(1, 18)
    rb.rig.call2(0x40006C16, 5)
    area = lambda h: bytes(h.m.uc.mem_read(0x4058E000, 0x2000))        # noqa: E731
    xa, xb = area(ra), area(rb)
    diff = [i for i, (x, y) in enumerate(zip(xa, xb)) if x != y]
    fact("auto: the switch leaves stock's USB state exactly as stock's own mode switch does", not diff, "differs at " + ", ".join(f"{0x4058E000 + i:#x}:{xa[i]:02x}/{xb[i]:02x}" for i in diff[:16]) if diff else "")
    del ra, rb
    gc.collect()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    code = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    lay = code["layout"]
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    if "usbfs_rec" not in lay:
        print("USBFS FAILED: usbfs_rec not in the layout")
        return 1
    import os
    stock = pathlib.Path(os.environ["DT2_SECTIONS"], "section_3_MAIN_OS.bin").read_bytes()
    base = 0x40000400
    stock_cfg = bytearray(stock[0x402FC3C3 - base:0x402FC3C3 - base + 0x148])
    stock_cfg[2:4] = b"\x48\x01"                           # stock's code patches wTotalLength into its table at 0x40006800
    stock_cfg = bytes(stock_cfg)
    # our configuration: stock's table with the nine bytes the build patches in while the host is full speed (csrc/usbfs/usbfs.c PATCH)
    ours_cfg = bytearray(stock_cfg)
    for at, fs_b in ((0xA3, 0x88), (0xA4, 0x01), (0xB2, 0x03), (0xE1, 0x88), (0xE2, 0x01), (0x130, 0x40), (0x131, 0x00), (0x13E, 0x40), (0x13F, 0x00)):
        ours_cfg[at] = fs_b
    ours_cfg = bytes(ours_cfg)
    fact("the full-speed configuration differs from stock's in exactly 9 bytes (iso OUT and IN mps, feedback mps, the two bulk mps)",
         sum(x != y for x, y in zip(stock_cfg, ours_cfg)) == 9 and len(ours_cfg) == 0x148)
    for n, fn in (("modes", lambda: part_modes(a.build, a.snapshot, lay, stock_cfg, ours_cfg)),
                  ("auto", lambda: part_auto(a.build, a.snapshot, lay)),
                  ("audio", lambda: part_audio(a.build, a.snapshot, lay, stock_cfg))):
        print(f"[{n}]", flush=True)
        try:
            fn()
        except Exception as e:  # noqa: BLE001  a guest fault or a harness error: the step fails with it
            import traceback
            traceback.print_exc()
            fact(f"{n}: ran to the end ({type(e).__name__}: {e})", False)
        gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "usbfs.json").write_text(json.dumps({"facts": FACTS, "notes": NOTES}, indent=1, default=str))
    print("USBFS OK" if good else "USBFS FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
