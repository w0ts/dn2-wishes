"""JUNCTION's DSP program (machine type 22, DIGIDRUM's slot; RIFT v0.43): `dnfw.junction.live.Voice` on the SHARC,
in PERC's two-backend DSL on FASCIA's expression compiler with ORGAN's leaves, as DIGIDRUM's was. The same calls
are the assembly text and, run in Python, its exact model; test_junction_program holds the run mode to live.Voice
bit for bit.

**Where it runs.** Inside FASCIA's program, as DIGIDRUM did: FASCIA's walk renders a slot whose frame type word is
22 with this, under the same guard. Its voice lives in the slot's FASCIA state; the walk's type change clears its
magic.

**Its tables** go over the link at power-on (LINK_TABLES): the knobs' records (KREC) and, a block a type, the
type's network (compiled by tables.compiled: base arrays, seven topologies, INJ's patterns, the modulation rows).

**The trig** (`j_trig`, a routine) builds the hit as live.Hit: the type's arrays into the transient block `ar`
(rate loss th tr jit drop pj hy by edge, leak inj pv by node) and `ps` (pf sat ilen bias mem), PITCH, TUNE, PNCH,
DEC, the rows, page 4, then the voice's own words. **The block** (`j_render`): the coefficients from the stored
energy, then 32 samples of the network.
"""
from __future__ import annotations

import pathlib
import re
import struct

import numpy as np

from ..fascia import program as FP_
from ..fascia.program import E, Kc, Mv, St, w, fi, recip, mn, mx, _xs_leaf, STRIDE, BLOCK, BUFFERS
from ..organ import program as OP
from ..organ.program import exp2f, expf, sin_turns
from ..perc import program as PP
from ..perc.dsl import Mem, f32, bits
from . import live as LV
from . import tables as T_

F = np.float32
TYPE = 40  # Multitone (2026-12-10): RIFT's own block 35..47 (registry line 4)
NK = 32
MAGIC = 0x4A4E4321                     # 'JNC!'
EM, NM = T_.E_MAX, T_.N_MAX
TRIG_ROOM = 40_000                      # RIFT v0.50: a trig is struck only this far before the deadline (trig_deadline;
                                        # v0.51: the guard's gbefore leaves such a voice out first, its note kept: a backstop)
HIT_CACHE = True                        # RIFT v0.51: a hit with the last hit's knobs, note and velocity reuses its words
IDLE_SKIP = True                        # RIFT v0.53 (optimization): an idle JUNCTION slot skips its 32 knobs' read
DEAD_TAIL = True                        # RIFT v0.53 (YT-1, "errors and clicks"): a voice the deadline met is not ended
TAIL_K = 0.97                           # in its block: its last sample decays by TAIL_K a sample (-40 dB in about 150
TAIL_END = 1e-4                         # samples, 3 ms) over the next blocks, nothing else computed, and it ends under TAIL_END.
                                        # v0.50..v0.52: -48 dB in 8 samples, then off (a click on a loud drum)
DEADLINE = True                         # RIFT v0.50: the voice fades out and ends at the guard's LIMIT, never past
FAST_EDGE = True                        # RIFT v0.49: edge_fast (registers) for edge (FASCIA's words); bit for bit
assert BLOCK == LV.SUB
TYPES = LV.TYPES

# -- the voice's words (in the slot's FASCIA state) ------------------------------------------------
VOICE = St().w("on", "pending", "fading")
assert [VOICE[x] for x in ("on", "pending", "fading")] == [FP_.VOICE[x] for x in ("on", "pending", "fading")]
VOICE.w("magic", "rng", "n", "e0", "E", "N", "ilen", "trans", "pf", "sat", "n_sat", "gain", "w_inj", "dcx", "dcy")
for _a in ("v", "sh", "inj", "pv"):
    VOICE.w(_a, n=NM)
for _a in ("j", "cond", "cc", "ss", "ea", "eb", "rate", "drop", "damp", "th", "tl", "tr", "jit", "diode", "pj"):
    VOICE.w(_a, n=EM)
VOICE_WORDS = VOICE.n
# RIFT v0.44: HAT's METAL (live.M_*): on, its envelope and decay, its gains, its noise, the oscillators' phases and
# increments, the filters' eight words. In the slot's L2 home after the voice's words; worked on at a fixed place
# in L1 (dsp.JUNCTION_METAL_L1: the L1 voice copy has no room left before FASCIA's T), copied in and back with it
MET = St().w("mon", "menv", "mk", "mgs", "mgn", "mrng", "mnq").w("mph", n=LV.M_OSC).w("minc", n=LV.M_OSC).w("mf", n=8)
# RIFT v0.46: the layer's words a hit's (live.Hit: HAT's v0.44 constants; SNARE's noise, CLAP's hands) and the voice's
# (the bursts: the next one's sample SNX, -1 none, and which SI; the hold's count and its held noise)
MET.w("mosc", "hold", "hc", "si", "snx", "mz", "fenv", "fk", "sfin", "ha1", "ha2", "bb", "ba1", "ba2", "ng", "hw", "bw", "gb")
MET.w("st", n=4).w("sg", n=4)
MET.w("fixc")                                  # RIFT v0.46: the voice's coefficients fixed for its hit (the L1 voice copy is full)
# RIFT v0.49: HAT's pages 2 and 3 (live.Hit's words, 0 or 1 when not moved; the voice's SLY, CHC, CHX)
MET.w("slw", "sly", "msw", "dw", "rmx", "crush", "chc", "chx", "qa", "qg")
MET.w("xl", "fd", "fst", "fpend", "fwas")                       # RIFT v0.50: the last sample out; a retrig's fade (live.RETRIG_FADE)
MET.w("dead", "dl", "dst")                     # RIFT v0.50: the deadline (DEADLINE): met this block; the last sample; the fade's step
MET.w("hlf", "ti", "np0", "np1", "np2", "np3")     # RIFT v0.53 (live.HALF): the half-rate network, the hit's type index, its last four steps
MET.w("kok").w("key", n=34).w("cmem", "cbias", "ctune", "csemis")   # RIFT v0.51: the last hit's key and hand-ons (HIT_CACHE)
MET_WORDS = MET.n
MET_COPY = MET["kok"]                           # RIFT v0.52 (O2): the words vcopy moves to L1; the cache's (kok on) stay in L2
assert MET_COPY + 1 + 34 + 4 == MET_WORDS
def _met_place_ok() -> bool:                     # (the v0.44 review's M-C2)
    from ..waverider import dsp as _d
    return 0x2E4800 <= _d.JUNCTION_METAL_L1 and _d.JUNCTION_METAL_L1 + 4 * MET_WORDS <= _d.MNM_RENDER_DM


assert 4 * (VOICE_WORDS + MET_WORDS) <= STRIDE
assert VOICE.n < FP_.VOICE["FO"] + FP_.FORM["wetok"]
assert 4 * VOICE_WORDS <= STRIDE

# -- the tables (DDR, over the link): the knobs' records, then a block a type ------------------------
R_MAX = 48                              # modulation rows a type (tables.compiled), at most
TOPO_W = 2 + 2 * EM
TB = {"n": 0, "e_base": 1, "pf": 2, "sat": 3, "ilen": 4, "gain": 5, "topo": 6}
TB["base"] = TB["topo"] + len(T_.TOPOS) * TOPO_W            # rate loss th tr jit drop pj diode (12 each)
TB["node"] = TB["base"] + 8 * EM                            # leak inj pv (8 each)
TB["pat"] = TB["node"] + 3 * NM                             # INJ's four patterns
TB["nrows"] = TB["pat"] + 4 * NM
TB["rows"] = TB["nrows"] + 1                                # (ci, tgt, mask, kind, amt) each
TYPE_WORDS = TB["rows"] + 5 * R_MAX
KREC_WORDS = 4 * NK
TABLE_WORDS = KREC_WORDS + len(TYPES) * TYPE_WORDS
BASE_ORDER = ("rate", "loss", "th", "tr", "jit", "drop", "pj", "diode")
assert T_.EDGE_T == ("rate", "loss", "th", "tr", "jit", "drop", "pj", "hy")


def _krec() -> list[int]:
    from . import machines as JM
    from ..fascia import machines as FM
    out = []
    for cn in JM.CONTROLS:
        _rid, slot, lo, top = FM.SLOTS[JM.RIDES[cn]]
        assert lo == 0
        n = len(JM.CHOICES[cn]) if JM.is_choice(cn) else 0
        scale = 0 if top == 127 else bits(f32(254.0 / (200 if top == 100 else 240)))
        out += [168 + 2 * slot, top, n, scale]
    return out


def _fw(x) -> int:
    return bits(f32(x))


def _type_words(ty: str) -> list[int]:
    T = LV.CT[ty]
    ws = [0] * TYPE_WORDS
    ws[TB["n"]], ws[TB["e_base"]] = T["n"], T["e_base"]
    ws[TB["pf"]], ws[TB["sat"]], ws[TB["ilen"]], ws[TB["gain"]] = (_fw(T[k]) for k in ("pf", "sat", "ilen", "gain"))
    for i, (en, ee, ea, eb) in enumerate(T["topo"]):
        at = TB["topo"] + i * TOPO_W
        ws[at], ws[at + 1] = en, ee
        ws[at + 2:at + 2 + EM] = ea
        ws[at + 2 + EM:at + 2 + 2 * EM] = eb
    nb = T["e_base"]
    for a, nm in enumerate(BASE_ORDER):
        for i in range(EM):
            x = T[nm][i % nb]
            ws[TB["base"] + a * EM + i] = int(x) if nm == "diode" else _fw(x)
    for a, nm in enumerate(("leak", "inj", "pv")):
        xs = list(T[nm]) + [1.0 if nm == "leak" else 0.0] * (NM - len(T[nm]))
        for i in range(NM):
            ws[TB["node"] + a * NM + i] = _fw(xs[i])
    for a, pat in enumerate(T["inj_pat"]):
        for i in range(NM):
            ws[TB["pat"] + a * NM + i] = _fw(pat[i])
    assert len(T["rows"]) <= R_MAX, (ty, len(T["rows"]))
    ws[TB["nrows"]] = len(T["rows"])
    for r, (ci, tgt, mask, kind, amt) in enumerate(T["rows"]):
        ws[TB["rows"] + 5 * r:TB["rows"] + 5 * r + 5] = [ci, tgt, mask, kind, _fw(amt)]
    return ws


def tables_bytes() -> bytes:
    ws = _krec()
    for ty in TYPES:
        ws += _type_words(ty)
    assert len(ws) == TABLE_WORDS
    return struct.pack(f"<{TABLE_WORDS}I", *ws)


def k(x) -> Kc:
    return Kc(float(F(x)))


# -- the block's words (FASCIA's transient arrays) --------------------------------------------------
_SRC = pathlib.Path(__file__).read_text(encoding="utf-8")
WORDS = tuple(sorted(set(re.findall(r'\bc\("([A-Za-z_0-9]+)"\)', _SRC))
                     | {"trig", "nn", "vv", "k146", "cnt0", "cnt1", "cnt2", "krp", "kep", "vba", "outp", "tb", "ep",
                        "ix", "bit", "rp", "tgt", "pp", "pa", "pb", "src", "o", "pm", "kind", "mask", "kq", "trans", "vl2"}))
ARRAYS = {"eff": NK, "ar": 8 * EM + 3 * NM, "ps": 5}
AR_NODE = 8 * EM                       # leak, inj, pv in `ar` from here


class Layout:
    def __init__(self, fascia: FP_.Layout, tables: int):
        self.fl = fascia
        self.state, self.state2 = fascia.state, fascia.state2
        self.t_word = fascia.C["t"]
        self.stolen, self.strikes = fascia.stolen, fascia.strikes
        self.tables = tables
        at = fascia.arrays
        self.C = {}
        for name in WORDS:
            self.C[name] = at
            at += 4
        self.A = {}
        for name, n in ARRAYS.items():
            self.A[name] = at
            at += 4 * n
        self.words_end = at
        assert at <= fascia.scratch_end, (at - fascia.scratch_end, "JUNCTION's words must fit in FASCIA's arrays")
        self.scratch, self.scratch_end, self.base5 = fascia.scratch, fascia.scratch_end, fascia.base5
        self.rets = fascia.rets
        # v0.43: the voice worked on in L1, copied in from its L2 home at the block's start and back at its end,
        # in FASCIA's transient arrays after our words (FASCIA's coefficients T follow: never reached)
        self.vl1 = at
        assert self.vl1 + 4 * VOICE_WORDS <= fascia.T and fascia.T <= fascia.scratch_end, \
            (hex(self.vl1 + 4 * VOICE_WORDS), hex(fascia.T))


def _ml1() -> int:
    from ..waverider import dsp as _d
    return _d.JUNCTION_METAL_L1


def _jbm_leaf(g) -> None:
    """RIFT v0.44: F0 = the next bipolar noise of METAL's generator (its word at the fixed L1 place), as jbi's"""
    p = g.p
    at = _ml1() + 4 * MET["mrng"]

    def body():
        p.ld(15, at)
        for sh in (13, -17, 5):
            p.lsh(14, 15, sh)
            p.iop(13, 15, "AND", 14)
            p.iop(15, 15, "OR", 14)
            p.iop(15, 15, "-", 13)
        p.st(at, 15)
        p.iconst(12, -31)
        p.float_(15, 15, 12)
    FP_._leaf(p, "jbm", body)


JLEAF = {"jbi": _xs_leaf("jbi", 2, VOICE["rng"], "bi"),
         "jbm": _jbm_leaf}                                  # RIFT v0.44: METAL's noise
FS = float(F(LV.FS))


def decay(t) -> E:
    """live._decay: expf(-1 / (max(t, 1e-4) FS))"""
    return expf(k(0.0) - recip(mx(t, k(1.0e-4)) * k(FS)))


class JG(OP.OG):
    """FASCIA's compiler with ORGAN's leaves and JUNCTION's noise"""

    def c(self, name) -> Mv:
        return Mv("a", self.L.C[name])

    def ci(self, name) -> Mv:
        return Mv("a", self.L.C[name], isint=True)

    def call_at(self, name: str, r: int) -> None:
        if name not in JLEAF:
            return super().call_at(name, r)
        p = self.p
        if r == 0:
            JLEAF[name](self)
            return
        p.fpass(r + 1, 0)
        p.fpass(0, r)
        JLEAF[name](self)
        p.fpass(r, 0)
        p.fpass(0, r + 1)

    def V(self, name, j: int = 0) -> Mv:
        return Mv("i", 2, VOICE[name] + j)

    def M(self, name, j: int = 0, isint: bool = False) -> Mv:
        """RIFT v0.44: a METAL word at its fixed L1 place"""
        return Mv("a", _ml1() + 4 * (MET[name] + j), isint=isint)

    def Vi(self, name, j: int = 0) -> Mv:
        return Mv("i", 2, VOICE[name] + j, isint=True)

    def a(self, arr, j) -> Mv:
        return Mv("a", self.L.A[arr] + 4 * j)

    def e(self, i: int) -> Mv:
        return self.a("eff", i)

    def ar(self, tgt: str, j: int = 0) -> Mv:
        i = T_.TARGETS.index(tgt)
        return self.a("ar", (EM * i if i < 8 else AR_NODE + NM * (i - 8)) + j)

    def P(self, nm: str) -> Mv:
        return self.a("ps", ("pf", "sat", "ilen", "bias", "mem").index(nm))

    def bump(self, word: str, by: int) -> None:
        p, C = self.p, self.L.C
        p.ld(13, C[word])
        p.iconst(12, by)
        p.iop(13, 12, "+", 13)
        p.st(C[word], 13)

    def ptr(self, ireg: int, word: str) -> None:
        self.p.ld(12, self.L.C[word])
        self.p.seti(ireg, 12)

    def ivloop(self, cnt: str, body) -> None:
        FP_.FP.ivloop(self, cnt, body)

    def setw(self, word: str, value: int) -> None:
        self.p.iconst(0, value)
        self.p.st(self.L.C[word], 0)

    def each(self, count_word_or_n, body, ptrs) -> None:
        """for i in range(count): BODY(), each pointer word in PTRS (word, bytes) moved on after it; count a
        voice int word's Mv or a constant; the index in ci('ix')"""
        p = self.p
        if isinstance(count_word_or_n, int):
            p.iconst(0, count_word_or_n)
        else:
            self.ld(0, count_word_or_n)
        p.st(self.L.C["cnt2"], 0)
        self.setw("ix", 0)

        def one():
            body()
            for wd, by in ptrs:
                self.bump(wd, by)
            self.bump("ix", 1)
        FP_.FP.ivloop(self, "cnt2", one)

    def each4(self, count_word, body, at) -> None:
        """v0.43 (the per-sample loops): for i in range(count): BODY() with I4 at the voice's array AT[i]; I4
        held in its register and moved one word on by a post-modified load (R0 a junk word) instead of
        a pointer word in memory reloaded and bumped. BODY must leave I4 alone; count > 0."""
        p = self.p
        self.ptr_to("pb", ("v", at))
        self.ptr(4, "pb")
        self.ld(0, count_word)
        p.st(self.L.C["cnt2"], 0)

        def one():
            body()
            p.ldpost(0, 4)
        FP_.FP.ivloop(self, "cnt2", one)

    def ptr_to(self, word: str, addr_word_or_const) -> None:
        """the word WORD = an address (a constant, or the voice's base + VOICE[name] words given as ('v', name))"""
        p = self.p
        if isinstance(addr_word_or_const, tuple):
            p.ld(12, self.L.C["vba"])
            p.iconst(13, 4 * VOICE[addr_word_or_const[1]])
            p.iop(12, 12, "+", 13)
            p.st(self.L.C[word], 12)
        else:
            self.setw(word, addr_word_or_const)

    def sat(self, dst: Mv, x: Mv) -> None:
        """dst = live._sat(x) (x a word; dst may be x)"""
        c = self.c

        def mid():
            self.set(c("x2"), x * x)
            self.set(dst, (x * (k(27.0) + c("x2"))) * recip(k(27.0) + k(9.0) * c("x2")))
        self.cmp(x, "GE", k(3.0), lambda: self.set(dst, k(1.0)),
                 lambda: self.cmp(x, "LE", k(-3.0), lambda: self.set(dst, k(-1.0)), mid))

    def opt(self, i: int) -> None:
        """ci('o') = the option of page 4's knob I (eff 24 + I, a float option index)"""
        p = self.p
        self.ld(0, self.e(24 + i))
        p.trunc(0, 0)
        p.st(self.L.C["o"], 0)

    # -- the voice's block ---------------------------------------------------------------------------
    def voice(self, t: int | None) -> None:
        p, C, L = self.p, self.L.C, self.L
        V = self.V
        if p.run:
            p.iconst(9, t)
            p.st(L.t_word, 9)
        self.vbase()
        p.st(C["vl2"], 12)
        self.read_note()
        self.read_vel()
        self.ld(0, V("magic"))
        p.iconst(1, MAGIC)
        p.if_(0, "NE", 1, self.fresh, kind="i")
        self.stolen_check()
        if IDLE_SKIP:                           # RIFT v0.53: a slot with no note and nothing sounding reads no knobs
            self.ld(1, self.Vi("on"))           # (only its zeros follow; the knobs are read on the block a note comes)
            p.ld(0, C["trig"])
            p.iop(0, 0, "OR", 1)
            p.ifz(0, "NE", self.read_knobs)
        else:
            self.read_knobs()

        def note_on():
            self.new_note()
            self.rt("j_trig", self.trig)

        def active():
            # v0.43: a struck or sounding voice is worked on in L1 for the block: copied in from its L2 home
            # here and back at the end (a resting one is not copied)
            self.vcopy(C["vl2"], None)
            p.iconst(12, L.vl1)
            p.seti(2, 12, "this slot's JUNCTION voice, in L1 for the block")
            p.st(C["vba"], 12)
            from ..perc import guard as _G
            if DEADLINE and not p.run and not _G.TRIG_KEPT:   # (v0.51, the review's G-B2: the guard's test is the rule)
                self.trig_deadline()
            if LV.RETRIG_FADE:                  # RIFT v0.50: a trig that cuts a sounding voice fades its last sample out
                self.fz(self.M("fd"))
                self.iset(self.M("fwas", isint=True), 0)
                p.ld(0, C["trig"])
                p.ifz(0, "NE", lambda: self.icmp(V("on"), "NE", 0, lambda: (
                    self.set(self.M("fd"), self.M("xl")), self.iset(self.M("fwas", isint=True), 1))))
            p.ld(0, C["trig"])
            p.ifz(0, "NE", note_on)
            if DEADLINE and DEAD_TAIL:          # RIFT v0.53: a note struck ends a tail (its fade from xl, RETRIG_FADE's)
                p.ld(0, C["trig"])
                p.ifz(0, "NE", lambda: self.iset(self.M("dst", isint=True), 0))
            if LV.RETRIG_FADE:                  # (R-B1: the step itself at the first sample; only the four types)

                def ty_ok():
                    self.ld(0, self.e(0))
                    p.trunc(0, 0)
                    p.iconst(1, 0)
                    for ty in LV.FADE_TYPES:
                        p.iconst(12, TYPES.index(ty))
                        p.if_(0, "EQ", 12, lambda: p.iconst(1, 1), kind="i")
                    p.ifz(1, "NE", lambda: self.iset(self.M("fpend", isint=True), 1))
                self.iset(self.M("fpend", isint=True), 0)
                self.icmp(self.M("fwas", isint=True), "NE", 0, ty_ok)
            if DEADLINE and DEAD_TAIL:
                self.icmp(V("on"), "EQ", 0, self.zeros, lambda: self.icmp(
                    self.M("dst", isint=True), "NE", 0, self.tail, lambda: self.rt("j_render", self.render)))
            else:
                self.icmp(V("on"), "EQ", 0, self.zeros, lambda: self.rt("j_render", self.render))
            self.vcopy(None, C["vl2"])
        self.ld(1, self.Vi("on"))
        p.ld(0, C["trig"])
        p.iop(0, 0, "OR", 1)
        p.ifz(0, "NE", active, self.zeros)

    def vcopy(self, src_word, dst_word) -> None:
        """the voice's VOICE_WORDS from L2 (the address in SRC_WORD) to L1, or from L1 to L2 (DST_WORD).
        RIFT v0.49: read through I4, written through I1 in the count's own instruction (loop_par): 3 instructions
        a word, not 5 (I1 and I4: FASCIA's walk keeps I0, I3, I5)"""
        p, L = self.p, self.L
        if src_word is not None:
            p.ld(12, src_word)
            p.seti(4, 12)
            p.iconst(12, L.vl1)
            p.seti(1, 12)
        else:
            p.iconst(12, L.vl1)
            p.seti(4, 12)
            p.ld(12, dst_word)
            p.seti(1, 12)
        p.loop_par(10, VOICE_WORDS, lambda: p.ldpost(0, 4), one=11, tail=("st", 1, 0))
        # RIFT v0.44: METAL's words, after the voice's in L2, at their fixed L1 place (the L2 side's register
        # runs on from the voice's end)
        p.iconst(12, _ml1())
        p.seti(1 if src_word is not None else 4, 12)
        p.loop_par(10, MET_COPY, lambda: p.ldpost(0, 4), one=11, tail=("st", 1, 0))   # (v0.52: not the cache's words)

    def vbase(self) -> None:
        OP.OG.vbase(self)
        self.p.st(self.L.C["vba"], 12)

    def read_vel(self) -> None:
        p, C, L = self.p, self.L.C, self.L
        p.ld(9, L.t_word)
        p.iop(10, 9, "+", 9)
        PP.half(p, 8, FP_.VEL_OFFSET, 10)
        p.lsh(8, 8, -8)
        p.iconst(12, 0)
        p.float_(8, 8, 12)
        p.fconst(9, float(LV.INV127))
        p.fop(8, 8, "*", 9)
        p.st(C["vv"], 8)

    def stolen_check(self) -> None:
        p = self.p
        self._slot_word(self.L.stolen)
        p.ldi(0, 0, 1)

        def rest():
            p.iconst(0, 0)
            p.sti(0, 1, 0)
            self.iset(self.V("on"), 0)
        p.ifz(0, "NE", rest)

    def fresh(self) -> None:
        """live.Voice(t): every word zero, the noise's seed 0x2545F491 + t, the magic"""
        p, L = self.p, self.L
        p.ld(12, L.C["vba"])
        p.seti(4, 12)
        p.fconst(5, 0.0)
        p.loop_r(10, VOICE_WORDS + MET_WORDS, lambda: p.stpost(4, 5), one=11)   # (RIFT v0.44: METAL's words after)
        p.ld(9, L.t_word)
        p.iconst(12, 0x2545F491)
        p.iop(0, 9, "+", 12)
        self.st(self.V("rng"), 0)
        p.iconst(12, 0x6C8E9CF5)                # RIFT v0.44: METAL's noise (live.Voice.mrng), in the L2 home
        p.iop(0, 9, "+", 12)
        p.ld(12, L.C["vba"])
        p.seti(4, 12)
        p.sti(VOICE_WORDS + MET["mrng"], 4, 0)
        p.iconst(0, MAGIC)
        self.st(self.V("magic"), 0)

    def read_knobs(self) -> None:
        """the 32 knobs: DIGIDRUM's loop over KREC (the choices as option indexes). RIFT v0.49: KREC walked by I4
        (four post-modified reads a record), EFF's address in R8, 146 t held in R9 and the count in R11: the same words,
        about two thirds of the instructions (every block, every JUNCTION voice)"""
        p, C, L = self.p, self.L.C, self.L
        p.ld(9, L.t_word)
        PP.t146(p, 10, 9)
        p.ipass(9, 10)
        p.iconst(12, L.tables)
        p.seti(4, 12)
        p.iconst(8, L.A["eff"])                 # (EFF's address in R8: half() takes I1, and the walk keeps I0, I3, I5)

        def one():
            p.ldpost(10, 4)                     # the knob's frame offset
            p.ldpost(14, 4)                     # its top
            p.ldpost(15, 4)                     # its choices (0: a plain knob)
            p.ldpost(5, 4)                      # its scale (0: none)
            p.iop(10, 9, "+", 10)
            PP.half(p, 4, 0, 10)
            p.lsh(4, 4, -8)
            p.iop(4, 4, "MIN", 14)

            def scaled():
                p.iconst(12, 0)
                p.float_(4, 4, 12)
                p.fop(4, 4, "*", 5)
                p.fconst(6, 0.502)
                p.fop(4, 4, "+", 6)
                p.trunc(4, 4)
            p.ifz(5, "NE", scaled)

            def opt():
                p.mul_ssi(4, 4, 15)
                p.lsh(4, 4, -7)
                p.iconst(13, 1)
                p.iop(15, 15, "-", 13)
                p.iop(4, 4, "MIN", 15)
            p.ifz(15, "NE", opt)
            p.iconst(12, 0)
            p.float_(4, 4, 12)
            p.seti(1, 8)
            p.sti(0, 1, 4)
            p.iconst(12, 4)
            p.iop(8, 8, "+", 12)
        p.loop_r(11, NK, one, one=13)

    def zeros(self) -> None:
        OP.OG.zeros(self)

    # -- live.Hit and Voice.trig -------------------------------------------------------------------------
    def tword(self, off: int, ireg: int = 3) -> None:
        """I(ireg) = the type's table + OFF words (C['tb'] the type's table)"""
        p, C = self.p, self.L.C
        p.ld(12, C["tb"])
        p.iconst(13, 4 * off)
        p.iop(12, 12, "+", 13)
        p.seti(ireg, 12)

    def trig(self) -> None:
        """live.Hit and Voice.trig. RIFT v0.50 (the owner: "free up cpu"; the stability plan's flat strikes): when the 32
        knobs, the note and the velocity are the last hit's (MET's key, kok), every word Hit derives is still in the
        voice from that hit (nothing between two trigs writes them), so trig_derive is left and only what it hands on
        is put back (mem, bias, tune, semis): bit for bit, and the strike block about 10,000 instructions lighter"""
        p, C = self.p, self.L.C
        c, M = self.c, self.M
        if not HIT_CACHE:
            self.trig_derive()
            self.rt("j_hit", self.hit_derived)
            self.hit_state()
            self._trig_layers()
            return
        # RIFT v0.52 (the v0.51 review's O2): the key and its hand-ons (MET from kok on) stay in the slot's L2 home,
        # read and written there at a trig, so vcopy no longer moves them every block (MET_COPY)
        def home():
            p.ld(12, C["vl2"])
            p.seti(4, 12)

        def CM(name, j=0, isint=False):
            return Mv("i", 4, VOICE_WORDS + MET[name] + j, isint=isint)
        home()
        self.ld(0, CM("kok", isint=True))
        p.st(C["x"], 0)

        def cmpw(a_mv, k_mv):
            self.ld(1, a_mv)
            self.ld(2, k_mv)
            p.if_(1, "NE", 2, lambda: (p.iconst(0, 0), p.st(C["x"], 0)), kind="i")
        # (v0.51: the 32 knobs in one loop, their words' differences ORed: R3 0 only when every word is the key's)
        p.ld(12, C["vl2"])
        p.iconst(13, 4 * (VOICE_WORDS + MET["key"]))
        p.iop(12, 12, "+", 13)
        p.seti(1, 12)
        p.iconst(12, self.L.A["eff"])
        p.seti(4, 12)
        p.iconst(3, 0)

        def one_knob():
            p.ldpost(1, 4)
            p.ldpost(2, 1)
            p.iop(1, 1, "-", 2)
            p.iop(3, 3, "OR", 1)
        p.loop_r(10, NK, one_knob, one=11)
        p.ifz(3, "NE", lambda: (p.iconst(0, 0), p.st(C["x"], 0)))
        home()
        cmpw(c("nn"), CM("key", NK))
        cmpw(c("vv"), CM("key", NK + 1))

        def again():
            home()
            self.set(self.P("mem"), CM("cmem"))
            self.set(self.P("bias"), CM("cbias"))
            self.set(c("tune"), CM("ctune"))
            self.set(c("semis"), CM("csemis"))

        def anew():
            self.trig_derive()
            self.rt("j_hit", self.hit_derived)
            p.ld(12, C["vl2"])                  # (v0.51: the key in one loop, as vcopy copies; v0.52: in L2)
            p.iconst(13, 4 * (VOICE_WORDS + MET["key"]))
            p.iop(12, 12, "+", 13)
            p.seti(1, 12)
            p.iconst(12, self.L.A["eff"])
            p.seti(4, 12)
            p.loop_par(10, NK, lambda: p.ldpost(0, 4), one=11, tail=("st", 1, 0))
            home()
            self.set(CM("key", NK), c("nn"))
            self.set(CM("key", NK + 1), c("vv"))
            self.set(CM("cmem"), self.P("mem"))
            self.set(CM("cbias"), self.P("bias"))
            self.set(CM("ctune"), c("tune"))
            self.set(CM("csemis"), c("semis"))
            self.iset(CM("kok", isint=True), 1)
        p.ld(0, C["x"])
        p.ifz(0, "NE", again, anew)
        self.hit_state()
        self._trig_layers()

    def _trig_layers(self) -> None:
        p, C, L = self.p, self.L.C, self.L
        V, Vi, c, ci = self.V, self.Vi, self.c, self.ci

        def tidx():                             # R0 = the type index (RIFT v0.53: hit_derived's, kept in ti)
            if LV.HALF:
                self.ld(0, self.M("ti", isint=True))
            else:
                self.ld(0, self.e(0))
                p.trunc(0, 0)
        # RIFT v0.44: HAT's METAL (live.Hit's and Voice.trig's last lines)
        self.iset(self.M("mnq", isint=True), 0)          # (QA M-B2: the network sounds again from every trig)
        self.iset(self.M("mon", isint=True), 0)
        # RIFT v0.49 (its review's H-B1): HAT's page 2 and 3 words cleared at every trig, whatever the type (the
        # other layers read them too: a HAT's crush or sweep must not carry into a SNARE, CLAP or CYMBAL)
        for nm in ("slw", "sly", "msw", "dw", "rmx", "chx", "qa", "qg"):
            self.fz(self.M(nm))
        self.iset(self.M("crush", isint=True), 1)
        self.iset(self.M("chc", isint=True), 0)
        tidx()
        p.iconst(1, TYPES.index("HAT"))
        p.if_(0, "EQ", 1, lambda: self.rt("j_metal", self.metal_hit), kind="i")
        # RIFT v0.46: SNARE's noise (WIRE over 96), CLAP's hands (REBD over 64)
        tidx()
        p.iconst(1, TYPES.index("SNARE"))
        p.if_(0, "EQ", 1, lambda: self.cmp(self.e(7), "GT", k(96.0), lambda: self.rt("j_snoise", self.snare_hit)), kind="i")
        tidx()
        p.iconst(1, TYPES.index("CLAP"))
        p.if_(0, "EQ", 1, lambda: self.cmp(self.e(5), "GT", k(64.0), lambda: self.rt("j_hands", self.clap_hit)), kind="i")
        # RIFT v0.47: CYMBAL's plunk (RING over 96)
        tidx()
        p.iconst(1, TYPES.index("CYMBAL"))
        p.if_(0, "EQ", 1, lambda: self.cmp(self.e(7), "GT", k(96.0), lambda: self.rt("j_plunk", self.plunk_hit)), kind="i")

    def trig_derive(self) -> None:
        """live.Hit: every word a hit takes from its knobs, its note and velocity (RIFT v0.50: skipped when they are the
        last hit's, HIT_CACHE)"""
        p, C, L = self.p, self.L.C, self.L
        V, Vi, c, ci = self.V, self.Vi, self.c, self.ci
        # the type and its table
        self.ld(0, self.e(0))
        p.trunc(0, 0)
        p.iconst(12, 4 * TYPE_WORDS)
        p.mul_ssi(0, 0, 12)
        p.iconst(12, L.tables + 4 * KREC_WORDS)
        p.iop(0, 12, "+", 0)
        p.st(C["tb"], 0)
        # TOPO and QUAL: E and the edges
        self.opt(0)                                             # TOPO
        p.ld(0, C["o"])
        p.iconst(12, 4 * TOPO_W)
        p.mul_ssi(0, 0, 12)
        p.ld(12, C["tb"])
        p.iop(12, 12, "+", 0)
        p.iconst(13, 4 * TB["topo"])
        p.iop(12, 12, "+", 13)
        p.st(C["src"], 12)                                      # the topology's words
        self.opt(6)                                             # QUAL: NORM 0 (word 0), ECO 1 (word 1)
        p.ld(1, C["o"])
        p.ld(12, C["src"])
        p.seti(3, 12)

        def eco():
            p.ldi(0, 1, 3)
        def norm():
            p.ldi(0, 0, 3)
        p.ifz(1, "NE", eco, norm)
        self.st(Vi("E"), 0)
        p.ld(12, C["src"])
        p.iconst(13, 8)
        p.iop(12, 12, "+", 13)
        p.st(C["pa"], 12)                                       # ea's words
        self.ptr_to("pb", ("v", "ea"))
        self.each(EM, lambda: self._copy_addr(), [("pa", 4), ("pb", 4)])
        p.ld(12, C["src"])
        p.iconst(13, 8 + 4 * EM)
        p.iop(12, 12, "+", 13)
        p.st(C["pa"], 12)
        self.ptr_to("pb", ("v", "eb"))
        self.each(EM, lambda: self._copy_addr(), [("pa", 4), ("pb", 4)])
        self.tword(TB["n"])
        p.ldi(0, 0, 3)
        self.st(Vi("N"), 0)
        # the base arrays (cycled: precomputed in the table) into `ar`; diode into the voice; hy 0.5
        p.iconst(0, 0)
        self._copy_words(TB["base"], L.A["ar"], 7 * EM)          # rate loss th tr jit drop pj
        self.tword(TB["base"] + 7 * EM)
        p.ld(12, C["tb"])
        p.iconst(13, 4 * (TB["base"] + 7 * EM))
        p.iop(12, 12, "+", 13)
        p.st(C["pa"], 12)
        self.ptr_to("pb", ("v", "diode"))
        self.each(EM, lambda: self._copy_int(), [("pa", 4), ("pb", 4)])
        for i in range(EM):
            self.set(self.ar("hy", i), k(0.5))
        self._copy_words(TB["node"], L.A["ar"] + 4 * AR_NODE, 3 * NM)    # leak inj pv
        self.tword(TB["pf"])
        p.ldi(0, 0, 3)
        self.st(self.P("pf"), 0)
        p.ldi(0, 1, 3)
        self.st(self.P("sat"), 0)
        p.ldi(0, 2, 3)
        self.st(self.P("ilen"), 0)
        p.ldi(0, 3, 3)
        self.st(V("gain"), 0)
        self.fz(self.P("bias"))
        self.fz(self.P("mem"))
        # PITCH: semis, HARM, INHARM, the tune
        self.opt(4)
        p.ld(0, C["o"])
        p.st(C["pm"], 0)
        self.set(c("semis"), self.e(1) - k(64.0))
        self.icmp(ci("pm"), "NE", 1, lambda: self.set(c("semis"), c("semis") + (c("nn") - k(60.0))))

        def harm():
            self.set(c("r0"), self.ar("rate", 0))
            self.set(c("ir0"), recip(c("r0")))
            p.iconst(0, L.A["ar"])
            p.st(C["pp"], 0)

            def one():
                self.ptr(4, "pp")
                self.set(c("x"), Mv("i", 4, 0) * c("ir0") + k(0.5))
                p.ld(0, C["x"])
                p.trunc(0, 0)
                p.iconst(1, 1)
                p.iop(0, 0, "MAX", 1)
                p.iconst(12, 0)
                p.float_(0, 0, 12)
                p.st(C["x"], 0)
                self.ptr(4, "pp")
                self.set(Mv("i", 4, 0), c("r0") * c("x"))
            self.each(Vi("E"), one, [("pp", 4)])

        def inharm():
            p.iconst(0, L.A["ar"])
            p.st(C["pp"], 0)
            self.fz(c("fi"))

            def one():
                self.ptr(4, "pp")
                self.set(Mv("i", 4, 0), Mv("i", 4, 0) * exp2f(k(0.12) * c("fi")))
                self.set(c("fi"), c("fi") + k(1.0))
            self.each(Vi("E"), one, [("pp", 4)])
        self.icmp(ci("pm"), "EQ", 2, harm, lambda: self.icmp(ci("pm"), "EQ", 3, inharm))
        self.set(c("tune"), exp2f(c("semis") * k(float(F(1.0 / 12.0)))))
        self._scale(self.ar("rate"), Vi("E"), c("tune"))
        # PNCH, DEC
        self.set(c("pn"), self.e(2) * k(LV.INV127) - k(LV.PCT["PNCH"]))
        self.set(c("g_inj"), exp2f(k(2.0) * c("pn")))
        self.set(self.P("ilen"), self.P("ilen") * exp2f(k(-2.0) * c("pn")))
        self.set(c("dec"), exp2f(k(3.0) * ((self.e(3) - k(64.0)) * k(1.0 / 64.0))))
        self._scale(self.ar("loss"), Vi("E"), c("dec"))
        self._scale(self.ar("leak"), NM, c("dec"))
        # the rows
        self.rt("j_rows", self.rows)
        # page 4
        self.rt("j_page4", self.page4)

    def plunk_hit(self) -> None:
        """RIFT v0.47: live.Hit's CYMBAL plunk (RING over 96) and Voice.trig's start of it"""
        p, c = self.p, self.c
        self.set(c("x"), (self.e(7) - k(96.0)) * k(1.0 / 31.0))
        self.set(c("pn"), c("x") * c("vv"))
        self.set(self.M("mgs"), c("pn") * k(LV.PK_GS))
        self.set(self.M("mgn"), c("pn") * k(LV.PK_GN))
        self.set(c("r0"), k(LV.PK_HZ) * exp2f(c("semis") * k(float(F(1.0 / 12.0))) - (self.e(1) - k(64.0)) * k(1.0 / 24.0)))
        self.set(c("fi"), c("r0") * k(float(F(F(1.0) / F(LV.FS)))))
        for i in range(LV.M_OSC):
            self.set(self.M("minc", i), mn(c("fi") * k(LV.PK_RATIO[i]), k(LV.M_INC_MAX)))
            self.set(self.M("mph", i), k(LV.M_PH0[i]))
        self.set(c("pn"), self.e(3) * k(LV.INV127))
        self.set(c("en"), k(0.05) + k(0.3) * (c("pn") * c("pn")))
        self.rt("j_mk", self.mk_of_en)
        self.layer_words(1, LV.PK_HA1, 1.0, None, 1.0, LV.PK_HW, 1.0, LV.PK_GB)
        for i in range(4):
            p.iconst(0, 0 if i == 0 else -1)     # (v0.49: -1 after the tick, so SNX is -1 once it has sounded)
            self.st(self.M("st", i, isint=True), 0)
            self.set(self.M("sg", i), k(LV.PK_TICK if i == 0 else 0.0))
        p.iconst(0, 0)
        self.st(self.M("snx", isint=True), 0)
        self.set(self.M("fk"), k(LV._decay(LV.PK_FAST)))
        self.set(c("ir0"), c("r0") * k(1.0 / LV.FS))
        self.set(c("fi"), sin_turns(c("ir0")) * k(LV.PK_Q2))
        self.set(c("en"), recip(k(1.0) + c("fi")))
        self.set(self.M("bb"), c("fi") * c("en"))
        self.set(self.M("ba1"), (k(-2.0) * sin_turns(c("ir0") + k(0.25))) * c("en"))
        self.set(self.M("ba2"), (k(1.0) - c("fi")) * c("en"))
        self.set(self.M("menv"), k(1.0))
        self.iset(self.M("mon", isint=True), 1)

    def metal_hit(self) -> None:
        """live.Hit's METAL words and Voice.trig's start of it (a HAT trig); RIFT v0.49: pages 2 and 3 (hat_pages)"""
        p, C = self.p, self.L.C
        V, Vi, c = self.V, self.Vi, self.c
        e = self.e
        self.set(c("x"), self.e(7) * k(LV.INV127))
        self.set(c("r0"), k(LV.M_BASE) * c("tune"))
        # QNTY over 64's stretch (0 at 64 and under) and LAYER's drop (exactly 1 at 0): both always applied, each
        # exact at its default (x (1 + (r - 1) 0) and x 1), so no test an oscillator (the DSP image's room)
        self.set(c("pn"), mx((e(16) - k(64.0)) * k(3.0 / 63.0), k(0.0)))
        self.set(c("en"), exp2f((e(21) * k(LV.INV127)) * k(-2.0)))  # LAYER's drop
        for i in range(LV.M_OSC):
            def lo(i=i):
                self.set(c("ir0"), c("x") * k(2.0))
                self.set(c("fi"), k(LV.M_HARM[i]) * (k(1.0) - c("ir0")) + k(LV.M_808[i]) * c("ir0"))

            def hi(i=i):
                self.set(c("ir0"), (c("x") - k(0.5)) * k(2.0))
                self.set(c("fi"), k(LV.M_808[i]) * (k(1.0) - c("ir0")) + k(LV.M_WIDE[i]) * c("ir0"))
            self.cmp(c("x"), "LT", k(0.5), lo, hi)
            self.set(c("fi"), c("fi") * (k(1.0) + (c("fi") - k(1.0)) * c("pn")))
            if i < 3:
                self.set(c("fi"), c("fi") * c("en"))
            self.set(self.M("minc", i), mn((c("r0") * c("fi")) * k(float(F(F(1.0) / F(LV.FS)))), k(LV.M_INC_MAX)))
            self.set(self.M("mph", i), k(LV.M_PH0[i]))
        self.set(c("pn"), self.e(4) * k(LV.INV127))
        self.set(c("en"), (k(0.02) + k(0.4) * (c("pn") * c("pn"))) * exp2f((self.e(3) - k(64.0)) * k(1.0 / 64.0)))
        self.cmp(e(14), "NE", k(127.0), lambda: (
            self.set(c("pn"), e(14) * k(LV.INV127)),
            self.set(c("en"), c("en") * (k(0.04) + k(0.96) * (c("pn") * c("pn"))))))
        self.rt("j_mk", self.mk_of_en)
        self.set(self.M("mgs"), ((self.e(6) * k(LV.INV127)) * c("vv")) * k(LV.M_GS))
        self.set(self.M("mgn"), ((self.e(5) * k(LV.INV127)) * c("vv")) * k(LV.M_GN))
        self.set(self.M("menv"), k(1.0))
        self.layer_words(1, LV.M_HA1, LV.M_HA2, (LV.M_BB, LV.M_BA1, LV.M_BA2), LV.M_NG, 1.0, 0.5, LV.M_GB)
        self.rt("j_hat", self.hat_pages)
        self.iset(self.M("mon", isint=True), 1)

    def hat_pages(self) -> None:
        """RIFT v0.49: live.Hit's HAT pages 2 and 3 (each word changed only when its knob is moved) and Voice.trig's
        MEM; after metal_hit's minc, mph, mk, mgs, mgn, menv and layer_words"""
        p, c, e, M = self.p, self.c, self.e, self.M
        self.cmp(e(21), "NE", k(0.0), lambda: self.set(M("dw"), (e(21) * k(LV.INV127)) * k(1.5)))

        def fewer():                            # QNTY under 64: NQ = 1 + int(k 5/64) oscillators
            self.ev(w(e(16) * k(5.0 / 64.0)), 0)
            p.trunc(0, 0)
            p.inc(0)                          # RIFT v0.56: was R12 = 1; R0 += R12
            p.st(self.L.C["cnt1"], 0)
            for i in range(LV.M_OSC):
                self.ld(0, self.ci("cnt1"))
                p.iconst(1, i)
                p.if_(0, "GT", 1, lambda i=i: self.fz(M("mph", i)),
                      lambda i=i: (self.fz(M("minc", i)), self.set(M("mph", i), k(0.5))), kind="i")
            self.ld(0, self.ci("cnt1"))
            p.iconst(12, 0)
            p.float_(0, 0, 12)
            p.st(self.L.C["x"], 0)
            self.set(M("qa"), k(float(LV.M_OSC)) - c("x"))
            self.set(M("qg"), k(6.0) * recip(c("x")))
        self.cmp(e(16), "LT", k(64.0), fewer)
        self.cmp(e(13), "NE", k(0.0), lambda: self.set(M("rmx"), e(13) * k(LV.INV127)))

        def aval():
            self.set(c("x"), e(8) * k(LV.INV127))
            self.ev(w(k(38.0) * (c("x") * c("x")) + k(0.5)), 0)
            p.trunc(0, 0)
            p.iconst(12, 2)
            p.iop(0, 12, "+", 0)
            self.st(M("crush", isint=True), 0)
        self.cmp(e(8), "NE", k(0.0), aval)

        def band():                             # CAP, IND
            self.set(c("x"), mn(k(10500.0) * exp2f((e(9) - k(64.0)) * k(1.0 / 16.0)), k(18000.0)))
            self.set(c("fi"), mn(mx(k(1.0 / 2.4) * exp2f((k(64.0) - e(10)) * k(1.0 / 16.0)), k(1.0 / 32.0)), k(2.0)))
            self.set(c("ir0"), c("x") * k(1.0 / LV.FS))
            self.set(c("fi"), sin_turns(c("ir0")) * c("fi"))
            self.set(c("en"), recip(k(1.0) + c("fi")))
            self.set(M("bb"), c("fi") * c("en"))
            self.set(M("ba1"), (k(-2.0) * sin_turns(c("ir0") + k(0.25))) * c("en"))
            self.set(M("ba2"), (k(1.0) - c("fi")) * c("en"))
        self.cmp(e(9), "NE", k(64.0), lambda: self.rt("j_hband", band),
                 lambda: self.cmp(e(10), "NE", k(64.0), lambda: self.rt("j_hband", band)))

        def bias():
            self.set(c("x"), exp2f((e(11) * k(LV.INV127)) * k(-6.0)))
            self.set(M("ha1"), expf(k(0.0) - k(LV.H_W1) * c("x")))
            self.set(M("ha2"), expf(k(0.0) - k(LV.H_W2) * c("x")))
        self.cmp(e(11), "NE", k(0.0), bias)
        self.cmp(e(12), "NE", k(64.0), lambda: self.set(M("bw"), k(0.5) * exp2f((e(12) - k(64.0)) * k(1.0 / 12.0))))
        self.cmp(e(15), "NE", k(100.0), lambda: self.set(M("ng"), k(LV.M_NG) * exp2f((e(15) - k(100.0)) * k(1.0 / 5.0))))
        self.cmp(e(23), "NE", k(0.0), lambda: self.set(M("gb"), M("gb") * exp2f((e(23) * k(LV.INV127)) * k(5.0))))

        def bursts():                           # POL's tick, PULS's three repeats
            p.iconst(0, 0)
            self.st(M("st", 0, isint=True), 0)
            self.st(M("snx", isint=True), 0)
            p.iconst(0, -1)
            for i in (1, 2, 3):
                self.st(M("st", i, isint=True), 0)
            for i in range(4):
                self.fz(M("sg", i))
            self.cmp(e(17), "NE", k(0.0), lambda: self.set(M("sg", 0), (e(17) * k(LV.INV127)) * k(16.0)))
            self.set(M("fk"), k(LV._decay(LV.H_TICK)))

            def rep():
                def roll():
                    self.set(c("x"), k(0.06) * exp2f((k(64.0) - e(18)) * k(1.0 / 19.0)))
                    for i in (1, 2, 3):
                        self.set(M("sg", i), k(LV.H_ROLL[i - 1]))

                def echo():
                    self.set(c("x"), k(0.08) + k(0.17) * (k(1.0) - e(18) * k(1.0 / 64.0)))
                    for i in (1, 2, 3):
                        self.set(M("sg", i), k(LV.H_ECHO[i - 1]))
                self.cmp(e(18), "GT", k(64.0), roll, echo)
                self.set(c("x"), c("x") * k(FS))
                for i in (1, 2, 3):
                    self.ev(w(c("x") * k(float(i))), 0)
                    p.trunc(0, 0)
                    self.st(M("st", i, isint=True), 0)
                self.set(M("fk"), M("mk"))
            self.cmp(e(18), "NE", k(64.0), rep)
        self.cmp(e(17), "NE", k(0.0), lambda: self.rt("j_hbursts", bursts),
                 lambda: self.cmp(e(18), "NE", k(64.0), lambda: self.rt("j_hbursts", bursts)))
        self.cmp(e(19), "NE", k(0.0), lambda: self.set(M("slw"), k(1.0) - expf(
            k(0.0) - k(LV.H_WS) * exp2f((e(19) * k(LV.INV127)) * k(-6.5)))))
        self.cmp(e(20), "NE", k(64.0), lambda: self.set(M("msw"), exp2f(((e(20) - k(64.0)) * k(1.0 / 64.0)) * k(0.04))))

        def mem():                              # Voice.trig's MEM: three draws of METAL's noise
            self.set(c("x"), e(22) * k(LV.INV127))
            self.set(c("ir0"), exp2f(c("x") * Fn_bm()))
            for i in range(LV.M_OSC):
                self.set(M("minc", i), mn(M("minc", i) * c("ir0"), k(LV.M_INC_MAX)))
            self.set(c("ir0"), (c("x") * k(0.8)) * Fn_bm())
            self.set(M("mgs"), M("mgs") * (k(1.0) + c("ir0")))
            self.set(M("mgn"), M("mgn") * (k(1.0) - c("ir0")))
            self.set(M("menv"), k(1.0) + (c("x") * k(0.5)) * Fn_bm())
        self.cmp(e(22), "NE", k(0.0), mem)

    def mk_of_en(self) -> None:
        """RIFT v0.46: the layer's decay a sample for an e-fold time of EN seconds (one routine for three callers)"""
        self.set(self.M("mk"), decay(self.c("en")))

    def layer_words(self, mosc: int, ha1, ha2, bq, ng, hw, bw, gb) -> None:
        """RIFT v0.46: the layer's coefficients (live.Hit; BQ the band-pass's three, or None: set by the caller) and the
        voice's start (no bursts, no hold)"""
        self.iset(self.M("mosc", isint=True), mosc)
        self.iset(self.M("hold", isint=True), 1)
        self.iset(self.M("hc", isint=True), 0)
        self.iset(self.M("si", isint=True), 0)
        self.iset(self.M("snx", isint=True), -1)
        self.fz(self.M("fenv"))
        self.fz(self.M("fk"))
        self.fz(self.M("sfin"))
        self.set(self.M("ha1"), k(ha1))
        self.set(self.M("ha2"), k(ha2))
        if bq is not None:
            for nm, x in zip(("bb", "ba1", "ba2"), bq):
                self.set(self.M(nm), k(x))
        for nm, x in (("ng", ng), ("hw", hw), ("bw", bw), ("gb", gb)):
            self.set(self.M(nm), k(x))

    def snare_hit(self) -> None:
        """RIFT v0.46: live.Hit's SNARE layer (WIRE over 96) and Voice.trig's start of it"""
        p, c = self.p, self.c
        self.set(c("x"), (self.e(7) - k(96.0)) * k(1.0 / 31.0))
        self.fz(self.M("mgs"))
        self.set(self.M("mgn"), c("x") * c("vv"))
        self.set(self.c("en"), k(0.022) * exp2f(k(4.4919) * (self.e(3) * k(LV.INV127))))
        self.rt("j_mk", self.mk_of_en)
        self.layer_words(0, LV.SN_HA1, 1.0, (LV.SN_BB, LV.SN_BA1, LV.SN_BA2), 1.0, 0.8, 0.9, LV.SN_GB)
        self.ev(w((k(5.0) * (c("x") * c("x"))) + k(0.5)), 0)
        p.trunc(0, 0)
        p.iconst(12, 1)
        p.iop(0, 12, "+", 0)
        self.st(self.M("hold", isint=True), 0)
        self.set(self.M("menv"), k(1.0))
        self.iset(self.M("mon", isint=True), 1)

    def clap_hit(self) -> None:
        """RIFT v0.46: live.Hit's CLAP layer (REBD over 64) and Voice.trig's start of it"""
        p, c = self.p, self.c
        self.set(c("x"), (self.e(5) - k(64.0)) * k(1.0 / 63.0))
        self.fz(self.M("mgs"))
        self.set(self.M("mgn"), c("x") * c("vv"))
        self.set(c("pn"), self.e(4) * k(LV.INV127))
        self.set(c("r0"), (k(0.0004) + k(0.016) * (c("pn") * c("pn"))) * k(FS))
        self.layer_words(0, LV.CL_HA1, 1.0, None, 1.0, 0.25, 1.6, LV.CL_GB)
        for i, a in enumerate(LV.CL_AT):
            self.ev(w(c("r0") * k(a)), 0)
            p.trunc(0, 0)
            self.st(self.M("st", i, isint=True), 0)
            self.set(self.M("sg", i), k(LV.CL_GAINS[i]))
        self.ld(0, self.M("st", 0, isint=True))
        self.st(self.M("snx", isint=True), 0)
        self.set(self.M("sfin"), k(LV.CL_TAIL))
        self.set(self.M("fk"), k(LV._decay(LV.CL_FAST)))          # (a constant: live's own value)
        self.set(c("pn"), self.e(7) * k(LV.INV127))
        self.set(c("en"), (k(0.02) + k(0.25) * (c("pn") * c("pn"))) + k(0.1) * (self.e(3) * k(LV.INV127)))
        self.rt("j_mk", self.mk_of_en)
        self.fz(self.M("menv"))
        self.set(c("x"), k(1150.0) * exp2f((self.e(1) - k(64.0)) * k(1.0 / 40.0)))
        self.set(c("ir0"), c("x") * k(1.0 / LV.FS))
        self.set(c("fi"), sin_turns(c("ir0")) * k(LV.CL_Q2))
        self.set(c("en"), recip(k(1.0) + c("fi")))
        self.set(self.M("bb"), c("fi") * c("en"))
        self.set(self.M("ba1"), (k(-2.0) * sin_turns(c("ir0") + k(0.25))) * c("en"))
        self.set(self.M("ba2"), (k(1.0) - c("fi")) * c("en"))
        self.iset(self.M("mon", isint=True), 1)

    def metal_sample(self) -> None:
        """live.Voice.block's METAL lines: c('y') += the layer (the network's share M_NG)"""
        p = self.p
        V, c = self.V, self.c
        self.fz(c("d"))

        def oscs():
            if FAST_EDGE:                       # RIFT v0.49: the oscillators in registers (d F8, the ring F9), bit for bit
                p.fconst(8, 0.0)
                p.fconst(9, 1.0)
                p.fconst(12, 1.0)
                p.fconst(13, 0.5)
                p.fconst(14, 0.0)
                for i in range(LV.M_OSC):
                    a_ph = self.M("mph", i).a
                    p.ld(0, a_ph)
                    p.ld(1, self.M("minc", i).a)
                    p.fop(0, 0, "+", 1)
                    p.if_(0, "GE", 12, lambda: p.fop(0, 0, "-", 12))
                    p.st(a_ph, 0)
                    p.if_(0, "LT", 13, lambda: p.fop(8, 8, "+", 12),
                          lambda: (p.fop(8, 8, "-", 12), p.fop(9, 14, "-", 9)))
                p.st(self.L.C["d"], 8)
                p.st(self.L.C["o"], 9)
            else:
                for i in range(LV.M_OSC):
                    ph = self.M("mph", i)
                    self.set(ph, ph + self.M("minc", i))
                    self.cmp(ph, "GE", k(1.0), lambda ph=ph: self.set(ph, ph - k(1.0)))
                    self.cmp(ph, "LT", k(0.5), lambda: self.set(c("d"), c("d") + k(1.0)),
                             lambda: (self.set(c("d"), c("d") - k(1.0)), self.set(c("o"), k(0.0) - c("o"))))
            # RIFT v0.49: HAT's QNTY under 64 (the silent ones' -1 each taken off) and CHAOS (the ring blended in)
            self.cmp(self.M("qg"), "NE", k(0.0), lambda: self.set(c("d"), (c("d") + self.M("qa")) * self.M("qg")))
            self.cmp(self.M("rmx"), "NE", k(0.0), lambda: self.set(
                c("d"), c("d") + self.M("rmx") * (k(6.0) * c("o") - c("d"))))
        self.set(c("o"), k(1.0))
        self.icmp(self.M("mosc", isint=True), "NE", 0, oscs)
        # RIFT v0.46: a burst on its sample (CLAP: SNX the next one's, -1 none)
        self.ld(13, self.Vi("n"))
        self.ld(14, self.M("snx", isint=True))
        p.if_(13, "EQ", 14, self.burst, kind="i")

        def held():
            self.icmp(self.M("hc", isint=True), "EQ", 0, lambda: self.set(self.M("mz"), Fn_bm()))
            self.set(c("r"), self.M("mz"))
            self.ld(13, self.M("hc", isint=True))
            p.iconst(12, 1)
            p.iop(13, 12, "+", 13)
            self.ld(14, self.M("hold", isint=True))
            p.if_(13, "GE", 14, lambda: p.iconst(13, 0), kind="i")
            self.st(self.M("hc", isint=True), 13)
        self.icmp(self.M("hold", isint=True), "EQ", 1, lambda: self.set(c("r"), Fn_bm()), held)
        self.set(c("m"), (self.M("menv") + self.M("fenv")) * (self.M("mgs") * c("d") + self.M("mgn") * c("r")))
        self.set(self.M("menv"), self.M("menv") * self.M("mk"))
        self.set(self.M("fenv"), self.M("fenv") * self.M("fk"))
        f = lambda j: self.M("mf", j)                 # noqa: E731
        self.set(c("u"), self.M("ha1") * ((f(1) + c("m")) - f(0)))
        self.set(f(0), c("m"))
        self.set(f(1), c("u"))
        self.set(c("dn"), self.M("ha2") * ((f(3) + c("u")) - f(2)))
        self.set(f(2), c("u"))
        self.set(f(3), c("dn"))
        self.set(c("dv"), (self.M("bb") * (c("m") - f(5)) - self.M("ba1") * f(6)) - self.M("ba2") * f(7))
        self.set(f(5), f(4))
        self.set(f(4), c("m"))
        self.set(f(7), f(6))
        self.set(f(6), c("dv"))
        self.set(c("x"), c("dn") * self.M("hw") + c("dv") * self.M("bw"))
        # RIFT v0.49: HAT's LAYER (the oscillators unfiltered), SLEW (a low-pass), AVAL (the rate held down)
        self.cmp(self.M("dw"), "NE", k(0.0), lambda: self.set(c("x"), c("x") + c("m") * self.M("dw")))

        def slew():
            self.set(self.M("sly"), self.M("sly") + self.M("slw") * (c("x") - self.M("sly")))
            self.set(c("x"), self.M("sly"))
        self.cmp(self.M("slw"), "NE", k(0.0), slew)

        def crush():
            self.icmp(self.M("chc", isint=True), "EQ", 0, lambda: self.set(self.M("chx"), c("x")))
            self.set(c("x"), self.M("chx"))
            self.ld(13, self.M("chc", isint=True))
            p.iconst(12, 1)
            p.iop(13, 12, "+", 13)
            self.ld(14, self.M("crush", isint=True))
            p.if_(13, "GE", 14, lambda: p.iconst(13, 0), kind="i")
            self.st(self.M("chc", isint=True), 13)
        self.icmp(self.M("crush", isint=True), "NE", 1, crush)
        self.set(c("y"), c("y") * self.M("ng") + c("x") * self.M("gb"))

    def burst(self) -> None:
        """RIFT v0.46: CLAP's burst SI (live.Voice.block's): its gain onto FENV, the tail's onto MENV at the last; SNX
        the next one's sample, or -1"""
        p = self.p
        for i in (3, 2, 1, 0):                   # (the last first: SI set to i + 1 is never seen again this sample)
            def at(i=i):
                self.set(self.M("fenv"), self.M("fenv") + self.M("sg", i))
                if i == 3:
                    self.set(self.M("menv"), self.M("menv") + self.M("sfin"))
                    p.iconst(0, -1)
                else:
                    self.ld(0, self.M("st", i + 1, isint=True))
                self.st(self.M("snx", isint=True), 0)
                self.iset(self.M("si", isint=True), i + 1)
            self.icmp(self.M("si", isint=True), "EQ", i, at)

    def _copy_int(self) -> None:
        p = self.p
        self.ptr(3, "pa")
        p.ldi(0, 0, 3)
        self.ptr(4, "pb")
        p.sti(0, 4, 0)

    def _copy_addr(self) -> None:
        """a branch's node index from the table, kept in the voice as that node's address (v0.43: the
        per-sample edge reads it as is, no index arithmetic)"""
        p, C = self.p, self.L.C
        self.ptr(3, "pa")
        p.ldi(0, 0, 3)
        p.lsh(0, 0, 2)
        p.ld(12, C["vba"])
        p.iop(0, 12, "+", 0)
        p.iconst(12, 4 * VOICE["v"])
        p.iop(0, 12, "+", 0)
        self.ptr(4, "pb")
        p.sti(0, 4, 0)

    def _copy_words(self, toff: int, dst: int, n: int) -> None:
        p, C = self.p, self.L.C
        p.ld(12, C["tb"])
        p.iconst(13, 4 * toff)
        p.iop(12, 12, "+", 13)
        p.st(C["pa"], 12)
        self.setw("pb", dst)
        self.each(n, lambda: self._copy_int(), [("pa", 4), ("pb", 4)])

    def _scale(self, m0: Mv, count, by: Mv) -> None:
        """m0's array (from m0, COUNT words: a constant or an int word) *= by"""
        p, C = self.p, self.L.C
        self.setw("pp", m0.a)

        def one():
            self.ptr(4, "pp")
            self.set(Mv("i", 4, 0), Mv("i", 4, 0) * by)
        self.each(count, one, [("pp", 4)])

    def rows(self) -> None:
        """live._apply, row by row"""
        p, C, L = self.p, self.L.C, self.L
        c, ci = self.c, self.ci
        p.ld(12, C["tb"])
        p.iconst(13, 4 * TB["nrows"])
        p.iop(12, 12, "+", 13)
        p.seti(3, 12)
        p.ldi(0, 0, 3)
        p.st(C["cnt1"], 0)
        p.ld(12, C["tb"])
        p.iconst(13, 4 * TB["rows"])
        p.iop(12, 12, "+", 13)
        p.st(C["rp"], 12)

        def one():
            self.ptr(3, "rp")
            p.ldi(0, 0, 3)                                      # the control's index
            p.lsh(0, 0, 2)
            p.iconst(12, L.A["eff"])
            p.iop(0, 12, "+", 0)
            p.seti(4, 0)
            p.ldi(0, 0, 4)
            p.st(C["kq"], 0)                                    # k (a float)
            self.ptr(3, "rp")
            p.ldi(0, 1, 3)
            p.st(C["tgt"], 0)
            p.ldi(0, 2, 3)
            p.st(C["mask"], 0)
            p.ldi(0, 3, 3)
            p.st(C["kind"], 0)
            p.ldi(0, 4, 3)
            p.st(C["amt"], 0)
            q = c("kq") * k(LV.INV127)
            cc = (c("kq") - k(64.0)) * k(1.0 / 64.0)

            def kexp():
                self.set(c("f"), exp2f(c("amt") * cc))

            def kexpq():
                self.set(c("f"), exp2f(c("amt") * (q - k(1.0))))

            def kexpp():
                self.set(c("f"), exp2f(c("amt") * (q - k(LV.PCT["PROBE"]))))

            def kmulq():
                self.set(c("f"), k(1.0) + c("amt") * q)

            def kadd():
                self.set(c("f"), c("amt") * q)

            def khyst():
                self.set(c("f"), k(0.5) - c("amt") * q)
            self.icmp(ci("kind"), "EQ", 0, kexp, lambda: self.icmp(ci("kind"), "EQ", 1, kexpq, lambda: self.icmp(
                ci("kind"), "EQ", 2, kexpp, lambda: self.icmp(ci("kind"), "EQ", 3, kmulq, lambda: self.icmp(
                    ci("kind"), "EQ", 4, kadd, khyst)))))

            def scalar():                       # pf sat ilen bias mem: ps[tgt - 11]
                p.ld(0, C["tgt"])
                p.iconst(12, 11)
                p.iop(0, 0, "-", 12)
                p.lsh(0, 0, 2)
                p.iconst(12, L.A["ps"])
                p.iop(0, 12, "+", 0)
                p.st(C["pp"], 0)
                self.ptr(4, "pp")
                self.icmp(ci("kind"), "EQ", 4, lambda: self.set(Mv("i", 4, 0), Mv("i", 4, 0) + c("f")),
                          lambda: self.set(Mv("i", 4, 0), Mv("i", 4, 0) * c("f")))

            def array():
                def edge():
                    p.ld(0, C["tgt"])
                    p.iconst(12, 4 * EM)
                    p.mul_ssi(0, 0, 12)
                    p.iconst(12, L.A["ar"])
                    p.iop(0, 12, "+", 0)
                    p.st(C["pp"], 0)
                    self.ld(0, self.Vi("E"))
                    p.st(C["cnt0"], 0)

                def node():
                    p.ld(0, C["tgt"])
                    p.iconst(12, 8)
                    p.iop(0, 0, "-", 12)
                    p.iconst(12, 4 * NM)
                    p.mul_ssi(0, 0, 12)
                    p.iconst(12, L.A["ar"] + 4 * AR_NODE)
                    p.iop(0, 12, "+", 0)
                    p.st(C["pp"], 0)
                    p.iconst(0, NM)
                    p.st(C["cnt0"], 0)
                p.ld(0, C["tgt"])
                p.iconst(1, 8)
                p.if_(0, "LT", 1, edge, node, kind="i")
                if FAST_EDGE:                   # RIFT v0.49: the elements in registers (f F8, kind R9, mask R10, bit R11)
                    p.ld(8, C["f"])
                    p.ld(9, C["kind"])
                    p.ld(10, C["mask"])
                    p.iconst(11, 1)
                    p.ld(12, C["pp"])
                    p.seti(4, 12)
                    p.ld(14, C["cnt0"])

                    def apply_r():
                        p.ldi(1, 0, 4)
                        p.iconst(12, 5)
                        p.if_(9, "EQ", 12, lambda: p.fpass(1, 8), lambda: (p.iconst(12, 4), p.if_(
                            9, "EQ", 12, lambda: p.fop(1, 1, "+", 8), lambda: p.fop(1, 1, "*", 8), kind="i")), kind="i")
                        p.sti(0, 4, 1)

                    def el_r():
                        p.iop(0, 10, "AND", 11)
                        p.ifz(10, "EQ", lambda: p.iconst(0, 1))
                        p.ifz(0, "NE", apply_r)
                        p.ldpost(1, 4)
                        p.iop(11, 11, "+", 11)
                    p.loop_r(14, None, el_r, one=13)
                    return
                self.setw("bit", 1)

                def el():
                    def apply():
                        self.ptr(4, "pp")
                        self.icmp(ci("kind"), "EQ", 5, lambda: self.set(Mv("i", 4, 0), c("f")),
                                  lambda: self.icmp(ci("kind"), "EQ", 4, lambda: self.set(Mv("i", 4, 0), Mv("i", 4, 0) + c("f")),
                                                    lambda: self.set(Mv("i", 4, 0), Mv("i", 4, 0) * c("f"))))
                    p.ld(0, C["mask"])
                    p.ld(1, C["bit"])
                    p.iop(1, 0, "AND", 1)

                    def test():
                        p.ifz(1, "NE", apply)
                    p.ifz(0, "EQ", apply, test)
                    self.bump("pp", 4)
                    p.ld(8, C["bit"])
                    p.iop(8, 8, "+", 8)
                    p.st(C["bit"], 8)
                FP_.FP.ivloop(self, "cnt0", el)
            p.ld(0, C["tgt"])
            p.iconst(1, 11)
            p.if_(0, "GE", 1, scalar, array, kind="i")
            self.bump("rp", 20)
        self.ivloop("cnt1", one)

    def page4(self) -> None:
        p, C, L = self.p, self.L.C, self.L
        V, Vi, c, ci = self.V, self.Vi, self.c, self.ci
        # INJ
        self.opt(1)

        def inj_pat():
            self.fz(c("tot"))
            self.setw("pp", self.ar("inj").a)
            self.each(Vi("N"), lambda: (self.ptr(4, "pp"), self.set(c("tot"), c("tot") + FP_.ab(Mv("i", 4, 0)))),
                      [("pp", 4)])
            p.ld(0, C["o"])
            p.iconst(12, 1)
            p.iop(0, 0, "-", 12)
            p.iconst(12, 4 * NM)
            p.mul_ssi(0, 0, 12)
            p.ld(12, C["tb"])
            p.iop(0, 12, "+", 0)
            p.iconst(12, 4 * TB["pat"])
            p.iop(0, 12, "+", 0)
            p.st(C["pa"], 0)
            self.setw("pp", self.ar("inj").a)

            def one():
                self.ptr(3, "pa")
                self.ptr(4, "pp")
                self.set(Mv("i", 4, 0), Mv("i", 3, 0) * c("tot"))
            self.each(NM, one, [("pa", 4), ("pp", 4)])
        p.ld(0, C["o"])
        p.ifz(0, "NE", inj_pat)
        # JUNC
        self.setw("trans", 0)
        self.opt(2)

        def j_diode():
            self.ptr_to("pp", ("v", "diode"))
            self.each(Vi("E"), lambda: (self.ptr(4, "pp"), self.p.iconst(0, 1), self.p.sti(0, 4, 0)), [("pp", 4)])
            self._fill(self.ar("hy"), Vi("E"), k(0.9))

        def j_mixed():
            self.ptr_to("pp", ("v", "diode"))

            def one():
                self.ptr(4, "pp")
                p.ld(0, C["ix"])
                p.iconst(12, 1)
                p.iop(0, 0, "AND", 12)
                p.sti(0, 4, 0)
            self.each(Vi("E"), one, [("pp", 4)])
        self.icmp(ci("o"), "EQ", 1, j_diode, lambda: self.icmp(ci("o"), "EQ", 2, lambda: self.setw("trans", 1),
                  lambda: self.icmp(ci("o"), "EQ", 3, lambda: self._fill(self.ar("hy"), Vi("E"), k(0.2)),
                                    lambda: self.icmp(ci("o"), "EQ", 4, j_mixed))))
        p.ld(0, C["trans"])
        self.st(Vi("trans"), 0)
        # PICK
        self.opt(3)

        def pick():
            self.fz(c("sv"))
            self.setw("pp", self.ar("pv").a)
            self.each(Vi("N"), lambda: (self.ptr(4, "pp"), self.set(c("sv"), c("sv") + FP_.ab(Mv("i", 4, 0)))),
                      [("pp", 4)])
            self.setw("pp", self.ar("pj").a)
            self.each(Vi("E"), lambda: (self.ptr(4, "pp"), self.set(c("sv"), c("sv") + FP_.ab(Mv("i", 4, 0)))),
                      [("pp", 4)])
            self.set(c("amt"), c("sv") + k(0.05))
            self._fill(self.ar("pv"), NM, k(0.0))
            self._fill(self.ar("pj"), Vi("E"), k(0.0))

            def diff():
                self.set(self.ar("pv", 0), c("amt") * k(0.5))
                self._node_at(lambda m: self.set(m, k(0.0) - c("amt") * k(0.5)))

            def edge():
                self.setw("pp", self.ar("pj").a)
                self.ld(0, Vi("E"))
                p.iconst(12, 1)
                p.iop(0, 0, "-", 12)
                p.lsh(0, 0, 2)
                p.ld(12, C["pp"])
                p.iop(12, 12, "+", 0)
                p.seti(4, 12)
                self.set(Mv("i", 4, 0), c("amt"))

            def bus():
                self.ld(0, Vi("N"))
                p.iconst(12, 0)
                p.float_(0, 0, 12)
                p.st(C["x"], 0)
                self.set(c("y"), c("amt") * recip(c("x")))
                self._fill(self.ar("pv"), Vi("N"), c("y"))
            self.icmp(ci("o"), "EQ", 1, lambda: self.set(self.ar("pv", 0), c("amt")), lambda: self.icmp(
                ci("o"), "EQ", 2, lambda: self.set(self.ar("pj", 0), c("amt")), lambda: self.icmp(
                    ci("o"), "EQ", 3, diff, lambda: self.icmp(
                        ci("o"), "EQ", 4, lambda: (self.set(self.P("pf"), self.P("pf") + k(4.0) * c("amt")),
                                                   self.set(self.ar("pv", 0), c("amt") * k(0.25))),   # v0.43 J-B1
                        lambda: self.icmp(ci("o"), "EQ", 5, edge, bus)))))
        p.ld(0, C["o"])
        p.ifz(0, "NE", pick)
        # RAIL
        self.opt(5)
        self.icmp(ci("o"), "EQ", 1, lambda: self.set(self.P("sat"), self.P("sat") * k(3.0)),
                  lambda: self.icmp(ci("o"), "EQ", 2, lambda: self._scale(self.ar("drop"), Vi("E"), Kc(2.0))))
        # BEHV
        self.opt(7)

        def disch():
            self._scale(self.ar("tr"), Vi("E"), Kc(0.25))
            self._scale(self.ar("loss"), Vi("E"), Kc(1.5))

        def aval():
            self._scale(self.ar("tr"), Vi("E"), Kc(2.0))
            self.setw("pp", self.ar("jit").a)
            self.each(Vi("E"), lambda: (self.ptr(4, "pp"), self.set(Mv("i", 4, 0), Mv("i", 4, 0) + k(0.5))), [("pp", 4)])

        def coll():
            self.setw("pp", self.ar("inj").a)

            def one():
                p.ld(0, C["ix"])
                p.iconst(12, 1)
                p.iop(0, 0, "AND", 12)

                def neg():
                    self.ptr(4, "pp")
                    self.set(Mv("i", 4, 0), k(0.0) - Mv("i", 4, 0))
                p.ifz(0, "NE", neg)
            self.each(NM, one, [("pp", 4)])
        self.icmp(ci("o"), "EQ", 1, disch, lambda: self.icmp(ci("o"), "EQ", 2, aval, lambda: self.icmp(
            ci("o"), "EQ", 3, coll, lambda: self.icmp(ci("o"), "EQ", 4, lambda: self._fill(self.ar("hy"), Vi("E"), k(0.05))))))

    def _node_at(self, setter) -> None:
        """pv[N // 2] (the PICK DIFF's minus)"""
        p, C = self.p, self.L.C
        self.ld(0, self.Vi("N"))
        p.lsh(0, 0, -1)
        p.lsh(0, 0, 2)
        p.iconst(12, self.ar("pv").a)
        p.iop(0, 12, "+", 0)
        p.seti(4, 0)
        setter(Mv("i", 4, 0))

    def _fill(self, m0: Mv, count, val) -> None:
        self.setw("pp", m0.a)
        self.each(count, lambda: (self.ptr(4, "pp"), self.set(Mv("i", 4, 0), val)), [("pp", 4)])

    def hit_derived(self) -> None:
        """live.Hit's last lines (Voice.trig's are hit_state)"""
        p, C, L = self.p, self.L.C, self.L
        V, Vi, c, ci = self.V, self.Vi, self.c, self.ci
        if LV.HALF:                             # RIFT v0.53 (live.HALF): the HALF_TYPES (HAT since v0.53), their network at half rate
            self.iset(self.M("hlf", isint=True), 0)
            self.ld(0, self.e(0))
            p.trunc(0, 0)
            self.st(self.M("ti", isint=True), 0)        # (the type index, read again by _trig_layers)

            def half_on():
                self.iset(self.M("hlf", isint=True), 1)
            for n_, ty in enumerate(LV.HALF_TYPES):
                if n_:
                    self.ld(0, self.M("ti", isint=True))
                p.iconst(1, TYPES.index(ty))
                p.if_(0, "EQ", 1, half_on, kind="i")
        hl = (lambda body: self.icmp(self.M("hlf", isint=True), "NE", 0, body)) if LV.HALF else (lambda body: None)
        # edges: rate drop damp th tl tr jit pj (diode is in place)
        self.setw("ix", 0)
        self.setw("pa", L.A["ar"])
        self.ptr_to("pb", ("v", "rate"))

        def edge():
            # ar's arrays are 12 words apart; the voice's rate .. pj are EM apart in the order
            # rate drop damp th tl tr jit diode pj
            self.ptr(3, "pa")
            self.ptr(4, "pb")
            o = {nm: T_.EDGE_T.index(nm) * EM for nm in T_.EDGE_T}
            vo = {nm: VOICE[nm] - VOICE["rate"] for nm in ("rate", "drop", "damp", "th", "tl", "tr", "jit", "pj")}
            self.set(Mv("i", 4, vo["rate"]), Mv("i", 3, o["rate"]))
            self.set(Mv("i", 4, vo["drop"]), Mv("i", 3, o["drop"]))
            self.set(Mv("i", 4, vo["damp"]), decay(Mv("i", 3, o["loss"])))
            self.set(c("x"), mx(Mv("i", 3, o["th"]), k(0.0)))
            self.set(Mv("i", 4, vo["th"]), c("x"))
            self.set(Mv("i", 4, vo["tl"]), c("x") * Mv("i", 3, o["hy"]))
            self.set(Mv("i", 4, vo["tr"]), mn(mx(Mv("i", 3, o["tr"]), k(0.0)), k(0.5)))
            hl(lambda: (self.set(Mv("i", 4, vo["damp"]), Mv("i", 4, vo["damp"]) * Mv("i", 4, vo["damp"])),
                        self.set(Mv("i", 4, vo["tr"]), (k(2.0) - Mv("i", 4, vo["tr"])) * Mv("i", 4, vo["tr"]))))
            self.set(Mv("i", 4, vo["jit"]), Mv("i", 3, o["jit"]))
            self.set(Mv("i", 4, vo["pj"]), Mv("i", 3, o["pj"]))
        self.each(Vi("E"), edge, [("pa", 4), ("pb", 4)])
        # nodes: sh (N), inj and pv (N)
        self.setw("pa", L.A["ar"] + 4 * AR_NODE)
        self.ptr_to("pb", ("v", "sh"))

        def node():
            self.ptr(3, "pa")
            self.ptr(4, "pb")
            so = {nm: VOICE[nm] - VOICE["sh"] for nm in ("sh", "inj", "pv")}
            self.set(Mv("i", 4, so["sh"]), decay(Mv("i", 3, 0)))
            hl(lambda: self.set(Mv("i", 4, so["sh"]), Mv("i", 4, so["sh"]) * Mv("i", 4, so["sh"])))
            self.set(Mv("i", 4, so["inj"]), (Mv("i", 3, NM) * c("g_inj")) * c("vv"))
            self.set(Mv("i", 4, so["pv"]), Mv("i", 3, 2 * NM))
        self.each(Vi("N"), node, [("pa", 4), ("pb", 4)])
        # ilen, w_inj, pf, sat, n_sat
        il = self.P("ilen")

        def lo():
            self.setw("x", 2)

        def hi():
            self.setw("x", 480)

        def mid():
            self.ld(0, il)
            p.trunc(0, 0)
            p.st(C["x"], 0)
        self.cmp(il, "LT", k(2.0), lo, lambda: self.cmp(il, "GT", k(480.0), hi, mid))
        p.ld(0, C["x"])
        self.st(Vi("ilen"), 0)
        p.iconst(12, 0)
        p.float_(0, 0, 12)
        p.st(C["y"], 0)
        self.set(V("w_inj"), k(2.0) * recip(c("y")))
        hl(lambda: self.set(V("w_inj"), V("w_inj") * k(2.0)))
        self.set(V("pf"), self.P("pf"))
        self.set(V("sat"), mx(self.P("sat"), k(0.25)))
        self.set(V("n_sat"), recip(V("sat")))
    def hit_state(self) -> None:
        """Voice.trig: MEM keeps a share of the last charge, BIAS, the state from zero (every trig, cached or not)"""
        p, C, L = self.p, self.L.C, self.L
        V, Vi, c, ci = self.V, self.Vi, self.c, self.ci
        self.set(c("keep"), self.P("mem"))
        self.ptr_to("pb", ("v", "v"))
        self.each(NM, lambda: self._keep(Vi("N")), [("pb", 4)])
        self.ptr_to("pb", ("v", "j"))
        self.each(EM, lambda: self._keep(Vi("E")), [("pb", 4)])
        self.cmp(self.P("bias"), "NE", k(0.0), lambda: self.set(V("v", 0), V("v", 0) + self.P("bias")))
        self.ptr_to("pb", ("v", "cond"))
        self.each(EM, lambda: (self.ptr(4, "pb"), self.p.iconst(0, 0), self.p.sti(0, 4, 0)), [("pb", 4)])
        self.iset(V("on"), 1)
        self.iset(Vi("n"), 0)
        self.iset(self.M("fixc", isint=True), 0)   # RIFT v0.46: the coefficients again from this hit
        self.fz(V("e0"))
        self.ptr_to("pb", ("v", "cc"))
        self.each(EM, lambda: (self.ptr(4, "pb"), self.set(Mv("i", 4, 0), k(1.0)),
                               self.set(Mv("i", 4, VOICE["ss"] - VOICE["cc"]), k(0.0))), [("pb", 4)])

    def _keep(self, count: Mv) -> None:
        """the word at pb: x keep while ix < COUNT, else 0"""
        p, C = self.p, self.L.C
        self.ptr(4, "pb")
        self.ld(1, count)
        p.ld(0, C["ix"])
        p.if_(0, "LT", 1, lambda: self.set(Mv("i", 4, 0), Mv("i", 4, 0) * self.c("keep")),
              lambda: self.fz(Mv("i", 4, 0)), kind="i")

    # -- live.Voice.block --------------------------------------------------------------------------------
    def render(self) -> None:
        p, C, L = self.p, self.L.C, self.L
        V, Vi, c, ci = self.V, self.Vi, self.c, self.ci
        self.icmp(self.M("mnq", isint=True), "EQ", 0, lambda: self.icmp(self.M("fixc", isint=True), "EQ", 0, self.coefs))   # RIFT v0.44 (QA M-B2): not for a rested network; v0.46: nor once fixed
        p.ld(9, L.t_word)                       # the slot's buffer (its pointer at BUFFERS + 4 t)
        p.lsh(12, 9, 2)
        p.iconst(11, BUFFERS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.st(C["outp"], 0)
        self.fz(c("peak"))
        self.fz(c("ratio"))                     # RIFT v0.44: the network's own peak this block (coefs is done with it)

        if LV.RETRIG_FADE:
            self.fz(self.M("fst"))
        self.ptr_to("pa", ("v", "j"))           # RIFT v0.49: the fast loops' addresses, once a block (pa, pp: the trig's words)
        self.ptr_to("pp", ("v", "v"))

        def morph():                            # RIFT v0.49: HAT's MORPH, a block at a time
            for i in range(LV.M_OSC):
                self.set(self.M("minc", i), mn(self.M("minc", i) * self.M("msw"), k(LV.M_INC_MAX)))
        self.icmp(self.M("mon", isint=True), "NE", 0, lambda: self.cmp(self.M("msw"), "NE", k(0.0), morph))

        def compute():
            def net():
                # the injection
                self.ld(0, Vi("n"))
                self.ld(1, Vi("ilen"))

                def inject():
                    self.ld(0, Vi("n"))
                    p.iconst(12, 0)
                    p.float_(0, 0, 12)
                    p.st(C["x"], 0)
                    self.ld(0, Vi("ilen"))
                    p.float_(0, 0, 12)
                    p.st(C["y"], 0)
                    self.set(c("wv"), sin_turns(((c("x") + k(0.5)) * recip(c("y"))) * k(0.5)))
                    self.set(c("wv"), (c("wv") * c("wv")) * V("w_inj"))
                    self.each4(Vi("N"), lambda: self.set(
                        Mv("i", 4, 0), Mv("i", 4, 0) + Mv("i", 4, VOICE["inj"] - VOICE["v"]) * c("wv")), "v")
                p.if_(0, "LT", 1, inject, kind="i")
                self.fz(c("flow"))
                if FAST_EDGE:
                    self.ptr(4, "pa")
                    self.ld(11, Vi("E"))
                    p.loop_r(11, None, lambda: (self.edge_fast(), p.ldpost(0, 4)), one=12)
                    self.probe_fast()
                else:
                    self.each4(Vi("E"), self.edge, "j")
                    self.set(c("o"), c("flow") * V("pf"))

                    def leak_probe():
                        self.set(Mv("i", 4, 0), Mv("i", 4, 0) * Mv("i", 4, VOICE["sh"] - VOICE["v"]))
                        self.set(c("o"), c("o") + Mv("i", 4, 0) * Mv("i", 4, VOICE["pv"] - VOICE["v"]))
                    self.each4(Vi("N"), leak_probe, "v")
                    self.each4(Vi("E"), lambda: self.set(
                        c("o"), c("o") + Mv("i", 4, 0) * Mv("i", 4, VOICE["pj"] - VOICE["j"])), "j")
                self.set(c("hp"), (c("o") - V("dcx")) + k(LV.DC_R) * V("dcy"))
                self.set(V("dcx"), c("o"))
                self.set(V("dcy"), c("hp"))
                self.set(c("sx"), c("hp") * V("sat"))
                self.sat(c("sx"), c("sx"))
                self.set(c("y"), (c("sx") * V("n_sat")) * V("gain"))
                self.set(c("ratio"), mx(c("ratio"), FP_.ab(c("y"))))
            if LV.HALF:                         # RIFT v0.53 (live.HALF): on odd samples the half-band between steps
                M = self.M

                def shift():
                    self.set(M("np0"), M("np1"))
                    self.set(M("np1"), M("np2"))
                    self.set(M("np2"), M("np3"))
                    self.set(M("np3"), c("y"))
                    self.set(c("y"), M("np1"))

                def stepped():                  # (net emitted once: fascia.asm's L2 span is near full)
                    net()
                    self.icmp(M("hlf", isint=True), "NE", 0, shift)

                def between():
                    self.set(c("y"), (k(LV.H_IN) * (M("np1") + M("np2"))) - (k(LV.H_OUT) * (M("np0") + M("np3"))))

                def gate():                     # between two steps: a half-rate voice on an odd sample
                    self.ld(0, Vi("n"))
                    self.ld(1, M("hlf", isint=True))
                    p.iop(0, 0, "AND", 1)
                    p.ifz(0, "NE", between, stepped)
                self.icmp(self.M("mnq", isint=True), "EQ", 0, gate, lambda: self.fz(c("y")))
            else:
                self.icmp(self.M("mnq", isint=True), "EQ", 0, net, lambda: self.fz(c("y")))
            self.icmp(self.M("mon", isint=True), "NE", 0, self.metal_sample)      # RIFT v0.44: HAT's METAL
            self.set(c("sx"), c("y") * k(LV.OUT_IN))
            self.sat(c("sx"), c("sx"))
            self.set(c("y"), c("sx") * k(LV.OUT_CEIL))
            if LV.RETRIG_FADE:                  # RIFT v0.50: the step at the retrigger, then the cut voice's sample fading
                def start():
                    self.set(self.M("fd"), self.M("fd") - c("y"))
                    self.set(self.M("fst"), self.M("fd") * k(1.0 / LV.SUB))
                    self.iset(self.M("fpend", isint=True), 0)
                self.icmp(self.M("fpend", isint=True), "NE", 0, start)

                def fade():
                    self.set(self.M("fd"), self.M("fd") - self.M("fst"))
                    self.set(c("y"), mn(mx(c("y") + self.M("fd"), k(0.0) - k(LV.OUT_CEIL)), k(LV.OUT_CEIL)))
                self.cmp(self.M("fst"), "NE", k(0.0), fade)

        def sample():
            if DEADLINE and not p.run:          # RIFT v0.50: never past the frame's limit (emit only: no clock in the model)
                self.deadline()
            if DEADLINE:
                self.icmp(self.M("dead", isint=True), "EQ", 0, compute, lambda: (
                    self.set(self.M("dl"), self.M("dl") * k(TAIL_K if DEAD_TAIL else 0.5)), self.set(c("y"), self.M("dl"))))   # (v0.50 review T-B2: -48 dB in 8 samples; 0.75 left -20 dB; v0.53: the tail's rate)
            else:
                compute()
            self.ptr(4, "outp")
            self.set(Mv("i", 4, 0), c("y"))
            if DEADLINE:
                self.set(self.M("dl"), c("y"))
            self.bump("outp", 4)
            self.set(c("peak"), mx(c("peak"), FP_.ab(c("y"))))
            self.ld(13, Vi("n"))
            p.iconst(12, 1)
            p.iop(13, 12, "+", 13)
            self.st(Vi("n"), 13)
        if DEADLINE:                            # (dl: the last sample out, kept from the block before in MET)
            self.iset(self.M("dead", isint=True), 0)
        p.loop(C["cnt0"], BLOCK, sample)
        if DEADLINE and DEAD_TAIL:              # RIFT v0.53: a voice that met the deadline fades on in tail() blocks
            self.icmp(self.M("dead", isint=True), "NE", 0, lambda: self.iset(self.M("dst", isint=True), 1))
        elif DEADLINE:                          # RIFT v0.50: a voice that met the deadline faded out and ends here
            self.icmp(self.M("dead", isint=True), "NE", 0, lambda: self.iset(V("on"), 0))

        if LV.RETRIG_FADE:
            self.set(self.M("xl"), c("y"))      # RIFT v0.50: the block's last sample out
        def nrest():                            # RIFT v0.44 (QA M-B2, O2): a HAT's network rests under its METAL
            self.icmp(self.M("mnq", isint=True), "EQ", 0, lambda: self.icmp(Vi("n"), "GT", 4800, lambda: self.cmp(
                c("ratio"), "LT", k(LV.IDLE), lambda: self.iset(self.M("mnq", isint=True), 1))))
        self.icmp(self.M("mon", isint=True), "NE", 0, nrest)

        def rest():
            self.iset(V("on"), 0)

        def quiet():                            # RIFT v0.49 (its review's H-B2): not while a burst is due
            self.icmp(self.M("mon", isint=True), "EQ", 0, rest,
                      lambda: self.icmp(self.M("snx", isint=True), "EQ", -1, rest))
        self.icmp(Vi("n"), "GT", 4800, lambda: self.cmp(c("peak"), "LT", k(LV.IDLE), quiet))

    def edge(self) -> None:
        """one branch: the rotation, then the junction (live.Voice.block's edge loop); pb at j[e]"""
        p, C = self.p, self.L.C
        c = self.c
        J = lambda nm: Mv("i", 4, VOICE[nm] - VOICE["j"])          # noqa: E731
        Ji = lambda nm: Mv("i", 4, VOICE[nm] - VOICE["j"], isint=True)   # noqa: E731
        self.ld(0, Ji("ea"))                    # the nodes' addresses (set at the trig), I4 at j[e]
        p.seti(3, 0)
        self.ld(0, Ji("eb"))
        p.seti(1, 0)
        va, vb = Mv("i", 3, 0), Mv("i", 1, 0)
        self.set(c("d"), (va - vb) * k(LV.SQ))
        self.set(c("m"), (va + vb) * k(LV.SQ))
        self.set(c("u"), Mv("i", 4, 0) * J("damp"))
        self.set(c("dn"), J("cc") * c("d") - J("ss") * c("u"))
        self.set(Mv("i", 4, 0), J("ss") * c("d") + J("cc") * c("u"))
        self.set(va, (c("m") + c("dn")) * k(LV.SQ))
        self.set(vb, (c("m") - c("dn")) * k(LV.SQ))

        def junction():
            self.set(c("r"), Fn_bi())
            self.set(c("dv"), va - vb)
            self.icmp(Ji("diode"), "NE", 0, lambda: self.set(c("ad"), c("dv")), lambda: self.set(c("ad"), FP_.ab(c("dv"))))
            self.set(c("ton"), J("th") * (k(1.0) + J("jit") * c("r")))

            def trans():
                self.set(c("ton"), c("ton") * recip(k(1.0) + k(4.0) * FP_.ab(self.V("v", 0))))
            self.icmp(self.Vi("trans"), "NE", 0, trans)

            def off():
                self.cmp(c("ad"), "GT", c("ton"), lambda: self.iset(Ji("cond"), 1))

            def on():
                self.cmp(c("ad"), "LT", J("tl"), lambda: self.iset(Ji("cond"), 0))
            self.icmp(Ji("cond"), "EQ", 0, off, on)

            def conduct():
                self.set(c("qq"), mn(k(0.5) * c("ad"), J("tr") * (c("ad") - J("tl"))))
                self.cmp(c("dv"), "LT", k(0.0), lambda: self.set(c("qq"), k(0.0) - c("qq")))
                self.set(va, va - c("qq"))
                self.set(vb, vb + c("qq"))
                self.set(c("flow"), c("flow") + c("qq"))
            self.icmp(Ji("cond"), "NE", 0, lambda: self.cmp(c("ad"), "GT", J("tl"), conduct))
        self.cmp(J("tr"), "GT", k(0.0), junction)

    def probe_fast(self) -> None:
        """RIFT v0.49: o = flow pf, then the leak and probe of each node, then each branch's probe (live's order, bit
        for bit), o held in F8 and each loop's count in R11 (loop_par: 1 in R12, the store or the step on in the
        count's own instruction). Ends with c('o') = o."""
        p, C = self.p, self.L.C
        p.ld(0, C["flow"])
        self.ld(4, self.V("pf"))
        p.fop(8, 0, "*", 4)
        p.ld(12, C["pp"])
        p.seti(1, 12)
        self.ld(11, self.Vi("N"))
        p.iconst(12, 1)
        sh, pv = VOICE["sh"] - VOICE["v"], VOICE["pv"] - VOICE["v"]

        def node():                             # v = v sh; o = o + v pv; v stored (and I1 on) by the count's step
            p.ldi(0, 0, 1)
            p.ldi(4, sh, 1)
            p.fop(0, 0, "*", 4)
            p.ldi(4, pv, 1)
            p.fop(1, 0, "*", 4)
            p.fop(8, 8, "+", 1)
        self._lp(node, ("st", 1, 0))
        p.ld(12, C["pa"])
        p.seti(1, 12)
        self.ld(11, self.Vi("E"))
        p.iconst(12, 1)
        pj = VOICE["pj"] - VOICE["j"]

        def branch():
            p.ldi(0, 0, 1)
            p.ldi(4, pj, 1)
            p.fop(0, 0, "*", 4)
            p.fop(8, 8, "+", 0)
        self._lp(branch, ("ld", 0, 1))
        p.st(C["o"], 8)

    def _lp(self, body, tail) -> None:
        """loop_par on a count already in R11 (> 0) and 1 in R12"""
        p = self.p
        top = p.label("loop")
        p.place(top)
        dec = ("i-", 11, 11, 12)
        if p.run:
            assert p.r[11] > 0 and p.r[12] == 1
            while True:
                body()
                p.par(dec, tail)
                if p.r[11] == 0:
                    break
            return
        body()
        p.par(dec, tail)
        p.jump("NE", top)

    def trig_deadline(self) -> None:
        """RIFT v0.50 (dcrush, K3 OFF with a tail measured: a CYMBAL struck just before the deadline ran its strike,
        about 61,000 steps, before its render's first check, and ended 43,229 steps past it): a trig is struck only
        while the clock is at least TRIG_ROOM before max(HARD, LIMIT); later, the trig is dropped (counted in KILLS)
        a sounding voice plays on, its render's own checks (deadline) ending it. Emit only, as deadline()."""
        from ..perc import guard as G
        p, C = self.p, self.L.C

        def late():
            p.e("R8 = EMUCLK;", "the trig's deadline")
            p.ld(9, G.MARK0)
            p.e("R8 = R8 - R9;")
            p.ld(10, G.HARD)
            p.ld(11, G.LIMIT)
            p.iop(10, 10, "MAX", 11)
            p.iconst(11, TRIG_ROOM)
            p.iop(10, 10, "-", 11)

            def drop():
                G.count_kill(p)
                p.iconst(0, 0)
                p.st(C["trig"], 0)
            p.if_(8, "GT", 10, drop, kind="i")
        p.ld(0, C["trig"])
        p.ifz(0, "NE", late)

    def tail(self) -> None:
        """RIFT v0.53 (YT-1): a block of a voice the deadline met: its last sample (dl) times TAIL_K a sample, nothing
        else computed; under TAIL_END it ends (on 0, dst 0). xl follows it, so a note struck on it fades from there"""
        p, C, L = self.p, self.L.C, self.L
        V, c = self.V, self.c
        from ..perc import guard as G
        p.ld(9, L.t_word)                       # the slot's buffer, as render
        p.lsh(12, 9, 2)
        p.iconst(11, BUFFERS)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(0, 0, 1)
        p.st(C["outp"], 0)
        # (REVIEW-v0.53 T-B1) the guard left it out since the cut (AT + 1 is not this block): its buffer faded to 0
        # then, so the tail would come back as a bump. It ends here, silent
        p.lsh(12, 9, 2)
        p.iconst(11, G.AT)
        p.iop(12, 11, "+", 12)
        p.seti(1, 12)
        p.ldi(8, 0, 1)
        p.iconst(12, 1)
        p.iop(8, 8, "+", 12)
        p.ld(11, G.BLOCKS)
        p.if_(8, "NE", 11, lambda: self.set(self.M("dl"), k(0.0)), kind="i")

        def sample():
            self.set(self.M("dl"), self.M("dl") * k(TAIL_K))
            self.ptr(4, "outp")
            self.set(Mv("i", 4, 0), self.M("dl"))
            self.bump("outp", 4)
        p.loop(C["cnt0"], BLOCK, sample)
        if LV.RETRIG_FADE:
            self.set(self.M("xl"), self.M("dl"))
        self.set(c("y"), FP_.ab(self.M("dl")))

        def end():
            self.iset(V("on"), 0)
            self.iset(self.M("dst", isint=True), 0)
        self.cmp(c("y"), "LT", k(TAIL_END), end)

    def deadline(self) -> None:
        """RIFT v0.50 (the owner, 2026-12-05: "eliminate any instance of that cpu glitch sound"): every 4 samples (8 until the gate's dcrush), the
        clock against the guard's LIMIT (when our voices must be done, the stock tail's room kept). Past it: the voice
        fades from its last sample to 0 over the block's remaining samples and ends (dead), so no JUNCTION voice can
        run the frame over, whatever its expectation said. Emit only: the model's clock never moves (it never dies)."""
        from ..perc import guard as G
        p, C = self.p, self.L.C

        def check():
            p.e("R8 = EMUCLK;", "the deadline")
            p.ld(9, G.MARK0)
            p.e("R8 = R8 - R9;")
            p.ld(10, G.HARD)
            p.ld(11, G.LIMIT)
            p.iop(10, 10, "MAX", 11)    # (HARD never under LIMIT: zero until a tail is measured)

            def die():
                G.count_kill(p)
                self.iset(self.M("dead", isint=True), 1)
            p.if_(8, "GT", 10, die, kind="i")
        p.ld(0, C["cnt0"])
        p.iconst(1, 3)                         # (every 4 samples: dcrush, K3 OFF, ended 44,000 past it at 8)
        p.iop(0, 0, "AND", 1)
        p.ifz(0, "EQ", lambda: self.icmp(self.M("dead", isint=True), "EQ", 0, check))

    def edge_fast(self) -> None:
        """RIFT v0.49 (the owner, 2026-12-05: "free up cpu in any way you can"; a tester: two JUNCTIONs steal and
        glitch): edge() with its values in registers, not FASCIA's scratch words: the same float operations in the
        same order (live.Voice.block's edge loop, bit for bit), about half the instructions. I4 at j[e]; R11 the
        loop's count (left alone). The nodes a and b of an edge are never one node (tables: test_junction_program),
        so v[a] and v[b] are held in F9 and F10 between the rotation and the junction."""
        p, c = self.p, self.c
        o = lambda nm: VOICE[nm] - VOICE["j"]          # noqa: E731
        p.ldi(0, o("ea"), 4)
        p.seti(3, 0)
        p.ldi(0, o("eb"), 4)
        p.seti(1, 0)
        p.ldi(8, 0, 3)                          # v[a]
        p.ldi(12, 0, 1)                         # v[b]
        p.fconst(4, LV.SQ)
        p.fop(0, 8, "-", 12)
        p.par(("*", 2, 0, 4), ("+", 1, 8, 12))  # d; v[a] + v[b]
        p.ldi(0, 0, 4)                          # j[e]
        p.ldi(5, o("damp"), 4)
        p.ldi(6, o("cc"), 4)
        p.ldi(7, o("ss"), 4)
        p.fop(8, 1, "*", 4)                     # m
        p.fop(1, 0, "*", 5)                     # u
        p.fop(9, 2, "*", 6)                     # c d
        p.fop(13, 1, "*", 7)                    # s u
        p.par(("*", 10, 2, 7), ("-", 12, 9, 13))   # s d; dn
        p.fop(14, 1, "*", 6)                    # c u
        p.fop(0, 10, "+", 14)
        p.sti(0, 4, 0)                          # j[e]
        p.fop(1, 8, "+", 12)
        p.par(("*", 9, 1, 4), ("-", 2, 8, 12))  # v[a]; m - dn
        p.fop(10, 2, "*", 4)
        p.sti(0, 3, 9)                          # v[a]
        p.sti(0, 1, 10)                         # v[b]
        p.ldi(7, o("tr"), 4)                    # tr, kept in F7
        p.fconst(1, 0.0)

        def junction():
            V2 = self.Vi("rng")
            from ..fascia.program import _xs_body
            _xs_body(p, 2, V2.off)              # jbi's xorshift, inline: R15
            p.iconst(12, -31)
            p.float_(15, 15, 12)                # r
            p.fop(6, 9, "-", 10)                # dv in F6
            p.ldi(0, o("diode"), 4)

            def plain():
                p.fpass(13, 6)

            def absd():
                p.iconst(13, 0x7FFFFFFF)
                p.iop(13, 6, "AND", 13)
            p.ifz(0, "NE", plain, absd)         # ad in F13
            p.ldi(0, o("jit"), 4)
            p.fop(0, 0, "*", 15)
            p.fconst(1, 1.0)
            p.fop(0, 1, "+", 0)
            p.ldi(1, o("th"), 4)
            p.fop(5, 1, "*", 0)                 # ton in F5

            def trans():                        # (rare: page 4's JUNC TRANS) through the compiler's words
                p.st(self.L.C["dv"], 6)
                p.st(self.L.C["ad"], 13)
                p.st(self.L.C["ton"], 5)
                p.st(self.L.C["qq"], 7)
                self.set(c("ton"), c("ton") * recip(k(1.0) + k(4.0) * FP_.ab(self.V("v", 0))))
                p.ld(6, self.L.C["dv"])
                p.ld(13, self.L.C["ad"])
                p.ld(5, self.L.C["ton"])
                p.ld(7, self.L.C["qq"])
                p.ldi(0, o("ea"), 4)
                p.seti(3, 0)
                p.ldi(0, o("eb"), 4)
                p.seti(1, 0)
                p.ldi(9, 0, 3)
                p.ldi(10, 0, 1)
            self.ld(0, self.Vi("trans"))
            p.ifz(0, "NE", trans)
            p.ldi(2, o("tl"), 4)                # tl in F2
            p.ldi(0, o("cond"), 4)

            def off():
                p.if_(13, "GT", 5, lambda: (p.iconst(0, 1), p.sti(o("cond"), 4, 0)))

            def on():
                p.if_(13, "LT", 2, lambda: (p.iconst(0, 0), p.sti(o("cond"), 4, 0)))
            p.ifz(0, "EQ", off, on)

            def conduct():
                p.fconst(0, 0.5)
                p.fop(0, 0, "*", 13)
                p.fop(1, 13, "-", 2)
                p.fop(1, 7, "*", 1)
                p.fop(0, 0, "MIN", 1)           # qq
                p.fconst(1, 0.0)
                p.if_(6, "LT", 1, lambda: p.fop(0, 1, "-", 0))
                p.fop(9, 9, "-", 0)
                p.sti(0, 3, 9)
                p.fop(10, 10, "+", 0)
                p.sti(0, 1, 10)
                p.ld(1, self.L.C["flow"])
                p.fop(1, 1, "+", 0)
                p.st(self.L.C["flow"], 1)
            p.ldi(0, o("cond"), 4)
            p.ifz(0, "NE", lambda: p.if_(13, "GT", 2, conduct))
        p.if_(7, "GT", 1, junction)

    def coefs(self) -> None:
        """live.Voice._coefs"""
        p, C = self.p, self.L.C
        V, Vi, c = self.V, self.Vi, self.c
        self.fz(c("en"))
        self.ptr_to("pb", ("v", "v"))
        self.each(Vi("N"), lambda: (self.ptr(4, "pb"), self.set(c("en"), c("en") + Mv("i", 4, 0) * Mv("i", 4, 0))),
                  [("pb", 4)])
        self.ptr_to("pb", ("v", "j"))
        self.each(Vi("E"), lambda: (self.ptr(4, "pb"), self.set(c("en"), c("en") + Mv("i", 4, 0) * Mv("i", 4, 0))),
                  [("pb", 4)])
        self.ld(0, Vi("n"))
        self.ld(1, Vi("ilen"))
        p.if_(0, "LE", 1, lambda: self.set(V("e0"), c("en") + k(1.0e-12)), kind="i")
        self.set(c("ratio"), k(1.0))
        self.ld(0, Vi("n"))
        self.ld(1, Vi("ilen"))
        p.if_(0, "GT", 1, lambda: self.set(c("ratio"), mn(c("en") * recip(V("e0")), k(4.0))), kind="i")
        self.ptr_to("pb", ("v", "cc"))
        self.iset(self.M("fixc", isint=True), 1)   # RIFT v0.46: fixed unless an edge has DROP

        def one():
            self.ptr(4, "pb")
            o = lambda nm: Mv("i", 4, VOICE[nm] - VOICE["cc"])         # noqa: E731
            self.cmp(o("drop"), "NE", k(0.0), lambda: self.iset(self.M("fixc", isint=True), 0))
            self.set(c("tt"), (o("rate") * (k(1.0) + o("drop") * c("ratio"))) * k(LV.DT))
            if LV.HALF:                         # RIFT v0.53 (live.HALF): twice the step
                self.icmp(self.M("hlf", isint=True), "NE", 0, lambda: self.set(c("tt"), c("tt") * k(2.0)))
            self.set(o("ss"), sin_turns(c("tt")))
            self.set(Mv("i", 4, 0), sin_turns(c("tt") + k(0.25)))
        self.each(Vi("E"), one, [("pb", 4)])


def Fn_bi() -> E:
    from ..fascia.program import Fn
    return Fn("jbi", Kc(0.0))


def Fn_bm() -> E:                               # RIFT v0.44: METAL's noise
    from ..fascia.program import Fn
    return Fn("jbm", Kc(0.0))


def voice(p, L: Layout, t: int | None = None) -> JG:
    g = JG(p, L)
    saved = p.scr_on
    p.iconst(0, L.base5)
    p.seti(5, 0, "the scratch's base + WIN words")
    p.scr_on = True
    g.voice(t)
    p.scr_on = saved
    return g


def run_voice(L: Layout, read, t: int, mem=None):
    mem = mem or Mem(read)
    p = FP_.FProg("run", mem=mem)
    p.pool = {}
    p.spill = None
    p.scr = (L.scratch, L.scratch_end, L.base5)
    voice(p, L, t)
    return p, mem


def layout() -> Layout:
    from ..waverider import dsp
    return Layout(FP_.layout(), dsp.JUNCTION_TABLES_DDR)


def write_ddr_json() -> None:
    import json
    from . import ddr
    words = [f"{x:08x}" for x in struct.unpack(f"<{TABLE_WORDS}I", tables_bytes())]
    ddr.DDR_JSON.write_text(json.dumps({"note": "generated by scripts/gen_fascia_asm.py from dnfw.junction; do not edit",
                                        "words": words}) + "\n", encoding="utf-8", newline="\n")


# -- the time guard's expectation a type (v0.43) ------------------------------------------------------------
# A struck voice's cost a block, the type's heaviest panel (QUAL NORM, LAYER, DIFF and DEC full), from rprof
# (RPROF_NOHOOK) with FASCIA's margin; KICK's is JUNCTION_FLOOR (fascia.program), the others raise it on the
# block that strikes the slot. The TYPE record (0..120) at which each type starts: live.option over read_knobs'
# scaling (test_junction_program checks every record).
TYPE_FROM = (0, 21, 41, 60, 81, 101)
# rprof NOHOOK 2026-12-03 (the L1 voice): strikes KICK 48,872, SNARE 69,217, HAT 79,908, CLAP 75,644, CYMBAL 102,148,
# TOM 57,365; ringing KICK 29,861 .. CYMBAL about 79,000. Each a seventh over (FASCIA's 94,510 -> 108,000)
# v0.43 review J-B3: page 4 off AUTO (JUNC TRANS above all), PULS 127 and the other choices strike up to x1.21 that
# panel (QA's 600 random panels a type, executed instructions): each strike scaled by its type's worst ratio
# (KICK 1.06, SNARE 1.146, HAT 1.213, CLAP 1.174, CYMBAL 1.177, TOM 1.11), then the seventh over
# RIFT v0.44 (QA M-B1): HAT's METAL adds 5,985 instructions a block (the review's count): HAT's strike about 79,908 x
# 1.078 x 1.213 = 104,500 cycles; its expectation raised to 120,000 (a seventh over, as the others) until rprof measures it
# RIFT v0.46: SNARE's noise and CLAP's hands (METAL's layer, oscillators off: about 4,000 instructions a block, the
# words' copy 26 more each way) raise those two by 6,000 until rprof measures them
# RIFT v0.47 (the v0.46 review's F-B3, O2): a plain SNARE or CLAP back at v0.45's expectation; the layer's own over its
# knob's threshold (LAYER_EXPECT, read from the slot's frame as the voice reads it). CYMBAL's plunk (RING over 96)
# adds 6,592 instructions on the strike (87,625 -> 94,217, the run mode's count): 138,000 x 94,217 / 87,625 = 148,400
# RIFT v0.49 (the network in registers; Discord Q-R-1): rprof NOHOOK 2026-12-05 on the heavy panel, strikes KICK 43,689,
# SNARE 63,305, HAT 80,463, CLAP 71,540, CYMBAL 93,622, TOM 49,599 (v0.48: KICK 52,453, SNARE 76,958, HAT 99,424), each
# times its type's worst panel ratio (above) and a seventh over, as before; the layers' over their plain type's as before
# (the v0.49 review's 2E-C1: the worst-panel ratios were v0.43's; counted again on the run mode, 60 random panels a type
# against the heavy panel's strike: KICK 0.991, SNARE 0.940, HAT 1.027, CLAP 1.062, CYMBAL 0.984, TOM 1.024. Each strike
# times max(1, that) x 1.05 for panels not drawn, then the seventh over)
# RIFT v0.53 (REVIEW-v0.53-2 2E-B1): HAT at half rate, its strike 0.70 of v0.52's: 99,000 x 46,475 / 66,304
EXPECT = {"KICK": 53_000, "SNARE": 76_000, "HAT": 70_000, "CLAP": 91_000, "CYMBAL": 113_000, "TOM": 61_000}
LAYER_EXPECT = {"SNARE": ("O4", 96, 81_000), "CLAP": ("O2", 64, 98_000), "CYMBAL": ("O4", 96, 122_000)}
EXPECT_V048 = {"KICK": 60_000, "SNARE": 91_000, "HAT": 120_000, "CLAP": 102_000, "CYMBAL": 138_000, "TOM": 73_000}


# RIFT v0.54 (REVIEW-v0.54 S-B1): the knobs in a strike's tag (perc.guard STRIKE), each a shift: the run mode's strike
# moves most with QUAL (+25 %), TOPO (-15 %), O4 (+13 %), PULS (+6 %) and O2 (CLAP's +11 %), at 0 or 127 from the defaults
STRIKE_KNOBS = (("QUAL", 7), ("TOPO", 8), ("O4", 9), ("PULS", 10), ("O2", 11))


def guard_expect(t_word: int):
    """G.around's EXPECT for JUNCTION (the shared walk: R10 is not 0 on a block that triggers this slot):
    R9 = max(R9, EXPECT[type]) by the slot's TYPE frame word (RIFT v0.54: or its last strike of that TYPE record).
    Keeps R8; clobbers R4, R10..R13, I1."""
    from .machines import SLOTS
    from ..perc import guard as G
    assert SLOTS["TYPE"][2] == 0 and SLOTS["TYPE"][3] == 120

    def by_type(p):
        p.ld(10, t_word)
        PP.t146(p, 11, 10)
        PP.half(p, 4, 168 + 2 * SLOTS["TYPE"][1], 11)
        p.lsh(4, 4, -8)                        # the record, 0..120
        p.iconst(10, EXPECT[TYPES[0]])
        for ty, r0 in zip(TYPES[1:], TYPE_FROM[1:]):
            p.iconst(12, r0)
            p.if_(4, "GE", 12, lambda ty=ty: p.iconst(10, EXPECT[ty]), kind="i")
        # RIFT v0.47: the layer's expectation where its knob is over its threshold (the record's value, 0..127)
        for ty, (ctl, thr, ex) in LAYER_EXPECT.items():
            i = TYPES.index(ty)
            lo, hi = TYPE_FROM[i], (TYPE_FROM[i + 1] if i + 1 < len(TYPE_FROM) else 121)
            assert SLOTS[ctl][2] == 0 and SLOTS[ctl][3] == 127

            def over(ctl=ctl, thr=thr, ex=ex):
                PP.half(p, 13, 168 + 2 * SLOTS[ctl][1], 11)
                p.lsh(13, 13, -8)
                p.iconst(12, thr)
                p.if_(13, "GT", 12, lambda: p.iconst(10, ex), kind="i")

            def in_type(hi=hi, over=over):
                p.iconst(12, hi)
                p.if_(4, "LT", 12, over, kind="i")
            p.iconst(12, lo)
            p.if_(4, "GE", 12, in_type, kind="i")
        if G.STRIKE_EXPECT:
            # RIFT v0.54 (REVIEW-v0.53-3's 3E-B1): the slot's last strike of this TYPE record, measured (perc.guard
            # STRIKE, kept by gafters), x 1.25, between half the table and the table; none kept, or another record: the table
            # (REVIEW-v0.54 S-B1) the tag: the record and a hash of the knobs that move a strike's cost most, so a
            # panel changed on them (a lock, a knob, QUAL) is expected at the table once, then at its own measure
            p.st(G.JTYPE, 4)
            for nm, sh in STRIKE_KNOBS:
                assert SLOTS[nm][2] == 0
                PP.half(p, 13, 168 + 2 * SLOTS[nm][1], 11)
                p.lsh(13, 13, -8)              # the knob's record (0..127)
                p.lsh(13, 13, sh)              # spread above the TYPE record's bits
                p.ld(12, G.JTYPE)
                p.iop(12, 12, "+", 13)
                p.st(G.JTYPE, 12)
            p.iconst(13, G.STRIKE_TAG)
            p.iop(4, 12, "AND", 13)
            p.st(G.JTYPE, 4)
            p.ld(11, t_word)
            p.lsh(11, 11, 2)
            p.iconst(12, G.STRIKE)
            p.iop(11, 12, "+", 11)
            p.seti(1, 11)
            p.ldi(13, 0, 1, "this slot's last strike")
            p.lsh(12, 13, -G.STRIKE_SHIFT)

            def same():
                p.iconst(12, G.STRIKE_COST)
                p.iop(13, 13, "AND", 12)

                def measured():
                    p.lsh(12, 13, -2)
                    p.iop(13, 13, "+", 12)
                    p.iop(13, 13, "MIN", 10)       # never over the table (the runner's dcrush at K 2: a slower unit's
                    p.lsh(12, 10, -1)              # true strikes over it let the walk's first slots crowd out its last)
                    p.iop(10, 13, "MAX", 12)
                p.ifz(13, "NE", measured)
            p.if_(12, "EQ", 4, same, kind="i")
        p.iop(9, 9, "MAX", 10)

    def expect(p):
        p.ifz(10, "NE", lambda: by_type(p))
    return expect
