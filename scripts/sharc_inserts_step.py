"""The SHARC runner's inserts step (docs/design/effects/inserts.md): real blocks of the build (sw 0x1c2712 and the
chain), track 0 a PERC voice retriggered, tracks 1 and 2 PERC voices too; the 16 track buffers
captured at the inserts' entry (dnfw.waverider.dsp.INS_SW) and at PING's (where the pass hands on).

1. Every insert OFF (the pool's value bytes zero, as at power-on): every buffer at PING's entry is
   the buffer at the inserts' entry, bit for bit (the pass changes nothing); the pass's cost.
2. FUZZ on track 0 (and on track 1 with other knobs, track 2 OFF, track 5 a type not built): each
   block, every buffer after the pass is dnfw.inserts.ref's run on the buffers before it, bit for
   bit (the reference keeps its own state across blocks); the pass's cost per block with one and
   with two tracks on (instructions between the two entries).
2b. (2026-11-14, the User: "Fix all, start fresh") a pre insert that did not run starts from silence: track 0's
   TAPE on voice slot 0, the slot handed to track 3 (no insert) and back, track 0's M.SEL OFF and back, nothing
   BUILT (no walk) and back; the buffers silenced from each return: the reference's bit for bit, exact zeros.
2d. (2026-11-30, tapeclick) TAPE + AUTO at a note from silence, INSERT 1 and an FX 1/3 swap: the reference's bit for
   bit, the onset's peak at most 2 x the dry's (steps: reported); the old AUTO measure on the same inputs (control) over 10 x.
2f. (2026-12-12, fx-ports) RECT, FLNG and FILT in INSERT 1 (the real voices) and in FX 1/3's swaps on 16 voices: the
   reference's bit for bit; FILT at 64 the dry bit for bit, from the start and back at 64 (fx_ports).
2g. (2.0 stage 3) RECT, FLNG and FILT are genies (dnfw.inserts.design.GENIE; FLNG and FILT since item 6): the step runs on
   the image with their units LIVE (the "wishes" lamp, dnfw.waverider.loader.preloaded), so 2f holds the units to the
   reference; here, the same image with the genie table as built (no lamp): each genie's voices pass dry, bit for bit, and
   FUZZ beside them as the reference has it.
2e. (2026-12-07, fix5auto; GitHub issue #5) FUZZ (A) + DIST (B) with AUTO on tracks 0 and 1, the buffers carrying the test's own
   decaying notes: a note from silence (a fresh slot) and a loud note again 24 blocks later over the first one's quiet tail (a
   true retrigger on a warm slot): the reference's bit for bit; the first 4 blocks' output peak over the dry's: a fresh slot's
   at most 6 dB over its dry (steps: reported), and within 12 dB of the warm slot's; the control (ref.Ref.auto_seed False: c = T
   on a fresh instance's first block, the old behaviour) on the same inputs must fail it.
"""

from __future__ import annotations

import struct

import numpy as np

from dnfw.inserts import design as D
from dnfw.inserts import ref as R
from dnfw.waverider import dsp
import sharc_f32 as F32


def bf(w) -> np.float32:
    return np.float32(struct.unpack("<f", struct.pack("<I", (w or 0) & 0xFFFFFFFF))[0])


def fb(x) -> int:
    return struct.unpack("<I", struct.pack("<f", float(x)))[0]


def _held(caps, ref, n) -> tuple[bool, int | None]:
    """every buffer of CAPS after the pass as REF's run on the buffers before it; (all held, the first bad block)"""
    exact, first_bad = len(caps) == n, None
    for b, c in enumerate(caps):
        bufs = [[bf(w) for w in c["in"][t]] for t in range(16)]
        ref.block(D.records(c["par"]) if len(c["par"]) == 128 else c["par"], bufs, c["route"])   # (INSERT 1's rows)
        if c.get("out") != [[fb(x) for x in bufs[t]] for t in range(16)]:
            exact = False
            first_bad = first_bad if first_bad is not None else b
    return exact, first_bad


def _ports_knob(b: int) -> int:
    """FILT's knob in 2f: low-pass 30, high-pass 100, back to 64 (the dry once the cutoff has glided open)"""
    return 30 if b < 20 else 100 if b < 40 else 64


def fx_ports(blocks, checks, numbers, click_route) -> None:
    """2f. (2026-12-12, fx-ports: docs/design/effects/fx-ports-plan.md) RECT, FLNG and FILT, held to dnfw.inserts.ref bit
    for bit: in INSERT 1 on the real voices (tracks 0..2; FLNG's knobs moved, a TAPE switched to FLNG on its ring), and in
    FX 1/3's swaps on 16 voices (the test's own notes on every slot, slot s playing track s); FILT at 64 is the dry bit for
    bit (from the start, and back at 64 once the cutoff has glided open)"""
    def ins1_par(b):
        rows = bytearray(128)
        rows[0:8] = bytes([D.RECT, 127, 100 if b < 24 else 127, 60, 90, 30, 64, 0])
        rows[8:16] = bytes([D.TAPE, 127, 90, 110, 100, 110, 80, 60] if b < 12 else
                           [D.FLNG, 127 if b < 30 else 70, 90, 110, 40, 64 if b < 30 else 127, 0, 0])
        rows[16:24] = bytes([D.field0_of(D.FILT), 127, _ports_knob(b), 0 if b < 30 else 127, 0, 0, 0, 0])
        rows[24:32] = bytes([D.field0_of(D.FILT), 127, 64, 60, 0, 0, 0, 0])
        return bytes(rows)
    caps, info = blocks(ins1_par, 60)
    exact, first_bad = _held(caps, R.Ref(), 60)
    dry = all(c["out"][s_] == c["in"][s_] for c in caps for s_ in range(16) if c["route"][s_] == 3)
    checks["RECT, FLNG, FILT in INSERT 1: every buffer as dnfw.inserts.ref's (60 blocks; knobs moved, TAPE to FLNG)"] = exact
    checks["FILT at 64 (track 3, INSERT 1): its voices' buffers untouched, bit for bit"] = dry
    numbers["fx-ports INSERT 1: first mismatch (block); run info"] = (
        first_bad, info if "halt" in info else {"blocks": len(caps)})

    def notes(b, t):
        x = (b * 32 + np.arange(32)) / 48000.0
        return (0.2 * np.sin(2 * np.pi * (110.0 + 37.0 * t) * x)).astype(np.float32)

    def every_slot(b):
        return list(range(16))

    def swap_par(b):
        recs = bytearray(8 * D.RECORDS)
        for tr in range(16):
            k = 1 + tr % 3
            if tr >= 13:                                     # tracks 13..15: FILT at 64 in swap C, all along
                rec = [D.field0_of(D.FILT), 127, 64, 36, 0, 0, 0, 0]
            elif tr % 3 == 0:
                rec = [D.RECT, 127, 127 if b < 30 else 40, 19, 90, 64, 64, 127]
            elif tr % 3 == 1:
                rec = [D.FLNG, 127, 127 if b < 30 else 60, 127, 45, 64, 0, 0]
            else:
                rec = [D.field0_of(D.FILT), 127, _ports_knob(b), 36, 0, 0, 0, 0]
            recs[8 * D.rec(tr, k):8 * D.rec(tr, k) + 8] = bytes(rec)
        return bytes(recs)
    caps, info = blocks(swap_par, 80, every_slot, feed=notes)       # (back at 64 from block 40: open by block ~60)
    exact, first_bad = _held(caps, R.Ref(), 80)
    dry = all(c["out"][s_] == c["in"][s_] for c in caps for s_ in range(13, 16))
    back = all(c["out"][s_] == c["in"][s_] for c in caps[-4:] for s_ in range(2, 13, 3))
    moved = all(c["out"][s_] != c["in"][s_] for c in caps[5:20] for s_ in range(13))
    checks["RECT, FLNG, FILT in FX 1/3's swaps on 16 voices: every buffer as dnfw.inserts.ref's (80 blocks)"] = exact
    checks["the swaps change every voice they run on (RECT, FLNG, FILT low-pass: not a pass-through)"] = moved
    checks["FILT at 64 in a swap (tracks 13..15): untouched, bit for bit"] = dry
    checks["FILT back at 64 after low- and high-pass: the dry bit for bit once open (the last 4 blocks)"] = back
    numbers["fx-ports swaps: first mismatch (block); run info"] = (
        first_bad, info if "halt" in info else {"blocks": len(caps)})


def no_lamp(blocks, checks, numbers, img) -> None:
    """2g. (2.0 stage 3; item 6: every insert genie) RECT, FLNG and FILT with no lamp: INSERT 1 RECT on track 0, FLNG on
    track 2, FILT (a low-pass, 30) on track 3, FUZZ on track 1; on IMG (the genie table as built) the genies' voices pass
    dry and track 1's are the reference's FUZZ; on the step's own image (the units LIVE) each genie's voices change (the
    control)"""
    from dnfw.waverider import loader as LD
    genies = ((0, D.RECT, [127, 100, 60, 90, 30, 64, 0]), (2, D.FLNG, [127, 127, 90, 110, 40, 0, 0]),
              (3, D.FILT, [127, 30, 36, 0, 0, 0, 0]))
    fuzz = [127, 100, 60, 30, 40, 0, 110]
    if D.FUZZ in D.GENIE:                       # (stage 4) FUZZ a genie too: no built-in voice insert is left beside
        genies += ((1, D.FUZZ, fuzz),)          # them, so track 1 is one more genie (dry with no lamp)

    def par(b):
        rows = bytearray(128)
        for tr, typ, knobs in genies:
            rows[8 * tr:8 * tr + 8] = bytes([D.field0_of(typ), *knobs])
        if D.FUZZ not in D.GENIE:
            rows[8:16] = bytes([D.FUZZ, *fuzz])
        return bytes(rows)
    def four(b):                                                # voice slots 0..3 play tracks 0..3 (the frame's routes)
        return [0, 1, 2, 3] + [0xFFFF] * 12
    bare, info = blocks(par, 20, routed=four, image=img)
    live, _info = blocks(par, 20, routed=four)
    off = bytearray(128)
    if D.FUZZ not in D.GENIE:
        off[8:16] = bytes([D.FUZZ, *fuzz])
    ref_caps = [{**c, "par": bytes(off)} for c in bare]          # the reference: the genies OFF (no lamp), track 1 FUZZ
    exact, first_bad = _held(ref_caps, R.Ref(), 20)

    def runs(caps, i):                                          # (D5) genie i's run count (loader CNT_G<i>)
        return ((caps[-1]["gc"][i] - caps[0]["gc"][i]) & 0xFFFFFFFF) if caps else None
    for tr, typ, _k in genies:
        name, i = D.NAMES[typ], LD.INS_UNITS.index(D.NAMES[typ])
        dry = bool(bare) and all(c["out"][s_] == c["in"][s_] for c in bare for s_ in range(16) if c["route"][s_] == tr)
        heard = any(c["route"][s_] == tr for c in bare for s_ in range(16))
        moved = any(c["out"][s_] != c["in"][s_] for c in live for s_ in range(16) if c["route"][s_] == tr)
        checks[f"{name}'s run count (CNT_G{i}): +0 with no lamp, moving with the lamp"] = (
            runs(bare, i) == 0 and (runs(live, i) or 0) > 0)
        numbers[f"{name}'s run count over the run: no lamp, with the lamp"] = (runs(bare, i), runs(live, i))
        checks[f"{name} with no lamp (the genie table as built): track {tr}'s voices dry, bit for bit (20 blocks)"] = (
            dry and heard)
        checks[f"... the control: with the lamp ({name}'s unit LIVE) track {tr}'s voices change"] = moved
    checks["... and every voice as dnfw.inserts.ref's with the genies OFF (FUZZ on track 1 a built-in beside them while it is "
           "not a genie), bit for bit"] = exact
    numbers["genies no lamp: first FUZZ mismatch (block); run info"] = (first_bad, info if "halt" in info else
                                                                       {"blocks": len(bare)})


def bare_image(M5, img, units=None):
    """IMG with its insert genie table as built (dnfw.waverider.loader.unloaded): no lamp (UNITS: only those units')"""
    import hashlib
    from dnfw.waverider import loader as LD
    out = object.__new__(M5.Image)
    out.stream = LD.unloaded(img.stream, units)
    out.memory = type(img.memory).from_stream(out.stream)
    out.sha = hashlib.sha256(out.stream).hexdigest()
    return out


def run(M5, snap, m2mach, m5img, sound, machines) -> dict:
    m2 = M5.m2
    checks, numbers = {}, {}

    def route_of(b):
        """the track each voice slot plays at block b: tracks 1, 2, 5, 16 (0, 1, 4, 15) and track 2
        again on a second voice, moving over the five sounding slots every 6 blocks"""
        k = b // 6
        rt = [0] * 16                            # idle slots: track 0, as stock 1.12 sends a slot no note took (0x40026a3c
        # writes 0x80005308[v] only when a note takes voice v; 0 from boot, never 0xFFFF: a slot map of 0xFFFF makes stock's
        # routing 0x1c1f1e read past its 32-pointer table into PERC's delay lines, 2026-12-15 memmap)
        for j, tr in enumerate((0, 1, 4, 15, 1)):
            rt[(k + j) % 5] = tr
        return rt

    def frames(b, routed=False):
        f = M5.base_frame(sound, machines, overrides=M5.perc_words(1), trigger=b % 24 == 1,
                          others={1: 5, 2: 5, 3: 5, 4: 5}, trigger_others=True)
        if routed:
            for s_, tr in enumerate(routed(b) if callable(routed) else route_of(b)):
                f.put(0xA5A + 2 * s_, tr)
        return f.to_bytes()

    def blocks(par_of, n, routed=False, frames_fn=None, fixed_gen=False, tpg=None, silent=None, feed=None, image=None):
        caps = []
        cur = {}

        def put_par(r):                          # (2026-11-10: packed, a new change word each block, as the
            par = par_of(len(caps))              # link sends them: the pass's own unpack runs every block)
            recs = D.records(par) if len(par) == 128 else par    # (2026-11-30: 512 bytes, all four slots)
            for at_, ws_ in D.areas(recs, 1 if fixed_gen else 1 + len(caps)):    # (2026-11-28: both record areas)
                for k, w in enumerate(ws_):
                    m2.poke(r.state, at_ + 4 * k, w)
            for k, w in enumerate(tpg or []):        # (2026-11-13: TAPE's PGAIN bytes, as link.c sends them)
                m2.poke(r.state, D.TP_PG_DDR + 4 * k, w)

        def at_ins(r):
            cur.clear()
            cur["par"] = par_of(len(caps))
            cur["ptr"] = [m2.word(r.state, D.BUFFERS + 4 * t) for t in range(16)]
            if silent is not None and silent(len(caps)):     # (2b: the voices' buffers silenced)
                for t in range(16):
                    for j in range(32):
                        m2.poke(r.state, cur["ptr"][t] + 4 * j, 0)
            if feed is not None:                 # (2e: the voices' buffers carry the test's own notes, feed(block, slot))
                for t in range(16):
                    for j, x in enumerate(feed(len(caps), t)):
                        m2.poke(r.state, cur["ptr"][t] + 4 * j, fb(x))
            cur["in"] = [[m2.word(r.state, cur["ptr"][t] + 4 * j) or 0 for j in range(32)] for t in range(16)]
            cur["route"] = [((m2.word(r.state, D.ROUTE + 4 * (s_ // 2)) or 0) >> (16 * (s_ & 1))) & 0xFFFF
                            for s_ in range(16)]

        def at_ping(r):
            cur["out"] = [[m2.word(r.state, cur["ptr"][t] + 4 * j) or 0 for j in range(32)] for t in range(16)]
            if D.GENIE:                          # (2.0 stage 3, D5) the insert genies' run counts (loader CNT_G<i>)
                from dnfw.waverider import loader as _LD
                cur["gc"] = [m2.word(r.state, _LD.S[f"CNT_G{i}"]) or 0 for i in range(len(_LD.COUNTED))]
            caps.append(dict(cur))

        init = M5.init_on(snap, m2mach, image or m5img, warm=True)
        # the values go in before each block's run (as the link would have put them)
        state = init
        res = []
        for b in range(n):
            put_par(state)
            out = M5.run_blocks(state, (lambda _b, b=b: frames_fn(b)) if frames_fn else (lambda _b, b=b: frames(b, routed)), 1,
                                extra_hooks={dsp.INS_SW: at_ins, dsp.PING_SW: at_ping})
            if not out.get("ok"):
                return caps, {"halt": out.get("halt"), "block": b}
            res.append(out["instructions"])
            state = out["state"]
        return caps, {"instructions": res}

    # 1. all OFF
    caps, info = blocks(lambda b: bytes(128), 30)
    same = bool(caps) and all(c.get("out") == c["in"] for c in caps)
    heard = F32.Ear().hear(w for c in caps for t in range(16) for w in c["in"][t])
    checks["every insert OFF: every track buffer after the pass is the buffer before it (30 blocks)"] = same
    checks["the test's tracks sound (not a run of zeros), finite"] = heard.ok(500)
    numbers["all OFF: run info"] = info if "halt" in info else {"blocks": len(caps)}

    # 2. FUZZ on tracks 0 and 1
    def par_of(b):
        rows = bytearray(128)
        rows[0:8] = bytes([D.FUZZ, 127, 100, 60, 30, 40, 0, 110] if b < 20 else
                          [D.FUZZ, 90, 60, 127, 127, 127, 50, 127])
        rows[8:16] = bytes([D.FUZZ | (D.FZ_AUTO_BIT if b >= 25 else 0), 64, 127, 20, 0, 0, 20, 100]) if b >= 8 else bytes(8)
        # (2026-11-13: FUZZ's AUTO, field 0's bit 4, switched on at block 25)
        rows[40:48] = bytes([D.WIDE, 127, 127, 127, 127, 127, 127, 127])
        rows[16:24] = bytes([D.TAPE | (D.FZ_AUTO_BIT if b >= 30 else 0), 127, 90, 110, 100, 110, 80, 60])   # TAPE on
        # track 2 (2026-11-13: its PGAIN -6 dB, below, and AUTO from block 30)
        rows[24:32] = bytes([D.FOLD, 127, 100, 70, 64, 90, 110, 0])            # FOLD on track 3 (silent)
        rows[32:40] = bytes([D.HARM, 127, 127, 50, 64, 100, 110, 0])           # HARM on track 4 (silent)
        if b >= 30:
            rows[16:24] = bytes([D.TAPE | D.FZ_AUTO_BIT, 100, 127, 127, 0, 127, 127, 0])
        return bytes(rows)
    tpg = [0] * D.TP_PG_WORDS
    tpg[1] = (-6) & 0x7F                         # record 4 (track 2's slot 1): word 1, byte 0
    caps, info = blocks(par_of, 40, tpg=tpg)
    ref = R.Ref()
    ref.tpg[4] = (-6) & 0x7F
    exact, first_bad, others_same, changed, real_map = bool(caps), None, True, 0, True
    for b, c in enumerate(caps):
        bufs = [[bf(w) for w in c["in"][t]] for t in range(16)]
        ref.block(D.records(c["par"]), bufs, c["route"])
        want = [[fb(x) for x in bufs[t]] for t in range(16)]
        if c.get("out") != want:
            exact = False
            first_bad = first_bad or b
        real_map &= all(0 <= tr <= 15 for tr in c["route"])
        bare = [s_ for s_ in range(16) if real_map
                and c["par"][8 * c["route"][s_]] not in D.BUILT]          # its track has no insert running
        others_same &= all(c["out"][s_] == c["in"][s_] for s_ in bare)
        changed += sum(1 for t in (0, 1, 2, 3, 4) for j in range(32) if c["out"][t][j] != c["in"][t][j])
    checks["FUZZ, TAPE, FOLD, HARM: every buffer after the pass as dnfw.inserts.ref's (40 blocks: FUZZ on "
           "two tracks, TAPE, FOLD and HARM on one each, knobs moved, a track switched on)"] = exact
    checks["FUZZ: the voices whose track has no insert (OFF, a type not built) untouched"] = others_same and real_map
    checks["FUZZ: every slot of the DSP's map holds a track 0..15 (idle slots too, as stock 1.12 sends)"] = real_map
    checks["FUZZ: it changes the sound (not a pass-through)"] = changed > 500
    numbers["FUZZ: first mismatch (block)"] = first_bad
    numbers["FUZZ: run info"] = info if "halt" in info else {"blocks": len(caps)}

    # 2b. a pre insert that did not run starts from silence
    def back_par(b):
        rows = bytearray(128)
        rows[0:8] = bytes([D.TAPE, 127, 100, 90, 64, 30, 0, 0])             # track 0 (no hiss)
        rows[40:48] = bytes([D.FUZZ, 127, 64, 64, 64, 64, 64, 64])           # track 5: the pass walks
        if 30 <= b < 34:
            rows[0:8] = bytes(8)                                             # track 0 OFF, then back
        if 46 <= b < 50:
            rows = bytearray(128)                                            # nothing BUILT: no walk, then back
        return bytes(rows)

    def back_route(b):
        rt = [0] * 16                            # idle slots: track 0 (see route_of)
        rt[0] = 3 if 14 <= b < 18 else 0                                     # slot 0: track 0, 3, 0
        rt[3] = 5
        return rt
    back_quiet = [range(18, 23), range(34, 39), range(50, 55)]
    caps, info = blocks(back_par, 56, back_route, silent=lambda b: any(b in w for w in back_quiet))
    ref = R.Ref()
    exact, first_bad, played, quiet = len(caps) == 56, None, False, True
    for b, c in enumerate(caps):
        bufs = [[bf(w) for w in c["in"][t]] for t in range(16)]
        ref.block(D.records(c["par"]), bufs, c["route"])
        want = [[fb(x) for x in bufs[t]] for t in range(16)]
        if c.get("out") != want:
            exact = False
            first_bad = first_bad if first_bad is not None else b
        if b < 14:
            played |= c["out"][0] != c["in"][0]
        if any(b in w for w in back_quiet):
            quiet &= not any(c["out"][0])
    checks["did not run, back: every buffer as dnfw.inserts.ref's (56 blocks: slot 0 to another track and back, "
           "track 0 OFF and back, no walk and back)"] = exact
    checks["did not run, back: track 0's TAPE changed slot 0's sound before"] = played
    checks["did not run, back: exact zeros on slot 0 after each return, silent input (no old ring)"] = quiet
    numbers["did not run, back: first mismatch (block)"] = first_bad
    numbers["did not run, back: run info"] = info if "halt" in info else {"blocks": len(caps)}

    # 2d. (2026-11-30, tapeclick; the User: "tape FX clicks like hell on start of note") TAPE with AUTO at a note from
    # silence: track 0's INSERT 1 (DRIV 127) and track 1's FX 1/3 swap A (ins.c swap_fields at amount 127); every
    # voice buffer silenced until the trigger at block 25. Every buffer the reference's; over the note's first 16
    # blocks the output's peak at most 2 x the dry's (AUTO holds the level: +0.1 dB; the steps only reported: DRIV 127
    # squares a PERC voice's edges, 6 / 49 x the dry's against 2,166 / 47,352 x with the old measure); the control, the
    # old AUTO measure on the delayed output (ref.Ref.tape_auto_late) on the same inputs, must fail it (88 / 208 x)
    def click_par(b):
        recs = bytearray(8 * D.RECORDS)
        recs[8 * D.rec(0, 0):8 * D.rec(0, 0) + 8] = bytes([D.TAPE | D.FZ_AUTO_BIT, 127, 127, 30, 20, 25, 50, 10])
        recs[8 * D.rec(1, 1):8 * D.rec(1, 1) + 8] = bytes([D.TAPE | D.FZ_AUTO_BIT, 127, 127, 30, 20, 25, 50, 10])
        return bytes(recs)
    def click_route(b):                          # slot 0 plays track 0, slot 1 track 1 (its voice); the idle slots
                                                 # carry track 0 (never played), as on the unit
        rt = [0] * 16                            # idle slots: track 0 (see route_of)
        rt[0], rt[1] = 0, 1
        return rt
    caps, info = blocks(click_par, 42, click_route, silent=lambda b: b < 25)
    fixed, old = R.Ref(), R.Ref()
    old.tape_auto_late = True
    exact, first_bad = len(caps) == 42, None
    seen = {k: {tr: {"in": [], "out": []} for tr in (0, 1)} for k in ("dsp", "old")}
    for b, c in enumerate(caps):
        bufs = [[bf(w) for w in c["in"][t]] for t in range(16)]
        olds = [list(x) for x in bufs]
        fixed.block(c["par"], bufs, c["route"])
        old.block(c["par"], olds, c["route"])
        if c.get("out") != [[fb(x) for x in bufs[t]] for t in range(16)]:
            exact = False
            first_bad = first_bad if first_bad is not None else b
        if 25 <= b < 41:
            for tr in (0, 1):
                for s_ in (s_ for s_ in (tr,) if c["route"][s_] == tr):     # (the slot that plays its note)
                    for k, out in (("dsp", [bf(w) for w in c["out"][s_]]), ("old", olds[s_])):
                        seen[k][tr]["in"] += [bf(w) for w in c["in"][s_]]
                        seen[k][tr]["out"] += out

    def ratio(d):
        x, y = np.array(d["in"], np.float64), np.array(d["out"], np.float64)
        if len(x) < 2 or not np.abs(x).max():
            return (float("inf"), float("inf"))
        return (float(np.abs(y).max() / np.abs(x).max()), float(np.abs(np.diff(y)).max() / np.abs(np.diff(x)).max()))
    got = {k: {tr: ratio(seen[k][tr]) for tr in (0, 1)} for k in seen}
    print(f"    click: out / dry peak and step over the note's first 16 blocks {got}", flush=True)
    checks["TAPE + AUTO at a note from silence (INSERT 1 and a swap): every buffer as dnfw.inserts.ref's (42 "
           "blocks)"] = exact
    checks["TAPE + AUTO at a note from silence: output peak at most 2 x the dry's (no click)"] = all(
        got["dsp"][tr][0] <= 2.0 for tr in (0, 1))
    checks["TAPE + AUTO at a note from silence: the control (AUTO on the delayed output, the old measure) clicks "
           "(over 10 x the dry's)"] = all(got["old"][tr][0] > 10.0 for tr in (0, 1))
    numbers["click: first mismatch (block); out / dry (peak, step) by track, the build and the old measure"] = (
        first_bad, got)
    numbers["click: run info"] = info if "halt" in info else {"blocks": len(caps)}

    # 2e. (2026-12-07, fix5auto; GitHub issue #5, FX 1 / FX 3 swap FUZZ + DIST: "some voices sound like they are not / differently
    # processed") swaps A = FUZZ (amount 64) and B = DIST on tracks 0 and 1 (ins.c swap_fields, AUTO on), the voice buffers
    # carrying the test's own notes (a sine, 220 Hz on slot 0 and 330 Hz on slot 1, peak 0.25, decaying with a time constant of
    # 2.5 ms): silence until block 25 (a fresh slot: powers at the floor), the note at block 25, which has decayed to a quiet tail
    # when the note comes again at block 49 (24 blocks, 16 ms, later: a true retrigger on a warm slot, carrying the first
    # note's powers). AUTO's gain on a fresh instance's first block was T (the old behaviour, ref.Ref.auto_seed False: the
    # control); now the block's own Pin / Pout (program.passes), and at a loud note over a quiet tail too
    def feed_notes(b, t):
        if t not in (0, 1) or b < 25:
            return np.zeros(32, np.float32)
        x = ((b - 25 if b < 49 else b - 49) * 32 + np.arange(32)) / 48000.0
        return (0.25 * np.sin(2 * np.pi * (220, 330)[t] * x) * np.exp(-x / 0.0025)).astype(np.float32)
    def fresh_par(b):
        recs = bytearray(8 * D.RECORDS)
        for tr in (0, 1):
            recs[8 * D.rec(tr, 1):8 * D.rec(tr, 1) + 8] = bytes([D.FUZZ | D.FZ_AUTO_BIT, 127, 64, 90, 0, 30, 0, 127])
            recs[8 * D.rec(tr, 2):8 * D.rec(tr, 2) + 8] = bytes([D.DIST, 127, 64, 90, 20, 64, 64, 127])
        return bytes(recs)
    caps, info = blocks(fresh_par, 70, click_route, feed=feed_notes)
    new_ref, ctl = R.Ref(), R.Ref()
    ctl.auto_seed = False
    exact, first_bad = len(caps) == 70, None
    peaks = {k: {} for k in ("dsp", "ctl")}
    for b, c in enumerate(caps):
        bufs = [[bf(w) for w in c["in"][t]] for t in range(16)]
        olds = [list(x) for x in bufs]
        new_ref.block(c["par"], bufs, c["route"])
        ctl.block(c["par"], olds, c["route"])
        if c.get("out") != [[fb(x) for x in bufs[t]] for t in range(16)]:
            exact = False
            first_bad = first_bad if first_bad is not None else b
        for s_ in (0, 1):
            for k, out in (("dsp", [bf(w) for w in c["out"][s_]]), ("ctl", olds[s_])):
                peaks[k][(b, s_)] = (float(np.abs(np.array([bf(w) for w in c["in"][s_]], np.float64)).max()),
                                     float(np.abs(np.array(out, np.float64)).max()))

    def over_db(k, s_, b0):                      # the first 4 blocks' output peak over their dry's, dB
        d = max(peaks[k][(b0 + i, s_)][0] for i in range(4))
        o = max(peaks[k][(b0 + i, s_)][1] for i in range(4))
        return round(20 * float(np.log10(max(o, 1e-9) / max(d, 1e-9))), 1)
    fresh_ok = {k: [over_db(k, s_, 25) for s_ in (0, 1)] for k in ("dsp", "ctl")}
    warm_ok = {k: [over_db(k, s_, 49) for s_ in (0, 1)] for k in ("dsp", "ctl")}
    print(f"    fresh slots (note at 25) out over dry, first 4 blocks, dB: {fresh_ok}; warm (note at 49): {warm_ok}", flush=True)

    def per_block(k, s_, b0):                    # each of the first 4 blocks' output peak over its dry's, dB
        return [round(20 * float(np.log10(max(peaks[k][(b0 + i, s_)][1], 1e-9) / max(peaks[k][(b0 + i, s_)][0], 1e-9))), 1)
                for i in range(4)]
    for k in ("dsp", "ctl"):
        print(f"    per block out over dry, dB, {k}: " + "; ".join(
            f"slot {s_} fresh {per_block(k, s_, 25)} warm {per_block(k, s_, 49)}" for s_ in (0, 1)), flush=True)
    checks["FUZZ + DIST swaps at a note on a fresh slot and on a warm one: every buffer as dnfw.inserts.ref's (70 blocks)"] = exact
    checks["a fresh slot's first 4 blocks: output peak at most 6 dB over the dry's"] = all(x <= 6.0 for x in fresh_ok["dsp"])
    checks["a fresh slot's first 4 blocks within 12 dB of the warm slot's (out over dry)"] = all(
        abs(fresh_ok["dsp"][s_] - warm_ok["dsp"][s_]) <= 12.0 for s_ in (0, 1))
    checks["the control (c = T on a fresh instance's first block, the old behaviour) fails the first of these (over 6 dB)"] = any(
        x > 6.0 for x in fresh_ok["ctl"])
    numbers["fresh/warm: first mismatch (block); out over dry (first 4 blocks, dB) by slot 0, 1: fresh and warm, the build and the old behaviour"] = (
        first_bad, fresh_ok, warm_ok)
    numbers["fresh/warm: run info"] = info if "halt" in info else {"blocks": len(caps)}

    fx_ports(blocks, checks, numbers, click_route)
    if D.GENIE:                                 # (2.0 stage 3) 2g
        no_lamp(blocks, checks, numbers, bare_image(M5, m5img))

    # 2c. 2026-11-12 (opt-host's measure on A09: T9 owns slots 2..15, so its DIST ran 14 times a block, sounding or
    # not): slots 2..15 on track 10's DIST, one of them sounding; the silent ones skip it once at rest (program.quiet,
    # DIST's gate smoothing ~250 blocks into silence): every buffer still the reference's, the pass's instructions down
    def frames_q(b):
        f = M5.base_frame(sound, machines, overrides=M5.perc_words(1), trigger=b % 24 == 1,
                          others={2: 5}, trigger_others=True)
        for s_ in range(16):
            f.put(0xA5A + 2 * s_, s_ if s_ < 2 else 9)
        return f.to_bytes()

    def par_q(b):
        rows = bytearray(128)
        rows[72:80] = bytes([D.DIST, 127, 90, 90, 20, 64, 64, 0])
        return bytes(rows)
    caps, info = blocks(par_q, 300, frames_fn=frames_q, fixed_gen=True)   # (the link moves it only on an edit:
                                                                          # ins.c ins_gen; quiet's mark needs that)
    ref = R.Ref()
    exact, first_bad = bool(caps), None
    for b, c in enumerate(caps):
        bufs = [[bf(w) for w in c["in"][t]] for t in range(16)]
        ref.block(D.records(c["par"]), bufs, c["route"])
        if c.get("out") != [[fb(x) for x in bufs[t]] for t in range(16)]:
            exact = False
            first_bad = first_bad if first_bad is not None else b
    ins = info.get("instructions") or [0, 0]
    # 2026-11-21 (dist-onset: DIST has no gate fade-in, so the silent slots are marked after block 1 and skip from block
    # 2, as test_inserts' test_silent_slots_skip_their_insert_bit_identically holds; before, ~250 blocks into silence):
    # the block where all 14 run is block 1 (block 0 also builds the fresh instances); blocks 5..24 and the last 20
    # must both be 20,000 under it (measured on v0.67.1 A 9cd23a57: 203,819; 177,934; 183,331)
    every, early, late = ins[1], sum(ins[5:25]) / 20, sum(ins[-20:]) / 20
    zero_in = [sum(1 for s_ in range(16) if c["route"][s_] == 9 and not any(w & 0xFFFFFFFF for w in c["in"][s_]))
               for c in caps[-3:]]
    print(f"    quiet: instructions a block {round(every)} (block 1, every slot runs), {round(early)} (blocks 5..24), "
          f"{round(late)} (the last 20); slots on track "
          f"10 with all-zero input in the last 3 blocks {zero_in}; first mismatch {first_bad}", flush=True)
    for s_ in (2, 3, 7, 15):                     # what a silent slot's buffer holds: its size, and whether it is the
        c0, c1 = caps[-2], caps[-1]              # last block's output (a buffer no voice rewrites)
        mx = max(abs(float(bf(w))) for w in c1["in"][s_])
        print(f"    quiet: slot {s_} max |in| {mx:.3g}; in == last block's out: {c1['in'][s_] == c0['out'][s_]}; "
              f"in == last block's in: {c1['in'][s_] == c0['in'][s_]}; ptr {c1['ptr'][s_]:#x}", flush=True)
    mapped = sum(1 for s_ in range(16) if caps and caps[-1]["route"][s_] == 9)
    checks["14 slots on one DIST track, one sounding: every buffer as dnfw.inserts.ref's (300 blocks; the silent "
           "slots skip DIST once at rest)"] = exact and mapped == 14
    checks["14 slots on one DIST track: the block's instructions fall once the silent slots are at rest (blocks 5..24 "
           "and the last 20, against block 1 where every slot runs)"] = (
        early < every - 20_000 and late < every - 20_000)
    numbers["quiet: instructions a block, block 1, blocks 5..24 and the last 20; first mismatch"] = (
        round(every), round(early), round(late), first_bad)

    # 2b. voices moving: the frame's slot map (0xa5a + 2 s) rotating tracks 1, 2, 5, 16 (and 2 twice)
    # over five slots with different inserts; each slot gets the insert of the track it plays
    def par_routed(b):
        rows = bytearray(128)
        rows[0:8] = bytes([D.FUZZ, 127, 100, 70, 30, 40, 0, 110])
        rows[8:16] = bytes([D.TAPE, 127, 90, 110, 100, 110, 80, 60])
        rows[32:40] = bytes([D.FOLD, 127, 100, 70, 64, 90, 110, 0])
        rows[120:128] = bytes([D.HARM, 127, 127, 50, 64, 100, 110, 0])
        return bytes(rows)
    caps, info = blocks(par_routed, 36, routed=True)
    ref = R.Ref()
    exact, first_bad, rotated, quiet = bool(caps), None, set(), True
    for b, c in enumerate(caps):
        bufs = [[bf(w) for w in c["in"][t]] for t in range(16)]
        ref.block(D.records(c["par"]), bufs, c["route"])
        want = [[fb(x) for x in bufs[t]] for t in range(16)]
        if c.get("out") != want:
            exact = False
            first_bad = first_bad or b
        rotated.add(tuple(c["route"][:5]))
        quiet &= all(c["route"][t] == 0 and c["out"][t] == want[t] for t in range(5, 16))
    checks["voices moving: every slot gets the insert of the track it plays, as dnfw.inserts.ref's "
           "(36 blocks, tracks 1 2 5 16 rotating over five slots, track 2 on two at once)"] = exact
    checks["voices moving: the slot map really moved (the DSP's own copy of it)"] = len(rotated) >= 5
    checks["voices moving: the idle slots (no note: track 0, as stock 1.12 sends) get track 0's insert, as the reference's"] = quiet
    numbers["voices moving: first mismatch (block); slot maps seen"] = (first_bad, len(rotated))

    # 3. the pass's cost alone: called at its entry, stopped at PING's, on a state after the blocks
    fx = M5.fx
    base = M5.init_on(snap, m2mach, m5img, warm=True)
    out = M5.run_blocks(base, lambda _b: frames(1), 2)
    cost = {}
    for name, typ, n_on in (("all OFF", D.OFF, 0), ("FUZZ on 1 voice", D.FUZZ, 1), ("FUZZ on 4 voices", D.FUZZ, 4),
                            ("FUZZ on 16 voices", D.FUZZ, 16), ("TAPE on 1 voice", D.TAPE, 1),
                            ("TAPE on 16 voices", D.TAPE, 16), ("FOLD on 1 voice", D.FOLD, 1),
                            ("FOLD on 16 voices", D.FOLD, 16), ("HARM on 1 voice", D.HARM, 1),
                            ("HARM on 16 voices", D.HARM, 16), ("RECT on 1 voice", D.RECT, 1),
                            ("RECT on 16 voices", D.RECT, 16), ("FLNG on 1 voice", D.FLNG, 1),
                            ("FLNG on 16 voices", D.FLNG, 16), ("FILT on 1 voice", D.FILT, 1),
                            ("FILT on 16 voices", D.FILT, 16)):
        r = out["state"].fresh_call(dsp.INS_SW, regs={})
        rows = bytearray(128)
        for t in range(n_on):
            rows[8 * t:8 * t + 8] = bytes([D.field0_of(typ), 100, 100, 60, 30, 40, 20, 110])
        for k in range(8):                       # slot s plays track s: the cost per voice
            m2.poke(r.state, D.ROUTE + 4 * k, (2 * k) | (2 * k + 1) << 16)
        for k, v in enumerate(D.records(bytes(rows))):   # the unpacked records (no change word moved)
            m2.poke(r.state, D.TABLE + 4 * k, v)
        for k, v in enumerate(D.flags(D.records(bytes(rows)))):   # its flags (perf, 2026-11-10)
            m2.poke(r.state, D.FLAGS + 4 * k, v)
        how = fx.run(r, 3_000_000, fx.Fixups(), stop_at=[dsp.PING_SW])
        cost[name] = (how[0], how[2])
    numbers["the pass alone: instructions a block (stop, count)"] = cost
    checks["the pass alone runs to PING's entry in every case"] = all(v[0] == "stop" for v in cost.values())
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}
