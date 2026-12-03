"""Multitone's early +Drive driver never writes the card (docs/design/multitone/nobs2.md 2.4, 2.5 option D; the User,
2026-11-28: "the early path never writes the +Drive").

    python scripts/check_early_readonly.py [ROOT]     (exit 0: csrc/multitone/early/ can only read the card)

The proof is a chain: the gate's code-fresh step proves the built chunk is what these sources compile to now; this
check proves the sources can send no command but the read-only set. In csrc/multitone/early/ (code, not comments):

1. the eSDHC's base (0xFC0CC000) is spelled once, in early.h, and every eSDHC register macro is derived from it there;
   no other spelling of an eSDHC address (0xFC0CC...), no eDMA address (0xFC044..., 0xFC045...: a DMA could move data
   to the card), no RCR (0xEC090000);
2. XFERTYP (the register that issues a command) is written in exactly one statement, in e_mmc.c's cmd(), after
   cmd() has called allowed() and returned on its refusal;
3. DATPORT (data to the card when written) is never assigned, and nothing else names its offset (E_SD + 0x20);
4. allowed() returns 1 only for case labels whose words (the X_CMD* macros) issue a command of the read-only set:
   CMD0 1 2 3 7 8 9 10 13 16 18, a data phase only as a read (DPSEL with DTDSEL); CMD6 only behind a branch that
   returns `arg == ARG_HS || arg == ARG_BW`, those two arguments being the volatile switches stock makes at every
   boot (write byte, HS_TIMING 185 = 1 and BUS_WIDTH 183 = 1); its default returns 0;
5. the IRQ3 pin's assignment (E_PAR_4D, the 2026-11-27 pin) is never written.

Before the scan the check proves itself on its own samples (a write command in allowed(), a CMD6 with any argument,
a DATPORT write, a second XFERTYP write, an eDMA address, ...): each must fail, the true sources must pass.
"""

from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
EARLY = "csrc/multitone/early"
READ_ONLY = {0, 1, 2, 3, 7, 8, 9, 10, 13, 16, 18}          # eMMC commands that never change the card's contents
SWITCH_ARGS = {"ARG_HS": 0x03B90100, "ARG_BW": 0x03B70100}  # CMD6 write byte: HS_TIMING (185) = 1, BUS_WIDTH (183) = 1
DPSEL, DTDSEL = 1 << 21, 1 << 4

sys.path.insert(0, str(ROOT / "scripts"))
from check_panel_quiet import strip_c                    # noqa: E402  (comments and strings blanked, lines kept)

DEFINE = re.compile(r"^\s*#\s*define\s+(\w+)\s+(.+?)\s*$", re.MULTILINE)
HEX = re.compile(r"0x[0-9a-fA-F]+")


def defines(code: str) -> dict[str, str]:
    return {m.group(1): m.group(2) for m in DEFINE.finditer(code)}


def value(expr: str) -> int | None:
    """a macro's value when it is one integer literal (0x... or decimal, an optional u), else None"""
    m = re.fullmatch(r"\(?\s*(0x[0-9a-fA-F]+|\d+)[uUlL]*\s*\)?", expr.strip())
    return int(m.group(1), 0) if m else None


def function_body(code: str, name: str) -> str | None:
    """the body of C function NAME (from its `{` at column 0 to the `}` at column 0), or None"""
    m = re.search(rf"^[\w \*]*\b{name}\s*\([^)]*\)\s*\n\{{\n", code, re.MULTILINE)
    if not m:
        return None
    end = code.find("\n}\n", m.end())
    return code[m.end():end if end >= 0 else len(code)]


def check_files(files: dict[str, str]) -> list[str]:
    """{name: text} of the early folder -> the problems (empty: read only)"""
    bad = []
    code = {n: strip_c(t) for n, t in files.items()}
    allcode = "\n".join(code.values())
    if "early.h" not in code or "e_mmc.c" not in code:
        return ["early.h or e_mmc.c missing"]
    # 1. addresses
    for n, c in code.items():
        for h in HEX.findall(c):
            v = int(h, 16)
            if 0xFC0CC000 <= v <= 0xFC0CCFFF and not (n == "early.h" and v == 0xFC0CC000):
                bad.append(f"{n}: {h}: an eSDHC address spelled outside early.h's E_SD")
            if 0xFC044000 <= v <= 0xFC045FFF:
                bad.append(f"{n}: {h}: an eDMA address")
            if v == 0xEC090000:
                bad.append(f"{n}: {h}: RCR (a soft reset)")
    hdr = defines(code["early.h"])
    if value(hdr.get("E_SD", "")) != 0xFC0CC000:
        bad.append("early.h: E_SD is not 0xFC0CC000")
    for k, v in hdr.items():
        if k.startswith("E_SD_") and "E_SD" not in v and value(v) is None:
            bad.append(f"early.h: {k} is not derived from E_SD")
    if not re.search(r"E_SD_DATPORT\s+\(E_SD\s*\+\s*0x20u?\)", code["early.h"]):
        bad.append("early.h: E_SD_DATPORT is not (E_SD + 0x20)")
    if not re.search(r"E_SD_XFERTYP\s+\(E_SD\s*\+\s*0x0?Cu?\)", code["early.h"]):
        bad.append("early.h: E_SD_XFERTYP is not (E_SD + 0x0C)")
    # E_SD + an offset anywhere but early.h's macros: only through e_sd_offs (reads), never 0x20
    for n, c in code.items():
        for m in re.finditer(r"E_SD\s*\+\s*(0x[0-9a-fA-F]+|\d+)", c):
            line = c[c.rfind("\n", 0, m.start()) + 1:c.find("\n", m.end())]
            dp_define = n == "early.h" and re.match(r"\s*#\s*define\s+E_SD_DATPORT\s", line)
            if int(m.group(1).rstrip("uU"), 0) == 0x20 and not dp_define:
                bad.append(f"{n}: E_SD + 0x20 (DATPORT) named directly")
        if n != "early.h" and re.search(r"E_SD\s*\+\s*e_sd_offs\s*\[[^\]]*\]\s*\)\s*=[^=]", c):
            bad.append(f"{n}: a write through e_sd_offs")
        if re.search(r"0x20u?\s*,", c) and n == "e_save.c":
            bad.append(f"{n}: 0x20 in e_sd_offs (DATPORT: a read pops a word)")
    # 2. XFERTYP: one write, in cmd(), after the guard
    writes = [(n, m.start()) for n, c in code.items() for m in re.finditer(r"E_R32\s*\(\s*E_SD_XFERTYP\s*\)\s*=[^=]", c)]
    if len(writes) != 1 or writes[0][0] != "e_mmc.c":
        bad.append(f"XFERTYP written {len(writes)} times ({sorted({n for n, _ in writes})}), not once in e_mmc.c")
    body = function_body(code["e_mmc.c"], "cmd")
    if body is None:
        bad.append("e_mmc.c: no cmd()")
    else:
        g = re.search(r"if\s*\(\s*!\s*allowed\s*\(\s*x\s*,\s*arg\s*\)\s*\)\s*\{[^}]*\breturn\b[^}]*\}", body)
        w = re.search(r"E_R32\s*\(\s*E_SD_XFERTYP\s*\)\s*=\s*x\s*;", body)
        if not g or not w or g.start() > w.start():
            bad.append("e_mmc.c: cmd() does not refuse (return) on !allowed(x, arg) before XFERTYP = x")
    # 3. DATPORT never assigned
    for n, c in code.items():
        if re.search(r"E_SD_DATPORT\s*\)\s*(=[^=]|[|&^+\-]=)", c):
            bad.append(f"{n}: DATPORT written")
    # 4. allowed()
    mmc = defines(code["e_mmc.c"])
    abody = function_body(code["e_mmc.c"], "allowed")
    if abody is None:
        bad.append("e_mmc.c: no allowed()")
    else:
        if not re.search(r"default\s*:\s*return\s+0\s*;", abody):
            bad.append("allowed(): its default does not return 0")
        for blk in re.finditer(r"((?:case\s+\w+\s*:\s*)+)(return[^;]*;)", abody):
            labels = re.findall(r"case\s+(\w+)\s*:", blk.group(1))
            ret = re.sub(r"\s+", " ", blk.group(2))
            for lab in labels:
                word = value(mmc.get(lab, ""))
                if word is None:
                    bad.append(f"allowed(): {lab} is not a literal XFERTYP word")
                    continue
                idx = (word >> 24) & 0x3F
                if word & DPSEL and not word & DTDSEL:
                    bad.append(f"allowed(): {lab} {word:#010x} has a write data phase")
                if idx == 6:
                    if ret != "return arg == ARG_HS || arg == ARG_BW;":
                        bad.append(f"allowed(): CMD6 ({lab}) not restricted to ARG_HS / ARG_BW: {ret!r}")
                    for a, want in SWITCH_ARGS.items():
                        if value(mmc.get(a, "")) != want:
                            bad.append(f"e_mmc.c: {a} is not {want:#010x}")
                elif idx not in READ_ONLY:
                    bad.append(f"allowed(): {lab} {word:#010x} is CMD{idx}, not in the read-only set")
                elif ret != "return 1;":
                    bad.append(f"allowed(): {lab}: unexpected {ret!r}")
        if not re.search(r"case\s+\w+\s*:", abody):
            bad.append("allowed(): no case label found (the scan sees nothing)")
    # 5. the IRQ3 pin
    if re.search(r"E_R8\s*\(\s*E_PAR_4D\s*\)\s*(=[^=]|[|&^]=)", allcode):
        bad.append("E_PAR_4D (the IRQ3 pin) written")
    return bad


def read_tree(root: pathlib.Path) -> dict[str, str]:
    d = root / EARLY
    return {p.name: p.read_text(errors="replace") for p in sorted(d.glob("*.[ch]"))}


def mutate(files: dict[str, str], name: str, old: str, new: str) -> dict[str, str] | None:
    if old not in files.get(name, ""):
        return None
    return {**files, name: files[name].replace(old, new, 1)}


MUTANTS = (                                  # (what, file, old, new): each must be refused
    ("a write command allowed", "e_mmc.c", "case X_CMD13:", "case X_CMD13: case X_CMD25:"),
    ("CMD6 with any argument", "e_mmc.c", "return arg == ARG_HS || arg == ARG_BW;", "return 1;"),
    ("a DATPORT write", "e_mmc.c", "u32 w = E_R32(E_SD_DATPORT);", "u32 w = 0; E_R32(E_SD_DATPORT) = w;"),
    ("a second XFERTYP write", "e_mmc.c", "static void stamp(u32 step)\n{",
     "static void stamp(u32 step)\n{\n    E_R32(E_SD_XFERTYP) = 0x19000000u;"),
    ("the guard after the write", "e_mmc.c", "    if (!allowed(x, arg)) {", "    if (0) {"),
    ("an eDMA address", "e_mmc.c", "#define BLK       0x200u", "#define BLK       0x200u\n#define TCD 0xFC045760u"),
    ("the IRQ3 pin written", "e_mmc.c", "    E_R8(E_PAR_50) =", "    E_R8(E_PAR_4D) = 0x30u;\n    E_R8(E_PAR_50) ="),
    ("an eSDHC address spelled elsewhere", "e_mmc.c", "#define BLK       0x200u",
     "#define BLK       0x200u\n#define DP 0xFC0CC020u"),
    ("DATPORT by its offset", "e_mmc.c", "u32 w = E_R32(E_SD_DATPORT);", "u32 w = E_R32(E_SD + 0x20u);"),
    ("the default allowed", "e_mmc.c", "    default:\n        return 0;", "    default:\n        return 1;"),
)


def self_test(files: dict[str, str]) -> list[str]:
    """-> what the check judged wrongly on its own mutants of the true sources"""
    wrong = []
    for what, name, old, new in MUTANTS:
        m = mutate(files, name, old, new)
        if m is None:
            wrong.append(f"{what} (the mutant's text is not in {name}: update the check)")
        elif not check_files(m):
            wrong.append(what)
    return wrong


def main() -> int:
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
    files = read_tree(root)
    if not files:
        print(f"FAIL {EARLY}: no sources")
        return 1
    wrong = self_test(files)
    for w in wrong:
        print(f"FAIL the check's own mutant passed: {w}")
    bad = check_files(files)
    for b in bad:
        print(f"FAIL {b}")
    if wrong or bad:
        return 1
    print(f"PASS {EARLY}: {len(files)} files; XFERTYP written once, behind allowed() (read-only commands, CMD6 only "
          f"HS_TIMING/BUS_WIDTH); DATPORT never written; no eDMA, RCR or IRQ3-pin write; "
          f"{len(MUTANTS)} mutants refused")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
