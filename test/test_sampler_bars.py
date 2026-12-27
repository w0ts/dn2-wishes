"""2026-12-25: BARS 16 and 32 on STRETCH and REPITCH (docs/design/sampling/stretch-capicola.md section 12) in the DSP's model: 8's
value with a mark in the low byte. Every other word is what it was."""

from __future__ import annotations

import ctypes
import pathlib
import re
import shutil
import subprocess

import pytest

from dnfw.perc import machines as PM
from dnfw.perc.dsl import flt
from dnfw.sampler import live as SL
from dnfw.sampler import machines as SM
from dnfw.sampler import program as P
from dnfw.waverider import pages

ROOT = pathlib.Path(__file__).resolve().parents[1]
NAMES = ("WERP", "STRETCH", "REPITCH")
WORDS = (0x0000, 0x32A5, 0x3E5B, 0x3FA5, 0x0C00, 0x0D00, 0x2600, 0x3200, 0x3EFF, 0x3F00, 0x4AA5, 0x4B00, 0x4B40, 0x4BA4, 0x4BA5, 0x4BA6, 0x4B5A, 0x4B5B, 0x4B5C, 0x4C00, 0x4CA5,
         0x5200, 0x645B, 0x6400)


def bars_before(word):
    """the bars of an older build: the high byte alone"""
    v = word >> 8
    return 1 if v < 13 else 2 if v < 38 else 4 if v < 63 else 8


def speed(name, word, frames=48000, bpm=120, t=0):
    """the source frames an output sample the DSP makes of BARS' WORD on machine NAME's voice T"""
    h = SL.Harness(t, samples=[[0.1] * frames], rates=[1.0])
    h.defaults()
    h.set(SM.PLAY_REC, 127)
    h.set(SM.STRT_REC, 0)
    h.set(SM.LEN_REC, 127)
    h.set_word(SM.BARS_REC, word)
    a = (PM.FRAME + P.TEMPO_OFFSET) & ~3
    h.mem.put(a, h.mem.get(a) & 0xFFFF0000 | bpm * 120)
    h.block(SM.TYPE_OF[name], 60.0, True)
    return h, flt(h.mem.get(h.L.C["sr"]))


@pytest.mark.parametrize("name", NAMES)
def test_only_marked_words_are_new_and_an_older_build_plays_them_as_8(name):
    for word in range(0x6500):
        was, now = bars_before(word), SM.bars_of(word, name)
        if name != "WERP" and was == 8 and word & 0xFF in (0xA5, 0x5B):
            assert now == {0xA5: 16, 0x5B: 32}[word & 0xFF]
        else:
            assert now == was, f"{word:#06x}"


@pytest.mark.parametrize("t", (0, 5))
@pytest.mark.parametrize("name", NAMES)
def test_the_dsp_plays_a_words_bars(name, t):
    for word in WORDS:
        h, sr = speed(name, word, t=t)
        want = 48000 / (SM.bars_of(word, name) * 96000)
        assert sr == pytest.approx(want, rel=1e-5), f"{word:#06x}"


def test_werps_segments_of_a_marked_word_are_8_bars():
    for word in SM.BARS_WORDS:
        a, b = speed("WERP", word)[0], speed("WERP", 0x4B00)[0]
        for cell in ("b", "nseg", "nin", "nout"):
            assert a.mem.get(a.L.C[cell]) == b.mem.get(b.L.C[cell]), cell


def test_a_16_bar_loop_at_its_tempo():
    """1,559,082 frames over 16 bars at 120 BPM (1,536,000 samples): 1.015, where 8 bars played it at 2.03"""
    want = 1559082 / 1536000
    for name in SM.BARS_LONG_ON:
        assert speed(name, 0x4BA5, 1559082)[1] == pytest.approx(want, rel=1e-5)
        assert speed(name, 0x4B00, 1559082)[1] == pytest.approx(2 * want, rel=1e-5)
        assert speed(name, 0x4B5B, 1559082)[1] == pytest.approx(want / 2, rel=1e-5)


def test_the_marks_are_no_word_a_knob_or_a_host_makes():
    assert SM.BARS_WORDS == (0x4BA5, 0x4B5B)
    for word in SM.BARS_WORDS:
        assert word & 1 and word & 0xFF not in (0x55, 0xAA)        # an NRPN's 14 bits are even; a third of a unit


@pytest.fixture(scope="module")
def C(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if cc is None:
        pytest.fail("no host C compiler")
    d = tmp_path_factory.mktemp("bars")
    defs = "\n".join(re.findall(r"#define SMP_(?:BARS_TOP|BARS_MARK16|BARS_MARK32|STRETCH_TYPE) .*", pages.smp_c_header()))
    (d / "b.c").write_text(f"{defs}\n#include \"{ROOT / 'csrc/sampler/bars.h'}\"\n"
                           "int index_of(unsigned w, int ty) { return smp_bars_index(w, ty); }\n"
                           "int longer(int k) { return smp_bars_long(k); }\n")
    r = subprocess.run([cc, "-shared", "-fPIC", "-O1", "-std=gnu11", "-Wall", "-Wextra", "-Werror", str(d / "b.c"),
                        "-o", str(d / "b.so")], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return ctypes.CDLL(str(d / "b.so"))


@pytest.mark.parametrize("name", NAMES)
def test_the_coldfire_reads_every_word_as_the_dsp(C, name):
    ty = SM.TYPE_OF[name]
    assert all(1 << C.index_of(w, ty) == SM.bars_of(w, name) for w in range(0x8000))


def test_the_coldfire_writes_the_marked_words(C):
    assert (C.longer(4), C.longer(5)) == SM.BARS_WORDS
