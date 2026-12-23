"""Memory DMA channel pair MDMA1 on the DSP (2.0: the store probe measured it, load on use copies with it).

The DN2's measurements (docs/design/dsp-load/store-probe.md 5, build c6c429d8): stock uses no MDMA channel (the scan,
`scripts/mdma_scan.py`, and the DN2's read-back of MDMA1's CFG / STAT before every op); 64 KB DDR -> L2 in ONE transfer,
done in 667 us (one block) in the background, its setup 236 cycles.

DMA channel register blocks: the ADSP-2156x Hardware Reference (Rev 1.0) table 27-2, as digikit's tools/sharcimm.py lists
them (DMA_CHANNELS); the registers inside a block (DMA_REGS) and DMA_CFG / DMA_STAT's fields: ADI's own headers
(analogdevicesinc/openocd src/flash/nor/adsp/spi/adsp_regs_common.h; lnxdsp-u-boot adi_mdma.h: the destination enabled
first, then the source).
"""
from __future__ import annotations

DMA_CHANNELS = {
    0: (0x31022000, "SPORT0A"), 1: (0x31022080, "SPORT0B"), 2: (0x31022100, "SPORT1A"), 3: (0x31022180, "SPORT1B"),
    4: (0x31022200, "SPORT2A"), 5: (0x31022280, "SPORT2B"), 6: (0x31022300, "SPORT3A"), 7: (0x31022380, "SPORT3B"),
    8: (0x310A7000, "MDMA0 src"), 9: (0x310A7080, "MDMA0 dst"),
    10: (0x31023000, "SPORT4A"), 11: (0x31023080, "SPORT4B"), 12: (0x31023100, "SPORT5A"), 13: (0x31023180, "SPORT5B"),
    14: (0x31023200, "SPORT6A"), 15: (0x31023280, "SPORT6B"), 16: (0x31023300, "SPORT7A"), 17: (0x31023380, "SPORT7B"),
    18: (0x310A7100, "MDMA1 src"), 19: (0x310A7180, "MDMA1 dst"),
    20: (0x31026080, "UART0 TX"), 21: (0x31026000, "UART0 RX"), 22: (0x3102D000, "SPI0 TX"), 23: (0x3102D080, "SPI0 RX"),
    24: (0x3102D100, "SPI1 TX"), 25: (0x3102D180, "SPI1 RX"), 26: (0x3102D200, "SPI2 TX"), 27: (0x3102D280, "SPI2 RX"),
    30: (0x30FFF000, "LP0"), 34: (0x31026180, "UART1 TX"), 35: (0x31026100, "UART1 RX"), 36: (0x30FFF080, "LP1"),
    37: (0x31026280, "UART2 TX"), 38: (0x31026200, "UART2 RX"),
    39: (0x3109A000, "MDMA2 src"), 40: (0x3109A080, "MDMA2 dst"), 43: (0x3109B000, "MDMA3 src"), 44: (0x3109B080, "MDMA3 dst"),
}
DMA_REGS = {"DSCPTR_NXT": 0x00, "ADDRSTART": 0x04, "CFG": 0x08, "XCNT": 0x0C, "XMOD": 0x10, "YCNT": 0x14, "YMOD": 0x18,
            "DSCPTR_CUR": 0x24, "DSCPTR_PRV": 0x28, "ADDR_CUR": 0x2C, "STAT": 0x30, "XCNT_CUR": 0x34, "YCNT_CUR": 0x38}

# DMA_CFG: EN bit 0, WNR bit 1 (1: the channel writes memory), PSIZE bits 4..6 (2: 4 bytes), MSIZE bits 8..10 (5: 32 bytes),
# FLOW bits 12..14 (0: STOP), INT bits 20..21 (0: never), TWOD bit 26. DMA_STAT: IRQDONE bit 0, IRQERR bit 1, PIRQ bit 2
# (each written 1 to clear), RUN bits 8..10 (0: idle or stopped)
CFG_EN, CFG_WNR, CFG_TWOD = 1, 1 << 1, 1 << 26
CFG_PSIZE4, CFG_MSIZE32 = 2 << 4, 5 << 8
CFG_SRC = CFG_EN | CFG_PSIZE4 | CFG_MSIZE32                 # 0x521: reads memory, 4-byte bus, 32-byte bursts, STOP, no interrupt
CFG_DST = CFG_SRC | CFG_WNR                                 # 0x523
STAT_IRQDONE, STAT_IRQERR, STAT_RUN, STAT_W1C = 1, 1 << 1, 0x700, 0x7
BURST = 32                                                  # bytes an element (MSIZE 32): addresses and lengths on 32 B

MDMA = 1                                                    # the pair used: MDMA1 (DMA 18 source, 19 destination)
SRC_CH, DST_CH = DMA_CHANNELS[18][0], DMA_CHANNELS[19][0]
assert DMA_CHANNELS[18][1] == f"MDMA{MDMA} src" and DMA_CHANNELS[19][1] == f"MDMA{MDMA} dst"


def reg(ch: int, name: str) -> int:
    return ch + DMA_REGS[name]


Line = tuple  # (label | None, text, target | None)


def setup_1d(src: str, dst: str, nbytes: str, scratch: str) -> list[Line]:
    """MDMA1 started: SRC -> DST, NBYTES (a multiple of BURST; registers), one row: the status cleared, source and
    destination set, the destination enabled, then the source (the store probe's order, measured on the DN2). R9 and
    SCRATCH; SRC, DST, NBYTES kept"""
    return [(None, f"R9 = {STAT_W1C:#x};", None), (None, f"DM({reg(DST_CH, 'STAT'):#x}) = R9;", None),
            (None, f"DM({reg(SRC_CH, 'STAT'):#x}) = R9;", None),
            (None, f"{scratch} = LSHIFT {nbytes} BY -5;", None),                  # elements of BURST bytes
            (None, f"DM({reg(SRC_CH, 'ADDRSTART'):#x}) = {src};", None), (None, f"DM({reg(SRC_CH, 'XCNT'):#x}) = {scratch};", None),
            (None, f"R9 = {BURST};", None), (None, f"DM({reg(SRC_CH, 'XMOD'):#x}) = R9;", None),
            (None, f"DM({reg(DST_CH, 'ADDRSTART'):#x}) = {dst};", None), (None, f"DM({reg(DST_CH, 'XCNT'):#x}) = {scratch};", None),
            (None, f"DM({reg(DST_CH, 'XMOD'):#x}) = R9;", None),
            (None, f"R9 = {CFG_DST:#x};", None), (None, f"DM({reg(DST_CH, 'CFG'):#x}) = R9;", None),
            (None, f"R9 = {CFG_SRC:#x};", None), (None, f"DM({reg(SRC_CH, 'CFG'):#x}) = R9;", None)]


def off() -> list[Line]:
    """both channels off (CFG 0). R9"""
    return [(None, "R9 = 0;", None), (None, f"DM({reg(SRC_CH, 'CFG'):#x}) = R9;", None),
            (None, f"DM({reg(DST_CH, 'CFG'):#x}) = R9;", None)]


def busy_test(scratch: str, label_busy: str) -> list[Line]:
    """JUMP LABEL_BUSY when either channel is enabled or running (another user: refused, never touched). R9, SCRATCH"""
    return [(None, f"R9 = DM({reg(SRC_CH, 'CFG'):#x});", None), (None, f"{scratch} = DM({reg(DST_CH, 'CFG'):#x});", None),
            (None, f"R9 = R9 OR {scratch};", None), (None, f"{scratch} = {CFG_EN};", None),
            (None, f"R9 = R9 AND {scratch};", None), (None, "IF NE JUMP {t};", label_busy),
            (None, f"R9 = DM({reg(SRC_CH, 'STAT'):#x});", None), (None, f"{scratch} = DM({reg(DST_CH, 'STAT'):#x});", None),
            (None, f"R9 = R9 OR {scratch};", None), (None, f"{scratch} = {STAT_RUN};", None),
            (None, f"R9 = R9 AND {scratch};", None), (None, "IF NE JUMP {t};", label_busy)]
