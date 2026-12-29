"""WISHES EDIT (link command 90) and WISHES NOTICE (91) on the emulator (csrc/livectl/wedit.c and the pages' own setters:
env2_page.c env2_host_set, fxs.c fxs_host_pick, ins.c ins_host_set, fxp.c fxp_host_set, stock's setValue;
docs/design/live-control/wishes-edit.md): a host's edits applied by the UI pass, for every area, with the refusals.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot livectl uses (as mxedit). The
requests go to we_rx as link.c calls it (and once as the USB host's whole frame through smp_rx). A SET is applied by the UI
pass (we_poll in wr_poll); where the check must see the screen marked for a redraw before wr_poll clears it, the step calls
we_poll itself right after the request. Each value is read back two ways: READ (90 op 0) and the page's own store (the
sound's wishes record, stock's cell, the kit's FX word, the insert's and page 2's arrays through their readers).

    read      READ before the first UI pass: status 5 (ask again); after it: version 1, 88 bytes, the track
    filter2   area 0 on the active track: TYPE through FILTER 2 SEL's pick (f2_sel_row), DRIV, FREQ (a word): the record's
              WT_FLT2 field, READ, the screen marked dirty; another track's field unchanged
    env2      area 1: ATK and H (stored 127 - knob): the record's WT_MX_ENV field and READ
    swap      area 2: FX 1's A swap to a type the list offers: the record's WT_FX1 and READ; a type it does not offer
              (FDN8): reason 2, nothing written
    amount    area 3: FX 1's A amount through stock's setValue: stock's cell (record 301) and READ
    insert    area 4: the slot's TYPE (TAPE), MIX, TAPE's PGAIN: READ; PGAIN on a type without it: reason 2
    kit       area 5: Reverb TYPE LONG through stock's setValue (the kit's FX word, slot 48), Chorus JUNO, a Delay page 2
              place: READ; the kit's generation moves, the track's does not
    refusals  a list open on the track (FX 1/3's swap list, INSERT SEL): reason 12, READ's flag; no preview pending
              (pt_track 0xFF); a stale generation after the DN2's own edit: 13; bad arguments: status 2
    drag      ten SETs of one knob before a pass: one applied, nine superseded (16)
    midpass   a READ between an edit's result and its generation (the UI pass stopped in its second look at the records):
              ask again (5), never the new result with the values before it; after the pass both are new
    notice    NOTICES on: a 91 push with every track's generation; the DN2's own edit on another track: one more 91 with
              that track's bit, not before 200 ms; NOTICES off: none
    smp_rx    READ as the USB host's frame through link.c smp_rx: reply 0xDA, status 0
    tapeseq   the DN2's 2026-12-26 run: SUB, CHOR, TAPE with TYPE, K1..K6, MIX, AUTO (PGAIN) 80 ms apart: MIX 127 each
    drive     90 itself queues no +Drive cell and writes none (wish_pend_tail, wish_cells_written, wish_saves unchanged)
    saverace  stock's sound saver mid-edit, then MIX 127 in the next UI pass: kept (csrc/inserts/snd.c's saved field)

Usage (bench): python -u scripts/emu_wishes_edit.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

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
KIT_PTR = 0x800052A0
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01])
WT_FLT2, WT_MX_ENV, WT_FX1, WT_INS = 0x0015, 0x0011, 0x0016, 0x001C
BUF = SCRATCH + 0x400
DONE, NOTOFF, POPUP, STALE, SUPER = 0, 2, 12, 13, 16
DRIVE = ("wish_pend_tail", "wish_cells_written", "wish_saves")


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
    """command 90 as link.c calls we_rx, and the UI passes"""

    def __init__(self, r) -> None:
        self.r, self.c, self.lay = r, r.c, r.lay

    def rx(self, op: int, args: bytes = b"") -> tuple[int, bytes]:
        c = self.c
        rq = bytes([0x12, 0x34, 90, op]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        n, _pc = c.call(self.lay["we_rx"], SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, n & 0xFFFF)
        return out[3], bytes(out[4:])

    def passes(self, n: int = 6) -> None:
        self.c.periods(n)

    def poll(self) -> None:
        """one we_poll, as wr_poll calls it (the screen's dirty flag not yet cleared by wr_poll)"""
        self.c.call(self.lay["we_poll"])

    def fn(self, name: str, *args: int) -> int:
        return self.c.call(self.lay[name], *args)[0] & 0xFFFFFFFF

    def var(self, name: str) -> int:
        return self.c.long(self.lay[name])

    def read(self, t: int) -> dict:
        st, d = self.rx(0, bytes([t]))
        for _ in range(4):
            if st != 5:
                break
            self.passes()
            st, d = self.rx(0, bytes([t]))
        if st != 0 or len(d) != 88:
            return {"status": st, "len": len(d), "results": [], "gen": -1, "kgen": -1, "flags": 0, "f2": b"", "env": b"",
                    "picks": b"", "amts": b"", "ins": b"", "kit": b"", "dly2": b"", "rev2": b"", "flags2": 0}
        return {"status": st, "len": len(d), "ver": d[0], "op": d[1], "track": d[2], "gen": d[3], "kgen": d[4],
                "flags": d[5], "queued": d[6], "results": [(d[7 + 2 * k], d[8 + 2 * k]) for k in range(8)],
                "f2": d[23:43], "env": d[43:51], "picks": d[51:54], "amts": d[54:57], "ins": d[57:68], "kit": d[68:71],
                "dly2": d[71:79], "rev2": d[79:87], "flags2": d[87]}

    def set_(self, t: int, area: int, item: int, value: int, gen: int = 0xFF) -> tuple[int, int]:
        st, d = self.rx(1, bytes([t, area, item, value >> 8 & 0xFF, value & 0xFF, gen]))
        return st, (d[2] if st == 0 and len(d) >= 5 else 0)

    def result(self, t: int, ticket: int) -> int:
        self.passes()
        for tk, why in self.read(t)["results"]:
            if tk == ticket:
                return why
        return -1

    def applied_now(self, t: int, area: int, item: int, value: int) -> tuple[int, int]:
        """SET, then we_poll at once: (its reason, smp_overlay_dirty right after)"""
        self.c.poke(self.lay["smp_overlay_dirty"], bytes(4))
        _st, tk = self.set_(t, area, item, value)
        self.poll()
        dirty = self.var("smp_overlay_dirty")
        return self.result(t, tk), dirty

    def field(self, t: int, tag: int, n: int = 32) -> bytes:
        self.c.poke(BUF, bytes(n))
        k = self.fn("wish_get", self.fn("mxr_sound", t), tag, BUF, n)
        k = k - (1 << 32) if k & 0x80000000 else k
        return bytes(self.c.read(BUF, k)) if k > 0 else b""


def sound_tracks(h: Host) -> list[int]:
    return [t for t in range(16) if h.fn("mxr_editable", t) == 0]


def run_filter2(h: Host, k: Checks, T: int, T2: int) -> None:
    other = h.field(T2, WT_FLT2)
    why, dirty = h.applied_now(T, 0, 0, 1)
    k.expect("FILTER 2 TYPE 1 through FILTER 2 SEL's pick: done, the row, the screen dirty",
             why == DONE and h.fn("f2_sel_row", T) == 1 and dirty != 0, f"reason {why}, row {h.fn('f2_sel_row', T)}, dirty {dirty}")
    why, dirty = h.applied_now(T, 0, 2, 77)
    why2 = h.result(T, h.set_(T, 0, 8, 0x5A00)[1])
    f, rd = h.field(T, WT_FLT2), h.read(T)
    k.expect("FILTER 2 DRIV 77 and FREQ 0x5A00: the record's field, READ the same, the screen dirty",
             why == DONE and why2 == DONE and len(f) == 20 and f[2] == 77 and f[8:10] == b"\x5a\x00" and rd["f2"] == f
             and dirty != 0 and rd["flags"] & 1, f"reasons {why} {why2}, field {f.hex()}, READ {rd['f2'].hex()}, dirty {dirty}")
    k.expect("FILTER 2: another track's field unchanged", h.field(T2, WT_FLT2) == other, f"track {T2}")


def run_env2(h: Host, k: Checks, T: int) -> None:
    why = h.result(T, h.set_(T, 1, 0, 33)[1])
    why2, dirty = h.applied_now(T, 1, 7, 100)
    f, rd = h.field(T, WT_MX_ENV), h.read(T)
    k.expect("ENV2 ATK 33, H 100: the record's field (H stored 27), READ the same, the screen dirty",
             why == DONE and why2 == DONE and len(f) == 8 and f[0] == 33 and f[7] == 27 and rd["env"] == f and dirty != 0,
             f"reasons {why} {why2}, field {f.hex()}, READ {rd['env'].hex()}, dirty {dirty}")


def run_swap(h: Host, k: Checks, T: int) -> None:
    why, dirty = h.applied_now(T, 2, 0, 1)
    f, rd = h.field(T, WT_FX1), h.read(T)
    k.expect("FX 1 A swapped to FUZZ (1): the record's WT_FX1, READ, the screen dirty",
             why == DONE and f[:1] == b"\x01" and rd["picks"][:1] == b"\x01" and dirty != 0,
             f"reason {why}, field {f.hex()}, READ {rd['picks'].hex()}, dirty {dirty}")
    why = h.result(T, h.set_(T, 2, 1, 7)[1])
    k.expect("FX 1 B to FDN8 (not offered): reason 2, nothing written", why == NOTOFF and h.field(T, WT_FX1) == f,
             f"reason {why}, field {h.field(T, WT_FX1).hex()}")
    h.result(T, h.set_(T, 2, 0, 0)[1])


def run_amount(h: Host, k: Checks, T: int) -> None:
    was = h.fn("mxr_stock", T, 301) >> 8
    v = 99 if was != 99 else 40
    why, dirty = h.applied_now(T, 3, 0, v)
    cell, rd = h.fn("mxr_stock", T, 301), h.read(T)
    k.expect(f"FX 1 A amount {v} through stock's setValue: stock's cell (301), READ",
             why == DONE and cell >> 8 == v and rd["amts"][:1] == bytes([v]) and dirty != 0,
             f"reason {why}, cell {cell:#x} (was {was}), READ {rd['amts'].hex()}, dirty {dirty}")


def run_insert(h: Host, k: Checks, T: int) -> None:
    g0 = h.var("ins_gen")
    why = h.result(T, h.set_(T, 4, 0, 2)[1])
    why2 = h.result(T, h.set_(T, 4, 7, 50)[1])
    why3 = h.result(T, h.set_(T, 4, 9, 70)[1])
    h.passes(12)
    rd = h.read(T)
    k.expect("INSERT TAPE, MIX 50, PGAIN 70: READ, the inserts' generation moved",
             (why, why2, why3) == (DONE, DONE, DONE) and rd["ins"][:1] == b"\x02" and rd["ins"][2] == 50
             and rd["ins"][10] == 70 and h.var("ins_gen") != g0,
             f"reasons {why} {why2} {why3}, READ {rd['ins'].hex()}, ins_gen {g0} -> {h.var('ins_gen')}")
    h.result(T, h.set_(T, 4, 0, 1)[1])                                   # FUZZ: no PGAIN
    why = h.result(T, h.set_(T, 4, 9, 60)[1])
    k.expect("INSERT PGAIN on FUZZ: reason 2", why == NOTOFF, f"reason {why}")
    h.result(T, h.set_(T, 4, 0, 0)[1])


SEQ_GAP = 120                                                            # periods: 80 ms (1,500 a second)
SEQ_TYPES = (9, 4, 2)                                                    # SUB, CHOR, TAPE: the DN2's run, in its order


def seq_of(typ: int) -> list[tuple[int, int]]:
    """the items the DN2 run sent (worktrees' dn2now inscorner.py, 2026-12-26): TYPE, K1..K6 127, MIX 127, AUTO 127,
    TAPE's PGAIN 95"""
    return [(0, typ)] + [(f, 127) for f in range(1, 7)] + [(7, 127), (8, 127)] + ([(9, 95)] if typ == 2 else [])


def run_tape_seq(h: Host, k: Checks, T: int) -> None:
    """(2026-12-26, the User's DN2: TAPE's MIX 127, sent 80 ms after the TYPE, read back 0 with reason 0; SUB and CHOR
    before it took theirs) the DN2's run: for SUB, CHOR, TAPE in turn, FILTER 2 OFF, 100 ms, then TYPE, K1..K6, MIX, AUTO
    (PGAIN) 80 ms apart, 600 ms, READ: MIX 127 each time, TAPE's PGAIN 95 and AUTO on; and still 1.5 s later (the inserts'
    sound field written by then, csrc/inserts/snd.c)"""
    mod = h.lay["ins_mod"] + 2 * T
    for typ in SEQ_TYPES:
        h.set_(T, 0, 0, 0)
        h.passes(150)
        trace = []
        for item, v in seq_of(typ):
            _st, tk = h.set_(T, 4, item, v)
            h.passes(SEQ_GAP)
            trace.append(h.c.read(mod, 1)[0])
        h.passes(900)
        rd = h.read(T)
        ins = rd["ins"]
        ok = ins[:1] == bytes([typ]) and ins[2:3] == b"\x7f" and (typ != 2 or ins[9:11] == bytes([127, 95]))
        k.expect(f"INSERT type {typ} as the DN2 run set it, 80 ms apart: READ shows MIX 127" + (", AUTO, PGAIN 95" if typ == 2 else ""),
                 ok, f"READ {ins.hex()}, MIX after each item {trace}, results {rd['results']}")
    h.passes(2250)
    rd = h.read(T)
    k.expect("INSERT TAPE: 1.5 s later MIX still 127 (the sound's field written, the track not set back from it)",
             rd["ins"][2:3] == b"\x7f" and rd["ins"][:1] == b"\x02",
             f"READ {rd['ins'].hex()}, ins_snd applied {h.var('ins_snd_applied')} written {h.var('ins_snd_written')}, "
             f"field {h.field(T, WT_INS, 32).hex()}")
    h.result(T, h.set_(T, 4, 0, 0)[1])


SAVER = 0x400DD80A                                                       # stock's live -> stored sound (emu_lanezero.py)
STORED = SCRATCH + 0x1000                                                # a stored sound's 359 bytes


def run_save_race(h: Host, k: Checks, T: int) -> None:
    """(2026-12-26, the cause of the DN2's TAPE MIX 0) stock saves the sound (its SAVE, a kit's save, the OS's project
    autosave: the saver 0x400dd80a, table.c save_link) while the track's edits have not settled: the track as it is goes
    into the sound's record. A SET applied in the next UI pass (we_poll runs before ins_snd_poll) must stay: TYPE TAPE and
    K1..K6, K1 100, 20 ms, the save, MIX 127 queued at once, 80 ms: READ MIX 127; 1.5 s later still 127 (K1 100) and in
    the sound's field. (The build before the fix reads MIX 0 here: the field the save wrote was taken back.)"""
    mod = h.lay["ins_mod"] + 2 * T
    s = h.fn("mxr_sound", T)
    h.set_(T, 4, 0, 0)
    h.passes(300)
    for item, v in seq_of(2)[:7]:
        h.set_(T, 4, item, v)
        h.passes(SEQ_GAP)
    h.set_(T, 4, 1, 100)                                                 # K1 moved: the track not settled at the save
    h.passes(30)
    saves = h.var("wish_saves")
    h.c.call(SAVER, STORED, s, 1)
    h.set_(T, 4, 7, 127)
    h.passes(SEQ_GAP)
    after = h.c.read(mod, 1)[0]
    rd = h.read(T)
    k.expect("INSERT: a SET right after stock saved the sound mid-edit stays (MIX 127)",
             h.var("wish_saves") == saves + 1 and rd["ins"][:1] == b"\x02" and rd["ins"][2:3] == b"\x7f" and after == 127,
             f"saves +{h.var('wish_saves') - saves}, MIX {after}, READ {rd['ins'].hex()}, results {rd['results'][:2]}, "
             f"ins_snd applied {h.var('ins_snd_applied')}")
    h.passes(2250)
    rd = h.read(T)
    fld = h.field(T, WT_INS, 32)
    k.expect("INSERT: 1.5 s after the save, MIX still 127 and K1 100, in the sound's field too (bit 7 of K1..K6: PGAIN)",
             rd["ins"][2:4] == bytes([127, 100]) and bytes(b & 0x7F for b in fld[1:5]) == bytes([2, 127, 100, 127]),
             f"READ {rd['ins'].hex()}, field {fld.hex()}")
    h.result(T, h.set_(T, 4, 0, 0)[1])


def run_kit(h: Host, k: Checks, T: int) -> None:
    r0 = h.read(T)
    kit = h.c.long(KIT_PTR)
    why, dirty = h.applied_now(T, 5, 2, 2)
    word = int.from_bytes(h.c.read(kit + 0x48E4 + 2 * 48, 2), "big")
    why2 = h.result(T, h.set_(T, 5, 0, 1)[1])
    why3 = h.result(T, h.set_(T, 5, 10, 77)[1])
    rd = h.read(T)
    k.expect("Reverb LONG through stock's setValue: the kit's word (slot 48), READ, the screen dirty",
             why == DONE and word >> 8 == 2 and rd["kit"][2:3] == b"\x02" and dirty != 0,
             f"reason {why}, word {word:#06x}, READ {rd['kit'].hex()}, dirty {dirty}")
    k.expect("Chorus JUNO and Delay page 2 C 77: READ; the kit's generation moved, the track's did not",
             why2 == DONE and why3 == DONE and rd["kit"][:1] == b"\x01" and rd["dly2"][2] == 77
             and rd["kgen"] != r0["kgen"] and rd["gen"] == r0["gen"],
             f"reasons {why2} {why3}, READ kit {rd['kit'].hex()} page 2 {rd['dly2'].hex()}, kgen {r0['kgen']} -> "
             f"{rd['kgen']}, gen {r0['gen']} -> {rd['gen']}")


def refused_with(h: Host, var: str, value: int) -> tuple[int, int, int]:
    """VAR poked to VALUE (a list up) for one request and one we_poll, then put back -> (its track, reason, READ flags)"""
    c, at = h.c, h.lay[var]
    old = c.read(at, 4)
    c.poke(at, value.to_bytes(4, "big"))
    lt = h.fn("fxs_list_track") if var == "fxs_open" else h.fn("msel_list_track")
    _st, tk = h.set_(lt & 15, 3, 1, 33)
    h.rx(0, bytes([lt & 15]))                                            # READ asked: the pass makes its snapshot
    h.poll()
    h.poll()
    st, d = h.rx(0, bytes([lt & 15]))
    c.poke(at, bytes(old))
    why = next((w for t_, w in zip(d[7:23:2], d[8:23:2]) if t_ == tk), -1) if st == 0 and len(d) == 88 else -1
    return lt, why, d[5] if len(d) == 88 else -1


def run_refusals(h: Host, k: Checks, T: int, T2: int) -> None:
    for var, label in (("fxs_open", "FX 1/3's swap list"), ("isel_open", "INSERT SEL")):
        lt, why, flags = refused_with(h, var, 1)
        k.expect(f"{label} open: reason 12, READ's list flag", lt < 16 and why == POPUP and flags >= 0 and flags & 0x40,
                 f"list track {lt}, reason {why}, flags {flags:#x}")
    h.passes()
    k.expect("no preview pending: pt_track 0xFF", h.fn("pt_track") == 0xFF, f"{h.fn('pt_track'):#x}")
    g = h.read(T)["gen"]
    h.fn("f2_sel_pick", T, 3)                                            # the DN2's own edit (FILTER 2 SEL)
    h.passes()
    why = h.result(T, h.set_(T, 0, 2, 20, g)[1])
    k.expect("a stale generation after the DN2's own edit: 13, nothing written", why == STALE and h.field(T, WT_FLT2)[2] == 77,
             f"reason {why}, DRIV {h.field(T, WT_FLT2)[2:3].hex()}")
    for label, op, args in (("area 6", 1, bytes([T, 6, 0, 0, 0, 0xFF])), ("FILTER 2 item 9", 1, bytes([T, 0, 9, 0, 0, 0xFF])),
                            ("FREQ over 0x7F00", 1, bytes([T, 0, 8, 0x7F, 1, 0xFF])), ("track 16", 1, bytes([16, 0, 2, 0, 1, 0xFF])),
                            ("insert slot 1", 1, bytes([T, 4, 0x10, 0, 0, 0xFF])), ("short", 1, bytes([T, 0])),
                            ("op 4", 4, b""), ("op 3 RECALL with an argument", 3, b"\0"), ("lease 3601 s", 2, bytes([0x0E, 0x11]))):
        st, _d = h.rx(op, args)
        k.expect(f"bad arguments ({label}): status 2", st == 2, f"status {st}")


def run_drag(h: Host, k: Checks, T: int) -> None:
    s0, a0 = h.var("we_supers"), h.var("we_applied")
    tks = [h.set_(T, 0, 5, 40 + i)[1] for i in range(10)]
    h.passes()
    res = dict(h.read(T)["results"])
    k.expect("a drag of ten SETs before a pass: one applied, nine superseded",
             h.var("we_supers") - s0 == 9 and h.var("we_applied") - a0 == 1 and res.get(tks[-1]) == DONE
             and res.get(tks[-2]) == SUPER and h.field(T, WT_FLT2)[5] == 49,
             f"supers +{h.var('we_supers') - s0}, applied +{h.var('we_applied') - a0}, results {res}")


def run_midpass(h: Host, k: Checks, T: int) -> None:
    """the UI pass left at env2_get's first entry: the edit's result is in the list, the records are being read again and
    no generation has moved. That pass is never finished: its scan is asked for again (wish_edits), the next one does it."""
    was = h.read(T)["f2"]
    v = 31 if was[2:3] != bytes([31]) else 32
    a0, (_st, tk) = h.var("we_applied"), h.set_(T, 0, 2, v)
    text = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    h.r.m.flush()                                                        # (a block translated before would run past the stop)
    _d0, pc = h.c.call(h.lay["we_poll"], until=text["env2_get"])
    applied = h.var("we_applied") - a0
    st, d = h.rx(0, bytes([T]))
    h.c.put32(h.lay["wish_edits"], h.var("wish_edits") + 1)
    done = st == 0 and (tk, DONE) in zip(d[7:23:2], d[8:23:2])
    k.expect("a READ between the result and the generation: ask again (5), not the result with the old values",
             pc == text["env2_get"] and applied == 1 and st == 5,
             f"stopped at {pc:#x}, applied {applied}, status {st}, result there {done}, DRIV {d[25] if st == 0 else None} (was {was[2]}, set {v})")
    why, rd = h.result(T, tk), h.read(T)
    k.expect("after the pass: the result and the value", why == DONE and rd["f2"][2] == v, f"reason {why}, DRIV {rd['f2'][2]}")


def pushes(r, since: int) -> list[bytes]:
    out = []
    for sx in r.sent[since:]:
        body = L1.unpack7(bytes(sx[6:-1]))
        if len(body) >= 5 and body[2] == 0xDB:
            out.append(bytes(body))
    return out


def run_notice(h: Host, k: Checks, T2: int) -> None:
    r = h.r
    n0 = len(r.sent)
    st, d = h.rx(2, bytes([0, 30]))
    k.expect("NOTICES 30 s: on", st == 0 and d[:5] == bytes([1, 2, 0, 30, 1]), f"status {st}, {d.hex()}")
    h.passes(12)
    ps = pushes(r, n0)
    k.expect("the first 91: every track and the kit, 16 generations, 25 bytes",
             len(ps) == 1 and len(ps[0]) == 25 and ps[0][3:8] == bytes([0, 1, 0xFF, 0xFF, 1]), f"{[p.hex() for p in ps]}")
    n1 = len(r.sent)
    f0 = h.c.long(FRAMES)
    h.fn("f2_sel_pick", T2, 4)                                           # the DN2's own edit, another track
    for _ in range(150):
        h.passes(4)
        if pushes(r, n1):
            break
    ps = pushes(r, n1)
    k.expect("the DN2's own edit on another track: one 91 with that track's bit",
             len(ps) == 1 and (ps[0][5] << 8 | ps[0][6]) == 1 << T2 and ps[0][7] == 0,
             f"{[p.hex() for p in ps]}, {(h.c.long(FRAMES) - f0) & 0xFFFFFFFF} frames")
    st, _d = h.rx(2, bytes([0, 0]))
    n2 = len(r.sent)
    h.fn("f2_sel_pick", T2, 0)
    h.passes(60)
    k.expect("NOTICES off: no 91", st == 0 and not pushes(r, n2), f"status {st}, {len(pushes(r, n2))} pushes")


def run_smp_rx(h: Host, k: Checks, T: int) -> None:
    r, c = h.r, h.c
    msg = HDR + L1.pack7(bytes([0x12, 0x34, 90, 0, T])) + b"\xF7"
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
    k.expect("smp_rx: READ answered 0xDA, status 0, 88 bytes", len(out) == 92 and out[2] == 0xDA and out[3] == 0,
             f"{len(out)} bytes, {bytes(out[:8]).hex()}")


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
    # (2.0) the insert genies' descriptions in, as csrc/sampler/lamps.c takes them from the "wishes" lamp (as the fx1swap
    # step): without them the genie types (FUZZ, TAPE ...) are not listed, and a SET of one answers reason 2
    from dnfw.waverider import lampdesc as LDS
    r.c.poke(r.lay["smp_lamps_desc"], b"".join(LDS.pack(d) for d in LDS.GENIES))
    r.c.poke(r.lay["smp_lamps_ndesc"], struct.pack(">I", len(LDS.GENIES)))
    T = r.c.read(UI_TRACK, 1)[0] & 15
    drive0 = {n: h.var(n) for n in DRIVE}
    st, _d = h.rx(0, bytes([T]))
    k.expect("READ before the first UI pass: ask again (5)", st == 5, f"status {st}")
    rd = h.read(T)
    k.expect("READ: version 1, 88 bytes, the track", rd.get("ver") == 1 and rd["len"] == 88 and rd.get("track") == T,
             f"status {rd['status']}, {rd['len']} bytes")
    tracks = [t for t in sound_tracks(h) if t != T]
    T2 = tracks[0] if tracks else (T + 1) & 15
    run_filter2(h, k, T, T2)
    run_env2(h, k, T)
    run_swap(h, k, T)
    run_amount(h, k, T)
    run_insert(h, k, T)
    run_tape_seq(h, k, T)
    run_kit(h, k, T)
    run_refusals(h, k, T, T2)
    run_drag(h, k, T)
    run_midpass(h, k, T)
    run_notice(h, k, T2)
    run_smp_rx(h, k, T)
    drive1 = {n: h.var(n) for n in DRIVE}
    k.expect("90 itself queued and wrote no +Drive cell", drive1 == drive0, f"{drive0} -> {drive1}")
    run_save_race(h, k, T)
    counters = {n: h.var(n) for n in ("we_reqs", "we_queued", "we_applied", "we_done", "we_notices", "we_waits", "we_scans",
                                      "we_supers")}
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
