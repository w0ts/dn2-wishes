"""The preset browser's ENGINE filter (2026-11-12; csrc/presets: engfilt.c, hooks.S; docs/design/ui/engine-filter.md).

Its own row in stock's SORTING menu (PRESET > LOAD / SAVE / MANAGE > [LEFT]), ENGINE, after FILTER: its own tick
list, as FILTER's for the tags (the User: "add a separate engine filter please"), one row per MACHINE SEL engine
after <CLEAR>. Stock's preset index already holds each preset's machine (entry +32: the stored sound's byte 244, MIDI
4), so the filter needs no extra +Drive reads. The engines are MACHINE SEL's, in its order and with its names
(dnfw.waverider.msel), MIDI left out: stock's FILTER keeps its own MIDI row.
"""
from __future__ import annotations

from ..engines.machines import RIFT_TYPES
from . import msel as _msel

MIDI = 4                     # stock's MIDI row (view +1413) is that machine's
LABEL_MAX = 12               # "  " + name in the list's column (msel.NAME_MAX)
# measured in stock 1.12 (scratch study, the emulator): the preset browser's view and its index
V_TAGS, V_NOTAG, V_MIDI, V_MENU = 1408, 1412, 1413, 448
TITLE = "ENGINE"             # the SORTING row, FILTER's " *" after it while an engine is ticked
LIB_MACHINE = 28             # the preset library's vtable: machine(slot) -> entry +32 (0x4012d1cc), -1 if none
# (2026-12-20, the User) the presets of every third-party lamp's wide machines are ONE row, OTHER, not one row a machine:
# a lamp whose owner is not Wishes' own (registry/lamps.txt 0x2000..0x2004; the test owner 0x3F7F counts as another's)
OTHER = "OTHER"
WISHES_OWNERS = range(0x2000, 0x2005)


def engine_types() -> list[int]:
    """the engine rows' machine types, MACHINE SEL's order, no dividers, no MIDI"""
    return [t for t in _msel.machine_rows() if t >= 0 and t != MIDI]


def c_header() -> str:
    types = engine_types()
    names = _msel.machine_names()
    assert len(types) + 2 <= 32, "the engine set is one 32-bit mask by row (2026-11-18: by row, not by type: ours on 50..55)"
    assert max(types) < 256, "eng_types is a byte table"
    assert all(len(names[t]) <= LABEL_MAX for t in types)
    return ("/* the preset browser's ENGINE filter (dnfw.waverider.engfilt) */\n"
            f"#define ENG_N {len(types)}\n"
            f'#define ENG_RIFT "  {_msel.RIFT_LAMP}"\n'      # (2026-12-18) the row after them: RIFT's presets, while its lamp is in
            f"#define ENG_RIFT_LO {min(RIFT_TYPES)}\n#define ENG_RIFT_HI {max(RIFT_TYPES)}\n"
            f'#define ENG_OTHER "  {OTHER}"\n'               # the last row: the installed third-party wide machines' presets
            f"#define ENG_OWN_LO {WISHES_OWNERS.start:#x}u\n#define ENG_OWN_HI {WISHES_OWNERS.stop - 1:#x}u\n"
            "static const unsigned char eng_types[ENG_N] = {" + ", ".join(map(str, types)) + "};\n")
