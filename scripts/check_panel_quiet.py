"""Every soft reset of ours quiets the panel link first (guest-hang, 2026-11-27; csrc/multitone/guest.h).

    python scripts/check_panel_quiet.py [ROOT]      (exit 0: every RCR access in csrc/ is preceded by the call)

Our soft resets write RCR SOFTRST (0xEC090000). Stock's own reset (0x40005608) first waits for its panel UART ring
and UART8's transmitter (0x400023f6); a reset that does not cuts a panel command and leaves the panel controller
(which SOFTRST does not reset) parsing the stream off by the bytes it lost, until a power cycle
(docs/research/coldfire/guest-hang-2026-11-27.md, cause A). So every access of 0xEC090000 in csrc/ (code, not
comments) must sit in a C function whose body calls `mt1_panel_quiet();` on an earlier line, or in an assembly
routine (from its label) with a `jsr mt1_panel_quiet` before it. Anything else, or a file that spells the register
another way the scan cannot follow (0xEC09 alone), fails.

Before the scan the check proves itself on its own samples (a reset without the call, one with the call after the
write, one in a comment, an assembly one; each must be judged as stated), so a scan that sees nothing cannot pass.
"""

from __future__ import annotations

import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
RCR = re.compile(r"0x0*ec090000", re.IGNORECASE)
RCR_PART = re.compile(r"0x0*ec09(?![0-9a-f])", re.IGNORECASE)       # the high half alone: a register built in parts
CALL_C = re.compile(r"\bmt1_panel_quiet\s*\(\s*\)\s*;")
CALL_S = re.compile(r"\bjsr\s+(%pc@\()?mt1_panel_quiet\b|\bbsr(\.[lw])?\s+mt1_panel_quiet\b")
LABEL_S = re.compile(r"^\s*([A-Za-z_.$][\w.$]*)\s*:")
SUFFIXES = (".c", ".h", ".S", ".s")


def strip_c(text: str) -> str:
    """the source with every comment and string turned into spaces (newlines kept: the line numbers hold)"""
    out, i, n = [], 0, len(text)
    while i < n:
        two = text[i:i + 2]
        if two == "/*":
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
        elif two == "//":
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif text[i] in "\"'":
            q, j = text[i], i + 1
            while j < n and text[j] != q and text[j] != "\n":
                j += 2 if text[j] == "\\" else 1
            j = min(j + 1, n)
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def strip_s(text: str) -> str:
    """assembly: C comments (a .S goes through the preprocessor) and `|` / `#` line comments out"""
    lines = []
    for ln in strip_c(text).split("\n"):
        k = ln.find("|")
        lines.append(ln[:k] if k >= 0 else ln)
    return "\n".join(lines)


def c_function_start(lines: list[str], at: int) -> int | None:
    """the line of the `{` at column 0 that opens the function holding line AT (this tree's style), or None"""
    for k in range(at, -1, -1):
        if lines[k].startswith("{"):
            return k
        if lines[k].startswith("}") and k != at:
            return None                       # past the end of the function before: not inside one
    return None


def check_text(name: str, text: str) -> list[str]:
    """-> the problems in one file (empty: every RCR access is preceded by the call)"""
    asm = name.endswith((".S", ".s"))
    code = (strip_s if asm else strip_c)(text)
    lines = code.split("\n")
    bad = []
    for k, ln in enumerate(lines):
        if not RCR.search(ln):
            if RCR_PART.search(ln):
                bad.append(f"{name}:{k + 1}: 0xEC09 alone: RCR built in parts, which this check cannot follow")
            continue
        if asm:
            start = next((j for j in range(k, -1, -1) if LABEL_S.match(lines[j])), None)
            if start is None or not any(CALL_S.search(x) for x in lines[start:k]):
                bad.append(f"{name}:{k + 1}: an RCR access with no `jsr mt1_panel_quiet` before it in its routine")
            continue
        start = c_function_start(lines, k)
        if start is None:
            bad.append(f"{name}:{k + 1}: an RCR access outside a function body")
        elif not any(CALL_C.search(x) for x in lines[start:k]):
            bad.append(f"{name}:{k + 1}: an RCR access with no mt1_panel_quiet(); before it in its function")
    return bad


def scan(root: pathlib.Path) -> tuple[list[str], list[str]]:
    """-> (the accesses found, as file:line; the problems)"""
    found, bad = [], []
    for p in sorted(pathlib.Path(d, n) for d, _, ns in os.walk(root / "csrc", followlinks=True) for n in ns):   # (follows the kit symlinks into third_party/multitone)
        if p.suffix not in SUFFIXES or not p.is_file():
            continue
        text = p.read_text(errors="replace")
        rel = p.relative_to(root).as_posix()
        code = (strip_s if p.suffix in (".S", ".s") else strip_c)(text)
        found += [f"{rel}:{k + 1}" for k, ln in enumerate(code.split("\n")) if RCR.search(ln)]
        bad += check_text(rel, text)
    return found, bad


SAMPLES = (
    ("ok.c", "static void r(void)\n{\n    mt1_panel_quiet();\n    *(volatile u8 *)0xEC090000u = 0x80;\n}\n", True),
    ("none.c", "static void r(void)\n{\n    *(volatile u8 *)0xEC090000u = 0x80;\n}\n", False),
    ("after.c", "static void r(void)\n{\n    *(volatile u8 *)0xEC090000u = 0x80;\n    mt1_panel_quiet();\n}\n", False),
    ("other.c", "void a(void)\n{\n    mt1_panel_quiet();\n}\nvoid b(void)\n{\n    *(volatile u8 *)0xEC090000u = 0x80;\n}\n",
     False),
    ("comment.c", "/* RCR SOFTRST (0xEC090000) */\nstatic void r(void)\n{\n    /* mt1_panel_quiet(); */\n"
     "    *(volatile u8 *)0xec090000 = 0x80;\n}\n", False),
    ("only_comment.c", "/* stock writes 0xEC090000 */\nint x;\n", True),
    ("parts.c", "void r(void)\n{\n    mt1_panel_quiet();\n    *(volatile u8 *)(0xEC09u << 16) = 0x80;\n}\n", False),
    ("ok.S", "r:\n    jsr mt1_panel_quiet\n    move.b #0x80,0xec090000\n", True),
    ("none.S", "r:\n    move.b #0x80,0xec090000 | reset\n", False),
)


def self_test() -> list[str]:
    """the check's own samples: -> the ones it judged wrongly"""
    return [n for n, text, ok in SAMPLES if (not check_text(n, text)) != ok]


def main() -> int:
    root = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT
    wrong = self_test()
    if wrong:
        print(f"FAIL the check's own samples judged wrongly: {', '.join(wrong)}")
        return 1
    found, bad = scan(root)
    for b in bad:
        print(f"FAIL {b}")
    if not found:
        print("FAIL no RCR access found in csrc/: the scan sees nothing (moved?)")
        return 1
    if bad:
        return 1
    print(f"PASS {len(found)} RCR accesses in csrc/, each after mt1_panel_quiet() in its function "
          f"({', '.join(found)}); the check's {len(SAMPLES)} samples judged right")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
