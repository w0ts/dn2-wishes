"""Assemble the ordinary build's voice chain (dnfw.voicechain.live; csrc/waverider/sharc/voicechain.asm) and where its entries are
(src/dnfw/voicechain/live.json). Then gen_ping_asm.py and gen_waverider_sharc.py --assemble, all with the same DN2_CHAIN
(unset: what the tree has, on).

    DNFW_SELAS=selas DNFW_DIGIKIT_SHARC=DIR python scripts/gen_voicechain.py
"""
from __future__ import annotations

import importlib
import json
import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import gen_waverider_sharc as G                        # noqa: E402
import sharc_resolve_jumps as R                        # noqa: E402
import sharc_waverider_m3 as m3                        # noqa: E402
from dnfw.image.sharc_object import load_bytes         # noqa: E402
from dnfw.voicechain import design as D, driver, live, ramps  # noqa: E402

ENTRIES = ("wr_vc", "wr_vt", "wr_vp")


def check_widths(code: bytes, offs: list[int]) -> None:
    """every instruction reads at the width selas gave it (digikit's decoder: a 16-bit compute can read as a 32-bit one)"""
    sys.path.insert(0, os.environ["DNFW_DIGIKIT_SHARC"] + "/tools")
    dis = importlib.import_module("sharc_disasm")
    data = code + bytes(16)
    bad = [hex(o) for o, e in zip(offs, (*offs[1:], len(code)), strict=True)
           if (i := dis.decode_confident(data, o)).length_bytes != e - o or i.kind != "confident"]
    if bad:
        raise SystemExit(f"instructions read at another width: {bad}")


def main() -> int:
    if not live.chain_on():
        raise SystemExit("DN2_CHAIN is off: this tree has no voice chain of ours")
    sw = 0xB80000 + (live.CODE - 0x20000000) // 2
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        text, code, offs = R.resolve(driver.program(live.LANES, live.right(), pan=True), sw, work)
        G.SHARC.joinpath("voicechain.asm").write_text(text, encoding="utf-8", newline="\n")
        G.assemble("voicechain", sw, work)
        check_widths(load_bytes(code), offs)
        labels = R.labels(text)
        at = {k: sw + offs[labels[k]] // 2 for k in ENTRIES}
        tail, pan = (load_bytes(m3._selas_line(f"JUMP {at[k]:#x};", work)[0]).hex() for k in ("wr_vt", "wr_vp"))
    live.JSON.write_text(json.dumps({"labels": at, "tail_jump": tail, "tail_site": D.TAIL_SW, "pan_jump": pan, "pan_site": ramps.PAN_SW}, indent=1) + "\n")
    print(f"voice chain: {len(code)} B of code of {live.CODE_ROOM}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
