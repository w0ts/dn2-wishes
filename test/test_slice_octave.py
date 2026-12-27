"""SLICE's and GRID's OCT (2026-12-25, docs/design/sampling/sampler.md): the note that plays the first slice. The DSP's
model (dnfw.sampler.program), the ColdFire's header (csrc/sampler/slice_octave.h, compiled for the host) and
dnfw.sampler.machines agree on every word; a word the knob did not write changes nothing."""

from __future__ import annotations

import ctypes
import functools
import pathlib
import re
import shutil
import subprocess

import pytest

from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.waverider import pages

ROOT = pathlib.Path(__file__).resolve().parents[1]
GRID, SLICE = SM.TYPE_OF["GRID"], SM.TYPE_OF["SLICE"]
LEFTOVERS = (0x4000, 0x0000, 0x7F00, 0x2400, 0x3000, 0x4080, 0x24A4, 0x24A6, 0x7FFF)      # words the knob never writes


def _voice(mtype, n, note, slce=0, word=None, blocks=5, late=None):
    """the output of a note on BEAT in N slices (GRID: 4..64), OCT's record at WORD (LATE: only from that block on)"""
    beat = len(SL.test_samples()[3])
    table = [(beat * k // n, beat * (k + 1) // n, beat * k // n) for k in range(n)]
    h = SL.Harness(0, slices=[(), (), (), table])
    h.defaults()
    h.set_word(SM.OCT_REC, 0x4000)
    h.set(SM.SAMP_REC, 4)
    h.set(SM.SLICE_REC, slce)
    if mtype == GRID:
        h.set(SM.GRID_REC, 24 * SM.GRIDS.index(n))
    out = []
    for b in range(blocks):
        if word is not None and b == (late or 0):
            h.set_word(SM.OCT_REC, word)
        out += h.block(mtype, float(note), b == 1)
    return tuple(out)


@functools.lru_cache(maxsize=None)
def _cell(mtype, n, k):
    """slice K (from 0) by SLCE's own number: what a note that picks it must give, sample for sample"""
    return _voice(mtype, n, 60, slce=127 if k == 63 else 2 * (k + 1))


def _raw(k):
    return 127 if k == 63 else 2 * (k + 1)


def test_the_words():
    assert [SM.oct_base(SM.oct_word(o)) for o in range(11)] == [12 * o for o in range(11)]
    assert SM.oct_word(-1) == SM.oct_word(0) and SM.oct_word(11) == SM.oct_word(10)
    assert all(SM.oct_base(w) == SM.SLICE_NOTE_BASE == 24 for w in LEFTOVERS)
    assert SM.oct_base(0x7F00 | SM.OCT_TAG) == SM.OCT_TOP


@pytest.mark.parametrize("mtype,n", [(SLICE, 1), (SLICE, 3), (SLICE, 7), (SLICE, 64), (GRID, 4), (GRID, 16), (GRID, 64)])
def test_the_note_picks_the_slice_from_the_base(mtype, n):
    for octave in (0, 2, 5, 10):
        base = 12 * octave
        for note in sorted({0, base - 1, base, base + 1, base + n - 1, base + n, 127} & set(range(128))):
            got = _voice(mtype, n, note, word=SM.oct_word(octave))
            assert got == _voice(mtype, n, 60, slce=_raw((note - base) % n)), (octave, note)


def test_a_word_the_knob_did_not_write_is_the_base_as_before():
    for mtype, n in ((SLICE, 7), (GRID, 16)):
        for note in (0, 23, 24, 60, 127):
            want = _voice(mtype, n, 60, slce=_raw((note - 24) % n))
            for w in LEFTOVERS:
                assert _voice(mtype, n, note, word=w) == want, (mtype, note, hex(w))


def test_a_fixed_slice_and_the_other_machines_do_not_read_it():
    for w in (SM.oct_word(0), SM.oct_word(7)):
        assert _voice(SLICE, 7, 60, slce=6, word=w) == _voice(SLICE, 7, 60, slce=6)
        for name in ("ONESHOT", "STRETCH", "REPITCH", "WERP"):
            t = SM.TYPE_OF[name]
            assert _voice(t, 7, 60, word=w) == _voice(t, 7, 60), name


def test_a_lock_that_comes_a_block_late_is_taken():
    # as SLCE's (test_sampler_relatch): the note again, on the right slice
    on = _voice(SLICE, 7, 60, word=SM.oct_word(5), blocks=8)
    late = _voice(SLICE, 7, 60, word=SM.oct_word(5), blocks=8, late=2)
    plain = _voice(SLICE, 7, 60, blocks=8)
    assert on != plain
    assert late[4 * 32:] == on[3 * 32:-32]
    # ... and a leftover coming late is no change
    assert _voice(SLICE, 7, 60, word=0x2400, blocks=8, late=2) == plain


def test_the_page():
    for name in ("SLICE", "GRID"):
        assert SM.PAGES[name][2] == (SM.OCT_REC, "OCT", "Base Octave")
        assert pages.smp_named(name)[SM.OCT_REC] == ("Base Octave", "OCT")
    others = {n: [(s, l) for r, s, l in p if r == SM.OCT_REC] for n, p in SM.PAGES.items() if n not in ("SLICE", "GRID")}
    assert {n: x for n, x in others.items() if x} == {"STRETCH": [("ALGO", "Algorithm")]}     # (another mark: test_stretch_algo.py)
    assert SM.OCT_TAG != SM.ALGO_MARK
    assert SM.RECORDS[SM.OCT_REC] == (48, 0, 127)
    assert [r for r, v in SM.RECORDS.items() if v[0] == 48] == [SM.OCT_REC]


@pytest.fixture(scope="module")
def C(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    d = tmp_path_factory.mktemp("oct")
    defs = "\n".join(re.findall(r"#define SMP_(?:OCT_TAG|OCT_TOP|SLICE_BASE) .*", pages.smp_c_header()))
    (d / "o.c").write_text(f"{defs}\n#include \"{ROOT / 'csrc/sampler/slice_octave.h'}\"\n"
                           "int base(unsigned w) { return smp_oct_base(w); }\n"
                           "unsigned step(unsigned w, int d) { return smp_oct_step(smp_oct_base(w), d); }\n"
                           "int note(int b, int i, int n) { return smp_oct_note(b, i, n); }\n")
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", str(d / "o.c"),
                        "-o", str(d / "o.so")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return ctypes.CDLL(str(d / "o.so"))


def test_the_coldfire_reads_every_word_as_the_dsp(C):
    assert all(C.base(w) == SM.oct_base(w) for w in range(0x10000))


def test_the_knob_steps_an_octave_and_stops_at_the_ends(C):
    w = 0x4000                                   # never turned: today's base
    up = []
    for _ in range(10):
        w = C.step(w, 1)
        up.append(w)
    assert up == [SM.oct_word(o) for o in (3, 4, 5, 6, 7, 8, 9, 10, 10, 10)]
    w, down = 0x4000, []
    for _ in range(4):
        w = C.step(w, -1)
        down.append(w)
    assert down == [SM.oct_word(o) for o in (1, 0, 0, 0)]


def test_the_keyboards_keys_play_their_slices(C):
    for octave in range(11):
        for n in range(1, 65):
            for idx in range(n):
                note = C.note(12 * octave, idx, n)
                assert 0 <= note <= 127 and (note - 12 * octave) % n == idx
                assert note == 12 * octave + idx or 12 * octave + idx > 127
