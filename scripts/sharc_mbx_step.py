"""The debug monitor's DSP peek and stack read (mbx.asm, dnfw.waverider.mbx; 2026-11-28) in the SHARC runner on this tree's DSP image
(dnfw.waverider.dsp.section7): the gate's `mbxdsp` step.

The ColdFire's request is two words in the pool's READY page (mbx.pool_ddr: word 0 = seq << 16 | kind << 8 | words, word 1 = the
address); the DSP serves it once a block in entry_mark's hook (wr_mbx) and the sample link's idle packet carries the answer back (smp.asm's
idle / link choice starts with a JUMP to wr_mbx_pkt: an MBX_MAGIC packet from MBX_UNITS when MBX_DUE, else the load of LK_DUE it replaced).
The runner calls the per-block routine directly, not through the handler where entry_mark's hook sits, so each block starts with a call of
wr_emark itself (a fresh call at dsp.EMARK_SW stopped where it jumps on to the per-block call, sw 0x1c9fbc: entry_mark -> wr_mbx -> back, the
twin copy skipped); the block then runs on, and its TDM transmit page is read for the packet.

The same frames (stock machines on tracks 0 and 1) are run 10 times, 6 blocks each, only the requests differing (poked in the hook of the
block named):
  Q   no request                                                the base the others' blocks are compared with
  R0  no request; LK_DUE forced to 1 in block 3                 the control: no answer packet in any block; the LK packet comes out
                                                               (the displaced load, replayed in wr_mbx_pkt)
  R1  b1: seq 1, memory, 3 words at the PERC exp2 table's copy   one answer packet, block 1: seq, the 3 words (and units for the rest as the last
                                                               packet left them are not read)
  R2  b1: seq 2, 7 words at the frame copy (0x25c48c)           7 words
  R3  b1: seq 3, 0 words                                         the seq alone
  R4  b1: seq 4, the low bits 0xF                                7 words at most
  R5  b1: seq 5, the stack, 7 words at I7 + 0                    DM(I7 + 0 ..) as the runner holds them
  R6  b1: seq 6, the registers                                   PCSTKP, PCSTK, I6, I7, I12 as the hook's runner has them
  R7  b1: seq 7, 3 words; b4: seq 9, 2 other words             served once (no packet in blocks 2, 3), then again (a packet in block 4)
  R8  as R1, and LK_DUE forced to 1 before block 3              the LK packet still comes out in block 3
  RX  no request; a receive packet decoded in block 1             no answer packet (2026-12-12: the ColdFire sends one most blocks;
                                                                  its units 4..251 past its words hold the TX page's stale halves)
  R9  as R1, with that receive packet in block 1                  block 1's packet holds seq 1 and the words (2026-12-12: with the
                                                                  answer in LINK_BUF's units 208..224 the packet's decode overwrote
                                                                  it; measured on the DN2: never an answer, junk MBX packets)

PASS when, every block of every run: it returns (no halt); and
  1. each answer packet is as above: tagged, unit 0 the magic, unit 1 the seq, units 2.. the halves of the words, unit 63 the check; MBX_DUE
     is 0 after it; the other blocks carry no MBX packet;
  2. every other block's transmit page is Q's, bit for bit (the same idle packets: the hook's replay costs nothing; the runs with LK_DUE
     forced, R0 and R8, agree with each other in block 3 and with Q elsewhere);
  3. every L1 state word (0x240000..0x2c0000) after the last block is Q's, but the mailbox's own words and the packet buffer; the main mix and
     the 16 track buffers of every block are Q's, bit for bit (the service only reads);
  4. the hook returns to the per-block call every time and gives back R8, R9, R10, R11, R12, I0, I1, I4, I7 (R4 is the displaced load's).

    DT2_SECTIONS=../sec112 python scripts/sharc_mbx_step.py --image STOCK.syx [--json OUT] [--blocks N]
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

ROUTE_FRAME = 0xA5A
MAIN = (0x268438, 64)
STATE_L1 = (0x240000, 0x2C0000)
TABLE = 0x2E0640                                  # PERC's exp2 table, its L1 copy (dsp._raw_spans): constant data
FRAME_COPY = 0x25C48C


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--blocks", type=int, default=6)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from dnfw.perc import fresh as FRESH
    from dnfw.sampler import machines as SM
    from dnfw.waverider import dsp, mbx
    FR, m2, V = M.FR, M.m2, M.V
    dk = M.m1.Digikit(a.digikit)
    M.fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    from dnfw.waverider import loader as LD
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))   # (2.0 stage 4) the wishes lamp's engines LIVE (dnfw.waverider.loader)
    if "mbx" not in dsp.objects():
        print("FAIL: this tree's DSP image has no mbx.asm")
        return 1
    sound, machines = M.m4.init_sound(a.image)
    cell = mbx.pool_ddr()
    own = {mbx.SAVE_R9, mbx.SAVE_R10, mbx.SAVE_R11, mbx.SAVE_I0, mbx.SAVE_I1, mbx.LAST}
    own |= {SM.MBX_UNITS + 4 * k for k in range(15)} | {SM.MBX_DUE} | {getattr(SM, "MBX_RAW", SM.LINK_BUF + 0x390) + 4 * k for k in range(mbx.RAW_WORDS)}   # (main before 2026-12-12: LINK_BUF + 0x390)
    own |= {SM.LINK_BUF + 4 * k for k in range(64)}                  # the packet buffer
    TX_PAGES = (SM.TDM_TX, SM.TDM_TX + 0x800)

    def frame(b):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s in (0, 1):
            f.header(FR.MACHINE, s, 1)
            for i, w in machines.get(1, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3C00)
            if b == 1:
                f.trigger(s, masks=(34, 38))
        return f.to_bytes()

    names = ("R4", "R8", "R9", "R10", "R11", "R12", "I0", "I1", "I4", "I7")
    cur = {"b": 0, "rq": {}, "lk": (), "rx": (), "info": {}, "seen": []}

    def rx_packet(r):
        """a whole receive packet in both TDM receive pages, as link.c writes one (TAG << 16 | unit): one word, 0 to LV_WANT_OFF
        (its value at boot: no levels asked), and in units 4..251 past it 0xBEEF, as the ColdFire's page holds an earlier
        packet's halves there"""
        off, n = SM.LV_WANT_OFF // 4, 1
        units = [SM.RX_MAGIC, 0x77, off & 0xFFFF, off >> 16] + [0, 0] + [0xBEEF] * (2 * (SM.RX_WORDS - n))
        units += [n, 0, 0]
        units.append((SM.LINK_SEED + sum(units)) & 0xFFFF)
        assert len(units) == SM.RX_UNITS
        for pg in (SM.TDM_RX, SM.TDM_RX + 0x800):
            for i, u in enumerate(units):
                m2.poke(r.state, pg + 4 * (16 * (i >> 3) + 8 + (i & 7)), SM.TDM_TAG << 16 | u)

    def at_emark(r):
        """the call site, as in the unit: wr_emark (the hook: the request served in it), back at the per-block call. The requests are poked here"""
        b = cur["b"]
        if b in cur["rx"]:
            rx_packet(r)
        if b in cur["lk"]:
            m2.poke(r.state, FRESH.LK_DUE, 1)
        if b in cur["rq"]:
            w0, w1 = cur["rq"][b]
            m2.poke(r.state, cell, w0)
            m2.poke(r.state, cell + 4, w1)
            kind, n = w0 >> 8 & 0xFF, w0 & 7
            i7 = M.m2.word_reg(r, "I7") or 0
            base = i7 + w1 if kind == 1 else w1
            cur["info"][b] = {"i6": M.m2.word_reg(r, "I6"), "i7": i7, "i12": M.m2.word_reg(r, "I12"),
                              "pcstkp": len(r.state.call_stack), "pcstk": (r.state.call_stack[-1] if r.state.call_stack else None),
                              "words": [(m2.word(r.state, base + 4 * k) or 0) & 0xFFFFFFFF for k in range(n)]}
        before = {n: M.m2.word_reg(r, n) for n in names}
        sub = r.fresh_call(dsp.EMARK_SW, return_address=0x1C9FBC)
        res = M.fx.run(sub, 2_000_000, M.fx.Fixups(), stop_at=[0x1C9FBC])
        after = {n: M.m2.word_reg(sub, n) for n in names}
        cur["seen"].append({"stopped": res[0] == "stop", "changed": [n for n in names if n != "R4" and after[n] != before[n]], "R4": after["R4"],
                            "end": [str(x)[:160] for x in res[:3]]})
        r.state.overlay = sub.state.overlay

    def packets(st):
        """every MBX_MAGIC packet in the two transmit pages: -> [(units, whole)]"""
        out = []
        for pg in TX_PAGES:
            words = [m2.word(st, pg + 4 * k) or 0 for k in range(512)]
            if (words[14] >> 24) == SM.TDM_TAG and ((words[14] >> 8) & 0xFFFF) == SM.MBX_MAGIC:
                units = []
                for i in range(64):
                    w = words[16 * (i >> 1) + 14 + (i & 1)]
                    units.append(((w >> 8) & 0xFFFF) if (w >> 24) == SM.TDM_TAG else None)
                ok = None not in units and (SM.LINK_SEED + sum(units[:63])) & 0xFFFF == units[63]
                out.append((units, ok))
        return out

    def run(rq, lk=(), rx=()):
        init = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        m2.poke(init.state, dsp.TWIN_FLAG_DM, dsp.TWIN_MAGIC)          # the twin tables' first-pass copy is not under test
        cur.update(b=0, rq=rq, lk=lk, rx=rx, info={}, seen=[])
        state, out = init, {"mains": [], "bufs": [], "pages": [], "pkts": [], "due": [], "halt": None}
        for b in range(a.blocks):
            cur["b"] = b
            res = M.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks={M.m4.UNPACK: at_emark})
            if not res.get("ok"):
                out["halt"] = f"block {b}: {res.get('halt')}"
                break
            state = res["state"]
            st = state.state
            out["mains"].append(tuple((m2.word(st, MAIN[0] + 4 * i) or 0) for i in range(MAIN[1])))
            out["bufs"].append([m2.word(st, V.TRACK_BUFFERS + 4 * t) for t in range(16)])
            out["pages"].append(tuple((m2.word(st, pg + 4 * k) or 0) for pg in TX_PAGES for k in range(512)))
            out["pkts"].append(packets(st))
            out["due"].append(m2.word(st, SM.MBX_DUE) or 0)
        out["blocks"] = len(out["mains"])
        out["info"] = dict(cur["info"])
        out["seen"] = list(cur["seen"])
        out["l1"] = {x: (m2.word(state.state, x) or 0) & 0xFFFFFFFF for x in range(*STATE_L1, 4)} if out["blocks"] == a.blocks else None
        return out

    def seqwords(units):
        return units[1], [units[2 + 2 * k] | units[3 + 2 * k] << 16 for k in range(7)]

    checks, numbers = {}, {}
    spec = {"Q": ({}, ()), "R0": ({}, (3,)), "R1": ({1: (1 << 16 | 3, TABLE)}, ()), "R2": ({1: (2 << 16 | 7, FRAME_COPY)}, ()),
            "R3": ({1: (3 << 16, TABLE)}, ()), "R4": ({1: (4 << 16 | 0xF, TABLE)}, ()),
            "R5": ({1: (5 << 16 | 1 << 8 | 7, 0)}, ()), "R6": ({1: (6 << 16 | 2 << 8 | 7, 0)}, ()),
            "R7": ({1: (7 << 16 | 3, TABLE), 4: (9 << 16 | 2, TABLE + 0x40)}, ()), "R8": ({1: (1 << 16 | 3, TABLE)}, (3,)),
            "RX": ({}, (), (1,)), "R9": ({1: (1 << 16 | 3, TABLE)}, (), (1,))}
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        runs = {name: run(*sp) for name, sp in spec.items()}
    for name, r in runs.items():
        checks[f"5. {name}: every block returns"] = r["blocks"] == a.blocks and r["halt"] is None
        numbers[name] = {"blocks": r["blocks"], "halt": r["halt"]}
    if all(r["blocks"] == a.blocks for r in runs.values()):
        r0, rq = runs["R0"], runs["Q"]
        checks["1. Q and R0 (no request): no answer packet in any block"] = all(not pk for pk in r0["pkts"]) and all(not pk for pk in rq["pkts"])
        checks["1. R0: with LK_DUE forced the block's page differs from the quiet blocks' (the LK packet came out through the replayed load)"] = (
            r0["pages"][3] != rq["pages"][3])

        def one(r, b, seq, words):
            pk = r["pkts"][b]
            if len(pk) != 1 or not pk[0][1]:
                return False
            units = pk[0][0]
            got_seq, got_words = seqwords(units)
            return units[0] == SM.MBX_MAGIC and got_seq == seq and got_words[:len(words)] == words and r["due"][b] == 0

        def none_else(r, answer_blocks):
            return all(not r["pkts"][b] for b in range(a.blocks) if b not in answer_blocks)
        r1, r2, r3, r4, r5, r6, r7, r8 = (runs[n] for n in ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"))
        checks["1. R1: block 1's packet holds seq 1 and the 3 words asked, whole (check ok), DUE cleared; no other block has one"] = (
            one(r1, 1, 1, r1["info"][1]["words"]) and none_else(r1, {1}) and len(r1["info"][1]["words"]) == 3)
        checks["1. R2: 7 words"] = one(r2, 1, 2, r2["info"][1]["words"]) and len(r2["info"][1]["words"]) == 7 and none_else(r2, {1})
        checks["1. R3: 0 words: the seq alone"] = one(r3, 1, 3, []) and none_else(r3, {1})
        checks["1. R4: the low bits 0xF: 7 words at most"] = one(r4, 1, 4, r4["info"][1]["words"]) and len(r4["info"][1]["words"]) == 7 and none_else(r4, {1})
        checks["1. R5: the stack: DM(I7 + 0 ..) 7 words, as the runner holds them"] = one(r5, 1, 5, r5["info"][1]["words"]) and none_else(r5, {1})
        if r6["pkts"][1] and r6["pkts"][1][0][1]:
            seq6, w6 = seqwords(r6["pkts"][1][0][0])
            inf = r6["info"][1]
            numbers["R6 registers (PCSTKP PCSTK I6 I7 I12 LADDR CURLCNTR)"] = [hex(w) for w in w6]
            checks["1. R6: the registers: I6, I7, I12 are the hook's own, PCSTKP is the runner's PC stack depth and PCSTK its top, seq 6"] = (
                seq6 == 6 and w6[2] == (inf["i6"] or 0) and w6[3] == (inf["i7"] or 0) and w6[4] == (inf["i12"] or 0)
                and w6[0] == inf["pcstkp"] and (inf["pcstk"] is None or w6[1] == inf["pcstk"]))
        else:
            checks["1. R6: the registers answer is a whole packet"] = False
        checks["1. R7: served once (no packet in blocks 2, 3), again for the new word (block 4, seq 9, 2 words)"] = (
            one(r7, 1, 7, r7["info"][1]["words"]) and one(r7, 4, 9, r7["info"][4]["words"]) and none_else(r7, {1, 4}))
        checks["1. R8: with LK_DUE forced in block 3 the answer is still block 1's only, and block 3's page is R0's (the LK packet)"] = (
            one(r8, 1, 1, r8["info"][1]["words"]) and r8["pages"][3] == r0["pages"][3] and none_else(r8, {1}))
        rx, r9 = runs["RX"], runs["R9"]
        checks["1. RX: a receive packet decoded in block 1 (stale halves in its units past its words): no answer packet in any block"] = (
            all(not pk for pk in rx["pkts"]))
        checks["1. R9: the request served in block 1 with a receive packet decoded in the same block: block 1's packet holds seq 1 and "
               "the 3 words, whole, DUE cleared; no other block has one"] = (
            one(r9, 1, 1, r9["info"][1]["words"]) and none_else(r9, {1}))
        numbers["RX, R9 packets"] = {n: [(b, [hex(u) for u in pk[0][0][:4]]) for b, pk in enumerate(runs[n]["pkts"]) if pk]
                                     for n in ("RX", "R9")}
        lkruns = ("R0", "R8")
        same_pages = {n: [b for b in range(a.blocks) if runs[n]["pages"][b] != (r0 if n in lkruns and b == 3 else rq)["pages"][b] and not runs[n]["pkts"][b]]
                      for n in ("R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8")}
        checks["2. every block without an answer packet has Q's transmit page, bit for bit (the idle packets are unchanged), the LK-forced block R0's"] = (
            not any(same_pages.values()))
        diff = {n: sorted(x for x in rq["l1"] if rq["l1"][x] != runs[n]["l1"][x] and x not in own and x != FRESH.LK_DUE) for n in ("R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8")}
        mains = {n: [b for b in range(a.blocks) if runs[n]["mains"][b] != rq["mains"][b]] for n in diff}
        bufs = {n: [b for b in range(a.blocks) if runs[n]["bufs"][b] != rq["bufs"][b]] for n in diff}
        checks["3. every L1 state word but the mailbox's own and the packet buffer is Q's after the last block, in all nine runs"] = not any(diff.values())
        checks["3. the main mix and the track buffers of every block are Q's, bit for bit, in all nine runs"] = not any(mains.values()) and not any(bufs.values())
        seen = [x for r in runs.values() for x in r["seen"]]
        checks["4. the hook returns to the per-block call every time and gives back R8..R12, I0, I1, I4, I7; R4 is the displaced load's"] = (
            bool(seen) and all(x["stopped"] and not x["changed"] and x["R4"] == 0x268438 for x in seen))
        numbers.update({"state words differing outside the allowed": {n: [hex(x) for x in v[:8]] for n, v in diff.items()},
                        "blocks with a different main mix": mains, "blocks with different buffers": bufs,
                        "R0 vs others, blocks with other pages and no packet": same_pages, "hook calls": len(seen),
                        "hook calls that failed 4 (first 4)": [{**x, "R4": hex(x["R4"] or 0)} for x in seen
                                                               if not (x["stopped"] and not x["changed"] and x["R4"] == 0x268438)][:4],
                        "R1 words": [hex(w) for w in r1["info"][1]["words"]],
                        "R5 stack words": [hex(w) for w in r5["info"][1]["words"]],
                        "R6 hook registers": {k: hex(v or 0) for k, v in r6["info"][1].items() if k != "words"}})
    for c, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    bad = [c for c, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          f"PASS: the DSP peek answers what is asked, once, in an MBX packet, and changes nothing else ({a.blocks} blocks x {len(runs)} runs)", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
