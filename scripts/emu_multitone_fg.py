"""Multitone stage 1's FORMAT GUARD in the emulator (csrc/multitone/fmtguard.c, fgstate.c;
docs/design/multitone/format-guard.md, section 6.2). Emulator only: nothing is flashed.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1)
    python scripts/emu_multitone_fg.py STAGE1.syx STOCK_1.12.syx --case CASE --card OUT.img --json OUT
        [--guest W.syx]     (fg_guest_w: the Wishes guest, or any guest; a stock 1.11-based one too, MT111)
        [--png OUT.png]

Each case boots STAGE1 from reset with its own card (a sparse +Drive image) and its own key script, and runs on past
the boot task's +Drive decision (stock's 0x4002ED34): the boot task either posts its job (0x4002EDA2: d4 the format,
d5 the factory content) or not (0x4002EE00). The clock, the keys and the panel UART ring at the decision point are
emu_multitone_fm.Bench's stand-ins (DMA timer 0 moves 0.25 ms at each read stage 1's code makes; the keys change at
the script's times). Stock's intro is skipped in the emulator's RAM (NOINTRO below: the emulator never ends the
intro, and the boot task starts after it). Every case checks: the guard's state (mt1_fg), stage 1's why, MT_READY and the flags word after
the boot task's check, the boot task's path, no fault (stock's reporter 0x4011ED4A), no soft reset (nothing
chained), the +Drive bytes written (nothing, but where FORMAT was answered), and every frame the guard sends: the
question (built here from the chunk's own font, fmtguard.c's layout), each countdown step, and the message it
leaves. The cases:

  fg_ok          formatted, a root without a pick: nothing asked, nothing drawn, no job
  fg_no          no header, the User's data (root, project 1): +DRIVE NOT FORMATTED / DATA FOUND ON IT; NO: MT_READY 0,
                 the boot task's state 0, no job, nothing written; run on to stock's first UI frame, no fault
  fg_timeout     no header, no key: the countdown, NO at 60 s
  fg_yes         no header, YES: the format path; stock's FORMAT (0x4012F612) and factory content (0x4012F8E8)
                 reached; Multitone's range untouched; the card as stock leaves it then boots again: nothing asked
  fg_empty       a card of zeros: IT LOOKS EMPTY; NO
  fg_held        YES held from power-on, never released: not counted; NO at 60 s (end HELD)
  fg_heldrel     YES held from power-on, released, pressed: FORMAT (the format path)
  fg_func3       formatted, flags bit 4 (FUNC + 3): FACTORY RESET ASKED; NO: bits 4 and 1 clear, MT_READY 0, no job
  fg_func3_yes   the same, YES: the format path
  fg_factory     formatted, the User's data, flags bit 1: FACTORY SOUNDS ASKED; NO: bit 1 clear, MT_READY 0, no job
  fg_factory_yes the same, YES: the factory job posted (d4 0, d5 1) and 0x4012F8E8 reached
  fg_factory_rec formatted, bank A's record with +0x14 bit 0: FACTORY SOUNDS ASKED; NO
  fg_record      formatted, bank A's record with +0x14 bit 1 (service-armed): FACTORY RESET ASKED; NO: no job
  fg_late        formatted at the decision point, sector 0 zeroed after it: nothing asked; mt_fg_state: state 1 -> 0,
                 MT_READY 0, no job
  fg_late1       formatted, flags bit 1 set after the decision point: nothing asked; mt_fg_state clears it, no job
  fg_late4       formatted, flags bit 4 set after the decision point: mt_fg_state clears it; state 2 kept, no job
  fg_noready     MT_READY 0 at the decision point, flags bit 4: nothing asked (NOREADY); bit 4 cleared, no job
  fg_readfail    stage 1's read of sector 0 fails, no header: nothing asked (READFAIL); the boot task's check keeps
                 the data (state 1 -> 0, MT_READY 0, no job)
  fg_stop        no header, STOP held: the question (after STOP's release); NO; no chain, stage 1 says fmt_no
  fg_play        no header, PLAY held: the question first; NO; the PLAY menu never opened
  fg_pick        no header, a root picking slot 1 (stock 1.12 there): asked; NO: no chain, the root unchanged
  fg_pick_yes    the same, YES: no chain, the format path
  fg_drill       formatted, STOP and NO held at power-on: FORMAT GUARD TEST; YES: acts as NO (DRILL_YES), no job
  fg_guest       stock 1.12 chained from slot 1, the guest's card without the header: the kernel's patch in the
                 guest (mt_fg_state, mt1_fg.guest 1): state 1 -> 0, MT_READY 0, no job, nothing written
  fg_guest_w     the same with --guest (a Wishes build; its slot in format v2 since stage 1 1.3.0: its container is
                 over the v1 room). MT111 (2026-12-28): any guest, a stock 1.11-based one too (stock 1.11, dn2mk2
                 1.16, RIFT 0.61): its base read from its code (P3.base_of), the hooks at that base's addresses (AT),
                 the kernel's FG patch at the same site 0x4002ED5E calling mt_fg_state with 1.11's addresses
  fg_guest_kept  --guest (any guest) on a formatted +Drive holding the User's project (MT111, 2026-12-28: the data a
                 1.12 boot left): the guest's boot task calls mt_fg_state, stock's verdict state 2 let through (nothing
                 refused, the flags word's bits 4 and 1 clear at the guest's own address), MT_READY 1, no job, no
                 format, no factory content, nothing written into stock's store, the project's header unchanged
  fg_guest_site  a v2 slot whose image has one byte changed at 0x4002ED5E (written past the receiver): stage 1
                 chains it, the kernel refuses it (MT_WHY_SITE) and stage 1 boots again (its decision point reached)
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

import drive_card                                             # noqa: E402
import emu_multitone_fm as FM                                 # noqa: E402
import emu_multitone_p1 as P1                                 # noqa: E402
import emu_multitone_p3 as P3                                 # noqa: E402
import emu_multitone_s1 as S1                                 # noqa: E402
import mt_slot                                                # noqa: E402
from emu import dspboot                                       # noqa: E402
from emulib import honest, quickboot                          # noqa: E402
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE, UcError  # noqa: E402
from unicorn.m68k_const import (UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_D4, UC_M68K_REG_D5,  # noqa: E402
                                UC_M68K_REG_PC)

SYM = S1.SYM
MT_LOAD, MT_TOP, MT_WIN, MT_MARK = S1.MT_LOAD, S1.MT_TOP, S1.MT_WIN, S1.MT_MARK
DRV_BASE, PART, DRV_END = S1.DRV_BASE, S1.PART, 0x5D8000
MT_READY, FLAGS_VA = 0x4461C68C, 0x40287A60
DRV_READ, DRV_WRITE, DRV_TRIM = 0x4012C87A, 0x4012CA60, 0x4012C792
BOOT_FMT, BOOT_JOB, BOOT_NOJOB = 0x4002ED7A, 0x4002EDA2, 0x4002EE00
STATE_RET = 0x4002ED64                            # the boot task, after its state call (d0 = the state it took)
FORMAT_FN, FACTORY_FN = 0x4012F612, 0x4012F8E8
REPORTER = 0x4011ED4A
AFTER_DECISION = 0x400CF0F8                       # where the DSP upload returns after mt1_hook
DECISION = 0x400CF0F2                             # the decision point (stage 1's and a Wishes guest's hook)
# the start-up's intro skipped in the emulator's RAM, as Wishes skips it (dnfw.waverider.coldfire NOINTRO_*; the
# design's probes did the same): the emulator never ends stock's intro animation, and the boot task, which decides
# about the +Drive, starts only after it. A test stand-in, written at the decision point (before 0x400CF11C runs)
NOINTRO_SITE, NOINTRO_STOCK, NOINTRO_NEW = 0x400CF11C, bytes.fromhex("4a8056c071004480"), bytes.fromhex(
    "70014e714e714e71")
# a guest's addresses per stock base (MT111, 2026-12-28: a 1.11-based guest booted by the kernel; measured on stock
# 1.11: the boot task's own addresses are the same in both, everything else below is its own)
AT = {0x0112: dict(ready=MT_READY, flags=FLAGS_VA, drv_read=DRV_READ, drv_write=DRV_WRITE, drv_trim=DRV_TRIM,
                   format_fn=FORMAT_FN, factory_fn=FACTORY_FN, reporter=REPORTER, decision=DECISION,
                   after=AFTER_DECISION, nointro=NOINTRO_SITE, group=S1.P_GROUP, show=S1.P_SHOW),
      0x0111: dict(ready=0x4461B68C, flags=0x40287520, drv_read=0x4012C59A, drv_write=0x4012C780,
                   drv_trim=0x4012C4B2, format_fn=0x4012F332, factory_fn=0x4012F608, reporter=0x4011EA6A,
                   decision=0x400CEF8E, after=0x400CEF94, nointro=0x400CEFB8, group=S1.PANEL_AT[0x0111][0],
                   show=S1.PANEL_AT[0x0111][1])}
PROJECT0, WS_A = 0x58000, 0x40000
USER_PROJECT = drive_card.STORE_HEADER[:4] + struct.pack(">I", 5) + b"USER PROJECT".ljust(24, b"\0")   # its header
FG_FIELDS = ["want", "answer", "end", "late", "word0", "rec", "flags_in", "data", "polls", "presses", "shows",
             "deferred", "t_open", "t_release", "t_end", "calls", "state", "guest"]
END = ["none", "yes", "no", "timeout", "held", "spin", "clean", "noready", "readfail", "bit6", "drill_yes"]
NOHDR, RESET, SERVICE, FACTORY, DRILL = 1, 2, 4, 8, 16
TICKS_MS = FM.TICKS_MS
FMT_SITE_OFF = 0x4002ED5E - 0x40000400


def no_keys() -> dict:
    return {"YES": False, "NO": False, "PLAY": False, "STOP": False}


def held(**k) -> dict:
    return {**no_keys(), **k}


def tap(key: str, at: int, hold: int = 100) -> list:
    return FM.press(key, at, hold)


# card: header (stock's store header in sector 0), data (Multitone's root + project 1's header: the User's data), pick
# (the root's pick, slot 1 holding stock 1.12), ws (bank A's working-state record with this word at +0x14), zero (a
# card of zeros). flags: bits ORed into the bootstrap's word at the entry. held / keys: the key script (ms after the
# decision point). want / end / answer: the guard's expected state; job: the boot task's path ("none", "format",
# "factory"); title / data_line: the question's two first rows (None: nothing asked).
CASES: dict[str, dict] = {
    "fg_ok": dict(card=dict(header=True, data=True), keys=[], want=0, end="clean", answer=0, job="none"),
    "fg_no": dict(card=dict(data=True), keys=tap("NO", 600), want=NOHDR, end="no", answer=2, job="none",
                  title="+DRIVE NOT FORMATTED", data_line="DATA FOUND ON IT", run_on=True),
    "fg_timeout": dict(card=dict(data=True), keys=[], want=NOHDR, end="timeout", answer=2, job="none",
                       title="+DRIVE NOT FORMATTED", data_line="DATA FOUND ON IT", wait_s=60),
    "fg_yes": dict(card=dict(data=True), keys=tap("YES", 600), want=NOHDR, end="yes", answer=1, job="format",
                   title="+DRIVE NOT FORMATTED", data_line="DATA FOUND ON IT", until="factory_fn"),
    "fg_empty": dict(card=dict(zero=True), keys=tap("NO", 600), want=NOHDR, end="no", answer=2, job="none",
                     title="+DRIVE NOT FORMATTED", data_line="IT LOOKS EMPTY"),
    "fg_held": dict(card=dict(data=True), held=held(YES=True), keys=[], want=NOHDR, end="held", answer=2, job="none",
                    title="+DRIVE NOT FORMATTED", data_line="DATA FOUND ON IT", wait_s=60, from_open=True),
    "fg_heldrel": dict(card=dict(data=True), held=held(YES=True), keys=[(300, "YES", False)] + tap("YES", 800),
                       want=NOHDR, end="yes", answer=1, job="format", title="+DRIVE NOT FORMATTED",
                       data_line="DATA FOUND ON IT"),
    "fg_func3": dict(card=dict(header=True, data=True), flags=0x10, keys=tap("NO", 600), want=RESET, end="no",
                     answer=2, job="none", title="FACTORY RESET ASKED", data_line="DATA FOUND ON IT"),
    "fg_func3_yes": dict(card=dict(header=True, data=True), flags=0x10, keys=tap("YES", 600), want=RESET, end="yes",
                         answer=1, job="format", title="FACTORY RESET ASKED", data_line="DATA FOUND ON IT"),
    "fg_factory": dict(card=dict(header=True, data=True), flags=0x02, keys=tap("NO", 600), want=FACTORY, end="no",
                       answer=2, job="none", title="FACTORY SOUNDS ASKED"),
    "fg_factory_yes": dict(card=dict(header=True, data=True), flags=0x02, keys=tap("YES", 600), want=FACTORY,
                           end="yes", answer=1, job="factory", title="FACTORY SOUNDS ASKED", until="factory_fn"),
    "fg_factory_rec": dict(card=dict(header=True, data=True, ws=0x1), keys=tap("NO", 600), want=FACTORY, end="no",
                           answer=2, job="none", title="FACTORY SOUNDS ASKED"),
    "fg_record": dict(card=dict(header=True, data=True, ws=0x2), keys=tap("NO", 600), want=SERVICE, end="no",
                      answer=2, job="none", title="FACTORY RESET ASKED", data_line="DATA FOUND ON IT"),
    "fg_late": dict(card=dict(header=True, data=True), keys=[], want=0, end="clean", answer=0, job="none",
                    late="sector0", late_state=1),
    "fg_late1": dict(card=dict(header=True, data=True), keys=[], want=0, end="clean", answer=0, job="none",
                     late="flags", late_or=0x02, late_state=2),
    "fg_late4": dict(card=dict(header=True, data=True), keys=[], want=0, end="clean", answer=0, job="none",
                     late="flags", late_or=0x10, late_state=2),
    "fg_noready": dict(card=dict(header=True, data=True), flags=0x10, keys=[], want=0, end="noready", answer=0,
                       job="none", noready=True, late_state=0),
    "fg_readfail": dict(card=dict(data=True), keys=[], want=0, end="readfail", answer=0, job="none", readfail=True,
                        late_state=1),
    "fg_stop": dict(card=dict(data=True), held=held(STOP=True), keys=[(300, "STOP", False)] + tap("NO", 600),
                    want=NOHDR, end="no", answer=2, job="none", title="+DRIVE NOT FORMATTED",
                    data_line="DATA FOUND ON IT"),
    "fg_play": dict(card=dict(data=True), held=held(PLAY=True), keys=[(300, "PLAY", False)] + tap("NO", 600),
                    want=NOHDR, end="no", answer=2, job="none", title="+DRIVE NOT FORMATTED",
                    data_line="DATA FOUND ON IT"),
    "fg_pick": dict(card=dict(data=True, pick=1), keys=tap("NO", 600), want=NOHDR, end="no", answer=2, job="none",
                    title="+DRIVE NOT FORMATTED", data_line="DATA FOUND ON IT"),
    "fg_pick_yes": dict(card=dict(data=True, pick=1), keys=tap("YES", 600), want=NOHDR, end="yes", answer=1,
                        job="format", title="+DRIVE NOT FORMATTED", data_line="DATA FOUND ON IT"),
    "fg_drill": dict(card=dict(header=True, data=True), held=held(STOP=True, NO=True),
                     keys=[(300, "STOP", False), (300, "NO", False)] + tap("YES", 800), want=DRILL, end="drill_yes",
                     answer=2, job="none", title="FORMAT GUARD TEST", data_line="DATA FOUND ON IT"),
    "fg_guest": dict(guest=True),
    "fg_guest_w": dict(guest=True, wishes=True),
    "fg_guest_kept": dict(guest=True, wishes=True, kept=True),
    "fg_guest_site": dict(guest_site=True),
}


def ws_record(word14: int) -> bytes:
    """a working-state bank's first sector stock 1.12 takes (0x400bb5e8: 'COKi', a length of at most 240 at +12, the
    sum at +4 over the words from +8), its word +0x14 set"""
    words = [0] * 62                                          # +8 .. +0x100
    words[1] = 240                                            # +12: the length
    words[3] = word14                                         # +0x14
    s = sum(w ^ (k + 1) for k, w in enumerate(words)) & 0xFFFFFFFF
    return b"COKi" + struct.pack(">I", s) + struct.pack(">62I", *words) + bytes(256)


def make_card(path: pathlib.Path, spec: dict, stock: pathlib.Path) -> dict:
    with open(path, "wb") as f:
        f.truncate(DRV_END * 512)
        if spec.get("header"):
            f.write(drive_card.STORE_HEADER)
        if spec.get("data") or spec.get("pick"):
            f.seek(DRV_BASE * 512)
            f.write(S1.root_bytes(spec.get("pick", 0)))
        if spec.get("data"):
            f.seek(PROJECT0 * 512)                                # a project in slot 1 (stock's slot 0): its header
            f.write(USER_PROJECT)
        if spec.get("pick"):
            cont = dspboot.container(str(stock))
            f.seek((DRV_BASE + PART) * 512)
            f.write(S1.slot_bytes(cont))
            f.seek((DRV_BASE + PART + 1) * 512)
            f.write(cont)
        if spec.get("ws") is not None:
            f.seek(WS_A * 512)
            f.write(ws_record(spec["ws"]))
    return {k: v for k, v in spec.items()}


# -- the screen (fmtguard.c compose/cell) -------------------------------------------------------------------------

def rows_for(want: int, data_line: str | None) -> dict[int, str]:
    if want == FACTORY:
        return {7: "FACTORY SOUNDS ASKED", 6: "YES: WRITES OVER", 5: "  PROJECT 1,", 4: "  SOUNDS A1-B171,",
                3: "  KITS A1-A14", 2: "NO: KEEP, NO +DRIVE"}
    title = "FORMAT GUARD TEST" if want & DRILL else "+DRIVE NOT FORMATTED" if want & NOHDR else "FACTORY RESET ASKED"
    r = {7: title, 6: data_line or "", 5: "YES: FORMAT IT", 2: "NO: KEEP, NO +DRIVE"}
    if want & DRILL:
        r[4] = "  (TEST: NOT DONE)"
    else:
        r[4], r[3] = "  ERASES PROJECTS,", "  SOUNDS AND KITS"
    return r


def render_q(rows: dict[int, str], secs: int, font: bytes) -> bytes:
    """the question's frame: page 7 the title from x 2 with a rule on its row 7; pages 6..0 a row each (text on rows
    1..7 of the page from x 2); page 0 the countdown"""
    FM.font_cache[0] = font
    fb = bytearray(1024)
    for x in range(128):
        fb[7 + 8 * x] = 0x80
    r = dict(rows)
    r[0] = f"NO BY ITSELF IN {secs:2d} S"
    for page, text in r.items():
        FM._text(fb, page, text, 2, 0 if page == 7 else 1)
    return bytes(fb)


# -- the runs -----------------------------------------------------------------------------------------------------

class Bench(FM.Bench):
    """emu_multitone_fm.Bench, and after the decision point (POST) the clock moves at every read, stock's too: past
    stage 1, stock's own waits on DMA timer 0 (its +Drive driver's) must see time go by, as on the unit"""

    post = False

    def on_dtcn(self, uc, access, address, size, value, data) -> None:
        if self.armed and self.post and not MT_LOAD <= uc.reg_read(UC_M68K_REG_PC) < MT_TOP:
            self.clock += FM.STEP_TICKS
            self.complete_dma(uc)
            uc.mem_write(FM.DTCN0, struct.pack(">I", self.clock & 0xFFFFFFFF))
            return
        super().on_dtcn(uc, access, address, size, value, data)


class Run:
    """one boot from reset of IMG (a stage-1 build's MAIN OS, or a guest booted by the kernel: SETUP places it)"""

    def __init__(self, syx: pathlib.Path, img: bytes, card: pathlib.Path, case: dict | None, flags: int,
                 swap=None, base: int = 0x0112, guest_img: bytes | None = None):
        self.out: dict = {"stop": None, "path": None, "job_d4d5": None, "format_fn": 0, "factory_fn": 0,
                          "writes": [], "trims": [], "decision": 0, "soft_reset": 0, "frames": [], "groups": 0,
                          "after_frame": 0, "state_seen": []}
        self.glass = bytearray(1024)
        self.restore, self.keep = quickboot._alias_ddr()
        try:
            if swap is not None and guest_img is not None:          # the kernel's handover (P3.prepare_handover)
                with swap:
                    self.m, self.st, self.start = P3.prepare_handover(syx, img, guest_img, card_image=str(card),
                                                                      coverage=False)
            elif swap is not None:
                with swap:
                    self.m, self.st, self.start = dspboot.prepare(str(syx), img, card_image=str(card), coverage=False)
            else:
                self.m, self.st, self.start = dspboot.prepare(str(syx), img, card_image=str(card), coverage=False)
        except Exception:
            self.restore()
            raise
        self.uc = self.m.uc
        self.uc.mem_write(0x40800004, struct.pack(">I", flags))   # the bootstrap's flags word at the entry's 4(sp)
        self.bench = Bench(self.uc, case, SYM)
        self.img = img
        self.base, self.at = base, AT[base]          # (the code that runs: stage 1's, or the guest's stock base)

    def ours(self, uc) -> bool:
        """the call came from stage 1's chunk (its return address there)"""
        ra = struct.unpack(">I", bytes(uc.mem_read(uc.reg_read(UC_M68K_REG_A7), 4)))[0]
        return MT_LOAD <= ra < MT_TOP

    def install(self, spec: dict) -> None:
        uc, out, at = self.uc, self.out, self.at
        until = spec.get("until")
        run_on = spec.get("run_on")

        def at_decision(u, a, s, d):                 # (stage 1, or a guest) the intro skipped (NOINTRO above)
            out["ready_at_decision"] = struct.unpack(">I", bytes(u.mem_read(at["ready"], 4)))[0]
            if bytes(u.mem_read(at["nointro"], 8)) == NOINTRO_STOCK:
                u.mem_write(at["nointro"], NOINTRO_NEW)
                u.ctl_remove_cache(at["nointro"], at["nointro"] + 8)
                out["nointro"] = out.get("nointro", 0) + 1

        def at_late(u, a, s, d):                     # mt1_late: the probes, the keys, the clock
            out["decision"] += 1
            self.bench.at_decision(u)
            if spec.get("noready"):
                u.mem_write(at["ready"], bytes(4))

        def after_decision(u, a, s, d):              # back from mt1_hook: the late changes
            if spec.get("late") == "flags":
                f = struct.unpack(">I", bytes(u.mem_read(at["flags"], 4)))[0]
                u.mem_write(at["flags"], struct.pack(">I", f | spec["late_or"]))
            elif spec.get("late") == "sector0":
                ov = self.m.esdhc.card.overlay
                for i in range(512):
                    ov[i] = 0
                out["injected"] = 512                # (the test's own change: not a write of the firmware's)
            self.bench.post = True
            out["clock"] = self.bench.clock          # (stage 1 done: the clock its last reads saw)

        def on_read(u, a, s, d):                     # fg_readfail: stage 1's read of sector 0 fails
            sp = u.reg_read(UC_M68K_REG_A7)
            ra, sector = struct.unpack(">II", bytes(u.mem_read(sp, 8)))
            if sector == 0 and MT_LOAD <= ra < MT_TOP:
                u.reg_write(UC_M68K_REG_D0, 0xFFFFFFFF)
                u.reg_write(UC_M68K_REG_A7, sp + 4)
                u.reg_write(UC_M68K_REG_PC, ra)

        def on_state(u, a, s, d):
            out["state_seen"].append(u.reg_read(UC_M68K_REG_D0) & 0xFFFFFFFF)

        def on_path(name):
            def h(u, a, s, d):
                if name == "format":                 # (then the job below, d4 1 d5 1)
                    out["path"] = "format"
                    return
                if name == "job":
                    out["job_d4d5"] = (u.reg_read(UC_M68K_REG_D4) & 0xFF, u.reg_read(UC_M68K_REG_D5) & 0xFF)
                    out["path"] = out["path"] or "job"
                else:
                    out["path"] = "nojob"
                if not run_on and until is None:
                    out["stop"] = f"the boot task's decision ({name})"
                    u.emu_stop()
            return h

        def on_fn(name):
            def h(u, a, s, d):
                out[name] += 1
                if until == name:
                    out["stop"] = f"{name} reached"
                    u.emu_stop()
            return h

        def on_io(key):
            def h(u, a, s, d):
                sp = u.reg_read(UC_M68K_REG_A7)
                out[key].append(struct.unpack(">II", bytes(u.mem_read(sp + 4, 8))))
            return h

        def on_fault(u, a, s, d):
            out["stop"] = f"FAULT (stock's reporter {at['reporter']:#x})"
            u.emu_stop()

        def on_rcr(u, acc, a, size, v, d):
            if v & 0x80:
                out["soft_reset"] += 1
                out["stop"] = "soft reset"
                u.emu_stop()

        def on_group(u, a, s, d):
            if not self.ours(u):
                return
            sp = u.reg_read(UC_M68K_REG_A7)
            col, page, ptr = struct.unpack(">III", bytes(u.mem_read(sp + 4, 12)))
            data = bytes(u.mem_read(ptr, 8))
            for k in range(8):
                if col + k < 128 and page < 8:
                    self.glass[page + 8 * (col + k)] = data[k]
            out["groups"] += 1

        def on_show(u, a, s, d):
            if self.ours(u):
                out["frames"].append((round(self.bench.ms(), 2), bytes(self.glass)))

        def on_frame(u, a, s, d):                    # stock's UI frame (panel_diff) after the boot task's decision
            if run_on and out["path"] is not None:
                out["after_frame"] += 1
                out["stop"] = "stock drew its UI after the boot task's decision"
                u.emu_stop()

        uc.hook_add(UC_HOOK_CODE, at_decision, begin=at["decision"], end=at["decision"])
        uc.hook_add(UC_HOOK_CODE, at_late, begin=SYM["mt1_late"], end=SYM["mt1_late"])
        uc.hook_add(UC_HOOK_CODE, after_decision, begin=at["after"], end=at["after"])
        if spec.get("readfail"):
            uc.hook_add(UC_HOOK_CODE, on_read, begin=at["drv_read"], end=at["drv_read"])
        uc.hook_add(UC_HOOK_CODE, on_state, begin=STATE_RET, end=STATE_RET)
        uc.hook_add(UC_HOOK_CODE, on_path("format"), begin=BOOT_FMT, end=BOOT_FMT)
        uc.hook_add(UC_HOOK_CODE, on_path("job"), begin=BOOT_JOB, end=BOOT_JOB)
        uc.hook_add(UC_HOOK_CODE, on_path("nojob"), begin=BOOT_NOJOB, end=BOOT_NOJOB)
        uc.hook_add(UC_HOOK_CODE, on_fn("format_fn"), begin=at["format_fn"], end=at["format_fn"])
        uc.hook_add(UC_HOOK_CODE, on_fn("factory_fn"), begin=at["factory_fn"], end=at["factory_fn"])
        uc.hook_add(UC_HOOK_CODE, on_io("writes"), begin=at["drv_write"], end=at["drv_write"])
        uc.hook_add(UC_HOOK_CODE, on_io("trims"), begin=at["drv_trim"], end=at["drv_trim"])
        uc.hook_add(UC_HOOK_CODE, on_fault, begin=at["reporter"], end=at["reporter"])
        uc.hook_add(UC_HOOK_MEM_WRITE, on_rcr, begin=S1.RCR, end=S1.RCR)
        uc.hook_add(UC_HOOK_CODE, on_group, begin=at["group"], end=at["group"])
        uc.hook_add(UC_HOOK_CODE, on_show, begin=at["show"], end=at["show"])
        if run_on:
            from emu import symbols
            pd = symbols.resolve(self.img).panel_diff
            uc.hook_add(UC_HOOK_CODE, on_frame, begin=pd, end=pd)
        self.bench.install(uc, bytearray(1024), at["show"])  # (its own show list unused here)

    def go(self, limit: int, chunk: int = 100_000_000) -> dict:
        """the run, CHUNK instructions at a time (a progress line each) up to LIMIT or a stop"""
        try:
            pc, ran = self.start, 0
            while ran < limit and self.out["stop"] is None:
                self.uc.emu_start(pc, 0, count=min(chunk, limit - ran))
                ran += min(chunk, limit - ran)
                pc = self.uc.reg_read(UC_M68K_REG_PC)
                if self.out["stop"] is None:
                    print(f"    {ran // 1_000_000} M: pc {pc:#x}, path {self.out['path']}, decision "
                          f"{self.out['decision']}, clock {self.bench.ms():.0f} ms", flush=True)
            self.out["ran"] = ran
            self.out["stop"] = self.out["stop"] or "instruction limit"
        except UcError as e:
            self.out["stop"] = self.out["stop"] or str(e)
        finally:
            self.restore()
        self.m.ddr_alias = self.keep
        uc = self.uc
        self.out["pc"] = hex(uc.reg_read(UC_M68K_REG_PC))
        self.out.setdefault("clock", self.bench.clock)
        v = struct.unpack(f">{len(FG_FIELDS)}I", bytes(uc.mem_read(SYM["mt1_fg"], 4 * len(FG_FIELDS))))
        fg = dict(zip(FG_FIELDS, v))
        fg["end"] = END[fg["end"]] if fg["end"] < len(END) else fg["end"]
        self.out["fg"] = fg
        why = struct.unpack(">I", bytes(uc.mem_read(SYM["mt1_state"], 4)))[0]
        self.out["why"] = S1.WHY1[why] if why < len(S1.WHY1) else why
        self.out["mt_ready"] = struct.unpack(">I", bytes(uc.mem_read(self.at["ready"], 4)))[0]
        self.out["flags"] = struct.unpack(">I", bytes(uc.mem_read(self.at["flags"], 4)))[0]
        self.out["fm_state"] = struct.unpack(">I", bytes(uc.mem_read(SYM["mt1_fm"], 4)))[0]
        self.out["kernel_why"] = P3.state(uc, SYM)["why"]
        self.out["font"] = bytes(uc.mem_read(SYM["mt1_font"], 320))
        skip = self.out.get("injected", 0)
        self.out["overlay"] = {o: b for o, b in self.m.esdhc.card.overlay.items() if o >= skip}
        self.out["models"] = honest.report(self.m, self.base)   # nobs2 B0: the pin check, the eSDHC's rules
        self.out["n"] = self.st.get("n")
        return self.out


def written_sectors(ov: dict) -> list[int]:
    return sorted({o // 512 for o in ov})


def only_self(frames: list, font: bytes) -> bool:
    """no frame, or only stage 1's own frame of a pick-0 boot (2026-11-28, emu_multitone_s1.MSG['nopick']: MULTITONE,
    its version, BOOTING, 1.12 + MULTITONE): the guard itself drew nothing"""
    own = S1.render(S1.MSG["nopick"], font)
    return all(g == own for _, g in frames)


def check_question(r: dict, spec: dict, c: dict) -> None:
    """the frames the guard sent: the question at 60, each countdown step, then the message it leaves"""
    font, frames = r["font"], r["frames"]
    want, title = spec["want"], spec.get("title")
    if title is None:
        c["nothing drawn by the guard (at most stage 1's own pick-0 frame, 2026-11-28)"] = \
            spec.get("allow_frames") or only_self(frames, font)
        return
    rows = rows_for(want, spec.get("data_line"))
    c[f"the question: {title} / {spec.get('data_line') or rows[6]}, the countdown at 60"] = \
        bool(frames) and frames[0][1] == render_q(rows, 60, font)
    q = {render_q(rows, s, font): s for s in range(0, 61)}
    ans = spec["end"]
    msg = {"yes": (["STOCK 1.12 INSTALLS", "ITS FACTORY SOUNDS"] if want == FACTORY
                   else ["STOCK 1.12 FORMATS", "THE +DRIVE NOW"]),
           "drill_yes": ["TEST: NOT FORMATTED", "+DRIVE KEPT,", "NOT MOUNTED"]}.get(ans, ["+DRIVE KEPT,", "NOT MOUNTED"])
    last = S1.render(msg, font)
    seq = [q.get(g) for _, g in frames[:-1]]
    c["every update before the answer: the question, the countdown only going down"] = \
        None not in seq and all(a >= b for a, b in zip(seq, seq[1:]))
    c[f"then the message: {' / '.join(msg)}"] = bool(frames) and frames[-1][1] == last
    if spec.get("wait_s"):
        if spec.get("from_open"):
            t0 = r["fg"]["t_open"]
        else:
            t0 = r["fg"]["t_release"]
        clock = r["clock"]                           # (DMA timer 0 wraps every 32.5 s: t_end unwrapped by the
        t_end = clock - ((clock - r["fg"]["t_end"]) & 0xFFFFFFFF)   # bench's own clock, taken just after it)
        dt = (t_end - t0) / TICKS_MS
        c[f"it waited {spec['wait_s']} s {'from the question (a key held)' if spec.get('from_open') else 'after every key was let go'} and no longer"] = \
            spec["wait_s"] * 1000 - 2 <= dt <= spec["wait_s"] * 1000 + 100     # (whole ms: within 2 ms)
        c["the countdown reached 1 before the end"] = 1 in seq


def models_ok(r: dict) -> bool:
    """nobs2 B0 (emulib/honest.py): stock's pin check passed, the +Drive was up at the decision point (MT_READY 1:
    the guard clears it later on purpose), no eSDHC rule broken"""
    m = r["models"]
    return m.get("pin_check") == 0 and r.get("ready_at_decision") == 1 and not m.get("esdhc", {}).get("n_violations", 0)


MODELS = "the board models: stock's pin check passed, MT_READY 1 at the decision point, no eSDHC rule broken"


def check_case(name: str, spec: dict, r: dict) -> dict:
    c: dict = {MODELS: models_ok(r)}
    fg = r["fg"]
    c["no fault"] = "FAULT" not in (r["stop"] or "")
    c["nothing chained (no soft reset)"] = r["soft_reset"] == 0
    c[f"the guard: want {spec['want']}, end {spec['end']}, answer {spec['answer']}"] = \
        (fg["want"], fg["end"], fg["answer"]) == (spec["want"], spec["end"], spec["answer"])
    asked = spec.get("title") is not None
    if asked:
        c[f"stage 1 says {'fmt_yes' if spec['answer'] == 1 else 'fmt_no'}"] = \
            r["why"] == ("fmt_yes" if spec["answer"] == 1 else "fmt_no")
    check_question(r, spec, c)
    job = spec["job"]
    if job == "none":
        c["the boot task posts no job (0x4002EE00): no format, no factory content"] = \
            r["path"] == "nojob" and r["format_fn"] == 0 and r["factory_fn"] == 0
        c["nothing written to the +Drive, no write or TRIM call made"] = \
            not r["overlay"] and not r["writes"] and not r["trims"]
    elif job == "format":
        c["the boot task takes the format path (0x4002ED7A)"] = r["path"] in ("format", "job") and \
            (r["job_d4d5"] in (None, (1, 1)))
    elif job == "factory":
        c["the boot task posts the factory content alone (d4 0, d5 1)"] = r["job_d4d5"] == (0, 1)
    if spec["answer"] == 2:
        c["NO: MT_READY 0, flags bits 4 and 1 clear"] = r["mt_ready"] == 0 and not r["flags"] & 0x12
    if spec.get("late_state") is not None:
        c[f"the boot task's check saw state {spec['late_state']}, refused (mt1_fg.late set) and cleared bits 4, 1"] = \
            fg["state"] == spec["late_state"] and fg["late"] >> 31 == 1 and not r["flags"] & 0x12
        if spec["late_state"] == 1:
            c["state 1 without a YES: MT_READY 0, the boot task took 0"] = r["mt_ready"] == 0 and \
                r["state_seen"][:1] == [0]
        if spec["late_state"] == 2:
            c["state 2 kept: the +Drive stays mounted (MT_READY 1)"] = r["mt_ready"] == 1 and r["state_seen"][:1] == [2]
    if name == "fg_ok":
        c["the boot task's check let state 2 through (nothing refused)"] = fg["late"] == 0 and fg["state"] == 2
    if name in ("fg_stop", "fg_play", "fg_pick", "fg_pick_yes"):
        c["the PLAY menu never opened (mt1_fm.state 0)"] = r["fm_state"] == 0
    if spec.get("run_on"):
        c["stock went on to its UI (a panel frame after the boot task's decision)"] = r["after_frame"] >= 1
    if job == "format" and spec.get("until") == "factory_fn":
        mt = [s for s in written_sectors(r["overlay"]) if DRV_BASE <= s < DRV_END]
        c["stock's FORMAT (0x4012F612), then its factory content (0x4012F8E8) reached"] = \
            r["format_fn"] >= 1 and r["factory_fn"] >= 1
        c["Multitone's range untouched (no write there)"] = not mt and not [
            w for w in r["writes"] if DRV_BASE <= w[0] < DRV_END]
        c["sector 0 now starts with stock's store magic 0xBEEFBACE (what MmcFs 0x4012D484 tests)"] = \
            bytes(r["overlay"].get(i, 0) for i in range(4)) == drive_card.STORE_HEADER[:4]
    if job == "factory" and spec.get("until") == "factory_fn":
        c["stock's factory content (0x4012F8E8) reached, no FORMAT"] = r["factory_fn"] >= 1 and r["format_fn"] == 0
    return c


def apply_overlay(src: pathlib.Path, ov: dict, dst: pathlib.Path) -> None:
    """SRC (a sparse card) copied to DST as a sparse file (only its non-zero MiB written), then the run's writes OV
    (byte offset -> value) on it: the next boot's card (S1.card_with copies every byte of a 3 GB image)"""
    step = 1 << 20
    zero = bytes(step)
    size = src.stat().st_size
    with open(src, "rb") as f, open(dst, "wb") as g:
        g.truncate(size)
        for at in range(0, size, step):
            b = f.read(step)
            if b != zero[:len(b)]:
                g.seek(at)
                g.write(b)
        for off in sorted(ov):
            g.seek(off)
            g.write(bytes([ov[off]]))


def run_case(a, name: str) -> dict:
    spec = CASES[name]
    out: dict = {"case": name}
    out["card"] = make_card(a.card, spec["card"], a.stock)
    bench = {"release": None, "held": spec.get("held", no_keys()), "keys": spec.get("keys", [])}
    run = Run(a.stage1, P1.sections(a.stage1)[1], a.card, bench, P3.FLAGS | spec.get("flags", 0))
    run.install(spec)
    r = run.go(a.limit)
    out["run"] = {k: v for k, v in r.items() if k not in ("frames", "font", "overlay")}
    out["run"]["written_sectors"] = written_sectors(r["overlay"])[:64]
    out["run"]["sector0"] = bytes(r["overlay"].get(i, 0) for i in range(16)).hex()
    out["run"]["trims"] = len(r["trims"])
    out["run"]["frames"] = [(t, None) for t, _ in r["frames"]]
    out["checks"] = check_case(name, spec, r)
    if a.png is not None and r["frames"]:
        from emu import panel
        panel.write_png(r["frames"][0][1], str(a.png))
        panel.write_png(r["frames"][-1][1], str(a.png.with_name(a.png.stem + "_end.png")))
    if name == "fg_yes":                            # the next power-on, the card as stock left it: nothing asked
        card2 = a.card.with_name(a.card.stem + "_run2" + a.card.suffix)
        apply_overlay(a.card, r["overlay"], card2)
        run2 = Run(a.stage1, P1.sections(a.stage1)[1], card2, {"release": None, "held": no_keys(), "keys": []},
                   P3.FLAGS)
        run2.install({"until": None})
        r2 = run2.go(a.limit)
        card2.unlink(missing_ok=True)
        out["run2"] = {"fg": r2["fg"], "path": r2["path"], "stop": r2["stop"]}
        out["checks"]["the next power-on (the card stock formatted): nothing asked, no job"] = \
            r2["fg"]["end"] == "clean" and r2["fg"]["want"] == 0 and r2["path"] == "nojob" and \
            only_self(r2["frames"], r2["font"])
    return out


def guest_boot(a, stage1: pathlib.Path, guest: pathlib.Path, card: pathlib.Path, r1: dict, spec: dict) -> dict:
    """the boot after our soft reset: STAGE1's loader and the kernel's init over run 1's window and mark; the
    kernel boots GUEST (or refuses it); run to the guest's boot-task decision, or stage 1's decision point"""
    s1_img = P1.sections(stage1)[1]
    g_img = P3.guest_parts(guest)[0]
    base = P3.base_of(g_img) if not spec.get("guest_site") else 0x0112
    run = Run(stage1, s1_img, card, None, P3.FLAGS, swap=P3._Swap(P3.flash_of(stage1, False), SYM["mt_tramp"]),
              base=base, guest_img=g_img if not spec.get("guest_site") else None)
    uc = run.uc
    uc.mem_write(MT_WIN, r1["window"])
    uc.mem_write(MT_MARK, r1["mark"])
    uc.mem_write(S1.PROG_AT, r1["prog"])
    stop_at_s1 = {"on": spec.get("guest_site", False)}

    def at_late(u, a_, s, d):                        # stage 1's own decision point: the kernel did not boot a guest
        run.out["decision"] += 1
        if stop_at_s1["on"]:
            run.out["stop"] = "stage 1's decision point (the host booted)"
            u.emu_stop()
    run.install({"run_on": False})
    uc.hook_add(UC_HOOK_CODE, at_late, begin=SYM["mt1_late"], end=SYM["mt1_late"])
    return run.go(a.limit)


def run_guest(a, name: str) -> dict:
    spec = CASES[name]
    guest = a.guest if spec.get("wishes") else a.stock
    if spec.get("wishes") and guest is None:
        raise SystemExit(f"{name} needs --guest W.syx")
    out: dict = {"case": name, "guest": str(guest)}
    if spec.get("guest_site"):
        cont = dspboot.container(str(guest))
        s2 = mt_slot.slot_v2(cont)
        pay = bytearray(s2.payload)
        pay[FMT_SITE_OFF + 1] ^= 0x01                         # jsr 0x4012D484 -> another opcode word
        img_crc = zlib.crc32(bytes(pay[:s2.img_len]))
        bad = mt_slot.Slot2(s2.img_len, img_crc, s2.ranges, bytes(pay))
        with open(a.card, "wb") as f:
            f.truncate((DRV_BASE + 2 * PART) * 512)
            f.write(drive_card.STORE_HEADER)
            f.seek(DRV_BASE * 512)
            f.write(S1.root_bytes(1))
            f.seek((DRV_BASE + PART) * 512)
            f.write(bad.header(b"bad site"))
            f.seek((DRV_BASE + PART + 1) * 512)
            f.write(bad.payload)
        out["card"] = {"fmt": 2, "changed": hex(0x4002ED5E + 1)}
    else:   # (stage 1 1.3.0: a Wishes guest's container is over the v1 room: format v2, as the kit installs it)
        out["card"] = S1.make_card(a.card, guest, "chain2" if spec.get("wishes") else "chain")
        if spec.get("kept"):                                  # the User's project in slot 1 (stock's slot 0)
            with open(a.card, "r+b") as f:
                f.seek(PROJECT0 * 512)
                f.write(USER_PROJECT)
    r1 = S1.run1(a.stage1, a.card, 1_000_000_000, 0)
    c: dict = {"run 1: stage 1 chained slot 1 (our soft reset)": r1["stop"] == "soft reset"
               and r1["state"]["why"] == "chained"}
    card2 = a.card.with_name(a.card.stem + "_run2" + a.card.suffix)
    ov = dict(r1["overlay"])
    if not spec.get("guest_site") and not spec.get("kept"):
        ov.update({i: 0 for i in range(512)})              # the guest's mount finds no header (sector 0 changed)
    apply_overlay(a.card, ov, card2)
    r2 = guest_boot(a, a.stage1, guest, card2, r1, spec)
    card2.unlink(missing_ok=True)
    fg = r2["fg"]
    out["run2"] = {k: v for k, v in r2.items() if k not in ("frames", "font", "overlay")}
    c["run 1: " + MODELS] = honest.storage_ok(r1["models"])
    c["the boot after the reset: " + MODELS] = models_ok(r2)
    if spec.get("guest_site"):
        c["the kernel refused the guest (MT_WHY_SITE): the host, stage 1, booted to its decision point"] = \
            r2["kernel_why"] == "site" and r2["decision"] >= 1
        c["no fault"] = "FAULT" not in (r2["stop"] or "")
    elif spec.get("kept"):
        c["the kernel booted the guest"] = r2["kernel_why"] == "booted"
        c["the guest's boot task called mt_fg_state (the kernel's patch): mt1_fg.guest 1, no answer"] = \
            fg["guest"] == 1 and fg["calls"] >= 1 and fg["answer"] == 0
        c["stock's verdict state 2 let through (nothing refused), flags bits 4 and 1 clear"] = \
            fg["state"] == 2 and fg["late"] == 0 and not r2["flags"] & 0x12
        c["the +Drive stays mounted: MT_READY 1, the boot task took 2, no job, no format, no factory content"] = \
            r2["mt_ready"] == 1 and r2["state_seen"][:1] == [2] and r2["path"] == "nojob" \
            and r2["format_fn"] == 0 and r2["factory_fn"] == 0
        store = [w for w in r2["writes"] if w[0] < DRV_BASE]
        c["nothing written into stock's store (below Multitone's range) by the guest, no TRIM call"] = \
            not store and not [o for o in r2["overlay"] if o < DRV_BASE * 512] and not r2["trims"]
        out["guest_writes"] = sorted({w[0] for w in r2["writes"]})[:16]
        c["the User's project header unchanged"] = all(
            r2["overlay"].get(PROJECT0 * 512 + i, b) == b for i, b in enumerate(USER_PROJECT))
        c["no fault, no soft reset in the guest's boot"] = "FAULT" not in (r2["stop"] or "") and r2["soft_reset"] == 0
    else:
        c["the kernel booted the guest"] = r2["kernel_why"] == "booted"
        c["the guest's boot task called mt_fg_state (the kernel's patch): mt1_fg.guest 1, no answer"] = \
            fg["guest"] == 1 and fg["calls"] >= 1 and fg["answer"] == 0
        c["state 1 refused: MT_READY 0, the boot task took 0, no job"] = \
            fg["state"] == 1 and fg["late"] >> 31 == 1 and r2["mt_ready"] == 0 and r2["state_seen"][:1] == [0] \
            and r2["path"] == "nojob" and r2["format_fn"] == 0
        store = [w for w in r2["writes"] if w[0] < DRV_BASE]
        c["nothing written into stock's store (below Multitone's range) by the guest, no TRIM call"] = \
            not store and not [o for o in r2["overlay"] if o < DRV_BASE * 512] and not r2["trims"]
        out["guest_writes"] = sorted({w[0] for w in r2["writes"]})[:16]    # (a Wishes guest's own area above it)
        c["no fault, no soft reset in the guest's boot"] = "FAULT" not in (r2["stop"] or "") and r2["soft_reset"] == 0
    out["checks"] = c
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("stock", type=pathlib.Path)
    ap.add_argument("--case", required=True, choices=tuple(CASES))
    ap.add_argument("--card", type=pathlib.Path, required=True)
    ap.add_argument("--guest", type=pathlib.Path)
    ap.add_argument("--limit", type=int, default=2_500_000_000)
    ap.add_argument("--json", type=pathlib.Path, required=True)
    ap.add_argument("--png", type=pathlib.Path)
    a = ap.parse_args()
    spec = CASES[a.case]
    out = run_guest(a, a.case) if spec.get("guest") or spec.get("guest_site") else run_case(a, a.case)
    a.card.unlink(missing_ok=True)
    print(f"{a.case}: {json.dumps(out.get('run', out.get('run2', {})), default=str)[:900]}", flush=True)
    for k, v in out["checks"].items():
        print(f"  {'PASS' if v else 'FAIL'} {k}", flush=True)
    ok = all(out["checks"].values())
    out["pass"] = ok
    a.json.write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
