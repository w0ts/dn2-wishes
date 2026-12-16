"""USB CONFIG (csrc/devtest/usbcfg.c, usbcfg.S): REMOTE CONTROL (2026-11-12) and USB CUE (2026-12-05). The jmp in
UsbConfigMenuView::rebuild to dt_usb_rebuild replays exactly the stock instructions it replaced and goes on after them;
the three stock rows' box draws are ours (the active row ticked); hook S at stock's setting setter; REMOTE CONTROL is
bit 1 of the mod's settings sector (jump.c), a FACTORY RESET turns it OFF; USB CUE is stock's setting 2 plus WSET bit 12."""

from __future__ import annotations

import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
CODE = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
USB_S = (ROOT / "csrc/devtest/usbcfg.S").read_text()
USB_C = (ROOT / "csrc/devtest/usbcfg.c").read_text()
JUMP_C = (ROOT / "csrc/jump/jump.c").read_text()
USBFS_C = (ROOT / "csrc/usbfs/usbfs.c").read_text()
USBFS_S = (ROOT / "csrc/usbfs/usbfs.S").read_text()

SITE = 0x40105220                       # rebuild, after its three choices: the cursor put back
REBUILD = (0x40104F42, 0x40105248)      # UsbConfigMenuView::rebuild
DRAWS = {0x40104FF4: (0x40104C88, "dt_usb_draw_ob"), 0x401050E6: (0x40104CE2, "dt_usb_draw_midi"),
         0x401051B4: (0x40104D3A, "dt_usb_draw_am")}   # the three rows' box draws (move.l #draw,%d0)


def test_rebuild_jumps_to_the_fourth_item():
    found = [e for e in CODE["edits"] if e["va"] == SITE]
    assert len(found) == 1
    assert found[0]["stock"] == "205242a72f06"                  # movea.l (%a2),%a0 ; clr.l -(%sp) ; move.l %d6,-(%sp)
    assert found[0]["new"] == "4ef9" + f"{CODE['c_text_symbols']['dt_usb_rebuild']:08x}"


def test_the_replay_is_the_stock_instructions_and_goes_on_after_the_jmp():
    m = re.search(r"^dt_usb_rebuild:\n((?:\s+.+\n)+?)\s+jmp\s+(0x[0-9A-F]+)", USB_S, re.M)
    assert m
    body = [" ".join(line.split("|")[0].split()) for line in m.group(1).splitlines() if line.strip()]
    assert body[:3] == ["move.l %a2, -(%sp)", "jsr dt_usb_item", "addq.l #4, %sp"]
    assert body[3:] == ["movea.l (%a2), %a0", "clr.l -(%sp)", "move.l %d6, -(%sp)"]
    assert int(m.group(2), 16) == SITE + 6


def test_no_other_edit_touches_rebuild():
    """besides the jmp, only the three rows' box draws (2026-12-05, USB CUE): each a move.l #draw,%d0 whose stock
    immediate is that row's own draw, now ours"""
    syms = CODE["c_text_symbols"]
    for e in CODE["edits"]:
        if e["va"] == SITE:
            continue
        if e["va"] in DRAWS:
            stock_draw, sym = DRAWS[e["va"]]
            assert e["stock"] == f"203c{stock_draw:08x}" and e["new"] == f"203c{syms[sym]:08x}", hex(e["va"])
            continue
        lo, hi = e["va"], e["va"] + len(e["new"]) // 2
        assert hi <= REBUILD[0] or lo >= REBUILD[1], hex(e["va"])
    assert all(any(e["va"] == va for e in CODE["edits"]) for va in DRAWS)


def test_usb_cue_is_stocks_audio_midi_plus_a_bit_of_ours():
    """USB CUE (2026-12-05): stock's setting byte stays 2 (USB AUDIO/MIDI: what stock 1.12 and older builds read), WSET
    bit 12 says USB CUE and is honoured only with that 2; written by our settings sector alone"""
    assert "#define SET_USBCUE 0x1000u" in USBFS_C
    assert "return set_flag(SET_USBCUE) && (SETTING_GET() & 0xFFu) == 2u;" in USBFS_C
    assert "#define SET_WISHES_W 0x1FFEu" in JUMP_C
    assert re.search(r"void usbcue_choose\(void\)\s*\{[^{}]*?SETTING_PUT\(2u\);\s*set_flag_put\(SET_USBCUE, 1\);", USBFS_C)


def test_hook_s_sits_at_the_setters_entry_and_replays_it():
    """stock's setter 0x400bb7ba (link.w %fp,#-4 ; move.l 8(%fp),%d0): a row chosen by hand forgets the automatic switch
    and USB CUE's bit, then the setter goes on at 0x400bb7c2"""
    found = [e for e in CODE["edits"] if e["va"] == 0x400BB7BA]
    assert len(found) == 1 and found[0]["stock"] == "4e56fffc202e0008"
    assert found[0]["new"].startswith("4ef9" + f"{CODE['c_text_symbols']['usbfs_hand_hook']:08x}")
    m = re.search(r"^usbfs_hand_hook:\n((?:.*\n)+?)\s+jmp\s+0x400BB7C2", USBFS_S, re.M)
    assert m
    body = " ".join(" ".join(line.split("|")[0].split()) for line in m.group(1).splitlines() if line.strip())
    assert body.endswith("link.w %fp, #-4 move.l 8(%fp), %d0")


def test_the_item_uses_stocks_own_pieces():
    """the constructor, the managers and the box are the ones rebuild's choices use (checked against the image by
    coldfire.py's _need at build time)"""
    for want in ("0x401173B8u", "0x40104856u", "0x401048A8u", "0x40115ADCu", "0x44645D84u", "0x40120544u",
                 "0x40188366u", "ITEM_BYTES 0x54u", "BOX_STRIDE 28", "0x40104F42u"):
        assert want in USB_C, want
    assert 'asciz  "REMOTE CONTROL"' in USB_S
    assert "jsr     0x401CEAB8" in USB_S                       # std::string(s, alloc), as stock's label lambdas


def test_the_setting_lives_in_the_settings_sector_and_a_factory_reset_turns_it_off():
    assert "#define SET_REMOTE_OFF 2u" in JUMP_C                # DN2S flags bit 1 set = OFF: no sector reads ON
    assert "u8 set_remote __attribute__((section(\".data\"))) = 1;" in JUMP_C
    assert "#define BOOT_FLAGS (*(volatile u32 *)0x40287A60u)" in JUMP_C
    assert "#define BOOT_FACTORY_RESET 2u" in JUMP_C
    # written with DIRECT JUMP's bit and the other settings' (LIVE SELECT's bit 2, csrc/msel/live.c) beside it
    assert ("sector[2] = (set_bits & SET_WISHES_W & ~SET_OWN) | (set_remote ? 0 : SET_REMOTE_OFF);"
            in JUMP_C)
    layout = CODE["layout"]
    for name in ("set_remote", "set_reset_seen", "dt_usb_items", "dt_usb_changes"):
        assert name in layout, name


def test_operator_new_is_read_from_d0():
    """stock answers in d0, GCC reads a returned pointer from a0: a pointer-typed declaration hands every functor
    a0's leftover (measured in the emulator, 2026-11-12: free() then spun on it and the UI stopped at boot)"""
    assert "#define OP_NEW ((u32 (*)(u32))0x40120544u)" in USB_C
    assert not re.search(r"\(\(void \*\(\*\)\(", USB_C)        # no stock call declared as returning a pointer
