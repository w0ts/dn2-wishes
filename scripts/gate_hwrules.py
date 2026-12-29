"""v0.32: the SHARC+ hardware rules no emulator sees, on a build's DSP code.

    python scripts/gate_hwrules.py STOCK.syx BUILD.syx SKILL_DIR

complex-ping's digitone-2-modding-skill (MIT, github.com/complex-ping/digitone-2-modding-skill)
ships `hwrules.py`: hardware-loop shape (the last 11 instructions 48-bit), loop ends, CALL
near a loop's end, branch spacing and the 12-instruction window after a branch, and same-DAG
loads and stores -- rules each of which silenced or crashed a unit once while both emulators
ran the code "fine" (its references/sharc.md). This runs it on every instruction of ours in
the build's section 7 (PERC, the sample machines, the recorder's preview, PING, the stubs)
and around each patch of the stock's code, and reports only what the stock image does not
already have at the same place. Exit 0 and PASS, or 1 and the violations.

SKILL_DIR is a checkout of that repository (its scripts are run from there, never copied).
"""
from __future__ import annotations

import os
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def section7(path: pathlib.Path) -> bytes:
    from dnfw.cli.files import read_image
    from dnfw.firmware.load import load
    return load(read_image(path)).container.find(7).unpack()


def with_runtime(build7: bytes) -> bytes:
    """the build's section 7 plus what the 2.0 loader's boot part copies from the tables at run time (wr_ld at LDR2_DM, the
    L1 part at X_DM, with the zeros after each), so the rules see that code where it runs"""
    from dnfw.image import bootstream as BS
    from dnfw.waverider import dsp, loader, lou
    if "ldrb" not in dsp.objects():
        return build7
    extra = BS.block(loader.LDR2_DM, loader.body_image())
    extra += BS.block(dsp.dm_to_load(loader.X_DM), loader.l1_image() + bytes(4 * loader.L1_TAIL))
    extra += BS.block(lou.POOL_A[0], loader.x2_image())          # 2026-12-19: ldr2 and, after its room, ldrt (they were not checked)
    return BS.insert_before_final(build7, extra)


def stereo_span_in(obj: dict) -> bool:
    """(2.1) the build has the stereo reader's span: not with the engines' lamp (dnfw.sampler.dt2lamp: its unit holds it)"""
    from dnfw.sampler import stereo
    return stereo.SPAN in obj


def ranges() -> list[tuple[int, int, str]]:
    """(sw from, sw to, what) of our code and of a window round each patch of the stock's"""
    from dnfw.waverider import dsp
    obj = dsp.objects()
    out = [(dsp.PERC_SW, dsp.PERC_SW + len(obj["perc"]) // 2, "perc.asm"),
           (dsp.SMP_SW, dsp.SMP_SW + len(obj["smp"]) // 2, "smp.asm"),
           (dsp.PVMIX_SW, dsp.PVMIX_SW + len(dsp.pvmix_object()) // 2, "pvmix.asm"),
           (dsp.PING_SW, dsp.PING_SW + len(obj["ping"]) // 2, "ping.asm"),
           (dsp.TRACKBUF_SW, dsp.TRACKBUF_SW + len(obj["trackbuf"]) // 2, "trackbuf.asm"),
           (dsp.INS_SW, dsp.INS_SW + len(obj["inserts"]) // 2, "inserts.asm"),
           (dsp.POST_SW, dsp.POST_SW + len(obj["inspost"]) // 2, "inspost.asm"),
           (dsp.INSBUS_SW, dsp.INSBUS_SW + len(obj["insbus"]) // 2, "insbus.asm"),
           (dsp.FDN8_SW, dsp.FDN8_SW + len(obj["fdn8"]) // 2, "fdn8.asm"),        # (2026-11-10: also the bus
           (dsp.XDLY_SW, dsp.XDLY_SW + len(obj["xdly"]) // 2, "xdly.asm"),        # inserts' engines)
           (dsp.IDLE_SW, dsp.IDLE_SW + len(obj["idle_load"]) // 2, "idle_load.asm"),
           (dsp.COUNT_SW, dsp.COUNT_SW + len(obj["block_count"]) // 2, "block_count.asm"),
           (dsp.EMARK_SW, dsp.EMARK_SW + len(obj["entry_mark"]) // 2, "entry_mark.asm")]
    if "ldboot" in obj:                          # 2.0 on-demand probe's gate (dnfw.waverider.ldprobe), and mbx.asm which jumps there
        from dnfw.waverider import ldprobe
        out.append((ldprobe.LDB_SW, ldprobe.LDB_SW + len(obj["ldboot"]) // 2, "ldboot.asm"))
        out.append((dsp.MBX_SW, dsp.MBX_SW + len(obj["mbx"]) // 2, "mbx.asm"))
    if "ldrb" in obj:                            # 2.0 loader (dnfw.waverider.loader): its boot part, mbx.asm which jumps there, and
        from dnfw.waverider import loader, lou    # what the boot part copies at run time (with_runtime; the units: M4's gate step)
        out.append((loader.LDR_SW, loader.LDR_SW + len(obj["ldrb"]) // 2, "ldrb.asm"))
        out.append((loader.LDR2_SW, loader.LDR2_SW + len(obj["ldr"]) // 2, "ldr.asm (copied at run time)"))
        out.append((loader.X_SW, loader.X_SW + len(obj["ldrl1"]) // 2, "ldrl1.asm (copied at run time)"))
        for name, at in (("ldr2", lou.POOL_A[0]), ("ldrt", lou.POOL_A[0] + loader.x2_room())):
            sw = dsp.L2_SW + (at - dsp.L2_LOAD) // 2
            out.append((sw, sw + len(loader._obj(name)) // 2, f"{name}.asm (copied at run time)"))
        out.append((dsp.MBX_SW, dsp.MBX_SW + len(obj["mbx"]) // 2, "mbx.asm"))
    for name, sw in (("rift", dsp.RIFT_SW), ("jsend", dsp.JSEND_SW), ("page_slip", dsp.SLIP_SW),   # 2026-12-19: RIFT's walk (2.0), the
                     ("park", dsp.PARK_SW)):     # send inserts' JUMP table and the page word's check were not in this list;
        if name in obj:                          # (2026-12-20) upstream v1.12's park.asm
            out.append((sw, sw + len(obj[name]) // 2, f"{name}.asm"))
    for name, (_at, _span, sw) in dsp.PERC_SPANS.items():   # 2026-11-12 (perc-layout): PERC's event code
        if name in obj:
            out.append((sw, sw + len(obj[name]) // 2, f"{name}.asm"))
    if stereo_span_in(obj):                      # 2026-12-24: smp.asm's second span, the stereo sample reader
        from dnfw.sampler import stereo
        out.append((stereo.code_sw(), stereo.code_sw() + len(obj[stereo.SPAN]) // 2, f"{stereo.SPAN}.asm"))
    if "smpsr" in obj:                           # 2026-12-25: smp.asm's STRETCH
        from dnfw.sampler import stretch
        out.append((stretch.code_sw(), stretch.code_sw() + len(obj[stretch.SPAN]) // 2, f"{stretch.SPAN}.asm"))
    if dsp.CHAIN_ROOM:                           # 2026-12-24: the voice chain (dnfw.voicechain.live) and its two JUMPs, at stock's
        from dnfw.voicechain import design as VD, live as VL, ramps as VR
        sw = 0xB80000 + (VL.CODE - 0x20000000) // 2
        out += [(sw, sw + len(obj["voicechain"]) // 2, "voicechain.asm"),
                (VR.PAN_SW, VD.TAIL_SW + 48, "the voice chain's JUMPs at stock's pan and after it")]
    if "cmp3" in obj:                            # (2.2.0) CMP3's host in L2 (dnfw.cmp3.program host_program), and the master's
        out += [(dsp.CMP3_SW, dsp.CMP3_SW + len(obj["cmp3"]) // 2, "cmp3.asm"),   # CJUMP of the stock compressor it re-points
                (dsp.COMP_SITE_SW - 48, dsp.COMP_SITE_SW + 48, "round the master's CJUMP of the stock compressor (CMP3's site)")]
    if "a2f" in obj:                             # 2026-11-10: the A2 filter machines' pass
        out.append((dsp.A2F_SW, dsp.A2F_SW + len(obj["a2f"]) // 2, "a2f.asm"))
    if "ampsw" in obj:                           # 2026-11-20: AMP ON/OFF's two hooks (dnfw.waverider.ampsw)
        out.append((dsp.AMPSW_SW, dsp.AMPSW_SW + len(obj["ampsw"]) // 2, "ampsw.asm"))
        out += [(sw - 48, sw + 48, f"round {what}") for what, sw in
                (("AMP ON/OFF's hook A (before the AMP loop)", dsp.AMPSW_A_SW),
                 ("AMP ON/OFF's hook B (after VOL's loop)", dsp.AMPSW_B_SW))]
    for name, sw in dsp.f2_objects().items():    # 2026-11-22: FILTER 2 (dnfw.filter2), in L2 below the floor since 11-23
        if name in obj:
            out.append((sw, sw + len(obj[name]) // 2, f"{name}.asm"))
    for name, sw in (("the entry JUMP", dsp.ENTRY_SW), ("the machine lookup's base", dsp.LOOKUP_SITE_SW),
                     ("the idle loop's back edge", dsp.IDLE_SITE_SW), ("the handler's call", dsp.CALL_SITE_SW),
                     ("the driver's call of the mix", dsp.PVMIX_SITE_SW),
                     ("the routing's JUMP to the bus inserts (wr_inbus)", dsp.ROUTE_SITE_SW),
                     ("the routing's instruction wr_inbus returns to", dsp.ROUTE_RESUME_SW),
                     ("the page word's check", dsp.SLIP_SITE_SW)):
        out.append((sw - 48, sw + 48, f"round {name}"))
    for sw, *_ in dsp.fx_patches():              # 2026-11-12 (opt-stock): the stock FX's re-pointed immediates
        out.append((sw - 48, sw + 48, f"round the re-pointed stock FX instruction at {sw:#x}"))
    from dnfw.waverider import stockopt          # 2026-12-25: DN2_STOCKOPT's rewrites of stock code (and their spans), if set
    for p in stockopt.patches():
        out.append((p.sw - 48, p.end + 48, f"round DN2_STOCKOPT's rewrite at {p.sw:#x}"))
    for s in stockopt.spans():
        out.append((s.sw, s.sw + len(s.code) // 2, s.what))
    return out


SITES = {"entry_jump": "the entry JUMP", "idle_jump": "the idle loop's back edge", "lookup_ptr": "the machine lookup's base",
         "pvmix_jump": "the driver's call of the mix", "insbus_jump": "the routing's JUMP to the bus inserts (wr_inbus)",
         "emark_jump": "the handler's call", "slip_jump": "the page word's check", "ampsw_a_jump": "AMP ON/OFF's hook A",
         "ampsw_b_jump": "AMP ON/OFF's hook B"}                     # the patches of the stock's code, checked round their site


def uncovered(names, whats) -> list[str]:
    """2026-12-19: the objects (NAMES) that no range (WHATS) holds: rift.asm was left out for a week and nothing said so"""
    return [n for n in names if not any(w.startswith((f"{n}.asm", f"round {SITES.get(n, chr(0))}")) for w in whats)]


def main(argv=None) -> int:
    argv = argv or sys.argv[1:]
    stock_syx, build_syx, skill = pathlib.Path(argv[0]), pathlib.Path(argv[1]), pathlib.Path(argv[2])
    scripts = skill / "skills" / "digitone-2-modding-skill" / "scripts"
    if not (scripts / "hwrules.py").exists():
        print(f"FAIL: no hwrules.py under {skill} (clone github.com/complex-ping/digitone-2-modding-skill)")
        return 1
    with tempfile.TemporaryDirectory() as ws:
        wsp = pathlib.Path(ws)
        (wsp / "repos").mkdir()
        (wsp / "repos" / "dnfw").symlink_to(ROOT)          # its scripts import dnfw from here
        (wsp / "extracted").mkdir()
        stock7, build7 = section7(stock_syx), with_runtime(section7(build_syx))
        (wsp / "extracted" / "section_7.bin").write_bytes(stock7)
        os.environ["DN2_WORKSPACE"] = ws
        sys.path.insert(0, str(scripts))
        import dn2frame as D                                # noqa: E402  (the skill's)
        import hwrules                                      # noqa: E402
        img, base = D.image_from_sec7(build7), D.image_from_sec7(stock7)
        rs = ranges()
        from dnfw.waverider import dsp
        if missing := uncovered(dsp.objects(), [w for _a, _b, w in rs]):
            print(f"FAIL: no range covers {', '.join(missing)}: add it to ranges()")
            return 1
        bad = hwrules.new_violations(img, base, [(a, b) for a, b, _ in rs])
        n = sum(1 for a, b, _ in rs for i in img.linear(a, end=b, stop_invalid=False) if i.sw < b)
    if bad:
        print(f"FAIL: {len(bad)} hardware-rule violation(s) the stock does not have:")
        for r, a, b, t in bad[:40]:
            print(f"  {r:10s} {a:#08x} {b if isinstance(b, str) else hex(b)}  {t}")
        return 1
    print(f"PASS: {n} instructions in {len(rs)} ranges (ours and round each patch): no hardware-rule "
          f"violation the stock does not have (loop shape and ends, branch spacing, same-DAG)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
