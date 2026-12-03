"""Where this checkout's stock images live (upstream's generators ask; v0.70 merge): ROOT/00_Resources,
or DNFW_RESOURCES."""

from __future__ import annotations

import os
import pathlib


def resources_dir(root: pathlib.Path) -> pathlib.Path:
    return pathlib.Path(os.environ.get("DNFW_RESOURCES") or pathlib.Path(root) / "00_Resources")
