"""Read only: are the tables PERC decoded at this boot the build's? (the open item of BOOT_STALE, dnfw.waverider.loader)

PERC's table_fill (dnfw.md.core) decodes zpack (in the pool's DDR, from the ColdFire's tables) into MD_TABLES_DDR, Z_PER_BLOCK
words a block, once READY's page holds the magic and this build's sum; then copies PI_L2_TABLES into L2 once. After a
restart with the same tables, the boot before's READY page is still in DDR, so the decode may start from the boot before's
zpack before this boot's tables arrive. This compares, word by word, what the DSP holds now with what the build's tables
decode to (md.core._z_values as FLOAT x BY -23, the Monomachine's pairs fixed as _mnm_fix does), and the two L2 copies.

    MD_OS_BIN=... MNM_OS=... python scripts/perc_tables_check.py --tree TREE [--stride N] [--only z,l2]

TREE: the source tree of the build running on the DN2 (its src/ is imported: dsp addresses, the table layout, the sum).
The tree's tables must give the DN2's READY sum, else it stops (another build's tree). --stride N reads one 7-word chunk
every N chunks of the decoded words (1, the default: every word; a desynchronised zpack spreads its error forward, so a
stride still sees it). The DSP peek (the debug monitor's mailbox) reads 7 words a request: nothing is written.
Exit 0 PASS, 1 words differ, 2 the check could not be made (said why).
"""
from __future__ import annotations

import argparse
import importlib
import pathlib
import struct
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))


def f32_bits(x: float) -> int:
    return struct.unpack("<I", struct.pack("<f", x))[0]


def expected(C, dsp) -> tuple[dict[int, int], dict[int, str], dict[int, int]]:
    """the decoded words (address -> word), the table each address belongs to, the L2 copies (address -> word)"""
    vals = [f32_bits(x / 8388608.0) for x in C._z_values()]
    pairs = C._mnm_pairs()
    w0 = C.TABLE_LAYOUT["mnm"][0] // 4
    raw = C._z_values()
    for k in range(pairs):                      # _mnm_fix: (hi, lo) -> (hi x 4096 + lo, lo x 4096), in float
        hi = struct.unpack("<f", struct.pack("<f", raw[w0 + 2 * k] / 8388608.0))[0]
        lo = struct.unpack("<f", struct.pack("<f", raw[w0 + 2 * k + 1] / 8388608.0))[0]
        a = struct.unpack("<f", struct.pack("<f", hi * 4096.0))[0]
        vals[w0 + 2 * k] = f32_bits(a + lo)
        vals[w0 + 2 * k + 1] = f32_bits(lo * 4096.0)
    base = dsp.MD_TABLES_DDR
    want = {base + 4 * i: v for i, v in enumerate(vals)}
    owner = {}
    for name, (off, n) in C.TABLE_LAYOUT.items():
        if off // 4 < len(vals) and n > 0:
            for i in range(off // 4, min(off // 4 + n, len(vals))):
                owner.setdefault(base + 4 * i, name)
    l2 = {}
    for name, at in (("PIRS_TAB", dsp.PIRS_TAB_L2), ("PI_CURVE_142949", dsp.PI_CURVE_L2)):
        off, n = C.TABLE_LAYOUT[name]
        for i in range(n):
            l2[at + 4 * i] = vals[off // 4 + i]
            owner[at + 4 * i] = f"{name} (L2 copy)"
    return want, owner, l2


def chunks_of(addrs: list[int], size: int = 7) -> list[list[int]]:
    """requests of at most SIZE consecutive words, never across a gap: a peek reads SIZE words from its first address on,
    so a request over two areas (PIRS_TAB's end + PI_CURVE's head, 2026-12-17) compares the second's words with what lies
    after the first (there: 8 bytes of padding and ampsw.asm's first instructions, a false DIFF)"""
    runs, out = [], []
    for x in sorted(addrs):
        if runs and x == runs[-1][-1] + 4:
            runs[-1].append(x)
        else:
            runs.append([x])
    for run in runs:
        out += [run[i:i + size] for i in range(0, len(run), size)]
    return out


def peek(ch, address: int, n: int) -> list[int]:
    errors = (importlib.import_module("dn2tools.unit").StatusError, TimeoutError)
    last = None
    for _ in range(3):
        try:
            return ch.dsp_peek(address, n, timeout_s=2.0)
        except errors as e:
            last = e
    raise RuntimeError(f"the DSP peek of {n} word(s) at {address:#010x} gave no answer 3 times: {last}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tree", type=pathlib.Path, required=True, help="the running build's source tree")
    ap.add_argument("--stride", type=int, default=1, help="read one 7-word chunk every STRIDE chunks (1: all)")
    ap.add_argument("--only", default="z,l2", help="z: the decoded words in DDR; l2: PI_L2_TABLES' copies in L2")
    ap.add_argument("--max-print", type=int, default=40)
    a = ap.parse_args(argv)
    sys.path.insert(0, str(a.tree.resolve() / "src"))
    C = importlib.import_module("dnfw.md.core")
    dsp = importlib.import_module("dnfw.waverider.dsp")
    SM = importlib.import_module("dnfw.sampler.machines")
    live = importlib.import_module("dnfw.perc.live")
    ch = importlib.import_module("dn2tools.channel").TestChannel(importlib.import_module("dn2tools.unit").MidoUnit())
    try:
        rd = dsp.SMP_POOL_DDR + SM.TABLE_READY
        magic, tsum = peek(ch, rd, 2)
        fill = peek(ch, live.layout().md.C["fill"], 1)[0]
    except RuntimeError as e:
        print(f"stopped, nothing was written: {e}")
        return 2
    print(f"READY page: magic {magic:#010x}, sum {tsum:#010x}; the tree's tables: sum {C.table_sum():#010x}, "
          f"{C.Z_N} decoded words at {dsp.MD_TABLES_DDR:#x}; table_fill's fill word {fill} (done at {C.Z_N})")
    if magic != SM.TABLE_MAGIC or tsum != C.table_sum():
        print("stopped: the DN2's READY page is not this tree's tables (another build, or not ready yet)")
        return 2
    if fill != C.Z_N:
        print("stopped: table_fill has not finished on the DN2 (read again in a few seconds)")
        return 2
    want, owner, l2 = expected(C, dsp)
    regions = []
    if "z" in a.only:
        regions.append(("decoded words (DDR)", sorted(want)))
    if "l2" in a.only:
        regions.append(("PI_L2_TABLES' copies (L2)", sorted(l2)))
    ref = {**want, **l2}
    bad, read, t0 = [], 0, time.monotonic()
    for what, addrs in regions:
        chunks = chunks_of(addrs)
        pick = chunks[::a.stride] if what.startswith("decoded") else chunks
        for j, c in enumerate(pick):
            try:
                got = peek(ch, c[0], len(c))
            except RuntimeError as e:
                print(f"stopped after {read} words, nothing was written: {e}")
                return 2
            read += len(c)
            bad += [(x, g, ref[x]) for x, g in zip(c, got) if g != ref[x]]
            if j and j % 500 == 0:
                el = time.monotonic() - t0
                print(f"  {what}: {j}/{len(pick)} requests, {len(bad)} differ so far, {el:.0f} s", flush=True)
        print(f"{what}: {sum(len(c) for c in pick)} words read", flush=True)
    print(f"read {read} words in {time.monotonic() - t0:.0f} s (stride {a.stride})")
    for x, g, w in bad[:a.max_print]:
        print(f"  DIFF {x:#010x} {owner.get(x, '?')}: DSP {g:#010x}, build {w:#010x}, xor {g ^ w:#010x}")
    if bad:
        names = sorted({owner.get(x, '?') for x, _g, _w in bad})
        print(f"=> FAIL: {len(bad)} words differ (tables: {', '.join(names)})")
        return 1
    print("=> PASS: every word read is the build's (PERC decoded this build's tables)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
