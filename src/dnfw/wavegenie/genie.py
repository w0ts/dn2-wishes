"""(2.2) Waverider, dn2mk2's first machine (upstream De-Pattern/dn2mk2-firmware up to v0.10, AGPL-3.0), as a Wishes genie.

Waverider was machine type 5 of dn2mk2 until v0.10 (2026-10-20); v0.11 replaced it with PERC. Its DSP code was patched
into stock 1.11's section 7 (csrc/waverider/sharc/machine5_live.asm, reader_m5.asm, osc2*.asm at upstream 88d8b7bc) and
held by its gate, bit for bit, to its Python model `live.render_blocks`. That model and its tables are vendored unchanged in
`v010/` (v010/NOTICE.md). This module writes the same computation for the RIFT walk's genie contract (dnfw.rift.walk): a
wide machine's unit, one slot a call, every float32 operation in the model's order, so the unit can be held to the v0.10
model bit for bit (scripts/waverider_genie_check.py).

Per block and slot t (v010/live.py render_blocks):
  osc 1: POS glides (s += (target - s) >> 5, set on the trig's block), the scanner (RATE, MOVE) moves it by MPOS and the
         level by MLEV, TBL picks one of the nine tables, TUNE is added to the DSP's note cell; the 16 x 512 table is read
         with two linear interpolations (sample, frame), times LEV ramped across the block from the last block's gain.
  osc 2: the same reader on its own POS, TBL, MPOS, MLEV and LEV, DETN semitones from osc 1, sharing osc 1's scanner;
         added to osc 1. LEV 0 skips it (its gain rests at 0, its phase and POS stay).

The unit is one span; its memory is two areas (reloc.Area):
  0  L2, F_PERVOICE | F_FALLBACK  a voice's 128 B: its state (16 words, zeroed by a FRESH slot), then its scratch
  1  const                        the increment table, RATE's steps, LEV's gains, the random table, the nine tables
                                  (int16, as the v0.10 build's DDR held them: v010.factory.tables)
"""
from __future__ import annotations

import dataclasses
import struct

from .v010 import factory, live

FRAME = 0x25C48C                     # the frame copy (stock 1.12, as 1.11): the records at + 168 + 2 slot + 146 t
RECORDS = FRAME + 168
FRAME_STRIDE = 146
TRIG_WORD = 0x25C4AC                 # the frame's note triggers, high half, bit 16 + t (dnfw.rift.walk TRIG_WORD)
NOTE_CELLS = 0x254B14                # the DSP's note cell of slot t (+ 4 t): float semitones, note + fine / 256
BUFFERS = 0x254A60                   # a pointer a slot to its 32-sample buffer (dnfw.rift.walk BUFFERS)
WALK = dict(T_WORD=0x26FC04, RET_WORD=0x26FC08, FRESH_WORD=0x26FC0C)    # dnfw.rift.walk's words (the bench checks them)
PREFIX = "wv_"
BLOCK = 32
TABLES = len(factory.TABLES)         # 9: PRIM HARM PWM SYNC VOX FM FOLD ORGN RESO (v0.10's default set)
FRAMES, POINTS = 16, 512
ROW = 2 * (POINTS + 1)               # a frame's 512 int16 and its first again: the reader's k + 1 never wraps
TABLE_BYTES = FRAMES * ROW

# a voice's words (area 0, byte offsets): the state, zeroed when a new machine takes the slot (FRESH), then scratch
STRIDE = 128
STATE_WORDS = 16
V = dict(ph1=0, s1=4, gp1=8, scph=12, sca=16, scb=20, scidx=24, scdone=28, ph2=32, s2=36, gp2=40,
         sv=64, u=68, n1=72, trig=76, row=80, out=84, k=88, inc=92, row1=96)

# the const area (area 1), byte offsets
C_INC = 0x000                        # 129 float32: a note's u32 phase step at 48 kHz (live.increment_table)
C_RATE = 0x210                       # 128 u32: RATE's scanner step a block (live.rate_table)
C_LEV = 0x410                        # 128 float32: LEV's gain (live.level_table)
C_RND = 0x610                        # 256 float32: the random walk's values (live.rnd_table)
C_TAB = 0xA10                        # 9 tables x 16 frames x (512 + 1) int16, little-endian, frame-major
CONST_BYTES = C_TAB + TABLES * TABLE_BYTES


@dataclasses.dataclass(frozen=True)
class Knob:
    label: str
    slot: int                        # the frame slot (25..64) its record's word is read from
    default: int                     # the knob k (0..127) a new sound starts at
    top: int = 0                     # lampdesc.Knob3 top: 0 (127) or the record's coarse maximum
    choices: tuple[str, ...] = ()


TABLE_NAMES = tuple(n.strip() for n in factory.names())
SHAPES = live.SHAPES                 # TRI SAW RAMP SQR RND S&H ONE ENV


def choice_middle(i: int, n: int) -> int:
    """choice I of N as its knob's middle k (lampdesc's rule: names[min((k * n) >> 7, n - 1)])"""
    ks = [k for k in range(128) if min((k * n) >> 7, n - 1) == i]
    return (ks[0] + ks[-1]) // 2


# v0.10's pages (v010 pages.py PAGES): OSC 1 TUNE LEV POS TBL / RATE MPOS MLEV MOVE; OSC 2 DETN LEV POS TBL / MPOS MLEV.
# Each knob writes its wide record's word as the v0.10 frame held it: POS 0..0x7800 (top 120, frame 15 at the knob's
# end), MPOS / MLEV 0..0x6400 (top 100, 50 = no modulation), TUNE / DETN word / 256 - 64 semitones, the rest 0..127.
KNOBS = (Knob("TUNE", 25, 64), Knob("LEV", 26, 100), Knob("POS", 27, 0, 120),
         Knob("TBL", 28, choice_middle(0, TABLES), 0, TABLE_NAMES), Knob("RATE", 29, 0),
         Knob("MPOS", 30, 64, 100), Knob("MLEV", 31, 64, 100), Knob("MOVE", 32, choice_middle(0, len(SHAPES)), 0, SHAPES),
         Knob("DETN", 33, 64), Knob("LEV", 34, 0), Knob("POS", 35, 0, 120),
         Knob("TBL", 36, choice_middle(0, TABLES), 0, TABLE_NAMES), Knob("MPOS", 37, 64, 100), Knob("MLEV", 38, 64, 100))
# the model's names (live.render_blocks: note, WAV1, DRIF, TUN1 and the dict's words) -> the knob's place in KNOBS
MODEL = dict(tun1=0, lev1=1, wav1=2, drif=3, atk=4, ofs1=5, pd1=6, nlev=7, tun2=8, char=9, wav2=10, base=11, ofs2=12, pd2=13)
SLOT = {name: KNOBS[k].slot for name, k in MODEL.items()}


def const_bytes() -> bytes:
    """area 1's bytes: the v0.10 build's own tables (its L1 tables and the DDR wavetables, byte for byte)"""
    out = bytearray(CONST_BYTES)
    out[C_INC:C_INC + 516] = live.table_bytes()
    out[C_RATE:C_RATE + 512] = struct.pack("<128I", *live.rate_table())
    out[C_LEV:C_LEV + 512] = struct.pack("<128f", *live.level_table())
    out[C_RND:C_RND + 1024] = struct.pack("<256f", *live.rnd_table())
    tabs = b"".join(struct.pack(f"<{POINTS + 1}h", *f, f[0]) for tb in factory.tables() for f in tb)
    assert len(tabs) == TABLES * TABLE_BYTES
    out[C_TAB:] = tabs
    return bytes(out)


def f32bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


class Asm:
    """the unit's lines; branches as `JUMP label;` (lampise.asm.near_branches makes them near)"""

    def __init__(self, const: int):
        self.lines: list[str] = []
        self.n = 0
        self.const = const               # area 1's address in this build (its link window, or a bench place)

    def __call__(self, *ins: str) -> None:
        for i in ins:
            self.lines.append(i if i.endswith(":") or i.startswith((".", "//")) else "      " + i)

    def label(self, stem: str) -> str:
        self.n += 1
        return f"{PREFIX}{stem}_{self.n}"

    def place(self, lab: str) -> None:
        self.lines.append(lab + ":")

    def fconst(self, f: int, x: float) -> None:
        self(f"R{f} = {f32bits(x):#x};            // {x!r}")

    def vld(self, r: str, word: str) -> None:
        self(f"{r} = DM({V[word] // 4}, I5);       // {word}")

    def vst(self, word: str, r: str) -> None:
        self(f"DM({V[word] // 4}, I5) = {r};       // {word}")

    def knob(self, r: int, name: str) -> None:
        """R<r> = the 16-bit frame word of knob NAME (I1: the slot's record row); clobbers R13, M4"""
        self(f"M4 = {SLOT[name]};", f"R{r} = DM(M4, I1) (SWSE);       // {name} (slot {SLOT[name]})",
             "R13 = 0xffff;", f"R{r} = R{r} AND R13;")

    def row(self) -> None:
        self("R12 = DM(20, I5);                // row", "I1 = R12;")


def _top7(a: Asm, r: int) -> None:
    """R<r> = min(R<r> >> 8, 127); clobbers R13"""
    a(f"R{r} = LSHIFT R{r} BY -8;", "R13 = 127;", f"R{r} = MIN(R{r}, R13);")


def _glide(a: Asm, wav: str, sw: str) -> None:
    """state word SW = glide(position(WAV), SW, trig) (live.glide, live.position); leaves it in R0"""
    done = a.label("gl")
    a.knob(0, wav)
    a("R13 = 0x7800;", "R0 = MIN(R0, R13);", "R0 = LSHIFT R0 BY 5;          // the target, Q16 frames")
    a.vld("R1", "trig")
    a("R1 = PASS R1;", f"IF NE JUMP {done};")
    a.vld("R8", sw)
    a("R10 = R0;", "R2 = R10 - R8;", "R2 = ASHIFT R2 BY -5;", "R0 = R8 + R2;")
    a.place(done)
    a.vst(sw, "R0")


def _depth(a: Asm, f: int, name: str) -> None:
    """F<f> = live.depth(knob NAME): (word - 0x3200) * (1 / 0x3200); clobbers R8, R13, F14"""
    a.knob(8, name)
    a(f"R13 = {live.CENTRE:#x};", f"R{f} = R8 - R13;", f"F{f} = FLOAT R{f};")
    a.fconst(14, live.DEPTH_SCALE)
    a(f"F{f} = F{f} * F14;")


def _scanned(a: Asm, ofs: str) -> None:
    """R0 = live.scanned(R0 (Q16), sv, knob OFS); clobbers R1-R3, R8, R13, R14"""
    _depth(a, 2, ofs)
    a.vld("F1", "sv")
    a("F1 = F1 * F2;")
    a.fconst(3, live.POS_SPAN)
    a("F1 = F1 * F3;", "F0 = FLOAT R0;", "F0 = F0 + F1;", "R2 = 0;", "F0 = MAX(F0, F2);", "F0 = MIN(F0, F3);",
      "R0 = TRUNC F0;")


def _increment(a: Asm, note: int) -> None:
    """R0 = live.increment(F<note>) from the const table; clobbers R1-R3, R13"""
    a.fconst(1, 127.0)
    a(f"F{note} = MIN(F{note}, F1);", "R1 = 0;", f"F{note} = MAX(F{note}, F1);", f"R2 = TRUNC F{note};",
      "F3 = FLOAT R2;", f"F{note} = F{note} - F3;          // fr", "R2 = LSHIFT R2 BY 2;",
      f"R13 = {a.const + C_INC:#x};    // area 1: the increment table", "R2 = R13 + R2;", "I0 = R2;",
      "F1 = DM(0, I0);                  // T[k]", "F2 = DM(1, I0);                  // T[k + 1]",
      "F2 = F2 - F1;", f"F2 = F{note} * F2;", "F1 = F1 + F2;", "R0 = TRUNC F1;")


def _semis(a: Asm, f: int, name: str) -> None:
    """F<f> = knob NAME's word / 256 - 64 (TUNE, DETN); clobbers R13, F14"""
    a.knob(f, name)
    a("R13 = -8;", f"F{f} = FLOAT R{f} BY R13;")
    a.fconst(14, 64.0)
    a(f"F{f} = F{f} - F14;")


def _tuned(a: Asm) -> None:
    """scratch n1 = live.tuned(the note cell, TUNE): a NaN, an infinity or a negative cell is 0, below 0 after is 0"""
    zero, ok = a.label("nz"), a.label("nok")
    a(f"R9 = DM({WALK['T_WORD']:#x});", "R2 = LSHIFT R9 BY 2;", f"R13 = {NOTE_CELLS:#x};", "R2 = R13 + R2;", "I0 = R2;",
      "R4 = DM(0, I0);                  // the note cell", "R2 = LSHIFT R4 BY -23;", "R13 = 0xff;", "R2 = R2 AND R13;",
      "COMP(R2, R13);", f"IF EQ JUMP {zero};", "R4 = PASS R4;", f"IF GE JUMP {ok};")
    a.place(zero)
    a("R4 = 0;")
    a.place(ok)
    a.row()
    _semis(a, 5, "tun1")
    pos = a.label("npos")
    a("F4 = F4 + F5;", "R2 = 0;", "COMP(F4, F2);", f"IF GE JUMP {pos};", "R4 = 0;")
    a.place(pos)
    a.vst("n1", "R4")


def _row_of() -> list[str]:
    """R3 = R8 + R1 x ROW (1026: x 1024 + x 2); clobbers R13"""
    return ["R3 = LSHIFT R1 BY 10;", "R13 = LSHIFT R1 BY 1;", "R3 = R13 + R3;", "R3 = R8 + R3;"]


def _table_rows(a: Asm, name: str) -> None:
    """I2, I4 = the rows of frames f0 and f1 = min(f0 + 1, 15) of knob NAME's table for the position R0 (Q16), I3 and
    scratch row1 the same one sample on; F15 = ff; clobbers R1-R3, R8, R13"""
    a.knob(1, name)
    _top7(a, 1)
    a("R2 = LSHIFT R1 BY 3;", "R8 = R1;", "R2 = R8 + R2;            // v x 9", "R2 = LSHIFT R2 BY -7;",
      f"R13 = {TABLES - 1};", "R2 = MIN(R2, R13);               // the table", "R13 = LSHIFT R2 BY 14;", "R2 = LSHIFT R2 BY 5;",
      "R2 = R13 + R2;                   // x 16416",
      f"R13 = {a.const + C_TAB:#x};    // area 1: the tables", "R2 = R13 + R2;",
      "R8 = R2;", "R1 = LSHIFT R0 BY -16;           // f0", *_row_of(), "I2 = R3;", "R13 = 2;", "R3 = R13 + R3;", "I3 = R3;",
      "R13 = 1;", "R1 = R13 + R1;", f"R13 = {FRAMES - 1};", "R1 = MIN(R1, R13);               // f1",
      *_row_of(), "I4 = R3;", "R13 = 2;", "R3 = R13 + R3;")
    a.vst("row1", "R3")
    a("R13 = 0xffff;", "R1 = R0 AND R13;", "R13 = -16;", "F15 = FLOAT R1 BY R13;          // ff")


def _gain(a: Asm, pd: str, lev: str) -> None:
    """F4 = live.gain(u, PD, LEV); clobbers R1-R3, R8, R13, F14"""
    pos, done = a.label("gp"), a.label("gd")
    _depth(a, 2, pd)
    a.vld("F1", "u")
    a.fconst(3, 1.0)
    a("R13 = 0;", "COMP(F2, F13);", f"IF GE JUMP {pos};", "F4 = F2 * F1;", "F4 = F3 + F4;", f"JUMP {done};")
    a.place(pos)
    a("F4 = F3 - F1;", "F4 = F2 * F4;", "F4 = F3 - F4;")
    a.place(done)
    a.knob(1, lev)
    _top7(a, 1)
    a("R1 = LSHIFT R1 BY 2;", f"R13 = {a.const + C_LEV:#x};    // area 1: LEV's gains", "R1 = R13 + R1;", "I0 = R1;",
      "F1 = DM(0, I0);", "F4 = F1 * F4;")


def _render(a: Asm, ph: str, gp: str, add: bool) -> None:
    """32 samples of the table rows I2 / I3, I4 / row1 at ff F15, phase word PH stepped by R0, times the gain ramp from word GP to
    F4 (on a trig's block from F4): written to the slot's buffer, or ADDed to what is there (osc 2); GP = F4 after"""
    nt, end = a.label("rt"), a.label("re")
    a.vld("R1", "trig")
    a("R1 = PASS R1;", f"IF EQ JUMP {nt};")
    a.vst(gp, "R4")
    a.place(nt)
    a.vld("F6", gp)
    a.vst(gp, "R4")
    a("F7 = F4 - F6;")
    a.fconst(1, 0.03125)
    a("F7 = F7 * F1;                    // the ramp's step", "R10 = R0;                        // inc")
    a.vld("R8", ph)
    a("R12 = DM(21, I5);                // the slot's buffer", "I0 = R12;")
    a.vld("R12", "row1")
    a("I1 = R12;", "R11 = 0x7fffff;", "R12 = -23;", "R14 = -15;",
      f"LCNTR = {BLOCK}, DO {end} UNTIL LCE;",
      "R0 = LSHIFT R8 BY -23;           // k", "M4 = R0;",
      "R1 = DM(M4, I2) (SWSE);          // f0[k]", "R2 = DM(M4, I3) (SWSE);          // f0[k + 1]",
      "R3 = DM(M4, I4) (SWSE);          // f1[k]", "R4 = DM(M4, I1) (SWSE);          // f1[k + 1]",
      "R5 = R8 AND R11;", "F5 = FLOAT R5 BY R12;            // fr",
      "F1 = FLOAT R1 BY R14;", "F2 = FLOAT R2 BY R14;", "F3 = FLOAT R3 BY R14;", "F4 = FLOAT R4 BY R14;",
      "F2 = F2 - F1;", "F2 = F5 * F2;", "F1 = F1 + F2;                    // a",
      "F4 = F4 - F3;", "F4 = F5 * F4;", "F3 = F3 + F4;                    // b",
      "F3 = F3 - F1;", "F3 = F15 * F3;", "F1 = F1 + F3;                    // the sample",
      "F6 = F6 + F7;", "F1 = F1 * F6;                    // times the ramp")
    if add:
        a("F2 = DM(0, I0);", "F1 = F2 + F1;                    // onto osc 1")
    a("DM(I0, M6) = F1;")
    a.place(end)
    a("R8 = R10 + R8;                   // the phase on")
    a.vst(ph, "R8")


def _next(a: Asm) -> None:
    """the scanner's next random value (live.Scanner._next), in line: a = b, b = rnd[idx & 255], idx += 1 (no CALL:
    the walk's return is the unit's only one); clobbers R2, R3, R8, R13, I0"""
    a.vld("R2", "scb")
    a.vst("sca", "R2")
    a.vld("R8", "scidx")
    a("R3 = 255;", "R3 = R8 AND R3;", "R3 = LSHIFT R3 BY 2;", f"R13 = {a.const + C_RND:#x};    // area 1: the random table",
      "R3 = R13 + R3;", "I0 = R3;", "R2 = DM(0, I0);")
    a.vst("scb", "R2")
    a("R13 = 1;", "R8 = R13 + R8;")
    a.vst("scidx", "R8")


def _scanner(a: Asm) -> None:
    """scratch sv, u = live.Scanner.block (RATE, MOVE), the scanner's state stepped"""
    nt, fin, uni, wrap, noone = (a.label(s) for s in ("snt", "sfin", "suni", "swrap", "sno"))
    cases = [a.label(f"k{k}") for k in range(8)]
    a.knob(0, "nlev")
    _top7(a, 0)
    a("R0 = LSHIFT R0 BY -4;           // the shape, 0..7")
    a.vst("k", "R0")
    a.vld("R1", "trig")
    a("R1 = PASS R1;", f"IF EQ JUMP {nt};", "R1 = 0;")
    a.vst("scph", "R1")
    a.vst("scdone", "R1")
    _next(a)
    _next(a)
    a.place(nt)
    a.vld("R8", "scph")
    a("R2 = LSHIFT R8 BY -8;", "R13 = -24;", "F1 = FLOAT R2 BY R13;            // ph")
    a.vld("R0", "k")
    for k in range(1, 8):
        a(f"R13 = {k};", "COMP(R0, R13);", f"IF EQ JUMP {cases[k]};")
    # TRI
    lo, nw = a.label("tlo"), a.label("tnw")
    a.fconst(3, 0.25)
    a("F2 = F1 + F3;")
    a.fconst(3, 1.0)
    a("COMP(F2, F3);", f"IF LT JUMP {nw};", "F2 = F2 - F3;")
    a.place(nw)
    a.fconst(3, 0.5)
    a("COMP(F2, F3);", f"IF LT JUMP {lo};", "F2 = F2 + F2;")
    a.fconst(3, 2.0)
    a("F2 = F3 - F2;", f"JUMP {fin};")
    a.place(lo)
    a("F2 = F2 + F2;", f"JUMP {fin};")
    a.place(cases[1])                                       # SAW
    a("F2 = PASS F1;", f"JUMP {fin};")
    a.place(cases[2])                                       # RAMP
    a.fconst(3, 1.0)
    a("F2 = F3 - F1;", f"JUMP {fin};")
    a.place(cases[3])                                       # SQR
    a.fconst(3, 0.5)
    a("R2 = 0;", "COMP(F1, F3);", f"IF GE JUMP {fin};")
    a.fconst(2, 1.0)
    a(f"JUMP {fin};")
    a.place(cases[4])                                       # RND
    a.vld("F3", "sca")
    a.vld("F4", "scb")
    a("F4 = F4 - F3;", "F4 = F4 * F1;", "F2 = F3 + F4;", f"JUMP {fin};")
    a.place(cases[5])                                       # S&H
    a.vld("F2", "sca")
    a(f"JUMP {fin};")
    a.place(cases[6])                                       # ONE
    a.vld("R3", "scdone")
    a("F2 = PASS F1;", "R3 = PASS R3;", f"IF EQ JUMP {fin};")
    a.fconst(2, 1.0)
    a(f"JUMP {fin};")
    a.place(cases[7])                                       # ENV
    a.vld("R3", "scdone")
    a("R2 = 0;", "R3 = PASS R3;", f"IF NE JUMP {fin};")
    a.fconst(3, 1.0)
    a("F2 = F3 - F1;")
    a.place(fin)
    a.vst("u", "R2")
    # s: u for RAMP, ONE, ENV; else 2 u - 1
    a.vld("R0", "k")
    for k in sorted(live.UNIPOLAR):
        a(f"R13 = {k};", "COMP(R0, R13);", f"IF EQ JUMP {uni};")
    a("F2 = F2 + F2;")
    a.fconst(3, 1.0)
    a("F2 = F2 - F3;")
    a.place(uni)
    a.vst("sv", "R2")
    # the phase on by RATE's step; a cycle ended (a carry out of bit 31): ONE / ENV done, the next random value
    a.row()
    a.knob(1, "atk")
    _top7(a, 1)
    a("R1 = LSHIFT R1 BY 2;", f"R13 = {a.const + C_RATE:#x};    // area 1: RATE's steps", "R1 = R13 + R1;", "I0 = R1;",
      "R1 = DM(0, I0);")
    a.vld("R8", "scph")
    a("R2 = R8 + R1;                    // the next phase", "R3 = NOT R2;", "R3 = R3 AND R8;")
    a.vst("scph", "R2")
    a("R3 = PASS R3;", f"IF GE JUMP {wrap};")
    a.vld("R0", "k")
    a("R13 = 6;", "COMP(R0, R13);", f"IF LT JUMP {noone};", "R1 = 1;")
    a.vst("scdone", "R1")
    a.place(noone)
    _next(a)
    a.place(wrap)


AREA0_LINK, CONST_LINK = 0x90000000, 0x91000000     # reloc.area_link(0), area_link(1): the build's own literals


def text(area0: int = AREA0_LINK, const: int = CONST_LINK) -> str:
    """the unit's assembly with area 0 at AREA0 and area 1 at CONST (the link windows by default; the loader relocates
    them); branches plain (`JUMP label;`): lampise.asm.near_branches makes them near before resolving"""
    a = Asm(const)
    a("// Waverider (dn2mk2 v0.10, De-Pattern, AGPL-3.0) as a Wishes genie. GENERATED by dnfw.wavegenie.genie; do not edit.",
      ".SECTION/PM seg_pmco;", ".NOCOMPRESS;")
    a.place(f"{PREFIX}entry")
    old, off = a.label("old"), a.label("o2off")
    a(f"R9 = DM({WALK['T_WORD']:#x});            // t", "R12 = LSHIFT R9 BY 7;", f"R11 = {area0:#x};    // area 0: the voices",
      "R4 = R11 + R12;", "I5 = R4;                         // this slot's voice", f"R0 = DM({WALK['FRESH_WORD']:#x});",
      "R0 = PASS R0;", f"IF EQ JUMP {old};", "I0 = R4;", "R1 = 0;", *["DM(I0, M6) = R1;"] * STATE_WORDS)
    a.place(old)
    a(f"R1 = DM({TRIG_WORD:#x});            // the trig word: bit 16 + t", "R13 = -16;", "R2 = R13 - R9;",
      "R1 = LSHIFT R1 BY R2;", "R13 = 1;", "R1 = R1 AND R13;")
    a.vst("trig", "R1")
    a("R10 = LSHIFT R9 BY 7;", "R11 = LSHIFT R9 BY 4;", "R10 = R10 + R11;", "R11 = LSHIFT R9 BY 1;",
      "R10 = R10 + R11;                 // 146 t", f"R13 = {RECORDS:#x};", "R12 = R13 + R10;")
    a.vst("row", "R12")
    a("R11 = LSHIFT R9 BY 2;", f"R13 = {BUFFERS:#x};", "R12 = R13 + R11;", "I0 = R12;", "R12 = DM(0, I0);")
    a.vst("out", "R12")
    # osc 1: POS glided, the scanner, POS scanned, the table, the pitch, the gain, the reader
    a.row()
    _glide(a, "wav1", "s1")
    _scanner(a)
    a.row()
    a.vld("R0", "s1")
    _scanned(a, "ofs1")
    a.row()
    _table_rows(a, "drif")
    _tuned(a)
    a.row()
    a.vld("F4", "n1")
    _increment(a, 4)
    a.vst("inc", "R0")
    a.row()
    _gain(a, "pd1", "lev1")
    a.vld("R0", "inc")
    _render(a, "ph1", "gp1", add=False)
    # osc 2: LEV 0 skips it, its gain at rest 0
    a.row()
    a.knob(1, "char")
    _top7(a, 1)
    a("R1 = PASS R1;", f"IF EQ JUMP {off};")
    _glide(a, "wav2", "s2")
    a.row()
    _scanned(a, "ofs2")
    a.row()
    _table_rows(a, "base")
    a.row()
    _semis(a, 5, "tun2")
    a.vld("F4", "n1")
    a.fconst(1, 127.0)
    a("F4 = MIN(F4, F1);", "F4 = F4 + F5;                    // osc 2's note")
    _increment(a, 4)
    a.vst("inc", "R0")
    a.row()
    _gain(a, "pd2", "char")
    a.vld("R0", "inc")
    _render(a, "ph2", "gp2", add=True)
    a(f"JUMP {PREFIX}back;")
    a.place(off)
    a("R1 = 0;")
    a.vst("gp2", "R1")
    a.place(f"{PREFIX}back")
    a(f"I12 = DM({WALK['RET_WORD']:#x});", "JUMP (M14, I12);                 // back to the RIFT walk")
    return "\n".join(a.lines) + "\n"


def areas():
    """the unit's two areas (dnfw.waverider.reloc.Area): the voices (L2, per voice, to DDR when L2 is full) and the
    const area (the tables)"""
    from ..waverider import reloc as R
    return [R.Area(R.A_L2, R.F_PERVOICE | R.F_FALLBACK, 7, STRIDE), R.Area(R.A_CONST, 0, 2, CONST_BYTES, data=const_bytes())]
