"""CHORUS's reference model (RIFT v0.33): CONTACT's source and GAIN (dnfw.contact.live), the Monomachine's
CHORUS as kittito ported it (dnfw.mfx2.chorus, run in its own model on a memory of its own), then LEV. float32
after every operation, so the SHARC program (dnfw.chorus.program) is held to it bit for bit.

**The source.** As CONTACT's: SRC IN (L and R averaged), IN L, IN R, or T1..T16 (that track's block, SM.TRK_BUF);
the FX track's own track is never its source (x 0). x = (L cl + R cr) g, g = exp2f((GAIN - 96) x GK) (GAIN 0: off).

**The chorus.** Two 16-sample blocks of the Monomachine's CHORUS on x, mono (kittito's chans 1: the same
instructions as his stereo build's left side), at the track blocks' scale (CH.LEVEL); its eight cells DEL DEP SPD
MIX FB, WID 127, LP, INP 64. Its state and line are the track's, set up on its first block (c = x1 = -1, base =
DEL x -7.75 r, the rest zero) and, with TRIG ON, a note restarts its sweep. Then x LEV x 1.27 / 127.
"""
from __future__ import annotations

import numpy as np

from ..contact import live as CL
from ..mfx2 import chorus as CH
from ..organ.live import F, exp2f
from ..perc.dsl import Mem, Prog, bits, f32, flt

BLOCK = 32
PAGE1 = ("SRC", "GAIN", "DEL", "DEP", "SPD", "MIX", "FB", "LEV")
PAGE2 = ("LP", "TRIG", "U3", "U4", "U5", "U6", "U7", "U8")
CONTROLS = PAGE1 + PAGE2
NSRC = CL.NSRC
INV127 = CL.INV127
GK = CL.GK
LEVK = CL.LEVK
R = 48000.0 / CH.MNM_RATE

# a memory of the model's own (any addresses: the chorus's arithmetic does not depend on them)
_SCR, _TAB, _STATE, _LINE, _BUF = 0x100000, 0x110000, 0x102000, 0x200000, 0x300000


def option(k: int, n: int) -> int:
    return CL.option(k, n)


class Voice:
    """one track's chorus: its state, its line and its memory"""

    def __init__(self):
        self.mem = Mem()
        self.L = CH.Layout(_SCR, _TAB, 48000.0, chans=1, level=CH.LEVEL)
        from . import program as CP_
        for i, w in enumerate(CP_.lpk_words()):
            self.mem.put(_TAB + 4 * i, w)
        self.mem.put(self.L.C["lineL"], _LINE)
        self.mem.put(self.L.C["lineR"], _LINE)
        self.up = False

    def block(self, k: dict, left, right, own_track: int, trig: bool, routed=(), deps=None):
        """one block: K the sixteen knobs (0..127), LEFT / RIGHT the source's 32 samples, OWN_TRACK the FX
        track's own, TRIG a note this block, DEPS (v0.49) the route's UP[16] (route.program.closure): SRC s is not read when
        OWN_TRACK is in UP[s] (a loop). -> 32 float32"""
        src = option(k["SRC"], NSRC)
        cl, cr = CL.coefficients(src)
        g = F(0.0) if int(k["GAIN"]) <= 0 else exp2f(F(F(F(k["GAIN"]) - F(96.0)) * GK))
        if src >= 3 and src - 3 == own_track:
            g = F(0.0)
        if src >= 3 and deps is not None and deps[src - 3] >> own_track & 1:   # RIFT v0.49: a loop (v0.47: any
            g = F(0.0)                           # track whose FX ran)
        x = [F(F(F(F(left[n]) * cl) + F(F(right[n]) * cr)) * g) for n in range(BLOCK)]
        if g == F(0.0):                          # (x 0: not read at all, +0 in, as the DSP: a NaN x 0 is NaN)
            x = [F(0.0)] * BLOCK
        from ..route import program as RP_      # RIFT v0.44: the tracks routed to it, x g, the lowest first
        x = [F(v) for v in RP_.fx_model(x, list(routed), g)]
        m, C = self.mem, self.L.C
        cells = (k["DEL"], k["DEP"], k["SPD"], k["MIX"], k["FB"], 127, k["LP"], 64)
        for j, v in enumerate(cells):
            m.put(C[f"P{j}"], bits(F(float(v))))
        # (RIFT v0.33: a state gone non-finite or past 2 sets the room up afresh, as the DSP)
        lpw = self.mem.get(_STATE + 4 * CH.S["lpL"]) or 0
        if ((lpw >> 23) & 0xFF) >= 128:
            self.up = False
        if not self.up:
            for w in range(CH.STATE_WORDS):
                m.put(_STATE + 4 * w, 0)
            for w in range(CH.N + 4):            # the line too (the DSP's track_init clears the whole room)
                m.put(_LINE + 4 * w, 0)
            m.put(_STATE + 4 * CH.S["c"], bits(F(-1.0)))
            m.put(_STATE + 4 * CH.S["x1"], bits(F(-1.0)))
            m.put(_STATE + 4 * CH.S["base"], bits(F(F(float(k["DEL"])) * F(-7.75 * R))))
            self.up = True
        if option(k["TRIG"], 2) and trig:
            m.put(_STATE + 4 * CH.S["c"], bits(F(-1.0)))
            m.put(_STATE + 4 * CH.S["x1"], bits(F(-1.0)))
            m.put(_STATE + 4 * CH.S["s"], bits(F(0.0)))
        for n in range(BLOCK):
            m.put(_BUF + 4 * n, bits(x[n]))
        p = Prog("run", mem=m)
        for half in (0, 1):
            p.i[2], p.i[0] = _STATE, _BUF + 64 * half
            CH.block(p, self.L)
        lev = F(F(F(k["LEV"]) * INV127) * LEVK)
        return np.array([F(flt(m.get(_BUF + 4 * n)) * lev) for n in range(BLOCK)], np.float32)


def clear_line(v: Voice) -> None:
    """RIFT v0.35: as the DSP's once_a_block after a gap in rendering: the line zero (the state kept)"""
    for w in range(CH.N + 4):
        v.mem.put(_LINE + 4 * w, 0)
