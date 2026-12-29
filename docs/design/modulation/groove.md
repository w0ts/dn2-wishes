# GROOVE (2.2.0)

A weight a step in place of swing: the pattern's steps are pushed and pulled inside a cycle that keeps its length.
Re-implemented from Overtone 2.3's README description only (its source is not readable; Overtone is AGPL: no code,
values, text or pictures of it are used). The arithmetic is `dnfw.groove` on the host and `csrc/groove/rt.c` on the
DN2, the same integers.

## What it does

- A cycle of **LEN** master steps (1..16). Each step has a **weight** 1..96; 24 is straight. Step `j` of the cycle
  starts at `LEN x (W0 + .. + Wj-1) / (W0 + .. + WLEN-1)` master steps into the cycle, in place of `j`. A track step
  that falls inside master step `j` moves by the warp there, linearly inside the step, so every track (any length, any
  scale, per pattern or per track) hears the same time warp.
- The cycle runs on the sequencer's global position since PLAY (`0x42c5b9d0` steps, `0x42c5b9d4` ticks): it does not
  restart at a pattern's loop or a track's own length.
- **DRIFT** 0..127: a nudge of each master step, fresh every cycle, up to a quarter of a step either way at 127, the
  same for every track at that place (a hash of the cycle and the step: repeatable).
- The step's offset takes **stock swing's place**: the builder's swing out (the tick's `96(%sp)`), which stock adds to
  the record's base time, its queue time and the step's callback. So the note, its micro timing (added after),
  retrigs and note length all move together. With GROOVE on, the pattern's SWING does nothing.
- **Never before now:** a step is built one step ahead; an offset that would put its base or queue time before the
  tick's now is clamped to now (`gr_clamped` counts them).
- **Off** (the pattern has no GROOVE field): stock's swing, the sequencer's every time stock's bit for bit (gate step
  `groove`, scenario `off` against `--stock`).

## Presets (ours)

OFF (no field), STRT, S54 / S58 / S62 / S66 / S71 (16ths: the first of each pair that % of the pair, LEN 2),
E54..E71 (the same on 8ths, LEN 4), PUSH (the off 16th early: 44 / 56), SHFL (2:1, a triplet shuffle: 64 / 32), LAZY
(26 / 25 / 24 / 21: each 16th of a beat later than the one before, the beat in time). A weight edited: CUSTOM.

## Stored with the pattern

The **pattern's wishes record**, tag **`WT_GROOVE` 0x0201** (a pattern's fields are 0x02xx, a kit's 0x01xx): 20 bytes,
version 1, LEN, DRIFT, PRESET (255 edited), 16 weights. No field = OFF. A field this build does not play (a later
version, a weight 0) is OFF here and kept byte for byte. It travels with the pattern as every pattern record does
(copy, pattern SAVE / LOAD, the project, Total Recall's pattern records: `csrc/recall/collect.c`). **An edit reaches the
stored pattern at stock's next save of it** (as the chorus TYPE in the kit's record, `docs/design/effects/inserts.md`):
a GROOVE edit alone, with no save after it, is lost at power-off.

## The page

**[PTN] held + [TEMPO]** opens it (taken before the meter's [TEMPO] taps; stock gives [PTN] + [TEMPO] no meaning);
[NO] closes it; a page key closes it and opens its page; the [TRIG]s, [PLAY], [STOP], [RECORD], KEYBOARD, FUNC and
[PTN] stay stock's. It edits the playing pattern.

| control | does |
|---|---|
| bars | the LEN steps, each its weight's height, a notch at the straight height; past LEN a dot; the cursor underlined |
| E (W..) / [UP] [DOWN] | the cursor step's weight |
| F PRST | the presets |
| G DRFT | DRIFT |
| H LEN | the cycle's length |
| [LEFT] [RIGHT] | the cursor |
| [YES] | the cursor's step back to straight |

## ColdFire

- `csrc/groove/hooks.S` `gr_tick`, a `jmp` at **0x400da0e0** (`move.l 0x42c5b9a8,%d6`, reached for every track whose
  step starts, a record or not, after the builder and the micro timing's scaling): with a table and a record, it
  calls `gr_offset(d4, micro, swing)` and writes the answer into `96(%sp)`, then replays the instruction. Off: two
  tests and the replay. Guards in `coldfire.py` `GROOVE_GUARDS` (the readers of 96 / 92(%sp) after it).
- `rt.c` (resident): `gr_offset`, 32-bit integers (`x * num / W` split so nothing overflows), the two tables
  `gr_tabs` and `gr_cur` (one long written: the tick sees the old table or the new one). A table that is not the
  playing pattern's (a switch the UI pass has not seen yet) gives stock's swing.
- `page.c` (cold half): `gr_poll` lays the playing pattern's field out whenever the pattern or a record changed
  (`wish_edits`); the page's keys (`gr_key`, `rec.c smp_ui_pop`) and drawing (`gr_draw`, `page.c wr_screen`).
- Cost: off, the tick runs 2 more instructions a built step; on, `gr_offset` once a built step (two divides).

## Known limits

- PLAY's first step (built by `0x400d907a`, not the tick) and a pattern switch's first step keep stock's swing; at
  position 0 the groove's offset is 0 anyway (DRIFT aside).
- The page edits the playing pattern, not a pattern being cued.

## Gate

`groove` (`scripts/emu_groove.py`): stock's tick, the build's hook; every built step's queue, base and callback time.
`off` = `--stock` bit for bit; `on` (through the page's keys: S62, DRIFT 20) and `clamp` (LEN 2, weights 1 / 95, per
track, the clamp reached) as `dnfw.groove`; negative controls: the same traces against a wrong groove mismatch, and `on
--stock` must fail its check. Unit: `test/test_groove.py` (the arithmetic exact, the C's presets and constants).
