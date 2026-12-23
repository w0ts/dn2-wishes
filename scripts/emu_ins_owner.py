"""2026-12-05: the inserts' working copy (record 128) comes back only with the project it was written for, in the
ColdFire emulator (csrc/inserts/store.c, W_OWN): the `insowner` scenario of `emu_waverider_menu.py`'s link16 step,
with the +Drive played by Python (as emu_ins_move.py: the OS's own LOAD and NEW run, ins_store_poll is called as the
UI loop calls it).

The DN2 (2026-12-05): TAPE on T2-T5 came back on a 16 FM TONE project that never had them. Stock's power-on restores
its working state (its own banks, not our records), which can be another project than the one record 128 was last
written for. Each record now names the project it was written for ('OWN' and ACTIVE_PROJECT's byte); at power-on
record 128 is loaded only when that is the project stock restored, else that project's own record (its SAVEd
inserts), else every slot OFF.

A power-on here is what stock leaves for our first UI pass: ACTIVE_PROJECT (0x405CE899) set to the project stock
restored, the inserts' RAM as a boot leaves it (every slot OFF), the hooks' LOAD / NEW counters at 0 (the OS loaded
nothing yet). Stock's own restore of its working state is not run (it reads its banks, which this harness does not
play): ACTIVE_PROJECT and the project's id (0x41219978) are its result; the id is drawn here, once for each LOAD and NEW. What it checks (each a key of the result's "facts"):

1. LOAD 5 (TAPE on T2-T5): the inserts are 5's, record 128 written once, its owner 5;
2. an edit by the knobs (no SAVE): record 128 written once after the two seconds, its owner 5;
3. today's case: a power-on where stock came back with project 3 (FM TONE, saved with no inserts): 3's inserts,
   not TAPE (record 128 refused: written for 5);
4. a power-on where stock came back with project 5: record 128, the unsaved edit, as before; 4b. the same when the slot byte is
   already the next project's (a recall or a LOAD cut within a second): the id decides;
5. a record 128 written before this build (no owner word: the unit's today) and stock back with 3: refused, 3's;
6. SAVE of 5 (stock's write of slot 5 then of the temp slot 128, through the real hook ins_pj_write_hook): records
   5 and 128 written, both owner 5; LOAD 3 then LOAD 5: the saved edit; a power-on with 5: the saved edit;
7. NEW (slot -1): every slot OFF, record 128 written once, owner -1; a power-on with -1: OFF (record 128); a power-on
   with 5: 5's saved record (a load counted each time: OFF is also the boot's own);
9. (2026-12-19, the DN2: FUZZ, TAPE and DIST on T1-T3 after START NEW) another firmware's unsaved project held
   (mt112_armed 1) and record 128 its inserts, owner -1 like the live empty project: every slot OFF, an edit while
   held not written, record 128 byte for byte as it was; held to the next power-on: the same; START NEW (armed 0):
   record 128 written once, the live inserts; a power-on with -1: those; held again and LOAD 5: 5's, written once;
8. no more +Drive writes than before (LOAD 1, edit 1, SAVE 2, NEW 1, power-on 0) and every one in the records.
"""

from __future__ import annotations

import struct

ACTIVE = 0x405CE899
PROJECT_ID = 0x41219978                         # stock draws it at every LOAD and NEW; it lies in the working image too
PJ_LOAD, PJ_GET_PROJECT = 0x40042E6E, 0x4018AC5A
STUB_OPEN, STUB_TEMP = 0x40042B92, 0x40040190
PJ_WRITE_BODY = 0x40040198                       # where ins_pj_write_hook goes back to stock's project write
NEW_SITE, NEW_AFTER = 0x40042AF0, 0x40042AFA
BASE = 0x5FF000                                  # inserts/store.c INS_BASE
WORK = 128
MARK = BASE + 2 * 129                            # INS_MARK
MAGIC, CHECK_XOR = 0x444E3249, 0x494E5331
W_REC, W_CHECK = 4, 4 + 64
W_OWN = W_CHECK + 1 + 6
OWN_TAG = 0x4F574E00
SETTLE = 3000


def check(words):
    a, b = 1, 0
    raw = struct.pack(f">{W_CHECK}I", *words[:W_CHECK])
    for x in raw:
        a = (a + x) & 0xFFFFFFFF
        b = (b + a) & 0xFFFFFFFF
    return (((b << 16) & 0xFFFFFFFF) ^ a) ^ CHECK_XOR


def record(p, seq, slots, owner=None):
    """a record sector: SLOTS {(t, j): (type, MIX, K1..K6)}, the rest OFF; OWNER None: no owner word (before)"""
    w = [MAGIC, 1, p, seq] + [0] * 124
    body = bytearray(256)
    for (t, j), f in slots.items():
        body[8 * (2 * t + j):8 * (2 * t + j) + 8] = bytes(f)
    w[W_REC:W_REC + 64] = list(struct.unpack(">64I", bytes(body)))
    w[W_CHECK] = check(w)
    if owner is not None:
        w[W_OWN] = OWN_TAG | (owner & 0xFF)
    return struct.pack(">128I", *w)


def run(cx):
    m, call, disk, io, syms, guest_call = cx["machine"], cx["call"], cx["disk"], cx["io"], cx["syms"], cx["guest_call"]
    scratch = cx["scratch"]
    facts, notes = {}, {}
    wlog = []
    io["log"] = wlog

    def i32(name):
        return struct.unpack(">i", m.read(syms[name], 4))[0]

    # (2.0 stage 4) type 3 (FOLD) is an insert genie now: its presence description in first, as lamps.c takes the wishes
    # lamp's, so the build knows it (without it a slot keeps it but sends OFF: not this step's subject)
    from dnfw.inserts import design as _D
    from dnfw.waverider import lampdesc as _LDS
    present = [y for y in _D.GENIE if y not in _D.GDESC]
    if present:
        m.write(syms["smp_lamps_desc"], b"".join(_LDS.pack(_LDS.PRESENCE[y]) for y in present))
        m.write(syms["smp_lamps_ndesc"], struct.pack(">I", len(present)))

    def put(name, v):
        m.write(syms[name], struct.pack(">i", v))

    def poll(n=3):
        for _ in range(n):
            call("ins_store_poll")

    def inserts():
        """(type, MIX) of every track's INSERT 1 (slot 2 is gone since fx1-swap)"""
        sel, mod = m.read(syms["ins_sel"], 32), m.read(syms["ins_mod"], 32)
        return {t: (sel[2 * t], mod[2 * t] if sel[2 * t] else None) for t in range(16)}

    def want(slots):
        return {t: (slots[(t, 0)][0], slots[(t, 0)][1]) if (t, 0) in slots else (0, None) for t in range(16)}

    def owner_of(p):
        """the owner word of record P's newer copy (None: no whole copy)"""
        best = None
        for c in range(2):
            raw = disk.get(BASE + 2 * p + c)
            if not raw:
                continue
            w = struct.unpack(">128I", raw)
            if w[0] != MAGIC or w[2] != p or w[W_CHECK] != check(list(w)):
                continue
            if best is None or w[3] >= best[0]:
                best = (w[3], w[W_OWN])
        return None if best is None else best[1]

    def own(slot):
        return OWN_TAG | (slot & 0xFF)

    def writes_since(n):
        return [s for s, _ in wlog[n:]]

    ids = {}                                    # 2026-12-18: the id of the project last loaded from or made in each slot

    def drawn(slot):
        """stock's own draw of an id, which the cut-short LOAD and NEW here do not reach"""
        ids[slot] = 0x51000000 + drawn.n
        drawn.n += 1
        m.write(PROJECT_ID, struct.pack(">I", ids[slot]))

    drawn.n = 1

    def os_load(slot):
        old = (m.read(STUB_OPEN, 4), m.read(STUB_TEMP, 4))
        m.write(STUB_OPEN, bytes.fromhex("70014e75"))
        m.write(STUB_TEMP, bytes.fromhex("70014e75"))
        guest_call(PJ_GET_PROJECT)
        proj = guest_call.returned["d0"]
        m.write(scratch, bytes(32))
        guest_call(PJ_LOAD, proj, slot & 0xFFFFFFFF, scratch, limit=20_000_000)
        m.write(STUB_OPEN, old[0])
        m.write(STUB_TEMP, old[1])
        m.flush()                               # (the stubs' translated code dropped: our hook's entry runs again)
        drawn(slot)
        poll()
        return struct.unpack(">b", m.read(ACTIVE, 1))[0]

    def os_new(slot):
        stub = scratch + 0x100
        m.write(stub, bytes.fromhex("4e560000246e0008598f4ef9") + struct.pack(">I", NEW_SITE))
        old = m.read(NEW_AFTER, 4)
        m.write(NEW_AFTER, bytes.fromhex("4e5e4e75"))
        guest_call(PJ_GET_PROJECT)
        proj = guest_call.returned["d0"]
        guest_call(stub, proj, slot & 0xFFFFFFFF, limit=2_000_000)
        m.write(NEW_AFTER, old)
        m.flush()
        drawn(slot)
        poll()
        return struct.unpack(">b", m.read(ACTIVE, 1))[0]

    def os_save(slot):
        """stock's SAVE writes the slot, then the temp slot 128 (docs/research/storage/project-pools-research.md),
        each through 0x40040190, whose entry is our hook: the hook runs as built; stock's body after it is cut
        short (its registers back, its frame popped, d0 1) since the project's own write is not ours to play"""
        old = m.read(PJ_WRITE_BODY, 12)
        m.write(PJ_WRITE_BODY, bytes.fromhex("4cd77c1c4fef003470014e75"))
        m.flush()
        guest_call(PJ_GET_PROJECT)
        proj = guest_call.returned["d0"]
        for s in (slot, WORK):
            guest_call(STUB_TEMP, proj, s & 0xFFFFFFFF, 0, limit=2_000_000)
        m.write(PJ_WRITE_BODY, old)
        m.flush()
        poll()

    def edit(slots):
        """a knob edit: the inserts' RAM changed, ins_edits moved; record 128 once the knobs settle"""
        for (t, j), f in slots.items():
            sel = bytearray(m.read(syms["ins_sel"], 32))
            mod = bytearray(m.read(syms["ins_mod"], 32))
            sel[2 * t + j], mod[2 * t + j] = f[0], f[1]
            m.write(syms["ins_sel"], bytes(sel))
            m.write(syms["ins_mod"], bytes(mod))
        put("ins_edits", i32("ins_edits") + 1)
        poll(1)
        put("smp_periods", i32("smp_periods") + SETTLE + 10)
        poll()

    def power_on(active, image=None, armed=0):
        """what our first UI pass meets after stock's boot restored project ACTIVE (IMAGE: the slot whose project the working
        image still was when the power went, when a LOAD or a recall had changed the slot byte already)"""
        m.write(ACTIVE, struct.pack(">b", active))
        of = active if image is None else image
        if of not in ids:
            drawn(of)
        m.write(PROJECT_ID, struct.pack(">I", ids[of]))
        put("mt112_armed", armed)
        m.write(syms["ins_sel"], bytes(32))
        m.write(syms["ins_mod"], bytes(32))
        for name in ("smp_pj_loads", "smp_pj_news", "smp_pj_begins", "smp_pj_ends"):
            put(name, 0)
        put("ins_st_booted", 0)
        n = len(wlog)
        poll()
        return writes_since(n)

    # the +Drive: project 3 (16 FM TONE) saved with no inserts, project 5 saved with TAPE on T2-T5 (type 3 here:
    # any type the build knows), the move's mark (no move)
    fm = {}
    tape = {(t, 0): (3, 100, 10, 20, 30, 40, 50, 60) for t in range(1, 5)}
    disk.clear()
    disk[BASE + 2 * 3] = record(3, 0, fm, 3)
    disk[BASE + 2 * 5] = record(5, 0, tape, 5)
    disk[MARK] = struct.pack(">2I", 0x444E324D, 0x444E324D ^ 0xFFFFFFFF) + bytes(504)
    power_on(5)

    # 1. LOAD 5
    n = len(wlog)
    a5 = os_load(5)
    w1 = writes_since(n)
    notes["1"] = {"active": a5, "writes": [hex(s) for s in w1], "owner128": hex(owner_of(WORK) or 0)}
    facts["1 LOAD 5: TAPE on T2-T5, record 128 written once, its owner 5"] = (
        a5 == 5 and inserts() == want(tape) and len(w1) == 1 and BASE + 2 * WORK <= w1[0] <= BASE + 2 * WORK + 1
        and owner_of(WORK) == own(5))

    # 2. an edit, no SAVE
    edited = dict(tape)
    edited[(2, 0)] = (3, 64, 10, 20, 30, 40, 50, 60)
    edited[(6, 0)] = (3, 90, 10, 20, 30, 40, 50, 60)
    n = len(wlog)
    edit(edited)
    w2 = writes_since(n)
    notes["2"] = {"writes": [hex(s) for s in w2]}
    facts["2 an edit by the knobs, no SAVE: record 128 written once after the two seconds, its owner 5"] = (
        len(w2) == 1 and BASE + 2 * WORK <= w2[0] <= BASE + 2 * WORK + 1 and owner_of(WORK) == own(5)
        and inserts() == want(edited))

    # 3. today's case: stock came back with project 3
    l3 = i32("ins_st_loads")
    w3 = power_on(3)
    l3 = i32("ins_st_loads") - l3
    got3 = inserts()
    notes["3"] = {"inserts": {t: v for t, v in got3.items() if v[0]}, "writes": [hex(s) for s in w3]}
    facts["3 a power-on where stock came back with project 3 (FM TONE): 3's inserts (none), not 5's TAPE"] = (
        got3 == want(fm) and l3 == 1 and not w3)

    # 4. stock came back with project 5: the unsaved edit, as before
    w4 = power_on(5)
    facts["4 a power-on where stock came back with project 5: record 128, the unsaved edit"] = (
        inserts() == want(edited) and not w4)

    # 4b. the power went within the second after a recall (slot -1) or a LOAD of 3: the working image is still 5's
    w4b = power_on(-1, image=5)
    cut_recall = inserts()
    w4c = power_on(3, image=5)
    facts["4b a power-off before stock's working image followed a recall or a LOAD of 3: 5 is back, with its unsaved edit"] = (
        cut_recall == want(edited) and inserts() == want(edited) and not w4b and not w4c)

    # 5. a record 128 from before this build (no owner word), stock back with 3
    saved128 = (disk.get(BASE + 2 * WORK), disk.get(BASE + 2 * WORK + 1))
    disk[BASE + 2 * WORK] = record(WORK, 50, tape)
    disk[BASE + 2 * WORK + 1] = record(WORK, 49, tape)
    w5 = power_on(3)
    facts["5 a record 128 written before this build (no owner) and stock back with 3: refused, 3's inserts"] = (
        inserts() == want(fm) and not w5)
    for c in range(2):
        if saved128[c] is None:
            disk.pop(BASE + 2 * WORK + c, None)
        else:
            disk[BASE + 2 * WORK + c] = saved128[c]

    # 6. SAVE of 5, then LOAD 3, LOAD 5, a power-on with 5
    power_on(5)
    n = len(wlog)
    head0 = i32("ins_wr_head")
    site = m.read(STUB_TEMP, 8).hex()
    os_save(5)
    w6 = writes_since(n)
    rec5 = owner_of(5)
    a3 = os_load(3)
    in3 = inserts()
    a5b = os_load(5)
    in5 = inserts()
    power_on(3)
    w6b = power_on(5)
    in5p = inserts()
    notes["6"] = {"writes": [hex(s) for s in w6], "owner5": hex(rec5 or 0), "active": (a3, a5b), "site": site,
                  "ring": i32("ins_wr_head") - head0, "inserts5": {t: v for t, v in in5.items() if v[0]}}
    facts["6 SAVE of 5 (slot 5, then 128, through the hook): both written, owner 5; LOAD 3: none; LOAD 5 and a "
          "power-on with 5: the saved edit"] = (
        sorted(s // 2 * 2 for s in w6) == sorted([BASE + 10, BASE + 2 * WORK]) and rec5 == own(5)
        and owner_of(WORK) == own(5) and a3 == 3 and in3 == want(fm) and a5b == 5 and in5 == want(edited)
        and in5p == want(edited) and not w6b)

    # 7. NEW (slot -1)
    n = len(wlog)
    an = os_new(-1)
    w7 = writes_since(n)
    in_new = inserts()
    l7 = i32("ins_st_loads")
    w7b = power_on(-1)
    l7 = i32("ins_st_loads") - l7                              # (OFF either way: the load itself is counted)
    in_newp = inserts()
    power_on(5)
    in_5 = inserts()
    notes["7"] = {"active": an, "writes": [hex(s) for s in w7], "owner128": hex(owner_of(WORK) or 0)}
    facts["7 NEW: every slot OFF, record 128 written once, owner -1; a power-on with -1: OFF; with 5: 5's saved"] = (
        an == -1 and in_new == want({}) and len(w7) == 1 and owner_of(WORK) == own(-1) and in_newp == want({})
        and not w7b and l7 == 1 and in_5 == want(edited))

    # 9. another firmware's unsaved project held at power-on
    def work():
        return tuple(disk.get(BASE + 2 * WORK + c) for c in range(2))

    disk[BASE + 2 * WORK], disk[BASE + 2 * WORK + 1] = record(WORK, 90, tape, -1), record(WORK, 89, tape, -1)
    theirs = work()
    w9 = power_on(-1, armed=1)
    in_held = inserts()
    n = len(wlog)
    mine = {(0, 0): (3, 77, 10, 20, 30, 40, 50, 60)}
    edit(mine)
    w9e, in_edit = writes_since(n), inserts()
    again = power_on(-1, armed=1)
    kept = work() == theirs
    edit(mine)
    n = len(wlog)
    put("mt112_armed", 0)                                      # START NEW (boot112.c release)
    poll()
    w9n, in_start = writes_since(n), inserts()
    w9p = power_on(-1)
    in_after = inserts()
    disk[BASE + 2 * WORK], disk[BASE + 2 * WORK + 1] = theirs
    power_on(-1, armed=1)
    n = len(wlog)
    os_load(5)
    put("mt112_armed", 0)                                      # (the release, after stock's LOAD)
    poll()
    w9l, in_load = writes_since(n), inserts()
    notes["9"] = {"held": {t: v for t, v in in_held.items() if v[0]}, "writes": [w9, w9e, again, w9n, w9p, w9l], "kept": kept}
    facts["9 another firmware's unsaved project held: every slot OFF, its record 128 neither loaded nor written"] = (
        in_held == want({}) and in_edit == want(mine) and not (w9 or w9e or again) and kept)
    facts["9 START NEW: record 128 written once with the live inserts; they are back at the next power-on"] = (
        len(w9n) == 1 and in_start == want(mine) and in_after == want(mine) and not w9p)
    facts["9 LOAD 5 instead: 5's inserts, record 128 written once"] = in_load == want(edited) and len(w9l) == 1

    # 8. where it wrote
    out = [hex(s) for s, _ in wlog if not BASE <= s < MARK]
    notes["8"] = {"outside": out[:10], "writes": len(wlog)}
    facts["8 every sector written lies in the records (LOAD 1, edit 1, SAVE 2, NEW 1, power-on 0)"] = not out
    disk.clear()
    return {"facts": facts, "notes": notes, "ok": all(facts.values())}
