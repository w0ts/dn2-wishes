"""Which of sharc_waverider_m5.py's step names something runs, read from its source (2026-12-19)."""

from __future__ import annotations

import re
from collections.abc import Iterable

# steps the runner loops over by their first part ("mnm-ma"); the parts themselves are in its default list
FAMILIES = ("mnm", "drum", "ghost", "rift", "scratch")


def named(source: str) -> set[str]:
    """the steps the runner asks for by name: `if "stockout" in steps`"""
    return set(re.findall(r'"([a-z0-9-]+)" in steps', source))


def unknown(asked: Iterable[str], default: Iterable[str], source: str) -> list[str]:
    """the names asked for that nothing runs ("rift": every part of it in one process)"""
    return sorted(set(asked) - set(default) - named(source) - {"rift"})


def without_code(default: Iterable[str], source: str) -> list[str]:
    """the default steps no code runs"""
    have = named(source)
    return [s for s in default if s not in have and s.split("-")[0] not in FAMILIES]
