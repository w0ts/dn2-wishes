"""The preset browser's ENGINE list with lamps' wide machines in: the OTHER row (the gate's `engother` step).

    emu_eng_other.py --build BUILD.syx --snapshot SNAP --work DIR

The User (2026-12-20): third-party lamps' wide machines (a lamp whose owner is not Wishes' own 0x2000..0x2004; the
digikit lampised machines and the test lamp under 0x3F7F, later TERRAIN) are ONE entry, OTHER, in the ENGINE list, not
one a machine (csrc/presets/engfilt.c, docs/design/ui/engine-filter.md). On the ColdFire emulator with the build over
its UI snapshot, the UI running, from the SYN page, the list opened with the panel's keys each time (PRESET, YES, LEFT:
SORTING; DOWN x 4, YES: ENGINE):
  1. no wide machine in: the rows are the engines alone, no OTHER;
  2. one wide machine of a Wishes owner (0x2000) in: still no OTHER (Wishes' own lamps are not "other");
  3. the test lamp's two wide machines in (tools/dn2lamps.py pack-widetest, owner 0x3F7F; put in as lamps.c takes them
     and csrc/msel/mgenie.c mg_ready run, as at power-on): the OTHER row last, one row for both;
  4. the cursor onto OTHER, YES: OTHER alone ticked, the list rebuilt;
  5. stock's index made to hold library index 0 as a preset of the test lamp (byte 0xFE: owner 0x3F7F's), index 1 as one
     of an owner 0x2000..0x207F (byte 0xC0), index 2 left a stock preset: with OTHER ticked index 0 is kept, 1 and 2 not;
     and the screen after NO, NO (the preset list) is drawn for the record.
Every check prints PASS or FAIL; the last line is ENGINE OTHER OK or ENGINE OTHER FAILED. Exit 0 when every one passes.
"""

from __future__ import annotations

import argparse
import gc
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
import emu_long_keys as LK  # noqa: E402  (its taps, keys and rig)
import emu_mix_overview as MO  # noqa: E402
from emulib.panel import DOWN, LEFT, NO, YES  # noqa: E402

PRESET = LK.PRESET
LIB_SINGLE = 0x44648940                 # stock 1.12: the preset library (its index: 2048 entries of 36 B at +3628)
LIB_INDEX, LIB_STRIDE, LIB_MACHINE = 3628, 36, 32
LIB_GET = 0x4012D1CC                    # the library's vtable +28: machine(lib, slot), entry +32
SORT_TO_ENGINE = 4                      # SORTING: ADD TO PRESET POOL, SEL BANK, SORT, FILTER, ENGINE, SEARCH
WISHES_WORD = 0x80000000 | 0x2000 << 9 | 9   # a wide machine of Wishes' own lamp 0x2000 (none ships yet)
FACTS: dict[str, bool] = {}


def fact(what: str, ok: bool, detail: str = "") -> None:
    FACTS[what] = bool(ok)
    print(f"{'PASS' if ok else 'FAIL'}: {what}" + (f"  ({detail})" if detail and not ok else ""), flush=True)


def s32(v: int) -> int:
    return struct.unpack(">i", struct.pack(">I", v & 0xFFFFFFFF))[0]


def wide_in(r, lay: dict, descs: list[bytes], words: list[int], gen: int) -> None:
    """the wide machines WORDS in, as lamps.c leaves them (descriptions only for the test lamp's), then mg_ready"""
    m = r.m
    if descs:
        at, offs = 0, []
        for d in descs:
            offs.append(at + 1)
            at += len(d)
        m.write(lay["smp_lamps_d3pool"], b"".join(descs))
        m.write(lay["smp_wide_d3"], b"".join(struct.pack(">H", o) for o in offs))
    m.write(lay["smp_wide"], b"".join(struct.pack(">I", w) for w in words))
    m.write(lay["smp_wide_n"], struct.pack(">I", len(words)))
    m.write(lay["smp_wide_gen"], struct.pack(">I", gen))
    m.flush()
    if descs:
        MO.EM.guest(m, lay["mg_ready"])


def open_engine(r, name: str) -> None:
    """from the SYN page: PRESET, YES (the list), LEFT (SORTING), DOWN x 4, YES (ENGINE's list)"""
    LK.to_syn(r)
    LK.tap(r, PRESET, 60)
    r.ticks(200)
    LK.tap(r, YES, 60)
    r.ticks(200)
    LK.tap(r, LEFT, 60)
    r.ticks(100)
    for _ in range(SORT_TO_ENGINE):
        LK.tap(r, DOWN, 30)
    LK.tap(r, YES, 60)
    r.ticks(100)
    r.shot(name)


def leave(r) -> None:
    for _ in range(4):
        LK.tap(r, NO, 40)
    r.ticks(200)


def run(a, work: pathlib.Path, lay: dict) -> None:
    from emu_wide_sel import wide_descs
    r = LK.rig(a.build, a.snapshot, work, lay)
    m = r.m
    long_ = m.long
    n = s32(long_(lay["eng_n"]))
    other = n + 1                                     # engfilt.c ROW_OTHER (ROW_RIFT is n)
    engines = (1 << n) - 1
    lists0 = long_(lay["eng_lists"])

    open_engine(r, "e1_none")
    shown = long_(lay["eng_shown"])
    fact("1. ENGINE opened with the keys (eng_lists counted it)", long_(lay["eng_lists"]) == lists0 + 1)
    fact("1. no wide machine in: the engines' rows alone, no OTHER", shown == engines, f"{shown:#x}")
    leave(r)

    wide_in(r, lay, [], [WISHES_WORD], 1)
    open_engine(r, "e2_wishes")
    shown = long_(lay["eng_shown"])
    fact("2. a Wishes-owned wide machine alone: no OTHER", shown == engines, f"{shown:#x}")
    fact("2. eng_other_in() is 0", MO.EM.guest(m, lay["eng_other_in"]) == 0)
    leave(r)

    descs, words, names = wide_descs()
    fact("3. the test lamp's machines are owner 0x3F7F's", len(words) == 2
         and all((w & 0x7FFFFFFF) >> 9 == 0x3F7F for w in words), f"{[hex(w) for w in words]}")
    wide_in(r, lay, descs, words, 2)
    open_engine(r, "e3_other")
    shown = long_(lay["eng_shown"])
    fact(f"3. the test lamp in ({', '.join(names)}): one OTHER row, last", shown == engines | 1 << other, f"{shown:#x}")
    other_bits = [long_(lay["eng_other"] + 4 * k) for k in range(4)]
    fact("3. OTHER covers byte 0xFE (owner 0x3F7F) alone", other_bits == [0, 0, 0, 1 << (0x7E - 96)],
         f"{[hex(b) for b in other_bits]}")

    lib = long_(LIB_SINGLE)
    for slot, v in ((0, -2), (1, -64)):
        m.write(lib + LIB_INDEX + LIB_STRIDE * slot + LIB_MACHINE, struct.pack(">i", v))
    m.flush()
    got = [s32(MO.EM.guest(m, LIB_GET, lib, s)) for s in range(3)]
    fact("5. stock's index reads index 0 as -2 (0xFE), 1 as -64 (0xC0), 2 a stock machine", got[:2] == [-2, -64]
         and 0 <= got[2] < 64, f"{got}")

    tests0 = long_(lay["eng_tests"])
    for _ in range(other):
        LK.tap(r, DOWN, 30)
    LK.tap(r, YES, 60)
    r.ticks(200)
    r.shot("e4_ticked")
    mask = long_(lay["eng_mask"])
    fact("4. DOWN to OTHER, YES: OTHER alone ticked", mask == 1 << other, f"{mask:#x}")
    fact("4. the list rebuilt with the set on (eng_tests counted)", long_(lay["eng_tests"]) > tests0)
    keep = [MO.EM.guest(m, lay["eng_match"], lib, s) for s in range(3)]
    fact("5. with OTHER ticked: index 0 (the test lamp's) kept, 1 (0xC0, no such lamp in) and 2 (stock) not",
         keep == [1, 0, 0], f"{keep}")
    LK.tap(r, NO, 60)
    LK.tap(r, NO, 60)
    r.ticks(200)
    r.shot("e5_list")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, help="the build (.syx)")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    a = p.parse_args()
    from dnfw.mods import waverider as W
    lay = {**W.SPEC.get("c_text_symbols", {}), **W.SPEC.get("layout", {})}
    need = ["eng_n", "eng_lists", "eng_shown", "eng_other", "eng_other_in", "eng_mask", "eng_tests", "eng_match",
            "smp_wide", "smp_wide_n", "smp_wide_gen", "smp_wide_d3", "smp_lamps_d3pool", "mg_ready"]
    missing = [k for k in need if k not in lay]
    if missing:
        print(f"ENGINE OTHER FAILED: not in the layout: {missing}")
        return 1
    work = pathlib.Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    try:
        run(a, work, lay)
    except Exception as e:  # a guest fault or a harness error: the step fails with it
        fact(f"ran to the end ({type(e).__name__}: {e})", False)
    gc.collect()
    good = bool(FACTS) and all(FACTS.values())
    (work / "engother.json").write_text(json.dumps({"pass": good, "facts": FACTS}, indent=1))
    print("ENGINE OTHER OK" if good else "ENGINE OTHER FAILED")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
