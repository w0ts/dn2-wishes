"""FASCIA's arrays share six places and its late words lie on the modes' coefficients (dnfw.rift.genie FASCIA_PLACES, FASCIA_LATE).
Here each name has a place of its own, and beside it the shared places are followed word by word: a write by one name ends the
life of the word's last owner, and a read must find the last write in this block of its OWN name, else it would read another's
value (or one of an earlier voice). Played: every choice, every stage off, on, moved and off again, the strike, the fade, a
note-off, a faulty voice, and the deadline's early exit at every mode it can come at. The last test holds the lines of the program
that touch a shared place to the lines played, so no path is left out."""
from __future__ import annotations

import sys

import numpy as np
import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift.fascia import machines as FM
from dnfw.rift.fascia import program as P

NAME = "FASCIA"
OWN = 0xB0000000                                  # each name's own place here
POISON = 0x7FBADBAD                               # a NaN: in a sum it would be in the block's output
HELPERS = {"J", "fill", "peak_of", "c", "ci", "a", "__getitem__"}


def ahead() -> bool:
    """is this read fascia_fast's loop over the modes?"""
    f = sys._getframe(2)
    while f and f.f_code.co_name in ("get", "par"):
        f = f.f_back
    return f.f_code.co_name == "mode" and f.f_code.co_filename.endswith("fascia_fast.py")


def opt(name: str, k: int) -> int:
    return (128 * k + 64) // len(FM.CHOICES[name])


class Seen(dict):
    """a layout's words, and which lines of the program ask for them"""
    def __init__(self, words: dict, sites: set, names):
        super().__init__(words)
        self.sites, self.names = sites, frozenset(names)

    def __getitem__(self, k):
        if k in self.names:
            f = sys._getframe(1)
            while f.f_code.co_name in HELPERS:
                f = f.f_back
            self.sites.add((k, f.f_code.co_filename.rsplit("/", 1)[-1], f.f_lineno))
        return super().__getitem__(k)


def own_places(sites: set):
    """(the layout with a place for each name, {own address: shared address})"""
    L, at, shared = GN.layout(NAME), OWN, {}
    U = GN.layout(NAME)
    U.arrays = OWN
    places = {}
    for a in P.ARRAYS:
        if at == OWN + 4 * P.WIN:                 # (a jloop steps I4 with a load nobody uses: from arrays + 4 (WIN + j) on)
            at += 4 * (P.BLOCK + 1)
        places[a] = at
        shared.update({at + 4 * j: L.A[a] + 4 * j for j in range(P.BLOCK)})
        at += 4 * P.BLOCK if at < OWN + 4 * P.WIN else 4 * (P.BLOCK + 1)
    U.A = Seen(places, sites, P.ARRAYS)
    U.T = at
    shared.update({at + 4 * k: L.T + 4 * k for k in range(P.NMAX * P.TW)})
    at += 4 * P.NMAX * P.TW
    words = dict(L.C)
    for w in GN.FASCIA_LATE:
        words[w] = at
        shared[at] = L.C[w]
        at += 4
    U.C = Seen(words, sites, GN.FASCIA_LATE)
    bases = {"JBASE": U.arrays + 4 * P.WIN, "TBASE": U.T}
    U.pool = {words[f"k{i}"]: bases.get(k, k) & 0xFFFFFFFF for i, k in enumerate(P.POOL)}
    return U, shared


class Bench:
    def __init__(self, sites: set | None = None):
        self.g = B.GenieDsp(NAME)
        self.L = self.g.L
        self.g.L, self.shared = own_places(set() if sites is None else sites)
        self.owner: dict[int, int] = {}
        self.bad: list[str] = []
        self.dead_at = self.dead_reads = 0        # the deadline met at this read of the voice's `dead` word
        self.dead = self.L.state + 4 * P.VOICE["dead"]
        self.faulty = False                       # (a test put a NaN or an infinity into the voice)
        m = self.g.mem
        self._get, self._put = m.get, m.put
        m.get, m.put = self.get, self.put

    def modes(self) -> int:
        """body A's"""
        return min(max(self._get(self.L.state + 4 * (P.VOICE["A"] + P.BODY["n"])), 1), P.NMAX)

    def name_of(self, a: int) -> str:
        U = self.g.L
        if U.T <= a < U.T + 4 * P.NMAX * P.TW:
            return f"T[{(a - U.T) // 4}]"
        return next((f"{n}[{(a - x) // 4}]" for n, x in U.A.items() if x <= a < x + 4 * P.BLOCK), None) or \
            next(n for n, x in U.C.items() if x == a)

    def get(self, a: int, *k):
        at = self.shared.get(a)
        if at is not None and self.owner.get(at) != a:
            if a == self.g.L.T + 4 * P.TW * self.modes() and ahead():
                return POISON                     # (fascia_fast _modes reads the next mode's m ahead: past the last one, unused)
            last = self.owner.get(at)
            self.bad.append(f"{self.name_of(a)} read after {self.name_of(last) if last else 'nothing'} was written there")
        if a == self.dead and self.dead_at:
            self.dead_reads += 1
            if self.dead_reads == self.dead_at:
                self._put(a, 1)
        return self._get(a, *k)

    def put(self, a: int, v: int, *k):
        at = self.shared.get(a)
        if at is not None:
            self.owner[at] = a
        return self._put(a, v, *k)

    def block(self, kn, trig=False, off=False, note=48.0):
        self.owner.clear()                        # another voice ran in between: nothing lives from block to block
        self.dead_reads = 0
        f = B.Frame()
        f.slot(0, P.TYPE, B.rides(NAME), B.words(NAME, kn), note, trig, 127)
        if off:
            f.w[P.OFF_WORD] = f.w.get(P.OFF_WORD, 0) | 1
        out = self.g.block(f, [0])[0]
        assert not self.bad, self.bad[:5]
        assert self.faulty or np.isfinite(out).all()
        return out

    def play(self, panels, at=(0,), offs=()):
        return [self.block(kn, b in at, b in offs) for b, kn in enumerate(panels)]


def test_the_shared_layout_is_the_one_played():
    L = GN.layout(NAME)
    U, shared = own_places(set())
    assert len(shared) == 32 * len(P.ARRAYS) + P.NMAX * P.TW + len(GN.FASCIA_LATE)
    assert {shared[a] for a in shared} <= set(range(L.arrays, L.rets, 4)) and all(L.A[a] == shared[U.A[a]] for a in P.ARRAYS)


@pytest.mark.parametrize("b", range(len(FM.CHOICES["TYPB"])))
@pytest.mark.parametrize("a", range(len(FM.CHOICES["TYPA"])))
def test_every_pair_of_exciters(a, b):
    """a note, then another while it sounds (the fade, then the strike); with the window of ATK on every other pair"""
    kn = B.panel(NAME, TYPA=opt("TYPA", a), TYPB=opt("TYPB", b), MIX=64, DEC=90, ATK=40 * ((a + b) % 2), BUZZ=60 * (a % 2),
                 WATR=90, RING=80, BODB=opt("BODB", 1 + b % 3), CLIK=100, CTYP=opt("CTYP", (a + b) % len(FM.CHOICES["CTYP"])))
    Bench().play([kn] * 5, at=(0, 2))


@pytest.mark.parametrize("which,k", [(w, k) for w in ("BODA", "BODB", "XMOD", "CTYP") for k in range(len(FM.CHOICES[w]))])
def test_every_body_route_and_click(which, k):
    other = {"BODB": opt("BODB", 2)} if which != "BODB" else {}
    kn = B.panel(NAME, **{**other, which: opt(which, k)}, COUP=90, FDBK=40, BUZZ=70 * (k % 2), CLIK=110, MORPH=80, MIX=64)
    Bench().play([kn, kn, B.panel(NAME, **{**other, which: opt(which, k)}, COUP=30, MORPH=20, TUNE=90), kn], at=(0,))


ON = {"RING": 90, "SHIFT": 100, "FORM": 70, "WATR": 100, "FOLD": 90, "CHAR": 90, "LPG": 90}


@pytest.mark.parametrize("stage", list(ON))
@pytest.mark.parametrize("others", (False, True))
@pytest.mark.parametrize("second", (False, True))
def test_every_stage_off_on_moved_off(stage, others, second):
    """each stage fades in, moves, and fades out again, alone and among the other six, with and without body B"""
    base = {**({k: v for k, v in ON.items() if k != stage} if others else {s: 64 if s == "SHIFT" else 0 for s in ON}),
            "BODB": opt("BODB", 2 if second else 0)}
    off = B.panel(NAME, **{**base, stage: 64 if stage == "SHIFT" else 0})
    on, moved = B.panel(NAME, **{**base, stage: ON[stage]}), B.panel(NAME, **{**base, stage: ON[stage] - 25})
    Bench().play([off, on, on, moved, off, off])
    Bench().play([on, moved, off, on])


@pytest.mark.parametrize("driven", (False, True))
def test_the_deadline_at_every_mode(driven):
    """`dead` set at each of the points the modes' loops ask for it (the SHARC asks the clock at every fourth mode)"""
    kn = B.panel(NAME, TYPA=opt("TYPA", FM.CHOICES["TYPA"].index("BOW" if driven else "STRIKE")), BODB=opt("BODB", 2),
                 **ON, BUZZ=60, MIX=64, CLIK=90, FDBK=40, COUP=60, MORPH=70)
    g = Bench()
    g.play([kn] * 2)
    g.dead_at = 1 << 30
    g.block(kn)
    n, start = g.dead_reads, dict(g.g.mem.w)
    assert n > (60 if driven else 90)
    for at in range(1, n + 1, 3):
        g.g.mem.w.clear()
        g.g.mem.w.update(start)
        g.dead_at = at
        out = g.block(kn)
        assert g._get(g.dead) == 1 and abs(out[-1]) < 1e-6, (at, out[-1])     # faded to nothing in this block
        g.dead_at = 0
        g.block(kn)
        assert g._get(g.L.state + 4 * P.VOICE["on"]) == 1                       # and it plays on in the next


def test_a_fault_a_bound_and_a_release():
    kn = B.panel(NAME, BODB=opt("BODB", 2), **ON)
    y = 4 * (P.VOICE["A"] + P.BODY_MODES + P.MODE["y"])
    for bits in (0x7F800000, 0x44000000, 0x46000000):      # infinity; 512; 8,192
        g = Bench()
        g.play([kn] * 2)
        g._put(g.L.state + y, bits)
        g.faulty = True
        g.block(kn)
        g.block(kn, off=True)
        g.block(kn)
    g = Bench()                                            # a bounded voice released: its fade
    g.play([kn] * 2)
    g._put(g.L.state + 4 * P.VOICE["sat"], 1)
    g.block(kn, off=True)
    g.block(kn)


def test_the_idle_rule():
    kn = B.panel(NAME, BODA=0, BODB=opt("BODB", 1), DAMP=127, MATL=0, HARD=127, MIX=0, DEC=0, LPG=0)
    g = Bench()
    g.play([kn] * 140)
    assert g._get(g.L.state + 4 * P.VOICE["on"]) == 0


def test_a_wrong_sharing_is_caught(monkeypatch):
    """Z and BZ in one place: the pair 110 random panels called free (WATR fades in only when its knob moves mid-note)"""
    monkeypatch.setattr(GN, "FASCIA_PLACES", (("OA", "P0"), ("OB", "P1", "E"), ("X", "XB", "W"), ("Y", "D0"), ("BZ", "Z"), ("RJ", "D1")))
    off, on = B.panel(NAME, WATR=0), B.panel(NAME, WATR=90)
    with pytest.raises(AssertionError, match=r"Z\[0\] read after BZ\[0\]"):
        Bench().play([off, off, on, on])


def test_every_line_that_touches_a_shared_place_is_played(monkeypatch):
    """the emitted program visits every branch; each of its lines that names a shared array or late word is played here"""
    played: set[tuple[str, str, int]] = set()
    driven = {"TYPA": opt("TYPA", FM.CHOICES["TYPA"].index("BOW")), "TYPB": opt("TYPB", FM.CHOICES["TYPB"].index("BLOW")), "MIX": 64, "DEC": 90}
    for kw in ({"CTYP": opt("CTYP", k), "CLIK": 100, "BUZZ": 70 * (k % 2), "BODB": opt("BODB", k), "XMOD": opt("XMOD", k % 4), "COUP": 80,
                "FDBK": 40, "ATK": 40 * (k % 2), "MIX": 64, "MORPH": 70 * (k > 1), **(driven if k > 2 else {})} for k in range(5)):
        low, high = B.panel(NAME, **{**kw, **ON}), B.panel(NAME, **{**kw, **{s: v - 25 for s, v in ON.items()}, "MORPH": 20})
        g = Bench(played)
        g.play([B.panel(NAME, **kw), low, high, low, B.panel(NAME, **kw), low], at=(0, 5))
        g.dead_at = 20
        g.block(low)
        g.dead_at = 0
        g._put(g.L.state + 4 * P.VOICE["sat"], 1)
        g.block(low, off=True)
        g._put(g.L.state + 4 * (P.VOICE["A"] + P.BODY_MODES + P.MODE["y"]), 0x7F800000)
        g.faulty = True
        g.block(low)
    blown = B.panel(NAME, TYPA=opt("TYPA", FM.CHOICES["TYPA"].index("BLOW")), TYPB=opt("TYPB", FM.CHOICES["TYPB"].index("BOW")), MIX=64, DEC=90)
    Bench(played).play([blown] * 4)
    Bench(played).play([B.panel(NAME, FORM=v) for v in (4, 12, 4)])       # (FORM's wet part moves under 16 only)
    g = Bench(played)                                      # the idle rule; a fault in a block the deadline met
    g.play([B.panel(NAME, BODA=0, DAMP=127, MATL=0, HARD=127, MIX=0, DEC=0, LPG=0)] * 60)
    g = Bench(played)
    g.play([blown] * 2)
    g._put(g.L.state + 4 * (P.VOICE["A"] + P.BODY_MODES + P.MODE["y"]), 0x7F800000)
    g.faulty = True
    g.dead_at = 1
    g.block(blown)
    sites: set[tuple[str, str, int]] = set()
    shared = GN.layout(NAME)
    shared.A, shared.C = Seen(shared.A, sites, P.ARRAYS), Seen(shared.C, sites, GN.FASCIA_LATE)
    monkeypatch.setattr(GN, "layout", lambda name, places=None: shared)
    GN.unit(NAME)
    assert len(sites) > 60 and not sites - played, sorted(sites - played)
