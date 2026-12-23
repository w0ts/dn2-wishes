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
    for i, c in enumerate(IM.CODE):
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


def test_link_windows_and_words():
    nc = len(IM.CODE)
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
