"""JUNCTION's page icons (RIFT v0.43): 17 x 11 bitmaps after the owner's display studies (2026-12-02), and how each
moves with its knob (the owner: electrical symbols carry a bolder stretch of line that travels through them, as if
charge moved as the knob turns; the rest grow, scatter and gather, or wear away and rebuild). No numpy."""
from __future__ import annotations

W, H = 17, 11
CHARGE, GROW, SCATTER, DEGRADE = 0, 1, 2, 3


class Pic:
    def __init__(self):
        self.px = set()

    def p(self, x, y):
        if 0 <= x < W and 0 <= y < H:
            self.px.add((x, y))
        return self

    def h(self, x0, x1, y):
        for x in range(min(x0, x1), max(x0, x1) + 1):
            self.p(x, y)
        return self

    def v(self, x, y0, y1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            self.p(x, y)
        return self

    def line(self, x0, y0, x1, y1):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.p(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n))
        return self

    def poly(self, *pts):
        for a, b in zip(pts, pts[1:]):
            self.line(*a, *b)
        return self

    def rect(self, x0, y0, x1, y1):
        return self.h(x0, x1, y0).h(x0, x1, y1).v(x0, y0, y1).v(x1, y0, y1)

    def circ(self, cx, cy, r):
        import math
        for i in range(64):
            a = 2 * math.pi * i / 64
            self.p(round(cx + r * math.cos(a)), round(cy + r * math.sin(a)))
        return self

    def rows(self):
        return [sum(1 << (W - 1 - x) for x in range(W) if (x, y) in self.px) for y in range(H)]


def _cap():
    return Pic().h(0, 6, 5).v(7, 1, 9).v(9, 1, 9).h(10, 16, 5)


def _ind():
    q = Pic().h(0, 2, 7).h(14, 16, 7)
    for k in range(4):
        q.poly((3 + 3 * k, 7), (3 + 3 * k, 4), (4 + 3 * k, 3), (5 + 3 * k, 4), (5 + 3 * k, 7))
    return q


def _res():
    return Pic().h(0, 2, 5).poly((2, 5), (4, 2), (6, 8), (8, 2), (10, 8), (12, 2), (14, 5)).h(14, 16, 5)


def _diod():
    return Pic().h(0, 4, 5).poly((5, 1), (5, 9), (11, 5), (5, 1)).v(11, 1, 9).h(12, 16, 5)


def _aval():                                   # breakdown: two crossing discharges
    return Pic().line(2, 1, 14, 9).line(2, 9, 14, 1).rect(1, 0, 3, 2).rect(13, 0, 15, 2).rect(1, 8, 3, 10).rect(13, 8, 15, 10)


def _coup():
    return Pic().circ(6, 5, 4).circ(10, 5, 4).h(0, 1, 5).h(15, 16, 5)


def _hyst():
    return Pic().poly((1, 9), (6, 9), (6, 2), (14, 2)).poly((3, 9), (10, 9), (10, 2)).p(12, 1)


def _leak():
    return Pic().rect(3, 0, 13, 5).v(8, 6, 7).p(6, 9).p(8, 10).p(10, 9)


def _probe():
    return Pic().line(3, 0, 10, 7).h(10, 16, 7).h(2, 14, 10).p(4, 9).p(8, 9).p(12, 9)


def _bias():
    return Pic().v(4, 0, 10).v(12, 0, 10).h(1, 15, 3).h(4, 12, 7).p(14, 1).p(14, 2).p(15, 2)


def _chaos():
    return Pic().poly((0, 6), (2, 2), (3, 8), (5, 1), (7, 10), (9, 3), (10, 8), (12, 0), (14, 9), (16, 4))


def _warp():
    return Pic().poly((0, 9), (3, 9), (6, 7), (8, 4), (10, 2), (13, 1), (16, 1)).p(5, 6).p(11, 3)


def _sat():
    return Pic().poly((0, 10), (4, 8), (7, 4), (10, 2), (16, 2)).line(0, 10, 14, 0)


def _rail():
    return Pic().h(2, 14, 1).h(2, 14, 9).v(8, 1, 4).rect(6, 4, 10, 6).v(8, 6, 9).p(13, 0).p(12, 0)


def _sag():
    return Pic().poly((0, 1), (4, 1), (6, 8), (8, 9), (10, 8), (12, 1), (16, 1))


def _thmp():
    return Pic().poly((0, 9), (3, 9), (5, 3), (7, 1), (9, 3), (11, 9), (16, 9)).h(1, 15, 10)


def _drop():
    return Pic().poly((0, 1), (4, 1), (8, 5), (12, 8), (16, 9)).poly((13, 6), (14, 8), (16, 9))


def _comp():
    return Pic().v(8, 0, 10).h(0, 16, 5).poly((3, 2), (8, 4), (13, 2)).poly((3, 8), (8, 6), (13, 8))


def _body():
    return Pic().circ(8, 6, 4).v(8, 5, 7).h(7, 9, 6).h(3, 13, 0)


def _snap():
    return Pic().poly((0, 9), (4, 9), (4, 1), (8, 1), (8, 9), (16, 9))


def _wood():
    return Pic().poly((0, 3), (3, 1), (6, 3), (9, 1), (12, 3), (16, 1)).poly((0, 7), (3, 5), (6, 7), (9, 5), (12, 7), (16, 5))


def _metl():
    return Pic().h(0, 16, 5).v(3, 2, 8).v(6, 0, 10).v(10, 1, 9).v(13, 3, 7)


def _wire():
    q = Pic()
    for x in range(0, 17, 3):
        q.line(x, 0, x + 2, 10)
        q.line(x + 2, 0, x, 10)
    return q


def _open():
    return Pic().h(2, 14, 1).h(2, 14, 9).v(8, 2, 8).h(5, 11, 5)


def _wosh():
    return Pic().poly((0, 2), (4, 1), (8, 3), (12, 1), (16, 2)).poly((0, 5), (4, 4), (8, 6), (12, 4), (16, 5)).poly((0, 8), (4, 7), (8, 9), (12, 7), (16, 8))


def _chik():
    return Pic().h(0, 6, 9).v(6, 2, 9).h(6, 16, 9).p(9, 4).p(11, 2)


def _diss():                                   # RIFT v0.44: six oscillators, their spacing spread
    q = Pic()
    for x, h in ((1, 7), (4, 9), (6, 5), (10, 8), (13, 6), (15, 10)):
        q.v(x, 10 - h, 10)
    return q.h(0, 16, 10)


def _clmp():
    q = Pic()
    for k, h in enumerate((4, 8, 10, 6, 9, 3, 7)):
        q.v(2 + 2 * k, 10 - h, 10)
    return q


def _rebd():
    return Pic().v(1, 1, 10).v(5, 4, 10).v(9, 6, 10).v(13, 8, 10).h(0, 16, 10)


def _tail():
    return Pic().v(1, 0, 10).poly((1, 0), (4, 6), (8, 8), (16, 9))


def _tin():
    return Pic().h(1, 15, 1).h(1, 15, 3).v(3, 3, 10).v(6, 3, 10).v(10, 3, 10).v(13, 3, 10)


def _shim():
    q = Pic()
    for x in range(0, 17, 2):
        q.v(x, 2 + (x * 7) % 5, 8 - (x * 3) % 4)
    return q


def _span():
    return Pic().v(1, 0, 10).v(15, 0, 10).rect(4, 4, 12, 10).v(8, 4, 10)


def _ring():
    return Pic().circ(8, 5, 5).circ(8, 5, 3).p(8, 5)


def _pad():
    return Pic().poly((0, 10), (2, 4), (4, 2), (12, 2), (14, 4), (16, 10))


def _room():
    return Pic().rect(2, 0, 14, 10).rect(5, 3, 11, 7).p(13, 9)


def _qnty():
    return Pic().rect(4, 1, 12, 10).h(6, 10, 0).rect(6, 4, 10, 8).h(7, 9, 6)


def _pol():
    return Pic().h(1, 5, 3).v(3, 1, 5).v(8, 0, 10).h(11, 15, 7)


def _puls():
    return Pic().poly((0, 9), (4, 9), (4, 2), (12, 2), (12, 9), (16, 9))


def _slew():
    return Pic().poly((0, 9), (5, 9), (11, 2), (16, 2))


def _morph():
    return Pic().rect(1, 1, 15, 9).line(1, 1, 15, 9).line(15, 1, 1, 9)


def _layer():
    q = Pic()
    for y in (1, 4, 7, 10):
        q.poly((2, y), (5, y - 1), (8, y), (11, y - 1), (14, y))
    return q


def _mem():
    return Pic().circ(8, 6, 4).poly((8, 3), (8, 6), (10, 7)).p(6, 0).p(10, 0).h(7, 9, 0)


def _diff():
    return Pic().h(0, 6, 5).poly((6, 5), (10, 1)).poly((6, 5), (10, 9)).h(10, 16, 1).h(10, 16, 9)


def _pnch():
    return Pic().poly((0, 9), (5, 9), (5, 2), (11, 2)).poly((8, 0), (11, 2), (8, 4)).h(6, 16, 9)


def _dec():
    return Pic().v(1, 0, 10).poly((1, 0), (3, 5), (6, 8), (10, 9), (16, 10)).h(1, 16, 10)


GLYPHS = {
    "PNCH": (_pnch, GROW), "DEC": (_dec, DEGRADE),
    "CAP": (_cap, CHARGE), "IND": (_ind, CHARGE), "RES": (_res, CHARGE), "DIOD": (_diod, CHARGE),
    "AVAL": (_aval, SCATTER), "COUP": (_coup, CHARGE), "HYST": (_hyst, CHARGE), "LEAK": (_leak, DEGRADE),
    "PROBE": (_probe, CHARGE), "BIAS": (_bias, CHARGE), "CHAOS": (_chaos, SCATTER), "WARP": (_warp, CHARGE),
    "SAT": (_sat, GROW), "RAIL": (_rail, CHARGE), "SAG": (_sag, CHARGE), "THMP": (_thmp, GROW),
    "DROP": (_drop, CHARGE), "COMP": (_comp, GROW), "BODY": (_body, GROW), "SNAP": (_snap, CHARGE),
    "WOOD": (_wood, DEGRADE), "METL": (_metl, SCATTER), "WIRE": (_wire, SCATTER), "OPEN": (_open, GROW),
    "WOSH": (_wosh, SCATTER), "DISS": (_diss, SCATTER), "CLMP": (_clmp, SCATTER), "REBD": (_rebd, CHARGE),
    "TAIL": (_tail, DEGRADE), "TIN": (_tin, DEGRADE), "SHIM": (_shim, SCATTER), "SPAN": (_span, GROW),
    "RING": (_ring, GROW), "PAD": (_pad, GROW), "ROOM": (_room, GROW), "QNTY": (_qnty, GROW),
    "POL": (_pol, CHARGE), "PULS": (_puls, CHARGE), "SLEW": (_slew, CHARGE), "MORPH": (_morph, SCATTER),
    "LAYER": (_layer, DEGRADE), "MEM": (_mem, DEGRADE), "DIFF": (_diff, CHARGE),
}
NAMES = tuple(GLYPHS)


def table():
    """(rows a glyph (11 ints of 17 bits), its motion) in NAMES' order"""
    return [(GLYPHS[n][0]().rows(), GLYPHS[n][1]) for n in NAMES]


def logo():
    """MACHINE SEL's logo (the owner, 2026-12-02): a transistor, the circle, base, collector and the emitter's
    arrow, no light marks. 32 x 32"""
    import math
    px = set()

    def p(x, y):
        if 0 <= x < 32 and 0 <= y < 32:
            px.add((x, y))

    def line(x0, y0, x1, y1, t=2):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            for dx in range(t):
                for dy in range(t):
                    p(x + dx, y + dy)
    for i in range(240):
        a = 2 * math.pi * i / 240
        for rr in (11.0, 11.7):
            p(round(16 + rr * math.cos(a)), round(16 + rr * math.sin(a)))
    line(2, 16, 11, 16)                        # the base's lead
    line(11, 9, 11, 23, 3)                     # the base
    line(14, 13, 21, 8)                        # the collector, out through the top
    line(21, 8, 21, 1)
    line(14, 19, 17, 21)                       # the emitter, its arrow at the end
    line(21, 25, 21, 30)
    tri = ((23, 27), (14, 23), (20, 18))       # the arrow's head: a filled triangle, its point down and out

    def inside(x, y):
        (x1, y1), (x2, y2), (x3, y3) = tri
        d1 = (x - x2) * (y1 - y2) - (x1 - x2) * (y - y2)
        d2 = (x - x3) * (y2 - y3) - (x2 - x3) * (y - y3)
        d3 = (x - x1) * (y3 - y1) - (x3 - x1) * (y - y1)
        return not ((d1 < 0 or d2 < 0 or d3 < 0) and (d1 > 0 or d2 > 0 or d3 > 0))
    for y in range(18, 28):
        for x in range(14, 24):
            if inside(x, y):
                p(x, y)
    return sorted(px)
