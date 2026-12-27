# SPDX-License-Identifier: AGPL-3.0-or-later
"""An ANALOG model on two lanes at once (docs/design/dsp-load/voice-chain.md, section 24): two mono voices of FILTER 2 with one model, or a
stereo voice's sides. In a build with the voice chain (DN2_CHAIN) only; without it no unit has any of this.

Each model's unit (program.unit_program) then has a second arm. Its caller (dnfw.filter2.analogs) writes two words of each lane at W[..]
(lane A's, then lane B's), the address of the block of pairs (a0 b0 a1 b1 ...) at BLOCK and 2 (the halves) at COUNT, and enters
wr_a2f_half as ever. The arm runs both halves on the block in dual-data mode and leaves COUNT 0. With no such lamp loaded
wr_a2f_half returns at once, as for one voice: the samples pass unfiltered.

The arithmetic is models.py's: the coefficients by its own functions, on words that are pairs here; a sample by the same scheduled
operations, each offset turned into its pair's (`Arm.pairs`). What a mono loop decides by a branch each lane decides by a conditional
compute here: the clip flags, and the SVF's knees (run when either lane needs one)."""

from __future__ import annotations

import re
from collections.abc import Callable

from ....perc import guard as G
from ....perc.dsl import Prog, bits, f32
from . import models as M, program as AP

HALVES = 2
# each model's own words, pairs. `cut0` (the SVF's: the cutoff the last block ended on) and `mode` are read before the word
# they share is written
OWN = {"SVF": ("gs", "k", "k0", "a1", "a2", "a3", "d1", "d2", "d3"),
       "LADR": ("k", "cin", "ota", "G", "t0", "H", "G4", "inv"),
       "DIOD": ("k", "cin", "gout", "gd", "t1", "t2", "ip1", "ip2", "ip3", "ip4", "h1", "h2", "h3", "h4", "gp2", "gp3", "t0", "inv"),
       "MS20": ("k", "G", "t0", "omG", "dn", "Gk")}
OWN["OTA"] = OWN["LADR"]
SHARED = ("res", "ge", "gA", "gB", "zp", "mode")                # (mode: read before the first of OWN's last word)
_AT = (AP.TABLES + 4 * len(M.table_layout(M.MODELS)[0]) + 7) & ~7
COUNT, BLOCK = _AT, _AT + 4
_WORDS = _AT + 8
_MOST = max(map(len, OWN.values()))
_MODE = len(SHARED) - 1 + _MOST - 1             # shares DIOD's last word
W = {n: _WORDS + 8 * k for k, n in enumerate(SHARED[:-1])}
W["mode"] = _WORDS + 8 * _MODE
W["cut0"] = _WORDS + 8 * (len(SHARED) - 1)      # OWN["SVF"][0]: gs
END = _WORDS + 8 * (len(SHARED) - 1 + _MOST)
assert END <= AP.SLOT_RET, f"the pairs' words end at {END:#x}, over a2f's return words"

# the frame below the block of pairs (dnfw.voicechain.pairs FRAME, free between its loops): I1 at its middle
FRAME_BYTES = 0xC0
_FRAME = FRAME_BYTES // 8


def _own(model: str) -> dict[str, int]:
    """model's words -> addresses (lane A's; lane B's right after)"""
    at = {n: W[n] for n in ("res", "ge", "gA", "gB", "zp")}
    return {**at, **{n: _WORDS + 8 * (len(SHARED) - 1 + k) for k, n in enumerate(OWN[model])}}


def _clean(p: Prog) -> None:
    """the DSL's memory of the registers is void (a constant it knows is lane A's alone, or the other way round)"""
    p.known.clear()
    p.ibias.clear()
    p._mg = p._mv = p._last_mv = None


def _simd(p: Prog, on: bool) -> None:
    p.e("BIT SET MODE1 0x200000;" if on else "BIT CLR MODE1 0x200000;")
    p.e("NOP;")
    _clean(p)


class Arm:
    """the arm of one model"""

    def __init__(self, p: Prog, model: str) -> None:
        self.p, self.model = p, model
        self.X = M.Ctx(AP.MSCRATCH, AP.TABLES, M.MODELS, hw=True)       # (T: where a2f's tables are)
        self.X.models = (model,)
        self.X.C = _own(model)
        self.mid = list(self.X.C.values())[len(self.X.C) // 2]          # I2 in a sample
        self.kc = [n for n, _v in M.KC[:7]]
        # the frame, pairs: the constants, the model's mix rows, the four states, the SVF's clip
        self.sets = 2 if model == "SVF" else 1
        self.table, self.wide = {"SVF": ("svf", 6), "DIOD": ("dmix", 5), "MS20": ("msmix", 4)}.get(model, ("lmix", 5))
        if model == "SVF":
            self.kc = ["k1", "k2"]
        self.rows = len(self.kc)
        self.states = self.rows + self.sets * self.wide
        self.hit = self.states + 4
        assert self.hit < _FRAME

    def at(self, k: int) -> int:
        """the frame's pair K, in words from I1"""
        return 2 * k - _FRAME

    # -- a sample's text: the mono one's, its offsets those of pairs
    def pairs(self, body: Callable[[], None]) -> None:
        p, start = self.p, len(self.p.lines)
        body()

        def word(m: re.Match) -> str:
            k, i = int(m.group(1)), int(m.group(2))
            if i == 0:
                assert k == 0
                return m.group(0)
            if i == 1:
                return f"DM({self.at(self.kc.index(M.KC[k][0]))}, I1)"
            if i == 2:
                return f"DM({(self.X.C[M.WORDS[k + M.X_MID]] - self.mid) // 4}, I2)"
            return f"DM({2 * k}, I3)"
        for n in range(start, len(p.lines)):
            ln = re.sub(r"DM\((-?\d+), I([0-3])\)", word, p.lines[n]).replace("DM(HIT, I1)", f"DM({self.at(self.hit)}, I1)")
            p.lines[n] = ln.replace("DM(I0, M6)", "DM(I0, M4)")
            assert "M6" not in p.lines[n] and "DM(0x" not in p.lines[n], p.lines[n]
        _clean(p)

    # -- the parts
    def run(self) -> None:
        p = self.p
        _clean(p)
        p.e(f"R0 = DM({BLOCK:#x});")
        p.e(f"R1 = {FRAME_BYTES // 2:#x};")
        p.e("R0 = R0 - R1;")
        p.e("I1 = R0;", "the frame")
        self._rows()
        self._states(True)
        _simd(p, True)
        for k, n in enumerate(self.kc):
            p.e(f"R0 = {bits(f32(M.kc_float(dict(M.KC)[n]))):#x};", n)
            p.e(f"DM({self.at(k)}, I1) = R0;")
        if self.model == "SVF":
            self._svf_start()
        _simd(p, False)
        p.e("M4 = 0x2;")
        M.mloop(p, COUNT, self._half)
        _clean(p)
        self._states(False)

    def _rows(self) -> None:
        """each lane's mix row (the SVF: and its second stage's), as pairs"""
        p = self.p
        base, width = self.X.T[self.table]
        for side in (0, 1):
            p.e(f"R0 = DM({W['mode'] + 4 * side:#x});")
            p.e(f"R8 = {base:#x};")
            for b in range(6):
                if width >> b & 1:
                    p.e(f"R2 = LSHIFT R0 BY {b};")
                    p.e("R8 = R8 + R2;")
            p.e("I2 = R8;")
            for s in range(self.sets):
                if s:
                    p.e(f"R8 = {base + 5 * width:#x};")
                    p.e("I2 = R8;")
                for k in range(self.wide):
                    p.e(f"R0 = DM({k}, I2);")
                    p.e(f"DM({self.at(self.rows + s * self.wide + k) + side}, I1) = R0;")

    def _states(self, load: bool) -> None:
        p = self.p
        for side in (0, 1):
            p.e(f"R0 = DM({W['zp'] + 4 * side:#x});")
            p.e("I2 = R0;")
            for k in range(4):
                if self.model == "MS20" and k == 2:
                    continue
                a, b = f"DM({k}, I2)", f"DM({self.at(self.states + k) + side}, I1)"
                p.e(f"R0 = {a if load else b};")
                p.e(f"{b if load else a} = R0;")

    def _half(self) -> None:
        p = self.p
        _clean(p)
        p.e(f"R0 = DM({BLOCK:#x});")
        p.e("I0 = R0;")
        p.e(f"R1 = {8 * M.N:#x};")
        p.e("R0 = R0 + R1;")
        p.e(f"DM({BLOCK:#x}) = R0;")
        _simd(p, True)
        p.e(f"R0 = DM({W['gA']:#x});")
        p.e(f"R1 = DM({W['gB']:#x});")
        p.e(f"DM({W['ge']:#x}) = R0;")
        p.e(f"DM({W['gA']:#x}) = R1;")
        if self.model == "SVF":
            self._svf()
        else:
            {"LADR": M.ladder_coefs, "OTA": M.ladder_coefs, "DIOD": M._diod_coefs, "MS20": M._ms20_coefs}[self.model](p, self.X)
            self._loop()

    def _point(self) -> None:
        """I2: the words a sample reads"""
        self.p.e(f"I2 = {self.mid:#x};")

    def _loop(self) -> None:
        """the 16 samples of a ladder, DIOD or MS20: the states and what the loop keeps in registers, the loop, the states"""
        p, C = self.p, self.X.C
        regs = {1: 0, 2: 1, 3: 3} if self.model == "MS20" else {1: 0, 2: 1, 3: 2, 4: 3}
        held = {"DIOD": {5: "gd"}, "MS20": {4: "G", 5: "t0", 6: "k"}}.get(self.model, {5: "G", 6: "H", 7: "k"})
        _simd(p, False)
        self._point()
        self._row_at(0)
        _simd(p, True)
        for r, k in regs.items():
            p.e(f"R{r} = DM({self.at(self.states + k)}, I1);")
        for r, n in held.items():
            p.e(f"R{r} = DM({C[n]:#x});", n)
        p.e(f"R10 = {M.N:#x};")
        p.e("R11 = 0x0;", "a lane's last clip")
        _clean(p)

        def sample() -> None:
            if self.model == "MS20":
                M._ms20_fast(p, M.ACC)
                return
            if self.model == "DIOD":
                M._diod_sample(p, self.X)
                p.stpost(0, 10)
                return
            M.ladder_sample(p, self.model == "OTA", M.ACC)
            p.stpost(0, 9)
        p.loop_hw(None, lambda: self.pairs(sample), cnt=10)
        for r, k in regs.items():
            p.e(f"DM({self.at(self.states + k)}, I1) = R{r};")
        _simd(p, False)
        if self.model != "DIOD":                # (its tanh has no clip flag)
            p.e("R0 = S11;")
            self._clipped(0, 11)

    def _row_at(self, stage: int) -> None:
        p = self.p
        p.e("R0 = I1;")
        p.e(f"R1 = {4 * self.at(self.rows + stage * self.wide) & 0xFFFFFFFF:#x};")
        p.e("R0 = R0 + R1;")
        p.e("I3 = R0;")

    def _clipped(self, b: int, a: int) -> None:
        """the voice's clip word (models._clip): lane B's last, else lane A's, else untouched"""
        p = self.p
        p.e(f"R{b} = PASS R{b};")
        p.e(f"IF EQ R{b} = PASS R{a};")
        p.ifz(b, "NE", lambda: p.st(G.CLIP_HIT, b))
        _clean(p)

    # -- the SVF
    def _svf_start(self) -> None:
        """(dual-data on) its damping (models.svf_k, the last step by a condition), the first g and no clip yet"""
        p, X = self.p, self.X
        M._ld(p, X, 0, "res")
        p.fconst(12, M.SVF_K1)
        p.fop(1, 0, "*", 12)
        p.fconst(12, 2.0)
        p.fop(1, 12, "-", 1)
        p.fconst(12, 100.0)
        p.fop(0, 0, "-", 12)
        p.fop(2, 0, "*", 0)
        p.fconst(12, M.SVF_K2)
        p.fop(2, 2, "*", 12)
        p.fop(2, 1, "-", 2)
        p.fconst(12, 0.0)
        p.e("COMP(F0, F12);")
        p.e("IF GT F1 = PASS F2;")
        M._st(p, X, "k0", 1)
        p.ld(15, W["cut0"])
        M.g_of(p)
        M._st(p, X, "gs", 15)
        p.e("R0 = 0x0;")
        p.e(f"DM({self.at(self.hit)}, I1) = R0;")

    def _svf(self) -> None:
        """a half: one stage, or two (both lanes in LP24, or neither: the caller's rule)"""
        p, X = self.p, self.X
        one = p.label("svfone")
        M._ld(p, X, 9, "k0")
        self._stage(0)
        _simd(p, False)
        p.e(f"R0 = DM({W['mode']:#x});")
        p.e("R1 = 0x1;")
        p.e("COMP(R0, R1);")
        p.jump("NE", one)
        p.e(f"R0 = DM({BLOCK:#x});")
        p.e(f"R1 = {8 * M.N:#x};")
        p.e("R0 = R0 - R1;")
        p.e("I0 = R0;")
        _simd(p, True)
        p.fconst(9, M.K2ND)
        self._stage(1)
        _simd(p, False)
        p.place(one)
        _simd(p, True)
        p.e(f"R0 = DM({W['ge']:#x});")
        p.e(f"DM({W['cut0']:#x}) = R0;")
        _simd(p, False)
        p.e(f"R1 = DM({self.at(self.hit)}, I1);")
        p.e(f"R0 = DM({self.at(self.hit) + 1}, I1);")
        self._clipped(0, 1)

    def _stage(self, stage: int) -> None:
        """models._svf_stage on two lanes; F9 its damping. Dual-data on, before and after"""
        p, X = self.p, self.X
        M._svf_coef(p, X, "gs", 9)
        for w, r in (("a1", 15), ("a2", 14), ("a3", 13)):
            M._st(p, X, w, r)
        M._svf_coef(p, X, "ge", 9)
        p.fconst(12, 1.0 / M.N)
        for w, r in (("a1", 15), ("a2", 14), ("a3", 13)):
            M._ld(p, X, 10, w)
            p.fop(r, r, "-", 10)
            p.fop(r, r, "*", 12)
            p.fop(10, 10, "+", r)
            M._st(p, X, w, 10)
            M._st(p, X, "d" + w[1], r)
        _simd(p, False)
        self._row_at(stage)
        _simd(p, True)
        p.e("R10 = DM(2, I3);")
        p.fop(9, 10, "*", 9)
        p.e("R10 = DM(4, I3);")
        p.fop(9, 9, "+", 10)
        for k in (0, 1):
            p.e(f"R{1 + k} = DM({self.at(self.states + 2 * stage + k)}, I1);")
        for w, r in (("a1", 3), ("a2", 4), ("a3", 5), ("d1", 6), ("d2", 7), ("d3", 8)):
            M._ld(p, X, r, w)
        _clean(p)
        p.loop_r(11, M.N, lambda: self.pairs(self._svf_sample))
        for k in (0, 1):
            p.e(f"DM({self.at(self.states + 2 * stage + k)}, I1) = R{1 + k};")

    def _svf_sample(self) -> None:
        from ....mnm.sched import Sched
        p = self.p
        s = Sched(pairs=M.MFP)
        M.svf_ops(s)
        s.raw(lambda q: M.fabs(q, 15, 1), (1,), (15,))
        s.ld(12, M._kc("k1"), 1)
        s.emit(p)
        p.stpost(0, 10)
        self._knee(1, 1.0)
        M.fabs(p, 15, 2)
        p.ldi(12, M._kc("k2"), 1)
        self._knee(2, 2.0)

    def _knee(self, r: int, lim: float) -> None:
        """Fr past +-LIM (F12, F15 = |Fr|) bent, a lane that is not keeps its word: models._svf_stage's `over`, run when a lane is"""
        p = self.p
        flat = p.label("flat")
        p.e("COMP(F15, F12);")
        p.jump("LE", flat)                      # (dual-data: taken when both lanes say so)
        p.fpass(10, 15)
        p.fop(15, 15, "-", 12)
        if lim != 1.0:
            p.fconst(12, 1.0 / lim)
            p.fop(15, 15, "*", 12)
        p.fconst(12, 2.0)
        p.fop(15, 15, "MIN", 12)
        p.call("a2knee", lambda: _bend(p))
        if lim != 1.0:
            p.fop(15, 15, "+", 15)
        p.fconst(12, lim)
        p.fop(15, 12, "+", 15)
        p.fconst(13, 1.122)
        p.fop(13, 15, "*", 13)
        p.e("R0 = DM(HIT, I1);")
        p.e("COMP(F13, F10);")
        p.e("IF LT F0 = PASS F10;", "squashed by 1 dB or more: the lane's clip (never one that is not past LIM)")
        p.e("DM(HIT, I1) = R0;")
        p.fconst(13, 0.0)
        p.fop(14, 13, "-", 15)
        p.e(f"COMP(F{r}, F13);")
        p.e("IF LT F15 = PASS F14;")
        p.e("COMP(F10, F12);")
        p.e(f"IF GT F{r} = PASS F15;")
        p.place(flat)
        _clean(p)


def _bend(p: Prog) -> None:
    """F15 = tanh(F15) (models._tanh_body, its input under 3 here). Clobbers R12-R14"""
    from ....mnm.sched import Sched
    s = Sched(pairs=M.MFP)
    M._tanh_core(s, False)
    s.emit(p)


def arm(p: Prog, model: str) -> None:
    """MODEL's arm on two lanes, both halves; dual-data off at its end. Clobbers every register, I0..I3, I12, M4"""
    Arm(p, model).run()

