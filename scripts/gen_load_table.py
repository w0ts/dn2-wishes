"""2026-11-12: write src/dnfw/load/table.json, the kit load check's cost table, from the model's measurements.

    python3 scripts/gen_load_table.py [--check]

Measures every engine and its cost-changing choices (scripts/dsp_cost.py's cases) and what runs beside the voices
(scripts/dsp_cost_fx.py), then writes the table dnfw.load.c_header() turns into the ColdFire's arrays. --check
measures again and compares with the committed table: exit 1 when they differ (an engine changed: regenerate).
About two minutes. Needs MD_OS_BIN, MNM_OS, DT2_SECTION7 and DT2_SECTIONS as the build does.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import dsp_cost as DC  # noqa: E402
import dsp_cost_fx as FX  # noqa: E402
from dnfw import load as LD  # noqa: E402
from dnfw.mnm import machines as _MM  # noqa: E402


def engines() -> tuple[dict[str, int], dict[str, int]]:
    """dsp_cost name -> the table's cost a voice; and the sample machines' note block over it (dnfw.load.trig_extra)"""
    out, extra = {}, {}
    for name, fam, setup in DC.cases():
        out[name] = LD.per_voice(DC.row(name, fam, DC.run_engine(setup)))
        print(f"  {name:16s} {out[name]:6,d}", flush=True)
    for name, ty in DC.sampler_cases():
        # (2026-12-21) the dearer reader: the fast one (an exact step of a mono int16 sample, the test sounds at note 60)
        # or the general one (note 61): measured, the general one is dearer for ONESHOT (7,368 against 6,021) and SLICE
        rows = [DC.row(name, "SAMPLE", DC.run_sampler(ty, note), sampler=True) for note in (DC.EXACT_NOTE, DC.GENERAL_NOTE)]
        r = max(rows, key=LD.per_voice)
        # (2026-12-22) ... or the unit's steady block where it was measured dearer (dnfw.load.UNIT_STEADY)
        r = LD.unit_steady(r, LD.UNIT_STEADY.get(name))
        out[name], extra[name] = LD.per_voice(r), LD.trig_extra(r)
        print(f"  {name:16s} {out[name]:6,d}  (+{extra[name]:,d} a note)", flush=True)
    return out, extra


def fx() -> dict[str, dict]:
    out = {}
    for part in (FX.a2f, FX.f2, FX.pre_inserts, FX.post_inserts, FX.bus_inserts, FX.sends):
        out.update(part())
    return out


def place_cost(M, eng: dict, var: dict) -> int:
    """one place of dnfw.mnm.machines.CF_ALL -> its cost a voice (0 only for a REMOVED place).

    2026-11-21: a place's cost is its own case (dsp_cost's name), or a DRUM type's dearer of its start and its
    dearest setting (dsp_cost's "DRUM-KICK" / "DRUM-KICK-WORST" for the place "DRUM KICK"). A place with no
    measurement stops the generator: until then a missing name fell back to 0 (a free voice), which is how the
    DRUM types would have been priced."""
    if M.NAME == "REMOVED":
        return 0
    if M.NAME in var:
        return var[M.NAME]
    if M.NAME in eng:
        return eng[M.NAME]
    case = M.NAME.replace(" ", "-")
    found = [eng[k] for k in (case, case + "-WORST") if k in eng]
    if not found:
        raise SystemExit(f"gen_load_table: no dsp_cost measurement for the place {M.NAME!r}")
    return max(found)


def table(eng: dict, fxr: dict, extra: dict) -> dict:
    import para_cost as PC                    # (scripts/, on sys.path above)
    from dnfw.engines.analog2.filters import design as A2D
    from dnfw.filter2 import design as F2D
    from dnfw.inserts import design as ID
    from dnfw.load import points as LP
    from dnfw.md import voice as MDV
    from dnfw.mnm import machines as MM
    from dnfw.engines.plaits import plaits as PLT
    from dnfw.sampler import machines as SM
    from dnfw.waverider import pages as PG

    def m(x: float) -> int:
        return round(x * (1 + LD.MARGIN))

    def choices(mach: str, ctl: str) -> tuple:
        return PG._choices(MM.MACHINES[MM.NAMES.index(mach)])[ctl]
    sophie = [eng[f"SOPHIE-{n}"] for n in choices("SOPHIE", "MODL")]
    plaits = [eng[f"PLAITS-{n or PLT.MODELS[0]}"] for n in PLT.MODELS]      # the retired choice plays WS
    mono = [eng[n] for n in MM.MONO_ENGINES]
    var = {"SOPHIE": max(sophie), "PLAITS": max(plaits)}       # (ANALOG2 by FLT2 until 2026-12-20: one case now)
    mnm = [place_cost(M, eng, var) for M in MM.CF_ALL]
    types = {t: m(LD.STOCK[t]) for t in LD.STOCK}
    types.update({ty: eng[n] for n, ty in SM.TYPE_OF.items() if n in eng})
    type_extra = {ty: extra[n] for n, ty in SM.TYPE_OF.items() if n in extra}
    return {
        "method": "dnfw.load: per voice (max(steady, trig) + PER_VOICE) x (1 + MARGIN), a sample machine's at its steady "
                  "block (type_extra: its note block over that); fx x (1 + MARGIN)",
        # 2026-11-25 (FILTER 2 like filter 1): FILTER 2's pass with no slot ON (every slot's envelope, stepped every block
        # whatever FILTER 2 is, and the pass's save and restore) is fixed work: in the fixed part, out of what is left
        "margin": LD.MARGIN, "per_voice": LD.PER_VOICE, "avail": LD.AVAIL - m(fxr["(F2 pass, none ON)"]["idle"]),
        "fixed": LD.FIXED + m(fxr["(F2 pass, none ON)"]["idle"]), "ours": LD.OURS,
        # 2026-12-29: plus what the model misses of a Machinedrum voice (dnfw.load.points.RUNNER_ADD, the runner's measure)
        "md": [eng[M.NAME] + m(LP.RUNNER_ADD["md"]) for M in MDV.MM.MACHINES],
        "mnm": mnm, "mnm_names": [M.NAME for M in MM.CF_ALL],
        "plaits": plaits, "sophie": sophie, "mono": mono,
        "type": {str(k): v for k, v in sorted(types.items())},
        "type_extra": {str(k): v for k, v in sorted(type_extra.items())},
        "filter": {str(t): m(fxr[f"A2 {n}"]["per_voice"]) for t, n in A2D.TYPES.items()},
        # 2026-11-22: FILTER 2 a voice, by its TYPE (0 OFF nothing; csrc/load/load.c load_f2, csrc/filter2/f2.c), and
        # FILTER 2 ON's fixed part once. 2026-12-09 (issue #7): every TYPE FILTER 2's own runner measure, the dearer of
        # its steady and its note block (scripts/sharc_f2_cost.py), no longer filter 1's ANALOG machine's for 7..11
        "f2": [0] + [m(fxr[f"F2 TYPE {t}"]["per_voice"]) for t in (*F2D.STOCK_TYPES, *F2D.A2_TYPES)],
        "f2_on": m(fxr["(F2 ON fixed)"]["fixed"]),
        "ins": {str(t): m(fxr[f"INS {ID.NAMES[t]}"]["per_voice"]) for t in range(len(ID.NAMES))
                if f"INS {ID.NAMES[t]}" in fxr},
        "bus": {str(t): m(fxr[f"BUS {ID.NAMES[t]}"]["per_instance"]) for t in range(len(ID.NAMES))
                if f"BUS {ID.NAMES[t]}" in fxr},
        "send": {k: m(fxr[f"SEND {k}"]["per_instance"]) for k in ("FDN8", "XDLY", "JUNO")},
        "engines": eng,
        # 2026-11-21: PARA as one voice (scripts/para_cost.py): a chord's slot = the voice + base + add[its notes]
        "para": PC.table_costs("ANALOG2"),
        # (2026-11-29 .. 12-04, JUNO out of the build: ANALOG 2's in its place, never read)
        "para_juno": PC.table_costs("JUNO" if "JUNO" in _MM.NAMES else "ANALOG2"),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    DC._install()
    eng, extra = engines()
    t = table(eng, fx(), extra)
    text = json.dumps(t, indent=1, sort_keys=True) + "\n"
    if a.check:
        same = LD.TABLE.exists() and LD.TABLE.read_text() == text
        print("PASS: the committed table is current" if same else "FAIL: the table is stale: regenerate")
        return 0 if same else 1
    LD.TABLE.write_text(text)
    LD.c_header(t)                            # (asserts every cost fits the ColdFire's u16)
    print(f"wrote {LD.TABLE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
