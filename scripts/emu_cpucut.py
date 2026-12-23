"""The UI pass's own polls in the ColdFire emulator, instruction counts by function (2026-12-17, the three constant cuts
of docs/design/dsp-load/load-2.0-2026-12-17.md section 5; read-only measurement, never a gate step).

Run inside emu_waverider_menu.py's link16 scenarios, which play the +Drive and the DSP: with CPUCUT_OUT=FILE.json and
CPUCUT_CODE_JSON=waverider_code.json (the build's: its c_text_symbols name the functions) set,

  bulk   after the scenario (a pool of 3 + 40 samples LOADed TO PROJECT, a library of 40): link.c's poll smp_boot (the
         identity engine's sweep, ident.c smp_id_poll, inside it) for WARM passes, then MEASURE passes counted, each
         with an audio period between
  lou    after the scenario (emu_lou.py: lamps.c's units, a genie LIVE, nothing changing): lou_poll for WARM passes,
         then MEASURE passes counted, each with a period between

and writes {scenario: {"passes", "per_pass", "functions": {name: instructions a pass}}} into FILE (merged).

Instruction counts are not CPU time (docs/research/coldfire/cpu-look-2026-11-28.md, docs/guides/cpu-speed.md 0): the
UI pass's loops read DDR and call through tables; the DN2's profile A/B is the measure. These counts say how much
work a pass does, before and after a cut, on the same machine state.
"""

from __future__ import annotations

import bisect
import collections
import json
import os
import pathlib

WARM = int(os.environ.get("CPUCUT_WARM", "400"))
MEASURE = int(os.environ.get("CPUCUT_MEASURE", "64"))


class FnCount:
    """instructions by function of the C chunk (c_text_symbols), 'other' outside it"""

    def __init__(self, uc, code_json: str) -> None:
        syms = json.loads(pathlib.Path(code_json).read_text())["c_text_symbols"]
        items = sorted((a, n) for n, a in syms.items())
        self.addrs = [a for a, _ in items]
        self.names = [n for _, n in items]
        self.uc = uc
        self.n: collections.Counter = collections.Counter()
        self.cache: dict[int, str] = {}

    def _code(self, uc, pc, size, _):
        f = self.cache.get(pc)
        if f is None:
            i = bisect.bisect_right(self.addrs, pc) - 1
            f = self.names[i] if i >= 0 and pc - self.addrs[i] < 0x4000 else f"other {pc >> 16:#06x}xxxx"
            self.cache[pc] = f
        self.n[f] += 1

    def run(self, fn) -> None:
        from unicorn import UC_HOOK_CODE
        h = self.uc.hook_add(UC_HOOK_CODE, self._code)
        flush = getattr(self.uc, "ctl_flush_tb", None)     # (blocks translated before the hook would run unhooked)
        if flush is not None:
            flush()
        try:
            fn()
        finally:
            self.uc.hook_del(h)


def measure(ctx: dict, scenario: str, poll: str, *args: int, passes: int = MEASURE) -> dict:
    """WARM passes of POLL, then MEASURE counted, an audio period before each -> the counts"""
    call, period = ctx["call"], ctx["period"]
    for _ in range(WARM):
        period()
        call(poll, *args)
    fc = FnCount(ctx["uc"], os.environ["CPUCUT_CODE_JSON"])
    total = 0
    for _ in range(passes):
        period()
        before = sum(fc.n.values())
        fc.run(lambda: call(poll, *args))
        total += sum(fc.n.values()) - before
    res = {"passes": passes, "warm": WARM, "per_pass": total / passes,
           "functions": {k: round(v / passes, 1) for k, v in fc.n.most_common(40)}}
    out = pathlib.Path(os.environ["CPUCUT_OUT"])
    have = json.loads(out.read_text()) if out.exists() else {}
    have[scenario] = res
    out.write_text(json.dumps(have, indent=1))
    print(f"  cpucut {scenario}: {res['per_pass']:.0f} instructions a pass of {poll}", flush=True)
    return res
