"""Multitone stage 1's EARLY decision in the emulator (nobs2 stage B2; docs/design/multitone/nobs2.md section 9;
csrc/multitone/s1early.c). Emulator only. In the dn2mk2-bench container (DNFW_DDR_ALIAS=1):

    python scripts/emu_multitone_early.py STAGE1.syx GUEST.syx --case stock|jump|jump2|reset|menu --card OUT.img
        --json OUT [--limit N]

Every boot is stage 1 from its entry with the honest board models (emulib/honest.py: the pin loop, the eSDHC's card
states and polled data) and, while the early decision runs (from mt1_early's entry to its return, its jump into the
guest or its soft reset), the panel controller's side of UART8 (Panel below): it answers the bootstrap's request `60 01`
with one tag-2 report per channel 0..6 (the keys the case holds at power-on), and after `60 00` (the menu's mode) sends
the case's key changes as they happen; every byte stage 1 sends is parsed into the glass (groups `0x10|page`, column, 8
bytes; shows `0xB8`). DMA timer 0 moves by 0.25 ms at each read the kernel's code makes (the emulator runs no timer).
Outside the early decision the machine is as the other stage-1 harnesses have it (digikit's UART8, the timer still),
and the timer and UART8's data register are put back to their values at mt1_early's entry, so stock's own start-up
reads what it reads without the early decision.

Checked on every early decision (the closed write set, nobs2.md 2.6, and option D):
  - no call into stock's code (its block driver read/write/TRIM, its panel sender, show, ring) while it runs;
  - every MMIO write it makes is in the drivers' declared set (the eSDHC, PPM gate 51, the shared bus' pin fields
    0xEC09404E/50/51/54, port E's direction/output/set/clear, UART8's UTB and UCR);
  - every eSDHC command is of the read-only set (CMD0 1 2 3 7 8 9 10 13 16 18; CMD6 only HS_TIMING/BUS_WIDTH), the
    eSDHC model saw no rule broken, nothing is written to the card;
  - at its end: the card IDLE and the clock gate off (when it started the card), the pin and port bytes as at its
    entry, the code's own record (mt1_early: park 0, e_check's mask 0, UART8 drained).

Cases:
  stock   four boots: nopick (the root's pick 0: decided early, stage 1's own frame drawn by the early panel driver,
          replayed late into stock's BACK; stock's start-up from mt1_early's return to the decision point equal, block
          for block and MMIO write for MMIO write, to the same boot with the early decision skipped), noroot (decided
          early, nothing drawn), stop (STOP held: deferred before the +Drive is touched; the late hook's RECOVERY MODE
          as before), nommc (the card never ready in CMD1 while the early decision runs: deferred, the late hook chains
          as before, through stock's driver and our soft reset); stock goes on with its pin check 0 and MT_READY 1
  jump    stock 1.12 in a v1 slot, the root's MT1_ROOT_NOBS set: chained without the reset; the glass cleared before
          the jump; the guest equal to its direct boot on the same card (main and decision point: instructions and
          block order); its own pin check 0 and MT_READY 1; the root's new value in the guest's kernel (option D:
          pick, pending 1, tries 1, last why chained), nothing written by stage 1 (stock 1.12 on this card writes its
          own new data first and reaches its boot task only past the budget: see the note above case_jump)
  jump2   GUEST (the gate's Wishes build) in a v2 slot: the same, run on to the guest's boot task, where the guest
          writes the root through stock's driver (option D), once
  reset   GUEST in a v2 slot (v1 until stage 1 1.2.x), the root without the bit: the early decision's soft reset (the card untouched, the mark,
          the stamps); run 2 boots the guest from the window (equal to its direct boot at main and the decision point);
          run 3, the same boot on to the guest's boot task: the root written by the guest
  menu    three boots, PLAY held (the fast menu at the early decision point; scripts/emu_multitone_fm.py's cases and
          glass model): fm_pick (a firmware picked: our soft reset, the root's value in the mark, nothing written),
          fm_stock (1.12 + MULTITONE: decided early, pick 0 written LATE through stock's driver, the frame replayed),
          fm_no (NO: nothing written, the glass cleared)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import struct
import sys
import zlib
from collections import deque

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import drive_card
import emu_multitone_fm as FM
import emu_multitone_nobs as NB
import emu_multitone_p1 as P1
import emu_multitone_p3 as P3
import emu_multitone_s1 as S1
import mt_label
from emu import dspboot                                        
from emulib import honest, quickboot                           
from unicorn import UC_HOOK_BLOCK, UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UcError  
from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_PC 

SYM = S1.SYM
KLO, KHI = 0x47F00000, 0x47F10000
MT_WIN, MT_WIN_END, MT_MARK = 0x47800000, 0x47F00000, 0x47F0FF00
DRV_BASE, PART = 0x4D8000, 0x4000
USR, UCR, UDATA = 0xEC070004, 0xEC070008, 0xEC07000C
DTCN0 = 0xFC07000C
STEP = 33_000                                          # 0.25 ms of DMA timer 0 (132 MHz) a read by the kernel
BYTE_TICKS = 8_448                                     # 64 us a byte on UART8
RCR, ENTRY, UPLOADER = 0xEC090000, 0x400004E8, 0x400CF4B0
FIFO = 4
DECLARED = ((0xFC0CC000, 0xFC0CC0FF), (0xFC04002C, 0xFC04002D), (0xEC09404E, 0xEC09404E), (0xEC094050, 0xEC094051),
            (0xEC094054, 0xEC094054), (0xEC094004, 0xEC094004), (0xEC094010, 0xEC094010), (0xEC09401C, 0xEC09401C),
            (0xEC094028, 0xEC094028), (UCR, UCR), (UDATA, UDATA))
PINS = {"par4d": 0xEC09404D, "par4e": 0xEC09404E, "par4f": 0xEC09404F, "par50": 0xEC094050, "par51": 0xEC094051,
        "par54": 0xEC094054, "pddr_c": 0xEC09400E, "pddr_d": 0xEC09400F, "podr_d": 0xEC094003, "pddr_e": 0xEC094010,
        "podr_e": 0xEC094004}
READ_ONLY, SWITCH = {0, 1, 2, 3, 7, 8, 9, 10, 13, 16, 18}, {0x03B90100, 0x03B70100}
STOCK_CALLS = {0x4012C87A: "stock read", 0x4012CA60: "stock write", 0x4012C792: "stock TRIM",
               0x40131F04: "stock group", 0x40131EEC: "stock show", 0x4000220C: "stock ring send",
               0x400023DA: "stock byte send"}
EV = ["not_run", "defer", "stock", "reset", "jump"]
ED = [None, "keys", "stop", "mmc", "drive", "read", "erase", "guard", "check"]
EARLY_FIELDS = ["verdict", "why", "keys1", "keys2", "mmc", "park", "diff", "drained", "root_word", "io_err", "drew",
                "fg_end", "t_entry", "t_keys", "t_mmc", "t_exit"]
KEYBITS = {"YES": (1, 0x02), "UP": (1, 0x04), "NO": (1, 0x08), "DOWN": (1, 0x20), "PLAY": (2, 0x08), "STOP": (2, 0x10)}
NOBS = 0x1
TOTAL = 1_200_000_000
STATE_LIMIT = 2_500_000_000                            # a guest's instructions to its boot task's state call at most
SUBS: set | None = None                                # --sub (debugging only: a gate run takes every part)
TRACE = 3_000_000                                      # blocks / MMIO writes kept after mt1_early's return
PROGRESS = int(os.environ.get("EARLY_PROGRESS", "0"))     # print the PC every N instructions (debugging)


def u32(uc, a: int) -> int:
    return struct.unpack(">I", bytes(uc.mem_read(a, 4)))[0]


def root_img(pick: int, pending: int, tries: int, why: int, spare: int) -> bytes:
    body = struct.pack(">7I", 0x4D54524F, 1, pick, pending, tries, why, spare)
    return body + struct.pack(">I", zlib.crc32(body))


class Panel:
    """the panel controller's side of UART8 while ACTIVE (see the module's text)"""

    def __init__(self, m, held: dict[int, int], script: list[tuple[int, int, int]], held_later: dict | None = None):
        self.m, self.uc = m, m.uc
        self.held = {ch: held.get(ch, 0) for ch in range(7)}
        self.held_later = held_later                   # the keys held at a later `60 01` (None: as at power-on)
        self.asks = 0
        self.base: int | None = None                   # the first ask after the menu's first frame (see _mode)
        self.base_held = dict(self.held)               # the keys held as the menu opens (the second `60 01`)
        self.script = script                           # (ms after the menu opens, channel, mask)
        self.active = False
        self.wire: deque = deque()
        self.fifo: deque = deque()
        self.free_at = 0
        self.later: list[tuple[int, bytes]] = []       # (the clock, bytes): the unasked stream, put on the wire in time
        self.lost = 0
        self.lost_at: list[tuple[int, int]] = []      # (the clock read, the byte's own arrival): where a byte was lost
        self.last = 0
        self.pend: list | None = None
        self.glass = bytearray(1024)
        self.shows: list[bytes] = []
        self.groups = 0
        self.cmds: list[tuple[int, int]] = []          # (mode byte, the clock)
        self.unknown: list[int] = []
        self.sent = bytearray()

    def now(self) -> int:
        return u32(self.uc, DTCN0)

    def feed(self, at: int, data: bytes) -> None:
        t = max(at, self.free_at)
        for b in data:
            t += BYTE_TICKS
            self.wire.append((t, b))
        self.free_at = t

    def _arrive(self) -> None:
        now = self.now()
        while self.later and self.later[0][0] <= now:   # the unasked stream goes on the wire when it is sent, so it
            at, data = self.later.pop(0)                 # never holds back an answer queued meanwhile
            self.feed(at, data)
        while self.wire and self.wire[0][0] <= now:
            at_wire, b = self.wire.popleft()
            if len(self.fifo) >= FIFO:
                self.lost += 1
                self.lost_at.append((now, at_wire))
            else:
                self.fifo.append(b)

    def _mode(self, b: int) -> None:
        now = self.now()
        self.cmds.append((b, now))
        if b == 0x01:                                  # the report: every channel's mask
            self.asks += 1
            if self.asks == 2:                         # the menu opens (it then reads the card and draws the list)
                if self.held_later is not None:
                    self.held = {ch: self.held_later.get(ch, 0) for ch in range(7)}
                self.base_held = dict(self.held)
            elif self.asks > 2 and self.base is None and self.shows:
                self.base = now                        # the first ask once the list is on the glass: the case's
                                                       # key timeline starts here (a person presses what they see)
            if self.asks > 2 and self.base is not None:   # the menu's ask every MT1_EARLY_ASK_MS: the keys held now
                self.held = self._held_at((now - self.base) // 132_000)
            self.feed(now + 132_000, b"".join(bytes([0x20 | ch, self.held[ch]]) for ch in range(7)))
        elif b == 0x00:                                # changes from now: the case's script (the old menu; see the check)
            self._stream(now)                          # the unasked stream: read on the DN2 in this mode only (below)
            for ms, ch, mask in sorted(self.script, key=lambda e: e[0]):   # ch >= 0x10: a raw header (any tag)
                self.feed(now + ms * 132_000, bytes([0x20 | ch if ch < 0x10 else ch, mask]))
            self.script = []

    def _stream(self, now: int) -> None:
        """the reports the panel sends unasked (raw headers, ch >= 0x10: the DN2's channel 8..10 stream), from NOW"""
        self.later = sorted((now + ms * 132_000, bytes([ch, mask])) for ms, ch, mask in self.script if ch >= 0x10)

    def _held_at(self, ms: int) -> dict[int, int]:
        """every channel's mask MS after the menu opened: the case's last key event per channel by then"""
        held = dict(self.base_held)
        for t, ch, mask in sorted((e for e in self.script if e[1] < 0x10), key=lambda e: e[0]):
            if t <= ms:
                held[ch] = mask
        return held

    def _byte(self, b: int) -> None:
        self.sent.append(b)
        p = self.pend
        if p is not None and p[0] == "mode":
            self.pend = None
            self._mode(b)
        elif p is not None:                            # a group: [page, column or None, bytes]
            if p[1] is None:
                p[1] = b
            else:
                p[2].append(b)
                if len(p[2]) == 8:
                    for k in range(8):
                        if p[1] + k < 128:
                            self.glass[p[0] + 8 * (p[1] + k)] = p[2][k]
                    self.groups += 1
                    self.pend = None
        elif b == 0x60:
            self.pend = ["mode"]
        elif b & 0xF8 == 0x10:
            self.pend = [b & 7, None, []]
        elif b == 0xB8:
            self.shows.append(bytes(self.glass))
        else:
            self.unknown.append(b)

    def install(self) -> None:
        uc, mmio = self.uc, getattr(self.m, "mmio", None)

        def on_tx(u, acc, a, size, v, d):
            if self.active:
                self._byte(v & 0xFF)

        def on_usr(u, acc, a, size, v, d):
            if not self.active:
                return
            self._arrive()
            val = (u.mem_read(USR, 1)[0] & ~0x13) | (0x01 if self.fifo else 0) | (0x02 if len(self.fifo) >= FIFO else 0)
            if mmio is not None and USR in mmio:
                mmio[USR] = val << 24 | (mmio[USR] & 0xFFFFFF)
            u.mem_write(USR, bytes([val]))

        def on_rx(u, acc, a, size, v, d):
            if not self.active:
                return
            self._arrive()
            if self.fifo:
                self.last = self.fifo.popleft()
            u.mem_write(UDATA, bytes([self.last]))

        uc.hook_add(UC_HOOK_MEM_WRITE, on_tx, begin=UDATA, end=UDATA)
        uc.hook_add(UC_HOOK_MEM_READ, on_usr, begin=USR, end=USR)
        uc.hook_add(UC_HOOK_MEM_READ, on_rx, begin=UDATA, end=UDATA)

    def summary(self) -> dict:
        return {"sent": len(self.sent), "groups": self.groups, "shows": len(self.shows), "cmds": self.cmds,
                "unknown": bytes(self.unknown[:32]).hex(), "lost": self.lost, "lost_at": self.lost_at[:40], "left_on_wire": len(self.wire)}


# the early path's own arrow cases (the User, 2026-11-29: the arrows did nothing in the early menu on the DN2; rows since
# 2026-12-02: 0 is 1.12 + MULTITONE, then the firmwares). They
# live here, not in emu_multitone_fm.CASES: the late harness debounces stock's key state, these are the panel's reports.
#   e_arrows  UP and DOWN taps over 12 slots, the list scrolled both ways (as fm_move), then NO
#   e_taps    quick taps of 50 ms after EARLY_PACE (the shortest the early menu sees for sure: it asks the panel every 20 ms and a
#             level counts once stable 20 ms; taps of 4-6 ms are not seen since 6abc4b47, by design), then NO
#   e_repeat  DOWN held to the last row, then UP held to the first (1.2.1: a held arrow repeats), each held on past the end
#             (the repeats' count there is not checked: a redraw takes longer than their 67 ms), then NO
#   e_rel     PLAY let go before the menu opens (the menu's own `60 01` sees it), DOWN, UP, UP, then NO
#   e_noise   the DN2's stream (2026-11-29 read, in the `60 00` mode: 159 tag-3 reports, header 0x38 = channel 8): the model
#             sends it only after a `60 00`. In the `60 01` mode the menu uses since 6abc4b47 the User turned encoders
#             while pressing DOWN/UP in the early list on the DN2 (2026-11-30): the arrows moved one row a press. So the
#             case checks the menu never asks for that mode. The stream: every 25 ms, until NO, an encoder
#             report of channel 8 and tag-2 reports of channels 9 and 10 (laid over channels 1 and 2, the arrows and
#             PLAY, by the old `& 7`) while PLAY is let go and DOWN, UP, UP, NO are pressed
NOISE = [(ms, h, d) for ms in range(10, 1150, 25) for h, d in ((0x38, 0x01), (0x29, 0x00), (0x2A, 0x08))]
E_CASES = {
    "e_arrows": {"slots": list(range(1, 13)), "pick": 3, "end": "no",
                 "keys": FM.presses(["DOWN"] * 6 + ["UP"] * 9 + ["NO"], 600, every=400)},   # a scroll redraws ~660 ms
    "e_taps": {"slots": [1, 2, 5], "pick": 2, "end": "no", "keys": [(600, "UP", True), (625, "UP", False), (800, "UP", True), (825, "UP", False),
                        (1000, "DOWN", True), (1025, "DOWN", False)] + FM.press("NO", 1300)},
    "e_repeat": {"slots": list(range(1, 9)), "pick": 3, "end": "no",
                 "keys": FM.press("DOWN", 600, 3000) + FM.press("UP", 4000, 3500) + FM.press("NO", 7900)},
    "e_rel": {"slots": [1, 2, 5], "pick": 2, "end": "no", "release": None, "held_later": {}, "keys": FM.presses(["DOWN", "UP", "UP", "NO"], 300)},
    "e_noise": {"slots": [1, 2, 5], "pick": 2, "end": "no", "keys": FM.presses(["DOWN", "UP", "UP", "NO"], 600), "noise": NOISE},
}
FM.CASES.update(E_CASES)


def menu_model(case: str) -> list[tuple[int, int, int]]:
    """the (cursor, top, note row) states the early menu draws: FM's model, the key times scaled by EARLY_PACE"""
    return FM.model(case, EARLY_PACE)


# The early menu reads the keys' LEVEL (`60 01` every MT1_EARLY_ASK_MS) and reads nothing while it redraws: about 260 ms
# a move in the emulator (2026-11-30; the DN2's time is not measured). FM's pace (a press every 200 ms, held 100 ms) was
# made for the late menu, which queues stock's key events: here it would put presses inside redraws. So the early cases
# run at twice that pace (every 400 ms, held 200 ms); the times in E_CASES and NOISE are scaled the same.
EARLY_PACE = 2


def keys_script(case: str) -> list[tuple[int, int, int]]:
    """an FM case's key events (PLAY's release at FM.RELEASE, then its presses) as panel reports, ms after `60 00`"""
    c = FM.CASES[case]
    state = {1: 0, 2: KEYBITS["PLAY"][1]}
    ev = sorted(([(c.get("release", FM.RELEASE), "PLAY", False)] if c.get("release", FM.RELEASE) is not None
                 else []) + c["keys"], key=lambda e: e[0])
    out = []
    for t, key, down in ev:
        ch, bit = KEYBITS[key]
        state[ch] = state[ch] | bit if down else state[ch] & ~bit
        out.append((t, ch, state[ch]))
    return sorted(((t * EARLY_PACE, ch, m) for t, ch, m in out + list(c.get("noise", []))), key=lambda e: e[0])


def boot(s1: pathlib.Path, card: pathlib.Path, held: dict[int, int], script=(), stop_at: str = "upload",
         guest: pathlib.Path | None = None, limit: int = 150_000_000, bypass: bool = False, nommc: bool = False,
         total: int | None = None, until_state: bool = False, window: bytes = b"", mark: bytes = b"",
         prog: bytes = b"", held_later: dict | None = None) -> dict:
    """one boot of stage 1 from its entry (see the module's text). STOP_AT: 'upload' (stock's DSP upload: stock goes on),
    'reset' (our soft reset), 'guest' (the jump: GUEST recorded from its first instruction for LIMIT instructions, as
    scripts/emu_multitone_s1.py run 2 records it). BYPASS: mt1_early returns at once (the reference boot). NOMMC: the
    card answers CMD1 busy while the early decision runs"""
    total = total or TOTAL
    img = P1.sections(s1)[1]
    out = {"stop": None, "phase": "host", "early_writes": [], "stock_calls": [], "end": None, "at_entry": {},
           "at_end": {}, "vectors": []}
    rec = {"blocks": hashlib.sha256(), "mmio": hashlib.sha256(), "mmio_n": 0, "sharc": bytearray(), "nor": [],
           "requests": [], "checkpoints": {}}
    after = {"blocks": hashlib.sha256(), "mmio": hashlib.sha256(), "n": 0, "on": False,   # mt1_early's return on
             "trace": [], "mtrace": []}
    on, pre = [False], [0]
    holder: dict = {}

    def gn() -> int:
        return holder["st"]["n"] - pre[0]

    def extra(uc, a, size, st):
        if PROGRESS and st["n"] % PROGRESS == 0:
            print(f"    .. n={st['n']:,} pc={a:#x} phase {out['phase']} end {out['end']}", flush=True)
        if st["n"] > total:
            out["stop"] = out["stop"] or "total limit"
            uc.emu_stop()
        if not on[0] or KLO <= a < KHI:
            pre[0] += 1
        elif st["n"] - pre[0] >= limit:
            out["stop"] = out["stop"] or "limit"
            uc.emu_stop()

    restore, keep = quickboot._alias_ddr()
    try:
        with P3._Swap(P3.flash_of(s1, False), SYM["mt_tramp"]):
            m, st, start = dspboot.prepare(str(s1), img, extra_hook=extra, card_image=str(card))
    except Exception:
        restore()
        raise
    holder["st"] = st
    uc = m.uc
    uc.mem_write(0x40800004, struct.pack(">I", P3.FLAGS))
    if mark:                                           # (run 2 of the reset route: run 1's window, mark, record)
        uc.mem_write(MT_WIN, window)
        uc.mem_write(MT_MARK, mark)
        uc.mem_write(S1.PROG_AT, prog)
    panel = Panel(m, held, list(script), held_later)
    panel.install()
    ppm_model(m)
    saved = {}

    def snap() -> dict:
        d = {k: uc.mem_read(a, 1)[0] for k, a in PINS.items()}
        ctl = m.esdhc
        d["gate_on"], d["card"], d["cmds"] = ctl.gate_on, ctl.summary()["state"], len(ctl.log)
        d["overlay"] = len(ctl.card.overlay)
        d["violations"] = len(getattr(ctl, "violations", []))
        return d

    def end_early(how: str) -> None:
        if out["phase"] != "early":
            return
        out["phase"] = "after"
        out["end"] = how
        out["at_end"] = snap()
        out["early_cmds"] = [(i, a) for i, a in m.esdhc.log[out["at_entry"]["cmds"]:]]
        panel.active = False
        if getattr(m, "mmio", None) is not None and "usr" in saved:
            m.mmio[USR] = saved["usr"]                # digikit's forced USR as it was (RxRDY: stock polls it)
        uc.mem_write(DTCN0, struct.pack(">I", saved["dtcn0"]))
        uc.mem_write(UDATA, bytes([saved["udata"]]))
        if nommc:
            m.esdhc.card.ocr = saved["ocr"]
        if how == "return":
            after["on"] = True

    def on_early(u, a, s, d):
        if out["phase"] != "host":
            return
        sp = u.reg_read(UC_M68K_REG_A7)
        ret = u32(u, sp)
        if bypass:
            u.reg_write(UC_M68K_REG_A7, sp + 4)
            u.reg_write(UC_M68K_REG_PC, ret)
            out["phase"] = "after"
            out["end"] = "bypassed"
            after["on"] = True
            return
        out["phase"] = "early"
        saved["dtcn0"], saved["udata"] = u32(u, DTCN0), u.mem_read(UDATA, 1)[0]
        if getattr(m, "mmio", None) is not None and USR in m.mmio:
            saved["usr"] = m.mmio[USR]
        out["at_entry"] = snap()
        panel.active = True
        if nommc:
            saved["ocr"] = m.esdhc.card.ocr
            m.esdhc.card.ocr &= 0x7FFFFFFF
        u.hook_add(UC_HOOK_CODE, lambda u2, a2, s2, d2: end_early("return"), begin=ret, end=ret)

    def on_dtcn(u, acc, a, size, v, d):
        if out["phase"] == "early" and KLO <= u.reg_read(UC_M68K_REG_PC) < KHI:
            step = BYTE_TICKS // 4 if panel.wire else STEP     # (bytes on the wire: a poll is far quicker than one)
            uc.mem_write(DTCN0, struct.pack(">I", (u32(u, DTCN0) + step) & 0xFFFFFFFF))

    def on_mmio(u, acc, a, size, v, d):
        v &= (1 << (8 * size)) - 1
        if out["phase"] == "early":
            if a == RCR and v & 0x80:
                end_early("reset")
                out["stop"] = "soft reset"
                u.emu_stop()
                return
            out["early_writes"].append((a, size, v))
        elif a == RCR and v & 0x80:
            out["stop"] = out["stop"] or "soft reset"
            if stop_at == "reset" or not on[0]:
                u.emu_stop()
        if on[0]:
            rec["mmio"].update(struct.pack(">IBI", a, size, v))
            rec["mmio_n"] += 1
            if a == P1.SHARC_PUSHR and (v >> 16) & 0xFFFF == 0x9001:
                rec["sharc"].append(v & 0xFF)
            elif a == P1.NOR_PUSHR and (v >> 16) & 0xFFFF == 0x8402 and (v & 0xFF) in P1.NOR_WRITES:
                rec["nor"].append((gn(), hex(v)))
        if after["on"]:
            after["mmio"].update(struct.pack(">IBI", a, size, v))
            if "decision" not in out and len(after["mtrace"]) < TRACE:
                after["mtrace"].append((a, v))

    def on_block(u, a, size, d):
        if mark and not on[0] and out["phase"] == "host" and a == ENTRY and holder["st"]["n"] > 1000:
            out["phase"] = "guest"                    # (run 2: the kernel's jump into the guest after the reset)
            on[0] = True
        if out["phase"] == "early" and a == ENTRY:
            end_early("jump")
            out["phase"] = "guest"
            on[0] = True
            out["flags_at_entry"] = hex(u32(u, u.reg_read(UC_M68K_REG_A7) + 4))
        if on[0] and not KLO <= a < KHI:
            rec["blocks"].update(a.to_bytes(4, "big"))
        if after["on"] and not KLO <= a < KHI:
            after["blocks"].update(a.to_bytes(4, "big"))
            after["n"] += 1
            if "decision" not in out and len(after["trace"]) < TRACE:
                after["trace"].append(a)

    def on_stock(name):
        def h(u, a, s, d):
            if out["phase"] == "early":
                out["stock_calls"].append(name)
        return h

    def on_decision(u, a, s, d):
        if after["on"] and "decision" not in out:
            out["decision"] = {"blocks": after["blocks"].hexdigest(), "mmio": after["mmio"].hexdigest(),
                               "blocks_n": after["n"]}
        if on[0] and "decision" not in rec["checkpoints"]:
            rec["checkpoints"]["decision"] = {"n": gn(), "blocks": rec["blocks"].hexdigest(),
                                              "mmio": rec["mmio"].hexdigest(), "mmio_n": rec["mmio_n"]}

    def on_state(u, a, s, d):                          # the guest's boot task: mt_fg_state (the deferred root write)
        if not until_state or "state_ret" in out:
            return
        out["state_ret"] = ret = u32(u, u.reg_read(UC_M68K_REG_A7))

        def back(u2, a2, s2, d2):
            out["stop"] = "the guest's state call returned"
            u2.emu_stop()
        u.hook_add(UC_HOOK_CODE, back, begin=ret, end=ret)

    def on_main(u, a, s, d):
        if on[0] and "main" not in rec["checkpoints"]:
            rec["checkpoints"]["main"] = {"n": gn(), "blocks": rec["blocks"].hexdigest(),
                                          "mmio": rec["mmio"].hexdigest(), "mmio_n": rec["mmio_n"]}

    def on_upload(u, a, s, d):
        out.setdefault("upload_n", st["n"])
        if stop_at == "upload" and not on[0]:
            out["stop"] = "stock goes on (the DSP upload)"
            u.emu_stop()

    def on_request(u, a, s, d):
        if on[0]:
            rec["requests"].append(struct.unpack(">II", bytes(u.mem_read(u.reg_read(UC_M68K_REG_A7) + 4, 8))))

    out["glass_late"], out["groups_late"] = bytearray(1024), 0

    def on_group(u, a, s, d):                          # stock's sender after the early decision (the late hook)
        if out["phase"] == "early" or on[0]:
            return
        sp = u.reg_read(UC_M68K_REG_A7)
        col, page, ptr = struct.unpack(">III", bytes(u.mem_read(sp + 4, 12)))
        data = bytes(u.mem_read(ptr, 8))
        for k in range(8):
            if col + k < 128 and page < 8:
                out["glass_late"][page + 8 * (col + k)] = data[k]
        out["groups_late"] += 1

    base = P3.base_of(P3.guest_parts(guest)[0]) if guest is not None else 0x0112
    jed: list = []
    P3.play_jedec(uc, base, jed)
    uc.hook_add(UC_HOOK_CODE, on_early, begin=SYM["mt1_early"], end=SYM["mt1_early"])
    uc.hook_add(UC_HOOK_MEM_READ, on_dtcn, begin=DTCN0, end=DTCN0 + 3)
    for lo, hi in P1.MMIO:
        uc.hook_add(UC_HOOK_MEM_WRITE, on_mmio, begin=lo, end=hi)
    uc.hook_add(UC_HOOK_BLOCK, on_block)
    for a, name in STOCK_CALLS.items():
        uc.hook_add(UC_HOOK_CODE, on_stock(name), begin=a, end=a)
    uc.hook_add(UC_HOOK_CODE, on_decision, begin=P1.DECISION, end=P1.DECISION)
    uc.hook_add(UC_HOOK_CODE, on_main, begin=P1.MAIN, end=P1.MAIN)
    uc.hook_add(UC_HOOK_CODE, on_state, begin=SYM["mt_fg_state"], end=SYM["mt_fg_state"])
    uc.hook_add(UC_HOOK_CODE, on_upload, begin=UPLOADER, end=UPLOADER)
    uc.hook_add(UC_HOOK_CODE, on_request, begin=P3.VERS[base][0], end=P3.VERS[base][0])
    uc.hook_add(UC_HOOK_CODE, on_group, begin=S1.P_GROUP, end=S1.P_GROUP)
    try:
        uc.emu_start(start, 0, count=total + limit)
        out["stop"] = out["stop"] or "limit"
    except UcError as e:
        out["stop"] = out["stop"] or str(e)
    finally:
        restore()
    m.ddr_alias = keep
    rec["checkpoints"].setdefault("end", {"n": gn(), "blocks": rec["blocks"].hexdigest(),
                                          "mmio": rec["mmio"].hexdigest(), "mmio_n": rec["mmio_n"]})
    rec["sharc_sha"], rec["sharc_n"] = hashlib.sha256(rec["sharc"]).hexdigest(), len(rec["sharc"])
    out["rec"] = rec
    out["panel"] = panel
    out["early"] = dict(zip(EARLY_FIELDS, struct.unpack(f">{len(EARLY_FIELDS)}I",
                                                        bytes(uc.mem_read(SYM["mt1_early_st"], 4 * len(EARLY_FIELDS))))))
    out["state1"] = dict(zip(["why", "keys", "pick", "tries"], struct.unpack(">4I", bytes(uc.mem_read(SYM["mt1_state"], 16)))))
    out["kernel"] = P3.state(uc, SYM)
    out["dfr"] = dict(zip(["word", "done", "rc", "calls"], struct.unpack(">4I", bytes(uc.mem_read(SYM["mt1_dfr"], 16)))))
    ov = m.esdhc.card.overlay
    out["overlay"] = dict(ov)
    out["root_after"] = bytes(ov.get(DRV_BASE * 512 + i, 0) for i in range(32)).hex() if ov else None
    out["window"] = bytes(uc.mem_read(MT_WIN, MT_WIN_END - MT_WIN)) if stop_at == "reset" else b""
    out["mark"] = bytes(uc.mem_read(MT_MARK, 112))
    out["stamps"] = struct.unpack(">4I", bytes(uc.mem_read(MT_MARK + 0x70, 16)))
    out["keep"] = struct.unpack(">15I", bytes(uc.mem_read(MT_MARK + 0x80, 60)))
    out["prog"] = bytes(uc.mem_read(S1.PROG_AT, 64))
    out["font"] = bytes(uc.mem_read(SYM["mt1_font"], 320))
    out["font_s"] = bytes(uc.mem_read(SYM["mt1_font_s"], 128))
    back = u32(uc, S1.P_BACK)
    out["back"] = bytes(uc.mem_read(back, 1024)) if 0x40000000 <= back < 0x48000000 - 1024 else b""
    out["models"] = honest.report(m)
    out["member"] = u32(uc, SYM["mt1_mem"])
    out["n"] = st["n"]
    out["trace"], out["mtrace"] = after["trace"], after["mtrace"]
    return out


PPMSR0, PPMCR0, PPMHR0, SD_GATE = 0xFC04002C, 0xFC04002D, 0xFC040030, 1 << (51 - 32)


def ppm_model(m) -> None:
    """the SCM's PPMHR0 following PPMCR0 / PPMSR0 writes (modules 32..63: a bit set = the clock off; the RM's layout
    [I]); the emulator keeps the register as last written, so the early driver's check that the gate followed (and
    with it the clock's switch-off at the park) would never see it. From the machine's start: the eSDHC's clock off
    (bit set), as the honest model has it at a cold boot"""
    uc = m.uc
    if not m.esdhc.gate_on:
        uc.mem_write(PPMHR0, struct.pack(">I", u32(uc, PPMHR0) | SD_GATE))

    def on_ppm(u, acc, a, size, v, d):
        n = v & 0xFF
        if 32 <= n < 64:
            h = u32(u, PPMHR0)
            bit = 1 << (n - 32)
            u.mem_write(PPMHR0, struct.pack(">I", (h & ~bit if a == PPMCR0 else h | bit) & 0xFFFFFFFF))
    uc.hook_add(UC_HOOK_MEM_WRITE, on_ppm, begin=PPMSR0, end=PPMCR0)


def checks_early(r: dict, started_mmc: bool = True) -> dict:
    """the closed write set and option D, on one early decision (see the module's text)"""
    c = {}
    e, a0, a1 = r["early"], r["at_entry"], r["at_end"]
    c["the early decision ran and ended (returned, jumped or reset)"] = r["end"] in ("return", "jump", "reset")
    c["no call into stock's code while it ran"] = not r["stock_calls"]
    odd = sorted({hex(a) for a, _, _ in r["early_writes"] if not any(lo <= a <= hi for lo, hi in DECLARED)})
    c["every MMIO write in the drivers' declared set"] = not odd
    cmds = r.get("early_cmds", [])
    bad = [(i, hex(x)) for i, x in cmds if i not in READ_ONLY and not (i == 6 and x in SWITCH)]
    c[f"every eSDHC command read only ({len(cmds)} commands)"] = not bad
    c["nothing written to the card while it ran"] = a1.get("overlay") == a0.get("overlay")
    c["the eSDHC model saw no rule broken"] = a1.get("violations", 1) == 0
    c["the pin and port bytes as at its entry"] = all(a1.get(k) == a0.get(k) for k in PINS)
    if started_mmc:
        c["the card IDLE and the eSDHC clock gate off at its end"] = a1.get("card") == "IDLE" and not a1.get("gate_on")
        c["its own record: park clean, e_check's mask 0, UART8 drained"] = \
            (e["park"], e["diff"], e["drained"]) == (0, 0, 1)
    else:
        c["no eSDHC command at all"] = not cmds
    r["odd_writes"], r["bad_cmds"] = odd, bad
    return c


def verdict(r: dict) -> tuple[str, object]:
    e = r["early"]
    v = EV[e["verdict"]] if e["verdict"] < len(EV) else e["verdict"]
    why = (ED[e["why"]] if e["why"] < len(ED) else e["why"]) if v == "defer" else \
        (S1.WHY1[e["why"]] if e["why"] < len(S1.WHY1) else e["why"])
    return v, why


def say(name: str, r: dict, c: dict) -> None:
    v, why = verdict(r)
    print(f"{name}: stop {r['stop']}, early {v} ({why}), end {r['end']}, late why "
          f"{S1.WHY1[r['state1']['why']] if r['state1']['why'] < len(S1.WHY1) else r['state1']['why']}, "
          f"panel {r['panel'].summary()}, n={r['n']:,}", flush=True)
    for k, ok in c.items():
        print(f"  {'PASS' if ok else 'FAIL'} {name}: {k}", flush=True)


def card_nobs(path: pathlib.Path, guest: pathlib.Path, flags: int, fmt: int) -> dict:
    return NB.make_card(path, guest, flags, fmt)


def case_stock(a, out: dict) -> bool:
    ok = True
    font = None
    if SUBS is not None:
        return case_stock_sub(a, out)
    # nopick: decided early, the frame drawn early and replayed late; stock's start-up equal to the bypassed boot
    card = a.card
    S1.make_card(card, a.stock, "nopick")
    r = boot(a.stage1, card, {})
    ref = boot(a.stage1, card, {}, bypass=True)
    font = r["font"]
    want = S1.render(S1.MSG["nopick"], font)
    c = checks_early(r)
    c["decided early: stock goes on, why no_pick"] = verdict(r) == ("stock", "no_pick")
    c["the early glass: MULTITONE / its version / BOOTING / 1.12 + MULTITONE (one frame, one show)"] = \
        r["panel"].shows == [want]
    c["the late hook replayed it through stock's sender: stock's BACK holds it"] = r["back"] == want and \
        r["glass_late"] == want and r["groups_late"] == 128
    c["the late hook says no_pick, stock goes on, nothing written, a member"] = \
        (r["state1"]["why"], r["stop"], len(r["overlay"]), r["member"]) == (6, "stock goes on (the DSP upload)", 0, 1)
    c["stock's start-up from mt1_early's return to the decision point equal to the bypassed boot (blocks, MMIO "
      "writes)"] = r.get("decision") is not None and r.get("decision") == ref.get("decision")
    c[S1.MODELS_CHECK] = honest.storage_ok(r["models"]) and honest.storage_ok(ref["models"])
    if r.get("decision") != ref.get("decision"):
        out["nopick_diverge"] = first_divergence(r, ref)
        print(f"  divergence: {out['nopick_diverge']}", flush=True)
    say("nopick", r, c)
    out["nopick"] = summary(r)
    out["nopick_ref"] = {"decision": ref.get("decision"), "end": ref["end"], "stop": ref["stop"]}
    ok = ok and all(c.values())
    # noroot: a formatted card, no root
    drive_card.formatted(card, DRV_BASE + 2 * PART)
    r = boot(a.stage1, card, {})
    c = checks_early(r)
    c["decided early: stock goes on, why no_root, nothing drawn"] = verdict(r) == ("stock", "no_root") and \
        not r["panel"].shows and r["early"]["drew"] == 0
    c["the late hook says no_root, nothing written"] = (r["state1"]["why"], len(r["overlay"])) == (5, 0)
    c[S1.MODELS_CHECK] = honest.storage_ok(r["models"])
    say("noroot", r, c)
    out["noroot"] = summary(r)
    ok = ok and all(c.values())
    # stop: STOP held: deferred before the +Drive; the late hook's recovery as before
    S1.make_card(card, a.stock, "chain")
    r = boot(a.stage1, card, {2: 0x10})
    c = checks_early(r, started_mmc=False)
    c["deferred: STOP"] = verdict(r) == ("defer", "stop")
    c["only UART8 written (`60 01`, `60 02`)"] = all(x == UDATA for x, _, _ in r["early_writes"]) and \
        [m for m, _ in r["panel"].cmds] == [0x01, 0x02]
    c["the late hook: RECOVERY MODE through stock's sender, why stop, nothing written, not a member"] = \
        r["glass_late"] == S1.render(S1.MSG["stop"], font) and (r["state1"]["why"], len(r["overlay"]),
                                                                  r["member"]) == (2, 0, 0)
    say("stop", r, c)
    out["stop"] = summary(r)
    ok = ok and all(c.values())
    # nommc: the card busy in CMD1 while the early decision runs: deferred; the late hook chains as before
    r = boot(a.stage1, card, {}, stop_at="reset", nommc=True)
    c = checks_early(r)
    c["deferred: the +Drive did not come up (CMD1 busy)"] = verdict(r) == ("defer", "mmc")
    c["the late hook chained as before: our soft reset, the root written by stock's driver (pending 1, tries 1)"] = \
        r["stop"] == "soft reset" and r["state1"]["why"] == 1 and r["root_after"] == S1.root_bytes_with_why(1, 1, 1).hex()
    c[S1.MODELS_CHECK] = honest.storage_ok(r["models"])
    say("nommc", r, c)
    out["nommc"] = summary(r)
    return ok and all(c.values())


def fmt(x) -> str:
    return hex(x) if isinstance(x, int) else f"{x[0]:#x}={x[1]:#x}"


def first_divergence(r: dict, ref: dict) -> dict:
    """where two boots' block and MMIO-write traces after mt1_early's return first differ"""
    out = {}
    for k in ("trace", "mtrace"):
        a, b = r[k], ref[k]
        i = next((j for j in range(min(len(a), len(b))) if a[j] != b[j]), min(len(a), len(b)))
        out[k] = {"at": i, "len": (len(a), len(b)), "early": [fmt(x) for x in a[max(0, i - 3):i + 4]],
                  "ref": [fmt(x) for x in b[max(0, i - 3):i + 4]]}
    return out


def case_stock_sub(a, out: dict) -> bool:
    """--sub nopick: the nopick part alone (with its divergence report), never a pass"""
    S1.make_card(a.card, a.stock, "nopick")
    r = boot(a.stage1, a.card, {})
    ref = boot(a.stage1, a.card, {}, bypass=True)
    out["diverge"] = first_divergence(r, ref)
    print(json.dumps(out["diverge"], indent=1), flush=True)
    return False


def summary(r: dict) -> dict:
    keep = ("stop", "end", "early", "state1", "kernel", "dfr", "root_after", "stamps", "models", "odd_writes",
            "bad_cmds", "at_entry", "at_end", "stock_calls", "early_cmds", "flags_at_entry", "decision")
    d = {k: r.get(k) for k in keep}
    d["verdict"] = verdict(r)
    d["panel"] = r["panel"].summary()
    d["written"] = len(r["overlay"])
    return d


def guest_checks(r: dict, d: dict, slot: int, flags: int, label_name: str, to_state: bool = True) -> dict:
    """a guest after an early chain (R) against its direct boot (D)"""
    c = {}
    cmp = P3.compare(d, r["rec"])
    for k in ("main", "decision"):
        c[f"the guest equal to its direct boot at {k} (instructions, block order)"] = cmp[k] == "equal"
    c["the kernel booted the guest"] = r["kernel"]["why"] == "booted"
    c["the guest got the flags with bit 5 clear"] = r.get("flags_at_entry", "0x80008404") == "0x80008404"
    c["no NOR program/erase"] = not r["rec"]["nor"]
    c["every guest read of its container answered from a staged range"] = r["kernel"]["refused_reads"] == 0
    c["the guest's board models: its pin check 0, MT_READY 1, no eSDHC rule broken"] = honest.storage_ok(r["models"])
    want = root_img(slot, 1, 1, 1, flags).hex()
    if not to_state:                                   # (stock 1.12: see the note above case_jump)
        c["option D: the root's value handed to the guest's kernel (mt1_dfr: pick, pending 1, tries 1, last why "
          "chained), nothing written in the window"] = r["dfr"]["word"] == word_of(slot, flags) and \
            r["dfr"]["done"] == 0 and r["root_after"] is None
        r["cmp"] = cmp
        return c
    c["option D: the guest wrote the root through stock's driver (pick, pending 1, tries 1, last why chained), "
      "once"] = r["dfr"]["rc"] == 1 and r["dfr"]["done"] == 1 and r["root_after"] == want
    r["cmp"] = cmp
    return c


def word_of(slot: int, flags: int) -> int:
    """the root word an early chain of SLOT packs (s1.h MT1_RW_*): pending 1, tries 1, last why chained"""
    return 0xA5000000 | (flags & 0xF) << 20 | 1 << 15 | 1 << 14 | 1 << 6 | slot


# stock 1.12 booted on a card that holds only the store's header (and Multitone's sectors) first writes its own new
# data, about 12.9 MB (measured on sandbox 2026-11-28, early:reset's first run 3), and reaches its boot task's state call
# only past STATE_LIMIT: with stock 1.12 as the guest the steps check the root word the guest's kernel holds; the write
# itself is proven with the Wishes guest (jump2, and reset's run 3), which reaches its boot task at once
def case_jump(a, out: dict, guest: pathlib.Path, fmt: int) -> bool:
    out["card"] = card_nobs(a.card, guest, NOBS, fmt)
    pristine = a.card.with_name(a.card.stem + "_direct" + a.card.suffix)
    shutil.copyfile(a.card, pristine)
    to_state = guest != a.stock
    r = boot(a.stage1, a.card, {}, stop_at="guest", guest=guest, limit=STATE_LIMIT if to_state else a.limit,
             until_state=to_state, total=STATE_LIMIT + 400_000_000)
    c = checks_early(r)
    c["chained early, the jump without the reset"] = verdict(r) == ("jump", "chained") and r["end"] == "jump"
    lab = mt_label.card_label(pristine, DRV_BASE + PART)
    frame = S1.render(S1.boot_lines(lab, 1), r["font"], 20)
    c["the early glass: the boot frame first (MULTITONE, its version, BOOTING SLOT 1, the label; the bar at 20 %), "
      "cleared before the jump"] = bool(r["panel"].shows) and r["panel"].shows[0] == frame and \
        r["panel"].shows[-1] == bytes(1024)
    c["the stamps: route nobs, verdict jump"] = r["keep"][14] == 0x4D545331 and r["keep"][11] == 2 and \
        (r["stamps"][0] >> 16) & 0xFF == 4
    d = P3.run("direct", guest, guest, a.limit, card=pristine)
    if to_state:
        c["the guest's boot task reached (its state call returned)"] = r["stop"] == "the guest's state call returned"
    c.update(guest_checks(r, d, 1, NOBS, "", to_state))
    pristine.unlink(missing_ok=True)
    say(f"jump (v{fmt})", r, c)
    out["run"] = summary(r)
    out["vs_direct"] = r.get("cmp")
    return all(c.values())


def case_reset(a, out: dict) -> bool:
    # (the Wishes guest: see the note above case_jump; format v2 since stage 1 1.3.0, the User 2026-12-27: its container
    # is over the v1 room, MT1_CONT_MAX - 512, and stage 1 refuses it in v1)
    out["card"] = card_nobs(a.card, a.guest, 0, 2)
    pristine = a.card.with_name(a.card.stem + "_direct" + a.card.suffix)
    shutil.copyfile(a.card, pristine)
    r = boot(a.stage1, a.card, {}, stop_at="reset")
    c = checks_early(r)
    c["chained early, our soft reset"] = verdict(r) == ("reset", "chained") and r["end"] == "reset"
    c["option D: nothing written to the card by stage 1"] = not r["overlay"]
    mk = r["mark"]
    word = struct.unpack(">I", mk[104:108])[0]
    c["the mark: MBHO, slot 1, its CRC, spare[0] off, spare[1] the root (pick 1, pending 1, tries 1, chained)"] = \
        mk[:4] == b"MBHO" and struct.unpack(">I", mk[12:16])[0] == 1 and \
        struct.unpack(">I", mk[108:112])[0] == zlib.crc32(mk[:108]) and struct.unpack(">I", mk[100:104])[0] == 1 \
        and word == (0xA5000000 | 1 << 15 | 1 << 14 | 1 << 6 | 1)
    lab = mt_label.card_label(pristine, DRV_BASE + PART)
    c["the early glass: the boot frame, the bar at 30 % at the reset"] = \
        bool(r["panel"].shows) and r["panel"].glass == S1.render(S1.boot_lines(lab, 1), r["font"], S1.PROG_S1_END)
    p = S1.prog_of(r["prog"])
    c["the progress record for the guest: 30 %"] = p is not None and p["pct"] == S1.PROG_S1_END
    say("reset run 1", r, c)
    out["run1"] = summary(r)
    ok = all(c.values())
    if not ok:
        return False
    r2 = S1.run2(a.stage1, a.guest, r["window"], r["mark"], a.limit, r["prog"], card=a.card,
                 peek={"dfr_rc": SYM["mt1_dfr"] + 8, "dfr_done": SYM["mt1_dfr"] + 4})
    d = P3.run("direct", a.guest, a.guest, a.limit, card=pristine)
    cmp = P3.compare(d, r2)
    c2 = {f"run 2: the guest equal to its direct boot at {k}": cmp[k] == "equal" for k in ("main", "decision")}
    c2["run 2: the kernel booted the guest, no soft reset in its boot"] = r2["state"]["why"] == "booted" and \
        not r2["resets"]
    c2["run 2: the guest's board models: its pin check 0, MT_READY 1"] = honest.storage_ok(r2["models"])
    r3 = boot(a.stage1, a.card, {}, stop_at="guest", limit=STATE_LIMIT, until_state=True,
              total=STATE_LIMIT + 400_000_000, window=r["window"], mark=r["mark"], prog=r["prog"])
    c2["run 2 to the guest's boot task: option D, the guest wrote the root through stock's driver (pick 1, pending 1, "
       "tries 1, last why chained), once (the guest's own writes besides)"] = r3["stop"] == "the guest's state call returned" and \
        r3["dfr"]["rc"] == 1 and r3["root_after"] == root_img(1, 1, 1, 1, 0).hex()
    out["run3"] = {"stop": r3["stop"], "dfr": r3["dfr"], "root_after": r3["root_after"], "written": len(r3["overlay"])}
    pristine.unlink(missing_ok=True)
    for k, v in c2.items():
        print(f"  {'PASS' if v else 'FAIL'} reset: {k}", flush=True)
    out["run2"] = P3.summary(r2)
    out["vs_direct"] = cmp
    return all(c2.values())


def case_menu(a, out: dict) -> bool:
    ok = True
    for case in ("fm_pick", "fm_stock", "fm_no") + tuple(c for c in E_CASES if SUBS is None or c in SUBS):
        fc = FM.CASES[case]
        cont = dspboot.container(str(a.stock)) if fc.get("guest") else None
        FM.card(a.card, case, S1.slot_bytes, S1.root_bytes, cont)
        r = boot(a.stage1, a.card, {2: KEYBITS["PLAY"][1]}, keys_script(case),
                 stop_at="reset" if fc["end"] == "slot" else "upload", held_later=fc.get("held_later"))
        c = checks_early(r)
        rows, nts = FM.labels(case), FM.notes(case)
        want = [FM.render_menu(rows, cur, top, r["font"], r["font_s"], nts, nt) for cur, top, nt in menu_model(case)]
        shows = r["panel"].shows
        c[f"the menu drawn early: {len(want)} update(s), the list, the cursor and the scroll as the keys moved them"] = \
            shows[:len(want)] == want
        c["no byte lost at the receiver (the model's FIFO never overflowed)"] = r["panel"].lost == 0
        cm = [m for m, _ in r["panel"].cmds]
        c["the panel: `60 01`, `60 01` again as the menu opens, `60 01` every MT1_EARLY_ASK_MS while it runs (never "
          "`60 00`: its change reports lost PLAY's release on the DN2), `60 02` at the end"] = \
            len(cm) >= 4 and cm[-1] == 0x02 and all(m == 0x01 for m in cm[:-1])
        if fc["end"] == "slot":
            g = fc["guest"]
            mk = r["mark"]
            word = struct.unpack(">I", mk[104:108])[0]
            c["chained early: our soft reset, the mark for the picked slot"] = verdict(r) == ("reset", "chained") and \
                mk[:4] == b"MBHO" and struct.unpack(">I", mk[12:16])[0] == g
            c["option D: nothing written; the root's value in the mark (pick, pending 1, tries 1, chained)"] = \
                not r["overlay"] and word == (0xA5000000 | 1 << 15 | 1 << 14 | 1 << 6 | g)
            c["then the chain's boot frame (the bar at 30 %)"] = \
                r["panel"].glass == S1.render(S1.boot_lines(FM.label(g), g), r["font"], S1.PROG_S1_END)
        elif fc["end"] == "stock":
            selff = S1.render(S1.MSG["nopick"], r["font"])
            c["decided early: stock goes on, why play"] = verdict(r) == ("stock", "play")
            c["then stage 1's own frame; replayed late into stock's BACK"] = r["panel"].glass == selff and \
                r["back"] == selff
            c["the root written LATE through stock's driver: pick 0, pending 0, tries 0, last why PLAY"] = \
                r["root_after"] == FM.root_bytes_play(0).hex() and len(r["overlay"]) == 512
        else:
            c["decided early: stock goes on, why play; the glass cleared; nothing written"] = \
                verdict(r) == ("stock", "play") and r["panel"].glass == bytes(1024) and not r["overlay"]
        say(case, r, c)
        out[case] = summary(r)
        ok = ok and all(c.values())
    return ok


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path, help="the gate's Wishes build (jump2's guest)")
    ap.add_argument("--stock", type=pathlib.Path, help="stock 1.12 (the other cases' guest; default: GUEST)")
    ap.add_argument("--case", required=True, choices=("stock", "jump", "jump2", "reset", "menu"))
    ap.add_argument("--card", type=pathlib.Path, required=True)
    ap.add_argument("--limit", type=int, default=150_000_000)
    ap.add_argument("--json", type=pathlib.Path, required=True)
    ap.add_argument("--sub", help="stock, menu: only these parts (comma list), for debugging; never in the gate")
    ap.add_argument("--total", type=int, default=1_200_000_000, help="a boot's instructions at most")
    a = ap.parse_args()
    global TOTAL, SUBS
    TOTAL = a.total
    SUBS = set(a.sub.split(",")) if a.sub else None
    a.stock = a.stock or a.guest
    out: dict = {"case": a.case}
    if a.case == "stock":
        ok = case_stock(a, out)
    elif a.case == "jump":
        ok = case_jump(a, out, a.stock, 1)
    elif a.case == "jump2":
        ok = case_jump(a, out, a.guest, 2)
    elif a.case == "reset":
        ok = case_reset(a, out)
    else:
        ok = case_menu(a, out)
    out["pass"] = ok
    a.json.write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
