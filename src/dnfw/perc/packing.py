# SPDX-License-Identifier: AGPL-3.0-or-later
"""Our engines' unit spans packed by RIFT's packer (dnfw.rift.packer): the same bits in fewer instructions, one build switch a
family (SWITCH; the end bench turns them off, and with every switch off the build is byte for byte what it was).

program_spans (dnfw.perc.program) hands this module every span as generated; a family switched on has its unit span replaced
by its packed steps (packing_unit: each step adapted, packed, restored), and the constant pool, the fold and the outliner leave
that span alone (the packer keeps its constants itself: never a base address, which must stay in the code for lamps.c). Packing
takes minutes, so the result is kept beside this file (packed/<span>.asm) under a key made of what goes in: the span's text,
the base routines it copies, the family, the plan and the source of the packer and of these modules. A kept text whose key
differs is packed again on the spot. `python scripts/packing_proof.py keep FAMILY` writes it.

The proof: scripts/packing_proof.py (packing_proof: the model, the generated text and the packed text, step by step, word for
word; the packer's audit; two broken variants that must be caught)."""
from __future__ import annotations

import dataclasses
import functools
import hashlib
import pathlib

from . import packing_unit as U

HERE = pathlib.Path(__file__).resolve().parent
KEPT = HERE / "packed"


@dataclasses.dataclass(frozen=True)
class Family:
    """ENGINE (dnfw.md.voice.ALL's NAME) whose unit is SPAN; LIVE_OUT the registers the base reads after its steps (measured:
    packing_proof.live_after); SLOTS [lo, hi) the words the packer may keep its own values in (no other code reaches them
    while the step runs); TRIES, HOT_TRIES the scheduler's search, LEAF the largest routine put in place of its call in a loop (dnfw.rift.packer.unit.Plan)"""
    engine: str
    span: str
    live_out: tuple
    slots: tuple[tuple[int, int], ...]
    tries: int = 40
    hot_tries: int = 400
    leaf: int = 60


def _mnm_slots() -> tuple[tuple[int, int], ...]:
    """the Monomachine render scratch's words no code names (dnfw.mnm.core Layout: after COEF's 10 words, and after the 54
    words of W): free between voices like the rest of it, and no other code runs during a step. PROPOSED, not cleared: no
    family may be switched on with them before the Wishes session's OK and the room tools' evidence (stock never reaches
    them; sharc_ghost_step and sharc_strict_memory pass)"""
    from ..mnm import core as MC
    from ..waverider import dsp
    r = dsp.MNM_RENDER_DM
    w_end = 592 + len(MC.SC_WORDS)
    return ((r + 4 * 586, r + 4 * 592), (r + 4 * w_end, r + 4 * 656))


FAMILIES: dict[str, Family] = {
    "DRONE": Family("DRONE", "u_drone", (("I", 3), ("I", 4)), ()),
    "JUNO": Family("JUNO", "u_junosyn", (("I", 3), ("I", 4)), ()),
    "TB303": Family("TB303", "u_tb303", (("I", 3), ("I", 4)), ()),
    "ANALOG2": Family("ANALOG2", "u_analog2", (("I", 3), ("I", 4)), ()),
}
SWITCH: dict[str, bool] = {"DRONE": False, "JUNO": False, "TB303": False, "ANALOG2": False}
assert SWITCH.keys() == FAMILIES.keys()


def family(name: str) -> Family:
    f = FAMILIES[name]
    return dataclasses.replace(f, slots=f.slots or _mnm_slots())


def regions(f: Family):
    from ..rift.packer import flow as F
    return F.Regions(f.slots, (), ())


def plan(f: Family):
    from ..rift.packer.unit import Plan
    return Plan(tries=f.tries, hot_tries=f.hot_tries, leaf=f.leaf)


@functools.lru_cache(maxsize=1)
def _source() -> bytes:
    from ..rift import packer
    pk = pathlib.Path(packer.__file__).resolve().parent
    mine = [HERE / n for n in ("packing.py", "packing_unit.py", "packing_forms.py")]
    return b"".join(p.read_bytes() for p in [*sorted(pk.glob("*.py")), *mine])


def key(f: Family, adapted: str) -> str:
    return hashlib.sha256(_source() + repr(f).encode() + adapted.encode()).hexdigest()


def kept(f: Family) -> pathlib.Path:
    return KEPT / f"{f.span}.asm"


def is_address(v: int) -> bool:
    """a constant the packer must leave in the code: a base address (a lamp import) or one like it"""
    from ..waverider import imports as IM
    return IM.address_like(v & 0xFFFFFFFF)


def pack_family(f: Family, texts: dict[str, str]) -> str:
    """F's unit span packed, every step (TEXTS: the program's spans as generated)"""
    span = texts[f.span]
    adapted = U.adapt(span, texts)
    return "".join(U.restore(text, st) for st, text in pack_steps(f, adapted, U.steps(f.span, span)).items())


def pack_steps(f: Family, adapted: str, steps: list) -> dict:
    """step -> its adapted text (ADAPTED, packing_unit.adapt) packed"""
    from ..rift.packer import unit as PU
    from . import packing_forms
    packing_forms.install()
    rg, pl = regions(f), plan(f)
    out = {}
    for st in steps:
        with U.no_address_pool(is_address), U.exit_live(f.live_out), U.pinned_index(st.entry, f.live_out):
            out[st] = PU.pack(adapted, st.entry, rg, False, pl)
    return out


def packed_span(name: str, texts: dict[str, str]) -> str:
    """family NAME's span, packed: the kept text when its key holds, else packed now"""
    f = family(name)
    adapted = U.adapt(texts[f.span], texts)
    head = f"// key {key(f, adapted)}\n"
    if kept(f).exists():
        was = kept(f).read_text(encoding="utf-8")
        if was.startswith(head):
            return was[len(head):]
    return pack_family(f, texts)


def keep(name: str, texts: dict[str, str]) -> pathlib.Path:
    f = family(name)
    adapted = U.adapt(texts[f.span], texts)
    KEPT.mkdir(exist_ok=True)
    kept(f).write_text(f"// key {key(f, adapted)}\n{pack_family(f, texts)}", encoding="utf-8", newline="\n")
    return kept(f)


def spans(texts: dict[str, str]) -> dict[str, str]:
    """span -> its packed text, for every family switched on ({} with every switch off: the build as it was)"""
    return {FAMILIES[n].span: packed_span(n, texts) for n, on in SWITCH.items() if on and FAMILIES[n].span in texts}
