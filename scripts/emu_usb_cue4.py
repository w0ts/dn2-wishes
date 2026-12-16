"""USB CUE's 4 channels at high speed (docs/design/sampling/cue-usb.md section 12): the gate step `usbcue4`.

    emu_usb_cue4.py --build BUILD.syx --snapshot SNAP --work DIR

scripts/emu_usb_fs.py's rig (stock 1.12's USB bottom half on the UI snapshot, the controller's few registers modelled, ENDPTFLUSH
read as done) drives a high-speed host's SETUP packets and the IN fill 0x40003d00, on the build and on stock's own image:

  plain    USB AUDIO/MIDI after USB CUE was chosen and left (stock's setting 2, WSET bit 12 set then cleared, as hook S clears
           it): the configuration served is stock's, byte for byte, and SET_CONFIGURATION, the IN prime, every IN / OUT /
           feedback dTD (fields and bytes) and the memory after the stream are stock's own image's
  cue4     USB CUE chosen (setting 2 + bit 12), a high-speed host: our entry, the configuration stock's but for its three
           4-channel bytes (terminal 5's and AS_GENERAL's channels 4, iso IN 0x83 max packet 112), EP3 IN's capability
           0x40700000; the IN prime 11 silent packets of 96 bytes in 112-byte slots at 0x80009700; the fill counts 8-byte
           units (64 a call): 96-byte packets at 48 kHz (6 frames of 16 bytes), the bytes the fill was given in order,
           every packet a whole number of 4-channel frames at a clock 0.01 % fast or slow too; the SOF phase in units;
           the silent frame (usbfs_silent) clears and gives the 4-channel buffer
  again    a row changed by hand while a high-speed host is connected: USB CUE from USB AUDIO/MIDI and back makes the host
           enumerate again (stock's teardown and deferred attach, each once), its next SETUP gets the other configuration;
           USB CUE chosen again changes nothing; a full-speed host is never re-enumerated (2 channels both ways); an unplug
           ends the 4 channels

(What skl_usbout puts in the 4-channel buffer, frame by frame, is checked by emu_cue.py on the audio frame itself.)
Exit 0 and "USBCUE4 OK" when every fact holds (WORK/usbcue4.json)."""

from __future__ import annotations

import argparse
import gc
import importlib
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
FS = importlib.import_module("emu_usb_fs")

FACTS: dict[str, bool] = {}
NOTES: dict[str, object] = {}
SETTING, SET_USBCUE = 0x405CE898, 0x1000
SETTER, DETACH, ATTACH = 0x400BB7BA, 0x40006BAC, 0x40006BC6
FS_IN, SLOT4, IN_FILL, OUT1 = 0x80009700, 112, 0x40003D00, 0x4664C074
CFG4 = {0x44: 0x04, 0xD1: 0x04, 0xE1: 0x70}           # usbfs.c PATCH's third column, where it differs from stock


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"  {'ok ' if ok else 'BAD'} {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def choose(h: FS.Host, lay, cue: bool) -> None:
    """what USB CONFIG leaves: stock's setting 2 (USB AUDIO/MIDI), WSET bit 12 set (USB CUE) or cleared"""
    h.m.write(SETTING, bytes([2]))
    bits = h.L(lay["set_bits"])
    h.m.write(lay["set_bits"], struct.pack(">I", bits | SET_USBCUE if cue else bits & ~SET_USBCUE))
    h.m.flush()


def counter(h: FS.Host, addrs):
    """calls of each address, counted (the code runs on)"""
    from unicorn import UC_HOOK_CODE
    n = {a: 0 for a in addrs}

    def hit(uc, address, size, user):
        n[address] += 1
    for a in addrs:
        h.m.uc.hook_add(UC_HOOK_CODE, hit, begin=a, end=a)
    return n


def frames4(k0: int, n: int) -> bytes:
    """4-channel frames k0..k0+n: (0x1.., 0x2.., 0x3.., 0x4.. + k) as four big-endian longs (the cue pair after main)"""
    return b"".join(struct.pack(">IIII", 0x10000000 + k, 0x20000000 + k, 0x30000000 + k, 0x40000000 + k) for k in range(k0, k0 + n))


def in4(h: FS.Host, rate_raw: int, calls: int):
    """SET_CONFIGURATION, SET_INTERFACE (interface 2, alt 1), the first packet's callback, then CALLS fills of 32 four-channel frames
    (64 units) -> (prime dTDs, every IN dTD, the source bytes)"""
    rig, m = h.rig, h.m
    h.set_config(1)
    for i in range(4):
        m.write(FS.RATE_TABLE + 4 * i, struct.pack(">I", rate_raw))
    m.flush()
    h.queued.clear()
    h.setup(struct.pack("<BBHHH", 0x01, 0x0B, 1, 2, 0))
    prime = [q for q in h.queued if q["pipe"] == 7]
    m.write(0x4664BF40, struct.pack(">I", 0))
    m.write(0x4664BE08, struct.pack(">I", 0))
    m.flush()
    rig.run(FS.IN_CB)
    src, sent = rig.buf, b""
    for c in range(calls):
        data = frames4(32 * c, 32)
        m.write(src, data)
        m.flush()
        rig.run(IN_FILL, src, 64, budget=2_000_000)
        sent += data
    return prime, [q for q in h.queued if q["pipe"] == 7], sent


def stock_cfg_bytes() -> bytes:
    stock = pathlib.Path(os.environ["DT2_SECTIONS"], "section_3_MAIN_OS.bin").read_bytes()
    cfg = bytearray(stock[0x402FC3C3 - 0x40000400:0x402FC3C3 - 0x40000400 + 0x148])
    cfg[2:4] = b"\x48\x01"                              # stock's code patches wTotalLength into its table at 0x40006800
    return bytes(cfg)


def part_plain(build, snap, lay, stock_cfg):
    IN_CALLS, OUT_PKTS = 1500, 700
    hb = FS.Host(build, snap, lay, speed=2)
    choose(hb, lay, True)
    hb.get_descriptor(1, 18)
    c4 = hb.get_descriptor(2, 0x148)
    fact("plain: with USB CUE chosen first, the high-speed host was given the 4-channel configuration",
         hb.L(lay["usbcue4"]) == 1 and c4 is not None and c4[2] != stock_cfg)
    choose(hb, lay, False)                               # USB AUDIO/MIDI chosen again: hook S clears the bit
    hb.get_descriptor(1, 18)
    cfg = hb.get_descriptor(2, 0x148)
    fact("plain: then USB AUDIO/MIDI: usbcue4 0, stock's entry 5, the configuration served is stock's, byte for byte",
         hb.L(lay["usbcue4"]) == 0 and hb.entry() == FS.STOCK5 and cfg is not None and cfg[2] == stock_cfg,
         f"usbcue4 {hb.L(lay['usbcue4'])} entry {hb.entry():#x}")
    sb = FS.stream(hb, 0x60000, IN_CALLS, OUT_PKTS, "plain build")
    stb = FS.state(hb)
    del hb
    gc.collect()
    hs = FS.Host(None, snap, lay, speed=2)               # stock's own image, the same SETUPs (the control pool's state follows them)
    hs.get_descriptor(1, 18)
    hs.get_descriptor(2, 0x148)
    hs.get_descriptor(1, 18)
    scfg = hs.get_descriptor(2, 0x148)
    fact("plain: stock's own image serves that same configuration", scfg is not None and scfg[2] == stock_cfg)
    ss = FS.stream(hs, 0x60000, IN_CALLS, OUT_PKTS, "plain stock")
    sts = FS.state(hs)
    del hs
    gc.collect()
    def key(qs):
        return [(q["pipe"], q["tok"], q["buf"], q["len"], q["cb"], q["data"]) for q in qs]
    for what in ("prime", "in", "posts", "fb", "reposts"):
        fact(f"plain: the {what} dTDs equal stock's own image's, every field and byte", bool(ss[what]) and key(sb[what]) == key(ss[what]),
             f"{len(sb[what])} / {len(ss[what])}")
    fact("plain: the IN packets are stock's 48-byte ones (6 frames of 2 channels)",
         {q["tok"] >> 16 & 0x7FFF for q in sb["in"][len(sb["prime"]):]} <= {40, 48, 56} and len(sb["in"]) > 1000)
    fact("plain: the frames the OUT reader delivered and the feedback equal stock's", sb["got"] == ss["got"] and sb["fb_words"] == ss["fb_words"])
    for k in stb:
        off = next((i for i, (x, y) in enumerate(zip(stb[k], sts[k])) if x != y), None)
        fact(f"plain: the {k} memory after the whole run equals stock's own image's, every byte", off is None,
             f"first difference at +{off:#x}: {stb[k][off:off + 8].hex()} / {sts[k][off:off + 8].hex()}" if off is not None else "")


def part_cue4(build, snap, lay, stock_cfg):
    h = FS.Host(build, snap, lay, speed=2)
    choose(h, lay, True)
    dev = h.get_descriptor(1, 18)
    fact("cue4: a high-speed host in USB CUE: usbcue4 1, usbfs_on 0, our entry", h.L(lay["usbcue4"]) == 1 and h.L(lay["usbfs_on"]) == 0
         and h.entry() == lay["usbfs_entry"], f"usbcue4 {h.L(lay['usbcue4'])} on {h.L(lay['usbfs_on'])} entry {h.entry():#x}")
    fact("cue4: the device descriptor is stock's (PID 0x1034)", dev is not None and dev[2] == bytes.fromhex("12010002ef02014035193410010001020301"))
    cfg = h.get_descriptor(2, 0x148)
    diff = {i: cfg[2][i] for i in range(0x148) if cfg[2][i] != stock_cfg[i]} if cfg and len(cfg[2]) == 0x148 else None
    fact("cue4: the configuration is stock's but for terminal 5's channels 4 (+0x44), AS_GENERAL's channels 4 (+0xd1), iso IN 0x83's "
         "max packet 112 (+0xe1)", diff == CFG4, str(diff))
    h.set_config(1)
    caps = h.words(FS.HS_SETUP_WORDS)
    fact("cue4: SET_CONFIGURATION: EP3 IN's capability 0x40700000 (max packet 112), EP2 IN and EP3 OUT stock's high-speed words",
         caps == {0x80000140: 0x40040000, 0x800001C0: 0x40700000, 0x80000180: 0x40380000}, str({hex(a): hex(v) for a, v in caps.items()}))
    area4 = h.area()
    del h
    gc.collect()
    hs = FS.Host(None, snap, lay, speed=2)
    hs.get_descriptor(1, 18)
    hs.set_config(1)
    st = hs.area()
    del hs
    gc.collect()
    dq = sorted({0x80000000 + (i & ~3) for i, (x, y) in enumerate(zip(area4["dqh"], st["dqh"])) if x != y})
    fact("cue4: the dQHs differ from stock's only at EP3 IN's capability word", dq == [0x800001C0], str([hex(w) for w in dq]))
    for k in ("pools", "rates", "regs"):
        fact(f"cue4: the {k} after SET_CONFIGURATION are stock's, every byte", area4[k] == st[k])
    # ---- the stream, nominal and 0.01 % off
    for raw, tag, sizes in ((0x60000, "48 kHz", {96}), (0x60020, "fast", {96, 112}), (0x5FFDF, "slow", {80, 96})):
        h = FS.Host(build, snap, lay, speed=2)
        choose(h, lay, True)
        h.get_descriptor(1, 18)
        prime, pk, sent = in4(h, raw, 1500)
        body = pk[len(prime):]
        lens = [q["tok"] >> 16 & 0x7FFF for q in body]
        if tag == "48 kHz":
            fact("cue4: the IN start primes 11 silent packets of 96 bytes (6 four-channel frames)",
                 len(prime) == 11 and all((q["tok"] >> 16 & 0x7FFF) == 96 and q["len"] == 96 and q["data"] == bytes(96) for q in prime),
                 str([(q["tok"] >> 16 & 0x7FFF, q["len"]) for q in prime]))
            fact("cue4: the ring slots are 112 bytes apart inside 0x80009700..0x80009e00 (stock's 0x80009000 ring unused)",
                 all(FS_IN <= q["buf"] < FS_IN + 16 * SLOT4 and (q["buf"] - FS_IN) % SLOT4 == 0 for q in pk), str([hex(q["buf"]) for q in pk[:4]]))
            want = FS.swap32(sent)
            have = b"".join(q["data"] for q in body)
            fact("cue4: the bytes sent are the 4-channel frames the fill was given, in order (byte-swapped as stock's fill does), none "
                 "lost or repeated", len(have) > 16 * 32 * 1400 and have == want[:len(have)], f"{len(have)} bytes")
            fact("cue4: the dTD length is the token's (bookkeeping as stock's)", all(q["len"] == (q["tok"] >> 16 & 0x7FFF) for q in body))
        frames = sum(x // 16 for x in lens[:1000])
        expect = 1000 * raw / 65536
        fact(f"cue4 {tag}: every packet a whole number of 4-channel frames ({sorted(sizes)} bytes), 1,000 packets carry "
             f"{expect:.1f} frames +- 1.5", set(lens) <= sizes and all(x % 16 == 0 for x in lens) and abs(frames - expect) <= 1.5,
             f"{sorted(set(lens))} {frames}")
        if tag == "48 kHz":
            m = h.m
            m.write(0x4664BE08, struct.pack(">I", 5 * 512 - 256))    # a SOF stamp: a phase of 5 frames
            m.write(0x4058EEC4, struct.pack(">I", 0))
            m.write(0x4058EED4, struct.pack(">I", 1))
            m.flush()
            h.rig.run(FS.IN_CB)
            fact("cue4: the SOF phase is kept in units: 5 frames -> 10", h.L(0x4058EEC4) == 10, str(h.L(0x4058EEC4)))
            # the silent frame (0x4058f54c): the 4-channel buffer cleared and given to the fill, 64 units
            from unicorn import UC_HOOK_CODE
            got, a7 = [], h.rig.K.UC_M68K_REG_A7

            def at_fill(uc, address, size, user):
                sp = uc.reg_read(a7)
                got.append(struct.unpack(">II", bytes(uc.mem_read(sp + 4, 8))))
            m.uc.hook_add(UC_HOOK_CODE, at_fill, begin=IN_FILL, end=IN_FILL)
            o4 = lay["usbcue_out4"]
            m.write(o4, b"\x5a" * 512)
            m.flush()
            h.rig.run(lay["usbfs_silent"])
            fact("cue4: the silent frame clears the 4-channel buffer (512 bytes) and gives it to the fill, 64 units",
                 bytes(m.uc.mem_read(o4, 512)) == bytes(512) and got[-1:] == [(o4, 64)], str(got))
            m.write(lay["usbcue4"], bytes(4))
            m.write(OUT1, b"\x5a" * 256)
            m.flush()
            h.rig.run(lay["usbfs_silent"])
            fact("cue4: ... and with usbcue4 0 stock's: its 32-frame buffer cleared, 32 frames", bytes(m.uc.mem_read(OUT1, 256)) == bytes(256)
                 and got[-1:] == [(OUT1, 32)], str(got))
        del h
        gc.collect()


def part_again(build, snap, lay, stock_cfg):
    def connected(h):                                    # PORTSC CCS: a device connected
        h.m.write(FS.PORTSC, struct.pack(">I", h.L(FS.PORTSC) | 1))
        h.m.flush()
    h = FS.Host(build, snap, lay, speed=2)
    choose(h, lay, False)
    connected(h)
    h.get_descriptor(1, 18)
    n = counter(h, (DETACH, ATTACH))
    fact("again: USB AUDIO/MIDI, a high-speed host: stock's configuration, usbcue4 0", h.L(lay["usbcue4"]) == 0 and h.entry() == FS.STOCK5)
    why = h.rig.run(lay["usbcue_choose"])
    fact("again: USB CUE's YES: setting 2 and bit 12, mode 5, and the host made to enumerate again (teardown and attach, once each)",
         why == "returned" and h.m.uc.mem_read(SETTING, 1)[0] == 2 and h.L(lay["set_bits"]) & SET_USBCUE and h.L(FS.MODE) == 5
         and n == {DETACH: 1, ATTACH: 1}, f"{why} {n}")
    h.get_descriptor(1, 18)
    cfg = h.get_descriptor(2, 0x148)
    fact("again: its next SETUPs get the 4-channel configuration", h.L(lay["usbcue4"]) == 1 and cfg is not None
         and {i: cfg[2][i] for i in range(0x148) if cfg[2][i] != stock_cfg[i]} == CFG4)
    h.rig.run(lay["usbcue_choose"])
    fact("again: USB CUE's YES again (already USB CUE): nothing (no enumeration)", n == {DETACH: 1, ATTACH: 1}, str(n))
    why = h.rig.run(SETTER, 1)                           # OVERBRIDGE's row (stock's setter; its switch to mode 6 is the row's, after)
    fact("again: OVERBRIDGE's row: hook S clears bit 12, no enumeration of ours (stock's switch makes it)",
         not h.L(lay["set_bits"]) & SET_USBCUE and n == {DETACH: 1, ATTACH: 1}, f"{why} {n}")
    choose(h, lay, True)
    h.get_descriptor(1, 18)
    why = h.rig.run(SETTER, 2)                           # USB AUDIO/MIDI's row: mode 5 still
    fact("again: USB AUDIO/MIDI's row from USB CUE's 4 channels: bit 12 cleared, the host made to enumerate again",
         not h.L(lay["set_bits"]) & SET_USBCUE and n == {DETACH: 2, ATTACH: 2}, f"{why} {n}")
    h.get_descriptor(1, 18)
    cfg = h.get_descriptor(2, 0x148)
    fact("again: its next SETUPs get stock's configuration again, usbcue4 0", h.L(lay["usbcue4"]) == 0 and cfg is not None and cfg[2] == stock_cfg)
    choose(h, lay, True)
    h.get_descriptor(1, 18)
    h.m.write(0xFC0B0144, struct.pack(">I", h.L(0xFC0B0144) | 0x100))
    h.rig.interrupt(0x100)                               # the host went away: suspend
    fact("again: an unplug ends the 4 channels (usbcue4 0)", h.L(lay["usbcue4"]) == 0)
    del h
    gc.collect()
    h = FS.Host(build, snap, lay, speed=0)               # control: a full-speed host (jank, the FM-1)
    connected(h)
    choose(h, lay, False)
    h.get_descriptor(1, 18)
    n = counter(h, (DETACH, ATTACH))
    h.rig.run(lay["usbcue_choose"])
    h.get_descriptor(1, 18)
    cfg = h.get_descriptor(2, 0x148)
    fact("again: a full-speed host: USB CUE's YES makes no enumeration, the 2-channel full-speed configuration stays, usbcue4 0",
         n == {DETACH: 0, ATTACH: 0} and h.L(lay["usbcue4"]) == 0 and h.entry() == lay["usbfs_entry"] and cfg is not None
         and all(cfg[2][i] == stock_cfg[i] for i in CFG4 if i != 0xE1) and cfg[2][0xE1] == 0x88, f"{n}")
    del h
    gc.collect()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    need = [k for k in ("usbcue4", "usbcue_out4", "usbfs_silent", "usbcue_choose", "set_bits", "usbfs_entry", "usbfs_on") if k not in lay]
    if need:
        print(f"USBCUE4 FAILED: not in the layout: {need}")
        return 1
    stock_cfg = stock_cfg_bytes()
    for n, fn in (("plain", part_plain), ("cue4", part_cue4), ("again", part_again)):
        print(f"[{n}]", flush=True)
        fn(a.build, a.snapshot, lay, stock_cfg)          # a guest fault or a harness error ends the run: the step fails
        gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "usbcue4.json").write_text(json.dumps({"facts": FACTS, "notes": NOTES}, indent=1, default=str))
    print("USBCUE4 OK" if good else "USBCUE4 FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
