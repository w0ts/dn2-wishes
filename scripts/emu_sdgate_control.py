"""nobs2 B0's required control: the old route without the reset must fail its guest's pin check under the honest
models, as the DN2 did on 2026-11-27 (docs/research/storage/drive-wipe-2026-11-27.md: `0x4243989C` = 1, `MT_READY`
0). Emulator only, in the dn2mk2-bench container (DNFW_DDR_ALIAS=1):

    python scripts/emu_sdgate_control.py OLD_TREE OLD_STAGE1.syx GUEST.syx --card OUT.img --json OUT
        [--models honest|digikit] [--limit N]

OLD_TREE holds `src/` and `scripts/` of the last commit with nobs.c built (e11c7ccc^ = 0f48e0bc: `git archive
0f48e0bc src scripts csrc/multitone`); OLD_STAGE1 is its stage 1 (`dnfw mods apply STOCK --mod multitone` in that
tree). The old tree's own harness (scripts/emu_multitone_nobs.py there, its `make_card` and `boot("nobs")`) stages
GUEST in slot 1 with MT1_ROOT_NOBS set and runs stage 1 from its entry, the jump into GUEST, and LIMIT of GUEST's
instructions, on one machine. This script only puts the models in place first and reads the result:

- `honest` (this tree's scripts/emulib/honest.py): PASS when stage 1 took the route without the reset (the guest
  ran), the host's own pin check passed (its +Drive came up), and the guest's failed: `0x4243989C` = 1 and
  `MT_READY` (`0x4461C68C`) = 0, the guest's sensed pin not GPIO (C3 left on IRQ3 by the host's init).
- `digikit` (digikit's own SdGate and Esdhc: the models before B0): the A/B. PASS when the same run shows the guest's
  pin check passing (`0x4243989C` = 0, `MT_READY` 1): the old models hid the failure.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import pathlib
import struct
import sys
import types

HERE = pathlib.Path(__file__).resolve().parent
DIGIKIT = "/mnt/d/01_Code/Z_Personal/digikit-up"
PIN_RESULT, MT_READY = 0x4243989C, 0x4461C68C


def honest_models():
    """this tree's emulib/honest.py, loaded as its own package so the old tree's `emulib` stays the old one"""
    pkg = types.ModuleType("b0emulib")
    pkg.__path__ = [str(HERE / "emulib")]
    sys.modules["b0emulib"] = pkg
    from b0emulib import honest
    return honest


def load(path: pathlib.Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def u32(uc, addr: int) -> int:
    return struct.unpack(">I", bytes(uc.mem_read(addr, 4)))[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("old_tree", type=pathlib.Path)
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("--card", type=pathlib.Path, required=True)
    ap.add_argument("--json", type=pathlib.Path, required=True)
    ap.add_argument("--models", choices=("honest", "digikit"), default="honest")
    ap.add_argument("--limit", type=int, default=150_000_000)
    a = ap.parse_args()
    sys.path.insert(0, DIGIKIT)
    honest = None
    if a.models == "honest":
        honest = honest_models()
        if not honest.install():
            raise SystemExit("the honest models did not install (DNFW_EMU_HONEST=0 in the environment?)")
    else:
        os.environ["DNFW_EMU_HONEST"] = "0"
    from emu import dspboot
    machines = []
    inner = dspboot.prepare

    def capture(*k, **kw):
        r = inner(*k, **kw)
        machines.append(r[0])
        return r
    dspboot.prepare = capture

    old = load(a.old_tree / "scripts" / "emu_multitone_nobs.py", "emu_multitone_nobs")
    if "mt_nobs" not in old.SYM:
        raise SystemExit(f"{a.old_tree} has no nobs.c (mt_nobs): not the old route's tree")
    out = {"models": a.models, "stage1": str(a.stage1), "guest": str(a.guest),
           "card": old.make_card(a.card, a.guest, 1, 1)}
    n = old.boot("nobs", a.stage1, a.guest, a.card, a.limit)
    m = machines[-1]
    uc = m.uc
    out.update(stop=n["stop"], phase_n=n["phase_n"], stamps=n["stamps"], state=n.get("state"))
    out["guest_pin_check"] = u32(uc, PIN_RESULT)
    out["guest_mt_ready"] = u32(uc, MT_READY)
    if honest is not None:
        out["models_report"] = honest.report(m)
    ran = "guest" in n["phase_n"] and n["stamps"].get("route") == "nobs"
    if a.models == "honest":
        why = out["models_report"].get("sdgate", {}).get("reasons", {})
        c = {"stage 1 took the route without the reset (the guest ran on the host's machine)": ran,
             "the host's own pin check passed (its reads followed: loop)": why.get("loop", 0) >= 20,
             "the guest's pin check failed: 0x4243989C = 1 (as on the DN2, 2026-11-27)":
                 out["guest_pin_check"] == 1,
             "the guest's +Drive stayed down: MT_READY 0": out["guest_mt_ready"] == 0,
             "why: the sensed pin was not a GPIO (C3 left on IRQ3)": any(k.startswith("C3 not a GPIO") for k in why)}
    else:
        c = {"stage 1 took the route without the reset (the guest ran on the host's machine)": ran,
             "digikit's models hide it: the guest's pin check passed (0x4243989C = 0)": out["guest_pin_check"] == 0,
             "and its +Drive came up (MT_READY 1)": out["guest_mt_ready"] == 1}
    out["checks"] = c
    for k, ok in c.items():
        print(f"  {'PASS' if ok else 'FAIL'} {k}", flush=True)
    ok = all(c.values())
    out["pass"] = ok
    print(json.dumps({k: out[k] for k in ("stop", "phase_n", "stamps", "guest_pin_check", "guest_mt_ready")},
                     default=str), flush=True)
    a.json.write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
