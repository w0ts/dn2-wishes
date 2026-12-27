# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1: the sample engines as a lamp, `dt2` (docs/design/dsp-load/engines-lamp.md).

The engines (ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE, FLEX: dnfw.sampler.program.voice, with the stereo reader and
STRETCH) are one unit, DT2 (span u_dt2), which the loader places like any lamp's genie. The foundation stays in smp.asm:
the link, the recorder, the levels, the slot loop, the frame guard (dnfw.perc.guard.around) and out_guard.

The seam is one 48-bit JUMP in smp.asm, the voice's site (SITE). As built it jumps to the next instruction, the stub (no
lamp: the slot's block zeroed, the voice off), which falls through to BACK, where out_guard runs. The unit's patch makes it
a JUMP to the unit's entry (ENTRY); the unit's last instruction jumps to BACK. The voice code is the same calls of the same
Prog, emitted into the unit's span: what a track plays is what it played when the code was inline.

With the lamp, the stereo reader's and STRETCH's spans (dnfw.sampler.stereo.SPAN, stretch.SPAN) are the unit's: the code
that went out of line into them goes inline where it is called (pair.out_of_line), in the unit or in the base.
"""

from __future__ import annotations

ENABLED = True
UNIT = "DT2"                                  # dnfw.waverider.loader's unit name: span u_dt2 (loader.span_name)
SPAN = "u_dt2"
STEP = "voice"                                # its one patch site's step name (loader.unit_steps)
KEY_TYPE = 8                                  # the genie key: ONESHOT's type; 9-13 and 17 count as 8 (the type alias)
SITE = "wr_sm_dt2_site"                       # smp.asm: the voice's JUMP (the unit's patch)
NONE = "wr_sm_dt2_none"                       # smp.asm: the stub, right after the site (no lamp)
BACK = "wr_sm_dt2_back"                       # smp.asm: out_guard (a code import of the unit's: its way back)
ENTRY = "wr_sm_u_dt2_voice"                   # u_dt2.asm: the voice
LAMP = "dt2"                                  # the lamp's id (dnfw.waverider.wishes_lamps)
NAME = "DN2MK2 SMP+"                          # its shown name (the User, 2026-12-25: "+ because we added a lot")
GENIE_NAME = "SMP+"                           # its genie's name, 6 at most (POOL FULL: SMP+; dnfw.waverider.lampdesc.dt2_presence)
GENIE_SHORT = "SMP"                           # ... and short name, 3 at most (the base's own pages keep each type's)


def alias() -> tuple[int, ...]:
    """the type alias (engines-lamp.md 4): the machine types that count as KEY_TYPE wherever a machine genie's key is
    matched to a voice's or a track's type (csrc/sampler/lou.c want_all, ldserve x_inuse, csrc/msel/mgenie.c syn_ready,
    dnfw.waverider.lou key_type): every sample type but KEY_TYPE itself, from dnfw.sampler.machines.TYPES; () when off"""
    from . import machines
    return tuple(sorted(t for t in machines.TYPES if t != KEY_TYPE)) if ENABLED else ()


def key_type(t: int) -> int:
    """machine type T as a machine genie's key sees it: a sample type is KEY_TYPE (alias), any other its own"""
    return KEY_TYPE if t in alias() else t


def alias_mask() -> int:
    """alias() as one word, bit 31 - t for type t (ldserve x_inuse: a shift left by the type makes it the sign; types
    0..31 only); 0 when off"""
    assert all(0 < t < 32 for t in alias())
    return sum(1 << (31 - t) for t in alias())


def on() -> bool:
    """the engines are the lamp's in this build (the loader on)"""
    from ..waverider import loader
    return ENABLED and loader.ENABLED


def folded(where: str | None) -> bool:
    """WHERE (a span name) is one of the engines' own spans, which the unit holds when on()"""
    from . import stereo, stretch
    return on() and where in (stereo.SPAN, stretch.SPAN)
