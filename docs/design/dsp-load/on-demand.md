# 2.0: DSP code loaded on demand

Branch `claude/dsp-ondemand` (long-lived; main is merged in, never the other way until the User decides). Status
2026-12-12: stage 1. This note holds the design, the probe build that answers what no emulator can, and the findings
behind them (the DSP's 1 MiB boot buffer, the SHARC manuals, the guest's limits).

Tags: **[M]** measured here (tool, file), **[D]** read in the repository's code or docs, **[D-manual]** read in ADI's
manuals (ADSP-2156x SHARC+ Processor Hardware Reference, Rev 1.0, "HRM"; SHARC+ Core Programming Reference, Rev 1.4,
"PRM"; ADSP-2156x data sheet, Rev B; chapter-page, then the PDF page), **[E]** an estimate, never a fact.

## 1. Why

Every SHARC instruction and table of ours travels in section 7, the DSP boot stream, and stock's ColdFire uploader
holds it in 1 MiB buffers: 1,044,500 of 1,048,575 B unpacked on main 7e2393f0 [M, preflight], 4,075 B left. GRAIN
(a PLAITS engine) and JUNO were removed for room. 2.0 keeps a **resident base** in the boot stream and loads
**units** (machines, PLAITS engines, inserts) after boot, over the fast link, only when a track uses them.

## 2. Findings that shape the design

### 2.1 The 1 MiB boot buffer (route A, studied and set aside)

- Stock 1.12's uploader 0x400cf4b0 has one caller (0x400cf086; Wishes moves the call to 0x400cf0f2, `dn7_late`). It
  mallocs two 1 MiB buffers (0x400cf6b0 the stored stream, 0x400cf6da the depacked one), compares the stored length
  at 0x400cf710, depacks at 0x400cf73a, compares `len + 1` at 0x400cf748, pushes the bytes by PIO
  (0x400cf766..0x400cf79e) and frees both [D, disassembly].
- At that point the heap (buddy allocator 0x401202c8, 16 B units) is 32 MiB at 0x4464bbf0 with 33,407,504 B free and
  one free 16 MiB block, in stock and in rc10 alike (1,486 mallocs before the uploader) [M, ColdFire emulator].
- So the 1 MiB is a ColdFire-side constant (plus Wishes' own `DN7_MAX` 0xFFFFF in `dn_depack7` and
  `safety.SHARC_MAX_UNPACKED`): a bigger buffer is a patch of two immediates and three compares. **What it would not
  fix:** the SHARC's own room for code. L1 is full (block 1 REGION packed; block 2 holds no code of ours by the
  User's 2026-11-23 ruling), L2 has ~60 KB left above dsp.py's floor [M, `l2free`], most of it the User's reserves.
  More boot stream only helps if the code can run from DDR, which is the probe's question anyway. On-demand loading
  (route B) frees the same room without touching stock's uploader.

### 2.2 The SHARC (manual facts; the other AI's leads checked)

| Claim | Verdict |
|---|---|
| 640 KB L1, 1 MB L2 | **true** [D-manual, data sheet Table 1 p.4, Table 3 p.10] |
| 512 MB DDR3L | the part is a Kingston D2516ECMDXGJD (`hardware.md`): 512 MB by its number [D]; our pool RAM check reaches 0x9CF00000 [D] |
| "DSP DDR mostly unused" | **wrong**: the 400 MB sample pool is 0x84000000..0x9D000000. Free: 0x80530BE8..0x82000000 (~28 MB), which holds the whole VISA code window [D, `link-research.md`, dsp.py] |
| same mainboard as the Digitakt II | not verified here |

- **Code from DDR:** VISA instruction fetch works only in 0x80A00000..0x80FFFFFF (VISA 0x00800000..0x00AFFFFF), ISA
  fetch in 0x80000000..0x805FFFFF; 0x81000000 and up is data only [D-manual, data sheet Table 6, p.10]. So 6 MiB of
  DDR can hold our (VISA) code, all of it free today.
- **Cache control:** SHL1C_CFG at core MMR 0x3E000 (CFG2 0x3E002, range registers 0x3E010..0x3E01F) [D-manual, PRM
  Table 33-5, 33-7, PDF 746]. Bits: PMCAWB 23, PMCAINV 22, PMCAEN 16, DMCAWB 15, DMCAINV 14, DMCASIZ 10:9, DMCAEN 8,
  ICAINV 6, ICASIZ 2:1, ICAEN 0 [D-manual, PRM Table 32-2, PDF 716-718]. A whole write-back-invalidate sets WB and
  INV together; invalidating the D- or I-cache takes about 32 cycles; "invalidation and WBI should not be mixed";
  "any cache operation requires that cache is enabled"; the pipeline stalls meanwhile [D-manual, PRM 8-11, PDF
  271-272]. **Twelve unrelated, uncompressed (48-bit) instructions after any cache MMR access; cache configuration
  never accessed while executing from external memory; range operations run from L1** [D-manual, PRM 8-9, PDF 269].
  ADI's own start-up code does exactly that (`DM(REG_SHL1C0_CFG) = R0` then 12 `.NOCOMPRESS` NOPs, from L1) [D, ADI
  rpmsg-examples `app_startup.s`].
- `SYNC` drains the write buffers but neither writes back dirty D-cache lines nor invalidates the I-cache [D-manual,
  PRM 9-3, PDF 279-280]; `FLUSH CACHE` clears the 32-entry instruction-conflict cache [D-manual, PRM 4-50, PDF 153].
  The BTB checks its predictions [D-manual, PDF 107]; SHBTB_CFG 0x31400, INVAL bit 7 [D-manual, PDF 673].
- The cache lives in the top of an L1 block, 128K..1024K bits, two-way, 512-bit (64 B) lines [D-manual, PRM 8-1,
  PDF 261].
- Boot stream: 16-byte block headers (HDRSIGN 0xAD, target, count, argument; FILL, INIT, IGNORE, INDIRECT, FIRST,
  FINAL) [D-manual, HRM 40-37..40-39, PDF 1793-1795]; SPI slave boot needs multiples of 1,024 B with SPIx_RDY
  back-pressure [D-manual, HRM 40-20..40-22, PDF 1776-1778]. No stream length limit in the boot kernel was found.
- Our assembler (selas) has no `INVALIDATE I_CACHE` mnemonic [M]; the probe uses SHL1C_CFG.ICAINV.

**What the manuals cannot say:** whether this unit's start-up enables the D- and I-caches over L2 and DDR, whether
the WB/INV bits clear themselves, what a DDR line fill costs, and whether L2 data writes reach instruction fetch
without help. The probe (section 8) measures them.

### 2.3 The guest's limits (was "the 4 MiB barrier")

- From 1.1.0 Wishes ships only as a Multitone guest (the User, 2026-12-12). `claude/guest-only` (25570fe5, merged
  here) makes preflight check stage 1's guest limits (`src/dnfw/multitone/guestfit.py`: MT1_IMG_MAX 5 MiB unpacked since stage 1 1.3.0, 4 MiB before;
  the container within its span, MT_CONT_HI - MT_CONT_LO, as a v2 slot stages only its ranges); the 2 MiB USB buffer is information only for Wishes builds [D].
  Guest headroom today ~337 KB unpacked, ~980 KB container [D, coordinator].
- Measured before that change: main's image had **+493 B** left in the 2 MiB check (2,096,659 B), and this probe
  costs +707 B there (its 1,292 B payload ~490 B compressed, like zlib [M]; section 7 +220 B stored) [M]. The flash
  path cannot carry 2.0; the guest path can.
- The 5 MiB (4 MiB until 1.2.x) itself is stage 1's split (stage1.c / s1.h), not the kernel's: the kernel checks only the window. The
  binding limit is staging: the window holds 7,274,496 B for the image plus the ranges (rc10's ranges ~703 KB), so a
  dynamic split would allow ~6.5 MB; the ranges must stay for mt_read. Changing it means new stage-1 code, a flash,
  the page and mt_cli, and the stage-1 gate [D]. Multitone 1.2 (the User, 2026-12-12) brings guests over several
  slots, 2-4x today's: the ColdFire-side size pressure goes. **The DSP's 1 MiB boot stream is not touched by
  that**, so on-demand loading stands.
- Multitone 1.2 will move members' RAM, including Wishes' 0x4670C000..0x47800000 where the tables chunk sits
  (0x47000000). The probe takes the chunk's address from the RAM map (`dnfw.sampler.machines.TABLE_LOAD`, placed by
  `waverider.ram()`), and 2.0's unit store does the same: a move is one table change.

## 3. Base and units

**Resident (boot stream):** stock's code (the stockout rule: stock machines bit-identical), the entry and hooks,
the track chain, mixer, sends, the guard, the fast link (smp.asm 22,886 B), the debug mailbox, the loader and its
dispatch table, PERC's frame and shared helpers, the inserts' passes until stage 6.

**Units (loaded):** code sizes from perc.asm by label ranges [E: label attribution; the last unit of a run can take
in shared code, JUNO's figure looks so]:

| Unit | Bytes | Unit | Bytes |
|---|---:|---|---:|
| PLAITS (md35, all engines) | 27,484 | TB303 | 4,424 |
| DRUM (md47) | 14,550 | P-I BD / md26 / md30 | 3,908 / 3,744 / 3,578 |
| ANALOG 2 (md38) | 9,566 | SOPHIE | 3,368 |
| VO-6 (md43) | 8,600 | md31 / md32 / md33 | 3,348 / 2,778 / 2,774 |
| JUNO (md48, retired type 50, code still built) | 7,318 (3,296 by its old note) | SID | 2,554 |
| P-I ML (md28) | 6,442 | DRONE | 2,522 |

PERC's frame is 15,116 B; shared helpers sub_fm 1,988, sub_olr 1,796, sub_a 1,640, sub_efm 1,380. Our code objects
total ~263 KB [M, `spaninv.py`]: perc 168,358, smp 22,886, perc2a 16,528, fdn8 10,204, inserts 9,850, inspost 7,100,
a2f 6,580, f2 4,816, xdly 4,644, perc2b 3,868, ... **Movable: ~120-150 KB of machine code [E].**
GRAIN back: ~1,960 B of code, ~22,054 steps a voice block; JUNO back: ~3,296 B, 7,203..10,700 a voice [D, their
notes]. Both fit easily once machine code moves out.

## 4. Where loaded code runs: two tiers

- **Library (DDR, data):** every unit, shipped once at power-on over the link after the tables, checked, kept in
  DDR (data side, above 0x81000000 or in the VISA window). ~200 KB at ~744 KB/s [D, link.c `PV_START`;
  inserts.md:188] = **~0.27 s after the tables [E]**.
- **Working pool (L2, executed through the I-cache):** the units the current kit uses, copied from the library by
  the DSP core. PERC's L2 span is 175.5 KB today; with the machine bodies out it becomes the pool (~150 KB [E]).
- **Worst case** 16 tracks, 16 different machines: the 16 largest units sum to ~107 KB [E, table above]; 16 PLAITS
  tracks on 16 engines need all of PLAITS, ~27 KB; inserts ~10 KB a kind. ~140 KB [E]: inside the pool.
- **When it does not fit** (pool full): the allocator refuses; the track that asked stays silent (its dispatch
  entry stays the silence stub) and a status word says why. Never an eviction of a unit a track is playing. If the
  probe shows DDR execution cheap enough, DDR's VISA window (6 MiB) is a third tier and the pool can never fill.
- L1 is not a tier: it is full, block 2 is closed to our code, block 0's free top is 2 KB (the probe's own room).
- **Position:** units are built with PC-relative branches inside (`JUMP (PC, n)`, selas has it) and absolute calls
  only into the base, so one image runs in any pool slot; a relocation list (24-bit target fields) is the fallback.

## 5. Load timing

| Event | What happens | Time |
|---|---|---|
| power-on | library over the link after the tables; tracks whose unit is missing are silent, as PERC's voices are before `C['fill']` | ~0.27 s [E] |
| machine pick | the DSP copies the unit library -> pool, cache steps, pointer swap | PLAITS 27 KB ~7k words, ~15-30k cycles [E], 2-5 % of a frame, spread under LOAD_AVAIL 298,615 a block [D] |
| kit / sound load, project load | the same, per track | a few blocks [E] |
| pattern change | the ColdFire says "prepare" when the next pattern is queued: units copied into free pool slots ahead; at the boundary only the pointers swap | 0 at the boundary |

Without the DDR library (link only), PLAITS would take ~37 ms over the link [E, 27,484 B at 744 KB/s]: hence the
library, and "prepare" ahead. A frame is 666,667 cycles at 1 GHz; the guard sits at 0.6 [D].

## 6. Safety: a failed load is silence, never a crash

1. **Start gate:** nothing of the library is used before its READY word carries this build's sum (the tables'
   proven gate: TABLE_MAGIC and `table_sum`, md/core.py).
2. **Unit header:** magic, unit id, length, build stamp, CRC-32. Checked after the copy into the library and again on
   the pool copy before it is enabled. A mismatch: the unit is refused, the track stays silent, a status word tells
   the ColdFire (and the debug monitor).
3. **Pool slot states:** FREE -> LOADING -> VERIFIED -> LIVE -> RETIRED. Code is written only into a FREE slot; a
   dispatch pointer changes by one word write, at a block boundary, only to a VERIFIED slot after the cache steps;
   a RETIRED slot is reused only a block after its last pointer left it.
4. **Cache steps chosen by the probe** (section 8): either answer fits. **Probe 4 answered: the second case, for L2
   and DDR alike; L1 needs only SYNC** (8.3).
   - L2 writes visible after SYNC alone (probe `b` passes): no cache steps.
   - visible after WBI + invalidate (`c` passes, `b` stale): the loader writes back the pool range (range WBI from L1,
     64 B aligned) or makes the pool write-through with a range register, then ICAINV (~32 cycles plus refills).
   - neither (`c` stale): copy by MDMA (bypasses the D-cache) then ICAINV; or L2's non-cacheable window.
   - DDR fails but L2 passes: DDR stays a data library, L2 the only executed tier.
5. A unit is never entered while it is being written; the silence stub is resident.

## 7. Room regained

Moving ~120-150 KB [E] of machine code out frees the same amount of section 7 (the code spans are stored raw in
the unpacked count), from today's 4 KB to ~125-155 KB, and the same of L2. In the guest container the units move
from section 7 (LZMA) to a ColdFire chunk (zlib-like): roughly neutral [E], inside today's ~980 KB headroom.

## 8. Stage 1: the probe build

Wishes main + guest-only + the smallest change that answers: can code that arrives over the link after boot run,
from L1, L2 and DDR, and what does it cost? (`dnfw.waverider.ldprobe`, `scripts/gen_ldprobe.py`.)

- **Payload** (1,292 B) ships after the tables (`md.core.tables_bytes`, link.c K_TABLES): a 34 B routine, a 12 B
  stub, then main (1,244 B). Nothing on the ColdFire changes but the shipped bytes; perc.asm is regenerated for the
  new `table_sum`.
- **Gate `wr_ldb`** (ldboot.asm, 310 B, L2 0x200E9A00 in PERC's old top 4 KB; mbx's exit jumps there, it jumps on
  to the per-block call): while ST is 0 it sums the payload words in DDR; only this build's sum copies main to L1
  block 0 at 0x26F800 (above stock's circular software stack, B7 0x26F000, L7 0x1FD words [M]; no stock immediate
  names 0x26F7F4..0x270000 [M]). Before every call it sums X again: a difference stops it for good (ST 3).
- **Main**, one step a block: (1) L1: writes the stub, runs it, writes the routine over it, runs it; (2) L2: the
  boot stream's stub at 0x200E9000 runs (a), the routine written over it runs after SYNC alone (b) and after a whole
  D-cache WBI and I-cache invalidate (c), timed cold and warm; (3) a 340-NOP sled in L2, cold and warm;
  (4) waits for the Mac's peek of GO_DDR (0x26F800), then the same test in DDR at 0x80A00000; (5) DDR sled; then
  done (ST 4). Every place the routine is written already holds valid code, so a failed cache step runs the stub.
- **Cost on the DSP:** a few thousand cycles a block while waiting, one WBI per step (measured), a few blocks in
  all. Run it on an idle project; at worst one late block (a click), never a crash.

### 8.1 Checks run on the probe build (relevant steps only)

unit tests test_dsp_claims, test_waverider_dsp, test_table_ready, test_md_table_mem; ship_gate `--only
preflight,code-fresh,rebuild,dsp-identity,hwrules,symbols,coldfire,overbridge,boot` on sandbox. hwrules now also
checks ldboot.asm and mbx.asm; main's object is checked for BRANCH-WIN by gen_ldprobe and ends with 80 B of NOPs
(BRANCH-12). Results and the file: in the commit that publishes the build and in the report to main.

### 8.2 On the DN2 (main session installs it into a test slot, 20 and up; this agent never touches the DN2)

1. Install the probe .syx into a free test slot with mt_cli; boot it; open an empty or idle project.
2. REMOTE CONTROL ON. Wait ~10 s (the tables and the payload arrive within a second of boot).
3. `python scripts/ldprobe_read.py`: the gate's state and steps 1-3.
4. Only if L2 passed and audio still runs: `python scripts/ldprobe_read.py --ddr` (code from DDR; the DSP may stop:
   audio silent until a power cycle; no harm to the unit).
5. Send the printed lines back. Power-cycle or pick slot 0 to return to the usual build.

| Reading | Means |
|---|---|
| ST 0 | the payload never matched: transport or sum. **FAIL** (the link), nothing ran |
| ST 3 | L1 at 0x26F800 changed between blocks: the place is not free. **FAIL**, nothing ran |
| ST 5, step 4 | L1, L2 done, waiting for `--ddr` |
| ST 4, step 6 | all done |
| magic `LDP1` (0x3150444C) | main ran |
| a = 0x53545542 | the boot-loaded stub ran from that memory |
| b = 0x4C440820 | written code visible after SYNC alone; b = 0x53545542: stale (needs the cache steps) |
| c = 0x4C440820 | **PASS**: written code runs after WBI + invalidate; c = 0x53545542: **FAIL** (cache steps do not reach fetch) |
| no answer after `--ddr`, audio gone | DDR execution unusable as configured: **FAIL** for DDR (L2 tier only) |
| cycles | cold vs warm: the line-fill cost; the sleds: cycles a 48-bit NOP from L2 / DDR, cold |
| SHL1C_CFG | which caches the start-up enabled (DMCAEN bit 8, ICAEN bit 0) |

### 8.3 Probes 2, 3 and 4 (2026-12-12; probe 4 PASSES on the DN2)

- **Probe 1 on the DN2: no result.** The DSP peek never answered, on the probe and on rc10 alike [M, the debug
  monitor's RAM]. Cause [M, code]: the peek's answer words, MBX_UNITS and MBX_DUE, were inside the link's receive
  buffer, which every ColdFire packet overwrites. Fixed on claude/mbx-fix: the words moved into mbx.asm's own block
  (0x2E0480..), and mbxdsp gained runs RX and R9.
- **Probe 2** (d626da87) carries the fix, and its gate sends its own pages in the answer packet. On the DN2 [M, main
  session]: one answer went out, then the DSP's transmit packet froze on it, the link's reply words stopped and no page
  came. Cause [M, ldmain.asm]: since probe 1, main's m_copy had lost its store and its count to a comment, leaving a
  load and a jump on stale flags (an endless read). Probe 2 called main by itself in the block where the payload
  checked, so the DSP stopped right after boot, and probe 1's DSP did too.
- **Probe 3** fixes m_copy. main runs only when asked: a peek of GO_STEP (or GO_DDR) with a new request word makes ONE
  call, and page 0 counts the calls. `scripts/sharc_ldprobe_step.py` (SHARC runner) runs the gate and every step of
  main. Nothing ran main before the unit did. Read with `ldprobe_read.py`, then `--go`, then `--ddr`.
- **Probe 3 on the DN2** (b3fdc5f9) [M, main session]: the link stays alive, main runs four times when asked, returns
  and writes its magic, with both caches on (SHL1C_CFG 0x00010101). So code the gate copies into L1 at run time (from
  the payload in DDR, after its sum checks; nothing is loaded at X_DM at boot) runs on the real DSP. But every result
  row stayed 0, in the runner too. Cause [M, runner trace + selas output decoded]: main called each place with
  `CALL (M14, I12)`; selas writes that line as the 32-bit word 0x087F303F, which the SHARC+ reads as `JUMP (M14, I12)
  (LA)`. LA pops the PC stack, so the place's RTS came back two levels up, past every result store.
- **Probe 4** calls each place with a direct CALL. `ldprobe.check_branches` refuses register-indirect CALLs. The routine
  no longer uses R2, which main uses for the least warm time. `sharc_ldprobe_step.py` judges the rows (L1 runs the stub,
  L2 the routine and its sled, every timed word nonzero, DDR 0).
- **Probe 4 on the DN2: PASS** (c1319894, slot 24) [M, DN2, 2026-12-12, main session]. Read plain, then `--go` x4,
  then `--ddr` x2. The link stayed alive throughout; ST ended at 4 with 6 calls and the magic right. SHL1C_CFG
  0x00010101: the D-cache and the I-cache are both on.

  | Place | a | b (SYNC only) | c (WBI + invalidate) | cold | warm | WBI | invalidate |
  |---|---|---|---|---:|---:|---:|---:|
  | L1 | STUB_K | **EXPECT** (visible) | EXPECT | 1,304 | 1,304 | 2,146 | 103 |
  | L2 | STUB_K | **STUB_K** (stale) | EXPECT | 1,369 | 1,303 | 2,156 | 103 |
  | DDR | STUB_K | **STUB_K** (stale) | EXPECT | 1,441 | 1,313 | 2,156 | 103 |

  Cycles are EMUCLK, around the call. The sleds (340 48-bit NOPs and an RTS): L2 cold 1,245 (3.66 a NOP), warm 380
  (1.12); DDR cold 3,161 (9.30 a NOP), warm 398 (1.17).

  **What it decides:**
  - Code written at run time runs from all three places.
  - L1 needs no cache step: SYNC is enough.
  - L2 and DDR need the cache steps (section 6, case 2): the D-cache written back, then the I-cache invalidated. The
    whole-cache WBI costs ~2,150 cycles and the invalidate ~100.
  - Warm, L2 and DDR code run at L1 speed (1.12 / 1.17 cycles a 48-bit instruction).
  - Cold, DDR costs ~2.5 times L2 (9.30 against 3.66 a 48-bit instruction). DDR is usable as a tier.
  - A unit's worst case must be counted cold: with 16 tracks, the I-cache cannot hold every unit [E].

## 9. How the gate tests 2.0

- **units:** every unit assembles, has only PC-relative internal branches, fits its pool class; its CRC is the one in
  the library index; hwrules runs on each unit's object (gate_hwrules learns a units mode).
- **loader (SHARC runner):** a bad CRC, a short unit, a missing unit: the track is silent and nothing is entered; a
  good unit: output bit-identical to the resident build's for the same machine (the strong regression check), and
  `stockout` unchanged.
- **ovl16:** 16 tracks, 16 different units, kit changes every bar: no refusal while the pool holds them, refusals
  silent when it cannot.
- **boot / rammap / RAM guard:** the library chunk and its DDR range under the guard like every chunk.
- No emulator models the caches: the DN2 probe decides the cache steps, once.

## 10. Stages

1. **This:** the note, the probe build (quick checks), the DN2 reading.
2. Loader skeleton: the library chunk (its address from the RAM map), DDR library, CRC, one pool slot class, the
   dispatch indirection for one machine (PLAITS) with the silence stub; SHARC runner step: bit-identical PLAITS.
3. PLAITS out of the boot stream, engine by engine; measure section 7 regained.
4. The other machines, one at a time, largest first.
5. GRAIN back (a PLAITS engine) and JUNO back, as units: the proof.
6. Pattern-change "prepare", project load, inserts as units.

Each stage: relevant steps only; one full gate for a batch, never per stage.
