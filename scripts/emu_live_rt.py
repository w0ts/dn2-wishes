"""Live control in real time on the emulator (2026-12-03, csrc/livectl/rt.c, docs/design/live-control/live-control.md
"Timing"): do the notes and the playhead leave in the MIDI-out task's pass that sends stock's MIDI out for the same
moment, whatever the UI does?

The ColdFire alone on the coupled emulator in faithful timing (the UI gets what the ISRs leave of a frame, as on the
unit); stock's MIDI-out task runs by itself in the UI slice (the RTOS switches to it), its passes observed
(emulib/mout.py). On the unit the task (prio 8) runs as soon as the audio ISR posts; here it runs when the UI slice
yields, so the ms below are the emulator's, the passes are the unit's: what goes in one pass goes in one pass there.
Track 1 is made a MIDI track on channel 1 (so stock sends real note-ons), track 3 an audio track; the plan is
emu_live_ctl.py's. Logged:
  - stock's own moments: each record the audio ISR releases (0x40026186: a note, type 0; a track's step change,
    type 9) with the ISR's now; each MIDI-out pass (its message's now); the MIDI bytes each pass sends (0x4012a36c);
    each sequencer tick (0x400d99de, where stock sends the MIDI clock);
  - ours: every SysEx handed to stock's sender (0x401236d2), with the pass it was sent in (-1: not in a pass, the UI).
Then each pushed note is matched to stock's note-on (track 1) or its record's release (track 3), and each pushed step
change to that step's type-9 release: the gap in MIDI-out passes and in ms (frames / 1.5), min / median / max.

    --load none   nothing else happens
    --load ui     a knob turn every 8 periods and a page change (a full page redraw) every 60, all the run
    --control     the build is the control (today's main: the push from the UI pass; LIVE ON notes only)

PASS (not --control): every note and every step change in the same pass as stock's (gap 0), none lost, none late,
the pushed notes and steps exactly the plan's, every track's playhead every step.

Usage (bench): python -u scripts/emu_live_rt.py --build X.syx --stock-image STOCK.syx --snapshot S [--load ui]
              [--control] [--steps 16] [--loops 2] [--json OUT]"""

from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import struct

import emu_live_ctl as L                # (first: it puts src/ on the path; this script's folder is on it already)
import emu_jump as J
from emu_coupled import CF_FRAME
from emulib.mout import MidiOut
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UcError
from unicorn import m68k_const as K

HERE = pathlib.Path(__file__).resolve().parent

REL_SITE = 0x40026186                   # the audio ISR's per-record dispatch: a0 the record released (0: none)
MOUT_SEND = 0x4012A36C                  # the MIDI-out task's flush (len, buf) through OUTPUT TO
TICK_ENTRY = 0x400D99DE                 # the sequencer's tick ISR (the MIDI clock goes from here)
AUDIO_EXITS = (0x40026F2C, 0x40026F68)  # where lc_isr goes back to the audio ISR (it posts, it does not)
DIN_TX = 0x40002612                     # stock's DIN MIDI writer (len, buf): waits for room in a ring the UART's DMA drains
MIDI_EN = 0x446173C4                    # the MIDI-out task's copy: bit 0 of the u32 at +4 x (0x38c + t), a track's MIDI on
MIDI_CH = 0x446173F4                    # ... its channel at +202 t + 134 (-1 off)
KNOB_A = 0
PAGE_KEYS = (2, 3, 4, 5)                # SYN, FLTR, AMP, FX
LC_NOTES, LC_STEPS = 0x01, 0x04


def stats(xs: list[float]) -> dict:
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "min": min(xs), "median": statistics.median(xs), "max": max(xs)}


class Run:
    def __init__(self, a) -> None:
        self.a = a
        self.c = c = L.Paced(a.build, a.snapshot, a.stock_image, dsp=False)
        self.m, self.uc = c.machine, c.uc
        code = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())
        self.lay = code["layout"] if not a.control else {}
        self.sent: list[dict] = []
        self.rels: list[dict] = []
        self.mbytes: list[dict] = []
        self.ticks: list[int] = []
        # our instructions by context: the sequencer's tick ISR, the audio ISR (lc_isr to its two exits), the MIDI-out
        # task's passes, the MIDI input task's requests, the rest (the UI); "audio_calls": lc_isr's entries
        self.cost = {"tick": 0, "audio": 0, "mout": 0, "ui": 0, "rx": 0, "audio_calls": 0}
        self.in_rx = False
        self.in_audio = False
        self.mo = MidiOut(c)
        self._disk()
        self._usb(code)
        for va, fn in ((L.SYSEX_SEND, self._on_send), (REL_SITE, self._on_rel), (MOUT_SEND, self._on_mout),
                       (TICK_ENTRY, self._on_tick)):
            self.uc.hook_add(UC_HOOK_CODE, fn, begin=va, end=va)
        self.m.write(L.SYSEX_SEND, bytes.fromhex("70004e75"))
        # no UART or DMA here: the DIN ring never drains and, once full (knob turns on a MIDI track send CCs), the
        # MIDI-out task's pass waits for room forever. The UART takes every byte at once (the bytes are captured at
        # MOUT_SEND, before)
        self.m.write(DIN_TX, bytes.fromhex("70004e75"))
        self.m.flush()

    def _disk(self) -> None:
        disk: dict[int, bytes] = {}
        uc = self.uc

        def blk(uc_, address, size, user):
            sp = uc.reg_read(K.UC_M68K_REG_A7)
            sector, n, buf = struct.unpack(">3I", bytes(uc.mem_read(sp + 4, 12)))
            if address == J.BLK_READ:
                uc.mem_write(buf, b"".join(disk.get(sector + k, bytes(512)) for k in range(n // 512)))
            else:
                data = bytes(uc.mem_read(buf, n))
                for k in range(n // 512):
                    disk[sector + k] = data[512 * k:512 * k + 512]
        for va in (J.BLK_READ, J.BLK_WRITE):
            self.m.write(va, bytes.fromhex("70004e75"))
            uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
        self.m.write(J.BLK_READY, struct.pack(">I", 1))
        self.m.write(J.BLK_SECTORS, struct.pack(">I", 0x3A00000))

    def _usb(self, code: dict) -> None:
        """USB "up" with an empty ring for our code's reads only (emu_live_ctl.py's reason); our code's instructions
        counted by context"""
        syms = code["c_text_symbols"]
        order = sorted(syms.items(), key=lambda x: x[1])
        lo = syms["put_note"]
        hi = next(v for k, v in order if v > syms["lc_start"])
        fake = {L.USB_STATE: 1, L.USB_HW: 1, L.SX_ON: 1, L.USB_QUEUED: 0, L.USB_WOFF: 0}
        orig = {}
        for va in fake:
            try:
                orig[va] = bytes(self.uc.mem_read(va, 4))
            except UcError:
                self.m.write(va, bytes(4))
                orig[va] = bytes(4)

        def on_read(uc_, access, address, size, value, user):
            va = address & ~3
            if va in fake:
                pc = uc_.reg_read(K.UC_M68K_REG_PC)
                uc_.mem_write(va, struct.pack(">I", fake[va]) if lo <= pc < hi else orig[va])
        for va in fake:
            self.uc.hook_add(UC_HOOK_MEM_READ, on_read, begin=va, end=va + 3)

        def on_ours(uc_, address, size, user):
            if self.in_rx:
                self.cost["rx"] += 1
            elif self.c.in_isr:
                self.cost["tick"] += 1
            elif self.in_audio:
                self.cost["audio"] += 1
            elif self.mo.current >= 0:
                self.cost["mout"] += 1
            else:
                self.cost["ui"] += 1
        self.uc.hook_add(UC_HOOK_CODE, on_ours, begin=lo, end=hi - 1)
        if "lc_isr" in syms:
            def audio_in(uc_, address, size, user):
                self.in_audio = True
                self.cost["audio_calls"] += 1

            def audio_out(uc_, address, size, user):
                self.in_audio = False
            self.uc.hook_add(UC_HOOK_CODE, audio_in, begin=syms["lc_isr"], end=syms["lc_isr"])
            for va in AUDIO_EXITS:
                self.uc.hook_add(UC_HOOK_CODE, audio_out, begin=va, end=va)

    def _now(self) -> dict:
        return {"period": self.c.blocks, "frames": self.c.long(L.FRAMES), "pass": self.mo.current}

    def _on_send(self, uc, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        buf, n, _abort, port = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
        self.sent.append(dict(self._now(), raw=bytes(uc.mem_read(buf, n)).hex(), port=port))

    def _on_rel(self, uc, address, size, user):
        a0 = uc.reg_read(K.UC_M68K_REG_A0) & 0xFFFFFFFF
        if not a0:
            return
        typ, trk = struct.unpack(">I12xI", bytes(uc.mem_read(a0, 20)))
        if typ in (0, 9):
            fp = uc.reg_read(K.UC_M68K_REG_A6) & 0xFFFFFFFF
            now = struct.unpack(">I", bytes(uc.mem_read(fp - 48, 4)))[0]
            self.rels.append(dict(self._now(), type=typ, trk=trk, now=now))

    def _on_mout(self, uc, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        n, buf = struct.unpack(">II", bytes(uc.mem_read(sp + 4, 8)))
        if n:
            self.mbytes.append(dict(self._now(), raw=bytes(uc.mem_read(buf, min(n, 256))).hex()))

    def _on_tick(self, uc, address, size, user):
        self.ticks.append(self.c.blocks)

    def rx(self, cmd: int, args: bytes):
        rq = bytes([0x12, 0x34, cmd]) + args
        self.c.poke(L.SCRATCH, rq + bytes(4))
        rp = L.SCRATCH + 0x100
        self.c.poke(rp, bytes(160))
        self.in_rx = True
        try:
            r, _pc = self.c.call(self.layout()["lc_rx"], cmd, L.SCRATCH, len(rq), rp, 4, rp + 3)
        finally:
            self.in_rx = False
        out = self.c.read(rp, r)
        return out[3], out[4:]

    def layout(self) -> dict:
        if not self.lay:
            self.lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
        return self.lay

    def period(self) -> bool:
        return self.c.period()


def post_to_pass(mo: MidiOut) -> dict:
    """each message posted -> the periods until the task's pass for it (emulator scheduling, not the unit's)"""
    at = {}
    for p in mo.passes:
        at.setdefault(p["msg"] << 32 | p["now"], p["period"])
    return stats([at[x["msg"] << 32 | x["now"]] - x["period"] for x in mo.posts if x["msg"] << 32 | x["now"] in at])


def write_plan(r: Run, steps: int) -> int:
    """emu_live_ctl.py's plan into the playing pattern; track 1 a MIDI track on channel 1 -> the kit's MIDI mask"""
    c = r.c
    pat, kit = c.long(L.SEQ_PATTERN), c.long(L.KIT_PTR)
    mask = struct.unpack(">H", c.read(kit + 0x5CDA, 2))[0] | 1
    c.poke(kit + 0x5CDA, struct.pack(">H", mask))
    en = MIDI_EN + 4 * 0x38C
    c.machine.write(en, struct.pack(">I", c.long(en) | 1))
    c.poke(MIDI_CH + 0x86, bytes([0]))
    c.poke(pat + L.P_LEN, struct.pack(">h", steps))
    for t in range(16):
        c.poke(pat + L.STRIDE * t + L.T_LEN, struct.pack(">h", steps))
    nxt = L.POOL_TOP
    for t in range(16):
        plan = L.PLAN.get(t, {})
        c.poke(pat + L.STRIDE * t, b"".join(struct.pack(">H", 0x0381 if s in plan else 0) for s in range(128)))
        c.poke(pat + L.P_FIRST + 256 * t, struct.pack(">h", -1) * 128)
    for t, plan in L.PLAN.items():
        for s, notes in plan.items():
            prev = None
            for note, vel, ln in notes:
                c.poke(pat + L.P_POOL + 6 * nxt, bytes(2) + bytes([note, vel, ln, 0]))
                c.poke(pat + L.P_NEXT + 2 * nxt, struct.pack(">h", -1))
                if prev is None:
                    c.poke(pat + L.P_FIRST + 256 * t + 2 * s, struct.pack(">h", nxt))
                else:
                    c.poke(pat + L.P_NEXT + 2 * prev, struct.pack(">h", nxt))
                prev = nxt
                nxt -= 1
    for t, (note, vel, ln) in L.DEFAULTS.items():
        c.poke(pat + L.STRIDE * t + L.T_NOTE, bytes([note]))
        c.poke(pat + L.STRIDE * t + L.T_VEL, bytes([vel]))
        c.poke(pat + L.STRIDE * t + L.T_LENGTH, bytes([ln]))
    return mask


def decode(sent: list[dict], fails: list[str]) -> tuple[list[dict], list[dict]]:
    """our messages -> (notes, step changes), each with the pass / period / frames it left in"""
    notes, steps = [], []
    for x in sent:
        body = bytes.fromhex(x["raw"])
        if body[:6] != bytes.fromhex("f000203c7d01") or body[-1] != 0xF7 or x["port"] != 2:
            fails.append(f"a message not ours or not to USB: {x['raw']}")
            continue
        b = L.unpack7(body[6:-1])
        cmd, st = b[2], b[3]
        at = {k: x[k] for k in ("period", "frames", "pass")}
        if cmd == 0xAF and st == 0 and len(b) == 7 + 6 * b[4]:
            for j in range(b[4]):
                trk, step, note, vel, ln, fl = b[7 + 6 * j:13 + 6 * j]
                notes.append(dict(at, trk=trk, step=step, note=note, vel=vel, len=ln, flags=fl, lost=b[5] << 8 | b[6]))
        elif cmd == 0xCF and st == 0 and len(b) >= 6:
            mask, k = b[4] << 8 | b[5], 6
            for t in range(16):
                if (mask >> t) & 1:
                    steps.append(dict(at, trk=t, step=b[k]))
                    k += 1
            if k != len(b):
                fails.append(f"a step push malformed: {b.hex()}")
        else:
            fails.append(f"a message not a push: {b.hex()}")
    return notes, steps


def gaps(r: Run, notes: list[dict], steps: list[dict], first_period: int) -> dict:
    """each pushed note / step against stock's moment for it -> per kind, the gaps in passes and in ms"""
    passes = r.mo.passes
    by_now: dict[int, dict] = {}
    for p in passes:
        if p["type"] == 1:
            by_now.setdefault(p["now"], p)

    def stock_pass(now: int) -> dict | None:
        return by_now.get(now)

    def gap(ours: dict, ref: dict) -> tuple[int, float]:
        if ours["pass"] >= 0:
            dp = ours["pass"] - ref["n"]
        elif ref["period"] <= ours["period"]:     # the UI, after stock's pass: the passes run since, that one too
            dp = sum(1 for p in passes if p["n"] >= ref["n"] and p["period"] <= ours["period"])
        else:                                   # the UI, before it (the push leads): minus the passes up to it
            dp = -sum(1 for p in passes if p["n"] <= ref["n"] and p["period"] > ours["period"])
        return dp, (ours["frames"] - ref["frames"]) / 1.5
    out: dict[str, dict] = {}
    # track 1 (MIDI): each note-on stock sent, in order, against each pushed note of track 1
    ons = []
    for x in r.mbytes:
        raw = bytes.fromhex(x["raw"])
        for k in range(0, len(raw) - 2):
            if raw[k] == 0x90 and raw[k + 2] > 0 and raw[k + 1] < 0x80:
                ons.append(x)
    ours1 = [n for n in notes if n["trk"] == 0 and n["period"] >= first_period]
    ons = [x for x in ons if x["period"] >= first_period]
    g = [gap(o, passes[s["pass"]]) for o, s in zip(ours1, ons) if s["pass"] >= 0]
    out["notes_midi_vs_note_on"] = {"passes": stats([x[0] for x in g]), "ms": stats([x[1] for x in g]),
                                    "pairs": len(g), "ours": len(ours1), "note_ons": len(ons)}
    # track 3 (audio): each type-0 release of track 3 against each pushed first note of track 3
    rel3 = [x for x in r.rels if x["type"] == 0 and x["trk"] == 2 and x["period"] >= first_period]
    ours3 = [n for n in notes if n["trk"] == 2 and not n["flags"] & 4 and n["period"] >= first_period]
    g = [gap(o, sp) for o, x in zip(ours3, rel3) if (sp := stock_pass(x["now"])) is not None]
    out["notes_audio_vs_release"] = {"passes": stats([x[0] for x in g]), "ms": stats([x[1] for x in g]),
                                     "pairs": len(g), "ours": len(ours3), "releases": len(rel3)}
    # the playhead: each track's step changes against that step's type-9 release (track 1, MIDI, has none: track 2's)
    gs = []
    for t in range(16):
        ref_t = 1 if t == 0 else t
        rel = [x for x in r.rels if x["type"] == 9 and x["trk"] == ref_t and x["period"] >= first_period]
        mine = [s for s in steps if s["trk"] == t and s["period"] >= first_period]
        for o, x in zip(mine, rel):
            sp = stock_pass(x["now"])
            if sp is not None:
                gs.append(gap(o, sp))
    out["steps_vs_type9"] = {"passes": stats([x[0] for x in gs]), "ms": stats([x[1] for x in gs]), "pairs": len(gs),
                             "ours": len([s for s in steps if s["period"] >= first_period])}
    # the clock: the tick ISR runs in the period before the audio ISR; a step push's period against the last tick
    tk = r.ticks
    d = []
    for s in steps:
        prev = [t for t in tk if t <= s["period"]]
        if prev:
            d.append((s["period"] - prev[-1]) / 1.5)
    out["steps_vs_last_tick_ms"] = stats(d)
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--load", choices=("none", "ui"), default="none")
    p.add_argument("--control", action="store_true")
    p.add_argument("--steps", type=int, default=16)
    p.add_argument("--loops", type=int, default=2)
    p.add_argument("--max-periods", type=int, default=20000)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.stock = False
    r = Run(a)
    c = r.c
    fails: list[str] = []
    c.periods(8)
    print(f"  faithful timing: {c.set_timing('faithful'):.0f} units a frame", flush=True)
    mask = write_plan(r, a.steps)
    want = LC_NOTES if a.control else LC_NOTES | LC_STEPS
    st, d = r.rx(44, bytes([1, want]))
    if st != 0 or d[1] != want:
        fails.append(f"LIVE ON {want}: status {st}, {d.hex()}")
    print(f"  MIDI mask {mask:#06x}; LIVE ON {want}: status {st}, protocol {d[0] if d else None}", flush=True)
    c.panel.tap(divmod(L.K_PLAY - 1, 8))
    for _ in range(60):
        r.period()
        if c.long(L.SEQ_PLAYING) == 1:
            break
    first = c.blocks + 600                      # past the start (the first step's own path, 400 ms)
    bpm = struct.unpack(">H", c.read(CF_FRAME + 216, 2))[0] / 120.0
    step_periods = 1500 * 60 / bpm / 4
    total = int(first - c.blocks + step_periods * a.steps * a.loops) + 1
    print(f"  PLAY: {bpm} BPM, {step_periods:.0f} periods a step, {total} periods", flush=True)
    last_lease, page = c.long(L.FRAMES), 0
    for k in range(min(total, a.max_periods)):
        if not r.period():
            break
        if c.long(L.FRAMES) - last_lease > 6000:
            r.rx(44, bytes([0]))
            last_lease = c.long(L.FRAMES)
        if a.load == "ui":
            if k % 8 == 0:
                c.machine.pc = c.panel.panelin.encoder(c.machine.m, c.panel.profile, KNOB_A, 3 if k % 16 else -3)
            if k % 60 == 30:
                key = divmod(PAGE_KEYS[page % len(PAGE_KEYS)] - 1, 8)
                c.machine.pc = c.panel.panelin.press(c.machine.m, c.panel.profile, *key)
                page += 1
            if k % 60 == 33:
                key = divmod(PAGE_KEYS[(page - 1) % len(PAGE_KEYS)] - 1, 8)
                c.machine.pc = c.panel.panelin.release(c.machine.m, c.panel.profile, *key)
    ui_units = c.ui_units
    c.panel.tap(divmod(L.K_STOP - 1, 8))
    notes, steps = decode(r.sent, fails)
    rep = {"build": a.build, "control": a.control, "load": a.load, "bpm": bpm, "first_period": first,
           "periods": c.blocks, "passes": len(r.mo.passes), "posts": len(r.mo.posts),
           "post_to_pass": post_to_pass(r.mo),
           "gaps": gaps(r, notes, steps, first), "cost": r.cost, "frame_units": c.frame_units, "ui_units": ui_units,
           # % of the CPU: instructions / the cycles of the time run (c.blocks frames of 1/1500 s at 264 MHz), one
           # instruction a cycle [I] (as live-control.md's earlier cost figures)
           "cost_pct": {k: round(100.0 * v / (c.blocks / 1500.0 * 264e6), 4) for k, v in r.cost.items()
                        if k != "audio_calls"},
           "notes": len(notes), "steps": len(steps), "fails": fails}
    if not a.control:
        lay = r.layout()
        rep["counters"] = {k: c.long(lay[k]) for k in ("lc_rt_posts", "lc_rt_late", "lc_rt_age_max", "lc_rt_steps",
                                                       "lc_rt_smsgs", "lc_rt_over", "lc_rt_passes", "lc_lost",
                                                       "lc_waits", "lc_made", "lc_sent", "lc_msgs")
                           if k in lay}
    st, d = r.rx(44, bytes([0]))
    if st == 0:
        rep["status"] = dict(zip(("made", "sent", "lost", "dropped", "msgs", "waits"), struct.unpack(">6I", d[5:29])))
        rep["protocol"] = d[0]
    # the pass bar
    g = rep["gaps"]
    if not a.control:
        for kind in ("notes_midi_vs_note_on", "notes_audio_vs_release", "steps_vs_type9"):
            ps = g[kind]["passes"]
            if not ps.get("n"):
                fails.append(f"{kind}: nothing matched")
            elif ps["min"] != 0 or ps["max"] != 0:
                fails.append(f"{kind}: gap {ps['min']}..{ps['max']} passes (0 wanted)")
        unended = [p["n"] for p in r.mo.passes[:-1] if "end_period" not in p]
        if unended:
            fails.append(f"MIDI-out passes that never reached the next wait: {unended[:8]}")
        cnt = rep.get("counters", {})
        if cnt.get("lc_rt_late") or cnt.get("lc_lost") or cnt.get("lc_rt_over"):
            fails.append(f"late / lost / overwritten: {cnt}")
        if rep.get("protocol") != 16:
            fails.append(f"LIVE STATUS protocol {rep.get('protocol')} (16)")
        # every track's playhead each step, in order (the steps wrap at the length)
        for t in range(16):
            mine = [s["step"] for s in steps if s["trk"] == t and s["period"] >= first]
            if len(mine) < a.steps * a.loops - 2:
                fails.append(f"track {t + 1}: {len(mine)} step changes (about {a.steps * a.loops} wanted)")
            bad = [i for i in range(1, len(mine)) if mine[i] != (mine[i - 1] + 1) % a.steps]
            if bad:
                fails.append(f"track {t + 1}: the playhead skipped at {bad[:4]}: {mine[:20]}")
        # the notes: each planned step's notes, every loop
        for t, plan in L.PLAN.items():
            for s, nl in plan.items():
                got = [n for n in notes if n["trk"] == t and n["step"] == s and n["period"] >= first]
                if len(got) < max(1, len(nl)) * (a.loops - 1):
                    fails.append(f"track {t + 1} step {s + 1}: {len(got)} notes pushed")
    print(json.dumps({k: rep[k] for k in ("gaps", "cost", "cost_pct", "counters", "status", "passes", "notes", "steps")
                      if k in rep}, indent=1), flush=True)
    rep["sent"] = r.sent
    rep["rels"] = r.rels
    rep["mout_bytes"] = r.mbytes
    rep["mout_passes"] = r.mo.passes
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_rt {'control' if a.control else 'build'} load {a.load}: "
          f"{'PASS' if not fails else ('FAIL' if not a.control else 'REPORT')}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if (not fails or a.control) else 1


if __name__ == "__main__":
    raise SystemExit(main())
