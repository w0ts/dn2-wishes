"""MATRIX EDIT (link command 88) and MATRIX NOTICE (89) on the emulator (csrc/matrix/mxedit.c, routes.c;
docs/design/modulation/matrix-edit.md): a host's edits applied by the UI pass through stock's own setValue and the record,
on the active track and on another one, with the popups' rules.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot livectl uses; the requests
go to mxe_rx as link.c calls it (and once as the USB host's whole SysEx frame through smp_rx), the UI passes run as the
unit's (mxe_poll in wr_poll). The routes are read back three ways: LIST, stock's DEST and DEP cells of the sound
(mxr_stock: the cells stock's evaluator reads), and the LFO pool's count.

    list       LIST before the first UI pass: status 5 (ask again); after it: version 1, the layout's length
    first      ADD LFO1 -> a sound parameter on the active track: queued (a ticket), applied at the next pass: DEST = the
               slot, DEP = the depth (stock's cells), LIST shows it as the first route
    record     ADD LFO1 -> a second slot: the record's (LIST), DEST unchanged
    other      ADD LFO2 -> a slot on ANOTHER track (not the UI's): its DEST and DEP set through stock's setValue
    depth      DEPTH of both routes; MUTE the record's (LIST's MUTED) and the first (the mark: DEST kept)
    promote    REMOVE the first route: the LFO's record route moves into DEST and DEP (the first route), the record empties
    refusals   a destination not offered (FILTER 2's TYPE 0xCE): reason 2; ENV2 into its own knob: 4; an LFO control while DEST
               is in use: 3; the ninth LFO route of the record: 5; a stale generation: 13; bad arguments: status 2
    notice     NOTICES on: an 89 push with every track's generation; a DEST changed by stock's setValue (not by us) moves
               that track's generation and sends one more 89, not before 200 ms; NOTICES off: none
    smp_rx     LIST as the USB host's frame through link.c smp_rx: reply 0xD8, status 0

Usage (bench): python -u scripts/emu_mx_edit.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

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

L1 = importlib.import_module("emu_live_ctl")
L8 = importlib.import_module("emu_live_ctl8")
FRAMES, SCRATCH = L1.FRAMES, L1.SCRATCH
UI_TRACK = 0x42432A6C
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01])
DEST_REC, DEP_REC = (78, 88, 98), (83, 93, 103)
NONE = 0x4000
FIRST, MUTED = 0x40, 0x80


class Checks:
    def __init__(self) -> None:
        self.rows: list[dict] = []
        self.fails: list[str] = []

    def expect(self, label: str, cond: bool, detail: str = "") -> None:
        self.rows.append({"label": label, "ok": bool(cond), "detail": detail})
        print(f"  {'ok  ' if cond else 'FAIL'} {label} {detail}", flush=True)
        if not cond:
            self.fails.append(f"{label} {detail}".strip())


class Host:
    """command 88 as link.c calls mxe_rx, and the UI passes"""

    def __init__(self, r) -> None:
        self.r, self.c, self.lay = r, r.c, r.lay

    def rx(self, op: int, args: bytes = b"") -> tuple[int, bytes]:
        c = self.c
        rq = bytes([0x12, 0x34, 88, op]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        n, _pc = c.call(self.lay["mxe_rx"], SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, n & 0xFFFF)
        return out[3], bytes(out[4:])

    def passes(self, n: int = 6) -> None:
        self.c.periods(n)

    def fn(self, name: str, *args: int) -> int:
        return self.c.call(self.lay[name], *args)[0] & 0xFFFFFFFF

    def listed(self, t: int) -> dict:
        st, d = self.rx(0, bytes([t]))
        for _ in range(4):
            if st != 5:
                break
            self.passes()
            st, d = self.rx(0, bytes([t]))
        if st != 0 or len(d) < 27:
            return {"status": st, "len": len(d), "routes": [], "results": [], "gen": -1, "flags": 0, "pool": -1, "lfo": -1}
        n = d[26]
        return {"status": st, "len": len(d), "n": n, "ver": d[0], "op": d[1], "track": d[2], "gen": d[3], "flags": d[4],
                "queued": d[5], "pool": d[6], "lfo": d[7], "env1": d[8], "env2": d[9],
                "results": [(d[10 + 2 * k], d[11 + 2 * k]) for k in range(8)],
                "routes": [struct.unpack(">BBH", d[27 + 4 * k:31 + 4 * k]) for k in range(n)]}

    def edit(self, op: int, t: int, src: int, dest: int, *rest: int) -> tuple[int, int]:
        """-> (status, ticket); the ticket's result after the next passes is result()"""
        st, d = self.rx(op, bytes([t, src, dest, *rest]))
        return st, (d[2] if st == 0 and len(d) >= 5 else 0)

    def result(self, t: int, ticket: int) -> int:
        self.passes()
        for tk, why in self.listed(t)["results"]:
            if tk == ticket:
                return why
        return -1

    def dest(self, t: int, l: int) -> int:
        return self.fn("mxr_stock", t, DEST_REC[l]) >> 8

    def dep(self, t: int, l: int) -> int:
        return self.fn("mxr_stock", t, DEP_REC[l])


def be(v: int) -> tuple[int, int]:
    return v >> 8 & 0xFF, v & 0xFF


def pick(h: Host, t: int, src: int, n: int, avoid: tuple[int, ...] = ()) -> list[int]:
    """N sound-parameter slots (25..100) MATRIX EDIT offers SRC on track T, free of any route"""
    used = {d for _s, d, _v in h.listed(t)["routes"]} | set(avoid)
    out = [d for d in range(25, 101) if d not in used and h.fn("mxr_dest_ok", t, src, d) == 0]
    return out[:n]


def clean(h: Host, t: int) -> None:
    """every route of ours on track T removed (REMOVE, as a host would)"""
    for _ in range(3):
        rts = h.listed(t)["routes"]
        if not rts:
            return
        for s, d, _v in rts:
            h.edit(4, t, s & 7, d, 0xFF)
        h.passes(12)


def run_first_record(h: Host, k: Checks, T: int) -> tuple[int, int]:
    L0 = h.listed(T)
    k.expect("LIST: version 1, track, 27 + 4 n bytes", L0.get("ver") == 1 and L0.get("track") == T
             and L0["len"] == 27 + 4 * L0.get("n", -1), f"{ {x: L0.get(x) for x in ('status', 'ver', 'track', 'len', 'n')} }")
    clean(h, T)
    a, b = pick(h, T, 0, 2)
    st, tk = h.edit(1, T, 0, a, *be(0x6000), 0xFF)
    k.expect("ADD first route: queued with a ticket", st == 0 and tk != 0, f"status {st}, ticket {tk}")
    why = h.result(T, tk)
    k.expect("ADD first route: done; DEST and DEP are stock's cells", why == 0 and h.dest(T, 0) == a,
             f"reason {why}, DEST {h.dest(T, 0)} (want {a}), DEP {h.dep(T, 0):#06x}")
    rts = h.listed(T)["routes"]
    k.expect("LIST: the first route", (FIRST | 0, a, 0x6000) in rts, f"{rts}")
    st, tk = h.edit(1, T, 0, b, *be(0x5000), 0xFF)
    why = h.result(T, tk)
    L = h.listed(T)
    k.expect("ADD second route: the record's, DEST unchanged", why == 0 and (0, b, 0x5000) in L["routes"] and h.dest(T, 0) == a,
             f"reason {why}, routes {L['routes']}, pool {L['pool']}")
    return a, b


def run_other(h: Host, k: Checks, T: int) -> None:
    others = [t for t in range(16) if t != T and not h.listed(t)["flags"] & 2]
    if not others:
        k.expect("another editable track", False, "none in this snapshot")
        return
    t2 = others[0]
    clean(h, t2)
    (d,) = pick(h, t2, 1, 1)
    st, tk = h.edit(1, t2, 1, d, *be(0x3000), 0xFF)
    why = h.result(t2, tk)
    k.expect(f"ADD on track {t2 + 1} (not the UI's): stock's setValue set its DEST and DEP", why == 0 and h.dest(t2, 1) == d,
             f"reason {why}, DEST {h.dest(t2, 1)} (want {d}), DEP {h.dep(t2, 1):#06x}")
    st, tk = h.edit(4, t2, 1, d, 0xFF)
    why = h.result(t2, tk)
    k.expect(f"REMOVE on track {t2 + 1}: DEST 0", why == 0 and h.dest(t2, 1) == 0, f"reason {why}, DEST {h.dest(t2, 1)}")


def run_depth_mute_promote(h: Host, k: Checks, T: int, a: int, b: int) -> None:
    st, tk = h.edit(2, T, 0, a, *be(0x4800), 0xFF)
    why = h.result(T, tk)
    st, tk2 = h.edit(2, T, 0, b, *be(0x3800), 0xFF)
    why2 = h.result(T, tk2)
    rts = h.listed(T)["routes"]
    k.expect("DEPTH of both routes", why == 0 and why2 == 0 and (FIRST, a, 0x4800) in rts and (0, b, 0x3800) in rts, f"{rts}")
    st, tk = h.edit(3, T, 0, b, 1, 0xFF)
    why = h.result(T, tk)
    rts = h.listed(T)["routes"]
    k.expect("MUTE the record's route", why == 0 and (MUTED, b, 0x3800) in rts, f"reason {why}, {rts}")
    st, tk = h.edit(3, T, 0, a, 1, 0xFF)
    why = h.result(T, tk)
    rts = h.listed(T)["routes"]
    k.expect("MUTE the first route: the mark, DEST kept", why == 0 and (FIRST | MUTED, a, 0x4800) in rts and h.dest(T, 0) == a,
             f"reason {why}, {rts}")
    for s in (b, a):
        h.edit(3, T, 0, s, 0, 0xFF)
    h.passes(12)
    st, tk = h.edit(4, T, 0, a, 0xFF)
    why = h.result(T, tk)
    L = h.listed(T)
    k.expect("REMOVE the first route: the record's route promoted into DEST and DEP", why == 0 and h.dest(T, 0) == b
             and (FIRST, b, 0x3800) in L["routes"] and not [r for r in L["routes"] if not r[0] & FIRST],
             f"reason {why}, DEST {h.dest(T, 0)} (want {b}), DEP {h.dep(T, 0):#06x}, {L['routes']}")


def run_refusals(h: Host, k: Checks, T: int) -> None:
    for label, src, dest, want in (("FILTER 2's TYPE (0xCE) not offered", 0, 0xCE, 2), ("ENV2 into its own knob", 4, 0xE1, 4)):
        st, tk = h.edit(1, T, src, dest, *be(0x5000), 0xFF)
        why = h.result(T, tk)
        k.expect(f"refused: {label}", why == want, f"status {st}, reason {why} (want {want})")
    clean(h, T)
    slots = pick(h, T, 0, 10)
    st, tk = h.edit(1, T, 0, slots[0], *be(0x5000), 0xFF)
    h.result(T, tk)
    want = 3 if h.fn("mxr_dest_ok", T, 0, 9) == 0 else 2                # LFO2's RATE: on LFO1's list, or not offered
    st, tk = h.edit(1, T, 0, 9, *be(0x5000), 0xFF)
    why = h.result(T, tk)
    k.expect("refused: an LFO control while LFO1's DEST is in use", why == want, f"reason {why} (want {want})")
    whys = []
    for d in slots[1:10]:
        st, tk = h.edit(1, T, 0, d, *be(0x5000), 0xFF)
        whys.append(h.result(T, tk))
    k.expect("the 8 heard: eight record routes, the ninth FULL", whys[:8] == [0] * 8 and whys[8:] == [5], f"{whys}")
    clean(h, T)
    g = h.listed(T)["gen"]
    d1, d2 = pick(h, T, 3, 2)
    h.fn("mxr_add", T, 3, d1, 0x5000)                         # a change made by another (the popups' own call)
    h.passes()
    st, tk = h.edit(1, T, 3, d2, *be(0x5000), g)
    why = h.result(T, tk)
    k.expect("refused: a stale generation", why == 13, f"reason {why}")
    for label, args in (("source 5", bytes([T, 5, 40, 0x50, 0, 0xFF])), ("track 16", bytes([16, 0, 40, 0x50, 0, 0xFF])),
                        ("ADD at no depth", bytes([T, 0, 40, 0x40, 0, 0xFF])), ("short", bytes([T, 0]))):
        st, _d = h.rx(1, args)
        k.expect(f"bad arguments ({label}): status 2", st == 2, f"status {st}")
    clean(h, T)


WATCH = ("mxe_notices", "mxe_scans", "mxe_reqs", "lc_waits", "ubx_push_skips")


def pushes(r, since: int) -> list[bytes]:
    out = []
    for sx in r.sent[since:]:
        body = L1.unpack7(bytes(sx[6:-1]))
        if len(body) >= 5 and body[2] == 0xD9:
            out.append(bytes(body))
    return out


def run_notice(h: Host, k: Checks, T: int) -> None:
    r = h.r
    n0 = len(r.sent)
    st, d = h.rx(5, bytes([0, 30]))
    k.expect("NOTICES 30 s: on", st == 0 and d[:5] == bytes([1, 5, 0, 30, 1]), f"status {st}, {d.hex()}")
    h.passes(12)
    ps = pushes(r, n0)
    k.expect("the first 89: every track, 16 generations", len(ps) == 1 and ps[0][3:7] == bytes([0, 1, 0xFF, 0xFF])
             and len(ps[0]) == 23, f"{[p.hex() for p in ps]}")
    n1 = len(r.sent)
    (d3,) = pick(h, T, 2, 1)
    seen = {n: h.c.long(h.lay[n]) for n in WATCH}
    f0, dest0 = h.c.long(FRAMES), h.dest(T, 2)
    why = h.fn("mxr_add", T, 2, d3, 0x5000)                  # LFO3's route through stock's setValue: not by a host
    for _ in range(150):                                     # a notice at most each GAP = 300 frames (200 ms): a pass
        h.passes(4)                                          # here is a frame
        if pushes(r, n1):
            break
    ps = pushes(r, n1)
    moved = {n: h.c.long(h.lay[n]) - v for n, v in seen.items()}
    k.expect("a DEST changed on the DN2: one 89 with that track's bit", len(ps) == 1 and (ps[0][5] << 8 | ps[0][6]) == 1 << T,
             f"{[p.hex() for p in ps]}; mxr_add {why}, DEST {dest0} -> {h.dest(T, 2)} (slot {d3}), "
             f"{(h.c.long(FRAMES) - f0) & 0xFFFFFFFF} frames, counters moved {moved}")
    st, _d = h.rx(5, bytes([0, 0]))
    n2 = len(r.sent)
    h.fn("mxr_remove", T, 2, d3)
    h.passes(60)
    k.expect("NOTICES off: no 89", st == 0 and not pushes(r, n2), f"status {st}, {len(pushes(r, n2))} pushes")
    clean(h, T)


def run_smp_rx(h: Host, k: Checks, T: int) -> None:
    r, c = h.r, h.c
    msg = HDR + L1.pack7(bytes([0x12, 0x34, 88, 0, T])) + b"\xF7"
    out = b""
    for _ in range(3):
        c.poke(SCRATCH, msg)
        n0 = len(r.sent)
        c.call(h.lay["smp_rx"], SCRATCH, len(msg), 2)
        if len(r.sent) > n0:
            out = L1.unpack7(bytes(r.sent[-1][6:-1]))
        if len(out) >= 4 and out[3] == 0:
            break
        h.passes()
    k.expect("smp_rx: LIST answered 0xD8, status 0", len(out) >= 4 and out[2] == 0xD8 and out[3] == 0,
             f"{bytes(out[:8]).hex()}")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.stock = False
    r = L8.Rig(a)
    h, k = Host(r), Checks()
    T = r.c.read(UI_TRACK, 1)[0] & 15
    st, _d = h.rx(0, bytes([T]))
    k.expect("LIST before the first UI pass: ask again (5)", st == 5, f"status {st}")
    a_, b_ = run_first_record(h, k, T)
    run_depth_mute_promote(h, k, T, a_, b_)
    clean(h, T)
    run_other(h, k, T)
    run_refusals(h, k, T)
    run_notice(h, k, T)
    run_smp_rx(h, k, T)
    counters = {n: h.c.long(h.lay[n]) for n in ("mxe_reqs", "mxe_queued", "mxe_applied", "mxe_notices", "mxe_waits", "mxe_scans")}
    print("counters", counters)
    rep = {"rows": k.rows, "fails": k.fails, "counters": counters}
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    for f in k.fails:
        print("FAIL", f)
    print("PASS" if not k.fails else "FAIL")
    return 1 if k.fails else 0


if __name__ == "__main__":
    sys.exit(main())
