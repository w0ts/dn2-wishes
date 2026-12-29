"""STRETCH's ALGO (2026-12-25, docs/design/sampling/stretch-capicola.md section 13): the word. The ColdFire's header (csrc/sampler/algo.h,
compiled for the host) and dnfw.sampler.machines agree on every word; the names, their order and the mark come from one table. What each
algorithm plays: test_sampler_stretch.py; the knob on the emulator: scripts/emu_algo.py."""

from __future__ import annotations

import ctypes
import pathlib
import re
import shutil
import subprocess

import pytest

from dnfw.sampler import machines as SM
from dnfw.waverider import pages

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_the_words():
    assert SM.ALGOS == ("SMOOTH", "BEATS", "PADS", "HITS", "ONSET")                       # (a stored value is a place here: new ones go last)
    assert [SM.algo_word(n) for n in SM.ALGOS] == [0x005B, 0x015B, 0x025B, 0x035B, 0x045B]
    assert SM.ALGO_MARK != SM.OCT_TAG, "an octave SLICE left in the slot is no algorithm"
    assert 0x4000 & 0xFF != SM.ALGO_MARK, "the record's default is SMOOTH"
    assert SM.PAGES["STRETCH"][2][:2] == (SM.ALGO_REC, "ALGO") and all(len(n) <= 7 for n in SM.ALGOS)


def test_the_coldfires_words_are_the_same(tmp_path):
    cc = shutil.which("cc") or shutil.which("gcc")
    if not cc:
        pytest.skip("no host C compiler")
    head = pages.smp_c_header()
    use = "\n".join(re.findall(r"^#define SMP_ALGO_\w+ .*$", head, re.M))
    src = tmp_path / "algo.c"
    src.write_text(f'{use}\n#include "{ROOT / "csrc/sampler/algo.h"}"\nstatic const char names[SMP_ALGO_N][8] = SMP_ALGO_NAMES;\n'
                   "int index_of(unsigned int w) { return (int)smp_algo_index(w); }\n"
                   "int step(unsigned int w, int m) { return smp_algo_step(w, m); }\n"
                   "const char *name(int k) { return names[k]; }\n")
    lib = tmp_path / "algo.so"
    subprocess.run([cc, "-shared", "-fPIC", "-Wall", "-Wextra", "-Werror", "-o", str(lib), str(src)], check=True)
    c = ctypes.CDLL(str(lib))
    c.name.restype = ctypes.c_char_p
    words = [SM.algo_word(n) for n in SM.ALGOS]
    assert [c.name(k).decode() for k in range(len(words))] == list(SM.ALGOS)
    for w in range(0x10000):
        k = words.index(w) if w in words else 0
        assert c.index_of(w) == k
        for move in (-2, -1, 1, 2):
            assert c.step(w, move) == words[max(0, min(len(words) - 1, k + move))]
