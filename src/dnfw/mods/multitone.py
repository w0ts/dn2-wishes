"""Multitone stage 1 (docs/design/multitone/multiboot.md, "Stage 1 = stock 1.12 + the Multitone kernel only"): applied ALONE to
stock Digitone II OS 1.12, it makes the firmware the flash keeps: stock, the platform loader, the kernel CODE chunk
(`multitone_code.json`, from `scripts/gen_multitone_code.py`: csrc/multitone/kernel.c, stage1.c, depack.S, list.c,
menu.c, msg.c, s1hook.S, s1rx.c, s1rxhook.S, nobs.c and the member's C, linked at MT_LOAD), two edits of the boot
routine, the same two Wishes makes (dnfw.waverider.coldfire UPLOAD_*), one of the UI loop, the site SAFE MODE's O2 and
Wishes' wr_poll use (dnfw.waverider.coldfire POLL_SITE), one of the SysEx router, Wishes' sample link's
(dnfw.waverider.coldfire LINK_RX_SITE), and the member's sites:

- 0x400cf086 `jsr 0x400cf4b0` (the DSP upload, before the eMMC's set-up) -> three nops;
- 0x400cf0f2 `move.l %d0,0x4243989c` (where the set-up's paths meet: the decision point) -> `jsr mt1_hook`, which
  replays the store, decides (mt1_late; what it does goes on the screen, csrc/multitone/msg.c; PLAY held: the
  firmware list there and then, csrc/multitone/menu.c), then runs the upload;
- 0x4002e464 `jsr 0x4011d5d4` (the UI loop's redraw test, isDirty, the screen its argument) -> `jsr mt1_poll`
  (csrc/multitone/s1member.c), which answers as stock and does the member's UI work (A1's question and stamps, A2's
  slot LOAD, the cells; nothing on a STOP boot). It opens no list: the stock-UI list went with the fast menu
  (docs/design/multitone/multitone-list.md, section 9). Its context is checked too: the screen pushed before it, the answer's
  low byte tested after it;
- 0x4002e4ca `jsr 0x4011d60a` (the UI loop's draw of its screen, only when isDirty answered; the site Wishes' wr_screen
  uses, dnfw.waverider.coldfire SCREEN_SITE) -> `jsr mt1_screen` (csrc/multitone/s1rx.c, 1.0.1), which replays stock's
  draw, then draws the install's box over the frame while a slot install runs (csrc/multitone/s1ipbox.c, in the debug
  chunk). Its context is checked too: the canvas and the screen pushed before it, `jsr (%a4)` after it;
- 0x4002ed5e `jsr 0x4012d484` (the boot task's +Drive state call, just before stock decides to format) -> `jsr
  mt_fg_state` (csrc/multitone/fgstate.c, the format guard's boot-task check: no format and no factory content
  without a YES on stage 1's question at the decision point, csrc/multitone/fmtguard.c,
  docs/design/multitone/format-guard.md);
- 0x4012197a `lea 0x40207f9e,%a3` (stock's SysEx router, in the MIDI task; the site Wishes' sample link edits,
  dnfw.waverider.coldfire LINK_RX_SITE) -> `jsr mt1_rx_hook`, which hands the message to stage 1's firmware receiver
  (csrc/multitone/s1rx.c: Wishes' 7D 03 protocol, so the page and mt_cli install, pick and forget firmwares while stage
  1 runs stock), then to the debug channel (Wishes' test channel 7D 01, csrc/multitone/s1dbg.c: its own CODE chunk
  at 0x46a40000, found by its head), and replays the lea; every other message goes on to stock as before;
- nine sites for stage 1 as a member of the shared data rule (MEMBER_EDITS: the settings LOAD and SAVE, the hold of
  the working project, the slot write's exit, the slot LOAD's entry, isWriteProtected, stock's LOAD and NEW counted; csrc/multitone/s1member.c,
  csrc/mtdata/boot112.c, slotchk112.c), each acting as stock
  on a STOP boot.

The kernel's head carries this build's id (a CRC-32 of the edited MAIN OS and the chunk): the MBHO mark stage 1 writes
names it, and the kernel's init accepts only a mark of its own build.
"""

from __future__ import annotations

import json
import pathlib
import struct
import zlib

from . import RAM, Extent, ModError, Result
from . import platform

ID = "multitone"
NAME = "Multitone stage 1"
SUMMARY = ("1.12 + Multitone (Elektron OS 1.12 with the Multitone kernel): boots the firmware picked on the +Drive; "
           "STOP held = 1.12 + Multitone itself (recovery); PLAY held = the firmware list (at power-on, before stock's UI).")
DEVICE = 0x15                              # Digitone II
SECTION = 3
SPEC = json.loads((pathlib.Path(__file__).with_name("multitone_code.json")).read_text())
MT_WIN = 0x47800000                        # csrc/multitone/mt.h: the window and the kernel, up to MT_TOP
MT_TOP = 0x47F10000
MAGIC_HEAD = 0x4D544B54                    # mt.h MT_MAGIC_HEAD ('MTKT')
STOCK_LEN = 3196288                        # stock 1.12's MAIN OS, unpacked

UPLOAD_EARLY_SITE, UPLOAD_EARLY_STOCK = 0x400CF086, bytes.fromhex("4eb9400cf4b0")
UPLOAD_LATE_SITE, UPLOAD_LATE_STOCK = 0x400CF0F2, bytes.fromhex("23c04243989c")
NOPS3 = bytes.fromhex("4e714e714e71")
POLL_SITE, POLL_STOCK = 0x4002E464, bytes.fromhex("4eb94011d5d4")
POLL_BEFORE, POLL_AFTER = bytes.fromhex("2f0a"), bytes.fromhex("588f4a00")    # move.l %a2,-(sp) / addq #4; tst.b %d0
# (1.0.1, 2026-12-05) the UI loop's draw of its screen, reached only when isDirty answered (the site Wishes' wr_screen
# uses, dnfw.waverider.coldfire SCREEN_SITE): the install's box over stock's frame (csrc/multitone/s1ipbox.c)
SCREEN_SITE, SCREEN_STOCK = 0x4002E4CA, bytes.fromhex("4eb94011d60a")
SCREEN_BEFORE, SCREEN_AFTER = bytes.fromhex("2f0b2f0a"), bytes.fromhex("4e94")  # push canvas, screen / jsr (%a4)
RX_SITE, RX_STOCK = 0x4012197A, bytes.fromhex("47f940207f9e")   # dnfw.waverider.coldfire LINK_RX_SITE, LINK_RX_STOCK
# the format guard (csrc/multitone/fgstate.c, docs/design/multitone/format-guard.md 3.4): the boot task's state call
FG_SITE, FG_STOCK = 0x4002ED5E, bytes.fromhex("4eb94012d484")
# stage 1 as a member (the shared-data plan's section 14; csrc/multitone/s1member.c, csrc/mtdata/boot112.c): a jmp /
# jsr each over one whole stock instruction (or two), the same sites Wishes edits (dnfw.waverider.coldfire WISH_PS_*,
# and A1's hold and stamps); every one acts as stock on a STOP boot (mt1_mem.member 0, mt112_armed 0)
MEMBER_EDITS = (
    (0x400DF58C, bytes.fromhex("322b00ec7141"), "4ef9", "mt1_ps_load_stub",
     "the project settings LOAD (a branch target: jmp) -> jmp mt1_ps_load_stub"),
    (0x400DF89E, bytes.fromhex("700224807001"), "4ef9", "mt1_ps_save_stub",
     "the project settings SAVE -> jmp mt1_ps_save_stub (the stamp)"),
    (0x400BB4A0, bytes.fromhex("23c0405ce858"), "4eb9", "mt112_mram_store",
     "the empty project's MRAM request -> jsr mt112_mram_store (the hold)"),
    (0x4002F170, bytes.fromhex("4eb9400f2008"), "4eb9", "mt112_next",
     "the power-off write's bank pick -> jsr mt112_next (the hold)"),
    (0x40040282, bytes.fromhex("4fef00344e75"), "4ef9", "mt112_slot_tail",
     "the slot write's exit -> jmp mt112_slot_tail (the slot's stamp)"),
    (0x4009DD8C, bytes.fromhex("4e56ff5c48d73cfc"), "4ef9", "mt_slotchk_load_hook",
     "ProjectManager's interactive load's entry -> jmp mt_slotchk_load_hook ; nop (A2's slot check)"),
    (0x4012D888, bytes.fromhex("4fefffe848d7003c"), "4ef9", "mt_ro_wp_hook",
     "MmcFs::isWriteProtected's entry -> jmp mt_ro_wp_hook ; nop (a slot opened read-only)"),
    (0x40042ED2, bytes.fromhex("2f052f034ebabc8a"), "4ef9", "mt1_pj_loaded_stub",
     "a project LOAD that succeeded (its slot set) -> jmp mt1_pj_loaded_stub ; nop (counted for the hold)"),
    (0x40042AF0, bytes.fromhex("2eae000c2f0a4ebac06a"), "4ef9", "mt1_pj_new_stub",
     "NEW sets its slot -> jmp mt1_pj_new_stub ; nop ; nop (counted for the hold)"),
)


def _member_bytes(stock: bytes, op: str, target: int) -> bytes:
    """a member edit's bytes: the jmp / jsr, then nops to the replaced instructions' length"""
    new = bytes.fromhex(op) + struct.pack(">I", target)
    return new + bytes.fromhex("4e71") * ((len(stock) - len(new)) // 2)


def extents(firmware=None) -> list[Extent]:
    return platform.extents(1) + [
        Extent(SECTION, UPLOAD_EARLY_SITE - platform.BASE, 6, "the DSP upload's early call -> nops", ID),
        Extent(SECTION, UPLOAD_LATE_SITE - platform.BASE, 6, "the decision point -> jsr mt1_hook", ID),
        Extent(SECTION, POLL_SITE - platform.BASE, 6, "the UI loop's redraw test -> jsr mt1_poll", ID),
        Extent(SECTION, SCREEN_SITE - platform.BASE, 6, "the UI loop's draw of its screen -> jsr mt1_screen", ID),
        Extent(SECTION, RX_SITE - platform.BASE, 6, "the SysEx router's lea -> jsr mt1_rx_hook", ID),
        Extent(SECTION, FG_SITE - platform.BASE, 6, "the boot task's +Drive state call -> jsr mt_fg_state", ID)] + [
        Extent(SECTION, va - platform.BASE, len(stock), what, ID) for va, stock, _o, _n, what in MEMBER_EDITS]


def ram() -> list[Extent]:
    d = SPEC["dbg"]
    ds = sorted(SPEC["secs"]["dbg"].values())
    return [Extent(RAM, MT_WIN, MT_TOP - MT_WIN, "Multitone: the window (the staged guest), the kernel and, below the "
                   "mark, its +Drive sectors (gen_multitone_code.py S1_SECS_KERNEL, 2026-12-12), the mark", ID),
            Extent(RAM, d["load"], d["end"] - d["load"], "Multitone stage 1's debug channel (csrc/multitone/s1dbg.c)", ID),
            Extent(RAM, ds[0], ds[-1] + 0x200 - ds[0], "Multitone stage 1's debug channel's +Drive sectors, at the top of "
                   "its window (gen_multitone_code.py S1_SECS_DBG, 2026-12-12)", ID)]


def word_spans() -> list[tuple[int, int, str]]:
    """For ramcheck (`not_addresses`, 2026-12-01): the kernel's and the debug channel's compiled code (after each head,
    up to its constants), read by disassembly: a word there is an address only when its instruction names it; and the
    PLAY list's small font, bitmaps"""
    d = SPEC["dbg"]
    dbg_text = min(v for k, v in d["symbols"].items() if k != "s1dbg_head" and v > d["load"])
    font_s = SPEC["symbols"]["mt1_font_s"]     # menu.c's 3 x 5 font, 64 u16 bitmaps: read as pixels, never a pointer
    sv = SPEC["sv"]                            # (2026-12-10) the services' code, after their table
    return [(SPEC["code_start"], SPEC["text_end"], "code"), (dbg_text, d["text_end"], "code"),
            (sv["code_start"], sv["text_end"], "code"), (font_s, font_s + 128, "opaque")]


def _edit(base: bytearray, va: int, stock: bytes, new: bytes, what: str) -> None:
    off = va - platform.BASE
    if bytes(base[off:off + len(stock)]) != stock:
        raise ModError(f"Multitone: {what} at 0x{va:08x} is not stock 1.12's bytes")
    base[off:off + len(new)] = new


def _need(base: bytes, va: int, want: bytes, what: str) -> None:
    off = va - platform.BASE
    if bytes(base[off:off + len(want)]) != want:
        raise ModError(f"Multitone: {what} at 0x{va:08x} is not stock 1.12's bytes")


def apply(firmware) -> Result:
    cf = firmware.container.find(SECTION)
    if cf is None:
        raise ModError("image has no MAIN OS")
    content = cf.unpack()
    base, chunks = platform.split(content)
    if chunks:
        raise ModError("Multitone stage 1 is applied alone to stock 1.12 (this MAIN OS already carries an area)")
    if len(base) != STOCK_LEN:
        raise ModError("Multitone stage 1 needs stock Digitone II 1.12 as the input image")
    base = bytearray(base)
    hook = SPEC["symbols"]["mt1_hook"]
    _edit(base, UPLOAD_EARLY_SITE, UPLOAD_EARLY_STOCK, NOPS3, "the DSP upload's early call")
    _edit(base, UPLOAD_LATE_SITE, UPLOAD_LATE_STOCK, bytes.fromhex("4eb9") + struct.pack(">I", hook),
          "the decision point's store")
    _need(base, POLL_SITE - len(POLL_BEFORE), POLL_BEFORE, "the UI loop's push of the screen")
    _need(base, POLL_SITE + len(POLL_STOCK), POLL_AFTER, "the UI loop's test of isDirty's answer")
    _edit(base, POLL_SITE, POLL_STOCK, bytes.fromhex("4eb9") + struct.pack(">I", SPEC["symbols"]["mt1_poll"]),
          "the UI loop's redraw test")
    _need(base, SCREEN_SITE - len(SCREEN_BEFORE), SCREEN_BEFORE, "the UI loop's push of the canvas and the screen")
    _need(base, SCREEN_SITE + len(SCREEN_STOCK), SCREEN_AFTER, "the UI loop's call after its draw")
    _edit(base, SCREEN_SITE, SCREEN_STOCK, bytes.fromhex("4eb9") + struct.pack(">I", SPEC["symbols"]["mt1_screen"]),
          "the UI loop's draw of its screen")
    _edit(base, RX_SITE, RX_STOCK, bytes.fromhex("4eb9") + struct.pack(">I", SPEC["symbols"]["mt1_rx_hook"]),
          "the SysEx router's lea")
    _edit(base, FG_SITE, FG_STOCK, bytes.fromhex("4eb9") + struct.pack(">I", SPEC["symbols"]["mt_fg_state"]),
          "the boot task's +Drive state call")
    for va, stock, op, sym, what in MEMBER_EDITS:
        _edit(base, va, stock, _member_bytes(stock, op, SPEC["symbols"][sym]), what)
    image = bytearray(bytes.fromhex(SPEC["code"]))
    if struct.unpack_from(">I", image, 0)[0] != MAGIC_HEAD:
        raise ModError("multitone_code.json: the kernel's head is not at its first bytes")
    sv = bytes.fromhex(SPEC["sv"]["code"])
    build = zlib.crc32(bytes(base) + bytes(image) + sv) & 0xFFFFFFFF      # (2026-12-10: the services too)
    struct.pack_into(">I", image, 4, build)                  # mt_head.build
    code = platform.area.CodeChunk(SPEC["load"], bytes(image), SPEC["bss"], SPEC["init"]).pack()
    d = SPEC["dbg"]                                         # the debug channel (s1dbg.c): its own chunk, after the kernel
    dbg = platform.area.CodeChunk(d["load"], bytes.fromhex(d["code"]), d["bss"], 0).pack()
    # (2026-12-10, 1.1) the services (csrc/mtdata/services.h) first: the loader copies the chunks in this order and
    # calls the kernel's mt_init, which may chain a guest at once (nobs2 B2), so they are in RAM before it
    svc = platform.area.CodeChunk(SPEC["sv"]["load"], sv, 0, 0).pack()
    out = platform.join(bytes(base), [(platform.area.CODE, svc), (platform.area.CODE, code), (platform.area.CODE, dbg)])
    return Result(payloads={SECTION: out},
                  extents=extents(firmware),
                  notes=[f"Multitone stage 1: kernel at 0x{SPEC['load']:08x} ({len(image):,} B), hook 0x{hook:08x}, "
                         f"poll 0x{SPEC['symbols']['mt1_poll']:08x}, menu 0x{SPEC['symbols']['mt1_menu']:08x}, "
                         f"receiver 0x{SPEC['symbols']['mt1_rx_hook']:08x}, "
                         f"debug channel 0x{d['load']:08x} ({len(d['code']) // 2:,} B), "
                         f"services 0x{SPEC['sv']['load']:08x} ({len(sv):,} B), "
                         f"build id 0x{build:08x}"])
