"""Per-track inserts (docs/design/effects/inserts.md): the design's numbers.

Two insert slots per track (2026-11-10, the User), each chosen by its M.SEL, mixed in by its MIX
(dry / wet), with up to six knobs of its own. Each runs per voice slot on the track's buffer in our own per-block pass, before the
stock chain (filter, amp, pan): mono, 32 samples, the machine's output (H1, docs additions-scope
§12). Their values come from the ColdFire in the sample pool's directory page: a byte a value,
0..127, 8 bytes a track (M.SEL, MIX, K1..K6).
"""

from __future__ import annotations

import math

FS = 48000
BLOCK = 32
TRACKS = 16

# M.SEL: 0 OFF, then the inserts in their build order (a type is a number 0..15 for good: the saved
# records keep it, so a type added later takes the next number). 2026-11-10: SUB DIST GATER RING
# (ported from Optimist, ports3) take 9..12. The ColdFire's M.SEL is a 0..127 value, each type a band
# of it: type = value x len(NAMES) / 128 (csrc/inserts/ins.c TYPES = len(NAMES))
# 2026-11-12: JUNO (Optimist's Juno-106 chorus, after the pan) takes 13.
# 2026-12-12 (fx-ports, the User: simple effects on FX 1/3's swaps): RECT 14, FLNG 15, FILT 16 (docs/design/effects/
# fx-ports-plan.md). 16 does not fit field 0's nibble: it is sent as field 0 = 16 (EXT_TYPE0), read back by program.record
OFF, FUZZ, TAPE, FOLD, CHOR, WIDE, HARM, FDN8, XDLY, SUB, DIST, GATER, RING, JUNO, RECT, FLNG, FILT = range(17)
NAMES = ("OFF", "FUZZ", "TAPE", "FOLD", "CHOR", "WIDE", "HARM", "FDN8", "XDLY", "SUB", "DIST", "GATER", "RING",
         "JUNO", "RECT", "FLNG", "FILT")
PORTS = (SUB, DIST, GATER, RING)                 # Optimist's four: each a builder part (dnfw.builder.parts)
PART = {SUB: "INS_SUB", DIST: "INS_DIST", GATER: "INS_GATER", RING: "INS_RING"}


def _ports_built() -> tuple[int, ...]:
    from ..builder import selection
    return tuple(t for t in PORTS if selection.on(PART[t]))


# the types the pass before the filter runs (mono, per voice): the tree's four, and those of Optimist's
# four this build has (dnfw.builder: a type left out plays as OFF)
BUILT = (FUZZ, TAPE, FOLD, HARM) + _ports_built() + (RECT, FLNG, FILT)
# 2.0 stage 3 (docs/design/dsp-load/plugins.md 10, item 1): the insert genies. Their DSP code is a unit of a lamp
# (dnfw.waverider.loader INS_UNITS), not in the base: the pre pass calls each through its genie table (program.genie_call),
# whose entries return at once until the loader patches them, so a genie with no lamp leaves its voices dry. Still BUILT:
# the pass runs their record (values, guard, smoothing) as for any type, and the ColdFire lists them
GENIE = (RECT, FLNG, FILT)                       # (item 6, 2026-12-13) FLNG and FILT back from af578ecb as genies
# 2.0 stage 4 (plugins.md 10.4, the User's go 2026-12-15): the other voice inserts leave the base too, after RECT, FLNG and FILT
# (their order is the genie table's and the units'). Unlike those three, their ColdFire side stays in the base (the User's
# choice: "presence only"): ins.c keeps their names, labels, defaults, routes and pages; a lamp's description only lists them
GENIE += tuple(t for t in (FUZZ, TAPE, FOLD, HARM, SUB, DIST, GATER, RING) if t in BUILT)
# the genies whose ColdFire data comes from their lamp's description (stage 3); the others' description says "installed" only
GDESC = (RECT, FLNG, FILT)
# 2.0 stage 3 item 2 (plugins.md 5): the base's DSP services for insert genies, in table order, ONLY EVER APPENDED (an entry's
# meaning never changes): the base's leaf subroutines a genie's unit may call (program.genie_call routes its calls through
# wr_in_abi_<name>, a 48-bit JUMP to the base's copy; the return is the leaf's own, through I12), then "none", the silence
# stub (straight back through C['gl']: wr_in_gnone). The lamp ABI record holds this list per version (lamp_abi.json
# "dsp_services"); the gate's abi step holds the table to it
ABI_DSP = ("none", "exp2", "fz_peak", "recip", "sine")   # (item 6) sine: FILT's coefficients
# (stage 4) the voice inserts' leaf calls into the base [M, scripts/effects_inventory.py]: AUTO's two halves (TAPE, FOLD, HARM)
# and TAPE's saturation
ABI_DSP += ("ins_auto_pre", "ins_auto_post", "tp_sat")
POST = (CHOR, WIDE, JUNO)                        # the types the pass after the pan runs (stereo)
# the genies the pass before the filter calls (program.genie_call; inserts.asm's genie table)
VOICE_GENIE = GENIE
# 2.0 stage 4 family 2 (plugins.md 10.4): the post pass's three leave the base too, each a unit the post pass calls through
# its own genie table (inspost.asm, post.genie_call); JUNO's unit is also the chorus send's TYPE JUNO (jsend: stock's
# chorus while it is not LIVE, the User's choice). Presence only, as the voice inserts. In the wish-fx lamp (the User)
POST_GENIE = POST
GENIE += POST_GENIE
BUS = (FDN8, XDLY)                               # the types the pass on the track's bus runs (dnfw.inserts.bus)
# 2.0 stage 4 family 6 (plugins.md 10.4.6): the two engines leave the base too, each a unit its host (fdn8.asm, xdly.asm)
# enters through its own genie table; the send FX's TYPE runs the same unit (not LIVE: the stock reverb, the stock delay).
# Presence only, in the wish-fx lamp
BUS_GENIE = BUS
GENIE += BUS_GENIE
TYPE_BITS = 4                                    # field 0 of a record: type | instance << TYPE_BITS
# (2026-12-12) a field 0 with nibble 0 and any higher bit is an extended type: 15 + (field 0 >> 4) (FILT: field 0 = 16).
# Nibble 0 was OFF alone (all zeros: OFF and MIX 0 send eight 0 fields; AUTO's bit 4 rides on FUZZ / TAPE, the instances
# on FDN8 / XDLY), so no record before this reads differently. The post and bus passes see nibble 0: not theirs
EXT_BASE = 15


def field0_of(typ: int) -> int:
    """the DSP's field 0 for type TYP (no instance, no AUTO bit)"""
    return typ if typ < 1 << TYPE_BITS else (typ - EXT_BASE) << TYPE_BITS


def type_of(f0: int) -> int:
    """field 0 -> the type the pre pass runs (program.record)"""
    t = f0 & ((1 << TYPE_BITS) - 1)
    return EXT_BASE + (f0 >> TYPE_BITS) if t == 0 and f0 else t
# 2026-11-28 (the User, fx1-swap): four slots a track: INSERT 1 (j 0, any type), then FX 1/3's swaps of BR, OVER and SRR
# (j 1, 2, 3: a voice insert or OFF, csrc/fxswap). INSERT 2 is gone (an old project's moves into a free swap, ins.c).
# Only j 0 can be a POST or BUS type: the post and bus passes walk the tracks' records 4 t alone. A swap runs per voice
# before the filter (stock's BR / OVER / SRR place), after INSERT 1 when that is a voice insert, before it otherwise
SLOTS = 4                                        # insert slots a track, run in order within the pre pass
RECORDS = TRACKS * SLOTS                         # record 4 t + j: track t's slot j
POST_SLOTS = TRACKS                              # the post pass's instances: one a voice slot (INSERT 1's)
FIELDS = 8                                       # a record: type | instance << 4, MIX, K1..K6 (0..127 each)

# where the values are: the pool's directory page, after the command block (dnfw.sampler.machines:
# names to 0xc08, the library ids to 0xe0c, the command block 0xf00..0xf18)
POOL_DDR = 0x84000000
PAR_OFFSET = 0xF80
PAR = POOL_DDR + PAR_OFFSET                       # (until 2026-11-10: 16 x 8 bytes, one slot)
# 2026-11-10, two slots: 32 records of eight 7-bit fields do not fit 0xf80..0x1000 as bytes, so they are
# packed (pack()): 8 groups of 4 records, 7 words a group, at PACK_OFFSET; the change word before them
# moves with every send. 0xf18..0x1000 is all that lies after the command block (0xf00 + 6 words) in
# the directory page, which loads never write past the command block.
GEN_OFFSET = 0xF18
PACK_OFFSET = 0xF20
PACK_WORDS = 56
GEN = POOL_DDR + GEN_OFFSET
PACK = POOL_DDR + PACK_OFFSET
assert PACK_OFFSET + 4 * PACK_WORDS == 0x1000
# 2026-11-28 (four slots): 64 records, 16 groups of 4 (group g: track g's four), 112 packed words. The first area above
# holds groups 0..7 (tracks 0..7); the second, the same 2 + 56 words, groups 8..15, in the slice area's free tail after
# FILTER 2's slot words (dnfw.filter2.design.slots_off: no load, page job or recording writes there). That tail is not
# zeroed at boot: the DSP reads area 2 only while its word 1 is AREA2_MAGIC. Each area its own change word; the DSP
# unpacks both when their sum moved (program.unpack)
AREA2_OFFSET = 0x7FF8300
GEN2 = POOL_DDR + AREA2_OFFSET
PACK2 = GEN2 + 8
AREA2_MAGIC = 0x46583153                          # 'FX1S' (bit 31 clear)
AREA_GROUPS = 8
assert RECORDS * FIELDS * 7 == 32 * 2 * PACK_WORDS
# the bus pass's L2 (dnfw.waverider.dsp.INSBUS_L2_LOAD: the 16 KB between the sample machines' code,
# which ends at 0x200bc300 since 1.1.1 (0x200bc000 before), and PERC's at 0x200be200 (0x200c0000 until 2026-11-12); clear of ports3's 0x200b1800..0x200b6000): its
# code, then its state
BUS_STATE = 0x200BD480                            # (dnfw.waverider.dsp.INSBUS_STATE_L2; 0x200bd280 until 2026-12-22 (multi-track cue: the code 0x200 longer); 0x200bd180 until 2026-12-21, the cue output's 0x100 under it; 0x200bd000 until 2026-11-12, the code's span + 0x180)
BUS_STATE_END = 0x200BE200                        # PERC's code starts here (dnfw.waverider.dsp.PERC_L2_LOAD)
# the unpacked records, then the last change word: in the pre pass's state (loaded with zeros). 2026-11-11 (perf):
# L1 (0x2e3000 + 0x600; was L2 0x200AFA00, 4 cycles an access): the pre and post passes' state and scratch are in
# L1 0x2e3000..0x2e4050, in the zeros that were PING's state (dnfw.waverider.dsp.INS_STATE_DM, POST_STATE_DM)
# 2026-11-28 (four slots): the records at the claim's start, the state moved to L1 block 2 (program.STATE)
TABLE = 0x2E3000
TABLE_BYTES = 4 * (RECORDS * FIELDS + 1)
# 2026-11-10 (perf): after them, three flags the pre pass's unpack sets when the records change: any
# record of a BUILT (pre), POST, BUS type. Each pass skips its 32 records' walk when its flag is 0
# (every record OFF to it: the walk would do nothing). A harness that writes TABLE writes FLAGS too.
FLAGS = TABLE + TABLE_BYTES
FLAG_WORDS = 4                                   # (2026-11-29: the fourth, any FX 1/3 swap record: program.bypass)
# the pre pass's L1 claim ends where the post pass's state starts (dnfw.waverider.dsp.POST_STATE_DM): 2026-12-12 (fx-ports)
# 64 B later (0x2e3a40 until then): RECT's word and COST_TAB's three more types (the post pass had 512 B free)
PRE_CLAIM_END = 0x2E3A80
assert FLAGS + 4 * FLAG_WORDS <= PRE_CLAIM_END


# 2026-11-11 (the User: "DSP: always run in slot order"): the passes run by stage (pre, post, bus), so a
# slot 1 of a POST or BUS type with a slot 2 of a BUILT type ran slot 2 first. In that pair slot 2 moves:
# the pre pass leaves it out and the bus pass runs it on the track's block (L and R, each its own state)
# after slot 1, so it acts on the summed voices after the filter, amp and pan. Every other pair as before.
# 2026-11-28: INSERT 2 gone, so no slot moves to the bus any more (2026-11-11..11-28: a slot 2 of a voice type under a
# slot 1 of POST or BUS ran on the track's bus, after it: design.MOVERS). The swaps stay at stock's place.
# 2026-11-29 (fx-cost): stock's per-slot BR / OVER / SRR stages, called from the chain sw 0x1c8ef1 (measured in the runner:
# each a CJUMP (DB) in a loop over the 16 slots, R15 counting 16 .. 1). Each call goes to its entry in inserts.asm
# (BYP_SW[k], program.bypass), which leaves the stage out for a slot whose track has swap k (FX 1/3's A, B, C): the
# swap replaces stock's work. (site, name, stock stage)
BYP_SITES = ((0x1C9459, "BR", 0xB8251B), (0x1C95C9, "OVER", 0x1CDB56), (0x1C95B4, "SRR", 0xB8265B))
BYP_EMIT = False                                 # (2026-12-07, fix5auto) the bypass code (program.bypass) is not emitted while dsp.BYP_ON is off
                                                 # (fxfix, 2026-11-29: nothing jumps to it): its 48-bit entries stay, as jumps to the walk, so
                                                 # every address is the same; about 200 bytes of the DSP upload (section 7's room)
BYP_SW = tuple(0xBD52C3 + 3 * k for k in range(len(BYP_SITES)))    # (0xBD5403 until 2026-12-22) after the entry's 48-bit JUMP
INS_ONE_SW = 0xBD52C3 + 3 * len(BYP_SITES)       # (0xBD5403 + until 2026-12-22, parains) the pre pass's one insert (dnfw.inserts.program.one), after the
                                                 # entry's and the swaps' 48-bit JUMPs (dnfw.waverider.dsp.INS_SW + 12)


def rec(t: int, j: int) -> int:
    """track T's slot J's record"""
    return SLOTS * t + j


def field0(table: bytes | list[int], r: int) -> int:
    return type_of(int(table[FIELDS * r]) & 0x7F)


def flags(table: bytes | list[int]) -> list[int]:
    """the FLAGS words for the unpacked records TABLE (64 x 8 fields): any record of a BUILT, a POST, a BUS type (as the
    DSP's program.set_flags; only the records 4 t can hold a POST or BUS type, the ColdFire's ins.c)"""
    types = {field0(table, r) for r in range(RECORDS)}
    swaps = any(int(table[FIELDS * rec(t, j)]) for t in range(TRACKS) for j in range(1, SLOTS))
    return [int(bool(types & set(g))) for g in (BUILT, POST, BUS)] + [int(swaps)]
# the routing's per-track blocks (docs/research/sharc/link-research.md §5, §7: 0x1c1f1e sums each voice slot's stereo
# block, x 14.125, into the block of the track the slot plays): L 32 floats at + 0x100 t, R at + 0x80
BUS_BLOCKS = 0x258F68
BUS_R = 0x80
FDN8_SW, XDLY_SW = 0xBD5000, 0xBD1880                 # (XDLY 0xBD1980, 0xBD1A00, 0xBD1B00 until 2026-12-19, 0xBD1C00 until 2026-12-18, XDLY 0xBD5200 until the 2.0 + fdn8clear merge, 0xBD7A40 until stage 4 family 6) the engines' entries (dnfw.waverider.dsp FDN8_SW, XDLY_SW)
BUFFERS = 0x254A60                                # the 16 voice slots' buffers (dnfw.perc.program.BUFFERS)
ROUTE = 0x257898                                  # 16 x s16: the track each voice slot plays (the frame's
                                                  # 0xa5a + 2 s, from the ColdFire's slot map 0x80005308;
                                                  # docs/research/sharc/link-research.md §7)

# FUZZ: K1 DRIV, K2 TONE, K3 BIAS, K4 PRE, K5 GATE, K6 LEV
FZ_DRIVE_OCT = 8.0                                # DRIV: 2^(8 p), 0 .. 48 dB into the clip
FZ_TONE_LO, FZ_TONE_SPAN = 300.0, 40.0            # TONE: 300 Hz x 40^p (300 Hz .. 12 kHz)
FZ_BIAS_MAX = 0.6                                 # BIAS: an offset into the clip (even harmonics)
FZ_PRE_MAX = 3.0                                  # PRE: + 3 x the highs above 700 Hz into the clip
FZ_PRE_A = 1.0 - math.exp(-2 * math.pi * 700.0 / FS)
FZ_GATE_MAX = 0.05                                # GATE: below this (-26 dB) the fuzz closes
FZ_ENV_REL = math.exp(-1.0 / (0.04 * FS))         # the gate's follower: 40 ms release
FZ_GATE_K = 1.0 - math.exp(-1.0 / (0.01 * FS))    # the gate's own smoothing, 10 ms
FZ_DC_R = 1.0 - 2 * math.pi * 20.0 / FS           # the DC blocker after the clip: 20 Hz
IN_MAX = 4.0                                      # the input is held to +-4 (a hot machine)
W_TONE = -2 * math.pi * FZ_TONE_LO / FS / math.log(2)
LOG2_TONE_SPAN = math.log2(FZ_TONE_SPAN)

STATE_WORDS = 8                                   # per voice slot: the type's state (words 0..5), the track
                                                  # it last played (6), the last M.SEL (7)

# TAPE: K1 DRIV, K2 WOW, K3 WRAT, K4 FLUT, K5 AGE, K6 HISS. A soft saturation (a Pade tanh, x 1..8
# in), a short delay moved by a slow wow and a faster flutter (the pitch wobble), the high loss of
# age, hiss. Per track a ring of TP_RING samples in DDR (zeros at power-on).
TP_DRIVE_OCT = 3.0                                # DRIV: 2^(3 p), x 1 .. 8 into the saturation
TP_SAT_MAX = 3.0                                  # the Pade tanh's input, held to +-3 (where it is 1)
TP_D0 = 128.0                                     # the delay's centre, samples (2.7 ms)
TP_WOW_MAX = 72.0                                 # WOW: up to 1.5 ms either way
TP_WRAT_LO, TP_WRAT_SPAN = 0.1, 20.0              # WRAT: 0.1 Hz x 20^p (0.1 .. 2 Hz)
TP_FLUT_MAX = 12.0                                # FLUT: up to 0.25 ms either way
TP_FLUT_HZ = 7.3
TP_AGE_HI = 16000.0                               # AGE: the high loss, 16 kHz x 2^(-3 p) (16 .. 2 kHz)
TP_HISS_MAX = 0.03                                # HISS: p^2 x this, white noise
TP_RING = 512                                     # samples a track
RING_COST = 6_050                                 # clearing one, cycles (the SHARC runner, 2026-12-19): the guard's bound of the block it is in
TP_RING_DDR = 0x82560000                          # 64 x 2 KB, (voice slot, insert slot) i = 4 s + j (2026-11-28: after
                                                  # the chorus send's JUNO; 0x82500000, 32 x 2 KB, until then)
PH_PER_HZ = BLOCK / FS * 2 ** 32                  # a block's phase step per Hz, of 2^32
TP_FLUT_INC = round(TP_FLUT_HZ * PH_PER_HZ)
W_AGE = -2 * math.pi * TP_AGE_HI / FS / math.log(2)
LOG2_WRAT_SPAN = math.log2(TP_WRAT_SPAN)
LCG_A, LCG_C = 1664525, 1013904223

# FOLD: K1 AMNT, K2 SYMM, K3 SHPE, K4 TONE, K5 LEV. Gain 2^(4 p) (x 1 .. 16) and an offset (SYMM, 64
# none) into a wavefolder: triangle at SHPE 0, sine at 127; a DC blocker, TONE a one-pole, LEV.
FD_GAIN_OCT = 4.0
FD_SYMM_ZERO = 64 / 127                           # (2026-11-29, fx-cost) SYMM's no-bias point: the knob's 64
FD_BIAS_MAX = 1.0                                 # SYMM: (p - 0.5) x 2 x this
FD_OFFSET = 64.0                                  # (keeps the fold's argument positive for TRUNC)
# HARM: K1 AMNT, K2 FREQ, K3 EVEN, K4 TONE, K5 LEV. The band above FREQ (a one-pole high-pass, 500 Hz
# x 16^p) driven x 4 into Chebyshev-like shapers: b^2 (even) and 4 b^3 - 3 b (odd), mixed by EVEN, a
# DC blocker, TONE a one-pole, added to the dry track at AMNT x 0.5, LEV.
HM_FREQ_LO, HM_FREQ_SPAN = 500.0, 16.0
HM_DRIVE = 4.0
HM_AMNT_MAX = 0.5
W_HM = -2 * math.pi * HM_FREQ_LO / FS / math.log(2)
LOG2_HM_SPAN = math.log2(HM_FREQ_SPAN)

# -- SUB, DIST, GATER, RING: ported from Optimist (GPL-3.0-only, the User's own), firmware/src/fx/insfx/insfx.c
# (ifx_mod: RING, SUB), firmware/src/fx/fx.c (dist_gains, dist_run: DIST), firmware/src/fx/insfx/gater.c
# (GATER); rewritten here in float32 for the SHARC (docs/design/effects/inserts.md). Mono, before the filter, in either
# insert slot; each (voice slot, insert slot) its own state.

# SUB: K1 LEV, K2 BAND, K3 TONE, K4 OCT, K5 DRY. An octave down (OCT 64..127: two): a flip-flop on the
# zero crossings of the band under BAND (a one-pole, 110 Hz x 8^p), a Schmitt trigger at 1/8 of its
# envelope (fast up, slow down); a square at that envelope's level (the second flip-flop toggles on the
# first's rising edges), rounded by TONE (a one-pole, 60 Hz x 16^p), x LEV, added to the dry x DRY.
SB_BAND_LO, SB_BAND_SPAN = 110.0, 8.0
SB_TONE_LO, SB_TONE_SPAN = 60.0, 16.0
W_SB = -2 * math.pi * SB_BAND_LO / FS / math.log(2)
LOG2_SB_SPAN = math.log2(SB_BAND_SPAN)
W_ST = -2 * math.pi * SB_TONE_LO / FS / math.log(2)
LOG2_ST_SPAN = math.log2(SB_TONE_SPAN)
SB_UP, SB_DN = 1.0 / 8, 1.0 / 1024                # the envelope: ~0.2 ms up, ~21 ms down (Optimist's >>3, >>10)
SB_THR = 1.0 / 8                                  # the trigger's threshold, of the envelope

# DIST: K1 DRIV, K2 TONE, K3 BIAS, K4 LOW, K5 LEV. Optimist's DIST: the drive relative to the voice's peak
# (a follower, instant up, ~0.35 s down, and since 2026-11-21 the block's own largest |x|, program.fz_peak: DRIV means
# the same clipping on a quiet and a loud note, from a hit's first block on), 0.5x ..
# 48x into FUZZ's clip (its bias, DC blocker and TONE), the band under LOW (a one-pole, 20 Hz x 16^p) kept
# out of the clip and added back dry, then back to the peak's level with a make-up (/ 1.5 min(G, 1)),
# x LEV x 2. It runs FUZZ's sample loop (program.fz_loop) with its own block values.
DS_DRIVE_LO, DS_DRIVE_OCT = 0.5, math.log2(96.0)  # DRIV: 0.5 x 2^(6.58 p), 0.5x .. 48x
DS_FLOOR = 0.1                                    # the peak's floor (near silence is not driven to full)
DS_REL = math.exp(-1.0 / (0.35 * FS))             # the peak's release, a sample
DS_LOW_LO, DS_LOW_SPAN = 20.0, 16.0
W_DL = -2 * math.pi * DS_LOW_LO / FS / math.log(2)
LOG2_DL_SPAN = math.log2(DS_LOW_SPAN)
DS_LEV_MAX = 2.0

# AUTO (2026-11-12, the User: "auto adjust level"): DIST, FOLD and HARM's knob G (stored field 5), on (64..127) or off
# (0..63; 0 in every record saved before it). On, the wet (after PGAIN) is scaled so that its power follows the dry's
# (the clamped input's) times PGAIN's own gain T: c = T x sqrt(Pin / Pout), each power a one-pole of ~50 ms over the
# blocks' mean squares, both floored (silence: c = T), Pin / Pout held to 2^+-12. Off, c = 1.0 (bit-identical). The
# powers update every block, on or off, so a switch to on starts from the voice's level. Two words per (voice slot,
# insert slot), and per moved slot 2 (L and R), in L2 after the bus pass's moved state (zeros at power-on; zeroed
# with the insert's state when its type or track changes)
AUTO_TYPES = (DIST, FOLD, HARM, RECT)            # (RECT: 2026-12-12, DIST's AUTO)
# 2026-11-13 (the User: PGAIN on F and AUTO on G on every distortion): FUZZ's six fields are all its knobs, so its AUTO
# rides in field 0's instance bits (FUZZ has no instance): bit 4 (FZ_AUTO_BIT), on or off; GATE goes to page 2
FZ_AUTO_BIT = 1 << TYPE_BITS
# TAPE (2026-11-13): AUTO the same bit; PGAIN, which TAPE never had, in a word area of its own (all six fields are its
# knobs): a byte a record (record i: byte i % 4 of word i // 4), 7-bit two's complement dB, -32..+31 (0: unity, x 1.0
# exactly, so every record before it and the area's zeros before the ColdFire's first send are bit-identical), at
# TP_PG_DDR (the arbiter: pool DDR TABLE_READY + 0x100..+0x120, after the READY page's two words; link.c sends it)
from ..sampler import machines as _SM          # noqa: E402
TP_PG_DDR = POOL_DDR + _SM.TABLE_READY + 0x100
TP_PG_WORDS = TRACKS // 4                         # 2026-11-28: a byte a track (INSERT 1's; a swap's TAPE is 0 dB)
TP_PG_DB = 1.0 / 6.020599913279624                # 1 dB in octaves (exp2)
AUTO_ON = 0.5                                     # p6 = field 5 / 127 above this: on (the page writes 0 or 127)
AUTO_TAU = 0.05
AUTO_A = 1.0 - math.exp(-BLOCK / (AUTO_TAU * FS))
FRESH_K = 4.0                                    # (2026-12-07, fix5auto) a block whose input power is over K x its Pin starts a note: AUTO seeds again
AUTO_FLOOR = 1e-8                                 # a power (-80 dB)
AUTO_R_MIN, AUTO_R_MAX = 2.0 ** -12, 2.0 ** 12
# 2026-11-12 (the guard's hold, perc.guard.ins_gate): the same instances' aux words are 4: AUTO's Pin, Pout, the
# gate's out count, the last block's wet - dry difference at its last sample (program.smooth)
AUX_WORDS = 4
AUTO_L2 = 0x200BDA00                              # 64 x 4 words: the pre pass's (voice slot, insert slot) i
AUTO_END = AUTO_L2 + 4 * AUX_WORDS * RECORDS      # (2026-11-28: the moved slot 2s' 32 gone, the swaps' 32 in)
# the bus instances' (FDN8's then XDLY's): word 2 the gate's out count (guard.ins_gate; the fade is bus.blend's MIX)
BUS_AUX_L2 = AUTO_END
BUS_AUX_END = BUS_AUX_L2 + 4 * AUX_WORDS * 12      # (FDN8_INSTANCES + XDLY_INSTANCES, below)
# 2026-11-12 (opt-host's measure: a per-voice insert runs on every slot its track owns, sounding or not; A09's T9 owns
# 14): each per-voice instance's quiet mark (program.quiet): the change word + 1 when its last run, on all-zero input,
# left zero output and its state and AUTO words as they were; 0 otherwise. The pre pass's 32, then the moved 32
QUIET_L2 = BUS_AUX_END
QUIET_END = QUIET_L2 + 4 * RECORDS
assert QUIET_END <= 0x200BE100 <= BUS_STATE_END     # the bus pass's room (the arbiter, 2026-11-12)
# the post pass's (CHOR WIDE JUNO): its instances' aux words (32 x 4: the last wet - dry, L and R, the gate's out
# count) and its gate's own words (8: its L1 scratch is full), in the Monomachine L2 scratch (the arbiter,
# 2026-11-12: +0x3440..+0x36c0; a loaded span, zeros at every DSP load)
POST_AUX_L2 = 0x200A7440
POST_GW_L2 = POST_AUX_L2 + 4 * AUX_WORDS * POST_SLOTS
POST_AUX_END = POST_GW_L2 + 4 * 8
assert POST_AUX_END <= 0x200A76C0

# -- 2026-12-12 (fx-ports, the User): RECT, FLNG, FILT, mono before the filter, on FX 1/3's swaps and INSERT 1
# (docs/design/effects/fx-ports-plan.md). Ported from Optimist (GPL-3.0-only, the User's own): firmware/src/fx/insfx/
# insfx.c (ifx_drive IFX_RECT, ifx_fl_side), firmware/src/fx/fx.c (tflt_block, tflt_run), dsp.c tsvf_coef.
# RECT: K1 RECT, K2 DRIV, K3 TONE, K4 LOW, K5 PGAIN, K6 AUTO. DIST's path (fz_loop) with u = max(u, c u) after the drive,
# c = 1 - 2 p_RECT (1 clean, 0 the half-wave, -1 the full wave: Optimist's blend u + r (|u| - u) / 2, r = 2 p); no BIAS
RC_K = 2.0
# FLNG: K1 DPTH, K2 DLY, K3 RATE, K4 FDBK. Optimist's flanger line (ifx_fl_side) in the instance's TAPE ring: the delay
# d = top - DPTH (top - FL_D_MIN) (1 - tri^2), top = FL_D_MIN + FL_D_SPAN p_DLY (0.25 .. 5 ms), tri Optimist's triangle of
# the phase; the ring takes x + FDBK v; wet = x / 2 + v / 2 - dc (dc a one-pole on v / 2, Optimist's ~13.7 Hz blocker)
FL_D_MIN, FL_D_SPAN = 12.0, 228.0
FL_RATE_LO, FL_RATE_SPAN = 0.05, 100.0            # RATE: 0.05 x 100^p Hz (CHOR's law); 45: 0.256 Hz, Optimist's IFX_FL_RATE
LOG2_FL_SPAN = math.log2(FL_RATE_SPAN)
FL_FB_MAX = 0.85                                  # FDBK: 0.85 p (Optimist's 0 .. 0.85)
FL_DC_K = 1.0 - (1.0 - 1.0 / 512) ** (44100 / FS)  # Optimist's >> 9 a sample at 44.1 kHz, the same time constant here
assert FL_D_MIN + FL_D_SPAN + 2 + BLOCK < TP_RING and FL_D_MIN >= 2
# FILT: K1 FILT (64 off, below a low-pass closing, above a high-pass opening), K2 RESO. Optimist's DJ filter: v = K1 - 64,
# the cutoff index (0..127 on CUTOFF_HZ = 30 x (16000 / 30)^(index / 127)) LP 127 + 1.40625 v, HP 1.40625 v, gliding at
# most FT_GLIDE a block; a TPT SVF (Simper), damping k = 2 - reso FT_RESO_K, reso = 40 + 70 p_RESO
FT_CUT_LO, FT_CUT_HI = 30.0, 16000.0
FT_IDX_LOG2 = math.log2(FT_CUT_HI / FT_CUT_LO) / 127
FT_IDX_K = 360 / 256                              # index a step of v (Optimist's v x 90 x 4 >> 8)
FT_GLIDE = 1.5 * 44100 / FS                       # index a block (Optimist's 384 >> 8 a 32-sample block at 44.1 kHz)
FT_RESO_LO, FT_RESO_SPAN = 40.0, 70.0
FT_RESO_K = 7600 / 127 / 4096                     # tsvf_coef: k = 8192 - reso x 7600 / 127 in Q12
FT_PH_PER_HZ = 2 ** 31 / FS                       # g = tan(pi f / FS): the sine's phase (of 2^32) per Hz
# WIDE's AP mode (K5 above 63): d = AP4(m) - m, Optimist's ifx_width (WIDE_FINE): four first-order all-passes y = c u + s,
# s = u - c y, c from Felucca's PH_A (entries 8..24, Optimist's quarter around the middle) at the block's middle, swept by
# Optimist's triangle at 0.1 Hz (IFX_WD_RATE 13); the phase = the DSP's block counter x 32 inc + 16 inc
WD_AP_ON = 0.5                                    # p5 above this: AP
WD_PH_A = (-16038, -15998, -15955, -15906, -15853, -15793, -15727, -15653, -15572, -15481, -15381, -15270, -15147,
           -15012, -14862, -14696, -14514, -14313, -14092, -13849, -13582, -13290, -12970, -12621, -12240, -11825, -11375,
           -10886, -10356, -9784, -9166, -8500, -7783)   # Optimist's IFX_PH_A (Q14, at 44.1 kHz)


def wd_ap_table(fs: float = FS) -> tuple[float, ...]:
    """PH_A's entries 8..24 as float coefficients at FS (each entry's break frequency at 44.1 kHz kept), and entry 24
    once more (the last interval's top, read when the triangle's place is 16 exactly)"""
    out = []
    for q in WD_PH_A[8:25]:
        a = q / 16384
        if fs == 44100:
            out.append(a)
            continue
        f = math.atan((1 + a) / (1 - a)) * 44100 / math.pi
        t = math.tan(math.pi * f / fs)
        out.append((t - 1) / (t + 1))
    return tuple(out + out[-1:])


WD_AP_HZ = 0.05 * 800 ** (13 / 127)               # Optimist's LFO_HZ at rate 13 (~0.099 Hz)
WD_AP_INC = round(WD_AP_HZ / FS * 2 ** 32)        # the phase step a sample, of 2^32

# RING: K1 FREQ, K2 SHPE, K3 AM, K4 LEV. The voice times a sine of 26 Hz x 100^p (26 Hz .. 2.6 kHz,
# Optimist's range, an exponential knob); SHPE drives the sine into a clip (x 1 .. 16: towards a square);
# AM lifts the carrier towards 1 (0: ring, 127: the dry); LEV.
RG_LO, RG_SPAN = 26.0, 100.0
LOG2_RG_SPAN = math.log2(RG_SPAN)
RG_PH_PER_HZ = 2 ** 32 / FS                       # a sample's phase step per Hz, of 2^32
RG_SHAPE_MAX = 15.0

# GATER: K1 DPTH, K2 PATN, K3 RATE, K4 SHPE, K5 SWNG. Optimist's trance gate: 16 patterns of 16 steps,
# each step a note value of the tempo; an open step ('x') is a pulse, open to its end, or to its middle
# when the next step is open too; the gain follows open / closed (closed: 1 - DPTH) at a bounded slope
# (SHPE: a ramp of 2^((SHAPE - 127) / 16) / 2 of a step, held to 1 .. 171 ms); SWNG makes each pair's first
# step longer (+ 0 .. 50 %). The phase: Q28 a step, 2^32 the 16 steps (it wraps by itself), run from
# the tempo (the frame's BPM x 120); the ColdFire's clock word (CLK) puts it on the sequencer's place.
GT_PAT = (0xFFFF, 0x5555, 0x1111, 0x0101, 0x4444, 0xAAAA, 0x9249, 0x1041,
          0x6D6D, 0xB6DB, 0xB777, 0xDAB5, 0xDDDD, 0xBBBB, 0x1449, 0x4949)   # Optimist's IGT_PAT, bit k step k
GT_PAT_NAMES = ("16TH", "8TH", "4TH", "HALF", "OFF8", "OF16", "DOT8", "DOT4",
                "TRN1", "TRN2", "TRN3", "TRN4", "GALP", "RGAL", "CLAV", "TRSL")
GT_RATE = (192, 96, 48, 32, 24, 16, 12, 6)        # RATE: a step in ticks of 1/96 beat (a 16th = 24)
GT_RATE_NAMES = ("1/2", "1/4", "1/8", "1/8T", "1/16", "1/16T", "1/32", "1/64")
GT_STEP = 1 << 28
GT_PAIR = 2 * GT_STEP
GT_SWING_MAX = 0.5
GT_SMAX, GT_SMIN = 1.0 / 48, 1.0 / 8192           # the closure's slope a sample (48 .. 8192 samples)
GT_SHAPE_OCT = 127.0 / 16
GT_TOL_TICKS = 2                                  # the clock word moves the phase when it is this far off
FRAME = 0x25C48C                                  # the DSP's frame copy (dnfw.perc.machines.FRAME)
TEMPO = FRAME + 216                               # its word 108: BPM x 120 (dnfw.sampler.program.TEMPO_OFFSET)
TICKS_PER_BPM120 = 1.0 / 112500                   # 1/96-beat ticks a block (32 samples) per BPM x 120
# The ColdFire's clock word: bit 31 playing, bits 0..11 the sequencer's place since PLAY in ticks of 1/96
# beat (a 16th of the pattern's own tempo = 24) modulo GT_WRAP (8 bars: every RATE's 16 steps divide it).
# The pass acts only on a word that changed since the slot last looked: playing, it puts the phase there
# when it is more than GT_TOL_TICKS off; 0 (or a word with bit 31 clear): the phase runs on from the
# tempo (Optimist's stopped behaviour). 2026-11-10, two slots: the values fill 0xf18..0x1000, so the
# clock word is the values' word 1 (GEN + 4, until now sent as zero by ins.c ins_words; ports3 had it at
# 0xf7c, now inside PACK). No ColdFire writes it yet: GATER runs from the tempo.
CLK_OFFSET = GEN_OFFSET + 4
CLK = POOL_DDR + CLK_OFFSET
GT_WRAP = 3072
assert all(GT_WRAP % (16 * d) == 0 for d in GT_RATE)
assert GEN_OFFSET < CLK_OFFSET < PACK_OFFSET

# -- after the pan: the voice in stereo (dnfw.inserts.post). Each voice slot's stereo block, as the
# stock voice chain leaves it for the FX sends (sw 0x1c1738) and the routing (0x1c1f1e): L 32 floats at
# STEREO + 0x100 s, R at + 0x80 (byte addresses; docs/design/effects/inserts.md "After the pan")
STEREO = 0x257EE8
STEREO_STRIDE = 0x100
STEREO_R = 0x80
POST_RING = 1024                                  # samples a voice slot (21.3 ms), CHOR's or WIDE's
POST_RING_COST = 2 * RING_COST                    # clearing one, cycles: twice TAPE's words, the same kind of loop [E]
POST_RING_DDR = 0x82510000                        # 16 x (4 KB + 16), a voice slot (post.py: mirror words, then the ring)
POST_RING_STRIDE = 4 * POST_RING + 16             # perf 2026-11-11: CHOR's second tap of a read at the ring's first word;
POST_MIRROR = 3                                   # 2026-11-12: three mirror words of the ring's last (JUNO's 4-point reads)
assert POST_RING_DDR + POST_SLOTS * POST_RING_STRIDE <= 0x82550000   # the chorus send's JUNO after them

# WIDE: K1 WDTH, K2 TIME, K3 BASS, K4 TONE. Mid and side; the side times 2 WDTH, plus the mid delayed by
# TIME (0.5 .. 20 ms), high-passed at BASS (40 .. 640 Hz: the lows stay mono) and TONE'd, times WDTH.
WD_D_MIN, WD_D_SPAN = 24.0, 936.0                 # TIME: 24 + 936 p samples
WD_BASS_LO, WD_BASS_SPAN = 40.0, 16.0
W_WB = -2 * math.pi * WD_BASS_LO / FS / math.log(2)
LOG2_WB_SPAN = math.log2(WD_BASS_SPAN)

# CHOR: K1 DPTH, K2 RATE, K3 DLY, K4 VOIC, K5 WDTH, K6 FDBK. One to four voices reading one ring (the
# mid, plus FDBK x the wet), each its own delay DLY + DPTH x a sine a quarter turn from the last, spread
# left / right by WDTH; MIX the dry / wet.
CH_DLY_MIN, CH_DLY_SPAN = 240.0, 480.0            # DLY: 5 .. 15 ms
CH_DEP_MAX = 192.0                                # DPTH: up to 4 ms either way (so a read is >= 48 back)
CH_RATE_LO, CH_RATE_SPAN = 0.05, 100.0            # RATE: 0.05 .. 5 Hz
LOG2_CR_SPAN = math.log2(CH_RATE_SPAN)
CH_VOICES_K = 3.99                                # VOIC: 1 + trunc(3.99 p) voices
# FDBK (2026-11-16, the User: "why chor feed back goes only to 70 %", then "as high as safe"): 1 - (1 - CH_FB_MAX)^p, so
# the feedback's decay time doubles every ~25 steps and the top is fine-grained (FDN8 SIZE's idea); FDBK 0 is exactly 0.
# The loop's gain is at most FDBK at every setting (each voice's read is a convex mix of two ring words, the voices'
# L + R gains sum to 2 / voices: the wet's mid is their mean), so any top under 1 is stable; the top is set by level.
# The sweep (64 corners: 1..4 voices, DPTH RATE DLY WDTH 0 / 127; a sine on the comb's resonance, a chirp, noise, a
# square, all full scale): no runaway up to 0.99. At 0.97: worst peak +31.6 dB over the input's (that sine; chirp
# +22.9, noise +21.9; 0.7 gave +13.0 / +12.0 / +11.7), slowest decay -15.4 dB/s (-60 dB in 3.9 s). 0.7 until then,
# linear in the knob.
CH_FB_MAX = 0.97
CH_FB_LOG2 = math.log2(1.0 - CH_FB_MAX)              # FDBK = c0 - 2^(p CH_FB_LOG2)
CH_FB_C0 = 0.9999998807907104                     # c0: the DSP's exp2(0) (fdn8.ref EXP2_C[0], 1 - 2^-23), so FDBK 0 is 0.0
assert CH_DLY_MIN - CH_DEP_MAX >= BLOCK + 2       # every read is of an earlier block's samples
assert CH_DLY_MIN + CH_DLY_SPAN + CH_DEP_MAX + BLOCK + 2 < POST_RING
assert WD_D_MIN + WD_D_SPAN < POST_RING

# JUNO (2026-11-12, the User): Optimist's JUNO CHORUS (firmware/src/fx/junocho/juno_cho.h, GPL-3.0-only: fm-106's
# model of the Juno-106's MN3009 BBD chorus, after KR-106). K1 MODE (I / II / I+II, thirds of 0..127), MIX the
# dry / Juno blend as Optimist's (MIX 127: dry x 0.863 + taps x 1.257). The mid into one line; two taps in antiphase
# around 3.5 ms moved by a triangle LFO, each read by 4-point Hermite and low-passed (the BBD's 2nd-order Butterworth),
# out L = l gd + tap L gw, R = r gd + tap R gw. Optimist runs at 44.1 kHz in Q15: its integers, as times and Hz, here
# at 48 kHz (juno_consts). The triangle is taken at the block's ends and moved linearly across it (exact but in a
# block holding a corner of it).
JN_FS0 = 44100                                    # Optimist's rate
JN_BASE0 = 154                                    # its taps' centre, d (16.16 >> 16); a read is 1 + d samples back
JN_DEPTH0 = (94, 75, 10)                          # x the triangle (-32768 .. 32766) >> 16: +-47 / 37.5 / 5 samples
JN_INC0 = (50098, 82068, 765109)                  # the triangle's phase step a sample, of 2^32 (0.514 / 0.843 / 7.86 Hz)
JN_LP0 = (27066, 11534, 9527)                     # the low-pass's g, a1, a2 (Q15; 2nd-order Butterworth, ~9.7 kHz)
JN_GD, JN_GW = 21209 / 32768, 30892 / 32768       # MIX 127's dry and taps' gains (the Juno's IC6 summer)
JN_MODES = 3
JN_MODE_K = JN_MODES * 127 / 128                  # MODE = trunc(K1 / 127 x this): 0..42 I, 43..85 II, 86..127 I+II


def juno_consts(fs: float = FS) -> dict:
    """Optimist's integers as times and Hz, at FS: base (the taps' centre: a read 1 + base samples back), dep[mode]
    (samples a unit of the triangle, -32768 .. 32766), inc[mode] (the phase step a sample, of 2^32), g, a1, a2 (the
    low-pass: g = tan(pi fc / fs), its fc and damping those Optimist's Q15 values hold at 44.1 kHz)"""
    k = fs / JN_FS0
    g0, a10 = JN_LP0[0] / 32768, JN_LP0[1] / 32768
    wc = math.atan(g0) * JN_FS0                   # pi fc
    damp = (1 / a10 - 1) / g0 - g0                # a1 = 1 / (1 + g (g + damp))
    g = math.tan(wc / fs)
    a1 = 1 / (1 + g * (g + damp))
    if fs == JN_FS0:                              # (at Optimist's own rate: its very values)
        g, a1, a2 = g0, a10, JN_LP0[2] / 32768
    else:
        a2 = g * a1
    return {"base": (1 + JN_BASE0) * k - 1, "dep": tuple(d * k / 65536 for d in JN_DEPTH0),
            "inc": tuple(round(i / k) for i in JN_INC0), "g": g, "a1": a1, "a2": a2}


JN = juno_consts()

# the chorus SEND's TYPE JUNO (dnfw.inserts.jsend, docs/design/effects/inserts.md "The chorus send"): TYPE the send pages' twelfth
# word (csrc/fxpage fxp_words w[11], sent by link.c at 0xED0 + 44; 0 until sent: STOCK); MIX and MODE the chorus
# page's DPTH and SPD, kit slots 25 and 26 in the DSP's frame image (0x25c48c + 0x9c8 + 2 k: 0x9fa the high half of
# 0x25ce84, 0x9fc the low half of 0x25ce88), 8.8 (knob x 256); its state words and ring in DDR after the moved TAPE rings
JS_TYPE = POOL_DDR + 0xED0 + 4 * 11
JS_STOCK, JS_JUNO = 0, 1
JS_DPTH_WORD, JS_SPD_WORD = 0x25CE84, 0x25CE88
JS_KNOB_K = 1.0 / (127 * 256)
JS_STATE = 0x82550000                             # 8 words: s0..s5, the last TYPE run (then 8 spare)
JS_RING = JS_STATE + 0x40 + 4 * POST_MIRROR       # 1,024 floats, three mirror words before them
JS_END = JS_RING + 4 * POST_RING
assert JS_END <= TP_RING_DDR and TP_RING_DDR + RECORDS * 2048 <= 0x82800000   # (FDN8_RING_DDR, below)
assert JN["base"] - JN["dep"][0] * 32768 - 3 >= BLOCK    # every read is of an earlier block's samples
assert JN["base"] + JN["dep"][0] * 32768 + 3 < POST_RING - BLOCK


def _groups(v: list[int], g0: int, g1: int) -> list[int]:
    out = []
    for g in range(g0, g1):
        f = v[32 * g:32 * g + 32]
        x = f[28] | f[29] << 7 | f[30] << 14 | f[31] << 21
        for w in range(7):
            out.append(f[4 * w] | f[4 * w + 1] << 7 | f[4 * w + 2] << 14 | f[4 * w + 3] << 21
                       | ((x >> 4 * w) & 0xF) << 28)
    return out


def pack(table: bytes | list[int], gen: int) -> list[int]:
    """the 2 + 56 words the ColdFire sends from GEN_OFFSET (csrc/inserts/ins.c ins_take, area 1): the change
    word, a zero (CLK, GATER's clock word: no ColdFire writes it yet), then each group g of 4 records, g 0..7 (fields n =
    0..31, record 4 g + n // 8, field n % 8): word w holds fields 4w .. 4w+3 in its bits 0..27 (7 each); fields 28..31
    are X = the words' top nibbles (word w's at bit 4w), field 28 + m = X >> 7m. Values past 127 are cut to 7 bits."""
    v = [int(x) & 0x7F for x in table]
    assert len(v) == RECORDS * FIELDS
    return [gen & 0xFFFFFFFF, 0] + _groups(v, 0, AREA_GROUPS)


def pack2(table: bytes | list[int], gen: int) -> list[int]:
    """(2026-11-28) area 2's 2 + 56 words, sent to AREA2_OFFSET: its change word, AREA2_MAGIC, groups 8..15"""
    v = [int(x) & 0x7F for x in table]
    assert len(v) == RECORDS * FIELDS
    return [gen & 0xFFFFFFFF, AREA2_MAGIC] + _groups(v, AREA_GROUPS, 2 * AREA_GROUPS)


def areas(table: bytes | list[int], gen: int) -> list[tuple[int, list[int]]]:
    """(2026-11-28) [(address, words)] of both areas for TABLE, each with change word GEN (a harness's write)"""
    return [(GEN, pack(table, gen)), (GEN2, pack2(table, gen))]


def records(*pars: bytes | None) -> bytes:
    """slot j's 16 records (8 bytes a track, as the one-slot layout was), j = 0.. in order -> the 64 records (track t's
    slot j at 8 (4 t + j)); a slot not given: OFF"""
    out = bytearray(8 * RECORDS)
    assert len(pars) <= SLOTS
    for j, src in enumerate(pars):
        if not src:
            continue
        for t in range(TRACKS):
            out[8 * rec(t, j):8 * rec(t, j) + 8] = src[8 * t:8 * t + 8]
    return bytes(out)


def unpack(words: list[int]) -> list[int]:
    """pack's inverse (the DSP's unpack, dnfw.inserts.program): 7 words a group -> 32 fields a group"""
    out = []
    for g in range(len(words) // 7):
        x = 0
        for w in range(7):
            a = words[7 * g + w]
            out += [a & 0x7F, (a >> 7) & 0x7F, (a >> 14) & 0x7F, (a >> 21) & 0x7F]
            x = (x >> 4) | (a >> 28) << 24
        out += [x & 0x7F, (x >> 7) & 0x7F, (x >> 14) & 0x7F, (x >> 21) & 0x7F]
    return out


# -- the bus inserts (dnfw.inserts.bus): FDN8 and XDLY per track, on the routing's per-track bus.
# Instances (the User, 2026-11-10: as many as memory allows, never at the voices' cost): each in its
# own DDR, given to a slot by the ColdFire for as long as the slot keeps the type
FDN8_INSTANCES = 8
FDN8_RING_DDR, FDN8_RING_STRIDE = 0x82800000, 0x80000      # 8 x 512 KB (aligned to its size: the ring's mask)
XDLY_INSTANCES = 4
assert BUS_AUX_END == BUS_AUX_L2 + 4 * AUX_WORDS * (FDN8_INSTANCES + XDLY_INSTANCES)
XDLY_LINES_DDR, XDLY_LINES_STRIDE = 0x83000000, 0x400000   # 4 x 4 MB: two lines of 2^19 floats (10.9 s)
assert FDN8_RING_DDR + FDN8_INSTANCES * FDN8_RING_STRIDE <= XDLY_LINES_DDR
assert XDLY_LINES_DDR + XDLY_INSTANCES * XDLY_LINES_STRIDE <= POOL_DDR

# -- the guard (dnfw.perc.guard, "the inserts never cost a voice"): an insert runs in a block only if
# it is expected to end before the frame's insert deadline; the bounds are the runner's cost of one
# unit (docs/design/effects/inserts.md) x 1.5, x 2 for the DDR-heavy (DDR's cost on the unit is unmeasured)
# AUTO (2026-11-12): + ~265 a block in the model on FUZZ (DIST's loop), FOLD, HARM, DIST (5 instructions a sample, ~100 a
# block); their bounds + 1.5 x that (DIST + 1.8 x, its own rule below): 5,700 6,300 4,700 5,400 until then
# 2026-11-14 (insfx, the loops made cheaper bit for bit): each bound x its unit's new / old cost on the shared scale (the
# tests' harness, its DDR track buffers as the runner's, the dearest of five knob settings), so every bound keeps its
# margin over the measured cost: FUZZ 6,100 TAPE 8,200 FOLD 6,700 HARM 5,100 SUB 3,900 DIST 5,900 GATER 2,900 RING
# 3,400 XDLY 20,000 until then (unit costs 4,900 6,713 5,107 4,058 3,921 4,976 3,454 3,718, XDLY reading 9,594 ->
# 3,794 5,962 4,349 3,366 3,291 3,870 3,138 3,434, 9,134); FDN8 1.2 x its dearest steady block (FDN8_MEASURED)
# 2026-11-14 (insmf, the post inserts' loops as multifunction code and the taps reading LINE only, bit for bit): CHOR
# 13,000 and JUNO 7,100 until then, each x the larger of its body's mean and dearest block new / old on the shared
# scale (the post pass's model, 14 knob settings x 32 blocks, the insert's own code inside the gate), rounded up:
# CHOR mean 4,459 -> 3,879, dearest 6,052 -> 5,235; JUNO mean 4,800 -> 3,795, dearest 6,315 -> 3,820 (its dearest
# was a span across the ring's start, read from DDR word by word); WIDE 1,813 -> 1,793 keeps 4,700
# 2026-12-12 (fx-ports): FUZZ 4,800 and DIST 4,600 until then, each x its unit's new / old cost on the shared scale (the
# tests' harness, 4 slots, the dearest block of five settings in INSERT 1 and swap A): FUZZ 4,834 -> 4,956, DIST 4,894 ->
# 5,016 (RECT's c, a multiply and a MAX a sample, run at c = 1.0); WIDE's AP 2,304 against HAAS's 2,374: 4,700 holds
COST = {FUZZ: 5_000, TAPE: 7_300, FOLD: 5_800, HARM: 4_300, CHOR: 11_400, WIDE: 4_700,
        # FDN8 (2026-11-12, opt-inserts): 32,000 until then, under its own cost: a fresh instance clears its
        # 512 KB ring for 32 blocks, 4,096 DDR writes each (FDN8_MEASURED). The bound must never be under a
        # block's cost, or the guard lets it run past the deadline: 1.2 x the clearing block (64,000, r11f). Since
        # 2026-11-12 a steady block's (1.2 x FDN8_MEASURED steady); a clearing block is charged FDN8_COST_CLEAR
        FDN8: 18_500, XDLY: 19_100,                # 2026-11-22 (the User: fix the guard now): the DN2's own cost,
                                                   # not the model's. The ladder on test file 0cd88167 (INSERT FDN8 on
                                                   # T1..T8, chords, the system meter's D a rung) measured one playing
                                                   # bus FDN8 at ~17.8-18.4k cycles a block, ~17.9k typical: 18,500 is
                                                   # that plus a small margin (the model's 12,585 dearest block
                                                   # charges DDR like L2, the unit does not; with 15,200 the ladder
                                                   # admitted 4 at once, D 84.4 %). 15,200 = 1.2 x FDN8_STEADY_MAX
                                                   # 12,585 from the HALF commit until then (23,400 before HALF);
                                                   # (34,700 until 2026-11-14, the staged tank; 34,200 until lever 5,
                                                   # 2026-11-13: + 139 a block, the diffusers' ring swapped in and out)
        # SUB DIST GATER RING (2026-11-10, ins47): not run on the runner yet, so the model's steps of one
        # unit (2,143 / 2,946 / 1,610 / 1,836) x 1.2 (the runner read up to 20 % over the model) x 1.5
        SUB: 3_300, DIST: 4_800, GATER: 2_700, RING: 3_200,
        # JUNO (2026-11-12): the runner's 3,530 a voice slot (16 slots 58,926 less 1 slot 5,931, / 15) x 2 (DDR-heavy:
        # eight ring reads and a write a sample)
        JUNO: 5_700,
        # 2026-12-12 (fx-ports): 1.5 x the model's dearest steady block on the shared scale (the tests' harness, 4 slots,
        # five settings each in INSERT 1 and swap A, scratch measure): RECT 5,040, FLNG 5,232, FILT 3,632 a voice slot.
        # A fresh instance's first block costs more (RECT 9,338, FLNG 12,676 with its ring cleared, FILT 5,322), as
        # every type's first pass does (fix5auto's copy; TAPE's ring)
        RECT: 7_600, FLNG: 7_900, FILT: 5_500}
# FDN8's cost a block as a bus insert, the model on the shared scale (instructions + 4 L2 + 10 DDR accesses,
# docs/design/dsp-load/dsp-cost.md), one instance less the pass with none: a clearing block (its first 32) and a steady one.
# test_inserts_bus measures the clearing block again and holds COST[FDN8] >= 1.2 x it (53,073 / 32,606 until the bus
# pass's scratch, own words and send set-aside moved to L1, 2026-11-12; the bound is left as it was)
FDN8_MEASURED = {"clearing": 15_732, "steady": 11_294}   # 2026-11-28 (fx1-swap): the bus walk over 16 tracks, not 32
                                                         # records (16,678 / 12,106 until then; the bounds unchanged).
                                                         # 2026-11-22 (fdn8-hw): FDN8's straight sample loops as hardware
                                                         # loops (dsl.loop_hw: no DEC a pass; this scale counts no back
                                                         # jump, the unit saves it too; the bus pass's own loops stay, for
                                                         # insbus.asm's L2 span): 12,440 until then
                                                         # 2026-11-22: HALF (dnfw.fdn8.lite: the tank at 24 kHz, two
                                                         # diffusers, the instance's words alone swapped; 24,069 / 17,843
                                                         # until then, the whole pass counted)
                                                         # (lever 5, 2026-11-13: the clearing block zeros instance 0's L2
                                                         # diffuser ring, 1,024 words; 49,433 / 28,410 before)
# (2026-11-21, fx-fast: the clearing block clears only the ring's window, fdn8.ref.WINDOW_CLEAR, 1,264 DDR writes, not
# 4,096: 54,965 until then; FDN8_COST_CLEAR left as it was, now about 2.8 x the block). Steady 19,334 until 2026-11-21
# too: the bus instances 1..7's diffusers moved to L2 (fdn8.program.DIFF_BUSK_L2), so instance 1 costs what 0 does (17,911;
# measured 19,362 before). COST[FDN8] and FDN8_STEADY_MAX are the guard's and stay until the costs are updated together
# (2026-11-14, the staged tank, dnfw.fdn8.stages: steady 28,874 until then, instance 1, the dearer (its diffusers in DDR);
# the dearest of 4,300 steady blocks, every place of the ring's start under every tap, 19,490: the bound is 1.2 x that;
# 19,614 / 19,770 before two lines' writes a loop)
FDN8_STEADY_MAX = 12_585                          # 2026-11-22 (HALF): the dearest of 8,300 steady blocks (every place of the
                                                  # ring's start, p 16 a block); 19,490 until then (17,997 measured the
                                                  # same way on v0.69.1)
# 2026-11-12 (main: on the unit the skips rose 1,579 -> 40,041 a minute with 64,000 on every block): the bus pass
# charges a block by what it will run (bus.fdn8_bound): COST[FDN8] a steady block, FDN8_COST_CLEAR one that clears
# the ring (its first 32), each 1.2 x its measure
FDN8_COST_CLEAR = 66_000
assert COST[FDN8] >= 1.2 * FDN8_STEADY_MAX >= 1.2 * FDN8_MEASURED["steady"]
assert FDN8_COST_CLEAR >= 1.2 * FDN8_MEASURED["clearing"]
