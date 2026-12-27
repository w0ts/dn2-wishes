# SPDX-License-Identifier: AGPL-3.0-or-later
"""Search the voice chain's loops (dnfw.voicechain.stages) for their shortest order and registers, and write the best
found into src/dnfw/voicechain/schedules.py. A stage keeps its present schedule when nothing shorter is found.

    python scripts/voicechain_schedule.py [--stage NAME ...] [--seconds 50] [--jobs 6] [--lag 0] [--write]
"""

from __future__ import annotations

import argparse
import pathlib
import pprint
import sys
import time
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src")]
OUT = ROOT / "src/dnfw/voicechain/schedules.py"
HEAD = '''# SPDX-License-Identifier: AGPL-3.0-or-later
"""Written by scripts/voicechain_schedule.py: the voice chain's loops, scheduled (dnfw.voicechain.kernel.Schedule)."""

from __future__ import annotations

from .kernel import Schedule

'''


def one(job: tuple) -> tuple:
    name, seed, seconds, lag = job
    from dnfw.voicechain import kernel, stages
    end = time.monotonic() + seconds
    return name, kernel.search(stages.ALL[name](), seed, lambda: time.monotonic() < end, lag=lag)


def main() -> int:
    from dnfw.voicechain import kernel, stages
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("--stage", action="append", choices=sorted(stages.ALL))
    ap.add_argument("--seconds", type=float, default=50)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--lag", type=int, default=0)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    names = a.stage or list(stages.ALL)
    per = max(1, a.jobs // len(names))
    seconds = a.seconds / -(-len(names) * per // a.jobs)
    try:
        from dnfw.voicechain.schedules import SCHEDULES as best
        best = dict(best)
    except ImportError:
        best = {}
    with ProcessPoolExecutor(a.jobs) as ex:
        for name, s in ex.map(one, [(n, a.seed + 1000 * k, seconds, a.lag) for n in names for k in range(per)]):
            if s and (name not in best or kernel.length(s) < kernel.length(best[name])):
                best[name] = s
    for n in names:
        print(f"{n}: {kernel.length(best[n]) if n in best else 'none'} instructions a sample (floor {kernel.floor(stages.ALL[n]())})")
    if a.write:
        body = "SCHEDULES: dict[str, Schedule] = {\n"
        for n, s in best.items():
            kernel.replay(stages.ALL[n](), s)
            body += f"    {n!r}: Schedule(\n        lines=(\n" + "".join(f'            "{ln}",\n' for ln in s.lines) + "        ),\n"
            body += f"        regs={pprint.pformat(s.regs, width=10**6)},\n        slots={s.slots!r},\n    ),\n"
        OUT.write_text(HEAD + body + "}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
