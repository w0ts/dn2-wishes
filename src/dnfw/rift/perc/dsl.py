"""One program, two backends: SHARC assembly text, and its exact execution in Python.

PERC's DSP code (docs/perc.md) is written once, as calls on a `Prog`. In **emit** mode each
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

import math
import re
import struct


def f32(x: float) -> float:
    try:
        return struct.unpack("<f", struct.pack("<f", x))[0]
    except OverflowError:                 # past float32's range: +-infinity, as the core's IEEE overflow
        return math.copysign(math.inf, x)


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


STEP_DOWN = True                          # RIFT v0.56: see Prog.__init__


class Prog:
    def __init__(self, mode: str = "emit", mem: Mem | None = None, prefix: str = "pk", fast: bool | None = None):
        assert mode in ("emit", "run")
        self.mode, self.mem = mode, mem or Mem()
        # RIFT v0.56 (after kittito's v0.649 speed-ups, as DN2 mk2 v0.95's cc264891): a loop's count steps down with the
        # ALU's decrement, Rn = Rn - 1, one instruction, instead of R<one> = 1; Rn = Rn - R<one>. Every program here
        # (STEP_DOWN; mk2 took PERC's and the sampler's): about 1.7 KB of the DSP image, and one instruction a pass.
        # False: the two instructions, as until v0.55
        self.fast = STEP_DOWN if fast is None else fast
        self.lines: list[str] = []
        self.r = [0] * 16                 # R0..R15 (F aliases R)
        self.i = [0] * 8                  # I0..I7 (byte addresses)
        self.n_label = 0
        self.prefix = prefix
        self.steps = 0
        self.subs: dict[str, object] = {}       # name -> body, emitted once by emit_subs()
        self.in_sub = False
        self.spill: int | None = None           # a DM word `ash` may use (see ash)
        self.known: dict[int, int] = {}         # emit mode: register -> the constant it holds

    # -- emit helpers -------------------------------------------------------------------
    @property
    def run(self) -> bool:
        return self.mode == "run"

    def e(self, text: str, note: str = "") -> None:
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
        elif text.startswith(("DM(", "COMP(")) or re.match(r"^I\d+ = R\d+;$", text):
            pass
        else:
            self.known.clear()

    def comment(self, text: str) -> None:
        if not self.run:
            self.lines.append(f"      // {text}")

    def raw(self, text: str) -> None:
        if not self.run:
            self.known.clear()
            self.lines.append(text)

    def label(self, stem: str) -> str:
        self.n_label += 1
        return f"wr_{self.prefix}_{stem}_{self.n_label}"

    def place(self, name: str) -> None:
        if not self.run:
            self.known.clear()                 # control can arrive here from elsewhere
            self.lines += [f".GLOBAL {name}.;", f"{name}.:"]

    def jump(self, cond: str, target: str) -> None:
        if not self.run:
            self.known.clear()
            pre = f"IF {cond} " if cond else ""
            self.lines.append(f"      {pre}JUMP 0x0;".ljust(40) + f"// -> {target}.")

    def jump_abs(self, cond: str, addr: int, note: str) -> None:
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
        if self.run:
            self.steps += 1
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
        if self.run:
            x, y = self.F(a), self.F(b)
            # v0.34: as the core (the PGR's float ALU and multiplier entries, Fx + Fy, MIN,
            # MAX among them): a NaN INPUT gives an all-ones result, whichever operand it
            # is. Python's min(1.0, nan) is 1.0, so until v0.33 the model could clamp a NaN
            # away that the DSP carries on (and the output guard then wipes): the model and
            # the unit disagreed on exactly the case the guard exists for
            if math.isnan(x) or math.isnan(y):
                self.r[d] = 0xFFFFFFFF
                return
            v = {"+": lambda: x + y, "-": lambda: x - y, "*": lambda: x * y,
                 "MIN": lambda: min(x, y), "MAX": lambda: max(x, y)}[op]()
            self.setF(d, f32(v))

    @staticmethod
    def _fval(op: str, x: float, y: float) -> int:
        """the bits of x OP y as fop computes them (a NaN input: all ones)"""
        if math.isnan(x) or math.isnan(y):
            return 0xFFFFFFFF
        return bits(f32({"+": x + y, "-": x - y, "*": x * y}[op]))

    def par(self, *ops, note: str = "") -> None:
        """v0.40: one SHARC instruction doing up to three things at once (PRM type 1 / 3:
        a multiplier op, an ALU op, one DM transfer). Every op reads the registers as they
        were BEFORE the instruction; then all of them write (so `F9 = F0 * F5, F8 = F9 + F14`
        adds the old F9). The ops (any order, at most one of each kind):
          ("*", d, a, b)          Fd = Fa * Fb               (the multiplier)
          ("+"|"-", d, a, b)      Fd = Fa +|- Fb             (the float ALU)
          ("i-", d, a, b)         Rd = Ra - Rb               (the integer ALU; alone, or with a transfer)
          ("ld", d, i)            Rd = DM(Ii, M6)            (load, then Ii one word on)
          ("st", i, s)            DM(Ii, M6) = Rs            (store, then Ii one word on)
        A multiplier op with an ALU op is a multifunction: the multiplier's operands must be
        one of F0..F3 and one of F4..F7 (written in that order), the ALU's F8..F11 then
        F12..F15 (PRM table 'multifunction computations'); this is checked. Only the shapes
        stock DN2 1.11 itself uses (docs/sharc-multifunction.md)."""
        mul = [o for o in ops if o[0] == "*"]
        alu = [o for o in ops if o[0] in ("+", "-", "i-")]
        xfer = [o for o in ops if o[0] in ("ld", "st")]
        assert len(mul) + len(alu) + len(xfer) == len(ops) and len(mul) <= 1 and len(alu) <= 1 \
            and len(xfer) <= 1 and (mul or alu), f"par: {ops}"
        # selache's selmap reads a transfer through I4 beside a compute as a 32-bit transfer alone (stock's
        # own such instructions too: `F8 = F1 * F5, R5 = DM(I4, M6)` reads `r5=dm (i4,m6)`), so the
        # decode step could not hold these to their source: we write none (I1 and I2 read right)
        assert not any((o[2] if o[0] == "ld" else o[1]) == 4 for o in xfer), f"par: no transfer through I4 beside a compute: {ops}"
        if mul and alu:
            (_, _, a, b), (ao, _, x, y) = mul[0], alu[0]
            assert ao != "i-", "par: a float multiply goes with a float ALU op only"
            assert 0 <= a <= 3 and 4 <= b <= 7, f"par: the multiplier takes F0..F3 * F4..F7, not F{a} * F{b}"
            assert 8 <= x <= 11 and 12 <= y <= 15, f"par: the ALU takes F8..F11 and F12..F15, not F{x}, F{y}"
        parts = []
        for o in mul + alu:
            parts.append(f"R{o[1]} = R{o[2]} - R{o[3]}" if o[0] == "i-" else f"F{o[1]} = F{o[2]} {o[0]} F{o[3]}")
        for o in xfer:
            parts.append(f"R{o[1]} = DM(I{o[2]}, M6)" if o[0] == "ld" else f"DM(I{o[1]}, M6) = R{o[2]}")
        self.e(", ".join(parts) + ";", note)
        if not self.run:
            return
        r = list(self.r)                                  # every read sees the registers before
        w: dict[int, int] = {}
        for o in mul + alu:
            if o[0] == "i-":
                w[o[1]] = (r[o[2]] - r[o[3]]) & 0xFFFFFFFF
            else:
                w[o[1]] = self._fval(o[0], flt(r[o[2]]), flt(r[o[3]]))
        for o in xfer:
            if o[0] == "ld":
                w[o[1]] = self.mem.get(self.i[o[2]])
                self.i[o[2]] += 4
            else:
                self.mem.put(self.i[o[1]], r[o[2]])
                self.i[o[1]] += 4
        assert len(w) == len([o for o in ops if o[0] != "st"]), f"par: two writes to one register: {ops}"
        for d, v in w.items():
            self.r[d] = v

    def fpass(self, d: int, a: int, note: str = "") -> None:
        self.e(f"F{d} = PASS F{a};", note)
        if self.run:
            self.r[d] = self.r[a]

    def trunc(self, d: int, a: int, note: str = "") -> None:
        self.e(f"R{d} = TRUNC F{a};", note)
        if self.run:
            x = self.F(a)
            v = int(math.trunc(x)) if math.isfinite(x) else 0
            self.setR(d, max(-(1 << 31), min((1 << 31) - 1, v)))

    def float_(self, d: int, a: int, s: int, note: str = "") -> None:
        """Fd = FLOAT Ra BY Rs: the signed integer Ra times 2^Rs."""
        self.e(f"F{d} = FLOAT R{a} BY R{s};", note)
        if self.run:
            self.setF(d, f32(float(s32(self.r[a])) * 2.0 ** s32(self.r[s])))

    # -- integer ------------------------------------------------------------------------
    def iop(self, d: int, a: int, op: str, b: int, note: str = "") -> None:
        if op == "+":
            assert 8 <= a <= 15, "integer adds take R8..R15 first (docs/waverider-m5-dsp.md, G5)"
        if op in ("MIN", "MAX"):
            self.e(f"R{d} = {op}(R{a}, R{b});", note)
        else:
            self.e(f"R{d} = R{a} {op} R{b};", note)
        if self.run:
            x, y = self.r[a], self.r[b]
            v = {"+": lambda: x + y, "-": lambda: x - y, "AND": lambda: x & y, "OR": lambda: x | y,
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

    def dec(self, d: int, note: str = "") -> None:
        """RIFT v0.56: Rd = Rd - 1 (the ALU's decrement; the flags as a subtract's). R12 untouched."""
        self.e(f"R{d} = R{d} - 1;", note)
        if self.run:
            self.setR(d, self.r[d] - 1)

    def inc(self, d: int, note: str = "") -> None:
        """RIFT v0.56: Rd = Rd + 1 (the ALU's increment; the flags as an add's): one instruction for R<k> = 1;
        Rd = R<k> + Rd, R<k> untouched (callers whose R<k> is written again before it is read)"""
        self.e(f"R{d} = R{d} + 1;", note)
        if self.run:
            self.setR(d, self.r[d] + 1)

    def _step_down(self, reg: int, one: int) -> None:
        """a loop's count, one less: Rreg = Rreg - 1 when FAST; else Rone = 1, Rreg = Rreg - Rone"""
        if self.fast:
            self.dec(reg)
        else:
            self.iconst(one, 1)
            self.iop(reg, reg, "-", one)

    def ipass(self, d: int, a: int, note: str = "") -> None:
        self.e(f"R{d} = PASS R{a};", note)
        if self.run:
            self.r[d] = self.r[a]

    def lsh(self, d: int, a: int, n: int, note: str = "") -> None:
        self.e(f"R{d} = LSHIFT R{a} BY {n};", note)
        if self.run:
            x = self.r[a]
            self.setR(d, (x << n) if n >= 0 else (x >> -n))

    def ash(self, d: int, a: int, n: int, note: str = "", keep12: bool = False) -> None:
        """Rd = Ra >> -n, arithmetic. selas mis-encodes the immediate form `ASHIFT Rx BY n`
        (its shifter-op field is not the one the firmware's immediate ASHIFTs carry:
        digikit reads it as "unsupported ShiftImm opcode 0x20", reader.asm), so the count
        goes in a register: R12, the DSL's scratch (the run mode sets it too, so a caller
        that needed R12 kept fails its model), unless d or a is R12 or KEEP12 -- then
        another register, saved to and restored from the word `self.spill`."""
        assert n < 0
        if 12 not in (d, a) and not keep12:
            x = s32(self.r[a]) >> -n if self.run else 0
            self.iconst(12, n)
            self.e(f"R{d} = ASHIFT R{a} BY R12;", note)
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

    def xor(self, d: int, a: int, b: int, t: int) -> None:
        """Rd = Ra ^ Rb as (Ra | Rb) - (Ra & Rb) (no XOR form in the stock corpus).
        Clobbers Rt; d may equal a."""
        self.iop(t, a, "AND", b)
        self.iop(d, a, "OR", b)
        self.iop(d, d, "-", t)

    # -- memory -------------------------------------------------------------------------
    def ld(self, d: int, addr: int, note: str = "") -> None:
        self.e(f"R{d} = DM({imm(addr)});", note)
        if self.run:
            self.r[d] = self.mem.get(addr)

    def st(self, addr: int, s: int, note: str = "") -> None:
        self.e(f"DM({imm(addr)}) = R{s};", note)
        if self.run:
            self.mem.put(addr, self.r[s])

    def ldi(self, d: int, k: int, i: int, note: str = "") -> None:
        self.e(f"R{d} = DM({k}, I{i});", note)
        if self.run:
            self.r[d] = self.mem.get(self.i[i] + 4 * k)

    def sti(self, k: int, i: int, s: int, note: str = "") -> None:
        self.e(f"DM({k}, I{i}) = R{s};", note)
        if self.run:
            self.mem.put(self.i[i] + 4 * k, self.r[s])

    def seti(self, i: int, s: int, note: str = "") -> None:
        self.e(f"I{i} = R{s};", note)
        if self.run:
            self.i[i] = self.r[s]

    def stpost(self, i: int, s: int, note: str = "") -> None:
        """DM(Ii, M6) = Fs: store, then Ii moves one word on (M6 = 1)."""
        self.e(f"DM(I{i}, M6) = F{s};", note)
        if self.run:
            self.mem.put(self.i[i], self.r[s])
            self.i[i] += 4

    def ldpost(self, d: int, i: int, note: str = "") -> None:
        self.e(f"R{d} = DM(I{i}, M6);", note)
        if self.run:
            self.r[d] = self.mem.get(self.i[i])
            self.i[i] += 4

    # -- structured control flow ------------------------------------------------------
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
        """if (a COND 0) by PASS (kind 'i': R, 'f': F). RIFT v0.56 (STEP_DOWN's switch): no PASS when the instruction
        just before (no label between) is a fixed-point ALU op that wrote Ra: its AZ and AN are PASS's (the
        conditions EQ and NE read only AZ; after AND, OR, MIN or MAX, which clear AV, every condition), about 1 KB."""
        if not (self.fast and kind == "i" and not self.run and self._alu_wrote(a, cond)):
            self.e(f"{'R' if kind == 'i' else 'F'}{a} = PASS {'R' if kind == 'i' else 'F'}{a};")

        def test():
            x = s32(self.r[a]) if kind == "i" else self.F(a)
            return COND[cond]((x > 0) - (x < 0))
        self._branch(test, cond, then, else_)

    _ALU_W = re.compile(r"^R(\d+) = (?:R\d+ (\+|-|AND|OR) (?:R\d+|1)|(MIN|MAX)\(R\d+, R\d+\));$")

    def _alu_wrote(self, a: int, cond: str) -> bool:
        """the last line emitted is a fixed-point ALU op writing Ra whose flags are PASS's for COND: AND, OR, MIN, MAX
        for any condition; + and - (Rn = Rn +- 1 too) for EQ and NE only (REVIEW-v0.56 P-C1: an add or subtract sets
        AV, which LT, LE, GE and GT read; PASS clears it)"""
        if not self.lines or not self.lines[-1].startswith("      "):
            return False
        m = self._ALU_W.match(self.lines[-1].split("//")[0].strip())
        if not m or int(m.group(1)) != a:
            return False
        return m.group(2) not in ("+", "-") or cond in ("EQ", "NE")

    def _branch(self, test, cond, then, else_) -> None:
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
        self.iconst(0, n_from)
        self.st(counter, 0)
        top = self.label("loop")
        self.place(top)
        if self.run:
            while True:
                body()
                self.ld(0, counter)
                self._step_down(0, one)
                self.st(counter, 0)
                if self.r[0] == 0:
                    break
            return
        body()
        self.ld(0, counter)
        self._step_down(0, one)
        self.st(counter, 0)
        self.jump("NE", top)

    def loop_r(self, counter: int, n_from: int | None, body, one: int = 12) -> None:
        """v0.42: loop() with the count in register COUNTER (no scratch word: two L2 accesses
        an iteration fewer). BODY must leave COUNTER alone (ONE it may use). N_FROM None: the
        count is in COUNTER already, and is not 0."""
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
                self._step_down(counter, one)
                if self.r[counter] == 0:
                    break
            return
        body()
        self._step_down(counter, one)
        self.jump("NE", top)

    def loop_par(self, counter: int, n_from: int, body, one: int, tail=None) -> None:
        """v0.40: loop_r with ONE set to 1 once, before the loop (BODY must leave it and
        COUNTER alone), and TAIL, a par() transfer ("ld"/"st", ...), done in the decrement's
        own instruction (`R10 = R10 - R11, DM(I1, M6) = R13;`): as if at the body's end."""
        self.iconst(counter, n_from)
        self.iconst(one, 1)
        top = self.label("loop")
        self.place(top)
        dec = ("i-", counter, counter, one)
        if self.run:
            while True:
                before = (self.r[counter], self.r[one])
                body()
                assert (self.r[counter], self.r[one]) == before, \
                    f"loop_par: the body changed R{counter} or R{one}"
                self.par(dec, tail) if tail else self.par(dec)
                if self.r[counter] == 0:
                    break
            return
        body()
        self.par(dec, tail) if tail else self.par(dec)
        self.jump("NE", top)

    # -- leaf subroutines ---------------------------------------------------------------
    def call(self, name: str, body) -> None:
        """A leaf subroutine: run mode runs BODY here; emit mode jumps to its one copy with
        the return address - 1 in I12, and the copy ends `JUMP (M14, I12)` (M14 is 1, an
        ABI constant), not delayed. Clobbers R12 and I12 (saved and restored around the
        whole program); BODY must not call."""
        assert not self.in_sub, f"{name}: subroutines are leaves"
        if self.run:
            self.in_sub = True
            body()
            self.in_sub = False
            return
        self.subs.setdefault(name, body)
        ret = self.label("ret")
        self.known.clear()
        # RIFT v0.54: the return address straight into I12 (ureg = data32), as the routines' calls do: one
        # instruction a call, and R12 kept (the room in the DSP image; a leaf never read R12 before writing it,
        # since run mode, which the DSP equals, never set it)
        self.lines.append("      I12 = 0x0;".ljust(40) + f"// return address - 1: {ret}. - 1")
        self.jump("", f"wr_{self.prefix}_sub_{name}")
        self.place(ret)

    def emit_subs(self) -> None:
        for name, body in list(self.subs.items()):
            self.place(f"wr_{self.prefix}_sub_{name}")
            self.in_sub = True
            body()
            self.in_sub = False
            # not delayed: the delayed form, JUMP (M14, I12) (DB), is the compiler's
            # function return, and the SHARC runner holds that form to its call stack
            self.e("JUMP (M14, I12);")

    def text(self) -> str:
        return "\n".join(self.lines) + "\n"
