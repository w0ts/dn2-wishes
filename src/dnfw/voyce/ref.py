"""Voyce's Python reference (the model): github.com/shhimhuntingrabbits/digivoice-voyce at f5f3f61, the files it reads
vendored in third_party/voyce (third_party/voyce/NOTICE.md), so the gate's model runs from the tree.

Only its Python reference runs (vy_ref.py on vc_ref.py, with what they import), and its bank pickle is unpickled with
only the two numpy globals it names (numpy._core.numeric._frombuffer, numpy.dtype: read with pickletools).
DNFW_VOYCE_SRC names another copy (a clone of Voyce at that commit); default third_party/voyce.

Voyce: code AGPL-3.0-or-later; voice recordings from VocalSet by Julia Wilkins, Prem Seetharaman, Alison Wahl and Bryan
Pardo (ISMIR 2018, doi:10.5281/zenodo.1442513), CC BY 4.0, cut, levelled, resampled and compressed for Voyce.
"""
from __future__ import annotations

import os
import pathlib
import pickle
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
VENDOR = pathlib.Path(__file__).resolve().parent / "vendor"
COMMIT = "f5f3f61e54ab69a9e3ab0b2925b1e962ab194a85"
_PATHS = ("engine/voyce", "engine/samples/voice_chip_261220", "tools/vox_cf", "engine/samples/voice_synth_v3_261219",
          "engine/samples/voice_synth_261219", "engine/samples/vocalset_study_261219", "tools/vox_cf/fullsynth_plan_261220")
_ALLOWED = {("numpy._core.numeric", "_frombuffer"), ("numpy.core.numeric", "_frombuffer"), ("numpy", "dtype")}


def src() -> pathlib.Path:
    return pathlib.Path(os.environ.get("DNFW_VOYCE_SRC", ROOT / "third_party" / "voyce"))


def bank() -> pathlib.Path:
    """the four parts of Voyce's sound bank (data/voice_packs/voice_chip_bank_261220-120445, 643 KB)"""
    return src() / "data" / "voice_packs" / "voice_chip_bank_261220-120445"


class _Safe(pickle.Unpickler):
    def find_class(self, module: str, name: str):
        if (module, name) not in _ALLOWED:
            raise pickle.UnpicklingError(f"Voyce's pickle names {module}.{name}: refused")
        return super().find_class(module, name)


def _load(fh, **kw):
    return _Safe(fh, **kw).load()


_done = False


def setup() -> None:
    """the reference's folders on the path (the vendored engine first), pickle.load restricted"""
    global _done
    if _done:
        return
    s = src()
    if not (s / "engine" / "voyce" / "vy_ref.py").exists():
        raise FileNotFoundError(f"no Voyce reference at {s} (third_party/voyce, or DNFW_VOYCE_SRC)")
    pickle.load = _load
    sys.dont_write_bytecode = True
    for p in reversed(_PATHS):
        sys.path.insert(0, str(s / p))
    sys.path.insert(0, str(VENDOR))
    _done = True
