# SPDX-License-Identifier: AGPL-3.0-or-later
"""Today's STRETCH and other algorithms on recordings (docs/design/sampling/stretch-capicola.md, section 10). Offline, no DSP code.

  python3 scripts/stretch_compare.py tune   LABEL=FILE.wav ..             settings swept, by measurement
  python3 scripts/stretch_compare.py shorts LABEL=FILE.wav ..             the cheaper searches against the full one
  python3 scripts/stretch_compare.py dsp    [OUTDIR] LABEL=FILE.wav ..    our DSP program's STRETCH (its model) against the search here
  python3 scripts/stretch_compare.py render OUTDIR LABEL=FILE.wav ..      the WAV files and their measurements

FILE: 48 kHz, 24 bit, stereo. dsp needs DT2_SECTIONS and DT2_SECTION7 (stretch_capicola_proto.ours).
"Today" is the DT2's grains, our STRETCH until 2026-12-25: way_today, its replica (measured -31 to -35 dB off a recording of a DN2).

A way is a list of (first output sample, source position, output samples of the crossfade into it), one for both sides.
The similarity search is WSOLA's (Verhelst and Hermans, 1993), written here."""

from __future__ import annotations

import pathlib
import sys
import wave
from typing import NamedTuple

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stretch_capicola_proto as proto

FS = 48000
START, LENGTH = 4 * FS, 10 * FS          # the passage
CASES = [(f"x{s:.2f}", s, 0) for s in (0.8, 1.25, 1.5, 2.0)] + [("x1.00_tune-5", 1.0, -5), ("x1.00_tune+5", 1.0, 5)]
DEC = 8                                  # the coarse search: means of 8 frames
LAND = 256                               # output samples of the fade that lands on an attack
AFTER = 960                              # frames after an attack a head never goes back into


def load(path: str) -> np.ndarray:
    with wave.open(path) as f:
        if (f.getframerate(), f.getsampwidth(), f.getnchannels()) != (FS, 3, 2):
            raise ValueError("48 kHz, 24 bit, stereo only")
        f.setpos(START)
        b = np.frombuffer(f.readframes(LENGTH), np.uint8).reshape(-1, 3)
    v = b[:, 0].astype(int) | b[:, 1].astype(int) << 8 | b[:, 2].astype(np.int8).astype(int) << 16
    return np.round(v / 256).clip(-32768, 32767).reshape(-1, 2) / 32768


class Short(NamedTuple):
    """what the search leaves out to be cheaper: the fine pass on every STEPth frame, the MEAN of both sides only, at most SPAN frames compared"""
    step: int = 1
    mean: bool = False
    span: int = 0


FULL = Short()
SHORTS = {"full": FULL, "fine on every 4th": Short(4), "every 8th": Short(8), "mean of the sides": Short(1, True), "at most 1024 frames": Short(1, False, 1024),
          "4th, 1024": Short(4, False, 1024), "4th, mean, 1024": Short(4, True, 1024), "8th, mean, 512": Short(8, True, 512)}


# -- the ways -------------------------------------------------------------------------------------------------------------
def way_today(frames: int, rate: float, pitch: float, grain: int = 2048, fade: int = 128) -> list[tuple]:
    """render_stretch's: a jump of (rate - pitch) x 2048 every 2048 samples; a note begins with 128 samples of the second head"""
    jump = (rate - pitch) * grain
    way = [(0, -jump, 0), (0, 0.0, fade)]
    n, pos = grain, pitch * grain + jump
    while n < frames / rate and pos < frames:
        way.append((n, pos, fade))
        n, pos = n + grain, pos + pitch * grain + jump
    return way


def alike(x: np.ndarray, at: float, lo: float, hi: float, n: int, step: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """(positions, normalised correlation, both sides together) of N frames at each position LO..HI with the N at AT"""
    a, lo, hi = int(at), int(lo), int(hi)
    if step > 1:                                         # (every STEPth frame of the N)
        t, k = x[a:a + n:step], np.arange(lo, hi + 1)
        z = x[k[:, None] + step * np.arange(len(t))]
        return k, np.sum(z * t, (1, 2)) / np.sqrt(np.sum(t ** 2) * np.sum(z ** 2, (1, 2)) + 1e-9)
    t, z = x[a:a + n], x[lo:hi + n]
    num = np.sum([np.correlate(z[:, c], t[:, c], "valid") for c in range(x.shape[1])], 0)
    c = np.concatenate(([0.0], np.cumsum(np.sum(z ** 2, 1))))
    return lo + np.arange(len(num)), num / np.sqrt(np.sum(t ** 2) * (c[n:] - c[:-n])[:len(num)] + 1e-9)


def best(x, xd, at: float, centre: float, lo: float, hi: float, n: int, reach: int, short: Short = FULL) -> float:
    """where a head may go on most like AT does: coarse on XD, then +-DEC frames on X"""
    if short.mean:
        x, xd = x.mean(1, keepdims=True), xd.mean(1, keepdims=True)
    n = min(n, short.span or n)
    if hi - lo < 2 * DEC:
        return max(0.0, hi)
    p, r = alike(xd, at / DEC, lo / DEC, hi / DEC, max(8, n // DEC))
    k = DEC * p[np.argmax(r - 0.05 * np.abs(p * DEC - centre) / reach)]
    p, r = alike(x, at, max(lo, k - DEC, 0), min(hi, k + DEC), n, short.step)
    return float(p[np.argmax(r)]) + at % 1


def way_search(x: np.ndarray, rate: float, pitch: float, grain: int, fade: int, reach: int, hits=(), short: Short = FULL) -> list[tuple]:
    """today's grains, but each jump goes to the place within REACH frames of the grid that continues the old head best; no jump
    where the old head itself may go on. HITS: attacks, each played once and at its place"""
    frames = len(x)
    total = int(frames / rate)
    xd = x[:frames // DEC * DEC].reshape(-1, DEC, x.shape[1]).mean(1)
    way, n, pos, free, past = [(0, 0.0, 0)], 0, 0.0, 0, 0.0
    marks = [(int(round(o / rate)), float(o)) for o in hits if o > LAND * 2]
    span = int(fade * pitch)
    while True:
        m = n + grain
        due = marks[0] if marks else None
        if due and due[0] - LAND <= m + fade:                    # the attack comes first
            marks = marks[1:]
            at = max(free, due[0] - LAND)
            if at < due[0] and abs(pos + pitch * (due[0] - n) - due[1]) > 1:
                n, pos = at, due[1] - pitch * (due[0] - at)
                way.append((n, pos, due[0] - at))
                free = due[0]
            past = due[1]
            continue
        old, grid = pos + pitch * grain, rate * m
        if m >= total or old + span + 1 >= frames:
            if m < total and grid < frames - 2 * span:           # (the head is at the end before the grid is)
                hi = frames - pitch * (min(grain, total - m) + fade) - 2
                old = min(old, frames - span - DEC - 2)
                pos = best(x, xd, old, grid, max(0, min(grid, hi) - reach), min(grid + reach, hi), span, reach, short)
                way.append((m, pos, fade))
                n, free = m, m + fade
                continue
            return way
        lo, hi = grid - reach, min(grid + reach, frames - pitch * (grain + fade) - 2)
        if due:
            hi = min(hi, due[1] - pitch * min(grain + fade, due[0] - m))
        if past and grid > past:
            lo = max(lo, past + AFTER)
        if lo <= old <= hi:
            n, pos = m, old
            continue
        pos = best(x, xd, old, grid, max(0, min(lo, hi - reach / 2)), hi, span, reach, short)
        way.append((m, pos, fade))
        n, free = m, m + fade


# -- the sound of a way ----------------------------------------------------------------------------------------------------
def play(way, total: int, pitch: float, reads, level: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """(the output, a side a column; each splice's correlation of the two heads over its fade). LEVEL: the two gains divided by
    what they and that correlation give, so that heads that are not alike do not dip"""
    out, rho = np.zeros((total, len(reads))), []
    for k, (n, pos, fade) in enumerate(way):
        stop = total if k + 1 == len(way) else min(total, way[k + 1][0] + way[k + 1][2])
        if stop <= n:
            continue
        y = np.stack([r(pos + pitch * np.arange(stop - n)) for r in reads], 1)
        w = min(fade, stop - n)
        if w:
            g = ((np.arange(w) + 0.5) / fade)[:, None]
            old = out[n:n + w].copy()
            r = float(np.sum(old * y[:w]) / np.sqrt(np.sum(old ** 2) * np.sum(y[:w] ** 2) + 1e-12))
            rho.append(r)
            div = np.sqrt(g ** 2 + (1 - g) ** 2 + 2 * max(0.0, r) * g * (1 - g)) if level else 1.0
            out[n:n + w] = (old * (1 - g) + y[:w] * g) / div
        out[n + w:stop] = y[w:]
    return out, np.array(rho)


def attacks(way, total: int, rate: float, pitch: float, hits) -> tuple[int, int, float]:
    """(attacks never heard, heard more than once, the mean |error| in ms of the first hearing): a head passes the attack's
    frame with a gain of a half or more"""
    lost = again = 0
    errs = []
    for o in hits:
        times = []
        for k, (n, pos, fade) in enumerate(way):
            stop = total if k + 1 == len(way) else way[k + 1][0] + way[k + 1][2] / 2
            t = n + (o - pos) / pitch
            if n + fade / 2 <= t < stop:
                times.append(t)
        lost += not times
        again += len(times) > 1
        if times:
            errs.append(abs(times[0] - o / rate) / 48)
    return lost, again, float(np.mean(errs)) if errs else 0.0


def colour(y: np.ndarray, x: np.ndarray, rate: float, pitch: float) -> float:
    """dB: the mean difference of the short spectra (8192 samples, 30 Hz .. 8 kHz, down to -50 dB) of the output and of the source
    read at PITCH from the same place of the grid. 0: the same spectrum"""
    n, win, d = 8192, np.hanning(8192), []
    f = np.fft.rfftfreq(n, 1 / FS)
    use = (f > 30) & (f < 8000)
    a, b = y.mean(1), x.mean(1)
    for at in range(n, len(y) - 2 * n, 4800):
        s = proto.read_pcm(b, rate * (at + n / 2) + pitch * (np.arange(n) - n / 2))
        p, q = (np.abs(np.fft.rfft(v * win))[use] for v in (a[at:at + n], s))
        top = q.max() + 1e-9
        p, q = (20 * np.log10(np.maximum(v / top, 10 ** -2.5)) for v in (p, q))
        d.append(np.mean(np.abs(p - q)[(p > -50) | (q > -50)]))
    return float(np.mean(d))


def ripple(y: np.ndarray) -> float:
    """%: how much the level (RMS of 128 samples) moves at the grain rate, 48000 / 2048 = 23.4 Hz, of its mean, over the passage"""
    e = np.sqrt(np.mean(y.mean(1)[:len(y) // 2048 * 2048].reshape(-1, 128) ** 2, 1))
    return float(200 * np.abs(np.mean(e * np.exp(-2j * np.pi * np.arange(len(e)) / 16))) / np.mean(e))


def variants(x: np.ndarray, rate: float, pitch: float) -> dict:
    """name -> (way, how it is read, level)"""
    mean = x.mean(1)
    times, hits = proto.keyframes(mean)[0], proto.onsets(mean)
    limit = 2400 if len(hits) > 4 else 4800            # (the sweep: the bass is better with 2400, the pads with 4800)
    leash = proto.plan(times, len(x), rate, pitch, 128, (), limit)
    return {"2-search": (way_search(x, rate, pitch, 2048, 1024, 768), "pcm", False),
            "3-search-attacks": (way_search(x, rate, pitch, 2048, 1024, 768, hits), "pcm", True),
            "4-search-long": (way_search(x, rate, pitch, 4096, 1024, 1200, hits), "pcm", True),
            "5-key": (leash, "key", False), "6-keypcm": (leash, "pcm", False),
            "7-onset": (proto.plan(times, len(x), rate, pitch, 128, hits, limit), "pcm", False)}


def sound(x, way, rate: float, pitch: float, how: str, level: bool):
    if how == "key":
        reads = [lambda p, kf=proto.keyframes(x[:, c]): proto.read_key(kf, p) for c in (0, 1)]
    else:
        reads = [lambda p, s=x[:, c]: proto.read_pcm(s, p) for c in (0, 1)]
    return play(way, int(round(len(x) / rate)), pitch, reads, level)


def line(name: str, y, x, way, rho, rate, pitch) -> str:
    lost, again, err = attacks(way, len(y), rate, pitch, proto.onsets(x.mean(1)))
    r = rho if len(rho) else np.ones(1)
    return (f"{name:34s} splices {len(rho):4d}  alike {r.mean():+.2f}, worst tenth {np.quantile(r, 0.1):+.2f}, under 0.5: {np.mean(r < 0.5):4.0%}"
            f"  spectrum {colour(y, x, rate, pitch):5.2f} dB  attacks lost {lost} twice {again} off by {err:4.1f} ms  ripple {ripple(y):4.1f} %")


# -- the commands --------------------------------------------------------------------------------------------------------------
def tune(files) -> None:
    for label, path in files:
        x = load(path)
        mean = x.mean(1)
        hits = proto.onsets(mean)
        times = proto.keyframes(mean)[0]
        print(label, len(hits), "attacks")
        for case, s, semis in (CASES[0], CASES[1], CASES[3], CASES[5]):
            rate, pitch = 1 / s, 2 ** (semis / 12)
            ways = {"today's splices": (way_today(len(x), rate, pitch), False)}
            ways |= {f"today, fade {f}": (way_today(len(x), rate, pitch, 2048, f), False) for f in (512, 1024)}
            ways |= {f"search g{g} f{f} r{r}{' hits' * bool(h)}{' level' * lv}": (way_search(x, rate, pitch, g, f, r, hits if h else ()), bool(lv))
                     for g, f, r, h, lv in ((2048, 128, 512, 0, 0), (2048, 512, 512, 0, 0), (2048, 1024, 512, 0, 0), (2048, 1024, 768, 0, 0),
                                            (2048, 1024, 768, 1, 1), (4096, 1024, 1200, 1, 1), (4096, 2048, 1200, 0, 1), (4096, 2048, 1200, 1, 1),
                                            (4096, 2048, 2400, 1, 1))}
            ways |= {f"leash {k} limit {m}": (proto.plan(times, len(x), rate, pitch, k, (), m), False) for k, m in ((32, 2400), (128, 2400), (128, 4800), (256, 9600))}
            for name, (way, lv) in ways.items():
                y, rho = sound(x, way, rate, pitch, "pcm", lv)
                print(f"  {case:13s}", line(name, y, x, way, rho, rate, pitch), flush=True)


def shorts(files) -> None:
    """the search's shortcuts against the full search, in the variants 2 and 3: means over the six cases and one octave up"""
    for label, path in files:
        x = load(path)
        hits = proto.onsets(x.mean(1))
        for name, h in (("2 search", ()), ("3 search + attacks", hits)):
            for what, short in SHORTS.items():
                v = []
                for _case, s, semis in (*CASES, ("x1.00_tune+12", 1.0, 12)):
                    rate, pitch = 1 / s, 2 ** (semis / 12)
                    y, rho = sound(x, way_search(x, rate, pitch, 2048, 1024, 768, h, short), rate, pitch, "pcm", len(h) > 0)
                    v.append((rho.mean(), np.quantile(rho, 0.1), np.mean(rho < 0.5), colour(y, x, rate, pitch), ripple(y), len(rho)))
                m, w = np.mean(v, 0), np.max(np.array(v)[:, 3])
                print(f"{label:5s} {name:19s} {what:20s} alike {m[0]:+.3f}, worst tenth {m[1]:+.2f}, under 0.5: {m[2]:4.0%}  spectrum {m[3]:.2f} dB (worst case {w:.2f})  ripple {m[4]:.1f} %  splices {m[5]:.0f}", flush=True)


def dsp(files, out: pathlib.Path | None = None) -> None:
    """our DSP program's STRETCH (its model, in stereo) beside the Python search it was made from"""
    for label, path in files:
        x = load(path)
        for case, s, semis in CASES:
            rate, pitch = 1 / s, 2 ** (semis / 12)
            y, way = proto.ours(x, s, semis, seconds=len(x) / FS)
            z, rho = sound(x, way, rate, pitch, "pcm", False)
            n = int(0.9 * len(y))
            miss = 10 * np.log10(np.sum((y - z)[64:n] ** 2) / np.sum(y[64:n] ** 2))
            print(line(f"{label}_{case}_DSP", y, x, way, rho, rate, pitch) + f"  (less its splices played here: {miss:.0f} dB)", flush=True)
            way = way_search(x, rate, pitch, 2048, 1024, 768)
            z, rho = sound(x, way, rate, pitch, "pcm", False)
            print(line(f"{label}_{case}_2-search", z, x, way, rho, rate, pitch), flush=True)
            if out:
                proto.write(out / f"{label}_{case}_2-search-as-the-dsp-plays-it.wav", y)


def z_mono(x, way, rate: float, pitch: float) -> np.ndarray:
    return sound(np.repeat(x.mean(1)[:, None], 2, 1), way, rate, pitch, "pcm", False)[0][:, 0]


def render(out: pathlib.Path, files) -> None:
    for label, path in files:
        x = load(path)
        (out / "more").mkdir(parents=True, exist_ok=True)
        proto.write(out / f"{label}_x0-source.wav", x)
        print(f"{label} source: ripple {ripple(x):.1f} %")
        for case, s, semis in CASES:
            rate, pitch = 1 / s, 2 ** (semis / 12)
            way = way_today(len(x), rate, pitch)
            y = z_mono(x, way, rate, pitch)
            proto.write(out / f"{label}_{case}_1-today.wav", y)
            z, rho = sound(x, way, rate, pitch, "pcm", False)
            print(line(f"{label}_{case}_1-today", np.stack((y, y), 1), x, way, rho, rate, pitch), flush=True)
            proto.write(out / "more" / f"{label}_{case}_1b-today-in-stereo.wav", z)
            for name, (way, how, level) in variants(x, rate, pitch).items():
                y, rho = sound(x, way, rate, pitch, how, level)
                proto.write(out / f"{label}_{case}_{name}.wav", y)
                print(line(f"{label}_{case}_{name}", y, x, way, rho, rate, pitch), flush=True)


def main(argv: list[str]) -> None:
    files = [tuple(a.split("=", 1)) for a in argv if "=" in a]
    if argv[:1] == ["tune"] and files:
        tune(files)
    elif argv[:1] == ["shorts"] and files:
        shorts(files)
    elif argv[:1] == ["dsp"] and files:
        dsp(files, pathlib.Path(argv[1]) if "=" not in argv[1] else None)
    elif argv[:1] == ["render"] and len(argv) > 2:
        render(pathlib.Path(argv[1]), files)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
