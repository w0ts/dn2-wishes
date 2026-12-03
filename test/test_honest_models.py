"""The honest board models of nobs2 B0 (scripts/emulib/pins.py, esdhc_honest.py, uart8rx.py), each register access
made by a real ColdFire instruction in Unicorn so the models' hooks fire as they do under a firmware.

Needs the bench container (Unicorn and digikit's `emu` package): skipped elsewhere.
    python -m pytest test/test_honest_models.py
"""

from __future__ import annotations

import pathlib
import struct
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")

unicorn = pytest.importorskip("unicorn")
pytest.importorskip("emu.esdhc")

from unicorn.m68k_const import UC_CPU_M68K_CFV4E, UC_M68K_REG_D0  # noqa: E402

from emulib import esdhc_honest as H  # noqa: E402
from emulib import pins as P  # noqa: E402
from emulib import uart8rx as U  # noqa: E402
from emu import esdhc as E  # noqa: E402

CODE = 0x40000000
PAGE = 0x100000


class Machine:
    """what the models use of digikit's Machine: uc, ensure, mmio"""

    def __init__(self) -> None:
        self.uc = unicorn.Uc(unicorn.UC_ARCH_M68K, unicorn.UC_MODE_BIG_ENDIAN)
        self.uc.ctl_set_cpu_model(UC_CPU_M68K_CFV4E)     # as digikit's Machine
        self.pages: set[int] = set()
        self.mmio: dict[int, int] = {}
        for a in (CODE, P.GPIO, E.BASE, H.PPMSR0, U.UART8, U.DTCN0):
            self.ensure(a)

    def ensure(self, addr: int) -> None:
        page = addr & ~(PAGE - 1)
        if page not in self.pages:
            self.uc.mem_map(page, PAGE)
            self.pages.add(page)

    def run(self, code: bytes) -> int:
        self.uc.mem_write(CODE, code)
        self.uc.emu_start(CODE, CODE + len(code))
        return self.uc.reg_read(UC_M68K_REG_D0)

    def wb(self, addr: int, v: int) -> None:            # move.b #v,(addr).l
        self.run(struct.pack(">HHI", 0x13FC, v & 0xFF, addr))

    def wl(self, addr: int, v: int) -> None:            # move.l #v,(addr).l
        self.run(struct.pack(">HII", 0x23FC, v & 0xFFFFFFFF, addr))

    def rb(self, addr: int) -> int:                      # move.b (addr).l,d0
        return self.run(struct.pack(">HI", 0x1039, addr)) & 0xFF

    def rl(self, addr: int) -> int:                      # move.l (addr).l,d0
        return self.run(struct.pack(">HI", 0x2039, addr))


PPDSDR_C, PPDSDR_D, PCLRR_D = P.GPIO + P.PPDSDR + 2, P.GPIO + P.PPDSDR + 3, P.GPIO + P.PCLRR + 3
PDDR_D, PDDR_E, PCLRR_E, PPDSDR_E = P.GPIO + P.PDDR + 3, P.GPIO + P.PDDR + 4, P.GPIO + P.PCLRR + 4, \
    P.GPIO + P.PPDSDR + 4


def bus_to_emmc(m: Machine) -> None:
    """stock's 0x401328c4(0) and its init's pin writes"""
    m.wb(P.PAR_E4, 0)
    m.wb(PDDR_E, 0x10)
    m.wb(PCLRR_E, 0xEF)
    m.wb(0xEC09404E, 0x55)
    m.wb(0xEC094050, 0x04)
    m.wb(0xEC094054, 0x30)


def stock_check(m: Machine) -> int:
    """stock 1.12's 0x4012bddc after its bus select: -> 0 (the loop ran out: the card is there) or 1"""
    m.wb(0xEC09404E, m.rb(0xEC09404E) & 0xCF)
    m.wb(PDDR_D, m.rb(PDDR_D) | 0x10)
    for _ in range(10):
        m.wb(PPDSDR_D, 0x10)
        if not m.rb(PPDSDR_C) & 0x08:
            return 1
        m.wb(PCLRR_D, 0xEF)
        if m.rb(PPDSDR_C) & 0x08:
            return 1
    return 0


@pytest.fixture
def gate():
    m = Machine()
    m.sdgate = P.HonestSdGate(m, cold=True)
    return m


def test_check_passes_on_a_cold_boot(gate):
    gate.wb(P.PAR_C3, 0x0C)                              # stock's 0x40001c14: C2 = IRQ2, C3 a GPIO
    bus_to_emmc(gate)
    assert stock_check(gate) == 0
    assert gate.sdgate.reasons == {"loop": 20}


def test_check_fails_with_c3_left_on_irq3(gate):
    """the route without the reset, 2026-11-27: the host's init left 0xEC09404D = 0x3C"""
    gate.wb(P.PAR_C3, 0x3C)
    bus_to_emmc(gate)
    assert stock_check(gate) == 1
    assert gate.sdgate.not_following[0][2].startswith("C3 not a GPIO")


def test_check_fails_on_the_nor_side(gate):
    gate.wb(P.PAR_C3, 0x0C)
    bus_to_emmc(gate)
    gate.wb(PPDSDR_E, 0x10)                              # 0x401328c4(1): the NOR's side
    assert stock_check(gate) == 1


def test_check_fails_when_c3_is_an_output(gate):
    gate.wb(P.PAR_C3, 0x0C)
    gate.wb(P.GPIO + P.PDDR + 2, 0x08)
    bus_to_emmc(gate)
    assert stock_check(gate) == 1


# -- the eSDHC ------------------------------------------------------------------------------------------------------
IMAGE = bytes(range(256)) * 64                          # 16 KiB: sectors 0..31


@pytest.fixture
def mmc():
    m = Machine()
    m.sdgate = P.HonestSdGate(m, cold=True)
    m.esdhc = H.HonestEsdhc(m, card=E.Card(image=IMAGE), strict=True, drv_status=CODE + 0x8000)
    return m


def cmd(m: Machine, idx: int, arg: int = 0, flags: int = 0x001A0000) -> tuple[int, int]:
    """CMDARG, XFERTYP (index << 24 | FLAGS); -> (IRQSTAT, CMDRSP0), IRQSTAT then cleared (write 1 to clear)"""
    m.wl(E.BASE + E.CMDARG, arg)
    m.wl(E.BASE + E.XFERTYP, idx << 24 | flags)
    irq, r0 = m.rl(E.BASE + E.IRQSTAT), m.rl(E.BASE + E.CMDRSP0)
    m.wl(E.BASE + E.IRQSTAT, 0xFFFFFFFF)
    return irq, r0


def gate_on(m: Machine) -> None:
    m.wb(H.PPMCR0, H.ESDHC_SLOT)


def wait_busy(m: Machine) -> int:
    polls = 0
    while not m.rl(E.BASE + E.PRSSTAT) & H.DLSL0:
        polls += 1
        assert polls < 10
    return polls


def to_tran(m: Machine) -> None:
    gate_on(m)
    bus_to_emmc(m)
    m.wl(E.BASE + E.SYSCTL, E.RSTA)
    cmd(m, 0, 0, 0)
    irq, ocr = cmd(m, 1, 0x40FF8000, 0x00020000)
    assert ocr & 0x80000000
    cmd(m, 2, 0, 0x00090000)
    irq, r1 = cmd(m, 3, 0x00020000)
    assert irq & E.CC and (r1 >> 9) & 0xF == H.IDENT
    irq, r1 = cmd(m, 7, 0x00020000)
    assert (r1 >> 9) & 0xF == H.STBY and m.esdhc.state == H.TRAN


def test_gate_off_no_response(mmc):
    bus_to_emmc(mmc)
    irq, _ = cmd(mmc, 0, 0, 0)
    assert irq & H.CTOE and not irq & E.CC
    assert any(v["kind"] == "command with the eSDHC's clock gate off" for v in mmc.esdhc.violations)


def test_nor_side_no_response(mmc):
    gate_on(mmc)
    bus_to_emmc(mmc)
    mmc.wb(PPDSDR_E, 0x10)
    irq, _ = cmd(mmc, 0, 0, 0)
    assert irq & H.CTOE
    assert mmc.esdhc.violations[-1]["kind"] == "command with the card off the bus"


def test_identification_and_polled_reads(mmc):
    to_tran(mmc)
    assert not mmc.esdhc.violations
    irq, r1 = cmd(mmc, 6, 0x03B70100, 0x001B0000)        # BUS_WIDTH 4-bit, R1b: busy, polled
    assert wait_busy(mmc) == H.BUSY_POLLS - 1 and mmc.esdhc.state == H.TRAN
    mmc.wl(E.BASE + E.BLKATTR, 0x00020200)               # 2 blocks of 512
    irq, r1 = cmd(mmc, 18, 3, 0x003A0036)                # stock's CMD18 flags: AC12EN, BCEN, DTDSEL, MSBSEL
    assert (r1 >> 9) & 0xF == H.TRAN and mmc.esdhc.state == H.DATA
    got = bytearray()
    while mmc.rl(E.BASE + E.PRSSTAT) & E.BREN:
        got += struct.pack(">I", mmc.rl(E.BASE + E.DATPORT))
    assert bytes(got) == IMAGE[3 * 512:5 * 512]
    assert mmc.esdhc.state == H.TRAN and mmc.rl(E.BASE + E.IRQSTAT) & E.TC
    assert not mmc.esdhc.violations


def test_open_ended_read_needs_cmd12(mmc):
    to_tran(mmc)
    mmc.wl(E.BASE + E.BLKATTR, 0x00010200)
    cmd(mmc, 18, 0, 0x003A0032)                          # no AC12EN, no CMD23
    for _ in range(128):
        mmc.rl(E.BASE + E.DATPORT)
    assert mmc.esdhc.state == H.DATA
    irq, _ = cmd(mmc, 17, 0, 0x003A0010)
    assert irq & H.CTOE and mmc.esdhc.violations[-1]["kind"] == "command the card does not take in its state"
    irq, r1 = cmd(mmc, 12, 0, 0x001B0000)
    assert irq & E.CC and (r1 >> 9) & 0xF == H.DATA and mmc.esdhc.state == H.TRAN


def test_polled_write_with_cmd23(mmc):
    to_tran(mmc)
    cmd(mmc, 23, 1)
    mmc.wl(E.BASE + E.BLKATTR, 0x00010200)
    cmd(mmc, 25, 7, 0x003A0022)
    for i in range(128):
        mmc.wl(E.BASE + E.DATPORT, 0x01020304 + i)
    assert mmc.esdhc.state == H.PRG
    wait_busy(mmc)
    assert mmc.esdhc.state == H.TRAN
    assert mmc.esdhc.card.data_for(18, 7, 8) == bytes.fromhex("0102030401020305")


def test_command_while_busy_is_flagged(mmc):
    to_tran(mmc)
    cmd(mmc, 6, 0x03B90100, 0x001B0000)
    irq, r1 = cmd(mmc, 13, 0x00020000)                   # SEND_STATUS is taken while busy
    assert (r1 >> 9) & 0xF == H.PRG and not r1 & 0x100
    cmd(mmc, 16, 512)
    assert mmc.esdhc.violations[-1]["kind"] == "command while the card is busy (DAT0 low)"


def test_isr_ends_busy_at_once(mmc):
    to_tran(mmc)
    mmc.wl(E.BASE + E.IRQSIGEN, 0x00310003)              # stock's
    cmd(mmc, 6, 0x03B90100, 0x001B0000)
    assert mmc.esdhc.state == H.TRAN and mmc.rl(E.BASE + E.PRSSTAT) & H.DLSL0


def test_rsta_resets_the_controller_not_the_card(mmc):
    to_tran(mmc)
    mmc.wl(E.BASE + E.IRQSIGEN, 0x00310003)
    mmc.wl(E.BASE + E.SYSCTL, E.RSTA | 0x1058)
    assert mmc.rl(E.BASE + E.IRQSIGEN) == 0 and mmc.esdhc.state == H.TRAN


def test_wrong_state_in_identification(mmc):
    to_tran(mmc)
    irq, _ = cmd(mmc, 2, 0, 0x00090000)
    assert irq & H.CTOE


def test_resumed_machine_takes_everything():
    m = Machine()
    m.esdhc = H.HonestEsdhc(m, card=E.Card(image=IMAGE), strict=False, drv_status=CODE + 0x8000)
    irq, r1 = cmd(m, 18, 0, 0x003A0036)
    assert r1 == 0x900 and m.esdhc.violations and irq & E.CC


# -- UART8's receiver -----------------------------------------------------------------------------------------------
@pytest.fixture
def rx():
    m = Machine()
    m.mmio[U.USR] = 0x0D000000
    clock = {"t": 0}
    r = U.Uart8Rx(m, clock=lambda: clock["t"]).install()
    return m, r, clock


def test_keys_arrive_on_time(rx):
    m, r, clock = rx
    r.feed(1000, U.buttons(2, 0x10))
    assert not m.rb(U.USR) & U.RXRDY
    clock["t"] = 1000 + U.BYTE_TICKS
    assert m.rb(U.USR) & U.RXRDY and m.rb(U.URB) == 0x22
    assert not m.rb(U.USR) & U.RXRDY
    clock["t"] += U.BYTE_TICKS
    assert m.rb(U.URB) == 0x10


def test_overrun_loses_bytes_until_reset(rx):
    m, r, clock = rx
    r.feed(0, bytes(range(6)))
    clock["t"] = 10 * U.BYTE_TICKS
    usr = m.rb(U.USR)
    assert usr & U.OE and usr & U.FFULL and r.lost == [4, 5]
    assert [m.rb(U.URB) for _ in range(4)] == [0, 1, 2, 3]
    m.wb(U.UCR, U.UCR_RESET_ERR)
    assert not m.rb(U.USR) & (U.OE | U.RXRDY)
