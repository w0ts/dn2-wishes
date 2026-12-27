"""A compute and a memory move in one instruction, or a multiply with an add, where the result is the same by construction
(2026-12-25, v16: ported from upstream's dnfw.perc.pair, fc21067a / 93bb8406 / 21b6dcca, and narrowed to our tree).

The SHARC does a compute and one DM access in a cycle; the DSL writes one operation a line where its own merge (`dsl.Prog._merge`)
did not join them. This pass runs on PERC's emitted text (every span, `program.program_spans`, after the constant pool and before
the outliner), between labels and branches, and only joins or moves lines when the result is the same by construction:

- the memory accesses keep their order, every one of them (another processor writes some of these words);
- an operation is moved only before operations it neither feeds nor reads from nor overwrites;
- the computes keep their order among themselves (ours, not upstream's: a branch tests the flags of the last ALU operation, which
  need not be the stretch's last compute when a shift or a multiply follows it); a multiply and an add may share a cycle;
- a line this file does not know word for word ends the stretch and stays where it is, and so does all of a SIMD region
  (`BIT SET MODE1 ..` to its `BIT CLR`: there a move is two moves).

What may share a cycle (SHARC+ PGR, instruction types 1, 3 and 4): any one compute but a shift by a number or a PASS with
`DM(Ii, M6)` and `DM(k, Ii)`, k in -32..31 but 0, **i in 0..3 only** (`dsl.PAR_I`: the gate's decode step reads a compute with a
move through I4 / I5 as a 4-byte instruction where selas writes 6 bytes); `Fa * Fb` (a in 0..3, b in 4..7) with `Fc + Fd` or
`Fc - Fd` (c in 8..11, d in 12..15), the forms `dnfw.perc.mf.verify` holds the assembled words to.
Reads come before writes in a cycle. Run mode (the model) never sees the text: the SHARC runner holds the assembled code to it.
"""
from __future__ import annotations

import re

PAR_I = ("0", "1", "2", "3")                     # dnfw.perc.dsl.PAR_I, as text
_R = r"[RF](\d+)"
_N = r"-?(?:0x[0-9a-fA-F]+|\d+)"
_MOVES = [(re.compile(rf"^{_R} = DM\(I(\d+), M6\)$"), "load+"), (re.compile(rf"^DM\(I(\d+), M6\) = {_R}$"), "store+"),
          (re.compile(rf"^{_R} = DM\(({_N}), I(\d+)\)$"), "load"), (re.compile(rf"^DM\(({_N}), I(\d+)\) = {_R}$"), "store"),
          (re.compile(rf"^{_R} = DM\(({_N})\)$"), "loadabs"), (re.compile(rf"^DM\(({_N})\) = {_R}$"), "storeabs")]
_COMPUTES = [re.compile(x) for x in (
    rf"^{_R} = {_R} (?:\+|-|\*|AND|OR|XOR) {_R}(?: \(SS[IF]\))?$", rf"^{_R} = {_R} [+-] 1$", rf"^{_R} = (?:PASS|TRUNC|FLOAT) {_R}$",
    rf"^{_R} = (?:FLOAT|FIX) {_R} BY {_R}$", rf"^{_R} = [LA]SHIFT {_R} BY {_R}$", rf"^{_R} = (?:MIN|MAX)\({_R}, {_R}\)$")]
_SHIFT_N = re.compile(rf"^{_R} = [LA]SHIFT {_R} BY {_N}$")
_COMP = re.compile(rf"^COMP\({_R}, {_R}\)$")
_CONST = re.compile(rf"^{_R} = {_N}$")
_DAG = re.compile(rf"^I(\d+) = (?:{_R}|{_N})$")
_MUL = re.compile(r"^F\d+ = F([0-3]) \* F([4-7])$")
_ADD = re.compile(r"^F\d+ = F(8|9|10|11) [+-] F(12|13|14|15)$")
_MODE_SET = re.compile(r"^\s*BIT SET MODE1 ")
_MODE_CLR = re.compile(r"^\s*BIT CLR MODE1 ")
_DO = re.compile(r"^\s*LCNTR = R\d+, DO (\S+) UNTIL LCE;")


class _Op:
    __slots__ = ("text", "note", "w", "r", "kind")

    def __init__(self, text: str, note: str):
        self.text, self.note, self.kind = text, note, None
        self.w: set[str] = set()
        self.r: set[str] = set()
        for rx, k in _MOVES:
            m = rx.match(text)
            if m:
                g = m.groups()
                if k in ("load+", "store+"):
                    reg, i = (g[0], g[1]) if k == "load+" else (g[1], g[0])
                    near = True
                elif k in ("load", "store"):
                    reg, off, i = (g[0], g[1], g[2]) if k == "load" else (g[2], g[0], g[1])
                    near = -32 <= int(off, 0) <= 31 and int(off, 0) != 0     # (0: one of the gate's two disassemblers misreads it)
                else:
                    reg, i, near = (g[0] if k == "loadabs" else g[1]), None, False
                if i is not None and i not in PAR_I:
                    near = False                                            # (ours: dsl.PAR_I)
                self.w = {"r" + reg} if k.startswith("load") else set()
                self.r = set() if k.startswith("load") else {"r" + reg}
                if i is not None:
                    self.r = self.r | {"i" + i}
                    if k.endswith("+"):
                        self.w = self.w | {"i" + i}
                self.kind = ("move+" if k.endswith("+") else "move") if near else "far"
                return
        for rx, k in [(c, "compute") for c in _COMPUTES] + [(_SHIFT_N, "shift"), (_COMP, "compute"), (_CONST, "const")]:
            m = rx.match(text)
            if m:
                g = ["r" + x for x in m.groups()]
                self.w, self.r = (set(), set(g)) if rx is _COMP else ({g[0]}, set(g[1:]))
                self.kind = k
                return
        m = _DAG.match(text)
        if m:
            self.w, self.r, self.kind = {"i" + m[1]}, ({"r" + m[2]} if m[2] else set()), "dag"

    memory = property(lambda self: self.kind in ("move", "move+", "far"))
    flags = property(lambda self: self.kind in ("compute", "shift"))


def _dual(a: _Op, b: _Op) -> bool:
    return bool(_MUL.match(a.text) and _ADD.match(b.text) or _MUL.match(b.text) and _ADD.match(a.text))


def _joins(slot: list[_Op], x: _Op) -> bool:
    ops = slot + [x]
    comps, moves = [o for o in ops if o.flags], [o for o in ops if o.kind in ("move", "move+")]
    if len(comps) + len(moves) != len(ops) or len(moves) > 1 or len(comps) > 2 or not comps:
        return False
    if len(comps) == 2 and not _dual(*comps):
        return False
    # (PASS with an offset move is a legal type 4a, encoded right by selas; one of the gate's two independent disassemblers
    # prints only its move, so it is not made: both must read every instruction as its source. A shift by a number with a move
    # is legal too, and misprinted too.)
    if any(c.kind == "shift" for c in comps) and moves or any(" = PASS " in c.text for c in comps) and any(m.kind == "move" for m in moves):
        return False
    return not any(a.w & b.w for k, a in enumerate(ops) for b in ops[k + 1:])


def _stretch(ops: list[_Op]) -> list[list[_Op]]:
    n = len(ops)
    last = max((k for k in range(n) if ops[k].flags), default=-1)
    before: list[dict[int, int]] = [{} for _ in ops]      # j -> {i: 1 (a cycle after) or 0 (the same cycle will do)}
    for j in range(n):
        for i in range(j):
            a, b = ops[i], ops[j]
            if a.w & (b.r | b.w) or (a.memory and b.memory) or (j == last and a.flags):
                before[j][i] = 1
            elif a.flags and b.flags:
                before[j][i] = 0 if _dual(a, b) else 1        # (ours: the computes keep their order)
            elif a.r & b.w:
                before[j][i] = 0
    out: list[list[_Op]] = []
    at: dict[int, int] = {}
    left = list(range(n))
    while left:
        slot: list[int] = []
        for j in left:
            if slot and (j == last and any(ops[k].flags for k in slot) or not _joins([ops[k] for k in slot], ops[j])):
                continue
            if all((i in at) or (lat == 0 and i in slot) for i, lat in before[j].items()):
                slot.append(j)
                if len(slot) == 3 or ops[j].kind not in ("move", "move+", "compute", "shift"):
                    break
        for j in slot:
            at[j] = len(out)
            left.remove(j)
        out.append([ops[j] for j in slot])
    return out


def pair(text: str, stats: dict | None = None) -> str:
    """TEXT with its operations paired; the same program"""
    out: list[str] = []
    ops: list[_Op] = []
    simd = False
    hw: str | None = None                             # a hardware loop's end label, while in its body
    hw_last = False
    joined = 0

    def flush() -> None:
        nonlocal joined
        for slot in _stretch(ops):
            slot = sorted(slot, key=lambda o: 0 if _MUL.match(o.text) else 1 if o.flags else 2)   # the computes first
            joined += len(slot) - 1
            line = "      " + ", ".join(o.text for o in slot) + ";"
            note = "; ".join(o.note for o in slot if o.note)
            out.append(line.ljust(40) + f"// {note}" if note else line)
        ops.clear()
    for ln in text.splitlines():
        code, _, note = ln.partition("//")
        code = code.strip()
        if simd or _MODE_SET.match(ln):
            flush()
            simd = not _MODE_CLR.match(ln)
            out.append(ln)
            continue
        m = _DO.match(ln)
        if hw is not None or m:
            # a hardware loop's body stays as written: its length, its last instruction and the VISA end rule are
            # dsl.loop_hw's (and gate_hwrules'); the pass moves nothing in or out of it
            flush()
            out.append(ln)
            if m:
                hw, hw_last = m[1] + ":", False
            elif code == hw:
                hw_last = True
            elif hw_last and code and not code.startswith("."):
                hw = None
            continue
        # (ours: a call's return address and I12 stay where they are, next to their jump, and a comment line stays too: it
        # ends the stretch, as tools read the text by them)
        if ln.startswith("      ") and code.endswith(";") and "return address" not in note and not code.startswith("I12 "):
            op = _Op(code[:-1].strip(), note.strip())
            if op.kind is not None:
                ops.append(op)
                continue
        flush()
        out.append(ln)
    flush()
    if stats is not None:
        stats["joined"] = stats.get("joined", 0) + joined
    return "\n".join(out) + "\n"
