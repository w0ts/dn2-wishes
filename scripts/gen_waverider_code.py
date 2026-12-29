"""Assemble Waverider's ColdFire half ahead of time, for `dnfw mods`.

    python scripts/gen_waverider_code.py [--check]

--check writes nothing: exit 0 only if the committed file is what the sources compile to now.

Runs `dnfw.waverider.coldfire.compose` on stock Digitone II 1.12 MAIN OS (the GNU
m68k assembler and GCC, natively or through WSL, are needed here and nowhere else:
GCC compiles the page renderer `csrc/waverider/page.c`) and
records what it changed in `src/dnfw/mods/waverider_code.json`:

- `edits`: every run of section 3 the compose changes, each with the **stock
  bytes it replaces**, so applying is a check-then-write;
- `guards`: whole instructions the edits rely on, read and never written;
- `layout`: where each shim, table and name landed.

Then it replays the edits on the stock image and refuses to write unless the
result is the compose output **byte for byte** -- the data is the build, not a
description of it. The DSP half needs no generation step here: `dnfw.waverider.dsp`
applies committed SHARC objects (`scripts/gen_waverider_sharc.py`).
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dnfw.cli.files import read_image                   # noqa: E402
from dnfw.firmware.load import load                     # noqa: E402
from dnfw.patch.assemble import assemble, available     # noqa: E402
from dnfw.waverider import coldfire as CF               # noqa: E402
from dnfw.waverider import cpage, pages                 # noqa: E402

STOCK = ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip"
OUT_JSON = ROOT / "src/dnfw/mods/waverider_code.json"


def replay(stock: bytes, edits: list[dict]) -> bytes:
    content = bytearray(stock)
    for e in edits:
        at = e["va"] - CF.BASE
        old, new = bytes.fromhex(e["stock"]), bytes.fromhex(e["new"])
        if bytes(content[at:at + len(old)]) != old:
            raise SystemExit(f"{e['va']:#010x}: the recorded stock bytes are not stock")
        content[at:at + len(new)] = new
    return bytes(content)


def main() -> int:
    if not available():
        raise SystemExit("no m68k assembler found (m68k-linux-gnu-as; WSL is fine)")
    import os
    if os.environ.get("DNFW_SMP_STORE_TEST"):
        raise SystemExit("DNFW_SMP_STORE_TEST is for emulator builds only; unset it to write the spec")
    stock = load(read_image(STOCK)).container.find(3).unpack()
    # 2026-11-26: the source date compiled with the version (dnfw.modversion.mod_date); --check takes the recorded one
    from dnfw import modversion
    if "--check" in sys.argv[1:]:
        try:
            os.environ[modversion.DATE_ENV] = json.loads(OUT_JSON.read_text())["mod_date"]
        except (OSError, ValueError, KeyError):
            print(f"{OUT_JSON.relative_to(ROOT)} records no source date: STALE (run scripts/gen_waverider_code.py)")
            return 1
    mod_date = modversion.mod_date()
    if not cpage.available():
        raise SystemExit("no m68k GCC found (m68k-linux-gnu-gcc; WSL is fine)")
    built = CF.compose(stock, assemble, cpage.compile_page)
    edits = sorted((e.to_json() for e in built["edits"]), key=lambda e: e["va"])
    if replay(stock, edits) != built["content"]:
        raise SystemExit("the edits do not reproduce the compose output -- not written")
    code = {
        "os": "Digitone II 1.12",
        "stock_length": len(stock),
        "new_type": CF.NEW_TYPE,
        "clone": CF.CLONE,
        "names": [CF.LONG_NAME, CF.SHORT_NAME],
        "mod_date": mod_date,                    # 2026-11-26: the source date in the C chunk (dnfw.modversion)
        "edits": edits,
        "guards": [{"va": va, "bytes": want, "what": why}
                   for va, want, why in CF.GUARDS + CF.JUMP_GUARDS + CF.SLIDE_DRAW_GUARDS + CF.METER_GUARDS],
        "layout": {k: v for k, v in sorted(built["layout"].items())},
        "chunk": {"load": built["chunk"]["load"], "code": built["chunk"]["code"].hex()},
        "c_chunk": {"load": built["c_chunk"]["load"], "code": built["c_chunk"]["code"].hex(),
                    "bss": built["c_chunk"].get("bss", 0)},     # 2026-12-27 (cfcold): zeroed by the loader after the image
        # 2026-12-27 (cfcold, layer A): the C link's cold half (cpage.COLD), its own chunk, BSS zeroed the same way
        "c_cold_chunk": {"load": built["c_cold_chunk"]["load"], "code": built["c_cold_chunk"]["code"].hex(),
                         "bss": built["c_cold_chunk"]["bss"]},
        "machines_chunk": {"load": built["machines_chunk"]["load"],
                           "code": built["machines_chunk"]["code"].hex()},
        # 2026-11-11: the C chunk's functions by address (the CPU profiler's symbolizer, tools/dn2tools)
        "c_text_symbols": built.get("c_text_symbols", {}),
        # (2.2.0, POOL22) the C link's global symbols and its wr_gen.h: our lamps' keyed ColdFire modules are linked
        # against them (dnfw.waverider.cfparts)
        "c_symbols": dict(sorted(built.get("c_symbols", {}).items())),
        "c_header": built.get("c_header", ""),
    }
    if pages.stereo_on():                        # 2026-12-24: the build must be made with it too (dnfw.mods.waverider)
        code["stereo"] = True
    if "flt_chunk" in built:                     # 2026-11-10: the A2 filter machines' FLTR list (dnfw.engines.analog2.filters.coldfire)
        from dnfw.engines.analog2.filters import coldfire as FC      # noqa: PLC0415
        code["flt_chunk"] = {"load": built["flt_chunk"]["load"], "code": built["flt_chunk"]["code"].hex()}
        code["guards"] += [{"va": va, "bytes": want, "what": why} for va, want, why in FC.GUARDS]
    text = (json.dumps(code, indent=1) + "\n").encode()
    if "--check" in sys.argv[1:]:               # v0.33: the gate's: the committed code is the sources'
        same = OUT_JSON.read_bytes() == text
        print(f"{OUT_JSON.relative_to(ROOT)} {'matches' if same else 'is STALE against'} csrc/ and the composer "
              f"({'' if same else 'run scripts/gen_waverider_code.py'})")
        return 0 if same else 1
    OUT_JSON.write_bytes(text)
    size = sum(len(e["new"]) // 2 for e in edits)
    print(f"wrote {OUT_JSON.relative_to(ROOT)}: {len(edits)} edits, {size} B, "
          f"{len(code['guards'])} guards; replays to the compose output byte for byte")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
