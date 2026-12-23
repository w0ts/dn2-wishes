"""What 90 op 3 says of the missing-lamp box after a recall (csrc/msel/lmiss.c lm_told, csrc/recall/host.c;
docs/design/system/recall-records.md, section 6). The part `box` of emu_recall_set.py's case `set`, in the paused machine: its UI
passes are calls, so each state is read between two of them. (NO's reload through stock's own job queue: emu_lmiss.py, part
`recall`.)

The DN2 has none of the first DN2's lamps, so each recall of its project brings the box; with no lamp missing there is none.
"""

from __future__ import annotations

import struct

import emu_recall as ER
import emu_recall_ask as EA
import emu_recall_wide as EW

NONE, SOON, WAITS, YES, NO, CLOSED = range(6)                # recall.h LB_
STAYS, LOADS = 0, 1                                          # LN_
K_YES, K_NO = 10, 12


class Box:
    """the box's UI passes and keys over one DN2, and what the host reads between them"""

    def __init__(self, b, notes, say):
        self.b, self.screen, self.say, self.seen = b, b.scratch + 0x4000, say, {}
        notes["the box, as 90 op 3 tells it"] = self.seen

    def look(self, name):
        d = EA.told(self.b)
        self.seen[name] = {**d, "boxes": self.b.u32("lm_shown"), "reloads": self.b.u32("lm_reloads")}
        self.say(name, self.seen[name])
        return self.seen[name]

    def poll(self, dialog=0):
        b = self.b
        b.m.write(ER.NOW, struct.pack(">I", (b.words(ER.NOW, 1)[0] + 300) & 0xFFFFFFFF))     # (200 ms)
        b.passes(1)
        b.call("lc_msg_poll", self.screen, 0)
        b.call("lm_poll", self.screen, dialog)

    def opens(self):
        """passes until the box is there -> every (box, NO, lamps) the host could read before it"""
        was, before = self.b.u32("lm_shown"), set()
        for _ in range(60):
            d = EA.told(self.b)
            before.add((d["box"], d["no"], d["lamps"]))
            self.poll()
            if self.b.u32("lm_shown") != was:
                return before
        return None

    def key(self, code):
        item = bytearray(16)
        item[7], item[11] = code, EW.PRESS
        self.b.m.write(self.screen + 0x400, bytes(item))
        self.b.call("lm_key", self.screen + 0x400, self.screen)


def fields(d):
    return d["box"], d["no"], d["lamps"]


def load(b, slot):
    b.block(True)
    ok = b.stock(ER.LOAD, b.proj, slot, b.scratch)
    b.settle()
    b.block(False)
    return ok


def box(b, facts, notes, say, frame, rest, image):
    h, _, _ = EA.tools(b, notes, say)
    x, whole, soon = Box(b, notes, say), frame + rest, {(SOON, STAYS, 0)}
    other = EA.song(frame, rest, image, (9, "2.1", "Other"))
    b.put_back()
    for _ in range(45):                                      # (what this DN2's own project lacks, asked and gone)
        x.poll()
    x.key(K_YES)
    EW.lamps(b.m, b.syms, ())
    start = x.look("before")
    n = start["recalls"]                                     # (other parts may have recalled before this one)
    facts["op 3 before the first recall, a LOAD's box answered: no box; after one: nothing that still waits"] = (
        start["box"] not in (SOON, WAITS) if n else fields(start) == (NONE, STAYS, 0))

    h.set(whole, ui=0)
    first = x.look("the SET just loaded, no UI pass yet")
    b.ui()
    live = x.look("our values live")
    before = x.opens()
    up = x.look("the box opens")
    facts["a recall without its lamps: \"not known yet\" from the count's first move until the box opens, never \"none\""] = (
        first["recalls"] == n + 1 and fields(first) == fields(live) == (SOON, STAYS, 0) and live["flags"] & 2 == 0 and before == soon)
    facts["the box is open: it waits, NO would load the project before, the genies counted, the first 24 bytes as ever"] = (
        fields(up) == (WAITS, LOADS, b.u32("lm_n")) and up["lamps"] > 0 and up["zero"] == 0 and len(EA.op3(b)[1]) == 28
        and {k: up[k] for k in ("version", "op", "flags", "question", "result", "recalls", "id")}
        == {k: live[k] for k in ("version", "op", "flags", "question", "result", "recalls", "id")})

    h.msg(EA.CANCEL)
    b.m.write(b.session + 28, b"\0")
    for _ in range(20):
        x.poll()
    gone = x.look("the host is gone")
    facts["the host gone while the box waits: it goes on waiting, and says so to the next host"] = fields(gone) == fields(up)

    h.set(other)
    x.poll(dialog=1)
    asked = x.look("a song that is not supported comes, the box under its window")
    h.answer(h.view(), 0)
    b.passes(2)
    x.poll()
    refused = x.look("NO to that song")
    facts["the window of a song that is not supported: its own byte, the box's state and recall as they were"] = (
        asked["question"] == EA.WAITS and refused["question"] == EA.NO and fields(asked) == fields(refused) == fields(up)
        and asked["recalls"] == refused["recalls"] == n + 1)

    h.set(whole, ui=0)
    second = x.look("the next recall, the first one's box still open")
    b.ui()
    before = x.opens()
    up2 = x.look("the second recall's box")
    facts["a box still open when the next recall comes: the answer is the new recall's at once, then its own box"] = (
        second["recalls"] == up2["recalls"] == n + 2 and fields(second) == (SOON, STAYS, 0) and before == soon
        and fields(up2) == (WAITS, STAYS, up["lamps"]) and up2["boxes"] == up["boxes"] + 1)
    x.key(K_NO)
    x.poll()
    stays = x.look("NO, the project before in no slot")
    facts["NO with nothing to go back to: NO, the recalled project stays"] = (
        fields(stays) == (NO, STAYS, up["lamps"]) and stays["id"] == up2["id"] and stays["reloads"] == up2["reloads"])

    b.stock(ER.SAVE, b.proj, 11, b.scratch)
    b.settle()
    load(b, 11)
    during = x.look("a LOAD")
    before = x.opens()
    loads = x.look("the LOAD's box")
    x.key(K_YES)
    x.poll()
    after = x.look("YES to the LOAD's box")
    facts["a LOAD's own box is never told as a recall's: the last recall's answer stays"] = (
        bool(before) and loads["boxes"] == stays["boxes"] + 1 and all(fields(d) == fields(stays) and d["recalls"] == n + 2 for d in (during, loads, after))
        and after["id"] != stays["id"])

    h.set(whole, ui=0)
    b.ui()
    x.opens()
    x.key(K_YES)
    yes = x.look("YES")
    for _ in range(45):
        x.poll()
    still = x.look("YES, nine seconds later")
    facts["YES: told, and it stays told"] = fields(yes) == fields(still) == (YES, STAYS, up["lamps"]) and yes["recalls"] == n + 3 and still["id"] == yes["id"]

    h.set(whole, ui=0)
    b.ui()
    x.opens()
    load(b, 7)
    x.poll()
    closed = x.look("a LOAD while the box waits")
    facts["a LOAD while a recall's box waits: closed without an answer"] = fields(closed) == (CLOSED, STAYS, 0) and closed["recalls"] == n + 4

    nothing_missing(b, facts, x, h, whole, n + 6)


def nothing_missing(b, facts, x, h, whole, count):
    """a recall with nothing missing: every wide sound of the live project taken off its machine first, and that one sent back"""
    h.set(whole, ui=0)
    b.ui()
    x.opens()
    x.key(K_YES)
    for t in range(16):
        at = ER.KIT0 + ER.SOUND0 + ER.SOUND * t
        b.guest(b.syms["wish_drop"], at)
        b.m.write(at + ER.TYPE, b"\0")
    b.m.write(b.syms["ins_sel"], bytes(32))
    b.m.write(b.syms["fxs_pick"], bytes(48))
    b.passes(3)
    h.msg(EA.READY)
    mine = b.get()
    boxes = b.u32("lm_shown")
    h.set(mine, ui=0)
    b.ui()
    first = x.look("a project with nothing missing")
    for _ in range(45):
        x.poll()
    last = x.look("and nine seconds later")
    facts["a recall with nothing missing: \"not known yet\", then \"none\", and no box"] = (
        fields(first) == (SOON, STAYS, 0) and fields(last) == (NONE, STAYS, 0) and first["recalls"] == last["recalls"] == count
        and b.u32("lm_shown") == boxes)
