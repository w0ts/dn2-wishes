# SPDX-License-Identifier: AGPL-3.0-or-later
"""STRATA's loops as arithmetic (dnfw.rift.modulo Spec), for strata_fast.py: the partials two at once (the lanes are partial j and j + 6),
the output stages two samples at once. No jumps: where RIFT's code compares, these take a form that gives the same bits for every value
(test/test_rift_strata_fast.py holds the forms to RIFT's). Their schedules, found by scripts/rift_schedule.py: strata_plan.py."""
from __future__ import annotations

from collections.abc import Callable

from .modulo import Spec

COUNT = 15                                     # the register that holds a hardware loop's count
PAIRS = 6

# -- the memory: words from the hot arrays' start, a pair on an even word ------------------------------------------------
# LANES: a pair of words for each pair of partials. (`wrap` is s's pair after the last: its first, the lanes changed over.) A block's
# work before its samples keeps other things there: lr0 in p, lr in g, the noise in rel, the partials' targets in da
LANES = ("ph", "amp", "inc", "da", "p", "s", "wrap", "g", "rel")
ALSO = {"lr0": "p", "lr": "g", "noise": "rel", "tgt": "da", "trel": "p"}
WINDOW = 32                                    # an index register reaches this many words back, and one less on
# constants, a pair of equal words each: three sets, one after the other in time where they share a place
SINE = ("c5", "c4", "c3", "c2", "c1")          # sin_turns' polynomial, from its highest coefficient
EXP2 = ("e6", "e5", "e4", "e3", "e2", "e1")    # exp2f's (its last coefficient is 1)
TICK = (*SINE, "turn", "half", "mhalf", "coh", "rdry", "rwet")
SHAPE = (*EXP2, "one", "zero", "t", "sprd", "iatk", "incmax", "ib", "ia", "mg")
PITCH = ("p31", "step", "wk", "nw", "nw0", "ow", "wsc", "f0", "shift", "shift0", "dt", "depth")
LEVEL = ("nmass", "dens", "fo", "fw1", "fw2", "m2885", "m126", "b26")
FALL = ("tilt", "k035", "t60s", "seed", "two", "fs", "ln", "nl2e", "atk", "huge")
ERODE = ("ckey", "start", "ones", "thr", "thr0", "p24", "b40")        # (in PITCH's places)
SAT = ("k27", "k9", "k3", "km3", "seed", "two", "one", "mone", "edge", "big")
OUT = (*SAT, "lev", "push", "back")
AP = tuple(f"ap{j}" for j in range(8))
BLUR = (*AP, "zero", "bc0", "bc1", "bc2", "bc3", "bdry", "bwet")      # single words


def lane(name: str, j: int = 0) -> int:
    """the word of array NAME's pair J"""
    at = 0
    for n in LANES:
        if n == ALSO.get(name, name):
            return at + 2 * j
        at += 2 if n == "wrap" else 2 * PAIRS
    raise KeyError(name)


CONST_A = lane("rel", PAIRS)                   # TICK, before it SHAPE: through I3 with the arrays
CONST_B = 4 * WINDOW                           # PITCH + LEVEL + FALL, ERODE; then OUT, and BLUR after it
BLUR_AT = CONST_B + 2 * len(OUT)
SAMPLES = 6 * WINDOW                           # the block's sums, a word a sample
BED_TERM = SAMPLES + 32                        # what BED's noise multiplies, a word a sample
WORDS = BED_TERM + 32
assert CONST_A + 2 * len(SHAPE) <= CONST_B and BLUR_AT + len(BLUR) <= SAMPLES
# the voice's arrays (area 0), after its header: twelve words each, in pairs as above
STATE = ("walk", "off", "kg", "l2k", "kf", "birth", "lvl", "jk", "ph", "amp", "s", "mr0", "mr1", "mr2", "mr3", "ptr")
STATE_AT = 20                                  # the first one's word in the voice (even: a pair lies on 8 bytes)
STATE_WORDS = STATE_AT + 2 * PAIRS * len(STATE)


def state(name: str, j: int = 0) -> int:
    return STATE_AT + 2 * PAIRS * STATE.index(name) + 2 * j


def const(name: str) -> int:
    """a constant's word, before the samples"""
    if name in SHAPE:
        return CONST_A + 2 * SHAPE.index(name)
    return CONST_B + 2 * (ERODE.index(name) if name in ERODE else (*PITCH, *LEVEL, *FALL).index(name))


# -- the parts ---------------------------------------------------------------------------------------------------------
def sine(s: Spec, x: int) -> int:
    """sin_turns(x), x >= -0.5: x less its nearest whole number, folded into a quarter turn, the polynomial.
    (The nearest whole number is worked out for a phase in 0..1 too: at the last float before a half RIFT's rounds up)"""
    half = s.cell("half")
    y = s.sub(x, s.whole(s.add(x, half)))
    f = s.max(s.min(y, s.sub(half, y)), s.sub(s.cell("mhalf"), y))
    x = s.mul(f, s.cell("turn"))
    x2 = s.mul(x, x)
    p = s.cell(SINE[0])
    for c in SINE[1:]:
        p = s.add(s.mul(p, x2), s.cell(c))
    return s.add(x, s.mul(s.mul(x, x2), p))


def exp2(s: Spec, x: int) -> int:
    """exp2f(x), -126 <= x < 127 and never -0: the polynomial of what is over the whole number below x (1 .. 2), that number added to its
    exponent"""
    n = s.op("int", x)
    below = s.shift(s.sub(x, s.op("flt", n)), -31)                    # 1 when x is under its cut (a negative x)
    n = s.op("isub", n, below)
    f = s.sub(x, s.op("flt", n))
    p = s.cell(EXP2[0])
    for c in (*EXP2[1:], "one"):
        p = s.add(s.mul(p, f), s.cell(c))
    return s.op("iadd", p, s.shift(n, 23))


def recip(s: Spec, d: int) -> int:
    """RIFT's reciprocal: a seed from the bits, three times r (2 - d r)"""
    r = s.op("isub", s.cell("seed"), d)
    for _ in range(3):
        r = s.mul(r, s.sub(s.cell("two"), s.mul(d, r)))
    return r


def clip(s: Spec, x: int) -> int:
    """x held in 0..1 (0 or 1 when x is a difference times a number so large that no difference stays under 1: a yes or no)"""
    return s.max(s.min(x, s.cell("one")), s.cell("zero"))


def sat(s: Spec, x: int) -> int:
    """digidrum's sat: 1 from 3 up, -1 from -3 down, else x (27 + x2) / (27 + 9 x2)"""
    c = s.cell
    n = s.min(s.max(x, c("km3")), c("k3"))
    x2 = s.mul(n, n)
    y = s.mul(s.mul(n, s.add(c("k27"), x2)), recip(s, s.add(c("k27"), s.mul(c("k9"), x2))))
    y = s.max(y, s.min(s.mul(s.sub(x, c("edge")), c("big")), c("one")))
    return s.min(y, s.max(s.mul(s.add(x, c("edge")), c("big")), c("mone")))


# -- the loops -----------------------------------------------------------------------------------------------------------
def ratios() -> Spec:
    """a partial's log2 ratio between two materials' rows, by SIZE (one lane: the rows are in the order of the partials)"""
    s = Spec("ratios", ("fr", "spread"))
    a = s.cell("a")
    s.store("lr0", s.mul(s.add(a, s.mul(s.sub(s.cell("b"), a), s.cell("fr"))), s.cell("spread")))
    return s


def morph() -> Spec:
    """MRPH and FLOW: between two of the voice's four sets of offsets"""
    s = Spec("morph", ("mg", "depth"))
    a = s.cell("ma")
    st = s.add(a, s.mul(s.sub(s.cell("mb"), a), s.cell("mg")))
    s.store("lr0", s.add(s.cell("lr0"), s.mul(st, s.cell("depth"))))
    return s


def pitch() -> Spec:
    """live.Voice.block's first loop. The first partial has only its ratio: its offsets and its walk are kept at 0 (strata_fast note_on),
    WARP's and SHFT's constants are 0 in its lane (nw, shift: place)"""
    s = Spec("pitch", (*EXP2, "one", "zero", "p31", "step", "wk", "ow", "wsc", "f0", "dt"))
    c = s.cell
    walk = s.mul(s.add(c("walk"), s.mul(s.mul(c("noise"), c("p31")), c("step"))), c("wk"))
    s.store("walk", walk)
    lr = c("lr0")
    lr = s.add(lr, s.mul(s.sub(c("l2k"), lr), c("nw")))
    lr = s.add(lr, s.mul(c("off"), c("ow")))
    lr = s.add(lr, s.mul(s.mul(walk, c("wsc")), c("kg")))
    s.store("lr", lr)
    hz = s.add(s.mul(c("f0"), exp2(s, lr)), c("shift"))
    s.store("inc", s.max(s.mul(hz, c("dt")), c("zero")))
    return s


def fall() -> Spec:
    """DETH: a partial past its attack decays, the higher ones faster"""
    s = Spec("fall", (*EXP2, "one", "zero", "t", "sprd", "ib", *FALL))
    c = s.cell
    te = s.sub(c("t"), s.mul(c("birth"), c("sprd")))
    life = s.mul(c("t60s"), recip(s, s.add(c("one"), s.mul(s.mul(c("kf"), c("tilt")), c("k035")))))
    x = s.mul(s.mul(c("ln"), recip(s, s.mul(s.mul(life, c("ib")), c("fs")))), c("nl2e"))
    past = clip(s, s.mul(s.sub(te, c("atk")), c("huge")))
    s.store("lvl", s.mul(c("lvl"), exp2(s, s.add(s.mul(x, past), c("zero")))))
    return s


def form() -> Spec:
    """FORM's factor of a partial's level, in its ratio's place"""
    s = Spec("form", (*EXP2, "one", "fo", "m2885", "m126", "fw1", "fw2"))
    c = s.cell
    dd = s.sub(c("lr"), c("fo"))
    bump = exp2(s, s.max(s.mul(c("m2885"), s.mul(dd, dd)), c("m126")))        # (under -126 RIFT's is 0: added to fw1, the same)
    s.store("lr", s.add(c("fw1"), s.mul(c("fw2"), bump)))
    return s


def level() -> Spec:
    """a partial's target: MASS, DENS, FORM's factor, none past the highest pitch, its birth and attack"""
    s = Spec("level", (*EXP2, "one", "zero", "t", "sprd", "iatk", "incmax", "nmass", "dens", "b26"))
    c = s.cell
    a = exp2(s, s.add(s.mul(c("nmass"), c("l2k")), c("zero")))
    a = s.mul(s.mul(a, clip(s, s.sub(c("dens"), c("kf")))), c("lr"))
    inc = c("inc")
    a = s.mul(a, clip(s, s.mul(s.sub(c("incmax"), inc), c("b26"))))
    s.store("inc", s.min(inc, c("incmax")))
    te = s.sub(c("t"), s.mul(c("birth"), c("sprd")))
    s.store("tgt", s.mul(a, s.mul(clip(s, s.mul(te, c("iatk"))), c("lvl"))))
    return s


def erode() -> Spec:
    """EROD: a partial is silent while its number for this cell of time is at or under the threshold (the first never: its lane's
    threshold is -1)"""
    s = Spec("erode", ("one", "zero", "ckey", "start", "ones", "p24", "b40"))
    c = s.cell
    key = s.op("xor", c("ckey"), c("jk"))
    none = s.op("iadd", c("ones"), s.shift(s.op("or", key, s.op("isub", c("zero"), key)), -31))          # all ones when the key is 0
    key = s.op("or", key, s.op("and", none, c("start")))
    for n in (13, -17, 5):
        key = s.op("xor", key, s.shift(key, n))
    u = s.mul(s.op("flt", s.shift(key, -8)), c("p24"))
    s.store("tgt", s.mul(c("tgt"), clip(s, s.mul(s.sub(u, c("thr")), c("b40")))))
    return s


def ramps() -> Spec:
    """the levels' ramps over the block, what a partner bends by (trel), the voice's words into the hot area"""
    s = Spec("ramps", ("ib", "ia"))
    tgt, amp = s.cell("tgt"), s.cell("amp0")
    s.store("trel", s.mul(tgt, s.cell("ia")))
    s.store("tgt", s.mul(s.sub(tgt, amp), s.cell("ib")))
    s.store("amp", amp)
    s.store("ph", s.cell("ph0"))
    s.store("s", s.cell("s0"))
    return s


def partials(coupled: bool) -> Spec:
    """a pair of partials, one sample: the phase, the level, the sine; COUPLED: COHE's bend by the partner's last sample (g) and RING's
    multiply by the neighbour's (sn: the next pair's s, not yet written)"""
    waves = ("coh", "rdry", "rwet") if coupled else ()
    s = Spec("coupled" if coupled else "plain", (*SINE, "turn", "half", "mhalf", *waves), ahead=(("sn", "s"),) if coupled else ())
    a = s.add(s.cell("ph"), s.cell("inc"))
    ph = s.sub(a, s.whole(a))
    s.store("ph", ph)
    amp = s.add(s.cell("amp"), s.cell("da"))
    s.store("amp", amp)
    x = s.add(ph, s.mul(s.mul(s.cell("coh"), s.cell("g")), s.cell("rel"))) if coupled else ph
    v = sine(s, x)
    s.store("s", v)
    if coupled:
        v = s.add(s.mul(v, s.cell("rdry")), s.mul(s.mul(v, s.cell("rwet")), s.cell("sn")))
    s.store("p", s.mul(v, amp))
    return s


def blur() -> Spec:
    """one sample through BLUR's four all-passes"""
    s = Spec("blur", BLUR[len(AP):], same=AP, step="y", spare=(COUNT,))
    y = x = s.cell("y")
    for a in range(4):
        c = s.cell(f"bc{a}")
        v = s.add(s.add(s.sub(s.cell("zero"), s.mul(c, x)), s.cell(f"ap{2 * a}")), s.mul(c, s.cell(f"ap{2 * a + 1}")))
        s.store(f"ap{2 * a}", x)
        s.store(f"ap{2 * a + 1}", v)
        x = v
    s.store("y", s.add(s.mul(y, s.cell("bdry")), s.mul(x, s.cell("bwet"))))
    return s


def out() -> Spec:
    """two samples: y a b, sat, times c. DRV: LEV, its gain, its level back; then the clip: (1 or LEV), 1.1, 1 / 1.1"""
    s = Spec("out", OUT, step="y", spare=(COUNT,))
    y = s.mul(s.mul(s.cell("y"), s.cell("lev")), s.cell("push"))
    s.store("y", s.mul(sat(s, y), s.cell("back")))
    return s


SPECS: dict[str, Callable[[], Spec]] = {
    "ratios": ratios, "morph": morph, "pitch": pitch, "fall": fall, "form": form, "level": level, "erode": erode, "ramps": ramps,
    "plain": lambda: partials(False), "coupled": lambda: partials(True), "blur": blur, "out": out}
PASSES = {"ratios": 12, "blur": 32, "out": 16, **dict.fromkeys(("morph", "pitch", "fall", "form", "level", "erode", "ramps", "plain",
                                                                              "coupled"), PAIRS)}


# -- where a loop's cells lie: (index register, words from it) ---------------------------------------------------------------
# I0 the hot arrays' word 32, I3 their word 96; then by loop: the setup's I1 = CONST_B + 32, I2 = a state array's word + 32 (STATE_FROM)
STATE_FROM = {"pitch": "walk", "form": "l2k", "fall": "kf", "level": "l2k", "erode": "jk", "ramps": "ph"}


def _hot(at: int) -> tuple[int, int]:
    i, mid = ((0, WINDOW), (3, 3 * WINDOW), (1, 5 * WINDOW))[at // (2 * WINDOW)]
    return i, at - mid


def _setup(loop: str) -> Callable[[str, int], tuple[int, int]]:
    def where(cell: str, j: int) -> tuple[int, int]:
        name = {"amp0": "amp", "ph0": "ph", "s0": "s"}.get(cell, cell)
        if loop == "ratios" and cell in ("a", "b"):          # I1 = the first row
            return 1, j + (12 if cell == "b" else 0)
        if loop == "ratios" and cell == "lr0":
            return _hot(lane("lr0", j % PAIRS) + j // PAIRS)
        if loop == "ratios":                                  # (single words, before the constants they share the place of)
            return _hot(CONST_A + ("fr", "spread").index(cell))
        if loop == "morph" and cell in ("ma", "mb"):         # I1, I2 = the two sets
            return (1 if cell == "ma" else 2), 2 * j
        if loop == "morph" and cell == "depth":
            return _hot(CONST_A)
        if cell in ("nw", "shift", "thr") and j == 0:
            return _hot(const(cell + "0"))
        if name in STATE and not (loop == "ramps" and name == cell):
            return 2, state(name, j) - state(STATE_FROM[loop]) - WINDOW
        return _hot(lane(cell, j) if cell in LANES or cell in ALSO else const(cell))
    return where


def _tick(cell: str, j: int) -> tuple[int, int]:
    if cell in TICK:
        return _hot(CONST_A + 2 * TICK.index(cell))
    return _hot(lane("s", j + 1) if cell == "sn" else lane(cell, j))


def _out(cell: str, j: int) -> tuple[int, int]:
    return (2, 2 * j) if cell == "y" else (3, 2 * OUT.index(cell))          # I2 = the samples, I3 = CONST_B


def _blur(cell: str, j: int) -> tuple[int, int]:
    return (1, j) if cell == "y" else (3, BLUR.index(cell))                 # I3 = BLUR_AT


PLACES = {"plain": _tick, "coupled": _tick, "out": _out, "blur": _blur}


def place(loop: str) -> Callable[[str, int], tuple[int, int]]:
    return PLACES.get(loop) or _setup(loop)
