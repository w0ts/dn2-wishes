"""A DN2 preset bank made to match presets_sets.BANKS (bank A our synths, bank B our drums by kind), over USB.

    presets_layout.py --bank B --backup DIR --save    [--port NAME] [--fake USED]   read only: every occupied slot into DIR
    presets_layout.py --bank B --backup DIR --write   [--port NAME] [--fake USED]   the bank laid out (needs that backup)
    presets_layout.py --bank B --plan                                               the layout printed, nothing sent

Stock's own file API on the DN2's USB MIDI port, through DNX's code (scripts/presets_layout.mts, with DNX's tsx; the wire
is presets_to_bank.py's bridge). This one REPLACES what the bank holds: every planned slot gets its preset (left as it is
when its name and bytes are already right), a kept slot ("=NAME" in BANKS: the User's own sound) is never touched, and
every other occupied slot is deleted. It refuses unless DIR holds a --save of the bank whose listing is the bank's now,
and an overwrite checks that the slot's bytes are the ones in DIR before it writes. To put a bank back: the payloads
in DIR, written with the same tool (a plan of them). No track, project or SAVE; no flash.
--fake USED: an in-memory bank with those slots used, instead of the DN2 (the dry run).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import presets_sets as S                        # noqa: E402
import presets_to_bank as PB                    # noqa: E402


def plan_of(letter: str, own: dict[str, pathlib.Path] | None = None) -> dict:
    """OWN: a kept slot's sound ("=NAME" in BANKS) from the User's own file, written there instead of left as it is"""
    bank = next(b for b in S.BANKS if b.letter == letter)
    items, kept = [], []
    for slot, f, name in S.layout(bank, ROOT / "presets"):
        if f is None and own and name in own:
            f = own[name]
            name = S.payload_name(f)
        if f is None:
            kept.append(slot)
            continue
        stored, own = PB.stored_and_name(f)
        if own != name:
            raise SystemExit(f"{f.name}: its sound is named {own!r}, its manifest {name!r}")
        items.append({"slot": slot, "file": f.name, "name": name, "stored": stored.hex()})
    return {"bank": letter, "items": items, "kept": kept}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bank", required=True, choices=[b.letter for b in S.BANKS])
    ap.add_argument("--backup", type=pathlib.Path)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--save", action="store_true")
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--plan", action="store_true")
    ap.add_argument("--fake", metavar="USED")
    ap.add_argument("--port", default="Elektron Digitone II")
    ap.add_argument("--own", action="append", default=[], metavar="NAME=FILE",
                    help="a kept slot's sound from the User's own .dn2pst (e.g. H_KICK=.../B001 H_KICK.dn2pst): written")
    a = ap.parse_args(argv)
    own = {k: pathlib.Path(v) for k, _, v in (o.partition("=") for o in a.own)}
    plan = plan_of(a.bank, own)
    if a.plan:
        for k in plan["kept"]:
            print(f"{a.bank}{k:03d}  (kept: the User's own)")
        for it in plan["items"]:
            print(f"{a.bank}{it['slot']:03d}  {it['name']}  ({it['file']})")
        return 0
    if not a.backup:
        ap.error("--backup DIR")
    with tempfile.NamedTemporaryFile("w", suffix=".json", prefix=".presets_layout.", dir=ROOT, delete=False) as fh:
        json.dump(plan, fh)
        path = pathlib.Path(fh.name)
    dnx = PB.dnx_dir()
    cmd = [str(dnx / "node_modules/.bin/tsx"), str(ROOT / "scripts/presets_layout.mts"), str(path),
           "--core", str(dnx / "packages/core/src"), "--backup", str(a.backup.resolve()),
           "--save" if a.save else "--write"] + (["--fake", a.fake] if a.fake is not None else [])
    try:
        if a.fake is not None:
            return subprocess.run(cmd, cwd=dnx, text=True).returncode
        proc = subprocess.Popen(cmd, cwd=dnx, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=1)
        PB.bridge(proc, a.port)
        return proc.wait()
    finally:
        path.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
