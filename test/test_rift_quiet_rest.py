"""The quiet rest of RIFT's genies (dnfw.rift.genie GenieCG.quiet_rest) under the rest rule of 2026-12-19
(docs/design/dsp-load/rest-rule.md): a released voice on a silent track rests, silent and nearly free, until its next note,
after 64 blocks with stock's AMP envelope closed; with the envelope open never while the voice itself sounds (its track is only
turned down), and after 64 x its machine's loud_step (1.4 s; SILT 0.34 s, SPALL 11 s) when it is itself quiet (a note still
swelling, the pause before a grain or a repeated stroke). A held one never rests."""
from __future__ import annotations

import dataclasses
import struct

import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift.own import CLEAN_BACK
from dnfw.rift.perc import program as PP

NAMES = tuple(n for n, e in GN.ENGINES.items() if not e.fx)      # (the FX machines: test_rift_fx_genie.py)
N = PP.MNM_QUIET_BLOCKS


def play(name: str, blocks: int, trigs=(1,), off: int | None = None, chain=None, slot: int = 13, env=None):
    """BLOCKS blocks on SLOT, notes at TRIGS, the note-off at OFF; CHAIN(block) the level the track's chain leaves in the
    slot's buffer (None: the voice's own sound); ENV(block) stock's AMP envelope (None: open to the note-off, then closed) -> (each block's `on` word, or for an engine that strikes a block after
    its trig `pending`; its steps; its own peak)"""
    g = B.GenieDsp(name)
    e = GN.ENGINES[name]
    life = [g.L.state + e.stride * slot + 4 * e.program.VOICE[x] for x in ("on", *([e.late] if e.late else ()))]
    if name == "SILT":                         # its lines cleared already (else a note waits 24 blocks for them)
        g.mem.put(g.L.state + e.stride * (slot + 1) - 4 * CLEAN_BACK, 0xFFFFFFFF)
    ons, steps, own = [], [], []
    for k in range(blocks):
        f = B.Frame()
        f.slot(slot, GN.ENGINES[name].program.TYPE, B.rides(name), B.words(name, B.panel(name)), 60.0, k in trigs)
        if k == off:
            f.half(36, 1 << slot)
        level = env(k) if env is not None else float(off is None or k <= off)
        g.mem.put(GN.AMP_LEVEL + GN.AMP_STRIDE * slot, _bits(-level))
        own.append(float(abs(g.block(f, [slot])[slot]).max()))
        ons.append(int(any(g.mem.get(a) for a in life)))
        steps.append(g.steps)
        if chain is not None:
            for j in range(32):
                g.mem.put(B.BUF0 + 128 * slot + 4 * j, _bits(chain(k)))
    return ons, steps, own


def _bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("off", (2, 4))                # (2: the block after the trig, ORGAN's strike)
def test_a_released_voice_rests_under_a_closed_amp(name, off):
    """64 blocks after the note-off, whatever the voice itself does; or its engine has ended it before"""
    ons, steps, own = play(name, 3 * N, off=off, chain=lambda k: 0.0)
    first, want = ons.index(0, 1), off + N
    assert first == want or (first < want and own[first - 1] < 1e-3)
    assert not any(ons[first:]) and max(steps[first + 1:]) < min(steps[2:first]) / 5


@pytest.mark.parametrize("name", NAMES)
def test_a_released_note_turned_down_comes_back(name):
    """VOL at 0 for 1.5 N blocks in a long release, the envelope open: while the voice itself sounds it does not rest, and it
    plays on as if the track had never been turned down. (Before: cut 43 ms into it.)"""
    down = range(8, 8 + 3 * N // 2)
    free = play(name, 2 * N, off=4, chain=lambda k: 0.5, env=lambda k: 1.0)
    got = play(name, 2 * N, off=4, chain=lambda k: 0.0 if k in down else 0.5, env=lambda k: 1.0)
    assert max(free[2][4:8]) > GN.OWN_LOUD
    assert got[2] == free[2] and got[0] == free[0]


# panels whose note the rest cut before 2026-12-19: after the note-off 64 blocks in a row under 2^-16, then sound again (DN2-Rift's
# model, 900 panels at random): (the machine, its knobs, the note, the velocity, the sound's peak after the pause)
PAUSES = [
    ("SPALL", [127, 40, 56, 40, 90, 30, 0, 100, 64, 30, 0, 60, 96, 60, 20, 80], 72.0, 1, 0.45),
    ("SPALL", [16, 40, 56, 40, 90, 30, 0, 100, 64, 30, 127, 60, 0, 60, 20, 0], 127.0, 1, 0.15),
    ("JUNCTION", [59, 47, 127, 114, 13, 59, 81, 60, 124, 33, 118, 32, 112, 122, 32, 40, 12, 111, 21, 76, 42, 125, 82, 21, 98, 120, 72,
                  98, 91, 72, 103, 90], 0.0, 127, 0.9),
    ("SILT", [32, 26, 9, 50, 35, 61, 17, 5, 29, 9, 38, 76, 65, 0, 89, 30, 4, 34, 104, 31, 45, 118, 113, 26, 65, 83, 84, 24, 81, 118,
              101, 94], 127.0, 1, 6e-4),
]


@pytest.mark.parametrize("name,kn,note,vel,peak", PAUSES, ids=[f"{x[0]}{k}" for k, x in enumerate(PAUSES)])
def test_a_note_is_safe_in_its_own_pause(monkeypatch, name, kn, note, vel, peak):
    """the genie on its own output = DN2-Rift's model without a rest, through the pause and the sound after it; with the
    rest as it was (every quiet block alike) the same comparison finds the cut"""
    monkeypatch.setattr(B.GenieDsp, "__init__", _open_amp(B.GenieDsp.__init__))

    def first_bad():
        return B.compare(name, lambda k: kn, {26: note}, 440, vel=vel, offs=(29,))
    first, top = first_bad()
    assert first is None and top > peak / 2
    monkeypatch.setitem(GN.ENGINES, name, dataclasses.replace(GN.ENGINES[name], loud_step=1))
    cut, _ = first_bad()
    assert cut is not None and 29 + N <= cut < 440


def _open_amp(init):
    def opened(self, *a, **k):
        init(self, *a, **k)
        for t in range(16):
            self.base[GN.AMP_LEVEL + GN.AMP_STRIDE * t] = _bits(-1.0)
    return opened


@pytest.mark.parametrize("name", NAMES)
def test_a_voice_quiet_for_good_rests_too(monkeypatch, name):
    """its own sound never loud, the track silent, the envelope open: the slow count (shortened here) still ends it"""
    monkeypatch.setattr(GN, "OWN_LOUD", 1e9)
    monkeypatch.setitem(GN.ENGINES, name, dataclasses.replace(GN.ENGINES[name], loud_step=2))
    ons, _, _ = play(name, 2 * N + 12, off=4, chain=lambda k: 0.0, env=lambda k: 1.0)
    assert ons.index(0, 1) <= 4 + 2 * N and not any(ons[4 + 2 * N:])


@pytest.mark.parametrize("name", NAMES)
def test_a_held_voice_never_rests_and_its_silence_costs_nothing(name):
    ons, steps, _ = play(name, N + 12, chain=lambda k: 0.0)
    assert all(ons[1:])
    loud, steps_loud, _ = play(name, N + 12, chain=lambda k: 0.5)
    assert all(loud[1:]) and steps == steps_loud       # a held voice never reads its buffer


@pytest.mark.parametrize("name", NAMES)
def test_a_long_release_sounds_to_its_end(name):
    """the tail over -96 dB: no rest before the engine's own end; one loud block starts the count again"""
    def end(ons):
        return ons.index(0, 1) if 0 in ons[1:] else len(ons)
    free = play(name, 3 * N, off=4, chain=lambda k: 0.5)[0]
    assert play(name, 3 * N, off=4, chain=lambda k: -2.0 ** -15)[0] == free
    ons, _, _ = play(name, 3 * N, off=4, chain=lambda k: 0.1 if k == 40 else 0.0)
    assert end(ons) == min(end(free), 41 + N)                     # (block 41 hears block 40's sound)


@pytest.mark.parametrize("name", NAMES)
def test_a_new_note_wakes_it_and_wins_over_a_note_off(name):
    again = 3 * N
    ons, _, _ = play(name, again + 20, trigs=(1, again), off=4, chain=lambda k: 0.0)
    assert ons[again - 1] == 0 and all(ons[again:])
    assert all(play(name, N + 12, trigs=(1, 4), off=4, chain=lambda k: 0.0)[0][1:])
