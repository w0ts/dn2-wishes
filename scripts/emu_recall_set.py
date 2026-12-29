"""Total Recall with our data on ANOTHER DN2 (csrc/recall/set.c, pool.c; docs/design/system/recall-records.md): emu_recall.py's
case `set`. The machine has its own two projects, its own samples and library, and no cell of the first DN2's; what it is
sent is get.bin, which case `get` wrote (RECALL_GET names it).

  a trailer that is missing, cut, changed, foreign, newer, another image's, or for which there is no memory: stock's
  recall, the live project's inserts, tuning, PERFORM and samples as they were, a message;
  the whole one: every record and value of the first DN2's project live, the samples the library has back, the others
  counted; a SAVE before the UI pass and one after it write the recalled values; the next GET sends the same trailer;
  a power-off right after, and one after a SAVE.

RECALL_PART names some of run_case's parts (arrived, wide, saves, losses, image, writes, others, refusals, power, new, ask, ends,
box), each a run of its own: all by default.
"""

from __future__ import annotations

import json
import os
import pathlib
import struct
import zlib

import emu_recall as ER
import emu_recall_trailer as ET
import emu_recall_wide as EW

MISSING, DAMAGED = "RECALL DATA MISSING", "RECALL DATA DAMAGED"
NEWER, UNKNOWN, OTHER, MEMORY = "RECALL DATA TOO NEW", "RECALL DATA UNKNOWN", "RECALL DATA MISMATCH", "RECALL: NO MEMORY"
INSIDE, OUTSIDE = ("PERC sound", "FILTER 2 record", "kit record"), ("inserts", "tuning", "PERFORM")
PROJECTS, FIRST = {}, {}                                   # emu_recall.py's P, and the first DN2's project A in it
SAMPLES_SAID = "2 SAMPLES MISSING"


def other_dn2(projects):
    """emu_recall.py's two projects get values of their own; the first DN2's A stays known as G"""
    global PROJECTS
    PROJECTS = projects
    FIRST.update(projects["A"])
    projects["A"].update(ins=(3, 55, 2, 4, 6, 8, 10, 12), ins_t=9, fxp=40, tune=(5, 4, 0x0700, 33), perf=b"OTHER1",
                         perc=(0x0900, 0x2B00), flt2=bytes(range(41, 61)), chorus=b"\x02")
    projects["B"].update(ins=(3, 66, 9, 8, 7, 6, 5, 4), ins_t=12, fxp=70, tune=(6, 1, 0x0030, -20), perf=b"OTHER2",
                         perc=(0x1100, 0x3300), flt2=bytes(range(61, 81)), chorus=b"\x03")


def packed_block(b):
    """64 KB as one LZ4 block, greedy"""
    out, seen, at, start = bytearray(), {}, 0, 0

    def put(lit, back=0, n=0):
        more = n - 4
        out.append(min(len(lit), 15) << 4 | (min(more, 15) if back else 0))
        for v, on in ((len(lit), True), (None, False), (more, bool(back))):
            if v is None:
                out.extend(lit)
                if back:
                    out.extend(struct.pack("<H", back))
            elif on and v >= 15:
                out.extend(b"\xff" * ((v - 15) // 255) + bytes([(v - 15) % 255]))
    while at < len(b) - 12:
        key = b[at:at + 4]
        was = seen.get(key)
        seen[key] = at
        if was is None:
            at += 1
            continue
        n, limit = 4, len(b) - 5 - at
        step = 64
        while n < limit and step:
            size = min(step, limit - n)
            if b[was + n:was + n + size] == b[at + n:at + n + size]:
                n, step = n + size, step * 2
            else:
                step //= 2
                step = min(step, size - 1)
        put(b[start:at], at - was, n)
        at += n
        start = at
    put(b[start:])
    return bytes(out)


def packed(image):
    """IMAGE as an LZ4 frame, as a host that changed a project would send it"""
    out = [ER.lz4_stored(b"")[:7]]
    for k in range(0, len(image), 65536):
        raw = image[k:k + 65536]
        b = packed_block(raw)
        out += [struct.pack("<I", len(b)), b] if len(b) < len(raw) else [struct.pack("<I", len(raw) | 0x80000000), raw]
    frame = b"".join(out) + bytes(4)
    if ER.lz4_unpack(frame) != image:
        raise RuntimeError("the script's own packer is wrong")
    return frame


def marked(image, mark):
    return image[:ET.MARK_AT] + mark + image[ET.MARK_AT + 16:]


class Set(ET.Bench):
    """the other DN2"""

    def fresh_table(self):
        """the words that make the records table start empty, as at power-on"""
        return [self.syms[n] for n in ("wish_ready", "wish_n", "wish_wants", "wish_pend_head", "wish_pend_tail")]

    def put_back(self):                                      # its own project A, by stock's LOAD
        self.block(True)
        self.stock(ER.LOAD, self.proj, 7, self.scratch)
        self.settle()
        self.block(False)

    def send(self, payload, refuse=0, ui=True):
        """the host's SET -> what followed"""
        for seen in (self.sent, self.news, self.texts, self.reads):
            seen.clear()
        self.no_jobs()
        self.m.write(self.session + 28, bytes([11]))
        had, given = len(self.faults()), self.u32("trc_given")
        self.inside, self.refuse = True, refuse
        try:
            self.feed(0x10, 0x1D, payload)
            live = bytes(self.m.read(ER.LIVE, ER.LIVE_BYTES))
            if ui:
                self.ui()
        finally:
            self.inside = False
        self.held.pop(0, None)
        return {"result": self.u32("trc_result"), "says": list(self.texts), "state": self.m.read(self.session + 28, 1)[0],
                "given": self.u32("trc_given"), "before": given, "faults": len(self.faults()) - had, "held": dict(self.held),
                "trc_state": self.u32("trc_state"), "news": list(self.news), "live": live}

    def ui(self):
        self.passes(3)
        self.settle()
        for _ in range(50):
            if not self.u32("trc_state"):
                break
            self.settle()

    def library_back(self):
        """UI passes until every sample that comes from the library is in its slot"""
        self.settle()                                        # (the pool's load first: it finds what is missing)
        for _ in range(60):
            if not self.guest(self.syms["smp_bk_busy"]):
                break
            self.settle()
        return {n: self.u32(n) for n in ("smp_bk_queued", "smp_bk_back", "smp_bk_lost", "smp_bk_why", "smp_lstate")}

    def cells_of(self, records):
        """how many of RECORDS have a cell on this +Drive"""
        return sum(any(self.disk.get(ER.CELL0 + (h0 % ER.CELLS + i) % ER.CELLS, b"")[8:16] == struct.pack(">II", h0, h1)
                       for i in range(64)) for h0, h1 in records)

    def forget_cells(self, whole):
        """the first DN2's cells off this +Drive again, as before its project came"""
        from dnfw.recall import trailer as T
        frame, rest = T.split(whole)
        gone = {struct.pack(">II", *r.hash) for r in T.parse(rest, frame).records}
        for k in [k for k, v in self.disk.items() if ER.CELL0 <= k < ER.CELL0 + ER.CELLS and v[8:16] in gone]:
            del self.disk[k]
        for at in self.fresh_table():                        # (nor in the table)
            self.m.write(at, bytes(4))

    def slot_sectors(self, p):
        """project P's own records on the +Drive: its tuning, and all the others"""
        out = {"tuning": [], "others": []}
        for at, who in ((ER.INS, "others"), (ER.TUNE, "tuning"), (ER.PERF, "others")):
            out[who] += [self.disk.get(at + 2 * p + c) for c in (0, 1)]
        return out

    def field(self, at, tag):
        n = self.guest(self.syms["wish_get"], at, tag, self.scratch + 0x400, 64)
        return None if n & 0x80000000 else bytes(self.m.read(self.scratch + 0x400, n))

    def fields_there(self):
        """the first DN2's fields (emu_recall_trailer.fields), as the live sounds, kits, pattern and song hold them"""
        sounds = ET.pool_addresses()
        want = [(at, tag, v if tag != ET.LFO else b"".join(b"\x7f\xfe" + v[k + 2:k + 4] for k in (0, 4, 8)))
                for at, tag, v in ET.fields(1, sounds[:3])]  # (LFO: three words are the firmware's own, as get.bin has them)
        got = [self.field(at, tag) for at, tag, _ in want]
        wrong = [(hex(at), hex(tag), value.hex(), g and g.hex()) for (at, tag, value), g in zip(want, got, strict=True) if g != value]
        return len(want) - len(wrong), len(want), wrong


def short(o):
    return {k: v for k, v in o.items() if k != "live"}


def all_are(live, who, keys):
    return all(live[k] == who for k in keys)


def changed(b, k):
    return b[:k] + bytes([b[k] ^ 0x10]) + b[k + 1:]


def bad_trailers(T, frame, rest, image):
    """[(name, payload, text)]: what must leave stock's recall and say why"""
    t = T.parse(rest, frame)
    theirs = T.wishes(t)
    tune = bytes([200]) + theirs[T.TUNING][1:]               # a tuning this build has not: every sum right
    wrong = [t.sections[0], T.parts_section(T.WISHES, {**theirs, T.TUNING: tune})]
    body = T.build(wrong, b"")[T.HEAD:]
    wrong_frame = packed(marked(image, T.mark(T.FOLLOWS, zlib.crc32(body))))
    plain = packed(marked(image, bytes(16)))                 # (an image that promises nothing)
    sections = list(t.sections)
    foreign = struct.pack("<II", 0x184D2A50, 40) + bytes(40)
    newer = bytearray(rest)
    newer[12] = 2                                            # the header's version, after the frame's head and the magic
    return [("no trailer", frame, MISSING), ("cut by 100", frame + rest[:-100], DAMAGED), ("cut in its head", frame + rest[:18], DAMAGED),
            ("a record's byte changed", frame + changed(rest, 200), DAMAGED),
            ("a value's byte changed", frame + changed(rest, len(rest) - 90), DAMAGED),
            ("another program's data", frame + foreign, UNKNOWN), ("from a later format", frame + bytes(newer), NEWER),
            ("another image's", frame + T.build(sections, frame + b"x"), OTHER),
            ("the image promises none", plain + T.build(sections, plain), OTHER),
            ("a tuning there is not", wrong_frame + T.build(wrong, wrong_frame), DAMAGED)]


def refusals(b, facts, notes, say, frame, rest, image):
    """a trailer that cannot be used: stock's recall, nothing of the live project's own values changed"""
    from dnfw.recall import trailer as T
    b.block(True)
    b.m.write(b.image_at(), marked(image, bytes(16)))
    b.stock(ER.RECALL, b.proj, b.image_at())
    b.block(False)
    stocks = bytes(b.m.read(ER.LIVE, ER.LIVE_BYTES))
    b.settle()
    b.put_back()
    mine, seen = b.live(), {}
    samples = mine["samples"]

    def judge(name, o, text):
        now = b.live()
        diff = sum(x != y for x, y in zip(o["live"], stocks, strict=True)) if o["live"] != stocks else 0
        seen[name] = {**short(o), "live project, bytes not as stock's": diff, "now": now}
        ok = (o["says"] == [text] and o["state"] == 2 and not o["faults"] and not o["held"] and not o["trc_state"] and diff <= 4
              and all_are(now, "A", OUTSIDE) and now["samples"] == samples and now["slot"] == -1 and now["PERC sound"] == "G"
              and o["given"] == 0)
        seen[name]["ok"] = ok
        say(name, "ok" if ok else seen[name])
    for name, payload, text in bad_trailers(T, frame, rest, image):
        judge(name, b.send(payload), text)
    facts["SET, a trailer missing, cut, changed, foreign, newer, another's: stock's recall, our live values stay, said"] = (
        all(v["ok"] for v in seen.values()) and len(seen) == 10)
    for k in (1, 2):
        o = b.send(frame + rest, refuse=k)
        judge(f"block {k} of {[n for n, _ in o['news']]} refused", o, MEMORY)
    facts["SET, the trailer's own memory refused: the same"] = all(v["ok"] for v in list(seen.values())[10:])
    notes["trailers not used"] = seen
    b.put_back()
    o = b.send(frame + rest, refuse=3)
    now = b.live()
    facts["SET, the sample list's memory refused: all else recalled, the samples stay, said"] = (
        o["says"] == ["SAMPLES NOT RECALLED"] and all_are(now, "G", INSIDE + OUTSIDE) and now["samples"] == samples
        and not o["held"] and not o["faults"])
    notes["the list's memory refused"] = {**short(o), "now": now}
    say("the list's memory refused", notes["the list's memory refused"])


def own_writes(b, facts, notes, say, frame, rest, image):
    """our code's writes while a SET is checked and loaded: its blocks, its state, its stack, the records table; elsewhere
    sixteen bytes of mark, and what it writes for the same image without a trailer (the hooks every LOAD has had)"""
    seen = []
    for payload in (packed(marked(image, bytes(16))), frame + rest):
        b.put_back()
        b.no_jobs()
        seen.append(_writes(b, payload))
    (plain, _, _, _), (left, kinds, o, pages) = seen
    more = left - plain
    notes["SET's writes"] = {**kinds, "elsewhere, by page": pages, "as without a trailer": len(left & plain),
                             "more": len(more), "from": hex(min(more, default=0)), "to": hex(max(more, default=0))}
    say("writes", notes["SET's writes"])
    facts["SET: our code writes its state, blocks, stack and table, sixteen bytes of mark, and no other place than any LOAD"] = (
        len(more) == 16 and max(more) - min(more) == 15 and not o["faults"])


def _writes(b, payload):
    with b.watch("trc_set") as writes:
        o = b.send(payload, ui=False)
        sp, _ = b.entry
        news = list(b.news)
    data = b.layout["c_text_end"], b.layout.get("c_bss_end", b.layout["c_image_end"])   # (cfcold) its BSS is state too
    cold = (b.layout.get("c_cold_text_end", 0), b.layout.get("c_cold_bss_end", 0))     # ... and the cold half's state
    wish = b.wish_ram, b.wish_ram + ET.SLAB + 512 * 8192     # (the records table)
    kinds, left, pages = {"state": 0, "blocks": 0, "stack": 0, "table": 0}, set(), {}
    for at, n in writes:
        if data[0] <= at < data[1] or cold[0] <= at < cold[1]:
            kinds["state"] += n
        elif any(a <= at and at + n <= a + size for size, a in news if a):
            kinds["blocks"] += n
        elif sp - 0x1000 <= at < sp + 64:
            kinds["stack"] += n
        elif wish[0] <= at < wish[1]:
            kinds["table"] += n
        else:
            left.update(range(at, at + n))
            pages[hex(at & ~0xFFF)] = pages.get(hex(at & ~0xFFF), 0) + n
    b.ui()
    return left, kinds, o, pages


def image_lag(b, facts, notes, say, whole):
    """when the working image (what GET sends) takes over a recalled project and an edit: stock's worker writes it, a task of
    lower priority than the one that answers the host, one job for each change"""
    from collections import Counter

    def image():
        return bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES))

    def apart(x, y):
        return sum(p != q for p, q in zip(x, y, strict=True)) if x != y else 0
    b.put_back()
    b.stock(ER.SERIALISE, ER.WORK_IMAGE, ER.LIVE, 0, 0xFFFFFFFF, b.scratch)      # (what the jobs of that LOAD do)
    old, at_state, posts, objects = image(), [], [], Counter()

    def on_post(*_):
        _, _, fn, _ = b.args(4)
        posts.append(hex(b.words(fn + 12, 1)[0]))
        objects[b.words(b.words(fn, 1)[0], 1)[0]] += 1

    def on_state(*_):
        _, first, after = b.jobs_left()
        at_state.append({"image as before": image() == old, "jobs waiting, by what they run": dict(Counter(posts)), "queue moved": first != after})
    hooks = b.hook(on_post, ER.WORKER_POST) + b.hook(on_state, ER.STATE_PUSH)
    b.send(whole)
    waiting = b.jobs_left()
    say("before state 2", at_state, "objects", len(objects))
    facts["SET: the host's state 2 goes out before the working image changes, with every job of the load still waiting"] = (
        bool(at_state) and all(x["image as before"] and x["queue moved"] for x in at_state))
    asked = {"right after state 2": lambda: b.get(jobs=True), "again, without a pause": lambda: b.get(jobs=True),
             "the records' table taken for fifty reads": lambda: held_get(b, old)}
    for name, ask in asked.items():
        was = b.u32("trc_refreshed")
        asked[name] = {**compared(b, ask(), whole, apart), "saved first": b.u32("trc_refreshed") - was, "reads": len(b.reads)}
        say("GET", name, asked[name])
    notes["GETs while the jobs wait"] = asked
    facts["GET while they wait, also back to back or with the records' table taken: the recalled project, image and trailer"] = (
        b.jobs_left() == waiting and all(x["why"] == 0 and x["bytes of the image that differ"] <= 4 and x["same records"]
                                         and x["same parts"] and x["saved first"] == 1 for x in asked.values()))
    notes["SET, then stock's worker"] = {"before state 2": at_state, "its jobs": its_jobs(b, posts, image, apart)}
    say("SET, then the worker", notes["SET, then stock's worker"])
    facts["the worker's jobs write the same image again"] = notes["SET, then stock's worker"]["its jobs"]["bytes changed"] == 0
    b.get(jobs=True)                                         # (the jobs' own saves may have moved wish_edits)
    was = b.u32("trc_refreshed")
    b.get(jobs=True)
    facts["GET with no job waiting and nothing edited does not save the project first"] = (
        b.u32("trc_refreshed") == was and not b.u32("trc_why"))
    record_edits(b, facts, notes, say)
    edits(b, facts, notes, say, image, apart, posts)
    b.unhook(hooks)


def counted(b, run):
    n = [0]

    def on_code(*_):
        n[0] += 1
    hooks = b.hook(on_code)
    run()
    b.unhook(hooks)
    return n[0]


def compared(b, got, whole, apart):
    """a GET's answer against the one that was sent here"""
    from dnfw.recall import trailer as T
    (f0, r0), (f1, r1) = T.split(whole), T.split(got)
    out = {"why": b.u32("trc_why"), "bytes of the image that differ": apart(*(marked(ER.lz4_unpack(f), bytes(16)) for f in (f0, f1)))}
    t0, t1 = T.parse(r0, f0), T.parse(r1, f1) if r1 else None
    p0, p1 = T.wishes(t0), T.wishes(t1) if t1 else {}
    return {**out, "same records": bool(t1) and t0.section(1) == t1.section(1),
            "same parts": all(p0.get(k) == p1.get(k) for k in (T.INSERTS, T.SEND2, T.TUNING, T.PERFORM))}


def held_get(b, old):
    """the old image again, and the worker held up in the middle of a save, the records' table its own until the fiftieth read"""
    b.m.write(ER.WORK_IMAGE, old)
    reads = [0]

    def on_read(*_):
        reads[0] += 1
        if reads[0] == 50:
            b.m.write(b.syms["wish_busy"], bytes(1))
    hooks = b.hook(on_read, ET.BLK_READ)
    b.m.write(b.syms["wish_busy"], bytes([0x80]))
    got = b.get(jobs=True)
    b.unhook(hooks)
    return got


def its_jobs(b, posts, image, apart):
    """the worker's jobs in their order: the first two of each kind counted"""
    was, order, cost, n = image(), list(posts), {}, 0
    for k, kind in enumerate(order):
        seen = cost.setdefault(kind, [])
        if len(seen) < 2:
            n += b.worker(k - n)
            seen.append(counted(b, lambda: b.worker(1)))
            n += 1
    n += b.worker()
    return {"waiting": len(order), "instructions of the first": cost, "run": n, "bytes changed": apart(was, image())}


def record_edits(b, facts, notes, say):
    """a sound's record edited in RAM and not announced to stock: before a GET, and in the middle of one"""
    from dnfw.recall import trailer as T

    def sent(got):
        frame, rest = T.split(got)
        return set(ET.links_of(ER.lz4_unpack(frame))), {r.hash: r.data for r in T.parse(rest, frame).records} if rest else {}
    links, records = sent(b.get(jobs=True))
    area, n = b.wish_ram, b.u32("wish_n")
    entries = [area + ET.SLAB + 512 * s for s in struct.unpack(f">{n}H", bytes(b.m.read(area + 32_768, 2 * n)))]
    hashes = [b.words(e, 2) for e in entries]
    mine = [e for e, h in zip(entries, hashes, strict=True) if hashes.count(h) == 1 and tuple(h) in records]
    lost, out = links - set(records), {"records": len(records), "in one sound alone": len(mine)}

    def change(entry):                                       # (wish_put's own steps: the flags, the value, the count)
        size = int.from_bytes(b.m.read(entry + 8, 2), "big")
        b.m.write(entry + 10, bytes([(b.m.read(entry + 10, 1)[0] | 1) & ~2]))
        b.m.write(entry + 12 + size - 1, bytes([b.m.read(entry + 12 + size - 1, 1)[0] ^ 1]))
        b.put("wish_edits", b.u32("wish_edits") + 1)
        return tuple(b.words(entry, 2)), bytes(b.m.read(entry + 12, size))
    for name, entry in zip(("before a GET", "in the middle of a GET", "in its middle, the old one's cell gone"), mine, strict=False):
        was, did, gone = b.u32("trc_refreshed"), [], name.endswith("gone")

        def on_new(*_, entry=entry, did=did, gone=gone):     # GET's second block is the trailer's: the records are copied next
            if len(b.news) == 1 and not did:
                did.append(change(entry))
                if gone:
                    b.m.write(area + ET.PCELLS, bytes(512 * 512))
                    for k in [k for k, v in b.disk.items() if v[8:16] == struct.pack(">II", *did[0][0])]:
                        del b.disk[k]
        if name == "before a GET":
            did.append(change(entry))
        hooks = b.hook(on_new, ER.HEAP_NEW) if not did else []
        links, records = sent(b.get(jobs=True))
        b.unhook(hooks)
        old, new = did[0]
        out[name] = {"why": b.u32("trc_why"), "saved first": b.u32("trc_refreshed") - was, "the new record": new in records.values(),
                     "the old one": old in records, "links without a record as before": links - set(records) == lost}
    notes["GET and a record's edit"] = out
    say("a record's edit", out)
    seen = [(v["why"], v["saved first"], v["the new record"], v["the old one"], v["links without a record as before"])
            for v in out.values() if isinstance(v, dict)]
    facts["GET after a record's edit that stock was not told of: the new record; one in its middle: the old one whole"] = (
        seen[:2] == [(0, 1, True, False, True), (0, 0, False, True, True)])
    facts["GET, a record edited in its middle and the old one nowhere: all is made again, with the new one"] = (
        seen[2:] == [(0, 2, True, False, True)])             # (two saves: one for the edit in the GET before, one to make it again)


def edits(b, facts, notes, say, image, apart, posts):
    """an unsaved edit of a sound (stock's setValue) and of a pattern's settings (the object's own notice, as each setter ends)"""
    from collections import Counter
    out = {}

    def knob():                                              # command 90 SET: track 1, area 3 (FX amount), item 0, 99
        b.m.write(b.scratch + 0x400, struct.pack(">HBBBBBHB", 1, 90, 1, 0, 3, 0, 99, 0xFF))
        b.guest(b.syms["we_rx"], b.scratch + 0x400, 10, b.scratch + 0x480, 0, b.scratch + 0x4F0)
        b.call("we_poll")

    def pattern():
        at = b.proj + 17_428 + 2_388 * 2
        live = ER.LIVE + 28 + 122_478 * 2 + 122_176 + 8      # (its settings, 298 B: 0x400ddcc8 saves them)
        b.m.write(live, bytes([b.m.read(live, 1)[0] ^ 1]))
        b.guest(b.words(b.words(at, 1)[0] + 16, 1)[0], at, 0)
    for name, edit in (("a sound's knob", knob), ("a pattern", pattern)):
        b.worker()
        posts.clear()
        was = image()
        edit()
        now = image()
        ran = b.worker()
        out[name] = {"bytes changed at once": apart(was, now), "jobs": dict(Counter(posts)), "by the jobs": apart(now, image()), "run": ran}
    notes["an unsaved edit and the working image"] = out
    say("edits", out)
    facts["an unsaved edit reaches the working image at once or by its own job, without a pattern change or a SAVE"] = all(
        v["bytes changed at once"] + v["by the jobs"] > 0 for v in out.values())


def arrived(b, facts, notes, say, whole, want):
    """the first DN2's project on this one"""
    from dnfw.recall import trailer as T
    frame, rest = T.split(whole)
    records = [r.hash for r in T.parse(rest, frame).records]
    b.forget_cells(whole)                                    # (the two emulated DN2s gave their projects one random id)
    missing = b.u32("wish_missing")
    had = b.cells_of(records)
    table = {e[:8] for _, e in b.table()}
    known = sum(struct.pack(">II", *h) in table for h in records)
    facts["before: none of the first DN2's records is on this +Drive or in its RAM"] = not had and not known
    b.call("tn_set", 4, 1, 0x00F0)                           # an edit of A under two seconds old when the recall comes
    b.passes(2)
    mine = {p: b.slot_sectors(p) for p in (5, 7)}
    o = b.send(whole)
    now = b.live()
    there, n, wrong = b.fields_there()
    notes["SET of the first DN2's project"] = {**short(o), "now": now, "fields": (there, n, wrong),
                                               "links without a record": b.u32("wish_missing") - missing}
    say("SET", notes["SET of the first DN2's project"])
    facts["SET on another DN2: every record of the trailer taken, none looked for on the +Drive"] = (
        o["given"] >= len(records) and b.u32("wish_missing") == missing and not b.u32("wish_wants"))
    facts["SET: every sound, kit, pattern, song and pool field of the first DN2 was looked at"] = n == 12
    facts["SET: routes, ENV2, LFO depths, FILTER 2, kits, pattern, song and pool records are live, every field"] = (
        there == n and all_are(now, "G", INSIDE))
    facts["SET: inserts, tuning and PERFORM are the recalled project's"] = all_are(now, "G", OUTSIDE)
    facts["SET: stock's state as after its own recall, no fault, every block given back"] = (
        o["state"] == 2 and now["slot"] == -1 and not o["faults"] and not o["held"] and not o["trc_state"])
    EW.arrived(b, o, facts, notes)
    kept = {p: b.slot_sectors(p) for p in (5, 7)}
    facts["SET: the edit of A under two seconds old went into A's own record, A's and B's others are untouched"] = (
        kept[5] == mine[5] and b.records(7)["tuning"].startswith("other (4, 1, 240") and kept[7]["others"] == mine[7]["others"])
    notes["samples back from the library"] = b.library_back()
    say("samples back from the library", notes["samples back from the library"])
    notes["jobs of stock's worker after a recall"] = b.worker()
    again = b.get()
    (b.out_dir / "again.bin").write_bytes(again)
    EW.sent(b, again, facts, notes, say, "the next GET, on the other DN2")
    f2, r2 = T.split(again)
    t1, t2 = T.parse(rest, frame), T.parse(r2, f2)
    p1, p2 = T.wishes(t1), T.wishes(t2)
    s1, s2 = ({x.slot: x for x in T.read_samples(p[T.SAMPLES])} for p in (p1, p2))
    same = {tag: p1.get(tag) == p2.get(tag) for tag in (T.INSERTS, T.SEND2, T.TUNING, T.PERFORM, T.FOLDERS)}
    images = [marked(ER.lz4_unpack(f), bytes(16)) for f in (frame, f2)]
    notes["the next GET"] = {"parts the same": same, "records the same": t1.section(1) == t2.section(1),
                             "image bytes that differ": sum(x != y for x, y in zip(*images, strict=True)),
                             "samples": [(x.slot, x.name, x.long_name, hex(x.library)) for x in s2.values()]}
    say("the next GET", notes["the next GET"])
    facts["the next GET of this DN2 sends the same records, inserts, send page 2, tuning, PERFORM and folder names"] = (
        all(same.values()) and t1.section(1) == t2.section(1)
        and notes["the next GET"]["image bytes that differ"] <= 4)       # (stock's own random id)

    def as_sent(x):
        return x.entry[1:], x.total, x.library, x.name, x.long_name, x.folder, x.slices
    facts["the samples this library has are back in their slots, bank B's too, their frames checked"] = all(
        k in s2 and as_sent(s1[k]) == as_sent(s2[k]) for k in (1, 128))
    facts["the ones it has not: the loaded sample stays, an empty slot stays empty, and the screen counts them"] = (
        s2[0].name == want["kept"] and sorted(s2) == [0, 1, 128] and o["says"] == [SAMPLES_SAID])


def saves(b, facts, notes, say, whole):
    """a SAVE between the recall and the next UI pass, one after it; then power-off, and that project loaded"""
    from dnfw.recall import trailer as T
    frame, rest = T.split(whole)
    records = [r.hash for r in T.parse(rest, frame).records]
    want = {"inserts": "G", "send page 2": "G", "tuning": "G", "PERFORM": "G"}

    def right(p):
        r = b.records(p)
        return {k: r[k] for k in want} == want and r["owner"] == p
    b.put_back()
    b.send(whole, ui=False)
    b.stock(ER.SAVE, b.proj, 10, b.scratch)                  # stock's own task was faster than the UI
    b.ui()
    b.jobs()
    b.stock(ER.SAVE, b.proj, 9, b.scratch)
    b.settle()
    notes["SAVE before the UI pass, into 10"], notes["SAVE into 9"] = b.records(10), b.records(9)
    notes["cells filed by then"] = b.cells_of(records), len(records)
    say("SAVEs", notes["SAVE before the UI pass, into 10"], notes["SAVE into 9"], notes["cells filed by then"])
    facts["a SAVE before the UI pass writes the recalled values, not the old project's"] = right(10)
    facts["a SAVE after it as well, every record in its cell"] = right(9) and b.cells_of(records) == len(records)
    facts["A's own slot keeps A's values"] = b.records(7)["inserts"] == b.records(7)["PERFORM"] == "A"
    b.block(True)
    b.power_on(bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES)), b.fresh_table())
    b.stock(ER.LOAD, b.proj, 7, b.scratch)
    b.settle()
    a = b.live()
    b.stock(ER.LOAD, b.proj, 9, b.scratch)
    b.settle()
    b.block(False)
    now = b.live()
    there, n, wrong = b.fields_there()
    notes["power-off, LOAD A, LOAD 9"] = {"A": a, "9": now, "fields": (there, n, wrong)}
    say("power-off, LOAD 9", notes["power-off, LOAD A, LOAD 9"])
    facts["after a power-off the saved project loads whole from this +Drive"] = all_are(now, "G", INSIDE + OUTSIDE) and there == n
    facts["and A with A's own values"] = all_are(a, "A", INSIDE + ("inserts", "PERFORM"))


def losses(b, facts, notes, say, whole):
    """no SAVE: what a power-off takes, right after stock has written its slot 128 and three seconds later: nothing"""
    for name, wait in (("at once", False), ("three seconds later", True)):
        b.put_back()
        b.forget_cells(whole)
        b.send(whole, ui=False)
        b.passes(1)
        b.stock(ER.SAVE_SLOT, b.proj, 128, b.scratch)
        b.stock(ER.SERIALISE, ER.WORK_IMAGE, ER.LIVE, 0, 0xFFFFFFFF, b.scratch)
        if wait:
            b.ui()
        work = bytes(b.m.read(ER.WORK_IMAGE, ER.IMAGE_BYTES))
        b.block(True)
        b.power_on(work, b.fresh_table())
        b.block(False)
        now = b.live()
        there, n, wrong = b.fields_there()
        notes[f"power-off {name}"] = {"now": now, "fields": (there, n, wrong), "record 128": b.records(128)}
        say(f"power-off {name}", notes[f"power-off {name}"])
        facts[f"power-off {name}, without a SAVE: records, inserts, send page 2, tuning and PERFORM are all there"] = (
            all_are(now, "G", INSIDE + OUTSIDE) and not wrong and b.records(128)["send page 2"] == "G")


def others(b, facts, notes, say, frame, rest, image):
    """sections of firmwares this build does not know; an image that says its project had nothing of ours"""
    from dnfw.recall import trailer as T
    sections = list(T.parse(rest, frame).sections)
    more = [T.Section(2, b"between ours"), T.Section(77, bytes(range(200)))]
    mine = sorted([*sections, *more], key=lambda s: s.number)
    body = T.build(mine, b"")[T.HEAD:]
    f = packed(marked(image, T.mark(T.FOLLOWS, zlib.crc32(body))))
    b.put_back()
    o = b.send(f + T.build(mine, f))
    back = b.get()
    t = T.parse(*reversed(T.split(back)))
    got = {s.number: (s.data, s.flags) for s in t.sections}
    notes["other firmwares' sections"] = {**short(o), "then": sorted(got)}
    say("other sections", notes["other firmwares' sections"])
    facts["sections of other firmwares: the rest is recalled without a question, the next GET has them again"] = (
        "PART NOT SUPPORTED" not in o["says"] and all(got.get(s.number) == (s.data, s.flags) for s in more)
        and all_are(b.live(), "G", INSIDE + OUTSIDE))
    b.put_back()
    o = b.send(packed(marked(image, T.mark(0, 0))))
    now = b.live()
    notes["a project that had nothing of ours"] = {**short(o), "now": now}
    say("nothing of ours", notes["a project that had nothing of ours"])
    facts["an image whose mark says there was nothing of ours: inserts off, 12-TET, PERFORM empty, no samples, nothing said"] = (
        (now["inserts"], now["tuning"], now["PERFORM"], now["samples"], o["says"]) == ("off", "12-TET", "empty", {}, []))


def cost(b, notes, say):
    """instructions our code adds to a UI pass without a recall"""
    from dnfw.mods import waverider as W          # (local: the harness sets the path first)
    count = [0]

    def on_code(*_):
        count[0] += 1
    hs = [b.uc.hook_add(b.CODE, on_code, begin=lo, end=hi) for lo, hi in W.c_code_ranges(b.layout)]   # (cfcold) both
    b.call("trc_poll")
    idle = count[0]
    for h in hs:
        b.uc.hook_del(h)
    notes["instructions of trc_poll in a UI pass without a recall"] = idle
    say("trc_poll idle", idle, "instructions")


def run_case(case, cx, facts, notes, say):
    """from emu_recall.run: this DN2's two projects saved, its A live"""
    import emu_recall_ask
    import emu_recall_box
    import emu_recall_new
    import emu_recall_power

    from dnfw.recall import trailer as T
    out = pathlib.Path(cx["out"])
    whole = pathlib.Path(os.environ.get("RECALL_GET", out.parent / "case_get" / "get.bin")).read_bytes()
    PROJECTS["G"] = {**FIRST, "slot": 99}
    cx["jobs"]()
    b = Set({**cx, "out_dir": out})
    b.block(False)
    EW.lamps(b.m, b.syms, EW.OTHER_DN2)                      # (the first DN2's lamps, one fewer and in another order)
    frame, rest = T.split(whole)
    image = ER.lz4_unpack(frame)
    parts = {"arrived": lambda: (cost(b, notes, say), arrived(b, facts, notes, say, whole, {"kept": "PAD"})),
             "wide": lambda: EW.wide(b, facts, notes, say, whole),
             "saves": lambda: saves(b, facts, notes, say, whole), "losses": lambda: losses(b, facts, notes, say, whole),
             "writes": lambda: own_writes(b, facts, notes, say, frame, rest, image),
             "image": lambda: image_lag(b, facts, notes, say, whole), "others": lambda: others(b, facts, notes, say, frame, rest, image),
             "refusals": lambda: refusals(b, facts, notes, say, frame, rest, image),
             "power": lambda: emu_recall_power.power(b, facts, notes, say, frame, rest, image),
             "new": lambda: emu_recall_new.new(b, facts, notes, say),
             "ask": lambda: emu_recall_ask.ask(b, facts, notes, say, frame, rest, image),
             "ends": lambda: emu_recall_ask.ends(b, facts, notes, say, frame, rest, image),
             "box": lambda: emu_recall_box.box(b, facts, notes, say, frame, rest, image)}
    for name in os.environ.get("RECALL_PART", ",".join(parts)).split(","):
        parts[name]()
    (out / f"{case}.json").write_text(json.dumps({"facts": facts, "notes": notes}, indent=1, default=str))
