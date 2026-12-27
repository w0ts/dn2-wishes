"""Total Recall of a song this firmware does not support (csrc/recall/ask.c; docs/design/system/recall-records.md, section 5), and what
our own app reads (csrc/recall/host.c, section 6). The part `ask` of emu_recall_set.py's case `set`, in the paused machine: the
window is stock's own, opened by our UI pass; its answer is given through its own std::function, as its key handler does. (The
keys, stock's own tasks and the window's end on the screen: emu_recall_panel.py.)
"""

from __future__ import annotations

import struct
import zlib

import emu_recall as ER
import emu_recall_set as ES
import emu_slotchk as SC

NONE, WAITS, YES, NO, CLOSED = range(5)                     # trc_q_last
CLOSING = 48                                                # a view's byte: it goes at the next screen pass
ANSWER_FN = 92                                              # the ConfirmWindow's std::function
QUEUE = 0x44624648
CANCEL, READY, DATA = 0x03, 0x0C, 0x0B                      # the host's 50: its first byte


def song(frame, rest, image, maker=None, sections=(), types=None):
    """the first DN2's project as another firmware would have made it: MAKER (number, version, name), more SECTIONS; or as this
    build made it with TYPES on its tracks (its stamp's, what the question goes by)"""
    from dnfw.recall import trailer as T
    t = T.parse(rest, frame)
    kernel = t.sections[0]
    if maker:
        number, version, name = maker
        kernel = T.kernel_section(SC.ksec(SC.ident(number, version, "Someone", name)), t.records)
    if types is not None:
        from dnfw.multitone import mtfw
        kernel = T.kernel_section(SC.ksec(mtfw.descriptor().identity.pack(), types), t.records)
    mine = sorted([kernel, *t.sections[1:], *sections], key=lambda s: s.number)
    body = T.build(mine, b"")[T.HEAD:]
    f = ES.packed(ES.marked(image, T.mark(T.FOLLOWS, zlib.crc32(body))))
    return f + T.build(mine, f)


class Host:
    """the host's side and the window, over one DN2 (emu_recall_set.Set)"""

    def __init__(self, b):
        self.b = b
        self.line = b.syms["trc_q_line"]

    def msg(self, code):
        self.b.feed(0x50, 0, bytes([code]) + bytes(4))

    def set(self, payload, ui=3):
        """50 0b, SET 10 1d, then UI passes -> what went to the host"""
        b = self.b
        b.no_jobs()
        for seen in (b.sent, b.texts, b.news):
            seen.clear()
        if not b.m.read(b.session + 28, 1)[0]:              # (no host came yet in this snapshot)
            b.m.write(b.session + 28, b"\1")
        self.msg(DATA)
        b.inside = True
        try:
            b.feed(0x10, 0x1D, payload)
        finally:
            b.inside = False
        b.passes(ui)
        return self.states()

    def states(self):
        """the session states pushed to the host since the last look"""
        out = [d[-1] for kind, cc, d in self.b.sent if (kind, cc) == (0x30, 0x2B) and d]
        self.b.sent.clear()
        return out

    def view(self):
        """the window that is last on the screen, or 0"""
        m = self.b.m
        s = self.b.words(self.b.words(SC.MAIN_VIEW, 1)[0] + 44, 1)[0]
        node, last = self.b.words(s + 28, 1)[0], 0
        for _ in range(32):
            if node == s + 20:
                break
            v = self.b.words(node + 8, 1)[0]
            last = v if v and self.b.words(v, 1)[0] == SC.QUESTION_CLASS and not m.read(v + CLOSING, 1)[0] else last
            node = self.b.words(node, 1)[0]
        return last

    def answer(self, view, yes):
        """as the window's key handler: its invoker (functor, yes), then it closes itself"""
        fn = view + ANSWER_FN
        self.b.guest(self.b.words(fn + 12, 1)[0], fn, yes)
        self.b.guest(0x4011CB3E, view)

    def task(self):
        """stock's message task takes what waits in its queue, as its loop does (0x40133778)"""
        b, n = self.b, 0
        while b.words(QUEUE + 4, 1)[0]:
            at = b.guest(0x40001928, QUEUE)
            _, size, data = b.words(at, 3)
            b.guest(ER.OB_PARSE, b.rx, data, size)
            b.guest(0x40004EA4, at)
            n += 1
        return n

    def now(self):
        b = self.b
        return {"question": b.u32("trc_q_last"), "state": b.u32("trc_q_state"), "session": b.m.read(b.session + 28, 1)[0],
                "line": bytes(b.m.read(self.line, 23)).split(b"\0")[0].decode("latin-1"), "window": bool(self.view()),
                "copies kept": sum(n > 40_000 for at, n in b.held.items() if at), "says": list(b.texts)}


def untouched(b, before):
    return bytes(b.m.read(ER.LIVE, ER.LIVE_BYTES)) == before[0] and b.live() == before[1]


def tools(b, notes, say):
    """the host, and what both parts below do between their cases"""
    h, seen = Host(b), {}
    notes["the question"] = seen

    def fresh():
        b.put_back()
        b.worker()
        b.held.clear()
        return bytes(b.m.read(ER.LIVE, ER.LIVE_BYTES)), b.live()

    def note(name, **more):
        seen[name] = {**h.now(), **more}
        say(name, seen[name])
        return seen[name]
    return h, fresh, note


def ask(b, facts, notes, say, frame, rest, image):
    """the window and its answers: none, NO, YES, the host's cancel, a second song that is not supported"""
    h, fresh, note = tools(b, notes, say)
    other, newer = song(frame, rest, image, (9, "2.1", "Other")), song(frame, rest, image, (9, "3.4.5", "Later"))

    before = fresh()
    states = h.set(other)
    first = note("asked", states=states, untouched=untouched(b, before))
    b.passes(300)
    later = note("300 UI passes later", states=h.states(), untouched=untouched(b, before))
    facts["a song made by a firmware that is not supported: nothing loads, the DN2 asks, the host hears nothing, for as long as it takes"] = (
        all(x["line"] == "MADE WITH OTHER 2.1" and x["window"] and x["question"] == WAITS and x["session"] == 11 and x["untouched"]
            and x["copies kept"] == 1 for x in (first, later)) and states[-1:] == [11] and later["states"] == [])

    h.answer(h.view(), 0)
    b.passes(2)
    x = note("NO", states=h.states(), untouched=untouched(b, before))
    facts["NO: the DN2's project stays as it was, the host gets stock's own cancel (3, then 1), the copy is given back"] = (
        x["untouched"] and x["states"] == [3, 1] and x["question"] == NO and not x["window"] and not x["copies kept"])

    before = fresh()
    h.set(other)
    h.answer(h.view(), 1)
    b.passes(1)
    posted = b.words(QUEUE + 4, 1)[0]
    taken = h.task()
    b.ui()
    there, n, wrong = b.fields_there()
    x = note("YES", states=h.states(), posted=posted, taken=taken, fields=(there, n, wrong), now=b.live())
    facts["YES: stock's own task loads the kept message, the host gets state 2, every record and value is live"] = (
        (posted, taken) == (1, 1) and x["states"] == [2] and there == n and ES.all_are(x["now"], "G", ES.INSIDE + ES.OUTSIDE)
        and x["question"] == YES and not x["copies kept"] and x["says"] == ["2 SAMPLES MISSING"])

    before = fresh()
    h.set(other)
    old = h.view()
    h.msg(CANCEL)
    b.passes(2)
    x = note("the host cancels", states=h.states(), untouched=untouched(b, before))
    h.b.guest(b.words(old + ANSWER_FN + 12, 1)[0], old + ANSWER_FN, 1)
    b.passes(2)
    late = note("YES after that", waits=b.words(QUEUE + 4, 1)[0], untouched=untouched(b, before))
    facts["the host cancels: the window closes, nothing loads, and a late YES does nothing"] = (
        x["untouched"] and not x["window"] and x["question"] == CLOSED and not x["copies kept"] and x["states"] == [3, 1]
        and late["untouched"] and not late["waits"] and late["question"] == CLOSED)

    before = fresh()
    h.set(other)
    old = h.view()
    h.set(newer)
    x = note("a second SET while it is open", new_window=h.view() not in (0, old), old_closing=b.m.read(old + CLOSING, 1)[0],
             untouched=untouched(b, before))
    b.guest(b.words(old + ANSWER_FN + 12, 1)[0], old + ANSWER_FN, 1)
    b.passes(2)
    still = note("YES on the old window", waits=b.words(QUEUE + 4, 1)[0])
    h.answer(h.view(), 1)
    b.passes(1)
    h.task()
    b.ui()
    y = note("YES on the new one", states=h.states(), now=b.live())
    facts["a second SET while the window is open: a window of its own takes the first one's place, only its YES counts"] = (
        x["new_window"] and x["old_closing"] == 1 and x["line"] == "MADE WITH LATER 3.4.5" and x["copies kept"] == 1 and x["untouched"]
        and still["question"] == WAITS and not still["waits"] and y["states"] == [2] and ES.all_are(y["now"], "G", ES.INSIDE))


def lamp_songs(b, facts, h, fresh, note, made):
    """(2026-12-19) songs of this build with a lamp's machine on their tracks: the build declares those types, lamp in or not"""
    fresh()
    states = h.set(made(SC.lamp_types()))
    b.ui()
    x = note("a song of this build with every lamp's machines", states=states, now=b.live())
    facts["a song of this build with lamps' machines: loaded without a question"] = (
        states[-1:] == [2] and not x["window"] and not x["copies kept"] and ES.all_are(x["now"], "G", ES.INSIDE))

    made_line = SC.made_line(bytes(b.m.read(b.syms["wish_mt_desc"] + 8, 40)))   # this build's line ("MADE WITH WISHE 2.0.1")

    def asked(name, types):
        before = fresh()
        h.set(made(types))
        y = note(name, untouched=untouched(b, before))
        h.answer(h.view(), 0)
        b.passes(2)
        h.states()
        return y["window"] and y["untouched"] and y["line"] == made_line
    facts["a song with a machine no build declares: asked"] = asked("a machine type nobody declares", (0, SC.UNDECLARED))
    at = b.syms["wish_mt_desc"]
    now = SC.undeclare(b.m, at, SC.lamp_types())
    facts["the song with lamps' machines on a build that does not declare them (as 1.1.1): asked"] = asked(
        "lamps' machines, not declared", SC.lamp_types())
    b.m.write(at, now)


def ends(b, facts, notes, say, frame, rest, image):
    """what else ends it: a supported song, a GET, a LOAD on the DN2; another firmware's section; no memory; then our own app"""
    from dnfw.recall import trailer as T
    h, fresh, note = tools(b, notes, say)
    other, whole = song(frame, rest, image, (9, "2.1", "Other")), frame + rest

    before = fresh()
    h.set(other)
    states = h.set(whole)
    b.ui()
    x = note("a supported song while it is open", states=states, now=b.live())
    facts["a supported song while the window is open: loaded without a question, the window closes"] = (
        states[-1:] == [2] and not x["window"] and x["question"] == CLOSED and not x["copies kept"] and ES.all_are(x["now"], "G", ES.INSIDE))

    lamp_songs(b, facts, h, fresh, note, lambda types: song(frame, rest, image, types=types))

    before = fresh()
    h.set(other)
    h.msg(READY)
    b.passes(1)
    got = b.get()
    x = note("a GET while it is open", answer=len(got), untouched=untouched(b, before))
    facts["a GET while the window is open: the DN2's own project goes out, the window closes"] = (
        len(got) > 100_000 and x["untouched"] and not x["window"] and x["question"] == CLOSED and not x["copies kept"])

    before = fresh()
    h.set(other)
    b.block(True)
    b.stock(ER.LOAD, b.proj, 5, b.scratch)
    b.settle()
    b.block(False)
    x = note("LOAD of another project while it is open", states=h.states(), now=b.live())
    facts["a LOAD on the DN2 while the window is open: it closes, the host gets stock's cancel, the LOAD stands"] = (
        not x["window"] and x["question"] == CLOSED and x["states"] == [3, 1] and x["now"]["slot"] == 5 and not x["copies kept"])

    before = fresh()
    h.set(song(frame, rest, image, sections=[T.Section(77, bytes(200), T.MUST)]))
    x = note("another firmware's section that must be understood", untouched=untouched(b, before))
    facts["a section of another firmware that must be understood: asked as well"] = (
        x["line"] == "PART NOT SUPPORTED" and x["window"] and x["untouched"])
    h.answer(h.view(), 0)
    b.passes(2)
    h.states()

    b.refuse = 3                                             # (the trailer's two blocks, then the copy's)
    h.set(other)
    b.refuse = 0
    x = note("no memory for the copy", untouched=untouched(b, before), states=h.states())
    facts["no memory to keep the message: nothing loads, the screen says so, the host is told"] = (
        x["untouched"] and not x["window"] and "RECALL: NO MEMORY" in x["says"] and x["question"] == NO and not x["copies kept"]
        and x["session"] == 1)
    app(b, facts, notes, say, h, whole)


def op3(b, args=b""):
    """90 op 3 RECALL through the link's own receiver -> (status, the answer's data)"""
    rq, rp, st = b.scratch + 0x400, b.scratch + 0x480, b.scratch + 0x4F0
    b.m.write(rq, struct.pack(">HBB", 1, 90, 3) + args)
    b.m.write(st, b"\0")
    n = b.guest(b.syms["we_rx"], rq, 4 + len(args), rp, 0, st)
    return b.m.read(st, 1)[0], bytes(b.m.read(rp, n))


def told(b):
    """its answer's fields"""
    names = ("version", "op", "flags", "question", "result", "get", "missing", "edits", "records", "id", "recalls", "box", "no", "lamps", "zero")
    return dict(zip(names, struct.unpack(">6BH4I4B", op3(b)[1]), strict=True))


def app(b, facts, notes, say, h, whole):
    """90 op 3 and BUILDINFO, through the link's own receiver (its box fields: emu_recall_box.py)"""
    rq, rp, st = b.scratch + 0x400, b.scratch + 0x480, b.scratch + 0x4F0

    def read():
        return told(b)
    b.put_back()
    out = {"a saved project": read()}
    h.set(whole)
    b.ui()
    out["after a recall"] = read()
    b.call("tn_set", 4, 1, 0x00F0)
    out["after a tuning edit"] = read()
    out["with an argument too many"] = op3(b, b"\1")[0]
    b.m.write(rq, struct.pack(">HB", 2, 33))
    b.m.write(st, b"\0")
    n = b.guest(b.syms["dt_rx"], 33, rq, 3, rp, 0, st)
    was = b.words(rp + 8, 1)[0]
    b.guest(b.syms["trc_cap"], rp, n)
    out["BUILDINFO"] = {"bytes": n, "capabilities": hex(was), "with ours": hex(b.words(rp + 8, 1)[0])}
    notes["our own app"] = out
    say("our own app", out)
    a, r, e = out["a saved project"], out["after a recall"], out["after a tuning edit"]
    facts["90 op 3: no slot, the recall's result and count, a new project id; a tuning edit moves the edits; more bytes: status 2"] = (
        (a["version"], a["op"]) == (1, 3) and a["flags"] & 4 == 0 and r["flags"] & 4 == 4 and r["result"] == 1 and r["recalls"] == a["recalls"] + 1 and r["id"] != a["id"]
        and r["missing"] == 2 and e["edits"] == r["edits"] + 1 and e["id"] == r["id"] and out["with an argument too many"] == 2)
    facts["BUILDINFO: bit 15 was free, and only that bit is added"] = not was & 0x8000 and b.words(rp + 8, 1)[0] == was | 0x8000
