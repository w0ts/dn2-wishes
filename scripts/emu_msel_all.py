"""MACHINE SEL with every lamp kind in at once (2.0; the gate's `mselall` step), on the ColdFire emulator with the build
over its UI snapshot, the UI running: the User's DN2 on 2026-12-20 (8 lamps: the md lamp with TRX-SD, the wishes and
dn2mk2 lamps, RIFT's machines, four wide machines) "cannot go past MONOMACHINE".

Stock's copy of the list is made first (MACHINE SEL opened and shut on a stock type, as the DN2's UI does before the lamps
are read). Then the descriptions go in as csrc/sampler/lamps.c takes them: the class 2 ones (MACHINEDRUM, TRX-SD, our
engines: emu_mgenie_sel's), every RIFT machine's class 3 one (emu_rift_sel's) and four wide machines (CONTOUR's page, as
tools/dn2lamps.py pack_widetest, on the wide test owner), and csrc/msel/mgenie.c mg_ready runs, as at power-on:
  1. the list holds them all: RIFT's and the wide machines' lamps are in (seven lamps), stock's own copy is the same;
  2. MACHINE SEL up on MACHINEDRUM (5) BEFORE the lamps join and kept up while they do: DOWN, again and again, puts stock's cursor on every row after it, in the
     list's order (MONOMACHINE, TRX-SD, each RIFT machine, each wide machine), the drawn row the same after each key;
  3. FUNC + DOWN from the first lamp's row walks lamp by lamp to the last lamp (OTHER), and its row is stock's too;
  5. (2.1, the User 2026-12-26) on each of those screens the highlighted machine (each lamp's first row) shows "MAX n"
     right-aligned on its bar exactly when the DN2's count of it is under 16 (dnfw.load.voices, msel.machine_stars):
     the bar's pixels from msel.max_x(n) to RX1 - 1 hold its text, and a machine of 16 has none there.
Every check prints PASS or FAIL; the last line is PASS or FAIL. Exit 0 when every check passes.

    python scripts/emu_msel_all.py --build BUILD_DIR --snapshot SNAP --work DIR [--json OUT]
"""

from __future__ import annotations

import argparse
import dataclasses
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

_MGS = importlib.import_module("emu_mgenie_sel")                 # the sibling harnesses, after the path setup
MSEL_CURSOR, MSEL_ROW_TYPE, MSEL_VT, TYPE_AT = _MGS.MSEL_CURSOR, _MGS.MSEL_ROW_TYPE, _MGS.MSEL_VT, _MGS.TYPE_AT
run_menu = importlib.import_module("emu_rift_knobs").run_menu
rift_descs = importlib.import_module("emu_rift_sel").descs

MSET_N = 4                                          # csrc/msel/mlamp.h struct ml_set: the lamps' count
WIDE_MACHINES = (1, 2, 3, 300)                      # four wide machines of the test owner (the DN2's digikit lamp has four)
V_ROWS = 388                                        # csrc/msel/msel.c: stock's rows (begin, end), 8 bytes each
MD_TYPE = 5
REST_WAIT, REST_N = 120, 4                          # (M instructions) past LIVE SELECT's rest (250 ms): each row previewed


def class2() -> bytes:
    from dnfw.waverider import lampdesc as LDS
    return b"".join(LDS.pack_machine(x) for x in (*LDS.md_lamp_machines(), *LDS.syn_lamp_machines()))


def wide_descs() -> tuple[list[bytes], list[int]]:
    """four wide machines as lamps.c keeps them (their class 3 descriptions, their machine words)"""
    import dn2lamps
    from dnfw.engines.machines import WIDE_FIRST
    from dnfw.rift import desc as RD
    from dnfw.waverider import lamp as L
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    d = next(x for x in RD.all_descs() if x.type == LD.RIFT_TYPE["CONTOUR"])
    entries = []
    for k, m in enumerate(WIDE_MACHINES):
        base = RD.machine3(d)
        page = dataclasses.replace(base, type=WIDE_FIRST, name=f"WIDE{k + 1}", short=f"WD{k + 1}",
                                   knobs=LDS.knobs_on_wide(base.knobs))
        entries += LDS.wide_entries(LD.wide_lamp_record(LD.unit_index("CONTOUR")), page, dn2lamps.WIDE_TEST_OWNER, m, k)
    f = dn2lamps.packed(L.Lamp(id="widetest", name="WIDE TEST", base_key=L.base_key(), entries=tuple(entries)))
    descs: list[bytes] = []
    wide = L.Wide()
    _lib, st = L.library([(f, 0)], L.base_key(), L.room(0), descs=descs, lib_at=LD.lib_ddr(), wide=wide)
    assert st[0].state == L.LS_OK and len(descs) == len(wide) == len(WIDE_MACHINES), (st, len(descs))
    return descs, list(wide)


def steps(lay: dict, walk_n: int, lamps_n: int) -> tuple[str, dict[str, list[str]]]:
    from dnfw.waverider import coldfire as CF
    labels: dict[str, list[str]] = {"mem": [], "call": []}

    def mem(label: str, va: int, n: int) -> str:
        labels["mem"].append(label)
        return f"mem:{va:#x}:{n}"

    def row(label: str) -> str:                     # the view's cursor and rows, and stock's row under the cursor
        labels["call"].append(label)
        labels["mem"] += [f"{label} cursor", f"{label} rows"]
        return (f"view:{MSEL_VT:#x}:{MSEL_CURSOR}:4,view:{MSEL_VT:#x}:{V_ROWS}:8,"
                f"call:{MSEL_ROW_TYPE:#x}:view@{MSEL_VT:#x}")

    def call(label: str, va: int) -> str:            # a routine entered (its d0 kept with the rows' in order)
        labels["call"].append(label)
        return f"call:{va:#x}"

    def go(t: int) -> str:
        return f"poke:{TYPE_AT:#x}:{t:02x},poke:{lay['smp_overlay_dirty']:#x}:00000001,wait:6,tap:2,wait:30"
    _types, _names, rift = rift_descs()
    wide, words = wide_descs()
    c2 = class2()
    pool = b"".join(rift) + b"".join(wide)
    at, rift_at, wide_at = 0, [], []
    for d in rift:
        rift_at.append(at)
        at += len(d)
    for d in wide:
        wide_at.append(at + 1)
        at += len(d)
    s = ["wait:3", f"poke:{TYPE_AT:#x}:01,wait:4,tap:2,wait:6,func-src,wait:20,no,wait:20",                # stock's copy first
         go(MD_TYPE), "func-src,wait:20,png:early", row("early"),     # MACHINE SEL up before the lamps are read
         f"poke:{lay['smp_lamps_desc']:#x}:{c2.hex()}", f"poke:{lay['smp_lamps_ndesc']:#x}:{c2_count():08x}",
         f"poke:{lay['smp_lamps_d3pool']:#x}:{pool.hex()}",
         f"poke:{lay['smp_lamps_d3at']:#x}:{''.join(f'{o:04x}' for o in rift_at)}",
         f"poke:{lay['smp_lamps_ndesc3']:#x}:{len(rift):08x}",
         f"poke:{lay['smp_wide_d3']:#x}:{''.join(f'{o:04x}' for o in wide_at)}",
         f"poke:{lay['smp_wide']:#x}:{''.join(f'{w:08x}' for w in words)}",
         f"poke:{lay['smp_wide_n']:#x}:{len(words):08x}", f"poke:{lay['smp_wide_gen']:#x}:00000001",
         call("ready", lay["mg_ready"]),                               # ... and they join while it stays up
         mem("lamps", lay["msel_mset"] + MSET_N, 4), mem("list end", lay["msel_list_end"], 4),
         mem("list", lay["msel_list"], 4 * CF.LIST_MAX), mem("stock vec", CF.LIST_VEC, 12),
         "wait:20,png:joined", row("joined")]
    s += [f"down,wait:8,{row(f'down {i}')},png:d{i}" for i in range(walk_n)]
    s += ["no,wait:20", go(6), "func-src,wait:20", row("rest open")]          # LIVE SELECT: the cursor rests on each row
    s += [f"down,wait:{REST_WAIT},{row(f'rest {i}')},png:r{i}" for i in range(REST_N)]
    s += ["no,wait:20", go(0), "func-src,wait:20", row("lamp 0")]
    s += [f"func-down,wait:8,{row(f'lamp {i + 1}')},png:l{i + 1}" for i in range(lamps_n)]
    s += ["no,wait:20"]
    return ",".join(s), labels


def c2_count() -> int:
    from dnfw.waverider import lampdesc as LDS
    return len(LDS.md_lamp_machines()) + len(LDS.syn_lamp_machines())


def judge(lay: dict, res: dict, labels: dict, walk_n: int, lamps_n: int) -> tuple[dict[str, bool], dict]:
    reads = [v for k, v in res["memory"].items() if k.startswith(("0x", "view"))]
    mem = dict(zip(labels["mem"], reads))
    call = dict(zip(labels["call"], (c["d0"] for c in res["direct_calls"])))
    n = (int(mem["list end"], 16) - lay["msel_list"]) // 4
    lst = list(struct.unpack(f">{n}I", bytes.fromhex(mem["list"])[:4 * n]))
    from dnfw.waverider import coldfire as CF
    begin, end, _cap = struct.unpack(">3I", bytes.fromhex(mem["stock vec"]))
    copy_n = (end - begin) // 4
    after = lst[lst.index(MD_TYPE) + 1:] if MD_TYPE in lst else []
    walk = [call.get(f"down {i}") for i in range(walk_n)]
    lamp_rows = [call.get(f"lamp {i}") for i in range(lamps_n + 1)]
    moved = walk[next((i for i, t in enumerate(walk) if t != MD_TYPE), len(walk)):]   # (a key the opening's poll took)

    def rows_n(label: str) -> int | None:
        h = mem.get(f"{label} rows")
        if not h:
            return None
        b, e = struct.unpack(">2I", bytes.fromhex(h)[:8])
        return (e - b) // 8
    facts = {
        f"1. {lamps_n} lamps in (RIFT and OTHER joined)": int(mem["lamps"], 16) == lamps_n,
        "1. stock's copy of the list holds the list (as many)": copy_n == n,
        f"2. MACHINE SEL up while the lamps join: DOWN from MACHINEDRUM walks every row after it ({len(after)} rows)": bool(after) and moved[:len(after)] == after,
        "3. FUNC + DOWN reaches the last lamp (OTHER), its first row": bool(lst) and lst[-len(WIDE_MACHINES)] in lamp_rows,
    }
    rest = [call.get(f"rest {i}") for i in range(REST_N)]
    mono = lst.index(6) if 6 in lst else -1
    facts[f"4. resting on each row from MONOMACHINE (LIVE SELECT previews it), DOWN still walks on ({REST_N} rows)"] = (
        mono >= 0 and rest == lst[mono + 1:mono + 1 + REST_N])
    keys = ("early", "joined", f"down {walk_n - 1}", "rest open", *(f"rest {i}" for i in range(REST_N)))
    detail = {"list": lst, "walk": walk, "rest walk": rest, "rest open": call.get("rest open"), "want": after, "lamp walk": lamp_rows, "copy n": copy_n, "lamps": mem["lamps"],
              "stock rows": {k: rows_n(k) for k in keys}, "cursor": {k: mem.get(f"{k} cursor") for k in keys},
              "list room": CF.LIST_MAX}
    return facts, detail


def max_facts(work: pathlib.Path, lamp_rows: list) -> dict[str, bool]:
    """fact 5: "MAX n" on the bar of each lamp's first row (the cursor's, y msel.LAMP_TOP: inverted text, dark pixels on the
    lit bar) exactly when msel_mstar holds 1..15 for it; screens l1.. of the FUNC + DOWN walk"""
    from PIL import Image
    from dnfw.waverider import msel as MS
    star = MS.machine_stars()
    y0, x1 = MS.LAMP_TOP, MS.ENTRY_X[1] - 1
    out = {}
    for i, t in enumerate(lamp_rows[1:], 1):
        png = work / "png_mselall" / f"l{i}.png"
        if t is None or not 0 <= t < 64 or not png.exists():
            continue
        im = Image.open(png).convert("L")
        sc = im.width // 128

        def dark(x: int, y: int, im=im, sc=sc) -> bool:
            return im.getpixel((x * sc + sc // 2, y * sc + sc // 2)) < 128
        n = star.get(t, 0)
        want = 0 < n < 16
        x0 = MS.max_x(n) if want else MS.max_x(10)
        inked = sum(dark(x, y) for y in range(y0, y0 + 5) for x in range(x0, x1 + 1))
        lit_left = all(not dark(x, y0 - 1) for x in range(x0, x1 + 1))                # the bar's row above the text
        out[f"5. lamp {i}'s first row (type {t}): " + (f"MAX {n} on its bar" if want else "nothing at the bar's right")] = (
            lit_left and (inked > 0) == want)
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, help="a directory with the build's section_3_MAIN_OS.bin")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--isr-frame", type=int, default=75000)
    p.add_argument("--python", default=sys.executable)
    a = p.parse_args()
    from dnfw.mods import waverider as W
    from dnfw.waverider import coldfire as CF
    from dnfw.waverider import loader as LD
    lay = {**W.SPEC.get("c_text_symbols", {}), **W.SPEC.get("layout", {})}
    lamps_n = len(CF.MACHINE_LAMPS) + 2
    walk_n = 2 + 1 + len(LD.RIFT_UNITS) + len(WIDE_MACHINES)   # MONOMACHINE, TRX-SD, RIFT's, the wide ones
    pathlib.Path(a.work).mkdir(parents=True, exist_ok=True)
    text, labels = steps(lay, walk_n, lamps_n)
    res = run_menu(a, text, "mselall", ["--isr-frame", str(a.isr_frame)])
    facts, detail = ({"the menu harness finished": False}, {}) if res is None else judge(lay, res, labels, walk_n, lamps_n)
    if res is not None:
        mf = max_facts(pathlib.Path(a.work), detail.get("lamp walk", []))
        facts.update(mf or {"5. a lamp's first row read for MAX n": False})
    for k, v in facts.items():
        print(f"{'PASS' if v else 'FAIL'}: {k}")
    good = all(facts.values())
    print(json.dumps(detail))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": good, "facts": facts, "detail": detail}, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
