"""The lamp ABI 1.0's imports (dnfw.waverider.imports, docs/design/dsp-load/plugins.md 12.2)."""
from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from dnfw.waverider import imports as IM  # noqa: E402


def test_every_unit_is_explained_by_the_imports():
    """every generated unit's references out of its span are imports (unit_refs refuses any other)"""
    table = IM.base_table()
    for span in IM.unit_spans():
        IM.unit_refs(span, table)


def test_code_imports_resolve_to_one_label_each():
    table = IM.base_table()
    assert len(table) == len(IM.NAMES)
    for c in IM.CODE:
        i = IM.index(c.name)
        assert table[i] == IM.code_address(c)
        assert 0 < table[i] < 1 << 24, c.name


def test_the_services_keep_the_abi_order():
    """the 8 DSP services are the first code imports, in lamp_abi.json's dsp_services order"""
    from dnfw.inserts import design as D
    assert [c.name for c in IM.CODE[:len(D.ABI_DSP)]] == [f"wr_in_abi_{s}" for s in D.ABI_DSP]


@pytest.mark.parametrize("name", sorted(IM.ANCHOR_SRC))
def test_anchors_follow_the_base(name):
    """each block's anchor is the base module's constant (skipped where the module needs a ROM this machine lacks)"""
    mod, attr = IM.ANCHOR_SRC[name].split(":")
    try:
        m = importlib.import_module(mod)
    except Exception as e:                                   # (dnfw.rift.walk and plaits need the Machinedrum ROM)
        pytest.skip(f"{mod}: {e}")
    b = IM.BLOCKS[[x.name for x in IM.BLOCKS].index(name)]
    assert getattr(m, attr) == b.anchor


def test_blocks_do_not_overlap():
    spans = sorted((b.anchor, b.anchor + b.extent, b.name) for b in IM.BLOCKS)
    for (lo0, hi0, n0), (lo1, _hi1, n1) in zip(spans, spans[1:]):
        assert lo1 >= hi0, (n0, n1)
    assert all(b.extent <= IM.DATA_SPAN for b in IM.BLOCKS)


def test_the_exp2_block_is_the_table():
    """1.1's PERC exp2 block (SOPHIE's written-out exp2) spans exactly the table's L1 copy"""
    from dnfw.waverider import dsp
    b = IM.BLOCKS[[x.name for x in IM.BLOCKS].index(IM.PERC_EXP2)]
    assert (b.anchor, b.extent) == (dsp.PERC_EXP2_DM, len(dsp._perc_exp2()))


def test_a_released_lamps_numbers_keep_their_meaning():
    """every import of every 1.x entry keeps its index and its kind: a lamp of an earlier release names it by number alone"""
    entries = [e for e in json.loads((IM.SHARC.parents[2] / "src/dnfw/waverider/lamp_abi.json").read_text())["versions"] if "imports" in e]
    assert len(entries[0]["imports"]) == len(IM.CODE_10) + len(IM.BLOCKS_10) == 59
    for e in entries:
        for i, x in enumerate(e["imports"][:len(IM.NAMES)]):
            assert (IM.NAMES[i], "block" if IM.is_block(i) else "code") == (x["name"], x["kind"]), (e["version"], i)
    assert [x > 0 for x in IM.extents()] == [IM.is_block(i) for i in range(len(IM.NAMES))]


def test_link_windows_and_words():
    nc = len(IM.CODE_10)
    assert IM.link(0) == IM.CODE_LINK and IM.link(nc - 1) < 1 << 24
    assert IM.link(nc, 8) == IM.DATA_LINK + (nc << IM.DATA_SHIFT) + 8
    w = IM.word(nc + 2, 0x1234)
    assert w & IM.IMP_DATA and (w >> IM.IDX_SHIFT) & IM.IDX_MAX == nc + 2 and w & IM.OFF_MASK == 0x1234
    assert not IM.word(3, 6) & IM.IMP_DATA


def test_no_unit_reads_a_base_address_from_the_pool():
    """dnfw.perc.cpool leaves a unit's loads of a block's address immediate (unit_refs refuses a pooled one)"""
    pool = json.loads((IM.SHARC / "perc_pool.json").read_text())["words"]
    table = IM.anchor_table()
    for span in IM.unit_spans():
        text = (IM.SHARC / f"{span}.asm").read_text()
        for ln in text.splitlines():
            m = IM._POOL_NOTE.search(ln)
            if m and "I6)" in ln.split("//")[0]:
                assert IM.classify(int(m.group(1), 16), False, table) is None, (span, ln)
    assert len(pool) == 112


def test_refused_references(tmp_path):
    """a unit that JUMPs to a base address no import has, or loads an unlisted address, is refused"""
    span = "u_trxsd"
    spec = json.loads((IM.SHARC / f"{span}.json").read_text())
    text = (IM.SHARC / f"{span}.asm").read_text()
    table = IM.base_table()
    refs = IM.unit_refs(span, table)
    assert refs, "TRX-SD refers to PERC's step ends"
    bad = list(table)
    bad[refs[0].index] += 6                                   # the import moved: the literal is no import's now
    with pytest.raises(IM.ImportError_):
        IM.unit_refs(span, bad)
    (tmp_path / f"{span}.json").write_text(json.dumps(spec))
    (tmp_path / f"{span}.asm").write_text(text.replace("JUMP 0x", "JUMP 0x", 1))
    assert IM.unit_refs(span, table, tmp_path) == refs


def test_cpool_pins_keep_their_offsets():
    from dnfw.perc import cpool as CP
    texts = {"a": ["      R0 = 0x12345;"] * 3 + ["      R1 = 0x23456;"] * 2 + ["      R2 = 0x34567;"]}
    free = CP.choose(texts, {})
    assert free[:3] == [0x12345, 0x23456, 0x34567]
    assert CP.choose(texts, {-55: 0x12345, -56: 0x23456})[:3] == [0x23456, 0x12345, 0x34567]
    assert CP.choose(texts, {k - 56: v for k, v in enumerate(free[:2])}) == free


def test_the_import_scope_sees_l1_blocks_2_3_and_the_pool():
    """(engines-lamp.md 3) the left-out import check sees L1 blocks 2 and 3 and the sample pool, which address_like (the PERC
    packer's rule) leaves out; a unit's own area link values are never a base address"""
    from dnfw.sampler import machines as SM
    from dnfw.waverider import reloc
    for v in (0x300000, 0x31B000, 0x39FFFC, SM.POOL_DDR, SM.POOL_DDR + SM.TABLE_READY, SM.POOL_DDR + SM.POOL_BYTES - 4):
        assert IM.import_scope(v) and not IM.address_like(v), hex(v)
    for v in (0x320000, 0x333333, 0x37FFFC, reloc.AREA_LINK0, reloc.AREA_LINK0 + (reloc.AREA_MAX << 24) - 4,
              SM.POOL_DDR + SM.POOL_BYTES, IM.DATA_LINK):
        assert not IM.import_scope(v), hex(v)
    assert IM.POOL_SPAN == (SM.POOL_DDR, SM.POOL_DDR + SM.POOL_BYTES)
    assert all(IM.import_scope(v) for v in (0x2DEF00, 0x20000100, 0x80001000, 0xB80000))


def test_the_pool_control_block_holds_what_units_read():
    """(1.1) poolctl spans TABLE_READY to the pool's end of control words: TAPE's page, the slices, the preview table, the
    inserts' area 2 inside it; the pool's TABLE_AREA (u_mde's constant-pool word) outside it"""
    from dnfw.inserts import design as D
    from dnfw.sampler import machines as SM
    b = IM.BLOCKS[[x.name for x in IM.BLOCKS].index(IM.POOL_CTL)]
    assert (b.anchor, b.anchor + b.extent) == (SM.POOL_DDR + SM.TABLE_READY, SM.POOL_DDR + SM.REC_END)
    for v in (D.TP_PG_DDR, SM.POOL_DDR + SM.SLICE_AREA, SM.POOL_DDR + SM.PV_TABLE, D.GEN2):
        assert b.anchor <= v < b.anchor + b.extent, hex(v)
    assert not b.anchor <= SM.POOL_DDR + SM.TABLE_AREA < b.anchor + b.extent


def test_the_voice_chain_l1_block_is_its_words():
    from dnfw.voicechain import live
    b = IM.BLOCKS[[x.name for x in IM.BLOCKS].index(IM.VC_L1)]
    assert (b.anchor, b.anchor + b.extent) == (live.WORK, live.L1_END) and b.anchor <= live.MASK < live.L1_END


def test_the_pinned_addresses_are_where_the_base_keeps_them():
    """(1.1) a pinned base address (no import) is still this base's: u_mde's TABLE_AREA in the pool"""
    from dnfw.sampler import machines as SM
    from dnfw.waverider import dsp, lou
    assert IM.PINNED["u_mde"] == {SM.POOL_DDR + SM.TABLE_AREA}
    assert IM.PINNED["u_mdr"] == {dsp.MD_DELAY_L1} and lou.L1_POOL[1][0] == dsp.MD_DELAY_L1
    assert all(IM.import_scope(v) and IM.classify(v, False, IM.anchor_table()) is None for vs in IM.PINNED.values() for v in vs)
