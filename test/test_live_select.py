"""LIVE SELECT (csrc/msel/msel.c, live.c, live.S; docs/design/ui/live-select.md): MACHINE SEL and the FUNC + G filter list
commit the type under a resting cursor, YES keeps it, NO puts the type and the whole sound back; its setting is a row
of SETTINGS > PERSONALIZE, kept in the mod's settings sector as a flag that turns it off (default on)."""

from __future__ import annotations

import json
import pathlib
import re

from dnfw.waverider import coldfire as CF

ROOT = pathlib.Path(__file__).resolve().parent.parent
CODE = json.loads((ROOT / "src/dnfw/mods/waverider_code.json").read_text())
LIVE_S = (ROOT / "csrc/msel/live.S").read_text()
LIVE_C = (ROOT / "csrc/msel/live.c").read_text()
MSEL_C = (ROOT / "csrc/msel/msel.c").read_text()
JUMP_C = (ROOT / "csrc/jump/jump.c").read_text()


def _edit(va: int) -> dict:
    found = [e for e in CODE["edits"] if e["va"] == va]
    assert len(found) == 1, hex(va)
    return found[0]


def _body(label: str) -> list[str]:
    m = re.search(rf"^{label}:\n(.*?)(?=^\s+\.globl|\Z)", LIVE_S, re.M | re.S)
    assert m, label
    return [" ".join(line.split("|")[0].split()) for line in m.group(1).splitlines() if line.split("|")[0].strip()]


def test_the_personalize_row_hook():
    e = _edit(CF.LIVE_MENU_SITE)
    assert e["stock"] == CF.LIVE_MENU_STOCK.hex()
    assert e["new"] == "4ef9" + f"{CODE['c_text_symbols']['live_menu_hook']:08x}"
    # stock's epilogue, replayed whole after the row (movem.l 24(%sp) ; lea 128(%sp) ; rts)
    assert _body("live_menu_hook")[-3:] == ["movem.l 24(%sp), %d2-%d6/%a2-%a6", "lea 128(%sp), %sp", "rts"]


def test_the_box_is_stocks_with_our_value():
    b = _body("live_box")
    assert b[:6] == ["lea -12(%sp), %sp", "movem.l %d2-%d4, (%sp)", "move.l 24(%sp), %d2", "move.l 32(%sp), %d4",
                     "move.l 28(%sp), %d3", "addi.l #11, %d3"]                # 0x400979be's first instructions
    assert b[-2:] == ["jsr live_on", "jmp 0x400979DE"]                       # where stock's getter returns


def test_default_on_and_the_sector_keeps_other_flags():
    assert "return !set_flag(SET_LIVE_OFF);" in LIVE_C                       # a flag that turns it OFF
    assert "#define SET_LIVE_OFF 4u" in LIVE_C                              # bit 2: bit 1 is REMOTE CONTROL's
    assert "#define SET_OWN (SET_JUMP | SET_REMOTE_OFF)" in JUMP_C
    # 41881342 (2026-11-25, one sector one owner): Wishes' flags live in WSET (read as `ours`), DIRECT JUMP's bit in
    # DN2S; the other settings' flags are kept as read and written back with REMOTE CONTROL's (this test still asserted
    # the single-sector code from before that move)
    assert "set_bits = ours & ~SET_OWN;" in JUMP_C                              # read: kept
    assert JUMP_C.count("set_bits = (ours & ~SET_OWN & ~set_changed) | (set_bits & set_changed);") == 2   # FACTORY RESET,
    assert ("sector[2] = (set_bits & SET_WISHES_W & ~SET_OWN) | (set_remote ? 0 : SET_REMOTE_OFF);"     # or a put first
            in JUMP_C)                                                         # WSET written back with remote's
    assert "sector[2] = dn2s_rest | (jmp_on ? SET_JUMP : 0);" in JUMP_C       # DN2S: jump's, upstream's rest kept
    live_off = 4
    wishes = int(re.search(r"#define SET_WISHES (0x[0-9A-Fa-f]+)u", JUMP_C).group(1), 16)
    wishes_w = int(re.search(r"#define SET_WISHES_W (0x[0-9A-Fa-f]+)u", JUMP_C).group(1), 16)
    assert wishes & live_off and wishes_w & live_off                           # moved from DN2S once, kept in WSET


def test_no_restores_the_whole_sound_after_the_types():
    m = re.search(r"static void ls_revert\(.*?\n}\n", MSEL_C, re.S)
    body = m.group(0)
    assert body.index("MACHINE_COMMIT(model, ls_track, ls_type, 1, 1)") < body.index("ls_copy(ls_at, ls_sound)")
    assert body.index("FILTER_COMMIT(model, ls_track, ls_filter, 1, 1)") < body.index("ls_copy(ls_at, ls_sound)")
    assert "#define SOUND_LEN   1163" in MSEL_C and "#define REST_MS     250" in MSEL_C and "#define TICK_HZ     120" in MSEL_C


def test_no_restores_the_sounds_wishes_record_too():
    """1.0.1: the record (the VOICES rec.c kept, every other field) saved with the sound and put back after the types"""
    save = re.search(r"static void ls_save\(.*?\n}\n", MSEL_C, re.S).group(0)
    body = re.search(r"static void ls_revert\(.*?\n}\n", MSEL_C, re.S).group(0)
    assert "wish_copy((u32)ls_sound, (u32)ls_at);" in save
    assert body.index("MACHINE_COMMIT(model, ls_track, ls_type, 1, 1)") < body.index("wish_copy((u32)ls_at, (u32)ls_sound);")
    assert body.index("wish_copy((u32)ls_at, (u32)ls_sound);") < body.index("vc_set_track_voices(")


def test_the_checks_find_the_state():
    lay = CODE["layout"]
    for name in ("ls_commits", "ls_reverts", "live_rows", "set_bits", "set_flag_put", "msel_draw"):
        assert name in lay


def test_the_gate_runs_both_steps():
    gate = (ROOT / "scripts/ship_gate.py").read_text()
    assert '("msel", "MACHINE SEL in two columns (ColdFire)")' in gate
    assert '("livesel", "LIVE SELECT (ColdFire)")' in gate
    assert '("ls_commits", "LIVE SELECT (ColdFire)")' in gate and '("msel_draw", "MACHINE SEL in two columns (ColdFire)")' in gate


def test_leaving_without_yes_reverts_only_a_committed_preview():
    # 2026-11-27 (the User): a list closed without YES goes back to its baseline, as NO, only after a LIVE SELECT commit
    m = re.search(r"static void ls_closed\(void\)\n{\n(.*?)\n}\n", MSEL_C, re.S)
    assert m and "if (ls_dirty && live_on())" in m.group(1) and "ls_revert(ls_model, 0);" in m.group(1)
    poll = re.search(r"void msel_poll\(void\)\n{\n(.*?)\n}\n", MSEL_C, re.S).group(1)
    assert "if (ls_v)\n            ls_closed();" in poll                        # the view gone: closed
    assert "ls_save(ls_track, ls_model);" in poll                                # a YES that stayed: the new baseline
    key = re.search(r"static void ls_key\(u32 code\)\n{\n(.*?)\n}\n", MSEL_C, re.S).group(1)
    assert key.index("ls_commit(v);") < key.index("ls_save(ls_track, ls_model);")   # YES: pending first, then kept
    assert "how == DISCARD || (how == OTHER && ls_dirty)" in MSEL_C              # FUNC + G: another key or knob
    assert "else if (how == OTHER)\n            is_back();" in MSEL_C             # INSERT SEL: another key
