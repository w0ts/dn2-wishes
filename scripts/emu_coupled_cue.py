"""cuebus (2026-12-04): the cue (BRIGHT, and DIM since v1.0.1) through both processors (emu_coupled.py): the DSP's main bus without the cued track.

On the DN2 (Wishes v1.0.0, 2026-12-04) a track cued BRIGHT stayed on the main output. The gate's `cue` step (emu_cue.py)
checks the ColdFire's words only (0x80005374, the frame's +0x2c, the send cells); the SHARC runner's `cuemain` step checks
the DSP on poked frames. Here nothing stands in: the ColdFire's own frame, as its audio interrupt builds it with the cue,
goes to the DSP's block, and what the DSP's main-bus loop adds is read.

The main-bus loop (sw 0x1c2038) clears two buses and adds each track's block (0x258f68 + 0x100 t) whose TO MAIN bit is
clear: into 0x25bb68 if the track's bit of DM(0x257984) is clear, into 0x25b968 if set (frame +0xd4, from stock's
0x80005214: 0xffff in this harness, 0 in the runner's frames; both buses feed the master chain). The test reads both buses
before the loop and after it (sw 0x1c2076, before the FX returns are added) and compares the loop's adds with the tracks'
blocks: that says exactly which tracks it took. (Absolute silence cannot be read here: in this harness the master mix and
TDM 0 / 1 carry a level with no note at all, 0.69 and full scale, measured; they are reported only.)

A stock note is held on track T (as stocknote: [TRK] + [TRIG], KEYBOARD, [TRIG 9]) three times, everything else silent:
  bright   the cue BRIGHT on T (cue_set, the one setter the keys and CUE SET use): every period the frame's +0x2c has bit
           T, every voice of T has its three send words 0, the DSP's DM(0x257aa8) has bit T at its main-bus loop, and
           the loop adds exactly the other tracks' blocks, T's not (had it added T, the residual would be T's size), in
           every block T sounds; T's own block (its Overbridge / USB channel) sounds;
  dim      (v1.0.1, the User 2026-12-04: "audio goes to USB OR main out") the cue DIM on T: the same five links as bright
           (DIM routes as BRIGHT);
  off      the cue off: the frame's +0x2c and DM(0x257aa8) back to the settings' TO MAIN word, T's sends back;
  control  no cue: the loop adds T's block (the note does reach the main when not cued);
  setting  stock's AUDIO ROUTING TO MAIN off for T (the settings' long + 264, bit T, through stock's own copy 0x40025a58,
           as its menu calls it): the loop leaves T out with no cue (the DSP reads stock's own setting as it reads the
           cue's word); then BRIGHT on T and off again: 0x80005374 stays the setting's (bit T set).

--ours TYPE puts one of our machines on track T first (MACHINE SEL's commit, as stocknote --ours).

  multi    (2026-12-22, links 12) multi-track cue: 0, 1, 2 and 16 tracks cued, the note held on T: the DSP's bus pass sums
           the cued blocks into the lowest one's (the carrier) and zeroes the others', the tracks not cued untouched
           (dnfw.inserts.bus cue), the main-bus loop leaves every cued track out.
  fade     (v1.0.1, link 11) the switch's crossfade, the note held: BRIGHT on T, off, on, moved to T + 1, block by block:
           the TO MAIN bit flips only while T's block is silent (its LEVEL faded to 0 in the frame first), the USB gain
           and the frame's LEVEL step at most 1/8 a block (8 frames out, the switch, 8 in: 10.7 ms).

Negative controls: --break nocue: cue_set is not called: fails at bright (the loop adds T). --break hard: the routing
words switched in the cue's own frame, as before v1.0.1: fails at 11 (T at full level when its bit flips).

Usage: emu_coupled_cue.py --build X.syx --stock 1.12.syx --snapshot S [--track 1] [--ours TYPE] [--break nocue|hard]
       [--fade-only] [--multi-only] [--json OUT]"""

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
Coupled = importlib.import_module("emu_coupled").Coupled         # the tree's own harness
SN = importlib.import_module("emu_coupled_stocknote")

SLOT_TRACK = 0x80005308                  # the ColdFire's voice -> track table
SETTINGS = 0x42432A61                    # the project settings (csrc/cue/cue.c)
SET_TO_MAIN = SETTINGS + 264             # AUDIO ROUTING TO MAIN, bit t set: off main
ROUTE_COPY = 0x40025A58                  # stock's copy of the routing settings to the ISR's words (its menu calls it)
ISR_TO_MAIN = 0x80005374
TRK, KEYBOARD, TRIG1, NOTE_KEY = 16, 18, 25, 33
MAINLOOP_SW = 0x1C2038                   # the main-bus loop (DM(0x257aa8) loaded just before)
BUS_SITE_SW = 0x1C1FEF                   # the routing's JUMP wr_inbus (dnfw.inserts.bus SITE_SW): the cue's sum runs in it
AFTER_LOOP_SW = 0x1C2076                 # the first instruction after the main-bus loop (before the FX returns)
TO_MAIN = 0x257AA8
SIDE_MASK = 0x257984                     # bit t: track t to the bus beside main (0x25b968), not main
MAIN_BUS = 0x25BB68                      # L 32 floats, R at + 0x80: a track whose 0x257984 bit is clear
SIDE_BUS = 0x25B968                      # the bus beside it: a track whose 0x257984 bit is set
TRACK_A = 0x258F68                       # track t's block: + 0x100 t, R at + 0x80
MASTER = 0x268438                        # the master mix (64 floats), what the codec gets
OUTPUT_CALL_SW = 0x1C307B                # the output stage's call (TDM written by its end)
TX_BASE, TX_PAGE_WORD = 0x2C08E8, 0x268A38
FRAME_TO_MAIN = 0x2C
USB_MODE = 0x4058F2A8                    # stock's USB mode word (5 USB AUDIO/MIDI, USB CUE underneath; emu_cue.py)
USB_SETTING = 0x405CE898                 # stock's saved USB setting byte (2 USB AUDIO/MIDI; USB CUE with WSET bit 12)
SENDS = (86, 87, 88)                     # DEL, REV, CHR: the frame's words 168 + 2 s + 146 v (emu_coupled_mute.py)
CUE_DIM, CUE_BRIGHT = 1, 2
FLOOR = 1e-3                             # a sounding block


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--track", type=int, default=1, help="the cued track, 0-based (a stock machine in the snapshot)")
    p.add_argument("--ours", type=int, default=None, help="put this machine type of ours on the track first (MACHINE SEL's "
                                                           "commit, VOICES back on DYN, as stocknote --ours)")
    p.add_argument("--periods", type=int, default=24)
    p.add_argument("--layout", default=str(REPO / "src/dnfw/mods/waverider_code.json"))
    p.add_argument("--break", dest="brk", default=None, choices=("nocue", "hard"))
    p.add_argument("--json", default=None)
    p.add_argument("--fade-only", action="store_true", help="the crossfade case alone (link 11)")
    p.add_argument("--multi-only", action="store_true", help="the multi-track cue case alone (links 12)")
    a = p.parse_args()
    lay = json.loads(pathlib.Path(a.layout).read_text())["layout"]
    t = a.track
    c = Coupled(a.build, a.snapshot, a.stock, verbose=True)
    c.watchdog()
    SN.install_smoother_model(c)
    m2 = c.M.m2
    P = c.panel.panelin
    rep = {"links": {}, "numbers": {}, "break": a.brk, "track": t}
    fail = []
    # USB CUE active, as emu_cue.py's jank(usbfs=1) (the automatic switch: usbfs_saved 6, usbfs_on 1, the mode word 5):
    # since 2026-12-06 (f129b1de, measured on the DN2) cue_poll clears any cue, CUE SET's too, at the next UI pass while
    # USB CUE is not active (usbfs.c usbcue_on), so a cue set without it never reaches the frame (the 1.1.0 rc3 gate,
    # 2026-12-11: +0x2c 0 in every period, links 1.1 .. 2.5 and 11 failed). Link 0b checks it holds after UI passes
    # (rc4, 2026-12-11: "chosen" alone, setting byte 2 + WSET bit 12, did not).
    # Since 2026-12-22 (the User: cue mode only with a host connected and streaming) a host's audio stream must be open
    # too: stock's IN-on word 0x4058eedc set (as its SET_INTERFACE handler sets it; the emulator has no host).
    def usb_cue():
        c.poke(lay["usbfs_on"], struct.pack(">I", 1))
        c.poke(lay["usbfs_saved"], struct.pack(">I", 6))
        c.poke(USB_MODE, struct.pack(">I", 5))
        c.poke(0x4058EEDC, struct.pack(">I", 1))
    usb_cue()

    def link(name, ok, detail=""):
        rep["links"][name] = {"ok": bool(ok), "detail": detail}
        print(("  ok    " if ok else "  FAIL  ") + name + (f" -- {detail}" if detail else ""), flush=True)
        if not ok:
            fail.append(name)
        return ok

    def done():
        rep["halt"], rep["faults"] = c.halt, [str(f) for f in c.faults()[:5]]
        if a.json:
            pathlib.Path(a.json).write_text(json.dumps(rep, indent=1, default=str))
        ok = not fail and not c.halt
        print(("PASS" if ok else "FAIL") + (f": the first broken link: {fail[0]}" if fail else "")
              + (f" (halt: {c.halt})" if c.halt else ""), flush=True)
        return 0 if ok else 1

    def key(code):
        return divmod(code - 1, 8)

    def held(code, on, n=3):
        c.machine.pc = (P.press if on else P.release)(c.machine.m, c.panel.profile, *key(code))
        c.periods(n)

    def tap(code):
        held(code, True)
        held(code, False)

    # the DSP's side, every block: the mask at the main-bus loop, the main bus and T's block at the master call, TDM 0 / 1
    blk = {}

    def peak_of(r, at, n):
        return max(abs(x) for x in m2.floats(r.state, at, n))

    def buses(st):
        return [[m2.floats(st, at, 32), m2.floats(st, at + 0x80, 32)] for at in (MAIN_BUS, SIDE_BUS)]

    def at_loop(r, _c):
        if "mask" not in blk:
            st = r.state
            blk["mask"] = (m2.word(st, TO_MAIN) or 0) & 0xFFFFFFFF
            blk["side"] = (m2.word(st, SIDE_MASK) or 0) & 0xFFFF
            blk["before"] = buses(st)

    def at_after_loop(r, _c):
        """the loop's own adds: each bus after it less before it, against the tracks' blocks it should have taken (TO
        MAIN bit clear; 0x257984's bit picks the bus), with T as the mask says and with T forced in"""
        if "before" not in blk or "resid" in blk:
            return
        st = r.state
        after = buses(st)
        trs = [[m2.floats(st, TRACK_A + 0x100 * k, 32), m2.floats(st, TRACK_A + 0x100 * k + 0x80, 32)]
               for k in range(16)]
        mask, side = blk["mask"], blk["side"]

        def resid(take):
            worst = 0.0
            for b_, routed in ((0, lambda k: not side >> k & 1), (1, lambda k: bool(side >> k & 1))):
                for sd in (0, 1):
                    for j in range(32):
                        want = sum(trs[k][sd][j] for k in range(16) if take(k) and routed(k))
                        got = after[b_][sd][j] - blk["before"][b_][sd][j]
                        worst = max(worst, abs(got - want))
            return worst
        blk["resid"] = resid(lambda k: not mask >> k & 1)                  # the loop as the mask says
        blk["resid_with_t"] = resid(lambda k: not mask >> k & 1 or k == t)  # ... had T been added
        blk["resid_without_t"] = resid(lambda k: not mask >> k & 1 and k != t)
        blk["trk"] = max(abs(x) for sd in trs[t] for x in sd)
        blk["trks"] = [round(max(abs(x) for sd in trs[k] for x in sd), 5) for k in range(16)]
        blk["bus"] = max(abs(after[b_][sd][j] - blk["before"][b_][sd][j]) for b_ in (0, 1) for sd in (0, 1)
                         for j in range(32))
        del blk["before"]

    def at_out(r, _c):
        blk["tx"] = TX_BASE + (((m2.word(r.state, TX_PAGE_WORD) or 0) & 1) << 11)

    def after(_c, _res):
        st = c.dsp_state.state
        blk["master"] = max(abs(x) for x in m2.floats(st, MASTER, 64))
        tx = blk.get("tx")
        if tx is not None:                       # TDM slots 0 / 1, 32 frames (24-bit words in the top of 32)
            ws = [(m2.word(st, tx + 64 * f + 4 * s) or 0) & 0xFFFFFFFF for f in range(32) for s in (0, 1)]
            blk["tdm_main"] = max(abs(w - (1 << 32) if w & 0x80000000 else w) for w in ws) / float(1 << 31)
    def blocks(st):
        return [m2.floats(st, TRACK_A + 0x100 * k, 64) for k in range(16)]

    def at_site(r, _c):                          # (2026-12-22) the bus pass's JUMP: the blocks before the cue's sum
        if "pre" not in blk:
            blk["pre"] = blocks(r.state)

    def at_loop2(r, _c):                         # ... and at the main-bus loop, after it
        if "pre" in blk and "at" not in blk:
            blk["at"] = blocks(r.state)
        at_loop(r, _c)
    c.taps[BUS_SITE_SW] = at_site
    c.taps[MAINLOOP_SW] = at_loop2
    c.taps[AFTER_LOOP_SW] = at_after_loop
    c.taps[OUTPUT_CALL_SW] = at_out
    c.post_block.append(after)

    def word(fr, off):
        return struct.unpack(">H", fr[off:off + 2])[0]

    def play(n, note=True):
        """the note held N periods, then let go (and 20 periods of release): one reading a period while it is held
        (NOTE False: the same readings with no note)"""
        if note:
            c.machine.pc = P.press(c.machine.m, c.panel.profile, *key(NOTE_KEY))
        got = []
        for _ in range(n):
            blk.clear()
            if not c.period():
                break
            fr = c.last_frame
            vt = struct.unpack(">16I", c.read(SLOT_TRACK, 64))
            got.append({"f2c": word(fr, FRAME_TO_MAIN), "isr": c.long(ISR_TO_MAIN),
                        "sends": [word(fr, 168 + 2 * s + 146 * v) for v in range(16) if vt[v] == t for s in SENDS],
                        "voices": [v for v in range(16) if vt[v] == t], **dict(blk)})
            if len(got) % 8 == 1:
                g = got[-1]
                print(f"    period {len(got)}: +0x2c {g['f2c']:#x} mask {g.get('mask', 0):#x} side {g.get('side', 0):#x} "
                      f"loop adds {g.get('bus', 0):.4g} resid {g.get('resid', 0):.3g} with T {g.get('resid_with_t', 0):.3g} master {g.get('master', 0):.4g} "
                      f"tracks {g.get('trks')}", flush=True)
        if note:
            c.machine.pc = P.release(c.machine.m, c.panel.profile, *key(NOTE_KEY))
            c.periods(20)
        return got

    def peaks(run, k):
        return [g.get(k, 0.0) for g in run]

    c.periods(8)
    if a.ours is not None:
        owner = c.call(SN.OWNER_FN)[0]
        c.call(lay["smp_machine_commit"], owner + 0xF4, t, a.ours, 1, 1)
        c.periods(2)
        vb, va = SN.set_track_voices(c, lay, t)
        rep["ours"] = {"type": a.ours, "voices": [vb, va]}
        print(f"  track {t + 1} on type {a.ours} (ours): VOICES {vb} -> {va}", flush=True)
    held(TRK, True)
    tap(TRIG1 + t)
    held(TRK, False)
    c.periods(4)
    if not c.read(SN.KB_ON, 1)[0]:
        tap(KEYBOARD)
    setting0 = struct.unpack(">I", c.read(SET_TO_MAIN, 4))[0]
    rep["numbers"]["setting"] = hex(setting0)
    bit = 1 << t
    link("0. stock's AUDIO ROUTING TO MAIN has track T on main (the snapshot's project)", not setting0 & bit,
         f"settings + 264 = {setting0:#x}")
    c.periods(4)
    dac0 = c.read(lay["cue_dac"], 1)[0]
    if not link("0b. USB CUE active after UI passes (cue_dac 1, usbfs.c usbcue_on; cue_avail 1: a host streaming, a cue is kept)",
                dac0 == 1 and c.read(lay["cue_avail"], 1)[0] == 1,
                f"cue_dac {dac0}, usbfs_on {c.long(lay['usbfs_on'])}, usbfs_saved {c.long(lay['usbfs_saved'])}, "
                f"mode {c.long(USB_MODE)}"):
        return done()

    quiet = play(6, note=False)                  # nothing played: what the DSP's outputs hold on their own here
    rep["numbers"]["quiet"] = {"loop adds": max(peaks(quiet, "bus")), "master": max(peaks(quiet, "master")),
                               "tdm_main": max(peaks(quiet, "tdm_main")), "trks": quiet[-1].get("trks") if quiet else None}
    print(f"  quiet (no note): {rep['numbers']['quiet']}", flush=True)

    def summary(run):
        snd = [g for g in run[4:] if g.get("trk", 0.0) > FLOOR]   # (the first periods: the attack, a frame in flight)
        return {"f2c": sorted({g["f2c"] for g in run}), "masks": sorted({g.get("mask") for g in run if "mask" in g}),
                "side": sorted({g.get("side") for g in run if "side" in g}), "track": max(peaks(run, "trk")),
                "sounding blocks": len(snd), "resid": max((g["resid"] for g in run if "resid" in g), default=None),
                "resid had T been added": min((g["resid_with_t"] / g["trk"] for g in snd), default=None),
                "resid had T been left out": min((g["resid_without_t"] / g["trk"] for g in snd), default=None),
                "master": max(peaks(run, "master")), "tdm_main": max(peaks(run, "tdm_main")),
                "sends": sorted({x for g in run for x in g["sends"]}),
                "voices": sorted({v for g in run for v in g["voices"]})}

    def t_out(n):
        """the main-bus loop added exactly the tracks the mask lets through, T not among them, in every block T sounds:
        the residual as taken under 1e-5 of T's size, had T been added at least half of it"""
        return (n["sounding blocks"] >= 8 and n["resid"] is not None and n["resid"] <= 1e-5 * max(1.0, n["track"])
                and n["resid had T been added"] is not None and n["resid had T been added"] >= 0.5)

    def cued(mode, name, n):
        """the cue MODE on T (cue_set, the one setter the keys and CUE SET use), the note held: links N.1 .. N.5"""
        if a.brk != "nocue":
            c.call(lay["cue_set"], mode, t)
        c.periods(20)                            # (v1.0.1: past the switch's 17-frame crossfade)
        run = play(a.periods)
        late = run[4:]
        nb = rep["numbers"][name] = summary(run)
        link(f"{n}.1 {name}: the frame's +0x2c has bit T every period (the ColdFire's frame as sent)",
             all(g["f2c"] & bit for g in run), f"+0x2c {[hex(x) for x in nb['f2c']]}")
        link(f"{n}.2 {name}: every voice of track T has its three send words 0 in the frame",
             nb["voices"] and all(not any(g["sends"]) for g in late), f"voices {nb['voices']}, sends {nb['sends'][:6]}")
        link(f"{n}.3 {name}: the DSP's TO MAIN mask (DM(0x257aa8) at the main-bus loop) has bit T every block",
             all((g.get("mask") or 0) & bit for g in late), f"masks {[hex(x) for x in nb['masks']]}")
        link(f"{n}.4 {name}: track T sounds in its own block (its Overbridge / USB channel)", nb["track"] > FLOOR,
             f"peak {nb['track']:.4g}")
        link(f"{n}.5 {name}: the DSP's main-bus loop leaves track T out (both of its buses), every block T sounds",
             t_out(nb), f"sounding {nb['sounding blocks']}, residual {nb['resid']}, had T been added "
             f"{nb['resid had T been added']} of T, side {[hex(x) for x in nb['side']]}; master {nb['master']:.3g}, "
             f"TDM main {nb['tdm_main']:.3g} (quiet: {rep['numbers']['quiet']['master']:.3g}, "
             f"{rep['numbers']['quiet']['tdm_main']:.3g})")

    def fade_case():
        """link 11, the switch's crossfade (v1.0.1, the User 2026-12-04: "a short xfade on the dn2 (usb and main out)"): the
        note held on T; BRIGHT on T, off, BRIGHT on T, moved to T + 1, each read block by block from the cue_set on: the
        DSP's TO MAIN bit T at its main-bus loop, T's block's peak (what the loop adds while the bit is clear; its LEVEL
        and sends in the frame) and the cued track's USB gain (cue_usb's d4 on T's channels; the USB fill itself is
        emu_cue's xfade). The main bus takes a track whole or leaves it: a click is T's block not silent at the block its
        bit flips; on the USB pair, the gain's step between two frames times T's level"""
        c.machine.pc = P.press(c.machine.m, c.panel.profile, *key(NOTE_KEY))
        c.periods(12)

        def rec(n):
            out = []
            for _ in range(n):
                blk.clear()
                if not c.period():
                    break
                fr = c.last_frame
                vt = struct.unpack(">16I", c.read(SLOT_TRACK, 64))
                us = [c.long(lay["cue_usb"] + 4 * k) for k in range(5)]
                gu = ((-us[2]) & 0xFFFFFFFF) / float(1 << 31) if us[0] and us[3] == 2 + 2 * t else 0.0
                out.append({"bit": (blk.get("mask") or 0) >> t & 1, "trk": blk.get("trk", 0.0), "gu": gu,
                            "lvl": max([word(fr, 116 + 2 * v) for v in range(16) if vt[v] == t], default=0)})
            return out
        steady = rec(12)
        top = max(g["trk"] for g in steady) or 1.0
        lvl0 = max(g["lvl"] for g in steady) or 1
        res = {}
        prev = steady[-1]
        for name, mode, tt in (("on", CUE_BRIGHT, t), ("off", 0, 0), ("on again", CUE_BRIGHT, t),
                               ("moved", CUE_BRIGHT, (t + 1) % 16)):
            c.call(lay["cue_set"], mode, tt)
            if a.brk == "hard":                  # the negative control: the words switched in one frame (before v1.0.1)
                c.poke(lay["cue_route"], struct.pack(">I", 0x100 | tt if mode else 0))
                c.poke(lay["cue_fade_g"], struct.pack(">I", 8))
            run = rec(24)
            seq = [prev] + run
            prev = run[-1]
            flips = [k for k in range(1, len(seq)) if seq[k]["bit"] != seq[k - 1]["bit"]]
            res[name] = {
                "main: T at the flip": round(max((max(seq[k]["trk"], seq[k - 1]["trk"]) / top for k in flips), default=0.0), 4),
                "usb: largest step": round(max(abs(seq[k]["gu"] - seq[k - 1]["gu"]) * max(seq[k]["trk"], seq[k - 1]["trk"])
                                              / top for k in range(1, len(seq))), 4),
                "level: largest step": round(max(abs(seq[k]["lvl"] - seq[k - 1]["lvl"]) for k in range(1, len(seq))) / lvl0, 4),
                "flips at block": flips,
                "T peak by block": [round(g["trk"] / top, 3) for g in run[:20]],
                "usb gain by block": [round(g["gu"], 3) for g in run[:20]],
                "level by block": [g["lvl"] for g in run[:20]]}
            print(f"    fade {name}: {res[name]}", flush=True)
        c.call(lay["cue_set"], 0, 0)
        c.periods(20)
        c.machine.pc = P.release(c.machine.m, c.panel.profile, *key(NOTE_KEY))
        c.periods(20)
        rep["numbers"]["fade"] = {"T peak steady": top, "LEVEL steady": lvl0, **res}
        worst = {k: max(v[k] for v in res.values()) for k in ("main: T at the flip", "usb: largest step", "level: largest step")}
        link("11. the switch's crossfade (cue on, off, on, moved): the main bus's TO MAIN bit flips only while T's block is "
             "silent (at most 2 % of its level), the USB gain steps at most 1/8 of T's level a block, the frame's LEVEL "
             "at most 1/8 of its own",
             all(len(v["flips at block"]) == 1 for v in res.values()) and worst["main: T at the flip"] <= 0.02
             and worst["usb: largest step"] <= 0.13 and worst["level: largest step"] <= 0.13,
             f"worst {worst}; flips {[v['flips at block'] for v in res.values()]}")

    def f32(x):
        return struct.unpack("<f", struct.pack("<f", x))[0]

    def multi_case():
        """links 12.x (2026-12-22, multi-track cue): the note held on T; the cue set to 0, 1 (T), 2 (track 1 and T) and 16
        tracks (cue_setm; its CMD_CUEMASK goes through the sample link at the next UI passes). In every block from the 4th
        on: the DSP's TO MAIN mask at the main-bus loop has the cued bits; the blocks there (after the bus pass) against
        the same blocks at the bus pass's JUMP (before it): the carrier (the lowest cued track) holds the f32 sum of every
        cued block, in track order, every other cued block is 0, every track not cued is untouched; the loop adds no cued
        track (its residual as the mask says). Controls: 0 and 1 cued leave every block exactly as it was; 2 cued leaves
        the 14 others exactly"""
        res = {}
        c.machine.pc = P.press(c.machine.m, c.panel.profile, *key(NOTE_KEY))
        c.periods(12)
        lo = 0 if t != 0 else 1
        for name, mask, mode in (("none", 0, 0), ("one", 1 << t, CUE_BRIGHT), ("two", 1 << lo | 1 << t, CUE_DIM),
                                 ("all16", 0xFFFF, CUE_BRIGHT)):
            c.call(lay["cue_setm"], mode, mask)
            c.periods(40)                        # the switch's fade, the command's way to the DSP
            worst_sum = worst_keep = 0.0
            zeros_bad = 0
            mask_bad = 0
            resid = 0.0
            n = 0
            top = 0.0
            for _ in range(12):
                blk.clear()
                if not c.period():
                    break
                if "pre" not in blk or "at" not in blk:
                    continue
                n += 1
                pre, at = blk["pre"], blk["at"]
                top = max(top, max(abs(x) for x in pre[t]))
                if mask and (blk.get("mask", 0) & mask) != mask:
                    mask_bad += 1
                resid = max(resid, blk.get("resid", 0.0))
                car = (mask & -mask).bit_length() - 1 if mask else -1
                for k in range(16):
                    if k == car:
                        for j in range(64):
                            s = pre[k][j]
                            for q in range(k + 1, 16):
                                if mask >> q & 1:
                                    s = f32(s + pre[q][j])
                            worst_sum = max(worst_sum, abs(at[k][j] - s))
                    elif mask >> k & 1:
                        zeros_bad += sum(1 for x in at[k] if x != 0.0)
                    else:
                        worst_keep = max(worst_keep, max(abs(at[k][j] - pre[k][j]) for j in range(64)))
            res[name] = {"blocks": n, "carrier vs sum": worst_sum, "kept tracks' largest change": worst_keep,
                         "nonzero words in other cued blocks": zeros_bad, "blocks without the mask's bits": mask_bad,
                         "loop residual": resid, "T peak": round(top, 5), "cue_msks": c.long(lay["cue_msks"])}
            print(f"    multi {name} ({mask:#06x}): {res[name]}", flush=True)
        c.call(lay["cue_setm"], 0, 0)
        c.periods(20)
        c.machine.pc = P.release(c.machine.m, c.panel.profile, *key(NOTE_KEY))
        c.periods(20)
        rep["numbers"]["multi"] = res
        for name, what in (("none", "0 cued (control)"), ("one", "1 cued, T (control: no other cued block)"),
                           ("two", f"2 cued, track {lo + 1} and T (the carrier track {lo + 1})"), ("all16", "16 cued (the carrier track 1)")):
            r_ = res[name]
            link(f"12.{name} multi: {what}: the carrier = the cued blocks' sum, the other cued blocks 0, every other block "
                 "untouched, the mask's bits at the main-bus loop, the loop leaves them out",
                 r_["blocks"] >= 8 and r_["carrier vs sum"] <= 1e-6 * max(1.0, r_["T peak"]) and r_["kept tracks' largest change"] == 0.0
                 and r_["nonzero words in other cued blocks"] == 0 and r_["blocks without the mask's bits"] == 0
                 and r_["loop residual"] <= 1e-5 and (name == "none" or r_["T peak"] > FLOOR), str(r_))

    if a.fade_only:
        fade_case()
        return done()
    if a.multi_only:
        multi_case()
        return done()

    # bright first: nothing has fed the send FX yet; then DIM, which since v1.0.1 routes as BRIGHT (the User, 2026-12-04:
    # "audio goes to USB OR main out")
    cued(CUE_BRIGHT, "bright", 1)
    c.call(lay["cue_set"], 0, 0)
    c.periods(20)
    cued(CUE_DIM, "dim", 2)

    c.call(lay["cue_set"], 0, 0)
    c.periods(20)
    ctl = play(a.periods)
    nc = rep["numbers"]["control"] = summary(ctl)
    link("6. off: the frame's +0x2c, 0x80005374 and the DSP's mask back to the settings' word",
         all(g["f2c"] == setting0 & 0xFFFF and g["isr"] == setting0 for g in ctl)
         and all(g.get("mask") == setting0 for g in ctl[2:]),
         f"+0x2c {[hex(x) for x in nc['f2c']]}, masks {[hex(x) for x in nc['masks']]}")
    link("7. control (no cue): the main-bus loop adds track T (the note reaches the main when not cued)",
         nc["sounding blocks"] >= 8 and nc["resid"] is not None and nc["resid"] <= 1e-5 * max(1.0, nc["track"])
         and nc["resid had T been left out"] is not None and nc["resid had T been left out"] >= 0.5,
         f"sounding {nc['sounding blocks']}, residual {nc['resid']}, had T been left out "
         f"{nc['resid had T been left out']} of T; master {nc['master']:.3g}, TDM main {nc['tdm_main']:.3g}")
    link("8. control: track T's sends back (not all 0)", any(nc["sends"]), f"sends {nc['sends'][:6]}")

    # stock's own TO MAIN off for T (the setting, through stock's copy as its menu calls it), then a cue over it
    c.poke(SET_TO_MAIN, struct.pack(">I", setting0 | bit))
    c.call(ROUTE_COPY, SETTINGS)
    c.periods(4)
    stg = play(a.periods)
    ns = rep["numbers"]["setting_run"] = summary(stg)
    link("9. setting: stock's TO MAIN off for T (its copy 0x40025a58, as its menu calls it): the frame's +0x2c has bit "
         "T and the main-bus loop leaves T out (the DSP reads the word the cue writes as stock's own setting)",
         all(g["f2c"] & bit for g in stg) and t_out(ns), f"+0x2c {[hex(x) for x in ns['f2c']]}, residual "
         f"{ns['resid']}, had T been added {ns['resid had T been added']}")
    if a.brk != "nocue":
        c.call(lay["cue_set"], CUE_BRIGHT, t)
    c.periods(20)
    c.call(lay["cue_set"], 0, 0)
    c.periods(20)
    after_isr = c.long(ISR_TO_MAIN)
    link("10. setting: BRIGHT on T over it and off again: 0x80005374 is the setting's word (bit T still set)",
         after_isr == setting0 | bit, f"0x80005374 {after_isr:#x}")
    c.poke(SET_TO_MAIN, struct.pack(">I", setting0))
    c.call(ROUTE_COPY, SETTINGS)
    c.periods(4)
    fade_case()
    multi_case()
    return done()


if __name__ == "__main__":
    raise SystemExit(main())
