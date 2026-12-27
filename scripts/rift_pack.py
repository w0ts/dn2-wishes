# SPDX-License-Identifier: AGPL-3.0-or-later
"""Look for shorter schedules of RIFT's packed code (dnfw.rift.pack): every graph of a module (dnfw.rift.silt_graphs, ...) is tried
with the seeds 0..N-1, and the module's SEEDS are written again with the best.

    python scripts/rift_pack.py dnfw.rift.silt_graphs 3000 [graph ...]"""
from __future__ import annotations

import importlib
import pathlib
import re
import sys

SRC = pathlib.Path(__file__).resolve().parents[1] / "src"


def main(name: str, seeds: int, *graphs: str) -> None:
    sys.path.insert(0, str(SRC))
    pack = importlib.import_module("dnfw.rift.pack")
    search = pack.search
    M = importlib.import_module(name)
    best = {}
    for g in graphs or M.ALL:
        now = M.SEEDS.get(g)
        old = search(M.ALL[g](), [now]) if now is not None else None
        have = old and old[0]                          # (None: the graph changed, and its seed finds nothing)
        found = search(M.ALL[g](), range(seeds))
        if found is None and have is None:
            raise SystemExit(f"{g}: no seed under {seeds} finds registers for it")
        best[g] = now if found is None or have is not None and have <= found[0] else found[1]
        print(f"{g}: {have} -> {found and found[0]}", flush=True)
    lines, line = [], "SEEDS: dict[str, int] = {"
    for g, seed in {**{g: s for g, s in M.SEEDS.items() if g in M.ALL}, **best}.items():
        part = f'"{g}": {seed}, '
        if len(line + part) > 130:
            lines.append(line.rstrip())
            line = " " * 25
        line += part
    lines.append(line.rstrip(", ") + "}")
    path = pathlib.Path(M.__file__)
    text = path.read_text()
    new = re.sub(r"^SEEDS: dict\[str, int\] = \{.*?\}$", lambda _: "\n".join(lines), text, count=1, flags=re.M | re.S)
    path.write_text(new)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), *sys.argv[3:])
