"""ANALOG2's knobs (2026-11-11, the User: spread next to the swarm count; osc 2's SEMI beside WAV2): drawn where
analog2.LAYOUT puts them, each on its own record (display only, so old tracks keep their values); every other machine as
before. 2026-12-20 (the User): its own filter gone, FLT2 CUT RES KTR with it: page 1's E..H empty, their records unused
("---", kept in their places so every other control keeps its record)."""

from __future__ import annotations

from dnfw.engines.analog2 import analog2 as A2
from dnfw.waverider import pages as P

M = next(m for m in P._mnm.CF_MACHINES if m.NAME == "ANALOG2")


def _drawn(pg: int) -> list[str]:
    names = P.mnm_pnames(M)
    return [names[j] for j in P.mnm_order(M)[8 * pg:8 * pg + 8]]


def test_pages():
    assert _drawn(0) == ["WAVE", "DTN", "MIX", "NOIS", "---", "---", "---", "---"]
    assert _drawn(1) == ["SWRM", "SDTN", "DRFT", "SYNC", "WAV2", "SEMI", "DRV", "WDTH"]
    assert _drawn(2)[:2] == ["GLID", "GLTY"]


def test_records_unchanged():
    """a control's record is the one it had before the layout (its place in mnm_pnames)"""
    names = P.mnm_pnames(M)
    rec = {sh: P.MNM_RECS[j][0] for j, sh in enumerate(names)}
    assert (rec["SDTN"], rec["SEMI"], rec["DRV"]) == (250, 246, 260)
    assert A2.PNAMES == ("WAVE", "DTN", "MIX", "NOIS", "---", "---", "DRV", "---")
    assert A2.PNAMES2 == ("SWRM", "SEMI", "SDTN", "SYNC", "WAV2", "DRFT", "---", "WDTH")
    assert rec["WDTH"] == 252                            # page 2's eighth: TYPE's, stock default 0 (WDTH off)


def test_permutation():
    for m in P._mnm.CF_MACHINES:
        order = P.mnm_order(m)
        assert sorted(order) == list(range(24))
        if not hasattr(m, "LAYOUT"):
            assert order == tuple(range(24))


def test_no_filter_controls():
    """2026-12-20: no FLT2 list, no CUT / RES / KTR: their records (253 FLT2, 256 CUT ...) are unused (drawn "-")"""
    assert ("ANALOG2", "FLT2") not in P.MNM_WIDGET and "FLT2" not in P.MNM_CHOICES["ANALOG2"]
    names = P.mnm_named(P._mnm.CF_ALL.index(M))
    assert all(sh not in {"FLT2", "CUT", "RES", "KTR"} for _long, sh in names.values())
    assert names[253][1] == "-" and names[256][1] == "-"


def test_the_c_table_has_a_row_for_every_place():
    """2026-11-12 (round 10's gate, modulation: MONOMACHINE's page drew WAV1 in all eight places): mnm_order is
    declared [MNM_N][MNM_J] over CF_ALL, MONOMACHINE's other engines included; a row left out is zeros, control 0
    at every place. Every row of the generated table is a permutation, the place's own order"""
    import re
    head = P.mnm_c_header()
    n = int(re.search(r"#define MNM_N (\d+)", head).group(1))
    body = re.search(r"mnm_order\[MNM_N\]\[MNM_J\] = \{(.*?)\};", head).group(1)
    rows = [[int(x) for x in r.split(",")] for r in re.findall(r"\{([0-9, ]+)\}", body)]
    assert n == len(P._mnm.CF_ALL) and len(rows) == n
    for k, (row, m) in enumerate(zip(rows, P._mnm.CF_ALL)):
        assert sorted(row) == list(range(24)), (k, m.NAME)
        assert tuple(row) == P.mnm_order(m), (k, m.NAME)
