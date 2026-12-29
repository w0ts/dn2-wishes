# selas's encodings against ADI's (2026-11-12)

selas (selache, github.com/js216/selache, GPL-3.0; docs/research/sharc/sharc-selache.md) assembles every object of ours. On
2026-11-12 the runner's decode step showed it writing `MODIFY(I4, M4)` as `0x04240F800000`: selache's
"standard Type 7" layout (I 37:35, M 34:32, condition 27:23, bit 39 clear), a pre-SHARC+ one. In SHARC+ (VISA)
code a Type 7 word with bit 39 clear is the 32-bit Type 7b, so the DSP reads those bytes as
`if gt i7=modify (i0,m1)` (it would rewrite I7, the stack pointer) and the last 16 bits as another instruction.
ADI's own `i4=modify (i4,m6)(nw)` (Digitone II OS 1.12, sw `0x1c04bf`) is `0x04BF30000000`: condition 37:33,
Is {32, 31:30}, Mm 29:27, Id xor Is 26:24, bit 39 set. Nothing shipped used MODIFY (the FDN8 circular-buffer work,
docs/circ-unit-test.md, was the first).

## The fix

- **`tools/selache/0001-sharc-plus-type7a-modify-nw.patch`** (on selache 2b26d3b): `Id=MODIFY (Is,Mm)(NW)` and
  `MODIFY (Is,Mm)(NW)`, with or without a compute, are a new instruction (`DagModifyNw`) in the SHARC+ layout;
  in VISA code a MODIFY without `(NW)` keeps its 32-bit Type 7b (which matches ADI's, e.g. sw `0x1c0724`
  `if ne i5=modify (i4,m0)` = `0x04210193`) and is refused where it would be written as 48 bits; a destination
  other than the source without `(NW)`, silently dropped before, is refused. A selas test holds four forms to
  ADI's words. selache's own tests pass (its one failing doctest fails without the patch too).
- **`tools/selache/apply.sh SELACHE TARGET`** applies our patches to a selache checkout (idempotent) and
  rebuilds selas: on the farm `tools/selache/apply.sh $BENCH/Z/selache $BENCH/tools/selache-target`.
- **`sharc_waverider_m3.check_modify`**: every generator's assembly (`_selas`) refuses a MODIFY in any form but
  `Id=MODIFY (Is,Mm)(NW)`, and holds its bytes to the SHARC+ word computed apart (`modify_nw_word`), whatever
  selas the bench has.

## The cross-check: `scripts/selas_form_check.py STOCK.syx [--selas PATH]`

(On the bench: `runq.py submit --kind runner -- python scripts/selas_form_check.py {STOCK112}`.)

- **(a) ours, read back**: every object the build loads, decoded by selmap, against its source line (the
  runner's decode step covers only PERC, the sample machines, block_count and ping).
- **(b) each form against ADI**: every instruction form our objects use, and up to three stock instructions of
  that form assembled by selas: the same bytes, or bytes selmap reads as the same instruction (a variant), or a
  mismatch.

Today's code (rr-v0.48-ours-1.12 1c76fad3, bench selas and patched selas alike): (a) 17 objects, 54,356
instructions, **0 disagreements**; (b) 118 forms, **0 mismatches**, 272 instances the same bytes, 27 variants,
4 Type 6b shifts by an immediate (`fix_shift_imm` corrects them after selas), 9 forms stock never uses. The
variants: selas writes `comp`, `float`, `trunc`, `and`, `r=dm(i,m)`, `nop` in their 16/32-bit VISA forms where
ADI's code has 48 bits (both valid); and the stock "jumps" it was held to (`jump 0x3e7800`, `if ne jump
0x0f0000` ..) are data in the code blocks decoded as code (targets outside any code), so their extra bits say
nothing. The 9 forms with no stock counterpart (`r=r*r (ssf)` x220, conditional `pass` and `+`, ASTAT's
absolute load, a few multifunction compute + load forms) are held only by (a): selmap reads them as written.
Retired objects (Waverider's `reader`, `machine5`) read back wrong in places (`R0 = DM(I4, M0)` as
`m2=dm (0x14,i4)`) and are not loaded by any build.

SIMD forms (engine-layout's branch `simd`) need this check before they ship.

## Multifunction (multiply + ALU in one instruction): patch 0002 (2026-11-13)

`tools/selache/0002-sharc-plus-multifunction-float-categories.patch` (applied by `tools/selache/apply.sh`, which now
also runs its tests and, given a third argument, rebuilds selmap from the patched decoder). Against the ADSP-2156x
programming reference's Table 12-12 (digikit's `sharcspec/compute_table.json`, `multifn_mul_alu`):

- **selmap read the float categories as fixed-point MRF forms.** `F12 = F0 * F7, F8 = F8 + F12` (category 011000)
  printed as `F12 = MRF + F0 * F7 , ...`; the gate's decode step stripped the `MRF +` to compare. Now: the float
  categories 011000..011111 read as `Fm = Fx * Fy` with their ALU half (+, -, FLOAT BY, FIX BY, average, ABS,
  MAX, MIN); the fixed-point rows 0001xx..0101xx as the table gives them.
- **selas encoded the float average as 011010 (FLOAT BY) and the fixed-point rows one category low**, and read
  no MIN / MAX. Now: average 011100, MAX 011110, MIN 011111, the fixed rows 0001xx..0100xx; an MRF form in float
  is refused (the float multiplier has none).
- **selas dropped a multifunction's ALU half in silence** when its operands were outside the groups (multiplier
  F0-F3 x F4-F7, ALU F8-F11 and F12-F15): the line's error made the parser read it as another form, the
  multiply alone. Now a line whose second half is an ALU operation is a multifunction or an error.

What we emit (`dsl.Prog.par`, float + and - only, its own check `dnfw.perc.mf.verify`) was already right with the
old selas; the fixes are for selmap's reading and for the forms not yet used.

**Proof** (runq, the patched selas and selmap as `DNFW_SELAS` / `DNFW_SELMAP`, a tree whose Monomachine engines use
multifunction): the tree regenerated and assembled with the patched selas (every multifunction line's field
checked by `mf.verify`); `selas_form_check.py`: (a) 17 objects, 54,789 instructions, 0 disagreements (the
multifunction lines now read as written); (b) 126 forms, 287 matched against stock's bytes, 0 mismatched, among
them all seven multiply + add / subtract forms our code uses (alone, with a DM store, with a DM load, through an
offset or a modifier); the runner's decode and Monomachine steps PASS. selache's own tests: selinstr 152,
selas 173 (and 12 new ones on these forms) pass; its one failing doc test fails on the unpatched checkout too.

The shared bench toolchain is not updated by this commit: run `apply.sh` there once the integrator says so.

## Multifunction: the corpus, patch 0003, the wrapper and the gate check (2026-11-21)

**The corpus** (`scripts/mf_corpus.py STOCK.syx --digikit DIGIKIT/tools --skill SKILL/scripts --synthetic 20`, on the
farm with selas and selmap built from tools/selache): stock 1.12's code ranges walked by selmap's lengths, every
instruction digikit decodes with a compute field whose bit 22 is set (2,851 words; a linear walk, so some are data):
each read by digikit, by selmap, by complex-ping's `visa.compute` and by `dnfw.perc.mfcodec` (a third decoder and
encoder written from PGR Table 12-12; `test_perc_mfcodec` holds it to digikit's `compute_table.json`), then
re-encoded by selas twice: selmap's whole line (stock's bytes, or bytes selmap reads the same), and the compute
alone (its field against stock's, on the bits the operation reads, `mfcodec.care`). Plus 20 random fields of every
multifunction category, assembled from mfcodec's text and read back by all three, and 15 lines selas must refuse.

What it found, with patches 0001 + 0002 (the bench's selas of 2026-11-14):

| form | selas | decoders |
|---|---|---|
| float `Fm = Fx * Fy, Fa = FLOAT Rx BY Ry` / `Ra = FIX Fx BY Ry` / `Fa = ABS Fx` (011010, 011011, 011101) | **accepted and written as the multiply alone, in silence** (20/20 synthetic; stock's own in types 1a, 2a, 3a, 5a) | agree |
| multiply + dual add/subtract, the subtract's operands | **never read**: `F9 = F8 - F2` assembled as `F9 = F8 - F12`, in silence | agree |
| 64-bit pairs `F1:0 = F1:0 * F5:4, ...` | read as SIMD notation (`F1:0` -> F1: selache's documented reading), so a different 32-bit operation | - |
| fixed `Rm = MRF - Rx * Ry (SSFR)` (0101xx) | refused (safe) | agree |
| every other float form (+, -, average, MIN, MAX), every dual (fixed and float), every fixed MUL/ALU form | ADI's field, in every instruction type stock uses them in | selmap = digikit = visa = mfcodec, stock and synthetic |

Seen on the way, not multifunction (no object of ours uses them; v0.66.1 scanned, 2026-11-21): selas writes a
compute + ureg move (type 5a), a compute + indirect jump (type 9a: the compute dropped to a 4-byte word), an
`IF .. JUMP (PC, ..), ELSE compute, move` (type 10a) and a type 3 move of an S or B register (bit 40 / 32) other
than ADI does. selmap cannot print an MR data move (`multi opcode 0x00`) and prints the fixed dual's `(SSFR)` as
`(ssf)` (text only: no bit carries it). digikit and selmap disagree on 32-bit (type 2a short) words with bit 22 set;
selas never writes a multifunction in 32 bits (every synthetic one is 48), and `mf.verify` requires 48.

**Patch 0003** (`tools/selache/0003-sharc-plus-multifunction-convert-abs-dual-operands.patch`): FLOAT BY, FIX BY and
ABS as the ALU half (float only; FIX's result an R register) encoded as Table 12-12 gives them; a line whose ALU
half reads as FLOAT / FIX / ABS / an average is a multifunction or an error; a dual's subtract must read the add's
two operands. selache's tests pass (selas 152, selinstr 173; new cases on stock's own words, e.g. sw 0x1c101c
`f7=f0*f7 , r7=fix f11 by r15`). With it the corpus has no multifunction field selas writes differently from ADI,
the synthetic categories all agree, and the 15 must-refuse lines are refused. The bench's shared selas does not
have 0003 yet (`apply.sh` there when the integrator says so); the wrapper below keeps a build safe either way.

**The wrapper** (`dnfw.perc.mf.verify`, run by every `sharc_waverider_m3._selas`): any source line with two compute
operations (`mf.classify`, by its text) must be a form in `mf.PROVEN` — the float multiply with +, -, average,
FLOAT BY, ABS, MIN, MAX, and the float dual add/subtract, the categories digikit's emulator runs (so the SHARC runner
can prove a rewrite) — with no condition and at most one DM load / store through I0..I3; it must assemble to 48
bits and carry exactly the field mfcodec computes from the text. FIX BY (digikit does not run it), every fixed-point
form (digikit runs none) and register pairs are refused.

**The gate check** (`scripts/gate_mf.py BUILD.syx DIGIKIT`, in ship_gate's `hwrules` step as "DSP multifunction
words"): in the build's own section 7, every object of ours (its committed bytes, at its load address): each
multifunction line is a proven form, 48 bits in digikit and in selmap, digikit's field the text's, selmap's text the
text's compute; and no other word carries a multifunction field. v0.66.1 (934b798b): PASS, 17 objects, 503
instructions. One bit flipped in a register or the category of an inspost word: FAIL, naming the line.

XOR (asked the same day): stock 1.12 uses `Rn = Rx XOR Ry` 69 times (67 as the 16-bit short compute); selas writes
all 69 as stock's bytes; selmap and digikit agree; digikit's emulator runs both forms (ALU 0x42, short 1110).

## Register-indirect CALL: not usable (2026-12-12, the load probe)

The runner's ISA decodes selas's bytes for these lines as follows [M]:

- `CALL (M14, I12);` gives 0x087F303F, Type 9b with b=0 and a=1: `JUMP (M14, I12) (LA)`.
- `JUMP (M14, I12) (LA);` gives 0x083F303F: the (LA) is dropped.
- `.NOCOMPRESS` `CALL (M14, I12);` gives the 48-bit 08BE34000000, Type 9a with b=1, but j=1 (DB) and I8, not I12.

On the DN2, probe 3's `CALL (M14, I12)` behaved as the JUMP (LA): the called code's RTS returned two levels up. It
matches the runner. Our code calls through direct `CALL addr` only. `ldprobe.check_branches` refuses the indirect
form in the probe. Fixed by patch 0005 (below).

## Branch fields: patch 0005 (2026-12-29)

**What selas did [M]** (each word decoded with digikit's table of the SHARC+ PRM's figures,
`tools/sharcspec/decode_table.json`; the classic PGR rev 2.4 pp. 455-459 has the same bits):

| line | selas wrote | read by the DSP as |
|---|---|---|
| `JUMP (M14, I12);` (48-bit) | 0x083E34000000: PMI at 26:24 | `JUMP (M14, I8) (DB)` |
| `JUMP (M14, I13);` (48-bit) | 0x083E35000000 | `JUMP (M14, I8) (DB) (CI)` |
| `CALL (M9, I10);` (48-bit) | 0x08BE0A000000 | `CALL (M9, I8)`, E (ELSE compute) set |
| `CALL (Mm, Ii);` (32-bit) | B in bit 38 (A) | `JUMP (Mm, Ii) (LA)` |
| `RTI;` | 0x0ABE00000000: X at 39 | `RTS` |
| `RTS (LR);` | LR at 25 (E) | `RTS`, E set |

`JUMP (M14, I12) (DB);` came out right by chance: DB was written in bit 32, which is PMI's top bit. The 32-bit
`JUMP (Mm, Ii)` and every direct `JUMP` / `CALL` (Type 8a, absolute and `(PC, n)`) were right. selas writes the 48-bit
Type 9a in `.NOCOMPRESS` code and in a DO loop's body (where it writes every instruction 48-bit), and when the index
is I8-I11. A compute after `JUMP (Mm, Ii),` was dropped; so were `(LA)` and `(CI)`, and `(DB, LA)` lost its DB.

**Patch 0005** (`tools/selache/0005-sharc-plus-branch-fields.patch`, on 0001-0004): Type 9a written field by field
(B 39, COND 37:33, PMI 32:30, PMM 29:27, J 26, the compute 22:0); Type 9b with B in p1 bit 7; RTI as 0x0B (X 40),
LR in bit 24; both decoders (selinstr's 48-bit and VISA, so selmap) read the same fields. The parser refuses what it
does not encode instead of dropping it: an index outside I8-I15 / M8-M15, `(LA)`, `(CI)`, `(DB, LA)` and a compute
after an indirect branch. Its test (`test_every_branch_form_matches_the_manual`, run by `apply.sh`) assembles every
JUMP / CALL / RTS / RTI form, 48-bit and compressed, with and without (DB) and a condition, and holds each word to
the manual's fields written out in the test, and two to stock's own words (0x083F30000000, 0x083F34000000).

**What it changes [M]** (the build and every release lamp packed once with selas 0001-0004 and once with 0001-0005,
the same tree, main db6f85ce): the build is byte for byte the same (its DSP objects are committed), and so are 11 of
the 13 lamps. Only the two lamps whose units are `.NOCOMPRESS` change: **Voyce** and **Waverider** (2.2, not
released), each in its return to the RIFT walk (`JUMP (M14, I12);`). Neither has shipped: no released build or lamp
(1.x, 2.0.0, 2.1.0) holds the bad word `0x083E34000000` / `0x083E35000000` (searched in each build's sections and
each lamp file).

**The benches now check where the return lands.** The SHARC runner takes a delayed `JUMP (Mm, Ix) (DB)` for the
compiler's return and halts on it when no call is on its stack, so `voyce_genie_check.py` and
`waverider_genie_check.py` accepted a halt on the unit's own return and never saw where it went. Both now require
the halt on the stub's RTS (RET_WORD + M14), which only a jump through I12 reaches. `lampise_check.py` and THRU's
check already did.

## Short-word loads (SW) / (SWSE): patch 0004 (2026-12-27, the Voyce genie's 16-bit sound)

**What selas did:** it dropped every width qualifier in silence. `R1 = DM(I5, M6) (SWSE)` assembled as a plain 32-bit
word load (the 48-bit Type 3a has no width bits; the width lives only in the 32-bit VISA Type 3b / 4b / 14d forms).
Found by the Voyce genie's 16-bit sound (scat1 differed from the model from block 9 on).

**Patch 0004** (`tools/selache/0004-sharc-plus-type3b-short-word-width.patch`, on 0001-0003):
- `ureg = DM(Ii, Mm) (SW|SWSE)` and `DM(Ii, Mm) = ureg (SW)`, DAG1, I0..I7, M4..M7, either operand order (post / pre
  modify), conditional or not, are a new instruction (`UregDagMoveShort`) with only its 32-bit Type 3b word:
  010 31:29, u 28, i 27:25, m 24:22, cond 21:17, g 16, d 15, l 14, ureg 13:7, 01111 6:2, w 1, x 0, with (l, x, w) =
  SW (1, 0, 0), SWSE (1, 1, 0) (digikit's `sharcspec`, the SHARC+ programming reference). A selas test holds seven forms
  to ADI's own words (stock 1.12, e.g. sw 0x1c2940 `r1 = dm (i5, m6) (swse)` = parcels 0x5BBE 0x40BD).
- Every other form with these widths (a compute beside it, an immediate offset, DAG2 / PM, M0..M3, an SWSE store) is
  refused, never assembled without its width. M0..M3: stock's words with bit 24 clear read as M0..M3 in digikit and as
  M4..M7 in selmap; nothing decides which, so they are left out. (BW), (BWSE) and (LW) are untouched (still dropped:
  voicechain/driver.py works around BW).
- The word is emitted even in `.NOCOMPRESS` and in a DO loop body, but **never as one of a DO body's last two
  instructions** (refused there). Measured on stock 1.12 (a linear walk of its code blocks by digikit's lengths): 180
  DO loops, 61 with 16/32-bit words in the body, 14 with Type 3b SW or SWSE; the last two instructions are 48-bit in
  all 180. selache forces every DO body to 48 bits after a hang on an ADSP-21569 whose compressed instruction was the
  loop's last; this patch keeps that for the end and allows what ADI's code does before it.
- selmap's decoder (selinstr) is unchanged: it still prints SWSE words without the suffix.

**The recheck (every existing object the same bytes):** a DNFW_SELAS shim ran the bench's selas and the patched one
on every call and compared the outputs: every DSP generator of code-fresh (voicechain, ampsw, fdn8, inserts, perc,
ping, smp, xdly, waverider_sharc, mbx, loader) and every 2.1 lamp packer (11 lamps): 633 selas calls, 231 distinct
sources; the only 4 that differ are the Voyce genie's unit (its SWSE loads, the reason for the patch): **227 existing
sources, 0 differ**; the committed objects regenerate unchanged. `selas_form_check.py` gives the same report with
both selas ((a) 27 objects, 22,982 instructions, 146 disagreements; (b) 190 forms, 7 mismatched: the tree's state
today, not this patch's).

