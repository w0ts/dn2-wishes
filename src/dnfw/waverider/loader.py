"""The 2.0 loader, stage 2 milestone 1 (docs/design/dsp-load/plugins.md, on-demand.md): genie code that arrives after
boot, checked, copied into DDR's VISA window and made live by patching the machine dispatch tables.

What M1 does, and only that:
  units     a genie's DSP unit is a machine's four step bodies (render, trig, host, init), emitted by the PERC program a
            second time into its own span `u_<slug>`, resolved at its place in DDR's VISA window (unit_places: packed from POOL_DM):
            jumps back into the base (the step's end, the shared helpers) are absolute, so the unit runs only at that
            place. The built-in copy stays in the base: the runner holds the unit to it, bit for bit.
  library  the units follow the tables in DDR (M2: the ColdFire puts them there from the lamps, csrc/sampler/lamps.c):
            a header, then each unit's header, code and patches (LIB_* below), with its own sum. library() is this
            build's own (TRX-SD's unit), for the runner and the lamp tests
  wr_ldrb  the boot part (ldrb.asm, the only part in the boot stream: at LDR_DM, PERC's old top 4 KB, the probe's place),
            entered at mbx.asm's exit every block, jumping on to the per-block call. Its first block clears LIB_READY
            (BOOT_ARMED; M3's DN2 round: a restart keeps the boot before's library in DDR). Once the tables are READY with this
            build's sum and this boot's LIB_READY (BOOT_STALE: the boot before's READY page is not enough), in one block:
            the L1 part (tables -> X_DM) and wr_ld (tables -> LDR2_DM, in the same L2 span)
            copied, both summed where they landed, the cache steps called (probe 4: written L2 code runs after them):
            BOOT = BOOT_OK, and from the next block on it jumps to wr_ld. A copy that does not sum: BOOT_BAD, nothing more
            (the built-in machines play on). Probe 4's road (its gate in the stream, its main shipped in the tables): the
            boot stream is capped (lzma7.MAX) and had no room for the whole loader
  wr_ld    the resident loader (ldr.asm, copied to LDR2_DM by wr_ldrb), entered from wr_ldrb every block once BOOT_OK. One
            phase a block, CHUNK words at most:
              0 wait   this boot's library (LIB_READY in READY's page: the boot part cleared it in the DSP's first
                       block, the ColdFire writes it after the library), then its header
              1 sum    the library's body, CHUNK words a block; a wrong sum: again from 0 (TRIES at most, then 6)
              2 unit   the unit's header checked (its place inside the pool, its sizes inside the library)
              3 copy   library -> its place, CHUNK words a block
              4 verify its place summed again; then every patch checked (inside a dispatch table), written
                       (word = word & mask | value), the cache steps run (ldrl1.asm in L1: the D-cache written back,
                       the I-cache invalidated, as probe 4 measured them on the DN2), INV + 1, LIVE bit k
              5 done; 6 library refused; 7 the L1 part changed (stops for good)
            A refused unit (a place or a patch outside, a copy that does not sum): REFUSED bit k, its tables untouched.
"""

from __future__ import annotations

import functools
import json
import pathlib
import re
import struct

from . import syngenie as SG
from . import mdgenie as MG
from ..sampler import dt2lamp as DT

ENABLED = True
UNITS = ("TRX-SD",)                         # M1: the machines built a second time as units (voice.ALL names)
# 2.0 stage 3 item 7 (2026-12-13): each machine unit is a machine genie on a type of its own (dnfw.engines.machines
# GENIE_TYPES: TRX-SD on 58). Its patches write its genie slot's four dispatch entries (dnfw.md.voice GENIES), not the
# built-in machine's (M1's), and then the DSP's machine lookup word of its type, from the MIDI machine's silent slot to
# PERC's (LOOKUP_ON): with no lamp the type stays reserved, silent. The built-in TRX-SD (MACHINEDRUM's TYPE) is untouched
MACHINE_GENIES = {"TRX-SD": 58}
LOOKUP_ON = 5                               # dnfw.waverider.dsp SMP_ENGINE_SLOT: PERC's slot
assert set(MACHINE_GENIES) == set(UNITS)
# 2.0 stage 3 (docs/design/dsp-load/plugins.md 10, item 1): the insert genies, whose DSP code is a unit only (the base keeps
# no built-in copy): dnfw.inserts.design.GENIE, by name. Their places follow the machine units' (unit k = UNITS, then these)
# (item 6, 2026-12-13) FLNG and FILT, back from af578ecb as genies; (stage 4, 2026-12-15) the other voice inserts after them
# (dnfw.inserts.design.GENIE, whose order this is: the genie table's and the units')
from ..inserts import design as _INSD
INS_UNITS = tuple(_INSD.NAMES[y] for y in _INSD.GENIE)
# (2.0, RIFT: claude/lamp-rift) RIFT's machine genies, each a unit of its own span (u_<slug>, RIFT's generator) whose one
# patch is its type's entry in the RIFT walk's genie table (span "rift": wr_rift_gtab, then wr_rift_gt_<type>, one 48-bit
# JUMP each, RIFT_TYPES' range); no lookup word (the base maps RIFT_TYPES to its slot for good). Empty until the rift
# agent fills it
# (stage 4 family 2) the post pass's genies (CHOR, WIDE, JUNO: dnfw.inserts.post) after the voice ones: their genie table is
# inspost.asm's (wr_ip_gtab), the voice ones' inserts.asm's (wr_in_gtab)
POST_UNITS = tuple(_INSD.NAMES[y] for y in _INSD.POST_GENIE)
# (stage 4 family 6) the send engines FDN8 and XDLY (also the bus inserts'), each called through its own host's one-entry genie
# table (fdn8.asm's wr_fdn_gtab, xdly.asm's wr_xdl_gtab; not LIVE: the send is stock's, the bus insert passes dry)
BUS_UNITS = tuple(_INSD.NAMES[y] for y in _INSD.BUS_GENIE)
VOICE_UNITS = tuple(n for n in INS_UNITS if n not in POST_UNITS + BUS_UNITS)
assert INS_UNITS == VOICE_UNITS + POST_UNITS + BUS_UNITS, INS_UNITS
# (stage 4 family 4) the A2 filter models (dnfw.engines.analog2.filters.design GENIE_MODELS: SVF LADR OTA DIOD MS20), each a
# unit a2f.asm's one copy of the models (wr_a2f_half) calls through its own genie table (wr_a2f_gtab), placed after the
# insert genies'. A model with no lamp: wr_a2f_gnone (the slot passes unfiltered, the User's default). FILTER 2's ANALOG
# types run the same copy, so the same units. Their genie word: lou.FILT_KEY + the ColdFire filter type (7..11)
from ..engines.analog2.filters import design as _A2D
FILT_UNITS = tuple(_A2D.GENIE_MODELS)
assert not set(FILT_UNITS) & set(INS_UNITS + UNITS), FILT_UNITS
# (stage 4 family 5) FILTER 2's pass (dnfw.filter2.program unit_program), called through f2.asm's genie table
# (wr_f2_gtab, one entry, to wr_f2_gnone as built: FILTER 2 does nothing, the chain is stock's). Its genie word: lou.F2_KEY
from ..filter2 import design as _F2D
F2_UNITS = ("FILTER2",) if _F2D.BUILT and _F2D.GENIE and _A2D.BUILT_MODELS else ()
TABLE_UNITS = INS_UNITS + FILT_UNITS + F2_UNITS   # the genies called through a host's genie table (one entry a step)
# (2.2.0) CMP3, the 3-band master compressor (dnfw.cmp3): a genie of the wish-fx lamp, called through cmp3.asm's one-entry
# genie table (wr_cm3_gtab; not LIVE: the stock compressor). Placed after every other unit (all_units), so no unit's link
# place moves. Its genie word: lou.CMP3_KEY
from ..cmp3 import design as _C3D
CMP3_UNITS = ("CMP3",) if _C3D.GENIE else ()
HOSTS = {"inserts": ("in", VOICE_UNITS), "inspost": ("ip", POST_UNITS), "a2f": ("a2f", FILT_UNITS),
         "f2": ("f2", F2_UNITS),            # object -> its label prefix, its genies
         **{n.lower(): (n.lower()[:3], (n,)) for n in BUS_UNITS},     # (family 6) fdn8 "fdn", xdly "xdl"
         "cmp3": ("cm3", CMP3_UNITS)}
FALL_HOSTS = ("f2", *(n.lower() for n in BUS_UNITS), "cmp3")    # their table's one entry is reached by falling through


def host_of(name: str) -> str:
    """the object whose genie table calls genie NAME (inserts, inspost, a2f, f2, fdn8, xdly or cmp3)"""
    return ("cmp3" if name in CMP3_UNITS else name.lower() if name in BUS_UNITS else "f2" if name in F2_UNITS else "a2f" if name in FILT_UNITS
            else "inspost" if name in POST_UNITS else "inserts")


INS_STEPS = ("values", "run")               # the insert pass's calls into a genie (dnfw.inserts.program.genie_call), in order
# (item 6) the steps each genie has (a subset of INS_STEPS, in its order): RECT moves its fields before the passes (values)
# and runs; FLNG and FILT only run. One genie-table entry a step a genie (gtab_sw)
INS_GENIE_STEPS = {"RECT": ("values", "run")}


RIFT_UNITS: tuple[str, ...] = ("CONTOUR", "SPALL", "ORGAN", "STRATA", "CONTACT", "CHORUS", "LIGATURE", "SILT", "JUNCTION", "FASCIA")    # (claude/lamp-rift) each one's entry: wr_rift_u_<name>
RIFT_TYPES = range(36, 48)                  # the walk's table: an entry each, 45 and 46 with no engine
# ... then the wide machines' runtime slots' (WIDE_SLOTS, 2026-12-18)
RIFT_TYPE = {"FASCIA": 36, "ORGAN": 37, "SILT": 38, "LIGATURE": 39, "JUNCTION": 40, "CONTOUR": 41, "SPALL": 42,
             "CONTACT": 43, "CHORUS": 44, "STRATA": 47}
RIFT_STEP = "rift"                          # its one table entry's step name
assert all(n in RIFT_TYPE for n in RIFT_UNITS)


def ins_steps(name: str) -> tuple[str, ...]:
    """insert genie NAME's steps (INS_GENIE_STEPS, else "run" alone)"""
    steps = INS_GENIE_STEPS.get(name, ("run",))
    assert all(s in INS_STEPS for s in steps) and list(steps) == sorted(steps, key=INS_STEPS.index), (name, steps)
    return steps


def gtab_order(host: str = "inserts") -> list[tuple[str, str]]:
    """HOST's genie table's entries in order: (genie, step) for each of its genies (HOSTS) and each of its steps"""
    return [(name, step) for name in HOSTS[host][1] for step in ins_steps(name)]


def fall_table(p, host: str, gnone: str) -> None:
    """(family 6) HOST's one-entry genie table where the code stands (a dsl Prog): the entry, a JUMP to GNONE, then GNONE's
    label (its code follows)"""
    order = gtab_order(host)
    assert host in FALL_HOSTS and len(order) == 1, (host, order)
    p.place(f"wr_{HOSTS[host][0]}_gtab")
    p.place(gtab_label(*order[0]))
    p.jump("", gnone)
    p.place(gnone)


INS_GENIE_ID = 0x100                        # a unit header's genie word for an insert genie: 0x100 + its type

SHARC = pathlib.Path(__file__).resolve().parents[3] / "csrc" / "waverider" / "sharc"

# -- where things are -------------------------------------------------------------------------------------------------
POOL_DM = 0x80A00000                        # DDR's VISA window (datasheet table 6): code fetch 0x80A00000..0x80FFFFFF
POOL_BYTES = 0x100000                       # M1's pool: 1 MiB of the window (free: dsp.ddr_spans)
SLOT = 0x8000                               # one unit a slot (M1: fixed places, no allocation): its link place only (load on use
                                            # relocates it into L2). (2.0 stage 4 family 4) 32 KB, 0x10000 until then: 20 units
                                            # (TRX-SD, 14 insert genies, 5 A2 models) passed the pool's 1 MiB (lamps.c W_RECORD)
LDR_DM = 0x200E9000                         # wr_ld: PERC's old top 4 KB (dsp.PERC_L2_SPAN), the probe's place
LDR_SPAN = 0x200EA000 - LDR_DM
LDR_SW = 0xB80000 + (LDR_DM - 0x20000000) // 2
X_DM = 0x26F800                             # L1 block 0 above stock's software stack (probe 3/4: free, code runs there)
X_SW = X_DM // 2
X_BYTES = 0x400                             # the L1 part's room
BOOT_ROOM = 0x200                           # wr_ldrb at LDR_DM; then wr_ld (copied at run time) at LDR2_DM, to the span's end
LDR2_DM = LDR_DM + BOOT_ROOM
LDR2_SW = 0xB80000 + (LDR2_DM - 0x20000000) // 2
BODY_BYTES = LDR_SPAN - BOOT_ROOM           # wr_ld's room in the span, and in the tables (zeros after its code)
BOOT_OK, BOOT_BAD = 0x544F4F42, 0xBAD0      # "BOOT"; a copy that did not sum
BOOT_ARMED = 0xA7ED                         # the boot part's first block ran: this boot's library word cleared (below)
# M3's DN2 round (2026-12-12): a restart keeps the pool's DDR, so the READY page and the library after the tables are the
# boot before's until the ColdFire sends its own (as the tables' READY: dnfw.sampler.machines TABLE_SUM_AT). The same
# build's READY sum matches, so wr_ld read the boot before's empty library at once and was done (ST 5, nothing LIVE)
# while this boot's, with its lamp, arrived after. The library has its own READY word: LIB_READY at READY's page +
# LIB_READY_AT, written by the ColdFire with the page (link.c K_READY: after every table and library byte), cleared by
# the boot part in the DSP's first block (BOOT 0 -> BOOT_ARMED: no READY of this boot can be there yet, the tables
# come first); wr_ld reads the library only once it is there again. Only the loader reads the word
LIB_READY = 0x59444C57                      # "WLDY" in memory
LIB_READY_AT = 8                            # its offset from TABLE_READY (after the magic and the tables' sum)
# BOOT_STALE (the main session's DN2 round, 2026-12-17, 2.0 b289acf5 after d2cd0ed2: BOOT_BAD, no lamp could load). Two
# builds with the same tables (the same READY sum) in a row: at the restart the boot before's READY page was still in DDR,
# so the boot part copied the L1 part and wr_ld in the DSP's FIRST block from the boot before's tables, before this boot's
# had come. Measured on the DN2 after it: X_DM's word 129 held 0x13020001 where the L1 part (and DDR, rewritten since by
# this boot's tables) hold 0x17020001, one bit gone 1 -> 0; every other word of both parts as built. The DDR the boot before
# left is not this boot's (inferred: a restart leaves it unrefreshed for a moment, so a bit can decay). So the boot part also
# waits for LIB_READY, which only THIS boot's READY page carries (it cleared the word in its first block): it copies from
# this boot's tables only. The emulator models it: scripts/sharc_loader_step.py case restart
# the words the ColdFire and the runner read, and those that must start at 0: the boot stream's zeroed save area (the probe's
# six words, 0x2de168..0x2de180: free since mbx gives its saves back before it jumps here); the rest in L1, each written
# before it is read
ZW = 0x2DE168
S = {n: ZW + 4 * k for k, n in enumerate(("ST", "BLOCKS", "LIVE", "REFUSED", "INV", "BOOT"))}
LDS = 0x26FF00                              # L1 (probe 4's RES_DM), above the L1 part's room
GENIE_COUNTS = 8                            # (2.0 stage 3, D5) one run count per insert genie (INS_UNITS order), CNT_G0..
# (stage 4) more insert genies than counters: the first GENIE_COUNTS count their runs (the L1 words up to LOU_W are full)
COUNTED = INS_UNITS[:GENIE_COUNTS]
S.update({n: LDS + 4 * k for k, n in enumerate(("POS", "SUM", "CUR", "K", "L1SUM", "TRIES", "CNT_U", "CNT_B",
                                                 "SEEN_UNITS", "SEEN_BODY", "SEEN_SUM",
                                                 *(f"CNT_G{i}" for i in range(GENIE_COUNTS))))})
# (SEEN_*: the library header's words as wr_ld took them, for the DN2 readout: scripts/loader_read.py --lib)
# 2.0 load on use (dnfw.waverider.lou, plugins.md 10.3): wr_ld's serving words, in L1 after the loader's (the store probe's
# RES words, which this build does not have: storeprobe.check_layout refuses the two together). PAGE1's first five words
# first, in its order. The rest: the op running (PH its step, OPJ, M, CSLOT, CREC, CN, CPLACE, WAITB), RET (a RETIRED
# slot + 1, FREE at the next block), and the DN2's measurements (2026-12-14, the User: the limit is set from the loader's
# cost measured with a heavy kit): T0 (EMUCLK at wr_ld's entry), LMAX / LLAST (wr_ld's cycles in a block with work, the
# most and the last), MKP (MARK0 at the last entry), FLC / FLP (this block's and the last block's flags: BUSY, CACHE) and
# the most cycles from MARK0 to the end of our voices (OURS_END) in a block: SP_IDLE (no loader work, not cold), SP_BUSY
# (loader work), SP_COLD (the block after the cache steps), NCOLD (cold blocks seen)
LOU_WORDS = ("DONE", "TAKEN", "LOADING", "WHY", "INUSE",
             "PH", "OPJ", "M", "CSLOT", "CREC", "CN", "CPLACE", "WAITB", "RET",
             "T0", "LMAX", "LLAST", "MKP", "FLC", "FLP", "SP_IDLE", "SP_BUSY", "SP_COLD", "NCOLD",
             "AJ", "APR", "AN", "ACON")         # (plugins.md 10.9) the area step: its area, the pairs in the record, A, const
LOU_W = 0x26FF50
S.update({n: LOU_W + 4 * k for k, n in enumerate(LOU_WORDS)})
FL_BUSY, FL_CACHE = 1, 2
# the DN2 readout (M1's test build): the render counts, unit and built-in (COUNT: emitted at the head of each copy of the
# units' render, dnfw.md.voice; zeroed when the tables are READY), and a page of the loader's words through the debug
# monitor's answer packet, as probes 2..4 sent theirs (MBX_UNITS: the seq OUT_TAG | page 0 | ST, then 7 words)
COUNT = True
OUT_EVERY = 4                               # a page every 4th block, when no answer is waiting (power of 2)
OUT_TAG = 0xC000
# (ST: the seq's low byte) two runs of words, page_program's: 5 from BLOCKS (BOOT: BOOT_OK, "BOOT" as little-endian ASCII,
# once the boot part ran), 2 from CNT_U. TRIES is not on the page: it moves only towards ST 6 (ST_BADLIB), which the page shows
PAGE = ("BLOCKS", "LIVE", "REFUSED", "INV", "BOOT", "CNT_U", "CNT_B")
PAGE_RUNS = ((PAGE[0], 5), (PAGE[5], 2))
assert [S[n] - S[PAGE[0]] for n in PAGE[:5]] == [0, 4, 8, 12, 16] and [S[n] - S[PAGE[5]] for n in PAGE[5:]] == [0, 4]
assert sum(n for _, n in PAGE_RUNS) == len(PAGE)
# (load on use) page 1, every other page: the request DONE and its answer, read by the ColdFire (csrc/sampler/lou.c lou_in)
PAGE1 = ("DONE", "TAKEN", "LOADING", "WHY", "INUSE", "LIVE", "REFUSED")
PAGE1_RUNS = ((PAGE1[0], 5), (PAGE1[5], 2))
assert [S[n] - S[PAGE1[0]] for n in PAGE1[:5]] == [0, 4, 8, 12, 16] and S["REFUSED"] - S["LIVE"] == 4
SAVE = 0x26FFC0                             # register saves (16 words)
SAVED = ("R12", "R13", "R14", "R15", "I4", "I2", "I3")           # (I2, I3: load on use, ldserve; I3 = I3_BASE)
SV = {r: SAVE + 4 * k for k, r in enumerate(SAVED)}
KEPT_SAVE = tuple(SAVE + 4 * k for k in range(8, 12))             # (ldtables.kept_lines) its registers,
KEPT_SEEN = SAVE + 4 * 12                   # and where stock's lookup read the tables the last time
assert len(SAVED) <= 8
assert all(LDS <= v < SAVE or ZW <= v < 0x2DE180 for v in S.values()) and SAVE + 4 * 16 <= 0x270000
assert len(set(S.values())) == len(S)
assert X_DM + X_BYTES <= LDS

CHUNK = 512                                 # words a block, at most, in one phase
TRIES = 3
MAX_PATCHES = 16
MAX_UNITS = 192                             # units in the library (lou.UIDX_WORDS); LIVE / REFUSED are a slot's bits
                                            # (2026-12-20: 64 until the store; ~6 a lamp, LAMP_MAX 32)
LIB_MAGIC = 0x42494C57                      # "WLIB" in memory
UNIT_MAGIC = 0x544E5557                     # "WUNT"
LIB_HDR = 5                                 # magic, version, units, body words, body sum
UNIT_HDR = 8                                # magic, genie id, place (DM), code words, patches, code sum, 0, 0
VERSION = 3                                 # (load on use) format 3: each record keeps its relocations, its header on 32 B

ST_WAIT, ST_SUM, ST_UNIT, ST_COPY, ST_VERIFY, ST_DONE, ST_BADLIB, ST_L1, ST_X2, ST_TABS = range(10)   # (3, 4: before load on
# use; 9, 2026-12-19: stock's WAVETONE and SWARMER tables copied to DDR, dnfw.waverider.ldtables, then 5)

# the cache control (PRM 32-2..32-4; probe 4 on the DN2: SHL1C_CFG 0x00010101, WBI then ICAINV makes written code run)
SHL1C_CFG = 0x3E000
DMCAWB, DMCAINV, DMCAEN, ICAINV, ICAEN = 1 << 15, 1 << 14, 1 << 8, 1 << 6, 1 << 0


def ddr_sw(dm: int) -> int:
    assert 0x80A00000 <= dm < 0x81000000
    return 0x800000 + (dm - 0x80A00000) // 2


def l2_dm(sw: int) -> int:
    return 0x20000000 + 2 * (sw - 0xB80000)


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def span_name(name: str) -> str:
    return f"u_{slug(name)}"


UNIT_ALIGN = 0x1000                         # (2.0, packed links) a unit's link room: its code's bytes, on 4 KB


class PlaceError(ValueError):
    """a unit's link range outside the pool's window, over another's, or its code past its room"""


_ROOM_CACHE: dict[str, tuple[tuple[int, int], int]] = {}


def unit_room(k: int) -> int:
    """(2.0, the merged lamps: 17 units did not fit 16 slots of SLOT) unit k's link room: its assembled code's bytes rounded
    up to UNIT_ALIGN; SLOT for a unit not assembled yet (gen_loader's first round, BOOTSTRAP: its fixpoint settles the
    places once every unit is assembled)"""
    path = SHARC / f"{span_name(all_units()[k])}.json"
    if not path.exists():
        return SLOT
    st = path.stat()
    key = (st.st_mtime_ns, st.st_size)
    hit = _ROOM_CACHE.get(str(path))
    if hit is None or hit[0] != key:
        n = len(_w4(_obj(span_name(all_units()[k]))))
        hit = (key, max(UNIT_ALIGN, -(-n // UNIT_ALIGN) * UNIT_ALIGN))
        _ROOM_CACHE[str(path)] = hit
    return hit[1]


def unit_places() -> list[tuple[int, int]]:
    """every unit's link range [place, place + room), packed in all_units() order from POOL_DM. Raises PlaceError when a
    range leaves the pool's window [POOL_DM, POOL_DM + POOL_BYTES) or overlaps another (wr_ld's index and lamps.c refuse
    such a unit; 2026-12-16: the 17th unit, MD-R, sat at POOL_DM + 16 SLOT, outside, and every check passed)"""
    check_names()
    out, at = [], POOL_DM
    for k in range(len(all_units())):
        room = unit_room(k)
        out.append((at, at + room))
        at += room
    check_places(out)
    return out


def check_places(ranges: list[tuple[int, int]]) -> None:
    """the build-time check of the link ranges: each inside the window, none over another"""
    names = all_units()
    for k, (lo, hi) in enumerate(ranges):
        if not (POOL_DM <= lo < hi <= POOL_DM + POOL_BYTES):
            raise PlaceError(f"{names[k]}'s link range {lo:#x}..{hi:#x} leaves the pool's window "
                             f"{POOL_DM:#x}..{POOL_DM + POOL_BYTES:#x}")
    s = sorted(zip(ranges, names))
    for ((lo0, hi0), n0), ((lo1, _hi1), n1) in zip(s, s[1:]):
        if lo1 < hi0:
            raise PlaceError(f"{n1}'s link range at {lo1:#x} overlaps {n0}'s ({lo0:#x}..{hi0:#x})")


def unit_place(k: int) -> int:
    return unit_places()[k][0]


def pool_room_left() -> int:
    """the window's bytes after the last unit's room (the lamps still to come link there)"""
    return POOL_DM + POOL_BYTES - unit_places()[-1][1]


def all_units() -> tuple[str, ...]:
    """every unit this build makes, in place order: the machine units (UNITS), the genies called through a host's
    genie table (TABLE_UNITS: the insert genies, the A2 models, FILTER 2), (2.0 stage 4) the wishes lamp's engines
    (dnfw.waverider.syngenie), RIFT's (RIFT_UNITS), then (2.0 stage 4) MACHINEDRUM's two (dnfw.waverider.mdgenie)"""
    return UNITS + TABLE_UNITS + SG.UNITS + RIFT_UNITS + (MG.UNITS if MG.ENABLED else ()) + DT2_UNITS + CMP3_UNITS


DT2_UNITS = (DT.UNIT,) if DT.ENABLED else ()   # (2.1) the sample engines' unit (dnfw.sampler.dt2lamp), placed last


def check_names() -> None:
    """(the 2.0 + effects merge) every unit's name, and so its span (u_<slug>.asm), is its own: the post insert JUNO and
    the wishes engine JUNO were both "JUNO" (u_juno.asm); the engine's unit is "JUNO-SYN" now (syngenie.UNIT_NAME)"""
    names = all_units()
    spans = [span_name(n) for n in names]
    assert len(set(spans)) == len(spans), sorted({n for n, sp in zip(names, spans) if spans.count(sp) > 1})


def is_insert(k: int) -> bool:
    """unit k is called through a host's genie table: an insert genie, (stage 4 family 4) an A2 filter model or (2.2.0) CMP3"""
    return len(UNITS) <= k < len(UNITS) + len(TABLE_UNITS) or is_cmp3(k)


def is_cmp3(k: int) -> bool:
    """(2.2.0) unit k is CMP3's (CMP3_UNITS), placed last"""
    return bool(CMP3_UNITS) and k == len(all_units()) - 1


def is_filter(k: int) -> bool:
    """(stage 4 family 4) unit k is an A2 filter model's"""
    return len(UNITS) + len(INS_UNITS) <= k < len(UNITS) + len(INS_UNITS) + len(FILT_UNITS)


def is_f2(k: int) -> bool:
    """(stage 4 family 5) unit k is FILTER 2's"""
    k0 = len(UNITS) + len(INS_UNITS) + len(FILT_UNITS)
    return k0 <= k < k0 + len(F2_UNITS)


def is_syn(k: int) -> bool:
    """(2.0 stage 4) unit k is one of the wishes lamp's engines (syngenie.UNITS)"""
    lo = len(UNITS) + len(TABLE_UNITS)
    return lo <= k < lo + len(SG.UNITS)


def is_rift(k: int) -> bool:
    """unit k is one of RIFT's (RIFT_UNITS)"""
    lo = len(UNITS) + len(TABLE_UNITS) + len(SG.UNITS)
    return lo <= k < lo + len(RIFT_UNITS)


def is_md(k: int) -> bool:
    """(2.0 stage 4) unit k is one of MACHINEDRUM's (mdgenie.UNITS), before the sample engines'"""
    lo = len(UNITS) + len(TABLE_UNITS) + len(SG.UNITS) + len(RIFT_UNITS)
    return lo <= k < lo + (len(MG.UNITS) if MG.ENABLED else 0)


def is_dt2(k: int) -> bool:
    """(2.1) unit k is the sample engines' (dnfw.sampler.dt2lamp), placed last but CMP3_UNITS"""
    return bool(DT2_UNITS) and k == len(all_units()) - 1 - len(CMP3_UNITS)


def unit_steps(k: int) -> tuple[str, ...]:
    """the dispatch steps unit k's patches enter: a machine genie's four, an insert genie's (ins_steps), an engine's own
    steps (dnfw.md.voice.syn_owned: not the host the Monomachine-style machines share), a RIFT unit's one (RIFT_STEP),
    MACHINEDRUM's unit's two (mdgenie.STEPS)"""
    from ..md import voice as V
    name = all_units()[k]
    if is_insert(k):
        return ins_steps(name)
    if is_syn(k):
        mach = [M.NAME for M in V.ALL].index(SG.machine(name))
        return tuple(st for st in STEPS if mach in V.syn_owned(st))
    if is_rift(k):
        return (RIFT_STEP,)
    if is_dt2(k):
        return (DT.STEP,)
    return MG.STEPS[name] if is_md(k) else STEPS


def unit_spans() -> dict[str, int]:
    """span name -> its sw (each unit resolved at its place)"""
    return {span_name(n): ddr_sw(unit_place(k)) for k, n in enumerate(all_units())} if ENABLED else {}


def ins_unit_spans() -> dict[str, int]:
    """the insert genies' spans -> their sw (scripts/gen_inserts_asm.py resolves them with inserts.asm)"""
    return {span_name(n): ddr_sw(unit_place(len(UNITS) + i)) for i, n in enumerate(INS_UNITS)} if ENABLED else {}


def bus_unit_spans() -> dict[str, int]:
    """(stage 4 family 6) FDN8's and XDLY's unit spans -> their sw (scripts/gen_fdn8_asm.py, gen_xdly_asm.py resolve them)"""
    return {s: sw for s, sw in ins_unit_spans().items() if s in {span_name(n) for n in BUS_UNITS}}


def cmp3_unit_spans() -> dict[str, int]:
    """(2.2.0) CMP3's unit span -> its sw (scripts/gen_cmp3_asm.py resolves it)"""
    k0 = len(all_units()) - len(CMP3_UNITS)
    return {span_name(n): ddr_sw(unit_place(k0 + i)) for i, n in enumerate(CMP3_UNITS)} if ENABLED else {}


def filt_unit_spans() -> dict[str, int]:
    """(stage 4 family 4) the A2 filter models' spans -> their sw (scripts/gen_inserts_asm.py resolves them with a2f.asm)"""
    k0 = len(UNITS) + len(INS_UNITS)
    return {span_name(n): ddr_sw(unit_place(k0 + i)) for i, n in enumerate(FILT_UNITS)} if ENABLED else {}


def f2_unit_spans() -> dict[str, int]:
    """(stage 4 family 5) FILTER 2's unit span -> its sw (scripts/gen_inserts_asm.py resolves it after f2.asm)"""
    k0 = len(UNITS) + len(INS_UNITS) + len(FILT_UNITS)
    return {span_name(n): ddr_sw(unit_place(k0 + i)) for i, n in enumerate(F2_UNITS)} if ENABLED else {}


def gtab_label(name: str, step: str) -> str:
    """the insert pass's genie table entry for genie NAME's STEP (a 48-bit JUMP, to wr_in_gnone until the loader patches it)"""
    return f"wr_{HOSTS[host_of(name)][0]}_gt_{slug(name)}_{step}"


def ins_entry_label(name: str, step: str) -> str:
    """the insert genie's entry for STEP in its own unit"""
    return f"wr_{HOSTS[host_of(name)][0]}_u_{slug(name)}_{step}"


def _words(b: bytes) -> list[int]:
    assert len(b) % 4 == 0
    return list(struct.unpack(f"<{len(b) // 4}I", b))


def _w4(b: bytes) -> bytes:
    return b + bytes(-len(b) % 4)


def _obj(name: str) -> bytes:
    from ..image import sharc_object
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    return sharc_object.load_bytes(bytes.fromhex(spec["object_parcels_be"]))


def sum_words(ws) -> int:
    return sum(ws) & 0xFFFFFFFF


# -- the dispatch tables: where each machine's step entry is -----------------------------------------------------------

STEPS = ("render", "trig", "host", "init")
_TABLE = re.compile(r"^(wr_pk_md_(render|trig|host|init)_table_\d+)\.:")


def _spans_text() -> dict[str, str]:
    from . import dsp
    return {n: (SHARC / f"{n}.asm").read_text(encoding="utf-8") for n in ("perc", *dsp.PERC_SPANS)}


def _label_sw(name: str, sw: int) -> dict[str, int]:
    """every label of an assembled span -> its sw: the .asm's labels numbered by scripts/sharc_resolve_jumps.labels's rule
    (the next instruction line; m3._selas numbers by it), placed by the .json's instruction offsets"""
    text = (SHARC / f"{name}.asm").read_text(encoding="utf-8")
    spec = json.loads((SHARC / f"{name}.json").read_text(encoding="utf-8"))
    offs, n_bytes = spec["instruction_offsets"], len(spec["object_parcels_be"]) // 2
    out, k, pend = {}, 0, []
    for line in text.splitlines():
        t = line.split("//", 1)[0].strip()
        if not t or t.startswith("."):
            continue
        if t.endswith(":"):
            pend.append(t[:-1].rstrip("."))
            continue
        for lab in pend:
            out[lab] = k
        pend = []
        k += 1
    return {lab: sw + (offs[i] if i < len(offs) else n_bytes) // 2 for lab, i in out.items()}


def table_entries() -> dict[str, tuple[int, int]]:
    """step -> (its dispatch table's sw, the span it is in)"""
    sws = _base_sws()
    out = {}
    for name, text in _spans_text().items():
        for ln in text.splitlines():
            m = _TABLE.match(ln.strip())
            if m:
                out[m.group(2)] = (_label_sw(name, sws[name])[m.group(1)], name)
    assert set(out) == set(STEPS), sorted(out)
    return out


def _base_sws() -> dict[str, int]:
    """the base spans a patch may write, by name -> sw: PERC's, the genie tables' hosts (HOSTS), RIFT's walk table"""
    from . import dsp
    sws = {"perc": dsp.PERC_SW, **{h: host_sw(h) for h in HOSTS}, **{n: sw for n, (_a, _s, sw) in dsp.PERC_SPANS.items()}}
    if RIFT_UNITS:
        sws["rift"] = dsp.RIFT_SW
    if DT2_UNITS:                               # (2.1) the sample engines' site
        sws["smp"] = dsp.SMP_SW
    return sws


def dt2_built() -> bool:
    """smp.asm on disk has the sample engines' site: false only in a first generation after the dt2 lamp came in (PERC's
    generator, which builds ldr2's ranges, runs before smp.asm's; the gate's "DSP objects current" fails until a second
    run gives the same objects, as for MACHINEDRUM's stubs: _stubs_built)"""
    return f"{DT.SITE}.:" in (SHARC / "smp.asm").read_text(encoding="utf-8")


def dt2_site_sw() -> int:
    """(2.1) the sw of the sample engines' site in smp.asm (dnfw.sampler.dt2lamp SITE: a 48-bit JUMP)"""
    from . import dsp
    return _label_sw("smp", dsp.SMP_SW)[DT.SITE]


_STUB = re.compile(r"^(wr_pk_md_genie_(render|trig|host|init)_\d+)\.:")


def _stubs_built() -> bool:
    """PERC's spans on disk have MACHINEDRUM's stubs: false only in scripts/gen_loader.py's first run after the md lamp
    came in (ldr2, built before PERC, takes the stubs' addresses from PERC's last generation; the gate's "DSP objects
    current" fails until a second run gives the same objects)"""
    if not any(_STUB.match(ln.strip()) for text in _spans_text().values() for ln in text.splitlines()):
        return False
    sws = [sw for sw, _span in md_stubs().values()]
    return max(sws) - min(sws) == 3 * (len(sws) - 1)          # (an older generation's stubs were scattered)


def md_stubs() -> dict[str, tuple[int, str]]:
    """(2.0 stage 4) step -> (sw, span) of MACHINEDRUM's stub for it in the base (dnfw.md.voice._md_genie: a 48-bit JUMP to
    the step's end, which MACHINEDRUM's unit for the step patches)"""
    sws = _base_sws()
    out = {}
    for name, text in _spans_text().items():
        for ln in text.splitlines():
            m = _STUB.match(ln.strip())
            if m:
                out[m.group(2)] = (_label_sw(name, sws[name])[m.group(1)], name)
    assert set(out) == set(STEPS), sorted(out)
    return out


def host_sw(host: str) -> int:
    """HOST's object's first sw (dnfw.waverider.dsp)"""
    from . import dsp
    from ..filter2 import design as F2
    return {"inserts": dsp.INS_SW, "inspost": dsp.POST_SW, "a2f": dsp.A2F_SW, "f2": F2.F2_SW,
            "fdn8": dsp.FDN8_SW, "xdly": dsp.XDLY_SW, "cmp3": dsp.CMP3_SW}[host]


def gtab_sw(host: str = "inserts") -> tuple[int, int]:
    """HOST's genie table (inserts.asm from wr_in_gtab, inspost.asm from wr_ip_gtab): its first sw and its entry count (one
    48-bit JUMP for each of its genies and each of its steps: gtab_order)"""
    from ..inserts import design as D
    labs = _label_sw(host, host_sw(host))
    assert INS_UNITS == tuple(D.NAMES[y] for y in D.GENIE), (INS_UNITS, D.GENIE)
    order = gtab_order(host)
    at = labs[f"wr_{HOSTS[host][0]}_gtab"]
    for i, (name, step) in enumerate(order):
        assert labs[gtab_label(name, step)] == at + 3 * i, (name, step)
    return at, len(order)


def table_ranges() -> list[tuple[int, int]]:
    """the DM word ranges [lo, hi) a patch may write: each step's table, whole words; (item 7) each machine genie's word in
    the machine lookup; (2.0 stage 4) MACHINEDRUM's stubs and type 5's lookup word; then (stage 3) the insert pass's genie
    table (ins_range_at) and (RIFT) the walk's genie table, last"""
    from ..md import voice as V
    out = []
    for step in STEPS:
        sw, _n = table_entries()[step]
        lo, hi = l2_dm(sw), l2_dm(sw + 3 * V.N_ALL)
        out.append((lo & ~3, (hi + 3) & ~3))
    # (item 7) a machine genie's lookup word; (2.0 stage 4) the engines' too: neighbouring types in one range (51..58 is
    # one), so ldr2's range table does not grow
    for lo_t, hi_t in _runs(sorted({*MACHINE_GENIES.values(), *SG.TYPES})):
        out.append((lookup_dm(lo_t), lookup_dm(hi_t) + 4))
    if MG.ENABLED and _stubs_built():           # (2.0 stage 4) MACHINEDRUM's four stubs, then type 5's lookup word
        sws = [md_stubs()[step][0] for step in STEPS]       # one after another (voice.emit_md_stubs): one range
        assert sws == [sws[0] + 3 * i for i in range(len(STEPS))], [hex(x) for x in sws]
        lo, hi = l2_dm(sws[0]), l2_dm(sws[-1] + 3)
        out.append((lo & ~3, (hi + 3) & ~3))
        out.append((lookup_dm(MG.TYPE), lookup_dm(MG.TYPE) + 4))
    # (stage 4) (2.2.0: CMP3's,) XDLY's, FDN8's, FILTER 2's, the A2 models', the post pass's, then the insert pass's, last
    for host in ("cmp3", *(n.lower() for n in reversed(BUS_UNITS)), "f2", "a2f", "inspost", "inserts"):
        if HOSTS[host][1] and (host != "cmp3" or (SHARC / "cmp3.json").exists()):   # (2.2.0: cmp3.asm assembled after
            #                                     the generators that read this the first time, scripts/gen_waverider_sharc.py)
            sw, n = gtab_sw(host)
            lo, hi = l2_dm(sw), l2_dm(sw + 3 * n)
            out.append((lo & ~3, (hi + 3) & ~3))
    if RIFT_UNITS:                                              # (RIFT) the walk's genie table
        sw, n = rift_gtab_sw()
        lo, hi = l2_dm(sw), l2_dm(sw + 3 * n)
        out.append((lo & ~3, (hi + 3) & ~3))
    if DT2_UNITS and dt2_built():                               # (2.1) the sample engines' site, last
        lo, hi = l2_dm(dt2_site_sw()), l2_dm(dt2_site_sw() + 3)
        out.append((lo & ~3, (hi + 3) & ~3))
    return out


def ins_range_at() -> int:
    """the insert pass's genie table's index in table_ranges(): the last range, or with RIFT's units the one before the
    walk's table"""
    assert INS_UNITS
    return len(table_ranges()) - 1 - (1 if RIFT_UNITS else 0) - (1 if DT2_UNITS else 0)


def rift_gtab_sw() -> tuple[int, int]:
    """(RIFT) the walk's genie table (span "rift", dsp.RIFT_SW): its first sw and its entry count (one 48-bit JUMP for each
    of RIFT_TYPES, then of WIDE_SLOTS, wr_rift_gt_<type>, 3 sw apart)"""
    from ..engines.machines import WIDE_SLOTS      # (here, not above: it needs the MD ROM, a DN2 readout has none)
    from . import dsp
    labs = _label_sw("rift", dsp.RIFT_SW)
    at = labs["wr_rift_gtab"]
    order = (*RIFT_TYPES, *WIDE_SLOTS)
    for i, t in enumerate(order):
        assert labs[f"wr_rift_gt_{t}"] == at + 3 * i, t
    return at, len(order)


def wide_gtab_dm() -> int:
    """(2026-12-18) the DM byte address of the wide machines' first entry (slot WIDE_SLOTS[0]) in the walk's genie table: slot
    s's JUMP is 6 (s - WIDE_SLOTS[0]) bytes on (csrc/sampler/lamps.c writes a wide unit's patches with it)"""
    return l2_dm(rift_gtab_sw()[0]) + 6 * len(RIFT_TYPES)


def _runs(ts: list[int]) -> list[tuple[int, int]]:
    """sorted types -> (first, last) of each run of consecutive ones"""
    out: list[tuple[int, int]] = []
    for t in ts:
        if out and out[-1][1] + 1 == t:
            out[-1] = (out[-1][0], t)
        else:
            out.append((t, t))
    return out


def lookup_dm(t: int) -> int:
    """(item 7) the DM address of machine type T's word in the DSP's machine lookup (dnfw.waverider.dsp lookup16)"""
    from . import dsp
    return dsp.LOOKUP16_DM + 4 * t


# -- the library ------------------------------------------------------------------------------------------------------

def unit_entries(k: int) -> dict[str, int]:
    """step -> the sw of unit k's entry for it (its span's labels wr_pk_u_<slug>_<step>_N; an insert genie's
    wr_in_u_<slug>_<step>)"""
    name = all_units()[k]
    labs = _label_sw(span_name(name), ddr_sw(unit_place(k)))
    if is_insert(k):
        return {step: labs[ins_entry_label(name, step)] for step in ins_steps(name)}
    if is_rift(k):                                              # (RIFT) its entry: wr_rift_u_<slug>
        return {RIFT_STEP: labs[f"wr_rift_u_{slug(name)}"]}
    if is_dt2(k):                                               # (2.1) the voice's entry
        return {DT.STEP: labs[DT.ENTRY]}
    out = {}
    for step in unit_steps(k):
        hit = [sw for lab, sw in labs.items() if re.fullmatch(rf"wr_pk_u_{slug(name)}_{step}_\d+", lab)]
        assert len(hit) == 1, (name, step, hit)
        out[step] = hit[0]
    return out


def jump_word(target_sw: int) -> bytes:
    """a 48-bit absolute JUMP (Type 8a, as selas writes `JUMP 0x...;`: 0x063E, then the 24-bit address), parcels BE"""
    assert 0 <= target_sw < 1 << 24
    return bytes.fromhex(f"063e00{target_sw:06x}")


def entry_words(be: bytes, at: int, entry_sw: int) -> list[tuple[int, int]]:
    """(stage 4) the DM words (address, value as built) that hold the 24-bit target of the genie table entry at ENTRY_SW
    in an object assembled at AT (parcels BE): every word a patch of that entry can change. All of them as built: the
    entry still JUMPs to the table's none (no unit LIVE there; jsend's check)"""
    from ..image import sharc_object
    off = 2 * (entry_sw - at)
    assert be[off:off + 2] == b"\x06\x3e", be[off:off + 6].hex()
    old = sharc_object.load_bytes(bytes(be))
    out = []
    for target in (0, 0xFFFFFF):                # every bit of the address field, both ways
        new_be = bytearray(be)
        new_be[off:off + 6] = jump_word(target)
        new = sharc_object.load_bytes(bytes(new_be))
        out += [w for w in range(len(old) // 4) if old[4 * w:4 * w + 4] != new[4 * w:4 * w + 4]]
    return [(l2_dm(at) + 4 * w, int.from_bytes(old[4 * w:4 * w + 4], "little")) for w in sorted(set(out))]


def _sites(k: int) -> list[tuple[str, int, int]]:
    """unit k's table entries: (step, the entry's sw, the span it is in)"""
    from ..md import voice as V
    from . import dsp
    if is_insert(k):
        name = all_units()[k]
        host = host_of(name)
        labs = _label_sw(host, host_sw(host))
        return [(step, labs[gtab_label(name, step)], host) for step in ins_steps(name)]
    if is_rift(k):                                              # (RIFT) its type's entry in the walk's table
        labs = _label_sw("rift", dsp.RIFT_SW)
        return [(RIFT_STEP, labs[f"wr_rift_gt_{RIFT_TYPE[all_units()[k]]}"], "rift")]
    if is_dt2(k):                                               # (2.1) the voice's site in smp.asm
        return [(DT.STEP, dt2_site_sw(), "smp")]
    if is_syn(k):                                               # (2.0 stage 4) an engine's own entries
        mach = [M.NAME for M in V.ALL].index(SG.machine(all_units()[k]))
        return [(step, table_entries()[step][0] + 3 * mach, table_entries()[step][1]) for step in unit_steps(k)]
    if is_md(k):                                # (2.0 stage 4) MACHINEDRUM's stubs for its steps
        return [(step, *md_stubs()[step]) for step in unit_steps(k)]
    mach = V.genie_index(MACHINE_GENIES[UNITS[k]])             # (item 7) its genie slot's entries
    return [(step, table_entries()[step][0] + 3 * mach, table_entries()[step][1]) for step in STEPS]


def patches(k: int) -> list[tuple[int, int, int]]:
    """unit k's patches: each dispatch table entry of its machine (an insert genie: its genie table entries), a JUMP to
    the unit's entry, as (DM word, mask, value) with word = word & mask | value (only the bytes of that one entry change;
    item 4: its three address bytes always written, so the ColdFire can move them with the unit: dnfw.waverider.reloc).
    (item 7) A machine unit's are its genie slot's entries, then its type's lookup word (mask 0, LOOKUP_ON)"""
    from . import reloc
    from ..image import sharc_object
    from . import dsp
    ents = unit_entries(k)
    sws = _base_sws()
    out = []
    for step, at, span in _sites(k):                           # this machine's entry: 3 sw a JUMP
        spec = json.loads((SHARC / f"{span}.json").read_text(encoding="utf-8"))
        be = bytearray.fromhex(spec["object_parcels_be"])
        off = 2 * (at - sws[span])
        assert be[off:off + 2] == b"\x06\x3e", (step, be[off:off + 6].hex())     # an absolute JUMP is there
        old = sharc_object.load_bytes(bytes(be))
        be[off:off + 6] = jump_word(ents[step])
        new = sharc_object.load_bytes(bytes(be))
        base = l2_dm(sws[span])
        field = {off + f for f in reloc.FIELD}
        for w in range(len(old) // 4):
            a, b = old[4 * w:4 * w + 4], new[4 * w:4 * w + 4]
            if a != b or field & set(range(4 * w, 4 * w + 4)):
                mask = 0
                for i in range(4):
                    if a[i] == b[i] and 4 * w + i not in field:
                        mask |= 0xFF << (8 * i)
                value = int.from_bytes(b, "little") & ~mask & 0xFFFFFFFF
                out.append((base + 4 * w, mask, value))
    if is_syn(k):                                               # (2.0 stage 4) last: the engine's type to PERC's slot
        t = SG.ENGINES[SG.machine(all_units()[k])]
        assert dsp.lookup16()[4 + 4 * t:8 + 4 * t] == struct.pack("<I", dsp.MIDI_ENGINE_SLOT)
        out.append((lookup_dm(t), 0, LOOKUP_ON))
    elif is_md(k) and all_units()[k] == MG.RENDER:              # (2.0 stage 4) MD-R, last: type 5 to PERC's slot
        assert dsp.lookup16()[4 + 4 * MG.TYPE:8 + 4 * MG.TYPE] == struct.pack("<I", dsp.MIDI_ENGINE_SLOT)
        out.append((lookup_dm(MG.TYPE), 0, LOOKUP_ON))
    elif not is_insert(k) and not is_rift(k) and not is_md(k) and not is_dt2(k):  # (item 7) last: its type to PERC's slot
        t = MACHINE_GENIES[all_units()[k]]
        assert t in dsp.RESERVED_TYPES and dsp.lookup16()[4 + 4 * t:8 + 4 * t] == struct.pack("<I", dsp.MIDI_ENGINE_SLOT)
        out.append((lookup_dm(t), 0, LOOKUP_ON))
    assert len(out) <= MAX_PATCHES
    return out


def genie_id(k: int) -> int:
    """unit k's header genie word (dnfw.waverider.lou: an id and a part): a machine genie's lou.MACH_ID + its type (2.0
    stage 2: its description's genie word, lampdesc.MACHINE_GENIE_ID + type; before, its genie slot's machine index); an
    insert genie's INS_GENIE_ID + its type"""
    from ..inserts import design as D
    from . import lou
    if is_cmp3(k):                                              # (2.2.0) CMP3: lou.CMP3_KEY
        return lou.genie_word(lou.CMP3_KEY)
    if is_f2(k):                                                # (family 5) FILTER 2: lou.F2_KEY
        return lou.genie_word(lou.F2_KEY)
    if is_filter(k):                                            # (family 4) lou.FILT_KEY + its ColdFire filter type
        return lou.genie_word(lou.FILT_KEY + min(_A2D.TYPES) + _A2D.MODELS.index(all_units()[k]))
    if is_insert(k):
        return INS_GENIE_ID + D.NAMES.index(all_units()[k])
    if is_rift(k):                                              # (RIFT) a machine genie: its type
        return lou.genie_word(lou.MACH_ID + RIFT_TYPE[all_units()[k]])
    if is_syn(k):                                               # (2.0 stage 4) an engine: its type, one part
        return lou.genie_word(lou.MACH_ID + SG.ENGINES[SG.machine(all_units()[k])])
    if is_md(k):                                # (2.0 stage 4) MACHINEDRUM: one genie, MD-E part 0, MD-R part 1
        return lou.genie_word(lou.MACH_ID + MG.TYPE, MG.part(all_units()[k]))
    if is_dt2(k):                               # (2.1) the sample engines: ONESHOT's type (9-13 and 17 count as 8)
        return lou.genie_word(lou.MACH_ID + DT.KEY_TYPE)
    return lou.genie_word(lou.MACH_ID + MACHINE_GENIES[UNITS[k]])


def unit_index(name: str) -> int:
    return all_units().index(name)


def unit_record(k: int) -> list[int]:
    code = _words(_w4(_obj(span_name(all_units()[k]))))
    pts = patches(k)
    if 4 * len(code) > unit_room(k):
        raise PlaceError(f"{all_units()[k]}'s code ({4 * len(code)} B) is past its link room ({unit_room(k)} B)")
    hdr = [UNIT_MAGIC, genie_id(k), unit_place(k), len(code), len(pts), sum_words(code), 0, 0]
    return hdr + code + [x for p in pts for x in p]


def site_dms(k: int) -> list[int]:
    """the DM byte address of each JUMP unit k's patches write (its dispatch table entries)"""
    sws = _base_sws()
    return [l2_dm(sws[span]) + 2 * (at - sws[span]) for _step, at, span in _sites(k)]


def relocs(k: int) -> list[int]:
    """(2.0 stage 3 item 4) unit k's relocations (dnfw.waverider.reloc): its code's own addresses, then its patches' JUMPs, rising (lamps.c's check)"""
    from . import reloc
    return (reloc.code_relocs(span_name(all_units()[k]), SHARC)
            + sorted(reloc.table_relocs(patches(k), site_dms(k))))


def loadable(k: int, rs: list[int]) -> list[int]:
    """unit K's relocations RS, refused here when a DN2 would refuse them (reloc.RELOC_MAX: the base's loader's table): a genie
    too long for it is found when its lamp is made, not when it is loaded"""
    from . import reloc
    if len(rs) > reloc.RELOC_MAX:
        raise ValueError(f"{all_units()[k]}: {len(rs)} relocations, the loader takes {reloc.RELOC_MAX}")
    return rs


def lamp_record(k: int) -> list[int]:
    """unit k's record as a lamp carries it (kind 1, reloc.UNIT_ENTRY_VERSION): the library's, header word 6 its
    relocation count and the relocations after the patches. The ColdFire places it (lamps.c, lamp.library). A RIFT genie's
    (RIFT_UNITS) carries its areas and data references (rift_areas, lamp_record_areas)"""
    areas, refs = unit_areas(k)
    if areas:
        return lamp_record_areas(k, areas, refs)
    rec, rs = unit_record(k), loadable(k, relocs(k))
    rec[6] = len(rs)
    return rec + rs


def wide_lamp_record(k: int) -> list[int]:
    """(2026-12-18, docs/design/dsp-load/wide-types-adoption.md) RIFT unit K's lamp record as a wide machine's: the same code on the
    walk's entry of slot WIDE_SLOTS[0] instead of its type's (the reference build; csrc/sampler/lamps.c writes it for the
    slot the machine gets). Its genie word is the slot's: lampdesc.wide_entries puts the machine's number there"""
    from ..engines.machines import WIDE_SLOTS      # (here, not above: it needs the MD ROM, a DN2 readout has none)
    from . import lamp, lou, reloc
    assert is_rift(k), all_units()[k]
    rec = list(lamp_record(k))
    n, p, nr = rec[3], rec[4], rec[6]
    pat, rel = UNIT_HDR + n, UNIT_HDR + n + 3 * p
    g = wide_gtab_dm()
    at = [j for j in range(nr) if not rec[rel + j] & reloc.DATA_BIT and rec[rel + j] >= 4 * n]
    assert p in (1, 2) and at == [nr - 1], "a RIFT unit has one JUMP in the walk's table, its last relocation"
    a = rec[rel + nr - 1]                        # its type's entry: the JUMP's address bytes, from the patches
    b = {rec[pat + 3 * j] + i: rec[pat + 3 * j + 2] >> 8 * i & 0xFF for j in range(p) for i in range(4)}
    adr = b[a + 2] << 16 | b[a + 5] << 8 | b[a + 4]
    assert rec[pat:rel] == lamp.wide_patch(a, adr)[6 - 3 * p:]   # (one word when the JUMP's address is all in its second)
    rec[1], rec[4] = lou.MACH_ID + WIDE_SLOTS[0], 2              # a wide unit always has both words (wide_patch)
    rec[rel + nr - 1] = g
    rec[pat:rel] = lamp.wide_patch(g, adr)
    return rec


def unit_areas(k: int) -> tuple[list, list[tuple[int, int]]]:
    """unit k's areas (reloc.Area, in their order j) and its data references ((j, byte offset)); none: ([], [])"""
    if is_rift(k):
        return rift_areas(k)
    if is_md(k):
        return md_areas(k), []
    from . import reloc
    name = all_units()[k]
    if name in PARA_UNITS:                                      # (2026-12-18, option 4) PARA's shadows, one grant for both
        from ..engines.analog2 import para
        size, log, key = para.area_spec()
        return [reloc.Area(reloc.A_L2, reloc.F_NOZERO | reloc.F_SHARED, log, size, key=key)], []
    if is_dt2(k):                                               # (2.1.1) HITS' job and its tables (dnfw.sampler.hitsrun)
        from ..sampler import hitsrun
        areas = hitsrun.areas()
        return areas, data_refs(k, areas)
    if name == "FDN8":                                          # (option 4) the bus instances 1..7's diffusers
        from ..fdn8 import program as FDP
        areas = [reloc.Area(reloc.A_L2, 0, FDP.DIFF_BUSK_ALIGN, FDP.DIFF_BUSK_BYTES)]
        assert FDP.DIFF_BUSK_L2 == reloc.area_link(0)
        return areas, data_refs(k, areas)
    return [], []


PARA_UNITS = ("ANALOG2", "JUNO-SYN")        # the engines that play PARA (dnfw.engines.analog2.para ENGINES)


def data_refs(k: int, areas: list) -> list[tuple[int, int]]:
    """unit k's references into AREAS ((j, byte offset)), found in its committed object and held to its committed assembly
    (dnfw.rift.genie.data_relocs)"""
    from . import reloc
    from ..rift import genie as GN
    span = span_name(all_units()[k])
    spec = json.loads((SHARC / f"{span}.json").read_text(encoding="utf-8"))
    text = (SHARC / f"{span}.asm").read_text(encoding="utf-8")
    words = GN.data_relocs(bytes.fromhex(spec["object_parcels_be"]), spec["instruction_offsets"], areas, text)
    refs = [((w >> reloc.AREA_SHIFT) & 3, w & reloc.OFF_MASK) for w in words]
    stale = [j for j, a in enumerate(areas) if a.kind != reloc.A_CONST and j not in {r[0] for r in refs}]
    if stale:                                                   # (an object older than its area: it would write elsewhere)
        raise ValueError(f"{span}: no instruction refers to its area(s) {stale}: the object is stale, generate it again")
    return refs


def md_areas(k: int) -> list:
    """(2026-12-18, the DSP room's option 3) MACHINEDRUM's: MD-E (part 0: loaded first, unloaded last) holds the P-I delay
    lines of the 16 voice slots, 96 KB of L1. Its size fits one place, the pool's second block from its start, so the
    base's and the units' code name it outright (dsp.MD_DELAY_L1) and no data relocation is needed. NOZERO: a voice clears
    its lines when it starts a P-I machine (dnfw.md.voice.clear_lines)"""
    from . import dsp, lou, reloc
    if all_units()[k] != MG.UNITS[0]:
        return []
    size = dsp.MD_DELAY_L1_END - dsp.MD_DELAY_L1
    at = [lo for lo, hi in lou.L1_POOL if hi - lo >= size]
    assert at == [dsp.MD_DELAY_L1] and (at[0], at[0] + size) in lou.L1_POOL, "the P-I lines have one place"
    return [reloc.Area(reloc.A_L1, reloc.F_NOZERO, 2, size)]


def rift_areas(k: int) -> tuple[list, list[tuple[int, int]]]:
    """(RIFT_UNITS) RIFT genie k's areas (dnfw.rift.genie's AreaSpecs as reloc.Area, in their order j) and its data
    references ((j, byte offset)), found in its committed object (u_<slug>.json) and held to its committed assembly
    (genie.data_relocs: every 48-bit instruction whose low 32 bits are inside an area's link window, the assembly's
    literals in order)"""
    from . import reloc
    from ..rift import genie as GN
    name = all_units()[k]
    assert is_rift(k), name
    specs = _rift_area_specs(name)
    areas = [reloc.Area(a.kind, a.flags, a.align_log, a.size, a.data, a.key) for a in specs]
    span = span_name(name)
    spec = json.loads((SHARC / f"{span}.json").read_text(encoding="utf-8"))
    text = (SHARC / f"{span}.asm").read_text(encoding="utf-8")
    words = GN.data_relocs(bytes.fromhex(spec["object_parcels_be"]), spec["instruction_offsets"], specs, text)
    refs = [((w >> reloc.AREA_SHIFT) & 3, w & reloc.OFF_MASK) for w in words]
    return areas, refs


@functools.lru_cache(maxsize=None)
def _rift_area_specs(name: str) -> tuple:
    """RIFT genie NAME's areas as dnfw.rift.genie declares them (the unit generated once: its areas at their link windows)"""
    from ..rift import genie as GN
    return GN.UNITS[name]().areas


def lamp_record_areas(k: int, areas: list, data_refs: list[tuple[int, int]]) -> list[int]:
    """(plugins.md 10.9) unit k's lamp record with its areas (reloc.Area, in their order j) and its data references
    ((j, the instruction's byte offset in the code): its field holds reloc.area_link(j) + an offset, as assembled):
    header word 6 the relocation count, word 7 reloc.word7; the relocations rising (the data ones among them by their
    offset), then the areas' pairs and the const bytes. For RIFT_UNITS (claude/lamp-rift)"""
    from . import reloc
    bad = [why for a in areas if (why := reloc.area_bad(a))]
    assert len(areas) <= reloc.AREA_MAX and not bad, bad
    keys = [a.key for a in areas if a.key]
    assert len(keys) == len(set(keys)), "a unit names a key once"
    assert all(0 <= j < len(areas) for j, _off in data_refs)
    rec = unit_record(k)
    rs = loadable(k, reloc.in_order(relocs(k) + [reloc.data_reloc(j, off) for j, off in data_refs]))
    rec[6], rec[7] = len(rs), reloc.word7(areas)
    return rec + rs + reloc.areas_words(areas)


def library_words(ks: tuple[int, ...] | None = None, records: list[list[int]] | None = None) -> list[int]:
    """the library (format 3, load on use) of units KS (default: every unit this build makes, all_units()), or of the lamp
    records RECORDS: each its lamp record (lamp_record: the relocations kept, at its link place), its header on 32 B in DDR
    (zero words before it: MDMA1 moves its code in 32-byte bursts; wr_ld skips them)"""
    recs = records if records is not None else [lamp_record(k) for k in (tuple(range(len(all_units()))) if ks is None else ks)]
    body: list[int] = []
    for rec in recs:
        body += [0] * pad_words(lib_ddr() + 4 * (LIB_HDR + len(body)))
        body += rec
    return [LIB_MAGIC, VERSION, len(recs), len(body), sum_words(body)] + body


PAD_ALIGN = 32                              # a record's header (and so its code: UNIT_HDR words = 32 B) on MDMA1's bursts
assert 4 * UNIT_HDR == PAD_ALIGN


def pad_words(ddr: int) -> int:
    """the zero words before a record that would start at DDR"""
    return (-ddr % PAD_ALIGN) // 4


def preload_units() -> list[int]:
    """the units preloaded() puts LIVE, in plan order: the table genies (TABLE_UNITS order: the insert genies, the A2 models,
    FILTER 2), then (2.0 stage 4) the wishes
    lamp's engines (syngenie.UNITS order, largest first), then MACHINEDRUM's, MD-E before MD-R (its patches end with type
    5's lookup word)"""
    md = [unit_index(n) for n in MG.UNITS] if MG.ENABLED else []     # part order: MD-E, MD-R
    return ([len(UNITS) + i for i in range(len(TABLE_UNITS))] + [unit_index(n) for n in SG.UNITS] + md
            + [unit_index(n) for n in DT2_UNITS])


def preloaded(stream: bytes, unpatched: tuple[str, ...] = ()) -> bytes:
    """the SHARC runner's image with every insert genie and (2.0 stage 4) every engine of the wishes lamp as load on use
    leaves them LIVE (the lamps installed, every genie in use): each unit's code relocated to its place in L2's pool
    (dnfw.waverider.lou: the planner's first-fit, in preload_units order) and its patches applied (the genie table, the
    engines' dispatch entries and lookup words); for the runner only (it decodes code from its loaded image:
    scripts/sharc_loader_step.py runs the loader itself). The base keeps no built-in copy of an insert genie or an engine,
    so the steps that play one run on this image. No genie runs from DDR (the User, 2026-12-14).
    (2.1) UNPATCHED: units placed as the others but with none of their patches applied, as with their lamp not in (the
    runner's smplamp step: DT2's site keeps the stub, the sample voices silent; every other place stays where it is)"""
    from ..image import bootstream as BS
    from . import reloc
    if not (ENABLED and preload_units()):
        return stream
    extra = b""
    words: dict[int, int] = {}
    for k, place in preload_places().items():
        rec = struct.pack(f"<{len(lamp_record(k))}I", *lamp_record(k))
        out = reloc.place_record(rec, place, UNIT_HDR, l2=True, area_at=preload_areas()[k])
        assert out is not None, all_units()[k]
        n, npat = unit_record(k)[3], unit_record(k)[4]
        extra += BS.block(place, out[4 * UNIT_HDR:4 * (UNIT_HDR + n)])
        if all_units()[k] in unpatched:
            continue
        for j in range(npat):
            addr, mask, value = struct.unpack_from("<3I", out, 4 * (UNIT_HDR + n + 3 * j))
            words[addr] = (words.get(addr, base_word(addr)) & mask) | value
    if any(all_units()[k] in PARA_UNITS for k in preload_units()):   # (2026-12-18) the loader's slots, as PARA's pass reads
        from ..engines.analog2 import para                           # them to find its shadows' area
        for addr, w in para.live_words().items():
            assert words.setdefault(addr, w) == w, hex(addr)
    for addr, w in sorted(words.items()):
        extra += BS.block(addr, struct.pack("<I", w))
    return BS.insert_before_final(stream, extra)


def preload_areas() -> dict[int, list[int]]:
    """unit k -> its areas' places in preloaded(): the planner's in an empty pool, the L2 areas first (they fill block D, the
    last, from its start: lou.AREA_BIG), a shared one once"""
    from . import lou
    ks = preload_units()
    needs = sorted(((k, nd) for k in ks for nd in lou.needs_of(unit_areas(k)[0])), key=lambda x: -x[1].total)
    held: list[tuple[int, int, int, int]] = []
    at: dict[int, dict[int, int]] = {k: {} for k in ks}
    for k, nd in needs:
        got = lou.place_areas((nd,), [(p, p + b) for _j, p, b, _key in held], lou.blocks(), lou.grants_of(held))
        assert isinstance(got, list), f"the preloaded genies' areas do not fit the pool: {all_units()[k]} {nd}"
        held += got
        at[k][nd.j] = got[0][1]
    return {k: [at[k][j] for j in range(len(unit_areas(k)[0]))] for k in ks}


def preloaded_sw(span: str, sw: int) -> int:
    """(stage 4 family 5) the sw at which preloaded() runs the instruction at SW of SPAN: a unit's code moved from its link
    place to its L2 place (lou.plan's); any other span's is where it is assembled"""
    names = [span_name(n) for n in all_units()]
    if span not in names:
        return sw
    k = names.index(span)
    return sw - ddr_sw(unit_place(k)) + 0xB80000 + (preload_places()[k] - 0x20000000) // 2


RUNNER_SPILL = (0x20089000, 0x20098200)     # between FILTER 2's code and the floor (dsp.L2_LOW): the SHARC runner's images only
# (2026-12-28, claude/preloadfix) STRETCH211's DT2 unit (22,752 -> 40,640 B: HITS / ONSET) left nine of the 35 preloaded units
# with no place (FM+STAT, HARM, GATER, FILT, SUB, FLNG, RECT, RING, DIST: 5,536 B; measured with lou.fit). Two more runner-only
# rooms, which no build places anything in and the DN2's planner never sees (it plans lou.pool_blocks(): blocks A..D and
# stock's tables' room): the floor's run below RUNNER_SPILL, from FILTER 2's code and its tail (dsp.f2_l2_spans) up, and L2's
# top after VO-6's pulse table (dsp.VO6_BLIT_L2), which no object of ours and nothing of stock's touches
# (docs/memmap-footprint.json; scripts/sharc_l2_ceiling.py). 0x200F9000..0x200FA000 (the User's reserve) is left alone:
# scripts/sharc_f2stereo_step.py puts its own code there
RUNNER_TOP = 0x20100000                     # L2's end


def runner_spill() -> list[tuple[int, int]]:
    """the runner-only rooms preloaded() adds to the pool's blocks (RUNNER_SPILL and the two above), each on lou.PLACE_ALIGN"""
    from . import dsp, lou
    al = lou.PLACE_ALIGN
    f2_end = max((at + len(b) for _w, at, b in dsp.f2_l2_spans()), default=dsp.L2_LOW[0])
    low = (-(-f2_end // al) * al, RUNNER_SPILL[0])
    top = (-(-(dsp.VO6_BLIT_L2 + dsp.VO6_BLIT_BYTES) // al) * al, RUNNER_TOP)
    base = [(at, at + len(b)) for _w, at, b in dsp.l2_spans()] + [(dsp.VO6_BLIT_L2, dsp.VO6_BLIT_L2 + dsp.VO6_BLIT_BYTES)]
    out = [r for r in (low, RUNNER_SPILL, top) if r[0] < r[1]]
    for lo, hi in out:                          # clear of every L2 span the build places
        assert not any(a < hi and lo < b for a, b in base), (hex(lo), hex(hi))
    assert not any(lo < dsp.L2_NOCACHE + 0x4000 and dsp.L2_NOCACHE < hi for lo, hi in out)   # nor stock's non-cacheable window
    assert not any(lo < dsp.POOL_D[1] + 0x1000 and dsp.POOL_D[1] < hi for lo, hi in out)       # nor the User's reserve
    return sorted(out)


def preload_places() -> dict[int, int]:
    """unit k -> its L2 place in preloaded(), in preload_units order (the order its patches are applied): the planner's
    first-fit (lou.fit) over an empty pool, the largest unit first. (The 2.0 + effects merge, 2026-12-17: the insert,
    filter, FILTER 2, send and engine genies and MACHINEDRUM's two parts are 34 units, past the pool's SLOTS (32 genies
    LIVE at once on the DN2), and in preload_units order MD-R (54,368 B) found no block. The runner's image holds no
    slot, only the code at its place and the patches, so every unit is placed here, largest first: 180,896 of the
    pool's 187,904 B)"""
    from . import lou
    ks = preload_units()
    spans = {k: lou.span(unit_record(k)[3]) for k in ks}
    taken = [(p, p + a.total()) for k in ks for p, a in zip(preload_areas()[k], unit_areas(k)[0])]
    # (2026-12-24) with the voice chain in the build the pool is 17 KB smaller: all 34 at once, which only this image holds, go on
    # into the reserve above stock's image. The DN2 lends stock's tables' room (lou.TAB) then; it never places a unit there
    from . import dsp
    blocks = [*lou.blocks(), *runner_spill()] if dsp.CHAIN_ROOM else lou.blocks()
    at: dict[int, int] = {}
    for k in sorted(ks, key=lambda u: -spans[u]):
        p = lou.fit(taken, spans[k], blocks)
        assert p is not None, f"the preloaded genies do not fit the pool together: {all_units()[k]} ({spans[k]} B)"
        taken.append((p, p + spans[k]))
        at[k] = p
    return {k: at[k] for k in ks}


def unloaded(stream: bytes, units=None) -> bytes:
    """a preloaded() image's patched words back as built (an insert genie's table entries JUMPs to wr_in_gnone, an engine's
    entries JUMPs to their steps' ends, its lookup word silent): the runner's "no lamp" (the units' code stays where it was
    copied, unreached). UNITS (unit indexes; default every preloaded unit): only those units' lamps taken away (the 2.0 +
    effects merge, 2026-12-17: the A2 step's "no lamp" takes the filter lamp only, its JUNO source being an engine genie)"""
    from ..image import bootstream as BS
    if not (ENABLED and preload_units()):
        return stream
    ks = preload_units() if units is None else [k for k in preload_units() if k in set(units)]
    addrs = sorted({addr for k in ks for addr, _m, _v in patches(k)})
    return BS.insert_before_final(stream, b"".join(BS.block(a, struct.pack("<I", base_word(a))) for a in addrs))


def base_word(addr: int) -> int:
    """the word at DM ADDR as built: of a base span a patch may write (PERC's, the insert pass), or the machine lookup's"""
    from . import dsp
    lk = dsp.LOOKUP16_DM - 4                     # lookup16() starts with its [-1] guard word
    table = dsp.lookup16()
    if lk <= addr < lk + len(table):
        assert (addr - lk) % 4 == 0 and lookup_dm(0) == lk + 4, hex(addr)
        return struct.unpack_from("<I", table, addr - lk)[0]
    for name, sw in _base_sws().items():
        base = l2_dm(sw)
        b = _w4(_obj(name))
        off = addr - base
        if 0 <= off <= len(b) - 4:
            assert off % 4 == 0, hex(addr)
            return struct.unpack_from("<I", b, off)[0]
    raise ValueError(f"{addr:#x} is in no base span a patch may write")


BOOTSTRAP = False                           # scripts/gen_loader.py's first round only: units not assembled yet


def library() -> bytes:
    """this build's own library (TRX-SD's unit): what the ColdFire sends after the tables when TRX-SD's lamp is installed
    (M2: csrc/sampler/lamps.c; the runner step and the lamp tests use it; the build ships none). BOOTSTRAP (gen_loader's
    first round, before any unit is assembled): the header of an empty library"""
    if not ENABLED:
        return b""
    if BOOTSTRAP and not all((SHARC / f"{span_name(n)}.json").exists() for n in all_units()):
        return struct.pack("<5I", LIB_MAGIC, VERSION, 0, 0, 0)
    ws = library_words()
    return struct.pack(f"<{len(ws)}I", *ws)


def shipped() -> bytes:
    """what ships after the tables (md.core.tables_bytes): the L1 part's words (the cache steps, copied to X_DM at run time)
    and wr_ld's code in BODY_BYTES (copied to LDR2_DM): in the tables, not the boot stream, whose 1,048,575 B the uploader
    caps (lzma7.MAX). The library follows them, put together by the ColdFire at power-on from the lamps on the +Drive
    (M2: csrc/sampler/lamps.c; empty without lamps), outside the tables' checksum (READY's): it has its own"""
    return l1_image() + body_image() + x2_image() + base_id() if ENABLED else b""


BASE_ID_MAGIC = 0x44495342                  # 'BSID'
BASE_ID_BYTES = 8


def bound_spans() -> tuple[str, ...]:
    """(2.0 stage 3 item 2) the DSP objects a unit's code binds to by absolute address: PERC's spans (a machine unit's leaf
    calls, its tables) and the insert pass (a genie's ABI table, its C words, its returns)"""
    from . import dsp
    return ("perc", *sorted(dsp.PERC_SPANS), "inserts", *(("inspost",) if POST_UNITS else ()),
            *(("a2f",) if FILT_UNITS else ()),          # (family 4) the models' units read a2f's words, return through HALF_RET
            *(("f2",) if F2_UNITS else ()),             # (family 5) FILTER 2's unit JUMPs back to f2.asm's wr_f2_gnone
            *(n.lower() for n in BUS_UNITS))            # (family 6) the engines' units: the registers their hosts saved


def base_id() -> bytes:
    """(item 2) BASE_ID_MAGIC, then the CRC-32 of every bound span's code (bound_spans), after wr_ld's room: in the tables,
    so in their checksum, the base key a lamp names. Any move inside what a unit binds to is a new key, so a lamp built
    for another base is refused (lamps.c: "another base") rather than jumping into moved code. Nothing reads the words.
    The code is hashed as its assembly (which decides the object), with the one line that holds the base key itself
    (PERC's READY check, md.core.BASE_KEY_NOTE) masked: the key in what it covers would be a cycle.
    The spans are read from disk, so gen_perc_asm.py (which compiles the key in) runs twice after a change of PERC's code:
    the second run's key is its own text's (the gate's "DSP objects current" holds it; test_base_id_masks_the_key the
    one masked line)"""
    import zlib
    crc = 0
    for name in bound_spans():
        crc = zlib.crc32(bound_text(name).encode("utf-8"), crc)
    return struct.pack("<II", BASE_ID_MAGIC, crc & 0xFFFFFFFF)


def bound_text(name: str) -> str:
    """span NAME's assembly as base_id hashes it: the base key's line (md.core.BASE_KEY_NOTE) as the words BASE KEY"""
    from ..md import core as md_core
    lines = (SHARC / f"{name}.asm").read_text(encoding="utf-8").splitlines()
    return "\n".join("BASE KEY" if md_core.BASE_KEY_NOTE in ln else ln for ln in lines)


def body_image() -> bytes:
    """wr_ld's code, then zeros to BODY_BYTES (LDR_TAIL at least: hwrules BRANCH-12)"""
    code = _w4(_obj("ldr"))
    if len(code) + LDR_TAIL > BODY_BYTES:
        raise ValueError(f"ldr.asm ({len(code)} bytes) leaves fewer than {LDR_TAIL} bytes in its {BODY_BYTES} B room")
    return code + bytes(BODY_BYTES - len(code))


def body_ddr() -> int:
    """wr_ld's words in DDR: right after the L1 part's"""
    return l1_ddr() + len(l1_image())


def l1_ddr() -> int:
    """the L1 part's words in DDR: right after the tables that shipped before them"""
    from ..md import core as md_core
    from ..sampler import machines as SM
    from . import dsp
    return dsp.SMP_POOL_DDR + SM.TABLE_AREA + len(md_core.tables_bytes_base())


def lib_ddr() -> int:
    """the library's DDR address: (2026-12-20) its own store, sampler.machines LIB_AREA (LIB_STORE bytes below bank B's
    page), no longer the tables' end (wr_ld's room, ldr2's and the base id end the tables): lamps.c lays it out there,
    link.c sends it (K_LIB)"""
    from ..sampler import machines as SM      # (not dsp: a readout of the DN2 needs no MD ROM, scripts/loader_read.py)
    return SM.POOL_DDR + SM.LIB_AREA


def tables_end_ddr() -> int:
    """the shipped tables' end in DDR: wr_ld's room, ldr2's and the base id (the library's place until 2026-12-20)"""
    return x2_ddr() + x2_bytes() + BASE_ID_BYTES


def x2_ddr() -> int:
    """(load on use) ldr2's words in DDR: right after wr_ld's room (wr_ld copies them to the pool's block A at ready)"""
    return body_ddr() + BODY_BYTES


def x2_bytes() -> int:
    """ldr2's room in the pool's block A and ldrt's after it, as they ship"""
    from . import lou
    return lou.GROW + tab_boot_bytes()


def x2_room() -> int:
    from . import lou
    return lou.GROW


TAB_BOOT = 0x480                            # ldrt's room (ldtables.boot_program): the pool's, free again at ST 5


def tab_boot_bytes() -> int:
    return TAB_BOOT


def x2_ranges() -> list[tuple[int, int]]:
    """the words wr_ld lets a patch write: the units' (table_ranges), then those of stock's lookup the tables' unit writes
    (dnfw.waverider.ldtables; lamps.c's dry run knows the first only, so no lamp may name these)"""
    from . import ldtables
    at = [a for a, _m, _v in ldtables.patches()]
    return [*table_ranges(), (min(at), max(at) + 4)]


def x2_pools_dm() -> int:
    """(plugins.md 10.9) the DM address of the area pools' words (ldareas.pool_table: mask, lo, hi each), right before the
    patch ranges', where ldareas x_inpool reads them"""
    from . import ldareas
    return x2_ranges_dm() - 12 * len(ldareas.pool_table())


def x2_ranges_dm() -> int:
    """(2.0 stage 2) the DM address of the patch ranges' words (table_ranges: lo, hi each) at the end of ldr2's room, where
    ldserve x_inrange reads them"""
    from . import lou
    return lou.POOL_A[0] + lou.GROW - 8 * len(x2_ranges())


def x2_image() -> bytes:
    """ldr2's code (dnfw.waverider.ldserve x2_program), then zeros (LDR_TAIL at least: hwrules BRANCH-12), then the area
    pools' words (x2_pools_dm) and the patch ranges' words (x2_ranges_dm) to lou.GROW; then ldrt (ldtables.boot_program)"""
    from . import ldareas, lou
    code = _w4(_obj("ldr2"))
    pools = b"".join(struct.pack("<3I", *e) for e in ldareas.pool_table())
    rng = pools + b"".join(struct.pack("<2I", lo, hi) for lo, hi in x2_ranges())
    if len(code) + LDR_TAIL + len(rng) > lou.GROW:
        raise ValueError(f"ldr2.asm ({len(code)} bytes) and its {len(rng)} B of ranges leave fewer than {LDR_TAIL} bytes "
                         f"in its {lou.GROW} B room (dnfw.waverider.lou GROW: the main session's rule)")
    assert x2_pools_dm() == lou.POOL_A[0] + lou.GROW - len(rng)
    boot = _w4(_obj("ldrt"))
    if len(boot) + LDR_TAIL > tab_boot_bytes():
        raise ValueError(f"ldrt.asm ({len(boot)} bytes) leaves fewer than {LDR_TAIL} bytes in its {tab_boot_bytes()} B room")
    return code + bytes(lou.GROW - len(code) - len(rng)) + rng + boot + bytes(tab_boot_bytes() - len(boot))


def ready_ddr() -> tuple[int, int]:
    from ..sampler import machines as SM      # (not dsp: a readout of the DN2 needs no MD ROM, scripts/loader_read.py)
    return SM.POOL_DDR + SM.TABLE_READY, SM.TABLE_MAGIC


# -- the L1 part: the cache steps (ldrl1.asm at X_DM) -----------------------------------------------------------------

def nop48() -> list[tuple[str | None, str, str | None]]:
    return [(None, ".NOCOMPRESS;", None)] + [(None, "NOP;", None)] * 12 + [(None, ".COMPRESS;", None)]


def l1_program() -> list[tuple[str | None, str, str | None]]:
    """the D-cache written back and invalidated, then the I-cache invalidated (each only if that cache is on), SHL1C_CFG
    put back after each; FLUSH CACHE and SYNC; RTS. Probe 4's m_maint without its timing, run from L1 as the manual asks
    (PRM 8-9: twelve unrelated 48-bit instructions after a cache MMR access). Then ldtables.kept_lines. R9, R10, R11, I0 only."""
    p: list[tuple[str | None, str, str | None]] = []
    for k, (op, en) in enumerate(((DMCAWB | DMCAINV, DMCAEN), (ICAINV, ICAEN))):
        p += [(f"l1_c{k}", f"R9 = DM({SHL1C_CFG:#x});", None), *nop48(),
              (None, f"R11 = {en:#x};", None), (None, "R10 = R9 AND R11;", None), (None, "IF EQ JUMP {t};", f"l1_x{k}"),
              (None, f"R11 = {op:#x};", None), (None, "R10 = R9 OR R11;", None),
              (None, f"DM({SHL1C_CFG:#x}) = R10;", None), *nop48(),
              (None, f"DM({SHL1C_CFG:#x}) = R9;", None), *nop48(),
              (f"l1_x{k}", "NOP;", None)]
    from . import ldtables
    return [*p, (None, "FLUSH CACHE;", None), (None, "SYNC;", None), *ldtables.kept_lines()]


def l1_image() -> bytes:
    return _w4(_obj("ldrl1"))


L1_TAIL = 20                                 # 80 B of zeros (48-bit NOPs) after the L1 part (hwrules BRANCH-12)


# -- the loader, wr_ld (ldr.asm, L2 at LDR_DM) ------------------------------------------------------------------------

# (load on use, 2026-12-14: wr_ld outgrew its room) wr_ld and ldr2 reach their L1 words through I3 = I3_BASE: DM(k, I3)
# is 4 bytes where DM(address) is 6 (selas, measured); I3 is saved at wr_ld's entry and given back at its exit
I3_BASE = 0x26FF80
I3_WORDS = range(-32, 32)                   # the 6-bit offset's words (data6, signed)


def ref(addr: int) -> str:
    """the operand for the word at ADDR: DM(k, I3) inside I3's reach, else DM(ADDR)"""
    k, r = divmod(addr - I3_BASE, 4)
    return f"DM({k}, I3)" if not r and k in I3_WORDS else f"DM({addr:#x})"


def _ld(reg: str, key: str) -> tuple[None, str, None]:
    return (None, f"{reg} = {ref(S[key])};", None)


def _st(key: str, reg: str) -> tuple[None, str, None]:
    return (None, f"{ref(S[key])} = {reg};", None)


def _set(key: str, value: int, reg: str = "R9") -> list[tuple[None, str, None]]:
    return [(None, f"{reg} = {value:#x};", None), _st(key, reg)]


def _zero_genie_counts() -> list[tuple[None, str, None]]:
    """(2.0 stage 3, D5) the insert genies' run counts to 0 with CNT_U / CNT_B (R9 is 0 after the first _set)"""
    return [_st(f"CNT_G{i}", "R9") for i in range(len(COUNTED))]   # (stage 4: 8 counters, wr_ld's room) R9 already 0


def _if_st(value: int, label: str) -> list[tuple[str | None, str, str | None]]:
    return [(None, f"R10 = {value};", None), (None, "COMP(R9, R10);", None), (None, "IF EQ JUMP {t};", label)]


def program(return_sw: int) -> list[tuple[str | None, str, str | None]]:
    """wr_ld. In: from wr_ldrb (R9, R10, R11, I0, I1 saved in mbx's five words); R12..R15 and I4 saved here. M6 = 1 (the
    C run time's). Out: JUMP RETURN_SW with every register as it came. Needs ldrl1.json (the L1 part) assembled first."""
    from . import mbx
    from . import storeprobe as SP
    if SP.ENABLED:                              # (its RES words are load on use's LOU_WORDS, its ld_cp is gone: a probe build
        raise ValueError("the store probe and load on use cannot be built together (the probe: d63aa731's parent)")
    lib = lib_ddr()
    body = lib + 4 * LIB_HDR
    p: list[tuple[str | None, str, str | None]] = [("wr_ld", f"DM({SV[SAVED[0]]:#x}) = {SAVED[0]};", None)]
    p += [(None, f"DM({SV[r]:#x}) = {r};", None) for r in SAVED[1:]]
    p += [(None, f"I3 = {I3_BASE:#x};", None)]                           # (load on use: the words' base, ref)
    p += [(None, "R9 = EMUCLK;", None), _st("T0", "R9")]                  # (load on use: wr_ld's cycles, LLAST / LMAX)
    p += [_ld("R9", "BLOCKS"), (None, "R9 = R9 + 1;", None), _st("BLOCKS", "R9"), _ld("R9", "ST")]
    p += _if_st(ST_WAIT, "ld_wait") + _if_st(ST_SUM, "ld_sum") + _if_st(ST_UNIT, "ld_unit")
    p += _if_st(ST_DONE, "sp_run" if SP.ENABLED else "ld_serve")        # (the store probe, a test build: its ops at ST 5)
    from . import ldtables
    p += _if_st(ST_TABS, "ld_tabs")                                      # (after ST 5's test: no cycle more when serving)
    p += [(None, "JUMP {t};", "ld_out"),                                 # 6, 7: nothing more (3, 4: no longer used)
          ("ld_tabs", f"CALL {ldtables.boot_sw():#x};", None), (None, "JUMP {t};", "ld_out")]

    # 0: the library's header (the tables READY: wr_ldrb checked it), once this boot's ColdFire has sent it (LIB_READY)
    rd, _magic = ready_ddr()
    p += SP.init_lines("ld_wait") if SP.ENABLED else []                  # (the store probe: nothing running, no stale request)
    p += [(None if SP.ENABLED else "ld_wait", f"R9 = DM({rd + LIB_READY_AT:#x});", None), (None, f"R10 = {LIB_READY:#x};", None),
          (None, "COMP(R9, R10);", None), (None, "IF NE JUMP {t};", "ld_out"),                 # not yet: wait
          (None, f"R9 = DM({lib + 8:#x});", None), _st("SEEN_UNITS", "R9"),
          (None, f"R9 = DM({lib + 12:#x});", None), _st("SEEN_BODY", "R9"),
          (None, f"R9 = DM({lib + 16:#x});", None), _st("SEEN_SUM", "R9"),
          (None, f"R9 = DM({lib:#x});", None), (None, f"R10 = {LIB_MAGIC:#x};", None), (None, "COMP(R9, R10);", None),
          (None, "IF NE JUMP {t};", "ld_badlib"),
          (None, f"R9 = DM({lib + 4:#x});", None), (None, f"R10 = {VERSION};", None), (None, "COMP(R9, R10);", None),
          (None, "IF NE JUMP {t};", "ld_badlib"),
          (None, f"R9 = DM({lib + 8:#x});", None), (None, "R9 = PASS R9;", None),     # no unit (no lamp): done
          (None, "IF EQ JUMP {t};", "ld_none"),
          (None, f"R9 = DM({lib + 12:#x});", None), (None, f"R10 = {max_body_words()};", None),   # 0 < body <= the room
          (None, "COMP(R9, R10);", None), (None, "IF GT JUMP {t};", "ld_badlib"),
          (None, "R9 = PASS R9;", None), (None, "IF LE JUMP {t};", "ld_badlib"),
          (None, f"R9 = DM({lib + 8:#x});", None), (None, f"R10 = {MAX_UNITS};", None),       # 0 <= units <= MAX_UNITS
          (None, "COMP(R9, R10);", None), (None, "IF GT JUMP {t};", "ld_badlib"),
          (None, "R9 = PASS R9;", None), (None, "IF LT JUMP {t};", "ld_badlib"),
          *_set("POS", 0), *_set("SUM", 0), *_set("TRIES", 0), *_set("CNT_U", 0), *_set("CNT_B", 0), *_zero_genie_counts(),
          *_set("ST", ST_SUM),
          (None, "JUMP {t};", "ld_out"),
          ("ld_none", "R9 = 0;", None), *_set("CNT_U", 0), *_set("CNT_B", 0), *_zero_genie_counts(),
          _st("K", "R9"), (None, "JUMP {t};", "ld_ready"),                  # (no unit: serving, every LOAD refused)
          ("ld_badlib", "R9 = " + str(ST_BADLIB) + ";", None), _st("ST", "R9"), (None, "JUMP {t};", "ld_out")]

    # 1: the body's sum, CHUNK words a block
    p += [("ld_sum", f"R12 = DM({lib + 12:#x});", None),                  # R12 = the body's words
          _ld("R13", "POS"), (None, "R11 = R12 - R13;", None), (None, f"R14 = {CHUNK};", None),
          (None, "R11 = MIN(R11, R14);", None),                            # R11 = this block's words (> 0)
          (None, f"R9 = {body:#x};", None), (None, "R10 = LSHIFT R13 BY 2;", None), (None, "R9 = R9 + R10;", None),
          (None, "I0 = R9;", None), (None, "R13 = R13 + R11;", None), _st("POS", "R13"),
          _ld("R10", "SUM"), (None, "CALL {t};", "ld_sm"), _st("SUM", "R10"),
          (None, "COMP(R13, R12);", None), (None, "IF LT JUMP {t};", "ld_out"),
          (None, f"R9 = DM({lib + 16:#x});", None), (None, "COMP(R9, R10);", None), (None, "IF EQ JUMP {t};", "ld_sumok"),
          _ld("R9", "TRIES"), (None, "R9 = R9 + 1;", None), _st("TRIES", "R9"),
          (None, f"R10 = {TRIES};", None), (None, "COMP(R9, R10);", None), (None, "IF GE JUMP {t};", "ld_badlib"),
          *_set("POS", 0), *_set("SUM", 0), (None, "JUMP {t};", "ld_out"),        # again (ST stays 1)
          ("ld_sumok", "R9 = 0;", None), _st("CUR", "R9"), _st("K", "R9"), *_set("ST", ST_UNIT),
          (None, "JUMP {t};", "ld_out")]

    # 2: (load on use) the unit index, one unit a block, then ready; 5: serving (dnfw.waverider.ldserve)
    from . import ldserve
    p += ldserve.index_program(lib)
    p += ldserve.serve_program()

    if SP.ENABLED:
        p += SP.program()
    # out: the page (every OUT_EVERY-th block, no answer waiting), every register back, on to the per-block call
    p += page_program()
    p += [("ld_ret", f"I4 = DM({SV['I4']:#x});", None)]
    p += [(None, f"{r} = DM({SV[r]:#x});", None) for r in SAVED if r != "I4"]
    p += [(None, f"I0 = DM({mbx.SAVE_I0:#x});", None), (None, f"I1 = DM({mbx.SAVE_I1:#x});", None),
          (None, f"R9 = DM({mbx.SAVE_R9:#x});", None), (None, f"R10 = DM({mbx.SAVE_R10:#x});", None),
          (None, f"R11 = DM({mbx.SAVE_R11:#x});", None), (None, f"JUMP {return_sw:#x};", None)]

    # subroutines
    p += [("ld_hdr", f"R9 = {body:#x};", None), _ld("R10", "CUR"), (None, "R10 = LSHIFT R10 BY 2;", None),
          (None, "R9 = R9 + R10;", None), (None, "I4 = R9;", None), (None, "RTS;", None),
          # R10 += the R11 (> 0) words from I0
          ("ld_sm", "R9 = DM(I0, M6);", None), (None, "R10 = R10 + R9;", None), (None, "R11 = R11 - 1;", None),
          (None, "IF NE JUMP {t};", "ld_sm"), (None, "RTS;", None)]
    return p


def page_program() -> list[tuple[str | None, str, str | None]]:
    """at ld_out: every OUT_EVERY-th block (BLOCKS) with MBX_DUE 0, MBX_UNITS = the seq (OUT_TAG | page << 8 | ST's low
    byte; page 0 and page 1 by turns, load on use), then PAGE's (PAGE1's) 7 words as low / high halves, and MBX_DUE = 1 (probe 2's road: smp.asm sends it in place of an idle packet;
    the ColdFire's mbx_in keeps it in the monitor's rep_seq / rep[7]). R9, R10, R11, I0, I1 only"""
    from ..sampler import machines as SM
    from . import mbx
    assert len(PAGE) == mbx.RAW_WORDS
    p = [("ld_out", _ld("R9", "BLOCKS")[1], None), (None, f"R10 = {OUT_EVERY - 1};", None), (None, "R10 = R9 AND R10;", None),
         (None, "IF NE JUMP {t};", "ld_ret"),
         (None, f"R10 = DM({SM.MBX_DUE:#x});", None), (None, "R10 = PASS R10;", None), (None, "IF NE JUMP {t};", "ld_ret"),
         (None, f"R10 = {SM.MBX_UNITS:#x};", None), (None, "I1 = R10;", None),
         _ld("R11", "ST"), (None, "R9 = 0xFF;", None), (None, "R11 = R11 AND R9;", None),
         (None, f"R10 = {OUT_TAG:#x};", None), (None, "R10 = R10 OR R11;", None),
         # (load on use) every other page is page 1 (PAGE1: the request DONE and its answer), its seq's bits 8.. = 1
         _ld("R9", "BLOCKS"), (None, f"R9 = LSHIFT R9 BY {-(OUT_EVERY.bit_length() - 1)};", None), (None, "R11 = 1;", None),
         (None, "R9 = R9 AND R11;", None), (None, "IF NE JUMP {t};", "ld_pg1"),
         (None, "DM(I1, M6) = R10;", None)]
    for first, n in PAGE_RUNS:
        p += [(None, f"R9 = {S[first]:#x};", None), (None, "I0 = R9;", None), (None, f"R11 = {n};", None), (None, "CALL {t};", "ld_pg")]
    p += [(None, "JUMP {t};", "ld_pgd"),
          ("ld_pg1", "R11 = 0x100;", None), (None, "R10 = R10 OR R11;", None), (None, "DM(I1, M6) = R10;", None)]
    for first, n in PAGE1_RUNS:
        p += [(None, f"R9 = {S[first]:#x};", None), (None, "I0 = R9;", None), (None, f"R11 = {n};", None), (None, "CALL {t};", "ld_pg")]
    p += [("ld_pgd", "R10 = 1;", None), (None, f"DM({SM.MBX_DUE:#x}) = R10;", None), (None, "JUMP {t};", "ld_ret"),
          # R11 words from I0 into I1 as low / high halves
          ("ld_pg", "R9 = DM(I0, M6);", None), (None, "R10 = LSHIFT R9 BY 16;", None), (None, "R10 = LSHIFT R10 BY -16;", None),
          (None, "DM(I1, M6) = R10;", None), (None, "R10 = LSHIFT R9 BY -16;", None), (None, "DM(I1, M6) = R10;", None),
          (None, "R11 = R11 - 1;", None), (None, "IF NE JUMP {t};", "ld_pg"), (None, "RTS;", None)]
    return p


def count_lines(which: str) -> list[str]:
    """the head of a units' machine's render (COUNT): its count + 1, R12 only (the dispatch clobbers R12 before every body)"""
    a = S["CNT_U" if which == "unit" else "CNT_B"]
    return [f"R12 = DM({a:#x});", "R12 = R12 + 1;", f"DM({a:#x}) = R12;"]


def genie_count_lines(name: str) -> list[str]:
    """(2.0 stage 3, D5; the main session's DN2 round of checkpoint A, where USB carried no track audio) the head of an
    insert genie's "run" step in its unit: CNT_G<i> + 1, R12 only (genie_call stored the return before it). The DN2 readout:
    scripts/loader_read.py --genies (a DSP peek): moving while the insert plays = the unit runs from DDR"""
    a = S[f"CNT_G{INS_UNITS.index(name)}"]
    return [f"R12 = DM({a:#x});", "R12 = R12 + 1;", f"DM({a:#x}) = R12;"]


def max_body_words() -> int:
    """the library's body may fill its store (2026-12-20: sampler.machines LIB_STORE, less the header)"""
    from ..sampler import machines as SM
    return SM.LIB_STORE // 4 - LIB_HDR


LDR_TAIL = 80                                # bytes of zeros at least after the loader's code (BRANCH-12)


def boot_image(code: bytes) -> bytes:
    """what the boot stream puts at LDR_DM: wr_ldrb's code (CODE, loaded bytes), then zeros to the span's end (a fill block;
    wr_ld is copied over them at LDR2_DM at run time)"""
    if len(_w4(code)) + LDR_TAIL > BOOT_ROOM:
        raise ValueError(f"ldrb.asm ({len(code)} bytes) leaves fewer than {LDR_TAIL} bytes before wr_ld's room")
    if len(l1_image()) + 4 * L1_TAIL > X_BYTES:
        raise ValueError(f"ldrl1.asm ({len(l1_image())} bytes) and its tail do not fit X_BYTES")
    return _w4(code) + bytes(LDR_SPAN - len(_w4(code)))


def boot_program(return_sw: int) -> list[tuple[str | None, str, str | None]]:
    """wr_ldrb (ldrb.asm at LDR_SW). In: mbx.asm's exit. R9, R10, R11, I0, I1 saved in mbx's five words (wr_ld, or this
    part's own exit, gives them back). M6 = 1. Needs ldrl1 and ldr assembled, and the tables settled (their sum)."""
    from ..md import core as md_core
    from ..sampler import machines as SM
    from . import mbx
    l1 = _words(l1_image())
    code = _words(_w4(_obj("ldr")))
    rd, magic = ready_ddr()
    prog = [
        ("wr_ldrb", f"DM({mbx.SAVE_R9:#x}) = R9;", None), (None, f"DM({mbx.SAVE_R10:#x}) = R10;", None),
        (None, f"DM({mbx.SAVE_R11:#x}) = R11;", None), (None, f"DM({mbx.SAVE_I0:#x}) = I0;", None),
        (None, f"DM({mbx.SAVE_I1:#x}) = I1;", None),
        _ld("R9", "BOOT"), (None, f"R10 = {BOOT_OK:#x};", None), (None, "COMP(R9, R10);", None),
        (None, f"IF EQ JUMP {LDR2_SW:#x};", None),                          # booted: wr_ld
        (None, f"R10 = {BOOT_ARMED:#x};", None), (None, "COMP(R9, R10);", None), (None, "IF EQ JUMP {t};", "lb_rdy"),
        (None, "R9 = PASS R9;", None), (None, "IF NE JUMP {t};", "lb_ret"),    # BOOT_BAD: nothing more
        (None, f"DM({rd + LIB_READY_AT:#x}) = R9;", None),                   # 0, the first block: the boot before's
        (None, f"R9 = {BOOT_ARMED:#x};", None), _st("BOOT", "R9"),           # library word cleared (LIB_READY)
        ("lb_rdy", f"R9 = DM({rd:#x});", None), (None, f"R10 = {magic:#x};", None), (None, "COMP(R9, R10);", None),
        (None, "IF NE JUMP {t};", "lb_ret"),                                  # the tables: READY,
        (None, f"R9 = DM({rd + SM.TABLE_SUM_AT:#x});", None), (None, f"R10 = {md_core.table_sum():#x};", None),
        (None, "COMP(R9, R10);", None), (None, "IF NE JUMP {t};", "lb_ret"),  # and this build's (not a stale READY)
        (None, f"R9 = DM({rd + LIB_READY_AT:#x});", None), (None, f"R10 = {LIB_READY:#x};", None),
        (None, "COMP(R9, R10);", None), (None, "IF NE JUMP {t};", "lb_ret"),  # and THIS boot's page (BOOT_STALE above)
        (None, f"R9 = {l1_ddr():#x};", None), (None, "I0 = R9;", None),        # the L1 part -> X_DM, then its zeros
        (None, f"R9 = {X_DM:#x};", None), (None, "I1 = R9;", None), (None, f"R11 = {len(l1)};", None),
        (None, "CALL {t};", "lb_cp"),
        (None, "R9 = 0;", None), (None, f"R11 = {L1_TAIL};", None),
        ("lb_z", "DM(I1, M6) = R9;", None), (None, "R11 = R11 - 1;", None), (None, "IF NE JUMP {t};", "lb_z"),
        (None, f"R9 = {body_ddr():#x};", None), (None, "I0 = R9;", None),      # wr_ld -> LDR2_DM
        (None, f"R9 = {LDR2_DM:#x};", None), (None, "I1 = R9;", None), (None, f"R11 = {len(code)};", None),
        (None, "CALL {t};", "lb_cp"),
        (None, f"R9 = {X_DM:#x};", None), (None, "I0 = R9;", None), (None, f"R11 = {len(l1)};", None),
        (None, "CALL {t};", "lb_sm"), (None, f"R9 = {sum_words(l1):#x};", None), (None, "COMP(R9, R10);", None),
        (None, "IF NE JUMP {t};", "lb_bad"),                                  # both summed where they landed
        (None, f"R9 = {LDR2_DM:#x};", None), (None, "I0 = R9;", None), (None, f"R11 = {len(code)};", None),
        (None, "CALL {t};", "lb_sm"), (None, f"R9 = {sum_words(code):#x};", None), (None, "COMP(R9, R10);", None),
        (None, "IF NE JUMP {t};", "lb_bad"),
        (None, "FLUSH CACHE;", None), (None, "SYNC;", None),
        (None, f"CALL {X_SW:#x};", None),                                     # the cache steps: wr_ld fetched as written
        (None, f"R9 = {BOOT_OK:#x};", None), _st("BOOT", "R9"), (None, "JUMP {t};", "lb_ret"),
        ("lb_bad", f"R9 = {BOOT_BAD:#x};", None), _st("BOOT", "R9"),
        ("lb_ret", f"I0 = DM({mbx.SAVE_I0:#x});", None), (None, f"I1 = DM({mbx.SAVE_I1:#x});", None),
        (None, f"R9 = DM({mbx.SAVE_R9:#x});", None), (None, f"R10 = DM({mbx.SAVE_R10:#x});", None),
        (None, f"R11 = DM({mbx.SAVE_R11:#x});", None), (None, f"JUMP {return_sw:#x};", None),
        ("lb_cp", "R9 = DM(I0, M6);", None), (None, "DM(I1, M6) = R9;", None),   # R11 words I0 -> I1
        (None, "R11 = R11 - 1;", None), (None, "IF NE JUMP {t};", "lb_cp"), (None, "RTS;", None),
        ("lb_sm", "R10 = 0;", None),                                          # R10 = the sum of R11 words from I0
        ("lb_sl", "R9 = DM(I0, M6);", None), (None, "R10 = R10 + R9;", None),
        (None, "R11 = R11 - 1;", None), (None, "IF NE JUMP {t};", "lb_sl"), (None, "RTS;", None)]
    assert not any("I3" in t for _lab, t, _g in prog), "wr_ldrb runs before wr_ld sets I3 (ref)"
    return prog
