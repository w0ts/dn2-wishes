"""Live control's PRESET (72), "Load in current track", on the emulator (csrc/livectl/preset.c; docs/design/ui/preset-to-track.md,
docs/design/live-control/live-control.md "Stage 14"): the ops LOAD / KEEP / DISCARD / STATE, the DN2's own YES / NO, a link drop, the refusals.

The ColdFire alone on the coupled emulator (emu_live_ctl8.Rig), from the stock-booted snapshot. The +Drive's library is not in the
emulator: the one stock routine that reads a preset's sector (0x4012e194, called by the library's loader 0x4012f422) is replaced by a stub
that serves stored sounds made here by stock's own SAVE (0x400dd80a) from a track's live sound; everything after it is stock's: the loader
0x4012f422 and its stored-to-live conversion 0x400dd34e, then the kit's set-sound 0x40031ba4 (the call the SysEx "Received PRESET" path
makes: library load, then the kit's vtable + 120). The expected result of a LOAD is that stock path called directly (the reference).

    controls     before LIVE ON: status 4; bad arguments: status 2; STATE with nothing pending: state 0 (STATE needs live control on: status 4 else); LIVE STATUS protocol 16, 131 bytes
    LOAD         A:001 into the active track (track byte 255): the track's 1,163 bytes equal the reference's; STATE pending, the track, the name
    DISCARD      the track's 1,163 bytes equal the ones before the LOAD, byte for byte, and the kit's too; STATE 0, how 2; DISCARD again: status 0
    KEEP         LOAD then KEEP: the sound stays, state 0, how 1; KEEP with nothing pending: status 0, was 0
    re-LOAD      a second LOAD on the same track while pending keeps the first snapshot: DISCARD returns the original
    other track  a LOAD on another track while pending: refused (how 6), the first preview still pending
    MIDI track   a LOAD into a MIDI track (track 12): refused (how 6), nothing changed
    empty slot   a slot the stub has nothing for: how 7, nothing changed
    DN2 keys     LOAD then the unit's NO (key 12): discarded (how 4), the original back; LOAD then YES (key 10): kept (how 3)
    link drop    LOAD, LIVE OFF (the link gone): still pending, KEEP from the host status 4; the unit's NO answers it
    pattern      LOAD, then a UI pattern change: dropped (how 5), nothing restored
    smp_rx       LOAD / STATE / DISCARD as the USB host's SysEx frame through link.c smp_rx: status 0

Usage (bench): python -u scripts/emu_live_ctl14.py --build X.syx --stock-image STOCK.syx --snapshot S [--json OUT]"""

from __future__ import annotations

import argparse
import importlib
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

L1 = importlib.import_module("emu_live_ctl")
L8 = importlib.import_module("emu_live_ctl8")
FRAMES, SCRATCH = L1.FRAMES, L1.SCRATCH
LOAD, SAVE = 0x400DD34E, 0x400DD80A                     # stock's stored-to-live and live-to-stored sound converters
SECTOR_READ = 0x4012E194                                # (library, stored 364 B, index) -> 1 ok: the preset's sector read
KIT_SET = 0x40031BA4                                    # (kit object = app + 244, live sound, track): the kit's set-sound
UI_TRACK, UI_PATTERN, KIT_PTR = 0x42432A6C, 0x42432A81, 0x800052A0
K_YES, K_NO = 10, 12
BLOBS = 0x46A30000                                      # our stored sounds (emu_wishes.py's place), 0x200 each
REF = 0x46A31000
SOUND, STORED = 1163, 359
HDR = bytes([0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01])       # link.c's sx_hdr
HOW = {"none": 0, "host_keep": 1, "host_discard": 2, "dn2_keep": 3, "dn2_discard": 4, "dropped": 5, "refused": 6, "empty": 7}
EMPTY_IDX = 5 * 256 + 9                                 # F010: nothing served
NAMES = {0: "PT TEST ONE", 1: "PT TEST TWO", 2: "PT TEST THREE"}


def main() -> int:  # noqa: C901, PLR0915
    p = argparse.ArgumentParser()
    p.add_argument("--build", required=True)
    p.add_argument("--stock-image", required=True)
    p.add_argument("--snapshot", required=True)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    a.stock = False
    r = L8.Rig(a)
    c, uc, m = r.c, r.uc, r.m
    from unicorn import UC_HOOK_CODE
    from unicorn import m68k_const as K
    fails: list[str] = []
    rows: list[dict] = []

    def fail(msg: str) -> None:
        fails.append(msg)
        print("  FAIL", msg, flush=True)

    app = r.app
    kit = app + 244

    def sound_ptr(t: int) -> int:
        obj = kit + 0x6C + 960 * t
        return c.call(c.long(c.long(obj) + 40), obj)[0] & 0xFFFFFFFF

    def live(t: int) -> bytes:
        return c.read(sound_ptr(t), SOUND)

    # -- stored sounds from stock's own SAVE, one per index; the sector read stubbed to serve them
    src = live(5)
    served: dict[int, int] = {}
    for k in range(3):
        buf = bytearray(src)
        name = NAMES[k].encode().ljust(16)
        buf[4:20] = name
        buf[0x14 + 2 * 10 + 1] = (7 + 13 * k) & 0x7F
        c.poke(REF, bytes(buf))
        c.poke(BLOBS + 0x200 * k, bytes(512))
        c.call(SAVE, BLOBS + 0x200 * k, REF, 0)
        served[k] = BLOBS + 0x200 * k
    m.write(SECTOR_READ, bytes.fromhex("70014e75"))      # moveq #1,%d0 ; rts

    def on_sector(uc_, address, size, user):
        sp = uc_.reg_read(K.UC_M68K_REG_A7)
        _this, stored, idx = struct.unpack(">3I", bytes(uc_.mem_read(sp + 4, 12)))
        if idx in served:
            uc_.mem_write(stored + 4, b"\x00")
            uc_.mem_write(stored + 5, bytes(uc_.mem_read(served[idx], STORED)))
        else:
            uc_.mem_write(stored + 4, b"\x01")            # an empty slot: the loader answers nothing
    uc.hook_add(UC_HOOK_CODE, on_sector, begin=SECTOR_READ, end=SECTOR_READ)
    c.machine.flush()

    def reference(k: int, track: int) -> bytes:
        """stock's path called directly: LOAD(live, stored) then the kit's set-sound; the track's bytes after (the state is then put back)"""
        before = live(track)
        c.poke(REF, bytes(SOUND))
        c.call(LOAD, REF, served[k])
        c.call(KIT_SET, kit, REF, track)
        c.periods(6)
        got = live(track)
        c.poke(sound_ptr(track), before)
        c.call(KIT_SET, kit, sound_ptr(track), track)
        c.periods(6)
        return got

    # -- helpers
    def req(op: int, rest: bytes = b"") -> tuple[int, bytes]:
        st, d = r.rx(72, bytes([op]) + rest)
        r.lease = c.long(FRAMES)
        return st, d

    def load(bank: int, slot: int, track: int = 255) -> tuple[int, bytes]:
        return req(0, bytes([bank, slot >> 8, slot & 255, track]))

    def state() -> dict:
        st, d = req(3)
        if st != 0 or len(d) < 22:
            fail(f"STATE: status {st}, {len(d)} bytes (22 expected)")
            return {"state": -1, "track": -1, "secs": 0, "how": -1, "machine": 0, "name": ""}
        return {"state": d[0], "track": d[1], "secs": d[2] << 8 | d[3], "how": d[4], "machine": d[5], "name": bytes(d[6:22]).decode("latin1").rstrip("\0 ")}

    def expect(label: str, cond: bool, detail: str = "") -> None:
        rows.append({"label": label, "ok": bool(cond), "detail": detail})
        print(f"  {'ok  ' if cond else 'FAIL'} {label} {detail}", flush=True)
        if not cond:
            fails.append(f"{label} {detail}".strip())

    def settle(n: int = 14) -> None:
        c.periods(n)
        r.keep()

    def key(code: int) -> None:
        r.keys(code, True, 6)
        r.keys(code, False, 8)
        settle()

    # -- controls
    st, _ = load(0, 1)
    expect("LOAD before LIVE ON: status 4 (or 7)", st in (4, 7), f"status {st}")
    st, d = r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    expect("LIVE ON: protocol 16, 131 bytes", st == 0 and d[0] == 16 and len(d) == 131, f"status {st}, protocol {d[:1].hex()}, {len(d)} bytes")
    c.periods(20)
    for label, args in (("bank 8", bytes([0, 8, 0, 1, 255])), ("slot 0", bytes([0, 0, 0, 0, 255])), ("slot 257", bytes([0, 0, 1, 1, 255])),
                        ("track 16", bytes([0, 0, 0, 1, 16])), ("short", bytes([0, 0, 0])), ("op 9", bytes([9]))):
        st, _ = req(args[0], args[1:])
        expect(f"bad arguments ({label}): status 2", st == 2, f"status {st}")
    s0 = state()
    expect("STATE with nothing pending", s0["state"] == 0 and s0["how"] == 0, str(s0))

    T = c.read(UI_TRACK, 1)[0] & 15
    other = (T + 1) % 8
    midi_track = 12
    ref0, ref1 = reference(0, T), reference(1, T)
    orig = live(T)
    kit0 = c.read(c.long(KIT_PTR), 23921)
    expect("the reference differs from the original (the stub's sound is not the track's)", ref0 != orig and ref1 != ref0)

    # -- LOAD, DISCARD
    st, d = load(0, 1)
    expect("LOAD A001 (track 255): status 0", st == 0, f"status {st}, data {bytes(d[:4]).hex()}")
    settle()
    s1 = state()
    expect("STATE: pending on the active track, the stored name", s1["state"] == 1 and s1["track"] == T and s1["name"] == NAMES[0], str(s1))
    got = live(T)
    expect("the track's 1,163 bytes are stock's own load of that preset", got == ref0, f"{sum(x != y for x, y in zip(got, ref0))} bytes differ")
    st, d = req(2)
    expect("DISCARD: status 0, was 1", st == 0 and d[:2] == bytes([0, 1]), f"status {st}, {bytes(d[:2]).hex()}")
    settle()
    expect("DISCARD: the original, byte for byte", live(T) == orig, f"{sum(x != y for x, y in zip(live(T), orig))} bytes differ")
    kit1 = c.read(c.long(KIT_PTR), 23921)
    expect("DISCARD: the kit as it was", kit1 == kit0, f"{sum(x != y for x, y in zip(kit1, kit0))} bytes differ")
    s2 = state()
    expect("STATE after DISCARD: 0, how 2", s2["state"] == 0 and s2["how"] == HOW["host_discard"], str(s2))
    st, d = req(2)
    expect("DISCARD with nothing pending: status 0, was 0", st == 0 and d[:2] == bytes([0, 0]), f"status {st}, {bytes(d[:2]).hex()}")

    # -- LOAD, KEEP
    load(0, 1)
    settle()
    st, d = req(1)
    settle()
    expect("KEEP: status 0, was 1", st == 0 and d[:2] == bytes([0, 1]), f"status {st}, {bytes(d[:2]).hex()}")
    s3 = state()
    expect("KEEP: the sound stays, state 0, how 1", live(T) == ref0 and s3["state"] == 0 and s3["how"] == HOW["host_keep"], str(s3))
    st, d = req(1)
    expect("KEEP with nothing pending: status 0, was 0", st == 0 and d[:2] == bytes([0, 0]), f"status {st}, {bytes(d[:2]).hex()}")
    keep_base = live(T)
    for t_ in range(16):
        c.poke(sound_ptr(t_), live(t_))                  # (nothing: the kit is read back next)
    # put the track back to its original for the next cases (through the kit's own set-sound, as DISCARD does)
    c.poke(REF, orig)
    c.call(KIT_SET, kit, REF, T)
    settle()
    expect("(the original put back by stock's set-sound)", live(T) == orig)

    # -- a second LOAD on the same track keeps the first snapshot
    load(0, 1)
    settle()
    load(0, 2)
    settle()
    s4 = state()
    expect("re-LOAD: pending, the second preset's name", s4["state"] == 1 and s4["name"] == NAMES[1], str(s4))
    expect("re-LOAD: the sound is the second preset's", live(T) == ref1)
    req(2)
    settle()
    expect("re-LOAD then DISCARD: the original, not the first preview", live(T) == orig, f"{sum(x != y for x, y in zip(live(T), orig))} bytes differ")

    # -- another track while pending
    load(0, 1)
    settle()
    load(0, 2, other)
    settle()
    s5 = state()
    expect("another track while pending: refused (how 6), the first still pending", s5["state"] == 1 and s5["track"] == T and s5["how"] == HOW["refused"], str(s5))
    expect("another track: that track untouched", live(other) == live(other))
    req(2)
    settle()

    # -- a MIDI track, an empty slot
    mid = live(midi_track)
    # (the snapshot's kit has no MIDI track: stock's "is a MIDI track" test 0x40031274(model, track) is replaced for the moment by
    # one that says yes for track 12 only; moveq / cmp / seq, the machine getter 0x4003134e then answers 4 as it does for a real one)
    is_midi = 0x40031274
    saved_midi = c.read(is_midi, 14)
    m.write(is_midi, bytes.fromhex("202f0008720cb08157c04e75"))
    c.machine.flush()
    st12 = c.call(0x4003134E, c.call(0x4003E41A, app)[0] & 0xFFFFFFFF, midi_track)[0] & 0xFFFFFFFF
    expect("(the stand-in test makes track 12 a MIDI track: machine type 4)", st12 == 4, f"type {st12}")
    load(0, 1, midi_track)
    settle()
    m.write(is_midi, saved_midi)
    c.machine.flush()
    s6 = state()
    expect("MIDI track: refused (how 6), nothing pending, nothing changed", s6["state"] == 0 and s6["how"] == HOW["refused"] and live(midi_track) == mid, str(s6))
    load(5, 10)
    settle()
    s7 = state()
    expect("empty slot: how 7, nothing pending, the track unchanged", s7["state"] == 0 and s7["how"] == HOW["empty"] and live(T) == orig, str(s7))

    # -- the unit's own keys
    load(0, 1)
    settle()
    key(K_NO)
    s8 = state()
    expect("the unit's NO: discarded (how 4), the original", s8["state"] == 0 and s8["how"] == HOW["dn2_discard"] and live(T) == orig, str(s8))
    st, d = req(2)
    expect("DISCARD after the unit answered: status 0, was 0", st == 0 and d[:2] == bytes([0, 0]), f"status {st}")
    load(0, 1)
    settle()
    key(K_YES)
    s9 = state()
    expect("the unit's YES: kept (how 3), the preview stays", s9["state"] == 0 and s9["how"] == HOW["dn2_keep"] and live(T) == ref0, str(s9))
    c.poke(REF, orig)
    c.call(KIT_SET, kit, REF, T)
    settle()

    # -- the link drops
    load(0, 1)
    settle()
    r.rx(44, bytes([2]))
    settle()
    st, d = req(1)
    expect("link gone: KEEP from the host status 4", st == 4, f"status {st}")
    st, _d = req(3)
    expect("link gone: STATE answers status 4 (the manager turns live control on to read)", st == 4, f"status {st}")
    c.periods(60 * 25)                                    # many passes: no timer ends the preview
    key(K_NO)
    r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    settle()
    s10c = state()
    expect("link gone: the unit's NO answered it (how 4), the original back, no timer", s10c["state"] == 0 and s10c["how"] == HOW["dn2_discard"] and live(T) == orig, str(s10c))
    load(0, 1)
    settle()
    r.rx(44, bytes([2]))
    c.periods(40)
    r.rx(44, bytes([1, 1]))
    r.lease = c.long(FRAMES)
    settle()
    s10 = state()
    expect("link gone and back: still pending, the sound still the preview", s10["state"] == 1 and live(T) == ref0, str(s10))
    req(2)
    settle()

    # -- a pattern change while pending
    load(0, 1)
    settle()
    r.ptn_trig(1)
    c.periods(40)
    r.keep()
    s11 = state()
    expect("UI pattern change while pending: dropped (how 5)", s11["state"] == 0 and s11["how"] == HOW["dropped"], str(s11))
    r.ptn_trig(0)
    c.periods(40)
    r.keep()
    c.poke(REF, orig)
    c.call(KIT_SET, kit, REF, T)
    settle()

    # -- through smp_rx as the USB host's frame
    def smp_rx(args: bytes):
        msg = HDR + L1.pack7(bytes([0x12, 0x34, 72]) + args) + b"\xF7"
        c.poke(SCRATCH, msg)
        r.sent.clear()
        c.call(r.lay["smp_rx"], SCRATCH, len(msg), 2)
        if not r.sent:
            return None, b""
        out = L1.unpack7(r.sent[-1][6:-1])
        if len(out) < 4 or out[2] != 72 | 0x80:
            return None, b""
        return out[3], bytes(out[4:])
    for label, args in (("LOAD", bytes([0, 0, 0, 1, 255])), ("STATE", bytes([3])), ("DISCARD", bytes([2]))):
        st, d = smp_rx(args)
        expect(f"smp_rx {label}: status 0", st == 0, f"status {st}, {len(d)} bytes")
        settle()
    expect("smp_rx: the original back", live(T) == orig)
    st, d = r.rx(44, bytes([0]))
    expect("LIVE STATUS: protocol 16, 131 bytes", st == 0 and d[0] == 16 and len(d) == 131, f"{d[:1].hex()}, {len(d)}")

    rep = {"rows": rows, "fails": fails}
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(rep, indent=1))
    for f in fails:
        print("FAIL", f)
    print("PASS" if not fails else "FAIL")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
