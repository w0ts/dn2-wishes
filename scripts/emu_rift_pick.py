"""(2.0, the rift lamps) what picking a RIFT machine writes into a sound, on the ColdFire emulator (2026-12-19: FASCIA swelled on
the DN2 instead of striking).

On the build over its UI snapshot, RIFT's ten class 3 descriptions put in as csrc/sampler/lamps.c takes them, then mg_ready. On two
tracks, from each of four stock machines: every word of the sound that a RIFT knob can ride is filled with 0x7F00 (as a machine
before it may leave it), the RIFT machine is picked through MACHINE SEL's commit (csrc/sampler/rec.c smp_machine_commit), and every
knob's record must hold its description's default (csrc/msel/mgenie.c mg3_word).

Then the knobs' rate (2026-12-19, the DN2: JUNCTION's WARP turned ten times slower than the knob beside it; stock turns records
208..211, 246 and 250 by 1/256 a count, csrc/rift/page.c rift_steps), with the panel's own knobs, plain turns (a pushed turn
does not show it), stock's rest guard emptied before each:
  steps    every plain knob of all ten machines: 6 counts move it by 2 whole units, up and back, and no other word;
  choices  a choice on 246 or 250 walks its names one a turn, as JUNCTION's INJ (240, a normal record) does;
  stock    FM TONE's four ratio offsets and WAVETONE's OFS1, OFS2 keep their fine step, before any RIFT machine was turned and
           after, and stock's 321 step entries are then what they were, byte for byte;
  changes  FASCIA and FM TONE on two tracks: the track changed both ways, also with the knob still turning and nothing drawn
           between; MACHINE SEL's commit on the same track; the type changed in the kit alone (as a project load leaves it);
           a p-lock turned on a held trig; an edit that names the other track (stock's setValue, as Launchpad and remote edits
           make it): written as sent.
All along, each time stock's knob handler asks for a record's step, what it finds must fit the active track's machine.
Every check prints PASS or FAIL; exit 0 when every one passes.

Usage (bench): python -u scripts/emu_rift_pick.py --build BUILD.syx --snapshot SNAP [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

KIT_PTR, STRIDE, TYPE_AT, VALUES = 0x800052A0, 1163, 0xDE, 0x14
UI_TRACK = 0x42432A6C
OWNER_FN = 0x4018AC5A
HEAP_LOCK = 0x445E2E40                      # stock's heap lock (csrc/meter/meter.c HEAP_MTX); + 4 its holder, 0 none
LOCK_STEP, LOCK_STEPS = 1_000, 5_000
BEFORE = (1, 0, 3, 51)                      # WAVETONE, FM TONE (it owns records 208..237), SWARMER, ANALOG 2
LEFT = 0x7F00

KINDS, KIND, KINDS_N = 0x4243425C, 68, 321  # stock's 0x400c257c: an entry a record; its words +8, +12, +16 are the knob's step
STEP_AT, STEP_LEN = 8, 12
FINE, NORMAL = (208, 209, 210, 246, 250), 257       # the fine records RIFT's knobs ride; a normal one
ASKS = 0x40067574                           # the knob handler's call for the record's entry: d2 the record
KNOB_STEP, LOCK_SET_SND = 0x4011364E, 0x40037CB6
FRAMES = 0x4058F8D4
SYN, AMP, TRK, REC, TRIG1 = (0, 1), (0, 3), (1, 7), (2, 2), (3, 0)
COUNTS, WHOLE, FROM = 6, 0x200, 0x2000      # 6 counts at stock's 3 a unit; every plain knob starts at 32
FM, WT = 0, 1
FM_FINE = {3: {0: 58, 1: 59, 2: 60, 3: 61}}         # FM TONE: page: {encoder: slot}, COFF AOFF B1OF B2OF
WT_FINE = {1: {0: 28, 4: 34}}                       # WAVETONE: OFS1, OFS2
CHOICE_TURNS = 10
# Stock 1.12's encoder driver (0x4011ff0c) drops a knob's counts while the panel tick less that knob's last push is 39 or
# less (a nudge right after a push). The tick is 12 bits, 120 a second; on stock and up to 2.1.0 the push times are not taken
# back at its wrap, so a knob not pushed since power-on (time 0) is deaf for the first 1/3 s after every wrap, 34 s apart, on
# the DN2 as here (measured 2026-12-27: sliceoct's first turn came at tick 27 and was dropped, every run; 2.1.1 fixes the
# wrap, csrc/knobs/wrap.S, scripts/emu_knob_wrap.py). Every turn waits that window out, as a person's next turn would land
# after it, so no step lands in it by chance.
PANEL_TICK, PUSHED_AT, PUSH_GUARD = 0x466768B0, 0x445A1D9C, 39
GUARD_MARGIN, GUARD_STEP, GUARD_STEPS = 2, 500_000, 200


def world(a, name: str):
    """the build A.build on the UI snapshot, RIFT's ten in MACHINE SEL -> (the machine, its panel, the symbols, the ten's
    descriptions, the kit, commit(track, type): a pick as MACHINE SEL's YES makes it)"""
    import emu_modulation
    from emu_encoder_trace import guest
    from emulib import attkit
    from emulib.image import differences
    from emulib.machine import Machine
    from emulib.panel import Panel

    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    from dnfw.mods import platform
    from dnfw.rift import desc as RD
    from dnfw.waverider import lampdesc as LDS

    spec = json.loads(pathlib.Path(a.layout).read_text())
    lay = {**spec.get("c_text_symbols", {}), **spec["layout"]}
    m = Machine(a.snapshot)
    stock = (pathlib.Path(os.environ.get("DT2_SECTIONS", HERE.parent.parent / "sec111")) / "section_3_MAIN_OS.bin").read_bytes()
    snap = pathlib.Path(a.snapshot + ".section_3_MAIN_OS.bin").read_bytes()
    m.apply([(va, stock[va - 0x40000400:va - 0x40000400 + len(b)]) for va, b in differences(stock, snap)
             if va + len(b) <= 0x40000400 + len(stock)])
    sec3 = load(read_image(pathlib.Path(a.build))).container.find(3).unpack()
    m.apply(differences(stock, sec3))
    for va, blob in platform.emu_runtime(sec3):
        m.write(va, blob)
    attkit.store_kit(m)
    emu_modulation.resume_ui(m, snap, sec3)          # (2026-12-25) the snapshot's UI task to this build's return address
    m.flush()
    panel = Panel(m, png_dir=str(pathlib.Path(a.json or f"out/{name}").with_suffix("")) + "_png")
    panel.settle(5_000_000)

    descs = [RD.describe(e) for e in RD.ENGINES]
    packed = [LDS.pack_machine3(RD.machine3(d)) for d in descs]
    at = [sum(len(x) for x in packed[:k]) for k in range(len(packed))]
    m.write(lay["smp_lamps_d3pool"], b"".join(packed))
    m.write(lay["smp_lamps_d3at"], b"".join(struct.pack(">H", x) for x in at))
    m.write(lay["smp_lamps_ndesc3"], struct.pack(">I", len(packed)))
    guest(m, lay["mg_ready"])
    kit = m.long(KIT_PTR)

    def commit(t: int, ty: int) -> None:
        looks = 0
        while holder := m.long(HEAP_LOCK + 4):      # stock's commit allocates
            if looks == LOCK_STEPS:
                raise RuntimeError(f"task {holder:#x} still holds the heap's lock")
            panel.settle(LOCK_STEP)
            looks += 1
        guest(m, lay["smp_machine_commit"], guest(m, OWNER_FN) + 0xF4, t, ty, 1, 1)
        panel.settle(3_000_000)

    return m, panel, lay, descs, kit, commit


class Turns:
    """the panel's knobs on world()'s machine: turns, the words they move, and a watch on every step stock asks for"""

    def __init__(self, m, panel, lay: dict, kit: int, commit):
        from unicorn import UC_HOOK_CODE
        from unicorn import m68k_const as K
        self.m, self.panel, self.kit, self.commit = m, panel, kit, commit
        self.taken, self.asked, self.locks, self.wrong = [], [], [], []
        self.stock = bytes(m.read(KINDS, KIND * KINDS_N))
        self.rift: set[int] = set()
        panel.tick_clock(FRAMES)

        def args(n: int) -> tuple:
            return struct.unpack(f">{n}I", bytes(m.uc.mem_read(m.uc.reg_read(K.UC_M68K_REG_A7) + 4, 4 * n)))

        def on_item(uc, _ad, _sz, _us):
            it = args(1)[0]
            if it and uc.mem_read(it, 1)[0] == 1:                       # rec.c IT_KNOB
                self.taken.append(struct.unpack(">I", bytes(uc.mem_read(it + 4, 4)))[0] - 1)

        def on_ask(uc, _ad, _sz, _us):
            rid, ty = uc.reg_read(K.UC_M68K_REG_D2), self.type_of(self.ui())
            self.asked.append((rid, ty))
            if rid < KINDS_N and self.step(rid) != self.step_for(rid, ty):
                self.wrong.append(f"record {rid} on type {ty}: {self.step(rid).hex()}")

        def on_step(uc, _ad, _sz, _us):                                 # stock's rest guard, emptied
            obj, enc = args(2)
            uc.mem_write((obj + 32 + 20 * enc if enc <= 9 else obj + 232) + 16, b"\0" * 4)

        def on_lock(_uc, _ad, _sz, _us):
            self.locks.append(args(3)[1:])
        for at, fn in ((lay["kn_item"], on_item), (ASKS, on_ask), (KNOB_STEP, on_step), (LOCK_SET_SND, on_lock)):
            m.uc.hook_add(UC_HOOK_CODE, fn, begin=at, end=at)
        m.flush()

    def ui(self) -> int:
        return self.m.read(UI_TRACK, 1)[0] & 15

    def sound(self, t: int) -> int:
        return self.kit + 52 + STRIDE * t

    def type_of(self, t: int) -> int:
        return self.m.read(self.sound(t) + TYPE_AT, 1)[0]

    def step(self, rid: int) -> bytes:
        return bytes(self.m.read(KINDS + KIND * rid + STEP_AT, STEP_LEN))

    def step_for(self, rid: int, ty: int) -> bytes:
        at = KIND * (NORMAL if ty in self.rift and rid in FINE else rid) + STEP_AT
        return self.stock[at:at + STEP_LEN]

    def words(self, t: int) -> list[int]:
        return list(struct.unpack(">80H", bytes(self.m.read(self.sound(t) + VALUES, 160))))

    def put(self, t: int, slot: int, word: int) -> None:
        self.m.write(self.sound(t) + VALUES + 2 * slot, struct.pack(">H", word))

    def feed(self, encs, counts: int) -> None:
        for e in encs:
            self.m.pc = self.panel.panelin.encoder(self.m.m, self.panel.profile, e, counts)

    def wait(self, n: int) -> None:
        """until the UI loop has taken N knob items, and those have been handled"""
        for _ in range(80):
            if len(self.taken) >= n:
                break
            self.panel.settle(500_000)
        else:
            raise RuntimeError(f"the UI took {len(self.taken)} knob items, not {n}")
        self.panel.settle(1_500_000)

    def guard_out(self, encs) -> None:
        """until stock's push guard is past for every knob of ENCS (PUSH_GUARD below), as a person's next turn would be"""
        for _ in range(GUARD_STEPS):
            tick = self.m.long(PANEL_TICK)
            if all((tick - self.m.long(PUSHED_AT + 4 * e)) & 0xFFFFFFFF > PUSH_GUARD + GUARD_MARGIN for e in encs):
                return
            self.panel.settle(GUARD_STEP)
        raise RuntimeError(f"the panel tick stayed inside stock's push guard of knobs {encs}")

    def turn(self, encs, counts: int) -> dict[int, int]:
        """ENCS turned by COUNTS each, once stock's push guard is past -> {slot: how far its word moved} on the active track"""
        self.guard_out(encs)
        t, n = self.ui(), len(self.taken)
        was = self.words(t)
        self.feed(encs, counts)
        self.wait(n + len(encs))
        return {s: b - a for s, (a, b) in enumerate(zip(was, self.words(t))) if a != b}

    def page(self, n: int) -> None:
        """the SYN key's page N (0: the first), opened from the AMP page: built anew for the machine the track has now"""
        self.panel.tap(AMP, 6_000_000)
        self.panel.tap(SYN, 6_000_000)
        for _ in range(3):
            self.panel.tap((1, 2), 3_000_000)
        for _ in range(n):
            self.panel.tap((1, 5), 3_000_000)
        self.panel.settle(4_000_000)

    def track(self, t: int, after: int = 8_000_000) -> None:
        self.panel.hold(TRK, 1_500_000)
        self.panel.tap((TRIG1[0] + t // 8, t % 8), 1_500_000)
        self.panel.let_go(TRK, after)


def knob_rows(engine: str, d) -> list[tuple[int, int, object]]:
    """(record, slot, the description's knob) in page order"""
    from dnfw.rift import bench as RB
    from dnfw.rift.fascia import machines as FM_
    return [(FM_.SLOTS[r][0], FM_.SLOTS[r][1], k) for r, k in zip(RB.rides(engine.upper()), d.knobs)]


def steps_bad(w: Turns, t: int, engine: str, d) -> list[str]:
    rows, bad = knob_rows(engine, d), []
    w.commit(t, d.type)
    w.page(0)
    for pg in range((len(rows) + 7) // 8):
        here = {e: r for e, r in enumerate(rows[8 * pg:8 * pg + 8]) if not r[2].choices}
        for _rid, slot, _k in here.values():
            w.put(t, slot, FROM)
        for counts, far in ((COUNTS, WHOLE), (-COUNTS, -WHOLE)):
            got = w.turn(list(here), counts)
            bad += [f"page {pg + 1} {'ABCDEFGH'[e]} {k.label} (record {rid}): {counts:+d} counts moved it {got.get(slot, 0) / 256:+g}, "
                    f"not {far / 256:+g}" for e, (rid, slot, k) in here.items() if got.get(slot, 0) != far]
            bad += [f"page {pg + 1}: slot {s} moved too" for s in got if s not in {r[1] for r in here.values()}]
        w.panel.tap((1, 5), 6_000_000)
    return bad


def choice_walk(w: Turns, t: int, pg: int, enc: int, slot: int, knob) -> list[int]:
    """the names a choice passes, from its first: one entry a turn, from the last turn that left it there (a turn may
    open its list only)"""
    n, top = len(knob.choices), knob.top or 127
    w.page(pg)
    w.put(t, slot, 0)
    out = []
    for _ in range(CHOICE_TURNS):
        w.turn([enc], COUNTS)
        v = w.words(t)[slot] >> 8
        out.append(min(((254 * v + top) // (2 * top)) * n >> 7, n - 1))
    w.panel.tap((1, 3), 6_000_000)                                      # NO: its list closed
    return out[max(0, out.count(0) - 1):]


def choices_bad(w: Turns, t: int, machines: dict) -> list[str]:
    rows = [(e, i, r) for e, d in machines.items() for i, r in enumerate(knob_rows(e, d)) if r[2].choices]
    places = [x for x in rows if x[0] == "junction" and x[2][0] == 240] + [x for x in rows if x[2][0] in FINE]
    bad = [] if len(places) == 7 else [f"{len(places)} choices to walk, not INJ and six on 246 and 250"]
    for e, i, (rid, slot, k) in places:
        w.commit(t, machines[e].type)
        got, n = choice_walk(w, t, i // 8, i % 8, slot, k), len(k.choices)
        print(f"     {e} {k.label} (record {rid}, {n} names): {got}")
        bad += [f"{e} {k.label}: {got}"] if len(got) < n or got != [min(x, n - 1) for x in range(len(got))] else []
    return bad


def fine_bad(w: Turns, t: int) -> list[str]:
    bad = []
    for ty, pages in ((FM, FM_FINE), (WT, WT_FINE)):
        w.commit(t, ty)
        for pg, encs in pages.items():
            w.page(pg)
            for counts in (COUNTS, -COUNTS):
                got = w.turn(list(encs), counts)
                bad += [f"type {ty} slot {s}: {counts:+d} counts moved it {got.get(s, 0)}/256" for s in encs.values()
                        if not 0 < got.get(s, 0) * counts // abs(counts) < 0x100]
    return bad + ([] if bytes(w.m.read(KINDS, KIND * KINDS_N)) == w.stock else ["stock's step entries are not what they were"])


def changes_bad(w: Turns, a: int, b: int, rift) -> list[str]:
    """RIFT (FASCIA: WATR, record 208, page 4 G) on track A, FM TONE (COFF, record 208, page 4 A) on track B"""
    from emu_encoder_trace import guest
    slot, rf, fm, bad = 58, 6, 0, []

    def is_(what: str, good: bool, saw) -> None:
        print(f"     {'ok  ' if good else 'BAD '} {what}: {saw}")
        bad.extend([] if good else [f"{what}: {saw}"])

    def whole(what: str) -> None:
        w.put(w.ui(), slot, FROM)
        got = w.turn([rf], COUNTS)
        is_(f"{what}: WATR a normal step", got == {slot: WHOLE}, got)

    def fine(what: str) -> None:
        w.put(w.ui(), slot, 0x4000)
        got = w.turn([fm], COUNTS)
        is_(f"{what}: COFF stock's fine step", set(got) == {slot} and 0 < got[slot] < 0x100, got)
    w.commit(b, FM)
    w.commit(a, rift.type)
    w.page(3)
    whole("on RIFT")
    w.track(b)
    w.page(3)
    fine("the track changed to FM TONE")
    w.track(a)
    w.page(3)
    whole("and back to RIFT")
    both = [rf, fm]                                                     # (record 208 is under one on RIFT, the other on FM TONE)
    for frm, to in ((a, b), (b, a)):                                    # turning on while the track changes: nothing settles
        w.track(frm)
        w.page(3)
        n, seen = len(w.taken), len(w.asked)
        w.turn(both, COUNTS)
        w.panel.hold(TRK, 300_000)
        w.feed(both, COUNTS)
        w.panel.tap((TRIG1[0] + to // 8, to % 8), 300_000)
        w.feed(both, COUNTS)
        w.panel.let_go(TRK, 100_000)
        for _ in range(6):
            w.feed(both, COUNTS)
            w.panel.settle(1_200_000)
        w.wait(n + 1)
        types = {ty for rid, ty in w.asked[seen:] if rid in FINE}
        is_(f"the knobs turning while track {frm} goes to {to}", w.ui() == to and types == {rift.type, FM}, f"steps asked on types {sorted(types)}")
    w.track(a)
    w.page(3)
    whole("before MACHINE SEL")
    w.commit(a, FM)
    w.page(3)
    fine("MACHINE SEL from RIFT to FM TONE, same track")
    w.commit(a, rift.type)
    w.page(3)
    whole("MACHINE SEL back to RIFT")
    for ty, enc in ((FM, fm), (rift.type, rf)):                         # the kit's bytes alone, no key, nothing drawn
        seen = len(w.asked)
        w.m.write(w.sound(a) + TYPE_AT, bytes([ty]))
        w.turn([enc], COUNTS)
        is_(f"the kit's type changed to {ty} alone: the next turn", {x[1] for x in w.asked[seen:]} == {ty}, w.asked[seen:])
    for t, ty, enc in ((a, rift.type, rf), (b, FM, fm)):
        w.track(t)
        w.commit(t, ty)
        w.page(3)
        w.put(t, slot, FROM)
        w.panel.tap(REC, 6_000_000)
        w.panel.hold(TRIG1, 4_000_000)
        w.locks.clear()
        base = {**w.turn([enc], COUNTS), **w.turn([enc], COUNTS)}       # (the first makes the lock, at the sound's value)
        w.panel.let_go(TRIG1, 4_000_000)
        w.panel.tap(REC, 6_000_000)
        far = [v - FROM for rid, v in w.locks if rid == 208]
        good = far == [0, WHOLE] if t == a else len(far) == 2 and 0 == far[0] < far[1] < 0x100
        is_(f"a p-lock on type {ty}", good and base == {}, f"the lock {far}, the sound {base}")
    for here, there, sent in ((a, b, 0x4321), (b, a, 0x2B17)):
        w.track(here)
        w.page(3)
        w.turn([rf if here == a else fm], COUNTS)                       # (this track's step in place)
        own = w.words(here)
        ps = guest(w.m, 0x40041A40, guest(w.m, OWNER_FN), 208, there)
        guest(w.m, 0x40037326, ps, 208, sent, there, 0, 0, 1)
        is_(f"an edit of track {there} with track {here} active", ps != 0 and w.words(there)[slot] == sent and w.words(here) == own,
            f"{w.words(there)[slot]:#06x} for {sent:#06x}")
    w.track(a)
    return bad


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    from dnfw.rift import bench as RB
    from dnfw.rift import desc as RD
    from dnfw.rift.fascia import machines as FM
    m, panel, lay, descs, kit, commit = world(a, "rift_pick")
    slots = sorted({s for _r, s, _lo, _top in FM.SLOTS.values()})

    def word_at(t: int, slot: int) -> int:
        return kit + 52 + STRIDE * t + VALUES + 2 * slot

    ui = m.read(UI_TRACK, 1)[0]
    tracks = [ui & 0xF, 9 if ui != 9 else 8]
    good, report = True, {}
    for e, d in zip(RD.ENGINES, descs):
        rides = RB.rides(e.upper())
        want = dict(zip((FM.SLOTS[r][1] for r in rides), RB.words(e.upper(), [k.default for k in d.knobs])))
        label = dict(zip((FM.SLOTS[r][1] for r in rides), (k.label for k in d.knobs)))
        bad = []
        for k, was in enumerate(BEFORE):
            t = tracks[k % len(tracks)]
            commit(t, was)
            for s in slots:
                m.write(word_at(t, s), struct.pack(">H", LEFT))
            commit(t, d.type)
            ty = m.read(kit + 52 + STRIDE * t + TYPE_AT, 1)[0]
            got = {s: struct.unpack(">H", bytes(m.read(word_at(t, s), 2)))[0] for s in want}
            bad += [(t, was, "type", ty)] if ty != d.type else []
            bad += [(t, was, f"{label[s]} (slot {s})", f"{got[s]:#06x}, not {want[s]:#06x}") for s in want if got[s] != want[s]]
        report[e] = bad
        good = good and not bad
        print(f"{'FAIL' if bad else 'PASS'} {d.name}: picked from types {BEFORE} on tracks {tracks}, every knob at its default"
              + "".join(f"\n     track {t} from type {w}: {what} = {v}" for t, w, what, v in bad), flush=True)
    w, machines = Turns(m, panel, lay, kit, commit), dict(zip(RD.ENGINES, descs))
    w.rift = {d.type for d in descs}
    checks = {"stock's fine knobs, no RIFT machine turned yet": lambda: fine_bad(w, ui),
              **{f"steps {e}": lambda e=e, d=d: steps_bad(w, ui, e, d) for e, d in machines.items()},
              "choices": lambda: choices_bad(w, ui, machines),
              "changes": lambda: changes_bad(w, *tracks, machines["fascia"]),
              "stock's fine knobs after": lambda: fine_bad(w, ui),
              "every step asked for fits the machine": lambda: w.wrong or ([] if w.asked else ["none was asked for"])}
    for name, check in checks.items():
        report[name] = bad = check()
        good = good and not bad
        print(f"{'FAIL' if bad else 'PASS'} {name}" + "".join(f"\n     {x}" for x in bad[:40]), flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": good, "bad": report}, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
