"""The Digitakt II's own sample identity, run in the emulator: DT2 OS 1.17's file-hash routine called directly on
sample files built here (Multitone's sample identity standard, multitone spec/sample-identity.md).

    python scripts/dt2_sample_identity.py SECTION_3_MAIN_OS.bin [--json OUT]

SECTION_3_MAIN_OS.bin is DT2 1.17's MAIN OS, decompressed (it loads at 0x40000400). Never committed: Elektron's.

What runs as the DT2's code, unchanged: 0x4015b1e8 (hash a file by its record id: a = b = c = 0x43fa243a, the read
loop in 32 KiB pieces, the streaming update 0x4015acfc with its 1200-byte buffer, the final 0x4015a9b8 with its
tail switch, the `| 1`), and memcpy 0x40136388 inside it. What is stubbed (I/O and bookkeeping, no hashing):

    0x4015b92a  the record of an id       -> a zeroed 256-byte record in RAM
    0x401585ca  read(buf, len, cursor)    -> the next bytes of the file built here
    0x4012e1b6  eMMC read (hash table)    -> zeros
    0x4012e39c  eMMC write (hash table)   -> recorded: the word written for the id
    0x4015b0ee, 0x4015a6aa, 0x4015b868, 0x4015b846 (flush, journal, record put/release) -> return

The result is read twice: the word the routine stores at record +0x0C, and the word it puts in the hash table page.
Also called: 0x4015ae8e(data, len, initval) (the one-shot form) on the same bytes, with initval 0x43fa243a - 0xdeadbeef.

Prints one line a case: name, file bytes, the routine's hash, the one-shot's, and size = file bytes - 16 (the DT2's
size, 0x40158da4 / 0x401592ba). Writes nothing but --json.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

from unicorn import UC_ARCH_M68K, UC_HOOK_CODE, UC_MODE_BIG_ENDIAN, Uc, UcError
from unicorn.m68k_const import (UC_CPU_M68K_CFV4E, UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_D3,
                                UC_M68K_REG_PC)

BASE = 0x40000400
RAM, RAM_SIZE = 0x40000000, 0x01000000
STACK = 0x40F00000
RECORD = 0x40E00000
DATA = 0x40C00000                       # the one-shot's input
SENTINEL = 0x40FFFF00
FILE_HASH, ONE_SHOT = 0x4015B1E8, 0x4015AE8E
STORE_HASH = 0x4015B2BC                 # move.l d3, $c(a2): the record's hash word
GET_RECORD, READ = 0x4015B92A, 0x401585CA
EMMC_READ, EMMC_WRITE = 0x4012E1B6, 0x4012E39C
NOOPS = (0x4015B0EE, 0x4015A6AA, 0x4015B868, 0x4015B846)
SEED = 0x43FA243A
MAX_STEPS = 400_000_000
ID = 0x1234


class Dt2:
    def __init__(self, main_os: bytes):
        uc = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        uc.ctl_set_cpu_model(UC_CPU_M68K_CFV4E)
        uc.mem_map(RAM, RAM_SIZE)
        uc.mem_write(BASE, main_os)
        self.uc, self.file, self.pos, self.table_word, self.stored = uc, b"", 0, None, None
        uc.hook_add(UC_HOOK_CODE, self._stub, begin=0x40000000, end=0x40400000)

    def _arg(self, k: int) -> int:
        sp = self.uc.reg_read(UC_M68K_REG_A7)
        return struct.unpack(">I", self.uc.mem_read(sp + 4 * k, 4))[0]

    def _ret(self, d0: int) -> None:
        uc = self.uc
        sp = uc.reg_read(UC_M68K_REG_A7)
        ret = struct.unpack(">I", uc.mem_read(sp, 4))[0]
        uc.reg_write(UC_M68K_REG_D0, d0 & 0xFFFFFFFF)
        uc.reg_write(UC_M68K_REG_A7, sp + 4)
        uc.reg_write(UC_M68K_REG_PC, ret)

    def _stub(self, uc, addr, size, _):
        if addr == GET_RECORD:
            self._ret(RECORD)
        elif addr == READ:
            buf, n = self._arg(1), self._arg(2)
            piece = self.file[self.pos:self.pos + n]
            self.pos += len(piece)
            uc.mem_write(buf, piece)
            self._ret(len(piece))
        elif addr == EMMC_READ:
            uc.mem_write(self._arg(3), bytes(self._arg(2)))
            self._ret(0)
        elif addr == EMMC_WRITE:
            buf = self._arg(3)
            self.table_word = struct.unpack(">I", uc.mem_read(buf + (ID & 0x1FFF) * 4, 4))[0]
            self._ret(0)
        elif addr in NOOPS:
            self._ret(0)
        elif addr == STORE_HASH:
            self.stored = uc.reg_read(UC_M68K_REG_D3)

    def _call(self, entry: int, args: tuple[int, ...]) -> int:
        uc = self.uc
        sp = STACK - 4 * (len(args) + 1)
        uc.mem_write(sp, struct.pack(f">{len(args) + 1}I", SENTINEL, *args))
        uc.reg_write(UC_M68K_REG_A7, sp)
        uc.emu_start(entry, SENTINEL, count=MAX_STEPS)
        if uc.reg_read(UC_M68K_REG_PC) != SENTINEL:
            raise RuntimeError(f"{entry:#x} did not return (pc {uc.reg_read(UC_M68K_REG_PC):#x})")
        return uc.reg_read(UC_M68K_REG_D0)

    def file_hash(self, data: bytes) -> int:
        self.uc.mem_write(RECORD, bytes(256))
        self.file, self.pos, self.table_word, self.stored = data, 0, None, None
        rc = self._call(FILE_HASH, (ID,))
        if rc != 0 or self.stored is None or self.stored != self.table_word:
            raise RuntimeError(f"file hash: rc {rc}, record {self.stored}, table {self.table_word}")
        rec = struct.unpack(">I", self.uc.mem_read(RECORD + 12, 4))[0]
        if rec != self.stored:
            raise RuntimeError("the record's word differs from d3")
        return rec

    def one_shot(self, data: bytes) -> int:
        self.uc.mem_write(DATA, data)
        return self._call(ONE_SHOT, (DATA, len(data), (SEED - 0xDEADBEEF) & 0xFFFFFFFF))


def sample_file(pcm_be: bytes, channels: int, loop_start=0, loop_end=0, loop_type=0x7F) -> bytes:
    """H64 as the DT2's recorder writes it (0x40153cfa..0x40153d36 in 1.17), the frames, 16 zero bytes"""
    h = struct.pack(">BBHIIIIB3x40x", 0, channels - 1, 0, len(pcm_be), 48000, loop_start, loop_end, loop_type)
    return h + pcm_be + bytes(16)


def pattern(n: int, seed: int) -> bytes:
    """the cases' bytes, the same in every language's tests: byte i = (i * 151 + seed) ^ (i >> 8), low 8 bits"""
    return bytes(((i * 151 + seed) ^ (i >> 8)) & 0xFF for i in range(n))


# name, channels, PCM bytes, the pattern's seed, loop (start, end, type); None = a raw message: 64 zero bytes, the
# PCM, 16 zero bytes (the routine never reads the header, so any length goes: the tail cases)
CASES = [("mono 1 frame", 1, 2, 1, (0, 0, 0x7F)),
         ("mono 1000 frames", 1, 2000, 2, (0, 0, 0x7F)),
         ("stereo 3 frames", 2, 12, 3, (0, 0, 0x7F)),
         ("stereo 4801 frames", 2, 19204, 4, (0, 0, 0x7F)),
         ("mono 0 frames", 1, 0, 5, (0, 0, 0x7F)),
         ("mono 16384 frames: one 32 KiB read + 80 B", 1, 32768, 6, (0, 0, 0x7F)),
         ("mono 16344 frames: the file is 32768 B", 1, 32688, 7, (0, 0, 0x7F)),
         ("stereo 50000 frames: 7 reads", 2, 200000, 8, (0, 0, 0x7F)),
         ("mono 100 frames, loop 10..90 forward", 1, 200, 9, (10, 90, 0)),
         ("mono 100 frames, loop 0..99 forward (elektroid)", 1, 200, 9, (0, 99, 0)),
         ("mono 100 frames, no loop", 1, 200, 9, (0, 0, 0x7F))] + \
        [(f"raw, PCM tail {k} B", 1, k, 10 + k, None) for k in range(14)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("main_os", type=pathlib.Path)
    ap.add_argument("--json", type=pathlib.Path)
    a = ap.parse_args()
    dt2 = Dt2(a.main_os.read_bytes())
    rows = []
    for name, ch, n, seed, loop in CASES:
        pcm = pattern(n, seed)
        data = (bytes(64) + pcm + bytes(16)) if loop is None else sample_file(pcm, ch, *(loop or ()))
        try:
            h, h1 = dt2.file_hash(data), dt2.one_shot(data)
        except (UcError, RuntimeError) as e:
            print(f"{name}: FAILED {e}")
            return 1
        rows.append(dict(name=name, channels=ch, pcm_bytes=n, seed=seed, loop=loop, file_bytes=len(data),
                         dt2_file_hash=h, dt2_one_shot=h1 | 1, size=len(data) - 16))
        print(f"{name:<52} {len(data):>7} B  file-hash {h:#010x}  one-shot|1 {h1 | 1:#010x}  size {len(data) - 16}")
    empty = dt2.one_shot(b"")
    print(f"the one-shot on 0 bytes: {empty:#010x} (lookup3 returns c unmixed: {SEED:#010x})")
    rows.append(dict(name="empty message (one-shot)", dt2_one_shot=empty))
    if a.json:
        a.json.write_text(json.dumps(rows, indent=1))
    same = all(r["dt2_file_hash"] == r["dt2_one_shot"] for r in rows if "dt2_file_hash" in r) and empty == SEED
    print(f"\n{len(rows) - 1} cases; the file routine and the one-shot agree on every case, and 0 bytes give c: {same}")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
