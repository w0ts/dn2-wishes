"""The render scratch is nobody's memory (2026-12-19, with the sample voices' block path, dnfw.sampler.fastread).

dsp.MNM_RENDER_DM (L1, MNM_RENDER_BYTES) is written by the Monomachine voices, the sample voices' block path, the insert bus and
the post pass, each in its own turn. That holds only if no voice expects a word of it to last from one turn to the next. Here the
scratch is overwritten before and after every voice of ours (at every `R8 = EMUCLK;` of PERC, the sample machines and the
RIFT walk: the frame guard reads the clock on both sides of each voice), once with NaN and once with random numbers, and every
track's block must be bit for bit the one of the same run left alone.

Four words are the exception, by design: DPRO-DDRW's and DPRO-DENS's wave bank is built over many blocks, and its cursor stays
at the scratch's end (dnfw.mnm.core DG_AT, Layout.DG). They are not filled, and no voice may change them once the bank stands:
a sample voice whose buffer ran over them restarted the build and silenced both machines (found here, 2026-12-19; the kit "high
notes" has sample voices at the block path's top steps beside both).

The kits: one of RIFT's machines each (tracks 11..13), after sample voices (5..10: both readers, WERP, SLICE, GRID, REPITCH,
STRETCH) and five of the Monomachine's (0..4, all of them in turn), MACHINEDRUM on 14 and 15; the units a RIFT machine's room
takes out of the image play in kits without RIFT; and one kit with the clock fed, so that the guard leaves struck notes out and
owes them to later blocks.

    called by scripts/sharc_waverider_m5.py --steps scratch-1 .. scratch-4 (PARTS: every fourth kit each); SCRATCH_ONLY=NAME: the kits
    whose names start so
"""
from __future__ import annotations

import copy
import gc
import math
import os
import random
import struct

PARTS = ("scratch-1", "scratch-2", "scratch-3", "scratch-4")
BLOCKS, STRIKES = 12, (1, 7)
OWED_EXTRA = 300_000            # the owed-notes kit (clocked): cycles before our voices, every block, a heavier stock side, so
# its JUNCTION kit leaves a note out. 2.1 (2026-12-27, the 2.1.0 clearing on the sandbox, every check of the kit): at 0 and 60,000
# nothing is left out (2.1's faster voices); 120,000 leaves 3 out; 200,000 leaves 18 out, track 14 silent, all pass; 300,000 leaves
# 88 out with ten tracks silent and the sample voices were no longer bit-exact to their model. 2.2.0 (measured on the sandbox,
# 2026-12-28): at 300,000 the guard leaves the sample voices of tracks 9 and 10 out at their second strike (block 7: SKIPMASK
# 0x3e00, STRUCK 0x600): dnfw.perc.guard zeroes their buffers, or fades from the last sample when the voice ran the block
# before (v0.91); the model, which has no guard, plays them: those two (block, track) pairs were the only ones that differed
# (32 words each). The model is now held only where the guard ran the voice, and a block left out must stay finite and no
# louder than full scale; 300,000 so that the kit leaves sample voices out too
MN, SMP, RIFT, MD = range(0, 5), range(5, 11), range(11, 14), (14, 15)


def _sample_kit(SM, words) -> dict[int, tuple[int, dict]]:
    """track -> (type, its words): forward at the sample's own step (upstream's reader), an octave up, reversed, WERP, slices, GRID"""
    ty = SM.TYPE_OF
    return {5: (ty["ONESHOT"], words({SM.SAMP_REC: 1})), 6: (ty["ONESHOT"], words({SM.SAMP_REC: 2, SM.PLAY_REC: 0})),
            7: (ty["WERP"], words({SM.SAMP_REC: 4, SM.BARS_REC: 0, SM.SEG_REC: 20, SM.MODE_REC: 80})),
            8: (ty["SLICE"], words({SM.SAMP_REC: 4, SM.SLICE_REC: 6, SM.SLEN_REC: 2, SM.TUNE_REC: 72})),
            9: (ty["GRID"], words({SM.SAMP_REC: 4, SM.GRID_REC: 48, SM.SLICE_REC: 40})),
            10: (ty["REPITCH"], words({SM.SAMP_REC: 2, SM.BARS_REC: 13}))}


# the kit "high notes": the steps (frames a 96 kHz tick) its sample voices read BEAT at, a 12 kHz sample (0.125 at its own pitch):
# 10.92 (a step the 720-frame buffer took, its last frames on the cursor), 10.6 (near today's top, 10.69), 8.0
HIGH, BEAT_STEP, HIGH_TUNE = {5: 10.92, 6: 10.6, 9: 8.0}, 0.125, 84
TOP_REACH = 0xC00                                # the block path's buffer is written at least to here in that kit


def _frames(M5, sound, machines, mnm: tuple[str, ...], engine: str | None, strikes, high: bool = False):
    """B -> the block's frame; ENGINE plays on RIFT's tracks (an FX machine reads the track before it), its knobs at their heaviest"""
    import sharc_rift_step as S
    from dnfw.mnm import machines as MM
    from dnfw.perc import machines as PM
    from dnfw.rift import bench as RB
    from dnfw.rift import genie as GN
    from dnfw.rift.fascia import machines as FM
    from dnfw.sampler import machines as SM
    from dnfw.waverider import frame as FR
    pi = [k for k, n in enumerate(PM.NAMES) if n.startswith("PI-")]
    tracks = {t: (MM.TYPES[MM.NAMES.index(n)], M5.mnm_words(MM.NAMES.index(n))) for t, n in zip(MN, mnm)}
    tracks.update(_sample_kit(SM, M5.smp_words))
    if high:                                     # (the longest sample: no tap reaches its window's edge)
        tracks.update({t: (SM.TYPE_OF["ONESHOT"], M5.smp_words({SM.SAMP_REC: 4, SM.TUNE_REC: HIGH_TUNE})) for t in HIGH})
    tracks.update({t: (5, M5.perc_words(pi[t % len(pi)])) for t in MD})

    # (an FX machine plays the Monomachine voice of track 1: its SRC's first track is option 3. LIGATURE's dearest panel has S5B at
    # 0, which mutes it: at 64 it sounds, at the same cost)
    knobs = S.loud(engine, **({"SRC": RB.src_knob(3)} if GN.ENGINES[engine].fx else {"S5B": 64} if engine == "LIGATURE" else {})) if engine else []

    def frame(b: int) -> bytes:
        f = M5.base_frame(sound, machines, t0=tracks[0][0], overrides=tracks[0][1], trigger=False,
                          others={**{t: ty for t, (ty, _w) in tracks.items() if t},
                                  **{t: GN.ENGINES[engine].program.TYPE for t in RIFT if engine}})
        for t in range(16):
            f.put(0xA5A + 2 * t, t)              # the slot map: slot t plays track t (an FX machine finds its source by it)
        for t, (_ty, words) in tracks.items():
            for slot, w in words.items() if t else ():
                f.param(t, slot, w)
        for t in RIFT if engine else ():
            for w, ride in zip(RB.words(engine, knobs), RB.rides(engine)):
                f.param(t, FM.SLOTS[ride][1], w)
            f.header(FR.NOTE, t, RB.note_word(40.0 + 2 * t))
            f.put(52 + 2 * t, 127 << 8)
        for t, step in HIGH.items() if high else ():
            f.header(FR.NOTE, t, round((12 * math.log2(step / BEAT_STEP) + 60 - (HIGH_TUNE - 60)) * 256))
        for t in range(16) if b in strikes else ():
            f.trigger(t, S.NOTE_ON)
        return f.to_bytes()
    return frame


def _fills():
    """what the scratch gets: nothing, NaN, random numbers (of a sound's size: the model has no infinity, and the read-ahead of
    an FM machine's carrier loop multiplies the word after its last, whatever it holds, and drops the product)"""
    g = random.Random(2319)
    return {"alone": None, "nan": lambda: 0xFFFFFFFF, "random": lambda: struct.unpack("<I", struct.pack("<f", g.uniform(-2, 2)))[0]}


def _one(M5, init, frames, fill, infos, clocked: bool) -> dict:
    """a run; FILL() gives each of the scratch's words before and after every voice. CLOCKED: the clock moves with the cycles"""
    from dnfw.mnm import core as MC
    from dnfw.perc import guard as G
    from dnfw.rift import genie as GN
    from dnfw.rift import walk as W

    import sharc_rift_step as S
    m2, dsp = M5.m2, M5.dsp
    counts, undo = M5._count_memory()
    now, filled, ready, left, skipped = {"b": 0}, [0], set(), [], []
    lo, cursor = dsp.MNM_RENDER_DM, range(dsp.MNM_RENDER_DM + MC.DG_AT, dsp.MNM_RENDER_DM + MC.RENDER_BYTES, 4)
    last: dict[int, int] = {}                    # what the last fill left in each word
    cursors, top = set(), [0]                    # the cursor's values seen; the highest offset a voice wrote
    layouts = {k: GN.layout(k, i["areas"]) for k, i in infos.items()}

    def cycles(r) -> int:
        return int(getattr(r, "steps_n", 0) + S.MEM_SCALE * (4 * counts["L2"] + 10 * counts["DDR"]))

    def at_clock(r) -> None:
        if clocked:
            r.state.uregs[M5.fx.UREG_CODES["R8"]] = M5.fx.Const(((now["b"] + 1) * S.FRAME + OWED_EXTRA + cycles(r)) & 0xFFFFFFFF)
        was, counts["on"] = counts["on"], False          # (the test's own reads and writes cost the voices nothing)
        cursors.add(tuple(m2.word(r.state, a) for a in cursor))
        if fill:
            top[0] = max([top[0], *(a - lo for a, v in last.items() if (m2.word(r.state, a) or 0) != v)])
            for a in range(lo, lo + dsp.MNM_RENDER_BYTES, 4):
                if a not in cursor:
                    last[a] = fill()
                    m2.poke(r.state, a, last[a])
            filled[0] += 1
        counts["on"] = was

    def at_dispatch(_r) -> None:
        counts.update(L1=0, L2=0, DDR=0, on=clocked)

    def at_perc(r) -> None:
        if clocked:
            base = (now["b"] + 1) * S.FRAME
            m2.poke(r.state, G.MARK0, base & 0xFFFFFFFF)
            m2.poke(r.state, G.MARK, (base + OWED_EXTRA + cycles(r)) & 0xFFFFFFFF)

    def entry_of(engine):
        return lambda r: S._ready(m2, r.state, engine, layouts[engine], m2.word(r.state, W.T_WORD) or 0, ready)

    def frame_of(b: int) -> bytes:
        now["b"] = b
        return frames(b)
    own = {c for i in infos.values() for c in i["clocks"]}

    def at_own(r) -> None:                       # (a genie's own deadline: inside a voice, so the scratch stays as it is)
        if clocked:
            r.state.uregs[M5.fx.UREG_CODES["R8"]] = M5.fx.Const(((now["b"] + 1) * S.FRAME + OWED_EXTRA + cycles(r)) & 0xFFFFFFFF)
    end = max(M5._after_emuclk("rift"))

    def at_end(r) -> None:
        at_clock(r)
        left.append(m2.word(r.state, G.SKIPS) or 0)
        skipped.append(m2.word(r.state, G.SKIPMASK) or 0)     # (bit t: slot t left out this block; the idle packet clears it)
    hooks = {dsp.PERC_SW: at_perc, M5.m3.DISPATCH: at_dispatch, **{i["entry_sw"]: entry_of(k) for k, i in infos.items()},
             **dict.fromkeys(own, at_own), **dict.fromkeys(M5._voice_clock_sites(), at_clock), end: at_end}
    try:
        rr = M5.run_blocks(init, frame_of, BLOCKS, extra_hooks=hooks)
    finally:
        undo()
    st = rr.pop("state", None)
    spans = [(M5.SMP_L.state, 16 * M5.SP.STATE_STRIDE), (dsp.MD_STATE_DM, 16 * 1024),
             *((lay.state, 16 * GN.ENGINES[k].stride) for k, lay in layouts.items())]
    state = [m2.word(st.state, a + k) for a, n in spans for k in range(0, n, 4)] if rr["ok"] else []
    loud = {t for blk in rr["buffer_bits"] for t in range(16) if any((w or 0) & 0x7FFFFFFF for w in blk[t])}
    return {"ok": rr["ok"], "halt": rr.get("halt"), "bits": rr["buffer_bits"], "state": state, "filled": filled[0], "loud": loud,
            "left": left, "model": _smp_exact_run(rr, skipped), "out": _left_out(rr, skipped), "cursors": cursors,
            "top": top[0]}


def _smp_exact_run(rr, skipped) -> tuple[int, int, int]:
    """(sample voice blocks, output words, state words differing from the model) over the blocks the guard ran each voice
    (SKIPPED[b] bit t: slot t left out in block b, its buffer zeroed; the model has no guard)"""
    n = o = st = 0
    for b, blk in enumerate(rr.get("smp", [])):
        for t, v in blk.items():
            if b < len(skipped) and skipped[b] >> t & 1:
                continue
            n += 1
            o += v["out_mismatches"]
            st += v["state_mismatches"]
    return n, o, st


def _left_out(rr, skipped) -> list[tuple[int, int, bool]]:
    """(block, track, tame): each sample voice the guard left out, and whether its block is finite and within full scale
    (zeroed, or the fade from its last sample)"""
    out = []
    for b, blk in enumerate(rr.get("smp", [])):
        for t in blk:
            if b < len(skipped) and skipped[b] >> t & 1:
                bits = rr["buffer_bits"][b][t] if b < len(rr.get("buffer_bits", [])) else None
                out.append((b, t, bits is not None and all(((w or 0) >> 23 & 0xFF) < 0x7F for w in bits)))   # |x| < 1.0
    return out


KIT_GONE = ("PLAITS", "DRUM")              # the machines no kit with RIFT plays (their room was RIFT's until 2026-12-23)


def room_of(mnm: tuple[str, ...]) -> tuple[str, ...]:
    """the units a kit's image leaves out: every engine of the lamps that it does not play (the planner's: no one wants them);
    MACHINEDRUM plays too"""
    import sharc_rift_step as S
    from dnfw.waverider import syngenie as SG
    return tuple(n for n in S.MAKE_ROOM_BESIDE if SG.machine(n) not in mnm)


def kits() -> list[tuple[str, tuple[str, ...], str | None, bool, bool]]:
    """(name, the Monomachine machines, RIFT's machine or none, the clock fed, the sample voices at their top steps)"""
    import sharc_rift_step as S
    from dnfw.mnm import machines as MM
    from dnfw.waverider import loader as LD
    rift, gone = list(LD.RIFT_UNITS), [n for n in MM.NAMES if n in KIT_GONE]
    here = [n for n in MM.NAMES if n not in gone]
    turn = [tuple(here[(5 * k + j) % len(here)] for j in MN) for k in range(max(len(rift), -(-len(here) // 5)))]
    out = [(f"{e.lower()} beside {' '.join(turn[k])}", turn[k], e, False, False) for k, e in enumerate(rift)]
    out += [(f"no RIFT: {' '.join(turn[k])}", turn[k], None, False, False) for k in range(len(rift), len(turn))]
    out += [(f"no RIFT: {' '.join(gone)} first", tuple((gone + here)[:5]), None, False, False)] if gone else []
    dear = "JUNCTION" if "JUNCTION" in rift else rift[0]     # (the guard must run out of room: JUNCTION's cymbal asks for the most)
    out += [(f"owed notes, {dear.lower()}", turn[0], dear, True, False)]
    bank = ("DPRO-DDRW", "DPRO-DENS")
    out += [("high notes", (*bank, *[n for n in here if n not in bank][:3]), None, False, True)]
    played = {n for _k, m, *_ in out for n in m}
    if played != set(MM.NAMES):
        raise SystemExit(f"scratch step: no kit plays {sorted(set(MM.NAMES) - played)}")
    return out


def run(M5, snap, m2mach, m5img, sound, machines, part: str) -> dict:
    import sharc_rift_step as S
    from dnfw.mnm import core as MC
    only = os.environ.get("SCRATCH_ONLY", "")
    todo = [k for k in kits()[PARTS.index(part)::len(PARTS)] if k[0].startswith(only)]
    res: dict = {}
    for name, mnm, engine, clocked, high in todo:
        img, infos = m5img, {}
        if engine:
            stream, infos, _ret = S.build(m5img.stream, (engine,), room_of(mnm), engine == "FASCIA")
            img = copy.copy(m5img)
            img.stream, img.memory = stream, m5img.memory.__class__.from_stream(stream)
        S.memmap_objects(infos, room_of(mnm) if engine else ())   # (the recorder's objects as this image holds them)
        frames = _frames(M5, sound, machines, mnm, engine, STRIKES, high)
        got = {}
        for what, fill in _fills().items():
            got[what] = _one(M5, M5.init_on(snap, m2mach, img, warm=True), frames, fill, infos, clocked)
            gc.collect()
        a = got["alone"]
        # every track must sound in the run left alone, or its equality says nothing (an FX machine's source may be silent; with the
        # clock fed notes are left out)
        mute = sorted(set(range(16)) - a["loud"] - (set() if engine else set(RIFT)))
        checks = {"every run ends": all(g["ok"] for g in got.values()),
                  "the scratch was overwritten at every voice": all(got[w]["filled"] >= BLOCKS * 2 for w in ("nan", "random")),
                  "every block of every track the same": all(got[w]["bits"] == a["bits"] for w in ("nan", "random")),
                  "every voice's words the same": all(got[w]["state"] == a["state"] and a["state"] for w in ("nan", "random")),
                  "the wave bank's cursor never moved": all(len(g["cursors"]) == 1 for g in got.values()),
                  **({"the sample voices' buffer used to its end": TOP_REACH <= got["nan"]["top"] < MC.DG_AT} if high else {}),
                  "the sample voices bit-exact to their model": all(g["model"][0] and g["model"][1:] == (0, 0) for g in got.values()),
                  **({"notes were left out": a["left"][-1] > 0,
                      "a sample voice left out": bool(a["out"]),
                      "each sample voice left out finite and under full scale": all(z for _b, _t, z in a["out"])}
                     if clocked else {"every track sounds": not mute})}
        differ = {w: sorted({(b, t) for b, (x, y) in enumerate(zip(got[w]["bits"], a["bits"])) for t in range(16) if x[t] != y[t]})[:12]
                  for w in ("nan", "random")}
        res[name] = {"ok": all(checks.values()), "checks": checks, "differ": differ}
        print(f"    scratch {name}: {'ok' if res[name]['ok'] else 'FAIL'}; {got['nan']['filled']} fills, {a['model'][0]} sample voice blocks, "
              f"scratch written to {got['nan']['top']:#x}, left out {a['left'][-1:]}, silent tracks {mute}; failed: {[c for c, v in checks.items() if not v]}; "
              f"differing (block, track): {differ}; halts {[g['halt'] for g in got.values() if g['halt']]}", flush=True)
    good = sum(r["ok"] for r in res.values())
    print(f"    {part}: {len(todo)} kits, {len(res)} verdicts, {good} ok, {len(todo) - good} failed", flush=True)
    return {"ok": bool(todo) and good == len(todo) == len(res), "checks": {n: r["ok"] for n, r in res.items()}, "numbers": res}
