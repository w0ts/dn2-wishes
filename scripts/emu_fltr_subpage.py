"""Where stock 1.12's FLTR page keeps its sub-page (FLTR 1/2, 2/2), in the ColdFire emulator (FILTER 2's page, FLTR 3/3:
scratch/filter-pages/stage2.md section 9; csrc/filter2/f2.c).

    python scripts/emu_fltr_subpage.py --snapshot SNAP [--build BUILD.syx] --json OUT

Enters FLTR from TRIG, then taps [FLTR] (code 3) four times, DOWN twice, UP twice. After each step: the title bar as
text, every object in RAM whose first word is the FLTR view class (0x401E24C4, ins.c FLTR_VTABLE) with its first 256
bytes, and the words of those objects that differ between FLTR 1/2 and 2/2. A word that follows the page (one value on
1/2, another on 2/2, every time) is the sub-page.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import emu_updown_pages as U  # noqa: E402

FLTR_VTABLE = 0x401E24C4
SPAN = 256


def find_views(m, cls: int) -> list[int]:
    """every 4-aligned long equal to CLS in the DDR's heap pages (0x40400000..0x48000000)"""
    pat = struct.pack(">I", cls)
    out = []
    for page in range(0x40400000, 0x48000000, 0x100000):
        try:
            b = bytes(m.read(page, 0x100000))
        except Exception:
            continue
        at = b.find(pat)
        while at >= 0:
            if at % 4 == 0:
                out.append(page + at)
            at = b.find(pat, at + 1)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--build")
    ap.add_argument("--json", required=True)
    a = ap.parse_args()
    r = U.Rig(a)
    rep: dict = {"steps": []}

    def look(name: str) -> dict:
        r.p.run_ticks(U.SETTLE_TICKS)
        views = find_views(r.m, FLTR_VTABLE)
        st = {"step": name, "title": r.title(), "views": {hex(v): bytes(r.m.read(v, SPAN)).hex() for v in views}}
        rep["steps"].append(st)
        print(name, [hex(v) for v in views], flush=True)
        print(st["title"], flush=True)
        return st

    r.tap(U.KEYS["TRIG"])
    r.tap(U.KEYS["FLTR"])
    look("enter")
    for i in range(4):
        r.tap(U.KEYS["FLTR"])
        look(f"fltr{i + 1}")
    for i in range(2):
        r.tap(U.DOWN)
        look(f"down{i + 1}")
    for i in range(2):
        r.tap(U.UP)
        look(f"up{i + 1}")
    # words that differ between steps, per object present in every step
    common = set(rep["steps"][0]["views"])
    for st in rep["steps"][1:]:
        common &= set(st["views"])
    diff = {}
    for v in sorted(common):
        rows = [bytes.fromhex(st["views"][v]) for st in rep["steps"]]
        for off in range(0, SPAN, 4):
            ws = [struct.unpack_from(">I", b, off)[0] for b in rows]
            if len(set(ws)) > 1:
                diff.setdefault(v, {})[f"+{off:#x}"] = [hex(w) for w in ws]
    rep["differ"] = diff
    for v, d in diff.items():
        print("view", v)
        for off, ws in d.items():
            print("  ", off, ws)
    pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
