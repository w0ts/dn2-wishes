"""(2.0, 2026-12-19) the SHARC+ hardware rules (scripts/gate_hwrules.py) on every genie's code: a lamp's unit is in no build's
section 7, so gate_hwrules.py never sees it.

    python scripts/gate_hwrules_units.py STOCK.syx BUILD.syx SKILL_DIR [NAME,NAME...]

Each unit of this tree (dnfw.waverider.loader all_units), one at a time, at the place it is assembled for (unit_place), in the
build's DSP image. Prints PASS or FAIL a unit; exit 0 when none breaks a rule the stock does not.
"""
from __future__ import annotations

import os
import pathlib
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

PAST = bytes(96)                            # what follows a unit in its room: zeros, NOPs (the window after its last branch)
SHOWN = 12                                  # violations printed a unit


def main(argv: list[str] | None = None) -> int:
    argv = argv or sys.argv[1:]
    import gate_hwrules as H

    from dnfw.image import bootstream as BS
    from dnfw.waverider import loader as LD
    stock_syx, build_syx, skill = (pathlib.Path(x) for x in argv[:3])
    wanted = argv[3].split(",") if len(argv) > 3 else None
    scripts = skill / "skills" / "digitone-2-modding-skill" / "scripts"
    if not (scripts / "hwrules.py").exists():
        print(f"FAIL: no hwrules.py under {skill}")
        return 1
    failed = 0
    with tempfile.TemporaryDirectory() as ws:
        wsp = pathlib.Path(ws)
        (wsp / "repos").mkdir()
        (wsp / "repos" / "dnfw").symlink_to(H.ROOT)
        (wsp / "extracted").mkdir()
        stock7, build7 = H.section7(stock_syx), H.section7(build_syx)
        (wsp / "extracted" / "section_7.bin").write_bytes(stock7)
        os.environ["DN2_WORKSPACE"] = ws
        sys.path.insert(0, str(scripts))
        import dn2frame as D
        import hwrules
        base = D.image_from_sec7(stock7)
        for k, name in enumerate(LD.all_units()):
            if wanted and name not in wanted:
                continue
            rec = LD.unit_record(k)
            code = struct.pack(f"<{rec[3]}I", *rec[LD.UNIT_HDR:LD.UNIT_HDR + rec[3]])
            place = LD.unit_place(k)
            img = D.image_from_sec7(BS.insert_before_final(build7, BS.block(place, code + PAST)))
            lo = LD.ddr_sw(place)
            hi = lo + len(code) // 2
            n = sum(1 for i in img.linear(lo, end=hi, stop_invalid=False) if i.sw < hi)
            bad = hwrules.new_violations(img, base, [(lo, hi)])
            failed += bool(bad) or not n
            print(f"{'FAIL' if bad or not n else 'PASS'} {name}: {n} instructions, {len(bad)} violation(s)", flush=True)
            for r, a, b, t in bad[:SHOWN]:
                print(f"     {r:10s} {a:#08x} {b if isinstance(b, str) else hex(b)}  {t}")
    print(f"FAIL: {failed} unit(s)" if failed else "PASS: no unit breaks a hardware rule")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
