"""2026-12-19 (the User's DN2: a held note on every machine of ours died when its track was silent for a moment): when a
voice may rest (dnfw.perc.program.mnm_ages; docs/design/dsp-load/rest-rule.md).

A quiet track is not a finished note. A voice rests (no render, no cost, silent until its next note) once its track's
block after AMP is silent AND the note is over: stock's AMP envelope closed, or the voice's own sound ended. Here the
host model, PERC's entry pass then the voice, block by block; the chain after the voice is the test's: AMP's level word
(ENV, as stock keeps it: negated) and a gain (VOL, an LFO on it, a closed filter). scripts/sharc_heldnote_step.py runs
the same rule on the DSP under Elektron's own AMP.
"""
from __future__ import annotations

import pytest

from dnfw.md import core as MDK
from dnfw.md import rom as MROM
from dnfw.engines.analog2 import analog2 as A2
from dnfw.engines.juno import juno as J
from dnfw.mnm import dpro as MNP
from dnfw.mnm import machines as MM
from dnfw.perc import live as PL
from dnfw.perc import machines as PM
from dnfw.perc import pairs as PAIRS
from dnfw.perc import program as PP
from dnfw.perc.dsl import Prog, bits, flt

pytestmark = pytest.mark.skipif(not MROM.available(), reason="needs the owner's Machinedrum OS (MD_OS_BIN)")

SLOW = 64 * 32                                  # an open envelope over an ended sound: 2,048 blocks, 1.37 s
FAST = 64                                       # 43 ms


def harness() -> PL.Harness:
    """the host model with every machine's tables in"""
    h = PL.Harness()
    h.words[h.L.md.C["fill"]] = MDK.Z_N
    h.words.update(MNP.bench_words(h.L.md.mnm))
    h.words.update({A2.tables_at() + 4 * k: bits(v) for k, v in enumerate(A2.table_words())})
    return h


def machine(h: PL.Harness, name: str, knobs=None) -> None:
    """slot h.t on the machine NAME"""
    if name in PM.NAMES:
        h.set_mnm(5, ())
        h.set_controls(PM.NAMES.index(name), knobs or PL.defaults(name))
        return
    h.set_mnm_voice(MM.NAMES.index(name), list(knobs or MM.DEFAULTS[name]))
    if name in ("ANALOG2", "JUNO"):
        for (_r, slot, lo, top), x in zip(PM.FX_PARAMS, {"ANALOG2": A2, "JUNO": J}[name].DEFAULTS2):
            h._half(PM.frame_offset(slot), PL.knob_word(x, top, lo))


class Track:
    """voice slot 0 under a chain of the test's own"""

    def __init__(self, name: str, knobs=None):
        self.h = harness()
        self.L = self.h.L
        machine(self.h, name, knobs)
        self.left = [0.0] * 32                  # the block the chain left
        self.b = 0

    def word(self, at: int) -> int:
        return self.h.mem.get(at) & 0xFFFFFFFF

    @property
    def count(self) -> int:
        return self.word(self.L.md.mnm.scratch + PP.RESTS_OFF)

    @property
    def cost(self) -> int:
        return self.word(self.L.md.mnm.scratch + PP.MNM_COSTS_OFF)

    @property
    def resting(self) -> bool:
        return self.count >= PP.MNM_REST_AT

    def block(self, note=False, env=1.0, gain=1.0) -> float:
        """one block: PERC's entry reads what the chain left, the voice renders, the chain's AMP (ENV) and GAIN follow.
        -> the peak the chain leaves"""
        mem = self.h.mem
        for i, x in enumerate(self.left):
            mem.put(PL.BUF + 4 * i, bits(x))
        mem.put(PP.BUFFERS, PL.BUF)
        mem.put(PP.TRIG_WORD, (1 << 16) if note else 0)
        p = Prog("run", mem=mem)
        p.spill = self.L.md.C["ash"]
        PP.mnm_ages(p, self.L)
        mem.put(self.L.C["mcost"], 0)
        out = self.h.block(60.0, note)
        mem.put(PP.AMP_LEVEL, bits(-env))
        self.left = [x * env * gain for x in out]
        self.b += 1
        return max(abs(x) for x in self.left)

    def run(self, n: int, **k) -> float:
        return max(self.block(**k) for _ in range(n))


def struck(name, **k) -> Track:
    t = Track(name, **k)
    t.block(note=True)
    assert t.run(12) > 1e-3, f"{name} sounds"
    return t


HELD = ["DPRO-WAVE", "DPRO-DDRW", "TB303", "PLAITS", "FM+STAT", "FM+PAR", "FM+DYN", "DRONE", "VO-6", "GND-SN", "ANALOG2", "JUNO"]


@pytest.mark.parametrize("name", HELD)
def test_a_held_note_turned_down_is_never_stopped(name):
    """VOL at 0 for 100 blocks (67 ms), the AMP envelope open: until this rule the voice rested after 64 and stayed silent
    for good"""
    t = struck(name, **({"knobs": [1.0] * 8} if name == "GND-SN" else {}))
    assert t.run(100, gain=0.0) == 0.0
    assert not t.resting and t.count == 0
    assert t.run(12) > 1e-3, "it sounds again"


def test_a_slow_square_on_the_volume_does_not_stop_the_note():
    """an LFO's square, 75 blocks (50 ms) on and off: the commonest way to meet the fault"""
    t = struck("DPRO-WAVE")
    for _ in range(4):
        assert t.run(75, gain=0.0) == 0.0
        assert t.run(75) > 1e-3


@pytest.mark.parametrize("name", ["DPRO-WAVE", "PLAITS", "GND-SN"])
def test_a_note_whose_envelope_has_closed_rests_after_43_ms(name):
    """the release, SUS 0 with the key held, an AHD's end: the envelope's level is under -96 dB; the voice rests and costs
    nothing (why the rule exists: finished voices held the load guard's budget, upstream v0.29)"""
    t = struck(name, **({"knobs": [1.0] * 8} if name == "GND-SN" else {}))
    t.run(FAST - 1, env=0.0)
    assert not t.resting
    t.run(2, env=0.0)
    assert t.resting and t.cost == 0
    assert t.block(env=0.0) == 0.0


def test_an_envelope_that_opens_again_brings_the_voice_back():
    """SUS turned up after a decay to SUS 0, the key held: the voice comes back with the envelope"""
    t = struck("DPRO-WAVE")
    t.run(FAST + 4, env=0.0)
    assert t.resting
    t.block(env=1.0)
    assert t.run(6) > 1e-3 and not t.resting


def test_the_next_note_wakes_a_resting_voice():
    t = struck("DPRO-WAVE")
    t.run(FAST + 4, env=0.0)
    assert t.resting
    t.block(note=True)
    assert t.run(4) > 1e-3 and t.count == 0


@pytest.mark.parametrize("name,blocks", [("TRX-CP", 431), ("EFM-XT", 824), ("PI-RC", 1262)])
def test_a_hit_under_an_open_envelope_rests_as_before(name, blocks):
    """a drum with a held key, a long note or AMP OFF (stock's envelope moves on beside it): its own sound has ended, and
    a drum never comes back without a note: 43 ms, as before this rule. These three keep a tail between -96 and -126 dB,
    so their own rest (dnfw.md.voice QUIET_LEVEL) never comes. BLOCKS: when they rested before the rule (measured)"""
    t = Track(name)
    t.block(note=True)
    while not t.resting and t.b < blocks + 200:
        t.block()
    assert t.resting and abs(t.b - blocks) <= 40, (t.b, blocks)
    t.block(note=True)
    assert t.run(8) > 1e-3, "a trig after the rest sounds"


def test_a_synth_whose_own_sound_ended_rests_after_1_37_s():
    """an open envelope over a synth voice that is silent itself (its own level at 0): it may come back (a knob, an LFO),
    so it gets 1.37 s, not 43 ms; then it rests (the known limit, docs/design/dsp-load/rest-rule.md)"""
    t = struck("DPRO-WAVE")
    t.h.mem.put(t.L.md.state + 4 * MDK.VW["peak"], 0)
    t.h.block = lambda note, trig: [0.0] * 32    # (the voice's own silence; its render left out)
    t.left = [0.0] * 32
    t.run(SLOW - 60)
    assert not t.resting and t.count > 0
    t.run(64)
    assert t.resting


def test_the_count_stops_at_the_rest():
    """an idle slot counts every block for as long as the DN2 is on: the count must not run on (32 a block would turn it
    negative, awake, after 12 hours)"""
    t = struck("DPRO-WAVE")
    t.block(env=0.0)
    t.h.mem.put(t.L.md.mnm.scratch + PP.RESTS_OFF, PP.MNM_REST_AT)
    t.run(5, env=0.0)
    assert t.count == PP.MNM_REST_AT


def test_a_stolen_voice_stays_stolen():
    """the guard's third strike sets the count to the rest; neither a sounding block nor a held, turned-down one clears it"""
    t = struck("DPRO-WAVE")
    sc = t.L.md.mnm.scratch
    t.h.mem.put(sc + PP.STRIKES_OFF, PP.STEAL_STRIKES)
    t.h.mem.put(sc + PP.RESTS_OFF, PP.MNM_REST_AT)
    t.block()                                   # what the chain left still sounds
    t.run(10, gain=0.0)
    t.run(10)
    assert t.resting
    t.block(note=True)
    assert t.run(4) > 1e-3 and not t.resting, "its next note"


def test_three_finished_monomachine_tracks_leave_the_budget_to_the_next():
    """upstream v0.29's case (two Monomachine tracks sounding, the third stayed silent): the sum of the costs before a new
    note holds none of the finished voices', held key or not; turned-down held notes do count, as when heard"""
    h = PL.Harness()
    h.words[h.L.md.C["fill"]] = MDK.Z_N
    L, sc = h.L, h.L.md.mnm.scratch
    k = MM.NAMES.index("DPRO-DDRW")
    assert 16 * PP.MNM_COST["DPRO-DDRW"] > PP.MNM_BUDGET                # (sixteen are more than it holds)
    for t in range(16):
        h.t = t
        h.set_mnm_voice(k, list(MM.DEFAULTS["DPRO-DDRW"]))
        h.mem.put(PP.BUFFERS + 4 * t, PL.BUF)                          # one silent buffer for all
        h.mem.put(L.md.state + 1024 * t + 4 * MDK.VW["peak"], bits(0.3))   # each voice itself still sounds

    def entry(trig=0):
        h.mem.put(PP.TRIG_WORD, trig << 16)
        p = Prog("run", mem=h.mem)
        p.spill = L.md.C["ash"]
        PP.mnm_ages(p, L)
        return sum(h.mem.get(sc + PP.MNM_COSTS_OFF + 4 * t) for t in range(16))
    for t in range(16):
        h.mem.put(PP.AMP_LEVEL + PP.AMP_STRIDE * t, bits(-1.0))
    full = entry(0xFFFF)
    for _ in range(80):
        held = entry()
    assert held == full == 16 * PP.MNM_COST["DPRO-DDRW"]               # turned down: still there
    for t in range(1, 16):
        h.mem.put(PP.AMP_LEVEL + PP.AMP_STRIDE * t, bits(-0.0))        # 15 notes over
    for _ in range(FAST + 2):
        left = entry()
    assert left == PP.MNM_COST["DPRO-DDRW"], "only the held one costs"


def test_every_slot_reads_its_own_envelope_and_its_own_peak():
    h = PL.Harness()
    L, sc = h.L, h.L.md.mnm.scratch
    for t in range(16):
        h.t = t
        h.set_mnm(MM.TYPES[MM.NAMES.index("DPRO-WAVE")], ())
        h.mem.put(PP.BUFFERS + 4 * t, PL.BUF)
        h.mem.put(PP.AMP_LEVEL + PP.AMP_STRIDE * t, bits(-0.0 if t & 1 else -0.5))
        h.mem.put(L.md.state + 1024 * t + 4 * MDK.VW["peak"], bits(0.0 if t & 2 else 0.3))
    p = Prog("run", mem=h.mem)
    p.spill = L.md.C["ash"]
    h.mem.put(PP.TRIG_WORD, 0)
    PP.mnm_ages(p, L)
    got = [h.mem.get(sc + PP.RESTS_OFF + 4 * t) for t in range(16)]
    assert got == [32 if t & 1 else 1 if t & 2 else 0 for t in range(16)]


def test_the_peak_word_is_the_voices_last_block():
    t = struck("DPRO-WAVE")
    at = t.L.md.state
    got = flt(t.word(at + 4 * MDK.VW["peak"]))
    assert got == max(abs(flt(t.word(at + 4 * (MDK.OUT0 + i)))) for i in range(32)) > 0.01


def _pair_run(names, blocks=90, quiet_from=12):
    """slots 0 and 1 on TB303, the AMPs open, both tracks silent from QUIET_FROM on -> per block ((own peak word, the
    peak of its last render, the rest count) a slot), and how many times a slot was rendered ahead, as a partner"""
    h = harness()
    L, sc = h.L, h.L.md.mnm.scratch
    bufs, seen, ahead = (0x310000, 0x310100), [], 0
    for t in (0, 1):
        h.t = t
        machine(h, "TB303")
        h.mem.put(PP.BUFFERS + 4 * t, bufs[t])
        h.mem.put(PP.NOTE_CELLS + 4 * t, bits(48.0 + 7 * t))
        h.mem.put(PP.AMP_LEVEL + PP.AMP_STRIDE * t, bits(-1.0))
    old = PAIRS.NAMES
    PAIRS.NAMES = names
    try:
        for b in range(blocks):
            h.mem.put(PP.TRIG_WORD, (3 << 16) if b == 0 else 0)
            h.mem.put(L.C["mcost"], 0)
            p = Prog("run", mem=h.mem)
            p.spill = L.md.C["ash"]
            PP.mnm_ages(p, L)
            for t in [h.mem.get(sc + PP.ORDER_OFF + 4 * k) for k in range(16)]:
                if t < 2:
                    PP.run_voice(L, None, t, mem=h.mem)
            mark = h.mem.get(PAIRS.STAMP) + 1
            ahead += sum(h.mem.get(L.md.state + 1024 * t + 4 * PAIRS.PRE_W) == mark for t in (0, 1)) if names else 0
            if names:
                PAIRS.tick(p, L.md)
            seen.append(tuple((h.mem.get(L.md.state + 1024 * t + 4 * MDK.VW["peak"]),
                               bits(max(abs(flt(h.mem.get(L.md.state + 1024 * t + 4 * (MDK.OUT0 + i)))) for i in range(32))),
                               h.mem.get(sc + PP.RESTS_OFF + 4 * t)) for t in (0, 1)))
            if b >= quiet_from:
                for at in bufs:
                    for i in range(32):
                        h.mem.put(at + 4 * i, bits(0.0))
    finally:
        PAIRS.NAMES = old
    return seen, ahead


def test_paired_voices_keep_their_own_peaks():
    """DN2_PAIRS (a build option, off in the releases): a partner rendered ahead still leaves its own peak at its own
    turn, the same words as without pairs, and two held voices turned down keep playing"""
    alone, _ = _pair_run(())
    paired, ahead = _pair_run(("TB303",))
    assert ahead > 20, "the voices are paired"
    assert paired == alone
    assert all(word == peak and count == 0 for blk in paired[4:] for word, peak, count in blk)
