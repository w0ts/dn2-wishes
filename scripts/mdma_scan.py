"""Does stock's DSP code name a memory-DMA channel? (2.0 store probe, docs/design/dsp-load/store-probe.md)

    DT2_SECTIONS=DIR python scripts/mdma_scan.py

Reads stock's DSP boot stream (DIR/section_7_BLOB.bin), every block it loads, and looks for the address of every DMA
channel's register block (dnfw.waverider.mdma.DMA_CHANNELS, the ADSP-2156x HRM's table 27-2) as a 32-bit literal,
in each byte order a SHARC word or 48-bit instruction can hold it: little-endian words (data), big-endian, and the
parcel order of a 48-bit instruction in memory (its low 32 bits as two 16-bit parcels, each little-endian). The SPORT
channels stock drives are the positive control: a scan that finds none of them proves nothing about MDMA.
Prints, per channel, the hits and where they are; exits 0.
"""
from __future__ import annotations

import os
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


def encodings(v: int) -> dict[str, bytes]:
    hi, lo = v >> 16, v & 0xFFFF
    return {"le": struct.pack("<I", v), "be": struct.pack(">I", v),
            "parcels": struct.pack("<H", hi) + struct.pack("<H", lo)}


def scan(regions: list[tuple[int, bytes]], base: int, span: int = 0x80) -> list[tuple[int, str, int]]:
    """each (load address of the hit's region + offset, encoding, value) of an address in base..base + span"""
    hits = []
    for at, data in regions:
        for v in range(base, base + span, 4):
            for name, pat in encodings(v).items():
                k = data.find(pat)
                while k >= 0:
                    hits.append((at + k, name, v))
                    k = data.find(pat, k + 1)
    return hits


def main() -> int:
    from dnfw.image import bootstream as BS
    from dnfw.waverider import mdma as SP
    data = pathlib.Path(os.environ["DT2_SECTIONS"], "section_7_BLOB.bin").read_bytes()
    regions = [(at, bytes(b)) for at, b in BS.load_regions(data)]
    print(f"stock DSP stream: {len(regions)} regions, {sum(len(b) for _a, b in regions):,} bytes")
    for ch, (base, owner) in sorted(SP.DMA_CHANNELS.items()):
        hits = scan(regions, base)
        where = ", ".join(f"{a:#x} {e} {v:#x}" for a, e, v in hits[:6])
        print(f"DMA{ch:<2} {owner:10} {base:#010x}: {len(hits)} hit(s){': ' + where if hits else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
