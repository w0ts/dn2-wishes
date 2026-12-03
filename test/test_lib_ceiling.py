"""The library ceiling (csrc/sampler/lib.c, 2026-11-25) is Multitone's (the registry's CEIL, spec/data-rule.md 2):
the same reserve and rounding, and every place the library could place or write a sample bounded by it."""

from __future__ import annotations

import pathlib
import re

from dnfw.multitone import registry as R

C = (pathlib.Path(__file__).resolve().parents[1] / "csrc" / "sampler" / "lib.c").read_text()
E = (pathlib.Path(__file__).resolve().parents[1] / "csrc" / "sampler" / "erase.c").read_text()


def const(name: str) -> int:
    return int(re.search(rf"#define {name} (0x[0-9A-Fa-f]+)u", C).group(1), 16)


def ceil_c(sectors: int) -> int:
    """lib.c's smp_lib_ceil, as written"""
    lib_data = 0x700000 + 1 + 256 + 4
    if sectors <= lib_data + const("LIB_TOP_RESERVE") + const("LIB_CEIL_ALIGN"):
        return lib_data
    return (sectors - const("LIB_TOP_RESERVE")) & ~(const("LIB_CEIL_ALIGN") - 1)


def test_the_constants_are_the_registrys():
    assert const("LIB_TOP_RESERVE") == R.TOP_RESERVE and const("LIB_CEIL_ALIGN") == R.CEIL_ALIGN


def test_the_ceiling_on_every_known_device():
    for sectors in R.DEVICE_SIZES:
        assert ceil_c(sectors) == R.ceiling(sectors)


def test_new_samples_and_writes_stop_at_the_ceiling():
    assert "u32 top = smp_lib_ceil();" in C and "return cand < top && sectors <= top - cand ? cand : 0;" in C
    assert "!lib_in_to(sector, bytes, smp_lib_ceil())" in C          # lib_wr
    assert "return lib_in_to(sector, bytes, BLK_SECTORS);" in C      # reads: to the device's end


def test_erase_stops_at_the_ceiling():
    assert "u32 end = smp_lib_ceil();" in E
    assert "if (s >= LIB_SECTOR && s + n <= smp_lib_ceil())" in E
