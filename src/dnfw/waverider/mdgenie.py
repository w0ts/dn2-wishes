"""2.0 stage 4, the `md` lamp (docs/design/dsp-load/plugins.md 10.4; the User's go, 2026-12-15): MACHINEDRUM (type 5, the
34 machines TYPE picks: dnfw.md.voice.ALL 0..33) leaves the base for ONE genie of TWO units.

  MD-R  render and trig, with the helpers only they reach (perc.asm's part): into the pool's block B (PERC's span past
        its code)
  MD-E  host and init, with the helpers only they reach (perc2a's and perc2b's parts): into the pool's block A, which
        grows over perc2a's former span (perc2a's other code moves into perc2b's span: dnfw.waverider.dsp PERC_SPANS)

The base keeps, in each of the four dispatch tables, MD's 34 entries as JUMPs to one stub a step (`md_genie_<step>`, a
JUMP to the step's end); a unit's patches turn its two stubs into JUMPs to its own dispatcher, which indexes its own
34-entry table. A helper any base code reaches stays in the base (the units jump to it, bound by the base id), as does a
step body a machine outside MD shares (TRX-XT's init). MD-R's patches end with type 5's machine lookup word (the MIDI
machine's silent slot -> PERC's): with no lamp a track on 5 is silent; the lookup word is written last, so a voice on 5
never runs before both units are LIVE (MD-E is part 0 and loads first; the DSP refuses part 1 without part 0 LIVE:
dnfw.waverider.ldserve x_key).

A leaf module (no imports): dsp, loader, lou and dnfw.md.voice read it.
"""
from __future__ import annotations

ENABLED = True
TYPE = 5                                    # MACHINEDRUM's machine type (stock's lookup: PERC's slot)
FIRST, COUNT = 0, 34                        # its machines' indices in dnfw.md.voice.ALL (TYPE's values 0..33)
UNITS = ("MD-E", "MD-R")                    # the units = the genie's parts 0, 1 (loader.all_units() order after the inserts)
RENDER = "MD-R"                             # the unit whose patches end with type 5's lookup word
STEPS = {"MD-R": ("render", "trig"), "MD-E": ("host", "init")}
SPAN = {"render": "u_mdr", "trig": "u_mdr", "host": "u_mde", "init": "u_mde"}
assert set(SPAN) == {s for u in UNITS for s in STEPS[u]}


def part(name: str) -> int:
    return UNITS.index(name)


def unit_of_step(step: str) -> str:
    return next(u for u in UNITS if step in STEPS[u])


def is_md(k: int) -> bool:
    """machine index K (dnfw.md.voice.ALL) is one of MACHINEDRUM's"""
    return FIRST <= k < FIRST + COUNT
