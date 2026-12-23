"""Write and assemble the 2.0 loader's SHARC code and its units (dnfw.waverider.loader, docs/design/dsp-load/plugins.md).

    python scripts/gen_loader.py            # in the bench container (selas), from the repository root

Order (each piece names the ones before it):
  1. ldrl1 at loader.X_SW (the cache steps, run from L1; its words ship in the tables)
  2. ldr2 at ldserve.x2_sw() (load on use's subroutines, the pool's block A), then ldr at loader.LDR2_SW (two passes): wr_ld, which holds the L1 part's length and sum; it ships in the tables too
  3. mbx.asm (its exit jumps to wr_ldrb at LDR_SW) through scripts/gen_mbx.py, which also rebuilds sharc_code.json
  4. PERC and the units (perc.asm embeds the shipped tables' checksum, which the library changes; the library holds the
     units' code and the dispatch tables' patches, which PERC's layout decides): scripts/gen_perc_asm.py, then every span
     assembled, until the library no longer changes (two rounds when PERC's layout holds)
  5. ldrb at loader.LDR_SW: the boot part, the only one in the boot stream; it holds the tables' sum (READY's), the L1
     part's and wr_ld's lengths and sums; then sharc_code.json again
Then all of it again, until a round changes no object (a fixpoint): ldr2 holds lou.blocks(), which PERC's object (step 4)
decides, so a PERC that grew or shrank leaves step 2 stale after one round (lamp-syn, 2026-12-15: block B at 0x200d6c00 in
ldr2 while lou.blocks() said 0x200d6000; wr_ld's x2 sum wrong, every LOAD refused). The gate's code-fresh runs this too.
"""
from __future__ import annotations

import hashlib
import importlib
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))

import gen_waverider_sharc as G                                  # noqa: E402
import sharc_waverider_m3 as m3                                  # noqa: E402
from dnfw.waverider import dsp, ldprobe, ldserve, ldtables, loader as L, mbx  # noqa: E402

SHARC = ROOT / "csrc" / "waverider" / "sharc"
BY = "scripts/gen_loader.py from dnfw.waverider.loader"


def two_pass(name: str, prog, title: str, entry_sw: int, work: pathlib.Path) -> bytes:
    first = work / f"{name}.asm"
    first.write_text(ldprobe.asm_text(prog, title, entry_sw, by=BY), encoding="utf-8", newline="\n")
    _be, off1 = m3._selas(first, work)
    src = SHARC / f"{name}.asm"
    src.write_text(ldprobe.asm_text(prog, title, entry_sw, off1, by=BY), encoding="utf-8", newline="\n")
    be2, off2 = m3._selas(src, work)
    if off2 != off1:
        raise SystemExit(f"{name}: the jump targets moved its instructions (offsets differ between the passes)")
    bad = ldprobe.check_branches(prog, off2, len(be2))
    if bad:
        raise SystemExit(f"{name}: " + "; ".join(bad))
    G.assemble(name, entry_sw, work)
    print(f"{name}.asm: {len(be2)} bytes at sw {entry_sw:#x}")
    return be2


def perc_round(work: pathlib.Path) -> str:
    import gen_perc_asm                                           # noqa: PLC0415
    from dnfw.md import core as md_core                           # noqa: PLC0415
    md_core._TABLE_SUM.clear()                                    # the checksum of this round's library
    gen_perc_asm.main([])
    G.assemble("perc", dsp.PERC_SW, work)
    for n, (_a, _s, sw) in dsp.PERC_SPANS.items():
        G.assemble(n, sw, work)
    for n, sw in L.unit_spans().items():
        G.assemble(n, sw, work)
    return hashlib.sha256(L.library()).hexdigest()


ROUNDS = 4                                                        # a fixpoint takes two (the second changes nothing)


def objects() -> dict[str, str]:
    """every object this script writes (and the generators it runs): name -> sha256"""
    files = [*SHARC.glob("*.asm"), *SHARC.glob("*.json"), ROOT / "src/dnfw/waverider/sharc_code.json"]
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(files) if f.is_file()}


def main() -> int:
    if not L.ENABLED or ldprobe.ENABLED:
        raise SystemExit("dnfw.waverider.loader.ENABLED must be on and ldprobe.ENABLED off")
    with tempfile.TemporaryDirectory() as tmp:                    # the RIFT walk first: the loader names its table's entries
        G.assemble("rift", dsp.RIFT_SW, pathlib.Path(tmp))        # (gen_smp_asm wrote rift.asm; its offsets may have moved)
    for r in range(ROUNDS):
        before = objects()
        rc = one_round()
        if rc:
            return rc
        changed = sorted(k for k, v in objects().items() if before.get(k) != v)
        print(f"round {r + 1}: {len(changed)} object(s) changed{': ' + ', '.join(changed) if changed else ''}")
        if not changed:
            return 0
    raise SystemExit(f"the loader's objects did not settle in {ROUNDS} rounds")


def one_round() -> int:
    importlib.import_module("dnfw.md.core")._TABLE_SUM.clear()   # (a later round: the tables as the last round left them)
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        two_pass("ldrl1", L.l1_program(), "ldrl1.asm -- the loader's cache steps (copied to L1 at run time)", L.X_SW, work)
        two_pass("ldr2", ldserve.x2_program(), "ldr2.asm -- load on use's subroutines (in the tables; copied to the pool's "
                 "block A by wr_ld)", ldserve.x2_sw(), work)
        two_pass("ldrt", ldtables.boot_program(), "ldrt.asm -- stock's WAVETONE and SWARMER tables copied to DDR (in the "
                 "tables; runs once, from the pool after ldr2)", ldtables.boot_sw(), work)
        print(f"ldr2: {len(L._obj('ldr2'))} of {L.x2_room()} B, ldrt: {len(L._obj('ldrt'))} of {L.TAB_BOOT} B")
        two_pass("ldr", L.program(mbx.RETURN_SW), "ldr.asm -- the 2.0 loader, wr_ld (in the tables; copied to L2 at run time)",
                 L.LDR2_SW, work)
        print(f"wr_ld: {len(L._obj('ldr'))} of {L.BODY_BYTES} B")
    import gen_mbx                                                # noqa: PLC0415
    gen_mbx.main()                                                # mbx -> wr_ld; sharc_code.json
    seen: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        for k in range(4):
            L.BOOTSTRAP = k == 0
            seen.append(perc_round(work))
            L.BOOTSTRAP = False
            print(f"library: {len(L.library())} B, sha256 {seen[-1][:16]}")
            if len(seen) > 1 and seen[-1] == seen[-2]:
                break
        else:
            raise SystemExit("the library did not settle")
    from dnfw.md import core as md_core                           # noqa: PLC0415
    md_core._TABLE_SUM.clear()
    with tempfile.TemporaryDirectory() as tmp:
        two_pass("ldrb", L.boot_program(mbx.RETURN_SW), "ldrb.asm -- the 2.0 loader's boot part, wr_ldrb (boot stream, L2)",
                 L.LDR_SW, pathlib.Path(tmp))
        print(f"boot part: {len(L._obj('ldrb'))} of {L.BOOT_ROOM} B")
    return G.main([])


if __name__ == "__main__":
    raise SystemExit(main())
