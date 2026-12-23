"""A lampised lamp's machines as JSON, for the Wishes app (app/): one file a lamp, `lamps/<lamp id>.json` beside this one.

    python -m dnfw.lampise.table            (rewrites lamps/digikit.json and lamps/terrain.json; test_lampise holds them
                                            current)

Each machine: its module, owner and machine number (the wide word the DN2 reports in LAMPS STATUS), the names MACHINE
SEL shows, and its pages in the DN2's order: each knob's label, long name, default, range, the WaveTone sound record it
sits on and, for a list (TERRAIN's BANK, WAVX, WAVY), its values' names. Only what pack builds the lamp from: no ROM
needed.
"""
from __future__ import annotations

import json
import pathlib
import sys

from . import dkmodule as DK
from . import pack as P

HERE = pathlib.Path(__file__).resolve().parent / "lamps"
KNOBS_A_PAGE = 8
WIDE_BIT = 0x80000000                       # lampdesc.wide_word: WIDE_BIT | owner << 9 | machine


LAMPS = tuple((lamp_id, mods, first) for lamp_id, (mods, _owner, first) in P.LAMPS.items())


def machines(module_ids: tuple[str, ...], owner: int = P.TEST_OWNER, first: int = P.FIRST_MACHINE) -> list[dict]:
    out = []
    for k, mid in enumerate(module_ids):
        m = DK.read(DK.vendored(mid))
        name, short = P.names(m)
        ks = P.knobs(m)
        knobs = [{"label": ks[w].label, "name": m.params[w].long, "default": ks[w].default, "min": 0, "max": 127,
                  "record": ks[w].record, "values": list(ks[w].choices)} for w in P.page_order(m)]
        out.append({"module": m.id, "owner": owner, "machine": first + k,
                    "wide": f"{WIDE_BIT | owner << 9 | (first + k):#010x}", "name": name, "short": short,
                    "pages": [knobs[i:i + KNOBS_A_PAGE] for i in range(0, len(knobs), KNOBS_A_PAGE)]})
    return out


def document(lamp_id: str, module_ids: tuple[str, ...], first: int = P.DIGIKIT_FIRST) -> dict:
    owner = P.LAMPS[lamp_id][1]
    return {"lamp": lamp_id, "final": True,
            "note": f"owner {owner:#06x} (Multitone's registry/lamps.txt) and machine numbers from {first}: final, a "
                    "stored sound names its machine by them",
            "machines": machines(module_ids, owner=owner, first=first)}


def text(lamp_id: str = "digikit", module_ids: tuple[str, ...] = P.DIGIKIT_LAMP, first: int = P.DIGIKIT_FIRST) -> str:
    return json.dumps(document(lamp_id, module_ids, first), indent=1) + "\n"


def main() -> int:
    HERE.mkdir(exist_ok=True)
    for lamp_id, mods, first in LAMPS:
        path = HERE / f"{lamp_id}.json"
        path.write_text(text(lamp_id, mods, first), encoding="utf-8")
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
