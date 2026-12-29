"""RIFT's own lamp in MACHINE SEL, with the panel's keys (2.0; docs/design/dsp-load/rift-lamp.md; the gate's `riftsel`
step), on the ColdFire emulator with the build over its UI snapshot, the UI running.

The class 3 descriptions of every RIFT machine of this build (loader.RIFT_UNITS) put in as csrc/sampler/lamps.c takes them
(the pool, their places, the count; test_lampdesc3 holds lamps.c's intake), then csrc/msel/mgenie.c mg_ready, as at power-on:
  1. before: no RIFT lamp (the lamps are the base's), the preset browser's ENGINE list has no RIFT row (mg3_rift_in), and
     track 1 on the first RIFT type shows "?" in its page's title;
  2. after: one lamp more, the last, named RIFT; the machines' rows are the list's last, all in it, none in MD's; stock's
     own list holds the same; mg3_rift_in is 1;
  3. MACHINE SEL opened on the first RIFT machine: DOWN the next, UP back, DOWN, YES: track 1 is on the second;
  4. its page's title is its whole name; the name MACHINE SEL draws is the whole name too (CONTOUR, not CONTUR);
  5. FUNC + UP from the RIFT lamp goes to the lamp before it (LAMPS is not there: no wide machine is in).
Every check prints PASS or FAIL; the last line is PASS or FAIL. Exit 0 when every check passes.

    python scripts/emu_rift_sel.py --build BUILD_DIR --snapshot SNAP --work DIR [--json OUT] [--snapshot-image IMG]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(HERE))

from emu_mgenie_sel import MSEL_ROW_TYPE, MSEL_VT, TYPE_AT, page_name      # noqa: E402
from emu_rift_knobs import run_menu                                         # noqa: E402

MSET_N = 4                                          # csrc/msel/mlamp.h struct ml_set: the lamps' count
KEYS = ("down", "up", "down")


def descs() -> tuple[list[int], list[str], list[bytes]]:
    """(types, whole names) of this build's RIFT machines in the menu's order, by type (mgenie.c mg_ready), and their
    descriptions in the lamp's"""
    from dnfw.rift import desc as RD
    from dnfw.waverider import lampdesc as LDS
    from dnfw.waverider import loader as LD
    ds = {n: RD.describe(n.lower()) for n in LD.RIFT_UNITS}
    names = sorted(ds, key=lambda n: ds[n].type)
    return [ds[n].type for n in names], names, [LDS.pack_machine3(RD.machine3(d)) for d in ds.values()]


def chunk_reader(spec: dict):
    """text_at(VA): the string at VA in the build's compiled C (its constants, never written), in either half of the
    C link (2026-12-28, layer A: the resident c_chunk, the cold c_cold_chunk)"""
    halves = [(c["load"], bytes.fromhex(c["code"])) for c in (spec.get(k) for k in ("c_chunk", "c_cold_chunk")) if c]

    def text_at(va: int) -> str:
        for load, code in halves:
            o = va - load
            if 0 <= o < len(code):
                return code[o:o + 16].split(b"\0")[0].decode("ascii", "replace")
        return f"? {va:#x}"
    return text_at


def steps(lay: dict, types: list[int], packed: list[bytes]) -> tuple[str, dict[str, list[str]]]:
    from dnfw.waverider import coldfire as CF
    labels: dict[str, list[str]] = {"mem": [], "call": [], "title": []}

    def mem(label: str, va: int, n: int) -> str:
        labels["mem"].append(label)
        return f"mem:{va:#x}:{n}"

    def call(label: str, what: str) -> str:
        labels["call"].append(label)
        return f"call:{what}"

    def row(label: str) -> str:                     # stock's row under its cursor
        return call(label, f"{MSEL_ROW_TYPE:#x}:view@{MSEL_VT:#x}")

    def title(label: str) -> str:
        labels["title"].append(label)
        return "title"

    def go(t: int) -> str:
        return f"poke:{TYPE_AT:#x}:{t:02x},poke:{lay['smp_overlay_dirty']:#x}:00000001,wait:6,tap:2,wait:30"
    offs, at = [], 0
    for d in packed:
        offs.append(at)
        at += len(d)
    s = ["wait:3", f"poke:{TYPE_AT:#x}:01,wait:4,tap:2,wait:6,func-src,wait:20,no,wait:20",                # stock's copy first
         go(types[0]), title("before"), mem("lamps before", lay["msel_mset"] + MSET_N, 4),
         call("rift in before", f"{lay['mg3_rift_in']:#x}"),
         f"poke:{lay['smp_lamps_d3pool']:#x}:{b''.join(packed).hex()}",
         f"poke:{lay['smp_lamps_d3at']:#x}:{''.join(f'{o:04x}' for o in offs)}",
         f"poke:{lay['smp_lamps_ndesc3']:#x}:{len(packed):08x}",
         call("ready", f"{lay['mg_ready']:#x}"), call("rift in after", f"{lay['mg3_rift_in']:#x}"),
         mem("lamps after", lay["msel_mset"] + MSET_N, 4), mem("lamp names", lay["msel_mlamp"], 4 * 16),
         mem("list end", lay["msel_list_end"], 4), mem("list", lay["msel_list"], 4 * CF.LIST_MAX),
         mem("stock vec", CF.LIST_VEC, 12), mem("lamp of", lay["msel_mlamp_of"], 96),
         *(mem(f"name {t}", lay["msel_mname"] + 4 * t, 4) for t in types),
         go(types[0]), "func-src,wait:20,png:open", row("open")]
    s += [f"{k},wait:8,{row(f'{k} {i}')},png:w{i}" for i, k in enumerate(KEYS)]
    s += ["yes,wait:20,types,no,wait:20", f"tap:2,wait:30,up,wait:8,up,wait:8,{title('picked')},png:page",
          "func-src,wait:20,func-up,wait:8", row("lamp up"), "png:lampup,no,wait:20"]
    return ",".join(s), labels


def judge(res: dict, labels: dict, lay: dict, types: list[int], names: list[str], text_at) -> tuple[dict[str, bool], dict]:
    from dnfw.waverider import coldfire as CF
    mem = dict(zip(labels["mem"], (v for k, v in res["memory"].items() if k.startswith("0x"))))
    call = dict(zip(labels["call"], (c["d0"] for c in res["direct_calls"])))
    title = dict(zip(labels["title"], (v for k, v in res["memory"].items() if k.startswith("title@"))))
    picked = res["memory"].get(next((k for k in res["memory"] if k.startswith("types@")), ""), [None])
    n = (int(mem["list end"], 16) - lay["msel_list"]) // 4
    lst = list(struct.unpack(f">{n}I", bytes.fromhex(mem["list"])[:4 * n]))
    begin, end, cap = struct.unpack(">3I", bytes.fromhex(mem["stock vec"]))
    lamp_of = bytes.fromhex(mem["lamp of"])
    before, after = int(mem["lamps before"], 16), int(mem["lamps after"], 16)
    base = len(CF.MACHINE_LAMPS)
    lamp_name = text_at(struct.unpack(">16I", bytes.fromhex(mem["lamp names"]))[after - 1])
    row_names = [text_at(int(mem[f"name {t}"], 16)) for t in types]
    last = CF.MACHINE_LAMPS[-1][1]
    facts = {
        "1. no RIFT machine in: no RIFT lamp, no RIFT row for ENGINE, the title \"?\"":
            before == base and call["rift in before"] == 0 and page_name(title["before"]).startswith("?"),
        "2. with them in: one lamp more, RIFT, the last": after == base + 1 and lamp_name == "RIFT" and call["rift in after"] == 1,
        "2. the machines are the list's last rows, all in it": lst[-len(types):] == types and {lamp_of[t] for t in types} == {after - 1},
        "2. stock's own list holds as many, inside its room": (end - begin) // 4 == n and cap - begin >= 4 * n,
        f"3. MACHINE SEL on {names[0]}; DOWN {names[1]}, UP back, DOWN again":
            [call.get(k) for k in ("open", "down 0", "up 1", "down 2")] == [types[0], types[1], types[0], types[1]],
        f"3. YES: track 1 on {names[1]}": picked[0] == types[1],
        f"4. its page's title is {names[1]!r}": page_name(title["picked"]) == names[1],
        f"4. MACHINE SEL's names are whole: {names}": row_names == names,
        "5. FUNC + UP from RIFT: the lamp before it": call["lamp up"] in last,
    }
    return facts, {"calls": call, "list": lst, "titles": title, "types": picked, "lamp": lamp_name, "names": row_names}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, help="a directory with the build's section_3_MAIN_OS.bin")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--isr-frame", type=int, default=75000)
    p.add_argument("--snapshot-image", default=None)
    p.add_argument("--python", default=sys.executable)
    a = p.parse_args()
    from dnfw.mods import waverider as W
    lay = {**W.SPEC.get("c_text_symbols", {}), **W.SPEC.get("layout", {})}
    types, names, packed = descs()
    text_at = chunk_reader(W.SPEC)
    pathlib.Path(a.work).mkdir(parents=True, exist_ok=True)
    text, labels = steps(lay, types, packed)
    extra = ["--isr-frame", str(a.isr_frame)] + (["--snapshot-image", a.snapshot_image] if a.snapshot_image else [])
    res = run_menu(a, text, "rift", extra)
    facts, detail = ({"the menu harness finished": False}, {}) if res is None else judge(res, labels, lay, types, names, text_at)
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
