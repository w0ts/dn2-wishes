"""wish_voice_type (csrc/wishes/hooks.S, 2026-12-14): each voice's machine type in the DSP frame, MIDI (4) for every
voice while every track of the playing kit is MIDI (the User's DN2: an all-MIDI project idled at 71 % DSP, its voices
still rendered as the synths they last played).

The committed ColdFire chunk (src/dnfw/mods/waverider_code.json) runs in Unicorn's ColdFire, entered as the frame
builder's jsr at 0x4002757c enters it: %a0 the voice's mirror row (its type at +3468), %d2 = 2 v + 2. The edit itself
is checked in the committed edit list (stock's six bytes -> jsr wish_voice_type)."""

from __future__ import annotations

import json
import pathlib
import struct

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEC = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
KIT_PTR = 0x800052A0
KIT = 0x40800000
MIRROR = 0x80003AF0                     # voice v's row: MIRROR + 153 v; its type at + 3468
STACK, RET = 0x46A00000, 0x46A00F00
SITE = 0x4002757C


def test_the_frame_builders_type_goes_through_the_hook():
    edits = [e for e in SPEC["edits"] if e["va"] == SITE]
    assert len(edits) == 1
    assert edits[0]["stock"] == "10280d8c4880"                       # move.b 3468(%a0),%d0 ; ext.w %d0
    assert edits[0]["new"] == "4eb9" + struct.pack(">I", SPEC["layout"]["wish_voice_type"]).hex()


class Hook:
    def __init__(self):
        unicorn = pytest.importorskip("unicorn")
        from unicorn.m68k_const import UC_CPU_M68K_CFV4E
        self.K = __import__("unicorn.m68k_const", fromlist=["x"])
        self.uc = unicorn.Uc(unicorn.UC_ARCH_M68K, unicorn.UC_MODE_BIG_ENDIAN)
        self.uc.ctl_set_cpu_model(UC_CPU_M68K_CFV4E)
        self.uc.mem_map(0x40000000, 0x08000000)
        self.uc.mem_map(0x80000000, 0x00010000)
        self.uc.mem_write(SPEC["c_chunk"]["load"], bytes.fromhex(SPEC["c_chunk"]["code"]))
        if "c_cold_chunk" in SPEC:                   # (2026-12-27, cfcold) the cold half: its own chunk
            self.uc.mem_write(SPEC["c_cold_chunk"]["load"], bytes.fromhex(SPEC["c_cold_chunk"]["code"]))
        self.uc.mem_write(RET, bytes.fromhex("4e71"))
        self.at = SPEC["layout"]["wish_voice_type"]
        self.flag = SPEC["layout"]["wish_vt_midi"]

    def kit(self, types, at=KIT):
        self.uc.mem_write(KIT_PTR, struct.pack(">I", at))
        for t, ty in enumerate(types):
            self.uc.mem_write(at + 52 + 1163 * t + 0xDE, bytes([ty & 0xFF]))

    def mirrors(self, types):
        for v, ty in enumerate(types):
            self.uc.mem_write(MIRROR + 153 * v + 3468, bytes([ty & 0xFF]))

    def frame(self) -> list[int]:
        """the 16 type words of one frame, as the loop calls the hook (voice 0 first); the other registers checked"""
        K, out = self.K, []
        for v in range(16):
            self.uc.mem_write(STACK, struct.pack(">I", RET))
            self.uc.reg_write(K.UC_M68K_REG_A7, STACK)
            self.uc.reg_write(K.UC_M68K_REG_A0, MIRROR + 153 * v)
            self.uc.reg_write(K.UC_M68K_REG_D2, 2 * v + 2)
            keep = {r: 0x1000 + r for r in (K.UC_M68K_REG_D3, K.UC_M68K_REG_D4, K.UC_M68K_REG_D5, K.UC_M68K_REG_D6,
                                            K.UC_M68K_REG_D7, K.UC_M68K_REG_A2, K.UC_M68K_REG_A3,
                                            K.UC_M68K_REG_A4, K.UC_M68K_REG_A5)}
            for r, val in keep.items():
                self.uc.reg_write(r, val)
            self.uc.emu_start(self.at, RET, count=1000)
            assert self.uc.reg_read(K.UC_M68K_REG_PC) == RET
            assert self.uc.reg_read(K.UC_M68K_REG_A7) == STACK + 4
            assert self.uc.reg_read(K.UC_M68K_REG_A0) == MIRROR + 153 * v
            assert self.uc.reg_read(K.UC_M68K_REG_D2) == 2 * v + 2
            assert all(self.uc.reg_read(r) == val for r, val in keep.items())
            out.append(self.uc.reg_read(K.UC_M68K_REG_D0) & 0xFFFF)
        return out


MIRRORS = [0] * 14 + [56, 56]           # the User's DN2, 2026-12-14: voices FM TONE x14, two of ours (56)


def stock(types):
    return [t & 0xFFFF if t < 0x80 else (t - 0x100) & 0xFFFF for t in types]


def test_an_all_midi_kit_sends_midi_on_every_voice_and_leaves_the_mirrors():
    h = Hook()
    h.kit([4] * 16)
    h.mirrors(MIRRORS)
    assert h.frame() == [4] * 16
    assert [h.uc.mem_read(MIRROR + 153 * v + 3468, 1)[0] for v in range(16)] == MIRRORS


@pytest.mark.parametrize("synth", [0, 7, 15])
def test_one_track_off_midi_gives_every_voice_its_own_type(synth):
    h = Hook()
    types = [4] * 16
    types[synth] = 0                    # MACHINE SEL: FM TONE on that track
    h.kit(types)
    h.mirrors(MIRRORS)
    assert h.frame() == stock(MIRRORS)


def test_a_mixed_kit_is_stocks_every_type_negative_and_ours_included():
    h = Hook()
    h.kit([0, 1, 2, 3, 4, 56, 4, 4, 4, 4, 4, 4, 4, 4, 4, 4])
    mirrors = [0, 1, 2, 3, 4, 5, 0xFF, 0x38, 0x3F, 13, 4, 4, 0, 0, 1, 1]
    h.mirrors(mirrors)
    assert h.frame() == stock(mirrors)


def test_no_kit_yet_is_stocks():
    h = Hook()
    h.kit([4] * 16)
    h.uc.mem_write(KIT_PTR, bytes(4))
    h.mirrors(MIRRORS)
    assert h.frame() == stock(MIRRORS)


def test_the_kit_is_read_at_the_first_voice_of_each_frame():
    h = Hook()
    h.kit([4] * 16)
    h.mirrors(MIRRORS)
    assert h.frame() == [4] * 16
    assert struct.unpack(">I", h.uc.mem_read(h.flag, 4))[0] == 1
    h.kit([4] * 15 + [1])               # the last track to WAVETONE: the next frame, every voice its own
    assert h.frame() == stock(MIRRORS)
    assert struct.unpack(">I", h.uc.mem_read(h.flag, 4))[0] == 0
    h.kit([4] * 16)                     # and back
    assert h.frame() == [4] * 16
