"""ColdFire lamps (layer B, worktrees/room211/cf-pool-plan.md 2.B): a lamp entry of kind 3, one relocatable ColdFire module.

The reference csrc/sampler/lamps.c's kind 3 mirrors (as dnfw.waverider.lamp is for kinds 1 and 2). A module is C built
with cbuild's flags (dnfw.patch.cbuild), linked at LINK, a place no base address has, so that every word holding an
address of its own is told apart from one holding a base address by its value alone. Stage B1 (main, 2026-12-27):
keyed modules only, linked against this build's C chunk symbols, refused whole by another build; ABI imports come
with the ColdFire ABI (docs/design/system/cf-pool.md). Its record (all header words little-endian, as the rest of the
lamp file; the image big-endian, as the ColdFire runs it):

   0  'WCFM'                       4  version (u16) 1, header bytes (u16) 36
   8  LINK                         12 image bytes (code, rodata, data; a multiple of 4)
   16 bss bytes (a multiple of 4)   20 relocations R                24 hooks H (1..HOOKS_MAX)
   28 the CF base key it was linked against (keyed: the base's own key, an exact match; 0: an ABI module, refused
      until the ColdFire ABI exists)
   32 its constant bytes C (even, at most the image's): [0, C) of the image, its code and constants, is never written once
      moved (docs/design/system/cf-pool.md; the RAM guard holds it: cfmods.c cf_mod_at / cf_mod_cend list each module's span)
   36 H hooks, 8 bytes each: hook id (u16), 0 (u16), the entry's offset in the image (u32: even, inside the image)
   then the image, then R relocations (u32 each): the offset of a big-endian 32-bit word of the image that holds
      LINK + an offset inside the module (image + bss, its end included); rising, at least 4 apart (no byte two relocations change), even
   Exactly 36 + 8 H + image + 4 R bytes.

Loading (load): first fit in the pool (POOL_BYTES, 512 KB: main, 2026-12-27) on ALIGN bytes; the image copied, the bss
zeroed, the move (place - LINK) added to every relocated word; then (lamps.c: the cache maintenance) the hooks' words
are written, last. Refused (the module alone, its hooks stay at their stubs): a record that does not check (W_CF),
another base's key (W_CF_KEY), no room left in the pool (W_CF_ROOM: its own status, the Lamps page shows it; also a
full chain, CHAIN_MAX), a hook another module took already (W_CF_DUP; a SHARED hook never is: it goes on the chain).
"""
from __future__ import annotations

import dataclasses
import json
import pathlib
import struct
import zlib

from . import pages

MAGIC = 0x4D464357                          # "WCFM" read little-endian
VERSION = 1
HDR = 36
HOOK = 8
LINK = 0x10000000                           # no base address lies here (the DN2's RAM is 0x40000000.., its flash 0x0..)
ALIGN = 16                                  # a module's place: a cache line
# the pool: pages.CF_POOL, 512 KB after the cold half (layer A, claude/cfcold; sized from the lamps' measured C,
# docs/design/system/cf-lamps-migration.md)
POOL = pages.CF_POOL
POOL_BYTES = pages.CF_POOL_BYTES
HOOKS_MAX = 128                             # a module's hooks at most (2.2.0, POOL22: a lamp's whole page code, one hook a
                                            # routine the base calls)
MODS_MAX = 32                               # modules in the pool at most (cfmods.c cf_mod_at, cf_mod_cend)
RELOC_MAX = 8192                            # a module's relocations at most (a check, as the DSP's)
KIND_CF = 3                                 # the lamp entry's kind (lamps.c KIND_CF)
W_CF, W_CF_KEY, W_CF_ROOM, W_CF_DUP = 10, 11, 12, 13   # lamps.c's reasons (after lamp.W_IMPORT 9)
WHY_TEXT = {W_CF: "ColdFire module record", W_CF_KEY: "ColdFire module of another build",
            W_CF_ROOM: "no room in the ColdFire pool", W_CF_DUP: "ColdFire hook of an earlier module"}
# the hooks (cfmods.c cf_hook): one word each, at the stub (returns 0) until a module takes it. Ids below HOOK_FIXED are
# named here; from HOOK_FIXED on, one id per routine a lamp's module carries that the base calls (dnfw.waverider.cfparts:
# the base calls it through a trampoline of 8 bytes, `move.l cf_hook+4*id,%a0; jmp (%a0)`, so its arguments and result
# pass untouched and an absent lamp answers 0, the stub's)
HOOK_PROBE = 0                              # LAMPS STATUS op 5 calls it (the test module's; the DN2's cache check)
HOOK_WIDE_TEXT = 1                          # (2.2, Voyce) a wide machine's value texts (csrc/rift/page.c wide_formats)
HOOK_CMP3 = 2                               # (2.2.0) CMP3's pages, its words (csrc/cmp3/cmp3.c cmp3_hook; dnfw.cmp3.cfmod)
# (2.2, THRU) every frame, in the audio interrupt (rectrig.c ms_frame_end, after stock's copy and MUTE SRC's fade): (the
# frame, 0, 0, 0); its module may change the frame's note bits and voices' LEVEL and sends. One taker (not SHARED). The
# exception of docs/design/system/cf-pool.md 2: its cost is measured per lamp (scripts/thru_cf_cost.py)
HOOK_FRAME = 3
HOOK_FIXED = 16
# (2.2.0, POOL22) shared hooks: several modules may take one (each lamp its own value texts). Each module that takes one is
# put on the chain, in load order (cfmods.c cf_chain_*); the base asks it through cf_ask(id, a, b, c, d): each taker in
# turn, the first answer that is not 0 wins, 0 when none answers. A shared id is below 32 (CF_HOOK_SHARED, a bit mask).
SHARED = frozenset({HOOK_WIDE_TEXT})
CHAIN_MAX = 32                              # takers of shared hooks at most, all hooks together (cfmods.c CF_CHAIN_MAX)


def _hook_n() -> int:
    from . import cfparts
    return -(-(HOOK_FIXED + len(cfparts.moved_hooks())) // 16) * 16


HOOK_N = _hook_n()
PROBE_SRC = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "cfmods" / "probe.c"
SPEC = pathlib.Path(__file__).resolve().parents[1] / "mods" / "waverider_code.json"


@dataclasses.dataclass(frozen=True)
class Module:
    image: bytes
    bss: int
    relocs: tuple[int, ...]
    hooks: tuple[tuple[int, int], ...]      # (hook id, entry offset)
    key: int
    const: int = 0                          # [0, const) of the image: code and constants, never written once moved


def pack(m: Module) -> bytes:
    hooks = b"".join(struct.pack("<HHI", h, 0, off) for h, off in m.hooks)
    head = struct.pack("<IHHIIIIIII", MAGIC, VERSION, HDR, LINK, len(m.image), m.bss, len(m.relocs), len(m.hooks), m.key,
                       m.const)
    return head + hooks + m.image + b"".join(struct.pack("<I", r) for r in m.relocs)


def _relocs_ok(img: bytes, rs: tuple[int, ...], n: int, bss: int) -> bool:
    last = None
    for x in rs:
        if x % 2 or x + 4 > n or (last is not None and x < last + 4):
            return False
        if not LINK <= struct.unpack_from(">I", img, x)[0] <= LINK + n + bss:   # (one past its end: a C pointer may be)
            return False
        last = x
    return True


def check(r: bytes, key: int, hook_n: int) -> tuple[int, Module | None]:
    """record R against this base (its CF base key KEY, HOOK_N hooks in its table) -> (0, the module) or (why, None)"""
    if len(r) < HDR:
        return W_CF, None
    magic, ver, hdr, link, n, bss, nr, nh, k, const = struct.unpack_from("<IHHIIIIIII", r, 0)
    if (magic, ver, hdr, link) != (MAGIC, VERSION, HDR, LINK) or n == 0 or n % 4 or bss % 4 or nr > RELOC_MAX \
            or const % 2 or const > n \
            or not 1 <= nh <= HOOKS_MAX or len(r) != HDR + HOOK * nh + n + 4 * nr:
        return W_CF, None
    if k == 0 or k != key:
        return W_CF_KEY, None
    hooks = [struct.unpack_from("<HHI", r, HDR + HOOK * j) for j in range(nh)]
    if any(h >= hook_n or z or o % 2 or o >= n for h, z, o in hooks) or len({h for h, _z, _o in hooks}) != nh:
        return W_CF, None
    img = r[HDR + HOOK * nh:HDR + HOOK * nh + n]
    rs = struct.unpack_from(f"<{nr}I", r, HDR + HOOK * nh + n)
    if not _relocs_ok(img, rs, n, bss):
        return W_CF, None
    return 0, Module(img, bss, tuple(rs), tuple((h, o) for h, _z, o in hooks), k, const)


def first_fit(taken: list[tuple[int, int]], nbytes: int, pool: tuple[int, int]) -> int | None:
    """the lowest address in POOL [lo, hi), on ALIGN, where NBYTES fit beside TAKEN ([lo, hi) addresses)"""
    lo, hi = pool
    for c in sorted({lo, *(-(-e // ALIGN) * ALIGN for _s, e in taken)}):
        if lo <= c and c + nbytes <= hi and not any(c < e and c + nbytes > s for s, e in taken):
            return c
    return None


def placed(m: Module, place: int) -> bytes:
    """the module's bytes at PLACE: its image moved there, then its bss as zeros"""
    out = bytearray(m.image)
    for x in m.relocs:
        v = struct.unpack_from(">I", out, x)[0]
        struct.pack_into(">I", out, x, (v + place - LINK) & 0xFFFFFFFF)
    return bytes(out) + bytes(m.bss)


def span(m: Module) -> int:
    return -(-(len(m.image) + m.bss) // ALIGN) * ALIGN


def shared_n(m: Module) -> int:
    """the module's hooks that go on the chain (SHARED)"""
    return sum(h in SHARED for h, _o in m.hooks)


def dup(m: Module, table: dict[int, int]) -> bool:
    """a hook of M that is no shared one and an earlier module took (W_CF_DUP)"""
    return any(h in table for h, _o in m.hooks if h not in SHARED)


def rec_id(r: bytes) -> tuple[int, int]:
    """(2.2.0, POOL22) a record's identity for cf_same: its length and CRC-32"""
    return len(r), zlib.crc32(r)


def same(r: bytes, recs: list[tuple[int, int]]) -> bool:
    """(cfmods.c cf_same) R is a record already in, byte for byte (RECS: the modules in, rec_id each): its lamp is taken
    with nothing more of the pool (RIFT's page, one module in every RIFT lamp)"""
    return len(r) >= HDR and struct.unpack_from("<I", r)[0] == MAGIC and rec_id(r) in recs


def take(m: Module, at: int, table: dict[int, int], chain: list[tuple[int, int]]) -> None:
    """M's hooks at AT written: a shared one appended to CHAIN (id, entry), every other one into TABLE"""
    for h, o in m.hooks:
        if h in SHARED:
            chain.append((h, at + o))
        else:
            table[h] = at + o


def ask(chain: list[tuple[int, int]], h: int) -> list[int]:
    """cfmods.c cf_ask's order: the entries of shared hook H, the first taken first"""
    return [e for i, e in chain if i == h]


def load(records: list[bytes], key: int, hook_n: int, pool: tuple[int, int],
         chain: list[tuple[int, int]] | None = None) -> tuple[list[int], dict[int, int], dict]:
    """power-on: each record in order -> (each one's why, 0 in), the hooks written (id -> entry address), and the pool's
    bytes (address -> the module's bytes there); CHAIN (when given) gets the shared hooks' takers (id, entry), in order"""
    whys, table, mem, taken, recs = [], {}, {}, [], []
    chain = [] if chain is None else chain
    for r in records:
        if same(r, recs):                   # (2.2.0) in already: taken, nothing loaded
            whys.append(0)
            continue
        why, m = check(r, key, hook_n)
        if not why and dup(m, table):
            why = W_CF_DUP
        at = None if why else first_fit(taken, span(m), pool)
        if not why and (at is None or len(taken) >= MODS_MAX or len(chain) + shared_n(m) > CHAIN_MAX):
            why = W_CF_ROOM
        whys.append(why)
        if why:
            continue
        taken.append((at, at + span(m)))
        recs.append(rec_id(r))
        mem[at] = placed(m, at)
        take(m, at, table, chain)
    return whys, table, mem


def relocations(img_a: bytes, img_b: bytes, delta: int) -> list[int]:
    """the module's relocations from two links of the same sources, at LINK (IMG_A) and LINK + DELTA (IMG_B): each word
    that differs by exactly DELTA. Any other difference (a 16-bit absolute address of its own, for one) raises ValueError:
    a module holds its own addresses only as 32-bit words"""
    if len(img_a) != len(img_b) or len(img_a) % 2 or delta % 0x10000:
        raise ValueError("two links of one module: equal sizes, DELTA a multiple of 0x10000")
    out, x = [], 0
    while x < len(img_a):
        if img_a[x:x + 2] == img_b[x:x + 2]:
            x += 2
            continue
        a, b = (struct.unpack_from(">I", i, x)[0] if x + 4 <= len(i) else None for i in (img_a, img_b))
        if a is None or b is None or (b - a) & 0xFFFFFFFF != delta or not LINK <= a:
            raise ValueError(f"offset {x:#x}: the two links differ, but not by one 32-bit address of the module")
        out.append(x)
        x += 4
    return out


def base_key(spec: dict | None = None) -> int:
    """this build's CF base key (cfmods.c cf_base_key): one CRC-32 over the code and constants of both halves of the C
    link, the resident [c_load, c_rodata_end) (the test channel's identity range, csrc/devtest/devtest.c id_step) then
    the cold [c_cold_load, c_cold_rodata_end) (a keyed module calls and reads either); 0 is taken as 1"""
    spec = spec or json.loads(SPEC.read_text())
    lay = spec["layout"]
    key = 0
    for chunk, lo, hi in (("c_chunk", "c_load", "c_rodata_end"), ("c_cold_chunk", "c_cold_load", "c_cold_rodata_end")):
        if spec[chunk]["load"] != lay[lo]:
            raise ValueError(f"the {chunk} does not start at {lo}")
        key = zlib.crc32(bytes.fromhex(spec[chunk]["code"])[:lay[hi] - lay[lo]], key)
    return key or 1


def build(sources: list, hooks: dict[int, str], key: int, defines: dict | None = None,
          base_symbols: dict[str, int] | None = None, include: list | None = None,
          cflags: tuple[str, ...] = ()) -> tuple[Module, object]:
    """a module of SOURCES (cbuild's flags), its hooks {hook id: entry symbol}, for the base of KEY -> (the module, its
    link at LINK). Linked twice (LINK, LINK + 0x10000): the words that differ by the move are its relocations; the
    R_68K_32 list of the link (cbuild's, outside .text) must be among them. BASE_SYMBOLS: the base's C link's symbols the
    sources call or read (a keyed module: their addresses, which the key ties the module to); never moved. INCLUDE,
    CFLAGS: cbuild's (dnfw.waverider.cfparts: the base's wr_gen.h, no sibling calls)"""
    from ..patch import cbuild
    entries = sorted(set(hooks.values()))
    kw = dict(entries=entries, defines=defines, base_symbols=base_symbols, include=list(include or ()), cflags=cflags)
    a = cbuild.build(list(sources), base=LINK, **kw)
    b = cbuild.build(list(sources), base=LINK + 0x10000, **kw)
    if a.bss != b.bss or len(a.image) % 4:
        raise ValueError("the two links differ in size")
    rs = relocations(a.image, b.image, 0x10000)
    end = LINK + len(a.image) + a.bss            # (a site holding a base address is no relocation: never moved)
    missed = sorted(x for x in set(x - LINK for x in a.abs32) - set(rs)
                    if LINK <= struct.unpack_from(">I", a.image, x)[0] <= end)
    if missed:
        raise ValueError(f"R_68K_32 sites the two links do not move: {[hex(x) for x in missed]}")
    const = min(len(a.image), (a["__rodata_end"] - LINK + 1) & ~1)   # (even: a string may end the constants on an
    m = Module(a.image, a.bss, tuple(rs), tuple((h, a[s] - LINK) for h, s in sorted(hooks.items())), key,   # odd byte)
               const)
    return m, a


def probe_module(key: int) -> tuple[Module, object]:
    """the test module (csrc/cfmods/probe.c): HOOK_PROBE"""
    return build([PROBE_SRC], {HOOK_PROBE: "cf_probe"}, key)


def probe_want(a: int, b: int, calls: int) -> int:
    """probe.c's answer to its CALLS-th call (1, 2, ...) with A, B"""
    return ((a * 3 + b) ^ 0x5A5A0000 ^ calls) & 0xFFFFFFFF
