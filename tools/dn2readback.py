"""Link 8: reading back what the DN2's +Drive holds of ours (docs/design/sampling/sampler.md, "Reading back
(backup)"), for tools/dn2samples.py's read-sector, pool-list, pool-get, pool-put and lib-get, and
the model the web page mirrors.

Every function takes a `link` with `call(cmd, payload, timeout=..., tries=...) -> payload`
(dn2samples.Link; a status other than 0 raises ValueError). Replies are little-endian.
"""
from __future__ import annotations

import json
import pathlib
import struct
import zlib

READ, POOL, LIB_ENTRY = 11, 14, 15
POOL_LIST, PUT_BEGIN, PUT_WRITE, PUT_END, REREAD = 0, 1, 2, 3, 4
PROTO_READBACK = 8
QUARTER = 128
IMAGE_SECTOR = 0x600000                     # the pool image's header; its byte 0 is in the next sector
DSP_RATE = 48000
DATA_OFFSET, NAMES_OFFSET, NAME_BYTES, SLOTS = 0x1000, 0x808, 8, 128
META_PTR, META_PTR_MAGIC, META_MAGIC = 0xC08, 0x52544D53, 0x54454D53
META_SLOTS_AT, META_SLOT_BYTES, META_NAME_BYTES = 12 + 64 * 32, 40, 36
L_META_AT, META_ROOM = 10, 0x2000           # a list's sectors: header, sums, directory (2..9), meta (10..25), area
FMT_F32, FMT_I16, FMT_I16S = 0, 1, 2        # float32, int16, int16 left and right
POOL_KEYS = ("project", "flags", "list_flags", "copy", "sector", "sectors", "seq", "generation", "owner",
             "bank_sector", "bank_sectors", "image_sector", "image_sectors", "pool_ddr", "data_offset")
FLAG_TEXT = ((1, "lists on"), (2, "its own list"), (4, "loads the shared (legacy) list"), (8, "loaded now"),
             (16, "loaded and changed since its list"), (32, "banks B..D list"), (64, "a PUT is running"))


def frame_bytes(fmt: int) -> int:
    return 2 if fmt == FMT_I16 else 4


def read_sector(link, sector: int) -> bytes:
    """one 512-byte sector: four quarters"""
    out = b""
    for q in range(4):
        r = link.call(READ, struct.pack("<IB", sector, q))
        if len(r) != 5 + QUARTER or struct.unpack_from("<IB", r) != (sector, q):
            raise ValueError(f"READ {sector:#x}/{q}: a reply of {len(r)} bytes for another sector")
        out += r[5:]
    return out


def read_sectors(link, first: int, count: int) -> bytes:
    return b"".join(read_sector(link, first + k) for k in range(count))


def parse_pool_info(r: bytes) -> dict:
    if len(r) != 49 or r[0] != POOL_LIST:
        raise ValueError(f"POOL LIST: a reply of {len(r)} bytes")
    d = dict(zip(POOL_KEYS, struct.unpack_from("<4B10I", r, 1)))
    d["owner"] = d["owner"] - (1 << 32) if d["owner"] >= 1 << 31 else d["owner"]
    return d


def pool_info(link, project: int) -> dict:
    """POOL LIST: project 0..127, 128 the legacy list, 255 the pool loaded now"""
    return parse_pool_info(link.call(POOL, bytes([POOL_LIST, project])))


def flags_text(flags: int) -> str:
    return ", ".join(t for b, t in FLAG_TEXT if flags & b) or "-"


def lib_entry(link, k: int) -> dict:
    """ENTRY K: the library's 64-byte index entry"""
    r = link.call(LIB_ENTRY, struct.pack("<H", k))
    if len(r) != 66:
        raise ValueError(f"ENTRY {k}: a reply of {len(r)} bytes")
    e = r[2:]
    start, frames, rate = struct.unpack_from("<IIf", e)
    return {"index": k, "start": start, "frames": frames, "rate": rate, "fmt": e[12], "folder": e[13],
            "sum": struct.unpack_from("<I", e, 16)[0], "sectors": struct.unpack_from("<I", e, 20)[0],
            "name": e[24:60].split(b"\0")[0].decode("ascii", "replace"), "raw": e}


def adler(b: bytes, s: int = 1) -> int:
    return zlib.adler32(b, s)


def wav_bytes(frames: bytes, fmt: int, rate_ratio: float) -> bytes:
    """a WAV: 16-bit PCM, mono (FMT_I16) or stereo (FMT_I16S), or mono 32-bit float (FMT_F32), at the sample's own rate"""
    rate = max(1, round(rate_ratio * DSP_RATE))
    ch, width = 2 if fmt == FMT_I16S else 1, frame_bytes(fmt)
    tag = 3 if fmt == FMT_F32 else 1
    fmt_chunk = struct.pack("<HHIIHH", tag, ch, rate, rate * width, width, 8 * width // ch)
    body = frames + bytes(len(frames) & 1)
    return (b"RIFF" + struct.pack("<I", 4 + 8 + len(fmt_chunk) + 8 + len(body)) + b"WAVE"
            + b"fmt " + struct.pack("<I", len(fmt_chunk)) + fmt_chunk
            + b"data" + struct.pack("<I", len(frames)) + body)


def lib_get(link, k: int, out: pathlib.Path) -> dict:
    """a library sample as a WAV, checked against its entry's adler-32"""
    e = lib_entry(link, k)
    n = e["frames"] * frame_bytes(e["fmt"])
    data = read_sectors(link, e["start"], (n + 511) // 512)[:n]
    if adler(data) != e["sum"]:
        raise ValueError(f"ENTRY {k}: the frames read back do not match its check")
    pathlib.Path(out).write_bytes(wav_bytes(data, e["fmt"], e["rate"]))
    return {k_: v for k_, v in e.items() if k_ != "raw"}


def slots_of(dirpage: bytes, meta: bytes | None = None) -> list[dict]:
    """the samples a directory page names (its slots with frames), long names from META"""
    out = []
    use_meta = meta is not None and len(meta) >= META_SLOTS_AT and struct.unpack_from("<I", meta)[0] == META_MAGIC
    for k in range(SLOTS):
        addr, frames, rate, fw = struct.unpack_from("<IIfI", dirpage, 8 + 16 * k)
        if not frames or not addr:
            continue
        name = dirpage[NAMES_OFFSET + NAME_BYTES * k:NAMES_OFFSET + NAME_BYTES * (k + 1)].split(b"\0")[0]
        if use_meta:
            at = META_SLOTS_AT + META_SLOT_BYTES * k + 4
            long_ = meta[at:at + META_NAME_BYTES].split(b"\0")[0]
            name = long_ or name
        out.append({"slot": k, "addr": addr, "frames": frames, "rate": rate, "fmt": fw & 0xFF,
                    "slices": (fw >> 8) & 0xFF, "name": name.decode("ascii", "replace")})
    return out


def image_frames(link, slot: dict, ddr: int) -> bytes:
    """a slot's frames, read from the pool image (byte 0 of the image is sector IMAGE_SECTOR + 1)"""
    off = slot["addr"] - ddr
    n = slot["frames"] * frame_bytes(slot["fmt"])
    first = IMAGE_SECTOR + 1 + off // 512
    count = (off % 512 + n + 511) // 512
    return read_sectors(link, first, count)[off % 512:off % 512 + n]


def safe_name(s: str) -> str:
    return "".join(c if c.isalnum() or c in " -_." else "_" for c in s).strip() or "SAMPLE"


def pool_get(link, project: int, folder: pathlib.Path) -> dict:
    """project P's list (its sectors exactly, list.bin) and each sample it names as a WAV; 255: the
    pool loaded now (its directory page, dir.bin)"""
    folder = pathlib.Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    info = pool_info(link, project)
    if not info["sectors"]:
        raise ValueError(f"project {project}: no list (flags: {flags_text(info['flags'])})")
    raw = read_sectors(link, info["sector"], info["sectors"])
    if project == 255:
        dirpage, meta = raw, None
        if struct.unpack_from("<I", dirpage, META_PTR)[0] == META_PTR_MAGIC:
            mo, mn = struct.unpack_from("<II", dirpage, META_PTR + 4)
            if mn <= META_ROOM:
                meta = read_sectors(link, IMAGE_SECTOR + 1 + mo // 512, (mo % 512 + mn + 511) // 512)[mo % 512:][:mn]
        (folder / "dir.bin").write_bytes(raw)
    else:
        dirpage = raw[1024:1024 + DATA_OFFSET]
        meta = raw[512 * L_META_AT:512 * L_META_AT + META_ROOM] if info["list_flags"] & 1 else None
        (folder / "list.bin").write_bytes(raw)
    files = []
    for s in slots_of(dirpage, meta):
        data = image_frames(link, s, info["pool_ddr"])
        fn = f"{s['slot'] + 1:03d} {safe_name(s['name'])}.wav"
        (folder / fn).write_bytes(wav_bytes(data, s["fmt"], s["rate"]))
        files.append({**s, "file": fn})
    manifest = {"project": project, "info": info, "samples": files}
    (folder / "pool.json").write_text(json.dumps(manifest, indent=1))
    return manifest


def pool_put(link, project: int, data: bytes, piece: int = 512) -> tuple[int, int]:
    """a list exactly as pool_get saved it (list.bin) into PROJECT -> (its sequence, its copy)"""
    link.call(POOL, struct.pack("<BBII", PUT_BEGIN, project, len(data), zlib.crc32(data)))
    for o in range(0, len(data), piece):
        r = link.call(POOL, struct.pack("<BI", PUT_WRITE, o) + data[o:o + piece])
        if struct.unpack_from("<I", r, 1)[0] != o + len(data[o:o + piece]):
            raise ValueError(f"PUT WRITE at {o}: the DN2 wants {struct.unpack_from('<I', r, 1)[0]} next")
    r = link.call(POOL, bytes([PUT_END]), timeout=10.0)
    seq, copy = struct.unpack_from("<IB", r, 1)
    return seq, copy
