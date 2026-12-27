"""guard7_dn2.py: where the frame guard's line falls for 16 voices of one machine, read on the DN2 (claude/guard7, 2026-12-26).

Notes and DSP peeks only (nothing is written to the DN2's storage); REMOTE CONTROL ON, the Mac's DN2 tools' Python:

    PYTHONPATH=tools/dn2tools/src scratch/remoteui/venv/bin/python -B scripts/guard7_dn2.py take --ch 9 --n 16 --label "MDAL bench" OUT.json
        [--base 72] [--vel 127] [--uni] [--retrig 0.25] [--hold 3.0] [--reads 12]
    ... guard7_dn2.py counters                      SKIPS, STEALS, SLIPS now (cumulative): before and after a take

take: N notes at once on channel CH (or one note with --uni: the track's UNISON already set to N voices), held HOLD s
(--retrig: struck again every RETRIG s, as the bench's drums), and READS times during the hold, each read a few frames:
  B          MARK - MARK0: from the per-block routine's call to our entry (stock's unpacking)      [7 words, one frame]
  ours       OURS_END - PREV_MARK: our whole part, entry to the end of our voices               [7 words, one frame]
  TAIL       the stock's tail after our voices, as the guard holds it (perc/guard.py tail_limit)
  costs      COST_PERC: each slot's last cost (the voice's own span, what the guard measures)  [3 peeks]
  SKIPS, STEALS, SLIPS before and after.
Then, per read: the guard's LIMIT for that TAIL (min(0.6016 P, max(P - P/8 - TAIL, P/4)), what a guarded build works out;
a measuring build, DN2_GUARD=0, works it out too and then sets LIMIT to 0x10000000) and the SLACK = LIMIT - (B + ours):
what the last voice's expectation may exceed its own cost by and still be let in. SLACK < 0: the voices end past the line,
so the guard would leave the last ones out whatever it expects of them.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
GUARD = 0x2DE000
LIMIT, SKIPS, PERIOD, TAIL, PREV_MARK, OURS_END, SLIPS = (GUARD + o for o in (0x00, 0x08, 0x10, 0x1C, 0x24, 0x28, 0x34))
COST_PERC = GUARD + 0x40
STEALS = GUARD - 0x10 - 0x04
MARK, MARK0 = 0x2DE124, 0x2DE13C


def open_dsp():
    sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "src"), str(ROOT / "tools/dn2tools/src")]
    import dn2storeprobe as SP
    from dn2tools import channel as C
    from dn2tools import unit as U
    unit = U.MidoUnit("Elektron Digitone II")
    dsp = SP.Dsp.__new__(SP.Dsp)
    dsp.errors, dsp.ch = (U.StatusError, TimeoutError), C.TestChannel(unit)
    ident = dsp.ch.identity()
    print(f"the build: version {ident.mod_version}, code CRC {ident.crc:08x}" if ident else "the build: NO IDENTITY")
    return unit, dsp


def counters(dsp) -> dict:
    return {"SKIPS": dsp.words(SKIPS, 1)[0], "STEALS": dsp.words(STEALS, 1)[0], "SLIPS": dsp.words(SLIPS, 1)[0]}


def line(period: int, tail: int) -> int:
    """the guard's LIMIT for TAIL (perc/guard.py tail_limit; 0.6016 P = P/2 + P/16 + P/32 + P/128, guard.LIMIT's cap)"""
    cap = period // 2 + period // 16 + period // 32 + period // 128
    return min(cap, max(period - tail - period // 8, period // 4))


def one_read(dsp) -> dict:
    marks = dsp.words(MARK, (MARK0 - MARK) // 4 + 1)
    period, _count, _mask, tail, _after, prev_mark, ours_end = dsp.words(PERIOD, 7)
    costs = dsp.words(COST_PERC, 16)
    b = (period - (marks[-1] - marks[0])) & 0xFFFFFFFF
    ours = (ours_end - prev_mark) & 0xFFFFFFFF
    lim = line(period, tail)
    return {"B": b, "ours": ours, "TAIL": tail, "PERIOD": period, "LIMIT_word": dsp.words(LIMIT, 1)[0],
            "line": lim, "end": b + ours, "slack": lim - (b + ours), "costs": costs}


def take(unit, dsp, a) -> dict:
    ch = a.ch - 1
    notes = [a.base] if a.uni else [a.base + k for k in range(a.n)]
    before = counters(dsp)
    quiet = [one_read(dsp) for _ in range(2)]
    t0 = time.monotonic()
    for n in notes:
        unit.note_on(ch, n, a.vel)
    rows, next_hit = [], t0 + (a.retrig or 1e9)
    try:
        time.sleep(0.3)
        while time.monotonic() - t0 < a.hold and len(rows) < a.reads:
            if time.monotonic() >= next_hit:
                for n in notes:
                    unit.note_off(ch, n)
                for n in notes:
                    unit.note_on(ch, n, a.vel)
                next_hit += a.retrig
            rows.append(one_read(dsp))
    finally:
        for n in notes:
            unit.note_off(ch, n)
    time.sleep(2.0)
    after = counters(dsp)
    mid = {k: statistics.median(r[k] for r in rows) for k in ("B", "ours", "TAIL", "line", "end", "slack")}
    sounding = [sorted((c for c in r["costs"] if c > 2000), reverse=True) for r in rows]
    mid["voice_cost_mid"] = statistics.median(c for s in sounding for c in s) if any(sounding) else 0
    mid["voices_seen_mid"] = statistics.median(len(s) for s in sounding) if sounding else 0
    return {"label": a.label, "ch": a.ch, "notes": notes, "uni": a.uni, "vel": a.vel, "retrig": a.retrig,
            "before": before, "after": after, "quiet": quiet, "rows": rows, "mid": mid,
            "least_slack": min(r["slack"] for r in rows) if rows else None}


def say(r: dict) -> None:
    m = r["mid"]
    d = {k: r["after"][k] - r["before"][k] for k in r["after"]}
    print(f"{r['label']}: {len(r['notes'])} note(s){' UNISON' if r['uni'] else ''}, {len(r['rows'])} reads")
    print(f"  B {m['B']:,.0f}  ours {m['ours']:,.0f}  end {m['end']:,.0f}  TAIL {m['TAIL']:,.0f}  line {m['line']:,.0f}"
          f"  SLACK {m['slack']:+,.0f} (least {r['least_slack']:+,})")
    print(f"  a sounding voice's own cost (middle) {m['voice_cost_mid']:,.0f}, voices seen {m['voices_seen_mid']:.0f}")
    print(f"  during the take: SKIPS +{d['SKIPS']}, STEALS +{d['STEALS']}, SLIPS +{d['SLIPS']}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("take")
    t.add_argument("out", type=pathlib.Path)
    t.add_argument("--ch", type=int, required=True)
    t.add_argument("--n", type=int, default=16)
    t.add_argument("--base", type=int, default=72)
    t.add_argument("--vel", type=int, default=127)
    t.add_argument("--uni", action="store_true")
    t.add_argument("--retrig", type=float, default=None)
    t.add_argument("--hold", type=float, default=3.0)
    t.add_argument("--reads", type=int, default=12)
    t.add_argument("--label", default="")
    sub.add_parser("counters")
    a = p.parse_args(argv)
    unit, dsp = open_dsp()
    if a.cmd == "counters":
        print(counters(dsp))
        return 0
    r = take(unit, dsp, a)
    say(r)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    runs = json.loads(a.out.read_text()) if a.out.is_file() else []
    a.out.write_text(json.dumps([*runs, r], indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
