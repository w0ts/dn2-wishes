"""Read Multitone's state on the DN2 over the test channel's PEEK (read only, a Wishes guest running): the kernel's
mt_state (csrc/multitone/mt.h, the route this boot took), stage 1's stamps kept across the chain (s1.h struct
mt1_state, 14 words at MT_MARK + 0x80, then 'MTS1' at + 0x38) and the boot progress record (progress.h, MT_MARK +
0xC0; the guest wipes it at its first UI pass, so normally "not there").

    scratch/remoteui/venv/bin/python scripts/mt_state_read.py [--json]
"""

from __future__ import annotations

import json
import pathlib
import struct
import sys
import zlib

REPO = pathlib.Path(__file__).resolve().parents[1]
SPEC = REPO / "src/dnfw/mods/multitone_code.json"
HZ = 132_000_000                                  # DMA timer 0
MT_MARK = 0x47F0FF00                              # mt.h MT_MARK
STAMPS_AT, STAMP_WORDS, STAMP_MAGIC = MT_MARK + 0x80, 14, 0x4D545331      # s1.h mt1_state, then 'MTS1'
PROG_AT, PROG_MAGIC = MT_MARK + 0xC0, 0x4D545047                         # progress.h, 'MTPG'
EARLY_AT = MT_MARK + 0x70                         # s1.h MT1_EARLY_STAMP_AT: the early decision's 4 words (nobs2 B2)
EV = ["not_run", "defer", "stock", "reset", "jump"]
ED = ["-", "keys", "stop", "mmc", "drive", "read", "erase", "guard", "check"]
DFR_RC = ["-", "written", "not now", "not stock's driver", "failed"]
STAMP_NAMES = ["why", "keys", "pick", "tries", "t_start", "t_read", "t_depack", "t_reset", "img_len", "cont_len",
               "fmt", "route", "route_why", "t_nobs"]
STATE_WORDS = 28                                  # mt.h struct mt_state: 10 words, 4 ranges x 4, route, route_why
WHY = ["none", "booted", "magic", "crc", "build", "slot", "img_range", "img_crc", "ranges", "range_crc", "entry",
       "base", "site", "version"]
WHY1 = ["not_run", "chained", "stop", "play", "no_drive", "no_root", "no_pick", "fallback", "slot", "read",
        "cont_crc", "cont", "depack", "root_write", "img_crc"]
ROUTES = ["none", "reset", "nobs"]
NOBS_WHY = ["taken", "off", "base", "startup", "check", "edma", "uart"]


def name_of(table: list[str], v: int) -> str | int:
    return table[v] if v < len(table) else v


def parse_state(raw: bytes) -> dict:
    w = struct.unpack(f">{STATE_WORDS}I", raw)
    return {"why": name_of(WHY, w[0]), "base": hex(w[1]), "slot": w[2], "staged_reads": w[3], "pass_reads": w[4],
            "refused_reads": w[5], "coki_masked": w[6], "flags_in": hex(w[7]), "flags_out": hex(w[8]),
            "nranges": w[9], "route": name_of(ROUTES, w[26]), "route_why": name_of(NOBS_WHY, w[27])}


def parse_stamps(raw: bytes) -> dict | None:
    w = struct.unpack(f">{STAMP_WORDS + 1}I", raw)
    if w[STAMP_WORDS] != STAMP_MAGIC:
        return None
    d = dict(zip(STAMP_NAMES, w[:STAMP_WORDS]))
    d["why"], d["route"] = name_of(WHY1, d["why"]), name_of(ROUTES, d["route"])
    d["route_why"] = name_of(NOBS_WHY, d["route_why"])
    t0 = d["t_start"]
    d["ms_from_decision"] = {k: round((d[k] - t0) / HZ * 1000, 2) for k in ("t_read", "t_depack", "t_reset", "t_nobs")
                             if d[k]}
    return d


def parse_prog(raw: bytes) -> dict | None:
    magic, ver, pct, split, late = struct.unpack(">5I", raw[:20])
    if magic != PROG_MAGIC or ver != 1 or struct.unpack(">I", raw[60:64])[0] != zlib.crc32(raw[:60]):
        return None
    return {"pct": pct, "split": split, "late": late, "name": raw[20:44].split(b"\0")[0].decode("ascii", "replace")}


def parse_early(raw: bytes) -> dict | None:
    """the early decision's stamps (s1.h MT1_EARLY_STAMP_AT; None when its tag byte 0xE1 is not there)"""
    w = struct.unpack(">4I", raw)
    if w[0] >> 24 != 0xE1:
        return None
    v, why = (w[0] >> 16) & 0xFF, (w[0] >> 8) & 0xFF
    return {"verdict": name_of(EV, v), "why": name_of(ED, why) if v == 1 else name_of(WHY1, why),
            "keys2": w[0] & 0xFF, "keys1": w[1] >> 24, "mmc": (w[1] >> 16) & 0xFF, "park": (w[1] >> 8) & 0xFF,
            "diff": w[1] & 0xFF, "ms": round(w[2] / HZ * 1000, 2), "root_word": hex(w[3])}


def main() -> int:
    sys.path.insert(0, str(REPO / "tools" / "dn2tools" / "src"))
    from dn2tools.channel import TestChannel
    from dn2tools.unit import MidoUnit

    spec = json.loads(SPEC.read_text())
    ch = TestChannel(MidoUnit())
    head = ch.peek(spec["load"], 16)
    out = {"head": head[:4].decode("ascii", "replace"), "build": hex(struct.unpack(">I", head[4:8])[0]),
           "mt_state": parse_state(ch.peek(spec["symbols"]["mt_state"], STATE_WORDS * 4)),
           "stage1": parse_stamps(ch.peek(STAMPS_AT, (STAMP_WORDS + 1) * 4)),
           "progress": parse_prog(ch.peek(PROG_AT, 64)),
           "early": parse_early(ch.peek(EARLY_AT, 16))}
    if "mt1_dfr" in spec["symbols"]:           # the guest's deferred root write (fgstate.c, option D)
        w = struct.unpack(">4I", ch.peek(spec["symbols"]["mt1_dfr"], 16))
        out["dfr"] = {"word": hex(w[0]), "done": w[1], "rc": name_of(DFR_RC, w[2]), "calls": w[3]}
    if "--json" in sys.argv[1:]:
        print(json.dumps(out, indent=1))
        return 0
    print(f"kernel head {out['head']}, build {out['build']}")
    print("mt_state: " + ", ".join(f"{k} {v}" for k, v in out["mt_state"].items()))
    s = out["stage1"]
    if s is None:
        print("stage 1 stamps: not there")
    else:
        print(f"stage 1: why {s['why']}, keys 0x{s['keys']:02x}, pick {s['pick']}, tries {s['tries']}, v{s['fmt']} "
              f"slot, img {s['img_len']} B, container {s['cont_len']} B, route {s['route']} ({s['route_why']})")
        for k, ms in s["ms_from_decision"].items():
            print(f"  {k:9s} +{ms:8.2f} ms from the decision point")
    print(f"early decision: {out['early']}" if out["early"] else "early decision: no stamps")
    if "dfr" in out:
        print(f"the guest's root write: {out['dfr']}")
    p = out["progress"]
    print("progress record: not there (wiped at the guest's first UI pass)" if p is None else f"progress record: {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
