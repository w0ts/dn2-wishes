"""The eight JUNO presets (presets/JUN until 2026-12-01) remade as ANALOG 2 sounds: the fit (docs/design/machines/
juno-to-a2-study.md, part 3).

    JUNO_TREE=DIR python scripts/juno_presets_fit.py juno REFS.npz [--jobs N]     the JUNO references
    python scripts/juno_presets_fit.py fit REFS.npz OUT.json [--jobs N]           ANALOG 2's fit against them

JUNO left the build on 2026-11-30 (type 50 retired): its references are rendered from a tree that still has it
(`git archive f4984c7c src scripts | tar -x -C DIR`, then JUNO_TREE=DIR). Both need MD_OS_BIN, MNM_OS, DT2_SECTIONS
as the build does. Every render is one voice, a held note (C4, no note-off), PERC's run-mode model (the program the
SHARC runs), no AMP envelope (the DN2's, the same in both sounds).

What a JUNO preset becomes (`PLAN`, the knobs as the presets store them):
- the DCO on ANALOG 2's two oscillators: SAW / PULSE on osc 1 (SAW or SQR, the fit picks: ANALOG 2 has no pulse
  width), SUB as osc 2 SQR an octave down (SEMI -12) at MIX, PWM as osc 2 at unison detuned (DTN), NOIS on NOIS;
- the VCF (+ its ADSR) and the HPF on the DN2's own FLTR page as the A2 OTA filter machine (type 9, the IR3109
  model, dnfw.engines.analog2.filters): filter 1 LP24 at the envelope's sustain cutoff (FREQ), the envelope's peak
  above it (ENV), JUNO's attack and decay times (ATK, DEC: the machine's envelope is attack-decay, so it decays to
  FREQ, which is the sustain level), KEY.T from KEY; filter 2 HP at the HPF's 236 / 754 Hz (FLAT: HP at its
  bottom, 30 Hz). ANALOG 2's own filter is opened (SVF LP12, CUT 127, RES 0). A preset with no envelope and a FLAT
  HPF (INIT, ORGAN) keeps ANALOG 2's own filter (OTA LP24) and no filter machine.
- the fit: for each oscillator choice, a grid over FREQ (or CUT), RES and the ENV depth; distance = the study's
  (`juno_a2_compare.distance`: 1/3-octave bands in 4,096-sample segments, each level matched, RMS dB), and the level
  difference (RMS dB over the note) becomes the sound's VOL trim.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import juno_a2_compare as JC  # noqa: E402

if os.environ.get("JUNO_TREE"):                  # the JUNO references: dnfw from that tree (JC imports it lazily)
    sys.path.insert(0, str(pathlib.Path(os.environ["JUNO_TREE"]) / "src"))

FS = 44100.0                                     # PERC's stream and the filter machines' rate
NOTE = 60.0
# the presets as stored (page 1 WAVE PW SUB NOIS CUT RES KEY HPF; page 2 ENV ATK DEC SUS REL PWM RNGE: knobs 0..127)
JUNO = {
    "INIT": ((48, 0, 0, 0, 127, 0, 0, 48), (64, 0, 60, 127, 25, 32, 64)),
    "STRNG": ((48, 0, 0, 0, 62, 10, 40, 80), (73, 77, 76, 110, 76, 32, 64)),
    "PWM PD": ((80, 40, 30, 0, 58, 18, 30, 48), (72, 103, 86, 116, 92, 32, 64)),
    "BRASS": ((48, 0, 40, 0, 38, 20, 50, 48), (104, 15, 66, 80, 35, 32, 64)),
    "BASS": ((112, 60, 90, 0, 30, 40, 60, 15), (108, 0, 53, 39, 15, 32, 64)),
    "SYNCL": ((80, 90, 0, 0, 48, 70, 80, 80), (113, 0, 46, 30, 25, 32, 64)),
    "HOLLOW": ((80, 20, 0, 10, 70, 90, 64, 112), (43, 29, 66, 90, 66, 32, 64)),
    "ORGAN": ((80, 0, 80, 0, 90, 0, 0, 48), (64, 0, 60, 127, 6, 32, 64)),
}
SECONDS = {"PWM PD": 0.8, "STRNG": 0.6}          # long attacks; 0.4 s otherwise
HPF_HZ = (None, None, 236.0, 754.0)              # BOOST FLAT 236 754 (BOOST: no high-pass; its shelf is lost)
# ANALOG 2's oscillators: WAVE (0 SAW, 32 SQR), DTN, MIX, NOIS; page 2 SEMI (32 = -12, 64 = 0), WAV2 (0 =1, 24 SAW,
# 48 SQR). Each preset's candidates (the fit picks one).
OSC = {
    "INIT": [dict(wave=0)],
    "STRNG": [dict(wave=0)],
    "PWM PD": [dict(wave=32, wav2=48, semi=64, mix=64, dtn=d) for d in (6, 12, 20)]
              + [dict(wave=0, wav2=24, semi=64, mix=64, dtn=d) for d in (6, 12)]
              + [dict(wave=32, wav2=48, semi=32, mix=24)]
              # round 2: a saw keeps the pulse's even harmonics (a square has none)
              + [dict(wave=0), dict(wave=0, wav2=48, semi=32, mix=24), dict(wave=0, wav2=24, semi=64, mix=32, dtn=4),
                 dict(wave=0, wav2=48, semi=64, mix=32)],
    "BRASS": [dict(wave=0, wav2=48, semi=32, mix=m) for m in (16, 28, 40)],
    "BASS": [dict(wave=0, wav2=48, semi=32, mix=m) for m in (40, 56, 72)] + [dict(wave=32, wav2=48, semi=32, mix=48)],
    "SYNCL": [dict(wave=0), dict(wave=32)],
    "HOLLOW": [dict(wave=32, nois=n) for n in (4, 10, 20)]
              # round 2: more noise (its resonance rings on it), the pulse's small even harmonics from a saw at MIX
              + [dict(wave=32, nois=n) for n in (30, 45)] + [dict(wave=32, wav2=24, semi=64, mix=m, nois=30) for m in (8, 16)],
    "ORGAN": [dict(wave=32, wav2=48, semi=32, mix=m) for m in (32, 48, 64)],
}
OWN_FILTER = ("INIT", "ORGAN")                   # no envelope, HPF FLAT: ANALOG 2's own filter, no filter machine
FLT2_OPEN, FLT2_OTA24 = 0, 11                    # ANALOG 2's own filter choice: SVF LP12, OTA LP24 (model x 5 + mode)


def _q(k: int) -> float:
    return k / 127.0


def page2_knob(choice: int, n: int) -> int:
    """the knob at the middle of those whose q picks CHOICE of N (an ANALOG 2 page-2 choice)"""
    from dnfw.perc import live as PL
    from dnfw.perc import machines as PM
    _rid, _slot, low, top = PM.FX_PARAMS[6]
    ks = [k for k in range(128) if min(n - 1, int(((PL.knob_word(k, top, low) >> 8) - low) / top * n)) == choice]
    return ks[len(ks) // 2]


# -- JUNO's VCF as the A2 filter machine's controls -------------------------------------------------------------------
def juno_targets(name: str) -> dict:
    """the machine's knobs from JUNO's: FREQ at the sustain cutoff, ENV to the peak, ATK / DEC times, KEY.T"""
    from dnfw.engines.analog2.filters import program as FP
    p1, p2 = JUNO[name]
    cut, envk, key = p1[4], p2[0], p1[6]
    sus = _q(p2[3])
    c_s = JC.a2_cut_of_hz(JC.juno_cut_hz(cut, envk, sus))
    c_p = JC.a2_cut_of_hz(JC.juno_cut_hz(cut, envk, 1.0))
    atk_ms = 1.5 * 2000.0 ** _q(p2[1])
    dec_ms = 1.5 * 8000.0 ** _q(p2[2])
    # KEY: JUNO adds KEY x 2 x 96 (note - 60) / 128 to the DAC; its cutoff's slope a semitone about C4, in CUT units
    dac = cut / 128.0 * 16384.0 + (2.0 * _q(envk) - 1.0) * 127.0 * 2.0 * 16383.0 / 256.0 * sus

    def c_at(n):
        d = max(0.0, min(16383.0, dac + key / 128.0 * 2.0 * 96.0 * (n - 60.0)))
        return JC.a2_cut_of_hz(JC.juno_hz(d))
    slope = (c_at(72.0) - c_at(48.0)) / 24.0
    return {"freq": c_s, "peak": c_p, "env_units": c_p - c_s, "env_knob": 64.0 + (c_p - c_s) / (FP.ENV_UNITS / 128.0),
            "atk": max(0.0, min(1.0, math.log(atk_ms / 0.1) / math.log(4000.0))), "atk_ms": atk_ms,
            "dec": max(0.0, min(1.0, math.log(dec_ms / 2.0) / math.log(5000.0))), "dec_ms": dec_ms,
            "keyt": max(0.0, min(1.0, slope / FP.UNITS_PER_SEMI)),
            "hp": None if HPF_HZ[p1[7] * 4 >> 7] is None else JC.a2_cut_of_hz(HPF_HZ[p1[7] * 4 >> 7])}


# -- renders ----------------------------------------------------------------------------------------------------------
def blocks_of(name: str) -> int:
    return int(SECONDS.get(name, 0.4) * FS) // 32


def a2_knobs(o: dict, cut: int = 127, res: int = 0, flt2: int = FLT2_OPEN) -> tuple[tuple, tuple]:
    k1 = (o["wave"], o.get("dtn", 0), o.get("mix", 0), o.get("nois", 0), cut, res, 0, 0)
    k2 = (0, o.get("semi", 64), 34, 0, o.get("wav2", 0), 0, JC.flt_knob(("SVF LP12", "OTA LP24")[flt2 == FLT2_OTA24]))
    return k1, k2


def render(job: dict) -> dict:
    r = JC.render(dict(job, mods=()))
    return {"id": job["id"], "y": r["y"]}


def machine(y: np.ndarray, rec: dict, note: float = NOTE) -> np.ndarray:
    """Y through the A2 OTA filter machine (type 9) with the track record REC (floats), a trig at block 0: the
    pass's float model (dnfw.engines.analog2.filters.ref.pass_ref, the contract the DSP is held to)"""
    from dnfw.engines.analog2.filters import live as AL
    from dnfw.engines.analog2.filters import program as P
    from dnfw.engines.analog2.filters import ref as R
    img = AL.Image()
    img.route([0] + [0x7FFF] * 15)
    img.ftype(0, 9)
    img.record(0, **rec)
    img.note(0, note)
    out = []
    for b in range(len(y) // 32):
        if b == 0:
            img.trig([0])
        else:
            img.mem.put(P.TRIGW, img.mem.get(P.TRIGW) & 0xFFFF)
        img.buffer(0, y[32 * b:32 * b + 32])
        R.pass_ref(img.mem)
        out += img.read_buffer(0)
    return np.asarray(out, dtype=np.float64)


def machine_record(t: dict, freq: float, res: int, env_scale: float) -> tuple[dict, dict]:
    """-> (the record floats, the 7-bit knobs as the sound stores them)"""
    knobs = {"MODE": 38, "FREQ": int(round(min(127, max(0, freq)))), "RESO": res,
             "ENV": int(round(min(127, max(1, 64 + (t["env_knob"] - 64) * env_scale)))),
             "ATK": int(round(t["atk"] * 127)), "DEC": int(round(t["dec"] * 127)),
             "MOD2": 89, "FRQ2": int(round(t["hp"])) if t["hp"] is not None else 0, "RES2": 0,
             "KEYT": int(round(t["keyt"] * 100))}
    rec = {"mode1": knobs["MODE"] * 256 / 32512, "freq": knobs["FREQ"] / 128, "res": knobs["RESO"] / 128,
           "env": knobs["ENV"] / 128, "atk": knobs["ATK"] * 256 / 32512, "dec": knobs["DEC"] * 256 / 32512,
           "mode2": knobs["MOD2"] * 256 / 32512, "frq2": knobs["FRQ2"] * 256 / 32512,
           "res2": knobs["RES2"] * 256 / 32512, "key": knobs["KEYT"] * 256 / 25600}
    return rec, knobs


def juno_main(out: str, jobs: int) -> int:
    js = [dict(id=n, engine="JUNO", knobs=p1, knobs2=p2, note=NOTE, blocks=blocks_of(n)) for n, (p1, p2) in JUNO.items()]
    with Pool(jobs) as pool:
        ys = {r["id"]: np.asarray(r["y"]) for r in pool.imap_unordered(render, js)}
    np.savez(out, **ys)
    for n, y in ys.items():
        print(n, JC.rms_db(y))
    return 0


def a2_jobs(names) -> list[dict]:
    out = []
    for n, oscs in ((n, OSC[n]) for n in names):
        for i, o in enumerate(oscs):
            if n in OWN_FILTER:
                c0 = JC.a2_cut_of_hz(JC.juno_cut_hz(JUNO[n][0][4], 64, 0.0))
                for off in ((0,) if JUNO[n][0][4] == 127 else (-6, -3, 0, 3)):
                    cut = int(round(min(127, c0 + off)))
                    k1, k2 = a2_knobs(o, cut=cut, res=0, flt2=FLT2_OTA24)
                    out.append(dict(id=f"{n}|{i}|own{cut}", engine="ANALOG2", knobs=k1, knobs2=k2, note=NOTE,
                                    blocks=blocks_of(n)))
            else:
                k1, k2 = a2_knobs(o)
                out.append(dict(id=f"{n}|{i}|open", engine="ANALOG2", knobs=k1, knobs2=k2, note=NOTE,
                                blocks=blocks_of(n)))
    return out


def fit_one(n: str, ref: np.ndarray, ys: dict) -> dict:
    t = juno_targets(n) if n not in OWN_FILTER else None
    cands = []
    for k, y in ys.items():
        name, i, what = k.split("|")
        if name != n:
            continue
        if t is None:
            cands.append((JC.distance(ref, y), k, None, y))
            continue
        r0 = JUNO[n][0][5]
        scales = (0.75, 1.0, 1.25) if abs(t["env_knob"] - 64) >= 1 else (1.0,)
        for off in (-6, -3, 0, 3, 6):
            for res in sorted({min(127, round(r0 * f)) for f in (0.6, 0.8, 1.0, 1.2, 1.4)}):
                for sc in scales:
                    rec, knobs = machine_record(t, t["freq"] + off, res, sc)
                    yy = machine(y, rec)
                    cands.append((JC.distance(ref, yy), k, knobs, yy))
    cands.sort(key=lambda c: c[0])
    d, best, knobs, y = cands[0]
    name, i, what = best.split("|")
    return {"distance_db": d, "best": best, "osc": OSC[n][int(i)], "own_cut": int(what[3:]) if what.startswith("own") else None,
            "machine": knobs, "targets": t, "juno_rms_db": JC.rms_db(ref), "a2_rms_db": JC.rms_db(y),
            "trim_db": round(JC.rms_db(ref) - JC.rms_db(y), 2), "candidates": len(cands),
            "worst_db": cands[-1][0],
            "juno_harm_db": JC.harmonics(ref[len(ref) // 2:], 261.63),
            "a2_harm_db": JC.harmonics(y[len(y) // 2:], 261.63)}


def fit_main(refs: str, out: str, jobs: int, names: list[str]) -> int:
    R = dict(np.load(refs))
    with Pool(jobs) as pool:
        ys = {r["id"]: np.asarray(r["y"]) for r in pool.imap_unordered(render, a2_jobs(names))}
    np.savez(pathlib.Path(out).with_suffix(".a2.npz"), **{k.replace("|", "__"): v for k, v in ys.items()})
    with Pool(jobs) as pool:
        res = pool.starmap(fit_one, [(n, R[n], {k: v for k, v in ys.items() if k.startswith(n + "|")}) for n in names])
    report = dict(zip(names, res))
    for n, r in report.items():
        print(n, json.dumps({k: v for k, v in r.items() if k not in ("targets",)}))
    pathlib.Path(out).write_text(json.dumps(report, indent=1) + "\n")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("juno", "fit"))
    ap.add_argument("files", nargs="+")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only", default="", help="fit: these presets only (NAME,NAME)")
    a = ap.parse_args(argv)
    if a.cmd == "juno":
        return juno_main(a.files[0], a.jobs)
    return fit_main(a.files[0], a.files[1], a.jobs, [n for n in JUNO if not a.only or n in a.only.split(",")])


if __name__ == "__main__":
    raise SystemExit(main())
