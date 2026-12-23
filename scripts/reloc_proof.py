"""2.0 stage 3 item 4: a unit's relocation list is complete (dnfw.waverider.reloc; run by scripts/sharc_loader_step.py).

For every unit this build makes: its assembly with each of its own addresses written MOVE further on (the literals with a
label's note that reloc.code_relocs finds) is assembled again by selas, and the code the ColdFire makes of its lamp record
placed MOVE further on (reloc.place_record, which lamps.c mirrors) must be those bytes exactly; its patches must JUMP to its
moved entries. Anything the place decides and the list misses would differ here.

    python scripts/reloc_proof.py [--move 0x30000]          # in the bench container (selas)
"""
from __future__ import annotations

import argparse
import pathlib
import re
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

LABEL_NOTE = re.compile(r"//\s*(->|return address)")


def shifted_text(text: str, lo: int, hi: int, d: int) -> str:
    """TEXT with each literal inside [LO - 1, HI] on a line with a label's note moved by D (sw)"""
    out = []
    for ln in text.splitlines():
        code, sep, note = ln.partition("//")
        if sep and LABEL_NOTE.search(ln):
            code = re.sub(r"0x([0-9a-fA-F]+)",
                          lambda m: f"{int(m.group(1), 16) + d:#x}" if lo - 1 <= int(m.group(1), 16) <= hi else m.group(0),
                          code)
        out.append(code + sep + note)
    return "\n".join(out) + "\n"


def prove(move: int) -> dict[str, bool]:
    import json

    import sharc_waverider_m3 as m3
    from dnfw.image import sharc_object
    from dnfw.waverider import loader as LD
    from dnfw.waverider import reloc
    out: dict[str, bool] = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        for k, name in enumerate(LD.all_units()):
            span = LD.span_name(name)
            spec = json.loads((LD.SHARC / f"{span}.json").read_text(encoding="utf-8"))
            lo = int(spec["load_sw"], 16)
            hi = lo + len(spec["object_parcels_be"]) // 4
            src = work / f"{span}.asm"
            src.write_text(shifted_text((LD.SHARC / f"{span}.asm").read_text(encoding="utf-8"), lo, hi, move // 2),
                           encoding="utf-8")
            be, _offs = m3._selas(src, work)
            want = sharc_object.load_bytes(be)
            same = work / f"{span}_same.asm"            # the text as it is: selas gives the committed object (this road)
            same.write_text((LD.SHARC / f"{span}.asm").read_text(encoding="utf-8"), encoding="utf-8")
            out[f"{name}: its assembly as committed gives its committed object here"] = (
                m3._selas(same, work)[0] == bytes.fromhex(spec["object_parcels_be"]))
            lw = LD.lamp_record(k)
            rec = reloc.place_record(struct.pack(f"<{len(lw)}I", *lw), LD.unit_place(k) + move, LD.UNIT_HDR)
            n, p = struct.unpack_from("<2I", rec, 12)
            code = rec[4 * LD.UNIT_HDR:4 * (LD.UNIT_HDR + n)]
            out[f"{name}: its code placed {move:#x} on = its assembly with its own addresses moved, byte for byte "
                f"({len(LD.relocs(k))} relocations)"] = code[:len(want)] == want and not any(code[len(want):])
            pats = [struct.unpack_from("<3I", rec, 4 * (LD.UNIT_HDR + n) + 12 * j) for j in range(p)]
            mem: dict[int, int] = {}
            for a, m, v in pats:
                for i in range(4):
                    if not (m >> 8 * i) & 0xFF:
                        mem[a + i] = v >> 8 * i & 0xFF
            got = [mem.get(x + reloc.FIELD[0], -1) | mem.get(x + reloc.FIELD[1], -1) << 8
                   | mem.get(x + reloc.FIELD[2], -1) << 16 for x in LD.site_dms(k)]
            ents = LD.unit_entries(k)
            steps = LD.unit_steps(k)                    # (2.0 stage 4: an engine enters only its own steps)
            out[f"{name}: its patches JUMP to its moved entries"] = got == [ents[s] + move // 2 for s in steps]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--move", type=lambda s: int(s, 0), default=0x30000)
    a = ap.parse_args(argv)
    res = prove(a.move)
    for c, ok in res.items():
        print(("PASS " if ok else "FAIL ") + c)
    return 0 if all(res.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
