"""2.0 load on use (docs/design/dsp-load/plugins.md 10.3, the User's decisions of 2026-12-14): the DSP's L2 pool holds only
the genies the project's tracks and inserts use. The store is the library in DDR (every installed lamp's units, sent at
power-on); a unit is copied DDR -> L2 by MDMA1 when a slot needs it and leaves when nothing uses it. No genie runs from DDR.
A genie that does not fit is refused: its track stays silent (an insert passes dry) and POOL FULL shows. A genie a slot
plays is never evicted.

  who decides  the ColdFire (csrc/sampler/lou.c; `plan` here is its reference): the wanted set (the 16 tracks' machine
               genies, the insert slots' genies), unloads first, then loads in track order, first-fit over the pool's
               blocks; one request at a time
  the link     a request page in DDR (REQ_OFF), one `lou` word packet of 4 + 2 m words (csrc/sampler/link.c), sent
               INS_REPEAT times; the DSP acts on a seq once
  who copies   wr_ld (dnfw.waverider.loader), one step a block: the request checked, then op by op (LOAD: MDMA1, verify,
               relocate for the L2 place, patch, the cache steps, LIVE; UNLOAD: refused while a voice slot SOUNDS the genie
               (its type the genie's and not resting: `in_use`) or an insert record uses it, else every patched byte back,
               the cache steps, RETIRED one block, FREE)
  the answer   wr_ld's monitor page 1 (dnfw.waverider.loader PAGE1): DONE, TAKEN, LOADING, WHY, INUSE, LIVE, REFUSED

The request page (words, little-endian as the DSP reads them):
  0 REQ_MAGIC   1 seq (1.., never 0: the boot part zeroes it in the DSP's first block)   2 m ops (0..OPS_MAX)
  3 the sum of words 0..2 and the 2 m op words, plus SEED
  4 + 2 j  op j: kind << 24 | slot << 16 | unit k        5 + 2 j  LOAD: the L2 place (a DM byte address); UNLOAD: 0
"""
from __future__ import annotations

import dataclasses
import json

from ..filter2 import sides as _F2L
from ..sampler import machines as SM

REQ_MAGIC = 0x51524C57                      # "WLRQ" in memory
SEED = 0x4C4F5521                           # the request's sum starts here ("!UOL")
LOAD, UNLOAD = 1, 2
SLOTS = 32                                  # genies in the pool at once (a bit each in LIVE, LOADING, INUSE)
OPS_MAX = (SM.RX_WORDS - 4) // 2            # one packet: 60
HDR_WORDS = 4
PLACE_ALIGN = 0x100                         # a place in the pool: on 0x100 (MDMA1's 32-byte bursts inside it)
SPAN_ALIGN = 32                             # a unit's room: its code rounded up to MDMA1's bursts

# DDR, AREA bytes before READY's page (the library's own store is below the bank pages since 2026-12-20): the request page, the DSP's slots,
# its unit index. All in the pool's table room (dnfw.sampler.machines TABLE_ROOM), outside every table and READY's page
AREA = 8192                                 # (10.9: 4096 until the area pairs)
REQ_OFF = SM.TABLE_READY - AREA             # pool-relative
REQ_BYTES = 512
STATE_OFF = REQ_OFF + REQ_BYTES
SLOT_WORDS = 24                             # state, unit, place, span, record, key, patches, 0, then SAVED words
SAVED_AT = 8                                # a slot's words before each patch (its patches' words, in order)
SAVED_MAX = SLOT_WORDS - SAVED_AT           # = the loader's MAX_PATCHES
UIDX_OFF = STATE_OFF + 4 * SLOT_WORDS * SLOTS
UIDX_WORDS = 200                            # each unit's record address in DDR (the loader's MAX_UNITS, then the tables'; 72 until 2026-12-20)
# (plugins.md 10.9) each slot's areas as wr_ld holds them: AREA_MAX entries (lo, hi, key, 0), lo and hi DM byte
# addresses, key its F_SHARED key (0: its own room). An AREA op sets an entry's lo (the rest 0); the LOAD checks each
# area of its record and sets lo, hi and key (a const area: its bytes in the record); every FREE slot's entries are zeroed
# when a request is taken. Two slots' areas of one key at one place do not overlap: they are one grant
AREA_MAX = 4                                # reloc.AREA_MAX
APAIR_OFF = UIDX_OFF + 4 * UIDX_WORDS
APAIR_WORDS = 4 * AREA_MAX                  # a slot's (a power of 2: ldareas.x_apair shifts)
assert APAIR_OFF + 4 * APAIR_WORDS * SLOTS <= SM.TABLE_READY and 4 + 2 * OPS_MAX <= SM.RX_WORDS

S_FREE, S_LOADING, S_LIVE, S_RETIRED = 0, 1, 3, 4
STATE_TEXT = {S_FREE: "FREE", S_LOADING: "LOADING", S_LIVE: "LIVE", S_RETIRED: "RETIRED"}

# WHY (page 1): the first refusal of the request DONE names, op j | code << 8 (0: none)
W_REQ, W_SLOT, W_KIND, W_BUSY, W_UNIT, W_DUP, W_GENIE, W_PLACE, W_OVER, W_DMA, W_DMAERR, W_DMATMO, W_SUM, W_RELOC, \
    W_PATCH, W_NOTLIVE, W_INUSE, W_AREA = range(1, 19)
WHY_TEXT = {W_REQ: "the request did not check (magic, ops, sum)", W_SLOT: "slot past 31", W_KIND: "an unknown op",
            W_BUSY: "LOAD: the slot is not FREE", W_UNIT: "LOAD: no such unit", W_DUP: "LOAD: the unit is in another slot",
            W_GENIE: "LOAD: the unit's genie is of no type this base knows, or a later part with no part of its genie LIVE", W_PLACE: "LOAD: the place is not in a pool block",
            W_OVER: "LOAD: the place overlaps a slot", W_DMA: "LOAD: MDMA1 enabled or running (not ours)",
            W_DMAERR: "LOAD: MDMA1 error", W_DMATMO: "LOAD: MDMA1 timeout", W_SUM: "LOAD: the copy does not sum",
            W_RELOC: "LOAD: a relocation does not check", W_PATCH: "LOAD: a patch outside the dispatch tables",
            W_NOTLIVE: "UNLOAD: the slot is not LIVE", W_INUSE: "UNLOAD: a sounding voice slot or an insert still uses it",
            W_AREA: "AREA / LOAD: an area not set, misaligned, outside its pools or over another's room (10.9)"}
DMA_BLOCKS = 24                             # blocks MDMA1 may take (64 KB took one on the DN2; the tables are 290 KB)
RCHUNK = 32                                 # relocations a block


def req_ddr() -> int:
    return SM.POOL_DDR + REQ_OFF


def state_ddr() -> int:
    return SM.POOL_DDR + STATE_OFF


def uidx_ddr() -> int:
    return SM.POOL_DDR + UIDX_OFF


def apair_ddr(s: int = 0) -> int:
    return SM.POOL_DDR + APAIR_OFF + 4 * APAIR_WORDS * s


def slot_ddr(s: int) -> int:
    return state_ddr() + 4 * SLOT_WORDS * s


# -- the pool's blocks ---------------------------------------------------------------------------------------------------

from . import mdgenie as _mdgenie
# stock FX's unused allotment (stockfx off), on 0x100 above the floor; (2.0 stage 4, the md lamp) and perc2a's former span
# after it, to 0x200A0000 (dnfw.waverider.dsp PERC2A_L2_LOAD + PERC2A_L2_SPAN): MD-E's room
POOL_A = (0x20098300, 0x200A0000 if _mdgenie.ENABLED else 0x2009B400)
# (2.1, the dt2 lamp: dnfw.sampler.dt2lamp) STRETCH's code room after it (0x200A0000 ..), the unit's now, up to STRETCH's job
# words (which the base keeps: dnfw.sampler.stretch TEMPLATE)
from ..sampler import dt2lamp as _dt2, stretch as _stretch
if _dt2.ENABLED and _mdgenie.ENABLED:
    assert POOL_A[1] == _stretch.AT
    POOL_A = (POOL_A[0], _stretch.TEMPLATE // PLACE_ALIGN * PLACE_ALIGN)
# (2.1, the dt2 lamp) the type alias (dnfw.sampler.dt2lamp.alias): bit t of ALIAS for each machine type that counts as
# ALIAS_KEY, the sample engines' one genie key, where lou.c matches a track's type to a machine genie's key (want_all: the
# tracks, the sound locks, the preset preview) and mgenie.c syn_ready finds the description (in_use below, ldserve x_inuse)
ALIAS = sum(1 << t for t in _dt2.alias())
ALIAS_KEY = _dt2.KEY_TYPE
assert ALIAS < 1 << 32 and not ALIAS >> ALIAS_KEY & 1
TAIL = 128                                  # bytes of zeros kept after PERC's code (dsp.L2_TAIL) before block B


def blocks() -> list[tuple[int, int]]:
    """the pool's blocks [lo, hi) in L2, from this build's layout: A (POOL_A, less the loader's growth: grow_bytes), B
    (PERC's span past its code and TAIL, to the loader's span), C (dsp.POOL_C: the effects' freed run) and, last, D
    (dsp.POOL_D: what PARA's shadows and FDN8's diffusers held until 2026-12-18, now their lamps' areas); an empty block
    is left out (lou.c and ldserve x_room take as many blocks as this lists)"""
    from . import dsp, loader as LD, stockfx
    assert not stockfx.ENABLED, "block A is stock FX's allotment: free only while stockfx is off"
    lo_a, hi_a = POOL_A
    assert dsp.L2_IMAGE_END + 0x10000 <= lo_a and hi_a <= stockfx.FX_ALLOT[1] or (
        _mdgenie.ENABLED and stockfx.FX_ALLOT[1] == dsp.PERC2A_L2_LOAD and "perc2a" not in dsp.PERC_SPANS
        and hi_a == (_stretch.TEMPLATE // PLACE_ALIGN * PLACE_ALIGN if _dt2.ENABLED
                     else dsp.PERC2A_L2_LOAD + dsp.PERC2A_L2_SPAN))
    lo_a += grow_bytes()
    perc = json.loads(dsp.CODE.read_text(encoding="utf-8"))["perc"]
    perc_end = dsp.PERC_L2_LOAD + len(perc["object_parcels_be"]) // 2
    lo_b = -(-(perc_end + TAIL) // PLACE_ALIGN) * PLACE_ALIGN
    hi_b = dsp.PERC_L2_LOAD + dsp.PERC_L2_SPAN
    assert hi_b + dsp.CHAIN_ROOM + dsp.STEREO_ROOM == LD.LDR_DM    # (the voice chain and the stereo reader, when a build has it, are between the two)
    lo_c, hi_c = dsp.POOL_C
    assert lo_c % PLACE_ALIGN == 0 and hi_c % PLACE_ALIGN == 0 and lo_c <= hi_c
    out = [(lo, hi) for lo, hi in ((lo_a, hi_a), (lo_b, hi_b), (lo_c, hi_c), dsp.POOL_D) if lo < hi]
    assert all(h1 <= l2 or h2 <= l1 for i, (l1, h1) in enumerate(out) for l2, h2 in out[i + 1:]), "the blocks overlap"
    return out


GROW = 0x1200                               # bytes of block A given to the loader's code, ldr2 (the main session's rule, 2026-12-14:
                                            # at most 2 KB; 4 KB since 2026-12-15 for the areas, the main session; ldserve; 2.1,
                                            # the main session, 2026-12-25: 0x1200 for the dt2 site + type alias)
assert GROW % PLACE_ALIGN == 0 and GROW <= 0x1200


# -- the tables' room (2026-12-19, docs/design/dsp-load/dsp-room-2026-12-17.md section 11; dnfw.waverider.ldtables) --------
# stock's WAVETONE and SWARMER tables T1..T3 (L2 0x2002F0CC..0x200779F8) hold the pool's last block. It is lent to the lamps
# when they do not fit in the others; stock's lookup reads a copy in DDR then, and only then. They are a unit of their own, in
# the last slot; the lamps have the others
TAB = (0x2002F100, 0x20077900)
TAB_WORDS = (TAB[1] - TAB[0]) // 4
TAB_KEY = 127                               # the unit's key: a machine type nobody has, so it is never in use (ldserve x_inuse)
TAB_SLOT = SLOTS - 1
LAMP_SLOTS = SLOTS - 1
TAB_LINES = (0x2002F0C0, 0x20077A00)        # the tables whole, on 64 B (a cache line; MDMA1's bursts)
TAB_LOOK = 0x8060F0C0                       # ... and their copy in DDR: a multiple of 64 KB away (ldtables.delta)
TAB_REC = 0x80660000                        # the unit's record in DDR: header, the words of TAB, nine patches
assert TAB_LOOK + TAB_LINES[1] - TAB_LINES[0] <= TAB_REC


def pool_blocks() -> list[tuple[int, int]]:
    """every place a unit's code or L2 area may be: blocks(), then the tables' room"""
    return [*blocks(), TAB]


def grow_bytes() -> int:
    return GROW


def span(code_words: int) -> int:
    return -(-4 * code_words // SPAN_ALIGN) * SPAN_ALIGN


# -- the request ---------------------------------------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Op:
    kind: int
    slot: int
    unit: int
    place: int = 0


def pack(seq: int, ops: list[Op]) -> list[int]:
    """the request page's words (4 + 2 m)"""
    assert 1 <= seq < 1 << 32 and len(ops) <= OPS_MAX
    body = [w for o in ops for w in (o.kind << 24 | o.slot << 16 | o.unit, o.place)]
    head = [REQ_MAGIC, seq, len(ops)]
    return head + [(SEED + sum(head) + sum(body)) & 0xFFFFFFFF] + body


def unpack(words: list[int]) -> tuple[int, list[Op]] | None:
    """the DSP's check of a request -> (seq, ops), or None (the page refused whole)"""
    if len(words) < HDR_WORDS or words[0] != REQ_MAGIC or not 0 <= words[2] <= OPS_MAX:
        return None
    m = words[2]
    if len(words) < HDR_WORDS + 2 * m:
        return None
    body = words[HDR_WORDS:HDR_WORDS + 2 * m]
    if (SEED + sum(words[:3]) + sum(body)) & 0xFFFFFFFF != words[3]:
        return None
    return words[1], [Op(body[2 * j] >> 24, (body[2 * j] >> 16) & 0xFF, body[2 * j] & 0xFFFF, body[2 * j + 1])
                      for j in range(m)]


# -- genie keys: what the DSP's in-use check compares (a voice slot's machine type, an insert record's type) --------------
# A unit header's genie word: its genie's id (bits 0-11) and its part (bits 12-13: a genie of several units, part 0 first).
# Ids by pages of 64 (ldserve x_key tests the page in one mask, KEY_MASK):
#   0x100 + type   an insert genie (voice, post and bus inserts): key the id
#   0x200 + type   a machine genie on its machine type (1..63; TRX-SD 58, MACHINEDRUM 5): key the type; two pages since
#                  2026-12-18: a wide machine's unit has its runtime slot (64..95), which lamps.c writes at power-on
#   0x400 + type   an A2 filter model (the effects' stage 4): key the id
#   0x480          FILTER 2: key the id
# Any other id, or a part past PARTS_MAX - 1, is no genie this base knows (the DSP refuses its LOAD: W_GENIE)

INS_KEY = 0x100                             # an insert genie's key: INS_KEY + its type (the unit header's genie word, as is)
MACH_ID = 0x200                             # a machine genie's id: MACH_ID + its type (lampdesc.MACHINE_GENIE_ID)
FILT_KEY = 0x400                            # an A2 filter model's: FILT_KEY + its ColdFire filter type
F2_KEY = 0x480                              # FILTER 2's
CMP3_KEY = INS_KEY + 0x30                   # (2.2.0) CMP3's (dnfw.cmp3): on the inserts' page, past every insert type
                                            # (inserts.design: TYPE_BITS + EXT_BASE keep them under 32), so no insert genie's
ID_MASK = 0xFFF
PART_SHIFT = 12
PARTS_MAX = 4
KEY_PAGE = 6                                # ids by pages of 64
MACH_SPAN = 0x80                            # machine genies' ids: MACH_ID .. MACH_ID + 0x7F, the types 0..127
KEY_PAGES = (INS_KEY >> KEY_PAGE, MACH_ID >> KEY_PAGE, (MACH_ID >> KEY_PAGE) + 1, FILT_KEY >> KEY_PAGE, F2_KEY >> KEY_PAGE)
KEY_MASK = sum(1 << pg for pg in KEY_PAGES)
assert all(pg < 32 for pg in KEY_PAGES) and MACH_SPAN == 2 << KEY_PAGE and MACH_ID % MACH_SPAN == 0
assert MACH_SPAN <= INS_KEY                 # a machine's key (its type) is never an insert genie's


def genie_word(gid: int, part: int = 0) -> int:
    assert 0 <= gid <= ID_MASK and 0 <= part < PARTS_MAX
    return part << PART_SHIFT | gid


def part_of(word: int) -> int:
    return word >> PART_SHIFT


def key_of(genie_id: int) -> int | None:
    """a unit header's genie word -> its key (ldserve x_key, lou.c g_key): a machine genie's TYPE, any other genie's id;
    None for a word this base knows no genie by (the DSP refuses its LOAD). Its part does not change the key: the parts
    of one genie share it (the DSP's in-use check holds them all while a voice sounds the genie)"""
    if genie_id >> PART_SHIFT >= PARTS_MAX:
        return None
    gid = genie_id & ID_MASK
    if not KEY_MASK >> (gid >> KEY_PAGE) & 1:
        return None
    if gid & -MACH_SPAN == MACH_ID:
        return gid - MACH_ID or None
    return gid


# -- the ColdFire's planner (lou.c's reference) ---------------------------------------------------------------------------

@dataclasses.dataclass
class Slot:
    unit: int
    place: int
    span: int
    live: bool = True
    areas: tuple[tuple[int, int, int, int], ...] = ()   # (plugins.md 10.9) its areas held: (area j, place, bytes, key)


# -- (plugins.md 10.9) a unit's areas: placed from pools on LOAD, given back on UNLOAD, the genie refused if one does not
# fit. L2 areas share the code's blocks; DDR areas a pool of their own; L1 areas a pool of none yet (the main session
# allots L1); const areas need no room (the DSP reads them in the record, in the store)
AREA_OP = 3                                 # an op: area j of the LOAD that follows (slot, j, its place)
DDR_POOL = ((0x81600000, _F2L.ddr_pool_end(0x82000000)),)      # after GRAN's buffers (0x81400000 + 16 x 0x20000), before MD's tables
L1_POOL = ((0x31A940, 0x31B000),            # (the main session, 2026-12-15) L1 block 2's free run: after the inserts'
                                            # XBUF (dnfw.inserts.program), before FILTER 2's data (dsp.py checks both)
           (0x302000, 0x31A000))            # (2026-12-18, the DSP room's option 3) MACHINEDRUM's P-I lines (dsp.MD_DELAY_L1):
                                            # its lamp's area (loader.md_areas), another lamp's while it is not loaded; listed
                                            # last, so a small area takes it only when the first run is full
# lamps.c keeps each unit's areas for lou.c, a word each (smp_lamps_uarea): its room in words (bits 0-22), log2 of its
# alignment (23-26), its fallback (27: L1 -> L2, L2 -> DDR), its kind (28-30); 0: no area j. Its F_SHARED key beside it
# (smp_lamps_ukey, 0: not shared)
AW_WORDS_MASK, AW_ALIGN_SHIFT, AW_FALLBACK, AW_KIND_SHIFT = 0x7FFFFF, 23, 1 << 27, 28


def area_word(a) -> int:
    """a reloc.Area -> lamps.c's word for it"""
    from . import reloc
    return (a.total() >> 2 | a.align_log << AW_ALIGN_SHIFT | (AW_FALLBACK if a.flags & reloc.F_FALLBACK else 0)
            | a.kind << AW_KIND_SHIFT)


@dataclasses.dataclass(frozen=True)
class Need:
    """area J of a unit as the planner sees it (reloc.Area, its const areas left out)"""
    j: int
    kind: int
    flags: int
    total: int
    align: int
    key: int = 0                            # F_SHARED's (0: its own room)


def needs_of(areas: list) -> tuple[Need, ...]:
    """a unit's reloc.Area list -> the areas that take room"""
    from . import reloc
    return tuple(Need(j, a.kind, a.flags, a.total(), 1 << a.align_log, a.key) for j, a in enumerate(areas)
                 if a.kind != reloc.A_CONST)


def fit(taken: list[tuple[int, int]], nbytes: int, pool, align: int = PLACE_ALIGN) -> int | None:
    """first_fit with ALIGN: the lowest place on ALIGN, block by block, where NBYTES fit beside TAKEN"""
    for lo, hi in pool:
        cands = sorted({-(-lo // align) * align, *(-(-h // align) * align for _l, h in taken if lo <= h < hi)})
        for c in cands:
            if c + nbytes <= hi and not any(c < h and c + nbytes > l_ for l_, h in taken):
                return c
    return None


AREA_BIG = 0x2000                           # (2026-12-18) an L2 area of this size or more is placed from the LAST block
                                            # back: PARA's 32 KB and FDN8's 28 KB fill block D, the memory they always had,
                                            # and leave the room for code in the first blocks as it was


def grants_of(held) -> dict[int, tuple[int, int]]:
    """F_SHARED's grants from HELD (area tuples (j, place, bytes, key)): key -> (place, its largest bytes)"""
    out: dict[int, tuple[int, int]] = {}
    for _j, p, b, k in held:
        if k:
            out[k] = (p, max(b, out.get(k, (p, 0))[1]))
    return out


class _Wait:
    """place_areas' answer for a genie that waits (not refused, nothing said)"""

    def __repr__(self) -> str:
        return "WAIT"


WAIT = _Wait()


def place_areas(needs: tuple[Need, ...], taken: list[tuple[int, int]], pool,
                grants: dict[int, tuple[int, int]] | None = None,
                leaving: frozenset[int] = frozenset()) -> list[tuple[int, int, int, int]] | None | _Wait:
    """each area's place (j, place, bytes, key) beside TAKEN (code and areas, every pool), or None when one does not fit.
    An L2 area with F_FALLBACK goes to the DDR pool when L2 has no room for it, an L1 one to L2 when L1 has none. A shared
    area (its key in GRANTS) takes its grant's place when its bytes fit the grant, its alignment and its pools allow the
    place; else it is refused (the main session, 2026-12-15: a later, larger size refused); a key with no grant: placed.
    LEAVING: the keys held by a slot this request unloads (GRANTS leave those slots out): a shared area of such a key with
    no grant, or larger than its grant, WAITs for the answer (csrc/sampler/lou.c gone_key; test/lou_host.c found that,
    placed now, it could take the leaving grant's place with a larger size: a grant grown by a later holder)"""
    from . import reloc
    grants = grants or {}
    out: list[tuple[int, int, int, int]] = []
    for nd in needs:
        if nd.key and nd.key in leaving and (nd.key not in grants or nd.total > grants[nd.key][1]):
            return WAIT
        mine = taken + [(p, p + b) for _j, p, b, _k in out]
        pools = {reloc.A_L2: [pool], reloc.A_DDR: [DDR_POOL], reloc.A_L1: [L1_POOL]}[nd.kind]
        if nd.flags & reloc.F_FALLBACK:
            pools = {reloc.A_L2: [pool, DDR_POOL], reloc.A_L1: [L1_POOL, pool]}[nd.kind]
        if nd.key in grants:
            gp, gb = grants[nd.key]
            ok = nd.total <= gb and gp % max(nd.align, 4) == 0 and any(lo <= gp < hi for pl in pools for lo, hi in pl)
            if not ok:
                return None
            out.append((nd.j, gp, nd.total, nd.key))
            continue
        if nd.total >= AREA_BIG:
            pools = [list(reversed(pl)) if pl is pool else pl for pl in pools]
        at = next((a for a in (fit(mine, nd.total, pl, max(nd.align, 4)) for pl in pools) if a is not None), None)
        if at is None:
            return None
        out.append((nd.j, at, nd.total, nd.key))
    return out


def backward(pool) -> list[tuple[int, int]]:
    """POOL's blocks last first, the tables' room TAB (when in it) still last (csrc/sampler/lou.c first_fit, BACK)"""
    return [*reversed([b for b in pool if b != TAB]), *([TAB] if TAB in pool else [])]


def back_of(keys: dict[int, int]) -> frozenset[int]:
    """the units placed from the last block back (plan's BACK), from KEYS (unit -> its key, lamps.c's g_key): those keyed
    to the sample type the dt2 lamp holds (ALIAS_KEY, csrc/sampler/lou.c's LOU_ALIAS_KEY), when the alias is on"""
    return frozenset(u for u, k in keys.items() if ALIAS and k == ALIAS_KEY)


@dataclasses.dataclass
class Plan:
    ops: list[Op]
    refused: list[int]                      # units wanted but not placed (pool full), in the order they were wanted


def first_fit(taken: list[tuple[int, int]], nbytes: int, pool: list[tuple[int, int]]) -> int | None:
    """the lowest place on PLACE_ALIGN, block by block, where NBYTES fit beside TAKEN ([lo, hi))"""
    for lo, hi in pool:
        cands = sorted({lo, *(-(-h // PLACE_ALIGN) * PLACE_ALIGN for _l, h in taken if lo <= h < hi)})
        for c in cands:
            if c + nbytes <= hi and not any(c < h and c + nbytes > l_ for l_, h in taken):
                return c
    return None


def plan(wanted: list[int], slots: dict[int, Slot], spans: dict[int, int], pool: list[tuple[int, int]],
         keep: frozenset[int] = frozenset(), retry: frozenset[int] = frozenset(),
         genies: dict[int, tuple[int, ...]] | None = None,
         areas: dict[int, tuple[Need, ...]] | None = None, back: frozenset[int] = frozenset()) -> Plan:
    """WANTED: the units the tracks and inserts use, in track order (a unit once); SLOTS: slot -> what the pool holds
    (LIVE or being loaded); SPANS: unit -> its room (span); KEEP: slots whose unload the DSP refused lately (in use: left as
    they are, their room taken); RETRY: slots whose unload the DSP refused before (finding D, 2026-12-14): asked again, but
    their room is given to no LOAD of the same request, so a waiting unit is placed only once the slot is really free
    (the answer says it), never asked for again and again beside an UNLOAD that may be refused. -> the request's ops:
    every unload first (a held unit no one wants), then a load of each wanted unit not held, placed first-fit in a free
    slot; a unit that does not fit is refused (no op), and one with no slot free too, unless this request unloads a slot:
    then it waits for the answer (2026-12-29: a machine switched with all LAMP_SLOTS held said POOL FULL for a plan).
    GENIES (2.0 stage 2): unit -> its genie's units in part order (a genie of several units; a unit not in it is a genie
    of its own). A genie is placed whole or not at all: its parts not held are loaded in part order (the DSP refuses a
    later part while no part of its genie is LIVE), each first-fit; if one does not fit, none of them is asked for and
    every part not held is refused. A part is unloaded only once no later part of its genie is held: the last part
    first, each in a request of its own (its UNLOAD may be refused while a voice sounds the genie).
    AREAS (plugins.md 10.9): unit -> its areas that take room. Each part's areas are placed after its code (place_areas);
    one that does not fit refuses the genie as its code would. Its AREA ops come right before its LOAD. A genie whose
    ops would pass OPS_MAX waits for a later request (not refused).
    BACK (2.1, the main session 2026-12-25): units whose code is placed from the last block back (the tables' room TAB
    still last): the sample engines' lamp (dnfw.sampler.dt2lamp, back_of), 22.7 KB of code with no area, so it leaves the
    first blocks to the lamps' states as the large areas do (AREA_BIG)"""
    genies = genies or {}
    areas = areas or {}

    def parts(u: int) -> tuple[int, ...]:
        return genies.get(u, (u,))

    ops: list[Op] = []
    held = {s.unit: k for k, s in slots.items()}
    gone = [k for k, s in sorted(slots.items()) if s.unit not in wanted and k not in keep
            and not any(u in held for u in parts(s.unit)[parts(s.unit).index(s.unit) + 1:])]
    ops += [Op(UNLOAD, k, slots[k].unit) for k in gone]
    taken = [r for k, s in slots.items() if k not in gone or k in retry
             for r in [(s.place, s.place + s.span), *((p, p + b) for _j, p, b, _k in s.areas)]]
    grants = grants_of([a for k, s in slots.items() if k not in gone for a in s.areas])
    leaving = frozenset(key for k in gone for _j, _p, _b, key in slots[k].areas if key)
    free = [k for k in range(LAMP_SLOTS) if k not in slots]       # (a slot unloaded now is not reused by this request: its
    #                                                           UNLOAD may be refused, a voice still playing it)
    refused: list[int] = []
    done: set[int] = set()
    for w in wanted:
        if w in done:
            continue
        done.update(parts(w))
        need = [u for u in parts(w) if u not in held]
        if len(ops) + sum(1 + len(areas.get(u, ())) for u in parts(w)) > OPS_MAX:
            continue                                         # (waits: a later request asks for it, as lou.c)
        got: list[Op] = []
        room: list[tuple[int, int]] = []
        mine_g = dict(grants)
        loads = 0
        placed: list | None | _Wait = None
        for u in need:
            if len(free) <= loads:                           # (2026-12-29) every lamp slot held: one this request
                placed = WAIT if gone else None              # UNLOADs is free at its answer, the genie waits for it
                break
            at = fit(taken + room, spans[u], backward(pool) if u in back else pool)
            if at is None:
                break
            placed = place_areas(areas.get(u, ()), taken + room + [(at, at + spans[u])], pool, mine_g, leaving)
            if placed is None or placed is WAIT:
                break
            mine_g = {**mine_g, **{k: v for k, v in grants_of(placed).items() if k not in mine_g}}
            room += [(at, at + spans[u]), *((p, p + b) for _j, p, b, _k in placed)]
            got += [Op(AREA_OP, free[loads], j, p) for j, p, _b, _k in placed] + [Op(LOAD, free[loads], u, at)]
            loads += 1
        if loads < len(need):
            if placed is not WAIT:                           # (a genie that waits is not refused)
                refused += need
            continue
        del free[:loads]
        taken += room
        grants = mine_g
        ops += got
    return Plan(ops, refused)


# -- finding D (the DN2 round of 2026-12-14; the User's decision "silent voices let go") ----------------------------------

KEEP = 75                                   # periods (50 ms) a slot whose UNLOAD was refused is first left alone ...
KEEP_MAX = 1500                             # ... doubled at each refusal in a row, up to 1 s (lou.c KEEP, KEEP_MAX)


def in_use(key: int, types: list[int], rests: list[int], rest_at: int) -> bool:
    """(ldserve x_inuse, a machine genie's KEY: its type) a voice slot SOUNDS the genie: its type last block (PERC's
    TYPES_OFF) is KEY and it is not resting (RESTS_OFF under REST_AT, PERC's MNM_REST_AT: its note's sound died
    away after the AMP, PERC renders it no more). A silent voice whose word still names the genie does not hold it.
    (2.1) A sample type counts as the sample engines' key (dnfw.sampler.dt2lamp.key_type: the type alias)"""
    return any(_dt2.key_type(t) == key and r < rest_at for t, r in zip(types, rests))


def walk_in_use(key: int, types: list[int], peaks: list[float], level: float = 2.0 ** -16) -> bool:
    """(ldserve x_inuse, a RIFT genie's or a wide machine's KEY, its type; 2026-12-18) a voice slot of that type sounds: its
    last block's peak after the AMP (PEAKS) is at LEVEL or over. PERC counts no rests for these types"""
    return any(t == key and pk >= level for t, pk in zip(types, peaks))


def filter_in_use(key: int, tags: list[int], f2_types: list[int], peaks: list[float], level: float = 2.0 ** -16) -> bool:
    """(ldserve x_inuse, a filter unit's KEY; 2026-12-18) a voice slot runs the filter and sounds: its filter 1 is the
    model (a2f's TAG: the model + 1, 0 none) or its FILTER 2 TYPE is (f2_types: 0 OFF, 1..11 filter 1's types); FILTER 2's
    key: any TYPE but OFF; and its last block's peak after the AMP (PEAKS) is at LEVEL or over"""
    def runs(tag: int, f2: int) -> bool:
        if key == F2_KEY:
            return f2 != 0
        return key - FILT_KEY in ((tag + 6) if tag else 0, f2)
    return any(runs(tag, f2) and pk >= level for tag, f2, pk in zip(tags, f2_types, peaks))


def next_wait(wait: int) -> int:
    """a slot's UNLOAD refused again (a voice still sounds it): the periods until it is asked again (0: never refused)"""
    return min(2 * wait, KEEP_MAX) if wait else KEEP


@dataclasses.dataclass
class Notices:
    """POOL FULL once per refusal (lou.c lou_said): a unit refused by the plan is said once; it is said again only after
    it stopped waiting (no longer wanted, or placed) and was refused anew. A plan that refuses it again while it waits says
    nothing, whatever the plans in between did"""
    said: frozenset[int] = frozenset()

    def after_plan(self, waiting: set[int], refused: list[int]) -> tuple["Notices", bool]:
        """WAITING: the units wanted and not held at this plan (placed or refused) -> the new notices, say POOL FULL"""
        kept = self.said & frozenset(waiting)
        say = bool(set(refused) - kept)
        return Notices(kept | frozenset(refused)), say

