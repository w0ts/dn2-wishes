"""(2026-12-05: Wishes no longer answers 7D 02: stock7rx.c was removed with SAFE MODE's normal-boot half. The
8-in-7 framing here is still what mt_cli.py and its tests use.)

Send Elektron's stock 1.12 DSP program to a Digitone II running a dual-boot Wishes build, from the command line:
the builder page's "stock sound for SAFE MODE" (site/wishes-stock7.js) for a build the page does not offer
(a TEST file). The User runs it; it writes only the +Drive range the firmware accepts (0x5EE800.., the firmware
refuses anything but stock 1.12's section 7, reads every sector back and writes its header last).

    python scripts/stock7_cli.py STOCK_1.12.syx|.zip --dry-run     the section: length and CRC, nothing sent
    python scripts/stock7_cli.py STOCK_1.12.syx|.zip --info        ask the DN2 what it holds (nothing written)
    python scripts/stock7_cli.py STOCK_1.12.syx|.zip --yes-send    send it (about 1,178 messages)

Protocol: csrc/safemode/stock7rx.c (F0 00 20 3C 7D 02, 8-in-7, one 512-byte sector a WRITE, the last sector may
come again). mido + python-rtmidi are needed for --info and --yes-send (flash_cli.py's).
"""

from __future__ import annotations

import argparse
import pathlib
import queue
import struct
import sys
import time
import zipfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

HEADER = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x02])
LEN, CRC = 602_076, 0x0A87E630                       # csrc/safemode/stock7.h S7_STORED_LEN / S7_STORED_CRC
INFO, BEGIN, WRITE, END = 1, 2, 3, 4
TRIES = 4


def pack7(data: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(data), 7):
        chunk = data[i:i + 7]
        out.append(sum(0x40 >> k for k, b in enumerate(chunk) if b & 0x80))
        out += bytes(b & 0x7F for b in chunk)
    return bytes(out)


def unpack7(data: bytes) -> bytes:
    out = bytearray()
    for i in range(0, len(data), 8):
        top = data[i]
        out += bytes(b | (0x80 if top & (0x40 >> k) else 0) for k, b in enumerate(data[i + 1:i + 8]))
    return bytes(out)


def section7(path: pathlib.Path) -> bytes:
    from dnfw.firmware.load import load
    raw = path.read_bytes()
    if path.suffix.lower() == ".zip":
        z = zipfile.ZipFile(path)
        raw = z.read(next(n for n in z.namelist() if n.lower().endswith(".syx")))
    sec = load(raw).container.find(7)
    if sec is None:
        raise SystemExit("no section 7 in that file")
    st = sec.stored
    if len(st) != LEN or zlib.crc32(st) != CRC:
        raise SystemExit(f"section 7 is {len(st):,} B, CRC {zlib.crc32(st):08x}: not stock 1.12's "
                         f"({LEN:,} B, {CRC:08x}). Nothing sent.")
    return st


class Link:
    def __init__(self, mido) -> None:
        from flash_cli import PORT_MATCH
        ins = [n for n in mido.get_input_names() if PORT_MATCH.search(n)]
        outs = [n for n in mido.get_output_names() if PORT_MATCH.search(n)]
        if len(ins) != 1 or len(outs) != 1:
            raise SystemExit(f"found {len(ins)} Digitone II input(s), {len(outs)} output(s): connect exactly one, "
                             "close Transfer/Overbridge. Nothing sent.")
        self.mido, self.inbox, self.seq = mido, queue.Queue(), 0
        # PAUSE (Multitone's protocol-7d03.md section 1): bit 15 of seq on every message while set (a transfer whose
        # "pause engine" is on); the counter runs in bits 0..14 and the reply echoes all 16 bits
        self.pause = False
        self.out = mido.open_output(outs[0])
        self.inp = mido.open_input(ins[0], callback=lambda m: m.type == "sysex"
                                   and self.inbox.put(bytes([0xF0, *m.data, 0xF7])))

    def request(self, cmd: int, args: bytes = b"", timeout: float = 3.0, tries: int = TRIES) -> tuple[int, bytes]:
        for k in range(tries):
            self.seq = (self.seq + 1) & 0x7FFF
            seq = self.seq | (0x8000 if self.pause else 0)
            body = struct.pack(">HB", seq, cmd) + args
            self.out.send(self.mido.Message("sysex", data=(HEADER + pack7(body))[1:]))
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                try:
                    raw = self.inbox.get(timeout=max(0.01, end - time.monotonic()))
                except queue.Empty:
                    continue
                if raw[:6] != HEADER:
                    continue
                b = unpack7(raw[6:-1])
                if len(b) >= 4 and (b[0] << 8 | b[1]) == seq and b[2] == cmd | 0x80:
                    return b[3], b[4:]
            print(f"  no answer to command {cmd} in {timeout} s ({k + 1}/{tries})", flush=True)
        raise SystemExit(f"the DN2 did not answer command {cmd}: a firmware without the channel, or not started")


def info(link: Link) -> tuple:
    st, d = link.request(INFO, timeout=2.0)
    if st:
        raise SystemExit(f"INFO answered status {st} (4: no +Drive, or ERASE MOD DATA running)")
    return struct.unpack(">6I", d[:24])


def send(link: Link, st: bytes) -> None:
    proto, state, nxt, ln, crc, sector = info(link)
    if (ln, crc) != (LEN, CRC):
        raise SystemExit("this firmware expects another section 7. Nothing sent.")
    s, _ = link.request(BEGIN, struct.pack(">II", LEN, CRC))
    if s:
        raise SystemExit(f"BEGIN refused (status {s})")
    t0, last = time.monotonic(), -1
    for off in range(0, LEN, 512):
        s, d = link.request(WRITE, struct.pack(">I", off) + st[off:off + 512])
        nxt = struct.unpack(">I", d[:4])[0]
        if s or nxt != min(off + 512, LEN):
            raise SystemExit(f"WRITE at {off}: status {s}, next {nxt}. The copy is not used (no header).")
        pct = nxt * 100 // LEN
        if pct // 10 != last:
            last = pct // 10
            print(f"  {pct:3d} %  {nxt:,} / {LEN:,} B  {time.monotonic() - t0:5.1f} s", flush=True)
    s, d = link.request(END, timeout=20.0, tries=1)
    got = struct.unpack(">I", d[:4])[0]
    if s:
        raise SystemExit(f"END: read back CRC {got:08x}, status {s}: not used")
    print(f"done in {time.monotonic() - t0:.0f} s: the DN2 read the copy back, CRC {got:08x} (stock 1.12's). "
          "SAFE MODE now starts Elektron's stock DSP program.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stock", type=pathlib.Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--info", action="store_true")
    g.add_argument("--yes-send", action="store_true")
    a = ap.parse_args(argv)
    st = section7(a.stock)
    print(f"stock 1.12 section 7: {len(st):,} B, CRC {zlib.crc32(st):08x}, {-(-len(st) // 512):,} sectors")
    if a.dry_run:
        return 0
    from flash_cli import need_mido
    link = Link(need_mido())
    if a.info:
        proto, state, nxt, ln, crc, sector = info(link)
        print(f"proto {proto}, state {['none', 'a stock copy is there', 'receiving'][min(state, 2)]}, "
              f"next {nxt:,}, expects {ln:,} B CRC {crc:08x}, at sector 0x{sector:X}")
        return 0
    send(link, st)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
