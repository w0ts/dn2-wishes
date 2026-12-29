"""The Digitakt II's sample machines on the DN2 (docs/design/sampling/sampler.md): what they are and
where their controls sit.

The machines are the DT2's own -- ONESHOT, WERP, STRETCH, REPITCH, GRID, in the DT2's
MACHINE SEL order (DT2 1.17 MAIN OS, the list at 0x4020f430) -- as machine types 8..12
of the DN2. Their controls and ranges are read from the DT2's parameter descriptors
(0x401ebb7c.., docs/design/sampling/dt2-port-map.md); the DSP code is our own (dnfw.sampler.program),
since the DT2's is built around its own engine.

Like every machine of ours, a sample machine's controls are WaveTone records: their
values travel in the frame like any machine parameter, and are p-lockable, LFO
destinations, and saved with the sound. Each control is placed on a record whose range
and default suit it (a DT2 default of "full" on a record whose default is its top).
"""

from __future__ import annotations

FIRST_TYPE = 8
# types 8..13 (v0.19: SLICE); v0.44: BOUNCE, type 17 (14..16 are the Monomachine's): to the DSP
# it is STRETCH on its track's recorder buffer (BUF_*, below); the ColdFire's own machine
# v0.49 FLEX (docs/design/sampling/flex-design.md) takes BOUNCE's type 17: every table already covers it (v0.44's
# freeze was a new type a table missed), and an old project's BOUNCE track opens as a FLEX track
# (the same records: BUF, SRC, R.LEN; recorder trigs in the lock store's record 202)
NAMES = ("ONESHOT", "WERP", "STRETCH", "REPITCH", "GRID", "SLICE", "FLEX")
SHORT = ("ONE", "WRP", "STRE", "RPI", "GRD", "SLC", "FLX")
BOUNCE_TYPE = 17
FLEX_TYPE = BOUNCE_TYPE
# v0.45 (owner, 2026-11-08): listed again: v0.44's freeze on picking it (wr_label, pages.py) is
# fixed, and the gate's `machines` step picks every row of the real list. False hides it
# (still built: its type, pages and DSP path stay, so a project that holds it loads)
# v0.47 (owner, 2026-11-09): hidden again, to be redesigned ("pull it out for now, without
# breaking or affecting anything else"): only MACHINE SEL's row goes; a project holding a
# BOUNCE track loads and plays as on v0.46 (the gate's `machines` power-on still boots one)
BOUNCE_LISTED = True                      # v0.49: FLEX, listed (the name kept for the tables that read it)
TYPE_OF = {n: FIRST_TYPE + k for k, n in enumerate(NAMES[:6])} | {"FLEX": FLEX_TYPE, "BOUNCE": FLEX_TYPE}
TYPES = tuple(TYPE_OF[n] for n in NAMES)  # in NAMES' order
ENGINED = NAMES                           # the machines this build renders (v0.15: all five)

# record id -> (frame slot, low, top): value = clamp((word >> 8) - low, 0, top)
RECORDS = {238: (25, 4, 120), 254: (41, 0, 127), 256: (43, 0, 144), 239: (26, 0, 120),   # v0.44: SAMP to 144 (BOUNCE's buffers, below); the knob stays 0..127
           258: (45, 0, 127), 257: (44, 0, 127), 241: (30, 0, 127), 260: (47, 0, 127),
           # v0.15, the time machines: BARS on PD1 (0..100, default 50: 1 bar), SEG on TUN2
           # (default 60: 16 segments), MODE on DEC (default 127: FWD)
           240: (29, 0, 100), 242: (31, 4, 120), 255: (42, 0, 127),
           # the recorder (page 3, v0.15): ARM on TBL1 (0/1), DEST on MOD (0..3), THRES on
           # WAV2, SRC on DRIF, R.LEN on ATK, CHAN on TYPE (0..2), R.STRT on TBL2 -- all default 0
           247: (27, 0, 1), 248: (37, 0, 3), 243: (32, 0, 120), 252: (38, 0, 127), 253: (40, 0, 127),
           259: (46, 0, 2), 251: (33, 0, 1),
           244: (35, 0, 7),                  # v0.44 BOUNCE's BUF: buffer 1..8 (PERC's slot 35, free here)
           261: (48, 0, 127)}                # 2026-12-25 SLICE's and GRID's OCT (MAST, default 64; OCT_TAG below)

# the eight controls each machine shows, in page order A..H: (record, short, long)
PAGES = {        # v0.15: the DT2's own SRC layout -- A TUNE, B PLAY, C (empty), D SAMP on top
    "ONESHOT": ((238, "TUNE", "Tune"), (254, "PLAY", "Play Mode"), (0, "-", "Unused"),
                (256, "SAMP", "Sample Slot"), (239, "STRT", "Start"), (258, "LEN", "Length"),
                (257, "LOOP", "Loop Pos"), (241, "LEV", "Sample Level")),
    "WERP": ((238, "TUNE", "Tune"), (254, "PLAY", "Play Mode"), (0, "-", "Unused"),
             (256, "SAMP", "Sample Slot"), (242, "SEG", "Segment Size"), (255, "MODE", "Segment Mode"),
             (240, "BARS", "Bars"), (241, "LEV", "Sample Level")),
    "STRETCH": ((238, "TUNE", "Tune"), (254, "PLAY", "Play Mode"), (261, "ALGO", "Algorithm"),
                (256, "SAMP", "Sample Slot"), (239, "STRT", "Start"), (258, "LEN", "Length"),
                (240, "BARS", "Bars"), (241, "LEV", "Sample Level")),
    # v0.49 FLEX: ONESHOT's page with the slot's place taken by BUF (which buffer, 1..8)
    "FLEX": ((238, "TUNE", "Tune"), (254, "PLAY", "Play Mode"), (0, "-", "Unused"),
             (244, "BUF", "Buffer"), (239, "STRT", "Start"), (258, "LEN", "Length"),
             (257, "LOOP", "Loop Pos"), (241, "LEV", "Sample Level")),
    "REPITCH": ((0, "-", "Unused"), (254, "PLAY", "Play Mode"), (0, "-", "Unused"),
                (256, "SAMP", "Sample Slot"), (239, "STRT", "Start"), (258, "LEN", "Length"),
                (240, "BARS", "Bars"), (241, "LEV", "Sample Level")),
    "GRID": ((238, "TUNE", "Tune"), (254, "PLAY", "Play Mode"), (261, "OCT", "Base Octave"),
             (256, "SAMP", "Sample Slot"), (257, "SLCE", "Slice Select"), (260, "LEN", "Slice Length"),
             (239, "GRID", "Slice Grid"), (241, "LEV", "Sample Level")),
    # v0.19, the DT2's SLICE (OS 1.15+): the sample's own slices (dn2samples.py makes them)
    "SLICE": ((238, "TUNE", "Tune"), (254, "PLAY", "Play Mode"), (261, "OCT", "Base Octave"),
              (256, "SAMP", "Sample Slot"), (257, "SLCE", "Slice Select"), (260, "LEN", "Slice Length"),
              (0, "-", "Unused"), (241, "LEV", "Sample Level")),
}
# how page.c draws each control (v0.15, after the DT2's widgets)
WIDGETS = {238: "bipolar", 254: "play", 260: "knob", 256: "samp", 239: "knob", 258: "knob",
           257: "knob", 241: "fader", 242: "seg", 255: "play", 240: "bars",
           244: "knob",                           # v0.44 BOUNCE: BUF 1..8 as a knob
           261: "oct"}                            # 2026-12-25 SLICE, GRID: the base octave's C, in a box; STRETCH: ALGO's name, without one
# what each control's value means here
TUNE_REC, PLAY_REC, SAMP_REC, LEV_REC = 238, 254, 256, 241
BUF_REC = 244                              # v0.44 BOUNCE: its buffer (0..7 -> BUF 1..8)
OCT_REC = 261                              # 2026-12-25 SLICE, GRID: the note of the first slice (oct_base, below)
STRT_REC, LEN_REC, LOOP_REC = 239, 258, 257
GRID_REC, SLICE_REC, SLEN_REC = 239, 257, 260
BARS_REC, SEG_REC, MODE_REC = 240, 242, 255
# 2026-12-25 (the User), STRETCH's ALGO (dnfw.sampler.stretch), knob C: OCT's record and slot. A word counts only as this knob writes it,
# its place here in the high byte and ALGO_MARK (not OCT_TAG) in the low one; every other word (an older project's, SLICE's OCT) is the
# first. The names are here alone (the ColdFire's come from this table)
ALGO_REC = OCT_REC
ALGOS = ("SMOOTH", "BEATS", "PADS", "HITS", "ONSET")     # (2.1.1: HITS and ONSET, docs/design/sampling/stretch-capicola.md section 15; new ones go last)
ALGO_MARK = 0x5B


def algo_word(name: str) -> int:
    return ALGOS.index(name) << 8 | ALGO_MARK


CFAD_REC = 260                                     # ONESHOT's crossfade (v0.14; off the page from v0.15,
                                                   # whose C is the DT2's empty box; GRID's LEN is the same record)
# v0.18, the DT2's own (its OS 1.17 descriptors and formatters, dt2-coldfire-werp.md):
# BARS 1, 2, 4, 8 (default 4); WERP's SEG a segment's length, 1/32, 1/16, 1/8 of a bar
# (default 1/16), so the sample is (32 >> SEG) << BARS segments. The thresholds put
# the records' defaults (BARS 50, SEG 60) on the DT2's. Seven thresholds each, as the
# ColdFire's tables have room for, the unused ones past any value (255).
BARS = (1, 2, 4, 8)                                # BARS 0..100 in four: 0..12, 13..37, 38..62, 63..
BARS_STEPS = (13, 38, 63, 255, 255, 255, 255)
# 2026-12-25 (the User), STRETCH's and REPITCH's BARS 16 and 32: 8's value (75) with a mark in the low byte. The mark counts in 8's
# zone alone (63..100: an LFO over a marked value keeps the mark, csrc/sampler/link.c smp_lfo_fix), any other low byte is 8 bars
# as before, WERP plays a marked word as 8, and so does an older build, which reads the high byte alone. No knob wrote a low byte
# here before (the emulator, scripts/emu_bars16.py today); the marks are odd and no third of a unit, so neither a 14-bit NRPN
# (even) nor a fine step makes one
BARS_LONG = (16, 32)
BARS_TOP = 75                                      # the value the knob writes for 8 bars
BARS_MARKS = (0xA5, 0x5B)                          # 16, 32
BARS_WORDS = tuple(BARS_TOP << 8 | m for m in BARS_MARKS)
BARS_LONG_ON = ("STRETCH", "REPITCH")


def bars_of(word: int, name: str) -> int:
    """the bars machine NAME plays for BARS' whole word, as the DSP and the ColdFire read it"""
    index = sum((word >> 8) >= s for s in BARS_STEPS)
    if name in BARS_LONG_ON and index == len(BARS) - 1 and word & 0xFF in BARS_MARKS:
        return BARS_LONG[BARS_MARKS.index(word & 0xFF)]
    return BARS[index]

SEGS = (32, 16, 8)                                 # 1/32, 1/16, 1/8 of a bar: SEG 0..120 in three
SEG_STEPS = (40, 80, 255, 255, 255, 255, 255)
PLAY_MODES = ("REV", "REVL", "FWDL", "FWD")        # PLAY 0..127 in four, FWD at its default (top)
GRIDS = (4, 8, 16, 32, 64)                         # GRID 0..120 in five
LEV_UNITY = 100                                    # LEV 100 plays the sample at its level

# -- the sample pool, in the DSP's DDR (docs/design/sampling/sampler.md) -------------------------------------
POOL_MAGIC = 0x31504D53                    # 'SMP1'
POOL_SLOTS = 128
ENTRY_WORDS = 4                            # data address, frames, rate (float), format
FMT_F32, FMT_I16 = 0, 1
FMT_I16S = 2                               # 2026-12-24, stereo: a word a frame, L int16 low, R high (sampler.pair)
MAX_SLICES = 64                            # v0.19, SLICE: the format word's bits 8..15, the DT2's 64
NAMES_OFFSET = 8 + POOL_SLOTS * ENTRY_WORDS * 4      # 2056: the names, which only the ColdFire reads
NAME_BYTES = 8                             # seven characters and a NUL
DATA_OFFSET = 0x1000                       # the frames start here (the header is 3,080 bytes)

# -- the sample link (docs/design/sampling/sampler.md) ---------------------------------------------------------
# v0.14..v0.19 also sent packets in the frame's words 2650 + 2k: those are the DSP's
# per-track routing (docs/research/sharc/link-research.md, "Who sets the two tables"), not spare, and
# writing them made the stock voices buzz. v0.20 sends everything over the TDM link.
LINK_SEED = 0x1D0F
LINK_WORDS = 6                             # 24 bytes of pool a packet
POOL_DDR = 0x84000000                      # the pool's DSP DDR address (dnfw.waverider.dsp.SMP_POOL_DDR; here so a
                                           # tool that only reads the DN2 needs no MD ROM: scripts/loader_read.py)
POOL_BYTES = 400 << 20                     # the pool's extent in DSP DDR: 400 MB from SMP_POOL_DDR (v0.22; 128 MB v0.16..v0.21)
RAM_PROVEN = 128 << 20                     # what ran on the instrument before v0.22: the pool loads past it only
                                           # once the DSP's RAM check (CMD_PROBE) has passed this power-on
POOL_WORDS = POOL_BYTES // 4
MIRROR = 0x46B00000                        # the ColdFire's copy of the pool (RAM above BSS)
MIRROR_BYTES = 0x00500000                  # 5 MB, to 0x47000000 (nothing of anyone's above it)

# -- the recorder (docs/design/sampling/sampler.md) ---------------------------------------------------------
# v0.15: the recorder is driven by the ColdFire (its RECORDER page, YES, ARM), through a
# command block in the pool that the sample link writes; it is not a sound parameter,
# so nothing about it is saved with a sound. Its settings are on the page's records:
REC_FIRST = 123                            # slots 123..126 (SAMP 124..127) are the DSP's own
REC_SLOTS = 4
USER_SLOTS = 122                           # what the host tool may fill (SAMP 1..122)
REC_OFFSET = 96 << 20                      # their frames: 96..128 MB into the pool (v0.16)
REC_SLOT_SHIFT = 23                        # 8 MB a slot
REC_FRAMES = 66 * 48000                    # the DT2's maximum: 66 s of int16 at 48 kHz (v0.16)
# v0.22: the recordings' area is the pool's last 32 MB, shared: a recording goes where the
# ColdFire finds room (link.c's smp_rec_place), at REC_OFFSET + 512 u, into any slot
REC_END = 128 << 20                        # v0.22: the recordings' area stays 96..128 MB (proven RAM)
# v0.23: the slices made on the instrument, a table of SLICE_MAX (start, end, loop) per
# slot, in the recordings' area's last 128 KB (proven RAM; loaded at power-on like the rest)
SLICE_TABLE_BYTES = 768                    # 64 x 12
SLICE_AREA = REC_END - (128 << 10)
# v0.26: the tables the ColdFire sends at power-on (the Machinedrum's and the Monomachine's,
# from the owner's firmware files: dnfw.md.core.tables_bytes), in the 512 KB before the slice
# area; READY (that range's last 512 bytes) holds TABLE_MAGIC once every chunk checked out
TABLE_ROOM = 512 << 10
TABLE_AREA = SLICE_AREA - TABLE_ROOM
TABLE_READY = SLICE_AREA - 512
TABLE_MAGIC = 0x4D4E5442                   # "BTNM" in memory
# 2026-11-12 (JUNO silent on the first boot after a flash, playing after a power-off): READY's second word, the
# checksum of the bytes the ColdFire shipped (table_sum, link.c's checksum). The ready word is in the pool's DDR and
# nothing clears it: a restart that keeps DDR (the restart after a flash: assumed, not verified) left the build
# before's magic there, and the new DSP decoded the old build's tables at once, before the ColdFire sent its own,
# then never again. With the sum the DSP decodes only this build's tables: another build's word never matches.
TABLE_SUM_AT = 4                           # its offset from TABLE_READY
TABLE_LOAD = 0x47000000                    # their bytes in the ColdFire's RAM (a CODE chunk): magic, length, data


def table_sum(data: bytes) -> int:
    """the shipped tables' checksum, as csrc/sampler/link.c's checksum() computes it over TABLE_LOAD's data"""
    a, b = 1, 0
    for x in data:
        a = (a + x) & 0xFFFFFFFF
        b = (b + a) & 0xFFFFFFFF
    return ((b << 16) ^ a) & 0xFFFFFFFF
# 2026-11-16 (PARA as one voice, csrc/para/one.c, docs/design/dsp-load/paraphonic-onevoice.md): the chords the DSP renders on their
# leader slot, a row of PV_ROW_WORDS words a slot (one.h), sent by the TDM link, after the slice tables in the slice
# area's unused 32 KB (no load, page job or recording writes there: pools.c, smp_rec_place stop at TABLE_AREA). DDR
# keeps it across a DSP restart: the DSP zeroes it at its first block (dnfw.engines.analog2.para), before the link
# sends a row (only once the tables are READY, smp_tables 2)
PV_ROW_WORDS = 6
PV_TABLE = SLICE_AREA + POOL_SLOTS * SLICE_TABLE_BYTES
assert PV_TABLE + 4 * 16 * PV_ROW_WORDS <= REC_END and PV_TABLE % 4 == 0
# v0.65 PROJECT RAM banks (docs/design/system/banks.md): banks B..D's directory pages, each one of bank A's own
# format (magic BANK_MAGIC, count, POOL_SLOTS entries, names, library ids) with its meta block at
# + BANK_META and its slice area at + BANK_SLICES, in the recordings' area below the tables. SAMP's
# value carries its bank in the low byte: BANK_TAGS[b], read back as (low + 0x20) >> 6 (at most 3)
BANK_N = 4
BANK_PAGE = 0x20000                         # 128 KB a bank
BANK_AREA = TABLE_AREA - (BANK_N - 1) * BANK_PAGE
BANK_MAGIC = 0x42504D53                     # 'SMPB'
BANK_META = 0x1000
BANK_SLICES = 0x3000
BANK_TAGS = (0x00, 0x40, 0x80, 0xC0)
BANK_SLOTS = 127                            # SAMP 1..127 in each bank (bank A's 124..127 the recorder's)
TABLE_RAM_MAX = 0x70000                     # v0.65.1, ours: the tables' chunk in RAM, at most 448 KB (78,888 B 2026-11-12)
BANK_RAM = 0x47070000                       # the ColdFire's copies of banks B..D's pages (3 x BANK_PAGE), then
                                            # their slots' overviews, slice columns and sums (link.c, banks.h)
                                            # (v0.65.1, ours: past the tables' chunk, up to the wishes record at 0x47280000;
                                            # not upstream's 0x47100000: our profiler was there, moved to 0x47700000)
BANK_RAM_BYTES = 0x210000                   # link.c's 0x80000, then pools.c's (the bank lists' staging,
                                            # the sums a load must meet, each list's bank entries, the reserved extents)
assert TABLE_LOAD + TABLE_RAM_MAX <= BANK_RAM and TABLE_RAM_MAX <= TABLE_ROOM and BANK_RAM + BANK_RAM_BYTES <= 0x47800000   # below the stack's 8 MB
assert BANK_SLICES + POOL_SLOTS * SLICE_TABLE_BYTES <= BANK_PAGE and BANK_META + 0x2000 <= BANK_SLICES
# 2026-12-20 (the User: 2 MB, "OK for now"; docs/design/dsp-load/plugins.md 3.7): the lamps' library, its own store in DDR
# just below bank B's page, taken from the recordings' area (21.8 s of mono recording). lamps.c lays the library out
# there and link.c sends it (K_LIB) after the tables; the DSP's loader reads it there (dnfw.waverider.loader.lib_ddr)
LIB_STORE = 2 << 20
LIB_AREA = BANK_AREA - LIB_STORE
assert LIB_AREA % 0x10000 == 0 and LIB_AREA > REC_OFFSET
REC_BYTES = LIB_AREA - REC_OFFSET          # v0.23: the recordings' area ends at the slice area (v0.26: the tables; v0.65: the banks;
                                           # 2026-12-20: the lamps' library store)


def bank_of(word: int) -> int:
    """the bank (0 A .. 3 D) of a SAMP value's whole word, as the DSP reads it"""
    return min(3, ((word & 0xFF) + 0x20) >> 6)
USER_HOLE = (REC_OFFSET, REC_END)           # yours: 0..96 MB, then 128..400 MB (dn2samples.py skips the hole)
HOLE_BYTES = REC_END - REC_OFFSET              # what a send skips: the recordings and the slice area
USER_BYTES = POOL_BYTES - HOLE_BYTES - DATA_OFFSET
REC_UNIT = 512
REC_MIN_BYTES = 0x10000                    # the least room a recording starts in
IN_BUF = 0x268538                          # the engine's input block: L 32 floats, R at +0x80
MIX_BUF = 0x268438                         # the main mix: filled after our code runs, by the master mix's caller
# v0.37 (the owner: resampling MAIN L+R recorded an empty sample): MIX_BUF is empty while our
# code runs (the runner, 2026-11-01: 0.0 every block with an FM track sounding); it is whole
# only at the master mix call, where wr_pvmix runs. pvmix copies it here first (before the
# preview goes in, so a preview is never recorded) and the recorder's MAIN reads this: the
# block before, L 32 floats then R 32 (dnfw.waverider.dsp.MAIN_TAP_L2)
MAIN_TAP = 0x200A9000
TRK_BUF = 0x259F68                         # track t's audio, panned, the last block's: L at
TRK_STRIDE = 0x100                         # + 0x100 k, R at + 0x80 (Overbridge's per-track source B),
TRK_ROUTE = 0x257898                       # k = the s16 at TRK_ROUTE + 2t (the ColdFire's slot map)
TRK_GAIN = 11.627                          # 0x1c244d's gain into that buffer, between triggers
REC_STAGE = 0x2DF800                       # 32 floats of the block being recorded (dnfw.waverider.dsp)
REC_GAIN = 0x2DF7F4                        # v0.50: a FLEX take's GAIN index (0 none) and factor (dnfw.waverider.dsp;
                                           # the scratch words 'rgain', 'rgfac' since the v0.52 merge, was 0x2e0080)
# v0.59 MON (the RECORDER's C): the command's channel word's bit MON_BIT, kept here by every
# recorder command; with it, SRC IN and the recorder armed or recording, pvmix adds the input
# (IN_BUF, L and R) to the main mix at unity, after the MAIN tap. Here the sample machines' last
# scratch word, 'rmon' (dnfw.sampler.program.SC_WORDS; upstream's REC_GAIN + 8 too)
REC_MON = REC_GAIN + 8
MON_BIT = 30
# v0.50 (impbox: FLEX takes far quieter than their source): measured on the SHARC runner
# (2026-11-12, step 3f flexlevel: track 0 ONESHOT looping at its defaults, each track routed to
# its own slot, RMS past the amp envelope's attack). A take of TRK1 made with the RECORDER's
# scaling (/ TRK_GAIN), played on the same machine at its defaults, renders at 0.0725 RMS where
# its source rendered 0.1696, and comes out of the amp 6.0 dB under the source. A FLEX take of a
# track is scaled by that render ratio, so it reaches the track's chain at its source's level and
# comes out as loud (the chain is not quite linear: matching the output by a fixed factor, x 2.0,
# came out 1.8 dB short; a first estimate, x 12.44 from the chain's -21.9 dB, clipped). Not
# measured on hardware: the runner does not model everything after the per-track buffer; GAIN's
# range (-24..+38 dB) covers either way
# 2026-11-15: that 2.339 came from the runner's own fault (G17 in scripts/sharc_dn2_fixups.py: the output stage's
# clear of the per-track buffers left their odd words, so the bucket summed every block). On the unit (v0.53.11,
# the init sound in its amp sustain, ONESHOT looping, VEL 127, GAIN 0, played back on the same track) the take came
# out 17.86 dB under its source; the User: GAIN 0 is the source's level on the unit. So x 10^(17.86 / 20)
TRK_UNITY_UNIT_DB = 17.86                  # the unit's shortfall at 2.339 (unit-now, 2026-11-15)
# 2026-11-21 (v0.65.1, the User: take upstream's v0.65 level): GAIN 0 is upstream's TRK_HW_DB = 12 dB over the old
# 2.339 (9.31), 5.86 dB under the unit's init-sound unity above. Upstream calibrated on a sound with every level at
# 127 (NiKo, v0.63, through Ableton over USB): the runner puts such a take +0.88 dB over its source on the unit, the
# init sound's 5.95 dB under (docs/design/sampling/flex-trk-level.md: the take's level depends on the sound, not measured why)
# 2026-11-22 (v0.68.1, the User: take upstream's v0.68 level): upstream's owner, on v0.67 itself (pattern volume 100,
# compressor off), heard a track's take 12 dB short: TRK_HW_DB 24 (37.08), as upstream's v0.63. That puts the init
# sound's take 6.14 dB over its source on the unit (TRK_INIT_UNIT_DB), and the every-level-127 sound's about 12.9 dB over
# 2026-11-23 (the v0.71 merge): upstream v0.71 LEVELS lowers its TRK_HW_DB to 6 and MAIN_PLAY_DB to 4 (NiKo's
# numbers on v0.67: a slate tone at -24 dBFS over USB; "the last flex gain adjustment we did was wrong"). NOT taken:
# our take levels change only with the User's word; ours stay 24 and 24 (as v0.68) until then
TRK_HW_DB = 24.0
# upstream v0.75: a FLEX take of a track follows the source track's LEVEL, (LEVEL / TRK_LEVEL_UNITY)^2
# (stock's own law after the track buffer, measured on our runner 2026-11-26): TRK_HW_DB holds at LEVEL 100
TRK_LEVEL_UNITY = 100
TRK_UNITY = 0.1696 / 0.0725 * 10.0 ** (TRK_HW_DB / 20.0)   # 37.08 (+31.4 dB): x the 1 / TRK_GAIN
TRK_INIT_UNIT_DB = TRK_HW_DB - TRK_UNITY_UNIT_DB          # +6.14: the init sound's take against its source, on the unit
# 2026-11-15 (v0.54.3, the owner: "Fix in v0.54.3"): with TRK_UNITY at the unit's level a hot track filled the int16
# take (7.7 % of a WaveTone's frames at the clamp, GAIN 0). A FLEX take of a track (GAIN set, SRC TRK) is stored
# TAKE_HEAD times lower and played TAKE_HEAD times louder: GAIN 0 still plays at the source's level, with 18 dB of
# room in the take. The mark: bit TAKE_HEAD_BIT of the buffer half's steps word (BUF_DIR, steps & 0x7FFF) or of a
# slot entry's format word (bits 0..7 the format, 8..15 slices, 16 the slice area); a voice keeps it in its 'sla'
# as SLA_HEAD (bit 30: a take has no slice table; tempo() reads a take's steps as sla & 0x7FFF). The meter and THRES
# read the peak at the full level, as before. A take saved to a pool slot is normalised (smp_save_recording) and its
# entry written as plain int16: no mark, played as it is.
TAKE_HEAD = 8.0
TAKE_HEAD_BIT = 1 << 17
SLA_HEAD = 1 << 30
# v0.66 (owner, 2026-11-20; Error Kit): a FLEX take of MAIN or IN played far too quiet, and
# GAIN raised to make up for it clipped (the gain is applied before the recorder's int16
# clamp). Now such a take is recorded as it is, marked (bit 15 of its buffer entry's steps
# word), and a voice playing a marked take adds MAIN_PLAY_DB. One constant: raise it if MAIN
# is still short on the unit (the owner heard close to +24). TRK takes are unchanged
# (ours: their TAKE_HEAD mark is bit 17, this one bit 15: a take carries one or the other, by its source).
# v0.68 (upstream's owner, on v0.67, the same setup): MAIN and IN need +12 more: 24 (taken, 2026-11-22)
MAIN_PLAY_DB = 24
MAIN_MARK = 0x8000
GAIN_ZERO = 25                             # the index of 0 dB: 1..63 is -24..+38 dB
CMD_OFFSET = 0xF00                         # the command block in the pool's directory page:
CMD_WORDS = 6                              #   seq, cmd, src, chan, thres (0..32767), dest << 24 | frames
CMD_NONE, CMD_ARM, CMD_NOW, CMD_STOP, CMD_MONITOR, CMD_ARM_PLAY, CMD_SEND, CMD_VERIFY = 0, 1, 2, 3, 4, 5, 6, 7
CMD_PROBE = 8
# PREVIEW (v0.25): the recorder's FUNC + YES. src = the slot, chan = the first frame, thres =
# the end frame: the DSP adds frames [first, end) of the slot (int16, mono) to the main mix,
# after the engine has made it (dnfw.sampler.program.pvmix, at the driver's call of
# 0x1c9d3f); first >= end stops it. The status word's bit 4 says one is playing.
CMD_PREVIEW = 9
# SCAN (v0.34, docs/research/coldfire/timing-model.md): src = a DM byte address (anywhere: L1, L2, DDR), chan =
# words. The DSP walks the range VERIFY_CHUNK words a block and counts the words whose
# exponent is all ones (NaN, infinity: what poisons a voice), keeping the first one's index;
# VERIFY's status halves carry the count (vsum) and that index (vsum2, 0xFFFFFFFF none), and
# vdone the command's sequence when the range is done. So the unit itself can say whether a
# voice's memory (its P-I delay lines, its L2 slot) holds a NaN before any note plays, and
# whether one appears while nothing plays (something else writing there).
CMD_SCAN = 10
SCAN_NONE = 0xFFFFFFFF
# CUEOUT (2026-12-21, the cue screen's OUT = HP MIX; dnfw.sampler.program.cue_out, csrc/cue/cue.c): src =
# CUEOUT_MAGIC | on << 8 | track, chan = M, thres = C (Q30: 1.0 is 0x40000000), dest = ~src. Not a
# recorder command (none of its settings). Its state: CUEOUT_WORDS at CUEOUT_DM, in F1's free tail after PARA's words
# (dnfw.waverider.dsp.PARA_DM, inside that claim, zeros in the upload: every DSP load starts it idle)
CMD_CUEOUT = 11
CUEOUT_MAGIC, CUEOUT_MASK = 0xC0E00000, 0xFFF00000
CUEOUT_DM = 0x2E0F40
CUEOUT_WORDS = ("cw", "cm", "cc", "u", "gc", "cur", "tm", "tc", "si2")
# CUEMASK (2026-12-22, multi-track cue; dnfw.inserts.bus cue, csrc/cue/cue.c cue_mask_poll): src = CUEMASK_MAGIC | the
# cued tracks' mask (bit t = track t + 1), chan = thres = 0, dest = ~src. Not a recorder command. The bus pass takes it
# into its own word (bus.CUE_MSK, zero at every DSP load) and sums the cued tracks off main into the lowest one's block
CMD_CUEMASK = 12
CUEMASK_MAGIC, CUEMASK_MASK = 0xC0F00000, 0xFFFF0000
assert CUEOUT_DM + 4 * len(CUEOUT_WORDS) <= 0x2E1000
# PROBE (v0.22): is all of the 512 MB part there? PROBE_BYTES at PROBE_LO and at PROBE_LO +
# 256 MB (PROBE_HI) are filled with two patterns, then both read back (more than the DSP's
# data cache holds, so the reads come from the RAM). A 256 MB part would put the second
# fill on top of the first: the check fails, and the pool stays in its proven 128 MB. Both
# areas are the pool's own and unloaded while the check runs. Status half 4: 0 never run,
# 3 running, 1 passed, 2 failed.
PROBE_LO = 0x08F00000                      # bytes into the pool (143 MB)
PROBE_HI = PROBE_LO + (256 << 20)          # 399 MB in: 0x9CF00000, under the pool's end
PROBE_BYTES = 256 << 10
PROBE_STEP = 256                           # words a block
PROBE_PAT = (0x5A5A0000, 0x3C3C0000)       # word i holds i + this, low area then high
# VERIFY (v0.16): the sum of the pool's words [src, src + chan), to the status when done
# SEND (v0.16): the pool's words [src, src + chan) back to the ColdFire over the TDM link
# ARM waits for the threshold; ARM_PLAY (R.STRT PLAY) for the first note any track plays
# the DSP's status, in the 32 bytes of the SPI reply that stock leaves unwritten
# (0xa9c..0xabb), written into both reply pages each block: 16 halves, the last a check
REPLY_PAGES = (0x2C49D0, 0x2C59D0)
REPLY_TAIL = 0xA9C
STATUS_MAGIC = 0x5A00                      # | state (0 idle, 1 armed, 2 recording, 3 done)
# the RECORDER page (SYN page 3 of a sample machine), laid out as the DT2's: A SRC, B CHAN,
# C RECORD NOW (YES), D THRES, E DEST (the DT2 has MON here), F R.LEN, G R.STRT, H ARM
RSRC_REC, RCHAN_REC, RTHR_REC, RDST_REC, RLEN_REC, RSTRT_REC, ARM_REC = 252, 259, 243, 248, 253, 251, 247
REC_PAGE = ((252, "SRC", "Rec Source"), (259, "CHAN", "Rec Channel"), (0, "-", "Record Now"),
            (243, "THRES", "Rec Threshold"), (248, "DEST", "Rec Slot"), (253, "R.LEN", "Rec Length"),
            (251, "R.STRT", "Rec Start"), (247, "ARM", "Arm"))
# v0.22, the RECORDER's SRC (rec.c): the input's channels as choices of their own, as the
# DT2's; the DSP still takes a source (0 the input, 1 MAIN, 2 + t) and a channel
# v0.33: SRC and CHAN apart, as the DT2's newer OS (the owner): SRC IN, MAIN, TRK1..16 (the
# DSP's source numbers: 0, 1, 2 + t); CHAN MONO L+R, MONO L, MONO R for any of them (the DSP
# records one channel; the DT2's STEREO L R is not here). Choice k of SRC is source k.
SRC_NAMES = ("IN", "MAIN") + tuple(f"TRK{t}" for t in range(1, 17))
CHAN_NAMES = ("L+R", "L", "R")
RLEN_MAX = 0                               # R.LEN 0 is MAX, 1..127 steps of the sequencer

# -- one detent a choice (v0.15) -------------------------------------------------------------
# A control with a few choices sits on a 0..127 (or 0..100, 0..120) record, so the encoder
# swept many values to reach the next choice. The ColdFire's setter now moves such a
# control one choice a detent (csrc/sampler/fmt.c, smp_quant): (machines, frame slot,
# zone starts in the record's raw coarse units -- or a step -- and the value each choice is
# set to). The DSP's own reading of each control is unchanged: every value set is inside
# the zone the DSP reads it as (test_sampler checks it).
ALL = tuple(NAMES)


def _zones(n, span):                           # v * n // span: the first v of each zone
    return tuple(-(-span * k // n) for k in range(1, n))


QUANT = (
    # (machines, record, zone starts (raw), the value set for each choice (raw))
    (ALL, PLAY_REC, (32, 64, 96), (0, 32, 64, 127)),
    (("WERP",), MODE_REC, (32, 64, 96), (0, 32, 64, 127)),
    (("WERP", "STRETCH", "REPITCH"), BARS_REC, BARS_STEPS[:3], (0, 25, 50, 75)),
    (("WERP",), SEG_REC, tuple(4 + x for x in SEG_STEPS[:2]), (24, 64, 104)),
    (("GRID",), GRID_REC, (24, 48, 72, 96), (0, 24, 48, 72, 96)),
    # (v0.15..v0.21 had the recorder's SRC here: v0.22's recorder is a screen of its own)
)
QUANT_STEP = (                                  # (machines, record, raw coarse a choice)
    (("GRID", "SLICE"), SLICE_REC, 2),
    (("GRID", "SLICE"), SLEN_REC, 2),
)


# -- the fast link (v0.16, docs/research/sharc/link-research.md) ---------------------------------------------
# The SSI0 TDM link between the ColdFire and the DSP carries 16 slots a frame, 32 frames a
# block; stock writes ColdFire -> DSP slots 0..7 at most and reads 0..7, and DSP -> ColdFire
# slots 0..13. Ours: slots 8..15 ColdFire -> DSP (a 512-byte packet a block, 124 words of
# pool), slots 14..15 DSP -> ColdFire (a 128-byte packet a block, 29 words). Each slot
# carries 16 bits under a tag byte, so either justification of the 24 bits on the wire
# decodes: the DSP sees TAG << 24 | v << 8 or TAG << 16 | v.
TDM_RX = 0x2C18E8                           # the DSP's receive ring: two pages of 0x800
TDM_TX = 0x2C08E8                           # its transmit ring
TDM_PAGE = 0x268A38                         # the page this block (0 / 1), stable in the engine
TDM_TAG = 0xA5
RX_MAGIC, TX_MAGIC = 0x5A32, 0x5A33
# v0.25, the DT2-style sample list: long names and folders (the import tool's), in a
# block of the image the directory page points at (bytes META_PTR.. of the page: magic,
# its offset into the image (512-aligned), its bytes). The block: META_MAGIC, version,
# the folders' count, META_FOLDERS x META_FOLDER_BYTES folder names, then POOL_SLOTS
# records of META_SLOT_BYTES: the slot's folder (0xFF none), three zeros, its long name.
META_PTR = 0xC08                            # after the names (0x808 + 128 x 8 = 0xC08)
META_PTR_MAGIC = 0x52544D53                 # 'SMTR'
META_MAGIC = 0x54454D53                     # 'SMET'
META_FOLDERS, META_FOLDER_BYTES = 64, 32
META_SLOT_BYTES, META_NAME_BYTES = 40, 36
META_BYTES = 12 + META_FOLDERS * META_FOLDER_BYTES + 128 * META_SLOT_BYTES     # 7,180
# v0.39: which +Drive library sample each slot was loaded from (LOAD TO PROJECT, link.c's
# lp_poll): REC_FIRST words in the directory page after META_PTR's three, before the command
# block: the library entry's frames' adler-32 (its index entry's +16) mixed with the slot's
# pool address; 0 none (every pool the host tools make, every recording). The browser takes
# a library sample to be in a slot only by this (smp_lib_slot_of): a pack's samples of one
# length whose 35-character names are one (v0.38: all shown in one slot, all previewed as it)
LIBID_OFFSET = 0xC20
# v0.44 BOUNCE: the buffer directory, in the directory page after the library ids (0xC20 +
# 123 x 4 = 0xE0C) and before the command block (0xF00): BUF_N buffers of two halves each,
# BUF_ENTRY bytes a half: the take's address, its frames (the DSP's recorder keeps both
# current, as a slot's entry), its length in steps (the ColdFire's R.LEN; STRETCH fits the
# take to that many steps at the tempo now). A voice reaches half h of buffer b as SAMP
# BUF_SAMP0 + 2 b + h (the ColdFire's rt_map writes that into a BOUNCE track's SAMP word; the
# knob never goes past 127); no count, no names, no slices, rate 1, int16.
BUF_N = 8
BUF_HALVES = 2 * BUF_N
BUF_ENTRY = 12
BUF_DIR = 0xE10                             # .. 0xECF
BUF_SLOT0 = 128                             # the slot index of half 0 of buffer 0
BUF_SAMP0 = BUF_SLOT0 + 1                   # its SAMP value (SAMP 0 is OFF: slot = SAMP - 1)
assert BUF_DIR + BUF_HALVES * BUF_ENTRY <= CMD_OFFSET and BUF_DIR >= LIBID_OFFSET + 4 * REC_FIRST
POS_MAGIC = 0x5A34                          # v0.25: idle, the voices' play positions (tdm_tx)
POS_NONE = 0xFFFF                           #   a track that plays nothing
POS_ONE = 0xFFFE                            #   a position: its fraction of the sample, x this
RX_UNITS, RX_WORDS = 256, 124               # 8 slots x 32 frames; words of pool a packet
TX_UNITS, TX_WORDS = 64, 29                 # 2 slots x 32 frames
LINK_DM = 0x2DF880                          # the link's scratch (dnfw.waverider.dsp)
LINK_BUF = 0x2DF980                         # a packet's 256 units, decoded
LINK_WORDS = ("u", "v", "w", "sum", "bad", "good", "lseq", "nbad", "sbusy", "spos", "send",
              "sseq", "cnt", "off", "a", "pg",
              "vpos", "vend", "vsum", "vsum2", "vdone", "vseq",       # VERIFY: the running sum of a word range
              "vmode", "vstart",                                      # v0.34 SCAN: 1 while scanning; the range's first address
              # 2026-11-20 (the mixer meters, sampler.program.levels): each channel's peak since the last levels packet
              # (LV_CH; 2026-11-21 lpk24 the recorder's, the link's last free word), this block's clip bits and the last block's, the blocks counted while asked, a spare word, the
              # analog outputs' peaks (L, R) of the last block (wr_pvmix's dac_guard), the returns' first
              # block, and the channel loop's base address, bit, peak pointer and count
              *(f"lpk{k}" for k in range(25)), "lclip", "lprev", "lcnt", "lsc", "dpkl", "dpkr", "lret",
              "lbase", "lbit", "lpkp", "lloop", "pvs4", "pvs5",     # (and wr_pvmix's saves of R4, R5)
              "dobl", "dobr")   # 2026-11-20: Overbridge main's last block, L and R (wr_pvmix's ob_peaks: |word| >> 8)
assert LINK_DM + 4 * len(LINK_WORDS) <= LINK_BUF, "the link's scratch words fit below its packet buffer"
VERIFY_CHUNK = 256                           # upstream v1.09, audit trial G (F34): 1024 until now

# -- 2026-11-20: the mixer meters (scratch/mixer-overview.md; csrc/meter/mixer.c) ------------------------------------
# Every block the DSP takes the peak |x| of what each fixed-point output stage is about to get: the 16 tracks' and the 3
# send returns' Overbridge / USB channels (the output stage's blocks, A or B as the frame's +0xa7a says, times stock's
# gain OB_GAIN), the main mix as Overbridge gets it (the MAIN tap, x OB_GAIN), the analog outputs (the main mix as the
# driver converts it, wr_pvmix's dac_guard), the input (the ADC's block) and the recorder's clamp. Clip bits (a channel
# at or past its stage's full scale) go to the ColdFire every block in the SPI reply's word 6 (bytes 0x18..0x1b, which
# neither stock nor ours writes: docs/research/sharc/link-research.md 3b): LV_REPLY_MAGIC | this block's bits | the last block's.
# The peaks go in a levels packet (LV_MAGIC, in place of every LV_EVERY-th idle packet) only while the ColdFire asks
# for them: LV_WANT at pool + LV_WANT_OFF (the READY page after TAPE's PGAIN words; K_READY zeroes it at every boot).
LV_MAGIC = 0x5A35
# 2026-11-20 (clip-inner; the User: "NO DIGITAL CLIPPING ... if it does, i want the alert"): the voices' own clips and
# limiters (perc.guard.CLIPMASK, set by perc.program.clip_note): while a slot's bit is set, a clip packet (CLIP_MAGIC,
# unit 1 the slots' mask, unit 2 the tracks', unit 3 the send returns' (perc.guard.CLIPTRK)) in place of an idle packet, never two in a row (the idle packets keep coming at least every
# other block); the mask is then cleared. The ColdFire stamps each slot's track (csrc/meter/mixer.c mix_inner_in)
CLIP_MAGIC = 0x5A36
# 2026-11-26 (link-wd; docs/design/machines/drum.md "The DSP's link record"): the frame guard's words (dnfw.perc.fresh) in a link
# packet (LK_MAGIC) in place of every LK_EVERY-th idle packet (about 23 a second): on the TDM link, so the ColdFire
# reads them with the SPI link dead. Units 1..14 the words DROPS .. IN_MASK as they lie (DROPS, DROP_MASK, SAME,
# SPI_PAGE, SPI_NEW, SPI_RUN, SPI_RUN_MAX, LAST_CNT, CNT_RUN, CNT_RUN_MAX, STALE, FADES, FADE_MASK, IN_MASK), each held
# at 0xFFFF; the units after them are the last packet's. csrc/sampler/link.c keeps them (smp_lk[]).
LK_MAGIC = 0x5A37
LK_EVERY = 64                                 # (dnfw.perc.fresh counts the blocks: LK_DUE)
LK_UNITS = 14
LK_VERSION = 1                                # (not sent: the room; the units' meaning is this table's)
# 2026-11-28 (the debug monitor's DSP peek, dnfw.waverider.mbx): the answer to the ColdFire's request goes in a packet (MBX_MAGIC) in
# place of one idle packet when MBX_DUE (set by mbx.asm, once a block, with MBX_UNITS filled: the seq, then 7 words as low and high
# halves) says so: smp.asm's first instruction of the idle / link choice is a JUMP to mbx.asm's wr_mbx_pkt, which builds the packet
# (units 1..15) and clears MBX_DUE, or does the displaced load and comes back. In the link buffer's spare end, above the status's
# staged halves (LINK_BUF + 0x300 .. 0x340) until 2026-12-12 (below). csrc/sampler/link.c hands the packet to the monitor (mbx_in).
MBX_MAGIC = 0x5A38
# 2026-12-12 (measured on the DN2: the peek never answered, the monitor's rep[] held a stranger's halves): MBX_UNITS and
# MBX_DUE were at LINK_BUF + 0x340 / + 0x380, INSIDE the receive packet's 256 decoded units (LINK_BUF + 4 u, u = 0..255:
# units 208..224); every packet the ColdFire sends overwrote them with its units (pool words 102..110: the TX page's stale
# halves) before the idle choice ran: the answer was gone and a nonzero unit 224 sent junk MBX packets. The SHARC runner's
# mbxdsp step fed no receive packet, so it never saw it (its runs RX and R9 now do). Now in mbx.asm's own block, after its
# code (dnfw.waverider.dsp.MBX_DATA_DM: MBX_DM + 0x280 .. + 0x2E0, zeros at load), which nothing else writes.
MBX_UNITS = 0x2E0480                          # 15 words: the seq, then the 7 words as low / high halves
MBX_DUE = MBX_UNITS + 0x3C                    # 1: the next idle packet is the answer
MBX_RAW = MBX_UNITS + 0x40                    # 7 words: kind 2's registers, staged
MBX_WORDS = 7
LV_CH = 25                                  # 0..15 tracks, 16..18 the returns (Overbridge scale), 19 / 20 the analog
                                            # outputs L / R, 21 the input, 22 / 23 Overbridge / USB main L / R (TX
                                            # slots 0, 1 as sent: 2026-11-20, the ColdFire no longer reads them), 24
                                            # the recorder while it records (2026-11-21, the OUTPUTS overview: its
                                            # block peak rpk, at its clamp REC_TOP ~ 1.0); each 1.0 = its stage's
                                            # full scale
LV_EVERY = 4                                # a levels packet every 4th block while asked: 375 a second
LV_ONE = 0x4000                             # a unit's 1.0 (the peak, held under 4.0)
LV_TOP = 3.9998                             # a peak (or a NaN) past it is sent as it
LV_WANT_OFF = TABLE_READY + 0x120
LV_WANT = 0x4D584C31                        # 'MXL1'
LV_REPLY_AT = 0x18                          # the SPI reply's word 6
LV_REPLY_MAGIC = 0xC5000000
LV_BIT_MAIN_OB, LV_BIT_DAC, LV_BIT_IN, LV_BIT_REC = 19, 20, 21, 22
LV_UNIT_REC = 24                            # the recorder's peak in the levels packet (2026-11-21)
OB_GAIN_BITS = 0x3FB6DB6E                   # stock's channel table gain for k 0..39 (1 / 0.7), read from the image
DAC_TOP = 1.0 - 2.0 ** -24                  # the largest float32 under 1.0: FIX BY 31 of it fits (0x7fffff80)
IN_TOP = 0.9999                             # the input at its converter's full scale (its 24-bit words top out at
                                            # 0.99999988; -0.0009 dB)
REC_TOP = 0.999969                          # the recorder's clamp (program.recorder's MIN)

# v0.33: SLCE at NOTE picks slice (note - SLICE_NOTE_BASE) mod the slices: from C1 (MIDI 24),
# as the DT2's manual ("slices play from C1 and upwards, wrapping around after the last
# slice"). v0.18..v0.32 counted from C0, so a C5 trig (72) played slice 5 of 8 where the DT2
# plays slice 1 (blskk's report, v0.32)
SLICE_NOTE_BASE = 24
# 2026-12-25 (the User: "set the base octave for the first slice on C knob"), OCT: with SLCE at NOTE the first slice is on
# the C of this octave, notes 0, 12 .. 120 (C0..C10 as the DN2 names notes: note / 12, so note 60 is C5 and today's 24 is
# C2, the "C1" of the texts above). Its record, 261, was read by no sample machine before, so an old project may hold
# anything there: a lock made while the track was a WAVETONE, ANALOG 2 or RIFT machine stays in the pattern. So a value
# counts only as this knob writes it: the note in the high byte, OCT_TAG in the low byte. Every other word, the record's
# default 0x4000 included, is note SLICE_NOTE_BASE, as before. Stock and our other machines write a whole number (low byte 0)
OCT_TAG = 0xA5
OCT_TOP = 120
OCTAVES = OCT_TOP // 12 + 1


def oct_word(octave: int) -> int:
    """the value OCT's knob writes for octave 0..10"""
    return 12 * max(0, min(OCTAVES - 1, octave)) << 8 | OCT_TAG


def oct_base(word: int) -> int:
    """the note that plays the first slice, from the record's whole word, as the DSP and the ColdFire read it"""
    return min(OCT_TOP, word >> 8 & 0xFF) if word & 0xFF == OCT_TAG else SLICE_NOTE_BASE
