"""2.0 load on use on the DN2: what wr_ld holds and what it costs (dnfw.waverider.lou, ldserve; csrc/sampler/lou.c).
Read only: DSP peeks through the debug monitor (dn2tools, as tools/dn2storeprobe.py reads) and DIAG (24), as
tools/dn2diag.py asks it, over the Mac's link (tools/dn2lamps.py open_link).

    python tools/dn2lou.py state            ST, page 1's words, every slot not FREE, the loader's cycles, the guard
    python tools/dn2lou.py watch [SECONDS]  the same every second (only what moved), SECONDS long (default 60)

The loader's cycles (EMUCLK, ldserve._measure): LLAST and LMAX are wr_ld's own cycles in its last and its worst block
with work (a request's op: a copy's start, a verify chunk, relocations, the patches and the cache steps); SP_IDLE,
SP_BUSY and SP_COLD are the most the block's own code took (the frame guard's mark to its end, OURS_END - MARK0) in a
block with no load-on-use work, in a block with work, and in the block after the cache steps (the cold block: every
cache line refilled); NCOLD counts cold blocks. They hold their worst since power-on: power the DN2 on, play the heavy
kit, then load genies in and out. Needs REMOTE CONTROL ON (USB MIDI), the Mac's DN2 tools' Python
(scratch/remoteui/venv/bin/python), exactly one Digitone II connected.

The frame guard's own words (dnfw.perc.guard) are printed beside them: its LIMIT (the cycles after MARK0 by which our
voices must be done: the frame less the stock's tail after our voices, measured by the DSP), PERIOD (the frame's length),
TAIL (the stock's tail, its peak) and SKIPS (voices left out since power-on). SP_* are compared with LIMIT, in the same
units (EMUCLK cycles after MARK0); docs/design/dsp-load/load-on-use.md 3.1.

No MD ROM needed (finding C of the round of 2026-12-14): the readout imports only words and addresses. The pool's room
(lou.blocks(): PERC's code size, which dnfw.waverider.dsp reads from the build's objects) is printed only where the MD ROM
is present; elsewhere the line says so.
"""
from __future__ import annotations

import argparse
import importlib
import pathlib
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))

LD = importlib.import_module("dnfw.waverider.loader")
G = importlib.import_module("dnfw.perc.guard")
LOU = importlib.import_module("dnfw.waverider.lou")
SP = importlib.import_module("dnfw.waverider.storeprobe")
CYCLES = ("LLAST", "LMAX", "SP_IDLE", "SP_BUSY", "SP_COLD", "NCOLD")
ST_TEXT = {0: "waiting for the library", 1: "summing the library", 2: "indexing the units", 5: "SERVING",
           6: "LIBRARY REFUSED", 7: "L1 PART BAD", 8: "LDR2 BAD", 9: "copying stock's tables to DDR"}


def read_state(dsp) -> dict:
    """every word the readout needs, by DSP peeks"""
    out = {}
    zw = dsp.words(LD.ZW, 6)
    out.update(zip(("ST", "BLOCKS", "LIVE", "REFUSED", "INV", "BOOT"), zw))
    out.update(zip(LD.LOU_WORDS, dsp.words(LD.LOU_W, len(LD.LOU_WORDS))))
    out.update(zip(("G_LIMIT", "G_PREV", "G_SKIPS", "G_START", "G_PERIOD"), dsp.words(G.GUARD, 5)))
    out["G_TAIL"] = dsp.words(G.TAIL, 1)[0]
    out["slots"] = []
    for s in range(LOU.SLOTS):
        if not (out["LIVE"] >> s & 1 or out["LOADING"] >> s & 1):
            continue
        w = dsp.words(LOU.slot_ddr(s), 6)
        out["slots"].append((s, *w))
    return out


def say_state(d: dict) -> None:
    print(f"wr_ld: ST {d['ST']} ({ST_TEXT.get(d['ST'], '?')}), BOOT {d['BOOT']:#x}, {d['BLOCKS']:,} blocks, "
          f"cache steps {d['INV']} time(s)")
    print(f"  last request: DONE {d['DONE']} (taken {d['TAKEN']}), LIVE {d['LIVE']:#010x}, LOADING {d['LOADING']:#x}, "
          f"REFUSED {d['REFUSED']:#x}, INUSE {d['INUSE']:#x}")
    if d["WHY"]:
        code, op = d["WHY"] >> 8, d["WHY"] & 0xFF
        print(f"  WHY: op {op}: {LOU.WHY_TEXT.get(code, code)}")
    home = d["LIVE"] >> LOU.TAB_SLOT & 1                        # (stock's WAVETONE / SWARMER tables: lou.TAB)
    print(f"  stock's WAVETONE / SWARMER tables: {'in L2' if home else 'their room in L2 is lent to the lamps (or their copy failed)'}")
    for s, state, unit, place, span, rec, key in d["slots"]:
        print(f"  slot {s:2d}: {LOU.STATE_TEXT.get(state, state)}, unit {unit} (key {key:#x}), L2 {place:#010x}.."
              f"{place + span:#010x} ({span:,} B), its record at {rec:#010x}")
    used, n = sum(x[4] for x in d["slots"] if x[0] != LOU.TAB_SLOT), sum(x[0] != LOU.TAB_SLOT for x in d["slots"])
    room = pool_room(not home)
    of = f" of {room:,} B" if room is not None else " (its room not computed here: no MD ROM)"
    print(f"  the pool: {used:,} B in use{of}, {n} slot(s)")
    if n >= LOU.LAMP_SLOTS:                     # (2026-12-29) the ColdFire's plan refuses the next genie: no LOAD is sent
        print(f"  every lamp slot held ({LOU.LAMP_SLOTS}): a genie wanted now is refused before any request (the LAMPS "
              "page: NO SLOT); REFUSED counts the DSP's refusals only")
    cyc = ", ".join(f"{n} {d[n]:,}" + (f" ({SP.us(d[n]):.1f} us)" if n != "NCOLD" else "") for n in CYCLES)
    print(f"  cycles: {cyc}")
    print(f"  frame guard: LIMIT {d['G_LIMIT']:,} (after MARK0), PERIOD {d['G_PERIOD']:,}, TAIL {d['G_TAIL']:,}, "
          f"SKIPS {d['G_SKIPS']:,}")


def pool_room(lent: bool = False) -> int | None:
    """the pool's bytes (lou.blocks(); LENT: the tables' room too), or None without the MD ROM: dnfw.waverider.dsp, which blocks() reads PERC's size
    from, imports the Monomachine's and the Machinedrum's tables, which need it"""
    rom = importlib.import_module("dnfw.md.rom")
    if not rom.available():
        return None
    return sum(hi - lo for lo, hi in (LOU.pool_blocks() if lent else LOU.blocks()))


def say_guard(link) -> None:
    diag = importlib.import_module("dn2diag")
    g = diag.diag(link)
    left = [t + 1 for t in range(16) if g["skipped"] >> t & 1]
    print(f"  guard: DSP load {g['load']} % (peak {g['load_peak'] / 10:.1f} %), voices wiped {g['wipes']}, "
          f"voices left out for time: {left or 'none'}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("cmd", choices=("state", "watch"))
    p.add_argument("seconds", nargs="?", type=float, default=60.0)
    a = p.parse_args(argv)
    probe = importlib.import_module("dn2storeprobe")
    lamps = importlib.import_module("dn2lamps")
    dsp = probe.Dsp()
    link, close = lamps.open_link("Digitone II")
    try:
        if a.cmd == "state":
            say_state(read_state(dsp))
            say_guard(link)
            return 0
        last: dict = {}
        t0 = time.monotonic()
        while time.monotonic() - t0 < a.seconds:
            d = read_state(dsp)
            keys = ("ST", "DONE", "LIVE", "REFUSED", "WHY", *CYCLES)
            if any(d[k] != last.get(k) for k in keys):
                print(f"[{time.monotonic() - t0:6.1f} s]")
                say_state(d)
                say_guard(link)
                last = d
            time.sleep(1.0)
        return 0
    finally:
        close()


if __name__ == "__main__":
    raise SystemExit(main())
