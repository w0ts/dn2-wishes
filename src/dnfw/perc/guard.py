"""v0.27: the frame-time guard (docs/research/sharc/sharc-load.md, "The frame-time guard").

The owner's v0.26 report: two PERC tracks p-locked with a sample track and an FM track
gave a loud click and then no audio at all until a reboot. Each of our voices runs inside
the SHARC's per-frame work (the per-block routine, after the stock machines), and an
exact Machinedrum voice costs up to about 40,000 instructions a block. If the frame's
work runs past the frame, the audio stops.

So before each of our voices the loop asks the core's cycle counter how far into the
frame it is, and plays the voice only if its expected cost still fits under a limit;
a voice that does not fit is silent for that block (its buffer zeroed, its state kept)
and counted. The time a frame has is measured: entry_mark.asm stores EMUCLK as the
handler calls the per-block routine (MARK0), once a frame, so the difference between
two frames' MARK0 is the frame's length in cycles; the limit is about 0.6 of it (the
stock work after our voices, the effects and the mix, took about 0.29 of a frame on the
instrument, docs/research/sharc/sharc-load.md). Each voice's own cost is measured too, around its
render, and the next block expects one and a half times it (at least FLOOR).

Emit only: the DSP code, not the model. The runner's EMUCLK does not move, so there the
guard always plays the voice (and the checks hold every voice to the model as before);
the runner's guard step feeds the clock to make it skip.
"""

from __future__ import annotations

MARK0 = 0x2DE13C                 # entry_mark.asm: EMUCLK as the handler calls the per-block routine
GUARD = 0x2DE000                 # free words between PERC's scratch (to 0x2ddfe8) and idle_load's state (0x2de100)
LIMIT = GUARD + 0x00             # cycles after MARK0 by which our voices must be done
PREV = GUARD + 0x04              # the last frame's MARK0
SKIPS = GUARD + 0x08             # voices left silent, cumulative
START = GUARD + 0x0C             # EMUCLK as the current voice began
PERIOD = GUARD + 0x10            # the last frame's length, cycles
COUNT = GUARD + 0x14             # the zeroing loop's counter
SKIPMASK = GUARD + 0x18          # v0.30: the slots skipped since the ColdFire last heard (bit t), sent and cleared by smp's idle packet
# v0.32: the limit from what the stock does after our voices, measured (the owner's dropouts
# with many voices: the fixed 0.6 of a frame assumed the stock's tail -- the voice chain,
# FX, mix -- took 0.29 of it, as measured with few voices; with sixteen it takes more)
TAIL = GUARD + 0x1C              # the stock's tail after our voices, cycles, held at its peak
PREV_AFTER = GUARD + 0x20        # idle_load's AFTER total at the last entry
PREV_MARK = GUARD + 0x24         # MARK (our entry, block_count.asm) at the last entry
OURS_END = GUARD + 0x28          # EMUCLK as our voices finished (smp.asm's tail)
METER_NOW = GUARD + 0x2C         # v0.32, the load meter: EMUCLK and the idle total at the
METER_IDLE = GUARD + 0x30        # last idle packet (dnfw.sampler.program)
SLIPS = GUARD + 0x34            # v1.06 (audit F28): page_slip.asm, the audio task's skipped passes, cumulative
AFTER = 0x2DE12C                 # idle_load.asm: AFTER, cumulative (MARK to the busy stretch's end)
MARK = 0x2DE124                  # block_count.asm: EMUCLK at our entry
IDLE_TOTAL = 0x2DE110            # idle_load.asm: the idle task's cycles, cumulative
COST_PERC = GUARD + 0x40         # 16 words: each PERC slot's last cost, cycles
COST_SMP = GUARD + 0x80          # 16 words: each sample slot's
# v0.34: the output guard's record (docs/research/coldfire/timing-model.md): which voice went non-finite and
# where its memory first held a non-finite word, so the unit can say what poisons a voice
BLOWN_COUNT = GUARD + 0xC0       # voices wiped, cumulative
BLOWN_INFO = GUARD + 0xC4        # the last: slot | machine type << 8
BLOWN_WHERE = GUARD + 0xC8       # the last: WHERE_NONE, or the first non-finite word's index
BLOWN_WORD = GUARD + 0xCC        # that word's bits
BLOWN_MASK = GUARD + 0xD0        # bit t: slot t wiped since the ColdFire last heard (sent, then cleared)
# v0.49 (NiKo's report: an ONESHOT kick crunchy at ~85 % beside SID and three PERC voices): the
# sample voices' time is held back from PERC's, and a sample voice left out twice in a note stops
RESERVE = GUARD + 0xD4           # the sample voices' expected cost this block (sounding or triggered)
LIMIT_PERC = GUARD + 0xD8        # LIMIT less RESERVE: PERC's and the Monomachine's limit
STRUCK = GUARD + 0xDC            # bit t: sample slot t left out once in its current note
RES_I = GUARD + 0xE0             # perc_limit's loop counter
# 2026-11-09 (the User: PLAITS silent sequenced with voice rotation, CPU): a voice's start block
# (PLAITS' engine starting: a voice changing machine to PLAITS, or MODL) does its set-up work
# once; its cost is not what its next blocks cost. PLAITS sets FRESH in such a block (`fresh`), and
# `around` then keeps 0 as the slot's cost (the next block expected at FLOOR, then at what it
# measures), so one heavy start cannot get the note's next blocks refused twice and the note
# stolen. Only PLAITS sets it: every other machine's guard decisions are as before.
FRESH = GUARD + 0xE4                # (v0.52 merge: after v0.49's RESERVE .. RES_I)
# 2026-11-10 (the User: the inserts "should not affect voices"): the insert passes' time is measured
# apart (INS_ACC, the frame's; INS_LAST the last frame's) and taken out of the stock's tail, so it no
# longer lowers the voices' LIMIT; instead each insert runs in a block only if it is expected to end
# before INS_DEADLINE (cycles after MARK0: P - P/8 - TAIL, the end of the frame less the guard's margin
# and the stock's own tail), else it passes the sound through for that block (INS_SKIPS counts them)
INS_DEADLINE = GUARD + 0xE8
INS_ACC = GUARD + 0xEC
INS_T0 = GUARD + 0xF0
INS_SKIPS = GUARD + 0xF4
# 2026-11-20 (clip-inner; the User: "NO DIGITAL CLIPPING ... if it does, i want the alert"): a voice's own clip or
# limiter. CLIP_HIT: any word but 0 when a stage of the voice now running clipped this block (the stage stores
# its own nonzero constant; out_guard reads and clears it, a voice at a time); CLIPMASK: bit t, slot t clipped since
# the ColdFire last heard (sent in the clip packet, then cleared; dnfw.sampler.program tdm_tx)
CLIP_HIT = GUARD + 0xF8
CLIPMASK = GUARD + 0xFC
END = GUARD + 0x100
assert END <= 0x2DE100
# v0.52 merge: v0.49's four words filled the block, so the later insert words lie in the free words
# just below it, after PERC's scratch (90 words from 0x2dde80, to 0x2ddfe8; test_waverider_dsp checks)
INS_LO = GUARD - 0x10
INS_DLP = INS_LO + 0x00          # 2026-11-11: this pass's deadline (ins_start), 0 when none is known
INS_BUSEND = INS_LO + 0x04       # 2026-11-11: EMUCLK as the bus pass (the last insert pass) ended
REST_OUT = INS_LO + 0x08         # 2026-11-11: the stock's time after the bus pass (the output stage), held at its peak
INS_TESTCLK = INS_LO + 0x0C      # 2026-11-12: the model's stand-in for EMUCLK in ins_gate (the DSP never reads it)
INS_LO_END = INS_LO + 0x10
assert INS_LO_END <= GUARD
# 2026-11-20 (clip-inner): a clip of a stage that runs per track or per send, not inside a voice (the inserts, the
# A2 filter machines' pass by slot goes to CLIPMASK): bit t track t, bits 16..18 the send returns (DEL, REV, CHR);
# sent beside CLIPMASK in the clip packet, then cleared. In the two free words after PERC's scratch (0x2ddfe8)
CLIPTRK = INS_LO - 0x08
CLIPTRK_RET = 16                 # bit 16 + r: send return r (0 the delay)
# 2026-11-22 (the system meter's CUT, csrc/meter/skips.c): the voices the guard ended for time, cumulative: a voice
# stolen (it rests until its next note) or a sample voice stopped (left out twice in a note). The second of the two
# free words after PERC's scratch (CLIPTRK the first); whatever RAM held at power-on: the ColdFire counts its
# differences only. Sent as the idle packet's unit 42 (dnfw.sampler.program; it carried INS_TSKIP[0], type OFF,
# which nothing counts)
STEALS = INS_LO - 0x04


def _bit(n: int) -> int:
    """1 << N for `Rd = LSHIFT Rd BY Rn` (Rd 1): all 32 bits of N, as the DSP reads a shift by a register (2026-12-10,
    dspaudit); our slots and counts are 0..31, never a word with more above them."""
    n &= 0xFFFFFFFF
    assert n < 32, hex(n)
    return 1 << n


def count_steal(p) -> None:
    """STEALS + 1. Emit only. Clobbers R9, R10."""
    p.ld(9, STEALS)
    p.iconst(10, 1)
    p.iop(9, 9, "+", 10)
    p.st(STEALS, 9)
INS_HOLD = 64                    # 2026-11-12 (ins_gate): blocks an instance, once refused, must fit in a row to come back


# 2026-11-09 (the User's choice B): a PLAITS note's first START_BLOCKS blocks are expected at the
# machine's fixed start bound (dnfw.perc.program MNM_START, from MNM_COST), not at 1.5 x the slot's
# stored cost (another note's, a start block's: stale or inflated), and a refusal in its trig block
# is no strike (it is tried again; only refusals after it count towards the steal). The bounds sit
# 16 words after the keys block's BOUNDS_AFTER_KEYS (0 for every slot not on PLAITS: the other
# machines decide exactly as before).
START_BLOCKS = 2
BOUNDS_AFTER_KEYS = 0x180 // 4                 # program.BOUNDS_OFF - MNM_KEYS_OFF, in words

# 2026-11-10 (b6, the User's choice A + B after b5diag2's record on the unit: 15 PLAITS voices all
# rendering, each 20,000 .. 48,000 cycles, every one expected at FLOOR's 60,000):
# A. a PLAITS slot with a measured cost is expected at 1.5 x that cost, at least PLAITS_FLOOR, not
#    FLOOR (FLOOR is 1.5 x 40,000: a WS voice measures about 20,000). A cost of 0 (a start block,
#    FRESH: an engine just changed, its steady cost not known yet) is still expected at FLOOR.
# B. the pages' CPU flag (SKIPMASK) is set only when the refused PERC voice's note is new (its key's
#    age under NEW_NOTE_BLOCKS, ~100 ms): a ringing voice cut short (refused, then stolen) is counted
#    in SKIPS but no longer lights CPU, which is meant to say a note was not heard.
# 2026-11-10 (poly16): a PLAITS slot's next block is expected at its last cost + last >> 2 (1.25 x),
# not 1.5 x: its engines' blocks vary little (PART's worst, a diffuser half taking the old path,
# +18 %), and with 15 voices before it the 16th voice's 0.5 x margin was what the frame lacked (the
# runner's poly16: three voices refused a block, then stolen). LIMIT keeps P / 8 in reserve anyway.
PLAITS_SLACK_SHIFT = 2
PLAITS_FLOOR = 20_000                          # 2026-11-10 (poly16): 30,000 until then; every engine's
                                               # steady block now costs 10,000 .. 25,000, and the last of 16
                                               # voices needs 15 x cost + max(1.5 x cost, floor) to fit
NEW_NOTE_BLOCKS = 150                          # blocks of 32 samples: 100 ms at 48 kHz


def _key_and_bound(p, t_word: int, keys: int) -> None:
    """R10 = this slot's key (age x 16 + slot), R11 = its start bound. Clobbers R12, I5."""
    p.ld(10, t_word)
    p.lsh(10, 10, 2)
    p.iconst(12, keys)
    p.iop(10, 12, "+", 10)
    p.seti(5, 10)
    p.ldi(10, 0, 5)
    p.ldi(11, BOUNDS_AFTER_KEYS, 5)


def fresh(p, r: int = 12) -> None:
    """the voice code: this block is a voice's start (FRESH = 1). Clobbers Rr."""
    p.iconst(r, 1)
    p.st(FRESH, r)
WHERE_NONE = 0xFFFF              # the voice's delay lines held nothing non-finite (its state, input or effects did)
WHERE_DELAY = 0x8000             # | the first non-finite delay-line word's index (0..2047)
WHERE_SMP = 0x4000               # v1.05: a sample voice's block (it has no delay lines)
LIMIT_DEFAULT = 400_000          # until a frame has been measured: 0.6 of 666,667 (1 GHz, 1,500 frames a second)
FRAME_CYCLES = 666_667           # (the same frame, for the ColdFire's VOICE BUDGET: dnfw.load, csrc/load/load.c)
FLOOR = 60_000                   # what a voice is expected to cost at least
# v1.06 (audit F27, F29): a block that brings another machine also resets the voice: about 35,500 cycles whatever
# the machine (the audit, pass 10). Expected on such a block: its worst block x 1.25 + RESET_COST
RESET_COST = 36_000
CHANGE_COST = 4_000              # upstream v1.09, audit trial D (F32): a change with no delay lines to clear (measured: 2,300 for TRX-BD to TRX-SD)
# audit trial B: each slot's own record, bytes from GKEYS[t]. Upstream: +0x100 (0x3340..0x3380, where our TYPES_OFF
# is); ours: -0x40, GRECS at +0x2DC0..+0x2E00 of the Monomachine scratch, under GKEYS (perc.program.GRECS_OFF)
RECS_OFF = -0x40
PENDING = 0x40000000             # a key's flag: this machine change was left out (audit F29); keys are < 0x10000
# v0.91 (a tester's report: a PERC track went silent within a few notes while a ONESHOT track played
# chords; with TONE in PERC's place it did not, the stock machines are not guarded): a sample voice
# costs about 17,500 cycles a block by the cost model (docs/dsp-cost.md, v0.86 LEAN), but each one
# sounding was held back from PERC's time at FLOOR, 60,000, three and a half times that. A chord of
# four held 240,000 (the cap is 3/4 of the limit), and PERC's voices, which give way first, were left
# out and stolen. A sample voice's floor is SMP_FLOOR, about 1.7 x its measured cost; its own last cost
# x 1.5 still rules whenever it is higher, as before
SMP_FLOOR = 30_000
# v0.91, from QA's reading of the same report: the reserve is a prediction, and for a sample voice
# that is already sounding the last block's cost is the best one there is (a sample voice's cost is
# steady from block to block). Such a voice reserves its last cost x 1.25, at least SMP_IDLE_FLOOR;
# only a voice struck this block (whose last cost says nothing of the new note) reserves
# max(x 1.5, SMP_FLOOR). Ten ringing ONESHOT voices then hold about what they cost, not the cap
SMP_IDLE_FLOOR = 12_000
# audit proposal (F3): a PERC or Monomachine voice not struck this block. Its last cost x 1.5 rules when
# higher; 12,000 covers a voice coming back from a rest block or a knob moved under a cheap machine
PERC_IDLE_FLOOR = 12_000
# v0.91 (a tester's report: a PERC track muted while a ONESHOT track played chords; QA's items 3 and 4):
# a PERC voice left out by the guard fades from its last sample to 0 over that block, instead of a step
# to 0 (a click), and is stolen only at its third strike in a note, not its second; its strikes are
# forgiven after FORGIVE blocks run in a row, so a long hit survives a few bad moments far apart. LASTS (16 words)
# each slot's last sample, AT the block it last ran (block_count.asm's count, BLOCKS), RUN how many in a
# row: three tables 0x40 apart, zeros at load. A left-out block fades only when the slot ran the block
# before (else LASTS is an earlier note's: silence), and only once (a second block left out is silent)
BLOCKS = 0x2DE118                 # block_count.asm: the blocks counted, at our entry
FORGIVE = 64                      # 43 ms
AT_OFF, RUN_OFF = 0x40, 0x80      # AT and RUN after LASTS
# audit F30 (pass 10): MARK0 is stamped when a block STARTS, so after a late block the difference is that
# block's own length, and LIMIT went UP just when it should go down (one 1.5-frame block took LIMIT from
# 198,315 to 490,074 and made two more blocks run over). The frame does not vary (1 GHz / 1,500 = 666,667):
# a reading outside 0.9..1.1 of it is a late frame, not a new frame length, and the last LIMIT stands (gkeep)
PERIOD_MIN, PERIOD_MAX = 600_000, 733_000


def entry(p) -> None:
    """Once a frame, at PERC's entry: the frame's length, and the limit from it."""
    p.comment("v0.27: the frame's length (MARK0 - the last MARK0) and the limit, 0.6 of it")
    keep = p.label("gkeep")
    ok = p.label("gok")
    p.ld(8, MARK0)
    p.ld(9, PREV)
    p.st(PREV, 8)
    p.e("R9 = R8 - R9;", "the frame's length")
    p.iconst(10, PERIOD_MIN)
    p.e("COMP(R9, R10);")
    p.jump("LT", keep)
    p.iconst(10, PERIOD_MAX)
    p.e("COMP(R9, R10);")
    p.jump("GT", keep)
    p.st(PERIOD, 9)
    p.lsh(8, 9, -1)                            # 1/2 + 1/16 + 1/32 + 1/128 = 0.6016
    p.lsh(10, 9, -4)
    p.iop(8, 8, "+", 10)
    p.lsh(10, 9, -5)
    p.iop(8, 8, "+", 10)
    p.lsh(10, 9, -7)
    p.iop(8, 8, "+", 10)
    p.st(LIMIT, 8)
    tail_limit(p)
    p.place(keep)
    p.ld(8, LIMIT)
    p.e("R8 = PASS R8;")
    p.jump("NE", ok)
    p.iconst(8, LIMIT_DEFAULT)
    p.st(LIMIT, 8)
    p.place(ok)
    if guard_off():                            # 2026-12-25, a measuring build only (DN2_GUARD=0): no voice left out
        p.iconst(8, OFF_LINE)
        p.st(LIMIT, 8)
        p.st(INS_DEADLINE, 8)
    p.iconst(8, 0)
    p.st(INS_ACC, 8)                           # 2026-11-10: the inserts' time, this frame's from here


# 2026-12-25 (the User: "to measure we need to put the guard off, measure, then set the guard for 2.1 from our measures"):
# DN2_GUARD=0 when the code is generated makes a MEASURING build. After the limit is worked out each frame, LIMIT and
# INS_DEADLINE are set to OFF_LINE, 400 frames on: every test against them passes, so no voice is ever left out or stolen
# for time (PERC, the Monomachine and our engines, the samples, RIFT's walk and its asks, FASCIA's own room, the
# deadlines JUNCTION, SILT and FASCIA read), no insert or FILTER 2 block is passed through, and the ColdFire's VOICE
# BUDGET is off (csrc/load/load.c, DN2_GUARD_OFF). TAIL, the meter, the idle packet and the counters go on as before.
# A frame the DSP does not finish in time is then possible: page_slip.asm counts each skipped pass in SLIPS
# (GUARD + 0x34) and keeps the output page right. Unset or "1": nothing is emitted and the build is the guarded one,
# byte for byte. Never for a release.
OFF_LINE = 0x10000000


def guard_off() -> bool:
    """the code is generated for measuring, with every voice limit off (DN2_GUARD=0)"""
    import os
    return os.environ.get("DN2_GUARD", "1") == "0"


def tail_limit(p) -> None:
    """v0.32: LIMIT = min(0.6 P, max(P - TAIL - P/8, P/4)), P the frame's length (R9 on entry).
    TAIL: the last frame's busy stretch after our entry (idle_load's AFTER moved on: the idle
    task ran since) less our own time then (OURS_END - PREV_MARK), held at its peak and eased
    by 1/4096 a frame; a reading that is not between 0 and 0.7 P is not taken. With no reading
    (the runner, or no idle time at all) TAIL stays 0 and the limit 0.6 P, as before. 2026-11-11: and
    REST_OUT, the stretch from the bus pass's end (INS_BUSEND) to the busy end (under P/4), held the same way.
    Emit only (as the rest of the guard). Clobbers R8, R10-R13."""
    p.comment("v0.32: the stock's tail after our voices, measured, sets the limit")
    no = p.label("tno")
    done = p.label("tdone")
    p.e("R13 = PASS R9;", "P")
    p.ld(8, AFTER)
    p.ld(10, PREV_AFTER)
    p.st(PREV_AFTER, 8)
    p.e("R8 = R8 - R10;", "AFTER's move: the last stretch from our entry")
    p.jump("EQ", no)
    rno = p.label("rno")                       # 2026-11-11: REST_OUT, the stretch after the bus pass
    p.ld(11, PREV_MARK)
    p.e("R11 = R11 + R8;", "the last frame's busy end ..")
    p.ld(12, INS_BUSEND)
    p.e("R11 = R11 - R12;", ".. less the bus pass's end")
    p.jump("LE", rno)
    p.lsh(12, 13, -2)
    p.e("COMP(R11, R12);")
    p.jump("GE", rno)                          # not under P/4: not taken
    p.ld(12, REST_OUT)
    p.iop(11, 11, "MAX", 12)
    p.st(REST_OUT, 11)
    p.place(rno)
    p.ld(10, OURS_END)
    p.ld(11, PREV_MARK)
    p.e("R10 = R10 - R11;", "our own time then")
    p.e("R8 = R8 - R10;", "the stock's tail ..")
    p.ld(10, INS_ACC)
    p.e("R8 = R8 - R10;", ".. less the inserts' (2026-11-10)")
    p.jump("LE", no)
    p.lsh(10, 13, -1)                          # 0.7 P = P/2 + P/8 + P/16 (0.6875)
    p.lsh(11, 13, -3)
    p.iop(10, 10, "+", 11)
    p.lsh(11, 13, -4)
    p.iop(10, 10, "+", 11)
    p.e("COMP(R8, R10);")
    p.jump("GE", no)
    p.ld(10, TAIL)
    p.iop(8, 8, "MAX", 10)
    p.st(TAIL, 8)
    p.place(no)
    p.ld(8, REST_OUT)
    p.lsh(10, 8, -12)
    p.e("R8 = R8 - R10;", "REST_OUT eased as TAIL")
    p.st(REST_OUT, 8)
    p.ld(8, TAIL)
    p.lsh(10, 8, -12)
    p.e("R8 = R8 - R10;", "eased by 1/4096 (about 3 s)")
    p.st(TAIL, 8)
    p.ld(10, MARK)
    p.st(PREV_MARK, 10)
    p.e("R10 = R13 - R8;", "P - TAIL")
    p.lsh(11, 13, -3)
    p.e("R10 = R10 - R11;", "less P/8")
    p.st(INS_DEADLINE, 10)                     # 2026-11-10: the inserts' deadline
    p.lsh(11, 13, -2)
    p.e("COMP(R10, R11);")
    p.jump("GE", done)
    p.e("R10 = PASS R11;", "at least P/4")
    p.place(done)
    keep = p.label("tkeep")
    p.ld(8, LIMIT)
    p.e("COMP(R10, R8);")
    p.jump("GE", keep)
    p.st(LIMIT, 10)
    p.place(keep)


def meter(p, dst: int) -> None:
    """v0.32, the load meter: DST = the DSP's load since the last call, in permille: 1000 -
    1000 x (idle cycles / cycles), idle_load's total against EMUCLK, held to 0..1000; 0 when no
    time passed (the runner's clock does not move) or more than 2^31 cycles (over two
    seconds). Emit only (the runner's model never builds the idle packet). Clobbers R8,
    R10-R13."""
    from .machines import _recip_inline
    if p.run:                                  # the model (dnfw.sampler.live's packets): no clock, 0
        p.iconst(8, 0)
        p.st(dst, 8)
        return
    p.comment("v0.32: the DSP's load since the last idle packet, permille")
    zero = p.label("mzero")
    done = p.label("mdone")
    p.e("R8 = EMUCLK;")
    p.ld(10, METER_NOW)
    p.st(METER_NOW, 8)
    p.e("R8 = R8 - R10;", "cycles since")
    p.jump("LE", zero)
    p.ld(11, IDLE_TOTAL)
    p.ld(10, METER_IDLE)
    p.st(METER_IDLE, 11)
    p.e("R11 = R11 - R10;", "idle cycles since")
    p.iconst(12, 0)
    p.float_(8, 8, 12)
    p.float_(11, 11, 12)
    _recip_inline(p, 10, 8, 13)                # F10 = 1 / cycles (clobbers R12, R13)
    p.fop(11, 11, "*", 10)                     # idle share
    p.fconst(12, 1000.0)
    p.fop(11, 11, "*", 12)
    p.fop(11, 12, "-", 11)                     # 1000 - 1000 x idle share
    p.fconst(12, 0.0)
    p.fop(11, 11, "MAX", 12)
    p.fconst(12, 1000.0)
    p.fop(11, 11, "MIN", 12)
    p.trunc(8, 11)
    p.st(dst, 8)
    p.jump("", done)
    p.place(zero)
    p.iconst(8, 0)
    p.st(dst, 8)
    p.place(done)


def end_mark(p) -> None:
    """v0.32: OURS_END = EMUCLK, as our voices finish (smp.asm's tail). Clobbers R8."""
    p.e("R8 = EMUCLK;", "v0.32: our voices are done")
    p.st(OURS_END, 8)


def perc_limit(p, smp_types, smp_state: int, smp_stride: int, on_word: int, trig_word: int,
               frame_type) -> None:
    """v0.49, once a frame after entry(): RESERVE = the expected cost of every sample voice that
    is sounding (its state's ON word) or triggered this block (v0.91: struck this block, its last
    cost x 1.5, at least SMP_FLOOR; ringing on, x 1.25, at least SMP_IDLE_FLOOR), at most 3/4 of
    LIMIT; LIMIT_PERC = LIMIT - RESERVE.
    PERC's and the Monomachine's voices then give way first, and a sample voice (cheap) is not
    starved by them. A sample slot's new note clears its STRUCK bit. FRAME_TYPE(p, d, k2):
    Rd = slot t's machine type from the frame, Rk2 = 2 t. Clobbers R0-R14, I1, I4."""
    p.comment("v0.49: the sample voices' time held back from PERC's")
    p.ld(3, trig_word)
    p.lsh(3, 3, -16)                           # R3: this block's note triggers, bit t
    p.ld(8, STRUCK)                            # a new note: no strikes
    # audit trial E (F33): a strike is forgiven, as PERC's are: all of them every 64 blocks (43 ms)
    p.ld(9, BLOCKS)
    p.iconst(10, FORGIVE - 1)
    p.iop(9, 9, "AND", 10)
    p.ifz(9, "EQ", lambda: p.iconst(8, 0))
    p.iop(9, 8, "AND", 3)
    p.e("R8 = R8 - R9;")
    if p.run:
        p.setR(8, p.r[8] - p.r[9])
    p.st(STRUCK, 8)
    p.iconst(0, 0)
    p.st(RESERVE, 0)

    def body():
        p.ld(9, RES_I)
        p.iconst(12, 1)
        p.e("R9 = R9 - R12;", "t")
        if p.run:
            p.setR(9, p.r[9] - 1)
        p.iop(10, 9, "+", 9)
        frame_type(p, 2, 10)                   # R2: slot t's machine type
        p.iconst(14, 0)
        for ty in smp_types:
            p.iconst(12, ty)
            p.if_(2, "EQ", 12, lambda: p.iconst(14, 1), kind="i")

        def sample():
            p.ld(9, RES_I)
            p.iconst(12, 1)
            p.e("R9 = R9 - R12;")
            if p.run:
                p.setR(9, p.r[9] - 1)
            p.iconst(10, 1)
            p.e("R10 = LSHIFT R10 BY R9;")
            if p.run:
                p.setR(10, _bit(p.r[9]))
            p.iop(10, 10, "AND", 3)            # triggered this block
            p.lsh(12, 9, {128: 7}[smp_stride])
            p.iconst(11, smp_state)
            p.iop(12, 11, "+", 12)
            p.seti(4, 12)
            p.ldi(5, on_word, 4, "sounding")
            p.iop(5, 5, "OR", 10)

            def expect():
                p.lsh(12, 9, 2)
                p.iconst(11, COST_SMP)
                p.iop(12, 11, "+", 12)
                p.seti(4, 12)
                p.ldi(13, 0, 4, "its last cost")

                def struck_now():               # its last cost says nothing of the new note
                    # audit proposal (F3): x 2.125, not x 1.5. A voice struck while it still rings runs
                    # the old note and the new one for a block (measured: 32,700 against 16,400 steady),
                    # so x 1.5 and the floor (30,000) fell short, and with PERC no longer left out for
                    # nothing the fourth voice of a chord ran out of frame
                    p.lsh(12, 13, 1)
                    p.lsh(13, 13, -3)
                    p.iop(13, 12, "+", 13)     # x 2.125
                    p.iconst(12, SMP_FLOOR)    # v0.91: a sample voice's floor

                def ringing():                  # v0.91: steady, so its last cost x 1.25
                    p.lsh(12, 13, -2)
                    p.iop(13, 13, "+", 12)
                    # audit proposal (F3): at most SMP_FLOOR. A voice struck while it still rang costs
                    # about twice its steady cost for that one block (the old note and the new one
                    # crossfading); x 1.25 of that held 163,554 for four voices the block after, when
                    # they were back to 20,000 each, and PERC was left out a second block
                    p.iconst(12, SMP_FLOOR)
                    p.iop(13, 13, "MIN", 12)
                    p.iconst(12, SMP_IDLE_FLOOR)
                p.ifz(10, "NE", struck_now, ringing)
                p.iop(13, 13, "MAX", 12)
                p.ld(8, RESERVE)
                p.iop(8, 8, "+", 13)
                p.st(RESERVE, 8)
            p.ifz(5, "NE", expect)
        p.ifz(14, "NE", sample)
    p.loop(RES_I, 16, body)
    p.ld(8, LIMIT)
    p.lsh(9, 8, -1)
    p.lsh(10, 8, -2)
    p.iop(9, 9, "+", 10)                       # 3/4 LIMIT
    p.ld(10, RESERVE)
    p.iop(10, 10, "MIN", 9)
    p.e("R8 = R8 - R10;")
    if p.run:
        p.setR(8, p.r[8] - p.r[10])
    p.st(LIMIT_PERC, 8)


def _expect_floor(p, t_word: int, floor: int, trig: int | None, idle_floor: int | None, gkeys: int | None,
                  gpeaks: int | None, gkey_word: int | None) -> None:
    """v0.99 (upstream's audit F3/F19; R10 holds FLOOR on entry): the floor a voice is expected at. Not struck this
    block: IDLE_FLOOR; and with GKEYS, a voice whose machine is the one it last ran in its slot: the most that machine
    has cost there (GPEAKS) x 1.25, at least IDLE_FLOOR. A note bringing another machine keeps FLOOR. Leaves R10;
    clobbers R11..R13, I5. Nothing without IDLE_FLOOR and TRIG (the call as before v0.99)."""
    if idle_floor is None or trig is None:
        return
    if gkeys is None:
        # audit proposal (docs/qa/STABILITY-AUDIT.md, F3): a voice whose note is not struck this block
        # (bit 16 + t of TRIG clear) is expected at its last cost x 1.5, at least IDLE_FLOOR, not FLOOR:
        # FLOOR stands for a note that may bring another machine, and only a note can
        p.ld(11, trig)
        p.lsh(11, 11, -16)
        p.ld(12, t_word)
        p.iconst(13, 1)
        p.e("R13 = LSHIFT R13 BY R12;")
        if p.run:
            p.setR(13, 1 << (p.r[12] & 31))
        p.iop(11, 11, "AND", 13)
        p.ifz(11, "EQ", lambda: p.iconst(10, idle_floor))
        return
    # (with GKEYS upstream computes the struck bit and then does not read it: left out here, the same result)
    # audit proposal (F3): and a struck voice whose machine is the one it last ran (GKEYS[t] is
    # GKEY_WORD's key: the frame's machine type and PERC's TYPE) is expected at the most that
    # machine has cost in this slot (GPEAKS[t]) x 1.25, at least IDLE_FLOOR. Only a note that
    # brings another machine keeps FLOOR: nothing is known of its cost
    # v0.99: a voice not struck this block is expected the same way, never under the most its machine
    # has cost in this slot (x 1.25): last x 1.5 alone let a P-I voice that grew mid-note eat a sample
    # voice's reserved time (stress G, 2026-12-12).
    # upstream v1.06 (audit F27, F29, F31): never under the machine's worst block (dnfw.perc.costs), x 1.25, and never
    # under the most it has cost in this slot when the slot last ran this machine (GPEAKS[t], seeded at the worst
    # block on a machine change), nor under its own record (GRECS). Another machine: its worst block x 1.25 +
    # RESET_COST; a change left out before (PENDING): the eased expectation in GPEAKS[t]. Before, a machine the slot
    # had not run was expected at FLOOR (with six samples ringing that never fitted, F29). In Wishes only a slot
    # without a start bound (PERC) comes here: the Monomachine-style machines take PLAITS' bound path (around)
    worst_of(p, gkey_word, 10, 5)              # I5: set to GKEYS[t] next
    p.ld(12, t_word)
    p.lsh(12, 12, 2)
    p.iconst(13, gkeys)
    p.iop(12, 13, "+", 12)
    p.seti(5, 12)
    p.ldi(13, 0, 5, "the machine it last ran")
    p.ld(12, gkey_word)

    def same():
        p.ldi(10, (gpeaks - gkeys) // 4, 5, "audit trial B (F31): its highest cost here, seeded at the worst block")
        p.lsh(13, 10, -2)
        p.iop(10, 10, "+", 13)                 # x 1.25
        p.ldi(13, RECS_OFF // 4, 5, "audit trial B (F31): never under what it has itself cost here")
        p.iop(10, 10, "MAX", 13)

    def other():
        # another machine: this block also resets the voice (upstream v1.09, audit trial D: change_cost, RESET_COST
        # only when the machine it starts keeps delay lines, else CHANGE_COST; until 2026-12-18 the one it leaves)
        change_cost(p, 11, gkey_word, 5)
        worst_of(p, gkey_word, 10, 5)
        p.lsh(13, 10, -2)
        p.iop(10, 10, "+", 13)                 # x 1.25
        p.iop(10, 10, "+", 11)

    def pending():
        # audit F29: a machine change left out before: GKEYS[t] holds the key with PENDING set and GPEAKS[t] that
        # expectation, eased by a quarter each block left out, so the voice starts after a few blocks
        p.ldi(10, (gpeaks - gkeys) // 4, 5, "the change's expectation, eased")

    def not_same():
        p.iconst(10, PENDING)
        p.iop(12, 12, "OR", 10)
        p.ldi(13, 0, 5)                        # the stored key again (R13 was compared)
        p.if_(12, "EQ", 13, pending, other, kind="i")   # I5: GKEYS[t] (other reads the key it leaves there)
    p.if_(12, "EQ", 13, same, not_same, kind="i")
    p.iconst(13, idle_floor)
    p.iop(10, 10, "MAX", 13)


OWED_LIFE = 8    # v1.03 (audit F24): blocks an owed note may wait (5 ms), then it is dropped as before v1.02

def worst_of(p, key_word, d: int, ireg: int, raw: bool = False) -> None:
    """v1.06 (audit F27, F29): Rd = the worst block of the machine in KEY_WORD's key (dnfw.perc.costs). Uses R12,
    R13 and I<IREG>: never I4 before the voice runs (the PERC slot loop's I4 is the track's record, which the voice
    reads; the first build of this used I4 there and the voices read the table's address as their record). The key is (frame type << 8) + PERC's TYPE knob: PERC (MACHINE_TYPE) is indexed by the knob, any
    other type at MNM_BASE + type; the index is clamped to the table, whose unused words hold FLOOR"""
    from . import costs as C
    from . import program as PP
    from ..waverider import dsp as D
    p.ld(12, key_word)
    p.lsh(13, 12, -8)
    p.iconst(d, PP.MACHINE_TYPE)

    def perc():
        p.iconst(d, 0xFF)
        p.iop(12, 12, "AND", d)

    def other():
        p.iconst(d, C.MNM_BASE)
        p.iop(12, 13, "+", d)
    p.if_(13, "EQ", d, perc, other, kind="i")
    p.iconst(d, C.WORDS - 1)
    p.iop(12, 12, "MIN", d)
    p.lsh(12, 12, 2)
    p.iconst(d, D.WORST_DDR)
    p.iop(12, d, "+", 12)
    p.seti(ireg, 12)
    p.ldi(d, 0, ireg, "the machine's worst block")
    if not raw:
        p.iconst(12, C.LINES - 1)
        p.iop(d, d, "AND", 12)


def change_cost(p, d: int, key_word: int, ireg: int) -> None:
    """audit trial D (F32): Rd = what a machine change adds to the note's block: RESET_COST when the machine the note
    starts (the key in KEY_WORD) keeps delay lines, or nothing is known of it; else CHANGE_COST. 2026-12-18 (the DSP
    room's option 3): a voice clears its lines when it enters such a machine (md.voice.clear_lines), so the charge follows
    the machine started, no longer the one left. Uses R12, R13, I<IREG>"""
    from . import costs as C
    worst_of(p, key_word, d, ireg, raw=True)
    p.iconst(12, C.LINES)
    p.iop(12, d, "AND", 12)
    p.iconst(d, CHANGE_COST)
    p.ifz(12, "NE", lambda: p.iconst(d, RESET_COST))


def struck_now(p, t_word: int, trig: int) -> None:
    """the flags of the slot's bit 16 + t in the trigger word TRIG, at the sign: LT, its note is struck in this block. Emit only. Clobbers
    R9, R11, R12"""
    p.ld(9, t_word)
    p.ld(11, trig)
    p.iconst(12, 15)
    p.iop(12, 12, "-", 9)
    p.e("R11 = LSHIFT R11 BY R12;", "the slot's trigger (bit 16 + t) to the sign")
    p.e("R11 = PASS R11;")


def around(p, t_word: int, cost: int, buffers: int, voice, rests: int | None = None,
           rest_blocks: int = 0, strikes: int | None = None, steal_at: int = 1,
           limit: int = LIMIT, struck: int | None = None, stop=None, keys: int | None = None,
           admit=None, reserve=None, floor: int = FLOOR, floor_more=None,
           lasts: int | None = None, trig: int | None = None, idle_floor: int | None = None,
           gkeys: int | None = None, gpeaks: int | None = None, gkey_word: int | None = None,
           owed: int | None = None, owed_ages: int | None = None, frame_trig: int | None = None,
           owed_keys: int | None = None, owed_key=None, skip_a_note: bool = False) -> None:
    """2026-12-19: SKIP_A_NOTE (the RIFT walk's; with STRIKES and TRIG): SKIPS counts a voice left out once a note, at its strike or the first
    time later, not every block it is left out in (a held note had put thousands there).

    upstream v1.11 (audit trial AA, F51): OWED_KEYS given (with OWED_KEY(), which leaves the slot's machine key in R8 from
    the slot in R9), a note owed also keeps the machine it was owed on, at OWED_KEYS[t]; PERC's entry drops it if the
    track's machine is another by the next block. Before, one owed bit carried no machine, so a sample note left out and
    the track turned into PERC (or PERC into a Monomachine or sample machine) struck the new machine: a note nobody played.

    upstream v1.02 (audit F21): OWED given (with TRIG, the block's effective trigger word), a voice left out on a
    block its trigger is set keeps the note owed: OWED's bit 16 + t is set, and the next block's TRIG has it again
    (perc.program.trig_eff builds TRIG = the frame's trigger word | OWED at PERC's entry, then clears OWED). Before,
    the trigger was in that one frame only, so a note whose strike block was left out never sounded. v1.03 (audit
    F24): with OWED_AGES and FRAME_TRIG (the frame's own trigger word), an owed note waits at most OWED_LIFE blocks.

    VOICE() if it fits, else the slot's buffer zeroed and the skip counted. (upstream v1.00, audit pass 5: a call
    with GKEYS must also give RESTS or STRUCK: the skip path sets I5 back on the cost word only through those; with
    neither, I5 still points at GKEYS[t] (_expect_floor) and the cost's ease would land there. No call does that
    today.) T_WORD:
    the scratch word holding the slot; COST: the slots' cost words; BUFFERS: the track
    buffers' pointers (0x254a60). v0.36: RESTS (the slots' rest counters) given, a voice
    left out (with STRIKES, the slots' strike counters: left out STEAL_AT times in one note) is stolen: its counter set to REST_BLOCKS, so it rests (silent, free) until
    its next note, as a synth steals its oldest voice. Before, it was tried again the next
    block and, with time short, flickered in and out (DDRW's four-note chord: one block
    two voices, the next one). v0.49: LIMIT the limit word (PERC's: LIMIT_PERC); STRUCK and
    STOP (a sample voice): left out a second time in one note (STRUCK's bit t set by the
    first), STOP() ends the voice until its next note, instead of a crunchy flicker. 2026-11-15: RESERVE() adds to R8
    (how far into the frame plus the voice's expected cost) what must still fit after this voice (ANALOG 2's PARA: a
    chord's member keeps its leader's room, dnfw.engines.analog2.para.reserve); it keeps R8 and I5. 2026-12-18:
    FLOOR_MORE() (the RIFT walk's) may raise R10, the struck voice's floor, by the slot's machine; it keeps R8, R9 and I5
    and may clobber R11..R13. v0.91: LASTS
    (with STRIKES) the slots' last samples, then AT and RUN: a block the voice runs keeps its last
    sample and counts the run, FORGIVE in a row clearing its strikes; a block left out fades from
    the last sample when the voice ran the block before. v0.94: TRIG (with LASTS) the block's trigger word: a
    voice that runs after a block it did not run, its note not struck this block, fades in over this block
    ((j + 1) / 32), so a left-out block is a dip, not a fade out then a step back in (RIFT v0.53's YT-1)."""
    skip = p.label("gskip")
    done = p.label("gdone")
    p.e("R8 = EMUCLK;")
    p.st(START, 8)
    p.ld(9, MARK0)
    p.e("R8 = R8 - R9;", "how far into the frame")
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(10, cost)
    p.iop(9, 10, "+", 9)
    p.seti(5, 9)
    p.ldi(9, 0, 5, "this slot's last cost")
    if keys is not None:
        p.ipass(13, 9)                         # (the last cost, for PLAITS' 1.25 below)
    p.lsh(10, 9, -1)
    p.iop(9, 9, "+", 10)                       # x 1.5
    if keys is None:
        p.iconst(10, floor)                    # v0.91: FLOOR, or a sample voice's SMP_FLOOR
        if floor_more is not None:
            floor_more()
        _expect_floor(p, t_word, floor, trig, idle_floor, gkeys, gpeaks, gkey_word)
        p.iop(9, 9, "MAX", 10)
    else:
        def plaits(bound_read: bool = False):
            p.comment("b6: a PLAITS slot with a measured cost: at least PLAITS_FLOOR, else FLOOR")
            nob = p.label("gnob")
            flo = p.label("gflo")
            q15 = p.label("gq15")
            if not bound_read:
                _key_and_bound(p, t_word, keys)
            p.comment("2026-11-10 (poly16): a PLAITS slot: 1.25 x its last cost, not 1.5 x (PLAITS_SLACK_SHIFT)")
            p.e("R11 = PASS R11;")
            p.jump("EQ", q15)
            p.lsh(12, 13, -PLAITS_SLACK_SHIFT)
            p.iop(9, 13, "+", 12)
            p.place(q15)
            p.iconst(12, FLOOR)
            p.e("R11 = PASS R11;")
            p.jump("EQ", flo)
            p.comment("2026-11-10 (poly16): a PLAITS slot without a measured cost (a start, FRESH, or never")
            p.comment("rendered): its start bound, not FLOOR (at 60,000 a voice refused in its start never")
            p.comment("got a cost, stayed at FLOOR and was refused until stolen: the runner's poly16)")
            p.e("R12 = PASS R11;")
            p.e("R9 = PASS R9;")
            p.jump("EQ", flo)
            p.iconst(12, PLAITS_FLOOR)
            p.place(flo)
            p.iop(9, 9, "MAX", 12)
            p.comment("2026-11-09: a PLAITS note's first blocks: expected at its fixed bound, not the slot's")
            p.comment("stored cost (a start block's, another note's: stale)")
            p.e("R11 = PASS R11;")
            p.jump("EQ", nob)
            p.iconst(12, 16 * START_BLOCKS)
            p.e("COMP(R10, R12);")
            p.jump("GE", nob)
            p.e("R9 = PASS R11;", "the machine's start bound")
            p.place(nob)

        if idle_floor is None:
            plaits()
        else:
            def no_bound():
                p.comment("v0.99 (upstream's audit F3/F19) on a slot without a start bound (PERC): its expected floor")
                p.iconst(10, floor)
                _expect_floor(p, t_word, floor, trig, idle_floor, gkeys, gpeaks, gkey_word)
                p.iop(9, 9, "MAX", 10)
            _key_and_bound(p, t_word, keys)
            p.ifz(11, "EQ", no_bound, lambda: plaits(True))
    p.iop(8, 8, "+", 9)
    if reserve is not None:
        reserve()
    ok = p.label("gok") if admit is not None else None
    if admit is not None:                      # 2026-11-12 (dnfw.perc.pairs): a voice rendered ahead is admitted
        admit(ok)
    p.ld(10, limit)
    p.e("COMP(R8, R10);")
    p.jump("GT", skip)
    if admit is not None:
        p.place(ok)
    voice()
    p.e("R8 = EMUCLK;")
    p.ld(9, START)
    p.e("R8 = R8 - R9;", "what the voice cost")
    if admit is not None:                      # 2026-11-12 (dnfw.perc.pairs): a pair's partner render on its own slot
        from . import pairs as PAIRS
        PAIRS.shift(p, t_word)
    steady = p.label("gsteady")
    p.ld(10, FRESH)
    p.e("R10 = PASS R10;")
    p.jump("EQ", steady)
    p.comment("2026-11-09: a start block (FRESH): its cost kept as 0, the flag cleared")
    p.iconst(8, 0)
    p.st(FRESH, 8)
    p.place(steady)
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(10, cost)
    p.iop(9, 10, "+", 9)
    p.seti(5, 9)
    p.sti(0, 5, 8)
    if gkeys is not None:
        p.comment("audit proposal (F3): the slot's machine and the most it has cost here")
        p.ld(12, t_word)
        p.lsh(12, 12, 2)
        p.iconst(13, gkeys)
        p.iop(12, 13, "+", 12)
        p.seti(5, 12)
        p.ldi(13, 0, 5)
        p.ld(12, gkey_word)
        p.sti(0, 5, 12)
        p.ldi(10, (gpeaks - gkeys) // 4, 5)
        # v0.99 (audit F19): the peak falls by 1/1024 a block the voice runs (half in about 0.5 s), so a knob
        # swept to its costly end and back, one block an interrupt landed in, or a reload with the same machine
        # does not keep the slot's reserve up for the rest of the session
        p.lsh(11, 10, -10)
        p.iop(10, 10, "-", 11)
        p.iop(10, 10, "MAX", 8)
        # another machine: nothing known yet (this block's cost holds the voice's reset, not the machine's).
        # v1.05 (audit F27): the peak started at FLOOR, not 0. From 0 it was learned on the slot's next
        # block, which for a Machinedrum or Monomachine voice is always a block that renders no chunk
        # (about a tenth of the machine's cost), so the block after that was admitted on IDLE_FLOOR and
        # ran up to 32,000 cycles past LIMIT after every load or machine change. From FLOOR it falls to
        # the machine's real level at 1/1024 a block (about half a second)
        # v1.06 (audit F27): another machine: its peak starts at the machine's worst block (dnfw.perc.costs),
        # not FLOOR, and this block (the voice's reset) is not learned from
        p.ldi(9, RECS_OFF // 4, 5)                  # audit trial B: the slot's own record, falling by 1/64 a block it runs
        p.lsh(11, 9, -6)
        p.iop(9, 9, "-", 11)
        p.iop(9, 9, "MAX", 8)
        p.if_(12, "NE", 13, lambda: p.iconst(9, 0), kind="i")     # another machine: nothing known of it yet
        p.sti(RECS_OFF // 4, 5, 9)
        def changed():                              # I4: the voice has run; I5 is GKEYS[t]
            worst_of(p, gkey_word, 10, 4)
            # audit trial D (F32): nor does the cost word keep the reset (x 1.5, it shut the note out for the next
            # three blocks, and the third strike stole it)
            p.ld(9, t_word)
            p.lsh(9, 9, 2)
            p.iconst(11, cost)
            p.iop(9, 11, "+", 9)
            p.seti(4, 9)
            p.lsh(9, 10, -1)
            p.sti(0, 4, 9)
        p.if_(12, "NE", 13, changed, kind="i")
        p.sti((gpeaks - gkeys) // 4, 5, 10)
    if lasts is not None and strikes is not None:
        if trig is not None:
            _fade_in(p, t_word, buffers, lasts, trig)
        _keep_last(p, t_word, buffers, strikes, lasts)
    p.jump("", done)
    p.place(skip)
    p.comment("no time left in this frame: the voice is silent this block (its state kept),")
    p.comment("and its expected cost eased by a quarter, so it is tried again")
    if owed is not None and trig is not None:
        assert owed_ages is not None and frame_trig is not None
        assert (owed_keys is None) == (owed_key is None)
        p.comment("v1.02 (audit F21): a note struck this block and left out is owed to the next")
        p.ld(9, t_word)
        p.iconst(10, 1 << 16)
        p.e("R10 = LSHIFT R10 BY R9;")
        if p.run:
            p.setR(10, (1 << 16) << (p.r[9] & 31) & 0xFFFFFFFF)
        p.ld(8, trig)
        p.iop(11, 8, "AND", 10)

        def owe():
            # v1.03 (audit F24): an owed note lives OWED_LIFE blocks after its own, then is dropped as before
            # v1.02 (its age, per slot, at OWED_AGES: 1 on the frame's own trigger, one more each block owed)
            p.iconst(9, owed_ages)
            p.ld(8, t_word)
            p.lsh(8, 8, 2)
            p.iop(9, 9, "+", 8)
            p.seti(4, 9)
            p.ldi(9, 0, 4)                       # the slot's age so far
            p.iconst(8, 1)
            p.iop(9, 9, "+", 8)                  # one block more
            p.ld(8, frame_trig)
            p.iop(8, 8, "AND", 10)

            def fresh():
                p.iconst(9, 1)                   # the frame's own trigger: a new note, age 1
            p.ifz(8, "NE", fresh)
            p.iconst(8, OWED_LIFE + 1)
            p.iop(8, 9, "-", 8)

            def keep():
                p.sti(0, 4, 9)
                p.ld(8, owed)
                p.iop(8, 8, "OR", 10)
                p.st(owed, 8)
                if owed_keys is not None:      # audit trial AA (F51): and the machine it is owed on
                    p.ld(9, t_word)
                    owed_key()
                    p.ld(9, t_word)
                    p.lsh(9, 9, 2)
                    p.iconst(10, owed_keys)
                    p.iop(9, 10, "+", 9)
                    p.seti(4, 9)
                    p.sti(0, 4, 8)

            def drop():
                p.iconst(9, 0)
                p.sti(0, 4, 9)
            p.ifz(8, "LT", keep, drop)
        p.ifz(11, "NE", owe)
    if gkeys is not None:
        # v0.99 (audit F19, measured 2026-12-12): the slot's peak eases by a quarter too. A voice left out does
        # not run, so the 1/1024 fall above never came: a peak forced to 200,000 kept all six slots out for
        # 1,560 blocks (every block of the run), each new note stolen again at its first block
        p.ld(9, t_word)
        p.lsh(9, 9, 2)
        p.iconst(10, gkeys)
        p.iop(9, 10, "+", 9)
        p.seti(4, 9)
        # v1.06 (audit F29): a machine change left out: GKEYS[t] keeps the new key with PENDING set, and GPEAKS[t]
        # the change's expectation (worst x 1.25 + RESET_COST), which the ease below brings down block by block.
        # The run path still sees another machine (PENDING makes the key differ): its peak starts at the worst
        # block and the reset block is not learned from
        p.ldi(11, 0, 4)
        p.ld(12, gkey_word)
        p.iconst(13, PENDING)
        p.iop(12, 12, "OR", 13)

        def seed():
            change_cost(p, 11, gkey_word, 5)
            p.ld(12, gkey_word)
            p.iconst(13, PENDING)
            p.iop(12, 12, "OR", 13)
            p.sti(0, 4, 12)
            worst_of(p, gkey_word, 10, 5)
            p.lsh(13, 10, -2)
            p.iop(10, 10, "+", 13)
            p.iop(10, 10, "+", 11)
            p.sti((gpeaks - gkeys) // 4, 4, 10)
        p.ld(13, gkey_word)
        p.if_(11, "NE", 12, lambda: p.if_(11, "NE", 13, seed, kind="i"), kind="i")
        p.ldi(10, (gpeaks - gkeys) // 4, 4)
        p.lsh(9, 10, -2)
        p.iop(10, 10, "-", 9)
        p.sti((gpeaks - gkeys) // 4, 4, 10)
        p.ldi(10, RECS_OFF // 4, 4)                 # audit trial B: the record by 1/64 a block left out
        p.lsh(9, 10, -6)
        p.iop(10, 10, "-", 9)
        p.sti(RECS_OFF // 4, 4, 10)
    if rests is not None:
        def steal():
            p.ld(9, t_word)
            p.lsh(9, 9, 2)
            p.iconst(10, rests)
            p.iop(9, 10, "+", 9)
            p.seti(4, 9)
            p.iconst(9, rest_blocks)
            p.sti(0, 4, 9)
            count_steal(p)                   # 2026-11-22: the meter's CUT
        if strikes is None:
            p.comment("v0.36: stolen: it rests until its next note")
            steal()
        else:
            p.comment("v0.36: a strike; at STEAL_AT strikes in one note, stolen: it rests until its next note")
            nostrike = p.label("gnostr")
            if keys is not None:
                p.comment("2026-11-09: a PLAITS note's newest block (its trig block): no strike")
                _key_and_bound(p, t_word, keys)
                p.e("R11 = PASS R11;")
                p.jump("EQ", f"{nostrike}x")
                p.iconst(12, 16)
                p.e("COMP(R10, R12);")
                p.jump("LT", nostrike)
                p.place(f"{nostrike}x")
            p.ld(9, t_word)
            p.lsh(9, 9, 2)
            p.iconst(10, strikes)
            p.iop(9, 10, "+", 9)
            p.seti(4, 9)
            p.ldi(9, 0, 4)
            p.iconst(10, 1)
            p.iop(9, 10, "+", 9)
            p.sti(0, 4, 9)
            p.iconst(10, steal_at)
            p.if_(9, "GE", 10, steal, kind="i")
            p.place(nostrike)
        p.ld(9, t_word)                        # I5 again: the slot's cost word
        p.lsh(9, 9, 2)
        p.iconst(10, cost)
        p.iop(9, 10, "+", 9)
        p.seti(5, 9)
    if struck is not None:
        p.comment("v0.49: a sample voice left out a second time in this note stops until its next")
        p.ld(9, t_word)
        p.iconst(10, 1)
        p.e("R10 = LSHIFT R10 BY R9;")
        if p.run:
            p.setR(10, _bit(p.r[9]))
        p.ld(8, struck)
        p.iop(11, 8, "AND", 10)
        p.ifz(11, "NE", lambda: (stop(), count_steal(p)),   # (2026-11-22: the meter's CUT)
              lambda: (p.iop(8, 8, "OR", 10), p.st(struck, 8)))
        p.ld(9, t_word)                        # I5 again: the slot's cost word
        p.lsh(9, 9, 2)
        p.iconst(10, cost)
        p.iop(9, 10, "+", 9)
        p.seti(5, 9)
    p.ldi(9, 0, 5)                             # I5: the slot's cost word, still
    p.lsh(10, 9, -2)
    p.e("R9 = R9 - R10;")
    p.sti(0, 5, 9)
    counted = p.label("gcounted")
    if skip_a_note:
        assert strikes is not None and trig is not None
        fresh_note = p.label("gfreshn")
        struck_now(p, t_word, trig)
        p.jump("LT", fresh_note)
        p.ld(9, t_word)
        p.lsh(9, 9, 2)
        p.iconst(10, strikes)
        p.iop(9, 10, "+", 9)
        p.seti(4, 9)
        p.ldi(9, 0, 4)
        p.iconst(10, 1)
        p.e("COMP(R9, R10);")
        p.jump("NE", counted)                  # (its strikes went up just above: 1 is the note's first)
        p.place(fresh_note)
    p.ld(8, SKIPS)
    p.iconst(9, 1)
    p.iop(8, 8, "+", 9)
    p.st(SKIPS, 8)
    if skip_a_note:
        p.place(counted)
    nomask = p.label("gnomask")
    if keys is not None:
        p.comment("b6: the CPU flag only for a new note (its key's age under NEW_NOTE_BLOCKS)")
        _key_and_bound(p, t_word, keys)
        p.iconst(12, 16 * NEW_NOTE_BLOCKS)
        p.e("COMP(R10, R12);")
        p.jump("GE", nomask)
    p.ld(9, t_word)                            # v0.30: and which slot, for the page's CPU flag
    p.iconst(10, 1)
    p.e("R10 = LSHIFT R10 BY R9;")
    if p.run:
        p.setR(10, _bit(p.r[9]))
    p.ld(8, SKIPMASK)
    p.iop(8, 8, "OR", 10)
    p.st(SKIPMASK, 8)
    p.place(nomask)
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(10, buffers)
    p.iop(9, 10, "+", 9)
    p.seti(5, 9)
    p.ldi(9, 0, 5)
    # I4, not I5: I5 is the DT2 decimator's, used only pre-modified (its L5 may be a
    # circular length on the unit, which a post-modify would wrap into stock memory)
    p.seti(4, 9, "the slot's buffer")
    if lasts is not None and strikes is not None:
        _fade(p, t_word, lasts)
    else:
        p.iconst(8, 0)
        p.loop(COUNT, 8, lambda: [p.stpost(4, 8) for _ in range(4)])
    p.place(done)


# -- 2026-11-10: the inserts (dnfw.inserts): their time apart, and their deadline ---------------------
def ins_start(p, k: int | None = None) -> None:
    """an insert pass begins: INS_T0 = EMUCLK, and INS_DLP = this pass's deadline (cycles after MARK0; 0
    when none is known yet). 2026-11-11 (the unit's telemetry: FDN8/XDLY on the bus passed through for
    thousands of blocks at a 60 % frame, no voice skipped): INS_DEADLINE leaves room for the WHOLE stock
    tail (TAIL), but a pass that starts late in it (the post pass at the sends, the bus pass before the
    output stage) has part of that tail behind it. The stock's time done since our voices and before this
    pass, INS_T0 - OURS_END - INS_ACC (the earlier passes' time out), is added back, held to 0 .. TAIL -
    REST_OUT (what follows the last pass, the output stage, measured: TAIL can read low, as its readings
    over 0.7 P are not taken). Emit only. Clobbers R8, R9."""
    if p.run:
        return
    z = p.label("isz")
    p.e("R8 = EMUCLK;", "the inserts' time: this pass from here")
    p.st(INS_T0, 8)
    p.ld(9, OURS_END)
    p.e("R8 = R8 - R9;", "since our voices ..")
    p.ld(9, INS_ACC)
    p.e("R8 = R8 - R9;", ".. the stock's time done before this pass")
    p.ld(9, REST_OUT)
    p.e("R8 = R8 + R9;")
    p.ld(9, TAIL)
    p.iop(8, 8, "MIN", 9)
    p.ld(9, REST_OUT)
    p.e("R8 = R8 - R9;", "held to TAIL - REST_OUT: the output stage is always to come")
    p.iconst(9, 0)
    p.iop(8, 8, "MAX", 9)
    p.ld(9, INS_DEADLINE)
    p.e("R9 = PASS R9;")
    p.jump("EQ", z)
    p.e("R9 = R9 + R8;", "no longer to come")
    p.place(z)
    p.st(INS_DLP, 9)
    if k is not None:
        assert 0 <= k < INS_ROOM_PASSES
        nz = p.label("irz")
        p.e("R9 = PASS R9;")
        p.jump("EQ", nz)
        p.e("R8 = EMUCLK;")
        p.e("R8 = R9 - R8;", "the room before this pass's deadline ..")
        p.ld(9, MARK0)
        p.e("R8 = R8 + R9;", ".. from here, in the frame")
        p.ld(9, INS_ROOM + 4 * k)
        p.iop(8, 8, "MIN", 9)
        p.st(INS_ROOM + 4 * k, 8)
        p.place(nz)


def ins_end(p, last: bool = False) -> None:
    """an insert pass ends: INS_ACC += EMUCLK - INS_T0; LAST (the bus pass): INS_BUSEND = EMUCLK too (2026-11-11,
    REST_OUT). 2026-11-12: K given (the pass, INS_ROOM's index), INS_ROOM[K] = min(itself, INS_DLP - (EMUCLK - MARK0))
    when a deadline is known. Emit only. Clobbers R8, R9."""
    if p.run:
        return
    p.e("R8 = EMUCLK;")
    if last:
        p.st(INS_BUSEND, 8)
    p.ld(9, INS_T0)
    p.e("R8 = R8 - R9;", "this pass's time")
    p.ld(9, INS_ACC)
    p.e("R8 = R8 + R9;")
    p.st(INS_ACC, 8)


def ins_gate(p, cost_at: int, aux_at: int, status_at: int, run, grace: bool = False, typ_at: int | None = None) -> None:
    """2026-11-12 (main: the unit's skips toggled inserts wet / dry every block, a click each): RUN() for an insert
    instance by its bound (the word at COST_AT) against the pass's deadline, as ins_admit, but an instance once
    refused stays out until it has fitted INS_HOLD blocks in a row. Its out count is word 2 of its aux words (the
    address at AUX_AT). STATUS_AT gets 0 ran, 1 ran again after being out, 2 left out (just refused), 3 left out
    (still); 2 counts in INS_SKIPS (2026-12-12, fx-ports: 3 no longer: the meter takes INS_SKIPS less the types' counts for
    the A2 filter voices left dry). The model reads INS_TESTCLK for EMUCLK (0 deadline: every block fits, as
    the runner). GRACE (the bus pass, opt-host's ins_fade): a refusal still within P/16 past the deadline is 4, RUN
    once more (the caller fades it out over that block), counted as left out. TYP_AT (opt-host's INS_TSKIP, 2026-11-12):
    the word holding the type; a block just refused or faded counts under min(type, 15), a held-out one under word 0
    (2026-12-12, fx-ports: words 14 and 15 are types now, RECT and FLNG + FILT; until then 14 held out, 15 faded).
    Clobbers R0-R3, R8-R10, R12, I4 before RUN."""
    p.iconst(9, 1)                               # fits
    p.ld(10, INS_DLP)

    def check():
        if p.run:
            p.ld(8, INS_TESTCLK)
        else:
            p.e("R8 = EMUCLK;")
        p.ld(9, MARK0)
        p.iop(8, 8, "-", 9)
        p.ld(9, cost_at)
        p.iop(8, 8, "+", 9)
        p.iconst(9, 1)
        p.if_(8, "GT", 10, lambda: p.iconst(9, 0), kind="i")
    p.ifz(10, "NE", check)
    p.ld(2, aux_at)
    p.seti(4, 2)
    p.ldi(3, 2, 4)                               # the out count

    def fits():
        def back():
            p.iconst(12, 1)
            p.iop(3, 3, "-", 12)
            p.sti(2, 4, 3)
            p.iconst(0, 3)
            p.ifz(3, "EQ", lambda: p.iconst(0, 1))
        p.iconst(0, 0)
        p.ifz(3, "NE", back)

    def refused():
        def just():
            p.iconst(0, 2)
            if grace:                            # R8: when it would end, R10 the deadline
                p.ld(1, PERIOD)
                p.lsh(1, 1, -4)
                p.iop(1, 10, "+", 1)
                p.if_(8, "LE", 1, lambda: p.iconst(0, 4), kind="i")
        p.iconst(0, 3)
        p.ifz(3, "EQ", just)
        p.iconst(3, INS_HOLD)
        p.sti(2, 4, 3)
    p.ifz(9, "NE", fits, refused)
    p.st(status_at, 0)

    def counted():                               # (2026-12-12, fx-ports) a refusal (2) and a fade (4): INS_SKIPS, and the
        p.ld(8, INS_SKIPS)                       # type's word, min(type, 15)
        p.iconst(9, 1)
        p.iop(8, 8, "+", 9)
        p.st(INS_SKIPS, 8)
        if typ_at is not None and not p.run:
            p.ld(1, typ_at)
            count_skip_r(p, 1)

    def held():                                  # (2026-12-12) a block held out (3): word 0 alone, not INS_SKIPS
        if typ_at is not None and not p.run:
            p.iconst(1, 0)
            count_skip_r(p, 1)
    p.iconst(1, 2)

    def out():
        p.iconst(1, 3)
        p.if_(0, "EQ", 1, held, counted, kind="i")
    p.if_(0, "GE", 1, out, kind="i")
    p.ld(0, status_at)                           # RUN once in the code: 0, 1, and (GRACE) 4
    if grace:
        p.iconst(1, 4)
        p.if_(0, "EQ", 1, lambda: p.iconst(0, 0), kind="i")
    p.iconst(1, 2)
    p.if_(0, "LT", 1, run, kind="i")


# 2026-11-12 (round 13, main: which insert is refused): the blocks left out per insert type, 16 words in L1 (the memory
# arbiter's allotment, F2's tail after opt-mnm's table; zeros at power-on, dnfw.waverider.dsp's span): words 1..15 the
# types (dnfw.inserts.design; 15 FLNG and FILT together), word 0 the blocks held out (2026-12-12, fx-ports; until then
# words 0..13 the types, 14 held out, 15 faded). Cumulative; the
# idle packet's units 42..57 carry their low 16 bits to the ColdFire (link.c smp_ins_tskip, DIAG)
INS_TSKIP = 0x2E1700
INS_TSKIP_WORDS = 16
# .. then each insert pass's least room before its deadline since the ColdFire last heard (INS_DLP - (EMUCLK - MARK0)
# as the pass starts, signed cycles; ins_start(p, k)): k 0 the A2 filters, 1 the pre pass, 2 the post pass, 3 the bus
# pass. 0x7FFFFFFF: none seen (power-on, and after each idle packet). Read with TAIL by the idle packet (units 58..62):
# the unit's own measure of how close the deadline is, for the guard's margin (main's (a))
INS_ROOM = INS_TSKIP + 4 * INS_TSKIP_WORDS
INS_ROOM_PASSES = 4
INS_ROOM_NONE = 0x7FFFFFFF
INS_TEL_END = INS_ROOM + 4 * INS_ROOM_PASSES


def count_skip(p, typ: int | None = None, typ_at: int | None = None) -> None:
    """INS_TSKIP[type] + 1: TYP the type, or TYP_AT the address of the word holding it (min(type, 15)). Emit only.
    Clobbers R8, R9, R12 (and I4 by TYP_AT)"""
    if p.run:
        return
    if typ is not None:
        assert 0 <= typ < INS_TSKIP_WORDS
        at = INS_TSKIP + 4 * typ
        p.ld(8, at)
        p.iconst(9, 1)
        p.e("R8 = R8 + R9;")
        p.st(at, 8)
        return
    p.ld(9, typ_at)
    p.iconst(12, INS_TSKIP_WORDS - 1)
    p.iop(9, 9, "MIN", 12)
    p.lsh(9, 9, 2)
    p.iconst(12, INS_TSKIP)
    p.iop(9, 12, "+", 9)
    p.seti(4, 9)
    p.ldi(8, 0, 4)
    p.iconst(12, 1)
    p.e("R8 = R8 + R12;")
    p.sti(0, 4, 8)


def count_skip_r(p, r: int) -> None:
    """INS_TSKIP[min(R{r}, 15)] + 1 (the inserts' own gate, opt-inserts: the type in a register; 2026-12-12: min, not & 15,
    FILT is 16). Emit only. Clobbers R8, R9, R12, I4 (so R must not be one of R8, R9, R12)"""
    assert r not in (8, 9, 12)
    if p.run:
        return
    p.iconst(12, INS_TSKIP_WORDS - 1)
    p.iop(9, r, "MIN", 12)
    p.lsh(9, 9, 2)
    p.iconst(12, INS_TSKIP)
    p.iop(9, 12, "+", 9)
    p.seti(4, 9)
    p.ldi(8, 0, 4)
    p.iconst(12, 1)
    p.e("R8 = R8 + R12;")
    p.sti(0, 4, 8)


def ins_admit(p, cost: int, run, typ: int | None = None, typ_at: int | None = None) -> None:
    """RUN() if the insert is expected to end before its pass's deadline (INS_DLP: EMUCLK - MARK0
    + COST), or no deadline is known yet (0: the runner, a frame not measured); else INS_SKIPS + 1 and the
    insert left out of this block (the sound passes as it is), and (2026-11-12) its type's count (count_skip) when TYP
    or TYP_AT is given. The model always runs it (the runner's clock does not move either). Clobbers R8-R10 before RUN (and R12,
    I4 when left out)."""
    if p.run:
        run()
        return
    go = p.label("iago")
    done = p.label("iadone")
    p.ld(10, INS_DLP)
    p.e("R10 = PASS R10;")
    p.jump("EQ", go)
    p.e("R8 = EMUCLK;")
    p.ld(9, MARK0)
    p.e("R8 = R8 - R9;", "into the frame")
    p.iconst(9, cost)
    p.e("R8 = R8 + R9;", "and this insert's bound")
    p.e("COMP(R8, R10);")
    p.jump("LE", go)
    p.ld(8, INS_SKIPS)
    p.iconst(9, 1)
    p.e("R8 = R8 + R9;")
    p.st(INS_SKIPS, 8)
    if typ is not None or typ_at is not None:
        count_skip(p, typ, typ_at)
    p.jump("", done)
    p.place(go)
    run()
    p.place(done)


def _fade_in(p, t_word: int, buffers: int, lasts: int, trig: int) -> None:
    """v0.94 (RIFT v0.53, YT-1): a block the voice ran after a block it did not (AT[t] + 1 != BLOCKS), its
    note not struck this block (bit 16 + t of TRIG clear): its buffer fades in, sample j x (j + 1) / 32, so
    it comes back from the fade out's 0 without a step. A note struck this block keeps its attack as it is.
    Read before _keep_last moves AT. Clobbers R8-R13, I4, I5."""
    p.comment("v0.94: back after a left-out block, not struck now: a fade in over this block")
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(10, lasts + AT_OFF)
    p.iop(10, 10, "+", 9)
    p.seti(5, 10)
    p.ldi(8, 0, 5, "the block it last ran")
    p.iconst(12, 1)
    p.iop(8, 8, "+", 12)
    p.ld(11, BLOCKS)
    p.iconst(10, 0)
    p.if_(8, "NE", 11, lambda: p.iconst(10, 1), kind="i")      # a gap
    p.ld(11, trig)
    p.lsh(11, 11, -16)
    p.ld(12, t_word)
    p.iconst(13, 1)
    p.e("R13 = LSHIFT R13 BY R12;")
    if p.run:
        p.setR(13, _bit(p.r[12]))
    p.iop(11, 11, "AND", 13)
    p.ifz(11, "NE", lambda: p.iconst(10, 0))                    # struck now: its attack as it is

    def fade():
        p.ld(9, t_word)
        p.lsh(9, 9, 2)
        p.iconst(10, buffers)
        p.iop(10, 10, "+", 9)
        p.seti(5, 10)
        p.ldi(11, 0, 5)
        p.seti(4, 11, "the slot's buffer")
        p.fconst(12, 1.0 / 32.0)
        p.fpass(9, 12, "(j + 1) / 32")

        def one():
            p.ldi(8, 0, 4)
            p.e("F8 = F8 * F9;")
            p.e("F9 = F9 + F12;")
            p.stpost(4, 8)
        p.loop(COUNT, 8, lambda: [one() for _ in range(4)], one=13)
    p.ifz(10, "NE", fade)


def _keep_last(p, t_word: int, buffers: int, strikes: int, lasts: int) -> None:
    """v0.91, a block the voice ran: LASTS[t] its buffer's last sample, AT[t] this block, RUN[t] one
    more (1 after a gap); FORGIVE in a row clear its strikes. Clobbers R8-R13, I5."""
    p.comment("v0.91: the voice's last sample, for a fade if it is left out later; its run in a row")
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(10, buffers)
    p.iop(10, 10, "+", 9)
    p.seti(5, 10)
    p.ldi(11, 0, 5)                            # the slot's buffer
    p.seti(5, 11)
    p.ldi(8, 31, 5, "its last sample")
    p.iconst(10, lasts)
    p.iop(10, 10, "+", 9)
    p.seti(5, 10)
    p.sti(0, 5, 8)
    p.ld(11, BLOCKS)                           # now
    p.iconst(10, lasts + AT_OFF)
    p.iop(10, 10, "+", 9)
    p.seti(5, 10)
    p.ldi(8, 0, 5)                             # the block it last ran
    p.sti(0, 5, 11)
    p.iconst(12, 1)
    p.iop(8, 8, "+", 12)
    p.iconst(10, lasts + RUN_OFF)
    p.iop(10, 10, "+", 9)
    p.seti(5, 10)
    p.ldi(13, 0, 5)
    p.iop(13, 13, "+", 12)                     # in a row: one more
    p.if_(8, "NE", 11, lambda: p.iconst(13, 1), kind="i")   # after a gap: the first
    p.sti(0, 5, 13)

    def clear():
        p.iconst(10, strikes)
        p.iop(10, 10, "+", 9)
        p.seti(5, 10)
        p.iconst(8, 0)
        p.sti(0, 5, 8)
    p.iconst(12, FORGIVE)
    p.if_(13, "GE", 12, clear, kind="i")


def _fade(p, t_word: int, lasts: int) -> None:
    """v0.91, a block left out, I4 the slot's buffer: a ramp from LASTS[t] to 0 over the block when
    the voice ran the block before (AT[t] + 1 = BLOCKS), else zeros; LASTS[t] then 0 (a second block
    left out is silent). A last sample not finite, or 2 or more in size, starts from 0. Clobbers
    R8-R12, I5."""
    p.comment("v0.91: a fade from the voice's last sample to 0 over this block")
    p.ld(9, t_word)
    p.lsh(9, 9, 2)
    p.iconst(12, lasts)
    p.iop(9, 12, "+", 9)
    p.seti(5, 9)
    p.ldi(8, 0, 5, "its last sample")
    p.iconst(12, 0)
    p.sti(0, 5, 12)                            # once
    p.iconst(10, AT_OFF)
    p.iop(10, 10, "+", 9)
    p.seti(5, 10)
    p.ldi(10, 0, 5, "the block it last ran")
    p.iconst(12, 1)
    p.iop(10, 10, "+", 12)
    p.ld(11, BLOCKS)
    p.if_(10, "NE", 11, lambda: p.iconst(8, 0), kind="i")
    p.iconst(12, 0x7FFFFFFF)
    p.e("R9 = R8 AND R12;")
    p.iconst(12, 0x40000000)
    p.e("COMP(R9, R12);", "|x| >= 2, inf or NaN: from 0")
    p.e("IF GE R8 = R8 XOR R8;")
    p.fconst(12, 1.0 / 32.0)
    p.e("F9 = F8 * F12;", "a 32nd a sample")
    p.loop(COUNT, 8, lambda: [(p.e("F8 = F8 - F9;"), p.stpost(4, 8)) for _ in range(4)])
