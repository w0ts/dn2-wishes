"""Live control's PAGES (cmd 67) on the emulator (csrc/livectl/set.c, live.c; docs/design/live-control/live-control.md "PAGES"):
the played-page set (the Launchpad's loop selector) set by the host, against stock's own gesture ([PAGE] held + TRIG 9-16
toggling a page, [PAGE] + [NO] clearing), STEPS' mapped played step and trailing mask byte, LIVE STATUS's last byte.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig: the UI, the audio ISR, the sequencer), from the stock-booted
snapshot. A pattern of 64 steps with a trig on every step of tracks 1 and 3, each step's note entry its own (step s of
track 1: entry 8191 - s, track 3: 8191 - 64 - s), so the sequencer's own builder result (the first note entry, read where
the tick and the start call the builders) tells which step it really played. Two runs, compared step by step by the gate:

    (build)   the mask of PLAN set through lc_rx(67), the UI pass applying it
    --stock   the stock image: the same masks by stock's panel gesture ([PAGE] held, TRIG 9-16 pressed for each bit that
              differs, [PAGE] let go; the mask 0 by [PAGE] + [NO])

After each mask (both runs, compared): the byte at the pattern model + 0x938, every track's playlist (count at the track
data + 0x5a4 and the steps u16 at + 0x5a5), the page LEDs, the last arguments of 0x4003b5b0 and 0x400d907a, the start
records the re-seek made, and then (PLAY, a loop and a half) the sequence of the steps the builders really played, track
1 and 3 (raw step -> the step of the note entry). The build only: STEPS' played step against that of the builder at the
same moment, its trailing mask byte, LIVE STATUS's protocol 12 and byte 116, the refusals (no LIVE ON 4, no argument 2, the
UI pattern not the playing one: counted refused, nothing written), and the mask on a UI pattern change in both runs.

Usage (bench): python -u scripts/emu_live_ctl10.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock] [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L1 = importlib.import_module("emu_live_ctl")
L8 = importlib.import_module("emu_live_ctl8")
SEQ_PATTERN, FRAMES, STRIDE = L1.SEQ_PATTERN, L1.FRAMES, L1.STRIDE
P_POOL, P_FIRST, P_NEXT, P_LEN, P_MODE = L1.P_POOL, L1.P_FIRST, L1.P_NEXT, L1.P_LEN, L1.P_MODE
TICK_SITE, START_SITE, T_LEN, POOL_TOP, SEQ_PLAYING = L1.TICK_SITE, L1.START_SITE, L1.T_LEN, L1.POOL_TOP, L1.SEQ_PLAYING
TRK_BASE, P0, PS, UI_PAT = 0x4003EFA8, L8.P0, L8.PS, L8.UI_PAT
PAGES_SET, RESEEK = 0x4003B5B0, 0x400D907A
PM_MASK, T_PLAYN, T_PLAYL = 0x938, 0x5A4, 0x5A5
K_NO, K_PAGE, K_PLAY, K_STOP, K_TRIG1, K_RECORD = 12, 22, 20, 21, 25, 19
TRACKS = (0, 2)                                         # the tracks with trigs
LENGTH = 64
MIN_STEPS_SEEN = 2 / 3                                  # (kept in the compare below) of the tick calls must show a step: on the stock image
                                                        # track 1's builder made no record at fixed raw steps (9, 12, 13, 24-29), with no mask set too
LOOP_CALLS = 40                                         # tick calls watched a track and mask (CALLS: more)

# the masks, in order (the plan is the same in both runs); bit i = page i + 1 = TRIG 9 + i
PLAN = [("one page", 0x02), ("pages 1 and 3", 0x05), ("pages 1-3 (the quirk: N = 48 of 64)", 0x07),
        ("all pages again", 0x00), ("pages 5 and 6, past the length", 0x30), ("page 4 only", 0x08), ("cleared", 0x00)]
CALLS = {0x07: LENGTH + 24}                             # builder calls watched a mask: the quirk's takes over one loop


def entry(trk: int, s: int) -> int:
    return POOL_TOP - (64 * TRACKS.index(trk) + s)


def decode(idx):
    """a note entry index -> (track, step) of the plan"""
    if idx is None or idx < 0:
        return None
    off = POOL_TOP - idx
    if not 0 <= off < 64 * len(TRACKS):
        return None
    return TRACKS[off // 64], off % 64


def main() -> int:  # noqa: C901, PLR0915
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--json", default=None)
    p.add_argument("--plan", type=int, default=len(PLAN), help="only the first N masks (a probe)")
    a = p.parse_args()
    r = L8.Rig(a)
    c, uc = r.c, r.uc
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    fails: list[str] = []
    rep: dict = {"stock": a.stock, "fails": fails}
    seq_log: list[list[int]] = []                       # [src, track, step, made, first entry]
    calls: list[list[int]] = []                         # [function, arg 1, arg 2]

    def on_site(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        trk, _pat, _kit, step = struct.unpack(">4I", bytes(uc.mem_read(sp, 16)))
        d0 = uc.reg_read(K.UC_M68K_REG_D0) & 0xFFFFFFFF
        first = struct.unpack(">i", bytes(uc.mem_read(d0 + 32, 4)))[0] if d0 else None
        seq_log.append([int(address == START_SITE), trk, step & 0xFF, int(d0 != 0), first])
    for va in (TICK_SITE, START_SITE):
        uc.hook_add(UC_HOOK_CODE, on_site, begin=va, end=va)

    def on_call(uc_, address, size, user):
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        calls.append([address, *struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))])
    for va in (PAGES_SET, RESEEK):
        uc.hook_add(UC_HOOK_CODE, on_call, begin=va, end=va)
    cost = {"pass": 0, "max": 0}
    if not a.stock:
        order = sorted(r.syms.items(), key=lambda x: x[1])
        cur_n = {"n": 0}

        def on_ours(uc_, address, size, user):
            cost["pass"] += 1
            cur_n["n"] += 1

        def on_entry(uc_, address, size, user):
            cost["max"] = max(cost["max"], cur_n["n"])
            cur_n["n"] = 0
        for name in ("lc_set_poll", "set_pages", "lc_pages_mask", "pattern_model"):
            if name in r.syms:
                b = r.syms[name]
                uc.hook_add(UC_HOOK_CODE, on_ours, begin=b, end=next(v for k, v in order if v > b) - 1)
        uc.hook_add(UC_HOOK_CODE, on_entry, begin=r.syms["lc_set_poll"], end=r.syms["lc_set_poll"])
    r.m.flush()

    # -- the pattern: 64 steps, a trig on every step of tracks 1 and 3, every note entry its own
    pat = c.long(SEQ_PATTERN)
    flags = 0x0381
    c.poke(pat + P_LEN, struct.pack(">h", LENGTH))
    c.poke(pat + P_MODE, bytes([0]))
    for t in range(16):
        c.poke(pat + STRIDE * t + T_LEN, struct.pack(">h", LENGTH))
        c.poke(pat + STRIDE * t, b"".join(struct.pack(">H", flags if t in TRACKS else 0) for _ in range(128)))
        c.poke(pat + P_FIRST + 256 * t, struct.pack(">h", -1) * 128)
    for t in TRACKS:
        for s in range(LENGTH):
            idx = entry(t, s)
            c.poke(pat + P_POOL + 6 * idx, bytes([0, 0, 36 + s, 100, 10, 0]))
            c.poke(pat + P_NEXT + 2 * idx, struct.pack(">h", -1))
            c.poke(pat + P_FIRST + 256 * t + 2 * s, struct.pack(">h", idx))
    c.periods(10)
    app = r.app

    def pm() -> int:
        return c.call(TRK_BASE, app)[0] & 0xFFFFFFFF

    def mask_of(model: int) -> int:
        return c.read(model + PM_MASK, 1)[0]

    def playlists(model: int) -> list:
        out = []
        for t in range(16):
            td = c.long(model + 112 + 132 * t + 16)
            n = c.read(td + T_PLAYN, 1)[0]
            out.append([n, [struct.unpack(">H", c.read(td + T_PLAYL + 2 * i, 2))[0] for i in range(min(n, 128))]])
        return out

    def rx(cmd, args: bytes):
        return r.rx(cmd, args)

    def played(since: int, trk: int) -> list:
        """[raw step, played step] of the tick's builder calls for TRK since seq_log index SINCE"""
        out = []
        for src, t, step, made, first in seq_log[since:]:
            if t == trk and not src:
                got = decode(first) if made else None
                out.append([step, got[1] if got and got[0] == trk else None])
        return out

    gestures: list[int] = []                            # masks the panel gesture did not set (stock's calls made directly)

    def set_mask(cur: int, want: int) -> None:
        if not a.stock:
            s, d = rx(67, bytes([want]))
            if s != 0 or d != bytes([want]):
                fails.append(f"PAGES {want:#04x}: status {s}, {d.hex()}")
            c.periods(8)
            return
        r.tap(K_RECORD)                                 # GRID RECORDING: the mode whose TRIG 9-16 the page set answers
        c.periods(6)
        r.keys(K_PAGE, True, 6)
        if want == 0:
            r.tap(K_NO)
        else:
            for i in range(8):
                if (cur ^ want) >> i & 1:
                    r.keys(K_TRIG1 + 8 + i, True, 6)
                    r.keys(K_TRIG1 + 8 + i, False, 6)
        r.keys(K_PAGE, False, 6)
        c.periods(6)
        r.tap(K_RECORD)
        c.periods(8)
        if mask_of(pm()) != want:                       # the panel gesture did not fire here: stock's own two calls, direct
            gestures.append(want)
            c.call(PAGES_SET, pm(), want)
            c.call(RESEEK, 0xFFFFFFFF)
            c.periods(8)

    def tick_calls(n0: int, trk: int = 0) -> list:
        return [e for e in seq_log[n0:] if e[1] == trk and not e[0]]

    def play_and_watch(label: str, mask: int) -> dict:
        need = CALLS.get(mask, LOOP_CALLS)
        """PLAY, a loop and a half; the steps played; (build) STEPS against the builder, at three points"""
        n0 = len(seq_log)
        r.tap(K_PLAY)
        for _ in range(60):
            c.periods(1)
            if c.long(SEQ_PLAYING) == 1:
                break
        if c.long(SEQ_PLAYING) != 1:
            fails.append(f"{label}: PLAY did not start the sequencer")
        rows, done = [], set()
        for _ in range(40000):
            c.periods(2)
            r.keep()
            n = len(tick_calls(n0))
            if not a.stock and n in (5, 40, 70) and n not in done:
                done.add(n)
                s, d = rx(46, bytes([0, 255]))
                last = tick_calls(n0)[-1]
                want = decode(last[4])
                row = {"raw": last[2], "played": want[1] if want else None, "steps": d[4] if s == 0 else None,
                       "mask": d[104] if s == 0 and len(d) == 107 else None, "len": len(d)}
                rows.append(row)
                if s != 0 or len(d) != 107 or d[4] != row["played"] or d[104] != mask:
                    fails.append(f"{label}: STEPS at raw step {row['raw']}: {row}, the builder played {row['played']}, mask {mask}")
                s2, d2 = rx(44, bytes([0]))
                if s2 != 0 or len(d2) != 131 or d2[0] != 16 or d2[116] != mask:
                    fails.append(f"{label}: LIVE STATUS: {s2}, protocol {d2[:1].hex()}, {len(d2)} bytes, last byte "
                                 f"{d2[116:117].hex()}, mask {mask}")
            if n >= need + 4:
                break
        r.tap(K_STOP)
        c.periods(30)
        return {"t1": played(n0, 0)[:need], "t3": played(n0, 2)[:need], "steps": rows, "need": need}

    if not a.stock:
        s, _ = rx(67, bytes([1]))
        if s != 4:
            fails.append(f"PAGES before LIVE ON: status {s}, not 4")
        s, d = rx(44, bytes([1, 1]))
        r.lease = c.long(FRAMES)
        if s != 0 or d[0] != 16 or len(d) != 131:
            fails.append(f"LIVE ON: status {s}, protocol {d[:1].hex()} (16), {len(d)} bytes (131)")
        s, d = rx(67, b"")
        if s != 2:
            fails.append(f"PAGES with no mask: status {s}, not 2")
        s, d = rx(46, bytes([0, 0]))
        if s != 0 or len(d) != 107 or d[104] != 0:
            fails.append(f"STEPS before any mask: status {s}, {len(d)} bytes, mask {d[104:105].hex()} (107 bytes, 0)")
        s, d = rx(44, bytes([0]))
        if s != 0 or d[116] != 0:
            fails.append("LIVE STATUS before any mask: the last byte is not 0")
    model = pm()
    if mask_of(model) != 0 or any(x[0] for x in playlists(model)):
        fails.append(f"before any mask: byte {mask_of(model)}, a playlist not empty")
    results = []
    cur = 0
    for label, want in PLAN[:a.plan]:
        n_seq, n_calls = len(seq_log), len(calls)
        set_mask(cur, want)
        model = pm()
        row = {"what": label, "mask": mask_of(model), "lists": playlists(model), "leds": r.leds(),
               "starts": sorted({(e[1], e[2]) for e in seq_log[n_seq:] if e[0]})[:4]}
        mine = [x for x in calls[n_calls:] if x[0] == RESEEK or x[1] == model]
        sets = [x for x in mine if x[0] == PAGES_SET]
        row["last_set"] = [sets[-1][1] - model, sets[-1][2]] if sets else None
        row["reseek"] = [x[1] for x in mine if x[0] == RESEEK][-1:]
        if row["mask"] != want:
            fails.append(f"{label}: the byte at +0x938 is {row['mask']:#04x}, not {want:#04x}")
        if not sets or sets[-1][2] != want:
            fails.append(f"{label}: 0x4003b5b0's last call {sets[-1] if sets else None}, mask {want:#04x} expected")
        if row["reseek"] != [0xFFFFFFFF]:
            fails.append(f"{label}: 0x400d907a(-1) did not run after the set ({row['reseek']})")
        # the list: the selected pages' steps, clipped to the length, in page order
        steps = [16 * i + k for i in range(8) if want >> i & 1 for k in range(16) if 16 * i + k < LENGTH]
        for t in TRACKS:
            if row["lists"][t] != [len(steps), steps]:
                fails.append(f"{label}: track {t + 1}'s playlist {row['lists'][t]}, expected {[len(steps), steps]}")
        row["play"] = play_and_watch(label, want)
        for t, key in ((0, "t1"), (2, "t3")):
            seqp = row["play"][key]
            exp = [steps[raw % len(steps)] if steps else raw for raw, _ in seqp]
            got = [x[1] for x in seqp]
            pairs = [(g, e) for g, e in zip(got, exp) if g is not None]
            if any(g != e for g, e in pairs) or len(pairs) < len(got) * 2 // 3:
                fails.append(f"{label}: track {t + 1} played {got[:20]}..., the list says {exp[:20]}...")
            if len(seqp) < LOOP_CALLS:
                fails.append(f"{label}: only {len(seqp)} builder calls on track {t + 1}")
        results.append(row)
        cur = want
        print(f"  {label}: mask {row['mask']:#04x}, counts {[x[0] for x in row['lists'][:3]]}, set {row['last_set']}, "
              f"re-seek {row['reseek']}, played track 1 (raw, step) {row['play']['t1'][:4]}...{row['play']['t1'][-3:]}", flush=True)
    rep["results"] = results

    # -- the quirk: 3 pages selected (N = 48) of a 64-step pattern: raw step -> the step the builder played
    q = results[2]["play"]["t1"] if len(results) > 2 else []
    at = {x: y for x, y in q}
    rep["quirk"] = {"mask": 7, "n": results[2]["lists"][0][0] if len(results) > 2 else None, "raw_to_played": q,
                    "wraps_48_63_to_0_15": all(at.get(x) == x - 48 for x in range(48, 64) if at.get(x) is not None)}
    print(f"  the 3-page / 64-step quirk: N = {rep['quirk']['n']}, raw 47 -> {at.get(47)}, raw 48 -> {at.get(48)}, "
          f"raw 63 -> {at.get(63)}; steps 48..63 play list[0..15]: {rep['quirk']['wraps_48_63_to_0_15']}", flush=True)

    # -- a mask, then the UI pattern changed (stopped: PTN + TRIG 2 selects the next pattern): the new pattern's byte is 0
    # (the PM constructor), the old one's byte and playlists, and back: a stale playlist with the mask 0?
    set_mask(cur, 0x05)
    old = pm()
    r.ptn_trig(1)
    c.periods(40)
    r.keep()
    new = pm()
    chg = {"old_ui": c.read(UI_PAT, 1)[0], "changed": new != old, "new_mask": mask_of(new), "old_mask": mask_of(old),
           "old_counts": [x[0] for x in playlists(old)][:3], "new_counts": [x[0] for x in playlists(new)][:3],
           "playing_is_ui": c.long(new + 112 + 16) == c.long(SEQ_PATTERN)}
    r.ptn_trig(0)                                       # back to the first pattern
    c.periods(40)
    r.keep()
    back = pm()
    chg.update({"back_is_old": back == old, "back_mask": mask_of(back), "back_counts": [x[0] for x in playlists(back)][:3]})
    rep["ui_change"] = chg
    print(f"  UI pattern change and back: {chg}", flush=True)
    if not chg["changed"]:
        fails.append("PTN + TRIG 2 did not change the UI pattern")
    elif mask_of(new) != 0:
        fails.append(f"the new UI pattern's mask is {mask_of(new):#04x}, not 0")
    if not a.stock:
        # the UI pattern is not the playing one. Stopped, PTN + TRIG moves the sequencer's pattern with the UI's (measured above:
        # playing_is_ui), and the sequencer rewrites its own pointer, so the other side of the UI pass's test is moved: the model's
        # track 1 data pointer is put on the next pattern block (what a model of another pattern holds), then put back
        s, d = rx(44, bytes([0]))
        ref0 = struct.unpack(">I", d[68:72])[0] if s == 0 else None
        cur_m = pm()
        real = c.long(cur_m + 112 + 16)
        c.poke(cur_m + 112 + 16, struct.pack(">I", real + PS))
        before = (mask_of(cur_m), playlists(cur_m), c.read(cur_m, 2400))
        s, d = rx(67, bytes([0x09]))
        ref1, d2, waited = ref0, b"", 0
        for _ in range(20):                             # the UI pass takes the request at its next pass: wait for it
            c.periods(20)
            r.keep()
            waited += 20
            s2, d2 = rx(44, bytes([0]))
            ref1 = struct.unpack(">I", d2[68:72])[0] if s2 == 0 else None
            if ref1 != ref0 or mask_of(cur_m) != 0:
                break
        still_aside = c.long(cur_m + 112 + 16) == real + PS
        after = (mask_of(cur_m), playlists(cur_m), c.read(cur_m, 2400))
        c.poke(cur_m + 112 + 16, struct.pack(">I", real))
        c.periods(40)
        r.keep()
        s3, d3 = rx(44, bytes([0]))
        rep["refusal"] = {"status": s, "refused": [ref0, ref1], "unchanged": before == after, "mask_after": mask_of(cur_m),
                          "still_aside": still_aside, "live_status_mask_while_refused": d2[116],
                          "live_status_mask_after_restore": d3[116]}
        if s != 0 or ref0 is None or ref1 != ref0 + 1 or before != after or mask_of(cur_m) != 0 or d2[116] != 0 \
                or not still_aside:
            fails.append(f"PAGES with the UI pattern not the playing one: {rep['refusal']}")
        print(f"  refusal (the UI pattern is not the playing one): {rep['refusal']}, waited {waited} periods", flush=True)
    rep["panel_gesture_failed_for"] = gestures
    print(f"  masks the panel gesture did not set (stock's calls made directly): {gestures}", flush=True)
    c.periods(30)

    if not a.stock:
        rx(44, bytes([2]))                              # LIVE OFF: later requests are refused (4)
        c.periods(6)
        s, _ = rx(67, bytes([1]))
        if s != 4:
            fails.append(f"PAGES after LIVE OFF: status {s}, not 4")
        rep["cost"] = cost
        print(f"  cost (our ColdFire instructions): {cost}", flush=True)
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl10{' --stock' if a.stock else ''}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
