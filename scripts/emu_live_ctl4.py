"""Live control's stage 4 on the emulator (csrc/livectl/info.c, docs/design/live-control/live-control.md "Stage 4"): read-only requests.

The ColdFire alone on the coupled emulator (as emu_live_ctl.py), the build from the stock-booted snapshot. Every reply is
compared with stock's own state or stock's own drawing:

    SCALE     (50) the scale index of tracks 1 and 3, per track and per pattern, at -1, 0, 5, 33, 34 and an out-of-range
              byte: each equal to the name index stock's KEYBOARD SETUP page draws for that track ([FUNC] + [KEYBOARD],
              stock's name getter 0x40150376 hooked while it draws, the active track set by stock's select); the 36
              long and short names, paged, equal to stock's own strings; bad arguments refused (2).
    LEVEL     MIXER's LEVEL byte for every track equal to the kit's; then the LEVEL encoder turned on track 1 and on
              track 3 through the panel: the byte follows what stock wrote, the other tracks' stay.
    PATTERNS  (51) every bank's mask equal to stock's own pattern-empty test (0x4003b3fa) on each of the 128 patterns and
              to the RAM (any trig bit); then trigs removed from one pattern and placed in two empty ones, every bank
              asked again; 255 = the playing pattern's bank; bad bank refused. The instructions one bank costs.
    SONG      (52) 12 rows made in song 3 by stock's own insert and setters (pattern, repeats, tempo, mutes): every row
              equal to stock's getters / the row's bytes, paged; then song 1 played in song mode (stock's mode setter,
              PLAY): at each change SONG's row and pass equal the player's, the sequencer plays the row's pattern, row 0
              twice (repeats 1), then rows 1, 2 and round again, each row timed at its tempo.

Usage (bench): python -u scripts/emu_live_ctl4.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

from emu_live_ctl import Paced, SEQ_PATTERN, KIT_PTR, SCRATCH, STRIDE   # noqa: E402

TRACK_SELECT = 0x400717F8
SCALE_LONG, SCALE_SHORT = 0x40150386, 0x40150376
PAT_EMPTY, PAT_ARRAY, PAT_SIZE = 0x4003B3FA, 0x4121998C, 122478
P_KB_FLAGS, P_SCALE, T_SCALE = 0x1DD61, 0x1DD5D, 0x492
K_FUNC, K_KEYBOARD, K_NO = 17, 18, 12
ENC_LEVEL = 8                                           # the panel's encoder channel 8: ENCODER LEVEL


def cstr(c, va, limit=40) -> bytes:
    b = c.read(va, limit)
    return b[:b.index(0)] if 0 in b else b


APP = 0x4018AC5A
SETTINGS = 0x4003E40E                                   # (app) -> the project settings object
SONG_OBJ, SONG_OBJ_SIZE = 323092, 84                    # song s's object: app + 323092 + 84 s
SONG_L, SONG_SIZE = 0x423FF4EB, 3694
ROW_INSERT, ROW_PTN, ROW_REPEAT, ROW_TEMPO, ROW_MUTE = 0x4004ADE8, 0x4004AD10, 0x4004A05A, 0x4004A4C0, 0x4004A10A
GET_PTN, GET_REPEAT, GET_MUTE = 0x40049FE2, 0x4004A01E, 0x4004A0CE
MODE_SET = 0x40047320                                   # (settings, 0 / 1): stock's song mode setter
SONG_SEL, PL_ROW, PL_REP, FRAMES = 0x42432A8D, 0x4463FD04, 0x4463FD10, 0x4058F8D4
K_PLAY, K_STOP = 20, 21


def parse_song(d: bytes) -> dict:
    h = {"song": d[0], "on": d[1], "rows": d[2], "now": d[3], "rep": d[4], "cue": d[5], "end": d[6],
         "per_song": d[7], "tempo": d[8] << 8 | d[9], "first": d[10], "n": d[11], "row": []}
    for k in range(d[11]):
        w = d[12 + 9 * k:21 + 9 * k]
        h["row"].append((w[0], w[1], w[2], w[3] << 8 | w[4], w[5] << 8 | w[6], w[7] << 8 | w[8]))
    return h


def song_rows_check(c, rx, fails, rep, obj) -> None:
    """song 3 (index 2): 12 rows by stock's insert and setters, read in two replies, against stock's getters"""
    o, L = obj[2], SONG_L + SONG_SIZE * 2
    for r in range(12):
        c.call(ROW_INSERT, o, r)
        c.call(ROW_PTN, o, r, (7 * r + 3) % 128)
        c.call(ROW_REPEAT, o, r, r % 4)
    c.call(ROW_TEMPO, o, 3, 9000)
    c.call(ROW_MUTE, o, 5, 0x8421)
    got, first = [], 0
    while first < 12:
        st, d = rx(52, bytes([2, first]))
        h = parse_song(d) if st == 0 else None
        if st or h["rows"] != 12 or h["first"] != first or not h["n"] or 4 + len(d) > 112:
            fails.append(f"SONG 3 from row {first}: status {st}, {h}")
            break
        got += h["row"]
        first += h["n"]
    want = []
    for r in range(12):
        w = c.read(L + 16 + 37 * r, 37)
        want.append((c.call(GET_PTN, o, r)[0] & 0xFF, c.call(GET_REPEAT, o, r)[0] & 0xFF, w[8],
                     struct.unpack(">I", w[9:13])[0], c.call(GET_MUTE, o, r)[0] & 0xFFFF,
                     struct.unpack(">I", w[15:19])[0]))
    if got != want:
        fails.append(f"SONG 3 rows {got} != stock's {want}")
    if len(got) < 6 or got[3][3] != 9000 or got[5][4] != 0x8421 or got[2][1] != 2:
        fails.append(f"SONG 3: the setters' tempo / mute / repeats not read back: {got[:6]}")
    rep["song_rows"] = got
    for bad in (bytes([16, 0]), bytes([0, 99])):
        st, _ = rx(52, bad)
        if st != 2:
            fails.append(f"SONG {bad.hex()}: status {st}, not 2")


def song_play(c, rx, fails, key):
    """song mode on, PLAY: SONG's row and pass against the player's at every period; -> the changes seen"""
    def s32(va):
        return struct.unpack(">i", c.read(va, 4))[0]
    c.panel.tap(key(K_PLAY))
    seen, frames0 = [], c.long(FRAMES)
    for _ in range(3000):
        c.periods(10)
        st, d = rx(52, bytes([255, 0]))
        h = parse_song(d)
        cur = (h["now"], h["rep"], c.long(c.long(SEQ_PATTERN) + 0x1DE6A))
        if (h["now"], h["rep"]) != (s32(PL_ROW), s32(PL_REP)):
            fails.append(f"SONG during play: row {h['now']} pass {h['rep']}, the player's {s32(PL_ROW)}, {s32(PL_REP)}")
            break
        if not seen or seen[-1][1:] != cur:
            seen.append((c.long(FRAMES) - frames0, *cur))
        if len(seen) >= 6:
            break
    c.panel.tap(key(K_STOP))
    c.periods(20)
    return seen


def song_check(c, rx, fails, rep, key) -> None:
    """SONG against stock's own songs: rows made by stock's insert and setters, read back by stock's getters; then song
    mode on (stock's setter), PLAY: the row and pass SONG reports are the player's, the pattern the sequencer switched
    to is the row's, each row's repeats and tempo as played (timed in audio frames)"""
    app = c.call(APP)[0] & 0xFFFFFFFF
    settings = c.call(SETTINGS, app)[0] & 0xFFFFFFFF
    obj = [app + SONG_OBJ + SONG_OBJ_SIZE * s for s in range(16)]
    for s in (0, 2, 15):
        L = c.call(c.long(c.long(obj[s]) + 40), obj[s])[0] & 0xFFFFFFFF
        if L != SONG_L + SONG_SIZE * s:
            fails.append(f"SONG {s}: stock's object holds {L:#x}, not {SONG_L + SONG_SIZE * s:#x}")
    st, d = rx(52, bytes([255, 0]))
    h0 = parse_song(d) if st == 0 else None
    if st or h0["song"] != c.long(SONG_SEL) or h0["on"] or h0["now"] != 255:
        fails.append(f"SONG before: status {st}, {h0}")
    song_rows_check(c, rx, fails, rep, obj)
    # song 1 (index 0, the selected one): three rows, 16 steps each (the row's length field), played in song mode
    o = obj[0]
    plan = [(2, 1, None), (5, 0, 18000), (9, 0, None)]          # pattern, repeats, tempo (None: the pattern's)
    for r, (ptn, rp_, tempo) in enumerate(plan):
        c.call(ROW_INSERT, o, r)
        c.call(ROW_PTN, o, r, ptn)
        c.call(ROW_REPEAT, o, r, rp_)
        if tempo:
            c.call(ROW_TEMPO, o, r, tempo)
        c.poke(SONG_L + 16 + 37 * r + 15, struct.pack(">I", 16))
    st, d = rx(52, bytes([0, 0]))
    rows = parse_song(d)["row"] if st == 0 else []
    c.call(MODE_SET, settings, 1)
    c.periods(10)
    st, d = rx(52, bytes([255, 0]))
    h = parse_song(d) if st == 0 else None
    if st or not h["on"] or h["now"] != 0 or h["song"] != 0:
        fails.append(f"SONG after song mode on: status {st}, {h}")
    seen = song_play(c, rx, fails, key)
    c.call(MODE_SET, settings, 0)
    c.periods(10)
    st, d = rx(52, bytes([255, 0]))
    if st or parse_song(d)["on"]:
        fails.append("SONG: song mode still on after stock's setter turned it off")
    rep["song_play"], rep["song_play_rows"] = seen, rows
    order = [(x[1], x[2]) for x in seen]
    if order[:5] != [(0, 0), (0, 1), (1, 0), (2, 0), (0, 0)]:
        fails.append(f"SONG played rows (row, pass) {order}, not 0, 0, 1, 2, 0")
    for x in seen:
        if not rows or x[1] >= len(rows) or x[3] != rows[x[1]][0]:
            fails.append(f"SONG row {x[1]}: the sequencer plays pattern {x[3]}, SONG says {rows}")
    # each whole pass (16 steps, a quarter beat each) against the row's tempo from SONG (BPM x 120)
    for a_, b_ in zip(seen[1:], seen[2:]):
        r = a_[1]
        want_f = 16 * 15 * 1500 * 120 / rows[r][3] if r < len(rows) and rows[r][3] else None
        took = b_[0] - a_[0]
        if not want_f or abs(took - want_f) > 0.08 * want_f:
            fails.append(f"SONG row {r}: {took} frames, its tempo {rows[r][3] / 120 if r < len(rows) else None} "
                         f"BPM says {want_f}")
    rep["song_summary"] = (f"; SONG: 12 rows as stock's getters, song mode played (row, pass) {order[:5]} with the "
                           f"patterns and tempos SONG reported")
    print(f"  SONG: rows of song 3 {rep['song_rows'][:3]}...; played {seen}", flush=True)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    c = Paced(a.build, a.snapshot, a.stock_image, dsp=False)
    uc, pn = c.uc, c.panel
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    lay = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    fails: list[str] = []
    rep: dict = {"fails": fails}
    count = {"on": False, "n": 0}

    def on_insn(uc_, address, size, user):
        if count["on"]:
            count["n"] += 1
    # the instructions a request costs: our requests' code (lc_info_rx, scale and patterns inlined) and the stock code
    # it calls (the pattern-empty test, the scale name getters); hooked before anything runs (a hook added later
    # misses the blocks already translated)
    syms = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    lo = syms["lc_info_rx"]
    hi = min(v for v in syms.values() if v > lo)
    for b, e in ((lo, hi), (PAT_EMPTY, 0x4003B43A), (0x40050AB4, 0x40050AF6), (SCALE_SHORT, SCALE_LONG + 16)):
        uc.hook_add(UC_HOOK_CODE, on_insn, begin=b, end=e - 1)

    def rx(cmd, args: bytes, cost=False):
        rq = bytes([0x12, 0x34, cmd]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        count.update(on=cost, n=0)
        try:
            r, _pc = c.call(lay["lc_rx"], cmd, SCRATCH, len(rq), rp, 4, rp + 3)
        finally:
            count["on"] = False
        out = c.read(rp, r)
        return out[3], out[4:]

    def key(code):
        return divmod(code - 1, 8)

    c.periods(8)
    pat = c.long(SEQ_PATTERN)
    st, d = rx(44, bytes([1, 1]))                       # LIVE ON (the requests need REMOTE CONTROL ON only)
    if st != 0 or d[0] != 24:
        fails.append(f"LIVE ON: status {st}, protocol {d[:1].hex()} (24 expected; 23 was LC_MENU, 22 TRACK FILL, 21 was LC_OBCUE, 18 was LC_APP, 17 LC_DACVOL's, 16 was the step push's, 15 was the DAC role's, 13 PRESET's, 12 was livemix's, 11 was stage 12's, 3 was stage 4's, 4 stage 5's, 5 stage 6's, 6 stage 7's, 7 stage 8's)")

    # -- SCALE ---------------------------------------------------------------------------------------------------
    drawn: list[int] = []

    def on_short(uc_, address, size, user):
        sp = uc_.reg_read(K.UC_M68K_REG_A7)
        drawn.append(struct.unpack(">i", bytes(uc_.mem_read(sp + 4, 4)))[0])
    uc.hook_add(UC_HOOK_CODE, on_short, begin=SCALE_SHORT, end=SCALE_SHORT)

    def page_draws():
        """[FUNC] + [KEYBOARD]: the name index stock's KEYBOARD SETUP draws (for the active track), page closed"""
        drawn.clear()
        pn.hold(key(K_FUNC), 3_000_000)
        pn.tap(key(K_KEYBOARD))
        pn.let_go(key(K_FUNC))
        c.periods(6)
        got = sorted(set(drawn))
        pn.tap(key(K_NO))
        c.periods(4)
        return got

    def select(t):
        c.call(TRACK_SELECT, t)
        c.periods(4)

    flags0 = c.read(pat + P_KB_FLAGS, 1)[0]
    saved = (c.read(pat + P_SCALE, 1), c.read(pat + T_SCALE, 1), c.read(pat + STRIDE * 2 + T_SCALE, 1))
    scale_rows = []
    for mode in ("track", "pattern"):
        c.poke(pat + P_KB_FLAGS, bytes([(flags0 | 4) if mode == "track" else (flags0 & ~4 & 0xFF)]))
        for v1, v3 in ((-1, 5), (0, 33), (5, 34), (34, 0), (40, -7)):
            if mode == "track":
                c.poke(pat + T_SCALE, struct.pack(">b", v1))
                c.poke(pat + STRIDE * 2 + T_SCALE, struct.pack(">b", v3))
            else:
                c.poke(pat + P_SCALE, struct.pack(">b", v1))
            for t in (0, 2):
                if mode == "pattern" and t == 2:
                    continue
                select(t)
                stock = page_draws()
                st1, d1 = rx(50, bytes([t, 0, 1]))
                st2, d2 = rx(50, bytes([255, 0, 1]))
                row = {"mode": mode, "track": t + 1, "byte": v1 if t == 0 else v3, "stock": stock,
                       "ours": d1[1] if st1 == 0 else None, "active": d2[1] if st2 == 0 else None}
                scale_rows.append(row)
                if st1 or st2 or len(stock) != 1 or d1[1] != stock[0] or d2[1] != stock[0] or d2[0] != t:
                    fails.append(f"SCALE {row}: status {st1}/{st2}")
                if st1 == 0 and d1[2] != (1 if mode == "track" else 0):
                    fails.append(f"SCALE {row}: per-track byte {d1[2]}")
    rep["scale"] = scale_rows
    print(f"  SCALE: {len(scale_rows)} cases against stock's KEYBOARD SETUP page, e.g. {scale_rows[:3]}", flush=True)
    c.poke(pat + P_KB_FLAGS, bytes([flags0]))
    c.poke(pat + P_SCALE, saved[0])
    c.poke(pat + T_SCALE, saved[1])
    c.poke(pat + STRIDE * 2 + T_SCALE, saved[2])
    select(0)
    for kind, fn in ((0, SCALE_LONG), (1, SCALE_SHORT)):
        want = [cstr(c, c.call(fn, i)[0] & 0xFFFFFFFF) for i in range(36)]
        got, first, pages = [], 0, 0
        while first < 36 and pages < 40:
            st, d = rx(50, bytes([0, first, kind]), cost=True)
            rep.setdefault("scale_cost", []).append(count["n"])
            if st != 0 or d[3] != 36 or d[4] != first or d[5] == 0:
                fails.append(f"SCALE names kind {kind} from {first}: status {st}, {d[:6].hex()}")
                break
            k = 8                                       # stage 6: data[6] root, data[7] key mode, the names from data[8]
            for _ in range(d[5]):
                got.append(bytes(d[k + 1:k + 1 + d[k]]))
                k += 1 + d[k]
            if k != len(d) or 4 + len(d) > 112:
                fails.append(f"SCALE names kind {kind}: reply {len(d)} bytes, parsed {k}")
            first += d[5]
            pages += 1
        if got != want:
            fails.append(f"SCALE names kind {kind}: {got} != stock's {want}")
        rep[f"names{kind}"] = [x.decode("latin1") for x in got]
        rep[f"name_pages{kind}"] = pages
    print(f"  SCALE names: {rep['names0'][:3]}...{rep['names0'][-1:]} in {rep['name_pages0']} replies, "
          f"short {rep['names1'][:3]} in {rep['name_pages1']}", flush=True)
    for bad in (bytes([16, 0, 0]), bytes([0, 36, 0]), bytes([0, 0, 2])):
        st, _ = rx(50, bad)
        if st != 2:
            fails.append(f"SCALE {bad.hex()}: status {st}, not 2")

    # -- LEVEL ---------------------------------------------------------------------------------------------------
    def levels():
        st, d = rx(45, b"")
        if st != 0 or len(d) != 106:
            fails.append(f"MIXER: status {st}, {len(d)} bytes")
            return None
        return [d[10 + 6 * t + 5] for t in range(16)]

    def kit_levels():
        kit = c.long(KIT_PTR)
        return [c.read(kit + 0x14 + 2 * t, 1)[0] for t in range(16)]

    lv0, k0 = levels(), kit_levels()
    if lv0 != k0 or 255 in (lv0 or [255]):
        fails.append(f"MIXER LEVEL {lv0} != the kit's {k0}")
    lv_steps = [lv0]
    for t in (0, 2):
        select(t)
        before = levels()
        for _ in range(4):
            pn.m.pc = pn.panelin.encoder(pn.m.m, pn.profile, ENC_LEVEL, -3)
            pn.settle(5_000_000)
            c.periods(4)
        after, kl = levels(), kit_levels()
        lv_steps.append(after)
        if after != kl:
            fails.append(f"LEVEL after turning track {t + 1}: MIXER {after} != the kit's {kl}")
        moved = [u for u in range(16) if before and after and before[u] != after[u]]
        if moved != [t]:
            fails.append(f"LEVEL turned on track {t + 1}: the tracks whose LEVEL moved {moved}")
    rep["levels"] = lv_steps
    print(f"  LEVEL: tracks 1, 3 before {lv0[:3] if lv0 else None}, after the encoder {lv_steps[-1][:3] if lv_steps[-1] else None}",
          flush=True)
    select(0)

    # -- PATTERNS ------------------------------------------------------------------------------------------------
    def truth():
        ram, stock = 0, 0
        for n in range(128):
            pn_ = PAT_ARRAY + PAT_SIZE * n
            tr = c.read(pn_, 16 * STRIDE)
            if any(tr[STRIDE * t + 0x498] == 0 and any(tr[STRIDE * t + 2 * s + 1] & 1 for s in range(128))
                   for t in range(16)):
                ram |= 1 << n
            if c.call(PAT_EMPTY, pn_)[0] & 0xFF == 0:
                stock |= 1 << n
        return ram, stock

    def ask_all():
        got, cost = 0, []
        for b in range(8):
            st, d = rx(51, bytes([b]), cost=True)
            cost.append(count["n"])
            if st != 0 or len(d) != 4 or d[0] != b:
                fails.append(f"PATTERNS bank {b}: status {st}, {d.hex()}")
                continue
            got |= (d[2] << 8 | d[3]) << (16 * b)
        return got, cost

    def check_map(label):
        ram, stock = truth()
        got, cost = ask_all()
        if got != stock or got != ram:
            fails.append(f"PATTERNS {label}: ours {got:032x}, stock's test {stock:032x}, RAM {ram:032x}")
        held = [n for n in range(128) if got >> n & 1]
        print(f"  PATTERNS {label}: {len(held)} hold trigs {held[:8]}...; instructions a bank {cost}", flush=True)
        return held, cost

    nonzero_mode = [(n, t) for n in range(128) for t in range(16)
                    if c.read(PAT_ARRAY + PAT_SIZE * n + STRIDE * t + 0x498, 1)[0]]
    rep["mode_tracks"] = nonzero_mode[:20]
    held0, cost0 = check_map("as loaded")
    # change the map: trigs removed from a held pattern, placed in two that hold none (not the playing one)
    now = c.long(pat + 0x1DE6A)
    gone = next(n for n in held0 if n != now)
    empty = [n for n in range(128) if n not in held0 and n != now]
    for t in range(16):
        base = PAT_ARRAY + PAT_SIZE * gone + STRIDE * t
        fl = bytearray(c.read(base, 256))
        for s in range(128):
            fl[2 * s + 1] &= 0xFE
        c.poke(base, bytes(fl))
    for n, t, s in ((empty[0], 5, 9), (empty[-1], 15, 127)):
        f = PAT_ARRAY + PAT_SIZE * n + STRIDE * t + 2 * s
        c.poke(f, bytes([c.read(f, 1)[0], c.read(f + 1, 1)[0] | 1]))
    held1, cost1 = check_map(f"after removing {gone}'s trigs, placing one in {empty[0]} and {empty[-1]}")
    if gone in held1 or empty[0] not in held1 or empty[-1] not in held1:
        fails.append(f"PATTERNS: the changed patterns {gone}, {empty[0]}, {empty[-1]} not as made: {held1}")
    st, d = rx(51, bytes([255]))
    if st != 0 or d[0] != (now & 127) // 16 or d[1] != now:
        fails.append(f"PATTERNS 255: status {st}, {d.hex()} (playing {now})")
    st, _ = rx(51, bytes([8]))
    if st != 2:
        fails.append(f"PATTERNS bank 8: status {st}, not 2")
    rep["patterns"] = {"held": held0, "held_after": held1, "cost": cost0 + cost1, "changed": [gone, empty[0], empty[-1]]}

    # -- SONG ----------------------------------------------------------------------------------------------------
    song_check(c, rx, fails, rep, key)
    rx(52, bytes([2, 0]), cost=True)                    # a reply of 10 rows: its instructions
    rep["song_cost"] = count["n"]
    print(f"  instructions: SCALE a page {rep.get('scale_cost')}, SONG 10 rows {rep['song_cost']}", flush=True)

    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl4: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
