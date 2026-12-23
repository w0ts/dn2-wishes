"""Read the 2.0 load probe's results from the DN2 (dnfw.waverider.ldprobe; docs/design/dsp-load/on-demand.md section 8).

    python scripts/ldprobe_read.py              # the pages the DSP sends unasked, whether the DSP link is alive, the peek
    python scripts/ldprobe_read.py --go         # probe 3: ask main's steps one call at a time (L1, L2, L2 sled), reading
                                                # the pages and the link after each; stops at the first frozen link
    python scripts/ldprobe_read.py --ddr        # probe 3: one call with GO_DDR (step 4, code from DDR), then read
    python scripts/ldprobe_read.py --control    # on a build without the probe: the same reads, nothing of the probe's

Read only (REMOTE CONTROL ON on the DN2). Probe 2 does not need the DSP peek to work: the DSP's gate sends a page of 7 words
every 4th block in the peek's answer packet (MBX_MAGIC); the ColdFire keeps the last page in the debug monitor's RAM
(struct mon: rep_seq, rep[7], at PROF_RAM + MON_AT), which this script reads with the monitor's PEEK, and DUMP LINK's
tdmrx[14..15] shows a page's magic when it catches one. Page 0 also holds what the DSP sees of the peek's request: so one
dsp_peek tells where the request stops (the ColdFire's monitor, link.c, the pool, mbx.asm, the answer).

Probe 3 (2026-12-12): main never runs by itself; each --go request makes ONE call (page 0's "main calls" counts them). On
probe 2 the DSP stopped making packets right after main's first automatic calls, so --go finds the step that stops it.

--ddr asks with a peek of GO_DDR: it starts only if the peek's request reaches the DSP. It is the one step that can stop the
DSP (code fetched from DDR): audio may go silent until a power cycle; it cannot harm the unit (the build is a guest).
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

from dnfw.waverider import ldprobe as L       # noqa: E402

# struct mon (csrc/devtest/monitor.h, all u32): magic; call_* 12 words; log_n; log[32] x 4 words; sel_* 3; mbx_req[2]; mbx_new;
# rep_seq; rep[7]; dsp_seq
MON = 0x47700000 + 0xC1000
MON_MAGIC = 0x4D4F4E31
OFF_REQ = 4 * (1 + 12 + 1 + 32 * 4 + 3)                  # 580
OFF_NEW, OFF_REP_SEQ, OFF_REP, OFF_DSP_SEQ = OFF_REQ + 8, OFF_REQ + 12, OFF_REQ + 16, OFF_REQ + 44
MBX_MAGIC = 0x5A38

ST_TEXT = {0: "waiting for this build's payload (never arrived, or its sum differs)", 1: "main copied, first call due",
           5: "running", 3: "STOPPED: L1 at X_DM changed (never run)", 4: "done"}
ROWS = ("a (stub)", "b (SYNC only)", "c (WBI + invalidate)", "cold cycles", "warm cycles", "WBI cycles", "invalidate cycles")
PAGE0 = ("ST", "CHK (last payload sum)", "peek request word 0 at the DSP", "peek request word 1 at the DSP",
         "mbx LAST (last request served)", "main calls (probe 3)", "gate block count")


def words(b: bytes) -> list[int]:
    return list(struct.unpack(f">{len(b) // 4}I", b))


def monitor(ch) -> dict:
    w = words(ch.peek_any(MON, OFF_DSP_SEQ + 4))
    return {"magic": w[0], "req": w[OFF_REQ // 4:OFF_REQ // 4 + 2], "new": w[OFF_NEW // 4],
            "rep_seq": w[OFF_REP_SEQ // 4], "rep": w[OFF_REP // 4:OFF_REP // 4 + 7], "dsp_seq": w[OFF_DSP_SEQ // 4]}


def pages(ch, seconds: float) -> dict[int, tuple[int, list[int]]]:
    """the probe's pages as the monitor's RAM holds them, read over SECONDS: page -> (ST, 7 words)"""
    out: dict[int, tuple[int, list[int]]] = {}
    t0 = time.monotonic()
    while time.monotonic() - t0 < seconds and len(out) < L.OUT_PAGES:
        w = words(ch.peek_any(MON + OFF_REP_SEQ, 32))
        seq = w[0]
        if seq & 0xF000 == L.OUT_TAG:
            out[(seq >> 8) & (L.OUT_PAGES - 1)] = (seq & 0xFF, w[1:8])
    return out


def alive(ch, gap: float = 1.0) -> bool:
    """two DUMP LINKs GAP s apart: the DSP makes packets if the reply words or tdmrx moved (probe 2: both froze)"""
    a = ch.dump("LINK")
    time.sleep(gap)
    b = ch.dump("LINK")
    moved = a.get("reply").values != b.get("reply").values or a.get("tdmrx").values != b.get("tdmrx").values
    print(f"DSP link {'alive' if moved else 'FROZEN'}: reply {[hex(x) for x in b.get('reply').values]}, "
          f"tdmrx[14..15] {b.get('tdmrx').values[14]:#x} {b.get('tdmrx').values[15]:#x}")
    return moved


def link_hits(ch, n: int) -> tuple[int, int]:
    """DUMP LINK n times: how many showed an MBX_MAGIC packet in tdmrx[14], and a probe seq in tdmrx[15]"""
    mag = tag = 0
    for _ in range(n):
        t = ch.dump("LINK").get("tdmrx").values
        if t[14] & 0xFFFF == MBX_MAGIC or (t[14] >> 8) & 0xFFFF == MBX_MAGIC:
            mag += 1
            if (t[15] & 0xF000) == L.OUT_TAG or ((t[15] >> 8) & 0xF000) == L.OUT_TAG:
                tag += 1
    return mag, tag


def verdict(name: str, w: list[int]) -> str:
    a, b, c = w[:3]
    if a == b == c == 0:
        return f"{name}: not run"
    ok_a = a == L.STUB_K
    vis = "visible after SYNC alone" if b == L.EXPECT else "stale after SYNC alone (needs the cache steps)" \
        if b == L.STUB_K else f"b = {b:#x} ??"
    ok_c = c == L.EXPECT
    return (f"{name}: {'PASS' if ok_a and ok_c else 'FAIL'}  stub {'ok' if ok_a else hex(a)}, written code {vis}, "
            f"after WBI + invalidate {'ok' if ok_c else hex(c)}")


def show(name: str, w: list[int]) -> None:
    print(verdict(name, w))
    for label, x in zip(ROWS, w):
        print(f"    {label:22s} {x:#010x}  {x if 'cycles' in label else ''}")


def results(pg: dict[int, tuple[int, list[int]]]) -> None:
    res = [x for p in range(1, L.OUT_PAGES) for x in (pg[p][1] if p in pg else [0] * 7)][:48]
    missing = [p for p in range(1, L.OUT_PAGES) if p not in pg]
    if missing:
        print(f"pages missing: {missing} (their words read 0 below)")
    print(f"step {res[0]} (4: waiting for --ddr, 6: all done); magic {'ok' if res[1] == L.LDP1 else hex(res[1])}; "
          f"SHL1C_CFG {res[2]:#010x} (D-cache {'on' if res[2] & L.DMCAEN else 'off'}, I-cache {'on' if res[2] & L.ICAEN else 'off'})")
    show("L1 ", res[20:27])
    show("L2 ", res[28:35])
    show("DDR", res[36:43])
    for name, (cold, warm) in (("L2 sled", res[44:46]), ("DDR sled", res[46:48])):
        if cold or warm:
            print(f"{name}: {L.SLED_NOPS} 48-bit NOPs, cold {cold} cycles ({cold / L.SLED_NOPS:.2f} a NOP), "
                  f"warm {warm} ({warm / L.SLED_NOPS:.2f})")


def request_path(ch, address: int, control: bool) -> None:
    """one DSP peek, then where it got to"""
    try:
        got = ch.dsp_peek(address, 1, timeout_s=1.0)
        print(f"dsp_peek({address:#x}) ANSWERED: {[hex(x) for x in got]}")
    except Exception as e:                                     # noqa: BLE001
        print(f"dsp_peek({address:#x}): no answer ({e.__class__.__name__}: {e})")
    m = monitor(ch)
    print(f"monitor: magic {'ok' if m['magic'] == MON_MAGIC else hex(m['magic'])}, request {m['req'][0]:#010x} "
          f"{m['req'][1]:#010x}, mbx_new {m['new']} ({'link.c has NOT taken it' if m['new'] else 'taken by link.c'}), "
          f"dsp_seq {m['dsp_seq']:#x}, rep_seq {m['rep_seq']:#x}")
    if control:
        return
    pg = pages(ch, 3.0)
    if 0 not in pg:
        print("page 0 not seen")
        return
    _st, w = pg[0]
    at_dsp, last = w[2], w[4]
    print(f"at the DSP: request word 0 {at_dsp:#010x}, word 1 {w[3]:#010x}; mbx served {last:#010x}; "
          f"main calls {w[5]}")
    if at_dsp != m["req"][0]:
        print("=> the request did NOT reach the DSP's pool cell (link.c's packet, or the DSP's pool write)")
    elif last != at_dsp:
        print("=> the request is in the pool but mbx.asm did not serve it")
    else:
        print("=> the DSP served the request: the answer packet went out (a probe page may overwrite it in the monitor's RAM "
              "before READ sees it; probe 2's own pages prove the answer road)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--go", action="store_true", help="probe 3: main's steps one call at a time, until step 4 or a frozen link")
    ap.add_argument("--ddr", action="store_true", help="ask for step 4 (code from DDR) and read its results")
    ap.add_argument("--control", action="store_true", help="a build without the probe: no page is expected")
    a = ap.parse_args(argv)
    channel = importlib.import_module("dn2tools.channel")
    unit = importlib.import_module("dn2tools.unit")
    ch = channel.TestChannel(unit.MidoUnit())
    alive(ch)
    mag, tag = link_hits(ch, 20)
    print(f"DUMP LINK x20: an MBX_MAGIC packet in tdmrx[14] {mag} times, with a probe seq {tag} times "
          f"(probe: a few expected; control: 0)")
    pg = pages(ch, 5.0)
    print(f"probe pages seen in the monitor's RAM: {sorted(pg)} of 0..{L.OUT_PAGES - 1}")
    if 0 in pg:
        st, w = pg[0]
        for label, x in zip(PAGE0, w):
            print(f"    {label:34s} {x:#010x}")
        print(f"gate ST = {st}: {ST_TEXT.get(st, '??')}; this build's payload sum {L.sum_words(L.payload()):#010x}")
    request_path(ch, L.ST, a.control)
    if a.control or not pg:
        return 0 if a.control else 1
    if a.go:
        pg = go_steps(ch, pg)
    if a.ddr:
        pg = go_once(ch, L.GO_DDR, "GO_DDR") or pg
    results(pg)
    return 0


def go_once(ch, address: int, name: str) -> dict | None:
    """one call of main (probe 3), then the link and the pages: -> the pages, None if the link froze"""
    try:
        ch.dsp_peek(address, 1, timeout_s=0.5)
    except Exception:                                          # noqa: BLE001  (the answer may be overwritten: expected)
        pass
    time.sleep(0.5)
    if not alive(ch):
        print(f"=> after {name} the DSP makes no packets: the step main ran then stopped it (the last page above names it)")
        return None
    pg = pages(ch, 4.0)
    if 0 in pg and 1 in pg:
        print(f"after {name}: ST {pg[0][0]}, main calls {pg[0][1][5]}, step {pg[1][1][0]} (the next one main runs)")
    return pg


def go_steps(ch, pg: dict) -> dict:
    """probe 3: GO_STEP until RES's step is 4 (waiting for GO_DDR) or 6, at most 8 calls"""
    for _ in range(8):
        step = pg[1][1][0] if 1 in pg else None
        if step in (4, 6):
            break
        print(f"-- GO_STEP (step {step} next)")
        got = go_once(ch, L.GO_STEP, "GO_STEP")
        if got is None:
            break
        pg = got
    return pg


if __name__ == "__main__":
    raise SystemExit(main())
