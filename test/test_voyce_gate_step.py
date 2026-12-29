"""The Voyce genie's gate step, its vendored reference and its move-form rule (2.1.x stage 2, 2026-12-27)."""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))


def test_the_gate_step() -> None:
    gate = (ROOT / "scripts/ship_gate.py").read_text()
    assert '("voyce", "the Voyce genie: its unit, its move forms on stock\'s words' in gate
    assert '"scripts/voyce_genie_check.py", "gate", "--digikit"' in gate
    times = json.loads((ROOT / "scripts/gate_times.json").read_text())
    assert "voyce" in times["steps"]


def test_the_vendored_reference_is_voyce_s() -> None:
    """every file third_party/voyce/NOTICE.md lists is there; the binary ones (no line ends to normalise) byte for byte"""
    base = ROOT / "third_party/voyce"
    rows = re.findall(r"^\| `([^`]+)` \| ([\d,]+) \| `([0-9a-f]{64})` \|$", (base / "NOTICE.md").read_text(), re.M)
    assert len(rows) == 22
    for name, size, sha in rows:
        path = base / name
        assert path.is_file(), name
        if path.suffix in (".vsb", ".pkl"):
            data = path.read_bytes()
            assert len(data) == int(size.replace(",", "")) and hashlib.sha256(data).hexdigest() == sha, name


def test_the_reference_reads_the_tree() -> None:
    from dnfw.voyce import ref
    assert ref.src() == ROOT / "third_party" / "voyce" or "DNFW_VOYCE_SRC" in os.environ
    assert (ref.src() / "engine/voyce/vy_ref.py").is_file()


def test_move_forms_accepted() -> None:
    import mf_moves
    assert mf_moves.accepts("F1 = DM(I5, M6)") and mf_moves.accepts("F2 = DM(I4, M6)")
    for part in ("F1 = DM(I5, M4)", "F1 = DM(I6, M6)", "DM(I5, M6) = F1", "F1 = DM(I5, 2)", "I1 = DM(I5, M6)"):
        assert not mf_moves.accepts(part), part
    parts = [re.search(r"[RF]\d+ = DM\([^)]*\)$", line.rstrip(";")).group(0) for line in mf_moves.OURS]
    assert all(mf_moves.accepts(p) for p in parts), parts
