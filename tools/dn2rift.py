"""(the rift lamps) a RIFT voice's own words on the DN2, read only: DSP peeks, as tools/dn2lou.py reads.

    python tools/dn2rift.py layout LAYOUT.json                              where the MD ROM is: every machine's words
    python tools/dn2rift.py read LAYOUT.json ENGINE TRACK OUT.json [--times 3]     e.g. fascia 1, while its note is held
    python tools/dn2rift.py walk LAYOUT.json OUT.json [--times 5]           all 16 slots, while the notes are held
    python tools/dn2rift.py frame LAYOUT.json OUT.json [--times 40]         where the frame's time goes, up to the last RIFT slot's ask

walk: the frame guard's words, and for every slot its RIFT machine, whether the loader holds it (a refused one: not loaded), its last cost
in cycles, its strikes in this note and whether it is stolen (silent until its next note); and where in the frame the walk starts: the last
RIFT slot's ask less the costs before it. The words are read one after another, not in one block: take the middle of the times.

(So a start reckoned from a cost that another frame had is off by the difference: frame has the start from one frame's own stamps.)

frame: two peeks of seven words, each from one frame (a peek runs as the per-block routine is called, so it holds the last frame's
words and this call's MARK0). B: from the call to our splice (MARK; stock's unpacking of the frame and its machines). to the ask: from
MARK to the last RIFT slot's ask. strikes: the cost of the newest strike block (the walk keeps one, its slot with it), so one voice struck a few times a
second shows every strike; KILLS: voices cut short by their own deadline (both from the build after rc on; before that the strikes are garbage).
SLIPS: the frames the DSP did not finish in time (page_slip.asm counts each skipped pass of the audio task; zero at load); STEALS: the voices
the frame guard ended for time. Both cumulative: read them before and after a take.

read: finds the engine among the loader's slots by its code's size, then reads where its areas are, the walk's words of the track
(COST, LASTTYPE, STRIKES, STOLEN, KILLS), the frame guard's, the voice's words, the engine's cold words (FASCIA: its controls
too) and its tables' first words; writes them all to OUT.json and prints the main ones. Needs REMOTE CONTROL ON (USB MIDI) and
the Mac's DN2 tools' Python (scratch/remoteui/venv/bin/python); no MD ROM.
"""
from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "src"), str(HERE), str(HERE.parent / "tools/dn2tools/src")]
SHOWN, TABLE_WORDS = 40, 64                 # the voice's words printed; the tables' words read
WALK = ("COST", "LASTTYPE", "STRIKES", "STOLEN")


def layouts() -> dict:
    """every machine's words, as the genies lay them (needs the MD ROM: the machines' tables are imported on the way)"""
    from dnfw.perc import guard as G
    from dnfw.rift import genie as GN
    from dnfw.rift import walk as W
    from dnfw.waverider import loader as LD
    from dnfw.waverider import lou
    out: dict = {"walk": {k: getattr(W, k) for k in WALK}, "KILLS": W.KILLS, "LAST_STRIKE": W.LAST_STRIKE, "guard": {"LIMIT": G.GUARD, "TAIL": G.TAIL, "MARK0": G.MARK0},
                 "engines": {}}
    for k, unit in enumerate(LD.all_units()):
        if unit not in GN.ENGINES:
            continue
        e, L = GN.ENGINES[unit], GN.layout(unit)
        voice = getattr(e.program.VOICE, "off", None) or e.program.VOICE
        out["engines"][unit] = {"span": lou.span(LD.unit_record(k)[3]), "areas": len(GN.unit(unit).areas), "stride": e.stride, "type": e.program.TYPE,
                                "voice": dict(voice), "cold": {w: L.C[w] - L.state for w in e.cold if w in L.C}}
    return out


def find(dsp, lou, eng: dict) -> tuple[int, int, list[int]] | None:
    """(slot, its code's place, its areas' places) of the engine, or None when no slot holds it"""
    for s in range(lou.SLOTS):
        state, _unit, place, span = dsp.words(lou.slot_ddr(s), 4)
        if state == lou.S_LIVE and span == eng["span"]:
            return s, place, [dsp.words(lou.apair_ddr(s) + 16 * j, 1)[0] for j in range(eng["areas"])]
    return None


def read(dsp, lay: dict, name: str, t: int) -> dict:
    """the engine's words on track slot T (0..15)"""
    lou = importlib.import_module("dnfw.waverider.lou")
    eng = lay["engines"][name]
    at = find(dsp, lou, eng)
    if at is None:
        return {"engine": name, "loaded": False}
    slot, code, areas = at
    one = {k: dsp.words(a + 4 * t, 1)[0] for k, a in lay["walk"].items()}
    guard = dict(zip(("LIMIT", "PREV", "SKIPS", "START", "PERIOD"), dsp.words(lay["guard"]["LIMIT"], 5)))
    return {"engine": name, "loaded": True, "slot": slot, "code": code, "areas": areas, "walk": one,
            "KILLS": dsp.words(lay["KILLS"], 1)[0], "guard": guard, "TAIL": dsp.words(lay["guard"]["TAIL"], 1)[0],
            "MARK0": dsp.words(lay["guard"]["MARK0"], 1)[0], "voice": dsp.words(areas[0] + eng["stride"] * t, eng["stride"] // 4),
            "cold": {w: dsp.words(areas[0] + o, 1)[0] for w, o in eng["cold"].items()}, "tables": dsp.words(areas[2], TABLE_WORDS)}


def walk(dsp, lay: dict) -> dict:
    """the guard's words, and what the walk keeps of every slot"""
    guard = dict(zip(("LIMIT", "PREV", "SKIPS", "START", "PERIOD"), dsp.words(lay["guard"]["LIMIT"], 5)))
    words = {k: dsp.words(a, 16) for k, a in lay["walk"].items()}
    lou = importlib.import_module("dnfw.waverider.lou")
    spans = {span for state, _unit, _place, span in (dsp.words(lou.slot_ddr(s), 4) for s in range(lou.SLOTS)) if state == lou.S_LIVE}
    names = {e["type"]: n for n, e in lay["engines"].items()}
    slots = [{"track": t + 1, "machine": names.get(words["LASTTYPE"][t]), "cost": words["COST"][t], "strikes": words["STRIKES"][t],
              "stolen": words["STOLEN"][t]} for t in range(16)]
    slots = [{**s, "loaded": lay["engines"][s["machine"]]["span"] in spans} for s in slots if s["machine"]]
    asks = (guard["START"] - guard["PREV"]) & 0xFFFFFFFF          # the last RIFT slot's, from the frame's start
    return {"LIMIT": guard["LIMIT"], "PERIOD": guard["PERIOD"], "TAIL": dsp.words(lay["guard"]["TAIL"], 1)[0], "SKIPS": guard["SKIPS"],
            "last_asks_at": asks, "walk_starts_at": asks - sum(s["cost"] for s in slots[:-1]), "slots": slots}


def frame(dsp, lay: dict) -> dict:
    """one frame's stamps: B from MARK0 (this call's) and MARK (the last frame's), a frame apart; the last ask from MARK"""
    from dnfw.perc import guard as G
    marks = dsp.words(G.MARK, (G.MARK0 - G.MARK) // 4 + 1)
    start, period, _count, _mask, tail, _after, mark = dsp.words(G.START, (G.PREV_MARK - G.START) // 4 + 1)
    struck, kills = dsp.words(lay["LAST_STRIKE"], 1)[0], dsp.words(lay["KILLS"], 1)[0]
    slips, steals = dsp.words(G.SLIPS, 1)[0], dsp.words(G.STEALS, 1)[0]          # 2026-12-25: missed frames (page_slip.asm), guard steals
    return {"STRUCK": struck & 0xFFFFFF, "STRUCK_SLOT": (struck >> 24) + 1, "KILLS": kills, "SLIPS": slips, "STEALS": steals,
            "LIMIT": dsp.words(G.LIMIT, 1)[0], "PERIOD": period, "TAIL": tail,
            "B": (period - (marks[-1] - marks[0])) & 0xFFFFFFFF, "to_the_ask": (start - mark) & 0xFFFFFFFF, "BEFORE": marks[1], "AFTER": marks[2]}


def say_frames(rows: list[dict]) -> None:
    for key in ("B", "to_the_ask", "TAIL"):
        v = sorted(r[key] for r in rows)
        print(f"{key:11} least {v[0]:9,}  middle {v[len(v) // 2]:9,}  most {v[-1]:9,}   of {rows[0]['PERIOD']:,}")
    seen: dict[int, list[int]] = {}
    for r in rows:
        seen.setdefault(r["STRUCK_SLOT"], []).append(r["STRUCK"])
    for slot, v in sorted(seen.items()):
        print(f"strikes, slot {slot:2}: least {min(v):9,}  middle {sorted(v)[len(v) // 2]:9,}  most {max(v):9,}   ({len(set(v))} different)")
    print(f"KILLS (voices cut by their deadline) {rows[0]['KILLS']:,} -> {rows[-1]['KILLS']:,}")
    print(f"SLIPS (frames the DSP did not finish in time: page_slip.asm) {rows[0]['SLIPS']:,} -> {rows[-1]['SLIPS']:,}")
    print(f"STEALS (voices the guard ended for time) {rows[0]['STEALS']:,} -> {rows[-1]['STEALS']:,}; LIMIT {rows[-1]['LIMIT']:#x}"
          " (0x10000000: a measuring build, DN2_GUARD=0)")


def say_walk(d: dict) -> None:
    print(f"limit {d['LIMIT']:,} of {d['PERIOD']:,}; the walk starts at {d['walk_starts_at']:,}, its last voice asks at {d['last_asks_at']:,}; "
          f"TAIL {d['TAIL']:,}; left out since power-on {d['SKIPS']}")
    for s in d["slots"]:
        print(f"  T{s['track']:<2} {s['machine']:9} {'loaded' if s['loaded'] else 'NOT LOADED'}  cost {s['cost']:8,}  strikes {s['strikes']}  "
              f"{'STOLEN' if s['stolen'] else 'plays'}")


def say(d: dict, lay: dict) -> None:
    if not d["loaded"]:
        print(f"{d['engine']}: not loaded (no slot holds its code)")
        return

    def real(w: int) -> float:
        return struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0]
    print(f"{d['engine']}: slot {d['slot']}, code {d['code']:#x}, areas {[hex(a) for a in d['areas']]}; walk {d['walk']}, "
          f"KILLS {d['KILLS']}, guard {d['guard']}, TAIL {d['TAIL']}")
    print("  controls:", {k: v for k, v in d["cold"].items() if k.startswith("Q_")})
    print("  voice:", " ".join(f"{k}={d['voice'][i]:#x}/{real(d['voice'][i]):.4g}"
                               for k, i in list(lay["engines"][d["engine"]]["voice"].items())[:SHOWN]))
    print("  its last words:", [hex(w) for w in d["voice"][-4:]])


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("layout").add_argument("file", type=pathlib.Path)
    r = sub.add_parser("read")
    r.add_argument("file", type=pathlib.Path)
    r.add_argument("engine", type=str.upper)
    r.add_argument("track", type=int, choices=range(1, 17))
    r.add_argument("out", type=pathlib.Path)
    r.add_argument("--times", type=int, default=3)
    w = sub.add_parser("walk")
    w.add_argument("file", type=pathlib.Path)
    w.add_argument("out", type=pathlib.Path)
    w.add_argument("--times", type=int, default=5)
    f = sub.add_parser("frame")
    f.add_argument("file", type=pathlib.Path)
    f.add_argument("out", type=pathlib.Path)
    f.add_argument("--times", type=int, default=40)
    a = p.parse_args(argv)
    if a.cmd == "layout":
        a.file.write_text(json.dumps(layouts(), indent=1), encoding="utf-8")
        return 0
    lay = json.loads(a.file.read_text(encoding="utf-8"))
    if a.cmd == "frame":
        dsp = importlib.import_module("dn2storeprobe").Dsp()
        rows = [frame(dsp, lay) for _ in range(a.times)]
        say_frames(rows)
        a.out.write_text(json.dumps(rows, indent=1), encoding="utf-8")
        return 0
    if a.cmd == "read" and a.engine not in lay["engines"]:
        p.error(f"ENGINE: one of {', '.join(lay['engines'])}")
    dsp = importlib.import_module("dn2storeprobe").Dsp()
    if a.cmd == "walk":
        walks = [walk(dsp, lay) for _ in range(a.times)]
        for d in walks:
            say_walk(d)
        a.out.write_text(json.dumps(walks, indent=1), encoding="utf-8")
        return 0
    got = [read(dsp, lay, a.engine, a.track - 1) for _ in range(a.times)]
    for d in got:
        say(d, lay)
    a.out.write_text(json.dumps(got, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
