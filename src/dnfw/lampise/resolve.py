"""The lampised unit's text assembled (selas, through scripts/sharc_waverider_m3._selas and its checks) with its branches
and return addresses resolved: the near form (`JUMP (PC, n); // -> label.`, CALL the same) counted from the branch's own
place in short words, the return form (`I13 = 0x..; // return address - 1: label. - 1`) the label's address at LOAD_SW
less one. Repeated until no literal changes (a literal's width can move the code after it).

Needs selas (scripts/sharc_waverider_render.SELAS, DNFW_SELAS): the bench container, or Linux with the tool.
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
NEAR = re.compile(r"((?:JUMP|CALL)\s+\(PC,\s*)(-?0x[0-9a-fA-F]+)(\);\s*//\s*->\s*)([A-Za-z_][\w.]*)\.")
RET = re.compile(r"(=\s*)(0x[0-9a-fA-F]+)(;\s*//\s*return address - 1:\s*)([A-Za-z_][\w.]*)\.\s*-\s*1")
# the absolute form (`JUMP 0x..; // => label.`, CALL the same): only the check's reference build uses it (a linked
# digikit image's branches), a unit never does
ABS = re.compile(r"((?:JUMP|CALL)\s+)(0x[0-9a-fA-F]+)(;\s*//\s*=>\s*)([A-Za-z_][\w.]*)\.")


def _scripts():
    for p in (ROOT / "scripts", ROOT / "src"):
        if str(p) not in sys.path:
            sys.path.insert(0, str(p))


def instruction_lines(text: str) -> list[int]:
    """the line numbers m3._selas labels (x_i): a line with code that is no directive and no label"""
    out = []
    for n, line in enumerate(text.split("\n")):
        t = line.split("//", 1)[0].strip()
        if t and not t.startswith(".") and not t.endswith(":"):
            out.append(n)
    return out


def labels(text: str) -> dict[str, int]:
    """label -> the index (in instruction_lines) of the instruction it stands before"""
    out, k, pend = {}, 0, []
    for line in text.split("\n"):
        t = line.split("//", 1)[0].strip()
        if not t or t.startswith("."):
            continue
        if t.endswith(":"):
            pend.append(t[:-1])
            continue
        for p in pend:
            out[p] = k
        pend = []
        k += 1
    for p in pend:
        raise ValueError(f"label {p!r} stands before no instruction")
    return out


def fix(text: str, load_sw: int, offs: list[int]) -> str:
    """TEXT with every near and return literal set from the layout OFFS (byte offsets of the instructions)"""
    lab = labels(text)
    addr = {name: load_sw + offs[k] // 2 for name, k in lab.items()}
    lines = text.split("\n")
    for k, n in enumerate(instruction_lines(text)):
        here = load_sw + offs[k] // 2

        def near(m, here=here):
            if m.group(4) not in addr:
                raise ValueError(f"no label {m.group(4)!r}")
            d = addr[m.group(4)] - here
            return f"{m.group(1)}{'-' if d < 0 else ''}{abs(d):#x}{m.group(3)}{m.group(4)}."

        def ret(m):
            if m.group(4) not in addr:
                raise ValueError(f"no label {m.group(4)!r}")
            return f"{m.group(1)}{addr[m.group(4)] - 1:#x}{m.group(3)}{m.group(4)}. - 1"
        def absolute(m):
            if m.group(4) not in addr:
                raise ValueError(f"no label {m.group(4)!r}")
            return f"{m.group(1)}{addr[m.group(4)]:#x}{m.group(3)}{m.group(4)}."
        lines[n] = ABS.sub(absolute, RET.sub(ret, NEAR.sub(near, lines[n])))
    return "\n".join(lines)


def _selas_raw(src: pathlib.Path, work: pathlib.Path) -> tuple[bytes, list[int]]:
    """selas alone, a label before every instruction as m3._selas puts them, none of m3's checks or fixes: the check's
    reference build only (digikit's bytes as digikit's own selas build makes them, docs/design/dsp-load/lampise.md 6)"""
    import sharc_waverider_render as m1
    from dnfw.image import sharc_object
    lines, k = [], 0
    for line in src.read_text(encoding="utf-8").splitlines():
        t = line.split("//", 1)[0].strip()
        if t and not t.startswith(".") and not t.endswith(":"):
            lines += [f".GLOBAL x_i{k};", f"x_i{k}:"]
            k += 1
        lines.append(line)
    lab, obj = work / (src.stem + "_lab.asm"), work / (src.stem + ".doj")
    lab.write_bytes(("\n".join(lines) + "\n").encode())
    r = m1._wsl(f"{m1.SELAS} -proc ADSP-21569 -o {m1._wsl_path(obj)} {m1._wsl_path(lab)}\n", work)
    if r.returncode or not obj.exists():
        raise ValueError(f"selas failed for {src.name}:\n{r.stdout}{r.stderr}")
    data = obj.read_bytes()
    syms = sharc_object.symbols(data)
    return sharc_object.code(data, "seg_pmco"), [2 * syms[f"x_i{j}"] for j in range(k)]


_ASHIFT_IMM = re.compile(r"^\s*R\d+\s*=\s*ASHIFT\s+R\d+\s+BY\s+-?\d+\s*;", re.I)


def fix_ashift_imm(be: bytes, offs: list[int], text: str) -> bytes:
    """(2026-12-20, TERRAIN) `Rn = ASHIFT Rx BY k` (an immediate): selas writes its shifter op as 0x20 (bits 21:16),
    which neither the DSP's own code nor digikit's runner knows ("unsupported ShiftImm opcode 0x20", reader.asm); stock
    1.11's 102 immediate ASHIFTs carry 0x01 there, and 0x78 in bits 30:27 when k is negative (0x023e7801ff8e at sw
    0x1c0ce4: ASHIFT by -1; 0x023e00010467 positive), as its LSHIFTs (m3.fix_shift_imm). Each such line's 6 bytes are
    set to that form; one in neither form is refused"""
    out = bytearray(be)
    lines = text.split("\n")
    for k, n in enumerate(instruction_lines(text)):
        if not _ASHIFT_IMM.match(lines[n].split("//", 1)[0]):
            continue
        o = offs[k]
        insn = out[o:o + 6]
        neg = insn[4] & 0x80 if len(insn) == 6 else 0
        if len(insn) == 6 and insn[:2] == b"\x02\x3e" and insn[3] == 0x01 and insn[2] == (0x78 if neg else 0):
            continue
        if len(insn) != 6 or insn[:2] != b"\x02\x3e" or insn[3] != 0x20 or insn[2] not in (0, 0x78):
            raise ValueError(f"{lines[n].strip()!r}: selas wrote {bytes(insn).hex()}, not the immediate ASHIFT it is fixed from")
        out[o + 2], out[o + 3] = (0x78 if neg else 0), 0x01
    return bytes(out)


def resolve(text: str, load_sw: int, work: pathlib.Path, checked: bool = True) -> tuple[str, bytes, list[int]]:
    """-> (the resolved text, its object parcels, the instructions' byte offsets). CHECKED: through m3._selas and its
    checks (every unit); False only for the check's reference build."""
    _scripts()
    import sharc_waverider_m3 as m3
    work.mkdir(parents=True, exist_ok=True)
    for _ in range(8):
        src = work / "unit.asm"
        src.write_text(text, encoding="utf-8", newline="\n")
        be, offs = m3._selas(src, work) if checked else _selas_raw(src, work)
        if len(offs) != len(instruction_lines(text)):
            raise ValueError(f"selas laid out {len(offs)} instructions, the text has {len(instruction_lines(text))}")
        new = fix(text, load_sw, offs)
        if new == text:
            return text, fix_ashift_imm(be, offs, text), offs
        text = new
    raise ValueError("the branch literals did not settle")


def return_offsets(text: str, offs: list[int]) -> list[int]:
    """the byte offsets of the instructions holding a return address (the unit's code relocations)"""
    idx = {n: k for k, n in enumerate(instruction_lines(text))}
    return [offs[idx[n]] for n, line in enumerate(text.split("\n")) if RET.search(line)]
