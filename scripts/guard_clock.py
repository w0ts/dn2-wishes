"""guard_clock.py -- is the frame guard's clock really fed in a runner case? (2026-12-19)

The scenes that load the frame guard (scripts/audit_reserve.py, audit_guard_scenes.py, audit_locked_out.py,
audit_late_guard.py, emu_cushion.py) feed every `Rn = EMUCLK;` of our per-block code a moving clock. On the 2.0 line the end
mark of our voices (dnfw.perc.guard.OURS_END) moved from smp.asm to rift.asm and their list of files did not follow: the
mark read 0, the guard learned no tail, LIMIT stayed at its highest and no scene left a voice out, so the cases passed
without testing anything. Two checks make that fail: the file that holds the end mark must be among those fed
(check_files), and over a case the mark must fall inside each block and the guard must have learned a tail (check_rows)."""
from __future__ import annotations

import pathlib
import re
from collections.abc import Iterable, Sequence

LATEST = 8                                     # frames: an end mark later than this after its block's start is no mark of that block


def code(text: str) -> list[str]:
    """an .asm file's instructions: no comments, directives or labels"""
    lines = (ln.split("//", 1)[0].strip() for ln in text.splitlines())
    return [c for c in lines if c and not c.startswith(".") and not c.endswith(":")]


def end_mark_files(folder: pathlib.Path, ours_end: int) -> list[str]:
    """the .asm files (stems) of FOLDER that store a fresh EMUCLK at OURS_END: `Rn = EMUCLK;`, then `DM(OURS_END) = Rn;`"""
    out = []
    for f in sorted(folder.glob("*.asm")):
        src = code(f.read_text(encoding="utf-8"))
        for a, b in zip(src, src[1:]):
            m = re.fullmatch(r"(R\d+) = EMUCLK;", a)
            if m and b.lower() == f"dm({ours_end:#x}) = {m.group(1)};".lower():
                out.append(f.stem)
                break
    return out


def check_files(fed: Iterable[str], marks: Sequence[str]) -> None:
    """every file with the end mark (MARKS) is among the files whose clock reads are FED, and there is one"""
    missing = sorted(set(marks) - set(fed))
    if not marks or missing:
        raise SystemExit("guard_clock: " + ("no file stores the end mark of our voices (OURS_END)" if not marks else
                                            f"the end mark is in {', '.join(missing)}.asm, whose clock reads are not fed"))


def check_rows(ends: Sequence[int], tails: Sequence[int], period: int, what: str = "case") -> None:
    """ENDS: each block's OURS_END less its start (cycles, mod 2^32); TAILS: the guard's TAIL word after each block"""
    bad = [b for b, e in enumerate(ends) if not 0 < e < LATEST * period]
    if bad:
        raise SystemExit(f"guard_clock: {what}: the end mark was not hit in block {bad[0]} ({len(bad)} of {len(ends)} blocks): "
                         "the guard's clock is not fed, the case tests nothing")
    if not any(tails):
        raise SystemExit(f"guard_clock: {what}: the guard read a tail of 0 in all {len(tails)} blocks: its LIMIT never moved")
