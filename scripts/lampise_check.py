"""(2.0, lampise) a lampised digikit machine checked on the bench (docs/design/dsp-load/lampise.md 5, 7).

    python scripts/lampise_check.py [MODULE_ID ...]        (default: every vendored module)

In the bench container (selas, the ROMs, digikit's SHARC runner under DNFW_DIGIKIT_SHARC, Digitone II OS 1.11 and 1.12).
A module passes when all four hold:
1. unit: its unit assembles through m3._selas (its MODIFY and multifunction checks), the branches settle, and digikit's
   decoder walks it with every instruction known and on selas's boundaries.
2. hwrules: the unit at its lamp place in stock 1.12's DSP image breaks no SHARC+ hardware rule (gate_hwrules_units' way).
3. lamp: its record and lamp file pack (pack.lamp_file), and lamps.c's model takes it as a wide machine with its page.
4. run: digikit's own code, untouched (its labels kept, its branches linked absolute at REF_SW, called as digikit's adapter
   calls it: R4 state, R8 dk_voice_in, R12 parameters, I13 the return, M13 = 0) and the lamp unit (the RIFT walk's genie
   contract, its area 0 and frame as the DSP holds them) run the same cases in digikit's SHARC runner: the same 32 floats
   every block, bit for bit, on slot 0 and slot 5. An entry-style module (TERRAIN, 40 words on frame slots 25..64): the
   frame holds each knob's record word, digikit's code gets the word the shim makes of it (pack.fix_of: a list scaled,
   a narrower range clamped); the unit's constants area (its data words) poked as the lamp's loader leaves it; both
   codes get the same sums from asm.short_adds (bytes digikit's runner decodes as selas wrote them, lampise.md 7).
   (2.1) The unit's voice is NaN in every word before its first note; the cases include 130 and 200 blocks (PLUCK's line,
   a retrigger with the pitch falling) and a 16-voice run (16 notes in one block, each voice against its own state).
Prints PASS or FAIL a step; exit 0 when every module passes. A JSON report: out/lampise/<module>.json.
"""
from __future__ import annotations

import dataclasses
import json
import os
import pathlib
import struct
import sys
import tempfile


from dnfw.lampise import asm as A
from dnfw.lampise import dkmodule as DK
from dnfw.lampise import pack as P
from dnfw.lampise import resolve as RS

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "lampise"
IMAGE_111 = ROOT / "00_Resources" / "00_Firmware" / "Digitone_II_OS1.11_dist.zip"
SKILL = pathlib.Path(os.environ.get("DNFW_SKILL", ROOT.parent / "digitone-2-modding-skill"))
# where the run step places things in DN2 1.11's memory: spans its boot stream never loads (sharc_waverider_render's
# CODE_SW .., and DM from 0x280000 on: Spots finds a free span there, checked against the stream)
REF_SW = 0x180000                           # digikit's code
UNIT_SW = 0x188000                          # the lamp unit (its code relocated here: position-independent but for I13)
STUB_SW = 0x190000                          # an RTS both return to: the runner halts there ("return without followed call")
# (2026-12-20: 64 KB a code span, TERRAIN's code is about 40 KB; 16 KB before)
DM_FROM, DM_TO = 0x280000, 0x3A0000         # L1's DM byte addresses (sharc_waverider_render expect_1c0790)
SLOTS = (0, 5)
VOICES = 16                                 # (2.1) the 16-voice run: every slot's voice in area 0, and digikit's 16 states
POISON = 0x7FC0DEAD                         # (2.1) a NaN in every word of a voice before its first note: what is read unwritten shows


@dataclasses.dataclass(frozen=True)
class Spots:
    """the run's DM places from BASE: digikit's state, input, parameters, output and data words; the unit's areas 0 and 1
    and its slots' buffers (128 B each)"""
    base: int
    state_bytes: int
    stride: int
    data_words: int = 0                     # the module's data words (TERRAIN: 802)

    @property
    def data_room(self) -> int:
        return max(0x100, -(-4 * (self.data_words + 1) // 0x100) << 8)

    @property
    def ref_state(self) -> int:
        return self.base

    @property
    def ref_in(self) -> int:
        return self.base + (-(-self.state_bytes // 0x100) << 8)

    @property
    def ref_par(self) -> int:
        return self.ref_in + 0x40

    @property
    def ref_out(self) -> int:
        return self.ref_in + 0x100

    @property
    def ref_data(self) -> int:
        return self.ref_in + 0x200

    @property
    def area1(self) -> int:
        return self.ref_data + self.data_room

    @property
    def area2(self) -> int:
        """the const area of the data words' values (a module with more than A.DATA_INLINE_MAX)"""
        return self.area1 + self.data_room

    @property
    def unit_out(self) -> int:
        return self.area2 + self.data_room

    @property
    def area0(self) -> int:
        return (self.unit_out + 0x800 + 0xFFF) & ~0xFFF

    @property
    def ref_room(self) -> int:
        return -(-self.state_bytes // 0x100) << 8

    def ref16(self, k: int) -> int:
        """digikit's state of voice K in the 16-voice run, after area 0's 16 voices"""
        return self.area0 + VOICES * self.stride + k * self.ref_room

    @property
    def end(self) -> int:
        return self.ref16(VOICES)


def spots(dk, base_memory, m: DK.Module) -> Spots:
    """the first DM span from DM_FROM (4 KB steps) the 1.11 stream loads nothing into, big enough for M's run"""
    L = A.layout(m)
    for base in range(DM_FROM, DM_TO, 0x1000):
        s = Spots(base, m.desc["state_bytes"], L.stride, len(m.data))
        if s.end > DM_TO:
            break
        if {o for _, _, o in base_memory.owner_runs(dk.ldr.SW_ALIAS_BASE + base, s.end - base)} == {None}:
            return s
    raise SystemExit(f"no free DM span for {m.id}'s run")
BLOCKS = 24
LONG = 130                                  # (2.1) a note's first 130 blocks: PLUCK's line is first read some 128 blocks on
REGS = {"M5": 0, "M6": 1, "M7": 0xFFFFFFFF, "M13": 0, "M14": 1, "M15": 0xFFFFFFFF,
        **{f"L{k}": 0 for k in range(6)}, **{f"L{k}": 0 for k in range(8, 16)}}


# -- 1. the unit -----------------------------------------------------------------------------------------------------
def unit(m: DK.Module, work: pathlib.Path, load_sw: int, sp: Spots) -> dict:
    src, be, offs = RS.resolve(P.text(m, sp.area0, sp.area1, sp.area2), load_sw, work / "unit")
    from dnfw.image import sharc_object
    code = sharc_object.load_bytes(be)
    return {"src": src, "be": be, "offs": offs, "code": code}


def decode(dk, memory, lo: int, nbytes: int, offs: list[int], src: str) -> dict:
    lines = src.split("\n")
    texts = [lines[n] for n in RS.instruction_lines(src)]
    walk = dk.walk(memory, lo, lo + nbytes // 2)
    starts = [(sw - lo) * 2 for sw, _, _, _ in walk]
    unknown = [f"{sw:#x}" for sw, _, form, _ in walk if form == "unknown"]
    first = next((k for k, (a, b) in enumerate(zip(starts, offs)) if a != b), None)
    rep = {"instructions": len(walk), "boundaries_agree": starts == offs, "unknown": unknown,
           "ok": starts == offs and not unknown}
    if first is not None:
        rep["first_disagreement"] = {"instruction": first, "selas_offset": offs[first], "digikit_offset": starts[first],
                                     "digikit_form": walk[first - 1][2] if first else None,
                                     "source": [ln.strip() for ln in texts[max(0, first - 2):first + 1]]}
    return rep


# -- 2. hardware rules -----------------------------------------------------------------------------------------------
def hwrules(rec: list[int]) -> dict:
    import gate_hwrules as H
    from dnfw.image import bootstream as BS
    from dnfw.waverider import loader as LD
    scripts = SKILL / "skills" / "digitone-2-modding-skill" / "scripts"
    syx = pathlib.Path(os.environ["DT2_SYX"])
    if not (scripts / "hwrules.py").exists():
        return {"ok": False, "why": f"no hwrules.py under {SKILL}"}
    with tempfile.TemporaryDirectory() as ws:
        wsp = pathlib.Path(ws)
        (wsp / "repos").mkdir()
        (wsp / "repos" / "dnfw").symlink_to(H.ROOT)
        (wsp / "extracted").mkdir()
        stock7 = H.section7(syx)
        (wsp / "extracted" / "section_7.bin").write_bytes(stock7)
        os.environ["DN2_WORKSPACE"] = ws
        sys.path.insert(0, str(scripts))
        import dn2frame as D
        import hwrules as HR
        base = D.image_from_sec7(stock7)
        n = rec[3]
        code = struct.pack(f"<{n}I", *rec[LD.UNIT_HDR:LD.UNIT_HDR + n])
        place = rec[2]
        img = D.image_from_sec7(BS.insert_before_final(stock7, BS.block(place, code + bytes(96))))
        lo = LD.ddr_sw(place)
        hi = lo + len(code) // 2
        count = sum(1 for i in img.linear(lo, end=hi, stop_invalid=False) if i.sw < hi)
        bad = HR.new_violations(img, base, [(lo, hi)])
    return {"instructions": count, "violations": [f"{r} {a:#x} {b} {t}" for r, a, b, t in bad[:12]],
            "ok": bool(count) and not bad}


# -- 3. the lamp -----------------------------------------------------------------------------------------------------
def lamp(m: DK.Module, work: pathlib.Path) -> tuple[dict, list[int]]:
    from dnfw.waverider import lamp as L
    from dnfw.waverider import loader as LD
    f, texts = P.lamp_file([m], work / "lamp")
    rec, _src = P.record(m, work / "rec", 0, P.place(0))
    wide, descs = L.Wide(), []
    _lib, st = L.library([(f, 0)], L.base_key(), L.room(0), descs=descs, lib_at=LD.lib_ddr(), wide=wide)
    s = st[0]
    ok = s.state == L.LS_OK and s.accepted == s.genies >= 1 and len(wide) == 1 and wide.described
    return {"bytes": len(f), "state": s.state, "genies": s.genies, "accepted": s.accepted,
            "refused_mask": s.refused_mask, "wide": [hex(w) for w in wide], "described": sorted(wide.described),
            "ok": bool(ok)}, rec


# -- 4. the run ------------------------------------------------------------------------------------------------------
def reference_text(m: DK.Module, sp: Spots) -> str:
    """digikit's code as its linker would place it: labels kept, every branch absolute (`// => label.`), its data words at
    sp.ref_data, no shim"""
    parts = [A.include(p.read_text(encoding="utf-8")) for p in m.dsp]
    parts += [DK.HELPERS[h].read_text(encoding="utf-8") for h in m.helpers]
    text = A.short_adds(A.data_refs(A._split_labels(A.preprocess("\n".join(A._code_only(t) for t in parts))), m,
                                    sp.ref_data))         # (the same sums, bytes digikit's runner decodes as selas wrote them)
    out = []
    for line in text.splitlines():
        code, _, note = line.partition("//")
        b = A._BRANCH.match(code)
        out.append(f"{b.group(1)}{b.group(2)}{b.group(3).upper()} 0x0;     // => {b.group(4)}." if b else line)
    return ".SECTION/PM seg_pmco;\n" + "\n".join(out) + "\n"


def stub(work: pathlib.Path) -> bytes:
    from dnfw.image import sharc_object
    _src, be, _o = RS.resolve(".SECTION/PM seg_pmco;\nlp_stub:\n    RTS;\n    NOP;\n", STUB_SW, work / "stub", checked=False)
    return sharc_object.load_bytes(be)


def stock_stream(dk):
    import sharc_waverider_render as m1
    stream = m1.dn2_section7(IMAGE_111)
    return stream, dk.ldr.LoadedMemory.from_stream(stream)


def memory_with(dk, stream: bytes, base, spans: list[tuple[int, bytes]]):
    from dnfw.image import bootstream
    for at_sw, blob in spans:
        at = dk.ldr.sw_to_byte(at_sw)
        owners = {o for _, _, o in base.owner_runs(at, len(blob))}
        assert owners == {None}, f"{at_sw:#x}+{len(blob)} overlaps DN2 1.11's blocks {owners}"
    assert REF_SW + len(spans[0][1]) // 2 <= UNIT_SW and UNIT_SW + len(spans[1][1]) // 2 <= STUB_SW, "code spans overlap"
    extra = b"".join(bootstream.block(dk.ldr.sw_to_byte(a), b) for a, b in spans)
    return dk.ldr.LoadedMemory.from_stream(bootstream.insert_before_final(stream, extra))


def cases(m: DK.Module) -> list[dict]:
    """each: the knobs a block (a list per block), the blocks a note starts on, its note and velocity"""
    n = len(m.params)
    dflt = [p.default for p in m.params]
    sweep = [[(37 * b + 19 * k) % 128 for k in range(n)] for b in range(BLOCKS)]
    return [
        {"name": "defaults, one note", "knobs": [dflt] * BLOCKS, "notes": {0}, "note": 60, "fine": 0, "vel": 100},
        {"name": "knobs moving every block", "knobs": sweep, "notes": {0}, "note": 48, "fine": 0x40, "vel": 127},
        {"name": "all knobs up, retrigger at 9 and 17", "knobs": [[127] * n] * BLOCKS, "notes": {0, 9, 17},
         "note": 72, "fine": 0x80, "vel": 1},
        {"name": "low note, knobs zero", "knobs": [[0] * n] * BLOCKS, "notes": {0, 3}, "note": 0, "fine": 0, "vel": 64},
        # (2.1) the dearest block of a note's first LONG blocks, and a retrigger on a string that has filled its line, the
        # pitch then falling to note 0 (PLUCK reads further back than the new note wrote: lampise.lazy's case)
        {"name": f"defaults, {LONG} blocks", "knobs": [dflt] * LONG, "notes": {0}, "note": 60, "fine": 0, "vel": 100},
        {"name": "retrigger a sounding string, the pitch falling", "knobs": [dflt] * (LONG + 70), "notes": {0, LONG},
         "note": [24] * LONG + [96, 96] + [max(0, 90 - 6 * k) for k in range(68)], "fine": 0, "vel": 127},
    ]


def note_at(case: dict, b: int) -> int:
    """the case's note at block B (one note, or one a block)"""
    return case["note"][b] if isinstance(case["note"], list) else case["note"]


class Run:
    def __init__(self, dk, memory, entry_sw: int):
        self.dk, self.memory, self.entry = dk, memory, entry_sw
        self.runner = None
        self.instructions = []

    def call(self, at_sw: int, regs: dict, pokes: dict[int, int]) -> None:
        import sharc_waverider_render as m1
        r = self.runner.fresh_call(at_sw, regs={**REGS, **regs}) if self.runner else \
            self.dk.run.Runner(self.memory, at_sw, regs={**REGS, **regs})
        for a, v in pokes.items():
            m1.poke(self.dk, r.state, a, v)
        res = r.run(400_000)
        if res.halt.reason != "return without followed call" or res.halt.pc_sw != STUB_SW:
            raise RuntimeError(f"stopped: {res.halt} (at {res.halt.pc_sw:#x})")
        self.runner = r
        self.instructions.append(res.instructions)

    def floats(self, at: int) -> list[int]:
        import sharc_waverider_render as m1
        return [m1.peek(self.dk, self.runner.state, at + 4 * k) for k in range(32)]


def slot_word(m: DK.Module, knob: int, slot: int) -> int:
    """the frame's word for KNOB on SLOT: knob << 8; an entry-style module's (wide records of their own ranges) inside its
    record's range, and knob 127 its record's top (0x7ffe on FM TONE's ratio offsets): what a wide knob can write"""
    if not m.slots:
        return knob << 8
    lo, hi = P.wide_range(slot)
    return hi if knob == 127 else min(max(knob << 8, lo), hi)


def module_words(m: DK.Module, knobs: list[int]) -> list[int]:
    """the parameter words digikit's own code is given: the frame's words, each made the module's range (pack.fix_of's
    Fix.apply, the model of the shim's code)"""
    ks = P.knobs(m)
    out = []
    for k, (v, kn) in enumerate(zip(knobs, ks)):
        w = slot_word(m, v, kn.frame_slot)
        out.append(kn.fix.apply(w) if kn.fix else w)
    return out


def frame_words(case, b: int, t: int, slots_of, sp: Spots, m: DK.Module | None = None) -> dict[int, int]:
    """the frame's words for slot T at block B (dnfw.rift.bench.Frame's halves), the trig word, the walk's words"""
    w: dict[int, int] = {}

    def half(off: int, v: int) -> None:
        a = A.FRAME + off
        cur = w.get(a & ~3, 0)
        w[a & ~3] = (cur & 0xFFFF) | (v & 0xFFFF) << 16 if a & 2 else (cur & 0xFFFF0000) | (v & 0xFFFF)
    for k, slot in enumerate(slots_of):
        v = case["knobs"][b][k]
        half(A.RECORDS_OFFSET + 2 * slot + A.FRAME_STRIDE * t, slot_word(m, v, slot) if m else v << 8)
    half(A.NOTE_OFFSET + 2 * t, note_at(case, b) << 8 | case["fine"])
    half(A.VEL_OFFSET + 2 * t, case["vel"] << 8)
    w[A.TRIG_WORD] = w.get(A.TRIG_WORD, 0) & 0xFFFF | ((1 << 16 + t) if b in case["notes"] else 0)   # (its low half: slot 15's note)
    w[A.WALK.T_WORD] = t
    w[A.WALK.RET_WORD] = STUB_SW - 1
    w[A.WALK.FRESH_WORD] = int(b == 0)
    if b == 0:                                  # (2.1) the voice's words as a machine before it left them: NaN
        w.update({sp.area0 + t * sp.stride + 4 * k: POISON for k in range(sp.stride // 4)})
    w[A.BUFFERS + 4 * t] = sp.unit_out + 128 * t
    if b == 0:                                  # the lamp's load: area 1 zero (its flag: not set up yet), area 2 its values
        w.update({sp.area1 + 4 * k: 0 for k in range(len(case["data"]) + 1)})
        if len(case["data"]) > A.DATA_INLINE_MAX:
            w.update({sp.area2 + 4 * k: v for k, (_n, v) in enumerate(case["data"])})
    return w


def run(m: DK.Module, dk, ref_src: str, ref_offs: list[int], memory, sp: Spots) -> dict:
    labels = RS.labels(ref_src)
    at = {name: REF_SW + ref_offs[k] // 2 for name, k in labels.items()}
    d = m.desc
    slots_of = tuple(k.frame_slot for k in P.knobs(m))
    out = []
    for case in cases(m):
        case = {**case, "data": m.data}
        for t in SLOTS:
            ref, ours = Run(dk, memory, at[m.render]), Run(dk, memory, UNIT_SW)
            blk, bad, peak, ref_block = 0, [], 0.0, []
            for b in range(len(case["knobs"])):
                done = len(ref.instructions)
                ours.call(UNIT_SW, {}, frame_words(case, b, t, slots_of, sp, m))
                knobs = module_words(m, case["knobs"][b])
                vin = {sp.ref_in + 4 * k: v for k, v in enumerate(
                    (note_at(case, b) << 8 | case["fine"], case["vel"] << 8, 0, sp.ref_out, t, 0, 1))}
                par = {sp.ref_par + 4 * k: v for k, v in enumerate(knobs)}
                regs = {"R4": sp.ref_state, "R8": sp.ref_in, "R12": sp.ref_par, "I13": STUB_SW}
                if b == 0:                              # digikit's load: the whole state zero, the data words their values
                    zero = {sp.ref_state + 4 * k: 0 for k in range(-(-d["state_bytes"] // 4))}
                    zero.update({sp.ref_data + off: v for (_n, v), off in zip(m.data, A.data_area(m).values())})
                    ref.call(STUB_SW, {}, zero)        # (an RTS: the pokes land, nothing runs)
                if b in case["notes"]:                  # a note: state_clear_bytes zero, block 0, note_on
                    blk = 0
                    clear = {sp.ref_state + 4 * k: 0 for k in range(d["state_clear_bytes"] // 4)}
                    ref.call(at[m.note_on], regs, {**vin, **par, **clear, sp.ref_in + 8: 0})
                ref.call(at[m.render], regs, {**vin, **par, sp.ref_in + 8: blk})
                blk += 1
                got, want = ours.floats(sp.unit_out + 128 * t), ref.floats(sp.ref_out)
                if got != want:
                    bad.append(b)
                peak = max(peak, *(abs(struct.unpack("<f", struct.pack("<I", x))[0]) for x in got))
                ref_block.append(sum(ref.instructions[done:]) - (ref.instructions[done] if b == 0 else 0))
            notes = [ours.instructions[b] for b in sorted(case["notes"])]
            out.append({"case": case["name"], "slot": t, "blocks": len(case["knobs"]), "differ_at": bad[:8],
                        "peak": round(peak, 6), "unit_instructions_max": max(ours.instructions),
                        "unit_note_blocks": notes, "unit_other_max": max(n for b, n in enumerate(ours.instructions)
                                                                         if b not in case["notes"]),
                        "digikit_instructions_max": max(ref_block),
                        "sounds": peak > 1e-4, "ok": not bad})
    # bit for bit everywhere, and not a comparison of silences: at least half the cases sound (PLUCK's low note first
    # reads its line N samples, some 128 blocks, after the note: silent in 24 blocks, as digikit's own code is)
    sounding = sum(c["sounds"] for c in out)
    return {"cases": out, "sounding": f"{sounding}/{len(out)}", "ok": all(c["ok"] for c in out) and 2 * sounding >= len(out)}


def run16(m: DK.Module, dk, ref_src: str, ref_offs: list[int], memory, sp: Spots) -> dict:
    """(2.1) VOICES notes struck in one block, the defaults, note 60, LONG blocks: every voice in its slot, one after the
    other as the walk calls them (the module's data words shared: PLUCK's noise goes on from voice to voice), each against
    digikit's code on its own state, bit for bit; the unit's instructions summed over the voices, a block"""
    labels = RS.labels(ref_src)
    at = {name: REF_SW + ref_offs[k] // 2 for name, k in labels.items()}
    d = m.desc
    slots_of = tuple(k.frame_slot for k in P.knobs(m))
    dflt = [p.default for p in m.params]
    case = {"name": f"{VOICES} notes in one block, defaults", "knobs": [dflt] * LONG, "notes": {0}, "note": 60, "fine": 0,
            "vel": 100, "data": m.data}
    area1 = {sp.area1 + 4 * k for k in range(len(m.data) + 1)}
    ref, ours = Run(dk, memory, at[m.render]), Run(dk, memory, UNIT_SW)
    bad, sums, by_voice = [], [], []
    for b in range(LONG):
        total = 0
        for t in range(VOICES):
            w = frame_words(case, b, t, slots_of, sp, m)
            if t:                                   # area 1 is zero at the lamp's load only, before the first voice
                w = {a: v for a, v in w.items() if a not in area1}
            ours.call(UNIT_SW, {}, w)
            total += ours.instructions[-1]
            if b == 0:
                by_voice.append(ours.instructions[-1])
            vin = {sp.ref_in + 4 * k: v for k, v in enumerate((60 << 8, 100 << 8, 0, sp.ref_out, t, 0, 1))}
            par = {sp.ref_par + 4 * k: v for k, v in enumerate(module_words(m, dflt))}
            regs = {"R4": sp.ref16(t), "R8": sp.ref_in, "R12": sp.ref_par, "I13": STUB_SW}
            if b == 0:
                zero = {sp.ref16(t) + 4 * k: 0 for k in range(-(-d["state_bytes"] // 4))}
                if not t:
                    zero.update({sp.ref_data + off: v for (_n, v), off in zip(m.data, A.data_area(m).values())})
                ref.call(STUB_SW, {}, zero)
                clear = {sp.ref16(t) + 4 * k: 0 for k in range(d["state_clear_bytes"] // 4)}
                ref.call(at[m.note_on], regs, {**vin, **par, **clear, sp.ref_in + 8: 0})
            ref.call(at[m.render], regs, {**vin, **par, sp.ref_in + 8: b})
            if ours.floats(sp.unit_out + 128 * t) != ref.floats(sp.ref_out):
                bad.append([b, t])
        sums.append(total)
    return {"case": case["name"], "blocks": LONG, "differ_at": bad[:8], "unit_note_block": sums[0], "unit_note_by_voice": by_voice,
            "unit_other_max": max(sums[1:]), "ok": not bad}


def check(module_id: str, dk) -> dict:
    m = DK.read(DK.vendored(module_id))
    rep: dict = {"module": module_id, "machine": m.machine, "params": [p.short for p in m.params]}
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = pathlib.Path(tmp)
        stream, base = stock_stream(dk)
        sp = spots(dk, base, m)
        rep["spots"] = {"base": hex(sp.base), "end": hex(sp.end)}
        u = unit(m, work, UNIT_SW, sp)
        _ref_src, ref_be, ref_offs = RS.resolve(reference_text(m, sp), REF_SW, work / "ref", checked=False)
        from dnfw.image import sharc_object
        ref_code = sharc_object.load_bytes(ref_be)
        memory = memory_with(dk, stream, base, [(REF_SW, ref_code), (UNIT_SW, u["code"]), (STUB_SW, stub(work))])
        rep["unit"] = {**decode(dk, memory, UNIT_SW, len(u["code"]), u["offs"], u["src"]), "bytes": len(u["code"])}
        print(f"  1. unit:    {'PASS' if rep['unit']['ok'] else 'FAIL'} {rep['unit']}", flush=True)
        rep["lamp"], rec = lamp(m, work)
        print(f"  3. lamp:    {'PASS' if rep['lamp']['ok'] else 'FAIL'} {rep['lamp']}", flush=True)
        rep["hwrules"] = hwrules(rec)
        print(f"  2. hwrules: {'PASS' if rep['hwrules']['ok'] else 'FAIL'} {rep['hwrules']}", flush=True)
        rep["run"] = run(m, dk, _ref_src, ref_offs, memory, sp)
        for c in rep["run"]["cases"]:
            print(f"  4. run:     {'PASS' if c['ok'] else 'FAIL'} {c}", flush=True)
        rep["run"]["sixteen"] = c16 = run16(m, dk, _ref_src, ref_offs, memory, sp)
        rep["run"]["ok"] = rep["run"]["ok"] and c16["ok"]
        print(f"  4. run:     {'PASS' if c16['ok'] else 'FAIL'} {c16}", flush=True)
        (work / "unit.asm").write_text(u["src"], encoding="utf-8")
        (OUT / f"{m.machine}_unit.asm").write_text(u["src"], encoding="utf-8")
    rep["ok"] = all(rep[s]["ok"] for s in ("unit", "hwrules", "lamp", "run"))
    (OUT / f"{m.machine}.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")
    return rep


def main(argv: list[str] | None = None) -> int:
    RS._scripts()                           # (scripts/ on the path: selas, the runner, the hardware rules)
    import sharc_waverider_render as m1
    argv = argv if argv is not None else sys.argv[1:]
    mods = argv or sorted(str(p.parent.relative_to(v / "modules"))
                          for v in DK.VENDORS for p in (v / "modules").glob("*/*/module.toml"))
    OUT.mkdir(parents=True, exist_ok=True)
    dk = m1.Digikit(pathlib.Path(os.environ["DNFW_DIGIKIT_SHARC"]))
    failed = []
    for mid in mods:
        print(f"{mid}:", flush=True)
        rep = check(mid, dk)
        print(f"{'PASS' if rep['ok'] else 'FAIL'} {mid}", flush=True)
        if not rep["ok"]:
            failed.append(mid)
    print(f"FAIL: {failed}" if failed else "PASS: every module", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
