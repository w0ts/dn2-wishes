# SPDX-License-Identifier: AGPL-3.0-or-later
"""The switches a tree's build is made with, and where a tree says which are on.

  DN2_CHAIN   our own voice chain in the DSP (docs/design/dsp-load/voice-chain.md)
  DN2_STEREO  stereo samples: the library, the pool, the pages (docs/design/sampling/stereo-import.md)
  DN2_PARK    a silent stock voice sleeps until its next trigger (park.asm, upstream v1.12). On; an option since 2026-12-25 (the User):
              it saves DSP time on every silent stock voice, but a voice that slept may start its next note unlike stock's. "0": every
              output of stock's machines is stock's, bit for bit

The generated code is the record: sharc_code.json has a "voicechain" and a "park" object, waverider_code.json says "stereo": true. The variable is
needed once, to generate a tree with a switch turned ("1") or turned back ("0"); after that everything made from the tree (a new
generation, the build, every gate step, each in a process of its own) takes what the tree records, so none of them can be made with
another setting by leaving a variable out, and the gate's reuse cache, which hashes files and not variables, sees the switch. A
build whose variable says other than the record is refused (dnfw.mods.waverider, dnfw.waverider.dsp).
"""

from __future__ import annotations

import json
import os
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
RECORDS = {"DN2_CHAIN": (HERE / "waverider/sharc_code.json", "voicechain"),
           "DN2_PARK": (HERE / "waverider/sharc_code.json", "park"),
           "DN2_STEREO": (HERE / "mods/waverider_code.json", "stereo")}


def recorded(name: str) -> bool:
    """what this tree's generated code was made with"""
    path, key = RECORDS[name]
    try:
        return bool(json.loads(path.read_text(encoding="utf-8")).get(key))
    except FileNotFoundError:                    # nothing generated yet
        return False


def on(name: str) -> bool:
    """the variable when it is set ("0": off), else what the tree records"""
    value = os.environ.get(name, "")
    return value != "0" if value else recorded(name)
