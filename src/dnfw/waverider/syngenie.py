"""2.0 stage 4, the `wishes` lamp (docs/design/dsp-load/plugins.md 10.6; the User's go, 2026-12-15): our seven synth engines
leave the base, each ONE genie of ONE unit, on its own machine type (dnfw.engines.machines: 51..57, never changed). The
`dn2mk2` lamp (10.7, the User 2026-12-15) brings upstream's FM+ STAT, PAR and DYN (18..20) the same way: one genie a
type (one genie for the three needs a type alias in lou.c and ldserve and more than MAX_PATCHES 16), what they share
staying in the base.

Each engine is a machine genie as TRX-SD is (stage 3 item 7): its four entries in PERC's dispatch tables jump to their
steps' ends until its unit patches them, and its type's word in the DSP's machine lookup stays on the MIDI machine's silent
slot until the unit's last patch puts it on PERC's (dnfw.waverider.loader LOOKUP_ON). A step whose body a machine outside
the engine shares (the Monomachine-style host every one of them runs) stays the base's and is not patched. A subroutine
only the engine's unit calls goes into the unit; one any other code reaches stays in the base (the unit jumps to it, bound
by the base id), so two engines share no unit and need no library unit (plugins.md 5.1).

The ColdFire keeps every table of the engine (names, pages, defaults, MACHINE SEL's row): its lamp's class 2 description
only says the lamp is in ("presence only", as the effects' 10.4.1). Without it, at power-on, the type leaves MACHINE SEL's
list, a track on it shows MACHINE SEL's "?" row and "?" in its track box, keeps its values, and plays silent
(csrc/msel/mgenie.c syn_ready).

A leaf module (no imports): dsp, loader, lou, msel and dnfw.md.voice read it.
"""
from __future__ import annotations

ENABLED = True
LAMP = "wishes"
FM_LAMP = "dn2mk2"                          # upstream De-Pattern's FM+ (AGPL-3.0, already in this tree; plugins.md 11)
# engine (dnfw.md.voice.ALL's NAME) -> its machine type (dnfw.engines.machines BEFORE / LAST); preloaded() and the lamp
# take them in this order (largest first: the planner's first-fit packs them best)
WISHES = {"PLAITS": 55, "DRUM": 56, "ANALOG2": 51, "TB303": 54, "SOPHIE": 53, "DRONE": 52, "JUNO": 57}
FM = {"FM+PAR": 19, "FM+STAT": 18, "FM+DYN": 20}  # (dnfw.mnm.machines FM_NAMES; upstream's types, never changed)
ENGINES = {**WISHES, **FM}                  # every genie of this module: machine NAME -> its type
LAMPS = {LAMP: tuple(WISHES), FM_LAMP: tuple(FM)}   # lamp id -> its genies, in the lamp's order
# (the 2.0 + effects merge, 2026-12-17) a unit's name is its machine's, but where an insert genie has that name: JUNO, also
# the post pass's chorus genie (dnfw.waverider.loader POST_UNITS). Every unit's span is u_<slug of its unit name>
UNIT_NAME = {"JUNO": "JUNO-SYN"}
UNITS = tuple(UNIT_NAME.get(n, n) for n in ENGINES) if ENABLED else ()
TYPES = tuple(sorted(ENGINES.values())) if ENABLED else ()
assert len(set(ENGINES.values())) == len(ENGINES) and all(51 <= t <= 57 for t in WISHES.values())
assert sorted(FM.values()) == [18, 19, 20]


def lamp_of(name: str) -> str:
    """the lamp id that brings genie NAME"""
    return next(lid for lid, ns in LAMPS.items() if name in ns)


def is_engine(name: str) -> bool:
    """machine NAME (dnfw.md.voice.ALL) is one of the engines the `wishes` lamp brings"""
    return ENABLED and name in ENGINES


def unit(name: str) -> str:
    """engine NAME's unit name (UNIT_NAME; a unit name is its own)"""
    return UNIT_NAME.get(name, name)


def machine(unit_name: str) -> str:
    """the engine (dnfw.md.voice.ALL's NAME) of unit UNIT_NAME"""
    return next((n for n, u in UNIT_NAME.items() if u == unit_name), unit_name)


def span(name: str) -> str:
    """engine NAME's (or unit NAME's) unit span (dnfw.waverider.loader.span_name's rule, on its unit name)"""
    import re
    return "u_" + re.sub(r"[^a-z0-9]", "", unit(name).lower())
