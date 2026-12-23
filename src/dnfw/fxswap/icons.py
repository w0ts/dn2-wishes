"""FX 1/3's swap icons (2026-11-29, the User's pick: scratch/flash/dn2test-2026-11-29/icons): 17 x 17 one-pixel drawings in
stock's style (BR's dot grid, OVER's knob, SRR's diamond), each a function of the knob's amount P (0..1). Pure: rows of
bools, row 0 the top. scripts/gen_fxs_icons.py makes csrc/fxswap/fxs_icons.h from them (csrc/fxswap/fxs.c fxs_draw)."""
from __future__ import annotations

import math

N = 17


def blank(w: int = N, h: int = N) -> list[list[bool]]:
    return [[False] * w for _ in range(h)]


def put(g: list[list[bool]], x: float, y: float) -> None:
    xi, yi = int(round(x)), int(round(y))
    if 0 <= yi < len(g) and 0 <= xi < len(g[0]):
        g[yi][xi] = True


def line(g, x0, y0, x1, y1) -> None:
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        t = i / n
        put(g, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)


def curve(g, f, x0: int = 0, x1: int = N - 1) -> None:
    """a connected plot of y = f(x) over x0..x1 (vertical gaps filled)"""
    prev = None
    for x in range(x0, x1 + 1):
        y = f(x)
        if prev is not None:
            line(g, x - 1, prev, x, y)
        else:
            put(g, x, y)
        prev = y


def circle(g, cx, cy, r) -> None:
    for a in range(0, 360, 4):
        put(g, cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)))


C = (N - 1) / 2


def fuzz(p: float):
    """a sine squared off: the clip level comes down as the drive goes up"""
    g = blank()
    amp = 6 * (1 + 5 * p)
    curve(g, lambda x: C - max(-6, min(6, amp * math.sin(2 * math.pi * x / 16))))
    return g


def fold(p: float):
    """a sine folded back into the band: more folds as the amount goes up"""
    g = blank()
    amp, lim = 6 * (1 + 0.9 * p), 6.0

    def f(x):
        v = amp * math.sin(2 * math.pi * x / 16)
        while abs(v) > lim:
            v = math.copysign(2 * lim - abs(v), v)
        return C - v
    curve(g, f)
    return g


def dist(p: float):
    """the transfer curve over dotted axes: straight at 0, an S at full drive"""
    g = blank()
    for i in range(0, N, 2):
        put(g, i, C)
        put(g, C, i)
    k = 0.3 + 5 * p
    curve(g, lambda x: C - 7 * math.tanh(k * (x - C) / 8) / math.tanh(k), 1, N - 2)
    return g


def tape(p: float):
    """two reels and the tape under them; the spokes turn with the amount"""
    g = blank()
    for cx in (4, 12):
        circle(g, cx, 6, 3.0)
        put(g, cx, 6)
        a = p * math.pi + (0 if cx == 4 else math.pi / 3)
        for s in range(2):
            b = a + s * math.pi
            line(g, cx + 1.2 * math.cos(b), 6 + 1.2 * math.sin(b), cx + 2.2 * math.cos(b), 6 + 2.2 * math.sin(b))
    line(g, 4, 9, 4, 12)
    line(g, 12, 9, 12, 12)
    line(g, 4, 12, 12, 12)
    line(g, 0, 15, 16, 15)
    return g


def harm(p: float):
    """harmonic bars: the upper ones rise with the amount"""
    g = blank()
    for n in range(1, 7):
        h = 14 * (1 / n) ** (2.2 - 1.9 * p)
        x = 1 + (n - 1) * 3
        line(g, x, 15, x, 15 - max(1, h))
        line(g, x + 1, 15, x + 1, 15 - max(1, h))
    return g


def ring(p: float):
    """two rings, closer and more interlocked as the frequency goes up"""
    g = blank()
    d = 3.5 - 2.5 * p
    circle(g, C - d, C, 5)
    circle(g, C + d, C, 5)
    return g


def sub(p: float):
    """the note above, the octave below growing with the level"""
    g = blank()
    curve(g, lambda x: 4 - 2.5 * math.sin(2 * math.pi * x / 8))
    a = 1 + 4 * p
    curve(g, lambda x: 11.5 - a * math.sin(2 * math.pi * x / 16))
    return g


def gatr(p: float):
    """a gate pattern: the closed steps go down with the depth"""
    g = blank()
    top, low = 3, 3 + 11 * p
    pat = [1, 0, 1, 1, 0, 1, 0, 1]
    y_prev = None
    for i, on in enumerate(pat):
        y = top if on else low
        x0, x1 = i * 2, i * 2 + 2
        if y_prev is not None and y != y_prev:
            line(g, x0, y_prev, x0, y)
        line(g, x0, y, min(x1, N - 1), y)
        y_prev = y
    line(g, 0, 15, N - 1, 15)
    return g


def rect(p: float):
    """(2026-12-12) a sine over a dotted zero line, its negative half folded up as the amount grows: clean, the half wave
    (the negative half flat at 0), the full wave (both halves up: the octave)"""
    g = blank()
    for i in range(0, N, 2):
        put(g, i, C)
    c = 1 - 2 * p                                # the DSP's u = max(u, c u)

    def f(x):
        v = math.sin(2 * math.pi * x / 16)
        return C - 6 * (v if v >= 0 else c * v)
    curve(g, f)
    return g


def flng(p: float):
    """(2026-12-12) the flanger's comb over the floor line: flat at 0, its notches deepening with the depth"""
    g = blank()

    def f(x):
        h = abs(1 + p * complex(math.cos(2 * math.pi * x / 8), -math.sin(2 * math.pi * x / 8))) / (1 + p)
        return 2 + 11 * (1 - h)
    curve(g, f)
    line(g, 0, 15, N - 1, 15)
    return g


def filt(p: float):
    """(2026-12-12) the DJ filter's curve over the floor line: flat at the middle step (8, the knob's 64: the dry), below
    it a low-pass closing from the right, above it a high-pass opening from the left"""
    g = blank()
    s = round(p * (STEPS - 1)) - 8              # -8 .. 7 (fxs.c: step = round(value x 15 / 127); 64 -> 8)
    edge = 16 + 2 * s if s < 0 else 2 * s       # the cutoff's column

    def f(x):
        d = (x - edge) if s < 0 else (edge - x) if s > 0 else -1
        bump = 1 if s and -2 < d <= 0 else 0    # a mild resonance at the corner (RESO 36)
        return 3 - bump + min(12, 3 * max(0, d))
    curve(g, f)
    line(g, 0, 15, N - 1, 15)
    return g


ICONS = {"FUZZ": fuzz, "FOLD": fold, "DIST": dist, "TAPE": tape, "HARM": harm, "RING": ring, "SUB": sub, "GATR": gatr,
         "RECT": rect, "FLNG": flng, "FILT": filt}


# the drawings' order (fxs.c icon_type: by type, FUZZ FOLD DIST TAPE HARM RING SUB GATR, then 2026-12-12 RECT FLNG FILT)
ORDER = ("FUZZ", "FOLD", "DIST", "TAPE", "HARM", "RING", "SUB", "GATR", "RECT", "FLNG", "FILT")
STEPS = 16                                       # the amount's steps a drawing: step = round(value x 15 / 127)


def columns(name: str, step: int) -> list[int]:
    """the drawing at STEP as 17 column masks, bit r = row r (0 the top)"""
    g = ICONS[name](step / (STEPS - 1))
    return [sum(1 << r for r in range(N) if g[r][x]) for x in range(N)]
