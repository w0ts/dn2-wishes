"""The 2.0 load probe's gate and main (dnfw.waverider.ldprobe) in the SHARC runner on this tree's DSP image (probes 3 and 4, 2026-12-12).

Probe 2 stopped the DSP on the DN2 at main's first calls: m_copy had lost its store and its count to a comment (an endless
read through memory), and nothing ran main before the unit did. This runs it: the payload poked where the tables put it
(ldprobe.pay_ddr), then the Mac's requests poked in the pool cell as the debug monitor sends them (in the hook of the block
named, as scripts/sharc_mbx_step.py does), one block each:

  block 0      the payload arrives                                  ST 1 (copied), no call
  blocks 1, 2  nothing asked                                        no call
  blocks 3..7  GO_STEP, a new seq each                              5 calls: step 1, 2 (L1), 3 (L2), 4 (L2 sled), then
                                                                    waiting (step 4 stays: GO_STEP is not GO_DDR)
  block 8      GO_STEP with block 7's seq again                     no call (a request is one call)
  blocks 9..12 nothing asked                                        no call; a page goes out (block 11: the gate's 12th
                                                                    block; with a request in the same block the answer goes
                                                                    first and the page waits, as on the unit)
  (GO_DDR is not run here: the runner maps no code in DDR; step 4's DDR test is the unit's alone)

PASS when every block returns to the per-block call (no halt, the hook stops where it should), CALLS and ST are as above, RES
has LDP1 and the steps above, the probe's pages go out (an MBX packet tagged OUT_TAG in some block), and RES's rows hold what
this image runs (judge_rows: L1 the stub, L2 the routine, DDR 0; the runner does not count EMUCLK, so timed words are
0), and each place runs as often as main calls it (its entry's hits, and the L2 sled's RTS's). Probe 3's rows
stayed 0 on the DN2 and here alike: main's `CALL (M14, I12)` was, as selas writes it, a JUMP (LA), which pops the PC stack,
so each place's RTS came back two levels up, past the stores (probe 4: direct CALLs; ldprobe.check_branches refuses the
form). The runner does not decode SYNC: each is skipped (nothing to drain without caches).

    DT2_SECTIONS=../sec112 python scripts/sharc_ldprobe_step.py --image STOCK.syx [--json OUT]
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import pathlib
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

ROUTE_FRAME = 0xA5A
BLOCKS = 13


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from dnfw.sampler import machines as SM
    from dnfw.waverider import dsp, ldprobe as L, mbx
    FR, m2 = M.FR, M.m2
    dk = M.m1.Digikit(a.digikit)
    M.fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    # The runner decodes code from the boot stream's memory only (sharc_core decode_at: the loaded image, not what the run
    # wrote), so code the gate copies at run time would be an "external call" there. For the runner only, the stream also
    # loads main at X_DM (the bytes the gate copies, so its sums still hold), the stub at L1_DEST (what step 1 writes
    # first) and the routine over the stub at L2_DEST. What runs at a place is then that image's, whatever main writes:
    # L1's a, b, c are STUB_K here (the stub runs), L2's are EXPECT (the routine runs, and step 3 runs the L2 sled). The
    # unit's b and c are its caches' answer; here the rows check that every call comes back and stores its words.
    from dnfw.image import bootstream as BS
    extra = (BS.block(dsp.dm_to_load(L.X_DM), L.main_image() + bytes(4 * L.TAIL_WORDS))
             + BS.block(dsp.dm_to_load(L.L1_DEST), L._line("ldstub"))
             + BS.block(L.L2_DEST, L._line("ldroutine")))
    img = M.Image(dk, BS.insert_before_final(dsp.section7(stock), extra))
    sound, machines = M.m4.init_sound(a.image)
    cell = mbx.pool_ddr()
    pay = L._words(L.payload())
    TX_PAGES = (SM.TDM_TX, SM.TDM_TX + 0x800)
    go = {3: (0x21, L.GO_STEP), 4: (0x22, L.GO_STEP), 5: (0x23, L.GO_STEP), 6: (0x24, L.GO_STEP), 7: (0x25, L.GO_STEP),
          8: (0x25, L.GO_STEP)}
    want_calls = [0, 0, 0, 1, 2, 3, 4, 5, 5, 5, 5, 5, 5]
    want_steps = [0, 0, 0, 1, 2, 3, 4, 4, 4, 4, 4, 4, 4]
    want_st = [1, 1, 1, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5]
    cur = {"b": 0, "seen": [], "hits": []}
    places = {"L1 stub": L.L1_DEST // 2, "L2 routine": L.l2_sw(L.L2_DEST),
              "L2 sled RTS": L.l2_sw(L.L2_SLED) + 3 * L.SLED_NOPS}
    # main's calls of each place, block by block: step 1 (block 4) L1 six times (a, b, cold, 3 warm), step 2 (block 5) L2 six
    # times, step 3 (block 6) the L2 sled twice (cold, warm); nothing else
    want_hits = [{"L1 stub": 6 if b == 4 else 0, "L2 routine": 6 if b == 5 else 0, "L2 sled RTS": 2 if b == 6 else 0}
                 for b in range(13)]

    def syncs() -> dict[int, int]:
        """the runner does not decode SYNC (a write-buffer drain, nothing to model without caches): skipped, pc -> the next"""
        out = {}
        for name in ("ldboot", "ldmain"):
            d = json.loads((L.SHARC / f"{name}.json").read_text())
            base = int(d["load_sw"], 0) if isinstance(d["load_sw"], str) else d["load_sw"]
            offs = d["instruction_offsets"]
            src = [x.strip() for x in (L.SHARC / f"{name}.asm").read_text().splitlines() if x.startswith("      ") and x.strip()]
            assert len(src) == len(offs)
            for i, t in enumerate(src):
                if t == "SYNC;":
                    out[base + offs[i] // 2] = base + offs[i + 1] // 2
        return out
    skip = syncs()

    def frame(b):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s in (0, 1):
            f.header(FR.MACHINE, s, 1)
            for i, w in machines.get(1, {}).items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3C00)
        return f.to_bytes()

    def at_emark(r):
        b = cur["b"]
        if b == 0:
            for k, w in enumerate(pay):
                m2.poke(r.state, L.pay_ddr() + 4 * k, w)
        if b in go:
            seq, addr = go[b]
            m2.poke(r.state, cell, seq << 16 | 1)
            m2.poke(r.state, cell + 4, addr)
        cur.setdefault("m", {n: M.m2.word_reg(r, n) for n in ("M6", "M14", "PCSTKP")})
        cur.setdefault("stack", [hex(x) for x in r.state.call_stack][-40:])
        # main's indirect call is CALL (M14, I12): M14 = 1 by the C run time's fixed registers, as on the unit
        sub = r.fresh_call(dsp.EMARK_SW, return_address=0x1C9FBC, regs={"M14": 1})
        fix = M.fx.Fixups()
        fix.skips.update(skip)
        fix.last = collections.deque()                       # every pc of the block: the places' entries are counted
        res = M.fx.run(sub, 20_000_000, fix, stop_at=[0x1C9FBC])
        cur["hits"].append({n: sum(1 for x in fix.last if x == pc) for n, pc in places.items()})
        cur["seen"].append(res[0] == "stop")
        if os.environ.get("LDSTEP_TRACE") and b == int(os.environ["LDSTEP_TRACE"]):
            cur["trace"] = [x for x in fix.last if 0x137C00 <= x < 0x138200 or 0x200E9000 // 2 <= x]
        if res[0] != "stop" and "why" not in cur:                 # the first hook that did not come back: where it was
            at = res[1].pc_sw if res[0] == "halt" else res[1]
            cur["why"] = {"block": b, "how": res[0], "pc": hex(at), "steps": res[2],
                          "reason": str(getattr(res[1], "reason", "")), "last": [hex(x) for x in list(fix.last)[-24:]]}
        r.state.overlay = sub.state.overlay

    def tagged(st):
        for pg in TX_PAGES:
            w14 = m2.word(st, pg + 4 * 14) or 0
            w15 = m2.word(st, pg + 4 * 15) or 0
            if (w14 >> 24) == SM.TDM_TAG and ((w14 >> 8) & 0xFFFF) == SM.MBX_MAGIC and ((w15 >> 8) & 0xF000) == L.OUT_TAG:
                return True
        return False

    rows, halt = [], None
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        m2.poke(state.state, dsp.TWIN_FLAG_DM, dsp.TWIN_MAGIC)
        for b in range(BLOCKS):
            cur["b"] = b
            res = M.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks={M.m4.UNPACK: at_emark})
            if not res.get("ok"):
                halt = f"block {b}: {res.get('halt')}"
                break
            state = res["state"]
            st = state.state
            word = lambda x: (m2.word(st, x) or 0) & 0xFFFFFFFF                         # noqa: E731
            rows.append({"st": word(L.ST), "calls": word(L.CALLS), "step": word(L.RES["step"]), "page": tagged(st),
                         "due": word(SM.MBX_DUE), "cnt": word(L.CNT), "u0": hex(word(SM.MBX_UNITS))})
        res_words = [(m2.word(state.state, L.RES_DM + 4 * k) or 0) & 0xFFFFFFFF for k in range(48)] if rows else []
    checks = {"every block returns, the hook stops at the per-block call every time": (
        halt is None and len(rows) == BLOCKS and len(cur["seen"]) >= BLOCKS and all(cur["seen"]))}
    if checks[next(iter(checks))]:
        checks["main's calls: none before a go, one a new request, none for a repeated seq or after done"] = (
            [r["calls"] for r in rows] == want_calls)
        checks["ST: 1 after the copy, 5 while running"] = [r["st"] for r in rows] == want_st
        checks["RES: LDP1; steps 1..4 one a call, then step 4 waits (GO_STEP is not GO_DDR)"] = (
            res_words[1] == L.LDP1 and [r["step"] for r in rows] == want_steps)
        checks["the probe's pages go out (an MBX packet tagged OUT_TAG)"] = any(r["page"] for r in rows)
        checks.update(judge_rows(L, res_words))
        checks["the places run as called: L1 6x (block 4), L2 6x (block 5), the L2 sled 2x (block 6), nothing else"] = (
            cur["hits"] == want_hits)
    numbers = {"place hits per block": cur["hits"], "rows": rows, "halt": halt, "M6 M14 in the runner's state": cur.get("m"), "first hook that did not return": cur.get("why"), "RES": [hex(x) for x in res_words],
               "DDR a b c": [hex(x) for x in res_words[36:39]], "sleds": res_words[44:48]}
    for c, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    print(json.dumps(numbers["rows"]), "M6 M14:", numbers["M6 M14 in the runner's state"], flush=True)
    print("RES", numbers["RES"], flush=True)
    print("place hits per block:", json.dumps(cur["hits"]), flush=True)
    if cur.get("why"):
        print("first hook that did not return:", json.dumps(cur["why"]), flush=True)
    print("call stack at the hook:", len(cur.get("stack", [])), cur.get("stack"), flush=True)
    if cur.get("trace"):
        print("TRACE", " ".join(hex(x) for x in cur["trace"]), flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    bad = [c for c, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          f"PASS: the probe's gate calls main once a request and main runs every step ({BLOCKS} blocks)", flush=True)
    return 1 if bad else 0


def judge_rows(L, res) -> dict[str, bool]:
    """RES's rows as this step's image runs them (see the image note in main()): L1 the stub, L2 the routine. The runner
    does not count EMUCLK (sharc_core: a register nothing writes), so every timed word is 0 here; that the sled ran is
    judged by its RTS's hits instead. DDR's rows and sled stay 0 (step 4 waits for GO_DDR)."""
    l1, l2, ddr = res[20:28], res[28:36], res[36:44]
    return {
        "RES L1 (20..22): a, b, c = STUB_K (the stub runs), timed words 0 (no EMUCLK here)": (
            l1[:3] == [L.STUB_K] * 3 and not any(l1[3:])),
        "RES L2 (28..30): a, b, c = EXPECT (the routine runs), timed words 0 (no EMUCLK here)": (
            l2[:3] == [L.EXPECT] * 3 and not any(l2[3:])),
        "RES DDR, the sleds, 3..19: 0": not any(ddr) and not any(res[44:48]) and not any(res[3:20]),
    }


if __name__ == "__main__":
    raise SystemExit(main())
