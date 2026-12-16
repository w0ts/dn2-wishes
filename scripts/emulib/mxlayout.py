"""The matrix's state (csrc/matrix/matrix.c struct mx_state) as a build lays it out, from its magic (2026-11-21).

MX_MAGIC is 'MX' << 16 | sizeof(struct mx_state). The size depends on two build switches: DN2_ROUTE8 (a route 8 bytes
in place of 12) and DN2_LFO4 (env_out's rows 40 words in place of 30). Each pair gives a different size, so the magic
says which layout a run's MX_RAM holds; the harnesses read offsets from here instead of hard-coding them.
(2026-12-02, cpusafe 3a) env_out's rows 8 words a voice, 16-byte aligned (lfo_w 8); (2026-12-02, sram-p0) env_out
moved to on-chip SRAM (lfo_w 0: env_out_at() gives its address) and each track's live table copied to SRAM for the
frame: the build's layout since; the others are kept for older snapshots. (2026-12-02, round 2 B) those copies moved
from O / P0 to the mode-keyed homes (csrc/include/sram_pool.h MK; emu_matrix.mk_armed), the envelopes (struct
mx_state's env) to P0: the struct keeps their place, so its size and these offsets are unchanged.

    from emulib import mxlayout
    L = mxlayout.of_magic(m.long(MX_RAM))      # -> Layout, or ValueError for a size no build makes
    tab = MX_RAM + L.tab + L.tab_b * (2 * t + live)
"""

from __future__ import annotations

from typing import NamedTuple

SLOTS = 16                          # (2026-11-30, the User: 16 route slots, was 23)
HEAD = 720                          # magic .. e2_locked, padded: tab[16][2] starts here (both switches)
ROW_B = 2 * 16 * 101                # scratch, e2row: 16 rows of 101 cells


class Layout(NamedTuple):
    entry: int                      # a route's bytes: 12, or 8 (DN2_ROUTE8)
    lfo_w: int                      # env_out's words a voice: 8 (2026-12-02, aligned 16), or 30 / 40 (older builds)
    tab_b: int                      # struct mx_tab's bytes
    env2: int                       # its ENV2 knobs (7 bytes), then mute1
    e2w: int                        # its ENV2 knob cells (8 u16)
    nx1: int                        # its first routes' words (3 s32)
    tab: int                        # offsets in struct mx_state
    none: int
    env_out: int
    scratch: int
    e2row: int
    iroute: int
    size: int
    l4: int = -1                    # (2026-12-06, lfo4) the voices' 4th LFOs (16 x 64 B, aligned 16), -1: an older build


EO_SRAM = 0x80001010                # (2026-12-02, sram-p0) env_out in on-chip SRAM (csrc/include/sram_pool.h SP_EO)
TAB_O, TAB_P0 = 0x80001210, 0x8000F990   # ... (sram-p0 builds only) each track's live table's SRAM copy: tracks 0..8
                                    # in O, 9..15 in P0; (round 2 B) in the mode-keyed homes instead
KROW_SRAM, KROW_CELLS = 0x80005F50, 40   # ... each voice's knob row (ENV2 0-7, inserts 8-21, FILTER 2 22-35, SPREAD 36,
                                    # sink 37): the frame's scratch in the DSP frame (F), valid only inside mx_eval


def env_out_at(L: "Layout", mx_ram: int) -> int:
    """the address of env_out's first word: MX_RAM + L.env_out, or SRAM (sram-p0: lfo_w 0)"""
    return EO_SRAM if L.lfo_w == 0 else mx_ram + L.env_out


def tlive_at(t: int) -> int:
    """(sram-p0 builds only) track T's live table's SRAM copy, the one the frame reads (the master stays at L.tab);
    (round 2 B) the copies are in the armed mode-keyed home (emu_matrix.mk_armed), or the frame reads the masters"""
    return TAB_O + 228 * t if t < 9 else TAB_P0 + 228 * (t - 9)


L4_B = 16 * 64                      # (2026-12-06, csrc/matrix/matrix.c struct mx_l4 l4[16]: 64 bytes a voice)


def layout(entry: int, lfo_w: int, l4: bool = True) -> Layout:
    """LFO_W 0: (2026-12-02, sram-p0) env_out (SRAM, EO_SRAM; rows of 8 words), the scratch row and the knob rows
    (SRAM, KROW_SRAM: the frame's scratch, KROW_CELLS cells a voice) not in struct mx_state: L.env_out, L.scratch,
    L.e2row -1"""
    tab_b = SLOTS * entry + 8 + 16 + 12
    none = HEAD + 32 * tab_b
    env_out = none + tab_b
    if lfo_w == 8:                  # (2026-12-02) env_out aligned 16, the struct's size a multiple of 16
        env_out = (env_out + 15) & ~15
    scratch = env_out + 4 * 16 * lfo_w
    e2row = scratch + ROW_B
    iroute = e2row + ROW_B
    if lfo_w == 0:                  # (sram-p0) env_out, the scratch row and the knob rows all out of the struct
        env_out = scratch = e2row = -1
        iroute = none + tab_b
    size = iroute + 32
    if lfo_w == 8:
        size = (size + 15) & ~15
    l4_at = -1
    if l4:                          # (2026-12-06) l4[16] aligned 16 after iroute: the struct's size a multiple of 16
        l4_at = (size + 15) & ~15
        size = l4_at + L4_B
    return Layout(entry, lfo_w, tab_b, SLOTS * entry, SLOTS * entry + 8, SLOTS * entry + 24, HEAD, none, env_out,
                  scratch, e2row, iroute, size, l4_at)


ALL = {lay.size: lay for lay in (layout(e, w, k) for e in (12, 8) for w in (0, 8, 30, 40) for k in (True, False))}
assert len(ALL) == 16, "every switch pair (with and without the 4th LFOs' block) a different size"
assert layout(12, 30).env_out == 0x2034 and layout(12, 30).nx1 == 216, "the 12-byte layout (16 slots; 23: 0x2B08, 300)"
assert layout(12, 8, False).env_out == 0x2040 and layout(12, 8, False).size == 15264, "the packed rows (15264 B)"
assert layout(12, 0, False).size == 8276 and layout(12, 0).iroute == 8244, "sram-p0: env_out, the rows in SRAM (8276 B)"
assert layout(12, 0).size == 9312 and layout(12, 0).l4 == 8288, "lfo4: l4[16] at 8288 (the build of 2026-12-10: 9312 B)"


def of_size(size: int) -> Layout:
    if size not in ALL:
        raise ValueError(f"struct mx_state of {size} bytes: no layout of this tree's (known: {sorted(ALL)})")
    return ALL[size]


def of_magic(magic: int) -> Layout:
    if magic >> 16 != 0x4D58:
        raise ValueError(f"no matrix state (magic {magic:#010x})")
    return of_size(magic & 0xFFFF)
