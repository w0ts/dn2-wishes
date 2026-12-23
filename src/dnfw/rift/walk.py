"""The RIFT walk (ours, in the base): RIFT's engine genies played on their slots (docs/design/dsp-load/rift-lamp.md).

Its own span, rift.asm (dsp.RIFT_L2_LOAD), entered from smp.asm's tail after the sample machines; it ends with the
guard's end mark (so RIFT's voices count in our voices' time) and goes on to the inserts. It walks the 16 slots in PERC's ORDER (RIFT's
types have no age there: they come after ours, in track order) and reads each slot's raw
type (the frame's header word). For a RIFT type (FIRST .. FIRST + N - 1), or a wide machine's runtime slot (WFIRST ..
WFIRST + WN - 1: dnfw.engines.machines WIDE_FIRST, 2026-12-18), it calls that type's entry in the genie table
`wr_rift_gtab` under our frame guard. Each entry is a 48-bit `JUMP wr_rift_none`, which zeros the slot's buffer, so the
track is silent. The loader patches an entry into a JUMP to the genie's unit while the genie is LIVE.

The genie's contract (what a RIFT unit may rely on, and must do):
- On entry: T_WORD holds the slot (0..15). FRESH_WORD is 1 when the slot's raw type differs from the last block's
  (LASTTYPE): the genie then starts its voice afresh (it clears its magic). Otherwise FRESH_WORD is 0.
- It writes the slot's 32 samples into the slot's buffer (BUFFERS + 4 t), as RIFT's walk lets it.
- It returns with `I12 = DM(RET_WORD); JUMP (M14, I12);`. It may clobber every register the guard's body may clobber
  (the guard keeps nothing of its own across the body but memory words).
- STRIKES + 4 t and STOLEN + 4 t are the slot's strike and stolen words (RIFT's Layout.strikes, .stolen).

Stock-only projects: the walk reads 16 type words and their LASTTYPE words, and calls nothing.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from ..engines.machines import WIDE_FIRST, WIDE_N
from .asks import AT, DRUM_MACHINE, DRUMS, FLOOR, FLOORS, PARTS, packed

if TYPE_CHECKING:                  # our PERC reads the Machinedrum ROM on import: the genies' generator needs only the words
    from ..perc.dsl import Prog

FIRST = 36                         # FASCIA; RIFT's types 36..47 (registry line 4: 36..44 and 47 are engines)
N = 12
TYPES = tuple(range(FIRST, FIRST + N))
WFIRST, WN = WIDE_FIRST, WIDE_N    # the wide machines' runtime slots: their entries follow RIFT's in the table
ENTRY_TYPES = (*TYPES, *range(WFIRST, WFIRST + WN))
assert WFIRST >= FIRST + N
ENGINES = (36, 37, 38, 39, 40, 41, 42, 43, 44, 47)   # FASCIA ORGAN SILT LIGATURE JUNCTION CONTOUR SPALL CONTACT CHORUS STRATA

# The walk's words: L1 block 0, 0x26FC00..0x26FD10, allotted by the core agent (the memory map's keeper, 2026-12-15;
# docs/research/coldfire/memory-map.md). Not zeroed: a slot whose type changes clears its own words (emit).
WORDS = 0x26FC00
I_WORD = WORDS + 0x00              # the walk's index into ORDER
T_WORD = WORDS + 0x04              # the slot
RET_WORD = WORDS + 0x08            # the genie's return address - 1
FRESH_WORD = WORDS + 0x0C          # 1: the slot's type changed since the last block
COST = WORDS + 0x10                # 16 words: each slot's last RIFT cost (the guard's)
LASTTYPE = COST + 0x40             # 16 words: each slot's raw type last block
STRIKES = LASTTYPE + 0x40          # 16 words: RIFT's strikes (a note clears it)
STOLEN = STRIKES + 0x40            # 16 words: RIFT's stolen flags
TRIG_WORD = 0x25C4AC               # the frame's note triggers, high half, bit 16 + t (fascia.program TRIG_WORD)
END = STOLEN + 0x40
assert END - WORDS == 4 * 68
# The FX machines' words a TRACK (CONTACT, CHORUS; 2026-12-18): the next 80 words of the same L1 run, 0x26FD10..0x26FE50.
# The walk never touches them; their genies write each before they read it (or compare it with the block counter), so
# they need no zeroing. In DN2-Rift OWN and RB are in DDR
FX_OWN_CONTACT = END + 0x00        # 16: the slot that last struck CONTACT on the track
FX_OWN_CHORUS = END + 0x40         # 16: CHORUS's
FX_RB = END + 0x80                 # 16: the block CONTACT last rendered the track (the block counter)
FX_SEEN = END + 0xC0               # 16: the block an FX voice last rendered the track << 5 | its SRC (genie fx_loop)
FX_UP = END + 0x100                # 16: the answer fx_loop leaves for the render (dnfw.rift.route.program)
FX_END = END + 0x140
# The machines with a deadline of their own (SILT, JUNCTION, FASCIA; dnfw.rift.perc.guard): 18 words after those
DL_AT = FX_END                     # 16: the block JUNCTION's voice last ran on the slot
KILLS = FX_END + 0x40              # voices that met their deadline, counted on from power-on's garbage
SILT_CLEAN = FX_END + 0x44         # written before it is read (dnfw.rift.own silt)
# (2026-12-19) the newest strike's cost, read on the DN2 (tools/dn2rift.py frame): the slot << 24 | its block's cycles. One block in hundreds is a strike, so
# a look at COST hardly ever sees one; this stays until the next. Garbage until the first note (the loader does not zero this L1 run)
LAST_STRIKE = FX_END + 0x48
DL_END = FX_END + 0x4C
BLOCKS = 0x2DE118                  # block_count.asm: the blocks counted (dnfw.waverider.dsp COUNT_DM's)
assert DL_END <= 0x26FF00          # dnfw.waverider.loader LDS

# What a RIFT voice struck this block is expected to cost at least: dnfw.rift.asks (FLOOR, or its type's own, in the DN2's cycles; rift-lamp.md).
# Not struck: 1.5 x its last block's cost, at least IDLE_FLOOR (perc.guard.PERC_IDLE_FLOOR's rule). Left out twice in
# one note, a voice is stolen: it rests until its next note (as PERC's; the genie reads STOLEN and clears STRIKES).
# (2026-12-19) The block it is left out fades from its last sample to 0, and the block it is back, its note not struck then,
# fades in (perc.guard _fade, _fade_in): a dip, no step. The words are PERC's own LASTS, AT and RUN, a set a slot: a slot is
# PERC's or RIFT's, never both. With them its strikes are forgiven after 64 blocks in a row (FORGIVE)
IDLE_FLOOR = 12_000
STEAL_AT = 2
GTAB = "wr_rift_gtab"
NONE = "wr_rift_none"


def gtab_label(t: int) -> str:
    """type T's entry (loader.rift_gtab_sw reads them: 3 short words apart from wr_rift_gtab)"""
    return f"wr_rift_gt_{t}"


def genie_return(p: "Prog") -> None:
    """back from a genie (its unit's end, or wr_rift_none) to the walk"""
    p.ld(12, RET_WORD)
    p.e("I12 = R12;")
    p.e("JUMP (M14, I12);", "back to the RIFT walk")


def _call(p: "Prog") -> None:
    """the guard's body: the slot's genie (its type read again from the frame) through the table, its return address
    in RET_WORD"""
    from ..perc import program as PP
    ret = p.label("rret")
    p.ret_addr(12, ret)
    p.st(RET_WORD, 12)
    p.ld(9, T_WORD)
    PP.raw_type(p, 2)
    p.iconst(12, FIRST)
    p.iop(2, 2, "-", 12)
    narrow = p.label("rnar")
    p.iconst(12, WFIRST - FIRST)
    p.e("COMP(R2, R12);")
    p.jump("LT", narrow)
    p.iconst(12, WFIRST - FIRST - N)       # a wide slot's entry: after RIFT's N
    p.iop(2, 2, "-", 12)
    p.place(narrow)
    p.lsh(12, 2, 1)
    p.iop(2, 12, "+", 2)                   # 3 x the entry: a 48-bit JUMP is 3 short words
    p.ret_addr(13, GTAB)
    p.iop(13, 13, "+", 2)
    p.e("I12 = R13;")
    p.e("JUMP (M14, I12);", "the type's genie table entry")
    p.place(ret)


def program(next_sw: int, prefix: str = "rf") -> str:
    """rift.asm: entered by smp.asm's tail; the walk, our voices' end mark, then on to NEXT_SW (the inserts)"""
    from ..perc import flow as FLOW
    from ..perc import guard as G
    from ..perc.dsl import Prog
    p = Prog("emit", prefix=prefix)
    p.raw("// rift.asm -- the RIFT walk: RIFT's engine genies on their slots (docs/design/dsp-load/rift-lamp.md).")
    p.raw("// GENERATED by scripts/gen_smp_asm.py from dnfw.rift.walk; do not edit by hand.")
    p.raw("")
    p.raw(".SECTION/PM seg_pmco;")
    p.raw("")
    p.raw(".GLOBAL wr_rift.;")
    p.raw("wr_rift.:")
    emit(p)
    G.end_mark(p)                          # v0.32: our voices' time, for the guard's limit (smp's, until 2.0)
    p.e(f"JUMP {next_sw:#x};", "inserts.asm's wr_ins")
    table(p)
    p.emit_subs()
    p.raw(".wr_rift..end:")
    p.raw("      .type wr_rift.,STT_FUNC;")
    return FLOW.fold_text(p.text())


def _by_drum(p: "Prog") -> None:
    """R10 = the ask of the slot's JUNCTION panel (asks.floor_of): its drum's own and what each part that is on adds. Clobbers R0, R1, R4,
    R11..R13, I1 (the walk keeps nothing there)"""
    from ..perc import program as PP
    from .junction.machines import SLOTS
    assert SLOTS["TYPE"][2:4] == (0, 120)
    p.ld(4, T_WORD)
    PP.t146(p, 11, 4)

    def record(knob: str) -> None:             # R4 = its record's value
        PP.half(p, 4, 168 + 2 * SLOTS[knob][1], 11)
        p.lsh(4, 4, -8)

    def take(k: int) -> None:                  # R4 = the drum's number K (R10: all five)
        p.lsh(4, 10, -AT[k])
        if k + 1 < len(AT):
            p.iconst(12, (1 << AT[k + 1] - AT[k]) - 1)
            p.iop(4, 4, "AND", 12)
    record("TYPE")
    p.iconst(10, packed(DRUMS[0][3]))
    for first, _name, _factor, row in DRUMS[1:]:
        p.iconst(12, first)
        p.if_(4, "GE", 12, lambda row=row: p.iconst(10, packed(row)), kind="i")
    take(0)
    p.ipass(13, 4)
    for k, (knob, first, last) in enumerate(PARTS):
        record(knob)

        def add(k: int = k) -> None:
            take(k + 1)
            p.iop(13, 13, "+", 4)

        def under(last: int = last, top: int = SLOTS[knob][3], add=add) -> None:
            if last >= top:
                add()
                return
            p.iconst(12, last)
            p.if_(4, "LE", 12, add, kind="i")
        p.iconst(12, first)
        if first:
            p.if_(4, "GE", 12, under, kind="i")
        else:
            under()
    p.lsh(10, 13, 10)                          # x 1000: 1024 - 16 - 8
    p.lsh(12, 13, 4)
    p.iop(10, 10, "-", 12)
    p.lsh(12, 13, 3)
    p.iop(10, 10, "-", 12)


def _heavy(p: "Prog") -> None:
    """the guard's FLOOR_MORE: R10 = the floor of the slot's type (R2, read by the walk) where FLOORS names it, in the block its note is struck (in
    any other the guard asks by the last cost and IDLE_FLOOR: _expect_floor). Clobbers as _by_drum"""
    calm = p.label("rcalm")
    p.ld(4, T_WORD)
    p.ld(11, TRIG_WORD)
    p.iconst(12, 15)
    p.iop(12, 12, "-", 4)
    p.e("R11 = LSHIFT R11 BY R12;", "the slot's trigger (bit 16 + t) to the sign")
    p.e("R11 = PASS R11;")
    p.jump("GE", calm)
    for ty, floor in FLOORS.items():
        light = p.label("rlight")
        p.iconst(12, ty)
        p.e("COMP(R2, R12);")
        p.jump("NE", light)
        if ty == DRUM_MACHINE:
            _by_drum(p)
        else:
            p.iconst(10, floor)
        p.place(light)
    p.place(calm)


def note_strike(p: "Prog", done: str) -> None:
    """LAST_STRIKE = the slot << 24 | its cost, when its note is struck in this block and the voice was let in (the genie cleared STRIKES then; left
    out, the guard has counted one). Six instructions a RIFT voice and block, some twenty in a strike's. FASCIA, left out by its own question
    (fascia_room no_time) in the strike's block, shows what that block took"""
    from ..perc import guard as G
    G.struck_now(p, T_WORD, TRIG_WORD)
    p.jump("GE", done)
    p.lsh(12, 9, 2)
    p.iconst(11, COST)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)
    p.ldi(0, (STRIKES - COST) // 4, 1)
    p.ldi(11, 0, 1)
    p.e("R0 = PASS R0;")
    p.jump("NE", done)
    known = p.label("rknown")
    p.e("R11 = PASS R11;")
    p.jump("NE", known)                    # FASCIA keeps no cost (guard FRESH): from the clock, some 200 cycles of ours in it
    p.e("R11 = EMUCLK;")
    p.ld(12, G.START)
    p.iop(11, 11, "-", 12)
    p.place(known)
    p.lsh(9, 9, 24)
    p.iop(9, 9, "OR", 11)
    p.st(LAST_STRIKE, 9)


def emit(p: "Prog") -> None:
    """the walk, emit mode (its runs are checked on the SHARC runner)"""
    from ..perc import guard as G
    from ..perc import program as PP
    assert not p.run
    p.comment("---- the RIFT walk (dnfw.rift.walk) ----")
    p.iconst(0, 0)
    p.st(I_WORD, 0)
    top, nxt = p.label("rslot"), p.label("rnext")
    p.place(top)
    PP.order_slot(p, I_WORD)
    p.iconst(12, 15)
    p.iop(9, 9, "AND", 12)
    p.st(T_WORD, 9)
    PP.raw_type(p, 2)
    p.lsh(12, 9, 2)
    p.iconst(11, LASTTYPE)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)
    p.ldi(0, 0, 1)
    p.iconst(13, 0)
    p.e("COMP(R0, R2);")
    same = p.label("rsame")
    p.jump("EQ", same)
    p.sti(0, 1, 2)                         # LASTTYPE[t] = this block's type
    # a new machine on the slot starts with its guard words at 0 (the loader does not zero this L1 run: at power-on
    # LASTTYPE differs from any RIFT type, so a RIFT slot's first block clears them)
    p.sti((COST - LASTTYPE) // 4, 1, 13)
    p.sti((STRIKES - LASTTYPE) // 4, 1, 13)
    p.sti((STOLEN - LASTTYPE) // 4, 1, 13)
    p.iconst(13, 1)
    p.place(same)
    p.st(FRESH_WORD, 13)
    p.iconst(12, FIRST)
    p.e("COMP(R2, R12);")
    p.jump("LT", nxt)
    p.iconst(12, FIRST + N)
    p.e("COMP(R2, R12);")
    ours = p.label("rours")
    p.jump("LT", ours)
    p.iconst(12, WFIRST)                   # or a wide machine's runtime slot
    p.e("COMP(R2, R12);")
    p.jump("LT", nxt)
    p.iconst(12, WFIRST + WN)
    p.e("COMP(R2, R12);")
    p.jump("GE", nxt)
    p.place(ours)
    G.around(p, T_WORD, COST, PP.BUFFERS, lambda: _call(p), floor=FLOOR, floor_more=lambda: _heavy(p), trig=TRIG_WORD,
             idle_floor=IDLE_FLOOR, rests=STOLEN, rest_blocks=1, strikes=STRIKES, steal_at=STEAL_AT,
             lasts=PP.MNM_SCRATCH + PP.LASTS_OFF, skip_a_note=True)
    note_strike(p, nxt)
    p.place(nxt)
    p.ld(0, I_WORD)
    p.iconst(12, 1)
    p.iop(0, 12, "+", 0)
    p.st(I_WORD, 0)
    p.iconst(12, 16)
    p.e("COMP(R0, R12);")
    p.jump("LT", top)


def table(p: "Prog") -> None:
    """wr_rift_gtab: a 48-bit JUMP wr_rift_none a type (the loader patches a LIVE genie's), then wr_rift_none"""
    from ..perc import program as PP
    p.e("NOP;", "(never run: the table follows a jump)")
    p.place(GTAB)
    for t in ENTRY_TYPES:
        p.place(gtab_label(t))
        p.jump("", NONE)
    p.place(NONE)                          # no genie for this type: the slot silent
    p.ld(9, T_WORD)
    p.lsh(12, 9, 2)
    p.iconst(11, PP.BUFFERS)
    p.iop(12, 11, "+", 12)
    p.seti(1, 12)
    p.ldi(0, 0, 1)
    p.seti(4, 0, "the slot's buffer")
    p.fconst(5, 0.0)
    p.loop_r(10, 32, lambda: p.stpost(4, 5), one=11)
    genie_return(p)
