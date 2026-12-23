"""Total Recall with our data: a power-off at each write that follows a recall (csrc/recall/unsaved.c; docs/design/system/
recall-records.md). The part `power` of emu_recall_set.py's case `set`.

One recall is run whole and every +Drive write of it is kept in order. Then the +Drive is put back as it was after the first k of
them, the last one whole or half written, and the DN2 is switched on again: with the working image of the project before (stock has
not come to its job yet) or with the recalled project's. Never may one project get the other's values.
"""

from __future__ import annotations

import zlib

import emu_pools as EP
import emu_recall as ER
import emu_recall_set as ES

BLK_WRITE = 0x4012CA60
HEADERS, PLACES, PLACE = 0x5EF200, 0x5EF202, 1024           # unsaved.c
OURS = ("tuning", "PERFORM")


def payload(frame_image, rest, frame, sections):
    """the first DN2's project with SECTIONS of other firmwares -> (what the host sends, [its sections])"""
    from dnfw.recall import trailer as T
    mine = sorted([*T.parse(rest, frame).sections, *sections], key=lambda s: s.number)
    body = T.build(mine, b"")[T.HEAD:]
    f = ES.packed(ES.marked(frame_image, T.mark(T.FOLLOWS, zlib.crc32(body))))
    return f + T.build(mine, f)


def place_of(s):
    """whose sector S is"""
    for name, lo, n in (("a recalled project's header", HEADERS, 2), ("other firmwares' sections", PLACES, 2 * PLACE),
                        ("the inserts' working record", ER.INS + 256, 2), ("records' cells", ER.CELL0, ER.CELLS)):
        if lo <= s < lo + n:
            return name
    lists = EP.PL_LISTS + EP.PL_SPAN * 256                   # (p 0..127, then the list of a project in no slot)
    if lists <= s < lists + 2 * EP.PL_SPAN or s < 0x6D0002 <= s + 2:
        return "the sample list of a project in no slot"
    if EP.STORE_SECTOR <= s < EP.STORE_SECTOR + 1 + 800_000:
        return "the sample pool's image"
    for name, lo in (("inserts", ER.INS), ("tuning", ER.TUNE), ("PERFORM", ER.PERF)):
        if lo <= s < lo + 256:
            return f"SLOT {(s - lo) // 2}'s {name}"
    return f"OTHER {s:#x}"


class Writes:
    """every block write from here on, in its order"""

    def __init__(self, b):
        self.b, self.log = b, []
        self.hooks = b.hook(self.on, BLK_WRITE)

    def on(self, *_):
        s, n, p = self.b.args(3)
        data = bytes(self.b.m.read(p, n))
        self.log.append([(s + k, data[512 * k:512 * k + 512]) for k in range(n // 512)])

    def stop(self):
        self.b.unhook(self.hooks)
        return self.log


def drive(b, before, log, k, torn=False):
    """the +Drive as after the first K calls of LOG; TORN: half of the last call's bytes only"""
    b.disk.clear()
    b.disk.update(before)
    for n, call in enumerate(log[:k]):
        whole = len(call) if not torn or n < k - 1 else len(call) // 2
        for s, data in call[:whole]:
            b.disk[s] = data
        if whole < len(call) and len(call) == 1:
            s, data = call[0]
            b.disk[s] = data[:256] + before.get(s, bytes(512))[256:]


def switch_on(b, image):
    b.block(True)
    b.power_on(image, b.fresh_table())
    b.block(False)
    there, n, _ = b.fields_there()
    return {**b.live(), "fields": (there, n)}


def sections_of(answer):
    from dnfw.recall import trailer as T
    frame, rest = T.split(answer)
    return {s.number: (s.data, s.flags) for s in T.parse(rest, frame).sections if s.number not in (T.KERNEL, T.WISHES)}


def one_recall(b, whole, send):
    """A live and settled, SEND's project recalled -> the +Drive before, the writes, both working images"""
    b.forget_cells(whole)                                    # (it empties the table too: A's records come back with its LOAD)
    b.put_back()
    b.stock(ER.SERIALISE, ER.WORK_IMAGE, ER.LIVE, 0, 0xFFFFFFFF, b.scratch)
    old, before = bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES)), dict(b.disk)
    files = {k: v for k, v in b.files.items() if k != 128}
    w = Writes(b)
    o = b.send(send)
    log = w.stop()
    b.jobs()
    new = bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES))
    same = files == {k: v for k, v in b.files.items() if k != 128}
    return o, before, log, old, new, same


def power(b, facts, notes, say, frame, rest, image):
    from dnfw.recall import trailer as T
    whole = frame + rest
    others = [T.Section(2, b"between ours"), T.Section(77, bytes(k * 7 & 0xFF for k in range(100_001)))]
    want = {s.number: (s.data, s.flags) for s in others}
    _, before, log, old, new, files_same = one_recall(b, whole, payload(image, rest, frame, others))
    where = [place_of(c[0][0]) for c in log]
    cost = {}
    for name, call in zip(where, log, strict=True):
        calls, sectors = cost.get(name, (0, 0))
        cost[name] = calls + 1, sectors + len(call)
    notes["what a recall writes: calls, sectors"] = cost
    notes["in this order"] = [f"{name} x{sum(1 for _ in g)}" for name, g in grouped(where)]
    say("writes", cost, notes["in this order"])
    facts["a recall writes no project slot: none of stock's, none of our records of one"] = (
        files_same and not [w for w in where if w.startswith(("SLOT", "OTHER"))])
    head = where.index("a recalled project's header") + 1
    ins = where.index("the inserts' working record") + 1
    cells = max(k for k, w in enumerate(where) if w == "records' cells") + 1
    sections = where.index("other firmwares' sections") + 1
    say("header", head, "inserts", ins, "last cell", cells, "of", len(log))

    cuts = sorted({0, sections, ins, head - 1, head, head + 3, cells - 1, cells, len(log)})
    seen, bad = {}, []
    for which, work in (("before", old), ("recalled", new)):
        for k in cuts:
            for torn in (False, True):
                if torn and (not k or k not in (sections, ins, head, cells)):
                    continue
                drive(b, before, log, k, torn)
                now = switch_on(b, work)
                ok = right_before(now) if which == "before" else right_recalled(now, k - torn, ins, head, cells)
                name = f"{which}, after {k} writes{' (the last one half)' if torn else ''}"
                seen[name] = {"ok": ok, **now}
                if not ok:
                    bad.append(name)
                say(name, "ok" if ok else now)
    notes["power-off in the middle"] = seen
    facts["a power-off before stock's working image is the recalled project's: the project before, nothing of the recalled one's in it"] = (
        not [x for x in bad if x.startswith("before")])
    facts["a power-off after it, at any of our writes: never another project's values, and all there once they are written"] = (
        not [x for x in bad if x.startswith("recalled")])
    after(b, facts, notes, say, want, before, log, new)
    too_large(b, facts, notes, say, frame, rest, image)


def grouped(names):
    from itertools import groupby
    return groupby(names)


def right_before(now):
    return ES.all_are(now, "A", (*ES.INSIDE, "inserts")) and now["tuning"] == "12-TET" and now["PERFORM"] == "empty"


def right_recalled(now, k, ins, head, cells):
    """K whole writes"""
    sounds = now["PERC sound"] == "G"                        # (in stock's image)
    inserts = now["inserts"] == ("G" if k >= ins else "off")
    filed = all(now[x] == "G" for x in OURS) if k >= head else (now["tuning"], now["PERFORM"]) == ("12-TET", "empty")
    records = now["fields"][0] == now["fields"][1] if k >= cells else True
    return sounds and inserts and filed and records


def after(b, facts, notes, say, want, before, log, new):
    """the recalled project after that power-off: its sections in the next GET, an edit, a SAVE, another LOAD"""
    drive(b, before, log, len(log))
    switch_on(b, new)
    had = b.u32("uns_writes")
    got = sections_of(b.get())
    facts["after a power-off the next GET has the other firmwares' sections again, byte for byte"] = got == want
    b.call("tn_set", 4, 1, 0x00F0)
    b.settle()
    edits = b.u32("uns_writes") - had
    tune = b.live()["tuning"]
    b.stock(ER.SERIALISE, ER.WORK_IMAGE, ER.LIVE, 0, 0xFFFFFFFF, b.scratch)
    now = switch_on(b, bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES)))
    again = sections_of(b.get())
    notes["an edit of the tuning, power-off"] = {"headers written": edits, "now": now}
    say("edit, power-off", notes["an edit of the tuning, power-off"])
    facts["a tuning edit in the recalled project: one header written, there after a power-off, PERFORM and the sections too"] = (
        edits == 1 and tune.startswith("other (4, 1, 240") and now["tuning"] == tune and now["PERFORM"] == "G" and again == want)
    b.stock(ER.SAVE, b.proj, 9, b.scratch)
    b.settle()
    saved, writes = b.records(9), b.u32("uns_writes")
    b.call("tn_set", 6, 2, 0x0003)
    b.settle()
    nine = b.records(9)["tuning"]
    b.put_back()
    b.call("tn_set", 7, 3, 0x0003)
    b.settle()
    notes["a SAVE into 9, then A"] = {"9": saved, "its tuning after an edit": nine, "headers": b.u32("uns_writes") - writes}
    say("SAVE", notes["a SAVE into 9, then A"])
    facts["a SAVE gives the slot all of it; from there edits go to the slot, no header is written"] = (
        saved["tuning"] == tune and saved["PERFORM"] == "G" and nine.startswith("other (6, 2, 3") and b.u32("uns_writes") == writes)


def too_large(b, facts, notes, say, frame, rest, image):
    """sections over their place: kept for the next GET, not over a power-off, and said"""
    from dnfw.recall import trailer as T
    big = T.Section(77, bytes(k * 13 & 0xFF for k in range(PLACE * 512 + 1)))
    b.put_back()
    o = b.send(payload(image, rest, frame, [big]))
    had = sections_of(b.get())
    b.stock(ER.SERIALISE, ER.WORK_IMAGE, ER.LIVE, 0, 0xFFFFFFFF, b.scratch)
    now = switch_on(b, bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES)))
    notes["sections over 512 KB"] = {"says": o["says"], "now": now}
    say("too large", notes["sections over 512 KB"])
    facts["sections over 512 KB: said, in the next GET, not after a power-off; everything else is"] = (
        "PART NOT FILED" in o["says"] and had == {77: (big.data, big.flags)} and ES.all_are(now, "G", ES.INSIDE + ES.OUTSIDE)
        and not sections_of(b.get()))
