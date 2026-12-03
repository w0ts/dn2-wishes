"""Multitone stage 2b, P8 on a running guest (docs/design/multitone/multiboot.md 1.6, "Stage 2b"): the stock 1.12 UI
snapshot (ui1200M) with the TEST kernel's patches applied as on a guest boot (the kernel loaded at 0x47F00000, its
own mt_patch_live(0x0112) run in the emulator: R1 and the refused update RPC), then every SPI NOR program/erase
command logged (DSPI0 PUSHR, PCS1, as emu_multitone_p1.py) while
  rpc   the update RPC arrives as Transfer sends it (scripts/emu_safemode_rpc.py: Ping, SoftwareVersion,
        OsUpgradeStart, 4 x OsUpgradeWrite, OsUpgradeEnd(0)): OsUpgradeStart must be refused, nothing written;
        --control: the same on stock (accepted: the RPC's control)
  fuzz  random front-panel keys, holds and encoder turns (SEEDS x --steps): nothing written.
Every mode first runs the NOR logger's self-test (stock's erase routine called once in a throw-away machine must be
logged) and answers the chip's JEDEC ID as a real chip would (emu_multitone_p3.play_jedec): without both, "nothing
written" would prove nothing. Emulator only. Nothing is flashed.

    (in the dn2mk2-bench container) python scripts/emu_multitone_p8.py rpc|fuzz [--control] [--seeds 1,2]
        [--steps N] [--png-dir DIR] --json OUT
"""

from __future__ import annotations

import argparse
import json
import pathlib
import random
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_multitone_p1 as P1
import emu_multitone_p3 as P3
import emu_safemode_rpc as R
from emulib import machine as EM
from unicorn import UcError

NOR_LOG: list = []
# the panel model's keys (emulib/panel.py; PLAY is channel 2 bit 3, docs/design/multitone/multiboot.md U13); (channel, bit)
# pairs outside its table make the model hand back no PC and the machine stops
KEYS = [(0, 5), (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (2, 3)] + [(5, b) for b in range(8)]
STATE: dict = {}


def nor_logger(uc) -> None:
    from unicorn import UC_HOOK_MEM_WRITE

    def on(u, acc, a, size, value, d):
        if (value >> 16) & 0xFFFF == 0x8402 and (value & 0xFF) in P1.NOR_WRITES:
            NOR_LOG.append((hex(u.reg_read(P3.UC_M68K_REG_PC)), hex(value)))
    uc.hook_add(UC_HOOK_MEM_WRITE, on, begin=P1.NOR_PUSHR, end=P1.NOR_PUSHR + 3)


def live_call(m, fn: int, *args) -> int:
    """Machine.call with every register of the snapshot's context kept (call() leaves SP, A6 and D0 as it used
    them, and the snapshot resumes from those registers)"""
    from unicorn import m68k_const as K
    regs = [getattr(K, f"UC_M68K_REG_{r}") for r in
            [f"D{i}" for i in range(8)] + [f"A{i}" for i in range(8)] + ["SR"]]
    saved = [m.uc.reg_read(r) for r in regs]
    rc = m.call(fn, *args)
    for r, v in zip(regs, saved):
        m.uc.reg_write(r, v)
    return rc


def guest_machine(control: bool):
    """-> a Machine factory: the snapshot, the NOR logger, and (unless control) the kernel's live patches"""
    real = EM.Machine
    kernel = None if control else P3.build_kernel()

    def make(*a, **k):
        m = real(*a, **k)
        nor_logger(m.uc)
        P3.play_jedec(m.uc, 0x0112, STATE.setdefault("jedec_reads", []))
        if kernel is not None:
            m.write(P3.MT_LOAD, kernel.image)
            m.flush()
            STATE["patch_live"] = live_call(m, kernel["mt_patch_live"], 0x0112)
            m.flush()
            STATE["read_site"] = m.read(P3.VERS[0x0112][0], 8).hex()
            STATE["upgrade_site"] = m.read(P3.VERS[0x0112][1], 6).hex()
            STATE["kernel_bytes"] = len(kernel.image)
        return m
    return make


ERASE_SECTOR = 0x40136122          # stock 1.12's NOR erase (addr): the ID check 0x40135a7c, then 0x20/0xD8
SELFTEST_AT = 0x00FF0000           # an address in the emulator's flash model (nothing physical is written)


def logger_selftest() -> dict:
    """The NOR logger's positive control on the snapshot machine P8 uses: stock's own erase routine, called once in
    a machine of its own (thrown away), must show up as an erase command. Without it, "no NOR write" proves nothing."""
    m = EM.Machine(EM.SNAP)
    nor_logger(m.uc)
    ids: list = []
    P3.play_jedec(m.uc, 0x0112, ids)
    before = len(NOR_LOG)
    try:
        rc = m.call(ERASE_SECTOR, SELFTEST_AT)
        err = None
    except (UcError, RuntimeError) as e:                    # an emulator stop (or a dead step): recorded
        rc, err = None, str(e)[:200]
    got = NOR_LOG[before:]
    del NOR_LOG[before:]
    return {"rc": rc, "error": err, "jedec_reads": len(ids), "commands": got[:8], "pass": len(got) > 0}


def rpc(control: bool, out: pathlib.Path) -> dict:
    R.Machine = guest_machine(control)
    sys.argv = ["emu_safemode_rpc.py", "--chunks", "4", "--sender-returns", "--end-cancel", "--json", str(out)]
    rc = R.main()
    got = json.loads(out.read_text())
    start = [s for s in got["steps"] if s["request"] == "OsUpgradeStart"]
    return {"rc": rc, "start_replies": start[0]["replies"] if start else None,
            "upgrade_question": got.get("upgrade_question"), "statuses": got.get("statuses")}


def fuzz(seeds, steps: int, png_root: pathlib.Path) -> dict:
    from emulib.panel import Panel
    make = guest_machine(False)
    res = {}
    for seed in seeds:
        m = make(EM.SNAP)
        p = Panel(m, png_dir=str(png_root / f"mt-p8-fuzz{seed}"))
        rng = random.Random(seed)
        done, err, dead = 0, None, 0
        p.settle(2_000_000)                       # (the first key only lands once the snapshot has run)
        try:
            for _ in range(steps):
                pc0, ran0 = m.pc, p.ran
                kind = rng.random()
                key = rng.choice(KEYS)
                if kind < 0.6:
                    p.tap(key, after=4_000_000)
                elif kind < 0.8:
                    p.hold(key, 3_000_000)
                    p.tap(rng.choice(KEYS), after=2_000_000)
                    p.let_go(key, 3_000_000)
                else:
                    p.push_and_turn(rng.randrange(8), rng.choice((-3, -1, 1, 3)), times=2, dwell=2_000_000)
                if p.ran == ran0:                 # nothing ran: the run is not a fuzz any more, stop it as an error
                    m.pc, dead = pc0, dead + 1
                    raise RuntimeError(f"step {done}: no instruction ran")
                done += 1
        except (UcError, RuntimeError) as e:                    # an emulator stop (or a dead step): recorded
            err = str(e)[:300]
        res[seed] = {"steps": done, "error": err, "nor_writes_so_far": len(NOR_LOG), "instructions": p.ran, "dead_keys": dead,
                     "frames": p.frames(), "png": p.screen(f"end{seed}")}
        print(f"seed {seed}: {done} steps, {p.ran:,} instructions, {p.frames()} frames, error {err}, "
              f"NOR writes {len(NOR_LOG)}", flush=True)
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("rpc", "fuzz"))
    ap.add_argument("--control", action="store_true")
    ap.add_argument("--seeds", default="1,2")
    ap.add_argument("--steps", type=int, default=40)
    ap.add_argument("--png-dir", type=pathlib.Path, default=HERE.parent / "out", help="the fuzz end screens go here")
    ap.add_argument("--json", type=pathlib.Path, required=True)
    a = ap.parse_args()
    STATE["logger_selftest"] = logger_selftest()
    print(f"NOR logger self-test: {STATE['logger_selftest']}", flush=True)
    if a.mode == "rpc":
        res = rpc(a.control, a.json.with_suffix(".rpc.json"))
    else:
        res = fuzz([int(s) for s in a.seeds.split(",")], a.steps, a.png_dir)
    out = {"mode": a.mode, "control": a.control, "state": STATE, "nor_writes": len(NOR_LOG), "nor": NOR_LOG[:40],
           "result": res}
    print(json.dumps(out, indent=1, default=str))
    a.json.write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
