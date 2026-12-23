"""2026-11-28 (DSP room for the debug monitor's DSP half; the upload had 201 B left): runs that repeat in PERC's
EVENT code, outlined into leaf subroutines, over the event spans (perc2a.asm, perc2b.asm: code only a knob change,
a note or a type switch runs; never a block's steady work).

A run is outlined when its text repeats (the same instructions, comments aside) and it is

- straight-line: no label inside it (control can enter only at its first instruction), no JUMP / CALL / RTS / DO /
  loop counter / mode change / NOP, no return-address load (a `// ->` or `return address` note), no I12 in it, and
  not inside a DO loop or a SIMD region;
- at a point where I12 is DEAD: every path from its first instruction writes I12 before it reads it
  (`flow._Flow.dead` with `flow._use_i12`: a leaf subroutine's body, which still holds its caller's return in I12 up
  to `JUMP (M14, I12)`, is never outlined from; neither is anything whose path leaves through an absolute jump, which
  the text does not tell us where). PERC saves I12 at its entry and restores it at its exit (`program.SAVE_REGS`),
  so inside PERC it is the leaf calls' register and nothing else's.

Each copy becomes the DSL's own leaf call, the shape `dsl.Prog.call` emits (`I12 = <return address - 1>; JUMP sub`,
the sub ending `JUMP (M14, I12)`, not delayed), so the jump resolver and the SHARC runner see nothing new. Nothing
else changes: the same instructions run in the same order on the same registers (I12 the only one written, dead
there; the call, the jump and the return set no arithmetic flag), so every output word and every written word is
as before; an event only takes the call's cost, 3 instructions and a jump's pipeline refill, for each run (the cost is
reported by `outline.apply`'s result). Run mode (the model) never sees the text.

The pick is greedy by bytes freed, from the repeats of a suffix array over the instructions (every repeated run at
every length, the most frequent shorter run included), by an ESTIMATE of each instruction's encoded size (`_size`:
the build's own measure is the truth; a wrong estimate only makes the choice worse, never the code wrong).
"""
from __future__ import annotations

import re
from collections import defaultdict

from . import flow as F

EVENT_SPANS = ("perc2a", "perc2b")
MIN_RUN = 3                 # instructions
MIN_GAIN = 35              # bytes a pick must free (estimated): fewer, longer runs = fewer calls an event.
# 2026-12-09: 80 -> 50 (the upstream v0.91 merge needed 237 B of DSP upload room: -364 B in perc2a; each extra call
# costs an event 3 instructions and a jump, steady work is untouched. Lower (20: -822 B) made the stored copy larger)
# 2026-12-10: 50 -> 35 (the upstream v0.92-v0.94 merge: v0.94's PERC fade in put section 7 87 B over the uploader's
# 1,048,575; measured on that tree: 50 -87, 45 -39, 40 +49, 35 +121, 30 +153 B of margin; stored 550,690 at 50,
# 550,718 at 35, 550,799 at 30)
# 2026-12-11 (stage 2a, room for the insert effects): a second pass over PERC's main span (render code), where a call
# costs every block it runs in, not only events. A site there is outlined only if it runs at most RENDER_MAX_RUNS times a
# voice and a block (`_runs_per_block`: the counted loops around it, by the control flow; a loop whose count the text
# does not state blocks it), and a pick must free RENDER_MIN_GAIN bytes (estimated): few, long runs, few calls a block.
RENDER_SPANS = ("perc",)
RENDER_MAX_RUNS = 2
RENDER_MIN_GAIN = 400
RENDER_MIN_LEN = 20         # instructions: a call (3 instructions and a jump) on a long run only
CALL_BYTES = 12             # `I12 = <addr>;` and `JUMP <abs>;`: two 48-bit instructions
RET_BYTES = 4               # `JUMP (M14, I12);`
MAX_LEN = 600               # the longest run looked at

_CONTROL = re.compile(r"JUMP|CALL|RTS|RTI|\bDO\b|LCNTR|IDLE|NOP|MODE\d|ASTAT|STKY|\bPUSH\b|\bPOP\b|\bBIT\b|\bI12\b|\bM14\b")
_DO = re.compile(r"\bDO ([A-Za-z_]\w*)\. UNTIL\b")
_SIMD_ON = re.compile(r"BIT SET MODE1")
_SIMD_OFF = re.compile(r"BIT CLR MODE1")
_LABEL = re.compile(r"^\s*([A-Za-z_]\w*)\.:\s*$")
_NOTE_TARGET = re.compile(r"//\s*->\s*([A-Za-z_]\w*)\.")
_VOICE_LOOP = re.compile(r"_(?:pvloop|slot)_\d+$")    # once a voice (a slot): the block's own pace
_NOT_LOOP = re.compile(r"_(?:ret|sub|md_\w+_end)_")    # a jump back to a call's return or a dispatch's end: no loop
_SUB_CALL = re.compile(r"_sub_\w+$")
_COUNT = re.compile(r"^R(\d+) = (0x[0-9a-fA-F]+|\d+);$")
_DEC = re.compile(r"^R(\d+) = R(\d+) - 1;$")
_ST = re.compile(r"^DM\((0x[0-9a-fA-F]+)\) = R0;$")
_LD = re.compile(r"^R0 = DM\((0x[0-9a-fA-F]+)\);$")
_IMM = re.compile(r"=\s*(-?0x[0-9a-fA-F]+);")
_DM = re.compile(r"DM\((-?\d+), (I\d+)\)")
_ALU = re.compile(r"^([RF]\d+) = ([RF]\d+) (?:[-+*]|AND|OR) ([RF]\d+)(?: \(\w+\))?;$")


def _group(span: str) -> str:
    """(2.0 stage 4) the code a run may be shared within: a unit's span (`u_...`, a lamp's code, placed by the loader) is its
    own group, every base span one group: a run in a unit is outlined only with runs in the same unit, so no base code
    calls into a unit and no unit into another (dnfw.waverider.mdgenie)"""
    return span if span.startswith("u_") else ""


def _size(body: str) -> int:
    """the encoded size of one instruction, in bytes: an estimate from the shapes the generators emit (measured against
    selas's own offsets over perc2a / perc2b: test/test_perc_outline.py)"""
    if body.startswith("COMP("):
        return 2
    if body.startswith("JUMP"):
        return 4 if body.startswith("JUMP (") else 6
    if re.fullmatch(r"(?:[RF]\d+ = DM\(I\d+, M\d+\)|DM\(I\d+, M\d+\) = [RF]\d+);", body):
        return 2
    if "," in re.sub(r"(?:DM|PM|COMP)\([^)]*\)", "", body).rstrip(";"):
        return 6                                        # a multifunction word
    if body.startswith("IF "):
        return 6
    m = _IMM.search(body)
    if m and re.match(r"^[RFI]\d+ = ", body):
        if body.startswith("I"):
            return 6
        return 4 if abs(int(m.group(1), 16)) < 0x8000 else 6
    m = _DM.search(body)
    if m:
        off, reg = int(m.group(1)), m.group(2)
        lo, hi = (-64, 63) if reg == "I6" else (-32, 63)
        return 4 if lo <= off <= hi else 6
    if "DM(0x" in body:
        return 6
    if "LSHIFT" in body and "BY" in body and re.search(r"BY -?\d+;", body):
        return 6
    m = _ALU.match(body)
    if m and "(" not in body:
        return 2 if m.group(1) == m.group(2) else 4
    if re.match(r"^R\d+ = PASS R\d+;$", body):
        return 2
    if re.match(r"^R\d+ = R\d+ [-+] \d+;$", body):
        return 2
    if body.startswith("COMP("):
        return 2
    return 4


def _runs(tokens: list[int]) -> list[tuple[int, int, list[int]]]:
    """the repeated runs of TOKENS (unique negative ids break a run): (length, count, start positions) of every
    repeated run that is the longest for its set of places (the nodes of the suffix tree), from a suffix array"""
    n = len(tokens)
    sa = sorted(range(n), key=lambda i: tokens[i:i + MAX_LEN])
    lcp = [0] * n
    for k in range(1, n):
        a, b, h = sa[k - 1], sa[k], 0
        while a + h < n and b + h < n and h < MAX_LEN and tokens[a + h] == tokens[b + h] and tokens[a + h] >= 0:
            h += 1
        lcp[k] = h
    out: list[tuple[int, int, list[int]]] = []
    stack: list[tuple[int, int]] = []                   # (lcp value, left index in sa)
    for k in range(1, n + 1):
        cur = lcp[k] if k < n else 0
        left = k - 1
        while stack and stack[-1][0] >= cur:
            h, lf = stack.pop()
            left = lf
            if h >= MIN_RUN:
                out.append((h, k - lf, sa[lf:k]))
        if not stack or stack[-1][0] < cur:
            stack.append((cur, left))
    return out


class _Flow12(F._Flow):
    """the flow of F._Flow where the program's one exit (an absolute JUMP to EXIT, smp.asm's wr_smp) ends a path with
    I12 dead: from wr_smp every path of smp.asm, inserts.asm and ping.asm writes I12 before it reads it, and ping.asm
    restores the caller's (scripts/perc_i12_exit_check.py reads the built objects and says so)"""
    exit_sw = 0

    def _next(self, i: int):
        b = F._body(self.lines[self.ins[i]])
        if self.exit_sw and b == f"JUMP {self.exit_sw:#x};":
            return []
        return super()._next(i)


class _Text:
    """the program's lines (every span, one list) with each instruction's facts"""

    def __init__(self, spans: dict[str, list[str]], exit_sw: int = 0):
        self.names = list(spans)
        self.lines: list[str] = []
        self.span_of: list[str] = []
        for name in self.names:
            self.lines += spans[name]
            self.span_of += [name] * len(spans[name])
        flow = _Flow12(self.lines)
        flow.exit_sw = exit_sw
        self.flow = flow
        self.ins = self.flow.ins
        self.body = [F._body(self.lines[k]) for k in self.ins]
        self.label_before = [False] * len(self.ins)
        for i, k in enumerate(self.ins):
            lo = self.ins[i - 1] + 1 if i else 0
            self.label_before[i] = any(_LABEL.match(self.lines[j]) for j in range(lo, k))

    def blocked(self) -> list[bool]:
        """instructions no run may contain: not in an event span, control or I12 in it, a note naming a label, inside
        a DO loop or a SIMD region"""
        ins, body = self.ins, self.body
        bad = [False] * len(ins)
        for i, k in enumerate(ins):
            note = self.lines[k].partition("//")[2]
            if (self.span_of[k] not in self._event or _CONTROL.search(body[i]) or "->" in note
                    or "return address" in note):
                bad[i] = True
        for i, b in enumerate(body):
            m = _DO.search(b)
            if m and m.group(1) in self.flow.at:
                for j in range(i, min(self.flow.at[m.group(1)], len(ins) - 1) + 1):
                    bad[j] = True
        simd = False
        for i, b in enumerate(body):
            if _SIMD_ON.search(b):
                simd = True
            if simd:
                bad[i] = True
            if _SIMD_OFF.search(b):
                simd = False
        if self._max_runs is not None:
            runs = _runs_per_block(self)
            for i, r in enumerate(runs):
                if r is None or r > self._max_runs:
                    bad[i] = True
        return bad

    _max_runs: int | None = None
    _min_len: int = MIN_RUN


def _target(text: _Text, i: int) -> int | None:
    """the instruction a jump's note names (`// -> label.`), if the label is in the program"""
    m = _NOTE_TARGET.search(text.lines[text.ins[i]])
    return text.flow.at.get(m.group(1)) if m else None


def _succ(text: _Text, i: int) -> list[int]:
    """where control goes after instruction I, for the loop analysis: a leaf call (`I12 = ..; JUMP <a _sub_ label>`)
    goes on after the call; a dispatch (`JUMP (M14, I12); NOP;` then a table of JUMPs) to every entry of its table; a
    return, an indirect or an absolute jump (the exit) nowhere; a mode change or a SIMD region on to the next"""
    b, n = text.body[i], len(text.ins)
    if "RTS" in b or "RTI" in b:
        return []
    if "JUMP (" in b:
        if i + 1 < n and text.body[i + 1] == "NOP;":
            out, k = [], i + 2
            while k < n and text.body[k].startswith("JUMP 0x") and _target(text, k) is not None:
                out.append(k)
                k += 1
            return out
        return []
    if "JUMP" in b:
        m = _NOTE_TARGET.search(text.lines[text.ins[i]])
        t = text.flow.at.get(m.group(1)) if m else None
        if t is None:
            return []
        if _SUB_CALL.search(m.group(1)) and i and text.body[i - 1].startswith("I12 = "):
            return [i + 1]
        return [t, i + 1] if b.startswith("IF ") else [t]
    out = [i + 1] if i + 1 < n else []
    if i in text.flow.loop_top:
        out.append(text.flow.loop_top[i])
    return out


def _loop_count(text: _Text, top: int, back: int, labels_at: dict[int, list[str]], entries: dict[str, int]) -> int | None:
    """the iteration count of the loop from TOP to its back jump BACK, when the text states it: the DSL's `loop`
    (`R0 = N; DM(c) = R0;` before the top, `R0 = DM(c); R0 = R0 - 1; DM(c) = R0; IF NE JUMP top`) or `loop_r` /
    `loop0` (`Rc = N;` before the top, `Rc = Rc - 1; IF NE JUMP top`), the top's one label reached by that back jump
    alone; else None"""
    names = labels_at.get(top, [])
    if len(names) != 1 or entries.get(names[0], 0) != 1 or top < 1 or back < 2:
        return None
    b = text.body
    if not b[back].startswith("IF NE JUMP"):
        return None
    dec = _DEC.match(b[back - 1])
    if dec and dec.group(1) == dec.group(2):
        k = _COUNT.match(b[top - 1])
        if k and k.group(1) == dec.group(1):
            return int(k.group(2), 0)
        return None
    if top < 2 or back < 3:
        return None
    st, dec0, ld = _ST.match(b[back - 1]), _DEC.match(b[back - 2]), _LD.match(b[back - 3])
    if st and dec0 and ld and dec0.group(1) == dec0.group(2) == "0" and st.group(1) == ld.group(1):
        st0, k = _ST.match(b[top - 1]), _COUNT.match(b[top - 2])
        if st0 and k and st0.group(1) == st.group(1) and k.group(1) == "0":
            return int(k.group(2), 0)
    return None


def _runs_per_block(text: _Text) -> list[int | None]:
    """how many times each instruction runs for one voice and one block: the product of the counts of the loops whose
    body holds it (each loop's natural body: what reaches its back jump without passing its top, by `_succ`), the
    voice and slot loops left out; None where a loop around it has no count the text states"""
    n = len(text.ins)
    pred: list[list[int]] = [[] for _ in range(n)]
    for i in range(n):
        for j in _succ(text, i):
            if j < n:
                pred[j].append(i)
    labels_at: dict[int, list[str]] = defaultdict(list)
    for name, i in text.flow.at.items():
        labels_at[i].append(name)
    entries: dict[str, int] = defaultdict(int)
    backs: list[tuple[int, int, str]] = []
    for i in range(n):
        if "JUMP" not in text.body[i] or "JUMP (" in text.body[i]:
            continue
        m = _NOTE_TARGET.search(text.lines[text.ins[i]])
        if not m or m.group(1) not in text.flow.at:
            continue
        entries[m.group(1)] += 1
        t = text.flow.at[m.group(1)]
        if t <= i and not _NOT_LOOP.search(m.group(1)) and not _VOICE_LOOP.search(m.group(1)):
            backs.append((t, i, m.group(1)))
    runs: list[int | None] = [1] * n
    for top, back, _name in backs:
        count = _loop_count(text, top, back, labels_at, entries)
        body, todo = {top}, [back]
        while todo:
            k = todo.pop()
            if k in body:
                continue
            body.add(k)
            todo.extend(pred[k])
        for k in body:
            r = runs[k]
            runs[k] = None if r is None or count is None else r * count
    return runs


def _plan(text: _Text, min_gain: int) -> list[tuple[int, list[int]]]:
    """the picks: (length, start instruction indexes) in the order chosen; each run's starts do not overlap"""
    bad = text.blocked()
    for i in range(len(bad)):
        if not bad[i] and not text.flow.dead(i, F._use_i12):
            bad[i] = True
    ids: dict[tuple[str, str], int] = {}
    sizes = [_size(b) for b in text.body]
    tokens: list[int] = []
    where: list[int] = []                       # the instruction index of each token (-1: a separator)
    sep = -1
    for i, b in enumerate(text.body):
        if bad[i] or (text.label_before[i] and tokens and tokens[-1] >= 0):
            tokens.append(sep)
            where.append(-1)
            sep -= 1
        if bad[i]:
            continue
        tokens.append(ids.setdefault((_group(text.span_of[text.ins[i]]), b), len(ids)))
        where.append(i)
    picks: list[tuple[int, list[int]]] = []
    while True:
        best = None
        for length, _count, starts in _runs(tokens):
            if length < text._min_len:
                continue
            chosen, last = [], -1
            for s in sorted(starts):
                if s > last:
                    chosen.append(s)
                    last = s + length - 1
            if len(chosen) < 2:
                continue
            nbytes = sum(sizes[where[j]] for j in range(chosen[0], chosen[0] + length))
            gain = (len(chosen) - 1) * nbytes - len(chosen) * CALL_BYTES - RET_BYTES
            if gain >= min_gain and (best is None or gain > best[0]):
                best = (gain, length, chosen)
        if best is None:
            return picks
        _gain, length, chosen = best
        picks.append((length, [where[s] for s in chosen]))
        for s in chosen:
            for j in range(s, s + length):
                tokens[j] = sep
                sep -= 1


def apply(spans: dict[str, list[str]], event: tuple[str, ...] = EVENT_SPANS, prefix: str = "pk",
          min_gain: int = MIN_GAIN, exit_sw: int = 0, max_runs: int | None = None,
          tag: str = "", min_len: int = MIN_RUN) -> tuple[dict[str, list[str]], dict]:
    """SPANS (name -> its lines, every span of one program) with the repeated straight-line runs of the EVENT spans
    outlined; and a report: {'runs': [(length, sites, bytes_each)], 'sites': n}. MAX_RUNS: a site may run at most that
    many times a voice and a block (`_runs_per_block`; None: no limit, the event spans); MIN_LEN: the shortest run, in
    instructions. TAG: in the subs' and the
    return labels' names (`wr_pk_sub_ol<TAG><n>`, `wr_pk_ret_o<TAG><n>`), one per pass"""
    text = _Text(spans, exit_sw)
    text._event = set(event)
    text._max_runs = max_runs
    text._min_len = min_len
    picks = _plan(text, min_gain)
    new_of: dict[int, list[str]] = {}               # first line of a replaced run -> the call's lines
    drop: set[int] = set()
    subs: dict[str, list[str]] = defaultdict(list)  # span -> the subroutines to append
    report = []
    n_site = 0
    for p, (length, starts) in enumerate(picks):
        sub = f"wr_{prefix}_sub_ol{tag}{p}"
        first = text.ins[starts[0]]
        body_lines = [text.lines[text.ins[j]] for j in range(starts[0], starts[0] + length)]
        subs[text.span_of[first]] += [f".GLOBAL {sub}.;", f"{sub}.:", *body_lines, "      JUMP (M14, I12);"]
        for s in starts:
            ret = f"wr_{prefix}_ret_o{tag}{n_site}"
            n_site += 1
            k0, k1 = text.ins[s], text.ins[s + length - 1]
            new_of[k0] = ["      I12 = 0x0;".ljust(40) + f"// return address - 1: {ret}. - 1",
                          "      JUMP 0x0;".ljust(40) + f"// -> {sub}.",
                          f".GLOBAL {ret}.;", f"{ret}.:"]
            drop.update(range(k0, k1 + 1))
        report.append((length, len(starts), sum(_size(text.body[j]) for j in range(starts[0], starts[0] + length))))
    out: dict[str, list[str]] = {name: [] for name in text.names}
    for k, line in enumerate(text.lines):
        if k in new_of:
            out[text.span_of[k]] += new_of[k]
        elif k not in drop:
            out[text.span_of[k]].append(line)
    for name, extra in subs.items():
        out[name] += extra
    return out, {"runs": report, "sites": n_site}
