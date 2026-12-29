"""Multitone from the command line (docs/design/multitone/multiboot.md, "Stage 1"): install a firmware into a slot of the
+Drive for stage 1 to boot, pick the slot it boots, list the slots. The builder page's firmware manager speaks the
same protocol (csrc/multitone/guestrx.c: F0 00 20 3C 7D 03, 8-in-7, one 512-byte sector a WRITE, the header last).
It talks to a Wishes firmware that carries the receiver; it writes only Multitone's +Drive range (0x4D8000..).

    python scripts/mt_cli.py info
    python scripts/mt_cli.py install FIRMWARE.syx --slot N [--v1] [--dry-run]

A slot has no free-text name (2026-11-28): protocol 6 receivers take the identity from the firmware's own MTFW
descriptor (BEGIN2's desc_off; checked at END: reason IDENT) and keep it as the slot's MTID record (SLOT part 1).
A firmware without a descriptor (stock 1.12) is listed as SLOT n.

Each slot also has a NOTE (protocol 7; the User, 2026-11-29: "we should have comment/name for slots"): up to 32
characters kept beside the identity (the header sector's MTNT record, never part of what stage 1 checks), shown in
stage 1's PLAY list and by `slots`. install fills it from the file's name ("<version> <tag> <6 hex>", e.g.
DN2wishes_v0.76.1_11-29_usbfs2_5932e578_TEST.syx -> "0.76.1 usbfs2 5932e5") unless --note TEXT says otherwise
(sessions installing test builds pass a human note, e.g. --note "wishes 0.76.1 usbaudio"); `note N TEXT` rewrites
it later without reinstalling ("" removes it).
    python scripts/mt_cli.py install FIRMWARE.syx --slot N [--note TEXT]
    python scripts/mt_cli.py note N TEXT

install writes format v2 (the MAIN OS unpacked here, scripts/mt_slot.py: stage 1 then only reads and checks it;
about 7,700 messages for stock 1.12) to a receiver that speaks protocol 2, else (or with --v1) format v1 (the
container as the .syx holds it; about 3,700 messages).
    python scripts/mt_cli.py pick N        (0: none; stage 1 then boots stock)
    python scripts/mt_cli.py forget N
    python scripts/mt_cli.py slots
    python scripts/mt_cli.py route nobs|reset   (nobs: stage 1 jumps into the pick without the reset, the early jump of
                                                 docs/design/multitone/nobs2.md 2.7 and 9; taken only when the stage 1 in
                                                 the flash decides early (ba801720 and later), else status 5 (NOT EARLY);
                                                 a receiver built 2026-11-27..28 refuses it (1); reset: the reset route,
                                                 the default)

The slot-header recorder (the User, 2026-11-30; csrc/multitone/hlrec.h, docs/design/multitone/hdrlog.md): every
receiver records each BEGIN, BEGIN2, FORGET, REMOVE FIRMWARE and END before it touches a slot's header, in a ring of 16
entries in sector 0x4D80E0. `hdrlog` reads it (7D 03 command 15 LOG, INFO's capabilities bit 4) and prints the
entries oldest first; --raw also prints the sector in hex. Read-only.
    python scripts/mt_cli.py hdrlog [--raw]

mido + python-rtmidi are needed (flash_cli.py's).
"""

from __future__ import annotations

import argparse
import pathlib
import struct
import sys
import time
import zlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

HEADER = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x03])
INFO, BEGIN, WRITE, END, PICK, FORGET, SLOT, BEGIN2, ROUTE, RESTART = 1, 2, 3, 4, 5, 6, 7, 8, 9, 10
NOTE = 14                                      # protocol 7: a slot's note (csrc/multitone/guestrx.c, MTNT at 192..255)
LOG = 15                                       # the slot-header recorder's sector, a quarter a request (hlrec.h)
CAP_LOG = 1 << 4                               # INFO word 12 (capabilities) bit 4
HL_SECTOR, HL_MAGIC, HL_LAYOUT, HL_N, HL_AT, HL_ESZ = 0x4D80E0, b"MTHL", 0x00010200, 16, 16, 24
HL_CMDS = {2: "BEGIN", 8: "BEGIN2", 6: "FORGET", 4: "END", 0x46: "REMOVE"}
HL_WHO = {1: "stage 1", 2: "Wishes (guest)", 3: "Wishes (OS)"}
NOTE_MAX = 32
# protocol 2: BEGIN2 and SLOT's 128 B; protocol 3: ROUTE and INFO's 12th word (the root's flags); protocol 4: the
# install checks (BEGIN refused; BEGIN, BEGIN2 and END answer a reason word: csrc/multitone/fgsites.h MT_RX_*)
REASONS = {1: "format v1 (send v2: this receiver checks the firmware)", 2: "the container's header", 3: "the product",
           4: "the header's version text (not checked since stage 1 1.3.0)", 5: "the entry vector",
           6: "a site the kernel patches", 7: "an anchor the format guard relies on", 8: "a code chunk in Multitone's RAM", 9: "the slot", 10: "the base", 11: "the room",
           12: "the identity (the MTFW descriptor at desc_off: 1 magic, 2 layout, 3 size, 4 outside the image, 5 CRC, "
           "6 number, 7 brand/name)"}


def reason(word: int) -> str:
    """a protocol-4 reason word (code << 8 | index) in words"""
    code, index = word >> 8, word & 0xFF
    return f"{REASONS.get(code, f'code {code}')} (index {index:#x})" if word else "none"
SLOTS = 63
ROOM = 0x1F0000 - 512                          # csrc/multitone/s1.h MT1_CONT_MAX - 512: a v1 container, staged whole
                                               # (2 MiB - 64 KiB since stage 1 1.3.0; 0x2F0000 in 1.1..1.2.x; 0x300000
                                               # until 1.1)
NOR_SPAN = 0x00400000 - 0x00080000             # mt.h MT_CONT_HI - MT_CONT_LO: a container's span (v2 stages its ranges)


def container(path: pathlib.Path) -> bytes:
    """the firmware's OS container from its ELE3 magic, as the SPI NOR keeps it at 0x80000 (stage 1 boots it)"""
    from dnfw.firmware.load import load
    fw = load(path.read_bytes())
    raw = fw.raw_container
    at = raw.find(b"ELE3")
    if at < 0:
        raise SystemExit("no ELE3 container in that file")
    c = bytes(raw[at:])
    if fw.container.find(3) is None:
        raise SystemExit("that file has no MAIN OS (section 3)")
    if len(c) > NOR_SPAN:
        raise SystemExit(f"the container is {len(c):,} B, more than the OS container's span ({NOR_SPAN:,} B)")
    return c


def v1_fits(c: bytes) -> str:
    """'' when C can go into a format v1 slot (the container staged whole); else why not (stage 1 1.3.0: a v1
    container is at most ROOM; a v2 slot stages only the container's ranges)"""
    return "" if len(c) <= ROOM else f"the container is {len(c):,} B, more than a v1 slot takes ({ROOM:,} B)"


def v1_big(s: dict) -> bool:
    """a slot() reading of a v1 slot whose container is over ROOM: stage 1 1.3.0 and later boot stock instead of it
    and the receiver refuses its PICK; it is installed again (format v2)"""
    return bool(s.get("used")) and s.get("format") == 1 and s.get("len", 0) > ROOM


def build_name(path: pathlib.Path) -> str | None:
    """the name a build gives itself for the slot list (csrc/multitone/guestbar.c: 'MTNM', then "WISHES <version>
    <MM-DD>", 28 bytes NUL-padded), from its MAIN OS; None when it has none (stock, another firmware)"""
    from dnfw.firmware.load import load
    sec = load(path.read_bytes()).container.find(3)
    img = sec.unpack() if sec is not None else b""
    at = img.find(b"MTNM")
    while at >= 0:
        raw = img[at + 4:at + 32].split(b"\0", 1)[0]
        if raw and all(0x20 <= b < 0x7F for b in raw):
            return raw.decode("ascii")
        at = img.find(b"MTNM", at + 1)
    return None


def auto_note(path: pathlib.Path) -> str:
    """the note a file's name gives: its version, its tags, its commit's first 6 hex digits ("0.76.1 usbfs2 5932e5"
    from DN2wishes_v0.76.1_11-29_usbfs2_5932e578_TEST.syx); the product prefix, dates and TEST left out; the stem
    when nothing is recognised. NOTE_MAX characters at most"""
    import re
    parts = path.stem.split("_")
    ver, tags, sha = "", [], ""
    for i, t in enumerate(parts):
        if re.fullmatch(r"v?\d+(\.\d+)+", t) and not ver:
            ver = t.lstrip("v")
        elif re.fullmatch(r"[0-9a-f]{7,40}", t) and not sha:
            sha = t[:6]
        elif i == 0 or t.upper() == "TEST" or re.fullmatch(r"\d{2}-\d{2}|\d{4}-\d{2}-\d{2}", t):
            continue
        else:
            tags.append(t)
    words = [w for w in [ver, *tags, sha] if w]
    return (" ".join(words) if words else path.stem)[:NOTE_MAX]


def note_check(text: str) -> bytes:
    """TEXT as the receiver stores it: printable ASCII, NOTE_MAX bytes at most"""
    b = text.encode("ascii", "replace")
    if len(b) > NOTE_MAX:
        raise SystemExit(f"the note is {len(b)} characters; {NOTE_MAX} at most")
    if any(not 0x20 <= c <= 0x7E for c in b):
        raise SystemExit("the note: printable ASCII only")
    return b


def note_of(rec: bytes) -> str:
    """the MTNT record (SLOT part 1's second half) -> its text, "" when none (or one that does not check)"""
    if len(rec) < 64 or rec[:6] != b"MTNT\0\x01" or not 1 <= rec[7] <= NOTE_MAX or rec[6] \
            or zlib.crc32(rec[:60]) != struct.unpack(">I", rec[60:64])[0]:
        return ""
    return rec[8:8 + rec[7]].decode("ascii", "replace")


def hdrlog_parse(sec: bytes) -> dict:
    """the recorder's 512-byte sector (hlrec.h) -> {"valid", "next", "lost", "entries"}: the entries stored, oldest
    first (at most 16: the ones numbered next-16 .. next-1). A sector that does not check: valid False, no entries"""
    if len(sec) != 512:
        raise ValueError(f"the recorder's sector is 512 bytes, not {len(sec)}")
    magic, layout, nxt, lost = struct.unpack(">4sIII", sec[:16])
    if magic != HL_MAGIC or layout != HL_LAYOUT or zlib.crc32(sec[:508]) != struct.unpack(">I", sec[508:])[0]:
        return {"valid": False, "next": 0, "lost": 0, "entries": []}
    entries = []
    for seq in range(max(0, nxt - HL_N), nxt):
        e = sec[HL_AT + (seq % HL_N) * HL_ESZ:][:HL_ESZ]
        eseq, cmd, slot, hseq, who, number, booted, flags, build, frames, tag, count = \
            struct.unpack(">IBBHBBBBIIHH", e)
        if eseq != seq:                                # (a ring that does not hold what next says: skipped)
            continue
        entries.append({"seq": eseq, "cmd": cmd, "op": HL_CMDS.get(cmd, f"cmd {cmd:#x}"), "slot": slot,
                        "req_seq": hseq, "who": HL_WHO.get(who, f"who {who}"), "number": number, "booted": booted,
                        "was_valid": bool(flags & 1), "build": build, "frames": frames,
                        "seconds": round(frames / 1500, 1), "boot_tag": tag, "in_boot": count})
    return {"valid": True, "next": nxt, "lost": lost, "entries": entries}


def hdrlog_lines(log: dict) -> list[str]:
    """the parsed log as text, one entry a line"""
    if not log["valid"]:
        return ["no recorder sector (never written, or erased): nothing recorded yet"]
    out = [f"{log['next']} entries recorded, {len(log['entries'])} kept; {log['lost']} not stored (a failed write)"]
    for e in log["entries"]:
        booted = f" booted from slot {e['booted']}" if e["booted"] else ""
        out.append(f"#{e['seq']:<5} {e['op']:<7} slot {e['slot']:<2}  req {e['req_seq']:#06x}  {e['who']}{booted}"
                   f"  number {e['number']}  header {'valid' if e['was_valid'] else 'empty'} before"
                   f"  boot {e['boot_tag']:04x}.{e['in_boot']}  t {e['seconds']} s  stage-1 build {e['build']:08x}")
    return out


def read_hdrlog(lk) -> bytes:
    """the recorder's sector through LOG (4 x 128 B)"""
    i = info(lk)
    caps = i.get("caps")
    if caps is not None and not caps & CAP_LOG:
        raise SystemExit("this receiver has no slot-header recorder (INFO capabilities bit 4): an older build")
    out = b""
    for part in range(4):
        st, d = lk.request(LOG, struct.pack(">I", part), timeout=2.0)
        if st == 2:
            raise SystemExit("this receiver has no LOG command (an older build)")
        if st or len(d) != 128:
            raise SystemExit(f"LOG part {part}: status {st}, {len(d)} B (1: the read failed; 4: no +Drive)")
        out += d
    return out


def link():
    import stock7_cli
    from flash_cli import need_mido
    stock7_cli.HEADER = HEADER                     # the same request/answer framing, on 7D 03
    return stock7_cli.Link(need_mido())


def info(lk) -> dict:
    st, d = lk.request(INFO, timeout=2.0)
    if st:
        raise SystemExit(f"INFO answered status {st} (4: no +Drive, or ERASE MOD DATA running)")
    names = ["proto", "receiving", "rx_slot", "next", "pick", "pending", "tries", "booted_as_guest", "slots",
             "healthy_state", "healthy_calls", "root_flags", "caps", "number", "sectors", "erase_op"]
    # (healthy_*: since Wishes mts2; root_flags: bit 0 the route without the reset; caps .. erase_op: protocol 6)
    n = min(len(d) // 4, len(names))
    return dict(zip(names, struct.unpack(f">{n}I", d[:4 * n])))


def part1(lk, n: int) -> bytes:
    """SLOT part 1 (protocol 6): the header sector's bytes 128..255, the MTID record then the note (protocol 7)"""
    st, d = lk.request(SLOT, struct.pack(">II", n, 1), timeout=2.0)
    return b"" if st else d


def identity(lk, n: int, d: bytes | None = None) -> str:
    """the slot's MTID record (SLOT part 1, protocol 6) as "brand name version date", or "" """
    d = part1(lk, n) if d is None else d
    if len(d) < 64 or d[:4] != b"MTID" or d[4:8] != b"\0\x01\0\x40" \
            or zlib.crc32(d[:60]) != struct.unpack(">I", d[60:64])[0]:
        return ""
    from dnfw.multitone.identity import version_text
    parts = [d[16:32], d[32:48], version_text(struct.unpack(">I", d[12:16])[0]).encode(), d[48:58]]
    return " ".join(t for t in (p.split(b"\0")[0].decode(errors="replace") for p in parts) if t)


def slot(lk, n: int) -> dict:
    st, d = lk.request(SLOT, struct.pack(">I", n), timeout=2.0)
    if st or len(d) < 64:
        return {"slot": n, "error": st}
    magic, ver, base, ln, crc, flags = struct.unpack(">6I", d[:24])
    proto = info(lk).get("proto", 1)
    p1 = part1(lk, n) if proto >= 6 else b""
    name = identity(lk, n, p1) or f"SLOT {n}"
    note = note_of(p1[64:128]) if proto >= 7 else ""
    if ver == 2:                                   # v2: 128 B (a receiver of protocol 2 or later sends them)
        ok = magic == 0x4D54534C and len(d) >= 128 and zlib.crc32(d[:124]) == struct.unpack(">I", d[124:128])[0]
    else:
        ok = magic == 0x4D54534C and ver == 1 and zlib.crc32(d[:60]) == struct.unpack(">I", d[60:64])[0]
    return {"slot": n, "used": ok, "format": ver, "name": name, "note": note, "len": ln, "crc": f"{crc:08x}",
            "base": hex(base)} if ok else {"slot": n, "used": False}


END_TIMEOUT = 120.0      # END reads the whole slot back (5-16 s measured on the DN2, 28-29 Nov)
END_SENDS = 3            # END itself, then up to two resends while the receiver still waits for it


def _quiet(call):
    """call() -> its result, or None when the DN2 gave no answer (stock7_cli's request raises SystemExit then)"""
    try:
        return call()
    except SystemExit:
        return None


def end_request(lk, n: int, length: int, crc: int) -> tuple[int, bytes]:
    """END, recovering when its answer does not come (29 Nov 2026: twice no answer in 120 s, slot without header).
    INFO then tells which case it is: the receiver still open on this slot with every byte in = END never reached it
    (sent again; END is safe to resend only then, since END closes the receiver); the receiver closed = END ran and
    only its answer was lost (the slot read back tells whether its header was written). The INFO values are printed
    each time, the evidence the two hangs of 29 Nov lacked."""
    for k in range(END_SENDS):
        r = _quiet(lambda: lk.request(END, timeout=END_TIMEOUT, tries=1))
        if r is not None:
            return r
        i = _quiet(lambda: info(lk))
        print(f"  END unanswered ({k + 1}/{END_SENDS}); INFO now: {i}", flush=True)
        if i is None:
            raise SystemExit("END unanswered and INFO unanswered too: the DN2's receiver is stuck (END hung on the "
                             "DN2). Do not restart yet: read stage 1's debug channel (COUNTERS, TRACE) first.")
        if i.get("receiving") and i.get("rx_slot") == n and i.get("next") == length:
            print("  the receiver still waits for END (it never arrived): sending END again", flush=True)
            continue
        if i.get("receiving"):
            raise SystemExit(f"END unanswered and the receiver is open on slot {i.get('rx_slot')} at "
                             f"{i.get('next'):,} B, not slot {n} at {length:,} B: install again")
        s = _quiet(lambda: slot(lk, n)) or {}
        if s.get("used") and s.get("len") == length and s.get("crc") == f"{crc:08x}":
            print(f"  END ran and wrote slot {n}'s header; only its answer was lost", flush=True)
            return 0, struct.pack(">II", crc, 0)
        raise SystemExit(f"END unanswered; it ran (receiver closed) but slot {n} holds no header of this firmware "
                         f"({s}): install again")
    raise SystemExit(f"END sent {END_SENDS} times, never answered, the receiver still waiting: install again")


def stage1_image(c: bytes) -> str:
    """'' for a firmware a slot may hold; else why not. Multitone's stage 1 (stock 1.12 + the kernel, the OS of the
    flash) carries the registry's line 0 descriptor (number 0, Elektron . DN2, dnfw.multitone.mtfw.stock_descriptor);
    plain stock 1.12 carries none and a guest carries its own (Wishes: 3). Stage 1 goes in the flash, never in a slot
    (the User, 2026-11-28: "we should actually refuse such image")."""
    import mt_slot
    try:
        s2 = mt_slot.slot_v2(c)
    except ValueError:
        return ""                                   # (not v2-unpackable: the v2 check below says why)
    d = s2.desc_off()
    if d is None:
        return ""
    number = struct.unpack(">H", s2.payload[d + 8:d + 10])[0]
    brand = s2.payload[d + 16:d + 32].split(b"\0")[0].decode("ascii", "replace")
    if number == 0:
        return (f"a Multitone stage 1 image (descriptor line 0, {brand}): it is the OS of the flash, "
                "never a slot's firmware")
    return ""


def install(lk, c: bytes, n: int, name: str, s2=None, note: bytes = b"") -> None:
    """C (v1: the container) or, with S2, its v2 payload, into slot N (protocol 6: the identity from the image's MTFW
    descriptor, no name; protocol 7: NOTE, written with the header). An install is a transfer: every message carries
    PAUSE (seq bit 15, protocol-7d03.md section 1), as the web manager's (2026-12-01, docs/design/multitone/
    install-pause.md; a receiver since then pauses for every install anyway)"""
    was = getattr(lk, "pause", False)
    lk.pause = True
    try:
        _install(lk, c, n, name, s2, note)
    finally:
        lk.pause = was


def _install(lk, c: bytes, n: int, name: str, s2=None, note: bytes = b"") -> None:
    nm = name.encode()[:31].ljust(32, b"\0")
    if s2 is not None:
        c = s2.payload
        proto = info(lk).get("proto", 1)
        desc = s2.desc_off() if proto >= 6 else None
        if note and proto < 7:
            print(f"  the receiver speaks protocol {proto}: no note (protocol 7)")
        s, _ = lk.request(BEGIN2, s2.begin2_args(n, bytes(32) if desc is not None else nm, desc,
                                                 note if proto >= 7 else None))
    else:
        s, _ = lk.request(BEGIN, struct.pack(">IIII", n, len(c), zlib.crc32(c), 0x0112) + nm)
    crc = zlib.crc32(c)
    if s:
        if len(_) >= 4 and struct.unpack(">I", _[:4])[0]:
            raise SystemExit(f"BEGIN{'2' if s2 else ''} refused (status {s}): {reason(struct.unpack('>I', _[:4])[0])}")
        raise SystemExit(f"BEGIN{'2' if s2 else ''} refused (status {s}): slot 1..{SLOTS - 1}, base "
                         + (f"{s2.base:#06x}" if s2 else "1.12") + ", "
                         + ("the image and ranges inside stage 1's bounds" if s2 else f"a container up to {ROOM:,} B"))
    t0, last = time.monotonic(), -1
    for off in range(0, len(c), 512):
        s, d = lk.request(WRITE, struct.pack(">I", off) + c[off:off + 512])
        nxt = struct.unpack(">I", d[:4])[0]
        if s or nxt != min(off + 512, len(c)):
            raise SystemExit(f"WRITE at {off}: status {s}, next {nxt}. The slot stays empty (no header).")
        pct = nxt * 100 // len(c)
        if pct // 10 != last:
            last = pct // 10
            print(f"  {pct:3d} %  {nxt:,} / {len(c):,} B  {time.monotonic() - t0:5.1f} s", flush=True)
    s, d = end_request(lk, n, len(c), crc)
    got = struct.unpack(">I", d[:4])[0]
    why = struct.unpack(">I", d[4:8])[0] if len(d) >= 8 else 0      # (protocol 4)
    if s == 1 and why:
        raise SystemExit(f"END: the firmware refused by the receiver's install checks: {reason(why)} (reason "
                         f"{why:#06x}); the slot stays empty")
    if s:
        raise SystemExit(f"END: read back CRC {got:08x} (sent {crc:08x}), status {s}: the slot stays empty")
    print(f"slot {n} holds '{name}', note '{note.decode()}' (format v{2 if s2 else 1}, {len(c):,} B, CRC {crc:08x}, read back) after "
          f"{time.monotonic() - t0:.0f} s")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("info")
    sub.add_parser("slots")
    i = sub.add_parser("install")
    i.add_argument("firmware", type=pathlib.Path)
    i.add_argument("--slot", type=int, required=True)
    i.add_argument("--dry-run", action="store_true")
    i.add_argument("--v1", action="store_true", help="format v1 (the container as the .syx holds it)")
    i.add_argument("--note", help=f"the slot's note (up to {NOTE_MAX} characters; default: from the file's name, "
                   "e.g. '0.76.1 usbfs2 5932e5')")
    nt = sub.add_parser("note", help="rewrite a slot's note (protocol 7; \"\" removes it)")
    nt.add_argument("slot", type=int)
    nt.add_argument("text")
    for c in ("pick", "forget"):
        sub.add_parser(c).add_argument("slot", type=int)
    sub.add_parser("route").add_argument("route", choices=("nobs", "reset"))
    sub.add_parser("hdrlog", help="the slot-header recorder: who cleared or wrote which header, when (read-only)") \
        .add_argument("--raw", action="store_true", help="also the sector in hex")
    sub.add_parser("restart", help="restart the DN2 (needs Wishes' REMOTE CONTROL ON; protocol 3, command 10)")
    a = ap.parse_args(argv)
    if a.cmd == "install":
        c = container(a.firmware)
        print(f"{a.firmware.name}: container {len(c):,} B, CRC {zlib.crc32(c):08x}, {-(-len(c) // 512):,} sectors")
        name = build_name(a.firmware) or a.firmware.stem     # (only an older receiver, below protocol 6, stores it)
        note = note_check(a.note if a.note is not None else auto_note(a.firmware))
        print(f"  note: '{note.decode()}'")
        import mt_slot
        why = stage1_image(c)
        if why:
            raise SystemExit(f"refused: {why}")
        s2 = None
        if a.v1 and v1_fits(c):
            raise SystemExit(f"format v1: {v1_fits(c)}")
        if not a.v1:
            try:
                s2 = mt_slot.slot_v2(c)
            except ValueError as e:
                raise SystemExit(f"format v2: {e} (stage 1 would refuse it too)")
            print(f"  format v2: {s2.length:,} B (image {s2.img_len:,} B unpacked here, CRC {s2.img_crc:08x}; "
                  f"{len(s2.ranges)} ranges, {sum(r[1] for r in s2.ranges):,} B), {-(-s2.length // 512):,} sectors")
        if a.dry_run:
            return 0
        if not 1 <= a.slot < SLOTS:
            raise SystemExit(f"slot 1..{SLOTS - 1}")
        lk = link()
        if s2 is not None and info(lk).get("proto", 1) < 2:
            if v1_fits(c):
                raise SystemExit(f"the receiver speaks protocol 1 (format v1 only): {v1_fits(c)}")
            print("  the receiver speaks protocol 1: format v1")
            s2 = None
        install(lk, c, a.slot, name, s2, note)
        return 0
    lk = link()
    if a.cmd == "info":
        print(info(lk))
    elif a.cmd == "slots":
        for n in range(1, SLOTS):
            s = slot(lk, n)
            if s.get("used"):
                print(s)
                if v1_big(s):
                    print(f"  slot {n}: format v1, {s['len']:,} B: stage 1 1.3.0 and later boot a v1 slot only up to "
                          f"{ROOM:,} B (stock goes on instead) and refuse its PICK: install it again (format v2)")
    elif a.cmd == "note":
        p = info(lk).get("proto", 1)
        if p < 7:
            raise SystemExit(f"the receiver speaks protocol {p}: no NOTE (protocol 7 and later)")
        st, _ = lk.request(NOTE, struct.pack(">I", a.slot) + note_check(a.text))
        why = {1: "refused: an empty slot, or an install is open", 3: "the +Drive's read or write failed",
               4: "no +Drive, or an erase under way"}
        print(f"note {a.slot}: done" if st == 0 else f"note {a.slot}: {why.get(st, f'status {st}')}")
        if st == 0:
            print(slot(lk, a.slot))
    elif a.cmd == "hdrlog":
        sec = read_hdrlog(lk)
        for line in hdrlog_lines(hdrlog_parse(sec)):
            print(line)
        if a.raw:
            for o in range(0, 512, 32):
                print(f"  {HL_SECTOR:#x}+{o:03x}  {sec[o:o + 32].hex()}")
    elif a.cmd == "restart":
        st, _ = lk.request(RESTART, b"")
        why = {1: "refused: REMOTE CONTROL is OFF (USB CONFIG) or an install is open", 2: "this build has no RESTART",
               4: "no +Drive, or an erase under way"}
        print("restart: done, the DN2 restarts in 200 ms" if st == 0 else f"restart: {why.get(st, f'status {st}')}")
    elif a.cmd == "route":
        p = info(lk).get("proto", 1)
        if p < 3:
            raise SystemExit(f"the receiver speaks protocol {p}: no ROUTE (protocol 3 and later)")
        st, _ = lk.request(ROUTE, struct.pack(">I", 1 if a.route == "nobs" else 0))
        why = {5: ": the stage 1 in the flash does not decide early (needs ba801720 or later)"}.get(st, "")
        print(f"route {a.route}: {'done' if st == 0 else f'refused (status {st}{why})'}")
        if st == 0:
            print(info(lk))
    else:
        st, _ = lk.request(PICK if a.cmd == "pick" else FORGET, struct.pack(">I", a.slot))
        print(f"{a.cmd} {a.slot}: {'done' if st == 0 else f'refused (status {st})'}")
        if st == 1 and a.cmd == "pick" and a.slot and v1_big(slot(lk, a.slot)):
            print(f"  slot {a.slot} is format v1 with a container over {ROOM:,} B: stage 1 1.3.0 and later do not "
                  "boot it; install it again (format v2)")
        if st == 0:
            print(info(lk))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
