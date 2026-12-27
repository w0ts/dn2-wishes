"""The stored analysis (DN2Y, csrc/sampler/peaks.c; docs/design/sampling/load-speed.md 14) in the build's own code.

    python scripts/emu_peaks.py SYMS.json [--out OUT.json]

SYMS.json: scripts/load_speed_syms.py's output for the build. The build's C chunk runs over stock 1.12 in unicorn
(scripts/load_speed_count.py's Box) with a model +Drive: the pool's image and the store's sectors, every write
recorded. The identity engine is stood in for (smp_id_pool_hash, smp_id_lib_hash, smp_id_ready: the store's only
questions to it); everything else is the build's. Each case starts a new boot on the same model +Drive:

  never-moved   the bank lists' move not done (DM_BLB clear): no read and no write in 0x5F0000..0x5FC000, the
                analysis as the reference
  first         a fresh store: the analysis as the reference, then its record written (the header, then one
                bucket), every byte as the reference's, the CRC zlib's
  second        a new boot: the same slot's analysis done at once from the record, no frame read, the same waveform
                and transients for every count 1..128, the overview filled
  torn          a byte of the record changed on the +Drive: the record never used, the analysis made again and
                its record written again, the same bytes as first's
  other-key     a well-made record (its CRC right) for another sample's bytes in the slot's bucket: not used, the
                analysis made, the slot's record in the next bucket of the chain
  bad-fields    a record with the slot's own key and a right CRC but fields out of their bounds (version 2,
                transients not rising): never used
  foreign       another firmware's header at 0x5F0000: the store absent this boot, nothing written in the range
  erase-lock    an erase running (smp_er_lock): nothing written
  sweep         a record whose identity no library entry and no pool slot has: erased (its first sector zeros),
                the slot's own kept

Every case: every write inside 0x5F0000..0x5FC000, none elsewhere (the pool's image is only read).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import random
import struct
import sys
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import load_speed_analysis_check as A                   # noqa: E402
import load_speed_count as C                            # noqa: E402

PK_AT, PK_END, BUCKETS, SECTORS = 0x5F0000, 0x5FC001, 16384, 3
LIBID_OFFSET = 0xC20
DM_BLB = 0x20
OUT_BUF = 0x4F100000
FRAMES, FMT, OFF = 300_001, 1, 0x1000
HASH = 0x5EED1235                                       # the slot's identity (bit 0 set)
INS_MARK = 0x5FF102                                     # the inserts' move mark (inserts/store.c), a boot's own write


class Drive(C.Box):
    """the Box with the store's sectors and every write recorded"""

    def __init__(self, syms: dict, disk: dict[int, bytes], pool_hash: int, lib_hashes: dict[int, int]) -> None:
        super().__init__(syms["symbols"], syms["kinds"])
        self.disk = disk
        self.writes: list[tuple[int, int]] = []
        self.pk_reads = 0
        self.pool_reads = 0
        self.pool_hash = pool_hash
        self.lib_hashes = lib_hashes
        S = self.S
        for f in ("smp_id_pool_hash", "smp_id_lib_hash"):
            self.u.mem_write(S[f], b"\x4e\x75")             # rts: the hook sets d0 (and *hash)
        self.u.mem_write(S["smp_id_ready"], b"\x70\x01\x4e\x75")
        self.stubs = {S["smp_id_pool_hash"]: self._pool, S["smp_id_lib_hash"]: self._lib}

    def _args(self, u, n: int) -> tuple[int, ...]:
        sp = u.reg_read(C.UC_M68K_REG_A7)
        return struct.unpack(f">{n}I", u.mem_read(sp + 4, 4 * n))

    def _pool(self, u) -> None:
        k, hp = self._args(u, 2)
        if k == 0 and self.pool_hash:
            u.mem_write(hp, struct.pack(">I", self.pool_hash))
            u.reg_write(C.UC_M68K_REG_D0, 1)
        else:
            u.reg_write(C.UC_M68K_REG_D0, 0xFFFFFFFF)       # an empty slot

    def _lib(self, u) -> None:
        k, hp = self._args(u, 2)
        if k in self.lib_hashes:
            u.mem_write(hp, struct.pack(">I", self.lib_hashes[k]))
            u.reg_write(C.UC_M68K_REG_D0, 1)
        else:
            u.reg_write(C.UC_M68K_REG_D0, 0xFFFFFFFF)

    def _code(self, u, pc, size, _) -> None:
        f = self.stubs.get(pc)
        if f:
            f(u)
            return
        if pc == C.BLK_WRITE:
            sector, n, buf = self._args(u, 3)
            self.writes.append((sector, n))
            data = bytes(u.mem_read(buf, n))
            for i in range(n // 512):
                self.disk[sector + i] = data[512 * i:512 * i + 512]
            return
        if pc == C.BLK_READ:
            sector, n, buf = self._args(u, 3)
            if PK_AT <= sector < PK_END + 64:
                self.pk_reads += 1
                u.mem_write(buf, b"".join(self.disk.get(sector + i, bytes(512)) for i in range(n // 512)))
                return
            if sector > C.STORE_SECTOR:
                self.pool_reads += 1
        super()._code(u, pc, size, _)


def boot(syms: dict, disk: dict[int, bytes], data: bytes, *, moved: bool = True, pool_hash: int = HASH,
         lib_hashes: dict[int, int] | None = None, er_lock: bool = False) -> Drive:
    x = Drive(syms, disk, pool_hash, {0: HASH} if lib_hashes is None else lib_hashes)
    x.image = bytearray(OFF + len(data) + 0x20000)
    x.image[OFF:OFF + len(data)] = data
    d = bytearray(0x1000)
    struct.pack_into("<II", d, 0, C.POOL_MAGIC, 1)
    struct.pack_into("<IIII", d, 8, C.POOL_DDR + OFF, FRAMES, 48000, FMT)
    struct.pack_into("<I", d, LIBID_OFFSET, 0x1234567)    # slot 0 came from the library
    d[2056:2063] = b"PEAKSXX"
    x.u.mem_write(C.MIRROR, bytes(d))
    x.w32("smp_dir_ok", 1)
    x.w32("smp_booted", 2)
    x.w32("dm_bits", 0x3F if moved else 0x3F & ~DM_BLB)
    x.w32("smp_lib_state", 2)
    x.w32("smp_er_lock", 1 if er_lock else 0)
    return x


def passes(x: Drive, until, most: int = 1200) -> int:
    for n in range(most):
        if until():
            return n
        x.call("smp_boot")
    return most


def analyse(x: Drive) -> dict:
    p0 = x.pool_reads
    assert x.call("smp_analyse", 0) >= 0, "smp_analyse refused"
    passes(x, lambda: x.r32("an_state") != 1, 3000)
    hires = bytes(x.u.mem_read(A.HIRES, A.HIRES_W))
    ons = {}
    for most in (1, 2, 7, 16, 64, 128):
        x.call("smp_onsets", OUT_BUF, most)
        c = x.u.reg_read(C.UC_M68K_REG_D0)
        ons[most] = list(struct.unpack(f">{c}I", x.u.mem_read(OUT_BUF, 4 * c))) if 0 < c <= 128 else []
    ovw = bytes(x.u.mem_read(C.MIRROR + 0x1000, 100))
    return {"state": x.r32("an_state"), "hires": hashlib.sha256(hires).hexdigest()[:16], "ons": ons,
            "ovw": ovw.hex(), "frame_reads": x.pool_reads - p0}


def record(disk: dict[int, bytes], b: int) -> bytes:
    s = PK_AT + 1 + SECTORS * b
    return b"".join(disk.get(s + i, bytes(512)) for i in range(SECTORS))


def make(h: int, nbytes: int, fmt: int, ons: list[int], hires: bytes, version: int = 1) -> bytes:
    r = bytearray(1536)
    r[0:4] = b"DN2Y"
    struct.pack_into("<HHIIIHH", r, 4, version, SECTORS, h, nbytes, fmt, len(ons), 0)
    for j, v in enumerate(ons):
        struct.pack_into("<H", r, 132 + 2 * j, v)
    r[512:1536] = hires
    struct.pack_into("<I", r, 24, zlib.crc32(bytes(r)))
    return bytes(r)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("syms")
    ap.add_argument("--out")
    a = ap.parse_args()
    syms = json.loads(pathlib.Path(a.syms).read_text())
    data = A.burst(random.Random(9), FRAMES, 1)
    home = (HASH >> 1) % BUCKETS
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, why: str) -> None:
        results.append((name, bool(ok), why))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {why}", flush=True)

    def in_range(x: Drive) -> bool:
        """every write the store's (inside the range), or the boot's own inserts' move mark (DN2M, written once when
        the model +Drive has none: not this file's)"""
        return all((PK_AT <= s and s + n // 512 <= PK_END) or (s, n) == (INS_MARK, 512) for s, n in x.writes)

    def pk_writes(x: Drive) -> list[tuple[int, int]]:
        return [(s, n) for s, n in x.writes if PK_AT <= s < PK_END]

    def same(r: dict) -> bool:
        return all(r[k] == ref[k] for k in ("state", "hires", "ons", "ovw"))

    def ready(x: Drive) -> int:
        return passes(x, lambda: x.r32("smp_pk_state") != 1 and x.r32("smp_pk_state") != 0, 1500)

    # the reference: a store that never answers (foreign header), the analysis as before 2.1
    disk: dict[int, bytes] = {PK_AT: b"XXXX" + bytes(508)}
    x = boot(syms, disk, data)
    ready(x)
    ref = analyse(x)
    check("foreign", x.r32("smp_pk_state") == 0xFFFFFFFF and not pk_writes(x) and in_range(x) and ref["frame_reads"] > 0,
          f"store state {x.r32('smp_pk_state'):#x}, writes in the range {pk_writes(x)}, the analysis read the frames")

    disk = {}
    x = boot(syms, disk, data, moved=False)
    passes(x, lambda: False, 30)
    r = analyse(x)
    check("never-moved", not pk_writes(x) and in_range(x) and x.pk_reads == 0 and same(r),
          f"writes in the range {len(pk_writes(x))}, store reads {x.pk_reads}, analysis as the reference: {same(r)}")

    disk = {}
    x = boot(syms, disk, data, er_lock=True)
    passes(x, lambda: False, 30)
    r = analyse(x)
    check("erase-lock", not x.writes and same(r), f"writes {x.writes}, analysis as the reference: {same(r)}")

    disk = {}
    x = boot(syms, disk, data)
    n = ready(x)
    first = analyse(x)
    rec = record(disk, home)
    crc_ok = struct.unpack_from("<I", rec, 24)[0] == zlib.crc32(rec[:24] + bytes(4) + rec[28:])
    hdr = disk.get(PK_AT, b"")
    check("first", same(first) and [w[0] for w in pk_writes(x)] == [PK_AT, PK_AT + 1 + 3 * home] and in_range(x)
          and rec[:4] == b"DN2Y" and crc_ok and hdr[:4] == b"DN2Y" and x.r32("smp_pk_puts") == 1,
          f"directory in {n} passes; writes in the range {[(hex(s), b) for s, b in pk_writes(x)]}; record CRC zlib's: "
          f"{crc_ok}; analysis as the reference: {same(first)}")
    good = rec

    x = boot(syms, disk, data)
    ready(x)
    second = analyse(x)
    ok2 = second["hires"] == ref["hires"] and second["ons"] == ref["ons"] and second["state"] == 2
    check("second", ok2 and second["frame_reads"] == 0 and not pk_writes(x) and in_range(x)
          and x.r32("smp_pk_hits") == 1,
          f"frames read {second['frame_reads']}, writes in the range {len(pk_writes(x))}, waveform and transients "
          f"1..128 as the reference: {ok2}")

    s = PK_AT + 1 + 3 * home + 2
    disk[s] = bytes([disk[s][0] ^ 1]) + disk[s][1:]
    x = boot(syms, disk, data)
    ready(x)
    torn = analyse(x)
    check("torn", same(torn) and torn["frame_reads"] > 0 and record(disk, home) == good and in_range(x),
          f"analysis as the reference: {same(torn)}; the record written again, as first's: "
          f"{record(disk, home) == good}")

    hires = bytes(range(256)) * 4
    other = make(HASH, 2 * FRAMES + 2, FMT, [0, 5], hires)
    for i in range(3):
        disk[PK_AT + 1 + 3 * home + i] = other[512 * i:512 * i + 512]
    x = boot(syms, disk, data)
    ready(x)
    r = analyse(x)
    nxt = (home + 1) % BUCKETS
    check("other-key", same(r) and r["frame_reads"] > 0 and record(disk, home) == other and record(disk, nxt) == good
          and in_range(x),
          f"analysis as the reference: {same(r)}; the other's kept, the slot's in the next bucket: "
          f"{record(disk, nxt) == good}")

    for label, rec2 in (("version 2", make(HASH, 2 * FRAMES, FMT, [0, 9, 9], hires, version=2)),
                        ("not rising", make(HASH, 2 * FRAMES, FMT, [0, 9, 3], hires))):
        d2 = {k: v for k, v in disk.items()}
        for b in (home, nxt):
            for i in range(3):
                d2[PK_AT + 1 + 3 * b + i] = rec2[512 * i:512 * i + 512]
        x = boot(syms, d2, data)
        ready(x)
        r = analyse(x)
        check(f"bad-fields ({label})", same(r) and r["frame_reads"] > 0 and x.r32("smp_pk_hits") == 0 and in_range(x),
              f"the record not used, the analysis made: {same(r)}")

    stale = make(0x77777777, 1000, FMT, [0], hires)
    sb = (0x77777777 >> 1) % BUCKETS
    for i in range(3):
        disk[PK_AT + 1 + 3 * sb + i] = stale[512 * i:512 * i + 512]
    x = boot(syms, disk, data)
    ready(x)
    passes(x, lambda: x.r32("smp_pk_sweeps") > 0, 400)
    erased = disk.get(PK_AT + 1 + 3 * sb) == bytes(512)
    check("sweep", erased and record(disk, nxt) == good and in_range(x) and x.r32("smp_pk_swept") >= 1,
          f"the stale record erased: {erased}; the slot's kept: {record(disk, nxt) == good}; "
          f"swept {x.r32('smp_pk_swept')}")

    ok = all(r[1] for r in results)
    if a.out:
        pathlib.Path(a.out).write_text(json.dumps([{"case": n, "ok": o, "why": w} for n, o, w in results], indent=1))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
