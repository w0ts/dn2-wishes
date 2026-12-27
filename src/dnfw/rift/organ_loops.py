# SPDX-License-Identifier: AGPL-3.0-or-later
"""ORGAN's sample loops as arithmetic (dnfw.rift.modulo Spec), for organ_fast.py. DN2-Rift works a sample through every stage, each value in
a word of memory; here each stage runs over the whole block, a loop of its own: what a stage keeps (a filter's memory, a phase, its own noise)
no other one reads. The operations of a value and their order are RIFT's. Their schedules, found by scripts/rift_schedule.py: organ_plan.py."""
from __future__ import annotations

from collections.abc import Callable

from .organ.program import VOICE
from .modulo import Spec
from .strata_loops import SINE, recip, sine

COUNT = 15                                     # the register that holds a hardware loop's count
BLOCK = 32
WINDOW = 32
RECORD = ("y", "x")                            # a sample's two words: the sum, what is added to it after the level


def drawn(s: Spec, state: str) -> int:
    """the next number of the noise STATE, -1..1 (xorshift32)"""
    v = s.cell(state)
    for n in (13, -17, 5):
        v = s.op("xor", v, s.shift(v, n))
    s.store(state, v)
    return s.op("fby", v, s.cell("m31"))


def turned(s: Spec, phase: str, step: str) -> int:
    """PHASE (0 or more), and it moved on by STEP less its whole part"""
    x = s.cell(phase)
    up = s.add(x, s.cell(step))
    s.store(phase, s.sub(up, s.whole(up)))
    return x


def svf(s: Spec, x: int, ics: tuple[str, str], a: tuple[str, str, str]) -> int:
    """the band-pass of a state-variable filter on X"""
    ic1, ic2 = (s.cell(n) for n in ics)
    a1, a2, a3 = (s.cell(n) for n in a)
    v3 = s.sub(x, ic2)
    v1 = s.add(s.mul(a1, ic1), s.mul(a2, v3))
    v2 = s.add(s.add(ic2, s.mul(a2, ic1)), s.mul(a3, v3))
    s.store(ics[0], s.sub(s.mul(s.cell("two"), v1), ic1))
    s.store(ics[1], s.sub(s.mul(s.cell("two"), v2), ic2))
    return v1


def pipe(name: str, second: bool) -> Spec:
    """a rank or a mixture pipe: its table read between two samples, times its level, added. SECOND: another table's part, WT of it (the
    next one of the stop, or MCHR's). No access of a pass's constants goes through an index register: the tables' reads have both"""
    s = Spec(name, ("inc", "top", "four", "base", "lv", *(("wt", "other") if second else ())), same=("ph",), step="y", spare=(COUNT,))
    c = s.cell
    ph = s.op("wrap", s.add(c("ph"), c("inc")), c("top"))
    s.store("ph", ph)
    whole = s.op("int", ph)
    fr = s.sub(ph, s.op("flt", whole))
    at = s.op("imul", whole, c("four"))

    def read(i: int, table: str) -> int:
        p = s.pointer(i, s.op("iadd", c(table), at))
        a = s.at(p, 0)
        return s.add(a, s.mul(s.sub(s.at(p, 1), a), fr))
    a = read(2, "base")
    if second:
        a = s.add(a, s.mul(s.sub(read(3, "other"), a), c("wt")))
    s.store("y", s.add(c("y"), s.mul(a, c("lv"))))
    return s


def hiss() -> Spec:
    """the pipes' noise: x"""
    s = Spec("hiss", ("m31",), same=("ns",), step="x", spare=(COUNT,))
    s.store("x", drawn(s, "ns"))
    return s


def breath() -> Spec:
    """x, the noise -> the air"""
    s = Spec("breath", ("k08", "airk", "ka"), same=("air",), step="x", spare=(COUNT,))
    c = s.cell
    air = s.add(c("air"), s.mul(s.sub(c("x"), c("air")), c("k08")))
    s.store("air", air)
    s.store("breeze", s.mul(s.mul(air, c("airk")), c("ka")))
    return s


def chiff() -> Spec:
    """x, the noise -> the chiff's band of it, and the air: x"""
    s = Spec("chiff", ("two", "a1", "a2", "a3", "chk", "half", "fall", "low"), same=("ic1", "ic2", "chiff"), step="x", spare=(COUNT,))
    c = s.cell
    band = svf(s, c("x"), ("ic1", "ic2"), ("a1", "a2", "a3"))
    s.store("x", s.add(s.mul(s.mul(s.mul(band, c("chk")), c("chiff")), c("half")), c("breeze")))
    s.store("chiff", s.op("floor", s.mul(c("chiff"), c("fall")), c("low")))
    return s


def shape() -> Spec:
    """x beside the pipes' sum, the level, the trim; x is 0 again"""
    s = Spec("shape", ("i127", "tot", "trim", "zero"), step="y", spare=(COUNT,))
    c = s.cell
    s.store("y", s.mul(s.mul(s.add(s.mul(c("y"), c("i127")), c("x")), c("tot")), c("trim")))
    s.store("x", c("zero"))
    return s


def wave() -> Spec:
    """the percussion's sine: x"""
    s = Spec("wave", (*SINE, "turn", "half", "mhalf", "pinc"), same=("pph",), step="x", spare=(COUNT,))
    s.store("x", sine(s, turned(s, "pph", "pinc")))
    return s


def percussion() -> Spec:
    """x at its level, falling (RIFT adds it to 0: -0 is 0 then)"""
    s = Spec("percussion", ("perc", "pcoef", "low", "zero"), same=("pe",), step="x", spare=(COUNT,))
    c = s.cell
    s.store("x", s.add(c("zero"), s.mul(s.mul(c("x"), c("pe")), c("perc"))))
    s.store("pe", s.op("floor", s.mul(c("pe"), c("pcoef")), c("low")))
    return s


def click() -> Spec:
    s = Spec("click", ("m31", "kk", "kcoef"), same=("kns", "kprev", "kc"), step="x", spare=(COUNT,))
    c = s.cell
    n = drawn(s, "kns")
    s.store("x", s.add(c("x"), s.mul(s.mul(s.sub(n, c("kprev")), c("kc")), c("kk"))))
    s.store("kprev", n)
    s.store("kc", s.mul(c("kc"), c("kcoef")))
    return s


def glide() -> Spec:
    """the breath's gain, from the last block's to this one's"""
    s = Spec("glide", ("one", "k32", "lfp", "dlf"), same=("gi",), step="y", spare=(COUNT,))
    c = s.cell
    gi = s.add(c("gi"), c("one"))
    s.store("gi", gi)
    s.store("y", s.mul(c("y"), s.add(c("lfp"), s.mul(c("dlf"), s.mul(gi, c("k32"))))))
    return s


def octave() -> Spec:
    """the break: the level moved at half the pitch"""
    s = Spec("octave", (*SINE, "turn", "half", "mhalf", "one", "dep", "hinc", "hn"), same=("hph",), step="y", spare=(COUNT,))
    c = s.cell
    v = sine(s, turned(s, "hph", "hinc"))
    s.store("y", s.mul(s.mul(c("y"), s.add(c("one"), s.mul(c("dep"), v))), c("hn")))
    return s


def dark() -> Spec:
    """the breath's darkening"""
    s = Spec("dark", ("k12", "bdark"), same=("blp",), step="y", spare=(COUNT,))
    c = s.cell
    low = s.add(c("blp"), s.mul(s.sub(c("y"), c("blp")), c("k12")))
    s.store("blp", low)
    s.store("y", s.add(c("y"), s.mul(c("bdark"), s.sub(low, c("y")))))
    return s


def edge() -> Spec:
    s = Spec("edge", ("m31", "two", "ea1", "ea2", "ea3", "eg"), same=("jns", "eic1", "eic2"), step="y", spare=(COUNT,))
    band = svf(s, drawn(s, "jns"), ("eic1", "eic2"), ("ea1", "ea2", "ea3"))
    s.store("y", s.add(s.cell("y"), s.mul(band, s.cell("eg"))))
    return s


def rotor() -> Spec:
    s = Spec("rotor", ("k15", "am", "rsw"), same=("rlp",), step="y", spare=(COUNT,))
    c = s.cell
    low = s.add(c("rlp"), s.mul(s.sub(c("y"), c("rlp")), c("k15")))
    s.store("rlp", low)
    s.store("y", s.add(s.mul(c("y"), c("am")), s.mul(c("rsw"), s.sub(low, c("y")))))
    return s


def bound() -> Spec:
    """a level over K folded toward 1: K + R (u / (1 + u)), u = (level - K) / R, under y's sign. Up to K u is held at 0: level + 0"""
    s = Spec("bound", ("sign", "level", "k9", "ir", "r", "one", "two", "seed", "zero"), step="y", spare=(COUNT,))
    c = s.cell
    sign = s.op("and", c("y"), c("sign"))
    level = s.op("and", c("y"), c("level"))
    u = s.max(s.mul(s.sub(level, c("k9")), c("ir")), c("zero"))
    fold = s.mul(c("r"), s.mul(u, recip(s, s.add(c("one"), u))))
    s.store("y", s.op("or", s.add(s.min(level, c("k9")), fold), sign))
    return s


SPECS: dict[str, Callable[[], Spec]] = {
    "plain": lambda: pipe("plain", False), "cross": lambda: pipe("cross", True), "hiss": hiss, "breath": breath, "chiff": chiff, "shape": shape,
    "wave": wave, "percussion": percussion, "click": click, "glide": glide, "octave": octave, "dark": dark, "edge": edge, "rotor": rotor,
    "bound": bound}
PASSES = dict.fromkeys(SPECS, BLOCK)
VOICED = {"air": "air_lp"}                     # a kept word's name in RIFT's voice, where it is another
PIPES = ("plain", "cross")
ASIDE = {"breath": "breeze", "chiff": "breeze"}      # loops with a word a sample beside the records, through I2


def place(loop: str) -> Callable[[str, int], tuple[int, int]]:
    """I1 = the block's records, I3 = the loop's constants, in the order of its Spec, I0 = the voice's word 32 (a pipe's: 15 words under its
    phase, as RIFT's ranks have it)"""
    order = SPECS[loop]().consts

    def where(cell: str, j: int) -> tuple[int, int]:
        if cell in RECORD:
            first = SPECS[loop]().step
            return 1, 2 * j + RECORD.index(cell) - RECORD.index(first)
        if cell == ASIDE.get(loop):
            return 2, j
        if cell in order:
            return 3, order.index(cell)
        if cell == "gi":
            return 3, len(order)
        return 0, VOICE[VOICED.get(cell, cell)] - (0 if loop in PIPES else WINDOW)
    return where
