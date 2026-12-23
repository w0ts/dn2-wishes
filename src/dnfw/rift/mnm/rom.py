"""Shim (ours, not vendored): DN2-Rift's `dnfw.mnm.rom` as CHORUS's program uses it: the 128 words its LP coefficients
are made of (dnfw.mfx2.chorus.lpk_table). A lamp is packed without the Monomachine's ROM, so `words` finds, for each of the
coefficients CHORUS's own ddr.json carries, a 24-bit word that gives that coefficient again, bit for bit (checked): the
vendored sources run unchanged, and nothing of the ROM is stored here."""
from __future__ import annotations

import functools
import json
import pathlib
import struct

LPK = (0x144AC7, 128)
_DDR = pathlib.Path(__file__).resolve().parent.parent / "chorus" / "ddr.json"
_KREC_WORDS = 64                           # ddr.json: CHORUS's sixteen knob records first (chorus.program TAB)


@functools.lru_cache(maxsize=None)
def _lpk() -> tuple[int, ...]:
    from ..mfx2 import chorus as CH
    ws = [int(x, 16) for x in json.loads(_DDR.read_text(encoding="utf-8"))["words"][_KREC_WORDS:]]
    want = [struct.unpack("<f", struct.pack("<I", w))[0] for w in ws]
    r = 48000.0 / CH.MNM_RATE
    out = []
    for c in want:
        at = round((1.0 - (1.0 - c) ** r) * 2 ** 23)
        near = [at + d for k in range(64) for d in (k, -k)]
        hit = next((w for w in near if 0 <= w < 1 << 24 and CH.lpk_table(48000.0, [w]) == [c]), None)
        if hit is None:
            raise ValueError(f"no 24-bit word gives CHORUS's LP coefficient {c!r}")
        out.append(hit)
    return tuple(out)


def words(addr: int, n: int) -> list[int]:
    if (addr, n) != LPK:
        raise ValueError(f"only CHORUS's LP table is known here, not {n} words at {addr:#x}")
    return list(_lpk())
