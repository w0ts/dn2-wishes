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


def test_erase_never_names_the_library():
    # 2026-11-28, and the User's rule of 2026-12-10 (ERASE THIS FIRMWARE'S DATA): the library is the shared samples,
    # only Multitone's root erases it; erase.c's own bounds name no library range (test_erase_regions.py: every job)
    jobs = E[E.index("static void er_job("):E.index("static int er_inside(")]
    inside = E[E.index("static int er_inside("):E.index("/* -- the cells' look")]
    for part in (jobs, inside):                 # no job and no bound names the library or its ceiling
        assert "LIB_" not in part and "smp_lib_ceil" not in part
    # the ceiling still bounds what uses it: ERASE ALL MOD DATA's library span ends at it (eraseall.c, base 1)
    A = (pathlib.Path(__file__).resolve().parents[1] / "csrc" / "sampler" / "eraseall.c").read_text()
    assert "base == 1u ? smp_lib_ceil()" in A
