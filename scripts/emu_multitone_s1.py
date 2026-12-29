"""Multitone stage 1 in the emulator (docs/design/multitone/multiboot.md, "Stage 1"; csrc/multitone/stage1.c). Emulator only.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1)
    python scripts/emu_multitone_s1.py STAGE1.syx GUEST.syx --card OUT.img
        [--case chain|chain2|stop|nopick|badcrc|badimg2|badhead2|v1big|fallback|play|play0|play1|play3|play62|playbad|
                fm_move|fm_pick|fm_stock|fm_no|fm_timeout|fm_held|fm_deep|fm_bounce|fm_repeat]
        [--limit N] --json OUT
        [--use-card --pick N]    (chain: the card as it is, e.g. the one scripts/emu_multitone_rx.py's receiver wrote;
                                  N the root's pick on it)
        [--big]                  (GUEST padded first to a MAIN OS of s1.h MT1_IMG_MAX, 5 MiB: scripts/emu_mt_big.py;
                                  the case then runs on that file, which must be over stage 1 1.2.x's 4 MiB)

A sparse +Drive image holds the root (pick = slot 1) and slot 1 (GUEST's container, from its ELE3 magic). Then:
  run 1  STAGE1 boots from its entry with that card. A chain must reach our soft reset (the RCR write) with the root
         written (pending 1, tries + 1), the window holding GUEST's MAIN OS unpacked (byte for byte the image the
         gate unpacks) and its container, and a mark of STAGE1's own build; any other case must reach stock's DSP
         upload (0x400cf4b0: stock goes on) with nothing written;
  run 2  (chain only) STAGE1 boots again over run 1's window and mark: its loader places the kernel, the kernel's
         init boots GUEST. Recorded from GUEST's first instruction, it is compared with GUEST's direct boot
         (emu_multitone_p3: blocks, MMIO, SHARC, the read requests at main, the decision point and the end).
badmtid: a v1 chain (run 1 only) whose MTID record's CRC fails: no label (SLOT 01 in the progress record).
The v2 cases hold slot 1 in format v2 (csrc/multitone/s1.h struct mt1_slot2, scripts/mt_slot.py: the MAIN OS stored
unpacked, then the container's other bytes): chain2 (as chain: run 1 stages it without unpacking, run 2 boots it,
equal to the direct boot, every guest read of its container answered from a staged range), badimg2 (an image byte
changed after its CRC was taken: stage 1 says img_crc, stock goes on), badhead2 (a header whose CRC holds but whose
bounds stage 1 refuses, no range: stage 1 says slot, stock goes on). v1big (stage 1 1.3.0, the User 2026-12-27: the
container part of the window is 2 MiB - 64 KiB): GUEST in format v1 with a container over the v1 room (s1.h
MT1_CONT_MAX - 512; a Wishes 2.1 guest's is 2.14 MB): stage 1 says slot, nothing on the screen, stock goes on, nothing
written (the root untouched: no try counted), as for any header stage 1 refuses; the case fails when GUEST's container
fits the room (nothing would be tested).
The PLAY cases (PLAY held: the fast menu, csrc/multitone/menu.c and list.c's scan; scripts/emu_multitone_fm.py holds
their cards, key scripts and the clock, key and UART stand-ins) use a card of their own. play (1 slot), play0 (no root,
no slot), play1 (one slot with no MTID record: "SLOT nn"), play3 (slots 1, 2, 5), play62 (every slot a root may pick,
1..62), playbad (slots 1, 2, 5 and a header at slot 4 whose CRC fails): PLAY let go, then NO; the table at 0x47800000
holds exactly the valid slots in order with their labels (the root's pick marked '*', a name cut to 22 characters + the
mark), the menu shows them, stock goes on, nothing written. fm_move (DOWN, UP, the scroll), fm_pick (a firmware picked:
the chain, at once), fm_stock (1.12 + MULTITONE picked: pick 0 written), fm_no (moves, then NO; stock run on to its UI),
fm_timeout (no key: 60 s, then stock goes on, run on to its UI), fm_held (PLAY never let go: 60 s), fm_deep (62
firmwares, scrolled to the last and to 1.12 + MULTITONE), fm_bounce (a bouncing DOWN makes one move), fm_repeat (a held DOWN and UP repeat). Every update the menu
sends is checked on the glass against the frame the script must give. Every case also records, at the decision point,
the interrupt mask, stock's key queue and the USB writes made before it (the risk reading, multitone-list.md section 9).
The screen (csrc/multitone/msg.c), every case: what stage 1 sends to the panel through stock's group sender
(0x40131f04) and show (0x40131eec) before run 1 stops is the glass. The boot frame (the User, 2026-11-28): MULTITONE
and its version and date above the bar, BOOTING SLOT n and the slot's label (from its MTID record, mt_label.py; its trailing version and date dropped;
nothing without a valid record) under it. chain, badcrc, chain2, badimg2 and badmtid must show it; nopick (the root's pick 0) MULTITONE / the version /
BOOTING / 1.12 + MULTITONE (no bar); stop 1.12 + MULTITONE / the version / RECOVERY MODE (no bar); fallback
MULTITONE / the version / SLOT 1 and the label (+ FAILED TWICE when it fits on the line) / FAILED TWICE / BOOTING /
1.12 + MULTITONE (no bar); each the frame msg.c composes (rendered here from the chunk's font table: every group, one
show), and stock's BACK buffer must then hold it; the others send nothing. --png writes that glass.
A Wishes guest (its chunk in GUEST's MAIN OS) draws its half of the bar (csrc/multitone/msg.c, guestbar.c): at its
decision point its OWN name and "<version> <YYYY-MM-DD>" (its 'MTGL' record) above the bar, at the same rows, the
bar at the record's late (on the reset route where stage 1 left it: 30 %); then (2026-11-26) only the bar, growing
below 100 %, as its DSP program is read or decoded and uploaded; at its first UI pass 100 %. Every frame it shows is
checked, and --png writes each bar step as <png>_guest_NNN.png.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_multitone_fm as FM
import emu_multitone_p1 as P1
import mt_label
import mt_slot
import drive_card
import emu_multitone_p3 as P3
from emu import dspboot
from emulib import honest, quickboot
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError
from unicorn.m68k_const import UC_M68K_REG_A7

SPEC = json.loads((HERE.parent / "src/dnfw/mods/multitone_code.json").read_text())
SYM = SPEC["symbols"]
MT_WIN, MT_WIN_END, MT_MARK, MT_LOAD, MT_TOP = 0x47800000, 0x47F00000, 0x47F0FF00, 0x47F00000, 0x47F10000
from dnfw.multitone import guestfit                  # (src/ on sys.path above) the split as s1.h lays it out
IMG_AT, CONT_AT = guestfit.limits()["MT1_IMG_AT"], guestfit.limits()["MT1_CONT_AT"]   # 0x47D00000 since 1.3.0
V1_ROOM = guestfit.limits()["MT1_CONT_MAX"] - 512   # the largest v1 container stage 1 stages whole (slot_check)
DRV_BASE, PART = 0x4D8000, 0x4000
RCR = 0xEC090000
UPLOADER = 0x400CF4B0
WHY1 = ["not_run", "chained", "stop", "play", "no_drive", "no_root", "no_pick", "fallback", "slot", "read",
        "cont_crc", "cont", "depack", "root_write", "img_crc", "fmt_yes", "fmt_no"]
KEYS2 = 0x445A2E32                              # stock's button state, channel 2 (PLAY bit 3, STOP bit 4)
# nobs2 B0 (emulib/honest.py): the DN2's pin and eSDHC rules in the emulator; stock's own verdict and the model's
MODELS_CHECK = "the board models: stock's pin check passed, its +Drive up (MT_READY 1), no eSDHC rule broken"


def root_bytes(pick: int, pending: int = 0, tries: int = 0) -> bytes:
    body = struct.pack(">7I", 0x4D54524F, 1, pick, pending, tries, 0, 0)
    return body + struct.pack(">I", zlib.crc32(body))


def slot_bytes(cont: bytes, bad_crc: bool = False, name: bytes = b"guest", bad_head: bool = False,
               mtid: bytes = b"", note: bytes = b"") -> bytes:
    """a v1 header (NAME: its stored name, which stage 1 no longer shows); MTID: the record at the sector's 128; NOTE:
    the MTNT record at 192 (protocol 7)"""
    crc = zlib.crc32(cont) ^ (1 if bad_crc else 0)
    body = struct.pack(">6I", 0x4D54534C, 1, 0x0112, len(cont), crc, 0) + name.ljust(32, b"\0") + bytes(4)
    head = body + struct.pack(">I", zlib.crc32(body) ^ (1 if bad_head else 0))
    if note:
        return head.ljust(mt_label.REC_AT, b"\0") + mtid.ljust(64, b"\0") + note
    return head.ljust(mt_label.REC_AT, b"\0") + mtid if mtid else head


LIST_AT, NAME = 0x47800000, 64                     # s1.h MT1_LIST_AT, MT1_NAME (a row: u32 slot + NAME)


def want_rows(case: str) -> list[tuple[int, bytes]]:
    return [(s, t.encode()) for s, t in zip(FM.CASES[case]["slots"], FM.labels(case)[1:])]   # (row 0: 1.12 + MULTITONE)


V2_CASES = ("chain2", "badimg2", "badhead2")


def slot2_bytes(s2: mt_slot.Slot2, case: str) -> bytes:
    """a v2 header; badhead2: no range (a CRC that holds over fields stage 1 refuses)"""
    h = bytearray(s2.header(b"guest v2"))
    if case == "badhead2":
        h[64:68] = bytes(4)                                    # nranges 0
        h[124:128] = zlib.crc32(bytes(h[:124])).to_bytes(4, "big")
    return bytes(h)


def make_card(path: pathlib.Path, guest: pathlib.Path, case: str, fmt: int = 1) -> dict:
    cont = dspboot.container(str(guest))
    tries = {"fallback": (1, 2)}.get(case, (0, 0))
    fmt = 2 if case in V2_CASES else fmt
    if fmt == 2:
        s2 = mt_slot.slot_v2(cont)
        head, body = slot2_bytes(s2, case), bytearray(s2.payload)
        if case == "badimg2":
            body[0x1000] ^= 0xFF                               # after its CRC was taken
    else:
        head, body = slot_bytes(cont, case == "badcrc", STORED_NAME, mtid=MTID_CASES.get(case, b"")), cont
    with open(path, "wb") as f:
        f.truncate((DRV_BASE + 2 * PART) * 512)              # sparse: only what is written takes room
        f.write(drive_card.STORE_HEADER)                     # a formatted +Drive (else the format guard asks)
        f.seek(DRV_BASE * 512)
        f.write(root_bytes(0 if case == "nopick" else 1, *tries))
        f.seek((DRV_BASE + PART) * 512)
        f.write(head)
        f.seek((DRV_BASE + PART + 1) * 512)
        f.write(body)
    out = {"fmt": fmt, "cont_len": len(cont), "cont_crc": hex(zlib.crc32(cont)), "read_bytes": len(body)}
    if fmt == 2:
        out.update(img_len=s2.img_len, img_crc=hex(s2.img_crc), ranges=[(hex(o), n, hex(k)) for o, n, k in s2.ranges])
    return out


# the slot's label (2026-11-28, the identity change: "drop the slot name, bake the id in the protocol"): stage 1 shows
# no stored name, only "<name> <version> <MM-DD>" from the slot's MTID record (stage1.c slot_label, its twin
# mt_label.py), else nothing (SLOT n). The cards: chain, badcrc and fallback carry a valid record (the named path),
# badmtid one whose CRC fails (empty), the v2 cases none (empty); the v1 header's stored name differs from the label
# on purpose (it must never show). Expected screens come from the record read back from the card (mt_label.card_label).
STORED_NAME = b"stored 9.9.9 01-01"
GUEST_MTID = mt_label.mtid_record(b"guest", (0, 1, 2, 0), b"2026-11-28")
GUEST_LABEL = b"guest 0.1.2 11-28"                       # what the spec makes of GUEST_MTID (the twin checked on it)
MTID_CASES = {"chain": GUEST_MTID, "badcrc": GUEST_MTID, "fallback": GUEST_MTID,
              "badmtid": mt_label.mtid_record(b"guest", (0, 1, 2, 0), b"2026-11-28", bad_crc=True)}
# the boot messages (csrc/multitone/msg.c): what each case must put on the screen at the decision point (None:
# nothing sent, stock's logo stays); badcrc: the header reads, so the boot frame shows before the container's CRC
# fails; v2 (chain2, badimg2): the frame before the image's CRC is checked; badhead2: the header refused. The label's
# trailing version and date are dropped on the frame; MULTITONE's version: s1.h MT1_RELEASE (never a copy: v1.0.0
# failed here on 0.0.1) and multitone_code.json "mt_date"
RELEASE = next(ln.split('"')[1] for ln in (HERE.parent / "csrc/multitone/s1.h").read_text().splitlines()
               if ln.startswith("#define MT1_RELEASE"))
VER = f"{RELEASE} {SPEC['mt_date']}"


def ver_or_date(w: str) -> bool:
    return bool(w) and all(c in "0123456789.-" for c in w) and any(c in ".-" for c in w)


def slot_lines(name: bytes, slot: int) -> list[str]:
    """msg.c mt1_slot_lines: "BOOTING SLOT n", then the slot's name as stored (printable, else '?'), its last words
    dropped while each is a version or a date (but never the whole name), 21 characters"""
    raw = name[:32].split(b"\0", 1)[0].decode("latin-1")
    words = raw.split(" ")
    while len(words) > 1 and ver_or_date(words[-1]) and " ".join(words[:-1]).rstrip(" "):
        words = " ".join(words[:-1]).rstrip(" ").split(" ")
    text = " ".join(words)
    return [f"BOOTING SLOT {slot}", "".join(c if " " <= c <= "~" else "?" for c in text)[:21]]


def boot_lines(name: bytes, slot: int) -> list[str]:
    return ["MULTITONE", VER] + slot_lines(name, slot)


def failed_lines(label: bytes, slot: int) -> list[str]:
    """stage1.c show_failed: "SLOT n NAME FAILED TWICE" on one line when it fits, else "SLOT n NAME" / "FAILED
    TWICE" (NAME: the label as the booting screen trims it; none when empty), then BOOTING / 1.12 + MULTITONE"""
    nm = slot_lines(label, slot)[1]
    sl = (f"SLOT {slot}" + (f" {nm}" if nm else ""))[:mt_label.MSG_COLS]
    one = len(sl) + 1 + len("FAILED TWICE") <= mt_label.MSG_COLS
    mid = [f"{sl} FAILED TWICE"] if one else [sl, "FAILED TWICE"]
    return ["MULTITONE", VER] + mid + ["BOOTING", "1.12 + MULTITONE"]


MSG = {"stop": ["1.12 + MULTITONE", VER, "RECOVERY MODE"],
       "nopick": ["MULTITONE", VER, "BOOTING", "1.12 + MULTITONE"]}
LABELLED = ("chain", "badcrc", "chain2", "badimg2", "badmtid")      # the boot frame with the slot's label
CHAINS = ("chain", "chain2", "badmtid")                            # run 1 reaches our soft reset


def screen_lines(case: str, label: bytes, slot: int) -> list[str] | None:
    """what CASE must show, for the slot whose label (from its card) is LABEL; None: nothing sent"""
    if case in LABELLED:
        return boot_lines(label, slot)
    if case == "fallback":
        return failed_lines(label, slot)
    return MSG.get(case)
P_GROUP, P_SHOW = 0x40131F04, 0x40131EEC         # stock's panel group sender and show (0xB8)
PANEL_AT = {0x0112: (P_GROUP, P_SHOW), 0x0111: (0x40131C24, 0x40131C0C)}   # per guest base (MT111: stock 1.11's)
P_BACK = 0x402A10CC                              # stock's BACK pointer: the frame on the glass


BARRED = {"chain", "badcrc", "chain2", "badimg2", "badmtid"}    # the boot frame: the progress bar (progress.h); pick 0 none
# progress.h: 2026-11-28 the reset route's split and late = where stage 1 left the bar (the guest resumes there)
PROG_AT, PROG_START, PROG_S1_END, PROG_SPLIT, PROG_LATE = 0x47F0FFC0, 20, 30, 30, 30
BAR_Y, BAR_PAGES = 28, (4, 3)                    # msg.c: the bar's rows 28..35, on pages 4 and 3


def render(lines: list[str], font: bytes, pct: int | None = None) -> bytes:
    """the frame msg.c composes, from the chunk's own font table: lines centred (6 px a glyph, 10 a line), the block
    centred on the screen; or, when PCT is given, the boot frame (2026-11-28): lines 1 and 2 at rows 7 and 17, the bar
    on rows 28..35 (a frame from x 13 to 114, PCT of its 100 inner columns filled on rows 30..33), lines 3 and 4 at rows
    40 and 50; the panel's layout: byte page + 8 * column, page 0 the bottom rows, bit n = row 8 * (7 - page) + n"""
    fb = bytearray(1024)
    top = (64 - (len(lines) * 10 - 3)) // 2
    rows = [top + 10 * i for i in range(len(lines))] if pct is None else [7, 17, 40, 50][:len(lines)]
    if pct is not None:
        for x in range(13, 115):
            g = 0xFF if x in (13, 114) else (0xBD if x - 14 < pct else 0x81)
            for r in range(8):
                if g >> r & 1:
                    y = BAR_Y + r
                    fb[(7 - y // 8) + 8 * x] |= 1 << (y % 8)
    for li, text in enumerate(lines):
        text = text[:21].upper()
        x0 = (128 - (len(text) * 6 - 1)) // 2
        for i, ch in enumerate(text):
            c = ord(ch) if 0x20 <= ord(ch) <= 0x5F else ord("?")
            for k in range(5):
                g = font[(c - 0x20) * 5 + k]
                for r in range(7):
                    if g >> r & 1:
                        x, y = x0 + i * 6 + k, rows[li] + r
                        fb[(7 - y // 8) + 8 * x] |= 1 << (y % 8)
    return bytes(fb)


def run1(s1: pathlib.Path, card: pathlib.Path, limit: int, keys: int, case: str | None = None,
         boot_on: bool = False, setup=None) -> dict:
    """stage 1 from reset to its soft reset or stock's DSP upload; BOOT_ON: on past the upload to stock's first panel
    frame (its UI). CASE: a fast-menu case (its clock, keys and UART ring, emu_multitone_fm.Bench). SETUP(m, st, out):
    more hooks, installed before this run's own (scripts/emu_panel_quiet.py: UART8's transmitter)"""
    img = P1.sections(s1)[1]
    out = {"stop": None, "groups": 0, "shows": 0, "glass": bytearray(1024), "cost": {}}
    marks: dict[str, int] = {}
    pend: dict[int, tuple[str, int]] = {}

    def extra(uc, a, size, st):
        if st["n"] >= limit:
            uc.emu_stop()
        if a in pend:                                  # a call of ours returned: its instruction count
            name, n0 = pend.pop(a)
            out["cost"][name] = st["n"] - n0

    restore, keep = quickboot._alias_ddr()
    try:
        m, st, start = dspboot.prepare(str(s1), img, extra_hook=extra, card_image=str(card))
    except Exception:
        restore()
        raise
    uc = m.uc
    uc.mem_write(0x40800004, struct.pack(">I", P3.FLAGS))      # the bootstrap's flags word at the entry's 4(sp)
    if setup is not None:                       # (first: unicorn runs no hook after one that stops the run)
        setup(m, st, out)

    def on_rcr(u, acc, a, size, v, d):
        if v & 0x80:
            out["stop"] = "soft reset"
            u.emu_stop()

    def on_upload(u, a, s, d):
        marks.setdefault("upload", st["n"])
        out["stop"] = "stock goes on (the DSP upload)"
        if not boot_on:
            u.emu_stop()

    def on_frame(u, a, s, d):                      # boot_on: stock's first panel frame (its UI drawn)
        marks.setdefault("frame", st["n"])
        out["stop"] = "stock drew its UI (a panel frame)"
        u.emu_stop()

    def on_fault(u, a, s, d):                      # stock's fault reporter (EXCEPTION)
        out["stop"] = "FAULT (stock's reporter 0x4011ed4a)"
        u.emu_stop()

    bench = FM.Bench(uc, case, SYM)

    def on_hook(u, a, s, d):                       # the decision point: the keys as the test wants them held
        bench.at_decision(u)
        if keys:
            u.mem_write(KEYS2, bytes([keys]))
    def on_group(u, a, s, d):                       # stock's group sender: the glass as the panel gets it
        sp = u.reg_read(UC_M68K_REG_A7)
        col, page, ptr = struct.unpack(">III", bytes(u.mem_read(sp + 4, 12)))
        data = bytes(u.mem_read(ptr, 8))
        for k in range(8):
            if col + k < 128 and page < 8:
                out["glass"][page + 8 * (col + k)] = data[k]
        out["groups"] += 1

    def on_show(u, a, s, d):
        out["shows"] += 1

    def on_call(name):
        def h(u, a, s, d):
            ra = struct.unpack(">I", bytes(u.mem_read(u.reg_read(UC_M68K_REG_A7), 4)))[0]
            pend[ra] = (name, st["n"])
        return h

    uc.hook_add(UC_HOOK_CODE, on_group, begin=P_GROUP, end=P_GROUP)
    uc.hook_add(UC_HOOK_CODE, on_show, begin=P_SHOW, end=P_SHOW)
    uc.hook_add(UC_HOOK_CODE, on_call("show"), begin=SYM["mt1_show"], end=SYM["mt1_show"])
    uc.hook_add(UC_HOOK_CODE, on_call("quiet"), begin=SYM["mt1_panel_quiet"], end=SYM["mt1_panel_quiet"])
    uc.hook_add(UC_HOOK_MEM_WRITE, on_rcr, begin=RCR, end=RCR)
    uc.hook_add(UC_HOOK_CODE, on_upload, begin=UPLOADER, end=UPLOADER)
    uc.hook_add(UC_HOOK_CODE, on_hook, begin=SYM["mt1_late"], end=SYM["mt1_late"])
    bench.install(uc, out["glass"], P_SHOW)
    if boot_on:
        from emu import symbols
        uc.hook_add(UC_HOOK_CODE, on_frame, begin=symbols.resolve(img).panel_diff,
                    end=symbols.resolve(img).panel_diff)
        uc.hook_add(UC_HOOK_CODE, on_fault, begin=0x4011ED4A, end=0x4011ED4A)
    try:
        uc.emu_start(start, 0, count=limit * 3)
    except UcError as e:
        out["stop"] = out["stop"] or str(e)
    finally:
        restore()
    m.ddr_alias = keep
    v = struct.unpack(">11I", bytes(uc.mem_read(SYM["mt1_state"], 44)))
    names = ["why", "keys", "pick", "tries", "t_start", "t_read", "t_depack", "t_reset", "img_len", "cont_len", "fmt"]
    out["state"] = dict(zip(names, v))
    out["state"]["why"] = WHY1[v[0]] if v[0] < len(WHY1) else v[0]
    out["n"] = st["n"]
    ov = m.esdhc.card.overlay
    out["root_after"] = bytes(ov.get(DRV_BASE * 512 + i, 0) for i in range(32)).hex() if ov else None
    out["written_bytes"] = len(ov)
    out["window"] = bytes(uc.mem_read(MT_WIN, MT_WIN_END - MT_WIN))
    w = struct.unpack(">4I", bytes(uc.mem_read(SYM["mt1_list"], 16)))
    out["list"] = dict(zip(["state", "rows", "root_ok", "spare"], w))
    out["fm"] = bench.fm_state(uc)
    out["clock"] = bench.clock                       # the menu's clock, unwrapped (emu_multitone_fm.Bench)
    out["shows_at"] = [(t, hashlib.sha256(g).hexdigest()[:12]) for t, g in bench.shows]
    out["show_glass"] = bench.shows
    out["probe"] = {**bench.probe, "marks": marks,
                    "after_menu_to_frame": marks["frame"] - marks["upload"] if "frame" in marks else None,
                    "tasks_created_before_frame_or_stop": sorted({hex(v["entry"]) for v in
                                                                  st["task_create_hits"].values()})}
    out["mark"] = bytes(uc.mem_read(MT_MARK, 112))
    # stage 1 as a member (s1member.c): mt1_mem.member, and A1's boot check's state (boot112.c mt112_state)
    out["member"] = struct.unpack(">I", bytes(uc.mem_read(SYM["mt1_mem"], 4)))[0]
    out["mt112_state"] = struct.unpack(">I", bytes(uc.mem_read(SYM["mt112_state"], 4)))[0]
    out["font"] = bytes(uc.mem_read(SYM["mt1_font"], 320))
    out["font_s"] = bytes(uc.mem_read(SYM["mt1_font_s"], 128))     # the PLAY list's 3 x 5 font (menu.c)
    back = struct.unpack(">I", bytes(uc.mem_read(P_BACK, 4)))[0]
    out["back"] = bytes(uc.mem_read(back, 1024))
    out["glass"] = bytes(out["glass"])
    msg = struct.unpack(">5I", bytes(uc.mem_read(SYM["mt1_msg"], 20)))
    out["bar"], out["bars"] = msg[2], msg[3]
    out["prog"] = bytes(uc.mem_read(PROG_AT, 64))
    out["overlay"] = dict(ov) if ov else {}            # what run 1 wrote to the +Drive (byte offset -> value)
    out["models"] = honest.report(m)                   # nobs2 B0: the pin check, the eSDHC's rules
    return out


def prog_of(raw: bytes) -> dict | None:
    """the progress record (progress.h) if valid"""
    magic, ver, pct, split, late = struct.unpack(">5I", raw[:20])
    if magic != 0x4D545047 or ver != 1 or struct.unpack(">I", raw[60:64])[0] != zlib.crc32(raw[:60]):
        return None
    return {"pct": pct, "split": split, "late": late, "name": raw[20:44].split(b"\0")[0].decode("ascii", "replace")}


def card_label(card: pathlib.Path, pick: int) -> bytes:
    """slot PICK's label as stage 1 makes it, from the MTID record on CARD (made here, or the receiver's)"""
    return mt_label.card_label(card, DRV_BASE + pick * PART)


def check_label(case: str, label: bytes) -> dict:
    """the twin on the cards made here: the record gives the label the spec says (named, or empty)"""
    want = GUEST_LABEL if MTID_CASES.get(case) == GUEST_MTID else b""
    shown = want.decode() or "empty: SLOT n"
    return {f"the card's MTID record gives the label {shown} (identity.md 3.2, stage1.c slot_label)":
            label == want.ljust(mt_label.NAME_LEN, b"\0")}


def check_screen(r: dict, case: str, png: pathlib.Path | None, label: bytes, slot: int = 1) -> dict:
    """the message on the panel at the decision point: the frame sent (every group, then one show) is the one msg.c
    must compose for this case (LABEL: the slot's, from its card's MTID record); the other cases send nothing"""
    c = {}
    want = screen_lines(case, label, slot)
    if png is not None and r["groups"]:
        from emu import panel
        panel.write_png(r["glass"], str(png))
        r["png"] = str(png)
    if want is None:
        c["nothing sent to the panel (stock's logo stays)"] = r["groups"] == 0 and r["shows"] == 0
    else:
        pct = r["bar"] if case in BARRED else None
        if case in BARRED:
            c[f"the bar drawn and grown (whole frame at 0, then {r['bars']} bar updates to {pct} %)"] = \
                r["bars"] >= 1 and (case not in CHAINS or pct == PROG_S1_END)
        c[f"the screen says {' / '.join(want).upper()}: 128 groups, one show, the frame as composed"] = \
            r["groups"] == 128 + 28 * r["bars"] and r["shows"] == 1 + r["bars"] and r["glass"] == render(
                want, r["font"], pct)
        c["stock's BACK holds the frame sent (its next diff starts from the glass)"] = r["back"] == r["glass"]
    p = prog_of(r["prog"])
    if case in CHAINS:
        name = mt_label.record_name(label, slot)
        c[f"the progress record for the guest: {PROG_S1_END} %, split {PROG_SPLIT}, late {PROG_LATE}, the name "
          f"{name}"] = p is not None and (p["pct"], p["split"], p["late"], p["name"]) == (PROG_S1_END, PROG_SPLIT,
                                                                                         PROG_LATE, name)
    else:
        c["no progress record"] = p is None
    return c


def menu_screens(r: dict, case: str, png: pathlib.Path | None) -> dict:
    """a fast-menu case's PNGs (the menu as it opened, as it was before its end or at the case's shot, the screen it
    left) and, for a pick, the chain's progress record"""
    c = {}
    shots = [g for _, g in r["show_glass"]]
    menu = len(FM.model(case))
    if png is not None and shots:
        from emu import panel
        at = FM.shot_index(case)
        picks = {"open": shots[0], "last": shots[min(menu, len(shots)) - 1], "end": bytes(r["glass"])}
        if at is not None and at < len(shots):
            picks["shot"] = shots[at]
        r["png"] = {}
        for k, g in picks.items():
            path = png.with_name(f"{png.stem}_{k}.png")
            panel.write_png(g, str(path))
            r["png"][k] = str(path)
    p = prog_of(r["prog"])
    if FM.CASES[case]["end"] == "slot":
        g = FM.CASES[case]["guest"]
        name = mt_label.record_name(FM.label(g), g)
        c[f"the progress record for the guest: {PROG_S1_END} %, split {PROG_SPLIT}, late {PROG_LATE}, the name "
          f"{name}"] = \
            p is not None and (p["pct"], p["split"], p["late"], p["name"]) == (PROG_S1_END, PROG_SPLIT, PROG_LATE, name)
    else:
        c["no progress record"] = p is None
    return c


def card_with(src: pathlib.Path, overlay: dict, dst: pathlib.Path) -> None:
    """SRC with OVERLAY (an emulated card's writes: byte offset -> value) applied, as the next boot reads it"""
    import shutil
    shutil.copyfile(src, dst)
    with open(dst, "r+b") as f:
        for off in sorted(overlay):
            f.seek(off)
            f.write(bytes([overlay[off]]))


def wishes_layout(guest: pathlib.Path) -> dict:
    """the C chunk's layout (data symbols) when GUEST is a Wishes build of this tree, else {}"""
    wr = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    head = bytes.fromhex(wr["c_chunk"]["code"])[:256]
    return wr["layout"] if head in P1.sections(guest)[1] else {}


def wishes_sym(guest: pathlib.Path, name: str) -> int | None:
    """NAME's address in GUEST's C chunk when GUEST is a Wishes build of this tree (its chunk's first bytes in its MAIN
    OS), else None (stock: no progress bar of its own)"""
    wr = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
    head = bytes.fromhex(wr["c_chunk"]["code"])[:256]
    return wr["c_text_symbols"].get(name) if head in P1.sections(guest)[1] else None


RING_BUSY, RING_HEAD, RING_QUEUED, RING_SENT = 0x4058E5BC, 0x4058E5D0, 0x4058E5D8, 0x4058E5DC   # stock's panel ring
RING_CITER, RING_BITER = 0xFC045474, 0xFC04547C                                                 # its eDMA channel


def ring_drained(uc) -> None:
    """stock's panel UART ring (4 KiB, sent by eDMA, 0x4000220c) as the DMA leaves it once every byte is out: nothing
    in flight, nothing queued. The emulator does not run that channel to its end, so the ring only fills; a call made
    after the run (guest_ui) would wait in stock's sender for room it never gets once the guest's bar steps have
    queued their rows (2026-11-26). On the unit the ring drains at 15,625 bytes a second."""
    head = struct.unpack(">I", bytes(uc.mem_read(RING_HEAD, 4)))[0]
    citer, biter = (struct.unpack(">H", bytes(uc.mem_read(a_, 2)))[0] for a_ in (RING_CITER, RING_BITER))
    uc.mem_write(RING_SENT, struct.pack(">I", (head + citer - biter) & 0xFFF))   # (stock's test: used = 0)
    uc.mem_write(RING_QUEUED, bytes(4))
    uc.mem_write(RING_BUSY, bytes(4))


def guest_ui(uc, guest: pathlib.Path, rec: dict) -> bytes | None:
    """the guest's first UI pass, as far as the bar goes: the guest's mt_prog_guest(1) called after the run (the boots
    from reset never reach the UI loop); -> the glass its groups make, or None (not a Wishes guest)"""
    fn = wishes_sym(guest, "mt_prog_guest")
    if fn is None:
        return None
    glass, n = bytearray(rec["glass"]), [0]
    ring_drained(uc)

    def on_group(u, a, s, d):
        sp = u.reg_read(UC_M68K_REG_A7)
        col, page, ptr = struct.unpack(">III", bytes(u.mem_read(sp + 4, 12)))
        data = bytes(u.mem_read(ptr, 8))
        for k in range(8):
            glass[page + 8 * (col + k)] = data[k]
        n[0] += 1
    h = uc.hook_add(UC_HOOK_CODE, on_group, begin=P_GROUP, end=P_GROUP)
    sp = (uc.reg_read(UC_M68K_REG_A7) - 0x2000) & ~3
    stop_at = 0x40000400                                    # a return address never reached otherwise
    uc.mem_write(sp, struct.pack(">II", stop_at, 1))
    uc.reg_write(UC_M68K_REG_A7, sp)
    uc.emu_start(fn, stop_at, count=5_000_000)
    uc.hook_del(h)
    rec["ui_groups"] = n[0]
    rec["prog_after_ui"] = prog_of(bytes(uc.mem_read(PROG_AT, 64)))
    return bytes(glass)


def run2(s1: pathlib.Path, guest: pathlib.Path, window: bytes, mark: bytes, limit: int, prog: bytes = bytes(64),
         card: pathlib.Path | None = None, peek: dict | None = None) -> dict:
    """STAGE1's second boot over run 1's window and mark; recorded from GUEST's first instruction (P3.run's hooks).
    CARD (--drive2): the +Drive run 1 left (else none, as before); any soft reset (an RCR write) is recorded"""
    g_img, _, _ = P3.guest_parts(guest)
    base = P3.base_of(g_img)
    read_va = P3.VERS[base][0]
    s1_img = P1.sections(s1)[1]
    g_entry = struct.unpack(">I", g_img[:4])[0]
    rec = {"blocks": hashlib.sha256(), "mmio": hashlib.sha256(), "mmio_n": 0, "sharc": bytearray(), "nor": [],
           "requests": [], "request_sps": [], "chip": [], "checkpoints": {}}
    pre, on = [0], [False]
    armed = [False]

    def extra(uc, a, size, st):
        if not on[0] or MT_LOAD <= a < MT_TOP:
            pre[0] += 1
        elif st["n"] - pre[0] >= limit:
            uc.emu_stop()

    restore, keep = quickboot._alias_ddr()
    try:
        with P3._Swap(P3.flash_of(s1, False), SYM["mt_tramp"]):
            m, st, start = P3.prepare_handover(s1, s1_img, g_img, extra_hook=extra,
                                               **({"card_image": str(card)} if card is not None else {}))
    except Exception:
        restore()
        raise
    uc = m.uc
    uc.mem_write(0x40800004, struct.pack(">I", P3.FLAGS))      # the bootstrap's flags word at the entry's 4(sp)
    uc.mem_write(MT_WIN, window)
    uc.mem_write(MT_MARK, mark)
    uc.mem_write(PROG_AT, prog)                      # run 1's progress record, as our soft reset keeps it

    def gn() -> int:
        return st["n"] - pre[0]

    def on_init(u, a, s, d):
        armed[0] = True

    def on_block(u, a, size, d):
        if armed[0] and not on[0] and a == g_entry:     # the guest's first block: recording on from here
            on[0] = True
            rec["prog_at_entry"] = prog_of(bytes(u.mem_read(PROG_AT, 64)))
            sp_ = u.reg_read(UC_M68K_REG_A7)
            rec["flags_at_entry"] = hex(struct.unpack(">I", bytes(u.mem_read(sp_ + 4, 4)))[0])
        if on[0] and not MT_LOAD <= a < MT_TOP:
            rec["blocks"].update(a.to_bytes(4, "big"))

    rec["glass"], rec["groups"] = bytearray(1024), 0

    def on_group2(u, a, s, d):                       # the guest's own draws (a Wishes guest's bar)
        if not on[0]:
            return
        sp = u.reg_read(UC_M68K_REG_A7)
        col, page, ptr = struct.unpack(">III", bytes(u.mem_read(sp + 4, 12)))
        data = bytes(u.mem_read(ptr, 8))
        for k in range(8):
            rec["glass"][page + 8 * (col + k)] = data[k]
        rec["groups"] += 1

    rec["shows"] = []

    def on_show2(u, a, s, d):                        # each frame the guest shows (2026-11-26: its bar's steps)
        if on[0]:
            rec["shows"].append((gn(), bytes(rec["glass"])))

    def on_mmio(u, access, a, size, value, d):
        if not on[0]:
            return
        rec["mmio"].update(struct.pack(">IBI", a, size, value & 0xFFFFFFFF))
        rec["mmio_n"] += 1
        if a == P1.SHARC_PUSHR and (value >> 16) & 0xFFFF == 0x9001:
            rec["sharc"].append(value & 0xFF)
        elif a == P1.NOR_PUSHR and (value >> 16) & 0xFFFF == 0x8402 and (value & 0xFF) in P1.NOR_WRITES:
            rec["nor"].append((gn(), hex(value)))

    def checkpoint(name):
        def hook(u, a, s, d):
            if on[0] and name not in rec["checkpoints"]:
                rec["checkpoints"][name] = {"n": gn(), "blocks": rec["blocks"].hexdigest(),
                                            "mmio": rec["mmio"].hexdigest(), "mmio_n": rec["mmio_n"]}
        return hook

    def on_request(u, a, s, d):
        if on[0]:
            sp_ = u.reg_read(UC_M68K_REG_A7)
            off, ln = struct.unpack(">II", bytes(u.mem_read(sp_ + 4, 8)))
            rec["requests"].append((off, ln))
            rec["request_sps"].append(sp_)

    rec["resets"] = []

    def on_rcr2(u, acc, a, size, v, d):              # a soft reset: recorded (a guest must make none by itself)
        if v & 0x80:
            rec["resets"].append(gn())
            u.emu_stop()

    rec["jedec"] = []
    P3.play_jedec(uc, base, rec["jedec"])
    uc.hook_add(UC_HOOK_MEM_WRITE, on_rcr2, begin=RCR, end=RCR)
    uc.hook_add(UC_HOOK_CODE, on_init, begin=SYM["mt_init"], end=SYM["mt_init"])
    uc.hook_add(UC_HOOK_BLOCK, on_block)
    g_group, g_show = PANEL_AT[base]
    uc.hook_add(UC_HOOK_CODE, on_group2, begin=g_group, end=g_group)
    uc.hook_add(UC_HOOK_CODE, on_show2, begin=g_show, end=g_show)
    for lo, hi in P1.MMIO:
        uc.hook_add(UC_HOOK_MEM_WRITE, on_mmio, begin=lo, end=hi)
    uc.hook_add(UC_HOOK_CODE, checkpoint("main"), begin=P1.MAIN, end=P1.MAIN)
    uc.hook_add(UC_HOOK_CODE, checkpoint("decision"), begin=P3.DECISION_VA[base], end=P3.DECISION_VA[base])
    uc.hook_add(UC_HOOK_CODE, on_request, begin=read_va, end=read_va)
    try:
        uc.emu_start(start, 0, count=limit * 3)
        stop = "limit"
        # the end of the run as the direct boot's is recorded first; then a Wishes guest's first UI pass is called
        # (its own budget: the limit counts from here) and nothing of it is in the comparison
        rec["checkpoints"]["end"] = {"n": gn(), "blocks": rec["blocks"].hexdigest(), "mmio": rec["mmio"].hexdigest(),
                                     "mmio_n": rec["mmio_n"]}
        rec["glass_late"] = bytes(rec["glass"])      # the guest's last frame before its UI pass's
        if on[0] and wishes_sym(guest, "mt_prog_guest") is not None:
            on[0] = False                            # (no recording of the call)
            pre[0] = st["n"]
            rec["guest_glass"] = guest_ui(uc, guest, rec)
            on[0] = True
    except UcError as e:
        stop = str(e)
    finally:
        restore()
    m.ddr_alias = keep
    rec["checkpoints"].setdefault("end", {"n": gn(), "blocks": rec["blocks"].hexdigest(),
                                          "mmio": rec["mmio"].hexdigest(), "mmio_n": rec["mmio_n"]})
    rec["stop"], rec["pre"], rec["base"], rec["guest_ran"] = stop, pre[0], hex(base), on[0]
    rec["chip"] = [(o, n) for o, n, _ in st["reads"]]
    rec["sharc_sha"], rec["sharc_n"] = hashlib.sha256(rec["sharc"]).hexdigest(), len(rec["sharc"])
    rec["state"] = P3.state(uc, SYM)
    rec["peek"] = {k: struct.unpack(">I", bytes(uc.mem_read(v, 4)))[0] for k, v in (peek or {}).items()}
    rec["host_container_reads"] = [(hex(o), n) for o, n in rec["chip"] if o < 0x400000 and o + n > P3.NOR]
    rec["models"] = honest.report(m, base)             # nobs2 B0: the guest's own pin check and eSDHC rules
    ov = m.esdhc.card.overlay                         # (nobs2 B2: the root a guest writes after an early chain)
    rec["root_after"] = bytes(ov.get(DRV_BASE * 512 + i, 0) for i in range(32)).hex() if ov else None
    return rec


def check_chain(r: dict, guest: pathlib.Path, fmt: int, slot: int) -> dict:
    """run 1 of a chain of SLOT (format FMT): the soft reset, the window, the mark, the root"""
    g_img, cont, _ = P3.guest_parts(guest)
    c = {}
    win = r["window"]
    mk = struct.unpack(">9I", r["mark"][:36])
    base = 0x0112 if fmt == 1 else mt_slot.slot_v2(cont).base     # (v2: the image's own base, MT111)
    c["stopped at our soft reset"] = r["stop"] == "soft reset"
    c["stage 1 says chained"] = r["state"]["why"] == "chained"
    c[f"stage 1 read a v{fmt} slot"] = r["state"]["fmt"] == fmt
    c["window image = GUEST's MAIN OS unpacked"] = win[:len(g_img)] == g_img
    if fmt == 1:
        c["window container = GUEST's container"] = win[CONT_AT - MT_WIN:CONT_AT - MT_WIN + len(cont)] == cont
        want = [(0x80000, len(cont), CONT_AT, zlib.crc32(cont))]
    else:
        s2 = mt_slot.slot_v2(cont)
        at, want = CONT_AT, []
        for o, n, k in s2.ranges:
            want.append((0x80000 + o, n, at, k))
            at += (n + 3) & ~3
        c["window ranges = GUEST's container but section 3, each where the mark says"] = all(
            win[a - MT_WIN:a - MT_WIN + n] == cont[o - 0x80000:o - 0x80000 + n] for o, n, a, _ in want)
        c["mark: the image's CRC = the slot's"] = mk[7] == s2.img_crc
    got = [struct.unpack_from(">4I", r["mark"], 36 + 16 * k) for k in range(mk[8])]
    c["mark: the ranges (container offset, length, window address, CRC)"] = got == want
    c[f"mark: MBHO, slot {slot}, base {base:#06x}, image length"] = (mk[0], mk[3], mk[4], mk[6]) == \
        (0x4D42484F, slot, base, len(g_img))
    c["mark CRC"] = struct.unpack(">I", r["mark"][108:112])[0] == zlib.crc32(r["mark"][:108])
    c["mark names a build (not 0)"] = mk[2] != 0
    c[f"root written: pick {slot}, pending 1, tries 1, last why chained"] = \
        r["root_after"] == root_bytes_with_why(slot, 1, 1).hex()
    c["only the root written to the +Drive"] = r["written_bytes"] == 512
    return c


def check_menu(r: dict, guest: pathlib.Path, case: str) -> dict:
    """a fast-menu case: the scan, then the menu's run (emu_multitone_fm.checks), then a chain or stock going on"""
    cs = FM.CASES[case]
    c = {}
    lst = r["list"]
    c[f"the scan: {len(cs['slots'])} row(s), the root {'read' if cs['pick'] is not None else 'absent'}"] = \
        (lst["state"], lst["rows"], lst["root_ok"]) == (1, len(cs["slots"]), int(cs["pick"] is not None))
    if cs["end"] == "slot":
        c.update(check_chain(r, guest, 1, cs["guest"]))
    else:
        c["stage 1 says play"] = r["state"]["why"] == "play"
        if cs.get("boot_on"):
            c["stock goes on and draws its UI (a panel frame), no fault"] = \
                r["stop"] == "stock drew its UI (a panel frame)"
        else:
            c["stock goes on (the DSP upload reached)"] = r["stop"] == "stock goes on (the DSP upload)"
        c["no mark"] = r["mark"][:4] != b"MBHO"
        win = r["window"]
        st = 4 + NAME
        rows = [(struct.unpack(">I", win[4 + i * st:8 + i * st])[0], win[8 + i * st:8 + i * st + NAME].split(b"\0")[0])
                for i in range(struct.unpack(">I", win[:4])[0])]
        c["the table: every valid slot in order, its name (the pick's with '*'), no damaged one"] = \
            rows == want_rows(case)
        r["rows_read"] = [(s_, n.decode()) for s_, n in rows]
    c.update(FM.checks(r, case, r["font"],
                       lambda label, slot: render(boot_lines(label, slot), r["font"], PROG_S1_END),
                       render(MSG["nopick"], r["font"])))
    return c


def card_fmt(card: pathlib.Path, pick: int) -> int:
    """the format (1, 2) of slot PICK's header on a given card (--use-card: protocol 4's receiver writes v2)"""
    with open(card, "rb") as f:
        f.seek((DRV_BASE + pick * PART) * 512 + 4)
        return struct.unpack(">I", f.read(4))[0]


def check_run1(r: dict, guest: pathlib.Path, case: str, pick: int = 1, fmt: int | None = None) -> dict:
    if case in CHAINS:
        c = check_chain(r, guest, fmt or (2 if case == "chain2" else 1), pick)
    elif case in FM.CASES:
        c = check_menu(r, guest, case)
    else:
        want = {"stop": "stop", "nopick": "no_pick", "badcrc": "cont_crc", "fallback": "fallback",
                "badimg2": "img_crc", "badhead2": "slot", "v1big": "slot"}[case]
        c = {"stock goes on (the DSP upload reached)": r["stop"] == "stock goes on (the DSP upload)",
             f"stage 1 says {want}": r["state"]["why"] == want,
             "nothing written to the +Drive": r["written_bytes"] == 0,
             "no mark": r["mark"][:4] != b"MBHO"}
    chained = case in CHAINS or FM.CASES.get(case, {}).get("end") == "slot"
    if case == "stop":                         # recovery is plain stock: not a member, no boot check
        c["STOP: not a member (mt1_mem.member 0), the boot check never ran (mt112_state 0)"] = \
            (r["member"], r["mt112_state"]) == (0, 0)
    elif not chained:                          # stock goes on: a member, A1's check ran after mt1_late
        c["a member (mt1_mem.member 1), the boot check ran before stock reads the working project"] = \
            r["member"] == 1 and r["mt112_state"] != 0
    return c


def root_bytes_with_why(pick: int, pending: int, tries: int) -> bytes:
    body = struct.pack(">7I", 0x4D54524F, 1, pick, pending, tries, 1, 0)       # last_why = chained
    return body + struct.pack(">I", zlib.crc32(body))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("--card", type=pathlib.Path, required=True)
    ap.add_argument("--case", default="chain", choices=("chain", "stop", "nopick", "badcrc", "fallback", "badmtid", "v1big")
                    + V2_CASES
                    + tuple(FM.CASES))
    ap.add_argument("--limit", type=int, default=150_000_000, help="run 2 and the direct boot: the guest's instructions")
    ap.add_argument("--limit1", type=int, default=1_000_000_000, help="run 1: stage 1 to its decision and the reset")
    ap.add_argument("--json", type=pathlib.Path, required=True)
    ap.add_argument("--png", type=pathlib.Path, help="the screen at the decision point (the frame sent), as a PNG")
    ap.add_argument("--use-card", action="store_true", help="chain: boot the card as it is (not made here)")
    ap.add_argument("--pick", type=int, default=1, help="with --use-card: the root's pick on that card")
    ap.add_argument("--drive2", action="store_true",
                    help="chain: run 2 (and the direct boot it is compared with) boots with the +Drive run 1 left")
    ap.add_argument("--big", action="store_true", help="GUEST padded to a MAIN OS of MT1_IMG_MAX first (emu_mt_big.py)")
    a = ap.parse_args()
    big = None
    if a.big:                                         # stage 1 1.3.0: a guest over 4 MiB unpacked
        import emu_mt_big
        a.guest = emu_mt_big.padded(a.guest, a.card.with_name(a.card.stem + "_guest_big.syx"))
        big = emu_mt_big.big_errors(a.guest)
        print(f"--big: {a.guest.name}: MAIN OS {len(P3.guest_parts(a.guest)[0]):,} B; "
              f"{'; '.join(big) if big else 'over 4 MiB, inside this stage 1 bounds'}", flush=True)
    if a.use_card and a.case != "chain":
        raise SystemExit("--use-card: the chain case only")
    fm = FM.CASES.get(a.case)
    if a.use_card:
        out = {"case": a.case, "card": {"given": str(a.card), "pick": a.pick}}
    elif fm is not None:
        cont = dspboot.container(str(a.guest)) if fm.get("guest") else None
        out = {"case": a.case, "card": FM.card(a.card, a.case, slot_bytes, root_bytes, cont)}
    else:
        out = {"case": a.case, "card": make_card(a.card, a.guest, a.case)}
    keys = 0 if fm is not None else {"stop": 0x10}.get(a.case, 0)
    r1 = run1(a.stage1, a.card, a.limit1, keys, a.case if fm is not None else None,
              bool(fm and fm.get("boot_on")))
    out["run1"] = {k: v for k, v in r1.items() if k not in ("window", "mark", "glass", "font", "back", "show_glass",
                                                            "overlay")}
    out["run1"]["mark"] = r1["mark"].hex()
    out["checks1"] = check_run1(r1, a.guest, a.case, a.pick if a.use_card else 1,
                                card_fmt(a.card, a.pick) if a.use_card else None)
    if big is not None:
        out["checks1"][f"the guest is over stage 1 1.2.x's 4 MiB image bound and inside this stage 1's "
                       f"({guestfit.limits()['MT1_IMG_MAX']:,} B)"] = not big
    if a.case == "v1big":
        n = out["card"]["cont_len"]
        out["checks1"][f"the case's slot: format v1, its container {n:,} B over the v1 room {V1_ROOM:,} B"] = \
            out["card"]["fmt"] == 1 and n > V1_ROOM
    if fm is None:
        pick = a.pick if a.use_card else 1
        label = card_label(a.card, pick)
        out["label"] = label.split(b"\0", 1)[0].decode("latin-1")
        if not a.use_card:
            out["checks1"].update(check_label(a.case, label))
        out["checks1"].update(check_screen(r1, a.case, a.png, label, pick))
    else:
        out["checks1"].update(menu_screens(r1, a.case, a.png))
    out["checks1"][MODELS_CHECK] = honest.storage_ok(r1["models"])
    print(f"models (run 1): {json.dumps(r1['models'], default=str)[:600]}", flush=True)
    print(f"decision point: {json.dumps(r1['probe'])}", flush=True)
    if fm is not None:
        print(f"menu: {json.dumps(r1['fm'])}", flush=True)
    out["screen"] = {"groups": r1["groups"], "shows": r1["shows"], "png": r1.get("png"), "cost": r1["cost"]}
    if r1["cost"]:
        print(f"screen: instructions {r1['cost']}", flush=True)
    out["rows"] = r1.get("rows_read")
    out["list"] = r1["list"]
    print(f"run 1 ({a.case}): {r1['stop']}, stage 1 {r1['state']['why']}, n={r1['n']:,}", flush=True)
    for k, ok in out["checks1"].items():
        print(f"  {'PASS' if ok else 'FAIL'} {k}", flush=True)
    ok = all(out["checks1"].values())
    if a.case in ("chain", "chain2") and ok:
        card2 = a.card.with_name(a.card.stem + "_run2" + a.card.suffix)
        if a.drive2:                                  # 2026-11-27 (guest-hang): the guest with run 1's +Drive
            card_with(a.card, r1["overlay"], card2)
        else:                                         # a formatted, empty +Drive for both boots (2026-11-28: a card
            drive_card.formatted(card2, DRV_BASE)     # of zeros is formatted by the direct boot, never by the guest)
        lay = wishes_layout(a.guest)
        peek = {k: lay[k] for k in ("sm_state",) if isinstance(lay.get(k), int)}
        r2 = run2(a.stage1, a.guest, r1["window"], r1["mark"], a.limit, r1["prog"], card=card2, peek=peek)
        d = P3.run("direct", a.guest, a.guest, a.limit, card=card2)
        out["run2"] = P3.summary(r2)
        out["vs_direct"] = P3.compare(d, r2)
        c2 = {"the kernel booted the guest": r2["state"]["why"] == "booted" and r2["guest_ran"],
              "equal to the direct boot (main, decision, end, SHARC, read requests)":
                  all(v == "equal" for v in out["vs_direct"].values()),
              "no NOR program/erase": not r2["nor"],
              "no read of the host's container": not r2["host_container_reads"],
              "the guest got the flags with bit 5 clear": r2.get("flags_at_entry") == "0x80008404",
              "every guest read of its container answered from a staged range": r2["state"]["refused_reads"] == 0,
              "no soft reset in the guest's boot": not r2["resets"],
              MODELS_CHECK.replace("stock's", "the guest's"): honest.storage_ok(r2["models"])}
        print(f"models (run 2): {json.dumps(r2['models'], default=str)[:600]}", flush=True)
        if a.drive2:
            c2["run 2 booted with the +Drive run 1 left (the root: pending 1, tries 1)"] =                 r1["root_after"] == root_bytes_with_why(a.pick if a.use_card else 1, 1, 1).hex()
            if "sm_state" in peek:                   # a Wishes guest (csrc/safemode/normal.c, guest-hang cause B)
                c2["the guest's SAFE MODE stood down (sm_state 10: no record, no SAFE reset)"] =                     r2["peek"].get("sm_state") == 10
        card2.unlink(missing_ok=True)
        pe = r2.get("prog_at_entry")
        c2[f"the kernel took the progress record to its split, {PROG_SPLIT} %, before the guest's first instruction"] = \
            pe is not None and pe["pct"] == PROG_SPLIT
        g_img = P3.guest_parts(a.guest)[0]
        at = g_img.find(b"MTGL")                     # the guest's own boot lines (csrc/multitone/guestbar.c)
        lines = [g_img[at + 4:at + 16].split(b"\0")[0].decode(), g_img[at + 16:at + 40].split(b"\0")[0].decode()] \
            if at >= 0 else []
        out["guest_lines"] = lines
        if wishes_sym(a.guest, "mt_prog_guest") is not None:      # a Wishes guest: its half of the bar
            # (its draws are MMIO the direct boot, with no record, does not make: from its decision point on the two
            # boots differ by them; main and the decision point stay equal)
            c2["equal to the direct boot (main, decision, end, SHARC, read requests)"] = all(
                out["vs_direct"].get(k) == "equal" for k in ("main", "decision"))
            g1, g2 = r2.get("glass_late", bytes(r2["glass"])), r2.get("guest_glass")
            # 2026-11-26 (csrc/multitone/guestbar.c): every frame the guest shows before its UI is its own two lines
            # (2026-11-28: its name and "<version> <YYYY-MM-DD>" above the bar, at stage 1's rows) and the bar; the
            # first at the record's late (on the reset route where stage 1 left it), then only the bar, growing
            frames = {render(lines, r1["font"], p): p for p in range(PROG_LATE, 100)}
            steps = [(n_, frames.get(g)) for n_, g in r2["shows"]]
            pcts = [p for _, p in steps]
            out["guest_bar"] = [{"n": n_, "pct": p} for n_, p in steps]
            c2[f"the guest's decision point: {' / '.join(lines).upper()} (its own 'MTGL' lines), the bar at "
               f"{PROG_LATE} %"] = len(lines) == 2 and r2["groups"] >= 128 and pcts[:1] == [PROG_LATE]
            first = r2["shows"][0][1] if r2["shows"] else bytes(1024)
            c2["the bar goes on where stage 1 left it: the same rows, the same pixels (pages 4 and 3)"] = all(
                first[pg + 8 * x] == r1["glass"][pg + 8 * x] for pg in BAR_PAGES for x in range(128))
            c2["the guest's bar then only grows, below 100 % (every frame its two lines and the bar)"] = \
                None not in pcts and all(a_ < b_ for a_, b_ in zip(pcts, pcts[1:])) and g1 == (r2["shows"] or [(0, b"")])[-1][1]
            c2["the guest's first UI pass: the bar at 100 %, the record wiped"] = \
                g2 == render(lines, r1["font"], 100) and r2.get("prog_after_ui") is None
            if a.png is not None:
                from emu import panel
                panel.write_png(g1, str(a.png.with_name(a.png.stem + "_guest_late.png")))
                for _, g in r2["shows"]:
                    if g in frames:
                        panel.write_png(g, str(a.png.with_name(a.png.stem + f"_guest_{frames[g]:03d}.png")))
                if g2 is not None:
                    panel.write_png(g2, str(a.png.with_name(a.png.stem + "_guest_ui.png")))
        out["checks2"] = c2
        print(f"run 2: {r2['stop']}, kernel {r2['state']['why']}, vs direct {json.dumps(out['vs_direct'])[:300]}",
              flush=True)
        for k, v in c2.items():
            print(f"  {'PASS' if v else 'FAIL'} {k}", flush=True)
        ok = ok and all(c2.values())
    out["pass"] = ok
    a.json.write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
