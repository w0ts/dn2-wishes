"""(2.1.x, Voyce genie stage 1) Voyce's engine as a genie, in the SHARC runner against Voyce's Python reference (the model).

    python scripts/voyce_genie_check.py unit                       the unit: assembles, relocates, its memory
    python scripts/voyce_genie_check.py run CASE [CASE ...]        each case bit for bit against the model, its cost a block
    python scripts/voyce_genie_check.py render CASE [CASE ...]     the same, and the runner's output as a WAV

In the bench container (selas, digikit's SHARC runner under DNFW_DIGIKIT_SHARC); the model is Voyce's reference, vendored
in third_party/voyce (dnfw.voyce.ref; DNFW_VOYCE_SRC another copy). Reports: out/voyce/<case>.json, WAVs: out/voyce/<case>.wav (DNFW_VOYCE_OUT).

The unit runs as the RIFT walk runs a genie (dnfw.rift.walk): a block's frame at the frame copy, the slot in T_WORD,
FRESH_WORD 1 when the slot's type changed, the block counter, RET_WORD = a stub's address - 1; it is called for every slot
whose raw type is the genie's (WIDE_FIRST, a wide machine's runtime slot) in track order. The model gets the same frames
with Voyce's own type 5. Every slot's 32 output words must be the model's, bit for bit, every block, but for the sign of a
zero: where numpy's float32 gives -0.0 the runner gives +0.0 (the same value); those words are counted apart.

Cost: runner instructions + 0.9 x (4 L2 reads + 10 DDR reads) (docs/design/dsp-load/voice-chain.md's clock model), summed
over the block's Voyce slots; 1 point = 18,540 cycles (dnfw.load.points). Not measured on a DN2.
"""
from __future__ import annotations

import collections
import json
import os
import pathlib
import re
import struct
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from dnfw.voyce import genie as G  # noqa: E402
from dnfw.voyce import ref  # noqa: E402

OUT = pathlib.Path(os.environ.get("DNFW_VOYCE_OUT", ROOT / "out" / "voyce"))
TYPE = 64                                   # a wide machine's runtime slot (dnfw.engines.machines WIDE_FIRST)
LINK = {0: 0x90000000, 1: 0x91000000, 2: 0x92000000, 3: 0x93000000}      # reloc.area_link(j)
# lou.L1_POOL's MD run, lou.TAB (L2), lou.DDR_POOL's start; the const area (the record's bytes in the store) at a free DDR
# place of the bench
PLACES = {0: 0x302000, 1: 0x20070000, 2: 0x81600000, 3: 0x81C00000}
FILL = 0xA5                                  # the unpack case's DDR area before it runs: every word must be written
CODE_DM = 0x20030000                         # lou.TAB: L2 lent to lamps; code runs at sw L2_SW + (DM - L2_DM) / 2
CODE_SW = 0xB80000 + (CODE_DM - 0x20000000) // 2
STUB_SW = 0xB80000 + (0x2007F000 - 0x20000000) // 2
OUTBUF = 0x2C0000                           # the slots' buffers in the bench (BUFFERS + 4 t points at OUTBUF + 128 t)
POINT = 18_540
MEM_SCALE = 0.9
REGS = {"M5": 0, "M6": 1, "M7": 0xFFFFFFFF, "M13": 0, "M14": 1, "M15": 0xFFFFFFFF, "MODE1": 1 << 16,
        **{f"L{k}": 0 for k in range(16) if k not in (6, 7)}}


# -- the unit ---------------------------------------------------------------------------------------------------------
UNPROVEN: list[str] = []                    # compute + move lines neither dnfw.perc.mf nor scripts/mf_moves.py proves


def _verify_listing(be: bytes, offs: list[int], lines: list[str]) -> list[int]:
    """dnfw.perc.mf.verify's encoding check on every multifunction line (selas's compute field = dnfw.perc.mfcodec's,
    48 bits). Beyond mf's I0..I3, a compute's move may be one scripts/mf_moves.py proves on stock's own words (Voyce's
    vy_fir: DM(I5, M6), DM(I5, M4), DM(I4, M6)); any other line mf refuses, and any other compute + move through
    I4..I7, goes to UNPROVEN (the unit then fails)"""
    import mf_moves
    import sharc_waverider_m3 as m3
    from dnfw.perc import mfcodec
    mf = m3.mf
    found, ends = [], offs[1:] + [len(be)]
    for k, (o, e, line) in enumerate(zip(offs, ends, lines)):
        cl = mf.classify(line)
        if cl is None:
            parts = mf._parts(line.split("//", 1)[0].strip().rstrip(";").strip())
            wide = [q for q in parts if re.search(r"DM\(\s*I[4-7]\s*,", q, re.I)]
            if len(parts) > 1 and wide and not all(mf_moves.accepts(q) for q in wide):
                UNPROVEN.append(f"{line.strip()} (a compute's move through I4..I7 that mf_moves does not prove)")
            if len(parts) > 1 and wide:
                assert e - o == 6, f"compute + move assembled as {e - o} bytes: {line.strip()}"
            continue
        c = mfcodec.encode(cl[0])
        try:
            mf.check_line(line)
        except AssertionError as err:
            if not (len(cl[1]) == 1 and mf_moves.accepts(cl[1][0]) and "part not proven" in str(err)):
                UNPROVEN.append(f"{line.strip()} ({str(err).split(':')[0]})")
        assert e - o == 6, f"multifunction line assembled as {e - o} bytes: {line.strip()}"
        got = int.from_bytes(be[e - 4:e], "big") & 0x7FFFFF
        care = mfcodec.care(c)
        assert got & care == c & care, f"selas encoded {line.strip()} as compute {got:#x}, not {c:#x}"
        found.append(k)
    return found


def resolve_unit(b: G.Built, work: pathlib.Path, load_sw: int = CODE_SW) -> tuple[str, bytes, list[int]]:
    """the unit's code at LOAD_SW (its branches near, the multifunction lines checked: _verify_listing) -> (its resolved
    assembly, its object as big-endian parcels, each instruction's byte offset); also dnfw.voyce.lamp's RESOLVE"""
    from dnfw.lampise import asm as LA
    from dnfw.lampise import resolve as RS
    import sharc_waverider_m3 as m3
    m3.mf.verify = _verify_listing
    text = b.text.replace(".SECTION/PM seg_pmco;", ".SECTION/PM seg_pmco;\n.NOCOMPRESS;", 1)
    text = LA.near_branches(text)
    left = [ln for ln in text.splitlines() if ("JUMP " in ln or "CALL " in ln) and "(PC," not in ln and "(M14" not in ln]
    assert not left, left[:4]
    return RS.resolve(text, load_sw, work / "unit")


def assemble(b: G.Built, work: pathlib.Path):
    from dnfw.lampise import resolve as RS
    stub_text = f".SECTION/PM seg_pmco;\n.NOCOMPRESS;\n{G.PREFIX}stub:\n      RTS;\n      NOP;\n"
    src, be, offs = resolve_unit(b, work)
    _s, sbe, _o = RS.resolve(stub_text, STUB_SW, work / "stub")
    from dnfw.image import sharc_object
    return src, sharc_object.load_bytes(be), offs, sharc_object.load_bytes(sbe)


def relocations(link_code: bytes, place_code: bytes, offs: list[int]) -> dict:
    """every instruction the two builds differ in holds, in its low 32 bits (reloc.FIELD32), an address of one area at
    the link build and the same offset into that area at the place build: -> the data relocations by area"""
    from dnfw.waverider import reloc
    ends = offs[1:] + [len(link_code)]
    by, bad = collections.Counter(), []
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
            by[j] += 1
    return {"by_area": dict(by), "total": sum(by.values()), "bad": bad[:6], "ok": not bad,
            "under_max": sum(by.values()) + 2 <= reloc.RELOC_MAX}


def reloc_bad(a) -> str | None:
    from dnfw.waverider import reloc
    return reloc.area_bad(a)


def unit_report(work: pathlib.Path) -> tuple[dict, G.Built, tuple]:
    lk, pl = G.build(LINK), G.build(PLACES)
    asm_l, asm_p = assemble(lk, work / "link"), assemble(pl, work / "place")
    assert asm_l[2] == asm_p[2], "the layout moved with the places"
    rep = {"code_bytes": len(asm_p[1]), "instructions": len(asm_p[2]), "areas": pl.sizes,
           "layout": {k: hex(v) for k, v in pl.layout.items() if not k.startswith("G.")}, "facts": pl.facts,
           "relocations": relocations(asm_l[1], asm_p[1], asm_p[2]), "pack": G.bank()["facts"],
           "areas_refused": [reloc_bad(a) for a in G.areas(pl) if reloc_bad(a)],
           "unproven_multifunction": sorted(set(UNPROVEN))}
    (OUT / "unit.asm").write_text(asm_p[0], encoding="utf-8")
    return rep, pl, asm_p


# -- the cases --------------------------------------------------------------------------------------------------------
def _chord(voice: str, syl: str, notes, held: float, **kn):
    return [(0.0, voice, syl, n, held, dict(kn)) for n in notes]


def _phrase(voice: str, syls, notes, gap=0.32, held=0.24, **kn):
    return [(gap * i, voice, y, n, held, dict(kn)) for i, (y, n) in enumerate(zip(syls, notes))]


CASES = {
    # cost: a note, 16 notes, the heaviest chords Voyce measured (12 high Choir notes, OPEN and GRWL up; 16 Big Choir notes)
    "scat1": (_chord("SCAT", "BAP", [55], 0.15), 0.20),
    "scat16": (_chord("SCAT", "BAP", range(48, 64), 0.15), 0.20),
    "choir12hi": (_chord("CHOIR", "LA", range(72, 84), 0.15, OPEN=127, GRWL=127), 0.20),
    "big16": (_chord("BIG", "AH", range(48, 64), 0.15), 0.20),
    # renders: each voice on a phrase, and a chord
    "r_classic": (_phrase("CLASSIC", ["MAH", "MEE", "LA", "WOW"], [57, 60, 62, 64]), 1.45),
    "r_scat": (_phrase("SCAT", ["DOOWAH", "BAP", "DOOT", "SKEE"], [55, 58, 60, 62]), 1.45),
    "r_scatf": (_phrase("SCATF", ["DWEE", "DAP", "BOOP", "HEY"], [67, 70, 72, 74]), 1.45),
    "r_bass": (_phrase("BASS", ["DOOM", "BOM", "DOOT", "BOP"], [40, 43, 45, 47]), 1.45),
    "r_choir": (_phrase("CHOIR", ["AH", "LOO", "MEE", "NO"], [60, 62, 64, 65]), 1.45),
    "r_big": (_phrase("BIG", ["AH", "OOH", "LA", "MAH"], [55, 57, 59, 60]), 1.45),
    "r_chord": (_chord("CHOIR", "AH", [48, 55, 60, 64], 0.8), 1.20),
}


VOICES = ("CLASSIC", "SCAT", "SCATF", "BASS", "CHOIR", "BIG")       # Voyce's Y.VOICES order


def voice_word(i: int) -> int:
    """VOICE choice I as the page writes it on slot 25 (lampdesc's rule, k = word >> 8: the middle k of choice I's span)"""
    ks = [k for k in range(128) if min((k * 6) >> 7, 5) == i]
    return ((ks[0] + ks[-1]) // 2) << 8


def frames_of(case: str):
    """Voyce's frames for the case (vy_ref.R.play), slot 25 of every Voyce track rewritten from Voyce's VOICE (0..5, k)
    to the choice knob's word (voice_word): the genie and the model read it with the description's rule"""
    ref.setup()
    import vy_ref as VR
    score, sec = CASES[case]
    out = []
    for fr in VR.R.play(score, sec):
        b = bytearray(fr)
        for v in range(16):
            if struct.unpack_from("<H", b, 148 + 2 * v)[0] == 5:
                at = 146 * v + 218
                struct.pack_into("<H", b, at, voice_word(min(struct.unpack_from("<H", b, at)[0] >> 8, 5)))
        out.append(bytes(b))
    return out


def model(case: str, frames):
    """the Wishes model: Voyce's reference on the 16-bit bank, VOICE by the choice rule"""
    return model_of(frames, G.bank()["b16"])


def model_of(frames, bank) -> "object":
    import vy_ref as VR
    f = __import__("numpy").float32

    class Wishes(VR.Synth):
        def knobs(s, v, F):
            k = super().knobs(v, F)
            k["VOICE"] = f(min((min(int(k["VOICE"]), 127) * 6) >> 7, 5))
            return k
    s = Wishes(VR.R.Tables(ref.bank(), bank))
    s.run(frames)
    return s.voices                                     # (16, 32 x blocks) float32, as each slot's buffer


def chip_frame(fr: bytes) -> bytes:
    b = bytearray(fr)
    for v in range(16):
        if struct.unpack_from("<H", b, 148 + 2 * v)[0] == 5:
            struct.pack_into("<H", b, 148 + 2 * v, TYPE)
    return bytes(b)


# -- the runner ---------------------------------------------------------------------------------------------------------
class Counter:
    """DM reads and writes by region (L1, L2, DDR), as prof_stock_hotspots.count_memory counts them"""

    def __init__(self):
        self.on, self.n = False, [0, 0, 0]
        mem = sys.modules["sharc_core.memory"]
        conc, orig_r, orig_w = mem._concrete_address, mem._dm_read, mem._dm_write

        def note(address):
            if self.on:
                a = conc(address)
                if a is not None:
                    self.n[2 if a >= 0x80000000 else 1 if 0x20000000 <= a < 0x20200000 else 0] += 1

        def rd(state, address, width, *a, **k):
            note(address)
            return orig_r(state, address, width, *a, **k)

        def wr(state, address, width, value):
            note(address)
            return orig_w(state, address, width, value)
        for m in list(sys.modules.values()):
            for name, new, o in (("_dm_read", rd, orig_r), ("_dm_write", wr, orig_w)):
                if getattr(m, name, None) is o:
                    setattr(m, name, new)


def memory_of(dk, pl: G.Built, code: bytes, stub: bytes, unpacked: bool = True):
    """the bench's memory: the stock image, the unit and its stub, the areas as the loader leaves them (state and shots
    zero, the pack in the const area) and the DDR area either already unpacked (UNPACKED: bank16.ddr_image) or FILL"""
    from dnfw.image import bootstream
    from dnfw.voyce import bank16
    import lampise_check as LC
    stream, _base = LC.stock_stream(dk)
    ddr = bank16.ddr_image(PLACES[2], G.bank()["b16"]) if unpacked else bytes([FILL]) * pl.sizes[2]
    blocks = [(dk.ldr.sw_to_byte(CODE_SW), code), (dk.ldr.sw_to_byte(STUB_SW), stub),
              (dk.ldr.SW_ALIAS_BASE + PLACES[0], bytes(pl.sizes[0] + (-pl.sizes[0] % 4))),
              (PLACES[1], bytes(G.SHOTS_BYTES)), (PLACES[2], ddr), (PLACES[3], G.bank()["pack"])]
    extra = b"".join(bootstream.block(a, d) for a, d in blocks)
    return dk.ldr.LoadedMemory.from_stream(bootstream.insert_before_final(stream, extra))


class Bench:
    """the genie run as the RIFT walk runs it, block by block, every Voyce slot of the block in track order"""

    def __init__(self, dk, memory):
        self.dk, self.memory, self.runner, self.last = dk, memory, None, [0] * 16
        self.cnt = Counter()

    def block(self, b: int, fr: bytes, pokes0: dict | None = None) -> tuple[list, dict]:
        """block B on frame FR -> ([instr, L1, L2, DDR] summed over its Voyce slots, {slot: its 32 output words})"""
        import sharc_waverider_render as m1
        dk = self.dk
        cf = chip_frame(fr)
        types = [struct.unpack_from("<H", cf, 148 + 2 * v)[0] for v in range(16)]
        pokes = {G.FRAME + k: struct.unpack_from("<I", cf, k)[0] for k in range(0, len(cf), 4)}
        pokes.update({G.WALK["BLOCKS"]: b, G.WALK["RET_WORD"]: STUB_SW - 1, **(pokes0 or {})})
        if self.runner is None:
            pokes.update({G.BUFFERS + 4 * t: OUTBUF + 128 * t for t in range(16)})
        sums, outs = [0, 0, 0, 0], {}
        for t in [v for v in range(16) if types[v] == TYPE]:
            p = {**pokes, G.WALK["T_WORD"]: t, G.WALK["FRESH_WORD"]: int(types[t] != self.last[t])}
            r = self.runner
            self.runner = r.fresh_call(CODE_SW, regs=REGS) if r else dk.run.Runner(self.memory, CODE_SW, regs=REGS)
            for a, w in p.items():
                m1.poke(dk, self.runner.state, a, w)
            pokes = {}
            self.cnt.n, self.cnt.on = [0, 0, 0], True
            res = self.runner.run(50_000_000)
            self.cnt.on = False
            # the walk's return (`JUMP (M14, I12)`, not delayed, the entry's third instruction) must land on the stub
            # (RET_WORD + M14), whose RTS the runner halts on (no call on its stack). A halt on the return itself is
            # the runner taking a delayed `JUMP (Mm, Ix) (DB)` for a compiler return: selas wrote that word for this
            # line before patch 0005 (tools/selache/0005-sharc-plus-branch-fields.patch); on the DSP it jumps via I8
            if res.halt.reason != "return without followed call" or res.halt.pc_sw != STUB_SW:
                own = " (the unit's own return: it never reached the stub)" if res.halt.pc_sw == CODE_SW + 6 else ""
                raise RuntimeError(f"block {b} slot {t}: stopped {res.halt} at {res.halt.pc_sw:#x}{own}")
            n = self.cnt.n
            sums = [sums[0] + res.instructions, sums[1] + n[0], sums[2] + n[1], sums[3] + n[2]]
            outs[t] = [m1.peek(dk, self.runner.state, OUTBUF + 128 * t + 4 * k) for k in range(32)]
        self.last = types
        return sums, outs

    def peek(self, a: int) -> int:
        import sharc_waverider_render as m1
        return m1.peek(self.dk, self.runner.state, a)


def cycles_of(s: list) -> int:
    return round(s[0] + MEM_SCALE * (4 * s[2] + 10 * s[3]))


def run_case(case: str, dk, pl: G.Built, code: bytes, stub: bytes, render: bool = False) -> dict:
    """the case's frames after one warm-up block (the first frame again: the genie boots and finds its sound unpacked,
    G.uk past the last piece, and stays silent), each block's Voyce slots against the model's block, bit for bit but
    for the sign of zero"""
    import numpy as np
    frames = frames_of(case)
    t0 = time.time()
    want = model(case, frames)
    t_model = time.time() - t0
    bench = Bench(dk, memory_of(dk, pl, code, stub))
    warm, _o = bench.block(0, frames[0], {pl.layout["G.uk"]: G.bank()["facts"]["pieces"] + 1})
    zeros, seen, rows, bad = 0, [], [], []
    out = np.zeros((16, 32 * len(frames)), "<u4")
    t0 = time.time()
    for b, fr in enumerate(frames):
        sums, outs = bench.block(b + 1, fr)
        for t, got in outs.items():
            out[t, 32 * b:32 * b + 32] = got
            ref_bits = want[t, 32 * b:32 * b + 32].astype("<f4").view("<u4")
            diff = [k for k, (x, y) in enumerate(zip(ref_bits, got)) if int(x) != y]
            sign = [k for k in diff if (int(ref_bits[k]) | got[k]) == 0x80000000]
            zeros += len(sign)
            if len(diff) > len(sign):
                bad.append([b, t])
                if len(seen) < 6:
                    seen += [(b, t, k, f"{int(ref_bits[k]):#010x}", f"{got[k]:#010x}") for k in diff if k not in sign][:2]
        rows.append(sums + [cycles_of(sums)])
    t_run = time.time() - t0
    cyc = [r[4] for r in rows]
    worst = max(range(len(rows)), key=lambda k: cyc[k])
    steady = rows[len(rows) // 2:]
    rep = {"case": case, "blocks": len(frames), "differ_at": bad[:10], "differ_n": len(bad), "ok": not bad,
           "differ_words": seen, "zero_sign_only_words": zeros,
           "peak": float(np.max(np.abs(out.view("<f4")))) if len(rows) else 0.0,
           "worst_block": {"b": worst, "instr": rows[worst][0], "L1": rows[worst][1], "L2": rows[worst][2],
                           "DDR": rows[worst][3], "cycles": cyc[worst], "points": round(cyc[worst] / POINT, 2)},
           "steady_mean_cycles": round(sum(r[4] for r in steady) / max(1, len(steady))),
           "steady_mean_points": round(sum(r[4] for r in steady) / max(1, len(steady)) / POINT, 2),
           "boot_block_cycles": cycles_of(warm), "first_block_cycles": cyc[0], "wall_s": {"model": round(t_model, 1), "runner": round(t_run, 1)},
           "cycles": cyc}
    if render:
        wav(OUT / f"{case}.wav", out.view("<f4").astype(np.float64).sum(0))
    return rep


def unpack_case(dk, pl: G.Built, code: bytes, stub: bytes, pieces: int = 0) -> dict:
    """the genie from its load: the DDR area FILL, the pack in the const area, blocks with one silent Voyce track until
    G.ready is 2; then the DDR area must be bank16.ddr_image byte for byte (PIECES > 0: only the tables and the first
    PIECES pieces, a quick run: the area's other bytes are not compared)"""
    from dnfw.voyce import bank16
    ref.setup()
    import vy_ref as VR
    fr = VR.R.play([(0.0, "SCAT", "BAP", 60, 0.0005, {})], 0.002)[-1]          # a Voyce track, no note sounding
    bench = Bench(dk, memory_of(dk, pl, code, stub, unpacked=False))
    n = G.bank()["facts"]["pieces"]
    stop = pieces + 1 if pieces else n + 2
    rows, b, t0 = [], 0, time.time()
    while True:
        sums, outs = bench.block(b, fr)
        if not outs:
            return {"case": "unpack", "ok": False, "why": "the frame has no Voyce track"}
        rows.append(cycles_of(sums))
        if any(any(w) for w in outs.values()):
            return {"case": "unpack", "ok": False, "why": f"block {b}: not silent"}
        b += 1
        if bench.peek(pl.layout["G.ready"]) == 2 or bench.peek(pl.layout["G.uk"]) >= stop:
            break
        if b > 100_000:
            return {"case": "unpack", "ok": False, "why": "never finished"}
    want = bank16.ddr_image(PLACES[2], G.bank()["b16"])
    T = bank16.tables16(PLACES[2], G.bank()["b16"])
    upto = len(want)
    if pieces:
        recs = G.bank()["pack"]
        off = struct.unpack_from("<I", recs, 36)[0]
        last = struct.unpack_from("<4i", recs, off + 64 * (pieces - 1))
        upto = last[2] + 2800 + 4 * last[1]
    rd = sharc_dm_bytes(bench, PLACES[2], upto)
    words_bad = [i for i in range(0, upto, 4) if rd[i:i + 4] != want[i:i + 4]]
    return {"case": "unpack", "ok": not words_bad, "blocks": b, "bytes_compared": upto,
            "tables_bytes": 4 * len(T.words), "differ_words": len(words_bad),
            "first_differ": [(hex(PLACES[2] + i), rd[i:i + 4].hex(), want[i:i + 4].hex()) for i in words_bad[:6]],
            "worst_block_cycles": max(rows), "worst_block_points": round(max(rows) / POINT, 2),
            "mean_block_points": round(sum(rows) / len(rows) / POINT, 2), "wall_s": round(time.time() - t0, 1),
            "cycles": rows}


def sharc_dm_bytes(bench: "Bench", at: int, n: int) -> bytes:
    """N bytes of DM from AT as the runner holds them (word reads)"""
    return b"".join(struct.pack("<I", bench.peek(at + k) & 0xFFFFFFFF) for k in range(0, n, 4))


def float_diff(cases) -> dict:
    """(model only) the 16-bit bank against Voyce's own floats: the cases' mixes, error peak and SNR"""
    import numpy as np
    ref.setup()
    import vc_bank as VB
    b32 = VB.load(ref.bank())
    out = {}
    for c in cases:
        fr = frames_of(c)
        a = model_of(fr, b32).astype(np.float64).sum(0)
        b = model(c, fr).astype(np.float64).sum(0)
        e = b - a
        out[c] = {"peak": round(float(np.max(np.abs(a))), 4), "error_peak": float(np.max(np.abs(e))),
                  "error_peak_db": round(20 * np.log10(np.max(np.abs(e)) / np.max(np.abs(a))), 1),
                  "snr_db": round(10 * np.log10(np.sum(a * a) / max(np.sum(e * e), 1e-30)), 1)}
    return out


def wav(path: pathlib.Path, y) -> None:
    import wave

    import numpy as np
    pk = float(np.max(np.abs(y))) or 1.0
    g = min(1.0, 0.89 / pk)                             # about -1 dB at the peak, never louder than the engine
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes((np.clip(y * g, -1, 1) * 32767).round().astype("<i2").tobytes())


GATE_CASES = ("scat1", "r_chord")          # the gate step's sound cases: one note, a held 4-note CHOIR chord


def _units_of(f: bytes) -> list[bytes]:
    """a lamp file's unit records (an ABI unit's import words left off)"""
    from dnfw.waverider import lamp as L
    libs, ents = struct.unpack_from("<BH", f, 33)
    out = []
    for j in range(ents):
        kind, _z, _g, _v, ni, off, ln, _crc, _z3 = struct.unpack_from("<BBHHHIIII", f, L.HDR + L.LIB * libs + L.ENTRY * j)
        if kind == L.KIND_UNIT:
            out.append(f[off:off + ln - 4 * ni])
    return out


def room() -> dict:
    """(2.2, the User: "do we even have that much space on the DSP?") every lamp of the release, the voyce lamp among them
    (wishes_lamps.pack_release), at one power-on as lamp.py (the reference lamps.c is held to) takes them: their states, the
    library against its store; then every unit's areas placed on the DSP at once by lou.place_areas (lou.c's rule) over
    empty pools, the largest first: the DDR lamp pool, L2 (code and areas) and L1. All at once is more than a DN2 ever
    holds (32 slots, 16 tracks), so L2 and L1 are reported, DDR and the store are checked: they hold every lamp at once"""
    import wishes_lamps as WL
    from dnfw.waverider import lamp as L
    from dnfw.waverider import lou, reloc
    from dnfw.waverider import loader as LD
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        paths = WL.pack_release(pathlib.Path(tmp))
        files = {lid: p.read_bytes() for lid, p in paths.items()}
    lib, st = L.library([(f, 0) for f in files.values()], L.base_key(), L.room(0))
    states = {lid: L.STATE_TEXT.get(s.state, s.state) for lid, s in zip(files, st)}
    units = [r for lid, f in files.items() for r in _units_of(f)]
    sums = {"L1": 0, "L2": 0, "DDR": 0, "code": 0}
    names = {reloc.A_L1: "L1", reloc.A_L2: "L2", reloc.A_DDR: "DDR"}
    taken: list[tuple[int, int]] = []
    placed = {"DDR": 0, "L2": 0, "L1": 0}
    refused = []
    order = sorted(units, key=lambda r: -len(r))
    for r in order:
        ars = reloc.parse_areas(r, LD.UNIT_HDR) or []
        n = struct.unpack_from("<I", r, 12)[0]
        sums["code"] += lou.span(n)
        for a in ars:
            if a.kind in names:
                sums[names[a.kind]] += a.total()
        needs = lou.needs_of(ars)
        ddr_only = tuple(nd for nd in needs if nd.kind == reloc.A_DDR)
        got = lou.place_areas(ddr_only, taken, lou.pool_blocks())
        if got is None or got is lou.WAIT:
            refused.append(struct.unpack_from("<I", r, 4)[0])
            continue
        taken += [(p, p + b) for _j, p, b, _k in got]
        placed["DDR"] += sum(b for _j, _p, b, _k in got)
    ddr_pool = sum(hi - lo for lo, hi in lou.DDR_POOL)
    l1_pool = sum(hi - lo for lo, hi in lou.L1_POOL)
    l2_pool = sum(hi - lo for lo, hi in lou.pool_blocks())
    rep = {"lamps": len(files), "states": states, "library_bytes": len(lib), "store_bytes": L.room(0),
           "units": len(units), "needs_all_at_once": sums, "ddr_pool_bytes": ddr_pool, "ddr_placed": placed["DDR"],
           "ddr_left": ddr_pool - placed["DDR"], "ddr_refused": [hex(g) for g in refused],
           "l2_pool_bytes": l2_pool, "l1_pool_bytes": l1_pool,
           "voyce_bytes": len(files.get("voyce", b""))}
    rep["ok"] = (all(s.state == L.LS_OK for s in st) and len(lib) <= L.room(0) and not refused and "voyce" in files)
    return rep


def gate(dk, pl: G.Built, code: bytes, stub: bytes, unit: dict) -> tuple[bool, dict]:
    """the ship_gate step `voyce`: the unit (relocations, areas, every compute + move proven), the move forms on stock's
    words (scripts/mf_moves.py), the unpack's first 3 pieces byte for byte, GATE_CASES bit for bit to the model"""
    import mf_moves
    from sharc_core import sequencer as seq
    rep = {"unit": unit["relocations"]["ok"] and unit["relocations"]["under_max"] and not unit["areas_refused"]
           and not unit["unproven_multifunction"]}
    bad, _lines = mf_moves.check(seq, dk)
    rep["moves"] = not bad
    u = unpack_case(dk, pl, code, stub, 3)
    rep["unpack"] = u["ok"]
    rep["unpack_worst_points"] = u.get("worst_block_points")
    for c in GATE_CASES:
        r = run_case(c, dk, pl, code, stub)
        rep[c] = r["ok"]
        rep[f"{c}_worst_points"] = r["worst_block"]["points"]
    rep["room"] = room()                          # (2.2) every release lamp with voyce: the store and the DDR pool
    return all(rep[k] for k in ("unit", "moves", "unpack", *GATE_CASES)) and rep["room"]["ok"], rep


def main(argv: list[str]) -> int:
    import sharc_waverider_render as m1
    if argv[:1] == ["gate"]:                    # ship_gate: gate --digikit DIR --json OUT
        os.environ["DNFW_DIGIKIT_SHARC"] = argv[argv.index("--digikit") + 1]
        sys.path.insert(0, os.environ["DNFW_DIGIKIT_SHARC"] + "/tools")
    OUT.mkdir(parents=True, exist_ok=True)
    what, cases = argv[0], argv[1:]
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        rep, pl, (src, code, offs, stub) = unit_report(pathlib.Path(tmp))
    print("unit:", json.dumps({k: v for k, v in rep.items() if k != "facts"}), flush=True)
    (OUT / "unit.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    if what == "unit":
        return 0 if (rep["relocations"]["ok"] and rep["relocations"]["under_max"] and not rep["areas_refused"]
                     and not rep["unproven_multifunction"]) else 1
    if what == "room":                            # (2.2) the room part alone
        r = room()
        print(("PASS " if r["ok"] else "FAIL ") + "room: " + json.dumps(r), flush=True)
        return 0 if r["ok"] else 1
    if what == "float":
        r = float_diff(cases)
        print("float:", json.dumps(r), flush=True)
        (OUT / "float.json").write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
        return 0
    dk = m1.Digikit(pathlib.Path(os.environ["DNFW_DIGIKIT_SHARC"]))
    if what == "gate":
        ok, r = gate(dk, pl, code, stub, rep)
        js = pathlib.Path(argv[argv.index("--json") + 1]) if "--json" in argv else OUT / "gate.json"
        js.write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
        print(("PASS " if ok else "FAIL ") + json.dumps(r), flush=True)
        return 0 if ok else 1
    if what == "unpack":
        r = unpack_case(dk, pl, code, stub, int(cases[0]) if cases else 0)
        print(f"{'PASS' if r['ok'] else 'FAIL'} unpack:", json.dumps(r), flush=True)
        (OUT / "unpack.json").write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
        return 0 if r["ok"] else 1
    failed = []
    for c in cases:
        r = run_case(c, dk, pl, code, stub, render=what == "render")
        print(f"{'PASS' if r['ok'] else 'FAIL'} {c}:", json.dumps({k: v for k, v in r.items() if k != "cycles"}), flush=True)
        (OUT / f"{c}.json").write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
        if not r["ok"]:
            failed.append(c)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
