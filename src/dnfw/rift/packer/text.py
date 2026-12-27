# SPDX-License-Identifier: AGPL-3.0-or-later
"""A unit's SHARC text <-> operations. A line is one instruction: a list of operations done at once (each reads the registers as
they were before it). Every form of the units' text is read here; one that is not raises, so nothing passes unread."""
from __future__ import annotations

import re
from typing import Any, NamedTuple

from ..perc.dsl import imm

FLOAT2 = {"+": "fadd", "-": "fsub", "*": "fmul"}
INT2 = {"+": "iadd", "-": "isub", "AND": "iand", "OR": "ior", "XOR": "ixor"}
SIGN = {**{v: k for k, v in FLOAT2.items()}, **{v: k for k, v in INT2.items()}}
CALLS = {"fmin": "MIN", "fmax": "MAX", "imin": "MIN", "imax": "MAX"}
FLOATS = {"fadd", "fsub", "fmul", "fmin", "fmax", "fpass", "fcomp", "trunc"}


class Mem(NamedTuple):
    """a word of memory: at an address (reg None), at I<reg> + 4 k, or (POST) at I<reg>, which then moves k words on"""
    reg: int | None
    k: int
    post: bool = False


class Op(NamedTuple):
    """OP: d = the register it writes (an R number, or ("I", n)); s = the registers it reads; k = a number (a constant, a shift);
    mem = a move's word; cond, target = a jump's"""
    op: str
    d: Any = None
    s: tuple = ()
    k: int | None = None
    mem: Mem | None = None
    cond: str = ""
    target: str = ""


class Label(NamedTuple):
    name: str


NUM = r"(-?(?:0x[0-9a-fA-F]+|\d+))"
RX = [(re.compile("^" + rx + "$"), make) for rx, make in (
    (rf"[RF](\d+) = {NUM}", lambda m: Op("const", int(m[1]), k=int(m[2], 0) & 0xFFFFFFFF)),
    (r"F(\d+) = F(\d+) ([-+*]) F(\d+)", lambda m: Op(FLOAT2[m[3]], int(m[1]), (int(m[2]), int(m[4])))),
    (r"R(\d+) = R(\d+) (\+|-|AND|OR|XOR) R(\d+)", lambda m: Op(INT2[m[3]], int(m[1]), (int(m[2]), int(m[4])))),
    (r"R(\d+) = R(\d+) ([-+]) 1", lambda m: Op("iinc" if m[3] == "+" else "idec", int(m[1]), (int(m[2]),))),
    (r"([RF])(\d+) = (MIN|MAX)\([RF](\d+), [RF](\d+)\)",
     lambda m: Op(("f" if m[1] == "F" else "i") + m[3].lower(), int(m[2]), (int(m[4]), int(m[5])))),
    (r"([RF])(\d+) = PASS [RF](\d+)", lambda m: Op("fpass" if m[1] == "F" else "ipass", int(m[2]), (int(m[3]),))),
    (r"COMP\(([RF])(\d+), [RF](\d+)\)", lambda m: Op("fcomp" if m[1] == "F" else "icomp", None, (int(m[2]), int(m[3])))),
    (r"R(\d+) = TRUNC F(\d+)", lambda m: Op("trunc", int(m[1]), (int(m[2]),))),
    (r"F(\d+) = FLOAT R(\d+) BY R(\d+)", lambda m: Op("float", int(m[1]), (int(m[2]), int(m[3])))),
    # (read and written back only: the units the packer packs, FASCIA's and CONTOUR's, have none of these)
    (r"F(\d+) = FLOAT R(\d+)", lambda m: Op("float0", int(m[1]), (int(m[2]),))),
    (r"F(\d+) = ABS F(\d+)", lambda m: Op("fabs", int(m[1]), (int(m[2]),))),
    (r"F(\d+) = CLIP F(\d+) BY F(\d+)", lambda m: Op("fclip", int(m[1]), (int(m[2]), int(m[3])))),
    (rf"M(\d+) = {NUM}", lambda m: Op("mconst", ("M", int(m[1])), k=int(m[2], 0) & 0xFFFFFFFF)),
    (r"S(\d+) = R(\d+)", lambda m: Op("tos", ("S", int(m[1])), (int(m[2]),))),
    (rf"R(\d+) = LSHIFT R(\d+) BY {NUM}", lambda m: Op("shift", int(m[1]), (int(m[2]),), k=int(m[3], 0))),
    (r"R(\d+) = LSHIFT R(\d+) BY R(\d+)", lambda m: Op("lshift", int(m[1]), (int(m[2]), int(m[3])))),
    (r"R(\d+) = ASHIFT R(\d+) BY R(\d+)", lambda m: Op("ashift", int(m[1]), (int(m[2]), int(m[3])))),
    (r"R(\d+) = R(\d+) \* R(\d+) \((SSI|SSF)\)", lambda m: Op(m[4].lower(), int(m[1]), (int(m[2]), int(m[3])))),
    (r"R(\d+) = EMUCLK", lambda m: Op("clock", int(m[1]))),
    (r"I(\d+) = [RF](\d+)", lambda m: Op("toi", ("I", int(m[1])), (int(m[2]),))),
    (r"R(\d+) = I(\d+)", lambda m: Op("fromi", int(m[1]), (("I", int(m[2])),))),
    (rf"I(\d+) = {NUM}", lambda m: Op("iconst", ("I", int(m[1])), k=int(m[2], 0) & 0xFFFFFFFF)),
    (r"([RFI])(\d+) = DM\((.+)\)", lambda m: Op("ld", ("I", int(m[2])) if m[1] == "I" else int(m[2]), mem=_mem(m[3]))),
    (r"DM\((.+)\) = ([RFI])(\d+)", lambda m: Op("st", None, ((("I", int(m[3])) if m[2] == "I" else int(m[3])),), mem=_mem(m[1]))),
)]
JUMP = re.compile(r"^(?:IF (\w+) )?JUMP (?:\(PC, 0x0\)|0x0);\s*// -> (\w+)\.$")
RET_ADDR = re.compile(r"^I12 = 0x0;\s*// return address - 1: (\w+)\. - 1$")
STEP = {"M6": 1, "M7": -1, "M5": 0}


def _mem(t: str) -> Mem:
    if m := re.fullmatch(r"I(\d+), (M\d)", t):
        return Mem(int(m[1]), STEP[m[2]] if m[2] in STEP else ("M", int(m[2][1:])), True)   # (another M: read back only)
    if m := re.fullmatch(r"M(\d), I(\d+)", t):
        return Mem(int(m[2]), ("M", int(m[1])))                                            # (a pre-modify by an M: the same)
    if m := re.fullmatch(rf"I(\d+), {NUM}", t):
        return Mem(int(m[1]), ("imm", int(m[2], 0)), True)                                  # (an immediate step: the same)
    if m := re.fullmatch(r"(-?\d+), I(\d+)", t):
        return Mem(int(m[2]), int(m[1]))
    return Mem(None, int(t, 0) & 0xFFFFFFFF)


DO = re.compile(rf"^LCNTR = (?:R(\d+)|{NUM}), DO (\w+)\. UNTIL LCE;$")


def _one(t: str) -> Op:
    if m := re.match(r"^IF (\w+) ([RF]\d+ = .+)$", t):
        return _one(m[2])._replace(cond=m[1])
    if t == "NOP" or re.match(r"^BIT (SET|CLR) MODE[12] 0x[0-9A-Fa-f]+$", t):
        return Op("mode", target=t)                # (read back only: the packed units set no mode bit)
    for rx, make in RX:
        if m := rx.match(t):
            return make(m)
    raise ValueError(f"no form of the units' text: {t!r}")


def _split(t: str) -> list[str]:
    """the operations of an instruction, at the commas outside its brackets"""
    out, depth, cur = [], 0, ""
    for ch in t:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and not depth:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return [*out, cur.strip()]


def parse(text: str) -> tuple[list[str], list]:
    """-> (the head: the comment lines and the section, as they are; the unit's Labels and lines [Op, ...])"""
    head: list[str] = []
    out: list[Any] = []
    for ln in text.splitlines():
        t = ln.strip()
        if not t or t.startswith(("//", ".SECTION")):
            if not out:
                head.append(ln)
            continue
        if t.startswith(".GLOBAL"):
            continue
        if m := re.match(r"^(\w+)\.:$", t):
            out.append(Label(m[1]))
        elif m := JUMP.match(t):
            out.append([Op("jump", cond=m[1] or "", target=m[2])])
        elif m := RET_ADDR.match(t):
            out.append([Op("ret_addr", ("I", 12), target=m[1])])
        elif m := DO.match(t):
            out.append([Op("do", None, (int(m[1]),) if m[1] else (), k=None if m[1] else int(m[2], 0), target=m[3])])
        elif t.split(";")[0] == "JUMP (M14, I12)":
            out.append([Op("ret", None, (("I", 12),))])
        else:
            out.append([_one(x) for x in _split(t.split(";")[0])])
    return head, out


def _r(x) -> str:
    return f"I{x[1]}" if isinstance(x, tuple) else f"R{x}"


def _at(m: Mem | None) -> str:
    assert m is not None
    if m.reg is None:
        return imm(m.k)
    if m.post:
        if isinstance(m.k, tuple):
            return f"I{m.reg}, M{m.k[1]}" if m.k[0] == "M" else f"I{m.reg}, {m.k[1]}"
        return f"I{m.reg}, {next(n for n, v in STEP.items() if v == m.k)}"
    return f"M{m.k[1]}, I{m.reg}" if isinstance(m.k, tuple) else f"{m.k}, I{m.reg}"


def show(o: Op) -> str:
    """one operation as text"""
    if o.op in ("fadd", "fsub", "fmul"):
        t = f"F{o.d} = F{o.s[0]} {SIGN[o.op]} F{o.s[1]}"
    elif o.op in INT2.values():
        t = f"R{o.d} = R{o.s[0]} {SIGN[o.op]} R{o.s[1]}"
    elif o.op in CALLS:
        c = "F" if o.op[0] == "f" else "R"
        t = f"{c}{o.d} = {CALLS[o.op]}({c}{o.s[0]}, {c}{o.s[1]})"
    elif o.op in ("fpass", "ipass"):
        c = "F" if o.op == "fpass" else "R"
        t = f"{c}{o.d} = PASS {c}{o.s[0]}"
    elif o.op in ("fcomp", "icomp"):
        c = "F" if o.op == "fcomp" else "R"
        t = f"COMP({c}{o.s[0]}, {c}{o.s[1]})"
    elif o.op in ("ssi", "ssf"):
        t = f"R{o.d} = R{o.s[0]} * R{o.s[1]} ({o.op.upper()})"
    else:
        t = _plain(o)
    return (f"IF {o.cond} " if o.cond else "") + t


def _imm(k: int | None) -> str:
    assert k is not None
    return imm(k)


def _plain(o: Op) -> str:
    by = {"const": lambda: f"R{o.d} = {_imm(o.k)}", "iconst": lambda: f"I{o.d[1]} = {_imm(o.k)}",
          "iinc": lambda: f"R{o.d} = R{o.s[0]} + 1", "idec": lambda: f"R{o.d} = R{o.s[0]} - 1",
          "trunc": lambda: f"R{o.d} = TRUNC F{o.s[0]}", "float": lambda: f"F{o.d} = FLOAT R{o.s[0]} BY R{o.s[1]}",
          "float0": lambda: f"F{o.d} = FLOAT R{o.s[0]}", "fabs": lambda: f"F{o.d} = ABS F{o.s[0]}",
          "fclip": lambda: f"F{o.d} = CLIP F{o.s[0]} BY F{o.s[1]}",
          "mconst": lambda: f"M{o.d[1]} = {_imm(o.k)}", "tos": lambda: f"S{o.d[1]} = R{o.s[0]}", "mode": lambda: o.target,
          "shift": lambda: f"R{o.d} = LSHIFT R{o.s[0]} BY {o.k}", "lshift": lambda: f"R{o.d} = LSHIFT R{o.s[0]} BY R{o.s[1]}",
          "ashift": lambda: f"R{o.d} = ASHIFT R{o.s[0]} BY R{o.s[1]}", "clock": lambda: f"R{o.d} = EMUCLK",
          "toi": lambda: f"I{o.d[1]} = R{o.s[0]}", "fromi": lambda: f"R{o.d} = I{o.s[0][1]}",
          "ld": lambda: f"{_r(o.d)} = DM({_at(o.mem)})", "st": lambda: f"DM({_at(o.mem)}) = {_r(o.s[0])}"}
    return by[o.op]()


def write(head: list[str], items: list, near: bool) -> str:
    """the unit's text again (NEAR: jumps relative to themselves, Engine.near_jumps)"""
    out = list(head)
    to = "(PC, 0x0)" if near else "0x0"
    for it in items:
        if isinstance(it, Label):
            out += [f".GLOBAL {it.name}.;", f"{it.name}.:"]
            continue
        o = it[0]
        if o.op == "jump":
            pre = f"IF {o.cond} " if o.cond else ""
            out.append(f"      {pre}JUMP {to};".ljust(40) + f"// -> {o.target}.")
        elif o.op == "ret_addr":
            out.append("      I12 = 0x0;".ljust(40) + f"// return address - 1: {o.target}. - 1")
        elif o.op == "ret":
            out.append("      JUMP (M14, I12);")
        elif o.op == "do":
            out.append(f"      LCNTR = {imm(o.k) if o.k is not None else _r(o.s[0])}, DO {o.target}. UNTIL LCE;")
        else:
            out.append("      " + ", ".join(show(x) for x in it) + ";")
    return "\n".join(out) + "\n"
