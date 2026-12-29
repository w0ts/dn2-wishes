"""A release's lamps on the Wishes builder page (scripts/wishes_bundle.py; site/wishes-lamps.js installs them).

The User, 2026-12-20: "Installer step, all lamps": the builder page installs every lamp of the release after Wishes, so
each release's bundle carries them, packed from the same tree in the same process as the traced build of the cleared
file, while that build's work folder and inputs stand (tools/dn2lamps.py's packers). From 2.0 (ABI 1.0, plugins.md 12,
2026-12-22) every lamp is an ABI lamp: format 2, base key 0, the lamp ABI it needs at +40 (major << 16 | minor); from 2.1
(the User, 2026-12-25) it loads only on a build of exactly that lamp ABI, and a build of another ABI skips it quietly (its
state "for another Wishes version": other Multitone slots' Wishes use it). Its version is that ABI and a build (1.1.0:
dnfw.waverider.abipack BUILDS; check_builds). So the bundle refuses unless one ABI agrees:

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
# (claude/merge3, 2026-12-21). (2.1, the User 2026-12-26) FM+ and RIFT are split by the SYN overview's steady star into
# their 16-voice lamps and their starred ones (dn2lamps.split_lamps, from the tree's star table at build time): an entry
# whose command is SPLIT stands for that family's lamps, worked out when RELEASE_LAMPS is first read
SPLIT = "split"
RELEASE_GROUPS = (("wishes", "pack-wishes"), ("fm", SPLIT), ("dt2", "pack-dt2"), ("md", "pack-md"), ("wish-ins", "pack-ins"),
                  ("wish-fx", "pack-fx"), ("rift", SPLIT), ("digikit", "pack-digikit"), ("terrain", "pack-terrain"),
                  ("voyce", "pack-voyce"),   # (2.2) a big lamp (lamp.BIG_MAX); its ColdFire part keyed to the build
                  ("waverid", "pack-waverider"),   # (2.2) dn2mk2 v0.10's Waverider, the second big lamp (its tables)
                  ("thru", "pack-thru"))     # (2.2) THRU's genie (dnfw.thru), its ColdFire part keyed to the build
_RELEASE: list[tuple[str, str]] = []


def release_lamps() -> tuple[tuple[str, str], ...]:
    """RELEASE_GROUPS with each SPLIT family as its lamps (dn2lamps.split_lamps), in their order"""
    if not _RELEASE:
        sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
        import dn2lamps
        split = dn2lamps.split_lamps()
        for lid, cmd in RELEASE_GROUPS:
            _RELEASE.extend([(i, f"pack-{i}") for i, (_n, fam, _u) in split.items() if fam == lid] if cmd == SPLIT
                            else [(lid, cmd)])
    return tuple(_RELEASE)


def __getattr__(name: str):
    if name == "RELEASE_LAMPS":                  # read lazily: the split needs the star table and the machines' sizes
        return release_lamps()
    raise AttributeError(name)
LIB_LAMPS_MAX = 32                       # csrc/sampler/lib.c LIB_LAMPS_MAX: lamp entries the +Drive library holds
MAGIC, FORMAT, FORMAT_ABI, HDR, FILE_MAX = 0x504D4C57, 1, 2, 64, 0x200000     # dnfw.waverider.lamp BIG_MAX (2.2)
LAMP_KEYS = frozenset({"lamps", "lamp_abi"})
ENTRY_KEYS = frozenset({"id", "name", "file", "sha256", "bytes", "version"})
INFO_KEYS = frozenset({"adds", "notes", "license", "source", "warn", "short16", "star16"})   # adds: what the lamp adds,
# one line (dn2lamps.lamp_adds); warn (2.1, the User 2026-12-25): the line the builder page shows while the lamp is
# unticked (the dt2 lamp's); short16 (2.1): its machines that cannot play 16 voices at their init sound, by those names
# (dn2lamps.lamp_short16); star16: the same machines by the names the DN2 and the file show (dn2lamps.lamp_star16)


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
    major, minor, build = struct.unpack_from("<HBB", data, 16)     # (2.1) major u16, minor u8, build u8: "1.1.0"
    key, need = struct.unpack_from("<II", data, 36)
    fmt = struct.unpack_from("<H", data, 4)[0]
    return {"id": _text(data[8:16]), "name": _text(data[20:32]), "version": f"{major}.{minor}.{build}",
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
    """(2.1) a lamp needing NEED loads on a base of lamp ABI HAVE: exactly that ABI (major and minor); another skips it"""
    return tuple(int(x) for x in need.split(".")) == tuple(int(x) for x in have.split("."))


def version3(v: str) -> tuple[int, ...]:
    """a lamp version's numbers: "0.1" (a row before 2.1 says two numbers) is (0, 1, 0)"""
    n = tuple(int(x) for x in str(v).split("."))
    return n + (0,) if len(n) == 2 else n


def same_version(a: str, b: str) -> bool:
    return version3(a) == version3(b)


def check_builds(rows: list[dict]) -> list[str]:
    """(2.1, the User 2026-12-25: the build "we increment when we update the lamp for the same abi version") no two rows
    list a lamp of one id and one version with other bytes: a lamp that changed at the same ABI needs its build raised
    (dnfw.waverider.abipack BUILDS)"""
    seen: dict[tuple[str, tuple[int, ...]], tuple[str, str]] = {}
    bad = []
    for row in reversed(rows):                          # (wishes.json is newest first: the older row is the one kept)
        for e in row.get("lamps", []) if isinstance(row.get("lamps"), list) else []:
            if not isinstance(e, dict) or not {"id", "version", "sha256"} <= set(e):
                continue
            key = (str(e["id"]), version3(e["version"]))
            was = seen.setdefault(key, (str(e["sha256"]), str(row.get("release"))))
            if was[0] != e["sha256"]:
                bad.append(f"v{row.get('release')} {e['id']} {e['version']}: other bytes than v{was[1]}'s lamp of the same "
                           "version: raise its build (dnfw.waverider.abipack BUILDS)")
    return bad


def pack_release(out: pathlib.Path, lamps: tuple[tuple[str, str], ...] | None = None) -> dict[str, pathlib.Path]:
    """every lamp of the release into OUT, in THIS process (call it while the traced build's inputs stand: dn2patch set
    the MD ROM, the DN2's section 7 and the rest in the environment) -> {id: its file}. A packer's own refusal
    (SystemExit) or fault is a LampError naming the lamp; what the packers print is kept off the bundle's output."""
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tools")]
    import dn2lamps
    files = {}
    for lid, cmd in lamps or release_lamps():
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
        if (h["id"], h["abi"]) != (e["id"], abi) or not same_version(h["version"], e["version"]):
            bad.append(f"{what} {e['id']}: the file is {h['id']} {h['version']} needing lamp ABI {h['abi']}, "
                       f"the row says {e['id']} {e['version']} for {abi}")
    return bad
