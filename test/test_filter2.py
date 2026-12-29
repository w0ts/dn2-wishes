"""FILTER 2's DSP passes in run mode (dnfw.filter2): what the f2dsp runner step later holds the assembled code to."""

from __future__ import annotations

import math
import random
import struct

from dnfw.filter2 import design as D
from dnfw.filter2 import live as L

# TYPE 10 (filter 1's ANALOG machine, DIOD): G 32 = MODE LP24, FREQ 40, ENV none (SUS 127: FRQ2's place until 2026-12-20,
# unread since: one filter)
SLOT = dict(freq=40.0, res=30, typ=10, g=32, env=64, key=0, drive=0, mix=127, sus=127)


def noise(seed: int) -> list[float]:
    r = random.Random(seed)
    return [r.uniform(-0.05, 0.05) for _ in range(32)]


def rms(xs) -> float:
    return math.sqrt(sum(x * x for x in xs) / len(xs))


def blocks(img: L.Image, s: int, n: int, seed: int = 1, cap: bool = False) -> list[list[float]]:
    out = []
    for b in range(n):
        img.buffer(s, noise(seed + b))
        if cap:
            L.cap(img.mem)
        L.run(img.mem)
        out.append(img.read(s))
    return out


def test_no_magic_and_off_leave_every_block_as_it_was():
    for magic, on in ((False, 0xFFFF), (True, 0)):
        img = L.Image()
        img.words(on, 0, {s: SLOT for s in range(16)}, magic=magic)
        for s in range(16):
            img.buffer(s, noise(s))
        L.run(img.mem)
        assert all(img.read(s) == [float(x) for x in _f32(noise(s))] for s in range(16))


def test_type_off_and_mix_zero_leave_the_block():
    for slot in (dict(SLOT, typ=0), dict(SLOT, mix=0), dict(SLOT, typ=12)):
        img = L.Image()
        img.words(1, 0, {0: slot})
        img.buffer(0, noise(3))
        L.run(img.mem)
        assert img.read(0) == _f32(noise(3))


def test_a_low_cutoff_lowpass_takes_level_out_and_the_envelope_opens_it():
    img = L.Image()
    img.words(1, 0, {0: SLOT})
    closed = rms([x for blk in blocks(img, 0, 20)[10:] for x in blk])
    img2 = L.Image()
    img2.words(1, 0, {0: dict(SLOT, env=127, atk=0, dec=127)})  # ATK 0, a long decay: open from the note on
    img2.notes(1)
    img2.buffer(0, noise(1))
    L.run(img2.mem)
    img2.notes(0)
    opened = rms([x for blk in blocks(img2, 0, 20)[10:] for x in blk])
    assert closed < 0.5 * rms(noise(1)) and opened > 1.5 * closed


def test_every_analog_type_and_mode_stays_finite():
    for typ in range(7, 12):
        for g in (0, 32, 64, 90, 127):
            img = L.Image()
            img.words(1, 0, {0: dict(SLOT, typ=typ, g=g, res=127, drive=127, rel=127, dly=g)})
            out = blocks(img, 0, 12)
            assert all(math.isfinite(x) for blk in out for x in blk), (typ, g)


def test_par_filters_the_captured_render_and_crossfades():
    img = L.Image()
    img.words(1, 1, {0: dict(SLOT, typ=7, freq=127.0, g=0)})   # an open low pass: about the input back
    img.buffer(0, noise(7))
    L.cap(img.mem)                                             # the render as it entered stock's chain
    img.buffer(0, [0.0] * 32)                                  # filter 1's output silent
    L.run(img.mem)
    out = img.read(0)
    assert rms(out) > 0.0 and all(math.isfinite(x) for x in out)


def test_a_new_type_starts_the_analog_machine_afresh():
    """after 6 blocks of DIOD, TYPE 7 (SVF) runs exactly as on a slot that never ran"""
    img = L.Image()
    img.words(1, 0, {0: dict(SLOT, res=120)})
    blocks(img, 0, 6)
    img.words(1, 0, {0: dict(SLOT, res=120, typ=7)})
    fresh = L.Image()
    fresh.words(1, 0, {0: dict(SLOT, res=120, typ=7)})
    assert blocks(img, 0, 3, seed=50) == blocks(fresh, 0, 3, seed=50)
    assert img.mem.get(D.STATE + 4 * D.TTAG) == 7


def _f32b(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def test_the_record_floats_are_the_unpacks():
    """FILTER 2's record (design.REC_SH) as stock's unpack makes it from the 16-bit words (dnfw.waverider.frame
    RECORD_FIELDS: u = v / 32768, t = v x (1/32512 as a float), k = v / 25600 with one Newton step)"""
    f = L._f
    t_scale = L._fb(D.REC_SCALE_BITS)

    def t(k):
        return _f32b(f(float(k << 8) * t_scale))

    def u(v):
        return _f32b(f(v / 32768.0))

    def kt(k):
        v = float(k << 8)
        inv = L._fb(0x3823D70A)
        x = f(v * inv)
        r = f(f(f(x * 25600.0) - v) * inv)
        return _f32b(f(x - r))
    knobs = dict(freq=77.5, res=91, g=45, env=100, key=73, atk=11, dec=22, sus=33, rel=44, dly=55)
    img = L.Image()
    img.words(1, 0, {0: dict(SLOT, **knobs)})
    img.buffer(0, noise(2))
    L.run(img.mem)
    rec = {off: img.mem.get(D.REC_SH + off - D.REC_LO) for off in range(D.REC_LO, D.REC_HI, 4)}
    # (0x1F8 0x1FC, FRQ2 RES2's floats, unwritten since the second ANALOG filter went, 2026-12-20: SUS REL unread)
    want = {0x1C8: t(45), 0x1CC: u(int(77.5 * 256)), 0x1D0: u(91 << 8), 0x1EC: t(55), 0x1F0: t(11), 0x1F4: t(22),
            0x204: u(100 << 8), 0x208: kt(73)}
    assert {k: rec[k] for k in want} == want


def test_the_envelope_is_stocks_law_bit_for_bit():
    """every slot's envelope (ON or not) against live.Env over random knobs, triggers and gate offs"""
    r = random.Random(5)
    img = L.Image()
    envs = [L.Env() for _ in range(16)]
    last = (0, 0)
    for b in range(240):
        if b % 30 == 0:
            knobs = {s: dict(atk=r.choice([0, 1, 9, 13, 40, 127]), dec=r.randrange(128), sus=r.randrange(128),
                             rel=r.choice([0, 3, 52, 104, 127]), dly=r.choice([0, 1, 2, 18, 72]), rset=r.randrange(2))
                     for s in range(16)}
            img.words(0, 0, {s: dict(SLOT, **knobs[s]) for s in range(16)})     # (none ON: the envelopes run anyway)
        trig = sum(1 << s for s in range(16) if r.random() < 0.03)
        off = sum(1 << s for s in range(16) if r.random() < 0.03)
        img.masks(trig, off)
        L.run(img.mem)
        for s in range(16):                     # (wr_f2 takes the frame's masks a block late, as stock does)
            k = knobs[s]
            want = envs[s].step(bool(last[0] >> s & 1), bool(last[1] >> s & 1), k["atk"], k["dec"], k["sus"], k["rel"],
                                k["dly"], bool(k["rset"]))
            got = img.env_state(s)
            assert struct.pack("<f", got[0]) == struct.pack("<f", want) and got[1] == envs[s].stage, \
                (b, s, got, want, envs[s].stage)
        last = (trig, off)


def test_no_magic_runs_no_envelope():
    img = L.Image()
    img.words(0, 0, {0: dict(SLOT, atk=0, sus=127)}, magic=False)
    img.masks(1, 0)
    L.run(img.mem)
    img.masks(0, 0)
    L.run(img.mem)
    assert img.env_state(0) == (0.0, 0, 0)


def _tracks(img: L.Image, tracks) -> None:
    """the frame's slot map (design.TRACK_OF): slot s plays track tracks[s]"""
    for s, t in enumerate(tracks):
        a = D.FRAME + D.TRACK_OF + 2 * s
        sh = 16 if a & 2 else 0
        img.mem.put(a & ~3, (img.mem.get(a & ~3) & ~(0xFFFF << sh)) | t << sh)


def _first_on(tag_at, old_tag: int, gate_off_at=None, blocks: int = 40):
    """slot 0 (track 0, the frame's trigger at block 1): the block its envelope leaves its release, its words tagged
    OLD_TAG until block TAG_AT (None: never), then its own (1)"""
    img = L.Image()
    _tracks(img, [0] * 16)
    for b in range(blocks):
        tag = 1 if tag_at is not None and b >= tag_at else old_tag
        img.words(0, 0, {0: dict(SLOT, atk=0, sus=127, tag=tag)})
        img.masks(1 if b == 1 else 0, 1 if b == gate_off_at else 0)
        L.run(img.mem)
        if img.env_state(0)[1] != 0:
            return b
    return None


def test_a_trigger_waits_for_its_voices_own_words():
    """(2026-12-29, F2ATK) the envelope takes the frame's trigger a block late (block 2); words tagged with another track
    (16: a MIDI track's) hold it until the voice's own come, at most TRIG_WAIT blocks; untagged words take it at once; a
    gate off on a later block drops a held trigger"""
    assert _first_on(None, 0) == 2                      # untagged: as before the tags
    assert _first_on(0, 16) == 2                        # its own words in time
    assert _first_on(5, 16) == 5                        # three blocks late: taken with them
    assert _first_on(None, 16) == 2 + D.TRIG_WAIT       # never: taken when the wait runs out
    assert _first_on(6, 16, gate_off_at=3) is None      # the note ended before its words
    assert _first_on(3, 16, gate_off_at=1) == 3         # (a gate off in the trigger's own frame: kept)
    assert _first_on(2, D.TAG_NONE) == 2                # no track's words, then its own


def test_stock_index_rule():
    """a knob's index is stock's trunc(record float x 127): k for most knobs, k - 1 where the 1/32512 product rounds
    below k / 127"""
    assert all(L.index(k) in (k, k - 1) for k in range(128)) and L.index(0) == 0 and L.index(127) == 127


def _f32(xs):
    import struct
    return [struct.unpack("<f", struct.pack("<f", x))[0] for x in xs]
