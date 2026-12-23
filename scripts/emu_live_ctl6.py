"""Live control's stage 6 on the emulator (csrc/livectl/set.c, info.c, live.c; docs/design/live-control/live-control.md "Stage 6"): SCALE SET,
MIXER SET, MUTE SET against stock doing the same edits through its own pages; SCALE's root and key mode; STEPS' playing
byte.

The ColdFire alone on the coupled emulator (as emu_live_ctl.py: the UI, the audio ISR, the sequencer), from the
stock-booted snapshot, track 1 selected. Two runs, compared step by step by the gate:

    (build)   the edits of PLAN through lc_rx as the MIDI task calls it (55, 56, 57), the UI passes applying them;
              SCALE (50) read back after each scale step (its root and key mode against the RAM and stock's getters);
              bad arguments status 2, before LIVE ON status 4, a full queue status 5, LIVE OFF dropping what waits;
              STEPS' playing byte through PLAY / STOP and a MIDI START / STOP / CONTINUE against stock's running test.
    --stock   the stock image: the same edits through stock's own UI: the KEYBOARD SETUP page's encoders E (key mode),
              F (ROOT), G (SCALE) ([FUNC] + [KEYBOARD]); the AMP page's G (PAN) and H (VOL), the FX page's E / F / G
              (DEL / REV / CHR sends) and the LEVEL encoder, turned until the value is the plan's; [FUNC] + [TRIG n]
              for the mutes.
    SOLO      (2026-12-22, protocol 24) 57 with which 1 is refused with status 2 in every state, and stock's solo masks stay
              as they were; a solo set by stock's own solo setter (as MIDI CC 93 does; no panel path for it was found) is
              kept by a refused SOLO and reported read only by MIXER (45). Both runs set and clear that solo the same way.

Recorded after each step (both runs, compared by the gate): a hash of the playing pattern (the whole 122,478-byte
block), every u16 the step changed in the kit (23,921 bytes) and in the frame's voice parameter copies (0x80003af0 ..
0x80005218; by change, as the build's kit holds our own state too), the project
settings' mute and solo masks and the ISR's copies (0x80005218 / 0x8000521c), and the last call of each stock setter
(the scale / root setters' value, the sound model's write: id, u16, track; the frame's parameter hand-over 0x4002585a:
value, track, slot; mute / solo: track, on). Only our run's flags differ by design: the p-lock record flag 0 (the page
passes 1) and the MIDI echo 0 (the keys pass 1).

Usage (bench): python -u scripts/emu_live_ctl6.py --build X.syx --stock-image STOCK.syx --snapshot S [--stock]
              [--json OUT]"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L1 = importlib.import_module("emu_live_ctl")
L2 = importlib.import_module("emu_live_ctl2")
Paced, SEQ_PATTERN, UI_TRACK, SCRATCH, STRIDE, KIT_PTR = (L1.Paced, L1.SEQ_PATTERN, L1.UI_TRACK, L1.SCRATCH, L1.STRIDE,
                                                          L1.KIT_PTR)
usb_setup, TRACK_SELECT = L2.setup, L2.TRACK_SELECT

APP_FN, TRK_BASE = 0x4018AC5A, 0x4003EFA8
P_SIZE, KIT_SIZE = 122478, 23921
SHADOW, SHADOW_END = 0x80003AF0, 0x80005218
REC_MUTE, REC_SOLO, MUTE, SOLO = 0x42432A85, 0x42432A89, 0x80005218, 0x8000521C
P_FLAGS, P_SCALE, P_KEY, P_ROOT = 0x1DD61, 0x1DD5D, 0x1DD5E, 0x1DD5F
T_OCT, T_SCALE, T_KEY, T_ROOT = 0x491, 0x492, 0x493, 0x494
ROOT_GET, KEY_GET, SCALE_GET = 0x4003BCE2, 0x4003BC16, 0x4003BDB2      # (pattern model) -> the active track's
SOLO_SET = 0x400498EE
RUNNING = 0x400D86C0
MIDI_START, MIDI_STOP, MIDI_CONT, RX_TRANSPORT = 0x40120CC2, 0x40120DFE, 0x40120D68, 0x42432B25
K_AMP, K_FX, K_NO, K_FUNC, K_KEYBOARD, K_PLAY, K_STOP, K_TRIG1 = 4, 5, 12, 17, 18, 20, 21, 25
ENC_E, ENC_F, ENC_G, ENC_H, ENC_LEVEL = 4, 5, 6, 7, 8
SLOTS = {0: 90, 1: 89, 2: 86, 3: 87, 4: 88}                # MIXER SET param -> sound slot (VOL PAN DEL REV CHR)
MIX_KEYS = {0: (K_AMP, ENC_H), 1: (K_AMP, ENC_G), 2: (K_FX, ENC_E), 3: (K_FX, ENC_F), 4: (K_FX, ENC_G), 5: (K_AMP, ENC_LEVEL)}
WATCH = {0x4005077E: ("trk.scale", 2), 0x4003AA44: ("ps.scale", 2), 0x4005099C: ("trk.root", 2),
         0x4003AF50: ("ps.root", 2), 0x40037B74: ("snd.write", 6), 0x4002585A: ("frame.param", 3),
         0x40032998: ("level", 4), 0x40049746: ("mute", 4), 0x400498EE: ("solo", 4), 0x4003F1AE: ("plock.rec", 4)}

# the plan, the same in both runs: (kind, args). scale: (track or 255, name index, root or 255, per-track flags bits 0..2);
# mixer: (track or 255, param, value); mute: (which, mask); select: track (stock's select, both runs)
PLAN = [
    ("select", 0),
    ("scale", (255, 12, 255, 0)),        # the pattern's scale -> Harmonic Min (stock 11)
    ("scale", (255, 12, 5, 0)),          # ... its root -> F
    ("scale", (2, 1, 11, 6)),            # per track (ROOT, SCALE): track 3 -> Ionian (stock 0), root B
    ("scale", (255, 4, 3, 6)),           # ... the active track (1) -> Lydian (stock 3), root D#
    ("scale", (2, 21, 255, 6)),          # ... track 3 -> Phrygian Dom (stock 20), root unchanged
    ("lowbyte", 0x37),                   # track 1's VOL slot given a low byte (both runs), to see it kept
    ("mixer", (255, 0, 100)),            # VOL 100
    ("mixer", (255, 1, 40)),             # PAN 40
    ("mixer", (255, 2, 20)),             # DEL send 20
    ("mixer", (255, 3, 90)),             # REV send 90
    ("mixer", (255, 4, 64)),             # CHR send 64
    ("mixer", (255, 5, 80)),             # LEVEL 80
    ("mixer", (2, 0, 50)),               # track 3's VOL 50
    ("mixer", (2, 5, 110)),              # track 3's LEVEL 110
    ("mixer", (255, 0, 127)),            # VOL 127 with the low byte: stock clamps it to 0x7f00
    ("mute", (0, 0x0014)),               # tracks 3 and 5 muted
    ("mute", (0, 0x0010)),               # track 3 unmuted
    ("nosolo", 0x0002),                  # SOLO refused (status 2): the masks unchanged (2026-12-22)
    ("solo_cc", 0x0004),                 # track 3 soloed by stock's own solo setter (as MIDI CC 93), both runs
    ("nosolo", 0x0000),                  # SOLO off refused: track 3's solo kept, MIXER (45) reports it
    ("solo_cc", 0x0000),                 # stock's setter lets it go
    ("mute", (0, 0x0000)),               # every mute off
]


def h(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:16]


def main() -> int:  # noqa: C901, PLR0915
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--stock", action="store_true")
    p.add_argument("--json", default=None)
    a = p.parse_args()
    c = Paced(a.stock_image if a.stock else a.build, a.snapshot, a.stock_image, dsp=False)
    m, uc, pn = c.machine, c.uc, c.panel
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    sent, syms = usb_setup(c, a.stock)
    lay = {} if a.stock else json.loads((HERE.parent / "src/dnfw/mods/waverider_code.json").read_text())["layout"]
    fails: list[str] = []
    rep: dict = {"stock": a.stock, "fails": fails}
    calls: list[list] = []

    def on_call(uc_, address, size, user):
        name, n = WATCH[address]
        sp = uc.reg_read(K.UC_M68K_REG_A7)
        calls.append([name, *struct.unpack(f">{n}i", bytes(uc.mem_read(sp + 4, 4 * n)))])
    for va in WATCH:
        uc.hook_add(UC_HOOK_CODE, on_call, begin=va, end=va)
    cost = {"poll": 0, "poll_max": 0}
    if not a.stock:                                     # our instructions in set.c's UI pass (stock's setters apart)
        order = sorted(syms.items(), key=lambda x: x[1])
        cur = {"n": 0}

        def on_ours(uc_, address, size, user):
            cost["poll"] += 1
            cur["n"] += 1

        def on_entry(uc_, address, size, user):
            cost["poll_max"] = max(cost["poll_max"], cur["n"])
            cur["n"] = 0
        for name in ("lc_set_poll", "set_scale", "set_mixer", "set_mute", "pattern_model"):
            if name in syms:
                b = syms[name]
                uc.hook_add(UC_HOOK_CODE, on_ours, begin=b, end=next(v for k, v in order if v > b) - 1)
        uc.hook_add(UC_HOOK_CODE, on_entry, begin=syms["lc_set_poll"], end=syms["lc_set_poll"])
    m.flush()

    def key(code):
        return divmod(code - 1, 8)

    def rx(cmd, args: bytes):
        rq = bytes([0x12, 0x34, cmd]) + args
        c.poke(SCRATCH, rq + bytes(4))
        rp = SCRATCH + 0x100
        c.poke(rp, bytes(160))
        r, _pc = c.call(lay["lc_rx"], cmd, SCRATCH, len(rq), rp, 4, rp + 3)
        out = c.read(rp, r)
        return out[3], out[4:]

    def s32(va):
        return struct.unpack(">i", c.read(va, 4))[0]

    c.periods(8)
    pat = c.long(SEQ_PATTERN)
    kit = c.long(KIT_PTR)
    app = c.call(APP_FN)[0] & 0xFFFFFFFF
    tb = c.call(TRK_BASE, app)[0] & 0xFFFFFFFF

    prev = {"kit": c.read(kit, KIT_SIZE), "frame": c.read(SHADOW, SHADOW_END - SHADOW)}

    def diff(name, base, n):
        """the u16 words of NAME that changed since the last step: [offset, before, after] (the build's kit and frame
        hold our own state too, so the runs are compared by what each edit changed)"""
        now = c.read(base, n)
        out = [[k, prev[name][k:k + 2].hex(), now[k:k + 2].hex()] for k in range(0, n - 1, 2)
               if prev[name][k:k + 2] != now[k:k + 2]]
        prev[name] = now
        return out[:64]

    def state():
        return {"pattern": h(c.read(pat, P_SIZE)), "kit": diff("kit", kit, KIT_SIZE),
                "frame": diff("frame", SHADOW, SHADOW_END - SHADOW),
                "masks": [c.long(REC_MUTE), c.long(REC_SOLO), c.long(MUTE), c.long(SOLO)]}

    def turn(ch, d):
        pn.m.pc = pn.panelin.encoder(pn.m.m, pn.profile, ch, d)
        pn.settle(5_000_000)
        c.periods(4)

    def turn_to(ch, read, target, label, fine=False):
        """stock's encoder CH turned until READ() is TARGET (small turns near it, or always with FINE: the ROOT encoder
        moves the octave when it passes B or C)"""
        for _ in range(600):
            v = read()
            if v == target:
                return True
            gap = target - v
            turn(ch, (12 if gap > 0 else -12) if abs(gap) > 3 and not fine else (3 if gap > 0 else -3))
        fails.append(f"stock's encoder {ch} never reached {target} for {label} (at {read()})")
        return False

    def open_kb():
        pn.hold(key(K_FUNC), 3_000_000)
        pn.tap(key(K_KEYBOARD))
        pn.let_go(key(K_FUNC))
        c.periods(6)

    def close_page():
        pn.tap(key(K_NO))
        c.periods(4)

    lease = {"at": c.long(L1.FRAMES)}

    def keep_lease():
        if not a.stock and c.long(L1.FRAMES) - lease["at"] > 6000:
            rx(44, bytes([0]))
            lease["at"] = c.long(L1.FRAMES)

    if not a.stock:
        for cmd, args in ((55, bytes([0, 1, 255])), (56, bytes([0, 0, 64])), (57, bytes([0, 0, 0]))):
            st, _ = rx(cmd, args)
            if st != 4:
                fails.append(f"{cmd} before LIVE ON: status {st}, not 4")
        st, d = rx(44, bytes([1, 1]))
        if st != 0 or d[0] != 24 or len(d) != 131:
            fails.append(f"LIVE ON: status {st}, protocol {d[:1].hex()} (24 expected), {len(d)} bytes (131 expected)")
        for cmd, bad in ((55, bytes([16, 0, 255])), (55, bytes([0, 36, 255])), (55, bytes([0, 0, 12])), (55, bytes([0, 0])),
                         (55, bytes([254, 0, 0])), (56, bytes([16, 0, 0])), (56, bytes([0, 6, 0])), (56, bytes([0, 0, 128])),
                         (56, bytes([0, 0])), (57, bytes([2, 0, 0])), (57, bytes([1, 0, 0])), (57, bytes([1, 0, 2])),
                         (57, bytes([0, 0]))):
            st, _ = rx(cmd, bad)
            if st != 2:
                fails.append(f"{cmd} {bad.hex()}: status {st}, not 2")
    steps = []
    for kind, arg in PLAN:
        n0 = len(calls)
        if kind == "select":
            c.call(TRACK_SELECT, arg)
            c.periods(4)
            state()
            continue
        if kind == "lowbyte":
            va = kit + 52 + 0x14 + 2 * 90
            c.poke(va + 1, bytes([arg]))
            state()
            continue
        if kind == "scale":
            trk, name, root, flags = arg
            c.poke(pat + P_FLAGS, bytes([(c.read(pat + P_FLAGS, 1)[0] & ~7 & 0xFF) | flags]))
            t = c.read(UI_TRACK, 1)[0] if trk == 255 else trk
            sva = pat + STRIDE * t + T_SCALE if flags & 4 else pat + P_SCALE
            rva = pat + STRIDE * t + T_ROOT if flags & 2 else pat + P_ROOT
            if a.stock:
                act = c.read(UI_TRACK, 1)[0]
                if t != act:
                    c.call(TRACK_SELECT, t)
                    c.periods(4)
                open_kb()
                turn_to(ENC_G, lambda: struct.unpack(">b", c.read(sva, 1))[0], name - 1, f"scale {arg}")
                if root != 255:
                    turn_to(ENC_F, lambda: c.read(rva, 1)[0], root, f"root {arg}", fine=True)
                close_page()
                if t != act:
                    c.call(TRACK_SELECT, act)
                    c.periods(4)
            else:
                st, d = rx(55, bytes([trk, name, root]))
                if st != 0 or d != bytes([t, name, root]):
                    fails.append(f"SCALE SET {arg}: status {st}, {d.hex()}")
                c.periods(6)
                # SCALE (50) read back: the index, root and key mode against the RAM; for the active track, stock's getters
                st, d = rx(50, bytes([t, 35, 1]))
                fl = c.read(pat + P_FLAGS, 1)[0]
                want_root = c.read(rva, 1)[0] % 12
                want_key = c.read(pat + STRIDE * t + T_KEY if fl & 1 else pat + P_KEY, 1)[0]
                got = (d[1], d[6], d[7]) if st == 0 and len(d) >= 8 else None
                if got != (name, want_root, want_key):
                    fails.append(f"SCALE after SCALE SET {arg}: (scale, root, key mode) {got}, RAM {(name, want_root, want_key)}")
                if t == c.read(UI_TRACK, 1)[0]:
                    stock = (c.call(SCALE_GET, tb)[0] + 1 & 0xFF, c.call(ROOT_GET, tb)[0] & 0xFF, c.call(KEY_GET, tb)[0] & 0xFF)
                    if got != stock:
                        fails.append(f"SCALE after SCALE SET {arg}: {got}, stock's getters {stock}")
                if st == 0 and (d[4] != 35 or d[5] != 1 or len(d) != 8 + 1 + d[8]):
                    fails.append(f"SCALE (track, 35, short): {d.hex()} (jank's poll: the header, root, key mode, one name)")
        elif kind == "mixer":
            trk, prm, val = arg
            t = c.read(UI_TRACK, 1)[0] if trk == 255 else trk
            va = kit + 0x14 + 2 * t if prm == 5 else kit + 52 + 1163 * t + 0x14 + 2 * SLOTS[prm]
            if a.stock:
                act = c.read(UI_TRACK, 1)[0]
                if t != act:
                    c.call(TRACK_SELECT, t)
                    c.periods(4)
                pk, ch = MIX_KEYS[prm]
                pn.tap(key(pk))
                c.periods(6)
                turn_to(ch, lambda: c.read(va, 1)[0], val, f"mixer {arg}")
                pn.tap(key(pk))
                c.periods(6)
                if t != act:
                    c.call(TRACK_SELECT, act)
                    c.periods(4)
            else:
                st, d = rx(56, bytes([trk, prm, val]))
                if st != 0 or d != bytes([t, prm, val]):
                    fails.append(f"MIXER SET {arg}: status {st}, {d.hex()}")
                c.periods(6)
                st, d = rx(45, b"")
                col = 5 if prm == 5 else prm
                if st != 0 or d[10 + 6 * t + col] != c.read(va, 1)[0]:
                    fails.append(f"MIXER after MIXER SET {arg}: status {st}, reads {d[10 + 6 * t + col] if st == 0 else None}, "
                                 f"the kit {c.read(va, 1)[0]}")
        elif kind == "solo_cc":                                     # stock's solo setter, as MIDI CC 93 calls it (echo 0)
            now = c.long(REC_SOLO)
            for t in range(16):
                if (now >> t & 1) != (arg >> t & 1):
                    c.call(SOLO_SET, app + 48, t, arg >> t & 1, 0)
            c.periods(6)
        elif kind == "nosolo":                                      # stock: nothing (the build refuses it)
            if not a.stock:
                before = [c.long(REC_SOLO), c.long(SOLO), c.long(REC_MUTE), c.long(MUTE)]
                st, d = rx(57, bytes([1, arg >> 8, arg & 0xFF]))
                c.periods(6)
                after = [c.long(REC_SOLO), c.long(SOLO), c.long(REC_MUTE), c.long(MUTE)]
                if st != 2 or after != before:
                    fails.append(f"SOLO {arg:#06x}: status {st} (2), masks {[hex(x) for x in before]} -> {[hex(x) for x in after]}")
                st, d = rx(45, b"")
                if st != 0 or struct.unpack(">I", d[4:8])[0] != after[1]:
                    fails.append(f"MIXER after a refused SOLO: status {st}, solo {d[4:8].hex() if st == 0 else None}, "
                                 f"stock's {after[1]:#x}")
        elif kind == "mute":
            which, mask = arg
            if a.stock:
                now = c.long(REC_SOLO if which else REC_MUTE)
                if which:
                    for t in range(16):
                        if (now >> t & 1) != (mask >> t & 1):
                            c.call(SOLO_SET, app + 48, t, mask >> t & 1, 0)
                    c.periods(6)
                else:
                    pn.hold(key(K_FUNC), 3_000_000)
                    for t in range(16):
                        if (now >> t & 1) != (mask >> t & 1):
                            pn.tap(key(K_TRIG1 + t))
                    pn.let_go(key(K_FUNC))
                    c.periods(6)
            else:
                st, d = rx(57, bytes([which, mask >> 8, mask & 0xFF]))
                if st != 0 or d != bytes([which, mask >> 8, mask & 0xFF]):
                    fails.append(f"MUTE SET {arg}: status {st}, {d.hex()}")
                c.periods(6)
                st, d = rx(45, b"")
                if st != 0 or struct.unpack(">I", d[4 * which:4 * which + 4])[0] != mask:
                    fails.append(f"MIXER after MUTE SET {arg}: status {st}, {d[:8].hex()}")
        keep_lease()
        cl = calls[n0:]
        last = {}
        for x in cl:
            if x[0] == "snd.write":
                last[x[0]] = [x[2], x[3], x[4]]                     # id, u16, track (the flags apart)
                if not a.stock and x[5] != 0:
                    fails.append(f"{kind} {arg}: the sound model's write with the p-lock record flag {x[5]}")
            elif x[0] in ("mute", "solo"):
                last.setdefault(x[0], []).append([x[2], x[3]])     # every track changed, on (the echo apart)
                if not a.stock and x[4] != 0:
                    fails.append(f"{kind} {arg}: stock's {x[0]} setter with the MIDI echo {x[4]}")
            elif x[0] == "level":
                last[x[0]] = [x[2], x[3]]
            elif x[0] in ("trk.scale", "ps.scale", "trk.root"):
                last[x[0]] = x[2]
            elif x[0] == "ps.root":                                 # stored mod 12 (the page passes octave x 12 + root)
                last[x[0]] = x[2] % 12
            elif x[0] == "frame.param":
                last[x[0]] = x[1:]
        if not a.stock and any(x[0] == "plock.rec" for x in cl):
            fails.append(f"{kind} {arg}: the p-lock recorder was called")
        st_ = state()
        steps.append({"what": kind, "arg": list(arg) if isinstance(arg, tuple) else [arg], **st_, "last": last})
        print(f"  {kind} {arg}: {st_}, last {last}", flush=True)
    rep["steps"] = steps
    rep["values"] = {"track1": list(c.read(pat + T_OCT, 4)), "track3": list(c.read(pat + STRIDE * 2 + T_OCT, 4)),
                     "pattern": list(c.read(pat + P_SCALE, 3)), "vol1": c.read(kit + 52 + 0x14 + 180, 2).hex()}
    print(f"  values: {rep['values']}", flush=True)

    if not a.stock:
        # the queue: 16 writes wait, the 17th is refused (5); LIVE OFF drops what waits (counted), nothing changes
        before = state()
        st0, d0 = rx(44, bytes([0]))
        ref0 = struct.unpack(">I", d0[68:72])[0] if st0 == 0 and len(d0) == 131 else None
        sts = [rx(57, bytes([0, 0, 0]))[0] for _ in range(17)]
        if sts != [0] * 16 + [5]:
            fails.append(f"17 writes before a UI pass: statuses {sts}")
        rx(44, bytes([2]))
        c.periods(6)
        st1, d1 = rx(44, bytes([0]))
        ref1 = struct.unpack(">I", d1[68:72])[0] if st1 == 0 and len(d1) == 131 else None
        if ref0 is None or ref1 != ref0 + 16 or state() != before:
            fails.append(f"LIVE OFF with 16 writes waiting: refused {ref0} -> {ref1}, state changed {state() != before}")
        st, d = rx(57, bytes([0, 0, 0]))
        if st != 4:
            fails.append(f"MUTE SET after LIVE OFF: status {st}, not 4")
        rx(44, bytes([1, 1]))
        lease["at"] = c.long(L1.FRAMES)
        rep["status"] = {"sets": struct.unpack(">I", d1[64:68])[0] if st1 == 0 else None, "refused": ref1}

        # STEPS' playing byte against stock's running test, through PLAY / STOP and a MIDI START / STOP / CONTINUE
        play_rows = []

        def steps_now(label):
            st, d = rx(46, bytes([0, 255]))
            q = c.call(RUNNING)[0] & 0xFFFFFFFF
            row = [label, s32(0x42C5B918), s32(0x42C5B994), q, d[4] if st == 0 else None, d[5] if st == 0 else None]
            play_rows.append(row)
            if st != 0 or d[5] != int(q == 1) or (q == 1) != (d[4] != 255):
                fails.append(f"STEPS {label}: playing {d[5] if st == 0 else None}, step {d[4] if st == 0 else None}, "
                             f"stock's test {q}")
        steps_now("stopped")
        pn.tap(key(K_PLAY))
        c.periods(60)
        steps_now("after PLAY")
        pn.tap(key(K_STOP))
        c.periods(30)
        steps_now("after STOP")
        c.poke(RX_TRANSPORT, struct.pack(">I", 1))
        for label, fn in (("after a MIDI START", MIDI_START), ("after a MIDI STOP", MIDI_STOP),
                          ("after a MIDI CONTINUE", MIDI_CONT), ("after a MIDI STOP again", MIDI_STOP)):
            c.call(fn, 0, 0, 1)
            c.periods(40)
            keep_lease()
            steps_now(label)
        rep["playing"] = play_rows
        for r in play_rows:
            print(f"  STEPS {r[0]}: 0x42c5b918 {r[1]}, 0x42c5b994 {r[2]}, stock's test {r[3]}, step {r[4]}, playing {r[5]}",
                  flush=True)
        if [r[5] for r in play_rows] != [0, 1, 0, 1, 0, 1, 0]:
            fails.append(f"STEPS playing bytes {[r[5] for r in play_rows]}, not 0 1 0 1 0 1 0")
        rep["cost"] = cost
        print(f"  cost: {cost}", flush=True)
    rep["halt"] = c.halt
    if c.halt:
        fails.append(f"halt: {c.halt}")
    for f in fails:
        print(f"  FAIL: {f}", flush=True)
    print(f"emu_live_ctl6{' --stock' if a.stock else ''}: {'PASS' if not fails else 'FAIL'}", flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(main())
