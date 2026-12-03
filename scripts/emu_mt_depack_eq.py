"""scripts/mt_slot.py's depacker against stage 1's own (csrc/multitone/depack.S), run as ColdFire code in unicorn.

    (in the dn2mk2-bench container)  python scripts/emu_mt_depack_eq.py FIRMWARE.syx [FIRMWARE.syx ...] [--fuzz N]

Format v2 (docs/design/multitone/multiboot.md, "Stage 1 speed, round 2") moves the MAIN OS's unpacking from stage 1 to the
Mac and the page, so their depacker must give what stage 1's gave: the same output and the same refusals. For each
file: section 3's real stream with the output bound at its length, one less and one more; then section 8's stream
(when it is aPLib) mutated N times (default 400: a byte changed, a cut, a byte added, random tails, bounds of 0 and
the length - 1) and the same through both. Each pair must be equal: the return value (the length, or 0 / None) and,
when it succeeds, every output byte. mt1_depack's address comes from src/dnfw/mods/multitone_code.json. The page's
twin (site/wishes-multitone.js depack) is compared with this one by scripts/web_mt_check.mjs. Prints PASS/FAIL.
"""

from __future__ import annotations

import json
import pathlib
import random
import struct
import sys

from unicorn import UC_ARCH_M68K, UC_MODE_BIG_ENDIAN, Uc
from unicorn.m68k_const import UC_CPU_M68K_CFV4E, UC_M68K_REG_A7, UC_M68K_REG_D0, UC_M68K_REG_PC

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

KLOAD = 0x47F00000
IN_AT, OUT_AT, STACK, RET = 0x10000000, 0x20000000, 0x30010000, 0x30018000


class Cf:
    """the kernel chunk mapped as stage 1 has it; call() runs mt1_depack on a stream"""

    def __init__(self) -> None:
        spec = json.loads((HERE.parent / "src/dnfw/mods/multitone_code.json").read_text())
        self.fn = spec["symbols"]["mt1_depack"]
        self.uc = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
        self.uc.ctl_set_cpu_model(UC_CPU_M68K_CFV4E)
        code = bytes.fromhex(spec["code"])
        self.uc.mem_map(KLOAD, 0x10000)
        self.uc.mem_write(KLOAD, code)
        self.uc.mem_map(IN_AT, 0x00800000)
        self.uc.mem_map(OUT_AT, 0x00800000)
        self.uc.mem_map(STACK - 0x10000, 0x20000)
        self.uc.mem_write(RET, b"\x4e\x71")             # (the return lands here; emu_start stops at it)

    def call(self, stream: bytes, out_max: int) -> int:
        assert len(stream) + 16 < 0x00800000 and out_max <= 0x00800000
        self.uc.mem_write(IN_AT, stream)
        sp = STACK - 32
        self.uc.mem_write(sp, struct.pack(">5I", RET, IN_AT, len(stream), OUT_AT, out_max))
        self.uc.reg_write(UC_M68K_REG_A7, sp)
        self.uc.reg_write(UC_M68K_REG_PC, self.fn)
        self.uc.emu_start(self.fn, RET)
        return self.uc.reg_read(UC_M68K_REG_D0)

    def out(self, n: int) -> bytes:
        return bytes(self.uc.mem_read(OUT_AT, n))


def same(cf: Cf, stream: bytes, out_max: int) -> tuple[bool, str]:
    import mt_slot
    py = mt_slot.depack(stream, out_max)
    n = cf.call(stream, out_max)
    if py is None:
        return n == 0, f"python refused, ColdFire {n}"
    if n != len(py):
        return False, f"python {len(py)}, ColdFire {n}"
    return cf.out(n) == py, f"{n} B"


def mutants(s: bytes, n: int, rng: random.Random):
    for _ in range(n):
        k = rng.randrange(6)
        b = bytearray(s)
        if k == 0:
            b[rng.randrange(len(b))] ^= 1 << rng.randrange(8)
        elif k == 1:
            del b[rng.randrange(len(b)):]
        elif k == 2:
            b.insert(rng.randrange(len(b)), rng.randrange(256))
        elif k == 3:
            at = rng.randrange(len(b))
            b[at:] = bytes(rng.randrange(256) for _ in range(min(64, len(b) - at)))
        elif k == 4:
            b[rng.randrange(len(b))] = rng.randrange(256)
            b[rng.randrange(len(b))] = rng.randrange(256)
        else:
            b = bytearray(rng.randrange(256) for _ in range(rng.randrange(1, 300)))
        yield bytes(b)


def main(argv: list[str]) -> int:
    fuzz = 400
    if "--fuzz" in argv:
        i = argv.index("--fuzz")
        fuzz = int(argv[i + 1])
        argv = argv[:i] + argv[i + 2:]
    import mt_slot
    from dnfw.firmware.load import load
    cf = Cf()
    rng = random.Random(0x5EED)
    ok_all, cases = True, 0
    for f in map(pathlib.Path, argv):
        c = mt_slot.container(f)
        stream, _, _ = mt_slot.main_os(c)
        n = len(mt_slot.depack(stream, mt_slot.IMG_MAX))
        for bound in (n, n - 1, n + 1):
            ok, d = same(cf, stream, bound)
            cases += 1
            ok_all &= ok
            print(f"  {'PASS' if ok else 'FAIL'} {f.name} section 3, bound {bound:,}: {d}", flush=True)
        s8 = load(f.read_bytes()).container.find(8)
        body = s8.stored[8:8 + struct.unpack(">I", s8.stored[:4])[0]] if s8 else b""
        if not body or mt_slot.depack(body, 0x00800000) is None:
            print(f"  (section 8 of {f.name} is not one aPLib stream: no fuzz on it)")
            continue
        out8 = len(mt_slot.depack(body, 0x00800000))
        bad = 0
        for m in mutants(body, fuzz, rng):
            for bound in (out8, out8 - 1, 0, rng.randrange(out8)):
                ok, d = same(cf, m, bound)
                cases += 1
                if not ok:
                    bad += 1
                    if bad <= 5:
                        print(f"  FAIL a mutant of {len(m)} B, bound {bound}: {d}", flush=True)
        ok_all &= bad == 0
        print(f"  {'PASS' if bad == 0 else 'FAIL'} {f.name} section 8: {fuzz} mutants x 4 bounds, {bad} differ",
              flush=True)
    print(f"{cases} cases: {'PASS' if ok_all else 'FAIL'}")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
