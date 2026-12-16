"""pararow: a PARA engine voice's row reaches the DSP exactly as pv_out wrote it, whatever else writes those frame words
(2026-12-14, the up099 merge; upstream v0.99's slotedge on ANALOG 2 / JUNO: the row words 50..61 decide the chord).

The row (csrc/para/one.c pv_out) travels in the voice's own frame words, slots 50..61 (FM TONE's SYN records; none of
our machines reads them as a parameter). Stock writes the smoother's output OUT (0x800068e4), the frame's source, in
three places a frame after the smoother: the LFO evaluator (an LFO's DEST cell, clamped 0..0x7f00), our matrix's routes
(mx_eval, the same), and the slides (a sliding p-lock's cell, slide.c). Records 58..61 also have CCs and every one of
them is a valid LFO destination (the modulation mask 0x1e00 in stock 1.12's record table), and a sound dump can carry
any DEST. A write there after pv_out would change the row the DSP reads (a live chord word clamped to 0x7f00 ends the
chord). So pv_out runs last, after mod_eval (the evaluator, the matrix, the slides before them).

On the coupled harness (the ColdFire alone: the build's UI, sequencer and audio ISR), track 3 on ENGINE with PARA ON
and a 3-note chord held on the KEYBOARD, the chord's voice V:

 control  no writer: the frame's words 50..61 of V (0x80005e60 + 168 + 146 V + 2 slot, as built) = pv_row(V), every
          frame, and the chord is live in them (bit 15 of halfword 0)
 lfo      V's LFO1 DEST = slot 50 (the chord word), LFO2 DEST = slot 55 (a place), full depth, fast (stock's route 1
          in V's voice row), and LFO3 DEST = slot 40 (not ours: the writer's own control)
 matrix   routes of the track's sound (our matrix): LFO1 -> 50, LFO1 -> 55, LFO1 -> 40
 slide    V's slide (sl_v, as trigger() leaves it for a sliding lock): 50 and 55 from 0 to 0x7f00, and 40
Each writer: the row = pv_row(V) in every frame, and slot 40 moves in the frame (the writer works). Last line PASS or
FAIL. A build with pv_out inside sl_smooth (before the evaluator) fails lfo, matrix and slide.
pv_out runs on order 4's stack (K, hooks.S mod_eval): the deepest byte the stack writes there in the scenarios (as
emulib/srampool.py counts it) must leave emu_srampool.py's K_ROOM (a level-6 and a level-7 handler's frames) above
the guard.

Usage (bench, the build's own snapshot):
  python -u scripts/emu_pararow.py --build X.syx --stock 1.12.syx --snapshot S [--engine 51|57] [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
PL = importlib.import_module("emu_coupled_paralive")      # its Live (track 3, PARA ON, KEYBOARD) and keys
MO = importlib.import_module("emu_modulation")            # the voice rows' cells: SRC, STATE, OUT, idx, slot
SM = importlib.import_module("dnfw.sampler.machines")     # MIRROR: sl_v lives there

ROW, ROW_N = 50, 12                                       # one.c PV_ROW_SLOT, PV_ROW_WORDS x 2
PLACE = 55                                                # a place's word (halfword 5: place 4)
CONTROL = 40                                              # a slot the row is not: the writer's own control
FRAME_SLOT0, FRAME_STRIDE = 168, 146                      # the frame's voice records (dnfw.perc.machines.frame_offset)
TOP, ATT_FULL = 0x7F00, 0x7FFE
ROUTES_TAG = 0x0010                                       # WT_MX_ROUTES (csrc/wishes/wish.h)
SLIDE_SIZE = 518                                          # struct slide: n, units, prog, mul, slot[101], from[101], to[101]
SP_K, K_BYTES, K_GUARD, K_ROOM = 0x800066E0, 512, 16, 160   # csrc/include/sram_pool.h; scripts/emu_srampool.py's room
OK: list[bool] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    OK.append(bool(ok))
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""), flush=True)
    return bool(ok)


class Rows:
    def __init__(self, L):
        self.L, self.c = L, L.c
        self.buf = self.c.machine.alloc(4 * (ROW_N // 2))

    def frame_word(self, v: int, slot: int) -> int:
        at = FRAME_SLOT0 + FRAME_STRIDE * v + 2 * slot
        return struct.unpack_from(">H", self.c.last_frame, at)[0]

    def frame_row(self, v: int) -> list[int]:
        return [self.frame_word(v, ROW + k) for k in range(ROW_N)]

    def pv_row(self, v: int) -> list[int]:
        self.c.call(self.L.lay["pv_row"], v, self.buf)
        w = struct.unpack(f">{ROW_N // 2}I", self.c.read(self.buf, 2 * ROW_N))
        return [h for x in w for h in (x & 0xFFFF, x >> 16)]

    def watch(self, v: int, periods: int) -> dict:
        """PERIODS periods: per frame, the row as sent against pv_row(V), and the control slot as sent"""
        bad, ctl, live = [], set(), 0
        for k in range(periods):
            if not self.c.periods(1):
                break
            got, want = self.frame_row(v), self.pv_row(v)
            if got != want:
                bad.append((k, [f"{x:04x}" for x in got], [f"{x:04x}" for x in want]))
            ctl.add(self.frame_word(v, CONTROL))
            live += bool(want[0] & 0x8000)
        return {"frames": periods, "row_differs": len(bad), "first": bad[:3], "control_values": len(ctl),
                "live_frames": live}


def k_stack_watch(c) -> list[int]:
    """the lowest byte the stack writes in K (a write into K while the SP is in K, above its guard), as
    emulib/srampool.py counts "K low": K is borrowed SRAM, stock writes it outside the ISR, so no painting"""
    import unicorn                                        # (the coupled harness's own emulator)
    from unicorn import m68k_const as UK
    low = [SP_K + K_BYTES]

    def w(uc, _access, addr, _size, _value, _user):
        sp = uc.reg_read(UK.UC_M68K_REG_A7)
        if SP_K <= sp <= SP_K + K_BYTES and SP_K + K_GUARD <= addr < low[0]:
            low[0] = addr
    c.uc.hook_add(unicorn.UC_HOOK_MEM_WRITE, w, None, SP_K, SP_K + K_BYTES - 1)
    return low


def cells(c, v: int, values: dict[int, int]) -> dict[int, tuple]:
    """voice V's cells SLOT = VALUE as target, smoother state and output (a settled cell); -> what they held"""
    old = {}
    for s, val in values.items():
        i = MO.idx(v, s)
        old[s] = (c.read(MO.SRC + 2 * i, 2), c.read(MO.STATE + 4 * i, 4), c.read(MO.OUT + 2 * i, 2))
        c.poke(MO.SRC + 2 * i, struct.pack(">H", val))
        c.poke(MO.STATE + 4 * i, struct.pack(">I", val << 16))
        c.poke(MO.OUT + 2 * i, struct.pack(">H", val))
    return old


def restore(c, v: int, old: dict[int, tuple]) -> None:
    for s, (src, st, out) in old.items():
        i = MO.idx(v, s)
        c.poke(MO.SRC + 2 * i, src)
        c.poke(MO.STATE + 4 * i, st)
        c.poke(MO.OUT + 2 * i, out)


def lfo_cells(lfo: int, dest: int, dep: int) -> dict[int, int]:
    return {MO.slot(lfo, "SPD"): 0x7800, MO.slot(lfo, "MULT"): 6 << 8, MO.slot(lfo, "FADE"): 0x4000,
            MO.slot(lfo, "DEST"): dest << 8, MO.slot(lfo, "WAVE"): 1 << 8, MO.slot(lfo, "SPH"): 0,
            MO.slot(lfo, "MODE"): 0, MO.slot(lfo, "DEP"): dep}


def put_routes(L, routes: list[tuple[int, int, int]]) -> int:
    c = L.c
    val = b"".join(struct.pack(">BBH", src, slot, dep) for src, slot, dep in routes)
    buf = c.machine.alloc(max(4, len(val)))
    c.poke(buf, val)
    r = c.call(L.lay["wish_put"], L.snd, ROUTES_TAG, buf, len(val))[0] & 0xFFFFFFFF
    c.call(L.lay["mx_poll"])
    return r


def scenario(L, R, name: str, v: int, periods: int, rep: dict) -> None:
    r = R.watch(v, periods)
    rep[name] = r
    check(f"{name}: the row as sent is pv_row({v}) in every frame", r["row_differs"] == 0 and r["frames"] == periods,
          f"{r['row_differs']} of {r['frames']} differ, first {r['first'][:1]}")
    if name != "control":
        check(f"{name}: the writer works (slot {CONTROL} moves in the frame)", r["control_values"] >= 3,
              f"{r['control_values']} values")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--engine", type=int, default=51, help="ANALOG 2 51, JUNO 57")
    p.add_argument("--periods", type=int, default=90)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.dsp = False
    PL.A2 = a.engine
    L = PL.Live(a)
    L.setup()
    c = L.c
    rep: dict = {"engine": a.engine}
    L.keys(PL.KEY_CODES[:3], True)                # a 3-note chord, held
    c.periods(12)
    v = L.cur()
    ch = L.chord(v) if v >= 0 else {}
    check("a 3-note chord, live, on one voice", v >= 0 and ch.get("live") and len(ch.get("places", [])) == 3,
          f"voice {v}, {ch}")
    if v < 0:
        print("FAIL", flush=True)
        return 1
    R = Rows(L)
    k_low = k_stack_watch(c)                     # order 4's stack (mod_eval, pv_out on it): its deepest write
    scenario(L, R, "control", v, a.periods, rep)
    check("control: the chord is live in the row as sent", rep["control"]["live_frames"] == a.periods,
          f"{rep['control']['live_frames']} of {a.periods}")

    old = cells(c, v, {**lfo_cells(1, ROW, TOP), **lfo_cells(2, PLACE, TOP), **lfo_cells(3, CONTROL, TOP)})
    scenario(L, R, "lfo", v, a.periods, rep)
    restore(c, v, old)

    old = cells(c, v, {**lfo_cells(1, 0, ATT_FULL)})          # LFO1 running, its own DEST none: the routes' source
    r = put_routes(L, [(0, ROW, TOP), (0, PLACE, TOP), (0, CONTROL, TOP)])
    check("matrix: the routes put in the track's sound record", r == 0, f"{r:#x}")
    scenario(L, R, "matrix", v, a.periods, rep)
    put_routes(L, [])
    restore(c, v, old)

    sw = SM.MIRROR + 0x440000 + SLIDE_SIZE * v                # slide.c sl_v (in the mirror)
    slots = (ROW, PLACE, CONTROL)
    raw = bytearray(SLIDE_SIZE)
    struct.pack_into(">HHII", raw, 0, 0, 2000, 0, 0x100)    # n 0 first (trigger() writes the slide, then n)
    for k, s in enumerate(slots):
        raw[12 + k] = s
        struct.pack_into(">H", raw, 114 + 2 * k, 0)
        struct.pack_into(">H", raw, 316 + 2 * k, TOP)
    old_slide = c.read(sw, SLIDE_SIZE)
    old_on = c.read(L.lay["sl_on"] + v, 1)
    src_old = {s: c.read(MO.SRC + 2 * MO.idx(v, s), 2) for s in slots}
    for s in slots:
        c.poke(MO.SRC + 2 * MO.idx(v, s), struct.pack(">H", TOP))   # the lock's value: the slide's target
    c.poke(sw, bytes(raw))
    c.poke(L.lay["sl_on"] + v, b"\x01")
    c.poke(sw, struct.pack(">H", len(slots)))
    scenario(L, R, "slide", v, min(a.periods, 60), rep)
    c.poke(sw, old_slide)
    c.poke(L.lay["sl_on"] + v, old_on)
    for s, b in src_old.items():
        c.poke(MO.SRC + 2 * MO.idx(v, s), b)

    depth = SP_K + K_BYTES - k_low[0]
    rep["k_depth"] = depth
    check(f"order 4's stack: {depth} of {K_BYTES - K_GUARD} bytes used, {K_ROOM} left for a level-6 and a level-7 frame",
          0 < depth <= K_BYTES - K_GUARD - K_ROOM, f"deepest {depth} B with every writer and a live chord")
    rep["halt"], rep["faults"] = c.halt, len(c.faults())
    check("no halt, no fault", not c.halt and not c.faults(), f"halt {c.halt}, faults {len(c.faults())}")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
    ok = all(OK)
    print(f"{sum(OK)} of {len(OK)} checks pass", flush=True)
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
