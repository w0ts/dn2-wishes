"""Every symbol of the C chunk, statics included, for scripts/load_speed_count.py (docs/design/sampling/load-speed.md).

    python scripts/load_speed_syms.py OUT.json

Runs the same compose as scripts/gen_waverider_code.py (an m68k GCC is needed: the gate's bench container has one) and
writes nothing but OUT.json: {"symbols": {name: address}, "kinds": {name: nm kind}, "c_chunk": hex, "same": bool}.
"same" says the C chunk compiled here is byte for byte the committed src/dnfw/mods/waverider_code.json's, so the
symbols are that build's.
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from dnfw.cli.files import read_image                   # noqa: E402
from dnfw.firmware.load import load                     # noqa: E402
from dnfw.patch.assemble import assemble                # noqa: E402
from dnfw.patch import cbuild                           # noqa: E402
from dnfw.waverider import coldfire as CF               # noqa: E402
from dnfw.waverider import cpage                        # noqa: E402

STOCK = ROOT / "00_Resources/00_Firmware/Digitone_II_OS1.12_dist.zip"
CODE_JSON = ROOT / "src/dnfw/mods/waverider_code.json"


def main() -> int:
    out = pathlib.Path(sys.argv[1])
    import os
    from dnfw import modversion                         # the source date the committed chunk was made with
    os.environ.setdefault(modversion.DATE_ENV, json.loads(CODE_JSON.read_text())["mod_date"])
    stock = load(read_image(STOCK)).container.find(3).unpack()
    seen: dict[str, int] = {}
    kinds: dict[str, str] = {}
    real_build = cbuild.build

    def build(*a, **k):
        linked = real_build(*a, **k)
        seen.update(linked.symbols)
        kinds.update(linked.kinds)
        return linked

    cbuild.build = build
    built = CF.compose(stock, assemble, cpage.compile_page)
    chunk = built["c_chunk"]["code"].hex()
    same = chunk == json.loads(CODE_JSON.read_text())["c_chunk"]["code"]
    out.write_text(json.dumps({"symbols": seen, "kinds": kinds, "c_chunk": chunk, "same": same}))
    print(f"{len(seen)} symbols; the C chunk is the committed one: {same}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
