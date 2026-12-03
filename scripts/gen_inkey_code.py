"""v0.70's in-key mods (w-winter's arpscale and degreetranspose, upstream) assembled for OS 1.12.

    python scripts/gen_inkey_code.py [--check-111]

Upstream's generators (`scripts/upstream_inkey/`, unchanged) run here with `--os 1.12`: every guard,
hook and patch site and every stock address in their routines placed by `dnfw.osport` (port_os112's
map, measured from the two stock images), each site's 1.12 bytes checked. Writes
`src/dnfw/mods/arpscale_code_1.12.json` and `degreetranspose_code_1.12.json` (what `inkey.py`
applies); upstream's 1.11 specs stay as they came. Needs the m68k assembler (the farm's bench).

--check-111 first regenerates both 1.11 specs into a scratch folder and requires them byte for byte
equal to upstream's: the proof that this route (osport, assembler) is upstream's.
"""

from __future__ import annotations

import importlib
import os as os_env
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts" / "upstream_inkey"))

MODS = ("arpscale", "degreetranspose")
STOCK_112 = "00_Firmware/Digitone_II_OS1.12_dist.zip"


def run(mod: str, os: str) -> pathlib.Path:
    """upstream's gen_MOD_code.py --os OS, writing into a scratch root (its site copy stays there) -> the spec"""
    gen = importlib.import_module(f"gen_{mod}_code")
    out = pathlib.Path(tempfile.mkdtemp(prefix=f"inkey-{mod}-{os}-"))
    for d in ("src/dnfw/mods", "upstream-site/js/mods"):
        (out / d).mkdir(parents=True)
    os_env.environ.setdefault("DNFW_RESOURCES", str(ROOT / "00_Resources"))
    gen.ROOT = out
    gen.bs.STOCKS["1.12"] = STOCK_112
    argv = sys.argv
    sys.argv = [f"gen_{mod}_code.py", "--os", os]
    try:
        if gen.main() != 0:
            raise SystemExit(f"{mod} {os}: the generator failed")
    finally:
        sys.argv = argv
    return out / "src/dnfw/mods" / (f"{mod}_code.json" if os == "1.11" else f"{mod}_code_{os}.json")


def main() -> int:
    if "--check-111" in sys.argv:
        for mod in MODS:
            got = run(mod, "1.11")
            want = ROOT / "src/dnfw/mods" / f"{mod}_code.json"
            if got.read_bytes() != want.read_bytes():
                raise SystemExit(f"{mod}: the 1.11 spec regenerated here differs from upstream's ({got})")
            print(f"{mod}: 1.11 spec reproduced byte for byte")
    for mod in MODS:
        got = run(mod, "1.12")
        dest = ROOT / "src/dnfw/mods" / got.name
        dest.write_bytes(got.read_bytes())
        print(f"{mod}: wrote {dest.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
