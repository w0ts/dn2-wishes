"""FDN8 (docs/design/effects/fdn8.md): the DSL program's model against the reference, bit for bit, and the
design's numbers. The SHARC runner's fdn8 step holds the assembled code to the same reference."""

from __future__ import annotations

import random
import struct

import numpy as np

from dnfw.fdn8 import design as D
from dnfw.fdn8 import program as P
from dnfw.fdn8 import ref as R
from dnfw.perc.dsl import Mem

PAR, IO = 0x257918, 0x257E6C
BUF = 0x83F00000
INL, INR, OUTL, OUTR, PAIRI, PAIRO = (BUF + k * 0x100 for k in range(6))


def fbits(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def mem0() -> Mem:
    m = Mem()
    st = P.state_bytes()
    for k in range(0, len(st), 4):
        m.put(P.STATE + k, struct.unpack_from("<I", st, k)[0])
    for a, v in ((IO, 32), (IO + 4, PAIRI), (IO + 12, PAIRO), (PAIRI, INL), (PAIRI + 4, INR),
                 (PAIRO, OUTL), (PAIRO + 4, OUTR)):
        m.put(a, v)
    return m


def call(m: Mem, type_word: int, inl, inr, par):
    m.put(P.TYPE_WORD, type_word)
    for k in range(32):
        m.put(INL + 4 * k, fbits(inl[k]))
        m.put(INR + 4 * k, fbits(inr[k]))
        m.put(OUTL + 4 * k, 0x7FC00001)             # a marker: every word must be written
        m.put(OUTR + 4 * k, 0x7FC00001)
    for k, x in enumerate(par):
        m.put(PAR + 4 * k, fbits(x))
    m.put(P.C["went"], 0)
    went, _ = P.run(m, {4: P.STOCK_STATE, 8: PAR, 12: IO})
    if went == "stock":
        return "stock"
    return ([m.get(OUTL + 4 * k) for k in range(32)], [m.get(OUTR + 4 * k) for k in range(32)])


def as_bits(out):
    if isinstance(out, str):
        return out
    return ([fbits(x) for x in out[0]], [fbits(x) for x in out[1]])


def script(seed=1, blocks=260):
    """(type word, in L, in R, params) per block: stock, a switch to FDN8 (its clearing),
    noise bursts and an impulse, the knobs moving, a switch back"""
    rnd = random.Random(seed)
    par = [0.1, 0.6, 0.3, 0.5, 0.0, 1.0]
    out = []
    for b in range(blocks):
        tw = 0x100 if b < 3 or b >= blocks - 4 else 0
        if 40 <= b < 46:                                # (after the 32 clearing blocks)
            inl = [rnd.uniform(-0.5, 0.5) for _ in range(32)]
            inr = [rnd.uniform(-0.5, 0.5) for _ in range(32)]
        else:
            inl = [1.0 if (b == 50 and j == 3) else 0.0 for j in range(32)]
            inr = list(inl)
        if b in (135, 140, 141, 142):                   # a knob turned (the ColdFire smooths it)
            par = [min(1.0, x + 0.07 * (k + 1) / 6) for k, x in enumerate(par)]
        if b == 200:
            par = [0.0, 1.0, 0.0, 1.0, 1.0, 0.0]    # the ends: SIZE 127 (the freeze), PRE 0
        out.append((tw, inl, inr, [np.float32(x) for x in par]))
    return out


def test_design_numbers():
    assert D.primes48() == (D.L48, D.A48)
    assert D.RB_END <= D.RING_WORDS
    assert P.CTAB + 4 * P.N_STOCK_CHUNKS <= P.STATE + P.STATE_BYTES
    assert len(P.stock_chunks()) == R.STOCK_WORDS // R.CHUNK


def test_model_is_the_reference():
    m, r = mem0(), R.Ref()
    loud = 0
    for b, (tw, inl, inr, par) in enumerate(script()):
        got = call(m, tw, inl, inr, par)            # words as the DSP stored them
        want = as_bits(r.block(tw, inl, inr, par))
        assert got == want, f"block {b}"
        if not isinstance(want, str):
            loud += sum(1 for w in want[0] + want[1] if w & 0x7FFFFFFF)
    assert loud > 3000                              # the tail is heard, not a run of zeros
    # and the ring, word for word
    ring = P.ring_view(m.get, P.RING, m.get(P.C["p4"]), P.DIFF_SEND_L2)   # (2026-11-13: the send's FDN8 diffusers in L2)
    assert ring == [fbits(x) for x in r.ring]


def test_long_is_the_reference():
    """LONG (TYPE 2): from stock, from FDN8 (a switch between the two clears the ring and starts
    again), its tail heard, the ring word for word"""
    m, r = mem0(), R.Ref()
    rnd = random.Random(5)
    par = [np.float32(x) for x in (0.05, 0.75, 0.4, 0.5, 0.0, 1.0)]
    heard = 0
    for b in range(340):                            # (LONG's shortest line is 185 blocks)
        tw = 0x100 if b < 2 else 0 if b < 50 else 0x12340200      # stock, FDN8, LONG (k 49 high: not ours)
        noisy = 40 <= b < 44 or 90 <= b < 96
        inl = [rnd.uniform(-0.5, 0.5) if noisy else 0.0 for _ in range(32)]
        inr = [rnd.uniform(-0.5, 0.5) if noisy else 0.0 for _ in range(32)]
        got = call(m, tw, inl, inr, par)
        want = as_bits(r.block(tw, inl, inr, par))
        assert got == want, f"block {b}"
        if b >= 90 and not isinstance(want, str):
            heard += sum(1 for w in want[0] + want[1] if w & 0x7FFFFFFF)
    assert r.cur == 2 and heard > 3000
    ring = P.ring_view(m.get, P.RING, m.get(P.C["p4"]), None)   # (LONG: its diffusers in the ring)
    assert ring == [fbits(x) for x in r.ring]


def test_approximations():
    for x in (-99.5, -20.25, -3.0, -0.001, 0.0, 0.5, 3.75, 6.999):
        assert abs(float(R.exp2(np.float32(x))) / 2 ** x - 1) < 1e-6
    for y in (1.0, 1.5, 2.0, 37.0, 128.0):
        assert abs(float(R.log2(np.float32(y))) - np.log2(y)) < 1e-6
    for x in (1e-3, 0.37, 1.0, 5.5, 3000.0):
        assert abs(float(R.recip(np.float32(x))) * x - 1) < 1e-6
    for x in (1.0, 2.0, 9.0, 1000.0):
        assert abs(float(R.sqrt(np.float32(x))) / np.sqrt(x) - 1) < 1e-6
    for ph in (0, 1 << 30, 1 << 31, 3 << 30, 0x12345678):
        assert abs(float(R.sine(ph)) - np.sin(2 * np.pi * ph / 2 ** 32)) < 1e-6


def put_ex(m: Mem, gen: int, df: int, wd: int, fz: int):
    """the Reverb page's second page as the ColdFire sends it (design.EX): the change word, then design.derive's four
    float words; -> (the words, for the reference)"""
    vals = D.derive(df, wd, fz)
    m.put(D.EX, gen)
    for k, v in enumerate(vals):
        m.put(D.EX + 4 * (k + 1), fbits(v))
    return (gen, *vals)


def test_second_page_model_is_the_reference():
    """settings of DIFF, WDTH, FREZ: the DSL program's model against the reference, bit for bit, FDN8 and LONG"""
    for knobs in ((20, 40, 30), (0, 0, 127), (127, 127, 60), (64, 0, 0), (64, 127, 0), (100, 100, 90)):
        for tw in (0, 0x12340200):
            m, r = mem0(), R.Ref()
            ex = put_ex(m, 1, *knobs)
            loud = 0
            for b, (_, inl, inr, par) in enumerate(script(blocks=200 if tw == 0 else 300)):
                got = call(m, tw, inl, inr, par)
                want = as_bits(r.block(tw, inl, inr, par, ex))
                assert got == want, f"{knobs} {tw:#x} block {b}"
                if not isinstance(want, str):
                    loud += sum(1 for w in want[0] + want[1] if w & 0x7FFFFFFF)
            assert loud > 200, knobs


def test_second_page_defaults_are_todays_bits():
    """the defaults, and a change word 0 (nothing sent yet), are exactly the engine without the page; the instances
    (im != 0) take the constants even with words in place"""
    base = None
    for ex in (None, (1, *D.derive(D.DF_DEF, D.WD_DEF, D.FZ_DEF)), (0, 1, 2, 3, 4)):
        r = R.Ref()
        outs = [as_bits(r.block(tw, inl, inr, par, ex)) for tw, inl, inr, par in script(blocks=120)]
        base = base or outs
        assert outs == base
    from dnfw.perc.dsl import Prog
    for im, want in ((1, (1.0, 0.0, 1.0, 0.0)), (0, None)):
        m = mem0()
        put_ex(m, 1, 20, 40, 30)
        m.put(P.C["im"], im)
        p = Prog("run", mem=m)
        P.extras(p)
        got = tuple(np.frombuffer(struct.pack("<I", m.get(P.C[n])), "<f")[0] for n in ("xsd", "xf", "xwl", "xwr"))
        if want:
            assert got == tuple(np.float32(x) for x in want)
        else:
            assert got != (np.float32(1.0), np.float32(0.0), np.float32(1.0), np.float32(0.0))


def test_size_map():
    """SIZE's knob travel (design.SIZE_MAP, 2026-11-16): identity up to the knee, bit for bit (saved SIZE 0..90
    sound as before); the ends where they were; rising; the old 98..99 % (optimist's 124..126) over 20 steps"""
    for k in range(0, 9001):
        s = np.float32(k / 100.0)
        assert fbits(R.size_map(s)) == fbits(s)
    for knob, want in D.SIZE_MAP:
        assert float(R.size_map(np.float32(knob))) == want
    xs = [float(R.size_map(np.float32(k / 10.0))) for k in range(1271)]
    assert all(b > a for a, b in zip(xs, xs[1:]))
    assert [round(float(R.size_map(np.float32(k))), 4) for k in (102, 112, 122)] == [124.0, 125.0, 126.0]


def test_model_is_the_reference_mapped_size():
    """the DSP's map is the reference's: SIZE across the remapped travel (90..127), knob by knob"""
    m, r = mem0(), R.Ref()
    rnd = random.Random(9)
    for b in range(120):
        tw = 0x100 if b < 2 else 0
        inl = [rnd.uniform(-0.5, 0.5) if 40 <= b < 44 else 0.0 for _ in range(32)]
        size = (88 + (b % 40)) / 127.0 if b >= 44 else 0.5
        par = [np.float32(x) for x in (0.0, min(size, 1.0), 0.3, 0.5, 0.0, 1.0)]
        assert call(m, tw, inl, list(inl), par) == as_bits(r.block(tw, inl, list(inl), par)), f"block {b}"


def test_no_unit_plays_the_stock_send():
    """(2.0 stage 4 family 6) the unit not LIVE (program.absent, its host's code): TYPE ours or not, the stock engine takes
    the call; our type still the send's (the unit left): the stock buffers cleared first, silent, then stock's"""
    mark = 0x7FC00001

    def absent(m, type_word):
        m.put(P.TYPE_WORD, type_word)
        for k in range(32):
            m.put(INL + 4 * k, fbits(0.5))
            m.put(INR + 4 * k, fbits(0.5))
            m.put(OUTL + 4 * k, mark)
            m.put(OUTR + 4 * k, mark)
        went, _p = P.run_absent(m, {4: P.STOCK_STATE, 8: PAR, 12: IO})
        return went, [m.get(b + 4 * k) for b in (OUTL, OUTR) for k in range(32)]
    m = mem0()
    for tw in (0, 0x100, 0x200):
        assert absent(m, tw) == ("stock", [mark] * 64)           # (the wet is stock's to write)
    m.put(P.C["cur"], 1)
    for b in range(R.STOCK_WORDS // R.CHUNK):
        assert absent(m, 0) == ("ours", [0] * 64), b
    assert m.get(P.C["cur"]) == 0 and m.get(P.C["clr"]) == 0
    assert absent(m, 0) == ("stock", [mark] * 64)
    m.put(P.C["mode"], 1)                                        # an instance (never called then): straight back
    assert absent(m, 0) == ("ours", [mark] * 64) and m.get(P.C["mode"]) == 0


def test_switch_to_stock_clears_its_sound():
    """2026-12-17 (fdn8clear): FDN8 -> stock clears the four buffers (22 blocks, silent) and, in the last block only,
    the stock reverb's words that hold sound outside them (ref.STOCK_SOUND) and PEy's S9; every neighbour of those
    words (coefficients, lengths, pointers) keeps its value; the reference records the same clear"""
    m, r = mem0(), R.Ref()
    S, mark = P.STOCK_STATE, 0x3F123456
    sound = {S + o + 4 * k for o, n in R.STOCK_SOUND for k in range(n)}
    near = {S + o - 4 for o, _n in R.STOCK_SOUND} | {S + o + 4 * n for o, n in R.STOCK_SOUND}
    assert not near & sound
    bufs = [S + a + 4 * k for a, b in R.STOCK_BUFS for k in (0, (b - a) // 8, (b - a) // 4 - 1)]
    for a in sound | near | set(bufs):
        m.put(a, mark)
    z, par = [0.0] * 32, [np.float32(x) for x in (0.1, 0.6, 0.3, 0.5, 0.0, 1.0)]
    for _ in range(40):                              # FDN8 (its ring cleared, then playing silence)
        assert not isinstance(call(m, 0, z, z, par), str)
    n_clear = 0
    while True:
        m.put(P.TYPE_WORD, 0x100)
        for k in range(32):
            m.put(INL + 4 * k, 0)
            m.put(INR + 4 * k, 0)
        m.put(P.C["went"], 0)
        went, p = P.run(m, {4: P.STOCK_STATE, 8: PAR, 12: IO})
        if went == "stock":
            break
        n_clear += 1
        last = m.get(P.C["clr"]) == 0
        assert all(m.get(a) == (0 if last else mark) for a in sound), f"block {n_clear}"
        if last:
            assert p.s[9] == 0
    assert n_clear == R.STOCK_WORDS // R.CHUNK == 22
    assert all(m.get(a) == 0 for a in bufs) and all(m.get(a) == mark for a in near)
    # the reference: the same switch asks for the same words, once
    for _ in range(3):
        r.block(0, z, z, par)
    for _ in range(n_clear):
        assert r.block(0x100, z, z, par) != "stock"
    assert r.block(0x100, z, z, par) == "stock"
    assert r.sound_cleared == [(S + o, n) for o, n in R.STOCK_SOUND] and r.s9_zeroed == 1
