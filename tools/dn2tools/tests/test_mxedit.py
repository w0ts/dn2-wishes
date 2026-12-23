"""MATRIX EDIT (command 88) on the host's side: the wire (mxedit.py) against the firmware's numbers (read from
csrc/matrix/mxedit.c and routes.h), and the simulator's model (sim_matrix.py) against the firmware's rules, so a host
written against the simulator behaves the same on the unit. test/test_mxedit_c.py runs the firmware's C itself."""

from __future__ import annotations

import pathlib
import re

import pytest

from dn2tools import mxedit as M
from dn2tools import protocol as P
from dn2tools import unit as U
from dn2tools.sim_channel import ChannelSim

REPO = pathlib.Path(__file__).resolve().parents[3]
C = (REPO / "csrc/matrix/mxedit.c").read_text()
H = (REPO / "csrc/matrix/routes.h").read_text()


def define(text: str, name: str) -> int:
    m = re.search(rf"#define {name}\s+(0x[0-9A-Fa-f]+|\d+)u?", text)
    assert m, name
    return int(m.group(1), 0)


class Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


def test_numbers_are_the_firmwares():
    assert (define(C, "OP_LIST"), define(C, "OP_ADD"), define(C, "OP_DEPTH"), define(C, "OP_MUTE"), define(C, "OP_REMOVE"),
            define(C, "OP_NOTICES")) == (M.MX_LIST, M.MX_ADD, M.MX_DEPTH, M.MX_MUTE, M.MX_REMOVE, M.MX_NOTICES)
    assert define(C, "VER") == M.MX_VERSION and define(C, "LEASE_MAX") == M.MX_LEASE_MAX
    assert define(C, "LIST_HEAD") == M.MX_HEAD
    assert (define(C, "ST_ARGS"), define(C, "ST_AGAIN"), define(C, "ST_NOTNOW")) == (P.ARGS, P.BUSY, P.RANGE)
    assert define(H, "MXR_NONE") == M.MX_NONE and define(H, "MXR_DEP_TOP") == M.MX_TOP
    reasons = ("DONE", "MIDI", "DEST", "CTRL", "SELF", "FULL", "EXISTS", "NOROUTE", "NOMUTE", "WANT", "LOCKED", "ROOM",
               "POPUP", "STALE", "DROPPED", "NOTNOW")
    assert [define(H, f"MXE_{r}") for r in reasons] == list(range(16)) == sorted(M.MX_REASONS)
    for name, bit in M.MX_FLAGS.items():
        cname = {"lfo4": "F_LFO4", "not_editable": "F_NOEDIT", "not_read": "F_WANT", "locked": "F_LOCKED",
                 "popup": "F_POPUP", "converted": "F_CONV", "notices": "F_NOTICES"}[name]
        assert define(C, cname) == bit, name
    assert "} else if (cmd == 88) {" in (REPO / "csrc/sampler/link.c").read_text()


def test_golden_requests():
    assert M.args_mx_list() == bytes([0, 255]) and M.args_mx_list(3) == bytes([0, 3])
    assert M.args_mx_add(2, 0, 40, 0x6000, 7) == bytes.fromhex("01" "02" "00" "28" "6000" "07")
    assert M.args_mx_depth(2, 4, 0xE1, 0x4000) == bytes.fromhex("02" "02" "04" "e1" "4000" "ff")
    assert M.args_mx_mute(15, 3, 30, True, 254) == bytes.fromhex("03" "0f" "03" "1e" "01" "fe")
    assert M.args_mx_remove(0, 1, 0xDC) == bytes.fromhex("04" "00" "01" "dc" "ff")
    assert M.args_mx_notices(600) == bytes.fromhex("05" "0258")
    assert P.encode(9, M.MXEDIT, M.args_mx_list(1)) == P.HEADER + P.pack7(bytes([0, 9, 88, 0, 1])) + b"\xF7"


@pytest.mark.parametrize("call", [lambda: M.args_mx_add(16, 0, 40, 0x5000), lambda: M.args_mx_add(0, 5, 40, 0x5000),
                                  lambda: M.args_mx_add(0, 0, 0, 0x5000), lambda: M.args_mx_add(0, 0, 40, M.MX_NONE),
                                  lambda: M.args_mx_depth(0, 0, 40, 0x7FFF), lambda: M.args_mx_remove(0, 0, 40, 300),
                                  lambda: M.args_mx_notices(3601)])
def test_out_of_range_is_refused_before_it_is_sent(call):
    with pytest.raises(ValueError):
        call()


def test_parse_round_trip():
    routes = (M.MxRoute(0, 40, 0x6000, first=True), M.MxRoute(0, 41, 0x5000, muted=True), M.MxRoute(4, 0xE1, 0x3000, silent=True))
    m = M.MxList(3, 17, 0x41, 2, 2, 1, 0, 1, ((5, 0), (4, 13)) + ((0, 0),) * 6, routes)
    d = M.mx_list_bytes(m)
    assert len(d) == 27 + 12 and M.parse_mx_list(d) == m
    assert m.has("lfo4") and m.has("notices") and not m.has("popup") and m.reason(4) == 13 and m.reason(9) is None
    assert M.parse_mx_ticket(bytes([1, 1, 5, 2, 3])) == M.MxTicket(1, 5, 2, 3)
    assert M.parse_mx_notices(bytes([1, 5, 0, 30, 1])) == (30, True)
    assert M.parse_mx_notice(bytes([1, 0, 0x11]) + bytes(range(16))) == (0x11, tuple(range(16)))
    with pytest.raises(ValueError):
        M.parse_mx_list(bytes([2]) + d[1:])


def test_the_tools_may_send_it():
    assert M.MXEDIT in P.ALLOWED and P.off_ok(M.MXEDIT, 0)
    assert U.request(1, M.MXEDIT, M.args_mx_list())


# --- the simulator's model -------------------------------------------------------------------------------------------

def sim():
    clk = Clock()
    return ChannelSim(clock=clk), clk


def call(ch, args):
    return ch.handle(M.MXEDIT, args)


def listed(ch, t):
    st, d = call(ch, M.args_mx_list(t))
    if st == P.BUSY:
        st, d = call(ch, M.args_mx_list(t))
    assert st == P.OK
    return M.parse_mx_list(d)


def test_sim_first_route_then_the_record():
    ch, _ = sim()
    assert call(ch, M.args_mx_list(2))[0] == P.BUSY                    # the first LIST: ask again
    st, d = call(ch, M.args_mx_add(2, 0, 40, 0x6000))
    tk = M.parse_mx_ticket(d)
    assert st == P.OK and tk.ticket and tk.queued == 1 and tk.track == 2
    st, d = call(ch, M.args_mx_add(2, 0, 41, 0x5000))
    L = listed(ch, 2)
    assert L.routes == (M.MxRoute(0, 40, 0x6000, first=True), M.MxRoute(0, 41, 0x5000)) and L.pool == 2 and L.lfo == 1
    assert L.reason(tk.ticket) == 0
    call(ch, M.args_mx_remove(2, 0, 40))
    L = listed(ch, 2)
    assert L.routes == (M.MxRoute(0, 41, 0x5000, first=True),)        # the next route promoted


def test_sim_rules():
    ch, _ = sim()
    for k in range(9):
        call(ch, M.args_mx_add(0, 0, 30 + k, 0x5000))
    tks = []
    for args in (M.args_mx_add(0, 0, 50, 0x5000), M.args_mx_add(0, 0, 10, 0x5000), M.args_mx_add(0, 4, 0xE1, 0x5000),
                 M.args_mx_add(0, 0, 0xCE, 0x5000), M.args_mx_add(0, 0, 30, 0x5000), M.args_mx_remove(0, 1, 30)):
        tks.append(M.parse_mx_ticket(call(ch, args)[1]).ticket)
    L = listed(ch, 0)
    assert [L.reason(t) for t in tks] == [5, 3, 4, 2, 6, 7]
    assert L.lfo == 8 and L.pool == 9


def test_sim_stale_popup_and_args():
    ch, _ = sim()
    g = listed(ch, 1).gen
    call(ch, M.args_mx_add(1, 3, 30, 0x5000, g))
    tk = M.parse_mx_ticket(call(ch, M.args_mx_add(1, 3, 31, 0x5000, g))[1]).ticket
    L = listed(ch, 1)
    assert L.reason(tk) == 13
    ch.mx.popup = 1
    tk = M.parse_mx_ticket(call(ch, M.args_mx_add(1, 3, 32, 0x5000))[1]).ticket
    L = listed(ch, 1)
    assert L.reason(tk) == 12 and L.has("popup")
    ch.mx.popup = 0xFF
    assert call(ch, bytes([1, 0, 5, 40, 0x50, 0, 0xFF]))[0] == P.ARGS
    assert call(ch, bytes([9]))[0] == P.ARGS


def test_sim_notices():
    ch, clk = sim()
    st, d = call(ch, M.args_mx_notices(30))
    assert st == P.OK and M.parse_mx_notices(d) == (30, True)
    call(ch, M.args_mx_list(0))
    assert len(ch.mx.notices) == 1 and M.parse_mx_notice(ch.mx.notices[0])[0] == 0xFFFF
    call(ch, M.args_mx_add(4, 3, 30, 0x5000))
    call(ch, M.args_mx_list(0))
    mask, gens = M.parse_mx_notice(ch.mx.notices[-1])
    assert mask == 1 << 4 and gens[4] == 1
    clk.t = 31.0
    call(ch, M.args_mx_add(5, 3, 30, 0x5000))
    call(ch, M.args_mx_list(0))
    assert len(ch.mx.notices) == 2                                       # the lease ran out


def test_sim_answers_with_remote_control_off_and_not_without_88():
    ch, _ = sim()
    ch.remote = False
    assert call(ch, M.args_mx_list(0))[0] == P.BUSY
    ch2 = ChannelSim(clock=Clock(), faults=frozenset({"no_mx"}))
    assert call(ch2, M.args_mx_list(0))[0] == P.ARGS
