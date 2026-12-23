"""The SHARC runner's A2 filter machines step (dnfw.engines.analog2.filters, filter types 7..11): real blocks of the build
(sw 0x1c2712 and the chain), tracks 1..3 PERC voices retriggered, each on one of the filter machines
(FREQ, RES, MODE, the envelope and key tracking set in the frame's sound fields; FRQ2 RES2 MOD2, the second filter's
places until 2026-12-20, set too: one filter since, read by neither the model nor the DSP);
at the pass's entry (dnfw.waverider.dsp.A2F_SW) the pass's run-mode model (dnfw.engines.analog2.filters.live.run) runs on
the DSP's own memory, and at PING's entry (where the pass hands on) every word the model wrote must be
the DSP's, bit for bit (the slot buffers and the pass's state; its scratch words may differ).

1. Three tracks on SVF, DIOD and MS20 (track 3 switched to LADR at block 12, track 1 to OTA at 20),
   the cutoffs and modes moved: bit for bit every block; the filters change the sound.
2. Every track on a stock filter: the buffers at PING's entry are the buffers at the pass's entry.
3. The pass's cost per block (instructions between the two entries).
"""

from __future__ import annotations

from dnfw.engines.analog2.filters import live as AL
from dnfw.engines.analog2.filters import program as AP
from dnfw.perc.dsl import Mem
from dnfw.waverider import dsp
from dnfw.waverider import frame as FR
import sharc_f32 as F32

# frame sound indices (dnfw.waverider.frame.RECORD_FIELDS)
I_MODE, I_FREQ, I_RES, I_DEPTH, I_MOD2, I_ATK, I_DEC, I_FRQ2, I_RES2, I_KEYT = 66, 67, 68, 69, 70, 71, 72, 73, 74, 79


def _sound(cut, res, mode, frq2, res2, mod2, atk=10, dec=60, depth=96, keyt=0) -> dict[int, int]:
    """0..127 knobs -> the frame's 16-bit words (0x7f00 = 1.0 for 't', 0x8000 = 1.0 for 'u')"""
    t = lambda k: (k * 0x7F00) // 127
    u = lambda k: (k * 0x8000) // 128
    return {I_MODE: t(mode * 25 + 12), I_FREQ: u(cut), I_RES: u(res), I_DEPTH: u(depth),
            I_MOD2: t(mod2 * 25 + 12), I_ATK: t(atk), I_DEC: t(dec), I_FRQ2: t(frq2), I_RES2: t(res2),
            I_KEYT: keyt * 200}


def run(M5, snap, m2mach, m5img, sound, machines) -> dict:
    m2 = M5.m2
    checks, numbers = {}, {}

    def setup(b):
        """track -> (filter type, its sound) at block b"""
        out = {0: (7, _sound(70 if b < 16 else 40, 100, 1, 90, 30, 3))}           # SVF LP24, filter 2 HP
        out[1] = (10 if b < 20 else 9, _sound(55, 120, 0, 100, 60, 2, depth=110))   # DIOD, then OTA
        out[2] = (11 if b < 12 else 8, _sound(80, 127, 4, 50, 110, 0, keyt=64))    # MS20 NOTCH, then LADR
        return out

    def frames(b, on=True):
        f = M5.base_frame(sound, machines, overrides=M5.perc_words(1), trigger=b % 8 == 1,
                          others={1: 5, 2: 5}, trigger_others=True)
        if on:
            for t, (typ, snd) in setup(b).items():
                f.header(FR.FILTER, t, typ)
                for k, v in snd.items():
                    f.param(t, k, v)
        return f.to_bytes()

    def blocks(n, on=True, image=None):
        caps, cur = [], {}

        def at_a2f(r):
            cur.clear()
            mem = Mem(read=lambda a, r=r: m2.word(r.state, a) or 0)
            p = AL.run(mem)
            cur["want"] = dict(mem.w) if hasattr(mem, "w") else dict(mem.__dict__.get("m", {}))
            cur["steps"] = p.steps
            cur["ptr"] = [m2.word(r.state, AP.BUFFERS + 4 * s) or 0 for s in range(16)]
            cur["in"] = [[m2.word(r.state, cur["ptr"][s] + 4 * j) or 0 for j in range(32)] for s in range(16)]

        def at_ping(r):
            want = cur.get("want", {})
            scratch = range(AP.SCRATCH, AP.TABLES)
            bad = [a for a, v in want.items() if a not in scratch and (m2.word(r.state, a) or 0) != v]
            cur["bad"] = bad
            cur["out"] = [[m2.word(r.state, cur["ptr"][s] + 4 * j) or 0 for j in range(32)] for s in range(16)]
            caps.append(dict(cur))

        state = M5.init_on(snap, m2mach, image or m5img, warm=True)
        info = []
        for b in range(n):
            out = M5.run_blocks(state, lambda _b, b=b: frames(b, on), 1,
                                extra_hooks={dsp.A2F_SW: at_a2f, dsp.PING_SW: at_ping})
            if not out.get("ok"):
                return caps, {"halt": out.get("halt"), "block": b}
            info.append(out["instructions"])
            state = out["state"]
        return caps, {"instructions": info}

    caps, info = blocks(28)
    exact = bool(caps) and all(not c.get("bad") for c in caps)
    changed = sum(1 for c in caps for s in range(16) for j in range(32) if c["out"][s][j] != c["in"][s][j])
    checks["filter machines: every word the pass wrote is dnfw.engines.analog2.filters.live's, bit for bit (28 blocks: SVF, "
           "DIOD -> OTA, MS20 -> LADR, cutoffs and modes moved, trigs)"] = exact
    checks["filter machines: they change the sound (not a pass-through)"] = changed > 500
    # 2026-11-10: ONE_VOICE (dnfw.engines.analog2.filters.program): a block filters one voice, the newest note's; the others pass dry
    # 2026-11-11 (perf): ONE_VOICE off: every slot that sounds on a filter machine is filtered (a silent input and
    # zero states are skipped, dnfw.engines.analog2.filters.program._quiet). 2026-11-12: slots 0..2 carry the filter types; the other
    # slots read their own (0, stock) since the pass reads each slot's frame data, not its track's (the route words
    # are 0 here, so every slot "plays track 0": until then they all took slot 0's SVF and were filtered too)
    def _sounds(c, s):
        return F32.sounds(c["in"][s])
    checks["filter machines: " + ("at most one voice is filtered in a block, and one is (ONE_VOICE: the newest note's)"
                                 if AP.ONE_VOICE else "every sounding voice of the three slots is filtered, no other slot")] = (
        bool(caps) and all((sum(1 for s in range(16) if c["out"][s] != c["in"][s]) == 1 if AP.ONE_VOICE
                            else all((c["out"][s] != c["in"][s]) == (s < 3 and _sounds(c, s)) for s in range(16)))
                           or (b < 2) for b, c in enumerate(caps)))
    checks["filter machines: every slot's input and output finite (no NaN, no infinity), every block"] = (
        bool(caps) and all(F32.finite(c["in"][s]) and F32.finite(c["out"][s]) for c in caps for s in range(16)))
    nfil = [sum(1 for s in range(16) if c["out"][s] != c["in"][s]) for c in caps]
    numbers["filter machines: slots filtered a block (min, max, from block 2)"] = (min(nfil[2:]), max(nfil[2:])) if len(nfil) > 2 else None
    numbers["filter machines: first block with a mismatch, its words"] = next(
        ((b, c["bad"][:6]) for b, c in enumerate(caps) if c.get("bad")), None)
    numbers["filter machines: the model's steps a block (min, max)"] = (
        min(c["steps"] for c in caps), max(c["steps"] for c in caps)) if caps else None
    numbers["filter machines: run info"] = info if "halt" in info else {"blocks": len(caps)}
    # 2026-11-29 (a2f-fast): the DSP's instructions a whole block (the pass's cost against another build: the same
    # frames, so a difference is the pass's), blocks 0-11 (SVF, DIOD, MS20), 12-19 (LADR for MS20), 20-27 (OTA for DIOD)
    ins = info.get("instructions", [])
    for name, part in (("0-11", ins[0:12]), ("12-19", ins[12:20]), ("20-27", ins[20:28])):
        if part:
            numbers[f"filter machines: the DSP's instructions a block {name} (sum, mean)"] = (sum(part),
                                                                                             round(sum(part) / len(part)))

    # (2.0 stage 4 family 4) the models are genies (dnfw.waverider.loader FILT_UNITS): with no lamp (a2f.asm's genie table as
    # built, every entry to wr_a2f_gnone) a slot on a filter machine passes unfiltered, and nothing halts
    from dnfw.waverider import loader as LD
    if LD.FILT_UNITS:
        import sharc_inserts_step as INS
        # (the 2.0 + effects merge, 2026-12-17) only the filter lamp taken away: in 2.0 the slots' machines are genies too
        # (tracks 2 and 3 on type 5, MACHINEDRUM's lamp), silent with every lamp gone (the check below failed so, b066d211's
        # line had no MACHINEDRUM lamp)
        caps, info = blocks(12, image=INS.bare_image(M5, m5img, [LD.unit_index(n) for n in LD.FILT_UNITS]))
        checks["no lamp (a2f.asm's genie table as built): the three filter machine slots and every other slot pass "
               "unfiltered, every buffer at PING's entry the buffer at the pass's entry (12 blocks)"] = (
            len(caps) == 12 and all(c["out"] == c["in"] for c in caps))
        checks["no lamp: the slots sound (the check above is not of silence)"] = any(
            _sounds(c, s) for c in caps for s in range(3))
        numbers["no lamp: run info"] = info if "halt" in info else {"blocks": len(caps)}

    caps, info = blocks(10, on=False)
    checks["stock filters: every buffer after the pass is the buffer before it (10 blocks)"] = (
        bool(caps) and all(c["out"] == c["in"] for c in caps))
    numbers["stock filters: run info"] = info if "halt" in info else {"blocks": len(caps)}
    lc, ln = levels(M5, snap, m2mach, m5img, sound, machines)
    checks.update(lc)
    numbers.update(ln)
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}


# 2026-12-04 (the User: "some filters are SUPER quiet. basically all our filters"): the level of a JUNO note (the User's
# measurement) through each A2 filter machine as a selection leaves it (design.COMMIT_DEFAULTS: filter 2 transparent),
# FREQ open, against MULTI-MODE open on the same note (a bright WaveTone note puts DIOD 12 dB and LADR 6 dB under it,
# their own top: the models pass a sawtooth within 1.1 dB). Until then filter 2 kept Multi-Mode's SUS REL DLY (0, 64, 0): a 12 dB low-pass at
# 30 Hz, 24 to 38 dB down on the DN2. Two short runs (seven voices, then five), well inside the DSP's voice budget.
ROUTE_FRAME = 0xA5A                     # the frame's slot map: halfword s = slot s's track
RESUME_SW = 0x1C99B8                    # the chain at its AMP stage (dnfw.filter2.design.RESUME_SW): every slot filtered
LEVEL_BLOCKS, LEVEL_FROM = 12, 4        # blocks run, the first measured (the note on block 1)
LEVEL_TOL_DB = 3.0                      # an A2 machine at its defaults, FREQ open: within this of MULTI-MODE open
FREQ_OPEN = 0x7F00                      # FREQ 127
LEVEL_VOICE = "JUNO"                    # the voice of the User's measurement (a JUNO track, 2026-12-04)
FREQ_LOW, FREQ_DROP_DB = 0x2000, 6.0    # FREQ at 32 (of 127): at least this much under the machine at FREQ open
I_FREQ_FRAME = 67


def _rms_db(words) -> float:
    import math
    import struct
    xs = [struct.unpack("<f", struct.pack("<I", w & 0xFFFFFFFF))[0] for w in words]
    xs = [x for x in xs if math.isfinite(x)]
    r = math.sqrt(sum(x * x for x in xs) / max(1, len(xs)))
    return round(20 * math.log10(r), 2) if r > 0 else -999.0


def _level_run(M5, snap, m2mach, m5img, sound, machines, voice, cases: dict) -> tuple[dict, str | None]:
    """one run, the voice's note (machine type, its frame words) on each slot of `cases` (slot s: (filter type,
    frame words over the voice's), its own track s); each slot's RMS (dBFS) at the AMP stage's input, blocks LEVEL_FROM.., and a halt if any"""
    m2, V = M5.m2, M5.V
    mtype, wave = voice

    def frame(b):
        f = M5.base_frame(sound, machines, t0=4, trigger=False)
        for s in range(16):
            f.put(ROUTE_FRAME + 2 * s, s)
        for s, (typ, over) in cases.items():
            f.header(FR.MACHINE, s, mtype)
            for i, w in {**wave, **over}.items():
                f.param(s, i, w)
            f.header(FR.FILTER, s, typ)
            f.header(FR.NOTE, s, 0x3C00)
            if b == 1:
                f.trigger(s, masks=(34, 38))
        return f.to_bytes()

    state = M5.init_on(snap, m2mach, m5img, warm=True)
    got = {s: [] for s in cases}
    for b in range(LEVEL_BLOCKS):
        cur = {}

        def at_amp(r):
            if "done" in cur:
                return
            cur["done"] = 1
            for s in cases:
                bp = m2.word(r.state, V.TRACK_BUFFERS + 4 * s) or 0
                cur[s] = [m2.word(r.state, bp + 4 * i) or 0 for i in range(M5.BLOCK)]
        out = M5.run_blocks(state, lambda _b, b=b: frame(b), 1, extra_hooks={RESUME_SW: at_amp})
        if not out.get("ok") or "done" not in cur:
            return {}, f"block {b}: {out.get('halt') or 'the AMP stage not reached'}"
        state = out["state"]
        if b >= LEVEL_FROM:
            for s in cases:
                got[s] += cur[s]
    return {s: _rms_db(w) for s, w in got.items()}, None


def levels(M5, snap, m2mach, m5img, sound, machines) -> tuple[dict, dict]:
    """run 1: slot 0 MULTI-MODE, then each A2 machine at its defaults, FREQ open on all, and the first machine on the
    init sound's records as they were before a selection set them (a number, the bug's); run 2: each A2 machine at its
    defaults with FREQ low"""
    from dnfw.engines.analog2.filters import design as DS
    from dnfw.mnm import machines as MM
    built = DS.BUILT_TYPES
    k = MM.NAMES.index(LEVEL_VOICE)
    voice = (MM.TYPES[k], M5.mnm_words(k))
    opened = {I_FREQ_FRAME: FREQ_OPEN}
    one = {0: (0, opened)}
    for k, t in enumerate(built):
        one[1 + k] = (t, {**DS.COMMIT_DEFAULTS, **opened})
    old = 1 + len(built)
    one[old] = (built[0], opened)
    two = {k: (t, {**DS.COMMIT_DEFAULTS, I_FREQ_FRAME: FREQ_LOW}) for k, t in enumerate(built)}
    lv, halt = _level_run(M5, snap, m2mach, m5img, sound, machines, voice, one)
    lo, halt2 = ({}, None) if halt else _level_run(M5, snap, m2mach, m5img, sound, machines, voice, two)
    halt = halt or halt2
    name = {t: DS.TYPES[t] for t in built}
    ref = lv.get(0, -999.0)
    rel = {name[t]: round(lv[1 + k] - ref, 2) for k, t in enumerate(built)} if not halt else {}
    low = {name[t]: round(lo[k] - lv[1 + k], 2) for k, t in enumerate(built)} if not halt else {}
    checks = {
        f"levels: each A2 machine at a selection's defaults (one filter; SUS 127 REL 0 DLY 0 as set), FREQ open, within "
        f"{LEVEL_TOL_DB} dB of MULTI-MODE open on the same {LEVEL_VOICE} note": (
            halt is None and ref > -60 and all(abs(d) <= LEVEL_TOL_DB for d in rel.values())),
        f"levels: FREQ moves them (FREQ 32: at least {FREQ_DROP_DB} dB under FREQ open, each)": (
            halt is None and all(d <= -FREQ_DROP_DB for d in low.values())),
    }
    numbers = {"levels: MULTI-MODE open at the AMP stage's input, dBFS": ref,
               "levels: each A2 machine at its defaults, FREQ open, dB against MULTI-MODE open": rel,
               "levels: FREQ 32 against FREQ open, dB": low,
               f"levels: {name[built[0]]} on the init sound's records (no selection: SUS 0 REL 64 DLY 0), FREQ open, "
               "dB against MULTI-MODE open": round(lv[old] - ref, 2) if not halt else None,
               "levels: run info": halt or {"blocks": LEVEL_BLOCKS, "runs": 2}}
    return checks, numbers
