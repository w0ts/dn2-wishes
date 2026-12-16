"""AMP ON/OFF for the drum machines (csrc/msel/ampsw.c, dnfw.waverider.ampsw, docs/design/ui/live-select.md "AMP ON/OFF"): the
drum table, the record field, the ColdFire -> DSP word, the DSP's two hooks as placed, the C's entries and the gate steps
that drive them (scripts/emu_amp_switch.py, scripts/sharc_ampsw_step.py)."""

from __future__ import annotations

import json
import pathlib
import re

from dnfw.waverider import ampsw as AS

ROOT = pathlib.Path(__file__).resolve().parents[1]
C = (ROOT / "csrc/msel/ampsw.c").read_text()


def test_the_drum_machines_by_name():
    from dnfw.mnm import machines as MM
    built = dict(zip((M.NAME for M in MM.MODULES), MM.TYPE_SLOTS))
    types = AS.drum_types()
    assert types[0] == AS.PERC_TYPE == 5
    assert set(types[1:]) == {built[n] for n in AS.DRUM_NAMES if n in built}
    pl = AS.plaits()
    assert pl is not None and pl[0] == built["PLAITS"]
    ty, slot, lo, dmin, dmax = pl
    assert AS.is_drum(ty, (lo + dmin) << 8) and AS.is_drum(ty, (lo + dmax) << 8 | 0xFF)
    assert not AS.is_drum(ty, (lo + dmin - 1) << 8)
    assert not any(AS.is_drum(t, 0) for t in (0, 1, 2, 3, 4, 6, built["TB303"], built["ANALOG2"]))


def test_the_field():
    wish = (ROOT / "csrc/wishes/wish.h").read_text()
    tags = {int(v, 16): n for n, v in re.findall(r"#define (WT_[A-Z0-9_]+) (0x[0-9a-fA-F]+)u", wish)}
    assert tags[AS.TAG] == "WT_AMP_SW" and AS.TAG & 0xC000 == 0     # neither must-understand nor tied to the machine
    assert sum(1 for t in tags if t == AS.TAG) == 1 and AS.ON == 1
    assert "wish_put(s, WT_AMP_SW, &v, on ? 1u : 0u)" in C           # OFF: the field removed (old sounds read OFF)
    assert "wish_get(s, WT_AMP_SW, &v, 1) == 1 && v == AS_ON" in C


def test_the_c_header():
    head = AS.c_header()
    pl = AS.plaits()
    assert f"#define AS_TYPES {', '.join(map(str, AS.drum_types()))}" in head
    assert f"#define AS_PLAITS {pl[0]}" in head and f"#define AS_MODL_SLOT {pl[1]}" in head
    assert f"#define AS_MODL_DRUM_MIN {pl[3]}" in head and f"#define AS_MODL_DRUM_MAX {pl[4]}" in head
    assert f"#define AS_VOL_PLACE {AS.VOL_PLACE}" in head


def test_the_word_for_the_dsp():
    from dnfw.sampler import machines as SM
    off = AS.pool_off()
    assert off == SM.LV_WANT_OFF + 4 and SM.TABLE_READY + 0x120 < off < SM.TABLE_READY + 512
    assert AS.MAGIC & 0xFFFF == 0 and AS.MAGIC >> 16
    cp = (ROOT / "src/dnfw/waverider/cpage.py").read_text()
    assert 'defines["AS_POOL_OFF"]' in cp and 'defines["AS_MAGIC"]' in cp
    link = (ROOT / "csrc/sampler/link.c").read_text()
    assert "off = AS_POOL_OFF / 4u;" in link and "asw_w = AS_MAGIC | m;" in link
    assert "smp_tables == 2" in link[link.index("extern u32 as_mask;"):link.index("asw_w = AS_MAGIC | m;")]


def test_the_c_entries():
    page = (ROOT / "csrc/waverider/page.c").read_text()
    assert "as_poll();" in page
    assert "as_draw(c);" in (ROOT / "csrc/scope/scope.c").read_text()
    rec = (ROOT / "csrc/sampler/rec.c").read_text()
    assert rec.index("if (as_pop(it))") < rec.index("if (ldp_pop(it))") < rec.index("if (mxp_pop(it))")
    for leftover in ("da_drum", "da_commit", "da_poll", "da_modl", "da_loaded", "da_keep", "da_back"):
        for f in ("csrc/sampler/rec.c", "csrc/sampler/fmt.c", "csrc/msel/msel.c", "csrc/waverider/page.c",
                  "csrc/wishes/table.c"):
            assert leftover not in (ROOT / f).read_text(), (leftover, f)
    assert not (ROOT / "csrc/msel/drumamp.c").exists()


def test_the_dsp_hooks():
    from dnfw.waverider import dsp
    asm = (ROOT / "csrc/waverider/sharc/ampsw.asm").read_text()
    strip = re.compile(r"(JUMP\s+)0x[0-9a-f]+(;\s*//\s*->)")
    assert strip.sub(r"\g<1>0x0\2", asm) == AS.asm_text()             # generated; only the targets resolved
    code = json.loads((ROOT / "src/dnfw/waverider/sharc_code.json").read_text())
    assert code["ampsw"]["load_sw"] == hex(AS.CODE_SW)
    lines = [ln.split("//")[0].strip() for ln in asm.splitlines()]
    body = [ln for ln in lines if ln and not ln.startswith(".") and not ln.endswith(":")]
    assert lines.index("wr_asw_b.:") < lines.index("wr_asw_a.:")       # B the object's start (ENTRY_B_SW)
    assert AS.ENTRY_B_SW == AS.CODE_SW and obj_b_target(code) == AS.CODE_SW
    assert f"JUMP {AS.SITE_B_RESUME:#x};" in body and AS.SITE_B_DISPLACED in body
    from dnfw.filter2 import design as F2
    if "f2" in code:                    # 2026-11-22: hook A goes on through FILTER 2's wr_f2, which replays them
        f2 = [ln.split("//")[0].strip() for ln in (ROOT / "csrc/waverider/sharc/f2.asm").read_text().splitlines()]
        assert f"JUMP {F2.F2_SW:#x};" in body and f"JUMP {AS.SITE_A_RESUME:#x};" not in body
        assert f"JUMP {AS.SITE_A_RESUME:#x};" in f2 and all(x in f2 for x in AS.SITE_A_DISPLACED)
    else:
        assert f"JUMP {AS.SITE_A_RESUME:#x};" in body and all(x in body for x in AS.SITE_A_DISPLACED)
    obj = dsp.objects()
    assert len(obj["ampsw_a_jump"]) == 6 and len(obj["ampsw_b_jump"]) == 6
    assert len(obj["ampsw"]) + dsp.L2_TAIL <= AS.CODE_SPAN
    pl = {x["what"].split(" at sw ")[1].split()[0]: x for x in dsp.placements() if "AMP ON/OFF's hook" in x["what"]}
    assert set(pl) == {hex(AS.SITE_A_SW), hex(AS.SITE_B_SW)}
    assert pl[hex(AS.SITE_A_SW)]["stock"] == dsp.AMPSW_A_STOCK.hex() and pl[hex(AS.SITE_B_SW)]["stock"] == dsp.AMPSW_B_STOCK.hex()
    assert any(w.startswith("AMP ON/OFF's words") for w, *_r in dsp.regions())
    assert AS.DUMMY + 128 == AS.END == dsp.TRACKAUX_DM                  # the scratch buffer: 32 floats, ours alone


def obj_b_target(code) -> int:
    """the JUMP at sw 0x1c9a3a's target, from its committed source line"""
    return int(code["ampsw_b_jump"]["source"].split()[1].rstrip(";"), 16)


def test_the_gate_steps():
    gate = (ROOT / "scripts/ship_gate.py").read_text()
    assert '("drumamp", "AMP ON/OFF on the drum machines: H on the AMP page, the field, the DSP\'s mask (ColdFire)")' in gate
    assert '("ampdsp", "AMP ON/OFF: OFF unity bit for bit, ON and every other slot stock\'s (SHARC runner)")' in gate
    assert '"scripts/emu_amp_switch.py"' in gate and '"scripts/sharc_ampsw_step.py"' in gate
    times = json.loads((ROOT / "scripts/gate_times.json").read_text())
    assert "drumamp" in times["steps"] and "ampdsp" in times["steps"]
    so = (ROOT / "scripts/sharc_stockout_step.py").read_text()
    assert "AMP ON/OFF" in so and "sharc_ampsw_step.py" in so


# -- hook A's pair loop under either reading of a shift by a register (2026-12-10, velpar) ------------------------------
# The User's DN2 (2026-12-10): DRUM KICK on a track whose voices are 8..15, each note on the next voice: the notes on
# even voices played through stock's AMP and VOL (velocity applied again, -2.3 dB at 127, ~-31 dB more at 30), the odd
# ones bypassed. Hook A reads two slots a word (the low half the even slot's) and shifted 1 by the even slot's type and
# track with the odd slot's half still above them; the SHARC runner reads a shift's magnitude from Ry's signed low byte
# (digikit compute_shift.py), so there both slots were bypassed. Whatever the hardware takes from Ry, the loop must
# give the same table: here it runs under both readings, the low byte and all 32 bits (saturating at 32).

def _shift(x: int, by: int, reading: str) -> int:
    n = by & 0xFF if reading == "low byte" else by & 0xFFFFFFFF
    n = n - (1 << 8) if reading == "low byte" and n & 0x80 else n - (1 << 32) if n & 0x80000000 else n
    if n >= 32 or n <= -32:
        return 0
    return (x << n) & 0xFFFFFFFF if n >= 0 else (x & 0xFFFFFFFF) >> -n


def _pair_loop(types: list[int], tracks: list[int], word: int, reading: str) -> list[int]:
    """wr_asw_pair. as generated (AS.asm_text), run over 16 slots: -> each slot's buffer-table entry (0: left, else
    DUMMY). Each form the loop holds, nothing more: a form it does not know fails the test"""
    text = AS.asm_text()
    lines = [ln.split("//")[0].strip() for ln in text.splitlines()]
    body = lines[lines.index("wr_asw_pair.:") + 1:]
    body = body[:next(k for k, ln in enumerate(body) if ln.startswith("R15 = R15 - 1"))]
    lo, hi = AS.type_masks()
    mem = {}
    for k in range(8):                                  # two slots a word, the even slot's in the low half
        mem[AS.FRAME_TYPES + 4 * k] = types[2 * k] | types[2 * k + 1] << 16
        mem[AS.ROUTE + 4 * k] = (tracks[2 * k] & 0xFFFF) | (tracks[2 * k + 1] & 0xFFFF) << 16
    TABLE = 0x10000
    for s in range(16):
        mem[TABLE + 4 * s] = 0
    R = {3: AS.DUMMY, 5: 1, 6: lo, 7: hi, 13: 0x20, 14: word & 0xFFFF}
    I = {4: AS.FRAME_TYPES, 0: AS.ROUTE, 1: TABLE}
    zero = False
    for _pair in range(8):
        for ln in body:
            m = re.fullmatch(r"R(\d+) = DM\(I(\d+), M6\);", ln)
            if m:
                R[int(m[1])] = mem[I[int(m[2])]]
                I[int(m[2])] += 4
                continue
            m = re.fullmatch(r"R(\d+) = DM\(0, I(\d+)\);", ln)
            if m:
                R[int(m[1])] = mem[I[int(m[2])]]
                continue
            m = re.fullmatch(r"DM\(I(\d+), M6\) = R(\d+);", ln)
            if m:
                mem[I[int(m[1])]] = R[int(m[2])]
                I[int(m[1])] += 4
                continue
            m = re.fullmatch(r"(IF NE )?R(\d+) = (.+);", ln)
            assert m, ln
            if m[1] and zero:
                continue
            ex = m[3]
            if mm := re.fullmatch(r"LSHIFT R(\d+) BY R(\d+)", ex):
                v = _shift(R[int(mm[1])], R[int(mm[2])], reading)
            elif mm := re.fullmatch(r"LSHIFT R(\d+) BY (-?\d+)", ex):
                v = _shift(R[int(mm[1])], int(mm[2]) & 0xFF, "low byte")
            elif mm := re.fullmatch(r"FEXT R(\d+) BY (\d+):(\d+)", ex):
                v = R[int(mm[1])] >> int(mm[2]) & ((1 << int(mm[3])) - 1)
            elif mm := re.fullmatch(r"R(\d+) (AND|OR|-) R(\d+)", ex):
                a, b = R[int(mm[1])], R[int(mm[3])]
                v = (a & b if mm[2] == "AND" else a | b if mm[2] == "OR" else a - b) & 0xFFFFFFFF
            elif mm := re.fullmatch(r"PASS R(\d+)", ex):
                v = R[int(mm[1])]
            else:
                raise AssertionError(f"a form the model does not know: {ln}")
            R[int(m[2])] = v
            zero = v == 0
    return [mem[TABLE + 4 * s] for s in range(16)]


def test_the_pair_loop_under_either_shift_reading():
    drum = max(AS.drum_types())                          # DRUM (56) in a build with it, else the highest drum type
    cases = [
        # the DN2's case: one drum track (4) on voices 8..15, stock machines on 0..7
        ([1] * 8 + [drum] * 8, [0, 1, 2, 3, 5, 6, 7, 8] + [4] * 8),
        # a drum next to a stock voice of the same track (MACHINE SEL with no note) and of another track, both orders
        ([drum, 1, 1, drum, drum, drum, 1, 1, drum, 3, 3, drum, AS.PERC_TYPE, drum, drum, 0],
         [4, 4, 4, 4, 4, 9, 9, 4, 4, 2, 2, 4, 4, 4, -1, 4]),
    ]
    for types, tracks in cases:
        word = AS.MAGIC | 1 << 4
        want = [AS.DUMMY if tracks[s] == 4 and types[s] in AS.slot_types() else 0 for s in range(16)]
        for reading in ("low byte", "32 bits"):
            assert _pair_loop(types, tracks, word, reading) == want, (reading, types, tracks)


# -- hook A's saved registers come back from where they were saved (2026-12-10, dspaudit) -------------------------------
# Hook A saved I0 and I1 at absolute 0x2e1b42 / 0x2e1b43 (word offsets 2 and 3 added to a byte address) and reloaded them
# with DM(2, I5) / DM(3, I5), which in L1's byte space are I5 + 8 and I5 + 12 (a normal word's offset is scaled by 4:
# SHARC+ PRM Table 6-2; stock's own DM(I6 - 24) is 96 bytes down). The two stores were not 4-aligned and wrote over R3's
# and R5's words; the reloads read words nothing had written. Every register hook A saves must come back from its own
# aligned word.

def _hook_a_slots() -> tuple[dict[str, int], dict[str, int]]:
    """{register: byte address} of hook A's saves and of its restores (absolute, or k through I5: I5 + 4 k)"""
    text = AS.asm_text()
    a = text[text.index("wr_asw_a.:"):text.index("JUMP", text.index("wr_asw_aout.:"))]
    i5 = int(re.search(r"I5 = (0x[0-9a-f]+);", a)[1], 16)

    def addr(where: str) -> int:
        m = re.fullmatch(r"(-?\d+), I5", where)
        return i5 + 4 * int(m[1]) if m else int(where, 16)
    slot = r"(0x2e1[0-9a-f]{3}|-?\d+, I5)"                          # hook A's own words (L1), absolute or through I5
    saves = {m[2]: addr(m[1]) for m in re.finditer(r"DM\(%s\) = (R\d+|I\d+);" % slot, a)}
    loads = {m[1]: addr(m[2]) for m in re.finditer(r"(R\d+|I\d+) = DM\(%s\);" % slot, a)}
    return saves, loads


def test_hook_a_restores_what_it_saved():
    saves, loads = _hook_a_slots()
    assert {"R3", "R5", "I0", "I1", "R0", "R4", "R6", "R7", "R13", "I4"} <= set(saves)
    for reg, at in saves.items():
        assert at % 4 == 0, (reg, hex(at))                              # a normal word: 4-aligned
        assert loads.get(reg) == at, (reg, hex(at), hex(loads.get(reg, 0)))
    assert len(set(saves.values())) == len(saves)                      # one word each
    assert all(AS.SV <= at < AS.SV_B or AS.SV_X <= at < AS.SV_X + 0x18 for at in saves.values())
