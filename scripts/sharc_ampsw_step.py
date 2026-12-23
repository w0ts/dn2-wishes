"""AMP ON/OFF's bypass in Elektron's own DSP code (2026-11-20, the User; dnfw.waverider.ampsw, docs/design/ui/live-select.md):
the gate's `ampdsp` step, the SHARC runner on this tree's DSP image (dnfw.waverider.dsp.section7).

Voice slot 0 plays SOPHIE (a drum machine of ours) on track 0, slot 1 WaveTone on track 1, each slot on its own track
(the slot map), both triggered, both with an AMP and VOL far from unity (ATK 16, VOL 64: a gain of 0.25). The same
frames are run four times, only the ColdFire's word in the pool (ampsw.pool_off) differing:

  R0  0                       (no word: the build as it plays a project with no drum OFF)
  R1  MAGIC | bit 0           (track 0 OFF)
  R2  MAGIC | every bit but 0 (track 0 ON, every other track OFF)
  R3  0x0000ffff              (bits without the magic: nothing)

PASS when, every block:
  1. R1: slot 0's buffer at the end of VOL's loop is, bit for bit, its buffer as the AMP stage was called (unity: the
     AMP and VOL bypassed), and that block sounds; in R0 it is not (the control: AMP and VOL act there);
  2. R1: every other slot's buffer and stock's AMP level of slot 0 (its envelope moves on as stock's) == R0's;
  3. R2: slot 0's buffer == R0's (ON: stock's AMP and VOL bit for bit); slot 1 (WaveTone, a stock machine) == R0's
     too: a slot is bypassed only when it plays a drum machine itself (2026-12-04, R5);
  4. R3: every slot's buffer and the main mix == R0's;
  5. no run halts;
  6. R4 (2026-12-04, drum-idle: a voice of ours left playing under a new machine, heard with AMP OFF; _rest_run):
     a DRUM voice never hit is exactly silent; a held DRONE voice whose slot moves to DRUM or SOPHIE with no note
     stops at the change (only a fading offset after it, no sound) until its next hit; that hit is a fresh voice's,
     bit for bit; a short KICK sounds, finite (its decay to rest: test/test_drum_rest.py, the model).
  7. R5 (2026-12-04, the DN2's case; _stale_run): a released stock voice still routed to a track that became a drum
     with AMP OFF (the DN2's DRUM words, no note) is every block bit for bit as with no AMP OFF word: silent.

    DT2_SECTIONS=../sec112 python scripts/sharc_ampsw_step.py --image STOCK.syx [--json OUT] [--blocks N]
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

ROUTE_FRAME = 0xA5A                             # the frame's slot map: halfword s = slot s's track
VOL, ATK = 90, 81                               # frame indices (dnfw.waverider.frame RECORD_FIELDS)
AMP_LEVEL = 0x2547C8                            # slot 0's AMP level word (the negated level; scripts/sharc_matrix_env.py)
MAIN = (0x268438, 64)                           # the main mix after the block (scripts/sharc_stockout_step.py)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--image", type=pathlib.Path, default=pathlib.Path(os.environ.get("DT2_SYX", "")))
    p.add_argument("--digikit", type=pathlib.Path,
                   default=pathlib.Path(os.environ.get("DNFW_DIGIKIT_SHARC", HERE.parent.parent / "digikit-wt-sharcemu")))
    p.add_argument("--blocks", type=int, default=10)
    p.add_argument("--rest-blocks", type=int, default=REST_BLOCKS)
    p.add_argument("--json", default=None)
    a = p.parse_args()
    import sharc_waverider_m5 as M
    from sharc_f32 import sounds
    from dnfw.mnm import machines as MM
    from dnfw.waverider import ampsw as AS
    from dnfw.waverider import dsp
    FR, m2, V = M.FR, M.m2, M.V
    dk = M.m1.Digikit(a.digikit)
    M.fx.bind(str(a.digikit / "tools"))
    M.m4.IMAGE = a.image
    stock = M.m1.dn2_section7(a.image)
    from dnfw.waverider import loader as LD
    img = M.Image(dk, LD.preloaded(dsp.section7(stock)))   # (2.0 stage 4) the wishes lamp's engines LIVE (dnfw.waverider.loader)
    if "ampsw" not in dsp.objects():
        print("FAIL: this tree's DSP image has no ampsw.asm")
        return 1
    sound, machines = M.m4.init_sound(a.image)
    k = MM.NAMES.index("SOPHIE")
    drum_ty, drum_words = MM.TYPES[k], M.mnm_words(k)
    word_at = dsp.SMP_POOL_DDR + AS.pool_off()

    def frame(b):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s, ty, words in ((0, drum_ty, drum_words), (1, 1, machines.get(1, {}))):
            f.header(FR.MACHINE, s, ty)
            for i, w in words.items():
                f.param(s, i, w)
            f.param(s, VOL, 0x4000)
            f.param(s, ATK, 0x1000)
            f.header(FR.NOTE, s, 0x3C00)
            if b == 1:
                f.trigger(s, masks=(34, 38))
        return f.to_bytes()

    def run(word):
        init = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
        m2.poke(init.state, word_at, word)
        pre, post, lev = [], [], []
        cur = {}

        # (2026-11-21: "pre" was hooked at dsp.AMPSW_SW, the object's start, which is hook B's entry after VOL's loop:
        # it read the AMP's output, or DUMMY for a bypassed slot; now at hook A's site, stock's sw 0x1c99b4)
        def at_a(r):                           # hook A's site: every slot's buffer as the AMP stage will get it
            bufs = [m2.word(r.state, V.TRACK_BUFFERS + 4 * t) for t in range(16)]
            cur["pre"] = [[m2.word(r.state, bufs[t] + 4 * i) for i in range(M.BLOCK)] for t in range(16)]

        def at_b(r):                           # after hook B: every slot's buffer after VOL's loop
            bufs = [m2.word(r.state, V.TRACK_BUFFERS + 4 * t) for t in range(16)]
            cur["post"] = [[m2.word(r.state, bufs[t] + 4 * i) for i in range(M.BLOCK)] for t in range(16)]
            cur["lev"] = m2.word(r.state, AMP_LEVEL)
        state, mains, halt = init, [], None
        for b in range(a.blocks):
            cur.clear()
            res = M.run_blocks(state, lambda _b, b=b: frame(b), 1,
                               extra_hooks={AS.SITE_A_SW: at_a, AS.SITE_B_RESUME: at_b})
            if not res.get("ok") or "pre" not in cur or "post" not in cur:
                halt = f"block {b}: {res.get('halt') or 'a hook not reached'}"
                break
            state = res["state"]
            pre.append(cur["pre"])
            post.append(cur["post"])
            lev.append(cur["lev"])
            mains.append(tuple((m2.word(state.state, MAIN[0] + 4 * i) or 0) for i in range(MAIN[1])))
        return {"pre": pre, "post": post, "lev": lev, "main": mains, "halt": halt}

    checks, numbers = {}, {}
    with tempfile.TemporaryDirectory(dir=M.OUT) as tmp:
        snap, m2mach = M.snapshot_path(dk, stock, pathlib.Path(tmp))
        runs = {name: run(w) for name, w in (("R0", 0), ("R1", AS.MAGIC | 1), ("R2", AS.MAGIC | 0xFFFE),
                                             ("R3", 0xFFFF))}
        rest = _rest_run(a, M, MM, AS, dk, img, snap, m2mach, sound, machines, word_at)
        stale = _stale_run(M, AS, dk, img, snap, m2mach, sound, machines, word_at)
    checks.update(rest[0])
    numbers["R4"] = rest[1]
    checks.update(stale[0])
    numbers["R5"] = stale[1]
    for name, r in runs.items():
        checks[f"5. {name}: every block returns"] = r["halt"] is None
        numbers[name] = {"halt": r["halt"], "blocks": len(r["post"])}
    if all(r["halt"] is None for r in runs.values()):
        r0, r1, r2, r3 = (runs[n] for n in ("R0", "R1", "R2", "R3"))
        n = len(r0["post"])

        def f32s(ws):
            return [M.V.bits_f32(w or 0) for w in ws]
        bypass1 = [b for b in range(n) if r1["post"][b][0] != r1["pre"][b][0]]
        sound1 = [b for b in range(n) if sounds(r1["pre"][b][0])]
        acts0 = [b for b in range(n) if r0["post"][b][0] != r0["pre"][b][0]]
        checks["1. R1 (track 0 OFF): slot 0 leaves VOL's loop as it reached the AMP stage, bit for bit, every block"] = (
            not bypass1)
        checks["1. R1: slot 0 sounds there (not a silent pass)"] = len(sound1) >= n // 2
        checks["1. control R0: stock's AMP and VOL change slot 0 (bypass off)"] = len(acts0) >= n // 2
        others1 = [b for b in range(n) if r1["post"][b][1:] != r0["post"][b][1:]]
        checks["2. R1: every other slot's buffer == R0's, every block"] = not others1
        checks["2. R1: stock's AMP level of slot 0 moves on as R0's (its state as stock's)"] = r1["lev"] == r0["lev"]
        on2 = [b for b in range(n) if r2["post"][b][0] != r0["post"][b][0]]
        by2 = [b for b in range(n) if r2["post"][b][1] != r2["pre"][b][1]]
        checks["3. R2 (track 0 ON, the rest OFF): slot 0 == R0's, bit for bit, every block"] = not on2
        # 2026-12-04: slot 1 plays WaveTone, a stock machine: its track's bit no longer bypasses it (R5, the DN2's case)
        same2 = [b for b in range(n) if r2["post"][b][1] != r0["post"][b][1]]
        checks["3. R2: slot 1 (a stock machine; track 1 OFF) NOT bypassed: == R0's, bit for bit, every block"] = not same2
        checks["3. R2: (stock's AMP and VOL act on slot 1 there)"] = len(by2) >= n // 2
        same3 = [b for b in range(n) if r3["post"][b] != r0["post"][b] or r3["main"][b] != r0["main"][b]]
        checks["4. R3 (no magic): every slot and the main mix == R0's, every block"] = not same3
        numbers.update({"R1 slot 0 differing blocks": bypass1, "R1 sounding blocks": sound1, "R0 acting blocks": acts0,
                        "R1 others differing": others1, "R2 slot 0 differing": on2, "R2 slot 1 acted on": by2,
                        "R2 slot 1 differing from R0": same2,
                        "R3 differing": same3,
                        "slot 0 gain in R0, last block (post / pre peak)": _gain(f32s(r0["post"][-1][0]),
                                                                                 f32s(r0["pre"][-1][0]))})
    for c, ok in checks.items():
        print(("PASS " if ok else "FAIL ") + c, flush=True)
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps({"checks": checks, "numbers": numbers}, indent=1, default=str))
    bad = [c for c, ok in checks.items() if not ok]
    print(("FAIL: " + "; ".join(bad)) if bad else
          f"PASS: AMP OFF is unity bit for bit on its slot, ON and every other slot as stock ({a.blocks} blocks x 4 runs)",
          flush=True)
    return 1 if bad else 0


REST_BLOCKS = 48                                # R4's length (the short KICK's own decay and rest inside it)
# R5 (2026-12-04, the User's DN2, v1.0): track 2's sound after MACHINE SEL to DRUM, its frame words 25..99 as the DN2
# held them (the sound record's words at +0x14: DRUM at KICK's start, its filter, AMP and FX pages)
DN2_DRUM_WORDS = bytes.fromhex(
    "34000c00000010000600400051000600000019001e00640000004000010000002d007f004000390040000000100040004000000000000000"
    "000000004000400040004000400040004000000000000000000000007f000000400000000000400000004000000000007f00000000000000"
    "08007f0020006000180000000000000040006e000100010027003f0000000000000000000000")
STALE_BLOCKS, STALE_CH, STALE_AMP = 36, 6, 10   # R5: its length, the words' change, the AMP OFF word's arrival
STOCK_TYPE = 1                                  # R5: the stale voice's stock machine (WaveTone: the runner sounds it)
CHANGE_AT, HIT_AT = 4, 12                       # R4: the machine change with no note, the later hit
TAIL_SPREAD = 2.0 ** -10                        # R4: a block's max - min under this: no sound, an offset (-60 dB)


def _silent(ws) -> bool:
    """every word +0.0 or -0.0: exactly silent"""
    return all(((w or 0) & 0x7FFFFFFF) == 0 for w in ws)


def _stale_run(M, AS, dk, img, snap, m2mach, sound, machines, word_at):
    """R5 (2026-12-04, the User's DN2: a track moved to DRUM or SOPHIE with AMP OFF played a steady tone with no note).
    MACHINE SEL with no note leaves the voice slot that played the track's stock machine routed to the track, its type
    in the frame the stock one (a slot's type changes with a note). Slot 0, track 0: a stock voice (STOCK_TYPE) hit
    at block 1, its note-off at 3 (masks 36 and 40), its AMP release 0; from STALE_CH the track's words are the DN2's
    DRUM sound's (DN2_DRUM_WORDS, REL 0 kept); from STALE_AMP the ColdFire's word carries track 0's bit (the sound is
    a drum with AMP OFF), in one run, not in the control. Every block of the two == bit for bit: the stale stock
    voice keeps stock's AMP (silent after its release) -> (checks, numbers)"""
    m2, V, FR = M.m2, M.V, M.FR
    drum_words = {25 + i: int.from_bytes(DN2_DRUM_WORDS[2 * i:2 * i + 2], "big") for i in range(75)}
    drum_words = {i: w for i, w in drum_words.items() if i not in (93, 94)}
    own = machines.get(STOCK_TYPE, {})

    def frame(b):
        f = M.base_frame(sound, machines, t0=STOCK_TYPE, trigger=False)
        f.header(FR.MACHINE, 0, STOCK_TYPE)
        for i, w in {**(own if b < STALE_CH else drum_words), 85: 0}.items():
            f.param(0, i, w)
        if b == 1:
            f.trigger(0, masks=(34, 38))
        if b == 3:
            f.trigger(0, masks=(36, 40))
        return f.to_bytes()

    def run(bit):
        state, cur, outs, halt = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True), {}, [], None

        def at_b(r):
            at = m2.word(r.state, V.TRACK_BUFFERS)
            cur["post"] = [m2.word(r.state, at + 4 * i) for i in range(M.BLOCK)]
        for b in range(STALE_BLOCKS):
            if b == STALE_AMP and bit:
                m2.poke(state.state, word_at, AS.MAGIC | 1)
            cur.clear()
            res = M.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks={AS.SITE_B_RESUME: at_b})
            if not res.get("ok") or "post" not in cur:
                halt = f"block {b}: {res.get('halt') or 'the hook not reached'}"
                break
            state = res["state"]
            outs.append(cur["post"])
        return outs, halt
    off, h1 = run(True)
    ctl, h0 = run(False)
    checks = {"7. R5: every block returns": h0 is None and h1 is None}
    if h0 is None and h1 is None:
        loud = [b for b in range(STALE_AMP) if not _silent(ctl[b])]
        differ = [b for b in range(STALE_BLOCKS) if off[b] != ctl[b]]
        checks["7. R5: control: the stock voice sounds after its hit"] = any(b < STALE_CH for b in loud)
        checks["7. R5: control: exactly silent after its release (the two blocks before the AMP OFF word)"] = all(
            _silent(ctl[b]) for b in range(STALE_AMP - 2, STALE_AMP))
        checks["7. R5: a stale stock voice on a track that became a drum with AMP OFF (the DN2's DRUM words) keeps "
               "stock's AMP: every block == the control's, bit for bit (silent, no note)"] = not differ
        checks["7. R5: ... and silent to the end"] = all(_silent(off[b]) for b in range(STALE_AMP, STALE_BLOCKS))
        return checks, {"control sounding blocks": loud, "differing blocks": differ,
                        "R5 peak from the word": max(abs(V.bits_f32(w or 0)) for b in range(STALE_AMP, STALE_BLOCKS)
                                                     for w in off[b])}
    return checks, {"halt": [h1, h0]}


def _rest_run(a, M, MM, AS, dk, img, snap, m2mach, sound, machines, word_at):
    """R4 (2026-12-04, drum-idle: the User's DN2, a track moved from FM TONE to DRUM or SOPHIE with AMP OFF played a
    steady tone with no note: a voice of ours plays its last note's machine until its next note, and the slot's old
    voice went on under the new machine; dnfw.perc.program.type_moved). Every slot on its own track, AMP OFF on all
    of them (MAGIC | bits 2..6): slot 2 DRONE (a held note) from block 1, its type DRUM at CHANGE_AT with no note, a
    DRUM hit at HIT_AT; slot 3 DRONE, then SOPHIE at CHANGE_AT, no note; slot 4 DRUM never hit; slot 5 DRUM hit at
    HIT_AT (a fresh voice: slot 2's reference); slot 6 a short KICK (DCAY 0, HOLD 0) hit at block 1, left to its own
    decay (its 5 Hz DC filter's tail outlasts the run; test/test_drum_rest.py shows its rest). -> (checks, numbers)"""
    m2, V, FR = M.m2, M.V, M.FR
    kd, ks, kr = (MM.NAMES.index(n) for n in ("DRUM", "SOPHIE", "DRONE"))
    D, S, R = ((MM.TYPES[k], M.mnm_words(k)) for k in (kd, ks, kr))
    from dnfw.engines.drum import drum as DR
    short = list(DR.DEFAULTS)
    short[DR.PNAMES.index("DCAY")] = 0
    K = (MM.TYPES[kd], M.mnm_words(kd, short))
    # slot -> (machine before CHANGE_AT, after it, the blocks it is hit in)
    plan = {2: (R, D, (1, HIT_AT)), 3: (R, S, (1,)), 4: (D, D, ()), 5: (D, D, (HIT_AT,)), 6: (K, K, (1,))}

    def frame(b):
        f = M.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s, (m0, m1, hits) in plan.items():
            ty, words = m0 if b < CHANGE_AT else m1
            f.header(FR.MACHINE, s, ty)
            for i, w in words.items():
                f.param(s, i, w)
            f.header(FR.NOTE, s, 0x3C00)
            if b in hits:
                f.trigger(s, masks=(34, 38))
        return f.to_bytes()

    state = M.init_on(snap, m2mach, M.Image(dk, img.stream), warm=True)
    m2.poke(state.state, word_at, AS.MAGIC | sum(1 << s for s in plan))
    post, cur, halt = [], {}, None

    def at_b(r):
        bufs = [m2.word(r.state, V.TRACK_BUFFERS + 4 * t) for t in range(16)]
        cur["post"] = [[m2.word(r.state, bufs[t] + 4 * i) or 0 for i in range(M.BLOCK)] for t in range(16)]
    for b in range(a.rest_blocks):
        cur.clear()
        res = M.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks={AS.SITE_B_RESUME: at_b})
        if not res.get("ok") or "post" not in cur:
            halt = f"block {b}: {res.get('halt') or 'hook B not reached'}"
            break
        state = res["state"]
        post.append(cur["post"])
    checks = {"6. R4: every block returns": halt is None}
    if halt is not None:
        return checks, {"halt": halt}
    n = len(post)

    def peaks(s):
        return [round(max(abs(V.bits_f32(w)) for w in post[b][s]), 7) for b in range(n)]
    loud = {s: [b for b in range(n) if not _silent(post[b][s])] for s in plan}
    f = {s: [[V.bits_f32(w) for w in post[b][s]] for b in range(n)] for s in plan}

    def tail_only(s, b0, b1):
        """blocks B0..B1-1 of slot S: no sound but a fading offset (measured 2026-12-04: the voice's stream after its
        rest, a DC that falls ~5 % a block and is cleared by the next note): each block's spread (max - min) under
        TAIL_SPREAD and its peak not above the block before's. -> the blocks that fail"""
        bad = []
        for b in range(b0, b1):
            x = f[s][b]
            pk, prev = max(abs(v) for v in x), max(abs(v) for v in f[s][b - 1])
            if max(x) - min(x) >= TAIL_SPREAD or pk > prev:
                bad.append(b)
        return bad
    checks["6a. R4: a DRUM voice never hit (AMP OFF) is exactly silent, every block"] = not loud[4]
    checks["6b. R4: control: the DRONE voices sound before the change"] = all(
        b in loud[s] for s in (2, 3) for b in range(2, CHANGE_AT))
    tail2, tail3 = tail_only(2, CHANGE_AT + 1, HIT_AT), tail_only(3, CHANGE_AT + 1, n)
    checks["6b. R4: DRONE -> DRUM with no note (AMP OFF): the old voice stops at the change (a fading offset only) "
           "until its next hit"] = not tail2
    checks["6b. R4: DRONE -> SOPHIE with no note (AMP OFF): the old voice stops at the change (a fading offset only)"] = (
        not tail3)
    # the hit's first sound is in the block after its trig (a fresh voice: silent in the trig's block)
    same = [b for b in range(HIT_AT + 1, n) if post[b][2] != post[b][5]]
    checks["6c. R4: the DRUM hit after the change == a fresh voice's hit, bit for bit, from its first sound"] = (
        not same and _silent(post[HIT_AT][5]))
    checks["6c. R4: that hit sounds"] = any(b in loud[5] for b in range(HIT_AT, n))
    finite = all(abs(v) < 4.0 for b in range(n) for v in f[6][b])
    checks["6d. R4: a short KICK (AMP OFF) sounds from its hit, finite and under 4.0 (its own decay to rest: "
           "test/test_drum_rest.py)"] = bool(loud[6]) and 1 <= loud[6][0] <= 3 and finite
    return checks, {"sounding blocks": loud, "tail blocks failing (slot 2, 3)": [tail2, tail3],
                    "slot 2 hit differing blocks": same, "peaks": {s: peaks(s) for s in plan}}


def _gain(post, pre) -> float | None:
    a, b = max(abs(x) for x in post), max(abs(x) for x in pre)
    return round(a / b, 6) if b else None


if __name__ == "__main__":
    raise SystemExit(main())
