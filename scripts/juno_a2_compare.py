"""JUNO against ANALOG 2 on the host model (docs/design/machines/juno-to-a2-study.md, 2026-11-28).

    MD_OS_BIN=... MNM_OS=... python scripts/juno_a2_compare.py OUT.json [--jobs N] [--only NAME,...]

Six classic Juno-106 patches are rendered on JUNO (dnfw.engines.juno, PERC's voice in run mode: the program the SHARC
runs) and fitted on ANALOG 2 (dnfw.engines.analog2) through a small grid. JUNO's VCF envelope is replayed on ANALOG 2's
CUT knob, block by block (what a matrix route ENV1 -> CUT would do: the knob moves, 1 knob step = 0.86 semitone). An
LFO on JUNO's PW is replayed on its PW knob; ANALOG 2 has no width, its stand-in is two detuned saws. JUNO's HPF 236 is
replayed after ANALOG 2 as a one-pole high-pass at 236 Hz (FILTER 2 / filter 1's HP stand-in: not stock's filter).

Measured: the level (RMS dB, the voice's output as PERC writes it, engine LEVEL_DB included), 1/3-octave band levels
(50 Hz .. 16 kHz) and their RMS difference after the level is matched, the first 10 harmonics against the fundamental
(steady part), the spectral centroid over time. Single voice, held note (no note-off), 48 kHz output.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

FS = 48000.0
BL = 32


def _q(knob: int) -> float:
    return knob / 127.0


# -- JUNO's envelope and cutoff, as dnfw.engines.juno.juno computes them (_env, _dac), for the replay --------------
def juno_env(k2, blocks: int) -> list[float]:
    from dnfw.engines.juno import juno as J
    env, stage, out = 0.0, 0, []
    for _ in range(blocks):
        if stage == 0:
            r = min(1.0, 2.0 ** (J.A0 - _q(k2[1]) * J.A1))
            env = min(1.0, env + r)
            if env >= 1.0:
                stage = 1
        else:
            r = min(1.0, 2.0 ** (J.E0 - _q(k2[2]) * J.E1))
            env = env + (_q(k2[3]) - env) * r
        out.append(env)
    return out


def juno_hz(dac: float) -> float:
    from dnfw.engines.juno.juno_data import G1Q
    i = max(0.0, min(1024.0, dac / 16.0))
    a, f = int(i), i - int(i)
    g = (G1Q[a] + (G1Q[min(1024, a + 1)] - G1Q[a]) * f) / 32768.0
    return math.atan(g / (1.0 - g)) * 44100.0 / math.pi


def juno_cut_hz(cut: int, envk: int, env: float) -> float:
    dac = cut / 128.0 * 16384.0 + (2.0 * _q(envk) - 1.0) * 127.0 * 2.0 * 16383.0 / 256.0 * env
    return juno_hz(max(0.0, min(16383.0, dac)))


def a2_cut_of_hz(hz: float) -> float:
    return 127.0 * math.log2(max(hz, 30.0) / 30.0) / math.log2(16000.0 / 30.0)


# -- rendering ---------------------------------------------------------------------------------------------------------
def _harness(name: str, knobs, knobs2):
    from dnfw.md import core as MDK
    from dnfw.engines.analog2 import analog2 as A2
    from dnfw.mnm import machines as MM
    from dnfw.perc import live as PL
    from dnfw.perc import machines as PM
    from dnfw.perc import program as PP
    from dnfw.perc.dsl import bits
    t = next(t for t, k in PP.MNM_TYPES.items() if MM.NAMES[k] == name)
    h = PL.Harness()
    h.words[h.L.md.C["fill"]] = MDK.Z_N
    for k, v in enumerate(A2.table_words()):
        h.words[A2.tables_at() + 4 * k] = bits(v)
    h.set_mnm(t, list(knobs))
    for (_r, slot, lo, top), x in zip(PM.FX_PARAMS, knobs2):
        h._half(PM.frame_offset(slot), PL.knob_word(x, top, lo))
    return h, t


def render(job: dict) -> dict:
    """job: engine, knobs, knobs2, note, blocks, mod {"knob": i, "values": [...]} (per block), hp (Hz or None)"""
    h, t = _harness(job["engine"], job["knobs"], job["knobs2"])
    knobs = list(job["knobs"])
    out = []
    for b in range(job["blocks"]):
        for m in job.get("mods", ()):
            knobs[m["knob"]] = int(round(min(127, max(0, m["values"][b]))))
        if job.get("mods"):
            h.set_mnm(t, knobs)
        out += h.block(note=job["note"], trig=b == 0)
    y = np.asarray(out, dtype=np.float64)
    if job.get("hp"):
        a = math.exp(-2.0 * math.pi * job["hp"] / FS)
        z, x1, o = 0.0, 0.0, np.empty_like(y)
        for i, x in enumerate(y):              # one-pole high-pass
            z = a * (z + x - x1)
            x1 = x
            o[i] = z
        y = o
    return {"id": job["id"], "y": y.tolist()}


# -- measures ----------------------------------------------------------------------------------------------------------
BANDS = [50.0 * 2.0 ** (k / 3.0) for k in range(0, 29)]          # 50 Hz .. ~12.7 kHz (1/3 octave)


def bands_db(y: np.ndarray) -> np.ndarray:
    w = np.hanning(len(y))
    s = np.abs(np.fft.rfft(y * w)) ** 2
    f = np.fft.rfftfreq(len(y), 1.0 / FS)
    out = []
    for c in BANDS:
        m = (f >= c * 2 ** (-1 / 6)) & (f < c * 2 ** (1 / 6))
        out.append(10.0 * math.log10(s[m].sum() + 1e-20))
    return np.asarray(out)


def harmonics(y: np.ndarray, f0: float, n: int = 10) -> list[float]:
    w = np.blackman(len(y))
    s = np.abs(np.fft.rfft(y * w))
    f = np.fft.rfftfreq(len(y), 1.0 / FS)
    amps = []
    for k in range(1, n + 1):
        m = (f > f0 * (k - 0.4)) & (f < f0 * (k + 0.4))
        amps.append(s[m].max() if m.any() else 1e-12)
    return [round(20.0 * math.log10(a / amps[0] + 1e-12), 1) for a in amps]


def centroid(y: np.ndarray, n: int = 2048) -> list[float]:
    out = []
    for i in range(0, len(y) - n + 1, n):
        s = np.abs(np.fft.rfft(y[i:i + n] * np.hanning(n))) ** 2
        f = np.fft.rfftfreq(n, 1.0 / FS)
        out.append(round(float((s * f).sum() / (s.sum() + 1e-20)), 0))
    return out


def rms_db(y: np.ndarray) -> float:
    return round(20.0 * math.log10(math.sqrt(float(np.mean(y * y))) + 1e-12), 2)


def distance(a: np.ndarray, b: np.ndarray, seg: int = 4096) -> float:
    """band levels in segments (the time course), each segment's level matched: RMS dB over bands within 40 dB of
    the reference's loudest band"""
    ds = []
    for i in range(0, min(len(a), len(b)) - seg + 1, seg):
        ba, bb = bands_db(a[i:i + seg]), bands_db(b[i:i + seg])
        keep = ba > ba.max() - 40.0
        d = (ba - bb)[keep]
        d = d - d.mean()
        ds.append(float(np.sqrt(np.mean(d * d))))
    return round(float(np.mean(ds)), 2)


# -- the patches -------------------------------------------------------------------------------------------------------
# JUNO page 1: WAVE PW SUB NOIS CUT RES KEY HPF (WAVE 16 OFF, 48 SAW, 80 PULSE, 112 BOTH; HPF 16 BOOST 48 FLAT 80 236
# 112 754); page 2: ENV ATK DEC SUS REL PWM RNGE (ENV 64 = 0; RNGE 0 16', 64 8')
# ANALOG 2 page 1: WAVE DTN MIX NOIS CUT RES DRV KTR (WAVE: SAW 0, SQR 32, TRI 56, SIN 80, PWM 110); page 2: SWRM SEMI
# SDTN SYNC WAV2 DRFT FLT2 WDTH (SEMI 32 = -12 st, 64 = 0; WAV2 0 =1, 24 SAW, 48 SQR, 96 SIN)
PATCHES = {
    "saw bass": dict(note=48.0, sec=0.40, juno=((48, 0, 0, 0, 40, 40, 0, 48), (100, 0, 50, 0, 30, 0, 0)),
                     a2=dict(wave=0, mix=0, k2=(0, 64, 34, 0, 0, 0)), grid=dict(res=(0, 25, 50, 75), off=(-4, 0, 4))),
    "pwm pad": dict(note=60.0, sec=0.80, juno=((80, 50, 0, 0, 85, 15, 0, 48), (64, 0, 50, 100, 30, 0, 64)),
                    pw_lfo=(50, 40, 2.0),
                    a2=dict(wave=0, mix=64, k2=(0, 64, 34, 0, 24, 0)), grid=dict(dtn=(4, 10, 20), off=(-4, 0, 4))),
    "sub bass": dict(note=48.0, sec=0.40, juno=((80, 0, 127, 0, 50, 0, 0, 48), (80, 0, 60, 40, 30, 0, 0)),
                     a2=dict(wave=32, k2=(0, 32, 34, 0, 48, 0)), grid=dict(mix=(32, 48, 64), off=(-4, 0, 4))),
    "brass": dict(note=60.0, sec=0.50, juno=((48, 0, 0, 0, 35, 25, 0, 48), (110, 66, 70, 70, 40, 0, 64)),
                  a2=dict(wave=0, mix=0, k2=(0, 64, 34, 0, 0, 0)), grid=dict(res=(0, 25, 50, 75), off=(-4, 0, 4))),
    "strings": dict(note=60.0, sec=0.30, juno=((48, 0, 0, 0, 95, 10, 0, 80), (64, 0, 50, 100, 30, 0, 64)),
                    a2=dict(wave=0, mix=0, k2=(0, 64, 34, 0, 0, 0), hp=236.0),
                    grid=dict(res=(0, 25, 50), off=(-4, 0, 4))),
    "noise sweep": dict(note=60.0, sec=0.80, juno=((16, 0, 0, 127, 20, 100, 0, 48), (127, 100, 100, 0, 30, 0, 64)),
                        a2=dict(wave=80, mix=127, nois=127, k2=(0, 0, 34, 0, 96, 0), note=0.0),
                        grid=dict(res=(60, 80, 100, 115), off=(-4, 0, 4))),
}
FLT = ("OTA LP24", "LADR LP24")


def flt_knob(name: str) -> int:
    from dnfw.engines.analog2 import analog2 as A2
    fi = A2.FLTS.index(name)
    return next(kv for kv in range(128) if kv * len(A2.FLTS) // 128 == fi)


def jobs_for(name: str, P: dict) -> list[dict]:
    blocks = int(P["sec"] * FS) // BL
    k1, k2 = P["juno"]
    env = juno_env(k2, blocks)
    jmods = []
    if "pw_lfo" in P:
        c, d, hz = P["pw_lfo"]
        jmods.append({"knob": 1, "values": [c + d * math.sin(2 * math.pi * hz * b * BL / FS) for b in range(blocks)]})
    out = [dict(id=f"{name}|JUNO", engine="JUNO", knobs=k1, knobs2=k2, note=P["note"], blocks=blocks, mods=jmods)]
    rng = 0 if k2[6] < 43 else 1 if k2[6] < 86 else 2
    a2note = P["a2"].get("note", P["note"] + 12 * (rng - 1))
    a2cut = [a2_cut_of_hz(juno_cut_hz(k1[4], k2[0], e)) for e in env]
    g = P["grid"]
    for flt in FLT:
        for off in g["off"]:
            for key, vals in ((k, v) for k, v in g.items() if k != "off"):
                for v in vals:
                    a = P["a2"]
                    res = v if key == "res" else min(127, k1[5])
                    mix = v if key == "mix" else a.get("mix", 0)
                    dtn = v if key == "dtn" else 10
                    kn = (a["wave"], dtn, mix, a.get("nois", 0), int(round(a2cut[0] + off)), res, 0, 0)
                    kn2 = tuple(a["k2"]) + (flt_knob(flt), 0)
                    out.append(dict(id=f"{name}|{flt}|off{off}|{key}{v}", engine="ANALOG2", knobs=kn, knobs2=kn2,
                                    note=a2note, blocks=blocks, hp=a.get("hp"),
                                    mods=[{"knob": 4, "values": [c + off for c in a2cut]}]))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    names = [n for n in PATCHES if not a.only or n in a.only.split(",")]
    jobs = [j for n in names for j in jobs_for(n, PATCHES[n])]
    jobs.sort(key=lambda j: j["engine"] != "JUNO")             # the slow ones first
    with Pool(a.jobs) as pool:
        ys = {r["id"]: np.asarray(r["y"]) for r in pool.imap_unordered(render, jobs)}
    report = {}
    for n in names:
        P = PATCHES[n]
        ref = ys[f"{n}|JUNO"]
        rng = 0 if P["juno"][1][6] < 43 else 1 if P["juno"][1][6] < 86 else 2
        f0 = 440.0 * 2 ** ((P["note"] + 12 * (rng - 1) - 69) / 12)
        cands = []
        for k, y in ys.items():
            if k.startswith(n + "|") and not k.endswith("|JUNO"):
                cands.append((distance(ref, y), k, y))
        cands.sort(key=lambda c: c[0])
        d, best, y = cands[0]
        half = len(ref) // 2
        report[n] = {
            "f0": round(f0, 2), "juno_rms_db": rms_db(ref), "best": best, "a2_rms_db": rms_db(y),
            "band_distance_db": d, "worst_candidate_db": cands[-1][0],
            "per_filter_best": {f: min(c[0] for c in cands if f"|{f}|" in c[1]) for f in FLT},
            "juno_harm_db": harmonics(ref[half:], f0) if "noise" not in n else None,
            "a2_harm_db": harmonics(y[half:], f0) if "noise" not in n else None,
            "juno_centroid": centroid(ref), "a2_centroid": centroid(y),
            "band_diff_db_steady": [round(float(x), 1) for x in (bands_db(ref[half:]) - bands_db(y[half:])
                                                                 - np.mean(bands_db(ref[half:]) - bands_db(y[half:])))],
        }
        print(n, json.dumps({k: v for k, v in report[n].items() if "centroid" not in k and "band_diff" not in k}))
    pathlib.Path(a.out).write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
