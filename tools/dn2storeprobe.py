"""The 2.0 store probe on the DN2 (a test build with dnfw.waverider.storeprobe ENABLED; docs/design/dsp-load/store-probe.md).

    python tools/dn2storeprobe.py dsp [--ops 1,2,3,4,5] [--repeat 3]     (a) DDR -> L2 by the core and by MDMA1
    python tools/dn2storeprobe.py link [--entry K] [--repeat 3]          (b) ColdFire RAM -> the DSP's pool over the link;
                                                                         (c) +Drive library entry K -> ColdFire -> the pool
    python tools/dn2storeprobe.py all --entry K [--repeat 3]             both, (a) first
    python tools/dn2storeprobe.py state                                  the link probe's last result and the guard's counts

Each run prints its times and the guard's counts (csrc/meter/skips.c: new notes' voices left out, voices cut, blocks an
insert was left out, wipes) before and after: a count that moves during a run while a pattern plays = the run disturbed
the other tracks' audio. The DSP's ops (a) run inside the loader once it is done (ST 5): one op at a time, started by a DSP
peek of its GO word, read back with DSP peeks. The link runs (b, c) are SysEx 86 STORE PROBE: BYTES (64 KB and 3 KB) into
a free stretch of the DSP's pool, through the same checked path a sample load takes.

Read only for the +Drive and the project: (b, c) write a stretch of the DSP's pool no slot uses (as +DRIVE's preview does);
(a) writes 8 KB of L2 no one uses (stock FX's allotment, off in this build). Needs REMOTE CONTROL ON (USB MIDI) and the
Mac's DN2 tools' Python (scratch/remoteui/venv/bin/python): mido + python-rtmidi, exactly one Digitone II connected.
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
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "tools/dn2tools/src"))

SP = importlib.import_module("dnfw.waverider.storeprobe")

CMD = 86
LINK_STATE = ("idle", "asked", "running", "done", "FAILED", "NO ROOM in the pool")
LINK_KEYS = ("state", "src", "entry", "bytes", "off", "p0", "p1", "c0", "c1", "read", "reads", "retries",
             "b_notes", "b_cuts", "b_blocks", "b_wipes", "a_notes", "a_cuts", "a_blocks", "a_wipes",
             "n_notes", "n_cuts", "n_blocks", "n_wipes", "periods")
DTCN_HZ = 132_000_000                       # the ColdFire's DTIM0 (docs/design/sampling/fs-patch.md: 132 MHz, measured)
PERIOD_US = 1e6 / 1500                      # a link period: one DSP block


def link_state(link) -> dict[str, int]:
    p = link.call(CMD, bytes([0]))
    return dict(zip(LINK_KEYS, struct.unpack(f">{len(p) // 4}I", p[:len(p) // 4 * 4])))


def counts(d: dict[str, int], prefix: str) -> tuple[int, int, int, int]:
    return tuple(d[f"{prefix}_{n}"] for n in ("notes", "cuts", "blocks", "wipes"))


def say_counts(before: tuple, after: tuple) -> str:
    moved = [f"{n} +{(a - b) & 0xFFFFFFFF}" for n, b, a in zip(("notes left out", "voices cut", "insert blocks out",
                                                                 "wipes"), before, after) if a != b]
    return "guard: nothing moved" if not moved else "GUARD MOVED: " + ", ".join(moved)


def link_run(link, src: int, nbytes: int, entry: int) -> dict[str, int] | None:
    """one link run (SRC 1 RAM, 2 +Drive entry ENTRY) -> the final state, or None if it never ended (30 s)"""
    link.call(CMD, bytes([src]) + struct.pack("<I", nbytes) + struct.pack("<H", max(entry, 0)))
    t0 = time.monotonic()
    while time.monotonic() - t0 < 30:
        d = link_state(link)
        if d["state"] >= 3:
            return d
        time.sleep(0.05)
    return None


def say_link(d: dict[str, int], what: str) -> None:
    if d["state"] != 3:
        print(f"  {what}: {LINK_STATE[d['state']] if d['state'] < len(LINK_STATE) else d['state']}")
        return
    periods = (d["p1"] - d["p0"]) & 0xFFFFFFFF
    ticks = (d["c1"] - d["c0"]) & 0xFFFFFFFF
    read = f", the +Drive reads {d['read'] / DTCN_HZ * 1e3:.2f} ms in {d['reads']}" if d["src"] == 2 else ""
    print(f"  {what}: {d['bytes']:,} B in {ticks / DTCN_HZ * 1e3:.2f} ms ({periods} blocks = {periods * PERIOD_US / 1e3:.1f} ms)"
          f"{read}, {d['retries']} retries, pool offset {d['off']:#x}; {say_counts(counts(d, 'b'), counts(d, 'a'))}")


class Dsp:
    """the DSP's ops through the debug monitor's peek (dn2tools)"""

    def __init__(self) -> None:
        channel = importlib.import_module("dn2tools.channel")
        unit = importlib.import_module("dn2tools.unit")
        self.errors = (unit.StatusError, TimeoutError)
        self.ch = channel.TestChannel(unit.MidoUnit())

    def words(self, address: int, n: int) -> list[int]:
        out: list[int] = []
        while len(out) < n:
            k = min(7, n - len(out))
            for attempt in range(3):
                try:
                    out += self.ch.dsp_peek(address + 4 * len(out), k, timeout_s=2.0)
                    break
                except self.errors:
                    if attempt == 2:
                        raise
        return out

    def results(self) -> dict[str, int]:
        return SP.decode(self.words(SP.RES, len(SP.WORDS)))

    def run(self, op: int, seconds: float = 5.0) -> dict[str, int] | None:
        runs = self.results()["RUNS"]
        self.words(SP.GO + 4 * (op - 1), 1)            # the request: a peek of op's GO word
        t0 = time.monotonic()
        while time.monotonic() - t0 < seconds:
            r = self.results()
            if r["RUNS"] != runs and r["STATE"] == 0:
                return r
            time.sleep(0.05)
        return None


def say_dsp(r: dict[str, int], op: int) -> None:
    name, nbytes, how = SP.OPS[op - 1]
    st = SP.STATUS_TEXT.get(r["STATUS"], r["STATUS"])
    wall = (r["T1"] - r["T0"]) & 0xFFFFFFFF
    line = (f"  op {op} {name}: {st}; {r['BLKS']} block(s), wall {SP.us(wall):.1f} us; ")
    if how == "core":
        line += f"copy {r['CYC']:,} cycles ({r['CYC'] / max(1, r['WORDS']):.2f} a word), the most in a block {r['MAX']:,}; "
    elif how == "mdma":
        line += (f"setup + wait {r['CYC']:,} cycles ({r['CYC'] / max(1, r['WORDS']):.2f} a word), setup alone {r['SET']:,}, "
                 f"the most in a block {r['MAX']:,}; ")
    else:
        line += f"setup {r['SET']:,} cycles, then nothing but a look a block; "
    line += f"cache steps {r['WB']:,}; sums {r['SUMS']:#010x}/{r['SUMD']:#010x}"
    if how != "core":
        line += f"; MDMA1 CFG {r['CFG_S']:#x}/{r['CFG_D']:#x} STAT {r['STAT_S']:#x}/{r['STAT_D']:#x}"
    print(line)


def dsp_ops(dsp: Dsp, link, ops: list[int], repeat: int) -> int:
    bad = 0
    print("(a) DDR -> L2 on the DSP (64 KB = an MD-sized unit, 3 KB = a small genie; 1 GHz cycles):")
    for op in ops:
        for _ in range(repeat):
            before = counts(link_state(link), "n")
            r = dsp.run(op)
            after = counts(link_state(link), "n")
            if r is None:
                print(f"  op {op} {SP.OPS[op - 1][0]}: NO RESULT in 5 s (the loader not done? ST 5 needed: scripts/loader_read.py)")
                bad += 1
                break
            say_dsp(r, op)
            print(f"      {say_counts(before, after)}")
            bad += r["STATUS"] != SP.ST_OK
            if r["STATUS"] in (SP.ST_BUSY, SP.ST_ERR, SP.ST_TIMEOUT):
                break                                   # the channel: no more of this op
    return bad


def link_ops(link, entry: int, repeat: int) -> int:
    bad = 0
    print("(b) ColdFire RAM -> the DSP's pool (DDR) over the link; (c) +Drive -> ColdFire -> the pool:")
    for src, what in ((1, "(b) RAM"), (2, f"(c) +Drive entry {entry}")):
        if src == 2 and entry < 0:
            print("  (c): no --entry given (a +Drive library sample of 64 KB or more: tools/dn2samples.py lib-list)")
            continue
        for nbytes in (SP.BIG, SP.SMALL):
            for _ in range(repeat):
                d = link_run(link, src, nbytes, entry)
                if d is None:
                    print(f"  {what} {nbytes:,} B: no end in 30 s")
                    bad += 1
                    break
                say_link(d, f"{what} {nbytes // 1024} KB")
                bad += d["state"] != 3
    return bad


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("dsp", "link", "all", "state"))
    ap.add_argument("--ops", default=",".join(str(k + 1) for k in range(len(SP.OPS))))
    ap.add_argument("--entry", type=int, default=-1, help="(c) a +Drive library entry (a sample of 64 KB or more)")
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--port", default="Digitone II")
    a = ap.parse_args(argv)
    import dn2lamps
    link, close = dn2lamps.open_link(a.port)
    try:
        if a.what == "state":
            d = link_state(link)
            say_link(d, "the last link run")
            print("  the guard now: " + ", ".join(f"{n} {v}" for n, v in zip(("notes", "cuts", "insert blocks", "wipes"),
                                                                               counts(d, "n"))))
            return 0
        bad = 0
        if a.what in ("dsp", "all"):
            bad += dsp_ops(Dsp(), link, [int(x) for x in a.ops.split(",")], a.repeat)
        if a.what in ("link", "all"):
            bad += link_ops(link, a.entry, a.repeat)
        return 1 if bad else 0
    finally:
        close()


if __name__ == "__main__":
    raise SystemExit(main())
