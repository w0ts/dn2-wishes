# FASCIA on the DN2: why it costs twice the runner and gained half (2026-12-25, claude/fascia21, stage 1)

Stage 1 of the User's "look now, before the gate": offline only, nothing shipped changed, the DN2 not touched. Tags: **[M]**
measured (tool named), **[D]** read in the code or a note, **[E]** an estimate. Times CET.

Tool: `scripts/rift_cache_model.py` (new, an analysis tool, not in any build). It runs a genie's text on the host
(`dnfw.rift.packer.execute`, the run `test_rift_packer` holds to the program word for word), records every basic block and
every word moved, and prints per block: instructions, the host model, an I-cache model (16 KiB, two ways, 64 B lines, 27
cycles a line from L2: probe 4's 3.66 against 1.12 cycles a 6-byte NOP, on-demand.md 8.3 [M]), a D-cache model (the same
geometry, 27 to L2 and 112 to DDR, rift-lamp.md "Where the states lie"), branch counts and the instruction stream's
dependences. It reproduces the runner: FASCIA's defaults, held 41,406 (runner 41,444), strike 54,759 (runner 54,289).

    PYTHONPATH=src python -B scripts/rift_cache_model.py FASCIA --blocks 6 --note 72 [--voices 2] [--knob NAME=V]

## 1. What the bench's number is

- **FASCIA's bench row is a strike, not a held note [D].** Its track re-strikes every 0.25 s (`make_kits.py` RETRIG, every
  percussive track), and D is the DSP load's peak over the last half second (`link.c` smp_load_peak; the DSP sends its load
  with every idle packet, at least every other block). So every reading holds a strike block. The 2x came from setting
  that against the runner's held cycles (41,444). Against the runner's strike (54,289) the DN2 takes **1.75 to 2.0 x on 2.1**
  (x1 95,238 to 102,191; second voice 106,762 to 110,571, rc and rc2) and **1.57 to 1.68 x on 2.0.0** (122,476 and 114,286
  against 72,900) [M, the bench's CSVs].
- **Readings this noisy differ by about ±8,000 between runs [M]:** rc and rc2 run the same FASCIA unit (kept text and
  `u_fascia.asm` identical in both trees [M, md5]) and read 102,191 / 95,238 (x1) and 110,571 / 106,762 (second voice).
- **The other machines show the same thing, smaller.** Held, with no re-strike: CONTOUR 22,211 for 12,610 (1.76). Struck: SPALL
  8,625 for 5,525 (1.56), JUNCTION KICK 32,571 for 21,712 (1.50, the factor LAST_STRIKE measured on 2.0: 1.40 to 1.46) [M].
  FASCIA's factor is the highest, and it grew from 2.0.0 to 2.1.
- **"Plays 2 voices" is a count of voices struck at once, again every 0.25 s.** Each strike costs about 100,000 cycles on the
  DN2, and the ask is 106,500: (583,333 - 263,143 idle - 106,500) / ~103,700 + 1 = about 3 by the rule, 2 measured. Held notes
  were not measured. They should fit more voices; how many depends on test M2 below.

## 2. Where a FASCIA strike's DN2 cycles go (defaults, note 72, one voice, its strike block)

| Part | 2.1 (rc, rc2) | 2.0.0 | Tag |
|---|---:|---:|---|
| instructions (the runner's count, 1 a cycle) | 40,982 | 59,388 | M, host run of the unit's text |
| I-cache, line fills (290 / 326 lines of the 18 / 20 KB the block runs, cold) | 7,830 | 8,802 | E |
| D-cache: the voice's state (54 lines in L2), the tables (31 lines in DDR), cold | 4,930 | 4,930 | E |
| the slot's voice chain | ~2,000 | ~2,000 | E, voice-chain.md 17: 25,500 to 36,800 for 16 voices [M] |
| **not accounted for by any of these** | **~48,000** | **~43,000** | E: the DN2's mid reading less the rows above |
| DN2, the bench (mid of x1 and the second voice) | 103,700 | 118,400 | M |

- **The runner's -26 % [M]:** the strike fell by 18,400 instructions, and the memory traffic hardly moved (L2 2,701 -> 2,638
  accesses, DDR 395 -> 395, L1 15,179 -> 14,668). The DN2 fell by about 14,700 (4,000 to 27,000 within the noise). **In cycles
  the DN2 gained about what the runner gained.** The ~45,000 the runner does not count stayed the same, so the gain in percent
  is about half the runner's (-12 % against -26 %).
- **Caches account for 12,800 of it, cold [E].** A held block runs 15,360 B of code (it just fits the 16 KiB I-cache) and
  touches 44 lines of its state and 23 of its tables. A second voice in the same block finds most of them: 3,672 + 1,080
  (model, `--voices 2`). That is not 2x. The voice's state does not conflict with itself in the cache (one slot's 3,968 B, 62
  lines; the model with two voices shows no conflicts). The comb's 0x8200 stride rule does not apply: FASCIA's track runs no
  comb at its defaults.
- **Branches are cheap on the DN2 [E].** 2.1 takes 2,390 fewer jumps and 554 fewer indirect returns a strike than 2.0.0, and
  adds 1,097 hardware-loop turns. At 5 cycles a jump that alone would be 15,000 more gain, and the DN2 does not show it.
- **What does match: dependences [E].** RIFT's code (and the packer's) puts an operation's user right after it. A 2.1 strike runs
  11,249 float results read by the very next instruction and 7,984 loads read within two (2.0.0: 9,758 and 11,001). Over six
  points (FASCIA 2.0.0 and 2.1 strikes, CONTOUR 2.0.0 and 2.1 held, SPALL 2.0.0 and 2.1 strikes), one price of about 4.3
  cycles for each float result read by the next instruction fits every point within ±4,500 (scratch fit, rms 3,600). Other
  pairs fit as well (loads read next at 8.5, hardware-loop turns at 27 with jumps at 11), so the price is **not identified
  offline**. ADI's SHARC+ manual was not reachable from here (analog.com timed out), so no rule is quoted. The DN2 test in
  section 4 measures the price.

**The hottest loop** (`kept/fascia.asm` line 8363, `wr_ufsc_loop_533_e61`; DN2-Rift's `fascia/program.py` mode loop, `fast()`,
the `inp` variant, lines 3233-3249). It is one mode's two-state resonator over the block, two samples a turn, 16 turns, run
for each mode of both bodies (32 entries a block). A held block turns it 512 times: 7,168 instructions (21 % of the block) but 5,632 of the block's
9,824 float-to-next pairs (57 %). 11 of its 14 instructions wait for the one before. At 4.3 a pair it would cost ~31,000 on
the DN2 for 7,200 on the runner [E]. The 40-instruction loop `wr_ufsc_loop_762_i0_e28` (line 3702, a clamp, a Horner
polynomial and a Newton reciprocal, one sample a turn) is next: 1,280 instructions, 640 pairs. 68 % of a held block's
instructions run outside hardware loops. They hold 3,248 of the float pairs and 3,220 of the loads read next.

**Prediction for a held block (not measured on the DN2; M2 below):** 33,711 instructions + 10,433 cold misses = 44,100 if
dependences cost nothing; ~86,000 at 4.3 a pair (2.0.0: 58,700 or ~96,000).

## 3. Fixes, ranked (expected DN2 gain for one voice-block at the defaults; each must stay DN2-Rift's output bit for bit)

The proofs are the ones rift-speed used: `test_rift_fascia_genie.py` (every word of the voice against DN2-Rift's model),
`test_rift_packer.py` (the text against the program, every word, garbage in the scratch), `test_rift_fascia_places.py` (the
arrays' sharing), the runner's `fascia` cases bit for bit, `hwrules`, and broken variants that must be caught.

| # | Fix | DN2 gain [E] | Runner gain | Risk | Work |
|---|---|---:|---:|---|---|
| 1 | **Two modes in one turn of the mode loop** (ours, in `fascia_fast.py` as `Water` and `Driven` are; DN2-Rift's source stays). Each mode's operations stay as they are. The output array is still summed in mode order (o = (o + w_j) + w_j+1), so it is bit exact by construction. One mode's chain then fills the other's waits, and the array's load and store are halved | 15,000 to 22,000 (held ~86k -> ~66k) if section 2's price holds; ~1,500 if it does not | ~1,500 | low for the bits (the proofs above). Code room is tight: 41,438 B of the 41,702 B that keep the state in L2 (`units.MOST`), so +150 to 250 B must be found | ~0.5 day + the proofs |
| 2 | **The packer schedules for the DN2's cycles, not the instruction count**: `sched.py`'s `stalls()` is only a tie-break today, with guessed weights. Give it the prices M2 to M4 measure, and let it take a longer order that waits less. It works on the straight-line 68 % and the small loops | 5,000 to 15,000 | ~0 (more instructions possible) | low (same proofs; the kept text changes, so FASCIA's and CONTOUR's whole rift proofs run) | ~0.5 day, packer runs of minutes |
| 3 | Two samples a turn in `wr_ufsc_loop_762_i0_e28` | 1,000 to 2,500 | ~200 | low | hours |
| 4 | Lamp code in L1 (dsp-room-2026-12-17.md option 3b) | ~6,700 for the first FASCIA voice of a block, ~3,600 for the next | 0 | medium: L1 room, the loader's places | ~1 day |
| 5 | FASCIA's tables (2,804 B) in L2 instead of their record in DDR | 2,600 to 3,500 cold | ~1,500 (the runner charges 10 a DDR read) | medium: a loader change (copy area 2 at LOAD). Possible because lamp ABI 1.1 is not released | ~1 day |

1 and 2 together are the ones that can make FASCIA "much cheaper on the DN2", and only if M2 shows the dependences cost
what section 2 fits. If M2 reads ~45,000 held, the code is fine, FASCIA's held factor is about 1.0 to 1.1, and the
work is in the bench (count held notes too) and the ask. Raising the ask is the guard agent's job.

## 4. The DN2 test (the Wishes session runs it, ≤ 20 min; this agent never touches the DN2)

On rc2 (or the build that goes to the gate), the kit BENCH 7, track 4 FASCIA at its defaults, REMOTE CONTROL ON, the DN2 tools'
Python, a `dn2rift.py layout` file made from this tree. Read only: notes and peeks, nothing saved.

| Step | Do | Read | If 'dependences cost' (section 2) | If 'they do not' |
|---|---|---|---|---|
| M1 (3 min) | hold one note 72, velocity 100 | `dn2rift.py read LAYOUT FASCIA 4 OUT --times 3`: where its areas are | state in L2 (0x20...) | state in DDR (0x81...) is a cause of its own: +20 to 30 % (runner); then fix the plan's order first |
| M2 (4 min) | the same held note, no re-strike, 3 s | the voice's own last cost (fascia_room `LAST`, the stride's second word from the end), 5 reads | **~86,000** | **~44,000** |
| M3 (3 min) | 3 single strikes, 8 s apart | `dn2rift.py frame LAYOUT OUT --times 40`: LAST_STRIKE | ~102,000 | ~54,000 |
| M4 (5 min) | BENCH 6: CONTOUR (track 9) and SPALL (track 10), one note each held 3 s | `dn2rift.py walk LAYOUT OUT --times 5`: COST of their slots | CONTOUR ~23,700, SPALL ~10,600 | ~11,100, ~7,000 |
| M5 (optional, 5 min) | M2 and M4 on the 2.0.0 slot | the same words | FASCIA ~96,000, CONTOUR ~23,400 | ~58,700, ~14,900 |

Every read is a cycle counter, not the half-second peak, so the ±8,000 of the bench goes away. With M2 to M5, the script's
hazard counts give each dependence's price. Those prices are the packer's weights for fix 2, and they decide whether fix 1
is worth half a day. Say when the DN2 is free.

## 5. Not done

No fix is built. Section 2's price is a fit to six noisy points; the SHARC+ manual's own stall rules are not read.
`rift_cache_model.py` reads FASCIA, CONTOUR and SPALL. The other units use text forms the packer's reader does not take (M
registers, `NOP`, `BIT SET`).

## 6. The DN2 test, run 2026-12-25 19:30-19:45 (rc2 7ba91f19 in slot 22; every number [M])

`scripts/fascia_dn2_test.py` (notes and DSP peeks; FASCIA's cost from its own words, WAS/LAST/quiet rest at the stride's
end, since the walk's COST holds only the walk's ~1,300 for a machine with its own room). Note 72, velocity 100, one voice.

| read | DN2 | model (cold caches) | the stall guess of section 2 |
|---|---:|---:|---:|
| FASCIA going block (BENCH 7 T4, defaults) | 45,600-47,600 (D +74 per mille, ~49k) | 44,144 | ~86,000 |
| FASCIA going block (a new empty project) | 46,600-47,500 (D +72 per mille) | 44,144 | |
| FASCIA strike block (7 strikes, both projects) | 71,964-73,209, middle 72,329 | 53,742 | ~102,000 |
| CONTOUR going (BENCH 6 T9) | 24,015-24,710, middle 24,536 (D +38 per mille) | 11,104 | ~23,700 |
| SPALL going (BENCH 6 T10) | 11,084-12,228, middle 11,468 (D +18 per mille) | 6,962 | ~10,600 |

- **FASCIA's held block costs what the model says (+6 %).** The price per dependent pair is refuted: FASCIA has three times
  CONTOUR's pairs and almost no excess. No single count (pairs, loads read next, loops, taken jumps, instructions) fits the
  four points (`fit`: rms 7,000-8,500). CONTOUR (2.2x the model) and SPALL (1.6x) have an excess FASCIA does not; its cause
  is not found (both states are in cached L2: CONTOUR 0x2009f100, SPALL 0x2009f500).
- **The strike block is 72.3k, 18.6k over the model.** Unexplained too (the model has it cold already).
- **FASCIA's own asks are far over its cost:** WAS (the going block's ask) reads 75,600 against ~47k (1.6x); the strike ask
  at the defaults is 106,500 against ~72.5k (1.47x). The bench's 106,762 a voice is the strike every 0.25 s seen through the
  half-second peak, not a going block.
- **A new empty project:** FASCIA asks at 47.4k-49.0k from the frame's start (B 23.8k + 24.3k to the ask); LIMIT 384.1k-388.7k
  (PERIOD 666.9k): LIMIT - start ~339k. The voice rings ~1 s at the defaults even with the key held.

So for FASCIA's voice count the lever is the room's asks (ON_DN2 1.25 and the going estimate), not the code: fix 2 (packer
weights from stall prices) has no measured price to use and drops; fix 1 keeps only its instruction saving (~2-3k a going
block [E]); fixes 4 and 5 (lamp code in L1, tables in L2) keep their model gains (~6.7k and ~2.6-3.5k [E]), which are now the
largest code gains in view.

**Correction (19:58).** BENCH 6 plays its RIFT tracks at heavy panels, not at the defaults, so the CONTOUR and SPALL rows
above compare different panels. At BENCH 6's own panels the model gives CONTOUR 15,549 (DN2 24.3k: 1.57x, +8.8k) and SPALL
8,667 (DN2 11.6k: 1.34x, +2.9k). ORGAN "everything on" is 30.1k against H 27.0k (1.11x), SILT 50.2k against R 47.2k (1.06x),
LIGATURE 25.8k against the dearest panel's R 15.6k. FASCIA's rows (defaults on both sides) stand.

## 7. The code gains built (2026-12-25 evening, claude/fascia21)

| fix | result | held / strike, model [E] | code |
|---|---|---:|---:|
| 5b: tables in L2 | **reverted 2026-12-26** (e45706b3 built it, claude/revert5b took it out, after the DN2 read below): the first FASCIA block after LOAD copied area 2 into area 0 (2,808 B after the cold words); the flag word held the record's address, so a copy also ran over L2 that was not cleared (the runner's) | model 44,144 -> 41,939 / 53,742 -> 50,804; the copy's block once ~7.6k (runner ~10.4k). DN2 [M]: held 45.7-47.6k unchanged, strikes -0.9k (the model's -2.9k) | 41,438 -> 41,136 B; after the revert 41,436 B (main's asks since) |
| 1: two modes a turn | **dropped**: bit exact (a swapped sum order is caught), but -322 instructions a held block (under the 600 asked) for +218 instructions of code (~1 KB, over the 566 B under units.MOST). With R10/R11 the DSL loop's counter, 14 registers are left: the two chains cannot overlap, and the packer reaches 14 instructions a sample for two modes against 13 for the two loops it replaces | | |
| 3: loop_764 two samples | skipped (main): ~0.2-0.3k, once a block | | |
| 4: code in L1 | not built: the second voice of a block is ~4.2k cheaper on the DN2 (the read), so the misses are real; option 3b's blockers (dsp-room-2026-12-17.md section 10) stand | | |

Pool room with 5b (rc2's layout on the DN2: FASCIA's code at 0x200C9100, area 0 at 0x200D3300): area 0 ended at 0x200E3700 of
block B's 0x200E3800. units.MOST (41,702 B of code) still kept it there, with 256 B to spare.

**Why 5b was reverted (2026-12-26, the User).** On the DN2 it gained about 1k cycles per struck voice and nothing for held
voices (held 45.7-47.6k as before 5b; strikes -0.9k against the model's -2.9k). The tables likely stay in the D-cache
anyway [I], so reading them from L2 saves little. For that it took 2,808 B of L2 (area 0) and a one-time ~7.6k block after
LOAD. The revert gives the 2,808 B of L2 back: area 0 is 16 x 3,968 + 256 B again. 91d1f91d (the packer reads and writes
back every RIFT unit's text) stays. FASCIA's asks never had an entry for the copy's block (`asks.py`, `fascia_room.py`), so
none changed.

**CONTOUR's excess, the likely cause [E].** Its voice words (area 0, one 64 B line in L2) are read back 1 to 8 instructions
after a store to the same line, 256 times a block at BENCH 6's panel (92 within 1; `scratch` analysis on the model's trace).
At ~34 cycles each that is 8.7k, the excess. The same price gives FASCIA's held excess (35 such loads, ~1.2k of 1.6k). SPALL
has about 1, so its +2.9k is something else (not found). Branch claude/contour-copy (b8571e61) runs CONTOUR's block on a copy of the voice in the hot L1
area (Engine.copy, as STRATA): +332 instructions a held block, and its unit grows to 4,824 B (units.MOST 4,656). It merges only if the DN2 shows CONTOUR (BENCH 6 T9, held) going
from ~24.3k toward ~16k.

**LIGATURE on the DN2:** its state is in DDR (0x81764000: L2 full, F_FALLBACK), where the runner's R figure has it in L2.
That is a likely large part of its 25.8k. The cache model cannot run LIGATURE (its executor has no M-register steps).
