"""The slice editor's analysis of a build, as numbers to compare with another build's (docs/design/sampling/load-speed.md).

    python scripts/load_speed_analysis_check.py SYMS.json OUT.json

SYMS.json: scripts/load_speed_syms.py's output for the build. For each case (mono and stereo, a slot starting on a sector
and off it, short and long), the build's own smp_analyse and its UI pass (smp_boot) run until the analysis is done; OUT
holds what the slice editor and the grids read from it: the 1,024 waveform columns, the energy envelope, its length, the
transients (smp_onsets), and the instructions and +Drive reads it took. Two builds whose OUT agree in everything but the
counts made the same analysis.
"""

from __future__ import annotations

import hashlib
import json
import pathlib
import random
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import load_speed_count as C                            # noqa: E402

HIRES, HIRES_W = C.MIRROR + 0x78000, 1024
ENV = C.MIRROR + 0x68000
OUT_BUF, MOST = 0x4F100000, 256

# (name, frames, fmt, byte offset of the slot in the pool, seed): fmt 1 mono int16, 2 stereo
CASES = [("mono-short", 30_011, 1, 0x1000, 1), ("mono-odd", 400_003, 1, 0x1000 + 0x1F2, 2),
         ("mono-long", 2_000_000, 1, 0x1000, 3), ("st-short", 20_007, 2, 0x1000, 4),
         ("st-odd", 300_001, 2, 0x1000 + 0x102, 5)]


def burst(rnd: random.Random, frames: int, ch: int) -> bytes:
    """silence with hits in it (transients to find), as int16 little-endian"""
    out = bytearray(frames * 2 * ch)
    at = 0
    while at < frames:
        gap = rnd.randrange(3000, 30000)
        size = rnd.randrange(2000, 9000)
        for j in range(min(size, frames - at - gap if at + gap < frames else 0)):
            v = int((rnd.random() * 2 - 1) * 30000 * (1 - j / size))
            for c in range(ch):
                struct.pack_into("<h", out, 2 * ch * (at + gap + j) + 2 * c, v)
        at += gap + size
    return bytes(out)


def run(syms: dict, name: str, frames: int, fmt: int, off: int, seed: int) -> dict:
    x = C.Box(syms["symbols"], syms["kinds"])
    rnd = random.Random(seed)
    data = burst(rnd, frames, 2 if fmt == 2 else 1)
    x.image = bytearray(off + len(data) + 0x20000)
    x.image[off:off + len(data)] = data
    d = bytearray(0x1000)
    struct.pack_into("<II", d, 0, C.POOL_MAGIC, 1)
    struct.pack_into("<IIII", d, 8, C.POOL_DDR + off, frames, 48000, fmt)
    d[2056:2063] = b"ANALYSE"
    x.u.mem_write(C.MIRROR, bytes(d))
    x.w32("smp_dir_ok", 1)
    x.w32("smp_booted", 2)
    for _ in range(3):
        x.call("smp_boot")
    assert x.call("smp_analyse", 0) >= 0 and x.r32("an_state") == 1, "smp_analyse refused"
    instr = reads = passes = 0
    while x.r32("an_state") == 1 and passes < 5000:
        n0 = x.reads
        instr += x.call("smp_boot")
        reads += x.reads - n0 if x.reads >= n0 else x.reads
        passes += 1
    an_n = x.r32("an_n")
    hires = bytes(x.u.mem_read(HIRES, HIRES_W))
    env = bytes(x.u.mem_read(ENV, 4 * an_n))
    x.call("smp_onsets", OUT_BUF, MOST)
    c = x.u.reg_read(C.UC_M68K_REG_D0)
    ons = list(struct.unpack(f">{c}I", x.u.mem_read(OUT_BUF, 4 * c))) if 0 < c <= MOST else []
    return {"case": name, "state": x.r32("an_state"), "an_n": an_n,
            "hires_sha": hashlib.sha256(hires).hexdigest()[:16], "env_sha": hashlib.sha256(env).hexdigest()[:16],
            "onsets": ons, "passes": passes, "instructions_per_pass": instr // max(passes, 1)}


def main() -> int:
    syms = json.loads(pathlib.Path(sys.argv[1]).read_text())
    out = [run(syms, *c) for c in CASES]
    for r in out:
        print(json.dumps({k: v for k, v in r.items() if k != "onsets"} | {"onsets": len(r["onsets"])}), flush=True)
    pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
