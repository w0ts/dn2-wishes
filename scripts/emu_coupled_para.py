"""parachord: a PARA chord through both processors (emu_coupled.py), OS 1.12 (2026-11-17).

v0.57.1 on the unit (a8fbf921): PARA ON, a chord of 2..5 notes took one voice slot, as designed, but only its lowest
note sounded (scratch/unit-now/v571-checks.md). The ColdFire's allocator check (emu_para_onevoice) and the SHARC
runner's para runs (rows poked before the leader's note-on) both passed: neither had the TDM link bring the chord's
row, which came a period or more after the leader's note-on frame. Here the ColdFire and the DSP run together.

ENGINE (JUNO 57, ANALOG 2 51; JUNO 50 until 2026-11-29, retired; 23, 22 until 2026-11-18) is put on track 3 by MACHINE SEL's commit, PARA ON in its sound (MOD, the PARA
record), KEYBOARD on, then trig keys pressed one after another (a few periods apart) and held. Checks:
- the chord is ONE voice slot (the track's voices: one);
- the leader's row holds every pressed note, sounding (since 2026-11-17 the row rides in the voice's own frame words,
  csrc/para/one.c pv_out; read here from the DSP's working copy, which the PARA pass fills from the frame);
- every note of the row is heard in the leader's render: its fundamental (Hann-windowed Goertzel over the held
  periods) at least a tenth of the leader's own, and at least 4 x the same band in a PARA OFF run with the leader's
  key alone (its one voice: the leader's note alone, its own harmonics do not count as the others; 2026-11-25: until
  then the PARA OFF run pressed the three keys and took the leader's slot, which did not always hold its one note).

--unison U (2026-11-25, the User: each unison voice carries a copy of the whole PARA chord, with its own detune and
SPREAD, as stock's UNISON does for one note): the track's UNISON set ON with U voices a note and its SPREAD by stock's own
VOICE SETUP setters (0x4002916c, 0x40029252, 0x400293cc: the kit's voice setup, which the allocator's per-note count
0x4059da00 and stock's per-voice detune and pan follow), then the same 3 keys PARA ON, and one key PARA OFF (stock's
UNISON of one note) for the reference. Checks:
- U voice slots, each with its own row holding the 3 notes (a copy of the chord a unison voice);
- every note heard in every copy (its fundamental at least a tenth of the copy's own note, and at least 4 x the same band
  in the PARA OFF copy's render, which plays the leader's note alone);
- each copy detuned as stock detunes it, read exactly in the DSP: each copy's slot's note cell (stock's pitch for the
  slot, 0x254b14 + 4 v, the copy's detune in it) the same as the PARA OFF copy's of the same rank within 0.5 cent, the
  copies more than 5 cents apart; every joined note of a copy has its shadow, at that slot's pitch plus its offset
  (its block's pitch word, within 0.1 cent: the shadows ride the copy's own detuned pitch). (A first version measured
  the audio's peaks: a 75 ms window cannot place a partial within a few cents beside the chord's other notes; those
  peaks are kept as information.)
- each copy panned as stock pans it (SPREAD): the track's stereo block (0x259f68 + 0x100 t, L, R; stock's output stage
  0x1c244d sums each voice's mono buffer into it, panned) fitted as gains x each copy's mono buffer: each copy's (L, R)
  gains the PARA OFF copy's of the same rank within 2 % (whether stock's own copies sit apart is reported).
The chord is the one after a chord numbered 15 (2026-12-18, the DN2: every 16th chord played its first note alone): every
slot's chord and places are set to number 15 before the keys, so their next numbers are the wrapped ones; the DSP has no
chord on the slot (a chord that has ended). Until then every run played a slot's chord number 1.
Usage (bench):
  python -u scripts/emu_coupled_para.py --build X.syx --stock 1.12.syx --snapshot S [--engine 23] [--unison U]
      [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
SN = importlib.import_module("emu_coupled_stocknote")       # its smoother model, keys and addresses

TRACK = 2                                    # track 3
MOD_AT = 20 + 2 * 37                         # the sound's MOD (PARA) value (emu_para_onevoice.MOD_AT)
KEYS = (SN.NOTE_KEY, SN.NOTE_KEY + 2, SN.NOTE_KEY + 4)       # three trig keys of the KEYBOARD
APART, HOLD, SKIP = 4, 112, 24               # periods between key presses, held periods, periods left out first
RATE = 48000
CHORD, SEQ_AT, PLACE_SEQS = 168, 2, [8 + 4 * k + 2 for k in range(10)]      # one.h pv_chord: the chord's number, its places'
# stock 1.12's VOICE SETUP (emu_voice_overview.py; 0x40029252 clamps the amount to 1..15, the allocator's count is
# amount + 1 when UNISON is on, 0x4002a600..0x4002a612)
UI_OWNER, VS_HOLDER, VS_OBJ = 0x4018AC5A, 0x4003E41A, 0x40030AF8
VS_SET_UNISON, VS_SET_AMOUNT, VS_SET_SPREAD = 0x4002916C, 0x40029252, 0x400293CC
PER_NOTE = 0x4059DA00
SPREAD = 100
TRACK_STEREO = 0x259F68                      # + 0x100 bucket: L 32 floats, R at + 0x80 (docs/research/sharc/link-research.md)
NOTE_CELLS = 0x254B14                        # stock's per-slot note cell, float semitones (dnfw.perc.program NOTE_CELLS)
VW_PITCH = 249                               # a slot's (or a shadow's) "pitch" word (dnfw.mnm.core VW)


def level(x: list[float], f: float) -> float:
    """the Hann-windowed magnitude of X at F Hz (Goertzel), per sample"""
    n = len(x)
    w = 2 * math.cos(2 * math.pi * f / RATE)
    s1 = s2 = 0.0
    for k, v in enumerate(x):
        s0 = v * (0.5 - 0.5 * math.cos(2 * math.pi * k / (n - 1))) + w * s1 - s2
        s2, s1 = s1, s0
    return math.sqrt(max(0.0, s1 * s1 + s2 * s2 - w * s1 * s2)) / n


def hz(note: float) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


def cents(x: list[float], note: float) -> float:
    """the pitch of X's partial nearest NOTE, in cents from NOTE: the peak of a Goertzel scan, +-100 cents in 1 cent
    steps, then a parabola through the peak and its neighbours"""
    grid = [(c, level(x, hz(note + c / 100.0))) for c in range(-100, 101)]
    k = max(range(len(grid)), key=lambda i: grid[i][1])
    if 0 < k < len(grid) - 1:
        a, b, c = grid[k - 1][1], grid[k][1], grid[k + 1][1]
        den = a - 2 * b + c
        return grid[k][0] + (0.5 * (a - c) / den if den else 0.0)
    return float(grid[k][0])


def gains(stereo: list[tuple[list[float], list[float]]], bufs: dict[int, list[float]]) -> dict[int, tuple[float, float]]:
    """each slot's (L, R) gain: the track's stereo block fitted (least squares) as gains x each slot's mono buffer"""
    import numpy as np
    vs = sorted(bufs)
    L = [x for blk in stereo for x in blk[0]]
    R = [x for blk in stereo for x in blk[1]]
    m = min([len(L)] + [len(bufs[v]) for v in vs])
    A = np.array([bufs[v][:m] for v in vs]).T
    L, R = np.array(L[:m]), np.array(R[:m])
    gl = np.linalg.lstsq(A, L, rcond=None)[0]
    gr = np.linalg.lstsq(A, R, rcond=None)[0]
    return {v: (float(gl[i]), float(gr[i])) for i, v in enumerate(vs)}


def set_unison(c, unison: int) -> dict:
    """track 3's UNISON ON, UNISON voices a note, SPREAD, through stock's VOICE SETUP setters -> what the allocator reads"""
    vs = c.call(VS_OBJ, c.call(VS_HOLDER, c.call(UI_OWNER)[0])[0])[0]
    c.call(VS_SET_UNISON, vs, TRACK, 1)
    c.call(VS_SET_AMOUNT, vs, TRACK, unison - 1)
    c.call(VS_SET_SPREAD, vs, TRACK, SPREAD)
    c.periods(6)
    return {"per_note": c.read(PER_NOTE + TRACK, 1)[0], "spread": c.read(0x4059DAD8 + TRACK, 1)[0]}


def wrap_numbers(c, lay: dict) -> None:
    """every slot's chord number and place numbers at 15: the next ones wrap"""
    for v in range(16):
        for at in (SEQ_AT, *PLACE_SEQS):
            c.poke(lay["pv_ch"] + CHORD * v + at, b"\x0f")


def play(a, para: int, keys=KEYS, unison: int = 0) -> dict:
    """one run: ENGINE on track 3, PARA PARA, KEYS pressed APART periods apart and held HOLD periods -> the track's
    voices, each voice's render over the held periods, the leader's row; with UNISON, the track's UNISON set first and
    its stereo block kept a period"""
    c = SN.Coupled(a.build, a.snapshot, a.stock, verbose=False)
    c.watchdog()
    SN.install_smoother_model(c)
    P = c.panel.panelin

    def key(code):
        return divmod(code - 1, 8)

    def held(code, on, n=3):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *key(code))
        c.periods(n)

    ks = c.kit_stored                        # (2026-11-20) the kit stored at the resume, as a boot has it (emu_coupled)
    if ks and "deps" in ks:
        print(f"    the kit stored at the resume: {ks['sounds']} sounds, track 3's [LFO, A, D, C] "
              f"{[[hex(y) if j else y for j, y in enumerate(x[1:])] for x in ks['deps'] if x[0] == TRACK]}", flush=True)
    elif ks:
        print(f"    the kit NOT stored at the resume: {ks['skipped']}", flush=True)
    c.periods(8)
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    owner = c.call(SN.OWNER_FN)[0]
    c.call(lay["smp_machine_commit"], owner + 0xF4, TRACK, a.engine, 1, 1)
    c.periods(2)
    SN.set_track_voices(c, lay, TRACK)       # (v0.78 puts it on VOICES 1: back on DYN, for UNISON's copies and the chord's
                                             # slot among the shared pool's, as before)
    kit = c.long(SN.KIT)
    snd = kit + 52 + SN.STRIDE * TRACK
    c.poke(snd + MOD_AT, struct.pack(">H", para << 8))
    c.periods(4)
    uni = set_unison(c, unison) if unison else {}
    held(SN.TRK, True)
    held(SN.TRIG1 + TRACK, True)
    held(SN.TRIG1 + TRACK, False)
    held(SN.TRK, False)
    c.periods(4)
    if not c.read(SN.KB_ON, 1)[0]:
        held(SN.KEYBOARD, True)
        held(SN.KEYBOARD, False)
    wrap_numbers(c, lay)
    renders: dict[int, list[float]] = {}
    stereo: list[tuple[list[float], list[float]]] = []
    down: dict[int, int] = {}                # each key pressed and left held: the group's held keys passed along
    for code in keys:                        # (panelin.press sets the whole group of eight: the others held too)
        ch, bit = key(code)
        c.machine.pc = P.press(c.machine.m, c.panel.profile, ch, bit, down.get(ch, 0))
        down[ch] = down.get(ch, 0) | 1 << bit
        c.periods(APART)
    lay_pv = {k: lay[k] for k in ("pv_starts", "pv_joins", "pv_rels", "pv_taken") if k in lay}
    print(f"    after the keys: {', '.join(f'{k} {c.long(v)}' for k, v in lay_pv.items())}, the sound's type "
          f"{c.read(snd + 0xDE, 1)[0]} MOD {c.read(snd + MOD_AT, 2).hex()}", flush=True)
    for k in range(HOLD):
        if not c.period():
            break
        vt = struct.unpack(">16I", c.read(SN.SLOT_TRACK, 64))
        if k >= SKIP:
            for v in range(16):
                if vt[v] == TRACK:
                    renders.setdefault(v, []).extend(c.last_bufs[v])
            if unison:
                blk = TRACK_STEREO + 0x100 * TRACK
                stereo.append((c.dsp_floats(blk, 32), c.dsp_floats(blk + 0x80, 32)))
    SM = importlib.import_module("dnfw.sampler.machines")
    pool = importlib.import_module("dnfw.sampler.live").layout().pool
    rows = {}
    for s in range(16):
        w = [c.dsp_word(pool + SM.PV_TABLE + 4 * (SM.PV_ROW_WORDS * s + j)) for j in range(SM.PV_ROW_WORDS)]
        h = [x for v in w for x in (v & 0xFFFF, v >> 16)]
        if h[0] & 0x8000:
            rows[s] = {"lead": h[0] & 0x7F, "number": h[0] >> 8 & 15, "places": [((p & 0xFF) ^ 0x80) - 0x80 for p in h[1:11]
                                                       if p & 0x400 and p & 0x200]}
    print(f"    link: smp_tables {struct.unpack('>i', c.read(lay['smp_tables'], 4))[0]}, pv_ends "
          f"{c.long(lay['pv_ends'])}; the rows' first words {[hex(c.dsp_word(pool + SM.PV_TABLE + 4 * j)) for j in range(12)]}",
          flush=True)
    pitch = shadows = None
    if unison:                               # each slot's pitch (stock's note cell, the copy's detune in it) and every
        PA = importlib.import_module("dnfw.engines.analog2.para")   # shadow's (its block's "pitch" word, its owner, place)
        pitch = {v: c.dsp_floats(NOTE_CELLS + 4 * v, 1)[0] for v in range(16)}
        shadows = []
        pool = c.dsp_word(PA.POOLP)          # (2026-12-18: an area of ANALOG 2's and JUNO's lamps; 0: neither LIVE)
        for b in range(PA.POOL_N if pool else 0):
            meta = c.dsp_word(pool + PA.BLOCK * b + 4 * PA.META)
            if meta & PA.M_USE:
                off = (meta >> PA.M_OFF) & 0xFF
                shadows.append({"slot": meta & 15, "off": off - 256 if off & 0x80 else off,
                                "pitch": c.dsp_floats(pool + PA.BLOCK * b + 4 * VW_PITCH, 1)[0]})
    for code in reversed(keys):
        ch, bit = key(code)
        down[ch] &= ~(1 << bit)
        c.machine.pc = P.release(c.machine.m, c.panel.profile, ch, bit, down[ch])
        c.periods(2)
    c.periods(8)
    voices = sorted(v for v, x in renders.items() if max((abs(y) for y in x), default=0.0) > SN.FLOOR)
    return {"voices": voices, "renders": renders, "rows": rows, "halt": c.halt, "stereo": stereo, "unison": uni,
            "pitch": pitch, "shadows": shadows}


def say(good: bool, text: str) -> bool:
    print(("  ok    " if good else "  FAIL  ") + text, flush=True)
    return good


def unison_main(a) -> int:
    """--unison U: U copies of a 3-note PARA chord, each heard whole, detuned and panned as stock's UNISON of one note"""
    U = a.unison
    on = play(a, 3, unison=U)
    print(f"  PARA ON, UNISON {U}: voices {on['voices']}, rows {on['rows']}, {on['unison']}, halt {on['halt']}",
          flush=True)
    rep: dict = {"engine": a.engine, "unison": U, "on": {k: on[k] for k in ("voices", "rows", "halt", "unison")}}
    ok = say(not on["halt"] and on["unison"].get("per_note") == U and on["unison"].get("spread") == SPREAD,
             f"stock's per-note count and SPREAD {on['unison']} (want {U}, {SPREAD})")
    copies = on["voices"]
    ok &= say(len(copies) == U and all(v in on["rows"] and len(on["rows"][v]["places"]) == len(KEYS)
                                       and on["rows"][v]["number"] == 1 for v in copies),        # (the number after 15)
              f"{len(copies)} voice slots (want {U}), each a row of the {len(KEYS)} notes: "
              f"{ {v: on['rows'].get(v) for v in copies} }")
    if not ok:
        print("FAIL", flush=True)
        return 1
    off = play(a, 0, keys=KEYS[:1], unison=U)
    print(f"  PARA OFF, UNISON {U}, one key: voices {off['voices']}, halt {off['halt']}", flush=True)
    ok &= say(not off["halt"] and len(off["voices"]) == U, f"PARA OFF: {len(off['voices'])} copies of the one note")
    if not ok:
        print("FAIL", flush=True)
        return 1
    base = on["rows"][copies[0]]["lead"]
    n = min(min(len(on["renders"][v]) for v in copies), min(len(off["renders"][v]) for v in off["voices"]))
    # every note in every copy
    for rank, (v, w) in enumerate(zip(copies, off["voices"])):
        x, y = on["renders"][v][:n], off["renders"][w][:n]
        own = level(x, hz(base))
        for o in on["rows"][v]["places"]:
            lv, lw = level(x, hz(base + o)), level(y, hz(base + o))
            good = o == 0 or (lv >= 0.1 * own and lv >= 4 * lw)
            rep.setdefault("levels", {}).setdefault(str(v), {})[o] = [round(lv, 6), round(lw, 6)]
            ok &= say(own > 0 and good, f"copy {rank} (slot {v}): note {base + o} (+{o}) {lv:.5f}, PARA OFF's copy "
                                        f"(the leader's note alone) {lw:.5f}, the copy's own {own:.5f}")
    # the detune: exact, from the DSP (each slot's note cell; each shadow's pitch word), the audio cents as information
    # (each copy's detune and pan follow its copy index, 0x40026ad2 / 0x4002736c, not its slot: the copies are paired
    # with PARA OFF's by their pitch order)
    p_on = {v: on["pitch"][v] for v in copies}
    p_off = {w: off["pitch"][w] for w in off["voices"]}
    copies = sorted(copies, key=lambda v: p_on[v])
    offs = sorted(off["voices"], key=lambda w: p_off[w])
    d_on = [round(100 * (p_on[v] - base), 2) for v in copies]
    d_off = [round(100 * (p_off[w] - base), 2) for w in offs]
    rep["detune_cents"] = {"on": d_on, "off": d_off}
    rep["audio_cents"] = {"on": [round(cents(on["renders"][v][:n], base), 1) for v in copies],
                          "off": [round(cents(off["renders"][w][:n], base), 1) for w in offs]}
    ok &= say(all(abs(x - y) <= 0.5 for x, y in zip(d_on, d_off)) and max(d_off) - min(d_off) > 5.0,
              f"each copy's own note at the detune of stock's UNISON copy of the same rank (its note cell): PARA ON "
              f"{d_on}, PARA OFF {d_off} cents (the audio's peaks, information: {rep['audio_cents']})")
    sh = on["shadows"] or []
    rep["shadows"] = sh
    for v in copies:
        mine = {x["off"]: round(100 * (x["pitch"] - p_on[v] - x["off"]), 3) for x in sh if x["slot"] == v}
        want = {o for o in on["rows"][v]["places"] if o}
        ok &= say(set(mine) == want and all(abs(e) <= 0.1 for e in mine.values()),
                  f"copy at slot {v}: a shadow for each joined note {sorted(want)}, each at the copy's own pitch + its "
                  f"offset (error in cents {mine})")
    # the SPREAD (pan)
    g_on, g_off = gains(on["stereo"], {v: on["renders"][v] for v in copies}), \
        gains(off["stereo"], {w: off["renders"][w] for w in offs})
    rep["gains"] = {"on": {str(v): g_on[v] for v in copies}, "off": {str(w): g_off[w] for w in offs}}
    near = lambda p, q: all(abs(x - y) <= 0.02 * max(abs(y), 1e-6) + 1e-4 for x, y in zip(p, q))   # noqa: E731
    lr = [g_off[w][0] / (g_off[w][1] or 1e-9) for w in offs]
    rep["pan_spread_seen"] = max(lr) - min(lr) > 0.05          # (information: stock's own copies apart or not)
    ok &= say(all(near(g_on[v], g_off[w]) for v, w in zip(copies, offs)),
              f"each copy panned as stock's UNISON copy of the same rank (L, R gains; stock's copies apart: "
              f"{rep['pan_spread_seen']}): PARA ON "
              f"{[tuple(round(z, 4) for z in g_on[v]) for v in copies]}, PARA OFF "
              f"{[tuple(round(z, 4) for z in g_off[w]) for w in offs]}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--engine", type=int, default=57, help="the machine type: 57 JUNO (50 retired), 51 ANALOG 2")
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--json", default=None)
    p.add_argument("--unison", type=int, default=0, help="UNISON voices a note (2..16); 0: UNISON off")
    a = p.parse_args()
    if a.unison:
        return unison_main(a)
    on = play(a, 3)
    print(f"  PARA ON: voices {on['voices']}, rows {on['rows']}, halt {on['halt']}", flush=True)
    rep: dict = {"engine": a.engine, "on": {k: on[k] for k in ("voices", "rows", "halt")}}
    ok = not on["halt"] and len(on["voices"]) == 1 and on["voices"][0] in on["rows"]
    lead_slot = on["voices"][0] if on["voices"] else None
    row = on["rows"].get(lead_slot) if lead_slot is not None else None
    ok &= bool(row) and len(row["places"]) == len(KEYS) and row["number"] == 1      # (the number after 15)
    print(("  ok    " if ok else "  FAIL  ") + f"one voice slot, its row holds the {len(KEYS)} notes "
          f"(slot {lead_slot}, row {row})", flush=True)
    if ok:
        # (2026-11-25) the reference is the leader's note ALONE: PARA OFF with its key only. With the three keys PARA OFF
        # the leader's slot did not hold its one note for the whole window (JUNO: 0.00057 in note 65's band on lp6, vf2
        # and pu1, 0.00022 on other runs, where its own note alone has ~0.0001), and the check failed or passed by run
        off = play(a, 0, keys=KEYS[:1])
        print(f"  PARA OFF, the leader's key alone: voices {off['voices']}, halt {off['halt']}", flush=True)
        x = on["renders"][lead_slot]
        y = off["renders"][off["voices"][0]] if len(off["voices"]) == 1 else []
        ok &= say(len(off["voices"]) == 1, f"PARA OFF, one key: one voice ({off['voices']})")
        base = row["lead"]
        lv = {o: (level(x, hz(base + o)), level(y[:len(x)], hz(base + o)) if y else 0.0) for o in row["places"]}
        lead = lv.get(0, (0.0, 0.0))[0]
        rep["levels"] = {o: [round(v, 6), round(w, 6)] for o, (v, w) in lv.items()}
        for o, (v, w) in sorted(lv.items()):
            good = o == 0 or (v >= 0.1 * lead and v >= 4 * w)
            ok &= lead > 0 and good
            print(("  ok    " if good else "  FAIL  ") + f"note {base + o} (+{o}): {v:.5f} in the chord's render, "
                  f"{w:.5f} in PARA OFF's leader alone, the leader's own {lead:.5f}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
