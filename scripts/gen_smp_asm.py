"""Write the sample machines' SHARC source, csrc/waverider/sharc/smp.asm (docs/design/sampling/sampler.md), with
pvmix.asm and (2.0) rift.asm, the RIFT walk (dnfw.rift.walk).

    python scripts/gen_smp_asm.py [--no-resolve]

The program is `dnfw.sampler.program.program`: the same calls that, run in Python, are the
model the SHARC runner holds the assembled code to (scripts/sharc_waverider_m5.py, step
smp). This writes its assembly text, then fills in every branch target with selas's own
layout at its L2 load address (scripts/sharc_resolve_jumps.py), unless --no-resolve.
Assemble it with `scripts/gen_waverider_sharc.py --assemble`.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw.sampler import live as SL       # noqa: E402
from dnfw.sampler import program as P     # noqa: E402
from dnfw.sampler import dt2lamp, stereo, stretch  # noqa: E402
from dnfw.waverider import dsp            # noqa: E402

OUT = ROOT / "csrc" / "waverider" / "sharc" / "smp.asm"


def build() -> str:
    return build_spans()["smp"]


def build_spans() -> dict[str, str]:
    """entered from PERC's tail; on to the RIFT walk (2.0), then the inserts"""
    return P.program_spans(SL.layout(), dsp.RIFT_SW)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-resolve", action="store_true")
    a = ap.parse_args(argv)
    texts = build_spans()
    if not a.no_resolve:
        import sharc_resolve_jumps as R  # noqa: PLC0415  (selas)
        from dnfw.waverider import loader as LD   # noqa: PLC0415  (2.1: the sample engines' unit, at its library place)
        sws = {"smp": dsp.SMP_SW, stereo.SPAN: stereo.code_sw(), stretch.SPAN: stretch.code_sw(), **LD.unit_spans()}
        with tempfile.TemporaryDirectory() as tmp:
            done = R.resolve_many({n: (t, sws[n]) for n, t in texts.items()}, pathlib.Path(tmp))
        for name, (_text, be, offs) in done.items():
            print(f"{name}: resolved at sw {sws[name]:#x}: {len(offs)} instructions, {len(be)} bytes")
        texts = {name: text for name, (text, _be, _offs) in done.items()}
    for name, part in texts.items():
        OUT.with_name(f"{name}.asm").write_text(part, encoding="utf-8", newline="\n")
    if dt2lamp.on():                           # (2.1) the engines' spans are the unit's: no stale smpst/smpsr left behind
        for gone in (stereo.SPAN, stretch.SPAN):
            for ext in (".asm", ".json"):
                OUT.with_name(gone + ext).unlink(missing_ok=True)
    text = texts["smp"]
    pv = P.pvmix_program(SL.layout())          # v0.25: the recorder's preview
    if not a.no_resolve:
        with tempfile.TemporaryDirectory() as tmp:
            pv, _be, _offs = R.resolve(pv, dsp.PVMIX_SW, pathlib.Path(tmp))
    (OUT.parent / "pvmix.asm").write_text(pv, encoding="utf-8", newline="\n")
    from dnfw.rift import walk as RW           # 2.0 (the rift lamps): the RIFT walk, its own span, on to the inserts
    rf = RW.program(dsp.INS_SW)
    if not a.no_resolve:
        with tempfile.TemporaryDirectory() as tmp:
            rf, _be, _offs = R.resolve(rf, dsp.RIFT_SW, pathlib.Path(tmp))
    (OUT.parent / "rift.asm").write_text(rf, encoding="utf-8", newline="\n")
    rift_units(not a.no_resolve)
    n =sum(1 for ln in text.splitlines() if ln.startswith("      ") and not ln.strip().startswith("//"))
    print(f"wrote {OUT.relative_to(ROOT)}: {n} instructions")
    return 0


def rift_units(resolve: bool) -> None:
    """(2.0, the rift lamps) each RIFT genie's unit (dnfw.waverider.loader RIFT_UNITS: dnfw.rift.genie UNITS, its areas at
    their link windows), resolved at its library place: u_<slug>.asm. gen_loader.py assembles it with the other units"""
    from dnfw.rift import genie as GN
    from dnfw.waverider import loader as LD
    for name in LD.RIFT_UNITS:
        unit = GN.UNITS[name]()
        text = unit.text
        if resolve:
            import sharc_resolve_jumps as R  # noqa: PLC0415  (selas)
            sw = LD.ddr_sw(LD.unit_place(LD.unit_index(name)))
            with tempfile.TemporaryDirectory() as tmp:
                text, be, _offs = R.resolve(text, sw, pathlib.Path(tmp))
            print(f"{LD.span_name(name)}: {len(be)} bytes at sw {sw:#x}")
        (OUT.parent / f"{LD.span_name(name)}.asm").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    raise SystemExit(main())
