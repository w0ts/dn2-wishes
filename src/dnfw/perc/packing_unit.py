# SPDX-License-Identifier: AGPL-3.0-or-later
"""One step of an engine's unit span made into a unit RIFT's packer takes, and its packed text made into the step again.

A unit span (u_<slug>, the wishes lamp's: dnfw.md.voice._syn_units) holds its engine's steps (init, trig, render, host), each
entered at its own label from PERC's dispatch table and leaving by a JUMP to the step's end in the base
(wr_pk_md_<step>_end_N, an import). The packer takes one entry and leaves by a return, so for a step (`adapt`):
- the JUMPs out of the span to a step's end go to LEAVE, a block of the step's own that returns as a RIFT unit does: its return
  address loaded from RET_WORD (`R12 = DM(RET_WORD); I12 = R12; JUMP (M14, I12)`);
- every base routine the span calls (wr_pk_sub_*, a leaf) is copied in after it, so the packer may inline it.
While it packs (`exit_live`), the registers the base reads after the step (a family's LIVE_OUT) are read at that return, so they
end where they were. `restore` undoes the rest on the packed text: LEAVE's two moves go, its return becomes the JUMP to the step's
end again, and every label but the entry gets the step's suffix (one span holds all the steps, each with its own copies). The
proof runs the adapted texts (dnfw.rift.packer.execute stops at RET_WORD's return)."""
from __future__ import annotations

import contextlib
import dataclasses
import re

RET_WORD = 0x3F000000                      # LEAVE's return address (execute.Machine.run's ret_word); no such word in the build
LEAVE = "pq_leave"
STEPS = ("init", "trig", "render", "host")
_LABEL = re.compile(r"^(\w+)\.:$")
_TO = re.compile(r"// -> (\w+)\.")
_END = re.compile(r"^wr_\w+?_md_(init|trig|render|host)_end_\d+$")
_RET_LD = re.compile(rf"^R(\d+) = DM\({RET_WORD:#x}\)$")
_TO_I12 = re.compile(r"^I12 = R(\d+)$")


@dataclasses.dataclass(frozen=True)
class Step:
    """one step of a span: ENTRY its label, END the base label it leaves to"""
    name: str
    entry: str
    end: str


def labels(text: str) -> list[str]:
    return [m[1] for ln in text.splitlines() if (m := _LABEL.match(ln.strip()))]


def targets(text: str) -> set[str]:
    return {m[1] for ln in text.splitlines() if (m := _TO.search(ln))}


def steps(span: str, text: str) -> list[Step]:
    """the steps of unit span SPAN (u_<slug>), each with the end it leaves to"""
    own = labels(text)
    slug = span[2:]
    out = []
    for st in STEPS:
        entry = [n for n in own if re.fullmatch(rf"wr_\w+?_u_{slug}_{st}_\d+", n)]
        if not entry:
            continue
        assert len(entry) == 1, (span, st, entry)
        end = [t for t in targets(text) if (m := _END.match(t)) and m[1] == st]
        assert len(end) == 1, (span, st, end)
        out.append(Step(st, entry[0], end[0]))
    return out


def subroutine(name: str, texts: dict[str, str]) -> str:
    """base routine NAME's text (its label to its JUMP (M14, I12)), from whichever span holds it"""
    for text in texts.values():
        lines = text.splitlines()
        at = next((k for k, ln in enumerate(lines) if ln.strip() == f"{name}.:"), None)
        if at is None:
            continue
        end = next(k for k in range(at, len(lines)) if lines[k].split("//")[0].strip() == "JUMP (M14, I12);")
        return "\n".join([f".GLOBAL {name}.;", *lines[at:end + 1]]) + "\n"
    raise KeyError(f"no span holds {name}")


def adapt(span_text: str, texts: dict[str, str]) -> str:
    """SPAN_TEXT as one unit for the packer (every step's end -> LEAVE, the base routines it calls copied in); TEXTS: the
    program's spans (the base routines' homes). The packer is given one step's entry: what no way leads to drops"""
    own = set(labels(span_text))
    body = []
    for ln in span_text.splitlines():
        m = _TO.search(ln)
        if m and _END.match(m[1]):
            ln = ln.replace(f"// -> {m[1]}.", f"// -> {LEAVE}.")
        body.append(ln)
    text = "\n".join(body) + "\n"
    copied: list[str] = []
    while True:
        need = sorted(t for t in targets(text + "".join(copied)) if t not in own and t != LEAVE)
        if not need:
            break
        for name in need:
            copied.append(subroutine(name, texts))
            own.add(name)
    leave = [f".GLOBAL {LEAVE}.;", f"{LEAVE}.:", f"      R12 = DM({RET_WORD:#x});", "      I12 = R12;", "      JUMP (M14, I12);"]
    return text + "".join(copied) + "\n".join(leave) + "\n"


def _split(t: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in t:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and not depth:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return [*out, cur.strip()]


def _blocks(lines: list[str]) -> list[tuple[int, int]]:
    """[first, last + 1) of each run of lines from a label to the next"""
    starts = [0] + [k for k, ln in enumerate(lines) if _LABEL.match(ln.split("//")[0].strip())]
    return [(a, b) for a, b in zip(starts, [*starts[1:], len(lines)]) if b > a]


def restore(packed: str, step: Step) -> str:
    """the packed adapted text as the step again (see the module's doc)"""
    lines = packed.splitlines()
    drop: set[tuple[int, int]] = set()            # (line, operation) of LEAVE's two moves
    leaving: set[int] = set()
    for a, b in _blocks(lines):
        ops = {k: _split(lines[k].split("//")[0].strip().rstrip(";")) for k in range(a, b)
               if lines[k].startswith("      ") and not lines[k].strip().startswith("//")}
        loads = {int(m[1]): (k, j) for k, os_ in ops.items() for j, o in enumerate(os_) if (m := _RET_LD.match(o))}
        if not loads:
            continue
        rets = [k for k, os_ in ops.items() if os_ == ["JUMP (M14, I12)"]]
        moves = [(k, j, int(m[1])) for k, os_ in ops.items() for j, o in enumerate(os_) if (m := _TO_I12.match(o))]
        assert len(loads) == 1 and len(moves) == 1 and len(rets) == 1, f"{step.entry}: LEAVE's moves at {a}"
        k, j, r = moves[0]
        assert r in loads and loads[r][0] < k < rets[0], f"{step.entry}: LEAVE's I12 is not RET_WORD's"
        drop |= {loads[r], (k, j)}
        leaving.add(rets[0])
    assert leaving, f"{step.entry}: no way out"
    names = set(labels(packed)) - {step.entry}
    rename = re.compile(r"\b(" + "|".join(sorted(map(re.escape, names), key=len, reverse=True)) + r")\.") if names else None
    suffix = f"_q{step.name[0]}"
    out = []
    for k, ln in enumerate(lines):
        if k in leaving:
            out.append("      JUMP 0x0;".ljust(40) + f"// -> {step.end}.")
            continue
        if any(x[0] == k for x in drop):
            code, _, note = ln.partition("//")
            keep = [o for j, o in enumerate(_split(code.strip().rstrip(";"))) if (k, j) not in drop]
            if not keep:
                continue
            ln = "      " + ", ".join(keep) + ";" + (f"   //{note}" if note else "")
        if rename is not None:
            ln = rename.sub(lambda m: f"{m[1]}{suffix}.", ln)
        out.append(ln)
    return "\n".join(out) + "\n"


@contextlib.contextmanager
def exit_live(regs: tuple):
    """while packing: REGS are read where the unit leaves (the base reads them after the step), so they end where they were"""
    from ..rift.packer import flow as F
    was = F.Live
    more = frozenset(regs)

    class Live(was):                            # (the packer's own, with LAST widened)
        def __init__(self, bs, rg, last=(), addr=None) -> None:
            super().__init__(bs, rg, frozenset(last) | more, addr)
    F.Live = Live
    try:
        yield
    finally:
        F.Live = was


PROBE = 0x3F000100                         # the probes' words (never in the packed text: they go before anything else sees them)


def _rename(o, perm: dict[int, int]):
    """O with every index register I0..I5 renamed by PERM"""
    def reg(x):
        return ("I", perm.get(x[1], x[1])) if isinstance(x, tuple) and x[0] == "I" else x
    new = o._replace(s=tuple(reg(x) for x in o.s)) if o.s else o
    if isinstance(o.d, tuple):
        new = new._replace(d=reg(o.d))
    if o.mem and o.mem.reg is not None:
        new = new._replace(mem=o.mem._replace(reg=perm.get(o.mem.reg, o.mem.reg)))
    return new


@contextlib.contextmanager
def pinned_index(entry: str, live_out: tuple):
    """while packing: the index registers the step is entered with (the base set them) and those in LIVE_OUT where it leaves
    keep their numbers. The packer's index_webs gives every pointer out again (a RIFT unit sets its own); here it does so, then
    every register is renamed so that the pointer read at the entry (or at a way out) is in its own register again. A probe
    (a store of the register, removed at once) marks where; no renaming that does so: False (the packer stops)"""
    from ..rift.packer import flow as F
    from ..rift.packer import passes as P
    from ..rift.packer.text import Mem as TMem
    from ..rift.packer.text import Op as TOp
    was = P.index_webs
    outs = [x[1] for x in live_out if isinstance(x, tuple)]

    def index_webs(bs, rg, base, last=(4, 5)) -> bool:
        live = F.Live(bs, rg)
        ins = sorted(r[1] for r in live.into[entry] if isinstance(r, tuple) and r[0] == "I" and r[1] < 6)
        exits = [n for n, b in bs.items() if b.kind == "ret" and not live.backs.get(n)]
        work = {n: dataclasses.replace(b, ops=list(b.ops)) for n, b in bs.items()}

        def probe(r: int):
            return TOp("st", None, (("I", r),), mem=TMem(None, PROBE + 4 * r))
        work[entry].ops = [*(probe(r) for r in ins), *work[entry].ops]
        for n in exits:
            work[n].ops = [*work[n].ops, *(probe(r) for r in outs)]
        if not was(work, rg, base, last):
            return False
        want: dict[int, int] = {}
        head = work[entry].ops[:len(ins)]
        work[entry].ops = work[entry].ops[len(ins):]
        tails = []
        for n in exits:
            tails += work[n].ops[len(work[n].ops) - len(outs):]
            work[n].ops = work[n].ops[:len(work[n].ops) - len(outs)]
        for p in [*head, *tails]:
            got, own = p.s[0][1], (p.mem.k - PROBE) // 4
            if want.setdefault(got, own) != own:
                return False
        if len(set(want.values())) != len(want) or base in want or base in want.values():
            return False
        perm = dict(want)
        free_from = [r for r in range(6) if r != base and r not in perm]
        free_to = [r for r in range(6) if r != base and r not in perm.values()]
        perm.update(zip(free_from, free_to))
        for n, b in work.items():
            bs[n].ops = [_rename(o, perm) for o in b.ops]
            if bs[n].test is not None:
                bs[n].test = _rename(bs[n].test, perm)
        return True
    P.index_webs = index_webs
    try:
        yield
    finally:
        P.index_webs = was


@contextlib.contextmanager
def no_address_pool(is_address):
    """while packing: the packer's constant pool leaves out every constant IS_ADDRESS names (a lamp's base address must stay in
    the code, where lamps.c fills it in: dnfw.waverider.imports)"""
    from ..rift.packer import passes as P
    was = P.pool

    def pool(*a, **k):
        return [x for x in was(*a, **k) if not is_address(x[1])]
    P.pool = pool
    try:
        yield
    finally:
        P.pool = was
