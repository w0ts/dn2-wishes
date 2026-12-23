"""A machine type with no genie in this build (the User's (A), 2026-12-12; docs/design/dsp-load/plugins.md section 7): every
type up to the Multitone registry's last is one the build's tables know, so stock's LOAD keeps it (emu_genie_type.py
measures LOAD and SAVE), the DSP plays it on the MIDI machine's slot (silent) and it shows as "?"."""

from __future__ import annotations

import struct

from dnfw.engines import machines as OURS
from dnfw.mnm import machines as MM
from dnfw.waverider import coldfire as CF
from dnfw.waverider import dsp as D
from dnfw.waverider import pages as PG

# every block the registry hands out but this build has no machine on (registry/firmwares.txt, 2026-12-12)
NO_GENIE = (21, 30, 31, 34, 35, 49, 50, 58, 62)


def test_the_registry_top_is_the_tables_top():
    assert OURS.REGISTRY_TOP == 62 and PG.STORED_LAST == OURS.REGISTRY_TOP
    assert PG.STORED_LAST + 2 <= 127                    # the LOAD bound is a moveq: -1..62 load as themselves


def test_a_type_with_no_genie_is_reserved_and_named_question_mark():
    for t in NO_GENIE:
        assert t in MM.RESERVED, t
        assert CF.MACHINE_NAMES[t] == ("?", "?") == MM.REMOVED_NAMES, t
    assert all(MM.RESERVED.get(t) is None for t in MM.TYPES)         # a machine of ours is never reserved


def test_the_dsp_plays_a_type_with_no_genie_on_the_midi_slot():
    words = struct.unpack(f"<{1 + D.MACHINE_TYPES}I", D.lookup16())
    assert words[0] == 0 and D.MACHINE_TYPES == OURS.WIDE_SLOTS[-1] + 1 == 96
    table = words[1:]
    assert all(table[t] == D.MIDI_ENGINE_SLOT for t in (*NO_GENIE, 63))
    # (2026-12-18) the wide machines' runtime slots: PERC's engine slot, whose walk writes the voice (or silence)
    assert all(table[t] == D.SMP_ENGINE_SLOT for t in OURS.WIDE_SLOTS)
    assert 4 * len(words) == D.WIDE_LOOKUP_BYTES                     # exactly the room
