"""A loop's count in a register where the whole program leaves one free (2026-12-25, v16: ported from upstream's dnfw.perc.regs,
cafbb1eb with its audit F71 fix 01740cb1, and taught our program's shapes).

`Prog.loop` keeps its count in a scratch word: every pass loads it, takes one off, stores it and jumps. This pass runs on PERC's
whole program (every span joined: `program.program_spans`, after the constant pool, before `pair` and the outliner) and moves a
count into a register that is free there: neither read nor written in the loop's body nor in anything it calls, and holding
nothing that is read later. The load and the store go; the subtract and the jump stay as they were. No new instruction form.

Free is proved, not assumed: liveness over every line's successors, where

- a line this file does not know word for word reads every register and every word (and so does a SIMD region's every line,
  and a jump out of the text);
- a leaf call (`I12 = <return address - 1>; JUMP sub`, `dsl.Prog.call`) is its routine's summary: what the routine reads before
  it writes it, and what it may leave as it was (ours: upstream's flow sent every return to every caller, so what one call's
  return place needed was needed after all of them). A routine is every line reached from its start up to its returns: ours are
  not contiguous (the machine dispatch's bodies are in the unit spans, their common end back in perc.asm);
- a dispatch (`R12 = <TABLE - 1>; ...; I12 = Rk; JUMP (M14, I12)`: the machine steps' and the units' `md_<step>` tables) goes
  to every entry of its table (ours: upstream read it as a return nobody calls, which hid every unit's loops);
- a hardware loop (`LCNTR = Rk, DO end UNTIL LCE`) reads Rk, and its last instruction goes back to its first.

What the loop leaves after it is put back where something reads it (ours: upstream kept such a loop in memory): the count's 0 in
its word (one store after the loop) and in R0 (`R0 = 0x0;`, no flags). The flags after the loop are the subtract's, as before.
A loop whose body reads its count (its word or R0) keeps it; so does one that something outside it jumps into (audit F71), one
whose count is not a constant just before it (the PASS that would copy it sets the flags; F71), and one whose word lies within
REACH bytes after an address the program loads as an immediate (an index may reach it; F71), unless a FENCE lies between: the
start of a run of named words above the last array below it (program.v16_passes: the Monomachine render scratch's words).
Run mode never sees the text: the SHARC runner holds the assembled code to the model bit for bit.
"""
from __future__ import annotations

import re

from .pair import _Op

ALL = (1 << 16) - 1
REACH = 0x100            # (upstream: 0x10) an immediate address this close below a count's word keeps the word in memory
_LABEL = re.compile(r"^(\S+)\.:$")
_JUMP = re.compile(r"^(IF \w+ )?JUMP 0x0;$")
_ABS = re.compile(r"^(IF \w+ )?JUMP 0x[0-9a-f]+;$")
_IF = re.compile(r"^IF \w+ (.*)$")
_CALL = re.compile(r"^I12 = 0x0;$")
_RET = "JUMP (M14, I12);"
_MEM = re.compile(r"DM\((-?0x[0-9a-f]+)\)")
_IMM = re.compile(r"= (-?0x[0-9a-f]+);$")
_SPLIT = re.compile(r"\b(?:DM|MIN|MAX|COMP)\([^)]*\)")
_DO = re.compile(r"^LCNTR = R(\d+), DO (\S+)\. UNTIL LCE;$")
_TABLE = re.compile(r"^R12 = 0x0;$")
_MODE_SET = re.compile(r"^BIT SET MODE1 ")
_MODE_CLR = re.compile(r"^BIT CLR MODE1 ")

# our generator's forms that upstream's reader does not know: (pattern, the written register's group, the read ones' groups)
_OURS = [
    (re.compile(r"^[RF](\d+) = I\d+$"), 1, ()),
    (re.compile(r"^[RF](\d+) = -[RF](\d+)$"), 1, (2,)),
    (re.compile(r"^[RF](\d+) = ABS [RF](\d+)$"), 1, (2,)),
    (re.compile(r"^[RF](\d+) = FEXT [RF](\d+) BY \d+:\d+$"), 1, (2,)),
    (re.compile(r"^[RF](\d+) = EMUCLK$"), 1, ()),
    (re.compile(r"^[RF](\d+) = DM\(I\d+, M\d+\)$"), 1, ()),
    (re.compile(r"^DM\(I\d+, M\d+\) = [RF](\d+)$"), None, (1,)),
    (re.compile(r"^NOP$"), None, ()),
]
_ABS_W = re.compile(r"^DM\((-?0x[0-9a-f]+)\) = [IM]\d+$")
_ABS_R = re.compile(r"^[IM]\d+ = DM\((-?0x[0-9a-f]+)\)$")


def _parts(code: str) -> list[str]:
    held = _SPLIT.sub(lambda m: m.group(0).replace(", ", "\0"), code)
    return [q.replace("\0", ", ").strip() for q in held.split(", ")]


class _Line:
    __slots__ = ("code", "note", "use", "df", "regs", "known", "mem_r", "mem_w", "target", "end", "ret", "table", "do")

    def __init__(self, raw: str):
        code, _, note = raw.partition("//")
        self.code, self.note = code.strip(), note.strip()
        self.use = self.df = self.regs = 0
        self.known, self.mem_r, self.mem_w, self.target, self.end, self.ret = True, None, None, None, False, None
        self.table = None                     # a dispatch's table label (on its JUMP (M14, I12))
        self.do = None                        # a hardware loop's end label (on its LCNTR line)

    def unknown(self) -> None:
        self.known, self.use, self.regs, self.df = False, ALL, ALL, 0


def _part(q: str):
    """(written, read, word read, word written) of one part of a line, or None"""
    op = _Op(q, "")
    if op.kind is not None:
        a = _MEM.search(q)
        return (sum(1 << int(x[1:]) for x in op.w if x[0] == "r"), sum(1 << int(x[1:]) for x in op.r if x[0] == "r"),
                a[1] if a and not q.startswith("DM(") else None, a[1] if a and q.startswith("DM(") else None)
    for rx, w, rs in _OURS:
        m = rx.match(q)
        if m:
            return (1 << int(m[w])) if w else 0, sum(1 << int(m[g]) for g in rs), None, None
    m = _ABS_W.match(q)
    if m:
        return 0, 0, None, m[1]
    m = _ABS_R.match(q)
    if m:
        return 0, 0, m[1], None
    return None


def _read(ln: _Line) -> None:
    c = ln.code
    if not c or c.startswith(".") or _LABEL.match(c):
        return
    if _JUMP.match(c):
        ln.target = ln.note.removeprefix("-> ").rstrip(".") if ln.note.startswith("-> ") else ln.note.split(" ")[0].rstrip(".")
        ln.end = not c.startswith("IF")
        return
    if _CALL.match(c):
        if "return address - 1: " not in ln.note:
            ln.unknown()
            return
        ln.ret = ln.note.split("return address - 1: ")[1].split(". - 1")[0]
        return
    if c == _RET:
        ln.end = True
        return
    if _ABS.match(c):
        ln.use, ln.end = ALL, not c.startswith("IF")
        return
    m = _DO.match(c)
    if m:
        ln.use = ln.regs = 1 << int(m[1])
        ln.do = m[2]
        return
    m = _IF.match(c)
    body = m[1] if m else c
    for q in _parts(body.rstrip(";")):
        got = _part(q)
        if got is None:
            ln.unknown()
            return
        w, r, mr, mw = got
        ln.use |= r | (w if m else 0)                # (a conditional write may leave the old value)
        ln.df |= w
        ln.regs |= r | w
        if mr:
            ln.mem_r = mr
        if mw:
            ln.mem_w = mw


def _lines(raw: list[str]) -> list[_Line]:
    ls = [_Line(x) for x in raw]
    simd = False
    for ln in ls:
        _read(ln)
        if _MODE_SET.match(ln.code):
            simd = True
        if simd and ln.code and not ln.code.startswith(".") and not _LABEL.match(ln.code):
            ln.unknown()                                 # (a SIMD region: every move is two, every compute PEy's too)
        if _MODE_CLR.match(ln.code):
            simd = False
    return ls


def _tables(ls: list[_Line], at: dict) -> dict[int, list[int]]:
    """each dispatch's JUMP (M14, I12) -> its table's entries (their JUMP lines)"""
    out = {}
    for k, ln in enumerate(ls):
        if ln.code != _RET:
            continue
        j = k - 1
        while j >= 0 and not ls[j].code:
            j -= 1
        if not re.match(r"^I12 = R\d+;$", ls[j].code):
            continue
        name = None
        for q in range(j - 1, max(-1, j - 12), -1):
            if _LABEL.match(ls[q].code) or ls[q].target is not None or ls[q].end:
                break
            if _TABLE.match(ls[q].code) and "return address - 1: " in ls[q].note:
                name = ls[q].note.split("return address - 1: ")[1].split(". - 1")[0]
                break
        if name is None or name not in at:
            continue
        rows, q = [], at[name] + 1
        while q < len(ls) and (not ls[q].code or ls[q].code.startswith(".")):
            q += 1
        while q < len(ls) and ls[q].code == "JUMP 0x0;":
            rows.append(q)
            q += 1
        if rows:
            out[k] = rows
            ln.table = name
    return out


def _call_at(ls: list[_Line], k: int) -> int:
    """a leaf call's JUMP line (the call starts at K, its `I12 = ...` line)"""
    j = k + 1
    while ls[j].target is None:
        j += 1
    return j


def _solve(nodes: list[int], succ, use, df, calls, summ, ret_out) -> dict[int, int]:
    """live before each of NODES (in program order): a call's line takes its routine's summary (gen, through), so what
    is live after one call does not leak to the others; a routine's return takes RET_OUT(k, live)"""
    live = {k: 0 for k in nodes}
    rets = {k for k in nodes if k in ret_out.lines}
    changed = True
    while changed:
        changed = False
        for k in reversed(nodes):
            if k in calls:
                name, back = calls[k]
                gen, through = summ[name]
                v = gen | live.get(back, 0) & through
            elif k in rets:
                v = use[k] | ret_out(k, live) & ~df[k]
            else:
                out = 0
                for s in succ[k]:
                    out |= live.get(s, 0)
                v = use[k] | out & ~df[k]
            if v != live[k]:
                live[k], changed = v, True
    return live


class _RetOut:
    def __init__(self, lines, fn):
        self.lines, self.fn = lines, fn

    def __call__(self, k, live):
        return self.fn(k, live)


def _flow(ls: list[_Line]):
    """the program's control flow and what is live before each line -> (live, succ, at, routines, bit, every)

    A leaf call's line is summarised by its routine (what the routine reads before it writes it, and what it may leave
    as it was: upstream's flow merged every call of a routine, so a word live after one call was live after all)."""
    n, at = len(ls), {}
    for k, ln in enumerate(ls):
        m = _LABEL.match(ln.code)
        if m:
            at[m[1]] = k
    tables = _tables(ls, at)
    do_back = {}                                         # a hardware loop's last instruction -> its first
    for k, ln in enumerate(ls):
        if ln.do is not None and ln.do in at:
            last = at[ln.do] + 1
            while last < n and (not ls[last].code or ls[last].code.startswith(".")):
                last += 1
            first = k + 1
            while first < n and (not ls[first].code or ls[first].code.startswith(".") or _LABEL.match(ls[first].code)):
                first += 1
            do_back[last] = first
    calls: dict[int, tuple[str, int]] = {}               # a call's first line -> (routine, the line its return goes to)
    for k, ln in enumerate(ls):
        if ln.ret is not None:
            nm = ls[_call_at(ls, k)].target
            if nm in at and ln.ret in at:
                calls[k] = (nm, at[ln.ret])
    words = sorted({w for ln in ls for w in (ln.mem_r, ln.mem_w) if w})
    bit = {w: 1 << (16 + k) for k, w in enumerate(words)}
    every = ALL | sum(bit.values())

    def plain_succ(k: int) -> list[int]:
        ln, s = ls[k], []
        if ln.target is not None and ln.target in at:
            s.append(at[ln.target])
        if k in tables:
            s += tables[k]
        if not ln.end and k + 1 < n:
            s.append(k + 1)
        if k in do_back:
            s.append(do_back[k])
        return s

    # each routine: the lines reached from its start, a call inside stepping over to its return place, up to its returns
    routines: dict[str, tuple[set[int], set[int]]] = {}
    inner: dict[str, set[str]] = {}
    for name in {nm for nm, _b in calls.values()}:
        seen, rets, stack, sub = set(), set(), [at[name]], set()
        while stack:
            k = stack.pop()
            if k in seen:
                continue
            seen.add(k)
            ln = ls[k]
            if ln.code == _RET and k not in tables:
                rets.add(k)
                continue
            if k in calls:                               # a nested call: on at its return place
                sub.add(calls[k][0])
                stack.append(calls[k][1])
                continue
            stack.extend(plain_succ(k))
        routines[name], inner[name] = (seen, rets), sub
    owners: dict[int, list[str]] = {}
    for name, (_body, rets) in routines.items():
        for r in rets:
            owners.setdefault(r, []).append(name)
    back: dict[str, list[int]] = {}
    for _k, (nm, r) in calls.items():
        back.setdefault(nm, []).append(r)
    succ, use, df = [], [], []
    for k, ln in enumerate(ls):
        u = every if not ln.known or _ABS.match(ln.code) and ln.target is None else ln.use | (bit[ln.mem_r] if ln.mem_r else 0)
        d = 0 if _IF.match(ln.code) else ln.df | (bit[ln.mem_w] if ln.mem_w else 0)
        s = plain_succ(k)
        if ln.target is not None and ln.target not in at:
            u = every
        if ln.code == _RET and k not in tables and k not in owners:
            u = every                                    # (a return nobody calls: it goes where we cannot see)
        if not ln.end and k + 1 >= n:
            u = every
        succ.append(s)
        use.append(u)
        df.append(d)
    # the routines' summaries, the routines they call first (a cycle: everything read, nothing written)
    summ: dict[str, tuple[int, int]] = {}
    busy: set[str] = set()

    def summary(name: str) -> tuple[int, int]:
        if name in summ:
            return summ[name]
        if name in busy:
            return every, every
        busy.add(name)
        for sub in sorted(inner[name]):
            summ[sub] = summary(sub)
        body, rets = routines[name]
        nodes = sorted(body)
        gen = _solve(nodes, succ, use, df, calls, summ, _RetOut(rets, lambda k, live: 0))[at[name]]
        through = _solve(nodes, succ, use, df, calls, summ, _RetOut(rets, lambda k, live: every))[at[name]]
        busy.discard(name)
        summ[name] = (gen, through)
        return summ[name]
    for name in sorted(routines):
        summary(name)
    owned = {r for r in owners}
    live_d = _solve(list(range(n)), succ, use, df, calls, summ, _RetOut(
        owned, lambda k, live: _or(live.get(r, 0) for nm in owners[k] for r in back[nm])))
    live = [live_d[k] for k in range(n)]
    return live, succ, at, routines, bit, every


def _or(xs) -> int:
    v = 0
    for x in xs:
        v |= x
    return v


def counts(text: str, stats: dict | None = None, fences: tuple[int, ...] = ()) -> str:
    """TEXT with the counts it can move in registers; the same program. FENCES: addresses where a run of named words
    starts after the last array below it (an array walk ends before it), so an immediate below a fence reaches no word above it"""
    raw = text.splitlines()
    ls = _lines(raw)
    n = len(ls)
    live, succ, at, routines, bit, every = _flow(ls)
    # the loops: label L; ...; R0 = DM(c); R0 = R0 - 1; DM(c) = R0; IF NE JUMP L; before L: DM(c) = R0 after R0 = N
    real = [k for k in range(n) if ls[k].code and not ls[k].code.startswith(".")]
    where = {k: q for q, k in enumerate(real)}
    found = []
    refused = {"entered": 0, "indexed": 0, "body": 0, "live": 0, "free": 0, "const": 0, "jumps": 0}
    imms = sorted({int(m[1], 16) & 0xFFFFFFFF for ln in ls for m in [_IMM.search(ln.code)] if m and not ln.code.startswith("DM(")})
    jumps = [(k, s) for k in range(n) for s in succ[k] if s != k + 1]
    jumps += [(k, at[ln.ret]) for k, ln in enumerate(ls) if ln.ret in at]
    for q in range(3, len(real)):
        k = real[q]
        ln = ls[k]
        if ln.code != "IF NE JUMP 0x0;" or ln.target not in at or at[ln.target] >= k:
            continue
        top = at[ln.target]
        a, b, c = (real[q - 3 + x] for x in range(3))
        w = ls[a].mem_r
        if not (w and ls[a].code == f"R0 = DM({w});" and ls[b].code == "R0 = R0 - 1;" and ls[c].code == f"DM({w}) = R0;"):
            continue
        p = where[top]
        if p < 1 or ls[real[p - 1]].code != f"DM({w}) = R0;":
            continue
        found.append((k - top, top, k, a, b, c, real[p - 1], w))
    drop: set[int] = set()
    new: dict[int, str] = {}
    extra = [0] * n                                      # registers this pass has given lines
    done = tails = 0
    why: list[tuple[int, str]] = []
    for _size, top, end, a, b, c, init, w in sorted(found):
        # the body: every line reached from the top (a call: its routine's lines), up to the loop's jump back
        body, ok, stack, called = set(), True, [top], set()
        while stack:
            k = stack.pop()
            if k in body:
                continue
            body.add(k)
            ln = ls[k]
            if k == end:
                continue                                 # (its fall-through is the way out)
            if ln.ret is not None:
                j = k + 1
                while ls[j].target is None:
                    j += 1
                nm = ls[j].target
                if nm not in routines:
                    ok = False
                    break
                called.add(nm)
                body.update(range(k + 1, j + 1))
                stack.append(at[ln.ret])
                continue
            if ln.code == _RET and ln.table is None:
                ok = False                               # (a return inside the loop: it leaves it)
                break
            for s in succ[k]:
                if not top <= s <= end:
                    ok = False                           # a way out of the loop but its end
                stack.extend([s] if top <= s <= end else [])
            if not ln.known or (ln.target is not None and ln.target not in at):
                ok = False
        lines = set(body)
        for nm in called:
            lines |= routines[nm][0]
        used = 0
        for k in lines:
            ln = ls[k]
            if k not in (a, b, c):
                used |= ln.regs | extra[k]
                ok &= ln.known and ln.mem_r != w and ln.mem_w != w
        if not ok:
            refused["body"] += 1
            why.append((top, "body"))
            continue
        after = live[end + 1] if end + 1 < n else every
        # the body reads no count left in R0 (the previous pass's). What the loop left after it, the word's 0 and R0's 0,
        # is put back after it where something may read it (ours: upstream refused such a loop)
        if live[top] & 1:
            refused["live"] += 1
            why.append((top, "live"))
            continue
        if sum(1 for ln in ls if ln.target == _LABEL.match(ls[top].code)[1]) != 1:
            refused["jumps"] += 1
            why.append((top, "jumps"))
            continue
        # audit F71: nothing outside the loop, and no routine it calls, may jump into it past its top
        if any(top < t <= end and k not in lines for k, t in jumps):
            refused["entered"] += 1
            why.append((top, "entered"))
            continue
        # and no address is loaded within REACH below the count's word: its other readers must all be in sight
        wv = int(w, 16) & 0xFFFFFFFF
        if any(0 <= wv - v < REACH and not any(v < f <= wv for f in fences) for v in imms):
            refused["indexed"] += 1
            why.append((top, "indexed"))
            continue
        free = [r for r in range(15, -1, -1) if not (used | live[top] | after | extra[top]) >> r & 1]
        if not free:
            refused["free"] += 1
            why.append((top, "free"))
            continue
        r = free[0]
        const = init - 1
        while not ls[const].code:
            const -= 1
        m = re.match(r"^R0 = (-?0x[0-9a-f]+);$", ls[const].code)
        if not (m and not extra[init] and int(m[1], 16) > 0):
            refused["const"] += 1
            why.append((top, "const"))                        # (audit F71: a PASS to copy the count would set the flags)
            continue
        new[const] = f"      R{r} = {m[1]};" + (f"   // {ls[const].note}" if ls[const].note else "")
        drop.add(init)
        new[b] = f"      R{r} = R{r} - 1;"
        drop |= {a, c}
        tail = ([f"      DM({w}) = R{r};"] if after & bit[w] else []) + (["      R0 = 0x0;"] if after & 1 and r != 0 else [])
        if tail:
            new[end] = new.get(end, raw[end]) + "\n" + "\n".join(tail)
            tails += 1
        for k in lines | set(range(const, min(n, end + 2))):
            extra[k] |= 1 << r                           # (a routine called in the loop keeps off it too)
        done += 1
    if stats is not None:
        stats.update(loops=len(found), moved=done, tails=tails, refused=refused, why=[(raw[k].strip(), r) for k, r in why])
    return "\n".join(new.get(k, raw[k]) for k in range(n) if k not in drop) + "\n"


EDGE = "      SPAN_EDGE;"                                # between two spans: an unknown line (reads everything)


def whole(spans: dict[str, list[str]], stats: dict | None = None, fences: tuple[int, ...] = ()) -> dict[str, list[str]]:
    """counts() over every span at once (one program: their jumps reach each other by label); each span's lines back"""
    names = list(spans)
    joined = []
    for name in names:
        joined.append(f"// @@span {name}")
        joined.extend(spans[name])
        joined.append(EDGE)
    out = counts("\n".join(joined) + "\n", stats, fences).splitlines()
    res: dict[str, list[str]] = {}
    cur = None
    for ln in out:
        if ln.startswith("// @@span "):
            cur = ln[len("// @@span "):]
            res[cur] = []
        elif ln != EDGE:
            res[cur].append(ln)
    assert list(res) == names
    return res
