"""A host bench for RIFT's genie units (ours): their run mode on a memory holding what the DSP would hold (the frame's
words, the trig mask, the tables in their const area, the buffers' pointers), block by block, beside RIFT's own
models (DN2-Rift's contour.program.run_voice and live.Voice). The SHARC runner's step holds the assembled unit to the
same run mode (scripts/sharc_rift_step.py)."""
from __future__ import annotations

import inspect
import struct

import numpy as np

from . import genie as GN
from . import walk as W
from .fascia import machines as FM
from .fascia import program as FP_
from .organ import live as OL
from .perc import guard as G
from .perc.dsl import Mem, flt

BUF0 = 0x00300000                          # fake buffers: 16 x 32 floats (DN2-Rift's fascia.bench)
TEMPO_OFF, TEMPO = 216, 120 * 120          # the frame's header word 108, BPM x 120 (ligature.program TEMPO_OFF)
TRACK_OF = 0xA5A                           # the frame's slot -> track words (contact.program TRACK_OF)


def note_word(note: float) -> int:
    """the frame's note word (header 2 + 2t): note << 8 | fine"""
    return int(round(float(note) * 256)) & 0xFFFF


def note_seen(note: float) -> float:
    return note_word(note) / 256.0


class Frame:
    """a block's frame image (the words the program reads), as a word dictionary"""

    def __init__(self):
        self.w: dict[int, int] = {}

    def half(self, off: int, v: int) -> None:
        a = FP_.FRAME + off
        word = a & ~3
        cur = self.w.get(word, 0)
        if a & 2:
            cur = (cur & 0xFFFF) | ((v & 0xFFFF) << 16)
        else:
            cur = (cur & 0xFFFF0000) | (v & 0xFFFF)
        self.w[word] = cur

    def slot(self, t: int, mtype: int, rides: list[str], words: list[int], note: float, trig: bool,
             vel: int = 127, track: int | None = None) -> None:
        for w, ride in zip(words, rides):
            self.half(168 + 2 * FM.SLOTS[ride][1] + 146 * t, w)
        self.half(148 + 2 * t, mtype)
        self.half(TRACK_OF + 2 * t, t if track is None else track)
        self.half(TEMPO_OFF, TEMPO)
        self.half(FP_.NOTE_OFFSET + 2 * t, note_word(note))
        self.half(FP_.VEL_OFFSET + 2 * t, (int(vel) & 0xFF) << 8)
        if trig:
            self.w[FP_.TRIG_WORD] = self.w.get(FP_.TRIG_WORD, 0) | 1 << (16 + t)


# -- an engine (dnfw.rift.genie ENGINES) -----------------------------------------------------------------------------
def rides(name: str) -> list[str]:
    M = GN.ENGINES[name].machines
    return [getattr(M, "RIDES", {c: c})[c] for c in M.CONTROLS]   # (FASCIA's are its own)


def panel(name: str, **kw) -> list[int]:
    """the engine's knobs in page order, RIFT's defaults but KW's (a choice: the middle knob value of its option)"""
    M = GN.ENGINES[name].machines
    own = M.DEFAULTS if hasattr(M, "DEFAULTS") else \
        {**M.KNOB_DEFAULTS, **{c: (128 * o + 64) // len(M.CHOICES[c]) for c, o in M.OPT_DEFAULTS.items()}}
    d = {**own, **kw}
    return [int(d[c]) for c in M.CONTROLS]


def words(name: str, knobs: list[int]) -> list[int]:
    return [FM.word_of(ride, min(max(int(k), 0), 127)) for k, ride in zip(knobs, rides(name))]


def seen(name: str, ws: list[int]) -> dict:
    """the knob values the program reads in the records' words WS (what live.Voice is given)"""
    M = GN.ENGINES[name].machines
    return dict(zip(M.CONTROLS, [OL.knob_of(w, FM.SLOTS[r][3]) for w, r in zip(ws, rides(name))]))


class GenieDsp:
    """the genie's run mode (GENIE=True) or DN2-Rift's run_voice (False) on one memory, each from its own copy"""

    def __init__(self, name: str, genie: bool = True, places: dict[int, int] | None = None):
        self.name, self.genie = name, genie
        self.P = GN.ENGINES[name].program
        plain = name == "FASCIA" and not genie     # (the genie's arrays share their places, its controls are elsewhere)
        self.L = GN.fascia_plain() if plain else GN.layout(name, places)
        data = GN.tables_of(name, not genie)
        self.base = {self.L.tables + 4 * k: struct.unpack_from("<I", data, 4 * k)[0] for k in range(len(data) // 4)}
        for t in range(16):
            self.base[FP_.BUFFERS + 4 * t] = BUF0 + 128 * t
        self.base[G.LIMIT] = 401_040           # (the guard's, for a machine that asks it: FASCIA)
        self.base[W.BLOCKS] = 1000             # block_count.asm's counter (the FX machines read it)
        self.mem = Mem(self._read)
        self.frame: dict[int, int] = {}
        self.steps = 0

    def _read(self, a: int) -> int:
        return self.frame[a] if a in self.frame else self.base.get(a, 0)

    def block(self, frame: Frame, slots) -> dict[int, np.ndarray]:
        self.frame = frame.w
        self.base[W.BLOCKS] += 1
        for a in (*frame.w, W.BLOCKS):
            self.mem.w.pop(a, None)
        out = {}
        for t in slots:
            if self.genie:
                p = GN.run(self.name, self.L, self.mem, t)
            else:
                p, _ = self.P.run_voice(self.L, self._read, t, self.mem)
            self.steps = p.steps
            buf = BUF0 + 128 * t
            out[t] = np.array([flt(self.mem.get(buf + 4 * k)) for k in range(32)], np.float32)
        return out


def live_voice(name: str, slot: int):
    """RIFT's reference voice for SLOT -> its block(the knobs as the program reads them, note, trig, velocity, note-off). (SPALL's,
    ORGAN's and STRATA's noise starts from the slot; CONTOUR's voice takes none; ORGAN's takes its tables and a list)"""
    live = GN.ENGINES[name].live
    if name == "ORGAN":
        v = live.Voice(live.tables(), slot)
        return lambda d, note, trig, vel, off: v.block(list(d.values()), trig, note, vel)
    if name == "LIGATURE":
        v = live.SlotVoice(slot)
        return lambda d, note, trig, vel, off: v.dsp_block(list(d.values()), trig, note, vel, off, TEMPO)
    if name == "SILT":
        v = live.SlotVoice(slot)
        return lambda d, note, trig, vel, off: v.dsp_block(list(d.values()), trig, note, vel, off)
    if name == "JUNCTION":
        v = live.Voice(slot)
        return lambda d, note, trig, vel, off: v.block(list(d.values()), trig, note, np.float32(np.float32(vel) * live.INV127))
    if name == "FASCIA":
        v = live.Voice(slot + 1)

        def fascia(d, note, trig, vel, off):   # (the frame's order: the note-off, then a trig's strike)
            if off:
                v.note_off()
            if trig:
                v.note_on(note, live.u(vel))
            return v.block(d)
        return fascia
    v = live.Voice(slot) if "slot" in inspect.signature(live.Voice).parameters else live.Voice()
    if "vel" in inspect.signature(live.Voice.block).parameters:
        return lambda d, note, trig, vel, off: v.block(d, note, trig, vel)
    return lambda d, note, trig, vel, off: v.block(d, note, trig)


def compare(name: str, knobs_of, events: dict, blocks: int, slot: int = 0, vel: int = 127, offs=(),
            chain: float | None = None) -> tuple[int | None, float]:
    """the genie's run mode, DN2-Rift's run_voice and live.Voice on slot SLOT for BLOCKS blocks (EVENTS: block ->
    note, a trig at velocity VEL; OFFS: the note-offs; KNOBS_OF(block) -> the knobs; CHAIN: the level the track's chain
    leaves in the genie's buffer, loud: no quiet rest, which RIFT's has not). -> (the first block where any two differ in a
    bit, or None; the peak)"""
    g, r, voice = GenieDsp(name, True), GenieDsp(name, False), live_voice(name, slot)
    ty = GN.ENGINES[name].program.TYPE
    peak = 0.0
    for k in range(blocks):
        ws = words(name, knobs_of(k))
        note = events.get(k, 60.0)
        f = Frame()
        f.slot(slot, ty, rides(name), ws, note, k in events, vel)
        if k in offs:
            f.half(GN.OFF_WORD - FP_.FRAME, 1 << slot)
        a = g.block(f, [slot])[slot]
        b = r.block(f, [slot])[slot]
        c = np.asarray(voice(seen(name, ws), note_seen(note), k in events, vel, k in offs), np.float32)
        if not (np.array_equal(a.view(np.uint32), b.view(np.uint32)) and np.array_equal(a.view(np.uint32), c.view(np.uint32))):
            return k, peak
        peak = max(peak, float(np.abs(a).max()))
        for j in range(32) if chain is not None else ():
            g.mem.put(BUF0 + 128 * slot + 4 * j, struct.unpack("<I", struct.pack("<f", chain))[0])
    return None, peak


# -- the FX machines (Engine.fx): their voice is another sound --------------------------------------------------------
def source(g: "GenieDsp", src: int, left, right) -> None:
    """what SRC option SRC names holds LEFT and RIGHT (32 floats each): 0..2 the input, 3 + k track k's block"""
    from .sampler import machines as SM
    at = SM.IN_BUF if src < 3 else SM.TRK_BUF + SM.TRK_STRIDE * (src - 3)
    for off, xs in ((0, left), (0x80, right)):
        for j, x in enumerate(np.asarray(xs, np.float32).view(np.uint32)):
            g.mem.put(at + off + 4 * j, int(x))


def src_knob(src: int) -> int:
    """the middle knob value of SRC option SRC (19 options)"""
    ks = [k for k in range(128) if (k * 19) >> 7 == src]
    return ks[len(ks) // 2]


def src_of(name: str, ws: list[int]) -> int:
    return GN.ENGINES[name].live.option(seen(name, ws)["SRC"], 19)


def live_fx(name: str):
    """RIFT's reference FX track -> its block(knobs, left, right, own track, trig, deps)"""
    live = GN.ENGINES[name].live
    if name == "CHORUS":
        v = live.Voice()
        return lambda d, left, right, own, trig, deps=None: v.block(d, left, right, own, trig, deps=deps)
    return lambda d, left, right, own, trig, deps=None: live.block(d, left, right, own, deps=deps)


def compare_fx(name: str, knobs_of, events, blocks: int, sound_of, slot: int = 0,
               track: int = 5) -> tuple[int | None, float, int]:
    """as compare, for an FX machine on SLOT playing track TRACK, notes at EVENTS; SOUND_OF(block) -> the (L, R) its SRC
    holds -> (the first block that differs, the peak, the most steps of a block)"""
    g, r, voice = GenieDsp(name, True), GenieDsp(name, False), live_fx(name)
    ty = GN.ENGINES[name].program.TYPE
    peak, steps, on = 0.0, 0, False
    for k in range(blocks):
        ws = words(name, knobs_of(k))
        f = Frame()
        f.slot(slot, ty, rides(name), ws, 60.0, k in events, 127, track)
        left, right = sound_of(k)
        for d in (g, r):
            source(d, src_of(name, ws), left, right)
        a = g.block(f, [slot])[slot]
        b = r.block(f, [slot])[slot]
        on = on or k in events
        c = np.asarray(voice(seen(name, ws), left, right, track, k in events), np.float32) if on else np.zeros(32, np.float32)
        if not (np.array_equal(a.view(np.uint32), b.view(np.uint32)) and np.array_equal(a.view(np.uint32), c.view(np.uint32))):
            return k, peak, steps
        peak, steps = max(peak, float(np.abs(a).max())), max(steps, g.steps)
    return None, peak, steps
