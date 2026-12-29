"""Package Waverider's SHARC objects for `dnfw.waverider.dsp` (Milestone 5).

    python scripts/gen_waverider_sharc.py [--assemble]

`dnfw.waverider.dsp` applies committed objects, never an assembler, so the mod runs
anywhere. This writes `src/dnfw/waverider/sharc_code.json` from:

- every object under `csrc/waverider/sharc/` the build ships (PERC, the filters, the
  machines, the stubs) -- each (re)written from its `.asm` with selas when `--assemble`;
- the entry `JUMP 0x180200;`, one selas-assembled instruction (`--assemble`), or
  the previous `sharc_code.json`'s copy.

Each object carries its source's sha256 (LF-normalised), and without `--assemble` a
source that no longer matches its committed object is refused, as the Milestone 3/4
gates do. selache (GPL-3.0) is a tool here; nothing of it is copied.
"""

from __future__ import annotations

import argparse
import importlib
import hashlib
import json
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw import switches  # noqa: E402
from dnfw.sampler import dt2lamp, stereo, stretch  # noqa: E402
from dnfw.waverider import dsp  # noqa: E402

SHARC = ROOT / "csrc" / "waverider" / "sharc"
TOOLCHAIN = "selache selas -proc ADSP-21569 (js216/selache 2b26d3b, GPL-3.0, WSL)"
ENTRY_LINE = f"JUMP {dsp.COUNT_SW:#x};"           # the block counter, which goes on to PERC
IDLE_LINE = f"JUMP {dsp.IDLE_SW:#x};"
EMARK_LINE = f"JUMP {dsp.EMARK_SW:#x};"
SLIP_LINE = f"IF NOT SZ JUMP {dsp.SLIP_SW:#x};"   # v1.06 (audit F28): the audio task's skip, via the page flip
LOOKUP_LINE = f"I5 = {dsp.LOOKUP16_DM:#x};"
INSBUS_LINE = f"JUMP {dsp.INSBUS_SW:#x};"         # 2026-11-11: the routing, after its per-track loop (the bus inserts)
AMPSW_B_LINE = f"JUMP {dsp.AMPSW_SW:#x};"       # 2026-11-20: AMP ON/OFF's hooks (dnfw.waverider.ampsw): B the object's
                                                # start, A at its label wr_asw_a (ampsw_a_line)


def ampsw_a_line(spec: dict) -> str:
    """the JUMP to hook A: its label's place in the assembled object"""
    import sharc_resolve_jumps as R  # noqa: PLC0415
    k = R.labels((ROOT / spec["source"]).read_text(encoding="utf-8"))["wr_asw_a"]
    return f"JUMP {dsp.AMPSW_SW + spec['instruction_offsets'][k] // 2:#x};"
PVMIX_LINE = f"JUMP {dsp.PVMIX_SW:#x};"           # v0.25: the driver's call of 0x1c9d3f, via the preview        # the machine lookup's base (v0.13)


def sha(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def committed(name: str) -> dict:
    src, obj = SHARC / f"{name}.asm", SHARC / f"{name}.json"
    spec = json.loads(obj.read_text(encoding="utf-8"))
    if spec["source_sha256"] != sha(src):
        raise SystemExit(f"{obj.name} is stale for {src.name}: rerun with --assemble")
    return spec


def assemble(name: str, load_sw: int, work: pathlib.Path) -> dict:
    import sharc_waverider_m3 as m3  # noqa: PLC0415  (needs WSL only when assembling)
    src = SHARC / f"{name}.asm"
    be, offsets = m3._selas(src, work)
    spec = {"source": src.relative_to(ROOT).as_posix(), "source_sha256": sha(src),
            "toolchain": TOOLCHAIN, "section": "seg_pmco", "load_sw": hex(load_sw),
            "object_parcels_be": be.hex(), "instruction_offsets": offsets}
    (SHARC / f"{name}.json").write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8",
                                        newline="\n")
    return spec


def one_jump(line: str, at_sw: int, work: pathlib.Path) -> dict:
    import sharc_waverider_m3 as m3  # noqa: PLC0415
    be, _ = m3._selas_line(line, work)
    return {"source": line, "toolchain": TOOLCHAIN, "at_sw": hex(at_sw), "object_parcels_be": be.hex()}


def _f2_built() -> bool:
    """FILTER 2 (dnfw.filter2) is in this build: its two objects, f2cap and f2"""
    return _a2f_built() and importlib.import_module("dnfw.filter2.design").BUILT


def _a2f_built() -> bool:
    """the A2 filter machines' pass is in this build (dnfw.engines.analog2.filters.design, the builder's choice)"""
    return bool(importlib.import_module("dnfw.engines.analog2.filters.design").BUILT_MODELS)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--assemble", action="store_true")
    a = ap.parse_args(argv)
    old = json.loads(dsp.CODE.read_text(encoding="utf-8")) if dsp.CODE.exists() else {}
    with tempfile.TemporaryDirectory() as tmp:
        work = pathlib.Path(tmp)
        if a.assemble:
            perc = assemble("perc", dsp.PERC_SW, work)
            spans = {n: assemble(n, sw, work) for n, (_a, _s, sw) in dsp.PERC_SPANS.items()}   # perc-layout
            smp = assemble("smp", dsp.SMP_SW, work)
            if not dt2lamp.on():                                 # (2.1: with the engines' lamp, both are its unit's)
                if stereo.on():                                  # 2026-12-24: smp.asm's second span
                    assemble(stereo.SPAN, stereo.code_sw(), work)
                assemble(stretch.SPAN, stretch.code_sw(), work)  # 2026-12-25: STRETCH, its own span
            idle = assemble("idle_load", dsp.IDLE_SW, work)
            count = assemble("block_count", dsp.COUNT_SW, work)
            emark = assemble("entry_mark", dsp.EMARK_SW, work)
            slip = assemble("page_slip", dsp.SLIP_SW, work)
            sjump = one_jump(SLIP_LINE, dsp.SLIP_SITE_SW, work)
            ping = assemble("ping", dsp.PING_SW, work)
            trackbuf = assemble("trackbuf", dsp.TRACKBUF_SW, work)
            pvmix = assemble("pvmix", dsp.PVMIX_SW, work)
            fdn8 = assemble("fdn8", dsp.FDN8_SW, work)
            xdly = assemble("xdly", dsp.XDLY_SW, work)
            cmp3 = assemble("cmp3", dsp.CMP3_SW, work) if (SHARC / "cmp3.asm").exists() else None   # (2.2.0) CMP3's host
            inserts = assemble("inserts", dsp.INS_SW, work)
            inspost = assemble("inspost", dsp.POST_SW, work)
            insbus = assemble("insbus", dsp.INSBUS_SW, work)
            jsend = assemble("jsend", dsp.JSEND_SW, work)
            rift = assemble("rift", dsp.RIFT_SW, work)       # 2.0: the RIFT walk (scripts/gen_smp_asm.py writes it)
            a2f = assemble("a2f", dsp.A2F_SW, work) if _a2f_built() else None
            f2s = {n: assemble(n, sw, work) for n, sw in dsp.f2_objects().items()} if _f2_built() else {}
            pjump = one_jump(PVMIX_LINE, dsp.PVMIX_SITE_SW, work)
            park = assemble("park", dsp.PARK_SW, work) if switches.on("DN2_PARK") else None   # upstream v1.12 (scripts/gen_park_asm.py writes its source)
            ejump = one_jump(EMARK_LINE, dsp.CALL_SITE_SW, work)
            lptr = one_jump(LOOKUP_LINE, dsp.LOOKUP_SITE_SW, work)
            jump = one_jump(ENTRY_LINE, dsp.ENTRY_SW, work)
            ijump = one_jump(IDLE_LINE, dsp.IDLE_SITE_SW, work)
            bjump = one_jump(INSBUS_LINE, dsp.ROUTE_SITE_SW, work)
            ampsw = assemble("ampsw", dsp.AMPSW_SW, work)
            mbx = assemble("mbx", dsp.MBX_SW, work)         # 2026-11-28: the debug monitor's DSP mailbox (scripts/gen_mbx.py writes its source)
            ajump = one_jump(ampsw_a_line(ampsw), dsp.AMPSW_A_SW, work)
            bjump2 = one_jump(AMPSW_B_LINE, dsp.AMPSW_B_SW, work)
        else:
            perc = committed("perc")
            spans = {n: committed(n) for n in dsp.PERC_SPANS}
            smp = committed("smp")
            idle = committed("idle_load")
            count = committed("block_count")
            emark = committed("entry_mark")
            slip = committed("page_slip")
            sjump = old["slip_jump"]
            ping = committed("ping")
            trackbuf = committed("trackbuf")
            pvmix = committed("pvmix")
            fdn8 = committed("fdn8")
            xdly = committed("xdly")
            cmp3 = committed("cmp3") if "cmp3" in old else None
            inserts = committed("inserts")
            inspost = committed("inspost")
            insbus = committed("insbus")
            jsend = committed("jsend")
            rift = committed("rift")
            a2f = committed("a2f") if _a2f_built() else None
            f2s = {n: committed(n) for n in dsp.f2_objects()} if _f2_built() else {}
            pjump = old["pvmix_jump"]
            park = committed("park") if switches.on("DN2_PARK") else None
            ejump = old["emark_jump"]
            lptr = old["lookup_ptr"]
            if "entry_jump" not in old or "idle_jump" not in old:
                raise SystemExit("no entry or idle JUMP committed yet: run with --assemble")
            jump, ijump = old["entry_jump"], old["idle_jump"]
            if "insbus_jump" not in old:
                raise SystemExit("no bus pass JUMP committed yet: run with --assemble")
            bjump = old["insbus_jump"]
            ampsw = committed("ampsw")
            mbx = committed("mbx")
            if "ampsw_a_jump" not in old:
                raise SystemExit("no AMP ON/OFF JUMPs committed yet: run with --assemble")
            ajump, bjump2 = old["ampsw_a_jump"], old["ampsw_b_jump"]
    spec = {"note": "generated by scripts/gen_waverider_sharc.py; do not edit",
            "perc": {k: v for k, v in perc.items() if k != "instruction_offsets"},
            **{n: {k: v for k, v in sp.items() if k != "instruction_offsets"} for n, sp in spans.items()},
            "smp": {k: v for k, v in smp.items() if k != "instruction_offsets"},
            "entry_jump": jump,
            "idle_load": {k: v for k, v in idle.items() if k != "instruction_offsets"},
            "idle_jump": ijump,
            "block_count": {k: v for k, v in count.items() if k != "instruction_offsets"},
            "entry_mark": {k: v for k, v in emark.items() if k != "instruction_offsets"},
            "emark_jump": ejump,
            "page_slip": {k: v for k, v in slip.items() if k != "instruction_offsets"},
            "slip_jump": sjump,
            "lookup_ptr": lptr,
            "ping": {k: v for k, v in ping.items() if k != "instruction_offsets"},
            "trackbuf": {k: v for k, v in trackbuf.items() if k != "instruction_offsets"},
            "pvmix": {k: v for k, v in pvmix.items() if k != "instruction_offsets"},
            "pvmix_jump": pjump,
            "fdn8": {k: v for k, v in fdn8.items() if k != "instruction_offsets"},
            "xdly": {k: v for k, v in xdly.items() if k != "instruction_offsets"},
            **({"cmp3": {k: v for k, v in cmp3.items() if k != "instruction_offsets"}} if cmp3 else {}),
            "inserts": {k: v for k, v in inserts.items() if k != "instruction_offsets"},
            "inspost": {k: v for k, v in inspost.items() if k != "instruction_offsets"},
            "insbus": {k: v for k, v in insbus.items() if k != "instruction_offsets"},
            "insbus_jump": bjump,
            "jsend": {k: v for k, v in jsend.items() if k != "instruction_offsets"},
            "rift": {k: v for k, v in rift.items() if k != "instruction_offsets"},
            "ampsw": {k: v for k, v in ampsw.items() if k != "instruction_offsets"},
            "mbx": {k: v for k, v in mbx.items() if k != "instruction_offsets"},
            "ampsw_a_jump": ajump, "ampsw_b_jump": bjump2}
    if park is not None:                                 # upstream v1.12 (audit F48)
        spec["park"] = {k: v for k, v in park.items() if k != "instruction_offsets"}
    if a2f is not None:                                  # 2026-11-09: the A2 filter machines' pass (dnfw.engines.analog2.filters)
        spec["a2f"] = {k: v for k, v in a2f.items() if k != "instruction_offsets"}
    for n, sp in f2s.items():                            # 2026-11-22: FILTER 2 (dnfw.filter2)
        spec[n] = {k: v for k, v in sp.items() if k != "instruction_offsets"}
    if importlib.import_module("dnfw.voicechain.live").chain_on():  # (scripts/gen_voicechain.py assembles it)
        spec["voicechain"] = {k: v for k, v in committed("voicechain").items() if k != "instruction_offsets"}
    if not dt2lamp.on():                                 # (2.1) with the engines' lamp, both spans are its unit's
        spec[stretch.SPAN] = {k: v for k, v in committed(stretch.SPAN).items() if k != "instruction_offsets"}
        if stereo.on():
            spec[stereo.SPAN] = {k: v for k, v in committed(stereo.SPAN).items() if k != "instruction_offsets"}
    if importlib.import_module("dnfw.waverider.ldprobe").ENABLED:   # 2.0 on-demand probe's gate (scripts/gen_ldprobe.py assembles it)
        spec["ldboot"] = {k: v for k, v in committed("ldboot").items() if k != "instruction_offsets"}
    if importlib.import_module("dnfw.waverider.loader").ENABLED:   # 2.0 loader, stage 2 (scripts/gen_loader.py assembles it;
        for n in ("ldrb", "ldr", "ldrl1"):                         # ldr, ldrl1 and the units ship in the tables, never the stream;
            if n == "ldrb" and not (SHARC / "ldrb.json").exists():  # ldrb is assembled last, after the tables settle: its
                continue                                           # first run's earlier passes have none (dsp.section7 needs it)
            spec[n] = {k: v for k, v in committed(n).items() if k != "instruction_offsets"}
    dsp.CODE.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {dsp.CODE.relative_to(ROOT)}: perc {len(perc['object_parcels_be']) // 2} B, "
          + "".join(f"{n} {len(sp['object_parcels_be']) // 2} B, " for n, sp in spans.items()) + f"ping {len(ping['object_parcels_be']) // 2} B, entry {len(jump['object_parcels_be']) // 2} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
