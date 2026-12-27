"""2026-11-26 (t9, the User's DN2 on lp7: track 9's DRUM KICK a continuous buzz that MUTE and [STOP] did not stop,
docs/design/machines/drum.md "A frame played twice"): our voices never take a note-on from a frame they have already played.

The DSP's per-block routine copies the ColdFire's last SPI frame from the receive page to 0x25c48c every block
(docs/research/sharc/link-research.md 3a), and our voices start a hit in every block whose copy has their note-on bit (TRIG_WORD's
high half, the frame's +34; a note-on is set in one frame only, measured: emu t9b). The receive page changes only
when an SPI transfer completes (SPI2's callback toggles its page word, docs/research/sharc/link-research.md 6a). So when the
ColdFire's pushes stop (stock skips the push while DSPI SR bit 28 is clear, 0x400cf966, with no timeout), every later
block copies the same frame again, and a note-on in it starts a new hit every block: the KICK retriggered at 1,500 Hz.

The guard, at PERC's entry (the first of our code a block, before every reader of TRIG_WORD: PERC, the sample
machines, RINGS, CZ, A2F): the frame copy's header (its first HEAD_WORDS words: the note, trigger, level, machine
and filter arrays) is compared with the last block's, and kept for the next. The same header again, with note-on
bits set on slots that play one of our machines (OURS_MASK, OURS_RANGE): those bits are cleared in the copy for this
block, so every reader of ours sees no new note. A real note-on is a one-frame pulse in a header that also carries
its note, so a frame equal to the last one is one the DSP has seen (the only real case it drops: the same slot
given the same note again in the very next frame, 0.67 ms after the first: the hit has started already). Stock's
slots and every other word are left as they are (stockout: with stock machines only, nothing changes).

Diagnostics (read only; L2 words in the Monomachine scratch, zeros at every DSP load):
  DROPS      blocks in which a note-on of ours was dropped (cumulative): 0 in normal play, 1,500 a second with
             the link stopped and a note-on frozen in the frame
  DROP_MASK  the last dropped bits (bit t: slot t)
  SAME       blocks whose header equalled the last block's (cumulative; idle frames count too: no notes, no knob)
  SPI_PAGE   SPI2's page word (DM 0x2c0450, stock's receive driver) as this block found it
  SPI_NEW    blocks that found it changed since the last block (an SPI frame arrived in between; an even number of
             arrivals reads as none)
  SPI_RUN    blocks in a row that found it unchanged; SPI_RUN_MAX the longest such run (no SPI frame for that long)
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from .dsl import Prog
from ..md import core as MDK

if TYPE_CHECKING:
    from ..voicechain.design import Right

FRAME = 0x25C48C                          # the frame copy (dnfw.perc.machines.FRAME)
TRIG_WORD = 0x25C4AC                      # its +32: high half the note-on bits (+34)
MACHINES = FRAME + 148                    # the machine type a slot, 16 bits (dnfw.waverider.frame.MACHINE)
HEAD_WORDS = 55                           # bytes 0..219: the 218-byte header and slot 0's first half
SPI_PAGE_DM = 0x2C0450                    # SPI2's receive page word (sw 0x1ca04a toggles it, 0x1ca020 reads it)

SCRATCH = 0x200A4000                      # dnfw.waverider.dsp.MNM_SCRATCH_L2 (perc.program.MNM_SCRATCH)
FRESH_OFF = 0x3200                        # in the scratch's free gap 0x31c4..0x33bc (dsp.regions)
HEAD = SCRATCH + FRESH_OFF                # HEAD_WORDS words: the last block's header
DROPS = HEAD + 4 * 56
DROP_MASK = DROPS + 4
SAME = DROPS + 8
SPI_PAGE = DROPS + 12
SPI_NEW = DROPS + 16
SPI_RUN = DROPS + 20
SPI_RUN_MAX = DROPS + 24
# 2026-11-26 (link-wd): the frame counter (csrc/stocklink skl_fill: the ColdFire's push count, 1..0xFFFF, in the frame's
# bytes 42..43, which stock never uses: docs/design/machines/drum.md "The frame counter"), and the release of our voices
CNT_WORD = FRAME + 40                     # the copy's +40: low half stock's gate-off mask, high half the counter (+42)
LAST_CNT = DROPS + 28                     # the counter the last block saw (0: none yet)
CNT_RUN = DROPS + 32                      # blocks in a row whose counter was the last block's (a frame seen already)
CNT_RUN_MAX = DROPS + 36
STALE = DROPS + 40                        # such blocks, cumulative
FADES = DROPS + 44                        # releases started (CNT_RUN reached T_BLOCKS)
FADE_MASK = DROPS + 48                    # slots of ours released: faded, then silent until their next note-on
IN_MASK = DROPS + 52                      # slots whose next note-on came this block: faded in over the block
FADE_G = DROPS + 56                       # float: the released slots' gain at the block's end (1.0 .. 0.0)
LK_N = DROPS + 60                         # blocks to the next link packet (the guard counts them down)
LK_DUE = DROPS + 64                       # 1: the next idle packet is the link's (dnfw.sampler.program tdm_tx clears it)
LK_EVERY = 64                             # (dnfw.sampler.machines.LK_EVERY)
FRESH_END = DROPS + 68
FRESH_BYTES = FRESH_END - HEAD
assert FRESH_OFF >= 0x31C4 and FRESH_OFF + FRESH_BYTES <= 0x33BC
T_BLOCKS = 48                             # 32 ms of blocks with no new frame: our voices released
FADE_BLOCKS = 15                          # ... faded out over 10 ms (a ramp a sample: no step)
BUFFERS = 0x254A60                        # 16 pointers: the voice slots' 32 floats (dnfw.filter2.design.BUFFERS)


def _inc(p: Prog, addr: int) -> None:
    """DM(addr) += 1. Clobbers R8, R12."""
    p.ld(8, addr)
    p.iconst(12, 1)
    p.iop(8, 8, "+", 12)
    p.st(addr, 8)


def _ours(p: Prog, ours_mask: int, ours_range: tuple[int, int]) -> None:
    """R7 |= R9 when the type in R1 is one of ours. Clobbers R2, R12, R13."""
    lo, hi = ours_range

    def low():                                 # under 32: its bit in OURS_MASK
        p.iconst(13, ours_mask)
        p.iconst(12, 0)
        p.iop(12, 12, "-", 1)                  # -type: a right shift by type
        MDK._shift_r(p, 13, 13, 12)
        p.iconst(12, 1)
        p.iop(2, 13, "AND", 12)

    def high():                                # 32 and up: in OURS_RANGE
        p.iconst(2, 0)
        if lo <= hi:
            p.iconst(12, lo)
            p.iop(13, 1, "-", 12)
            p.iconst(12, hi - lo)
            p.if_(13, "LE", 12, lambda: p.ifz(13, "GE", lambda: p.iconst(2, 1)), kind="i")
    p.iconst(12, 32)
    p.if_(1, "LT", 12, low, high, kind="i")
    p.ifz(2, "NE", lambda: p.iop(7, 7, "OR", 9))


def _ours_bits(p: Prog, ours_mask: int, ours_range: tuple[int, int]) -> None:
    """R7 = the slots playing one of our machines, bit 16 + t. Clobbers R0..R2, R7, R9, R11..R13, I0."""
    p.iconst(7, 0)
    p.iconst(9, 1 << 16)
    p.iconst(12, MACHINES)
    p.seti(0, 12)

    def pair():                                # a word: slot 2k's type in its low half, 2k + 1's in its high
        p.ldpost(0, 0)
        p.iconst(12, 0xFFFF)
        p.iop(1, 0, "AND", 12)
        _ours(p, ours_mask, ours_range)
        p.lsh(9, 9, 1)
        p.lsh(1, 0, -16)
        _ours(p, ours_mask, ours_range)
        p.lsh(9, 9, 1)
    p.loop_r(11, 8, pair)


def _ours_call(p: Prog, ours_mask: int, ours_range: tuple[int, int]) -> None:
    """_ours_bits as one leaf subroutine (2026-11-26, link-wd: three callers; the DSP upload's room). Clobbers what it
    does, and R12, I12"""
    p.call("fresh_ours", lambda: _ours_bits(p, ours_mask, ours_range))


def _drop(p: Prog, ours_mask: int, ours_range: tuple[int, int]) -> None:
    """R5 = TRIG_WORD with R6 its note-on bits (nonzero): clear ours in the copy, count it. Clobbers R0..R13, I0."""
    _ours_call(p, ours_mask, ours_range)       # R7: our slots' note-on bits (16 + t)
    p.iop(7, 7, "AND", 5)                      # ours that are set
    p.ifz(7, "NE", lambda: (p.iconst(12, -1), p.iop(12, 12, "XOR", 7), p.iop(5, 5, "AND", 12),
                            p.st(TRIG_WORD, 5), p.lsh(7, 7, -16), p.st(DROP_MASK, 7), _inc(p, DROPS)))


def _spi(p: Prog) -> None:
    """the SPI page word's diagnostics. Clobbers R0, R1, R8, R12."""
    p.ld(0, SPI_PAGE_DM)
    p.ld(1, SPI_PAGE)
    p.st(SPI_PAGE, 0)

    def same():
        _inc(p, SPI_RUN)
        p.ld(1, SPI_RUN_MAX)
        p.iop(1, 1, "MAX", 8)
        p.st(SPI_RUN_MAX, 1)

    def changed():
        _inc(p, SPI_NEW)
        p.iconst(8, 0)
        p.st(SPI_RUN, 8)
    p.if_(0, "EQ", 1, same, changed, kind="i")


def guard(p: Prog, ours_mask: int, ours_range: tuple[int, int]) -> None:
    """the frame guard, once a block at PERC's entry. Clobbers R0..R13, I0, I1."""
    p.comment("2026-11-26 (t9): a frame already played gives our voices no new note (dnfw.perc.fresh)")
    p.iconst(3, 0)                             # R3: the header's bits that differ from the last block's
    p.iconst(12, FRAME)
    p.seti(0, 12)
    p.iconst(12, HEAD)
    p.seti(1, 12)

    def word():
        p.ldpost(0, 0)
        p.ldi(1, 0, 1)
        p.iop(2, 0, "XOR", 1)
        p.iop(3, 3, "OR", 2)
        p.stpost(1, 0)
    p.loop_r(11, HEAD_WORDS, word)
    _counter(p)                                # R3 = 0 too when the frame counter is the last block's

    def stale():
        _inc(p, SAME)
        p.ld(5, TRIG_WORD)
        p.lsh(6, 5, -16)
        p.ifz(6, "NE", lambda: _drop(p, ours_mask, ours_range))
    p.ifz(3, "EQ", stale)
    _spi(p)
    _release(p, ours_mask, ours_range)
    _lk_tick(p)


def _lk_tick(p: Prog) -> None:
    """2026-11-26 (link-wd): every LK_EVERY blocks LK_DUE = 1: the sample machines' next idle packet on the TDM link is
    the guard's words (dnfw.sampler.program tdm_tx). Clobbers R0."""
    p.ld(0, LK_N)
    p.dec(0, 0)
    p.st(LK_N, 0)

    def due():
        p.iconst(0, LK_EVERY)
        p.st(LK_N, 0)
        p.iconst(0, 1)
        p.st(LK_DUE, 0)
    p.ifz(0, "LE", due)


def _counter(p: Prog) -> None:
    """2026-11-26 (link-wd): the frame counter (the copy's +42). Nonzero (a ColdFire that sends it) and the last block's:
    this block's frame is one already seen (the same push: the SPI page not renewed), whatever its header: R3 = 0 (the
    guard's 'equal'), CNT_RUN + 1, STALE + 1. A new one: CNT_RUN = 0. Zero (no counter: an older ColdFire or the
    service push): the header compare alone, as before. Clobbers R1, R4, R8, R12."""
    p.ld(4, CNT_WORD)
    p.lsh(4, 4, -16)

    def counted():
        p.ld(1, LAST_CNT)

        def seen():
            p.iconst(3, 0)
            _inc(p, STALE)
            _inc(p, CNT_RUN)
            p.ld(1, CNT_RUN_MAX)
            p.iop(1, 1, "MAX", 8)
            p.st(CNT_RUN_MAX, 1)

        def new():
            p.st(LAST_CNT, 4)
            p.iconst(8, 0)
            p.st(CNT_RUN, 8)
        p.if_(4, "EQ", 1, seen, new, kind="i")
    p.ifz(4, "NE", counted)


def _release(p: Prog, ours_mask: int, ours_range: tuple[int, int]) -> None:
    """2026-11-26 (link-wd): T_BLOCKS blocks in a row with no new frame (CNT_RUN, the counter's): every slot of ours is
    released (FADE_MASK: faded out over FADE_BLOCKS by fade(), then held silent). A released slot comes back at its
    next note-on in a new frame (IN_MASK: faded in over that block). Both masks only ever hold slots that play one of
    our machines in this block's frame (stock's slots are never touched). Only in those states is anything computed
    beyond two loads and a compare. Clobbers R0..R13, I0."""
    p.ld(0, CNT_RUN)
    p.iconst(12, T_BLOCKS)

    def long_stale():
        _ours_call(p, ours_mask, ours_range)
        p.lsh(7, 7, -16)
        p.ld(1, FADE_MASK)

        def start():                           # a release starts: full gain, counted
            p.fconst(2, 1.0)
            p.st(FADE_G, 2)
            _inc(p, FADES)
        p.ifz(1, "EQ", start)
        p.ld(1, FADE_MASK)
        p.iop(1, 1, "OR", 7)
        p.st(FADE_MASK, 1)

    def other():
        p.ld(1, FADE_MASK)
        p.ld(2, IN_MASK)
        p.iop(2, 1, "OR", 2)

        def held():                            # released slots: a new note-on brings one back; ours only
            _ours_call(p, ours_mask, ours_range)
            p.lsh(7, 7, -16)
            p.ld(5, TRIG_WORD)
            p.lsh(5, 5, -16)                   # this block's note-ons (a frame seen already has none of ours left)
            p.ld(1, FADE_MASK)
            p.iop(1, 1, "AND", 7)
            p.iop(5, 5, "AND", 1)              # released slots with a note-on
            p.iconst(12, -1)
            p.iop(12, 12, "XOR", 5)
            p.iop(1, 1, "AND", 12)
            p.st(FADE_MASK, 1)
            p.st(IN_MASK, 5)
        p.ifz(2, "NE", held)
    p.if_(0, "GE", 12, long_stale, other, kind="i")


def fade(p: Prog, right: Right | None = None) -> None:
    """2026-11-26 (link-wd): the release's gain, after every voice of ours rendered and FILTER 2 ran (wr_f2's exit,
    before stock's AMP loop: dnfw.filter2.program): each slot in FADE_MASK times a ramp from FADE_G down by
    1 / FADE_BLOCKS over the block (one step a sample, held at 0), each in IN_MASK times a ramp from 1/32 to 1 (then
    out of it). Nothing else is touched; with both masks 0 (always, while frames arrive) two loads and a test.
    RIGHT (a build with the stereo samples): a stereo voice's right block by the same ramp, its own copy of the loop.
    Clobbers R0..R13, I0, I1."""
    p.comment("2026-11-26 (link-wd): our released voices faded (dnfw.perc.fresh.fade)")
    p.ld(0, FADE_MASK)
    p.ld(1, IN_MASK)
    p.iop(2, 0, "OR", 1)

    def work():
        p.ld(4, FADE_G)                        # F4: g0, the gain the last block ended on
        p.fconst(12, 1.0 / FADE_BLOCKS)
        p.fop(5, 4, "-", 12)
        p.fconst(12, 0.0)
        p.fop(5, 5, "MAX", 12)                 # F5: g1, this block's end
        p.fconst(12, 0.5 / FADE_BLOCKS)
        p.if_(5, "LT", 12, lambda: p.fconst(5, 0.0))   # (the float steps' rounding left: exactly 0)
        p.st(FADE_G, 5)
        p.fop(6, 5, "-", 4)
        p.fconst(12, 1.0 / 32)
        p.fop(6, 6, "*", 12)                   # F6: the step a sample
        p.iconst(12, BUFFERS)
        p.seti(1, 12)
        p.iconst(9, 1)                         # R9: this slot's bit
        if right is not None:
            p.iconst(5, right.blocks)          # R5: this slot's right block

        def slot():
            p.ldpost(10, 1)                    # R10: the slot's buffer
            p.ld(0, FADE_MASK)
            p.iop(0, 0, "AND", 9)

            def ramp(g_reg: int, step_reg: int):
                def block(at_reg: int):
                    p.seti(0, at_reg)
                    p.fpass(7, g_reg)

                    def sample():
                        p.fop(7, 7, "+", step_reg)
                        p.ldi(8, 0, 0)
                        p.fop(8, 8, "*", 7)
                        p.stpost(0, 8)
                    p.loop_r(11, 32, sample)

                def run():
                    block(10)
                    if right is not None:
                        p.ld(0, right.mask)
                        p.iop(0, 0, "AND", 9)
                        p.ifz(0, "NE", lambda: block(5))
                return run

            def faded():
                ramp(4, 6)()

            def maybe_in():
                p.ld(0, IN_MASK)
                p.iop(0, 0, "AND", 9)

                def fade_in():
                    p.fconst(2, 0.0)
                    p.fconst(3, 1.0 / 32)
                    ramp(2, 3)()
                p.ifz(0, "NE", fade_in)
            p.ifz(0, "NE", faded, maybe_in)
            p.lsh(9, 9, 1)
            if right is not None:
                p.iconst(12, 4 * 32)
                p.iop(5, 12, "+", 5)
        p.loop_r(13, 16, slot)
        p.iconst(0, 0)
        p.st(IN_MASK, 0)
        p.ld(0, FADE_MASK)
        p.ifz(0, "EQ", lambda: (p.fconst(2, 1.0), p.st(FADE_G, 2)))   # nothing released: back to full gain
    p.ifz(2, "NE", work)
