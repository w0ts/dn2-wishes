"""Total Recall with wide machines (docs/design/system/recall-records.md, "Wide machines"; docs/design/dsp-load/wide-types-adoption.md):
what emu_recall.py's cases `get` and `set` know of them.

A lamp's machine plays on a type byte, 64..95, that a DN2 gives out at power-on in the order of its lamps. The same machine has
another one on another DN2, so neither the image nor the trailer may hold it: the sound's stored byte names the owner, its
record (WTYPE) the machine. The first DN2 has three such machines in, the other one two of them in another order.

  get     project A has three sounds on a lamp's machine (kit 1, kit 4, the pool) and one on another firmware's own (kit 1)
  arrived, new   the parts of emu_recall_set.py, each with these sounds: each on this DN2's own number at once
  wide    a DN2 with none of the lamps: the sounds wait on the unknown machine, the missing-lamp dialog opens as after a LOAD
          of the same project and after the recall's own message, the next GET sends the same records and image; the same over
          a power-off; with the lamps in again every sound is on its machine.
"""

from __future__ import annotations

import struct

import emu_recall as ER
import emu_recall_trailer as ET

WIDE_FIRST, WIDE_N, UNKNOWN = 64, 32, 50                   # lamps.c; wish.h WT_UNKNOWN
LAMP, FIRMWARE = 0x3F7F, 5                                 # the tests' lamp; a firmware with a wide machine of its own
FIRST_DN2 = ((0x2000, 3), (LAMP, 0), (LAMP, 1))            # the machines in, in the order they got their numbers
OTHER_DN2 = ((LAMP, 1), (LAMP, 0))
STORED_TYPE, STORED_LOAD, STORED_SAVE = 244, 0x400DD34E, 0x400DD80A
KIT_BYTES, STORED_KIT = 23_921, 10_752
GENIE = 0x0019                                             # wish.h WT_GENIE: the names a save keeps while the lamp is in
NAMES = {0: b"WIDE1", 1: b"WIDE2"}
K_YES, PRESS = 10, 1


def places():
    """{name: (live address, offset in an image, owner, machine)}"""
    def in_kit(kit, track):
        return (ER.KIT0 + KIT_BYTES * kit + ER.SOUND0 + ER.SOUND * track,
                ET.KIT + STORED_KIT * kit + ET.SOUNDS + ET.STORED * track)
    return {"kit 1, T7": (*in_kit(0, 6), LAMP, 0), "kit 4, T6": (*in_kit(3, 5), LAMP, 1),
            "pool 5": (ET.pool_addresses()[4], ET.POOL + ET.STORED * 4, LAMP, 0), "kit 1, T8": (*in_kit(0, 7), FIRMWARE, 9)}


def slot(machines, owner, machine):
    return WIDE_FIRST + machines.index((owner, machine)) if (owner, machine) in machines else UNKNOWN


def lamps(m, syms, machines):
    """MACHINES in, as csrc/sampler/lamps.c leaves them at power-on"""
    words = [0x80000000 | o << 9 | n for o, n in machines] + [0] * (WIDE_N - len(machines))
    (gen,) = struct.unpack(">I", m.read(syms["smp_wide_gen"], 4))
    m.write(syms["smp_wide"], struct.pack(f">{WIDE_N}I", *words))
    m.write(syms["smp_wide_n"], struct.pack(">I", len(machines)))
    m.write(syms["smp_wide_gen"], struct.pack(">I", gen + 1))


def genie(machine):
    """WT_GENIE as mgenie.c mg_field writes it for a wide machine: no type byte"""
    return bytes([1, 0]) + b"WIDETST".ljust(8, b"\0") + NAMES[machine].ljust(7, b"\0") + b"WD".ljust(4, b"\0")


def plant(m, syms, disk, scratch, guest_call):
    """the live project's sounds of places() on their machines, the first DN2's lamps in"""
    from test_wishes_c import LANE, wide_parts, xxh32
    lamps(m, syms, FIRST_DN2)
    for at, _, owner, machine in places().values():
        if owner == LAMP:
            m.write(at + ER.TYPE, bytes([slot(FIRST_DN2, owner, machine)]))
            v = genie(machine)
            m.write(scratch + 0x400, v)
            r = guest_call(syms["wish_put"], at, GENIE, scratch + 0x400, len(v)) or guest_call.returned["d0"]
            if r:
                raise RuntimeError(f"wish_put of the names: {r:#x}")
            continue
        parts, rec, cell = wide_parts(owner, machine)        # (another firmware's: loaded, as it can only come here)
        disk[ER.CELL0 + xxh32(rec, 0x57495348) % ER.CELLS] = cell
        guest_call(STORED_SAVE, scratch + 0x400, at, 0)
        stored = bytearray(m.read(scratch + 0x400, ET.STORED))
        for k in LANE.values():
            stored[k:k + 2] = parts[k:k + 2]
        stored[STORED_TYPE] = parts[STORED_TYPE]
        m.write(scratch + 0x400, bytes(stored))
        guest_call(STORED_LOAD, at, scratch + 0x400)


def live_types(read):
    """{name: the type byte}; READ(address, n)"""
    return {name: read(at + ER.TYPE, 1)[0] for name, (at, *_) in places().items()}


def types_on(machines):
    return {name: slot(machines, o, n) for name, (_, _, o, n) in places().items()}


def in_image(image, records):
    """what a GET sent of the wide sounds: -> (each sound's byte and its record's WTYPE right, sounds whose stored byte is a
    runtime number, records whose names hold a type)"""
    links = ET.links_of(image)
    by_hash = {r.hash: r.data for r in records}
    right = {}
    for name, (_, at, owner, machine) in places().items():
        lane = b"".join(image[at + k:at + k + 2] for k in range(36, 85, 8))
        h = struct.unpack(">II", lane[2:10])
        wtype = struct.pack(">3H", 0x4006, 2, (owner & 0x7F) << 9 | machine)
        right[name] = image[at + STORED_TYPE] == 0x80 | owner >> 7 and h in links and wtype in by_hash.get(h, b"")
    every = [ET.KIT + STORED_KIT * k + ET.SOUNDS + ET.STORED * t + STORED_TYPE for k in range(129) for t in range(16)]
    every += [ET.POOL + ET.STORED * s + STORED_TYPE for s in range(128)]
    slots = [hex(at) for at in every if WIDE_FIRST <= image[at] < WIDE_FIRST + WIDE_N]
    named = [r.data for r in records if b"WIDETST" in r.data]
    typed = [d.hex() for d in named if b"\x01\x00WIDETST" not in d]
    return right, slots, typed, len(named)


def sent(b, answer, facts, notes, say, label):
    """the fact about one GET's answer"""
    from dnfw.recall import trailer as T
    frame, rest = T.split(answer)
    right, slots, typed, named = in_image(ER.lz4_unpack(frame), T.parse(rest, frame).records if rest else [])
    notes[f"wide, {label}"] = {"right": right, "runtime numbers": slots[:8], "typed names": typed, "named records": named}
    say("wide,", label, notes[f"wide, {label}"])
    facts[f"{label}: a wide sound goes out as its owner and machine, none of the image's 2,192 sounds as a runtime number"] = (
        all(right.values()) and not slots and not typed and named >= 2)


def arrived(b, o, facts, notes):
    """after a SET: O["live"] is the live project before any UI pass"""
    at_once = live_types(lambda at, n: o["live"][at - ER.LIVE:at - ER.LIVE + n])
    now, want = live_types(b.m.read), types_on(OTHER_DN2)
    notes["wide, the types on the other DN2"] = {"at once": at_once, "after the UI": now, "on the first": types_on(FIRST_DN2)}
    facts["SET: each wide sound is at once on the number this DN2 gave its machine, another firmware's waits on 50"] = (
        at_once == now == want and want != types_on(FIRST_DN2))


def dialog(b, shown):
    """UI passes until the missing-lamp dialog has opened (SHOWN: how often it had before the LOAD or recall), then YES -> its
    lines and what was seen on the way, or None"""
    screen = b.scratch + 0x4000
    message = False
    for k in range(60):                                      # (200 ms each: past the 6 s the dialog waits at most)
        b.m.write(ER.NOW, struct.pack(">I", (b.words(ER.NOW, 1)[0] + 300) & 0xFFFFFFFF))
        b.passes(1)
        b.call("lc_msg_poll", screen, 0)
        b.call("lm_poll", screen, 0)
        up = bool(b.m.read(b.syms["lc_msg_up"], 1)[0])
        message |= up
        if b.u32("lm_shown") == shown:
            continue
        n = min(b.u32("lm_n"), 16)
        lines = [bytes(b.m.read(b.syms["lm_lines"] + 21 * j, 21)).split(b"\0")[0].decode("latin-1") for j in range(n)]
        back = bytes(b.m.read(b.syms["lm_back"], 34)).split(b"\0")[0].decode("latin-1")
        item = bytearray(16)
        item[7], item[11] = K_YES, PRESS
        b.m.write(screen + 0x400, bytes(item))
        b.call("lm_key", screen + 0x400, screen)
        return {"lines": lines, "back": back, "a message before it": message, "over a message": up, "passes": k + 1}
    return None


def wide(b, facts, notes, say, whole):
    """the first DN2's project on a DN2 with none of its lamps"""
    b.put_back()
    dialog(b, b.u32("lm_shown"))                             # (what this DN2's own project lacks: asked and gone)
    b.forget_cells(whole)
    lamps(b.m, b.syms, ())
    asks, shown = b.u32("trc_q_asks"), b.u32("lm_shown")
    o = b.send(whole)
    seen = live_types(b.m.read)
    recalled = dialog(b, shown)
    again = b.get()
    notes["wide, no lamp"] = {"types": seen, "says": o["says"], "dialog": recalled, "lost": b.u32("wish_wide_lost")}
    say("wide, no lamp", notes["wide, no lamp"])
    facts["SET without the lamps: loaded without a question, the wide sounds wait on the unknown machine"] = (
        o["state"] == 2 and b.u32("trc_q_asks") == asks and set(seen.values()) == {UNKNOWN} and not o["faults"])
    same_again(facts, notes, say, whole, again, "without the lamps")

    b.stock(ER.SAVE, b.proj, 11, b.scratch)
    b.settle()
    shown, loads = b.u32("lm_shown"), b.u32("smp_pj_loads")
    b.block(True)                                            # (a LOAD reads the slot's image through the script's 16 MB)
    b.stock(ER.LOAD, b.proj, 11, b.scratch)
    b.settle()
    b.block(False)
    if b.u32("smp_pj_loads") != loads + 1:
        raise RuntimeError("stock's LOAD of slot 11 failed")
    loaded = dialog(b, shown)
    notes["wide, the dialog"] = {"after the recall": recalled, "after a LOAD of it": loaded}
    say("wide, the dialog", notes["wide, the dialog"])
    facts["the missing-lamp dialog opens after the recall, with the lines of a LOAD of the same project, each machine named"] = (
        bool(recalled and loaded) and recalled["lines"] == loaded["lines"]
        and {"WIDETST: WIDE1", f"FIRMWARE {FIRMWARE}:9"} <= set(recalled["lines"]))
    facts["it opens after the recall's own message has gone, and NO names the project that was live before"] = (
        bool(recalled) and o["says"] == ["2 SAMPLES MISSING"] and recalled["a message before it"]
        and not recalled["over a message"] and recalled["back"] == "NO: LOAD PROJECT 8 AGAIN")
    without_power(b, facts, notes, say, whole)


def without_power(b, facts, notes, say, whole):
    """recalled without the lamps, power off without a SAVE, power on; then a power-on with the lamps in"""
    b.put_back()
    b.forget_cells(whole)
    b.send(whole)
    for name, machines in (("still without the lamps", ()), ("with the lamps in again", FIRST_DN2)):
        b.worker()
        b.stock(ER.SAVE_SLOT, b.proj, 128, b.scratch)
        work = bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES))
        lamps(b.m, b.syms, machines)
        b.block(True)
        b.power_on(work, b.fresh_table())
        b.block(False)
        b.ui()
        seen = live_types(b.m.read)
        notes[f"wide, power-on {name}"] = seen
        say("power-on", name, seen)
        facts[f"power-off without a SAVE, on {name}: every wide sound is there"] = seen == types_on(machines)
        same_again(facts, notes, say, whole, b.get(), f"after a power-on {name}")


def same_again(facts, notes, say, whole, again, label):
    """the next GET against the answer that was recalled: every record, and the image but for stock's random id"""
    from dnfw.recall import trailer as T
    (f1, r1), (f2, r2) = T.split(whole), T.split(again)
    one = {r.hash: r.data for r in T.parse(r1, f1).records}
    two = {r.hash: r.data for r in T.parse(r2, f2).records} if r2 else {}
    x, y = (ER.lz4_unpack(f) for f in (f1, f2))
    differ = [k for k, (p, q) in enumerate(zip(x, y, strict=True)) if p != q and not ET.MARK_AT <= k < ET.MARK_AT + 16]
    notes[f"wide, the next GET {label}"] = {"records gone": len(set(one) - set(two)), "new": len(set(two) - set(one)),
                                            "image bytes that differ": len(differ), "first": [hex(k) for k in differ[:8]]}
    say("the next GET", label, notes[f"wide, the next GET {label}"])
    facts[f"the next GET {label}: the same records and image, nothing lost"] = one == two and len(differ) <= 4


def picked(b, facts, notes, say, fresh_project, ui, asked):
    """a lamp's machine picked on T3 of a NEW project that was never saved: GET, and a DN2 that gave it another number"""
    at = ER.KIT0 + ER.SOUND0 + ER.SOUND * 2
    fresh_project(b)
    ui(b)
    lamps(b.m, b.syms, FIRST_DN2)
    mine, theirs = slot(FIRST_DN2, LAMP, 1), slot(OTHER_DN2, LAMP, 1)
    b.m.write(at + ER.TYPE, bytes([mine]))
    ui(b)
    got, image, records = asked(b)
    byte = image[ET.KIT + ET.SOUNDS + ET.STORED * 2 + STORED_TYPE]
    wtype = struct.pack(">3H", 0x4006, 2, (LAMP & 0x7F) << 9 | 1).hex()
    b.put_back()
    b.forget_cells(got)
    lamps(b.m, b.syms, OTHER_DN2)
    o = b.send(got)
    there = o["live"][at + ER.TYPE - ER.LIVE]
    ui(b)
    _, image2, records2 = asked(b)
    notes["a wide machine in a NEW project"] = {"its number here, there": (mine, theirs), "stored byte": hex(byte), "there": there,
                                                "records": (len(records), len(records2))}
    say("wide, NEW", notes["a wide machine in a NEW project"])
    facts["a lamp's machine on a NEW project, never saved: its identity goes out, and it is on the other DN2's number at once"] = (
        byte == 0x80 | LAMP >> 7 and any(wtype in r for r in records) and there == theirs != mine
        and b.m.read(at + ER.TYPE, 1)[0] == theirs and sorted(records) == sorted(records2)
        and image2[ET.KIT + ET.SOUNDS + ET.STORED * 2 + STORED_TYPE] == byte)
