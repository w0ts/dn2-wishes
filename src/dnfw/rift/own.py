"""What single RIFT engines need beyond the genie's common compiler (dnfw.rift.genie GenieCG), each a class over the engine's
own (ours): where DN2-Rift keeps a word at a fixed place of its base, the genie keeps it in its own areas."""
from __future__ import annotations

from typing import Any

from . import walk as W

CLEAN_BACK = 2                             # SILT: its `clean` word, the stride's last but one (the last: the quiet rest's)


def silt(Compiler: Any, stride: int):
    """SILT's lines are in area 3, not zeroed. DN2-Rift keeps one word of bits (SILT_CLEAN, zero at power-on): the slots
    whose lines SILT has cleared. Ours: a word a voice in area 0, which the loader zeroes when it places the unit, so a
    lamp loaded again clears its new lines. All ones: cleared."""
    CLEAN = stride // 4 - CLEAN_BACK

    from .silt_fast import Samples

    class Silt(Samples, Compiler):
        def fresh(self) -> None:
            p = self.p
            p.ldi(0, CLEAN, 2)
            p.st(W.SILT_CLEAN, 0)              # (RIFT's reads its bit there)
            super().fresh()

        def _clean(self, v: int) -> None:
            p = self.p
            p.iconst(0, v)
            p.sti(CLEAN, 2, 0)

        def clean_set(self) -> None:
            self._clean(0xFFFFFFFF)

        def clean_out(self) -> None:
            self._clean(0)

        def read_knobs(self) -> None:
            """not for a slot with nothing to play: no sound, no trig, no note waiting, no fade (RIFT's reads them always)"""
            p, V = self.p, self.V
            p.ld(0, self.L.C["trig"])
            for name in ("on", "wait", "fadef"):
                self.ld(1, V(name))
                p.iop(0, 0, "OR", 1)
            p.ifz(0, "NE", super().read_knobs)

        # I0 is the cold words' window (genie.cold_window); RIFT's wander takes it for the player's two words
        def wander(self, *a: Any, **kw: Any) -> None:
            from . import genie as GN
            self.p.cold = None
            super().wander(*a, **kw)
            GN.cold_window("SILT", self.p, self.L, 12)

        def wander_body(self, rng: str, step: int) -> None:
            cold, self.p.cold = self.p.cold, None
            super().wander_body(rng, step)
            self.p.cold = cold

        def go_quiet(self) -> None:            # (`on` is worked out from `rest` at the block's end)
            self.iset(self.V("rest"), 1)
    return Silt


def junction(Compiler: Any, stride: int):
    """JUNCTION's tail (after its deadline) asks whether the block before was this voice's (DN2-Rift's guard keeps AT, a word
    a slot): here the voice writes its own word at the end of each of its blocks. Its block and its strike: junction_fast"""
    from .junction_fast import Faster

    class Junction(Faster, Compiler):
        def voice(self, t: int | None) -> None:
            super().voice(t)
            p = self.p
            p.ld(9, self.L.t_word)
            p.lsh(12, 9, 2)
            p.iconst(11, W.DL_AT)
            p.iop(12, 11, "+", 12)
            p.seti(1, 12)
            p.ld(0, W.BLOCKS)
            p.sti(0, 1, 0)
    return Junction


def fascia(Compiler: Any, stride: int):
    """FASCIA is DN2-Rift's host program: what its walk does around a voice (fascia.program _voice) is done here, with the slot
    in the walk's word. Its life words need no magic: a new machine on the slot clears them"""
    from .fascia_fast import Driven, Water
    from .fascia_room import Room

    class Fascia(Room, Water, Driven, Compiler):
        voice_bytes = stride

        def voice(self, t: int | None) -> None:
            p, L = self.p, self.L
            if p.run:
                p.iconst(9, t)
                p.st(L.t_word, 9)
            for addr, v in L.pool.items():     # its constants, in the hot area the machines share (so every voice)
                p.iconst(0, v)
                p.st(addr, 0)
            p.pool = {v: addr for addr, v in L.pool.items()}
            self.vbase()
            super().voice(t)                   # (read_note, then the steal and the quiet rest: below)
            p.pool = {}

        def _slot_word(self, base: int) -> None:   # (organ.program OG's: I1 = BASE + 4t)
            p = self.p
            p.ld(9, self.L.t_word)
            p.lsh(12, 9, 2)
            p.iconst(11, base)
            p.iop(12, 11, "+", 12)
            p.seti(1, 12)

        def read_note(self) -> None:
            super().read_note()
            self.stolen_check()
            p = self.p
            p.ld(0, self.L.C["trig"])
            p.ifz(0, "NE", self.new_note)

        # DN2-Rift's deadline stops the modes; the output of such a block is the fade from the last sample (run_block died).
        # What only makes that output is left out too: a driven body A (the coefficients it would read were not all worked out:
        # they share their place) and the output stages. Their states wait a block. Those parts ask the clock too, each before it
        # starts (DN2-Rift's ask it in the modes' coefficients only: past them up to 80,000 cycles went on unasked)
        def alive(self, then: Any, other: Any = None) -> None:
            self.icmp(self.V("dead"), "EQ", 0, then, other)

        def ask_clock(self) -> None:
            if not self.p.run:                 # (in place: its routines have no return word left)
                self.deadline_f()

        def run_driven(self) -> None:
            self.ask_clock()
            self.alive(super().run_driven, lambda: self.fill("OA", 0))

        def post(self) -> None:
            self.alive(super().post)

        def stage(self, st: str, amt: Any) -> None:
            self.ask_clock()
            self.alive(lambda: super(Fascia, self).stage(st, amt))

        def mix(self) -> None:
            self.alive(super().mix)

        def go_quiet(self) -> None:
            self.iset(self.V("on"), 0)
            self.iset(self.V("fading"), 0)

        def new_machine(self) -> None:
            """(the slot had another machine) I2 the voice: off, as DN2-Rift's walk leaves it (fascia.program off)"""
            p, P = self.p, self.program
            p.iconst(0, 0)
            for w in ("on", "pending", "fading"):
                p.sti(P.VOICE[w], 2, 0)
            p.sti(P.VOICE["FO"] + P.FORM["wetok"], 2, 0)
    return Fascia


def strata(Compiler: Any, stride: int):
    """STRATA with its loops packed, on a voice laid out for them (strata_fast)"""
    from .strata_fast import Fast
    from .strata_loops import STATE_WORDS
    assert STATE_WORDS < stride // 4           # (the last word is the quiet rest's)

    class Strata(Fast, Compiler):
        pass
    return Strata


def organ(Compiler: Any, stride: int):
    """ORGAN with its samples a stage at a time (organ_fast)"""
    from .organ_fast import Fast

    class Organ(Fast, Compiler):
        pass
    return Organ


def chorus(Compiler: Any, stride: int):
    """CHORUS with a quicker clearing of its line (chorus_fast)"""
    from .chorus_fast import Fast

    class Chorus(Fast, Compiler):
        pass
    return Chorus


def ligature(Compiler: Any, stride: int):
    """its block: ligature_fast"""
    from .ligature_fast import Faster

    class Ligature(Faster, Compiler):
        pass
    return Ligature


def spall(Compiler: Any, stride: int):
    """SPALL's samples in passes (spall_fast.py)"""
    from .spall_fast import Ticks

    class Spall(Ticks, Compiler):
        pass
    return Spall


OWN = {"SILT": silt, "SPALL": spall, "JUNCTION": junction, "LIGATURE": ligature, "FASCIA": fascia,
       "STRATA": strata, "ORGAN": organ, "CHORUS": chorus}
