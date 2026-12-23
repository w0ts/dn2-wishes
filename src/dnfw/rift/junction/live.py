"""JUNCTION's voice on the SHARC's arithmetic (float32 after every operation, Ravel's leaves from organ.live): a
charge network a trig injects into. RIFT v0.43, in DIGIDRUM's place (the owner's option b: its type, 22, and its
records; claude/junction-plan.md).

No oscillator, no envelope: nodes hold charge (equal normalized capacitors); each edge is a reactive branch (the
pair's difference voltage and the branch's current rotated by the branch's rate, damped by its loss: energy kept
but for the loss) and, on some edges, a threshold junction (charge moves across once the difference passes the
threshold, and goes on moving until it falls under the lower one: hysteresis; it conserves charge and loses
energy); every node leaks. DROP lets each branch's rate follow the network's stored energy, block by block (an
elastic pitch fall that adds no energy). A probe reads node voltages, branch currents and the junctions' flow;
a DC blocker, a soft saturation (sat(x s) / s: x itself while small) and the type's fixed gain make the output.

Every knob is read at the trig (a hit is one gesture, as DIGIDRUM's own knobs were): the type's table, then
each control's modulation rows (MODS: which parameter, which edges or nodes, how), then page 4's structural
choices. The rotation coefficients are computed once a block (32 samples), as the DSP computes them.
"""
from __future__ import annotations

import numpy as np

from ..organ.live import F, DT, recip, exp2f, expf, sin_turns, xs_bi

FS = 48000
SUB = 32
N_MAX, E_MAX = 8, 12
SQ = F(0.70710678)
INV127 = F(F(1.0) / F(127.0))
RETRIG_FADE = True                        # RIFT v0.50 (the v0.49 review's 2P-B1); False: v0.49's cut
FADE_TYPES = ("KICK", "SNARE", "CLAP", "TOM")      # (the v0.50 review's R-B1: HAT's and CYMBAL's strike is their edge)
IDLE = F(2.5e-4)                          # v0.43 review J-B2: -72 dBFS (DIGIDRUM's -100 kept a cymbal's voice 8 s)
DC_R = F(0.99673)
# RIFT v0.53 (the owner, 2026-12-08: HAT and CYMBAL "run smoothly"; his pick of the renders): their network runs on every
# other sample (its rotations at twice the step, its per-step losses squared, a junction's transfer 1 - (1 - tr)^2, the
# injection's charge doubled; the DC blocker's pole kept: 12.5 Hz at the half rate, REVIEW-v0.53-3 3D-B1) and the samples between are a four-point half-band
# interpolation of it, one network step late. About two fifths of HAT's cost (CYMBAL at full rate: REVIEW-v0.53-2 2H-B1). False: v0.52's
HALF = True
HALF_TYPES = ("HAT",)                    # (REVIEW-v0.53-2 2H-B1: CYMBAL's edges past 12 kHz fold at the half rate, +6 dB an octave up; full rate until that is solved)
H_IN, H_OUT = F(9.0 / 16.0), F(1.0 / 16.0)
OUT_CEIL = F(0.9)
OUT_IN = F(F(1.0) / F(0.9))                              # the DC blocker's pole (25 Hz)

from .names import TYPES, OWN, CIRC, SHARED, STRUCT, CHOICES, DEF_P1, DEF_P2, DEF_P3, KNOBS, defaults   # noqa: E402,F401
PCT = {"PNCH": F(30.0 / 127.0), "PROBE": F(100.0 / 127.0)}

# -- the six tables (the v1 audition, searched toward measured targets, 2026-12-02; junction/types_v1.json) -----
from . import tables as _T                    # noqa: E402

BASE = _T.BASE

# -- RIFT v0.44 (the owner, 2026-12-03: "i love the timbral quality ... i did not hear anything cymbal-like"; the
# hats prototype taken): HAT's METAL, six square oscillators and white noise under a decay, high-passed and
# band-passed, added to the network's output. METL its oscillators' level, WOSH its noise's, DISS (CHIK's place)
# the oscillators' ratios: harmonic (0) -> the 808's metal (0.5) -> wide and detuned (1); OPEN and DEC its decay,
# TUNE and the note its pitch (400 Hz at note 60, TUNE 64). Its own noise generator (mrng), so the network's
# junctions draw what they drew in v0.43.
M_OSC = 6
M_HARM = tuple(F(x) for x in (1.0, 2.0, 3.0, 4.0, 5.0, 6.0))
M_808 = tuple(F(x / 205.3) for x in (205.3, 296.9, 365.3, 409.3, 522.7, 540.0))
M_WIDE = tuple(F(a * b) for a, b in zip((1.0, 1.4142, 1.7321, 2.2361, 2.9189, 3.3166), (1.0, 1.013, 0.991, 1.021, 0.984, 1.009)))
M_PH0 = tuple(F(x) for x in (0.0, 0.17, 0.41, 0.59, 0.73, 0.89))     # the oscillators' phases at a trig (turns)
M_BASE = F(400.0)
M_GS = F(1.587 / 6.0)                     # METL 64 (0.504) -> the prototype's 0.8 over six oscillators
M_GN = F(0.7937)                          # WOSH 64 -> 0.4
M_GB = F(2.38)                            # the layer's level: its peak about 0.7 at the defaults (0.29 at 1.0)
M_NG = F(0.55)                            # the network's share under it (its 0.53 peak to 0.29: the prototype's 3 : 7)


def _hp_a(fc):
    import math
    return F(math.exp(-2.0 * math.pi * fc / FS))


def _bp(fc, q):
    import math
    w0 = 2.0 * math.pi * fc / FS
    al = math.sin(w0) / (2.0 * q)
    a0 = 1.0 + al
    return F(al / a0), F(-2.0 * math.cos(w0) / a0), F((1.0 - al) / a0)


M_HA1, M_HA2 = _hp_a(7500.0), _hp_a(7000.0)
# RIFT v0.49: HAT's pages 2 and 3 (Hit, Voice)
H_CHD = tuple(F(x) for x in (1.0, -1.0, 0.6, -0.6, 0.3, -0.3))   # CHAOS's pull, an oscillator each
H_W1, H_W2 = F(2.0 * 3.141592653589793 * 7500.0 / 48000.0), F(2.0 * 3.141592653589793 * 7000.0 / 48000.0)
H_WS = F(2.0 * 3.141592653589793 * 18000.0 / 48000.0)
H_TICK = F(0.004)
H_ROLL = (F(0.8), F(0.7), F(0.6))
H_ECHO = (F(0.5), F(0.25), F(0.125))
M_INC_MAX = F(0.499)                      # RIFT v0.44 (QA M-C1): an oscillator held under half the rate
M_BB, M_BA1, M_BA2 = _bp(10500.0, 1.2)

# RIFT v0.46 (the owner, 2026-12-04, the prototypes taken: "those are all excellent ... 100% in the next release"): METAL's
# layer, its oscillators off, under two more types (the network itself untouched: its share 1).
# SNARE: WIRE 97..127 (over 96) fades in noise (high-passed at 1.8 kHz and band-passed at 5.2 kHz), decaying with DEC, held for
# 1..6 samples toward 127 (crushed); 96 and below v0.45's snare. CLAP: REBD 65..127 (over 64) fades in hands: four band-passed bursts
# (about 1.15 kHz, TUNE +-1.6 octaves), CLMP their spacing (one impact at 0, 16 ms apart at 127), then a tail (TAIL,
# DEC); 64 and below v0.45's clap. One layer, its coefficients a hit's (HAT's METAL as v0.44 had them, bit for bit)
SN_HA1 = _hp_a(1800.0)
SN_BB, SN_BA1, SN_BA2 = _bp(5200.0, 0.9)
SN_GB = F(0.2)
CL_HA1 = _hp_a(2500.0)
# RIFT v0.47: CYMBAL's plunk (RING over 96)
PK_HZ = F(330.0)                           # TUNE 64's pitch (E4); +-2.7 octaves over TUNE's travel
PK_RATIO = tuple(F(x) for x in (1.0, 1.0, 1.0, 1.0, 5.4, 5.4))   # a tine: its fundamental, and its bright partial
PK_GS = F(0.25)
PK_GN = F(0.12)
PK_TICK = F(1.5)                           # the tick's burst over the plunk's own envelope
PK_FAST = F(0.0012)
PK_Q2 = F(1.0 / (2.0 * 6.0))
PK_HA1 = _hp_a(3000.0)
PK_HW = F(0.35)
PK_GB = F(0.9)
CL_GB = F(0.5)
CL_FAST = F(0.0045)                        # a burst's own decay (s)
CL_GAINS = (F(0.75), F(0.9), F(0.8), F(1.0))
CL_AT = (F(0.0), F(1.0), F(2.1), F(3.3))   # the bursts' places in spacings
CL_TAIL = F(0.45)
CL_Q2 = F(1.0 / (2.0 * 1.4))


def _q(k):
    return F(F(k) * INV127)


def _c(k):
    return F(F(F(k) - F(64.0)) * F(1.0 / 64.0))


CT = {ty: _T.compiled(ty, TYPES, OWN, CIRC, SHARED) for ty in TYPES}


def option(name: str, k: int) -> int:
    n = len(CHOICES[name]) if name in CHOICES else len(TYPES)
    return min((int(k) * n) >> 7, n - 1)


class Hit:
    """a hit's parameters, from the type's compiled table and the 32 knobs at the trig (KN: by KNOBS' order;
    page 4 as 0..127 like the rest)"""

    def __init__(self, kn: list, note: float, vel: float):
        ti = option("TYPE", kn[0])
        ty = TYPES[ti]
        T = CT[ty]
        st = {nm: option(nm, kn[24 + i]) for i, nm in enumerate(STRUCT)}
        self.ty, self.ti = ty, ti
        e_norm, e_eco, ea, eb = T["topo"][st["TOPO"]]
        E = e_eco if CHOICES["QUAL"][st["QUAL"]] == "ECO" else e_norm
        N = T["n"]
        self.E, self.N, self.ea, self.eb = E, N, ea[:E], eb[:E]
        nb = T["e_base"]
        cyc = lambda xs: [F(xs[i % nb]) for i in range(E)]          # noqa: E731
        A = {nm: cyc(T[nm]) for nm in ("rate", "loss", "th", "tr", "jit", "drop", "pj")}
        diode = [T["diode"][i % nb] for i in range(E)]
        A["hy"] = [F(0.5)] * E
        for nm in ("leak", "inj", "pv"):
            A[nm] = [F(x) for x in T[nm]] + [F(1.0 if nm == "leak" else 0.0)] * (N_MAX - len(T[nm]))
        P = dict(pf=F(T["pf"]), sat=F(T["sat"]), ilen=F(T["ilen"]), bias=F(0.0), mem=F(0.0))
        pitch = CHOICES["PITCH"][st["PITCH"]]
        semis = F(F(kn[1]) - F(64.0))
        if pitch != "FIXED":
            semis = F(semis + F(F(note) - F(60.0)))
        rate = A["rate"]
        if pitch == "HARM":                     # the branches' rates to whole multiples of the first
            r0, ir0 = rate[0], recip(rate[0])
            rate = [F(r0 * F(max(1, int(F(F(r * ir0) + F(0.5)))))) for r in rate]
        elif pitch == "INHARM":                 # stretched, the higher the more
            rate = [F(r * exp2f(F(F(0.12) * F(i)))) for i, r in enumerate(rate)]
        tune = exp2f(F(semis * F(1.0 / 12.0)))
        A["rate"] = [F(r * tune) for r in rate]
        pn = F(_q(kn[2]) - PCT["PNCH"])
        g_inj = exp2f(F(F(2.0) * pn))
        P["ilen"] = F(P["ilen"] * exp2f(F(F(-2.0) * pn)))
        dec = exp2f(F(F(3.0) * _c(kn[3])))
        A["loss"] = [F(x * dec) for x in A["loss"]]
        A["leak"] = [F(x * dec) for x in A["leak"]]
        for (ci, tgt, which, kind, amt) in T["rows"]:
            _apply(_T.TARGETS[tgt], which, _T.KINDS[kind], amt, kn[ci], A, P)
        inj, pv, pj = A["inj"], A["pv"], A["pj"]
        if st["INJ"]:
            tot = F(0.0)
            for i in range(N):
                tot = F(tot + F(abs(inj[i])))
            pat = T["inj_pat"][st["INJ"] - 1]
            inj = [F(F(pat[i]) * tot) for i in range(N_MAX)]
        hy = A["hy"]
        trans = 0
        junc = CHOICES["JUNC"][st["JUNC"]]
        if junc == "DIODE":
            diode, hy = [1] * E, [F(0.9)] * E
        elif junc == "SCHMITT":
            hy = [F(0.2)] * E
        elif junc == "MIXED":
            diode = [i % 2 for i in range(E)]
        elif junc == "TRANS":
            trans = 1
        pick = CHOICES["PICK"][st["PICK"]]
        if pick != "AUTO":
            sv = F(0.0)
            for i in range(N):
                sv = F(sv + F(abs(pv[i])))
            for e in range(E):
                sv = F(sv + F(abs(pj[e])))
            amt = F(sv + F(0.05))
            pv, pj = [F(0.0)] * N_MAX, [F(0.0)] * E
            if pick == "VOLT":
                pv[0] = amt
            elif pick == "CURR":
                pj[0] = amt
            elif pick == "DIFF":
                pv[0] = F(amt * F(0.5))
                pv[N // 2] = F(F(0.0) - F(amt * F(0.5)))
            elif pick == "FLUX":                # (v0.43 review J-B1: and a quarter on node 0, so a network with
                P["pf"] = F(P["pf"] + F(F(4.0) * amt))   # few conducting junctions is not silent)
                pv[0] = F(amt * F(0.25))
            elif pick == "EDGE":
                pj[E - 1] = amt
            else:                               # BUS
                pv = [F(amt * recip(F(N)))] * N + [F(0.0)] * (N_MAX - N)
        drop, tr, loss, jit = A["drop"], A["tr"], A["loss"], A["jit"]
        rail = CHOICES["RAIL"][st["RAIL"]]
        if rail == "LIMITED":
            P["sat"] = F(P["sat"] * F(3.0))
        elif rail == "REACT":
            drop = [F(x * F(2.0)) for x in drop]
        behv = CHOICES["BEHV"][st["BEHV"]]
        if behv == "DISCH":
            tr = [F(x * F(0.25)) for x in tr]
            loss = [F(x * F(1.5)) for x in loss]
        elif behv == "AVAL":
            tr = [F(x * F(2.0)) for x in tr]
            jit = [F(x + F(0.5)) for x in jit]
        elif behv == "COLL":
            inj = [inj[i] if i % 2 == 0 else F(F(0.0) - inj[i]) for i in range(N_MAX)]
        elif behv == "LTCH":
            hy = [F(0.05)] * E
        self.rate, self.drop = A["rate"], drop
        self.damp = [_decay(x) for x in loss]
        self.sh = [_decay(x) for x in A["leak"][:N]]
        self.th = [max(x, F(0.0)) for x in A["th"]]
        self.tl = [F(t * h) for t, h in zip(self.th, hy)]
        self.tr = [min(max(x, F(0.0)), F(0.5)) for x in tr]
        self.jit = jit
        self.diode = diode
        self.inj = [F(F(inj[i] * g_inj) * F(vel)) for i in range(N)]
        il = P["ilen"]
        self.ilen = 2 if il < F(2.0) else 480 if il > F(480.0) else int(il)
        self.w_inj = F(F(2.0) * recip(F(self.ilen)))
        self.hlf = HALF and ty in HALF_TYPES     # RIFT v0.53 (HALF)
        if self.hlf:
            self.damp = [F(d * d) for d in self.damp]
            self.sh = [F(x * x) for x in self.sh]
            self.tr = [F(F(F(2.0) - t) * t) for t in self.tr]
            self.w_inj = F(self.w_inj * F(2.0))
        self.pv, self.pj, self.pf = pv[:N], pj, P["pf"]
        self.sat = max(P["sat"], F(0.25))
        self.n_sat = recip(self.sat)
        self.bias, self.mem, self.trans = P["bias"], P["mem"], trans
        self.gain = F(T["gain"])
        # RIFT v0.44: HAT's METAL (see M_*)
        self.metal = ty == "HAT"
        # RIFT v0.46: the layer's words (HAT's as v0.44's constants; SNARE's and CLAP's below)
        self.layer, self.mosc, self.hold, self.ns = self.metal, self.metal, 1, 0
        self.ha1, self.ha2 = M_HA1, M_HA2
        self.bb, self.ba1, self.ba2 = M_BB, M_BA1, M_BA2
        self.ng, self.hw, self.bw, self.gb = M_NG, F(1.0), F(0.5), M_GB
        self.menv0, self.fk, self.sfin = F(1.0), F(0.0), F(0.0)
        self.st, self.sg = [0] * 4, [F(0.0)] * 4
        if ty == "SNARE" and kn[7] > 96:
            amt = F(F(F(kn[7]) - F(96.0)) * F(1.0 / 31.0))
            self.layer = True
            self.mgs, self.mgn = F(0.0), F(amt * F(vel))
            qd = _q(kn[3])
            self.mk = _decay(F(F(0.022) * exp2f(F(F(4.4919) * qd))))
            self.hold = 1 + int(F(F(F(5.0) * F(amt * amt)) + F(0.5)))
            self.ha1, self.ha2 = SN_HA1, F(1.0)
            self.bb, self.ba1, self.ba2 = SN_BB, SN_BA1, SN_BA2
            self.ng, self.hw, self.bw, self.gb = F(1.0), F(0.8), F(0.9), SN_GB
        if ty == "CLAP" and kn[5] > 64:
            amt = F(F(F(kn[5]) - F(64.0)) * F(1.0 / 63.0))
            self.layer = True
            self.mgs, self.mgn = F(0.0), F(amt * F(vel))
            qc, qt, qd = _q(kn[4]), _q(kn[7]), _q(kn[3])
            sp = F(F(F(0.0004) + F(F(0.016) * F(qc * qc))) * F(FS))
            self.ns = 4
            self.st = [int(F(sp * a)) for a in CL_AT]
            self.sg = list(CL_GAINS)
            self.sfin = CL_TAIL
            self.fk = _decay(CL_FAST)
            self.mk = _decay(F(F(F(0.02) + F(F(0.25) * F(qt * qt))) + F(F(0.1) * qd)))
            self.menv0 = F(0.0)
            fc = F(F(1150.0) * exp2f(F(F(F(kn[1]) - F(64.0)) * F(1.0 / 40.0))))
            t = F(fc * F(1.0 / FS))
            sn, cs = sin_turns(t), sin_turns(F(t + F(0.25)))
            al = F(sn * CL_Q2)
            ia = recip(F(F(1.0) + al))
            self.bb, self.ba1, self.ba2 = F(al * ia), F(F(F(-2.0) * cs) * ia), F(F(F(1.0) - al) * ia)
            self.ha1, self.ha2 = CL_HA1, F(1.0)
            self.ng, self.hw, self.bw, self.gb = F(1.0), F(0.25), F(1.6), CL_GB
        if ty == "CYMBAL" and kn[7] > 96:
            # RIFT v0.47 (owner, 2026-12-04: "the very top of RING could ADD a plunk"): a thumb piano's plunk under
            # the cymbal: four oscillators at TUNE's pitch and two at a tine's partial (5.4 x), through a band-pass
            # at the pitch (Q 6), decaying with DEC, a short tick on top; the network untouched (its share 1)
            amt = F(F(F(kn[7]) - F(96.0)) * F(1.0 / 31.0))
            self.layer, self.mosc = True, True
            # (the v0.47 review's F-B4: the note too, as the network's pitch: TUNE an octave per 24, the note
            # a semitone per note, PITCH FIXED none)
            fc = F(F(PK_HZ) * exp2f(F(F(semis * F(1.0 / 12.0)) - F(F(F(kn[1]) - F(64.0)) * F(1.0 / 24.0)))))
            inc = F(fc * F(F(1.0) / F(FS)))
            self.minc = [min(F(inc * r), M_INC_MAX) for r in PK_RATIO]
            self.mgs, self.mgn = F(F(amt * F(vel)) * PK_GS), F(F(amt * F(vel)) * PK_GN)
            qd = _q(kn[3])
            self.mk = _decay(F(F(0.05) + F(F(0.3) * F(qd * qd))))
            self.ns, self.st, self.sg = 1, [0, -1, -1, -1], [PK_TICK, F(0.0), F(0.0), F(0.0)]
            self.fk = _decay(PK_FAST)
            t = F(fc * F(1.0 / FS))
            sn, cs = sin_turns(t), sin_turns(F(t + F(0.25)))
            al = F(sn * PK_Q2)
            ia = recip(F(F(1.0) + al))
            self.bb, self.ba1, self.ba2 = F(al * ia), F(F(F(-2.0) * cs) * ia), F(F(F(1.0) - al) * ia)
            self.ha1, self.ha2 = PK_HA1, F(1.0)
            self.ng, self.hw, self.bw, self.gb = F(1.0), PK_HW, F(1.0), PK_GB
        self.slw, self.msw, self.dw, self.rmx, self.crush, self.qn = F(0.0), F(0.0), F(0.0), F(0.0), 1, M_OSC
        self.qa, self.qg = F(0.0), F(0.0)
        if self.metal:
            dz = _q(kn[7])
            ra = []
            for i in range(M_OSC):
                if dz < F(0.5):
                    a = F(dz * F(2.0))
                    ra.append(F(F(M_HARM[i] * F(F(1.0) - a)) + F(M_808[i] * a)))
                else:
                    a = F(F(dz - F(0.5)) * F(2.0))
                    ra.append(F(F(M_808[i] * F(F(1.0) - a)) + F(M_WIDE[i] * a)))
            # RIFT v0.49 (owner, 2026-12-05: HAT's pages 2 and 3 "drastic", the next release): each knob reshapes
            # METAL, and at its default leaves it as v0.48's, bit for bit (each change only when the knob is moved)
            if kn[16] > 64:                     # QNTY over 64: the partials stretched apart (each r x (1 + 3 (r - 1)) at 127)
                sq_ = F(F(F(kn[16]) - F(64.0)) * F(3.0 / 63.0))
                ra = [F(r * F(F(1.0) + F(F(r - F(1.0)) * sq_))) for r in ra]
            if kn[21] != 0:                     # LAYER: the lower three down to two octaves, and heard unfiltered
                ly = exp2f(F(_q(kn[21]) * F(-2.0)))
                ra = [F(r * ly) if i < 3 else r for i, r in enumerate(ra)]
                self.dw = F(_q(kn[21]) * F(1.5))
            hz = F(M_BASE * tune)
            self.minc = [min(F(F(hz * r) * F(F(1.0) / F(FS))), M_INC_MAX) for r in ra]   # (QA M-C1: under Nyquist)
            if kn[16] < 64:                     # QNTY under 64: fewer oscillators (one at 0), as loud
                nq = 1 + int(F(F(kn[16]) * F(5.0 / 64.0)))
                self.minc = [m if i < nq else F(0.0) for i, m in enumerate(self.minc)]
                self.mph = [F(0.0) if i < nq else F(0.5) for i in range(M_OSC)]
                self.qn = nq
                self.qa = F(float(M_OSC - nq))   # the silent ones' -1 each, taken off
                self.qg = F(F(6.0) * recip(F(float(nq))))
            if kn[13] != 0:                     # CHAOS: the oscillators ring-modulated (the 808's metal)
                self.rmx = _q(kn[13])
            op = _q(kn[4])
            tau = F(F(F(0.02) + F(F(0.4) * F(op * op))) * exp2f(_c(kn[3])))
            if kn[14] != 127:                   # LEAK: shorter, to a twenty-fifth at 0
                lq = _q(kn[14])
                tau = F(tau * F(F(0.04) + F(F(0.96) * F(lq * lq))))
            self.mk = _decay(tau)
            self.mgs = F(F(_q(kn[6]) * F(vel)) * M_GS)
            self.mgn = F(F(_q(kn[5]) * F(vel)) * M_GN)
            if kn[8] != 0:                      # AVAL: the layer crushed (its rate held down, 1/2 .. 1/40)
                aq = _q(kn[8])
                self.crush = 2 + int(F(F(F(38.0) * F(aq * aq)) + F(0.5)))
            if kn[9] != 64 or kn[10] != 64:     # CAP: the band's centre, +-4 octaves; IND: its Q, 0.25..16
                fc = min(F(F(10500.0) * exp2f(F(F(F(kn[9]) - F(64.0)) * F(1.0 / 16.0)))), F(18000.0))
                q2 = F(F(1.0 / 2.4) * exp2f(F(F(F(64.0) - F(kn[10])) * F(1.0 / 16.0))))   # 1 / (2 Q)
                q2 = min(max(q2, F(1.0 / 32.0)), F(2.0))
                t = F(fc * F(1.0 / FS))
                sn, cs = sin_turns(t), sin_turns(F(t + F(0.25)))
                al = F(sn * q2)
                ia = recip(F(F(1.0) + al))
                self.bb, self.ba1, self.ba2 = F(al * ia), F(F(F(-2.0) * cs) * ia), F(F(F(1.0) - al) * ia)
            if kn[11] != 0:                     # BIAS: the high-passes down six octaves (thick, trashy)
                b = exp2f(F(_q(kn[11]) * F(-6.0)))
                self.ha1 = expf(F(F(0.0) - F(H_W1 * b)))
                self.ha2 = expf(F(F(0.0) - F(H_W2 * b)))
            if kn[12] != 64:                    # RES: the band's level, 1/40 .. 15 x
                self.bw = F(F(0.5) * exp2f(F(F(F(kn[12]) - F(64.0)) * F(1.0 / 12.0))))
            if kn[15] != 100:                   # PROBE: the network's share, none .. 40 x
                self.ng = F(M_NG * exp2f(F(F(F(kn[15]) - F(100.0)) * F(1.0 / 5.0))))
            if kn[23] != 0:                     # DIFF: driven into the output's saturation (to 32 x)
                self.gb = F(self.gb * exp2f(F(_q(kn[23]) * F(5.0))))
            tick, rep = kn[17] != 0, kn[18] != 64
            if tick or rep:                     # POL: a stick's tick at the start; PULS: three repeats
                self.ns = 4 if rep else 1
                self.st, self.sg = [0, -1, -1, -1], [F(0.0)] * 4
                if tick:
                    self.sg[0] = F(_q(kn[17]) * F(16.0))
                self.fk = _decay(H_TICK)
                if rep:                         # over 64 a roll (60 ms apart to 6 ms), under it an echo (80 to 250 ms)
                    if kn[18] > 64:
                        sp = F(F(0.06) * exp2f(F(F(F(64.0) - F(kn[18])) * F(1.0 / 19.0))))
                        g = H_ROLL
                    else:
                        sp = F(F(0.08) + F(F(0.17) * F(F(1.0) - F(F(kn[18]) * F(1.0 / 64.0)))))
                        g = H_ECHO
                    sp = F(sp * F(FS))
                    for i_ in range(1, 4):
                        self.st[i_] = int(F(sp * F(float(i_))))
                        self.sg[i_] = g[i_ - 1]
                    self.fk = self.mk
            if kn[19] != 0:                     # SLEW: a low-pass from 18 kHz down to 200 Hz (closed, dull)
                self.slw = F(F(1.0) - expf(F(F(0.0) - F(H_WS * exp2f(F(_q(kn[19]) * F(-6.5)))))))
            if kn[20] != 64:                    # MORPH: the pitch swept down (under 64) or up: at the ends about six octaves in 0.1 s (the owner's render)
                self.msw = exp2f(F(_c(kn[20]) * F(0.04)))


def _decay(t):
    """the one-pole coefficient a sample for an e-fold time of T seconds"""
    from ..organ.live import expf
    return expf(F(F(0.0) - recip(F(F(max(F(t), F(1.0e-4))) * F(FS)))))


def _sat(x):
    """tanh's stand-in (DIGIDRUM's sat): x (27 + x^2) / (27 + 9 x^2), +-1 beyond |x| = 3"""
    x = F(x)
    if x >= F(3.0):
        return F(1.0)
    if x <= F(-3.0):
        return F(-1.0)
    x2 = F(x * x)
    return F(F(x * F(F(27.0) + x2)) * recip(F(F(27.0) + F(F(9.0) * x2))))


def _apply(tgt, which, kind, amt, k, arrs, P):
    """one modulation row (tables.MODS): TARGET an array (rate, loss, th, tr, jit, drop, pj, hy by edge; leak, inj,
    pv by node) or a scalar (pf, sat, ilen, bias, mem); WHICH a bitmask of its indices (0: all); KIND 'exp'
    (x 2^(amount c), c = (k - 64) / 64), 'expq' (x 2^(amount (q - 1)), q = k / 127: the type's own at 127), 'expp'
    (x 2^(amount (q - 100/127)): at 100), 'mulq' (x (1 + amount q)), 'add' (+ amount q), 'hyst' (= 0.5 - amount q)"""
    amt = F(amt)
    if kind == "exp":
        f = exp2f(F(amt * _c(k)))
    elif kind == "expq":
        f = exp2f(F(amt * F(_q(k) - F(1.0))))
    elif kind == "expp":
        f = exp2f(F(amt * F(_q(k) - PCT["PROBE"])))
    elif kind == "mulq":
        f = F(F(1.0) + F(amt * _q(k)))
    elif kind == "add":
        f = F(amt * _q(k))
    else:                                       # hyst
        f = F(F(0.5) - F(amt * _q(k)))
    if tgt in P:
        P[tgt] = F(P[tgt] + f) if kind == "add" else F(P[tgt] * f)
        return
    xs = arrs[tgt]
    for i in range(len(xs)):
        if which and not (which >> i) & 1:
            continue
        xs[i] = f if kind == "hyst" else F(xs[i] + f) if kind == "add" else F(xs[i] * f)


class Voice:
    """one JUNCTION voice (a track's slot)"""

    def __init__(self, slot: int = 0):
        self.slot = slot
        self.rng = [0x2545F491 + slot]
        self.on = False
        self.v = [F(0.0)] * N_MAX
        self.j = [F(0.0)] * E_MAX
        self.cond = [0] * E_MAX
        self.dcx = self.dcy = F(0.0)
        self.h = None
        self.fixc = False
        self.mrng = [0x6C8E9CF5 + slot]          # RIFT v0.44: METAL's noise
        self.mon = False
        self.mnq = False                         # RIFT v0.44 (QA M-B2): the network at rest, METAL ringing on
        self.mph = [F(0.0)] * M_OSC
        self.menv = F(0.0)
        self.mf = [F(0.0)] * 8                    # h1x h1y h2x h2y bx1 bx2 by1 by2
        self.fenv, self.si, self.hc, self.mz = F(0.0), 0, 0, F(0.0)   # RIFT v0.46: the bursts, the hold
        self.sly = F(0.0)                         # RIFT v0.49: SLEW's low-pass
        self.xl = F(0.0)                          # RIFT v0.50: the last sample out (RETRIG_FADE)
        self.np = [F(0.0)] * 4                   # RIFT v0.53 (HALF): the network's last four steps

    def trig(self, kn: list, note: float, vel: float):
        h = Hit(kn, note, vel)
        keep = h.mem                            # MEM: a share of the network's last charge kept (circuit memory)
        self.v = [F(x * keep) for x in self.v[:h.N]] + [F(0.0)] * (N_MAX - h.N)
        self.j = [F(x * keep) for x in self.j[:h.E]] + [F(0.0)] * (E_MAX - h.E)
        if h.bias != F(0.0):
            self.v[0] = F(self.v[0] + h.bias)
        self.cond = [0] * E_MAX
        self.h, self.on, self.n, self.e0 = h, True, 0, F(0.0)
        self.cc, self.ss = [F(1.0)] * E_MAX, [F(0.0)] * E_MAX
        self.fixc = False                       # RIFT v0.46: the coefficients done once (DROP 0 everywhere)
        self.mon = h.layer                      # RIFT v0.44: METAL from each HAT trig (v0.46: the layer)
        self.mnq = False
        if self.mon:
            self.mph = list(M_PH0) if h.qn == M_OSC else list(h.mph)
            self.menv = h.menv0
            self.chc, self.chx = 0, F(0.0)
            self.fenv, self.si, self.hc = F(0.0), 0, 0
            self.sly = F(0.0)
            if h.metal and kn[22] != 0:         # RIFT v0.49: HAT's MEM: each hit different (pitch +-1 octave, tone, accent)
                mq = _q(kn[22])
                r1, r2, r3 = xs_bi(self.mrng), xs_bi(self.mrng), xs_bi(self.mrng)
                pf = exp2f(F(mq * r1))
                h.minc = [min(F(m * pf), M_INC_MAX) for m in h.minc]
                bal = F(F(mq * F(0.8)) * r2)
                h.mgs = F(h.mgs * F(F(1.0) + bal))
                h.mgn = F(h.mgn * F(F(1.0) - bal))
                self.menv = F(F(1.0) + F(F(mq * F(0.5)) * r3))

    def _coefs(self):
        h, v, j = self.h, self.v, self.j
        en = F(0.0)
        for i in range(h.N):
            en = F(en + F(v[i] * v[i]))
        for e in range(h.E):
            en = F(en + F(j[e] * j[e]))
        if self.n <= h.ilen:
            self.e0 = F(en + F(1.0e-12))
        ratio = min(F(en * recip(self.e0)), F(4.0)) if self.n > h.ilen else F(1.0)
        # RIFT v0.46 (the owner: "optimize at every possible turn"): no edge's rate moves with the charge (DROP 0 on
        # every edge: HAT, CLAP, CYMBAL always) -> these coefficients are the hit's, done once (bit for bit)
        self.fixc = all(h.drop[e] == F(0.0) for e in range(h.E))
        for e in range(h.E):
            f = F(h.rate[e] * F(F(1.0) + F(h.drop[e] * ratio)))
            t = F(f * DT)
            if h.hlf:                           # RIFT v0.53 (HALF): twice the step
                t = F(t * F(2.0))
            self.ss[e] = sin_turns(t)
            self.cc[e] = sin_turns(F(t + F(0.25)))

    def block(self, kn: list, trig: bool = False, note: float = 60.0, vel: float = 1.0) -> np.ndarray:
        # RIFT v0.50 (the v0.49 review's 2P-B1: a KICK or TOM struck again while it rang stepped from its tail to the new
        # hit, up to 0.33 of full scale, a click): on a trig that cuts a sounding voice, its last sample fades out under
        # the new hit's first block, in 32 equal steps (MEM's kept share of it continues by itself, so it is left out)
        # (the v0.50 review's R-B1: the fade's start is the step itself, the cut voice's last sample less the new hit's
        # first, so the first sample out is continuous whatever MEM kept; KICK, SNARE, CLAP and TOM: HAT's and CYMBAL's
        # own strike is their edge. R-B2: the faded samples held to the output's ceiling)
        fd, fpend = F(0.0), False
        if trig and RETRIG_FADE and self.on:
            fd, fpend = self.xl, True
        if trig:
            self.trig(kn, note, vel)
            if self.h.ty not in FADE_TYPES:
                fd, fpend = F(0.0), False
        out = np.zeros(SUB, dtype=np.float32)
        if not self.on:
            return out
        fst = F(0.0)
        h, v, j, cond = self.h, self.v, self.j, self.cond
        if not self.mnq and not self.fixc:
            self._coefs()
        if self.mon and h.msw != F(0.0):         # RIFT v0.49: HAT's MORPH, a block at a time
            h.minc = [min(F(m * h.msw), M_INC_MAX) for m in h.minc]
        peak = npk = F(0.0)
        for i in range(SUB):
            n = self.n
            if not self.mnq and h.hlf and n & 1:     # RIFT v0.53 (HALF): between two network steps
                y = F(F(H_IN * F(self.np[1] + self.np[2])) - F(H_OUT * F(self.np[0] + self.np[3])))
            elif not self.mnq:                  # RIFT v0.44 (QA M-B2): the network, until it rests under METAL
                if n < h.ilen:                      # the injection: a raised-cosine pulse of charge
                    w = sin_turns(F(F(F(F(n) + F(0.5)) * recip(F(h.ilen))) * F(0.5)))
                    w = F(F(w * w) * h.w_inj)
                    for k in range(h.N):
                        v[k] = F(v[k] + F(h.inj[k] * w))
                flow = F(0.0)
                for e in range(h.E):
                    a, b = h.ea[e], h.eb[e]
                    d = F(F(v[a] - v[b]) * SQ)
                    m = F(F(v[a] + v[b]) * SQ)
                    u = F(j[e] * h.damp[e])
                    c, s = self.cc[e], self.ss[e]
                    dn = F(F(c * d) - F(s * u))
                    j[e] = F(F(s * d) + F(c * u))
                    v[a] = F(F(m + dn) * SQ)
                    v[b] = F(F(m - dn) * SQ)
                    if h.tr[e] > F(0.0):
                        r = xs_bi(self.rng)
                        dv = F(v[a] - v[b])
                        ad = dv if h.diode[e] else F(abs(dv))
                        ton = F(h.th[e] * F(F(1.0) + F(h.jit[e] * r)))
                        if h.trans:                 # TRANS: the junction opened further by node 0's voltage
                            ton = F(ton * recip(F(F(1.0) + F(F(4.0) * F(abs(v[0]))))))
                        if not cond[e] and ad > ton:
                            cond[e] = 1
                        elif cond[e] and ad < h.tl[e]:
                            cond[e] = 0
                        if cond[e] and ad > h.tl[e]:
                            q = min(F(F(0.5) * ad), F(h.tr[e] * F(ad - h.tl[e])))
                            if dv < F(0.0):
                                q = F(F(0.0) - q)
                            v[a] = F(v[a] - q)
                            v[b] = F(v[b] + q)
                            flow = F(flow + q)
                o = F(flow * h.pf)
                for k in range(h.N):
                    v[k] = F(v[k] * h.sh[k])
                    o = F(o + F(v[k] * h.pv[k]))
                for e in range(h.E):
                    o = F(o + F(j[e] * h.pj[e]))
                hp = F(F(o - self.dcx) + F(DC_R * self.dcy))
                self.dcx, self.dcy = o, hp
                y = F(F(_sat(F(hp * h.sat)) * h.n_sat) * h.gain)
                npk = max(npk, F(abs(y)))
                if h.hlf:                       # RIFT v0.53 (HALF): the network's last four steps; out, the one before
                    self.np = [self.np[1], self.np[2], self.np[3], y]
                    y = self.np[1]
            else:
                y = F(0.0)
            if self.mon:                        # RIFT v0.44: HAT's METAL (v0.46: SNARE's noise and CLAP's hands too)
                sq = F(0.0)
                if h.mosc:
                    rm = F(1.0)
                    for k in range(M_OSC):
                        ph = F(self.mph[k] + h.minc[k])
                        if ph >= F(1.0):
                            ph = F(ph - F(1.0))
                        self.mph[k] = ph
                        sq = F(sq + F(1.0)) if ph < F(0.5) else F(sq - F(1.0))
                        if ph >= F(0.5):
                            rm = F(F(0.0) - rm)
                    if h.qg != F(0.0):            # RIFT v0.49: QNTY under 64 (the silent ones' -1 each taken off)
                        sq = F(F(sq + h.qa) * h.qg)
                    if h.rmx != F(0.0):           # RIFT v0.49: CHAOS, the ring (their product) blended in
                        sq = F(sq + F(h.rmx * F(F(F(6.0) * rm) - sq)))
                if self.si < h.ns and n == h.st[self.si]:     # a burst (CLAP)
                    self.fenv = F(self.fenv + h.sg[self.si])
                    if self.si == h.ns - 1:
                        self.menv = F(self.menv + h.sfin)
                    self.si += 1
                if h.hold == 1:
                    nz = xs_bi(self.mrng)
                else:                                          # SNARE's top: held (crushed)
                    if self.hc == 0:
                        self.mz = xs_bi(self.mrng)
                    nz = self.mz
                    self.hc += 1
                    if self.hc >= h.hold:
                        self.hc = 0
                src = F(F(self.menv + self.fenv) * F(F(h.mgs * sq) + F(h.mgn * nz)))
                self.menv = F(self.menv * h.mk)
                self.fenv = F(self.fenv * h.fk)
                f = self.mf
                h1 = F(h.ha1 * F(F(f[1] + src) - f[0]))
                f[0], f[1] = src, h1
                h2 = F(h.ha2 * F(F(f[3] + h1) - f[2]))
                f[2], f[3] = h1, h2
                bo = F(F(F(h.bb * F(src - f[5])) - F(h.ba1 * f[6])) - F(h.ba2 * f[7]))
                f[5], f[4] = f[4], src
                f[7], f[6] = f[6], bo
                x = F(F(h2 * h.hw) + F(bo * h.bw))
                if h.dw != F(0.0):              # RIFT v0.49: HAT's LAYER, the oscillators unfiltered
                    x = F(x + F(src * h.dw))
                if h.slw != F(0.0):             # RIFT v0.49: HAT's SLEW
                    self.sly = F(self.sly + F(h.slw * F(x - self.sly)))
                    x = self.sly
                if h.crush != 1:                # RIFT v0.49: HAT's AVAL, the layer's rate held down
                    if self.chc == 0:
                        self.chx = x
                    x = self.chx
                    self.chc += 1
                    if self.chc >= h.crush:
                        self.chc = 0
                y = F(F(y * h.ng) + F(x * h.gb))
            y = F(_sat(F(y * OUT_IN)) * OUT_CEIL)     # bounded: never past -0.9 dB whatever the knobs
            if fpend:                            # RIFT v0.50: the step at the retrigger, faded out over the block
                fd = F(fd - y)
                fst = F(fd * F(1.0 / SUB))
                fpend = False
            if fst != F(0.0):                    # RIFT v0.50: the cut voice's last sample, fading
                fd = F(fd - fst)
                y = min(max(F(y + fd), F(F(0.0) - OUT_CEIL)), OUT_CEIL)
            out[i] = y
            peak = max(peak, F(abs(y)))
            self.n = n + 1
        # RIFT v0.44 (QA M-B2, O2): a HAT's network, done, rests while its METAL rings on (its tail under the floor
        # left out: v0.43's own rest, applied to the network alone)
        if self.mon and not self.mnq and self.n > 4800 and npk < IDLE:
            self.mnq = True
        # (RIFT v0.49, its review's H-B2: not while a burst is still due: PULS's repeats on a hat gone quiet)
        if self.n > 4800 and peak < IDLE and not (self.mon and self.si < h.ns):
            self.on = False
        self.xl = out[SUB - 1]                   # RIFT v0.50: for a retrig's fade
        return out


def knobs(type_: str = "KICK", **kw) -> list:
    kn = defaults()
    kn[0] = TYPES.index(type_) * 128 // len(TYPES) + 5
    for nm, v in kw.items():
        if nm in KNOBS:
            kn[KNOBS.index(nm)] = v
        elif nm in STRUCT:
            kn[24 + STRUCT.index(nm)] = v
        else:                                   # a type's own name (O1..O4 or SYN2's)
            own, circ = OWN[type_], CIRC[type_]
            kn[(4 + own.index(nm)) if nm in own else (8 + circ.index(nm))] = v
    return kn


def render(type_: str, secs: float = 1.0, note: float = 60.0, vel: float = 1.0, **kw) -> np.ndarray:
    kn = knobs(type_, **kw)
    v = Voice()
    n = int(secs * FS) // SUB
    return np.concatenate([v.block(kn, trig=(b == 0), note=note, vel=vel) for b in range(n)])
