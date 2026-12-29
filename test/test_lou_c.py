"""The genie memory planner (csrc/sampler/lou.c, plugins.md 10.9) on the host: test/lou_host.c drives it through random
libraries and track switches against a model of the DSP's checks (its header says which invariants). Built with the
constants dnfw.waverider.cpage passes, but a pool geometry of its own (dnfw.waverider.lou.blocks needs the stock image):
block A and B as measured on lamp-core (10,496 B and 7,168 B, plugins.md 10.9 4.), and a three-block one."""

from __future__ import annotations

import pathlib
import shutil
import subprocess

import pytest

from dnfw.waverider import loader as LD
from dnfw.waverider import lou
from dnfw.waverider import reloc as RL

ROOT = pathlib.Path(__file__).resolve().parent.parent
DRIVER = ROOT / "test" / "lou_host.c"

# lampdesc.BYTES (test_lampdesc3 holds it: lampdesc's module needs the machines, the MD image)
DESC_BYTES = 72

GEOMETRIES = {
    "ab": ((0x10000, 0x10000 + 10496), (0x20000, 0x20000 + 7168)),
    "abc": ((0x10000, 0x10000 + 6144), (0x20000, 0x20000 + 7168), (0x30000, 0x30000 + 20480)),
}


TAB = (0x40000, 0x40000 + 24576)            # the tables' room (csrc/sampler/lou_tab.h), larger than any block, as on the DSP


def _blk(pool) -> str:
    return "{" + ",".join(f"{{{lo:#x}u,{hi:#x}u}}" for lo, hi in pool or ((0, 0),)) + "}"


def defines(blocks, tab=TAB) -> list[str]:
    """cpage.compile_page's LOU_ / LD_ constants (the same names), with BLOCKS as the L2 pool"""
    d: dict[str, str] = {}
    for name in ("MAX_UNITS",):
        d["LD_" + name] = hex(getattr(LD, name)) + "u"
    for name in ("AREA", "REQ_MAGIC", "SEED", "LOAD", "UNLOAD", "SLOTS", "OPS_MAX", "HDR_WORDS", "PLACE_ALIGN",
                 "SPAN_ALIGN", "REQ_OFF", "INS_KEY", "W_INUSE", "MACH_ID", "MACH_SPAN", "ID_MASK", "PART_SHIFT", "PARTS_MAX", "KEY_PAGE",
                 "LAMP_SLOTS", "TAB_SLOT", "ALIAS", "ALIAS_KEY", "KEY_MASK", "AREA_OP", "AREA_BIG", "AW_WORDS_MASK", "AW_ALIGN_SHIFT", "AW_FALLBACK", "AW_KIND_SHIFT"):
        d["LOU_" + name] = hex(getattr(lou, name)) + "u"
    d["LOU_BLK"], d["LOU_BLOCKS"] = _blk(blocks), str(len(blocks))
    d["LOU_TAB_LO"], d["LOU_TAB_HI"] = (hex(v) + "u" for v in tab)
    for pname, pool in (("DDR", lou.DDR_POOL), ("L1", lou.L1_POOL)):
        d[f"LOU_{pname}_BLK"], d[f"LOU_{pname}_BLOCKS"] = _blk(pool), str(len(pool))
    for name in ("AREA_MAX", "A_L2", "A_DDR", "A_L1", "A_CONST", "VOICES", "ALIGN_LOG_MIN", "ALIGN_LOG_MAX"):
        d["LD_" + name] = hex(getattr(RL, name)) + "u"
    d["INS_DESC_BYTES"] = hex(DESC_BYTES) + "u"
    return [f"-D{k}={v}" for k, v in d.items()]


@pytest.fixture(scope="module", params=sorted(GEOMETRIES))
def exe(request, tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("clang") or shutil.which("gcc")
    if not cc:
        pytest.skip("no host C compiler")
    out = tmp_path_factory.mktemp("lou") / f"lou_host_{request.param}"
    r = subprocess.run([cc, "-O2", "-std=gnu11", "-Wall", "-Wextra", "-Werror", *defines(GEOMETRIES[request.param]),
                        str(DRIVER), "-o", str(out)], capture_output=True, text=True)
    if r.returncode:
        pytest.fail(r.stderr)
    return out


@pytest.mark.parametrize("seed", range(1, 13))             # (2026-12-19: 3 seeds of 100,000 switches before; now side by side)
def test_random_switches_keep_every_invariant(exe, seed):
    # (2026-12-24: 25,000 before; seed 9, and seed 6 with FILTER 2's right sides in DDR, meet their first shared area after 30,000)
    # (2026-12-28) 50,000 switches at least, and on until every path below was met (lou_host.c covered(), 200,000 at
    # most): ab's seed 7 meets its first shared area in L2 past 50,000 since the pools moved
    r = subprocess.run([str(exe), str(seed), "50000"], capture_output=True, text=True, timeout=1800)
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-2000:]
    assert " fails 0" in r.stdout
    assert " figures 0 " not in r.stdout and " shared 0 " not in r.stdout, "the meter's lamp space figure: never checked, or never with a shared area: " + r.stdout[-400:]
    assert " preview-wants 0 " not in r.stdout, "the preset list's preview never wanted a genie: " + r.stdout[-400:]
    # (2026-12-19) POOL FULL named machines, and was taken down when no track was refused them any more
    assert " named 0 " not in r.stdout and " taken-down 0 " not in r.stdout, r.stdout[-400:]
    assert " locked 0 " not in r.stdout, "no machine was held for a sound lock alone: " + r.stdout[-400:]
    # (2026-12-19, the tables' room) they left for lamps and came back, lamps went home and some had to stay
    for what in ("tab-out", "tab-back", "home", "stay", "in-tab", "last", "tab-checked"):
        assert f" {what} 0 " not in r.stdout, f"the tables' room: {what} never happened: " + r.stdout[-400:]
    # (2026-12-17, plan on change) plans were skipped, and every skipped one, run anyway, did nothing
    assert " skips 0 " not in r.stdout and " skip-bad 0 " in r.stdout, "plan on change: " + r.stdout[-400:]


def test_every_lamp_slot_held_a_genie_is_refused_and_said_not_left_silent(exe):
    """(2026-12-29, the DN2: 31 slots LIVE, TB-303 on T16 silent, wr_ld's REFUSED 0, no box seen) the 32nd genie: refused by
    the plan for want of a slot (lou_full, lou_unit_noslot: the LAMPS page's NO SLOT), POOL FULL said by name; a slot freed:
    it loads. A machine switched with every slot held waits for the slots its old genie leaves: placed, nothing said"""
    r = subprocess.run([str(exe), "slots"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and " fails 0" in r.stdout, r.stdout[-3000:] + r.stderr[-1000:]
