"""2.0 load on use: the ColdFire's half on the emulator (scripts/emu_waverider_menu.py's link16 `lou` scenario; the gate's
`link16` step). csrc/sampler/lou.c plans the DSP's L2 pool from the tracks' machine types, the insert slots and the FX
swaps, sends wr_ld one request page at a time (link.c, at LOU_REQ_OFF) and reads wr_ld's page 1 (lou_in). The DSP is
played by Python: each request page the link writes is checked as wr_ld checks it (dnfw.waverider.lou.unpack) and held
to lou.plan (the reference) from the same state; the answer goes back as wr_ld's page 1. The units are lamps.c's table,
put in by hand (lamps.c itself: the `lamps` scenario): TRX-SD's unit (machine type 58), RECT's and FLNG's (insert
genies) and POOLFILL, FILT's unit grown to 9,464 B (the DN2 round's test-only lamp: it fits the pool's block A alone,
never beside TRX-SD, RECT and FLNG).

  serve     nothing is asked before wr_ld's page says ST 5
  pick      track 1 on type 58: one request, LOAD of TRX-SD's unit at the pool's first place
  kit       a kit LOAD that switches genies (track 1 to type 5, track 2's insert slot 1 to RECT, track 3's FX swap A to
            FLNG, in one change): one request, the UNLOAD first, then RECT's and FLNG's LOADs, as lou.plan
  full      track 1 back on type 58 and FILT on track 5's insert: TRX-SD's LOAD, POOLFILL refused by the plan (no op
            for it), POOL FULL said once in our message box (lc_msg_local, from the UI pass lou_poll), not over a
            dialog, not again while it stays refused
  unload    track 2's insert back to OFF: an UNLOAD of RECT
  passing   (2026-12-19) a machine only passed over, as LIVE SELECT puts each row MACHINE SEL's cursor rests on on the track:
            one with room is LOADed and, the cursor gone on, UNLOADed by the next plan, its room free again; one without is
            refused, said, and once the track has left it nothing asks for it, nothing is refused and its box is taken down
  locks     (csrc/sampler/locks.c) a step of the next pattern has a sound lock to a pool sound on type 58, no track is on it:
            TRX-SD is LIVE while that pattern is only armed, stays at the change with nothing asked for, goes when the
            lock is erased (stock's change notice counted), and comes at a change nobody knew of before
  evict     a playing genie is never evicted: the DSP refuses an UNLOAD (W_INUSE, its slot still LIVE): the slot is kept,
            not asked again for KEEP periods, then asked again; the DSP's LIVE is what the pool holds
  silent    finding D (2026-12-14): track 1 leaves TRX-SD while a voice still sounds it, FILT waiting on track 5: the
            UNLOAD asked again after KEEP, 2 KEEP, ... (up to KEEP_MAX) alone, FILT's room not asked for beside it,
            POOL FULL not said again; the voice silent: the slot freed, FILT placed; track 1 back on TRX-SD: its LOAD
  parts     (2.0 stage 2) a genie of two units (type 57: part 0, then part 1, as MACHINEDRUM's events and render): one
            request, part 0's LOAD before part 1's; the DSP (as ldserve x_key) refuses a later part with no part of its
            genie LIVE; off: part 1's UNLOAD alone, part 0's in the next request; part 1 too big for the pool: neither
            asked for, both refused (lou_full), POOL FULL once
  wrap      (s_keep) the clock past 2^31 (the DN2 up 16.6 days): a genie no one wants is still unloaded (a slot never
            refused before was kept forever there: s_keep was never set but for a refused UNLOAD)
  resend    a request with no answer is sent again after RESEND periods, the same seq
  slots     (2026-12-29) every lamp slot held (31 small genies): the 32nd is asked for in no request, refused for want of a
            slot (lou_full, lou_noslot: the LAMPS page's NO SLOT), POOL FULL said once; a slot freed, it LOADs; a track
            switched with every slot held: the UNLOAD, then the LOAD at its answer, nothing said
"""

from __future__ import annotations

import os
import struct

KIT_PTR, STRIDE, TYPE_AT = 0x800052A0, 1163, 0xDE
GENIE_TYPE = 58
EVERY = 8                                    # csrc/sampler/lou.c LOU_EVERY: periods between plans
PARTS_TYPE = 57                              # (parts) a two-unit genie's type in this scenario only (no machine on it)
PART_WORDS = (100, 120)                      # its parts' code words
FILLER_TYPES = (2, 3, 4, 5)                  # (geometry) insert types whose units fill the blocks before the largest (TAPE..)
FILLER_TRACK = 15                            # their insert slots: on the tracks up to track 16's (fill_track)


def fill_track(j: int, n: int) -> int:
    """filler J of N's track: the first filler on the lowest of the N tracks, so lou.c (which plans in track order)
    places it first and first-fit puts each filler in its own block (stage 4 family 4: block C the largest gave two
    fillers, and the second, planned first from track 16, took block A)"""
    return FILLER_TRACK - (n - 1) + j


def geometry(blocks: list[tuple[int, int]]) -> tuple[int, list[int]]:
    """the pool as this build lays it out -> (L, fillers): POOLFILL takes the whole of the largest block L (the first of
    them), so it fits nowhere else and only while L is empty; each block before L gets a filler unit of its own size,
    LIVE before anything else (first-fit fills them in order), so TRX-SD, RECT and FLNG land in L. Blocks after L must be
    smaller than L (else POOLFILL would fit there)"""
    sizes = [hi - lo for lo, hi in blocks]
    big = max(sizes)
    at = sizes.index(big)
    assert all(z < big for z in sizes[at + 1:]), f"a block after the largest is as large: {sizes}"
    assert at <= len(FILLER_TYPES)
    return at, sizes[:at]


def passing_checks(checks, out, set_type, set_ins, set_fxs, run_periods, long, put, sizes, dsp, lou, D, ty, ends: list[int]) -> None:

    def until(done, most: int = 200) -> tuple[int, list]:
        """periods run until DONE() -> (how many, the requests made)"""
        reqs: list = []
        for n in range(most):
            if done():
                return n, reqs
            reqs += run_periods(1)
        return most, reqs

    def live(unit: int) -> bool:
        return any(x.unit == unit for x in dsp["slots"].values())
    before = {s: (x.unit, x.place) for s, x in dsp["slots"].items()}
    set_type(0, ty)
    n_in, _ = until(lambda: live(0))
    set_type(0, 5)
    n_out, reqs = until(lambda: not live(0))
    checks["passing: a machine with room is LIVE, and out again by the first plan after the track leaves it"] = (
        n_in < 200 and n_out <= 2 * EVERY and [[o.kind for o in r] for r in reqs] == [[lou.UNLOAD]]
        and {s: (x.unit, x.place) for s, x in dsp["slots"].items()} == before)
    set_fxs(2, 0, 0)                            # (FLNG out of the largest block, which POOLFILL then fills)
    run_periods(40)
    set_ins(4, 0, D.FILT)
    run_periods(40)
    filled = live(3)
    put("smp_lamps_ucode", sizes[3])            # (TRX-SD's unit 0 grown to POOLFILL's size: the free blocks are smaller)
    set_type(0, ty)
    notes = long("lou_notes")
    n_said, _ = until(lambda: long("lou_notes") > notes)
    full = long("lou_full")
    ends.clear()
    set_type(0, 5)
    n_gone, reqs = until(lambda: bool(ends))
    reqs += run_periods(40)
    out["passing"] = {"periods": {"in": n_in, "out": n_out, "said": n_said, "box down": n_gone}, "ends": len(ends), "filled": filled,
                      "full": full}
    checks["passing: a machine with no room is refused and said; the track off it: its box down by the next plan"] = (
        filled and n_said < 200 and full == 1 and 0 < n_gone <= 2 * EVERY and len(ends) == 1)
    checks["passing: ... and nothing asks for it, nothing is refused, nothing more is said"] = (
        reqs == [] and long("lou_full") == 0 and not live(0) and long("lou_notes") == notes + 1)
    put("smp_lamps_ucode", sizes[0])
    set_ins(4, 0, 0)
    run_periods(40)
    set_fxs(2, 0, D.FLNG)                       # (as `unload` left it, for `evict`)
    run_periods(40)


SEQ_PATTERN, SEQ_NEXT, SEQ_ARMED = 0x42C5B9A0, 0x42C5B9A4, 0x42C5BAAC       # (csrc/livectl/seq.c)
PAT0, PAT_BYTES, TRACK_BYTES, LOCKS_AT = 0x4121998C, 122478, 1701, 1024       # (locks.c) a pattern, a track in it, its locks
POOL0 = 0x4240DBCB                                                           # the project's sound pool, STRIDE bytes a sound


def blank_locks(m, pat: int) -> None:
    for t in range(16):
        m.write(pat + TRACK_BYTES * t, bytes(256))
        m.write(pat + TRACK_BYTES * t + LOCKS_AT, b"\xff" * 128)


def set_lock(m, pat: int, t: int, step: int, sound: int) -> None:
    """step STEP of track T: a trig that plays pool sound SOUND (0xFF: no lock)"""
    m.write(pat + TRACK_BYTES * t + 2 * step, b"\x80\x01")
    m.write(pat + TRACK_BYTES * t + LOCKS_AT + step, bytes([sound]))


def locks_checks(checks, out, m, syms, run_periods, dsp, lou, ty: int) -> None:
    a, b = PAT0 + 3 * PAT_BYTES, PAT0 + 4 * PAT_BYTES
    seq = {w: bytes(m.read(w, 4)) for w in (SEQ_PATTERN, SEQ_NEXT, SEQ_ARMED)}
    kept = {p: bytes(m.read(p, TRACK_BYTES * 16)) for p in (a, b)}
    sound = POOL0 + STRIDE * 9 + TYPE_AT
    was = bytes(m.read(sound, 1))

    def word(at: int, v: int) -> None:
        m.write(at, struct.pack(">I", v))

    def live() -> bool:
        return any(x.unit == 0 for x in dsp["slots"].values())

    def until(state: bool) -> tuple[int, list]:
        reqs: list = []
        for n in range(400):
            if live() == state:
                return n, reqs
            reqs += run_periods(1)
        return 400, reqs
    for p in (a, b):
        blank_locks(m, p)
    m.write(sound, bytes([ty]))
    set_lock(m, b, 15, 127, 9)
    word(SEQ_ARMED, 0)
    word(SEQ_PATTERN, a)
    run_periods(200)
    checks["locks: a pattern with no lock to it: TRX-SD is not asked for"] = not live()
    word(SEQ_NEXT, b)
    word(SEQ_ARMED, 1)
    n_armed, reqs = until(True)
    checks["locks: the next pattern's lock: TRX-SD LIVE while that pattern is only armed"] = (
        n_armed < 100 and [[o.kind for o in r] for r in reqs] == [[lou.LOAD]])
    word(SEQ_PATTERN, b)
    word(SEQ_ARMED, 0)
    reqs = run_periods(200)
    checks["locks: at the change nothing is asked for, TRX-SD stays"] = reqs == [] and live()
    edits = struct.unpack(">I", bytes(m.read(syms["lc_edits"], 4)))[0]
    m.write(b + TRACK_BYTES * 15 + LOCKS_AT + 127, b"\xff")
    word(syms["lc_edits"], edits + 1)
    n_erased, _ = until(False)
    checks["locks: the lock erased: TRX-SD goes"] = n_erased < 200
    word(SEQ_PATTERN, a)
    run_periods(200)
    set_lock(m, b, 0, 0, 9)
    word(SEQ_PATTERN, b)                        # (a change nobody knew of: the song's, a direct jump)
    n_sudden, _ = until(True)
    checks["locks: a change nobody knew of: TRX-SD LIVE within 100 periods"] = n_sudden < 100
    out["locks"] = {"periods": {"armed": n_armed, "erased": n_erased, "sudden": n_sudden}}
    for p, v in kept.items():
        m.write(p, v)
    for w, v in seq.items():
        m.write(w, v)
    m.write(sound, was)
    word(syms["lc_edits"], edits + 2)
    run_periods(200)


def locks_cost(m, call, period, uc) -> None:
    """(a measurement, scripts/emu_cpucut.py) the UI pass while every poll is a slice of a look: a pattern with no lock, and one
    with every step locked. 32 periods a look: its instructions are 32 x per_pass, less 32 x the `lou` figure"""
    import emu_cpucut
    two = [PAT0 + 3 * PAT_BYTES, PAT0 + 4 * PAT_BYTES]
    seq = bytes(m.read(SEQ_PATTERN, 4))
    kept = {p: bytes(m.read(p, TRACK_BYTES * 16)) for p in two}
    n = [0]

    def turn() -> None:
        period()
        n[0] += 1
        m.write(SEQ_PATTERN, struct.pack(">I", two[n[0] // 32 & 1]))
    for name, sound in (("look, no lock", 0xFF), ("look, every step locked", 9)):
        for p in two:
            blank_locks(m, p)
            for t in range(16 if sound != 0xFF else 0):
                for s in range(128):
                    set_lock(m, p, t, s, sound)
        emu_cpucut.measure({"call": call, "period": turn, "uc": uc}, name, "lou_poll", 0, passes=320)
    for p, v in kept.items():
        m.write(p, v)
    m.write(SEQ_PATTERN, seq)


def run(cx: dict) -> dict:
    from dnfw.inserts import design as D
    from dnfw.md import voice as V
    from dnfw.waverider import loader as LD
    from dnfw.waverider import lou
    m, call, long, period, pool, syms, SM = (cx[k] for k in ("machine", "call", "long", "period", "pool", "syms", "SM"))
    uc, buf = cx["uc"], cx["scratch"]
    out: dict = {"log": []}
    checks: dict[str, bool] = {}
    shown: list[str] = []

    def at_msg(uc_, address, size, user):
        sp = uc.reg_read(cx["K"].UC_M68K_REG_A7)
        p = struct.unpack(">I", bytes(uc.mem_read(sp + 4, 4)))[0]
        shown.append(bytes(uc.mem_read(p, 20)).split(b"\0")[0].decode("ascii", "replace"))
    hm = uc.hook_add(cx["UC_HOOK_CODE"], at_msg, begin=syms["lc_msg_local"], end=syms["lc_msg_local"])
    # (here, before anything has run: the emulator does not see a hook put on code it has translated already)
    ends: list[int] = []                        # the messages taken down (lc_msg_end), by number

    def at_end(uc_, address, size, user) -> None:
        sp = uc.reg_read(cx["K"].UC_M68K_REG_A7)
        ends.append(struct.unpack(">I", bytes(uc.mem_read(sp + 4, 4)))[0])
    he = uc.hook_add(cx["UC_HOOK_CODE"], at_end, begin=syms["lc_msg_end"], end=syms["lc_msg_end"])

    def put(name: str, v: int, k: int = 0) -> None:
        m.write(syms[name] + 4 * k, struct.pack(">I", v & 0xFFFFFFFF))

    kit = long_at(m, KIT_PTR)

    def set_type(t: int, y: int) -> None:
        m.write(kit + 52 + STRIDE * t + TYPE_AT, struct.pack(">b", y))

    def set_ins(t: int, j: int, y: int) -> None:
        m.write(syms["ins_sel"] + 2 * t + j, bytes([y]))

    def set_fxs(t: int, k: int, y: int) -> None:
        m.write(syms["fxs_pick"] + 3 * t + k, bytes([y]))

    # power-on: the tables sent, READY checked (no lamp on this +Drive: lamps.c's table is put in below)
    pool.clear()
    m.write(syms["smp_booted"], bytes(4))
    for _ in range(6000):
        period()
        call("smp_boot")
        if long("smp_tables") == 2:
            break
    saved_types = [struct.unpack(">b", bytes(m.read(kit + 52 + STRIDE * t + TYPE_AT, 1)))[0] for t in range(16)]
    for t in range(16):                         # every track on a stock type, no insert, no swap
        set_type(t, 5)
        for j in range(2):
            set_ins(t, j, 0)
        for k in range(3):
            set_fxs(t, k, 0)
    blocks = lou.blocks()
    big, fill = geometry(blocks)
    units = [lou.genie_word(lou.MACH_ID + GENIE_TYPE), lou.INS_KEY + D.RECT, lou.INS_KEY + D.FLNG,
             lou.INS_KEY + D.FILT, lou.genie_word(lou.MACH_ID + PARTS_TYPE, 0), lou.genie_word(lou.MACH_ID + PARTS_TYPE, 1),
             *(lou.INS_KEY + FILLER_TYPES[j] for j in range(len(fill)))]
    poolfill = (blocks[big][1] - blocks[big][0]) // 4        # (POOLFILL: FILT's unit grown to the largest block)
    code = [509, 111, 125, poolfill, *PART_WORDS, *(z // 4 for z in fill)]
    fillers = list(range(6, 6 + len(fill)))
    out["geometry"] = {"blocks": [[hex(a), hex(b)] for a, b in blocks], "largest": big, "fillers": fill}
    genies = {4: (4, 5), 5: (4, 5)}
    for k, (g, n) in enumerate(zip(units, code)):
        put("smp_lamps_umach", g, k)
        put("smp_lamps_ucode", n, k)
    # (plugins.md 10.9) these units have no areas: lamps.c writes a unit's area words only when it takes the unit, so a
    # scenario run before this one in the same machine (lamps: AREAS) leaves its own there for these unit numbers
    m.write(syms["smp_lamps_uarea"], bytes(4 * lou.AREA_MAX * len(units)))
    m.write(syms["smp_lamps_ukey"], bytes(2 * lou.AREA_MAX * len(units)))
    # (2026-12-19) ... nor genie records and descriptions: `lamps` ends with a lamp in part in (its NO ROOM box; a name in POOL
    # FULL's, which says none here: these units are of no lamp)
    put("smp_lamps_ngen", 0)
    put("smp_lamps_ndesc", 0)
    put("smp_lamps_ndesc3", 0)
    put("smp_lamps_units", len(units))
    spans = {k: lou.span(n) for k, n in enumerate(code)}

    dsp = {"live": 0, "slots": {}, "done": 0, "refuse_unload": set(), "silent": False, "seen": [], "early": 0}

    def page(pg: int, words: list[int]) -> None:
        seq = LD.OUT_TAG | pg << 8 | LD.ST_DONE              # (ST 5: serving)
        u = [seq] + [h for w in words for h in (w & 0xFFFF, w >> 16)]
        m.write(buf, struct.pack(f">{len(u)}H", *u))
        call("lou_in", buf)

    def serve() -> list | None:
        """the Python wr_ld: a new request page at REQ_OFF -> its ops (and the answer sent), or None"""
        base = lou.REQ_OFF // 4
        words = [pool.get(base + k, 0) for k in range(4 + 2 * lou.OPS_MAX)]
        got = lou.unpack(words[:4 + 2 * min(words[2], lou.OPS_MAX)])
        if got is None or got[0] == dsp["done"] or dsp["silent"]:
            return None
        seq, ops = got
        refused = 0
        for j, o in enumerate(ops):
            if o.kind == lou.UNLOAD:
                if o.slot in dsp["refuse_unload"]:
                    refused |= 1 << min(j, 31)
                    continue
                dsp["slots"].pop(o.slot, None)
            elif any(o.place < x.place + x.span and o.place + spans[o.unit] > x.place for x in dsp["slots"].values()):
                refused |= 1 << min(j, 31)              # (W_OVER: the place overlaps a slot, as wr_ld refuses it)
            elif lou.part_of(units[o.unit]) and not any(lou.key_of(units[x.unit]) == lou.key_of(units[o.unit])
                                                        for x in dsp["slots"].values()):
                refused |= 1 << min(j, 31)              # (W_GENIE: a later part, no part of its genie LIVE: x_key)
                dsp["early"] += 1
            else:
                dsp["slots"][o.slot] = lou.Slot(o.unit, o.place, spans[o.unit])
        dsp["done"] = seq
        live = sum(1 << s for s in dsp["slots"])
        page(1, [seq, seq, 0, (lou.W_INUSE << 8) if refused else 0, 0, live, refused])
        dsp["seen"].append((seq, ops))
        return ops

    def run_periods(n: int, dialog: int = 0) -> list:
        reqs = []
        for _ in range(n):
            period()
            r = serve()
            if r is not None:
                reqs.append(r)
            call("lou_poll", dialog)
        return reqs

    def want_plan(wanted: list[int], keep: frozenset[int] = frozenset(), retry: frozenset[int] = frozenset()) -> lou.Plan:
        return lou.plan([*fillers, *wanted], dict(dsp["slots"]), spans, blocks, keep, retry, genies)

    # serve: nothing before ST 5
    set_type(0, GENIE_TYPE)
    pre = run_periods(40)
    checks["nothing is asked before wr_ld serves (ST 5)"] = pre == [] and long("lou_reqs") == 0
    page(0, [0] * 7)                            # ST 5 (page 0's words: the harness's are not read)
    set_type(0, 5)
    for j, f in enumerate(fillers):             # (geometry) the blocks before the largest filled, each by its own unit
        set_ins(fill_track(j, len(fillers)), 1, FILLER_TYPES[j])
    run_periods(40)
    checks["geometry: every block before the largest filled by its filler, LIVE"] = all(
        any(x.unit == f and x.place == blocks[j][0] for x in dsp["slots"].values()) for j, f in enumerate(fillers))
    if os.environ.get("CPUCUT_OUT") and not cx.get("isr"):    # (2026-12-17) a measurement only: scripts/emu_cpucut.py
        import emu_cpucut                       # (here: it needs unicorn; the fillers LIVE, nothing changing)
        emu_cpucut.measure({"call": call, "period": period, "uc": uc}, "lou", "lou_poll", 0, passes=1500)
        locks_cost(m, call, period, uc)
        run_periods(400)
    set_type(0, GENIE_TYPE)
    if cx.get("isr"):                           # the `louisr` scenario: the audio interrupt's cost only
        set_type(0, 5)                          # (from no genie wanted: track 1 off TRX-SD, as `serve` left it)
        isr_checks(cx, checks, out, put, set_type, set_ins, set_fxs, run_periods, serve, call, long, len(units), D,
                   dsp, len(fillers))
        uc.hook_del(hm)
        uc.hook_del(he)
        for t, y in enumerate(saved_types):
            set_type(t, y)
        for t in range(16):
            for j in range(2):
                set_ins(t, j, 0)
            for k in range(3):
                set_fxs(t, k, 0)
        for j in range(len(fillers)):
            set_ins(fill_track(j, len(fillers)), 1, 0)
        put("smp_lamps_units", 0)
        out["checks"] = checks
        out["ok"] = all(checks.values())
        return out

    # pick
    expect = want_plan([0]).ops
    reqs = run_periods(40)
    checks["pick: track 1 on type 58: one request, TRX-SD's LOAD as lou.plan places it"] = (
        reqs == [expect] and expect == [lou.Op(lou.LOAD, len(fillers), 0, blocks[big][0])])   # (the first slot no filler holds)
    out["log"].append({"pick": [str(o) for o in reqs[0]] if reqs else None})

    # kit: one change, switching genies
    set_type(0, 5)
    set_ins(1, 0, D.RECT)
    set_fxs(2, 0, D.FLNG)
    expect = want_plan([1, 2]).ops
    reqs = run_periods(40)
    checks["kit LOAD: one request, TRX-SD's UNLOAD first, then RECT's and FLNG's LOADs, as lou.plan"] = (
        reqs == [expect] and [o.kind for o in expect] == [lou.UNLOAD, lou.LOAD, lou.LOAD])
    out["log"].append({"kit": [str(o) for o in reqs[0]] if reqs else None})

    # full: TRX-SD wanted again, and POOLFILL (FILT) on track 5
    notes0, shown0 = long("lou_notes"), len(shown)
    set_type(0, GENIE_TYPE)
    set_ins(4, 0, D.FILT)
    pl = want_plan([0, 1, 2, 3])
    reqs = run_periods(40, dialog=1)            # (a stock dialog up: the plan made, nothing said under it)
    under = long("lou_notes") == notes0 and len(shown) == shown0
    reqs += run_periods(40)
    out["full_box"] = shown[shown0:]
    checks["full: TRX-SD's LOAD, POOLFILL refused by the plan (no op asks for it), lou_full says which"] = (
        pl.refused == [3] and reqs == [pl.ops] and [o.unit for o in pl.ops] == [0] and long("lou_full") == 1 << 3)
    checks["full: POOL FULL said once in our message box, not under a dialog"] = (
        under and long("lou_notes") == notes0 + 1 and shown[shown0:] == ["POOL FULL"])
    run_periods(60)
    checks["full: not said again while POOLFILL stays refused"] = long("lou_notes") == notes0 + 1
    set_ins(4, 0, 0)
    set_type(0, 5)
    run_periods(40)

    # unload on a track's change
    set_ins(1, 0, 0)
    expect = want_plan([2]).ops
    reqs = run_periods(40)
    checks["unload: track 2's insert OFF: RECT's UNLOAD"] = reqs == [expect] and [o.kind for o in expect] == [lou.UNLOAD]

    passing_checks(checks, out, set_type, set_ins, set_fxs, run_periods, long, put, code, dsp, lou, D, GENIE_TYPE, ends)

    locks_checks(checks, out, m, syms, run_periods, dsp, lou, GENIE_TYPE)

    # evict: the DSP refuses an UNLOAD (a voice still plays FLNG)
    flng_slot = next(s for s, x in dsp["slots"].items() if x.unit == 2)
    dsp["refuse_unload"].add(flng_slot)
    set_fxs(2, 0, 0)
    reqs = run_periods(20)
    soon = run_periods(int(75 * 0.5))
    later = run_periods(80)
    checks["evict: the UNLOAD refused, FLNG's slot held (LIVE), not asked again within KEEP, asked again after"] = (
        reqs and reqs[0] == [lou.Op(lou.UNLOAD, flng_slot, 2)] and long("lou_live") >> flng_slot & 1 == 1
        and soon == [] and any(r == [lou.Op(lou.UNLOAD, flng_slot, 2)] for r in later))
    dsp["refuse_unload"].clear()
    run_periods(lou.KEEP_MAX + 40)
    checks["evict: once the voice is gone the UNLOAD goes through"] = all(x.unit != 2 for x in dsp["slots"].values())

    silent_checks(checks, out, set_type, set_ins, run_periods, want_plan, long, dsp, lou, D, GENIE_TYPE, blocks[big][0])
    parts_checks(checks, out, set_type, run_periods, want_plan, long, put, dsp, lou, blocks)
    wrap_checks(checks, set_type, run_periods, long, put, dsp, lou)

    # resend: no answer
    dsp["silent"] = True
    set_ins(5, 1, D.RECT)
    seq0 = long("lou_seq")
    run_periods(40)
    first = [pool.get(lou.REQ_OFF // 4 + k, 0) for k in range(4)]
    for k in range(4):
        pool[lou.REQ_OFF // 4 + k] = 0
    run_periods(1500)
    again = [pool.get(lou.REQ_OFF // 4 + k, 0) for k in range(4)]
    checks["resend: a request with no answer goes again after RESEND periods, the same seq"] = (
        first[1] == seq0 + 1 and again == first)
    dsp["silent"] = False
    run_periods(40)
    checks["... and is answered then"] = long("lou_done") == seq0 + 1
    set_ins(5, 1, 0)
    for j in range(len(fillers)):
        set_ins(fill_track(j, len(fillers)), 1, 0)

    slots_checks(checks, out, put, set_type, set_ins, run_periods, long, dsp, lou, units, spans, shown)

    uc.hook_del(hm)
    uc.hook_del(he)
    for t, y in enumerate(saved_types):
        set_type(t, y)
    for j in range(len(fillers)):
        set_ins(fill_track(j, len(fillers)), 1, 0)
    put("smp_lamps_units", 0)
    out["checks"] = checks
    out["requests"] = long("lou_reqs")
    out["ok"] = all(checks.values())
    return out


# the audio interrupt's own cost of load on use, in emulator instructions (2026-12-15, the click: the plan in the interrupt
# took up to ~(measured, louisr's log) instructions every 8th period, over the USB fill's deadline; now it plans in the UI pass)
LOU_ISR_MAX = 300           # the most the interrupt may run for load on use in any period, over the same scene without it
ISR_PERIODS = 64            # periods measured each way (8 plans)


def isr_checks(cx, checks, out, put, set_type, set_ins, set_fxs, run_periods, serve, call, long, n_units, D, dsp,
               n_fill: int) -> None:
    """louisr: 0, 1, 2, 3 genies LIVE (RECT on track 2's insert, FLNG on track 3's swap A, TRX-SD on track 1), then FILT
    wanted too (refused by the plan: POOL FULL every plan) and a kit change in flight (requests sent): in each, the audio
    interrupt's instructions in every one of ISR_PERIODS periods with the lamps' units in (load on use planning) against
    the same periods with none (smp_lamps_units 0: load on use does nothing); the worst period's difference must stay under
    LOU_ISR_MAX in every case, and the plans must still be made (in the UI pass, lou_poll)"""
    pc = cx["period_count"]
    # (2026-12-23) the session's first SPI frame push (csrc/stocklink skl_fill's one-time lay, ~5,450 instructions) before
    # anything is measured: it had landed in an "on" window and was counted as load on use's
    from dnfw.mods import waverider as W        # noqa: PLC0415
    pushes = W.SPEC["layout"]["skl_pushes"]
    for k in range(4001):
        if struct.unpack(">I", bytes(cx["machine"].read(pushes, 4)))[0]:
            break
        if k == 4000:
            raise RuntimeError("louisr: no SPI frame push in 4,000 periods (skl_pushes 0)")
        run_periods(1)
    run_periods(8)

    def measure(n: int) -> tuple[list[int], list[int]]:
        isr, ui = [], []
        for _ in range(n):
            isr.append(pc())
            serve()
            ui.append(call("lou_poll", 0, count=True))
        return isr, ui

    steps = [("0 LIVE", lambda: None),
             ("1 LIVE (RECT)", lambda: set_ins(1, 0, D.RECT)),
             ("2 LIVE (RECT, FLNG)", lambda: set_fxs(2, 0, D.FLNG)),
             ("3 LIVE (RECT, FLNG, TRX-SD)", lambda: set_type(0, 58)),
             ("3 LIVE + FILT refused (POOL FULL)", lambda: set_ins(4, 0, D.FILT))]
    rows = []
    for name, change in steps:
        change()
        run_periods(80)
        live = bin(long("lou_live")).count("1") - n_fill    # (the geometry's fillers stay LIVE throughout)
        on, ui = measure(ISR_PERIODS)
        put("smp_lamps_units", 0)
        off, _ = measure(ISR_PERIODS)
        put("smp_lamps_units", n_units)
        rows.append({"case": name, "live": live, "isr_on_max": max(on), "isr_off_max": max(off),
                     "excess": max(on) - max(off), "worst_pair": max(a - b for a, b in zip(on, off)),
                     "ui_max": max(ui)})
    # a change in flight: requests made and sent while measured (every genie off, then all back on). (2026-12-23) "off" is
    # the same changes from the same start with smp_lamps_units 0, not a settled scene after them
    def in_flight(units: int) -> tuple[list[int], list[int], int, int]:
        set_ins(4, 0, D.FILT)                   # the start: the last case's scene, settled
        set_type(0, 58)
        set_ins(1, 0, D.RECT)
        set_fxs(2, 0, D.FLNG)
        run_periods(80)
        put("smp_lamps_units", units)
        reqs0 = long("lou_reqs")
        set_type(0, 5)
        set_ins(1, 0, 0)
        set_fxs(2, 0, 0)
        set_ins(4, 0, 0)
        on, ui = measure(ISR_PERIODS)
        set_ins(1, 0, D.RECT)
        set_fxs(2, 0, D.FLNG)
        set_type(0, 58)
        on2, ui2 = measure(ISR_PERIODS)
        live = bin(long("lou_live")).count("1") - n_fill
        made = long("lou_reqs") - reqs0
        put("smp_lamps_units", n_units)
        return on + on2, ui + ui2, made, live

    on, ui, made, live = in_flight(n_units)
    off, _, _, _ = in_flight(0)
    rows.append({"case": "changes in flight", "live": live, "isr_on_max": max(on), "isr_off_max": max(off),
                 "excess": max(on) - max(off), "worst_pair": max(a - b for a, b in zip(on, off)), "requests": made,
                 "ui_max": max(ui)})
    out["isr"] = rows
    for r in rows:
        checks[f"louisr {r['case']}: the interrupt's worst period with load on use <= {LOU_ISR_MAX} instructions over "
               f"the same scene without it (measured {r['excess']:+,})"] = r["excess"] <= LOU_ISR_MAX
        checks[f"louisr {r['case']}: no period with load on use runs more than {LOU_ISR_MAX} instructions over the same "
               f"period without it (measured {r['worst_pair']:+,})"] = r["worst_pair"] <= LOU_ISR_MAX
    checks["louisr: 0, 1, 2, 3 LIVE reached as set (the plans made and served)"] = (
        [r["live"] for r in rows[:4]] == [0, 1, 2, 3] and rows[4]["live"] == 3)
    checks["louisr: the changes in flight made their requests (planned in the UI pass)"] = made >= 2 and rows[5]["live"] == 3


def silent_checks(checks, out, set_type, set_ins, run_periods, want_plan, long, dsp, lou, D, genie_type, at) -> None:
    """finding D (the DN2 round of 2026-12-14; the User's "silent voices let go"): track 1 leaves TRX-SD while a voice still
    sounds it (the DSP refuses the UNLOAD, W_INUSE), FILT (POOLFILL) waiting on track 5. While refused: no LOAD of FILT asked
    beside the UNLOAD after the first, the UNLOAD asked again after KEEP, 2 KEEP, ... (not ~16 times a second), POOL FULL
    not said again. Once the voice is silent (the DSP lets go): TRX-SD's slot freed, then FILT placed by the next plan,
    nothing said. Then a note on TRX-SD again (track 1 back on type 58): its LOAD through the normal request"""
    set_type(0, genie_type)
    run_periods(40)
    s_trx = next((s for s, x in dsp["slots"].items() if x.unit == 0), None)
    notes0 = long("lou_notes")
    set_ins(4, 0, D.FILT)
    run_periods(40)
    checks["silent: TRX-SD LIVE on track 1, FILT refused by the plan, POOL FULL said once"] = (
        s_trx is not None and long("lou_full") == 1 << 3 and long("lou_notes") == notes0 + 1)
    dsp["refuse_unload"].add(s_trx)             # a voice still sounds TRX-SD
    set_type(0, 5)
    held = run_periods(lou.KEEP_MAX)
    again = [lou.Op(lou.UNLOAD, s_trx, 0)]
    expect = want_plan([3], retry=frozenset({s_trx})).ops
    out["log"].append({"silent held": [[str(o) for o in r] for r in held]})
    checks["silent: the first request UNLOADs TRX-SD (FILT's LOAD beside it refused with it: W_OVER)"] = (
        bool(held) and held[0][0] == again[0] and long("lou_live") >> s_trx & 1 == 1)
    checks["silent: every later request the UNLOAD alone, as lou.plan with the slot in RETRY (no LOAD of FILT)"] = (
        expect == again and len(held) > 1 and all(r == again for r in held[1:]))
    checks[f"silent: asked again after KEEP, 2 KEEP, ...: at most 5 requests in {lou.KEEP_MAX} periods (1 s; was ~18)"] = (
        2 <= len(held) <= 5)
    checks["silent: POOL FULL not said again while FILT waits"] = long("lou_notes") == notes0 + 1
    dsp["refuse_unload"].discard(s_trx)         # the voice's sound died away: it lets go
    freed = run_periods(lou.KEEP_MAX + 100)
    filt = next((x for x in dsp["slots"].values() if x.unit == 3), None)
    out["log"].append({"silent freed": [[str(o) for o in r] for r in freed]})
    checks["silent: once the voice is silent the UNLOAD goes through, then FILT's LOAD in a request of its own"] = (
        len(freed) == 2 and freed[0] == again and [o.kind for o in freed[1]] == [lou.LOAD] and freed[1][0].unit == 3
        and filt is not None and filt.place == at and all(x.unit != 0 for x in dsp["slots"].values()))
    checks["silent: FILT LIVE, refused no more, nothing said"] = (
        long("lou_full") == 0 and long("lou_notes") == notes0 + 1)
    set_ins(4, 0, 0)
    run_periods(40)
    expect = want_plan([0]).ops
    set_type(0, genie_type)
    back = run_periods(40)
    checks["silent: a note on TRX-SD again (track 1 on type 58): its LOAD through the normal request, LIVE"] = (
        back == [expect] and [o.kind for o in expect] == [lou.LOAD]
        and any(x.unit == 0 for x in dsp["slots"].values()))
    set_type(0, 5)
    run_periods(40)


SLOT_TYPES = tuple(range(32, 48))           # (slots) a machine genie of its own on each track
SLOT_INS = tuple(range(1, 17))              # ... and an insert genie (FUZZ..FILT) on each track's first slot
SLOT_WORDS = 64                             # each unit's code words: the pool's room never the matter


def slots_checks(checks, out, put, set_type, set_ins, run_periods, long, dsp, lou, units, spans, shown) -> None:
    """(2026-12-29, the DN2: 31 slots LIVE, TB-303 on T16 silent, wr_ld's REFUSED 0) 32 small genies, the pool empty first:
    16 machines on the tracks and 15 inserts hold every lamp slot; the 16th insert asks for none (no request), is refused
    for want of a slot (lou_full, lou_noslot) and POOL FULL is said once. The control: a machine off, its slot free, the
    insert LOADed. Then a track switched while every slot is held: its old genie's UNLOAD, then the new one's LOAD, and
    nothing said in between"""
    for t in range(16):
        set_type(t, 5)
        for j in range(2):
            set_ins(t, j, 0)
    run_periods(lou.KEEP_MAX + 80)
    empty = not dsp["slots"]
    table = [lou.genie_word(lou.MACH_ID + y) for y in SLOT_TYPES] + [lou.INS_KEY + y for y in SLOT_INS]
    units[:] = table
    spans.clear()
    spans.update({k: lou.span(SLOT_WORDS) for k in range(len(table))})
    for k, g in enumerate(table):
        put("smp_lamps_umach", g, k)
        put("smp_lamps_ucode", SLOT_WORDS, k)
    put("smp_lamps_units", len(table))
    for t in range(16):
        set_type(t, SLOT_TYPES[t])
        if t < 15:
            set_ins(t, 0, SLOT_INS[t])
    run_periods(200)
    held = len(dsp["slots"])
    last = len(table) - 1                       # (FILT, the 16th insert)
    notes0, shown0, reqs0 = long("lou_notes"), len(shown), long("lou_reqs")
    set_ins(15, 0, SLOT_INS[15])
    reqs = run_periods(80)
    bit = 1 << last                             # (unit 31: the first word of lou_full, lou_noslot)
    out["slots"] = {"held": held, "requests": [[str(o) for o in r] for r in reqs], "box": shown[shown0:],
                    "full": hex(long("lou_full")), "noslot": hex(long("lou_noslot"))}
    checks["slots: the pool emptied, then 16 machines and 15 inserts hold every lamp slot"] = (
        empty and held == lou.LAMP_SLOTS)
    checks["slots: the 32nd genie: no request, refused for want of a slot (lou_full, lou_noslot), POOL FULL said once"] = (
        reqs == [] and long("lou_reqs") == reqs0 and long("lou_full") & bit != 0
        and long("lou_noslot") & bit != 0 and long("lou_notes") == notes0 + 1 and shown[shown0:] == ["POOL FULL"]
        and long("lou_noslots") >= 1)
    set_type(0, 5)                              # the control: T1's machine off, its slot free
    reqs = run_periods(80)
    loads = [o for r in reqs for o in r if o.kind == lou.LOAD]
    checks["slots: a slot free: the 32nd genie LOADed, no longer refused"] = (
        [o.unit for o in loads] == [last] and any(x.unit == last for x in dsp["slots"].values())
        and long("lou_full") & bit == 0 and long("lou_noslot") & bit == 0)
    notes1, noslots1 = long("lou_notes"), long("lou_noslots")
    set_type(1, SLOT_TYPES[0])                  # every slot held again: T2 from its own genie to T1's old one
    reqs = run_periods(80)
    out["slots"]["switch"] = [[str(o) for o in r] for r in reqs]
    checks["slots: a track switched with every slot held: its UNLOAD, then the LOAD at the answer, nothing said"] = (
        [[o.kind for o in r] for r in reqs] == [[lou.UNLOAD], [lou.LOAD]] and reqs[1][0].unit == 0
        and long("lou_notes") == notes1 and long("lou_noslots") == noslots1 and len(dsp["slots"]) == lou.LAMP_SLOTS)
    for t in range(16):
        set_type(t, 5)
        for j in range(2):
            set_ins(t, j, 0)
    run_periods(lou.KEEP_MAX + 80)


def long_at(m, addr: int) -> int:
    return struct.unpack(">I", bytes(m.read(addr, 4)))[0]


def parts_checks(checks, out, set_type, run_periods, want_plan, long, put, dsp, lou,
                 blocks: list[tuple[int, int]]) -> None:
    """(2.0 stage 2) a genie of two units (4: part 0, 5: part 1, on PARTS_TYPE): placed whole, part 0 first; unloaded last
    part first, each in a request of its own; whole or not at all when a part does not fit. The part that does not fit is
    one word larger than the build's largest block (2.0: with the md lamp, perc2a's span freed and PERC smaller, block B
    is 132,352 B, so the fixed 128 KB of stage 2 fitted there)"""
    t = 6
    expect = want_plan([4, 5]).ops
    set_type(t, PARTS_TYPE)
    reqs = run_periods(40)
    checks["parts: one request, part 0's LOAD before part 1's, as lou.plan; both LIVE, none refused early"] = (
        reqs == [expect] and [(o.kind, o.unit) for o in expect] == [(lou.LOAD, 4), (lou.LOAD, 5)]
        and {x.unit for x in dsp["slots"].values()} >= {4, 5} and dsp["early"] == 0)
    out["log"].append({"parts": [str(o) for o in reqs[0]] if reqs else None})
    s4 = next(k for k, x in dsp["slots"].items() if x.unit == 4)
    s5 = next(k for k, x in dsp["slots"].items() if x.unit == 5)
    set_type(t, 5)
    reqs = run_periods(80)
    checks["parts: off: part 1's UNLOAD alone, then part 0's in a request of its own"] = (
        reqs == [[lou.Op(lou.UNLOAD, s5, 5)], [lou.Op(lou.UNLOAD, s4, 4)]])
    notes0 = long("lou_notes")
    too_big = max(hi - lo for lo, hi in blocks) // 4 + 1
    out["parts_too_big_words"] = too_big
    put("smp_lamps_ucode", too_big, 5)          # part 1 too big for any block of this build
    set_type(t, PARTS_TYPE)
    reqs = run_periods(40)
    checks["parts: part 1 does not fit: neither asked for, both refused (lou_full), POOL FULL once"] = (
        reqs == [] and long("lou_full") == (1 << 4 | 1 << 5) and long("lou_notes") == notes0 + 1
        and all(x.unit not in (4, 5) for x in dsp["slots"].values()))
    set_type(t, 5)
    put("smp_lamps_ucode", PART_WORDS[1], 5)
    run_periods(40)


def wrap_checks(checks, set_type, run_periods, long, put, dsp, lou) -> None:
    """(s_keep) the periods' clock just under 2^31 when a genie is loaded and past it when it is let go: its UNLOAD is
    asked for at once (lou.c compared the clock with s_keep, 0 for a slot never refused: the DN2 up 16.6 days kept every
    genie until a refusal)"""
    put("smp_periods", 0x7FFFFF00)
    set_type(0, GENIE_TYPE)
    run_periods(40)
    s_trx = next((k for k, x in dsp["slots"].items() if x.unit == 0), None)
    put("smp_periods", 0x80000100)
    set_type(0, 5)
    reqs = run_periods(40)
    checks["wrap: past 2^31 periods a genie no one wants is unloaded at once"] = (
        s_trx is not None and reqs == [[lou.Op(lou.UNLOAD, s_trx, 0)]]
        and all(x.unit != 0 for x in dsp["slots"].values()))
