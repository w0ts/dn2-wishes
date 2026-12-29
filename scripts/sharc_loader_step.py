"""The 2.0 loader with load on use (dnfw.waverider.loader, ldserve, lou; plugins.md 10.3) in the SHARC runner on this tree's
DSP image.

One TRX-SD voice on track 0, every block checked against the model (dnfw.perc.program run on the DSP's memory, as the PERC
steps do). The ColdFire's library (every unit this build makes, format 3: the lamp records, relocations kept) lands before
block DELIVER; wr_ld indexes it (ST 2) and serves (ST 5). Then the harness is the ColdFire (csrc/sampler/lou.c): request
pages (lou.pack) in the pool's DDR, the answer read back (page 1's words). No genie runs from DDR: every load is a copy into
L2 by MDMA1. The runner models no MDMA (it keeps no MMR word), so the harness does (MdmaModel, hooks on wr_ld's own
code): a transfer started lands when wr_ld next reads MDMA1's STAT, or HOLD reads later (RUN meanwhile), or fails
(IRQERR), or lands corrupted (one word flipped), as the case asks; BUSY stands for another user of MDMA1.

  empty   no lamp: ST 5, nothing LIVE; the built-in plays (notes at fixed blocks): the reference output of the built-in cases
  pick    a track picks TRX-SD's genie (type 58): LOAD (the planner's place, block A) -> LIVE; type 58's lookup word 4 -> 5,
          the unit's render runs from its L2 place after the note, the built-in never; every block = the model's
  moved   as pick, the unit placed in block B: the same output words as pick's, block for block (two places, one output);
          before the runs every unit's relocation list is proved complete by selas (scripts/reloc_proof.py)
  abi     (ABI 1.0, plugins.md 12.3 E) as pick, the library made of the ABI lamps' units as this build resolves them
          (dnfw.waverider.abirec.resolve = csrc/sampler/lamps.c's abi_resolve, test/test_lamps_abi.py): each unit's import
          words and named sites written with this build's addresses, its JUMP sites in the wide path's two-patch form;
          the same output words as pick's, block for block, from the library's settling on: the wide form's extra patch
          words make the library longer, so it settles later by exactly its extra chunks (measured 2026-12-23: one), and
          every step of the script follows the settling
  reloc4k (lamp ABI 1.2, the User 2026-12-27) as pick, TRX-SD's record grown to reloc.RELOC_MAX (4,096) relocations
          (reloc.grown_record: copies of one of its relocated instructions after its code, never run) and placed in block
          B: LIVE, its render plays from L2, every copy's field moved by exactly the move, the original code's words as
          pick's at its place; the LOAD's blocks (the load time; measured 2026-12-28: 160 relocating blocks, the LOAD 184,
          122.7 ms) and wr_ld's instructions in each relocation block, never above the LOAD's other blocks' worst (the
          copy and verify every LOAD has: the frame guard's room)
  stale   the boot before's library, LIB_READY and request page in DDR from the start: as pick, its request never served
  copy    the built-in plays (track 0 on type 5); every genie loaded meanwhile, each copy held 2 blocks: all LIVE, every block's
          output = empty's (the other tracks bit-identical while copies run)
  switch  a kit LOAD that switches genies: TRX-SD LIVE and played; [UNLOAD TRX-SD, LOAD RECT] while track 0 still plays it:
          the UNLOAD refused (W_INUSE: a playing genie is never evicted), RECT LIVE; track 0 to type 5, UNLOAD again: done,
          RETIRED one block, FREE; type 58's word back to 4, every dispatch word as built but RECT's
  insuse  RECT LIVE, an insert record on RECT: its UNLOAD refused (W_INUSE); the record cleared: UNLOAD done, the genie
          table as built
  rests   finding D (2026-12-14, the User: "silent voices let go"): TRX-SD LIVE and played; its UNLOAD while the note
          sounds: refused (W_INUSE); track 0 stays on type 58, the note is let go (2026-12-19, the rest rule: a held note
          never rests) and the voice's sound dies away until PERC rests it (RESTS_OFF
          at MNM_REST_AT): the UNLOAD done with the type still 58 in the slot's word; nothing runs the freed place;
          a LOAD again (the normal request) and a note: LIVE, the unit plays from L2
  filtuse (2026-12-18) TRX-SD, the A2 filter model SVF and FDN8 LIVE, track 0's filter 1 SVF and the Reverb TYPE FDN8: while
          the note sounds both UNLOADs refused (W_INUSE: ldserve x_inuse's filter and send keys); TYPE back to stock's and the
          voice silent, its filter still SVF: both done, the a2f, FDN8 tables as built
  hostile every refusal, one request each (the bad request, slot, kind, unit, three places, an unload of a FREE slot, MDMA1
          busy, held past DMA_BLOCKS, failing, a corrupted copy, then the one good LOAD, a busy slot, a duplicate, an
          overlap): each answered (DONE) with its WHY, no slot left LOADING, nothing patched but the good LOAD's; every
          block's output = empty's
  patch   RECT's last patch aimed at the loader's own code (sums fixed): its LOAD refused (W_PATCH), nothing written
  badsum  one code word flipped (the body's sum no longer holds): ST 6 after TRIES tries
  badhdr  a unit's link place outside the VISA pool (sums fixed): the index refuses the library (ST 6)
  bootbad a word of wr_ld's in the tables: the boot part refuses it (BOOT_BAD)
  restart BOOT_STALE (the DN2, 2026-12-17): a restart after a build with the same tables. The boot before's READY page
          (magic, sum, LIB_READY) and tables in DDR from the start, one bit of the L1 part's words gone 1 -> 0 (the
          DN2's word and bit); this boot's tables land at block DELIVER - 1, its READY page at DELIVER: the boot part copies
          from this boot's tables only (BOOT_OK, ST 5, both parts where they land as built); every block's output = empty's
  areas   (plugins.md 10.9) TRX-SD with three areas (L2 per voice, cleared; L1 shared key 7, NOZERO; const) and two data
          references (both 32-bit field lanes), RECT with an L1 area of key 7, FLNG of key 8: LOADs with an area missing,
          misaligned, outside its pools, over its own code, an AREA op past AREA_MAX: each W_AREA; the planner's LOAD:
          LIVE, its entries (lo, hi, key), its L2 area zeros, its L1 area as it was, its data references moved; RECT's code
          over TRX-SD's L2 area: W_OVER; RECT on key 7's grant: LIVE (one grant); FLNG of key 8 there: W_AREA; every
          block's output = empty's
  wide    (2026-12-18, docs/design/dsp-load/wide-types-adoption.md) RIFT's CONTOUR unit twice as a lamp's wide machine, as
          csrc/sampler/lamps.c puts it in the library for the runtime slots 64 and 95 (lamp.wide_record): both LIVE; track
          0 on 64, then on 95: the unit of that slot runs, and it is heard; the UNLOAD of 95's while it sounds: refused
          (W_INUSE), 64's done; track 0 back on 5: 95's done too, every dispatch word as built
  rift    (2026-12-19) RIFT's machines of RIFT_PLAYED in one request, their areas as the ColdFire plans them (the two hot
          scratches in L1, the voices' state in L2, the tables in their records in the store, SILT's lines in the DDR pool):
          all LIVE; track 0 on each in turn, a note: every block the unit the loader put in L2, its code and its references
          to its areas moved, leaves the words its host model (dnfw.rift.genie.run) leaves on the DSP's memory; the UNLOAD of
          all while the last one sounds: the last refused (W_INUSE), the others done; track 0 on 5: done, every word as built
  lamplive (issue 10, 2026-12-28: every RIFT machine silent on a reporter's DN2 with 2.1.0's released lamps, while the
          gate had passed) the library csrc/sampler/lamps.c makes of THIS build's release lamps (scripts/wishes_lamps.py
          pack_release, in their order on the DN2; dnfw.waverider.lamp.library, which the lamps step holds lamps.c to), not
          the build's own records: each RIFT unit of it in turn, alone in the pool as the ColdFire plans it (its areas'
          AREA ops, then its LOAD), then its UNLOAD: every LOAD LIVE with no reason (WHY 0), every UNLOAD done; the run's
          other words as any case's (every block returns, TRX-SD's voice the model's)

The runner decodes code from the boot stream's memory only (sharc_core). The harness stands in for the caches: when the
loader's INV word moves (it ran its cache steps, ldrl1.asm), the runner's code memory is rebuilt from the stream plus what
the DSP holds at the L1 part, wr_ld, ldr2 and the pool's blocks, and over the dispatch tables, and its decode cache is
emptied. SYNC is not decoded: skipped. EMUCLK reads 0 here: LMAX and the spans are the DN2's to measure (tools/dn2lou.py).

    DT2_SECTIONS=../sec112 python scripts/sharc_loader_step.py --image STOCK.syx [--json OUT] [--only pick,switch]
"""

from __future__ import annotations

import argparse
import functools
import dataclasses
import json
import os
import pathlib
import pickle
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))
import sharc_tabroom  # noqa: E402

MAX_BLOCKS = 140                            # at least; (2.0 stage 4) blocks(): copy LOADs every unit of the library
LOAD_BLOCKS = 9                             # blocks one LOAD may take (measured 7, lamp-syn 2026-12-16; the clear phase adds 1)
RETURN_SW = 0x1C9FBC                        # the per-block call (the cjump): the handler's path ends there
AFTER = 8                                   # blocks run after the last step of a case's script
CASES = ("empty", "pick", "moved", "stale", "copy", "switch", "insuse", "rests", "filtuse", "hostile", "patch", "badsum", "badhdr", "bootbad",
         "restart", "areas", "wide", "rift", "tables", "abi", "reloc4k", "lamplive")
GENIE_CASES = ("pick", "moved", "stale", "switch", "rests", "filtuse", "abi", "reloc4k")   # track 0 on TRX-SD's genie type (58)
# what judge() compares a case with: empty's output words block for block, the dispatch tables as empty leaves them, pick's words
AS_EMPTY = ("copy", "hostile", "patch", "badsum", "badhdr", "bootbad", "restart", "areas")
AS_BUILT = ("switch", "insuse", "filtuse", "hostile", "patch", "wide", "rift")
AS_PICK = ("moved", "abi")
REF_TRIGS = (1, 30, 70)                     # the built-in cases' notes
WIDE_SLOTS_T = (64, 95)                      # (wide) the runtime slots the two copies of CONTOUR get: the first, the last
LAMPS = 0x7FFFFFFF                          # LIVE's bits of the lamps' slots (lou.TAB_SLOT is the last, bit 31)
TAB_BLOCKS = 48                              # blocks the copies of stock's tables take at power-on (ldtables: 38)
DELIVER = 3                                 # the block before which the ColdFire's library and LIB_READY land
RESTART_FLIP = (129, 1 << 26)               # (restart) the L1 part's word and bit the DN2 lost (X_DM 0x26fa04, 2026-12-17)
STUCK = 40                                  # blocks a request may take before the run is called stuck (10.9: a LOAD takes
                                            # one block more, PH 6 the clear: copy's four LOADs took 8 blocks each, 32)
AMP_REL, OFF_MASKS = 85, (36, 40)           # track 0's AMP release; the frame's note-off words (as sharc_waverider_m5.let_go)
REST_MAX = 800                              # (rests) blocks the voice may take to rest before the run is called stuck
                                            # (TRX-SD's note rests ~400 blocks after the refused UNLOAD: 398 measured on
                                            # a33abbb3, over 400 on 134f7c40, where 400 cut it; twice that)


def w32(m2, st, x: int) -> int:
    """the DSP's word at X as an unsigned 32-bit value (0 where nothing was written)"""
    return (m2.word(st, x) or 0) & 0xFFFFFFFF


@dataclasses.dataclass
class MdmaModel:
    """MDMA1 as the harness models it. The runner keeps no MMR words (measured: MDMA1's CFG and STAT read 0 after wr_ld
    set them), so the model is three hooks on wr_ld's own code: at x_dmago (R14 source, R15 destination, R12 bytes: a
    transfer starts), at x_dmabusy's first read (R9 = CFG_EN while BUSY: another user's transfer) and at sv_dma's STAT
    read (R9 = RUN while HOLD blocks are left; IRQERR when FAIL; else the bytes land, one word flipped when CORRUPT,
    and IRQDONE). A transfer the DSP gives up on (its timeout) is replaced by its next one"""
    hold: int = 0                           # blocks a transfer stays RUN before it completes
    fail: bool = False                      # the next transfer ends with IRQERR
    corrupt: bool = False                   # the next transfer lands with one word flipped
    busy: bool = False                      # another user holds MDMA1 (CFG enabled)
    pending: tuple | None = None
    left: int = 0
    copies: int = 0
    log: list = dataclasses.field(default_factory=list)      # (src, dst, bytes) of each transfer landed
    tables: int = 0                         # those of stock's tables (dnfw.waverider.ldtables), not counted in COPIES

    def hooks(self, at: dict[str, int], m2, fx) -> dict:
        def set_r9(r, v: int, nxt: int) -> None:
            r.state.uregs[fx.UREG_CODES["R9"]] = fx.Const(v & 0xFFFFFFFF)
            r.state.pc_sw = nxt

        def go(r) -> None:                      # x_dmago whole: its MMR writes are the model's start; out at its RTS
            reg = functools.partial(m2.word_reg, r)
            self.pending, self.left = (reg("R14"), reg("R15"), reg("R12")), self.hold
            r.state.uregs[fx.UREG_CODES["R11"]] = fx.Const(reg("R12") >> 5)
            set_r9(r, 0x521, at["x_patch-1"])

        def busy(r) -> None:                    # x_dmabusy whole (its MMR reads): R9 its answer, out at x_db1's RTS
            from dnfw.waverider import lou
            set_r9(r, lou.W_DMA if self.busy else 0, at["x_db1+1"])

        def stat(r) -> None:
            set_r9(r, self.step(m2, r.state), at["sv_dma+1"])

        def boot_stat(r) -> None:               # (ldrt) the copies of stock's tables at power-on
            set_r9(r, self.step(m2, r.state), at["tb_st+1"])
        return {at["x_dmago"]: go, at["x_dmabusy"]: busy, at["sv_dma"]: stat, at["tb_st"]: boot_stat}

    def step(self, m2, st) -> int:
        """the STAT word wr_ld reads now"""
        from dnfw.waverider import ldtables, lou, mdma as MD
        if self.pending is None:
            return 0
        if self.left > 0:
            self.left -= 1
            return MD.STAT_RUN
        src, dst, n = self.pending
        self.pending = None
        if self.fail:
            self.fail = False
            return MD.STAT_IRQERR
        for i in range(0, n, 4):
            m2.poke(st, dst + i, w32(m2, st, src + i))
        if self.corrupt:
            self.corrupt = False
            m2.poke(st, dst + 16, w32(m2, st, dst + 16) ^ 1)
        tables = (src, dst, n) in ldtables.copies() or dst == lou.TAB[0] and n == 4 * lou.TAB_WORDS
        self.tables, self.copies = self.tables + tables, self.copies + (not tables)
        self.log.append((hex(src), hex(dst), n))
        return MD.STAT_IRQDONE


def labels(LD, name: str, sw: int) -> dict[str, int]:
    """object NAME's labels (its .asm) -> the sw of the instruction each names; "LABEL+1" the instruction after it,
    "LABEL-1" the one before it"""
    d = json.loads((LD.SHARC / f"{name}.json").read_text())
    offs = d["instruction_offsets"]
    out, i = {}, 0
    for x in (LD.SHARC / f"{name}.asm").read_text().splitlines():
        t = x.split("//", 1)[0].strip()
        if not t or t.startswith("."):
            continue
        if t.endswith(":"):
            out[t[:-1].rstrip(".")] = sw + offs[i] // 2      # (selas: "name.:")
            out[t[:-1].rstrip(".") + "+1"] = sw + offs[i + 1] // 2
            if i:
                out[t[:-1].rstrip(".") + "-1"] = sw + offs[i - 1] // 2
            continue
        i += 1
    return out


def library(LD, case: str) -> dict[int, int]:
    """DDR address -> word: the library the ColdFire puts after the tables, then what CASE changes in it (sums fixed up,
    except in badsum)"""
    lib = LD.lib_ddr()
    if case in ("empty", "restart"):
        return {lib + 4 * k: w for k, w in enumerate((LD.LIB_MAGIC, LD.VERSION, 0, 0, 0))}
    if case == "areas":
        return {lib + 4 * k: w for k, w in enumerate(LD.library_words(records=area_records(LD)[0]))}
    if case == "wide":
        return {lib + 4 * k: w for k, w in enumerate(LD.library_words(records=wide_records(LD)))}
    if case == "abi":
        return {lib + 4 * k: w for k, w in enumerate(LD.library_words(records=abi_records(LD)))}
    if case == "reloc4k":
        return {lib + 4 * k: w for k, w in enumerate(LD.library_words(records=grown_records(LD)))}
    if case == "lamplive":
        data = lamp_library()[0]
        return {lib + 4 * k: w for k, w in enumerate(struct.unpack(f"<{len(data) // 4}I", data))}
    ws = LD.library_words()
    new = list(ws)
    first = record_at(LD, ws, 0)                    # TRX-SD's header
    if case == "badsum":
        new[first + LD.UNIT_HDR + 10] ^= 1
    elif case == "badhdr":
        new[first + 2] = LD.POOL_DM + LD.POOL_BYTES - 4 * (new[first + 3] - 1)
    elif case == "patch":
        at = record_at(LD, ws, LD.unit_index("RECT"))
        n, p = new[at + 3], new[at + 4]
        new[at + LD.UNIT_HDR + n + 3 * (p - 1)] = LD.l2_dm(LD.LDR_SW)   # its last patch over the loader itself
    if case in ("badhdr", "patch"):
        new[4] = sum(new[LD.LIB_HDR:]) & 0xFFFFFFFF
    return {lib + 4 * k: w for k, w in enumerate(new)}


@functools.lru_cache(maxsize=None)
def lamp_library() -> tuple[bytes, tuple[tuple[int, ...], ...]]:
    """(lamplive) the library lamps.c makes of this build's release lamps (scripts/wishes_lamps.py pack_release, in their
    order on the DN2; dnfw.waverider.lamp.library) and its unit records, in the library's order (a unit's index there is
    the one a request names). Every lamp must be taken whole"""
    import wishes_lamps
    from dnfw.waverider import lamp as L, loader as LD
    with tempfile.TemporaryDirectory() as tmp:
        packed = wishes_lamps.pack_release(pathlib.Path(tmp))
        files = [(path.read_bytes(), i) for i, path in enumerate(packed.values())]
    data, status = L.library(files, L.base_key(), L.room())
    short = [(s.genies, s.accepted) for s in status if s.accepted != s.genies]
    assert not short, f"a release lamp not taken whole: {short}"
    body, at, recs = data[LD.LIB_HDR * 4:], 0, []
    while at + 4 * LD.UNIT_HDR <= len(body):
        if struct.unpack_from("<I", body, at)[0] != LD.UNIT_MAGIC:     # (the zero words before each record)
            at += 4
            continue
        h = struct.unpack_from(f"<{LD.UNIT_HDR}I", body, at)
        n = LD.UNIT_HDR + h[3] + 3 * h[4] + h[6] + (h[7] >> 8)
        recs.append(struct.unpack_from(f"<{n}I", body, at))
        at += 4 * n
    return data, tuple(recs)


def lamplive_units(LD, lou) -> list[tuple[int, str]]:
    """(lamplive) the RIFT units of the release lamps' library: (its index there, its machine)"""
    byword = {lou.MACH_ID + t: name for name, t in LD.RIFT_TYPE.items()}
    return [(k, byword[r[1]]) for k, r in enumerate(lamp_library()[1]) if r[1] in byword]


def lamplive_limit(LD, lou, rec) -> int:
    """(lamplive) the blocks the LOAD of record REC may take: load_blocks' bound from the record's own words (its code's
    verify, its relocations, its areas' clear and one block an area), doubled"""
    from dnfw.waverider import reloc
    areas = reloc.parse_areas(struct.pack(f"<{len(rec)}I", *rec), LD.UNIT_HDR) or []
    clear = sum(-(-a.total() // (4 * LD.CHUNK)) for a in areas if a.kind != reloc.A_CONST and not a.flags & reloc.F_NOZERO)
    one = (LOAD_BLOCKS + max(0, -(-rec[3] // LD.CHUNK) - 1) + max(0, -(-rec[6] // lou.RCHUNK) - 1) + clear + len(areas))
    return 2 * (one + len(areas))


def lamplive_plan(LD, lou, k: int) -> list:
    """(lamplive) the request that loads unit K of the release lamps' library alone, as the ColdFire plans it"""
    from dnfw.waverider import reloc
    rec = lamp_library()[1][k]
    areas = reloc.parse_areas(struct.pack(f"<{len(rec)}I", *rec), LD.UNIT_HDR) or []
    pl = lou.plan([k], {}, {k: lou.span(rec[3])}, lou.blocks(), areas={k: lou.needs_of(areas)} if areas else None)
    assert not pl.refused, f"unit {k}: the plan refused it alone"
    return pl.ops


def lamplive_blocks(LD, lou) -> int:
    """(lamplive) the run's blocks: the release library's settling, every LOAD's limit and each UNLOAD's"""
    recs = lamp_library()[1]
    settle = 3 + -(-len(lamp_library()[0]) // (4 * LD.CHUNK)) + len(recs) + 1 + TAB_BLOCKS
    return settle + SETTLE_MARGIN + sum(lamplive_limit(LD, lou, recs[k]) + STUCK for k, _n in lamplive_units(LD, lou)) + AFTER


def grown_records(LD) -> list[list[int]]:
    """(reloc4k) every unit's lamp record, TRX-SD's (unit 0) grown to reloc.RELOC_MAX relocations (reloc.grown_record)"""
    from dnfw.waverider import reloc
    recs = [LD.lamp_record(k) for k in range(len(LD.all_units()))]
    return [reloc.grown_record(recs[0], LD.UNIT_HDR, reloc.RELOC_MAX), *recs[1:]]


def grown_plan(LD, lou) -> tuple[int, list[int], int]:
    """(reloc4k) the grown unit's place (block B's start, as moved), its record, and the blocks its LOAD may take:
    load_blocks' rule on its own sizes (the verify CHUNK words a block, the relocations lou.RCHUNK a block)"""
    rec = grown_records(LD)[0]
    n, nr = rec[3], rec[6]
    limit = LOAD_BLOCKS + max(0, -(-n // LD.CHUNK) - 1) + max(0, -(-nr // lou.RCHUNK) - 1)
    return lou.blocks()[1][0], rec, max(STUCK, 4 + limit)


def abi_records(LD) -> list[list[int]]:
    """(abi) every unit's lamp record as an ABI lamp carries it (abirec.name_sites, link_imports: complete, abi_unit_entry's
    check), resolved again at this build as lamps.c resolves it (abirec.resolve): the library the DN2 builds from ABI lamps"""
    from dnfw.waverider import abirec as A
    from dnfw.waverider import imports as IM
    from dnfw.waverider import lamp as L
    tables = A.build_tables()
    out = []
    for k, name in enumerate(LD.all_units()):
        rec = LD.lamp_record(k)
        refs = IM.unit_refs(LD.span_name(name), tables[0])
        ar, ws = A.link_imports(A.name_sites(rec, tables[2]), refs)
        L.abi_unit_entry(ar, ws, rec[1], refs)                  # (refused when a reference has no import word)
        back = A.resolve(ar, ws, *tables)
        if back is None or back[8:8 + rec[3]] != rec[8:8 + rec[3]]:
            raise SystemExit(f"abi: {name} does not resolve to this build's code")
        out.append(back)
    return out


A_TAB = bytes(range(0x11, 0x19))             # (areas) TRX-SD's const area: 8 bytes
A_REFS = (0x10, 0x24)                        # (areas) the offsets in TRX-SD's L2 area its two data references name
A_FILL = 0x5A5A5A5A                          # (areas) what its L2 and L1 areas hold before its LOAD


def area_sets():
    """(areas) unit -> its reloc.Area list: TRX-SD 0, RECT, FLNG"""
    from dnfw.waverider import loader as LD, reloc as RL
    sh = RL.F_SHARED | RL.F_NOZERO | RL.F_FALLBACK
    return {0: [RL.Area(RL.A_L2, RL.F_PERVOICE, 5, 64), RL.Area(RL.A_L1, sh, 2, 0x100, key=7),
                RL.Area(RL.A_CONST, 0, 2, len(A_TAB), A_TAB)],
            LD.unit_index("RECT"): [RL.Area(RL.A_L1, sh, 2, 0x100, key=7)],
            LD.unit_index("FLNG"): [RL.Area(RL.A_L1, sh, 2, 0x100, key=8)]}


def area_records(LD):
    """(areas) every unit's lamp record, those of area_sets() with their areas; TRX-SD's with two data references to its
    area 0 (A_REFS) in two instructions near its code's end (one on a word, one half a word in): its code sum fixed ->
    (records, TRX-SD's two byte offsets)"""
    from dnfw.waverider import reloc as RL
    import struct
    sets = area_sets()
    recs = []
    offs: list[int] = []
    for k in range(len(LD.all_units())):
        rec = LD.lamp_record(k)
        if k in sets:
            n, p, nr = rec[3], rec[4], rec[6]
            if k == 0:
                code = bytearray(struct.pack(f"<{n}I", *rec[LD.UNIT_HDR:LD.UNIT_HDR + n]))
                rel = rec[LD.UNIT_HDR + n + 3 * p:]
                spots = {r + i for r in rel if r < 4 * n for i in range(6)}
                for o in range(4 * n - 6, 0, -2):          # two free instructions: one on a word, one at +2
                    if not spots & set(range(o, o + 6)) and o % 4 == (0 if len(offs) else 2):
                        offs.append(o)
                        spots |= set(range(o - 6, o + 6))
                    if len(offs) == 2:
                        break
                for o, ref in zip(offs, A_REFS):
                    v = RL.area_link(0) + ref
                    for i, at in enumerate(RL.FIELD32):
                        code[o + at] = (v >> 8 * i) & 0xFF
                cw = list(struct.unpack(f"<{n}I", bytes(code)))
                rec[LD.UNIT_HDR:LD.UNIT_HDR + n] = cw
                rec[5] = sum(cw) & 0xFFFFFFFF
                rec += [RL.DATA_BIT | 0 << RL.AREA_SHIFT | o for o in offs]
                rec[6] = nr + len(offs)
            rec += RL.areas_words(sets[k])
            rec[7] = RL.word7(sets[k])
        recs.append(rec)
    return recs, offs


def wide_units(LD) -> tuple[int, int]:
    """(wide) the library's two wide units: CONTOUR's place, and one after the last"""
    return LD.unit_index("CONTOUR"), len(LD.all_units())


def wide_records(LD) -> list[list[int]]:
    """(wide) every unit's lamp record, CONTOUR's as the wide machine of slot 64, and once more for slot 95 at the end"""
    from dnfw.waverider import lamp
    ref = LD.wide_lamp_record(LD.unit_index("CONTOUR"))
    raw = struct.pack(f"<{len(ref)}I", *ref)
    a, b = (list(struct.unpack(f"<{len(ref)}I", lamp.wide_record(raw, t, LD))) for t in WIDE_SLOTS_T)
    recs = [LD.lamp_record(k) for k in range(len(LD.all_units()))]
    return [a if k == wide_units(LD)[0] else r for k, r in enumerate(recs)] + [b]


def wide_plan(LD, lou):
    """(wide) the request that loads both, as the ColdFire plans it"""
    c, n = wide_units(LD)
    span, need = lou.span(LD.unit_record(c)[3]), lou.needs_of(LD.unit_areas(c)[0])
    pl = lou.plan([c, n], {}, {c: span, n: span}, lou.blocks(), areas={c: need, n: need})
    assert not pl.refused
    return pl.ops


def wide_frame(f, M) -> None:
    """(wide) CONTOUR's 16 knobs on track 0 (scripts/sharc_rift_step.py's defaults)"""
    from dnfw.rift import bench as RB
    from dnfw.rift.fascia import machines as FM
    for w, ride in zip(RB.words("CONTOUR", RB.panel("CONTOUR")), RB.rides("CONTOUR")):
        f.put(168 + 2 * FM.SLOTS[ride][1], w)
    f.header(M.FR.NOTE, 0, RB.note_word(55.0))


RIFT_PLAYED = ("SILT", "JUNCTION", "ORGAN", "STRATA")        # (rift) more than these have no room in L2 at once


def rift_units(LD) -> list[int]:
    """(rift) the units of RIFT_PLAYED this build makes"""
    return [LD.unit_index(n) for n in RIFT_PLAYED if n in LD.RIFT_UNITS]


def rift_plan(LD, lou):
    """(rift) the request that loads them, as the ColdFire plans it"""
    ks = rift_units(LD)
    pl = lou.plan(ks, {}, {k: lou.span(LD.unit_record(k)[3]) for k in ks}, lou.blocks(),
                  areas={k: lou.needs_of(LD.unit_areas(k)[0]) for k in ks})
    assert not pl.refused
    return pl.ops


def rift_types(LD) -> dict[int, str]:
    """(rift) type -> machine"""
    return {LD.RIFT_TYPE[LD.all_units()[k]]: LD.all_units()[k] for k in rift_units(LD)}


def rift_frame(f, M, name: str) -> None:
    """(rift) the machine's knobs at their defaults on track 0, a note"""
    from dnfw.rift import bench as RB
    from dnfw.rift.fascia import machines as FM
    from dnfw.rift.fascia import program as FP
    for w, ride in zip(RB.words(name, RB.panel(name)), RB.rides(name)):
        f.put(168 + 2 * FM.SLOTS[ride][1], w)
    f.header(M.FR.NOTE, 0, RB.note_word(55.0))
    f.put(FP.VEL_OFFSET, 127 << 8)             # (base_frame's is 0: RIFT's voices play its velocity)
    f.trigger(0, (36, 40), on=False)           # (init_frame's trigger raises the two note-offs too: SILT would end its note)


def rift_hooks(LD, lou, M, m2, st, blk: dict) -> dict:
    """(rift) sw -> hook: at the entry of each machine a slot holds, its host model on the DSP's memory, its areas where the
    slot's entries say; back in the walk, the slot's buffer against the model's (blk: ran, differ)"""
    from dnfw.perc.dsl import Mem
    from dnfw.rift import genie as GN
    from dnfw.rift import walk as W
    blk.update(ran=[], differ=0)
    want: dict[int, list[int]] = {}

    def entry(name: str, places: dict[int, int]):
        def at_entry(r) -> None:
            t = w32(m2, r.state, W.T_WORD)
            mem = Mem(lambda a, st=r.state: w32(m2, st, a))
            GN.run(name, GN.layout(name, places), mem, t)
            buf = w32(m2, r.state, GN.BUFFERS + 4 * t)
            want[buf] = [mem.get(buf + 4 * i) & 0xFFFFFFFF for i in range(32)]
            blk["ran"].append(name)
        return at_entry

    def back(r) -> None:
        for buf, words in want.items():
            blk["differ"] += [w32(m2, r.state, buf + 4 * i) for i in range(32)] != words
        want.clear()
    rets = [sw for lab, sw in LD._label_sw("rift", M.dsp.RIFT_SW).items() if "_rret_" in lab]
    assert len(rets) == 1, rets
    hooks = {rets[0]: back}
    for s in range(lou.SLOTS):
        state, k, place = (w32(m2, st, lou.slot_ddr(s) + 4 * i) for i in range(3))
        if state == lou.S_LIVE and k in rift_units(LD):
            places = {j: w32(m2, st, lou.apair_ddr(s) + 16 * j) for j in range(len(LD.unit_areas(k)[0]))}
            at = LD.unit_entries(k)[LD.RIFT_STEP] - LD.ddr_sw(LD.unit_place(k)) + 0xB80000 + (place - 0x20000000) // 2
            hooks[at] = entry(LD.all_units()[k], places)
    return hooks


def area_plan(LD, lou):
    """(areas) the good requests' ops and where things land: (TRX-SD's ops, its code place, its areas' places (j -> place),
    RECT's ops, FLNG's ops, RECT's place over TRX-SD's L2 area)"""
    recs, _ = area_records(LD)
    spans = {k: lou.span(recs[k][3]) for k in range(len(recs))}
    areas = {k: lou.needs_of(a) for k, a in area_sets().items()}
    sd, rect, flng = 0, LD.unit_index("RECT"), LD.unit_index("FLNG")
    pool = lou.blocks()
    pl = lou.plan([sd], {}, spans, pool, areas={sd: areas[sd]})
    assert not pl.refused
    at = {o.unit: o.place for o in pl.ops if o.kind == lou.AREA_OP}
    code = next(o.place for o in pl.ops if o.kind == lou.LOAD)
    held = {0: lou.Slot(sd, code, spans[sd], areas=tuple((j, at[j], n.total, n.key) for j, n in
                                                          zip(sorted(at), areas[sd])))}
    pr = lou.plan([sd, rect], held, spans, pool, areas={rect: areas[rect]})
    assert not pr.refused and [o.kind for o in pr.ops] == [lou.AREA_OP, lou.LOAD] and pr.ops[0].place == at[1]
    over = -(-at[0] // lou.PLACE_ALIGN) * lou.PLACE_ALIGN
    assert at[0] <= over < at[0] + 16 * 64
    held[1] = lou.Slot(rect, pr.ops[1].place, spans[rect], areas=((0, at[1], 0x100, 7),))
    pf = lou.plan([sd, rect, flng], held, spans, pool)                      # (its code's place; its area: key 7's place)
    assert not pf.refused and [o.kind for o in pf.ops] == [lou.LOAD]
    ff = [lou.Op(lou.AREA_OP, pf.ops[0].slot, 0, at[1]), pf.ops[0]]
    return pl.ops, code, at, pr.ops, ff, over


def record_at(LD, ws: list[int], k: int) -> int:
    """the word index of unit K's header in library words WS (zero words before each skipped)"""
    at, seen = LD.LIB_HDR, -1
    while True:
        if ws[at] == LD.UNIT_MAGIC:
            seen += 1
            if seen == k:
                return at
            at += LD.UNIT_HDR + ws[at + 3] + 3 * ws[at + 4] + ws[at + 6] + (ws[at + 7] >> 8)
        else:
            at += 1


def stale_before(LD, lou) -> dict[int, int]:
    """what the boot before left in DDR (case stale): its empty library, its LIB_READY word, a request page of its own"""
    lib = LD.lib_ddr()
    req = lou.pack(5, [lou.Op(lou.LOAD, 0, 0, lou.blocks()[0][0])])
    return {**{lib + 4 * k: w for k, w in enumerate((LD.LIB_MAGIC, LD.VERSION, 0, 0, 0))},
            LD.ready_ddr()[0] + LD.LIB_READY_AT: LD.LIB_READY,
            **{lou.req_ddr() + 4 * k: w for k, w in enumerate(req)}}


def copy_plan(LD, lou):
    """the copy case's units and plan: every unit in one request (a RIFT genie's areas planned as the ColdFire plans them),
    as many as the pool's SLOTS and blocks hold. (The 2.0 + effects merge, 2026-12-17: 36 units, past SLOTS (32), and in
    this order MD-R found no block: while there are more than SLOTS the smallest of the others leaves, while one is refused
    the largest; RIFT's and MACHINEDRUM's two, the last copies, always stay. 2026-12-19: and the two whose shared area
    PARA's pass reads: with RIFT's ten they had left too, and the case checked an area no unit had.)"""
    spans = {k: lou.span(LD.unit_record(k)[3]) for k in range(len(LD.all_units()))}
    md = {LD.unit_index(n) for n in LD.MG.UNITS} if LD.MG.ENABLED else set()
    keep = md | {k for k, name in enumerate(LD.all_units()) if name in LD.PARA_UNITS}
    units = list(range(len(LD.all_units())))
    while True:
        areas = {k: lou.needs_of(LD.unit_areas(k)[0]) for k in units}
        pl = lou.plan(units, {}, spans, lou.blocks(), areas=areas)
        if not pl.refused and len(units) <= lou.SLOTS:
            return units, pl
        cand = sorted((k for k in units if k not in keep and not LD.is_rift(k)), key=lambda k: spans[k])
        if not cand:                       # (2026-12-19: RIFT's ten take more L2 than the pool has: 393 KB of 249)
            cand = sorted((k for k in units if LD.is_rift(k)), key=lambda k: spans[k] + sum(n.total for n in areas[k]))
        units.remove(cand[0] if len(units) > lou.SLOTS else cand[-1])


def restart_before(LD) -> dict[int, int]:
    """what a restart after a build with the same tables leaves in DDR (case restart): the boot before's READY page (the
    magic and sum are there from the start, as in every case), its LIB_READY and empty library, and its tables with one
    bit of the L1 part's words gone 1 -> 0 (RESTART_FLIP, as on the DN2)"""
    k, bit = RESTART_FLIP
    l1 = LD._words(LD.l1_image())
    assert l1[k] & bit, "RESTART_FLIP names a bit the L1 part does not set"
    lib = LD.lib_ddr()
    return {**{lib + 4 * j: w for j, w in enumerate((LD.LIB_MAGIC, LD.VERSION, 0, 0, 0))},
            LD.ready_ddr()[0] + LD.LIB_READY_AT: LD.LIB_READY, LD.l1_ddr() + 4 * k: l1[k] & ~bit}


def script(LD, lou, case: str) -> list[tuple]:
    """CASE's steps once the loader serves: a request waits for the one before it to be DONE. Kinds: ("req", ops [, raw
    words]), ("t0", type), ("filt", track 0's filter type), ("rev", the Reverb TYPE word), ("note",), ("wait", blocks), ("rec", record, field 0), ("mdma", what, value), ("rest",) (until
    no voice slot sounds TRX-SD's type: lou.in_use on PERC's TYPES_OFF and RESTS_OFF)"""
    from dnfw.inserts import design as D
    sd, rect = 0, LD.unit_index("RECT")
    spans = {k: lou.span(LD.unit_record(k)[3]) for k in range(len(LD.all_units()))}
    pool = lou.blocks()
    a0 = lou.plan([sd], {}, spans, pool).ops[0].place
    if case in ("pick", "stale", "abi"):
        return [("req", [lou.Op(lou.LOAD, 0, sd, a0)]), ("note",)]
    if case == "tables":
        return sharc_tabroom.script(LD, lou)
    if case == "moved":
        return [("req", [lou.Op(lou.LOAD, 3, sd, pool[1][0])]), ("note",)]
    if case == "reloc4k":
        place, _rec, limit = grown_plan(LD, lou)
        return [("req", [lou.Op(lou.LOAD, 3, sd, place)], None, limit), ("note",)]
    if case == "copy":
        units, pl = copy_plan(LD, lou)
        return [("mdma", "hold", 2), ("req", pl.ops)]
    if case == "switch":
        r0 = lou.first_fit([(a0, a0 + spans[sd])], spans[rect], pool)
        return [("req", [lou.Op(lou.LOAD, 0, sd, a0)]), ("note",), ("wait", 3),
                ("req", [lou.Op(lou.UNLOAD, 0, sd), lou.Op(lou.LOAD, 1, rect, r0)]),
                ("t0", 5), ("wait", 2), ("req", [lou.Op(lou.UNLOAD, 0, sd)]), ("wait", 3)]
    if case == "rests":
        return [("req", [lou.Op(lou.LOAD, 0, sd, a0)]), ("note",), ("wait", 3),
                ("req", [lou.Op(lou.UNLOAD, 0, sd)]), ("rest",), ("req", [lou.Op(lou.UNLOAD, 0, sd)]), ("wait", 3),
                ("req", [lou.Op(lou.LOAD, 0, sd, a0)]), ("note",), ("wait", 6)]
    if case == "filtuse":
        svf, fdn = LD.unit_index("SVF"), LD.unit_index("FDN8")
        pl = lou.plan([sd, svf, fdn], {}, spans, pool, areas={fdn: lou.needs_of(LD.unit_areas(fdn)[0])}).ops
        gone = [lou.Op(lou.UNLOAD, 1, svf), lou.Op(lou.UNLOAD, 2, fdn)]
        return [("filt", 7), ("rev", 0), ("req", pl), ("note",), ("wait", 3), ("req", gone), ("rev", REV_STOCK), ("rest",),
                ("req", gone), ("wait", 3)]
    if case == "insuse":
        return [("req", [lou.Op(lou.LOAD, 2, rect, a0)]), ("rec", 5, D.RECT), ("wait", 2),
                ("req", [lou.Op(lou.UNLOAD, 2, rect)]), ("rec", 5, 0), ("wait", 2), ("req", [lou.Op(lou.UNLOAD, 2, rect)]),
                ("wait", 3)]
    if case == "patch":
        return [("req", [lou.Op(lou.LOAD, 0, rect, a0)])]
    if case == "wide":
        ops = wide_plan(LD, lou)
        (s0, u0), (s1, u1) = ((o.slot, o.unit) for o in ops if o.kind == lou.LOAD)
        gone = [lou.Op(lou.UNLOAD, s0, u0), lou.Op(lou.UNLOAD, s1, u1)]
        return [("req", ops), ("t0", WIDE_SLOTS_T[0]), ("note",), ("wait", 5), ("t0", WIDE_SLOTS_T[1]), ("note",), ("wait", 5),
                ("req", gone), ("t0", 5), ("wait", 2), ("req", gone[1:]), ("wait", 3)]
    if case == "lamplive":
        out = []
        for k, _name in lamplive_units(LD, lou):
            ops = lamplive_plan(LD, lou, k)
            load = next(o for o in ops if o.kind == lou.LOAD)
            out += [("req", ops, None, lamplive_limit(LD, lou, lamp_library()[1][k])), ("wait", 2),
                    ("req", [lou.Op(lou.UNLOAD, load.slot, k)]), ("wait", 2)]
        return out
    if case == "rift":
        ops, types = rift_plan(LD, lou), list(rift_types(LD))
        gone = [lou.Op(lou.UNLOAD, o.slot, o.unit) for o in ops if o.kind == lou.LOAD]
        last = [o for o in gone if o.unit == rift_units(LD)[-1]]
        play = [x for t in types for x in (("t0", t), ("note",), ("wait", 6))]
        return [("req", ops), *play, ("req", gone), ("t0", 5), ("wait", 2), ("req", last), ("wait", 3)]
    if case == "areas":
        ops, code, at, rops, fops, over = area_plan(LD, lou)
        load = next(o for o in ops if o.kind == lou.LOAD)
        a1 = lou.Op(lou.AREA_OP, 0, 1, at[1])
        fill = {a: A_FILL for a in range(at[0], at[0] + 16 * 64, 4)} | {a: A_FILL for a in range(at[1], at[1] + 0x100, 4)}
        return [("req", [load]),                                                          # W_AREA: no AREA op
                ("req", [lou.Op(lou.AREA_OP, 0, 0, at[0] + 4), a1, load]),                # W_AREA: misaligned
                ("req", [lou.Op(lou.AREA_OP, 0, 0, lou.DDR_POOL[0][0]), a1, load]),       # W_AREA: not its pool
                ("req", [lou.Op(lou.AREA_OP, 0, 0, code), a1, load]),                     # W_AREA: over its code
                ("req", [lou.Op(lou.AREA_OP, 0, 4, at[0]), load]),                        # W_AREA: area 4
                ("poke", fill), ("req", ops), ("wait", 2),                                # the planner's: LIVE
                ("req", [rops[0], lou.Op(lou.LOAD, 1, rops[1].unit, over)]),              # W_OVER: on its L2 area
                ("req", rops), ("wait", 2),                                               # key 7's grant: LIVE
                ("req", fops), ("wait", 2)]                                               # key 8 there: W_AREA
    if case == "hostile":
        hi_a = pool[0][1]
        bad_sum = lou.pack(1, [lou.Op(lou.LOAD, 0, sd, a0)])
        bad_sum[3] ^= 1
        return [("req", [], bad_sum),                                                    # W_REQ
                ("req", [lou.Op(lou.LOAD, 40, sd, a0)]),                                 # W_SLOT
                ("req", [lou.Op(7, 0, sd, a0)]),                                         # W_KIND
                ("req", [lou.Op(lou.LOAD, 0, 99, a0)]),                                  # W_UNIT
                ("req", [lou.Op(lou.LOAD, 0, sd, 0x20000000)]),                          # W_PLACE (outside)
                ("req", [lou.Op(lou.LOAD, 0, sd, a0 + 0x20)]),                           # W_PLACE (not on 0x100)
                ("req", [lou.Op(lou.LOAD, 0, sd, hi_a - 0x100)]),                        # W_PLACE (past block A's end)
                ("req", [lou.Op(lou.UNLOAD, 4, sd)]),                                    # W_NOTLIVE
                ("mdma", "busy", 1), ("req", [lou.Op(lou.LOAD, 0, sd, a0)]), ("mdma", "busy", 0),     # W_DMA
                ("mdma", "hold", lou.DMA_BLOCKS + 4), ("req", [lou.Op(lou.LOAD, 0, sd, a0)]),         # W_DMATMO
                ("mdma", "hold", 0),
                ("mdma", "fail", 1), ("req", [lou.Op(lou.LOAD, 0, sd, a0)]),                          # W_DMAERR
                ("mdma", "corrupt", 1), ("req", [lou.Op(lou.LOAD, 0, sd, a0)]),                       # W_SUM
                ("req", [lou.Op(lou.LOAD, 0, sd, a0)]),                                  # the one good LOAD
                ("req", [lou.Op(lou.LOAD, 0, rect, a0 + 0x1000)]),                       # W_BUSY (slot 0 LIVE)
                ("req", [lou.Op(lou.LOAD, 1, sd, a0 + 0x1000)]),                         # W_DUP
                ("req", [lou.Op(lou.LOAD, 1, rect, a0 + 0x100)])]                        # W_OVER
    return []


REV_AT, REV_STOCK = 0xA28, 0x100            # the frame's Reverb TYPE (dnfw.fdn8.program TYPE_WORD, its low half), stock's value
AREAS_WHY = ("W_AREA", "W_AREA", "W_AREA", "W_AREA", "W_AREA", None, "W_OVER", None, "W_AREA")
HOSTILE_WHY = ("W_REQ", "W_SLOT", "W_KIND", "W_UNIT", "W_PLACE", "W_PLACE", "W_PLACE", "W_NOTLIVE", "W_DMA", "W_DMATMO",
               "W_DMAERR", "W_SUM", None, "W_BUSY", "W_DUP", "W_OVER")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--json", default=None)
    p.add_argument("--only", default=",".join(CASES))
    p.add_argument("--refs", type=pathlib.Path, default=None,
                   help="(cases run apart) the empty and pick runs' references: written when those run, read otherwise")
    p.add_argument("--own-refs", action="store_true",
                   help="(the gate's step per case) each case makes the references it is compared with itself")
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from dnfw.image import bootstream as BS
    from dnfw.md import voice as V
    from dnfw.perc import machines as PM
    from dnfw.sampler import machines as SM
    from dnfw.waverider import dsp, ldserve, ldtables, loader as LD, lou
    m2 = M.m2
    dk = M.m1.Digikit(a.digikit)
    M.fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    assert LD.ENABLED and LD.UNITS == ("TRX-SD",)
    k_sd = PM.NAMES.index("TRX-SD")
    assert V.ALL[k_sd].NAME == "TRX-SD"
    # the L1 part where the boot part copies it (the runner decodes code from its loaded image only; the boot part calls it in
    # the block it copies it: the same bytes, already there)
    base = BS.insert_before_final(dsp.section7(stock), BS.block(
        dsp.dm_to_load(LD.X_DM), LD.l1_image() + bytes(4 * LD.L1_TAIL)))
    n_l1, n_body = len(LD.l1_image()) // 4 + LD.L1_TAIL, LD.BODY_BYTES // 4
    table_ranges = LD.table_ranges()
    code_ranges = [x for x in LD.x2_ranges() if x not in table_ranges]   # stock's lookup (ldtables)
    pool = lou.blocks()
    l2_regions = [(lou.POOL_A[0], lou.POOL_A[1]), *pool[1:]]
    skip = syncs(LD)
    orig_fixups = M.fixups

    def fixups(hooks=None):
        f = orig_fixups(hooks)
        f.skips.update(skip)
        return f
    M.fixups = fixups

    def code_image(st) -> "M.Image":
        """the stream, then what the DSP holds where code runs from: the L1 part, wr_ld, ldr2 and the pool's blocks, the
        dispatch tables (the caches' stand-in)"""
        word = functools.partial(w32, m2, st)
        extra = BS.block(dsp.dm_to_load(LD.X_DM), b"".join(struct.pack("<I", word(LD.X_DM + 4 * i)) for i in range(n_l1)))
        extra += BS.block(LD.LDR2_DM, b"".join(struct.pack("<I", word(LD.LDR2_DM + 4 * i)) for i in range(n_body)))
        for lo, hi in l2_regions + table_ranges:
            extra += BS.block(lo, b"".join(struct.pack("<I", word(x)) for x in range(lo, hi, 4)))
        for lo, hi in code_ranges:
            extra += BS.block(dsp.dm_to_load(lo), b"".join(struct.pack("<I", word(x)) for x in range(lo, hi, 4)))
        return M.Image(dk, BS.insert_before_final(base, extra))

    why: dict = {}

    def handler_path(r, b):
        """the handler's path before the per-block call (the entry mark, the debug monitor's mailbox, wr_ld), which
        run_blocks does not run; a run that does not come back to the call is recorded"""
        sub = r.fresh_call(dsp.EMARK_SW, return_address=RETURN_SW, regs={"M14": 1})
        fix = M.fx.Fixups()
        fix.skips.update(skip)
        fix.hooks.update(env["mdma"].hooks(env["at"], m2, M.fx))   # MDMA1 (MdmaModel)
        res = M.fx.run(sub, 20_000_000, fix, stop_at=[RETURN_SW])
        env["hp_instr"][b] = res[2] if len(res) > 2 else None   # (reloc4k) this path's instructions, wr_ld's in it
        if res[0] != "stop" and "block" not in why:
            at = res[1].pc_sw if res[0] == "halt" else res[1]
            why.update({"block": b, "how": res[0], "pc": hex(at), "reason": str(getattr(res[1], "reason", "")),
                        "last": [hex(x) for x in list(fix.last)[-16:]]})
        r.state.overlay = sub.state.overlay

    def pages(st):
        """the loader's page in the link's transmit ring, as the ColdFire reads it (lou.c lou_in): page 0 or 1, or None"""
        for pg in (SM.TDM_TX, SM.TDM_TX + 0x800):
            u = [((m2.word(st, pg + 4 * (16 * (i >> 1) + 14 + (i & 1))) or 0) >> 8) & 0xFFFF for i in range(16)]
            w14 = m2.word(st, pg + 4 * 14) or 0
            if (w14 >> 24) == SM.TDM_TAG and u[0] == SM.MBX_MAGIC and (u[1] & 0xF000) == LD.OUT_TAG:
                names = LD.PAGE1 if (u[1] >> 8) & 0xF else LD.PAGE
                return {"page": (u[1] >> 8) & 0xF, "ST": u[1] & 0xFF,
                        **{n: (u[2 + 2 * k] | u[3 + 2 * k] << 16) & (LAMPS if n == "LIVE" else 0xFFFFFFFF)
                           for k, n in enumerate(names)}}
        return None

    env = {"M": M, "m2": m2, "LD": LD, "lou": lou, "dsp": dsp, "dk": dk, "base": base, "why": why,
           "handler_path": handler_path, "pages": pages, "code_image": code_image, "table_ranges": table_ranges,
           "at": {**labels(LD, "ldr", LD.LDR2_SW), **labels(LD, "ldr2", ldserve.x2_sw()), **labels(LD, "ldrt", ldtables.boot_sw())},
           "k_sd": k_sd, "t_genie": LD.MACHINE_GENIES["TRX-SD"], "built_in": builtin_render_sw(LD, k_sd), "hp_instr": {}}
    env["sound"], env["machines"] = M.m4.init_sound(a.image)
    results, numbers = {}, {}
    if "moved" in a.only.split(","):                # the relocation lists complete (scripts/reloc_proof.py)
        import reloc_proof
        results["relocs"] = reloc_proof.prove(0x30000)
        for c, ok in results["relocs"].items():
            print(("PASS " if ok else "FAIL ") + f"[relocs] {c}", flush=True)
    refs: dict = {"empty": [], "pick": [], "built": {}}
    if a.refs and a.refs.exists():                  # (a run of empty and pick before, on this same tree)
        refs.update(pickle.loads(a.refs.read_bytes()))
    M.OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        env["snap"], env["m2mach"] = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        for case in [c for c in CASES if c in a.only.split(",")]:
            why.clear()
            run = run_case(case, env)
            rows = run["rows"]
            if case == "tables" and not run["halt"]:
                refs.update(own_refs(case, len(rows), env))
            elif a.own_refs and case in AS_EMPTY + AS_BUILT + AS_PICK and not run["halt"]:
                why.clear()
                refs = {"empty": [], "pick": [], "built": {}, **own_refs(case, len(rows), env)}
            results[case] = judge(LD, lou, case, run, refs)
            if case == "empty":
                refs["empty"] = [r["bits"] for r in rows]
                refs["built"] = run["tables"]
            if case == "pick":
                refs["pick"] = [r["bits"] for r in rows]
                refs["pick_settled"] = run["settled"]
            if a.refs and case in ("empty", "pick"):     # (merged: empty and pick may run apart, side by side)
                cur = pickle.loads(a.refs.read_bytes()) if a.refs.exists() else {}
                cur.update({k: refs[k] for k in (("empty", "built") if case == "empty" else ("pick", "pick_settled"))})
                a.refs.write_bytes(pickle.dumps(cur))
            numbers[case] = {"halt": run["halt"], "settled": run["settled"], "log": run["log"], "copies": run["copies"], "mdma": run["mdma"],
                             "rows": [{k: v for k, v in r.items() if k not in ("bits", "slots")} for r in rows]}
            for c, ok in results[case].items():
                print(("PASS " if ok else "FAIL ") + f"[{case}] {c}", flush=True)
            if run["halt"]:
                print(f"[{case}] halt: {run['halt']}", flush=True)
            print(f"[{case}] settled at block {run['settled']}; answers: {run['log']}; MDMA1 copies: {run['mdma']}", flush=True)
            print(f"[{case}] ST/LIVE/LOADING/PH/INV by block: "
                  + " ".join(f"{r['ST']}/{r['LIVE']:x}/{r['LOADING']:x}/{r['PH']}/{r['INV']}" for r in rows), flush=True)
            print(f"[{case}] unit/built-in render hits by block: "
                  + " ".join(f"{r['unit']}/{r['builtin']}" for r in rows), flush=True)
    M.fixups = orig_fixups
    numbers["library"] = {"bytes": len(LD.library()), "units": list(LD.all_units()),
                          "code words": [LD.unit_record(k)[3] for k in range(len(LD.all_units()))],
                          "pool blocks": [[hex(lo), hex(hi)] for lo, hi in pool], "grow": lou.GROW}
    print(json.dumps(numbers["library"]), flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": results, "numbers": numbers}, indent=1, default=str))
    bad = [f"[{case}] {c}" for case, cs in results.items() for c, ok in cs.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          f"PASS: load on use: the genies copied into L2 by MDMA1, served, refused and unloaded as asked ({len(results)} runs)",
          flush=True)
    return 1 if bad else 0


_LOAD_BLOCKS: dict[int, int] = {}


def load_blocks(k: int) -> int:
    """the blocks unit K's LOAD may take: LOAD_BLOCKS (take, copy, the cache steps, patches, margin), then its verify (CHUNK
    words a block), its relocations (lou.RCHUNK a block) and the clear of its areas (PH 6, CHUNK words a block; FDN8's 28 KB
    takes 14, 2026-12-18) with one block for each area, cleared or not (ldareas x_aclr steps on once a call; 2026-12-19: copy's
    six RIFT units with three areas each took 2 blocks more apiece than the bound; the request needs 268 by its phases,
    the bound was 261). Measured (copy, lamp-syn 2026-12-16): 7 for a small unit,
    29 for DRUM (4,134 words, 453 relocations), 37 for PLAITS (7,330 words, 522); bound here 9, 31, 39. A unit index
    outside the library (hostile's W_UNIT) gets LOAD_BLOCKS"""
    from dnfw.waverider import loader as LD, lou, reloc
    if k == wide_units(LD)[1]:                                 # (wide) CONTOUR's second copy
        k = wide_units(LD)[0]
    if not 0 <= k < len(LD.all_units()):
        return LOAD_BLOCKS
    if k not in _LOAD_BLOCKS:
        areas, refs = LD.unit_areas(k)
        clear = sum(-(-a.total() // (4 * LD.CHUNK)) for a in areas if a.kind != reloc.A_CONST and not a.flags & reloc.F_NOZERO)
        _LOAD_BLOCKS[k] = (LOAD_BLOCKS + max(0, -(-LD.unit_record(k)[3] // LD.CHUNK) - 1)
                           + max(0, -(-(len(LD.relocs(k)) + len(refs)) // lou.RCHUNK) - 1) + clear + len(areas))
    return _LOAD_BLOCKS[k]


SETTLE_MARGIN = 10                          # blocks after the library settles before copy's request is served


def settle_blocks(n_units: int) -> int:
    """the block the library settles at (ST 5): wr_ld waits (ST 0, 3 blocks), sums the library CHUNK words a block
    (ST 1), indexes one unit a block (ST 2) and is ready one block later, then copies stock's tables (TAB_BLOCKS). Measured (2.0, 17 units, 168,224 B): ST 5 at
    block 104 = 3 + 83 + 17 + 1; the 1.x libraries settled near block 62, the old fixed bound"""
    from dnfw.waverider import loader as LD
    return 3 + -(-len(LD.library()) // (4 * LD.CHUNK)) + n_units + 1 + TAB_BLOCKS


def blocks(n_units: int) -> int:
    """the blocks a case may run (and empty's reference, which every built-in case is compared with): copy LOADs all
    N_UNITS in one request after the library settles (settle_blocks), then AFTER"""
    return max(MAX_BLOCKS, settle_blocks(n_units) + SETTLE_MARGIN + sum(load_blocks(k) for k in range(n_units)))


def stuck_after(ops) -> int:
    """the blocks a request of OPS may take before the run is called stuck: STUCK, or each LOAD's load_blocks, and one for
    each AREA op (the loader takes an op a block: ORGAN's and STRATA's request, 2 LOADs and 4 AREAs, 64 blocks, 2026-12-19)"""
    from dnfw.waverider import lou
    return max(STUCK, 4 + sum(load_blocks(o.unit) if o.kind == lou.LOAD else o.kind == lou.AREA_OP for o in (ops or ())))


def own_refs(case: str, n_rows: int, env: dict) -> dict:
    """(--own-refs) CASE's references made here, only as long as it needs: empty or pick for the N_ROWS blocks CASE ran; for
    the tables alone, empty until its library has settled. One that halts is no reference: {} (judge() then fails)"""
    if case == "tables":                                       # (the same frames, nothing asked of the loader)
        return {"tabref": run_case("tabref", env, n_rows)["rows"]}
    which = "pick" if case in AS_PICK else "empty"
    settled = settle_blocks(len(env["LD"].all_units())) + 1
    n = max(n_rows if case in AS_EMPTY + AS_PICK else 0, settled if case in AS_BUILT else 0)
    if not n:
        return {}
    ref = run_case(which, env, n)
    print(f"[{case}] its reference: {which}, {len(ref['rows'])} blocks, settled at {ref['settled']}, halt {ref['halt']}", flush=True)
    if ref["halt"] or (case in AS_BUILT and ref["settled"] is None):
        return {}
    return {which: [r["bits"] for r in ref["rows"]], "built": ref["tables"], f"{which}_settled": ref["settled"]}


def run_case(case: str, env: dict, n_max: int | None = None) -> dict:
    """one case's run, block by block; the ColdFire's part (the library, script()'s steps) between blocks. N_MAX: no more
    blocks than this (own_refs)"""
    from dnfw.inserts import design as D
    M, m2, LD, lou, dsp = env["M"], env["m2"], env["LD"], env["lou"], env["dsp"]
    state = M.init_on(env["snap"], env["m2mach"], M.Image(env["dk"], env["base"]), warm=True, loader=True)
    m2.poke(state.state, dsp.TWIN_FLAG_DM, dsp.TWIN_MAGIC)
    first = (stale_before(LD, lou) if case == "stale" else restart_before(LD) if case == "restart" else
             {LD.body_ddr() + 4 * 10: LD._words(LD.body_image())[10] ^ 1} if case == "bootbad" else {})
    for addr, w in first.items():                   # (bootbad: a word of wr_ld's in the tables, in before READY)
        m2.poke(state.state, addr, w)
    t0 = env["t_genie"] if case in GENIE_CASES else 5
    sets = {}                                       # (filtuse) "filt", "rev": what the frame says besides
    trig_at = [] if case in GENIE_CASES else list(REF_TRIGS)
    steps = list(script(LD, lou, case))
    model = env["mdma"] = MdmaModel()
    rows, halt, settled, seen, log = [], None, None, (0, 0), []
    seq, waiting, asked_at, wait_until, done_at = 0, None, 0, 0, None
    rest_since = None                               # (rests) the block the ("rest",) step began waiting
    off_at = None                                   # the block that step let track 0's note go at
    why = env["why"]
    watch = sharc_tabroom.Watch(env, case) if case in sharc_tabroom.CASES else None
    tab_frame = sharc_tabroom.frames(env["sound"], env["machines"]) if watch else None
    n_blocks = n_max or (lamplive_blocks(LD, lou) if case == "lamplive" else blocks(len(LD.all_units())))
    limit = STUCK
    for b in range(n_blocks + (REST_MAX if case in ("rests", "filtuse") else 0)):
        st = state.state
        word = functools.partial(w32, m2, st)
        if rest_since is not None and not sounding(m2, st, env["t_genie"]):
            rest_since = None
        if rest_since is not None and b > rest_since + REST_MAX:
            halt = f"block {b}: no voice rested after {REST_MAX} blocks"
            break
        if b == DELIVER - 1 and case == "restart":             # (restart) this boot's tables, over the boot before's
            m2.poke(st, LD.l1_ddr() + 4 * RESTART_FLIP[0], LD._words(LD.l1_image())[RESTART_FLIP[0]])
        if b == DELIVER:                                       # the ColdFire's library, then READY's page
            for addr, w in library(LD, case).items():
                m2.poke(st, addr, w)
            m2.poke(st, LD.ready_ddr()[0] + LD.LIB_READY_AT, LD.LIB_READY)
        if settled is not None and word(LD.S["ST"]) == LD.ST_DONE:   # the ColdFire's part: one step at a time
            if waiting is not None and word(LD.S["DONE"]) == waiting:
                log.append({"block": b, "seq": waiting, **{n: word(LD.S[n]) & (LAMPS if n == "LIVE" else 0xFFFFFFFF)
                                                           for n in ("REFUSED", "WHY", "LIVE", "LOADING", "INUSE")}})
                waiting = None
            while waiting is None and steps and b >= wait_until and rest_since is None:
                step = steps.pop(0)
                if step[0] == "req":                    # ("req", ops [, raw words or None [, its block limit]])
                    words = step[2] if len(step) > 2 and step[2] is not None else lou.pack(seq + 1, step[1])
                    seq = words[1]
                    for k, w in enumerate(words):
                        m2.poke(st, lou.req_ddr() + 4 * k, w)
                    waiting, asked_at, limit = seq, b, step[3] if len(step) > 3 else stuck_after(step[1])
                elif step[0] == "t0":
                    t0 = step[1]
                elif step[0] in ("filt", "rev"):
                    sets[step[0]] = step[1]
                elif step[0] == "note":
                    trig_at.append(b + 1)
                    off_at = None
                elif step[0] == "wait":
                    wait_until = b + step[1]
                elif step[0] == "rest":
                    rest_since = off_at = b
                elif step[0] == "poke":
                    for addr, w in step[1].items():
                        m2.poke(st, addr, w)
                elif step[0] == "rec":
                    m2.poke(st, D.TABLE + 4 * D.FIELDS * step[1], step[2])
                else:
                    setattr(model, step[1], step[2] if step[1] == "hold" else bool(step[2]))   # hold fail corrupt busy
            if waiting is None and not steps and done_at is None and b >= wait_until and rest_since is None:
                done_at = b
        if done_at is not None and b >= done_at + AFTER and case not in ("empty", "tabref"):   # (the references: every block)
            break
        if waiting is not None and b > asked_at + limit:
            halt = f"block {b}: request {waiting} not DONE after {limit} blocks"
            break
        blk = {"unit": 0, "builtin": 0}
        hooks = {env["built_in"]: lambda r, blk=blk: blk.__setitem__("builtin", blk["builtin"] + 1),
                 M.m4.UNPACK: lambda r, b=b: env["handler_path"](r, b)}
        for sw in unit_render_sws(LD, lou, m2, st, 0):          # TRX-SD's render wherever a slot holds it in L2
            hooks[sw] = lambda r, blk=blk: blk.__setitem__("unit", blk["unit"] + 1)
        if case == "wide":                                      # (wide) which slot's unit runs, and how loud track 0 is
            blk.update({f"w{t}": 0 for t in WIDE_SLOTS_T})
            for t, sw in zip(WIDE_SLOTS_T, wide_entry_sws(LD, lou)):
                hooks[sw] = lambda r, blk=blk, t=t: blk.__setitem__(f"w{t}", blk[f"w{t}"] + 1)
        if case == "rift":
            hooks.update(rift_hooks(LD, lou, M, m2, st, blk))
        if watch:
            hooks.update(watch.hooks(b))
        if case == "rests":                                     # (rests) its render at its place, LIVE or freed
            blk["old"] = 0
            old_sw = place_render_sw(LD, 0, lou.plan([0], {}, {0: lou.span(LD.unit_record(0)[3])}, lou.blocks()).ops[0].place)
            prev = hooks.get(old_sw)
            hooks[old_sw] = lambda r, blk=blk, prev=prev: (blk.__setitem__("old", blk["old"] + 1),
                                                           prev(r) if prev else None)

        def frame(_b, b=b, t0=t0, sets=dict(sets), off_at=off_at):
            if watch:
                return tab_frame(-1 if settled is None else b - settled)
            f = M.base_frame(env["sound"], env["machines"], t0=t0, overrides=M.perc_words(env["k_sd"]), trigger=b in trig_at)
            if t0 in WIDE_SLOTS_T:
                wide_frame(f, M)
            if case == "rift" and t0 in rift_types(LD):
                rift_frame(f, M, rift_types(LD)[t0])
            if "filt" in sets:
                f.header(M.FR.FILTER, 0, sets["filt"])
            if "rev" in sets:
                f.put(REV_AT, sets["rev"])
            if off_at is not None and b >= off_at:              # the note let go: the AMP's release at 0, one note-off
                f.param(0, AMP_REL, 0)
                if b == off_at:
                    f.trigger(0, masks=OFF_MASKS)
            return f.to_bytes()
        res = M.run_blocks(state, frame, 1, extra_hooks=hooks)
        if not res.get("ok") or why:
            halt = f"block {b}: {res.get('halt') or dict(why)}"
            break
        state = res["state"]
        st = state.state
        word = functools.partial(w32, m2, st)
        row = {n: word(LD.S[n]) for n in ("BOOT", "ST", "LIVE", "LOADING", "REFUSED", "WHY", "INUSE", "DONE", "INV",
                                          "TRIES", "BLOCKS", "CNT_U", "CNT_B", "PH")}
        row["TAB"], row["LIVE"] = row["LIVE"] >> lou.TAB_SLOT, row["LIVE"] & LAMPS    # (stock's tables' slot apart)
        row["LOOK"] = word(LD.lookup_dm(env["t_genie"]))
        if case in ("rests", "filtuse"):                        # a voice slot sounds 58; a slot's word names 58
            from dnfw.perc import program as PP
            row["sounding"] = int(sounding(m2, st, env["t_genie"]))
            row["named"] = int(any(word(PP.MNM_SCRATCH + PP.TYPES_OFF + 4 * u) == env["t_genie"] for u in range(16)))
        row["slots"] = [word(lou.slot_ddr(s)) for s in range(lou.SLOTS)]
        row["page"] = env["pages"](st)
        row["ld_instr"] = env["hp_instr"].get(b)          # the handler path before the call: wr_ld's instructions with it
        n, o, s = M.perc_exact(res)
        row["block"] = b
        row.update({"voices": n, "out_diff": o, "state_diff": s, **blk, "bits": res["buffer_bits"][0][0], "t0": t0,
                    **({"tab": watch.block(res)} if watch else {})})
        rows.append(row)
        print(f"  [{case}] block {b}: " + " ".join(f"{k} {v}" for k, v in row.items() if k not in ("bits", "slots")),
              flush=True)
        if (row["BOOT"], row["INV"]) != seen:                  # the cache steps ran: their stand-in
            seen = (row["BOOT"], row["INV"])
            img = env["code_image"](st)
            state.data = img.memory
            state.state = dataclasses.replace(st, concrete=img.memory)
            state._cache = {}
        if settled is None and (row["ST"] in (LD.ST_DONE, LD.ST_BADLIB, LD.ST_L1, LD.ST_X2) or row["BOOT"] == LD.BOOT_BAD):
            settled = b
            if row["ST"] != LD.ST_DONE:
                done_at, steps = b, []
    st = state.state
    tables = {x: (m2.word(st, x) or 0) & 0xFFFFFFFF for lo, hi in env["table_ranges"] for x in range(lo, hi, 4)}
    look = LD.lookup_dm(env["t_genie"])
    tables[look] = (m2.word(st, look) or 0) & 0xFFFFFFFF
    mem = {}
    if case == "areas":                             # the area entries, the areas' first words, the moved fields
        _ops, code, at, _r, _f, _o = area_plan(LD, lou)
        _recs, offs = area_records(LD)
        look = [lou.apair_ddr(s) + 4 * w for s in range(3) for w in range(lou.APAIR_WORDS)]
        look += [at[0] + 4 * w for w in range(16 * 16)] + [at[1] + 4 * w for w in range(64)]
        look += [code + o + d for o in offs for d in (-2, 0, 2, 4, 6)] + [lou.slot_ddr(0) + 16]
        mem = {x: (m2.word(st, x & ~3) or 0) & 0xFFFFFFFF for x in look if x % 4 == 0}
    if case == "reloc4k":                           # the grown unit's code words where wr_ld left it
        place, rec, _limit = grown_plan(LD, lou)
        mem = {place + 4 * j: (m2.word(st, place + 4 * j) or 0) & 0xFFFFFFFF for j in range(rec[3])}
    if case == "copy":                              # (2026-12-18) where PARA's pass found its shadows' pool
        from dnfw.engines.analog2 import para
        mem = {para.POOLP: (m2.word(st, para.POOLP) or 0) & 0xFFFFFFFF}
    if case == "restart":                           # the two parts where the boot part put them
        n1, n2 = len(LD.l1_image()) // 4, len(LD._w4(LD._obj("ldr"))) // 4
        look = [LD.X_DM + 4 * j for j in range(n1)] + [LD.LDR2_DM + 4 * j for j in range(n2)]
        mem = {x: (m2.word(st, x) or 0) & 0xFFFFFFFF for x in look}
    return {"rows": rows, "halt": halt, "settled": settled, "log": log, "tables": tables, "copies": model.copies,
            "mdma": model.log, "mem": mem}


def place_render_sw(LD, k: int, place: int) -> int:
    """the sw of unit K's render entry when the unit sits at L2 PLACE"""
    return LD.unit_entries(k)["render"] - LD.ddr_sw(LD.unit_place(k)) + 0xB80000 + (place - 0x20000000) // 2


def wide_entry_sws(LD, lou) -> list[int]:
    """(wide) the sw of each copy's entry at the place the plan gives it"""
    c = wide_units(LD)[0]
    at = LD.unit_entries(c)[LD.RIFT_STEP] - LD.ddr_sw(LD.unit_place(c))
    return [at + 0xB80000 + (o.place - 0x20000000) // 2 for o in wide_plan(LD, lou) if o.kind == lou.LOAD]


def unit_render_sws(LD, lou, m2, st, k: int) -> list[int]:
    """the sw of unit K's render entry at each L2 place a slot (LOADING or LIVE) holds it"""
    out = []
    for s in range(lou.SLOTS):
        w = [(m2.word(st, lou.slot_ddr(s) + 4 * i) or 0) & 0xFFFFFFFF for i in range(3)]
        if w[0] in (lou.S_LOADING, lou.S_LIVE) and w[1] == k:
            out.append(place_render_sw(LD, k, w[2]))
    return out


def sounding(m2, st, t: int) -> bool:
    """(rests) a voice slot sounds type T, as wr_ld's x_inuse reads it: PERC's TYPES_OFF and RESTS_OFF (lou.in_use)"""
    from dnfw.perc import program as PP
    from dnfw.waverider import lou
    types = [(m2.word(st, PP.MNM_SCRATCH + PP.TYPES_OFF + 4 * u) or 0) & 0xFFFFFFFF for u in range(16)]
    rests = [(m2.word(st, PP.MNM_SCRATCH + PP.RESTS_OFF + 4 * u) or 0) & 0xFFFFFFFF for u in range(16)]
    return lou.in_use(t, types, rests, PP.MNM_REST_AT)


def judge(LD, lou, case: str, run: dict, refs: dict) -> dict[str, bool]:
    rows, halt, settled, log = run["rows"], run["halt"], run["settled"], run["log"]
    out = {"every block returns": halt is None and settled is not None,
           "every block's TRX-SD output and state = the model's": bool(rows) and all(
               r["out_diff"] == 0 and r["state_diff"] == 0 for r in rows)}
    if not out["every block returns"]:
        return out
    last = rows[-1]

    def slot_state(s: int) -> int:
        return last["slots"][s]                # (each slot's state word)

    def same_as(ref: list, what: str) -> None:
        n = min(len(rows), len(ref))
        out[f"the same output words as {what}, block for block"] = (
            n == len(rows) and all(rows[b]["bits"] == ref[b] for b in range(n)))

    def same_after_settle(ref: list, ref_settled: int | None) -> None:
        """(abi) pick's words: the same before pick's library settled, and from then on later by the blocks the longer
        library takes to arrive (its extra chunks), every block that both runs hold"""
        chunk = 4 * LD.CHUNK
        extra = -(-len(LD.library_words(records=abi_records(LD))) * 4 // chunk) - (-(-len(LD.library()) // chunk))
        d = None if ref_settled is None else settled - ref_settled
        ok = d is not None and d == extra and d >= 0 and len(ref) > ref_settled + d and all(
            rows[b]["bits"] == ref[b] for b in range(ref_settled)) and all(
            rows[b + d]["bits"] == ref[b] for b in range(ref_settled, min(len(ref), len(rows) - d)))
        out[f"the same output words as pick's (the keyed library's unit), block for block, {d} block(s) later from the "
            f"library's settling (its extra chunks: {extra})"] = ok

    def tables_as_built(skip=frozenset()) -> bool:
        built = refs["built"]
        diff = [(hex(x), hex(w), hex(run["tables"].get(x, -1))) for x, w in built.items()
                if x not in skip and run["tables"].get(x) != w]
        if diff:
            print(f"[{case}] table words not as built (address, built, now): {diff[:12]}", flush=True)
        return bool(built) and not diff

    if case == "tables":
        return {**out, **sharc_tabroom.judge(LD, lou, run, refs["tabref"])}
    if case == "bootbad":
        out["BOOT_BAD: the boot part refuses a wr_ld that does not sum; ST 0, nothing LIVE"] = (
            (last["BOOT"], last["ST"], last["LIVE"]) == (LD.BOOT_BAD, 0, 0))
        same_as(refs["empty"], "the no-lamp run's (empty)")
        return out
    out[f"wr_ld waits (ST 0) until this boot's library, block {DELIVER}"] = (
        len(rows) > DELIVER and all(r["ST"] == LD.ST_WAIT for r in rows[:DELIVER]))
    if case in ("badsum", "badhdr"):
        out["ST 6 (library refused), nothing LIVE, no copy, type 58 silent (4)"] = (
            last["ST"] == LD.ST_BADLIB and last["LIVE"] == 0 and run["copies"] == 0 and all(r["LOOK"] == 4 for r in rows))
        if case == "badsum":
            out[f"after {LD.TRIES} tries"] = last["TRIES"] == LD.TRIES
        same_as(refs["empty"], "the no-lamp run's (empty)")
        return out
    out["BOOT_OK, ST 5 (serving)"] = (last["BOOT"], last["ST"]) == (LD.BOOT_OK, LD.ST_DONE)
    if case == "lamplive":
        return {**out, **judge_lamplive(LD, lou, log)}
    if case == "restart":
        l1, code = LD._words(LD.l1_image()), LD._words(LD._w4(LD._obj("ldr")))
        want = {LD.X_DM + 4 * j: w for j, w in enumerate(l1)} | {LD.LDR2_DM + 4 * j: w for j, w in enumerate(code)}
        diff = [(hex(x), hex(w), hex(run["mem"].get(x, -1))) for x, w in want.items() if run["mem"].get(x) != w]
        if diff:
            print(f"[{case}] words not as built where the boot part copied them (address, built, now): {diff[:12]}",
                  flush=True)
        out["the L1 part at X_DM and wr_ld at LDR2_DM as built: copied from this boot's tables, not the boot before's"] = (
            bool(run["mem"]) and not diff)
        booted = next((b for b, r in enumerate(rows) if r["BOOT"] == LD.BOOT_OK), None)
        out[f"the boot part copies only once this boot's READY page is in (block {DELIVER})"] = booted == DELIVER
        same_as(refs["empty"], "the no-lamp run's (empty)")
        return out
    pg = [r["page"] for r in rows if r["page"]]
    if case == "empty":
        from dnfw.waverider import mdgenie as MG
        if MG.ENABLED:                         # (2.0 stage 4) MACHINEDRUM's render (with its count) is MD-R's: no lamp, silent
            out["no unit: nothing LIVE, nothing loaded, never a unit; type 5 silent without the md lamp (CNT_B stays 0)"] = (
                last["LIVE"] == 0 and run["copies"] == 0 and all(r["unit"] == 0 for r in rows)
                and all(r["CNT_B"] == 0 for r in rows))
        else:
            out["no unit: nothing LIVE, nothing loaded, the built-in plays (CNT_B moving), never a unit"] = (
                last["LIVE"] == 0 and run["copies"] == 0 and all(r["unit"] == 0 for r in rows)
                and last["CNT_B"] > rows[len(rows) // 2]["CNT_B"])
        out["both pages go out (OUT_TAG page 0 and page 1)"] = {0, 1} <= {p["page"] for p in pg}
        return out
    live = next((b for b, r in enumerate(rows) if r["LIVE"]), None)
    if case in ("pick", "moved", "stale", "abi", "reloc4k"):
        slot = 3 if case in ("moved", "reloc4k") else 0
        if case == "reloc4k":
            judge_reloc4k(LD, lou, run, out)
        out["the request DONE, nothing refused; the slot LIVE, its LIVE bit, nothing LOADING, one copy"] = (
            len(log) == 1 and log[0]["REFUSED"] == 0 and last["LIVE"] == 1 << slot and last["LOADING"] == 0
            and slot_state(slot) == lou.S_LIVE and run["copies"] == 1)
        out["type 58's lookup word: 4 (silent) before LIVE, 5 (PERC's) from LIVE on"] = (
            live is not None and all(r["LOOK"] == 4 for r in rows[:live]) and all(r["LOOK"] == 5 for r in rows[live:]))
        out["the unit's render runs from its L2 place after the note, MACHINEDRUM's built-in never"] = (
            live is not None and all(r["unit"] == 0 for r in rows[:live + 1]) and sum(r["unit"] for r in rows[live + 1:]) > 0
            and all(r["builtin"] == 0 for r in rows))
        out["the model checked the voice's blocks after LIVE"] = live is not None and sum(
            r["voices"] for r in rows[live + 1:]) > 0
        out["CNT_U moves as the render hits, CNT_B stays 0"] = (
            rows[-1]["CNT_U"] == sum(r["unit"] for r in rows) > 0 and all(r["CNT_B"] == 0 for r in rows))
        p1 = [p for p in pg if p["page"] == 1]
        out["page 1 goes out and reads the answer: DONE the request's seq, LIVE as the DSP's, REFUSED 0"] = bool(p1) and (
            p1[-1]["DONE"], p1[-1]["LIVE"], p1[-1]["REFUSED"]) == (log[0]["seq"], last["LIVE"], 0)
        if case == "moved":
            same_as(refs["pick"], "pick's (the unit at its block-A place)")
        if case == "abi":
            same_after_settle(refs["pick"], refs.get("pick_settled"))
        if case == "stale":
            out["the boot before's request page never served (DONE only this boot's seq 1)"] = (
                all(r["DONE"] in (0, 1) for r in rows) and log[0]["seq"] == 1)
        return out
    if case == "copy":
        n_units = len(copy_plan(LD, lou)[0])
        out[f"every genie LIVE ({n_units} of {len(LD.all_units())}: the pool's SLOTS), nothing refused, {n_units} copies, "
            "each held 2 blocks"] = (
            len(log) == 1 and log[0]["REFUSED"] == 0 and last["LIVE"] == (1 << n_units) - 1 and run["copies"] == n_units)
        from dnfw.engines.analog2 import para
        units, pl = copy_plan(LD, lou)         # (2026-12-18, the DSP room's option 4) ANALOG 2's and JUNO's shared area
        slots = {o.slot for o in pl.ops if o.kind == lou.LOAD and LD.all_units()[o.unit] in LD.PARA_UNITS}
        at = {o.place for o in pl.ops if o.kind == lou.AREA_OP and o.slot in slots}
        out["PARA's pass found its pool where the loader put ANALOG 2's and JUNO's shared area"] = (
            len(slots) == len(LD.PARA_UNITS) and len(at) == 1 and run["mem"] == {para.POOLP: next(iter(at))})
        from dnfw.waverider import mdgenie as MG
        if MG.ENABLED:                         # (2.0 stage 4) type 5 silent until MD-R is LIVE (the last copy), then MD-R plays
            full = next((j for j, r in enumerate(rows) if r["LIVE"] == (1 << n_units) - 1), len(rows))
            ref = refs["empty"]
            out["no machine unit runs, every genie LIVE before the run ends"] = (
                all(r["unit"] == 0 for r in rows) and last["CNT_U"] == 0 and full < len(rows))
            out["until every genie is LIVE the output words are the no-lamp run's (empty), block for block, type 5 silent "
                "(CNT_B 0; its notes come before MD-R is LIVE)"] = (
                len(ref) >= full and all(rows[j]["bits"] == ref[j] for j in range(full))
                and all(r["CNT_B"] == 0 for r in rows))
            print(f"[copy] every genie LIVE at block {full}, the request answered at block {log[0]['block'] if log else None}", flush=True)
        else:
            out["the built-in plays throughout, never a unit"] = all(r["unit"] == 0 for r in rows) and last["CNT_U"] == 0
            same_as(refs["empty"], "the no-lamp run's (empty), while every copy ran")
        return out
    if case == "switch":
        out["the UNLOAD of TRX-SD while track 0 plays it: refused (W_INUSE, op 0), INUSE bit 0; RECT LIVE (op 1)"] = (
            len(log) == 3 and log[1]["REFUSED"] == 1 and log[1]["WHY"] == lou.W_INUSE << 8 and log[1]["INUSE"] & 1 == 1
            and log[1]["LIVE"] == 0b11)
        out["track 0 on type 5: the UNLOAD done; RETIRED one block, then FREE; LIVE only RECT's slot"] = (
            len(log) == 3 and log[2]["REFUSED"] == 0 and last["LIVE"] == 0b10 and slot_state(0) == lou.S_FREE
            and any(r["slots"][0] == lou.S_RETIRED for r in rows))
        out["type 58's word back to 4; every dispatch word as built but RECT's genie entries"] = (
            last["LOOK"] == 4 and tables_as_built(frozenset(a for a, _m, _v in LD.patches(LD.unit_index("RECT")))))
        out["the unit played while LIVE (render hits)"] = sum(r["unit"] for r in rows) > 0
        return out
    if case == "rests":
        ok = len(log) == 4
        out["the UNLOAD while the note sounds: refused (W_INUSE, INUSE bit 0), TRX-SD still LIVE"] = ok and (
            log[1]["REFUSED"] == 1 and log[1]["WHY"] == lou.W_INUSE << 8 and log[1]["INUSE"] & 1 == 1
            and log[1]["LIVE"] & 1 == 1 and rows[log[1]["block"] - 1]["sounding"] == 1)
        out["the voice silent (rested), the slot's word still type 58, track 0 on 58: the UNLOAD done (silent voices "
            "let go)"] = ok and (
            log[2]["REFUSED"] == 0 and log[2]["LIVE"] & 1 == 0 and log[2]["INUSE"] & 1 == 0
            and rows[log[2]["block"] - 1]["sounding"] == 0 and rows[log[2]["block"] - 1]["named"] == 1
            and len({r["t0"] for r in rows}) == 1)
        back = next((b for b in range(log[2]["block"], len(rows)) if (rows[b]["LIVE"] | rows[b]["LOADING"]) & 1), None) \
            if ok else None
        freed = range(log[2]["block"], back) if back is not None else range(0)   # (until the LOAD again starts)
        out["nothing runs TRX-SD's freed place, type 58's word 4 (silent) while it is out"] = ok and all(
            rows[b]["old"] == 0 and rows[b]["LOOK"] == 4 for b in freed if b < len(rows)) and any(
            rows[b]["slots"][0] in (lou.S_RETIRED, lou.S_FREE) for b in freed if b < len(rows))
        out["the LOAD again (the normal request), a note: LIVE, the unit plays from L2 again"] = ok and (
            log[3]["REFUSED"] == 0 and last["LIVE"] & 1 == 1 and sum(r["unit"] for r in rows[log[3]["block"]:]) > 0
            and all(r["builtin"] == 0 for r in rows))
        return out
    if case == "filtuse":
        ok = len(log) == 3
        out["SVF and FDN8 LIVE (slots 1, 2) beside TRX-SD"] = ok and log[0]["REFUSED"] == 0 and log[0]["LIVE"] == 0b111
        out["the note sounding through SVF, the reverb send on FDN8: both UNLOADs refused (W_INUSE, INUSE bits 1, 2)"] = ok and (
            log[1]["REFUSED"] == 0b11 and log[1]["WHY"] == lou.W_INUSE << 8 and log[1]["INUSE"] == 0b110
            and log[1]["LIVE"] == 0b111 and rows[log[1]["block"] - 1]["sounding"] == 1)
        out["the voice silent (its filter still SVF), the send on stock's reverb: both done, TRX-SD alone LIVE"] = ok and (
            log[2]["REFUSED"] == 0 and last["LIVE"] == 0b001 and slot_state(1) == slot_state(2) == lou.S_FREE)
        out["every dispatch word as built but TRX-SD's"] = tables_as_built(
            frozenset(a for a, _m, _v in LD.patches(0)) | {LD.lookup_dm(LD.MACHINE_GENIES["TRX-SD"])})
        return out
    if case == "insuse":
        out["RECT LIVE; its UNLOAD with an insert record on RECT refused (W_INUSE); with the record cleared: done"] = (
            len(log) == 3 and log[0]["LIVE"] == 1 << 2 and log[1]["WHY"] == lou.W_INUSE << 8 and log[1]["LIVE"] == 1 << 2
            and log[2]["REFUSED"] == 0 and last["LIVE"] == 0)
        out["the genie table and every dispatch word as built after the UNLOAD"] = tables_as_built()
        return out
    if case == "patch":
        out["RECT's LOAD refused (W_PATCH), the slot FREE, nothing LIVE, every table word as built"] = (
            len(log) == 1 and log[0]["WHY"] == lou.W_PATCH << 8 and last["LIVE"] == 0 and slot_state(0) == lou.S_FREE
            and tables_as_built())
        same_as(refs["empty"], "the no-lamp run's (empty)")
        return out
    if case == "wide":
        import numpy as np
        ok = len(log) == 3
        out["both copies LIVE, on the runtime slots 64 and 95"] = ok and log[0]["REFUSED"] == 0 and log[0]["LIVE"] == 0b11
        a, b = WIDE_SLOTS_T
        on = {t: [r for r in rows if r["t0"] == t] for t in WIDE_SLOTS_T}      # (every block: the script waits for both LIVE)
        out["track 0 on 64: 64's unit runs every block, 95's never; on 95 the other way round; on 5 neither"] = (
            all(len(on[t]) >= 5 and all(r[f"w{t}"] == 1 and r[f"w{u}"] == 0 for r in on[t]) for t, u in ((a, b), (b, a)))
            and all(r[f"w{a}"] == r[f"w{b}"] == 0 for r in rows if r["t0"] == 5))

        def peak(rs: list) -> float:
            return max((float(np.abs(np.array(r["bits"], np.uint32).view(np.float32)).max()) for r in rs), default=0.0)
        out["each is heard on track 0 (a peak over 0.001)"] = all(peak(on[t]) > 0.001 for t in WIDE_SLOTS_T)
        out["the UNLOAD of both while track 0 sounds 95: 64's done, 95's refused (W_INUSE, op 1)"] = ok and (
            log[1]["REFUSED"] == 0b10 and log[1]["WHY"] == (lou.W_INUSE << 8 | 1) and log[1]["LIVE"] == 0b10)
        out["track 0 on type 5: 95's done; every dispatch word as built (RIFT's table silent again)"] = ok and (
            log[2]["REFUSED"] == 0 and last["LIVE"] == 0 and tables_as_built())
        return out
    if case == "rift":
        import numpy as np
        types, n = rift_types(LD), len(rift_units(LD))
        ok = len(log) == 3
        out[f"RIFT's {', '.join(types.values())} LIVE in one request"] = ok and log[0]["REFUSED"] == 0 and log[0]["LIVE"] == (1 << n) - 1
        on = {t: [r for r in rows if r["t0"] == t] for t in types}
        out["track 0 on each in turn: its unit and no other runs, every block; on 5 none"] = (
            all(len(on[t]) >= 6 and all(r["ran"] == [types[t]] for r in on[t]) for t in types)
            and all(r["ran"] == [] for r in rows if r["t0"] == 5))
        out["every block's words are the host model's on the DSP's memory, the areas where the loader put them"] = all(
            r["differ"] == 0 for r in rows)
        peaks = {types[t]: max((float(np.abs(np.array(r["bits"], np.uint32).view(np.float32)).max()) for r in on[t]), default=0.0)
                 for t in types}
        print(f"  [rift] the peaks on track 0: {peaks}", flush=True)
        out["each is heard on track 0 (a peak over 0.001; SILT is silent for 24 blocks, while its lines are cleared)"] = all(
            x > 0.001 for name, x in peaks.items() if name != "SILT")
        at = next(i for i, o in enumerate(o for o in rift_plan(LD, lou) if o.kind == lou.LOAD) if o.unit == rift_units(LD)[-1])
        out["the UNLOAD of all while the last sounds: the last refused (W_INUSE), the others done"] = ok and (
            log[1]["REFUSED"] == 1 << at and log[1]["WHY"] == (lou.W_INUSE << 8 | at) and bin(log[1]["LIVE"]).count("1") == 1)
        out["track 0 on type 5: the last done too; every dispatch word as built (RIFT's table silent again)"] = ok and (
            log[2]["REFUSED"] == 0 and last["LIVE"] == 0 and tables_as_built())
        return out
    if case == "areas":
        return judge_areas(LD, lou, run, out, last, refs, same_as)
    if case == "hostile":
        want = [None if n is None else getattr(lou, n) << 8 for n in HOSTILE_WHY]
        got = [e["WHY"] for e in log]
        out[f"every request answered (DONE), each refusal's WHY: {', '.join(n or 'ok' for n in HOSTILE_WHY)}"] = (
            len(log) == len(want) and all((g == 0 and wn is None) or g == wn for g, wn in zip(got, want)))
        out["the bad request: REFUSED all ones"] = bool(log) and log[0]["REFUSED"] == 0xFFFFFFFF
        out["no slot left LOADING; only the good LOAD's slot LIVE (slot 0); one copy landed whole"] = (
            last["LOADING"] == 0 and last["LIVE"] == 1
            and all(slot_state(s) == lou.S_FREE for s in range(1, lou.LAMP_SLOTS)))
        out["every table word as built but TRX-SD's genie entries and type 58's word"] = tables_as_built(
            frozenset(a for a, _m, _v in LD.patches(0)) | {LD.lookup_dm(LD.MACHINE_GENIES["TRX-SD"])})
        same_as(refs["empty"], "the no-lamp run's (empty)")
        return out
    return out


PH_RELOC = 4                                # wr_ld's relocation step (ldserve: 4 reloc)
# (reloc4k) measured 2026-12-28 on the sandbox (build e158bdc6): the 4,096 relocations spent 160 blocks in PH 4, not
# RELOC_MAX / RCHUNK = 128: 126 blocks of 3,122..3,209 runner instructions, 31 of 23,573..23,660 and 3 between; the LOAD
# took 184 blocks (122.7 ms at 2/3 ms a block). The bound: the measured count and 4 blocks of margin
RELOC4K_BLOCKS = 160 + 4


def judge_lamplive(LD, lou, log: list) -> dict[str, bool]:
    """(lamplive) each RIFT unit's LOAD then UNLOAD: their answers in that order"""
    units, out = lamplive_units(LD, lou), {}
    out[f"the release lamps' library: {len(lamp_library()[1])} units, {len(units)} of RIFT's"] = len(units) == len(LD.RIFT_UNITS)
    for i, (k, name) in enumerate(units):
        slot = next(o.slot for o in lamplive_plan(LD, lou, k) if o.kind == lou.LOAD)
        got, gone = (log[2 * i] if 2 * i < len(log) else None), (log[2 * i + 1] if 2 * i + 1 < len(log) else None)
        why = "no answer" if got is None else f"WHY {got['WHY']:#x} ({lou.WHY_TEXT.get(got['WHY'] >> 8, 'none')})"
        print(f"[lamplive] {name} (unit {k}, slot {slot}): {why}, LIVE {got['LIVE'] if got else 0:#x}", flush=True)
        out[f"{name} (the release library's unit {k}): its LOAD LIVE in slot {slot}, no reason"] = (
            got is not None and got["WHY"] == 0 and got["REFUSED"] == 0 and bool(got["LIVE"] >> slot & 1))
        out[f"{name}: its UNLOAD done, the slot free"] = (
            gone is not None and gone["WHY"] == 0 and not gone["LIVE"] >> slot & 1)
    return out


def judge_reloc4k(LD, lou, run: dict, out: dict) -> None:
    """(reloc4k, lamp ABI 1.2) the grown unit where wr_ld left it, the blocks its LOAD took, wr_ld's cost a block"""
    from dnfw.waverider import reloc
    rows, log = run["rows"], run["log"]
    place, rec, _limit = grown_plan(LD, lou)
    n, nr = rec[3], rec[6]
    want = reloc.place_record(struct.pack(f"<{len(rec)}I", *rec), place, LD.UNIT_HDR, l2=True)
    code = struct.unpack_from(f"<{n}I", want, 4 * LD.UNIT_HDR) if want else ()
    diff = [j for j in range(n) if run["mem"].get(place + 4 * j) != (code[j] if code else None)]
    out[f"the grown unit's {n} code words in L2 are reloc.place_record's at {place:#x}: all {nr} relocations moved "
        f"({len(diff)} words differ)"] = bool(code) and nr == reloc.RELOC_MAX and not diff
    done = log[0]["block"] if log else None
    busy = [r["block"] for r in rows if r["PH"] != 0 and (done is None or r["block"] <= done)]
    start = busy[0] if busy else None
    rel = [r for r in rows if r["PH"] == PH_RELOC]
    want_rel = -(-nr // lou.RCHUNK)
    load = None if start is None or done is None else done - start + 1
    out[f"its relocations took {len(rel)} blocks (at least {nr} / RCHUNK {lou.RCHUNK} = {want_rel}, at most "
        f"{RELOC4K_BLOCKS}, measured); the LOAD {load} blocks, {load * 2 / 3 if load else 0:.1f} ms at 2/3 ms a block"] = \
        want_rel <= len(rel) <= RELOC4K_BLOCKS and load is not None
    ri = [r["ld_instr"] for r in rel if r["ld_instr"] is not None]
    other = [r["ld_instr"] for r in rows if r["PH"] not in (0, PH_RELOC) and r["ld_instr"] is not None
             and start is not None and start <= r["block"] <= (done or r["block"])]
    full = ri[:-1] if len(ri) > 1 else ri
    # the frame guard's question: a relocating block costs no more than a block every LOAD already has (its copy and
    # verify, as a 1.1 LOAD); the frame guard reserves that one
    out[f"wr_ld's path a relocation block: {min(full) if full else 0}..{max(full) if full else 0} runner instructions "
        f"({len(full)} full blocks), never above the LOAD's other blocks' worst ({max(other) if other else 0})"] = \
        bool(full) and bool(other) and max(ri) <= max(other)
    print(f"[reloc4k] numbers: code words {n}, relocations {nr}, LOAD blocks {load} (from {start} to {done}), relocation "
          f"blocks {len(rel)}, wr_ld path instructions a relocation block {sorted(set(ri))}, other LOAD blocks "
          f"{sorted(other)}", flush=True)


def field32(mem: dict, at: int) -> int:
    """the 32-bit field (reloc.FIELD32) of the 48-bit instruction at byte AT, from word-addressed MEM"""
    from dnfw.waverider import reloc as RL
    b = b"".join(mem[a].to_bytes(4, "little") for a in range(at & ~3, (at & ~3) + 8, 4))[at % 4:at % 4 + 6]
    return sum(b[x] << 8 * i for i, x in enumerate(RL.FIELD32))


def judge_areas(LD, lou, run: dict, out: dict, last: dict, refs: dict, same_as) -> dict[str, bool]:
    log, mem = run["log"], run["mem"]
    _ops, code, at, rops, _f, _o = area_plan(LD, lou)
    _recs, offs = area_records(LD)
    want = [0 if n is None else getattr(lou, n) for n in AREAS_WHY]
    got = [e["WHY"] >> 8 for e in log]                         # (its low byte: the op refused)
    out[f"every request answered, each WHY: {', '.join(n or 'ok' for n in AREAS_WHY)}"] = len(log) == len(want) and got == want
    out["TRX-SD (slot 0) and RECT (slot 1) LIVE, FLNG's slot 2 FREE, nothing LOADING"] = (
        last["LIVE"] == 0b11 and last["LOADING"] == 0 and last["slots"][2] == lou.S_FREE)

    def ent(s: int, j: int) -> tuple[int, ...]:
        return tuple(mem[lou.apair_ddr(s) + 4 * (4 * j + w)] for w in range(4))
    crec = mem[lou.slot_ddr(0) + 16]
    n, p, nr = _recs[0][3], _recs[0][4], _recs[0][6]
    con = crec + 4 * (LD.UNIT_HDR + n + 3 * p + nr) + 8 * 3
    out["TRX-SD's entries: L2 (place, + 16 x 64, 0), L1 (key 7's place, + 0x100, 7), const (its bytes in the record, + 8)"] = (
        ent(0, 0) == (at[0], at[0] + 16 * 64, 0, 0) and ent(0, 1) == (at[1], at[1] + 0x100, 7, 0)
        and ent(0, 2) == (con, con + 8, 0, 0) and ent(0, 3) == (0, 0, 0, 0))
    out["RECT's entry: key 7's grant, the same place"] = ent(1, 0) == (at[1], at[1] + 0x100, 7, 0)
    out["TRX-SD's L2 area cleared (not NOZERO)"] = all(mem[at[0] + 4 * w] == 0 for w in range(16 * 16))
    out["its L1 area (NOZERO, shared) as it was"] = all(mem[at[1] + 4 * w] == A_FILL for w in range(64))
    out["both data references moved to the L2 area's place (a word in, half a word in)"] = (
        len(offs) == 2 and offs[0] % 4 == 2 and offs[1] % 4 == 0
        and all(field32(mem, code + o) == at[0] + ref for o, ref in zip(offs, A_REFS)))
    same_as(refs["empty"], "the no-lamp run's (empty)")
    return out


def builtin_render_sw(LD, k: int) -> int:
    """the sw the render dispatch table's entry for machine K jumps to (the built-in render body)"""
    from dnfw.waverider import dsp
    tsw, span = LD.table_entries()["render"]
    sws = {"perc": dsp.PERC_SW, **{n: sw for n, (_a, _s, sw) in dsp.PERC_SPANS.items()}}
    be = bytes.fromhex(json.loads((LD.SHARC / f"{span}.json").read_text())["object_parcels_be"])
    off = 2 * (tsw + 3 * k - sws[span])
    assert be[off:off + 3] == b"\x06\x3e\x00", be[off:off + 6].hex()
    return int.from_bytes(be[off + 3:off + 6], "big")


def syncs(LD) -> dict[int, int]:
    """the runner does not decode SYNC (a write-buffer drain, nothing to model without caches): pc -> the next"""
    from dnfw.waverider import ldserve
    out = {}
    for name, sw in (("ldrl1", LD.X_SW), ("ldr", LD.LDR2_SW), ("ldrb", LD.LDR_SW), ("ldr2", ldserve.x2_sw())):
        d = json.loads((LD.SHARC / f"{name}.json").read_text())
        offs = d["instruction_offsets"]
        src = [x.split("//", 1)[0].strip() for x in (LD.SHARC / f"{name}.asm").read_text().splitlines()]
        src = [t for t in src if t and not t.startswith(".") and not t.endswith(":")]
        assert len(src) == len(offs), (name, len(src), len(offs))
        for i, t in enumerate(src):
            if t == "SYNC;":
                out[sw + offs[i] // 2] = sw + offs[i + 1] // 2 if i + 1 < len(offs) else sw + len(d["object_parcels_be"]) // 4
    return out


if __name__ == "__main__":
    raise SystemExit(main())
