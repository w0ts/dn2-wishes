"""Multitone's firmware receiver protocol (7D 03), as the Manager's Firmwares tab and the flasher speak it: Multitone's
module (third_party/multitone/site/multitone-fw.js) checked by Multitone's own harness against its protocol document
(third_party/multitone/docs/protocol-7d03.md) and against a model of the receiver (guestrx.c, as that document
describes it). Nothing opens a MIDI port. The Wishes site lays the module out from the submodule.
"""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from test.web_site import ROOT, build_site

MT = ROOT / "third_party" / "multitone"
HARNESS = MT / "scripts" / "web_mt_check.mjs"
DOC = MT / "docs" / "protocol-7d03.md"


def _node(*args: str, timeout: int = 300) -> dict:
    if not shutil.which("node"):
        pytest.skip("no node")
    if not HARNESS.is_file():
        pytest.skip("third_party/multitone is empty (git submodule update --init --recursive third_party/multitone)")
    r = subprocess.run(["node", str(HARNESS), *args], capture_output=True, text=True, timeout=timeout, check=False)
    assert r.stdout, r.stderr
    rep = json.loads(r.stdout)
    bad = [f"{c['name']}: {c['detail']}" for c in rep["checks"] if not c["ok"]]
    assert r.returncode == 0 and not bad, "\n".join(bad) or r.stderr
    return rep


def test_the_module_against_the_protocol_document():
    assert DOC.is_file()
    names = {c["name"] for c in _node("doc")["checks"]}
    assert "doc: BEGIN2's arguments: 108 bytes at the document's offsets" in names and "doc: seven example frames" in names


def test_the_protocol_against_a_model_of_the_receiver():
    """8-in-7 as guestrx.c packs it (and back), and every path of a session (the document's receiver)"""
    names = {c["name"] for c in _node("synthetic")["checks"]}
    assert "pack7 is guestrx.c's (600 B)" in names and "read back wrong: refused, slot empty" in names


def test_the_site_carries_multitones_module(tmp_path):
    out = build_site(tmp_path / "site")
    assert (out / "mt" / "multitone-fw.js").read_bytes() == (MT / "site" / "multitone-fw.js").read_bytes()
    assert '<script src="mt/multitone-fw.js"></script>' in (out / "manager.html").read_text(encoding="utf-8")
