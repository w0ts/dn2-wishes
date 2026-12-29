"""(2.1.1) stock's push guard without its wrap, on the ColdFire emulator (dnfw.waverider.coldfire KNOBWRAP_SHIM; the User,
2026-12-27: keep the 1/3 s after a push, fix the wrap).

Stock 1.12's encoder driver 0x4011ff0c drops a knob's counts while the panel tick 0x466768b0 less the knob's last push time
0x445a1d9c[i] is 39 or less, unsigned (0x4011ff52 drops, 0x4011ff56 takes them). The time is written when the knob's push is
let go (0x4011fef6), if it was turned 9 counts or less while held (a plain push, not stock's push + turn). The tick wraps at
4,096 (34 s on the DN2) and stock takes nothing off the push times then, so a knob never pushed (time 0) was deaf in the 1/3 s
after every wrap, and a pushed one 34 s after its push (measured 2026-12-27, sliceoct's lost first turn). The build's hook at
the wrap (0x4011f9c4) takes the push times back by 4,096 with the tick.

On the build over its UI snapshot (emu_rift_pick.py's world), knob A, each case run twice from the snapshot: on the build, and
as the control with the hook's six bytes put back to stock's (move.l #-4096,%d0). The panel tick runs as stock's key task runs
it; a case only moves it forward (to just before a wrap, as time passing with no push would), and reads every driver call's
tick - time and outcome at the guard itself:
  never     a knob not pushed since power-on (time 0), turned at tick 1..39 after a wrap: the build takes it, stock drops it;
  pushed    knob A pushed and let go by the panel (encoder push code 41), turned at once: both drop it (the guard kept);
  after     the same knob turned once tick - push is past 39: both take it;
  later     the same push 34 s later (the tick past a wrap, back near the push's own tick): the build takes it, stock drops it.
Every check prints PASS or FAIL; exit 0 when every one passes.

Usage (bench): python -u scripts/emu_knob_wrap.py --build BUILD.syx --snapshot SNAP [--json OUT]
"""

from __future__ import annotations

import argparse
import gc
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))


TICK, PUSHED_AT, TURNED_AT, GUARD = 0x466768B0, 0x445A1D9C, 0x445A1DC4, 39   # + 4 x knob; its counts turned since its press
GUARD_AT, DROP_AT, TAKE_AT = 0x4011FF4E, 0x4011FF52, 0x4011FF56   # cmp.l %d0,%d1 (d0 = tick - time, d2 the knob); drop; take
KNOB, PUSH, COUNTS = 0, (5, 0), 3                                   # knob A, its push (code 41), a small turn
STEP, STEPS, PRESS = 200_000, 400, 200_000
NEAR_WRAP, AHEAD = 4090, 3


class Driver:
    """every call of stock's encoder driver past its guard: (knob, tick - time, taken)"""

    def __init__(self, m):
        from unicorn import UC_HOOK_CODE
        from unicorn import m68k_const as K
        self.m, self.calls, self._at = m, [], None

        def on_guard(uc, _ad, _sz, _us):
            self._at = (uc.reg_read(K.UC_M68K_REG_D2), uc.reg_read(K.UC_M68K_REG_D0) & 0xFFFFFFFF)

        def on_out(taken):
            def fn(_uc, _ad, _sz, _us):
                if self._at is not None:
                    self.calls.append((*self._at, taken))
                    self._at = None
            return fn
        for at, fn in ((GUARD_AT, on_guard), (DROP_AT, on_out(False)), (TAKE_AT, on_out(True))):
            m.uc.hook_add(UC_HOOK_CODE, fn, begin=at, end=at)


def s32(v: int) -> int:
    return v - (1 << 32) if v & 0x80000000 else v


class Case:
    def __init__(self, m, panel, drv: Driver):
        self.m, self.panel, self.drv = m, panel, drv

    def tick(self) -> int:
        return self.m.long(TICK)

    def pushed_at(self) -> int:
        return s32(self.m.long(PUSHED_AT + 4 * KNOB))

    def until(self, ok, what: str) -> None:
        for _ in range(STEPS):
            if ok():
                return
            self.panel.settle(STEP)
        raise RuntimeError(f"never {what} (tick {self.tick()})")

    def past_wrap(self, lo: int, hi: int) -> None:
        """the tick put just before a wrap, then run (stock's key task) until it has wrapped and is in LO..HI (moved on to
        just below LO after the wrap: time passing, about a million instructions a tick here)"""
        self.m.write(TICK, struct.pack(">I", NEAR_WRAP))
        self.until(lambda: self.tick() < NEAR_WRAP, "wrapped")
        if self.tick() < lo - AHEAD:
            self.m.write(TICK, struct.pack(">I", lo - AHEAD))
        self.until(lambda: lo <= self.tick() <= hi, f"reached tick {lo}..{hi} after the wrap")

    def turn(self) -> tuple[int, int, bool]:
        """knob A turned COUNTS -> its first driver call: (knob, tick - time, taken)"""
        n = len(self.drv.calls)
        self.m.pc = self.panel.panelin.encoder(self.m.m, self.panel.profile, KNOB, COUNTS)
        self.until(lambda: any(c[0] == KNOB for c in self.drv.calls[n:]), "a driver call for knob A")
        got = next(c for c in self.drv.calls[n:] if c[0] == KNOB)
        self.panel.settle(1_500_000)
        return got


def run_cases(c: Case, hooked: bool) -> dict[str, list[str]]:
    who = "the build" if hooked else "stock (the control)"
    bad: dict[str, list[str]] = {}

    def want(name: str, got: tuple[int, int, bool], taken: bool, why: str) -> None:
        _k, diff, was = got
        b = [] if was == taken else [f"{who}: {'took' if was else 'dropped'} the turn at tick - time {s32(diff)} ({why})"]
        bad[f"{name} ({who})"] = b
        print(f"{'FAIL' if b else 'PASS'} {name} ({who}): tick - time {s32(diff)}, {'taken' if was else 'dropped'}"
              + "".join(f"\n     {x}" for x in b), flush=True)

    # never: time 0, as at power-on; a wrap, then a turn inside the 1/3 s after it
    c.m.write(PUSHED_AT + 4 * KNOB, b"\0" * 4)
    c.past_wrap(1, GUARD - 10)
    at = c.pushed_at()
    print(f"     never: after the wrap knob A's push time is {at} (tick {c.tick()})", flush=True)
    want("never: a knob never pushed, turned in the 1/3 s after a wrap", c.turn(), hooked, "never pushed")
    if hooked and at != -4096:
        bad["never: the push time after the wrap"] = [f"{at}, not -4096"]

    # pushed: a real push by the panel, then a turn at once
    c.m.write(TICK, struct.pack(">I", 100))
    print(f"     pushed: knob A's counts turned since its last press {c.m.long(TURNED_AT + 4 * KNOB)} (stock records a push held through 9 or less)",
          flush=True)
    c.panel.hold(PUSH, PRESS)
    c.panel.let_go(PUSH, PRESS)                       # (stock writes the time at the push's release, 0x4011fef6)
    c.until(lambda: c.pushed_at() >= 100, "a push time written")
    p = c.pushed_at()
    print(f"     pushed: knob A's push time {p} (tick {c.tick()})", flush=True)
    if not 100 <= p <= 200:
        bad[f"pushed ({who}): the push time"] = [f"{p}: the panel's push did not reach stock's writer as asked"]
    got = c.turn()
    if s32(got[1]) > GUARD:
        bad[f"pushed ({who}): the turn's time"] = [f"tick - time {s32(got[1])}: not inside the guard, the case is not asked"]
    want("pushed: turned within 1/3 s of its push", got, False, "the guard kept")

    # after: once tick - time is past the guard
    c.until(lambda: c.tick() - p > GUARD + 5, "past the guard")
    want("after: turned just past the 1/3 s", c.turn(), True, "past the guard")

    # later: the same push, 34 s later
    c.past_wrap(p, p + GUARD - 15)
    want("later: the pushed knob turned 34 s later, at its push's tick", c.turn(), hooked, "a push 34 s ago")
    return bad


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    a = p.parse_args()
    import emu_rift_pick as RP

    from dnfw.waverider import coldfire as C
    bads: dict[str, list[str]] = {}
    for hooked in (True, False):                          # the control: the same build and snapshot, stock's six bytes
        m, panel, _lay, _descs, _kit, _commit = RP.world(a, "knob_wrap")
        site = bytes(m.read(C.KNOBWRAP_SITE, 6))
        if site[:2] != bytes.fromhex("4eb9"):
            bads["the build's hook at the wrap"] = [f"{site.hex()} at {C.KNOBWRAP_SITE:#x}, not a jsr"]
        if not hooked:
            m.write(C.KNOBWRAP_SITE, C.KNOBWRAP_STOCK)
            m.flush()
        print(f"     snapshot: tick {m.long(TICK)}, knob A's push time {s32(m.long(PUSHED_AT))}; the site "
              f"{bytes(m.read(C.KNOBWRAP_SITE, 6)).hex()}", flush=True)
        try:
            bads.update(run_cases(Case(m, panel, Driver(m)), hooked))
        except RuntimeError as e:
            bads[f"the harness ({'build' if hooked else 'control'})"] = [str(e)]
            print(f"FAIL the harness: {e}", flush=True)
        del m, panel
        gc.collect()
    good = not any(bads.values())
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"pass": good, "bad": bads}, indent=1))
    print("PASS" if good else "FAIL")
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
