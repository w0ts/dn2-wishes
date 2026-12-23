"""MATRIX EDIT (command 88) in the simulator: the firmware's wire and rules (csrc/matrix/mxedit.c, routes.c) over a model of
sixteen tracks' routes, so a host (the Mac app, the tools) can be written and tested without a unit. A MODEL: every slot
1..100 is a destination every source is offered (but an LFO's own controls), the stock lists are not modelled; the edits are
applied at the next request (the unit's next UI pass), at most four at a time, and a track's LIST is "ask again" (status 5)
the first time it is asked, as the unit's snapshot is made by the UI pass. tests/test_mxedit.py holds the rules here to the
firmware's (test/test_mxedit_c.py runs the C itself).

Faults (ChannelSim.faults): `no_mx` (a build without command 88: status 2).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from . import mxedit as M
from . import protocol as P

POOL, HEARD, ENV, RECORD, QUEUE, PER_PASS = 11, 8, 4, 16, 8, 4
E2_LO, E2_HI = 0xE0, 0xE8


def offered(src: int, dest: int) -> bool:
    """the model's destinations (routes.c mxr_dest_ok, without stock's lists): a slot 1..100 (an LFO control from an
    LFO, never its own), an insert knob, FILTER 2's places 0xCF..0xDA, SPREAD, ENV2's knobs (not from ENV2)"""
    if 1 <= dest <= 24:
        return src < 3 and (dest - 1) // 8 != src
    return (25 <= dest <= 100 or 0xC0 <= dest <= 0xCD or 0xCF <= dest <= 0xDA or dest == 0xDC
            or (E2_LO <= dest < E2_HI and src != 4))


@dataclass
class Track:
    first: dict = field(default_factory=dict)      # LFO l -> [dest, depth, muted]
    record: list = field(default_factory=list)     # [src, dest, depth, muted]
    gen: int = 0
    midi: bool = False

    def find(self, src: int, dest: int):
        if src < 3 and src in self.first and self.first[src][0] == dest:
            return "first", self.first[src]
        for r in self.record:
            if r[0] == src and r[1] == dest:
                return "rec", r
        return None, None

    def counts(self) -> tuple[int, int, int, int]:
        lfo = sum(1 for r in self.record if r[0] < 3)
        e1 = sum(1 for r in self.record if r[0] == 3)
        return len(self.first) + lfo, lfo, e1, sum(1 for r in self.record if r[0] == 4)

    def settle(self, l: int) -> None:
        """an LFO with its DEST free takes its next record route into 25..100 (routes.c mxr_settle)"""
        if l > 2 or l in self.first:
            return
        for r in self.record:
            if r[0] == l and 25 <= r[1] <= 100:
                self.record.remove(r)
                self.first[l] = [r[1], r[2], r[3]]
                return


@dataclass
class MatrixSim:
    tracks: list = field(default_factory=lambda: [Track() for _ in range(16)])
    queue: list = field(default_factory=list)
    results: list = field(default_factory=list)    # [(ticket, reason)] newest first
    ticket: int = 0
    asked: set = field(default_factory=set)
    popup: int = 0xFF                              # the track a DN2 popup is open on
    lease_until: float = 0.0
    notices: list = field(default_factory=list)    # the 89 bodies 'sent' (data after the status)
    pend: int = 0

    # --- the rules (routes.c) --------------------------------------------------------------------------------
    def add_kind(self, t: Track, src: int, dest: int) -> int | str:
        if src == 4 and E2_LO <= dest < E2_HI:
            return 4
        pool, lfo, e1, e2 = t.counts()
        if src < 3:
            if pool >= POOL:
                return 5
            if src not in t.first and dest <= 100:
                return "first"
            if 1 <= dest <= 24:
                return 3
            if lfo >= HEARD:
                return 5
        elif (e1, e2)[src - 3] >= ENV:
            return 5
        return 5 if len(t.record) >= RECORD else "rec"

    def apply(self, e: tuple) -> int:
        op, tn, src, dest, dep, on, gen = e
        t = self.tracks[tn]
        if t.midi:
            return 1
        if tn == self.popup:
            return 12
        if gen != M.MX_NO_CHECK and gen != t.gen:
            return 13
        where, r = t.find(src, dest)
        if op == M.MX_ADD:
            if not offered(src, dest):
                return 4 if src == 4 and E2_LO <= dest < E2_HI else 2
            if where:
                return 6
            k = self.add_kind(t, src, dest)
            if k == "first":
                t.first[src] = [dest, dep, False]
            elif k == "rec":
                t.record.append([src, dest, dep, False])
            else:
                return k
        elif not where:
            return 7
        elif op == M.MX_DEPTH and dep != M.MX_NONE:
            r[2 if where == "rec" else 1] = dep
        elif op == M.MX_MUTE:
            if where == "first" and 1 <= dest <= 24:
                return 8
            r[3 if where == "rec" else 2] = bool(on)
        elif where == "first":
            del t.first[src]
        else:
            t.record.remove(r)
        t.settle(src)
        return 0

    def changed(self, tn: int) -> None:
        t = self.tracks[tn]
        t.gen = (t.gen + 1) % 255
        self.pend |= 1 << tn

    # --- the UI pass and the wire -------------------------------------------------------------------------------
    def poll(self, now: float) -> None:
        for e in self.queue[:PER_PASS]:
            tk, e = e[0], e[1:]
            why = self.apply(e)
            self.results = [(tk, why)] + self.results[:7]
            if why == 0:
                self.changed(e[1])
        del self.queue[:PER_PASS]
        if self.pend and now < self.lease_until:
            self.notices.append(bytes([M.MX_VERSION, self.pend >> 8, self.pend & 0xFF]) + bytes(t.gen for t in self.tracks))
            self.pend = 0

    def listing(self, tn: int) -> bytes:
        t = self.tracks[tn]
        pool, lfo, e1, e2 = t.counts()
        routes, heard = [], {0: 0, 3: 0, 4: 0}
        for l in sorted(t.first):
            d, dep, mu = t.first[l]
            routes.append(M.MxRoute(l, d, dep, mu, True))
        for s, d, dep, mu in t.record:
            k = 0 if s < 3 else s
            heard[k] += 1
            routes.append(M.MxRoute(s, d, dep, mu, False, heard[k] > (HEARD if s < 3 else ENV)))
        flags = (M.MX_FLAGS["not_editable"] if t.midi else 0) | (M.MX_FLAGS["popup"] if tn == self.popup else 0)
        res = tuple(self.results + [(0, 0)] * (8 - len(self.results)))
        return M.mx_list_bytes(M.MxList(tn, t.gen, flags, len(self.queue), pool, lfo, e1, e2, res, tuple(routes)))

    def handle(self, ch, a: bytes) -> tuple[int, bytes]:
        now = ch.clock()
        self.poll(now)
        op = a[0] if a else 0xFF
        if op == M.MX_LIST:
            tn = a[1] if len(a) >= 2 else 0xFE
            tn = ch.page % 16 if tn == M.MX_ACTIVE else tn
            if tn > 15:
                return P.ARGS, b""
            if tn not in self.asked:
                self.asked.add(tn)
                return P.BUSY, b""
            return P.OK, self.listing(tn)
        if op == M.MX_NOTICES:
            if len(a) < 3 or int.from_bytes(a[1:3], "big") > M.MX_LEASE_MAX:
                return P.ARGS, b""
            s = int.from_bytes(a[1:3], "big")
            self.lease_until = now + s if s else 0.0
            self.pend = 0xFFFF if s else 0
            return P.OK, bytes([M.MX_VERSION, M.MX_NOTICES]) + s.to_bytes(2, "big") + bytes([1 if s else 0])
        need = {M.MX_ADD: 7, M.MX_DEPTH: 7, M.MX_MUTE: 6, M.MX_REMOVE: 5}.get(op)
        if need is None or len(a) < need:
            return P.ARGS, b""
        tn, src, dest = a[1], a[2], a[3]
        tn = ch.page % 16 if tn == M.MX_ACTIVE else tn
        dep, on, gen = M.MX_NONE, 0, a[need - 1]
        if op in (M.MX_ADD, M.MX_DEPTH):
            dep = int.from_bytes(a[4:6], "big")
        elif op == M.MX_MUTE:
            on = a[4]
        if (tn > 15 or src > 4 or not dest or on > 1 or dep > M.MX_TOP or (op == M.MX_ADD and dep == M.MX_NONE)
                or (gen > 254 and gen != M.MX_NO_CHECK)):
            return P.ARGS, b""
        if len(self.queue) >= QUEUE:
            return P.BUSY, b""
        self.ticket = self.ticket % 255 + 1
        self.queue.append((self.ticket, op, tn, src, dest, dep, on, gen))
        return P.OK, bytes([M.MX_VERSION, op, self.ticket, len(self.queue), tn])
