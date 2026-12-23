"""STRATA (RIFT v0.41, the owner 2026-12-01: "build out the strata engine now so its ready for 41"): a
cluster of twelve partials, the matter, that act on each other. The mechanisms of the VHIKK notes
(claude/strata-vhikk-notes.md): SCAN through eight materials and MRPH inside one, COHE coupling partials
by phase, a structural SEED, dispersion in BLUR, and erosion into micro-fragments (EROD). The recursive
chamber waits for a later stage.

float32 after every operation, Ravel's leaves (organ.live) and DIGIDRUM's decay / t60 / sat, so the SHARC
program can be held to it bit for bit.

**Per block** (32 samples) each partial k gets its pitch and its target level:
- pitch: the material's log2 ratio (SCAN between neighbours, SIZE scaling the spread), the MRPH/FLOW
  path through four seeded states, WARP (< 64 pulled to the harmonic series, > 64 pushed off by the seed),
  TURB's random walk scaled by SETL's settling (< 64: chaos settles into the tone; > 64: the tone falls
  apart), then SHFT's offset in Hz;
- level: MASS's tilt (with VELS), DENS (how many), FORM's band, the envelope (BRTH, the seed's SPRD
  stagger, DETH's T60, shorter for the high partials by the material's tilt; 127 held), EROD's seeded
  fragments.
**Per sample:** the twelve sines, each pushed in phase by its seeded partner's last sample (COHE) and
ring-modulated with its neighbour (RING); BED's noise around the low partials; BLUR's four all-passes;
LEV, DRV, a soft clip.

Controls (0..127). SYN1 MATTER: SCAN SIZE DENS MASS / COHE TURB EROD LEV.
SYN2 SPECTRAL: MRPH BLUR TUNE SHFT / FORM WARP BED RING. SYN3 TIME: BRTH DETH SPRD FLOW / SETL SEED DRV VELS.
"""
from __future__ import annotations

import numpy as np

from ..organ.live import F, DT, recip, exp2f, sin_turns, note_hz, xs_bi, xs32
from ..digidrum.live import t60, sat, wrap1

FS = 48000
BLOCK = 32
N = 12
PAGE1 = ("SCAN", "SIZE", "DENS", "MASS", "COHE", "TURB", "EROD", "LEV")
PAGE2 = ("MRPH", "BLUR", "TUNE", "SHFT", "FORM", "WARP", "BED", "RING")
PAGE3 = ("BRTH", "DETH", "SPRD", "FLOW", "SETL", "SEED", "DRV", "VELS")
CONTROLS = PAGE1 + PAGE2 + PAGE3
# RIFT v0.55 (the owner, 2026-12-09; QA's P-B1, Q-R-13): DETH 127 at MACHINE SEL, so the first note holds; v0.41..v0.54: 70
DEFAULTS = dict(SCAN=0, SIZE=64, DENS=80, MASS=70, COHE=0, TURB=10, EROD=0, LEV=100,
                MRPH=0, BLUR=0, TUNE=64, SHFT=64, FORM=64, WARP=64, BED=0, RING=0,
                BRTH=8, DETH=127, SPRD=10, FLOW=0, SETL=64, SEED=0, DRV=0, VELS=64)
MATERIAL_NAMES = ("HARM", "STRING", "GLASS", "BAR", "PLATE", "BELL", "ODD", "CLUSTER")


def _materials():
    k = np.arange(1, N + 1, dtype=float)
    plate = sorted({a * a + b * b for a in range(1, 6) for b in range(1, 6)})[:N]
    bar = (np.arange(N) + 0.5) ** 2 / 0.25
    rows = (
        (k, 0.4),
        (k * np.sqrt(1 + 0.0035 * k ** 2), 0.6),
        (np.array([1, 2.32, 4.25, 6.63, 9.38, 12.6, 16.1, 20.0, 24.3, 28.9, 33.9, 39.2]), 0.5),
        (bar / bar[0] / 2.4674 * 2.4674, 0.8),
        (np.sqrt(np.array(plate, float) / plate[0]), 0.7),
        (np.array([0.5, 1, 1.183, 1.506, 2, 2.514, 2.662, 3.011, 4.166, 5.433, 6.796, 8.215]), 0.3),
        (np.arange(1, 2 * N + 1, 2, dtype=float), 0.5),
        (1 + np.array([0, .031, .062, .118, .2, .33, .5, .7, 1.0, 1.33, 1.5, 2.0]), 0.2),
    )
    lr = tuple(tuple(F(v) for v in np.log2(r if j == 5 else r / r[0])) for j, (r, _t) in enumerate(rows))
    tilt = tuple(F(t) for _r, t in rows)
    return lr, tilt


MAT_LR, MAT_TILT = _materials()
NMAT = len(MAT_LR)
LOG2K = tuple(F(np.log2(k + 1)) for k in range(N))          # the harmonic series, for WARP and MASS
KF = tuple(F(k) for k in range(N))
INV127 = F(F(1.0) / F(127.0))
INV63 = F(F(1.0) / F(63.0))
HALF = F(0.5)
BDT = F(F(BLOCK) * DT)                                       # a block in seconds
INC_MAX = F(0.45)
WALK_K = F(0.995)
WALK_STEP = F(0.02)
MRPH_DEPTH = F(0.08)
SEED_MUL = 0x9E3779B1
ERO_MUL = 0x85EBCA6B
INV_BLOCK = F(F(1.0) / F(BLOCK))
END_LEVEL = F(2.0 ** -24)                                    # the loudest partial's target under this: the voice ends
CELLK = tuple((c * SEED_MUL) & 0xFFFFFFFF for c in range(64))   # EROD's hash: the cell's word and the partial's
JK = tuple((j * ERO_MUL) & 0xFFFFFFFF for j in range(N))


def u01(st) -> F:
    """organ.live's generator as 0 .. 1: the top 24 bits (fascia's u01 leaf)"""
    st[0], v = xs32(st[0])
    return F(F(v >> 8) * F(1.0 / 16777216.0))
OUT_GAIN = F(F(1.0) / F(1.1))


def bip(v) -> F:
    """a centred control, -1 .. 1 (64: 0; at 0 the -64 / 63 is held to -1: the release review's S-B1)"""
    b = F(F(F(v) - F(64.0)) * INV63)
    return b if b > F(-1.0) else F(-1.0)


def mat_at(scan_q):
    """SCAN (0..1) -> (the material below, the next, the fraction between)"""
    pos = F(scan_q * F(NMAT - 1))
    i = min(int(pos), NMAT - 2)
    return i, i + 1, F(pos - F(i))


class Voice:
    def __init__(self, slot: int = 0):
        self.slot = slot
        self.on = False
        self.ph = [F(0.0)] * N
        self.sp = [F(0.0)] * N                                 # each partial's last sample
        self.amp = [F(0.0)] * N                                # its level now (ramped a sample at a time)
        self.walk = [F(0.0)] * N
        self.lvl = [F(1.0)] * N                                # its decay so far
        self.off = [F(0.0)] * N                                # the seed's structure, set at the note
        self.mr = [[F(0.0)] * N for _ in range(4)]
        self.cpl = [0] * N
        self.birth = [F(0.0)] * N
        self.ap = [F(0.0)] * 8                                 # BLUR's all-passes: x1, y1 each
        self.t = F(0.0)                                       # the note's age in seconds
        self.flow = F(0.0)
        self.se = F(1.0)                                      # SETL's settling, 1 at the note
        self.rng = [0x2545F491 + slot]
        self.eseed = 0
        self.vel = F(1.0)

    def note_on(self, seed_k: int, vel: int):
        self.on = True
        s = (0x2545F491 + (int(seed_k) * SEED_MUL)) & 0xFFFFFFFF
        st = [s]
        for k in range(N):
            self.off[k] = xs_bi(st)
        for m in range(4):
            for k in range(N):
                self.mr[m][k] = xs_bi(st)
        for k in range(N):
            c = k + 1 + int(F(u01(st) * F(N - 1)))             # a partner, never itself
            self.cpl[k] = c - N if c >= N else c
        for k in range(N):
            self.birth[k] = F(F(xs_bi(st) + F(1.0)) * HALF)
        self.birth[0] = F(0.0)                              # the first partial speaks at once (the voice is never silent at its start)
        self.eseed = st[0]
        self.ph = [F(0.0)] * N
        self.sp = [F(0.0)] * N
        self.amp = [F(0.0)] * N
        self.walk = [F(0.0)] * N
        self.lvl = [F(1.0)] * N
        self.ap = [F(0.0)] * 8
        self.t = F(0.0)
        self.flow = F(0.0)
        self.se = F(1.0)
        self.vel = F(F(min(max(int(vel), 0), 127)) * INV127)

    def bi(self):
        return xs_bi(self.rng)

    def block(self, k: dict, note: float, trig: bool = False, vel: int = 127, n: int = BLOCK) -> np.ndarray:
        if trig:
            self.note_on(k["SEED"], vel)
        out = np.zeros(n, np.float32)
        if not self.on:
            return out
        q = {c: F(F(k[c]) * INV127) for c in CONTROLS}
        # -- the pitches -------------------------------------------------------------------------
        i0, i1, fr = mat_at(q["SCAN"])
        spread = F(HALF + F(q["SIZE"] * F(1.1)))
        tilt = F(MAT_TILT[i0] + F(F(MAT_TILT[i1] - MAT_TILT[i0]) * fr))
        moving = k["MRPH"] > 0 or k["FLOW"] > 0
        if k["FLOW"] > 0:
            rate = F(F(exp2f(F(q["FLOW"] * F(6.0))) - F(1.0)) * F(0.05))
            self.flow = F(self.flow + F(rate * BDT))
            if self.flow >= F(4.0):
                self.flow = F(self.flow - F(4.0))
        mp = F(F(q["MRPH"] * F(3.0)) + self.flow)
        if mp >= F(4.0):
            mp = F(mp - F(4.0))
        ma = int(mp)
        mg = F(mp - F(ma))
        mb = (ma + 1) & 3
        w = bip(k["WARP"])
        turb = F(q["TURB"] * q["TURB"])
        setl = bip(k["SETL"])
        scat = turb
        if setl < F(0.0):
            scat = F(turb + F(F(F(0.0) - setl) * F(F(0.6) * self.se)))
        elif setl > F(0.0):
            scat = F(turb + F(setl * F(F(0.6) * F(F(1.0) - self.se))))
        f0 = note_hz(F(F(note) + F(bip(k["TUNE"]) * F(24.0))))
        shift = F(bip(k["SHFT"]) * F(300.0))
        inc = [F(0.0)] * N
        lr2 = [F(0.0)] * N
        for j in range(N):
            self.walk[j] = F(F(self.walk[j] + F(self.bi() * WALK_STEP)) * WALK_K)
            lr = F(MAT_LR[i0][j] + F(F(MAT_LR[i1][j] - MAT_LR[i0][j]) * fr))
            lr = F(lr * spread)
            if j > 0:
                if moving:
                    st = F(self.mr[ma][j] + F(F(self.mr[mb][j] - self.mr[ma][j]) * mg))
                    lr = F(lr + F(st * MRPH_DEPTH))
                if w < F(0.0):
                    lr = F(lr + F(F(LOG2K[j] - lr) * F(F(0.0) - w)))
                else:
                    lr = F(lr + F(self.off[j] * F(F(0.12) * w)))
                lr = F(lr + F(F(self.walk[j] * F(F(0.06) * scat)) * F(F(1.0) + F(KF[j] * F(F(1.0) / F(6.0))))))
            lr2[j] = lr
            hz = F(f0 * exp2f(lr))
            if j > 0:
                hz = F(hz + shift)
            x = F(hz * DT)
            inc[j] = F(0.0) if x < F(0.0) else x
        # -- the levels --------------------------------------------------------------------------
        vb = F(F(F(self.vel - HALF) * bip(k["VELS"])) * F(2.0))
        mass = F(F(F(2.2) - F(F(2.4) * q["MASS"])) - vb)
        if mass < F(-0.5):
            mass = F(-0.5)
        dens = F(F(1.0) + F(q["DENS"] * F(N - 1)))
        # v0.41 (the review's S-B1): the formant's centre from the first partial (0) to 3 octaves above it, and
        # never all of the level: the dry part at least 0.2 (until then left of 64 aimed under every partial)
        fo = F(F(1.5) + F(bip(k["FORM"]) * F(1.5)))
        fw = F(F(abs(bip(k["FORM"]))) * F(0.8))
        atk = F(F(0.002) + F(F(3.0) * F(q["BRTH"] * q["BRTH"])))
        iatk = recip(atk)
        held = k["DETH"] >= 127
        t60s = F(F(0.08) * exp2f(F(q["DETH"] * F(8.2288))))        # 0.08 .. 24 s
        sprd = F(F(q["SPRD"] * q["SPRD"]) * F(3.0))
        ero = q["EROD"]
        cell = 0
        if k["EROD"] > 0:
            cell = int(F(self.t * F(F(4.0) + F(F(60.0) * ero)))) & 63
        thr = F(ero * F(0.85))
        target = [F(0.0)] * N
        for j in range(N):
            a = exp2f(F(F(F(0.0) - mass) * LOG2K[j]))
            d = F(dens - KF[j])
            if d < F(1.0):
                a = F(a * d) if d > F(0.0) else F(0.0)
            if fw > F(0.0):
                dd = F(lr2[j] - fo)
                bump = exp2f(F(F(-2.885) * F(dd * dd)))
                a = F(a * F(F(F(1.0) - fw) + F(F(fw * F(2.5)) * bump)))
            if inc[j] >= INC_MAX:
                a = F(0.0)
                inc[j] = INC_MAX
            te = F(self.t - F(self.birth[j] * sprd))
            if te < F(0.0):
                e = F(0.0)
            else:
                rise = F(te * iatk)
                e = F(1.0) if rise > F(1.0) else rise
                if not held and te > atk:
                    life = F(t60s * recip(F(F(1.0) + F(F(KF[j] * tilt) * F(0.35)))))
                    self.lvl[j] = F(self.lvl[j] * t60(F(life * INV_BLOCK)))
                e = F(e * self.lvl[j])
            a = F(a * e)
            if k["EROD"] > 0 and j > 0:                     # (the first partial is never eroded: the voice never falls silent)
                _, hv = xs32(self.eseed ^ CELLK[cell] ^ JK[j])
                u = F(F(hv >> 8) * F(1.0 / 16777216.0))
                if u <= thr:
                    a = F(0.0)
            target[j] = a
        amax = F(0.0)
        for j in range(N):
            amax = target[j] if target[j] > amax else amax
        # v0.41 (the review's S-C1): decayed away, the voice ends. (The second review's 2-S1: only once every partial
        # has been born and passed its attack, t > SPRD's spread + the attack; before, a short DETH with a wide SPRD
        # read the silence between two births as the end and cut the partials still to come)
        if not held and self.t > F(sprd + atk) and amax < END_LEVEL:
            self.on = False
            return out
        # (2-S1: and no reciprocal of a denormal between two births: under END_LEVEL, no coupling)
        ia = recip(amax) if amax >= END_LEVEL else F(0.0)
        rel = [F(target[self.cpl[j]] * ia) for j in range(N)]
        asum = F(0.0)
        for j in range(N):
            asum = F(asum + target[j])
        da = [F(F(target[j] - self.amp[j]) * INV_BLOCK) for j in range(N)]
        cohe = F(F(F(q["COHE"] * q["COHE"]) * F(2.2)) * F(0.159))
        ring = q["RING"]
        rdry = F(F(1.0) - ring)
        rwet = F(ring * F(1.6))
        bed = F(q["BED"] * q["BED"])
        blur = F(q["BLUR"] * F(0.85))
        c = (F(blur * F(0.8)), F(blur * F(-0.3)), F(blur * F(0.8)), F(blur * F(-0.5)))
        bdry = F(F(1.0) - F(blur * F(0.6)))
        bwet = F(blur * F(0.9))
        lev = F(q["LEV"] * F(0.7))
        drv = q["DRV"]
        gdr = F(F(1.0) + F(F(8.0) * drv))
        dnorm = F(F(0.8) * recip(sat(gdr)))
        # -- the samples ------------------------------------------------------------------------
        for i in range(n):
            y = F(0.0)
            new = [F(0.0)] * N
            for j in range(N):
                self.ph[j] = wrap1(F(self.ph[j] + inc[j]))
                self.amp[j] = F(self.amp[j] + da[j])
                if cohe > F(0.0):
                    s = sin_turns(F(self.ph[j] + F(F(cohe * self.sp[self.cpl[j]]) * rel[j])))
                else:
                    s = sin_turns(self.ph[j])
                new[j] = s
                if ring > F(0.0):
                    s = F(F(s * rdry) + F(F(s * rwet) * self.sp[(j + 1) % N]))
                y = F(y + F(s * self.amp[j]))
            if bed > F(0.0):
                nz = self.bi()
                y = F(y + F(F(bed * nz) * F(F(F(F(1.5) * new[0]) * self.amp[0]) + F(F(F(0.15) * asum) * new[1]))))
            self.sp = new
            if blur > F(0.0):
                x = y
                for a_ in range(4):
                    yv = F(F(F(F(0.0) - F(c[a_] * x)) + self.ap[2 * a_]) + F(c[a_] * self.ap[2 * a_ + 1]))
                    self.ap[2 * a_] = x
                    self.ap[2 * a_ + 1] = yv
                    x = yv
                y = F(F(y * bdry) + F(x * bwet))
            y = F(y * lev)
            if drv > F(0.0):
                y = F(sat(F(y * gdr)) * dnorm)
            out[i] = F(sat(F(y * F(1.1))) * OUT_GAIN)
        # -- the clocks --------------------------------------------------------------------------
        self.t = F(self.t + BDT)
        if setl != F(0.0):
            tau = F(F(0.3) + F(F(2.0) * F(abs(setl))))
            self.se = F(self.se * t60(F(F(tau * F(0.14476)) * INV_BLOCK)))   # e^-1 a tau (t60 of 6.9 tau)
        return out


def render(secs: float = 2.0, note: float = 60.0, vel: int = 110, **kn) -> np.ndarray:
    k = dict(DEFAULTS)
    k.update(kn)
    v = Voice()
    nb = int(secs * FS) // BLOCK
    return np.concatenate([v.block(k, note, trig=(b == 0), vel=vel) for b in range(nb)])
