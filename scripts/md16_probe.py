"""Why MACHINEDRUM voices go missing at 16 notes (claude/mddrop, 2026-12-26): one take on the DN2, read-only.

Notes and the read-only SysEx only (TLM, PEEK, the DSP mailbox's read): nothing is written to the DN2's memory or storage.
It plays what bench_plus.py's x16 item plays (16 notes struck at once on one track, held, the notes released and struck
again every RETRIG s), and polls, every POLL s:

  - the TLM frame: the slots over 8,000 cycles (its "sounding"), the DSP guard's skip mask, each slot's cost;
  - VOICE BUDGET (csrc/load/load.c) counters: note-ons checked, made to steal (over), further voices released for a
    heavy note (keyups), release tails stolen, judged by the DSP's room; the last note's rooms and need; the track's
    measured voice cost (load_meas) and what notes took since the last packet (load_pend);
  - stock's allocator: the held slots (HELD) and each slot's last owner track;
  - the DSP guard: voices left silent for time (SKIPS) and voices stolen by the guard (STEALS).

    python scripts/md16_probe.py --track 8 [--channel 7] [--retrig 0.25] [--hold 2.0] [--json OUT]

The addresses are the 2.1.0 main build's (544d41e5 .. d0bd1f97, src/dnfw/mods/waverider_code.json): the probe checks
the build id against --expect-crc when given. A take ends with all notes off and SILENCE s of quiet."""
from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "tools" / "dn2tools" / "src"))

from dn2tools.channel import TestChannel  # noqa: E402
from dn2tools.unit import MidoUnit  # noqa: E402

LAYOUT = pathlib.Path(__file__).resolve().parents[1] / "src/dnfw/mods/waverider_code.json"
U32 = ("load_checks", "load_over", "load_keyups", "load_last_need", "load_last_sum", "load_pend")
I32 = ("load_last_free", "load_last_vfree")
U32_MORE = ("load_tails", "load_by_room")
HELD = 0x4059DD1C                       # stock's allocator: the held slots (csrc/load/load.c HELD)
VOICES = 0x40288304                     # ... each slot's voice record (20 bytes; +1 the last owner track)
DSP_SKIPS = 0x2DE008                    # dnfw.perc.guard SKIPS (GUARD + 0x08)
DSP_STEALS = 0x2DDFEC                   # dnfw.perc.guard STEALS (INS_LO - 0x04)
VEL_LO, VEL_HI = 80, 120


def popcount(x: int) -> int:
    return bin(x & 0xFFFF).count("1")


class Probe:
    def __init__(self, unit: MidoUnit, ch: TestChannel, track: int, lay: dict):
        self.u, self.ch, self.t, self.lay = unit, ch, track, lay
        self.screen = False                     # --screen: the VOICE SETUP page's lit circles each poll (bench_plus's count)

    def u32(self, name: str) -> int:
        return struct.unpack(">I", self.ch.peek(self.lay[name], 4))[0]

    def read(self) -> dict:
        r = {n: self.u32(n) for n in U32 + U32_MORE if n in self.lay}
        for n in I32:
            if n in self.lay:
                v = self.u32(n)
                r[n] = v - (1 << 32) if v & 0x80000000 else v
        r["load_meas_t"] = struct.unpack(">H", self.ch.peek(self.lay["load_meas"] + 2 * self.t, 2))[0]
        r["load_voice_t"] = struct.unpack(">H", self.ch.peek(self.lay["load_voice"] + 2 * self.t, 2))[0]
        held = struct.unpack(">I", self.ch.peek(HELD, 4))[0]
        rec = self.ch.peek(VOICES, 20 * 16)
        owner = [rec[20 * v + 1] for v in range(16)]
        mine = sum(1 << v for v in range(16) if owner[v] == self.t)
        tl = self.u.tlm()
        if self.screen:
            import voicescreen
            r["screen"] = voicescreen.count(self.ch.screen())
        r.update(held=held & 0xFFFF, held_mine=popcount(held & mine), owned=popcount(mine),
                 tlm_sounding=tl.voices, tlm_skip=tl.skip_mask & 0xFFFF, slot_cost=list(tl.slot_cost),
                 d_pm=tl.d_pm)
        try:
            r["dsp_skips"] = self.ch.dsp_peek(DSP_SKIPS, 1)[0]
            r["dsp_steals"] = self.ch.dsp_peek(DSP_STEALS, 1)[0]
        except Exception as e:                    # (a build or moment with no mailbox answer: said, not guessed)
            r["dsp_err"] = repr(e)
        return r


def take(p: Probe, chan: int, notes: list[int], retrig: float | None, hold: float, poll: float,
         until: float = 1e9) -> list[dict]:
    vel = VEL_LO
    rows, t0 = [], time.monotonic()
    base = p.read()
    base["t"] = -1.0
    rows.append(base)
    for n in notes:
        vel = VEL_LO + (vel - VEL_LO + 7) % (VEL_HI - VEL_LO)
        p.u.note_on(chan, n, vel)
    next_hit = retrig or 1e9
    while (now := time.monotonic() - t0) < hold:
        r = p.read()
        r["t"] = round(now, 3)
        rows.append(r)
        if now >= next_hit and now < until:
            for n in notes:
                p.u.note_off(chan, n)
            for n in notes:
                vel = VEL_LO + (vel - VEL_LO + 7) % (VEL_HI - VEL_LO)
                p.u.note_on(chan, n, vel)
            next_hit += retrig
        p.u.wait(poll)
    for n in notes:
        p.u.note_off(chan, n)
    return rows


def show(rows: list[dict]) -> None:
    b = rows[0]
    for r in rows:
        d = {k: r.get(k, 0) - b.get(k, 0) for k in ("load_checks", "load_over", "load_keyups", "load_tails",
                                                     "load_by_room", "dsp_skips", "dsp_steals")}
        print(f"t {r['t']:5.2f}  held(track) {r['held_mine']:2d}  tlm>8000 {r['tlm_sounding']:2d}  skip {r['tlm_skip']:#06x}  "
              f"checks {d['load_checks']:3d} over {d['load_over']:3d} keyups {d['load_keyups']:3d} tails {d['load_tails']:3d} "
              f"by_room {d['load_by_room']:3d}  vfree {r.get('load_last_vfree')} bfree {r.get('load_last_free')} "
              f"need {r.get('load_last_need')} pend {r.get('load_pend')} meas {r['load_meas_t']} price {r['load_voice_t']}  "
              f"guard skips {d['dsp_skips']} steals {d['dsp_steals']}  D {r.get('d_pm')}  screen {r.get('screen')}", flush=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--track", type=int, required=True, help="1-based")
    ap.add_argument("--channel", type=int, default=None, help="0-based MIDI channel (default: track - 1)")
    ap.add_argument("--base-note", type=int, default=72)
    ap.add_argument("--voices", type=int, default=16)
    ap.add_argument("--retrig", type=float, default=0.25, help="0: struck once, held")
    ap.add_argument("--hold", type=float, default=2.0)
    ap.add_argument("--retrig-until", type=float, default=1e9, help="no re-strike after this many s (the notes stay held)")
    ap.add_argument("--poll", type=float, default=0.05)
    ap.add_argument("--silence", type=float, default=2.0)
    ap.add_argument("--json", default=None)
    ap.add_argument("--layout", default=str(LAYOUT), help="the slot's build's waverider_code.json (default: this tree's)")
    ap.add_argument("--screen", action="store_true", help="count the VOICE SETUP page's lit circles each poll (open it first)")
    a = ap.parse_args(argv)
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    u = MidoUnit()
    ch = TestChannel(u)
    t = a.track - 1
    chan = t if a.channel is None else a.channel
    p = Probe(u, ch, t, lay)
    if a.screen:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / "worktrees" / "bench-plan"))
        p.screen = True
    notes = [min(127, a.base_note + k) for k in range(a.voices)]
    try:
        rows = take(p, chan, notes, a.retrig or None, a.hold, a.poll, a.retrig_until)
    finally:
        u.all_notes_off()
    u.wait(a.silence)
    rows.append({**p.read(), "t": "after"})
    show([r for r in rows if r["t"] != "after"])
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"track": a.track, "retrig": a.retrig, "rows": rows}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
