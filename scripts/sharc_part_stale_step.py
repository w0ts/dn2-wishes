"""PLAITS PART on a stale delay buffer (2026-12-08, plaitsfix): a young PART voice's first ~3,400 samples read words of
its big DDR buffer that no write has reached; Plaits' buffer is cleared, so they must read 0 (plaits_part._jit zeroes
each such word just before the half that reads it). On the unit those words are stale DDR with NaNs in them, and a
voice whose half's read window wrapped round the 8,192-word ring's end ran _moving's masked walk, which reads the
words themselves, on words _jit had flagged as all-unwritten and not zeroed: NaN out of AP4 / DEL, so the output guard
wiped the voice (the "PART still clips / sounds different / voices 6,7,8,15" report).

One PART note on a slot whose AP4 or DEL window wraps while the voice is young (slot 14: AP4, block ~15; slot 1: DEL,
block ~4), with the PLAITS big buffers zeroed and then filled with stale noise (every odd word NaN):
  - the output guard never wipes the voice (BLOWN_COUNT 0, no silent block after the start),
  - every block's output is bit-identical to the zeroed run's.

The SHARC runner's step "partstale" (sharc_waverider_m5, gate_sharc.GROUPS; blocking). Standalone:

    python scripts/sharc_part_stale_step.py --image STOCK.syx --digikit DIGIKIT [--blocks 18] [--slots 1,14]
"""
from __future__ import annotations

import argparse
import pathlib
import random
import struct
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))

import dsp_cost as DC  # noqa: E402

BLOCKS = 18
SLOTS = (1, 14)
TRIG_BLOCK = 1


def stale_words() -> list[int]:
    rnd = random.Random(1)
    fb = lambda x: struct.unpack("<I", struct.pack("<f", x))[0]  # noqa: E731
    return [0xFFFFFFFF if q & 1 else fb(rnd.uniform(-0.25, 0.25)) for q in range(4096)]


def one_run(R, warm, sound, machines, slot, blocks, stale):
    """PART's note on SLOT at block TRIG_BLOCK from the warm state WARM (stale noise poked into the PLAITS big
    buffers first when STALE)"""
    from dnfw.engines.plaits import plaits as PLT
    from dnfw.engines.plaits import plk
    from dnfw.mnm import machines as MM
    FR = R.FR
    k = MM.NAMES.index("PLAITS")
    ty = MM.TYPES[k]
    if stale:
        words = stale_words()
        for off in range(0, 16 * plk.BIG_STRIDE, 4):
            R.m2.poke(warm.state, plk.BIG_DDR + off, words[(off >> 2) & 4095])
    mw = R.mnm_words(k)
    s, w = DC.plaits_word(PLT.MODELS.index("PART"))
    mw[s] = w

    def fb(b):
        f = R.base_frame(sound, machines, t0=4, trigger=False)
        f.header(FR.MACHINE, slot, ty)
        for si, wi in mw.items():
            f.param(slot, si, wi)
        if b == TRIG_BLOCK:
            f.trigger(slot)
        return f.to_bytes()
    return R.run_blocks(warm, fb, blocks, extra_hooks={})


def run(R, snap, m2mach, m5img, sound, machines, slots=SLOTS, blocks=BLOCKS) -> dict:
    """the runner's step: {"ok", "checks", "numbers"} (sharc_waverider_m5.show prints the checks)"""
    from dnfw.perc import guard as G
    checks, numbers = {}, {}
    for slot in slots:
        outs, wipes, halts = {}, {}, []
        for stale in (False, True):
            warm = R.init_on(snap, m2mach, m5img, warm=True)
            rr = one_run(R, warm, sound, machines, slot, blocks, stale)
            if not rr["ok"]:
                halts.append((stale, rr.get("halt")))
                continue
            wipes[stale] = R.m2.word(rr["state"].state, G.BLOWN_COUNT) or 0
            outs[stale] = [tuple(rr["perc"][b].get(slot, {}).get("out", ())) for b in range(blocks)]
        numbers[f"slot {slot}"] = {"halts": halts, "wipes": wipes}
        checks[f"PART on slot {slot}: both runs complete"] = not halts and len(outs) == 2
        if len(outs) < 2:
            continue
        checks[f"PART on slot {slot}: no wipe, zeroed or stale buffers (the output guard's BLOWN_COUNT 0)"] = (
            wipes[False] == 0 and wipes[True] == 0)
        checks[f"PART on slot {slot}: no silent block after the start, stale buffers"] = all(
            any(outs[True][b]) for b in range(2, blocks))
        checks[f"PART on slot {slot}: stale buffers' output bit-identical to zeroed buffers'"] = outs[True] == outs[False]
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}


def main(argv=None) -> int:
    import sharc_waverider_m5 as R
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", type=pathlib.Path, required=True)
    ap.add_argument("--digikit", type=pathlib.Path, required=True)
    ap.add_argument("--blocks", type=int, default=BLOCKS)
    ap.add_argument("--slots", default=",".join(str(x) for x in SLOTS))
    a = ap.parse_args(argv)
    DC._install()
    dk = R.m1.Digikit(a.digikit)
    R.fx.bind(str(a.digikit / "tools"))
    R.m4.IMAGE = a.image
    stock = R.m1.dn2_section7(a.image)
    sound, machines = R.m4.init_sound(a.image)
    from dnfw.waverider import loader as LD
    img = R.Image(dk, LD.preloaded(R.dsp.section7(stock)))   # (2.0 stage 4) the wishes lamp's engines LIVE (dnfw.waverider.loader)
    R.OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=R.OUT) as tmp:
        snap, m2mach = R.snapshot_path(dk, stock, pathlib.Path(tmp))
        res = run(R, snap, m2mach, img, sound, machines, tuple(int(x) for x in a.slots.split(",")), a.blocks)
    R.show(res)
    print(("PASS" if res["ok"] else "FAIL") + ": sharc_part_stale_step")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
