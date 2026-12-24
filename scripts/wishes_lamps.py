"""A release's lamps on the Wishes builder page (scripts/wishes_bundle.py; site/wishes-lamps.js installs them).

The User, 2026-12-20: "Installer step, all lamps": the builder page installs every lamp of the release after Wishes, so
each release's bundle carries them, packed from the same tree in the same process as the traced build of the cleared
file, while that build's work folder and inputs stand (tools/dn2lamps.py's packers). From 2.0 (ABI 1.0, plugins.md 12,
2026-12-22) every lamp is an ABI lamp: format 2, base key 0, the lamp ABI it needs at +40 (major << 16 | minor); it loads
on every build of that major whose minor is at least its own. So the bundle refuses unless one ABI agrees:

    1. every packed lamp is an ABI lamp needing the tree's lamp ABI (header +40),
    2. the tree's lamp ABI record, its last entry (src/dnfw/waverider/lamp_abi.json; the gate's abi step holds the tree
       to it),
    3. the cleared build's own gate record, its abi verdict ("lamp ABI X.Y"), when the record has that step.

The files: OUTDIR/vRELEASE/lamps/<id>-<sha256[:12]>.lamp; the release's row in wishes.json gets "lamp_abi" ("X.Y")
and "lamps": [{id, name, file, sha256, bytes, version, info?}] in RELEASE_LAMPS' order, which is also the
order the page gives them on the DN2 (LAMP ORDER: ours first, the User 2026-12-20). check_row is --check-site's check.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import pathlib
import re
import struct
import sys
import tempfile
import zlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
ABI_RECORD = ROOT / "src" / "dnfw" / "waverider" / "lamp_abi.json"

# the release's lamps, in their order on the DN2 (lamp id, tools/dn2lamps.py command); TERRAIN joined with its packer
# (claude/merge3, 2026-12-21)
RELEASE_LAMPS = (("wishes", "pack-wishes"), ("dn2mk2", "pack-dn2mk2"), ("md", "pack-md"), ("wish-ins", "pack-ins"),
                 ("wish-fx", "pack-fx"), ("rift", "pack-rift"), ("rift2", "pack-rift2"), ("digikit", "pack-digikit"),
                 ("terrain", "pack-terrain"))
LIB_LAMPS_MAX = 32                       # csrc/sampler/lib.c LIB_LAMPS_MAX: lamp entries the +Drive library holds
MAGIC, FORMAT, FORMAT_ABI, HDR, FILE_MAX = 0x504D4C57, 1, 2, 64, 0x20000      # dnfw.waverider.lamp
LAMP_KEYS = frozenset({"lamps", "lamp_abi"})
ENTRY_KEYS = frozenset({"id", "name", "file", "sha256", "bytes", "version"})
INFO_KEYS = frozenset({"adds", "notes", "license", "source"})   # adds: what the lamp adds, one line (dn2lamps.lamp_adds)


class LampError(Exception):
    """the release's lamps cannot go with this bundle"""


def _text(b: bytes) -> str:
    return b.split(b"\0", 1)[0].decode("latin-1")


def header(data: bytes) -> dict:
    """a lamp file's header, checked as the DN2 checks it first (multitone-lamps.js DN2Lamps.read) -> {id, name,
    version, key, bytes}; LampError when it is not a whole lamp file"""
    if len(data) > FILE_MAX:
        raise LampError(f"too large ({len(data):,} B, {FILE_MAX:,} at most)")
    if len(data) < HDR or struct.unpack_from("<IHH", data) not in ((MAGIC, FORMAT, HDR), (MAGIC, FORMAT_ABI, HDR)):
        raise LampError("not a lamp file")
    total, body_crc, head_crc = struct.unpack_from("<III", data, 44)
    if total != len(data):
        raise LampError(f"cut short or padded (the header says {total} B, the file has {len(data)})")
    if zlib.crc32(data[:52]) != head_crc or zlib.crc32(data[HDR:]) != body_crc:
        raise LampError("a CRC failed")
    major, minor = struct.unpack_from("<HH", data, 16)
    key, need = struct.unpack_from("<II", data, 36)
    fmt = struct.unpack_from("<H", data, 4)[0]
    return {"id": _text(data[8:16]), "name": _text(data[20:32]), "version": f"{major}.{minor}",
            "key": key, "abi": f"{need >> 16}.{need & 0xFFFF}" if fmt == FORMAT_ABI and key == 0 else None,
            "bytes": len(data)}


def tree_abi(path: pathlib.Path = ABI_RECORD) -> str:
    """the lamp ABI this tree's base has: the record's last entry ("X.Y"; the gate's abi step holds the tree to it)"""
    return str(json.loads(path.read_text(encoding="utf-8"))["versions"][-1]["version"])


def record_abi(record: dict | None) -> str | None:
    """the lamp ABI the gate's abi step wrote into the build's record ("X.Y"), or None (no record, or no abi step)"""
    verdict = str(((record or {}).get("gates") or {}).get("abi", ""))
    m = re.search(r"lamp ABI (\d+\.\d+)", verdict)
    return m.group(1) if m and verdict.startswith("PASS") else None


def abi_problems(heads: list[dict], abi: str, rec: str | None) -> list[str]:
    """the one ABI of the module's docstring: [] when it agrees"""
    bad = [f"{h['id']}: not an ABI lamp (base key {h['key']:#010x}): from 2.0 every lamp is one" for h in heads
           if h["abi"] is None]
    bad += [f"{h['id']}: needs lamp ABI {h['abi']}, the tree's is {abi}" for h in heads if h["abi"] not in (None, abi)]
    if rec is not None and rec != abi:
        bad.append(f"the gate record's lamp ABI is {rec}, the tree's {abi}")
    return bad


def fits(need: str, have: str) -> bool:
    """a lamp needing NEED loads on a base of lamp ABI HAVE: the same major, a minor up to the base's"""
    (a, b), (c, d) = (tuple(int(x) for x in v.split(".")) for v in (need, have))
    return a == c and b <= d


def pack_release(out: pathlib.Path, lamps: tuple[tuple[str, str], ...] = RELEASE_LAMPS) -> dict[str, pathlib.Path]:
    """every lamp of the release into OUT, in THIS process (call it while the traced build's inputs stand: dn2patch set
    the MD ROM, the DN2's section 7 and the rest in the environment) -> {id: its file}. A packer's own refusal
    (SystemExit) or fault is a LampError naming the lamp; what the packers print is kept off the bundle's output."""
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps
    files = {}
    for lid, cmd in lamps:
        path = out / f"{lid}.lamp"
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                dn2lamps.main([cmd, "-o", str(path)])
        except (Exception, SystemExit) as e:            # a packer stops with SystemExit when a lamp does not fit
            raise LampError(f"{lid} ({cmd}): {e}") from e
        files[lid] = path
    return files


def publish(packed: dict[str, pathlib.Path], rel: pathlib.Path, release: str, record: dict | None) -> dict:
    """the packed lamps checked (headers, ids, the one ABI) and written to REL/lamps/ -> the row's {"lamp_abi",
    "lamps"}; LampError, and nothing written, when a check fails"""
    if len(packed) > LIB_LAMPS_MAX:
        raise LampError(f"{len(packed)} lamps: the +Drive library holds {LIB_LAMPS_MAX}")
    datas = {lid: p.read_bytes() for lid, p in packed.items()}
    heads = {lid: header(d) for lid, d in datas.items()}
    wrong = [f"{lid}: its header says id {h['id']!r}" for lid, h in heads.items() if h["id"] != lid]
    abi = tree_abi()
    bad = wrong + abi_problems(list(heads.values()), abi, record_abi(record))
    if bad:
        raise LampError("; ".join(bad))
    (rel / "lamps").mkdir(parents=True, exist_ok=True)
    entries = []
    for lid, data in datas.items():
        sha = hashlib.sha256(data).hexdigest()
        name = f"lamps/{lid}-{sha[:12]}.lamp"
        (rel / name).write_bytes(data)
        e = {"id": lid, "name": heads[lid]["name"], "file": f"v{release}/{name}", "sha256": sha,
             "bytes": len(data), "version": heads[lid]["version"]}
        info = packed[lid].with_name(packed[lid].name + ".info.json")
        if info.is_file():
            e["info"] = {k: v for k, v in json.loads(info.read_text()).items() if k in INFO_KEYS}
        entries.append(e)
    return {"lamp_abi": abi, "lamps": entries}


def bundle(rel: pathlib.Path, release: str, record: dict | None) -> dict:
    """pack_release then publish, in a scratch folder -> the row's lamp fields"""
    with tempfile.TemporaryDirectory(prefix="wishes-lamps-") as td:
        return publish(pack_release(pathlib.Path(td)), rel, release, record)


def needs_lamps(release: str) -> bool:
    """a release from 2.0 on carries its lamps (1.x has no lamps)"""
    try:
        return int(str(release).split(".")[0]) >= 2
    except ValueError:
        return True


def check_row(outdir: pathlib.Path, row: dict) -> list[str]:
    """--check-site's lamp check for one row: from 2.0 on the lamps are there; each file is there with its sha256 and
    size, a whole lamp file of its id and version, an ABI lamp needing the row's lamp_abi; ids unique; 32 at most"""
    what = f"v{row.get('release')}"
    if not LAMP_KEYS & set(row):
        return [f"{what}: no lamps listed (a release from 2.0 on carries them)"] if needs_lamps(row.get("release", "")) else []
    if not LAMP_KEYS <= set(row) or not isinstance(row["lamps"], list) or not re.fullmatch(r"[1-9]\d*\.\d+", str(row["lamp_abi"])):
        return [f"{what}: lamps and lamp_abi go together (lamp_abi: \"X.Y\", 1.0 or later)"]
    abi, bad, ids = str(row["lamp_abi"]), [], [e.get("id") for e in row["lamps"] if isinstance(e, dict)]
    if len(ids) != len(row["lamps"]) or len(set(ids)) != len(ids) or len(ids) > LIB_LAMPS_MAX or not ids:
        return [f"{what}: lamps must be 1..{LIB_LAMPS_MAX} entries with distinct ids"]
    for e in row["lamps"]:
        keys = set(e)
        if not ENTRY_KEYS <= keys or keys - ENTRY_KEYS - {"info"} or ("info" in e and set(e["info"]) - INFO_KEYS):
            bad.append(f"{what} {e.get('id')}: not a lamp entry ({', '.join(sorted(ENTRY_KEYS))}, info)")
            continue
        f = outdir / str(e["file"])
        data = f.read_bytes() if f.is_file() else b""
        if hashlib.sha256(data).hexdigest() != e["sha256"] or len(data) != e["bytes"]:
            bad.append(f"{what} {e['id']}: its file is missing or not the one listed")
            continue
        try:
            h = header(data)
        except LampError as err:
            bad.append(f"{what} {e['id']}: {err}")
            continue
        if (h["id"], h["version"], h["abi"]) != (e["id"], e["version"], abi):
            bad.append(f"{what} {e['id']}: the file is {h['id']} {h['version']} needing lamp ABI {h['abi']}, "
                       f"the row says {e['id']} {e['version']} for {abi}")
    return bad
