"""ERASE ALL MOD DATA's spans (dnfw.multitone.mtfw.erase_all, compiled into csrc/sampler/eraseall.c): every registered
+Drive range of every line but stock's, less Multitone's root, stamps and slots and Wishes' move record."""

from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from dnfw.multitone import mtfw, registry as R      # noqa: E402

DEVICES = R.DEVICE_SIZES


def resolve(span, dev):
    def at(base, off):
        return (R.ceiling(dev) if base == 1 else dev if base == 2 else 0) + off
    return at(span[0], span[1]), at(span[2], span[3])


def test_spans_today():
    """... and, since Multitone 1.2.0's registry (2026-12-18), RIFT's, Overtone's and DigiRust's at the device's end"""
    assert mtfw.erase_all() == [(0, 0x5D8000, 0, 0x5FFC00), (0, 0x5FFC01, 0, 0x700000), (0, 0x700000, 1, 0),
                                (2, -0x800, 2, 0), (2, -0x1800, 2, -0x1000), (2, -0x1000, 2, -0x800)]


def test_every_registered_sector_but_the_kept_ones():
    reg = mtfw.registry()
    keep = {name: [r.at(0) for r in reg.format(name).drive] for name in mtfw.ERASE_KEEP}
    for dev in DEVICES:
        spans = [resolve(s, dev) for s in mtfw.erase_all(reg)]
        for f in reg.firmwares:
            for r in f.drive:
                lo, hi = r.at(dev)
                for probe in (lo, hi, (lo + hi) // 2):
                    inside = any(a <= probe < b for a, b in spans)
                    kept = f.number == 0 or 0x4D8000 <= probe <= 0x5D7FFF \
                        or any(a <= probe <= b for a, b in keep["DN2V"])
                    assert inside != kept, (f.id, hex(probe), dev)


def test_never_stock_nor_multitone_root_or_slots():
    for dev in DEVICES:
        for a, b in (resolve(s, dev) for s in mtfw.erase_all()):
            assert a >= 0x5D8000 and a < b
            assert b <= R.ceiling(dev) or (a >= dev - R.TOP_RESERVE and b <= dev)     # or a registered range at the top


def test_initializer_words():
    words = [int(w) for w in mtfw.erase_all_initializer().strip("{}").split(",")]
    assert len(words) == 4 * len(mtfw.erase_all()) and all(0 <= w < 1 << 32 for w in words)
