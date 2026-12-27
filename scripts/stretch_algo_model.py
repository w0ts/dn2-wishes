# SPDX-License-Identifier: AGPL-3.0-or-later
"""STRETCH's ALGO knob, stage 1: SMOOTH, BEATS and LONG in Python (docs/design/sampling/stretch-capicola.md). Offline, no DSP code.

SMOOTH is the block-by-block copy of dnfw.sampler.stretch for one voice, one way, no loop, in float64 (`check` holds it to the DSP program's
own model). BEATS and LONG change its settings and add what a block could do on the DSP; nothing here looks further ahead than that.

  check              SMOOTH here against the DSP program's model (needs DT2_SECTIONS, DT2_SECTION7)
  tune               the settings of BEATS and LONG swept
  render OUTDIR      the WAV files of the synthetic sounds and their measurements"""

from __future__ import annotations

import pathlib
import sys
from typing import NamedTuple

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import stretch_capicola_proto as proto
import stretch_compare as cmp

FS, N = proto.FS, proto.N
BLOCK, DEC, POINTS, LAGS, FINE, ASK, NEAR = 32, 16, 64, 96, 34, 256, 0.1
STRETCHES = (0.5, 1.5, 2.0)


class Algo(NamedTuple):
    grain: int = 2048
    fade: int = 1024
    passes: int = 1                              # coarse searches of 96 places, one a block: the reach is 768 frames each
    attacks: bool = False
    level: bool = False                          # the fade's two gains made up for heads that are not alike
    land: int = 128                              # output samples of the fade that ends on an attack
    after: int = 960                             # frames after an attack a head does not go back into
    look: int = 4096                             # frames past the grid the attacks are looked for
    ratio: float = 2.0                           # an attack: this much over what came before
    hold: float = 0.93
    every: int = 1                               # the search's 64 points this many times further apart (over the fade's length)

    @property
    def reach(self) -> int:
        return LAGS * DEC // 2 * self.passes


SMOOTH = Algo()
BEATS = Algo(attacks=True)
LONG = Algo(grain=4096, fade=2048, passes=2)     # stage 1's; on the User's own pad loops PADS is closer to the source and steadier
PADS = Algo(grain=2560, fade=2048)
ALGOS = {"1-SMOOTH": SMOOTH, "2-BEATS": BEATS, "3-PADS": PADS}


# -- the attacks, as a voice finds them while it plays ---------------------------------------------------------------------------
class Tracker:
    """32 points a block, 4 frames apart (8 above 2 frames a sample), ahead of the grid. An attack: the largest step between two points,
    or the largest point, RATIO over the highest of the windows before it, which counts HOLD times less a window"""
    POINTS = 32
    LEAST = 2400                                 # frames between two attacks
    EARLY = 24                                   # frames an attack is taken before the point that shows it

    def __init__(self, x: np.ndarray, algo: Algo):
        self.x, self.a = x, algo
        self.at = 0
        self.step = self.size = None
        self.found: list[int] = []
        self.newest = -10 ** 9
        self.reads = 0

    def block(self, grid: float, t: float) -> None:
        self.reads = 0
        every = 4 if t <= 2 else 8
        if self.at > grid + self.a.look or len(self.found) > 1:
            return
        k = self.at + every * np.arange(self.POINTS)
        v = self.x[np.minimum(k, len(self.x) - 1)]
        self.reads = self.POINTS
        d, v = np.abs(np.diff(v)), np.abs(v[1:])     # (a window's first point is the last one's last)
        step, size = float(d.max()), float(v.max())
        if self.step is None:                    # (the note's own first window: its start is an attack already)
            self.step, self.size = step, size
        hit = step > self.a.ratio * self.step + 0.01 or size > self.a.ratio * self.size + 0.02
        if hit and self.at - self.newest > self.LEAST:
            what = d if step > self.a.ratio * self.step + 0.01 else v
            n = 1 + int(np.argmax(what > 0.3 * what.max()))
            self.newest = self.at + every * n
            self.found.append(max(0, self.newest - self.EARLY))
        self.step, self.size = max(step, self.a.hold * self.step), max(size, self.a.hold * self.size)
        self.at += every * (self.POINTS - 1)


# -- the search --------------------------------------------------------------------------------------------------------------------
def _at(x: np.ndarray, k: np.ndarray) -> np.ndarray:
    return x[np.clip(k, 0, len(x) - 1)]


def _score(num, energy, et, floor, loss):
    return num * np.abs(num) / (energy + floor) - loss * et


def search(x: np.ndarray, a: int, low: int, high: int, grid: float, algo: Algo) -> tuple[int, float]:
    """(the jump from a head at A, the heads' likeness there): coarse at LAGS places a pass from LOW to HIGH, then every frame round the best"""
    e = algo.every
    t = _at(x, a + DEC * e * np.arange(POINTS))
    et = float(np.sum(t * t))
    best = None
    for k in range(algo.passes):
        lags = low + LAGS * DEC * k + DEC * np.arange(LAGS)
        pairs = min(LAGS // 2, 1 + (high - low - LAGS * DEC * k) // 32)
        if pairs < 1:
            break
        lags = lags[:2 * pairs]
        z = _at(x, a + lags[:, None] + DEC * e * np.arange(POINTS))
        energy = np.sum(z * z, 1)
        allof = float(np.sum(_at(x, a + low + LAGS * DEC * k + DEC * np.arange(LAGS + POINTS)) ** 2))
        s = _score(z @ t, energy, et, 1e-3 * et + 1e-4 * allof + 1e-6, NEAR * np.abs(lags - grid) / algo.reach)
        j = int(np.argmax(s))
        if best is None or s[j] > best[0]:
            best = (s[j], int(lags[j]))
    start = max(best[1] - DEC, -a)
    lags = start + np.arange(FINE)
    z = _at(x, a + lags[:, None] + DEC * e * np.arange(POINTS))
    energy, num = np.sum(z * z, 1), z @ t
    j = int(np.argmax(_score(num, energy, et, 1e-3 * et + 1e-6, 0.0)))
    return min(int(lags[j]), high), float(num[j] / np.sqrt(et * energy[j] + 1e-12))


# -- a voice -----------------------------------------------------------------------------------------------------------------------
class Voice:
    """dnfw.sampler.stretch's setup / ends / jump / stage / read, a block at a time; what BEATS adds is marked"""

    def __init__(self, x: np.ndarray, rate: float, pitch: float, algo: Algo):
        self.x, self.t, self.rate, self.a = x, rate, pitch, algo
        self.u, self.gd, self.ph = 0.0, 0.0, 0
        self.ready_at, self.new, self.rho = None, 0, 1.0
        self.fade, self.b = 0, 0
        self.way: list[tuple] = [(0, 0.0, 0)]
        self.rhos: list[float] = [1.0]
        self.tracker = Tracker(x, algo) if algo.attacks else None
        self.past = None                         # the last attack
        self.scans: list[int] = []

    # .. BEATS: the next attack and its time
    def due(self):
        """(output samples from now to the next attack, its frame)"""
        if not self.tracker or not self.tracker.found:
            return None
        o = self.tracker.found[0]
        return (o - (self.u + self.gd)) / self.t, o

    def attacks(self) -> bool:
        """an attack that has passed goes; one that is LAND samples away is landed on. True: the head jumped"""
        had = bool(self.tracker.found)
        self.tracker.block(self.u + self.gd, self.t)
        if self.tracker.found and not had:
            self.ready_at = None                 # (nor one found without knowing of this one)
        self.scans.append(self.tracker.reads)
        d = self.due()
        while d and d[0] <= 0:
            self.past = d[1]
            self.tracker.found.pop(0)
            self.ready_at = None                 # (a jump found before it is no use after it)
            d = self.due()
        if not d or d[0] >= self.a.land + BLOCK or d[0] < 48:
            return False
        jump = round(d[1] - self.rate * d[0] - self.u)
        if abs(jump) <= 1 or self.ph < self.fade:
            return False
        self.splice(jump, self.a.land if d[0] >= self.a.land else BLOCK, 0.0)
        return True

    def splice(self, jump: int, fade: int, rho: float) -> None:
        self.u += jump
        self.gd -= jump
        self.ph, self.ready_at, self.fade = 0, None, fade
        self.way.append((BLOCK * self.b, self.u, fade))
        self.rhos.append(rho)

    def jump(self) -> None:
        if self.ready_at is None or self.b < self.ready_at or self.ph < self.a.fade:
            return
        near = self.u + self.rate * (self.a.fade + 64) >= len(self.x)
        d = self.due()
        if self.ph < self.a.grain and not near and not (d and d[1] - self.u <= self.rate * (self.a.fade + 64)):
            return
        if d and self.new and d[0] < self.a.fade + self.a.land + BLOCK:
            return                               # BEATS: no time for a fade before the attack: go on to it
        if self.new:
            self.splice(self.new, self.a.fade, self.rho)
        else:
            self.ph, self.ready_at, self.fade = 0, None, 0

    def stage(self) -> None:
        if self.ready_at is None and self.ph >= ASK:
            self.target()

    def target(self) -> None:
        a, fade = self.a, self.a.fade
        n = max(0.0, a.grain - self.ph)
        n = max(0.0, min(n, (len(self.x) - self.u) / self.rate - (fade + 64)))
        d = self.due()
        if d and (d[1] - self.u) / self.rate < d[0]:     # BEATS: the head would come to the attack too early: the fade over before
            n = max(0.0, min(n, (d[1] - self.u) / self.rate - (fade + 64)))
        at = int(self.u + self.rate * n)
        grid = self.gd + (self.t - self.rate) * n
        low, high = grid - a.reach, grid + a.reach
        left = len(self.x) - at
        end = min(2 * fade + 128, max(0.0, (left - grid) / self.t))
        high = min(high, left - end * self.rate)
        low = max(low, -at)
        past, d = self.past, None                # BEATS: the attacks as they stand when the splice comes
        for o in self.tracker.found if self.tracker else ():
            d = (o - (self.u + self.gd)) / self.t, o
            if d[0] > n + fade:
                break
            past, d = o, None
        if d:                                    # .. the head comes to the attack at its time or later
            alone = a.grain + fade + a.land + 2 * BLOCK      # (the longest it plays on before another jump may be over)
            high = min(high, d[1] - at - self.rate * min(alone, max(0.0, d[0] - n)))
        if past is not None:                     # .. and does not go back into the last one
            low = max(low, min(past + a.after - at, grid + a.reach / 2))
        if high < low:
            low, high = (high - a.reach if d else max(high - a.reach, 0)), max(high, -at)
            low = max(low, -at)
        if low <= 1 and high >= -1:
            self.new, self.ready_at = 0, self.b + 1
        elif high - low < 32:
            self.new, self.ready_at, self.rho = int(high), self.b + 1, 0.0
        else:
            self.new, self.rho = search(self.x, at, int(low), int(high), grid, a)
            self.ready_at = self.b + a.passes + 2

    def block(self) -> bool:
        """False: the head or the grid is at the sample's end"""
        if max(self.u + 64 * self.rate, self.u + self.gd + 64 * self.t) >= len(self.x):
            return False
        if not (self.tracker and self.attacks()):
            self.jump()
        self.stage()
        self.u += BLOCK * self.rate
        self.gd += BLOCK * (self.t - self.rate)
        self.ph += BLOCK
        self.b += 1
        return True


def play(x: np.ndarray, way, rhos, total: int, pitch: float, level: bool) -> np.ndarray:
    """the heads along WAY. LEVEL: both gains times 1 + c 4 g (1 - g), linear inside a block, c from the search's likeness"""
    out = np.zeros((total, x.shape[1]))
    for k, (n, pos, fade) in enumerate(way):
        stop = total if k + 1 == len(way) else min(total, way[k + 1][0] + way[k + 1][2])
        if stop <= n:
            continue
        y = np.stack([proto.read_pcm(x[:, c], pos + pitch * np.arange(stop - n)) for c in range(x.shape[1])], 1)
        w = min(fade, stop - n)
        if w:
            g = (np.arange(w) + 0.5) / fade
            up = np.ones(w)
            if level:
                c = np.sqrt(2 / (1 + np.clip(rhos[k], 0, 1))) - 1
                knots = np.arange(0, w + BLOCK, BLOCK)
                q = knots / fade
                up = np.interp(np.arange(w), knots, 1 + c * 4 * np.clip(q * (1 - q), 0, 1))
            out[n:n + w] = (out[n:n + w] * (1 - g)[:, None] + y[:w] * g[:, None]) * up[:, None]
        out[n + w:stop] = y[w:]
    return out


def run(x: np.ndarray, stretch: float, algo: Algo, semis: float = 0):
    """(the output, a side a column; the voice)"""
    x = x if x.ndim == 2 else x[:, None]
    v = Voice(x.mean(1), 1 / stretch, 2 ** (semis / 12), algo)
    while v.block():
        pass
    return play(x, v.way, v.rhos, BLOCK * v.b, v.rate, algo.level), v


# -- the sounds and what is measured -----------------------------------------------------------------------------------------------
HITS = np.array(sorted({s * N // 16 for ss in proto.HITS.values() for s in ss}))


def texture(g: np.random.Generator) -> np.ndarray:
    """stereo: filtered noise that swells, over a low fifth"""
    t = np.arange(N) / FS
    side = []
    for c in (0, 1):
        f = proto.band(g.standard_normal(N), lambda q: 1 / (1 + ((q - 900) / 250) ** 2)) * (1 + 0.5 * np.sin(2 * np.pi * 1.5 * t + c))
        side.append(0.5 * f / np.max(np.abs(f)) + 0.2 * np.sin(2 * np.pi * 65.4 * t) + 0.15 * np.sin(2 * np.pi * 98 * t + c))
    return proto.peak(np.stack(side, 1))


def sounds() -> dict[str, np.ndarray]:
    drums, pad, bass = proto.sound("drums"), proto.sound("pad"), proto.sound("bass")
    two = np.repeat(drums[:, None], 2, 1)
    return {"drums": drums, "pad": pad, "texture": texture(np.random.default_rng(11)),
            "mix": proto.peak(two + 0.45 * pad + 0.5 * bass[:, None])}


def heard(v: Voice, total: int, stretch: float, hits) -> dict:
    """each true attack: the times a head passes it with half its gain or more"""
    lost = again = 0
    errs = []
    for o in hits[1:]:                           # (the first is the note's own start)
        times = []
        for k, (n, pos, fade) in enumerate(v.way):
            stop = total if k + 1 == len(v.way) else v.way[k + 1][0] + v.way[k + 1][2] / 2
            s = n + (o - pos) / v.rate
            if n + fade / 2 <= s < stop:
                times.append(s)
        lost += not times
        again += max(0, len(times) - 1)
        if times:
            errs.append(max(abs(s - o * stretch) for s in times) / 48)
    return {"lost": lost, "twice": again, "mean": float(np.mean(errs)) if errs else 0.0, "worst": float(np.max(errs)) if errs else 0.0}


def dips(y: np.ndarray, x: np.ndarray, stretch: float) -> tuple[float, float]:
    """(the spread, the deepest 1 %) in dB of the level (20 ms) against the source's own at the same place of the grid"""
    x = x if x.ndim == 2 else x[:, None]
    a, b = (np.sqrt(np.mean([proto.env(s, 960) ** 2 for s in z.T], 0)) for z in (y, x))
    n = np.arange(960, int(0.9 * len(y)) - 960, 240)
    s = b[np.minimum(((n + 480) / stretch - 480).clip(0).astype(int), len(b) - 1)]
    keep = s > 0.05 * b.max()
    d = 20 * np.log10(np.maximum(a[n][keep], 0.01 * b.max()) / s[keep])
    return float(np.std(d)), float(np.quantile(d - np.median(d), 0.01))


def line(y, v: Voice, x, stretch: float, hits) -> str:
    two = np.repeat(x[:, None], 2, 1) if x.ndim == 1 else x
    yy = np.repeat(y, 2, 1) if y.shape[1] == 1 else y
    _z, rho = cmp.play(v.way, len(y), v.rate, [lambda p, s=two[:, c]: proto.read_pcm(s, p) for c in (0, 1)])
    r = rho if len(rho) else np.ones(1)
    s, d = dips(y, x, stretch)
    out = (f"splices {len(v.way) - 1:3d}  alike {r.mean():+.2f} (worst tenth {np.quantile(r, 0.1):+.2f})  spectrum {cmp.colour(yy, two, 1 / stretch, v.rate):5.2f} dB"
           f"  level spread {s:4.2f} dB, dips {d:6.1f} dB")
    if len(hits):
        h = heard(v, len(y), stretch, hits)
        out += f"  attacks: off {h['mean']:5.1f} ms (worst {h['worst']:5.1f}), lost {h['lost']}, twice {h['twice']}"
    return out


def check() -> None:
    for name in ("drums", "bass"):
        x = proto.sound(name)
        for s in STRETCHES:
            y, v = run(x, s, SMOOTH)
            z, way = proto.ours(x, s, 0)
            n = min(len(y), len(z)) - 2048
            err = 10 * np.log10(np.sum((y[64:n, 0] - z[64:n]) ** 2) / np.sum(z[64:n] ** 2) + 1e-20)
            same = sum(a[0] == b[0] and abs(a[1] - b[1]) < 1.5 for a, b in zip(v.way[1:], way[1:], strict=False))
            print(f"{name} x{s}: {same} of {len(way) - 1} splices the same ({len(v.way) - 1} here), the sound's difference {err:.0f} dB", flush=True)


def tune() -> None:
    zs = sounds()
    for s in STRETCHES:
        for name in ("drums", "mix"):
            for what, a in {"SMOOTH": SMOOTH, "BEATS": BEATS, "level": BEATS._replace(level=True), "land 256": BEATS._replace(land=256),
                            "ratio 1.5": BEATS._replace(ratio=1.5), "ratio 2.5": BEATS._replace(ratio=2.5), "after 480": BEATS._replace(after=480),
                            "fade 512": BEATS._replace(fade=512)}.items():
                y, v = run(zs[name], s, a)
                print(f"{name:8s}x{s:g} {what:12s}", line(y, v, zs[name], s, HITS), flush=True)
        for name in ("pad", "texture"):
            for what, a in {"SMOOTH": SMOOTH, "g4096 f2048 r768": Algo(4096, 2048), "g4096 f2048 r1536": Algo(4096, 2048, 2), "g8192 f4096 r2304": Algo(8192, 4096, 3),
                            "g8192 f4096 r3840": Algo(8192, 4096, 5), "same, over the fade": Algo(8192, 4096, 3, every=4),
                            "g16384 f8192 r3840": Algo(16384, 8192, 5), "g8192 level": Algo(8192, 4096, 3, level=True)}.items():
                y, v = run(zs[name], s, a)
                print(f"{name:8s}x{s:g} {what:20s}", line(y, v, zs[name], s, ()), flush=True)


def render(out: pathlib.Path) -> None:
    for name, x in sounds().items():
        proto.write(out / name / f"{name}_0-source.wav", x)
        for s in STRETCHES:
            for tag, a in ALGOS.items():
                y, v = run(x, s, a)
                proto.write(out / name / f"{name}_x{s:.1f}_{tag}.wav", y)
                print(f"{name:8s}x{s:g} {tag:9s}", line(y, v, x, s, HITS if name in ("drums", "mix") else ()), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check()
    elif sys.argv[1:] == ["tune"]:
        tune()
    elif len(sys.argv) == 3 and sys.argv[1] == "render":
        render(pathlib.Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
