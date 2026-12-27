"""dnfw.rift.packer: a unit's packed text does what the engine's program does. The text itself is run here, instruction by
instruction (packer.execute), beside the program's run mode on a memory of its own: after every block the whole memory must be
the same outside the hot scratch area, which holds garbage before each of the text's blocks (the output, the voice, the tables,
the walk's words). The run mode never meets the deadline: those blocks are held to the unpacked text, on the same clock.
A longer run: python test/test_rift_packer.py NAME FROM TO (panels), PYTHONPATH=src."""
from __future__ import annotations

import dataclasses
import importlib
import json
import pathlib
import random
import re
import sys

import pytest

from dnfw.rift import bench as B
from dnfw.rift import genie as GN
from dnfw.rift import walk as W
from dnfw.rift.fascia import machines as FM
from dnfw.rift.packer import audit, execute, passes, unit, units
from dnfw.rift.packer import text as T
from dnfw.rift.perc.dsl import Mem

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "test"))
FG, FP, QR = (importlib.import_module(m) for m in ("test_rift_fascia_genie", "test_rift_fascia_places", "test_rift_quiet_rest"))
NAMES = list(units.PLANS)
HOT = GN.area_link(1)
LIMIT = importlib.import_module("dnfw.rift.perc.guard").LIMIT


class TextDsp(B.GenieDsp):
    """GenieDsp running a unit's text"""

    def __init__(self, name: str, mc: execute.Machine, seed: int = 9):
        super().__init__(name)
        self.mc, self.rnd, self.fresh = mc, random.Random(seed), 0

    def block(self, frame: B.Frame, slots) -> dict:
        self.frame = frame.w
        self.base[W.BLOCKS] += 1
        for a in (*frame.w, W.BLOCKS):
            self.mem.w.pop(a, None)
        for t in slots:
            self.mem.w[W.T_WORD], self.mem.w[W.FRESH_WORD] = t, self.fresh
            for k in range(GN.HOT_BYTES // 4):
                self.mem.w[HOT + 4 * k] = self.rnd.getrandbits(32)
            self.steps = self.mc.run(self.mem, W.RET_WORD, *([self.rnd.getrandbits(32) for _ in range(n)] for n in (16, 6)))
        return {}


def machine(name: str, text: str, clock=lambda: 0) -> execute.Machine:
    return execute.Machine(text, GN.entry_label(name), clock)


def kept_words(d: B.GenieDsp) -> dict[int, int]:
    """what is left behind, word by word (0 where nothing was written)"""
    walks = (W.T_WORD, W.FRESH_WORD, W.RET_WORD)
    return {a: v for a, v in d.mem.w.items() if not HOT <= a < HOT + GN.HOT_BYTES and a not in walks and a not in d.frame}


def differs(x: B.GenieDsp, y: B.GenieDsp) -> list[int]:
    p, q = kept_words(x), kept_words(y)
    return [a for a in p.keys() | q.keys() if p.get(a, x._read(a)) != q.get(a, y._read(a))]


def play(name: str, seed: int) -> tuple[list[list[int]], dict]:
    """(the panel of each block, {block: (strike, note, velocity, note-off)}): the seed's story. 0: the defaults"""
    r = random.Random(seed)
    n = len(GN.ENGINES[name].machines.CONTROLS)

    def any_panel() -> list[int]:
        return [r.choice((r.randrange(128), r.randrange(128), 0, 64, 127)) for _ in range(n)]
    first = B.panel(name) if seed == 0 else any_panel()
    if 0 < seed <= 2 * n:                          # (each knob at both ends, the others at their defaults)
        first = B.panel(name)
        first[(seed - 1) // 2] = 127 * (seed % 2)
    panels = [first] * 10
    if seed % 3 == 1:                              # knobs that move under the note
        other = any_panel()
        panels = [[a if r.random() < 0.7 else b for a, b in zip(first, other)] for _ in range(10)]
    note = float(r.randrange(20, 100))
    story = {1: (True, note, r.choice((127, 90, 30)), False), 6: (False, note, 100, True)}
    if seed % 2:
        story[4] = (True, note + r.choice((0, 7, -12)), 110, False)
    return panels, story


def frames(name: str, seed: int, slots: tuple[int, ...]):
    panels, story = play(name, seed)
    note = story[1][1]
    for b, kn in enumerate(panels):
        trig, note, vel, off = story.get(b, (False, note, 100, False))
        f = B.Frame()
        for t in slots:
            f.slot(t, GN.ENGINES[name].program.TYPE, B.rides(name), B.words(name, kn), note + t, trig, vel)
        if off:
            f.half(GN.OFF_WORD - B.FP_.FRAME, sum(1 << t for t in slots))
        yield b, f


def first_fault(name: str, x, y, seed: int, slots: tuple[int, ...] = (0,)) -> str:
    """'' when X and Y leave the same words behind in every block of the seed's story"""
    for b, f in frames(name, seed, slots):
        x.block(f, slots)
        y.block(f, slots)
        bad = differs(x, y)
        if bad:
            return f"{name}, panel {seed}, block {b}: {len(bad)} words differ, the first at {min(bad):#x}"
    return ""


@pytest.mark.parametrize("name", list(GN.ENGINES))
def test_every_units_text_is_read_and_written_back(name):
    text = GN.emit(name).text

    def bare(s: str) -> list[str]:
        s = re.sub(r"\bF(\d+)(?= = (?:DM|-?0x))|(?<=\) = )F(\d+)", lambda m: f"R{m[1] or m[2]}", s)   # (a move's register: one)
        return [ln.split("//")[0].rstrip() for ln in s.splitlines() if ln.split("//")[0].strip()]
    assert bare(T.write(*T.parse(text), GN.ENGINES[name].near_jumps)) == bare(text)


@pytest.mark.parametrize("name", NAMES)
def test_the_kept_text_is_of_this_program(name):
    """else every build packs it again, minutes each: python -m dnfw.rift.packer.units"""
    assert units.kept(name).read_text(encoding="utf-8").startswith(f"// key {units.key(name, GN.emit(name).text)}\n")


def test_the_packer_makes_the_kept_text():
    u = GN.emit("CONTOUR")
    made = unit.pack(u.text, u.entry, units.windows("CONTOUR"), GN.ENGINES["CONTOUR"].near_jumps, units.PLANS["CONTOUR"])
    assert made == GN.unit("CONTOUR").text


@pytest.mark.parametrize("name", NAMES)
def test_at_other_places_it_is_the_same_unit(name):
    places = {0: 0x20140000, 1: 0x31A940, 2: 0x86000000}
    u = GN.emit(name)
    assert GN.moved(u.text, u.areas, places) == GN.emit(name, places).text


@pytest.mark.parametrize("name, seeds", [("CONTOUR", range(0, 90, 2)), ("FASCIA", (0, 1, 2, 70, 71, 72, 73, 74))])
def test_word_for_word(name, seeds):
    mc = machine(name, GN.unit(name).text)
    for s in seeds:
        assert not first_fault(name, TextDsp(name, mc), B.GenieDsp(name), s, (0, 3) if s % 5 == 0 else (0,))


@pytest.mark.parametrize("name", NAMES)
def test_it_costs_less_in_every_block(name):
    new, old = (machine(name, u.text) for u in (GN.unit(name), GN.emit(name)))
    for s in (0, 71, 73, 74):
        x, y = TextDsp(name, new), TextDsp(name, old)
        for b, f in frames(name, s, (0,)):
            x.block(f, (0,))
            y.block(f, (0,))
            assert x.steps <= y.steps, (s, b)
            assert b == 0 or x.steps < 0.86 * y.steps, (s, b, x.steps, y.steps)


@pytest.mark.parametrize("at", (1, 2, 3, 4, 5, 7, 9, 12, 20))
def test_fascias_deadline_stops_it_where_it_did(at):
    name, clocks = "FASCIA", (Clock(at), Clock(at))
    x, y = (TextDsp(name, machine(name, u.text, c)) for u, c in zip((GN.unit(name), GN.emit(name)), clocks))
    dead, met = x.L.state + 4 * GN.ENGINES[name].program.VOICE["dead"], False
    for b, f in frames(name, 70 + at, (0,)):
        for c in clocks:
            c.n = 0 if b in (2, 5) else -(1 << 30)
        x.block(f, (0,))
        y.block(f, (0,))
        assert clocks[0].n == clocks[1].n, "it looks at the clock as often"
        assert not differs(x, y), b
        met = met or bool(x.mem.w.get(dead))
    assert met or at == 1, "the deadline was never met"   # (read 1 comes before its modes)


@pytest.mark.parametrize("name", NAMES)
def test_the_memory_is_as_the_packer_takes_it(name):
    u = GN.emit(name)
    mc, faults = audit.machine(u.text, u.entry, units.windows(name))
    for s in (0, 3, 71, 73):
        d = TextDsp(name, mc)
        for _b, f in frames(name, s, (0, 3)):
            d.block(f, (0, 3))
        assert not faults, faults[:3]


def test_the_audit_sees_a_wrong_window():
    u, w = GN.emit("CONTOUR"), units.windows("CONTOUR")
    lo = w.spans[0][0]                             # (its one array taken for named words)
    mc, faults = audit.machine(u.text, u.entry, dataclasses.replace(w, words=(*w.words, (lo, lo + 64)), spans=w.spans[1:]))
    d = TextDsp("CONTOUR", mc)
    for _b, f in frames("CONTOUR", 0, (0,)):
        d.block(f, (0,))
    assert faults


def test_a_wrong_instruction_is_seen():
    """one float subtraction after another of those the stories play, its first operand taken twice"""
    name, seeds = "CONTOUR", (0, 71, 73, 74)
    head, items = T.parse(GN.unit(name).text)
    good = execute.Machine(items, GN.entry_label(name))
    assert not any(first_fault(name, TextDsp(name, good), B.GenieDsp(name), s) for s in seeds)
    played = {id(ln) for b in good.visits for ln in good.code[b]}
    at = [(i, j) for i, it in enumerate(items) if id(it) in played for j, o in enumerate(it) if o.op == "fsub"]
    seen = []
    for i, j in at[::len(at) // 12]:
        wrong = [o._replace(s=(o.s[0], o.s[0])) if n == j else o for n, o in enumerate(items[i])]
        text = T.write(head, [*items[:i], wrong, *items[i + 1:]], False)
        seen.append(any(first_fault(name, TextDsp(name, machine(name, text)), B.GenieDsp(name), s) for s in seeds))
    assert len(seen) >= 12 and 3 * sum(seen) >= 2 * len(seen), seen   # (some only feed what a knob at 0 mutes)


GIVEN = """.SECTION/PM seg_pmco;
.GLOBAL given.;
given.:
      R0 = DM(I3, M6);
      R1 = DM(I3, M6);
      F2 = F0 + F1;
      DM(0, I3) = R2;
      I4 = R5;
      R6 = DM(0, I4);
      DM(1, I3) = R6;
      R12 = DM(0x3f000000);
      I12 = R12;
      JUMP (M14, I12);
"""


def given(**kw) -> tuple[dict[int, int], list[int]]:
    """GIVEN packed with its registers named so, and run: (the memory, I0..I5 as it leaves). It is entered with I3 = 0x1000 and
    R5 = 0x2000, garbage in every other register"""
    rg = passes.F.Regions(((HOT, HOT + 0x400),), (), ((0x3F000000, 0x3F000004),), **kw)
    mem, r = Mem(lambda a: 0), random.Random(3)
    mem.w.update({0x1000: 0x3F800000, 0x1004: 0x40000000, 0x2000: 77})
    index = [r.getrandbits(32) for _ in range(6)]
    regs = [r.getrandbits(32) for _ in range(16)]
    index[3], regs[5] = 0x1000, 0x2000
    mc = execute.Machine(unit.pack(GIVEN, "given", rg, False, unit.Plan(tries=8, hot_tries=8)), "given")
    mc.run(mem, 0x3F000000, regs, index)
    return mem.w, mc.registers[1][:6]


def test_the_pointers_a_unit_is_given_stay_in_their_registers():
    """(2026-12-25, a unit that is no RIFT genie's: its voice's pointer comes in I3, and the packed text used I0) by default; and one
    its caller reads after it"""
    done = {0x1008: 0x40400000, 0x100C: 77}
    mem, _ = given()
    assert {a: mem.get(a) for a in done} == done
    mem, index = given(leaves=frozenset({("I", 3)}))
    assert {a: mem.get(a) for a in done} == done and index[3] == 0x1008
    mem, _ = given(takes=frozenset())              # (told that none is handed in: free to use another)
    assert {a: mem.get(a) for a in done} != done


def test_the_named_words_register_cannot_be_handed_in():
    text = GIVEN.replace("I3", "I1")
    rg = passes.F.Regions(((HOT, HOT + 0x400),), (), ((0x3F000000, 0x3F000004),))
    with pytest.raises(ValueError, match="I1"):
        unit.pack(text, "given", rg, False, unit.Plan(tries=8, hot_tries=8))


def test_a_wrong_alias_rule_is_seen(monkeypatch):
    """the packer told that no two moves ever meet: the comparison finds what it makes of CONTOUR"""
    monkeypatch.setattr(passes.F.Analysis, "alias", lambda self, a, b: False)
    u = GN.emit("CONTOUR")
    text = unit.pack(u.text, u.entry, units.windows("CONTOUR"), False, unit.Plan(tries=8, hot_tries=8))
    assert any(first_fault("CONTOUR", TextDsp("CONTOUR", machine("CONTOUR", text)), B.GenieDsp("CONTOUR"), s) for s in (0, 71, 73))


class Clock:
    """EMUCLK for a unit: the block's time is over at read number AT"""

    def __init__(self, at: int):
        self.at, self.n = at, 0

    def __call__(self) -> int:
        self.n += 1
        return 0 if self.n < self.at else 1_000_000


ODD = (0, 1, 0x3F800000, 0xBF800000, 0x7F800000, 0x44000000, 0x46000000, 0x33000000, 0x80000000)   # (0, 1, 1.0, -1.0, inf, 512 ...)


def ended(y: B.GenieDsp, r: random.Random) -> None:
    """FASCIA's exciters and click done and its modes nearly still: what its idle rule asks of a voice"""
    P, at = GN.ENGINES["FASCIA"].program, y.L.state
    put = {P.VOICE["EA"] + P.EXC["done"]: 1, P.VOICE["EB"] + P.EXC["done"]: 1, P.VOICE["clk"]: r.randrange(2),
           P.VOICE["CK"] + P.CLK["k"]: 90, P.VOICE["CK"] + P.CLK["len"]: 60}
    for body in ("A", "B") if r.random() < 0.7 else ("A",):
        put.update({P.VOICE[body] + P.BODY_MODES + k * P.MODE.n + P.MODE[f]: 0 for k in range(P.NMAX) for f in ("y", "d")})
    y.mem.w.update((at + 4 * k, v) for k, v in put.items())


def pair(name: str) -> tuple[execute.Machine, execute.Machine, tuple[Clock, Clock]]:
    """the kept text and the unpacked one, each with its clock"""
    c = Clock(1), Clock(1)
    return machine(name, GN.unit(name).text, c[0]), machine(name, GN.emit(name).text, c[1]), c


def stirred(name: str, new, old, clocks, seed: int) -> str:
    """a sounding voice with some of its words changed to odd values, the walk's fresh word, a loud track before it, the
    clock past the limit at any reading, no time left for it at all: the kept text against the unpacked one. '' when the same words are left. (A change the unpacked text itself does not survive is dropped.)"""
    r = random.Random(seed)
    x, y = TextDsp(name, new, 1), TextDsp(name, old, 2)
    for b, f in frames(name, 1000 + seed, (0,)):
        if b and r.random() < 0.6:
            mine = sorted(a for a in y.mem.w if x.L.state <= a < x.L.state + GN.ENGINES[name].stride)
            for a in r.sample(mine, min(len(mine), r.choice((1, 2, 6)))):
                y.mem.w[a] = r.choice(ODD)
        for k in range(32) if r.random() < 0.3 else ():
            y.mem.w[B.BUF0 + 4 * k] = r.choice((0, 0x3F000000, 0xBE000000))
        x.fresh = y.fresh = int(r.random() < 0.15)
        if name == "FASCIA" and b and r.random() < 0.25:
            ended(y, r)
        if name == "FASCIA" and b and r.random() < 0.2:
            y.mem.w[y.L.state + 4 * GN.ENGINES[name].program.VOICE["fading"]] = 1
        x.base[LIMIT] = y.base[LIMIT] = 0 if r.random() < 0.08 else 401_040
        late = 1 - r.randrange(80) if r.random() < 0.25 else -(1 << 30)
        x.mem.w = dict(y.mem.w)
        clocks[0].n = clocks[1].n = late
        try:
            y.block(f, (0,))
        except (AssertionError, OverflowError, ValueError, KeyError, IndexError):
            return ""
        x.block(f, (0,))
        bad = differs(x, y)
        if bad:
            return f"{name}, stirred {seed}, block {b}: {len(bad)} words differ, the first at {min(bad):#x}"
    return ""


@pytest.mark.parametrize("name", NAMES)
def test_the_code_is_no_larger_than_it_was(name):
    """(units.MOST: a larger FASCIA sends its voices' state to DDR)"""
    spec = json.loads((ROOT / "csrc" / "waverider" / "sharc" / f"u_{name.lower()}.json").read_text(encoding="utf-8"))
    assert len(spec["object_parcels_be"]) // 2 <= units.MOST[name]


@pytest.mark.parametrize("name", NAMES)
def test_a_stirred_voice(name):
    assert not [f for s in range(12) if (f := stirred(name, *pair(name), s))]


@pytest.fixture
def mirrored(monkeypatch):
    """each block the run mode plays is played by the kept text too, from the same words, and must leave the same"""
    mcs = {n: machine(n, GN.unit(n).text) for n in NAMES}
    rnd, was, count = random.Random(5), B.GenieDsp.block, [0]

    def block(self, frame, slots):
        if not self.genie or self.name not in mcs or getattr(self, "aside", False):
            return was(self, frame, slots)
        d = TextDsp(self.name, mcs[self.name], rnd.getrandbits(30))
        d.base = dict(self.base)
        d.mem.w.update((a, v) for a, v in self.mem.w.items() if not HOT <= a < HOT + GN.HOT_BYTES)
        d.block(frame, slots)
        out = was(self, frame, slots)
        hot = range(HOT, HOT + GN.HOT_BYTES)
        own = [a for a in differs(d, self) if a not in hot and not FP.OWN <= a < FP.OWN + 0x10000]
        assert not own, f"{self.name}: {len(own)} words differ, the first at {min(own):#x}"
        count[0] += 1
        return out
    monkeypatch.setattr(B.GenieDsp, "block", block)
    yield mcs
    assert count[0], "no block was compared"


DIRECTED = [(FG.test_the_idle_rule_rests_the_voice, ()), (FG.test_a_runaway_loop_is_bounded_and_faded_at_its_note_off, ()),
            (FP.test_a_fault_a_bound_and_a_release, ()), (FP.test_the_idle_rule, ()),
            *((FP.test_every_pair_of_exciters, (k % len(FM.CHOICES["TYPA"]), k)) for k in range(len(FM.CHOICES["TYPB"]))),
            *((FP.test_every_body_route_and_click, (w, k)) for w in ("BODA", "BODB", "XMOD", "CTYP") for k in range(len(FM.CHOICES[w]))),
            *((FP.test_every_stage_off_on_moved_off, (s, o, not o)) for s in FP.ON for o in (False, True))]


@pytest.mark.parametrize("case", range(len(DIRECTED)))
def test_fascias_directed_cases_on_its_text(mirrored, case):
    f, args = DIRECTED[case]
    f(*args)


@pytest.mark.parametrize("name,off", [(n, o) for n in NAMES for o in (2, 4)])
def test_the_quiet_rest_on_its_text(mirrored, name, off):
    QR.test_a_released_voice_rests_under_a_closed_amp(name, off)


def main(name: str, lo: int, hi: int) -> int:
    new, old = (machine(name, u.text) for u in (GN.unit(name), GN.emit(name)))
    stir = pair(name)
    for s in range(lo, hi):
        slots = (0, 3) if s % 5 == 0 else (0,)
        x, y = TextDsp(name, new), TextDsp(name, old)
        fault = first_fault(name, x, B.GenieDsp(name), s, slots) or first_fault(name, TextDsp(name, new, 1), y, s, slots) or \
            stirred(name, *stir, s)
        if fault:
            print("FAULT", fault, flush=True)
            return 1
    print(f"{name} {lo}..{hi}: word for word; "
          f"blocks of the text played {len(new.visits.keys() | stir[0].visits)} of {len(new.code)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])))
