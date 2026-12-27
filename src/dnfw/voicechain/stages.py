# SPDX-License-Identifier: AGPL-3.0-or-later
"""Stock's stages as arithmetic, one sample each, every operation in stock's order (read in the disassembly of the 1.12 DSP
image, section 7, sha256 336e340a...; docs/design/dsp-load/voice-chain.md section 12). A ramped setting `c` moves by its step `dc`
after each sample. Where stock multiplies a ramped setting by a power of two every sample, the ramp itself is scaled here:
the same words."""

from __future__ import annotations

from .kernel import Spec, Value


def _ramp(s: Spec, name: str) -> Value:
    c = s.v(name)
    s.to(name, s.add(c, s.k("d" + name)))
    return c


def dc() -> Spec:
    """y = (x' c1 + x c0) - y' c2. In two halves, one sample apart: `t` = the bracket, `b` = x' c1, `u` = y' c2"""
    s = Spec("dc")
    y = s.sub(s.v("t"), s.v("u"))
    s.out(y)
    s.to("u", s.mul(y, s.k("c2")))
    x = s.x()
    s.to("t", s.add(s.v("b"), s.mul(x, s.k("c0"))))
    s.to("b", s.mul(x, s.k("c1")))
    return s


def _shape(s: Spec, y: Value) -> Value:
    return s.mul(y, s.sub(s.k("two"), s.abs(y)))


def over() -> Spec:
    """y = clip(g x), three times y (2 - |y|), out = (y - x) m + x. In two halves, one sample apart: `y`, `x1`"""
    s = Spec("over")
    x1 = s.v("x1")
    y = _shape(s, s.v("y"))
    s.out(s.add(s.mul(s.sub(y, x1), _ramp(s, "m")), x1))
    x = s.x()
    s.to("x1", x)
    s.to("y", _shape(s, _shape(s, s.clip(s.mul(x, _ramp(s, "g")), s.k("one")))))
    return s


def over_after() -> Spec:
    """the overdrive after the filter with the two gains round it, x 16 and x 1/16: the same operations in one loop"""
    s = Spec("over_after")
    x1 = s.v("x1")
    y = _shape(s, s.v("y"))
    s.out(s.mul(s.add(s.mul(s.sub(y, x1), _ramp(s, "m")), x1), s.k("down")))
    x = s.mul(s.x(), s.k("up"))
    s.to("x1", x)
    s.to("y", _shape(s, _shape(s, s.clip(s.mul(x, _ramp(s, "g")), s.k("one")))))
    return s


def bw() -> Spec:
    """base-width: a = a' c2 - x c3; b = (a c5 - a' c5) + b' c4"""
    s = Spec("bw")
    a = s.sub(s.mul(s.v("a"), s.k("c2")), s.mul(s.x(), s.k("c3")))
    f = s.mul(a, s.k("c5"))
    b = s.add(s.sub(f, s.v("f")), s.mul(s.v("b"), s.k("c4")))
    s.out(b)
    s.to("a", a)
    s.to("f", f)
    s.to("b", b)
    return s


def multimode() -> Spec:
    """a state-variable filter and the ramped mix of its three outputs and the input"""
    s = Spec("multimode")
    x = s.x()
    hp = s.sub(s.sub(x, s.mul(s.v("z1"), s.k("k"))), s.v("z2"))
    v = s.mul(s.k("g"), hp)
    w = s.mul(s.k("f"), v)
    bp = s.add(s.v("z1"), w)
    u = s.mul(s.k("f"), bp)
    lp = s.add(u, s.v("z2"))
    s.to("z1", s.add(w, bp))
    s.to("z2", s.add(u, lp))
    mix = s.add(s.mul(_ramp(s, "lp"), lp), s.mul(_ramp(s, "bp"), bp))
    mix = s.add(mix, s.mul(_ramp(s, "hp"), v))
    s.out(s.add(mix, s.mul(_ramp(s, "dry"), x)))
    return s


def equalizer() -> Spec:
    """its two-word state, nine ramped settings (c0 and c3 times 4, c8 times 1/2)"""
    s = Spec("equalizer")
    x = s.x()
    p, q = s.v("p"), s.v("q")
    c = [_ramp(s, f"c{i}") for i in range(9)]
    g = s.add(s.mul(c[7], q), s.mul(x, c[6]))
    s.to("p", s.sub(s.add(s.mul(p, c[1]), s.mul(x, c[0])), s.mul(q, c[2])))
    s.to("q", s.add(s.mul(c[5], q), s.sub(s.mul(c[4], p), s.mul(x, c[3]))))
    wet = s.mul(c[8], s.sub(x, g))
    s.out(s.mul(s.add(wet, s.mul(s.add(x, g), s.k("eighth"))), s.k("four")))
    return s


def legacy() -> Spec:
    """LEGACY LP/HP and the crossfade after it: `y` its last output, `w` its state (c3 with its sign turned), a wet, b dry"""
    s = Spec("legacy")
    x = s.x()
    y1, w = s.v("y"), s.v("w")
    c = [_ramp(s, f"c{i}") for i in range(6)]
    y = s.sub(s.add(s.mul(c[0], x), s.mul(y1, c[1])), s.mul(w, c[2]))
    s.to("w", s.add(s.add(s.mul(c[3], x), s.mul(y1, c[4])), s.mul(w, c[5])))
    s.to("y", y)
    s.out(s.add(s.mul(_ramp(s, "a"), y), s.mul(_ramp(s, "b"), x)))
    return s


def lowpass4() -> Spec:
    """a four-pole ladder: its poles without the feedback first, that sum clipped (the output, x 4) and through a table of 1024
    words, then the poles again with the table's word. u the fed-back sample, p0..p3 the poles"""
    s = Spec("lowpass4")
    x = s.x()
    a, g, q = (_ramp(s, n) for n in ("a", "g", "q"))
    p = [s.v(f"p{i}") for i in range(4)]
    gu = s.mul(g, s.v("u"))
    gp = [s.mul(g, p[i]) for i in range(3)]
    ap = [s.mul(a, p[i]) for i in range(4)]
    into = s.mul(q, x)

    def poles(first: Value) -> list[Value]:
        out = [s.sub(first, ap[0])]
        for i in range(3):
            out.append(s.sub(s.add(gp[i], s.mul(g, out[-1])), ap[i + 1]))
        return out
    y = s.mul(_ramp(s, "d"), s.add(poles(gu)[3], s.mul(_ramp(s, "c"), into)))
    y = s.clip(y, s.k("one"))
    s.out(s.mul(y, s.k("four")))
    index, part = s.split(s.mul(s.add(s.mul(_ramp(s, "b"), y), s.k("half")), s.k("last")))
    t0, t1 = s.table(index)
    back = s.add(s.mul(s.sub(s.k("one"), part), t0), s.mul(part, t1))
    u = s.clip(s.add(into, back), s.k("one"))
    s.to("u", u)
    for i, pole in enumerate(poles(s.add(gu, s.mul(g, u)))):
        s.to(f"p{i}", pole)
    return s


def _comb(name: str, near: bool) -> Spec:
    s = Spec(name)
    x, bn, bo, pn, po, xf = s.x(), s.v("bn"), s.v("bo"), s.v("pn"), s.v("po"), _ramp(s, "xf")
    fn, fo, gn, go = (s.k(n) for n in ("fn", "fo", "gn", "go"))
    new = s.add(s.mul(bn, fn), s.mul(pn, gn) if near else pn)
    old = s.add(s.mul(bo, fo), s.mul(po, go) if near else po)
    y = s.both(s.add(s.mul(xf, new), s.mul(old, s.sub(s.k("one"), xf))), s.k("mask"))
    v = s.mul(s.k("k"), s.sub(y, s.v("s")))
    low = s.add(v, s.v("s"))
    s.to("s", s.add(v, low))
    out = s.clip(s.add(s.mul(_ramp(s, "g"), low), x), s.k("one"))
    s.out(out)
    n, o, *first = s.ring4(out) if near else (*s.ring(out), s.mul(bn, gn), s.mul(bo, go))
    for to, val in zip(("bn", "bo", "pn", "po"), (n, o, *first), strict=True):
        s.to(to, val)
    return s


def comb() -> Spec:
    """a delay of its own a side, read at two places that move with the write: the new one fading in over the block, the old one
    out, each between two words of the delay. `bn`, `bo` the second word of each, `pn`, `po` the first one's part (the word before,
    weighed when it was the second); `mask` is 0 while the delay holds no sound yet; a one-pole lowpass (state s) in the feedback"""
    return _comb("comb", False)


def comb_near() -> Spec:
    """the comb when a place reads the word that is written in the same sample: `pn`, `po` are the first words themselves, read anew"""
    return _comb("comb_near", True)


def br() -> Spec:
    """bit reduction and stock's gain after it: (x + 1) / 2, held to 0..1, rounded to `la` x 2 steps and to `lb` x 2, mixed, back to
    -1..1. In two halves, one sample apart: `a`, `b` the roundings. Stock's max(0), min(1) are a clip before the + 1, and its factors 1/2, 2^-n and 2 lie in la, lb, wa and wb: the same words"""
    s = Spec("br")
    mix = s.add(s.mul(s.v("a"), s.k("wa")), s.mul(s.v("b"), s.k("wb")))
    s.out(s.mul(s.sub(mix, s.k("one")), s.k("gain")))
    u = s.add(s.clip(s.x(), s.k("one")), s.k("one"))
    for name, steps in (("a", "la"), ("b", "lb")):
        s.to(name, s.whole(s.add(s.mul(u, s.k(steps)), s.k("half"))))
    return s


ALL = {f.__name__: f for f in (dc, over, over_after, bw, multimode, equalizer, legacy, lowpass4, comb, comb_near, br)}
