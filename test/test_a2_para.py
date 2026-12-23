"""PARA as one voice (dnfw.engines.analog2.para, 2026-11-16, the User: "one bigger voice") in the model (the program
the SHARC runs): the chord on ONE slot, its joined notes in the ColdFire's row (csrc/para/one.c, here written into the
rows, since 2026-11-17 in the voice's own frame words as csrc/para/one.c pv_out writes them), each rendered from a pool block (a shadow) inside the leader's voice.

- A chord is its notes' post-drive halves (oscillators, noise, drive per note), added at full level to the leader's
  after its drive, then the leader's shared stage (ANALOG 2: its output, no filter of its own since 2026-12-20; JUNO: its
  ladder and knee): bit for bit against that sum made from today's own pieces (the
  engine with its shared stage taken out on each joined note, run alone at the leader's pitch plus its offset, its
  halves added to an unchanged leader's).
- PARA off, and a chord of one, play as today, bit for bit; no shadow, no role.
- A dropped place fades out over FADE_HALVES halves and its block is freed; a new note on the slot (a new chord)
  frees the old chord's blocks and waits for a new row (the row still showing the old chord is not taken again).
- A note let go while others hold (2026-12-18) is a dropped one to the DSP: it stops alone, the first note's stereo side
  with it, the others keep their level.
- More places than the pool holds: the rest are left out (LOST), nothing else changes.
- The first block after a DSP load zeroes the rows (DDR keeps an earlier boot's).
"""

from __future__ import annotations

import math
import pathlib

import pytest

from dnfw.engines.analog2 import analog2 as A2
from dnfw.engines.analog2 import para as PARA
from dnfw.engines.juno import juno as J
from dnfw.md import core as MDK
from dnfw.md import voice as MDV
from dnfw.mnm import machines as MM
from dnfw.perc import live as PL
from dnfw.perc import machines as PM
from dnfw.perc import program as PP
from dnfw.perc.dsl import Prog, bits, flt

ROOT = pathlib.Path(__file__).resolve().parent.parent

# the engines PARA plays (para.ENGINES), each with its per-note step (the last before the shared stage) and its shared
# stage's steps (taken out on a member in the reference): ANALOG 2 drive | out (its filter until 2026-12-20); JUNO DCO |
# ladder, post
ENGINE = {"ANALOG2": (A2, "_drive", ("_out",)), "JUNO": (J, "_osc", ("_ladder", "_post"))}
ENGINES = tuple(e for e in ENGINE if e in MM.NAMES)   # (JUNO out of the build 2026-11-29 .. 12-04)
assert ENGINES == tuple(e for e in PARA.ENGINES if e in MM.NAMES)


def _type(engine):
    return next(t for t, k in PP.MNM_TYPES.items() if MM.NAMES[k] == engine)
BUFS = 0x00310000                       # slot u's 48 kHz buffer at BUFS + 0x100 u (the harness memory)
CHORD4 = {0: 60.0, 1: 64.0, 2: 67.0, 3: 71.0}


def _route(h, u, track):
    a = MDV.ROUTE + 4 * (u >> 1)
    w = h.mem.get(a)
    h.mem.put(a, (w & 0xFFFF) | (track << 16) if u & 1 else (w & 0xFFFF0000) | track)


def setup(slots, para, knobs=None, page2=None, track=0, engine="ANALOG2"):
    h = PL.Harness()
    h.words[h.L.md.C["fill"]] = MDK.Z_N
    for k, v in enumerate(A2.table_words()):
        h.words[A2.tables_at() + 4 * k] = bits(v)
    for u in slots:
        h.t = u
        mod = ENGINE[engine][0]
        h.set_mnm(_type(engine), list(knobs or mod.DEFAULTS))
        for (_r, slot, lo, top), x in zip(PM.FX_PARAMS, page2 or mod.DEFAULTS2):
            h._half(PM.frame_offset(slot), PL.knob_word(x, top, lo))
        h._half(PM.frame_offset(PARA.PARA_REC[1]), para << 8)
        _route(h, u, track)
    h.t = 0
    return h


def block(h, slots, notes, on=0, off=0, skip=(), closed=()):
    """one block: notes[u] in slot u's cell, ON / OFF the note-on and note-off masks -> ({u: 32 floats}, roles).
    SKIP: slots the frame guard refuses this block (not run; their buffer stays zero, as the guard's). CLOSED: slots
    whose DN2 AMP (the track chain's, after PERC) has closed: their buffer, which the next block's quiet test reads as
    "the block the chain left", is silence (2026-11-18)"""
    L = h.L
    for u in slots:
        h.mem.put(PP.NOTE_CELLS + 4 * u, bits(notes[u]))
        h.mem.put(PP.BUFFERS + 4 * u, BUFS + 0x100 * u)
        if u in skip:                    # the guard zeroes a refused voice's buffer; any other keeps its last
            for k in range(32):          # block (a voice writes its whole block): the quiet test reads it, as on the DSP
                h.mem.put(BUFS + 0x100 * u + 4 * k, bits(0.0))
    h.mem.put(PP.TRIG_WORD, (h.mem.get(PP.TRIG_WORD) & 0xFFFF) | (on << 16))
    w = h.mem.get(PM.FRAME + PARA.NOTE_OFF)
    h.mem.put(PM.FRAME + PARA.NOTE_OFF, (w & 0xFFFF0000) | off)
    h.mem.put(L.C["mcost"], 0)
    p = Prog("run", mem=h.mem)
    p.spill = L.md.C["ash"]
    PP.mnm_ages(p, L)
    PP.para_prepass(p, L)
    for u in [h.mem.get(L.md.mnm.scratch + PP.ORDER_OFF + 4 * k) for k in range(16)]:
        if u in slots and u not in skip:
            PP.run_voice(L, None, u, mem=h.mem)
    roles = {u: h.mem.get(PARA.ROLE + 4 * u) for u in slots}
    out = {u: [h.mem.get(BUFS + 0x100 * u + 4 * k) for k in range(32)] for u in slots}
    for u in closed:
        for k in range(32):
            h.mem.put(BUFS + 0x100 * u + 4 * k, bits(0.0))
    return out, roles


def role_of(r):
    return r >> PARA.ROLE_SHIFT


def reference(notes, lead, members, blocks, engine="ANALOG2"):
    """the chord from today's pieces: each member's engine with its shared stage taken out, its per-note halves
    (after its per-note step) captured in order; the leader's engine, unchanged but for that step, adding them one
    member at a time"""
    mod, per_note, shared = ENGINE[engine]
    orig = {n: getattr(mod, n) for n in (per_note,) + shared}
    cap, ptr = 0x00F00000, 0x00EFFFFC
    caps_at = {u: 0x00F10000 + 0x1000 * k for k, u in enumerate(members)}

    def harness():
        return setup([0], 0, engine=engine)

    def copy_out(p, L):
        orig[per_note](p, L)
        p.ld(8, L.W[A2.WN["bv"]])
        p.seti(0, 8)
        p.ld(8, ptr)
        p.seti(1, 8)
        p.loop_r(11, A2.M.N, lambda: (p.ldpost(1, 0), p.stpost(1, 1)))
        p.geti(8, 1)
        p.st(ptr, 8)

    def add_in(p, L):
        orig[per_note](p, L)
        for u in members:
            p.ld(8, L.W[A2.WN["bv"]])
            p.seti(0, 8)
            p.ld(8, caps_at[u] - 4)
            p.seti(1, 8)

            def one():
                p.ldi(1, 0, 0)
                p.ldpost(2, 1)
                p.fop(1, 1, "+", 2)
                p.stpost(0, 1)
            p.loop_r(11, A2.M.N, one)
            p.geti(8, 1)
            p.st(caps_at[u] - 4, 8)

    def leader_out(p, L):
        # (2026-12-20, the User: "PARA sum x0.75") the leader of a chord: b = 1.5 b (analog2._out), 2 b then x 0.75 here
        # (2 b exact: one rounding either way, bit for bit)
        orig["_out"](p, L)
        p.ld(8, L.W[A2.WN["bv"]])
        p.seti(0, 8)
        p.fconst(13, A2.PARA_SUM_GAIN)

        def one():
            p.ldi(1, 0, 0)
            p.fop(1, 1, "*", 13)
            p.stpost(0, 1)
        p.loop_r(11, A2.M.N, one)

    def patch(per, nothing):
        setattr(mod, per_note, per)
        for n in shared:
            lead = leader_out if engine == "ANALOG2" and n == "_out" else orig[n]
            setattr(mod, n, (lambda p, L, *a, **k: None) if nothing else lead)
    hs = {u: harness() for u in [lead] + members}
    out = []
    try:
        for b in range(blocks):
            for u in members:
                patch(copy_out, True)
                hs[u].mem.put(ptr, cap)
                hs[u].block(note=notes[u], trig=b == 0)
                n = (hs[u].mem.get(ptr) - cap) // 4
                hs[lead].mem.put(caps_at[u] - 4, caps_at[u])
                for k in range(n):
                    hs[lead].mem.put(caps_at[u] + 4 * k, hs[u].mem.get(cap + 4 * k))
            patch(add_in, False)
            out.append([bits(x) for x in hs[lead].block(note=notes[lead], trig=b == 0)])
    finally:
        for n, f in orig.items():
            setattr(mod, n, f)
    return out



def write_row(h, s, places, seq=1, live=True, lead_note=60):
    """slot S's row (one.h): PLACES {k: (offset, sounding, place seq)} (k 0 the leader's own note)"""
    hw = [0] * (2 * PARA.row_words())
    hw[0] = (0x8000 if live else 0) | (seq << 8) | (lead_note & 0x7F)
    for k, (off, sounding, q) in places.items():
        hw[1 + k] = (off & 0xFF) | 0x100 | (PARA.P_SOUND if sounding else 0) | PARA.P_USED | (q << 12)
    t = h.t                                  # (2026-11-17) in the voice's own frame words, as csrc/para/one.c pv_out
    h.t = s
    for i, x in enumerate(hw):
        h._half(PM.frame_offset(PARA.ROW_SLOT + i), x)
    h.t = t


def ready(h):
    """the DSP has run since its load (its first block zeroed the rows, the pool free): the ColdFire's rows come after"""
    h.mem.put(PARA.POOLP, PARA.POOL)
    h.mem.put(PARA.FREE, (1 << PARA.POOL_N) - 1)


CHORD = {0: (0, True, 1), 1: (4, True, 1), 2: (7, True, 1), 3: (11, True, 1)}   # 60: +4 +7 +11
LEAD = 3


def chord_run(engine, blocks, rows=None, para=3, extra=()):
    """slot LEAD on ENGINE, note 60 on at block 0; ROWS {block: places} written before that block's pass ->
    [({u: 32 words}, roles)]"""
    slots = [LEAD, *extra]
    h = setup(slots, para=para, engine=engine)
    ready(h)
    out = []
    for b in range(blocks):
        if rows and b in rows:
            write_row(h, LEAD, rows[b])
        out.append(block(h, slots, {u: 60.0 for u in slots}, on=(1 << LEAD) if b == 0 else 0))
    return h, out


@pytest.mark.parametrize("engine", ENGINES)
def test_a_chord_on_one_slot_is_its_notes_halves_under_the_leaders_shared_stage(engine):
    h, out = chord_run(engine, 24, rows={0: CHORD})
    assert role_of(out[0][1][LEAD]) == PARA.LEADER
    want = reference({LEAD: 60.0, 10: 64.0, 11: 67.0, 12: 71.0}, LEAD, [10, 11, 12], len(out), engine)
    assert [o[LEAD] for o, _r in out] == want
    assert max(abs(flt(w)) for o, _r in out for w in o[LEAD]) > 0.5
    assert h.mem.get(PARA.FREE) == (1 << PARA.POOL_N) - 1 - 0b111 and h.mem.get(PARA.LOST) == 0


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("late", [1, 3])
def test_the_chords_row_after_the_note_on_still_makes_the_chord(engine, late):
    # 2026-11-17 (v0.57.1 on the unit: only the chord's lowest note sounded): the TDM link brought the chord's row a
    # period or more after the leader's note-on frame, so at the note-on the slot's row showed no chord, its chord word
    # was zeroed and it was never looked at again. The row now rides in the voice's own frame (the same frame as the
    # note-on); should it ever come later, the slot stays watched until it does
    h, out = chord_run(engine, late + 8, rows={late: CHORD})
    assert role_of(out[late][1][LEAD]) == PARA.LEADER
    assert h.mem.get(PARA.FREE) == (1 << PARA.POOL_N) - 1 - 0b111 and h.mem.get(PARA.LOST) == 0


def test_the_row_is_read_from_the_voices_own_frame_words():
    # 2026-11-17 (the User: one voice, its pitches with it): the pass copies a looked-at slot's frame words ROW_SLOT..+11
    # into its row; none of our machines reads those frame slots (FM TONE's)
    used = {PM.TYPE_REC[1], PM.VEL_SLOT} | {x[1] for x in PM.PARAMS + PM.FX_PARAMS + PM.P3_RECS}
    assert not used & set(range(PARA.ROW_SLOT, PARA.ROW_SLOT + 2 * PARA.row_words()))
    one = (ROOT / "csrc/para/one.c").read_text()
    assert "#define PV_ROW_SLOT 50u" in one and PARA.ROW_SLOT == 50
    # (2026-12-14) pv_out is the last writer of those words: at the end of mod_eval, after the LFO evaluator, the
    # matrix's routes and the slides (sl_smooth runs before mod_eval); scripts/emu_pararow.py checks it on the build
    hooks = (ROOT / "csrc/modulation/hooks.S").read_text()
    body = hooks[hooks.index("\nmod_eval:"):]
    body = body[:body.index(".globl", 1)]                               # mod_eval alone
    calls = [ln.split()[1] for ln in body.splitlines() if ln.split()[:1] == ["jsr"]]
    assert calls.index("mx_eval") < calls.index("pv_out") < calls.index("smp_lfo_fix"), calls
    assert "pv_out(OUT)" not in (ROOT / "csrc/slides/slide.c").read_text()
    assert "pv_row" not in (ROOT / "csrc/sampler/link.c").read_text()


@pytest.mark.parametrize("engine", ENGINES)
def test_para_off_and_a_chord_of_one_play_as_today(engine):
    _h, on = chord_run(engine, 16, rows={0: {0: (0, True, 1)}})
    _h, off = chord_run(engine, 16, para=0)
    _h, bare = chord_run(engine, 16)
    for (x, rx), (y, ry), (z, _rz) in zip(on, off, bare):
        assert x[LEAD] == y[LEAD] == z[LEAD] and role_of(rx[LEAD]) == 0 and role_of(ry[LEAD]) == 0


@pytest.mark.parametrize("engine", ENGINES)
def test_a_dropped_place_fades_out_and_frees_its_block(engine):
    dropped = dict(CHORD)
    dropped[1] = (4, False, 1)
    h, out = chord_run(engine, 30, rows={0: CHORD, 12: dropped})
    assert h.mem.get(PARA.FREE) == (1 << PARA.POOL_N) - 1 - 0b110        # block 0 (place 1) back
    x = [flt(w) for o, _r in out[8:20] for w in o[LEAD]]
    steady = [flt(w) for o, _r in out[4:12] for w in o[LEAD]]
    jump = max(abs(x[k] - x[k - 1]) for k in range(1, len(x)))
    assert jump <= 1.5 * max(abs(steady[k] - steady[k - 1]) for k in range(1, len(steady)))


@pytest.mark.parametrize("engine", ENGINES)
def test_the_leaders_own_note_dropped_fades_and_the_chord_plays_on(engine):
    own_out = dict(CHORD)
    own_out[0] = (0, False, 1)
    h, out = chord_run(engine, 30, rows={0: CHORD, 12: own_out})
    r = out[-1][1][LEAD]
    assert role_of(r) == PARA.LEADER and (r >> PARA.FADE_SHIFT) & 7 == PARA.FADE_OUT
    assert max(abs(flt(w)) for w in out[-1][0][LEAD]) > 0.05


def _levels(out, notes, first):
    """each of NOTES' level in the leader's render from block FIRST on (Hann-windowed, at its fundamental)"""
    x = [flt(w) for o, _r in out[first:] for w in o[LEAD]]
    n = len(x)
    got = {}
    for m in notes:
        w = 2 * math.pi * 440.0 * 2 ** ((m - 69) / 12) / 48000
        re, im = (sum(v * (0.5 - 0.5 * math.cos(2 * math.pi * k / (n - 1))) * f(w * k) for k, v in enumerate(x))
                  for f in (math.cos, math.sin))
        got[m] = math.hypot(re, im) / n
    return got


@pytest.mark.parametrize("gone", [0, 1, 2])
@pytest.mark.parametrize("engine", ENGINES)
def test_a_note_let_go_stops_alone_and_the_others_keep_their_level(engine, gone):
    # 2026-12-18 (the User: a note let go stops while the others go on): csrc/para/one.c takes its SOUND, as a dropped
    # note's; C, E, G with each in turn gone, the first note (the leader's own) too
    three = {0: (0, True, 1), 1: (4, True, 1), 2: (7, True, 1)}
    less = {**three, gone: (three[gone][0], False, 1)}
    notes = [60 + off for off, _s, _q in three.values()]
    _h, held = chord_run(engine, 90, rows={0: three})
    _h, out = chord_run(engine, 90, rows={0: three, 10: less})
    a, b = _levels(held, notes, 24), _levels(out, notes, 24)
    for k, m in enumerate(notes):
        assert b[m] < 0.05 * a[m] if k == gone else 0.7 * a[m] < b[m] < 1.5 * a[m], (m, a, b)


def test_the_first_notes_side_goes_with_it():
    # 2026-12-18: ANALOG 2's stereo side (SWRM's copies spread by WDTH) is the first note's alone and does not go through
    # its fade: let go, it would have played on beside the chord. It fades over the same 6 halves, then there is none
    # (its flag 0: dnfw.inserts.post.beat adds nothing). Every 12th block renders nothing (the engine's stream is 44.1 kHz:
    # blocks 1, 13): the row changes at 14
    from dnfw.perc import live as PL
    p2 = list(A2.DEFAULTS2)
    p2[0] = 127                                                          # SWRM: six copies

    def run(drop):
        h = setup([LEAD], para=3, page2=p2)
        h.t = LEAD
        h._half(PM.frame_offset(PM.TYPE_REC[1]), PL.knob_word(127, 127, 0))     # WDTH
        h.t = 0
        ready(h)
        base = A2.SIDE_L2 + A2.SIDE_STRIDE * LEAD
        sides = []
        for b in range(24):
            if b in (0, 14):
                write_row(h, LEAD, {**CHORD, 0: (0, not (b and drop), 1)})
            h.mem.put(base + 4 * 33, bits(0.0))                          # (the post-pan pass clears the flag each block)
            block(h, [LEAD], {LEAD: 60.0}, on=(1 << LEAD) if b == 0 else 0)
            sides.append((flt(h.mem.get(base + 4 * 33)), [flt(h.mem.get(base + 4 * k)) for k in range(32)]))
        return sides
    held, gone = run(False), run(True)
    assert all(f == 1.0 and max(map(abs, s)) > 0.01 for b, (f, s) in enumerate(held) if b > 1 and b % 12 != 1)
    assert gone[:14] == held[:14]
    n = 16 * PARA.FADE_HALVES
    for b in range(14, 14 + PARA.FADE_HALVES // 2):
        assert gone[b][0] == 1.0
        for k, (x, y) in enumerate(zip(gone[b][1], held[b][1])):
            assert x == pytest.approx(y * (1 - (32 * (b - 14) + k + 1) / n), abs=1e-5), (b, k)
    assert all(f == 0.0 for f, _s in gone[14 + PARA.FADE_HALVES // 2:])


@pytest.mark.parametrize("engine", ENGINES)
def test_a_new_note_on_the_slot_waits_for_a_new_chord(engine):
    slots = [LEAD]
    h = setup(slots, para=3, engine=engine)
    ready(h)
    write_row(h, LEAD, CHORD)
    for b in range(12):
        block(h, slots, {LEAD: 60.0}, on=(1 << LEAD) if b == 0 else 0)
    o, r = block(h, slots, {LEAD: 62.0}, on=1 << LEAD)                  # a new note: the row still the old chord
    for b in range(10):                                                   # its shadows fade out and go
        o, r = block(h, slots, {LEAD: 62.0})
    assert h.mem.get(PARA.FREE) == (1 << PARA.POOL_N) - 1 and role_of(r[LEAD]) == 0
    write_row(h, LEAD, {0: (0, True, 2), 1: (3, True, 2)}, seq=2)        # the new chord's row
    o, r = block(h, slots, {LEAD: 62.0})
    assert role_of(r[LEAD]) == PARA.LEADER and h.mem.get(PARA.FREE) == (1 << PARA.POOL_N) - 2


@pytest.mark.parametrize("engine", ENGINES)
def test_more_places_than_the_pool_are_left_out(engine):
    """(2026-11-25: 32 blocks in two banks, 16 until then; the ColdFire steals before this happens, csrc/para/one.c
    pool_room: here the DSP's own rule when it does, a place without a block is left out, nothing breaks)"""
    slots = [1, 2, 3, 4, 5]
    h = setup(slots, para=3, engine=engine)
    ready(h)
    full = {k: (k, True, 1) for k in range(PARA.PLACES)}
    for s in slots:
        write_row(h, s, full)
    for b in range(6):
        o, r = block(h, slots, {s: 50.0 + s for s in slots}, on=0b111110 if b == 0 else 0)
    assert h.mem.get(PARA.FREE) == 0 and h.mem.get(PARA.LOST) > 0
    # the slots in order: slots 1..3 take 9 blocks each, slot 4 the other 5 (some in each bank), slot 5 none (it
    # plays its own note alone)
    assert PARA.POOL_N == 32 and [role_of(r[s]) for s in slots] == [PARA.LEADER] * 4 + [0]
    assert all(abs(flt(w)) < 8.0 for s in slots for w in o[s])


@pytest.mark.parametrize("engine", ENGINES)
def test_chord_after_chord_each_released_to_rest_renders_every_member(engine):
    """2026-11-18 (v0.59.2 on the unit: chords played fewer notes than the keys held; every member joined and held on
    the ColdFire, the slot's DSP cost the same for 1 and 5 notes): 24 chords of 3..6 notes, each on the next of 8
    slots as stock's allocator hands them out, each held, let go (the frame's note-off), its DN2 AMP closed, the voice
    left to rest (MNM_QUIET_BLOCKS of silence: no render at all), then its row ended by the ColdFire (csrc/para/one.c:
    once the DSP reports the slot quiet). Every chord's every joined note has a shadow while held, none is LOST, and
    the pool is whole between chords. Until the fix a shadow's fade moved on only in its leader's render: a resting
    leader never moved it, so its block stayed taken until that slot's next note, and the pool ran dry"""
    slots = list(range(8))
    h = setup(slots, para=3, engine=engine)
    ready(h)
    full = (1 << PARA.POOL_N) - 1
    lost0 = h.mem.get(PARA.LOST)
    notes = {u: 60.0 for u in slots}
    seen = []
    for i in range(24):
        u, n, seq = i % 8, 3 + i % 4, 1 + (i // 8) % 15                 # 3, 4, 5, 6 notes; a new seq on the slot
        rests = h.L.md.mnm.scratch + PP.RESTS_OFF + 4 * u
        write_row(h, u, {k: (2 * k + i % 3, True, seq) for k in range(n)}, seq=seq)
        others = [x for x in slots if x != u]
        for b in range(8):
            block(h, slots, notes, on=(1 << u) if b == 0 else 0, closed=others)
        own = h.mem.get(PARA.OWN + 4 * u)
        block(h, slots, notes, off=1 << u, closed=slots)                  # let go; the AMP closes
        quiet = 0
        while h.mem.get(rests) < PP.MNM_REST_AT and quiet < 4 * PP.MNM_QUIET_BLOCKS:
            block(h, slots, notes, closed=slots)
            quiet += 1
        block(h, slots, notes, closed=slots)                              # (resting)
        write_row(h, u, {}, live=False)                                   # the ColdFire ends the chord: its row zero
        for _ in range(12):
            block(h, slots, notes, closed=slots)
        seen.append((u, n, bin(own).count("1"), h.mem.get(rests), h.mem.get(PARA.FREE)))
    assert all(r >= PP.MNM_REST_AT for *_x, r, _f in seen), f"the voice rests between chords: {seen}"
    assert all(o == n - 1 for _u, n, o, _r, _f in seen), f"every member a shadow (slot, notes, shadows, rests, free): {seen}"
    assert all(f == full for *_x, f in seen) and h.mem.get(PARA.LOST) == lost0, f"the pool whole: {seen}"


def test_the_first_block_zeroes_the_rows():
    h = setup([LEAD], para=3)
    for j in range(16 * PARA.row_words()):
        h.mem.put(PARA.rows() + 4 * j, 0xDEADBEEF)
    block(h, [LEAD], {LEAD: 60.0})
    assert all(h.mem.get(PARA.rows() + 4 * j) == 0 for j in range(16 * PARA.row_words()))
    assert h.mem.get(PARA.FREE) == (1 << PARA.POOL_N) - 1


def test_the_pool_is_found_where_the_loader_put_it_and_forgotten_when_its_lamp_leaves():
    """2026-12-18 (the DSP room, option 4): the shadows' 32 KB are an area of ANALOG 2's and JUNO's lamps. The pass takes
    its place from the loader's slots when one goes LIVE, and with none LIVE neither reads nor writes there: it is another
    lamp's memory"""
    from dnfw.waverider import loader as LD, lou
    a2, juno = (LD.lookup_dm(t) for t in PARA.types())
    other, full = 0x200C0000, (1 << PARA.POOL_N) - 1
    h, _out = chord_run("ANALOG2", 4, rows={0: CHORD})
    assert h.mem.get(PARA.POOLP) == PARA.POOL and h.mem.get(PARA.FREE) == full - 0b111
    h.mem.put(juno, 4)                                         # JUNO's lamp leaves: the grant stays ANALOG 2's
    block(h, [LEAD], {LEAD: 60.0})
    assert h.mem.get(PARA.POOLP) == PARA.POOL and h.mem.get(PARA.FREE) == full - 0b111
    h.mem.put(a2, 4)                                           # ANALOG 2's too: the memory is given to another lamp
    for k in range(PARA.POOL_BYTES // 4):
        h.mem.put(PARA.POOL + 4 * k, 0xA5A50000 + k)
    p = Prog("run", mem=h.mem)
    PP.para_prepass(p, h.L)
    assert h.mem.get(PARA.POOLP) == 0 and all(h.mem.get(PARA.ROLE + 4 * k) == 0 for k in range(48))
    assert h.mem.get(PARA.WATCH) == 0
    write_row(h, LEAD, CHORD, seq=2)
    h.mem.put(PP.TRIG_WORD, 1 << (16 + LEAD))                  # a note-on with a chord's row: no shadow
    PP.para_prepass(Prog("run", mem=h.mem), h.L)
    assert all(h.mem.get(PARA.POOL + 4 * k) == 0xA5A50000 + k for k in range(PARA.POOL_BYTES // 4))
    h.words.clear()
    for at, w in PARA.live_words(other).items():               # LIVE again, at another place
        h.mem.put(at, w)
    write_row(h, LEAD, CHORD, seq=3)
    out = [block(h, [LEAD], {LEAD: 60.0}, on=(1 << LEAD) if b == 0 else 0) for b in range(3)]
    assert h.mem.get(PARA.POOLP) == other and role_of(out[-1][1][LEAD]) == PARA.LEADER
    assert h.mem.get(PARA.FREE) == full - 0b111 and h.mem.get(other + 4 * PARA.META) & PARA.M_USE
    assert all(h.mem.get(PARA.POOL + 4 * k) == 0xA5A50000 + k for k in range(PARA.POOL_BYTES // 4))


def test_no_place_in_the_loaders_slots_is_no_pool():
    """the type's word says LIVE but no slot holds it (a block between the loader's two writes): no chord, nothing at 0"""
    from dnfw.waverider import lou
    h = setup([LEAD], para=3)
    for s in range(lou.SLOTS):
        h.mem.put(lou.slot_ddr(s), lou.S_LOADING)
    write_row(h, LEAD, CHORD)
    _o, roles = block(h, [LEAD], {LEAD: 60.0}, on=1 << LEAD)
    assert h.mem.get(PARA.POOLP) == 0 and role_of(roles[LEAD]) == 0


@pytest.mark.parametrize("name", ["ROLE", "CSEQ", "OWN", "RROLE", "POOLP", "FREE", "LOST", "SH_N", "SH_NOTE", "WATCH"])
def test_the_words_fit_the_area(name):
    at = getattr(PARA, name)
    assert PARA.AREA <= at < PARA.AREA + 4 * PARA.WORDS
    assert PARA.WATCH + 4 == PARA.AREA + 4 * PARA.WORDS


@pytest.mark.parametrize("ended", [True, False])
@pytest.mark.parametrize("engine", ENGINES)
def test_chords_numbered_as_the_coldfire_does_each_get_their_joined_note(engine, ended):
    # 2026-12-18 (the DN2: in every 16th chord the joined note was missing for its whole length): the chord's number went
    # 0..15, and once a chord has ended (its row 0) the DSP's CSEQ is 0: a chord numbered 0 after the next note-on was
    # taken for the one before, never adopted. csrc/para/one.c start() gives 1..15 (emu_para_onevoice.py 37 checks that;
    # this is the DSP's side); here 34 chords with those numbers, the joined note's through all 16, each ended before the
    # next or still live at it
    h = setup([LEAD], para=3, engine=engine)
    ready(h)
    for i in range(34):
        chord, place = i % 15 + 1, i & 15
        write_row(h, LEAD, {0: (0, True, place)}, seq=chord)
        block(h, [LEAD], {LEAD: 60.0}, on=1 << LEAD)
        write_row(h, LEAD, {0: (0, True, place), 1: (4, True, place)}, seq=chord)
        block(h, [LEAD], {LEAD: 60.0})
        assert h.mem.get(PARA.CSEQ + 4 * LEAD) == PARA.C_VALID | chord, i
        playing = [m for m in (h.mem.get(PARA.block_at(b) + 4 * PARA.META) for b in range(PARA.POOL_N))
                   if m & PARA.M_USE and not m >> PARA.M_FADE & 7]
        assert len(playing) == 1, (i, [hex(m) for m in playing])
        assert (playing[0] >> PARA.M_CSEQ & 15, playing[0] >> PARA.M_PSEQ & 15) == (chord, place)
        if ended:
            write_row(h, LEAD, {}, seq=0, live=False, lead_note=0)
            block(h, [LEAD], {LEAD: 60.0})
            assert h.mem.get(PARA.CSEQ + 4 * LEAD) == 0
    assert h.mem.get(PARA.LOST) == 0


@pytest.mark.parametrize("engine", ENGINES)
def test_a_held_chord_turned_down_keeps_playing_with_its_first_note_let_go(engine):
    """2026-12-19 (the rest rule, docs/design/dsp-load/rest-rule.md): VOL at 0 under a held chord whose first note has been
    let go. The leader's own note is out, its chord is not: its voice's peak is the chord's (the members are added before
    its filter), so the slot never counts towards a rest, and the chord is there when VOL comes back"""
    h = setup([LEAD], para=3, engine=engine)
    ready(h)
    peak = h.L.md.state + 1024 * LEAD + 4 * MDK.VW["peak"]
    count = h.L.md.mnm.scratch + PP.RESTS_OFF + 4 * LEAD
    let_go = {0: (0, False, 1), **{k: v for k, v in CHORD.items() if k}}
    for b in range(120):
        if b in (0, 10):
            write_row(h, LEAD, CHORD if b == 0 else let_go)
        h.mem.put(PP.AMP_LEVEL + PP.AMP_STRIDE * LEAD, bits(-1.0))       # its AMP envelope open all along
        down = b >= 12
        out, _roles = block(h, [LEAD], {LEAD: 60.0}, on=(1 << LEAD) if b == 0 else 0, closed=[LEAD] if down else ())
        if b > 20:
            assert h.mem.get(count) == 0 and flt(h.mem.get(peak)) > PP.MNM_QUIET_LEVEL, b
    assert max(abs(flt(x)) for x in out[LEAD]) > 1e-3
