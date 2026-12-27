# SPDX-License-Identifier: AGPL-3.0-or-later
"""FILTER 2 of a stereo voice (dnfw.filter2.right) against today's FILTER 2, in the SHARC runner, bit for bit
(docs/design/dsp-load/voice-chain.md, "FILTER 2 in stereo").

Three copies of one machine state (this tree's DSP image after a few blocks), then block by block wr_f2cap and wr_f2 alone, at
their own entries, with the blocks, notes, triggers and FILTER 2's words this script writes:

  left    today's code; every voice's block is the left input
  right   today's code; the block of a voice with a right side is the RIGHT input, of the others the left one
  ours    the stereo code, patched in through FILTER 2's own entry; the left input in the voices' blocks, the right one in the
          right blocks

Every block: ours' left blocks and FILTER 2's own words == "left"'s; the right blocks, the right histories and (at the end) the
right combs' delays == "right"'s; the registers the chain gets back == "left"'s. When a voice turns stereo, "right" is given that
voice's state from "left" (a comb's delay as stock clears it), which is the rule of a right side that starts.

The two inputs are different signals, so "the right is computed from the left" cannot pass. CASES says what each case turns.
"none" also gives the cost of the test alone; "whole" runs whole blocks (the frame to the output) with no stereo voice.
A control must be seen to fail: one bit of one right input; the start of a right side not noticed.

    DNFW_SELAS=selas python scripts/sharc_f2stereo_step.py --image STOCK.syx --digikit DIR [--case NAME ...] [--cost]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import random
import struct
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from typing import Any, NamedTuple

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

# the prototype's places, no build's: L1 (MACHINEDRUM's delay lines: no such machine plays here), the end of FILTER 2's own L1
# span, DDR after FILTER 2's, L2 code
VOICE_L1, DRY, RINGS, CODE_AT = 0x304000, 0x31B8C0, 0x84800000, 0x200F9000
VOICES, BLOCK, WARM = 16, 32, 3
TAIL = 80                                       # zeros (NOPs) after the code's last branch, as the loader leaves
HEARD = 1e-4
# case: (blocks, what it does)
CASES: dict[str, tuple[int, str]] = {
    "types serial": (6, "every type, every voice stereo, fixed settings, notes on blocks 1 and 4"),
    "types parallel": (6, "the same in PAR"),
    "same input": (5, "the right input is the left's: the right must be the left"),
    "left silenced": (5, "the left input is 0"),
    "types move": (12, "another type every two blocks, random settings, series or parallel, every block"),
    "settings move": (8, "each voice its type, random settings every block"),
    "voices turn": (14, "each voice its type; which voices are stereo changes every block"),
    "all moves": (18, "types, settings, series or parallel, ON, notes and the stereo voices, at random"),
    "not finite": (6, "infinities and NaNs in some right inputs: 0.0 there, the left untouched"),
    "refused": (24, "the deadline refuses every slot for two blocks, then the hold runs out"),
    "none": (4, "no stereo voice: today's words, and what the test costs"),
    "input control": (4, "one bit of one right input turned"),
    "start control": (5, "a right side that starts keeps its old history"),
    "whole": (6, "whole blocks of stockout's frames, no stereo voice: every output word of the DSP"),
}
FIXED = ("types serial", "types parallel", "same input", "left silenced", "settings move", "voices turn")     # every voice must be heard
MASKS = (0xFFFF, 0x5A3C, 0x0000, 0xA5C3, 0xFFFF, 0x0FF0, 0x3C5A, 0xF00F)
# what the chain gets back. Not M12: today's wr_f2 leaves the C functions' last value there too (a scratch register of theirs)
REGISTERS = [f"R{k}" for k in range(16)] + [f"I{k}" for k in range(16)] + [f"M{k}" for k in range(16) if k != 12] + ["MODE1", "ASTATX"]
ROUTE_FRAME = 0xA5A                             # the frame's slot map (sharc_f2stock_step)


class Voice(NamedTuple):
    """one voice's block: its FILTER 2 words, note, what is on"""
    knobs: dict[str, Any]
    on: bool
    par: bool
    note: float
    trig: bool
    stereo: bool


def f2w(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def w2f(w: int) -> float:
    return struct.unpack("<f", struct.pack("<I", w))[0]


def right_at():
    from dnfw.filter2 import design as D, right as RT
    from dnfw.voicechain import design as VD
    voice = VD.Right(mask=VOICE_L1, lanes=0, memory=0, blocks=VOICE_L1 + 0x100, rings=0, work=VOICE_L1 + 0x900, match=0)
    states = (D.DDR_END + 0xFF) & ~0xFF           # (2026-12-25: slot 15's ring after DDR_HI)
    inputs = states + VOICES * RT.REC_BYTES
    return RT.Right(voice=voice, dry=DRY, states=states, inputs=inputs, analog=inputs + VOICES * 4 * BLOCK, rings=RINGS)


def sw_of(name: str, label: str) -> int:
    """LABEL's address in the runner's image (a unit's: where preloaded() puts it)"""
    import gen_inserts_asm as GEN

    from dnfw.waverider import loader as LD
    at = ROOT / "csrc" / "waverider" / "sharc"
    meta = json.loads((at / f"{name}.json").read_text())
    base = meta["load_sw"]
    return int(LD.preloaded_sw(name, GEN.label_sw((at / f"{name}.asm").read_text(), meta["instruction_offsets"],
                                                  int(base, 16) if isinstance(base, str) else base, label)))


def patched(today: bytes, right: bool = True, twos: bool = False) -> tuple[bytes, dict[str, int]]:
    """TODAY's image with the stereo wr_f2 and wr_f2cap (RIGHT); TWOS: mono voices in pairs (dnfw.filter2.twos), in the same work memory"""
    import gen_inserts_asm as GEN
    import sharc_resolve_jumps as R
    import sharc_waverider_m3 as m3

    from dnfw.engines.analog2.filters import program as AP
    from dnfw.filter2 import design as D, program as P, twos as TW
    from dnfw.image import bootstream as BS
    from dnfw.image.sharc_object import load_bytes
    from dnfw.waverider import dsp, loader as LD
    at = right_at() if right else None
    pairs = TW.Twos(work=right_at().voice.work, dry=DRY) if twos else None
    name = "FILTER2"
    sw = 0xB80000 + (CODE_AT - 0x20000000) // 2
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        unit = P.unit_program(sw_of("a2f", AP.SLOT), sw_of("f2", P.GNONE), right=at, twos=pairs,
                              half_sw=sw_of("a2f", AP.HALF) if at or pairs else None)
        text, code, offs = R.resolve(unit, sw, work)
        _text, cap, cap_offs = R.resolve(P.cap_program(dsp.PING_SW, right=at), D.CAP_SW, work)
        jump, _ = m3._selas_line(f"JUMP {sw:#x};", work)
    places = {"pair at": int(GEN.label_sw(text, offs, sw, TW.PAIR))} if twos else {}
    if len(cap) > D.CAP_SPAN:
        raise SystemExit(f"the stereo wr_f2cap is {len(cap)} B, its span {D.CAP_SPAN}")
    if len(jump) != 6:
        raise SystemExit("the entry's JUMP is not 6 bytes")
    regions = BS.load_regions(today)
    if any(lo < CODE_AT + len(code) + TAIL and CODE_AT < lo + len(b) for lo, b in regions):
        raise SystemExit("the prototype's code lies on loaded bytes")
    entry = 0x20000000 + 2 * (sw_of("f2", LD.gtab_label(name, "run")) - 0xB80000)      # (f2.asm is in L2)
    first = entry & ~3
    was = bytearray(next(b[first - lo:first - lo + 12] for lo, b in regions if lo <= first and first + 12 <= lo + len(b)))
    was[entry - first:entry - first + 6] = load_bytes(jump)
    extra = (BS.block(CODE_AT, load_bytes(code) + bytes(TAIL)) + BS.block(D.CAP_L2, load_bytes(cap)) + BS.block(first, bytes(was)))
    return BS.insert_before_final(today, extra), {"unit bytes": len(code), "unit instructions": len(offs), "cap bytes": len(cap),
                                                  "cap instructions": len(cap_offs), **places}


class Rig:
    """the images and one captured state at wr_f2's entry"""

    def __init__(self, image: pathlib.Path, digikit: pathlib.Path, right: bool = True, twos: bool = False) -> None:
        import sharc_waverider_m5 as M

        from dnfw.filter2 import design as D, sides
        from dnfw.waverider import dsp, loader as LD
        self.M, self.m2, self.D = M, M.m2, D
        self.dk = M.m1.Digikit(digikit)
        M.fx.bind(str(digikit / "tools"))
        M.m4.IMAGE = image
        self.stock = M.m1.dn2_section7(image)
        built = LD.preloaded(dsp.section7(self.stock))
        # (a tree with the voice chain has the pairs or the stereo voices in its own unit: "today" is the mono pass there too)
        self.today = patched(built, right=False)[0] if sides.twos() else built
        self.stereo, self.size = patched(built, right, twos)
        self.sound, self.machines = M.m4.init_sound(image)
        self.back, self.next = D.RESUME_SW, dsp.PING_SW

    def frame(self, b: int) -> bytes:
        M = self.M
        f = M.base_frame(self.sound, self.machines, t0=4, trigger=False)
        for s in range(VOICES):
            f.put(ROUTE_FRAME + 2 * s, s)
            f.header(M.FR.MACHINE, s, 1)
            for i, w in self.machines.get(1, {}).items():
                f.param(s, i, w)
            f.header(M.FR.NOTE, s, 0x3C00 + 0x100 * (s % 7))
            if b == 1:
                f.trigger(s, masks=(34, 38))
        return bytes(f.to_bytes())

    def init(self, stream: bytes) -> Any:
        M = self.M
        M.OUT.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
            snap, m2mach = M.snapshot_path(self.dk, self.stock, pathlib.Path(tmp))
            return M.init_on(snap, m2mach, M.Image(self.dk, stream), warm=True)

    def warm(self, stream: bytes) -> "Copy":
        """WARM whole blocks on STREAM's image, stopped at wr_f2's entry"""
        state = self.init(stream)
        for b in range(WARM):
            r = self.M.m4.unpack_call(state, self.frame(b))
            res = self.M.fx.run(r, 40_000_000, self.M.fixups({}), stop_at={self.D.F2_SW} if b == WARM - 1 else ())
            ok = res[0] == "stop" if b == WARM - 1 else res[0] == "halt" and res[1].pc_sw == self.M.m4.UNPACK_RETURN
            if not ok:
                raise SystemExit(f"warm-up block {b}: {res[0]} {getattr(res[1], 'reason', res[1])}")
            state = r
        return Copy(self, state)


class Copy:
    """one of the three machines"""

    def __init__(self, rig: Rig, runner: Any) -> None:
        self.rig, self.r = rig, runner
        self.regs = dict(runner.state.uregs)
        self.bufs = [self.word(rig.D.BUFFERS + 4 * v) for v in range(VOICES)]

    def word(self, a: int) -> int:
        return (self.rig.m2.word(self.r.state, a) or 0) & 0xFFFFFFFF

    def words(self, a: int, n: int) -> list[int]:
        return [self.word(a + 4 * k) for k in range(n)]

    def put(self, a: int, ws) -> None:
        for k, w in enumerate(ws):
            self.rig.m2.poke(self.r.state, a + 4 * k, w)

    def registers(self) -> list[int]:
        """what the chain gets back (the second data registers are scratch in stock's own stages)"""
        return [int(self.rig.m2.word_reg(self.r, n) or 0) & 0xFFFFFFFF for n in REGISTERS]

    def go(self, pc: int, stop: int) -> int:
        """PC to STOP from the captured registers -> instructions"""
        r = self.r.fresh_call(pc)
        r.state.uregs.clear()
        r.state.uregs.update(self.regs)
        res = self.rig.M.fx.run(r, 4_000_000, self.rig.M.fixups({}), stop_at={stop})
        if res[0] != "stop":
            raise RuntimeError(f"from {pc:#x}: {res[0]} {getattr(res[1], 'reason', res[1])} at {getattr(res[1], 'pc_sw', 0):#x}")
        self.r = r
        return int(res[2])


# -- what a case plays -------------------------------------------------------------------------------------------------------

TYPES = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 5, 5, 1, 3, 2)     # by voice; LEGACY three times (its TYPE 0, 1, 2)
G = (40, 0, 70, 40, 0, 90, 0, 32, 64, 90, 127, 1, 2, 100, 20, 0)
BANDS = ((0, 127, 0), (40, 100, 0), (40, 100, 1), (20, 90, 1), (10, 110, 0), (10, 100, 1), (5, 120, 0), (0, 127, 1))


def fixed(v: int) -> dict[str, Any]:
    base, wdth, bwrt = BANDS[(v + v // 8) % len(BANDS)]
    return dict(typ=TYPES[v], g=G[v], freq=70.0 + v, res=20 + 6 * v, env=70 + 3 * v, key=5 * v, drive=3 * v, mix=127 - 5 * v, atk=2 * v,
                dec=70, sus=60, rel=60, dly=0, rset=v & 1, base=base, wdth=wdth, bwrt=bwrt)


def anyknobs(rnd: random.Random, typ: int) -> dict[str, Any]:
    r = rnd.randrange
    return dict(typ=typ, g=r(128), freq=rnd.uniform(0, 127), res=r(128), env=r(128), key=r(128), drive=r(128), mix=rnd.choice((0, 127, r(128))),
                atk=r(128), dec=r(128), sus=r(128), rel=r(128), dly=rnd.choice((0, r(128))), rset=r(2), base=r(128), wdth=r(128), bwrt=r(2))


def voice(case: str, b: int, v: int) -> Voice:
    rnd = random.Random(f"{case} {b} {v}")
    slow = random.Random(f"{case} {b // 2} {v}")
    trig, note = b in (1, 4), 40.0 + 3 * v
    knobs, on, par, stereo = fixed(v), True, case == "types parallel", True
    if case in ("types move", "all moves"):
        knobs = anyknobs(rnd, slow.choice(tuple(range(1, 12)) + ((0, 12, 15) if case == "all moves" else ())))
        par, trig, note = rnd.random() < 0.5, rnd.random() < 0.3, rnd.uniform(12, 108)
    if case == "settings move":
        knobs = {**anyknobs(rnd, TYPES[v]), "mix": 100, "freq": rnd.uniform(60, 127), "wdth": 127, "base": rnd.randrange(30)}
        par = rnd.random() < 0.5
    if case == "all moves":
        on, stereo = slow.random() < 0.85, rnd.random() < 0.6
    if case == "voices turn":
        stereo, par = bool(MASKS[b % len(MASKS)] >> v & 1), bool(v & 1)
    if case == "start control":
        stereo = b != 2
    if case == "none":
        stereo = False
    return Voice(knobs, on, par, note, trig, stereo)


def signal(case: str, b: int, v: int, side: int, raw: bool) -> list[int]:
    """a voice's block on SIDE (RAW: the render as it enters the chain, for PAR)"""
    if side == 0 and case == "left silenced":
        return [0] * BLOCK
    who = 0 if case == "same input" else side
    rnd = random.Random(f"{b} {v} {who} {raw}")
    f = 2 * math.pi * (110 + 37 * v + 211 * who) / 48000
    level = 0.4 if raw else 0.05
    out = [f2w(level * (math.sin(f * (32 * b + k)) + 0.5 * math.sin(3.7 * f * (32 * b + k)) + rnd.uniform(-0.4, 0.4))) for k in range(BLOCK)]
    if case == "not finite" and side == 1 and b in (2, 3) and v % 3 == 0:
        out[7 + v] = (0x7F800000, 0x7FC00000, 0xFF800000)[(v // 3 + b) % 3]
    return out


# -- the comparison ----------------------------------------------------------------------------------------------------------

def give(c: Copy, case: str, b: int, vs: list[Voice]) -> None:
    """block B's words that every copy gets alike: FILTER 2's, the notes, the frame's masks"""
    D = c.rig.D
    c.put(D.pkt_ddr(), [D.MAGIC | b, sum(1 << v for v, x in enumerate(vs) if x.on) | sum(1 << 16 + v for v, x in enumerate(vs) if x.par)])
    for v, x in enumerate(vs):
        c.put(D.slots_ddr() + 4 * D.SLOT_PKT * v, D.pack_slot(**x.knobs))
        c.put(D.NOTES + 4 * v, [f2w(x.note)])
    trig = sum(1 << v for v, x in enumerate(vs) if x.trig)
    off = 0xFFFF if b == 3 else 0
    c.put(D.TRIG_WORD, [trig << D.TRIG_SHIFT])
    c.put(D.NOTE_WORD, [trig << D.NOTE_SHIFT])
    c.put(D.OFF_WORD, [off << D.OFF_SHIFT])


def own_words(D) -> list[int]:
    """the addresses of FILTER 2's words a block leaves for the next: its slots' states (not the spare words the stereo code
    keeps its own in), the ANALOG and stock types' and the band's"""
    from dnfw.filter2 import right as RT
    spare = set(RT.W.values())
    out = [a for a in range(D.STATE, D.STATE + VOICES * D.SLOT_BYTES, 4) if a not in spare]
    out += range(D.A2_STATE, D.A2_STATE + VOICES * D.A2_SLOT_BYTES, 4)
    out += range(D.STOCK_DDR, D.STOCK_DDR + VOICES * D.STOCK_STRIDE, 4)
    return out + list(range(D.BW_DDR, D.BW_DDR + VOICES * D.BW_STRIDE, 4))


def start(left: Copy, right: Copy, ours: Copy, v: int, typ: int) -> None:
    """voice V turns stereo: "right" takes the left's state before the block; a comb's delay: ours' own, cleared as stock clears"""
    D, at = left.rig.D, right_at()
    for a, n in ((D.STOCK_DDR + D.STOCK_STRIDE * v, D.STOCK_STRIDE // 4), (D.BW_DDR + D.BW_STRIDE * v, 8),
                 (D.A2_STATE + D.A2_SLOT_BYTES * v, D.A2_SLOT_BYTES // 4), (D.STATE + D.SLOT_BYTES * v + 4 * D.TTAG, 1)):
        right.put(a, left.words(a, n))
    if typ in (4, 6):
        right.put(D.ring(v), ours.words(D.side_ring(at.rings, v), D.RING_WORDS))


def comb_clear(right: Copy, v: int) -> None:
    from dnfw.voicechain import design as VD
    D = right.rig.D
    for off, value in VD.COMB_CLEAR:
        right.put(D.STOCK_DDR + D.STOCK_STRIDE * v + off, [value])


def histories(c: Copy, at, v: int, typ: int, right: bool) -> list[int]:
    """the words voice V's filter and band keep, of the right side (RIGHT: in ours' records) or of a mono copy"""
    from dnfw.filter2 import right as RT
    from dnfw.voicechain import design as VD
    D = c.rig.D
    rec, st = at.states + RT.REC_BYTES * v, D.STOCK_DDR + D.STOCK_STRIDE * v
    band = c.words(rec + RT.BAND + 24 if right else D.BW_DDR + D.BW_STRIDE * v + 24, 2)
    if typ >= 7:
        return band + c.words(at.analog + D.A2_SLOT_BYTES * v if right else D.A2_STATE + D.A2_SLOT_BYTES * v, 13)
    key = RT.LOOP_OF[typ]
    skip = {3: (0x48, 0x64, 0x80, 0x9C, 0xB8, 0xD4), 4: (0x10,)}.get(key, ())      # (ramps: settings, kept in the left's)
    return band + [c.word((rec if right else st) + off) for off in VD.HISTORY[key] if off not in skip]


def off_at(rows: dict[str, list], what: str, b: int, want: list[int], got: list[int], per: int = 0) -> None:
    bad = [i for i, (x, y) in enumerate(zip(want, got, strict=True)) if x != y]
    if bad:
        where = sorted({i // per for i in bad}) if per else []
        rows.setdefault(what, []).append((b, len(bad), where, [f"{i}:{want[i]:x}/{got[i]:x}" for i in bad[:3]]))


def play(rig: Rig, case: str) -> dict[str, Any]:
    from dnfw.filter2 import right as RT
    from dnfw.perc import guard
    from dnfw.voicechain import design as VD
    D, at = rig.D, right_at()
    left, ours = rig.warm(rig.today), rig.warm(rig.stereo)
    right = rig.warm(rig.today)
    for c in (left, right, ours):
        c.put(guard.INS_DEADLINE, [0])
        c.put(at.states, [0] * (VOICES * RT.REC_BYTES // 4))
    words = own_words(D)
    mm = {D.STOCK_DDR + D.STOCK_STRIDE * v + 4 * k for v in range(VOICES) for k in VD.MM_SCRATCH}
    rows: dict[str, list] = {}
    counts: list[tuple[int, ...]] = []
    heard: list[set[int]] = [set(), set()]
    valid, seen = 0, set()
    for b in range(CASES[case][0]):
        vs = [voice(case, b, v) for v in range(VOICES)]
        mask = sum(1 << v for v, x in enumerate(vs) if x.stereo)
        ran = [x.on and 1 <= x.knobs["typ"] <= 11 for x in vs]
        refused = case == "refused" and b in (2, 3)
        if any(x.on or x.par for x in vs):
            valid &= mask
        fresh = [v for v in range(VOICES) if ran[v] and mask >> v & 1 and not valid >> v & 1]
        for c in (left, right, ours):
            give(c, case, b, vs)
            c.put(guard.INS_DEADLINE, [1 if refused else 0])
            c.put(guard.MARK0, [0])
        ours.put(at.voice.mask, [mask])
        if case == "start control" and b == 3:
            ours.put(RT.W["valid"], [0xFFFF])
        for v in fresh:
            start(left, right, ours, v, vs[v].knobs["typ"])
            if vs[v].knobs["typ"] in (4, 6):
                comb_clear(right, v)
        if not refused:
            valid |= sum(1 << v for v in range(VOICES) if ran[v] and mask >> v & 1)
        n = [0, 0, 0]
        for raw in (True, False):
            for v in range(VOICES):
                sides = [signal(case, b, v, side, raw) for side in (0, 1)]
                left.put(left.bufs[v], sides[0])
                right.put(right.bufs[v], sides[mask >> v & 1])
                ours.put(ours.bufs[v], sides[0])
                turned = 0x00400000 if case == "input control" and (b, v, raw) == (2, 0, False) else 0
                ours.put(at.voice.blocks + 4 * BLOCK * v, [w ^ turned if k == 5 else w for k, w in enumerate(sides[1])])
            pc, stop = (D.CAP_SW, rig.next) if raw else (D.F2_SW, rig.back)
            for k, c in enumerate((left, right, ours)):
                n[k] += c.go(pc, stop)
        counts.append(tuple(n))
        stereo = [v for v in range(VOICES) if mask >> v & 1]
        lefts = [[c.words(c.bufs[v], BLOCK) for v in range(VOICES)] for c in (left, right, ours)]
        rights = [ours.words(at.voice.blocks + 4 * BLOCK * v, BLOCK) for v in range(VOICES)]
        off_at(rows, "left blocks", b, sum(lefts[0], []), sum(lefts[2], []), BLOCK)
        off_at(rows, "right blocks", b, [w for v in range(VOICES) for w in (lefts[1][v] if v in stereo else [0] * BLOCK)],
               [w for v in range(VOICES) for w in (rights[v] if v in stereo else [0] * BLOCK)], BLOCK)
        if case == "same input":
            off_at(rows, "right against left", b, sum(lefts[2], []), sum(rights, []), BLOCK)
        off_at(rows, "FILTER 2's own words", b, [0 if a in mm else left.word(a) for a in words], [0 if a in mm else ours.word(a) for a in words])
        off_at(rows, "registers", b, left.registers(), ours.registers())
        if case != "not finite":                # (a NaN's own bits may differ in a state; the blocks are compared)
            for v in stereo:
                if ran[v]:
                    t = vs[v].knobs["typ"]
                    off_at(rows, f"right history, type {t}", b, histories(right, at, v, t, False), histories(ours, at, v, t, True))
        for v in range(VOICES):
            seen.add((vs[v].knobs["typ"], vs[v].par, bool(mask >> v & 1)))
            for side, blk in ((0, lefts[2][v]), (1, rights[v])):
                if any((w & 0x7FFFFFFF) > f2w(HEARD) for w in blk) and (not side or v in stereo):
                    heard[side].add(v)
    for v in range(VOICES):
        t = vs[v].knobs["typ"]
        if t in (4, 6) and ran[v]:
            a = D.ring(v)
            off_at(rows, "a comb's delay, left", b, left.words(a, D.RING_WORDS), ours.words(a, D.RING_WORDS))
            if mask >> v & 1:
                off_at(rows, "a comb's delay, right", b, right.words(a, D.RING_WORDS), ours.words(D.side_ring(at.rings, v), D.RING_WORDS))
    return {"case": case, "diff": rows, "heard": [len(h) for h in heard], "blocks": len(counts), "counts": counts, "sets": len(seen), **rig.size}


def whole(rig: Rig) -> dict[str, Any]:
    """whole blocks, FILTER 2 on every voice, no stereo voice: every output word, and the instructions"""
    import sharc_stockout_step as SO
    M, at = rig.M, right_at()
    vs = [Voice(fixed(v), True, bool(v & 1), 60.0, False, False) for v in range(VOICES)]
    runs = []
    frames = SO.scenario(rig.sound, rig.machines, 16, CASES["whole"][0], globals_random=True, silence=None)
    for stream in (rig.today, rig.stereo):
        c = Copy(rig, rig.init(stream))
        give(c, "whole", 1, vs)
        c.put(at.voice.mask, [0])
        caps, state = [], c.r
        for b in range(CASES["whole"][0]):
            reply: dict[str, int] = {}

            def at_out(r, reply=reply) -> None:
                reply["at"] = M.m2.word_reg(r, "R12")
                SO.mark_tx(M.m2, r.state)
            r = M.m4.unpack_call(state, frames(b))
            res = M.fx.run(r, 40_000_000, M.fixups({SO.OUTPUT_CALL_SW: at_out}))
            if res[0] != "halt" or res[1].pc_sw != M.m4.UNPACK_RETURN:
                raise RuntimeError(f"whole block {b}: {res[0]} {getattr(res[1], 'reason', res[1])}")
            state = r
            now = Copy(rig, r)
            blocks = [w for a in now.bufs for w in now.words(a, BLOCK)]
            caps.append(({**SO.outputs(M.m2, r.state, reply.get("at")), "voices": blocks}, res[2]))
        runs.append(caps)
    rows: dict[str, list] = {}
    for b, ((x, _n), (y, _m)) in enumerate(zip(*runs, strict=True)):
        for key in x:
            off_at(rows, key, b, list(x[key] or ()), list(y[key] or ()))
    sound = sorted({key for x, _n in runs[0] for key in x if any((w & 0x7FFFFFFF) > f2w(HEARD) for w in x[key] or ())})
    heard = {v for x, _n in runs[0] for v in range(VOICES)
             if any((w & 0x7FFFFFFF) > f2w(HEARD) for w in x["voices"][BLOCK * v:BLOCK * (v + 1)])}
    return {"case": "whole", "diff": rows, "heard": [len(heard), 0], "blocks": len(runs[0]), "sets": 1, "sound": sound,
            "counts": [(n, n, m) for (_x, n), (_y, m) in zip(*runs, strict=True)], **rig.size}


def cost(rig: Rig) -> list[dict[str, Any]]:
    """one voice ON, by type: instructions of wr_f2 (and wr_f2cap for PAR) over the same with nothing ON, a steady block"""
    at, rows = right_at(), []
    steady = 5
    for typ, g in ((1, 40), (2, 0), (3, 70), (4, 40), (5, 0), (6, 90), (7, 32), (8, 32), (9, 32), (10, 32), (11, 32)):
        for par in (False, True):
            row: dict[str, Any] = {"type": typ, "par": par}
            for name, stream, mask in (("mono", rig.today, 0), ("ours, mono", rig.stereo, 0), ("ours, stereo", rig.stereo, 1)):
                c = rig.warm(stream)
                got = []
                for b in range(steady + 3):
                    on = b < steady + 1             # the last two: nothing ON (its first block still counts as the others)
                    vs = [Voice({**fixed(3), "typ": typ, "g": g, "base": 0, "wdth": 127, "bwrt": 0}, on and v == 0, par and on and v == 0, 60.0,
                                b == 0 and v == 0, False) for v in range(VOICES)]
                    give(c, "cost", b, vs)
                    c.put(at.voice.mask, [mask])
                    n = 0
                    for raw in (True, False):
                        for v in range(VOICES):
                            c.put(c.bufs[v], signal("cost", b, v, 0, raw))
                            c.put(at.voice.blocks + 4 * BLOCK * v, signal("cost", b, v, 1, raw))
                        n += c.go(rig.D.CAP_SW if raw else rig.D.F2_SW, rig.next if raw else rig.back)
                    got.append(n)
                row[name] = got[steady] - got[steady + 2]
                row[name + ", start"] = max(got[0], got[1]) - got[steady + 2]
            rows.append(row)
    return rows


def run_case(job: tuple[str, pathlib.Path, pathlib.Path, bool]) -> dict[str, Any]:
    case, image, digikit, twos = job
    rig = Rig(image, digikit, twos=twos)
    if case == "cost":
        return {"case": case, "rows": cost(rig), **rig.size}
    try:
        return whole(rig) if case == "whole" else play(rig, case)
    except RuntimeError as e:
        return {"case": case, "halt": str(e)}


def rules(image: pathlib.Path, skill: pathlib.Path, right: bool = True, twos: bool = False) -> int:
    """the hardware rules (gate_hwrules.py's, the same checkout) on the stereo code, against today's image"""
    import sharc_waverider_m5 as M

    from dnfw.filter2 import design as D
    from dnfw.waverider import dsp, loader as LD
    today = LD.preloaded(dsp.section7(M.m1.dn2_section7(image)))
    stereo, size = patched(today, right, twos)
    with tempfile.TemporaryDirectory() as tmp:
        at = pathlib.Path(tmp)
        (at / "repos").mkdir()
        (at / "repos" / "dnfw").symlink_to(ROOT)
        (at / "extracted").mkdir()
        (at / "extracted" / "section_7.bin").write_bytes(today)
        os.environ["DN2_WORKSPACE"] = tmp
        sys.path.insert(0, str(skill / "skills" / "digitone-2-modding-skill" / "scripts"))
        import dn2frame
        import hwrules
        sw = 0xB80000 + (CODE_AT - 0x20000000) // 2
        spans = [(sw, sw + size["unit bytes"] // 2), (D.CAP_SW, D.CAP_SW + size["cap bytes"] // 2)]
        new, old = dn2frame.image_from_sec7(stereo), dn2frame.image_from_sec7(today)
        bad = hwrules.new_violations(new, old, spans)
        n = sum(1 for a, b in spans for i in new.linear(a, end=b, stop_invalid=False) if i.sw < b)
    print(f"{'FAIL' if bad else 'PASS'}: {n} instructions of the stereo code, {len(bad)} hardware-rule violations")
    for row in bad[:20]:
        print(f"     {row}")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--case", choices=list(CASES), action="append")
    ap.add_argument("--cost", action="store_true", help="one voice's instructions by type, instead of the cases")
    ap.add_argument("--rules", type=pathlib.Path, metavar="SKILL_DIR", help="the hardware rules on the stereo code, instead of the cases")
    ap.add_argument("--twos", action="store_true", help="the mono voices in pairs too (dnfw.filter2.twos)")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args()
    if a.rules:
        return rules(a.image, a.rules, twos=a.twos)
    jobs = [(c, a.image, a.digikit, a.twos) for c in (["cost"] if a.cost else a.case or list(CASES))]
    failed = False
    with ProcessPoolExecutor(a.jobs) as pool:
        for r in pool.map(run_case, jobs):
            if r["case"] == "cost":
                for row in r["rows"]:
                    print(json.dumps(row))
                continue
            if "halt" in r:
                print(f"FAIL {r['case']}: {r['halt']}", flush=True)
                failed = True
                continue
            control = "control" in r["case"]
            loud = r["case"] not in FIXED or r["heard"] == [0 if r["case"] == "left silenced" else VOICES, VOICES]
            only_right = all("right" in k for k in r["diff"])
            ok = loud and (bool(r["diff"]) and only_right if control else not r["diff"])
            failed |= not ok
            left, right, ours = r["counts"][-1]
            print(f"{'PASS' if ok else 'FAIL'} {r['case']} ({CASES[r['case']][1]}): "
                  f"{'every word the same' if not r['diff'] else 'differs'}, {r['blocks']} blocks, voices heard left {r['heard'][0]} right {r['heard'][1]}, "
                  f"{r['sets']} type/mode/side sets, instructions in the last block: left {left}, right {right}, ours {ours}", flush=True)
            if "sound" in r:
                print(f"     with sound in them: {', '.join(r['sound'])}")
            for key, rows in r["diff"].items():
                print(f"     {key}: {json.dumps(rows[:3])}", flush=True)
            size = {k: v for k, v in r.items() if "bytes" in k or k.endswith("instructions")}
    if not a.cost and not failed:
        print(f"code: {size}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
