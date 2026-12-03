"""Live control's LOOP (cmd 68) and LENGTH (cmd 69) on the emulator (csrc/livectl/set.c, live.c; docs/design/live-control/live-control.md
"Stage 11"): the Launchpad's step loop (a range of steps looped, every track's played list written by the host's request) and the
pattern / track length, against stock's own setters, with STEPS' (107 bytes) and LIVE STATUS's (125 bytes, protocol 13) loop bytes.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot. A pattern with a trig on every step
(128 of them) of tracks 1 and 3, each step's note entry its own (step s of track 1: entry POOL_TOP - s, track 3: POOL_TOP - 128 - s),
so the sequencer's own builder result (the first note entry, where the tick and the start call the builders) tells which step it
really played. Two runs, compared by the gate on the rows both make:

    (build)   LOOP / LENGTH through lc_rx(68 / 69), the UI pass applying them
    --stock   the stock image: a loop that is a set of pages by stock's panel gesture ([PAGE] held, TRIG 9-16), a length by stock's own
              setter 0x4003b620(pattern model, track, steps) called directly (what PAGE SETUP's encoder calls); the other loops
              (8 steps, 24 steps: no stock gesture makes them) are the build's only, each with the expected list as its control

Every row (both runs): the page byte at the pattern model + 0x938, every track's played list (count at the track data + 0x5a4, the
steps u16 at + 0x5a5), no list entry at or past its track's length, the page LEDs, and PLAY: the steps the builders really played,
tracks 1 and 3 (raw step -> the step of the note entry). Beside the positives, a control: the same pattern played with no loop (every
step plays in order), so a step outside the loop that never shows would be seen. The build only: STEPS' played step against the builder's,
its bytes 104..106 (mask, loop start, loop length), LIVE STATUS's protocol 12 and bytes 116..118, the refusals (status 2, 4, 5, a UI
pattern that is not the playing one: counted refused, nothing written), LENGTH's per-track mode and the loop after a length change, the
mask and the loop after a UI pattern change in both runs.

Usage (bench): python -u scripts/emu_live_ctl11.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock] [--json OUT]"""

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
TRK_BASE, PS, UI_PAT = 0x4003EFA8, L8.PS, L8.UI_PAT
PAGES_SET, RESEEK, LEN_SET = 0x4003B5B0, 0x400D907A, 0x4003B620
PM_MASK, T_PLAYN, T_PLAYL = 0x938, 0x5A4, 0x5A5
K_NO, K_PAGE, K_PLAY, K_STOP, K_TRIG1, K_RECORD = 12, 22, 20, 21, 25, 19
TRACKS = (0, 2)                                         # the tracks with trigs
SPAN = 128                                              # steps with a trig (and a note entry) on those tracks
LOOP_CALLS = 40                                         # tick calls watched a track and a loop; MIN_STEPS_SEEN kept as ctl10's (2 / 3)


def entry(trk: int, s: int) -> int:
    return POOL_TOP - (SPAN * TRACKS.index(trk) + s)


def decode(idx):
    """a note entry index -> (track, step) of the plan"""
    if idx is None or idx < 0:
        return None
    off = POOL_TOP - idx
    if not 0 <= off < SPAN * len(TRACKS):
        return None
    return TRACKS[off // SPAN], off % SPAN


def pages_of(start: int, n: int) -> int:
    """the page byte of a loop (bit i: steps 16 i .. 16 i + 15 touched), steps past 127 left out"""
    if n == 0:
        return 0
    end = min(start + n - 1, 127)
    return sum(1 << p for p in range(start // 16, end // 16 + 1))


def main() -> int:  # noqa: C901, PLR0915
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--json", default=None)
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
    for va in (PAGES_SET, RESEEK, LEN_SET):
        uc.hook_add(UC_HOOK_CODE, on_call, begin=va, end=va)
    cost = {"pass": 0, "max": 0, "polls": 0}
    if not a.stock:
        order = sorted(r.syms.items(), key=lambda x: x[1])
        cur = {"n": 0, "in": False}

        def on_ours(uc_, address, size, user):
            if cur["in"]:
                cost["pass"] += 1
                cur["n"] += 1

        def on_poll(uc_, address, size, user):          # the UI pass: ours from its entry to the next request's entry
            cost["max"] = max(cost["max"], cur["n"])
            cost["polls"] += 1
            cur["n"], cur["in"] = 0, True

        def on_out(uc_, address, size, user):           # a request or a read: not the UI pass's
            cost["max"] = max(cost["max"], cur["n"])
            cur["n"], cur["in"] = 0, False
        for name in ("lc_set_poll", "set_pages", "put_lists", "pattern_model"):
            if name in r.syms:
                b = r.syms[name]
                uc.hook_add(UC_HOOK_CODE, on_ours, begin=b, end=next(v for k, v in order if v > b) - 1)
        uc.hook_add(UC_HOOK_CODE, on_poll, begin=r.syms["lc_set_poll"], end=r.syms["lc_set_poll"])
        for name in ("lc_rx", "lc_loop_put"):
            uc.hook_add(UC_HOOK_CODE, on_out, begin=r.syms[name], end=r.syms[name])
    r.m.flush()

    # -- the pattern: a trig on every one of 128 steps of tracks 1 and 3, every note entry its own; the length is set per row
    pat = c.long(SEQ_PATTERN)
    flags = 0x0381

    def poke_lengths(length: int, per_track: bool = False, tracks: dict | None = None) -> None:
        c.poke(pat + P_LEN, struct.pack(">h", length))
        c.poke(pat + P_MODE, bytes([1 if per_track else 0]))
        for t in range(16):
            c.poke(pat + STRIDE * t + T_LEN, struct.pack(">h", (tracks or {}).get(t, length)))
    poke_lengths(64)
    for t in range(16):
        c.poke(pat + STRIDE * t, b"".join(struct.pack(">H", flags if t in TRACKS else 0) for _ in range(128)))
        c.poke(pat + P_FIRST + 256 * t, struct.pack(">h", -1) * 128)
    for t in TRACKS:
        for s in range(SPAN):
            idx = entry(t, s)
            c.poke(pat + P_POOL + 6 * idx, bytes([0, 0, 36 + s % 90, 100, 10, 0]))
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
            out.append([n, [struct.unpack(">H", bytes([c.read(td + T_PLAYL + 2 * i, 1)[0], c.read(td + T_PLAYL + 2 * i + 1, 1)[0]]))[0]
                            for i in range(min(n, 128))]])
        return out

    def lengths() -> list:
        """[pattern length, per-track mode, each track's length (+0x48c)]"""
        return [struct.unpack(">h", c.read(pat + P_LEN, 2))[0], c.read(pat + P_MODE, 1)[0],
                [struct.unpack(">h", c.read(pat + STRIDE * t + T_LEN, 2))[0] for t in range(16)]]

    def tlen(t: int) -> int:
        ln = lengths()
        return ln[2][t] if ln[1] == 1 else ln[0]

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

    def tick_calls(n0: int, trk: int = 0) -> list:
        return [e for e in seq_log[n0:] if e[1] == trk and not e[0]]

    state = {"mask": 0, "lp": (0, 0)}                   # the page byte the stock run last set; the loop the build last asked

    def set_mask_stock(want: int) -> None:
        cur_m = state["mask"]
        r.tap(K_RECORD)                                 # GRID RECORDING: the mode whose TRIG 9-16 the page set answers
        c.periods(6)
        r.keys(K_PAGE, True, 6)
        if want == 0:
            r.tap(K_NO)
        else:
            for i in range(8):
                if (cur_m ^ want) >> i & 1:
                    r.keys(K_TRIG1 + 8 + i, True, 6)
                    r.keys(K_TRIG1 + 8 + i, False, 6)
        r.keys(K_PAGE, False, 6)
        c.periods(6)
        r.tap(K_RECORD)
        c.periods(8)
        if mask_of(pm()) != want:                       # the panel gesture did not fire here: stock's own two calls, direct
            c.call(PAGES_SET, pm(), want)
            c.call(RESEEK, 0xFFFFFFFF)
            c.periods(8)
        state["mask"] = want

    def loop_by(label: str, start: int, n: int) -> bool:
        """the build: LOOP; the stock run: the page gesture when the loop is a set of whole pages (else False: the build's only)"""
        if a.stock:
            whole = (start % 16 == 0 and n % 16 == 0) or n == 0
            if not whole:
                return False
            set_mask_stock(pages_of(start, n))
            return True
        s, d = rx(68, bytes([start, n]))
        if s != 0 or d != bytes([start, n]):
            fails.append(f"{label}: LOOP {start} {n}: status {s}, {d.hex()}")
        state["lp"] = (start, n)
        c.periods(8)
        return True

    def length_by(label: str, track: int, steps: int) -> None:
        """the build: LENGTH (track 255 = all); the stock run: stock's own setter 0x4003b620 for the same tracks"""
        if a.stock:
            per = lengths()[1] == 1
            for t in (range(16) if track == 255 and per else [0 if track == 255 else track]):
                c.call(LEN_SET, pm(), t, steps)
            c.periods(8)
            return
        s, d = rx(69, bytes([track, steps]))
        if s != 0 or d != bytes([track, steps]):
            fails.append(f"{label}: LENGTH {track} {steps}: status {s}, {d.hex()}")
        c.periods(8)

    def expect_loop(start: int, n: int) -> tuple:
        """what STEPS / LIVE STATUS must report for LOOP(start, n): (mask, start, length), steps past 127 do not exist"""
        n = min(n, 128 - start)
        return (pages_of(start, n), start, n) if n else (0, 0, 0)

    def reads(label: str, want: tuple) -> dict:
        """(build) STEPS (107 bytes) and LIVE STATUS (125 bytes, protocol 13): the mask and the loop bytes"""
        s1, d1 = rx(46, bytes([0, 0]))
        s2, d2 = rx(44, bytes([0]))
        got1 = tuple(d1[104:107]) if s1 == 0 and len(d1) == 107 else None
        got2 = tuple(d2[116:119]) if s2 == 0 and len(d2) == 131 and d2[0] == 16 else None
        if got1 != want or got2 != want:
            fails.append(f"{label}: STEPS {got1} ({len(d1)} bytes), LIVE STATUS {got2} ({len(d2)} bytes, protocol {d2[:1].hex()}), "
                         f"expected {want}")
        return {"steps": got1, "status": got2}

    def play_and_watch(label: str, need: int, want: tuple) -> dict:
        """PLAY, NEED builder calls; the steps played; (build) STEPS against the builder at three points"""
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
                got = decode(last[4])
                row = {"raw": last[2], "played": got[1] if got else None, "steps": d[4] if s == 0 else None,
                       "tail": tuple(d[104:107]) if s == 0 and len(d) == 107 else None, "len": len(d)}
                rows.append(row)
                if s != 0 or len(d) != 107 or d[4] != row["played"] or row["tail"] != want:
                    fails.append(f"{label}: STEPS at raw step {row['raw']}: {row}, the builder played {row['played']}, tail {want}")
            if n >= need + 4:
                break
        r.tap(K_STOP)
        c.periods(30)
        return {"t1": played(n0, 0)[:need], "t3": played(n0, 2)[:need], "steps": rows, "need": need}

    def check_row(label: str, start: int, n: int, need: int = LOOP_CALLS, extra: str = "") -> dict:
        """the loop (start, n) set, the state read, then played"""
        n_calls = len(calls)
        want = expect_loop(start, n)
        row: dict = {"what": label, "loop": [start, n]}
        if not loop_by(label, start, n):
            row["skipped"] = "stock has no gesture for it"
            return row
        model = pm()
        row.update({"mask": mask_of(model), "lists": playlists(model), "lens": lengths(), "leds": r.leds()})
        row["reseek"] = [x[1] for x in calls[n_calls:] if x[0] == RESEEK][-1:]
        if row["mask"] != want[0]:
            fails.append(f"{label}: the byte at +0x938 is {row['mask']:#04x}, not {want[0]:#04x}")
        if row["reseek"] != [0xFFFFFFFF]:
            fails.append(f"{label}: 0x400d907a(-1) did not run after the set ({row['reseek']})")
        exp = {}
        for t in range(16):                             # the list: the loop's steps, clipped to the track's own length
            tl = tlen(t)
            exp[t] = [i for i in range(start, start + n) if i < tl and i < 128]
            if row["lists"][t] != [len(exp[t]), exp[t]]:
                fails.append(f"{label}: track {t + 1}'s list {row['lists'][t]}, expected {[len(exp[t]), exp[t]]} (length {tl})")
            if any(x >= tl for x in row["lists"][t][1]):
                fails.append(f"{label}: track {t + 1}'s list reaches past its length {tl}")
        if not a.stock:
            row["reads"] = reads(label, want)
        row["play"] = play_and_watch(label, need, want)
        for t, key in ((0, "t1"), (2, "t3")):
            seqp = row["play"][key]
            lst = exp[t]
            expect = [lst[raw % len(lst)] if lst else raw for raw, _ in seqp]
            got = [x[1] for x in seqp]
            pairs = [(g, e) for g, e in zip(got, expect) if g is not None]
            if any(g != e for g, e in pairs) or len(pairs) < len(got) * 2 // 3:
                fails.append(f"{label}: track {t + 1} played {got[:20]}..., the list says {expect[:20]}...")
            if len(seqp) < need:
                fails.append(f"{label}: only {len(seqp)} builder calls on track {t + 1}")
        row["exp0"] = exp[0]
        print(f"  {label}{extra}: loop {start}+{n}, mask {row['mask']:#04x}, N {[x[0] for x in row['lists'][:3]]}, played track 1 "
              f"(raw, step) {row['play']['t1'][:3]}...{row['play']['t1'][-2:]}", flush=True)
        return row

    def seen_steps(row: dict) -> set:
        return {y for _x, y in row["play"]["t1"] if y is not None}

    results: list[dict] = []

    # -- before LIVE ON, the argument errors
    if not a.stock:
        for cmd, args in ((68, bytes([0, 8])), (69, bytes([255, 8]))):
            s, _ = rx(cmd, args)
            if s != 4:
                fails.append(f"cmd {cmd} before LIVE ON: status {s}, not 4")
        s, d = rx(44, bytes([1, 1]))
        r.lease = c.long(FRAMES)
        if s != 0 or d[0] != 16 or len(d) != 131:
            fails.append(f"LIVE ON: status {s}, protocol {d[:1].hex()} (16), {len(d)} bytes (131)")
        bad = [(68, b""), (68, bytes([5])), (68, bytes([128, 8])), (68, bytes([0, 129])), (68, bytes([255, 8])),
               (69, b""), (69, bytes([255])), (69, bytes([255, 0])), (69, bytes([255, 129])), (69, bytes([16, 8])),
               (69, bytes([3, 8]))]                     # (the last: one track while the pattern has one length for all)
        stat = [(cmd, args.hex(), rx(cmd, args)[0]) for cmd, args in bad]
        rep["bad_args"] = stat
        if any(x[2] != 2 for x in stat):
            fails.append(f"bad LOOP / LENGTH arguments are not all status 2: {stat}")
        s, d = rx(46, bytes([0, 0]))
        if s != 0 or len(d) != 107 or tuple(d[104:107]) != (0, 0, 0):
            fails.append(f"STEPS before any loop: status {s}, {len(d)} bytes, tail {d[104:107].hex()} (107 bytes, 0 0 0)")
        s, d = rx(44, bytes([0]))
        if s != 0 or tuple(d[116:119]) != (0, 0, 0):
            fails.append("LIVE STATUS before any loop: bytes 116..118 are not 0")
        # the old reader: the first 105 bytes of STEPS / 117 of LIVE STATUS keep their places (protocol 9's layout)
        rep["old_client"] = {"steps_head": 104, "status_head": 116}
    model = pm()
    if mask_of(model) != 0 or any(x[0] for x in playlists(model)):
        fails.append(f"before any loop: byte {mask_of(model)}, a playlist not empty")

    # -- state A: 64 steps, the pattern has one length
    ctl = check_row("A0 control, no loop", 0, 0, 72)
    results.append(ctl)
    ctl_steps = seen_steps(ctl)
    if ctl_steps != set(range(64)):
        fails.append(f"A0 control: the steps played with no loop are {sorted(ctl_steps)[:8]}.., not every step 0..63")
    for label, s0, n0, need in (("A1 8 steps from 8 (a quarter page)", 8, 8, LOOP_CALLS), ("A2 16 steps from 16 (page 2)", 16, 16, LOOP_CALLS),
                                ("A3 32 steps from 32 (pages 3 and 4)", 32, 32, 72), ("A4 the whole length", 0, 64, 72),
                                ("A5 16 steps from 56, past the length (clipped to 56..63)", 56, 16, LOOP_CALLS),
                                ("A6 8 steps from 80, wholly past the length (every step plays)", 80, 8, LOOP_CALLS),
                                ("A7 24 steps from 8 (24 does not divide 64: the quirk)", 8, 24, 72),
                                ("A8 cleared", 0, 0, LOOP_CALLS)):
        row = check_row(label, s0, n0, need)
        results.append(row)
        if "skipped" not in row and 0 < n0 and s0 + n0 <= 64 and n0 < 64:
            out = ctl_steps - seen_steps(row)           # the control: steps the loop leaves out did play without it
            if not out or not seen_steps(row) <= set(range(s0, s0 + n0)):
                fails.append(f"{label}: played {sorted(seen_steps(row))[:10]}.. against the control's {len(ctl_steps)} steps")

    # -- state B: LENGTH 255 in a pattern with one length, shrink / extend under a loop
    length_by("B", 255, 16)
    ln = lengths()
    rep["len_16"] = ln
    if ln[0] != 16 or ln[1] != 0:
        fails.append(f"LENGTH 255 16: the pattern's length is {ln[0]} (mode {ln[1]}), not 16")
    results.append(check_row("B1 8 steps from 8 in 16 steps", 8, 8))
    results.append(check_row("B2 control in 16 steps", 0, 0))
    ctl16 = seen_steps(results[-1])
    if ctl16 != set(range(16)):
        fails.append(f"B2 control: the steps played are {sorted(ctl16)}, not 0..15")
    results.append(check_row("B3 8 steps from 8 again", 8, 8))
    length_by("B", 255, 48)                             # extend under the loop: it stays, written again
    ln = lengths()
    chk = {"len": ln[0], "mask": mask_of(pm()), "lists": playlists(pm())}
    rep["extend_under_loop"] = chk
    if not a.stock and (ln[0] != 48 or chk["mask"] != pages_of(8, 8) or any(x != [8, list(range(8, 16))] for x in chk["lists"])):
        fails.append(f"LENGTH 48 under the loop 8+8: {chk['len']} steps, byte {chk['mask']:#04x}, lists {[x[0] for x in chk['lists']]}")
    if not a.stock:
        reads("B4 extended under the loop", expect_loop(8, 8))
    results.append(check_row("B5 8 steps from 32, in the new area (16..47)", 32, 8))
    length_by("B", 255, 16)                             # shrink under it: past the length, every step plays; the loop is kept
    chk = {"len": lengths()[0], "mask": mask_of(pm()), "n": [x[0] for x in playlists(pm())]}
    rep["shrink_past_loop"] = chk
    if chk["len"] != 16 or (not a.stock and any(chk["n"])):
        fails.append(f"LENGTH 16 under the loop 32+8: lists {chk['n']}, expected all 0")
    if not a.stock:
        reads("B6 shrunk past the loop", expect_loop(32, 8))
    length_by("B", 255, 64)                             # and out again: the loop is in the clip again
    chk = {"len": lengths()[0], "lists": playlists(pm())}
    rep["extend_back"] = chk
    if chk["len"] != 64 or (not a.stock and any(x != [8, list(range(32, 40))] for x in chk["lists"])):
        fails.append(f"LENGTH 64 after the shrink: {chk['len']} steps, lists {[x[0] for x in chk['lists']]}")
    results.append(check_row("B7 16 steps from 32", 32, 16))
    length_by("B", 255, 40)                             # shrink to the middle of the loop: clipped
    chk = {"len": lengths()[0], "lists": playlists(pm())}
    rep["shrink_into_loop"] = chk
    if chk["len"] != 40 or (not a.stock and any(x != [8, list(range(32, 40))] for x in chk["lists"])):
        fails.append(f"LENGTH 40 under the loop 32+16: {chk['len']} steps, lists {[x[0] for x in chk['lists']]}")
    results.append(check_row("B8 cleared in 40 steps", 0, 0))

    # -- state C: each track its own length
    poke_lengths(64, per_track=True)
    c.periods(10)
    length_by("C", 255, 32)
    ln = lengths()
    rep["per_track_all"] = ln
    if ln[1] != 1 or ln[2] != [32] * 16:
        fails.append(f"per-track LENGTH 255 32: {ln}")
    length_by("C", 2, 16)
    ln = lengths()
    rep["per_track_one"] = ln
    if ln[2] != [32, 32, 16] + [32] * 13:
        fails.append(f"per-track LENGTH track 3 = 16: {ln[2]}")
    results.append(check_row("C1 8 steps from 0, track 3 has 16 steps and track 1 has 32", 0, 8))
    results.append(check_row("C2 16 steps from 16: track 3 (16 steps) plays every step, track 1 loops 16..31", 16, 16))
    length_by("C", 2, 64)                               # a track grows under the loop
    chk = playlists(pm())
    rep["per_track_grow"] = [chk[0], chk[2]]
    if not a.stock and (chk[2] != [16, list(range(16, 32))] or chk[0] != [16, list(range(16, 32))]):
        fails.append(f"per-track LENGTH track 3 = 64 under the loop 16+16: lists {chk[0]} {chk[2]}")
    results.append(check_row("C3 cleared", 0, 0))
    poke_lengths(64)
    c.periods(10)

    # -- the refusals: queue full (5), the UI pattern not the playing one (counted refused, nothing written)
    if not a.stock:
        sts = [rx(68, bytes([0, 16]))[0] for _ in range(17)]
        rep["queue_full"] = sts
        if sts[:16] != [0] * 16 or sts[16] != 5:
            fails.append(f"LOOP: 16 queued then a 17th: {sts}")
        c.periods(20)
        r.keep()
        sts = [rx(69, bytes([255, 64]))[0] for _ in range(17)]
        if sts[:16] != [0] * 16 or sts[16] != 5:
            fails.append(f"LENGTH: 16 queued then a 17th: {sts}")
        c.periods(20)
        r.keep()
        rx(68, bytes([0, 0]))
        c.periods(20)
    set_back = state["mask"]
    state["mask"] = set_back
    if a.stock:
        set_mask_stock(0x01)                            # the same pattern change test as the build's, from page 1
    else:
        rx(68, bytes([0, 16]))
        c.periods(10)
    old = pm()
    r.ptn_trig(1)
    c.periods(40)
    r.keep()
    new = pm()
    chg = {"changed": new != old, "new_mask": mask_of(new), "old_mask": mask_of(old),
           "old_counts": [x[0] for x in playlists(old)][:3], "new_counts": [x[0] for x in playlists(new)][:3],
           "playing_is_ui": c.long(new + 112 + 16) == c.long(SEQ_PATTERN)}
    if not a.stock:
        chg["new_reads"] = reads("UI pattern changed", (0, 0, 0))
    r.ptn_trig(0)                                       # back to the first pattern
    c.periods(40)
    r.keep()
    back = pm()
    chg.update({"back_is_old": back == old, "back_mask": mask_of(back), "back_counts": [x[0] for x in playlists(back)][:3]})
    if not a.stock:
        chg["back_reads"] = reads("back to the first pattern", (0, 0, 0))
    rep["ui_change"] = chg
    print(f"  UI pattern change and back: {chg}", flush=True)
    if not chg["changed"]:
        fails.append("PTN + TRIG 2 did not change the UI pattern")
    elif mask_of(new) != 0:
        fails.append(f"the new UI pattern's mask is {mask_of(new):#04x}, not 0")
    if not a.stock:
        cur_m = pm()
        real = c.long(cur_m + 112 + 16)
        rep["refusal"] = {}
        for cmd, args in ((68, bytes([8, 8])), (69, bytes([255, 24]))):
            s, d = rx(44, bytes([0]))
            ref0 = struct.unpack(">I", d[68:72])[0] if s == 0 else None
            c.poke(cur_m + 112 + 16, struct.pack(">I", real + PS))     # a model of another pattern: its data is not the playing one's
            before = (mask_of(cur_m), playlists(cur_m), lengths(), c.read(cur_m, 2400))
            s, d = rx(cmd, args)
            ref1, d2 = ref0, b""
            for _ in range(20):                         # the UI pass takes the request at its next pass: wait for it
                c.periods(20)
                r.keep()
                s2, d2 = rx(44, bytes([0]))
                ref1 = struct.unpack(">I", d2[68:72])[0] if s2 == 0 else None
                if ref1 != ref0:
                    break
            aside = c.long(cur_m + 112 + 16) == real + PS
            after = (mask_of(cur_m), playlists(cur_m), lengths(), c.read(cur_m, 2400))
            c.poke(cur_m + 112 + 16, struct.pack(">I", real))
            c.periods(40)
            r.keep()
            rep["refusal"][cmd] = {"status": s, "refused": [ref0, ref1], "unchanged": before == after, "aside": aside,
                                   "loop_reported_while_aside": tuple(d2[116:119])}
            if s != 0 or ref0 is None or ref1 != ref0 + 1 or before != after or not aside or tuple(d2[116:119]) != (0, 0, 0):
                fails.append(f"cmd {cmd} with the UI pattern not the playing one: {rep['refusal'][cmd]}")
        print(f"  refusals (the UI pattern is not the playing one): {rep['refusal']}", flush=True)
        rx(44, bytes([2]))                              # LIVE OFF: later requests are refused (4)
        c.periods(6)
        for cmd, args in ((68, bytes([0, 8])), (69, bytes([255, 8]))):
            s, _ = rx(cmd, args)
            if s != 4:
                fails.append(f"cmd {cmd} after LIVE OFF: status {s}, not 4")
        rep["cost"] = cost
        print(f"  cost (our ColdFire instructions): {cost}", flush=True)
    rep["results"] = results
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl11{' --stock' if a.stock else ''}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
