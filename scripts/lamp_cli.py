#!/usr/bin/env python3
"""Lamps on a Digitone II running Wishes 2.0, from the command line: what the manager's Lamps tab does.

    lamp_cli.py status                 the base key, ABI and every lamp the power-on read (LAMPS STATUS 84 op 0/1)
    lamp_cli.py install FILE.lamp ...  send each lamp into the +Drive library (BEGIN 18 / WRITE 19 / END 20, format 0x4C)
                [--restart]            then restart the DN2 (Multitone RESTART), only when every lamp went in
    lamp_cli.py delete ENTRY ...       delete library entries (DELETE 22) by their entry number from `status`

Wishes' sample link: SysEx F0 00 20 3C 7D 01, 7-bit packed [seq hi, seq lo, cmd, payload], reply cmd | 0x80 with a
status byte (Multitone site/parts/samples.html and lamps.html; dn2-wishes csrc/sampler/lib.c and lamps.c). A lamp
takes effect at the next power-on. Before sending, a lamp's own header is checked as the DN2 will (magic, size,
both CRCs), and what it needs against the running Wishes: a keyed lamp (format 1) its base key, an ABI lamp (format 2,
base key 0; every lamp from 2.0 on, tools/dn2lamps.py's packers) the lamp ABI at +40, which from 2.1 must be exactly
the running one (lamps.c; another one is skipped at power-on). Every file is checked before the first is sent: one
refused sends nothing and exits 1, and --restart never restarts after a refusal or a failed send. (Use --restart, not
`install ... | tail && mt_cli.py restart`: a pipe hides install's exit status, 2026-12-26.) Needs mido +
python-rtmidi; exactly one "Digitone II" port.
"""
from __future__ import annotations

import argparse
import re
import sys
import time
import zlib
from pathlib import Path

HEADER = [0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01]
STATUS, BEGIN, WRITE, END, DELETE = 84, 18, 19, 20, 22
FMT_LAMP, MAGIC, HDR, FILE_MAX = 0x4C, 0x504D4C57, 64, 0x200000  # lamps.c LAMP_BIG_MAX (2.2: a big lamp; 128 KiB before)
FORMAT_KEYED, FORMAT_ABI = 1, 2                 # dnfw.waverider.lamp FORMAT / FORMAT_ABI: a lamp header's +4
STATE = ["accepted", "accepted, some genies refused", "the +Drive refused the read", "not a lamp file",
         "a CRC failed", "built for another base", "too large", "a lib it needs is missing", "not read",
         "a lamp with this id is in already", "needs another lamp ABI", "for another Wishes version",
         "its ColdFire part refused"]  # lamp.py LS_*
WHY = ["", "its entry is damaged", "its unit record", "a relocation", "another lamp has this machine", "no room", "its description",
       "its description's type is taken", "all 32 places for wide machines are taken"]   # lamps.c W_*
REPLY = ["ok", "refused", "unknown command", "the +Drive refused the write"]
PORT_MATCH = re.compile(r"Digitone II", re.I)


def pack7(data: list[int]) -> list[int]:
    out: list[int] = []
    for i in range(0, len(data), 7):
        g = data[i:i + 7]
        h = sum(1 << (6 - k) for k, b in enumerate(g) if b & 0x80)
        out += [h] + [b & 0x7F for b in g]
    return out


def unpack7(data: list[int]) -> list[int]:
    out, i = [], 0
    while i < len(data):
        h = data[i]
        i += 1
        for k in range(1, 8):
            if i >= len(data):
                break
            out.append(data[i] | ((h << k) & 0x80))
            i += 1
    return out


u16 = lambda p, o: p[o] | p[o + 1] << 8
u32 = lambda p, o: p[o] | p[o + 1] << 8 | p[o + 2] << 16 | p[o + 3] << 24
le16 = lambda v: [v & 255, v >> 8 & 255]
le32 = lambda v: [v >> s & 255 for s in (0, 8, 16, 24)]
text = lambda p, o, n: bytes(p[o:o + n]).split(b"\0")[0].decode("latin-1")


class Link:
    def __init__(self) -> None:
        import mido                             # (here: the checks and their test need no MIDI)
        self.mido = mido
        ins = [n for n in mido.get_input_names() if PORT_MATCH.search(n)]
        outs = [n for n in mido.get_output_names() if PORT_MATCH.search(n)]
        if len(ins) != 1 or len(outs) != 1:
            sys.exit(f"need exactly one Digitone II port; inputs {ins}, outputs {outs}")
        self.inp, self.out, self.seq = mido.open_input(ins[0]), mido.open_output(outs[0]), 0x500

    def close(self) -> None:
        self.inp.close()
        self.out.close()

    def call(self, cmd: int, payload: list[int] = (), timeout: float = 3.0, tries: int = 3) -> list[int]:
        for _ in range(tries):
            self.seq = (self.seq + 1) & 0x7FFF or 1
            body = [self.seq >> 8 & 255, self.seq & 255, cmd, *payload]
            self.out.send(self.mido.Message("sysex", data=HEADER[1:] + pack7(body)))
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                m = self.inp.poll()
                if m is None:
                    time.sleep(0.002)
                    continue
                if m.type != "sysex" or list(m.data[:5]) != HEADER[1:]:
                    continue
                r = unpack7(list(m.data[5:]))
                if len(r) < 4 or (r[0] << 8 | r[1]) != self.seq or r[2] != (cmd | 0x80):
                    continue
                if r[3]:
                    raise RuntimeError(f"command {cmd}: {REPLY[r[3]] if r[3] < len(REPLY) else r[3]}")
                return r[4:]
        raise TimeoutError(f"command {cmd}: no answer")


def read_lamp(b: bytes) -> dict:
    """The checks the DN2 makes first (Multitone lamps.html DN2Lamps.read)."""
    if len(b) > FILE_MAX:
        raise ValueError(f"too large ({len(b)} B, {FILE_MAX} at most)")
    if len(b) < HDR or u32(b, 0) != MAGIC or u16(b, 4) not in (FORMAT_KEYED, FORMAT_ABI) or u16(b, 6) != HDR:
        raise ValueError("not a lamp file")
    if u32(b, 44) != len(b):
        raise ValueError(f"cut short or padded (header says {u32(b, 44)} B, file has {len(b)})")
    if zlib.crc32(b[:52]) != u32(b, 52):
        raise ValueError("the header's CRC failed")
    if zlib.crc32(b[HDR:]) != u32(b, 48):
        raise ValueError("the body's CRC failed")
    key, need = u32(b, 36), u32(b, 40)
    return {"id": text(b, 8, 8), "version": f"{u16(b, 16)}.{b[18]}.{b[19]}", "name": text(b, 20, 12), "key": key,
            "abi": need if u16(b, 4) == FORMAT_ABI and key == 0 else None}   # an ABI lamp: the lamp ABI it needs


def abi_text(v: int) -> str:
    return f"{v >> 16}.{v & 0xFFFF}"


def refusal(h: dict, key: int, abi: int | None) -> str | None:
    """why a lamp of header H would not load on the running Wishes (base KEY, lamp ABI ABI, None: a base before ABI
    lamps), as lamps.c decides it at power-on; None: it would"""
    if h["abi"] is not None:
        if abi is None:
            return f"an ABI lamp (lamp ABI {abi_text(h['abi'])}), this Wishes has no lamp ABI"
        if h["abi"] != abi:
            return f"needs lamp ABI {abi_text(h['abi'])}, this Wishes has {abi_text(abi)} (it would be skipped)"
        return None
    if h["key"] != key:
        return f"built for base 0x{h['key']:08x}, this base is 0x{key:08x}"
    return None


def summary(link: Link) -> dict:
    p = link.call(STATUS, [0])
    s = {"key": u32(p, 0), "lamps": p[8], "units": p[9], "lib": u32(p, 10), "abi": "?", "abi_word": None}
    if len(p) >= 20 and p[14] >= 2:
        s["abi_word"] = u32(p, 16)
        s["abi"] = abi_text(s["abi_word"])
    return s


def cmd_status(link: Link, _args) -> int:
    s = summary(link)
    print(f"base key 0x{s['key']:08x} · lamp ABI {s['abi']} · at power-on: {s['lamps']} lamps, "
          f"{s['units']} DSP units in, a {s['lib']:,} B library sent")
    for i in range(s["lamps"]):
        p = link.call(STATUS, [1, i])
        st, key = p[2], u32(p, 36)
        why = f" (built for 0x{key:08x})" if st == 5 else ""
        print(f"  entry {u16(p, 0):5}  {text(p, 24, 12):12} {u16(p, 6)}.{u16(p, 8):<3} "
              f"genies {p[4]}/{p[3]}  {STATE[st] if st < len(STATE) else st}{why}")
        if st == 1:
            print_refused(link, i)
    return 0


def print_refused(link: Link, lamp: int) -> None:
    """a lamp in only in part: each refused genie by name, with why (LAMPS STATUS op 3, eight genies a reply)"""
    first = 0
    while True:
        p = link.call(STATUS, [3, lamp, first])
        if len(p) < 4 or len(p) < 4 + 18 * p[3]:
            return
        for k in range(p[3]):
            g = p[4 + 18 * k:22 + 18 * k]
            if g[2]:                                        # 1 refused, 2 in but its description refused
                print(f"      {text(g, 6, 12) or f'genie {g[0]}':12} refused: {WHY[g[3]] if g[3] < len(WHY) else g[3]}")
        first += p[3]
        if not p[3] or first >= p[1]:
            return


def cmd_install(link: Link, args, restart=None) -> int:
    """every file checked first (nothing sent if one is refused), then each sent; RESTART (default: Multitone's) only
    when asked and every lamp went in"""
    s = summary(link)
    lamps, bad = [], 0
    for f in args.files:
        try:
            b = Path(f).read_bytes()
            h = read_lamp(b)
        except (OSError, ValueError) as e:
            print(f"{f}: not sent, {e}")
            bad += 1
            continue
        why = refusal(h, s["key"], s["abi_word"])
        if why and not args.any_base:
            print(f"{f}: not sent, {why}")
            bad += 1
            continue
        lamps.append((f, b, h))
    if bad:
        print(f"{bad} of {len(args.files)} refused: nothing sent{', no restart' if args.restart else ''}")
        return 1
    for f, b, h in lamps:
        name = Path(f).stem.upper()[:35]
        r = link.call(BEGIN, [*le32(len(b)), FMT_LAMP, 0, *le32(0), *name.encode("ascii", "replace")], 10)
        k = u32(r, 0)
        for o in range(0, len(b), 512):
            link.call(WRITE, [*le32(o), *b[o:o + 512]], 5, 1)
        adler = zlib.adler32(b)
        link.call(END, le32(adler), 20, 1)
        print(f"{f}: {h['name']} {h['version']} in the +Drive library, entry {k} (used at the next power-on)")
    if args.restart:
        link.close()
        return (restart or mt_restart)()
    return 0


def mt_restart() -> int:
    """Multitone's RESTART (scripts/mt_cli.py restart: protocol 3, command 10; needs REMOTE CONTROL ON); 1 if refused"""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import mt_cli
    st, _ = mt_cli.link().request(mt_cli.RESTART, b"")
    print("restart: done, the DN2 restarts in 200 ms" if st == 0 else f"restart: refused (status {st}, mt_cli.py restart)")
    return 0 if st == 0 else 1


def cmd_delete(link: Link, args) -> int:
    for k in args.entries:
        link.call(DELETE, le16(k))
        print(f"entry {k}: deleted (gone at the next power-on)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    pi = sub.add_parser("install")
    pi.add_argument("files", nargs="+")
    pi.add_argument("--any-base", action="store_true",
                    help="send even if built for another base or lamp ABI (the DN2 will refuse or skip it)")
    pi.add_argument("--restart", action="store_true", help="restart the DN2 after, only if every lamp went in")
    pd = sub.add_parser("delete")
    pd.add_argument("entries", nargs="+", type=int)
    args = ap.parse_args()
    link = Link()
    try:
        return {"status": cmd_status, "install": cmd_install, "delete": cmd_delete}[args.cmd](link, args)
    except (RuntimeError, TimeoutError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
