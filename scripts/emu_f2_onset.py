"""FILTER 2 at a note's start, through both processors (emu_coupled.py: the ColdFire and the DSP, the DSP's clock
calibrated to the DN2's idle D). The 2026-12-26 report (the User's DN2: 20-50 ms of a note unfiltered, then FILTER 2
engages); csrc/filter2/f2.c f2_frame, csrc/sampler/link.c (the urgent packet, 2026-12-27).

Track 2's sound gets FILTER 2 LOWPASS 4 at FREQ 0 (direct: wish_put of its WT_FLT2 field, as the page's put()), so a
filtered block is near silence and an unfiltered one is the voice itself. Then short KEYBOARD notes on track 2, each on a
new voice slot (stock's rotation: the slot last played no track, so its FILTER 2 words were OFF). Two phases:
  idle     nothing else on the link;
  traffic  the link's other kinds kept busy beside it: TAPE's PGAIN words (ins_tpg_gen moved every period, direct), so
           a packet of theirs is always waiting, as the DN2's own traffic (the Wishes app, the mixer's meters) does.
For each note: the period its voice started (stock's voice record), then the first period whose block of that voice is
quiet (RMS under 1 % of the loudest block before it): the periods it played unfiltered.

Checked: every note's voice is filtered by the 2-block floor (FLOOR periods after its start: the ColdFire packs the voice in
the frame its track changes, the link sends its words, slots then header, at once) in both phases; no ColdFire fault.
The build before the urgent packet (the control) is at the floor when idle, and far past it (or never) with traffic.

    python -u scripts/emu_f2_onset.py --build X.syx --stock STOCK.syx --snapshot S [--layout L] [--notes 4] [--json OUT]
"""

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
Coupled = importlib.import_module("emu_coupled").Coupled
SN = importlib.import_module("emu_coupled_stocknote")
SCRATCH = importlib.import_module("emu_live_ctl").SCRATCH

KIT, STRIDE = 0x800052A0, 1163
TRK, KEYBOARD, TRIG1, NOTE_KEY = 16, 18, 25, 33
WT_FLT2 = 0x0015
VREC = 0x40288304                                               # stock's voice records, 20 bytes (emu_f2_seq.py)
TRACK = 1                                                       # track 2
ROUTE_FRAME = 0xA5A                                             # the frame's slot map: halfword s = the track slot s plays
FLOOR = 3                                                       # the voice's first block is the period after its start:
                                                                # 2 blocks unfiltered at most, the 3rd filtered
HELD, GAP = 6, 16                                               # periods a note is held; between notes


def field(freq: int) -> bytes:
    """f2.h V_*: TYPE G DRIV KEY.T ENV MIX PAR RES FREQ(hi, lo) ATK DEC SUS REL DEL RSET BASE WDTH BW.RT VERSION"""
    return bytes([2, 0, 0, 0, 64, 127, 0, 0, freq, 0, 0, 64, 0, 64, 0, 0, 0, 127, 0, 3])


def rms(xs) -> float:
    return math.sqrt(sum(x * x for x in xs) / len(xs)) if all(math.isfinite(x) for x in xs) else math.inf


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--notes", type=int, default=4, help="notes a phase")
    p.add_argument("--idle", type=float, default=0.717)
    p.add_argument("--control", action="store_true", help="the build before the urgent packet: print, do not judge")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True)
    c.watchdog()
    SN.install_smoother_model(c)
    P = c.panel.panelin
    results = []

    def check(name, ok, detail=""):
        results.append((name, bool(ok)))
        print(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail else ""), flush=True)

    def key(code, on):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *divmod(code - 1, 8))

    def held(code, on, n=2):
        key(code, on)
        c.periods(n)

    def voices():
        raw = c.read(VREC, 320)
        return [(raw[20 * v + 1], struct.unpack(">I", raw[20 * v + 8:20 * v + 12])[0]) for v in range(16)]

    from dnfw.filter2 import design as FD
    pkt_cf = lay["f2_pkt"]

    def map_row():
        """(2026-12-29, F2ATK) the period's frame (its slot map, the note and filter-envelope trigger bits), FILTER 2's words
        as the ColdFire packed them and as the DSP holds them (w1, w3), the DSP's ON bits"""
        fr = c.last_frame
        hw = lambda o: struct.unpack(">H", fr[o:o + 2])[0]
        cf = struct.unpack(">66I", c.read(pkt_cf, 4 * 66))
        return {"map": [hw(ROUTE_FRAME + 2 * v) for v in range(16)], "t34": hw(34), "t38": hw(38),
                "cf_w1": [cf[2 + 4 * v + 1] for v in range(16)], "cf_w3": [cf[2 + 4 * v + 3] for v in range(16)],
                "dsp_w1": [c.dsp_word(FD.slots_ddr() + 16 * v + 4) or 0 for v in range(16)],
                "dsp_w3": [c.dsp_word(FD.slots_ddr() + 16 * v + 12) or 0 for v in range(16)],
                "dsp_on": (c.dsp_word(FD.pkt_ddr() + 4) or 0) & 0xFFFF}

    c.dsp_clock()
    c.periods(4)
    idle_end = c.clock_calibrate(a.idle)
    if struct.unpack(">i", c.read(lay["smp_tables"], 4))[0] != 2:   # (direct, as emu_coupled_f2.py: the warm DSP side
        c.poke(lay["smp_tables"], struct.pack(">i", 2))             # never asks for the tables, so no FILTER 2 words)
    held(TRK, True)
    held(TRIG1 + TRACK, True)
    held(TRIG1 + TRACK, False)
    held(TRK, False)
    if not c.read(SN.KB_ON, 1)[0]:
        held(KEYBOARD, True)
        held(KEYBOARD, False)
    kit = c.long(KIT)
    c.poke(SCRATCH + 0x400, field(0))
    put = c.call(lay["wish_put"], kit + 52 + STRIDE * TRACK, WT_FLT2, SCRATCH + 0x400, 20)[0]
    check("track 2: FILTER 2 LOWPASS 4 at FREQ 0 put in its sound's record", put == 0, f"wish_put {put}")
    c.periods(40)
    tpg = lay["ins_tpg_gen"]
    rep = {"idle_end": idle_end, "phases": {}}
    prev = voices()
    for phase in ("idle", "traffic"):
        notes, rows, maps = [], [], []
        for n in range(a.notes):
            for i in range(GAP):
                if phase == "traffic":
                    c.poke(tpg, struct.pack(">I", (c.long(tpg) + 1) & 0xFFFFFFFF))
                if i == 0:
                    key(NOTE_KEY, True)
                if i == HELD:
                    key(NOTE_KEY, False)
                if not c.period():
                    check(f"{phase}: the periods run", False, str(c.halt))
                    break
                now = voices()
                for v in range(16):
                    if now[v][1] != prev[v][1] and now[v][0] == TRACK:
                        notes.append({"note": n, "voice": v, "start": len(rows)})
                prev = now
                rows.append([rms(c.last_bufs[v]) for v in range(16)])
                maps.append(map_row())
        for nt in notes:
            v, k0 = nt["voice"], nt["start"]
            levels = [r[v] for r in rows[k0:k0 + GAP]]
            peak, quiet = 0.0, None
            for k, x in enumerate(levels):
                if k and peak > 0 and x < 0.01 * peak:
                    quiet = k
                    break
                peak = max(peak, x)
            nt.update({"filtered_after": quiet, "levels": [float(f"{x:.3g}") for x in levels[:FLOOR + 3]]})
        for nt in notes:
            v, k0 = nt["voice"], nt["start"]
            seen = []
            for k in range(max(0, k0 - 1), min(len(maps), k0 + FLOOR + 1)):
                m = maps[k]
                seen.append({"period": k - k0, "map": m["map"][v], "t34": m["t34"] >> v & 1, "t38": m["t38"] >> v & 1,
                             "cf_type": m["cf_w1"][v] >> 28, "cf_w3": hex(m["cf_w3"][v]), "dsp_type": m["dsp_w1"][v] >> 28,
                             "dsp_w3": hex(m["dsp_w3"][v]), "dsp_on": m["dsp_on"] >> v & 1})
            nt["map"] = seen
            print(f"  [{phase}] v{v}: " + "; ".join(" ".join(f"{k}={x}" for k, x in s.items()) for s in seen), flush=True)
            trig = [s for s in seen if s["t34"] or s["t38"]]
            check(f"{phase}: voice {v}'s note: the frame's trigger is on slot {v} and its slot map names track {TRACK + 1} "
                  "(ColdFire voice = DSP slot)", trig and all(s["map"] == TRACK for s in trig), json.dumps(seen))
        rep["phases"][phase] = notes
        print(f"  [{phase}] " + "; ".join(f"v{nt['voice']} filtered after {nt['filtered_after']} periods {nt['levels']}"
                                         for nt in notes), flush=True)
        late = [nt for nt in notes if nt["filtered_after"] is None or nt["filtered_after"] > FLOOR]
        if not a.control:
            check(f"{phase}: every note on a new voice ({len(notes)}) filtered by the 2-block floor ({FLOOR} periods "
                  "after its start)", len(notes) == a.notes and not late,
                  json.dumps([(nt["voice"], nt["filtered_after"]) for nt in notes]))
    check("no ColdFire fault", not c.faults(), str(c.faults()[:3]))
    failed = [name for name, ok in results if not ok]
    rep["results"] = results
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    print(("FILTER 2 ONSET OK" if not failed else "FILTER 2 ONSET FAIL") + f": {len(results) - len(failed)}/{len(results)}",
          flush=True)
    return len(failed)


if __name__ == "__main__":
    raise SystemExit(main())
