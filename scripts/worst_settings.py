# SPDX-License-Identifier: AGPL-3.0-or-later
"""The dearest settings of every machine: a search over its knobs for the most expensive STRIKE block and HELD block
of one voice (docs/design/dsp-load/worst-settings.md). The result is kept in src/dnfw/load/worst_settings.json.

    python scripts/worst_settings.py search [--family rift] [--only NAME,..] [--jobs N] [--out FILE]
    python scripts/worst_settings.py check  [--file FILE]       exit 1 if a machine's code changed after its entry was found
    python scripts/worst_settings.py report [--file FILE] [--top N]   the top settings, as the knobs that differ from the defaults

Families (each its own cost model, named in the entry):
  rift   RIFT's ten machines on the host bench (dnfw.rift.bench.GenieDsp, the genie's own run mode, the code the lamp
         assembles): cost = instructions + 0.95 x (4 x L2 + 10 x DDR accesses), the "H" of rift-lamp.md.

The search, per objective (strike, then held): it starts from the dearest of the defaults, the dearest panels found before
(sharc_rift_step.py LOUD, DRUM_PANELS) and RANDOM panels drawn at random; every knob alone at its ends, its middle and each
option, from that start; then the knobs that raised the cost, combined dearest first (each kept only if the cost rises);
then two rounds of coordinate search from the best (every knob at 0, 32, 64, 96, 127 and each option). A voice is
fresh for each setting: block 0 silent, the note struck at block 1 (note 60, velocity 127), held to the end.
strike = the dearer of blocks 1 and 2; held = the dearest of blocks HELD_FROM to the last. SILT starts with its lines clear
(a voice that has played before), as the runner's guard cases do. The top settings are
then tried at every note of NOTES and kept at the dearest.
The models rank settings; the DN2 decides their cost (the bench measures the top 2 a machine).
"""
from __future__ import annotations

import argparse
import concurrent.futures as CF
import datetime
import hashlib
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

FILE = ROOT / "src/dnfw/load/worst_settings.json"
FORMAT = 1
BLOCKS, HELD_FROM = 12, 4
NOTE, VEL = 60.0, 127
L2_W, DDR_W, MEM_SCALE = 4, 10, 0.95
GRID = (0, 32, 64, 96, 127)
TOP = 3
RANDOM = 24                         # panels drawn at random, beside the defaults and the known dearest
NOTES = (24.0, 36.0, 48.0, 60.0, 72.0, 84.0, 96.0, 108.0)   # the top settings are tried at each
ENC = "ABCDEFGH"


# -- the rift family ---------------------------------------------------------------------------------------------
# JUNCTION asks by its drum (dnfw.rift.asks DRUMS): each drum is its own entry, TYPE held at the drum's option
DRUMS = ("KICK", "SNARE", "HAT", "CLAP", "CYMBAL", "TOM")      # TYPE's options in order (junction.machines CHOICES)


def _engine_of(name: str) -> str:
    return "JUNCTION" if name.startswith("JUNCTION ") else name


def _rift_engine(name: str):
    from dnfw.rift import genie as GN
    return GN.ENGINES[_engine_of(name)]


def rift_machines() -> list[str]:
    from dnfw.rift import genie as GN
    return [m for n in GN.ENGINES for m in ([f"JUNCTION {d}" for d in DRUMS] if n == "JUNCTION" else [n])]


def rift_controls(name: str) -> tuple[list[str], dict[str, int]]:
    """the machine's knobs in page order, and the number of options of those that are choices (a drum: TYPE is not searched)"""
    M = _rift_engine(name).machines
    opts = {c: len(v) for c, v in getattr(M, "CHOICES", {}).items() if len(v) > 1}
    if name != _engine_of(name):
        opts["TYPE"] = 0
    return list(M.CONTROLS), opts


def fixed(name: str) -> dict[str, int]:
    """knobs the search leaves where they are: a JUNCTION drum's TYPE"""
    if name == _engine_of(name):
        return {}
    return {"TYPE": (128 * DRUMS.index(name.split()[1]) + 64) // len(DRUMS)}


def rift_defaults(name: str) -> list[int]:
    from dnfw.rift import bench as B
    return B.panel(_engine_of(name), **fixed(name))


# blocks run and the last block counted as the strike's, by engine (default BLOCKS and block 2)
TIMING: dict[str, tuple[int, int]] = {}


def rift_cost(name: str, knobs: list[int], note: float = NOTE) -> tuple[int, int]:
    """(strike, held) of one fresh voice with KNOBS, in host-model cycles"""
    from dnfw.rift import bench as B
    from dnfw.rift import genie as GN
    import dsp_cost as DC
    name = _engine_of(name)
    d = B.GenieDsp(name, True)
    if name == "SILT":                     # its lines already clear (a voice that has played): else its first note waits 24 blocks for them
        from dnfw.rift.own import CLEAN_BACK
        d.mem.put(d.L.state + GN.ENGINES[name].stride - 4 * CLEAN_BACK, 0xFFFFFFFF)
    counts = [0, 0, 0]
    get, put = d.mem.get, d.mem.put

    def g(a):
        counts[_rift_region(a, DC)] += 1
        return get(a)

    def p(a, v):
        counts[_rift_region(a, DC)] += 1
        put(a, v)

    d.mem.get, d.mem.put = g, p
    ty, rides, ws = GN.ENGINES[name].program.TYPE, B.rides(name), B.words(name, knobs)
    blocks, strike_to = TIMING.get(name, (BLOCKS, 2))
    per = []
    for b in range(blocks):
        counts[:] = [0, 0, 0]
        f = B.Frame()
        f.slot(0, ty, rides, ws, note, b == 1, VEL)
        d.block(f, [0])
        per.append(int(d.steps + MEM_SCALE * (L2_W * counts[1] + DDR_W * counts[2])))
    return max(per[1:strike_to + 1]), max(per[max(HELD_FROM, strike_to + 1):])


def rift_seeds(name: str) -> list[list[int]]:
    """the dearest panels found before (scripts/sharc_rift_step.py LOUD and DRUM_PANELS, rift-lamp.md's searches)"""
    import sharc_rift_step as RS
    if name != _engine_of(name):
        k = RS.drum(name.split()[1])
        controls = rift_controls(name)[0]
        return [[fixed(name).get(c, v) for c, v in zip(controls, k)]]
    return [RS.loud(name)]


# where the loader puts a RIFT unit's areas (rift-lamp.md, "A genie unit", "The tables are in DDR"): 0 the state in L2, 1 the hot
# scratch in L1, 2 the tables (CONST, read in the lamp's record in the store) in DDR, 3 a DDR area. The bench links them at
# 0x9J000000 (genie.AREA_LINK0 + J << 24)
AREA_REGION = {0: 1, 1: 0, 2: 2, 3: 2}


def _rift_region(a: int, DC) -> int:
    a &= 0xFFFFFFFF
    if 0x90000000 <= a < 0x94000000:
        return AREA_REGION[(a >> 24) & 3]
    return DC.region(a)


def rift_code_files(name: str) -> list[pathlib.Path]:
    """the sources a RIFT machine's unit is made from: its package, its faster version, the genie and the bench"""
    base = ROOT / "src/dnfw/rift"
    low = _engine_of(name).lower()
    files = sorted((base / low).rglob("*.py")) + sorted(base.glob(f"{low}_*.py"))
    return files + [base / f for f in ("genie.py", "own.py", "fastlib.py", "bench.py")]


def rift_choices(name: str) -> dict[str, tuple]:
    return dict(getattr(_rift_engine(name).machines, "CHOICES", {}))


# -- the mnm family (2026-12-26, claude/guard7): our Monomachine-style machines and the Machinedrum's, one model or type each --
# The host model of scripts/dsp_cost.py (dnfw.perc.live.Harness, the program's run mode, the text the build assembles):
# cost = instructions + 4 x L2 + 10 x DDR accesses. The controls are listed in the DN2's page order (page 1 A..H, then
# page 2), a knob the search must not move (MODL, ENGN, TYPE, an empty place) as an option count of 0.
#   PLAITS, SOPHIE: page 1 A..G their knobs, H MODL (held at the model). MONOMACHINE (VO-6, SID 6581, the DPROs): page 1
#   A..G, H ENGN (held), page 2 H TUNE. MACHINEDRUM: page 1 A..G its first seven, H TYPE (held), page 2 A..G the track
#   effects (AMD AMF EQF EQG FLTF FLTW FLTQ), H its eighth (dnfw.waverider.pages PAGES). The others (TB303, DRONE, ANALOG2,
#   FM+, JUNO): page 1 A..H, and page 2 A..G where the machine has one (PERC's FX_PARAMS records, as the runner's
#   mnm_words writes DRONE's and JUNO's); page 2 H and page 3 (ANALOG2's WDTH, GLID, GLTY) are not searched.
# 2026-12-29 (2.2.0): every machine the model plays, beside the seven of 12-26. DRUM is not here: its dearest settings are
# sharc_drum_step.py's cost cases (DRUM-<TYPE>-WORST), searched over its two pages there.
MNM_FIRST = {"PLAITS MDAL": ("PLAITS", "MDAL"), "SOPHIE STAK": ("SOPHIE", "STAK"), "SOPHIE KICK": ("SOPHIE", "KICK"),
             "VO-6": ("VO-6", None), "MD TRX-S2": ("MD", "TRX-S2"), "MD EFM-SD": ("MD", "EFM-SD"), "MD EFM-CB": ("MD", "EFM-CB")}
ENGINE_PKG = {"MD": ("md",), "PLAITS": ("engines/plaits",), "SOPHIE": ("engines/sophie",), "TB303": ("engines/tb303",),
              "DRONE": ("engines/drone",), "ANALOG2": ("engines/analog2",), "JUNO": ("engines/juno",)}   # else ("mnm",)


def _mnm_all() -> dict[str, tuple[str, str | None]]:
    """name -> (engine, model or None): MNM_FIRST, then every other model, engine and Machinedrum machine"""
    import dsp_cost as DC
    from dnfw.engines.plaits import plaits as PLT
    from dnfw.md import voice as MDV
    from dnfw.mnm import machines as MM
    out = dict(MNM_FIRST)
    for n in MM.NAMES:
        if n == "PLAITS":
            out.update({f"PLAITS {m}": ("PLAITS", m) for m in PLT.MODELS if m})
        elif n == "SOPHIE":
            out.update({f"SOPHIE {m}": ("SOPHIE", m) for m in DC.VARIANTS["SOPHIE"]()[0]})
        elif n != "DRUM":
            out.setdefault(n, (n, None))
    out.update({f"MD {M.NAME}": ("MD", M.NAME) for M in MDV.MM.MACHINES if f"MD {M.NAME}" not in out})
    return out


class _Lazy(dict):
    """MNM, filled on first use (the model's imports are heavy)"""

    def _fill(self) -> None:
        if not dict.__len__(self):
            self.update(_mnm_all())

    def __getitem__(self, k):
        self._fill()
        return dict.__getitem__(self, k)

    def __iter__(self):
        self._fill()
        return dict.__iter__(self)

    def __len__(self) -> int:
        self._fill()
        return dict.__len__(self)

    def __contains__(self, k) -> bool:
        self._fill()
        return dict.__contains__(self, k)


MNM = _Lazy()
MD_FX_DEFAULT = (0, 64, 64, 64, 0, 127, 0)        # dnfw.perc.live.FX_OFF as knobs: every track effect off
_MNM_READY: list[bool] = []


def _mnm_ready() -> None:
    """dsp_cost's counter on the DSL's run mode, once a process"""
    if not _MNM_READY:
        import dsp_cost as DC
        DC._install()
        _MNM_READY.append(True)


def mnm_machines() -> list[str]:
    return list(MNM)


def _mnm_machine(name: str):
    from dnfw.mnm import machines as MM
    eng = MNM[name][0]
    return MM.MACHINES[MM.NAMES.index(eng)]


def mnm_choices(name: str) -> dict[str, tuple]:
    """the choice knobs' option names (a knob with a step count and no names, PLAITS' TUNE, is not a choice here)"""
    if MNM[name][0] == "MD":
        return {}
    from dnfw.waverider import pages as PG
    return {c: v for c, v in PG._choices(_mnm_machine(name)).items() if isinstance(v, tuple) and len(v) > 1}


def mnm_controls(name: str) -> tuple[list[str], dict[str, int]]:
    eng, model = MNM[name]
    if eng == "MD":
        from dnfw.perc import machines as PMx
        p = list(PMx.PNAMES[model])
        fx = [n for n, _long in PMx.FX_NAMES]
        names = [*p[:7], "TYPE", *fx, p[7]]
    else:
        from dnfw.waverider import pages as PG
        page = list(PG.mnm_pnames(_mnm_machine(name)))[:8]
        names = (page if eng not in _mono() else [*page[:7], "ENGN", *["-"] * 7, page[7]]) + _page2(name)
    names = [n if n not in ("---", "-") else f"-{i}" for i, n in enumerate(names)]
    opts = {c: len(v) for c, v in mnm_choices(name).items()}
    opts.update({c: 0 for c in names if c.startswith("-") or c in ("MODL", "ENGN", "TYPE")})
    return names, opts


def _mono() -> tuple[str, ...]:
    from dnfw.mnm import machines as MM
    return MM.MONO_ENGINES


def _page2(name: str) -> list[str]:
    """(an engine with a page 2, not MONOMACHINE's) its page 2 A..G, then H unsearched"""
    eng = MNM[name][0]
    if eng == "MD" or eng in _mono():
        return []
    from dnfw.waverider import pages as PG
    p2 = list(PG.mnm_pnames(_mnm_machine(name)))[8:15]
    return [*p2, "---"] if any(n != "---" for n in p2) else []


def _md_index(model: str) -> int:
    from dnfw.md import voice as MDV
    return [M.NAME for M in MDV.MM.MACHINES].index(model)


def mnm_defaults(name: str) -> list[int]:
    from dnfw.mnm import machines as MM
    eng, model = MNM[name]
    if eng == "MD":
        from dnfw.md import machines as MD
        d = list(MD.DEFAULTS[model])
        return [*d[:7], 0, *MD_FX_DEFAULT, d[7]]
    d = list(MM.DEFAULTS[eng])
    if eng in _mono():
        return [*d[:7], 0, *[0] * 7, d[7]]
    if eng == "SOPHIE":
        d[0] = 127                          # the bench's panel (make_kits: DRUM/SOPHIE DCAY up)
    if eng in ("SOPHIE", "PLAITS"):
        d[7] = 0                            # MODL: held at the model by the cost (choice_word)
    if _page2(name):
        d += [*list(_mnm_machine(name).DEFAULTS2)[:7], 0]
    return d


def _mnm_setup(name: str, knobs: list[int]):
    """a fresh harness with the track on NAME at KNOBS (the DN2's page order, mnm_controls)"""
    import dsp_cost as DC
    from dnfw.md import core as MDK
    from dnfw.mnm import dpro as MNP
    from dnfw.mnm import machines as MM
    from dnfw.perc import live as PL
    from dnfw.perc import machines as PMx
    h = PL.Harness()
    h.words[h.L.md.C["fill"]] = MDK.Z_N
    h.words.update(MNP.bench_words(h.L.md.mnm))
    eng, model = MNM[name]
    if eng == "MD":
        params = [*knobs[:7], knobs[15]]
        h.set_controls(_md_index(model), [x / 127.0 for x in params], [x / 127.0 for x in knobs[8:15]])
        return h
    k = MM.NAMES.index(eng)
    if eng in _mono():
        h.set_mnm_voice(k, [*knobs[:7], knobs[15]])
        return h
    if eng not in ("PLAITS", "SOPHIE"):
        h.set_mnm_voice(k, list(knobs[:8]))
        from dnfw.perc import live as PLv
        for (_rid, slot, lo, top), x, c in zip(PMx.FX_PARAMS, knobs[8:15], _page2(name)):
            if c != "---":                  # (page 2 A..G on PERC's FX_PARAMS records, as mnm_words writes DRONE's OCT)
                h._half(PMx.frame_offset(slot), PLv.knob_word(x, top, lo))
        return h
    h.set_mnm_voice(k, [*knobs[:7], 0])
    if eng == "PLAITS":
        from dnfw.engines.plaits import plaits as PLT
        slot, w = DC.plaits_word(list(PLT.MODELS).index(model))
    else:
        names, rec, kind = DC.VARIANTS[eng]()
        slot, w = DC.choice_word(rec, len(names), list(names).index(model), kind)
    h._half(PMx.frame_offset(slot), w)
    return h


def mnm_cost(name: str, knobs: list[int], note: float = NOTE) -> tuple[int, int]:
    """(strike, held) of one fresh voice with KNOBS, in host-model cycles (dsp_cost's scale)"""
    import dsp_cost as DC
    _mnm_ready()
    h = _mnm_setup(name, knobs)
    per = []
    for b in range(BLOCKS):
        c = DC._measure(lambda b=b: DC._first_prog(lambda: h.block(note=note, trig=b == 1)))
        per.append(int(DC.est([sum(v[i] for v in c.values()) for i in range(3)])))
    return max(per[1:3]), max(per[HELD_FROM:])


def mnm_seeds(name: str) -> list[list[int]]:
    """every knob of the machine at its top, then at its bottom (the audit's "heaviest": every knob at its top)"""
    controls, opts = mnm_controls(name)
    base = mnm_defaults(name)
    return [[v if opts.get(c) == 0 else x for c, v in zip(controls, base)] for x in (127, 0)]


def mnm_code_files(name: str) -> list[pathlib.Path]:
    base = ROOT / "src/dnfw"
    eng = MNM[name][0]
    pkgs = ENGINE_PKG.get(eng, ("mnm",))
    files = [f for p in pkgs for f in sorted((base / p).rglob("*.py"))]
    if eng not in ("MD", "PLAITS", "SOPHIE", *_mono()) and "mnm" not in pkgs:
        files.append(base / "mnm/machines.py")
    return files + [base / "perc/live.py", base / "perc/program.py", ROOT / "scripts/dsp_cost.py"]


FAMILIES = {"rift": {"machines": rift_machines, "controls": rift_controls, "defaults": rift_defaults, "cost": rift_cost,
                     "code": rift_code_files, "seeds": rift_seeds, "choices": rift_choices,
                     "model": "host bench (dnfw.rift.bench.GenieDsp): instructions + 0.95 x (4 x L2 + 10 x DDR)"},
            "mnm": {"machines": mnm_machines, "controls": mnm_controls, "defaults": mnm_defaults, "cost": mnm_cost,
                    "code": mnm_code_files, "seeds": mnm_seeds, "choices": mnm_choices,
                    "model": "host model (scripts/dsp_cost.py, dnfw.perc.live.Harness run mode): instructions + 4 x L2 + 10 x DDR"}}


# -- the search ---------------------------------------------------------------------------------------------------
def values(n_opt: int | None) -> list[int]:
    """the values a knob is tried at: the grid, and each option's middle for a choice"""
    out = set(GRID)
    if n_opt:
        out |= {(128 * o + 64) // n_opt for o in range(n_opt)}
    return sorted(out)


def search(family: str, name: str) -> dict:
    import random
    F = FAMILIES[family]
    controls, opts = F["controls"](name)
    free = [i for i, c in enumerate(controls) if opts.get(c) != 0]
    seen: dict[tuple[int, ...], tuple[int, int]] = {}

    def cost(k: list[int]) -> tuple[int, int]:
        key = tuple(k)
        if key not in seen:
            seen[key] = F["cost"](name, list(k))
        return seen[key]

    base = F["defaults"](name)
    rng = random.Random(name)
    starts = [base, *F["seeds"](name)]
    for _ in range(RANDOM):                                # panels at random: knobs interact (a stage that needs another on)
        k = list(base)
        for i in free:
            k[i] = rng.choice(values(opts.get(controls[i])))
        starts.append(k)
    for obj in (0, 1):                                     # 0 strike, 1 held
        start_k = max(starts, key=lambda k: cost(k)[obj])
        start = cost(start_k)[obj]
        gains = []
        for i in free:
            best_v, best = start_k[i], start
            for v in values(opts.get(controls[i])):
                k = list(start_k)
                k[i] = v
                if cost(k)[obj] > best:
                    best_v, best = v, cost(k)[obj]
            if best > start:
                gains.append((best - start, i, best_v))
        cur = list(start_k)
        for _gain, i, v in sorted(gains, reverse=True):
            k = list(cur)
            k[i] = v
            if cost(k)[obj] > cost(cur)[obj]:
                cur = k
        for _round in range(2):
            moved = False
            for i in free:
                for v in values(opts.get(controls[i])):
                    k = list(cur)
                    k[i] = v
                    if cost(k)[obj] > cost(cur)[obj]:
                        cur, moved = k, True
            if not moved:
                break

    def entry(k: tuple[int, ...], by: int) -> dict:
        """the setting at the note that makes it dearest"""
        notes = {n: F["cost"](name, list(k), n) for n in NOTES}
        n = max(notes, key=lambda n: (notes[n][by], n == NOTE))
        s, h = notes[n]
        return {"strike": s, "held": h, "note": n, "knobs": panel_of(controls, list(k), F["choices"](name))}

    rows = {}
    for key, i in (("dearest_strike", 0), ("dearest_held", 1)):
        best = sorted(seen, key=lambda k: (seen[k][i], seen[k][1 - i]), reverse=True)[:TOP]
        rows[key] = sorted((entry(k, i) for k in best), key=lambda r: r["strike" if i == 0 else "held"], reverse=True)
    d = cost(base)
    return {"family": family, "model": F["model"], "code": code_hash(F["code"](name)), "settings_tried": len(seen),
            "note": NOTE, "velocity": VEL, "default": {"strike": d[0], "held": d[1], "note": NOTE, "knobs": panel_of(controls, base, F["choices"](name))},
            **rows, "dn2": None}


def panel_of(controls: list[str], knobs: list[int], choices: dict[str, tuple] | None = None) -> list[dict]:
    """each knob as the panel shows it: page (1..), encoder (A..H), name, value 0..127, and a choice's option as its name
    ("shows"; option = value x n >> 7, as the machine reads it)"""
    out = []
    for i, (c, v) in enumerate(zip(controls, knobs)):
        row = {"page": i // 8 + 1, "enc": ENC[i % 8], "knob": c, "value": int(v)}
        names = (choices or {}).get(c, ())
        if len(names) > 1:
            row["shows"] = names[min(int(v) * len(names) >> 7, len(names) - 1)]
        out.append(row)
    return out


def named(e: dict, name: str) -> dict:
    """ENTRY with each choice knob's option name added (an entry found before "shows" existed)"""
    ch = FAMILIES[e["family"]]["choices"](name)

    def again(row: dict) -> dict:
        knobs = [k["value"] for k in row["knobs"]]
        return {**row, "knobs": panel_of([k["knob"] for k in row["knobs"]], knobs, ch)}

    return {**e, "default": again(e["default"]), "dearest_strike": [again(r) for r in e["dearest_strike"]],
            "dearest_held": [again(r) for r in e["dearest_held"]]}


def code_hash(files: list[pathlib.Path]) -> str:
    h = hashlib.sha256()
    for f in files:
        h.update(str(f.relative_to(ROOT)).encode() + b"\0" + f.read_bytes())
    return h.hexdigest()


def _commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown (no git)"


def _one(args: tuple[str, str]) -> tuple[str, dict]:
    family, name = args
    return name, search(family, name)


def cmd_search(a) -> int:
    path = pathlib.Path(a.out)
    doc = json.loads(path.read_text()) if path.is_file() else {"format": FORMAT, "machines": {}}
    names = [n for n in FAMILIES[a.family]["machines"]() if not a.only or n in a.only.split(",")]
    names.sort(key=lambda n: n != "FASCIA")                     # (the longest first: about 50 min alone)
    stamp = {"commit": a.commit or _commit(), "date": datetime.date.today().isoformat()}
    with CF.ProcessPoolExecutor(max_workers=a.jobs) as ex:
        for name, e in ex.map(_one, [(a.family, n) for n in names]):
            was = doc["machines"].get(name, {})                     # (the DN2's numbers hold while the code is the same)
            doc["machines"][name] = {**e, **stamp, "dn2": was.get("dn2") if was.get("code") == e["code"] else None}
            s, h = e["dearest_strike"][0], e["dearest_held"][0]
            print(f"{name:10} default {e['default']['strike']:8,} / {e['default']['held']:8,}   dearest strike {s['strike']:8,}"
                  f"   dearest held {h['held']:8,}   ({e['settings_tried']} settings)", flush=True)
            path.write_text(json.dumps(doc, indent=1) + "\n")
    return 0


def cmd_check(a) -> int:
    doc = json.loads(pathlib.Path(a.file).read_text())
    bad = [f"{name}: its code changed after {e['commit'][:12]} ({e['date']}): search it again"
           for name, e in doc["machines"].items() if code_hash(FAMILIES[e["family"]]["code"](name)) != e["code"]]
    print("\n".join(bad) or f"{len(doc['machines'])} machines: every entry is of the code as it is")
    return 1 if bad else 0


def _knob(k: dict) -> str:
    return f"p{k['page']}{k['enc']} {k['knob']}={k['value']}" + (f" ({k['shows']})" if "shows" in k else "")


def cmd_report(a) -> int:
    """the top N settings of each machine, as the bench sets them: the knobs that differ from the machine's defaults"""
    doc = json.loads(pathlib.Path(a.file).read_text())
    for name, e in doc["machines"].items():
        e = named(e, name)
        base = {k["knob"]: k["value"] for k in e["default"]["knobs"]}
        print(f"## {name}: default strike {e['default']['strike']:,} held {e['default']['held']:,} (note {e['default']['note']:g})")
        for key in ("dearest_strike", "dearest_held"):
            for j, r in enumerate(e[key][:a.top], 1):
                diff = [_knob(k) for k in r["knobs"] if k["value"] != base[k["knob"]]]
                print(f"  {key[8:]} #{j}: strike {r['strike']:,} held {r['held']:,} note {r['note']:g} | "
                      + (", ".join(diff) or "the defaults"))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search")
    s.add_argument("--family", default="rift", choices=sorted(FAMILIES))
    s.add_argument("--only", default="")
    s.add_argument("--jobs", type=int, default=1)
    s.add_argument("--out", default=str(FILE))
    s.add_argument("--commit", default="", help="the tree's commit, where the tree has no git")
    c = sub.add_parser("check")
    c.add_argument("--file", default=str(FILE))
    r = sub.add_parser("report")
    r.add_argument("--file", default=str(FILE))
    r.add_argument("--top", type=int, default=TOP)
    a = ap.parse_args(argv)
    return {"search": cmd_search, "check": cmd_check, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
