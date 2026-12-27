"""scripts/lamp_cli.py install without a DN2 (2026-12-26): an ABI lamp (format 2, base key 0, the lamp ABI at +40; every
lamp from 2.0 on) is sent when it needs the running Wishes' lamp ABI, as a keyed lamp (format 1) is when it names the
running base; every file is checked before the first is sent, and --restart never restarts after a refusal. A fake link
answers LAMPS STATUS op 0 and BEGIN / WRITE / END, as lib.c does."""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import struct
import zlib

import pytest

from dnfw.waverider import lamp as L

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("lamp_cli", ROOT / "scripts" / "lamp_cli.py")
LC = importlib.util.module_from_spec(spec)
spec.loader.exec_module(LC)

BASE_KEY, BASE_ABI = 0x43A7EFF1, 1 << 16 | 1


def lamp_file(fmt: int, key: int, need: int, body: bytes = b"\x11" * 40, lid: bytes = b"TESTLAMP") -> bytes:
    """a lamp's header as lamp.pack writes it (the fields lamp_cli and lamps.c read first), over BODY"""
    total = L.HDR + len(body)
    head = bytearray(struct.pack("<IHH", L.MAGIC, fmt, L.HDR) + lid + struct.pack("<HBB", 1, 1, 0))
    head += b"TEST".ljust(12, b"\0")
    head += bytes(36 - len(head)) + struct.pack("<IIII", key, need, total, zlib.crc32(body))
    head += struct.pack("<I", zlib.crc32(head[:52])) + bytes(L.HDR - 56)
    return bytes(head) + body


class FakeLink:
    """lib.c's side of the sample link: STATUS op 0 (base key, lamp ABI when ABI is not None), BEGIN / WRITE / END"""

    def __init__(self, abi: int | None = BASE_ABI) -> None:
        self.abi, self.calls, self.closed = abi, [], False

    def call(self, cmd: int, payload=(), timeout: float = 3.0, tries: int = 3) -> list[int]:
        self.calls.append(cmd)
        if cmd == LC.STATUS:
            p = [*LC.le32(BASE_KEY), *LC.le32(0), 0, 0, *LC.le32(0)]
            return p + ([2, 0, *LC.le32(self.abi)] if self.abi is not None else [1])
        if cmd == LC.BEGIN:
            return LC.le32(900)
        return []

    def close(self) -> None:
        self.closed = True

    def sent(self) -> int:
        return self.calls.count(LC.BEGIN)


def install(tmp_path, files: dict[str, bytes], link: FakeLink, restart: bool = True, any_base: bool = False):
    paths = []
    for name, data in files.items():
        (tmp_path / name).write_bytes(data)
        paths.append(str(tmp_path / name))
    restarts = []
    args = argparse.Namespace(files=paths, any_base=any_base, restart=restart)
    rc = LC.cmd_install(link, args, restart=lambda: restarts.append(1) or 0)
    return rc, len(restarts)


def test_the_cli_reads_headers_as_the_lamp_module_does():
    assert ((LC.FORMAT_KEYED, LC.FORMAT_ABI, LC.MAGIC, LC.HDR, LC.FILE_MAX)
            == (L.FORMAT, L.FORMAT_ABI, L.MAGIC, L.HDR, L.FILE_MAX))
    assert LC.STATE == [L.STATE_TEXT[i] for i in range(len(L.STATE_TEXT))]
    h = LC.read_lamp(lamp_file(L.FORMAT_ABI, 0, BASE_ABI))
    assert h["abi"] == BASE_ABI and h["id"] == "TESTLAMP" and h["version"] == "1.1.0"
    assert LC.read_lamp(lamp_file(L.FORMAT, BASE_KEY, 0))["abi"] is None
    with pytest.raises(ValueError, match="not a lamp file"):
        LC.read_lamp(lamp_file(3, 0, BASE_ABI))


def test_an_abi_lamp_of_the_running_abi_is_sent_then_the_restart(tmp_path):
    link = FakeLink()
    rc, restarts = install(tmp_path, {"a.lamp": lamp_file(L.FORMAT_ABI, 0, BASE_ABI),
                                      "k.lamp": lamp_file(L.FORMAT, BASE_KEY, 0)}, link)
    assert (rc, restarts, link.sent(), link.closed) == (0, 1, 2, True)
    assert link.calls.count(LC.END) == 2


@pytest.mark.parametrize("why, data, abi", [
    ("another lamp ABI", lamp_file(L.FORMAT_ABI, 0, 1 << 16 | 0), BASE_ABI),
    ("a Wishes without a lamp ABI", lamp_file(L.FORMAT_ABI, 0, BASE_ABI), None),
    ("a keyed lamp of another base", lamp_file(L.FORMAT, 0x12345678, 0), BASE_ABI),
    ("a CRC that fails", lamp_file(L.FORMAT_ABI, 0, BASE_ABI)[:-1] + b"\x00", BASE_ABI),
])
def test_one_refused_lamp_sends_nothing_and_never_restarts(tmp_path, capsys, why, data, abi):
    link = FakeLink(abi)
    rc, restarts = install(tmp_path, {"good.lamp": lamp_file(L.FORMAT_ABI, 0, BASE_ABI) if abi else
                                      lamp_file(L.FORMAT, BASE_KEY, 0), "bad.lamp": data}, link)
    assert (rc, restarts, link.sent(), link.closed) == (1, 0, 0, False), why
    assert "bad.lamp: not sent" in capsys.readouterr().out


def test_any_base_sends_a_lamp_of_another_abi_and_without_restart_none_is_made(tmp_path):
    link = FakeLink()
    rc, restarts = install(tmp_path, {"o.lamp": lamp_file(L.FORMAT_ABI, 0, 2 << 16)}, link, restart=False, any_base=True)
    assert (rc, restarts, link.sent()) == (0, 0, 1)


def test_a_failed_send_never_restarts(tmp_path):
    class Refusing(FakeLink):
        def call(self, cmd, payload=(), timeout=3.0, tries=3):
            if cmd == LC.END:
                raise RuntimeError("command 20: refused")
            return super().call(cmd, payload, timeout, tries)
    with pytest.raises(RuntimeError):
        install(tmp_path, {"a.lamp": lamp_file(L.FORMAT_ABI, 0, BASE_ABI)}, Refusing())
