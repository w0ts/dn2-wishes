"""A sound naming a machine type this build has no genie for (2.0, docs/design/dsp-load/plugins.md section 7; the User's
(A), 2026-12-12: every genie keeps its Multitone registry number): stock's own LOAD, then stock's own SAVE, under the
ColdFire emulator with the build installed over its own UI snapshot (emu_erase.py's harness, as emu_wishes.py).

    DT2_SECTIONS=../sec112 DNFW_EMU_FLAGS='{"weakptr": false}' python -u scripts/emu_genie_type.py \\
        --build SECTIONS_DIR --snapshot <ui800M snapshot of this build> [--json OUT] [--measure]

The stored sound is a Wishes ANALOG 2 sound as a Wishes build saves it (test/data/typeguard/sounds.json), its machine
byte (stored 244) set to each type below; a control round trip of it as ANALOG 2 (51) gives what stock writes for it.

  1. LOAD into track 2's live sound: the live type (sound + 0xDE) is the stored one, for every type up to the registry's
     last (62) this build has no machine for: DPAT's free ones (21, 30), Overtone's (31, 49), RIFT's (35), Wishes'
     retired one (50) and free ones (58, 62);
  2. SAVE of it: every stored byte equal to the control's, the machine byte the type itself (never rewritten);
  3. past the registry (63, 100, 125: no firmware hands such a type out) stock's rule, recorded: FM TONE (0);
  4. no fault;
  5. (--png-dir) MACHINE SEL opened on track 1 set to RIFT's 35 (scripts/emu_waverider_menu.py, as the gate's msel step
     opens it): a "?" after the lamps with the track's dot (csrc/msel/mlamp.c unknown), where on track 1 set to FM DRUM
     (1) that place is dark; NO closes it and the track is still on 35; opened again after a list on ANALOG 2 and left
     up past LIVE SELECT's rest, the track stays on 35 (the DN2's M9 round: FM TONE was previewed) with the '?'.
The DSP side (such a type plays the MIDI machine's slot, silent) and the "?" name are the build's tables, checked by
test/test_genie_type.py.

--measure: print what LOAD and SAVE do with each type, check nothing (the build before the fix).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

LOAD, SAVE = 0x400DD34E, 0x400DD80A
KIT, STRIDE, STORED = 0x4210D08C, 1163, 359
TYPE_LIVE, TYPE_STORED = 0xDE, 244
SCRATCH = 0x46A30000
UNKNOWN = (21, 30, 31, 35, 49, 50, 58, 62)
PAST = (63, 100, 125)
CONTROL = 51                                       # ANALOG 2: a type this build runs

failures: list[str] = []
passed: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    (passed if ok else failures).append(name)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--measure", action="store_true")
    p.add_argument("--layout", default=str(HERE.parent / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--png-dir", default=None, help="also open MACHINE SEL on such a track (5.)")
    p.add_argument("--venv", default=sys.executable)
    a = p.parse_args()
    from emu_erase import Disk, faults, guest_call, harness
    from unicorn import UC_PROT_ALL, UcError
    machine, _state = harness(a, Disk())
    uc = machine.uc
    for page in range(SCRATCH & ~0xFFFFF, SCRATCH + 0x10000, 0x100000):
        try:
            uc.mem_map(page, 0x100000, UC_PROT_ALL)
        except UcError:
            pass
    sounds = json.loads((HERE.parent / "test/data/typeguard/sounds.json").read_text())["sounds"]
    a2 = bytes.fromhex(sounds[str(CONTROL)])
    assert len(a2) == STORED and a2[TYPE_STORED] == CONTROL, (len(a2), a2[TYPE_STORED])
    live = KIT + 52 + STRIDE * 1
    st_in, st_out = SCRATCH, SCRATCH + 0x200

    def mem(va: int, n: int) -> bytes:
        return bytes(uc.mem_read(va, n))

    def round_trip(ty: int) -> tuple[int, bytes]:
        uc.mem_write(st_in, a2[:TYPE_STORED] + bytes([ty]) + a2[TYPE_STORED + 1:])
        uc.mem_write(st_out, bytes(STORED))
        guest_call(machine, LOAD, live, st_in)
        got = mem(live + TYPE_LIVE, 1)[0]
        guest_call(machine, SAVE, st_out, live, 0)
        return got, mem(st_out, STORED)

    _, ctrl = round_trip(CONTROL)
    report: dict = {"types": {}}
    print(f"control: ANALOG 2 ({CONTROL}) loaded and saved; its stored type {ctrl[TYPE_STORED]}")
    for ty in (*UNKNOWN, *PAST):
        got, out = round_trip(ty)
        want = ty if ty in UNKNOWN else 0
        diff = [k for k in range(STORED) if out[k] != (want if k == TYPE_STORED else ctrl[k])]
        report["types"][ty] = {"live": got, "saved": out[TYPE_STORED], "other_bytes_differ": diff[:12]}
        if a.measure:
            print(f"  type {ty:3d}: LOAD -> live {got:3d}; SAVE -> stored {out[TYPE_STORED]:3d}; "
                  f"other bytes differing from the control's: {[k for k in diff if k != TYPE_STORED][:12]}")
        elif ty in UNKNOWN:
            check(f"type {ty}: LOAD keeps it (live {got}), SAVE writes it back, every other byte the control's",
                  got == ty and not diff, f"live {got}, saved {out[TYPE_STORED]}, differs at {diff[:12]}")
        else:
            check(f"type {ty} (past the registry): stock's rule, FM TONE (live {got}, saved {out[TYPE_STORED]})",
                  got == 0 and not diff, f"differs at {diff[:12]}")
    fl = faults(machine)
    check("no fault", not fl, str(fl[:3]))
    print(f"(information) the control's own round trip changes stored bytes {[k for k in range(STORED) if ctrl[k] != a2[k]][:16]}"
          " of the file as given (what stock 1.12 rewrites in any sound: the same for every type above)")
    if a.png_dir and not a.measure:
        msel_question(a, report)
    if a.json:
        report.update(ok=not failures and not a.measure, checks=len(passed) + len(failures), failures=failures)
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1))
    print(("FAIL: " + "; ".join(failures[:5])) if failures else
          ("MEASURED" if a.measure else "PASS: a type without a genie is kept by LOAD and SAVE"))
    return 1 if failures else 0


def msel_question(a: argparse.Namespace, report: dict, ty: int = 35) -> None:
    """5.: MACHINE SEL on a track of type TY (35; emu_widetype.py: 50), and the same on FM DRUM (1) for the dark control"""
    import subprocess

    import numpy as np
    from PIL import Image

    from dnfw.waverider import msel as MS
    ty_va = KIT + 52 + TYPE_LIVE                       # track 1's sound (the gate's msel step pokes the same byte)
    png = pathlib.Path(a.png_dir)
    png.mkdir(parents=True, exist_ok=True)
    js = png / "genie_msel.json"
    steps = ",".join([f"wait:3,poke:{ty_va:#x}:01,wait:4,tap:2,wait:6,func-src,wait:20,png:c0,no,wait:20",
                      f"poke:{ty_va:#x}:{ty:02x},wait:4,func-src,wait:20,png:q0,no,wait:20,mem:{ty_va:#x}:1",
                      # the DN2's M9 round: MACHINE SEL opened on ANALOG 2 and closed, the type changed under the
                      # page, MACHINE SEL again and left up past LIVE SELECT's rest: stock's cursor on row 0 is no pick
                      f"poke:{ty_va:#x}:33,wait:4,func-src,wait:20,no,wait:20,poke:{ty_va:#x}:{ty:02x},wait:300,"
                      f"func-src,wait:80,png:r0,mem:{ty_va:#x}:1,no,wait:20,mem:{ty_va:#x}:1"])
    cmd = [a.venv, "-u", str(HERE / "emu_waverider_menu.py"), "--build", a.build, "--snapshot", a.snapshot,
           "--steps", steps, "--png-dir", str(png), "--json", str(js)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode != 0 or not js.exists():
        check(f"MACHINE SEL on a track of type {ty}: the menu run", False, (r.stdout + r.stderr)[-600:])
        return
    out = json.loads(js.read_text())
    lamps = MS.machine_lamps()
    k = len(lamps) % MS.LAMP_ROWS
    y = MS.LAMP_TOP + 8 * k
    x0, x1 = MS.LAMP_X

    def lit(name: str, xa: int, ya: int, xb: int, yb: int) -> float:
        im = np.array(Image.open(out["screens"][name]).convert("L")) > 128
        s = im.shape[1] // 128
        return float(im[ya * s:(yb + 1) * s, xa * s:(xb + 1) * s].mean())

    q = (lit("q0", x0 + 1, y, x0 + 4, y + 4), lit("q0", x1 - 2, y + 2, x1 - 2, y + 2))
    c = (lit("c0", x0 + 1, y, x0 + 4, y + 4), lit("c0", x1 - 2, y + 2, x1 - 2, y + 2))
    # (2026-12-12, DN2MK2: six built-in lamps fill the left column's first page) with k 0 the '?' opens the next page, and
    # FM DRUM's screen has DN2's lamp in that row (the cursor's lamp, inverted): the control is then that the row is not
    # the '?' screen's, pixel for pixel
    def row(name: str):
        im = np.array(Image.open(out["screens"][name]).convert("L")) > 128
        s = im.shape[1] // 128
        return im[y * s:(y + 8) * s, x0 * s:(x1 + 1) * s]
    c_ok = c == (0.0, 0.0) if k else bool((row("c0") != row("q0")).any())
    reads = [v for kk, v in out["memory"].items() if kk.startswith("0x")]
    after = reads[0] if reads else None
    r = (lit("r0", x0 + 1, y, x0 + 4, y + 4), lit("r0", x1 - 2, y + 2, x1 - 2, y + 2))
    report["msel"] = {"row": k, "y": y, "question": q, "control": c, "type_after": after}
    check(f"MACHINE SEL on type {ty}: a '?' after the lamps (row {k}, y {y}) with the track's dot",
          q[0] > 0 and q[1] > 0, str(q))
    check("... and on FM DRUM (1) that place is dark" if k else "... and on FM DRUM (1) that row is DN2's, not the '?'",
          c_ok, str(c))
    check(f"NO closed it and the track is still on {ty}", after == f"{ty:02x}", str(after))
    report["msel"].update(reopened=r, reads=reads)
    check(f"opened again after ANALOG 2's list, left up 80 passes: still on {ty} (stock's cursor on row 0 previews "
          "nothing), the '?' with the dot", reads[1:3] == [f"{ty:02x}"] * 2 and r[0] > 0 and r[1] > 0, f"{reads} {r}")


if __name__ == "__main__":
    raise SystemExit(main())
