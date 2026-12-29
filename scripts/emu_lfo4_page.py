"""LFO 4 as the MOD key's 4th page, its switch on AMP 2/2 and its DEST (csrc/matrix/l4mod.c, env2_page.c, dest_pop.c;
docs/design/modulation/matrix.md "LFO 4"; the User, 2026-12-08) on the ColdFire emulator, through the panel.

    emu_lfo4_page.py --build BUILD.syx --snapshot ui800M-v014.snap [--json OUT] [--scenario NAME,NAME,..]

(2.2.0) FOLLOW, the envelope followers' page (csrc/follow/page.c), is the MOD key's last page on every sound track: MOD
(4/4), or 5/5 with LFO 4 (then LFO 4's is MOD 4/5); the page vector is ours on every sound track (4 or 5 entries).
pages     track 1 with its ENV2 record OFF (byte 6 = 2, LFO 4's bytes): [MOD] steps MOD (1/5) .. (5/5) and wraps, the title and
          the dots (one more than a track without LFO 4) are stock's own; the page vector is ours (5 entries), four on a track
          without LFO 4; UP and DOWN stop at the ends.
page      MOD (4/5): the eight knobs drawn are LFO1's records SPD MULT FADE DEST / WAVE SPH MODE DEP (75 76 77 78 / 79 81 82 83)
          in stock's LFO page places, each with a value or an icon; WAVE = RND: F is SLEW (80); A turns byte 0 only (SPD), H byte
          7, G the MODE byte; the sound's own parameters (LFO3's among them) do not move; a knob's push is taken.
trackswitch  on MOD (4/5) a switch to a track without LFO 4: MOD (1/4), page 0, the four-entry vector; a count change with
          the page kept (1/4 -> 1/5, 2/4 -> 2/5); and back.
stockpages  a track without LFO 4: MOD's pages 1..3 draw the same glass, and the view's words are the same, after a visit
          to LFO 4's page and back (nothing of ours is left on them).
ampoff    AMP 2/2 of an OFF track is ENV2's page: only E is drawn, as the word OFF (lit pixels in its value place), the other
          places empty, their turns ignored (the record unchanged); E turned down: RESET, the page list three again.
switch    ENV2's page (byte 6 = 1): E up one detent is OFF (byte 6 = 2), the other bytes kept, the page list four; E (WAVE) of
          MOD (4/5)'s list (its first entry ENV2, reached with UP once the list is open) is RESET again (byte 6 = 1), the
          page list three, LFO 1's page.
lockoff   a trig held on ENV2's page: E up never makes OFF (a lock of 0..1, the record's byte 1); a RSET lock on an OFF track
          never unmakes OFF; on MOD (4/5) a trig held and A turned makes the lock, the byte stays.
dest      on MOD (4/5) D opens the DEST popup for source 4 (the record's routes), on knob D (3); YES adds a route from source 4.
saveload  track 1's sound with an OFF record and a source-4 route: stock's sound SAVE, then LOAD into track 3: the record's 8
          bytes and the route back on track 3, the frame's ENV2 word of a voice on track 3 is LFO 4's.
view      the MOD view's address is the same after the other page keys' pages, and the MIDI view is never written.
popup     MOD (4/5): E (WAVE) and G (MODE) open the list popup (the grid); the opening turn moves nothing, the next ones
          move LFO 4's byte (3, 5) up the list; LFO1's records of the sound never move.
follow    (2.2.0) FOLLOW: MOD (4/4) on a track without LFO 4, 5/5 with it (LFO 4's still 4/5); its eight places drawn;
          A turns FOL1's SRC a choice a detent, B its ATK, F FOL2's ATK, the sound's own parameters untouched; SRC at CUST, A
          pushed and let go opens the CUST picker (NO closes it); NO on FOLLOW is MOD (3/4), LFO3's page.
cost      wr_screen's instructions on MOD page 3 (stock's LFO page), page 4 (ours over LFO3's) and AMP 2/2 (reported).
Last line PASS or FAIL.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_destpop as DP                                            # noqa: E402 -- its rig (track 1 WaveTone, helpers)
import emu_matrix as MX                                             # noqa: E402
import emu_modulation as MO                                         # noqa: E402
import emu_pagedots as PD                                           # noqa: E402 -- the dots' and the star's reader
from emulib.panel import DOWN, ENCODER_PUSH, NO, UP, YES          # noqa: E402

FAILS = MX.FAILS
check = MX.check
AMP = (0, 3)
LFO4_IDS = {0: 75, 1: 76, 2: 77, 3: 78, 4: 79, 5: 81, 6: 82, 7: 83}   # place -> LFO1's record (stock's LFO page)
SP_EO = 0x80001010                                           # env_out in SRAM (emu_lfo4.py)
MIN_INK = 8                                                  # lit pixels a knob's value/icon area holds at least
OFF_REC = bytes([90, 5, 64, 2, 30, 1, 2, 127 - 100])     # SPD MULT FADE WAVE SPH MODE, OFF, 127 - DEP


def env_field(r):
    buf = r.m.alloc(16)
    n = MO.guest(r.m, r.sym["wish_get"], r.snd, MX.ENV_TAG, buf, 8) & 0xFFFFFFFF
    return bytes(r.m.read(buf, 8)) if n == 8 else None


def put_env(r, val):
    buf = r.m.alloc(16)
    r.m.write(buf, val)
    r.m.flush()
    return MO.guest(r.m, r.sym["wish_put"], r.snd, MX.ENV_TAG, buf, len(val)) & 0xFFFFFFFF


def drawn(r, settle=30_000_000):
    """redraw (frames on) and the cells drawn -> {place: record id}; the last cell of a place is the one that stays (stock's
    page first, ours over it)"""
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A7
    m, sym, cells = r.m, r.sym, []

    def on_cell(uc, ad, sz, us):
        sp = uc.reg_read(UC_M68K_REG_A7)
        _cv, x0, y0, rid = struct.unpack(">4I", bytes(uc.mem_read(sp + 4, 16)))
        cells.append((x0, y0, rid))
    h = m.uc.hook_add(UC_HOOK_CODE, on_cell, begin=sym["mv_cell"], end=sym["mv_cell"])
    m.write(sym["smp_overlay_dirty"], b"\x00\x00\x00\x01")    # a redraw even when nothing changed since the last
    m.flush()
    r.quiet()
    r.panel.settle(settle)
    m.uc.hook_del(h)
    out = {}
    for x, y, rid in cells:
        if 24 - 13 <= x < 24 + 26 * 4 - 13 and y < 64:                # the eight places only (not another cell's)
            out[(x - 24 + 13) // 26 + (4 if y < 13 else 0)] = rid
    return out


def turn(r, k, delta, times):
    """knob K: TIMES records of DELTA counts, each settled apart"""
    for _ in range(times):
        r.m.pc = r.panel.panelin.encoder(r.m.m, r.panel.profile, k, delta)
        r.panel.settle(4_000_000)
    r.panel.settle(10_000_000)


def value_ink(r):
    """lit pixels of each of the eight knobs' value/icon areas (above the label of its place) on the last frame
    -> {place: count}; stock's LFO page draws a value text or an icon there for every knob"""
    frames = r.panel.capture.frames
    lit = frozenset(r.panel.panel.lit(bytes(frames[-1]))) if frames else frozenset()
    out = {}
    for place in range(8):
        col, top = place & 3, place < 4
        x0, (y0, y1) = 21 + 26 * col, (12, 30) if top else (38, 56)
        out[place] = sum(1 for x, y in lit if x0 <= x < x0 + 24 and y0 <= y <= y1)
    return out


def title(r):
    p = MO.guest(r.m, r.sym["ins_title_now"]) & 0xFFFFFFFF
    return bytes(r.m.read(p, 24)).split(b"\0")[0].decode("ascii", "replace") if p else None


MODK, TRKK = (0, 5), (1, 7)                                  # [MOD] (code 6), [TRK] (code 16)
FXK, SYNK, FLTRK, TRIGK = (0, 4), (0, 1), (0, 2), (0, 0)
MOD_VT = 0x40205ACC                                          # stock's MOD view (the LFO pages)


def go(r, key, n=1):
    for _ in range(n):
        r.panel.tap(key)
        r.panel.settle(30_000_000)


def page_of(r):
    """the title's (n, m) of "MOD (n/m)", else None"""
    t = title(r) or ""
    mt = re.fullmatch(r"MOD \((\d)/(\d)\)", t)
    return (int(mt.group(1)), int(mt.group(2))) if mt else None


def go_mod(r, n):
    """[MOD] tapped until the page is n (from another page the first tap is page 1)"""
    for _ in range(6):
        go(r, MODK)
        pg = page_of(r)
        if pg and pg[0] == n:
            return pg
    return page_of(r)


def mod_views(r):
    from unicorn import UcError
    """every object of the MOD view's class: {address: its page vector (begin, end, cap), entries, page, raw words}"""
    pat = struct.pack(">I", MOD_VT)
    out = {}
    for base in range(0x40400000, 0x48000000, 0x100000):
        try:
            blob = bytes(r.m.read(base, 0x100000))
        except UcError:                                      # an unmapped page
            continue
        at = blob.find(pat)
        while at >= 0:
            if at % 4 == 0:
                v = base + at
                b, e, c = struct.unpack(">3I", bytes(r.m.read(v + 0x7C, 12)))
                ents = list(struct.unpack(f">{(e - b) // 4}I", bytes(r.m.read(b, e - b)))) if 0 < e - b <= 64 else []
                out[v] = {"vec": (b, e, c), "ents": ents, "page": r.m.long(v + 0x90), "raw": bytes(r.m.read(v, 0x1C0))}
            at = blob.find(pat, at + 1)
    return out


def sound_view(r, views=None):
    vs = views or mod_views(r)
    for v, d in vs.items():
        if d["ents"][:1] == [4]:
            return v, d
    return None, None


def track(r, t):
    """[TRK] + [TRIG t+1]: the UI's track"""
    r.panel.hold(TRKK)
    r.panel.tap(divmod(24 + t, 8))
    r.panel.let_go(TRKK)
    r.panel.settle(30_000_000)
    return r.m.read(MO.UI_TRACK, 1)[0] & 15


def dots(r):
    """the page dots' column: how many dots (with the overview's star) the last frame shows"""
    frames = r.panel.capture.frames
    lit = frozenset(r.panel.panel.lit(bytes(frames[-1]))) if frames else frozenset()
    ys = sorted(y for x, y in lit if x == 126 and 14 <= y <= 56)
    n, prev = 0, -9
    for y in ys:
        n += y - prev > 1
        prev = y
    return n


def glass_below_title(r):
    drawn(r)
    frames = r.panel.capture.frames
    return frozenset((x, y) for x, y in r.panel.panel.lit(bytes(frames[-1])) if y >= 12) if frames else frozenset()


def amp2(r, val):
    """the record VAL on track 1, [AMP] twice: AMP 2/2"""
    put_env(r, val)
    go(r, AMP, 2)
    check(f"AMP 2/2 up (record {val.hex()})", MO.guest(r.m, r.sym["env2_visible"]) & 0xFF == 1)


def mod4(r, val=OFF_REC):
    """the record VAL (LFO 4 on), MOD (4/5) up: LFO 4's page"""
    put_env(r, val)
    r.panel.settle(20_000_000)
    pg = go_mod(r, 4)
    check(f"MOD (4/5) up (record {val.hex()})", pg == (4, 5), f"{pg}")
    return pg


def scenario_pages(a, report, sym):
    r = DP.rig(a, sym, "pages", lfo=-1)
    go(r, MODK)
    v0, d0 = sound_view(r)
    check("pages: a track without LFO 4: MOD (1/4), our list {4, 5, 6, 6} (FOLLOW last)", page_of(r) == (1, 4) and d0
          and d0["ents"] == [4, 5, 6, 6], f"{page_of(r)} {d0 and d0['ents']}")
    go(r, AMP)                                               # (stock's header is made when a page key is tapped: the
    put_env(r, OFF_REC)                                      # record is written while another page is up)
    r.panel.settle(30_000_000)
    seen = []
    for _ in range(6):
        go(r, MODK)
        seen.append(page_of(r))
    check("pages: LFO 4 on: [MOD] steps 1/5 .. 5/5 and wraps, the title stock's own",
          seen == [(1, 5), (2, 5), (3, 5), (4, 5), (5, 5), (1, 5)], f"{seen}")
    v, d = sound_view(r)
    check("pages: the page list is ours, five entries, the same view object", v == v0 and d and d["ents"] == [4, 5, 6, 6, 6]
          and d["vec"][1] - d["vec"][0] == 20 and d["vec"][2] == d["vec"][1], f"{v and hex(v)} {d}")
    check("pages: the view's class word and the rest of its words are untouched (only +0x7c..+0x84 and +0x90 differ)",
          d is not None and d0 is not None and all(d["raw"][o:o + 4] == d0["raw"][o:o + 4] for o in range(0, 0x1C0, 4)
                                                   if not (0x7C <= o <= 0x84 or o == 0x90)), "")
    for _ in range(6):
        r.panel.tap(DOWN)
        r.panel.settle(20_000_000)
    at_end = page_of(r)
    drawn(r)
    r.panel.screen("lfo4_dots")
    frames = r.panel.capture.frames
    lit = set(r.panel.panel.lit(bytes(frames[-1]))) if frames else set()
    dd, stray = PD.dots(lit)
    rows, st = [y for y, _ in dd], PD.star_at(lit)
    check("pages: MOD (5/5) (FOLLOW) shows five dots, the 5th lit, and the overview's star 7 rows below the last (dots.c)",
          not stray and len(dd) == 5 and [k for k, (_, f) in enumerate(dd) if f] == [4] and st is not None
          and st == rows[-1] + 7, f"dots {dd}, star at {st}, stray {stray[:6]}")
    for _ in range(6):
        r.panel.tap(UP)
        r.panel.settle(20_000_000)
    at_top = page_of(r)
    check("pages: DOWN stops at 5/5 and UP at 1/5", at_end == (5, 5) and at_top == (1, 5), f"{at_end} {at_top}")
    report["pages"] = {"titles": seen, "ents": d and d["ents"]}


def scenario_page(a, report, sym):
    r = DP.rig(a, sym, "page", lfo=-1)
    mod4(r)
    ids = drawn(r)
    r.panel.screen("lfo4_page")
    ink = value_ink(r)
    t = title(r)
    check("page: MOD (4/5) draws LFO1's records in stock's LFO places (A SPD .. H DEP)", ids == LFO4_IDS, f"{ids}")
    check("page: every knob of the page shows a value or an icon (lit pixels above its label), not only the labels",
          all(n >= MIN_INK for n in ink.values()), f"lit pixels per place {ink}")
    check("page: its title is stock's MOD (4/5)", t == "MOD (4/5)", f"{t!r}")
    put_env(r, OFF_REC[:3] + bytes([6]) + OFF_REC[4:])     # WAVE RND
    ids_rnd = drawn(r)
    r.panel.screen("lfo4_rnd")
    check("page: WAVE RND: F is SLEW (80), as stock's LFO page", ids_rnd.get(5) == 80, f"{ids_rnd}")
    put_env(r, OFF_REC)
    drawn(r)
    params = bytes(r.m.read(r.snd + 20, 0x100))
    turn(r, 0, 4, 6)
    f1 = env_field(r)
    check("page: A turns SPD (byte 0) only", f1 is not None and f1[0] != OFF_REC[0] and f1[1:] == OFF_REC[1:],
          f"{OFF_REC.hex()} -> {f1.hex() if f1 else None}")
    ink_turned = value_ink(r)
    check("page: and after a knob turn", all(n >= MIN_INK for n in ink_turned.values()),
          f"lit pixels per place {ink_turned}")
    turn(r, 7, -4, 6)
    f2 = env_field(r)
    check("page: H turns DEP (byte 7 up = the knob down) only", f2 is not None and f1 is not None and f2[7] > f1[7]
          and f2[:7] == f1[:7], f"{f1.hex() if f1 else None} -> {f2.hex() if f2 else None}")
    turn(r, 6, 4, 12)
    f3 = env_field(r)
    check("page: G turns MODE (byte 5) inside stock's MODE range (0..4)", f3 is not None and f2 is not None
          and 1 < f3[5] <= 4 and f3[:5] == f2[:5] and f3[6:] == f2[6:], f"{f2.hex() if f2 else None} -> "
          f"{f3.hex() if f3 else None}")
    r.panel.tap(ENCODER_PUSH[0])                             # a push on A: the stock page under (LFO3's) must not act
    r.panel.settle(20_000_000)
    check("page: the sound's own parameters (LFO3's SPD among them) did not move, the knobs and a push were taken",
          bytes(r.m.read(r.snd + 20, 0x100)) == params and page_of(r) == (4, 5), f"{page_of(r)}")
    report["page"] = {"ink": ink, "ink_turned": ink_turned, "ids": ids, "rnd": ids_rnd, "title": t, "turned": [x.hex() if x else None for x in (f1, f2, f3)]}


def pop_up(r) -> bool:
    """the list popup drawn in the last draw (popup.c wpop_shown)"""
    drawn(r)
    fn = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    return MO.guest(r.m, fn["wpop_shown"]) & 0xFFFFFFFF != 0


def scenario_popup(a, report, sym):
    """(2026-12-10, the User: the two-column list everywhere there is a list of items) WAVE (E) and MODE (G) of MOD (4/5)
    open the list popup in MACHINE SEL's grid as LFO 1..3's do; the opening turn moves nothing, the next ones move LFO
    4's byte through the list (WAVE byte 3, MODE byte 5), never LFO1's records of the sound"""
    r = DP.rig(a, sym, "popup", lfo=-1)
    mod4(r)
    drawn(r)
    params = bytes(r.m.read(r.snd + 20, 0x100))
    out = {}
    for k, byte, name in ((4, 3, "WAVE"), (6, 5, "MODE")):
        f0 = env_field(r)
        turn(r, k, 4, 1)
        up, f1 = pop_up(r), env_field(r)
        r.panel.screen(f"lfo4_{name.lower()}_list")
        check(f"popup: {name} ({'EG'[k == 6]}) on MOD (4/5) opens the list popup; the opening turn moves nothing",
              up and f1 == f0, f"popup {up}, {f0.hex() if f0 else None} -> {f1.hex() if f1 else None}")
        turn(r, k, 4, 8)
        f2 = env_field(r)
        moved = f2 is not None and f1 is not None and f2[byte] > f1[byte]
        check(f"popup: further turns move LFO 4's {name} (byte {byte}) up the list, no other byte",
              moved and f2[:byte] == f1[:byte] and f2[byte + 1:] == f1[byte + 1:] and pop_up(r),
              f"{f1.hex() if f1 else None} -> {f2.hex() if f2 else None}")
        out[name] = [x.hex() if x else None for x in (f0, f1, f2)]
    check("popup: the sound's own parameters (LFO1's WAVE and MODE among them) did not move",
          bytes(r.m.read(r.snd + 20, 0x100)) == params and page_of(r) == (4, 5), f"{page_of(r)}")
    report["popup"] = out


def scenario_trackswitch(a, report, sym):
    """stock writes the header only when a page key is tapped (and after a track switch it shows the sound's name until
    one is): the title is read after a [MOD] tap, the list, the page and the dots at once"""
    r = DP.rig(a, sym, "trackswitch", lfo=-1)
    go(r, MODK)
    v0, d0 = sound_view(r)
    b0 = d0["vec"]
    put_env(r, OFF_REC)
    r.panel.settle(30_000_000)
    go(r, MODK)                                              # page 2 (index 1)
    v, d = sound_view(r)
    check("trackswitch: LFO 4 switched on under MOD (1/4): the list is five long, the page kept (index 1), then (2/5)",
          d["ents"] == [4, 5, 6, 6, 6] and page_of(r) == (2, 5), f"{d['ents']} {page_of(r)}")
    put_env(r, bytes(OFF_REC[:6]) + bytes([1]) + OFF_REC[7:])
    r.panel.settle(30_000_000)
    v, d = sound_view(r)
    check("trackswitch: LFO 4 switched off under page 2: the four-entry list back, the page kept (index 1)",
          d["ents"] == [4, 5, 6, 6] and d["page"] == 1 and d["vec"] == b0, f"{d['ents']} {d['page']}")
    go(r, MODK)
    check("trackswitch: and the next [MOD] is MOD (3/4)", page_of(r) == (3, 4), f"{page_of(r)}")
    put_env(r, OFF_REC)
    r.panel.settle(30_000_000)
    go_mod(r, 4)
    c4 = dots(r)
    check("trackswitch: on MOD (4/5)", page_of(r) == (4, 5), f"{page_of(r)}")
    t = track(r, 1)
    v, d = sound_view(r)
    check("trackswitch: 4/5 on a track without LFO 4: page 0, the four-entry list", t == 1 and d and d["page"] == 0
          and d["vec"] == b0 and d["ents"] == [4, 5, 6, 6], f"track {t} {d and (d['page'], d['ents'])}")
    c3 = dots(r)
    check("trackswitch: the dots follow the count (one fewer than on 4/5)", c3 + 1 == c4, f"{c3} dots on 1/4, {c4} on 4/5")
    go(r, MODK)
    check("trackswitch: [MOD] there is MOD (2/4)", page_of(r) == (2, 4), f"{page_of(r)}")
    t = track(r, 0)
    v, d = sound_view(r)
    check("trackswitch: back to the LFO 4 track: five long, the page kept (index 1)", t == 0
          and d["ents"] == [4, 5, 6, 6, 6] and d["page"] == 1, f"{t} {d['ents']} {d['page']}")
    go(r, MODK)
    check("trackswitch: and [MOD] is MOD (3/5)", page_of(r) == (3, 5), f"{page_of(r)}")
    report["trackswitch"] = {"dots": [c3, c4]}


def scenario_stockpages(a, report, sym):
    r = DP.rig(a, sym, "stockpages", lfo=-1)
    track(r, 1)

    def pages_on_b():
        out = {}
        for n in (1, 2, 3):
            pg = go_mod(r, n)
            out[n] = (pg, glass_below_title(r))
        return out
    before = pages_on_b()
    v, d_before = sound_view(r)
    put_env(r, OFF_REC)                                      # track 1 (index 0): LFO 4 on
    track(r, 0)
    seen = []
    for _ in range(4):
        go(r, MODK)
        seen.append(page_of(r))
    track(r, 1)
    after = pages_on_b()
    v2, d_after = sound_view(r)
    check("stockpages: the visit saw 5 pages on the LFO 4 track", (4, 5) in seen, f"{seen}")
    check("stockpages: a track without LFO 4: pages 1..3 draw the same glass below the title as before the visit",
          all(before[n][0] == after[n][0] and before[n][1] == after[n][1] for n in (1, 2, 3)),
          f"{[(n, before[n][0], after[n][0], len(before[n][1] ^ after[n][1])) for n in (1, 2, 3)]}")
    check("stockpages: the view's words are as before the visit (vector pointers, entries, every other word)",
          d_before and d_after and d_before["vec"] == d_after["vec"] and d_before["ents"] == d_after["ents"]
          and all(d_before["raw"][o:o + 4] == d_after["raw"][o:o + 4] for o in range(0, 0x1C0, 4) if o != 0x90), "")


def scenario_ampoff(a, report, sym):
    r = DP.rig(a, sym, "ampoff", lfo=-1)
    amp2(r, OFF_REC)
    ids = drawn(r)
    r.panel.screen("ampoff")
    ink = value_ink(r)
    check("ampoff: AMP 2/2 of an OFF track draws E only (RSET, record 74), the other places empty", set(ids) == {4}
          and ids.get(4) == 74, f"{ids}")
    check("ampoff: E shows the word OFF (lit pixels in its value place)", ink[4] >= MIN_INK, f"{ink}")
    for k in (0, 1, 2, 3, 5, 6, 7):
        turn(r, k, 4, 3)
    check("ampoff: the other knobs are ignored (the record unchanged)", env_field(r) == OFF_REC, f"{env_field(r)}")
    turn(r, 4, -1, 1)
    f = env_field(r)
    check("ampoff: E turned down: RESET (byte 6 = 1), ENV2's page whole again", f is not None and f[6] == 1
          and f[:6] == OFF_REC[:6], f"{f.hex() if f else None}")
    ids1 = drawn(r)
    check("ampoff: ENV2's own knobs are drawn again", len(ids1) >= 6, f"{ids1}")
    turn(r, 4, 4, 1)
    f = env_field(r)
    check("ampoff: E up: OFF again, the bytes kept", f == OFF_REC, f"{f.hex() if f else None}")
    go(r, MODK)                                              # [MOD] leaves AMP
    pg = go_mod(r, 4)
    check("ampoff: and MOD (4/5) is there", pg == (4, 5), f"{pg}")


def scenario_switch(a, report, sym):
    r = DP.rig(a, sym, "switch", lfo=-1)
    env = bytes([20, 0, 40, 100, 30, 1, 1, 0])               # ADSR, RSET on: ENV2's page
    amp2(r, env)
    ids0 = drawn(r)
    r.panel.screen("env2_adsr")
    ink_adsr = value_ink(r)
    put_env(r, bytes([20, 0, 40, 100, 30, 0, 1, 0]))         # AHD
    drawn(r)
    r.panel.screen("env2_ahd")
    ink_ahd = value_ink(r)
    put_env(r, env)
    drawn(r)
    check("switch: ENV2's own page shows G (DEST) and H (DEP): value or icon pixels above their labels, ADSR and AHD",
          all(i[p] >= MIN_INK for i in (ink_adsr, ink_ahd) for p in (6, 7)),
          f"lit pixels per place ADSR {ink_adsr}, AHD {ink_ahd}")
    turn(r, 4, 4, 1)                                         # E up one detent
    f1 = env_field(r)
    ids1 = drawn(r)
    r.panel.screen("switch_off")
    check("switch: E up one detent from RSET on is OFF (byte 6 = 2), every other byte kept",
          f1 is not None and f1[6] == 2 and f1[:6] == env[:6] and f1[7] == env[7], f"{env.hex()} -> "
          f"{f1.hex() if f1 else None}")
    check("switch: AMP 2/2 stays ENV2's page (E only), the page list gets a 4th", ids1 != LFO4_IDS and ids0 != ids1
          and set(ids1) == {4}, f"before {ids0}, after {ids1}")
    pg = go_mod(r, 4)
    ids2 = drawn(r)
    check("switch: MOD (4/5) is LFO 4's page", pg == (4, 5) and ids2 == LFO4_IDS, f"{pg} {ids2}")
    walk = []                                                # (2026-12-10) WAVE is a list: ENV2 its first entry
    for _ in range(24):                                      # UP an entry at a time to ENV2, until it switches (an UP
        if not pop_up(r):                                    # past it would move LFO1's WAVE); E's opening turn opens
            turn(r, 4, -1, 1)                                # the list (and moves nothing) whenever it is not up
        r.panel.tap(UP)
        r.panel.settle(20_000_000)
        fx = env_field(r)
        walk.append((fx[3] if fx else None, page_of(r)))
        if fx is None or fx[6] != 2:
            break
    print("   switch: WAVE and page after each UP", walk, flush=True)
    f2 = env_field(r)
    pg2 = page_of(r)
    v, d = sound_view(r)
    r.panel.screen("switch_back")
    check("switch: E (WAVE) down below the first wave is RESET (byte 6 = 1), the bytes but WAVE kept",
          f2 is not None and f2[6] == 1 and f2[:3] == env[:3] and f2[4:6] == env[4:6] and f2[7] == env[7],
          f"{f2.hex() if f2 else None}")
    check("switch: and LFO 4's page is gone: MOD (1/4), page 0, four entries", pg2 == (1, 4) and d and d["page"] == 0
          and d["ents"] == [4, 5, 6, 6], f"{pg2} {d and (d['page'], d['ents'])}")
    report["switch"] = {"off": f1.hex() if f1 else None, "back": f2.hex() if f2 else None}


def scenario_lockoff(a, report, sym):
    """a trig held on ENV2's page: E up never makes OFF (OFF is not lockable); on MOD (4/5) a lock is made, the byte stays"""
    r = DP.rig(a, sym, "lockoff", lfo=-1)
    key = lambda code: divmod(code - 1, 8)                                            # noqa: E731
    r.panel.tap(key(19))                                     # RECORD: grid recording
    r.panel.settle(10_000_000)
    r.panel.tap(key(25))                                     # a trig on step 1
    r.panel.settle(10_000_000)
    env = bytes([20, 0, 40, 100, 30, 1, 1, 0])
    amp2(r, env)
    r.panel.hold(key(25), 5_000_000)
    r.panel.settle(10_000_000)
    turn(r, 4, 4, 6)
    held = MO.guest(r.m, sym["sl_e2_held"], 5) & 0xFFFFFFFF   # RSET's lock kind (5)
    r.panel.let_go(key(25))
    r.panel.settle(10_000_000)
    f = env_field(r)
    check("lockoff: a trig held, E up: the record stays RSET on (no OFF), the lock at most 1",
          f == env and (held == 0xFFFF or held <= 1), f"record {f.hex() if f else None}, lock {held:#x}")
    mod4(r)
    r.panel.hold(key(25), 5_000_000)
    r.panel.settle(10_000_000)
    turn(r, 0, 4, 1)                                         # a first turn: stock marks the trig held only then (the
    rec1 = env_field(r)                                      # record may move by that one turn, as on stock's LFO pages)
    turn(r, 0, 4, 6)                                         # SPD (kind 0) with a trig held
    held0 = MO.guest(r.m, sym["sl_e2_held"], 0) & 0xFFFFFFFF
    r.panel.let_go(key(25))
    r.panel.settle(10_000_000)
    check("lockoff: MOD (4/5), a trig held, A turned: SPD's lock is made, the record's byte stays after the first turn",
          held0 not in (0x10000, 0xFFFF) and env_field(r) == rec1, f"lock {held0:#x}, record {env_field(r)} after {rec1}")
    r.panel.hold(key(25), 5_000_000)
    r.panel.settle(10_000_000)
    turn(r, 7, 4, 1)                                         # a first turn: stock marks the trig held (+616) only then
    MO.guest(r.m, sym["sl_e2_set"], 5, 1)
    r.panel.settle(10_000_000)
    held2 = MO.guest(r.m, sym["sl_e2_held"], 5) & 0xFFFFFFFF
    ids = drawn(r)
    r.panel.let_go(key(25))
    r.panel.settle(10_000_000)
    check("lockoff: an OFF track with a RSET lock on the held trig: MOD (4/5) stays LFO 4's (a lock never unmakes OFF)",
          held2 == 1 and ids == LFO4_IDS and page_of(r) == (4, 5), f"lock {held2:#x}, page {ids} {page_of(r)}")
    report["lockoff"] = {"lock": held, "lock_a": held0, "lock_off": held2, "ids_off": ids}


def scenario_dest(a, report, sym):
    r = DP.rig(a, sym, "dest", lfo=-1)
    r.put([])
    mod4(r)
    drawn(r)
    r.panel.tap(ENCODER_PUSH[3])                             # D pushed
    r.panel.settle(20_000_000)
    st = r.state()
    check("dest: D on MOD (4/5) opens the DEST popup on source 4 (not LFO3's)", st.up == 1 and st.lfo == 4,
          f"up {st.up} source {st.lfo}")
    if st.up != 1:
        return
    r.panel.screen("lfo4_dest")
    rows = r.rows()
    n0 = len(r.routes())
    r.panel.tap(YES)
    rs = r.routes()
    check("dest: YES adds a route from source 4 of the record (LFO 4's DEST)", len(rs) == n0 + 1
          and any(x[0] == 4 and 25 <= x[1] <= 100 for x in rs), f"{rs}")
    r.panel.tap(ENCODER_PUSH[3])                             # closed, kept
    r.panel.settle(20_000_000)
    report["dest"] = {"routes": rs, "rows": len(rows)}


def scenario_saveload(a, report, sym):
    m = MX.setup(a.build, a.snapshot)
    call = m.call
    slot = 30                                                # a sound parameter's slot (25..100)
    rec = bytes([100, 20, 90, 0, 30, 0, 2, 127 - 100])     # OFF, a fast FREE triangle (emu_lfo4.py's speed): it moves
    MX.put_field(m, sym, 0, MX.ENV_TAG, rec)
    MX.put_routes(m, sym, 0, [(4, slot, 0x6000)])
    call(sym["mx_poll"])
    st = m.alloc(512)
    call(MX.SAVER, st, MX.sound(m, 0))
    call(MX.LOADER, MX.sound(m, 2), st)
    m.flush()
    call(sym["mx_poll"])
    buf = m.alloc(128)
    n = MO.guest(m, sym["wish_get"], MX.sound(m, 2), MX.ENV_TAG, buf, 8) & 0xFFFFFFFF
    env = bytes(m.read(buf, 8)) if n == 8 else None
    n = MO.guest(m, sym["wish_get"], MX.sound(m, 2), MX.TAG, buf, 128) & 0xFFFFFFFF
    rs = [tuple(struct.unpack(">BBH", m.read(buf + i, 4))) for i in range(0, n, 4)] if n < 128 else []
    check("saveload: the OFF record back on the loaded track, byte for byte", env == rec,
          f"{env.hex() if env else None}")
    check("saveload: its source-4 route (LFO 4's DEST) back", (4, slot, 0x6000) in rs, f"{rs}")
    for v in range(16):                                      # every voice on track 3
        m.write(MX.VSOUND + 4 * v, struct.pack(">I", MX.sound(m, 2)))
    m.flush()
    rate = m.long(MO.RATE)
    o1, o2 = m.alloc(256), m.alloc(256)
    seen = set()
    for f in range(40):
        m.call(MO.SMOOTHER, MO.SRC)
        m.call(sym["mod_eval"], MO.OUT, rate, 0xFFFF, 0xFFFF if f == 0 else 0, o1, o2, 0)
        seen.add(struct.unpack(">i", bytes(m.read(SP_EO + 4, 4)))[0])   # voice 1's ENV2 word
    check("saveload: the loaded track's ENV2 word is LFO 4's (it moves with no note held)", len(seen) > 5,
          f"{len(seen)} values over 40 frames")
    report["saveload"] = {"env": env.hex() if env else None, "routes": rs, "distinct": len(seen)}


def scenario_view(a, report, sym):
    r = DP.rig(a, sym, "view", lfo=-1)
    go(r, MODK)
    vs1 = mod_views(r)
    other = {v: d["raw"] for v, d in vs1.items() if d["ents"][:1] != [4]}
    for k in (FXK, SYNK, FLTRK, AMP, TRIGK):
        go(r, k)
    put_env(r, OFF_REC)
    go_mod(r, 4)
    for k in (FXK, AMP, SYNK):
        go(r, k)
    go_mod(r, 2)
    vs2 = mod_views(r)
    v1, v2 = sound_view(r, vs1)[0], sound_view(r, vs2)[0]
    check("view: the sound tracks' MOD view is at the same address after the other page keys' pages, LFO 4 on",
          v1 is not None and v1 == v2 and set(vs1) == set(vs2), f"{v1 and hex(v1)} -> {v2 and hex(v2)}; every object of its class "
          f"{[hex(v) for v in vs1]} -> {[hex(v) for v in vs2]}")
    check("view: the MIDI tracks' view (its two ids) is never written", all(vs2[v]["raw"] == raw for v, raw in other.items()
                                                                           ) and other, f"{[hex(v) for v in other]}")
    report["view"] = {"before": [hex(v) for v in vs1], "after": [hex(v) for v in vs2]}


FOL_TAG, FOL_FIELD = 0x001D, 15                             # csrc/follow/fol.h (dnfw.follow TAG, FIELD)


def fol_field(r):
    buf = r.m.alloc(32)
    n = MO.guest(r.m, r.sym["wish_get"], r.snd, FOL_TAG, buf, FOL_FIELD) & 0xFFFFFFFF
    return bytes(r.m.read(buf, FOL_FIELD)) if n == FOL_FIELD else None


def put_fol(r, val):
    buf = r.m.alloc(32)
    r.m.write(buf, val)
    r.m.flush()
    return MO.guest(r.m, r.sym["wish_put"], r.snd, FOL_TAG, buf, len(val)) & 0xFFFFFFFF


def fpg_up(r):
    return MO.guest(r.m, r.sym["fpg_visible"]) & 0xFF


def scenario_follow(a, report, sym):
    """(2.2.0) FOLLOW, the followers' page: the MOD key's last page; its knobs write the sound's FOL field"""
    r = DP.rig(a, sym, "follow", lfo=-1)
    pg = go_mod(r, 4)
    check("follow: a track without LFO 4: MOD (4/4) is FOLLOW", pg == (4, 4) and fpg_up(r) == 1, f"{pg} {fpg_up(r)}")
    n0 = r.m.long(sym["fpg_draws"])
    drawn(r)
    r.panel.screen("follow_page")
    ink = value_ink(r)
    check("follow: FOLLOW is drawn, every place with its value (SRC's word, a dial)",
          r.m.long(sym["fpg_draws"]) > n0 and all(n >= MIN_INK for n in ink.values()), f"lit pixels per place {ink}")
    params = bytes(r.m.read(r.snd + 20, 0x100))
    turn(r, 0, 1, 3)
    f1 = fol_field(r)
    check("follow: A turns FOL1's SRC a choice a detent (OFF -> T3), the field version 1",
          f1 is not None and f1[0] == 1 and f1[1] == 3 and f1[2:] == bytes(FOL_FIELD - 2), f"{f1.hex() if f1 else None}")
    turn(r, 1, 4, 6)
    turn(r, 5, 4, 6)
    f2 = fol_field(r)
    check("follow: B turns FOL1's ATK, F FOL2's ATK, nothing else", f2 is not None and f1 is not None and f2[2] > 0
          and f2[9] > 0 and f2[:2] == f1[:2] and f2[3:9] == f1[3:9] and f2[10:] == f1[10:],
          f"{f1.hex() if f1 else None} -> {f2.hex() if f2 else None}")
    check("follow: the sound's own parameters (LFO3's under the page among them) do not move",
          bytes(r.m.read(r.snd + 20, 0x100)) == params, "")
    put_fol(r, bytes([1, 19, 0, 0, 0, 0x0F, 0, 0]) + bytes(7))  # FOL1 CUST, T1..T4
    r.panel.settle(20_000_000)
    r.panel.tap(ENCODER_PUSH[0])
    r.panel.settle(20_000_000)
    up = MO.guest(r.m, sym["ssp_visible"]) & 0xFF
    r.panel.screen("follow_cust")
    check("follow: SRC at CUST, A pushed and let go: the CUST picker is up", up == 1, f"{up}")
    r.panel.tap(NO)
    r.panel.settle(20_000_000)
    check("follow: NO closes the picker, FOLLOW again", MO.guest(r.m, sym["ssp_visible"]) & 0xFF == 0 and fpg_up(r) == 1,
          f"{fpg_up(r)}")
    r.panel.tap(NO)
    r.panel.settle(20_000_000)
    pg = page_of(r)
    check("follow: NO on FOLLOW: MOD (3/4), LFO3's page", pg == (3, 4) and fpg_up(r) == 0, f"{pg} {fpg_up(r)}")
    put_env(r, OFF_REC)
    r.panel.settle(20_000_000)
    pg5 = go_mod(r, 5)
    up5 = fpg_up(r)
    pg4 = go_mod(r, 4)
    ids = drawn(r)
    check("follow: with LFO 4: MOD (5/5) is FOLLOW, MOD (4/5) LFO 4's page", pg5 == (5, 5) and up5 == 1 and pg4 == (4, 5)
          and fpg_up(r) == 0 and ids == LFO4_IDS, f"{pg5} {up5} {pg4} {ids}")
    report["follow"] = {"field": f2.hex() if f2 else None, "ink": ink}


def scenario_cost(a, report, sym):
    r = DP.rig(a, sym, "cost", lfo=-1)
    scr = MO.Counter(r.m, sym["wr_screen"])
    put_env(r, OFF_REC)
    r.panel.settle(20_000_000)
    out = {}
    for n in (3, 4):
        go_mod(r, n)
        scr.runs.clear()
        drawn(r)
        drawn(r)
        out[f"mod{n}"] = scr.runs[-1] if scr.runs else None
    go(r, AMP, 2)
    scr.runs.clear()
    drawn(r)
    out["amp2"] = scr.runs[-1] if scr.runs else None
    check("cost: wr_screen's instructions measured on MOD 3/5 (stock's LFO page), MOD 4/5 (ours over LFO3's) and AMP 2/2",
          all(out.values()), f"{out}")
    print("COST wr_screen instructions:", out, flush=True)
    report["cost"] = out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--scenario",
                   default="pages,page,popup,trackswitch,stockpages,ampoff,switch,lockoff,dest,saveload,view,follow,cost")
    p.add_argument("--json", default=None)
    p.add_argument("--frames", type=int, default=240)
    a = p.parse_args()
    sym = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    report: dict = {}
    run = {"pages": scenario_pages, "page": scenario_page, "popup": scenario_popup, "trackswitch": scenario_trackswitch,
           "stockpages": scenario_stockpages, "ampoff": scenario_ampoff, "switch": scenario_switch,
           "lockoff": scenario_lockoff, "dest": scenario_dest, "saveload": scenario_saveload, "view": scenario_view,
           "follow": scenario_follow, "cost": scenario_cost}
    for name in a.scenario.split(","):
        print(f"== {name}", flush=True)
        try:
            run[name](a, report, sym)
        except Exception as e:                          # noqa: BLE001 -- a scenario that broke is a failure
            import traceback
            traceback.print_exc()
            check(f"{name}: ran to its end", False, repr(e)[:300])
    report["fails"] = FAILS
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1, default=str))
    print("PASS" if not FAILS else f"FAIL: {len(FAILS)} checks: " + "; ".join(FAILS)[:600], flush=True)
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
