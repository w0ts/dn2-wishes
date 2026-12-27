# SPDX-License-Identifier: AGPL-3.0-or-later
"""The forms of our engines' text that RIFT's packer (dnfw.rift.packer) does not read yet, added to it from outside: its reader
(text), its writer (text.show), its value analysis (flow) and its executor (execute) learn them here, its files untouched.

    F2 = FLOAT R3;           float1   the signed integer, exactly as FLOAT R3 BY 0 (dnfw.perc.dsl float0)
    F2 = ABS F3;             fabs     the sign bit cleared, a NaN all ones (dsl fabs_)
    R2 = R3 XOR R4;          ixor     (dsl iop "XOR")
    R2 = -R3;                ineg     the two's complement
    R2 = FIX F3 BY R4;       fix      F3 x 2^R4 to the nearest integer, a tie to even, clamped; not finite: 0 (dsl fix_by)

Each is one ALU operation (the scheduler gives it a compute slot of its own, never beside a multiply) that sets the flags from
its result (a conditional jump may test them). The semantics are the DSL run mode's, which the SHARC runner holds the DSP to.
install() is idempotent; every extension is named in EXTRA, so the RIFT session can take them over as they are."""
from __future__ import annotations

import math
import re
from typing import Any

from ..rift.packer import execute as X
from ..rift.packer import flow as F
from ..rift.packer import text as T
from ..rift.perc.dsl import bits, f32, flt, s32

M32 = 0xFFFFFFFF


def _fabs(a: int) -> int:
    return M32 if math.isnan(flt(a)) else a & 0x7FFFFFFF


def _float1(a: int) -> int:
    return bits(f32(float(s32(a))))


def _fix(a: int, s: int) -> int:
    x = flt(a)
    v = round(x * 2.0 ** s32(s)) if math.isfinite(x) else 0
    return max(-(1 << 31), min((1 << 31) - 1, v)) & M32


# name -> (its reader's form, how an Op is made of a match, how it is written, its execution, float flags?)
EXTRA: dict[str, tuple[str, Any, Any, Any, bool]] = {
    "float1": (r"F(\d+) = FLOAT R(\d+)", lambda m: T.Op("float1", int(m[1]), (int(m[2]),)),
               lambda o: f"F{o.d} = FLOAT R{o.s[0]}", _float1, True),
    "fabs": (r"F(\d+) = ABS F(\d+)", lambda m: T.Op("fabs", int(m[1]), (int(m[2]),)),
             lambda o: f"F{o.d} = ABS F{o.s[0]}", _fabs, True),
    "ixor": (r"R(\d+) = R(\d+) XOR R(\d+)", lambda m: T.Op("ixor", int(m[1]), (int(m[2]), int(m[3]))),
             lambda o: f"R{o.d} = R{o.s[0]} XOR R{o.s[1]}", lambda a, b: a ^ b, False),
    "ineg": (r"R(\d+) = -R(\d+)", lambda m: T.Op("ineg", int(m[1]), (int(m[2]),)),
             lambda o: f"R{o.d} = -R{o.s[0]}", lambda a: -a & M32, False),
    "fix": (r"R(\d+) = FIX F(\d+) BY R(\d+)", lambda m: T.Op("fix", int(m[1]), (int(m[2]), int(m[3]))),
            lambda o: f"R{o.d} = FIX F{o.s[0]} BY R{o.s[1]}", _fix, False),
}
_DONE: list[bool] = []


def install() -> None:
    """the packer reads, writes, analyses and runs EXTRA's forms (once a process)"""
    if _DONE:
        return
    for name, (form, make, _show, run, floats) in EXTRA.items():
        T.RX.insert(0, (re.compile("^" + form + "$"), make))
        X.DO[name] = run
        (X.FLAG_F if floats else X.FLAG_I).add(name)
        F.ALU.add(name)
        F.PURE.add(name)
        (F.FLAGS_F if floats else F.FLAGS_I).add(name)
    plain_show = T.show

    def show(o: T.Op) -> str:
        if o.op in EXTRA:
            return (f"IF {o.cond} " if o.cond else "") + EXTRA[o.op][2](o)
        return plain_show(o)
    T.show = show
    _DONE.append(True)
