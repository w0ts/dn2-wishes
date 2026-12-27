"""guard_scene_checks.py -- the cases, loads and verdicts of the SHARC runner's guard steps lockout, scenes and lateguard (2026-12-19)

Apart from sharc_waverider_m5.py on purpose: every SHARC part and the coupled steps import that file, so a change of one scene there
would void all their passes. Only the three steps read this one.

On the 2.0 line our voices are cheaper and the upstream cases left no voice out, so they proved nothing: each gets EXTRA cycles more
before our voices, and each fails when nothing was left out. Measured with 90,000 (claude/tabroom, 2026-12-19):
- lockout: TRX-SD tracks run 20 to 23 of the 24 blocks after their change, TRX-CY tracks 13 to 17. The control (a left-out slot's
  expectation never eased) runs the TRX-CY tracks 4 or 5 of 24.
- F40: tracks 10 to 12 are left out on their strike at blocks 25 and 49 and play one block later. The control (2.0 before upstream v1.10,
  a sample note not owed) loses all three.
- F51: the changed tracks stay silent. The control (v1.10, owed notes kept through a change) sounds on ONESHOT at block 26 and on
  DPRO-DENS at blocks 28 and 29. The load ends at the change: under it the tracks would be silent because they never run.
- lateguard: 27 voice-blocks left out; the control (the band before v1.05) raises LIMIT from 206,745 to 556,836.
2.1 (2026-12-27, the 2.1.0 gate on the sandbox): the three steps run on the preloaded image (MACHINEDRUM and the sample voice are
lamp units; the bare image only had their silent stubs). lateguard at EXTRA leaves 9 voice-blocks out (control 31). lockout needs
more: at LOCKOUT_EXTRA 90,000, 120,000 and 150,000 it left none out; at 180,000 TRX-SD 4 and TRX-CY 5 (one track lost a block); at
220,000 TRX-SD 4 and TRX-CY 22, every track still running 17 to 24 of 24 blocks after the change: 220,000, for the margin.
F40 and F51 (SCENES_EXTRA, CASES[6:10]): at 90,000, 150,000 and 220,000 every re-struck note begins but none is left out
(f40_loaded fails) and the TRX-BD change owes no note (f51 fails); at 300,000 F40 leaves tracks 10-12 out at block 1 and 7-12 at
blocks 25 and 49, every one beginning on time, and every F51 case owes notes that stay silent (14 free blocks): 300,000."""
from __future__ import annotations

import json

EXTRA = 90_000                                 # cycles before our voices, every block: a heavier stock side
LOCKOUT_EXTRA = 220_000                        # lockout's own (2.1, sized on the preloaded image: above)
SCENES_EXTRA = 300_000                         # F40's and F51's own (2.1, sized on the preloaded image: above)
ROOM_BLOCKS = 8                                # F51: blocks after the change with room for one more voice, at least

_AGAIN = "steady count=1 after=TRX-BD samples=8 again=24"
_BECOME = "steady count=8 after=TRX-BD samples=8 again=24 become=1,2,3,4,5,6,7,8"
_LOAD = f"at=26 extra={SCENES_EXTRA} release=26"
CASES = ("steady after=VO-6 count=1 samples=6", "steady after=TRX-CH samples=6 link=1 verify=20000",
         "loops samples=8 after=TRX-CH len=100", "change after=TRX-SD samples=6",
         "steady after=TRX-CH samples=6 load=1 change=10", "steady after=TRX-CH samples=8 load=1 change=10",
         f"{_AGAIN} extra={SCENES_EXTRA}",
         f"{_AGAIN} become=11,12 to=TRX-BD {_LOAD}",           # (audit trial AA, F51)
         f"{_BECOME} to=ONESHOT {_LOAD}", f"{_BECOME} to=DPRO-DENS {_LOAD}")


def lockout(got: dict, left: dict, change: int, blocks: int) -> dict:
    """GOT: {"build", "heavy"} -> {track: the blocks it ran from CHANGE on}; LEFT: {machine: voices left out}"""
    def plays(runs: dict, share: int) -> bool:
        return all(r and r[0] < change + 8 and share * len(r) >= blocks - change for r in runs.values())
    return {"six samples ringing: every changed PERC track runs within 8 blocks, a quarter of the blocks after": plays(got["build"], 4),
            "a heavy machine (TRX-CY): every track runs within 8 blocks and one block in three after (v1.06: never)": plays(got["heavy"], 3),
            "the cases load the guard: it left a voice out in each (else they test nothing)": all(left.values())}


def f51(case: dict) -> bool:
    """(audit trial AA) one note owed at least, and every owed one silent though there was room to play"""
    owed = [v for v in (case.get("changed tracks") or {}).values() if v["owed when changed"]]
    return (case.get("free blocks") or 0) >= ROOM_BLOCKS and bool(owed) and all(v["sounded"] is None for v in owed)


def f40(case: dict) -> bool:
    again = case.get("notes struck again")
    return bool(again) and all(v and "LOST" not in json.dumps(v) for v in again.values())


def f40_loaded(case: dict) -> bool:
    """a note struck again (block 1 has the first ones) was left out on its own block"""
    return any(v for b, v in (case.get("strikes left out") or {}).items() if int(b) > 1)


def selftest() -> None:
    """the verdicts fail on the numbers measured on their controls, and pass on the build's (each of the three steps runs this first;
    not a unit test: the long unit step would read this file too)"""
    light = {t: list(range(12, 35)) for t in (1, 2, 3, 4)}
    left = {"TRX-SD": 22, "TRX-CY": 48}

    def locked(counts: tuple[int, ...], out: dict) -> bool:
        return all(lockout({"build": light, "heavy": {t + 1: list(range(12, 12 + n)) for t, n in enumerate(counts)}}, out, 12, 36).values())

    def changed(sounded: int | None, owed: bool = True, room: int = 14) -> dict:
        return {"changed tracks": {1: {"owed when changed": owed, "sounded": sounded}}, "free blocks": room}
    right = [locked((17, 15, 16, 13), left), f51(changed(None)), f40({"notes struck again": {25: {12: 1}}}),
             f40_loaded({"strikes left out": {1: [], 25: [12]}})]
    wrong = [locked((5, 5, 5, 4), left), locked((24, 24, 24, 24), {"TRX-SD": 0, "TRX-CY": 0}), f51(changed(26)), f51(changed(None, owed=False)),
             f51(changed(None, room=0)), f40({"notes struck again": {25: {12: "LOST"}}}), f40({}), f40_loaded({"strikes left out": {1: [5], 25: []}})]
    if not all(right) or any(wrong):
        raise SystemExit(f"guard_scene_checks: a verdict is wrong on its own measured numbers: {right} {wrong}")


if __name__ == "__main__":
    selftest()
    print("guard_scene_checks: the verdicts tell the builds from their controls")
