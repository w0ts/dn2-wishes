"""PERC as the DSP runs it, in Python: dnfw.perc.program run on a memory of our own, for the
tests, the audition WAVs and the comparison with the owner's C (docs/design/machines/perc.md).

`Harness` lays out what the DSP's memory would hold for one slot -- the tables, the frame
words, the note, the trigger, the slot's buffer -- and runs `program.voice` on it block by
block. The SHARC runner does the same on the DSP's own memory (scripts/sharc_waverider_m5.py).
"""

from __future__ import annotations

import struct

from . import machines as M
from . import program as P
from .dsl import Mem, bits, f32, flt

BUF = 0x00300000                          # where this harness puts the slot's buffer


def layout(state=None, scratch=None, tables=None, sin=None) -> M.Layout:
    """Where the build puts PERC (dnfw.waverider.dsp), unless told otherwise."""
    from ..waverider import dsp
    from ..sampler import machines as SM
    from ..md import core as MDC
    state = dsp.PERC_STATE_DM if state is None else state
    scratch = dsp.PERC_SCRATCH_DM if scratch is None else scratch
    tables = dsp.PERC_TABLES_DDR if tables is None else tables
    if sin is None:
        from ..shft import live as SL
        _, at = SL.tables_bytes()
        sin = dsp.SHFT_TABLES_DDR + at["sin"]
    return M.Layout(state=state, scratch=scratch, tables=tables, sin=sin,
                    md_state=dsp.MD_STATE_DM, md_tables=dsp.MD_TABLES_DDR,
                    md_delay=dsp.MD_DELAY_L1, md_delay_stride=dsp.MD_DELAY_STRIDE, mnm_scratch=dsp.MNM_SCRATCH_L2,
                    mnm_tables=dsp.MD_TABLES_DDR + MDC.TABLE_LAYOUT["mnm"][0],
                    mnm_dt=dsp.MNM_DT_L2, mnm_render=dsp.MNM_RENDER_DM, mnm_interp=dsp.MNM_INTERP_DM,
                    md_shipped=dsp.SMP_POOL_DDR + SM.TABLE_AREA,
                    md_ready=dsp.SMP_POOL_DDR + SM.TABLE_READY,
                    l1_exp2=dsp.PERC_EXP2_DM, sin_at=dsp.STOCK_SINE_DM)


def table_words(L: M.Layout) -> dict[int, int]:
    """Every table the program reads, word by word (PERC's own and SHFT's sine)."""
    from ..shft import live as SL
    from ..waverider import dsp
    out = {}
    data = M.stream_tables() if L.shipped else M.tables_bytes()[0]
    # 2026-11-20 (DRUM's room): with exp2 read from its L1 copy and tan shipped, nothing reads PERC's DDR tables
    # (the stream's copy of exp2 is gone, dnfw.waverider.dsp.ddr_spans): the model holds no words there either, so a
    # read of them would differ from the DSP's
    if L.shipped and getattr(L, "l1_exp2", None) is not None:
        assert len(data) == 4 * M.EXP2_N, "PERC's stream tables are exp2 alone"
        data = b""
    for k in range(len(data) // 4):
        out[L.tables + 4 * k] = struct.unpack_from("<I", data, 4 * k)[0]
    if not L.shipped and getattr(L, "sin_at", None) is None:   # else shipped (MDB.table_mem) / stock's (below)
        sdata, sat = SL.tables_bytes()
        base = L.sin - sat["sin"]
        for k in range(len(sdata) // 4):
            out[base + 4 * k] = struct.unpack_from("<I", sdata, 4 * k)[0]
    from ..md import bench as MDB                 # the Machinedrum's tables, the sine filled (v0.17)
    out.update(MDB.table_mem(L.md))
    for at, data in ((getattr(L, "l1_exp2", None), lambda: M.tables_bytes()[0][:4 * M.EXP2_N]),   # 2026-11-12:
                     (getattr(L, "l1_tan", None), lambda: M.tables_bytes()[0][4 * M.EXP2_N:]),   # the L1 copies,
                     (getattr(L, "sin_at", None), dsp.stock_sine)):                              # stock's sine
        if at is not None:
            d = data()
            for k in range(len(d) // 4):
                out[at + 4 * k] = struct.unpack_from("<I", d, 4 * k)[0]
    # 2026-11-12 (perf): TB303's constants table (dnfw.engines.tb303.tb303_sched.ktab_words; its collection emits the
    # half once, which reads this function for the exp2 table: not the constants again)
    from ..engines.tb303 import tb303 as TB
    if TB.VSCHED and not _FILLING:
        from ..engines.tb303 import tb303_sched as TBS
        _FILLING.append(1)
        try:
            for k, w in enumerate(TBS.ktab_words(L.md.mnm)):
                out[TBS.KTAB_AT + 4 * k] = w
        finally:
            _FILLING.pop()
    return out


_FILLING: list = []


def word_of(value: float, top: int, low: int) -> int:
    """A 0..1 control as the frame word its record holds."""
    return (min(top, max(0, round(value * top))) + low) << 8


def knob_word(knob: int, top: int, low: int) -> int:
    """v0.26: a Monomachine knob (0..127) as the frame word of a PERC record spanning
    0..TOP: the value whose knob, as the DSP and the page read it (v / top x 127, rounded),
    is KNOB, or the nearest (TUN1/TUN2 span 0..120: some knobs have no value)."""
    v = min(range(top + 1), key=lambda v: (abs(int(v / top * 127 + 0.5) - knob), v))
    return (v + low) << 8


def mnm_slot_words(k: int, knobs) -> dict[int, int]:
    """frame slot -> word for Monomachine voice K (dnfw.mnm.machines NAMES' order) at its eight knobs (0..127, in its
    own order), as the ColdFire leaves them: on PERC's eight records; for one of MONOMACHINE's engines (2026-11-11)
    the first seven there, ENGN on page 1 H (the engine's middle knob) and the eighth (TUNE) on page 2 H"""
    from ..mnm import machines as MM
    words = {slot: knob_word(x, top, lo) for (_rid, slot, lo, top), x in zip(M.PARAMS, knobs)}
    name = MM.NAMES[k]
    if name in MM.MONO_ENGINES:
        _rid, slot, lo, top = P.MONO_ENGN_REC
        words[slot] = knob_word(MM.mono_knob(MM.MONO_ENGINES.index(name)), top, lo)
        _rid, slot, lo, top = P.MONO_TUNE_REC
        words[slot] = knob_word(knobs[7], top, lo)
    return words


class Harness:
    def __init__(self, t: int = 0, L: M.Layout | None = None):
        self.t, self.L = t, L or layout()
        self.words = table_words(self.L)
        from ..engines.analog2 import para
        self.words.update(para.live_words())       # (2026-12-18) ANALOG 2's and JUNO's lamps LIVE, their shadows at para.POOL
        self.mem = Mem(lambda a: self.words.get(a, 0))
        self.steps = 0

    def set_controls(self, mtype: int, params, fx=None) -> None:
        """mtype 0..N-1; params: eight 0..1 values; fx: the seven track effects' (0..1,
        default FX_OFF: every effect off, as at the records' defaults)."""
        t = self.t
        from ..md import voice as MDV
        knob = (mtype * 128 + 127) // MDV.N          # a knob value that lands on mtype
        while (knob * MDV.N) >> 7 != mtype:
            knob -= 1
        self._half(M.frame_offset(M.TYPE_REC[1]), knob << 8)
        for (_rid, slot, lo, top), x in zip(M.PARAMS + M.FX_PARAMS, list(params) + list(fx or FX_OFF)):
            self._half(M.frame_offset(slot), word_of(x, top, lo))

    def set_mnm(self, mtype: int, knobs) -> None:
        """v0.26: the track on machine type MTYPE (a Monomachine machine's: the frame's type
        word at 148 + 2 t), its eight knobs 0..127 on PERC's eight records"""
        a = M.FRAME + 148 + 2 * self.t
        w = self.mem.get(a & ~3)
        w = (w & 0xFFFF) | (mtype << 16) if a & 2 else (w & 0xFFFF0000) | mtype
        self.mem.put(a & ~3, w)
        for (_rid, slot, lo, top), x in zip(M.PARAMS, knobs):
            self._half(M.frame_offset(slot), knob_word(x, top, lo))

    def set_mnm_voice(self, k: int, knobs) -> None:
        """2026-11-11: the track on Monomachine voice K (its machine type; MONOMACHINE's engine by ENGN), its eight
        knobs 0..127 in its own order (mnm_slot_words)"""
        from ..mnm import machines as MM
        self.set_mnm(MM.TYPES[k], ())
        for slot, w in mnm_slot_words(k, knobs).items():
            self._half(M.frame_offset(slot), w)

    def _half(self, off: int, value: int) -> None:
        a = M.FRAME + off + 146 * self.t
        w = self.mem.get(a & ~3)
        if a & 2:
            w = (w & 0xFFFF) | ((value & 0xFFFF) << 16)
        else:
            w = (w & 0xFFFF0000) | (value & 0xFFFF)
        self.mem.put(a & ~3, w)

    def block(self, note: float = 60.0, trig: bool = False, inp=None) -> list[float]:
        t = self.t
        self.mem.put(P.NOTE_CELLS + 4 * t, bits(note))
        self.mem.put(P.TRIG_WORD, (1 << (16 + t)) if trig else 0)
        self.mem.put(P.MNM_SCRATCH + P.TRIG_EFF_OFF, (1 << (16 + t)) if trig else 0)   # v1.02: as PERC's entry builds it
        self.mem.put(P.BUFFERS + 4 * t, BUF)
        for k in range(32):
            self.mem.put(BUF + 4 * k, bits(0.0))
        self.mem.put(self.L.C["mcost"], 0)          # v0.26: as the program sets it each block
        from ..md import core as MDK                # 2026-11-20 (live knobs): block_count.asm's count, every block
        self.mem.put(MDK.BLOCKS_WORD, (self.mem.get(MDK.BLOCKS_WORD) + 1) & 0xFFFFFFFF)
        p, _ = P.run_voice(self.L, None, t, mem=self.mem)
        self.steps += p.steps
        return [flt(self.mem.get(BUF + 4 * k)) for k in range(32)]

    def render(self, mtype: int, params, seconds: float, note: float = 60.0,
               hits=(0.0,), fx=None) -> list[float]:
        self.set_controls(mtype, params, fx)
        n = int(seconds * M.RATE) // 32
        at = {int(h * M.RATE) // 32 for h in hits}
        out = []
        for b in range(n):
            out += self.block(note, b in at)
        return out


# AMD AMF EQF EQG FLTF FLTW FLTQ at the WaveTone records' defaults: every effect off
FX_OFF = (0.0, 0.5, 0.5, 0.5, 0.0, 1.0, 0.0)


def defaults(name: str) -> list[float]:
    """The Machinedrum's defaults for a machine (its machine table), as 0..1."""
    from ..md import machines as MD
    return [x / 127.0 for x in MD.DEFAULTS[name]]
