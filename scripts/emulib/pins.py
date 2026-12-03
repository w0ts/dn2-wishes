"""The pins stage 1 and stock's +Drive start-up depend on, modelled as the DN2 wires them (nobs2 B0).

docs/design/multitone/nobs2.md, section 0 and 4.1. digikit's `emu.gpio.SdGate` makes port C bit 3 follow port D bit 4
whatever the pin assignment says. On the DN2 the loop runs only while every pin on it is a GPIO of the right direction
and the shared bus is on the eMMC's side, and that difference is what the route without the reset fell into on
2026-11-27 (the guest's pin check `0x4243989C` = 1, `MT_READY` 0): the host's eMMC init had given port C bit 3 to the
EPORT (`0xEC09404D |= 0x30`, IRQ3, `0x4012beec`), and nothing gave it back before the guest's check.

Registers (MCF5441x GPIO module at 0xEC094000, one byte per port A..K: PODR +0x00, PDDR +0x0C, PPDSDR +0x18,
PCLRR +0x24; pin assignment from +0x48), what stock 1.12 writes [R `scratch/dup-study/stock112.dis`]:

| pin | assignment field | GPIO when | set by |
|---|---|---|---|
| C3 (the sensed side; also IRQ3) | `0xEC09404D` bits 5:4 | 0 | `0x4012beec` sets 3 (IRQ3); a reset clears it; `0x40001c14` ORs only 0x0C (C2 = IRQ2) |
| D4 (the driven side; also the eMMC's DAT0 [I]) | `0xEC09404E` bits 5:4 (field 2) | 0 | the check clears it (`0x4012bde8`), `0x401328c4` sets 1 (eSDHC) or 3 (DSPI0) |
| E4 (the bus switch) | `0xEC094051` bits 3:2 | 0 | `0x401328c4` makes it a GPIO output once; low = the eMMC's side, high = the NOR's |

The model [R for the registers, I for the board]: port C bit 3 reads, on PPDSDR_C,
- C3 a GPIO input, D4 a GPIO output, E4 a GPIO output driven low: D4's output latch (the loop);
- C3 a GPIO input, anything else on the loop: 1 (the line pulled up, nothing driving it [I]);
- C3 a GPIO output: its own output latch;
- C3 not a GPIO (IRQ3): 0 (the pin is not read as GPIO [I]). Any constant fails stock's ten-pass check, which needs
  the input to follow D4 both ways.

The output latches (PODR) are kept here for ports C, D and E from their PODR, PPDSDR (write 1 sets) and PCLRR (write
0 clears) writes; the emulator's memory keeps only the last value written to each address. A machine resumed from a
snapshot never runs the check, and its latches are not known: `bus_known` stays False there until E4 is written.
"""

from __future__ import annotations

from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UcError

GPIO = 0xEC094000
PODR, PDDR, PPDSDR, PCLRR = 0x00, 0x0C, 0x18, 0x24
PORT_C, PORT_D, PORT_E = 2, 3, 4
PAR_C3, PAR_D4, PAR_E4 = 0xEC09404D, 0xEC09404E, 0xEC094051
C3, D4, E4 = 0x08, 0x10, 0x10
PULLED_UP = 1                                  # C3 as a GPIO input with nothing driving the loop [I]
LATCHED = (PORT_C, PORT_D, PORT_E)


def field(value: int, shift: int) -> int:
    """the 2-bit assignment field at SHIFT of one pin-assignment byte"""
    return (value >> shift) & 3


class Pins:
    """Port C/D/E output latches and the loop's state, read from the machine's memory as the instructions left it."""

    def __init__(self, uc, cold: bool) -> None:
        self.uc = uc
        self.podr = {p: 0 for p in LATCHED}
        self.e4_written = False
        self.cold = cold

    def byte(self, addr: int) -> int:
        try:
            return self.uc.mem_read(addr, 1)[0]
        except UcError:                       # a page no instruction touched yet: the reset value 0 [I]
            return 0

    def on_latch(self, port: int, kind: int, value: int) -> None:
        """a write to PODR (KIND 0), PPDSDR (write 1 sets) or PCLRR (write 0 clears) of PORT"""
        old = self.podr[port]
        if kind == PODR:
            new = value
        elif kind == PPDSDR:
            new = old | value
        else:
            new = old & value
        self.podr[port] = new & 0xFF
        if port == PORT_E:
            self.e4_written = True

    def c3_gpio(self) -> bool:
        return field(self.byte(PAR_C3), 4) == 0

    def c3_input(self) -> bool:
        return not self.byte(GPIO + PDDR + PORT_C) & C3

    def d4_driven(self) -> bool:
        return field(self.byte(PAR_D4), 4) == 0 and bool(self.byte(GPIO + PDDR + PORT_D) & D4)

    def e4_low_output(self) -> bool:
        return (field(self.byte(PAR_E4), 2) == 0 and bool(self.byte(GPIO + PDDR + PORT_E) & E4)
                and not self.podr[PORT_E] & E4)

    @property
    def bus_known(self) -> bool:
        """the switch's side is known: a cold machine, or E4 written since the model was installed"""
        return self.cold or self.e4_written

    def emmc_side(self) -> bool:
        """the shared bus switched to the eMMC (port E bit 4 a GPIO output, low). Unknown -> True (no claim)."""
        return self.e4_low_output() if self.bus_known else True

    def sense(self) -> tuple[int, str]:
        """-> (port C bit 3's level, why)"""
        if not self.c3_gpio():
            return 0, "C3 not a GPIO (0xEC09404D bits 5:4 = %d)" % field(self.byte(PAR_C3), 4)
        if not self.c3_input():
            return int(bool(self.podr[PORT_C] & C3)), "C3 a GPIO output"
        if not self.d4_driven():
            return PULLED_UP, "D4 not a GPIO output"
        if not self.e4_low_output():
            return PULLED_UP, "the bus on the NOR's side (or E4 not a low GPIO output)"
        return int(bool(self.podr[PORT_D] & D4)), "loop"


class HonestSdGate:
    """digikit's SdGate's place in `dspboot.prepare` (m.sdgate), with the DN2's pin rules (this module's text).

    `checks` lists each run of stock's ten-pass check as seen from the reads: (passes before it ended, why the last
    read did not follow, or 'loop'). `senses`, `sets`, `clears` keep digikit's counters' meaning."""

    def __init__(self, m, cold: bool = True) -> None:
        self.m = m
        uc = m.uc
        self.pins = Pins(uc, cold)
        self.sets = self.clears = self.senses = 0
        self.not_following: list[tuple[int, int, str]] = []    # (pc, D4 latch, why) of reads that did not follow
        self.reasons: dict[str, int] = {}

        def on_write(u, acc, addr, size, value, data):
            for i in range(size):
                a = addr + i
                b = (value >> (8 * (size - 1 - i))) & 0xFF
                kind, port = self._decode(a)
                if kind is None:
                    continue
                if port == PORT_D and kind == PPDSDR and b & D4:
                    self.sets += 1
                if port == PORT_D and kind == PCLRR and not b & D4:
                    self.clears += 1
                self.pins.on_latch(port, kind, b)

        def on_sense(u, acc, addr, size, value, data):
            self.senses += 1
            at = GPIO + PPDSDR + PORT_C
            level, why = self.pins.sense()
            self.reasons[why] = self.reasons.get(why, 0) + 1
            if why != "loop" and len(self.not_following) < 64:
                from unicorn.m68k_const import UC_M68K_REG_PC
                self.not_following.append((u.reg_read(UC_M68K_REG_PC), int(bool(self.pins.podr[PORT_D] & D4)), why))
            cur = u.mem_read(at, 1)[0] & ~C3
            u.mem_write(at, bytes([cur | (C3 if level else 0)]))

        uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=GPIO, end=GPIO + PCLRR + 0x0F)
        # PPDSDR_C alone, as digikit's SdGate (stock reads it with move.b): one byte below is PPDSDR_A, which stock
        # polls ~1 M times a boot at 0x400cf76e (its bit 4), and a wider range would run this hook on every poll
        uc.hook_add(UC_HOOK_MEM_READ, on_sense, begin=GPIO + PPDSDR + PORT_C, end=GPIO + PPDSDR + PORT_C)

    @staticmethod
    def _decode(addr: int) -> tuple[int | None, int]:
        off = addr - GPIO
        for kind in (PODR, PPDSDR, PCLRR):
            port = off - kind
            if port in LATCHED:
                return kind, port
        return None, 0

    @property
    def driven(self) -> int:
        """digikit's attribute: D4's output latch"""
        return int(bool(self.pins.podr[PORT_D] & D4))

    def summary(self) -> dict:
        return {"senses": self.senses, "sets": self.sets, "clears": self.clears, "reasons": dict(self.reasons),
                "not_following": [(hex(pc), d4, why) for pc, d4, why in self.not_following[:8]]}

    def __repr__(self) -> str:
        return "HonestSdGate(driven=%d sets=%d clears=%d senses=%d reasons=%s)" % (
            self.driven, self.sets, self.clears, self.senses, self.reasons)
