"""2026-12-09 (velfix): the alternating-velocity bug through both processors. DRUM (or any of our machines) on a
track, VOICES DYN; the KEYBOARD note pressed and released N times; per period, for every voice of that track: the
ColdFire's velocity cell (0x8000DD40 + 2 v), sl_vel's output word in the OUT mirror (IDX(v, 62)), the word in the frame
the ColdFire sends (CF_FRAME + 218 + 146 v + 74), the DSP's latched attenuation word (VEL_OFF + 4 v), the voice's peak.

    python -u scripts/emu_coupled_velalt.py --build X.syx --stock 1.12.syx --snapshot S --ours 2:56 [--notes 6] [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
Coupled = importlib.import_module("emu_coupled").Coupled
SN = importlib.import_module("emu_coupled_stocknote")
VELOCITY, OUT = 0x8000DD40, 0x800068E4


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--ours", required=True, help="TRACK:TYPE (0-based track)")
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--notes", type=int, default=6)
    p.add_argument("--down", type=int, default=6, help="periods a note is held")
    p.add_argument("--up", type=int, default=4, help="periods between notes")
    p.add_argument("--vels", default="", help="each note's velocity, put in the track sound's default (+1152) first")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    vels = [int(x) for x in a.vels.split(",") if x]
    t, ty = (int(x) for x in a.ours.split(":"))
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True)
    c.watchdog()
    SN.install_smoother_model(c)
    P = c.panel.panelin
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    PP = importlib.import_module("dnfw.perc.program")
    vel_base = c.M.PERC_L.md.mnm.scratch + PP.VEL_OFF
    PM = importlib.import_module("dnfw.perc.machines")

    def key(code):
        return divmod(code - 1, 8)

    def held(code, on, n=3):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *key(code))
        c.periods(n)

    def tap(code):
        held(code, True)
        held(code, False)

    c.periods(8)
    owner = c.call(SN.OWNER_FN)[0]
    c.call(lay["smp_machine_commit"], owner + 0xF4, t, ty, 1, 1)
    c.periods(2)
    SN.set_track_voices(c, lay, t)
    held(SN.TRK, True)
    tap(SN.TRIG1 + t)
    held(SN.TRK, False)
    c.periods(4)
    if not c.read(SN.KB_ON, 1)[0]:
        tap(SN.KEYBOARD)
    rows, k = [], 0
    kit = c.long(SN.KIT)
    print("  type byte", c.read(kit + 52 + SN.STRIDE * t + SN.SOUND_TYPE, 1)[0], flush=True)
    for n in range(a.notes):
        if vels:
            c.poke(kit + 52 + SN.STRIDE * t + 1152, bytes([vels[n % len(vels)]]))
        c.machine.pc = P.press(c.machine.m, c.panel.profile, *key(SN.NOTE_KEY))
        for i in range(a.down + a.up):
            if i == a.down:
                c.machine.pc = P.release(c.machine.m, c.panel.profile, *key(SN.NOTE_KEY))
            if not c.period():
                print("halt", c.halt, flush=True)
                break
            vt = struct.unpack(">16I", c.read(SN.SLOT_TRACK, 64))
            fr = c.last_frame
            trig_cf = fr[28:40].hex()
            trig_dsp = c.dsp_word(PP.TRIG_WORD)
            for v in range(16):
                if vt[v] != t:
                    continue
                pk = max(abs(x) for x in c.last_bufs[v])
                row = {"note": n, "i": i, "k": k, "v": v,
                       "cell": struct.unpack(">H", c.read(VELOCITY + 2 * v, 2))[0] >> 8,
                       "mirror": struct.unpack(">H", c.read(OUT + 2 * (17 + 101 * v + 62), 2))[0] >> 8,
                       "frame": struct.unpack(">H", fr[218 + 146 * v + 74:218 + 146 * v + 76])[0] >> 8,
                       "latch": c.dsp_word(vel_base + 4 * v), "peak": round(pk, 5),
                       "dspw": hex(c.dsp_word((PM.FRAME + PM.frame_offset(62) + 146 * v) & ~3)),
                       "tcf": trig_cf, "tdsp": hex(trig_dsp)}
                rows.append(row)
                print("  ", json.dumps(row), flush=True)
            k += 1
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rows, indent=1))
    print("DONE halt:", c.halt, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
