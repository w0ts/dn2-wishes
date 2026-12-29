"""(2.2) Waverider (dn2mk2 v0.10's wavetable machine) as a genie, in the SHARC runner against v0.10's own model.

    python scripts/waverider_genie_check.py unit                    the unit: assembles, relocates, its sizes, hwrules
    python scripts/waverider_genie_check.py run CASE [CASE ...]     each case bit for bit against the model, its cost
    python scripts/waverider_genie_check.py render CASE [CASE ...]  the same, and the runner's output as a WAV
    python scripts/waverider_genie_check.py gate --digikit DIR --json OUT     the ship_gate step `waverider`

In the bench container (selas with tools/selache's patches, digikit's SHARC runner under DNFW_DIGIKIT_SHARC). The model is
dn2mk2 v0.10's `live.render_blocks` (vendored unchanged: src/dnfw/wavegenie/v010), the computation v0.10's own gate held
its DSP code to with no mismatch (upstream 88d8b7bc, scripts/sharc_waverider_m5.py there). Reports: out/waverider/*.json,
WAVs out/waverider/<case>.wav (DNFW_WAVERIDER_OUT).

The unit runs as the RIFT walk runs a genie (dnfw.rift.walk): the slot in T_WORD, FRESH_WORD 1 on a slot's first block,
RET_WORD = a stub's address - 1, the frame's records and trigger word at the frame copy, each slot's note cell; it is
called for every slot of type WIDE_FIRST in track order. Every slot's 32 output words must be the model's, bit for bit,
every block, but for the sign of a zero (counted apart, as scripts/voyce_genie_check.py counts them).

Cost: runner instructions + 0.9 x (4 L2 reads + 10 DDR reads) (docs/design/dsp-load/voice-chain.md's clock model);
1 point = 18,540 cycles (dnfw.load.points). Not measured on a DN2.
"""
from __future__ import annotations

import json
import os
import pathlib
import random
import struct
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from dnfw.wavegenie import genie as G  # noqa: E402
from dnfw.wavegenie.v010 import factory, live  # noqa: E402

OUT = pathlib.Path(os.environ.get("DNFW_WAVERIDER_OUT", ROOT / "out" / "waverider"))
TYPE = 64                                   # a wide machine's runtime slot (dnfw.engines.machines WIDE_FIRST)
LINK = {0: G.AREA0_LINK, 1: G.CONST_LINK}
PLACES = {0: 0x20070000, 1: 0x81C00000}     # the voices in L2 (lent to lamps, lou.TAB), the const area at a free DDR place
CODE_DM = 0x20030000
CODE_SW = 0xB80000 + (CODE_DM - 0x20000000) // 2
STUB_SW = 0xB80000 + (0x2007F000 - 0x20000000) // 2
OUTBUF = 0x2C0000                           # the slots' buffers in the bench (BUFFERS + 4 t -> OUTBUF + 128 t)
POINT = 18_540
MEM_SCALE = 0.9
REGS = {"M5": 0, "M6": 1, "M7": 0xFFFFFFFF, "M13": 0, "M14": 1, "M15": 0xFFFFFFFF, "MODE1": 1 << 16,
        **{f"L{k}": 0 for k in range(16) if k not in (6, 7)}}
FRAME_BYTES = 168 + 146 * 16


# -- the unit ---------------------------------------------------------------------------------------------------------
def resolve_unit(text: str, work: pathlib.Path, load_sw: int = CODE_SW) -> tuple[str, bytes, list[int]]:
    """the unit's TEXT at LOAD_SW, its branches near -> (its resolved assembly, its object as big-endian parcels, each
    instruction's byte offset); also dnfw.wavegenie.lamp's RESOLVE"""
    from dnfw.lampise import asm as LA
    from dnfw.lampise import resolve as RS
    text = LA.near_branches(text)
    left = [ln for ln in text.splitlines() if ("JUMP " in ln or "CALL " in ln) and "(PC," not in ln and "(M14" not in ln]
    if left:
        raise ValueError(f"branches left far: {left[:4]}")
    return RS.resolve(text, load_sw, work / "unit")


def assemble(places: dict, work: pathlib.Path):
    from dnfw.image import sharc_object
    from dnfw.lampise import resolve as RS
    src, be, offs = resolve_unit(G.text(places[0], places[1]), work)
    stub = f".SECTION/PM seg_pmco;\n.NOCOMPRESS;\n{G.PREFIX}stub:\n      RTS;\n      NOP;\n"
    _s, sbe, _o = RS.resolve(stub, STUB_SW, work / "stub")
    return src, sharc_object.load_bytes(be), offs, sharc_object.load_bytes(sbe)


def relocations(link_code: bytes, place_code: bytes, offs: list[int]) -> dict:
    """every instruction the link and place builds differ in holds, in its low 32 bits (reloc.FIELD32), one area's
    address at the link build and the same offset into it at the place build"""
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


def lamp_report(work: pathlib.Path) -> dict:
    """the lamp file: its size, its unit's record, the loader's library taking it at a power-on (lamp.library), its
    ColdFire part with it (the CF pool: in, no why)"""
    from dnfw.wavegenie import lamp as WLP
    from dnfw.waverider import lamp as L
    data = WLP.lamp_file(resolve_unit, work / "lamp")
    cf = L.CfPool()
    lib, st = L.library([(data, 0)], L.base_key(), L.room(0), cf=cf)
    rec, _src, _be, _offs = WLP.record(resolve_unit, work / "rec")
    s = st[0]
    return {"file_bytes": len(data), "big": len(data) > L.FILE_MAX, "under_big_max": len(data) <= L.BIG_MAX,
            "state": L.STATE_TEXT.get(s.state, s.state), "cf": (s.cf, s.cf_in, s.cf_why),
            "ok": s.state == L.LS_OK and len(lib) <= L.room(0) and (s.cf, s.cf_in, s.cf_why) == (1, 1, 0),
            "library_bytes": len(lib), "record": rec}


def unit_report(work: pathlib.Path) -> tuple[dict, tuple]:
    from dnfw.waverider import reloc
    asm_l, asm_p = assemble(LINK, work / "link"), assemble(PLACES, work / "place")
    if asm_l[2] != asm_p[2]:
        raise ValueError("the layout moved with the places")
    ars = G.areas()
    rep = {"code_bytes": len(asm_p[1]), "instructions": len(asm_p[2]), "const_bytes": G.CONST_BYTES,
           "voice_bytes": G.STRIDE, "relocations": relocations(asm_l[1], asm_p[1], asm_p[2]),
           "areas_refused": [reloc.area_bad(a) for a in ars if reloc.area_bad(a)]}
    lr = lamp_report(work)
    rep["lamp"] = {k: v for k, v in lr.items() if k != "record"}
    if os.environ.get("DT2_SYX"):
        import lampise_check as LC
        rep["hwrules"] = LC.hwrules(lr["record"])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "unit.asm").write_text(asm_p[0], encoding="utf-8")
    return rep, asm_p


def unit_ok(rep: dict) -> bool:
    return (rep["relocations"]["ok"] and rep["relocations"]["under_max"] and not rep["areas_refused"]
            and rep["lamp"]["ok"] and rep.get("hwrules", {"ok": True})["ok"])


# -- the cases --------------------------------------------------------------------------------------------------------
NAMES = tuple(G.MODEL)                      # tun1 lev1 wav1 drif atk ofs1 pd1 nlev tun2 char wav2 base ofs2 pd2
DEFAULT = {**live.DEFAULTS, "tun1": live.TUN1_ZERO, "wav1": 0, "drif": 0}


def knob_word(name: str, k: int) -> int:
    """the frame word a page knob at K (0..127) writes for NAME: k << 8 scaled to its top (lampdesc: the record's coarse
    value is k * top / 127 for a top, k for none)"""
    top = G.KNOBS[G.MODEL[name]].top or 127
    return ((k * top + 63) // 127) << 8 if top != 127 else k << 8


def choice(n: int, i: int) -> int:
    return G.choice_middle(i, n) << 8


def _voice(t: int, rng: random.Random, osc2: bool) -> dict:
    w = dict(DEFAULT)
    w.update(drif=choice(G.TABLES, t % G.TABLES), nlev=choice(8, t % 8), atk=knob_word("atk", 60 + 4 * t),
             ofs1=knob_word("ofs1", rng.randrange(128)), pd1=knob_word("pd1", rng.randrange(128)),
             wav1=knob_word("wav1", rng.randrange(128)), lev1=knob_word("lev1", 60 + 3 * t))
    if osc2:
        w.update(char=knob_word("char", 40 + 5 * t), tun2=knob_word("tun2", rng.randrange(40, 90)),
                 wav2=knob_word("wav2", rng.randrange(128)), base=choice(G.TABLES, (t * 5 + 3) % G.TABLES),
                 ofs2=knob_word("ofs2", rng.randrange(128)), pd2=knob_word("pd2", rng.randrange(128)))
    return w


def case_blocks(case: str) -> dict[int, list[dict]]:
    """{track: [a block's {note, trig, words}]}: the tracks that play Waverider in the case"""
    rng = random.Random(f"wavegenie-{case}")
    if case == "one":                       # one note, the defaults: TBL PRIM, LEV 100, POS 0, no scanner, no osc 2
        w = dict(DEFAULT, drif=choice(G.TABLES, 0), nlev=choice(8, 0))
        return {0: [{"note": 60.0, "trig": b == 0, "w": dict(w)} for b in range(24)]}
    if case in ("v16on", "v16off"):         # 16 voices, every table and shape, POS moving, retriggers; osc 2 on / off
        out = {}
        for t in range(16):
            w, blocks = _voice(t, rng, case == "v16on"), []
            for b in range(40):
                if b % 9 == 4:
                    w["wav1"] = knob_word("wav1", rng.randrange(128))
                if case == "v16on" and b % 11 == 6:
                    w["wav2"] = knob_word("wav2", rng.randrange(128))
                blocks.append({"note": float(36 + 3 * t) + (t % 4) / 256.0, "trig": b % (13 + t) == 0, "w": dict(w)})
            out[t] = blocks
        return out
    if case == "fuzz":                      # every word random (16 bits), odd note cells (NaN, infinities, -0, < 0, > 127)
        odd = [float("nan"), float("inf"), -float("inf"), -0.0, -3.5, 131.25, 127.9, 0.0]
        out = {}
        for t in range(16):
            blocks = []
            for b in range(30):
                w = {n: rng.randrange(0x10000) for n in NAMES}
                if rng.random() < 0.3:
                    w["char"] = rng.randrange(0x100)            # osc 2 off on some blocks
                note = rng.choice(odd) if rng.random() < 0.2 else rng.uniform(0, 127)
                blocks.append({"note": note, "trig": rng.random() < 0.15, "w": w})
            out[t] = blocks
        return out
    if case == "toggle":                    # osc 2 switched on and off under a held note, MOVE ONE and ENV ending
        out = {}
        for t, shape in ((0, 6), (1, 7), (2, 4), (3, 5)):
            w = dict(DEFAULT, drif=choice(G.TABLES, 2 + t), nlev=choice(8, shape), atk=knob_word("atk", 127),
                     ofs1=knob_word("ofs1", 100), pd1=knob_word("pd1", 20), base=choice(G.TABLES, 8 - t),
                     tun2=knob_word("tun2", 76), wav2=knob_word("wav2", 90))
            blocks = []
            for b in range(48):
                w["char"] = knob_word("char", 100) if (b // 6) % 2 else 0
                blocks.append({"note": 48.0 + 7 * t, "trig": b in (0, 30), "w": dict(w)})
            out[t] = blocks
        return out
    raise KeyError(case)


CASES = ("one", "v16on", "v16off", "fuzz", "toggle")
GATE_CASES = ("one", "v16on", "fuzz", "toggle")


def model(blocks: list[dict]):
    """the v0.10 model's float32 output for one voice"""
    import numpy as np
    tabs = factory.tables()
    rows = [(blk["note"], blk["w"]["wav1"], blk["w"]["drif"], blk["w"]["tun1"], blk["trig"],
             {k: blk["w"][k] for k in live.DEFAULTS}) for blk in blocks]
    out, _ph = live.render_blocks(tabs, rows, precision="float32")
    return np.array(out, dtype="<f4")


def frame_pokes(case: dict[int, list[dict]], b: int) -> dict[int, int]:
    """block B's words: the frame copy (types, the trigger word, the records) and the note cells"""
    fr = bytearray(FRAME_BYTES)
    trig = 0
    for t, blocks in case.items():
        blk = blocks[b]
        struct.pack_into("<H", fr, 148 + 2 * t, TYPE)
        for name, word in blk["w"].items():
            struct.pack_into("<H", fr, 168 + 146 * t + 2 * G.SLOT[name], word & 0xFFFF)
        trig |= int(blk["trig"]) << (16 + t)
    struct.pack_into("<I", fr, G.TRIG_WORD - G.FRAME, trig)
    pokes = {G.FRAME + k: struct.unpack_from("<I", fr, k)[0] for k in range(0, FRAME_BYTES, 4)}
    for t, blocks in case.items():
        pokes[G.NOTE_CELLS + 4 * t] = struct.unpack("<I", struct.pack("<f", blocks[b]["note"]))[0]
    return pokes


# -- the runner ---------------------------------------------------------------------------------------------------------
def memory_of(dk, code: bytes, stub: bytes):
    """the bench's memory: the stock image, the unit and its stub, the voices zero, the const area as the store holds it"""
    from dnfw.image import bootstream
    import lampise_check as LC
    stream, _base = LC.stock_stream(dk)
    blocks = [(dk.ldr.sw_to_byte(CODE_SW), code), (dk.ldr.sw_to_byte(STUB_SW), stub),
              (PLACES[0], bytes(16 * G.STRIDE)), (PLACES[1], G.const_bytes())]
    extra = b"".join(bootstream.block(a, d) for a, d in blocks)
    return dk.ldr.LoadedMemory.from_stream(bootstream.insert_before_final(stream, extra))


class Bench:
    """the genie run as the RIFT walk runs it, block by block, every Waverider slot in track order"""

    def __init__(self, dk, memory, ret_sw: int):
        import voyce_genie_check as VC
        self.dk, self.memory, self.runner, self.seen, self.ret_sw = dk, memory, None, set(), ret_sw
        self.cnt = VC.Counter()

    def block(self, b: int, pokes: dict[int, int], tracks: list[int]) -> tuple[list, dict]:
        """block B -> ([instr, L1, L2, DDR] summed over its slots, {slot: its 32 output words}, {slot: its sums})"""
        import sharc_waverider_render as m1
        dk = self.dk
        pokes = {**pokes, G.WALK["RET_WORD"]: STUB_SW - 1}
        if self.runner is None:
            pokes.update({G.BUFFERS + 4 * t: OUTBUF + 128 * t for t in range(16)})
        sums, outs, each = [0, 0, 0, 0], {}, {}
        for t in tracks:
            p = {**pokes, G.WALK["T_WORD"]: t, G.WALK["FRESH_WORD"]: int(t not in self.seen)}
            r = self.runner
            self.runner = r.fresh_call(CODE_SW, regs=REGS) if r else dk.run.Runner(self.memory, CODE_SW, regs=REGS)
            for a, w in p.items():
                m1.poke(dk, self.runner.state, a, w)
            pokes = {}
            self.cnt.n, self.cnt.on = [0, 0, 0], True
            res = self.runner.run(5_000_000)
            self.cnt.on = False
            # the walk's return (`JUMP (M14, I12)`, not delayed) must land on the stub (RET_WORD + M14), whose RTS
            # the runner halts on (no call on its stack). A halt on the return itself is the runner taking a delayed
            # `JUMP (Mm, Ix) (DB)` for a compiler return: selas wrote that word for this line before patch 0005
            # (tools/selache/0005-sharc-plus-branch-fields.patch), and on the DSP it jumps through I8
            if res.halt.reason != "return without followed call" or res.halt.pc_sw != STUB_SW:
                own = " (the unit's own return: it never reached the stub)" if res.halt.pc_sw == self.ret_sw else ""
                raise RuntimeError(f"block {b} slot {t}: stopped {res.halt} at {res.halt.pc_sw:#x}{own}")
            n = self.cnt.n
            one = [res.instructions, n[0], n[1], n[2]]
            each[t] = one
            sums = [x + y for x, y in zip(sums, one)]
            outs[t] = [m1.peek(dk, self.runner.state, OUTBUF + 128 * t + 4 * k) for k in range(32)]
            self.seen.add(t)
        return sums, outs, each


def cycles_of(s: list) -> int:
    return round(s[0] + MEM_SCALE * (4 * s[2] + 10 * s[3]))


def return_sw(src: str, offs: list[int]) -> int:
    """the unit's return instruction (`JUMP (M14, I12)`) as the runner's pc"""
    from dnfw.lampise import resolve as RS
    k = [n for n, ln in enumerate(RS.instruction_lines(src)) if "JUMP (M14, I12)" in src.split("\n")[ln]]
    if len(k) != 1:
        raise ValueError(f"the unit has {len(k)} returns")
    return CODE_SW + offs[k[0]] // 2


def run_case(case: str, dk, unit: tuple, render: bool = False) -> dict:
    """the case block by block, each slot's 32 words against the model, bit for bit but for the sign of zero"""
    import numpy as np
    cb = case_blocks(case)
    tracks = sorted(cb)
    nb = len(cb[tracks[0]])
    t0 = time.time()
    want = {t: model(cb[t]).view("<u4") for t in tracks}
    t_model = time.time() - t0
    src, code, offs, stub = unit
    bench = Bench(dk, memory_of(dk, code, stub), return_sw(src, offs))
    zeros, seen, bad, rows, per_voice = 0, [], [], [], []
    out = np.zeros((16, 32 * nb), "<u4")
    t0 = time.time()
    for b in range(nb):
        sums, outs, each = bench.block(b, frame_pokes(cb, b), tracks)
        for t, got in outs.items():
            out[t, 32 * b:32 * b + 32] = got
            ref = want[t][32 * b:32 * b + 32]
            diff = [k for k in range(32) if int(ref[k]) != got[k]]
            sign = [k for k in diff if (int(ref[k]) | got[k]) == 0x80000000]
            zeros += len(sign)
            if len(diff) > len(sign):
                bad.append([b, t])
                if len(seen) < 6:
                    seen += [(b, t, k, f"{int(ref[k]):#010x}", f"{got[k]:#010x}") for k in diff if k not in sign][:2]
        rows.append(sums + [cycles_of(sums)])
        per_voice += [cycles_of(s) for s in each.values()]
    t_run = time.time() - t0
    worst = max(range(nb), key=lambda k: rows[k][4])
    f = out.view("<f4")
    rep = {"case": case, "tracks": len(tracks), "blocks": nb, "ok": not bad, "differ_n": len(bad), "differ_at": bad[:10],
           "differ_words": seen, "zero_sign_only_words": zeros,
           "finite": bool(np.all(np.isfinite(f))), "peak": float(np.max(np.abs(f))),
           "worst_block": {"b": worst, "instr": rows[worst][0], "L1": rows[worst][1], "L2": rows[worst][2],
                           "DDR": rows[worst][3], "cycles": rows[worst][4], "points": round(rows[worst][4] / POINT, 3)},
           "voice_block_cycles": {"max": max(per_voice), "mean": round(sum(per_voice) / len(per_voice)),
                                  "max_points": round(max(per_voice) / POINT, 3)},
           "wall_s": {"model": round(t_model, 1), "runner": round(t_run, 1)}}
    if render:
        wav(OUT / f"{case}.wav", f.astype(np.float64).sum(0))
    return rep


def wav(path: pathlib.Path, y) -> None:
    import wave
    import numpy as np
    pk = float(np.max(np.abs(y))) or 1.0
    g = min(1.0, 0.89 / pk)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes((np.clip(y * g, -1, 1) * 32767).round().astype("<i2").tobytes())


def cf_report(work: pathlib.Path) -> dict:
    """(2.2.0, POOL22's shared hook) Waverider's ColdFire module (csrc/wavegenie/wv_text.c) and Voyce's, built for this
    base and taken at one power-on as cfmods.c takes them (cflamp.load): both in, both on HOOK_WIDE_TEXT's chain in load
    order, the hook's own word left to the stub (no W_CF_DUP)"""
    from dnfw.voyce import lamp as VL
    from dnfw.wavegenie import lamp as WLP
    from dnfw.waverider import cflamp as CF
    key = CF.base_key()
    mods = [VL.cf_module(work / "vy", key)[0], WLP.cf_module(work / "wv", key)[0]]
    chain: list[tuple[int, int]] = []
    whys, table, _mem = CF.load([CF.pack(m) for m in mods], key, CF.HOOK_N, (CF.POOL, CF.POOL + CF.POOL_BYTES), chain)
    takers = CF.ask(chain, CF.HOOK_WIDE_TEXT)
    rep = {"whys": whys, "takers": len(takers), "hook_in_table": CF.HOOK_WIDE_TEXT in table,
           "waverider_bytes": CF.span(mods[1])}
    rep["ok"] = whys == [0, 0] and len(takers) == 2 and not rep["hook_in_table"]
    return rep


def gate(dk, asm: tuple, unit: dict) -> tuple[bool, dict]:
    """the ship_gate step `waverider`: the unit and its lamp, GATE_CASES bit for bit to the v0.10 model, the release's
    lamps with it at one power-on (voyce_genie_check.room: the store, the DDR pool, two big lamps), its ColdFire module beside
    Voyce's on the shared text hook (cf_report)"""
    import voyce_genie_check as VC
    rep = {"unit": unit_ok(unit), "lamp_bytes": unit["lamp"]["file_bytes"]}
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        rep["cf"] = cf_report(pathlib.Path(tmp))
    for c in GATE_CASES:
        r = run_case(c, dk, asm)
        rep[c] = r["ok"] and r["finite"]
        rep[f"{c}_voice_max_points"] = r["voice_block_cycles"]["max_points"]
    VC.OUT.mkdir(parents=True, exist_ok=True)        # (room packs the release in a folder there)
    room = VC.room()
    rep["room"] = {k: room[k] for k in ("lamps", "library_bytes", "store_bytes", "ddr_refused", "ok")}
    rep["room"]["waverid"] = room["states"].get("waverid")
    from dnfw.waverider import lamp as L
    ok_room = room["ok"] and room["states"].get("waverid") == L.STATE_TEXT[L.LS_OK]
    return all(rep[k] for k in ("unit", *GATE_CASES)) and ok_room and rep["cf"]["ok"], rep


def main(argv: list[str]) -> int:
    import sharc_waverider_render as m1
    if argv[:1] == ["gate"]:
        os.environ["DNFW_DIGIKIT_SHARC"] = argv[argv.index("--digikit") + 1]
        sys.path.insert(0, os.environ["DNFW_DIGIKIT_SHARC"] + "/tools")
    OUT.mkdir(parents=True, exist_ok=True)
    what, cases = argv[0], [c for c in argv[1:] if not c.startswith("--")]
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        rep, asm = unit_report(pathlib.Path(tmp))
    print("unit:", json.dumps(rep), flush=True)
    (OUT / "unit.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    if what == "unit":
        return 0 if unit_ok(rep) else 1
    dk = m1.Digikit(pathlib.Path(os.environ["DNFW_DIGIKIT_SHARC"]))
    if what == "gate":
        ok, r = gate(dk, asm, rep)
        js = pathlib.Path(argv[argv.index("--json") + 1]) if "--json" in argv else OUT / "gate.json"
        js.write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
        print(("PASS " if ok else "FAIL ") + json.dumps(r), flush=True)
        return 0 if ok else 1
    failed = []
    for c in cases or CASES:
        r = run_case(c, dk, asm, render=what == "render")
        print(f"{'PASS' if r['ok'] else 'FAIL'} {c}:", json.dumps(r), flush=True)
        (OUT / f"{c}.json").write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
        if not r["ok"]:
            failed.append(c)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
