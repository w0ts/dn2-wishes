"""FILTER 2 under the sequencer (emu_coupled.py with dsp=False: the build's ColdFire alone, its sequencer ISR at the
tempo, its audio ISR building the frame and FILTER 2's words), OS 1.12. csrc/filter2/f2.c, docs/design/effects/filter2.md.

    python -u scripts/emu_f2_seq.py --build X.syx --stock STOCK.syx --snapshot SNAP [--json OUT]

Set up through the panel (the UI's own paths) unless marked direct:
  - track A (T2) selected, the pattern's length 4 steps (direct), GRID RECORDING, trigs on steps 1 and 3;
  - phase OFF: FILTER 2 OFF, PLAY for PERIODS periods, STOP: which voice slot each trig took (stock's own voice records,
    their start stamps);
  - FILTER 2's page (FLTR 3/4), ANALOG LADR picked (direct: f2_sel_pick, FILTER 2 SEL's pick, TYPE 8; 2026-11-26),
    FREQ (E) turned down (the track's base), then step 1 held and FREQ turned further down (its lock), ATK (A), SUS (C)
    and G (MODE) turned (their locks); DEL's lock (FLTR 4/4's A) and a TYPE lock (kind 0, retired) on step 1 (direct:
    sl_lock_set; FLTR 4/4's keys and knobs: emu_f2_page.py);
  - phase ON: PLAY again, the same record of voices, and for every trig its voice's FILTER 2 values: the voice's lock
    (f2_vlk), its SET (its knob row's FILTER 2 cells as f2_frame reads them: the matrix's frame scratch in on-chip SRAM
    since 2026-12-02, sram-p0, csrc/include/sram_pool.h SP_B; copied out at each f2_frame entry, the SET + the routes,
    none here) and the DSP's words (f2_pkt, 4 a slot: w0 FREQ, G; w1 TYPE; w2 ATK, SUS; w3 DEL) a
    few periods after the trig;
  - phase ROOM: as ON, with the DSP's room the DN2 reported in the 2026-11-22 check (scratch/unit-now/f2/LOG.md:
    the bus pass's room ~47,000 cycles) given to the ColdFire every period (smp_room_now / smp_room_at, direct), so
    VOICE BUDGET judges by the DSP's room as on the unit.

Checked (bug 2, p-locks): every step-1 trig's voice carries the locks (f2_vlk FREQ = the lock, its SET and its DSP word
FREQ = the lock x 256; ATK, SUS, DEL and G (2026-11-26: MODE's kind revived) likewise in their words; TYPE the track's,
its lock ignored); every step-3 trig's voice none (0xff, the track's values, G the track's). Bug 3 (one voice): with FILTER 2 ON,
consecutive trigs take different voice slots as with FILTER 2 OFF (stock's rotation), in ON and in ROOM. No faults."""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from emu_coupled import Coupled                                 # noqa: E402

KIT, STRIDE = 0x800052A0, 1163
SEQ_PATTERN, TRACK_CUR, SEQ_PLAYING = 0x42C5B9A0, 0x42C5B984, 0x42C5B918
SLOT_TRACK = 0x80005308                                         # the ColdFire's voice -> track table
PAT_LENGTH = 122196
LOCK_TABLE = 97872                                              # the pattern's lock table (slide.c)
VREC = 0x40288304                                               # stock's voice records, 20 bytes (load.c VOICE)
A = 1                                                           # track 2 (not 0: an idle voice's track reads 0)
K_FLTR, K_RECORD, K_PLAY, K_STOP, K_TRK, K_TRIG1 = 3, 19, 20, 21, 16, 25
K_KEYBOARD, NOTE_KEY, KB_ON = 18, 33, 0x42432A9C                # (emu_coupled_stocknote.py)
E_ATK, E_SUS, E_FREQ, E_G = 0, 2, 4, 6                         # FLTR 3/4 A ATK, C SUS, E FREQ, G (ANALOG: MODE)
TYPE_K, G_K, FREQ_K, ATK_K, SUS_K, DEL_K = 0, 1, 4, 8, 10, 12  # f2.h's kinds
N_C, N_K = 14, 13                                               # f2.c: a voice's cells, its kinds
F2_CELL0 = 22                                                   # FILTER 2's first cell in a voice's knob row (f2.c F2_VROW)
SL_K_F2 = 3 + 8 + 7                                             # slide.c SL_K_F2 (SL_E2N 8, SL_INSN 7)
SL_K_F2_FREQ = SL_K_F2 + FREQ_K
LADDER = 8                                                      # FILTER 2's TYPE: ANALOG LADR (2026-11-26)
ROOM_UNIT = 47000
BUDGET = ("load_checks", "load_over", "load_by_room")             # csrc/load/load.c's counters                                               # cycles: the bus pass's room the DN2 reported


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--periods", type=int, default=2600)
    p.add_argument("--json", default=None)
    p.add_argument("--debug", action="store_true")
    a = p.parse_args()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True, dsp=False)
    c.watchdog()
    rep: dict = {"setup": []}
    results = []

    def check(name, ok, detail=""):
        results.append((name, bool(ok)))
        print(("PASS " if ok else "FAIL ") + name + (f" -- {detail}" if detail else ""), flush=True)

    key = lambda code: divmod(code - 1, 8)                       # noqa: E731
    P = c.panel.panelin

    def press(code):
        c.machine.pc = P.press(c.machine.m, c.panel.profile, *key(code))
        c.periods(2)

    def release(code):
        c.machine.pc = P.release(c.machine.m, c.panel.profile, *key(code))
        c.periods(2)

    def tap(code):
        press(code)
        release(code)

    def turn(enc, n):
        d = 1 if n > 0 else -1                                  # (a detent ~10 periods here: memory gate112)
        for _ in range(abs(n)):
            c.machine.pc = P.encoder(c.machine.m, c.panel.profile, enc, d)
            c.periods(10)
        c.periods(4)

    def u32(name, i=0):
        return struct.unpack(">I", c.read(lay[name] + 4 * i, 4))[0]

    def tcell(t):
        return list(struct.unpack(f">{N_C}H", c.read(lay["f2_tcell"] + 2 * N_C * t, 2 * N_C)))

    # (2026-12-02, sram-p0) each voice's SET is no longer kept (f2_vrow): f2_prep writes it into the voice's knob row
    # (the frame's scratch in the DSP frame's SRAM, rewritten by stock's build after the matrix's frame), where the
    # routes add and f2_frame packs it. So the rows are copied at f2_frame's entry, each frame its argument is not 0
    # (0: no matrix pass, the SET alone was not laid out), and vrow() reads the last copy.
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A7

    from emulib import mxlayout
    krow_copy = {"rows": None, "frames": 0}

    def on_f2_frame(uc_, address, size, user):
        krow = c.machine.long(uc_.reg_read(UC_M68K_REG_A7) + 4)
        if krow:
            if krow != mxlayout.KROW_SRAM:
                krow_copy["bad"] = krow
            krow_copy["rows"] = c.read(krow, 32 * mxlayout.KROW_CELLS)
            krow_copy["frames"] += 1
    c.uc.hook_add(UC_HOOK_CODE, on_f2_frame, begin=lay["f2_frame"], end=lay["f2_frame"])

    def vrow(v):
        rows = krow_copy["rows"]
        if rows is None:
            return [0xFFFF] * N_C                               # (no frame with the matrix laid out yet: fails the checks)
        o = 2 * (mxlayout.KROW_CELLS * v + F2_CELL0)
        return list(struct.unpack(f">{N_C}H", rows[o:o + 2 * N_C]))

    def vlk(v):
        return list(c.read(lay["f2_vlk"] + N_K * v, N_K))

    def voices():
        raw = c.read(VREC, 320)
        return [(raw[20 * v + 1], struct.unpack(">I", raw[20 * v + 8:20 * v + 12])[0]) for v in range(16)]

    def select(t):
        press(K_TRK)
        tap(K_TRIG1 + t)
        release(K_TRK)
        c.periods(4)

    calls = []
    if a.debug:                                                 # every lock-list build and apply, logged
        m = c.machine
        sl_ext = 1560

        def on_apply(uc_, address, size, user):
            sp = uc_.reg_read(UC_M68K_REG_A7)
            v, lst = m.long(sp + 4), m.long(sp + 8)
            mg = m.long(lst + sl_ext) if lst else 0
            n = m.long(lst + 8) if lst else 0
            ent = [bytes(m.read(lst + 20 + 8 * j, 8)).hex() for j in range(min(max(n, 0), 3))] if lst else []
            calls.append(("apply", v, hex(mg), n, m.long(0x4058F8D4), hex(lst), ent,
                          "frame", m.long(lst + sl_ext + 8) if lst else None, "f2", bytes(m.read(lst + sl_ext + 48, 28)).hex()))

        def on_build(uc_, address, size, user):
            sp = uc_.reg_read(UC_M68K_REG_A7)
            calls.append(("build", m.long(sp + 4), m.long(sp + 20), m.long(0x4058F8D4), hex(m.long(sp + 8))))
        c.uc.hook_add(UC_HOOK_CODE, on_apply, begin=lay["sl_apply"], end=lay["sl_apply"])
        c.uc.hook_add(UC_HOOK_CODE, on_build, begin=lay["sl_build"], end=lay["sl_build"])
    pat = c.long(SEQ_PATTERN)
    c.poke(pat + PAT_LENGTH, struct.pack(">H", 4))
    rep["setup"].append(("pattern length 4", "direct: the pattern's length word"))
    c.periods(4, label="settle")
    select(A)
    flags = pat + 1701 * A                                      # the track's step flags (emu_slides: bit 0 a trig)

    def trig_steps():
        return [k for k in range(16) if struct.unpack(">H", c.read(flags + 2 * k, 2))[0] & 1]
    tap(K_RECORD)
    c.periods(10)
    tap(K_TRIG1)                                                # step 1
    c.periods(10)
    tap(K_TRIG1 + 2)                                            # step 3
    c.periods(10)
    tap(K_RECORD)
    got = trig_steps()
    print(f"  track {A}: UI track {c.read(0x42432A6C, 1)[0]}, trig steps after the taps {got}", flush=True)
    if got != [0, 2]:                                           # (direct, when the taps did not place them)
        for k in range(16):
            w = struct.unpack(">H", c.read(flags + 2 * k, 2))[0]
            c.poke(flags + 2 * k, struct.pack(">H", (w | 1) if k in (0, 2) else (w & ~1)))
        rep["setup"].append((f"track {A}: trigs on steps 1 and 3", f"direct: step flags (the taps gave {got})"))
    else:
        rep["setup"].append((f"track {A}: trigs on steps 1 and 3", "UI: [TRK]+[TRIG], RECORD, [TRIG 1], [TRIG 3]"))
    check("track A's trigs on steps 1 and 3", trig_steps() == [0, 2], str(trig_steps()))

    def play(label, n, room=None, held=False):
        """PLAY N periods, STOP: [(period, voice, step, lk FREQ, SET FREQ, word FREQ, ON bit)] a trig each, read
        6 periods after its start stamp moved (f2_frame packs a voice every 2nd frame)"""
        if held:                                                # a KEYBOARD note on track A held through PLAY
            if not c.read(KB_ON, 1)[0]:
                tap(K_KEYBOARD)
            press(NOTE_KEY)
            c.periods(10)
        b0 = {n: u32(n) for n in BUDGET}
        tap(K_PLAY)
        prev = voices()
        trigs, pending = [], []
        for k in range(n):
            if room is not None:
                at = struct.unpack(">I", c.read(lay["smp_periods"], 4))[0] | 1
                c.poke(lay["smp_room_now"] + 6, struct.pack(">H", (room + (1 << 19)) // 16))
                c.poke(lay["smp_room_at"], struct.pack(">I", at))
            if not c.period():
                break
            now = voices()
            for v in range(16):
                if now[v][1] != prev[v][1] and now[v][0] == A:
                    pending.append((k, v, c.read(TRACK_CUR + A, 1)[0]))
            prev = now
            if a.debug and k % 100 == 0:
                print(f"    [{label} {k}] playing {c.read(SEQ_PLAYING, 1)[0]} step {c.read(TRACK_CUR + A, 1)[0]} "
                      f"slot tracks {list(struct.unpack('>16I', c.read(SLOT_TRACK, 64)))} "
                      f"vrec {[(o, s & 0xFFFF) for o, s in now]}", flush=True)
            if a.debug and calls:
                for x in calls:
                    if x[0] == "build" and x[1] != A:
                        continue
                    print(f"    [{label} {k}] {x}", flush=True)
                calls.clear()
            for item in [x for x in pending if k - x[0] >= 6]:
                pending.remove(item)
                k0, v, step = item
                w0, w1, w2, w3 = (u32("f2_pkt", 2 + 4 * v + i) for i in range(4))
                lk, row = vlk(v), vrow(v)
                trigs.append({"period": k0, "voice": v, "step": step, "lk": lk[FREQ_K], "set": row[FREQ_K] >> 8,
                              "word": (w0 & 0x7FFF) >> 8, "model": w1 >> 28 & 0xF, "on": u32("f2_pkt", 1) >> v & 1,
                              "lk_env": [lk[ATK_K], lk[SUS_K], lk[DEL_K], lk[G_K], lk[TYPE_K]],
                              "word_env": [w2 & 0x7F, w2 >> 14 & 0x7F, w3 & 0x7F, w0 >> 22 & 0x7F]})
        tap(K_STOP)
        c.periods(20)
        if held:
            release(NOTE_KEY)
            tap(K_KEYBOARD)
            c.periods(10)
        budget = {n: u32(n) - b0[n] for n in BUDGET}
        rep.setdefault("budget", {})[label] = budget
        print(f"  [{label}] VOICE BUDGET {budget}", flush=True)
        print(f"  [{label}] {len(trigs)} trigs: " + ", ".join(f"v{t['voice']}@s{t['step']} lk {t['lk']} set {t['set']} "
                                                                 f"word {t['word']}" for t in trigs), flush=True)
        return trigs

    def rotates(trigs):
        vs = [t["voice"] for t in trigs]
        return len(vs) >= 4 and all(vs[i] != vs[i + 1] for i in range(len(vs) - 1)), vs

    off = play("OFF", a.periods)
    check("OFF: VOICE BUDGET checks none of track A's notes (a stock machine)", rep["budget"]["OFF"]["load_checks"] == 0,
          json.dumps(rep["budget"]["OFF"]))
    rep["off"] = off
    ok, vs_off = rotates(off)
    check("FILTER 2 OFF: consecutive trigs take different voices (stock's rotation)", ok, str(vs_off))

    c.call(lay["f2_sel_pick"], A, LADDER)       # (2026-12-11: FILTER 2 OFF has no 3/4 and 4/4, so picked first)
    c.periods(10)
    for _ in range(3):
        tap(K_FLTR)
        c.periods(30)
    check("FILTER 2's page FLTR 3/4 up", u32("f2_up") == 3)
    rep["setup"].append(("ANALOG LADR", "direct: f2_sel_pick (FILTER 2 SEL's pick)"))
    turn(E_FREQ, -20)
    base = tcell(A)
    check("track A: TYPE ANALOG LADR, FREQ turned down (its base)", base[0] == LADDER << 8 and base[FREQ_K] >> 8 < 127,
          str(base))
    tap(K_RECORD)
    c.periods(10)
    press(K_TRIG1)
    c.periods(10)
    turn(E_FREQ, -40)
    turn(E_ATK, 30)
    turn(E_SUS, 50)
    turn(E_G, 100)                                              # G (MODE): its lock, the NOTCH zone
    release(K_TRIG1)
    c.periods(10)
    tap(K_RECORD)
    table = pat + LOCK_TABLE
    lock = c.call(lay["sl_lock_get"], table, A, 0, SL_K_F2_FREQ)[0] & 0xFFFF
    if lock == 0xFFFF:                                          # (direct, when the held trig + turn stored none here)
        want = (base[FREQ_K] >> 8) - 40
        c.call(lay["sl_lock_set"], table, A, 0, SL_K_F2_FREQ, want)
        lock = c.call(lay["sl_lock_get"], table, A, 0, SL_K_F2_FREQ)[0] & 0xFFFF
        rep["setup"].append(("step 1's FREQ lock", f"direct: sl_lock_set (the held trig + E stored none), {want}"))
    else:
        rep["setup"].append(("step 1's FREQ lock", "UI: RECORD, [TRIG 1] held + E"))
    env_locks = []
    for k, want in ((ATK_K, 30), (SUS_K, 50), (DEL_K, 12), (G_K, 100)):
        got = c.call(lay["sl_lock_get"], table, A, 0, SL_K_F2 + k)[0] & 0xFFFF
        if got == 0xFFFF:                                       # (direct, as FREQ's)
            c.call(lay["sl_lock_set"], table, A, 0, SL_K_F2 + k, want)
            got = c.call(lay["sl_lock_get"], table, A, 0, SL_K_F2 + k)[0] & 0xFFFF
            rep["setup"].append((f"step 1's kind {k} lock", f"direct: sl_lock_set {want}"))
        env_locks.append(got)
    c.call(lay["sl_lock_set"], table, A, 0, SL_K_F2 + TYPE_K, 4)  # a retired TYPE lock (kind 0): ignored at the trig
    rep["setup"].append(("step 1's TYPE lock (retired kind 0)", "direct: sl_lock_set 4"))
    rep["env_locks"] = env_locks
    check("step 1's ATK, SUS, DEL and G locks stored", all(x <= 127 for x in env_locks)
          and env_locks[3] != base[G_K] >> 8, f"{env_locks}, the track's G {base[G_K] >> 8}")
    lock3 = c.call(lay["sl_lock_get"], table, A, 2, SL_K_F2_FREQ)[0] & 0xFFFF
    after = tcell(A)
    rep["base"], rep["lock"] = base[FREQ_K] >> 8, lock
    check("step 1's FREQ lock stored (below the track's base), none on step 3, the track's FREQ unchanged",
          lock < base[FREQ_K] >> 8 and lock3 == 0xFFFF and after[FREQ_K] == base[FREQ_K],
          f"lock {lock:#x}, step 3 {lock3:#x}, base {base[FREQ_K] >> 8}, after {after[FREQ_K] >> 8}")
    b = base[FREQ_K] >> 8

    for label, room, held in (("ON", None, False), ("ROOM", ROOM_UNIT, False), ("HELD", ROOM_UNIT, True)):
        trigs = play(label, a.periods, room, held)
        rep[label.lower()] = trigs
        s1 = [t for t in trigs if t["step"] == 0]
        s3 = [t for t in trigs if t["step"] == 2]
        check(f"{label}: step 1's trigs carry the FREQ lock to their voice (f2_vlk, SET, the DSP's word)",
              s1 and all(t["lk"] == lock and t["set"] == lock and t["word"] == lock and t["on"]
                         and t["model"] == LADDER for t in s1), json.dumps(s1))
        check(f"{label}: step 1's trigs carry the ATK, SUS, DEL and G locks to their words, TYPE the track's (its lock "
              "ignored)", s1 and all(t["lk_env"] == env_locks + [0xFF] and t["word_env"] == env_locks for t in s1),
              json.dumps(s1))
        check(f"{label}: step 3's trigs play the track's FREQ and G (no lock)",
              s3 and all(t["lk"] == 0xFF and t["set"] == b and t["word"] == b and t["on"]
                         and t["word_env"][3] == base[G_K] >> 8 for t in s3), json.dumps(s3))
        ok, vs = rotates(trigs)
        check(f"{label}: FILTER 2 ON, consecutive trigs take different voices (stock's rotation, as OFF)", ok, str(vs))
        bd = rep["budget"][label]
        check(f"{label}: a stock machine's note with FILTER 2 ON takes stock's allocation (VOICE BUDGET checks none)",
              bd["load_checks"] == 0 and bd["load_over"] == 0, json.dumps(bd))
    check("the knob rows seen where sram_pool.h puts them (f2_frame's argument SP_B, every frame it was not 0)",
          krow_copy["frames"] > 0 and "bad" not in krow_copy,
          f"{krow_copy['frames']} frames, bad {krow_copy.get('bad', 0):#x}")
    check("no faults, no halt", not c.faults() and not c.halt, f"{c.faults()[:3]} {c.halt}")
    failed = [n for n, ok in results if not ok]
    rep["results"] = results
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    print(("FILTER 2 SEQ OK" if not failed else "FILTER 2 SEQ FAIL") + f": {len(results) - len(failed)}/{len(results)}",
          flush=True)
    return len(failed)


if __name__ == "__main__":
    raise SystemExit(main())
