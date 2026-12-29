"""Digiwerk's arp modes (SHUF, RAND, TM) on the build, in the ColdFire emulator (docs/design/modulation/dejavu-tm.md).

    emu_tmarp.py --build BUILD.syx [--snapshot SNAP] [--steps N] [--json OUT]

The arp's step (0x4002a0bc, the voice interrupt's call: (track, the arp's id) -> the note, -1 a rest) called as a
function on the build, the way Digiwerk's own check calls it (dn2-cfw scripts/ba02_arpcheck.py; notes/T2.2): track 1's
arp laid out as the note set's reset leaves it, C4 E4 G4 held (the 128 held-note bits at 0x40599728 + 16 t, the
press-order list at 0x40599828 + 1024 t, its head at 0x4059d868 + 4 t), the state at 0x405994a8 + 40 t pointing at a
sound with MODE (+0x15f), RANGE 0 (+0x161), LEN (+0x163, less one), every step on (+0x164), the offsets 0 (+0x166);
the playing pattern's KEYBOARD SETUP C IONIAN (its header's SCALE, MODE and ROOT 0, the per-track byte 0). The
modes' counters: am_picks (SHUF and RAND's picks), am_tms (TM's steps).

What must hold:
  UP (1)        stock's: every cycle of three steps C4 E4 G4 in one order; no pick or TM step of ours (the control:
                the SHUF check below fails on it)
  SHUF (5)      every cycle of three steps plays the three held notes once each, in at least two different orders
  RAND (6)      only held notes, and a cycle of three that repeats one (repeats allowed)
  TM (7)        LOOP CHANGE 0: the loop repeats every LEN (8) steps; every note in the TM pool (C4 .. B4 in C major,
                RANGE 1 octave), at least three different ones
  TM (107)      LOOP CHANGE 100: every note in the pool, the steps NOT repeating every LEN (the control of the loop
                check: a loop that changes every step fails it)
  MODE 108      past TM's top: CYCL as stock plays it for any MODE it does not know (no pick, no TM step)
Last line PASS or FAIL.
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

import emu_modulation as M                                      # noqa: E402

STEP = 0x4002A0BC
HELD, NODES, HEAD, STATE = 0x40599728, 0x40599828, 0x4059D868, 0x405994A8
PLAYING = 0x42C5B9A0
T, ARP_ID = 0, 7
C4, E4, G4 = 60, 64, 67
CHORD = (C4, E4, G4)
C_MAJOR = {0, 2, 4, 5, 7, 9, 11}
LEN = 8

checks: list[tuple[str, bool, str]] = []


def check(what: str, ok: bool, detail: str = "") -> None:
    checks.append((what, bool(ok), detail))
    print(("  ok    " if ok else "  FAIL  ") + what + (f" -- {detail}" if detail else ""), flush=True)


def lay_out(m, snd: int, mode: int, length: int) -> None:
    """track T's held notes in press order, its state as the reset leaves it, the sound's arp settings"""
    held = [0, 0, 0, 0]
    for n in CHORD:
        held[n >> 5] |= 1 << (n & 31)
    m.write(HELD + 16 * T, struct.pack(">4I", *held))
    base = NODES + (T << 10)
    m.write(base, bytes(1024))
    for i, n in enumerate(CHORD):
        prv = base + 8 * CHORD[i - 1] if i else 0
        nxt = base + 8 * CHORD[i + 1] if i + 1 < len(CHORD) else 0
        m.write(base + 8 * n, struct.pack(">II", prv, nxt))
    m.write(HEAD + 4 * T, struct.pack(">I", base + 8 * CHORD[0]))
    m.write(snd, bytes(0x200))
    m.write(snd + 0x15F, bytes([mode & 0xFF]))
    m.write(snd + 0x161, bytes([0]))
    m.write(snd + 0x163, bytes([length - 1]))
    m.write(snd + 0x164, struct.pack(">H", 0xFFFF))
    # the reset (0x40029cd4 on a new arp): step -1 (the first call plays step 0), word 0, CYCL up, no last note,
    # every bit left, TRUE from the head, the id, octave 0, the sound
    m.write(STATE + 40 * T, struct.pack(">IIIiIIIII", 0xFFFFFFFF, 0, 1, -1, 0xFFFFFFFF, 0, ARP_ID, 0, snd))
    pat = m.long(PLAYING)
    if pat:
        m.write(pat + 0x1DD40 + 29, bytes(3))       # SCALE, MODE, ROOT: C IONIAN
        m.write(pat + 0x1DD40 + 33, bytes(1))       # the per-track switch: the pattern's
    m.flush()


def run_mode(build, snapshot, sym, mode: int, steps: int) -> dict:
    m = M.machine(build, snapshot)
    snd = m.alloc(0x200)
    lay_out(m, snd, mode, LEN if mode >= 7 else 3)
    p0, t0 = m.long(sym["am_picks"]), m.long(sym["am_tms"])
    notes = []
    for _ in range(steps):
        v = m.call(STEP, T, ARP_ID, limit=2_000_000) & 0xFFFFFFFF
        notes.append(v - (1 << 32) if v & 0x80000000 else v)
    return {"notes": notes, "picks": m.long(sym["am_picks"]) - p0, "tms": m.long(sym["am_tms"]) - t0,
            "playing": m.long(PLAYING)}


def cycles(notes: list[int]) -> list[tuple[int, ...]]:
    return [tuple(notes[k:k + 3]) for k in range(0, len(notes) - 2, 3)]


def periodic(notes: list[int], p: int) -> bool:
    tail = notes[p:]                                # (the first LEN steps make the loop)
    return len(tail) >= 2 * p and all(tail[k] == tail[k + p] for k in range(len(tail) - p))


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", default=M.SNAP)
    p.add_argument("--steps", type=int, default=48)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    sym = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    res = {md: run_mode(a.build, a.snapshot, sym, md, a.steps) for md in (1, 5, 6, 7, 107, 108)}
    for md, r in res.items():
        print(f"  MODE {md}: picks {r['picks']}, TM steps {r['tms']}: {r['notes'][:24]}", flush=True)
    check("the snapshot has a playing pattern (the key is read from it)", all(r["playing"] for r in res.values()))
    up = cycles(res[1]["notes"])
    check("UP (the control): C4 E4 G4 every cycle, no pick or TM step of ours",
          set(up) == {CHORD} and res[1]["picks"] == 0 and res[1]["tms"] == 0, f"{sorted(set(up))[:4]}")
    sh = cycles(res[5]["notes"])
    check("SHUF: every cycle of three plays C4 E4 G4 once each, in at least two orders (UP fails this)",
          all(sorted(c) == list(CHORD) for c in sh) and len(set(sh)) >= 2 and res[5]["picks"] > 0,
          f"{len(set(sh))} orders, picks {res[5]['picks']}")
    rn = res[6]["notes"]
    check("RAND: only held notes, each of them, some cycle of three repeating one",
          set(rn) == set(CHORD) and any(len(set(c)) < 3 for c in cycles(rn)) and res[6]["picks"] > 0, f"{rn[:12]}")
    pool = {n for n in range(C4, C4 + 12) if n % 12 in C_MAJOR}
    tm = res[7]["notes"]
    check(f"TM, LOOP CHANGE 0: the loop repeats every LEN ({LEN}) steps, every note in the pool (C major, C4..B4), "
          "at least three different", periodic(tm, LEN) and set(tm) <= pool and len(set(tm)) >= 3
          and res[7]["tms"] > 0, f"{tm[:16]}")
    tc = res[107]["notes"]
    check("TM, LOOP CHANGE 100: every note in the pool, the steps not repeating every LEN (the loop check's control)",
          set(tc) <= pool and not periodic(tc, LEN) and res[107]["tms"] > 0, f"{tc[:16]}")
    over = res[108]
    check("MODE 108 (past TM): stock's CYCL, no pick or TM step of ours",
          set(over["notes"]) == set(CHORD) and over["picks"] == 0 and over["tms"] == 0, f"{over['notes'][:12]}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"runs": {str(k): v for k, v in res.items()}, "checks": checks},
                                                   indent=1))
    bad = [w for w, o, _ in checks if not o]
    print("PASS" if not bad else f"FAIL: {bad[0]}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
