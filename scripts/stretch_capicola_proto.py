# SPDX-License-Identifier: AGPL-3.0-or-later
"""An offline comparison of two stretches (docs/design/sampling/stretch-capicola.md). No firmware code, no DSP code.

  ours   today's STRETCH, by our own model of the DSP program (dnfw.sampler.live.Harness), not a copy of it
  key    keyframe time stretching: the sample reduced to its extrema, played from them (the paper's algorithms 1 to 3)
  keypcm the same splices, but the heads read the sample itself; the extrema only say when and how long to splice
  onset  keypcm, and every onset of the sample is played once, at its own place on the grid

key follows M. Nielsen, "Keyframe Time Stretching via Extrema Sampling", DAFx26 (CC BY 4.0). Written from the paper; it
copies no code of github.com/heavylight-industries/capicola (AGPL-3.0). Differences from the paper are marked OURS.

  DT2_SECTIONS=.. DT2_SECTION7=.. python3 scripts/stretch_capicola_proto.py render OUTDIR [SOUND,..]
  python3 scripts/stretch_capicola_proto.py measure OUTDIR      (after render)
  python3 scripts/stretch_capicola_proto.py density             (keyframes a second, no output)

The four sounds are made here (nobody's recordings): one bar at 120 BPM, 2 s, 48 kHz."""

from __future__ import annotations

import pathlib
import sys
import wave

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

FS = 48000
N = 2 * FS
K = 128                         # the leash, keyframes
EPS = 0.001                     # the paper's threshold
LIMIT = 2400                    # OURS: the heads never further apart, and no splice longer, than this many frames (50 ms)
PAPER = 14400                   # the paper caps the splice only, at "a few hundred milliseconds"
FLOOR = 48                      # the shortest (OURS: 1 ms)
QUIET = 64                      # OURS: a flat part longer than this gets a keyframe at its end
ONSET_XF = 128                  # output samples of the crossfade that lands on an onset
ONSET_LOOP = 1200               # source frames played again and again before an onset, at least
ONSET_HOLD = 1024               # after an onset no splice for so long
LUFS = -18.0
STRETCHES = (0.5, 0.8, 1.0, 1.25, 2.0, 4.0)
TUNES = (-7, 7)
HITS = {"kick": (0, 3, 8, 10), "snare": (4, 12), "hat": (2, 6, 7, 11, 14, 15)}      # sixteenths


# -- the sounds -------------------------------------------------------------------------------------------------------
def band(x: np.ndarray, gain) -> np.ndarray:
    """x through GAIN(f), in the frequency domain (circular)"""
    return np.fft.irfft(np.fft.rfft(x) * gain(np.fft.rfftfreq(len(x), 1 / FS)), len(x))


def peak(x: np.ndarray, top: float = 0.7) -> np.ndarray:
    return x * (top / np.max(np.abs(x)))


def drums(g: np.random.Generator) -> np.ndarray:
    t = np.arange(FS // 2) / FS
    kick = np.exp(-t * 9) * np.sin(2 * np.pi * (45 * t + 110 / 28 * (1 - np.exp(-28 * t))))
    snare = 0.4 * np.exp(-t * 28) * np.sin(2 * np.pi * 185 * t) + 0.35 * np.exp(-t * 20) * g.standard_normal(len(t))
    hat = band(0.25 * np.exp(-t * 60) * g.standard_normal(len(t)), lambda f: f ** 4 / (f ** 4 + 6000.0 ** 4))
    out = np.zeros(N + FS)
    for name, snd in (("kick", kick), ("snare", snare), ("hat", hat)):
        for s in HITS[name]:
            out[s * N // 16:s * N // 16 + len(snd)] += snd
    return peak(out[:N])


def saw(f: np.ndarray, phase: float = 0.0, top: float = 16000.0) -> np.ndarray:
    ph = 2 * np.pi * np.cumsum(f) / FS + phase
    return sum(np.sin(k * ph) / k * (k * f < top) for k in range(1, int(top / f.min()) + 1))


def bass(_g) -> np.ndarray:
    out = np.zeros(N)
    step = N // 8
    for k, note in enumerate((33, 33, 45, 36, 33, 40, 43, 31)):
        f = np.full(step, 440 * 2 ** ((note - 69) / 12))
        t = np.arange(step) / FS
        x = 0.35 * band(saw(f), lambda q: 1 / (1 + (q / 300) ** 4)) + 0.3 * np.exp(-t * 14) * band(saw(f), lambda q: 1 / (1 + (q / 1800) ** 4))
        out[k * step:(k + 1) * step] = x * np.minimum(1, t / 0.003) * np.minimum(1, (step / FS - t) / 0.01)
    return peak(out)


def pad(_g) -> np.ndarray:
    """stereo: each side its own detuned voices of one chord"""
    t = np.arange(N) / FS
    env = np.minimum(1, t / 0.25) * np.minimum(1, (N / FS - t) / 0.1)
    side = []
    for c in (0, 1):
        x = sum(saw(np.full(N, 440 * 2 ** ((n - 69 + d) / 12)), 1.7 * n + 5.1 * c)
                for n in (48, 55, 60, 63, 70) for d in ((-0.08, 0.05) if c else (-0.05, 0.08)))
        side.append(band(x, lambda q: 1 / (1 + (q / 2200) ** 4)) * env)
    return peak(np.stack(side, 1))


def voice(g: np.random.Generator) -> np.ndarray:
    """four syllables: a hiss, then a pulse train through three formants, with vibrato"""
    out = np.zeros(N)
    step = N // 4
    vowels = ((700, 1220, 2600), (300, 2250, 3000), (450, 800, 2830), (530, 1840, 2480))
    for k, (note, forms) in enumerate(zip((57, 60, 59, 55), vowels, strict=True)):
        t = np.arange(step) / FS
        f = 440 * 2 ** ((note - 69) / 12) * (1 + 0.012 * np.sin(2 * np.pi * 5.5 * t))
        def form(q, forms=forms):
            return sum(a / (1 + ((q - c) / 70) ** 2) for c, a in zip(forms, (1, 0.6, 0.3), strict=True))
        v = band(saw(f, top=9000), form) * np.clip((t - 0.06) / 0.03, 0, 1) * np.clip((0.44 - t) / 0.06, 0, 1)
        h = band(g.standard_normal(step), lambda q: q ** 4 / (q ** 4 + 4000.0 ** 4) / (1 + (q / 9000) ** 4))
        out[k * step:(k + 1) * step] = v + 0.12 * h * np.exp(-((t - 0.04) / 0.02) ** 2)
    return peak(out)


SOUNDS = {"drums": drums, "bass": bass, "pad": pad, "voice": voice}


def sound(name: str) -> np.ndarray:
    """int16 steps, as the pool holds it; (frames,) or (frames, 2)"""
    return np.round(SOUNDS[name](np.random.default_rng(7)) * 32767) / 32768


# -- the keyframes (algorithm 1) ----------------------------------------------------------------------------------------
def keyframes(x: np.ndarray, eps: float = EPS) -> tuple[np.ndarray, np.ndarray]:
    """(times, values): the extrema of the B-spline of X whose value moved more than EPS from the last one kept"""
    e = np.pad(x, 2, mode="edge")
    d = (e[3:-1] - e[1:-3]) / 2                       # the spline's derivative on the frames
    s = (e[1:-3] + 4 * e[2:-2] + e[3:-1]) / 6         # its value
    n = np.nonzero((d[1:] >= 0) != (d[:-1] >= 0))[0]  # between n and n + 1
    a = np.abs(d[n]) / (np.abs(d[n]) + np.abs(d[n + 1]) + 1e-30)
    c = e[n + 1], e[n + 2], e[n + 3], e[n + 4]        # frames n - 1 .. n + 2
    v = ((1 - a) ** 3 * c[0] + (3 * a ** 3 - 6 * a ** 2 + 4) * c[1] + (-3 * a ** 3 + 3 * a ** 2 + 3 * a + 1) * c[2] + a ** 3 * c[3]) / 6
    times, vals = [0.0], [float(s[0])]
    for t, w in zip((n + a).tolist(), v.tolist(), strict=True):
        if abs(w - vals[-1]) <= eps or t - times[-1] < 1.0:      # (OURS: never two in one frame)
            continue
        if t - times[-1] > QUIET:                    # OURS: hold a flat part to its end, not one long slope over it
            lo = int(times[-1]) + 1
            away = np.nonzero(np.abs(s[lo:int(t) + 1] - vals[-1]) > eps)[0]
            end = lo + int(away[0]) - 1 if len(away) else int(t)
            if end - times[-1] > QUIET and t - end >= 1.0:
                times.append(float(end))
                vals.append(vals[-1])
        times.append(t)
        vals.append(w)
    times.append(float(len(x) - 1) if len(x) - 1 > times[-1] else times[-1] + 1)
    vals.append(float(s[-1]))
    return np.array(times), np.array(vals)


def read_key(kf, pos: np.ndarray) -> np.ndarray:
    """algorithm 2: a smoothstep between the two keyframes around each position; 0 outside the sample"""
    t, v = kf
    m = np.clip(np.searchsorted(t, pos, "right") - 1, 0, len(t) - 2)
    u = np.clip((pos - t[m]) / (t[m + 1] - t[m]), 0, 1)
    return (v[m] + (v[m + 1] - v[m]) * u * u * (3 - 2 * u)) * ((pos >= 0) & (pos <= t[-1]))


def read_pcm(x: np.ndarray, pos: np.ndarray) -> np.ndarray:
    """two taps, as today's STRETCH"""
    i = np.clip(np.floor(pos).astype(int), 0, len(x) - 2)
    return (x[i] + (x[i + 1] - x[i]) * np.clip(pos - i, 0, 1)) * ((pos >= 0) & (pos <= len(x) - 1))


# -- the splices (algorithm 3) --------------------------------------------------------------------------------------------
def onsets(x: np.ndarray) -> np.ndarray:
    """OURS: frames where the peak of 64 frames is 4 x the mean peak of the 1024 before; 50 ms apart at least"""
    p = np.max(np.abs(x[:len(x) // 64 * 64]).reshape(-1, 64), 1)
    q = np.concatenate((np.zeros(16), p))
    past = np.array([q[k:k + 16].mean() for k in range(len(p))])
    out: list[int] = []
    for k in np.nonzero(p > 4 * past + 0.01)[0]:
        lo = max(0, (k - 1) * 64)
        at = lo + int(np.nonzero(np.abs(x[lo:(k + 1) * 64]) > 0.25 * p[k])[0][0])
        if not out or at - out[-1] > 2400:
            out.append(at)
    return np.array(out)


def plan(times: np.ndarray, frames: int, rate: float, pitch: float, leash: int = K, hits=(), limit: int | None = LIMIT) -> list[tuple]:
    """the heads' way: [(first output sample, its position, output samples of the crossfade into it)]. RATE frames of the grid
    and PITCH frames of a head an output sample. HITS: the onsets (none: the paper's algorithm). LIMIT None: the paper's leash"""
    total, end = int(round(frames / rate)), frames - 1
    way = [(0, 0.0, 0)]
    n, pos, free = 0, 0.0, 0                          # now, the head, the first sample that may splice
    marks = [(int(round(o / rate)), float(o)) for o in hits if o > 0]

    def count(p):
        return np.searchsorted(times, p, "right")
    while n < total:
        span = np.arange(n, min(total, n + 4096))
        head, grid = pos + pitch * (span - n), rate * span
        ahead = head > grid + 1
        go = np.abs(count(head) - count(grid)) > leash
        if limit:
            go |= np.abs(head - grid) > limit
        go |= (head + pitch * FLOOR >= end) & (grid < end - 4 * FLOOR) & ahead      # OURS: the head never waits at the end
        due = marks[0] if marks else None
        if due:                                       # OURS: a head ahead of the grid never plays the next onset early
            go |= (span < due[0]) & (head + pitch * ONSET_XF >= due[1])
        go &= span >= free
        first = int(span[np.argmax(go)]) if go.any() else None
        if due and due[0] - ONSET_XF <= (span[-1] if first is None else first + FLOOR):     # OURS: land on the onset at its time
            at = max(n, due[0] - ONSET_XF)
            at = at if first is None else min(at, max(first, n))
            xf = max(16, due[0] - at)
            marks = marks[1:]
            if abs(pos + pitch * (due[0] - n) - due[1]) > 1:
                n, pos = at, due[1] - pitch * (due[0] - at)
                way.append((n, pos, xf))
                free = n + xf + ONSET_HOLD
                pos += pitch * xf
                n += xf
            continue
        if first is None:
            pos += pitch * len(span)
            n += len(span)
            continue
        m = count(rate * first)
        length = times[min(m + leash, len(times) - 1)] - times[min(m, len(times) - 1)]
        length = min(max(length, FLOOR), limit or PAPER)
        n, pos = first, rate * first
        xf = max(1, int(length / pitch))
        if due:                                       # OURS: a loop before an onset is never a buzz
            pos = max(0.0, min(pos, due[1] - pitch * (ONSET_XF + ONSET_LOOP)))
            xf = max(1, min(xf, due[0] - ONSET_XF - n, int((due[1] - pos) / pitch) - ONSET_XF))
        way.append((n, pos, xf))
        free = n + xf
        n, pos = n + xf, pos + pitch * xf
    return way


def play(way, total: int, pitch: float, read) -> np.ndarray:
    """the heads along WAY, each faded into over its crossfade"""
    out = np.zeros(total)
    for k, (n, pos, xf) in enumerate(way):
        stop = total if k + 1 == len(way) else min(total, way[k + 1][0] + way[k + 1][2])
        y = read(pos + pitch * np.arange(stop - n))
        g = np.ones(stop - n)
        if xf:
            g[:xf] = np.minimum(1, (np.arange(min(xf, len(g))) + 0.5) / xf)
        if k + 1 < len(way) and way[k + 1][2]:
            a = way[k + 1][0] - n
            g[a:] *= 1 - np.minimum(1, (np.arange(len(g) - a) + 0.5) / way[k + 1][2])
        out[n:stop] += y * g
    return out


def stretched(x: np.ndarray, stretch: float, semis: float, kind: str, leash: int = K, linked: bool = True,
              limit: int | None = LIMIT) -> tuple[np.ndarray, list]:
    """(the output, the splices of each side). Stereo: one way for both sides from the mean's keyframes (LINKED), or one a side"""
    sides = [x] if x.ndim == 1 else [x[:, 0], x[:, 1]]
    mean = x if x.ndim == 1 else x.mean(1)
    rate, pitch = 1 / stretch, 2 ** (semis / 12)
    total = int(round(len(x) / rate))
    out, ways = [], []
    for s in sides:
        guide = mean if linked else s
        way = plan(keyframes(guide)[0], len(x), rate, pitch, leash, onsets(guide) if kind == "onset" else (), limit)
        kf = keyframes(s) if kind == "key" else None
        out.append(play(way, total, pitch, (lambda p, kf=kf: read_key(kf, p)) if kf else (lambda p, s=s: read_pcm(s, p))))
        ways.append(way)
    return (out[0] if len(out) == 1 else np.stack(out, 1)), ways


def ours(x: np.ndarray, stretch: float, semis: float, seconds: float = 2.0) -> tuple[np.ndarray, list[tuple]]:
    """our STRETCH on one track (since 2026-12-25 the search, dnfw.sampler.stretch; before it the DT2's grains): the DSP program's own
    model, int16, BARS 1, the tempo that makes one bar last STRETCH x SECONDS, X's length. (the output, a side a column when X has two;
    its splices as stretch_compare's ways)"""
    from dnfw.perc import machines as PM
    from dnfw.perc.dsl import Prog, flt
    from dnfw.sampler import live as SL
    from dnfw.sampler import machines as SM
    from dnfw.sampler import pair
    from dnfw.sampler import program as P
    two = x.ndim == 2
    h = SL.Harness(0, samples=[[tuple(v) for v in x] if two else x.tolist()], rates=[1.0], fmts=[SM.FMT_I16S if two else SM.FMT_I16])
    h.L.right = pair.Sides(mask=0x2F0000, blocks=0x2F0100, dec=0x2F1000) if two else None
    h.defaults()
    h.set(SM.BARS_REC, 0)
    h.set(SM.TUNE_REC, 60 + int(semis))
    a = PM.FRAME + P.TEMPO_OFFSET
    h.mem.put(a & ~3, (h.mem.get(a & ~3) & 0xFFFF0000) | round(240 / seconds * 120 / stretch))
    total = int(round(len(x) * stretch))
    out: list = []
    way: list[tuple] = [(0, 0.0, 0)]

    def word(name: str) -> int:
        return h.mem.get(h.L.state + 4 * P.V[name])
    for b in range(total // 32 + 2):
        at, ready, jump = word("pos") + flt(word("frac")), word("seg") == 1, word("jj")
        if two:
            pair.new_block(Prog("run", mem=h.mem, fast=True), h.L)
        left = h.block(SM.TYPE_OF["STRETCH"], 60.0, b == 1)
        if two:
            out += zip(left, (flt(h.mem.get(h.L.right.blocks + 4 * k)) for k in range(32)), strict=True)
        else:
            out += left
        if ready and jump and word("ph0") == 32:
            way.append((32 * (b - 1), at + (jump - (1 << 32) if jump >> 31 else jump), 1024))
    return np.array(out[32:32 + total]), way


# -- the files --------------------------------------------------------------------------------------------------------------
def loudness(x: np.ndarray) -> float:
    """BS.1770's K weighting (its two filters' 48 kHz coefficients) without its gate, LUFS"""
    y = x if x.ndim == 2 else np.stack((x, x), 1)
    z = np.exp(-2j * np.pi * np.fft.rfftfreq(2 * len(y)))
    a = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z ** 2) / (1 - 1.69065929318241 * z + 0.73248077421585 * z ** 2)
    b = (1 - 2 * z + z ** 2) / (1 - 1.99004745483398 * z + 0.99007225036621 * z ** 2)
    w = np.fft.irfft(np.fft.rfft(y, 2 * len(y), 0) * (a * b)[:, None], 2 * len(y), 0)[:len(y)]
    return -0.691 + 10 * np.log10(np.sum(np.mean(w ** 2, 0)) + 1e-12)


def write(path: pathlib.Path, x: np.ndarray) -> float:
    """24 bits, stereo, at LUFS; -> the gain in dB. (Peaks over full scale: the gain is held under them, and said)"""
    gain = LUFS - loudness(x)
    room = -20 * np.log10(np.max(np.abs(x))) - 0.1
    if gain > room:
        print(f"  {path.name}: {gain - room:.1f} dB under the common loudness (its peak)")
        gain = room
    y = (x if x.ndim == 2 else np.stack((x, x), 1)) * 10 ** (gain / 20)
    w = np.round(y * 8388607).astype("<i4")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(3)
        f.setframerate(FS)
        f.writeframes(w.reshape(-1).view(np.uint8).reshape(-1, 4)[:, :3].tobytes())
    return gain


def cases() -> list[tuple[str, float, int]]:
    return [(f"x{s:.2f}", s, 0) for s in STRETCHES] + [(f"x1.00_tune{t:+d}", 1.0, t) for t in TUNES]


def kinds(name: str) -> dict:
    out = {"2-key": ("key", True), "3-keypcm": ("keypcm", True)}
    if name == "drums":                               # (the only one with onsets by our detector)
        out["4-onset"] = ("onset", True)
    if name == "pad":
        out["5-key-two-ways"] = ("key", False)
    return out


def render(out: pathlib.Path, names) -> None:
    for name in names:
        x = sound(name)
        write(out / name / f"{name}_0-source.wav", x)
        for label, s, semis in cases():
            y, _way = ours(x if x.ndim == 1 else x.mean(1), s, semis)
            np.save(out / "raw" / f"{name}_{label}_1-ours.npy", y)
            write(out / name / f"{name}_{label}_1-ours.wav", y)
            for tag, (kind, linked) in kinds(name).items():
                y, ways = stretched(x, s, semis, kind, linked=linked)
                np.save(out / "raw" / f"{name}_{label}_{tag}.npy", y)
                write(out / name / f"{name}_{label}_{tag}.wav", y)
                print(name, label, tag, "splices", *(len(w) - 1 for w in ways), flush=True)
        for leash in (32, 512):                       # the leash's own sound, at 2x
            write(out / "leash" / f"{name}_x2.00_2-key_leash{leash}.wav", stretched(x, 2.0, 0, "key", leash)[0])
        for s in (0.5, 2.0):                          # ... and the paper's leash, with no limit in time
            write(out / "leash" / f"{name}_x{s:.2f}_2-key_no-limit.wav", stretched(x, s, 0, "key", limit=None)[0])


def density() -> None:
    g = np.random.default_rng(1)
    t = np.arange(N) / FS
    more = {"white noise": 0.5 * np.clip(g.standard_normal(N) / 3, -1, 1), "sine 10 kHz": 0.5 * np.sin(2 * np.pi * 1e4 * t),
            "sine 20 kHz": 0.5 * np.sin(2 * np.pi * 2e4 * t)}
    for name, x in {**{n: sound(n) for n in SOUNDS}, **more}.items():
        x = x if x.ndim == 1 else x[:, 0]
        tm, _v = keyframes(x)
        worst = np.max(np.searchsorted(tm, np.arange(32, N)) - np.searchsorted(tm, np.arange(0, N - 32)))
        print(f"{name:12s} {len(tm) * FS / N:8.0f} keyframes/s, at most {worst} in 32 frames, "
              f"8 B each: {8 * len(tm) * FS / N / 96000:.2f} x the int16 sample")


# -- the measurements -------------------------------------------------------------------------------------------------------
def env(x: np.ndarray, w: int = 48) -> np.ndarray:
    """RMS over W samples, every sample"""
    c = np.cumsum(np.concatenate((np.zeros(w), x ** 2)))
    return np.sqrt(np.maximum(0, c[w:] - c[:-w]) / w)


def attacks(y: np.ndarray, src: np.ndarray, stretch: float, semis: int) -> tuple[float, float, int, int]:
    """drums: the first 6 ms of each snare and hat (8 hits; the kick is too like itself), over 2 kHz, looked for in the output around
    its place on the grid (normalised correlation over 0.5, at a quarter of its level or more): (mean, worst |time error| in ms of its
    best match, hits found, matches more than one)"""
    def high(q):
        return q ** 4 / (q ** 4 + 2000.0 ** 4)
    pitch, n = 2 ** (semis / 12), 288
    reach = int(min(0.45 * 6000 * stretch, 5760))
    errs, more = [], 0
    y, src = band(y, high), band(src, high)
    for s in sorted(HITS["snare"] + HITS["hat"]):
        at = s * N // 16
        t = read_pcm(src, at + pitch * np.arange(n))
        lo = max(0, int(at * stretch) - reach)
        z = y[lo:int(at * stretch) + reach + n]
        c = np.correlate(z, t, "valid")
        power = np.convolve(z ** 2, np.ones(n), "valid")
        c = c / np.sqrt(np.sum(t ** 2) * power + 1e-9) * (power > np.sum(t ** 2) / 16)
        found = []
        for k in np.argsort(-c):
            if c[k] < 0.5:
                break
            if all(abs(k - q) > 240 for q in found):
                found.append(int(k))
        if found:
            errs.append(abs(lo + found[0] - at * stretch) / 48)
            more += len(found) - 1
    return float(np.mean(errs)) if errs else -1.0, float(np.max(errs)) if errs else -1.0, len(errs), more


def wobble(x: np.ndarray, src: np.ndarray, stretch: float) -> float:
    """the spread (dB) of the level against the source's own level at the same place of the grid: 20 ms windows, the first 90 %
    (ours may end some grains early), levels under -34 dB of the source's highest taken as that"""
    a, b = env(x, 960)[960:int(0.9 * len(x)):240], env(src, 960)
    at = np.minimum((np.arange(len(a)) * 240 + 960) / stretch, len(b) - 1).astype(int)
    keep = b[at] > 0.05 * b.max()
    return float(np.std(20 * np.log10(np.maximum(a[keep], 0.02 * b.max()) / b[at][keep])))


def measure(out: pathlib.Path) -> None:
    raw = out / "raw"
    print("drums: |time error| mean / worst ms, snares and hats found of 8, repeats")
    for label, s, semis in cases():
        row = [(f.stem.split("_")[-1], attacks(np.load(f), sound("drums"), s, semis)) for f in sorted(raw.glob(f"drums_{label}_[1-9]*.npy"))]
        print(f"  {label:14s}", *(f"{k}: {m:.1f}/{w:.1f} {ok} +{ex} |" for k, (m, w, ok, ex) in row))
    print("drums, key, repeats by leash: ", *(f"x{s} {k}: {attacks(stretched(sound('drums'), s, 0, 'key', k)[0], sound('drums'), s, 0)[2:]}"
                                              for s in (2.0, 4.0) for k in (32, 128, 512, 1024)))
    print("ours: silence at the end, ms:", *(f"{f.stem}: {(len(y) - np.nonzero(np.abs(y) > 1e-4)[0][-1]) / 48:.0f}" for f in sorted(raw.glob("pad_*ours.npy"))
                                             for y in [np.load(f)]))
    print("level spread against the source's level, dB")
    for name in ("bass", "pad", "voice"):
        src = sound(name)
        src = src if src.ndim == 1 else src[:, 0]
        for label, s, _t in cases():
            row = []
            for f in sorted(raw.glob(f"{name}_{label}_[1-9]*.npy")):
                y = np.load(f)
                if y.ndim == 1 and name == "pad":
                    ref = sound(name).mean(1)
                else:
                    ref = src
                row.append(f"{f.stem.split('_')[-1]}: {wobble(y if y.ndim == 1 else y[:, 0], ref, s):.2f} |")
            print(f"  {name:6s}{label:14s}", *row)
    print("x1.00, no TUNE: signal to error, dB, against the sample")
    for name in SOUNDS:
        x = sound(name)
        y = np.load(raw / f"{name}_x1.00_2-key.npy")
        o = np.load(raw / f"{name}_x1.00_1-ours.npy")
        m = x if x.ndim == 1 else x.mean(1)
        cut = slice(200, len(m) - 4096)
        print(f"  {name:6s} key {10 * np.log10(np.sum(x[cut] ** 2) / np.sum((y - x)[cut] ** 2)):.1f}"
              f"   ours {10 * np.log10(np.sum(m[cut] ** 2) / (np.sum((o - m)[cut] ** 2) + 1e-20)):.1f}")
    print("pad: correlation of the sides; side level against the mid, dB")
    src = sound("pad")
    for label, y in [("source", src)] + [(f.stem, np.load(f)) for f in sorted(raw.glob("pad_*.npy")) if "ours" not in f.stem]:
        le, ri = y[:, 0], y[:, 1]
        print(f"  {label:34s} {np.corrcoef(le, ri)[0, 1]:+.3f}  {10 * np.log10(np.mean((le - ri) ** 2) / np.mean((le + ri) ** 2)):+.2f}")


def main(argv: list[str]) -> None:
    if argv[:1] == ["density"]:
        density()
    elif argv[:1] == ["render"] and len(argv) in (2, 3):
        out = pathlib.Path(argv[1])
        (out / "raw").mkdir(parents=True, exist_ok=True)
        render(out, argv[2].split(",") if len(argv) == 3 else tuple(SOUNDS))
    elif argv[:1] == ["measure"] and len(argv) == 2:
        measure(pathlib.Path(argv[1]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
