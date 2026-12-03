"""The eSDHC and the eMMC behind it, as honest as the early +Drive driver needs them (nobs2 B0).

docs/design/multitone/nobs2.md, sections 2.4 and 4.1. digikit's `emu.esdhc.Esdhc` answers every command at once, in
every state, whatever the pins and the clock gate say, moves data only by eDMA, and posts stock's semaphores for every
command. That is enough for stock's own driver, never enough to prove ours. This subclass keeps digikit's register
file, eDMA path and card image, and adds, on a machine booted from its entry (`strict`, set by emulib/honest.py):

- **the card's states** (JEDEC eMMC: IDLE, READY, IDENT, STBY, TRAN, DATA, RCV, PRG, DIS, BTST) and the transitions of
  the commands stock and the early driver use; R1 reports the state the card was in when it took the command. A
  command the card does not take in its state gets no response: IRQSTAT CTOE, no CC, a violation recorded.
- **busy on DAT0** after CMD6, CMD38, a write's data and CMD12 out of RCV (state PRG): PRSSTAT DLSL0 low and CDIHB
  set until the host has polled PRSSTAT `BUSY_POLLS` times, or at once when the controller signals its interrupts
  (IRQSIGEN CC|TC: stock's ISR waits for transfer complete, which the semaphores stand for). A command other than
  CMD13 while busy is a violation.
- **polled data** (no eDMA channel armed, XFERTYP DMAEN clear): CMD8, CMD17 and CMD18 data read out of DATPORT word
  by word (PRSSTAT BREN while data is left, then IRQSTAT TC), CMD24/CMD25 data written into DATPORT; the bytes in the
  same order as the eDMA path copies them (a long read of DATPORT is the next four bytes, big-endian).
- **the end of a data phase**: CMD8/CMD17/CMD24 after one block; CMD18/CMD25 after the block count when CMD23 set one
  or XFERTYP has AC12EN (stock's CMD18: `0x123a0036`), else in DATA/RCV until CMD12.
- **the shared bus** (pins.py): a command, or a polled DATPORT access, while port E bit 4 is not a low GPIO output or
  the eSDHC's pin fields are not assigned to it (`0xEC09404E` fields 1-4 = 01, `0xEC094050` bits 3:2 = 01,
  `0xEC094054` bits 5:4 = 3, as stock's init `0x4012be7a..0x4012bee6` and `0x401328c4(0)` set them [R]; that they
  are the eSDHC's pins [I]): the card never sees it (no response, CTOE) and a violation is recorded.
- **the clock gate** (PPM slot 51: `0xFC04002C` PPMSR0 sets it off, `0xFC04002D` PPMCR0 on; off at the MAIN OS's
  entry, stock turns it on at `0x4012bf10` [R]): a command or a register write while it is off is a violation, and
  the command gets no response.
- **IRQSTAT write 1 to clear**, **RSTA** (SYSCTL bit 24: every register back to its reset value, a transfer dropped;
  the card untouched), **RSTD** (a polled transfer dropped).
- stock's semaphores and its status word are posted only when IRQSIGEN signals CC or TC (stock sets `0x00310003`
  before its first command, `0x4012bfc6`); a polled driver gets no ISR.

A machine resumed from a snapshot (`strict` False) keeps digikit's behaviour (every command taken, the semaphores
posted, R1 = TRAN): its card state is inferred from the restored RCA/selection, and violations are only recorded.
`violations` lists (kind, command, argument, pc, details); a harness that proves a driver requires it to be empty.
"""

from __future__ import annotations

import struct

from emu import esdhc as E
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE

IDLE, READY, IDENT, STBY, TRAN, DATA, RCV, PRG, DIS, BTST = range(10)
STATE = ("IDLE", "READY", "IDENT", "STBY", "TRAN", "DATA", "RCV", "PRG", "DIS", "BTST")
CTOE = 1 << 16
DLSL0 = 1 << 24
PPMSR0, PPMCR0, ESDHC_SLOT = 0xFC04002C, 0xFC04002D, 51
BUSY_POLLS = 2
MAX_VIOLATIONS = 200
READ_DATA, WRITE_DATA = (8, 17, 18), (24, 25)
# what each command needs: the states that take it (TRAN = 4 ...)
TAKES = {0: None, 1: (IDLE,), 2: (READY,), 3: (IDENT,), 6: (TRAN,), 7: (STBY, TRAN, DATA, PRG, DIS), 8: (TRAN,),
         9: (STBY,), 10: (STBY,), 12: (DATA, RCV), 13: (STBY, TRAN, DATA, BTST, RCV, PRG, DIS), 14: (BTST,),
         16: (TRAN,), 17: (TRAN,), 18: (TRAN,), 19: (TRAN,), 23: (TRAN,), 24: (TRAN,), 25: (TRAN,),
         35: (TRAN,), 36: (TRAN,), 38: (TRAN,)}
PIN_RULES = ((0xEC09404E, 0xFF, 0x55), (0xEC094050, 0x0C, 0x04), (0xEC094054, 0x30, 0x30))


class HonestEsdhc(E.Esdhc):
    """digikit's Esdhc with the card's states, busy, polled data, the shared bus and the clock gate (module text)"""

    def __init__(self, m, *a, strict: bool = False, **k) -> None:
        self.strict = strict
        self.state = IDLE
        self.busy = 0                          # PRSSTAT polls left before DAT0 goes high (0: not busy)
        self.after_busy = TRAN
        self.count = 0                         # CMD23's block count for the next CMD18/CMD25 (0: none)
        self.pio = None                        # a polled transfer: dict(dir, idx, arg, data, at, end)
        self.irq = 0                           # IRQSTAT (write 1 to clear)
        self.gate_on = not strict              # a resumed machine: the gate as stock left it (on)
        self.violations: list[dict] = []
        super().__init__(m, *a, **k)
        self.irq = E.RESET[E.IRQSTAT]
        if not strict:
            self.state = TRAN if self.card.selected else STBY if self.card.rca else IDLE
        uc = self.uc
        uc.hook_add(UC_HOOK_MEM_READ, self._on_read, begin=E.BASE + E.DATPORT, end=E.BASE + E.IRQSTAT + 3)
        uc.hook_add(UC_HOOK_MEM_WRITE, self._on_write, begin=E.BASE, end=E.BASE + E.SIZE - 1)
        uc.hook_add(UC_HOOK_MEM_WRITE, self._on_ppm, begin=PPMSR0, end=PPMCR0)

    # -- state ------------------------------------------------------------
    def restore_checkpoint_state(self, state) -> None:
        super().restore_checkpoint_state(state)
        self.state = TRAN if self.card.selected else STBY if self.card.rca else IDLE

    def _pc(self) -> int:
        pc = self._current_pc()
        return pc if pc is not None else 0

    def _violate(self, kind: str, idx: int | None = None, arg: int | None = None, details: str = "") -> None:
        if len(self.violations) < MAX_VIOLATIONS:
            self.violations.append({"kind": kind, "cmd": idx, "arg": None if arg is None else hex(arg),
                                    "pc": hex(self._pc()), "state": STATE[self.state], "details": details})

    def _pins_ok(self) -> str:
        """'' when the card is reachable on the shared bus, else why not"""
        gate = getattr(self.m, "sdgate", None)
        pins = getattr(gate, "pins", None)
        if pins is None or not pins.bus_known:
            return ""
        if not pins.emmc_side():
            return "the bus switched to the NOR (port E bit 4 not a low GPIO output)"
        for addr, mask, want in PIN_RULES:
            if pins.byte(addr) & mask != want:
                return "pin assignment 0x%08x = 0x%02x (want 0x%02x under 0x%02x)" % (addr, pins.byte(addr), want,
                                                                                    mask)
        return ""

    def _isr(self) -> bool:
        """the controller signals command/transfer complete: stock's ISR runs (or a resumed machine)"""
        return not self.strict or bool(self._get(E.IRQSIGEN) & (E.CC | E.TC))

    # -- registers --------------------------------------------------------
    def _put(self, off, val) -> None:
        if off == E.IRQSTAT and getattr(self, "strict", False):
            self.irq = val & 0xFFFFFFFF
        super()._put(off, val)

    def _get(self, off) -> int:
        if off == E.IRQSTAT and getattr(self, "strict", False):
            return self.irq
        return super()._get(off)

    def _reset_all(self) -> None:
        for off, val in E.RESET.items():
            if off != E.SYSCTL:
                self._put(off, val)
        self.pio = None
        self.busy = 0
        self.armed = None

    def _on_ppm(self, uc, acc, addr, size, value, data) -> None:
        for i in range(size):
            a = addr + i
            b = (value >> (8 * (size - 1 - i))) & 0xFF
            if a in (PPMSR0, PPMCR0) and (b == ESDHC_SLOT or b & 0x40):
                self.gate_on = a == PPMCR0

    def _on_write(self, uc, acc, addr, size, value, data) -> None:
        off = addr - E.BASE
        if self.strict and not self.gate_on and off != E.XFERTYP:
            self._violate("register write with the eSDHC's clock gate off", details="0x%02x = 0x%x" % (off, value))
        if not self.strict:
            return
        if off == E.IRQSTAT and size == 4:
            self.irq &= ~value & 0xFFFFFFFF
        elif off == E.SYSCTL and size == 4:
            if value & E.RSTA:
                self._reset_all()
            elif value & E.RSTD:
                self.pio = None

    def _on_read(self, uc, acc, addr, size, value, data) -> None:
        off = addr - E.BASE
        if off == E.IRQSTAT:
            super()._put(E.IRQSTAT, self._get(E.IRQSTAT))
        elif off == E.PRSSTAT and self.strict:
            self._poll_busy()
        elif off == E.DATPORT and self.pio is not None and self.pio["dir"] == "read":
            self._pio_word()

    # -- busy -------------------------------------------------------------
    def _set_busy(self, after: int) -> None:
        self.state, self.after_busy = PRG, after
        if self._isr():
            self._end_busy()
            return
        self.busy = BUSY_POLLS
        self._clr_bits(E.PRSSTAT, DLSL0)
        self._set_bits(E.PRSSTAT, E.CDIHB)

    def _end_busy(self) -> None:
        self.busy = 0
        self.state = self.after_busy
        self._set_bits(E.PRSSTAT, DLSL0)
        self._clr_bits(E.PRSSTAT, E.CDIHB)
        self._set_bits(E.IRQSTAT, E.TC)

    def _poll_busy(self) -> None:
        if self.busy:
            self.busy -= 1
            if not self.busy:
                self._end_busy()

    # -- polled data ------------------------------------------------------
    def _pio_word(self) -> None:
        p = self.pio
        if p["at"] < len(p["data"]):
            if self.strict and self._pins_ok():
                self._violate("DATPORT read with the card off the bus", p["idx"], p["arg"], self._pins_ok())
            word = p["data"][p["at"]:p["at"] + 4].ljust(4, b"\0")
            super()._put(E.DATPORT, struct.unpack(">I", word)[0])
            p["at"] += 4
        if p["at"] >= len(p["data"]):
            self._data_done(p)

    def _pio_write(self, value: int) -> None:
        p = self.pio
        p["data"] += struct.pack(">I", value & 0xFFFFFFFF)
        if len(p["data"]) >= p["len"]:
            self.card.write_data(25, p["arg"], bytes(p["data"][:p["len"]]))
            self._data_done(p)

    def _data_done(self, p: dict) -> None:
        self.pio = None
        self._clr_bits(E.PRSSTAT, E.BREN | E.BWEN | E.DLA | E.CDIHB)
        self._set_bits(E.IRQSTAT, E.TC)
        self._end_data(p["idx"], p["bounded"])

    def _end_data(self, idx: int, bounded: bool) -> None:
        """the card after the last block of IDX's data"""
        if idx in READ_DATA:
            self.state = TRAN if bounded else DATA
        elif bounded:
            self._set_busy(TRAN)
        else:
            self.state = RCV

    # -- commands ---------------------------------------------------------
    def _no_response(self, idx: int, arg: int, kind: str, details: str = "") -> None:
        self._violate(kind, idx, arg, details)
        self._set_bits(E.IRQSTAT, CTOE)
        self._clr_bits(E.PRSSTAT, E.CIHB | E.CDIHB | E.DLA)

    def _on_datport_write(self, uc, typ, addr, size, val, data) -> None:
        if self.pio is not None and self.pio["dir"] == "write":
            if self.strict and self._pins_ok():
                self._violate("DATPORT write with the card off the bus", self.pio["idx"], self.pio["arg"])
            self._pio_write(val)
            return
        super()._on_datport_write(uc, typ, addr, size, val, data)
        if self.strict and self.state == BTST:
            self._clr_bits(E.PRSSTAT, E.BWEN)

    def _transition(self, idx: int, arg: int, xfer: int) -> None:
        """the card's state after it took IDX (data-phase ends are applied with the data)"""
        if idx == 0:
            self.state, self.count = IDLE, 0
            self.card.rca, self.card.selected = 0, False
        elif idx == 1:
            self.state = READY if self.card.ocr & 0x80000000 else IDLE
        elif idx == 2:
            self.state = IDENT
        elif idx == 3:
            self.state = STBY
        elif idx == 7:
            mine = ((arg >> 16) & 0xFFFF) == self.card.rca and self.card.rca != 0
            self.state = (TRAN if self.state == STBY else DIS) if mine else \
                (STBY if self.state in (TRAN, DATA) else self.state)
        elif idx in (6, 38):
            self._set_busy(TRAN)
        elif idx == 12:
            if self.state == RCV:
                self._set_busy(TRAN)
            else:
                self.state = TRAN
        elif idx == 19:
            self.state = BTST
        elif idx == 14:
            self.state = TRAN
        elif idx in READ_DATA:
            self.state = DATA
        elif idx in WRITE_DATA:
            self.state = RCV

    def _bounded(self, idx: int, xfer: int) -> bool:
        if idx in (8, 17, 24):
            return True
        return bool(self.count) or bool(xfer & E.AC12EN)

    def _r1(self, before: int) -> int:
        return (before << 9) | (0 if self.busy else 0x100)

    def _on_xfertyp(self, uc, typ, addr, size, val, data) -> None:
        """writing XFERTYP issues the command (the store lands after this hook: `val` is the command)"""
        xfer = val & 0xFFFFFFFF if size == 4 else self._get(E.XFERTYP)
        idx = (xfer >> 24) & 0x3F
        arg = self._get(E.CMDARG)
        self.log.append((idx, arg))
        if self.strict:
            if not self.gate_on:
                return self._no_response(idx, arg, "command with the eSDHC's clock gate off")
            why = self._pins_ok()
            if why:
                return self._no_response(idx, arg, "command with the card off the bus", why)
            if self.busy and idx != 13:
                self._violate("command while the card is busy (DAT0 low)", idx, arg)
                self._end_busy()
        takes = TAKES.get(idx, (TRAN,))
        if takes is not None and self.state not in takes:
            if self.strict:
                return self._no_response(idx, arg, "command the card does not take in its state")
            self._violate("command the card does not take in its state", idx, arg)
        before = self.state
        self._respond(idx, arg, before)
        bounded = self._bounded(idx, xfer)
        if idx not in (23,) and idx in READ_DATA + WRITE_DATA:
            self.count = 0
        self._transition(idx, arg, xfer)
        if idx == 23:
            self.count = arg & 0xFFFF
        self._clr_bits(E.PRSSTAT, E.CIHB | E.CDIHB | E.DLA)
        self._set_bits(E.IRQSTAT, E.CC)
        if xfer & E.DPSEL:
            self._data(idx, arg, xfer, bounded)
        else:
            self._set_bits(E.IRQSTAT, E.TC)
        self._complete()

    def _respond(self, idx: int, arg: int, before: int) -> None:
        r = list(self.card.command(idx, arg))
        if idx in (2, 9, 10, 1):
            pass                                            # R2 / R3: no card status
        elif idx != 0:
            r[0] = self._r1(before) if self.strict else r[0]
        for off, v in zip((E.CMDRSP0, E.CMDRSP1, E.CMDRSP2, E.CMDRSP3), r):
            self._put(off, v)

    def _data(self, idx: int, arg: int, xfer: int, bounded: bool) -> None:
        reading = bool(xfer & E.DTDSEL)
        if idx in (14, 19):                                 # the bus test: one word, as digikit models it
            if reading:
                self._set_bits(E.PRSSTAT, E.BREN)
                self._set_bits(E.IRQSTAT, E.BRR | E.TC)
                self._put(E.DATPORT, self.card.read_word(idx, self.pattern))
            else:
                self._set_bits(E.PRSSTAT, E.BWEN)
                self._set_bits(E.IRQSTAT, E.BWR | E.TC)
            return
        blk = self._get(E.BLKATTR)
        length = ((blk >> 16) & 0xFFFF if xfer & E.BCEN else 1) * (blk & 0x1FFF)
        if self.armed is not None:
            self._dma_phase(idx, arg, reading, length, bounded)
        elif xfer & E.DMAEN:
            self._violate("the controller's own DMA (XFERTYP DMAEN) is not modelled", idx, arg)
        else:
            self._pio_phase(idx, arg, reading, length, bounded)

    def _dma_phase(self, idx: int, arg: int, reading: bool, length: int, bounded: bool) -> None:
        if reading:
            payload = self._payload(idx, arg, self._dma_size() or length)
            if payload is not None:
                self._dma_out(payload)
        else:
            self.card.write_data(25, arg, self._dma_in())
        self.armed = None
        self._post(self.dma_sem)
        if self.strict:
            self._clr_bits(E.PRSSTAT, E.BREN | E.BWEN)
        else:
            self._set_bits(E.PRSSTAT, E.BREN if reading else E.BWEN)
        self._set_bits(E.IRQSTAT, (E.BRR if reading else E.BWR) | E.TC)
        self._end_data(idx, bounded)

    def _pio_phase(self, idx: int, arg: int, reading: bool, length: int, bounded: bool) -> None:
        if reading:
            payload = self._payload(idx, arg, length)
            if payload is None or not length:
                self._violate("a read with no data", idx, arg, "length %d" % length)
                return
            self.pio = {"dir": "read", "idx": idx, "arg": arg, "data": bytes(payload[:length]), "at": 0,
                        "bounded": bounded}
            self._set_bits(E.PRSSTAT, E.BREN | E.DLA | E.CDIHB)
            self._set_bits(E.IRQSTAT, E.BRR)
        else:
            self.pio = {"dir": "write", "idx": idx, "arg": arg, "data": bytearray(), "len": length,
                        "bounded": bounded}
            self._set_bits(E.PRSSTAT, E.BWEN | E.DLA | E.CDIHB)
            self._set_bits(E.IRQSTAT, E.BWR)

    def _payload(self, idx: int, arg: int, length: int) -> bytes | None:
        if idx == 17:
            return self.card.data_for(18, arg, length)
        return self.card.data_for(idx, arg, length)

    def _complete(self) -> None:
        """the ISR's half: stock's status word and its semaphores (only while the controller signals them)"""
        if not self._isr():
            return
        self.m.ensure(self.drv_status)
        self.uc.mem_write(self.drv_status, struct.pack(">I", 0))
        self._post(self.data_sem)
        self._post(self.cmd_sem)

    def summary(self) -> dict:
        return {"strict": self.strict, "state": STATE[self.state], "commands": len(self.log),
                "gate_on": self.gate_on, "violations": self.violations[:20], "n_violations": len(self.violations)}
