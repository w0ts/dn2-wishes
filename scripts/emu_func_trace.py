"""Which stock code makes a FUNC + turn's jump (the User, 2026-12-10: "i want our pages to work as stock!"): a probe on
stock 1.12's own ui1200M in the ColdFire emulator. FUNC is held and a knob turned on a page (emu_func_turn.py's pages);
every call of the jump methods near 0x400bbd20 (the "notable value" family: to an end, to the default, to 0x4000, to
the middle, by 12, to 0 / 100 / 127, by 6) and of the knob step 0x4011364e is logged with its stack arguments and its
caller (the return address), and with the stack's next return addresses.

    python scripts/emu_func_trace.py --snapshot ui1200M.snap --json OUT [--page AMP1 --knob A]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_func_turn as FT  # noqa: E402
import emu_updown_pages as U  # noqa: E402

JUMPS = {0x400BBD20: "end", 0x400BBD32: "default", 0x400BBD38: "half0x4000", 0x400BBD52: "zero",
         0x400BBDDC: "mid", 0x400BBE1E: "mid2", 0x400BBE5E: "pm12", 0x400BBE88: "0/100/127", 0x400BBEBA: "pm6"}
STEP = 0x4011364E


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", required=True)
    p.add_argument("--build", default=None)
    p.add_argument("--targets", default="AMP1.A,AMP1.G,AMP1.H,FLTR1.E,LFO1.A,LFO1.H,FLTR1.B")
    a = p.parse_args()
    r = U.Rig(a)
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as UK
    log: list = []
    on = {"v": 0}

    def hook(uc, ad, sz, us):
        if not on["v"]:
            return
        sp = uc.reg_read(UK.UC_M68K_REG_A7)
        w = struct.unpack(">8I", bytes(uc.mem_read(sp, 32)))
        a6 = uc.reg_read(UK.UC_M68K_REG_A6)
        log.append({"fn": JUMPS.get(ad, "step"), "at": hex(ad), "ret": hex(w[0]),
                    "args": [hex(x) for x in w[1:8]], "a6": hex(a6)})
    for ad in list(JUMPS) + [STEP]:
        r.m.uc.hook_add(UC_HOOK_CODE, hook, begin=ad, end=ad)
    r.m.flush()
    out = {}
    for t in a.targets.split(","):
        page, kk = t.split(".")
        FT.go(r, FT.PAGES[page])
        k = "ABCDEFGH".index(kk)
        r.down(FT.FUNC, 8)
        log.clear()
        on["v"] = 1
        for _ in range(12):
            r.m.pc = r.p.panelin.encoder(r.m.m, r.p.profile, k, -3)
            r.p.run_ticks(FT.GAP_TICKS)
        on["v"] = 0
        r.up(FT.FUNC, 8)
        r.p.run_ticks(60)
        jumps = [x for x in log if x["fn"] != "step"]
        steps = [x for x in log if x["fn"] == "step"]
        out[t] = {"jumps": jumps, "steps": steps[:6]}
        print(t, "JUMPS", json.dumps(jumps)[:900], flush=True)
        print(t, "STEPS", json.dumps(steps[:3])[:600], flush=True)
    pathlib.Path(a.json).write_text(json.dumps(out, indent=1))
    print("FUNC TRACE DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
