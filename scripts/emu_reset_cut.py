"""How long after stage 1's last panel bytes leave the ring does its soft reset come (guest-hang, 2026-11-27)? Emulator
only.

    (in the dn2mk2-bench container, DNFW_DDR_ALIAS=1)
    python scripts/emu_reset_cut.py STAGE1.syx GUEST.syx --card OUT.img --json OUT

Stage 1 chains GUEST (case chain2) as scripts/emu_multitone_s1.py's run 1 does. The eDMA of stock's panel ring is
completed the moment anything waits on it (stock's sender, mt1_panel_quiet (mt1_show_drain until 2026-11-27)'s poll of the busy word), as the unit's
TX-done interrupt (0x40001e7c) does once the eDMA has handed the UART its last byte. Recorded: every byte queued into
the ring (its instruction count and value), the instruction count at which mt1_panel_quiet (mt1_show_drain until 2026-11-27) returns, the RCR write
(our soft reset), and UART8's status register reads (USR 0xEC070004: does anyone look at TxEMP before the reset?).
On the unit the eDMA's "done" means the last byte is IN UART8 (its transmit buffer and shifter), not out on the
wire: at 156,250 baud a byte is 64 us, about 8,400 DMA-timer ticks (132 MHz) or several thousand instructions.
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
sys.path.insert(0, "/mnt/d/01_Code/Z_Personal/digikit-up")

import emu_guest_long as L
import emu_multitone_p1 as P1
import emu_multitone_p3 as P3
import emu_multitone_s1 as S1
from emu import dspboot
from emulib import quickboot
from unicorn import UC_HOOK_CODE, UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE, UcError
from unicorn.m68k_const import UC_M68K_REG_PC

USR8 = 0xEC070004
RING_BYTE = 0x40002276, 0x400022B0          # stock's sender: the two `move.b (a0)+,(a1,d3.l)` into the ring


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage1", type=pathlib.Path)
    ap.add_argument("guest", type=pathlib.Path)
    ap.add_argument("--card", type=pathlib.Path, required=True)
    ap.add_argument("--json", type=pathlib.Path, required=True)
    a = ap.parse_args()
    S1.make_card(a.card, a.guest, "chain2")
    img = P1.sections(a.stage1)[1]
    rec = {"bytes": [], "usr_reads": [], "drain": [], "rcr": None, "dma_done": 0, "ring1k_done": 0}
    st_ = {}

    def extra(uc, ad, size, st):
        if st["n"] >= 1_000_000_000:
            uc.emu_stop()

    restore, keep = quickboot._alias_ddr()
    try:
        m, st, start = dspboot.prepare(str(a.stage1), img, extra_hook=extra, card_image=str(a.card))
    finally:
        restore()
    m.ddr_alias = keep
    st_.update(st=st)
    uc = m.uc
    uc.mem_write(0x40800004, struct.pack(">I", P3.FLAGS))

    def n():
        return st["n"]

    def on_byte(u, ad, s, d):                   # (a0) is the next byte the sender copies
        from unicorn.m68k_const import UC_M68K_REG_A0
        v = bytes(u.mem_read(u.reg_read(UC_M68K_REG_A0), 1))[0]
        rec["bytes"].append((n(), v))

    def on_wait(u, ad, s, d):
        L.complete(u, rec)

    def on_drain(u, ad, s, d):                  # mt1_panel_quiet: the eDMA done at once (the unit's best case)
        L.complete(u, rec)
        rec["drain"].append(("entry", n()))
        ra = struct.unpack(">I", bytes(u.mem_read(u.reg_read(P3.UC_M68K_REG_A7), 4)))[0]

        def back(u2, ad2, s2, d2):
            if not any(x[0] == "return" for x in rec["drain"]):
                rec["drain"].append(("return", n()))
        u.hook_add(UC_HOOK_CODE, back, begin=ra, end=ra)

    def on_usr(u, acc, ad, size, v, d):
        if len(rec["usr_reads"]) < 50 and n() > 1_000_000:
            rec["usr_reads"].append((n(), hex(u.reg_read(UC_M68K_REG_PC))))

    def on_rcr(u, acc, ad, size, v, d):
        if v & 0x80:
            rec["rcr"] = (n(), hex(u.reg_read(UC_M68K_REG_PC)))
            u.emu_stop()

    for b in RING_BYTE:
        uc.hook_add(UC_HOOK_CODE, on_byte, begin=b, end=b)
    uc.hook_add(UC_HOOK_CODE, on_wait, begin=L.RING_WAIT, end=L.RING_WAIT)
    uc.hook_add(UC_HOOK_CODE, on_drain, begin=S1.SYM["mt1_panel_quiet"], end=S1.SYM["mt1_panel_quiet"])
    uc.hook_add(UC_HOOK_MEM_READ, on_usr, begin=USR8, end=USR8)
    uc.hook_add(UC_HOOK_MEM_WRITE, on_rcr, begin=L.RCR, end=L.RCR)
    try:
        uc.emu_start(start, 0, count=3_000_000_000)
    except UcError as e:
        rec["error"] = str(e)
    b = rec["bytes"]
    out = {"bytes_queued": len(b), "rcr": rec["rcr"], "drain": rec["drain"], "dma_done": rec["dma_done"],
           "usr_reads_after_1M": rec["usr_reads"], "last_bytes": [(k, hex(v)) for k, v in b[-12:]]}
    if rec["rcr"] and b:
        out["instructions_last_byte_queued_to_reset"] = rec["rcr"][0] - b[-1][0]
        ret = [x[1] for x in rec["drain"] if x[0] == "return"]
        if ret:
            out["instructions_drain_return_to_reset"] = rec["rcr"][0] - ret[-1]
        # the last show (0xB8) and the bytes queued with it: the bar's last update
        last_show = max(i for i, (_, v) in enumerate(b) if v == 0xB8)
        start_upd = last_show
        while start_upd > 0 and b[start_upd - 1][0] >= b[last_show][0] - 200_000:
            start_upd -= 1
        out["last_update_bytes"] = last_show - start_upd + 1
    a.json.write_text(json.dumps(out, indent=1, default=str))
    for k, v in out.items():
        print(f"  {k}: {v}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
