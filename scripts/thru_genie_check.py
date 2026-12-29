# SPDX-License-Identifier: AGPL-3.0-or-later
"""(2.2) THRU's genie (dnfw.thru.genie) in the SHARC runner against its run-mode model, bit for bit; its lamp; its ColdFire
module on the host.

    python scripts/thru_genie_check.py unit                    the unit: assembles, relocates, its memory
    python scripts/thru_genie_check.py run CASE [CASE ...]     each case bit for bit against the model, its cost a block
    python scripts/thru_genie_check.py lamp                    the lamp file (its ColdFire module built) through lamp.library
    python scripts/thru_genie_check.py gate --digikit DIR --json OUT     the ship_gate step `thru`

In the bench container (selas, m68k gcc, digikit's SHARC runner under DNFW_DIGIKIT_SHARC). Reports: out/thru/<case>.json
(DNFW_THRU_OUT). The unit runs as the RIFT walk runs a genie (dnfw.rift.walk): the frame at the frame copy, the slot in
T_WORD, FRESH_WORD 1 on the first block, the block counter, RET_WORD = a stub's address - 1; once for every THRU slot of the
block, in slot order. The model (dnfw.thru.genie.Model) gets the same words. Each slot's 32 output words and its 32 right
words, the voice chain's MASK and every track's and slot's words of THRU must be the model's, every block. The sources are
a sine a tap (each track's panned block, MAIN, IN), new every block; each case also checks what it is for against the
sources themselves (a slot plays its source's block x its gain; a refused one is silent), so a model and a unit wrong alike
fail too.

Cost: runner instructions + 0.9 x (4 L2 + 10 DDR reads and writes) (docs/design/dsp-load/voice-chain.md's clock model),
summed over the block's THRU slots; 1 point = 18,540 cycles (dnfw.load.points). Not measured on a DN2.
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import tempfile
import time

import voyce_genie_check as VC     # the unit's resolve with its multifunction check, the memory counter (it puts src/ on
from dnfw import srcsel as S       # the path, as PYTHONPATH=src does in the gate)
from dnfw.perc.dsl import bits, flt
from dnfw.thru import genie as G
from dnfw.thru import words as W

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(os.environ.get("DNFW_THRU_OUT", ROOT / "out" / "thru"))
LINK = {0: 0x90000000, 1: 0x91000000, 2: 0x92000000}       # reloc.area_link(j)
# area 0 in lou.TAB (L2), the const area at a free DDR place of the bench, area 2 (the selector's block) in L1 (LOOP's place)
PLACES = {0: 0x20070000, 1: 0x81C00000, 2: 0x31A940}
CODE_SW, STUB_SW, OUTBUF = VC.CODE_SW, VC.STUB_SW, VC.OUTBUF
POINT, REGS = VC.POINT, VC.REGS
UNPROVEN = VC.UNPROVEN
resolve_unit = VC.resolve_unit
FRAME_BYTES = 2688                          # dnfw.waverider.frame FRAME_BYTES


# -- the unit ---------------------------------------------------------------------------------------------------------
def assemble(b: G.Built, work: pathlib.Path):
    from dnfw.image import sharc_object
    from dnfw.lampise import resolve as RS
    # the stub the unit returns to (RET_WORD = STUB_SW - 1): the compiler's return idiom, `JUMP (M14, I12) (DB)` in its
    # 32-bit form, on which the runner halts (no call on its stack: "return without followed call"); an RTS there pops
    # the image's PC stack and runs on (measured 2026-12-28)
    stub_text = (f".SECTION/PM seg_pmco;\n.COMPRESS;\n{G.PREFIX}_stub:\n      JUMP (M14, I12) (DB);\n      NOP;\n"
                 "      NOP;\n")
    src, be, offs = resolve_unit(b, work)
    _s, sbe, _o = RS.resolve(stub_text, STUB_SW, work / "stub")
    return src, sharc_object.load_bytes(be), offs, sharc_object.load_bytes(sbe)


def relocations(link_code: bytes, place_code: bytes, offs: list[int]) -> dict:
    """every instruction the two builds differ in holds, in its low 32 bits, an address of one area at the link build and
    the same offset into that area at the place build"""
    from dnfw.waverider import reloc
    ends = offs[1:] + [len(link_code)]
    by, bad = {}, []
    for o, e in zip(offs, ends):
        a, p = link_code[o:e], place_code[o:e]
        if a == p:
            continue
        va = sum(a[x] << 8 * k for k, x in enumerate(reloc.FIELD32))
        vp = sum(p[x] << 8 * k for k, x in enumerate(reloc.FIELD32))
        same_rest = all(a[i] == p[i] for i in range(len(a)) if i not in reloc.FIELD32)
        j = (va - reloc.AREA_LINK0) >> 24 if va >= reloc.AREA_LINK0 else -1
        if e - o != 6 or not same_rest or j not in PLACES or vp - va != PLACES[j] - LINK[j]:
            bad.append((o, a.hex(), p.hex()))
        else:
            by[j] = by.get(j, 0) + 1
    return {"by_area": by, "total": sum(by.values()), "bad": bad[:6], "ok": not bad,
            "under_max": sum(by.values()) + 2 <= reloc.RELOC_MAX}


def unit_report(work: pathlib.Path) -> tuple[dict, G.Built, tuple]:
    from dnfw.waverider import reloc
    lk, pl = G.build(LINK), G.build(PLACES)
    asm_l, asm_p = assemble(lk, work / "link"), assemble(pl, work / "place")
    if asm_l[2] != asm_p[2]:
        raise ValueError("the layout moved with the places")
    rep = {"code_bytes": len(asm_p[1]), "instructions": len(asm_p[2]), "areas": pl.sizes,
           "relocations": relocations(asm_l[1], asm_p[1], asm_p[2]),
           "areas_refused": [x for x in (reloc.area_bad(a) for a in G.areas(pl)) if x],
           "unproven_multifunction": sorted(set(UNPROVEN))}
    (OUT / "unit.asm").write_text(asm_p[0], encoding="utf-8")
    return rep, pl, asm_p


def unit_ok(rep: dict) -> bool:
    return (rep["relocations"]["ok"] and rep["relocations"]["under_max"] and not rep["areas_refused"]
            and not rep["unproven_multifunction"])


# -- the lamp and the ColdFire module -----------------------------------------------------------------------------------
def lamp_report(work: pathlib.Path) -> dict:
    """the lamp file (its ColdFire module built for this build): its size, the loader's library taking it at a power-on
    (lamp.library), the module through cflamp.check and cflamp.load"""
    from dnfw.thru import lamp as TL
    from dnfw.waverider import cflamp as CF
    from dnfw.waverider import lamp as L
    data = TL.lamp_file(resolve_unit, work / "lamp")
    (OUT / "thru.lamp").write_bytes(data)
    lib, st = L.library([(data, 0)], L.base_key(), L.room(0))
    mod, _link = TL.cf_module(work / "cf")
    rec = CF.pack(mod)
    why, _m = CF.check(rec, CF.base_key(), CF.HOOK_N)
    whys, table, _mem = CF.load([rec], CF.base_key(), CF.HOOK_N, (CF.POOL, CF.POOL + CF.POOL_BYTES))
    return {"file_bytes": len(data), "state": L.STATE_TEXT.get(st[0].state, st[0].state), "library_bytes": len(lib),
            "cf_image": len(mod.image), "cf_bss": mod.bss, "cf_const": mod.const, "cf_relocs": len(mod.relocs),
            "cf_check": why, "cf_hooks": {str(k): hex(v) for k, v in table.items()}, "cf_load": whys,
            "ok": st[0].state == L.LS_OK and len(lib) <= L.room(0) and why == 0 and whys == [0]
            and CF.HOOK_FRAME in table}


def frame_host() -> dict:
    """the ColdFire module's host test (test/thru_frame_host.c, as test/test_thru_frame.py builds it)"""
    from dnfw.thru import lamp as TL
    cc = shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        return {"ok": False, "why": "no host C compiler"}
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = pathlib.Path(tmp)
        (work / "th_frame_gen.h").write_text(TL.cf_header(host=True), encoding="utf-8")
        exe = work / "thru_frame_host"
        r = subprocess.run([cc, "-O2", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-I", str(work), "-I",
                            str(ROOT / "csrc" / "thru"), str(ROOT / "test" / "thru_frame_host.c"), "-o", str(exe)],
                           capture_output=True, text=True)
        if r.returncode:
            return {"ok": False, "why": r.stderr[-600:]}
        r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=60)
    return {"ok": r.returncode == 0 and " fails 0" in r.stdout, "out": r.stdout[-600:]}


# -- the cases --------------------------------------------------------------------------------------------------------
def _k(name: str, label: str) -> int:
    names = W.KNOBS[name][1]
    return W.middle(names.index(label), len(names))


def _src(label: str) -> int:
    return _k("SRC", label)


def _gain(db: int) -> int:
    return _k("GAIN", W.GAIN_NAMES[W.GAIN_DB.index(db)])


def _cst(bits) -> dict:
    """CUST's four knobs for the mask of BITS (srcsel's bit numbers)"""
    return dict(zip(S.CUST_LABELS, S.cust_split(sum(1 << k for k in bits))))


# a case: {slot: its knobs (and "track", "mono": no right path)}, the blocks, the trig blocks {block: slot mask}, the
# knob moves {block: {slot: {knob: k}}}, what it checks (dnfw: _intent)
CASES = {
    # one slot on track 1 plays T3 in stereo; GAIN and MIX move (the ramps); slot 6 plays IN with no right path (mono)
    "one": ({1: dict(SRC=_src("T3")), 6: dict(SRC=_src("IN"), mono=True)}, 24, {0: 0b1000010, 3: 2},
            {8: {1: dict(GAIN=_gain(-6))}, 12: {1: dict(MIX=64)}, 16: {6: dict(MONO=_k("MONO", "ON"))}}),
    # refused: slot 2 on itself, slot 4 of T6 (track 5 is THRU too), slot 7 OFF; slot 5 (track 5, of T1) plays
    "refuse": ({2: dict(SRC=_src("T3")), 4: dict(SRC=_src("T6")), 5: dict(SRC=_src("T1")), 7: dict(SRC=_src("OFF"))},
               12, {0: 0b10110100}, {}),
    # one voice a track: slots 1 and 9 both play track 1; the newest trig plays, the other fades over one block
    "voices": ({1: dict(SRC=_src("T4")), 9: dict(SRC=_src("T4"), track=1)}, 16, {0: 1 << 1, 5: 1 << 9, 10: 1 << 1}, {}),
    # the worst block: 16 THRU slots (tracks 1..15, two on track 15), every one sounding in stereo from T1, GAIN moving
    # every block (each slot ramps)
    "worst16": ({s: dict(SRC=_src("T1"), track=1 + min(s, 14)) for s in range(16)}, 12, {0: 0xFFFF, 6: 1 << 15},
                {b: {s: dict(GAIN=_gain(-4 if b % 2 else 4)) for s in range(16)} for b in range(1, 12)}),
    # CUST (the CST knobs, srcsel a9682113): slot 3 sums T2, T5, IN and USB; its own track (T4), MAIN and REV in the mask
    # are refused; at block 6 the picker drops T5 (CST1) and USB (CST4), adds T12 (CST2)
    "cust": ({3: dict(SRC=_src("CUST"), **_cst((1, 3, 4, 16, 17, 18, 21)))}, 12, {0: 1 << 3},
             {6: {3: _cst((1, 3, 11, 16, 17, 21))}}),
    # the worst block with CUST: k THRU slots each summing every track that is not THRU, IN and USB, k (18 - k) taps, most
    # at k = 9: slots 7..15 on tracks 7..15, CUST of all 22 bits (T8..T16, MAIN and the returns refused: 9 taps a slot)
    "worstcust": ({s: dict(SRC=_src("CUST"), **_cst(range(22))) for s in range(7, 16)}, 8, {0: 0xFF80}, {}),
}
GATE_CASES = ("one", "refuse", "voices", "worst16", "cust", "worstcust")


def _sources(b: int) -> dict[int, int]:
    """block B of every tap: each track's panned block, the main mix, the inputs (sines a tap its own)"""
    out = {}
    for k, (at, _g) in enumerate(S.TAPS):
        for c in range(2):
            for n in range(32):
                x = 0.03 * math.sin((32 * b + n) * (0.004 + 0.0011 * k) + c) * (1 + (k & 3))
                out[at + S.RIGHT * c + 4 * n] = bits(x)
    return out


def _words(slots: dict, trig: int) -> dict[int, int]:
    """the block's frame (every word, zero but the slots' own) and the stereo rule's tables"""
    w = {W.FRAME + k: 0 for k in range(0, FRAME_BYTES, 4)}
    w.update(W.frame_words({t: {k: v for k, v in s.items() if k != "mono"} for t, s in slots.items()}, trig))
    halves = [(t if not slots[t].get("mono") else 0xFFFF) if t in slots else t for t in range(16)]
    for k in range(8):
        w[W.A2_ROUTE + 4 * k] = halves[2 * k] | halves[2 * k + 1] << 16
    w.update({W.PRE_TAB + 4 * t: 0 for t in range(16)})
    w.update({W.VC_BLOCKS + 4 * k: 0 for k in range(16 * 32)})     # (a slot without a right path never writes its own)
    w[W.VC_MASK] = 0
    return w


def memory_of(dk, pl: G.Built, code: bytes, stub: bytes):
    """the bench's memory: the stock image, the unit and its stub, area 0 zero and the tables in the const area"""
    from dnfw.image import bootstream
    import lampise_check as LC
    stream, _base = LC.stock_stream(dk)
    # (the code padded to whole 48-bit words: the boot stream's memory keeps whole ones only, and the unit ends on the
    # 32-bit return; measured 2026-12-28, its last 4 bytes read as 0 otherwise. The loader copies the record's words)
    code, stub = code + bytes(-len(code) % 6), stub + bytes(-len(stub) % 6)
    blocks = [(dk.ldr.sw_to_byte(CODE_SW), code), (dk.ldr.sw_to_byte(STUB_SW), stub),
              (PLACES[0], bytes(pl.sizes[0] + (-pl.sizes[0] % 4))), (PLACES[1], W.const_bytes())]
    extra = b"".join(bootstream.block(a, d) for a, d in blocks)
    return dk.ldr.LoadedMemory.from_stream(bootstream.insert_before_final(stream, extra))


class Bench:
    """the genie run as the RIFT walk runs it, block by block, every THRU slot of the block in slot order"""

    def __init__(self, dk, memory):
        self.dk, self.memory, self.runner = dk, memory, None
        self.cnt = VC.Counter()

    def block(self, b: int, words: dict[int, int], slots: list[int], fresh: bool) -> tuple[list, dict]:
        import sharc_waverider_render as m1
        dk = self.dk
        pokes = {**words, W.BLOCKS: b, W.RET_WORD: STUB_SW - 1}
        if self.runner is None:
            pokes.update({W.BUFFERS + 4 * t: OUTBUF + 128 * t for t in range(16)})
        sums, outs = [0, 0, 0, 0], {}
        for t in slots:
            p = {**pokes, W.T_WORD: t, W.FRESH_WORD: int(fresh)}
            r = self.runner
            self.runner = r.fresh_call(CODE_SW, regs=REGS) if r else dk.run.Runner(self.memory, CODE_SW, regs=REGS)
            for a, w in p.items():
                m1.poke(dk, self.runner.state, a, w)
            pokes = {}
            self.cnt.n, self.cnt.on = [0, 0, 0], True
            res = self.runner.run(50_000_000)
            self.cnt.on = False
            # (the unit's own return is a plain jump to DM(RET_WORD) + 1: it must land on the stub's RTS, which halts)
            if res.halt.reason != "return without followed call" or res.halt.pc_sw != STUB_SW:
                raise RuntimeError(f"block {b} slot {t}: stopped {res.halt} at {res.halt.pc_sw:#x}")
            n = self.cnt.n
            sums = [sums[0] + res.instructions, sums[1] + n[0], sums[2] + n[1], sums[3] + n[2]]
            outs[t] = [self.peek(OUTBUF + 128 * t + 4 * k) for k in range(32)] + \
                      [self.peek(W.VC_BLOCKS + 128 * t + 4 * k) for k in range(32)]
        return sums, outs

    def peek(self, a: int) -> int:
        import sharc_waverider_render as m1
        return m1.peek(self.dk, self.runner.state, a)


def _knobs_at(slots: dict, moves: dict, b: int) -> dict:
    """the slots' knobs at block B: their own, then every move up to B"""
    now = {t: dict(s) for t, s in slots.items()}
    for at in sorted(moves):
        if at <= b:
            for t, kn in moves[at].items():
                now[t].update(kn)
    return now


def _intent(case: str, b: int, now: dict, srcs: dict[int, int], outs: dict, model: G.Model) -> list[str]:
    """what the case is for, against the sources themselves (not the model): the slot that plays its track gives its
    source's block x its gain (to 1e-5 once a block's ramp has ended); a refused slot is silent; a slot that lost its
    track fades to silence"""
    bad = []

    thru = sum(1 << s.get("track", t) for t, s in now.items())       # the case's THRU tracks: refused as sources

    def tap_of(t: int) -> list[float] | None:
        """the sum of SRC's taps (CUST: the CST knobs' mask) less MAIN and the THRU tracks, at their unity levels"""
        cust = S.cust_join([now[t].get(n, 0) for n in S.CUST_LABELS])
        m = S.choice_mask(W.choice_of(now[t]["SRC"], len(W.SRC_NAMES)), cust) & ~W.REFUSED_BITS & ~thru
        if not m:
            return None
        return [sum(flt(srcs[at + S.RIGHT * c + 4 * n]) * g for k, (at, g) in enumerate(S.TAPS) if m >> k & 1)
                for c in range(2) for n in range(32)]

    def gain(t: int) -> float:
        kn = now[t]
        gi = W.choice_of(kn.get("GAIN", W.KNOBS["GAIN"][2]), len(W.GAIN_DB))
        return W.gain_of(gi) * kn.get("MIX", 127) / 127.0

    def sounds_as(t: int, want: list[float], g: float) -> bool:
        mono = now[t].get("mono") or W.choice_of(now[t].get("MONO", 0), 2)
        got = [flt(x) for x in outs[t]]
        if mono:
            ref = [(want[n] + want[32 + n]) * 0.5 * g for n in range(32)]
            return all(abs(x - y) <= 1e-5 for x, y in zip(got[:32], ref))
        return all(abs(x - y) <= 1e-5 for x, y in zip(got, [w * g for w in want]))

    def silent(t: int) -> bool:
        return all(x == 0 for x in outs[t][:32])
    if case == "one" and b not in (8, 12, 16, 0):        # (blocks with a move ramp)
        for t in (1, 6):
            if not sounds_as(t, tap_of(t), gain(t)):
                bad.append(f"slot {t} not its source x its gain")
    if case == "refuse" and b >= 2:
        for t in (2, 4, 7):
            if not silent(t):
                bad.append(f"slot {t} refused but not silent")
        if not sounds_as(5, tap_of(5), gain(5)):
            bad.append("slot 5 not its source")
    if case == "cust" and b > 0:                          # (block 0: the slot's first, its gain ramps in)
        if not sounds_as(3, tap_of(3), gain(3)):
            bad.append("slot 3 not the sum of CUST's taps less its own track, MAIN and REV")
    if case == "worstcust" and b > 0:
        for t in range(7, 16):
            if not sounds_as(t, tap_of(t), gain(t)):
                bad.append(f"slot {t} not the sum of T1..T7, IN and USB")
    if case == "voices":
        # the walk calls slot 1 before slot 9: at block 5 slot 1 plays its last block whole (slot 9's trig comes after
        # it), fading at 6; at block 10 slot 9 sees slot 1's trig taken first and fades in that block
        plays = {1} if b < 5 or b >= 10 else {1, 9} if b == 5 else {9}
        fades = {1} if b == 6 else {9} if b == 10 else set()
        for t in (1, 9):
            if t in plays and not sounds_as(t, tap_of(t), gain(t)):
                bad.append(f"slot {t} should play track 1")
            if t in fades and silent(t):
                bad.append(f"slot {t} should fade over this block")
            if t not in plays | fades and not silent(t):
                bad.append(f"slot {t} should be silent")
    return bad


def run_case(case: str, dk, pl: G.Built, code: bytes, stub: bytes) -> dict:
    slots, blocks, trigs, moves = CASES[case]
    order = sorted(slots)
    model = G.Model(PLACES[0], PLACES[1], OUTBUF, PLACES[2])
    bench = Bench(dk, memory_of(dk, pl, code, stub))
    bad, seen, rows, intent = [], [], [], []
    t0 = time.time()
    L = model.L
    watch = [W.VC_MASK] + [L.tw + 4 * k for k in range(W.TW_WORDS * 16)] + [L.vw + 4 * k for k in range(W.VW_WORDS * 16)]
    for b in range(blocks):
        now = _knobs_at(slots, moves, b)
        srcs = _sources(b)
        words = {**_words(now, trigs.get(b, 0)), **srcs}
        sums, outs = bench.block(b + 1, words, order, b == 0)
        model.poke({**words, W.BLOCKS: b + 1})
        for t in order:
            o, r = model.call(t, int(b == 0))
            want = o + r
            diff = [k for k, (x, y) in enumerate(zip(want, outs[t])) if x != y]
            if diff:
                bad.append([b, t])
                if len(seen) < 6:
                    seen += [(b, t, k, f"{want[k]:#010x}", f"{outs[t][k]:#010x}") for k in diff[:2]]
        for a in watch:
            if model.mem.get(a) != bench.peek(a):
                bad.append([b, f"{a:#x}"])
                if len(seen) < 6:
                    seen.append((b, f"{a:#x}", f"{model.mem.get(a):#010x}", f"{bench.peek(a):#010x}"))
        intent += [f"block {b}: {x}" for x in _intent(case, b, now, srcs, outs, model)]
        rows.append(sums + [VC.cycles_of(sums)])
    cyc = [r[4] for r in rows]
    worst = max(range(len(rows)), key=lambda k: cyc[k])
    return {"case": case, "slots": len(order), "blocks": blocks, "ok": not bad and not intent, "differ_n": len(bad),
            "differ_at": bad[:10], "differ_words": seen, "intent": intent[:10],
            "worst_block": {"b": worst, "instr": rows[worst][0], "L1": rows[worst][1], "L2": rows[worst][2],
                            "DDR": rows[worst][3], "cycles": cyc[worst], "points": round(cyc[worst] / POINT, 3),
                            "cycles_per_slot": round(cyc[worst] / len(order))},
            "wall_s": round(time.time() - t0, 1), "cycles": cyc}


def main(argv: list[str]) -> int:
    import sharc_waverider_render as m1
    if argv[:1] == ["gate"]:
        os.environ["DNFW_DIGIKIT_SHARC"] = argv[argv.index("--digikit") + 1]
        sys.path.insert(0, os.environ["DNFW_DIGIKIT_SHARC"] + "/tools")
    OUT.mkdir(parents=True, exist_ok=True)
    what, cases = argv[0], [c for c in argv[1:] if not c.startswith("--") and c in CASES]
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        rep, pl, (src, code, _offs, stub) = unit_report(pathlib.Path(tmp))
        lamp = lamp_report(pathlib.Path(tmp)) if what in ("lamp", "gate") else None
    print("unit:", json.dumps(rep), flush=True)
    (OUT / "unit.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    out = {"unit": unit_ok(rep), "unit_report": rep}
    if lamp is not None:
        print(("PASS " if lamp["ok"] else "FAIL ") + "lamp " + json.dumps(lamp), flush=True)
        out["lamp"], out["lamp_report"] = lamp["ok"], lamp
    if what in ("unit", "lamp"):
        return 0 if out["unit"] and out.get("lamp", True) else 1
    if what == "gate":
        fh = frame_host()
        print(("PASS " if fh["ok"] else "FAIL ") + "frame " + json.dumps(fh), flush=True)
        out["frame"], out["frame_report"] = fh["ok"], fh
    dk = m1.Digikit(pathlib.Path(os.environ["DNFW_DIGIKIT_SHARC"]))
    todo = GATE_CASES if what == "gate" else cases
    for c in todo:
        r = run_case(c, dk, pl, code, stub)
        (OUT / f"{c}.json").write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
        print(("PASS " if r["ok"] else "FAIL ") + json.dumps({k: v for k, v in r.items() if k != "cycles"}), flush=True)
        out[c] = r["ok"]
        out[f"{c}_worst"] = r["worst_block"]
    ok = all(out[k] for k in ("unit", *todo, *(("lamp", "frame") if what == "gate" else ())))
    if what == "gate":
        js = pathlib.Path(argv[argv.index("--json") + 1])
        js.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
        print(("PASS " if ok else "FAIL ") + "thru", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
