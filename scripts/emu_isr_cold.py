"""emu_isr_cold.py: no program counter of the audio interrupt or of the sequencer tick lies in the C link's cold half
(2026-12-27, cfcold layer A: pages.C_COLD_LOAD, cpage.COLD), in the coupled emulator (emu_cpu_ab's run), for 16 tracks
of held notes, stopped and playing; (2.2.0) nor in the ColdFire module pool after it. The cold half is the UI task's code: the interrupt keeps its code resident and
pinned (cpage.HOT), so an object whose routine the interrupt runs must not be in cpage.COLD. The UI slice may run
there; it is counted, as the evidence that the hook saw the cold half at all.

    emu_isr_cold.py --build X.syx --stock 1.12.syx --snapshot ui1200M.snap [--frames 40]

Prints one line per state and `isrcold: PASS` or `isrcold: FAIL ...` (exit 1, the first PCs and their routines).
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SPEC = HERE.parent / "src/dnfw/mods/waverider_code.json"
STATES = ("notes", "stopped", "playing")


def cold_range(spec: dict) -> tuple[int, int]:
    """-> [start, end) of the cold half in the committed layout (its whole room: code, constants, data, BSS), and (2.2.0,
    POOL22) the ColdFire module pool right after it: our lamps' modules (placed by dnfw.mods.platform.emu_runtime, as
    the lamp loader leaves them) are UI code too, never run by the interrupt or the sequencer (cf-pool.md 2)"""
    sys.path.insert(0, str(HERE.parent / "src"))
    from dnfw.waverider import pages
    lay = spec["layout"]
    if lay.get("c_cold_load") != pages.C_COLD_LOAD:
        raise SystemExit(f"isrcold: FAIL the layout has no cold half at {pages.C_COLD_LOAD:#x}")
    if pages.CF_POOL != pages.C_COLD_LOAD + pages.C_COLD_ROOM:
        raise SystemExit(f"isrcold: FAIL the module pool {pages.CF_POOL:#x} is not right after the cold half")
    return pages.C_COLD_LOAD, pages.CF_POOL + pages.CF_POOL_BYTES


def run_state(a, state: str, lo: int, hi: int, names) -> dict:
    sys.path.insert(0, str(HERE))
    import emu_cpu_ab as AB
    from unicorn import UC_HOOK_CODE
    c = AB.EC.Coupled(a.build, a.snapshot, a.stock, verbose=False, dsp=False)
    c.periods(a.warmup)
    AB.set_state(c, state)
    st = {"ph": None}
    hits = {"isr": collections.Counter(), "seq": collections.Counter(), "ui": collections.Counter()}

    def on_code(uc, pc, size, _):
        ph = st["ph"]
        if ph in hits:
            hits[ph][pc] += 1
    h = c.uc.hook_add(UC_HOOK_CODE, on_code, begin=lo, end=hi - 1)
    fl = getattr(c.uc, "ctl_flush_tb", None)
    if fl:
        fl()
    for _ in range(a.frames):
        st["ph"] = "ui"
        c.ui_units += c.panel.settle(AB.EC.UI_SLICE)
        st["ph"] = "seq"
        c._seq_tick()
        st["ph"] = "isr"
        c.call(AB.EC.ISR, until=AB.EC.ISR_RTE)
        st["ph"] = None
        c.blocks += 1
    c.uc.hook_del(h)
    out = {k: sum(v.values()) for k, v in hits.items()}
    out["first"] = [f"{pc:#010x} {names(pc)} ({ph})" for ph in ("isr", "seq") for pc, _n in hits[ph].most_common(6)]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--stock", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--frames", type=int, default=40)
    ap.add_argument("--warmup", type=int, default=120)
    ap.add_argument("--states", default=",".join(STATES))
    a = ap.parse_args()
    spec = json.loads(SPEC.read_text())
    lo, hi = cold_range(spec)
    text = sorted((v, k) for k, v in spec.get("c_text_symbols", {}).items())

    def names(pc: int) -> str:
        best = "?"
        for v, k in text:
            if v > pc:
                break
            best = k
        return best
    bad = []
    for state in a.states.split(","):
        r = run_state(a, state, lo, hi, names)
        print(f"  {state}: {a.frames} frames, instructions in the cold half {lo:#x}..{hi:#x}: interrupt {r['isr']}, "
              f"sequencer {r['seq']}, UI {r['ui']}", flush=True)
        if r["isr"] or r["seq"]:
            bad.append(f"{state}: {', '.join(r['first'])}")
    if bad:
        print("isrcold: FAIL the audio interrupt or the sequencer ran cold code: " + "; ".join(bad))
        return 1
    print("isrcold: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
