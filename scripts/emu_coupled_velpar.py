"""2026-12-10 (velpar): a velocity's level by the voice's parity, through both processors (emu_coupled.py).

Measured on the unit (2026-12-10, main's velocity code): DRUM KICK on a track whose voices are 8..15 (VOICES DYN), each
note on the next voice: notes on odd voices fall ~15 dB from velocity 127 to 30, on even voices ~46 dB, and even voices
are ~2.3 dB quieter at 127 too. Here: DRUM (type 56) put on TRACK by MACHINE SEL's commit, VOICES
DYN, the note played N times at each velocity through stock's MIDI note on (0x40121DB2, source 2, as
emu_coupled_velsrc.py), and per voice: the ColdFire's velocity cell, the DSP's latched attenuation word (VEL_OFF + 4 v),
the peak of the slot's buffer before stock's AMP stage (hook A's site) and after VOL (hook B's), whether AMP ON/OFF's
hook A bypassed it (blocks with the buffer left as it was), and AMP ON/OFF's word as the DSP read it. --asw holds the
word (MAGIC | track bit, AMP OFF on TRACK) in the DSP's pool every block: the coupled run does not deliver it by itself.
The runner reads a shift's amount from Ry's low byte only, so it bypasses both parities; on the unit the even slot's
shift saw the odd slot's half too (test_amp_switch.py, test_the_pair_loop_under_either_shift_reading).

    python -u scripts/emu_coupled_velpar.py --build X.syx --stock 1.12.syx --snapshot S [--track 4] [--type 56]
        [--vels 127,30] [--notes 8] [--down 12] [--up 12] [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import math
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "src"))
Coupled = importlib.import_module("emu_coupled").Coupled
SN = importlib.import_module("emu_coupled_stocknote")
VELOCITY = 0x8000DD40
NOTE_ON, NOTE_OFF, SRC_MIDI, NONE = 0x40121DB2, 0x40121B0A, 2, 0xFFFFFFFF   # stock's note on / off (emu_coupled_velsrc.py)


def db(x: float) -> float:
    return round(20 * math.log10(x), 2) if x > 0 else -999.0


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--track", type=int, default=4, help="0-based")
    p.add_argument("--type", type=int, default=56)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--vels", default="127,30")
    p.add_argument("--note", type=int, default=60)
    p.add_argument("--notes", type=int, default=8, help="notes at each velocity")
    p.add_argument("--down", type=int, default=12, help="periods a note is held")
    p.add_argument("--up", type=int, default=12, help="periods after the release")
    p.add_argument("--tail", type=int, default=30, help="periods after the last note")
    p.add_argument("--asw", action="store_true", help="hold the AMP OFF word (MAGIC | the track's bit) in the DSP's pool "
                                                   "every block (the harness's link does not deliver it)")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    t, ty = a.track, a.type
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True)
    c.watchdog()
    SN.install_smoother_model(c)
    P = c.panel.panelin
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    PP = importlib.import_module("dnfw.perc.program")
    AS = importlib.import_module("dnfw.waverider.ampsw")
    vel_base = c.M.PERC_L.md.mnm.scratch + PP.VEL_OFF
    asw_word = importlib.import_module("dnfw.waverider.dsp").SMP_POOL_DDR + AS.pool_off()   # the ColdFire's AMP OFF word
    m2, TB = c.M.m2, c.M.V.TRACK_BUFFERS
    pre_pk, post_pk, chain_pk = [0.0] * 16, [0.0] * 16, [0.0] * 16
    byp, amp = [0] * 16, [0] * 16                 # blocks a sounding slot left the AMP + VOL untouched / changed
    blk = {}

    def slot_bufs(st):
        return [m2.floats(st, m2.word(st, TB + 4 * s), 32) for s in range(16)]

    def at_a(r, _c):                              # stock's sw 0x1c99b4 (hook A's site): before the AMP stage
        blk["pre"] = slot_bufs(r.state)

    def at_b(r, _c):                              # after hook B: after VOL's loop
        if "pre" not in blk:
            return
        post = slot_bufs(r.state)
        for s in range(16):
            a_, b_ = max(abs(x) for x in blk["pre"][s]), max(abs(x) for x in post[s])
            pre_pk[s], post_pk[s] = max(pre_pk[s], a_), max(post_pk[s], b_)
            if a_ > 1e-6:
                if post[s] == blk["pre"][s]:
                    byp[s] += 1
                else:
                    amp[s] += 1
        del blk["pre"]
    c.taps[AS.SITE_A_SW] = at_a
    c.taps[AS.SITE_B_RESUME] = at_b

    def after(c_, _res):                          # (the block before's: post_block runs before last_bufs is set)
        bufs = getattr(c_, "last_bufs", None)
        if bufs is None:
            return
        for s in range(16):
            chain_pk[s] = max(chain_pk[s], max(abs(x) for x in bufs[s]))
    c.post_block.append(after)
    if a.asw:
        c.post_block.append(lambda c_, _res: c_.dsp_poke(asw_word, AS.MAGIC | 1 << t))
        c.dsp_poke(asw_word, AS.MAGIC | 1 << t)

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
    print("  VOICES", SN.set_track_voices(c, lay, t), flush=True)
    held(SN.TRK, True)
    tap(SN.TRIG1 + t)
    held(SN.TRK, False)
    c.periods(4)
    if not c.read(SN.KB_ON, 1)[0]:
        tap(SN.KEYBOARD)
    kit = c.long(SN.KIT)
    snd = kit + 52 + SN.STRIDE * t
    print("  type byte", c.read(snd + SN.SOUND_TYPE, 1)[0], flush=True)
    notes, voice_vel = [], {}
    for vel in (int(x) for x in a.vels.split(",")):
        for n in range(a.notes):
            before = struct.unpack(">16H", c.read(VELOCITY, 32))
            c.call(NOTE_ON, t, a.note, vel, SRC_MIDI, 0, NONE, NONE, NONE, NONE)
            for i in range(a.down + a.up):
                if i == a.down:
                    c.call(NOTE_OFF, t, a.note, SRC_MIDI)
                if not c.period():
                    print("halt", c.halt, flush=True)
                    break
                if i == 2:
                    cells = struct.unpack(">16H", c.read(VELOCITY, 32))
                    latch = [c.dsp_word(vel_base + 4 * v) for v in range(16)]
                    diag = {"asw_word": hex(c.dsp_word(asw_word) & 0xFFFFFFFF),
                            "route": [hex(c.dsp_word(AS.ROUTE + 4 * k) & 0xFFFFFFFF) for k in range(8)],
                            "types": [hex(c.dsp_word(AS.FRAME_TYPES + 4 * k) & 0xFFFFFFFF) for k in range(8)]}
            moved = [v for v in range(16) if cells[v] != before[v] or v not in voice_vel and cells[v] >> 8 == vel]
            vt = struct.unpack(">16I", c.read(SN.SLOT_TRACK, 64))
            mine = [v for v in moved if vt[v] == t and v not in voice_vel][:1]
            for v in mine:
                voice_vel[v] = vel
            row = {"vel": vel, "n": n, "voice": mine, "cell": [cells[v] >> 8 for v in mine],
                   "latch": [latch[v] for v in mine], **diag}
            notes.append(row)
            print("  ", json.dumps(row), flush=True)
    c.periods(a.tail)
    voices = []
    for v, vel in sorted(voice_vel.items()):
        voices.append({"voice": v, "vel": vel, "pre_amp_db": db(pre_pk[v]), "post_vol_db": db(post_pk[v]),
                       "after_chain_db": db(chain_pk[v]), "amp_gain_db": round(db(post_pk[v]) - db(pre_pk[v]), 2),
                       "blocks_bypassed": byp[v], "blocks_amp": amp[v]})
        print("  ", json.dumps(voices[-1]), flush=True)
    for vel in sorted(set(voice_vel.values()), reverse=True):
        for par in (0, 1):
            vs = [x for x in voices if x["vel"] == vel and x["voice"] % 2 == par]
            if vs:
                print(f"  vel {vel} {'odd' if par else 'even'} voices {[x['voice'] for x in vs]}: pre-AMP "
                      f"{[x['pre_amp_db'] for x in vs]} post-VOL {[x['post_vol_db'] for x in vs]} AMP+VOL gain "
                      f"{[x['amp_gain_db'] for x in vs]} bypassed/amp blocks {[(x['blocks_bypassed'], x['blocks_amp']) for x in vs]}",
                      flush=True)
    notes = {"notes": notes, "voices": voices}
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(notes, indent=1))
    print("DONE halt:", c.halt, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
