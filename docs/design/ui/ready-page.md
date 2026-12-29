# The READY page: will this project fit the DSP, whatever is played (2.1.1, design)

The User (2026-12-27): a recipe so users know what they use will fit, "no matter what", in three forms: a points card and
three safe rules on the no-glitch page (`site/glitches.md`, generated), and a live page on the system meter: "going
right we would have a "live" readyness, with indications of what should be reduced to gain". The approved draft:
`worktrees/readiness-design-draft.md` (not tracked). Stage 1 was this note; the User decided its three questions on
2026-12-27 (below: the arrows, the room, the scale), and stage 2 built it: `csrc/meter/ready.c`, `meter.c`'s keys,
`load.c` `load_parts`, `pages.READY_ROOM`, `dnfw.load.ready` and the gate step `ready`.

**Decided (the User, 2026-12-27):**
1. **Arrows:** "Meter takes LEFT/RIGHT". While the meter is on the glass, plain LEFT and RIGHT are the meter's: they
   page between the meter and READY. FUNC + an arrow, an arrow with a trig or TRK held, and UP / DOWN stay stock's.
2. **Room:** "Yes, take 4 KB from MD". `READY_ROOM = 0x1000`, from the MD graphics' room (12 KB to 8 KB with stereo).
3. **Scale:** "Build now, calibrate before 2.1.1". The page and the card use the model's prices now; before 2.1.1 ships
   or the card goes public, main recalibrates them from the DN2 runs after 2.1.0, so READY never ships saying OVER for
   something the DN2 plays clean. **The calibration is one place:** `dnfw.load.points.CALIB` (each kind of model price
   in percent: machine, filter, insert, FILTER 2, once), read by the card and compiled into the firmware
   (`wr_gen.h` `READY_PCT_*`), so recalibrating is a change of those numbers only.
   **(2.2.0, 2026-12-28, the coordinator's ruling B)** each item the DN2 measured costs the higher of the model's x
   CALIB and the DN2's (`dn2_prices.json`, `wr_gen.h` `ready_dn2_*`), and CALIB is lowered where the DN2 priced
   every item: [the DN2's prices](../dsp-load/dn2-prices.md).

## The unit: one voice point

1 point = LOAD_AVAIL / 16 = 296,650 / 16 = 18,541 DSP cycles a block (`table.json` avail; the 15 % margin is inside
every price). A project fits when **the 16 dearest voices it can sound at once** (each track up to its VOICES, DYN up to
16, the dearest first, 16 in all) **plus what runs once** (`load_fx`: our send FX, the FDN8 / XDLY FX inserts, FILTER 2's
fixed part) add up to 16 points or less. `src/dnfw/load/points.py` is the reference: the page card's numbers and the
same sum (`worst`, `left_out`), which the gate step checks the firmware against.

## 1. Is RIGHT free on the system meter?

**Today no key but NO is the meter's.** Since 2026-12-16 (the User: "this page should not be special") `mtr_key` passes
every key to stock with the meter on, the arrows included, and drops only the knob turns and NO's press
(`csrc/meter/meter.c`, `docs/design/ui/meter.md`). So RIGHT is not free: it goes to the page under the meter.

How it was checked (2026-12-27, the 1.12 emulator on the sandbox, main 77d4571e built here, on its own UI snapshot made
from `boot400M`; probe `scratch/ready/arrows_probe.py`, untracked): from each stock page (TRIG, SYN, FLTR, AMP, FX, MOD)
LEFT and RIGHT tapped, once with the meter off and once with it on ([TEMPO] tapped twice, then the arrow, then NO):
pixels changed, the state words (`0x42432a6c`, `+4`, `0x42432a9c`) and `mtr_dropped`.

| page | LEFT / RIGHT, meter off | meter on: dropped | meter on, then NO: the screen against the page before |
|---|---|---|---|
| TRIG, SYN, FLTR, AMP, FX, MOD | 0 px, the state words unchanged, each arrow | 0 (passed to stock) | 0 px |

On stock's parameter pages the arrows change nothing that shows, and with the meter on they pass through to stock
(`mtr_dropped` +0) and leave the page as it was.

What the code says beyond those pages: on our own pages the arrows do act, under the meter too: the SLICE page moves
its slice cursor (`csrc/sampler/slice.c`: RIGHT the next slice, FUNC + RIGHT splits one), PERFORM and TUNE move their
cursors (`perf.c`, `tune.c`), the macro page (`mac.c`), the list popups page (`popup.c`). So today an arrow under the
meter can change a hidden page: the same thing the 12-16 ruling stopped for the knobs.

**Decided: plain LEFT and RIGHT are the meter's while it is on the glass, as NO is.** RIGHT on the meter page shows
the READY page, LEFT goes back; their repeats and releases are dropped with them (the `eat_lo` bits, as NO's). FUNC +
an arrow, an arrow with a trig or TRK held, and UP / DOWN stay stock's as today. Under a stock view of its own (covered),
under a stock dialog, on the numbers page and on the USB black box nothing changes. This changes the 2026-12-16 wording
"every key but NO goes on to stock" to "every key but NO, LEFT and RIGHT" (the User's OK, 2026-12-27). "Plain": no
other key held at the arrow's press (`mtr_key` sees every key's press and release first: `held_lo`, `held_hi`).

## 2. The screen

The READY page takes the meter's box (glass rows 0..53, black; the title bar stays stock's with the load labels), drawn
as the numbers page (`csrc/livectl/usbbox.c` `ubx_draw`) draws its lines: `cv_fill` for the box, stock's `TEXT` with the
grid's label font (`FONT 0x44508ED8`), seven lines 7 px apart (y 47 .. 5). It is a page of the meter, not a notice: no
popup, no box of its own, so the one-popup-layout rule (`msg.c lc_msg_local`) is not involved.

    READY 13.5 / 16                         (or: OVER 18.2 / 16)
    ##################################|...   a 3 px bar, 20 points across 126 px, a tick at 16
    UP TO 3 VOICES LEFT OUT                  (only when over; when ready: 2.5 POINTS FREE)
    T3 FILTER 2 SVF > OFF        +3.4        the three changes that gain the most, each with its gain
    REVERB FDN8 > STOCK          +0.9        (an FX insert: T3 CHOR > OFF; the swaps: T3 A/B/C > STOCK)
    T7 VOICES DYN > 4            +4.0
    LAMPS 24/31 ROOM 61/100                  (2.2.0: the DSP lamps wanted, their room; "!" past either)

- The lamp line (2.2.0, LIMIT22; the User 2026-12-28: "400 KB, measured"): the units the last plan wanted (`lou.c`
  `lou_want`) of the 31 lamp slots, and their ROOM in points of 4 KB, 100 = 400 KB: each unit's code span (32 B) and its
  L2 areas with no DDR fallback, an F_SHARED key's area once at its largest (`ready.c` `room_poll`, its twin
  `dnfw.load.points.room_bytes`). Measured on the real planner (`lou.c` on the host, main 79aac0a7): no project below
  417,056 B was refused in about 23,000 runs (power-on, built item by item, switched); the heaviest project is ~460 KB.
  Over 100 is a warning, not a refusal: POOL FULL on the machine's page says a lamp was refused.
- Figures with one decimal (points x 10, rounded up: never READY by rounding).
- The gains: each the same sum with that one setting changed, in tenths as shown (the sum's tenths before less after). The candidates: a track's FILTER 2 TYPE to OFF (FILTER 2's
  fixed part too when it is the last track with it), its FX insert to OFF, each a/b/c swap back to stock's (BR, OVER,
  SRR), an FDN8 / XDLY FX insert to OFF, our reverb / delay / chorus send to stock's, and a track's VOICES lowered: to
  the most that makes the project fit when one change can, else to half. Fewer than three with a gain: fewer lines.
- Names: the insert names of `ins.c` (exported), the FILTER 2 TYPE names of the overview (`ovw_draw.c` FILTER3), the
  sends as `fdn8/ui.c` and `xdly/ui.c` name them.

Its updates: computed every quarter second (`REDRAW`) while the page is up, in `mtr_poll`'s `big_poll` (the UI loop;
nothing in an interrupt); when a figure or a line changed, one full redraw (as the black box), else nothing. Nothing is
computed while the page is down.

Keys on the READY page: as on the meter page (knobs dropped, NO off, a page key off, [TEMPO] tapped twice off, [TEMPO]
held a second the numbers page); LEFT back to the meter page; RIGHT nothing. The meter turned on again starts on its
first page, as now.

## 3. What it reuses

- **The prices** (`csrc/load/load.c`, already computed every UI pass by `load_poll`): `load_voice[t]` (one of our
  machines' voice, its extras in) and `load_stock[t]` (a stock machine's slot, extras in), `load_fx` (our sends, the bus
  inserts, FILTER 2's fixed part), `f2_slot` (made public), `load_ins` / `load_bus` / `LOAD_SEND_*` for the gains,
  `ins_sel`, `fxs_pick`, `f2_type`, `f2_on`, `rvt_state`, `dlt_state`, `fxp_chorus_type()`.
- **The star counts** (`msel_mstar[type]`, MACHINE SEL's DN2 count, 0 for 16): a starred machine's voice is priced at
  least 16 / MAX points, as the card says (the model's price can be lower than the DN2's count). A RIFT machine (no
  price in the budget) is its init price, `load_ovs_own[type]` + its extras, as the overviews' star (`load_ovs`).
- **The VOICES**: stock's VOICE SETUP calls rec.c already uses (`VC_UI`, `VC_PATTERN`, `VC_OF`, `VC_VOICES`: 0 DYN, n
  locked); DYN counts as 16. MIDI tracks and tracks with no price count no voice.
- **The meter's machinery**: `mtr_key` (the eaten keys), `big_poll`'s redraw paths, `mtr_draw`; `cv_fill` and `TEXT` as
  the numbers page.
- **The same sum in Python**, `dnfw.load.points.worst` / `left_out`, for the gate step and the card.

New: `csrc/meter/ready.c` (the sum, the gains, the drawing; `meter.c` is already 1,130 lines), a few lines in `meter.c`
(`mtr_key`: LEFT / RIGHT; `big_poll` / `mtr_draw`: the page) and `ovw.c` (a double tap starts on the first page).

## 4. The code room

Measured on main 77d4571e (`src/dnfw/mods/waverider_code.json` layout; `dnfw.waverider.pages`, `cpage.HOT`):

| | address | room |
|---|---|---|
| C chunk `.text` end | 0x46abe1e2 | **30 B** to `.rodata`'s start, 0x46abe200 (its window's offset 0x200) |
| `.rodata` end | 0x46acff8d | 1,379 B to `.data`'s start, 0x46ad04f0 (offset 0x4F0) |
| the image's end | 0x46af48b4 | 1,868 B to the span's end, 0x46af5000 (C_SPAN 0xB5000) |

`.rodata` and `.data` sit at fixed offsets of their 2 KiB windows (the D-cache sets, cfcpu2). More than 30 B of `.text`
moves both one window up (+2,048 B): the image would end 180 B past the span. The page needs an estimated 1.2-1.8 KB of
`.text` (the sum and the gains ~0.6 KB, the drawing and the names ~0.5 KB, the keys ~0.1 KB) and ~0.2 KB of `.rodata`.

**Decided: a READY_ROOM of 0x1000 (4 KB) more C span, from the MD graphics' room**, as STEREO_ROOM and XFER_ROOM did
(2026-12-24, 12-25): `dnfw.waverider.pages` `C_SPAN += READY_ROOM`, `MDUI_LOAD` 4 KB higher, `MDUI_ROOM` 12 -> 8 KB (6.8 KB
used). `.rodata` and `.data` then move one window up and keep their offsets in it, so their cache sets are unchanged;
the hot text (pinned at the chunk's start) does not move. Left after the page: about 4 KB - 2 KB - its size. The other
way, trimming 1.2+ KB of cold code elsewhere, is slower and touches features that passed. Main's go came 2026-12-27
(`docs/research/coldfire/memory-map.md` follows it; the `rammap` step checks it).

## 5. The gate step

`ready` (`scripts/emu_ready.py`, added to `ship_gate.py` in the same commit), on the build's own snapshot, fresh machines:
1. the meter on, RIGHT: the READY page (its RAM state), the screen not the meter's; the arrow's press and release
   dropped; LEFT: the meter page back, pixel for pixel the meter page before RIGHT; NO from the READY page: the meter off
   and the page under it pixel for pixel as before the meter (the arrow changed nothing under it);
2. the figures: the firmware's total, its "voices left out" and its three gains equal `dnfw.load.points.worst` /
   `left_out` over the same prices read from the emulator (`load_voice`, `load_stock`, `load_fx`, the VOICES), on the
   init project and with FILTER 2 SVF set on a track (`f2_type`, `f2_on` written as its page writes them): the FILTER 2
   line appears with the model's gain; the lamp line's figures (`rdy_room`) equal `dnfw.load.points.room_bytes` over
   the units `lou_want` names, as lamps.c holds them (2.2.0);
3. a knob turned on the READY page: dropped, the page unchanged; a page key: the meter off and that page as without
   the meter; a double tap: off, the next double tap on the meter page;
4. FUNC + RIGHT and RIGHT with the meter covered (PTN's view up): stock's, as with the meter off;
5. stock 1.12, [TEMPO] tapped twice then RIGHT: the control (stock's own effect, the same screen as ours with the
   meter off).

Runs with it (relevant steps only, no full gate): preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols,
coldfire, overbridge, rammap, boot, bootpoison, machines, engine, fuzz, meter, longkeys, meterkeys, noexits, ready.

## 6. Open

- **The prices' scale (decided 2026-12-27: build now, calibrate before 2.1.1, in `points.CALIB`).** The firmware's prices are the DSP model's. On them a stock
  FM TONE voice is 0.91 point, so 16 FM TONE voices are 14.6 points and any FILTER 2 TYPE on every voice is 21.6: OVER.
  But the no-glitch page says the DN2 plays 16 FM TONE voices with every FILTER 2 TYPE, and with SUB, CHOR or TAPE at
  127. So on the model's prices the recipe says OVER for setups the DN2 plays: safe, but stricter than the DN2. The
  DN2 measurements planned after 2.1.0 (each machine at its worst knobs, FILTER 2, our send FX) are what can calibrate
  it: a change of `dnfw.load.points.CALIB` only (the card and the firmware both read it). Until then the card and the
  READY page use the model's prices; the card takes the DN2's where it measured higher (the inserts, the FDN8 / XDLY
  inserts), the page the model's for those; both take the star counts. A machine priced by its type (stock's, the
  sample machines) counts at most what its DN2 count allows, as the card; one of ours at least that, and more when its
  knobs make the model dearer (the card prices its init sound). A machine with no DN2 count (a wide one nobody
  measured) counts as the fewest any measured machine plays.
- (2026-12-28) Calibrated from the DN2: [the DN2's prices](../dsp-load/dn2-prices.md). The star counts are now the
  fewest voices any measured sound played; our own machines (MD/mnm, the engines, FM+) still wait for their worst-knob
  runs on the DN2 (KNOWN22's kits).
- The ColdFire's own load (sequencer, p-locks, LFOs) is not in the sum: the meter's CPU row stays its measure.
