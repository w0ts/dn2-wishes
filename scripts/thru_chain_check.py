# SPDX-License-Identifier: AGPL-3.0-or-later
"""(2.2) THRU in the whole DSP image (the SHARC runner on this tree's section 7, every lamp engine LIVE as
loader.preloaded leaves them, THRU's unit placed in L2 the same way, its walk entry patched as lamps.c patches a wide unit).

Track 0 plays WaveTone (a stock machine) from block 1; slot 1 is THRU (wide slot 64) on track 1, triggered with it, SRC T1.
Every block THRU's buffer is read where the walk takes it back, and every track's tap (TRK_BUF: the panned block after its
amp) at the block's end. Three runs:

  A  SRC T1, MIX 127, MONO OFF: from block 3 (the gain's ramp over) THRU's left and right are track 0's tap of the block
     BEFORE x its unity level (srcsel: a FLEX take's level), to 1e-6: THRU hears its source exactly one block (32 samples,
     0.67 ms at 48 kHz) late, measured on the image; track 1's own tap sounds (THRU's voice through track 1's filter,
     amp and pan); the lag of track 1's tap behind track 0's, by cross-correlation, is reported (one block plus the chain's)
  B  SRC OFF (the negative control): THRU's buffer and track 1's tap silent every block, track 0 as in A
  C  MONO ON: THRU's left is (L + R) / 2 of the same block before, its MASK bit clear

    python scripts/thru_chain_check.py --json OUT            (the bench container: selas, DT2_SYX, DNFW_DIGIKIT_SHARC)
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

BLOCKS = 14
THRU_SLOT, SRC_TRACK, WIDE_TYPE = 1, 0, 64
# the preloaded engine genies whose L2 place THRU's code may take (no track plays them): the smallest that holds it
LENDERS = ("DRONE", "JUNO-SYN", "TB303", "SOPHIE", "ANALOG2", "DRUM", "PLAITS")
TRK_BUF = 0x259F68                               # dnfw.srcsel TRK_BUF: track t's tap at + 0x100 t, its right at + 0x80


def _held_and_taken(LD, lou):
    """the preloaded image's L2 / L1 areas (as lou's held tuples) and every byte its units' code and areas take"""
    ks = LD.preload_units()
    needs = sorted(((k, nd) for k in ks for nd in lou.needs_of(LD.unit_areas(k)[0])), key=lambda x: -x[1].total)
    held: list = []
    for _k, nd in needs:
        held += lou.place_areas((nd,), [(p, p + b) for _j, p, b, _key in held], lou.blocks(), lou.grants_of(held))
    codes = [(p, p + lou.span(LD.unit_record(k)[3])) for k, p in LD.preload_places().items()]
    return held, codes + [(p, p + b) for _j, p, b, _key in held]


def placed_stream(stream: bytes, work: pathlib.Path) -> tuple[bytes, dict]:
    """STREAM (a preloaded image) with THRU's unit in L2 at a free place, its areas placed by lou's rule beside the
    preloaded ones, its const area in the DDR lamp pool (after the build's last unit: lampise.pack.place), area 0 zero,
    and its two walk patches -> (the stream, the places)"""
    import thru_genie_check as TC
    from dnfw.image import bootstream as BS
    from dnfw.lampise import pack as LP
    from dnfw.thru import genie as G
    from dnfw.thru import lamp as TL
    from dnfw.thru import words as W
    from dnfw.waverider import loader as LD
    from dnfw.waverider import lou, reloc
    rec, _src, _be, _offs = TL.record(TC.resolve_unit, work, LP.place(0))
    raw = struct.pack(f"<{len(rec)}I", *rec)
    n = rec[3]
    ars = G.areas(G.build({j: reloc.area_link(j) for j in range(3)}))
    held, taken = _held_and_taken(LD, lou)
    got = lou.place_areas(lou.needs_of(ars), taken, lou.blocks(), lou.grants_of(held))
    assert isinstance(got, list), f"THRU's areas find no room beside the preloaded genies: {got}"
    at = {j: p for j, p, _b, _key in got}
    at[1] = -(-(LP.place(0) + 4 * n + 0x100) // 64) * 64            # the const bytes: free DDR of the lamp pool
    code_at = lou.fit(taken + [(p, p + b) for _j, p, b, _k in got], lou.span(n), [*lou.blocks(), *LD.runner_spill()])
    if code_at is None:                          # (the runner's L2 is full of preloaded genies: an engine genie's place, its lamp
        fits = sorted((lou.span(LD.unit_record(j)[3]), name, j) for name in LENDERS   # taken away as the runner's "no
                      for j in [LD.unit_index(name)] if lou.span(LD.unit_record(j)[3]) >= lou.span(n))  # lamp" does,
        assert fits, "no engine genie's place holds THRU's code"   # as scripts/sharc_rift_step.py frees room for its units)
        _span, lender, k = fits[0]
        print(f"THRU's code ({lou.span(n)} B) takes {lender}'s place ({_span} B)", flush=True)
        stream = LD.unloaded(stream, [k])
        code_at = LD.preload_places()[k]
    out = reloc.place_record(raw, code_at, LD.UNIT_HDR, l2=True, area_at=[at[j] for j in range(3)])
    assert out is not None, "THRU's record does not place"
    extra = BS.block(code_at, out[4 * LD.UNIT_HDR:4 * (LD.UNIT_HDR + n)])
    extra += BS.block(at[0], bytes(ars[0].total())) + BS.block(at[1], W.const_bytes())
    for j in range(rec[4]):
        addr, mask, value = struct.unpack_from("<3I", out, 4 * (LD.UNIT_HDR + n + 3 * j))
        extra += BS.block(addr, struct.pack("<I", (LD.base_word(addr) & mask) | value))
    places = {"code": code_at, "entry_sw": 0xB80000 + (code_at - 0x20000000) // 2, **{f"area{j}": at[j] for j in at}}
    return BS.insert_before_final(stream, extra), places


def _frame(M, sound, machines, b: int, src: str, mono: bool) -> bytes:
    from dnfw.thru import words as W
    FR = M.FR
    f = M.base_frame(sound, machines, t0=1)
    for s in range(16):
        f.put(0xA5A + 2 * s, s)                      # each slot on its own track
    f.header(FR.MACHINE, THRU_SLOT, WIDE_TYPE)
    f.sound(THRU_SLOT, machines.get(1, {}))          # track 1's chain: WaveTone's sound (its filter, amp, pan)
    kn = {"SRC": W.middle(W.SRC_NAMES.index(src), len(W.SRC_NAMES)), "MIX": 127,
          "MONO": W.middle(int(mono), 2), "GAIN": W.KNOBS["GAIN"][2], "LAYR": W.KNOBS["LAYR"][2]}
    for name, (slot, _c, rest) in W.KNOBS.items():  # (the others, the CST knobs among them, at their rests)
        f.put(168 + 2 * slot + 146 * THRU_SLOT, kn.get(name, rest) << 8)
    f.header(FR.NOTE, THRU_SLOT, 0x3C00)
    if b == 1:
        for s in (SRC_TRACK, THRU_SLOT):
            f.trigger(s, masks=(34, 38))
    return f.to_bytes()


def run(M, dk, img, snap, m2mach, sound, machines, places: dict, src: str, mono: bool) -> dict:
    from dnfw.thru import words as W
    from dnfw.waverider import loader as LD
    m2 = M.m2
    rets = [sw for lab, sw in LD._label_sw("rift", M.dsp.RIFT_SW).items() if "_rret_" in lab]
    assert len(rets) == 1, rets
    cur: dict = {}

    def entered(r) -> None:
        if (m2.word(r.state, W.T_WORD) or 0) == THRU_SLOT:
            cur["entered"] = cur.get("entered", 0) + 1

    def back(r) -> None:
        if (m2.word(r.state, W.T_WORD) or 0) != THRU_SLOT or "out" in cur:
            return
        buf = m2.word(r.state, W.BUFFERS + 4 * THRU_SLOT) or 0
        cur["out"] = [m2.word(r.state, buf + 4 * k) or 0 for k in range(32)]
        cur["right"] = [m2.word(r.state, W.VC_BLOCKS + 128 * THRU_SLOT + 4 * k) or 0 for k in range(32)]
        cur["mask"] = m2.word(r.state, W.VC_MASK) or 0
    hooks = {places["entry_sw"]: entered, rets[0]: back}
    state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
    rows, halt = [], None
    for b in range(BLOCKS):
        cur.clear()
        res = M.run_blocks(state, lambda _b, b=b: _frame(M, sound, machines, b, src, mono), 1,
                           extra_hooks=hooks)
        if not res.get("ok"):
            halt = f"block {b}: {res.get('halt')}"
            break
        state = res["state"]
        taps = {t: [m2.word(state.state, TRK_BUF + 0x100 * t + 4 * k) or 0 for k in range(64)] for t in (SRC_TRACK, 1)}
        rows.append({"entered": cur.get("entered", 0), "out": cur.get("out"), "right": cur.get("right"),
                     "mask": cur.get("mask"), "taps": taps})
    return {"rows": rows, "halt": halt}


def _f(ws):
    import sharc_waverider_m5 as M
    return [M.V.bits_f32(w or 0) for w in ws]


def _close(a, b, rel=1e-6) -> bool:
    return all(abs(x - y) <= 1e-9 + rel * max(abs(y), 1e-3) for x, y in zip(a, b))


def _lag(a: list[float], b: list[float], most: int = 96) -> tuple[int, float]:
    """the lag (samples) by which B follows A best, and its normalised correlation"""
    import numpy as np
    x, y = np.asarray(a), np.asarray(b)
    best = (0, -2.0)
    for d in range(most + 1):
        u, v = x[:len(x) - d], y[d:]
        den = float(np.sqrt((u * u).sum() * (v * v).sum()))
        c = float((u * v).sum()) / den if den else 0.0
        if c > best[1]:
            best = (d, c)
    return best


def checks_of(runs: dict) -> tuple[dict, dict]:
    from dnfw import srcsel as S
    ck, nums = {}, {}
    for name in ("A", "B", "C"):
        r = runs[name]
        ck[f"{name}: every block returns"] = r["halt"] is None and len(r["rows"]) == BLOCKS
        ck[f"{name}: THRU's unit ran once every block"] = bool(r["rows"]) and all(row["entered"] == 1 for row in r["rows"])
        nums[f"{name} halt"], nums[f"{name} blocks run"] = r["halt"], len(r["rows"])
    if not all(ck.values()):
        return ck, nums
    a, b, c = (runs[k]["rows"] for k in ("A", "B", "C"))
    g = S.TAPS[SRC_TRACK][1]
    exact = [k for k in range(3, BLOCKS)
             if not (_close(_f(a[k]["out"]), [x * g for x in _f(a[k - 1]["taps"][SRC_TRACK][:32])])
                     and _close(_f(a[k]["right"]), [x * g for x in _f(a[k - 1]["taps"][SRC_TRACK][32:])]))]
    same = [k for k in range(3, BLOCKS)
            if _close(_f(a[k]["out"]), [x * g for x in _f(a[k]["taps"][SRC_TRACK][:32])])]
    src_sounds = [k for k in range(BLOCKS) if any(abs(x) > 1e-6 for x in _f(a[k]["taps"][SRC_TRACK][:32]))]
    ck["A: track 0 sounds (the source)"] = len(src_sounds) >= BLOCKS - 4
    ck["A: THRU = track 0's tap of the block before x its unity level, left and right, every block from 3"] = not exact
    ck["A: (and not the same block's: the delay is one block)"] = not same
    t1 = [k for k in range(3, BLOCKS) if any(abs(x) > 1e-6 for x in _f(a[k]["taps"][1][:32]))]
    ck["A: track 1's tap sounds (THRU through track 1's chain)"] = len(t1) >= BLOCKS - 5
    s0 = [x for k in range(BLOCKS) for x in _f(a[k]["taps"][SRC_TRACK][:32])]
    s1 = [x for k in range(BLOCKS) for x in _f(a[k]["taps"][1][:32])]
    thru = [x for k in range(BLOCKS) for x in _f(a[k]["out"])]
    nums["A lag of THRU's buffer behind track 0's tap (samples, correlation)"] = _lag(s0, thru)
    nums["A lag of track 1's tap behind track 0's tap (samples, correlation)"] = _lag(s0, s1)
    nums["A MASK bit 1 (a right path) by block"] = [bool(row["mask"] >> THRU_SLOT & 1) for row in a]
    ck["B (SRC OFF): THRU's buffer silent every block"] = all(not any(_f(row["out"])) for row in b)
    ck["B: track 1's tap silent every block"] = all(not any(abs(x) > 0 for x in _f(row["taps"][1])) for row in b)
    ck["B: track 0's tap as in A (THRU touches no other track)"] = all(
        rb["taps"][SRC_TRACK] == ra["taps"][SRC_TRACK] for ra, rb in zip(a, b))
    mono = [k for k in range(3, BLOCKS)
            if not _close(_f(c[k]["out"]), [(x + y) * 0.5 * g for x, y in zip(_f(c[k - 1]["taps"][SRC_TRACK][:32]),
                                                                                _f(c[k - 1]["taps"][SRC_TRACK][32:]))])]
    ck["C (MONO ON): THRU = (L + R) / 2 of the block before, every block from 3"] = not mono
    ck["C: its MASK bit clear every block"] = all(not row["mask"] >> THRU_SLOT & 1 for row in c)
    nums.update({"A differing blocks": exact, "A same-block matches": same, "C differing blocks": mono,
                 "places": runs["places"]})
    lag = nums["A lag of THRU's buffer behind track 0's tap (samples, correlation)"][0]
    ck["A: the measured lag of THRU's buffer is 32 samples (0.67 ms at 48 kHz)"] = lag == 32
    return ck, nums


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path, default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", "")))
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from dnfw.waverider import dsp
    from dnfw.waverider import loader as LD
    dk = M.m1.Digikit(a.digikit)
    M.fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    sound, machines = M.m4.init_sound(a.image)
    M.OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        stream, places = placed_stream(LD.preloaded(dsp.section7(stock)), pathlib.Path(tmp) / "unit")
        img = M.Image(dk, stream)
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        runs = {name: run(M, dk, img, snap, m2mach, sound, machines, places, src, mono)
                for name, src, mono in (("A", "T1", False), ("B", "OFF", False), ("C", "T1", True))}
    runs["places"] = {k: hex(v) for k, v in places.items() if isinstance(v, int)}
    ck, nums = checks_of(runs)
    for c, ok in ck.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    print("numbers: " + json.dumps(nums, default=str), flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": ck, "numbers": nums}, indent=1, default=str) + "\n")
    bad = [c for c, ok in ck.items() if not ok]
    print(("FAIL chain: " + "; ".join(bad)) if bad else "PASS chain", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
