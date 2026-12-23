"""Presets (.dn2pst) into a DN2 +Drive preset bank's EMPTY slots, from its first empty one, read back and checked.

    presets_to_bank.py FOLDER --bank B [--sets] [--fake USED]          read only: the bank listed, the plan printed
    presets_to_bank.py FOLDER --bank B [--sets] --write [--port NAME]  the plan, then the writes, then the check

Stock's own file API on the DN2's USB MIDI port (the one Elektron Transfer and the Multitone manager use), through DNX's
code (scripts/presets_to_bank.mts, run with DNX's tsx): nothing but files in the bank's empty slots is written. No
track, no project, no SAVE, no flash; an occupied, unknown or write-protected slot is refused; each write is read back
and compared (the device's own bank/slot stamps +23/+24 excused); at the end every written slot is read back by name
and bytes and every other slot of the bank must read as before. Too few empty slots: nothing is written.

The order: --sets = presets_sets.py's set order, the prefixes of each set in its order (RIFT: FSC ORG SLT LIG JNC CTR
SPL CNT CHR STA = machine types 36..44, 47), each prefix by its file number (00 INIT first); else the file names sorted.
--fake USED (e.g. "1-40,42"): an in-memory bank with those slots used, instead of the DN2 (the dry run).
The real run needs the 'mido' and 'python-rtmidi' packages and the DN2's MIDI port free of Elektron Transfer, Overbridge
and other programs that answer on it (DNX refuses a cut listing). DNX: DNX_DIR, else the main checkout's
third_party/multitone/third_party/DNX (with its node_modules).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
import threading
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from dnfw.wishes import pst as P      # noqa: E402
from presets_sets import SETS         # noqa: E402

NAME_AT, NAME_LEN = 12, 16            # the sound's name in its object (DNX soundmap.ts SOUND_NAME_OFFSET/SIZE)
OBJECT_MAGIC = bytes.fromhex("beefbace")
API_HEAD = (0x00, 0x20, 0x3C, 0x10, 0x00)   # Elektron's file API (after F0)


def stored_and_name(path: pathlib.Path) -> tuple[bytes, str]:
    """-> the payload as the DN2's write takes it (the stored form) and the sound's own name (what the bank lists)"""
    z = zipfile.ZipFile(path)
    manifest = json.loads(z.read("manifest.json"))
    stored = z.read(manifest["Payload"])
    if len(stored) < 32 or stored[29] != 1:
        raise SystemExit(f"{path.name}: the payload is not in the stored form")
    body = P.body_of(stored)
    at = body.find(OBJECT_MAGIC)
    if at < 0:
        raise SystemExit(f"{path.name}: no sound object in the payload")
    name = body[at + NAME_AT: at + NAME_AT + NAME_LEN].split(b"\0")[0].decode("latin-1")
    return stored, name


def ordered(folder: pathlib.Path, by_sets: bool) -> list[pathlib.Path]:
    files = sorted(folder.glob("*.dn2pst"))
    if not by_sets:
        return files
    rank = {p: (si, pi) for si, s in enumerate(SETS) for pi, p in enumerate(s.prefixes)}
    unknown = [f.name for f in files if f.name.split(" ")[0] not in rank]
    if unknown:
        raise SystemExit(f"no set names these prefixes: {unknown}")
    return sorted(files, key=lambda f: (rank[f.name.split(" ")[0]], f.name))


def dnx_dir() -> pathlib.Path:
    import os
    if os.environ.get("DNX_DIR"):
        return pathlib.Path(os.environ["DNX_DIR"])
    common = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            capture_output=True, text=True, check=True).stdout.strip()
    for base in (ROOT, pathlib.Path(common).parent):
        d = base / "third_party/multitone/third_party/DNX"
        if (d / "node_modules/.bin/tsx").exists():
            return d
    raise SystemExit("DNX with its node_modules not found: set DNX_DIR")


def bridge(proc: subprocess.Popen, port: str) -> None:
    """the Node writer's wire: its 'TX hex' lines to the DN2, the DN2's file-API messages back as 'RX hex'"""
    import mido
    pick = lambda names: next((n for n in names if port.lower() in n.lower()), None)  # noqa: E731
    out_name, in_name = pick(mido.get_output_names()), pick(mido.get_input_names())
    if not out_name or not in_name:
        proc.kill()
        raise SystemExit(f"no MIDI port with {port!r} in its name")
    with mido.open_output(out_name) as out, mido.open_input(in_name) as inp:
        def listen() -> None:
            for m in inp:
                if proc.poll() is not None:
                    return
                if m.type == "sysex" and tuple(m.data[:5]) == API_HEAD:
                    try:
                        proc.stdin.write("RX f0" + bytes(m.data).hex() + "f7\n")
                        proc.stdin.flush()
                    except (BrokenPipeError, ValueError):
                        return
        threading.Thread(target=listen, daemon=True).start()
        for line in proc.stdout:
            if line.startswith("TX "):
                b = bytes.fromhex(line[3:].strip())
                out.send(mido.Message("sysex", data=list(b[1:-1])))
            else:
                print(line.rstrip().removeprefix("LOG "), flush=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=pathlib.Path)
    ap.add_argument("--bank", required=True, choices=list("ABCDEFGH"))
    ap.add_argument("--sets", action="store_true", help="presets_sets.py's order (else the file names sorted)")
    ap.add_argument("--write", action="store_true", help="write (without it: read only, the plan printed)")
    ap.add_argument("--fake", metavar="USED", help="an in-memory bank with these slots used, not the DN2")
    ap.add_argument("--port", default="Elektron Digitone II")
    ap.add_argument("--plan-out", type=pathlib.Path, help="keep the plan file here (default: beside nothing, removed)")
    a = ap.parse_args(argv)

    files = ordered(a.folder, a.sets)
    if not files:
        raise SystemExit(f"{a.folder}: no .dn2pst")
    items = []
    for f in files:
        stored, name = stored_and_name(f)
        items.append({"file": f.name, "name": name, "stored": stored.hex()})
    names = [i["name"] for i in items]
    dup = {n for n in names if names.count(n) > 1}
    if dup:
        raise SystemExit(f"two presets carry the same name: {sorted(dup)}: the read-back by name cannot tell them apart")

    import tempfile
    plan = a.plan_out or pathlib.Path(tempfile.mkstemp(prefix=".presets_to_bank.", suffix=".json", dir=ROOT)[1])
    plan.write_text(json.dumps({"bank": a.bank, "items": items}))
    dnx = dnx_dir()
    cmd = [str(dnx / "node_modules/.bin/tsx"), str(ROOT / "scripts/presets_to_bank.mts"), str(plan),
           "--core", str(dnx / "packages/core/src")] + (["--write"] if a.write else []) + \
          (["--fake", a.fake] if a.fake is not None else [])
    try:
        if a.fake is not None:
            r = subprocess.run(cmd, cwd=dnx, text=True)
            return r.returncode
        proc = subprocess.Popen(cmd, cwd=dnx, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=1)
        bridge(proc, a.port)
        return proc.wait()
    finally:
        if not a.plan_out:
            plan.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())
