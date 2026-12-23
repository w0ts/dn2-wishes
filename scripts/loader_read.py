"""Read the 2.0 loader's page from the DN2 (dnfw.waverider.loader, stage 2 M1's test build; docs/design/dsp-load/plugins.md).

    python scripts/loader_read.py                   # two fresh pages 3 s apart: the loader's words and the verdict
    python scripts/loader_read.py --seconds 10      # the gap between the two reads
    python scripts/loader_read.py --expect builtin  # no lamp installed (M2): nothing LIVE, the built-in TRX-SD plays
    python scripts/loader_read.py --lib             # the library as the DSP holds it and as wr_ld took it (below)
    python scripts/loader_read.py --genies         # (2.0 stage 3) the insert genies' run counts, twice SECONDS apart (below)

--genies (read only, the DSP peek as --lib): each insert genie's run count (loader.INS_UNITS, CNT_G<i>: + 1 each time its
unit's "run" step runs, from DDR), read twice SECONDS apart, with wr_ld's ST, LIVE, INV. Play a track with the genie
picked (RECT in INSERT 1 or an FX 1/3 swap): its count moving = the unit runs on the DSP, whatever USB carries. Zeroed
when wr_ld starts on this boot's library.

--lib (read only, the debug monitor's DSP peek, dsp_peek, and its ColdFire PEEK): READY's page (the tables' magic and
sum, LIB_READY: this boot's library is in), the library header in the DSP's DDR (magic, version, units, body words,
sum), the header words wr_ld took (SEEN_*), BOOT and ST, and the ColdFire's own library header (after the tables in its
RAM, little-endian): the DDR's and the ColdFire's agree once the library has landed, and SEEN_* are those words when
wr_ld read it this boot.
A peek that gets no answer ends with one line saying which read, where and why, exit 2, never a traceback. It needs a
build whose monitor holds the DSP's answer until READ (2026-12-12, csrc/devtest/monitor.h MBX_HOLD): on stage 2 M6
b30cb5d8 and older, wr_ld's page replaced every answer within ~3 ms (status 5 on the DN2, twice).

A page is used only once it is fresh: the monitor's RAM keeps the last page across a restart (the main session's
M2 round, 2026-12-12: BLOCKS 122,596 read right after a fresh boot), so the first read is only a mark; the reads
used are the next page whose BLOCKS differs from it, and one SECONDS later, whose BLOCKS must have moved on again.

Read only (REMOTE CONTROL ON on the DN2). wr_ld sends a page every 4th block in the debug monitor's answer packet, as probes 2..4
did (MBX_MAGIC; the seq OUT_TAG | page 0 | ST); the ColdFire keeps the last one in the monitor's RAM (struct mon rep_seq, rep[7]),
read here with the monitor's PEEK. ST is the seq's low byte; the seven words: BLOCKS (wr_ld's calls), LIVE, REFUSED, INV,
BOOT (BOOT_OK = 0x544F4F42, "BOOT" in little-endian ASCII: the boot part ran), CNT_U (the unit's render runs, from DDR), CNT_B (the built-in TRX-SD render's runs). While a track plays TRX-SD: CNT_U moving and CNT_B frozen = the DDR copy plays.
"""
from __future__ import annotations

import argparse
import importlib
import pathlib
import struct
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))

LD = importlib.import_module("dnfw.waverider.loader")      # (after the path above: the package is in src/)

MON = 0x47700000 + 0xC1000                     # struct mon (csrc/devtest/monitor.h), as scripts/ldprobe_read.py reads it
OFF_REP_SEQ = 4 * (1 + 12 + 1 + 32 * 4 + 3) + 12
ST_TEXT = {LD.ST_WAIT: "waiting for the tables (READY) and the library", LD.ST_SUM: "summing the library",
           LD.ST_UNIT: "checking a unit", LD.ST_COPY: "copying a unit", LD.ST_VERIFY: "verifying a unit",
           LD.ST_DONE: "done", LD.ST_BADLIB: "LIBRARY REFUSED (its sum failed 3 times, or its header)",
           LD.ST_L1: "STOPPED: the L1 part changed (the cache steps never ran)"}


def page(ch, seconds: float = 4.0) -> dict | None:
    """the loader's last page in the monitor's RAM: name -> word, or None if none came in SECONDS"""
    t0 = time.monotonic()
    while time.monotonic() - t0 < seconds:
        w = list(struct.unpack(">8I", ch.peek_any(MON + OFF_REP_SEQ, 32)))
        if w[0] & 0xF000 == LD.OUT_TAG:
            return {"seq": w[0], "ST": w[0] & 0xFF, **dict(zip(LD.PAGE, w[1:8]))}
        time.sleep(0.2)
    return None


def fresh(ch, mark: dict | None, seconds: float = 6.0) -> dict | None:
    """the next page whose BLOCKS differs from MARK's (a page the DSP sent since), or None in SECONDS"""
    t0 = time.monotonic()
    while time.monotonic() - t0 < seconds:
        p = page(ch, 1.0)
        if p is not None and (mark is None or p["BLOCKS"] != mark["BLOCKS"]):
            return p
        time.sleep(0.2)
    return None


class PeekRefused(Exception):
    """the debug monitor's DSP peek gave no answer (the message says which read, where, and why)"""


def why(e: Exception) -> str:
    """a refused or unanswered peek in plain words"""
    st = getattr(e, "status", None)
    if st == 5:
        return ("status 5, no answer in time (the protocol's text for 5 is 'busy (queue full)'). On builds before 2026-12-12's "
                "monitor fix (stage 2 M6 b30cb5d8 and older) this is every peek while wr_ld runs: its page rides the same "
                "packet every 4th DSP block and replaces the answer before READ; the fixed monitor holds the answer until READ. "
                "On a fixed build: the DSP did not reach its service point (DUMP LINK's counters say whether it runs)")
    if st == 2:
        return "status 2: this build has no DSP peek"
    if isinstance(e, TimeoutError):
        return f"no reply from the DN2 ({e}): REMOTE CONTROL ON, the USB link"
    return str(e)


def dsp_words(ch, address: int, n: int, what: str) -> list[int]:
    """N words of the DSP's DM at ADDRESS through the debug monitor's mailbox (7 at most a request), WHAT for the message;
    PeekRefused when a request gets no answer 3 times (read only: nothing is written, whatever happens)"""
    errors = (importlib.import_module("dn2tools.unit").StatusError, TimeoutError)
    out: list[int] = []
    while len(out) < n:
        k, at, last = min(7, n - len(out)), address + 4 * len(out), None
        for _ in range(3):
            try:
                out += ch.dsp_peek(at, k, timeout_s=2.0)
                break
            except errors as e:
                last = e
        else:
            raise PeekRefused(f"{what}: the DSP peek of {k} word(s) at {at:#010x} gave no answer 3 times: {why(last)}")
    return out


def lib_report(ch) -> int:
    """--lib: 0 the DDR's library is the ColdFire's and wr_ld took it, 1 not, 2 the readout could not be made (said why)"""
    try:
        return lib_compare(ch)
    except PeekRefused as e:
        print(f"--lib stopped, nothing was written: {e}")
        return 2
    except (importlib.import_module("dn2tools.unit").StatusError, TimeoutError) as e:
        print(f"--lib stopped, nothing was written: the ColdFire PEEK of the tables' header: {why(e)}")
        return 2


def lib_compare(ch) -> int:
    from dnfw.sampler import machines as SM
    rd, magic = LD.ready_ddr()
    ready = dsp_words(ch, rd, 3, "READY's page")
    head = ch.peek_any(SM.TABLE_LOAD, 8)
    tmagic, tlen = struct.unpack("<2I", head)
    # the library's DDR address: (2026-12-20) its own store, sampler.machines LIB_AREA, as the ColdFire sends it (K_LIB) and
    # wr_ld reads it (LD.lib_ddr, no MD ROM needed)
    at = SM.POOL_DDR + SM.LIB_AREA
    lib = dsp_words(ch, at, LD.LIB_HDR, "the library header in DDR")
    seen = dsp_words(ch, LD.S["SEEN_UNITS"], 3, "what wr_ld took (SEEN_*)")
    zw = dsp_words(ch, LD.S["ST"], 6, "wr_ld's state words")
    from dnfw.waverider.pages import LAMP_LIB_RAM   # (the ColdFire's header: the profiler's ring's start, until a PROFILE run writes there)
    cf = list(struct.unpack(f"<{LD.LIB_HDR}I", ch.peek_any(LAMP_LIB_RAM, 4 * LD.LIB_HDR)))
    print(f"  READY page: magic {ready[0]:#010x} ({'ok' if ready[0] == magic else 'NOT READY'}), tables' sum {ready[1]:#010x}, "
          f"LIB_READY {ready[2]:#010x} ({'this boot' if ready[2] == LD.LIB_READY else 'NOT YET (or an M2 build)'})")
    names = ("magic", "version", "units", "body words", "sum")
    wr_at = LD.lib_ddr()
    print(f"  the library's DDR address {at:#x} (its store); wr_ld reads {wr_at:#x}"
          + (" (the same)" if wr_at == at else " (ANOTHER PLACE)"))
    print("  library in DDR:     " + ", ".join(f"{n} {v:#x}" for n, v in zip(names, lib)))
    print("  the ColdFire's:     " + ", ".join(f"{n} {v:#x}" for n, v in zip(names, cf))
          + f"   (tables {tmagic:#010x}, {tlen:,} B)")
    print(f"  wr_ld took:         units {seen[0]:#x}, body words {seen[1]:#x}, sum {seen[2]:#x}")
    # (item 4) each unit's place as the ColdFire placed it (first-fit, lamps.c): (2026-12-20) the ColdFire keeps no copy of
    # the body, so the records' headers are read in DDR, record after record (each on PAD_ALIGN: zero words before it)
    rec_at, end = at + 4 * LD.LIB_HDR, at + 4 * (LD.LIB_HDR + lib[3])
    for k in range(min(lib[2], LD.MAX_UNITS)):
        rec_at += 4 * LD.pad_words(rec_at)
        h = dsp_words(ch, rec_at, LD.UNIT_HDR, f"unit {k}'s record header in DDR") if rec_at < end else [0]
        if h[0] != LD.UNIT_MAGIC:
            print(f"  unit {k}: no record header at {rec_at:#x} (magic {h[0]:#010x})")
            break
        print(f"  unit {k}: genie {h[1]:#x}, placed at {h[2]:#010x}, {h[3]} code words, {h[4]} patches, sum {h[5]:#010x}")
        rec_at += 4 * (LD.UNIT_HDR + h[3] + 3 * h[4] + h[6] + (h[7] >> 8))   # (relocations, area words: reloc.word7)
    print(f"  ST {zw[0]} ({ST_TEXT.get(zw[0], '??')}), BLOCKS {zw[1]}, LIVE {zw[2]:#x}, REFUSED {zw[3]:#x}, INV {zw[4]}, "
          f"BOOT {zw[5]:#x}")
    if LD.INS_UNITS:
        cg = dsp_words(ch, LD.S["CNT_G0"], len(LD.COUNTED), "the insert genies' run counts")
        print("  insert genies' runs: " + ", ".join(f"{nm} {c}" for nm, c in zip(LD.COUNTED, cg)))
    same = lib == cf
    print(f"=> the DDR's library {'IS' if same else 'is NOT'} the ColdFire's"
          + ("" if seen == lib[2:5] else "; wr_ld took other words than the DDR holds now (an older library)"))
    return 0 if same and seen == lib[2:5] else 1


def genie_report(ch, seconds: float) -> int:
    """--genies: 0 every LIVE insert genie's count moved, 2 nothing moved (play it and read again), 1 no LIVE, or the
    readout could not be made (said why)"""
    n = len(LD.COUNTED)
    try:
        one = dsp_words(ch, LD.S["CNT_G0"], n, "the insert genies' run counts")
        time.sleep(seconds)
        two = dsp_words(ch, LD.S["CNT_G0"], n, "the insert genies' run counts")
        zw = dsp_words(ch, LD.S["ST"], 6, "wr_ld's state words")
    except PeekRefused as e:
        print(f"--genies stopped, nothing was written: {e}")
        return 1
    print(f"  ST {zw[0]} ({ST_TEXT.get(zw[0], '??')}), LIVE {zw[2]:#x}, REFUSED {zw[3]:#x}, INV {zw[4]}, BOOT {zw[5]:#x}")
    moved = []
    for name, a, b in zip(LD.INS_UNITS, one, two):
        d = (b - a) & 0xFFFFFFFF
        moved.append(d > 0)
        print(f"  {name}: runs {a} -> {b} in {seconds:g} s (+{d})")
    if zw[0] != LD.ST_DONE or not zw[2]:
        print("=> FAIL: wr_ld is not done with a LIVE unit (no lamp, or it was refused): no genie can run")
        return 1
    if all(moved):
        print("=> PASS: every insert genie's unit runs on the DSP (its count moving)")
        return 0
    print("=> no run in the gap for " + ", ".join(nm for nm, m in zip(LD.INS_UNITS, moved) if not m)
          + ": pick it on a playing track (INSERT 1 or an FX 1/3 swap) and read again")
    return 2


def show(p: dict) -> None:
    print(f"  ST {p['ST']} ({ST_TEXT.get(p['ST'], '??')}), LIVE {p['LIVE']:#x}, REFUSED {p['REFUSED']:#x}, INV {p['INV']}, "
          f"BOOT {p['BOOT']:#x}{' (BOOT_OK)' if p['BOOT'] == LD.BOOT_OK else ' (BOOT_BAD)' if p['BOOT'] == LD.BOOT_BAD else ''}, BLOCKS {p['BLOCKS']}, CNT_U {p['CNT_U']} (unit, DDR), CNT_B {p['CNT_B']} (built-in)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seconds", type=float, default=3.0)
    ap.add_argument("--expect", choices=("unit", "builtin"), default="unit",
                    help="unit: TRX-SD's lamp installed, the DDR copy plays (M1, M2); builtin: no lamp, nothing LIVE")
    ap.add_argument("--lib", action="store_true", help="the library in DDR, the ColdFire's, and what wr_ld took")
    ap.add_argument("--genies", action="store_true", help="the insert genies' run counts (CNT_G*), SECONDS apart")
    a = ap.parse_args(argv)
    channel = importlib.import_module("dn2tools.channel")
    unit = importlib.import_module("dn2tools.unit")
    ch = channel.TestChannel(unit.MidoUnit())
    if a.lib:
        return lib_report(ch)
    if a.genies:
        return genie_report(ch, a.seconds)
    mark = page(ch)                             # (maybe a page of an earlier boot: a mark only)
    one = fresh(ch, mark)
    if one is None:
        print("no fresh loader page (6 s): the DSP sends none (not this build, or the DSP stopped)"
              + ("; the monitor's RAM still holds an old one" if mark else ""))
        return 1
    print("first read:")
    show(one)
    time.sleep(a.seconds)
    two = fresh(ch, one)
    if two is None or two["BLOCKS"] <= one["BLOCKS"]:
        print("no newer page on the second read (BLOCKS did not move on): the DSP stopped sending, or it restarted")
        return 1
    print(f"second read, {a.seconds:g} s later:")
    show(two)
    du, db = (two["CNT_U"] - one["CNT_U"]) & 0xFFFFFFFF, (two["CNT_B"] - one["CNT_B"]) & 0xFFFFFFFF
    done = two["BOOT"] == LD.BOOT_OK and two["ST"] == LD.ST_DONE and not two["REFUSED"]
    if a.expect == "builtin":
        if done and not two["LIVE"] and two["INV"] == 0 and du == 0 and db > 0:
            print(f"=> PASS: no lamp, nothing LIVE, the built-in TRX-SD plays (CNT_B +{db}, CNT_U frozen)")
            return 0
        if done and not two["LIVE"] and du == 0 and db == 0:
            print("=> nothing LIVE, but no TRX-SD render ran in the gap: play TRX-SD on the track and read again")
            return 2
        print(f"=> FAIL: LIVE {two['LIVE']:#x}, INV {two['INV']}, CNT_U +{du}, CNT_B +{db}, ST {two['ST']}")
        return 1
    live = done and two["LIVE"] & 1 and two["INV"] == 1
    if live and du > 0 and db == 0:
        print(f"=> PASS: TRX-SD's unit is LIVE and playing from DDR (CNT_U +{du}, CNT_B frozen)")
        return 0
    if live and du == 0 and db == 0:
        print("=> LIVE, but no TRX-SD render ran in the gap: play TRX-SD on the track (steps) and read again")
        return 2
    print(f"=> FAIL: CNT_U +{du}, CNT_B +{db}, ST {two['ST']}: the unit is not the copy that plays")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
