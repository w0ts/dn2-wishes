"""s1:panelquiet: stage 1's soft reset never cuts the panel link (guest-hang, 2026-11-27, cause A). Emulator only.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1)
    python scripts/emu_panel_quiet.py STAGE1.syx GUEST.syx --case chain|chain2|fm_pick|cut --card OUT.img --json OUT

Stage 1 runs as scripts/emu_multitone_s1.py's run 1 (the case's card: chain a v1 slot, chain2 a v2 slot, fm_pick the
fast PLAY menu's pick), to its soft reset (the RCR SOFTRST write), with UART8's transmitter modelled
(docs/research/coldfire/guest-hang-2026-11-27.md: the emulator has none):
  - every byte stock's sender copies into its panel ring (0x40002276, 0x400022b0), and every byte written to UART8's
    data register (0xEC07000C), goes out on the wire one after the other, BYTE_INSNS instructions each (64 us a byte
    at 156,250 baud; stage 1 runs 106 to 224 M instructions a second on the unit: the fastest, so the most
    instructions a byte);
  - the ring's eDMA hands its bytes to UART8 as they go: once at most one byte is left (UART8's shifter), stock's
    TX-done interrupt's bookkeeping is done (emu_guest_long.complete: busy, queued, the 1 KiB ring's count), when
    anything reads the busy word or waits in stock's sender;
  - UART8's USR (0xEC070004) reads TxEMP (bit 3) only when the last byte is off the wire.
At the RCR write the case passes only if: mt1_panel_quiet ran and ended quiet (msg.c's mt1_quiet: 1), stock's ring is
idle (busy 0, nothing queued, the 1 KiB ring empty) and no byte is left in UART8. FAIL names the bytes the reset cut.
cut (the control): the chain with mt1_panel_quiet made a bare `rts` at the decision point (the code before the fix):
the model must see the bar's last bytes cut by the reset, else the model proves nothing and the step fails.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import struct
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import emu_guest_long as L
import emu_multitone_fm as FM
import emu_multitone_s1 as S1
from emu import dspboot
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.m68k_const import UC_M68K_REG_PC

USR8, UDR8 = 0xEC070004, 0xEC07000C
RING_BYTE = (0x40002276, 0x400022B0)            # stock's sender: the two `move.b (a0)+,(a1,d3.l)` into the ring
BYTE_INSNS = 15_000                             # 64 us a byte x 224 M instructions a second = 14,336, rounded up
DTCN0 = 0xFC07000C                              # DMA timer 0, 132 MHz: the clock stage 1's own waits read
BYTE_TICKS = 8_448                              # 64 us a byte x 132 MHz
INSN_TICKS = (132, 224)                         # timer ticks per instruction at the fastest rate (224 M a second)
USR_EMPTY, USR_BUSY = 0x0D, 0x05                # RXRDY|TXRDY|TXEMP; RXRDY|TXRDY (a byte still on its way out)
CASES = ("chain", "chain2", "fm_pick", "cut", "fm_cut")   # cut, fm_cut: the controls (no wait)


class Uart8:
    """UART8's transmitter and stock's panel ring, by instruction count (see the module's text)"""

    def __init__(self, m, st, timed: bool = False):
        """TIMED (the PLAY-menu case, fm_pick): the harness there moves DMA timer 0 by 0.25 ms at each read stage 1
        makes (emu_multitone_fm.Bench), far faster than the instruction count; the wire then drains by that same clock,
        64 us a byte, so mt1_panel_quiet's 150 ms and the wire keep the unit's proportion (2026-11-27: by instructions
        the wire drained ~300 x slower than the clock the wait reads, and the step failed with 140 bytes left).
        The wire's time there is that clock PLUS the instructions run, at the fastest rate (224 M a second, so the
        least time an instruction can take): the bench's clock moves only when stage 1 reads it, and the slot's load
        (the card reads, the CRCs, the depack: ~62 M instructions, at least ~280 ms on the unit) reads it about twice,
        so by the clock alone the wire stood still through the whole load (2026-11-28, measured: 2,686 bytes queued at
        820 ms of the clock, 2,671 still "in flight" at mt1_panel_quiet's entry 62 M instructions later, 319 cut after
        its 150 ms; the chain case, timed by instructions, entered with 280). Where the clock moves (a read: 33,000
        ticks) an instruction adds 0.59 ticks, so a polling loop adds 1 % only at ~560 instructions a read."""
        self.m, self.st = m, st
        self.timed = timed
        self.per_byte = BYTE_TICKS if timed else BYTE_INSNS
        self.free_at = 0                         # the instruction at which the last byte is off the wire
        self.bytes = 0
        self.log = {"dma_done": 0, "ring1k_done": 0}
        self.at_reset = None

    def n(self) -> int:
        if self.timed:
            clock = struct.unpack(">I", bytes(self.m.uc.mem_read(DTCN0, 4)))[0]
            return clock + self.st["n"] * INSN_TICKS[0] // INSN_TICKS[1]
        return self.st["n"]

    def byte(self) -> None:
        self.free_at = max(self.free_at, self.n()) + self.per_byte
        self.bytes += 1

    def left(self) -> int:
        """bytes not yet off the wire"""
        return max(0, -(-(self.free_at - self.n()) // self.per_byte))

    def handed(self, uc) -> None:
        if self.left() <= 1:                     # the eDMA has handed UART8 everything (one byte in its shifter)
            L.complete(uc, self.log)

    def usr(self) -> int:
        return USR_EMPTY if self.left() == 0 else USR_BUSY

    def install(self, uc) -> None:
        def on_byte(u, a, s, d):
            self.byte()

        def on_udr(u, acc, a, size, v, d):
            self.byte()

        def on_busy(u, acc, a, size, v, d):
            self.handed(u)

        def on_wait(u, a, s, d):
            self.handed(u)

        def on_usr(u, acc, a, size, v, d):      # (after the harness's own forced value: this one wins)
            val = self.usr()
            self.m.mmio[USR8] = val << 24 | (self.m.mmio.get(USR8, 0) & 0xFFFFFF)
            u.mem_write(USR8, bytes([val]))

        def on_rcr(u, acc, a, size, v, d):
            if v & 0x80 and self.at_reset is None:
                ring = {k: struct.unpack(">i", bytes(u.mem_read(ad, 4)))[0] for k, ad in
                        (("busy", L.R_BUSY), ("queued", L.R_QUEUED), ("count1k", L.R1K_COUNT))}
                q = struct.unpack(">3I", bytes(u.mem_read(S1.SYM["mt1_quiet"], 12)))
                self.at_reset = {"n": self.n(), "pc": hex(u.reg_read(UC_M68K_REG_PC)), "bytes_left": self.left(),
                                 "ring": ring, "quiet": dict(zip(("calls", "polls", "end"), q)),
                                 "bytes_sent": self.bytes}

        for pc in RING_BYTE:
            uc.hook_add(UC_HOOK_CODE, on_byte, begin=pc, end=pc)
        uc.hook_add(UC_HOOK_CODE, on_wait, begin=L.RING_WAIT, end=L.RING_WAIT)
        uc.hook_add(UC_HOOK_MEM_WRITE, on_udr, begin=UDR8, end=UDR8)
        uc.hook_add(UC_HOOK_MEM_READ, on_busy, begin=L.R_BUSY, end=L.R_BUSY + 3)
        uc.hook_add(UC_HOOK_MEM_READ, on_usr, begin=USR8, end=USR8)
        uc.hook_add(UC_HOOK_MEM_WRITE, on_rcr, begin=S1.RCR, end=S1.RCR)


def make_card(card: pathlib.Path, guest: pathlib.Path, case: str) -> dict:
    if case in ("fm_pick", "fm_cut"):
        cont = dspboot.container(str(guest)) if FM.CASES["fm_pick"].get("guest") else None
        return FM.card(card, "fm_pick", S1.slot_bytes, S1.root_bytes, cont)
    return S1.make_card(card, guest, "chain2" if case == "chain2" else "chain")


def run(stage1: pathlib.Path, guest: pathlib.Path, card: pathlib.Path, case: str, limit: int) -> dict:
    model = {}

    def setup(m, st, out):
        u8 = Uart8(m, st, timed=case in ("fm_pick", "fm_cut"))
        u8.install(m.uc)
        model["u8"] = u8
        if case in ("cut", "fm_cut"):            # the controls: no wait (mt1_panel_quiet a bare rts once loaded)
            def at_late(u, a, s, d):
                q = S1.SYM["mt1_panel_quiet"]
                u.mem_write(q, b"\x4e\x75")
                u.ctl_remove_cache(q, q + 2)
            m.uc.hook_add(UC_HOOK_CODE, at_late, begin=S1.SYM["mt1_late"], end=S1.SYM["mt1_late"])

    fm = case in ("fm_pick", "fm_cut")
    r1 = S1.run1(stage1, card, limit, 0, "fm_pick" if fm else None, False, setup=setup)
    u8 = model["u8"]
    return {"stop": r1["stop"], "why": r1["state"]["why"], "n": r1["n"], "bytes_sent": u8.bytes,
            "at_reset": u8.at_reset, "dma_done": u8.log["dma_done"], "ring1k_done": u8.log["ring1k_done"]}


def checks(r: dict, case: str) -> dict:
    at = r["at_reset"] or {}
    ring = at.get("ring", {})
    c = {"stage 1 chained and reached our soft reset": r["stop"] == "soft reset" and r["why"] == "chained"
         and at.get("n") is not None}
    idle = ring.get("busy") == 0 and ring.get("queued", 1) <= 0 and ring.get("count1k", 1) <= 0
    if case in ("cut", "fm_cut"):
        c["the control: without the wait the reset cuts the panel's last bytes (the model sees the cut)"] = \
            at.get("bytes_left", 0) > 0
        return c
    q = at.get("quiet", {})
    c["mt1_panel_quiet ran before the reset and ended quiet (mt1_quiet: 1 call, end 1)"] = \
        q.get("calls") == 1 and q.get("end") == 1
    c[f"at the reset stock's panel ring idle (busy 0, nothing queued, the 1 KiB ring empty): {ring}"] = idle
    c[f"at the reset no byte left in UART8 ({at.get('bytes_left')} cut)"] = at.get("bytes_left") == 0
    return c


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("--case", choices=CASES, required=True)
    ap.add_argument("--card", type=pathlib.Path, required=True)
    ap.add_argument("--json", type=pathlib.Path, required=True)
    ap.add_argument("--limit", type=int, default=1_000_000_000)
    a = ap.parse_args()
    out = {"case": a.case, "byte_insns": BYTE_INSNS, "card": make_card(a.card, a.guest, a.case)}
    r = run(a.stage1, a.guest, a.card, a.case, a.limit)
    out["run"] = r
    out["checks"] = checks(r, a.case)
    a.card.unlink(missing_ok=True)
    print(f"{a.case}: {r['stop']}, stage 1 {r['why']}, n={r['n']:,}, bytes to the panel {r['bytes_sent']:,}; "
          f"at the reset {json.dumps(r['at_reset'])}", flush=True)
    for k, ok in out["checks"].items():
        print(f"  {'PASS' if ok else 'FAIL'} {k}", flush=True)
    ok = all(out["checks"].values())
    out["pass"] = ok
    a.json.write_text(json.dumps(out, indent=1, default=str))
    print("PASS" if ok else "FAIL", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
