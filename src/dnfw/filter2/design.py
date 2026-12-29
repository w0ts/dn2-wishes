"""FILTER 2: a second filter on every machine, after stock's filters (docs/design/effects/filter2.md; the User, 2026-11-22).

One filter a voice slot: one of ANALOG 2's models (SVF LADR OTA DIOD MS20, dnfw.engines.analog2.filters.models) in one
of its modes (LP12 LP24 BP HP NOTCH), on the voice's block in Elektron's per-slot chain at sw 0x1c99b4 (after the
base-width and the type filter, before the AMP stage; ampsw's hook A, which JUMPs on to wr_f2; the model's code is
a2f.asm's one copy, wr_a2f_half, entered as a subroutine), its cutoff moved by
stock's own FILTER envelope (the level the DSP keeps a slot, -DM(ENV_LEVEL + ENV_STRIDE s): measured 2026-11-22,
scripts/sharc_fenv_probe.py), its depth ENV, its key tracking KEY.T.

SER (serial): the filter takes the block as filter 1 left it, staged to the render's level (x IN_GAIN, as the A2
filter types see it: the chain's +4 dB and the DC blocker's x 0.0625 undone), its output back at the chain's level
(x OUT_GAIN). PAR (parallel): the filter takes the voice's render as it entered stock's chain (copied at our chain's
exit, wr_f2cap, before PING's JUMP back to stock), and its output is crossfaded with filter 1's output. MIX m in
both: out = (1 - m) filter-1 + m OUT_GAIN F2(in) (the User, 2026-11-22: PAR's crossfade; SER's dry/wet the same law).
DRIV: the filter's input gain, 1 .. DRIVE_MAX.

The ColdFire -> DSP words (csrc/filter2/f2.c, sent by link.c every 2 TDM periods on a change, every 4 while a sample
load is queued), in the pool's READY page at pool_off() (after AMP ON/OFF's word; zeroed at every boot):
  word 0: MAGIC | the change counter (the low 16 bits)
  word 1: bits 0..15 slot s ON, bits 16..31 slot s PAR
  words 2 + 3 s .. 4 + 3 s: slot s's values (pack_slot): the voice's own (its track's FILTER 2 knobs, its trig's
          locks, the matrix's routes into them), so each slot carries its voice's values.
With no MAGIC (power-on, a build without the ColdFire half) every slot is off and no envelope runs: the chain is
stock's, bit for bit.

2026-11-25 (the User, "FILTER 2 like filter 1", worktrees/f2like1-scratch/design.md): FILTER 2 has its own envelope,
a clone of stock's filter envelope (DEL ATK DEC SUS REL RSET): one state a slot, stepped every block for every slot
(ON or not) from stock's own filter-envelope trigger and gate-off masks in the frame, with stock's own law (read in
section 7: the step 0xb80896 and its stage handlers, their tables in stock's L1 data, T_ATK T_CO T_DEL below, which
wr_f2 reads where stock keeps them: the same values, the same float operations, bit for bit). The cutoff's level is
that state's, no longer stock's filter envelope's.
"""

from __future__ import annotations

from ..engines.analog2.filters import models as M

BUILT = True                                    # in this build (needs the A2 filter pass: its models' one copy)
# 2.0 stage 4 family 5 (docs/design/dsp-load/plugins.md 10.4.5, the User's decision 4): the pass is a genie's unit (u_filter2,
# dnfw.waverider.loader F2_UNITS, key lou.F2_KEY 0x480, in the wish-fx lamp); f2.asm keeps the entry, the genie table and the
# way back (dnfw.filter2.program host_program). No lamp: FILTER 2 does nothing, the chain is stock's
GENIE = True
TAG = 0x0015                                    # csrc/wishes/wish.h WT_FLT2: the sound's FILTER 2 knobs
# the kinds (a voice's cells, the locks' kinds, the routes' destinations MX_DEST + k), in this order; MODL and MODE
# (0, 1) are picked in FILTER 2 SEL (2026-11-25): not lockable, not routable (retired, their ids kept)
KNOBS = ("MODL", "MODE", "DRIV", "KEY.T", "FREQ", "RES", "ENV", "MIX", "ATK", "DEC", "SUS", "REL", "DEL")
LONG = ("Filter 2 Model", "Filter 2 Mode", "Filter 2 Drive", "Filter 2 Key Track", "Filter 2 Freq", "Filter 2 Reso",
        "Filter 2 Env Depth", "Filter 2 Mix", "Filter 2 Attack", "Filter 2 Decay", "Filter 2 Sustain",
        "Filter 2 Release", "Filter 2 Delay")
# the pages (f2.c PLACE): FLTR 3/4 and 4/4, each knob A..H a kind, "ROUT" / "RSET" (the track's switches) or None
PAGES = (("ATK", "DEC", "SUS", "REL", "FREQ", "RES", "DRIV", "ENV"),
         ("DEL", None, None, "KEY.T", "MIX", None, "ROUT", "RSET"))
MODEL_NAMES = ("OFF",) + M.MODELS               # MODL: 0 OFF, 1..5 the A2 models
MODE_NAMES = M.MODES
DEFAULTS = (0, 1, 0, 0, 127, 0, 64, 127, 0, 64, 0, 64, 0)    # OFF, LP24, no drive, no key tracking, open, no reso,
                                                # ENV 0, MIX full; stock's filter envelope's (DEL 0 ATK 0 DEC 64 SUS 0 REL 64)
N_KNOBS = len(KNOBS)
N_CELLS = N_KNOBS + 1                           # a voice's cells in the matrix's knob row (one pad: whole longs)
# the field WT_FLT2: 16 bytes (10 until 2026-11-25; a 10-byte field reads with filter 1's envelope, the sound's value
# slots 71 ATK 72 DEC 73 SUS 74 REL 70 DEL 75 RSET, and is written once as 16 bytes)
FIELD = ("MODL", "MODE", "DRIV", "KEY.T", "ENV", "MIX", "PAR", "RES", "FREQhi", "FREQlo", "ATK", "DEC", "SUS", "REL",
         "DEL", "RSET")
FIELD_OLD = 10
OLD_SLOTS = {"ATK": 71, "DEC": 72, "SUS": 73, "REL": 74, "DEL": 70, "RSET": 75}
# FILTER 2 SEL's rows: OFF, then each model in its five modes (row = 1 + 5 (MODL - 1) + MODE)
SEL_ROWS = 1 + 5 * 5

# the matrix's destinations (csrc/matrix/matrix.c: 0xC0.. the inserts' 14, 0xE0.. ENV2's 8; 0xCE..0xDF free) and
# the voice knob row's cells (ENV2's 0..7, the inserts' 8..21)
MX_DEST = 0xCE
MX_CELL = 22
assert MX_DEST + N_CELLS <= 0xE0 and MX_CELL + N_CELLS <= 101

# the lock pool (dnfw.slides): stored ids after the inserts' (211..217), RAM heads after theirs (0x5B..0x61); heads
# past 100 since 2026-11-22 (scratch/filter-pages/stage2.md 4f: stock never indexes with a tagged record's head)
LOCK_ID = 218
LOCK_RAM = 0x62

MAGIC = 0x46340000                              # 'F4' (2026-11-26: four words a slot, in their own area; 'F3' until then)
SLOT_PKT = 4                                    # words a slot
PKT_WORDS = 2                                   # the header: MAGIC | counter, ON | PAR << 16 (the READY page, zeroed at boot)
SLOT_WORDS_ALL = SLOT_PKT * 16                  # the slots' words, in their own pool area (slots_off)

# FILTER 2's TYPE (2026-11-26, the User: "the same as filter 1, plus OFF"): 0 OFF, 1..6 Elektron's six (ColdFire filter
# types 0..5: MULTI-MODE, LOWPASS 4, EQUALIZER, COMB -, LEGACY LP/HP, COMB +), 7..11 the ANALOG machines (types 7..11).
# (LEGACY LP/HP, TYPE 5: dropped 2026-11-26 for the DSP upload's room, back the same day: claude/f2open)
N_TYPES = 12
STOCK_TYPES = range(1, 7)
A2_TYPES = range(7, 12)


def cf_type(t: int) -> int:
    """FILTER 2 TYPE -> filter 1's ColdFire filter type (-1: OFF)"""
    return -1 if t == 0 else t - 1 if t < 7 else t


def pack_slot(freq: float, res: int, model: int = 0, mode: int = 0, env: int = 64, key: int = 0, drive: int = 0,
              mix: int = 127, atk: int = 0, dec: int = 64, sus: int = 0, rel: int = 64, dly: int = 0, rset: int = 0,
              typ: int | None = None, g: int | None = None, base: int = 0, wdth: int = 127, bwrt: int = 0,
              tag: int = 0) -> tuple[int, int, int, int]:
    """slot words (2026-11-26): w0 = FREQ x 256 (0..0x7F00, 15 bits) | RES << 15 | G << 22 | RSET << 29 | BW.RT << 30;
    w1 = ENV (0..127, 64 none) | KEY.T << 7 | DRIV << 14 | MIX << 21 | TYPE << 28;
    w2 = ATK | DEC << 7 | SUS << 14 | REL << 21 (ANALOG: ATK DEC; SUS REL unread, FRQ2 RES2 until 2026-12-20);
    w3 = DEL | BASE << 7 | WDTH << 14 | TAG << 21 (ANALOG: DEL its envelope's delay, MOD2 until 2026-12-20; TAG: the
    voice's track + 1, TAG_NONE no track, 0 untagged). G: the type's third knob (MULTI-MODE TYPE, EQ Q, COMB LPF, LEGACY TYPE, ANALOG MODE).
    MODEL (1..5: an ANALOG model, the words before 2026-11-26) gives TYPE 6 + MODEL, MODE its G, when TYP is None"""
    t = typ if typ is not None else (6 + model if model else 0)
    gv = g if g is not None else mode
    f = max(0, min(0x7F00, int(round(freq * 256))))
    w0 = f | (res & 0x7F) << 15 | (gv & 0x7F) << 22 | (rset & 1) << 29 | (bwrt & 1) << 30
    w1 = (env & 0x7F) | (key & 0x7F) << 7 | (drive & 0x7F) << 14 | (mix & 0x7F) << 21 | (t & 0xF) << 28
    w2 = (atk & 0x7F) | (dec & 0x7F) << 7 | (sus & 0x7F) << 14 | (rel & 0x7F) << 21
    w3 = (dly & 0x7F) | (base & 0x7F) << 7 | (wdth & 0x7F) << 14 | (tag & 0x1F) << TAG_SHIFT
    return w0, w1, w2, w3


# gains (2026-11-22, the User: serial at the A2 types' level). Stock's chain before its filters: x 1.585 at 0x1c946a,
# the DC blocker's x 0.0625 (docs/waverider-feasibility.md "The per-track chain")
CHAIN_GAIN = 1.585 * 0.0625
IN_GAIN = 1.0 / CHAIN_GAIN
OUT_GAIN = CHAIN_GAIN
DRIVE_MAX = 16.0                                # DRIV 127: x 16 into the model
ENV_UNITS = 2.0 * 6.0 * 12.0 * 127.0 / (12.0 * M.OCT)     # ENV 0..127 about 64: +-6 octaves at the envelope's top
KEY_MAX = 2.0                                   # KEY.T 127: 2 x (note - 60) semitones, as the A2 types' KEY.T
UNITS_PER_SEMI = 127.0 / (12.0 * M.OCT)

# stock 1.12's DSP words this pass reads (measured; byte addresses as the DSL's)
ENV_LEVEL, ENV_STRIDE = 0x2502B8, 0x30          # stock's FILTER envelope's level, negated (0 .. -1.0), a slot (the f2env
                                                # step's reference; wr_f2 reads its own since 2026-11-25)
# stock's filter envelope (section 7, read 2026-11-25: the chain 0x1c8ef1 sets a slot's trigger / gate-off flags from
# the frame's masks, copies the knobs, then steps it, 0xb809cb -> 0xb80896, before ampsw's hook A): a 12-word state a
# slot at 0x2502A0 + 0x30 s (0 stage, 1 ATK, 2 DEC, 3 SUS, 4 REL, 5 DEL, 6 level, 7 depth, 8 delay count, 9 RSET,
# 10 trigger, 11 gate off). The knobs are the record's floats, value x REC_SCALE; a table's index trunc(x x 127.0).
ENV_STATE = 0x2502A0
TRIG_WORD, TRIG_SHIFT = 0x25C4B0, 16            # the frame's +38 (the filter envelope's trigger): bit 16 + s
OFF_WORD, OFF_SHIFT = 0x25C4B4, 0               # the frame's +40 (its gate off): bit s
NOTE_WORD, NOTE_SHIFT = 0x25C4AC, 16            # the frame's +34 (the note trigger): bit 16 + s. 2026-11-26 (measured in
                                                # the runner): a block after it stock resets the slot's filters
                                                # (0x1c9642, every type's reset); FILTER 2's stock state too
# (2026-12-29, F2ATK: the User's DN2, a note on FILTER 2 with SUS 127 not filtered at all) a voice's words reach the DSP a
# block after its note at best (the link), and the envelope takes the frame's trigger a block after the frame: a later word
# meant the trigger ran on the voice's old words (another track's: ATK 0), the level at 1.0 at once, held there by SUS.
# Now the ColdFire tags each voice's words with its track (w3 bits TAG_SHIFT.., track + 1; TAG_NONE: no track of the
# kit; 0: untagged, as every word before, taken at once), and the DSP holds a trigger while the tag is not the track the
# frame's slot map gives the slot, at most TRIG_WAIT blocks (then taken as before)
FRAME = 0x25C48C                                # the frame copy (dnfw.perc.fresh FRAME)
TRACK_OF = 0xA5A                                # its slot map: halfword s = the track slot s plays (dnfw.rift TRACK_OF)
TAG_SHIFT, TAG_NONE = 21, 17
TRIG_WAIT = 32                                  # blocks (21 ms)
REC_SCALE_BITS = 0x38010204                     # 1 / 32512, the record unpack's (0x1c2b23)
T_ATK = 0x26AD80                                # 128 floats: the attack's step a block (-1, -1/3, -1/6 ..)
T_CO = 0x26AF80                                 # 128 floats: decay's and release's coefficient, negated (0 .. -1)
T_DEL = 0x26B180                                # 128 words: the delay in samples (0, 32, 64 ..)
BLOCK = 32                                      # samples a block (the delay's count step)
BUFFERS = 0x254A60                              # 16 pointers: the voice slots' 32 floats (dnfw.waverider.voice)
NOTES = 0x254B14                                # the slot's note, float semitones (as a2f reads it)
NONE = -1.0

# the ColdFire's words: in the pool's READY page after AMP ON/OFF's word (dnfw.waverider.ampsw.pool_off; K_READY zeroes
# that page at every boot, so a DSP with no words yet sees no MAGIC: every slot off), sent by link.c after it
def pool_off() -> int:
    from ..sampler import machines as SM
    from ..waverider import ampsw
    off = SM.TABLE_READY + 0x130
    assert off >= ampsw.pool_off() + 4 and off + 4 * PKT_WORDS <= SM.TABLE_READY + 512
    return off


def slots_off() -> int:
    """2026-11-26: the slots' 64 words, in the slice area's unused tail after PARA's chord rows (sampler.machines
    PV_TABLE; no load, page job or recording writes there). Not zeroed at boot: the DSP reads them only for a slot
    whose ON bit the header (zeroed at boot) sets, and the ColdFire sends them before the header"""
    from ..sampler import machines as SM
    off = SM.PV_TABLE + 0x200
    assert off >= SM.PV_TABLE + 4 * 16 * SM.PV_ROW_WORDS and off + 4 * SLOT_WORDS_ALL <= SM.REC_END
    return off


def pkt_ddr() -> int:
    from ..waverider import dsp
    return dsp.SMP_POOL_DDR + pool_off()


def slots_ddr() -> int:
    from ..waverider import dsp
    return dsp.SMP_POOL_DDR + slots_off()


# The code (2026-11-23, the User: out of L1 block 2, below dsp.py's L2 floor): wr_f2cap (entered from a2f, JUMPs on
# to PING's wr_ping), then wr_f2 (entered from ampsw's hook A, JUMPs back to the chain at sw 0x1c99b8), in L2 just
# above the stock image, 0x20088400.. (complex-ping's mods ran code there on units; nothing of stock's touches L2
# above its image, scripts/sharc_l2_ceiling.py). Until then it ran from L1 block 2, the block holding the DSP's PM
# data cache, where ADI's SHARC+ manual says code should not be placed with data caches on: the DN2 stopped its DSP
# soon after FILTER 2 was first turned ON there (v0.69.2-f2, scratch/unit-now/f2/LOG.md; the emulators never
# stopped), the leading suspect. The A2 models are a2f.asm's one copy (models.half_copy).
CODE_L2_LOAD = 0x20088400
CAP_L2, CAP_SPAN = CODE_L2_LOAD, 0x200
F2_L2, CODE_SPAN = CAP_L2 + CAP_SPAN, 0x1600       # (0xE00 until 2026-11-26: Elektron's types)
CODE_L2_END = F2_L2 + CODE_SPAN                 # 0x20089E00 (0x20089400 until 2026-11-26)


def _sw(load: int) -> int:
    return 0xB80000 + (load - 0x20000000) // 2  # (dsp.L2_SW's rule: L2 load 0x20000000 is sw 0xb80000)


CAP_SW, F2_SW = _sw(CAP_L2), _sw(F2_L2)
# the data: L1 block 2's tail below its PM cache (test/test_dsp_claims.py L1B2; the P-I delay lines end at 0x31A000;
# 0x31A000..0x31B000, FILTER 2's code until 2026-11-23, is free)
L1B2_LO, L1B2_HI = 0x31B000, 0x31C000
STATE = 0x31B000                                # 16 slots x SLOT_BYTES
SLOT_WORDS = 12
SLOT_BYTES = 4 * SLOT_WORDS
# a slot's words 0..5: spare (FILTER 2's own A2 filter until 2026-11-26: its 4 states, last cutoff, setting)
ELVL, ESTG, ECNT = 6, 7, 8                      # the envelope: its level (negated, 0 .. -1), stage (0 release, 1 decay,
                                                # 2 attack, 3 delay), delay count (samples)
HOLD = 0                                        # 2026-12-06 (issue #7): the deadline test's hold: blocks a refused slot must fit
                                                # again before FILTER 2 runs on it once more (F2_HOLD)
TTAG = 9                                        # 2026-11-26: the TYPE the slot's state was made for (0 none: a new TYPE
                                                # starts it afresh); word 11 spare
PEND = 10                                       # (2026-12-29) a held trigger: the blocks it may still wait + 1 (0 none);
                                                # a comb ring's chunks still to clear until 2026-12-10
# 2026-12-06 (issue #7, the User's DN2: FILTER 2 DIOD on a chord of 8 notes took D from 74 to 96 %, 16 notes 100 %): each ON slot's
# pass is run only when expected to end before the frame's deadline (dnfw.perc.guard INS_DLP, as a2f's and the inserts' are), a refused
# slot waits F2_HOLD blocks of fitting before it runs again (no flicker). The bounds, cycles a slot's pass is expected to take on
# the unit (the runner's 2.4-4.0k stock types, 3.0k DIOD are memory-clock counts; the unit measured about 16k a DIOD slot)
F2_HOLD = 16
F2_BOUND_STOCK, F2_BOUND_ANALOG = 8_000, 16_000
X = STATE + 16 * SLOT_BYTES                     # 32 floats: the filter's own block
_NAMES = ["s", "cnt", "mask", "w0", "w1", "sp", "bufb", "hcnt", "g0", "gA", "gB", "cut", "mix", "drv", "lvl", "w2", "tm",
          "om", "pt", "po", "w3", "typ", "st", "eo", "xn", "gout", "gis", "gip", "tn", "pn", "bw"]
SCRATCH = X + 128
C = {n: SCRATCH + 4 * k for k, n in enumerate(_NAMES)}

# 2026-11-26 (Elektron's six as FILTER 2 types, worktrees/f2stock-study/REPORT.md): each slot's stock filter state, a
# copy of filter 1's kind (one type a slot), in DDR in our range (docs/research/coldfire/memory-map.md; dsp.regions): the comb rings
# (32 KB a slot: 8,192 floats, as stock's at 0x804ad790 + 0x8000 s), the states (one 0x130 stride a slot: the largest
# type is the Equalizer's 300 B), Legacy's render scratch (its output before the crossfade), PAR's input (until
# 2026-11-26 in L1 block 2: moved out to keep FILTER 2's L1 data inside the range that has run on units)
DDR_LO = 0x82C00000
RING_DDR, RING_STRIDE, RING_WORDS = DDR_LO, 0x8200, 0x2000
RING_BYTES = 4 * RING_WORDS
# 2026-12-25 (voice-chain.md section 25, the combs' cache clash): the slots' rings RING_STRIDE apart, not 0x8000 (voicechain.design
# COMB_SPACING: 8 cache sets a slot, no two rings starting in one set of the 16 KiB, 2-way data cache); slots 0..14 in the first
# 512 KB, slot 15's at RING15, after DDR_HI (16 rings of 32 KB fill 512 KB only 32 KB apart). All inside the lamps' f2ddr block
# (F2_BLOCK_BYTES, waverider.imports): its fields stay where they are
# 2026-12-10 (the User's DN2: a click on each voice's first comb note): the rings are zero from the DSP image's load at
# power-on (dsp._f2_rings), as stock's boot clears filter 1's, and never cleared again; a voice taking a comb type runs
# the comb's init without its clear at once (stock.py _comb_init). (2026-11-26 .. 12-10: a ring was cleared 512 words a
# block when its voice took a comb type, the slot dry those 16 blocks, 10.7 ms: the click)
STOCK_DDR, STOCK_STRIDE = DDR_LO + 0x80000, 0x130
LEG_XF = 0xD4                                   # LEGACY's crossfade words in its slot's state (after the 0xd4 B state):
                                                # 0 a (start), 1 a, 2 a's step, 7 b (start), 8 b, 9 b's step (stock's
                                                # per-slot words at engine +0x13e9c + 0x38 s, the same places)
LEG_SCR = STOCK_DDR + 16 * STOCK_STRIDE         # 32 floats: LEGACY's render, before its crossfade into X
F2_IN = DDR_LO + 0x82000                        # 16 x 32 floats: PAR's input, the render as it entered stock's chain
# 2026-11-26 (the User: BASE / WDTH / BW.RT on FILTER 2): each slot's base-width band, stock's own (setup 0xb813e8, render
# 0xb81368, reset 0xb8135a: dnfw.filter2.program _band_*), on 8 words of FILTER 2's own as stock's at 0x2533e0 + 0x20 s
BW_DDR, BW_STRIDE = F2_IN + 16 * 128, 0x20
DDR_HI = BW_DDR + 16 * BW_STRIDE
assert LEG_SCR + 128 <= F2_IN and LEG_XF + 40 <= STOCK_STRIDE
F2_BLOCK_BYTES = 0x90000                        # the lamps' f2ddr block from DDR_LO (waverider.imports)
SIDE_SHIFT = 0x100                              # the right sides' rings (filter2.sides): 4 sets on from the left ones'


def _ring_set(at: int) -> int:
    return at & 0x1FFF                          # (where in the cache's 8 KiB turn)


RING15 = DDR_HI + ((_ring_set(RING_DDR + RING_STRIDE * 15) - _ring_set(DDR_HI)) & 0x1FFF)
RING15_STEP = RING15 - (RING_DDR + RING_STRIDE * 15)      # what slot 15's ring is moved by: a number, no address
DDR_END = RING15 + RING_BYTES


def ring(s: int) -> int:
    """slot S's comb ring"""
    return RING_DDR + RING_STRIDE * s + (RING15_STEP if s == 15 else 0)


def side_ring(rings: int, s: int) -> int:
    """slot S's right side's ring, the sides' rings from RINGS (filter2.sides)"""
    return rings + SIDE_SHIFT + RING_STRIDE * s


assert RING_DDR + RING_STRIDE * 14 + RING_BYTES <= STOCK_DDR and DDR_END <= DDR_LO + F2_BLOCK_BYTES
assert len({_ring_set(ring(s)) for s in range(16)}) == 16 and RING_STRIDE % 64 == 0
# wr_f2 runs inside Elektron's chain: every register it uses saved here and put back (R0-R15, I0-I4, I12, ASTAT)
SAVE_R = SCRATCH + 4 * len(_NAMES)
SAVE_I = SAVE_R + 4 * 16
SAVED_I = (0, 1, 2, 3, 4, 12, 13)               # (I13, M4: 2026-11-26, the stock filters' calls clobber them)
SAVE_ASTAT = SAVE_I + 4 * len(SAVED_I)
SAVE_M4 = SAVE_ASTAT + 4
# 2026-11-26 (the User: FILTER 2 TYPE 7..11 = filter 1's ANALOG machine): each slot's ANALOG state, a2f's slot layout
# (16 words: dnfw.engines.analog2.filters.program Z1 .. TRK), run by a2f.asm's one copy of a slot's work (wr_a2f_slot)
A2_SLOT_BYTES = 64
# the slot's record floats as stock's unpack makes them (dnfw.waverider.frame.RECORD_FIELDS), record +0x1c8 .. +0x208,
# built from FILTER 2's words each block for the slot it runs (stock.floats): a2f's slot work reads it as a record
# (its base REC_SH - REC_LO), the stock types' arms take FREQ RESO G KEY.T from it
REC_LO, REC_HI = 0x1C8, 0x20C
REC_SH = SAVE_M4 + 4                            # (2026-11-26: before A2_STATE, inside I5's window, BASE)
A2_STATE = REC_SH + REC_HI - REC_LO
C.update({n: REC_SH + off - REC_LO for n, off in (("gv", 0x1C8), ("fq", 0x1CC), ("rs", 0x1D0), ("rdel", 0x1EC),
                                                    ("ratk", 0x1F0), ("rdec", 0x1F4),
                                                    ("renv", 0x204), ("kt", 0x208))})
DATA_END = A2_STATE + 16 * A2_SLOT_BYTES
# 2026-11-26 (the DSP upload's room): wr_f2 sets I5 = BASE at its entry (the chain's I5 is set again by the displaced
# `I5 = DM(-24, I6)` at its exit; stock's C functions and a2f's slot work keep it) and reads and writes every word of
# its own within BASE +- 64 words as DM(k, I5): 4 bytes an access instead of 6 (program._base_text). The same words,
# the same operations
BASE = SCRATCH + 4 * 64
BASE_LO, BASE_HI = BASE - 4 * 64, BASE + 4 * 63
assert BASE_LO <= SCRATCH and REC_SH + REC_HI - REC_LO <= BASE_HI + 4
RUN_END = 0x31BC2C                              # FILTER 2's data on the builds that ran on the DN2 (v0.70.1-f2 ..)
assert DATA_END <= RUN_END, f"filter 2's data ends at {DATA_END:#x}, past what ran on units"
# the chain at ampsw's hook A (dnfw.waverider.ampsw SITE_A_*): wr_f2 replays the two instructions the JUMP displaced
RESUME_SW = 0x1C99B8
DISPLACED = ("R15 = DM(-33, I6);", "I5 = DM(-24, I6);")
