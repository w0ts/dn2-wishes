"""Seven new LFO waveforms, and three wavetables the user can swap for their own.

After RAND: STEP, PULS, NOIS, TRAP, WTB1, WTB2, WTB3 -- each with a glyph drawn
from the waveform itself and SPH renamed for what it does (STPS, WDTH, TYPE,
SLOP, POS). **Passed on the instrument on 2026-09-17** as `lfo-waves` (and with
TRAP's linear edge as `lfo-waves2`); `docs/plans/ideas-backlog.md` §8 and §14 carry the
whole history.

## What the user chooses

Each of the three wavetables: ours (basic shapes, harmonic sweep, vowels), or a
file of their own -- a WAV wavetable or a JSON table (`dnfw.wavetable`), reduced
to 7 frames of 32 points. SPH (`POS`) sweeps through the table at run time.

## How it applies

The code is assembled ahead of time (`scripts/gen_lfo_waves_code.py` ->
`lfowaves_code.json`), so the browser applies exactly these bytes:

1. every in-image edit is checked against the stock bytes it expects, then
   written -- hooks, repoints, clamps, vtable slots, and the 46-byte boot copy
   stub in a cave;
2. the appended blob is filled: the stock entries of each relocated table are
   copied from this image, and each wavetable's 224 bytes are ours or the user's;
3. the blob goes into the platform's appended area (`dnfw.mods.platform`) as a
   `CODE` chunk loaded at `0x46780000`, where it was assembled to run.

The build this was packaged from installed its own start-up hook and a 46-byte
stub at `0x402cfa6c` that copied the blob to `0x46780000` and did nothing else
(`scripts/build_lfo_waves.py`, `boot_source`). The platform loader makes the
same copy, so those edits are left out (`STUB`) and the cave stays free; the
rest of the edits, and the blob, are the passed build's.

The `getShortName` hook (SPH's label) displaces the accessor's first two
instructions, `move.l 8(%sp),%d0 ; cmpi.l #321,%d0`, and replays them unchanged
before jumping back. It records them (`platform.displace`), so a mod that
widens that bound -- lfo4, to 331 -- edits the replayed copy.
"""

from __future__ import annotations

import json
import pathlib

from . import RAM, Extent, ModError, Result, platform

ID = "lfowaves"
NAME = "New LFO waveforms"
SUMMARY = "STEP, PULS, NOIS, TRAP and three swappable wavetables as LFO waveforms, with glyphs."
DEVICE = 0x15                      # Digitone II
SECTION = 3                        # MAIN OS
BASE = 0x40000400
SPEC = json.loads((pathlib.Path(__file__).with_name("lfowaves_code.json")).read_text())
TABLE_BYTES = 7 * 32
RUNTIME_VA = SPEC["runtime_va"]
# The packaged build's own copy stub, replaced by the platform loader.
STUB = (0x402CFA6C, 46)
NOISE_RAM, NOISE_BYTES = 0x46740000, 1024 * 8     # NOIS per-LFO state
TILE_RAM, TILE_BYTES = 0x46750000, 7 * 112         # a rendered glyph tile per new wave
# Bytes in the blob that only look like RAM above BSS (`dnfw.mods.ramcheck`):
# 0x467805f4 is `not.l %d0 ; subi.l #0x40000000,%d0` (46 80 04 80 40 00 ...).
NOT_RAM = (0x467805F4,)


def _own(e: dict) -> bool:
    lo, hi = e["va"] - BASE, e["va"] - BASE + len(e["new"]) // 2
    stub_lo = STUB[0] - BASE
    return not (any(x.start < hi and lo < x.end for x in platform.extents())
                or (stub_lo < hi and lo < stub_lo + STUB[1]))


EDITS = [e for e in SPEC["edits"] if _own(e)]

# getShortName's first two instructions, replayed by the hook and then a jump back.
SHORT_NAME, SHORT_NAME_DISPLACED = 0x400372DA, 10

# (Wishes 2.2.0) WAVE's maximum in the three LFO WAVE records (79, 89, 99: the byte of +0x0c's word), which this mod
# raises from 6 to 13. A build that already carries Wishes' Deja vu waves (waverider, applied before this mod: WAVE
# 14..23, run by its lfo_fast; csrc/dwmods/dejavu.c) has repointed the three records' formatter (+0x34) from stock's
# 0x400e3610 to its own, which names 14..23 and hands the rest on to this mod's; on such an image the maximum is 23.
# The same bytes as always (nothing else changes, the extents are the same); on any other image 13 as before.
WAVE_MAX_SITES = (0x401F9636, 0x401F988E, 0x401F9AE6)
WAVE_FMT_SITES, WAVE_FMT_STOCK = (0x401F965C, 0x401F98B4, 0x401F9B0C), bytes.fromhex("400e3610")
WAVE_MAX, WAVE_MAX_DEJAVU = 13, 23


def _wave_max(content: bytes) -> int:
    """13, or 23 when the WAVE records' formatters all point past stock's to one routine (Wishes' Deja vu)"""
    fmts = {bytes(content[va - BASE:va - BASE + 4]) for va in WAVE_FMT_SITES}
    return WAVE_MAX_DEJAVU if len(fmts) == 1 and WAVE_FMT_STOCK not in fmts else WAVE_MAX


def edits_as_built(content: bytes) -> list[dict]:
    """EDITS as this mod wrote them on CONTENT (section 3 of a build): WAVE's maximum 13, or 23 on an image with the
    Deja vu waves (the max bytes are the only edit that depends on the image). For the harnesses that check the
    build's bytes or put them back to stock's"""
    top = _wave_max(content)
    return [dict(e, new=f"{top:02x}") if e["va"] in WAVE_MAX_SITES and len(e["new"]) == 2 else e for e in EDITS]


def _displaced_copy(blob: bytes) -> int:
    """Where in RAM the hook replays the displaced instructions."""
    stock = bytes.fromhex(next(e["stock"] for e in SPEC["edits"] if e["va"] == SHORT_NAME))
    replay = stock[:SHORT_NAME_DISPLACED] + bytes.fromhex("4ef9") + (SHORT_NAME + SHORT_NAME_DISPLACED).to_bytes(4, "big")
    found = blob.find(replay)
    if found < 0 or blob.find(replay, found + 1) >= 0:
        raise ModError("lfowaves_code.json is damaged: getShortName's replay is not found once")
    return RUNTIME_VA + found


def extents(firmware, blob_length: int | None = None) -> list[Extent]:
    out = [Extent(SECTION, e["va"] - BASE, len(e["new"]) // 2, "LFO waves edit",
                  displaced=e["va"] == SHORT_NAME) for e in EDITS]
    length = len(SPEC["blob"]) // 2 if blob_length is None else blob_length
    return out + platform.extents(16 + length)


def ram(blob_length: int | None = None) -> list[Extent]:
    length = len(SPEC["blob"]) // 2 if blob_length is None else blob_length
    # owner: waverider declares the runtime too (its pages read the names and tables); one owner, no conflict
    return [Extent(RAM, RUNTIME_VA, length, "the waves' code, names, tables and wavetables", owner=ID),
            Extent(RAM, NOISE_RAM, NOISE_BYTES, "NOIS per-LFO state", owner=ID),
            Extent(RAM, TILE_RAM, TILE_BYTES, "the rendered glyph tiles", owner=ID)]


def default_tables() -> list[bytes]:
    blob = bytes.fromhex(SPEC["blob"])
    return [blob[t["offset"]:t["offset"] + TABLE_BYTES] for t in SPEC["tables"]]


def apply(firmware, tables: list[bytes | None] | None = None) -> Result:
    """`tables`: three entries, each 224 bytes (7 x 32 signed) or None for ours."""
    tables = list(tables or [None, None, None])
    if len(tables) != 3:
        raise ModError("give three tables (None keeps ours)")
    section = firmware.container.find(SECTION)
    if section is None:
        raise ModError("image has no MAIN OS section")
    base, others = platform.split(section.unpack())
    content = bytearray(base)
    for e in EDITS:
        at = e["va"] - BASE
        have = bytes(content[at:at + len(e["stock"]) // 2]).hex()
        if have != e["stock"]:
            hint = ("; lfo4 widens this bound: apply lfowaves first, then lfo4"
                    if e["va"] == SHORT_NAME else "; this mod is for unmodified Digitone II 1.12")
            raise ModError(f"0x{e['va']:08x} is not stock ({have[:24]}...){hint}")

    blob = bytearray.fromhex(SPEC["blob"])
    for f in SPEC["fills"]:
        src = f["from_va"] - BASE
        blob[f["offset"]:f["offset"] + 4 * f["count"]] = content[src:src + 4 * f["count"]]
    custom = []
    for t, table in zip(SPEC["tables"], tables):
        if table is None:
            continue
        if len(table) != TABLE_BYTES:
            raise ModError(f"{t['name']}: a table is {TABLE_BYTES} bytes, got {len(table)}")
        blob[t["offset"]:t["offset"] + TABLE_BYTES] = table
        custom.append(t["name"])

    top = _wave_max(content)
    for e in EDITS:
        at = e["va"] - BASE
        new = bytes.fromhex(e["new"])
        content[at:at + len(new)] = new
    for va in WAVE_MAX_SITES:
        if content[va - BASE] != WAVE_MAX:
            raise ModError(f"lfowaves_code.json is damaged: WAVE's maximum at 0x{va:08x} is not {WAVE_MAX}")
        content[va - BASE] = top
    chunk = platform.area.CodeChunk(RUNTIME_VA, bytes(blob)).pack()
    content = platform.join(bytes(content), others + [
        (platform.area.CODE, chunk),
        platform.displace(SHORT_NAME, SHORT_NAME_DISPLACED, _displaced_copy(bytes(blob)))])

    notes = [f"waves after RAND: {' '.join(SPEC['waves'])}" + (" (WAVE up to 23: the build's Deja vu waves)"
                                                              if top == WAVE_MAX_DEJAVU else ""),
             "wavetables: " + ", ".join(f"{t['name']} {'custom' if t['name'] in custom else 'ours'}"
                                        for t in SPEC["tables"]),
             f"a {len(blob):,} B CODE chunk at 0x{RUNTIME_VA:08x} in the platform's area; "
             f"MAIN OS {len(content):,} B"]
    return Result({SECTION: bytes(content)}, extents(firmware, len(blob)), notes)
