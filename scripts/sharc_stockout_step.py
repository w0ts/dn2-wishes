"""The SHARC runner's stockout step (2026-11-12, the User's rule for changing Elektron's own DSP code): with only
stock machines (types 0-4) and stock filters, the build's OUTPUT is the stock image's, word for word, every block.

Step 4 (`stock`) compares the 16 mono track buffers. This compares what leaves the engine (docs/research/sharc/link-research.md
section 5, the output stage `0x1c244d`'s channel table), after each call of the per-block routine sw 0x1c2712:

- **main**: the main mix L / R (`0x268438`, 64 floats), after the master chain;
- **tracks A / B**: the 16 tracks' stereo blocks after the routing (`0x258f68 + 0x100 t`) and the panned raw tracks
  (`0x259f68 + 0x100 t`), what Overbridge's track channels carry;
- **FX returns**: the three send FX's stereo returns (`0x25b068..0x25b868`);
- **TDM**: the transmit page the block wrote, slots 0..13 of its 32 frames (slots 14 and 15 are our link's), filled
  with a marker at the output stage's call so a word left from the runner's frame (it overlaps the page) is not compared
  as output;
- **records**: the reply page's Overbridge records (`+0x1c..+0xaa0` of the reply buffer, the output stage's third
  argument, read at its call sw 0x1c307b; in the runner the caller's locals are zeros, so the buffer is at 0);
- **track buffers**: the 16 mono buffers at the block's end (as step 4).

**Declared (2026-11-20, the User's yes under the stock-code rule; scratch/mixer-overview.md):** the analog outputs'
words for a main-mix sample at or over full scale. Stock converts the main mix for the codec with FIX BY 31 with
ALUSAT off and then negates the words as integers (the driver, after this routine: sw 0x1c9d3f, 0x1c9e29), so an over
reaches the DAC as about 0 and -1.0 with the wrong sign; the build's wr_pvmix holds the mix to +-DAC_TOP first (a
clean clip). That page is not one of the outputs compared here (the driver runs after sw 0x1c2712); step dacover
(scripts/sharc_dacover_step.py) holds it: every word of a sample under full scale stock's, every over a clean clip.
Everything compared here stays bit-identical (the hold is on the driver's side, after this routine; the levels pass,
sampler.program.levels, only reads). Not checked here: that nothing reads MIX_BUF's held words before the next block's
master mix writes it again (the runner's engine does not write MIX_BUF: its caller's R8 is not the unit's); upstream's
preview and MON have written MIX_BUF in place at the same call since v0.25 / v0.59 without a sign of it [I].

**Declared (2026-12-21, the cue output; the User's decision: "when cue mode is one with overbridge, main/headphone
output become the cue output", the cue screen's OUT = HP MIX; dnfw.sampler.program.cue_out):** the analog outputs'
words (the DAC page, MAIN OUT and the headphones) may differ from stock's while the cue output's words are active
(sampler.machines.CUEOUT_DM 'act' = 1: from a CMD_CUEOUT with its magic and check word until the block it returns to
OUT = MAIN with its gains back at 1 and 0), and only then: the main mix x M + the cued track's A block x C, the gains
moving at most 0.25 a block. That is the driver's side again, after this routine: nothing compared here changes (main,
tracks A / B, the FX returns, TDM 0..13, the records: Overbridge keeps the true main mix). Idle (never on since the DSP's
load, as here: these frames send no command; or OUT = MAIN and home) nothing of it runs and the page is stock's. Proof:
the `cueout` step (scripts/sharc_cueout_step.py): idle, a wrong magic, a wrong check word and OUT = MAIN from idle give
stock's page word for word; the active cases the float32 model's words; TX slots 0, 1 untouched in every case.

**Declared (2026-11-20, the User's option 1 under the stock-code rule; dnfw.waverider.ampsw, docs/design/ui/live-select.md "AMP
ON/OFF"):** a voice slot playing a track whose bit the ColdFire sets in its AMP ON/OFF word (the pool's READY page,
`ampsw.pool_off`: MAGIC | a bit per track whose sound is a drum machine, MACHINEDRUM, SOPHIE, DRUM, PLAITS on BD/SD/HH,
with AMP OFF; csrc/msel/ampsw.c sets no bit for any other track) skips stock's AMP stage and VOL: its buffer, and every
output word it feeds (its track blocks, the main mix, the sends, TDM, the records), may differ from stock's in every
block while that bit is set, and only then. Stock's AMP stage and VOL still run for it (on a scratch buffer), so their
state is stock's. With no word (0, as here: these frames carry only stock machines, and the runner's pool holds no
word), or a word without MAGIC, every output is stock's. Proof: the `ampdsp` step (scripts/sharc_ampsw_step.py): the
OFF slot leaves VOL's loop bit for bit as it reached the AMP stage; ON, every other slot, and a word without MAGIC
bit-identical to the run with no word.

**Declared (2026-11-22, FILTER 2; dnfw.filter2, docs/design/effects/filter2.md; awaiting the User's approval under the stock-code
rule):** a voice slot whose bit is set in FILTER 2's words (the pool's READY page, `dnfw.filter2.design.pool_off`:
MAGIC, then a bit per voice slot whose voice's sound has FILTER 2 ON, and its PAR bit; csrc/filter2 sets no bit for a
sound with FILTER 2 OFF) has its buffer after stock's filter stages (sw 0x1c99b4, before the AMP stage) passed through
filter 2 (SER: the block as filter 1 left it; PAR: the render as it entered stock's chain, crossfaded with filter 1's
output by MIX). That buffer, and every output word it feeds (its track blocks, the main mix, the sends, TDM, the
records), may differ from stock's in every block while that bit is set, and only then. Stock's AMP, VOL and filter
state are stock's (filter 2 writes only the slot's buffer and its own memory). With no words (0, as here) or words
without MAGIC, every output is stock's. Proof: the `f2dsp` step (scripts/sharc_f2dsp_step.py): no words and a word
without MAGIC leave every slot as it reached wr_f2; ON, slot 0 equals the model bit for bit and every other slot is
untouched; wr_f2 gives back every register it uses.

**Declared (2026-12-25, upstream v1.12's PARK, park.asm; the User: "for now we go for" keeping silent stock voices asleep, as 2.0.0
does, and "can we make it a build option": `DN2_PARK`, dnfw.switches):** in the scenario "silence then wake", and only there, with
park.asm in the image (its MASK word, dnfw.waverider.dsp.PARK_STATE_L2 + 8, read after each block of the build's run): (1) while
a voice slot sleeps (its bit set in MASK when the block starts or when it ends), its track buffer may hold a zero of
the other sign where stock's holds a zero, and no other value; (2) from the block after the one that woke it, its track buffer and tracks A / B of the track it
plays into (stock's routing table, VOICE_TRACK; the runner's frames send every voice to track 0) may hold any finite values: its oscillators, noise and smoothed settings stood still while stock's went on; (3) from then on so may what
sums the voices: the main mix, the FX returns, TDM 0..13 and the records. A voice that never slept stays bit-identical in its track
buffer, a track no such voice plays into in its words of tracks A / B, every block, and nothing at all differs before the first wake but (1). Measured 2026-12-25 (440 Hz
tuning, G23): MASK 0x5010 after blocks 7..12, slots 4 and 12 differ from block 14; of the machines' default sounds FM TONE's,
WAVETONE's and FM DRUM's next note is stock's bit for bit and SWARMER's is not (its peaks within 2 %). This takes the place of the
declaration of 2026-12-20 (FX returns within 5.03e-7, 36 record words, one block), measured with every stock oscillator at 0 Hz.

**Declared (2026-12-23, the send reverb's BOOST; the User's decision: "0 +12db ... increments of 3db", "default 0 dB";
dnfw.fdn8.boost, csrc/fxpage):** while the Reverb engine's change word (dnfw.fdn8.design.EX, 0x84000ee8) holds a BOOST step
1..4 in its high byte (csrc/fxpage fxp_words w[6]: the kit's BOOST, H on the Reverb page, not 0 dB), and only then, the send
reverb's output pair is x 2^(s/2) (float32: 1.4142135, 2, 2.828427, 4): the reverb's FX return words (the third pair of
`0x25b068..0x25b868`'s returns), and every output word the return feeds (the main mix, TDM 0..13, the records), may differ
from stock's in every block. The chorus and delay returns, tracks A / B and the track buffers stay bit-identical. With
step 0 (no ColdFire word, as here: these frames send none; every kit saved before 2.0 or never turned) the reverb's
CJUMP lands on wr_rvboost, which JUMPs on to wr_fdn8 exactly as the CJUMP did before, and every output is stock's: this
step checks the build's word is 0 in every block it compares. Proof of the steps: the `boost` step
(scripts/sharc_boost_step.py): step 0 bit-identical to the reverb alone; steps 1..4 the wet x the gain (RMS within 0.1
dB) for the stock reverb, FDN8 and LONG; every register the bus keeps given back.

**The same frames with nothing parked (2026-12-25):** the scenario "a silence and a wake, nothing parked" runs them with
park.asm not run, and nothing is declared there: whatever else the build changes in stock's code must be bit-identical over a
silence and a wake. What a voice that was parked sounds like at its wake is the scenario before it.

Words are compared as bit patterns (NaN included). The frames: every track on a stock machine, random parameter
words on every carried index (machine pages, filter, amp, FX sends, overdrive, ...), random notes and filter types,
trigs spread over the blocks, a few words changed every block (as p-locks and LFOs arrive), a stretch of silence
with the sends up and then a wake, and the frame's FX and master words (after the slots) random. Only what stock's
ColdFire can send: parameter words 0..0x7f00, filter types 0-5, and the two routing knobs on values that select the
stock reverb and delay (0 and 0x200 select ours). Header words other than the notes, levels, machines and filters
stay 0, as in the runner's other frames, but the frame counter at +42 (2026-11-26, link-wd: one more each block, as
the build's ColdFire sends it; scenario `counter` holds that stock's DSP code never reads it: the stock image with it
against the stock image with 0 there, every output bit-identical). Also reported, not required: how many words of stock's L1 state
(`0x240000..0x2c0000`) differ, for the changes that also claim state identity (their own proofs check that). A
control flips one bit of the main mix in the build's run and must be seen.
"""

from __future__ import annotations

import copy
import os
import random

import sharc_waverider_m4 as m4
from dnfw.fdn8 import boost
from dnfw.waverider import dsp, frame as FR
from sharc_f32 import finite, sounds

OUTPUT_CALL_SW = 0x1C307B                       # the engine's call of the output stage 0x1c244d (R12 = reply)
MAIN = (0x268438, 64)
TRACKS_A = (0x258F68, 16 * 64)
TRACKS_B = (0x259F68, 16 * 64)
VOICE_TRACK = 0x257898                  # s16 per voice slot: the track (0..15) it plays into (docs/research/sharc/link-research.md)
FX_RETURNS = (0x25B068, 0x800 // 4)
TX_BASE, TX_PAGE_WORD = 0x2C08E8, 0x268A38      # docs/research/sharc/link-research.md: TX page = base + (DM(0x268a38) << 11)
TX_SLOTS = 14
RECORDS = (0x1C, 0xAA0)
STATE_L1 = (0x240000, 0x2C0000)
OUTPUTS = ("main", "tracks A", "tracks B", "FX returns", "TDM", "records", "track buffers")
STOCK_TYPES = (0, 1, 2, 3, 4)                   # FM TONE, WAVETONE, FM DRUM, SWARMER, MIDI
INDICES = [i for first, last, _ in FR.SLOT_BLOCKS for i in range(first, last + 1)]
FRAME_COPY = 0x25C48C                           # where the engine copies the frame image
# the kit's FX and master words ride after the 16 slots, up to the voice-slot routing map (0xa5a + 2 s) and the
# Overbridge source flag (0xa7a), which stay as the runner's frames have them
TAIL_FREE = list(range(FR.SLOT_BASE + FR.SLOT_STRIDE * FR.TRACKS, 0xA5A, 2))
# the build's own FX are chosen by stock values of two routing knobs (low halves of k 48 and k 40: 0 FDN8 / XDLY,
# 0x200 LONG; dnfw.fdn8.program, dnfw.xdly.program): every frame here keeps them on stock values
FX_TYPE_OFFSETS = (0x25CEB4 - FRAME_COPY, 0x25CEA4 - FRAME_COPY)
TX_MARK = 0x7FC0DEAD                            # the TX page before the output stage: what it writes is what differs
# 2026-12-20 (upstream v1.12's PARK; the User's yes): what may differ, where and when (the docstring's last declaration)
PARK_SCENARIO = "silence then wake"
UNPARKED_SCENARIO = "a silence and a wake, nothing parked"      # 2026-12-25: the same frames with park.asm not run, nothing declared
MAIN_LEVEL, MAIN_LEVEL_ON = 0xA52, 0x6400       # 2026-12-25: the frame's main level, 0 in the runner's frames: the main mix is silent then
PARK_MASK = dsp.PARK_STATE_L2 + 8               # park.asm's PARKED word: bit t, slot t parked
ZEROS = {0x00000000, 0x80000000}                         # +0.0 and -0.0
MIXES = ("main", "FX returns", "TDM", "records")        # what sums the voices


def park_declared(key: str, b: int, i: int, x: int, y: int, masks: list[int], routes: tuple[int, ...]) -> bool:
    """word I of output KEY at block B: stock's X, the build's Y, MASKS the build's park.asm MASK after each block, ROUTES the
    track each voice slot plays into (VOICE_TRACK): True if the PARK declaration allows the difference (the caller applies it
    in PARK_SCENARIO only)"""
    asleep = masks[b] | (masks[b - 1] if b > 0 else 0)
    woken = 0                                       # the slots that slept and woke before this block
    for before, after in zip(masks[:b], masks[1:b]):
        woken |= before & ~after
    if key in MIXES:
        return bool(woken) and (key != "main" or finite([x, y]))
    if key == "track buffers":
        slot = 1 << i // 32
        return bool(asleep & slot) and {x, y} <= ZEROS or bool(woken & slot) and finite([x, y])
    into = any(woken >> v & 1 and track == i // 64 for v, track in enumerate(routes))
    return into and finite([x, y])


COUNTER_OFF = 42                                # 2026-11-26 (link-wd): the ColdFire's frame counter (csrc/stocklink)


def scenario(sound, machines, seed: int, blocks: int, *, globals_random: bool, silence: tuple | None,
             counter: bool = True):
    """frame(b) for one scenario: the same bytes for the stock image and the build. COUNTER (2026-11-26, link-wd): the
    frame counter at +42 as the build's ColdFire sends it (one more each push, from a random start); off: 0, stock's"""
    rnd = random.Random(seed)
    types = [STOCK_TYPES[(t + seed) % 5] for t in range(16)]
    pages = {t: {i: rnd.randrange(0, 0x7F01) for i in INDICES} for t in range(16)}
    notes = [rnd.randrange(24, 96) << 8 | rnd.randrange(256) for _ in range(16)]
    filters = [rnd.randrange(0, 6) for _ in range(16)]
    trig_at = {t: {rnd.randrange(1, max(2, blocks // 2)), rnd.randrange(1, blocks)} for t in range(16)}
    glob = {o: rnd.randrange(0, 0x7F01) for o in TAIL_FREE} if globals_random else {}
    if not globals_random:
        glob[MAIN_LEVEL] = MAIN_LEVEL_ON
    for o in FX_TYPE_OFFSETS:
        glob[o] = rnd.randrange(4, 0x80) << 8
    moves = [[(rnd.randrange(16), rnd.choice(INDICES), rnd.randrange(0, 0x7F01)) for _ in range(6)]
             for _ in range(blocks)]
    c0 = rnd.randrange(1, 0xFFFF - blocks)

    def build(b):
        f = FR.Frame()
        for o, v in glob.items():
            f.put(o, v)
        quiet = silence is not None and silence[0] <= b < silence[1]
        for t in range(16):
            f.header(FR.MACHINE, t, types[t])
            f.header(FR.FILTER, t, filters[t])
            f.header(FR.NOTE, t, notes[t])
            f.header(FR.LEVEL, t, 0x6400)
            f.sound(t, {**machines.get(types[t], {}), **pages[t]})
            if b in trig_at[t] and not quiet:
                f.trigger(t)
        for t, i, v in moves[b]:
            pages[t][i] = v
        if silence is not None and b == silence[1]:
            for t in range(16):
                f.trigger(t)
        if counter:
            f.put(COUNTER_OFF, c0 + b)
        return f.to_bytes()
    # made once, in order (the parameter moves change PAGES as they go): every run reads the same bytes
    frames = [build(b) for b in range(blocks)]
    return lambda b: frames[b]


def tx_page(m2, st) -> int:
    return TX_BASE + (((m2.word(st, TX_PAGE_WORD) or 0) & 1) << 11)


def mark_tx(m2, st) -> None:
    """at the output stage's call: the page it is about to write, filled with TX_MARK"""
    at = tx_page(m2, st)
    for k in range(0, 0x800, 4):
        m2.poke(st, at + k, TX_MARK)


def outputs(m2, st, reply):
    def words(at, n):
        return tuple((m2.word(st, at + 4 * k) or 0) & 0xFFFFFFFF for k in range(n))
    tx = tx_page(m2, st)
    out = {"main": words(*MAIN), "tracks A": words(*TRACKS_A), "tracks B": words(*TRACKS_B),
           "FX returns": words(*FX_RETURNS),
           "TDM": tuple((m2.word(st, tx + 64 * f + 4 * s) or 0) & 0xFFFFFFFF for f in range(32) for s in range(TX_SLOTS)),
           "records": words(reply + RECORDS[0], (RECORDS[1] - RECORDS[0]) // 4) if reply is not None else None}
    return out


# the control: in one block of the build's run, one mantissa bit of the main mix's first sample is flipped as the
# output stage is called (it reads the mix from there into TDM slot 0): the comparison must see it
CONTROL_WORD = MAIN[0]


def fresh(img):
    """IMG with its loaded memory made again: a run's writes reach the image's memory under the snapshot, so a
    second run on the same Image object would start from the first one's leftovers"""
    out = copy.copy(img)
    out.memory = img.memory.__class__.from_stream(img.stream)
    return out


def run(M5, snap, m2mach, m5img, stockimg, sound, machines, blocks: int = 16) -> dict:
    m2, V = M5.m2, M5.V
    plan = [("rotate A, globals stock", 11, False, None),
            ("rotate B, globals random", 16, True, None),
            ("rotate C, globals random", 13, True, None),
            ("silence then wake, sends up", 14, False, (blocks // 4, blocks - 3)),
            (UNPARKED_SCENARIO, 14, False, (blocks // 4, blocks - 3)),
            ("control: one bit of the main mix flipped in the build at block 3", 11, False, None),
            # 2026-11-26 (link-wd): stock's DSP code never reads the frame's bytes 42..43 (the frame counter): the
            # stock image with the counter against the stock image with stock's 0 there, every output bit-identical
            ("counter: the stock image, the frame counter against none", 16, True, None)]
    only = os.environ.get("STOCKOUT_ONLY")          # a name's start: run that scenario alone (while a step is built)
    if only:
        plan = [x for x in plan if x[0].startswith(only)]
    checks, numbers = {}, {}
    for name, seed, gl, sil in plan:
        fb = scenario(sound, machines, seed, blocks, globals_random=gl, silence=sil)
        pair = (("stock", stockimg, fb), ("build", m5img, fb))
        if name.startswith("counter"):                # (the stock image both times: with the counter, then without)
            f0 = scenario(sound, machines, seed, blocks, globals_random=gl, silence=sil, counter=False)
            pair = (("stock", stockimg, fb), ("build", stockimg, f0))
        runs = {}
        park = m4.PARK
        for which, img, fb in pair:
            m4.PARK = park and name != UNPARKED_SCENARIO
            state = M5.init_on(snap, m2mach, fresh(img))
            caps, halt = [], None
            for b in range(blocks):
                cur = {}

                def at_out(r, cur=cur):
                    cur["reply"] = m2.word_reg(r, "R12")   # (0 in the runner: its caller's locals are zeros)
                    mark_tx(m2, r.state)
                def flip(r, at_out=at_out):
                    at_out(r)
                    m2.poke(r.state, CONTROL_WORD, (m2.word(r.state, CONTROL_WORD) or 0) ^ 0x00400000)
                hooks = {OUTPUT_CALL_SW: at_out}
                if name.startswith("control") and which == "build" and b == 3:
                    hooks[OUTPUT_CALL_SW] = flip
                res = M5.run_blocks(state, lambda _b, b=b: fb(b), 1, extra_hooks=hooks)
                if not res.get("ok"):
                    halt = f"block {b}: {res.get('halt')}"
                    break
                state = res["state"]
                st = state.state
                o = outputs(m2, st, cur.get("reply"))
                o["track buffers"] = tuple(res["buffer_bits"][0][t][k] for t in range(16) for k in range(32))
                o["state"] = tuple((m2.word(st, a) or 0) & 0xFFFFFFFF for a in range(*STATE_L1, 4))
                o["routes"] = tuple((m2.word(st, VOICE_TRACK + 2 * (v & ~1)) or 0) >> 16 * (v & 1) & 0xFFFF for v in range(16))
                o["park mask"] = (m2.word(st, PARK_MASK) or 0) if m2.word(st, dsp.PARK_L2_LOAD) else 0
                o["boost step"] = boost.step_of(m2.word(st, boost.EX) or 0)   # (2026-12-23: 0, the path compared)
                caps.append(o)
            runs[which] = {"caps": caps, "halt": halt}
            m4.PARK = park
        s, d = runs["stock"], runs["build"]
        both = s["halt"] is None and d["halt"] is None
        diff, declared = {}, {}
        if both:
            masks = [c["park mask"] for c in d["caps"]]
            for key in OUTPUTS:
                bad, ok = [], 0
                for b, (x, y) in enumerate(zip(s["caps"], d["caps"])):
                    if x[key] == y[key]:
                        continue
                    if x[key] is None or y[key] is None:
                        bad.append(b)
                        continue
                    words = [(i, p, q) for i, (p, q) in enumerate(zip(x[key], y[key])) if p != q]
                    if name.startswith(PARK_SCENARIO) and s["caps"][b]["routes"] == d["caps"][b]["routes"] and all(
                            park_declared(key, b, i, p, q, masks, s["caps"][b]["routes"]) for i, p, q in words):
                        ok += len(words)
                    else:
                        bad.append(b)
                if bad:
                    diff[key] = bad
                if ok:
                    declared[key] = ok
        sounding = both and any(sounds(c["main"]) for c in s["caps"])
        main_finite = both and all(finite(c["main"]) for c in s["caps"] + d["caps"])
        records = both and all(c["records"] is not None for c in s["caps"] + d["caps"])
        state_diff = [sum(1 for x, y in zip(a["state"], b2["state"]) if x != y)
                      for a, b2 in zip(s["caps"], d["caps"])] if both else None
        checks[f"{name}: both images return every block"] = both
        checks[f"{name}: the build's reverb BOOST step is 0 every block (BOOST declared above)"] = (
            both and all(c["boost step"] == 0 for c in d["caps"]))
        if name.startswith("control"):
            checks[f"{name}: the comparison sees it"] = both and bool(diff)
            numbers[name] = {"differing (output: blocks)": diff}
            continue
        checks[f"{name}: the stock run sounds on the main mix (finite, nonzero words)"] = sounding
        checks[f"{name}: the main mix is finite (no NaN, no infinity), every block, both images"] = main_finite
        checks[f"{name}: the reply buffer was found at the output stage's call"] = records
        checks[f"{name}: main, tracks A/B, FX returns, TDM 0..13, records, track buffers bit-identical, every block"] = (
            both and not diff)
        numbers[name] = {"differing (output: blocks)": diff, "halts": {k: v["halt"] for k, v in runs.items() if v["halt"]},
                         "PARK: declared words that differ (output: count)": declared,
                         "the track each voice slot plays into (first block)": s["caps"][0]["routes"] if both else None,
                         "PARK: park.asm's MASK after each block": [hex(c["park mask"]) for c in d["caps"]] if both else None,
                         "stock L1 state words differing per block (reported, not required)": state_diff}
    return {"ok": all(checks.values()), "checks": checks, "numbers": numbers}
