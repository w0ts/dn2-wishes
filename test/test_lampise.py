"""dnfw.lampise (docs/design/dsp-load/lampise.md): a digikit machine module read, its assembly rewritten into one unit
behind the shim, its knobs and its layout. The packer's own checks (selas, the record, the lamp through lamps.c's model)
are in test_lampise_pack.py, which needs the bench (selas, the ROMs)."""
from __future__ import annotations

import re

import pytest

from dnfw.lampise import asm as A
from dnfw.lampise import dkmodule as DK
from dnfw.lampise import pack as P
from dnfw.lampise import resolve as RS


@pytest.fixture(scope="module")
def pd() -> DK.Module:
    return DK.read(DK.vendored("fadedlimes/pd"))


def test_pd_is_read_whole(pd):
    assert (pd.id, pd.machine, pd.name, pd.short) == ("fadedlimes/pd", "pd", "Phase Dist", "PD")
    assert [(p.short, p.default) for p in pd.params] == [("PD", 0), ("CURVE", 0), ("DET", 40), ("FOLD", 0)]
    assert pd.desc == {"magic": DK.contract()["DK_MAGIC"], "contract": 1, "n_params": 4, "voices": 16,
                       "state_bytes": 36, "state_clear_bytes": 8, "max_call_depth": 2, "stack_bytes": 0}
    assert pd.helpers == ("_dv_exp2",)


def test_a_ten_word_descriptor_keeps_depth_and_stack():
    asm = "\n".join(f".VAR _x_desc{'' if k == 0 else k} = {v};" for k, v in
                    enumerate(["DK_MAGIC", "DK_MACHINE_V1", 3, 16, 64, 8, 6400, 400, 2, 0]))
    d = DK.descriptor(asm, "x")
    assert (d["n_params"], d["state_bytes"], d["max_call_depth"], d["stack_bytes"]) == (3, 64, 2, 0)


@pytest.mark.parametrize("call", ["dk_machine_param_set_kind(p, DK_P_ENUM);", "dk_machine_add_page(m, \"B\", \"B\");"])
def test_module_c_beyond_the_reader_is_refused(call):
    text = ('dk_machine *m = dk_machine_add(ctx, DK_MACHINE_ID_X, "X", "X");\n'
            'dk_page *p = dk_machine_add_page(m, "A", "A");\n' + call)
    with pytest.raises(DK.ModuleError):
        DK._builder(text)


def test_macros_expand_a_statement_a_line():
    src = ("#define K 5\n#define TWO(A, B) \\\n    A = B; \\\n    B = A\n"
           "    R0 = K;\n    TWO(R1, R2);\n")
    assert A.preprocess(src).split("\n") == ["    R0 = 5;", "    R1 = R2;     // TWO", "    R2 = R1;"]


def test_unknown_preprocessor_lines_are_refused():
    with pytest.raises(A.AsmError):
        A.preprocess("#ifdef X\n    R0 = 1;\n#endif\n")


def test_the_rewrites(pd):
    t = A.module_text(pd, "lp_pd_")
    code = re.sub(r"//.*", "", t)
    assert not re.search(r"^\s*#", t, re.M), "no preprocessor line reaches selas"
    assert not re.search(r"\b(JUMP|CALL)\s+[A-Za-z_]", code), "every branch to a label is PC-relative"
    assert "M13" not in code and code.count("JUMP (M14, I13);") == 2
    assert {"lp_pd_pd_render", "lp_pd_pd_note_on", "lp_pd_dv_exp2", "lp_pd_pd_last"} <= set(A.labels_defined(t))
    assert not [x for x in A.labels_defined(t) if not x.startswith("lp_pd_")]
    assert "LCNTR = 32, DO lp_pd_pd_last UNTIL LCE;" in t
    assert "DK_" not in code


LOOP = "    LCNTR = 32, DO end_x UNTIL LCE;\n"


def test_a_one_word_modify_folds_into_the_access_before_it():
    src = LOOP + "    F1 = DM(0, I3);\n    DM(0, I0) = F3;\nend_x:\n    MODIFY(I0, 4);   // next\n"
    assert A.modifies(src).split("\n")[2:] == ["end_x:",
                                               "    DM(I0, M6) = F3;     // (lampise: DM(0, I0) = F3;, MODIFY(I0, 4) folded in)"]
    assert A.modifies("    R2 = DM(0, I5);\n    MODIFY(I5, -4);").endswith("    R2 = DM(I5, M7);     "
                                                                     "// (lampise: R2 = DM(0, I5);, MODIFY(I5, -4) folded in)")


@pytest.mark.parametrize("src", [
    "    DM(0, I0) = F3;\n    MODIFY(I0, 8);",                      # not one word
    "    DM(0, I1) = F3;\n    MODIFY(I0, 4);",                      # another pointer
    "    F3 = F3 + F1;\n    MODIFY(I0, 4);",                        # no access before it
    "    DM(0, I0) = F3;\nhop:\n    MODIFY(I0, 4);\n    JUMP hop;",  # its label a branch target
    "    MODIFY(I0, M2);",
    "    I1 = MODIFY (I0, M6) (NW);",
])
def test_other_modifies_are_refused(src):
    with pytest.raises(A.AsmError):
        A.modifies(src)


def test_a_modify_folds_into_an_earlier_access_and_the_loop_end_moves_back():
    src = LOOP + "    DM(0, I0) = F2;\n    F1 = F2 * F3;\n    F15 = F15 - F1;\nend_x:\n    MODIFY(I0, 4);\n    R0 = 0;"
    assert A.modifies(src).split("\n")[1:] == [
        "    DM(I0, M6) = F2;     // (lampise: DM(0, I0) = F2;, MODIFY(I0, 4) folded in)",
        "    F1 = F2 * F3;", "end_x:", "    F15 = F15 - F1;", "    R0 = 0;"]


@pytest.mark.parametrize("between", ["    R1 = I0;", "    B0 = R1;", "    JUMP (PC, 4);", "lab_y:\n    R0 = 0;"])
def test_a_modify_does_not_fold_past_a_use_of_its_pointer_or_a_branch(between):
    with pytest.raises(A.AsmError):
        A.modifies(f"    DM(0, I0) = F2;\n{between}\n    MODIFY(I0, 4);")


def test_two_statements_on_a_line_become_two_lines():
    assert A._split_labels("    DM(1, I3) = R0;    R0 = 0;   // c\nx: R1 = 2;") == (
        "    DM(1, I3) = R0;\n    R0 = 0;     // c\nx:\n    R1 = 2;")
    assert A._split_labels("    F1 = F2 * F3, DM(I0, M6) = F4;") == "    F1 = F2 * F3, DM(I0, M6) = F4;"


def test_large_voices_stride_on_4k_and_shift_add():
    L = A.Layout(16512, 16512, 4)
    assert (L.stride, L.log2) == (20480, 12)
    assert L.voice(0x90000000)[:4] == ["      R12 = LSHIFT R9 BY 12;", "      R13 = LSHIFT R9 BY 14;", "      R12 = R12 + R13;",
                                       "      R11 = 0x90000000;              // area 0"]


def test_clears_unroll_small_and_loop_large():
    assert A._zero(2, "z") == ["      DM(I0, M6) = R1;"] * 2
    big = A._zero(4128, "z")
    assert big[:2] == ["      R10 = 1032;", "z:"] and big.count("      DM(I0, M6) = R1;") == 4


@pytest.mark.parametrize("mid, stem, data", [("fadedlimes/analog", "va", ()), ("fadedlimes/bd", "bd", ()),
                                              ("digikit/pluck", "pk", (("_pk_rng", 0x2545F491),))])
def test_the_other_modules_read_and_rewrite(mid, stem, data):
    m = DK.read(DK.vendored(mid))
    assert (m.sym, m.data, len(m.params)) == (stem, data, 4)
    t = P.text(m, 0x90000000, 0x91000000)
    code = re.sub(r"//.*", "", t)
    assert "MODIFY" not in code.upper() and not re.search(r"^\s*#", t, re.M)
    assert not re.search(r"\b(JUMP|CALL)\s+[A-Za-z_]", code)
    if data:
        assert "_pk_rng" not in code and "DM(0x91000000)" in code and "lp_pluck_data_ready:" in t


def test_pluck_keeps_its_line_in_its_state():
    m = DK.read(DK.vendored("digikit/pluck"))
    assert m.desc["state_bytes"] == m.desc["state_clear_bytes"] == 16512
    assert [a.size for a in P.areas(m)] == [20480, 8]


def test_pluck_clears_its_line_where_it_reads_it():
    """(2.1, lampise.lazy) no clear at the note, the hook once after _pk_run, S set after note_on, a fresh voice zeroes
    only the shim's words (the bench holds it bit for bit, the voice poisoned)"""
    m = DK.read(DK.vendored("digikit/pluck"))
    L = A.layout(m)
    assert L.lazy and (L.stride, L.word("lz"), L.shim_end) == (20480, 16576, 16580)
    t = P.text(m, 0x90000000, 0x91000000)
    assert "lp_pluck_clear:" not in t and t.count("lp_pluck_lz_done:") == 1
    run = t.index("lp_pluck_pk_run:")
    assert t.index("lampise lazy line clear", run) < t.index("I1 = R8;", run)
    after = t[t.index("lp_pluck_after_note_on:"):t.index("lp_pluck_block:")]
    assert "R13 = 4095;" in after and "R12 = 16576;" in after
    fresh = t[t.index("1: a new machine"):t.index("lp_pluck_not_fresh:")]
    assert "R13 = 16512;" in fresh and "R10 = 17;" in fresh       # 68 B: the shim's 17 words


def test_a_changed_pluck_source_is_refused(monkeypatch):
    from dnfw.lampise import lazy as LZ
    m = DK.read(DK.vendored("digikit/pluck"))
    monkeypatch.setitem(LZ.PLANS, "digikit/pluck", LZ.dataclasses.replace(LZ.PLANS["digikit/pluck"], sha256="0" * 64))
    with pytest.raises(LZ.LazyError):
        A.layout(m)


def test_a_fresh_voice_zeroes_what_the_note_path_does_not(pd):
    t = P.text(pd, 0x90000000)
    fresh = t[t.index("1: a new machine"):t.index("lp_pd_not_fresh:")]
    assert "R13 = 4;" in fresh and "R10 = 6;" in fresh             # bytes 4 .. 100: state kept, shim words, 4 a pass
    assert not A.layout(pd).lazy


def test_pd_has_no_modify_left(pd):
    t = A.module_text(pd, "lp_pd_")
    assert "MODIFY" not in re.sub(r"//.*", "", t).upper()
    assert re.search(r"lp_pd_pd_last:\n\s*DM\(I0, M6\) = F3;", t)


def test_a_module_literal_in_the_area_window_is_refused():
    A.window_literals("    R2 = 0x42283c1a;\n    R3 = 0;   // 0x91000000 in a comment is no literal\n")
    with pytest.raises(A.AsmError):
        A.window_literals("    R2 = 0x9180aa00;\n")


def test_layout_rounds_to_a_power_of_two():
    L = A.Layout(36, 8, 4)
    assert (L.shim_at, L.stride, L.log2) == (36, 128, 7)
    assert L.word("pitch") == 36 and L.word("par0") == 36 + 28 and L.word("blk") == 36 + 60
    assert L.word("blk") + 4 <= L.stride


def test_knobs_take_full_range_records(pd):
    ks = P.knobs(pd)
    assert [(k.label, k.default, k.record, k.frame_slot) for k in ks] == [
        ("PD", 0, 241, 30), ("CURV", 0, 253, 40), ("DET", 40, 254, 41), ("FOLD", 0, 255, 42)]


def test_the_unit_text_labels_and_resolves(pd):
    t = P.text(pd, 0x90000000)
    labs = RS.labels(t)
    assert labs["lp_pd_entry"] == 0, "the shim's entry is the code's first instruction"
    near = RS.NEAR.findall(t)
    assert near and all(n[3] in labs for n in near), "every branch names a label of the unit"
    assert len(RS.RET.findall(t)) == 2
    # a fake layout of 6-byte instructions: every literal set from it, then stable
    offs = [6 * k for k in range(len(RS.instruction_lines(t)))]
    once = RS.fix(t, 0x800000, offs)
    assert RS.fix(once, 0x800000, offs) == once
    assert "I13 = 0x" in once and "I13 = 0x0;" not in once
    assert len(RS.return_offsets(once, offs)) == 2


def test_the_app_table_is_current():
    from dnfw.lampise import table as T
    assert (T.HERE / "digikit.json").read_text(encoding="utf-8") == T.text(), "rerun python -m dnfw.lampise.table"
    doc = T.document("digikit", P.DIGIKIT_LAMP)
    assert [(x["name"], x["machine"], x["wide"]) for x in doc["machines"]] == [
        ("PD", 0, "0x80400a00"), ("ANALOG", 1, "0x80400a01"), ("BD", 2, "0x80400a02"), ("PLUCK", 3, "0x80400a03")]
    assert doc["final"] and {x["owner"] for x in doc["machines"]} == {0x2005}
    assert [k["record"] for k in doc["machines"][0]["pages"][0]] == [241, 253, 254, 255]
    assert (T.HERE / "terrain.json").read_text(encoding="utf-8") == T.text("terrain", P.TERRAIN_LAMP, P.TERRAIN_FIRST)
    ter = T.document("terrain", P.TERRAIN_LAMP, P.TERRAIN_FIRST)["machines"][0]
    assert (ter["name"], ter["owner"], ter["machine"], ter["wide"], len(ter["pages"])) == ("TERRN", 0x2006, 0, "0x80400c00", 5)
    assert ter["pages"][0][1]["values"][0] == "CLSC" and ter["pages"][3][0]["label"] == "STIM"


@pytest.fixture(scope="module")
def ter() -> DK.Module:
    return DK.read(DK.vendored("em/terreno"))


def test_terrain_is_read_from_its_entry(ter):
    assert (ter.machine, ter.name, ter.sym, len(ter.params), len(ter.data)) == ("terreno", "Terrain", "ter", 40, 802)
    assert ter.slots is True, "words on frame slots 25.. in order"
    assert [p.short for p in ter.params[:3]] == ["TUNE", "BANK", "TERR"]
    assert P.page_order(ter)[:8] == tuple(range(8)) and P.page_order(ter)[24:32] == tuple(range(32, 40))


def test_terrain_knobs_scale_lists_and_clamp_narrow_ranges(ter):
    ks = P.knobs(ter)
    assert [k.frame_slot for k in ks] == list(range(25, 65))
    fx = {k.label: k.fix for k in ks if k.fix}
    assert (fx["BANK"].kind, fx["BANK"].shift, fx["BANK"].hi) == ("scale", 12, 0x700)
    assert (fx["WAVX"].kind, fx["WAVX"].shift, fx["WAVX"].hi) == ("scale", 13, 0x300)
    assert (fx["TUNX"].kind, fx["TUNX"].lo, fx["TUNX"].hi) == ("clamp", 0x400, 0x7C00)
    assert sorted(k for k, f in fx.items() if f.kind == "clamp" and f.hi == 0x7F00) == ["BASE", "NDEC", "NHLD", "SDEP"]
    assert "TUNE" not in fx, "slot 25's own record range is TUNE's"
    assert ks[1].choices[(127 * 8) >> 7] == "CHEB" and ks[9].choices == ("SINE", "TRI", "SQR", "SAW")
    assert all(A.Fix.apply(f, w) <= f.hi for f in fx.values() for w in (0, 0x4000, 0x7F00, 0x7FFE))


def test_terrain_unit_text_rewrites(ter):
    t = P.text(ter, 0x90000000, 0x91000000, 0x92000000)
    code = re.sub(r"//.*", "", t)
    assert "MODIFY" not in code.upper()
    assert "lp_terreno_data_copy" in t, "802 data words: copied from the lamp's constants, not stored one by one"
    assert not re.search(r"^\s*R([01])\s*=\s*R\1\s*\+\s*R\d+\s*;", code, re.M), "no short add digikit reads as 2b"
    assert code.count("= DM(I0, M4);") + code.count("= DM(I1, M4);") >= 3


def test_short_adds_swap_or_shift():
    assert A.short_adds("    R0 = R0 + R5;  // x") == "    R0 = R5 + R0;  // x"
    assert A.short_adds("    R1 = R1 + R1;\n    R2 = PASS R2;").split("\n")[0].startswith("    R1 = LSHIFT R1 BY 1;")
    with pytest.raises(A.AsmError):
        A.short_adds("    R0 = R0 + R0;\n    IF EQ JUMP (PC, 4);")


def test_ashift_immediates_get_the_dsps_opcode():
    text = "    R1 = ASHIFT R1 BY -6;\n    R2 = ASHIFT R2 BY 3;"
    be = bytes.fromhex("023e0020fa11" "023e00200322")         # selas: shifter op 0x20; data8 in byte 4
    assert RS.fix_ashift_imm(be, [0, 6], text) == bytes.fromhex("023e7801fa11" "023e00010322")
    with pytest.raises(ValueError):
        RS.fix_ashift_imm(bytes.fromhex("0f8100000000"), [0], "    R1 = ASHIFT R1 BY -6;")


def test_a_far_modify_becomes_a_load_into_a_dead_register():
    src = "    I0 = I3;\n    MODIFY(I0, 280);\n    R0 = DM(I0, M6);"
    out = A.modifies(src).split("\n")
    assert out[0].strip().startswith("M4 = 70;") and out[1].strip() == "I0 = I3;"
    assert out[2].strip().startswith("R0 = DM(I0, M4);")
    with pytest.raises(A.AsmError):
        A.modifies("    I0 = I3;\n    MODIFY(I0, 280);\n    R0 = R0 + R1;\n    IF EQ JUMP (PC, 4);")


def test_walk_words_are_the_walks():
    try:
        from dnfw.rift import walk as W
    except FileNotFoundError as e:          # (the corpus rule, conftest.py: skip cleanly when an image is absent)
        pytest.skip(f"dnfw.rift.walk reads the Machinedrum ROM, absent here: {e.filename}")
    assert (A.WALK.T_WORD, A.WALK.RET_WORD, A.WALK.FRESH_WORD) == (W.T_WORD, W.RET_WORD, W.FRESH_WORD)


def _dn2lamps():
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location("dn2lamps", pathlib.Path(__file__).resolve().parents[1] / "tools/dn2lamps.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_pack_digikit_packs_the_four_modules_in_the_apps_order(monkeypatch, tmp_path):
    """tools/dn2lamps.py pack-digikit: the lamp "digikit" (DIGIKIT) of pack.DIGIKIT_LAMP's modules in that order, under the
    lamp's registry number 0x2005 from machine 0 (lamps/digikit.json's numbers); its notice beside it names each module's author
    (module.toml) and digikit's commit (VENDOR.json). lamp_file itself needs selas: replaced here by a lamp file with one
    placeholder entry and no description (the info's star16 reads the file's descriptions); its record and lamp are
    checked by scripts/lampise_check.py on the bench"""
    import json
    import pathlib
    m = _dn2lamps()
    seen = {}
    empty = m.L.pack(m.L.Lamp(id="digikit", name="DIGIKIT", base_key=0x89E6BE3E,
                              entries=(m.L.Entry(m.L.KIND_UNIT, 0, bytes(4)),)))

    def fake(mods, work, lamp_id, name, owner, first):
        seen.update(ids=[x.id for x in mods], lamp=(lamp_id, name, owner, first), work=pathlib.Path(work).is_dir())
        return empty, {}
    monkeypatch.setattr(P, "lamp_file", fake)
    monkeypatch.setattr(m.L, "base_key", lambda: 0x89E6BE3E)   # (the build's tables: the MD ROM; the bench's pack prints it)
    out = tmp_path / "digikit.lamp"
    assert m.main(["pack-digikit", "-o", str(out)]) == 0
    assert seen == {"ids": list(P.DIGIKIT_LAMP), "lamp": ("digikit", "DIGIKIT", 0x2005, 0), "work": True}
    assert out.read_bytes() == empty
    app = json.loads((pathlib.Path(P.__file__).parent / "lamps" / "digikit.json").read_text(encoding="utf-8"))
    assert [(x["module"], x["owner"], x["machine"]) for x in app["machines"]] == \
        [(mid, 0x2005, k) for k, mid in enumerate(P.DIGIKIT_LAMP)]
    info = json.loads((tmp_path / "digikit.lamp.info.json").read_text(encoding="utf-8"))
    assert (info["id"], info["name"], info["license"]) == ("digikit", "DIGIKIT", "AGPL-3.0-or-later")
    vendor = json.loads((DK.VENDOR / "VENDOR.json").read_text(encoding="utf-8"))
    assert vendor["commit"] in info["notes"] and vendor["url"] in info["notes"] and "AGPL-3.0" in vendor["licence"]
    import tomllib
    for mid in P.DIGIKIT_LAMP:
        author = tomllib.loads((DK.vendored(mid) / "module.toml").read_text(encoding="utf-8"))["module"]["author"]
        name = P.names(DK.read(DK.vendored(mid)))[0]
        assert re.search(rf"{name}\b[^:]*?by {author}\b", info["notes"]), (mid, name, author)


def test_pack_digikit_refuses_a_lamp_over_file_max(monkeypatch):
    m = _dn2lamps()
    monkeypatch.setattr(P, "lamp_file", lambda *a: (bytes(m.L.FILE_MAX + 1), {}))
    with pytest.raises(SystemExit):
        m.pack_digikit()
