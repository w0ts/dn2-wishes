"""Wishes' MTFW descriptor (the Multitone repository's spec/identity.md 3.4): what a Wishes build says it is.

Made at build time from Wishes' registry line (registry/firmwares.txt, line 3), the build's VERSION and the machine
types the build runs; passed to the C as MT_FW_DESC (dnfw.waverider.cpage), where csrc/wishes/stampw.c reads it
(the identity a project's stamp carries, the open list the checks use) and the conformance kit finds it.
"""
from __future__ import annotations

import pathlib

from . import identity as I
from . import registry as R

WISHES = 3
STOCK = 0                                       # STOK: stage 1's stock 1.12, the reference member
STOCK_VERSION = "1.12"
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
STOCK_TYPES = frozenset(range(5))               # FM TONE, WAVETONE, FM DRUM, SWARMER, MIDI (docs/design/machines/machine-types.md)
OLDEST = "0.1"                                  # the first Wishes whose projects this one opens


def registry() -> R.Registry:
    return R.load(HERE / "registry")


def version(text: str | None = None) -> str:
    """the build's version, VERSION's numbers (a suffix such as -lp7 is not part of the identity)"""
    raw = (text if text is not None else (ROOT / "VERSION").read_text(encoding="ascii")).strip()
    return raw.split("-", 1)[0]


def types_run() -> frozenset[int]:
    """stock's types, every type 5..TYPES_LAST this build has an engine for (a reserved type has none), and every fixed type one of
    our lamps fills (2026-12-19: a song with RIFT's machines was asked about as another firmware's). Declared means this build
    knows the machine, not that its lamp is in: the missing-lamp dialog says that (csrc/msel/lmiss.c)"""
    from ..engines.machines import FIXED_LAMP_TYPES
    from ..waverider import coldfire, dsp, syngenie
    run = STOCK_TYPES | FIXED_LAMP_TYPES | frozenset(t for t in coldfire.NEW_TYPES if t not in dsp.RESERVED_TYPES)
    lost = set(syngenie.TYPES) - run
    if lost:
        raise ValueError(f"machine types of the wishes lamp this build would not declare: {sorted(lost)}")
    return run


def declared(reg: R.Registry, number: int = None) -> tuple[I.DeclaredRange, ...]:
    """every +Drive range a member writes (Wishes by default): its own formats' and the formats its line implements"""
    number = WISHES if number is None else number
    line = reg.firmware(number)
    names = [m.id for m in reg.formats if m.owner == number] + list(line.formats)
    out = []
    for name in names:
        for r in reg.format(name).drive:
            out.append(I.DeclaredRange(r.lo.offset, r.hi.offset, r.lo.base, r.hi.base, name))
    return tuple(out)


def descriptor(text: str | None = None, run: frozenset[int] | None = None, date: str = "") -> I.Descriptor:
    reg = registry()
    line = reg.firmware(WISHES)
    v = I.pack_version(version(text))
    own = line.types[0]
    opens = (I.Opens("Elektron", "DN2", I.pack_version("1.0"), I.pack_version("1.12")),
             I.Opens(line.brand, line.name, I.pack_version(OLDEST), v))
    return I.Descriptor(I.Identity(WISHES, v, line.brand, line.name), own,
                        run if run is not None else types_run(), opens, declared(reg), date)


def stock_descriptor() -> I.Descriptor:
    """stage 1's stock 1.12 as a member (registry line 0, STOK; the plan's section 14: the reference implementation):
    Elektron . DN2 . 1.12, its own types 0..4 and only those run, its open list stock's own (Elektron . DN2 . 1.0 .
    1.12), the ranges of the kernel's formats it implements (MTRO, MTSL, MTWS, DN2W). Compiled into stage 1's kernel
    chunk as MT_FW_DESC (scripts/gen_multitone_code.py; csrc/multitone/s1member.c reads it)."""
    reg = registry()
    line = reg.firmware(STOCK)
    v = I.pack_version(STOCK_VERSION)
    opens = (I.Opens(line.brand, line.name, I.pack_version("1.0"), v),)
    return I.Descriptor(I.Identity(STOCK, v, line.brand, line.name), line.types[0], STOCK_TYPES, opens,
                        declared(reg, STOCK))


def c_initializer(d: I.Descriptor) -> str:
    """the descriptor's bytes as a C array initializer, for -DMT_FW_DESC=..."""
    return "{" + ",".join(str(b) for b in d.pack()) + "}"


# 2026-11-26, ERASE ALL MOD DATA (csrc/sampler/eraseall.c; the User's decision C13): every firmware's formats and
# sections = every registered +Drive range of every line but stock's, less Multitone's root, stamps and slots (the
# kernel's own MTRO, MTWS, MTSL: the firmwares themselves stay; REMOVE FIRMWARE takes one) and Wishes' move record
# (DN2V: ERASE MOD DATA never erases it either, dmove.h).
ERASE_KEEP = ("MTRO", "MTWS", "MTSL", "DN2V")
_BASES = {"": 0, "CEIL": 1, "END": 2}


def erase_all(reg: R.Registry | None = None) -> list[tuple[int, int, int, int]]:
    """the spans ERASE ALL MOD DATA erases: (lo base, lo offset, hi base, hi offset), hi EXCLUDED; a base is 0 (an
    absolute sector), 1 (the library ceiling) or 2 (the device's end, its last sector + 1 at offset 0)"""
    reg = reg or registry()
    kernel = [r for name in ERASE_KEEP[:3] for r in reg.format(name).drive]
    moves = list(reg.format(ERASE_KEEP[3]).drive)
    if any(r.lo.base or r.hi.base for r in kernel + moves):
        raise ValueError("a kept range relative to the ceiling or the end: ERASE ALL MOD DATA cannot subtract it")
    # the kernel's whole part (root, stamps, slots and the room between them), then the move record
    cut = [(min(r.lo.offset for r in kernel), max(r.hi.offset for r in kernel) + 1)]
    cut += [(r.lo.offset, r.hi.offset + 1) for r in moves]
    absolute: list[list[int]] = []
    other: list[tuple[int, int, int, int]] = []
    for f in reg.firmwares:
        if f.number == 0:
            continue
        for r in f.drive:
            if r.lo.base or r.hi.base:
                # relative to the ceiling or the end: every kept range must lie below it (they are all low today)
                if r.lo.base == "" and any(b > r.lo.offset for _, b in cut):
                    raise ValueError(f"line {f.id}: a relative range that a kept range reaches into")
                # END + n is the sector (sectors - 1 + n); CEIL + n is (ceiling + n): kept as an excluded end
                lo = (_BASES[r.lo.base], r.lo.offset - (1 if r.lo.base == "END" else 0))
                hi = (_BASES[r.hi.base], r.hi.offset + (0 if r.hi.base == "END" else 1))
                other.append((*lo, *hi))
                continue
            spans = [[r.lo.offset, r.hi.offset + 1]]
            for a, b in cut:
                nxt = []
                for s, e in spans:
                    if b <= s or e <= a:
                        nxt.append([s, e])
                        continue
                    if s < a:
                        nxt.append([s, a])
                    if b < e:
                        nxt.append([b, e])
                spans = nxt
            absolute += spans
    merged: list[list[int]] = []
    for s, e in sorted(absolute):
        if merged and merged[-1][1] == s:
            merged[-1][1] = e
        else:
            merged.append([s, e])
    return [(0, s, 0, e) for s, e in merged] + other


def erase_all_initializer(reg: R.Registry | None = None) -> str:
    """erase_all's spans as a C initializer of u32 words, 4 a span (negative offsets as two's complement)"""
    return "{" + ",".join(str(v & 0xFFFFFFFF) for span in erase_all(reg) for v in span) + "}"
