"""vo6poly: a chord of N held keys on ONE Monomachine track (VO-6) at VOICES N, through both processors (emu_coupled.py).

2026-12-06 (the unit, build CRC 19c19217): a track on MONOMACHINE with engine VO-6 and VOICES 4 played ONE voice with 2..4 keys
held (spectrum: only the first note's pitch; the DSP's per-slot cost: slot 0 ~30k cycles, the other held slots idle), while
FM TONE on three slots played three notes. The gate's `chords` step (sharc_waverider_m5.step_chords) gives four notes to four
TRACKS (four slots, each its own track's record): never one track with several slots, so the coupled path of a chord on one
track was not covered.

Here: the build's ColdFire and DSP together (the build's own snapshot, the stock smoother modelled as stocknote does), track
TRACK put on type 6 with ENGN = VO-6 (the sound's parameter 29, word 0x5a00), VOICES set through the page's own setter, then
KEYS held APART periods apart. Per held period: each of the track's slots (the ColdFire's voice -> track table) and its
render's peak, the DSP's per-slot cost (smp_tlm_cost), stock's HELD word, the budget's counters, the guard's skips.
PASS: at least N of the track's slots render (peak > FLOOR) while the N keys are held.

Usage (bench):
  python -u scripts/emu_coupled_vo6poly.py --build X.syx --stock 1.12.syx --snapshot S [--keys 3] [--voices 4]
         [--engine-word 0x5a00] [--type 6] [--clock 0.84] [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
SN = importlib.import_module("emu_coupled_stocknote")          # its smoother model, keys and addresses

TRACK = 2                                                       # track 3
ENGN_AT = 20 + 2 * 29                                           # the sound's ENGN word (parameter 29; dnfw.perc.program.MONO_ENGN_REC)
ENGN_VO6 = 0x5A00                                               # VO-6 (the fifth engine: dnfw.mnm.machines.mono_knob(4) -> word)
HELD_WORD = 0x4059DD1C                                          # stock's held slots (csrc/load/load.c HELD)
APART, HOLD = 4, 40
LOAD_SYMS = ("load_checks", "load_over", "load_keyups", "load_tails", "load_by_room", "load_last_free", "load_last_vfree", "load_last_need")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--type", type=int, default=6, help="the machine type put on the track (6 MONOMACHINE; 51 ANALOG 2 ...)")
    p.add_argument("--engine-word", type=lambda s: int(s, 0), default=ENGN_VO6, help="ENGN's word (type 6 only)")
    p.add_argument("--voices", type=int, default=4, help="VOICES (0 DYN)")
    p.add_argument("--keys", type=int, default=3, help="keys held at once (1..4)")
    p.add_argument("--clock", type=float, default=None, help="give the DSP a clock whose idle frame reads this D (0.84: the unit's)")
    p.add_argument("--scale", type=float, default=0.9, help="the clock's memory-access scale (docs/guides/tools/coupled-emulator.md); the unit's VO-6 voice measured ~30k cycles, this model's ~14.5k at 0.9")
    p.add_argument("--budget-off", action="store_true", help="VOICE BUDGET off (csrc/load load_off = 1): only the DSP's guard limits")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    c = SN.Coupled(a.build, a.snapshot, a.stock, verbose=False)
    c.watchdog()
    SN.install_smoother_model(c)
    P = c.panel.panelin
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    syms = {n: lay[n] for n in LOAD_SYMS if n in lay}
    tlm = lay["smp_tlm_cost"]
    ck = c.dsp_clock(extra=0, scale=a.scale) if a.clock else None

    def key(code):
        return divmod(code - 1, 8)

    def held(code, on, n=3):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *key(code))
        c.periods(n)

    c.periods(8)
    owner = c.call(SN.OWNER_FN)[0]
    c.call(lay["smp_machine_commit"], owner + 0xF4, TRACK, a.type, 1, 1)
    c.periods(2)
    kit = c.long(SN.KIT)
    snd = kit + 52 + SN.STRIDE * TRACK
    if a.type == 6:
        c.poke(snd + ENGN_AT, struct.pack(">H", a.engine_word))
    c.periods(2)
    if a.budget_off:
        c.call(lay["set_flag_put"], 8, 1)      # SET_BUDGET_OFF: load_poll copies it into load_off
    vb, va = SN.set_track_voices(c, lay, TRACK, a.voices)
    print(f"  track {TRACK + 1}: type {c.read(snd + SN.SOUND_TYPE, 1)[0]}, ENGN word {c.read(snd + ENGN_AT, 2).hex()}, VOICES {vb} -> {va}",
          flush=True)
    held(SN.TRK, True)
    held(SN.TRIG1 + TRACK, True)
    held(SN.TRIG1 + TRACK, False)
    held(SN.TRK, False)
    c.periods(4)
    if not c.read(SN.KB_ON, 1)[0]:
        held(SN.KEYBOARD, True)
        held(SN.KEYBOARD, False)
    if ck:
        idle_end = c.clock_calibrate(a.clock)
        print(f"  idle end {idle_end:.0f} cycles: EXTRA {ck['extra']} (idle D {(idle_end + ck['extra']) / ck['P']:.3f})", flush=True)
        for _ in range(40):
            c.period()
    keys = [SN.NOTE_KEY + 2 * i for i in range(a.keys)]            # trig keys of the KEYBOARD: C, D, E ...
    down: dict[int, int] = {}
    for code in keys:
        ch, bit = key(code)
        c.machine.pc = P.press(c.machine.m, c.panel.profile, ch, bit, down.get(ch, 0))
        down[ch] = down.get(ch, 0) | 1 << bit
        c.periods(APART)
        vt = struct.unpack(">16I", c.read(SN.SLOT_TRACK, 64))
        now = {n: c.long(v) for n, v in syms.items()}
        for n in ("load_last_free", "load_last_vfree"):
            if n in now and now[n] & 0x80000000:
                now[n] -= 1 << 32
        print(f"    key {code}: slots {[v for v in range(16) if vt[v] == TRACK]} HELD {c.long(HELD_WORD):#x} "
              f"over {now.get('load_over')} bus {now.get('load_last_free')} voices {now.get('load_last_vfree')} "
              f"need {now.get('load_last_need')}", flush=True)
    rep = {"series": [], "keys": a.keys, "voices": a.voices}
    peaks = {v: 0.0 for v in range(16)}
    for k in range(HOLD):
        if not c.period():
            break
        vt = struct.unpack(">16I", c.read(SN.SLOT_TRACK, 64))
        costs = struct.unpack(">16H", c.read(tlm, 32))
        mine = [v for v in range(16) if vt[v] == TRACK]
        pk = {v: max(abs(x) for x in c.last_bufs[v]) for v in mine}
        if k >= 8:
            for v, x in pk.items():
                peaks[v] = max(peaks[v], x)
        heldw = c.long(HELD_WORD)
        row = {"k": k, "slots": mine, "held": heldw, "cost16": [costs[v] for v in mine],
               "peak": {v: round(x, 4) for v, x in pk.items()}}
        rep["series"].append(row)
        if k % 8 == 0:
            print(f"    period {k}: track slots {mine} HELD {heldw:#x} tlm {row['cost16']} peaks {row['peak']}", flush=True)
    st = {n: c.long(v) for n, v in syms.items()}
    from dnfw.perc import guard as G                                  # noqa: PLC0415
    st["voice_skips"], st["ins_skips"], st["limit"] = c.dsp_word(G.SKIPS), c.dsp_word(G.INS_SKIPS), c.dsp_word(G.LIMIT)
    st["tail"], st["steals"], st["skipmask"] = c.dsp_word(G.TAIL), c.dsp_word(G.STEALS), c.dsp_word(G.SKIPMASK)
    st["cost_perc"] = [c.dsp_word(G.COST_PERC + 4 * v) for v in range(4)]
    for n in ("load_last_free", "load_last_vfree"):
        if n in st and st[n] & 0x80000000:
            st[n] -= 1 << 32
    print(f"  counters: {st}", flush=True)
    sounding = sorted(v for v, x in peaks.items() if x > SN.FLOOR)
    print(f"  slots that rendered (peak > {SN.FLOOR}): {sounding}; peaks {({v: round(x, 4) for v, x in peaks.items() if x})}", flush=True)
    ok = len(sounding) >= a.keys and not c.halt
    rep.update(counters=st, sounding=sounding, ok=ok, halt=c.halt)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    print(("PASS" if ok else "FAIL") + f": {len(sounding)} of {a.keys} held keys sound", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
