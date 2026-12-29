"""One program, two backends: SHARC assembly text, and its exact execution in Python.

PERC's DSP code (docs/design/machines/perc.md) is written once, as calls on a `Prog`. In **emit** mode each
call appends the instruction it stands for to the assembly; in **run** mode it performs
that instruction on a register file and a memory, with the SHARC's semantics for the
forms we use: float32 arithmetic rounded to nearest, FLOAT/TRUNC, 32-bit integer
arithmetic, logical and arithmetic shifts, word loads and stores at byte addresses.

Control flow is structured (`if_`, `loop`): emit mode writes both arms with labels and
`JUMP 0x0; // -> label.` targets (scripts/sharc_resolve_jumps.py fills them in); run mode
evaluates the condition and runs one arm. So the model *is* the program: what the SHARC
runner holds the assembled code to, bit for bit, is this module running the same calls.
That checks the assembler, the encodings and these semantics; whether the program
sounds like the design is checked separately, against the design (test_perc_live.py).

The instruction forms are the ones our other SHARC code already uses (and the gate's
decode step reads every instruction back): no XOR, no integer multiply, no hardware
loops, no CALL; every integer add has R8..R15 as its first operand.
"""

from __future__ import annotations

import contextlib
import math
import re
import sys
import struct


def f32(x: float) -> float:
    return struct.unpack("<f", struct.pack("<f", x))[0]


def bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def flt(b: int) -> float:
    return struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]


def s32(v: int) -> int:
    v &= 0xFFFFFFFF
    return v - (1 << 32) if v >> 31 else v


def imm(v: int) -> str:
    """A 32-bit literal as selmap prints it: signed when its top bit is set."""
    v &= 0xFFFFFFFF
    return f"-{(1 << 32) - v:#x}" if v >> 31 else f"{v:#x}"


def fimm(x: float) -> str:
    return imm(bits(f32(x)))


COND = {"EQ": lambda c: c == 0, "NE": lambda c: c != 0, "LT": lambda c: c < 0,
        "GE": lambda c: c >= 0, "LE": lambda c: c <= 0, "GT": lambda c: c > 0}
NOT = {"EQ": "NE", "NE": "EQ", "LT": "GE", "GE": "LT", "LE": "GT", "GT": "LE"}


# 2026-11-10 (poly16): the index registers a compute instruction's memory move may use. The gate's
# decode step (selmap) read `compute, R = DM(I4, M6)` and `compute, R = DM(k, I5)` as 4-byte
# instructions (the compute gone) where selas and digikit read 6 bytes: which the silicon follows is
# not known, so a compute's move goes through I0..I3 only (every one of those read alike).
PAR_I = (0, 1, 2, 3)


class Mem:
    """Run mode's memory: word reads and writes at byte addresses; READ supplies what
    this run has not written (the DSP's own memory, in the runner)."""

    def __init__(self, read=None):
        self.w: dict[int, int] = {}
        self.read = read or (lambda a: 0)

    def get(self, a: int) -> int:
        a &= 0xFFFFFFFF
        return self.w[a] if a in self.w else (self.read(a) or 0) & 0xFFFFFFFF

    def put(self, a: int, v: int) -> None:
        self.w[a & 0xFFFFFFFF] = v & 0xFFFFFFFF


# 2026-11-10 (shrink): loop / loop_r's tails count down by DEC (Rc = Rc - 1) and no longer load 1 into
# ONE. Run mode puts this NaN in ONE at every tail instead, so a program that read ONE after a
# loop expecting the 1 gives the model a different output from the DSP (which keeps whatever ONE
# held), and the runner's model checks fail.
POISON = 0x7FBADBAD

# 2026-11-12 (simd): what a SIMD region (Prog.simd) may not hold. Control flow (a conditional JUMP in SIMD takes
# both PEs' conditions), an index or loop register written (from PEx alone), a constant load (`Rn = data32`:
# whether it reaches Sn is inferred from the firmware, not cited from the PRM; the runner's G2), a mode write.
SIMD_REFUSE = re.compile(r"JUMP|CALL|RTS|LCNTR|\bDO\b|^[IMLB]\d+ =|^[RF]\d+ = -?(0x)?[0-9]|MODE")
SIMD_ON, SIMD_OFF = "BIT SET MODE1 0x200000;", "BIT CLR MODE1 0x200000;"     # MODE1.PEYEN (bit 21)
# 2026-12-24 (stereo samples): PEYEN with MODE1.BDCST1 (bit 23): a post-modified load through I1 gives PEy the SAME word. Stock's
# own sine reads its constants so (sw 0x1c10ef: BIT SET MODE1 0x800000, then R2 = DM(I1, M6)). Such a region may also set I0..I7 from a
# register both lanes hold alike, and run hardware loops, as stock's own SIMD regions do (sw 0x1c1b54, 0x1c2045)
PAIR_ON, PAIR_OFF = "BIT SET MODE1 0xA00000;", "BIT CLR MODE1 0xA00000;"
PAIR_REFUSE = re.compile(r"JUMP|CALL|RTS|^[MLB]\d+ =|^[RF]\d+ = -?(0x)?[0-9]|MODE")


class _LaneMem:
    """simd()'s run mode: one lane's view of the memory, every word OFF bytes on (PEy: the next
    word, the SIMD companion of a normal-word move), with what it read and wrote."""

    def __init__(self, mem: Mem, off: int):
        self.mem, self.off = mem, off
        self.reads: set[int] = set()
        self.writes: set[int] = set()

    def get(self, a: int) -> int:
        a = (a + self.off) & 0xFFFFFFFF
        self.reads.add(a)
        return self.mem.get(a)

    def same(self, a: int) -> int:
        """a broadcast load: PEx's own word in both lanes"""
        self.reads.add(a & 0xFFFFFFFF)
        return self.mem.get(a)

    def put(self, a: int, v: int) -> None:
        a = (a + self.off) & 0xFFFFFFFF
        self.writes.add(a)
        self.mem.put(a, v)


class Prog:
    def __init__(self, mode: str = "emit", mem: Mem | None = None, prefix: str = "pk", fast: bool = False):
        assert mode in ("emit", "run")
        self.mode, self.mem = mode, mem or Mem()
        # v0.95 (after kittito's v0.649 speed-ups, his MnM FX fork): a loop's count steps down with the
        # ALU's decrement, Rn = Rn - 1, one instruction, instead of R<one> = 1; Rn = Rn - R<one>. PERC's
        # and the sampler's programs only; the effects programs keep their bytes
        self.fast = fast
        self.lines: list[str] = []
        # 2026-11-12 (perc-layout): code placed in other L2 spans (span(name)): name -> its lines. The main span's
        # lines are self.lines whenever no span() is open
        self.spans: dict[str, list[str]] = {}
        self.r = [0] * 16                 # R0..R15 (F aliases R)
        self.i = [0] * 8                  # I0..I7 (byte addresses)
        self.m = [0] * 5 + [0, 1, -1]     # M0..M7, run mode: M5..M7 the ABI's constants, M0..M4 set by sampler.packed
        self.n_label = 0
        self.prefix = prefix
        self.steps = 0
        self.subs: dict[str, object] = {}       # name -> body, emitted once by emit_subs()
        # 2026-11-18 (the v0.59 merge): name -> the I registers' biases (seti BIAS) at its calls, each distinct set
        # once: its body's offsets are emitted against them (run mode runs the body at the call, under those biases)
        self.sub_bias: dict[str, list[dict[int, int]]] = {}
        # (2.0 stage 4, the md lamp) the span each emitted line goes into (None: the main one), and the spans each
        # subroutine is called or tail-jumped from: emit_subs(own=) puts a subroutine only one unit's code reaches in that
        # unit (dnfw.waverider.mdgenie)
        self.cur_span: str | None = None
        self.sub_callers: dict[str, set[str | None]] = {}
        self.md_stubs: list[tuple[str, str, str]] = []   # (2.0 stage 4) MACHINEDRUM's stubs: (step, label, its end)
        self.in_sub = False
        # (2.0 stage 3 item 2) emit mode: name -> the label a leaf call jumps to (None: the subroutine's own copy); the
        # insert genies' units call the base's leaves through its ABI table (dnfw.inserts.program.genie_call)
        self.call_via = None
        self.spill: int | None = None           # a DM word `ash` may use (see ash)
        self.known: dict[int, int] = {}         # emit mode: register -> the constant it holds
        self.ibias: dict = {}                   # 2026-11-10 (shrink): Ii -> its bias in words (seti); "base": based()'s area
        self._alu: int | None = None            # 2026-11-10: the last instruction's ALU result (fop_lt)
        # 2026-11-10 (poly16): the last instruction, if a plain compute a following memory move may
        # ride on (MERGE): (its line's index, text, note, destination register)
        self._mg: tuple | None = None
        # ... and the last instruction, if a lone memory move the next compute may take in (forward):
        # (its sequence number, line index, text, note, the register it loads or None)
        self._mv: tuple | None = None
        self._last_mv: tuple | None = None
        self._seq = 0
        self.loop0_subs: dict[str, list[str]] = {}   # subroutine -> the loop0 sites that call it
        self.s = [POISON] * 16            # 2026-11-12 (simd): PEy's S0..S15, run mode
        self._simd = False                # inside simd()'s body
        self._pair = False                # ... and it is a pair() region (broadcast through I1, index writes, hardware loops)
        self._trace: list[str] | None = None    # run mode, inside simd(): the instructions run

    # -- emit helpers -------------------------------------------------------------------
    @property
    def run(self) -> bool:
        return self.mode == "run"

    MERGE = True                               # 2026-11-10: fold a load / store into the compute before it

    def e(self, text: str, note: str = "") -> None:
        self._alu = None
        self._mg = None
        self._last_mv, self._mv = self._mv, None
        self._seq += 1
        if self._simd:
            assert not (PAIR_REFUSE if self._pair else SIMD_REFUSE).search(text), f"not in a SIMD region (simd()): {text}"
            assert not (self._pair and re.search(r"DM\(I1, (?!M6)|DM\(-?\d+, I1\)|DM\(I1, M6\) =", text)), \
                f"through I1 a pair() region only broadcasts (post-modified loads): {text}"
            if self._trace is not None:
                self._trace.append(text)
        if not self.run:
            self._forget(text)
            line = f"      {text}"
            self.lines.append(line.ljust(40) + f"// {note}" if note else line)
        else:
            self.steps += 1

    _DEST = re.compile(r"^[RF](\d+) = ")

    def _forget(self, text: str) -> None:
        """v0.24, emit mode: what TEXT does to the registers known to hold a constant
        (`known`, which lets a constant load that would reload the same value be left
        out). Anything but a plain one-destination R/F write, a store, a compare or an
        I-register load forgets them all."""
        m = self._DEST.match(text)
        if m and "," not in text.split("=", 1)[1].replace(", I", "").replace(", M", "") \
                and "(" not in text.split("=", 1)[0]:
            self.known.pop(int(m.group(1)), None)
        elif text.startswith(("DM(", "COMP(")) or re.match(r"^[IS]\d+ = R\d+;$", text):
            pass
        else:
            self.known.clear()

    def _compute(self, d: int, text: str, note: str, srcs=()) -> None:
        """the instruction just emitted (TEXT, writing Rd from SRCS) is a plain compute: take in the
        lone memory move right before it when that is the same as running them in turn (a load
        into none of its registers; any store, which reads its register before the compute
        writes), else mark it as one the next move may join"""
        if not self.MERGE:
            return
        mv = self._last_mv
        if mv is not None and mv[0] == self._seq - 1 and (mv[4] is None or (mv[4] != d and mv[4] not in srcs)):
            self._last_mv = None
            if self.run:
                self.steps -= 1
            else:
                line, mtext, mnote = mv[1], mv[2], mv[3]
                if line == len(self.lines) - 2:
                    self.lines.pop()
                    body = f"      {text[:-1]}, {mtext[:-1]};"
                    nt = note or mnote
                    self.lines[line] = body.ljust(40) + f"// {nt}" if nt else body
                    if mv[4] is not None:
                        self.known.pop(mv[4], None)
                    return
                self._mg = (len(self.lines) - 1, text, note, d)
            return
        self._mg = (len(self.lines) - 1 if not self.run else None, text, note, d)

    def _lone(self, text: str, note: str, load: int | None, k: int | None = None) -> None:
        """a memory move just emitted on its own: the next compute may take it in"""
        if self.MERGE and (k is None or -32 <= k < 32):
            self._mv = (self._seq, len(self.lines) - 1 if not self.run else None, text, note, load)

    def _merge(self, move: str, load: int | None = None, store: int | None = None, k: int | None = None) -> bool:
        """2026-11-10 (poly16): put MOVE (a DM access through I0..I7: post-modify, or an offset in
        -32..31) into the compute instruction just before it, when that is the same as running
        them one after the other: a load never into the compute's destination, a store never of
        it (the core reads every operand before it writes). Emit mode: one line, `compute,
        move;` (types 3a / 4a); run mode: the move costs no step. True if merged."""
        mg = self._mg
        if mg is None or (k is not None and not -32 <= k < 32):
            return False
        line, text, note, d = mg
        if load == d or store == d:
            return False
        self._mg = None
        if not self.run:
            body = f"      {text[:-1]}, {move[:-1]};"
            self.lines[line] = body.ljust(40) + f"// {note}" if note else body
            if load is not None:
                self.known.pop(load, None)
        return True

    def comment(self, text: str) -> None:
        if not self.run:
            self.lines.append(f"      // {text}")

    def raw(self, text: str) -> None:
        self._mg = self._mv = None
        if not self.run:
            self.known.clear()
            self.lines.append(text)

    def label(self, stem: str) -> str:
        self.n_label += 1
        return f"wr_{self.prefix}_{stem}_{self.n_label}"

    @contextlib.contextmanager
    def span(self, name: str | None):
        """2026-11-12 (perc-layout): emit what the block writes into the L2 span NAME (its own .asm, resolved
        with the main one: every jump between spans is a 48-bit absolute JUMP already); None: the main span.
        Run mode ignores it. Code can only be entered from another span at a label: the block must start with
        a place() and leave by a jump."""
        if self.run or name is None:
            yield
            return
        main, outer = self.lines, self.cur_span
        self.lines = self.spans.setdefault(name, [])
        self.cur_span = name
        self._mg = self._mv = None
        self.known.clear()
        try:
            yield
        finally:
            self.lines = main
            self.cur_span = outer
            self._mg = self._mv = None
            self.known.clear()

    def place(self, name: str) -> None:
        self._no_simd()
        self._mg = self._mv = None
        if not self.run:
            self.known.clear()                 # control can arrive here from elsewhere
            self.lines += [f".GLOBAL {name}.;", f"{name}.:"]

    def jump(self, cond: str, target: str) -> None:
        self._no_simd()
        self._mg = self._mv = None
        if not self.run:
            self.known.clear()
            pre = f"IF {cond} " if cond else ""
            self.lines.append(f"      {pre}JUMP 0x0;".ljust(40) + f"// -> {target}.")

    def jump_abs(self, cond: str, addr: int, note: str) -> None:
        self._no_simd()
        self._mg = self._mv = None
        if not self.run:
            self.known.clear()
            pre = f"IF {cond} " if cond else ""
            self.lines.append(f"      {pre}JUMP {addr:#x};".ljust(40) + f"// {note}")

    # -- registers ----------------------------------------------------------------------
    def F(self, k: int) -> float:
        return flt(self.r[k])

    def setF(self, k: int, x: float) -> None:
        self.r[k] = bits(f32(x))

    def setR(self, k: int, v: int) -> None:
        self.r[k] = v & 0xFFFFFFFF

    # -- constants ----------------------------------------------------------------------
    def fconst(self, d: int, x: float, note: str = "") -> None:
        self._const(d, bits(f32(x)), note or repr(f32(x)))

    def iconst(self, d: int, v: int, note: str = "") -> None:
        self._const(d, v & 0xFFFFFFFF, note)

    def _const(self, d: int, v: int, note: str) -> None:
        """Rd = the 32-bit V. Emit mode leaves the load out when Rd is known to hold V
        already (v0.24: the DSP's 1 MiB upload buffer); run mode loads it either way,
        which changes nothing then, so the model is the same program."""
        assert not self._simd, "no constant load in a SIMD region (simd(): it may not reach Sd)"
        if self.run:
            self.steps += 1
            self._mg = None
            self._mv = None
            self._seq += 1
            self.r[d] = v
            return
        if self.known.get(d) == v:
            return
        self.e(f"R{d} = {imm(v)};", note)
        self.known[d] = v

    # -- float -------------------------------------------------------------------------
    def fop(self, d: int, a: int, op: str, b: int, note: str = "") -> None:
        if op in ("MIN", "MAX"):
            self.e(f"F{d} = {op}(F{a}, F{b});", note)
        else:
            self.e(f"F{d} = F{a} {op} F{b};", note)
        self._compute(d, f"F{d} = {op}(F{a}, F{b});" if op in ("MIN", "MAX") else f"F{d} = F{a} {op} F{b};", note, (a, b))
        if op != "*":
            self._alu = 0                       # (set to the result below in run mode)
        if self.run:
            x, y = self.F(a), self.F(b)
            # v0.34: as the core (the PGR's float ALU and multiplier entries, Fx + Fy, MIN,
            # MAX among them): a NaN INPUT gives an all-ones result, whichever operand it
            # is. Python's min(1.0, nan) is 1.0, so until v0.33 the model could clamp a NaN
            # away that the DSP carries on (and the output guard then wipes): the model and
            # the unit disagreed on exactly the case the guard exists for
            if math.isnan(x) or math.isnan(y):
                self.r[d] = 0xFFFFFFFF
                if op != "*":
                    self._alu = self.r[d]
                return
            v = {"+": lambda: x + y, "-": lambda: x - y, "*": lambda: x * y,
                 "MIN": lambda: min(x, y), "MAX": lambda: max(x, y)}[op]()
            self.setF(d, f32(v))
            if op != "*":
                self._alu = self.r[d]

    def fpass(self, d: int, a: int, note: str = "") -> None:
        self.e(f"F{d} = PASS F{a};", note)
        self._compute(d, f"F{d} = PASS F{a};", note, (a,))
        if self.run:
            self.r[d] = self.r[a]

    def trunc(self, d: int, a: int, note: str = "") -> None:
        self.e(f"R{d} = TRUNC F{a};", note)
        self._compute(d, f"R{d} = TRUNC F{a};", note, (a,))
        if self.run:
            x = self.F(a)
            v = int(math.trunc(x)) if math.isfinite(x) else 0
            self.setR(d, max(-(1 << 31), min((1 << 31) - 1, v)))

    def fix_by(self, d: int, a: int, s: int, note: str = "") -> None:
        """v0.72: Rd = FIX Fa BY Rs: Fa times 2^Rs, rounded to the nearest integer, a tie to even
        (MODE1.TRUNCATE is clear in our code, as our float arithmetic's rounding to nearest
        already requires). One instruction where the exact 56300 products took thirty."""
        self.e(f"R{d} = FIX F{a} BY R{s};", note)
        if self.run:
            x = self.F(a)
            v = round(x * 2.0 ** s32(self.r[s])) if math.isfinite(x) else 0
            self.setR(d, max(-(1 << 31), min((1 << 31) - 1, v)))

    def float_(self, d: int, a: int, s: int, note: str = "") -> None:
        """Fd = FLOAT Ra BY Rs: the signed integer Ra times 2^Rs."""
        self.e(f"F{d} = FLOAT R{a} BY R{s};", note)
        self._compute(d, f"F{d} = FLOAT R{a} BY R{s};", note, (a, s))
        if self.run:
            self.setF(d, f32(float(s32(self.r[a])) * 2.0 ** s32(self.r[s])))

    # -- integer ------------------------------------------------------------------------
    def iop(self, d: int, a: int, op: str, b: int, note: str = "") -> None:
        if op == "+":
            assert 8 <= a <= 15, "integer adds take R8..R15 first (docs/waverider-m5-dsp.md, G5)"
        if op in ("MIN", "MAX"):
            self.e(f"R{d} = {op}(R{a}, R{b});", note)
            self._compute(d, f"R{d} = {op}(R{a}, R{b});", note, (a, b))
        else:
            self.e(f"R{d} = R{a} {op} R{b};", note)
            self._compute(d, f"R{d} = R{a} {op} R{b};", note, (a, b))
        if self.run:
            x, y = self.r[a], self.r[b]
            v = {"+": lambda: x + y, "-": lambda: x - y, "AND": lambda: x & y, "OR": lambda: x | y,
                 "XOR": lambda: x ^ y,
                 "MIN": lambda: min(s32(x), s32(y)), "MAX": lambda: max(s32(x), s32(y))}[op]()
            self.setR(d, v)

    def mul_ssf(self, d: int, a: int, b: int, note: str = "") -> None:
        """v0.42: Rd = Ra * Rb (SSF), the fixed-point multiplier: signed fractions, the 64-bit
        product shifted left once, bits 63..32 kept (truncated: no R, so no rounding; PRM
        p.3-9/3-10). For integers: floor(Ra x Rb / 2^31). Never both -2^31 (that wraps)."""
        self.e(f"R{d} = R{a} * R{b} (SSF);", note)
        if self.run:
            x, y = s32(self.r[a]), s32(self.r[b])
            assert not (x == y == -(1 << 31)), "SSF: -1 x -1 wraps"
            self.setR(d, ((x * y) << 1) >> 32)

    def mul_ssi(self, d: int, a: int, b: int, note: str = "") -> None:
        """v0.42: Rd = Ra * Rb (SSI), the multiplier's signed integer form: the product's low
        32 bits (bits 31..0 of the 80-bit result, PRM p.3-10)."""
        self.e(f"R{d} = R{a} * R{b} (SSI);", note)
        if self.run:
            self.setR(d, s32(self.r[a]) * s32(self.r[b]))

    def dec(self, d: int, a: int | None = None, note: str = "") -> None:
        """2026-11-10 (shrink): Rd = Ra - 1, the stock's 16-bit form (the same result and AZ / AN
        flags as Ra - R(1)). v0.95 merge: A defaults to D (upstream's one-register dec(d))."""
        a = d if a is None else a
        self.e(f"R{d} = R{a} - 1;", note)
        if self.run:
            self.setR(d, self.r[a] - 1)

    def inc(self, d: int, note: str = "") -> None:
        """v0.95: Rd = Rd + 1 (the ALU's increment; the flags as an add's). R12 untouched."""
        self.e(f"R{d} = R{d} + 1;", note)
        if self.run:
            self.setR(d, self.r[d] + 1)

    def if_inc(self, a: int, cond: str, b: int, d: int, kind: str = "i") -> None:
        """v0.95 (kittito's v0.649 B3): if (a COND b) Rd = Rd + 1, one conditional instruction after
        the compare (no branch). The same Rd as if_(a, cond, b, lambda: (iconst(12, 1), iop(d, 12, "+",
        d))), but R12 is left as it was."""
        r = "F" if kind == "f" else "R"
        self.e(f"COMP({r}{a}, {r}{b});")
        self.e(f"IF {cond} R{d} = R{d} + 1;")
        if self.run and COND[cond](self._cmp(a, b, kind)):
            self.setR(d, self.r[d] + 1)

    def ipass(self, d: int, a: int, note: str = "") -> None:
        self.e(f"R{d} = PASS R{a};", note)
        self._compute(d, f"R{d} = PASS R{a};", note, (a,))
        if self.run:
            self.r[d] = self.r[a]

    def lsh(self, d: int, a: int, n: int, note: str = "") -> None:
        self.e(f"R{d} = LSHIFT R{a} BY {n};", note)   # (never merged: a shift by an immediate is
                                                    # type 6, its field fixed after selas: fix_shift_imm)
        if self.run:
            x = self.r[a]
            self.setR(d, (x << n) if n >= 0 else (x >> -n))

    def ash(self, d: int, a: int, n: int, note: str = "", keep12: bool = False, tmp: int | None = None) -> None:
        """Rd = Ra >> -n, arithmetic. selas mis-encodes the immediate form `ASHIFT Rx BY n`
        (its shifter-op field is not the one the firmware's immediate ASHIFTs carry:
        digikit reads it as "unsupported ShiftImm opcode 0x20", reader.asm), so the count
        goes in a register: R12, the DSL's scratch (the run mode sets it too, so a caller
        that needed R12 kept fails its model), unless d or a is R12 or KEEP12 -- then
        another register, saved to and restored from the word `self.spill`, or TMP, a register the caller leaves
        free (no save)."""
        assert n < 0
        if 12 not in (d, a) and not keep12:
            x = s32(self.r[a]) >> -n if self.run else 0
            self.iconst(12, n)
            self.e(f"R{d} = ASHIFT R{a} BY R12;", note)
            if self.run:
                self.setR(d, x)
            return
        if tmp is not None:                     # opt16-drum (2026-12-14): a register the caller leaves free, no spill
            assert tmp not in (d, a, 12)
            x = s32(self.r[a]) >> -n if self.run else 0
            self.iconst(tmp, n)
            self.e(f"R{d} = ASHIFT R{a} BY R{tmp};", note)
            if self.run:
                self.setR(d, x)
            return
        if not self.run:
            assert self.spill is not None, "ash needs Prog.spill"
        t = next(r for r in (13, 14, 15) if r not in (d, a))
        if self.spill is not None:
            self.st(self.spill, t)
        else:
            self.steps += 1
        x = s32(self.r[a]) >> -n if self.run else 0
        self.iconst(t, n)
        self.e(f"R{d} = ASHIFT R{a} BY R{t};", note)
        if self.spill is not None:
            self.ld(t, self.spill)
        else:
            self.steps += 1
        if self.run:
            self.setR(d, x)

    def xor1(self, d: int, a: int, b: int) -> None:
        """Rd = Ra XOR Rb, the native ALU op (2026-11-21: stock 1.12 has 69 of them; selas, selmap and digikit read
        and run them alike, measured by the multifunction session). One instruction; xor's three where no proof is
        wanted yet."""
        self.iop(d, a, "XOR", b)

    def xor(self, d: int, a: int, b: int, t: int) -> None:
        """Rd = Ra ^ Rb as (Ra | Rb) - (Ra & Rb) (no XOR form in the stock corpus).
        Clobbers Rt; d may equal a."""
        self.iop(t, a, "AND", b)
        self.iop(d, a, "OR", b)
        self.iop(d, d, "-", t)

    # -- memory -------------------------------------------------------------------------
    def ld(self, d: int, addr: int, note: str = "") -> None:
        through = self._through(addr)
        if through:
            self.ldi(d, through[1], through[0], note)
            return
        self.e(f"R{d} = DM({imm(addr)});", note)
        if self.run:
            self.r[d] = self.mem.get(addr)

    def st(self, addr: int, s: int, note: str = "") -> None:
        through = self._through(addr)
        if through:
            self.sti(through[1], through[0], s, note)
            return
        self.e(f"DM({imm(addr)}) = R{s};", note)
        if self.run:
            self.mem.put(addr, self.r[s])

    @contextlib.contextmanager
    def based(self, base: int, size: int, i: int):
        """(2.1.1, HITS) inside: ld / st of a word in [BASE, BASE + SIZE) go through Ii, which the caller has set to BASE, unbiased:
        no absolute address of the area in the code (a lamp area's address is a relocation, and the loader takes reloc.RELOC_MAX a
        unit). Kept with the I biases, so a subroutine's body is emitted the same way as its calls (emit_subs)"""
        assert i not in self.ibias, f"I{i} is biased"
        was = self.ibias.get("base")
        self.ibias["base"] = (base, size, i)
        try:
            yield
        finally:
            if was is None:
                self.ibias.pop("base", None)
            else:
                self.ibias["base"] = was

    def _through(self, addr: int) -> tuple[int, int] | None:
        """(I, word offset) when ADDR is a word of based()'s area, else None"""
        b = self.ibias.get("base")
        if b is None or not b[0] <= addr < b[0] + b[1] or (addr - b[0]) & 3:
            return None
        return b[2], (addr - b[0]) >> 2

    def bk(self, i: int, k: int) -> int:
        """2026-11-10 (shrink): word offset K from Ii's unbiased base as the instruction's
        offset (seti's BIAS). An offset in -32..31 is a 4-byte instruction, else 6 bytes."""
        return k - self.ibias.get(i, 0)

    def ioff(self, i: int, byte_off: int) -> int:
        """2026-11-10 (shrink): what to add to geti(Ii) for Ii's unbiased base + BYTE_OFF."""
        return byte_off - 4 * self.ibias.get(i, 0)

    def ldi(self, d: int, k: int, i: int, note: str = "") -> None:
        k = self.bk(i, k)
        if not (i in PAR_I and self._merge(f"R{d} = DM({k}, I{i});", load=d, k=k)):
            self.e(f"R{d} = DM({k}, I{i});", note)
            if i in PAR_I:
                self._lone(f"R{d} = DM({k}, I{i});", note, d, k)
        if self.run:
            self.r[d] = self.mem.get(self.i[i] + 4 * k)

    def sti(self, k: int, i: int, s: int, note: str = "") -> None:
        k = self.bk(i, k)
        if not (i in PAR_I and self._merge(f"DM({k}, I{i}) = R{s};", store=s, k=k)):
            self.e(f"DM({k}, I{i}) = R{s};", note)
            if i in PAR_I:
                self._lone(f"DM({k}, I{i}) = R{s};", note, None, k)
        if self.run:
            self.mem.put(self.i[i] + 4 * k, self.r[s])

    def seti(self, i: int, s: int, note: str = "", bias: int | None = None) -> None:
        """Ii = Rs. BIAS (words, 2026-11-10 shrink): Rs already holds the base + 4 x BIAS, and
        from here on ldi / sti / par's ldk, stk through Ii take offsets from the base (bk)."""
        self.e(f"I{i} = R{s};", note)
        if self._trace is not None:
            self._trace.append(f"I{i} {self.r[s]:#x}")     # pair(): both lanes must give the same address
        if bias is not None:
            self.ibias[i] = bias
        else:
            self.ibias.pop(i, None)             # a plain Ii = Rs is an unbiased base (2026-11-10, the merge with
                                                # ports: the A2 models point I3 at their own tables)
        if self.run:
            self.i[i] = self.r[s]

    def ldm(self, d: int, i: int, note: str = "") -> None:
        """Rd = DM(Ii, M7): load, then Ii one word back (M7 is -1, an ABI constant, 2026-11-10)."""
        if not (i in PAR_I and self._merge(f"R{d} = DM(I{i}, M7);", load=d)):
            self.e(f"R{d} = DM(I{i}, M7);", note)
            if i in PAR_I:
                self._lone(f"R{d} = DM(I{i}, M7);", note, d)
        if self.run:
            self.r[d] = self.mem.get(self.i[i])
            self.i[i] -= 4

    def stm(self, i: int, s: int, note: str = "") -> None:
        """DM(Ii, M7) = Fs: store, then Ii one word back."""
        if not (i in PAR_I and self._merge(f"DM(I{i}, M7) = F{s};", store=s)):
            self.e(f"DM(I{i}, M7) = F{s};", note)
            if i in PAR_I:
                self._lone(f"DM(I{i}, M7) = F{s};", note, None)
        if self.run:
            self.mem.put(self.i[i], self.r[s])
            self.i[i] -= 4

    def geti(self, d: int, i: int, note: str = "") -> None:
        """Rd = Ii (2026-11-10)."""
        self.e(f"R{d} = I{i};", note)
        if self.run:
            self.r[d] = self.i[i] & 0xFFFFFFFF

    def stpost(self, i: int, s: int, note: str = "", step: int = 1) -> None:
        """DM(Ii, M6) = Fs: store, then Ii moves one word on (M6 = 1), or STEP words (an immediate)."""
        m = "M6" if step == 1 else step
        if step != 1:
            assert i in PAR_I and -32 <= step < 32
            if not self._merge(f"DM(I{i}, {m}) = F{s};", store=s):
                self.e(f"R{s} = PASS R{s}, DM(I{i}, {m}) = R{s};", note)      # (an immediate step needs a compute: Type 4a)
        elif not (i in PAR_I and self._merge(f"DM(I{i}, {m}) = F{s};", store=s)):
            self.e(f"DM(I{i}, {m}) = F{s};", note)
            if i in PAR_I:
                self._lone(f"DM(I{i}, {m}) = F{s};", note, None)
        if self.run:
            self.mem.put(self.i[i], self.r[s])
            self.i[i] += 4 * step

    def ldpost(self, d: int, i: int, note: str = "", step: int = 1) -> None:
        m = "M6" if step == 1 else step
        if step != 1:
            assert i in PAR_I and -32 <= step < 32
            if not self._merge(f"R{d} = DM(I{i}, {m});", load=d):
                c = (d + 1) % 16
                self.e(f"R{c} = PASS R{c}, R{d} = DM(I{i}, {m});", note)
        elif not (i in PAR_I and self._merge(f"R{d} = DM(I{i}, {m});", load=d)):
            self.e(f"R{d} = DM(I{i}, {m});", note)
            if i in PAR_I:
                self._lone(f"R{d} = DM(I{i}, {m});", note, d)
        if self.run:
            self.r[d] = self._post(i)
            self.i[i] += 4 * step

    def _post(self, i: int) -> int:
        """run mode: the word at Ii (in a pair() region through I1: PEx's, for both lanes)"""
        if self._pair and i == 1 and isinstance(self.mem, _LaneMem):
            return self.mem.same(self.i[i])
        return self.mem.get(self.i[i])

    def dup(self, *regs: int) -> None:
        """Sd = Rd for each of REGS (outside a SIMD region): PEy's copy of a value both lanes use (2026-12-24)"""
        self._no_simd()
        for d in regs:
            self.e(f"S{d} = R{d};")
            if self.run:
                self.s[d] = self.r[d]

    # -- 2026-11-10 (poly16): a conditional compute, ABS, plain FLOAT -------------------
    def fop_lt(self, d: int, a: int, op: str, b: int, note: str = "") -> None:
        """`IF LT Fd = Fa op Fb;` right after an ALU op (fop +, -, MIN, MAX) whose result decides:
        LT is AN and not AZ for a float result (PRM p.4-53: negative, not +-0; a NaN with its sign
        bit set too). The caller emits nothing between the two."""
        assert self._alu is not None, "fop_lt must follow an ALU fop directly"
        last = self._alu
        self.e(f"IF LT F{d} = F{a} {op} F{b};", note)
        if self.run and last >> 31 and last & 0x7FFFFFFF:
            x, y = self.F(a), self.F(b)
            if math.isnan(x) or math.isnan(y):
                self.r[d] = 0xFFFFFFFF
            else:
                self.setF(d, f32({"+": x + y, "-": x - y, "*": x * y}[op]))

    def fop_if(self, cond: str, d: int, a: int, op: str, b: int | None = None, note: str = "") -> None:
        """`IF cond Fd = Fa op Fb;` (op PASS: `IF cond Fd = PASS Fa;`) right after an ALU fop, on its
        result's flags (float: AZ for +-0, AN its sign; PRM p.4-53: LT = AN and not AZ, LE = AN or
        AZ, GT and GE their negations, EQ = AZ, NE = not AZ)."""
        assert self._alu is not None, "fop_if must follow an ALU fop directly"
        last = self._alu
        an, az = bool(last >> 31), not last & 0x7FFFFFFF
        lt, le = an and not az, an or az
        take = {"LT": lt, "LE": le, "GT": not le, "GE": not lt, "EQ": az, "NE": not az}[cond]
        if op == "PASS":
            self.e(f"IF {cond} F{d} = PASS F{a};", note)
        else:
            self.e(f"IF {cond} F{d} = F{a} {op} F{b};", note)
        if self.run and take:
            if op == "PASS":
                self.r[d] = self.r[a]
                return
            x, y = self.F(a), self.F(b)
            if math.isnan(x) or math.isnan(y):
                self.r[d] = 0xFFFFFFFF
            else:
                self.setF(d, f32({"+": x + y, "-": x - y, "*": x * y}[op]))

    def comp_iop_if(self, x: int, y: int, cond: str, d: int, a: int, op: str, b: int, note: str = "") -> None:
        """2026-11-12 (opt-host): `COMP(Rx, Ry); IF cond Rd = Ra op Rb;` (op + or -): an integer compare and a
        conditional integer compute on its flags, two instructions where a jump over the compute takes three or
        more (the stock's own form: `IF GE R1 = R1 - R1`)."""
        assert op in ("+", "-")
        if op == "+":
            assert 8 <= a <= 15, "integer adds take R8..R15 first (docs/waverider-m5-dsp.md, G5)"
        self.e(f"COMP(R{x}, R{y});")
        self.e(f"IF {cond} R{d} = R{a} {op} R{b};", note)
        if self.run:
            c = s32(self.r[x]) - s32(self.r[y])
            if COND[cond]((c > 0) - (c < 0)):
                self.setR(d, self.r[a] + self.r[b] if op == "+" else self.r[a] - self.r[b])

    def iop_if(self, cond: str, d: int, a: int, op: str, b: int, note: str = "") -> None:
        """2026-11-12 (vsched): `IF cond Rd = Ra op Rb;` (op + or -, integer) right after an ALU fop, on its
        result's flags as fop_if."""
        assert self._alu is not None, "iop_if must follow an ALU fop directly"
        assert op in ("+", "-")
        if op == "+":
            assert 8 <= a <= 15, "integer adds take R8..R15 first (docs/waverider-m5-dsp.md, G5)"
        last = self._alu
        an, az = bool(last >> 31), not last & 0x7FFFFFFF
        lt, le = an and not az, an or az
        take = {"LT": lt, "LE": le, "GT": not le, "GE": not lt, "EQ": az, "NE": not az}[cond]
        self.e(f"IF {cond} R{d} = R{a} {op} R{b};", note)
        if self.run and take:
            x, y = s32(self.r[a]), s32(self.r[b])
            self.setR(d, x + y if op == "+" else x - y)

    def fabs_(self, d: int, a: int, note: str = "") -> None:
        """Fd = ABS Fa (a NaN input: all ones, as the core's other float ops)."""
        self.e(f"F{d} = ABS F{a};", note)
        if self.run:
            x = self.F(a)
            self.r[d] = 0xFFFFFFFF if math.isnan(x) else self.r[a] & 0x7FFFFFFF

    def float0(self, d: int, a: int, note: str = "") -> None:
        """Fd = FLOAT Ra (the signed integer, exactly as FLOAT Ra BY 0)."""
        self.e(f"F{d} = FLOAT R{a};", note)
        self._compute(d, f"F{d} = FLOAT R{a};", note, (a,))
        if self.run:
            self.setF(d, f32(float(s32(self.r[a]))))

    # -- parallel instructions (2026-11-10, poly16) -------------------------------------
    def par(self, *ops) -> None:
        """One SHARC instruction doing several things at once: every operand (the stored
        register too) is read before any result is written, as the core does.

        Compute (at most one group):
          ("op", d, a, OP, b)      any one float op (+ - * MIN MAX), any registers;
          ("*", d, a, b) with ("+"|"-", d, a, b), or ("+-", d1, d2, a, b) (Fd1 = a + b,
                                   Fd2 = a - b): the multifunction forms, the multiplier's
                                   operands F0-F3 x F4-F7 and the ALU's F8-F11, F12-F15
                                   (selas does NOT check these: it encodes garbage);
          ("*", ...) or ("+", ...) alone is a single op (any registers);
          ("abs", d, a): Fd = ABS Fa alone (2026-11-21, dist-onset: fabs_'s, with a move);
          ("ssi", d, a, b): Rd = Ra * Rb (SSI) alone (2026-12-24: mul_ssi's, with a move).
        Move (at most one, I0-I7): ("ld", d, i) Fd = DM(Ii, M6), Ii one word on; ("st", i, s)
          DM(Ii, M6) = Fs; ("ldk", d, k, i) Fd = DM(k, Ii); ("stk", k, i, s) DM(k, Ii) = Fs,
          -32 <= k < 32; ("ld2", d, i), ("st2", i, s): as ld and st, Ii two words on (not on a multifunction)."""
        comp = [o for o in ops if o[0] in ("op", "*", "+", "-", "+-", "abs", "ssi")]
        moves = [o for o in ops if o[0] in ("ld", "st", "ldk", "stk", "ld2", "st2")]
        assert len(comp) + len(moves) == len(ops), ops
        assert len(moves) <= 1, "one memory move a compute (no PM bus here)"
        for m in moves:                         # 2026-11-10: I0..I3 only (PAR_I, below)
            i = {"ld": m[2] if len(m) > 2 else None, "st": m[1], "ldk": m[3] if len(m) > 3 else None,
                 "stk": m[2], "ld2": m[2] if len(m) > 2 else None, "st2": m[1]}[m[0]]
            assert i in PAR_I, f"a compute's move through I{i}: selmap reads it as a 4-byte instruction"
        texts, writes, results = [], [], []
        ops_f = {"+": lambda x, y: x + y, "-": lambda x, y: x - y, "*": lambda x, y: x * y,
                 "MIN": min, "MAX": max}

        def fval(op, a, b):
            x, y = self.F(a), self.F(b)
            if math.isnan(x) or math.isnan(y):
                return 0xFFFFFFFF
            return bits(f32(ops_f[op](x, y)))
        single = len(comp) == 1 and comp[0][0] in ("op", "*", "+", "-")
        if len(comp) == 1 and comp[0][0] == "abs":
            _, d, a = comp[0]
            texts.append(f"F{d} = ABS F{a}")
            writes.append(d)
            if self.run:
                results.append((d, 0xFFFFFFFF if math.isnan(self.F(a)) else self.r[a] & 0x7FFFFFFF))
        elif len(comp) == 1 and comp[0][0] == "ssi":
            _, d, a, b = comp[0]
            texts.append(f"R{d} = R{a} * R{b} (SSI)")
            writes.append(d)
            if self.run:
                results.append((d, (s32(self.r[a]) * s32(self.r[b])) & 0xFFFFFFFF))
        elif single:
            c = comp[0]
            d, a, op, b = (c[1], c[2], c[3], c[4]) if c[0] == "op" else (c[1], c[2], c[0], c[3])
            assert op in ops_f
            texts.append(f"F{d} = {op}(F{a}, F{b})" if op in ("MIN", "MAX") else f"F{d} = F{a} {op} F{b}")
            writes.append(d)
            if self.run:
                results.append((d, fval(op, a, b)))
        elif comp:
            # 2026-11-11: allowed again (was refused 2026-11-10 for selmap reading selas's `Fm = Fx * Fy, Fa = ...`
            # as `Fm = MRF + Fx * Fy, ...`): selas encodes the + and - forms as the firmware does (compute
            # 0x58c830 for `F12 = F0 * F7, F8 = F8 + F12`, dnfw.perc.mf checks every such line against its own
            # encoding in sharc_waverider_m3._selas), digikit decodes them, and the gate reads selmap's MRF
            # text for them as the multiply (sharc_waverider_m5.decode_check). MIN / MAX / ABS / average
            # forms: selas drops the ALU half in silence, so not here.
            assert not [c for c in comp if c[0] == "op"], comp
            mul = [c for c in comp if c[0] == "*"]
            alu = [c for c in comp if c[0] in ("+", "-", "+-")]
            assert len(mul) == 1 and len(alu) == 1, comp
            if mul:
                _, d, a, b = mul[0]
                assert a in range(0, 4) and b in range(4, 8), f"multifunction multiply F{a} * F{b}"
                texts.append(f"F{d} = F{a} * F{b}")
                writes.append(d)
                if self.run:
                    results.append((d, fval("*", a, b)))
            if alu:
                c = alu[0]
                if c[0] == "+-":
                    _, d1, d2, a, b = c
                    assert a in range(8, 12) and b in range(12, 16), f"multifunction F{a} +- F{b}"
                    texts += [f"F{d1} = F{a} + F{b}", f"F{d2} = F{a} - F{b}"]
                    writes += [d1, d2]
                    if self.run:
                        results += [(d1, fval("+", a, b)), (d2, fval("-", a, b))]
                else:
                    op, d, a, b = c
                    assert a in range(8, 12) and b in range(12, 16), f"multifunction F{a} {op} F{b}"
                    texts.append(f"F{d} = F{a} {op} F{b}")
                    writes.append(d)
                    if self.run:
                        results.append((d, fval(op, a, b)))
        load = None
        for m in moves:
            if m[0] in ("ld", "st", "ld2", "st2"):
                i = m[2] if m[0][:2] == "ld" else m[1]
                by, words = ("M6", 1) if len(m[0]) == 2 else ("2", 2)
                assert 0 <= i < 8
                if m[0][:2] == "ld":
                    texts.append(f"F{m[1]} = DM(I{i}, {by})")
                    writes.append(m[1])
                    if self.run:
                        load = (m[1], self._post(i))
                        self.i[i] += 4 * words
                else:
                    texts.append(f"DM(I{i}, {by}) = F{m[2]}")
                    if self.run:
                        self.mem.put(self.i[i], self.r[m[2]])
                        self.i[i] += 4 * words
            else:
                k, i = (m[2], m[3]) if m[0] == "ldk" else (m[1], m[2])
                k = self.bk(i, k)
                assert 0 <= i < 8 and -32 <= k < 32
                if m[0] == "ldk":
                    texts.append(f"F{m[1]} = DM({k}, I{i})")
                    writes.append(m[1])
                    if self.run:
                        load = (m[1], self.mem.get(self.i[i] + 4 * k))
                else:
                    texts.append(f"DM({k}, I{i}) = F{m[3]}")
                    if self.run:
                        self.mem.put(self.i[i] + 4 * k, self.r[m[3]])
        assert len(writes) == len(set(writes)), f"two results in one register: {texts}"
        self.e(", ".join(texts) + ";")
        if comp and not single and comp[0][0] not in ("abs", "ssi") and not self.run:
            from . import mf                    # (a multifunction line must be one selas and mf.verify can check)
            assert mf.parse(self.lines[-1]) is not None, self.lines[-1]
        if self.run:
            for d, v in results:
                self.r[d] = v
            if load:
                self.r[load[0]] = load[1]
        # 2026-11-12 (vsched): the ALU op's result sets the flags a fop_if right after decides on, as a
        # lone fop's does (the multiplier and a move set none of AZ / AN)
        alu_d = next((c[1] for c in comp if c[0] in ("+", "-") or (c[0] == "op" and c[3] in ("+", "-"))), None)
        if alu_d is not None:
            self._alu = self.r[alu_d] if self.run else 0

    # -- structured control flow ------------------------------------------------------
    # -- SIMD (2026-11-12, engine-layout; the User: "SIMD oh yes!") ---------------------
    def simd(self, body) -> None:
        """BODY in SIMD mode (MODE1.PEYEN): each instruction runs on PEx (R0..R15) and PEy (S0..S15) at once,
        and each memory move into or out of an R register moves PEy's S register from the next word (Ia + 1,
        a normal word). The same operations on each lane: each lane's floats are the scalar program's, bit for
        bit.

        BODY is straight-line code: no jump, loop, call, constant load (load constants before, and give PEy
        its own through memory), I/M/L/B register write or mode write (SIMD_REFUSE). Run mode runs BODY on
        PEx, then again on PEy from the same I registers, with the S registers and the memory a word on, and
        holds it to what the core does in one pass: both lanes the same instructions (no branch on data), the
        I registers the same after, and neither lane touching a word the other wrote. PEy's S registers start
        each region as POISON (a NaN): a lane that reads one it did not load gives a different output, which
        the model tests see. The NOP after each MODE1 write: its effect latency (conservative: the stock's
        own sequence is not checked).

        Cost: one step an instruction for both lanes, plus the four of the switch."""
        assert not self._simd, "a SIMD region in a SIMD region"
        self.e(SIMD_ON)
        self.e("NOP;")
        if not self.run:
            self._simd = True
            body()
            self._simd = False
        else:
            self._simd_run(body)
        self._simd = False
        self.e(SIMD_OFF)
        self.e("NOP;")

    def pair(self, body, keep=()) -> None:
        """2026-12-24 (stereo samples: L on PEx, R on PEy): BODY in SIMD mode with broadcast loads through I1 (PAIR_ON): a
        post-modified load through I1 gives both lanes the same word (a coefficient both sides use); every other
        move gives PEy the next word, as simd()'s. BODY may also set I0..I7 from a register both lanes hold alike and
        run loop_hw (its count in a register, both lanes alike). KEEP: the registers whose S half dup() (or an earlier
        region) set; the others start as POISON. After it self.s holds PEy's registers."""
        assert not self._simd, "a SIMD region in a SIMD region"
        self.e(PAIR_ON)
        self.e("NOP;")
        self._pair = True
        if not self.run:
            self._simd = True
            body()
            self._simd = False
        else:
            self._simd_run(body, keep)
        self._pair = self._simd = False
        self.e(PAIR_OFF)
        self.e("NOP;")

    def _no_simd(self) -> None:
        assert not self._simd, "no control flow in a SIMD region (simd())"

    def _simd_run(self, body, keep=()) -> None:
        start = (self._alu, self._mg, self._mv, self._last_mv, self._seq, self.steps)
        i0, mem = list(self.i), self.mem

        def lane(off: int):
            self._alu, self._mg, self._mv, self._last_mv, self._seq, self.steps = start
            self.i = list(i0)
            self.mem = _LaneMem(mem, off)
            self._trace = []
            self._simd = True
            try:
                body()
            finally:
                self._simd = False
            out = (self.mem, self._trace, list(self.i))
            self._trace, self.mem = None, mem
            return out

        mx, tx, ix = lane(0)
        end = (self._alu, self._mg, self._mv, self._last_mv, self._seq, self.steps)
        rx, self.r = self.r, [self.s[d] if d in keep else POISON for d in range(16)]
        my, ty, iy = lane(4)
        self.s, self.r = self.r, rx
        self._alu, self._mg, self._mv, self._last_mv, self._seq, self.steps = end
        self.i = ix
        assert tx == ty, "SIMD lanes ran different instructions (a branch on data in a SIMD region)"
        assert ix == iy, "SIMD lanes left the I registers different"
        clash = mx.writes & (my.reads | my.writes) | my.writes & mx.reads
        assert not clash, f"SIMD lanes share words: {sorted(hex(a) for a in clash)[:4]}"

    def _cmp(self, a: int, b: int, kind: str) -> int:
        if kind == "f":
            x, y = self.F(a), self.F(b)
        else:
            x, y = s32(self.r[a]), s32(self.r[b])
        return (x > y) - (x < y)

    def if_(self, a: int, cond: str, b: int, then, else_=None, kind: str = "f") -> None:
        """if (a COND b) then() else else_(). kind 'f': COMP(Fa, Fb); 'i': COMP(Ra, Rb)."""
        self.e(f"COMP({'F' if kind == 'f' else 'R'}{a}, {'F' if kind == 'f' else 'R'}{b});")
        self._branch(lambda: COND[cond](self._cmp(a, b, kind)), cond, then, else_)

    def ifz(self, a: int, cond: str, then, else_=None, kind: str = "i") -> None:
        """if (a COND 0) by PASS (kind 'i': R, 'f': F)."""
        self.e(f"{'R' if kind == 'i' else 'F'}{a} = PASS {'R' if kind == 'i' else 'F'}{a};")

        def test():
            x = s32(self.r[a]) if kind == "i" else self.F(a)
            return COND[cond]((x > 0) - (x < 0))
        self._branch(test, cond, then, else_)

    def _branch(self, test, cond, then, else_) -> None:
        self._no_simd()
        if self.run:
            if test():
                then()
            elif else_:
                else_()
            return
        skip = self.label("else")
        self.jump(NOT[cond], skip)
        then()
        if else_:
            end = self.label("fi")
            self.jump("", end)
            self.place(skip)
            else_()
            self.place(end)
        else:
            self.place(skip)

    def loop(self, counter: int, n_from: int, body, one: int = 12) -> None:
        """for (counter = n_from; counter; counter--) body(). COUNTER is a scratch word
        address (the body may use every register). ONE: a register body() leaves free."""
        self._no_simd()
        self.iconst(0, n_from)
        self.st(counter, 0)
        top = self.label("loop")
        self.place(top)
        if self.run:
            while True:
                body()
                self.ld(0, counter)
                self.dec(0, 0)
                self.st(counter, 0)
                self.r[one] = POISON               # the tail no longer leaves 1 in ONE (see POISON)
                if self.r[0] == 0:
                    break
            return
        body()
        self.ld(0, counter)
        self.dec(0, 0)                         # 2026-11-10 (shrink): DEC, not a 1 in ONE and a subtract
        self.st(counter, 0)
        self.jump("NE", top)

    def loop0(self, n_from: int, body, one: int = 12) -> None:
        """perf, 2026-11-11: loop() with the count in R0 instead of a scratch word: the same registers
        afterwards as loop() leaves (R0 = 0, ONE = 1), two L2 accesses and two instructions an iteration
        fewer (the load and the store of the counter). BODY must not use R0, nor may a subroutine it calls
        (emit mode: no R0 / F0 in its lines, and emit_subs checks the subroutines it jumps to; run mode: R0
        unchanged by it); a body that does keeps loop()."""
        self._no_simd()
        site = sys._getframe(1)
        where = f"@{site.f_code.co_filename}:{site.f_lineno}"
        if self.run:
            def checked_run():
                before = self.r[0]
                body()
                assert self.r[0] == before, f"loop0: the body changed R0 {where}"
            return self.loop_r(0, n_from, checked_run, one)
        pat = re.compile(r"\b[RF]0\b")

        def checked():
            at = len(self.lines)
            body()
            subs = set()
            for ln in self.lines[at:]:
                text = ln.split("//")[0]
                assert not pat.search(text), f"loop0: the body uses R0: {ln.strip()} {where}"
                m = re.search(r"_sub_(\w+)", text)
                if m:
                    subs.add(m.group(1))
            for name in subs:
                self.loop0_subs.setdefault(name, []).append(where)
        return self.loop_r(0, n_from, checked, one)

    def loop_hw(self, n_from: int | None, body, cnt: int = 12) -> None:
        """perf, 2026-11-11: a hardware loop, `R<cnt> = N; LCNTR = R<cnt>, DO end UNTIL LCE;`, the firmware's own
        form (type 12a_ureg: digikit's executor runs it; the standalone 13a it does not): no counter, no jump, no
        loop instructions at all. BODY: straight-line, at least two instructions, no jump or call, and (the
        PRM's VISA rule, gate_hwrules.py) its last 11 instructions all 48-bit encodings, that is each with a
        memory move or a condition (a plain compute is a 32-bit one): the caller adds a harmless move. R<cnt>
        keeps N (LCNTR is loaded from it). The end label sits on the body's last instruction.
        N_FROM None (2026-11-22, fdn8-hw): the count is in R<cnt> already, and is not 0 (LCNTR = 0 would run the
        body 2^32 times); unlike loop_r, R<cnt> keeps it after the loop. selas emits every body instruction in
        its 48-bit form (its DO-loop rule), so the VISA end rule holds without padding moves."""
        assert not self._simd or (self._pair and n_from is None), "a hardware loop in a SIMD region: pair(), its count in a register"
        if n_from is not None:
            assert n_from >= 2
            self.iconst(cnt, n_from)
        if self.run:
            n = n_from if n_from is not None else s32(self.r[cnt])
            assert n > 0, "loop_hw: a count of 0 or less would run 2^32 times"
            self.e(f"LCNTR = R{cnt}, DO 0x0 UNTIL LCE;")
            for _ in range(n):
                body()
            return
        end = self.label("hwend")
        self.e(f"LCNTR = R{cnt}, DO {end}. UNTIL LCE;")
        at = len(self.lines)
        body()
        last = max(k for k in range(at, len(self.lines)) if not self.lines[k].lstrip().startswith((".", "//"))
                   and not self.lines[k].split("//")[0].strip().endswith(":"))
        assert last - at >= 1, "a hardware loop of one instruction"
        for ln in self.lines[at:]:
            t = ln.split("//", 1)[0].strip()
            assert not t.endswith(":") and "JUMP" not in t and "CALL" not in t, f"hardware loop body: {t}"
        self.lines[last:last] = [f".GLOBAL {end}.;", f"{end}.:"]
        self._mg = self._mv = self._last_mv = None
        self.known.clear()

    def loop_r(self, counter: int, n_from: int | None, body, one: int = 12) -> None:
        """v0.42: loop() with the count in register COUNTER (no scratch word: two L2 accesses
        an iteration fewer). BODY must leave COUNTER alone (ONE it may use). N_FROM None: the
        count is in COUNTER already, and is not 0."""
        self._no_simd()
        if n_from is not None:
            self.iconst(counter, n_from)
        elif self.run:
            assert s32(self.r[counter]) > 0, "loop_r: a count of 0 or less would run 2^32 times"
        top = self.label("loop")
        self.place(top)
        if self.run:
            while True:
                before = self.r[counter]
                body()
                assert self.r[counter] == before, f"loop_r: the body changed its count R{counter}"
                self.dec(counter, counter)
                if one != counter:
                    self.r[one] = POISON
                if self.r[counter] == 0:
                    break
            return
        body()
        self.dec(counter, counter)             # 2026-11-10 (shrink): DEC (16 bits), ONE untouched
        self.jump("NE", top)

    # -- leaf subroutines ---------------------------------------------------------------
    def call(self, name: str, body) -> None:
        """A leaf subroutine: run mode runs BODY here; emit mode jumps to its one copy with
        the return address - 1 in I12, and the copy ends `JUMP (M14, I12)` (M14 is 1, an
        ABI constant), not delayed. Clobbers R12 and I12 (saved and restored around the
        whole program); BODY must not call."""
        self._no_simd()
        assert not self.in_sub, f"{name}: subroutines are leaves"
        if self.run:
            self.in_sub = True
            body()
            self.in_sub = False
            return
        self.subs.setdefault(name, body)
        self.sub_callers.setdefault(name, set()).add(self.cur_span)
        # 2026-11-18 (the v0.59 merge, FM+'s carrier read VW i1 through I3 at offset 250, not 250 - I3_BIAS: its body
        # was emitted at the program's end, under the biases left there, while run mode ran it at the call, under
        # I3_BIAS; sharc:mnm-mb, FM+ not bit-exact): the body is emitted under the biases its calls have (emit_subs:
        # calls under different biases must give the same code)
        bias = dict(self.ibias)
        seen = self.sub_bias.setdefault(name, [])
        if bias not in seen:
            seen.append(bias)
        ret = self.label("ret")
        self.known.clear()
        # v0.95 (RIFT v0.54, 4895eb390): the return address straight into I12 (ureg = data32), as the routines'
        # calls do: one instruction a call, and R12 kept (a leaf never read R12 before writing it: run mode, which
        # the DSP equals, never set it)
        self.lines.append("      I12 = 0x0;".ljust(40) + f"// return address - 1: {ret}. - 1")
        self.jump("", (self.call_via and self.call_via(name)) or f"wr_{self.prefix}_sub_{name}")
        self.place(ret)

    def tail(self, name: str, body) -> None:
        """2026-11-20 (CLAP and the cymbals' room): inside a leaf subroutine's body, its last act on this path: emit mode
        jumps to leaf subroutine NAME's one copy, whose return is this one's (I12 still holds this one's caller); run
        mode runs BODY here. NAME must be called elsewhere too (its copy is emitted with the subroutines then)."""
        assert self.in_sub, f"{name}: a tail jump is from inside a subroutine"
        if self.run:
            body()
            return
        self.subs.setdefault(name, body)
        self.sub_callers.setdefault(name, set()).add(self.cur_span)
        bias = dict(self.ibias)
        seen = self.sub_bias.setdefault(name, [])
        if bias not in seen:
            seen.append(bias)
        self.known.clear()
        self.jump("", f"wr_{self.prefix}_sub_{name}")

    def ret_addr(self, d: int, label: str) -> None:
        """2026-11-10 (shrink): Rd = LABEL's address - 1 (filled in by the jump resolver, like a
        call's return address). Emit mode only."""
        assert not self.run
        self.known.clear()
        self._mg = self._mv = None
        self.lines.append(f"      R{d} = 0x0;".ljust(40) + f"// return address - 1: {label}. - 1")

    def emit_subs(self, spans: dict[str, str] | None = None, own=None) -> None:
        """every subroutine called, once; SPANS: subroutine -> the span() it goes in (else the main one). 2026-11-20: a
        subroutine first named by a tail jump in another's body is emitted too (the loop runs until none is new).
        (2.0 stage 4) OWN: span name -> True for a unit's span (a lamp's code, placed by the loader): a subroutine called
        only from one such span goes in it; one called from anywhere else stays where SPANS puts it, and the units jump
        to it. Checked once every body is out: no code outside a unit reaches a subroutine placed in it"""
        done: set[str] = set()
        placed: dict[str, str | None] = {}
        while len(done) < len(self.subs):
            self._emit_subs_once(spans, done, own, placed)
        for name, where in placed.items():
            if where is not None and own and own(where):
                assert self.sub_callers[name] == {where}, \
                    f"{name} went into unit {where} but is reached from {sorted(map(str, self.sub_callers[name]))}"

    def _emit_subs_once(self, spans, done: set, own=None, placed: dict | None = None) -> None:
        for name, body in [(n, b) for n, b in self.subs.items() if n not in done]:
            done.add(name)
            callers = self.sub_callers.get(name, set())
            where = (spans or {}).get(name)
            if own and len(callers) == 1 and next(iter(callers)) is not None and own(next(iter(callers))):
                where = next(iter(callers))
            if placed is not None:
                placed[name] = where
            with self.span(where):
                self.place(f"wr_{self.prefix}_sub_{name}")
                self.in_sub = True
                at = len(self.lines)
                outer = self.ibias
                biases = self.sub_bias.get(name) or [{}]
                self.ibias = dict(biases[0])        # its calls' biases (call())
                body()
                for other in biases[1:]:            # every other call's: the same code, or no one copy serves both
                    mark = len(self.lines)
                    self.ibias = dict(other)
                    body()
                    again = self.lines[mark:]
                    del self.lines[mark:]
                    norm = re.compile(r"wr_\w+?_\d+")
                    assert [norm.sub("L", x) for x in self.lines[at:mark]] == [norm.sub("L", x) for x in again], \
                        f"{name}: its calls' I-register biases {biases[0]} and {other} give different code"
                self.ibias = outer
                self.in_sub = False
                for ln in self.lines[at:]:
                    assert not (name in self.loop0_subs and re.search(r"\b[RF]0\b", ln.split("//")[0])), \
                        f"loop0: subroutine {name} uses R0: {ln.strip()} (called from {self.loop0_subs[name]})"
                # not delayed: the delayed form, JUMP (M14, I12) (DB), is the compiler's
                # function return, and the SHARC runner holds that form to its call stack
                self.e("JUMP (M14, I12);")

    def text(self) -> str:
        return "\n".join(_zero_scale(self.lines)) + "\n"

    def span_texts(self) -> dict[str, str]:
        """2026-11-12 (perc-layout): each other span's text (span name -> its lines, as text() does)"""
        return {name: "\n".join(_zero_scale(lines)) + "\n" for name, lines in self.spans.items()}


# -- 2026-11-10 (shrink): constant loads only some forms read ----------------------------------
_KLOAD = re.compile(r"^\s+R(\d+) = (0x0|0x1);")
_FLOAT_BY = re.compile(r"\bFLOAT (R\d+) BY R(\d+)\b")
_ADDSUB = re.compile(r"^R(\d+) = R(\d+) ([-+]) R(\d+)$")


def _parts(line: str) -> list[str]:
    body = line.split("//", 1)[0].strip()
    return [x.strip() for x in body.rstrip(";").split(",") if x.strip()] if body else []


def _one_form(part: str, s: str, k: str):
    """PART rewritten without Rs (which holds K), or None if it reads Rs any other way:
    `FLOAT Rx BY Rs` (Rs = 0) -> `FLOAT Rx`; `Rd = Ra - Rs`, `Rd = Ra + Rs`, `Rd = Rs + Ra`
    (Rs = 1, the instruction alone) -> the stock's 16-bit `Rd = Ra - 1` / `Rd = Ra + 1`."""
    if k == "0x0":
        return _FLOAT_BY.sub(lambda f: f"FLOAT {f.group(1)}" if f.group(2) == s else f.group(0), part)
    m = _ADDSUB.match(part)
    if not m:
        return part
    d, a, op, b = m.groups()
    if b == s and a != s:
        return f"R{d} = R{a} {op} 1"
    if op == "+" and a == s and b != s:
        return f"R{d} = R{b} + 1"
    return part


def _zero_scale(lines: list[str]) -> list[str]:
    """Emit mode's last pass (2026-11-10, shrink): a constant load `Rs = 0x0` / `Rs = 0x1` whose
    value is read, before Rs is written again in straight-line code (no label or branch between),
    only by forms that take the constant themselves (_one_form) is dropped and those
    instructions rewritten: FLOAT Rx BY Rs (0) is FLOAT Rx, Ra -/+ Rs (1) is DEC / INC Ra (the
    same result, the same flags the code tests: AZ, AN). Run mode still loads Rs (one more step,
    the same output); nothing reads Rs before writing it again, so the program's effect is the
    same. Any doubt (a label, a jump, any other mention of Rs or Fs) keeps both."""
    out = list(lines)
    drop = set()
    for n, line in enumerate(out):
        m = _KLOAD.match(line)
        if not m or n in drop:
            continue
        s, k = m.group(1), m.group(2)
        reg = re.compile(rf"\b[RF]{s}\b")
        rewrites, ok = {}, False
        for j in range(n + 1, len(out)):
            body = out[j].split("//", 1)[0].strip()
            if not body or body.startswith("//"):
                continue
            if body.startswith(".") or body.endswith(":") or "JUMP" in body or "CALL" in body \
                    or "RTS" in body or "RTI" in body:
                break
            if not reg.search(body):
                continue
            parts = _parts(out[j])
            if k == "0x1" and len(parts) != 1:
                break                                  # INC / DEC alone only (the stock's 16-bit form)
            new, bad, writes = [], False, False
            for part in parts:
                lhs, eq, _ = part.partition(" = ")
                if not eq:
                    lhs = ""
                np = _one_form(part, s, k)
                nl, neq, nr = np.partition(" = ")
                if not neq:
                    nl, nr = "", np
                if reg.search(nr) or ("DM(" in nl and reg.search(nl)):
                    bad = True
                if lhs and re.fullmatch(rf"[RF]{s}", lhs.strip()):
                    writes = True
                new.append(np)
            if bad:
                break
            if new != parts:
                code, sep, note = out[j].partition("//")
                lead = code[:len(code) - len(code.lstrip())]
                body2 = lead + ", ".join(new) + ";"
                rewrites[j] = (body2.ljust(40) + sep + note) if sep else body2
            if writes:
                ok = True                              # dead from here
                break
        if not ok or not rewrites:
            continue
        drop.add(n)
        out.update(rewrites) if isinstance(out, dict) else [out.__setitem__(j, v) for j, v in rewrites.items()]
    return [x for k, x in enumerate(out) if k not in drop]
