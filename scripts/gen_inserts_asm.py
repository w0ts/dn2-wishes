"""Write the inserts' SHARC source, csrc/waverider/sharc/inserts.asm (docs/design/effects/inserts.md).

    python scripts/gen_inserts_asm.py [--no-resolve]

The program is `dnfw.inserts.program.program`: the same calls that, run in Python, are the
model held bit for bit to dnfw.inserts.ref (test/test_inserts.py), and that the SHARC runner holds
the assembled code to (scripts/sharc_waverider_m5.py, step inserts). This writes its assembly
text, then fills in every branch target with selas's own layout at its L2 load address
(scripts/sharc_resolve_jumps.py), unless --no-resolve. Assemble it with
`scripts/gen_waverider_sharc.py --assemble`.
"""

from __future__ import annotations

import argparse
import importlib
import pathlib
import re
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

P = importlib.import_module("dnfw.inserts.program")
dsp = importlib.import_module("dnfw.waverider.dsp")

OUT = ROOT / "csrc" / "waverider" / "sharc" / "inserts.asm"
POST = importlib.import_module("dnfw.inserts.post")
OUT_POST = ROOT / "csrc" / "waverider" / "sharc" / "inspost.asm"
BUS = importlib.import_module("dnfw.inserts.bus")
OUT_BUS = ROOT / "csrc" / "waverider" / "sharc" / "insbus.asm"
JSEND = importlib.import_module("dnfw.inserts.jsend")
OUT_JSEND = ROOT / "csrc" / "waverider" / "sharc" / "jsend.asm"


BE: dict = {}                                   # (stage 4) each resolved object's parcels, by its output path


def _juno_built(done: dict) -> list | None:
    """(2.0 stage 4) JUNO a genie: its inspost.asm genie table entry's words as built (jsend plays stock while they are)"""
    D = importlib.import_module("dnfw.inserts.design")
    if D.JUNO not in D.POST_GENIE:
        return None
    LD = importlib.import_module("dnfw.waverider.loader")
    sw = label_sw(*done[OUT_POST], f"wr_ip_{POST.JUNO_ENTRY}")
    return LD.entry_words(BE[OUT_POST], done[OUT_POST][2], sw)


def _bus_built() -> dict:
    """(2.0 stage 4 family 6) FDN8's and XDLY's genie table entries' words as built (the bus pass runs no engine while they
    are): their hosts' texts resolved here, whatever is on disk (scripts/gen_fdn8_asm.py, gen_xdly_asm.py write them)"""
    LD = importlib.import_module("dnfw.waverider.loader")
    R = importlib.import_module("sharc_resolve_jumps")
    out = {}
    for name in LD.BUS_UNITS:
        host = name.lower()
        at = LD.host_sw(host)
        with tempfile.TemporaryDirectory() as tmp:
            text, be, offs = R.resolve(importlib.import_module(f"dnfw.{host}.program").host_program(), at, pathlib.Path(tmp))
        out[name] = LD.entry_words(be, at, label_sw(text, offs, at, LD.gtab_label(name, "run")))
    return out


def label_sw(text: str, offs: list, at: int, label: str) -> int:
    """the sw address of LABEL in a resolved TEXT (OFFS: its instructions' byte offsets, AT: its load sw), checked
    against every resolved jump to it in TEXT"""
    k, where = 0, None
    for ln in text.splitlines():
        s = ln.strip()
        if s == f"{label}.:":
            where = k
        elif ln.startswith("      ") and s and not s.startswith(("//", ".")) and ";" in s:
            k += 1
    assert k == len(offs) and where is not None, (label, k, len(offs))
    sw = at + offs[where] // 2
    for m in re.finditer(r"JUMP (0x[0-9a-f]+);\s*// -> " + re.escape(label) + r"\.", text):
        assert int(m.group(1), 16) == sw, (label, m.group(0), hex(sw))
    return sw


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-resolve", action="store_true")
    a = ap.parse_args(argv)
    from dnfw.engines.analog2.filters import design as AD, program as AP     # 2026-11-10: wr_ins -> wr_a2f -> PING
    # 2026-11-21 (DSP room): jsend enters inspost's one JUNO copy (dnfw.inserts.post.juno_call), so its text is made
    # once inspost is resolved (a callable job: the resolved texts so far -> its text)
    jobs = [(P.program(dsp.A2F_SW if AD.BUILT_MODELS else dsp.PING_SW), dsp.INS_SW, OUT),
            (POST.program(), dsp.POST_SW, OUT_POST),
            (BUS.program(built=None if a.no_resolve else _bus_built()), dsp.INSBUS_SW, OUT_BUS),
            (lambda done: JSEND.program(juno_sw=label_sw(*done[OUT_POST], f"wr_ip_{POST.JUNO_ENTRY}"),
                                        juno_built=_juno_built(done)),
             dsp.JSEND_SW, OUT_JSEND)]
    A2F_OUT = ROOT / "csrc" / "waverider" / "sharc" / "a2f.asm"
    # 2026-11-22: FILTER 2 (dnfw.filter2): a2f -> wr_f2cap -> PING; wr_f2 (from ampsw's hook A) runs a2f.asm's one copy of
    # the A2 models (wr_a2f_half), so its text is made once a2f.asm is resolved
    F2 = importlib.import_module("dnfw.filter2.design")
    FP2 = importlib.import_module("dnfw.filter2.program")
    F2L = importlib.import_module("dnfw.filter2.sides")
    F2R = F2L.right()                           # a stereo voice's right side (None: no stereo samples in the build)
    F2CAP_OUT = ROOT / "csrc" / "waverider" / "sharc" / "f2cap.asm"
    F2_OUT = ROOT / "csrc" / "waverider" / "sharc" / "f2.asm"
    f2_on = F2.BUILT and bool(AD.BUILT_MODELS)
    if AD.BUILT_MODELS:
        jobs.append((AP.program(F2.CAP_SW if f2_on else dsp.PING_SW), dsp.A2F_SW, A2F_OUT))
    elif A2F_OUT.exists():
        A2F_OUT.unlink()
    if f2_on:
        jobs.append((FP2.cap_program(dsp.PING_SW, right=F2R), F2.CAP_SW, F2CAP_OUT))
        if F2.GENIE:                            # (stage 4 family 5) f2.asm the host; the pass a unit (below)
            jobs.append((FP2.host_program(right=F2R), F2.F2_SW, F2_OUT))
        else:
            jobs.append((lambda done: FP2.program(label_sw(*done[A2F_OUT], AP.SLOT)), F2.F2_SW, F2_OUT))
    else:
        for out in (F2CAP_OUT, F2_OUT):
            if out.exists():
                out.unlink()
    # (2.0 stage 3) the insert genies' units (dnfw.waverider.loader INS_UNITS): emitted with inserts.asm, each resolved at its
    # place in DDR's VISA window together with it (their leaf calls go to its subroutines, its genie table to them)
    LD = importlib.import_module("dnfw.waverider.loader")
    unit_texts = {n: txt for n, txt in P._SPANS.items()}
    post_texts = {n: txt for n, txt in POST._SPANS.items()}     # (stage 4) the post pass's genies, resolved with inspost.asm
    unit_sws = {s: sw for s, sw in LD.ins_unit_spans().items() if s not in LD.bus_unit_spans()}   # (family 6: their own)
    if set(unit_texts) | set(post_texts) != set(unit_sws):
        raise SystemExit(f"insert genie spans {sorted(unit_texts)} are not loader.INS_UNITS' {sorted(unit_sws)}")
    # (stage 4 family 4) the A2 filter models' units (loader.FILT_UNITS), emitted with a2f.asm and resolved with it
    filt_texts = dict(AP._UNITS) if AD.BUILT_MODELS else {}
    unit_sws = {**unit_sws, **LD.filt_unit_spans()}
    if set(filt_texts) != set(LD.filt_unit_spans()):
        raise SystemExit(f"A2 model spans {sorted(filt_texts)} are not loader.FILT_UNITS' {sorted(LD.filt_unit_spans())}")
    done: dict = {}
    for text, at, out in jobs:
        if callable(text):
            if a.no_resolve:
                raise SystemExit("jsend.asm and f2.asm need inspost.asm and a2f.asm resolved: run without --no-resolve")
            text = text(done)
        if not a.no_resolve:
            R = importlib.import_module("sharc_resolve_jumps")      # (selas)
            with tempfile.TemporaryDirectory() as tmp:
                own = (unit_texts if out == OUT else post_texts if out == OUT_POST else filt_texts if out == A2F_OUT
                       else {})
                if own:
                    key = "inserts" if out == OUT else "inspost" if out == OUT_POST else "a2f"
                    many = R.resolve_many({key: (text, at), **{n: (own[n], unit_sws[n]) for n in own}},
                                          pathlib.Path(tmp))
                    text, be, offs = many[key]
                    for n in own:
                        own[n] = many[n][0]
                        print(f"{n}: resolved at sw {unit_sws[n]:#x}: {len(many[n][2])} instructions, {len(many[n][1])} bytes")
                else:
                    text, be, offs = R.resolve(text, at, pathlib.Path(tmp))
            print(f"resolved at sw {at:#x}: {len(offs)} instructions, {len(be)} bytes")
            done[out] = (text, offs, at)
            BE[out] = be
        out.write_text(text, encoding="utf-8", newline="\n")
        n = sum(1 for ln in text.splitlines() if ln.startswith("      ") and not ln.strip().startswith("//"))
        print(f"wrote {out.relative_to(ROOT)}: {n} instructions")
    # (stage 4 family 5) FILTER 2's unit: made once a2f.asm (its slot work) and f2.asm (its way back) are resolved, resolved
    # alone at its link place
    f2_texts = {}
    if f2_on and F2.GENIE:
        if a.no_resolve:
            raise SystemExit("u_filter2.asm needs a2f.asm and f2.asm resolved: run without --no-resolve")
        R = importlib.import_module("sharc_resolve_jumps")
        (span, at), = LD.f2_unit_spans().items()
        text = FP2.unit_program(label_sw(*done[A2F_OUT], AP.SLOT), label_sw(*done[F2_OUT], FP2.GNONE), right=F2R, twos=F2L.twos(),
                                half_sw=label_sw(*done[A2F_OUT], AP.HALF) if F2L.twos() else None)
        with tempfile.TemporaryDirectory() as tmp:
            text, be, offs = R.resolve(text, at, pathlib.Path(tmp))
        print(f"{span}: resolved at sw {at:#x}: {len(offs)} instructions, {len(be)} bytes")
        f2_texts[span] = text
    for n, text in {**unit_texts, **post_texts, **filt_texts, **f2_texts}.items():
        out = OUT.with_name(f"{n}.asm")
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {out.relative_to(ROOT)} (a genie's unit)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
