"""PERC's whole DSP program: the type-5 loop (in Waverider's former place), one voice a
slot, the machines (dnfw.perc.machines), written once for both backends (dnfw.perc.dsl).

`voice(p, L, t)` is one slot's block -- what run mode executes as the model, and what the
SHARC runner holds the assembled code to. `program(L, ...)` adds the loop around it: the
register save the per-track chain expects (PING's tail restores it), the 16 slots, and the
jump on to RESONATOR's entry.
"""

from __future__ import annotations

import math

from . import machines as M
from .dsl import Prog
from ..md import voice as MDV
from ..md import core as MDK
from ..engines.analog2 import para as PARA

MD_LEVEL = 1.4                            # the Machinedrum's full scale on a DN2 track: v0.22 +6 dB (0.7 in v0.17..v0.21),
                                          # its default hits as loud as WaveTone's and FM Tone's default notes

SAVE = 0x2DDE00                          # the save area PING's tail restores from
I3_BIAS = 96                                 # 2026-11-10 (shrink): words; see voice()
SAVE_REGS = [f"R{k}" for k in range(16)] + ["I0", "I1", "I2", "I3", "I4", "I5", "I12",
                                            "M0", "M1", "M2", "M3", "M4",
                                            "I6"]      # 2026-11-21: the constant pool's (dnfw.perc.cpool), restored
                                                       # by PERC itself before it leaves (PING restores the others)
NOTE_CELLS = 0x254B14
TRIG_WORD = 0x25C4AC
BUFFERS = 0x254A60
RECORDS, RECORD_STRIDE = 0x2554B8, 0x234
MACHINE_TYPE = 5
# v0.26: the Monomachine's synth machines (docs/design/md-mnm/mnm.md), each its own machine type, in PERC's
# voice: type -> index in dnfw.mnm.machines.MACHINES
from ..mnm import machines as _mnm_types   # noqa: E402
MNM_TYPES: dict[int, int] = {}            # 6, 7 (CZ's and RESONATOR's until v0.25), 14..
for _k, _t in enumerate(_mnm_types.TYPES):   # 2026-11-11: MONOMACHINE's type -> its first engine's voice; ENGN
    MNM_TYPES.setdefault(_t, _k)             # (page 1 H) adds the engine (mono_engine)
# (2.0 stage 3 item 7) a machine genie's type -> its slot (dnfw.md.voice GENIES, after the Monomachine machines): played
# as a Monomachine-style machine (its own level, no PERC track effects), its code the lamp's unit once the loader patches
# its slot (as built, four steps that do nothing; the DSP's machine lookup keeps the type on the MIDI machine's silent slot
# until then: dnfw.waverider.loader MACHINE_GENIES)
GENIE_VOICES = {M.GENIE_TYPE: len(_mnm_types.MACHINES) + g for g, M in enumerate(MDV.GENIES)}
VOICE_TYPES = {**MNM_TYPES, **GENIE_VOICES}   # every Monomachine-style type -> its voice (C['mnm'] - 1)


def mnm_name(k: int) -> str:
    """the name of Monomachine-style voice K (VOICE_TYPES' values): a Monomachine machine's, a genie slot's ("GENIE 58")"""
    return _mnm_types.NAMES[k] if k < len(_mnm_types.NAMES) else MDV.GENIES[k - len(_mnm_types.NAMES)].NAME
# 2026-11-11: MONOMACHINE's engine, from page 1 H's record (PERC's eighth, M.PARAMS[7]) as the page reads the choice:
# knob = (v 254 + top) / (2 top), engine = (knob n) >> 7 (md_page.c mnm_k, mnm_choice_of): the least v of each
# engine past the first
MONO_ENGN_REC = M.PARAMS[_mnm_types.MONO_ENGINE_K]


def _mono_thresholds() -> tuple[int, ...]:
    _rid, _slot, lo, top = MONO_ENGN_REC
    assert lo == 0                               # mono_engine compares the word >> 8 itself
    n = len(_mnm_types.MONO_ENGINES)
    e_of = [(((v * 254 + top) // (2 * top)) * n) >> 7 for v in range(top + 1)]
    return tuple(e_of.index(e) for e in range(1, n))


MONO_THRESHOLDS = _mono_thresholds() if _mnm_types.MONO_ENGINES else ()
# the engine's TUNE: page 2 H, PERC's TYPE record (0..127), read into p7 (the engine's eighth) for MONOMACHINE
MONO_TUNE_REC = M.TYPE_REC + (0, 127)
MNM_LEVEL = 0.25                         # a Monomachine machine's full scale on a DN2 track
# v0.27: each machine's own level, by name (owner: MNM-1 was quiet); a machine without one plays
# at MD_LEVEL (SOPHIE). 0.25 put SID's default sound at a peak of 0.046 on its track's buffer, DPRO
# Wave's 0.022, DDRW's 0.26, DENS's 0.13, VO-6's 0.015, where the Machinedrum machines peak at
# 1.0..1.4 (the model, 2026-10-27); each now peaks about 1.0 at its defaults. SID, the DPRO
# machines and VO-6 went on 2026-11-08 and came back on 2026-11-11 with their levels (28eb110's
# parent); a level is emitted only for a machine in this build.
MNM_LEVELS: dict[str, float] = {"DRONE": 0.7,   # 2026-11-09: DRONE peaks 1.5..1.8 at gain 1 (half MD_LEVEL; by ear later)
                                "SID 6581": 5.4, "DPRO-WAVE": 11.5, "DPRO-DDRW": 0.95, "DPRO-DENS": 2.0,
                                "VO-6": 16.5}
# 2026-11-12 (the User: "compare the engine levels, they should match approx, don't boost out of the blue"): each
# engine at its defaults measured as v0.22 measured MD_LEVEL (the amp stage's input, note 60, 227 ms; the table and
# method: test/test_engine_levels.py, docs/design/machines/levels.md), then moved into its band only when outside it: a held synth's
# RMS within +-2 dB of stock WaveTone's (-26.4 dB), a hit's peak within +-2 dB of the stock synths' mean peak
# (-17.3 dB). dB on top of the level the engine had (MNM_LEVELS, else MD_LEVEL); PLAITS by model (plaits_level)
# 2026-11-12 (the User, on r11f: SOPHIE "very loud"; "bring it back how it was, apply the correction only to the melodic
# synths"): the drums and percussion (SOPHIE, PLAITS BD SD HH) at their levels before; the Machinedrum as is
LEVEL_DB: dict[str, float] = {"ANALOG2": -3.2, "TB303": +4.0,   # TB303, DENS: held under the runner's 4.0 at all knobs 127
                              # DPRO-DDRW: +2.9, then +6.0 (2026-11-21, the User's "a" on 4): its MIX gain 4 -> 1.5
                              # (mnm.ddrw MIX_GAIN: no more clip in the machine) left it 6.0 dB quieter in RMS at its
                              # defaults (notes 36, 60); brought back after the machine, where nothing clips; its
                              # loudest setting found then +8.4 dB, under HEADROOM_DB's +9 target
                              "DPRO-WAVE": +4.1, "DPRO-DDRW": +2.9 + 6.0, "DPRO-DENS": +4.7,
                              # 2026-11-14 (the User: "Juno level: good"): measured on the unit (r5, the same track,
                              # both machines at their defaults) JUNO is +4.1 dB over stock WaveTone on single notes,
                              # +3.9 dB on 4-note chords, and its chords clip alone (peak 1.000); the runner had it at
                              # +1.1 (docs/design/machines/levels.md). -4.0 dB brings it level with WaveTone on the unit
                              "JUNO": -4.0,
                              # 2026-11-20: DRUM's KICK at its start, the model's voice (MD_LEVEL), first 300 ms: RMS
                              # -8.7 dB against TRX-BD's -12.7 and EFM-BD's -11.2; -3.0 between them (its worst corner's
                              # engine peak 0.96, so the voice stays under MD's 1.4)
                              "DRUM": -3.0}
PLAITS_LEVEL_DB: dict[str, float] = {"WS": -2.8, "": -2.8,      # "" the retired choice, which plays WS
                                     "SWRM": +2.5, "MDAL": +2.2, "STRG": +8.4}   # STRG: its start in the runner's MODL walk under 4.0


# 2026-11-21 (the User: "just make it quieter! not a limiter... a synth in its normal settings must not clip. and if it
# happens the !clip should display"; "Yes, all of them"): on top of the band, each engine whose loudest setting went
# past the target comes down by HEADROOM_DB. The target: the engine's worst knob setting found (43 settings, notes 36
# and 60, the Python model), one note, track LEVEL and AMP VOL at 127: Overbridge's main stays 1 dB under its full scale,
# a machine peak of +9 dB at most (the SHARC runner: a machine's output reaches the main bus 18.5 dB lower at LEVEL 100,
# VOL 100; scratch/clip-inner/levels.md). Its band is no longer held (test_engine_levels)
HEADROOM_DB: dict[str, float] = {"TB303": -4.5,      # DEC 127 at note 36: +13.1 dB
                                 "ANALOG2": -4.0,    # its knee gone: +12.6 dB at all 127
                                 "JUNO": -3.0,       # +11.7 dB (a random setting)
                                 "DRONE": -2.0}      # its knee gone: +3.7 dB; no hotter than with the knee


def _db(x: float) -> float:
    return 10.0 ** (x / 20.0)


for _n, _d in LEVEL_DB.items():
    MNM_LEVELS[_n] = MNM_LEVELS.get(_n, MD_LEVEL) * _db(_d)
for _n, _d in HEADROOM_DB.items():
    MNM_LEVELS[_n] = MNM_LEVELS.get(_n, MD_LEVEL) * _db(_d)
# v0.26: the DSP's room for the Monomachine voices. They never go quiet (as on the
# Monomachine, a voice plays until the next note), and one costs as much as two to ten of
# the Machinedrum's, so each block they are rendered in track order while their cost (the
# instructions a DN2 block takes, measured in the model at the most each can take,
# test_perc_live) fits MNM_BUDGET; a track past it plays silence that block. About half of
# what the SHARC has free beside the stock engines (docs/research/sharc/sharc-load.md: ~250,000 cycles).
MNM_COST = {"SOPHIE": 34_000,   # SOPHIE: 29,979 measured (test_perc_live, the trig block)
            "PLAITS": 60_000,   # PLAITS: the whole voice in a DN2 block (test_perc_live's harness), the heaviest
                                # engine's: STRG 58,409 (its entry block, its init clearing its DDR), PART
                                # 58,357, MDAL 47,418, ADD 32,682, FM 29,216, the others 20,295 (WS)..24,451
                                # (SD). 2026-11-09: one figure for every engine (sixteen voices at it, 960,000,
                                # stay under MNM_BUDGET, so a cost per engine would change nothing)
            "TB303": 70_000,    # TB303: 63,577 measured (WAVE square; saw 52,140), the voice in a DN2 block
            "DRONE": 36_000,    # DRONE: 17,251 + the voice ~14,700 with BEAT (two ears); ~24k without
            "DRUM": 28_600,     # DRUM (2026-11-20, stage 4): RIDE / CRASH (dsp_cost DRUM-RIDE, DRUM-CRSH) trig 13,753 + ~14,700
                                # (stage 3's 28,200: KICK worst trig 13,456; SNARE 12,271, the hats 12,748 CLOSED / 12,803
                                # OPEN, TOM 9,809, CLAP 10,157 at their dearest)
            "JUNO": 27_000,     # JUNO (2026-11-12): worst steps 11,501 (BOTH+SUB+NOIS, BOOST, its note block) + ~14,700; runner cost step: 3,991 a voice-block (defaults)
            "ANALOG2": 32_000,  # ANALOG2: 16,168 (6 copies, sync, DIOD LP24, note 127) + ~14,700; 2026-11-11 WDTH on: 21,034 (MS20 LP24, DRV) steps    # DRONE: 17,251 + the voice ~14,700 with BEAT (two ears); ~24k without
            # the Monomachine's five (28eb110's parent; back 2026-11-11)
            "SID 6581": 60_000, "DPRO-WAVE": 34_000, "DPRO-DDRW": 78_000, "DPRO-DENS": 70_000,
            "VO-6": 75_000,
            # v0.59 (upstream): FM+ (the model's steps a DN2 block: STAT ~8,100, PAR ~12,100, DYN ~8,200). Measured
            # here 2026-11-18 as test_perc_live's cost test (defaults, all up, all down, 3 random, 6 blocks): worst
            # STAT 11,911, PAR 15,741, DYN 12,007 steps; + the voice's ~14,700 still under each figure
            "FM+STAT": 30_000, "FM+PAR": 40_000, "FM+DYN": 30_000,
            # (2.0 stage 3 item 7) the genie slots: TRX-SD's unit on 58 [E, not measured on this path: dnfw.load's
            # table has TRX-SD at 8,807 a voice on PERC's; 20,000 leaves it the room of the lighter machines here]
            **{M.NAME: 20_000 for M in MDV.GENIES}}
# v0.36: no longer the limit (the owner and misterairplane: two voices at most on a Monomachine
# track). 150,000 fitted 2 SID / VO-6 / DENS and 1 DDRW whatever the DSP's real time; it came
# before the frame guard (v0.27), which measures the frame and leaves out (v0.36: steals) the
# oldest voices that do not fit. Kept as a ceiling far above what sixteen voices can reach.
MNM_BUDGET = 1_000_000
# v0.29: which Monomachine voices get the budget: the newest first (the owner, 2026-10-28:
# with the DN2's dynamic voice allocation each note lands on a new voice; the older ones,
# which never go quiet, kept the budget in slot order, so most new notes were silent --
# CZ's v0.10 bug again, docs/design/machines/cz.md). At PERC's entry every slot gets a key, its age in
# blocks (0 the block it is triggered) times 16 plus the slot, or NONE for a slot not on a
# Monomachine machine; a voice plays if the costs of the voices with smaller keys, and its
# own, fit the budget. In the Monomachine scratch's free tail (dnfw.mnm.core uses < 4 KB).
MNM_KEYS_OFF, MNM_COSTS_OFF = 0x3000, 0x3040
# v0.29: and every voice of ours (PERC, the Monomachine's, the sample machines') is rendered
# newest first: the owner's PERC test (TRX-CY, dynamic allocation) heard voices 1-8 and
# then silence -- the ringing older voices took the frame in slot order and the guard
# skipped every newer one. ORDER: the slots by key, the newest first (the ones not ours
# last); PERC's loop and the sample machines' loop walk it (their own index words).
ORDER_OFF, RANK_U, RANK_N, PERC_I, SMP_I = 0x3080, 0x30C0, 0x30C4, 0x30C8, 0x30CC
# v0.29: a Monomachine voice rests once its sound has died away after the AMP envelope (the
# owner: two Monomachine tracks sounding, a third stayed silent -- the budget held by voices
# whose notes had ended long before). At PERC's entry a type-5 track's buffer still holds
# its last block as the chain left it, after AMP (measured in the runner); QUIET_BLOCKS
# blocks under QUIET_LEVEL there, no note, and the voice rests: no cost, silent, until its
# next note. QUIET counts each slot's blocks at RESTS_OFF.
# 2026-12-19 (the User's DN2: a held note died when its track was silent for 43 ms: VOL at 0, an LFO on it): a quiet
# track is not a finished note. A quiet block counts only when the note is over (_over): MNM_OVER when stock's AMP
# envelope of the slot has closed, or when a drum's own sound has ended; 1 when another voice's own sound is under the
# level (it may come back: a knob, an LFO): 1.37 s. Else the track is only turned down: the count starts again
# (docs/design/dsp-load/rest-rule.md).
RESTS_OFF = 0x3100
# v0.36: the frame guard's strikes against each slot since its note: a voice left out a second
# time in one note is stolen (rests until its next note); once is a one-block gap (a note's
# first blocks cost the most: DDRW's chord lost three of its four voices to the attack alone)
STRIKES_OFF = 0x3140
# 2026-11-09 (the User: PLAITS silent sequenced with voice rotation, CPU; choice B): a machine's
# fixed start bound, the guard's expectation for a note's first blocks (dnfw.perc.guard
# START_BLOCKS) in place of the slot's stored cost; per slot at BOUNDS_OFF each block (mnm_ages),
# 0 for a slot not on such a machine (the guard decides as before). PLAITS only: its MNM_COST.
BOUNDS_OFF = 0x3180
SLOT_N = 0x31C0                            # 2026-11-10 (poly16): mnm_ages' loop over the slots, its counter
# 2026-11-12 (opt-host): each slot's budget sum, the costs of the slots with smaller keys and its own (mnm_ages, in a
# block with a Monomachine slot), so a voice's budget reads one word, not sixteen keys and their costs. In the L2
# scratch below the keys: nothing has used 0..0x3000 since the render scratch went to L1 (v0.43)
CUM_OFF = 0x2FC0
assert CUM_OFF + 4 * 16 <= MNM_KEYS_OFF
# 2026-11-12 (velocity, the User: "like Sophie, and our other synths too"): each slot's attenuation 1 - vel/127,
# latched at its trig (vel_latch), applied at the output guard; 0 (full level) until a velocity arrives. After
# ANALOG 2's mix tables (dnfw.engines.analog2.analog2.TABLES_OFF, 106 words)
VEL_OFF = 0x3400
# 2026-11-20 (DRUM's hats, the User: "CLOSED chokes OPEN on its track"): each track's choke word, one added by every
# CLOSED hit on the track (dnfw.engines.drum.hats); an OPEN voice of the track keeps the word's value at its hit and
# falls in 3 ms when it moves. 16 words in the free +0x33A8..+0x3400, after ANALOG 2's mix tables, before VEL_OFF
CHOKE_OFF = 0x33C0
assert CHOKE_OFF + 4 * 16 <= VEL_OFF
# 2026-11-20 (the User: a CLOSED and an OPEN hit on one track in one block -> the OPEN is ALWAYS choked, whatever the
# slots' render order): PERC's block clock, one added at PERC's entry every block (DRUM built; mnm_ages' first act),
# zero at load. A CLOSED hit writes it into its track's choke word (CHOKE_OFF: the block of the track's last CLOSED
# hit); an OPEN hit keeps the word and the clock (dnfw.engines.drum.hats). In the free word under CHOKE_OFF (ANALOG 2's
# tables end at +0x33A8)
CLOCK_OFF = 0x33BC
assert CLOCK_OFF + 4 <= CHOKE_OFF
# 2026-12-04 (drum-idle): each slot's machine type last block (type_moved), 16 words in the free gap after the frame
# guard's words (perc.fresh, to +0x3324) and before CLOCK_OFF
TYPES_OFF = 0x3340
assert TYPES_OFF + 4 * 16 <= CLOCK_OFF
# 2026-11-10 (poly16, the User: 16 PLAITS voices on every engine): 30,000, not MNM_COST's 60,000: a
# note's start costs about a steady block now (the heaviest engine's ~25,000 on the memory clock),
# and sixteen notes started together must fit the frame at it (16 x 60,000 cannot: only six
# started a block and the rest were refused). A fresh voice's start (its reset) is FRESH-handled.
# 2026-12-06 (vo6poly, the User's DN2: VO-6 at VOICES 4 played ONE voice of three or four held keys, the other held slots
# never rendered): the guard expected every Monomachine voice but PLAITS' at max(1.5 x its last cost, FLOOR 60,000), so at
# the project's idle D 0.84 the second VO-6 voice (14,500 cycles in the model, ~30,000 on the unit) was refused and stolen
# for want of a 60,000 room that no voice of ours needs: the Monomachine machines' steady blocks cost 8,000 .. 21,000
# (dnfw.load's table), the range PLAITS' fix (poly16) took the same bound for. Every Monomachine-style machine now takes
# PLAITS' guard path (the slot's bound is nonzero): a measured voice is expected at 1.25 x its cost (at least
# PLAITS_FLOOR), a start at the bound = min(MNM_START_BOUND, the machine's MNM_COST) (mnm_ages: the cost it just
# stored; MONOMACHINE's own engine's). PERC and the sample machines keep bound 0: the guard decides as before.
MNM_START_BOUND = 30_000
assert MNM_START_BOUND <= MNM_COST["PLAITS"]
# 2026-11-12 (opt-host): mnm_ages' type tests, a bit a type: ours (PERC, the Monomachine machines, the sample
# machines), and the Monomachine machines
from ..sampler import machines as _smx_types   # noqa: E402
OURS_TYPES = (*VOICE_TYPES, MACHINE_TYPE, *_smx_types.TYPES)
# 2026-11-18 (the User: ours on 50..55): a type under 32 by its bit in the masks, ours above by one range,
# OURS_RANGE, every type of which is a Monomachine-style machine (ours, MNM, PERC's voice)
OURS_HIGH = sorted(t for t in set(OURS_TYPES) if t >= 32)
OURS_RANGE = (OURS_HIGH[0], OURS_HIGH[-1]) if OURS_HIGH else (32, 31)
assert OURS_HIGH == list(range(OURS_RANGE[0], OURS_RANGE[1] + 1)) and set(OURS_HIGH) <= set(VOICE_TYPES), \
    "the types of ours from 32 up: one run, all Monomachine-style"
assert all(t >= 0 for t in OURS_TYPES)
OURS_MASK = sum(1 << t for t in set(OURS_TYPES) if t < 32)
MNM_MASK = sum(1 << t for t in VOICE_TYPES if t < 32)
SMP_RUN = (_smx_types.FIRST_TYPE, _smx_types.FIRST_TYPE + 5)   # 2026-12-22 (_over): the sample machines ONESHOT .. SLICE,
SMP_APART = tuple(sorted(set(_smx_types.TYPES) - set(range(SMP_RUN[0], SMP_RUN[1] + 1))))   # and FLEX apart
assert set(range(SMP_RUN[0], SMP_RUN[1] + 1)) <= set(_smx_types.TYPES)
VOICE_MASK = MNM_MASK | 1 << MACHINE_TYPE      # PERC's loop: the slots its voice plays (under 32; OURS_RANGE too)


def in_ours_range(p: Prog, t: int, then) -> None:
    """THEN() when Rt (a type of 32 or more) is in OURS_RANGE. Clobbers R12, R13"""
    lo, hi = OURS_RANGE
    if lo > hi:
        return
    p.iconst(12, lo)
    p.iop(13, t, "-", 12)
    p.iconst(12, hi - lo)
    p.if_(13, "LE", 12, lambda: p.ifz(13, "GE", then), kind="i")
# v0.91 (a tester's report, QA's items 3 and 4): the third strike, not the second, and only within
# FORGIVE blocks run in a row (perc.guard); each block left out fades from the voice's last sample
STEAL_STRIKES = 3
# perc.guard's LASTS, AT (+0x40), RUN (+0x80): 0xC0 bytes in the scratch's free head (0..0x2FC0; upstream put
# them at 0x3180, where our BOUNDS_OFF and SLOT_N are)
LASTS_OFF = 0x2F00
assert LASTS_OFF + 0xC0 <= CUM_OFF
# upstream v0.99 (audit F3/F19): each slot's machine key and the most it has cost with it (perc.guard.around's
# GKEYS, GPEAKS), and this slot's key now. Upstream has them at 0x3240..0x32C4, inside our frame guard's words
# (perc.fresh, 0x3200..0x3324): here in the free head under LASTS, past FDN8's diffuser allotment (..0x2550)
GKEYS_OFF, GPEAKS_OFF, GKEY_NOW_OFF = 0x2E00, 0x2E40, 0x2E80
assert GKEY_NOW_OFF + 4 <= LASTS_OFF
# upstream v1.02/v1.03 (audit F21, F24): this block's trigger word | the notes owed (TRIG_EFF), the notes left out on
# their strike block (OWED, bit 16 + t), owed to the next, and each slot's owed note's age (OWED_AGES, 16 words).
# Upstream has them at 0x32D0, 0x32D4, 0x32E0..0x3320, inside our frame guard's words (perc.fresh): here in the free
# head between GKEY_NOW and LASTS
TRIG_EFF_OFF, OWED_OFF, OWED_AGES_OFF = 0x2E90, 0x2E94, 0x2EA0
assert GKEY_NOW_OFF + 4 <= TRIG_EFF_OFF and OWED_AGES_OFF + 4 * 16 <= LASTS_OFF
# upstream v1.06 (audit F31, trial B): each slot's own record of what its machine costs (perc.guard's GRECS, read through
# GKEYS[t]'s pointer at guard.RECS_OFF). Upstream has them at 0x3340..0x3380 (KEYS + 0x100), our TYPES_OFF: here the
# 16 words under GKEYS, in the free head past FDN8's (..0x2000)
GRECS_OFF = 0x2DC0
assert GRECS_OFF + 4 * 16 <= GKEYS_OFF
# upstream v1.11 (audit trial AA, F51): each slot's owed note's machine (owed_key, 16 words), read only under its OWED bit.
# Upstream has them at 0x3380, where ANALOG 2's mix tables are (to 0x33A8): here the 16 words under GRECS
OWED_KEYS_OFF = 0x2D80
assert OWED_KEYS_OFF + 4 * 16 <= GRECS_OFF
MNM_QUIET_LEVEL = 2.0 ** -16                # -96 dB: an AMP envelope's tail and a filter's are under it
MNM_QUIET_BLOCKS = 64                      # 43 ms: the blocks from a note's end to its voice's rest
MNM_OVER = 32                              # what such a block counts; a block of a voice silent under an open envelope: 1
MNM_REST_AT = MNM_QUIET_BLOCKS * MNM_OVER  # a slot's count (RESTS_OFF) at its rest, where it stops
AMP_LEVEL, AMP_STRIDE = 0x2547C8, 0x2C     # stock's AMP envelope's level of each voice slot, negated (0 .. -1.0), before
                                           # VOL; every machine type has it, AMP OFF's drums too (waverider.ampsw)
MNM_SCRATCH = 0x200A4000                   # dsp.MNM_SCRATCH_L2 (v0.32: L2; test_waverider_dsp holds them equal)
# 2026-12-19 (audit pass 19): the voice order's words (KEYS, COSTS, ORDER, RANK_U, RANK_N, PERC_I, SMP_I: 0xd0 bytes)
# in L1, in the zero-loaded room after the shared tail's code (dsp.ORD_DM), not the Monomachine scratch in L2: about
# 450 L2 accesses a block on every kit (mnm_ages' sort reads all 16 keys for each slot). ORD_L1 = False: back in L2
# This line (the merge of upstream v1.13, 2026-12-21): ORD_L1 off. Its mnm_ages and budget were rewritten in 2026-11
# (poly16, opt-host: 48 key reads a block, not 256; the CUM sums at CUM_OFF and the RESTS read by offset from the keys
# and costs, the per-slot words through I5 at the scratch + 4 u), so KEYS .. SMP_I cannot leave the L2 scratch alone;
# 0x2e0600 is PERC's exp2 table here. The words stay at MNM_SCRATCH_L2 as before; a port is open for the User.
ORD_L1 = False
ORD_DM = 0x2E0600                          # upstream's dsp.ORD_DM (unused here while ORD_L1 is off)
ORD_FIRST, ORD_END = MNM_KEYS_OFF, SMP_I + 4


def ordw(L, off: int) -> int:
    """the address of the voice order's word at Monomachine-scratch offset OFF (MNM_KEYS_OFF..SMP_I)"""
    assert ORD_FIRST <= off < ORD_END
    return ORD_DM + off - ORD_FIRST if ORD_L1 else L.md.mnm.scratch + off


ORDER = (ORD_DM + ORDER_OFF - ORD_FIRST) if ORD_L1 else MNM_SCRATCH + ORDER_OFF
SMP_I_ADDR = (ORD_DM + SMP_I - ORD_FIRST) if ORD_L1 else MNM_SCRATCH + SMP_I
MNM_AGE_TOP = (1 << 26) - 1
MNM_NONE = 0x7FFFFFF0
SEED = 0x2545F491
OFF_LEVEL = 0.0002


def t146(p: Prog, d: int, t: int) -> None:
    """Rd = 146 Rt. Clobbers R12, R13."""
    p.lsh(12, t, 7)
    p.lsh(13, t, 4)
    p.iop(12, 12, "+", 13)
    p.lsh(13, t, 1)
    p.iop(d, 12, "+", 13)


# v0.96 (Q-D-5): SETTINGS > SYSTEM > MASTER TUNE reaches the DSP as the frame's word at 2648 (track 0's entry
# of the a3@(2648) array), in tenths of a hertz: 440.0 = 4400 (measured in the ColdFire emulator: 439.9 = 4399,
# 439.7 = 4397; stock's unpack turns it into a float 440.0 in every track record). 0, as in the runner's frames,
# leaves the pitch alone.
MASTER_TUNE_WORD = M.FRAME + 2648        # its low half (the offset is a multiple of 4)
MASTER_TUNE_REF = 4400
MASTER_TUNE_RANGE = (3800, 5000)         # clamped to 380..500 Hz (+-2.6 semitones): the series below stays exact
_LN_TERMS = 12


def master_tune_semitones(w: int) -> float:
    """The offset MASTER_TUNE adds, in semitones (the model's reference for the gate step)"""
    if not w:
        return 0.0
    w = max(MASTER_TUNE_RANGE[0], min(MASTER_TUNE_RANGE[1], w))
    return 12.0 * math.log2(w / MASTER_TUNE_REF)


def master_tune(p: Prog, d: int) -> None:
    """Fd += 12 log2(w / 4400), w the master tune word (nothing when it is 0). ln(1 + x), x = (w - 4400)/4400 in
    [-0.137, 0.137], by its series to x^12 (the next term is under 1e-11). Clobbers R10..R13."""
    p.ld(10, MASTER_TUNE_WORD)
    p.iconst(12, 0xFFFF)
    p.iop(10, 10, "AND", 12)

    def apply():
        p.iconst(12, MASTER_TUNE_RANGE[0])
        p.iop(10, 10, "MAX", 12)
        p.iconst(12, MASTER_TUNE_RANGE[1])
        p.iop(10, 10, "MIN", 12)
        p.iconst(12, MASTER_TUNE_REF)
        p.iop(10, 10, "-", 12)
        p.iconst(13, 0)
        p.float_(10, 10, 13)                       # w - 4400, exact
        p.fconst(12, 1.0 / MASTER_TUNE_REF)
        p.fop(10, 10, "*", 12)                     # x
        k = _LN_TERMS
        p.fconst(11, (-1) ** (k + 1) / k)
        for k in range(_LN_TERMS - 1, 0, -1):      # Horner: s = c_k + x s
            p.fop(11, 11, "*", 10)
            p.fconst(12, (-1) ** (k + 1) / k)
            p.fop(11, 11, "+", 12)
        p.fop(11, 11, "*", 10)                     # ln(1 + x)
        p.fconst(12, 12.0 / math.log(2.0))
        p.fop(11, 11, "*", 12)
        p.fop(d, d, "+", 11)
    p.ifz(10, "NE", apply)


def half(p: Prog, d: int, off: int, k146: int) -> None:
    """Rd = the frame copy's 16-bit word at offset OFF for this slot (Rk146 = 146 t).
    Clobbers R0, R1, R12, I1."""
    p.iconst(12, M.FRAME + off)
    p.iop(0, 12, "+", k146)
    p.iconst(12, 2)
    p.iop(1, 0, "AND", 12)
    p.iconst(12, -4)
    p.iop(0, 0, "AND", 12)
    p.seti(1, 0)
    p.ldi(d, 0, 1)
    p.ifz(1, "NE", lambda: p.lsh(d, d, -16))
    p.iconst(12, 0xFFFF)
    p.iop(d, d, "AND", 12)


# 2026-11-12 (opt-host): a voice's frame records read through two pointers set once a voice (frame_regs), not
# by half()'s address arithmetic each record: the same 16-bit halves, the same bytes. FRAME_BIAS (words) puts the
# records' offsets (frame_offset: 168 + 2 slot, slots 25..47) in -32..31: 4-byte loads that ride on computes
FRAME_BIAS = 52
assert M.FRAME % 4 == 0


def frame_regs(p: Prog) -> None:
    """For frame_byte, the slot in R9 and 146 t in R10: I1 = the slot's frame halves' word-aligned base (FRAME +
    146 t, less 2 for an odd slot), I0 = that + 4 for an odd slot (both + 4 FRAME_BIAS, biased); R13, R14 the
    shifts that bring a record's high byte down for a record at an offset = 0, = 2 (mod 4): a half at an address
    = 2 (mod 4) is a word's upper one (half()); R11 = 0xFF, R15 = 0. Clobbers R0, R1, R12."""
    p.iconst(12, M.FRAME + 4 * FRAME_BIAS)
    p.iop(0, 12, "+", 10)
    p.iconst(12, -4)
    p.iop(0, 0, "AND", 12)
    p.seti(1, 0, "the slot's frame words (+ FRAME_BIAS)", bias=FRAME_BIAS)
    p.iconst(12, 1)
    p.iop(1, 9, "AND", 12)                    # t & 1
    p.lsh(12, 1, 2)
    p.iop(0, 12, "+", 0)
    p.seti(0, 0, "the same, a word on for an odd slot", bias=FRAME_BIAS)
    p.lsh(12, 1, 4)                           # 16 (t & 1)
    p.iconst(13, -8)
    p.iop(13, 13, "-", 12)                    # offset = 0 (mod 4): even slot the lower half (-8), odd the upper (-24)
    p.iconst(14, -24)
    p.iop(14, 12, "+", 14)                    # = 2: even slot the upper half (-24), odd the lower (-8)
    p.iconst(11, 0xFF)
    p.iconst(15, 0)


def frame_byte(p: Prog, d: int, slot: int) -> None:
    """Rd = frame record SLOT's high byte for this slot (half() >> 8), after frame_regs (whose registers it
    keeps)."""
    off = M.frame_offset(slot)
    if off & 2:
        p.ldi(d, (off - 2) // 4, 0)
    else:
        p.ldi(d, off // 4, 1)
    MDK._shift_r(p, d, d, 14 if off & 2 else 13)
    p.iop(d, d, "AND", 11)


def raw_type(p: Prog, d: int) -> None:
    """Rd = this slot's machine type as the ColdFire sent it: the frame's header word at
    148 + 2 t (v0.13). The record's copy (+0x1b4) is the lookup's answer, which is 5 for
    PERC and for every sample machine (types 8..12 borrow PERC's engine slot, the one
    path through the stock code the runner and the instrument have proven), so the frame
    word tells them apart. Needs C['t'] in R9; clobbers R0, R1, R10, R12, I1."""
    p.iop(10, 9, "+", 9)
    half(p, d, 148, 10)


def mono_engine(p: Prog, d: int, s: int, k146: int) -> None:
    """2026-11-11: Rd = MONOMACHINE's engine 0..n-1 (ENGN, page 1 H) for the slot whose 146 t is in Rk146, the choice
    the page shows (MONO_THRESHOLDS). Rs the record's value (word >> 8). Clobbers R0, R1, R12, I1."""
    _rid, slot, _lo, _top = MONO_ENGN_REC
    half(p, s, M.frame_offset(slot), k146)
    p.lsh(s, s, -8)
    p.iconst(d, 0)
    for v in MONO_THRESHOLDS:
        p.iconst(12, v)
        p.if_(s, "GE", 12, lambda: (p.iconst(12, 1), p.iop(d, 12, "+", d)), kind="i")


def _rest_clear(p: Prog, L: M.Layout) -> None:
    """2026-11-15 (B, main; the User: VO-6 retriggers as the Monomachine): a note on a slot that was resting (RESTS at
    MNM_REST_AT: its sound died away after the DN2's AMP) whose machine lists REST_CLEAR (VO-6: its AMP
    level) starts those state words at 0, as a Monomachine voice's level after its release, before its trig reads
    them. The machine is the one the voice still plays (its 'mach' word, MDV.N + its NAMES index, as mono_cost reads
    it): a note that changes machine runs its init anyway. In mnm_ages' slot pass: I0 the slot, I5 its scratch words.
    Clobbers R0, R12, R13, I1. (Known limit: a note during the DN2 AMP's audible release, before the rest, finds the
    level full: the full pre-delay where the Monomachine's would be shorter.)"""
    from ..mnm import machines as MNM
    clears = [(MDV.N + k, mod) for k, mod in enumerate(MNM.MODULES) if hasattr(mod, "REST_CLEAR")]
    if not clears:
        return
    p.ldi(0, RESTS_OFF // 4, 5)
    p.iconst(12, MNM_REST_AT)

    def rested():
        p.geti(13, 0)
        p.lsh(13, 13, 10)                      # the slot's Machinedrum words (the voice's: L.md.state + u << 10)
        p.iconst(12, L.md.state)
        p.iop(13, 12, "+", 13)
        p.seti(1, 13)
        p.ldi(0, MDK.VW["mach"], 1)
        for mach, mod in clears:
            def clear(mod=mod):
                p.iconst(13, 0)
                for name in mod.REST_CLEAR:
                    p.sti(MDK.S0 + mod.S[name], 1, 13)
            p.iconst(12, mach)
            p.if_(0, "EQ", 12, clear, kind="i")
    p.if_(0, "GE", 12, rested, kind="i")


def frame_guard(p: Prog) -> None:
    """2026-11-26 (t9): the frame guard (dnfw.perc.fresh): our slots' note-on bits cleared from a frame copy whose
    header equals the last block's (the ColdFire's SPI frame not renewed), once a block, before any reader"""
    from . import fresh as FRESH
    FRESH.guard(p, OURS_MASK, OURS_RANGE)


def para_prepass(p: Prog, L: M.Layout) -> None:
    """2026-11-15: ANALOG 2's PARA (dnfw.engines.analog2.para): the held slots, the chords and each slot's role, after
    mnm_ages (its ORDER). Clobbers R0-R15, I0-I2."""
    PARA.prepass(p, TRIG_WORD, PARA.types(), L.md.mnm.scratch + ORDER_OFF, L.md.mnm.scratch + MNM_KEYS_OFF,
                 rests=(L.md.mnm.scratch + RESTS_OFF, MNM_REST_AT))   # 2026-11-18: a resting leader's shadows go


def type_moved(p: Prog, L: M.Layout) -> None:
    """2026-12-04 (drum-idle, the User's DN2: a track moved from FM TONE to DRUM or SOPHIE with AMP OFF played a steady
    tone with no note). A voice of ours plays the machine of its last note until its next note (md.voice.advance: the
    machine changes only with a note), so a slot whose machine type changed with no note went on rendering its old
    voice under the new machine; stock's AMP (no note: closed) hid it, AMP OFF (dnfw.waverider.ampsw) let it through.
    Now a slot whose type (Rt 2, the frame's) differs from last block's (TYPES_OFF) with no note this block (R3 bit 0)
    rests its voice until its next note (VW quiet = QUIET_BLOCKS: md.voice.advance renders silence; a trig sets it 0),
    on the types PERC's voice plays (VOICE_MASK, OURS_RANGE). Slot u in I0, I5 at the scratch + 4 u. Keeps R2, R3;
    clobbers R0, R1, R12-R14, I1."""
    p.ldi(0, TYPES_OFF // 4, 5)
    p.sti(TYPES_OFF // 4, 5, 2)

    def no_note():
        p.iconst(14, 0)
        p.iconst(12, 32)

        def small():
            p.iconst(13, 1)
            MDK._shift_r(p, 13, 13, 2)
            p.iconst(12, VOICE_MASK)
            p.iop(14, 13, "AND", 12)

        def rest():
            p.geti(1, 0)
            p.lsh(12, 1, 10)
            p.iconst(13, L.md.state + 4 * MDK.VW["quiet"])
            p.iop(12, 13, "+", 12)
            p.seti(1, 12)
            p.iconst(13, MDV.QUIET_BLOCKS)
            p.sti(0, 1, 13)
        p.if_(2, "GE", 12, lambda: in_ours_range(p, 2, lambda: p.iconst(14, 1)), small, kind="i")
        p.ifz(14, "NE", rest)

    def moved():
        p.iconst(12, 1)
        p.iop(12, 3, "AND", 12)                # a note this block: it changes the machine itself
        p.ifz(12, "EQ", no_note)
    p.if_(0, "NE", 2, moved, kind="i")


def owed_key(p: Prog) -> None:
    """audit trial AA (F51): R8 = this slot's machine, as an owed note keeps it: the frame's type word << 8, and for PERC
    its TYPE as well (TRX-BD and TRX-SD are two machines; each Monomachine and sample machine has a type word of its own).
    A note left out on its strike block is owed with its key (perc.guard.around's OWED_KEYS); PERC's entry drops it if
    the track's key differs on the next block, so a note owed on one machine is never struck on the next. The PERC
    half is the high byte of GKEY_NOW's. Needs C['t'] in R9 (kept); clobbers R0, R1, R4, R10, R12, R13, I1."""
    raw_type(p, 4)
    p.lsh(8, 4, 8)
    p.iconst(12, MACHINE_TYPE)

    def perc():
        t146(p, 10, 9)
        half(p, 4, M.frame_offset(M.TYPE_REC[1]), 10)
        p.lsh(4, 4, -8)
        p.iop(8, 8, "+", 4)
    p.if_(4, "EQ", 12, perc, kind="i")


def drop_changed_owed(p: Prog, L: M.Layout) -> None:
    """audit trial AA (F51): before TRIG_EFF is built, each owed note whose track's machine is no longer the one it was
    owed on (owed_key against OWED_KEYS[t]) is dropped from OWED, as a note left out was before v1.02. Run only on a
    block that has an owed note. Clobbers R0, R1, R4, R8 to R13, I1, I4; PERC_I (the slot loop sets it after)."""
    owed = L.md.mnm.scratch + OWED_OFF

    def one():
        p.ld(9, ordw(L, PERC_I))
        p.dec(9)                               # t: 15 down to 0
        p.iconst(10, 1 << 16)
        _shift_by(p, 10, 9)
        p.ld(11, owed)
        p.iop(11, 11, "AND", 10)

        def check():
            p.call("owed_key", lambda: owed_key(p))
            p.lsh(11, 9, 2)
            p.iconst(12, L.md.mnm.scratch + OWED_KEYS_OFF)
            p.iop(11, 12, "+", 11)
            p.seti(4, 11)
            p.ldi(11, 0, 4, "the machine it was owed on")

            def drop():
                p.iconst(10, 1 << 16)
                _shift_by(p, 10, 9)
                p.ld(11, owed)
                p.iop(11, 11, "-", 10)         # the bit is set: take it away
                p.st(owed, 11)
            p.if_(8, "NE", 11, drop, kind="i")
        p.ifz(11, "NE", check)
    p.loop(ordw(L, PERC_I), 16, one)


def trig_eff(p: Prog, L: M.Layout) -> None:
    """upstream v1.02 (audit F21): this block's triggers and the notes owed from voices left out on their strike
    block (TRIG_EFF = the frame's trigger word | OWED), then OWED cleared. Upstream builds it in program() before
    mnm_ages; here it is mnm_ages' first act, so every model of PERC's entry that runs mnm_ages (the runner's,
    dsp_cost's, the tests') builds it too, once a block. Upstream v1.11 (audit trial AA, F51): first a note owed on a
    machine its track has left is dropped, only on a block with an owed note. Clobbers R0, R1; then also R4, R8 to R13, I1,
    I4, PERC_I (nothing is in them yet at mnm_ages' start)."""
    p.ld(1, L.md.mnm.scratch + OWED_OFF)
    p.ifz(1, "NE", lambda: drop_changed_owed(p, L))
    p.ld(0, TRIG_WORD)
    p.ld(1, L.md.mnm.scratch + OWED_OFF)
    p.iop(0, 0, "OR", 1)
    p.st(L.md.mnm.scratch + TRIG_EFF_OFF, 0)
    p.iconst(1, 0)
    p.st(L.md.mnm.scratch + OWED_OFF, 1)


def _over(p: Prog, L: M.Layout) -> None:
    """2026-12-19: R14 = what a quiet block of slot u (I0) counts towards its voice's rest: MNM_OVER with stock's AMP
    envelope closed, or a drum whose own sound has ended; 1 for another voice silent itself; 0: the track is only turned
    down. In mnm_ages' slot pass: the slot's machine type in R2, MNM_QUIET_LEVEL in F12. Clobbers R7, R11..R14, I1."""
    from ..waverider.ampsw import drum_types
    p.geti(13, 0)
    p.lsh(14, 13, 5)                           # AMP_STRIDE u: 32 u + 8 u + 4 u
    p.lsh(11, 13, 3)
    p.iop(14, 14, "+", 11)
    p.lsh(11, 13, 2)
    p.iop(14, 14, "+", 11)
    assert AMP_STRIDE == 32 + 8 + 4
    p.iconst(11, AMP_LEVEL)
    p.iop(14, 14, "+", 11)
    p.seti(1, 14)
    p.ldi(7, 0, 1)                             # the negated level
    p.fop(7, 7, "+", 12)
    p.iconst(14, MNM_OVER)
    p.fconst(11, 0.0)

    def is_open():
        p.lsh(11, 13, 10)
        p.iconst(13, L.md.state + 4 * MDK.VW["peak"])
        p.iop(11, 13, "+", 11)
        p.seti(1, 11)
        p.ldi(7, 0, 1)                         # the voice's own last block (md.voice)
        p.iconst(14, 0)

        def ended():
            p.iconst(14, 1)
            for typ in drum_types():
                p.iconst(12, typ)
                p.if_(2, "EQ", 12, lambda: p.iconst(14, MNM_OVER), kind="i")
        p.if_(7, "LT", 12, ended)
        # 2026-12-22 (sample voices end at rest, sampler.program.rest_end): a sample machine's slot has no md.voice
        # peak (the word is another machine's, or 0): under an open envelope its track is only turned down (0), so a
        # held loop at VOL 0 plays on; its note ends when the envelope closes, as stock's
        lo, hi = SMP_RUN
        p.iconst(12, lo)
        p.iop(13, 2, "-", 12)
        p.iconst(12, hi - lo)
        p.if_(13, "LE", 12, lambda: p.ifz(13, "GE", lambda: p.iconst(14, 0)), kind="i")
        for typ in SMP_APART:
            p.iconst(12, typ)
            p.if_(2, "EQ", 12, lambda: p.iconst(14, 0), kind="i")
    p.if_(7, "LE", 11, is_open)


def mnm_ages(p: Prog, L: M.Layout) -> None:
    """v0.29: every slot's key and Monomachine cost for this block (MNM_KEYS_OFF), and the
    slots in key order (ORDER_OFF), and (2026-11-12) the budget sums (CUM_OFF). Clobbers R0-R15, I0-I2."""
    from ..mnm import machines as MNM
    keys = L.md.mnm.scratch + MNM_KEYS_OFF
    costs = L.md.mnm.scratch + MNM_COSTS_OFF
    if "DRUM" in _mnm_types.NAMES:             # 2026-11-20: the block clock (CLOCK_OFF), for DRUM's choke; here, so
        p.ld(0, L.md.mnm.scratch + CLOCK_OFF)  # every model of PERC's entry (the runner's, dsp_cost's) counts it too
        p.iconst(12, 1)
        p.iop(0, 12, "+", 0)
        p.st(L.md.mnm.scratch + CLOCK_OFF, 0)
    trig_eff(p, L)
    p.ld(3, L.md.mnm.scratch + TRIG_EFF_OFF)   # upstream v1.02 (audit F21): the frame's triggers and the notes owed
    p.lsh(3, 3, -16)                           # the slots' note triggers (bit 0: this slot's, shifted on)
    # 2026-11-10 (poly16): one pass of a loop a slot (until then the 16 slots unrolled: about 1,900
    # instructions, 10 KB of the DSP upload); the same operations in the same order, slot u in the
    # word U_WORD, I5 at the scratch + 4 u (the per-slot words), R3 the triggers shifted to it
    # 2026-11-12 (opt-host): slot u in I0 (it was the L2 word U_WORD, read four times a slot), the count in R15
    # (it was the L2 word SLOT_N); both words left after the loop as it left them (16, 0)
    U_WORD = L.md.mnm.scratch + RANK_U         # (free until the ordering below starts it at 0)
    p.iconst(0, 0)
    p.seti(0, 0)
    p.seti(2, 0)
    p.iconst(0, L.md.mnm.scratch)
    p.seti(5, 0)

    def slot():
        p.geti(10, 0)
        p.iop(10, 10, "+", 10)                 # 2 u
        half(p, 2, 148, 10)                    # the slot's machine type, as raw_type
        type_moved(p, L)
        p.iconst(4, 0)
        p.iconst(14, 0)                        # R14: ours (PERC, Monomachine, a sample machine): nonzero
        # 2026-11-12 (opt-host): which types are ours, and Monomachine machines, by one bit each of two masks
        # (a type under 32), the costs' compares only for a Monomachine machine: the same R4 and R14 (as a
        # flag) as the compare for each type
        p.iconst(12, 32)

        def small():                           # (its 1 << type: a count under 32)
            p.iconst(13, 1)
            MDK._shift_r(p, 13, 13, 2)
            p.iconst(12, OURS_MASK)
            p.iop(14, 13, "AND", 12)
            p.iconst(12, MNM_MASK)
            p.iop(12, 13, "AND", 12)

        def big():                             # 2026-11-18: 32 and up: ours (OURS_RANGE, each a Monomachine-style
            in_ours_range(p, 2, lambda: p.iconst(14, 1))   # machine) or not; R12 the same flag as R14
            p.ipass(12, 14)

        def mnm_cost():
            p.iconst(12, 1)
            p.seti(2, 12)                      # I2: a Monomachine slot this block (for the budget sums)
            for typ, k in VOICE_TYPES.items():
                p.iconst(12, typ)
                p.if_(2, "EQ", 12, lambda c=MNM_COST[mnm_name(k)]: p.iconst(4, c), kind="i")
        # 2026-11-18: 32 and up as the then-branch, so a type under 32 takes the same instructions as before
        # (COMP, the jump, the masks); both leave R14 (ours) and R12 (a Monomachine machine) for the cost
        p.if_(2, "GE", 12, big, small, kind="i")
        p.ifz(12, "NE", mnm_cost)
        if MONO_THRESHOLDS:                    # 2026-11-11: MONOMACHINE's cost is its engine's

            def mono_cost():
                p.geti(8, 0)
                t146(p, 11, 8)
                mono_engine(p, 6, 7, 11)
                for e, name in enumerate(MNM.MONO_ENGINES[1:], start=1):
                    p.iconst(12, e)
                    p.if_(6, "EQ", 12, lambda c=MNM_COST[name]: p.iconst(4, c), kind="i")
                # ... or the engine the voice still plays (ENGN turned, no note yet), whichever costs more
                p.geti(8, 0)
                p.lsh(12, 8, 10)
                p.iconst(11, L.md.state + 4 * MDK.VW["mach"])
                p.iop(12, 11, "+", 12)
                p.seti(1, 12)
                p.ldi(6, 0, 1)
                for e, name in enumerate(MNM.MONO_ENGINES):
                    def more(c=MNM_COST[name]):
                        p.iconst(12, c)
                        p.if_(4, "LT", 12, lambda: p.iconst(4, c), kind="i")
                    p.iconst(12, MDV.N + MNM.MONO_FIRST + e)
                    p.if_(6, "EQ", 12, more, kind="i")
            p.iconst(12, MNM.MONO_TYPE)
            p.if_(2, "EQ", 12, mono_cost, kind="i")
        p.sti(MNM_COSTS_OFF // 4, 5, 4)
        # 2026-11-09 (PLAITS), 2026-12-06 (every Monomachine machine): the slot's start bound, MIN(its cost, the bound);
        # R4 holds the cost just stored (0 for a slot that is not a Monomachine machine: its bound 0)
        p.iconst(12, MNM_START_BOUND)
        p.iop(4, 4, "MIN", 12)
        p.sti(BOUNDS_OFF // 4, 5, 4)

        def mnm():
            p.iconst(12, 1)
            p.iop(12, 3, "AND", 12)

            def struck():
                _rest_clear(p, L)
                p.iconst(0, 0)
                p.sti(RESTS_OFF // 4, 5, 0)
                p.sti(STRIKES_OFF // 4, 5, 0)  # v0.36: a new note, no strikes

            def listen():                      # the block the chain left in its buffer
                p.geti(0, 5)
                p.iconst(12, BUFFERS - L.md.mnm.scratch)
                p.iop(0, 12, "+", 0)           # BUFFERS + 4 u
                p.seti(4, 0)
                p.ldi(0, 0, 4)
                p.seti(1, 0)                   # (2026-11-12: I1, not I4: a load rides on a compute)
                p.fconst(7, 0.0)
                MDV.peak32(p, 1, counter=5)
                p.ldi(0, RESTS_OFF // 4, 5)
                p.fconst(12, MNM_QUIET_LEVEL)
                def loud():                    # sounding: not resting, unless stolen (v0.91: the steal's own block may be
                    p.ldi(12, STRIKES_OFF // 4, 5)     # a fade, perc.guard._fade; a voice at STEAL_STRIKES rests until its note)
                    p.iconst(13, STEAL_STRIKES)
                    p.if_(12, "LT", 13, lambda: p.iconst(0, 0), kind="i")
                p.iconst(14, 0)                # 2026-12-19: what this block counts (0: sounding, or only turned down)
                p.if_(7, "LT", 12, lambda: _over(p, L))

                def count():                   # (an idle slot's count stops at the rest: it would overflow in 12 hours)
                    p.iop(0, 14, "+", 0)
                    p.iconst(12, MNM_REST_AT)
                    p.iop(0, 0, "MIN", 12)
                p.ifz(14, "NE", count, loud)
                PARA.quiet_as_leader(p, L.md.mnm.scratch, RESTS_OFF)   # 2026-11-15: a PARA member's silence is not its sound
                p.sti(RESTS_OFF // 4, 5, 0)
            p.ifz(12, "NE", struck, listen)
            p.ldi(0, RESTS_OFF // 4, 5)
            p.iconst(12, MNM_REST_AT)
            p.if_(0, "GE", 12, lambda: (p.iconst(4, 0), p.sti(MNM_COSTS_OFF // 4, 5, 4)), kind="i")   # resting: free
            p.ldi(13, MNM_KEYS_OFF // 4, 5)
            p.lsh(13, 13, -4)                  # its age last block
            p.iconst(12, MNM_AGE_TOP)
            p.if_(13, "LT", 12, lambda: (p.iconst(12, 1), p.iop(13, 13, "+", 12)), kind="i")
            p.iconst(12, 1)
            p.iop(12, 3, "AND", 12)
            p.ifz(12, "NE", lambda: p.iconst(13, 0))    # a note this block: the newest
            p.lsh(13, 13, 4)
            p.geti(12, 0)
            p.iop(13, 13, "OR", 12)
            p.sti(MNM_KEYS_OFF // 4, 5, 13)

        def none():
            p.iconst(12, MNM_NONE)
            p.geti(5, 0)
            p.iop(5, 12, "+", 5)               # MNM_NONE | u (its low four bits are 0)
            p.sti(MNM_KEYS_OFF // 4, 5, 5)
        p.ifz(14, "NE", mnm, none)
        p.lsh(3, 3, -1)                        # the next slot's trigger to bit 0
        p.geti(12, 0)
        p.iconst(13, 1)
        p.iop(12, 12, "+", 13)
        p.seti(0, 12)
        p.geti(0, 5)
        p.iconst(12, 4)
        p.iop(0, 12, "+", 0)
        p.seti(5, 0)
    p.loop_r(15, 16, slot)
    p.iconst(0, 16)
    p.st(U_WORD, 0)
    p.iconst(0, 0)
    p.st(L.md.mnm.scratch + SLOT_N, 0)
    # the slots in key order: slot u goes to place (how many keys are smaller). 2026-11-12 (opt-host): six slots'
    # keys at a time held in R0..R5, each pass over the sixteen keys (one L2 read each) counting for all six at
    # once (a compare and a conditional add): the same places, 48 key reads a block instead of 256; ORDER
    # written place by place as before (its words the same), RANK_U left at 16 by the loop above (as the old
    # count left it), RANK_N at 0 (as its loop left it)
    order = L.md.mnm.scratch + ORDER_OFF
    p.iconst(0, 0)
    p.st(L.md.mnm.scratch + RANK_N, 0)
    counts = (8, 9, 10, 11, 13, 15)            # (integer adds take R8..R15 first; R12 is loop_r's, R14 its count)
    for lo in range(0, 16, len(counts)):
        us = list(range(lo, min(lo + len(counts), 16)))
        for j, u in enumerate(us):
            p.ld(j, keys + 4 * u)              # slot u's key in Rj
        for j in range(len(us)):
            p.iconst(counts[j], 0)
        p.iconst(7, 1)
        p.iconst(12, keys)
        p.seti(1, 12)

        def each_v(n=len(us)):
            p.ldpost(6, 1)                     # key v
            for j in range(n):
                p.comp_iop_if(6, j, "LT", counts[j], counts[j], "+", 7)
        p.loop_r(14, 16, each_v)
        p.iconst(14, order)
        for j, u in enumerate(us):
            p.lsh(12, counts[j], 2)
            p.iop(12, 14, "+", 12)
            p.seti(1, 12)
            p.iconst(7, u)
            p.sti(0, 1, 7)                     # ORDER[place] = u
    # 2026-11-12 (opt-host): the budget sums (CUM_OFF), in a block with a Monomachine slot: the costs in key order,
    # summed (the same integers budget() added up, in another order)
    p.geti(12, 2)

    def sums():
        p.iconst(8, 0)
        p.iconst(11, costs)
        p.iconst(12, order)
        p.seti(1, 12)

        def one():
            p.ldpost(9, 1)                     # the next slot in key order
            p.lsh(10, 9, 2)
            p.iop(10, 11, "+", 10)
            p.seti(0, 10)
            p.ldi(10, 0, 0)
            p.iop(8, 8, "+", 10)
            p.sti((CUM_OFF - MNM_COSTS_OFF) // 4, 0, 8)
        p.loop_r(14, 16, one)
    p.ifz(12, "NE", sums)


def order_slot(p: Prog, idx: int) -> None:
    """v0.29: C['t'] (the caller's) = ORDER[the index word IDX]; R9 = it. Clobbers R0, R12, I1."""
    p.ld(0, idx)
    p.lsh(12, 0, 2)
    p.iconst(9, ORDER)
    p.iop(12, 9, "+", 12)
    p.seti(1, 12)
    p.ldi(9, 0, 1)


def voice(p: Prog, L: M.Layout, t: int | None = None) -> None:
    """One slot's block. In run mode T is the slot (also stored at C['t']); in emit mode
    the slot is read from C['t']."""
    C = L.C
    if p.run:
        p.iconst(9, t)
        p.st(C["t"], 9)
    # v0.26: which Monomachine machine (index + 1), 0 for PERC, from the frame's type word
    p.ld(9, C["t"], "t")
    raw_type(p, 2)
    p.iconst(0, 0)
    for typ, k in VOICE_TYPES.items():
        p.iconst(12, typ)
        p.if_(2, "EQ", 12, lambda k=k: p.iconst(0, k + 1), kind="i")
    p.st(C["mnm"], 0)
    if MONO_THRESHOLDS:
        # 2026-11-11: MONOMACHINE: its engine (ENGN, page 1 H) picks the engine's voice, as PERC's TYPE picks a
        # Machinedrum machine: everything after (its level, cost, voice, a new note's init) is that engine's own
        def mono():
            p.ld(9, C["t"])
            t146(p, 10, 9)
            mono_engine(p, 6, 7, 10)
            p.ld(0, C["mnm"])
            p.ipass(12, 6)
            p.iop(0, 12, "+", 0)
            p.st(C["mnm"], 0)
        p.iconst(12, _mnm_types.MONO_TYPE)
        p.if_(2, "EQ", 12, mono, kind="i")
    p.ld(9, C["t"], "t")
    p.lsh(12, 9, 7)
    p.iconst(11, L.state)
    p.iop(12, 11, "+", 12)
    p.seti(2, 12, "this slot's state")
    p.st(C["sbase"], 12)
    # the trigger (v1.02, audit F21: and a note owed from a block it was left out on)
    p.ld(0, MNM_SCRATCH + TRIG_EFF_OFF)
    p.lsh(0, 0, -16)
    p.iconst(1, 1)
    p.ld(9, C["t"])
    _shift_by(p, 1, 9)
    p.iop(0, 0, "AND", 1)
    p.st(C["trig"], 0)
    # upstream v1.07 (owner's M3: a resting PERC voice still cost about 3,400 cycles a block, measured
    # 2026-12-15): resting, not struck, started, AM off and its effects' tails ended, the voice
    # would write a block of zeros and change no state word (md_rest silences it, its effects run
    # on zeros from zero states, the output guard passes zeros). So it does only that. (Ours: PERC's
    # own machines only, C['mnm'] 0; the User took it as upstream has it, 2026-12-17, an exception
    # to "no idle skips")
    rest_fast(p, L)
    p.ld(0, C["tmp"])

    def full():
        vel_latch(p, L)
        # TYPE and the eight parameters from the frame
        p.ld(9, C["t"])
        t146(p, 10, 9)
        frame_regs(p)
        frame_byte(p, 4, M.TYPE_REC[1])
        p.iconst(12, 127)
        p.iop(4, 4, "MIN", 12)
        p.iconst(12, 0)
        p.float_(4, 4, 12)
        p.fconst(12, MDV.N / 128.0)               # 0..127 over the machines (v0.17)
        p.fop(4, 4, "*", 12)
        p.trunc(4, 4)
        p.ld(5, C["mnm"])                         # v0.26: a Monomachine machine's type picks it
        p.ifz(5, "NE", lambda: (p.iconst(12, MDV.N - 1), p.iop(4, 12, "+", 5)))
        p.st(C["type"], 4)
        def param(k, slot, lo, top, word=None):
            frame_byte(p, 4, slot)
            if lo:                                 # (+ 0 left out: the same word)
                p.iconst(12, -lo)
                p.iop(4, 12, "+", 4)
            p.iop(4, 4, "MAX", 15)                 # (R15 = 0: frame_regs)
            p.iconst(12, top)
            p.iop(4, 4, "MIN", 12)
            p.iconst(12, 0)
            p.float_(5, 4, 12)
            p.fconst(12, 1.0 / top)
            p.fop(5, 5, "*", 12)
            p.st(C[word or (f"p{k}" if k < 8 else f"q{k - 8}" if k < 15 else f"r{k - 15}")], 5)
        for k, (_rid, slot, lo, top) in enumerate(M.PARAMS):
            param(k, slot, lo, top)
        if MONO_THRESHOLDS:
            # 2026-11-11: MONOMACHINE's engine reads its eighth (TUNE) where it always did (p7), from page 2 H: page 1 H
            # is ENGN
            first = _mnm_types.MONO_FIRST + 1
            last = _mnm_types.MONO_FIRST + len(_mnm_types.MONO_ENGINES)
            p.ld(5, C["mnm"])
            p.iconst(6, 0)
            p.iconst(12, first)
            p.if_(5, "GE", 12, lambda: (p.iconst(12, last), p.if_(5, "LE", 12, lambda: p.iconst(6, 1), kind="i")),
                  kind="i")
            _rid, slot, lo, top = MONO_TUNE_REC
            p.ifz(6, "NE", lambda: param(7, slot, lo, top))

        def fx_params():                          # 2026-11-10 (poly16): only PERC's voices read them (fx)
            for k, (_rid, slot, lo, top) in enumerate(M.FX_PARAMS, start=len(M.PARAMS)):
                param(k, slot, lo, top)
            param(0, M.TYPE_REC[1], 0, 127, "q7")   # 2026-11-11: page 2's eighth, TYPE's record (ANALOG 2's WDTH)
        # 2026-11-11 (the merge, found by the runner's DRONE glide check): the page-2 words (q0..q6) feed PERC's own
        # machines AND the Monomachine machines that have a second page (DRONE's GLID/GLTY/HOLD, ANALOG2's
        # SWRM SEMI SDTN SYNC WAV2 DRFT FLT): the poly16 skip for every Monomachine machine left them 0
        from ..mnm import machines as _MNMM
        page2 = [k + 1 for k, _m in enumerate(_MNMM.MACHINES) if hasattr(_m, "PNAMES2")]
        p.ld(5, C["mnm"])
        p.iconst(6, 0)
        p.ifz(5, "EQ", lambda: p.iconst(6, 1))
        for idx in page2:
            p.iconst(12, idx)
            p.if_(5, "EQ", 12, lambda: p.iconst(6, 1), kind="i")
        p.ifz(6, "NE", fx_params)
        # 2026-11-11: page 3's words (r0, r1: ANALOG 2's GLID, GLTY), for the Monomachine machines that have one
        page3 = [k + 1 for k, _m in enumerate(_MNMM.MACHINES) if hasattr(_m, "PNAMES3")]
        if page3:
            p.ld(5, C["mnm"])
            p.iconst(6, 0)
            for idx in page3:
                p.iconst(12, idx)
                p.if_(5, "EQ", 12, lambda: p.iconst(6, 1), kind="i")
            p.ifz(6, "NE", lambda: [param(8 + 7 + k, slot, lo, top)
                                    for k, (_rid, slot, lo, top) in enumerate(M.P3_RECS[:M.P3_READ])])
        # the Machinedrum machine (v0.17, docs/design/md-mnm/md.md): its slot's words at I3
        p.ld(9, C["t"])
        p.lsh(12, 9, 10)
        p.iconst(11, L.md.state)
        p.iop(12, 11, "+", 12)
        p.st(L.md.C["mdb"], 12)
        # 2026-11-10 (shrink): I3 = the slot + I3_BIAS words, so the state words S0.. (most of
        # the slot's moves) take a 6-bit offset (4-byte instructions instead of 6)
        p.iconst(11, 4 * I3_BIAS)
        p.iop(12, 11, "+", 12)
        p.seti(3, 12, "this slot's Machinedrum words + I3_BIAS", bias=I3_BIAS)
        # the slot's buffer
        p.ld(9, C["t"])
        p.lsh(12, 9, 2)
        p.iconst(11, BUFFERS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.seti(4, 0, "the slot's buffer")
        p.st(C["buf"], 0)
        # a slot that has just become PERC starts clean, playing nothing until its first note
        M.v(p, 0, "on")

        def fresh():
            MDV.reset(p, L.md)
            p.iconst(0, 1)
            M.vs(p, "on", 0)
        p.ifz(0, "EQ", fresh)
        # the level, and for a Monomachine machine the note (float semitones, as RESONATOR reads it)
        p.fconst(0, MD_LEVEL)
        p.st(C["lev"], 0)
        p.ld(0, C["mnm"])

        def mnm_note():
            from ..mnm import core as MNC
            for name, lev in ((n, v) for n, v in MNM_LEVELS.items() if n in _mnm_types.NAMES):   # v0.27: the machine's own level (2026-11-09: only those built)
                p.iconst(12, _mnm_types.NAMES.index(name) + 1)
                p.if_(0, "EQ", 12, lambda lev=lev: (p.fconst(1, lev), p.st(C["lev"], 1)), kind="i")
            if "PLAITS" in _mnm_types.NAMES:
                p.iconst(12, _mnm_types.NAMES.index("PLAITS") + 1)
                p.if_(0, "EQ", 12, lambda: plaits_level(p, L), kind="i")
            p.ld(9, C["t"])
            p.lsh(12, 9, 2)
            p.iconst(11, NOTE_CELLS)
            p.iop(12, 11, "+", 12)
            p.seti(1, 12)
            p.ldi(8, 0, 1)
            p.lsh(12, 8, -23)
            p.iconst(13, 0xFF)
            p.iop(12, 12, "AND", 13)
            p.if_(12, "EQ", 13, lambda: p.iconst(8, 0), kind="i")    # NaN, infinite: 0
            master_tune(p, 8)
            p.ifz(8, "LT", lambda: p.iconst(8, 0))                    # negative: 0
            MNC.vws(p, "pitch", 8)
        p.ifz(0, "NE", mnm_note)
        # v0.26: a Monomachine voice only while the block's Monomachine cost fits MNM_BUDGET
        p.iconst(0, 0)
        p.st(C["mskip"], 0)
        p.ld(0, C["mnm"])

        def budget():
            # v0.29: the newer voices' costs first (mnm_ages), then this one's
            keys = ordw(L, MNM_KEYS_OFF)
            p.ld(8, C["t"])
            p.lsh(12, 8, 2)
            p.iconst(11, keys)
            p.iop(12, 11, "+", 12)
            p.seti(1, 12)
            p.ldi(8, (CUM_OFF - MNM_KEYS_OFF) // 4, 1)    # 2026-11-12: their costs and its own, summed by mnm_ages
            p.ldi(5, (RESTS_OFF - MNM_KEYS_OFF) // 4, 1)    # v0.29: resting (its sound died away)
            p.iconst(12, MNM_REST_AT)
            p.if_(5, "GE", 12, lambda: p.iconst(8, MNM_BUDGET + 1), kind="i")
            p.iconst(12, MNM_BUDGET)
            p.if_(8, "GT", 12, lambda: (p.iconst(0, 1), p.st(C["mskip"], 0)),
                  lambda: p.st(C["mcost"], 8), kind="i")
        p.ifz(0, "NE", budget)

        def md_rest():
            # v0.31: a Machinedrum voice rests too once its sound has died away after the AMP
            # (depaffect: eight PERC tracks with dynamic allocation stopped all audio; each note
            # takes another voice, and the old ones went on costing a full render each block)
            p.ld(8, C["t"])
            p.lsh(12, 8, 2)
            p.iconst(11, L.md.mnm.scratch + RESTS_OFF)
            p.iop(12, 11, "+", 12)
            p.seti(1, 12)
            p.ldi(5, 0, 1)
            p.iconst(12, MNM_REST_AT)
            p.if_(5, "GE", 12, lambda: (p.iconst(0, 1), p.st(C["mskip"], 0)), kind="i")
        p.ld(0, C["mnm"])
        p.ifz(0, "EQ", md_rest)

        def mono_level():
            # 2026-11-11: an engine plays at its own level: ENGN turned with no note, the voice plays the old engine on
            # until the next note (as a new TYPE), at that engine's level (the runner: DENS at VO-6's 16.5 went past 4.0)
            # (a MONOMACHINE track only: C['mnm'] one of its engines)
            def by_mach():
                MDK.vw(p, 0, "mach")
                for e, name in enumerate(_mnm_types.MONO_ENGINES):
                    p.iconst(12, MDV.N + _mnm_types.MONO_FIRST + e)
                    p.if_(0, "EQ", 12, lambda lev=MNM_LEVELS[name]: (p.fconst(1, lev), p.st(C["lev"], 1)), kind="i")
            p.ld(5, C["mnm"])
            p.iconst(12, _mnm_types.MONO_FIRST + 1)
            p.if_(5, "GE", 12, lambda: (p.iconst(12, _mnm_types.MONO_FIRST + len(_mnm_types.MONO_ENGINES)),
                                        p.if_(5, "LE", 12, by_mach, kind="i")), kind="i")

        def silence():                            # past the budget: this block is silent
            p.ld(0, C["buf"])
            p.seti(4, 0)
            p.fconst(1, 0.0)
            p.loop(C["tmp"], 32, lambda: p.stpost(4, 1))

        def render():
            # 2026-11-15 (ANALOG 2's PARA, dnfw.engines.analog2.para): a chord's member plays silence (its leader plays
            # its half); a dropped one only silence; the leader gives the members its stream position for the next block
            PARA.role(p, 6, C["t"])
            p.lsh(7, 6, -PARA.ROLE_SHIFT)
            p.iconst(12, PARA.DROPPED)
            p.if_(7, "EQ", 12, silence, plays, kind="i")

        def plays():
            # 2026-11-16 (PARA as one voice, dnfw.engines.analog2.para): a chord's LEADER renders its shadows (its joined
            # notes, each from its own block, as members: not resampled) and then itself, through this one call
            PARA.renders(p, L, I3_BIAS, lambda p: MDV.block(
                p, L.md, [C[f"p{k}"] for k in range(8)], 2, 5, level_word=C["lev"],
                after_advance=mono_level if MONO_THRESHOLDS else None,
                no_output=lambda p: PARA.is_member(p, 0, C["t"])))
        from . import pairs as PAIRS
        PAIRS.unskip(p, L.md, C["mskip"])         # 2026-11-12: a voice rendered ahead this block plays it
        p.ld(0, C["mskip"])
        p.ifz(0, "NE", silence, render)
        p.ld(12, C["sbase"])
        p.seti(2, 12, "this slot's state, again")
        p.ld(0, C["mnm"])
        p.ifz(0, "EQ", lambda: fx(p, L))          # the Machinedrum's track effects: PERC's only
        # 2026-11-15 (PARA design B): a chord's MEMBER or DROPPED slot wrote silence above (+0.0s, finite, in bounds): the
        # guard would write the same +0.0s and find nothing, so it is left out
        PARA.silent_role(p, 0, C["t"])
        p.ifz(0, "EQ", lambda: out_guard(p, L))
    def fast():
        p.ld(0, C["buf"])
        p.seti(4, 0)
        p.fconst(1, 0.0)
        p.loop(C["tmp"], 32, lambda: p.stpost(4, 1))
    p.ifz(0, "EQ", full, fast)


def rest_fast(p: Prog, L: M.Layout) -> None:
    """C['tmp'] = 1 when this slot's block can be the fast rest (see voice), else 0; C['buf'] and I2
    set to the slot's buffer and state either way. Uses R0, R1, R4, R5, R9-R13, I1, I2, I4."""
    C = L.C
    p.iconst(0, 0)
    p.st(C["tmp"], 0)
    p.ld(9, C["t"])
    p.lsh(12, 9, 7)
    p.iconst(11, L.state)
    p.iop(12, 11, "+", 12)
    p.seti(2, 12, "this slot's state")
    p.ld(9, C["t"])
    p.lsh(12, 9, 2)
    p.iconst(11, BUFFERS)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)
    p.ldi(0, 0, 1)
    p.st(C["buf"], 0)
    p.ld(0, C["mnm"])
    p.ld(1, C["trig"])
    p.iop(0, 0, "OR", 1)

    def perc_unstruck():
        p.ld(9, C["t"])
        p.lsh(12, 9, 2)
        p.iconst(11, L.md.mnm.scratch + RESTS_OFF)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(5, 0, 1)
        p.iconst(12, MNM_REST_AT)

        def resting():
            M.v(p, 0, "on")

            def started():
                p.ld(9, C["t"])
                t146(p, 10, 9)
                half(p, 4, M.frame_offset(M.FX_PARAMS[0][1]), 10)
                p.lsh(4, 4, -8)
                p.iconst(12, M.FX_PARAMS[0][2])
                p.if_(4, "LE", 12, tails, kind="i")      # AM depth 0: off

            def tails():
                p.iconst(0, 0)
                p.iconst(12, 0x7F800000)
                for w in FX_STATE:
                    M.v(p, 1, w)
                    p.iop(1, 1, "AND", 12)
                    p.iop(0, 0, "MAX", 1)
                p.iconst(12, TAIL_EXP << 23)

                def ended():
                    p.iconst(1, 0)
                    for w in FX_STATE:
                        M.vs(p, w, 1)
                    p.iconst(1, 1)
                    p.st(C["tmp"], 1)
                p.if_(0, "LT", 12, ended, kind="i")
            p.ifz(0, "NE", started)
        p.if_(5, "GE", 12, resting, kind="i")
    p.ifz(0, "EQ", perc_unstruck)


FX_STATE = ("f3a", "f3b", "f4a", "f4b", "f5a", "f5b")   # the EQ's, high pass's and low pass's integrators
TAIL_EXP = 27                                  # exponent field 27: 2^-100; below it a tail has ended


OUT_LIMIT = 8.0                                # v0.33: our voices' samples, at most (+- 18 dBFS)


def plaits_level(p: Prog, L: M.Layout) -> None:
    """2026-11-12: a PLAITS voice's level by its model (PLAITS_LEVEL_DB), the model as the engine chooses it from
    MODL (p7): its knob trunc(p7 x 127 + 0.5) (dnfw.md.voice.inputs), x N >> 7 (dnfw.engines.plaits.plaits.dsp_model).
    Once a block, nothing a sample. Clobbers R1, R5, R12 (R0, the machine, kept)."""
    from ..engines.plaits import plaits as PLT
    C = L.C
    p.ld(5, C[f"p{PLT.MODL_K}"])
    p.fconst(12, 127.0)
    p.fop(5, 5, "*", 12)
    p.fconst(12, 0.5)
    p.fop(5, 5, "+", 12)
    p.trunc(5, 5)
    p.iconst(12, PLT.N_MODELS)
    p.mul_ssi(5, 5, 12)
    p.lsh(5, 5, -7)
    for m, name in enumerate(PLT.MODELS):
        if PLAITS_LEVEL_DB.get(name):
            p.iconst(12, m)
            p.if_(5, "EQ", 12, lambda lev=MD_LEVEL * _db(PLAITS_LEVEL_DB[name]): (p.fconst(1, lev), p.st(C["lev"], 1)),
                  kind="i")


def _vel_word(p: Prog, L: M.Layout) -> None:
    """I1 = this slot's attenuation word (VEL_OFF + 4 t). Clobbers R9, R11, R12."""
    p.ld(9, L.C["t"])
    p.lsh(12, 9, 2)
    p.iconst(11, L.md.mnm.scratch + VEL_OFF)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)


def vel_latch(p: Prog, L: M.Layout) -> None:
    """2026-11-12: at the slot's trig, its note's velocity (frame slot M.VEL_SLOT, vel x 256; 0: none sent, full level)
    as the attenuation 127 - vel, an integer (out_guard clamps it to 0..127 and divides: a word left by anything
    else, garbage or NaN at power-on, is a level in 0..1, the same on the model and the SHARC), so 127 and none are
    exactly 0 (the voice bit for bit as before). Clobbers R0, R1, R4, R9..R12, I1."""
    C = L.C

    def latch():
        p.ld(9, C["t"])
        t146(p, 10, 9)
        half(p, 4, M.frame_offset(M.VEL_SLOT), 10)
        p.lsh(4, 4, -8)
        p.iconst(12, 127)
        p.ifz(4, "EQ", lambda: p.iconst(4, 127))
        p.iop(4, 4, "MIN", 12)
        p.iop(4, 12, "-", 4)                       # 127 - vel
        _vel_word(p, L)
        p.sti(0, 1, 4)
    p.ld(0, C["trig"])
    p.ifz(0, "NE", latch)


def out_guard(p: Prog, L: M.Layout) -> None:
    """v0.33 (Moog, CAT: a PERC track burst into white noise, then all audio went silent until
    a restart -- the signature of a voice blowing up: a resonant filter or a feedback state
    running away to infinity, then NaN, which the stock chain carries into the delay and
    reverb, where it stays). Every sample of the block our voice wrote is held to
    +-OUT_LIMIT; and if one is not finite (infinite or NaN: its exponent all ones), the whole
    block is zeroed and the voice's state cleared (its 'on' word with it: the next block starts
    it fresh, as a new machine), so nothing non-finite ever leaves our code. 2026-11-12: each sample first scaled
    by the slot's velocity (vel_latch; F6 = 1 - its attenuation). Uses R0-R2, R5, R6, R9-R14, I1, I2, I4 and fxy
    (a flag, free after the effects)."""
    C = L.C
    _vel_word(p, L)                            # 2026-11-12: x vel/127 = 1 - the slot's attenuation / 127 (vel_latch)
    p.ldi(6, 0, 1)
    p.iconst(12, 0)                            # held to 0..127 as an integer: any word is a level in 0..1
    p.iop(6, 6, "MAX", 12)
    p.iconst(12, 127)
    p.iop(6, 6, "MIN", 12)
    p.iconst(12, 0)
    p.float_(6, 6, 12)
    p.fconst(12, 1.0 / 127.0)
    p.fop(6, 6, "*", 12)
    p.fconst(12, 1.0)
    p.fop(6, 12, "-", 6)
    p.iconst(0, 0)
    p.st(C["fxy"], 0)
    p.ld(0, C["buf"])
    p.seti(1, 0, "the slot's buffer, the guard")
    # 2026-11-10 (poly16): the non-finite test as a sum of x x 0 (0 for every finite x, NaN from
    # an infinite or NaN one, and a NaN stays), tested once after the block; the limits in
    # registers: the same block written, the same verdict, 5 instructions a sample, not 10
    p.fconst(14, OUT_LIMIT)
    p.fconst(13, -OUT_LIMIT)
    p.fconst(11, 0.0)                          # x 0
    p.fconst(10, 0.0)                          # the sum

    def four():
        # 2026-11-12 (opt-host): each sample's operations as before (x 0, MIN, the sum, MAX, the store), the
        # samples in turn in R0 and R2 through I1, so the next sample's load and each store but the pass's
        # last ride on a compute: 20 instructions the four samples, not 24
        def sample(x: int, y: int | None, first: bool) -> None:
            p.fop(x, x, "*", 6)                # 2026-11-12: x vel/127 (the NaN test below sees the scaled sample)
            p.fop(1, x, "*", 11)               # (takes in the store before it, if any)
            if y is not None and first:
                p.ldi(y, 1, 1)                 # the next sample (I1 still at this one)
            p.fop(x, x, "MIN", 14)
            if y is not None and not first:
                p.ldi(y, 1, 1)                 # the next sample (I1 at the one before it)
            p.fop(10, 10, "+", 1)
            p.fop(x, x, "MAX", 13)
            p.stpost(1, x)
        p.ldi(0, 0, 1)
        sample(0, 2, True)
        sample(2, 0, False)
        sample(0, 2, False)
        sample(2, None, False)
    p.loop_r(5, 8, four)
    p.ipass(12, 10)
    p.lsh(12, 12, -23)
    p.iconst(13, 0xFF)
    p.iop(12, 12, "AND", 13)
    p.if_(12, "EQ", 13, lambda: (p.iconst(13, 1), p.st(C["fxy"], 13)), kind="i")

    def blown():
        # v0.34: the record first (docs/research/coldfire/timing-model.md; the owner's O13: P-I machines silent
        # on the same voices every time). Which slot and machine, and the first non-finite
        # word in the voice's P-I delay lines; none: the poison was in the voice's own state
        # (the filters', zeroed here), its input, or the effects
        from . import guard as G
        p.comment("v0.34: the guard's record: count, slot | type << 8, the mask")
        p.ld(1, G.BLOWN_COUNT)
        p.iconst(12, 1)
        p.iop(1, 12, "+", 1)
        p.st(G.BLOWN_COUNT, 1)
        p.ld(1, C["type"])
        p.lsh(1, 1, 8)
        p.ld(12, C["t"])
        p.iop(1, 1, "OR", 12)
        p.st(G.BLOWN_INFO, 1)
        p.iconst(1, 1)
        p.ld(12, C["t"])
        _shift_by(p, 1, 12)                   # 1 << t
        p.ld(12, G.BLOWN_MASK)
        p.iop(1, 1, "OR", 12)
        p.st(G.BLOWN_MASK, 1)
        p.iconst(1, G.WHERE_NONE)
        p.st(G.BLOWN_WHERE, 1)
        p.iconst(1, 0)
        p.st(C["fxy"], 1, "the scan's index")

        def scan(n: int, tag: int):
            """I5 walks N words; the first non-finite one's index | TAG and bits are kept"""
            def word():
                p.ldpost(1, 5)
                p.lsh(12, 1, -23)
                p.iconst(13, 0xFF)
                p.iop(12, 12, "AND", 13)

                def first():
                    p.ld(13, G.BLOWN_WHERE)
                    p.iconst(12, G.WHERE_NONE)

                    def keep():
                        p.st(G.BLOWN_WORD, 1)
                        p.ld(13, C["fxy"])
                        p.iconst(12, tag)
                        p.iop(13, 13, "OR", 12)
                        p.st(G.BLOWN_WHERE, 13)
                    p.if_(13, "EQ", 12, keep, kind="i")
                p.if_(12, "EQ", 13, first, kind="i")
                p.ld(13, C["fxy"])
                p.iconst(12, 1)
                p.iop(13, 12, "+", 13)
                p.st(C["fxy"], 13)
            p.loop(C["tmp"], n, word)
        # (the delay lines only: the voice's stream holds the tainted output itself, and
        # its machine words hold integers, -1 among them, whose bits are the core's NaN)
        # (2026-12-18: a P-I machine's alone; the lines are another lamp's memory while MACHINEDRUM's is not loaded)
        MDK.vw(p, 3, "mach")
        MDV.pi_lines(p, 3, 2)

        def lines():
            MDK.delay_base(p, L.md, 1)
            p.seti(5, 1, "the P-I delay lines")
            scan(L.md.delay_words, G.WHERE_DELAY)
        p.ifz(2, "NE", lines)
        # then the wipe: the block silent and the voice's state zeroed, so the next block
        # starts it fresh (reset: its words and delay lines cleared). v0.33 stored R0 here,
        # which loop() uses as its counter: the state got 32, 31 .. 1 instead of zeros, its
        # 'on' word with them, so the voice never reset and stayed silent until a power-on
        p.ld(0, C["buf"])
        p.seti(4, 0)
        p.fconst(1, 0.0)
        p.loop(C["tmp"], 32, lambda: p.stpost(4, 1))
        p.ld(12, C["sbase"])
        p.seti(2, 12, "this slot's state, cleared")
        p.iconst(1, 0)
        p.loop(C["tmp"], 32, lambda: p.stpost(2, 1))
    p.ld(0, C["fxy"])
    p.ifz(0, "NE", blown)
    clip_note(p, C)


def clip_note(p: Prog, C) -> None:
    """2026-11-20 (clip-inner; the User: "NO DIGITAL CLIPPING ... if it does, i want the alert"): a stage of this
    voice clipped or limited this block (guard.CLIP_HIT, set by the stage itself): slot t's bit in guard.CLIPMASK,
    which the next clip packet carries to the ColdFire (the CLIP label and the track's "!"); CLIP_HIT cleared for the
    next voice. Three instructions a voice when nothing clipped. Uses R0, R1, R12."""
    from . import guard as G
    p.ld(0, G.CLIP_HIT)

    def hit():
        p.iconst(1, 1)
        p.ld(12, C["t"])
        _shift_by(p, 1, 12)                   # 1 << t
        p.ld(12, G.CLIPMASK)
        p.iop(1, 1, "OR", 12)
        p.st(G.CLIPMASK, 1)
        p.iconst(1, 0)
        p.st(G.CLIP_HIT, 1)
    p.ifz(0, "NE", hit)


def clip_note_track(p: Prog, tr_word: int | None = None, bit: int | None = None) -> None:
    """2026-11-20 (clip-inner): a per-track or per-send stage clipped (guard.CLIP_HIT): bit (the word at TR_WORD, a
    track 0..15) or bit BIT in guard.CLIPTRK, CLIP_HIT cleared. Uses R0, R1, R12."""
    from . import guard as G
    p.ld(0, G.CLIP_HIT)

    def hit():
        if bit is not None:
            p.iconst(1, 1 << bit)
        else:
            p.iconst(1, 1)
            p.ld(12, tr_word)                 # (a track 0..15: the callers' stages run only for one)
            _shift_by(p, 1, 12)               # 1 << track
        p.ld(12, G.CLIPTRK)
        p.iop(1, 1, "OR", 12)
        p.st(G.CLIPTRK, 1)
        p.iconst(1, 0)
        p.st(G.CLIP_HIT, 1)
    p.ifz(0, "NE", hit)


def clip_flag(p: Prog, a: int, cond: str, b: int, r: int, kind: str = "f") -> None:
    """2026-11-20 (clip-inner): a stage's clip: if (Fa COND Fb) guard.CLIP_HIT = Rr (Rr: a register the caller knows
    holds a nonzero word: any float but +-0, any integer but 0). Two instructions and the branch."""
    from . import guard as G
    p.if_(a, cond, b, lambda: p.st(G.CLIP_HIT, r), kind=kind)


FX_PASSES = True                               # (perf, 2026-11-21) the effects one pass each (dnfw.perc.fxpass); False = the
                                               # per-sample chain below


def fx(p: Prog, L: M.Layout) -> None:
    """The Machinedrum's track effects on the block the machine just wrote (rv_perc.c
    perc_render): amplitude modulation, a one-band peaking EQ, a high pass and a low pass
    (the band filter). Each runs only when its control turns it on; at the records'
    defaults none does and the block is left as it is. Linear, so run after the machine's
    trim rather than before it."""
    C = L.C
    one = 12

    def q(d, k):
        p.ld(d, C[f"q{k}"])

    # AM: depth, and the phase step a sample (0.1 Hz .. 2.3 kHz)
    q(4, 0)
    p.st(C["amd"], 4)
    p.iconst(5, 0)
    p.st(C["fxam"], 5)
    p.fconst(6, 0.0)

    def am_on():
        p.iconst(5, 1)
        p.st(C["fxam"], 5)
        q(8, 1)                               # 2026-11-12 (opt-host): the step only when AM is on (only the
        p.fconst(one, 14.5)                   # AM pass reads amdt): the same word then
        p.fop(8, 8, "*", one)
        M.exp2(p, L, 8, 8)
        p.fconst(one, 0.1 * M.DT)
        p.fop(8, 8, "*", one)
        p.st(C["amdt"], 8)
    p.if_(4, "GT", 6, am_on)
    # EQ: gain in dB, (EQG - 0.5) x 36: +-18, 0 at the record's default
    q(4, 3)
    p.fconst(one, 0.5)
    p.fop(4, 4, "-", one)
    p.fconst(one, 36.0)
    p.fop(4, 4, "*", one)
    p.st(C["tmp"], 4)
    p.iconst(5, 0)
    p.st(C["fxeq"], 5)

    def eq_on():
        p.iconst(5, 1)
        p.st(C["fxeq"], 5)
        p.ld(4, C["tmp"])
        p.fconst(one, 0.1661)
        p.fop(4, 4, "*", one)
        M.exp2(p, L, 9, 4)
        p.fconst(one, 1.0)
        p.fop(9, 9, "-", one)
        p.st(C["eqm"], 9)                   # 2^(eqg 0.1661) - 1
        q(8, 2)
        p.fconst(one, 8.9)
        p.fop(8, 8, "*", one)
        M.exp2(p, L, 8, 8)
        p.fconst(one, 40.0)
        p.fop(8, 8, "*", one)                # 40 .. 19 kHz
        M.svf_set(p, L, 3, 8, qc=1.2)
        p.ld(9, C["eqm"])
        p.ld(10, C["s3k"])
        p.fop(9, 9, "*", 10)
        p.st(C["eqm"], 9)                   # eq.k (2^(eqg 0.1661) - 1)
    p.fconst(one, 0.2)
    p.if_(4, "GT", one, eq_on, lambda: (p.fconst(one, -0.2), p.if_(4, "LT", one, eq_on)))
    # the band filter: base FLTF, width FLTW, q 0.5 + FLTQ^2 x 12 / 16129 (0..127 each)
    q(4, 4)
    p.fconst(one, 127.0)
    p.fop(4, 4, "*", one)
    p.st(C["y"], 4)                          # e13
    q(5, 5)
    p.fop(5, 5, "*", one)
    p.st(C["ns"], 5)                         # e14
    q(6, 6)
    p.fop(6, 6, "*", one)
    p.fop(6, 6, "*", 6)
    p.fconst(one, 12.0 / 16129.0)
    p.fop(6, 6, "*", one)
    p.fconst(one, 0.5)
    p.fop(6, 6, "+", one)
    p.st(C["tmp2"], 6)                       # fq
    p.iconst(7, 0)
    p.st(C["fxhp"], 7)
    p.st(C["fxlp"], 7)

    def hp_on():
        p.iconst(7, 1)
        p.st(C["fxhp"], 7)
        p.ld(8, C["y"])
        p.fconst(one, 10.0 / 127.0)
        p.fop(8, 8, "*", one)
        M.exp2(p, L, 8, 8)
        p.fconst(one, 20.0)
        p.fop(8, 8, "*", one)
        p.ld(6, C["tmp2"])
        M.svf_set(p, L, 4, 8, q=6)
    p.ld(4, C["y"])
    p.fconst(one, 0.5)
    p.if_(4, "GE", one, hp_on)

    def lp_on():
        p.iconst(7, 1)
        p.st(C["fxlp"], 7)
        p.ld(8, C["y"])
        p.ld(5, C["ns"])
        p.fop(8, 8, "+", 5)
        p.fconst(one, 127.0)
        p.fop(8, 8, "MIN", one)
        p.fconst(9, 0.0)
        p.fop(8, 8, "MAX", 9)
        p.fconst(one, 10.0 / 127.0)
        p.fop(8, 8, "*", one)
        M.exp2(p, L, 8, 8)
        p.fconst(one, 20.0)
        p.fop(8, 8, "*", one)
        p.ld(6, C["tmp2"])
        M.svf_set(p, L, 5, 8, q=6)
    p.ld(5, C["ns"])
    p.fconst(one, 126.5)
    p.if_(5, "LE", one, lp_on)
    # anything on? then once more through the block
    p.ld(0, C["fxam"])
    p.ld(1, C["fxeq"])
    p.iop(0, 0, "OR", 1)
    p.ld(1, C["fxhp"])
    p.iop(0, 0, "OR", 1)
    p.ld(1, C["fxlp"])
    p.iop(0, 0, "OR", 1)
    if FX_PASSES:
        from . import fxpass
        p.ifz(0, "NE", lambda: fxpass.run(p, L))
        return

    def run():
        p.ld(0, C["buf"])
        p.seti(4, 0, "the slot's buffer, again")

        def sample():
            p.ldi(0, 0, 4)
            p.st(C["fxy"], 0)

            def am():
                M.v(p, 13, "amph")
                p.ld(12, C["amdt"])
                p.fop(13, 13, "+", 12)
                M.frac(p, 13)
                M.vs(p, "amph", 13)
                M.sin_(p, L, 9, 13)
                p.fconst(12, 0.5)
                p.fop(9, 9, "*", 12)
                p.fop(9, 12, "-", 9)            # 0.5 - 0.5 sin
                p.ld(10, C["amd"])
                p.fop(9, 10, "*", 9)
                p.fconst(12, 1.0)
                p.fop(9, 12, "-", 9)
                p.ld(0, C["fxy"])
                p.fop(0, 0, "*", 9)
                p.st(C["fxy"], 0)
            p.ld(5, C["fxam"])
            p.ifz(5, "NE", am)

            def eq():
                p.ld(0, C["fxy"])
                M.svf_tick(p, L, 3)
                p.ld(12, C["eqm"])
                p.fop(2, 2, "*", 12)
                p.ld(0, C["fxy"])
                p.fop(0, 0, "+", 2)
                p.st(C["fxy"], 0)
            p.ld(5, C["fxeq"])
            p.ifz(5, "NE", eq)

            def hp():
                p.ld(0, C["fxy"])
                M.svf_tick(p, L, 4, hp=True)
                p.st(C["fxy"], 3)
            p.ld(5, C["fxhp"])
            p.ifz(5, "NE", hp)

            def lp():
                p.ld(0, C["fxy"])
                M.svf_tick(p, L, 5)
                p.st(C["fxy"], 1)
            p.ld(5, C["fxlp"])
            p.ifz(5, "NE", lp)
            p.ld(0, C["fxy"])
            p.stpost(4, 0)
        M.samples(p, L, sample)
    p.ifz(0, "NE", run)


def _shift_by(p: Prog, d: int, s: int) -> None:
    """Rd = LSHIFT Rd BY Rs, Rs a count in 0..31: all 32 bits of it, as the DSP reads a shift by a register
    (2026-12-10, dspaudit: never its low byte alone)."""
    p.e(f"R{d} = LSHIFT R{d} BY R{s};")
    if p.run:
        n = p.r[s] & 0xFFFFFFFF
        assert n < 32, hex(n)
        p.setR(d, p.r[d] << n)


# 2026-11-12 (perc-layout): the subroutines only events run (measured: VO-6's trig, the TRX coefficients on a knob
# change, the integer divide of P-I's and TRX-MA's knob scaling) go beside the steps that call them (dnfw.md.voice
# STEP_SPAN)
# v0.52 merge: trx_coefs back in PERC's own span (v0.51's float TRX filters' pieces made it larger than span 2a
# holds beside the host bodies; it runs on a knob change only, and the main span has the room)
SUB_SPAN = {"md_idiv": "perc2a", "vo6_bqx": "perc2b", "efm_hostd": "perc2a", "md_pitch0": "perc2a",
            "md_pitch1": "perc2a", "trx_hathost": "perc2a",
            # 2026-11-20 (stage 4): DRUM's subroutines beside the host bodies (PERC's span is full; the same L2 and
            # I-cache: the same cost)
            **{n: "perc2a" for n in ("dr_metal", "dr_drft", "dr_softF", "dr_exp", "dr_hinc", "dr_ctrain", "dr_log2",
                                     "dr_exp2", "dr_colr", "dr_vm", "dr_tune", "dr_coef1", "dr_coef60", "dr_law")}}


def _syn_unit_span(name: str) -> bool:
    """(2.0 stage 4) a span of the wishes lamp's engine units (dnfw.waverider.syngenie): its code goes to the lamp, and a
    subroutine only it calls goes with it (emit_subs' own=)"""
    from ..waverider import syngenie as SG
    return SG.ENABLED and name in {SG.span(n) for n in SG.UNITS}


def _sub_spans() -> dict[str, str]:
    """SUB_SPAN as this build places it: (2.0 stage 4, the md lamp: dnfw.waverider.mdgenie) perc2a's span is the pool's
    now, so what went there goes into perc2b's (MACHINEDRUM's own subroutines into its units: emit_subs' own=)"""
    from ..waverider import mdgenie as MG
    if not MG.ENABLED:
        return SUB_SPAN
    return {n: "perc2b" if s == "perc2a" else s for n, s in SUB_SPAN.items()}


def _md_unit_span(name: str) -> bool:
    """a span of MACHINEDRUM's units (dnfw.waverider.mdgenie): its code goes to the lamp"""
    from ..waverider import mdgenie as MG
    return MG.ENABLED and name in set(MG.SPAN.values())


def _unit_span(name: str) -> bool:
    """a span of a lamp's unit: an engine's (the wishes lamp) or MACHINEDRUM's (the md lamp)"""
    return _syn_unit_span(name) or _md_unit_span(name)


def program(L: M.Layout, rings_sw: int, prefix: str = "pk") -> str:
    """perc.asm: entered by the block counter's JUMP (in machine5_live's former place)."""
    return program_spans(L, rings_sw, prefix)["perc"]


# 2026-12-25 (v16, 16 voices): loop counts in free registers (dnfw.perc.regs) and computes paired with moves (dnfw.perc.pair),
# over every span joined, after the constant pool and before the outliner. Off only for a measurement or a control.
V16_PASSES = True


def v16_passes(folded: dict[str, list[str]], L: M.Layout, stats: dict | None = None) -> dict[str, list[str]]:
    """the spans' lines with dnfw.perc.regs, then dnfw.perc.pair, applied (the same program: the SHARC runner holds it to
    the model). The fence: the Monomachine render scratch's named words start after its arrays (dnfw.mnm.core.Layout)."""
    from . import pair as PR
    from . import regs as RG
    st = stats if stats is not None else {}
    out = RG.whole(folded, st, fences=(min(L.md.mnm.W.values()),))
    return {name: PR.pair("\n".join(lines) + "\n", st).splitlines() for name, lines in out.items()}


def program_spans(L: M.Layout, rings_sw: int, prefix: str = "pk", pool: list | None = None) -> dict[str, str]:
    """2026-11-12 (perc-layout): every span's text: "perc" (perc.asm) and the other L2 spans (perc2a.asm,
    perc2b.asm), which hold code only events run; one program, its jumps between spans 48-bit absolute.
    POOL: a list that receives the constant pool's words (dnfw.perc.cpool)."""
    from . import cpool as CP
    from . import flow as FLOW
    p = _emit(L, rings_sw, prefix)
    # 2026-11-20 (DRUM's room): the R12 loads nothing reads, folded over all three spans at once (dnfw.perc.flow)
    texts = {"perc": p.text(), **p.span_texts()}
    # (2.1, the packer) the engines' unit spans whose family is switched on, packed (dnfw.perc.packing): they keep their own
    # constants, so the fold, the pool and the outliner below leave them alone. Every switch off: {} (the build as it was)
    from . import packing as PACK
    packed = PACK.spans(texts)
    texts = {name: text for name, text in texts.items() if name not in packed}
    folded, _n = FLOW.fold({name: text.splitlines() for name, text in texts.items()})
    # 2026-11-21 (DSP room): then the constant pool, over all three spans at once (dnfw.perc.cpool)
    # (2026-12-22, lamp ABI 1.0) a unit's loads of a base block's address stay immediates: lamps.c resolves them (imports)
    from ..waverider import imports as IM
    table = IM.anchor_table()
    folded, words, _moved = CP.apply(folded, keep=lambda name, v: name.startswith("u_")
                                     and IM.classify(v, False, table) is not None)
    if V16_PASSES:
        folded = v16_passes(folded, L)
    # 2026-11-28 (DSP room for the debug monitor): then the event code's repeated runs as leaf subroutines
    from . import outline as OL
    from ..waverider import mdgenie as MG
    ev_md = (MG.SPAN["host"],) if MG.ENABLED else ()
    rd_md = (MG.SPAN["render"],) if MG.ENABLED else ()
    ev_base = tuple(n for n in OL.EVENT_SPANS if n in folded)
    folded, _report = OL.apply(folded, event=ev_base + ev_md, prefix=prefix, exit_sw=rings_sw)
    # 2026-12-11 (stage 2a, room for the insert effects): then the main span's repeats that run at most twice a voice
    # and a block (dnfw.perc.outline RENDER_*): a call's cost each block they run in, measured (docs/design/dsp-load/dsp-room.md)
    # (2.0 stage 4) the wishes lamp's engine units too, each its own group (outline._group): a run in a unit is shared only
    # inside it. Their init code is there too, under the render rules (at most RENDER_MAX_RUNS runs: it runs once a note)
    from ..waverider import syngenie as SG
    rd_syn = tuple(n for n in (SG.span(u) for u in SG.UNITS) if n in folded)
    folded, _report = OL.apply(folded, event=OL.RENDER_SPANS + rd_syn + rd_md, prefix=prefix, min_gain=OL.RENDER_MIN_GAIN,
                               exit_sw=rings_sw, max_runs=OL.RENDER_MAX_RUNS, tag="r",
                               min_len=OL.RENDER_MIN_LEN)
    if pool is not None:
        pool[:] = words
    texts = {name: "\n".join(lines) + "\n" for name, lines in folded.items()}
    texts.update(packed)
    out = {"perc": texts.pop("perc")}
    for name, text in sorted(texts.items()):
        what = ("a unit of the 2.0 loader (dnfw.waverider.loader): a machine's steps, run from DDR once loaded"
                if name.startswith("u_") else "PERC's code that only events run (a knob change, a note), in its own L2")
        out[name] = (f"// {name}.asm -- {what}\n"
                     "// span (dnfw.waverider.dsp). GENERATED by scripts/gen_perc_asm.py with perc.asm; do not\n"
                     "// edit by hand.\n\n.SECTION/PM seg_pmco;\n\n" + text)
    return out


def _emit(L: M.Layout, rings_sw: int, prefix: str) -> Prog:
    from . import pairs as PAIRS
    p = Prog("emit", prefix=prefix)
    p.spill = L.md.C["ash"]
    p.raw("// perc.asm -- PERC, machine type 5 (docs/design/machines/perc.md): the owner's Ravel PERC machines")
    p.raw("// (TRX, EFM, GND) on the DN2's DSP. GENERATED by scripts/gen_perc_asm.py from")
    p.raw("// dnfw.perc (one program for this text and its model); do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(".GLOBAL wr_perc.;")
    p.raw("wr_perc.:")
    for k, r in enumerate(SAVE_REGS):
        p.e(f"DM({SAVE + 4 * k:#x}) = {r};")
    from . import cpool as CP
    p.e(f"I6 = {CP.POOL_I6:#x};", "the constant pool's (dnfw.perc.cpool) until PERC leaves")
    frame_guard(p)                             # 2026-11-26 (t9): no note from a frame already played (dnfw.perc.fresh)
    from ..md import core as MDK
    MDK.table_fill(p, L.md)                    # the Machinedrum's sine and tables, 1024 words a block until whole (v0.24: zpack)
    if {"DPRO-DDRW", "DPRO-DENS"} & set(_mnm_types.NAMES):
        from ..mnm import dpro as MNP
        MNP.build(p, L.md.mnm)                 # v0.26: then DENS's and DDRW's Digibank stand-in, 8 words a block
    p.iconst(0, 0)
    p.st(L.C["mcost"], 0)                      # v0.26: no Monomachine voice rendered yet this block
    mnm_ages(p, L)                             # v0.29: the newest Monomachine voices first
    para_prepass(p, L)                         # 2026-11-15: ANALOG 2's PARA chords and roles
    from . import guard as G
    G.entry(p)                                 # v0.27: the frame's length and the time our voices have
    from ..sampler import machines as SMx2
    from ..sampler.program import V as SV
    from ..waverider import dsp as DSPx
    G.perc_limit(p, [SMx2.TYPE_OF[n] for n in SMx2.ENGINED], DSPx.SMP_STATE_DM, DSPx.SMP_STATE_STRIDE,
                 SV["on"], L.md.mnm.scratch + TRIG_EFF_OFF, lambda p, d, k: half(p, d, 148, k))   # v0.49: the samples' time first; audit trial V (F40): an owed sample note too
    p.iconst(0, 0)
    p.st(ordw(L, PERC_I), 0)
    top = p.label("slot")
    nxt = p.label("next")
    p.place(top)
    order_slot(p, ordw(L, PERC_I))   # v0.29: the newest first
    p.st(L.C["t"], 9)
    # 2026-11-12 (opt-host): no record pointer (I4 = 0x2554b8 + 0x234 t was set here and read by nothing: the
    # voice sets I4 to its buffer before any use), and PERC or a Monomachine machine (v0.26: PERC's voice too)
    # by one bit of VOICE_MASK, not a compare a type
    raw_type(p, 2)
    p.iconst(0, 0)
    p.iconst(12, 32)
    # (2026-11-18: 32 and up, ours by OURS_RANGE, as the then-branch, so a type under 32 runs as before)
    p.if_(2, "GE", 12, lambda: in_ours_range(p, 2, lambda: p.iconst(0, 1)),
          lambda: (p.iconst(13, 1), MDK._shift_r(p, 13, 13, 2), p.iconst(12, VOICE_MASK),
                   p.iop(0, 13, "AND", 12)), kind="i")
    p.ipass(0, 0)
    other = p.label("other")
    p.jump("EQ", other)
    p.ld(0, L.md.C["fill"])                   # v0.26: silent until the tables (sent by the
    p.iconst(12, MDK.Z_N)                     # ColdFire at power-on) are decoded
    p.e("COMP(R0, R12);")
    p.jump("LT", other)
    # audit proposal (F3): this slot's machine as a key, the frame's type word and PERC's TYPE
    p.ld(9, L.C["t"])
    raw_type(p, 8)
    p.lsh(8, 8, 8)
    p.st(L.md.mnm.scratch + GKEY_NOW_OFF, 8)
    p.ld(9, L.C["t"])
    t146(p, 10, 9)
    half(p, 4, M.frame_offset(M.TYPE_REC[1]), 10)
    p.lsh(4, 4, -8)
    p.ld(8, L.md.mnm.scratch + GKEY_NOW_OFF)
    p.iop(8, 8, "+", 4)
    p.st(L.md.mnm.scratch + GKEY_NOW_OFF, 8)
    # audit trial C (F32): a voice changes machine on a note only, so a block that strikes none, in a voice that is
    # started, is expected as the machine it is still playing: the key stays KEYS[t]'s until the note
    p.ld(8, L.md.mnm.scratch + TRIG_EFF_OFF)
    p.lsh(8, 8, -16)
    p.ld(9, L.C["t"])
    p.iconst(10, 1)
    p.e("R10 = LSHIFT R10 BY R9;")
    p.iop(8, 8, "AND", 10)

    def unstruck():
        p.ld(9, L.C["t"])
        p.lsh(12, 9, 7)
        p.iconst(11, L.state)
        p.iop(12, 11, "+", 12)
        p.seti(5, 12)
        p.ldi(10, M.V["on"], 5, "started")

        def started():
            p.ld(9, L.C["t"])
            p.lsh(12, 9, 2)
            p.iconst(11, L.md.mnm.scratch + GKEYS_OFF)
            p.iop(12, 11, "+", 12)
            p.seti(5, 12)
            p.ldi(10, 0, 5)
            p.iconst(11, 0xFFFF)
            p.iop(10, 10, "AND", 11)
            p.st(L.md.mnm.scratch + GKEY_NOW_OFF, 10)
        p.ifz(10, "NE", started)
    p.ifz(8, "EQ", unstruck)
    G.around(p, L.C["t"], G.COST_PERC, BUFFERS, lambda: voice(p, L),   # v0.27: if it fits in the frame
             rests=L.md.mnm.scratch + RESTS_OFF, rest_blocks=MNM_REST_AT,   # v0.36: else, the third (v0.91)
             strikes=L.md.mnm.scratch + STRIKES_OFF, steal_at=STEAL_STRIKES,       # time in a note, stolen
             limit=G.LIMIT_PERC,                                                    # v0.49: after the samples' share
             keys=L.md.mnm.scratch + MNM_KEYS_OFF,     # 2026-11-09: PLAITS' start bound, its trig block no strike
             admit=(lambda ok: PAIRS.admit(p, L.md, L.C["t"], ok)) if PAIRS.enabled() else None,
             reserve=lambda: PARA.reserve(p, L.C["t"], G.COST_PERC, G.FLOOR),   # 2026-11-15: a member, its leader's room
             lasts=L.md.mnm.scratch + LASTS_OFF,                                    # v0.91: a left-out block fades
             trig=L.md.mnm.scratch + TRIG_EFF_OFF,                                  # v0.94: and fades back in
             owed=L.md.mnm.scratch + OWED_OFF,                                      # upstream v1.02 (audit F21): a note left out is owed
             owed_ages=L.md.mnm.scratch + OWED_AGES_OFF, frame_trig=TRIG_WORD,      # upstream v1.03 (audit F24): for OWED_LIFE blocks
             owed_keys=L.md.mnm.scratch + OWED_KEYS_OFF,                            # upstream v1.11 (audit F51): on its machine
             owed_key=lambda: p.call("owed_key", lambda: owed_key(p)),
             idle_floor=G.PERC_IDLE_FLOOR,                                          # v0.99 audit F3 (PERC slots:
             gkeys=L.md.mnm.scratch + GKEYS_OFF, gpeaks=L.md.mnm.scratch + GPEAKS_OFF,   # the Monomachine ones keep
             gkey_word=L.md.mnm.scratch + GKEY_NOW_OFF)                             # PLAITS' path, guard.around)
    p.jump("", nxt)
    # not PERC: its voice is silenced, so a track that comes back to PERC starts clean
    # (v0.12: v0.11 resumed what it had left ringing)
    p.place(other)
    p.ld(9, L.C["t"])
    p.lsh(12, 9, 7)
    p.iconst(11, L.state)
    p.iop(12, 11, "+", 12)
    p.seti(2, 12)
    p.iconst(0, 0)
    M.vs(p, "on", 0)
    p.lsh(12, 9, 2)                            # audit trial C (F32): and no machine: coming back costs the reset
    p.iconst(11, L.md.mnm.scratch + GKEYS_OFF)
    p.iop(12, 11, "+", 12)
    p.seti(5, 12)
    p.sti(0, 5, 0)
    p.place(nxt)
    p.ld(0, ordw(L, PERC_I))
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.st(ordw(L, PERC_I), 0)
    p.iconst(12, 16)
    p.e("COMP(R0, R12);")
    p.jump("LT", top)
    PAIRS.tick(p, L.md)                        # 2026-11-12: SIMD voice pairs' block stamp (DN2_PAIRS)
    p.e(f"I6 = DM({SAVE + 4 * SAVE_REGS.index('I6'):#x});", "the caller's I6 again (the constant pool's until here)")
    p.e(f"JUMP {rings_sw:#x};", "smp.asm's wr_smp, then PING (which restores)")
    from ..md import voice as MDV
    MDV.emit_md_stubs(p)                       # (2.0 stage 4) MACHINEDRUM's stubs, together (the md lamp patches them)
    p.emit_subs(_sub_spans(), own=_unit_span)  # (2.0 stage 4) an engine's or MACHINEDRUM's own subroutines into its unit
    p.raw(".wr_perc..end:")
    p.raw("      .type wr_perc.,STT_FUNC;")
    return p


def run_voice(L: M.Layout, read, t: int, mem=None):
    """The model: one slot's block, on memory READ (and MEM's earlier writes, carried
    across blocks). -> (Prog, its memory)."""
    from .dsl import Mem
    mem = mem or Mem(read)
    p = Prog("run", mem=mem, fast=True)
    p.spill = L.md.C["ash"]
    voice(p, L, t)
    return p, mem
