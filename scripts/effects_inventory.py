"""The effects' inventory for their move into the `wishes` lamp (docs/design/dsp-load/plugins.md 10.4, stage 4 effects).

    python scripts/effects_inventory.py OUTDIR      # in the bench container (selas, the MD ROM), from the repository root

Measured from the build's own generators, resolved by selas (nothing written to the tree; run it in a copy anyway):

  pre      the voice inserts of inserts.asm: each type of design.BUILT that is not yet a genie made one as RECT, FLNG and
           FILT are (program.genie_call around its run, as _rect_run is), all at once: each unit's bytes at its DDR place,
           inserts.asm's bytes after, and the base subroutines each unit calls (the DSP services design.ABI_DSP would need);
           plus each type left out of BUILT alone (what the base saves without it: run, values and its other branches)
  post     inspost.asm (CHOR, WIDE, JUNO): the object with each type's run emitted as nothing, and with all three
  a2f      a2f.asm's models (BUILT_MODELS), each left out, and the object with one model only
  objects  every effect object's bytes and L2 place, and dsp.regions() (the gaps around them)

Writes OUTDIR/effects.json and prints the tables. Measuring only: the tree's generated files are not touched.
"""
from __future__ import annotations

import contextlib
import importlib
import json
import pathlib
import sys
import tempfile
import traceback

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "src"))
SHARC = ROOT / "csrc" / "waverider" / "sharc"

import sharc_resolve_jumps as R                                    # (scripts/: selas through m3)
from dnfw.waverider import dsp, loader as LD

# what a generator raises when a type cannot be left out (an assert), or selas refuses the text (SystemExit)
MEASURE_ERRORS = (AssertionError, SystemExit, KeyError, ValueError, RuntimeError, TypeError)
OBJECTS = ("inserts", "u_rect", "u_flng", "u_filt", "inspost", "insbus", "jsend", "fdn8", "xdly", "a2f", "f2", "f2cap")


def _size(text: str, at: int) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        return len(R.resolve(text, at, pathlib.Path(tmp))[1])


def _sub_sizes(text: str, be_offs: list[int], size: int, prefix: str) -> dict[str, int]:
    """each leaf subroutine's bytes (wr_<prefix>_sub_<name>, to the next label of that kind or the genie table)"""
    lab = R.labels(text)
    at = {k: (be_offs[i] if i < len(be_offs) else size) for k, i in lab.items()}
    ends = sorted(v for k, v in at.items() if k.startswith((f"wr_{prefix}_sub_", "wr_in_gtab", f".wr_")) or k == "wr_in_gtab")
    out = {}
    for k, v in at.items():
        if k.startswith(f"wr_{prefix}_sub_"):
            nxt = [e for e in ends if e > v]
            out[k[len(f"wr_{prefix}_sub_"):]] = (nxt[0] if nxt else size) - v
    return out


def pre() -> dict:
    D = importlib.import_module("dnfw.inserts.design")
    P = importlib.import_module("dnfw.inserts.program")
    AD = importlib.import_module("dnfw.engines.analog2.filters.design")
    nxt = dsp.A2F_SW if AD.BUILT_MODELS else dsp.PING_SW
    out: dict = {"built": [D.NAMES[t] for t in D.BUILT], "genie_before": [D.NAMES[t] for t in D.GENIE]}
    base0 = P.program(nxt)
    out["inserts_now"] = _size(base0, dsp.INS_SW)
    # each type left out alone (what the base saves)
    loo = {}
    full = tuple(D.BUILT)
    for t in full:
        if t in D.GENIE:
            continue
        D.BUILT = tuple(x for x in full if x != t)
        try:
            loo[D.NAMES[t]] = out["inserts_now"] - _size(P.program(nxt), dsp.INS_SW)
        except MEASURE_ERRORS as e:
            loo[D.NAMES[t]] = f"error: {e!r}"[:200]
        finally:
            D.BUILT = full
    out["leave_one_out"] = loo
    # every voice type a genie
    movers = [t for t in full if t not in D.GENIE]
    fns = {D.FUZZ: "fuzz", D.TAPE: "tape", D.FOLD: "fold", D.HARM: "harm", D.SUB: "sub", D.DIST: "dist",
           D.GATER: "gater", D.RING: "ring"}
    orig = {t: getattr(P, fns[t]) for t in movers}
    dist0 = P.dist
    saved = (D.GENIE, LD.INS_UNITS, D.ABI_DSP, LD.COUNT, P._rect_run, P._via_abi)
    calls: dict[str, set] = {}
    cur: list[str] = []

    @contextlib.contextmanager
    def via_rec(p):
        def via(name: str) -> str:
            calls.setdefault(cur[-1] if cur else "RECT FLNG FILT", set()).add(name)
            return P.abi_label(name) if name in D.ABI_DSP else f"wr_in_sub_{name}"
        was, p.call_via = p.call_via, via
        try:
            yield
        finally:
            p.call_via = was

    def wrap(t):
        name = D.NAMES[t]

        def fn(p):
            def body():
                cur.append(name)
                try:
                    orig[t](p)
                finally:
                    cur.pop()
            P.genie_call(p, t, "run", body)
        return fn

    def rect_run(p):
        def body():
            cur.append("RECT")
            try:
                dist0(p)
            finally:
                cur.pop()
        P.genie_call(p, D.RECT, "run", body)
    try:
        D.GENIE = tuple(D.GENIE) + tuple(movers)
        LD.INS_UNITS = tuple(D.NAMES[y] for y in D.GENIE)
        LD.COUNT = False                                           # (the DN2 readout's run counts: 8 at most)
        for t in movers:
            setattr(P, fns[t], wrap(t))
        P._rect_run = rect_run
        P._via_abi = via_rec
        P.program(nxt)                                             # pass 1: which services the units call
        need = sorted(set().union(*calls.values()) - set(D.ABI_DSP)) if calls else []
        D.ABI_DSP = tuple(D.ABI_DSP) + tuple(need)
        calls.clear()
        P._via_abi = saved[5]
        text = P.program(nxt)
        spans = dict(P._SPANS)
        sws = {LD.span_name(n): LD.ddr_sw(LD.unit_place(len(LD.UNITS) + i)) for i, n in enumerate(LD.INS_UNITS)}
        with tempfile.TemporaryDirectory() as tmp:
            many = R.resolve_many({"inserts": (text, dsp.INS_SW), **{n: (spans[n], sws[n]) for n in spans}},
                                  pathlib.Path(tmp))
        rtext, be, offs = many["inserts"]
        out["inserts_after"] = len(be)
        out["units"] = {n: len(many[n][1]) for n in spans}
        out["abi_new"] = list(need)
        out["subs"] = _sub_sizes(rtext, offs, len(be), "in")
        # pass 3 (the services per unit): emitted again with the recorder, nothing resolved
        P._via_abi = via_rec
        P.program(nxt)
        out["unit_calls"] = {k: sorted(v) for k, v in calls.items()}
    finally:
        D.GENIE, LD.INS_UNITS, D.ABI_DSP, LD.COUNT, P._rect_run, P._via_abi = saved
        for t in movers:
            setattr(P, fns[t], orig[t])
    return out


def post() -> dict:
    POST = importlib.import_module("dnfw.inserts.post")
    full = _size(POST.program(), dsp.POST_SW)
    out: dict = {"full": full, "without": {}}
    names = {"WIDE": "wide", "CHOR": "chor", "JUNO": "juno_body"}

    def none_for(fn_name):
        if fn_name == "juno_body":
            return lambda p: p.place(f"wr_{p.prefix}_{POST.JUNO_ENTRY}")
        return lambda p: None
    keep = {k: getattr(POST, v) for k, v in names.items()}
    try:
        for k, v in names.items():
            setattr(POST, v, none_for(v))
            try:
                out["without"][k] = full - _size(POST.program(), dsp.POST_SW)
            except MEASURE_ERRORS as e:
                out["without"][k] = f"error: {e!r}"[:200]
            setattr(POST, v, keep[k])
        for v in names.values():
            setattr(POST, v, none_for(v))
        try:
            out["none"] = _size(POST.program(), dsp.POST_SW)
        except MEASURE_ERRORS as e:
            out["none"] = f"error: {e!r}"[:200]
    finally:
        for k, v in names.items():
            setattr(POST, v, keep[k])
    return out


def a2f() -> dict:
    AD = importlib.import_module("dnfw.engines.analog2.filters.design")
    AP = importlib.import_module("dnfw.engines.analog2.filters.program")
    F2 = importlib.import_module("dnfw.filter2.design")
    nxt = F2.CAP_SW if F2.BUILT else dsp.PING_SW
    full_set = tuple(AD.BUILT_MODELS)
    full = _size(AP.program(nxt), dsp.A2F_SW)
    out: dict = {"full": full, "without": {}, "only": {}}
    for m in full_set:
        try:
            out["without"][m] = full - _size(AP.program(nxt, models=tuple(x for x in full_set if x != m)), dsp.A2F_SW)
        except MEASURE_ERRORS as e:
            out["without"][m] = f"error: {e!r}"[:200]
        try:
            out["only"][m] = _size(AP.program(nxt, models=(m,)), dsp.A2F_SW)
        except MEASURE_ERRORS as e:
            out["only"][m] = f"error: {e!r}"[:200]
    return out


def objects() -> dict:
    out = {}
    for n in OBJECTS:
        f = SHARC / f"{n}.json"
        if f.exists():
            s = json.loads(f.read_text(encoding="utf-8"))
            sw = s["load_sw"] if isinstance(s["load_sw"], int) else int(s["load_sw"], 0)
            out[n] = {"bytes": len(bytes.fromhex(s["object_parcels_be"])), "sw": sw,
                      "dm": (0x20000000 + 2 * (sw - 0xB80000)) if sw >= 0xB80000 else None}
    regs = []
    for r in dsp.regions():
        lo, hi = r[1], r[2]
        if 0x20000000 <= lo < 0x20100000:
            regs.append({"what": r[0], "lo": lo, "hi": hi, "bytes": hi - lo, "in": r[3] if len(r) > 3 else ""})
    return {"objects": out, "l2_regions": sorted(regs, key=lambda x: x["lo"])}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    outdir = pathlib.Path(argv[0])
    outdir.mkdir(parents=True, exist_ok=True)
    inv: dict = {}
    for name, fn in (("objects", objects), ("pre", pre), ("post", post), ("a2f", a2f)):
        try:
            inv[name] = fn()
        except MEASURE_ERRORS:
            inv[name] = {"error": traceback.format_exc()[-2000:]}
        print(f"== {name}")
        print(json.dumps(inv[name], indent=1, default=sorted)[:6000])
        (outdir / "effects.json").write_text(json.dumps(inv, indent=1, default=sorted) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
