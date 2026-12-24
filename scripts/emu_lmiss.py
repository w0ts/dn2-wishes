"""The missing-lamp dialog after a project LOAD (csrc/msel/lmiss.c; plugins.md 10.9, the main session's rulings
2026-12-15): the gate's `lmiss` check.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot, the build installed, no
lamp in (so TRX-SD's type 58 and the insert genies RECT, FLNG have no description). A LOAD is its hook's counter
(smp_pj_loads) bumped by hand: stock's LOAD itself is not run.

    quiet      no box at start, none while nothing is loaded
    names      track 1 on 58 with WT_GENIE (MD, TRX-SD), track 2 on another type no machine fills, track 3's insert 1 on RECT
               with WT_INSG (slot 0, RECT, WISHES, RECT), track 4's FX swap 2 on FLNG with no field, track 5 on 58 again,
               track 6 on RIFT's 41 with no field: after the LOAD ONE box, five lines in track order, a genie once (58 named
               from track 1's field, though track 5 has none): "MD: TRX-SD", "MACHINE ?<t>", "WISHES: RECT", "INSERT ?<FLNG>",
               "RIFT: CONTOUR"; its last line "NO: LOAD PROJECT <n> AGAIN" (the project before the LOAD the first empty slot); its frame on the glass (x 2..125, glass y 11..62)
    keys       DOWN scrolls (one line: five lines, three rows), UP back; NO closes it (lm_no) and posts the reload of the
               slot before (the first empty one: its job runs, nothing loaded),
               the frame gone; no box again until the next LOAD
    unsaved    the project before unsaved (slot -1): "NO: CLOSE (UNSAVED BEFORE)"; YES closes it (lm_yes)
    wide       (2026-12-18) wide sounds (wish.h WT_UNKNOWN; loaded by stock's LOAD, no lamp of theirs in): a lamp's and a
               firmware's machine named by their registry numbers, once each, one whose record has no WTYPE "MACHINE ?"; the
               tracks' sounds saved as they were loaded
    wt_insg    lm_field on track 3's live sound with RECT not described: nothing (no lamp in); on a sound not a kit track's:
               nothing
    dialog     a stock dialog up: no box while it is up, the box when it goes
    reload     (no saved project on the drive: the clean project saved first into the empty slot, stock's SAVE)
               NO on a LOAD from a saved slot: that project loaded again through stock's job queue (lmiss.c reload): the job
               ran, one more LOAD, the active slot it, the kit read back from the drive (a type planted on track 7 gone);
               the project as saved has nothing missing: no box after it
    recall     (2026-12-18) what 90 op 3 tells the host of the box (csrc/recall/host.c): nothing of any LOAD's box above; after
               a recall (its counter bumped by hand, the project in no slot) "not known yet", "waits, NO loads the project
               before", and after the panel's NO "under way", then "loaded again" once stock's job has run; the LOAD's own
               wait for a box changes none of it (the other cases: emu_recall_box.py)
    damaged    (2026-12-19) the same, but the project before is one whose SAVE was cut off: on the card its slot holds the
               header and the image's first 64 KiB, then zeros. Stock's own slot scan takes it for a saved project, stock's
               LOAD refuses it (0x400E18E6: no end mark): "its LOAD failed" (byte 25 = 3), no LOAD counted, every LOAD begun
               also ended, the recalled project still live (no slot, its id, name and sounds), the UI loop running; the next
               recall counted from new, its box answered; then a recall over the good slot, whose NO loads it as before

Usage (bench): python -u scripts/emu_lmiss.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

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

L8 = importlib.import_module("emu_live_ctl8")

KIT_PTR, STRIDE, TYPE_AT = 0x800052A0, 1163, 0xDE       # a live sound's place (tune.c KIT), its type byte
ACTIVE_PROJECT = 0x405CE899
DRIVE, SLOT_ON_DRIVE = 0x4018E0A8, 0x4012D802            # stock's LOAD job's check (lmiss.c)
PJ_GET_PROJECT, PJ_SAVE = 0x4018AC5A, 0x400402D8        # project-pools-research.md: SAVE (project, slot, cb)
SLOT_SCAN = 0x4012DBCE                                  # (fs, slot): the slot's header read from the card into stock's table
SLOT0_SECTOR, SLOT_SECTORS, SECTOR = 0x58000, 0x8000, 512                # drive-storage-research.md: 16 MiB a project
END_MARK_AT, CUT_AT = 12_890_112, 0x10000               # a stored image: its last word, the end mark; where the cut is
NAME_IN_IMAGE, NAME_IN_PROJECT, NAME_LEN = 8, 12, 16
DATA_OF = 40                                            # the project's virtual call that gives its data (0x40042C30)
WT_FX1, WT_GENIE, WT_INSG, WT_INS = 0x0016, 0x0019, 0x001A, 0x001C       # csrc/wishes/wish.h
K_YES, K_UP, K_NO, K_DOWN = 10, 11, 12, 14
LM_TEXT, LM_MAX = 21, 16


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.stock = False
    r = L8.Rig(a)
    c, uc, lay = r.c, r.uc, r.lay
    from dnfw.inserts import design as D
    from dnfw.mnm import machines as MM
    need = [n for n in ("lm_shown", "lm_yes", "lm_no", "lm_n", "lm_poll", "lm_field", "lm_lines", "lm_back", "lm_visible",
                        "smp_pj_loads", "smp_pj_begins", "smp_pj_ends", "ins_sel", "fxs_pick", "wish_put",
                        "lm_told", "trc_loads", "we_rx") if n not in lay]
    if need:
        print(f"FAIL: not in the layout: {need}")
        return 1
    fails: list[str] = []
    report: dict = {"facts": {}}

    def check(what: str, ok: bool, detail: str = "") -> None:
        print(f"  {'PASS' if ok else 'FAIL'}  {what}" + (f"  ({detail})" if detail else ""), flush=True)
        report["facts"][what] = bool(ok)
        if not ok:
            fails.append(what)

    def rd32(va):
        return struct.unpack(">I", c.read(va, 4))[0]

    def text(va, n):
        return bytes(c.read(va, n)).split(b"\0")[0].decode("latin-1")

    def lines():
        return [text(lay["lm_lines"] + LM_TEXT * k, LM_TEXT) for k in range(min(rd32(lay["lm_n"]), LM_MAX))]

    def visible():
        return c.call(lay["lm_visible"])[0] & 0xFFFFFFFF

    sim = {"dialog": False, "polls": 0}

    def on_poll(uc_, address, size, user):
        """lm_poll's entry, once a pass of the UI loop: counted; a simulated stock dialog in its argument"""
        sim["polls"] += 1
        if sim["dialog"]:
            sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
            uc_.mem_write(sp + 8, struct.pack(">I", 1))
    from unicorn import UC_HOOK_CODE
    uc.hook_add(UC_HOOK_CODE, on_poll, begin=lay["lm_poll"], end=lay["lm_poll"])
    c.machine.flush()

    def glass():
        f = c.panel.capture.frames
        return frozenset(c.panel.panel.lit(bytes(f[-1]))) if f else frozenset()

    def frame_on():
        g = glass()
        return all((x, 11) in g and (x, 62) in g for x in range(2, 126)) and \
            all((2, y) in g and (125, y) in g for y in range(11, 63))

    def sound(t):
        return rd32(KIT_PTR) + 52 + STRIDE * t

    def wait_for(name, n, limit=12000):
        """periods until layout word NAME reaches N (the job queue runs on its own task)"""
        for _ in range(limit // 100):
            if rd32(lay[name]) >= n:
                return True
            r.run(100)
        return rd32(lay[name]) >= n

    def put_field(t, tag, v: bytes):
        c.poke(L8.SCRATCH, v + bytes(4))
        c.call(lay["wish_put"], sound(t), tag, L8.SCRATCH, len(v))

    def slot_saved(p):
        """project slot P on the +Drive, as stock's LOAD job asks it (lmiss.c job: 0x4012D802(0x4018E0A8(), slot))"""
        drive = c.call(DRIVE)[0] & 0xFFFFFFFF
        return bool(c.call(SLOT_ON_DRIVE, drive, p)[0] & 0xFF)

    def load(slot_before):
        c.poke(ACTIVE_PROJECT, bytes([slot_before & 0xFF]))
        r.run(60)
        c.poke(lay["smp_pj_loads"], struct.pack(">I", rd32(lay["smp_pj_loads"]) + 1))
        c.machine.flush()

    def answer():
        """90 op 3's answer, read as the link's receiver makes it"""
        rq, rp = L8.SCRATCH + 0x600, L8.SCRATCH + 0x640
        c.poke(rq, struct.pack(">HBB", 1, 90, 3))
        n = c.call(lay["we_rx"], rq, 4, rp, 0, rp + 0x40)[0] & 0xFFFFFFFF
        return bytes(c.read(rp, n)) if n == 28 else b""

    def told():
        """its (recalls, box, NO, lamps)"""
        got = answer()
        return struct.unpack(">I4B", got[20:28])[:4] if got else ()

    def recall_over(slot, count):
        """recall number COUNT (its counter by hand) with project SLOT open before it, a machine that is not in planted on track 7"""
        c.poke(ACTIVE_PROJECT, bytes([slot & 0xFF]))
        c.poke(sound(6) + TYPE_AT, bytes([dead]))
        c.machine.flush()
        r.run(60)                                       # (the box's poll sees the project in its slot)
        c.poke(ACTIVE_PROJECT, b"\xff")
        c.poke(lay["trc_loads"], struct.pack(">I", count))
        c.machine.flush()

    def live():
        """the live project: its slot, the id op 3 tells, its name, the sixteen sounds' types"""
        proj = c.call(PJ_GET_PROJECT)[0] & 0xFFFFFFFF
        data = c.call(rd32(rd32(proj) + DATA_OF), proj)[0] & 0xFFFFFFFF
        types = bytes(c.read(sound(t) + TYPE_AT, 1)[0] for t in range(16))
        return (struct.unpack(">b", c.read(ACTIVE_PROJECT, 1))[0], answer()[16:20].hex(),
                bytes(c.read(data + NAME_IN_PROJECT, NAME_LEN)).hex(" ", 4), types.hex())

    def cut_off(good):
        """a project in an empty slot whose SAVE was cut off after 64 KiB, as the drive would hold it -> its slot. The snapshot has the
        good one's image on its card and in stock's RAM cache, so it goes on the rig's drive (emu_live_ctl2) as well: the
        damaged LOAD takes its place in the cache"""
        card = c.machine.ev["esdhc"].card
        slot = next(q for q in range(128) if q != good and not slot_saved(q))
        start, at = (SLOT0_SECTOR + q * SLOT_SECTORS for q in (good, slot))
        image = card.data_for(18, start, END_MARK_AT + SECTOR)
        head = image[:NAME_IN_IMAGE] + b"CUT OFF".ljust(NAME_LEN, b"\0") + image[NAME_IN_IMAGE + NAME_LEN:CUT_AT]
        for first, data in ((start, image), (at, head)):
            c.drive.update((first + k // SECTOR, data[k:k + SECTOR]) for k in range(0, len(data), SECTOR))
        c.call(SLOT_SCAN, c.call(DRIVE)[0] & 0xFFFFFFFF, slot)
        mark, left = (c.drive.get(q + END_MARK_AT // SECTOR, bytes(SECTOR))[:4] for q in (start, at))
        report["damaged"] = {"good": good, "slot": slot, "end mark of the good one": mark.hex(), "of this one": left.hex()}
        check("damaged: a project in a slot of its own, cut off after 64 KiB (the good one has its end mark, this one none); "
              "stock's slot scan takes it for a saved one", any(mark) and not any(left) and slot_saved(slot), str(report["damaged"]))
        return slot

    # -- quiet
    r.run(400)
    check("quiet: no box at start", rd32(lay["lm_shown"]) == 0 and not visible(), f"shown {rd32(lay['lm_shown'])}")

    # -- names
    dead = next(t for t, M in zip(MM.CF_TYPES, MM.CF_MACHINES) if M is MM.Removed and t != 58)
    was = {t: bytes(c.read(sound(t) + TYPE_AT, 1)) for t in range(6)}
    ins_was, fxs_was = bytes(c.read(lay["ins_sel"], 32)), bytes(c.read(lay["fxs_pick"], 48))
    c.poke(sound(0) + TYPE_AT, bytes([58]))
    put_field(0, WT_GENIE, bytes([1, 58]) + b"MD".ljust(8, b"\0") + b"TRX-SD".ljust(7, b"\0") + b"TSD".ljust(4, b"\0"))
    c.poke(sound(1) + TYPE_AT, bytes([dead]))
    c.poke(lay["ins_sel"] + 2 * 2, bytes([D.RECT]))
    put_field(2, WT_INSG, bytes([1, 1, 0, D.RECT]) + b"WISHES".ljust(8, b"\0") + b"RECT".ljust(5, b"\0"))
    # (2026-12-23) since the inserts travel with the sound (csrc/inserts/snd.c), a LOAD sets the track's inserts from its
    # sound's WT_INS (none: both OFF): track 3's sound carries RECT in its INSERT 1, version 1, MIX 127, the rest 0
    put_field(2, WT_INS, bytes([1, D.RECT, 127]) + bytes(14))
    put_field(3, WT_FX1, bytes([0, D.FLNG, 0]))             # (fxs.c: the pick is the sound's field)
    c.poke(sound(4) + TYPE_AT, bytes([58]))
    c.poke(sound(5) + TYPE_AT, bytes([41]))                 # (2026-12-18) RIFT's types: named by the base, no record
    c.machine.flush()
    r.run(200)
    check("quiet: no box without a LOAD", rd32(lay["lm_shown"]) == 0 and not visible())
    empty = next(p for p in range(128) if not slot_saved(p))
    report["empty_slot"] = empty
    load(empty)
    r.run(1200)
    want = ["MD: TRX-SD", f"MACHINE ?{dead}", "WISHES: RECT", f"INSERT ?{D.FLNG}", "RIFT: CONTOUR"]
    got, back = lines(), text(lay["lm_back"], 34)
    c.panel.screen("lmiss_box")
    report["lines"], report["back"] = got, back
    check("names: ONE box after the LOAD, the five lines in track order, each once", rd32(lay["lm_shown"]) == 1
          and got == want, f"shown {rd32(lay['lm_shown'])}, lines {got}")
    check("names: its last line names the project before (an empty slot: its number)",
          back == f"NO: LOAD PROJECT {empty + 1} AGAIN", back)
    check("names: the box on the glass (its frame x 2..125, y 11..62)", visible() == 1 and frame_on())
    of_loads = [told()]

    # -- keys
    r.tap(K_DOWN)
    r.run(40)
    s1 = c.panel.screen("lmiss_down")
    r.tap(K_UP)
    r.run(40)
    check("keys: DOWN and UP keep it up (the list scrolls; screens lmiss_down)", visible() == 1 and frame_on(), str(s1))
    loads0 = rd32(lay["smp_pj_loads"])
    r.tap(K_NO)
    r.run(60)
    check("keys: NO closes it (lm_no), the frame gone", rd32(lay["lm_no"]) == 1 and not visible() and not frame_on(),
          f"no {rd32(lay['lm_no'])}, visible {visible()}")
    ran = wait_for("lm_reload_ran", 1)
    rc = struct.unpack(">i", c.read(lay["lm_reload_rc"], 4))[0]
    check("keys: NO posts the empty slot's reload to stock's job queue, the job runs; not on the drive: nothing loaded "
          "(rc 2)", rd32(lay["lm_reloads"]) == 1 and ran and rc == 2 and rd32(lay["smp_pj_loads"]) == loads0,
          f"posted {rd32(lay['lm_reloads'])}, ran {rd32(lay['lm_reload_ran'])}, rc {rc}")
    r.run(600)
    check("keys: no box again until the next LOAD", rd32(lay["lm_shown"]) == 1 and not visible())
    of_loads.append(told())

    # -- unsaved
    load(-1)
    r.run(1200)
    back = text(lay["lm_back"], 34)
    check("unsaved: the project before unsaved: \"NO: CLOSE (UNSAVED BEFORE)\"", rd32(lay["lm_shown"]) == 2
          and back == "NO: CLOSE (UNSAVED BEFORE)", f"shown {rd32(lay['lm_shown'])}, {back!r}")
    r.tap(K_YES)
    r.run(60)
    check("unsaved: YES closes it (lm_yes)", rd32(lay["lm_yes"]) == 1 and not visible() and not frame_on())
    check("unsaved: YES reloads nothing", rd32(lay["lm_reloads"]) == 1)

    # -- wide
    sys.path.insert(0, str(HERE.parent / "test"))
    from test_wishes_c import LANE, W_DISK, W_WANT, spell, wide_parts
    stock_load, stock_save = 0x400DD34E, 0x400DD80A
    keep = {t: bytes(c.read(sound(t), STRIDE)) for t in range(8, 13)}
    buf, out_ = L8.SCRATCH + 0x200, L8.SCRATCH + 0x400
    links = {at + k for at in LANE.values() for k in (0, 1)}
    wtypes: dict[int, bytes] = {}
    wide_in, wide_want = {}, ["LAMP 8193:5", "FIRMWARE 7:2", "MACHINE ?"]
    for t, (owner, mach, linked) in zip(range(8, 13), ((0x2001, 5, 1), (7, 2, 1), (0x2001, 5, 1), (0x2002, 1, 0),
                                                       (0x2003, 1, 0))):
        c.poke(out_, bytes(359))
        c.call(stock_save, out_, sound(t), 0)
        st = bytearray(c.read(out_, 359))
        parts, rec, _cell = wide_parts(owner, mach, {3: spell({0x0101: b"t%02d" % t})})
        for at in LANE.values():
            st[at:at + 2] = parts[at:at + 2] if linked else bytes(2)
        st[244] = parts[244]
        c.poke(buf, bytes(st))
        c.call(stock_load, sound(t), buf)
        if linked:                                      # its record as if read from the +Drive (store.c fill), which
            w = c.call(lay["wish_find"], sound(t))[0] & 0xFFFFFFFF             # this rig does not play
            flags = c.read(w + 10, 1)[0]
            c.poke(w + 12, rec)
            c.poke(w + 10, bytes([flags & ~W_WANT | W_DISK]))
        wide_in[t] = bytes(st)
        wtypes[t] = struct.pack(">3H", 0x4006, 2, (owner & 0x7F) << 9 | mach)
    c.machine.flush()
    n0 = rd32(lay["lm_shown"])
    load(empty)
    r.run(1200)
    got = [x for x in lines() if x not in want]
    report["wide_lines"] = got
    check("wide: the lamp's and the firmware's machine by their numbers, once each, MACHINE ? for the two with no record",
          rd32(lay["lm_shown"]) == n0 + 1 and got == wide_want, f"shown {rd32(lay['lm_shown'])}, {lines()}")
    c.panel.screen("lmiss_wide")
    r.tap(K_YES)
    r.run(60)
    back_ = {}
    for t in wide_in:
        c.call(stock_save, out_, sound(t), 0)
        got = bytes(c.read(out_, 359))                  # (the UI loop gives any sound read after a LOAD a field of ours,
        diff = {k for k in range(359) if got[k] != wide_in[t][k]}              # WT_MX_LFO, so another link)
        w = c.call(lay["wish_find"], sound(t))[0] & 0xFFFFFFFF
        rec = bytes(c.read(w + 12, struct.unpack(">H", c.read(w + 8, 2))[0])) if w else b""
        back_[t] = diff <= links and got[244] >= 0x80 and (t >= 11 or wtypes[t] in rec)
    check("wide: the five sounds saved as they were loaded but for the link, WTYPE in the three records", all(back_.values()),
          str(back_))
    for t, b in keep.items():
        c.call(lay["wish_drop"], sound(t))
        c.poke(sound(t), b)
    c.machine.flush()
    shown_w = rd32(lay["lm_shown"])

    # -- wt_insg
    n3 = c.call(lay["lm_field"], sound(2), L8.SCRATCH)[0] & 0xFFFFFFFF
    nx = c.call(lay["lm_field"], sound(16), L8.SCRATCH)[0] & 0xFFFFFFFF
    check("wt_insg: nothing for an insert genie with no lamp in, nor for a sound past the kit's tracks", n3 == 0 and nx == 0,
          f"{n3}, {nx}")

    # -- dialog
    sim["dialog"] = True
    load(empty)
    r.run(1500)
    hidden = not visible() and rd32(lay["lm_shown"]) == shown_w
    sim["dialog"] = False
    r.run(300)
    check("dialog: no box while a stock dialog is up, the box when it goes", hidden and rd32(lay["lm_shown"]) == shown_w + 1
          and visible() == 1, f"shown {rd32(lay['lm_shown'])}")
    r.tap(K_YES)
    r.run(60)

    put_field(0, WT_GENIE, b"")
    put_field(2, WT_INSG, b"")
    put_field(3, WT_FX1, b"")
    for t, v in was.items():                            # the tracks as they were
        c.poke(sound(t) + TYPE_AT, v)
    c.poke(lay["ins_sel"], ins_was)
    c.poke(lay["fxs_pick"], fxs_was)
    c.machine.flush()

    # -- reload: NO loads the project before again, through stock's job, from the drive
    real = next((p for p in range(128) if slot_saved(p)), -1)
    if real < 0:                                        # (none on this drive: the clean project saved first, stock's SAVE)
        real = empty
        c.poke(L8.SCRATCH + 0x200, bytes(16))
        proj = c.call(PJ_GET_PROJECT)[0] & 0xFFFFFFFF
        c.call(PJ_SAVE, proj, real, L8.SCRATCH + 0x200, limit=200_000_000)
        r.run(300)
    report["reload_slot"] = real
    if not slot_saved(real):
        check("reload: a saved project on this snapshot's drive (or saved by stock's SAVE)", False, f"slot {real + 1}")
    else:
        c.poke(sound(6) + TYPE_AT, bytes([dead]))
        c.machine.flush()
        load(real)
        r.run(1200)
        shown, loads0 = rd32(lay["lm_shown"]), rd32(lay["smp_pj_loads"])
        back = text(lay["lm_back"], 34)
        r.tap(K_NO)
        ok = wait_for("lm_reload_ran", 2) and wait_for("smp_pj_loads", loads0 + 1)
        rc = struct.unpack(">i", c.read(lay["lm_reload_rc"], 4))[0]
        act = struct.unpack(">b", c.read(ACTIVE_PROJECT, 1))[0]
        typ = c.read(sound(6) + TYPE_AT, 1)[0]
        report["reload"] = {"back": back, "rc": rc, "active": act, "type6": typ}
        check(f"reload: NO loads slot {real + 1} again (rc 1, one more LOAD, the active slot {real + 1}, track 7's planted "
              "type gone with the kit read back)", ok and rc == 1 and rd32(lay["smp_pj_loads"]) == loads0 + 1
              and act == real and typ != dead, f"{back!r}, rc {rc}, loads {rd32(lay['smp_pj_loads']) - loads0}, "
              f"active {act}, type {typ}")
        r.run(3000)
        check("reload: the project as saved has nothing missing: no box after it", rd32(lay["lm_shown"]) == shown
              and not visible(), f"shown {rd32(lay['lm_shown'])} (was {shown})")
        of_loads.append(told())
        check("recall: the host hears nothing of a LOAD's box, its NO or its reload", set(of_loads) == {(0, 0, 0, 0)}, str(of_loads))

        # -- recall: the same box after a recall, from a saved slot
        recall_over(real, 1)
        seen = [told()]
        r.run(1200)
        seen.append(told())
        loads0, ran0 = rd32(lay["smp_pj_loads"]), rd32(lay["lm_reload_ran"])
        r.tap(K_NO)
        seen.append(told())
        ok = wait_for("lm_reload_ran", ran0 + 1) and wait_for("smp_pj_loads", loads0 + 1)
        r.run(600)
        seen.append(told())
        r.run(3000)
        seen.append(told())
        act = struct.unpack(">b", c.read(ACTIVE_PROJECT, 1))[0]
        report["recall"] = seen
        check("recall: the host hears: not known yet; waits, NO would load the project before, one lamp; NO, under way or done",
              seen[:2] == [(1, 1, 0, 0), (1, 2, 1, 1)] and seen[2] in ((1, 4, 1, 1), (1, 4, 2, 1)), str(seen))
        check("recall: stock's job has loaded the project before: told so, and the LOAD's own end changes nothing of it",
              ok and act == real and seen[3:] == [(1, 4, 2, 1)] * 2, f"{seen[3:]}, active {act}")

        # -- damaged: stock's LOAD of the project before fails for a real reason
        bad = cut_off(real)
        r.run(600)
        p0 = sim["polls"]
        r.run(600)
        pace = sim["polls"] - p0
        recall_over(bad, 2)
        r.run(1200)
        waits, before = told(), live()
        loads0, ran0 = rd32(lay["smp_pj_loads"]), rd32(lay["lm_reload_ran"])
        begun0 = rd32(lay["smp_pj_begins"])
        r.tap(K_NO)
        ran = wait_for("lm_reload_ran", ran0 + 1)
        r.run(600)
        failed, after = told(), live()
        rc = struct.unpack(">i", c.read(lay["lm_reload_rc"], 4))[0]
        begun, ended = rd32(lay["smp_pj_begins"]), rd32(lay["smp_pj_ends"])
        p0 = sim["polls"]
        r.run(600)
        pace_after = sim["polls"] - p0
        report["damaged"].update(waits=waits, failed=failed, rc=rc, before=before, after=after, polls=[pace, pace_after],
                                 begun=begun - begun0, open=begun - ended, loads=rd32(lay["smp_pj_loads"]) - loads0)
        check("damaged: NO would load it; stock's LOAD runs and fails: the host hears \"its LOAD failed\" (byte 25 = 3)",
              ran and rc == 0 and begun == begun0 + 1 and waits == (2, 2, 1, 1) and failed == (2, 4, 3, 1), f"{waits}, {failed}, rc {rc}")
        check("damaged: no LOAD counted, the one begun has ended", rd32(lay["smp_pj_loads"]) == loads0 and begun == ended,
              str(report["damaged"]))
        check("damaged: the recalled project stays live: in no slot, its id, its name, its sounds' types", before == after
              and after[0] == -1, f"{before} -> {after}")
        check("damaged: the UI loop goes on at its pace, no box comes by itself", pace_after >= pace * 9 // 10 > 0 and not visible(),
              f"{pace} and {pace_after} passes in 600 periods")

        shown = rd32(lay["lm_shown"])
        c.poke(lay["trc_loads"], struct.pack(">I", 3))  # (over the recalled project, in no slot: NO has nothing to load)
        c.machine.flush()
        seen = [told()]
        r.run(1200)
        seen.append(told())
        up = rd32(lay["lm_shown"]) == shown + 1 and visible() == 1 and frame_on()
        r.tap(K_YES)
        r.run(60)
        seen.append(told())
        check("damaged: the next recall counts from new: not known yet; waits, NO loads nothing; YES closes its box",
              up and not visible() and not frame_on() and seen == [(3, 1, 0, 0), (3, 2, 0, 1), (3, 3, 0, 1)], str(seen))
        recall_over(real, 4)
        r.run(1200)
        loads0, ran0 = rd32(lay["smp_pj_loads"]), rd32(lay["lm_reload_ran"])
        r.tap(K_NO)
        ok = wait_for("lm_reload_ran", ran0 + 1) and wait_for("smp_pj_loads", loads0 + 1)
        r.run(600)
        last, act = told(), struct.unpack(">b", c.read(ACTIVE_PROJECT, 1))[0]
        check("damaged: after it a NO over the good project loads that one as before", ok and last == (4, 4, 2, 1) and act == real
              and rd32(lay["smp_pj_begins"]) == rd32(lay["smp_pj_ends"]), f"{last}, active {act}")
    report["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    report["fails"] = fails
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    print(f"{'PASS' if not fails else 'FAIL'}: lmiss, {len(report['facts']) - len(fails)} of {len(report['facts'])} facts")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
