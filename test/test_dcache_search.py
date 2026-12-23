"""scripts/dcache_search.py: the linker's placement, the window and span rules, and the cache model's counting."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import dcache_search as D

# the merge of 2026-12-23 (lamp ABI 1.0 + combo + main), from its link
TEXT_END, RO_LEN, DA_LEN = 0x46ABA1B6, 0x46ACBD8F - 0x46ABA2C0, 0x46AF04A8 - 0x46ACC470
LIMIT = 0x46A40000 + 0xB0000
G = D.Geometry(TEXT_END, RO_LEN, DA_LEN, LIMIT)


def test_place_is_the_linkers():
    assert D.place(0x46ABA1B6, 0x2C0) == 0x46ABA2C0
    assert D.place(0x46ACBD8F, 0x470) == 0x46ACC470            # past the offset: the next window
    assert D.place(0x46ACBD8F, 0x5A0) == 0x46ACBDA0
    assert D.place(0x46ABA1B6, 0) == 0x46ABA800                 # 0: the window's start, ALIGN(2048)


def test_the_old_offsets_skip_a_window_and_overflow():
    rs, ds, ok = D.layout(G, 0x2C0, 0x470)
    assert (rs, ds) == (0x46ABA2C0, 0x46ACC470) and ds + DA_LEN == 0x46AF04A8 and not ok


def test_in_window_layouts_and_the_span():
    assert D.layout(G, 0x2C0, 0x5A0)[2]
    assert D.layout(G, 0x2C0, 0x7C0)[2]
    assert not D.layout(G, 0x2C0, 0x7D0)[2]                       # in its window, but past the span
    assert not D.layout(G, 0x100, 0x7C0)[2]                       # .rodata before .text's end: the next window


def test_fills_count_misses_after_the_warm_frames(tmp_path):
    p = tmp_path / "t.ddr"
    recs = [(0x46000000 + 16 * i, 0, f) for f in (0, 10, 11) for i in range(5)]   # 5 lines in 5 sets
    p.write_bytes(b'["fn"]\n' + b"".join(struct.pack("<IHH", *r) for r in recs))
    acc = D.load(str(p))
    assert D.fills(acc, []) == 0                                   # all filled in frame 0, hits after
    same_set = [(0x46000000 + 0x800 * i, f) for f in (10, 11) for i in range(5)]   # 5 lines, one set, 4 ways
    assert D.fills(same_set, []) * (D.LAST - D.FIRST) == 10        # LRU: each access evicts the next one wanted
    moved = D.fills(same_set, [(0x46000000, 0x46000001, 16)])      # the first line moved to the next set
    assert moved * (D.LAST - D.FIRST) == 5
