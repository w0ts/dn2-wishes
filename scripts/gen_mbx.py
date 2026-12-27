"""Write csrc/waverider/sharc/mbx.asm (the debug monitor's DSP peek, dnfw.waverider.mbx), smp.asm's hook to it and entry_mark.asm's, assemble
them with selas and rebuild src/dnfw/waverider/sharc_code.json from the committed objects.

    python scripts/gen_mbx.py            # in the bench container (selas), from the repository root

The pieces point at each other (entry_mark -> wr_mbx; smp -> wr_mbx_pkt -> smp's own two labels), so the generation goes round until
nothing moves: smp.asm (from dnfw.sampler.program, its idle / link choice jumping to wr_mbx_pkt as the committed mbx.json lays it out),
then mbx.asm (its jump targets the assembler's own instruction offsets, two passes; smp's labels from the committed smp.json), then
entry_mark.asm's last JUMP (to wr_mbx, dsp.MBX_SW)."""
from __future__ import annotations

import pathlib
import re
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))

import gen_smp_asm as GS                                         # noqa: E402
import gen_waverider_sharc as G                                  # noqa: E402
import sharc_waverider_m3 as m3                                  # noqa: E402
from dnfw.sampler import dt2lamp, stereo, stretch                                  # noqa: E402
from dnfw.waverider import dsp, mbx                              # noqa: E402

SHARC = ROOT / "csrc" / "waverider" / "sharc"


def one_round(work: pathlib.Path) -> tuple[int, int, int, int]:
    GS.main([])                                                  # smp.asm, pvmix.asm (resolved at their load addresses)
    G.assemble("smp", dsp.SMP_SW, work)
    if not dt2lamp.on():                                         # (2.1: with the engines' lamp, both spans are its unit's)
        if stereo.on():
            G.assemble(stereo.SPAN, stereo.code_sw(), work)
        G.assemble(stretch.SPAN, stretch.code_sw(), work)
    G.assemble("pvmix", dsp.PVMIX_SW, work)
    first = work / "mbx.asm"
    first.write_text(mbx.asm_text(dsp.MBX_SW), encoding="utf-8", newline="\n")
    _be, off1 = m3._selas(first, work)
    (SHARC / "mbx.asm").write_text(mbx.asm_text(dsp.MBX_SW, off1), encoding="utf-8", newline="\n")
    be2, off2 = m3._selas(SHARC / "mbx.asm", work)
    if off2 != off1:
        raise SystemExit("the jump targets moved mbx's instructions: offsets differ between the two passes")
    em = (SHARC / "entry_mark.asm").read_text(encoding="utf-8")
    em2 = re.sub(r"JUMP 0x[0-9a-f]+;(\s*//[^\n]*)?\n\.wr_emark\.\.end:",
                 f"JUMP {dsp.MBX_SW:#x};                    // the debug monitor's DSP peek (mbx.asm), which jumps back to the call\n.wr_emark..end:", em)
    if em2 == em and f"JUMP {dsp.MBX_SW:#x};" not in em:
        raise SystemExit("entry_mark.asm's last JUMP was not found")
    (SHARC / "entry_mark.asm").write_text(em2, encoding="utf-8", newline="\n")
    G.assemble("mbx", dsp.MBX_SW, work)
    G.assemble("entry_mark", dsp.EMARK_SW, work)
    print(f"mbx.asm: {len(be2)} bytes at sw {dsp.MBX_SW:#x}")
    return mbx.hook_sw(), mbx.smp_label_sw(mbx.SMP_LABELS[0]), mbx.smp_label_sw(mbx.SMP_LABELS[1]), len(be2)


def main() -> int:
    last = None
    with tempfile.TemporaryDirectory() as tmp:
        for _ in range(5):
            now = one_round(pathlib.Path(tmp))
            print("  hook / smp labels:", [hex(x) for x in now[:3]])
            if now == last:
                break
            last = now
        else:
            raise SystemExit("the generation did not settle")
    return G.main([])


if __name__ == "__main__":
    raise SystemExit(main())
