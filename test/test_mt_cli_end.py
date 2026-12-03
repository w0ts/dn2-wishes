"""mt_cli's END recovery (29 Nov 2026: END twice unanswered in 120 s, the slot left without a header).
A fake link plays the DN2's receiver; INFO and the slot read are replaced so each case is exact."""
from __future__ import annotations

import importlib.util
import pathlib
import struct
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
spec = importlib.util.spec_from_file_location("mt_cli", ROOT / "scripts" / "mt_cli.py")
mt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mt)

SLOT_N, LEN, CRC = 2, 4_543_264, 0x39E77352


class FakeLink:
    """END answers follow `ends` in order: None = no answer (stock7_cli raises SystemExit), else (status, data)"""

    def __init__(self, ends):
        self.ends, self.sent = list(ends), []

    def request(self, cmd, args=b"", timeout=3.0, tries=1):
        self.sent.append(cmd)
        r = self.ends.pop(0)
        if r is None:
            raise SystemExit(f"the DN2 did not answer command {cmd}")
        return r


def ok_reply():
    return 0, struct.pack(">II", CRC, 0)


@pytest.fixture
def dn2(monkeypatch):
    state = {"info": None, "slot": {"slot": SLOT_N, "used": False}}
    monkeypatch.setattr(mt, "info", lambda lk: state["info"] if state["info"] is not None else
                        (_ for _ in ()).throw(SystemExit("no answer to INFO")))
    monkeypatch.setattr(mt, "slot", lambda lk, n: state["slot"])
    return state


def waiting():
    return {"receiving": 1, "rx_slot": SLOT_N, "next": LEN}


def test_answered_first_time(dn2):
    lk = FakeLink([ok_reply()])
    assert mt.end_request(lk, SLOT_N, LEN, CRC) == ok_reply()
    assert lk.sent == [mt.END]


def test_end_never_arrived_is_sent_again(dn2):
    dn2["info"] = waiting()
    lk = FakeLink([None, ok_reply()])
    assert mt.end_request(lk, SLOT_N, LEN, CRC) == ok_reply()
    assert lk.sent == [mt.END, mt.END]


def test_answer_lost_but_header_written_is_success(dn2):
    dn2["info"] = {"receiving": 0, "rx_slot": 0, "next": 0}
    dn2["slot"] = {"slot": SLOT_N, "used": True, "len": LEN, "crc": f"{CRC:08x}"}
    lk = FakeLink([None])
    s, d = mt.end_request(lk, SLOT_N, LEN, CRC)
    assert s == 0 and struct.unpack(">I", d[:4])[0] == CRC
    assert lk.sent == [mt.END]                       # never resent once the receiver closed


def test_answer_lost_and_no_header_fails(dn2):
    dn2["info"] = {"receiving": 0, "rx_slot": 0, "next": 0}
    with pytest.raises(SystemExit, match="holds no header"):
        mt.end_request(FakeLink([None]), SLOT_N, LEN, CRC)


def test_other_header_is_not_taken_for_this_one(dn2):
    dn2["info"] = {"receiving": 0, "rx_slot": 0, "next": 0}
    dn2["slot"] = {"slot": SLOT_N, "used": True, "len": LEN, "crc": "deadbeef"}
    with pytest.raises(SystemExit, match="holds no header"):
        mt.end_request(FakeLink([None]), SLOT_N, LEN, CRC)


def test_receiver_stuck_info_silent(dn2):
    with pytest.raises(SystemExit, match="receiver is stuck"):
        mt.end_request(FakeLink([None]), SLOT_N, LEN, CRC)


def test_receiver_open_elsewhere_is_not_resent(dn2):
    dn2["info"] = {"receiving": 1, "rx_slot": SLOT_N, "next": LEN - 512}
    lk = FakeLink([None])
    with pytest.raises(SystemExit, match="install again"):
        mt.end_request(lk, SLOT_N, LEN, CRC)
    assert lk.sent == [mt.END]


def test_gives_up_after_three_sends(dn2):
    dn2["info"] = waiting()
    lk = FakeLink([None, None, None])
    with pytest.raises(SystemExit, match="3 times"):
        mt.end_request(lk, SLOT_N, LEN, CRC)
    assert lk.sent == [mt.END] * 3
