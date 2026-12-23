"""KIT (92) and PRESET STORE (93) on the host's side: the wire (kitstore.py) against the firmware's numbers, read from
csrc/kitcmd/kitcmd.c, and the requests' and replies' bytes (the lengths kitcmd.c checks and writes)."""

from __future__ import annotations

import pathlib
import re

import pytest

from dn2tools import kitstore as K
from dn2tools import protocol as P

REPO = pathlib.Path(__file__).resolve().parents[3]
C = (REPO / "csrc/kitcmd/kitcmd.c").read_text()
LINK = (REPO / "csrc/sampler/link.c").read_text()


def define(name: str) -> int:
    m = re.search(rf"#define {name}\s+(0x[0-9A-Fa-f]+|\d+)u?", C)
    assert m, name
    return int(m.group(1), 0)


def test_numbers_are_the_firmwares():
    assert (define("CMD_KIT"), define("CMD_PRE")) == (K.KIT, K.PRESET_STORE) == (92, 93)
    assert (define("OP_STATE"), define("OP_LIST"), define("OP_SAVE"), define("OP_LOAD")) == (
        K.OP_STATE, K.OP_LIST, K.OP_SAVE, K.OP_LOAD)
    assert define("VER") == K.VERSION and define("VER2") == K.VERSION_2 and define("PAGE_MAX") == K.PAGE_MAX
    assert define("RESULTS") == K.RESULTS and define("RES_BYTES") == K.RESULT_BYTES
    assert define("F_OVER") == K.OVERWRITE and define("OWN") == K.OWN and define("NO_BASE") == K.NO_BASE
    assert (define("ST_ARGS"), define("ST_AGAIN"), define("ST_NOTNOW")) == (K.ST_ARGS, K.ST_AGAIN, K.ST_NOTNOW)
    m = re.search(r"enum \{ (O_DONE.*?) \};", C, re.S)
    names = [n.strip().split("=")[0].strip() for n in m.group(1).split(",")]
    assert len([n for n in names if n != "O_PENDING"]) == len(K.OUTCOMES) - 1
    assert "cmd == 92" in LINK and "cmd == 93" in LINK


def test_writes_are_not_in_the_test_channels_allow_list():
    assert K.KIT not in P.ALLOWED and K.PRESET_STORE not in P.ALLOWED


def test_kit_requests():
    assert K.args_state() == b"\x00"
    assert K.args_kit_list(K.WHERE_LIBRARY, 1000, 7) == bytes([1, 1, 0x03, 0xE8, 7])
    save = K.args_kit_save(K.WHERE_PROJECT, K.OWN, base=5, name="BASS KIT")
    assert len(save) == 22 and save[:6] == bytes([2, 0, 0xFF, 0xFF, 0, 5]) and save[6:14] == b"BASS KIT"
    assert K.args_kit_save(K.WHERE_LIBRARY, 1023, overwrite=True)[:5] == bytes([2, 1, 3, 0xFF, 1])
    assert K.args_kit_load(K.WHERE_PROJECT, 12, base=3) == bytes([3, 0, 0, 12, 3])
    assert K.library_index(7, 128) == 1023 and K.library_index(0, 1) == 0


def test_request_lengths_match_the_firmwares_checks():
    """the firmware sees seq (2) + cmd (1) + these bytes; kitcmd.c checks n >= 25 / 8 / 25 / 8"""
    assert 3 + len(K.args_kit_save(K.WHERE_PROJECT, 0)) == 25
    assert 3 + len(K.args_kit_load(K.WHERE_PROJECT, 0)) == 8
    assert 3 + len(K.args_preset_save(0, 1)) == 25
    assert 3 + len(K.args_kit_list(0, 0)) == 8 and 3 + len(K.args_preset_list(0, 1)) == 8
    assert C.count("n < 25u") == 2 and C.count("n < 8u") == 2


@pytest.mark.parametrize("call", [
    lambda: K.args_kit_save(K.WHERE_PROJECT, 128),
    lambda: K.args_kit_save(K.WHERE_LIBRARY, 1024),
    lambda: K.args_kit_save(2, 0),
    lambda: K.args_kit_save(K.WHERE_PROJECT, 0, base=128),
    lambda: K.args_kit_save(K.WHERE_PROJECT, 0, name="X" * 17),
    lambda: K.args_kit_save(K.WHERE_PROJECT, 0, name="caf\u00e9"),
    lambda: K.args_kit_list(K.WHERE_PROJECT, 0, 100),
    lambda: K.args_kit_list(K.WHERE_PROJECT, 129),
    lambda: K.args_preset_save(8, 1),
    lambda: K.args_preset_save(0, 0),
    lambda: K.args_preset_save(0, 257),
    lambda: K.args_preset_save(0, 1, track=16),
    lambda: K.args_preset_list(0, 0),
    lambda: K.library_index(0, 129),
])
def test_out_of_range_is_refused_on_the_host(call):
    with pytest.raises(ValueError):
        call()


def test_preset_request():
    r = K.args_preset_save(2, 256, track=K.ACTIVE_TRACK, overwrite=True, name="PAD")
    assert r[:6] == bytes([2, 0xFF, 2, 1, 0, 1]) and r[6:9] == b"PAD" and len(r) == 22


def state_reply(results: list[tuple]) -> bytes:
    body = bytes([K.VERSION, K.OP_STATE, 3, 0x05, 17]) + b"MY KIT".ljust(16, b"\0")
    for r in results:
        body += bytes(r)
    return body + bytes(K.RESULT_BYTES * (K.RESULTS - len(results)))


def test_state():
    s = K.parse_state(state_reply([(9, 92, 2, 1, 0x03, 0xFF, 0, 0), (8, 92, 2, 0, 0, 4, 3, 0)]))
    assert (s.slot, s.index, s.name) == (3, 17, "MY KIT")
    assert s.has("saved") and s.has("view_open") and not s.has("job_pending")
    r = s.result(9)
    assert (r.target, r.outcome, r.text) == (1023, 0, "done")
    assert s.result(8).text.startswith("the slot is in use") and s.result(7) is None and s.result(0) is None
    with pytest.raises(ValueError):
        K.parse_state(state_reply([])[:-1])
    with pytest.raises(ValueError):
        K.parse_state(bytes([2]) + state_reply([])[1:])


def test_lists():
    kit = bytes([K.VERSION, K.OP_LIST, 1, 0, 5, 2])
    kit += bytes([0, 5, 0x05]) + b"A".ljust(16, b"\0") + bytes([0, 6, 0]) + bytes(16)
    where, first, entries = K.parse_list(kit, K.KIT)
    assert (where, first) == (1, 5) and entries[0].name == "A" and entries[0].has("write_protected")
    assert not entries[1].has("used") and entries[1].machine is None
    pre = bytes([K.VERSION, K.OP_LIST, 7, 1, 0, 1]) + bytes([1, 0, 1, 33]) + b"LEAD".ljust(16, b"\0")
    bank, first, entries = K.parse_list(pre, K.PRESET_STORE)
    assert (bank, first, entries[0].index, entries[0].machine, entries[0].name) == (7, 256, 256, 33, "LEAD")
    assert 4 + 6 + K.PAGE_MAX * 20 <= define("LINK_RP")      # the longest reply fits link.c's reply buffer
    with pytest.raises(ValueError):
        K.parse_list(kit[:-1], K.KIT)


def test_ticket():
    assert K.parse_ticket(bytes([1, 2, 77]), K.OP_SAVE) == 77
    for bad in (bytes([1, 2, 0]), bytes([1, 3, 5]), bytes([1, 2])):
        with pytest.raises(ValueError):
            K.parse_ticket(bad, K.OP_SAVE)


def link_define(name: str) -> int:
    m = re.search(rf"#define {name}\s+(\d+)u?", LINK)
    assert m, name
    return int(m.group(1))


def sysex_bytes(reply: int) -> int:
    """link.c: header (6) + pack7 (8 bytes for each 7) + F7"""
    return 6 + reply + (reply + 6) // 7 + 1


def ring(reply: int) -> int:
    """the IN ring's bytes a reply takes (usbbox.c ubx_send_ok's need)"""
    return (sysex_bytes(reply) + 2) // 3 * 4


def test_page_size_is_the_largest_that_leaves_the_ring_headroom():
    """stock's USB IN ring holds 4,091 B of 4-byte events for 3 SysEx bytes; live control leaves 1,024 B of it to stock's
    senders (live.c USB_HEADROOM), and so does the longest reply: 99 presets fit, 100 would not"""
    room = 4091 - 1024
    longest = 4 + 6 + 20 * K.PAGE_MAX
    assert ring(longest) <= room < ring(longest + 20)
    assert link_define("RP_MAX") == define("LINK_RP") >= longest
    assert "USB_HEADROOM 1024" in (REPO / "csrc/livectl/live.c").read_text()


def test_state_v2_request_and_reply():
    assert K.args_state(1) == b"\x00" and K.args_state(2) == b"\x00\x02"
    with pytest.raises(ValueError):
        K.args_state(3)
    v1 = state_reply([(9, 92, 2, 1, 0x03, 0xFF, 0, 0)])
    v2 = bytes([K.VERSION_2]) + v1[1:] + (0x11223344).to_bytes(4, "big") + (5).to_bytes(4, "big") + bytes(4) + bytes([99])
    assert len(v2) == K.STATE_V2_BYTES == 66
    s = K.parse_state(v2)
    assert (s.version, s.page_max, s.name, s.result(9).target) == (2, 99, "MY KIT", 1023)
    assert s.serials == K.Serials(0x11223344, 5, 0)
    old = K.parse_state(v1)                                      # a wire 1 firmware ignores the extra byte
    assert (old.version, old.serials, old.page_max) == (1, None, K.PAGE_MAX_V1)
    for bad in (v2[:-1], v2[:-1] + bytes([0]), v2[:-1] + bytes([100]), bytes([1]) + v2[1:]):
        with pytest.raises(ValueError):
            K.parse_state(bad)


def test_state_v2_lengths_are_the_firmwares():
    """kitcmd.c: a v2 STATE appends serials() 13 bytes (3 x u32 + the page max) to the 53"""
    assert "r += 13u;" in C and "o[12] = (u8)PAGE_MAX;" in C
    assert K.STATE_V2_BYTES - K.STATE_BYTES == 13


def test_big_pages():
    assert K.args_preset_list(0, 1, 99) == bytes([1, 0, 0, 1, 99])
    assert K.args_kit_list(K.WHERE_LIBRARY, 0) == bytes([1, 1, 0, 0, 7])        # the default stays a wire 1 page
    with pytest.raises(ValueError):
        K.args_preset_list(0, 1, 100)
    assert K.page_spans(1, 256) == ((1, 99), (100, 99), (199, 58))
    assert K.page_spans(0, 128) == ((0, 99), (99, 29))
    assert K.page_spans(1, 256, 7)[-1] == (253, 4) and len(K.page_spans(1, 256, 7)) == 37
    body = b"".join(bytes([0, j + 1, 1, 7]) + b"P%03d" % (j + 1) + bytes(12) for j in range(99))
    bank, first, ents = K.parse_list(bytes([K.VERSION, K.OP_LIST, 2, 0, 1, 99]) + body, K.PRESET_STORE)
    assert (bank, first, len(ents), ents[98].index, ents[98].name, ents[0].machine) == (2, 1, 99, 99, "P099", 7)
    with pytest.raises(ValueError):
        K.parse_list(bytes([K.VERSION, K.OP_LIST, 2, 0, 1, 100]) + body + body[:20], K.PRESET_STORE)
