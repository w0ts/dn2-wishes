"""CUE to USB on the emulator (csrc/cue/cue.c; docs/design/sampling/cue-usb.md): the gate's `cue` check.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot, the build installed.

    none       keys that are not the cue's (FUNC tapped alone, [TRIG] alone, FUNC + FX, knob A outside cue mode): the cue
               never on, nothing of the cue's writes 0x80005374 or a send cell, cue_usb off; FUNC held + [TRIG 3] with no
               click before is stock's quick mute (mutes, unmutes)
    host       (2026-12-22, the User: "only when someone is connected in overbridge mode (being in overbridge mode is not
               enough)", a USB audio host too) cue mode only with a host's audio stream open (stock's stream words: the
               emulator has no host, so the check sets them): USB CUE chosen, no stream: the click and a half refused;
               the stream open: entered; the stream stopped while cue mode is held with a cue: still on at 0.2 s (the
               second's grace), then left, the cue cleared, 0x80005374 back; the control: a stream in USB MIDI and in
               plain USB AUDIO/MIDI is refused (the stream alone is not enough). Overbridge the same in `ob`
    jank       (2026-12-01, cue mode only with jank as the DAC: full-speed mode 5 with its IN stream, live control's
               host, no Launchpad) the click and a half refused with no live-control host, with no USB audio (usbfs_on
               0, and usbfs_on with the stream stopped): no cue mode, FUNC held + [TRIG] stock's quick mute; accepted
               in USB CUE with a Launchpad (LIVE ON 1, and 3; since 2026-12-05, the User), with all of them, jank declared as the DAC (LIVE ON 2, protocol 15)
               and an older jank alone (LIVE ON 0, the rest of the check). The emulator has no USB host: the
               stream is in_pkts moved at each cue_poll, the host's keepalive lc_at = FRAMES there
    trk        (v1.0.1) [TRK] held, jank as the DAC: nothing cued, every [TRIG] LED stock's; a cued track not selected,
               its key dim magenta (83), the others as with no cue; the selected track cued, its key bright (97);
               cue mode not available (usbfs_on 0, the host's cue kept): stock's
    mode       FUNC clicked, then pressed and held: cue mode, the 16 [TRIG] LEDs all very dim magenta (83)
    fader      (v1.0.1, the User: "audio goes to USB OR main out") B is 127 at power-on; with jank as the DAC and no cue
               cue_usb = main x (127 - B) / 127 (y = main at 0), nothing of the cue's writes 0x80005374 or a send cell;
               not the DAC: cue_usb off (stock's USB OUT)
    dim        [TRIG 3] tapped: DIM on 3: since v1.0.1 as BRIGHT: 0x80005374 and the frame's +0x2c bit 2, the slot's cells
               86..88 = 0; cue_usb (main + 6 / 7 at balance 127), [TRIG 3] bright magenta 97, the other 15 dim (83)
    bright     [TRIG 3] held 0.4 s: BRIGHT: 0x80005374 and the frame's +0x2c bit 2, the slot's cells 86..88 = 0 (voice
               slots 5, 6 made track 3's), the others untouched
    screen     (v1.0.1, csrc/cue/page.c) cue mode held: the cue screen on the glass (the title bar, knob cells A MIX and
               B VOL, nothing else lit: stock's page covered); a MIX turn redraws A's cell only, VOL's B's; knob C
               changes nothing; FUNC let go: stock's page back as it was; PNGs in --png-dir
    knobs      A -20, B -10 in cue mode (v1.0.1: A = MIX, B = VOL): MIX 107, VOL 117, the gains follow MIX; leaving
               cue mode puts them for the settings sector once
    leave      FUNC let go: cue mode off, the cue kept, the [TRIG] LEDs stock's (as with no cue: no purple); a [TRIG]
               afterwards is stock's
    off        BRIGHT held again: no cue, every word back (cue_usb the no-cue fader, jank still the DAC); moved: DIM on 5
               then a tap on 2: DIM on 2 alone
    late       a second press after a second: plain FUNC (stock's quick mute)
    drop       cue mode held with BRIGHT on 3 made by the keys, then jank goes (usbfs_on 0, the stream stops): cue mode
               left, the keys' cue cleared (0x80005374, the frame, cue_usb back), no purple; FUNC still held + [TRIG]
               stock's quick mute; a cue made by CUE SET is cleared too when jank goes (2026-12-06)
    usb        mode 5, a known pattern in the receive halves: DIM B 0 main exactly, B 127 the track exactly, B 64 the
               blend, main + the track both full (1.1.0), B 32 / 96 one side faded, the sum saturated; BRIGHT B 64
               the same; the cue off: stock's USB OUT again; jank as the DAC, no cue: B 0 main
               exactly, B 64 main (full), B 96 main x 31 / 63, B 127 silence; DIM B 64 the blend; jank gone: stock's USB OUT
    live       LIVE STATUS protocol 24 (LC_DACVOL 17, 2026-12-11; LC_APP 18, 2026-12-17; LC_OBCUE 21, 2026-12-20; no new bytes), 131 bytes, 125..130 (cue mode, mode, mask, A, B); CUE SET 76 forms, refusals
    persist    (v1.0.1) the +Drive served here: power-on reads MIX / VOL back; a put made before it was ready (its
               sector count 0) is written once the sectors are read (WSET word 4, the flags kept, DN2S's words 4.. 0);
               turns in cue mode write nothing while FUNC is held and WSET + DN2S once when it is let go; no turn, no
               write; an earlier build's WSET leaves the defaults
    xfade      (v1.0.1) the switch's crossfade on the USB pair (mode 5, the known pattern): cue on, off, moved to
               another track, each frame's pair read: no step between two frames above 1/8 of the track's level
               (+ 4 LSB); the switch done in 17 frames (20 with the CUE SET's own latency)
    ob         (2026-12-20) Overbridge (the mode word 6, USB CUE off): with no Overbridge stream cue mode unavailable and the
               click and a half refused (2026-12-22); with the stream: cue mode entered, the cue off main and the sends,
               cue_route the cued track (the builder copies its pair: T1..T6 the slot words, T7..T16 the
               record pairs), MIX / VOL turned and reported, uncue and the mode left restore (the builder's copy
               onto 40 / 41: check_stocklink obcue); the stream stopped with a cue and H = CUE: after the second cue mode
               left, the cue cleared, the cue output's OFF queued
    cost       the instructions of cue_frame a frame (no cue, the no-cue fader, BRIGHT) and of cue_key an item

Usage (bench): python -u scripts/emu_cue.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT] [--png-dir D]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import re
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L8 = importlib.import_module("emu_live_ctl8")

SETTINGS = 0x42432A61
SET_TO_MAIN = SETTINGS + 264
MUTE = 0x42432A85
ISR_TO_MAIN, USB_BYTES = 0x80005374, 0x80005362
FRAME = 0x80005E60
KIT_PTR, VOICE_SOUND = 0x800052A0, 0x800052A8
MIRROR, TARGET = 0x800068E4 + 34, 0x80003AF0 + 34
SENDS = (86, 87, 88)
REC_OBJ, RO_GRID, GRID_SET = 0x446488C8, 624, 0x40055D48
K_FUNC, K_FX, K_TRIG1, K_TRK = 17, 5, 25, 16
UI_TRACK = 0x42432A6C                                   # the selected track (perf.c, cue.c)
USB_MODE = 0x4058F2A8                                   # stock's USB mode word (5 USB AUDIO/MIDI, USB CUE underneath)
OB_IN_ON, AM_IN_ON = 0x4030628C, 0x4058EEDC         # stock's stream words (SET_INTERFACE): Overbridge IN on, USB AUDIO IN on
USB_SETTING = 0x405CE898                                # stock's saved USB setting byte (2 USB AUDIO/MIDI; USB CUE with WSET bit 12)
LED_TRIG0 = 26
BLK_READ, BLK_WRITE = 0x4012C87A, 0x4012CA60            # the +Drive's sector read / write (jump.c)
BLK_READY, BLK_SECTORS = 0x4461C68C, 0x4461C6B0
SET_SECTOR, WSET_SECTOR = 0x6FF000, 0x5FFD00            # DN2S (upstream's), WSET (Wishes' settings: the cue's word 4)
WSET_MAGIC, CUE_TAG = 0x57534554, 0x43550000


def wset_sector(bits: int, cue_word: int) -> bytes:
    """WSET as jump.c writes it: magic, version 1, the flags, ~magic ^ version ^ flags; the cue's word and its
    complement in words 4, 5 (0, 0: none, as an earlier build writes it)"""
    w = [WSET_MAGIC, 1, bits & 0xFFFFFFFF, 0, cue_word, (~cue_word & 0xFFFFFFFF) if cue_word else 0] + [0] * 122
    w[3] = (~w[0] ^ w[1] ^ w[2]) & 0xFFFFFFFF
    return struct.pack(">128I", *w)
LED_CUED = 97                                           # cue mode: the cued track's [TRIG], magenta brightest
LED_IDLE = 83                                           # ... the other 15 (all 16 with no cue), magenta level 2


def trig_purple(lv, t):
    """cue mode's [TRIG] LEDs: track t's (2, 97), the other 15 (2, 83)"""
    return all(lv[LED_TRIG0 + k] == [2, LED_CUED if k == t else LED_IDLE] for k in range(16))


DL_E, DL_N, DL_MAX, DL_RATE = 48, 340, 40, 20             # csrc/livectl/dbglog.c
DL_CMD = 100                                              # (2026-12-11: not 77, which is MOVE on link 9: csrc/sampler/lib.c)
L1 = importlib.import_module("emu_live_ctl")
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01])       # link.c's sx_hdr


def link_rx(r, cmd: int, args: bytes):
    """CMD as the USB host's SysEx frame through link.c smp_rx (the real routing, not lc_rx) -> (status, data)"""
    c = r.c
    msg = HDR + L1.pack7(bytes([0x12, 0x34, cmd]) + args) + b"\xF7"
    c.poke(L8.SCRATCH, msg)
    r.sent.clear()
    c.call(r.lay["smp_rx"], L8.SCRATCH, len(msg), 2)
    if not r.sent:
        return None, b""
    out = L1.unpack7(r.sent[-1][6:-1])
    if len(out) < 4 or out[2] != cmd | 0x80:
        return None, b""
    return out[3], bytes(out[4:])


def dl_entries(c, lay, first: int, last: int) -> list[tuple[int, int, int, int, bytes]]:
    """dbglog.c's entries FIRST .. LAST - 1 as (number low half, source, FRAMES, length, bytes)"""
    out = []
    for k in range(first, last):
        e = c.read(lay["dl_ring"] + (k % DL_N) * DL_E, DL_E)
        out.append((struct.unpack(">H", e[2:4])[0], e[1], struct.unpack(">I", e[4:8])[0], e[0], bytes(e[8:8 + e[0]])))
    return out


def debug_log(r, lay, rd32, check) -> None:
    """100 DEBUG LOG (2026-12-11): a host's line kept as sent with its number and FRAMES; no bytes or 41 refused (status 2);
    over 20 a second counted as dropped, status 0; with USB CUE active our own line once a second (source 1, format 1,
    the USB mode word 5 last)"""
    c = r.c
    seq0, drop0 = rd32(lay["dl_seq"]), rd32(lay["dl_dropped"])
    line = bytes([0x10, 1, 2, 3, 0xFE])
    s1, d1 = r.rx(DL_CMD, line)
    seq1 = rd32(lay["dl_seq"])
    got = dl_entries(c, lay, seq1 - 1, seq1)[0] if seq1 > seq0 else None
    k1 = struct.unpack(">I", bytes(d1[:4]))[0] if len(d1) >= 8 else None
    check("debuglog: 100 keeps a host line as sent (source 0, its length, its number in the answer)",
          s1 == 0 and got is not None and got[1] == 0 and got[3] == len(line) and got[4] == line and k1 == seq1 - 1
          and got[0] == (k1 & 0xFFFF),
          f"st {s1} answer {bytes(d1).hex()} seq {seq0}->{seq1} entry {got}")
    # through link.c as a host sends it (2026-12-11: the first checks called lc_rx directly and missed that link.c gave
    # 77 to MOVE): 100 lands in the log; 77 does not (it is MOVE's, link 9)
    seq_a = rd32(lay["dl_seq"])
    s_l, d_l = link_rx(r, DL_CMD, line)
    seq_b = rd32(lay["dl_seq"])
    s_m, _ = link_rx(r, 77, bytes([0xFF, 0xFF, 0xFF]))       # MOVE entry 65535: refused by MOVE (status 1)
    seq_c = rd32(lay["dl_seq"])
    check("debuglog: through link.c smp_rx, 100 is kept (status 0, one entry); 77 is MOVE's (refused there, status 1), "
          "never the log's", s_l == 0 and seq_b == seq_a + 1 and s_m == 1 and seq_c == seq_b,
          f"100: st {s_l} seq {seq_a}->{seq_b}; 77: st {s_m} seq {seq_c}")
    s_empty, _ = r.rx(DL_CMD, b"")
    s_long, _ = r.rx(DL_CMD, bytes(DL_MAX + 1))
    s_max, _ = r.rx(DL_CMD, bytes(range(DL_MAX)))
    check("debuglog: no bytes and 41 bytes refused (status 2), 40 bytes kept",
          s_empty == 2 and s_long == 2 and s_max == 0, f"st {s_empty} {s_long} {s_max}")
    f0, seq2, drop2 = rd32(L8.FRAMES), rd32(lay["dl_seq"]), rd32(lay["dl_dropped"])
    sts = [r.rx(DL_CMD, bytes([0x10, i]))[0] for i in range(30)]
    f1 = rd32(L8.FRAMES)
    kept, dropped = rd32(lay["dl_seq"]) - seq2, rd32(lay["dl_dropped"]) - drop2
    ours_in = [e for e in dl_entries(c, lay, seq2, seq2 + kept) if e[1] == 1]
    windows = 2 + (f1 - f0) // 1500
    check("debuglog: 30 lines at once: every answer status 0, kept + dropped = 30 (ours aside), at most 20 a second kept",
          all(s == 0 for s in sts) and kept - len(ours_in) + dropped == 30 and kept - len(ours_in) <= DL_RATE * windows
          and dropped > 0, f"kept {kept} (ours {len(ours_in)}), dropped {dropped}, FRAMES {f0}->{f1}, dropped before {drop0}")
    seq3, fa = rd32(lay["dl_seq"]), rd32(L8.FRAMES)
    while rd32(L8.FRAMES) - fa < 3200:
        c.periods(50)
    seq4 = rd32(lay["dl_seq"])
    ours = [e for e in dl_entries(c, lay, seq3, seq4) if e[1] == 1]
    gaps = [b[2] - a[2] for a, b in zip(ours, ours[1:])]
    check("debuglog: USB CUE active: our line once a second (source 1, format 1, 25 bytes, the USB mode word 5 last)",
          rd32(lay["cue_dac"]) >> 24 == 1 and len(ours) >= 2 and all(e[3] == 25 and e[4][0] == 1 and e[4][-4:] ==
          b"\x00\x00\x00\x05" for e in ours) and all(1500 <= g < 1700 for g in gaps),
          f"cue_dac {rd32(lay['cue_dac']) >> 24}, ours {[(e[2], e[4].hex()) for e in ours]}, gaps {gaps}")


def ob_offsets(t: int) -> int:
    """obf_cue's source for track T (0..15) as L offset << 16 | R offset: the L and R byte offsets in a 140-byte Overbridge sample (T1..T6:
    the low 3 bytes of the receive-slot words 2 + 2t, 3 + 2t; T7..T16: the reply record pair t - 6 at 56 + 6 (t - 6))"""
    lo = 9 + 8 * t if t < 6 else 56 + 6 * (t - 6)
    return lo << 16 | (lo + 4 if t < 6 else lo + 3)


def overbridge(c, lay, report, h) -> None:
    """(2026-12-20, the User: "bind cue output an overbridge output", for the Fades DJ app) the USB mode word 6
    (Overbridge), USB CUE off: cue mode entered; a cue takes the track off main and its sends exactly as in USB CUE;
    (no USB pair: skl_usbout runs in mode 5 only); cue_route names the track whose pair the builder copies onto 40 / 41 (csrc/obfast
    obf_cue, proved by check_stocklink obcue); MIX / VOL turn and stay reported; uncue and the mode left restore.
    LIVE ON's bit 5 (LC_OBCUE, protocol 21) taken and cleared. H: main's helpers (check, rd32, jank, enter, tap, leave,
    cue, on, usbw, state, base, cells, knob, vol_bal, writes, rx)"""
    check, rd32, cue, cells, base = h["check"], h["rd32"], h["cue"], h["cells"], h["base"]

    def mode(m):
        c.poke(USB_MODE, struct.pack(">I", m))
        c.machine.flush()

    def avail():
        return c.read(lay["cue_avail"], 1)[0]

    def ob():                                           # the offsets obf_cue copies from, by cue_route (0: none)
        rt = rd32(lay["cue_route"])
        return ob_offsets(rt & 15) if rt & 0x100 else 0

    def cue_on(t):
        h["enter"]()
        h["tap"](t)
        h["leave"]()
        c.periods(30)

    def ob_stream(on):                                  # an Overbridge client's stream (stock's IN-on word, held by cue_poll's hook)
        h["sim"]["ob"] = bool(on)
        c.poke(OB_IN_ON, struct.pack(">I", int(on)))
        c.machine.flush()

    h["jank"](chosen=False)
    ob_stream(False)
    mode(6)
    c.periods(20)
    n0 = rd32(lay["cue_refused"])
    h["enter"]()
    on_n = h["on"]()
    h["leave"]()
    check("ob: mode 6 with no Overbridge client (0x4030628c 0): cue mode unavailable (cue_avail 0), the click and a half "
          "refused (2026-12-22, the User: \"being in overbridge mode is not enough\")",
          avail() == 0 and on_n == 0 and rd32(lay["cue_refused"]) == n0 + 1,
          f"avail {avail()} on {on_n} refused {n0}->{rd32(lay['cue_refused'])}")
    c.periods(1600)                                     # (the refused hold's quick release armed a click: let it lapse)
    ob_stream(True)
    c.periods(20)
    h["writes"].clear()
    st0 = h["state"]()
    check("ob: mode 6, an Overbridge client streaming, no cue: cue mode available (cue_avail 1), USB CUE not (cue_dac 0), no route (nothing copied), nothing of the "
          "cue's written, 0x80005374 and the frame as before",
          avail() == 1 and c.read(lay["cue_dac"], 1)[0] == 0 and ob() == 0 and not h["writes"]
          and st0["isr"] == base["isr"] and st0["f2c"] == base["f2c"],
          f"avail {avail()} dac {c.read(lay['cue_dac'], 1)[0]} ob {ob():#x} writes {h['writes'][:4]} {st0}")
    snd3 = rd32(KIT_PTR) + 52 + 1163 * 2
    vs_saved = {b: rd32(VOICE_SOUND + 4 * b) for b in (5, 6)}
    for b in (5, 6):                                    # voice slots 5 and 6 made track 3's, as the DIM part
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", snd3))
    c.periods(10)
    h["enter"]()
    entered = h["on"]()
    h["tap"](2)
    c.periods(30)
    st = h["state"]()
    check("ob: the click and a half in mode 6 -> cue mode; [TRIG 3] -> DIM on track 3", entered == 1 and
          cue() == (1, 2), f"on {entered} cue {cue()}")
    check("ob: track 3 off main: 0x80005374 = settings + 264 | bit 2, the frame's +0x2c too, the settings untouched",
          st["isr"] == base["set"] | 4 and st["f2c"] == (base["f2c"] | 4) and st["set"] == base["set"], str(st))
    check("ob: track 3's slots: cells 86..88 = 0; the others' = the target's", all(
        cells(b, MIRROR) == [0, 0, 0] for b in (5, 6)) and all(cells(b, MIRROR) == cells(b, TARGET)
                                                              for b in range(16) if b not in (5, 6)),
          str([cells(b, MIRROR) for b in (5, 6)]))
    check("ob: the route = track 3's pair (receive-slot words 6 / 7: offsets 25, 29)",
          ob() == ob_offsets(2) == 25 << 16 | 29,
          f"cue_usb {[hex(x) for x in h['usbw']()]} pair {ob():#x}")
    vb = h["vol_bal"]()
    h["knob"](0, -8)                                    # A: MIX
    h["knob"](5, -4)                                    # F: VOL
    check("ob: knobs A / F in cue mode turn MIX / VOL (LIVE STATUS 129 / 130 report them), the route unchanged",
          h["vol_bal"]() == (max(vb[0] - 4, 0), max(vb[1] - 8, 0)) and ob() == ob_offsets(2),
          f"{vb} -> {h['vol_bal']()} {h['usbw']()}")
    # (2026-12-21) OUT = HP MIX in Overbridge: the cue output's CMD_CUEOUT queued once, again only after half a second;
    # OUT = MAIN queues the OFF one (the DSP's blend: scripts/sharc_cueout_step.py)
    outs0, cmds0 = rd32(lay["cue_outs"]), rd32(lay["smp_cmds"])
    h["knob"](7, 4)                                     # H: the outputs -> CUE
    c.periods(20)
    outs1, cmds1 = rd32(lay["cue_outs"]), rd32(lay["smp_cmds"])
    c.periods(200)
    outs2 = rd32(lay["cue_outs"])
    c.periods(600)
    outs3 = rd32(lay["cue_outs"])
    h["knob"](7, -4)
    c.periods(20)
    outs4 = rd32(lay["cue_outs"])
    c.periods(800)
    outs5 = rd32(lay["cue_outs"])
    check("ob: knob H -> the outputs CUE in mode 6: one CMD_CUEOUT queued (cue_outs +1, smp_cmds +1), none more for 200 "
          "frames, again within the half second; OUT back to MAIN: one more (the OFF), then none",
          outs1 == outs0 + 1 and cmds1 >= cmds0 + 1 and outs2 == outs1 and outs3 >= outs2 + 1 and outs4 == outs3 + 1
          and outs5 == outs4, f"cue_outs {outs0} {outs1} {outs2} {outs3} {outs4} {outs5} smp_cmds {cmds0} {cmds1}")
    h["leave"]()
    c.periods(10)
    check("ob: FUNC let go -> cue mode off, the cue kept", h["on"]() == 0 and cue() == (1, 2),
          f"on {h['on']()} cue {cue()}")
    prev = 2
    for t, want in ((5, 49 << 16 | 53), (6, 56 << 16 | 59), (15, 110 << 16 | 113)):
        h["enter"]()                                    # (2026-12-22, several cued: the old one out, the new one in)
        h["tap"](prev)
        h["tap"](t)
        h["leave"]()
        c.periods(30)
        prev = t
        check(f"ob: the cue moved to track {t + 1} -> its pair {want:#x} (its pair in the 140-byte sample), off main "
              f"(bit {t} only)", cue() == (1, t) and h["cuem"]() == 1 << t and ob() == ob_offsets(t) == want
              and rd32(ISR_TO_MAIN) == base["set"] | 1 << t,
              f"cue {cue()} pair {ob():#x} isr {rd32(ISR_TO_MAIN):#x}")
    # (2026-12-22) multi-track cue in Overbridge: T6 and T10 join T16 -> the carrier T6 (the lowest): its pair is the one
    # obf_cue copies (the DSP sums the others into its block), all three off main; then both out again: T16 alone
    h["enter"]()
    h["tap"](5)
    h["tap"](9)
    h["leave"]()
    c.periods(30)
    m3 = 1 << 5 | 1 << 9 | 1 << 15
    ok3 = h["cuem"]() == m3 and cue() == (1, 5) and ob() == ob_offsets(5) and rd32(ISR_TO_MAIN) == base["set"] | m3
    d3 = f"mask {h['cuem']():#x} cue {cue()} pair {ob():#x} isr {rd32(ISR_TO_MAIN):#x}"
    h["enter"]()
    h["tap"](5)
    h["tap"](9)
    h["leave"]()
    c.periods(30)
    check("ob: T6 and T10 join T16 -> mask 0x8220, the carrier T6's pair copied, all three off main; both out -> T16 "
          "alone again (its pair, bit 15 only)", ok3 and h["cuem"]() == 1 << 15 and ob() == ob_offsets(15)
          and rd32(ISR_TO_MAIN) == base["set"] | 1 << 15, f"{d3}; then mask {h['cuem']():#x} pair {ob():#x}")
    cue_on(15)
    st = h["state"]()
    check("ob: [TRIG 16] again -> no cue; 0x80005374 and the frame's +0x2c back to the settings', no route (nothing "
          "copied), the sends back", cue() == (0, 0) and st["isr"] == base["set"] and st["f2c"] == base["f2c"] and ob() == 0
          and all(cells(b, MIRROR) == cells(b, TARGET) for b in range(16)), f"cue {cue()} {st} ob {ob()}")
    # (2026-12-22) the Overbridge client goes (its stream stopped) with a cue and H = CUE: cue mode left after the
    # second's grace, the cue cleared, the cue output's OFF queued (MAIN OUT and the headphones stock's)
    h["enter"]()
    h["tap"](2)
    h["knob"](7, 4)                                     # H: CUE
    c.periods(30)
    held_o = (h["on"](), cue(), c.read(lay["cue_out"], 1)[0])
    outs0, d0 = rd32(lay["cue_outs"]), rd32(lay["cue_drops"])
    ob_stream(False)
    c.periods(300)
    grace = (h["on"](), cue(), avail())
    c.periods(1300)
    st = h["state"]()
    lost = (h["on"](), cue(), avail(), rd32(lay["cue_drops"]))
    outs1 = rd32(lay["cue_outs"])
    h["leave"]()
    c.periods(800)
    outs2 = rd32(lay["cue_outs"])
    check("ob: cue mode held, DIM on 3, H = CUE, the Overbridge client goes (0x4030628c 0): still on 0.2 s on (the "
          "grace), then cue mode left, the cue cleared, track 3 back on main, no route, the cue output OFF (sent, then "
          "no more half-second resends: it is off)", held_o == (1, (1, 2), 1) and grace == (1, (1, 2), 1)
          and lost == (0, (0, 0), 0, d0 + 1) and st["isr"] == base["set"] and ob() == 0 and outs1 > outs0
          and outs2 == outs1, f"held {held_o} grace {grace} lost {lost} {st} ob {ob():#x} outs {outs0}->{outs1}->{outs2}")
    c.poke(lay["cue_out"], bytes([0]))                  # H back to NORMAL for what follows (the screen is not open)
    ob_stream(True)
    c.periods(20)
    cue_on(2)
    mode(2)                                             # Overbridge left (USB MIDI): the cue cleared, as USB CUE left
    c.periods(30)
    st = h["state"]()
    check("ob: a cue set, then mode 6 left (USB MIDI) -> the cue cleared, cue mode unavailable, track 3 back on main, "
          "no route (nothing copied)", cue() == (0, 0) and avail() == 0 and st["isr"] == base["set"] and ob() == 0,
          f"cue {cue()} avail {avail()} {st} ob {ob()}")
    # LIVE ON's bit 5 (LC_OBCUE, protocol 21): the host asks for the cue pair on 40 / 41 (the copy itself: obcue)
    s_on, d_on = h["rx"](44, bytes([1, 0x20]))
    on_on = c.read(lay["lc_on"], 1)[0]
    s_off, _d = h["rx"](44, bytes([2]))
    on_off = c.read(lay["lc_on"], 1)[0]
    check("ob: LIVE ON {1, 0x20} (LC_OBCUE) taken: status 0, protocol 24, byte 1 = 0x20, lc_on 0x20; LIVE OFF clears it",
          s_on == 0 and len(d_on) == 131 and d_on[0] == 24 and d_on[1] == 0x20 and on_on == 0x20 and s_off == 0
          and on_off == 0, f"status {s_on} {d_on[:2].hex()} lc_on {on_on:#x}; off {s_off} lc_on {on_off:#x}")
    for b, v in vs_saved.items():
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", v))
    ob_stream(False)
    mode(5)
    c.periods(20)
    report["ob"] = {"passed": True}


CUE_SOURCES = HERE.parent / "csrc" / "cue"
_DEFINED = re.compile(r"^(?:static\s+)?(?:__attribute__\(\([^)]*\)\)\s+)?(?:const\s+)?\w+[\s*]+(\w+)\s*\([^;]*$", re.M)


def cue_code_spans(syms: dict, span) -> list[tuple[int, int]]:
    """the address spans of every function defined in csrc/cue/*.c that the chunk has (the static ones too; a name
    another file also defines counts once, wherever the chunk put it)"""
    names = {m.group(1) for f in sorted(CUE_SOURCES.glob("*.c")) for m in _DEFINED.finditer(f.read_text())}
    spans = sorted(span(n) for n in names if n in syms)
    if not any(syms[n] == lo for n in ("cue_frame", "cue_key") for lo, _hi in spans):
        raise SystemExit(f"cue_code_spans: cue_frame / cue_key not among {sorted(names)[:8]}")
    return spans


def main() -> int:  # noqa: C901, PLR0915
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    p.add_argument("--png-dir", default="out/cue-screens", help="the cue screen's PNGs")
    a = p.parse_args()
    a.stock = False
    r = L8.Rig(a)
    c, uc = r.c, r.uc
    from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_WRITE
    lay = r.lay
    need = [n for n in ("cue_key", "cue_frame", "cue_state", "cue_rx", "cue_led_claims", "cue_md", "cue_setm", "cue_msks") if n not in lay]
    if need:
        print(f"FAIL: not in the layout: {need}")
        return 1
    syms = json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["c_text_symbols"]
    order = sorted(syms.items(), key=lambda x: x[1])

    def span(name):
        lo = syms[name]
        return lo, next(v for k, v in order if v > lo)

    fails: list[str] = []
    report: dict = {}

    def check(what: str, ok: bool, detail: str = "") -> None:
        print(f"  {'PASS' if ok else 'FAIL'}  {what}" + (f"  ({detail})" if detail else ""), flush=True)
        if not ok:
            fails.append(what)

    def rd32(va):
        return struct.unpack(">I", c.read(va, 4))[0]

    def rd16(va):
        return struct.unpack(">H", c.read(va, 2))[0]

    # the cue's code: its writes to stock's words, its instructions, the items it dropped
    # (2026-12-29) the spans of the functions csrc/cue/*.c defines, not [the lowest cue_*, the highest cue_*'s end):
    # cue_visible / cue_draw link at the chunk's start and cue_choose near its end, so that range held 2,361 other
    # functions, sm_fast's sk_half among them, whose smoother pairs (0x80006908..) failed "none" and "fader"
    cue_spans = cue_code_spans(syms, span)
    writes: list = []

    def on_write(uc_, access, address, size, value, user):
        pc = uc_.reg_read(r.K.UC_M68K_REG_PC)
        if any(lo <= pc < hi for lo, hi in cue_spans):
            writes.append((address, size, value))
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=ISR_TO_MAIN, end=ISR_TO_MAIN + 3)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=USB_BYTES, end=USB_BYTES + 3)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=MIRROR, end=MIRROR + 202 * 16)
    cost = {"frame_calls": 0, "frame_instr": 0, "frame_max": 0, "cur": 0, "key_calls": 0, "key_instr": 0, "key_max": 0,
            "kcur": 0}
    flo, fhi = span("cue_frame")
    klo, khi = span("cue_key")

    def on_frame_ins(uc_, address, size, user):
        cost["frame_instr"] += 1
        cost["cur"] += 1

    def on_frame_in(uc_, address, size, user):
        cost["frame_max"] = max(cost["frame_max"], cost["cur"])
        cost["cur"] = 0
        cost["frame_calls"] += 1

    def on_key_ins(uc_, address, size, user):
        cost["key_instr"] += 1
        cost["kcur"] += 1

    def on_key_in(uc_, address, size, user):
        cost["key_max"] = max(cost["key_max"], cost["kcur"])
        cost["kcur"] = 0
        cost["key_calls"] += 1
    uc.hook_add(UC_HOOK_CODE, on_frame_ins, begin=flo, end=fhi - 1)
    uc.hook_add(UC_HOOK_CODE, on_frame_in, begin=flo, end=flo)
    uc.hook_add(UC_HOOK_CODE, on_key_ins, begin=klo, end=khi - 1)
    uc.hook_add(UC_HOOK_CODE, on_key_in, begin=klo, end=klo)
    # v1.0.1: cue_fade (rectrig.c ms_frame, every frame): its instructions a call, the most
    fade = {"calls": 0, "cur": 0, "max": 0}
    falo, fahi = span("cue_fade")

    def on_fade_ins(uc_, address, size, user):
        fade["cur"] += 1
        fade["max"] = max(fade["max"], fade["cur"])

    def on_fade_in(uc_, address, size, user):
        fade["cur"] = 0
        fade["calls"] += 1
    uc.hook_add(UC_HOOK_CODE, on_fade_ins, begin=falo, end=fahi - 1)
    uc.hook_add(UC_HOOK_CODE, on_fade_in, begin=falo, end=falo)
    # the mode-5 USB fill (stocklink skl_usbout with its helpers skl_ch, skl_reads): instructions a call, the last call's
    uso = {"cur": 0, "last": 0, "calls": 0}
    ulo, uhi = syms["skl_usbout"], span("skl_reads")[1]

    def on_uso_ins(uc_, address, size, user):
        uso["cur"] += 1

    def on_uso_in(uc_, address, size, user):
        uso["last"], uso["cur"] = uso["cur"], 0
        uso["calls"] += 1
    uc.hook_add(UC_HOOK_CODE, on_uso_ins, begin=ulo, end=uhi - 1)
    uc.hook_add(UC_HOOK_CODE, on_uso_in, begin=ulo, end=ulo)
    # jank as the DAC, simulated (no USB host on the emulator): at each cue_poll the IN stream's packet counter moves
    # and the host's keepalive refreshes the lease
    IN_PKTS = lay["usbfs_rec"] + 0x64
    sim = {"stream": False, "host": False, "am": False, "ob": False, "am_cleared": 0, "ob_cleared": 0}

    def on_poll(uc_, address, size, user):
        # (2026-12-22) a host keeping its audio stream open: stock's stream word held at 1 at each cue_poll (the emulator
        # has no host, and stock's own stream code may stop it there); each time it was found cleared is counted
        for k, va in (("am", AM_IN_ON), ("ob", OB_IN_ON)):
            if sim[k]:
                if bytes(uc_.mem_read(va, 4)) == bytes(4):
                    sim[k + "_cleared"] += 1
                uc_.mem_write(va, struct.pack(">I", 1))
        if sim["stream"]:
            n = struct.unpack(">I", bytes(uc_.mem_read(IN_PKTS, 4)))[0]
            uc_.mem_write(IN_PKTS, struct.pack(">I", (n + 1) & 0xFFFFFFFF))
        if sim["host"]:
            uc_.mem_write(lay["lc_at"], bytes(uc_.mem_read(L8.FRAMES, 4)))
    # (2026-12-05) the USB link's notes (usbnote.c un_poll) are not this check's (gate step usbnote has them): the switch
    # words set here would put "USB CUE" in the MESSAGE box over the cue screen; un_poll returns at once
    def skip_un(uc_, address, size, user):
        sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
        uc_.reg_write(r.K.UC_M68K_REG_A7, sp + 4)
        uc_.reg_write(r.K.UC_M68K_REG_PC, struct.unpack(">I", bytes(uc_.mem_read(sp, 4)))[0])
    uc.hook_add(UC_HOOK_CODE, skip_un, begin=lay["un_poll"], end=lay["un_poll"])
    plo, _ = span("cue_poll")
    uc.hook_add(UC_HOOK_CODE, on_poll, begin=plo, end=plo)
    c.machine.flush()

    def jank(usbfs=None, stream=None, host=None, live=None, chosen=None):
        """(2026-12-05, USB CUE) chosen: True USB CUE chosen in USB CONFIG (stock's setting byte 2, WSET bit 12, the mode
        word 5); False: the bit off (the setting and the mode word as they are). usbfs: 1 USB CUE by the automatic switch
        (the mode word 5, usbfs_saved 6, usbfs_on 1); 0: the switch gone (usbfs_saved 0, usbfs_on 0; the mode word as it
        is: a saved USB AUDIO/MIDI). stream: the host's audio stream (stock's IN-on word 0x4058eedc, read by the cue since
        2026-12-22; and the simulated IN packets); host: live control's keepalive
        (off: lc_at 0); live: LIVE ON's byte (0 jank alone, 1 with a Launchpad)"""
        if chosen is not None:
            bits = rd32(lay["set_bits"])
            c.poke(lay["set_bits"], struct.pack(">I", bits | 0x1000 if chosen else bits & ~0x1000))
            if chosen:
                c.poke(USB_SETTING, bytes([2]))
                c.poke(USB_MODE, struct.pack(">I", 5))
        if usbfs is not None:
            c.poke(lay["usbfs_on"], struct.pack(">I", int(usbfs)))
            c.poke(lay["usbfs_saved"], struct.pack(">I", 6 if usbfs else 0))
            if usbfs:
                c.poke(USB_MODE, struct.pack(">I", 5))
        if stream is not None:
            sim["stream"] = sim["am"] = bool(stream)
            c.poke(AM_IN_ON, struct.pack(">I", int(stream)))
        if host is not None:
            sim["host"] = host
            if not host:
                c.poke(lay["lc_at"], bytes(4))
        if live is not None:
            r.rx(44, bytes([1, live]))
        c.machine.flush()
        c.periods(1600 if stream is False else 20)

    def lc_on():
        return c.read(lay["lc_on"], 1)[0]

    def cue():
        """(mode, the carrier: the lowest cued track); (0, 0) with none (2026-12-22: cue_state is the mask)"""
        m = rd16(lay["cue_state"])
        return (c.read(lay["cue_md"], 1)[0], (m & -m).bit_length() - 1) if m else (0, 0)

    def cuem():
        return rd16(lay["cue_state"])

    def usb():
        return tuple(c.read(USB_BYTES, 4))

    def leds():
        return r.leds()

    def voices_of(t):
        snd = rd32(KIT_PTR) + 52 + 1163 * t
        return [b for b in range(16) if rd32(VOICE_SOUND + 4 * b) == snd]

    def cells(b, base):
        return [rd16(base + 202 * b + 2 * s) for s in SENDS]

    def snapshot_state():
        return {"isr": rd32(ISR_TO_MAIN), "f2c": rd16(FRAME + 0x2C), "f2e": rd16(FRAME + 0x2E), "usb": usb(),
                "set": struct.unpack(">I", c.read(SET_TO_MAIN, 4))[0], "mute": rd32(MUTE)}

    def cost_snap():
        return dict(cost)

    def usbw():
        return [rd32(lay["cue_usb"] + 4 * k) for k in range(5)]

    # the glass (y 0 at the top: canvas y = 63 - glass y) and its PNGs (the cue screen, csrc/cue/page.c)
    c.panel.png_dir = pathlib.Path(a.png_dir)

    def glass():
        f = c.panel.capture.frames
        return frozenset(c.panel.panel.lit(bytes(f[-1]))) if f else frozenset()

    def shot(name):
        return c.panel.screen(name)

    def region(g, x0, x1, y0, y1):
        return frozenset(p for p in g if x0 <= p[0] <= x1 and y0 <= p[1] <= y1)

    def screen_of(g):
        """the cue screen's parts on the glass (2026-12-21, the redesign: csrc/cue/page.c): the title bar (glass y 0..8,
        stock's bar inverted round the text), the MIX slider (MAIN / CUE, the rail at glass y 22 from x 26 to 102, the
        thumb, the cue's share 'CUE n%' under it, 2026-12-22: y 12..35), the bottom row's cells of knobs E..H (y 36..63; 2026-12-21, the User's layout):
        E empty since 2026-12-22 (x 0..31, y 44..63: no pixel lit; the User: "remove the knob displayed on E"), F VOL (x 32..63), G USB (x 64..95), H the outputs CUE / NORMAL (x 96..127), and the
        rest: the dark row under the bar (y 9..11)"""
        bar = region(g, 0, 127, 0, 8)
        return {"bar_lit": len(bar), "bar_text_dark": 9 * 29 - len(region(g, 2, 30, 0, 8)),
                "slider": len(region(g, 0, 127, 12, 35)), "rail": len(region(g, 26, 102, 22, 22)),
                "mix": len(region(g, 0, 31, 44, 63)), "vol": len(region(g, 32, 63, 36, 63)),
                "usb": len(region(g, 64, 95, 36, 63)), "main": len(region(g, 96, 127, 36, 63)),
                "rest": len(region(g, 0, 127, 9, 11))}

    def screen_ok(sc):
        return (sc["bar_lit"] >= 0.75 * 128 * 9 and sc["bar_text_dark"] >= 10 and sc["slider"] >= 40
                and sc["rail"] >= 60 and sc["mix"] == 0 and sc["vol"] >= 20 and sc["main"] >= 20 and sc["usb"] >= 20
                and sc["rest"] == 0)

    def slider_area(g):                                 # the slider and E's MIX value
        return region(g, 0, 127, 12, 35) | region(g, 0, 31, 36, 63)

    def vol_area(g):                                    # F
        return region(g, 32, 63, 36, 63)

    def out_area(g):                                    # H: the outputs, CUE / NORMAL
        return region(g, 96, 127, 36, 63)

    def usb_area(g):                                    # G: USB
        return region(g, 64, 95, 36, 63)

    def vol_bal():
        return c.read(lay["cue_vol"], 1)[0], c.read(lay["cue_bal"], 1)[0]

    def on_():
        return c.read(lay["cue_on"], 1)[0]

    def knob(enc, delta, n=4):
        r.m.pc = r.c.panel.panelin.encoder(r.m.m, r.c.panel.profile, enc, delta)
        c.periods(n)

    def enter():
        """the click and a half: FUNC pressed and let go, pressed again and held"""
        r.keys(K_FUNC, True, 4)
        r.keys(K_FUNC, False, 20)
        r.keys(K_FUNC, True, 8)

    def tap(t):
        r.keys(K_TRIG1 + t, True, 6)
        r.keys(K_TRIG1 + t, False, 10)

    def hold(t):
        r.keys(K_TRIG1 + t, True, 700)
        r.keys(K_TRIG1 + t, False, 10)

    def leave():
        r.keys(K_FUNC, False, 30)

    def gains(b, v=None):
        """cue.c cue_frame's two gains, negated, in Q31 (1.0 exactly 0x80000000, a 63rd 2^31 // 63): main 1.0 up to B 64,
        then (127 - B) / 63; the cue B / 63, 1.0 from B 63 (1.1.0, the User 2026-12-11: both at 100 % at noon), x VOL / 127
        (v1.0.2: VOL applied on the DN2; V = the unit's cue_vol when not given)"""
        v = vol_bal()[0] if v is None else v

        def vol_of(g):
            return g if v >= 127 else (g // 127) * v + (g % 127) * v // 127

        def g(k):                                       # k = the side's steps toward full (63 and more: full)
            return (-vol_of(0x80000000 if k >= 63 else k * 34087042)) & 0xFFFFFFFF
        return g(127 - b), g(b)

    def fader_words(b):
        """cue_usb with no cue in USB CUE: on, main x M(B) x VOL / 127 (gains), y = main (channels 0, 1) at 0"""
        return [1, gains(b)[0], 0, 0, 1]

    # ---- none: keys that are not the cue's, stock's quick mute
    c.periods(20)
    base = snapshot_state()
    report["base"] = {k: (v if not isinstance(v, int) else hex(v)) for k, v in base.items()}
    leds0 = leds()
    writes.clear()
    k0 = cost_snap()
    r.keys(K_FUNC, True, 4)
    r.keys(K_FUNC, False, 30)                           # FUNC tapped alone (armed a second, nothing follows)
    c.periods(1600)
    r.keys(K_TRIG1 + 4, True, 4)                        # [TRIG 5] alone: stock's
    r.keys(K_TRIG1 + 4, False, 20)
    r.keys(K_FUNC, True, 4)                             # FUNC + FX: stock's
    r.keys(K_FX, True, 4)
    r.keys(K_FX, False, 4)
    r.keys(K_FUNC, False, 20)
    vb0 = vol_bal()
    check("fader: at power-on VOL 127, MIX 127 (the cue alone until the fader moves, v1.0.1; no settings sector read "
          "here)", vb0 == (127, 127), str(vb0))
    knob(0, 5)                                          # knob A outside cue mode: stock's
    c.periods(300)
    after = snapshot_state()
    check("none: the cue stays off, cue mode never entered", cue() == (0, 0) and on_() == 0, str(cue()))
    check("none: nothing of the cue's writes 0x80005374 or a send cell", not writes, str(writes[:6]))
    check("none: cue_usb off", usbw()[0] == 0, str(usbw()))
    check("none: 0x80005374, the frame's +0x2c/+0x2e, stock's USB OUT bytes as before", all(
        after[k] == base[k] for k in ("isr", "f2c", "f2e", "usb")), f"{base} -> {after}")
    check("none: knob A outside cue mode is not the cue's", vol_bal() == vb0, f"{vb0} -> {vol_bal()}")
    lv = leds()
    check("none: [TRIG 5] reached stock (its LED lit as stock lights the active track)",
          lv[LED_TRIG0 + 4] != leds0[LED_TRIG0 + 4] or lv[LED_TRIG0 + 4][0] == 2,
          f"{leds0[LED_TRIG0 + 4]} -> {lv[LED_TRIG0 + 4]}")
    report["cost_none_frame"] = {"calls": cost["frame_calls"] - k0["frame_calls"],
                                 "instr": cost["frame_instr"] - k0["frame_instr"], "max": cost["frame_max"]}
    mq = rd32(MUTE)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 2, True, 6)
    m_on = rd32(MUTE)
    r.keys(K_TRIG1 + 2, False, 6)
    r.keys(K_FUNC, False, 30)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 2, True, 6)
    m_off = rd32(MUTE)
    r.keys(K_TRIG1 + 2, False, 6)
    r.keys(K_FUNC, False, 30)
    check("quick mute: FUNC held + [TRIG 3] (no click before) mutes and unmutes track 3 as stock; no cue",
          m_on == mq | 4 and m_off == mq and cue() == (0, 0), f"{mq:#x} -> {m_on:#x} -> {m_off:#x}, cue {cue()}")

    # ---- jank: the click and a half refused unless jank is the DAC (full-speed mode 5 streaming, the host, no Launchpad)
    def refused(what, t):
        n0 = rd32(lay["cue_refused"])
        mq = rd32(MUTE)
        enter()                                         # the click and a half, FUNC held
        on = on_()
        r.keys(K_TRIG1 + t, True, 6)                    # FUNC held + [TRIG]: stock's quick mute
        m_on = rd32(MUTE)
        r.keys(K_TRIG1 + t, False, 6)
        lv = leds()
        r.keys(K_FUNC, False, 30)
        r.keys(K_FUNC, True, 6)                         # again: unmuted
        r.keys(K_TRIG1 + t, True, 6)
        r.keys(K_TRIG1 + t, False, 6)
        r.keys(K_FUNC, False, 30)
        check(f"jank: {what}: the click and a half refused (no cue mode, no purple), FUNC held + [TRIG {t + 1}] stock's "
              "quick mute (mutes, unmutes), no cue", on == 0 and rd32(lay["cue_refused"]) == n0 + 1 and
              m_on == mq | 1 << t and rd32(MUTE) == mq and cue() == (0, 0) and [2, LED_IDLE] not in lv[LED_TRIG0:LED_TRIG0 + 16],
              f"on {on} refused {n0}->{rd32(lay['cue_refused'])} mute {mq:#x}->{m_on:#x}->{rd32(MUTE):#x} cue {cue()} "
              f"lc_on {lc_on()}")
        check(f"fader: {what}: not jank as the DAC: cue_usb off (stock's USB OUT, no fader)",
              usbw()[0] == 0 and c.read(lay["cue_dac"], 1)[0] == 0, f"{usbw()} dac {c.read(lay['cue_dac'], 1)[0]}")
    # (2026-12-05, v1.0.2, the User: cue mode whenever USB CUE is active, any host, no stream condition; Launchpad hosts
    # included since the same day): refused outside USB CUE (USB MIDI; plain USB AUDIO/MIDI with jank's live control and its stream;
    # the bit alone with the setting not 2); entered in USB CUE chosen by hand with no host at all
    jank(usbfs=0, stream=True, host=True, live=0)
    c.poke(USB_MODE, struct.pack(">I", 2))
    c.machine.flush()
    c.periods(20)
    refused("not USB CUE (USB MIDI), live control's host and a stream", 3)
    c.poke(USB_MODE, struct.pack(">I", 5))
    c.poke(USB_SETTING, bytes([2]))
    c.machine.flush()
    c.periods(20)
    refused("plain USB AUDIO/MIDI (mode 5, no switch, the bit off), live control's host and a stream", 3)
    jank(chosen=True)
    c.poke(USB_SETTING, bytes([1]))
    c.machine.flush()
    c.periods(20)
    refused("WSET bit 12 alone, stock's setting OVERBRIDGE (another build chose it): not USB CUE", 3)
    jank(chosen=True, stream=False, host=False)
    n0 = rd32(lay["cue_refused"])
    enter()
    on_m = on_()
    r.keys(K_FUNC, False, 30)
    check("host: USB CUE chosen in USB CONFIG (setting 2 + bit 12, mode 5), no host streaming (0x4058eedc 0): cue mode "
          "unavailable (cue_avail 0), the click and a half refused (2026-12-22)",
          on_m == 0 and on_() == 0 and rd32(lay["cue_refused"]) == n0 + 1 and c.read(lay["cue_avail"], 1)[0] == 0,
          f"cue mode {on_m} refused {n0}->{rd32(lay['cue_refused'])} avail {c.read(lay['cue_avail'], 1)[0]}")
    c.periods(1600)                                     # (the refused hold's quick release armed a click: let it lapse)
    jank(stream=True)
    enter()
    on_m = on_()
    r.keys(K_FUNC, False, 30)
    check("host: ... a host's audio stream open (0x4058eedc 1), no live control: cue mode available, the click and a "
          "half enters cue mode", on_m == 1 and on_() == 0 and c.read(lay["cue_avail"], 1)[0] == 1,
          f"cue mode {on_m} then {on_()} avail {c.read(lay['cue_avail'], 1)[0]}")
    # the host lost while cue mode is held with a cue: the second's grace, then cue mode left and the cue cleared
    enter()
    tap(2)
    c.periods(30)
    held_h = (on_(), cue(), rd32(ISR_TO_MAIN))
    d0 = rd32(lay["cue_drops"])
    sim["am"] = False
    c.poke(AM_IN_ON, struct.pack(">I", 0))
    c.machine.flush()
    c.periods(300)
    grace = (on_(), cue(), c.read(lay["cue_avail"], 1)[0])
    c.periods(1300)
    lost = (on_(), cue(), c.read(lay["cue_avail"], 1)[0], rd32(lay["cue_drops"]))
    r.keys(K_FUNC, False, 30)
    check("host: cue mode held, DIM on 3 (off main), the host's stream stops: still in cue mode with the cue 0.2 s on "
          "(the grace), then cue mode left, the cue cleared, track 3 back on main, cue_avail 0 (cue_drops +1)",
          held_h[0] == 1 and held_h[1] == (1, 2) and held_h[2] == base["set"] | 4 and grace == (1, (1, 2), 1)
          and lost == (0, (0, 0), 0, d0 + 1) and rd32(ISR_TO_MAIN) == base["set"],
          f"held {held_h} grace {grace} lost {lost} isr {rd32(ISR_TO_MAIN):#x}")
    jank(stream=True)
    # (2026-12-05, the User: the FM-1 with a Launchpad on its hub declares one, LIVE ON 1): a Launchpad declared no
    # longer refuses cue mode in USB CUE
    def entered(what):
        enter()
        on = on_()
        r.keys(K_FUNC, False, 30)
        check(f"jank: {what}: the click and a half enters cue mode", on == 1 and on_() == 0,
              f"cue mode {on} then {on_()}, lc_on {lc_on()}")
    jank(chosen=False, usbfs=1, stream=True, host=True, live=1)
    lp = lc_on()
    entered(f"USB CUE (AUTO) with a Launchpad host (LIVE ON 1, lc_on {lp})")
    jank(live=3)
    entered(f"USB CUE (AUTO) with a Launchpad that also says DAC (LIVE ON 3, lc_on {lc_on()})")
    # protocol 15 (2026-12-02): jank declares the role, LIVE ON 2 = jank is the DAC, no Launchpad: cue mode is entered
    jank(live=2)
    lp2 = lc_on()
    enter()
    on2 = on_()
    r.keys(K_FUNC, False, 30)
    check("jank: USB CUE (AUTO), jank declared as the DAC (LIVE ON 2, protocol 15): live control on (lc_on 2) and the "
          "click and a half enters cue mode", lp2 == 2 and on2 == 1 and on_() == 0, f"lc_on {lp2} cue mode {on2} then {on_()}")
    jank(live=0)
    c.periods(20)
    now, at = rd32(L8.FRAMES), rd32(lay["lc_at"])
    check("jank: jank alone (LIVE ON 0) in USB CUE (AUTO): lc_on 0, usbfs_saved 6, the mode word 5, the lease (lc_at) fresh",
          lc_on() == 0 and rd32(lay["usbfs_saved"]) == 6 and rd32(USB_MODE) == 5 and lp == 1 and 0 <= now - at < 1500,
          f"lc_on {lc_on()} (Launchpad {lp}) FRAMES {now} lc_at {at} saved {rd32(lay['usbfs_saved'])} mode {rd32(USB_MODE)}")
    # ---- fader: jank as the DAC, no cue: the USB pair = main x (127 - B) / 127; nothing else of the cue's written
    writes.clear()
    kf = cost_snap()
    c.periods(100)
    st = snapshot_state()
    check("fader: jank as the DAC, no cue, B 127: cue_usb = main x 0 (y = main at 0)",
          c.read(lay["cue_dac"], 1)[0] == 1 and cue() == (0, 0) and usbw() == fader_words(127),
          f"dac {c.read(lay['cue_dac'], 1)[0]} cue {cue()} {[hex(x) for x in usbw()]}")
    check("fader: with no cue nothing of the cue's writes 0x80005374 or a send cell; 0x80005374 and the frame as before",
          not writes and st["isr"] == base["isr"] and st["f2c"] == base["f2c"], f"{writes[:6]} {st}")
    report["cost_fader_frame"] = {"calls": cost["frame_calls"] - kf["frame_calls"],
                                  "instr": cost["frame_instr"] - kf["frame_instr"]}

    # ---- trk: [TRK] held (stock's track select on the [TRIG] keys) while cue mode is available: only the cued track's
    # key purple, bright when it is the selected track, dim when not; every other key stock's (v1.0.1)
    def trk_leds():
        r.keys(K_TRK, True, 40)
        lv_ = [leds()[LED_TRIG0 + k] for k in range(16)]
        r.keys(K_TRK, False, 40)
        return lv_
    sel = c.read(UI_TRACK, 1)[0]
    other = (sel + 3) % 16
    tc0 = rd32(lay["cue_trk_claims"])
    lv_stock = trk_leds()                               # no cue: stock's own track select
    report["trk_stock"] = {"selected": sel, "leds": lv_stock}
    check("trk: [TRK] held, jank as the DAC, nothing cued -> every [TRIG] LED stock's (no claim, no purple)",
          rd32(lay["cue_trk_claims"]) == tc0 and all(v not in ([2, LED_CUED], [2, LED_IDLE]) for v in lv_stock),
          f"selected {sel}: {lv_stock}")
    r.rx(76, bytes([1, (1 << other) >> 8, (1 << other) & 0xFF]))
    c.periods(10)
    lv_other = trk_leds()
    check(f"trk: track {other + 1} cued, not selected (selected {sel + 1}) -> its key dim purple (2, 83), every other "
          "key as with no cue", lv_other[other] == [2, LED_IDLE] and
          all(lv_other[k] == lv_stock[k] for k in range(16) if k != other), f"{lv_other}")
    r.rx(76, bytes([2, (1 << sel) >> 8, (1 << sel) & 0xFF]))
    c.periods(10)
    lv_sel = trk_leds()
    check(f"trk: the selected track {sel + 1} cued -> its key bright purple (2, 97) instead of stock's, every other key "
          "as with no cue", lv_sel[sel] == [2, LED_CUED] and lv_stock[sel] != [2, LED_CUED] and
          all(lv_sel[k] == lv_stock[k] for k in range(16) if k != sel), f"{lv_sel}")
    jank(usbfs=0)
    tc1 = rd32(lay["cue_trk_claims"])
    lv_gone = trk_leds()
    check("trk: cue mode not available (usbfs_on 0), the host's cue cleared (2026-12-06) -> every [TRIG] LED stock's (no claim)",
          cue() == (0, 0) and lv_gone == lv_stock and rd32(lay["cue_trk_claims"]) == tc1, f"cue {cue()} {lv_gone}")
    report["trk"] = {"other": lv_other, "selected": lv_sel, "gone": lv_gone}
    r.rx(76, bytes([0, 0, 0]))
    jank(usbfs=1, stream=True, host=True, live=0)

    # ---- cue mode: entered, the LEDs, DIM by a tap
    snd3 = rd32(KIT_PTR) + 52 + 1163 * 2
    vs_saved = {b: rd32(VOICE_SOUND + 4 * b) for b in (5, 6)}
    for b in (5, 6):                                    # voice slots 5 and 6 made track 3's (the snapshot is stopped)
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", snd3))
    c.periods(10)
    check("sends: before the cue, track 3's slots carry sends (cells 86..88 not all 0)",
          all(any(cells(b, MIRROR)) for b in (5, 6)), str([cells(b, MIRROR) for b in (5, 6)]))
    mute0 = rd32(MUTE)
    c.periods(30)
    g_page = glass()                                    # stock's page, before cue mode
    enter()
    lv = leds()
    check("mode: the click and a half -> cue mode, no cue yet: all 16 [TRIG] LEDs dim magenta (2, 83)", on_() == 1 and
          all(lv[LED_TRIG0 + k] == [2, LED_IDLE] for k in range(16)), f"on {on_()} {[lv[LED_TRIG0 + k] for k in range(16)]}")
    c.periods(30)
    g_cue = glass()
    sc = screen_of(g_cue)
    report["screen_open"] = {**sc, "png": shot("cue_screen_open")}
    check("screen: cue mode held -> the cue screen on the glass: the title bar lit (CUE dark in it), the MIX slider "
          "(its rail), VOL and OUT drawn, the row under the bar dark (stock's page covered)", on_() == 1 and
          screen_ok(sc), f"{sc}")
    tap(2)
    c.periods(30)                                       # (v1.0.1: past the switch's 17-frame crossfade)
    st = snapshot_state()
    check("dim: [TRIG 3] tapped in cue mode -> DIM on track 3, stock's mute unchanged", cue() == (1, 2) and
          rd32(MUTE) == mute0, f"{cue()} mute {rd32(MUTE):#x}")
    check("dim: off main as BRIGHT (v1.0.1): 0x80005374 = settings + 264 | bit 2, the frame's +0x2c too, the settings "
          "untouched", st["isr"] == base["set"] | 4 and st["f2c"] == (base["f2c"] | 4) and st["set"] == base["set"],
          str(st))
    check("dim: track 3's slots: cells 86..88 = 0; the others' = the target's", all(
        cells(b, MIRROR) == [0, 0, 0] for b in (5, 6)) and all(cells(b, MIRROR) == cells(b, TARGET)
                                                              for b in range(16) if b not in (5, 6)),
          str([cells(b, MIRROR) for b in (5, 6)]))
    d3, d4 = gains(127)
    check("dim: cue_usb on, main and channels 6 / 7 at balance 127 (the power-on B)", usbw() == [1, d3, d4, 6, 7],
          f"{[hex(x) for x in usbw()]}")
    lv = leds()
    check("dim: [TRIG 3] (cued) bright magenta (2, 97), the other 15 dim magenta (2, 83) (cue mode)",
          trig_purple(lv, 2), str([lv[LED_TRIG0 + k] for k in range(16)]))
    # ---- BRIGHT by a hold, the knobs
    k1 = cost_snap()
    hold(2)
    c.periods(10)
    st = snapshot_state()
    check("bright: [TRIG 3] held 0.4 s -> BRIGHT on track 3", cue() == (2, 2), str(cue()))
    check("bright: 0x80005374 = settings + 264 | bit 2, the frame's +0x2c too, the settings untouched",
          st["isr"] == base["set"] | 4 and st["f2c"] == (base["f2c"] | 4) and st["set"] == base["set"], str(st))
    check("bright: track 3's slots: cells 86..88 = 0; the others' = the target's", all(
        cells(b, MIRROR) == [0, 0, 0] for b in (5, 6)) and all(cells(b, MIRROR) == cells(b, TARGET)
                                                              for b in range(16) if b not in (5, 6)),
          str([cells(b, MIRROR) for b in (5, 6)]))
    report["cost_bright_frame"] = {"calls": cost["frame_calls"] - k1["frame_calls"],
                                   "instr": cost["frame_instr"] - k1["frame_instr"]}
    c.periods(30)
    g0 = glass()
    knob(0, -20)                                        # A: MIX (v1.0.1)
    c.periods(30)
    g1 = glass()
    knob(5, -10)                                        # F: VOL (2026-12-22: F alone)
    c.periods(30)
    g2 = glass()
    report["screen_turned"] = {**screen_of(g2), "png": shot("cue_screen_mix107_vol117")}
    vb = vol_bal()
    d3, d4 = gains(vb[1])
    c.periods(4)
    check("knobs: in cue mode A -20 -> MIX 107, F -10 -> VOL 117, the gains follow MIX",
          vb == (117, 107) and usbw()[1:3] == [d3, d4], f"(vol, mix) {vb} {[hex(x) for x in usbw()]}")
    check("screen: MIX's turn redraws the slider only, VOL's the VOL part only; still the cue screen",
          slider_area(g1) != slider_area(g0) and vol_area(g1) == vol_area(g0) and out_area(g1) == out_area(g0)
          and vol_area(g2) != vol_area(g1) and slider_area(g2) == slider_area(g1) and out_area(g2) == out_area(g1)
          and usb_area(g1) == usb_area(g0) and usb_area(g2) == usb_area(g1)
          and screen_ok(screen_of(g2)), f"{screen_of(g0)} {screen_of(g1)} {screen_of(g2)}")
    vb_c = vol_bal()
    outs0 = rd32(lay["cue_outs"])
    knob(7, 7)                                          # H: the outputs (2026-12-21) -> CUE (MAIN ON)
    c.periods(10)
    g3 = glass()
    out_c = c.read(lay["cue_out"], 1)[0]
    outs1 = rd32(lay["cue_outs"])
    report["screen_main_on"] = {**screen_of(g3), "png": shot("cue_screen_main_on")}
    knob(6, 7)                                          # G: USB -> ON
    c.periods(10)
    g4 = glass()
    usb_d = c.read(lay["cue_usbon"], 1)[0]
    report["screen_main_usb_on"] = {**screen_of(g4), "png": shot("cue_screen_main_on_usb_on")}
    knob(7, -7)                                         # and H back to NORMAL
    c.periods(10)
    g5 = glass()
    outs2 = rd32(lay["cue_outs"])
    report["screen_usb_on"] = {**screen_of(g5), "png": shot("cue_screen_usb_on")}
    knob(6, -7)                                         # and USB back OFF
    c.periods(10)
    vb_e = vol_bal()
    g_e0 = glass()
    knob(4, -3)                                         # E and B: nothing (2026-12-22, the User: "B should not move vol",
    knob(1, -2)                                         # "only keep the crossfader on A")
    knob(2, 3)                                          # C and D: nothing, as before
    knob(3, 3)
    c.periods(10)
    vb_eb = vol_bal()
    g_e1 = glass()
    knob(5, -2)                                         # the control: F turns VOL
    c.periods(10)
    vb_f = vol_bal()
    knob(5, 2)
    c.periods(10)
    check("knobs: in cue mode E -3, B -2, C +3, D +3 change nothing (MIX, VOL, the toggles, the glass); the control: F -2 "
          "-> VOL - 2, turned back", vb_eb == vb_e and g_e1 == g_e0 and c.read(lay["cue_out"], 1)[0] == 0
          and c.read(lay["cue_usbon"], 1)[0] == 0 and vb_f == (vb_e[0] - 2, vb_e[1]) and vol_bal() == vb_e,
          f"{vb_e} -> E/B/C/D {vb_eb} glass diff {len(g_e1 ^ g_e0)} -> F {vb_f} -> {vol_bal()}")
    check("screen: knob H in cue mode turns the outputs (CUE, then NORMAL): H's cell redrawn only, MIX, VOL and USB "
          "unchanged, no stock pop-up strip; in USB CUE too (2026-12-21): CUE queues one CMD_CUEOUT, NORMAL one more",
          out_c == 1 and c.read(lay["cue_out"], 1)[0] == 0 and vol_bal() == vb_c and out_area(g3) != out_area(g2)
          and slider_area(g3) == slider_area(g2) and vol_area(g3) == vol_area(g2) and usb_area(g3) == usb_area(g2)
          and screen_ok(screen_of(g3)) and outs1 == outs0 + 1 and outs2 >= outs1 + 1,
          f"out {out_c} -> {c.read(lay['cue_out'], 1)[0]} {vb_c} -> {vol_bal()} outs {outs0} {outs1} {outs2}")
    check("screen: knob G in cue mode turns USB (ON, then OFF): G's cell redrawn only, MIX, VOL and the outputs "
          "unchanged; both OFF again: the screen as before the toggles",
          usb_d == 1 and c.read(lay["cue_usbon"], 1)[0] == 0 and usb_area(g4) != usb_area(g3)
          and out_area(g4) == out_area(g3) and slider_area(g4) == slider_area(g3) and vol_area(g4) == vol_area(g3)
          and usb_area(g5) == usb_area(g4) and out_area(g5) == out_area(g2) and screen_ok(screen_of(g4)),
          f"usb {usb_d} -> {c.read(lay['cue_usbon'], 1)[0]}")
    lv = leds()
    check("bright: in cue mode [TRIG 3] (cued) bright magenta (2, 97), the other 15 dim magenta (2, 83)",
          trig_purple(lv, 2), str([lv[LED_TRIG0 + k] for k in range(16)]))
    saves0 = rd32(lay["cue_saves"])
    leave()
    c.periods(10)
    lv = [leds()[LED_TRIG0 + k] for k in range(16)]
    claims = rd32(lay["cue_led_claims"])
    c.periods(20)
    g_back = glass()
    report["screen_closed"] = {**screen_of(g_back), "png": shot("cue_screen_closed")}
    check("screen: FUNC let go -> the cue screen gone, stock's page on the glass as before cue mode",
          g_back == g_page and not screen_ok(screen_of(g_back)),
          f"{len(g_back ^ g_page)} pixels differ from the page before; {screen_of(g_back)}")
    check("knobs: cue mode left with MIX / VOL turned -> put once for the settings sector (cue_saves +1), the set word "
          "= 'CU' | VOL << 8 | MIX", rd32(lay["cue_saves"]) == saves0 + 1 and
          rd32(lay["set_cue"]) == 0x43550000 | 117 << 8 | 107,
          f"saves {saves0} -> {rd32(lay['cue_saves'])}, set_cue {rd32(lay['set_cue']):#x}")
    # 2026-12-01 (the User on the DN2): the purple only while cue mode is held; outside it the [TRIG] LEDs are stock's.
    # The control: the same moment with no cue at all (CUE SET off: nothing of the cue's draws), where the build's
    # [TRIG] LEDs are stock's own; then BRIGHT on 3 again by CUE SET (the cue itself stays set, as designed)
    r.rx(76, bytes([0, 0, 0]))
    c.periods(20)
    lv_none = [leds()[LED_TRIG0 + k] for k in range(16)]
    r.rx(76, bytes([2, 0, 4]))
    c.periods(20)
    lv_again = [leds()[LED_TRIG0 + k] for k in range(16)]
    check("leave: FUNC let go -> cue mode off, the cue kept (BRIGHT on 3); no purple: every [TRIG] LED as with no cue "
          "(stock's), the cue's LED walk idle",
          on_() == 0 and cue() == (2, 2) and lv == lv_none == lv_again and [2, LED_CUED] not in lv
          and [2, LED_IDLE] not in lv
          and rd32(lay["cue_led_claims"]) == claims,
          f"on {on_()} cue {cue()} ours {lv[:4]} no cue {lv_none[:4]} again {lv_again[:4]} claims {claims} -> "
          f"{rd32(lay['cue_led_claims'])}")
    tap(5)
    check("after: [TRIG 6] out of cue mode is stock's (the cue unchanged)", cue() == (2, 2), str(cue()))
    # ---- off
    enter()
    hold(2)
    leave()
    c.periods(20)
    st = snapshot_state()
    check("off: held again on the BRIGHT track -> no cue; 0x80005374, the frame, the sends back; cue_usb the no-cue "
          "fader (jank still the DAC, B 107)",
          cue()[0] == 0 and st["isr"] == base["isr"] and st["f2c"] == base["f2c"] and usbw() == fader_words(107) and
          all(cells(b, MIRROR) == cells(b, TARGET) for b in (5, 6)), f"{cue()} {st} {[hex(x) for x in usbw()]}")
    for b, v in vs_saved.items():
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", v))
    # ---- multi-track cue (2026-12-22, the User: "implement it but we will need to find some cpu savings"): 0, 1, 2 and
    # 16 cued, each with a control (a track not cued keeps main and its sends)
    kit = rd32(KIT_PTR)

    def slot_track(b):                                   # the kit track a voice slot plays (16: none), as cue.c's voice_track
        d = rd32(VOICE_SOUND + 4 * b) - kit - 52
        return d // 1163 if 0 <= d < 16 * 1163 and d % 1163 == 0 else 16
    vs_multi = {b: rd32(VOICE_SOUND + 4 * b) for b in (5, 6, 7)}
    for b, t in ((5, 1), (6, 4), (7, 8)):               # voice slots 5 / 6 / 7 made tracks 2 / 5 / 9's
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", kit + 52 + 1163 * t))
    c.periods(10)
    msk0 = rd32(lay["cue_msks"])
    enter()
    tap(4)
    c.periods(30)
    one = (cuem(), cue(), rd32(lay["cue_msks"]))
    tap(1)
    c.periods(30)
    st = snapshot_state()
    lv = leds()
    report["screen_multi2"] = shot("cue_screen_multi_t2_t5")
    leds2 = all(lv[LED_TRIG0 + k] == [2, LED_CUED if k in (1, 4) else LED_IDLE] for k in range(16))
    leave()
    c.periods(10)
    d3, d4 = gains(vol_bal()[1])
    check("multi: DIM on 5 (mask 0x0010, one CMD_CUEMASK), then a tap on 2 -> both cued (mask 0x0012, DIM, the "
          "carrier T2), one more CMD_CUEMASK",
          one[0] == 0x10 and one[1] == (1, 4) and one[2] == msk0 + 1 and cuem() == 0x12 and cue() == (1, 1)
          and rd32(lay["cue_msks"]) == msk0 + 2, f"one {one} now {cuem():#x} {cue()} msks {msk0}->{rd32(lay['cue_msks'])}")
    check("multi: 2 cued -> 0x80005374 = settings | bits 1, 4 (frame +0x2c too); slots 5, 6 (T2, T5) sends 0; the "
          "control: slot 7 (T9, not cued) keeps its sends, the other slots the target's",
          st["isr"] == base["set"] | 0x12 and st["f2c"] == (base["f2c"] | 0x12) and st["set"] == base["set"]
          and cells(5, MIRROR) == [0, 0, 0] and cells(6, MIRROR) == [0, 0, 0]
          and all(cells(b, MIRROR) == cells(b, TARGET) for b in range(16) if b not in (5, 6) and slot_track(b) not in (1, 4)),
          f"{st} {[cells(b, MIRROR) for b in (5, 6, 7)]} target7 {cells(7, TARGET)}")
    check("multi: 2 cued -> the USB pair from the carrier T2 (channels 4 / 5: its block holds the DSP's sum), cue_route T2",
          usbw() == [1, d3, d4, 4, 5] and rd32(lay["cue_route"]) == 0x101, f"{[hex(x) for x in usbw()]} "
          f"route {rd32(lay['cue_route']):#x}")
    check("multi: cue mode, 2 cued -> [TRIG 2] and [TRIG 5] bright magenta (2, 97), the other 14 dim (2, 83)", leds2,
          str([lv[LED_TRIG0 + k] for k in range(16)]))
    c.periods(800)
    check("multi: CMD_CUEMASK sent again within the half second while cued (a DSP load zeroes its word)",
          rd32(lay["cue_msks"]) >= msk0 + 3, str(rd32(lay["cue_msks"])))
    c.call(lay["cue_setm"], 2, 0xFFFF)                  # 16 cued (CUE SET's path, the one setter)
    c.periods(40)
    st = snapshot_state()
    enter()
    c.periods(10)
    lv = leds()
    report["screen_multi16"] = shot("cue_screen_multi_all16")
    leave()
    c.periods(10)
    sends16 = [b for b in range(16) if cells(b, MIRROR) != [0, 0, 0]
               and (rd32(VOICE_SOUND + 4 * b) - kit - 52) % 1163 == 0 and 0 <= rd32(VOICE_SOUND + 4 * b) - kit - 52 < 16 * 1163]
    check("multi: 16 cued (BRIGHT) -> 0x80005374 = settings | 0xffff, every voice slot on a kit track sends 0, the USB "
          "pair from T1 (channels 2 / 3), all 16 [TRIG] bright in cue mode",
          cuem() == 0xFFFF and cue() == (2, 0) and st["isr"] == base["set"] | 0xFFFF and not sends16
          and usbw()[3:] == [2, 3] and all(lv[LED_TRIG0 + k] == [2, LED_CUED] for k in range(16)),
          f"mask {cuem():#x} {cue()} {st} sends {sends16} usb {usbw()[3:]}")
    c.call(lay["cue_setm"], 1, 0x12)                    # back to T2 + T5, then T5 out by its tap (DIM): T2 alone
    c.periods(40)
    enter()
    tap(4)
    leave()
    c.periods(30)
    st = snapshot_state()
    check("multi: T5 tapped out (DIM) -> T2 alone: bit 1 only, slot 6 (T5) sends back, the control slot 7 untouched",
          cuem() == 0x2 and cue() == (1, 1) and st["isr"] == base["set"] | 0x2 and cells(5, MIRROR) == [0, 0, 0]
          and cells(6, MIRROR) == cells(6, TARGET) and cells(7, MIRROR) == cells(7, TARGET),
          f"mask {cuem():#x} {cue()} {st}")
    # overlapping presses (the User on the DN2, 2026-12-22: "pressing multiple track buttons does not work"): T3 down,
    # T7 down, T3 up, T7 up -> both join; the control: T2 still cued, untouched
    enter()
    r.keys(K_TRIG1 + 2, True, 6)
    r.keys(K_TRIG1 + 6, True, 6)
    r.keys(K_TRIG1 + 2, False, 6)
    r.keys(K_TRIG1 + 6, False, 10)
    leave()
    c.periods(30)
    check("multi: overlapping presses T3 + T7 (the second down before the first up) -> both cued: mask 0x0046",
          cuem() == 0x46, f"mask {cuem():#x} {cue()}")
    c.call(lay["cue_setm"], 1, 0x2)
    c.periods(20)
    for b, v in vs_multi.items():
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", v))
    c.periods(10)
    # ---- late: a second press 1,600 frames after the click is a plain FUNC: [TRIG 7] is stock's quick mute
    r.keys(K_FUNC, True, 4)
    r.keys(K_FUNC, False, 20)
    c.periods(1600)
    m0 = rd32(MUTE)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 6, True, 6)
    m1 = rd32(MUTE)
    r.keys(K_TRIG1 + 6, False, 6)
    r.keys(K_FUNC, False, 20)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 6, True, 6)
    r.keys(K_TRIG1 + 6, False, 6)
    r.keys(K_FUNC, False, 20)
    check("late: a second press after a second is no cue mode ([TRIG 7] stock's quick mute, the cue unchanged)",
          cue() == (1, 1) and m1 == m0 | 0x40 and rd32(MUTE) == m0, f"{cue()} {m0:#x} {m1:#x}")

    # ---- drop: jank goes while cue mode is held
    c.call(lay["cue_setm"], 0, 0)                       # (multi-track cue) T2 is still cued: a hold on 3 would add 3
    c.periods(40)
    for b in (5, 6):
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", snd3))
    c.periods(10)
    enter()
    hold(2)
    c.periods(10)
    held = (on_(), cue(), snapshot_state()["isr"])
    d0 = rd32(lay["cue_drops"])
    jank(usbfs=0)
    st = snapshot_state()
    lv = leds()
    check("drop: cue mode held with BRIGHT on 3 (the keys'), jank goes (usbfs_on 0) -> cue mode left, the cue cleared; "
          "0x80005374, the frame, cue_usb, the sends back; no purple",
          held[0] == 1 and held[1] == (2, 2) and held[2] == base["set"] | 4 and on_() == 0 and cue() == (0, 0) and
          rd32(lay["cue_drops"]) == d0 + 1 and st["isr"] == base["isr"] and st["f2c"] == base["f2c"] and
          usbw()[0] == 0 and all(cells(b, MIRROR) == cells(b, TARGET) for b in (5, 6)) and
          [2, LED_IDLE] not in lv[LED_TRIG0:LED_TRIG0 + 16] and [2, LED_CUED] not in lv[LED_TRIG0:LED_TRIG0 + 16],
          f"held {held} -> on {on_()} cue {cue()} drops {d0}->{rd32(lay['cue_drops'])} {st} {usbw()}")
    mq = rd32(MUTE)
    r.keys(K_TRIG1 + 7, True, 6)                        # FUNC still held: [TRIG 8] stock's quick mute
    m_on = rd32(MUTE)
    r.keys(K_TRIG1 + 7, False, 6)
    r.keys(K_FUNC, False, 30)
    r.keys(K_FUNC, True, 6)
    r.keys(K_TRIG1 + 7, True, 6)
    r.keys(K_TRIG1 + 7, False, 6)
    r.keys(K_FUNC, False, 30)
    check("drop: FUNC still held after the drop + [TRIG 8] -> stock's quick mute (mutes, unmutes), no cue",
          m_on == mq | 0x80 and rd32(MUTE) == mq and cue() == (0, 0), f"{mq:#x} {m_on:#x} {rd32(MUTE):#x} {cue()}")
    for b, v in vs_saved.items():
        c.poke(VOICE_SOUND + 4 * b, struct.pack(">I", v))
    jank(usbfs=1, stream=True)
    r.rx(76, bytes([2, 0, 4]))                          # the host's cue (CUE SET): BRIGHT on 3
    c.periods(10)
    jank(usbfs=0, stream=False)
    check("drop: a cue made by CUE SET is cleared too when jank goes (2026-12-06: USB CUE not active, nothing else could undo it)",
          cue() == (0, 0), str(cue()))
    r.rx(76, bytes([2, 0, 4]))                          # a CUE SET while USB CUE is not active: cleared at the next UI pass
    c.periods(10)
    check("drop: a CUE SET made outside USB CUE is cleared at the next UI pass (the DN2's T1 silent, 2026-12-06)",
          cue() == (0, 0) and snapshot_state()["isr"] == base["isr"], f"{cue()} {snapshot_state()}")
    r.rx(76, bytes([0, 0, 0]))
    c.periods(10)
    jank(host=False)

    # ---- the USB pair in mode 5: a known pattern in the receive halves, the headphone mix read back
    MODE, RXB, OUT1 = 0x4058F2A8, 0x4E6E7100, 0x4664C074
    vals = {0: 0x100000, 1: 0x080000, 4: 0x040000, 5: 0x020000, 6: 0x010000, 7: 0x008000}
    mode0 = rd32(MODE)
    saved_rx = c.read(RXB, 0x1000)
    for h in range(2):
        for i in range(32):
            for ch, v in vals.items():
                c.poke(RXB + 4 * (ch + 16 * (i + 32 * h)), struct.pack(">I", v))
    c.poke(MODE, struct.pack(">I", 5))
    c.machine.flush()
    usocost: dict = {}

    def pair(mode, bal, mask=2, vol=127):
        """CUE SET MODE on track MASK's bit (channels 4, 5 for track 2), MIX = BAL, VOL = VOL (v1.0.2: applied on the DN2): the USB
        pair's first frame"""
        r.rx(76, bytes([mode, 0, mask if mode else 0, vol, bal]))
        c.periods(24)                                   # (v1.0.1: the switch's crossfade, 17 frames)
        dac = c.read(lay["cue_dac"], 1)[0]
        usocost[f"{('none', 'dim', 'bright')[mode]} B{bal}{' jank' if dac else ''}"] = uso["last"]
        return struct.unpack(">ii", c.read(OUT1, 8))

    def near(got, want):
        return all(abs(got[k] - want[k]) <= 4 for k in (0, 1))

    def hx(v):
        return tuple(hex(x) for x in v)
    s0 = {k: v << 8 for k, v in vals.items()}
    main_lr, trk_lr = (s0[0], s0[1]), (s0[4], s0[5])
    # (2026-12-06) a cue lives only while USB CUE is active: every case below runs with it on
    jank(usbfs=1, stream=True, host=True, live=0)
    usbrows = {f"dim B{bal}": pair(1, bal) for bal in (0, 127, 64)}
    usbrows["bright B64"] = pair(2, 64)
    # 1.1.0 (the User 2026-12-11: "at noon both should be at 100%"): main full up to B 64, the track full from B 63
    exp64 = (s0[0] + s0[4], s0[1] + s0[5])
    usbrows["dim B32"], usbrows["dim B96"] = pair(1, 32), pair(1, 96)
    exp32 = (s0[0] + s0[4] * 32 // 63, s0[1] + s0[5] * 32 // 63)
    exp96 = (s0[0] * 31 // 63 + s0[4], s0[1] * 31 // 63 + s0[5])
    check("usb: DIM B 0 -> main exactly, B 127 -> the track exactly, B 64 -> main + the track, both full; B 32 -> main + "
          "the track x 32 / 63, B 96 -> main x 31 / 63 + the track (within 4 LSB); BRIGHT B 64 the same as DIM",
          usbrows["dim B0"] == main_lr and usbrows["dim B127"] == trk_lr and near(usbrows["dim B64"], exp64) and
          near(usbrows["bright B64"], exp64) and near(usbrows["dim B32"], exp32) and near(usbrows["dim B96"], exp96),
          f"{ {k: hx(v) for k, v in usbrows.items()} } want B64 {hx(exp64)} B32 {hx(exp32)} B96 {hx(exp96)}")
    # the sum past full scale saturates (hooks.S 3.: OMC for the cue's mix only), never wraps to the other sign
    def pattern(vs):
        for h in range(2):
            for i in range(32):
                for ch, v in vs.items():
                    c.poke(RXB + 4 * (ch + 16 * (i + 32 * h)), struct.pack(">I", v))
        c.machine.flush()
    pattern({**vals, 0: 0x600000, 4: 0x600000, 1: 0xA00000, 5: 0xA00000})
    usbrows["dim B64 loud"] = pair(1, 64)
    pattern(vals)
    sat = usbrows["dim B64 loud"]
    check("usb: DIM B 64 with main and the track each at 3/4 of full scale: L clips at the top (>= 0x7FFFFF00), R "
          "(each at -3/4) at the bottom (<= -0x7FFFFF00), not wrapped", sat[0] >= 0x7FFFFF00 and sat[1] <= -0x7FFFFF00,
          hx(sat))
    # v1.0.2 (the User 2026-12-05: VOL always applied on the DN2): DIM B 0 VOL 64 -> main x 64 / 127; B 127 VOL 0 -> silence
    usbrows["dim B0 vol64"] = pair(1, 0, vol=64)
    usbrows["dim B127 vol0"] = pair(1, 127, vol=0)
    exp_v64 = (s0[0] * 64 // 127, s0[1] * 64 // 127)
    check("usb: VOL applied on the DN2: DIM B 0 VOL 64 -> main x 64 / 127 (within 4 LSB), B 127 VOL 0 -> silence",
          near(usbrows["dim B0 vol64"], exp_v64) and usbrows["dim B127 vol0"] == (0, 0),
          f"{hx(usbrows['dim B0 vol64'])} want {hx(exp_v64)}, {hx(usbrows['dim B127 vol0'])}")
    # jank as the DAC (v1.0.1): the fader applies with no cue: main x M(B) (1.1.0: full up to B 64, then (127 - B) / 63)
    fad = {bal: pair(0, bal) for bal in (0, 64, 127)}
    dacw = (c.read(lay["cue_dac"], 1)[0], usbw())
    fad[96] = pair(0, 96)
    exp_f64 = main_lr
    exp_f96 = (s0[0] * 31 // 63, s0[1] * 31 // 63)
    check("usb: jank as the DAC, no cue: B 0 -> main exactly, B 64 -> main (full), B 96 -> main x 31 / 63 (within 4 LSB), "
          "B 127 -> silence", dacw[0] == 1 and fad[0] == main_lr and near(fad[64], exp_f64) and near(fad[96], exp_f96)
          and fad[127] == (0, 0), f"dac {dacw} { {k: hx(v) for k, v in fad.items()} } want B64 {hx(exp_f64)}")
    usbrows.update({f"no cue, jank B{k}": v for k, v in fad.items()})
    usbrows["dim B64, jank"] = pair(1, 64)
    check("usb: jank as the DAC, DIM B 64 -> the blend as without jank", near(usbrows["dim B64, jank"], exp64),
          hx(usbrows["dim B64, jank"]))
    # protocol 17 (2026-12-11, the User: jank's DAC volume follows the cue's VOL): LIVE ON bit 3 (LC_DACVOL) -> VOL left out
    # of the USB gains (the host's DAC applies it), still reported (CUE SET's answer = LIVE STATUS 125..130); bit 3 gone ->
    # VOL applied here again; an unknown bit (0x10) refused with status 2, live control as it was
    s_dv, _d = r.rx(44, bytes([1, 0x0A]))                # LC_DAC | LC_DACVOL
    r.lease = c.long(L8.FRAMES)
    on_dv = c.read(lay["lc_on"], 1)[0]
    usbrows["dim B0 vol64, dacvol"] = pair(1, 0, vol=64)
    usbrows["no cue B64 vol0, dacvol"] = pair(0, 64, vol=0)
    _s, ans_dv = r.rx(76, b"")                           # CUE SET with no bytes: the cue part as it is
    check("usb: LIVE ON bit 3 (the host's DAC follows VOL): VOL left out here: DIM B 0 VOL 64 -> main exactly, no cue "
          "B 64 VOL 0 -> main (full at noon, within 4 LSB); VOL still reported (0)",
          s_dv == 0 and on_dv == 0x0A and usbrows["dim B0 vol64, dacvol"] == main_lr
          and near(usbrows["no cue B64 vol0, dacvol"], exp_f64) and len(ans_dv) >= 6 and ans_dv[4] == 0,
          f"st {s_dv} lc_on {on_dv:#x} {hx(usbrows['dim B0 vol64, dacvol'])} want {hx(main_lr)}, "
          f"{hx(usbrows['no cue B64 vol0, dacvol'])} want {hx(exp_f64)}, answer {ans_dv.hex()}")
    s_bad, _d = r.rx(44, bytes([1, 0x8A]))               # bit 7: not a role (bit 4 LC_APP since 18, bit 5 LC_OBCUE since 21, bit 6 LC_MENU since 23)
    on_bad = c.read(lay["lc_on"], 1)[0]
    s_d, _d = r.rx(44, bytes([1, 0x02]))                 # LC_DAC alone again: VOL applied on the DN2
    r.lease = c.long(L8.FRAMES)
    usbrows["dim B0 vol64, dac"] = pair(1, 0, vol=64)
    check("usb: an unknown LIVE ON bit refused (status 2, live control unchanged); bit 3 gone -> VOL applied here again "
          "(DIM B 0 VOL 64 -> main x 64 / 127)",
          s_bad == 2 and on_bad == 0x0A and s_d == 0 and near(usbrows["dim B0 vol64, dac"], exp_v64),
          f"st {s_bad} lc_on {on_bad:#x}, st {s_d} {hx(usbrows['dim B0 vol64, dac'])} want {hx(exp_v64)}")
    debug_log(r, lay, rd32, check)                       # 100 DEBUG LOG (2026-12-11), live control on, USB CUE active
    r.rx(44, bytes([1, 0]))                              # as before: live control off (jank(live=0))
    # (2026-12-05) USB CUE's 4 channels to a high-speed host (csrc/usbfs usbcue4; the IN path in units: emu_usb_cue4.py):
    # skl_usbout fills usbcue_out4, frame i = main L, main R as read (channels 0, 1), then the cue pair (the 2-channel pair's
    # L, R), every frame; stock's IN fill is given that buffer, 64 units, and not stock's 32-frame one
    fills: list = []

    def on_fill(uc_, address, size, user):
        sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
        fills.append(struct.unpack(">II", bytes(uc_.mem_read(sp + 4, 8))))
    hfill = uc.hook_add(UC_HOOK_CODE, on_fill, begin=0x40003D00, end=0x40003D00)
    o4 = lay["usbcue_out4"]
    c.poke(lay["usbcue4"], struct.pack(">I", 1))
    c.poke(lay["cue_usbon"], b"\x01")                   # (2026-12-21) the cue screen's USB ON: the cue on 3 / 4
    c.machine.flush()

    def quad(mode, bal):
        fills.clear()
        lr = pair(mode, bal)
        return lr, [struct.unpack(">4i", c.read(o4 + 16 * i, 16)) for i in range(32)], list(fills)
    q4 = {"no cue B64": quad(0, 64), "dim B64": quad(1, 64), "bright B127": quad(2, 127)}
    check("usb4: 4 channels: every frame main L R exactly (channels 0, 1), then the cue pair as the 2-channel one (no cue B 64: "
          "main, full at noon; DIM B 64: main + the track; BRIGHT B 127: the track)",
          all(all(f == (s0[0], s0[1], lr[0], lr[1]) for f in q) for lr, q, _f in q4.values())
          and near(q4["no cue B64"][0], exp_f64) and near(q4["dim B64"][0], exp64) and q4["bright B127"][0] == trk_lr,
          str({k: (hx(lr), hx(q[0]), hx(q[31])) for k, (lr, q, _f) in q4.items()}))
    check("usb4: stock's IN fill is given the 4-channel buffer, 64 units, and never its 32-frame one",
          all(f and all(x == (o4, 64) for x in f) for _lr, _q, f in q4.values()), str({k: f[:2] for k, (_l, _q, f) in q4.items()}))
    c.poke(lay["cue_usbon"], b"\x00")                   # USB OFF: 3 / 4 silent, 1 / 2 main as before
    c.machine.flush()
    q4off = {"no cue B64": quad(0, 64), "dim B64": quad(1, 64)}
    check("usb4: USB OFF (cue_usbon 0): every frame main L R exactly (channels 0, 1), then zeros (channels 3 / 4)",
          all(all(f == (s0[0], s0[1], 0, 0) for f in q) for _lr, q, _f in q4off.values())
          and all(f and all(x == (o4, 64) for x in f) for _lr, _q, f in q4off.values()),
          str({k: (hx(q[0]), hx(q[31])) for k, (_lr, q, _f) in q4off.items()}))
    c.poke(lay["usbcue4"], bytes(4))
    c.machine.flush()
    fills.clear()
    pair(1, 64)
    check("usb4: usbcue4 0: the fill is given stock's buffer, 32 frames", bool(fills) and all(x == (OUT1, 32) for x in fills), str(fills[:2]))
    uc.hook_del(hfill)
    # the switch's crossfade (v1.0.1, the User: "a short xfade on the dn2 (usb and main out)"): jank as the DAC, B 127,
    # the pair read every frame from the CUE SET on: BRIGHT on track 2 (channels 4, 5), off, on again, moved to track 3
    # (channels 6, 7); 0x80005374's bit read with it (the main bus switches when the track's USB share is 0)
    pair(0, 127)

    def frames_of(req, n=24):
        r.rx(76, bytes(req))
        got = []
        for _ in range(n):
            c.periods(1)
            got.append((struct.unpack(">ii", c.read(OUT1, 8)), rd32(ISR_TO_MAIN)))
        return got
    xf = {"on": frames_of([2, 0, 2, 127, 127]), "off": frames_of([0, 0, 0, 127, 127]),
          "on again": frames_of([2, 0, 2, 127, 127]), "moved": frames_of([2, 0, 4, 127, 127])}
    frames_of([0, 0, 0, 127, 127])
    full = {"on": s0[4], "off": s0[4], "on again": s0[4], "moved": max(s0[4], s0[6])}
    xrep = {}
    for name, got in xf.items():
        ls = [g[0][0] for g in got]
        step = max(abs(ls[k] - ls[k - 1]) for k in range(1, len(ls)))
        settled = next((k + 1 for k in range(len(ls)) if all(x == ls[-1] for x in ls[k:])), None)
        flips = [k + 1 for k in range(1, len(got)) if (got[k][1] ^ got[k - 1][1]) & 0xFFFF]
        xrep[name] = {"step": step, "step of the track": round(step / full[name], 4), "settled at frame": settled,
                      "TO MAIN flips at frame": flips, "L": [hex(x) for x in ls]}
    report["xfade"] = xrep
    print("xfade (USB L each frame from the CUE SET): " + "; ".join(
        f"{k} step {v['step of the track']} of the track, settled at {v['settled at frame']}, TO MAIN at "
        f"{v['TO MAIN flips at frame']}" for k, v in xrep.items()), flush=True)
    check("xfade: cue on, off, on, moved: the USB pair never steps more than 1/8 of the track's level between two "
          "frames (+ 4 LSB); each switch settled within 20 frames (17, and the CUE SET's own frame or two), the track there exactly (on) or gone (off)",
          all(v["step"] <= full[k] // 8 + 4 and v["settled at frame"] is not None and v["settled at frame"] <= 20
              for k, v in xrep.items())
          and xf["on"][-1][0] == trk_lr and xf["off"][-1][0] == (0, 0) and xf["moved"][-1][0] == (s0[6], s0[7]),
          str({k: (v["step of the track"], v["settled at frame"]) for k, v in xrep.items()}))
    check("xfade: 0x80005374's bit changes once a switch, at the frame the cued track's USB share is 0 (the main bus "
          "switched in silence)", all(len(v["TO MAIN flips at frame"]) == 1
                                        for k, v in xrep.items())
          and all(xf[k][f - 1][0][0] == 0 for k in xrep for f in xrep[k]["TO MAIN flips at frame"]),
          str({k: v["TO MAIN flips at frame"] for k, v in xrep.items()}))
    pair(0, 64)
    jank(usbfs=0, stream=False, host=False)
    lr_gone = struct.unpack(">ii", c.read(OUT1, 8))
    check("usb: jank gone, no cue -> cue_usb off, stock's USB OUT (MAIN here) again",
          usbw()[0] == 0 and (lr_gone == main_lr or base["usb"] != (1, 0, 0, 1)), f"{hx(lr_gone)} {usbw()}")
    usbrows["no cue, jank gone"] = lr_gone
    report["usb"] = {k: list(v) for k, v in usbrows.items()}
    report["usb_fill_instr"] = usocost
    print(f"usb fill (skl_usbout) instructions a call per case: {usocost}", flush=True)
    print("usb pair (L, R) per case: " + ", ".join(f"{k} {hx(v)}" for k, v in usbrows.items()), flush=True)
    c.poke(MODE, struct.pack(">I", mode0))
    c.poke(RXB, saved_rx)
    c.machine.flush()
    c.periods(10)

    # ---- live control (USB CUE active: a CUE SET outside it is cleared, 2026-12-06)
    jank(usbfs=1, stream=True, host=True, live=0)
    s, d = r.rx(44, bytes([1, 1]))
    r.lease = c.long(L8.FRAMES)
    c.periods(20)

    def status():
        return r.rx(44, bytes([0]))
    r.rx(76, bytes([2, 0, 2, 90, 30]))
    c.periods(10)
    s, d = status()
    check("live: LIVE STATUS protocol 24, 131 bytes, 125..130 = (0, BRIGHT, 0x0002, 90, 30)",
          s == 0 and len(d) == 131 and d[0] == 24 and tuple(d[125:131]) == (0, 2, 0, 2, 90, 30),
          f"{s} {len(d)} {d[:1].hex()} {d[125:131].hex()}")
    mix = d[121] if len(d) > 121 else 0
    for args, want in ((bytes([2, 0, 8]), (2, 0x0008)), (bytes([1, 1, 0]), (1, 0x0100)),
                       (bytes([2, 0, 3]), (2, 0x0003)), (bytes([1, 0x80, 0x21]), (1, 0x8021)),   # (2026-12-22: several)
                       (bytes([2, 0xFF, 0xFF]), (2, 0xFFFF)), (bytes([0, 0, 0]), (0, 0))):
        s, dd = r.rx(76, args)
        c.periods(14)
        _s, d = status()
        ok = s == 0 and cue()[0] == want[0] and cuem() == want[1] and d[121] != mix \
            and (d[127] << 8 | d[128]) == want[1]
        check(f"live: CUE SET {args.hex()} -> {want}, the answer and LIVE STATUS agree, the mix counter moved",
              ok and dd[:6] == d[125:131], f"st {s} cue {cue()} ans {dd.hex()} live {d[125:131].hex()} mix {mix}->{d[121]}")
        mix = d[121]
    s, dd = r.rx(76, b"")
    check("live: CUE SET read (no data) -> the state", s == 0 and dd[1:4] == bytes(3), f"{s} {dd.hex()}")
    for bad in (bytes([3, 0, 1]), bytes([2, 0]), bytes([1, 0, 1, 128, 0])):
        s, _ = r.rx(76, bad)
        check(f"live: CUE SET {bad.hex()} refused (status 2)", s == 2, str(s))
    jank(usbfs=0, stream=False, host=False)
    c.periods(20)
    st = snapshot_state()
    check("live: after CUE SET off, 0x80005374 as before any cue, cue_usb off",
          st["isr"] == base["isr"] and usbw()[0] == 0, str(st))

    # ---- persist: MIX and VOL remembered globally (jump.c WSET word 4), the +Drive served here as emu_jump serves it
    report["drive_before"] = {"ready": rd32(BLK_READY), "sectors": hex(rd32(BLK_SECTORS)),
                              "jmp_loaded": rd32(lay["jmp_loaded"]), "set_cue": hex(rd32(lay["set_cue"]))}
    disk: dict[int, bytes] = {WSET_SECTOR: wset_sector(0x800, CUE_TAG | 90 << 8 | 30)}   # AUTO-PREVIEW on, 90 / 30
    io: dict = {"reads": [], "writes": []}

    def blk(uc_, address, size, user):
        sp = uc_.reg_read(r.K.UC_M68K_REG_A7)
        sector, n, buf = struct.unpack(">3I", bytes(uc_.mem_read(sp + 4, 12)))
        if address == BLK_READ:
            io["reads"].append(sector)
            uc_.mem_write(buf, b"".join(disk.get(sector + k, bytes(512)) for k in range(n // 512)))
        else:
            io["writes"].append(sector)
            data = bytes(uc_.mem_read(buf, n))
            for k in range(n // 512):
                disk[sector + k] = data[512 * k:512 * k + 512]
    for va in (BLK_READ, BLK_WRITE):
        c.poke(va, bytes.fromhex("70004e75"))           # moveq #0,%d0 ; rts: the hook does the work
        uc.hook_add(UC_HOOK_CODE, blk, begin=va, end=va)
    c.poke(BLK_READY, struct.pack(">I", 1))
    c.poke(BLK_SECTORS, struct.pack(">I", 0x3A00000))

    def power_on(vol=127, mix=127):
        """the settings read again as at power-on (jmp_loaded 0), the cue's values at their defaults first"""
        c.poke(lay["cue_vol"], bytes([vol]))
        c.poke(lay["cue_bal"], bytes([mix]))
        c.poke(lay["cue_out"], bytes([0]))
        c.poke(lay["jmp_loaded"], struct.pack(">I", 0))
        c.machine.flush()
        c.periods(60)

    def words(sec):
        return struct.unpack(">6I", disk.get(sec, bytes(512))[:24])

    def set_writes():
        return [s_ for s_ in io["writes"] if s_ in (WSET_SECTOR, SET_SECTOR)]
    # 1. power-on: the remembered values taken (the snapshot's +Drive was ready long before: the knobs' put above went to
    #    its own card, not to this served one)
    power_on()
    check("persist: power-on -> VOL 90, MIX 30 read back from WSET (not the 127 defaults); nothing written",
          vol_bal() == (90, 30) and not set_writes(), f"(vol, mix) {vol_bal()} writes {io['writes']}")
    # 2. a put made before the +Drive is ready (its sector count still 0): nothing written while FUNC is held nor when it
    #    is let go; written once the sectors are read, the sector's other settings as read (AUTO-PREVIEW kept), the stored
    #    90 / 30 not taken over it
    jank(usbfs=1, stream=True, host=True, live=0)
    c.poke(BLK_SECTORS, struct.pack(">I", 0))
    c.poke(lay["jmp_loaded"], struct.pack(">I", 0))
    c.machine.flush()
    enter()
    for _ in range(3):
        knob(0, -5)                                     # MIX 30 -> 15
    knob(5, 6)                                          # VOL 90 -> 96 (F)
    c.periods(60)
    held_writes = len(set_writes())
    leave()
    c.periods(60)
    early_writes = len(set_writes())
    c.poke(BLK_SECTORS, struct.pack(">I", 0x3A00000))
    c.machine.flush()
    c.periods(60)
    w = words(WSET_SECTOR)
    d = words(SET_SECTOR)
    check("persist: MIX -15, VOL +6 in cue mode before the +Drive was ready -> nothing written while FUNC is held nor "
          "when it is let go; written once the sectors are read: WSET word 4 = 'CU' | 96 << 8 | 15, word 5 its complement, "
          "the flags as read (AUTO-PREVIEW kept); DN2S's words 4, 5 = 0",
          held_writes == 0 and early_writes == 0 and vol_bal() == (96, 15) and w[0] == WSET_MAGIC and w[2] == 0x800
          and w[4] == CUE_TAG | 96 << 8 | 15 and w[5] == (~w[4] & 0xFFFFFFFF) and d[4] == 0 and d[5] == 0
          and len(set_writes()) == 2,
          f"held {held_writes}, left {early_writes}, (vol, mix) {vol_bal()} WSET {[hex(x) for x in w]} DN2S "
          f"{[hex(x) for x in d]} writes {io['writes']}")
    # 3. turns in cue mode, the +Drive ready: nothing written while FUNC is held; one WSET and one DN2S write when it is
    #    let go
    n0 = len(set_writes())
    enter()
    knob(0, -5)                                         # MIX 15 -> 10
    knob(5, 4)                                          # VOL 96 -> 100 (F)
    c.periods(60)
    held_writes = len(set_writes()) - n0
    leave()
    c.periods(60)
    w = words(WSET_SECTOR)
    check("persist: MIX -5, VOL +4 in cue mode -> no write while FUNC is held, then WSET and DN2S once; WSET word 4 "
          "= 'CU' | 100 << 8 | 10", held_writes == 0 and len(set_writes()) - n0 == 2 and
          w[4] == CUE_TAG | 100 << 8 | 10 and w[5] == (~w[4] & 0xFFFFFFFF) and vol_bal() == (100, 10),
          f"held {held_writes}, after {len(set_writes()) - n0}, WSET {[hex(x) for x in w]} (vol, mix) {vol_bal()}")
    n1 = len(set_writes())
    enter()
    c.periods(30)
    leave()
    c.periods(60)
    check("persist: cue mode entered and left with no turn -> nothing written", len(set_writes()) == n1,
          f"{io['writes'][-4:]}")
    power_on()
    check("persist: power-on -> VOL 100, MIX 10", vol_bal() == (100, 10), str(vol_bal()))
    # 3b. (2026-12-21) OUT: knob C in cue mode -> HP MIX, saved in WSET word 4's bit 15 (VOL's byte bit 7), read back
    n2 = len(set_writes())
    enter()
    knob(7, 4)                                          # H: CUE (MAIN ON)
    knob(6, 4)                                          # G: USB ON
    c.periods(30)
    leave()
    c.periods(60)
    w = words(WSET_SECTOR)
    out_saved = w[4]
    power_on()
    out_back = c.read(lay["cue_out"], 1)[0]
    usb_back = c.read(lay["cue_usbon"], 1)[0]
    check("persist: H to CUE and G to USB ON in cue mode -> WSET once, word 4 = 'CU' | (0x80 | 100) << 8 | 0x80 | 10 "
          "(bit 15: CUE, bit 7: USB); power-on -> both ON, VOL 100, MIX 10 back",
          len(set_writes()) - n2 == 2 and out_saved == CUE_TAG | (0x80 | 100) << 8 | 0x80 | 10
          and w[5] == (~w[4] & 0xFFFFFFFF) and out_back == 1 and usb_back == 1 and vol_bal() == (100, 10),
          f"writes {len(set_writes()) - n2} word {out_saved:#x} out {out_back} usb {usb_back} {vol_bal()}")
    enter()
    knob(7, -4)                                         # both back OFF, saved
    knob(6, -4)
    c.periods(30)
    leave()
    c.periods(60)
    check("persist: both back OFF -> word 4 = 'CU' | 100 << 8 | 10 again", words(WSET_SECTOR)[4] ==
          CUE_TAG | 100 << 8 | 10 and c.read(lay["cue_out"], 1)[0] == 0 and c.read(lay["cue_usbon"], 1)[0] == 0,
          f"{words(WSET_SECTOR)[4]:#x}")
    # 4. a WSET an earlier build wrote (words 4.. 0): the defaults stay
    disk[WSET_SECTOR] = wset_sector(0x800, 0)
    gen0 = rd32(lay["set_cue_gen"])
    power_on()
    check("persist: an earlier build's WSET (no cue word) -> VOL and MIX at their defaults 127, nothing taken",
          vol_bal() == (127, 127) and rd32(lay["set_cue_gen"]) == gen0, f"{vol_bal()} gen {gen0}")
    jank(host=False, usbfs=0)
    overbridge(c, lay, report, {"check": check, "rd32": rd32, "jank": jank, "enter": enter, "tap": tap, "leave": leave,
                                "cue": cue, "cuem": cuem, "on": on_, "usbw": usbw, "state": snapshot_state, "base": base,
                                "cells": cells, "knob": knob, "vol_bal": vol_bal, "writes": writes, "rx": r.rx,
                                "sim": sim})
    report["stream_words_cleared"] = {"am": sim["am_cleared"], "ob": sim["ob_cleared"]}
    print(f"stream words found cleared at cue_poll while held open: {report['stream_words_cleared']}", flush=True)

    report["cost"] = {k: v for k, v in cost.items() if k not in ("cur", "kcur")}
    report["cost"]["fade_calls"], report["cost"]["fade_max"] = fade["calls"], fade["max"]
    print(f"cost: {report['cost']}; none {report['cost_none_frame']}; fader {report['cost_fader_frame']}; "
          f"bright {report['cost_bright_frame']}", flush=True)
    report["fails"] = fails
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(report, indent=1, default=str))
    print("PASS" if not fails else f"FAIL: {len(fails)}: {fails}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
