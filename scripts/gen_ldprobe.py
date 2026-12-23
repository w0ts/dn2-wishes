"""Write and assemble the 2.0 load probe's SHARC code (dnfw.waverider.ldprobe, docs/design/dsp-load/on-demand.md).

    python scripts/gen_ldprobe.py            # in the bench container (selas), from the repository root

Order (each piece names the ones before it):
  1. ldroutine, ldstub, ldrts: the one-line pieces (position independent)
  2. ldmain at ldprobe.X_SW (two passes: its jump targets from selas's own offsets); it names the payload's DDR address
  3. ldboot at ldprobe.LDB_SW (two passes): it holds main's length and the payload's and main's sums
  4. mbx.asm (its exit now jumps to ldboot) through scripts/gen_mbx.py, which also rebuilds sharc_code.json
  5. PERC (perc.asm embeds the shipped tables' checksum, which the payload changes): scripts/gen_perc_asm.py, then
     perc / perc2a / perc2b assembled, then sharc_code.json again
"""
from __future__ import annotations

import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))

import gen_waverider_sharc as G                                  # noqa: E402
import sharc_waverider_m3 as m3                                  # noqa: E402
from dnfw.waverider import dsp, ldprobe as L, mbx                # noqa: E402

SHARC = ROOT / "csrc" / "waverider" / "sharc"


def _write(name: str, text: str) -> pathlib.Path:
    path = SHARC / f"{name}.asm"
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def two_pass(name: str, prog, title: str, entry_sw: int, work: pathlib.Path) -> bytes:
    first = work / f"{name}.asm"
    first.write_text(L.asm_text(prog, title, entry_sw), encoding="utf-8", newline="\n")
    _be, off1 = m3._selas(first, work)
    src = _write(name, L.asm_text(prog, title, entry_sw, off1))
    be2, off2 = m3._selas(src, work)
    if off2 != off1:
        raise SystemExit(f"{name}: the jump targets moved its instructions (offsets differ between the passes)")
    bad = L.check_branches(prog, off2, len(be2))
    if bad:
        raise SystemExit(f"{name}: " + "; ".join(bad))
    G.assemble(name, entry_sw, work)
    print(f"{name}.asm: {len(be2)} bytes at sw {entry_sw:#x}")
    return be2


def main() -> int:
    if not L.ENABLED:
        raise SystemExit("dnfw.waverider.ldprobe.ENABLED is off")
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        for name, text in (("ldroutine", L.routine_text()), ("ldstub", L.stub_text()), ("ldrts", L.rts_text())):
            _write(name, text)
            G.assemble(name, L.l2_sw(L.L2_DEST), work)
            print(f"{name}.asm: {len(L._obj(name))} bytes")
        two_pass("ldmain", L.main_program(), "ldmain.asm -- the load probe's main (shipped, runs at X_DM)", L.X_SW, work)
        main_img = L.main_image()
        print(f"payload: {len(L.payload())} B at DDR {L.pay_ddr():#x}; main {len(main_img)} B -> L1 {L.X_DM:#x}..{L.X_DM + len(main_img):#x}")
        two_pass("ldboot", L.boot_program(mbx.RETURN_SW), "ldboot.asm -- the load probe's gate (boot stream, L2)",
                 L.LDB_SW, work)
    import gen_mbx                                                # noqa: PLC0415
    gen_mbx.main()                                                # mbx -> ldboot; sharc_code.json
    import gen_perc_asm                                           # noqa: PLC0415
    gen_perc_asm.main([])
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        G.assemble("perc", dsp.PERC_SW, work)
        for n, (_a, _s, sw) in dsp.PERC_SPANS.items():
            G.assemble(n, sw, work)
    return G.main([])


if __name__ == "__main__":
    raise SystemExit(main())
