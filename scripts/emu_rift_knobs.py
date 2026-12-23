"""(2.0, the rift lamps; claude/lamp-rift) a RIFT genie's knobs on the ColdFire emulator: each turn moves the record its
class 3 description names (docs/design/dsp-load/rift-lamp.md).

On the build over its UI snapshot, the UI running (the audio interrupt firing on its own, --isr-frame):
  1. the genie's class 3 description put in as csrc/sampler/lamps.c takes it from the "rift" lamp (tools/dn2lamps.py
     pack-rift; desc_take: the pool, its offset, the count; test_lampdesc3 holds lamps.c's intake to it), then mg_ready
     run, as at power-on;
  2. track 1 on the genie's type, its SYN page opened (UP twice: page 1); on each page (DOWN: the next) each knob pushed
     and turned (emulib.panel push_and_turn) up, then down: the 16-bit word of the sound's slot its record keeps
     (dnfw.rift.fascia.machines SLOTS) moves, and no other word of the sound's values. A choice of cpage.POPUP_MIN names
     or more has the list popup: the turn's first event only opens it and the list eats the next one whole (its rest,
     csrc/knobs/knob.h), so such a knob is turned twice each way; NO closes the list, or the next DOWN would be its arrow;
  3. the control, its own run: track 1 on ANALOG 2 (type 51, stock's), knobs B and C turned: each moves a word.
Every check prints PASS or FAIL; the last line is PASS or FAIL. Exit 0 when every check passes.

Usage (bench): python -u scripts/emu_rift_knobs.py --build BUILD_DIR --snapshot SNAP --work DIR [--engine contour]
    [--json OUT] [--isr-frame 75000] [--snapshot-image IMG] [--knobs 0,31]
"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src"))

KIT = 0x4210D08C                                    # the live kit (emu_mgenie_sel): track 1's sound at +52
SOUND = KIT + 52
TYPE_AT = SOUND + 0xDE
VALUES, VALUES_N = 0x14, 0x100                      # the sound's values: a 16-bit word a slot from +0x14
TURN, TURN_CHOICE = 6, 24                           # push and turn: knob steps (a choice: far enough to pass a name)
KNOBS_A_PAGE = 8
KEY_NO = 12
CONTROL_TYPE, CONTROL_ENCS = 51, (1, 2)             # ANALOG 2: knobs B and C (the knob method's control)


def knob_table(engine: str) -> list[tuple[str, int, int, int]]:
    """the engine's knobs in page order: (label, record, sound slot, choices)"""
    from dnfw.rift import desc as RD
    from dnfw.rift.fascia import machines as FM
    M = importlib.import_module(f"dnfw.rift.{engine}.machines")
    rides = getattr(M, "RIDES", None) or {c: c for c in M.CONTROLS}
    d = RD.describe(engine)
    return [(k.label, k.record, FM.SLOTS[rides[c]][1], len(k.choices)) for c, k in zip(M.CONTROLS, d.knobs)]


def steps(lay: dict, desc: bytes, typ: int, knobs: list, only: set[int]) -> tuple[str, list[str]]:
    """the menu harness's steps and its reads' names: every page opened, the knobs ONLY turned"""
    from dnfw.waverider.cpage import POPUP_MIN
    reads: list[str] = []

    def mem(label: str) -> str:
        reads.append(label)
        return f"mem:{SOUND + VALUES:#x}:{VALUES_N}"
    s = ["wait:3", f"poke:{lay['smp_lamps_d3pool']:#x}:{desc.hex()}", f"poke:{lay['smp_lamps_d3at']:#x}:0000",
         f"poke:{lay['smp_lamps_ndesc3']:#x}:00000001", f"call:{lay['mg_ready']:#x}",
         f"poke:{TYPE_AT:#x}:{typ:02x}", f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:6",
         "tap:2,wait:30,up,wait:8,up,wait:8", mem("start"), "png:p1"]
    for i, (label, _rec, _slot, nch) in enumerate(knobs):
        if i and i % KNOBS_A_PAGE == 0:
            s += ["down,wait:20", mem(f"page {i // KNOBS_A_PAGE + 1}"), f"png:p{i // KNOBS_A_PAGE + 1}"]
        if i not in only:
            continue
        t = TURN_CHOICE if nch else TURN        # up, then down twice as far (a record already at its top moves down)
        listed = nch >= POPUP_MIN
        up, down = (",".join([f"turn:{i % KNOBS_A_PAGE}:{d}"] * (2 if listed else 1)) for d in (t, -2 * t))
        s += [f"{up},wait:30", mem(f"knob {i}"), f"png:k{i}_{label}", f"{down},wait:30", mem(f"knob {i} down")]
        if listed:
            s += [f"tap:{KEY_NO},wait:20"]
    return ",".join(s), reads


def control_steps(lay: dict) -> tuple[str, list[str]]:
    reads: list[str] = []

    def mem(label: str) -> str:
        reads.append(label)
        return f"mem:{SOUND + VALUES:#x}:{VALUES_N}"
    s = ["wait:3", f"poke:{TYPE_AT:#x}:{CONTROL_TYPE:02x}", f"poke:{lay['smp_overlay_dirty']:#x}:00000001", "wait:6",
         "tap:2,wait:30", mem("start")]
    for e in CONTROL_ENCS:
        s += [f"turn:{e}:{TURN},wait:30", mem(f"enc {e}")]
    return ",".join(s), reads


def words(h: str | None) -> list[int] | None:
    if not h:
        return None
    b = bytes.fromhex(h)
    return list(struct.unpack(f">{len(b) // 2}H", b[:len(b) // 2 * 2]))


def moved(a: str | None, b: str | None) -> list[int] | None:
    """the slots whose word differs between two reads of the values"""
    wa, wb = words(a), words(b)
    return None if wa is None or wb is None else [k for k, (x, y) in enumerate(zip(wa, wb)) if x != y]


def run_menu(a, text: str, name: str, extra: list[str]) -> dict | None:
    work = pathlib.Path(a.work)
    rj = work / f"{name}.json"
    cmd = [a.python, "-u", str(HERE / "emu_waverider_menu.py"), "--root", str(ROOT), "--build", a.build,
           "--snapshot", a.snapshot, "--steps", text, "--png-dir", str(work / f"png_{name}"), "--json", str(rj), *extra]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    (work / f"{name}.log").write_text(r.stdout + r.stderr)
    if r.returncode != 0 or not rj.exists():
        print((r.stdout + r.stderr)[-1500:])
        return None
    return json.loads(rj.read_text())


def reads_of(res: dict, labels: list[str]) -> dict[str, str]:
    return dict(zip(labels, (v for k, v in res["memory"].items() if k.startswith("0x"))))


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True, help="a directory with the build's section_3_MAIN_OS.bin")
    p.add_argument("--snapshot", required=True)
    p.add_argument("--work", required=True)
    p.add_argument("--engine", default="contour")
    p.add_argument("--json", default=None)
    p.add_argument("--knobs", default=None, metavar="N,N", help="these knobs alone (0: page 1's A), not every one")
    p.add_argument("--isr-frame", type=int, default=75000)
    p.add_argument("--snapshot-image", default=None)
    p.add_argument("--python", default=sys.executable)
    a = p.parse_args()
    from dnfw.mods import waverider as W
    from dnfw.rift import desc as RD
    from dnfw.waverider import lampdesc as LDS
    lay = {**W.SPEC.get("c_text_symbols", {}), **W.SPEC.get("layout", {})}
    d = RD.describe(a.engine)
    desc = LDS.pack_machine3(RD.machine3(d))
    knobs = knob_table(a.engine)
    pathlib.Path(a.work).mkdir(parents=True, exist_ok=True)
    extra = ["--isr-frame", str(a.isr_frame)] + (["--snapshot-image", a.snapshot_image] if a.snapshot_image else [])
    facts: dict[str, bool] = {}
    detail: dict = {}
    only = set(range(len(knobs))) if a.knobs is None else {int(k) for k in a.knobs.split(",")}
    if not only <= set(range(len(knobs))):
        p.error(f"--knobs: {d.name} has knobs 0..{len(knobs) - 1}")
    text, labels = steps(lay, desc, d.type, knobs, only)
    res = run_menu(a, text, "genie", extra)
    facts[f"{d.name}: the menu harness finished"] = res is not None
    if res is not None:
        m = reads_of(res, labels)
        prev = "start"
        for i, (label, rec, slot, _nch) in enumerate(knobs):
            if i and i % KNOBS_A_PAGE == 0:
                pg = f"page {i // KNOBS_A_PAGE + 1}"
                facts[f"{d.name}: {pg} opened, no word moved by it"] = moved(m.get(prev), m.get(pg)) == []
                prev = pg
            if i not in only:
                continue
            up, down = moved(m.get(prev), m.get(f"knob {i}")), moved(m.get(f"knob {i}"), m.get(f"knob {i} down"))
            got = None if up is None or down is None else sorted(set(up) | set(down))
            detail[f"{i} {label}"] = {"record": rec, "slot": slot, "moved": got}
            facts[f"{d.name}: knob {i} ({label}, page {i // KNOBS_A_PAGE + 1} enc {'ABCDEFGH'[i % KNOBS_A_PAGE]}) moves "
                  f"record {rec}'s word (slot {slot}) and no other"] = got == [slot]
            prev = f"knob {i} down"
    ctext, clabels = control_steps(lay)
    cres = run_menu(a, ctext, "control", extra)
    facts["control: the menu harness finished"] = cres is not None
    if cres is not None:
        m = reads_of(cres, clabels)
        prev = "start"
        for e in CONTROL_ENCS:
            got = moved(m.get(prev), m.get(f"enc {e}"))
            detail[f"control {'ABCDEFGH'[e]}"] = got
            facts[f"control: ANALOG 2's knob {'ABCDEFGH'[e]} moves one word"] = bool(got) and len(got) == 1
            prev = f"enc {e}"
    for k, v in facts.items():
        print(f"{'PASS' if v else 'FAIL'}: {k}")
    good = all(facts.values())
    out = {"pass": good, "facts": facts, "knobs": detail}
    print(json.dumps(detail))
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
