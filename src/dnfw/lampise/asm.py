"""A digikit module's assembly as one Wishes unit: the shim, then the module, then the helpers it calls
(docs/design/dsp-load/lampise.md 4).

The module's text is taken as it is, with five rewrites, each checked (the fifth, modifies(): a one-word `MODIFY(Ii, 4)`
folded into the access before it, `DM(0, Ii) = F3;` + `MODIFY(Ii, 4);` -> `DM(Ii, M6) = F3;`, since our code never
assembles a MODIFY: csrc/waverider/sharc/reader.asm, docs/guides/tools/selas-encoding.md):
- `#include "..."` replaced by the file (digikit's include paths, vendored);
- every label it defines (and the helpers') prefixed with the unit's own prefix, so two modules never share one;
- every branch to a label (`JUMP x;`, `IF cc JUMP x;`, `CALL x;`) written PC-relative, in the resolver's near form
  (`JUMP (PC, 0x0); // -> x.`): the unit then holds no address of its own but the shim's two return addresses;
- its returns `JUMP (M13, I13);` written `JUMP (M14, I13);`: the shim gives I13 = the return address - 1 and M14 = 1 is
  the walk's own rule (walk.py), so nothing rests on M13's value (digikit's adapter pins M13 = 0 for the same return).
The data section (the descriptor) is left out: dkmodule reads it, the unit never does.
"""
from __future__ import annotations

import dataclasses
import re

from . import dkmodule as DK
from . import lazy as LZ

BLOCK = 32
FRAME = 0x25C48C                            # the frame copy (dnfw.rift.perc.program FRAME)
FRAME_STRIDE = 146                          # bytes a slot (t146)
NOTE_OFFSET, VEL_OFFSET = 2, 52             # header words 2 + 2 t, 52 + 2 t (dnfw.rift.fascia.program)
RECORDS_OFFSET = 168                        # a record's word: FRAME + 168 + 2 frame-slot + 146 t (contour.program)
TRIG_WORD = 0x25C4AC                        # the frame's note triggers, bit 16 + t
BUFFERS = 0x254A60                          # the slots' buffer pointers (dnfw.rift.genie BUFFERS)
PAR_MIN = 8                                 # the shim's parameter words: 8, or the module's count when more (TERRAIN: 40)
DATA_INLINE_MAX = 8                         # data words set by immediate stores on the first run; more: copied from a const area


@dataclasses.dataclass(frozen=True)
class Fix:
    """(2026-12-20) a parameter word made the module's own range before it reads it: a wide machine's knob writes its
    record's whole range (wide-40.md 9: `top` is not enforced). KIND "scale": a list of 2^k values over the knob's whole
    travel (word >> SHIFT << 8, then at most HI: the base's choice knob, lampdesc.Knob3.name_of, shows the same index);
    "clamp": the word kept inside LO..HI"""
    kind: str
    lo: int
    hi: int
    shift: int = 0

    def apply(self, w: int) -> int:
        """the model of the shim's code (the check's reference gets the words this gives)"""
        if self.kind == "scale":
            return min((w >> self.shift) << 8, self.hi)
        return min(max(w, self.lo), self.hi)


@dataclasses.dataclass(frozen=True)
class Walk:
    """the RIFT walk's words the shim reads (dnfw.rift.walk, which imports the Machinedrum ROM: written out here, and
    test_lampise holds them equal to walk's where the ROM is)"""
    T_WORD: int = 0x26FC04
    RET_WORD: int = 0x26FC08
    FRESH_WORD: int = 0x26FC0C


WALK = Walk()
IN_W = ("pitch", "velocity", "block", "out", "track", "out_r", "gate")

_LABEL_DEF = re.compile(r"^(\s*)([A-Za-z_.][\w.]*):(.*)$")
_BRANCH = re.compile(r"^(\s*)((?:IF\s+\w+\s+)?)(JUMP|CALL)\s+([A-Za-z_][\w.]*)\s*;(.*)$", re.I)
_RET = re.compile(r"JUMP\s*\(\s*M13\s*,\s*I13\s*\)\s*;", re.I)
_INCLUDE = re.compile(r'^\s*#include\s+"([^"]+)"\s*$')


class AsmError(ValueError):
    """the module's assembly does something the lampiser does not rewrite"""


def include(text: str, seen: tuple[str, ...] = ()) -> str:
    out = []
    for line in text.splitlines():
        m = _INCLUDE.match(line)
        if not m:
            out.append(line)
            continue
        name = m.group(1)
        path = next((d / name for d in DK.INCLUDE_DIRS if (d / name).exists()), None)
        if path is None:
            raise AsmError(f'#include "{name}": not in the vendored include paths')
        if name in seen:
            raise AsmError(f'#include "{name}" includes itself')
        out.append(f"// ---- {name} (vendored, digikit) ----")
        out.append(include(path.read_text(encoding="utf-8"), seen + (name,)))
    return "\n".join(out)


_DEFINE = re.compile(r"^#define\s+(\w+)(\(([^)]*)\))?\s*(.*)$")


def preprocess(text: str) -> str:
    """digikit's #defines expanded here, the # lines dropped: m3._selas labels every instruction line, which must never
    fall inside a macro's body. Object-like macros by word; function-like ones (DK_SINE_POLY_STEP) a statement a line,
    their arguments by word. Any other # line is refused."""
    lines, joined = text.splitlines(), []
    while lines:
        line = lines.pop(0)
        while line.rstrip().endswith("\\") and lines:
            line = line.rstrip()[:-1] + " " + lines.pop(0).strip()
        joined.append(line)
    objs: dict[str, str] = {}
    funcs: dict[str, tuple[list[str], str]] = {}
    body = []
    for line in joined:
        t = line.strip()
        if t.startswith("#"):
            m = _DEFINE.match(t)
            if not m:
                raise AsmError(f"{t!r}: the lampiser expands #define and #include only")
            if m.group(2):
                funcs[m.group(1)] = ([a.strip() for a in m.group(3).split(",") if a.strip()], m.group(4))
            else:
                objs[m.group(1)] = m.group(4).split("//", 1)[0].strip()
            continue
        body.append(line)
    out = []
    for line in body:
        code, sep, note = line.partition("//")
        m = re.match(r"^(\s*)(\w+)\s*\((.*)\)\s*;?\s*$", code)
        if m and m.group(2) in funcs:
            params, mb = funcs[m.group(2)]
            args = [a.strip() for a in m.group(3).split(",")]
            if len(args) != len(params):
                raise AsmError(f"{m.group(2)}: {len(args)} arguments for {len(params)}")
            for p, a in sorted(zip(params, args), key=lambda pa: -len(pa[0])):
                mb = re.sub(rf"\b{re.escape(p)}\b", a, mb)
            stmts = [s.strip() for s in mb.split(";") if s.strip()]
            out += [f"{m.group(1)}{s};" + (f"     // {m.group(2)}" if k == 0 else "") for k, s in enumerate(stmts)]
            continue
        for name in sorted(objs, key=len, reverse=True):
            code = re.sub(rf"\b{re.escape(name)}\b", objs[name], code)
        out.append(code + sep + note)
    return "\n".join(out)


def _code_only(text: str) -> str:
    """the program section's lines: .SECTION/DM ... up to the next .SECTION left out, .SECTION/.GLOBAL/.EXTERN dropped"""
    out, data = [], False
    for line in text.splitlines():
        t = line.split("//", 1)[0].strip()
        if t.upper().startswith(".SECTION"):
            data = "/DM" in t.upper()
            continue
        if data or t.upper().startswith((".GLOBAL", ".EXTERN")):
            continue
        out.append(line)
    return "\n".join(out)


def _split_labels(text: str) -> str:
    """`label: instruction` -> the label on its own line, then the instruction (the resolver's and m3._selas's rule)"""
    out = []
    for line in text.splitlines():
        m = _LABEL_DEF.match(line.split("//", 1)[0])
        if m and m.group(3).strip() and not line.lstrip().startswith("#"):
            out += [f"{m.group(1)}{m.group(2)}:", f"{m.group(1)}    {m.group(3).strip()};".replace(";;", ";")]
        else:
            out.append(line)
    return "\n".join(_one_a_line(ln) for ln in out)


def _one_a_line(line: str) -> str:
    """`DM(1, I3) = R0;    R0 = 0;` (PLUCK writes two on a line) -> one statement a line: m3._selas labels a line as one
    instruction, so two on a line put selas's boundaries off by one. A multifunction instruction joins by commas, not
    semicolons. The comment stays on the last."""
    code, sep, note = line.partition("//")
    parts = [p.strip() for p in code.split(";")]
    if len(parts) <= 2 or not all(parts[:-1]) or parts[-1]:
        return line
    pad = code[:len(code) - len(code.lstrip())]
    return "\n".join(f"{pad}{p};" for p in parts[:-1]) + (f"     //{note}" if sep else "")


def labels_defined(text: str) -> list[str]:
    return [m.group(2) for line in text.splitlines()
            if (m := _LABEL_DEF.match(line.split("//", 1)[0])) and not line.lstrip().startswith("#")]


def prefixed(text: str, prefix: str) -> str:
    """every label TEXT defines, renamed PREFIX + label wherever it stands as a word"""
    for lab in sorted(set(labels_defined(text)), key=len, reverse=True):
        text = re.sub(rf"(?<![\w.]){re.escape(lab)}(?![\w])", prefix + lab.lstrip("_."), text)
    return text


def near_branches(text: str) -> str:
    """every branch to a label in the resolver's near form, `JUMP (PC, 0x0); // -> label.` (CALL the same)"""
    out = []
    for line in text.splitlines():
        code, _, note = line.partition("//")
        m = _BRANCH.match(code)
        if m:
            out.append(f"{m.group(1)}{m.group(2)}{m.group(3).upper()} (PC, 0x0);     // -> {m.group(4)}."
                       + (f" {note.strip()}" if note.strip() else ""))
        else:
            out.append(line)
    return "\n".join(out)


def returns(text: str) -> str:
    n = len(_RET.findall(text))
    if not n:
        raise AsmError("no `JUMP (M13, I13);`: the module never returns the contract's way")
    text = _RET.sub("JUMP (M14, I13);     // (lampise: I13 = return - 1, M14 = 1)", text)
    if re.search(r"\bM13\b", re.sub(r"//.*", "", text)):
        raise AsmError("the module names M13 outside its returns")
    return text


_MODIFY_IMM = re.compile(r"^(\s*)MODIFY\s*\(\s*I(\d+)\s*,\s*(-?\d+)\s*\)\s*;\s*$", re.I)
_MODIFY_STEP = {4: "M6", -4: "M7"}           # M6 = 1, M7 = -1: ABI constants (dnfw.perc.dsl), a word each way
_STORE0 = re.compile(r"^(\s*)DM\s*\(\s*0\s*,\s*I(\d+)\s*\)\s*=\s*([RF]\d+)\s*;\s*$", re.I)
_LOAD0 = re.compile(r"^(\s*)([RF]\d+)\s*=\s*DM\s*\(\s*0\s*,\s*I(\d+)\s*\)\s*;\s*$", re.I)


def _only_loop_ends(text: str, labels: list[str]) -> bool:
    """every use of LABELS in TEXT is a DO loop's end (`DO label UNTIL`): moving one onto the instruction before it, the
    loop's body still ends there"""
    code = re.sub(r"//.*", "", text)
    for lab in labels:
        uses = len(re.findall(rf"(?<![\w.]){re.escape(lab)}(?!\w)(?!\s*:)", code))
        if uses != len(re.findall(rf"\bDO\s+{re.escape(lab)}\s+UNTIL\b", code, re.I)):
            return False
    return True


_FLOW = re.compile(r"\b(JUMP|CALL|RTS|RTI|DO)\b", re.I)


def modifies(text: str) -> str:
    """digikit's `MODIFY(Ii, 4);` (an immediate without (NW) counts bytes: its selas-pitfalls.md) folded into the last
    word access on the same Ii before it: `DM(0, Ii) = F3;` ... `MODIFY(Ii, 4);` -> `DM(Ii, M6) = F3;` ... (the post-modify
    form our code uses everywhere, M6 = 1 a word; -4 with M7). Between the two: straight-line code (no label, no branch,
    no loop start) that never names Ii. A label on the MODIFY moves onto the instruction before it, only when it is a DO
    loop's end and nothing else: the loop's body is the same less the MODIFY. Any other MODIFY is refused: our code never
    assembles one (selas once wrote MODIFY in a pre-SHARC+ layout, docs/guides/tools/selas-encoding.md)."""
    out: list[str] = []
    bare = re.sub(r"//.*", "", text)
    names_spare = any(re.search(rf"\b{r}\b", bare) for r in SPARE_M)
    lines = text.splitlines()
    for k, line in enumerate(lines):
        code = line.split("//", 1)[0]
        m = _MODIFY_IMM.match(code)
        if not m:
            if "MODIFY" in code.upper():
                raise AsmError(f"{code.strip()!r}: a MODIFY form the lampiser does not fold")
            out.append(line)
            continue
        step, i = _MODIFY_STEP.get(int(m.group(3))), m.group(2)
        if step is None and _modify_by_load(out, i, int(m.group(3)), code, names_spare, lines, k):
            continue
        labs = []
        while out and (lab := _LABEL_DEF.match(out[-1].split("//", 1)[0])) and not lab.group(3).strip():
            labs.insert(0, out.pop())
        if step is None or not _only_loop_ends(text, [lab.split(":")[0].strip() for lab in labs]):
            raise AsmError(f"{code.strip()!r}: only a one-word MODIFY, under no label but a loop's end, is folded")
        at = _fold_site(out, i)
        pc = out[at].split("//", 1)[0]
        s, ld = _STORE0.match(pc), _LOAD0.match(pc)
        fused = (f"{s.group(1)}DM(I{i}, {step}) = {s.group(3)};" if s else f"{ld.group(1)}{ld.group(2)} = DM(I{i}, {step});")
        out[at] = f"{fused}     // (lampise: {pc.strip()}, MODIFY(I{i}, {m.group(3)}) folded in)"
        if labs:                                 # the loop's end: onto the instruction before the MODIFY
            last = max(k for k, x in enumerate(out) if x.split("//", 1)[0].strip())
            out[last:last] = labs
    return "\n".join(out)


_COPY_I = re.compile(r"^(\s*)I(\d+)\s*=\s*I(\d+)\s*;\s*$", re.I)
SPARE_M = ("M4",)                            # clobbered by the contract (M1-M4); a module that never names it lends it
_REG = re.compile(r"\b[RF](\d+)\b")
_DEST = re.compile(r"^\s*[RF](\d+)\s*=(?!=)")


def _reads_writes(code: str) -> tuple[set[int], set[int]]:
    """the R / F registers a statement reads and the ones it surely writes (a destination `Rk =` of each comma part)"""
    reads, writes = set(), set()
    for part in code.split(","):
        d = _DEST.match(part)
        rhs = part[d.end():] if d else part
        reads |= {int(x) for x in _REG.findall(rhs)}
        if d:
            writes.add(int(d.group(1)))
    return reads, writes - reads


def _dead(lines: list[str], at: int, all_lines: list[str], depth: int = 0) -> list[int]:
    """the R registers (in order) the code from LINES[AT] on writes before it reads them, on every path, as far as it can
    tell: straight lines, a DO loop's start (its body runs), and an RTS followed to every CALL of its routine (the
    routine: the last label before it that a CALL names). Anything else (a condition, a branch, a CALL, a label) stops
    the scan: what it has not seen dead is live"""
    dead, live = [], set()
    for k in range(at, len(lines)):
        c = lines[k].split("//", 1)[0].strip()
        if not c or _MODIFY_IMM.match(c):
            continue
        if c.endswith(":"):                     # (a loop's end too: the body may run again and read it)
            break
        if re.fullmatch(r"RTS\s*;", c, re.I) and depth < 2:
            sites = _call_sites(all_lines, k)
            if not sites:
                break
            after = [set(_dead(all_lines, s + 1, all_lines, depth + 1)) for s in sites]
            return dead + [r for r in range(16) if r not in live and r not in dead and all(r in a for a in after)]
        if re.search(r"\bIF\b|\b(JUMP|CALL|RTS|RTI)\b", c, re.I):
            break
        if re.search(r"\bDO\b.*\bUNTIL\b", c, re.I):
            continue
        reads, writes = _reads_writes(c)
        live |= reads - set(dead)
        dead += [r for r in sorted(writes) if r not in live and r not in dead]
    return dead


def _call_sites(lines: list[str], k: int) -> list[int]:
    """the lines that CALL the routine LINES[K] is in (near form `CALL (PC, n); // -> label.`)"""
    for j in range(k, -1, -1):
        m = _LABEL_DEF.match(lines[j].split("//", 1)[0])
        if m and not m.group(3).strip():
            lab = m.group(2)
            sites = [n for n, x in enumerate(lines) if re.search(rf"\bCALL\b.*//\s*->\s*{re.escape(lab)}\.", x)]
            if sites:
                return sites
    return []


def _modify_by_load(out: list[str], i: str, n: int, code: str, names_spare: bool, lines: list[str], at: int) -> bool:
    """`Ii = Ij;` then `MODIFY(Ii, N)` (N bytes, a multiple of 4: TERRAIN's `I0 = I3; MODIFY(I0, 280);`) -> `M4 = N / 4;`
    `Ii = Ij;` `Rd = DM(Ii, M4);`: a load whose post-modify moves Ii by N / 4 words, into Rd, a register the code after
    writes before it reads (_dead). The load reads Ij's own address, the base the module is about to use. Only where the
    module never names M4 (the contract lets it go). (A load into M3, which nothing reads, was tried first: digikit's
    runner took selas's `M3 = DM(I1, M4)` as a pre-modify, I1 unchanged.)"""
    if names_spare or n % 4 or not out:
        return False
    dead = _dead(lines, at + 1, lines)
    if not dead:
        raise AsmError(f"{code.strip()!r}: no register the code after it writes before it reads, to load into")
    last = max((k for k, x in enumerate(out) if x.split("//", 1)[0].strip()), default=None)
    if last is None:
        return False
    c = _COPY_I.match(out[last].split("//", 1)[0])
    if not c or c.group(2) != i:
        return False
    pad = c.group(1)
    was = code.strip().rstrip(";")
    out[last:last + 1] = [f"{pad}M4 = {n // 4};     // (lampise: MODIFY(I{i}, {n}) as a post-modified load, below)",
                          out[last], f"{pad}R{dead[0]} = DM(I{i}, M4);     // (lampise: {was}; R{dead[0]} dead after)"]
    return True


def _fold_site(out: list[str], i: str) -> int:
    """the index in OUT of the last `DM(0, Ii)` access, with straight-line code after it that never names Ii"""
    for k in range(len(out) - 1, -1, -1):
        c = out[k].split("//", 1)[0]
        if not c.strip():
            continue
        s, ld = _STORE0.match(c), _LOAD0.match(c)
        if s and s.group(2) == i or ld and ld.group(3) == i:
            return k
        lab = _LABEL_DEF.match(c)
        if lab and not lab.group(3).strip() or _FLOW.search(c) or re.search(rf"\b[IBL]{i}\b", c):
            break                               # (B and L of the same DAG register move Ii too)
    raise AsmError(f"MODIFY(I{i}, ...): no DM(0, I{i}) access before it in straight-line code that leaves I{i} alone")


_SHORT_ADD = re.compile(r"^(\s*)R([01])\s*=\s*R\2\s*\+\s*R(\d+)\s*;(.*)$")


def short_adds(text: str) -> str:
    """(2026-12-20, TERRAIN) `R0 = R0 + Rx` / `R1 = R1 + Rx` written `Rn = Rx + Rn`: the same sum and flags. selas writes
    the first as a 16-bit short compute (Type 2c) 0xc00x / 0xc01x, whose bits are also a Type 2b's first parcel
    (digikit's decode_table: 0xc0, bit 39 clear): digikit's decoder then reads it as 32 bits when the next parcel makes a
    valid 2b (TERRAIN, after `R1 = 1024`), so the runner and selas disagree on where instructions start. With the
    operands swapped selas cannot write it short (a short compute's left operand is its destination). Stock 1.11 has 3
    such words among its 931 short computes (decoded in context), so which reading the DSP takes is not settled here:
    the lampiser writes neither. `Rn = Rn + Rn` (no operand to swap) becomes `Rn = LSHIFT Rn BY 1`, the same word, only
    where no condition reads the flags before an ALU instruction sets them again (_flags_unread); else refused"""
    lines = text.splitlines()
    out = []
    for k, line in enumerate(lines):
        code, sep, note = line.partition("//")
        m = _SHORT_ADD.match(code)
        if m and m.group(3) != m.group(2):
            code = f"{m.group(1)}R{m.group(2)} = R{m.group(3)} + R{m.group(2)};{m.group(4)}"
        elif m:
            if not _flags_unread(lines[k + 1:]):
                raise AsmError(f"{code.strip()!r}: a short add whose flags a condition may read")
            code = f"{m.group(1)}R{m.group(2)} = LSHIFT R{m.group(2)} BY 1;{m.group(4)}     "
            note = f" (lampise: {m.group(0).strip()}) " + note.strip()
            sep = "//"
        out.append(code + sep + note)
    return "\n".join(out)


_ALU_SETS = re.compile(r"^\s*(?:R\d+\s*=\s*(?:PASS\s+R\d+|R\d+\s*[-+]\s*R\d+)|COMP\s*\()", re.I)


def _flags_unread(after: list[str]) -> bool:
    """the straight-line code AFTER sets the ALU flags (PASS, COMP, a fixed-point + or -) before any condition, label
    or branch could read them"""
    for line in after:
        c = line.split("//", 1)[0].strip()
        if not c:
            continue
        if re.search(r"\bIF\b|\b(JUMP|CALL|RTS|RTI|DO)\b", c, re.I) or c.endswith(":"):
            return False
        if _ALU_SETS.match(c):
            return True
    return False


def window_literals(text: str) -> None:
    """TEXT (the module's own code) holds no literal in the areas' link windows (AREA_LINK0 .. + AREA_MAX << 24): the
    loader would take one for an area reference and move it (a tiny negative float constant can fall there)"""
    from ..waverider import reloc
    lo, hi = reloc.AREA_LINK0, reloc.AREA_LINK0 + (reloc.AREA_MAX << 24)
    for lit in re.findall(r"\b(0x[0-9a-fA-F]+|\d+)\b", re.sub(r"//.*", "", text)):
        if lo <= int(lit, 0) < hi:
            raise AsmError(f"the module's literal {lit} lies in the areas' link window: it would be moved")


def data_area(m: DK.Module) -> dict[str, int]:
    """the module's data words in area 1, shared by its voices (digikit's one load of the module): name -> byte offset;
    the word after them is the shim's 'initialised' flag (DATA_FLAG)"""
    return {name: 4 * k for k, (name, _v) in enumerate(m.data)}


def data_refs(text: str, m: DK.Module, area1: int) -> str:
    """each use of a data word's symbol (`DM(_pk_rng)`) as its area-1 address (a literal the loader moves)"""
    for name, off in sorted(data_area(m).items(), key=lambda x: -len(x[0])):
        text = re.sub(rf"(?<![\w.]){re.escape(name)}(?!\w)", f"{area1 + off:#x}", text)
    return text


def module_text(m: DK.Module, prefix: str, area1: int = 0) -> str:
    """the module's program text and the helpers it calls, rewritten (the docstring's rewrites); its data words' symbols
    as AREA1's addresses; a lazy line's hook (dnfw.lampise.lazy) after its label"""
    parts = [include(p.read_text(encoding="utf-8")) for p in m.dsp]
    parts += [DK.HELPERS[h].read_text(encoding="utf-8") for h in m.helpers]
    text = _split_labels(preprocess("\n".join(_code_only(t) for t in parts)))   # (each file's sections its own: PD ends in its data)
    plan = LZ.plan_of(m)
    if plan:
        text = LZ.insert(text, plan, layout(m).word("lz") // 4)
    for bad in ("I13 =", "I13=", "PCSTK", "IMASK", "MODE1 =", "MODE2 ="):
        if bad in re.sub(r"//.*", "", text):
            raise AsmError(f"the module writes {bad.rstrip(' =')}: not taken")
    window_literals(text)
    if m.data and not area1:
        raise AsmError(f"{m.id} keeps data words {[n for n, _ in m.data]}: it needs area 1")
    return short_adds(modifies(returns(near_branches(prefixed(data_refs(text, m, area1), prefix)))))


@dataclasses.dataclass(frozen=True)
class Layout:
    """one voice in area 0: the module's state, then the shim's words"""
    state_bytes: int
    clear_bytes: int
    n_params: int
    lazy: bool = False                      # a lazy line (dnfw.lampise.lazy): one more shim word, "lz"

    @property
    def shim_at(self) -> int:
        return -(-self.state_bytes // 4) * 4

    @property
    def par_words(self) -> int:
        return max(PAR_MIN, self.n_params)

    @property
    def stride(self) -> int:
        """a power of two up to 4 KB, else a multiple of 4 KB (reloc.ALIGN_LOG_MAX: an area aligns to 4 KB at most)"""
        need = self.shim_end
        if need <= 1 << 12:
            return 1 << max(4, (need - 1).bit_length())
        return -(-need >> 12) << 12

    @property
    def shim_end(self) -> int:
        """the byte after the shim's words: IN_W's, the parameters, the block counter (and "lz")"""
        return self.shim_at + 4 * (7 + self.par_words + 1 + self.lazy)

    @property
    def log2(self) -> int:
        """the area's alignment (log2)"""
        return min(12, self.stride.bit_length() - 1)

    def voice(self, area0: int) -> list[str]:
        """R4 = area 0 + t x stride (R9 = t), the stride's bits by shifts (no multiply); clobbers R11-R13"""
        bits = [b for b in range(32) if self.stride >> b & 1]
        out = [f"      R12 = LSHIFT R9 BY {bits[0]};"]
        for b in bits[1:]:
            out += [f"      R13 = LSHIFT R9 BY {b};", "      R12 = R12 + R13;"]
        return out + [f"      R11 = {area0:#x};              // area 0", f"      R4 = R11 + R12;                       "
                      f"// the voice (t x {self.stride} B): the module's state"]

    def word(self, name: str) -> int:
        """byte offset in the voice of a shim word: IN_W's, "par0".., "block\""""
        if name in IN_W:
            return self.shim_at + 4 * IN_W.index(name)
        if name.startswith("par"):
            k = int(name[3:])
            assert 0 <= k < self.par_words
            return self.shim_at + 4 * (7 + k)
        if name == "lz":
            assert self.lazy
            return self.shim_at + 4 * (8 + self.par_words)
        assert name == "blk"
        return self.shim_at + 4 * (7 + self.par_words)


def layout(m: DK.Module) -> Layout:
    """M's voice; a lazy line's (lazy.plan_of) has the "lz" word"""
    return Layout(m.desc["state_bytes"], m.desc["state_clear_bytes"], len(m.params), LZ.plan_of(m) is not None)


def _zero(words: int, label: str) -> list[str]:
    """WORDS words from I0 on set to R1 (0): unrolled up to 8, else a counted loop of 4 stores a pass where 4 divides
    them (2, 1 else); clobbers R10"""
    if words <= 8:
        return ["      DM(I0, M6) = R1;"] * words
    per = next(u for u in (4, 2, 1) if words % u == 0)
    return [f"      R10 = {words // per};", f"{label}:", *["      DM(I0, M6) = R1;"] * per, "      R10 = R10 - 1;",
            f"      IF NE JUMP (PC, 0x0);     // -> {label}."]


def data_image(m: DK.Module) -> bytes:
    """the module's data words' load-time values, little-endian words (a const area's bytes, reloc.Area.data)"""
    import struct
    return struct.pack(f"<{len(m.data)}I", *(v for _n, v in m.data))


def _data_init(m: DK.Module, e: str, area1: int, area2: int = 0) -> list[str]:
    """area 1 (zero at load) gets the module's data words' load-time values on the unit's first run: its flag word
    after them is then 1 (digikit's loader writes them when it loads the module). Up to DATA_INLINE_MAX words by
    immediate stores; more (TERRAIN's 802) copied from AREA2, a const area of their values (data_image), a counted loop"""
    if not m.data:
        return []
    flag = area1 + 4 * len(m.data)
    s = [f"      R0 = DM({flag:#x});              // area 1 set up yet?", "      R0 = PASS R0;",
         f"      IF NE JUMP (PC, 0x0);     // -> {e}data_ready."]
    if len(m.data) <= DATA_INLINE_MAX:
        for (name, v), off in zip(m.data, data_area(m).values()):
            s += [f"      R0 = {v:#x};", f"      DM({area1 + off:#x}) = R0;              // {name}"]
    else:
        if not area2:
            raise AsmError(f"{m.id} keeps {len(m.data)} data words: their values need a const area")
        s += [f"      R11 = {area2:#x};              // the const area: the words' values", "      I1 = R11;",
              f"      R11 = {area1:#x};              // area 1: the module's data words", "      I0 = R11;",
              f"      R10 = {len(m.data)};", f"{e}data_copy:", "      R0 = DM(I1, M6);", "      DM(I0, M6) = R0;",
              "      R10 = R10 - 1;", f"      IF NE JUMP (PC, 0x0);     // -> {e}data_copy."]
    return s + ["      R0 = 1;", f"      DM({flag:#x}) = R0;", f"{e}data_ready:"]


def shim(m: DK.Module, prefix: str, frame_slots: tuple[int, ...], area0: int, walk, area1: int = 0, area2: int = 0,
         fixes: tuple[Fix | None, ...] = ()) -> str:
    """the unit's entry (the walk's genie contract) around the module's note_on and render (digikit's contract).
    FRAME_SLOTS: the frame slot of each parameter's record (pack.knob_records); AREA0, AREA1, AREA2: the areas' link
    addresses (area 1: the module's data words, when it keeps some; area 2: their values, when more than DATA_INLINE_MAX);
    WALK: dnfw.rift.walk (its words); FIXES: each parameter's Fix or None (none: the raw word)."""
    L = layout(m)
    plan = LZ.plan_of(m)
    note_clear = plan.note_clear_bytes if plan else L.clear_bytes
    # FRESH zeroes from FRESH_FROM to the shim's last word; without a plan its start goes down into what the note path
    # zeroes anyway until the words are a multiple of 4 (_zero's 4 stores a pass)
    fresh_from = L.state_bytes if plan else max(0, L.shim_end - (-(-(L.shim_end - L.clear_bytes) // 16) << 4))
    n = len(m.params)
    assert len(frame_slots) == n and L.clear_bytes <= L.state_bytes
    assert n <= PAR_MIN or list(frame_slots) == list(range(frame_slots[0], frame_slots[0] + n)), "more than 8: a row"
    fixes = tuple(fixes) or (None,) * n
    assert len(fixes) == n
    e = prefix
    s = [
        f"// lampise shim of {m.id} ({m.name}): docs/design/dsp-load/lampise.md 4",
        f"{e}entry:",
        *_data_init(m, e, area1, area2),
        f"      R9 = DM({walk.T_WORD:#x});            // t",
        *L.voice(area0),
        f"      R0 = DM({walk.FRESH_WORD:#x});            // 1: a new machine on the slot",
        "      R0 = PASS R0;",
        f"      IF EQ JUMP (PC, 0x0);     // -> {e}not_fresh.",
        # a new machine: the voice's words the note path does not zero (the state it keeps across notes, the shim's
        # words) zero, then a note-on: every word it reads before it writes it zero, as digikit's load leaves them
        f"      R13 = {fresh_from};",
        "      R12 = R13 + R4;",
        "      I0 = R12;",
        "      R1 = 0;",
        *_zero((L.shim_end - fresh_from) // 4, f"{e}zero"),
        f"      JUMP (PC, 0x0);     // -> {e}note.",
        f"{e}not_fresh:",
        f"      R1 = DM({TRIG_WORD:#x});              // the trig word: bit 16 + t",
        "      R13 = -16;",
        "      R2 = R13 - R9;                        // -(16 + t)",
        "      R1 = LSHIFT R1 BY R2;",
        "      R13 = 1;",
        "      R1 = R1 AND R13;",
        f"      IF EQ JUMP (PC, 0x0);     // -> {e}block.",
        f"{e}note:",
        # digikit's adapter: state_clear_bytes zeroed, block 0, the input built, note_on
        "      I0 = R4;",
        "      R1 = 0;",
    ]
    s += _zero(note_clear // 4, f"{e}clear")
    s += [f"      R13 = {L.word('blk')};", "      R12 = R13 + R4;", "      I0 = R12;", "      DM(0, I0) = R1;   // block 0",
          f"      CALL (PC, 0x0);     // -> {e}input.",
          "      R8 = R4;", f"      R13 = {L.word('pitch')};", "      R8 = R13 + R8;          // dk_voice_in",
          f"      R13 = {L.word('par0') - L.word('pitch')};", "      R12 = R13 + R8;         // the parameter words",
          f"      I13 = 0x0;     // return address - 1: {e}after_note_on. - 1",
          f"      JUMP (PC, 0x0);     // -> {e}{m.note_on.lstrip('_')}.",
          f"{e}after_note_on:",
          "      R9 = DM(%#x);" % walk.T_WORD,
          *L.voice(area0),
          *(LZ.lz_note(plan, L.word("lz")) if plan else []),
          f"{e}block:",
          f"      CALL (PC, 0x0);     // -> {e}input.",
          "      R8 = R4;", f"      R13 = {L.word('pitch')};", "      R8 = R13 + R8;",
          f"      R13 = {L.word('par0') - L.word('pitch')};", "      R12 = R13 + R8;",
          f"      I13 = 0x0;     // return address - 1: {e}after_render. - 1",
          f"      JUMP (PC, 0x0);     // -> {e}{m.render.lstrip('_')}.",
          f"{e}after_render:",
          # block += 1, back to the walk
          "      R9 = DM(%#x);" % walk.T_WORD,
          *L.voice(area0),
          f"      R13 = {L.word('blk')};", "      R12 = R13 + R4;", "      I0 = R12;",
          "      R1 = DM(0, I0);", "      R13 = 1;", "      R1 = R13 + R1;", "      DM(0, I0) = R1;",
          f"      I12 = DM({walk.RET_WORD:#x});",
          "      JUMP (M14, I12);                      // back to the RIFT walk",
          # the input: R4 = the voice, R9 = t. dk_voice_in and the parameter words, from the frame (clobbers R0-R3, R10-R15, I0, I1)
          f"{e}input:",
          f"      R13 = {L.word('pitch')};", "      R12 = R13 + R4;", "      I0 = R12;",
          "      R12 = LSHIFT R9 BY 1;                 // 2 t",
          f"      R13 = {FRAME + NOTE_OFFSET:#x};", "      R13 = R13 + R12;"]
    s += _half("R1", "R13", f"{e}half_note") + ["      DM(I0, M6) = R1;                      // pitch: the note << 8 | fine"]
    s += [f"      R13 = {FRAME + VEL_OFFSET:#x};", "      R13 = R13 + R12;"]
    s += _half("R1", "R13", f"{e}half_vel") + ["      DM(I0, M6) = R1;                      // velocity << 8"]
    s += [f"      R13 = {L.word('blk')};", "      R13 = R13 + R4;", "      I1 = R13;", "      R1 = DM(0, I1);",
          "      DM(I0, M6) = R1;                      // block",
          f"      R13 = {BUFFERS:#x};", "      R12 = LSHIFT R9 BY 2;", "      R13 = R13 + R12;", "      I1 = R13;",
          "      R1 = DM(0, I1);", "      DM(I0, M6) = R1;                      // out: the slot's buffer",
          "      DM(I0, M6) = R9;                      // track",
          "      R1 = 0;", "      DM(I0, M6) = R1;                      // out_r: none (mono)",
          "      R1 = 1;", "      DM(I0, M6) = R1;                      // gate: 1 (digikit's Digitone II value)"]
    # R14 = 146 t without a multiply: t146 (dnfw.rift.perc.program)
    s += ["      R12 = LSHIFT R9 BY 7;", "      R13 = LSHIFT R9 BY 4;", "      R14 = R12 + R13;", "      R13 = LSHIFT R9 BY 1;",
          "      R14 = R14 + R13;                      // 146 t"]
    if n <= PAR_MIN:
        for k, slot in enumerate(frame_slots):
            s += [f"      R13 = {FRAME + RECORDS_OFFSET + 2 * slot:#x};", "      R13 = R13 + R14;"]
            s += _half("R1", "R13", f"{e}half_p{k}") + [f"      DM(I0, M6) = R1;                      // parameter {k}: {m.params[k].short}"]
    else:
        s += [f"      R13 = {FRAME + RECORDS_OFFSET + 2 * frame_slots[0]:#x};", "      R13 = R13 + R14;"]
        s += _row(n, f"{e}row")
    s += _fixes(L, fixes, m)
    s += ["      RTS;"]
    return "\n".join(s)


def _row(n: int, lab: str) -> list[str]:
    """(2026-12-20) N parameter words from N halfwords in a row of the frame, the first at byte address R13, to I0 on
    (one a word, unsigned): two halves a word read, its start's parity (bit 1 of the address: 146 t moves it with t)
    choosing one of two copies. Counted loops (R10), no DO; no conditional shift. Clobbers R0-R2, R10, R15, I1"""
    def pairs(count: int, name: str) -> list[str]:
        if not count:
            return []
        return [f"      R10 = {count};", f"{name}:", "      R1 = DM(I1, M6);", "      R0 = R15 AND R1;",
                "      DM(I0, M6) = R0;", "      R0 = LSHIFT R1 BY -16;", "      DM(I0, M6) = R0;", "      R10 = R10 - 1;",
                f"      IF NE JUMP (PC, 0x0);     // -> {name}."]

    def low_tail(odd: int) -> list[str]:
        return ["      R1 = DM(0, I1);", "      R0 = R15 AND R1;", "      DM(I0, M6) = R0;"] if odd else []
    s = ["      R15 = 2;", "      R2 = R15 AND R13;", "      R15 = -4;", "      R0 = R15 AND R13;", "      I1 = R0;",
         "      R15 = 0xFFFF;", "      R2 = PASS R2;", f"      IF NE JUMP (PC, 0x0);     // -> {lab}_odd."]
    s += pairs(n // 2, f"{lab}_even") + low_tail(n % 2) + [f"      JUMP (PC, 0x0);     // -> {lab}_done.", f"{lab}_odd:",
          "      R1 = DM(I1, M6);", "      R0 = LSHIFT R1 BY -16;", "      DM(I0, M6) = R0;"]
    s += pairs((n - 1) // 2, f"{lab}_oddp") + low_tail((n - 1) % 2) + [f"{lab}_done:"]
    return s


def _fixes(L: Layout, fixes: tuple[Fix | None, ...], m: DK.Module) -> list[str]:
    """each Fix on its parameter word in the voice (R4 = the voice): Fix.apply's code. Clobbers R1, R2, R13, I0"""
    if not any(fixes):
        return []
    s = [f"      R13 = {L.word('par0')};", "      R13 = R13 + R4;", "      I0 = R13;"]
    for k, f in enumerate(fixes):
        if f is None:
            continue
        s += [f"      R1 = DM({k}, I0);                      // parameter {k}: {m.params[k].short}, {f.kind}"]
        if f.kind == "scale":
            s += [f"      R1 = LSHIFT R1 BY {-f.shift};", "      R1 = LSHIFT R1 BY 8;"]
        else:
            s += [f"      R2 = {f.lo:#x};", "      R1 = MAX(R1, R2);"]
        s += [f"      R2 = {f.hi:#x};", "      R1 = MIN(R1, R2);", f"      DM({k}, I0) = R1;"]
    return s


def _half(d: str, a: str, low: str) -> list[str]:
    """D = the frame's 16-bit word at byte address A (R13), unsigned: dnfw.rift.perc.program _half_body's shape, a branch
    around the shift (our code has no conditional shift: the runner refuses one). LOW: a label of its own. Clobbers R0,
    R2, R15, I1"""
    return ["      R15 = 2;", f"      R2 = R15 AND {a};", "      R15 = -4;", f"      R0 = R15 AND {a};", "      I1 = R0;",
            f"      {d} = DM(0, I1);", "      R2 = PASS R2;", f"      IF EQ JUMP (PC, 0x0);     // -> {low}.",
            f"      {d} = LSHIFT {d} BY -16;", f"{low}:", "      R15 = 0xFFFF;", f"      {d} = R15 AND {d};"]


def unit_text(m: DK.Module, prefix: str, frame_slots: tuple[int, ...], area0: int, walk, area1: int = 0, area2: int = 0,
              fixes: tuple[Fix | None, ...] = ()) -> str:
    return "\n".join([".SECTION/PM seg_pmco;", shim(m, prefix, frame_slots, area0, walk, area1, area2, fixes), "",
                      f"// ---- {m.id} (vendored, digikit, AGPL-3.0), rewritten by dnfw.lampise.asm ----",
                      module_text(m, prefix, area1)]) + "\n"
