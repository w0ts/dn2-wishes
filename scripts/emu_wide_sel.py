"""A lamp's wide machines in MACHINE SEL, with the panel's keys (2.0; docs/design/dsp-load/wide-types-adoption.md step 5; the
gate's `widesel` step), on the ColdFire emulator with the build over its UI snapshot, the UI running.

Two machines of the test lamp (tools/dn2lamps.py pack-widetest: WIDE1, WIDE2, CONTOUR's page) put in as csrc/sampler/lamps.c
takes them (the description pool, the slots' words and descriptions, the count and the generation; test_lampdesc3 and the
link16 step hold lamps.c's intake itself), then csrc/msel/mgenie.c mg_ready run, as at power-on:
  1. with no wide machine in: no OTHER lamp (the lamps drawn are the base's), track 1 on 64 shows "?";
  2. with them in: their rows are the list's last two, in the OTHER lamp, the last; stock's own list holds the same;
  3. track 1 on 64, MACHINE SEL opened: stock's cursor row is 64; DOWN 65, DOWN again stays or wraps as stock's does, UP back
     on 64, DOWN, YES: track 1's type is 65 (stock's commit);
  4. the SYN page's title is the machine's name ("WIDE2");
  5. its page: knobs A and B pushed and turned move their records' words in the sound and no other word;
  6. the control: track 1 back on ANALOG 2, knob B moves a word.
Every check prints PASS or FAIL; the last line is PASS or FAIL. Exit 0 when every check passes.

    python scripts/emu_wide_sel.py --build BUILD_DIR --snapshot SNAP --work DIR [--json OUT]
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
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(HERE))

from emu_mgenie_sel import MSEL_ROW_TYPE, MSEL_VT, TYPE_AT, page_name      # noqa: E402
from emu_rift_knobs import SOUND, TURN, VALUES, VALUES_N, knob_table, moved, run_menu   # noqa: E402

KNOBS = (0, 1)                                      # encoders A and B of page 1
MSET_N = 4                                          # csrc/msel/mlamp.h struct ml_set: the lamps' count
CONTROL_TYPE = 51                                   # ANALOG 2
IMAGE_TYPE = 0x405CE96C + 11_403_776 + 60 + 244     # kit 1, track 1's stored type byte in the working image, what a GET packs
RUNTIME = range(64, 96)                             # lamps.c's slots: this DN2's own numbers, never stored


def wide_descs() -> tuple[list[bytes], list[int], list[str]]:
    """the test lamp's descriptions as lamps.c keeps them (class 3, on their slots), their machine words, their names"""
    import dn2lamps
    from dnfw.waverider import lamp as L
    descs: list[bytes] = []
    wide = L.Wide()
    f = dn2lamps.pack_widetest()
    from dnfw.waverider import loader as LD
    _lib, st = L.library([(f, 0)], L.base_key(), L.room(0), descs=descs, lib_at=LD.lib_ddr(), wide=wide)
    assert st[0].state == L.LS_OK and len(descs) == len(wide) == 2, (st, len(descs))
    return descs, list(wide), [d[8:15].split(b"\0")[0].decode() for d in descs]


def steps(lay: dict, descs: list[bytes], words: list[int], first: int) -> tuple[str, dict[str, list[str]]]:
    from dnfw.waverider import coldfire as CF
    labels: dict[str, list[str]] = {"mem": [], "call": [], "title": []}

    def mem(label: str, va: int, n: int) -> str:
        labels["mem"].append(label)
        return f"mem:{va:#x}:{n}"

    def both(label: str) -> str:                    # stock's row under its cursor
        labels["call"].append(label)
        return f"call:{MSEL_ROW_TYPE:#x}:view@{MSEL_VT:#x}"

    def title(label: str) -> str:
        labels["title"].append(label)
        return "title"

    def values(label: str) -> str:
        return mem(label, SOUND + VALUES, VALUES_N)

    def go(t: int) -> str:
        return f"poke:{TYPE_AT:#x}:{t:02x},poke:{lay['smp_overlay_dirty']:#x}:00000001,wait:6,tap:2,wait:30"
    at, offs = 0, []
    for d in descs:
        offs.append(at + 1)
        at += len(d)
    s = ["wait:3", f"poke:{TYPE_AT:#x}:01,wait:4,tap:2,wait:6,func-src,wait:20,png:nolamp,no,wait:20",       # stock's copy first
         go(first), title("nolamp"), "png:nolamp_title", mem("lamps none", lay["msel_mset"] + MSET_N, 4),
         f"poke:{lay['smp_lamps_d3pool']:#x}:{b''.join(descs).hex()}",
         f"poke:{lay['smp_wide_d3']:#x}:{''.join(f'{o:04x}' for o in offs)}",
         f"poke:{lay['smp_wide']:#x}:{''.join(f'{w:08x}' for w in words)}",
         f"poke:{lay['smp_wide_n']:#x}:{len(words):08x}", f"poke:{lay['smp_wide_gen']:#x}:00000001"]
    labels["call"].append("ready")
    s += [f"call:{lay['mg_ready']:#x}", mem("lamps in", lay["msel_mset"] + MSET_N, 4),
          mem("list end", lay["msel_list_end"], 4), mem("list", lay["msel_list"], 4 * CF.LIST_MAX),
          mem("stock vec", CF.LIST_VEC, 12), mem("lamp of", lay["msel_mlamp_of"], 96),
          go(first), "func-src,wait:20,png:open", both("open")]
    s += [f"{k},wait:8,{both(f'{k} {i}')},png:w{i}" for i, k in enumerate(("down", "up", "down"))]
    s += ["yes,wait:20,types", mem("image type", IMAGE_TYPE, 1), "no,wait:20", f"tap:2,wait:30,up,wait:8,up,wait:8,{title('picked')},png:page", values("start")]
    for k in KNOBS:
        s += [f"turn:{k}:{TURN},wait:30", values(f"knob {k}"), f"png:k{k}", f"turn:{k}:{-2 * TURN},wait:30", values(f"knob {k} down")]
    s += [go(CONTROL_TYPE), values("control start"), f"turn:1:{TURN},wait:30", values("control")]
    return ",".join(s), labels


def judge(lay: dict, res: dict, labels: dict, names: list[str], first: int) -> tuple[dict[str, bool], dict]:
    from dnfw.waverider import coldfire as CF
    mem = dict(zip(labels["mem"], (v for k, v in res["memory"].items() if k.startswith("0x"))))
    row = dict(zip(labels["call"], (c["d0"] for c in res["direct_calls"])))
    title = dict(zip(labels["title"], (v for k, v in res["memory"].items() if k.startswith("title@"))))
    types = res["memory"].get(next((k for k in res["memory"] if k.startswith("types@")), ""), [None])
    n = (int(mem["list end"], 16) - lay["msel_list"]) // 4
    lst = list(struct.unpack(f">{n}I", bytes.fromhex(mem["list"])[:4 * n]))
    begin, end, cap = struct.unpack(">3I", bytes.fromhex(mem["stock vec"]))
    lamp_of = bytes.fromhex(mem["lamp of"])
    slots = [first, first + 1]
    base, after = int(mem["lamps none"], 16), int(mem["lamps in"], 16)
    facts = {
        "1. no wide machine in: no OTHER lamp, track 1 on 64 is titled \"?\"":
            base == len(CF.MACHINE_LAMPS) and page_name(title["nolamp"]) == "?",
        "2. the two are the list's last rows, in the last lamp (OTHER)":
            lst[-2:] == slots and after == base + 1 and [lamp_of[t] for t in slots] == [after - 1] * 2,
        "2. stock's own list holds as many, inside its room": (end - begin) // 4 == n and cap - begin >= 4 * n,
        "3. MACHINE SEL opened on 64; DOWN 65, UP 64, DOWN 65":
            [row.get(k) for k in ("open", "down 0", "up 1", "down 2")] == [first, first + 1, first, first + 1],
        "3. YES: track 1 on 65": types[0] == first + 1,
        "3. the pick left no runtime slot in the working image (a Total Recall's GET packs it)":
            int(mem["image type"], 16) not in RUNTIME,
        f"4. its page's title is {names[1]!r}": page_name(title["picked"]) == names[1],
    }
    detail: dict = {"rows": row, "list": lst, "titles": title, "types": types, "image type": mem["image type"]}
    prev = "start"
    for k in KNOBS:
        label, _rec, slot, _c = knob_table("contour")[k]
        up, down = moved(mem[prev], mem[f"knob {k}"]), moved(mem[f"knob {k}"], mem[f"knob {k} down"])
        got = sorted(set(up or []) | set(down or []))
        facts[f"5. knob {'AB'[k]} ({label}) moves its record's word (slot {slot}) and no other"] = got == [slot]
        detail[f"knob {k}"] = got
        prev = f"knob {k} down"
    got = moved(mem["control start"], mem["control"])
    facts["6. the control, ANALOG 2: knob B moves one word"] = got is not None and len(got) == 1
    detail["control"] = got
    return facts, detail


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, help="a directory with the build's section_3_MAIN_OS.bin")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--isr-frame", type=int, default=75000)
    p.add_argument("--python", default=sys.executable)
    a = p.parse_args()
    from dnfw.engines.machines import WIDE_FIRST
    from dnfw.mods import waverider as W
    lay = {**W.SPEC.get("c_text_symbols", {}), **W.SPEC.get("layout", {})}
    descs, words, names = wide_descs()
    pathlib.Path(a.work).mkdir(parents=True, exist_ok=True)
    text, labels = steps(lay, descs, words, WIDE_FIRST)
    res = run_menu(a, text, "wide", ["--isr-frame", str(a.isr_frame)])
    facts, detail = ({"the menu harness finished": False}, {}) if res is None else judge(lay, res, labels, names, WIDE_FIRST)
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
