"""2026-12-22 (the User's DN2): ONESHOT and GRID voices on PLAY FWD LOOP ran on after their note, 6,000..10,000 cycles
each, silent under a closed AMP envelope; STOP STOP did not end them either (only PLAY FWD did). A sample voice now
ends when its slot rests (dnfw.perc.program.mnm_ages, docs/design/dsp-load/rest-rule.md): its track silent after the
AMP for 43 ms with stock's AMP envelope closed (a note-off and its release, or STOP STOP: stock closes the envelope).

Here the host model, PERC's entry pass then the sample voice, block by block; the chain after the voice is the test's:
AMP's level word (ENV, negated as stock keeps it) and a gain (VOL).
"""
from __future__ import annotations

import pytest

from dnfw.perc import live as PL
from dnfw.perc import machines as PM
from dnfw.perc import program as PP
from dnfw.perc.dsl import Prog, bits
from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import program as SP

FWD_LOOP = 80                                   # PLAY: REV, REV LOOP, FWD LOOP (64..95), FWD
LOOPED = ["ONESHOT", "GRID", "STRETCH", "WERP"]


class SampleTrack:
    """track 0 on the sample machine NAME, PLAY FWD LOOP, under a chain of the test's own"""

    def __init__(self, name: str):
        self.h = SL.Harness()
        self.h.defaults()
        self.h.set(SM.PLAY_REC, FWD_LOOP)
        self.h.tempo(120)
        self.mtype = SM.TYPE_OF[name]
        self.P = PL.layout()
        self.left = [0.0] * 32
        a = PM.FRAME + 148                       # the frame's type word of track 0, read by PERC's entry
        w = self.h.mem.get(a & ~3)
        self.h.mem.put(a & ~3, (w & 0xFFFF0000) | self.mtype)

    @property
    def count(self) -> int:
        return self.h.mem.get(PP.MNM_SCRATCH + PP.RESTS_OFF) & 0xFFFFFFFF

    @property
    def on(self) -> int:
        return self.h.mem.get(self.h.L.state + 4 * SP.V["on"]) & 0xFFFFFFFF

    def block(self, note: bool = False, env: float = 1.0, gain: float = 1.0) -> float:
        """one block: PERC's entry reads what the chain left, the voice renders, the chain's AMP (ENV) and GAIN
        follow. -> the voice's own peak"""
        mem = self.h.mem
        for i, x in enumerate(self.left):
            mem.put(SL.BUF + 4 * i, bits(x))
        mem.put(PP.BUFFERS, SL.BUF)
        mem.put(PP.TRIG_WORD, (1 << 16) if note else 0)
        p = Prog("run", mem=mem)
        p.spill = self.P.md.C["ash"]
        PP.mnm_ages(p, self.P)
        out = self.h.block(self.mtype, 60.0, note)
        mem.put(PP.AMP_LEVEL, bits(-env))
        self.left = [x * env * gain for x in out]
        return max(abs(x) for x in out)

    def run(self, n: int, **k) -> float:
        return max(self.block(**k) for _ in range(n))


def struck(name: str) -> SampleTrack:
    t = SampleTrack(name)
    t.block(note=True)
    assert t.run(40) > 1e-3, f"{name} sounds"
    return t


@pytest.mark.parametrize("name", LOOPED)
def test_a_looped_voice_ends_after_its_release(name):
    """the note let go, AMP's release down to closed: 64 quiet blocks later the voice ends and stays silent"""
    t = struck(name)
    for env in (0.5, 0.25, 0.1, 0.01):          # the release
        t.block(env=env)
    assert t.on, "still sounding during the release"
    t.run(PP.MNM_QUIET_BLOCKS + 2, env=0.0)
    assert t.count >= PP.MNM_REST_AT and t.on == 0
    assert t.run(40, env=0.0) == 0.0, "ended: renders silence"
    t.block(note=True)                          # the next note plays
    assert t.on and t.count == 0
    assert t.run(20) > 1e-3


@pytest.mark.parametrize("name", LOOPED)
def test_stop_stop_ends_every_looped_voice(name):
    """STOP STOP: stock closes the AMP envelope at once; the voice ends 43 ms later"""
    t = struck(name)
    t.run(PP.MNM_QUIET_BLOCKS + 2, env=0.0)
    assert t.on == 0 and t.run(10, env=0.0) == 0.0


def test_a_held_loop_turned_down_plays_on():
    """VOL 0 under an open envelope for longer than a pitched voice's slow rest (2,048 blocks, 1.37 s): only turned
    down, the loop is never ended (a sample slot has no md.voice peak: PERC's entry must not read it as ended)"""
    t = struck("ONESHOT")
    t.run(PP.MNM_REST_AT + 50, gain=0.0)
    assert t.count == 0 and t.on
    assert t.run(10) > 1e-3
