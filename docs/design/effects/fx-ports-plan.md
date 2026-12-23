# Simple effects on FX 1/3's swaps: RECT, FLNG, FILT and WIDE's AP mode (the plan, 2026-12-12)

The User's decisions (final, 2026-12-12; FILT added the same day: "FILTER, like DJ filter. keep"): **simple effects
offered on FX 1/3's A / B / C swap lists** (inserts.md "FX 1/3's swaps"; `csrc/fxswap/fxs.c`; `ins.c swap_fields`), one
knob each as FUZZ / FOLD / DIST are there, and so also types of INSERT 1, each with its own page:

1. **RECT** (type 14): a rectifier on DIST's path, per voice before the filter. The swap knob (K1) is the rectify amount
   (clean, half-wave, full-wave: the octave up).
2. **FLNG** (type 15): a mono flanger per voice before the filter (not a CHOR mode: CHOR stays exactly as it is). The
   swap knob (K1) is the depth; speed and feedback at Optimist's defaults. Its page: DLY DPTH RATE FDBK, MIX.
3. **FILT** (type 16): Optimist's DJ filter (a TPT state-variable filter), per voice before the filter. The swap knob
   (K1): 64 the dry bit for bit, below a low-pass closing, above a high-pass opening. Its page: FILT RESO, MIX.
4. **WIDE's AP mode**: Wishes' WIDE gets a HAAS / AP switch on place F (K5, as AUTO); AP is Optimist's four swept
   first-order all-passes at a fixed 0.1 Hz. K5 0 is today's WIDE bit for bit. No new knob.
5. No EQ3, no FILT on the bus, no RATE knob on WIDE, DYN and SFLD out (the earlier plan's EQ3 / FILT-on-the-bus and
   CHOR's FLNG mode are dropped).
6. **Icons**: Claude draws the RECT, FLNG and FILT swap icons (17 x 17, 16 steps of the value, in the style of the
   User's eight, `dnfw.fxswap.icons`); the User approves a rendered preview before a build goes to the DN2.

Optimist's sources (GPL-3.0-only, the User's own; read, never changed): `firmware/src/fx/insfx/insfx.c` (`ifx_drive`
IFX_RECT, `ifx_flanger` / `ifx_fl_side`, `ifx_width`, `ifx_ap_coef`, `IFX_PH_A`), `firmware/src/fx/fx.c`
(`tflt_block`, `tflt_run`), `firmware/src/dsp/dsp.c` (`tsvf_coef`), `tools/gen_tables.py` (`CUTOFF_HZ`, `SVF_G`,
`LFO_INC`). Stage 2a (main a0f1bab4) left **4,075 B** of section-7 room. Every number marked *est.* below is an
estimate until the build measured it; the numbers below are measured (2026-12-12).

## Type numbers: 14, 15, 16, and the saved format stays

- **Saved records** (`csrc/inserts/store.c`, 'DN2I' v1): the type is a whole byte (`ins_record` f[0]); `ins_set_record`
  reads a type it does not know as OFF (`f[0] < TYPES`). 14, 15 and 16 are three more numbers; an older build loads
  any of them as OFF (the documented rule). **The saved record format does not change.**
- **The DSP's field 0** (the link's packed records, 7 bits a field: `type | instance << 4`, `design.TYPE_BITS` 4):
  14 and 15 fit the nibble. **16 is sent as field 0 = 16** (nibble 0, bit 4 set). Today a record whose nibble is 0 is
  all zeros (OFF, and MIX 0 = OFF sends the eight fields 0; FUZZ / TAPE's AUTO bit 4 rides on nibbles 1 / 2, the
  FDN8 / XDLY instances on 7 / 8), so a non-zero field 0 with nibble 0 is free: `program.record` reads it as
  **type 15 + (field 0 >> 4)** (16 for FILT; room for six more such types later). The post and bus passes see nibble 0:
  not theirs, as for any voice type. The link packet, `design.pack` and the ColdFire's `ins_words` are unchanged
  (field 0 = 16 is an ordinary 7-bit value).
- **The masks**: `program._is_built` and `program.in_types` take bit `MIN(type, 15)` of a 32-bit mask; with 16 they
  take `MIN(type, 31)` (bit 16 is FILT; bit 15 FLNG), the assert `< 32`.
- **`COST_TAB`** (one word a type) grows to 17 words.
- **The guard's telemetry** (`perc.guard.INS_TSKIP`, 16 words, L1 0x2E1700; the idle packet's units 43..57 carry words
  1..15, unit 42 STEALS; `csrc/meter/skips.c`): words 14 and 15 counted the blocks held out and the bus fades. Every
  unit 0..63 of the packet is taken. **A telemetry change, not a record change**:
  - a bus fade (was 15) counts under its own type (FDN8, XDLY): the meter's "effects dropped" already adds the fades
    to the types' sum, so its figure is unchanged;
  - a block held out (was 14) counts in **word 0** (never sent) and **no longer in INS_SKIPS** (unit 23): otherwise
    `skips.c` ("INS_SKIPS's blocks no type counted = A2 filter voices left dry") would take them for A2 runs. INS_SKIPS
    then counts refusals, fades and the A2 filter voices' dry blocks; the runner reads word 0 for the held-out count;
  - a refusal counts under word `MIN(type, 15)`: words 14 RECT, 15 **FLNG and FILT together** (no 17th word: the
    packet is full). `skips.c` sums words 1..15 as types (`skc_figures`' loop to 16, `skc_type[15]` no longer added
    apart); DIAG's layout (8 words, two counts a word) is unchanged, the meaning of its last two counts changes.
    `insdl`'s TIGHT check becomes "refusals and fades under their types add up to INS_SKIPS".
- **ColdFire tables** (`csrc/inserts/ins.c`): `TYPES` 14 -> 17 (ORDER, POS, BUILT, NAME, LABEL, DEFAULT, ROUTE_OK);
  `ins_kv[16][2][TYPES][6]` 2,688 -> 3,264 B of .data (+576 B). A-Z: OFF CHOR DIST FDN8 **FILT FLNG** FOLD FUZZ GATR
  HARM JUNO **RECT** RING SUB TAPE WIDE XDLY. M.SEL's bands `value x 17 / 128`; INSERT SEL lists 17 (12 on its first
  screen, 5 on its second); `dnfw.waverider.msel.FX_ICONS` gets the three by its rule; the overview names them.
  `design.NAMES`, `program.COST_TAB`, `design.BUILT` take them.
- **FX 1/3's swap list** (`fxs.c` row_type, ROWS 9 -> 12): stock, then DIST FILT FLNG FOLD FUZZ GATR HARM RECT RING SUB
  TAPE (A-Z): exactly INSERT SEL's 2 x 6 grid.

## The effects

Knob values 0..127, p = value / 127 (`program.values`). Labels as on the INSERT page (A M.SEL, H MIX).

### RECT (type 14, before the filter, per voice)

| A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|
| M.SEL RECT | RECT | DRIV | TONE | LOW | PGAIN | AUTO | MIX |

- **Fields** K1 RECT, K2 DRIV, K3 TONE, K4 LOW, K5 PGAIN, K6 AUTO (place k = field k). RECT on K1: the swap's knob.
- **DSP: DIST with a rectifier** (Optimist's RECT is its DIST frame, `fx.c dist_gains`, with the negative half folded up
  before the clip and a DC blocker after: `ifx_drive` IFX_RECT). Wishes' DIST is that frame (`program.fz_loop`, FUZZ's
  loop with DIST's block values). RECT's block values: **c = 1 - 2 p_RECT**, then DIST's with DRIV, TONE from K2, K3 and
  no BIAS (b = 0). One step in the shared loop, after the drive and before the bias: **u = max(u, c u)**. RECT 0: c 1
  (clean DIST at 0 bias), 64: about 0 (the half-wave), 127: c -1 (the full wave: the octave up). For u > 0 it leaves u;
  for u < 0 it gives c u = (1 - r) u with r = 2 p: Optimist's blend `u + r (|u| - u) / 2`, r 0..2, exactly.
  Then FUZZ's cubic clip, its 20 Hz DC blocker (the rectified wave's mean), DIST's TONE, make-up, LOW band back,
  PGAIN (x 2 p, DIST's), AUTO.
- **FUZZ and DIST** set c = 1.0: `max(u, 1.0 x u)` is u bit for bit (1.0 x u exact; u is a multiplier's output, already
  flushed; MAX of two equal words returns that word), so their outputs do not change (the inserts step and
  test_inserts hold them to main's reference). They pay the loop's extra multiply and MAX: +122 a voice slot a block
  on the shared scale (measured: FUZZ 4,834 -> 4,956, DIST 4,894 -> 5,016).
- DEFAULT: RECT 127, DRIV 19 (1x of the peak: Optimist's RECT drive at its low half), TONE 90, LOW 64, PGAIN 64 (unity,
  DIST's), AUTO 0 (off, the rule). RECT joins `design.AUTO_TYPES` and `program.FRESH_TYPES` (DIST's AUTO and its fresh
  first pass) and the quiet skip as DIST. ROUTE_OK 0x1F (AUTO not routable).
- **Swap**: K1 the amount, AUTO on (K6 127), PGAIN 64, the rest DEFAULT (as DIST's swap).

### FLNG (type 15, before the filter, per voice, mono)

| A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|
| M.SEL FLNG | DLY | DPTH | RATE | FDBK | | | MIX |

- **Fields** K1 DPTH (the swap's knob), K2 DLY, K3 RATE, K4 FDBK; the page shows DLY first as the User listed them
  (`ins.c field_of`: place B field 1, C field 0, D 2, E 3).
- **The line**: the instance's TAPE ring (`design.TP_RING_DDR` + 2 KB i, 512 floats, the (voice slot, insert slot)
  instance's own; an instance runs one type at a time, so FLNG and TAPE never share it in a block). Cleared when FLNG
  starts fresh or comes back after a hold, as TAPE's (`tape_ring0`). **No new memory.**
- **A sample** (Optimist's `ifx_fl_side` in float32): d the delay in samples, moved linearly across the block from the
  last block's end to this one's; v = the ring read d back, linear between the two words (`r0 = wp - int(d)`, r1 one
  older); the ring takes x + FDBK v; wet = x / 2 + v / 2 - dc, dc a one-pole on v / 2 (Optimist's DC blocker, ~13.7 Hz);
  out = x + (wet - x) MIX. Each sample writes before the next reads, so delays down to 12 samples need no sub-blocks.
- **The sweep** (the User's 3a): top = 12 + 228 p_DLY samples (0.25..5 ms at 48 kHz); d = top - p_DPTH (top - 12)
  (1 - tri^2), tri Optimist's triangle of the phase (0 .. 1 .. 0), squared as Optimist's ("longer near the short end").
  DLY 127 + DPTH 127: d = 12 + 228 tri^2, Optimist's own sweep (11 + 209 tri^2 at 44.1 kHz). Never under 12.
- **RATE** 0.05 x 100^p Hz (CHOR's law); default 45 = 0.256 Hz, Optimist's `IFX_FL_RATE` (0.05 x 800^(31/127)).
  The phase a state word (32-bit, +32 x inc a block), the delay taken at the block's end.
- **FDBK** 0.85 p (Optimist's 0..0.85, linear). Stable: each read is a convex mix of two ring words, so the loop's gain
  is at most FDBK < 1. Optimist soft-clips the feedback; here it is linear (the voice's input is held to +-4, the loop
  gain under 1: the line is bounded by 4 / (1 - 0.85) = 26.7).
- DEFAULT: DPTH 127, DLY 127, RATE 45, FDBK 64 (0.43); ROUTE_OK 0x0F (the delay is ramped a block, so DLY / DPTH route
  without steps). State: s0 phase, s1 write place, s2 dc, s3 the last block's delay (0: fresh, d0 = d1).
- **Swap**: K1 the amount (DPTH), the rest DEFAULT (DLY 127, RATE 45, FDBK 64), MIX 127.

### FILT (type 16, before the filter, per voice, mono)

| A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|
| M.SEL FILT | FILT | RESO | | | | | MIX |

- **Fields** K1 FILT (the swap's knob), K2 RESO. The name FILT (the FLTR page is stock's filter, a different word).
- **Optimist's DJ filter** (`fx.c tflt_block` / `tflt_run`), v = K1 - 64 (an integer, from the field):
  - v < 0 a low-pass, cutoff index 127 + 1.40625 v (down to 37); v > 0 a high-pass, index 1.40625 v (up to 88.6), on
    Optimist's 0..127 scale `CUTOFF_HZ` = 30 x (16000 / 30)^(index / 127) Hz;
  - the index glides to its target by at most 1.378 a block (Optimist's 1.5 a 32-sample block at 44.1 kHz, the same
    speed in time at 48 kHz); a switch of side starts from open (LP from 127, HP from 0), the state cleared, the LP's
    state seeded with the block's first input (no click under a sounding note; Optimist's seed);
  - back at v = 0 it glides open, then switches off: **off, the slot does nothing (the dry, bit for bit)**. A fresh
    instance starts off (its state zeros), so at 64 it is the dry from the first block.
  - TPT SVF (Simper): g = tan(pi fc / 48000) (sin / cos of the block's phase, `FP.sine`), the damping
    k = 2 - reso x 7600 / (127 x 4096) as `tsvf_coef`, a1 = 1 / (1 + g (g + k)), a2 = g a1, a3 = g a2; a sample:
    v3 = x - ic2, v1 = a1 ic1 + a2 v3, v2 = ic2 + a2 ic1 + a3 v3, ic1 = 2 v1 - ic1, ic2 = 2 v2 - ic2; LP out v2, HP
    out x - v2 (Optimist's). Coefficients once a block (Optimist's), exact tan instead of its table.
- **RESO**: reso = 40 + 70 p (Optimist's FILTER RESO, 40..110: Q 0.71..2.5, no self-oscillation); default **36**
  (reso 60, Optimist's step 3: Q ~0.9, a mild bump).
- DEFAULT: FILT 64 (off), RESO 36. ROUTE_OK 0x03 (the glide smooths FILT; a route across 64 switches side from open).
  State: s0 ic1, s1 ic2, s2 the index, s3 the side (-1, 0, 1).
- **Swap**: K1 the amount, RESO 36, **MIX 127 at every amount** (not 0 at amount 0 as the other swaps: 0 is the low-pass
  closed; 64 is the dry by the DSP itself, so the slot costs a lookup and a compare there once it has glided open).
  The stock knob under it starts where stock had it; `fxs.c` sets it to 64 (the dry) when FILT is picked only if a
  clean path writes the stock cell as a turn would (the ColdFire stage reports which).

### WIDE's AP mode (type 5, after the pan, INSERT 1)

| mode | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| HAAS (K5 0, today) | M.SEL WIDE | WDTH | TIME | BASS | TONE | MODE | | MIX |
| AP (K5 127) | M.SEL WIDE | WDTH | TIME (unused) | BASS | TONE | MODE | | MIX |

- **K5** an ordinary field, a switch as AUTO (a turn right 127 AP, left 0 HAAS; the DSP reads AP above 63). Every record
  before this has K5 0: WIDE's K5 was never on the page (empty label), DEFAULT 0, not routable, and `ins_record`
  saves only the type's own knobs. ROUTE_OK stays 0x0D (MODE not routable); lockable as the AUTO fields are.
- **HAAS** is today's WIDE, untouched: mid m, side s; s' = 2 WDTH s + WDTH x TONE(HP_BASS(m delayed by TIME)).
- **AP**: the delayed mid is replaced by **d = AP4(m) - m**: the mid through Optimist's four first-order all-passes
  less the mid itself (Optimist's own "difference", `ifx_width`); then BASS's high-pass, TONE, x WDTH into the side, as
  HAAS. L = m + s', R = m - s': the mono sum stays 2 m (Optimist puts the all-passed signal on the left and the dry on
  the right; here only the side moves, as WIDE's frame wants). d is 0 at DC: the lows stay in the middle.
- **A stage** y = c u + s, s' = u - c y (the transposed form of Optimist's y = c (u - y1) + u1: the same filter, one
  state word a stage). The four states in WIDE's s0 (HAAS's write place, unused in AP), s3, s4, s5.
- **The sweep**: Optimist's coefficient at the block's middle, `ifx_ap_coef(16384 + tri(ph) / 2)`: Felucca's `PH_A`
  entries 8..24, linear between them, at a fixed 0.1 Hz (`IFX_WD_RATE`). The phase is the DSP's block counter
  (`perc.guard.BLOCKS`) x 32 x inc + 16 x inc (an integer multiply, wrapping as Optimist's 32-bit phase): no state, every
  WIDE AP sweeps together (Optimist's phase also free-runs). The 17 entries are re-made as float coefficients for 48 kHz
  (each entry's break frequency from its Q14 coefficient at 44.1 kHz, then c = (tan(pi f / 48000) - 1) / (tan(...) + 1)),
  72 B (18 floats, `post.WD_TAB`) in the post pass's L1 claim after its scratch (`post.state_bytes`; the claim is
  0x2E3A80..0x2E4050 since the pre claim took 64 B, `design.PRE_CLAIM_END`; WD_TAB ends at 0x2E3EE0).
- **A mode switch starts the insert from silence**, as a type switch does: the post pass's freshness compare (state
  word 7) uses WIDE | (K5 > 63) << 4 for WIDE, so HAAS <-> AP clears its state and ring (HAAS's write place must stay a
  multiple of 32, which an AP state word is not).
- An older build reading a new project: an AP WIDE plays HAAS (K5 ignored), RECT / FLNG / FILT play OFF.

## The levels on FX 1/3 (the swaps' table)

Measured like the other eight (inserts.md "FX 1/3's swaps": the reference, a -12 dBFS saw, 220 Hz, 100 Hz .. 8 kHz,
output minus input in dB at knob 1 / 64 / 127, the swap's record): RECT with AUTO on and PGAIN 64 sits at unity; FLNG's
comb has its own loss / gain (the effect: dry and delayed summed, halved); FILT is 0 dB at 64 by construction and loses
what the filter removes away from it. Measured (`scripts/fxports_levels.py`, in inserts.md's table; held by
test_inserts_fxports for RECT and FILT): RECT +0.1 / +0.1 / +0.1 dB, FLNG -0.4 / -2.9 / -2.0 (over one whole sweep),
FILT -4.0 / 0.0 / -8.0.

## The spans (L2) and section 7 (measured 2026-12-12)

| span | before: start, size, code | now: start, size | code | room over the code |
|---|---|---|---:|---:|
| FDN8 (fdn8.asm) | 0x200AA000, 0x3600, 10,204 B | 0x200AA000, **0x2C80** | 10,204 B | 1,188 B |
| pre (inserts.asm) | 0x200AD600, 0x2890, 9,850 B | **0x200ACC80, 0x2E80** | **11,678 B** (+1,828) | 226 B |
| post (inspost.asm) | 0x200AFE90, 0x1C70, 7,100 B | **0x200AFB00, 0x2000** | **7,626 B** (+526) | 566 B |
| bus (insbus.asm) | 0x200BC000 (sw 0xBDE000), unchanged | | 3,490 B (+32, the type decode) | |

The post span keeps its end (0x200B1B00, DRONE's side blocks) and grows down; the pre span moves down under it into
FDN8's free tail, as it did three times before. `dsp.INS_SW` 0xBD6640, `POST_SW` 0xBD7D80; `design.BYP_SW` and
`INS_ONE_SW` from 0xBD6643; jsend calls `post.juno` at its new address (resolved). Claimed in `test/test_dsp_claims.py`.
Every room above is over the 64-B minimum (`dsp.py`'s check, the 128-B tail included in the code's place).

**Section 7**: the DSP objects grow by 2,386 B (pre +1,828, post +526, bus +32) of the 4,075 left by stage 2a; the
build's own count is in the final report. **No new DDR or L2 data**: FLNG uses the instance's TAPE ring, FILT and FLNG
their state words, WIDE AP its post state words and 72 B inside the post pass's L1 claim; the pre claim's end moved
64 B (0x2E3A40 -> 0x2E3A80) for RECT's word and COST_TAB's three more types.

### Guard bounds (`design.COST`: 1.5 x the model's dearest steady block, measured)

The shared scale (the tests' harness, `scripts/dsp_cost_fx.py`'s: instructions + 4 L2 + 10 DDR), 4 voice slots, the
dearest block of five knob settings each, in INSERT 1 and in swap A (the same code):

| | dearest steady block a voice slot | a fresh instance's first block | bound |
|---|---:|---:|---:|
| RECT | 5,040 | 9,338 | **7,600** |
| FLNG | 5,232 | 12,676 (its ring cleared) | **7,900** |
| FILT | 3,632 | 5,322 | **5,500** |
| FUZZ | 4,834 -> 4,956 | | 4,800 -> **5,000** (x new / old, the 2026-11-14 rule) |
| DIST | 4,894 -> 5,016 | | 4,600 -> **4,800** (the same) |
| WIDE HAAS / AP | 2,374 / 2,304 | | 4,700 (holds) |

On the SHARC runner (the inserts / inspost steps' "pass alone", instructions, (16 voices - 1 voice) / 15, measurement
build 1d6ace8b): RECT 3,198, FLNG 3,156, FILT 1,820 a voice slot (FUZZ 3,154, TAPE 3,720 beside them); WIDE HAAS 1,315,
AP 1,884. Every bound is over 1.5 x its runner cost (FLNG reads its ring in DDR twice and writes it once a sample: the
runner does not charge DDR's wait, the model does).

A first block costs more than the bound, as every type's does (TAPE: 5,892 steady, 13,248 first, bound 7,300): the
fresh first pass is fix5auto's, unchanged here.

## How it is proved

Steps from `scripts/ship_gate.py` (`--list`) and `scripts/gate_sharc.py`, each alone (`--only`, `gate_parallel --steps
--no-full`): never the full gate here; the batch's one full gate runs after the merge.

- **Preflight group**: preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge.
- **SHARC runner**: stockout; **inserts** (+ RECT, FLNG and FILT against the reference on 1 and 16 voices, in INSERT 1
  and in a swap's record; FILT at 64 bit-identical to the dry; FUZZ and DIST equal to the reference as before);
  **inspost** (+ WIDE AP against the reference, a mode switch starting from silence; HAAS unchanged); insbus, mainmix,
  insall, insorder, guard, decode, frame, jsend, fdn8, xdly (spans and entries moved); any step whose inputs changed.
- **ColdFire emulator**: insel, insovw, overviews, msel, readout, matrix, insmove, insowner, meter, fx1swap.
- **Unit tests**: test_inserts*.py, test_inserts_c.py, test_insert_sel.py, test_meter_skips.py, test_inserts_tskip.py,
  test_fxs_icons.py, a model test per new effect, test_inserts_swaplevels.py.

### A reference per effect, held to Optimist's C on the host

Each effect's float32 reference (`inserts.ref.Ref.rect`, `.flng`, `.filt`; `inserts.postref.PostRef.wide` with K5) is
held bit for bit to the DSP by the runner steps above; each is held to Optimist's own C compiled on the host (as
`scripts/gen_juno_golden.py` does for JUNO; `scripts/gen_fxports_golden.py` -> `test/data/fxports_golden.npz`), at
44.1 kHz with Optimist's integers, inside the tolerance its fixed point allows:

| effect | Wishes' reference | held to (Optimist, host-compiled) |
|---|---|---|
| RECT | `Ref.rect` (DIST's path with c) | `ifx_drive`'s IFX_RECT blend over a sweep of u and r: `max(u, c u)` = `u + r (|u| - u) / 2` (the algebra plus the sweep); the chain in shape (a sine at RECT 127 comes out at 2 f; DC near 0 after the blocker): the drive and clip laws differ by design |
| FLNG | `Ref.flng` | `ifx_fl_side` (share full, feedback 0 and 0.43): the same sweep at DLY 127 / DPTH 127 / RATE 0.256 Hz, -20 dBFS (below its soft clip) |
| FILT | `Ref.filt` | `tflt_block` + `tflt_run` (TFLT_FINE) with `tsvf_coef`, reso 40 and 61: LP and HP at several knobs, the glide, the side switch's seed, back to off |
| WIDE AP | `PostRef.wide` with K5 | `ifx_width` (WIDE_FINE) at its fixed rate: our d against its y - x, Optimist's PH_A at 44.1 kHz |

## Stages

1. This note.
2. The DSP part on `claude/fx-ports`: references and tests, the code, the spans moved, the runner checks; the relevant
   runner steps alone; the measured bytes, costs and bounds replace the estimates.
3. The ColdFire part (a branch merged into `claude/fx-ports`): ins.c tables, pages, readouts, INSERT SEL, the swap list,
   the three icons and their preview, the overview, skips.c; the relevant emulator steps alone.
4. Merge (relevant steps passed), then the batch's one full gate on the build for the DN2 (the coordinator's).
