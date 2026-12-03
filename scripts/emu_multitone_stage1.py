"""Multitone stage 1 (docs/design/multitone/multiboot.md 1.6, 1.7): two measurements on stock 1.12 booted from MAIN OS's
entry in the ColdFire emulator (digikit emu.dspboot, the syx as flash; the bootstrap is not run).

    bench_ns112.sh TREE python scripts/emu_multitone_stage1.py STOCK.syx [--limit N] [--json OUT]

U5 (the thin host's part of a chain boot): instruction counts from MAIN OS's entry to the eMMC driver's set-up
(0x4012be52) and to the eMMC-ready decision point (0x400cf0f2), with the stock early DSP upload's span (the
uploader 0x400cf4b0 entered from 0x400cf086, returned to 0x400cf08c) counted apart: a thin host moves that upload
after the decision, so a guest boot never pays it. The eSDHC set-up is logged (PROCTL, SYSCTL writes; CMD6 SWITCH
arguments) to give the bus width and clock the stock driver asks for.

U13 (a key held at power-on, seen at the decision point?): the run stops at 0x400cf0f2. There the panel link's
state is read (UART8 init run, its receive ring, eDMA channel 34's write pointer, vector 154's handler, the receive
callback, stock's button state 0x445a2e30). Then, from that same state, one case per key: the panel's button-state
bytes for KEY alone are delivered as the panel's DMA would (emu.panelin.feed: ring, write pointer, vector 154),
and the run goes on to the next pass through 0x400cf0f2's following instruction window (--after N instructions);
stock's button state and the ring's consume index are read. STOP is the control (SAFE MODE reads it in the UI);
PLAY is the candidate. A key that only reaches the button state once the UI's task runs is not visible at the
decision point.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")

from dnfw.cli.files import read_image                    # noqa: E402
from dnfw.firmware.load import load                      # noqa: E402
from emu import dspboot, panelin, symbols                # noqa: E402
from emu.harness import VBR                              # noqa: E402
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE      # noqa: E402
from unicorn.m68k_const import UC_M68K_REG_PC, UC_M68K_REG_SR   # noqa: E402

ENTRY = 0x400004E8
MAIN = 0x40000568
UART8_INIT = 0x4000243E
EMMC_SETUP = 0x4012BE52
EARLY, EARLY_RET, UPLOADER = 0x400CF086, 0x400CF08C, 0x400CF4B0
DECISION = 0x400CF0F2
WORKING_READ = 0x400F21E4                               # stock's working-project read (U12)
KEYS = 0x445A2E30                                       # stock's button state, 8 channels
ESDHC = 0xFC0CC000
CMDARG, XFERTYP, PROCTL, SYSCTL = 0x08, 0x0C, 0x28, 0x2C
TCD34_DADDR = panelin.TCD34_DADDR
RX_VECTOR = panelin.RX_VECTOR


def be32(uc, va: int) -> int:
    return struct.unpack(">I", bytes(uc.mem_read(va, 4)))[0]


def boot(syx: pathlib.Path, image: bytes, limit: int) -> tuple:
    holder: dict = {}
    marks: dict = {}
    sd: list = []
    state = {"arg": 0, "decision_hits": 0}

    def pre_start(m):
        st, uc = holder["st"], m.uc

        def mark(name):
            def hook(uc, address, size, user):
                marks.setdefault(name, st["n"])
            return hook

        def at_decision(uc, address, size, user):
            state["decision_hits"] += 1
            marks.setdefault("decision", st["n"])
            uc.emu_stop()

        def on_esdhc(uc, access, addr, size, value, user):
            off = addr - ESDHC
            if off == CMDARG:
                state["arg"] = value
            elif off == XFERTYP:
                cmd = (value >> 24) & 0x3F
                if cmd == 6:
                    sd.append(("CMD6", hex(state["arg"]), st["n"]))
            elif off in (PROCTL, SYSCTL):
                sd.append(("PROCTL" if off == PROCTL else "SYSCTL", hex(value), size, st["n"]))

        for name, va in (("entry", ENTRY), ("main", MAIN), ("uart8_init", UART8_INIT), ("emmc_setup", EMMC_SETUP),
                         ("early_site", EARLY), ("uploader", UPLOADER), ("early_ret", EARLY_RET),
                         ("working_project_read", WORKING_READ)):
            uc.hook_add(UC_HOOK_CODE, mark(name), begin=va, end=va)
        uc.hook_add(UC_HOOK_CODE, at_decision, begin=DECISION, end=DECISION)
        uc.hook_add(UC_HOOK_MEM_WRITE, on_esdhc, begin=ESDHC, end=ESDHC + 0x3F)

    m, st, stop = dspboot.run(str(syx), image, limit=limit, machine_out=holder, pre_start=pre_start)
    return m, st, stop, marks, sd


def panel_state(m, prof) -> dict:
    uc = m.uc
    out = {"vector154_handler": hex(be32(uc, VBR + RX_VECTOR * 4)), "tcd34_daddr": hex(be32(uc, TCD34_DADDR)),
           "keys": bytes(uc.mem_read(KEYS, 8)).hex(), "sr": hex(uc.reg_read(UC_M68K_REG_SR))}
    try:
        s = panelin.state(m, prof)
        out.update({k: hex(v) if isinstance(v, int) else v for k, v in s.items()})
    except Exception as e:                               # the ring pointer unset reads as garbage: say so
        out["panelin_state_error"] = repr(e)
    return out


def key_case(syx, image, limit, prof_img, name, after) -> dict:
    m, st, stop, marks, _ = boot(syx, image, limit)
    prof = symbols.resolve(prof_img)
    names = panelin.control_names(m, prof, "button")
    code = next((c for c, n in names.items() if n.strip().upper() == name), None)
    res = {"key": name, "code": code, "stopped_at": hex(m.uc.reg_read(UC_M68K_REG_PC)), "n_at_decision": st["n"],
           "before": panel_state(m, prof)}
    if code is None or code > 48:
        res["error"] = f"no linear code for {name}: {names}"
        return res
    ch, bit = (code - 1) // 8, (code - 1) % 8
    res["channel_bit"] = (ch, bit)
    pc0 = m.uc.reg_read(UC_M68K_REG_PC)
    pc = panelin.press(m, prof, ch, bit)
    res["vector_taken"] = pc != pc0
    res["after_feed_immediate"] = panel_state(m, prof)
    try:
        m.uc.emu_start(pc, 0, count=after)
    except Exception as e:
        res["run_error"] = repr(e)
    res["after_run"] = panel_state(m, prof)
    res["after_instructions"] = after
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("syx", type=pathlib.Path)
    ap.add_argument("--limit", type=int, default=200_000_000)
    ap.add_argument("--after", type=int, default=2_000)
    ap.add_argument("--keys", default="STOP,PLAY")
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    fw = load(read_image(a.syx))
    image = fw.container.find(3).unpack()
    out: dict = {"syx": a.syx.name, "section3_unpacked": len(image)}
    for sid in (2, 3, 5, 7, 8):
        try:
            s = fw.container.find(sid)
            out[f"section{sid}"] = {"stored": len(s.stored), "unpacked": len(s.unpack())}
        except Exception as e:
            out[f"section{sid}"] = repr(e)
    m, st, stop, marks, sd = boot(a.syx, image, a.limit)
    out.update({"stop": str(stop), "marks": marks, "esdhc": sd, "n": st["n"]})
    out["decision_panel"] = panel_state(m, symbols.resolve(image))
    print(json.dumps(out, indent=1, default=str), flush=True)
    out["keys"] = [key_case(a.syx, image, a.limit, image, k, a.after) for k in a.keys.split(",") if k]
    for k in out["keys"]:
        print(json.dumps(k, indent=1, default=str), flush=True)
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
