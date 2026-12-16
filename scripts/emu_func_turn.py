"""FUNC held + a knob turned, against a plain turn, on the pages of the page keys (the User, 2026-12-10: "i want our pages
to work as stock!"), in the ColdFire emulator.

    python scripts/emu_func_turn.py --snapshot SNAP [--build BUILD.syx] --json OUT [--pages SYN1,FLTR1,...]

Without --build the snapshot runs as it is (stock 1.12's own ui1200M): the measurement of stock. With it, the build on
its own snapshot. Keys and turns go in through the panel as a person's (emu_updown_pages.Rig; a turn is one record of
D counts, then 30 panel ticks). For each page and knob A..H: a series of turns, plain and with FUNC held, and after each
one the kit's bytes (the active track's sound and the kit's own values) are compared with before: the words that moved
and by how much (in 1/256 units, the records' own: 64.00 is 0x4000). Prints one line a knob; --json holds it all.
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

K = U.KEYS
FUNC, DOWN = 17, 14
KIT, UI_TRACK, RECORDS = 0x800052A0, 0x42432A6C, 0x401F83A4
SOUND, SOUND_LEN, KIT_LEN = 52, 1163, 52 + 1163 * 16 + 4096
# (name, the gesture's keys from TRIG's page)
PAGES = {
    "SYN1": ("SYN",), "SYN2": ("SYN", "DOWN"), "SYN3": ("SYN", "DOWN", "DOWN"),
    "FLTR1": ("FLTR",), "FLTR2": ("FLTR", "FLTR"), "FLTR3": ("FLTR", "FLTR", "FLTR"),
    "FLTR4": ("FLTR", "FLTR", "FLTR", "FLTR"),
    "AMP1": ("AMP",), "AMP2": ("AMP", "AMP"), "FX1": ("FX",), "FX2": ("FX", "FX"),
    "LFO1": ("MOD",), "LFO2": ("MOD", "DOWN"), "LFO3": ("MOD", "DOWN", "DOWN"),
}
# the bursts: (FUNC held, counts a record, records), the records 4 panel ticks apart (the panel's own rate), 60 between
BURSTS = [(0, 3, 6), (0, -3, 6), (1, 3, 6), (1, -3, 6), (1, 1, 8), (1, -1, 8), (1, 12, 3), (1, -12, 3), (0, 12, 3),
          (0, -12, 3)]
GAP_TICKS, REST_TICKS = 4, 60


def kit(r: U.Rig) -> bytes:
    return r.m.read(r.m.long(KIT), KIT_LEN)


def moved(a: bytes, b: bytes, track: int) -> list[tuple[str, int, int]]:
    """the words that changed: (name, old, new); a sound slot named sN, else the kit's byte offset"""
    out, seen = [], set()
    base = SOUND + SOUND_LEN * track + 20
    for i in range(len(a)):
        if a[i] == b[i]:
            continue
        if base <= i < base + 200:
            s = (i - base) // 2
            o = base + 2 * s
            key = f"s{s}"
        else:
            o = i & ~1
            key = f"k{o}"
        if key in seen:
            continue
        seen.add(key)
        out.append((key, struct.unpack(">H", a[o:o + 2])[0], struct.unpack(">H", b[o:o + 2])[0]))
    return out


def slot_record(r: U.Rig) -> dict[int, tuple[int, int, int]]:
    """slot -> (record id, lo, hi) of the sound records (records' slot at +4, range at +8 / +12)"""
    out: dict[int, list] = {}
    for rid in range(0, 330):
        w = struct.unpack(">15i", r.m.read(RECORDS + 60 * rid, 60))
        if 0 <= w[0] <= 100:
            out.setdefault(w[0], []).append((rid, w[1] >> 8, w[2] >> 8))
    return out


def go(r: U.Rig, keys: tuple[str, ...]) -> None:
    r.tap(K["TRIG"])
    for k in keys:
        r.tap(DOWN) if k == "DOWN" else r.tap(K[k])
    r.p.run_ticks(60)


def knob(r: U.Rig, page: tuple[str, ...], k: int) -> list[dict]:
    go(r, page)
    track = r.m.read(UI_TRACK, 1)[0]
    rows = []
    for f, d, n in BURSTS:
        if f:
            r.down(FUNC, 8)
        vals = []
        for _ in range(n):
            a = kit(r)
            r.m.pc = r.p.panelin.encoder(r.m.m, r.p.profile, k, d)
            r.p.run_ticks(GAP_TICKS)
            vals.append(moved(a, kit(r), track))
        r.p.run_ticks(20)
        if f:
            r.up(FUNC, 8)
        r.p.run_ticks(REST_TICKS)
        rows.append({"func": f, "d": d, "moved": vals})
    return rows


def line(rows: list[dict]) -> str:
    parts = []
    for x in rows:
        vs = []
        for mv in x["moved"]:
            vs.append(",".join(f"{n}={new / 256:g}" for n, _, new in mv[:2]) or ".")
        first = next((mv[0][1] / 256 for mv in x["moved"] if mv), None)
        parts.append(f"{'F' if x['func'] else ''}{x['d']:+d}x{len(vs)}[{'' if first is None else f'{first:g}>'}"
                     f"{' '.join(vs)}]")
    return " ".join(parts)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--snapshot", required=True)
    p.add_argument("--build", default=None)
    p.add_argument("--json", required=True)
    p.add_argument("--pages", default="SYN1,SYN2,SYN3,FLTR1,FLTR2,AMP1,FX1,LFO1")
    p.add_argument("--knobs", default="ABCDEFGH")
    p.add_argument("--stops", action="store_true", help="long FUNC turns only (+3 x 40, -3 x 40, +3 x 40): every stop")
    a = p.parse_args()
    if a.stops:
        BURSTS[:] = [(1, 3, 40), (1, -3, 40), (1, 3, 40), (1, 12, 10), (1, -12, 10)]
    r = U.Rig(a)
    recs = slot_record(r)
    out = {}
    for name in a.pages.split(","):
        for kk in a.knobs:
            k = "ABCDEFGH".index(kk)
            rows = knob(r, PAGES[name], k)
            slots = sorted({n for x in rows for mv in x["moved"] for n, _, _ in mv})
            info = {s: (recs.get(int(s[1:])) or [])[:3] for s in slots if s.startswith("s")}
            out[f"{name}.{kk}"] = {"rows": rows, "records": {s: v for s, v in info.items()}}
            print(f"{name}.{kk} {info} | {line(rows)}", flush=True)
    r.png(r.glass(), "last")
    pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    print("FUNC TURN PROBE DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
