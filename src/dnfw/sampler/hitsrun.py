# SPDX-License-Identifier: AGPL-3.0-or-later
"""2.1.1: HITS' tables kept for the samples HITS plays (docs/design/sampling/stretch-capicola.md section 15).

Two areas of the dt2 unit (Layout.hits, Layout.hstore; 0: none, HITS plays as BEATS):
- L.hits (L2, may fall back to DDR, zeroed by the loader): the builder's job (hitsbuild.JOB_BYTES), AREA_WORDS, then the index:
  ENTRIES entries of E_WORDS (the sample's base, frames, format and a print of three of its words; the table's address and bytes;
  its last use, 0 for a free entry; 1 when built).
- L.hstore (DDR, STORE_BYTES, not zeroed): the tables. A new one goes in the first gap that holds it; with no gap (or no free entry)
  the least recently used table is dropped, and a later block tries again. Nothing is written outside the store: a table larger
  than the store is never built (its notes play BEATS).

`table` (each block of a HITS voice, after its output): the voice's word tab = its sample's table when it is built, else 0 (for its
next block: dnfw.sampler.hitsplay). A sample with none
gets the builder when it is free. The builder's step runs once a block (stretch.JOB['hran']), in the first HITS voice that finds it
busy; a new job takes that block's turn. A table is dropped only while the builder is free, so the one it builds stays.
"""

from __future__ import annotations

from ..perc.dsl import Prog
from . import hitsbuild as HB
from . import hitskeys as HK
from . import hitsseg as HS
from . import hitstab as HT
from . import program as P
from . import stretch as ST

STORE_BYTES = 1 << 20                           # (the 2.1.0 lamps leave 7.4 MB of lou.DDR_POOL, every lamp and fallback at once)
ENTRIES = 16
E_WORDS = ("base", "frames", "fmt", "print", "at", "bytes", "use", "built")
ESTRIDE = 4 * len(E_WORDS)
AREA_WORDS = ("clock", "lp", "ent", "prt", "jent", "need", "pick", "free")
INDEX_AT = HB.JOB_BYTES + 4 * len(AREA_WORDS)
VOICES = 16
# each voice's (dnfw.sampler.hitsplay, hitsgrain, hitsexp): its table (0 none) and the one its words were set for, its next hit, the
# grid's frame; the segment the grid is in (its hit, tail start and end, tail frames, tonal, grain samples and 1 / them, the grains'
# hop, their places' room, the peaks); the grains' share x, samples to the next grain, the random state, a block count, the
# grains' level make-up; the expander's gains (low, mid, high) and its filters' states (left: low z1 z2, high z1 z2; then right);
# the four grains' places (frames, float) and samples into them (-1: none); the last places grains started at, the block of each
GRAINS, RING = 4, 8
VOICE_WORDS = ("tab", "pt", "hk", "gu", "seg", "ts", "te", "tl", "tonal", "g", "ig", "hop", "top", "pk",
               "x", "x0", "nx", "rng", "bk", "mk", "gl", "gm", "gh",
               "lz1", "lz2", "hz1", "hz2", "rlz1", "rlz2", "rhz1", "rhz2",
               *(f"gp{k}" for k in range(GRAINS)), *(f"gf{k}" for k in range(GRAINS)),
               *(f"rp{k}" for k in range(RING)), *(f"rt{k}" for k in range(RING)), "rk",
               # HITS' share of the voice's output (0 .. 1: a turn of ALGO fades it) before and after this block, the expander's last block's gains
               "w0", "w", "pgl", "pgm", "pgh")
VOICE_LOG = 8                                   # 256 bytes a voice
assert 4 * len(VOICE_WORDS) <= 1 << VOICE_LOG
VOICE_AT = INDEX_AT + ENTRIES * ESTRIDE
AREA_BYTES = VOICE_AT + (VOICES << VOICE_LOG)


def where(L) -> HB.Where:
    return HB.Where(job=L.hits, fast=L.fast)


def _a(L, w: str) -> int:
    return L.hits + HB.JOB_BYTES + 4 * AREA_WORDS.index(w)


AREA_ALIGN, STORE_ALIGN = 6, 6                  # (a cache line)


def areas() -> list:
    """the dt2 unit's areas (dnfw.waverider.loader.unit_areas): 0 the job, the index and the voices' words, in L2 (DDR when L2 is
    full), zeroed by the loader; 1 the store, in the lamps' DDR pool, as it is (the index says what in it is a table)"""
    from ..waverider import reloc
    return [reloc.Area(reloc.A_L2, reloc.F_FALLBACK, AREA_ALIGN, AREA_BYTES),
            reloc.Area(reloc.A_DDR, reloc.F_NOZERO, STORE_ALIGN, STORE_BYTES)]


def areas_at() -> tuple[int, int]:
    """(L.hits, L.hstore) in a build: the two areas' link addresses, which the loader moves to their places"""
    from ..waverider import reloc
    return reloc.area_link(0), reloc.area_link(1)


def voice(p: Prog, L, i: int) -> None:
    """Ii = this voice's words (VOICE_WORDS). Clobbers R12, R13"""
    p.ld(13, L.C["t"])
    p.lsh(13, 13, VOICE_LOG)
    p.iconst(12, L.hits + VOICE_AT)
    p.iop(12, 12, "+", 13)
    p.seti(i, 12)


def vw(w: str) -> int:
    return VOICE_WORDS.index(w)


def _fresh_voice(p: Prog, L) -> None:
    """R0 = the table the voice's words are now for (pt); its player's words from the start (hitsplay.reset). I1 = the voice's words"""
    from . import hitsplay
    p.sti(vw("pt"), 1, 0)
    hitsplay.reset(p, L)


def _e(w: str) -> int:
    """word W of an entry, in words from it"""
    return E_WORDS.index(w)


def _walk(p: Prog, L, body, i: int = 1, cnt: int = 11) -> None:
    """BODY for each entry, Ii at it (BODY leaves Rcnt and Ii alone, and keeps nothing in R10 or R12). Clobbers R10, R12, Rcnt"""
    p.iconst(12, L.hits + INDEX_AT)
    p.seti(i, 12)

    def one():
        body()
        p.geti(12, i)
        p.iconst(10, ESTRIDE)
        p.iop(12, 12, "+", 10)
        p.seti(i, 12)
    p.loop_r(cnt, ENTRIES, one, one=cnt)


def _print(p: Prog, d: int) -> None:
    """Rd = the voice's sample's print: its words at 0, at frames / 4 and at frames / 2 - 1 (inside its frames in every format; frames
    >= 2). Clobbers R0, R1, R12, R13, I0"""
    P.v(p, 13, "base")
    p.seti(0, 13)
    p.ldi(d, 0, 0)
    P.v(p, 0, "frames")
    p.lsh(1, 0, -2)
    p.lsh(1, 1, 2)
    p.iop(13, 13, "+", 1)
    p.seti(0, 13)
    p.ldi(1, 0, 0)
    p.iop(d, d, "XOR", 1)
    P.v(p, 13, "base")
    p.lsh(1, 0, -1)
    p.lsh(1, 1, 2)
    p.iconst(12, 4)
    p.iop(1, 1, "-", 12)
    p.iop(13, 13, "+", 1)
    p.seti(0, 13)
    p.ldi(1, 0, 0)
    p.lsh(1, 1, 1)                               # (so that two equal words do not cancel)
    p.iop(d, d, "XOR", 1)


def _find(p: Prog, L) -> None:
    """ent = the entry (its address) of the voice's sample, 0 none; prt its print. Clobbers R0, R1, R8..R15, I0, I1"""
    _print(p, 14)
    p.st(_a(L, "prt"), 14)
    p.iconst(15, 0)

    def one():
        p.ldi(0, _e("use"), 1)

        def used():
            p.iconst(8, 0)
            for w in ("base", "frames", "fmt"):
                P.v(p, 9, w)
                p.ldi(10, _e(w), 1)
                p.iop(9, 9, "XOR", 10)
                p.iop(8, 8, "OR", 9)
            p.ldi(10, _e("print"), 1)
            p.iop(9, 14, "XOR", 10)
            p.iop(8, 8, "OR", 9)
            p.ifz(8, "EQ", lambda: p.geti(15, 1))
        p.ifz(0, "NE", used)
    _walk(p, L, one)
    p.st(_a(L, "ent"), 15)


def _need(p: Prog, L) -> None:
    """need = the bytes of the voice's sample's table (4 x hitsbuild.table_words). Clobbers R0, R1, R8..R10, R12, R13"""
    P.v(p, 8, "frames")
    HB.divide(p, 9, 8, HT.MS)
    p.lsh(10, 9, 3)                              # two words a millisecond
    P.v(p, 8, "frames")
    HB.divide(p, 9, 8, HT.MIN_GAP)
    p.iconst(12, 2)
    p.iop(9, 9, "+", 12)                         # cands_max
    p.iconst(12, 4 * (1 + HT.HIT_WORDS))
    p.mul_ssi(9, 9, 12)
    p.iop(10, 10, "+", 9)
    p.iconst(12, 4 * (HB.HEADER + HK.COUNTS_EXTRA))
    p.iop(10, 10, "+", 12)
    P.v(p, 8, "frames")
    p.lsh(8, 8, -6)                              # (hitskeys.STEP = 64)
    p.lsh(8, 8, 2)
    p.iop(10, 10, "+", 8)
    p.st(_a(L, "need"), 10)


def _drop_oldest(p: Prog, L) -> None:
    """the used entry of the least use: freed. Clobbers R0..R2, R11..R14, I1"""
    p.iconst(14, 0)                              # its address
    p.iconst(13, 0x7FFFFFFF)

    def one():
        p.ldi(0, _e("use"), 1)
        p.ifz(0, "NE", lambda: p.if_(0, "LT", 13, lambda: (p.ipass(13, 0), p.geti(14, 1)), kind="i"))
    _walk(p, L, one)

    def drop():
        p.seti(1, 14)
        p.iconst(0, 0)
        p.sti(_e("use"), 1, 0)
        p.sti(_e("built"), 1, 0)
    p.ifz(14, "NE", drop)


def _try(p: Prog, L) -> None:
    """pick = R8 when no table is picked yet and [R8, R8 + need) lies in the store and meets no used entry's table. Clobbers R0..R2,
    R9, R11..R13, I1"""
    p.ld(0, _a(L, "pick"))

    def look():
        p.ld(9, _a(L, "need"))
        p.iop(9, 8, "+", 9)
        p.iconst(12, L.hstore + STORE_BYTES - 4)     # (the store's end, + 4 below: in a build a literal there would be in
        p.iconst(13, 4)                               # no area's link window, dnfw.rift.genie.text_refs)
        p.iop(12, 12, "+", 13)

        def inside():
            p.iconst(13, 0)

            def one():
                p.ldi(0, _e("use"), 1)

                def used():
                    p.ldi(1, _e("at"), 1)
                    p.ldi(2, _e("bytes"), 1)
                    p.ipass(12, 1)
                    p.iop(2, 12, "+", 2)
                    p.if_(8, "LT", 2, lambda: p.if_(1, "LT", 9, lambda: p.iconst(13, 1), kind="i"), kind="i")
                p.ifz(0, "NE", used)
            _walk(p, L, one)
            p.ifz(13, "EQ", lambda: p.st(_a(L, "pick"), 8))
        p.if_(9, "LE", 12, inside, kind="i")
    p.ifz(0, "EQ", look)


def _claim(p: Prog, L) -> None:
    """a table for the voice's sample: a free entry and a gap, then its job; else the oldest table dropped (the next block tries
    again). Clobbers R0..R15, I0, I1, I3"""
    w = where(L)
    _need(p, L)
    p.iconst(0, 0)
    p.st(_a(L, "pick"), 0)
    p.st(_a(L, "free"), 0)
    p.iconst(14, 0)

    def free_one():
        p.ldi(0, _e("use"), 1)
        p.ifz(0, "EQ", lambda: p.geti(14, 1))
    _walk(p, L, free_one)
    p.st(_a(L, "free"), 14)
    p.iconst(8, L.hstore)
    _try(p, L)

    p.iconst(0, 0)
    p.st(_a(L, "lp"), 0)

    def each():
        p.ld(8, _a(L, "lp"))
        p.iconst(12, ESTRIDE)
        p.mul_ssi(8, 8, 12)
        p.iconst(12, L.hits + INDEX_AT)
        p.iop(12, 12, "+", 8)
        p.seti(0, 12)
        p.ldi(0, _e("use"), 0)

        def used():
            p.ldi(8, _e("at"), 0)
            p.ldi(9, _e("bytes"), 0)
            p.iop(8, 8, "+", 9)
            _try(p, L)
        p.ifz(0, "NE", used)
        p.ld(8, _a(L, "lp"))
        p.iconst(12, 1)
        p.iop(8, 8, "+", 12)
        p.st(_a(L, "lp"), 8)
    p.loop(w.j("jloop"), ENTRIES, each)               # (the builder is free: its loop word too)
    p.ld(9, _a(L, "need"))
    p.iconst(12, STORE_BYTES)

    def take():
        p.ld(10, _a(L, "free"))
        p.seti(1, 10)
        for wd in ("base", "frames", "fmt"):
            P.v(p, 0, wd)
            p.sti(_e(wd), 1, 0)
            p.st(w.j(wd), 0)
        p.ld(0, _a(L, "prt"))
        p.sti(_e("print"), 1, 0)
        p.ld(0, _a(L, "pick"))
        p.sti(_e("at"), 1, 0)
        p.st(w.j("table"), 0)
        p.ld(0, _a(L, "need"))
        p.sti(_e("bytes"), 1, 0)
        p.iconst(0, 0)
        p.sti(_e("built"), 1, 0)
        _use(p, L, 10)
        p.st(_a(L, "jent"), 10)
        HB.start(p, w)

    def placed_or_not():
        p.ld(0, _a(L, "pick"))
        p.ld(1, _a(L, "free"))
        p.ifz(0, "NE", lambda: p.ifz(1, "NE", take, lambda: _drop_oldest(p, L)), lambda: _drop_oldest(p, L))
    p.if_(9, "LE", 12, placed_or_not, kind="i")


def _use(p: Prog, L, e: int) -> None:
    """entry Re (its address) used now: its use the clock, one on. Clobbers R0, R8, R12, I0"""
    p.ld(8, _a(L, "clock"))
    p.iconst(12, 1)
    p.iop(8, 8, "+", 12)
    p.st(_a(L, "clock"), 8)
    p.seti(0, e)
    p.sti(_e("use"), 0, 8)


def _step(p: Prog, L) -> None:
    """the builder's step; at its end its entry built and the builder free. Clobbers every register, I0, I1, I3"""
    w = where(L)
    HS.block(p, w)
    p.ld(0, w.j("state"))
    p.iconst(12, HB.F_READY)

    def ready():
        p.ld(10, _a(L, "jent"))
        p.seti(1, 10)
        p.iconst(0, 1)
        p.sti(_e("built"), 1, 0)
        p.iconst(0, HB.F_IDLE)
        p.st(w.j("state"), 0)
    p.if_(0, "EQ", 12, ready, kind="i")


BASE_I = 5                                      # the area's base while the tables are kept and built (no one else's then)


def table(p: Prog, L) -> None:
    """R0 = the voice's sample's built table, else 0 (above): the area's words through I5 (BASE_I; Prog.based), so that its address
    is in the code once, not a relocation a word (the loader takes reloc.RELOC_MAX a unit). Clobbers every register, I0, I1, I3, I5"""
    p.iconst(12, L.hits)
    p.seti(BASE_I, 12)
    with p.based(L.hits, AREA_BYTES, BASE_I):
        _table(p, L)


def _table(p: Prog, L) -> None:
    w = where(L)
    _find(p, L)
    p.ld(10, _a(L, "ent"))
    p.ifz(10, "NE", lambda: _use(p, L, 10))
    p.ld(0, ST.JOB["hran"])

    def turn():
        p.iconst(0, 1)
        p.st(ST.JOB["hran"], 0)
        p.ld(0, w.j("state"))
        p.ld(10, _a(L, "ent"))
        p.ifz(0, "EQ", lambda: p.ifz(10, "EQ", lambda: _claim(p, L)), lambda: _step(p, L))
    p.ifz(0, "EQ", turn)
    p.ld(10, _a(L, "ent"))
    p.iconst(0, 0)

    def built():
        p.seti(1, 10)
        p.ldi(1, _e("built"), 1)
        p.ifz(1, "NE", lambda: p.ldi(0, _e("at"), 1))
    p.ifz(10, "NE", built)
    voice(p, L, 1)
    p.sti(vw("tab"), 1, 0)
    p.ldi(1, vw("pt"), 1)                       # (a new table, or none: the voice's HITS words start again)
    p.if_(0, "NE", 1, lambda: _fresh_voice(p, L), kind="i")
