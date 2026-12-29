"""Multitone stage 1's scheduled erase at power-on (csrc/multitone/s1erase.c; docs/design/multitone/erase-split2.md 3.1,
4, 6.2), from reset in the ColdFire emulator (scripts/emu_multitone_s1.py's run 1). Emulator only.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1)
    python scripts/emu_mt_erase.py STAGE1.syx --case CASE --card OUT.img --json OUT

The card: stock's formatted header at sector 0, a root (pick 0), filler in slot 5's part, around it, in DN2V, in the
pool and the library, and a request MTER (0x4D80F0) made as a receiver writes it. Stock's TRIM entry (0x4012c792) is
played by Python (each call logged; the sectors then read as zeros until written again). Cases:

  slot      SLOT 5 with its plan id (2.6.2: 87752d36): DONE; TRIM calls exactly cover 0x4EC000..0x4EFFFF in 2,048s; the
            result MTEZ (DONE, 16,384 of 16,384, 64 of 64 checks, its CRC), the request cleared
  samples   SAMPLES (58c20536; DN2F 0x6FF800..0x6FF80E since stage 1 1.3.0): DONE; the calls cover exactly DN2X, DN2F and DN2L to the ceiling; the pool kept
  samplestop SAMPLES with a library extent END-0x1FFF..END (2026-12-12, the registry's top ranges): phase 0 erases
            END-0x1FFF..END-0x1800 alone; Overtone's, DigiRust's and RIFT's ranges (END-0x17FF..END, their settings
            OVSS, DRSS, RSET) kept byte for byte; an extent inside RIFT's range erases nothing
  data4, data5, data6  DATA(4) RIFT (edb1dcfd), DATA(5) Overtone (8ce3e89d), DATA(6) DigiRust (ead5c5b9), no slot
            identified, the web manager's planErase ids (multitone ec41c57): DONE; the calls cover exactly the plan
            (its top range resolved at END; RIFT's: + upstream's formats it implements); the others' top ranges kept
  data3     DATA(3), no slot identified (02326120): DONE; the calls cover the design's six spans; DN2V kept
  resume    SLOT 5 with a checkpoint (job 0, next 0x4EE000, 8,192 done): only 0x4EE000..0x4EFFFF erased, DONE 16,384
  changed   SLOT 5 with a wrong plan id: CHANGED, no TRIM, the request cleared
  refused   SLOT 5 with DATA's confirm word: REFUSED, no TRIM, the request cleared
  inuse     SLOT 5 whose header is valid again (an install since): CHANGED, no TRIM
  stop      STOP held: nothing read but stock's, no TRIM, the request still there
  slotpick  SLOT 5 while the root's pick is 5 (its install begun, never ended: the header zeros): DONE, then the root
            written as FORGET leaves it (pick 0, GONE), so the same power-on shows SLOT EMPTY / PICK WHAT TO BOOT; NO
            (or the time-out): GONE cleared, last why PLAY
  everything EVERYTHING (59b5f3b5) with the root's pick 3 (a valid header there): the TRIMs cover exactly 0x4D8000 ..
            the device's end less DN2V (the request's sectors last); every stock sector byte for byte (sector 0, the store,
            the FS, the factory buffer); the root written fresh with pick 0 and GONE, the SLOT EMPTY / PICK WHAT TO BOOT
            frame shown, the list run (NO), GONE cleared; a second power-on on the +Drive it left boots as plain stage 1
            (no pick, nothing written)
  gone      no request; the root's pick 0 with MT1_ROOT_GONE (a FORGET of the pick): the list opens (PICK WHAT TO
            BOOT), NO at 3 s: the root written with GONE cleared (pick 0, last why PLAY), stock goes on
Every case: the changed sectors lie inside the plan's spans or the four MTER sectors; sector 0 and the stock store
untouched; then stock goes on (its DSP upload reached: the power-on boots).
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys
import zlib

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))


TRIM = 0x4012C792
DRV_BASE, PART = 0x4D8000, 0x4000
REQ, CKA, CKB, RES = 0x4D80F0, 0x4D80F1, 0x4D80F2, 0x4D80F3
DEV = 48_340_992
CEIL = ((DEV - 0x200000) // 0x800) * 0x800
END = DEV - 1
WORD = {1: b"SMPL", 2: b"DATA", 3: b"SLOT", 4: b"EVRY"}
SLOT5 = (DRV_BASE + 5 * PART, DRV_BASE + 6 * PART - 1)
PLANS = {   # 2.6.2's worked examples (48,340,992 sectors)
    "slot": (3, 5, 0x87752D36, [SLOT5]),
    "everything": (4, 0, 0x59B5F3B5, [(0x4D8000, 0x5FFBFF), (0x5FFC01, DEV - 1)]),
    "samples": (1, 0, 0x58C20536, [(0x6F0000, 0x6F0700), (0x6FF800, 0x6FF80E), (0x700000, CEIL - 1)]),
    "data3": (2, 3, 0x02326120, [(0x5EE800, 0x5FFBFF), (0x5FFC01, 0x6C8000), (0x6D0000, 0x6D0001),
                                 (0x6D0100, 0x6E02FF), (0x6E0400, 0x6EEDFF), (0x6F0800, 0x6FF000)]),
    # 2026-12-12: the registry's lines 4..6 (multitone ec41c57; ids from site/multitone-fw.js planErase)
    "data4": (2, 4, 0xEDB1DCFD, [(0x600000, 0x6C8000), (0x6D0000, 0x6D0001), (0x6D0100, 0x6E02FF),
                                 (0x6E0400, 0x6E04FF), (0x6FF000, 0x6FF000), (END - 0x7FF, END)]),
    "data5": (2, 5, 0x8CE3E89D, [(END - 0x17FF, END - 0x1000)]),
    "data6": (2, 6, 0xEAD5C5B9, [(END - 0xFFF, END - 0x800)]),
}
PLANS["samplestop"] = PLANS["samples"]
CASES = ("slot", "samples", "data3", "resume", "changed", "refused", "inuse", "stop", "gone", "slotpick", "everything",
         "samplestop", "data4", "data5", "data6")
TOP = {"OVSS": END - 0x17FF, "DRSS": END - 0xFFF, "RSET": END - 0x7FF}     # the members' settings (formats 24..26)
STOCK_MORE = (2, 0x801, 0x1000, 0x58000, 0x200000, 0x457FFF, 0x458000, 0x4D0000)   # stock's store, FS, factory buffer
FILLER = (0, 1, 0x7FF, 0x800, 0x4D7FFF, DRV_BASE + 5 * PART - 1, DRV_BASE + 5 * PART, DRV_BASE + 5 * PART + 1,
          DRV_BASE + 5 * PART + 0x2000, DRV_BASE + 6 * PART - 1, DRV_BASE + 6 * PART, 0x5EE800, 0x5FFBFF, 0x5FFC00,
          0x5FFC01, 0x600000, 0x6C8001, 0x6F0000, 0x700000, 0x700002, CEIL - 1, CEIL + 0x50, CEIL + 0x800, DEV - 1,
          END - 0x1FFF, END - 0x1800, END - 0x17FF, END - 0x1000, END - 0xFFF, END - 0x800, END - 0x7FF, END - 0x10)

CELLS = 0x5D8000
# DATA(3)'s cells (4.2 rule 6): (spelling, section numbers) -> erased when every section is 3's
CELL_SET = [(0, ()), (2, (1, 3)), (2, (1,)), (2, (2, 3)), (2, (3,)), (0, ())]
CELL_GONE = [0, 4, 5]


def cell(spelling: int, numbers: tuple) -> bytes:
    rec = b"".join(struct.pack(">HH", n, 2) + b"\x5a\xa5" for n in numbers)
    c = bytearray(512)
    c[0:5] = b"DN2W\x01"
    c[6:8] = struct.pack(">H", len(rec))
    c[19] = spelling
    c[20:20 + len(rec)] = rec
    if not rec:
        c[20:24] = b"WISH"                                          # (our fields alone: any bytes)
    return bytes(c)


# SAMPLES' phase 0 (4.4): library index entries (lib.c, little-endian): one straddling the ceiling, one above it, one
# below it (the bulk's), one whose check fails (never named)
ENTRIES = [(CEIL - 0x10, 0x20, True), (CEIL + 0x100, 0x300, True), (0x800000, 0x40, True), (CEIL + 0x800, 0x10, False)]
ABOVE = [(CEIL, CEIL + 0xF), (CEIL + 0x100, CEIL + 0x3FF)]
# samplestop: one extent END-0x1FFF..END over the registry's top ranges (END-0x17FF..END), one inside RIFT's
ENTRIES_TOP = [(END - 0x1FFF, 0x2000, True), (END - 0x7FF, 0x100, True)]
ABOVE_TOP = [(END - 0x1FFF, END - 0x1800)]


def lib_entry(first: int, sectors: int, good: bool) -> bytes:
    e = bytearray(64)
    e[0:4] = first.to_bytes(4, "little")
    e[4:8] = (sectors * 256).to_bytes(4, "little")
    e[20:24] = sectors.to_bytes(4, "little")
    e[24:30] = b"SAMPLE"
    a, b = 1, 0
    for x in e[:60]:
        a = (a + x) % 65521
        b = (b + a) % 65521
    e[60:64] = (((b << 16 | a) ^ 0x4C494245) ^ (0 if good else 1)).to_bytes(4, "little")
    return bytes(e)


failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("  ok    " if ok else "  FAIL  ") + name + (f"  ({detail})" if detail else ""), flush=True)
    if not ok:
        failures.append(name)


def rec(magic: bytes, body: bytes) -> bytes:
    """a record: magic, layout 1, size, BODY, its CRC-32 (2.6.3)"""
    head = magic + struct.pack(">HH", 1, 12 + len(body)) + body
    return (head + struct.pack(">I", zlib.crc32(head))).ljust(512, b"\0")


def request(op: int, target: int, pid: int, word: bytes, serial: int = 1) -> bytes:
    return rec(b"MTER", struct.pack(">III", op, target, pid) + word + struct.pack(">I", serial))


def checkpoint(serial: int, pid: int, seq: int, job: int, nxt: int, done: int, total: int) -> bytes:
    return rec(b"MTEC", struct.pack(">IIIBBHIII", serial, pid, seq, 2, 0, job, nxt, done, total))


def filler(s: int) -> bytes:
    return bytes((s * 7 + k) & 0xFF or 1 for k in range(512))


def make_card(path: pathlib.Path, case: str) -> tuple:
    import drive_card
    import emu_multitone_s1 as S1
    op, target, pid, spans = PLANS.get(case, PLANS["slot"])           # (slotpick: SLOT 5 too)
    word = WORD[op]
    if case == "changed":
        pid ^= 1
    if case == "refused":
        word = WORD[2]
    # (resume: the first half of slot 5's part was erased before the power cut the checkpoint stands for)
    sectors = {s: filler(s) for s in FILLER + STOCK_MORE if case != "resume" or not SLOT5[0] <= s < SLOT5[0] + 0x2000}
    sectors[0] = drive_card.STORE_HEADER.ljust(512, b"\0")
    sectors[DRV_BASE] = S1.root_bytes(0).ljust(512, b"\0")
    sectors[REQ] = request(op, target, pid, word) if case != "gone" else bytes(512)
    if case == "slotpick":
        body = struct.pack(">7I", 0x4D54524F, 1, 5, 0, 0, 0, 0)          # pick 5 (slot 5's header: zeros)
        sectors[DRV_BASE] = (body + struct.pack(">I", zlib.crc32(body))).ljust(512, b"\0")
    if case == "gone":
        body = struct.pack(">7I", 0x4D54524F, 1, 0, 0, 0, 0, 2)          # pick 0, flags MT1_ROOT_GONE
        sectors[DRV_BASE] = (body + struct.pack(">I", zlib.crc32(body))).ljust(512, b"\0")
    if case in ("samples", "samplestop"):
        sectors[0x700001] = b"".join(lib_entry(*x) for x in (ENTRIES if case == "samples" else ENTRIES_TOP)).ljust(512, b"\0")
    if case == "data3":
        for k, (sp, nums) in enumerate(CELL_SET):
            sectors[CELLS + k] = cell(sp, nums)
    if case == "resume":
        sectors[CKA] = checkpoint(1, pid, 3, 0, SLOT5[0] + 0x2000, 0x2000, 0x4000)
    if case in ("inuse", "everything"):
        import mt_slot
        from emu import dspboot
        from emulib.machine import SYX
        s2 = mt_slot.slot_v2(dspboot.container(SYX))
        at = SLOT5[0] if case == "inuse" else DRV_BASE + 3 * PART
        sectors[at] = s2.header(b"AGAIN").ljust(512, b"\0")
    if case == "everything":
        body = struct.pack(">7I", 0x4D54524F, 1, 3, 0, 0, 0, 0)          # pick 3: a valid header there
        sectors[DRV_BASE] = (body + struct.pack(">I", zlib.crc32(body))).ljust(512, b"\0")
    with open(path, "wb") as f:
        f.truncate(DEV * 512)
        for s, d in sorted(sectors.items()):
            f.seek(s * 512)
            f.write(d)
    return op, target, pid, spans, sectors


class Shadow:
    """the sectors TRIMmed so far (merged, sorted intervals) and those written again since: a read sees a TRIMmed
    sector as zeros until it is written again"""

    def __init__(self) -> None:
        self.lo: list[int] = []
        self.hi: list[int] = []
        self.again: set[int] = set()

    def trim(self, a: int, n: int) -> None:
        import bisect
        z = a + n - 1
        self.again = {s for s in self.again if not a <= s <= z}
        i = bisect.bisect_left(self.hi, a - 1)
        j = i
        while j < len(self.lo) and self.lo[j] <= z + 1:
            a, z = min(a, self.lo[j]), max(z, self.hi[j])
            j += 1
        self.lo[i:j], self.hi[i:j] = [a], [z]

    def erased(self, s: int) -> bool:
        import bisect
        i = bisect.bisect_right(self.lo, s) - 1
        return i >= 0 and s <= self.hi[i] and s not in self.again

    def overlaps(self, a: int, n: int) -> list[tuple[int, int]]:
        import bisect
        i = max(0, bisect.bisect_right(self.lo, a) - 1)
        out = []
        while i < len(self.lo) and self.lo[i] < a + n:
            if self.hi[i] >= a:
                out.append((max(a, self.lo[i]), min(a + n - 1, self.hi[i])))
            i += 1
        return out


def setup_trim(log: list, trims: list, sh: Shadow, roots: list | None = None):
    """stock's TRIM played by Python (Shadow keeps what reads as erased)"""
    from unicorn import UC_HOOK_CODE
    from unicorn.m68k_const import UC_M68K_REG_A7, UC_M68K_REG_D0

    def setup(m, st, out):
        card = m.esdhc.card
        data_for, write_data = card.data_for, card.write_data

        def rd(idx, arg=0, length=None):
            d = data_for(idx, arg, length)
            if idx != 18 or d is None or not sh.lo:
                return d
            b = None
            for x, y in sh.overlaps(arg, len(d) // 512):
                for s in range(x, y + 1):
                    if s not in sh.again:
                        b = b if b is not None else bytearray(d)
                        b[512 * (s - arg):512 * (s - arg) + 512] = bytes(512)
            return d if b is None else bytes(b)

        def wr(idx, arg, payload):
            write_data(idx, arg, payload)
            if idx == 25:
                sh.again.update(range(arg, arg + len(payload) // 512))
                if roots is not None and arg == DRV_BASE:
                    roots.append(bytes(payload[:32]))
                log.append(("W", arg, len(payload) // 512))

        card.data_for, card.write_data = rd, wr

        def at_write(uc, address, size, user):
            sp = uc.reg_read(UC_M68K_REG_A7)
            s_, nb = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
            print(f"    write {s_:#x} {nb} B, {st['n']:,} instructions", flush=True)
        m.uc.hook_add(UC_HOOK_CODE, at_write, begin=0x4012CA60, end=0x4012CA60)

        def at_read(uc, address, size, user):
            if trims:
                sp = uc.reg_read(UC_M68K_REG_A7)
                s_, nb = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
                print(f"    read {s_:#x} {nb} B, {st['n']:,} instructions", flush=True)
        m.uc.hook_add(UC_HOOK_CODE, at_read, begin=0x4012C87A, end=0x4012C87A)

        def at_trim(uc, address, size, user):
            sp = uc.reg_read(UC_M68K_REG_A7)
            s, n = struct.unpack(">2I", bytes(uc.mem_read(sp + 4, 8)))
            trims.append((s, n, len(trims)))
            if len(trims) % 128 == 1:
                print(f"    TRIM #{len(trims)} at {s:#x} +{n}, {st['n']:,} instructions", flush=True)
            sh.trim(s, n)
            log.append(("T", s, n))
            uc.reg_write(UC_M68K_REG_D0, 0)
        m.uc.mem_write(TRIM, bytes.fromhex("70004e75"))           # moveq #0,%d0 ; rts
        m.uc.hook_add(UC_HOOK_CODE, at_trim, begin=TRIM, end=TRIM)
    return setup


def everything_checks(a, S1, FM, r: dict, trims: list, roots: list, before: dict, sector, spans, out: dict) -> None:
    """EVERYTHING: the plan's spans exactly, stock untouched, the fresh root with GONE, the SLOT EMPTY frame and the
    list, then a second power-on on the +Drive it left"""
    check("everything: the TRIM calls cover exactly 0x4D8000 .. the device's end less DN2V, each at most 2,048 sectors",
          covered(trims) == [tuple(x) for x in spans] and all(n <= 2048 for _, n, _ in trims),
          f"{[(hex(x), hex(y)) for x, y in covered(trims)]}, {len(trims)} calls")
    gone_ = [s for s in FILLER if s >= DRV_BASE and s != 0x5FFC00 and sector(s) != bytes(512)]
    check("everything: every non-stock sector of the card reads erased, DN2V (0x5FFC00) as it was, the request and "
          "the result sectors erased (the result goes with them)",
          not gone_ and sector(0x5FFC00) == before[0x5FFC00] and all(sector(x) == bytes(512) for x in (REQ, CKA, CKB, RES)),
          f"{[hex(s) for s in gone_[:5]]}")
    fresh = struct.pack(">7I", 0x4D54524F, 1, 0, 0, 0, 0, 2)
    fresh += struct.pack(">I", zlib.crc32(fresh))
    check("everything: the root written fresh first (pick 0, MT1_ROOT_GONE: the pick 3 was erased)",
          len(roots) >= 1 and roots[0] == fresh, f"{[x.hex() for x in roots]}")
    frame = S1.render(["MULTITONE", S1.VER, "SLOT EMPTY", "PICK WHAT TO BOOT"], r["font"])
    shots = [g for _, g in r.get("show_glass", [])]
    fm = r.get("fm", {})
    end = struct.pack(">7I", 0x4D54524F, 1, 0, 0, 0, 3, 0)
    # (the bench's clock runs on each DTCN0 read: 21,000 TRIMs' idle tests pass the NO at 3 s before the list opens,
    # so the list may end by its 60 s time-out instead; either end clears GONE, as slotpick)
    check("everything: the SLOT EMPTY / PICK WHAT TO BOOT frame shown, then the list (its end, NO or the time-out: GONE "
          "cleared, pick 0, last why PLAY)", frame in shots and fm.get("end") in ("no", "timeout")
          and r["state"]["why"] == "play"
          and sector(DRV_BASE)[:32] == end + struct.pack(">I", zlib.crc32(end)),
          f"frame {'shown' if frame in shots else 'missing'} ({len(shots)} shows), fm {fm.get('end')}, "
          f"why {r['state']['why']}, root {sector(DRV_BASE)[:32].hex()}")
    # the second power-on: the +Drive as run 1 left it (stock's sectors, DN2V, the root; the rest reads erased)
    card2 = a.card.with_name(a.card.stem + "_run2" + a.card.suffix)
    keep = {s: sector(s) for s in set(before) | {DRV_BASE} if s < DRV_BASE or s == 0x5FFC00 or s == DRV_BASE}
    with open(card2, "wb") as f:
        f.truncate(DEV * 512)
        for s, d in sorted(keep.items()):
            f.seek(s * 512)
            f.write(d)
    log2, trims2, roots2 = [], [], []
    r2 = S1.run1(a.stage1, card2, a.limit1, 0, {"release": None, "held": {"PLAY": False}, "keys": []},
                 setup=setup_trim(log2, trims2, Shadow(), roots2))
    card2.unlink()
    out["run2"] = {"stop": r2["stop"], "why": r2["state"]["why"], "writes": [w for w in log2 if w[0] == "W"]}
    check("everything: a second power-on boots as plain stage 1 (no pick, GONE clear: no list), stock goes on, nothing "
          "written or erased", r2["stop"] == "stock goes on (the DSP upload)" and r2["state"]["why"] == "no_pick"
          and not trims2 and not [w for w in log2 if w[0] == "W"], f"{out['run2']}")


def covered(trims: list) -> list[tuple[int, int]]:
    out: list[list[int]] = []
    for a, n, _ in sorted(trims):
        if out and a <= out[-1][1] + 1:
            out[-1][1] = max(out[-1][1], a + n - 1)
        else:
            out.append([a, a + n - 1])
    return [tuple(x) for x in out]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("--case", choices=CASES, required=True)
    ap.add_argument("--card", type=pathlib.Path, required=True)
    ap.add_argument("--json", type=pathlib.Path, required=True)
    ap.add_argument("--limit1", type=int, default=3_000_000_000)
    a = ap.parse_args()
    import emu_multitone_s1 as S1
    case = a.case
    op, target, pid, spans, before = make_card(a.card, case)
    log: list = []
    trims: list = []
    sh = Shadow()
    roots: list = []
    # emu_multitone_fm.Bench in every case (PLAY not held): the panel link's DMA completed as the DN2's does (else
    # stock's sender waits for ring room forever once the bar updates filled it), the clock; gone: NO at 3 s
    import emu_multitone_fm as FM
    bench = {"release": None, "held": {"PLAY": False},
             "keys": FM.presses(["NO"], 3000) if case in ("gone", "slotpick", "everything") else []}
    r = S1.run1(a.stage1, a.card, a.limit1, 0x10 if case == "stop" else 0, bench,
                setup=setup_trim(log, trims, sh, roots))
    out = {"case": case, "stop": r["stop"], "state": r["state"], "trims": len(trims),
           "writes": [w for w in log if w[0] == "W"][:200]}

    def sector(s: int) -> bytes:
        ov = r["overlay"]
        if sh.erased(s):
            return bytes(512)
        base = before.get(s, bytes(512))
        return bytes(ov.get(s * 512 + i, base[i]) for i in range(512))

    check("stock goes on after stage 1 (its DSP upload reached: the power-on boots)",
          r["stop"] == "stock goes on (the DSP upload)", str(r["stop"]))
    res = sector(RES)
    ok_res = res[:4] == b"MTEZ" and struct.unpack(">I", res[64:68])[0] == zlib.crc32(res[:64])
    outcome = res[8] if ok_res else None
    out["result"] = res[:68].hex()
    written = sorted({s for op_, s, n in log if op_ == "W" for s in range(s, s + n)})
    plan_spans = spans if case in PLANS or case in ("resume", "slotpick") else []
    allowed = [(REQ, RES)] + list(plan_spans) + ([(DRV_BASE, DRV_BASE)] if case in ("gone", "slotpick") else [])
    for s_ in STOCK_MORE + (0, 1, 0x7FF, 0x800, 0x4D7FFF):        # stock's own sectors: byte for byte, every case
        if sector(s_) != before.get(s_, bytes(512)):
            check(f"stock's sector {s_:#x} as it was", False)
    outside = [s for s in written if not any(x <= s <= y for x, y in allowed)]
    cells = covered([(CELLS + k, 1, 0) for k in CELL_GONE]) if case == "data3" else list(ABOVE) if case == "samples" \
        else list(ABOVE_TOP) if case == "samplestop" else []
    outside += [s for s, n, _ in trims if not any(x <= s and s + n - 1 <= y for x, y in plan_spans + cells)]
    check("every write and TRIM inside the plan's spans or the four MTER sectors; nothing below 0x4D8000",
          not outside, f"{[hex(s) for s in outside[:5]]}")
    for s in (0, 1, 0x7FF, 0x800, 0x4D7FFF, 0x5FFC00) + ((DRV_BASE,) if case not in ("gone", "slotpick", "everything")
                                                         else ()):
        if sector(s) != before.get(s, bytes(512)):
            check(f"sector {s:#x} as it was", False)
    if case == "everything":
        everything_checks(a, S1, FM, r, trims, roots, before, sector, spans, out)
    elif case == "slotpick":
        roots = [w for w in log if w[0] == "W" and w[1] == DRV_BASE]
        body = struct.pack(">7I", 0x4D54524F, 1, 0, 0, 0, 3, 0)          # at the end: pick 0, last why PLAY, GONE clear
        fm = r.get("fm", {})
        ok_res2 = res[:4] == b"MTEZ" and res[8] == 1 and res[10] == 3
        check("slotpick: SLOT 5 DONE, the part erased; the root written with GONE (pick 0), then the list (SLOT EMPTY, "
              "PICK WHAT TO BOOT) ran on this power-on and its end cleared GONE",
              ok_res2 and covered(trims) == [SLOT5] and len(roots) == 2 and fm.get("end") in ("no", "timeout")
              and r["state"]["why"] == "play" and sector(DRV_BASE)[:32] == body + struct.pack(">I", zlib.crc32(body)),
              f"result {res[:12].hex()} trims {covered(trims)} root writes {len(roots)} fm {fm.get('end')} "
              f"why {r['state']['why']} root {sector(DRV_BASE)[:32].hex()}")
        out["fm"] = fm
    elif case == "gone":
        body = struct.pack(">7I", 0x4D54524F, 1, 0, 0, 0, 3, 0)          # pick 0, last why PLAY, GONE cleared
        fm = r.get("fm", {})
        check("gone: the list ran and ended on NO; the root written once: pick 0, last why PLAY, GONE cleared",
              sector(DRV_BASE)[:32] == body + struct.pack(">I", zlib.crc32(body)) and fm.get("end") == "no"
              and r["state"]["why"] == "play", f"{sector(DRV_BASE)[:32].hex()} fm {fm} why {r['state']['why']}")
        out["fm"] = fm
    elif case == "stop":
        check("STOP held: no TRIM, nothing written, the request still there",
              not trims and not written and sector(REQ) == before[REQ], f"{len(trims)} trims {written[:4]}")
    elif case in ("changed", "refused", "inuse"):
        want = 7 if case == "refused" else 2
        check(f"{case}: no TRIM; the result {('REFUSED', 'CHANGED')[want == 2]} (its CRC good), the request cleared",
              not trims and outcome == want and sector(REQ) == bytes(512), f"trims {len(trims)} outcome {outcome}")
    else:
        total = sum(y - x + 1 for x, y in spans)
        cov = covered(trims)
        want_cov = [(SLOT5[0] + 0x2000, SLOT5[1])] if case == "resume" else covered(
            [(x, y - x + 1, 0) for x, y in spans] + [(c, z - c + 1, 0) for c, z in cells])
        check(f"the TRIM calls cover exactly {[(hex(x), hex(y)) for x, y in want_cov]}, each at most 2,048 sectors",
              cov == [tuple(s) for s in want_cov] and all(n <= 2048 for _, n, _ in trims),
              f"{[(hex(x), hex(y)) for x, y in cov[:8]]}")
        done, planned = struct.unpack(">II", res[24:32]) if ok_res else (0, 0)
        checks, nchecks = struct.unpack(">HH", res[32:36]) if ok_res else (0, 0)
        check(f"the result: DONE, op {op}, target {target}, the plan id, serial 1, {total:,} of {total:,} sectors, every "
              "check done", ok_res and outcome == 1 and res[10] == op and struct.unpack(">III", res[12:24])
              == (target, pid, 1) and (done, planned) == (total, total) and checks == nchecks == 64 * len(spans),
              f"outcome {outcome} {done}/{planned} checks {checks}/{nchecks}")
        check("the request cleared", sector(REQ) == bytes(512))
        if case == "data3":
            ce, ck = struct.unpack(">II", res[44:52]) if ok_res else (None, None)
            check("the cells: {3} alone erased (spelled 0, an envelope, a run of two), {1,3} {1} {2,3} kept as they "
                  "were; the result says 3 erased, 3 kept", (ce, ck) == (3, 3)
                  and all(sector(CELLS + k) == (bytes(512) if k in CELL_GONE else before[CELLS + k])
                          for k in range(len(CELL_SET))), f"erased {ce} kept {ck}")
        if case == "samplestop":
            gone_top = [s for s in FILLER if END - 0x1FFF <= s <= END - 0x1800 and sector(s) != bytes(512)]
            check("samplestop: the extent's sectors outside the registered ranges erased (END-0x1FFF..END-0x1800); "
                  "RSET, DRSS and OVSS (END-0x7FF, END-0xFFF, END-0x17FF) and the rest of END-0x17FF..END as they were",
                  not gone_top and all(sector(s) == before[s] for s in FILLER if s >= END - 0x17FF),
                  f"{[hex(s) for s in gone_top]}; " + ", ".join(f"{k} {'kept' if sector(v) == before[v] else 'CHANGED'}"
                                                               for k, v in TOP.items()))
        if case in ("data4", "data5", "data6"):
            check(f"{case}: the other members' settings kept (" + ", ".join(TOP) + " outside the plan as they were)",
                  all(sector(v) == before[v] for v in TOP.values() if not any(x <= v <= y for x, y in spans)))
        kept = [s for s in FILLER if not any(x <= s <= y for x, y in spans + cells) and s not in (0, DRV_BASE)
                and sector(s) != before.get(s, bytes(512))]
        check("every filler sector outside the plan as it was (the pool, the library, DN2V, the neighbours)",
              not kept, f"{[hex(s) for s in kept[:5]]}")
    out["failures"] = failures
    a.json.write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if not failures else f"FAIL ({len(failures)})", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
