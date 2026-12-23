"""emu_cpu_ab.py: the ColdFire's audio-frame work, stock 1.12 against a build, on the same snapshot and state
(read-only measurement; the CPU look of 2026-11-28, worktrees/cpu-look-REPORT.md).

    emu_cpu_ab.py --build X.syx --stock 1.12.syx --snapshot S --state stopped|playing|notes --out OUT.json
                  [--ours-json waverider_code.json] [--stock-symbols stock_symbols.json] [--frames 200]

--build may be the stock .syx itself: then the run is stock 1.12's. The ColdFire runs alone (emu_coupled.Coupled,
dsp=False: the DSP's replies stay as the snapshot left them, for both). Each measured period: the UI's slice, the
sequencer's timer interrupt (when its tempo runs it), the audio interrupt 0x40025e36 to its rte, as Coupled.period
does. Every instruction executed in the two interrupts is counted and put down to a function (the build's layout,
stock 1.12's objdump names); the UI slice's instructions are counted as at the idle spin or not.

States (the DN2's of the report, on the snapshot's project):
  stopped  as the snapshot is
  playing  PLAY tapped (the snapshot's pattern)
  notes    a trig on step 1 of every track 1..16, the pattern 4 steps long, then PLAY: 16 notes every 4 steps

Never installs stocknote's smoother model: instruction counts must be the code's own (the EMAC's value bug changes
values, not the loop's count). Unicorn counts instructions, not cycles: cycles come from the DN2's profile.
"""
from __future__ import annotations

import argparse
import array
import collections
import importlib
import json
import pathlib
import struct
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "tools/dn2tools/src"))
EC = importlib.import_module("emu_coupled")
from dn2tools import symbols as S                 # noqa: E402

IDLE_PC = 0x400CF246
KIT, STRIDE = 0x800052A0, 1163
KB_ON = 0x42432A9C
TRK, KEYBOARD, TRIG1 = 16, 18, 25
K_RECORD, K_PLAY = 19, 20
SEQ_PATTERN, PAT_LENGTH, SEQ_PLAYING = 0x42C5B9A0, 122196, 0x42C5B918


def symbols(ours_json: str | None, stock_syms: str | None) -> S.Symbols:
    stock = {int(k): v for k, v in json.loads(pathlib.Path(stock_syms).read_text()).items()} if stock_syms else \
        {k: v[0] for k, v in S.STOCK_NAMES.items()}
    ours, regions = S.ours_from_code_json(ours_json) if ours_json else ({}, [])
    return S.Symbols.build(stock, ours, regions)


class Counter:
    """per-phase instruction counts by function, from one UC_HOOK_CODE"""

    def __init__(self, c, sym: S.Symbols) -> None:
        from unicorn import UC_HOOK_CODE
        self.c, self.sym = c, sym
        self.phase = None
        self.cache: dict[int, tuple[str, str]] = {}
        self.now: collections.Counter = collections.Counter()
        self.ui_busy = self.ui_idle = 0
        self.h = c.uc.hook_add(UC_HOOK_CODE, self._code)
        flush = getattr(c.uc, "ctl_flush_tb", None)      # blocks translated before the hook would run unhooked
        if flush is not None:
            flush()

    def _code(self, uc, pc, size, _):
        ph = self.phase
        if ph is None:
            return
        if ph == "ui":
            if pc == IDLE_PC:
                self.ui_idle += 1
            else:
                self.ui_busy += 1
            return
        f = self.cache.get(pc)
        if f is None:
            f = self.sym.lookup(pc)
            self.cache[pc] = f
        self.now[(ph, f[0], f[1])] += 1
        if ph == "isr" and self.trace is not None:
            self.trace.append(pc)

    trace = None                                        # (--isr-trace) the interrupt's PCs in order, array('I')

    def close(self) -> None:
        self.c.uc.hook_del(self.h)


USB_MODE, OB_IN_ON = 0x4058F2A8, 0x4030628C       # (2026-12-22, --cue) stock's USB mode word, Overbridge's IN-on word


def hold_cue_host(c) -> None:
    """(--cue) an Overbridge client streaming, as csrc/cue/cue.c's cue_host reads it (the mode word 6, the IN stream on):
    put back before every period so cue_poll keeps the cue (the emulator has no host)"""
    c.poke(USB_MODE, struct.pack(">I", 6))
    c.poke(OB_IN_ON, struct.pack(">I", 1))


def measured_period(c, cnt: Counter, cue: bool = False) -> dict:
    """Coupled.period's steps (dsp=False), each phase counted"""
    if cue:
        hold_cue_host(c)
    cnt.now = collections.Counter()
    cnt.ui_busy = cnt.ui_idle = 0
    cnt.phase = "ui"
    c.ui_units += c.panel.settle(EC.UI_SLICE)
    cnt.phase = "seq"
    c._seq_tick()
    cnt.phase = "isr"
    _, pc = c.call(EC.ISR, until=EC.ISR_RTE)
    cnt.phase = None
    if pc != EC.ISR_RTE:
        raise SystemExit(f"the ISR stopped at {pc:#x}")
    c.blocks += 1
    return {"fn": cnt.now, "ui_busy": cnt.ui_busy, "ui_idle": cnt.ui_idle}


def set_state(c, state: str) -> list[int]:
    """stopped / playing / notes, as seqnote drives the panel; -> the kit's machine types"""
    P = c.panel.panelin

    def key(code):
        return divmod(code - 1, 8)

    def held(code, on, n=3):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *key(code))
        c.periods(n)

    def tap(code):
        held(code, True)
        held(code, False)

    kit = c.long(KIT)
    types = [c.read(kit + 52 + STRIDE * k + 0xDE, 1)[0] for k in range(16)]
    if state == "notes":
        pat = c.long(SEQ_PATTERN)
        c.poke(pat + PAT_LENGTH, struct.pack(">H", 4))
        if c.read(KB_ON, 1)[0]:
            tap(KEYBOARD)
        for t in range(16):
            held(TRK, True)
            tap(TRIG1 + t)
            held(TRK, False)
            c.periods(4)
            tap(K_RECORD)
            tap(TRIG1)
            tap(K_RECORD)
    if state in ("playing", "notes"):
        tap(K_PLAY)
        c.periods(30)
    return types


def summarise(per: list[dict]) -> dict:
    n = len(per)
    tot: collections.Counter = collections.Counter()
    for p in per:
        tot.update(p["fn"])
    phase = collections.Counter()
    origin = collections.Counter()
    fns = collections.Counter()
    for (ph, name, org), v in tot.items():
        phase[ph] += v
        origin[(ph, org)] += v
        fns[f"{ph}:{name}|{org}"] += v
    frames = [sum(v for k, v in p["fn"].items()) for p in per]
    isr = [sum(v for k, v in p["fn"].items() if k[0] == "isr") for p in per]
    return {
        "frames": n,
        "per_frame_mean": {ph: v / n for ph, v in phase.items()},
        "per_frame_origin": {f"{ph}:{o}": v / n for (ph, o), v in origin.items()},
        "isr_min": min(isr), "isr_max": max(isr), "irq_mean": sum(frames) / n,
        "ui_busy_mean": sum(p["ui_busy"] for p in per) / n, "ui_idle_mean": sum(p["ui_idle"] for p in per) / n,
        "functions": {k: v / n for k, v in fns.most_common(80)},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", required=True)
    ap.add_argument("--stock", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--state", choices=("stopped", "playing", "notes"), default="stopped")
    ap.add_argument("--frames", type=int, default=200)
    ap.add_argument("--warmup", type=int, default=120)
    ap.add_argument("--ours-json", default=None)
    ap.add_argument("--stock-symbols", default=None)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cue", default=None, help="(2026-12-22, multi-track cue) a cue mask (hex) set BRIGHT after the state, "
                    "an Overbridge client held streaming (mode 6) so it stays: the build's cue_setm from --ours-json's layout")
    ap.add_argument("--isr-trace", default=None,
                    help="(2026-12-17, cache-set study) write every PC the audio interrupt ran, in order, as big-endian u32")
    a = ap.parse_args()
    t0 = time.perf_counter()
    c = EC.Coupled(a.build, a.snapshot, a.stock, verbose=True, dsp=False)
    c.periods(a.warmup)
    types = set_state(c, a.state)
    cue_mask = int(a.cue, 16) if a.cue is not None else None
    if cue_mask is not None:
        lay = json.loads(pathlib.Path(a.ours_json).read_text())["layout"]
        for _ in range(40):
            hold_cue_host(c)
            c.periods(1)
        c.call(lay["cue_setm"], 2, cue_mask)
        for _ in range(60):                      # the switch's fade, cue_poll's passes
            hold_cue_host(c)
            c.periods(1)
        got = struct.unpack(">H", c.read(lay["cue_state"], 2))[0]
        if got != cue_mask:
            raise SystemExit(f"the cue did not hold: cue_state {got:#x}, wanted {cue_mask:#x}")
    playing = c.read(SEQ_PLAYING, 1)[0]
    sym = symbols(a.ours_json, a.stock_symbols)
    cnt = Counter(c, sym)
    if a.isr_trace:
        cnt.trace = array.array("I")
    per = [measured_period(c, cnt, cue_mask is not None) for _ in range(a.frames)]
    cnt.close()
    if a.isr_trace:
        if sys.byteorder == "little":
            cnt.trace.byteswap()
        pathlib.Path(a.isr_trace).write_bytes(cnt.trace.tobytes())
    res = summarise(per)
    if cue_mask is not None:
        res["cue_state_after"] = struct.unpack(">H", c.read(lay["cue_state"], 2))[0]
    res.update({"build": a.build, "state": a.state, "cue": a.cue, "machine_types": types, "seq_playing_byte": playing,
                "faults": len(c.faults()), "fault_list": [repr(f)[:300] for f in c.faults()[:8]],"wall_s": round(time.perf_counter() - t0, 1)})
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("state", "frames", "per_frame_mean", "per_frame_origin", "isr_min", "isr_max",
                                          "ui_busy_mean", "seq_playing_byte", "faults", "wall_s")}, indent=1))
    for k, v in list(res["functions"].items())[:25]:
        print(f"  {k:50s} {v:9.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
