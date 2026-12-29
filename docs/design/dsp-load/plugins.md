# Genies: machines, filters, inserts and FX as loadable lamps (2.0)

**Names (the User, 2026-12-12):** a loadable pack is a **lamp**, a plugin is a **genie**, shared library units stay
**libs**. They are used in every UI string and doc. The manager's tab is the **Lamps tab**. The local repository
`lamps` (manifests for each lamp and genie, lib dependencies, a dependency checker) reads this note. The unit format
is defined here (section 3) until the ABI freeze.

Background: [on-demand.md](on-demand.md), DSP code loaded on demand, with the probe build and its tiers. This note covers
what the User decided on 2026-12-12 and what follows from it. Q1-Q7 were answered on 2026-12-12 (section 1). Section 10 is the
staged plan, with wall-clock estimates. Probe 4 passed on the DN2 (on-demand.md 8.3), and the User said go for
stage 2, the loader (2026-12-12).

Tags: **[M]** measured in this tree; **[D]** read in the code or a design note; **[D-manual]** read in the ADI
manuals; **[E]** an estimate, not measured.

## 1. Decided (the User, 2026-12-12)

- **Wishes owns genies:** the format, both loaders and the lamps ("Wishes! Multitone is stock."). Multitone does no
  genie work. Its own limits stay as they are: Wishes RAM 0x4670C000..0x47800000 does not move, the DSP boot stream
  stays at 1 MiB or less, and the guest container stays 4 MiB.
- **The base** is stock's machines plus every tool: mod matrix, perform, cue / USB audio, Launchpad, the manager's
  link, mixer, frame guard, debug monitor.
- **Genies** are our machines and synths (PLAITS, FM+, VO-6, DRUM, ANALOG 2, JUNO, GRAIN...), filters (FILTER 2,
  the A2 models...), inserts, the A/B/C insert/FX swaps, and presets. They ship as **lamps**. RECT, FLNG and FILT
  come back this way: 1.1.0 ships without them.
- **Selection UI: two columns.** Lamps on the left ("dn2" stock, "dt2", "wishes", "rift", ...); on the right, the
  genies of the selected lamp. FUNC + UP/DOWN jumps one lamp at a time. Section 7 says how.
- **Q1: the sample machines** (ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE, BOUNCE) go into a **"dt2" lamp**.
- **Q2: MACHINEDRUM is one genie**, with its engines inside (P-I, TRX, EFM, GND: 67 KB of DSP code [M]). Its
  family's shared helpers (4,652 B [M], 5.1) stay inside it.
- **Q3: a Lamps tab in the web manager.** The User: "wishes add the feature to the base manager". Wishes writes the
  Lamps tab into the manager (Multitone's site/parts code), coordinated with the Multitone session. What the tab
  needs from the Wishes link is in section 4.
- **Q4: library units** (5.1, option a). The User asked "Shared lib ?" and took the recommendation.
- **Lib dependencies (the User, 2026-12-12: "the manager should handle lib dependencies. Not fix them, tell the user
  what is missing"):**
  - Each lamp declares the libs it needs, by name and version.
  - The Lamps tab checks the installed lamps against that list. For each lamp it shows what is missing ("rift needs
    lib a2 v2 (not installed)", "lib a2 v1 installed, v2 needed").
  - It warns before an install ("this lamp needs lib mnm v1, which is not installed") and before a delete ("removing
    lib a2 breaks: rift, wishes-jno").
  - It never installs, upgrades or removes anything by itself; the user decides.
  - On the DN2, a genie whose lib is missing behaves like a missing genie: silent, greyed "?", its data kept. The
    power-on notice names the missing lib.
- **Q5: CRC plus the gate record.** The DN2 checks every CRC. The manager's Lamps tab shows the gate record's sha256.
  Third-party lamps are allowed.
- **Q6: the short lists** (INSERT SEL, the A/B/C swaps) use the same two columns as MACHINE SEL.
- **Lamp repositories (the User, 2026-12-12: "We just define the standard; the user can add one or more repo URLs in
  the manager"):** we publish a repository standard (section 4.1): a static index at a URL plus the lamp files. In the
  Lamps tab the user adds and removes repository URLs; ours (w0ts/lamps) is one entry among others, and a third party
  hosts its own. The tab lists the lamps of every added repository with their source and installs only what the user
  picks. The lib rule above still holds across repositories.
- **The star (the User, 2026-12-12: "if a synth or plugin will not fit in the 16 voices budget, it has a star next to
  it in the plugin list on the DN2"):** each genie's header carries its measured worst-case cost; a genie of which 16
  voices do not fit the frame budget shows a star after its name ("PLAITS*") in MACHINE SEL's right column and the
  short lists, and in the Lamps tab. Static, from the header and the budget, never live load (section 7.1).
- **Q7 (replaced 2026-12-22: the ABI freezes at 1.0 with Wishes 2.0, section 12):** the ABI freezes only when every family has moved (stage 5). Until then lamps are rebuilt with each base,
  and the loader refuses a lamp built for any other base ABI version (section 3 says how that shows).
- **Installer offers the matching lamps (the User, 2026-12-16):** when 2.0 goes public, the Wishes installer, after
  installing Wishes X.Y.Z, proposes to install the matching lamps: for each lamp, its latest version with the same
  X.Y. The user can decline. Follow-on rule: a lamp of version X.Y.* must load on every Wishes X.Y.Z, so within one
  X.Y the lamp ABI and the base key do not change; a change that breaks lamps bumps Y. (Installer work: section 10.)

## 2. Inventory (stage-1 part a)

Measured on main af578ecb, the last commit before 1.1.0's FX revert, with `scripts/plugin_inventory.py` (machines
by label ranges and the dispatch tables' `// -> label` comments; helper owners by transitive CALL/JUMP; inserts and
filters by leave-one-out, each type removed and re-resolved with selas; ColdFire by the C chunk's link map,
`-ffunction-sections`). All figures [M] unless tagged.

### 2.1 DSP code per machine (render + trig + host + init + its own helpers, bytes)

| Machine | Code | Machine | Code | Machine | Code |
|---|---:|---|---:|---|---:|
| PLAITS | 29,310 | PI-HH | 3,236 | TRX-B2 | 1,610 |
| DRUM | 16,516 | JUNO | 3,164 | FM+PAR | 1,522 |
| ANALOG2 | 10,520 | TRX-S2 | 2,962 | TRX-CL | 1,486 |
| VO-6 | 10,244 | SID | 2,584 | DPRO-DENS | 1,444 |
| PI-ML | 6,990 | DPRO-DDRW | 2,422 | DPRO-WAVE | 1,310 |
| TB303 | 4,482 | TRX-CP | 2,350 | TRX-RS | 1,286 |
| PI-BD | 4,190 | TRX-MA | 2,320 | EFM-CB | 1,266 |
| PI-SD | 4,092 | EFM-CY | 1,988 | EFM-HH | 1,140 |
| PI-RC | 3,916 | TRX-SD | 1,966 | FM+DYN | 1,086 |
| PI-RS | 3,884 | TRX-BD | 1,944 | TRX-XT 946, EFM-CP 940, TRX-XC 842 | |
| SOPHIE (holds the MNM-style host) | 3,646 | TRX-CB | 1,854 | FM+STAT 816, PI-MA 804, EFM-XT 600 | |
| TRX-CY | 3,476 | TRX-CH | 1,852 | GND-SN 498, EFM-BD 386, GND-IM 372 | |
| PI-CC | 3,368 | EFM-RS 1,810, EFM-SD 1,698 | | PI-MT 322, TRX-OH 282, GND-NS 208 | |
| DRONE | 3,272 | | | | |

- **49 machines, 159,222 B** of machine-owned code. By family: Machinedrum P-I 30,802 (9), TRX 25,176 (14),
  EFM 9,828 (8), GND 1,078 (3); the engines PLAITS, DRUM, ANALOG2, TB303, SOPHIE, DRONE and JUNO 70,910; the
  Monomachine-style SID, DPRO x3 and VO-6 18,004; FM+ x3 3,424.
- **Helpers:** 108 helpers, 17,816 B in all. 7,638 B have one owner (counted above). **51 helpers, 9,344 B, are
  shared** by two machines or more, for example a2lad 726 (ANALOG2, JUNO), trx_coefs 600 (7 TRX), efm_bd_pair 594,
  mnm_dec 530, dp_interp 524, fm_carrier2 436, fm_ramped 380, ol10 108. Another 834 B (4 helpers) belong to the frame,
  not to any machine (fresh_ours 234; svfset3/4/5 200 each). (The first count, 55 helpers and 10,178 B, included
  those four; recounted 2026-12-12 on claude/dsp-ondemand 989ba9ff, which carries main 4f36c027.)
- The objects that hold them: perc 168,358, perc2a 16,528, perc2b 3,868.

### 2.2 Inserts, filters, FX (DSP code, leave-one-out)

- **inserts.asm, 11,678 B:** FOLD 846, GATER 790, FILT 728, HARM 686, SUB 544, FLNG 534, RECT 442, DIST 360,
  RING 348, FUZZ 248. TAPE's removal failed an assertion in the generator, so it has no figure yet; the rest of
  inserts.asm (~6.2 KB [E]) is the pass that all types share.
- **inspost.asm (7,626 B: CHOR, WIDE, the post pass) and insbus.asm (3,490 B: FDN8 / XDLY on the buses)** have no
  per-type figure yet. Their types are not in the set the leave-one-out removed. To do in stage 2.
- **a2f.asm (the A2 filter models), 6,580 B:** SVF 1,024, DIOD 980, MS20 520, OTA 394, LADR 372; the shared rest
  ~3.3 KB [E].
- **FILTER 2:** f2.asm 4,816 + f2cap.asm 240. **Send FX:** fdn8 10,204, xdly 4,644, jsend 934.

### 2.3 DSP data per genie (from `dsp.regions()`)

These areas are fixed spans in the base today. A genie would declare them and the loader would hand them out.

| Owner | L1 | L2 | DDR |
|---|---:|---:|---:|
| Machinedrum / MNM voices | 16 KB (16 x 1 KB) + MNM scratch 3.3 KB | MNM scratch 16 KB, P-I mode curves 2 KB, PI-RS strike 2.7 KB | MD sine + tables 408 KB, P-I lines 128 KB |
| P-I delay lines | 96 KB in L1 block 2 (16 x 6 KB) | | |
| PLAITS | | | big buffers 512 KB |
| ANALOG 2 PARA | chords 240 B | two shadow pools 32 KB | rows 384 B |
| DRONE | | BEAT side blocks 2.3 KB | |
| DPRO | interpolator 1.3 KB | tables 4 KB | |
| TB303 | KTAB 368 B | | |
| A2 filters | state + mix 1.8 KB | | |
| FILTER 2 | state 2.2 KB | | combs 512 KB, states 10.5 KB, slot words 256 B |
| inserts | state 2 KB + 1.1 KB stereo + claim 2.6 KB | aux 1.5 KB | TAPE rings 128 KB, CHOR/WIDE rings 64 KB |
| send FX (base) | FDN8 2.5 KB, XDLY 0.5 KB, bus stores 3.6 KB | FDN8 diffusers 36 KB | FDN8 ring 512 KB, bus rings 4 MiB, bus XDLY lines 16 MiB |

L1 is full; block 2 is closed to new code of ours. The P-I lines already live there and stay where they are. A genie
can therefore claim L1 only from a small reserved pool (section 6).

### 2.4 ColdFire side (C chunk 552,909 B in sections, at 0x46A40000)

- **Mostly tables, little code.** The parameter descriptions of every MNM-style and engine machine are shared tables:
  mnm_labels 6,720, mnm_choice_at 2,688, mnm_curves 2,516, mnm_choice_names 1,835, mnm_choices / unit / unit_curve /
  widget / order 1,344 each, mnm_choice_tags 1,308. That is ~22 KB for all machines, a few hundred bytes a machine
  [E]. The page code that draws them (waverider page.c 50,407 with its strings, md_page.c 17,574) is shared by every
  machine: it stays in the base.
- **Genies with their own ColdFire code:** PARA (para_one 9,826), FILTER 2 (f2_page 4,811 + f2 3,743), the inserts'
  pages (ins.c 19,355, ovw_draw 5,912, ovw 3,124, store 1,784: shared by every insert, with GATER's pattern editor
  inside), the FX swap (fxs.c 10,666, of which 6,688 B are icons).
- The selection UI (msel.c 10,043) and the presets' engine filter belong to the base.
- Per-source figures come from `cf.json`, the inventory's output (`--cf-only`), next to `inventory.json`.

## 3. The lamp file

```
header   'WLMP', format 1, lamp id (8 chars, e.g. "wishes"), lamp version (u16 major.minor), display name (12),
         order hint (u8), base ABI major (u16) + min minor (u16), the libs it needs (name 8 chars, major, min
         minor; up to 8), entry count, total length, CRC-32 of all that follows
entries  kind, genie id (u16 in the lamp), entry version, offset, length, CRC-32
  kind 1 DSP unit       SHARC code (JUMP (PC, n) inside) + relocation list (every absolute CALL / JUMP target and
                        address word, patched by the loader for the slot it lands in) + needs: L1 words, L2 bytes,
                        DDR bytes, worst-case cycles per voice block, voice/slot model (per voice, per track, per
                        bus), and the library units it calls (lib id, major, min minor; 5.1)
  kind 5 DSP library    a shared library unit (5.1): kind 1's code and relocations, plus its export table (entry
                        offsets, append-only); in the "lib" lamp
  kind 6 cost           (one per genie, read by the base and the Lamps tab) worst-case DSP cycles per voice per
                        block counted COLD (code and data fetched from where the loader puts them, the caches
                        empty: probe 4 measured cold DDR ~2.5x cold L2); fixed cycles per track and block (the
                        work a track costs once, whatever its voices); for inserts and filters the cycles per
                        instance and block instead; the build tool's runner measure that these numbers came from
  kind 2 CF description name (12), icon 7 x 5, type class (machine / filter / insert / FX / FILTER 2 model),
                        parameter table (the mnm_* row format: label, unit, curve, widget, choices), defaults
  kind 3 CF code        position-independent m68k (-mpcrel), import table into the base's CF ABI (later stage)
  kind 4 presets        sounds that name this lamp's genies
```

### 3.1 The DSP unit as M1 builds it (what the lamps repository builds from, until the freeze)

Stage 2 M1 fixed the DSP side's format; `dnfw.waverider.loader` (on claude/dsp-ondemand) is its reference, and its
`library_words()` builds it. All words are 32-bit little-endian, as the DSP reads DDR. A **library** is what the
lamp file's DSP entries become on their way to the DSP (M2, 3.2: the ColdFire puts it together from the lamps at
power-on and sends it right after the tables, before READY). In the tables, after the base's own, come the loader's
L1 part (`l1_image()`) and wr_ld's code in a fixed 3,584 B room (`body_image()`); the library follows them in DDR
(`lib_ddr()`), outside the tables' sum. Only the loader's boot part is in the DSP boot stream, which the uploader caps
at 1,048,575 B and which had no room for the whole loader [M: 287 B over with wr_ld in the stream, 2026-12-12]. A
library with no unit (no lamp) is the header alone, units 0 and body words 0: the loader is done (ST 5) at once:

```
library   word 0 'WLIB' (0x42494C57)   1 format (1)   2 unit count (0..32)   3 body words (> 0 when units > 0)
          4 body sum (the 32-bit sum of every body word), then the body: the units, one after another
unit      word 0 'WUNT' (0x544E5557)   1 genie index (M1: the machine's index in the base's machine table)
          2 place: DM byte address in DDR's VISA window, word aligned (M1: 0x80A00000 + k x 0x10000; item 4: where the
            ColdFire placed it, first-fit)
          3 n, code words (1 .. 0x40000)   4 p, patches (0 .. 16)   5 code sum (32-bit sum of the n words)   6, 7: 0
          then the n code words, then p patches of 3 words each
code      the unit's SHARC code as it sits in memory at its place: selas's object parcels with each 16-bit parcel
          swapped (dnfw.image.sharc_object.load_bytes), padded to a whole word; the code is resolved at its place
          (every jump into the base and every return address absolute)
patch     word address (DM, in one of the base's four dispatch tables: render, trig, host, init), and-mask, or-value:
          the word becomes (word & mask) | value. The patches of a unit turn its machine's entry in each table into a
          48-bit JUMP to the unit's entry for that step
```

- **What the loader checks before it writes anything** (each failure refuses that unit only, its tables untouched;
  the built-in copy, if any, plays on): the magic and the format; the body's sum (a library whose sum fails three
  times is refused whole); per unit: the header inside the body, 0 < n, p <= 16, the place word aligned and the
  whole code inside the pool (checked as an offset from the pool's start, never as a signed address), the unit's
  words inside the body; the code summed again at its place after the copy; every patch's word inside a dispatch
  table before any patch is written.
- **Then, in one block:** the patches, then the cache steps (the D-cache written back and invalidated, the I-cache
  invalidated: probe 4, on-demand.md 8.3), and the unit is LIVE. The loader's words (ST, BLOCKS, LIVE and REFUSED bits
  per unit, INV, BOOT) are in the DSP's save area, 0x2DE168..0x2DE17C, where the ColdFire and the runner read them.
- **The boot part (wr_ldrb, ldrb.asm, in the boot stream):** once the tables are READY with this build's sum, in one
  block it copies the L1 part to L1 and wr_ld into the rest of its L2 span, sums both where they landed, calls the
  cache steps (probe 4: code written into L2 runs after them) and sets BOOT; from then on it jumps to wr_ld every
  block. A copy that does not sum: BOOT_BAD, the loader never runs, the built-in machines play on.
  **And only from this boot's tables (2026-12-17, BOOT_STALE in `loader.py`):** the boot part also waits for
  LIB_READY, which it clears in its first block and only this boot's READY page sets again. On the DN2, 2.0 b289acf5
  started after d2cd0ed2 (the same tables, the same READY sum) read BOOT_BAD: the boot before's READY page was still in
  DDR, so the copy ran in the DSP's first block from the boot before's tables. X_DM's word 129 then held 0x13020001
  where the L1 part has 0x17020001, one bit gone 1 -> 0, every other word of both parts as built, DDR as built again
  (this boot's tables over it) [M, read-only DSP peeks]. That a restart can flip a bit of the DDR it keeps is inferred
  from that one word [I]. The loader step's case `restart` models it. **Open:** PERC's table decode (`md.core.table_fill`)
  trusts the same READY page (magic + sum), so after a same-tables restart it may decode the boot before's tables before
  this boot's arrive; not changed here (a change there moves the base key and every lamp with it).
- **M1 is per base build:** the patches are fixed by the builder for one base, so a library only fits the base it was
  built with (Q7's exact ABI match until the freeze). Its jumps into the base go through the ABI's jump table (item 2).
- **Relocation (stage 3 item 4, `dnfw.waverider.reloc`, lamps.c's mirror):** the place in a lamp's unit is its *link*
  place (inside the pool, word aligned). The lamp carries the record above with header word 6 = r, its relocation
  count (at most 64), and r words after the patches, in a kind 1 entry of **version 2** (version 1, item 3's lamps
  with no relocations, is refused: that genie alone). Each relocation names one 48-bit instruction whose low 24 bits
  hold one of the unit's own addresses: a word below the code's bytes is its byte offset in the code (a JUMP to one of
  its labels, an `I12 = return address - 1`); any other word is the DM address of a dispatch table's JUMP that its
  patches write (the three address bytes, 4, 5 and 2 of the instruction in memory, each written by exactly one
  patch: `loader.patches` always writes them). The ColdFire places every unit **first-fit** in the pool, at a multiple
  of 256 B (the earlier units' ends, in LAMP ORDER), adds the move (in sw) to every relocation, sums the code again and
  sends the record without relocations: the library above is unchanged, and so is the DSP's loader. Refused, that
  unit only: a relocation past the code or at an odd offset, a table byte no single patch writes, a byte two
  relocations touch, an address that is not inside the unit at its link place, more than 64, no room in the pool.
  Two lamps' units no longer clash by place, only by machine. The list is made from the unit's assembly
  (`reloc.code_relocs`: every literal inside the unit's own range carries a label's note, matched in order to the
  instructions whose low 32 bits it is; anything else stops it) and proved complete against selas
  (`scripts/reloc_proof.py`: the unit assembled again with its own addresses moved = the ColdFire's moved code, byte
  for byte; run by the loader step, whose `moved` case plays TRX-SD's unit moved 192 KiB with the good run's output,
  word for word). RECT's unit has 6 relocations and 2 patched JUMPs, TRX-SD's 10 and 4.
- The lamp file (section 3) carries each unit as a kind 1 entry; its CRC-32 is the lamp's, the body sum above is the
  DSP's own check of what the link delivered.

- A lamp is accepted only if every CRC checks and its ABI fits the base. **Until the freeze (Q7, stage 5) it fits
  only if it was built for exactly this base's ABI version** (major and minor). After the freeze: the same major,
  and the base's minor at or above the lamp's minimum. One bad entry refuses its genie only; the rest of the lamp
  loads.
- **How a refused lamp shows (Q7):**
  - At power-on, one notice in our popup box (msg.c's lc_msg_local, the one layout every notice of ours uses), for
    all refused lamps together, e.g. `LAMP rift: OLD BASE` / `BUILT 0.3, BASE 0.4` [E: the wording fits the box's
    width; to try in the emulator].
  - MACHINE SEL and the other lists: the refused lamp's genies do not appear. A project that uses one shows its row
    greyed with "?" (section 7), as for a genie that is not installed.
  - The manager's Lamps tab: the lamp listed as refused, with the reason from LAMPS STATUS ("built for base ABI
    0.3, this base is 0.4: install the lamp built for this base").
- **A genie whose lib is missing** (or present in another major) is refused alone, like a missing genie: silent,
  greyed "?", its data kept. The power-on notice names the lib (e.g. `rift: LIB a2 v2 MISSING`).
- **Trust (Q5):** the DN2 checks CRCs only, and third-party lamps are allowed. The Lamps tab shows the lamp's gate
  record sha256.
- **Identity in a project:** (lamp id, genie id) plus the genie's version, kept in the sound's wishes record (item.c:
  "link + blob for every type of item"). Stock's machine-type byte holds a "genie" type, so stock never sees a number
  it does not know.

### 3.2 The lamp file as M2 reads it (format 1; `dnfw.waverider.lamp` writes it, `csrc/sampler/lamps.c` reads it)

All words little-endian. The fields of section 3 that M2 does not use yet (the ABI's major and minimum minor, the
cost, the CF entries) wait for their stage; format 1 is what the ColdFire checks today.

```
header   64 B   0 'WLMP'   4 format 1 (u16)   6 header bytes 64 (u16)   8 lamp id (8)   16 version major, minor (u16 each)
                20 name (12)   32 order hint (u8)   33 libs (u8, 0..8)   34 entries (u16, 1..64)
                36 base key: the tables' checksum of the base it was built for (READY's word; until the freeze an exact
                   match: section 5)   40 CF ABI (0: kind 3, later)   44 total bytes   48 CRC-32 of bytes 64..total
                52 CRC-32 of bytes 0..51   56 zeros
libs     12 B each: name (8), major (u16), minimum minor (u16)
entries  24 B each: kind (u8), 0, genie (u16), entry version (u16), 0, offset (u32), length (u32), CRC-32 of its bytes, 0
data     each entry's bytes, word aligned. Kind 1: ONE unit record of section 3.1 ('WUNT', ..., code, patches), exactly
         4 x (8 + n + 3p) bytes. Other kinds are skipped by M2.
```

- **In the library:** a lamp file is an entry of the +Drive's library (lib.c) of its own format (0x4C), sent like a
  sample (BEGIN with that format and the file's bytes as "frames", WRITE, END). It is no sample to anything (the
  count, LIST, the pages, LOAD TO PROJECT, backups), but its sectors are taken. Its entry's rate word holds its LAMP
  ORDER. A build before M2 sees it as a 16-bit sample.
- **At power-on (lamps.c, in link.c's smp_load before the tables go):** every lamp entry is read (64 KiB at most each,
  32 lamps at most), in LAMP ORDER (then the index's order), and checked: the header, both CRCs, the base key, the
  libs (M2: no lamp provides a lib yet, so a lamp that names one is refused). Each kind 1 entry is checked again as
  the DSP will (magic, sizes, code sum, place inside the pool) and refused alone if it fails, or if an earlier
  unit has its machine or overlaps its place, or when the units (32) or the room run out. The accepted units go into
  ONE library right after the tables in the ColdFire's RAM, sent with them before READY; READY's sum stays the
  tables' own (the base key), the library has its own sum. No lamp: an empty library, and the DSP's loader says
  ST 5 at once with nothing LIVE.
- **Link commands:** 84 LAMPS STATUS (op 0: the base key, the CF ABI, lamps seen, units, the library's bytes, the
  reply's format, lamp entries now, and from format 2 (M4) the base's lamp ABI, major << 16 | minor; op 1 I: lamp I's 48-byte record: its entry, state, genies, genies in, libs,
  version, order hint, order, id, name, its base key, its bytes, the refused entries' mask; op 2 I: its libs, each
  with 1 = missing; op 3 I G: its genies, 3.4; op 4 K: the wide machines, 3.5); 85 LAMP ORDER entry (u16), order (u32): one index sector, used at the next power-on. States:
  0 in, 1 in with some genies refused, 2 +Drive read failed, 3 not a lamp, 4 a CRC, 5 another base, 6 too large,
  7 a lib missing, 8 not read (past 32 lamps), 9 a lamp with the same id is in already (M4: one id, one lamp in;
  the earlier in LAMP ORDER keeps it, a refused lamp holds no id).
- **The lamp ABI before the freeze (the User's Q3, M4):** `src/dnfw/waverider/lamp_abi.json` records each lamp ABI
  version with its base key, only appended. The gate's `abi` step fails when the tree's base key is not the last
  entry's (a changed base needs a new version) or the record does not only grow; LAMPS STATUS reports the last version.
  **The DSP jump table (stage 3 item 2):** `dnfw.inserts.design.ABI_DSP` lists the insert pass's DSP services in table
  order, only ever appended (today `none`, the silence stub, then the leaves `exp2`, `fz_peak`, `recip`). The pass
  emits them as `wr_in_abi`, one 48-bit JUMP each to the base's copy; a genie's unit reaches base code only through
  `wr_in_abi_<name>` (`program.genie_call` routes its leaf calls there; `test_insert_genie_table` holds every jump of the
  unit to its own labels or the table). Each lamp ABI version from 0.4 on records its list (`lamp_abi.json`
  `"dsp_services"`), and the `abi` step fails when the base's list is not the last entry's, or a recorded list changes
  an entry instead of growing at its end.
  **The base id (item 2):** a unit binds to absolute addresses in PERC's spans and the insert pass (leaf calls, C words,
  genie returns), which the tables' checksum alone did not cover: S3b's insert pass could move with the key unchanged.
  The shipped tables now end with 8 bytes, `'BSID'` and the CRC-32 of those objects (`loader.base_id`, `bound_spans`),
  so any move there is a new base key and a lamp built for another base is refused ("another base"); the library
  follows them (`loader.lib_ddr`).
- **RAM:** from the tables' end to TABLE_LOAD + TABLE_RAM_MAX (0x47070000): the lamp file's buffer (128 KiB), the genies'
  records below it and the status records (32 x 160 B) at the top (`dnfw.mods.waverider.ram`). The library itself: 3.6.

### 3.3 Kind 2: an insert genie's description (stage 3 item 3, the User's rulings 2026-12-13)

- **The entry:** kind 2, genie 0x100 + type, 72 bytes (`dnfw.waverider.lampdesc`): `'WDSC'`, class 1 (an insert), the
  type, the route mask (stored fields a route may move), the switch mask (places that are 0 / 127 switches), the name
  (4), six labels (5 characters each, by place), six defaults (by field), six swap holds (what an FX 1/3 swap holds on
  K2..K6, fields 1..5, 0xFF its default; K1, field 0, is the swap's amount), the swap's MIX rule, the icon (5 rows of 7
  bits), and (item 6, main's OK 2026-12-13) the place map: place k's stored field, a permutation of 0..5. FLNG's page
  reads DLY DPTH RATE FDBK (the User's order) over fields DPTH DLY RATE FDBK, so its swap's amount stays DPTH; RECT and
  FILT map k to k. Item 3's 68-byte entries are refused (no lamp of them shipped). `lamps.c desc_take` refuses one
  that does not check, of a type that is not one of the base's insert genies (`INS_GENIE_MASK`, `design.GENIE`), or of
  a type an earlier description has (the lamp is then PART, the entry's bit in its mask); `lamp.library(descs=)` is the
  reference. `tools/dn2lamps.py pack-rect` packs RECT's unit and description (`--test-label`: knob B labelled DRV2);
  (item 6) `pack-wishes` packs every insert genie of the base (RECT, FLNG, FILT), each its unit and its description.
- **The base keeps no copy:** `csrc/inserts/genies.c` serves the descriptions taken; ins.c (M.SEL's bands, the page's
  labels, defaults, routes, switches, the swaps), msel.c (INSERT SEL's rows, names, icons) and fxs.c (the FX 1/3 swap
  list and labels) read a genie's data only from there. The generated tables carry no name or icon for it.
- **No lamp:** the type is not listed (INSERT SEL, M.SEL's bands, the FX 1/3 swap lists). A slot or swap that holds
  it (a project saved with the lamp) is kept byte for byte by LOAD and SAVE, sent to the DSP as OFF (all eight fields
  0, at any MIX), and shown "?" on its page and as the list's current row (the row exists only while that slot holds
  it). Item 8 turns "?" into "?RECT". Checked by `test_inserts_c.py` (host) and the `insmove` step's fact 7 (the
  emulator: LOAD, the working copy's SAVE, the words sent).
- **A later move (main's OK, 2026-12-13):** the FX 1/3 swap knob's animated icon (`fxs_icons.h`, 16 steps) stays in the
  base for now; the description has no room for it. It moves to the lamp later, with a larger description or
  kind-3 graphics. Without the lamp it is not drawn. The swap's long name is the description's name.

### 3.4 LAMPS STATUS op 3: a lamp's genies (for Multitone's Lamps tab, 2026-12-14)

`84 LAMPS STATUS`, request `3 I G`: lamp I's genies (I as for op 1, 0 .. lamps seen - 1), starting at genie G (0 when
left out). A genie is one kind 1 entry (a DSP unit); its description (a kind 2 entry with the same genie word) gives it
its kind, type and name. lamps.c records each genie when it reads the lamp at power-on (`csrc/sampler/lampgen.c`, 24
bytes each, 128 in all, every lamp's, in reading order, in the tables' RAM below the lamp file's buffer: the library's
room is 3,072 B smaller); the pool's column is read when asked (`lou.c lou_unit_state`). Reference:
`dnfw.waverider.lamp` (`genies_reply`, `parse_genies_reply`, `GenieStatus` in each `Status.genie_list`); checks:
`test/test_lampgen_c.py` (the C on the host against the reference), `test/test_lamp.py` (the why codes), link16 `lamps`
(lamps.c on the emulator: every lamp's op 3 pages against `lamp.library`). `tools/dn2lamps.py status` prints them.

Reply (status 1 when I is not a lamp seen or the op is past 4): a head of 4 bytes, then m records of 18 bytes.

| byte | head |
|---:|---|
| 0 | format: 1 |
| 1 | the lamp's genies recorded (kind 1 entries; less than op 1's byte 3 only past 128 genies in all lamps) |
| 2 | G, the first genie of this reply |
| 3 | m: the records that follow, 0..8 (ask again with G + 8 while G + 8 < byte 1) |

| byte | record (18 B) |
|---:|---|
| 0 | entry index j in the lamp file (op 1's refused mask names entry j by bit j) |
| 1 | kind, the WDSC description's class: 1 insert, 2 machine, 3 a machine whose description maps each knob to its record (10.9 #6: RIFT's ten), 4 a wide machine (3.5); 0 no description read |
| 2 | state: 0 in; 1 refused at power-on; 2 in, its description refused (no page, no name in the lists) |
| 3 | why (0 when in): 1 its entry (outside the file, or its CRC); 2 its unit record (entry version, magic, sizes, code sum, link place); 3 a relocation; 4 a machine an earlier unit has (the earlier lamp in LAMP ORDER wins); 5 no room in the library (bytes, or 64 units; 3.6); 6 its description does not check (state 2); 7 its description's class and type are an earlier description's (state 2) |
| 4 | pool now (load on use): 0 not in the pool (nothing uses it), 1 being copied in, 2 LIVE, 3 refused by the plan (POOL FULL); 0xFF for a genie refused at power-on |
| 5 | type: the description's (a machine type, an insert type); with no description, the genie word's low byte |
| 6..17 | name, 12 bytes, ASCII, zeros after: a machine's name (as `mg_names`, 6 characters at most), an insert's (4); empty with no description |

A whole lamp refused (op 1's state 2..9) has no genies recorded: byte 1 is 0 and its reason is op 1's state.

### 3.5 LAMPS STATUS op 4: the wide machines (2026-12-18)

A wide machine is a lamp's own, named by its lamp's owner number (`registry/lamps.txt`, 0x2000..0x3F7F) and a machine number
(0..511); wide-types-adoption.md 15. Its description is class 4 (class 3's bytes, then the word
`0x80000000 | owner << 9 | machine`), and so is its kind in op 3; its type there is its runtime slot, 64..95, which can be
another one at the next power-on. Op 3's why 8 is "no slot left" (32 are in).

Request `4 K`: from slot index K (0 when left out). Reply: 1 (the format), how many are in, K, m, then m records (0..8) of 14 bytes:
type (64..95), 0, owner (u16), machine (u16), name (8, zeros after). Past the last one m is 0.

### 3.6 The store's room (2026-12-19)

The store is the library of every installed lamp's DSP units: the ColdFire builds it in its RAM at power-on, link.c sends it after
the tables, and wr_ld copies a genie out of it when a slot needs it.

- **Before:** the ColdFire built it in the tables' 448 KB, between the tables (92,640 B) and the file's buffer. 226,820 B were
  left for every lamp together. Our seven lamps need 412,964 B [M, `lamp.library` over the packed files]: they did not fit.
- **Now:** it is built in the CPU profiler's sample ring (`pages.LAMP_LIB_RAM`, 786,432 B). Who reads it there: link.c's K_TABLES
  alone, until the DSP has it (`smp_tables` 2). lou.c plans from lamps.c's own tables, the DSP from its DDR. After that the ring is the
  profiler's again; PROFILE START answers busy (5) until then, and a run from before is ended. The same megabyte also holds the
  fault record (+0xC0200) and the monitor (+0xC1000..0xC5000): the ring ends before both.
- **A genie without room is in no list.** Its description is taken only when all its units are in (op 3 gives it the unit's why).
  Until now the machine stayed in MACHINE SEL and played nothing. Once after power-on the box says `NO ROOM: NAME`, ` +M` for M
  more; `lamp_cli.py status` and `dn2lamps.py status` name each refused genie and why.
- **What bounds the store now is the DSP's side** [M]:

| | bytes |
|---|---:|
| TABLE_ROOM, the pool's DDR between bank D's page and the slices | 524,288 |
| the tables | 92,640 |
| wr_ld's request page, slots, unit index and areas (`lou.AREA`) | 8,192 |
| READY's page | 512 |
| left for the store | 422,944 |
| our seven lamps (45 units) | 412,964 |
| free | 9,980 |

  Other bounds: 64 units (45 used), 128 genie records, 48 descriptions of classes 1 and 2 and 48 of class 3.

**Study: clear room on the DSP's side (nothing changed; the coordinating session decides).**

1. **A store of its own below the bank pages** (recommended): `[BANK_AREA - S, BANK_AREA)` in the recordings' area. The tables, READY,
   `lou.AREA` and the banks' pages keep their places. Cost: the recordings lose S. S = 1 MiB is 10.9 s of the 338.6 s of mono
   recordings (3.2 %); 512 KiB is 5.5 s. `lib_ddr` is built into wr_ld and the recorder's end into the recorder, so the base key
   changes: every lamp is packed again, with a new ABI entry. link.c sends the store as a range of its own. A recording that lies there
   already (only with more than 30 MB of recordings kept) needs the rule of the banks' upgrade (banks.md).
2. **TABLE_ROOM larger:** one constant, but TABLE_AREA and with it the banks' pages move. Those pages are saved at their pool offset in
   the +Drive's image, so a saved project's banks B..D would be read at the wrong place without a conversion. Not recommended.
3. **Above 128 MB in the pool:** no cost for recordings, but that RAM is used only after the RAM check passes; without it there would be no lamps.

With option 1 the ColdFire's ring (786,432 B) is the next bound, then the 64 units: 19 are left for lamps of others.

### 3.7 The store of its own (2026-12-20, claude/libroom)

On the DN2 (2.0 test build, 9 lamps) TERRAIN's unit (48,168 B) was refused for room: the eight others took 418,112 B of the
422,944. The User chose option 1 of 3.6 with 2 MB ("2 MB", and for the longer power-on: "OK for now").

- **DDR:** `sampler.machines` `LIB_STORE` = 2 MiB at `LIB_AREA` = `BANK_AREA - LIB_STORE`, in the pool's proven 128 MB.
  `REC_BYTES` ends there (the recordings' area loses 21.8 s of 338.6 s mono). The tables, `lou.AREA`, READY and the bank
  pages keep their places. `loader.lib_ddr()` is `POOL_DDR + LIB_AREA`; it is compiled into wr_ld, so the tables' sum (the
  base key) changed: lamp ABI 0.23, every lamp packed again. `max_body_words()` is the store less the header.
- **A recording that lies in the store** (one kept from before, only with more than ~29 MB of recordings) is not loaded
  (`link.c slot_range`, as one over the tables since v0.26): its slot stays silent, its +Drive bytes stay.
- **The ColdFire keeps no copy of the body.** lamps.c's build pass checks and counts every unit as before (statuses, room,
  sum, wide slots) but notes each unit's source (its lamp, its offset in the file, its place in the body, its wide slot) in
  place of copying it. link.c sends the tables (K_TABLES), then the library (K_LIB, into `LIB_AREA`), then READY: each
  64 KB piece is rebuilt by `smp_lamps_lib_get` from the lamp's file, read again into the profiler's ring (past the header
  kept at its start) and checked by both CRCs, its wide units patched as the build counted them. Units lie in LAMP ORDER,
  so each file is read once. A file that does not read back gives zeros there (`smp_lamps_lib_bad` counts the pieces):
  the DSP's body sum refuses the library, the lamps stay out, the samples load as ever. (2026-12-26, issue 10) A file
  that does not read back is read again, three tries in all (`LIB_TRIES`), before that; and when the DSP's loader stopped (its page's
  ST 6, 7 or 8) with lamps in the library, the box says `LAMPS NOT LOADED` once a power-on (lou.c `lamps_dead`; ST 7 can come later, at a LOAD; a
  failed boot part, BOOT_BAD, sends no page and gets no box): LAMPS
  STATUS still says "accepted", which is the ColdFire's side only.
- **The other bounds raised with it:** `loader.MAX_UNITS` 64 -> 192 (`lou.UIDX_WORDS` 200, lou.c's masks follow), the
  genie records `LAMP_GEN_MAX` 128 -> 256 (in the tables' chunk), insert/machine descriptions `DESC_MAX` 48 -> 64, class 3
  descriptions `DESC3_MAX` 48 -> 64. The class 3 pool stays 24,576 B: the page renderer's span (0xB0000) is the bound
  there (+20 KB did not fit).
- **Power-on:** every installed lamp's bytes go over the link before READY (~4 s a MB, measured rate of the store probe),
  only what is installed, not the store's size.

## 4. Where lamps live, and how they get there (without Multitone)

- **On the +Drive:** the sample library's region (lib.c, above LIB_SECTOR, its own index and folders, checked reads and
  writes) gets a LAMPS folder with a new entry kind. Nothing new is written outside the region lib.c already owns [D].
- **Install:** from the manager's **Lamps tab** (Q3, decided), over the Wishes link. The tab is written by Wishes
  into the manager's code (Multitone's site/parts), coordinated with the Multitone session. It needs these link
  commands [D: lib.c smp_lib_rx, read 2026-12-12; the new ones are E]:
  - **Reused as they are:** INFO (16: the library's state and room), FOLDER (17: makes or finds the LAMPS folder by
    name), BEGIN / WRITE / END (18 / 19 / 20: a lamp is written like a sample, frames first, the entry last, so a
    power cut leaves nothing half-installed), LIST (21), DELETE (22).
  - **A new entry format value** "lamp" in BEGIN, so the sample pages, LOAD TO PROJECT and the Samples tab skip
    lamp entries (they list samples by format).
  - **New, read-only:** LAMPS STATUS: for each lamp entry, what the power-on check found (accepted, or refused and
    why: bad CRC, ABI version, needs over the pools), its id, version and genie count; **each declared lib (name,
    version) with its state: present, missing, or present in another version (which)**; and the base's ABI version
    (DSP and ColdFire). The tab shows a lamp as installed only when STATUS has accepted it.
  - **Lib dependencies (the User's ruling, section 1):** the tab reports them from STATUS and from the lamps' headers
    (missing libs per lamp; warnings before an install or a delete), and changes nothing by itself.
  - **New, a small write:** LAMP ORDER (the order hints, kept in the LAMPS index, not in the lamps).
  - A lamp takes effect at the next power-on (the power-on check above). Loading lamps without a restart is a later
    stage.
  - The tab also checks, before it sends, that the lamp's gate record clears it for the base's ABI (section 9).
- **At power-on**, Wishes reads the LAMPS index and checks each lamp. The CF parts go into Wishes RAM. The DSP units
  go to the DSP's DDR library over the TDM link, after the tables, gated by a READY sum as the tables are
  (on-demand.md section 4).

### 4.1 Lamp repositories: the standard (decided, the User 2026-12-12)

A lamp repository is static files at a base URL: an index, `lamps.json`, and the lamp files it names. Anyone can host
one. The `lamps` repository (w0ts/lamps) carries this standard and one such repository; it builds its index from the
lamps' own headers (section 3), so the index never says something the file does not.

**The index, `<base URL>/lamps.json`** (UTF-8 JSON; unknown keys are ignored, so later versions only add keys):

```json
{
  "standard": 1,
  "repo": {"name": "w0ts lamps", "url": "https://w0ts.github.io/lamps/", "contact": "https://github.com/w0ts/lamps"},
  "lamps": [
    {
      "id": "rift",                    "version": "1.2",          "name": "RIFT",
      "abi": "1.0",
      "libs": [{"name": "a2", "major": 2, "min_minor": 0}],
      "genies": [{"id": 1, "name": "RIFT", "kind": "machine", "version": 3,
                  "cost_cycles_voice": 21400, "cost_cycles_track": 900, "fits_16": true, "cost_checked": true}],
      "file": "rift-1.2-abi0.4.lamp",  "size": 48212,
      "sha256": "<64 hex>",           "crc32": "<8 hex: the lamp header's own CRC>",
      "gate_record": {"file": "rift-1.2-abi0.4.lamp.gate.json", "sha256": "<64 hex>"},
      "notes": "short text shown in the tab"
    }
  ]
}
```

- `file` and `gate_record.file` are relative to the base URL (or absolute https URLs). A lib is a lamp too: the "lib"
  lamp's entry lists its library units the same way (kind 5, section 3), so a lamp can name a lib that only another
  repository carries.
- (ABI 1.0, 2026-12-22; it replaces `base_abi` {"dsp", "cf"}) `abi` is the lamp ABI the file needs ("X.Y", its
  header's +40). A repository lists one file per lamp version and ABI major; the tab offers the files whose `abi` the
  DN2 fits (LAMPS STATUS op 0's lamp ABI: the same major, a minor at least the file's), and shows the others greyed
  with the ABI they need.
- Per genie, the cost fields copy its header's kind 6 entry (section 7.1): `cost_cycles_voice`, `cost_cycles_track`
  (inserts and filters: `cost_cycles_instance`), `fits_16` (the star's test against the budget of the base ABI the file
  is built for) and `cost_checked` (the gate record checked the numbers). The tab shows the star from them; on install
  it recomputes `fits_16` from the numbers and the DN2's own budget (LAMPS STATUS), which wins if they differ.
- `size`, `sha256` and `crc32` are checked by the tab after the download, before anything is sent to the DN2; a file
  that does not match is not offered for install (the tab says which check failed). The DN2 still checks every CRC
  itself (section 3). The tab shows the gate record's sha256 and whether the record clears the file for this base
  (section 9); a lamp without a gate record can still be installed (Q5: third-party lamps allowed), shown as
  "no gate record".

**Hosting: what works from the browser.** The manager is a web page; it fetches the index and the files with `fetch()`,
so the host must answer with `Access-Control-Allow-Origin: *` (CORS). Measured 2026-12-12 [M, curl -I]: GitHub Pages
(`https://<user>.github.io/...`) and raw files (`https://raw.githubusercontent.com/...`) both send it. A GitHub release
page sends none (its asset downloads were not checked): the standard asks for Pages or raw files, or any static host
that sends the header. A repository URL must be https.

**The Lamps tab with repositories:**

- The user adds a repository by its base URL and removes it again; the list is kept in the browser (the manager's
  local storage), never on the DN2. Ours is listed first by default and can be removed like any other.
- The tab lists the lamps of every added repository, each with its source (the repository's `name` and URL), and the
  lamps installed on the DN2 (from LAMPS STATUS) with the repository they match, if any.
- **The same lamp id in two repositories:** both are shown, each with its source and version; the user picks which
  one to install. The installed one is matched by its sha256 when a repository lists that exact file, otherwise it
  shows as "installed, source unknown".
- **A repository that cannot be reached** (network, CORS, a bad index): its lamps are not listed, and the repository's
  row says why ("not reachable", "no CORS header", "index not valid: <what>"); the other repositories still list.
  Nothing installed on the DN2 changes.
- **Lib dependencies across repositories:** the rule of section 1 holds. For a lamp it shows each missing lib and
  where it can be found ("needs lib a2 v2: in w0ts lamps", or "not in any added repository"), and never installs it
  by itself.
- **Nothing is installed, updated or removed without the user's click** on that lamp. A newer version in a repository
  is shown as "update available"; it is not fetched until the user asks.

## 5. The base ABI, and how it stays stable

- **DSP:** a jump table at a fixed address in the base: frame services (voice in/out pointers, the parameter block,
  the guard's account), and the silence stub (the shared helpers are library units, 5.1). Entries are only
  ever added at the end. An entry's meaning never changes; a change means a new entry.
- **ColdFire:** the same idea: a table of base functions (draw a parameter page from a description, value text,
  curves, popup lists) at a fixed address in the C chunk. Description-only genies (kind 2) call nothing: the base
  draws them.
- **Version:** major.minor. A minor is bumped for each appended entry, a major only when an entry has to break.
  From the freeze on (Q7, stage 5), every release's gate checks that the table matches the previous release's,
  entry by entry (a new gate step, "abi"). Before it, "abi" checks only that the version is bumped whenever the
  table changes.

### 5.1 Shared library units (Q4: decided, option a)

**Who shares what [M, 2026-12-12, scripts/plugin_inventory.py's machine part on claude/dsp-ondemand 989ba9ff]:**

| Shared by | Bytes | Where it goes |
|---|---:|---|
| Machinedrum engines only | 4,652 | inside MACHINEDRUM (Q2: one genie), no lib |
| FM+ x3 only | 1,510 | inside FM+ if it is one genie; a lib "fm" if its three machines are three genies |
| MNM-style (SID, DPRO x3, VO-6) only | 1,366 | a lib "mnm" (five genies) |
| ANALOG2 + JUNO (a2lad 726, a2inc 144, a2rc 52) | 922 | a lib "a2" |
| DRUM + PLAITS (pldk_soft, pldk_svfset, pl_sinp, pldk_svf) | 426 | a lib "pl" |
| 3 to 9 families (ol10 108, pldk_exp2 106, olr1 102, exp2 78, recip 50, ol17 24) | 468 | a lib "core" |
| **All shared** | **9,344** | **up to 4,692 B in libs** (without MD's, and FM+'s if it is one genie) |

The genies that need libs: ANALOG2 1,136 B of shared helpers, JUNO 1,030, PLAITS 792, DRUM 608, TB303 260,
SOPHIE 260, DRONE 214 [M]. Sharing saves little room either way: at most ~4.7 KB, against ~114 KB for 16 of the largest
machines.

**(a) Library units (the User's idea).** A lamp "lib" holds versioned units (kind 5: core, a2, pl, mnm, fm). Each
genie declares the libs it calls (id, major, min minor). The loader:
- before a genie goes LIVE, brings in each lib it needs if no copy of that major is LIVE yet: FREE -> LOADING ->
  VERIFIED -> LIVE, like a genie;
- counts each lib's users; when the last user is retired, retires the lib;
- patches the genie's calls to each export (relocation list) with the address of the lib copy it was given. The
  call is a direct `CALL addr` (no extra cost per call).

Load order: the lib goes LIVE in the same block as its first genie or earlier, never later. The pointer swap that
starts a genie waits until every lib it needs is LIVE. A lib whose check fails refuses every genie that needs it
(silence, as for a genie).

Two genies that need different lib majors (e.g. core 1.x and core 2.x): both copies are loaded, and each genie's
calls point at its own copy. It costs the room of one more copy (468 B for core, 1.5 KB at most). Within one major the
loader keeps the highest minor installed, which every genie of that major accepts.

**(b) Helpers in the base ABI.** The shared helpers move into the base and get jump-table entries (section 5).
- No load order and no version conflict: entries are append-only, so a changed helper is a new entry and the old one
  stays forever.
- They are always resident: up to 4,692 B of the boot stream and of L2 [M], used or not. The boot room is not the
  limit once the machines move out (~160 KB regained, section 8).
- A fix to a helper means a new base firmware (and a new ABI minor); a fix to a lib unit is a lamp installed over the
  link.

**Both options share one constraint [M, probe 3, on-demand.md 8.3]:** no register-indirect CALL. selas writes
`CALL (M14, I12)` as a JUMP (LA), which pops the PC stack. Calls between units, whether into the base's table or
into a lib, are direct `CALL addr` lines that the loader patches through the relocation list.

**Recommendation: (a) library units.**
- A lib is in the pool only while a genie that needs it plays.
- Libs are fixed and updated like genies, without a new base.
- The base ABI keeps only frame services, so it stays small, and fewer entries have to be right at the freeze (Q7).

What (a) costs: the loader's lib counting and patching, and two gate cases: a lib refused, and two majors side by
side (section 9). Not measured yet: the loader's code size for either option, and whether selas writes `CALL (PC, n)`
correctly (if it does, a unit's internal calls need no relocation).

## 6. The loaders

- **DSP (on-demand.md sections 4-6):** a library in DDR, a working pool in L2 run through the I-cache, slot states
  FREE -> LOADING -> VERIFIED -> LIVE -> RETIRED, a pointer swap at a block boundary, a CRC on each copy, and silence
  when a genie fails. The cache steps come from the probe's verdicts (probe 4, on-demand.md 8.3). A genie's data areas
  (2.3) are handed out from three pools: a small reserved L1 pool, an L2 pool beside the code pool, and DDR. If a
  genie's declared needs do not fit, it is refused and its track stays silent.
- **ColdFire:** the base's lists are built at power-on from the built-in base plus every lamp that checked. A
  machine's page is drawn by the base from its description. Kind-3 code units (PARA, FILTER 2's page, the insert
  pages) come later, after the description-only path works.

## 7. Selection UI: lamps and genies in two columns (decided)

- **The list:** one row list, lamp by lamp. The built-in base comes first ("dn2": stock's machines; then the lamps
  built into this firmware), then the installed lamps in their order hint. Ties are broken by lamp id.
  - **The built-in lamps (decided, the User 2026-12-12):** DN2 (FM TONE, FM DRUM, WAVETONE, SWARMER, MIDI), WISHES (the
    rest of ours), DT2 (the sample machines), in that order (the User's). The old Elektron machines get lamps of their own:
    **MD** (MACHINEDRUM) and **MNM** (MONOMACHINE). The User has not placed these two; they are appended after DT2 for
    now (DN2, WISHES, DT2, MD, MNM), and the User can still move them (one line, `coldfire.MACHINE_LAMPS`). MIDI is
    DN2's fifth entry, after SWARMER (the User). Five built-in lamps: the left column's first page keeps one row for
    the first installed lamp; more lamps go on its next pages, six a page.
  - **MD+MNM (decided, the User 2026-12-19: "one category with one entry is a waste"):** MD and MNM are ONE lamp in
    MD's place: MACHINEDRUM, MONOMACHINE, then TRX-SD while the md lamp is in. Without the md lamp MONOMACHINE stands
    there alone. Five built-in lamps again (DN2, WISHES, DN2MK2, DT2, MD+MNM): RIFT's fits on the left column's first
    page. `coldfire.MD_LAMP` is the name; a TRX-SD sound keeps the lamp FILE's name, "MD" (`coldfire.MD_LAMP_FILE`,
    `WT_GENIE`), as before: that is what the User installs. The list's order (MD before MNM) is unchanged.
  - **DN2MK2 (decided, the User 2026-12-12, later):** a lamp of its own for De-Pattern's (upstream's) engines, after
    WISHES: the left column is DN2, WISHES, DN2MK2, DT2, MD, MNM (one lamp since 2026-12-19), then the installed lamps. FM+ STAT, FM+ PAR and FM+ DYN
    (types 18-20, upstream's v0.59: docs/design/machines/machine-types.md) move from WISHES to DN2MK2. The DT2 sample
    machines (FLEX among them, after GRID) and MD stay grouped by kind, though they are upstream's too. SOPHIE, TB-303
    and PLAITS stay in WISHES, with their credit (THIRD-PARTY.md) on the lamp's info page wherever the base or the
    manager shows lamp info (the base has no such page yet). Six built-in lamps fill the left column's first page.
    The lamps repository gets the same split (a `dn2mk2` lamp with the fmplus genies): the main session's.
  - **For the lamps repository's manifests:** MACHINEDRUM goes to an `md` lamp and MONOMACHINE to an `mnm` lamp (not
    `wishes`). The main session passes this on.
  - **The layout (decided, the User 2026-12-12: "Super cool yes"):** as the M3 mock-ups. Lamps left (the cursor's lamp
    inverted), the lamp's entries right, six a screen. INSERT SEL's and FILTER 2 SEL's OFF is its own left entry.
  - The lamp's name comes from its header; its order is the order hint, which the User can change on the manager
    page (stored in the LAMPS index, not in the lamp).
- **Reuse of msel.c [M: read 2026-12-12]:**
  - MACHINE SEL already draws over stock's MachineListView, and stock still holds the rows and the cursor (+420 row,
    +424 page). Stock's row builder already puts a divider wherever our group(type) changes. **A lamp is that group:**
    the rows stay stock's, ordered by lamp.
  - New: the row list itself is built in RAM at power-on instead of compiled in. The patched list stock reads
    (LIST_NEW) moves to RAM, with the same row format [E: to confirm in the emulator that stock reads it each time
    the view opens].
  - The drawing changes from the 12-cell grid to: left column = the lamps present (the cursor's lamp inverted);
    right column = the rows of the cursor's lamp (six shown, with the existing scrollbar).
  - FUNC + UP/DOWN hands stock as many UP/DOWN as it takes to reach the first row of the previous / next lamp. This
    is the same trick FUNC + SYN uses today to switch pages.
  - (2.1, the User 2026-12-26: "a group without anything is not a group") a lamp that holds no row (its lamp file not
    in, unticked or refused) is not drawn in the left column and FUNC + UP/DOWN goes past it (csrc/msel/mlamp.c
    ml_jump, lamps; every list: machines, filters, FILTER 2, inserts).
  - Reused as they are: cell(), scrollbar(), title(), the entry callbacks, msel_key's FUNC handling, LIVE SELECT,
    the page dots.
  - Rewritten: grid() and sel_draw() (~150 of msel.c's 1,195 lines [E]). The emulator test that walks every row
    stays, with the lamps added.
- **A project's genie that is not installed:** the right column shows its row under its lamp's name, greyed, with
  "?" before the name (both are kept in the wishes record). The track is silent, and its parameters are kept
  untouched and saved back as they were. Picking another machine replaces them, as today.
  - **Built (the User's (A), 2026-12-12):** every genie keeps its Multitone registry number (registry/firmwares.txt;
    a new Wishes genie takes a free number of 50..62). Every type up to the registry's last, 62, that the build has no
    machine for is reserved (`dnfw.engines.machines.REGISTRY_TOP`, `dnfw.mnm.machines.FREE`), so the tables run to
    62 (TYPES_LAST 62, the DSP's machine lookup 63 words, exactly its room before the sample voices' state) and
    stock's LOAD (bound 64) keeps it. Such a track plays on the MIDI machine's slot (silent), shows "?" in the track
    box, and MACHINE SEL draws a "?" after the lamps with the track's dot (mlamp.c `unknown`; on the lamps' last page
    when it has room: five built-in lamps leave one). Measured by `scripts/emu_genie_type.py` (stock's own LOAD then
    SAVE: the stored bytes the same as a sound of ours makes, the type byte itself) and `test/test_genie_type.py`.
    Past 62 no firmware hands a type out: stock's rule stays (FM TONE). The genie's own name ("?NAME"): stage 3 item 8,
    below.
    The DN2's M9 round [M]: MACHINE SEL opened again on such a track (after a list on another machine) showed the dot
    on DN2 and no "?": stock puts the cursor on row 0 (FM TONE) when no row has the type, after LIVE SELECT has taken
    its baseline, and LIVE SELECT previewed it (FM TONE committed while the list was up; NO put 35 back). Fixed in
    msel.c (M12): a cursor move previews only within 0.5 s of a key that moves it (UP, DOWN, LEFT, RIGHT) or a knob;
    stock's own moves (the opening, a model change) preview nothing; the machine page marks the type the track's sound
    has now (a byte changed with no model change left stock's +412 behind). `genietype` holds the DN2's sequence.
    On the DN2, M12 665ffcef [M, the main session, slot 3]: with type 35 the "?" row after MNM with the dot, nothing
    previewed (the byte 0x23 with the list up 1.6 s and through a 4 s recording, track 1 at 0.0 on Overbridge while
    the mix played), NO kept 35; LIVE SELECT on ANALOG 2 as before (DOWN and a rest previews DRUM, NO restores, YES
    keeps).
  - **Type 58 is TRX-SD's, for good (the main session, 2026-12-13; lamps a96c4d9: `md/machinedrum/genie.toml`
    `[types] trx_sd = 58`):** stage 3 item 7's machine genie. `dnfw.engines.machines.GENIE_TYPES` holds it, so no other
    machine of ours takes 58, and a project saved with the test lamp still means TRX-SD when the MD lamp ships. Without
    the lamp, 58 stays a reserved type as above (silent, "?").
  - **Stage 1 under stock (Multitone's s1type.c, read 2026-12-12, not changed):** stock 1.12's loader keeps only
    -1..4, so such a sound opens as FM TONE with its values (it plays as FM TONE there, not silent); on a member boot
    the type guard (B2, `mapped`: every type stock changes, 5..254, a reserved one included) stashes the stored type
    and gives it back on SAVE while the stored bytes 94..241 hash the same: an untouched sound is saved with its type,
    an edited one as FM TONE, as for any Wishes machine. On a STOP boot (no member) nothing is patched: stock's rule.
- **Filters, FILTER 2 SEL, INSERT SEL and the A/B/C FX swaps** get the same two columns, as the User's "the
  two-column list everywhere there is a list of items" asks. The difference: their lists are short (inserts ~15, FX
  a few). A lamp with one item still shows as a lamp (Q6, decided).

### 7.1 The star: genies of which 16 voices do not fit (decided, the User 2026-12-12)

- **The budget** is a base constant, published in LAMPS STATUS with the ABI version: the cycles a frame leaves our
  voices with 16 tracks busy, i.e. the frame's length minus the stock's tail after our voices at its 16-voice peak
  (what the frame guard holds as TAIL, dnfw.perc.guard, v0.32) minus the base's own fixed work. The guard's run-time
  limit is the same measure taken live (about 0.6 of the frame with few voices, less with sixteen [D: guard.py's
  notes]). Until it is measured it stays a named constant. It is read on the DN2 with upstream's `tools/dn2diag.py
  guard` (v0.97, De-Pattern, 2026-12-12: a read-only USB readout of the stock engine's time before the mod's voices,
  the time limit and each track's voice cost), once v0.97 is merged into main after 1.1.0; no measurement of our own
  is built for it [not measured yet].
- **The test:** a genie's 16-voice cost = 16 x (cycles per voice) + 16 x (cycles per track), both from its kind 6
  entry; inserts and filters: (cycles per instance) x the most instances the base allows of them. Over the budget: a
  star after its name, e.g. `PLAITS*`, in MACHINE SEL's right column and the short lists (INSERT SEL, the A/B/C
  swaps), and the same star in the Lamps tab (from lamps.json, section 4.1). A genie whose header has no cost entry
  shows the star too (unknown cost counts as over).
- **Static:** from the header and the budget only; it never follows the live load.
- **RIFT's ten, DRUM, TRX-SD (2026-12-19, the User missed the stars):** no header carries a cost yet, so the base knows its
  own lamps' machines: RIFT's from the SHARC runner's dearest strike (`dnfw.rift.asks dearest_strike`), on the load
  table's scale. Nine get the star (SPALL the nearest, 20,620 of 18,540 a voice); CONTACT has none: 2,899 cycles
  at the most, 3,943 on that scale (measured: the rift step's 16 in a chain, each reading the next track, GAIN and LEV at 127; not
  measured: that the track it reads sounds, which its code has no branch on, and tracks routed into it through the matrix, which
  add to it). DRUM's cost was lost by a name match and is in now: 17,038, no star; TRX-SD 8,810, no star. FLEX has
  no measurement and no star. A wide machine (64..95) has none either until its header says a cost.
- **The lampised machines and any other wide machine (2026-12-21):** the base knows its own lampised machines' cost
  (`dnfw.lampise.cost`: the dearest block `scripts/lampise_check.py` has shown of each unit, on the load table's scale as
  RIFT's): PD 5,896, ANALOG 6,270, BD 4,960, TERRAIN 11,921 a voice, no star; PLUCK 93,405 (its low-note block fills the
  whole string; 22,356 runner instructions with the knobs moving, also over), the star. A wide machine's type is given
  at power-on, so `csrc/msel/mgenie.c` fill3 sets its star there from the machine's word (`MSEL_WIDE_WORDS`, `MSEL_WIDE_STAR`); a wide
  machine not in that table gets the star (unknown counts as over, the rule above). [M: the runner; not on a DN2]
- **FILTER 2 (2026-12-21, the User: "filter 2 should have stars"; 2026-12-26: set by a DN2 count at the worst corner,
  not by the model's cost):** FILTER 2 runs on a voice beside that voice's machine, so its star is a DN2 count of 16 FM
  TONE voices with FILTER 2 on each: the table of DN2 counts' one FILTER 2 row (`src/dnfw/load/voices.csv` 0.F2,
  `dnfw.load.voices.filter2`, `msel.filter2_stars`). Under 16, every TYPE but OFF gets the star; at 16, none. One row
  for every TYPE, not one a TYPE: every TYPE played 16 at its default knobs (main-8cdf310f/bench-8 T01-T11) and the
  dearest at their heaviest corner (SVF FREQ 0, LOWPASS 4, COMB + with PAR; RES, DRIV, ENV 127, MIX 64: 16 each,
  f2c-544d/bench-8), so one count says it; a TYPE that comes out under 16 one day gets its own row. **2.1: no FILTER 2
  TYPE has the star.** [M: the DN2, 2026-12-26] The cost star it replaces (the model + the dearest stock machine +
  FILTER 2 ON's fixed part / 16, every model over) was the emulator's [`scripts/emu_coupled_f2.py`, d 1.05-1.135];
  the DN2 plays them clean.
- **What happens past the budget is today's guard:** before each voice the guard checks that the voice's expected
  cost still fits under the frame's limit; a voice that does not fit is silent for that block (its buffer zeroed, its
  state kept) and counted (SKIPS; the slots skipped since the ColdFire last heard, SKIPMASK, go to the ColdFire in
  smp's idle packet) [D: guard.py]. So with a starred genie on many tracks, some voices drop out for some blocks;
  nothing stops. If cheap: the machine page of a starred genie shows a line such as `16 VOICES: OVER, SOME SKIP`, and
  the skip count the ColdFire already receives [E: the room on the page is to be checked in M3].
- **Nobody can hide a heavy genie:** the lamp build tool measures each genie's cost in the SHARC runner (cold, the
  worst case of its parameter sweep) and writes it into the header; the gate checks that the header's numbers are not
  below the measured ones (section 9). A third-party lamp without a gate record still shows the star from its header,
  and the Lamps tab marks the cost "not checked".

### 7.2 Checkpoint A on the DN2: RECT's unit runs (stage 3 item 1, 2026-12-13)

The main session's round [M], build `DN2wishes_lampsS3b_e87f1bb1_TEST.syx` (4ed2208f) in slot 3 with `rect_e87f1bb1.lamp`
(ABI 0.3, base key 0x63cd5a86): LAMPS STATUS 1 lamp, 1 DSP unit in; `loader_read.py` ST 5, LIVE 0x1, REFUSED 0, INV 1,
BOOT_OK; `scripts/genie_diag.py` (read only, the DSP peek): the genie table's three words PATCHED. RECT in INSERT 1 on
track 13, the pattern playing, MIX 71 %: the pre pass's record type 14 (RECT), MIX 90; C['gl'] RECT run's return
(0xbd72bf); rc -1.0; RECT's run count CNT_G0 4,127 -> 37,117 in 5 s; guard refusals +0. Control, MIX 0 %: +0 in 5 s.

- **A fresh pick sends OFF until MIX is turned up.** `csrc/inserts/ins.c` picked(): a type picked starts at MIX 0 (the
  User, 2026-11-16), and a slot at MIX 0 is sent to the DSP as OFF (mix_off). The first read of this round (MIX still 0)
  showed every record OFF and the count still; it was the rule, not a fault. Every DN2 read step of an insert says
  "turn MIX up first"; `genie_diag.py` reads the ColdFire's slot when the record is OFF and says when MIX 0 is why.
- **The 1.1.0 build (27dd20fb) does not answer the DSP peek** on the DN2 (status 5, three tries, no wr_ld there) [M]:
  this session's expectation that it would was wrong. Records-only reads work on the 2.0 test builds only.

**Item 2 on the DN2 (the main session's round [M], 2026-12-13):** build `DN2wishes_lampsS3c_02bc882c_TEST.syx`
(60d3db07) in slot 3. The S3b lamp (key 0x63cd5a86) was refused whole ("built for another base", 0 of 0 genies, nothing
reached the DSP, BOOT_OK). `rect_02bc882c.lamp` (ABI 0.4, key 0xf3d05e42) was accepted, 1 of 1, LIVE 1, BOOT_OK. RECT
on track 13 INSERT 1 at MIX 70, playing: the genie table's 3 words patched, gl at the run step's return, rc -1.0,
CNT_G0 +32,956 in 5 s, guard refusals +0. At MIX 0: +0.

**Item 3 on the DN2 (the main session's round B [M], 2026-12-13):** build `DN2wishes_lampsS3d_5c41d1d6_TEST.syx`
(sha256 7a90d770...) in slot 3, track 13 INSERT 1, nothing saved. (1) `rect_5c41d1d6.lamp`: accepted 1 of 1; INSERT SEL
lists RECT with its icon (WISHES column, between JUNO and RING); its page's labels RECT DRIV TONE / LOW PGAIN AUTO MIX;
MIX up and playing: CNT_G0 +22,037 in 5 s. (2) `rect_drv2_5c41d1d6.lamp` (name WISHES TEST): accepted 1 of 1, the
page's DRIV knob reads DRV2 (the page reads the lamp); CNT_G0 +20,921. (3) No lamp: INSERT SEL goes JUNO -> RING, RECT
absent. Not done on the DN2, resting on the emulator steps alone: the FX 1/3 swap lists with and without the lamp
(`fx1swap`, `insel`), and a slot holding RECT with no lamp shown "?" and sent as OFF (`insmove` fact 7: it needs a
saved project, and nothing is saved on the DN2). Panel trap for read steps: INSERT SEL's first DOWN from OFF enters the
WISHES column; RECT is 10 DOWNs after that.

**Item 4 (relocation, first-fit placement) [M], 2026-12-13:** commit c706cd80, build
`DN2wishes_lampsS4_c706cd80_TEST.syx` (226ca6f2...). On sandbox: `reloc_proof` (each unit reassembled by selas with its
own addresses moved = the ColdFire-style moved code, byte for byte: TRX-SD 14 relocations, RECT 8), pytest 122, gate
`--only` preflight to coldfire, rammap, boot, link16 (lamps.c's placed library = lamp.py's, a version-1 lamp and a
relocation past the code refused), loader (11 runs; `moved`: TRX-SD's unit 192 KiB away from its link place, LIVE, the
good run's output word for word). On the DN2 (the main session's round C): `rect_c706cd80.lamp` accepted 1 of 1, the
DDR library the ColdFire's (1 unit, sum 0x1aa54bb4), LIVE 1, BOOT_OK; the genie table's 3 words patched as the facts
for RECT at the pool's start 0x80A00000 (its link place 0x80A10000: it ran moved); RECT in INSERT 1 playing, CNT_G0
+20,931 in 5 s, no DSP stop. Control: item 3's version-1 lamp alone, "accepted, some genies refused", 0 of 1 (mask
0x1), LIVE 0; its description still taken (RECT listed, its page drawn), the insert dry (+0). `loader_read.py --lib`
now prints each unit's place from the ColdFire's library.

**Item 6 (FLNG and FILT, back from af578ecb as genies) [M], 2026-12-13:** `design.GENIE = (RECT, FLNG, FILT)`; their DSP
code is units only (`u_flng` 125 code words, 7 relocations; `u_filt` 179, 21), each genie with its own steps
(`loader.INS_GENIE_STEPS`: RECT values and run, FLNG and FILT run alone: the genie table has 4 entries). FILT's leaf
calls take the new DSP service `sine` (ABI 0.5, base key 0xbf0966a4). The ColdFire keeps no FLNG or FILT data: their
descriptions (`lampdesc.FLNG`, `FILT`, 72 bytes with the place map, 3.3) carry the names, labels, defaults, routes,
FILT's swap MIX always on; FLNG's page DLY DPTH RATE FDBK over fields DPTH DLY RATE FDBK. Still in the base, keyed by
type number as RECT's are: the value units (`engines.units`), the guard's cost and load.c's, the swap knob's animated
icon, FILT's dry on a swap pick (fxs.c `filt_dry`). `tools/dn2lamps.py pack-wishes`: the "wishes" lamp with all three
(2,396 B). On sandbox, build 607aebd2: reloc_proof 12 PASS; pytest 185; gate `--only` preflight to coldfire, rammap,
boot, meter, overviews (its M.SEL positions skip the unlisted genies: no lamp on the snapshot's +Drive), insovw,
readout, msel, insel, livesel, fx1swap (the three descriptions put in as lamps.c takes them: the lists with
RECT/FLNG/FILT, FILT's pick setting OVER to 64), lists, insmove, insowner, link16, loader, and the SHARC runner's
inserts (2f: RECT, FLNG and FILT LIVE, the reference's bit for bit in INSERT 1 and the swaps; 2g: each genie with no
lamp dry, its run count +0, moving with the lamp), inspost, insall, stockout: all PASS.

**Item 7 (TRX-SD as a machine genie on type 58) [M], 2026-12-13:** the base has a genie slot after MD's and MNM's
machines in the machine dispatch (`md.voice.GENIES`, "GENIE 58": its four steps empty in the base); `lamp.MACHINE_GENIES`
binds the MD unit's patches to that slot (no longer to the built-in TRX-SD's entries, M1's test) and adds one patch:
the DSP machine lookup's word for 58 (`loader.lookup_dm`) from the MIDI machine's slot (4, silent) to the PERC slot (5).
Without the lamp nothing changes: 58 stays a reserved type. PERC plays the genie as a Monomachine-style voice of MD's
level (`perc.program.GENIE_VOICES`, cost 20,000 [E]). Its description is kind 2's class 2 (`lampdesc.MachineDesc`, 72
bytes: short name, eight labels, default knobs, icon, name; `TRXSD` with MD's defaults); lamps.c takes it, and
`csrc/msel/mgenie.c` (`mg_ready`, after the insert genies at power-on) fills type 58's place in the page tables (labels,
knobs, defaults, names: these tables are one writable copy each now), MACHINE SEL's name, icon and lamp (MD), and puts
58 in the list stock reads after MD's rows. ABI 0.6 (base key 0xd66d73be). `tools/dn2lamps.py pack-trxsd`: the test
lamp "md" ("MD TEST", 2,404 B: the unit and the description). The loader step's genie cases: track 0 on 58 plays
nothing before LIVE and the unit's voice after it, the lookup word 4 then 5, the built-in TRX-SD's count never moving;
"moved" plays the same as "good"; a stale lamp leaves 58 silent. Not seen yet [I]: whether `mg_ready` runs before stock
first copies the list (the emulator calls `smp_boot` itself); the DN2 round shows it. On sandbox, build 495256a2 (the
same file before and after the layout gained the genie's tables): reloc_proof 12 PASS; pytest 137 (test_lamp,
test_waverider_dsp, test_mlamp, test_lampdesc, test_inserts_c, test_genie_type, test_mono); gate `--only` preflight to
coldfire, abi (0.6), rammap, boot, machines (types 62..29 on the tracks), mnmpages, mnmdefaults, msel, livesel, fx1swap,
lists, link16 (lamps: MDESC in, MDESC57 refused, type 58 after MD's rows with its name, icon, labels, knobs and defaults
in place), genietype (58 kept by LOAD and SAVE with no lamp, "?" in MACHINE SEL), loader (11 runs), the SHARC runner's
stockout and mnm-ma+frame: all PASS; decode+map+voice+guard: every check but `map`'s one word of "state: save area,
PERC scratch, idle_load's counters", the same word as on f5180751 before item 1 (below).

**Item 7's fix: MACHINE SEL's cursor on the genie's row, 2026-12-14.** The DN2 round on S8 (16e8cb28, lamps
wishes_1a7a5dbe + trxsd_1a7a5dbe) [M, the User's report]: MACHINE SEL drew TRX-SD under MACHINEDRUM, but DOWN from
MACHINEDRUM went to MONOMACHINE and UP from it to MACHINEDRUM; the cursor never sat on TRX-SD. The cause, in two parts:
(1) stock's list function (0x4004d8b6) copies `msel_list` once, under a guard byte, into a function-local vector (begin,
end, capacity at 0x405cdfb0, guard 0x405cdfc4) and hands out copies of that [D, disassembly]; it had copied the list
before `mg_ready` put 58 in (the emulator step `mgsel`: guard set before the lamps are read [M]). (2) MachineListView
(0x4005b56e) builds its rows once, in its constructor (0x4005b2c0, rows at +388..+392, 8 bytes each), and the view is
kept [D, disassembly; I: made once at the UI's start, which fits fix (1) alone changing nothing in the emulator, M].
The drawing (`msel_mrows_now`) reads `msel_list`, so it showed a row stock's cursor did not have. The fix:
`csrc/msel/mgenie.c` `stock_list_again` writes `msel_list` into stock's copy when it already exists (within its
capacity), and `csrc/msel/msel.c` `rows_again`, when MACHINE SEL opens with stock's row count different from what
`msel_list` makes, calls stock's row builder again and, on the machine page, puts the cursor on the track's type (row 0
if absent). The step `mgsel` (`scripts/emu_mgenie_sel.py`): stock's copy made first (MACHINE SEL opened and shut on a
stock type), then TRX-SD's description in and `mg_ready` called, then type 5 on track 1, MACHINE SEL opened, DOWN, DOWN,
UP, UP: stock's cursor rows 58, 6, 58, 5 with the drawn row the same after each key, DOWN and YES puts track 1 on 58.
On S8 [M]: walk 6, 6, 5, 17 (FAIL); with (1) alone: the same walk (FAIL); with both (build 486e90ec): 58, 6, 58, 5, PASS.

**Item 7's page title, 2026-12-14.** The DN2 on 486e90ec [M, the main session's round]: track 1 on TRX-SD, the SRC
page's title read "?" (its track box TSD, its labels and its sound right). Where the title comes from [M, the emulator
with the build: registers at the title's SAY]: stock's page title 0x400177b2 (vtable slot +76 of the SYN page's view;
the call at 0x4006813e, its SAY at 0x40068146) copies the page descriptor's subtitle and adds " (n/m)" on a page of two
or more. Neither stock's machine name table (coldfire `NAME_SITES`: a build that pointed type 58's row at the genie's
name still drew "?") nor the mode header (0x40063f56, `ins_header`: never called for this page) is on that path. Every
reserved type shares the pages assembly's ONE Removed place, whose subtitle is "?" (`REMOVED_NAMES`), in a chunk the RAM
guard holds constant. The fix: the title's exit (0x40017848, 6 bytes) jumps to `ins_ttl_tail` (`csrc/inserts/hooks.S`),
which calls `ins_page_title` (`csrc/inserts/ins.c`) and replays them; on the active track's genie type with its lamp in
(`mg_title`, `csrc/msel/mgenie.c`) the leading "?" becomes the genie's name from its description (`mg_names`), any
" (n/m)" kept; any other title, and the genie without its lamp, stays as stock made it. The step `mgsel` reads the
title bar's text (the menu harness's new `title` step) on track 1 on 58 before the description is in ("?") and after
the YES ("TRX-SD"): on 486e90ec "?", "?" (FAIL); on the fixed build "?", "TRX-SD" (PASS, the glass drawn "TRX-SD").
Stage 3's steps on that build, aaae7348 (S9, 246408e3) [M, sandbox, 2026-12-14: `ship_gate.py --only`, the preflight
group with each unit, each unit in its own copy of the tree, 1 CPU, its own snapshot]: rammap, boot, bootpoison,
wsguard, engine, linkfast, machines, fuzz, paravoice, dronehold, drumamp, link16, msel, mgsel, genietype, livesel,
lists, wishes, wishitems, loader, abi (0.6, base key 0xd66d73be: the 1a7a5dbe lamps' key), the SHARC runner's
stockout: all PASS; decode+map+voice+guard: every check but `map`'s one word of "state: save area, PERC scratch,
idle_load's counters", as on f5180751. Host tests (test_inserts_c, test_ins_live_c, test_ins_sub_compact,
test_insert_sel, test_mlamp, test_genie_type, test_fxpage, test_matrix_c, test_pools, test_load_budget,
test_waverider_mod): 251 pass once the host builds of ins.c stub `mg_title`; one fails, before this fix too:
test_waverider_mod's machine list order (index 5: 53 where 18 is expected).

**Item 8 ("?NAME"), 2026-12-13:** a sound saved on a machine genie while its lamp is in keeps the genie's names in its
wishes record: `WT_GENIE` (0x0019, `csrc/wishes/wish.h`; no flag bit: its reader checks the type it holds, so one left
behind by a machine change names nothing), 21 bytes: version 1, the type,
the lamp's row name (8), the genie's name (7) and short name (4), each NUL-terminated and printable. `wish_save` writes it
(`genie_keep`, `csrc/wishes/table.c`) only when it differs and never into a record not read yet or locked; the names
come only from the lamp's own description (mgenie.c's copies, which lamps.c checked) and MACHINE SEL's lamp row, never
from typed text. Without the lamp, MACHINE SEL's "?" row after the lamps shows "?" and the genie's name ("?TRX-SD",
`mg_missing`); a field that is not exactly that (another length, version or type, a name without its NUL or with a
byte outside 32..126) is ignored and the row stays "?". A sound saved without the lamp, or by an older build, has no
field and shows "?". **UI choice (the main session, 2026-12-13), for the User to revisit at the DN2 round:** "?NAME" in
MACHINE SEL only; the track box stays "?" (its name is three characters, and the missing lamp's sign stays seen). The
lamp's name is kept for the later layout (the row under its lamp's name, greyed) and is not drawn yet.
On sandbox, build 16e8cb28 [M]: pytest 137 (test_wishes, test_wishes_c, test_wishes_items_c, test_wishes_tags,
test_mlamp, test_lamp, test_genie_type; test_wishes_sources' 4 need a git checkout and the site builder, absent in the
container); gate `--only` preflight to coldfire, rammap, boot, link16 (lamps: track 16's sound on 58 saved through
wish_save keeps the 21 bytes `01 3a "MD" "TRX-SD" "TSD"`, `mg_missing` gives "?TRX-SD", and "?" for a field a byte short,
of type 57, or with a name without its NUL), msel, genietype, livesel, lists, wishes, wishitems: all PASS. Not seen yet:
the row drawn on the DN2 with no lamp after a save with it (the DN2 round).

**Item 9 (the genie's knobs), 2026-12-14:** on the DN2 (S9), TRX-SD's knobs A, B, G showed "Unused=0.03" and the
knob drawn did not move. Measured in the emulator (S9 rebuilt, sha256 identical): the value path is MACHINEDRUM's
exactly. The page's controls are PERC's records (238 TUN1, 242 TUN2, 260 CHAR, ...), the knob writes the same sound
words through stock's setter, the frame for the DSP carries them; MACHINEDRUM on the same track gives the same words
for the same turns (pushed: A 0x4000 -> 0x4600 "6.00", G +0x2000; plain, 3 detents: A +0x2D, 0.01 a detent, the knob
drawn from the coarse byte so it does not move: TUN1 and TUN2 are stock fine records, on MACHINEDRUM too). What
differed was the name: `page.c wr_names` gave kind 54 (type 58) the reserved types' row, "Unused" and "-". Fix:
`mgenie.c mg_label(t, id)` gives the genie's label (its description's, `fill()`'s `mnm_labels`) for record `mnm_rid[j]`
while its lamp is in, and `wr_names` sets both names from it (its cache key carries "the lamp is in"). And without the
lamp the knobs wrote the reserved type's values (measured: A, G moved): `mgenie.c mg_dead(t)` (a type whose place is
Removed, `MG_NONE_LO/HI` from `dnfw.waverider.msel`, with no genie listed) makes `fmt.c smp_quant` return the old word
for a knob-driven write (`notch.c kn_driving`); loads, CCs and MACHINE SEL's reset write as before, and a p-lock is not
covered (it goes through `kn_lock_snd`, read in the code, not measured). The value shown is still PERC's formatter's (B "DEC=-24.00": TUN2's semitones);
a genie's own value text needs its description to carry one (not done). Test: `mgsel` items 6-7
(`scripts/emu_mgenie_sel.py`): S9 fails the four name/no-lamp checks, S10 passes all 20.

## 8. Room

- **Boot stream (section 7) at 1 MiB or less:** only the base. Today's free room is ~4 KB (on-demand.md). With every
  genie moved out: 159 KB of machine code, 9,344 B of shared helpers [M] (up to 4,692 B of them as library units,
  5.1), plus the insert/filter types. Room regained: ~165-180 KB [E].
- **Worst case in the L2 pool:** 16 tracks on the 16 largest machines = 114,306 B [M], plus at most 4,692 B of lib
  units (5.1; less if two lib majors are not both loaded, more by one copy if they are) [M], plus inserts and
  filters (~15 KB [E]). Total ~140 KB [E], inside the ~150 KB pool on-demand.md
  estimates. If DDR execution passes the probe, the pool cannot fill.
- **DDR:** the per-genie DDR areas in 2.3 add up to ~1.8 MiB for the machines, filters and inserts [M, summed from 2.3: MD 536 KB, PLAITS 512 KB, FILTER 2 523 KB, TAPE + CHOR/WIDE 192 KB], well
  inside the DSP's DDR. They can be handed out only to the genies actually used.
- **ColdFire:** descriptions are a few hundred bytes a genie; code units ~5-20 KB each [M, 2.4]. The free span in
  Wishes RAM for them is to be measured with rammap in stage 2 (not measured yet).
- **The DSP memory gauge (the User, 2026-12-16; built):** the CPU meter's DRAM row, the share of the pool the loaded genies
  take, from lou.c's own slot table (`lou_pool_pct`); its look and place: docs/design/ui/meter.md.

## 9. The gate

- **The base:**
  - stockout with no lamp installed;
  - the loader under the RAM guard with hostile lamps (bad CRC, wrong ABI major, truncated, needs over the pools,
    a lamp id that occurs twice): each is refused, the base keeps playing, nothing is written outside the pools;
  - a project that names a missing genie loads, stays silent, and saves its data back byte for byte;
  - LAMPS STATUS reports each lamp's missing libs and libs of the wrong version, as the Lamps tab needs them
    (the User's ruling, section 1);
  - a genie whose lib is missing, refused or of another major is refused alone; two lib
    majors loaded side by side, each genie's calls landing in its own copy;
  - the "abi" step (section 5).
  - **In the gate now (stage 2 M4):** `abi` (with the steps never reused: lamp_abi.json against the tree's base key);
    `loader` (SHARC runner, `scripts/sharc_loader_step.py`: TRX-SD's unit LIVE and bit-identical to the built-in, the
    boot before's library waited out, four hostile libraries and an empty one, `loader_read.py --lib` on the runner's
    memory); `link16`'s `lamps` scenario (ColdFire, under the RAM guard): a bad CRC, another base, a lib missing, a unit
    over another's place, junk, a file cut short, a unit past the pool, the same id twice, (M10) a +Drive read refused
    (that lamp LS_READ, its id free again), LAMP ORDER, DELETE, and
    tools/dn2lamps.py; (M9) `genietype` (`scripts/emu_genie_type.py`): a sound on a type with no genie kept by stock's
    LOAD and SAVE, "?" in MACHINE SEL (section 7). Not yet: libs (no lamp provides one), the ABI major (no ABI table
    before stage 3: a lamp for another base is refused as such).
- **Each genie alone:**
  - its SHARC runner step, rendered from the pool slot it is loaded into (bit-identical to the same code built into
    the base today, which is the reference while genies move);
  - its worst-case cycles at or under what it declares: the runner's cold measure (the caches empty, the genie at its
    pool place), over its parameter sweep, is not above the header's cycles per voice, per track or per instance (the
    star of section 7.1 rests on those numbers);
  - writes only inside its declared areas;
  - its CF description through the UI fuzz.
- **With the base:** loaded, unloaded and swapped at block boundaries for N blocks under the RAM guard; 16 tracks of
  the largest genies (the room worst case).
- A lamp's gate record (sha256, like a build's) goes with it. The manager page installs only lamps whose record
  clears them for this base's ABI.

## 10. Stages, with wall-clock estimates

Each stage ends with something the User can look at, and the next stage waits for the User's go. Stage 2 waits for
probe 4's result on the DN2.

**What the estimates rest on:**
- Probes 1 to 4 of the probe build [M, the branch's commits, 2026-12-12]: 2 KB of new DSP code (the gate and main).
  Probe 1 to probe 4 took 2 h 10 of agent time, with four DN2 rounds by the main session in between. Two of the four
  builds failed on the unit for a bug the runner then showed. One round, from a fix to a checked build, took 35 to
  45 min.
- Building a test build and its quick checks on sandbox [M, probe 4]: 17 min. That is generation 1.5, build 1, the
  unit tests 1, the probe's runner step 1.5, preflight to boot 4.5, mbxdsp 8.
- One SHARC runner step [M, scripts/gate_times.json]: 47 steps, 18.2 h in all, 23 min on average. stockout takes
  29 min, fuzz 19, rammap 10.
- The full gate: 165 steps, 41.2 h of step time [M]. On the farm, a clearing run took 22 min of wall time
  (gate-speed.md, 2026-11-16). The farm is closed; on sandbox, 1 to 3 h [E].
- The FILTER 2 move was planned at 2 h and took 8 (project note, 2026-11-26). The estimates below assume that kind
  of overrun is normal, not rare: they are ranges, and the high end is the likely one for anything new.

Days are agent working days (~8 h), relevant checks included. The DN2 rounds and the User's answers come on top.

| Stage | What | Estimate | Ends with |
|---|---|---|---|
| 1 | Probe: L2 / DDR execution and cache steps | probe 4 on the DN2: 15 min (main session). If it shows a new fault: one more probe, ~1 h + a DN2 round [M, rounds above] | the cache steps and the DDR verdict in on-demand.md 8.3 |
| 2 | Loader (below) | 4-7 days [E] | the base with an empty lamp list, the two-column UI, a hostile-lamp gate, on the DN2 as a test build |
| 3 | RECT, the first genie | 1-2 days [E] | RECT from the "wishes" lamp, bit-identical to the built-in RECT in the runner, on the DN2 |
| 4 | PLAITS | 1.5-3 days [E] | the largest unit and its 512 KB DDR area; the room worst case on the DN2 |
| 5 | The rest, family by family (below) | 12-22 days [E] | every genie moved; the ABI frozen (Q7) |

**Stage 2, the loader, in parts:**
- DSP: library in DDR, pool in L2, slot states, pointer swap, silence stub, relocation, the ABI table, and lib units
  (Q4). This is about 3-5 times the probe's code [E]. 1.5-2.5 days, with its runner step.
  - **M1 done (2026-12-12), in the SHARC runner, then on the DN2 (test build ccc960b2, slot 25):** the DSP core: wr_ld
    (ldr.asm, 1,798 B, shipped with the tables and copied into L2 by the boot part, wr_ldrb, 368 B in the boot stream), its
    L1 part (ldrl1.asm, 536 B: the cache steps of probe 4), the library format (3.1), and TRX-SD built a second
    time as a unit at DDR 0x80A00000 (2,022 B of code, 4 patches, a 2,124 B library) [M, gen_loader.py]. The runner
    step `scripts/sharc_loader_step.py` [M, sandbox]: the unit goes LIVE at block 5 (sum 2 blocks, copy 1, verify 1),
    then the unit's render runs instead of the built-in's, every block's output and state equal to the model's; four
    hostile libraries (a flipped code word, a place outside the pool, a patch outside the tables, a code count past
    the body) are refused, the built-in plays on, and its output words equal the good run's block for block: the
    unit and the built-in are bit-identical.
    Not yet: relocation and pool placement (the place and the patches are fixed per build), slot states beyond
    LIVE/REFUSED, the silence stub, lib units, the ABI table; on the DN2, the unit's run from DDR with its hardware
    loops and the patched tables in L2 behind the caches (the probe ran a NOP sled and stub routines, not a machine).
    On the DN2 [M, the main session, 2026-12-12]: ST 5, LIVE 1, REFUSED 0, INV 1, BOOT_OK; TRX-SD played from the panel:
    the unit's render count 0 -> 4,524, the built-in's 0; TRX-CP and ANALOG 2 left both still; no DSP stop. The sound
    A/B by recording is not done yet.
- ColdFire:
  - the lamp reader and the LAMPS folder in lib.c's region;
  - the "lamp" entry format, LAMPS STATUS and LAMP ORDER;
  - an emulator test.
  - **M2 (2026-12-12):** 3.2 above: lib.c's lamp entries, lamps.c, link 84 / 85, the library out of the tables (the
    build ships none: the lamps bring it), the DSP loader's empty library (ST 5); `dnfw.waverider.lamp` and its unit
    tests; the emulator's link16 `lamps` scenario (lamps.c word for word against lamp.py, LAMP ORDER, DELETE); the
    loader step's `empty` case. Checked on sandbox, test build e90b8e08 [M]: link16 (with `lamps`: four power-ons,
    each library and every lamp's state as lamp.py's, base key 0x8a423132), rammap, preflight to boot, the loader step
    (7 cases), mbxdsp, trkbuf. Not yet on the DN2: a lamp installed and played (tools/dn2lamps.py).
  
  1-1.5 days.
- The RAM row list and the two-column MACHINE SEL: grid() and sel_draw(), and the emulator walk with lamps. Also the
  short lists (Q6). 1-1.5 days.
  - **M3 (2026-12-12), test build 7705d54c:** the list stock reads is `msel_list` in mlamp.c's RAM (96 types; stock's
    builder at 0x4004D8B6 copies begin..end into its own static vector once, the edits LIST_ALLOC/CAP for 96, LIST_BEGIN
    `pea msel_list`, LIST_END `move.l msel_list_end,-(sp)`), group(type) = its lamp + 1 (stock's group function is a
    `jmp msel_group`). The built-in lamps as decided above (DN2, WISHES, DT2, MD, MNM; DN2MK2 after WISHES, and MD+MNM one lamp, since; the gate's `voices1`
    reaches MACHINEDRUM by FUNC + DOWN, lamp by lamp). MACHINE SEL, its filter page, the swap list, INSERT SEL and
    FILTER 2 SEL draw two columns (lamps at x 2..33, the cursor's lamp inverted; the lamp's entries at x 40..121, six a
    screen, the scrollbar); FUNC + UP/DOWN: the first entry of the previous / next lamp (MACHINE SEL: +420 set to the
    row before it, then stock's own UP/DOWN; the short lists: their own cursor). The gate's msel / insel steps read
    the screens by `msel.lamp_screen` and check the jumps by `msel.lamp_jump`. Open: stock's vector is built once, at
    its first call: lamp genies added at power-on must be in `msel_list` before it, or the vector's end (0x405cdfb4)
    set again after [E: where the first call happens is not traced yet].
    Checked on sandbox [M]: the unit tests (test_mlamp new; test_engine_filter's `0 <= t < 32` fails, as on main
    f6303ca5 without M3), preflight to boot, machines (all 25 rows picked, the cursor entry's icon), keepsamp,
    mnmdefaults, hooks, colsw, msel (the FUNC jumps, both columns), livesel, lists, insel, voices1 (MACHINEDRUM reached
    by FUNC + DOWN), fx1swap, rammap, link16 (with `lamps` and tools/dn2lamps.py itself through dn2samples.Link: DELETE,
    install, ORDER, status). On the DN2 [M, the main session, slot 3]: MACHINE SEL as the mock-ups, the FUNC jumps,
    LIVE SELECT; dn2lamps install / status / delete; the lamp accepted at the next power-on ("1 DSP unit in, a 2,136 B
    library sent") but the DSP's loader done with nothing LIVE (ST 5, INV 0). The cause [M, the SHARC runner on the M2
    loader, case `stale`]: a restart keeps the pool's DDR, so the boot before's READY (the same build's sum) and its
    empty library were there; wr_ld read that library at once and was done before this boot's arrived. Fixed: the
    library has its own READY word (loader.LIB_READY in READY's page, written by link.c's K_READY after the library),
    cleared by the boot part in the DSP's first block (BOOT_ARMED); wr_ld waits for it. The loader step's `stale` case
    holds it; `scripts/loader_read.py --lib` reads the library in DDR, the ColdFire's, and what wr_ld took (SEEN_*).
    M4 and M6 on the DN2 [M, the main session, slot 3]: the lamp LIVE, CNT_U moving, CNT_B frozen; M6's ABI line. M6's
    `--lib` got status 5 on every DSP peek: wr_ld's page rides the debug monitor's answer packet every 4th block and
    replaced the answer before the host's READ (the plain page readout reads that same buffer, so it worked). Fixed in
    the monitor (`monitor.h MBX_HOLD`: the answer held until READ; debug-monitor.md section 5), and `--lib` now ends a
    peek without an answer with one line and exit 2.
    Not in M3: the star (7.1; the budget waits for upstream's
    `dn2diag.py guard`), lamp genies in the list (stage 3), FUNC + G's filter popup (msel_grid, still the grid).
  - **M8 (2026-12-12):** FUNC + G's filter list (FILTER 1 and FILTER 2) in two columns (msel.c `msel_fp_draw` through
    ml_draw, the title bar "NAME n/N" over it; the knob popups keep the grid); the star (7.1) from the built-in costs
    (`dnfw.load`'s dearest per type) against `msel.STAR_BUDGET` 296,650, a PLACEHOLDER (the load check's LOAD_AVAIL)
    until the guard readout gives the real budget [not measured]: today PLAITS and WERP get `NAME*`; a built-in type
    with no measurement gets none. A type with no genie: section 7 above. Checked on sandbox [M]: test_mlamp,
    test_genie_type, the build, preflight to boot, rammap, machines, msel, livesel, lists (its new 7b: FUNC + G's list,
    both columns, UP into DN2's lamp, NO puts filter 1 back), insel, fx1swap; `emu_genie_type.py` all ok.
- The Lamps tab in the manager, coordinated with the Multitone session: 0.5-1 day.
- Gate steps (loader, hostile lamps, abi), then the batch's one full gate run and a test build: 0.5-1 day.
- Installer work for 2.0 going public (section 1, "Installer offers the matching lamps"): `site/builder.html`, after
  installing Wishes X.Y.Z, proposes each lamp's latest version with the same X.Y, which the user can decline; the
  `lamps.json` index carries each lamp's X.Y so the installer can pick it. Not estimated yet.

**Stage 3, RECT (decided with the plan, 2026-12-12: RECT first, then FLNG and FILT; they show where af578ecb had them,
INSERT 1 and FX 1/3's swaps; RIFT is in 2.0, one genie per machine and a "rift" lib; genies load on use; one genie word per
pool slot read through LAMPS STATUS):**
- **Item 1 (built, in the runner; not yet on the DN2):** RECT's code leaves the base. `dnfw.inserts.design.GENIE = (RECT,)`;
  the pre pass reaches RECT's two steps ("values": its knobs to the rectifier's constants, "run": DIST's path with the
  rectifier) by a jump to its entries in the genie table `wr_in_gtab` (inserts.asm, after the subroutines), the return
  address in a word of the pass (`C['gl']`, as `one` returns through `C['ret']`: no hardware CALL, the chain keeps off the
  PC stack); each entry a 48-bit `JUMP wr_in_gnone` (straight back) as built, so with no lamp a RECT insert passes its
  voices dry. The steps' code
  is the unit `u_rect` (412 B, 103 code words) at DDR `unit_place(1)`, resolved together with inserts.asm (its leaf calls
  go to the base's copies); the loader's insert units (`loader.INS_UNITS`, genie id 0x100 + type) patch the two table
  entries into JUMPs to the unit (3 patches; the table is the loader's fifth dispatch range). The "wishes" lamp:
  `tools/dn2lamps.py pack-rect` (584 B). ABI 0.2, base key 0xf4cf538d (the key changed with ldr).
  Checked on sandbox [M], test build 3ea6fc49: the unit tests (test_waverider_dsp with test_insert_genie_table, test_lamp,
  test_mlamp, the inserts' tests: 160 passed); preflight to symbols, hwrules (a NOP before the table: BRANCH-WIN), abi,
  coldfire, rammap, boot, machines, voices1, msel, insel, livesel, fx1swap, lists, genietype, loader (9 runs, `insert`
  among them); the SHARC runner's `inserts` (31 checks, 4,436 s, 3.5 GB peak: 2f with RECT's unit LIVE bit for bit
  as the reference, in INSERT 1 and the swaps; 2g with no lamp RECT's voices dry and FUZZ beside it the reference's).
  Seen on the way: the runner's `map` step fails one word of "state: save area, PERC scratch, idle_load's counters" after
  init, on this branch's HEAD before item 1 too (f5180751) [M]; not item 1's, the cause not traced yet. The SHARC steps that play RECT (`inserts`, `insall`, ...) run on the image as
  the loader leaves it with the lamp installed (`loader.preloaded`); `inserts` 2g holds the no-lamp case (RECT dry, FUZZ
  beside it the reference's); the loader step's `insert` case the library of RECT alone (LIVE, the table entries patched).
  Not modelled: the unit runs from DDR through the I-cache; its real cost and the frame guard are for the DN2.

**Stage 3's order (the main session, 2026-12-13):** items 1-4 done; then 6 (FLNG and FILT as genies), 7 (new-type
machine genies), 8 ("?NAME"). **Item 5 (slot states, load and unload on use) moves to the start of stage 5**: until the
genies installed together can outgrow the pool, every installed unit loads at power-on (item 4 places them first-fit),
which changes nothing on the DN2. The User's D4 (genies load on use) still holds; only the order changes. **Rule: no
stage-5 genie merges until load-on-use is in.**

**Item 9 (the sample identity's own copy in Wishes) comes from 1.1.1 (main), not stage 3** (the User, 2026-12-13,
relayed by the main session): Wishes 1.1.1 is Wishes on the new multitone kit submodule with its own sample code
(`MT_SV_OWN`); 2.0 gets it by merging main.

### 10.1 Stage 4: the built-in machines and effects move into lamps (the plan, 2026-12-14)

The main session's numbering (2026-12-14): stage 4 is the move itself, family by family, the first lamp MD. It takes the
place of the table's stage 4 (PLAITS alone) and of stage 5's family rows below; their estimates are redone here. All DSP
figures [M] on 5d5e9b6c (`scripts/plugin_inventory.py`'s machine part, run in the bench container on sandbox: each
machine's step bodies by its dispatch labels, its helpers by transitive CALL/JUMP); the inserts', filters' and the
ColdFire's are section 2's [M, af578ecb], not measured again.

**Which lamp gets what:**

| Lamp | Genies (type) | DSP code [M] | Shared helpers | ColdFire it uses |
|---|---|---:|---|---|
| `md` | MACHINEDRUM (5): the 34 machines TYPE picks (TRX 14, EFM 8, GND 3, P-I 9), one genie (Q2); TRX-SD on 58 (item 7) | 71,550 B as one unit: 66,898 B of the machines' own code + 4,652 B of helpers only MD's machines share; TRX-SD 58's unit 2,220 B (lamp record) | `ol17` (24 B: P-I CC/HH/RC with 7 others) stays in the base | md_page.c 17,574 B, MD's TYPE page tables, the MD UI graphics read from the User's MD OS |
| `mnm` | MONOMACHINE (6): SID, DPRO-WAVE, DPRO-DDRW, DPRO-DENS, VO-6 (ENGN), one genie | 18,004 B own + 1,366 B shared among them (5.1) | none outside | the MNM-style page tables (mnm_*, shared with our engines) |
| `wishes` | SOPHIE 53, TB303 54, DRONE 52, ANALOG2 51, PLAITS 55, DRUM 56, JUNO 57; already RECT, FLNG, FILT (2,396 B lamp) | 3,646 + 4,482 + 3,272 + 10,520 + 29,310 + 16,516 + 3,164 = 70,910 B | a2 922, pl 426, core 468 B: one unit for the lamp keeps them inside, separate genies need lib units (5.1, not built) | PARA (para_one 9,826 B, a kind 3 CF unit); PLAITS' 512 KB DDR area |
| `wishes` (effects) | the other inserts, the A2 filter models, FILTER 2, the FX swaps | inserts.asm types 248..846 B each, a2f 6,580, f2 4,816 + 240 (section 2.2) | the insert pass stays in the base | ins.c, f2_page, fxs.c (section 2.4) |
| `dn2mk2` | FM+ STAT, PAR, DYN (18-20) | 816 + 1,522 + 1,086 = 3,424 B | fm 1,510 B among them | MNM-style pages |
| `dt2` | ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE, BOUNCE, FLEX | not separable yet: smp.asm (22,886 B) holds the sample voices, the recorder and the machines together | | the sampler's pages |
| `rift` | RIFT's engines (its own build: types 35..47 in DN2-Rift) | measured in 10.8: 154,024 B of engine code in DN2-Rift's one program `wr_fsc`; a port onto this base is new work | | |

**The base keeps:** stock's five machines and every tool (section 1), the PERC voice frame that MD and MNM share (the
48 kHz reader, the voice slots, the dispatch, `dnfw.md.voice`'s block / advance / new_track), the frame guard, the loader,
the tables (MD's and MNM's, built from the User's own firmware files), and every helper two lamps share. Pulled out of
the base by the MD move: 71,550 B of PERC's L2 code (perc 168,440, perc2a 16,534, perc2b 3,868 B today).

**Order:** `md` (part B, below), `mnm` (the same shape: one type, its engines inside, PERC's voice), `dn2mk2`, the `wishes`
engines (PLAITS' DDR area, PARA's CF unit), the effects, `dt2` (its cut is new work), `rift` last (a port). Stage 3's
rule stands: **no moved genie merges into main before load on use (item 5) is in**; a stage-4 lamp is a test build on
this branch until then.

**How a move is built (MD's, the pattern for the others):**
- **DSP.** The 34 machines' step bodies (render and trig in perc, host in perc2a, init in perc2b) and their 38 helpers
  of MD's own leave the base for ONE unit `u_md` (71,550 B, 16,373 instructions [M]). The base's four dispatch tables
  keep their 34 MD entries, each a JUMP to one of four base entries `md_genie_<step>` (a small table like the insert
  pass's `wr_in_gtab`): with no lamp each goes to the step's end. The unit starts with its own dispatcher per step (the
  machine index, `VW['mach']`, into its own 34-entry JUMP table, shared bodies once, as `_each` does today).
  - Patches: the four `md_genie_<step>` JUMPs (24 B, 6 words) and type 5's machine lookup word (4, the MIDI slot,
    silent -> 5, PERC's: item 7's rule) = 7, inside `MAX_PATCHES` 16: the DSP's loader does not change.
  - Relocations: 1,067 branch and return-address literals inside the moved code [M], 136 JUMPs of the unit's own
    tables, 4 table addresses, 4 patched JUMPs: ~1,211 [E from M] against `RELOC_MAX` 64. Raised to 2,048 (reloc.py,
    lamps.c; lamps.c's check that no byte is touched twice becomes a bitmap over the code instead of a list scan). 126
    references to base code (the steps' ends, ol17) stay absolute: the base id binds them (3.2).
  - The lamp file: ~71,550 + 4 x 1,211 + headers = ~76.7 KB [E] against `LAMP_FILE_MAX` 64 KiB: raised to 128 KiB. The
    library's room in RAM after the tables is 299,524 B today [M, lamp.room on sandbox]; 233,988 B with the larger
    buffer, above every machine of the table together (~165 KB [E]).
  - A new lamp ABI version (the moved code changes the base key) and `tools/dn2lamps.py pack-md`.
- **ColdFire, in stage 4:** md_page.c and MD's page tables stay in the base (a machine's own page as a kind 3 CF unit is
  later work, section 6). The lamp carries a class 2 description for type 5 that only says "MACHINEDRUM is in" (its name,
  short name, icon; the page stays the base's). Without it: MACHINEDRUM is not listed, a track on 5 plays silent (its
  lookup word 4), shows "?" in its track box and "?MACHINEDRUM" in MACHINE SEL when its sound was saved with the lamp
  (item 8's `WT_GENIE` for type 5 too), and LOAD / SAVE keep its bytes (stock already keeps 5). The emulator steps that
  pick MACHINEDRUM on the gate's snapshots (no lamp on their +Drive: machines, voices1, msel, livesel, lists, keepsamp,
  presettrack, drumamp ...) get the description put in as lamps.c takes it, as fx1swap does for the insert genies.
- **Old projects:** type 5 and TYPE's values 0..33 (`dnfw.md.machines.ORDER`) never change; type 58 stays TRX-SD's.
  A project saved with MD plays MD with the lamp in, and stays silent with its data kept without it.
- **How the move is proven identical:** the SHARC runner's steps that play MD run on the image as the loader leaves the
  `md` lamp LIVE (`loader.preloaded` grows from the insert genies to machine units; m5's steps already run on it), and
  hold the DSP to the same model as before, bit for bit: m5's voice step (all 34 machines), stress, chords, garbage,
  pitrack, the ghost steps, clipinner, dacover/levels; the steps that build their own image and play MD (ampsw's
  drumamp, sharc_cost) get the same preload. A direct A/B on top: the same frames on 5d5e9b6c's image (MD built in) and
  on the new base with the lamp loaded by the loader itself, every output word equal, block for block, all 34 machines,
  at the link place and moved (the loader step's new `md` case); `reloc_proof` on `u_md` (selas's reassembly at another
  place = the ColdFire's moved code, byte for byte). stockout (stock machines only) must pass unchanged; link16's
  `lamps` scenario with the `md` lamp; genietype with type 5 and no lamp.

**Risks:**
- **CPU, not measured:** MD runs today from L2 through the I-cache; a unit runs from DDR. Probe 4 [M]: a 48-bit
  instruction cold costs 9.30 cycles from DDR against 3.66 from L2 (warm 1.17 against 1.12). Sixteen voices of different
  MD machines (up to 71.5 KB of code) cannot stay in the I-cache, so the move can cost real frame time; past the budget
  the guard drops voices (7.1). Only the DN2 shows how much (the guard's SKIPS, `dn2diag.py guard`). The remedy is an L2
  pool (on-demand.md's design; the 71.5 KB the move frees in L2 is room for it), a loader change of its own.
- The format limits raised (relocations, lamp file size) change lamps.c and the hostile-lamp cases (link16's `lamps`).
- Every emulator step that expects MACHINEDRUM in the list on a snapshot with no lamp has to put the description in:
  a broad change across the gate, where a missed one shows as a moved row, not a crash.
- The MD tables and the UI graphics stay in the base, built from the User's own MD OS; the `md` lamp carries only the
  re-coded DSP code [D: mods/waverider.py `_tables`, `_md_ui`].

**Estimates (agent working days, ~8 h, relevant checks included; the DN2 rounds and the User's answers on top) [E]:**
what they rest on: stage 3's items took about 4 to 5 h each [E, read from the gaps between the commits' times: item 6, 13:03 -> 18:01; item 7,
18:02 -> 21:53; the start of each item is not recorded], item 7 being one machine genie on a new type; a SHARC step takes 10 to 45 min on
sandbox (`gate_times.json` [M]); the overruns of section 10 hold.

| Lamp | Estimate | Ends with |
|---|---|---|
| `md` | 2-3.5 days: DSP unit and dispatch 1-1.5; ColdFire (type 5 behind the lamp, "?MACHINEDRUM", the emulator steps) 1-1.5; the runner steps and the A/B 0.5 | a test build + md lamp, MD bit for bit in the runner, on the DN2 for its cost |
| `mnm` | 1-2 days (md's machinery reused) | the same for MONOMACHINE |
| `dn2mk2` | 1-1.5 days (three types in one unit, fm inside) | FM+ from its lamp |
| `wishes` engines | 3-5 days (seven types, PLAITS' DDR area, PARA's CF unit) | the engines from the lamp |
| `wishes` effects | 3-6 days (section 10's two rows) | |
| `dt2` | 1.5-3 days (the cut is new) | |
| `rift` | 9-15 days (10.8: a port, not a cut) | |
| load on use (item 5), before any merge | not sized here | |

**Part B (the `md` lamp) waits for the main session's go:** at 2-3.5 days it is much more than the day the brief allowed,
and it changes the CPU cost on the DN2 (above).

**Stage 5, by family:**

| Family | Estimate [E] |
|---|---|
| MACHINEDRUM (one genie, 67 KB) | 2-3 days |
| MNM-style (SID, DPRO, VO-6) and FM+ | 2-3 days |
| DRUM, TB303, SOPHIE, DRONE, JUNO | 2-3 days |
| ANALOG 2 with PARA (the first CF code unit, kind 3: a new loader part) | 2-4 days |
| FILTER 2 and the A2 models | 1.5-3 days |
| The other inserts and the FX swaps | 1.5-3 days |
| The "dt2" sample machines (Q1: they are part of the sampler today, so the cut is new work) | 1.5-3 days |

The ABI freeze and the third-party lamp notes take 0.5 day more.

- One family's runner steps run in parallel on sandbox in about 25-40 min of wall time [E, from 23 min a step].
- Following the one-gate-per-batch rule, the full gate runs once for each batch that goes to the DN2, not once for
  each family.

**In all:** about 19-34 agent days from the loader to the frozen ABI [E]. With the DN2 rounds and the User's answers
in between, 5-8 weeks of calendar time [E]. The stages are independent enough to be shipped as test builds one by
one.

### 10.2 Stage 4's base: load on use first (the design for the User's go, 2026-12-14)

**The User's correction (14 Dec, relayed by the main session):** the DSP gets only the genies the project uses (D4,
item 5). A genie's unit is copied into an internal L2 pool when a track (or an insert / FX slot) takes it, by a pick or
a kit / project LOAD, and leaves the pool when nothing uses it; the lamps stay on the +Drive and in DDR as the store.
"Do all groups fit in the lamp room together" is not the question. This section is stage 1 of the base: the measured
room, the design, the risks and the estimate. Nothing of it is built yet.

**Measured on 4f0737ab** [M, `scripts/lamp_groups.py` in the bench container on sandbox; static, from the objects'
json and `dsp.regions()`]:

| Group (one unit each) | Machines | Code | Relocations inside | + dispatcher [E] | Base refs | Shared, stays in base | Lamp file [E] |
|---|---:|---:|---:|---:|---:|---|---:|
| `md` | 34 | 71,544 B (perc 55,288, perc2a 14,322, perc2b 1,934) | 1,067 | 1,211 | 125 | ol17 24 B | ~76.7 KB |
| `mnm` | 5 | 19,370 B | 333 | 361 | 35 | exp2, ol10, olr1, recip 338 B | ~21.1 KB |
| `dn2mk2` (FM+) | 3 | 4,934 B | 68 | 88 | 18 | 312 B | ~5.6 KB |
| `wishes` engines | 7 | 72,270 B (as one unit; PLAITS 29,310 alone) | 1,603 | 1,639 | 85 | 260 B | ~79.1 KB |
| `dt2` (smp.asm whole: machines, recorder, link) | 8 | 22,886 B, not separable yet | 570 | | 0 | | |
| `rift` (DN2-Rift 2fd901ac: fascia, smear, mverb, route) | 12 | 170,646 B (fascia 158,618) | 4,575 | | 0 | | ~189 KB as one |

No literal inside moved code lacks a label's note (code_relocs can list every group). After the four PERC groups move,
the base keeps perc 20,486 B, perc2a 208, perc2b 30. None of these groups is Elektron's DN2 code (PERC's machines and
smp.asm are generated by our dnfw programs; MD / MNM tables come from the User's own MD / MNM images and stay in the
base as data); `stockout` must still pass on every port, because the base around stock changes.

**The L2 pool [M, layout; the gate's floor rule: our spans between image + 64 KB (0x2009823C) and 0x200EA000]:**
- Free today: 7,176 B in PERC's span (175,616 less perc 168,440) and 12,740 B at 0x2009823C..0x2009B400 (opt-stock's
  allotment; `stockfx.ENABLED` is False), plus gaps of 8 to 3,034 B. Enough to build and test load on use now with the
  genies that exist (TRX-SD 2,036 B, RECT 442, FLNG 498, FILT 716).
- After the four PERC groups move: **~193 KB in three blocks**: PERC's span less its 20.7 KB frame, ~154.8 KB;
  0x2009823C..0x200A0000 with perc2a emptied, 32.2 KB; perc2b's span, 6.1 KB. 59 KB more lies below the floor
  (0x20089950..0x2009823C), usable only with the User's OK, as FILTER 2's code is.
- **Worst case, every genie at once** (16 tracks can use all 11 machine genies): md 71,544 + mnm 19,370 + FM+ 4,934 +
  wishes 72,270 + TRX-SD 2,036 = 170,154 B; with the effects once moved (insert types 5,526, A2 models 6,580, FILTER 2
  5,056) **~187 KB against ~193 KB**: it fits on paper, by 6 KB, if the three blocks pack well. `dt2` (when cut) and
  `rift` (170 KB) do not fit beside it: the pool CAN fill, so "pool full" needs a rule (below).

**The design:**
- **Store:** every installed lamp's checked unit in DDR (the library, today's; the VISA window), relocated by the
  ColdFire for its DDR place, as now. It also keeps its relocation list (library format 2), so the DSP can place a copy
  anywhere. The store is not the working set: nothing in it runs unless the pool is full (rule below).
- **Who decides:** the ColdFire (C, emulator-testable under the RAM guard). On a machine pick, a kit / sound / project
  LOAD and an insert / FX pick, it computes the wanted set (each track's type, each slot's insert type), chooses places
  first-fit in the pool (lamps.c's `first_fit`, over the pool's three blocks), and writes a request page into DDR over
  the fast link (as LIB_READY is written): unloads first, then loads in track order.
- **Who copies:** wr_ld on the DSP, a phase a block, as today: copy (store -> L2 place), relocate (the move from the
  DDR place to the L2 place added to each relocation; new DSP code, ~25 instructions a relocation), verify (sum at the
  place), patch (the dispatch entries to the L2 copy), cache steps (WBI + ICAINV: probe 4), LIVE. Slot states FREE ->
  LOADING -> VERIFIED -> LIVE -> RETIRED (on-demand.md 6). Unload: the entries back to the silence stub (their words
  saved at patch time), RETIRED for one block, then FREE. The DSP refuses an unload while any slot's type
  (TYPES_OFF) still maps to that genie: the ColdFire's word is never the only guard.
- **What plays during a copy:** the track that changed is silent until its genie is LIVE (its entry is the stub, as
  with no lamp). Other tracks are not touched: the loader's per-block work is bounded (CHUNK) and the frame guard
  reserves it while a request is pending, plus one cold block after each LIVE.
- **Copy time [E from the code and dsp-cost.md's model: instructions + 4 x L2 + 10 x DDR]:** copy 18 cycles a word,
  verify 8, relocate ~40 a relocation. CHUNK 512 (today): ~9.2k cycles a block (1.4 % of the 666,667-cycle frame); md
  (17,886 words, 1,211 relocations) in ~76 blocks, **~51 ms**; a 3 KB genie ~3 ms. CHUNK 2,048 while loading: ~37k a
  block (5.5 %), md ~16 ms; a kit that brings every genie (~187 KB, ~3,900 relocations at 256 a block) ~40 ms at 2,048, ~135 ms at 512. MDMA (no core
  cycles) is the faster option, not checked: whether stock uses the channel.
- **Pool full (the User's call):** (a) the genie runs from its store copy in DDR (works today: M1 on the DN2), counted
  cold by the guard; or (b) refused: the track silent, a notice "POOL FULL". No eviction of a genie a track plays, ever.
- **The DDR cost, for (a) [E from M]:** a 16-voice MD kit of 16 different machines runs at most 50,388 B of their code
  a block (the 16 largest bodies). Cold, DDR costs 1.36 cycles a byte over warm, L2 0.42 (probe 4: 9.30 / 3.66 against
  1.17 / 1.12 a 6-byte instruction): at most ~68k against ~21k cycles a block, **~47k more from DDR** (7 % of the frame,
  ~16 % of the 296,650 our voices get: two to three MD voices). With the I-cache at 16 KB [I: SHL1C_CFG 0x00010101 has
  ICASIZ 0, the smallest of 128K..1024K bits] such a kit never stays warm.

**Risks:** the cold block after each LIVE (the whole I-cache invalidated: ~2.3k cycles of cache steps plus every track's
code fetched cold once [E]); fragmentation of three blocks by variable sizes (no compaction while a unit plays;
moving one is a load at the new place, then a patch); the copy's real DDR cost is not measured (probe 4 timed only
instruction fetch); the request page and the RETIRED handshake are new link traffic; the cost table (dnfw.load) and
the star stay per type, not per place.

**The format limits (after load on use, as the brief had them):** RELOC_MAX 64 -> 2,048 (md 1,211 and wishes-as-one
1,639 [E]; rift as one unit, 4,575, must split into genies + its "rift" lib) and LAMP_FILE_MAX 64 KiB -> 128 KiB
(md ~76.7 KB, wishes ~79.1 KB; rift ~189 KB as one lamp: split). lamps.c's check that no byte is touched twice is a
scan over a 3 x RELOC_MAX list today (24 KiB of .data and O(n^2) at 2,048); proposed: the relocations in rising
order, each at least 6 bytes after the one before (the same rule in reloc.py), which needs no list. The larger file
buffer costs the staging room 64 KiB (299,524 -> 233,988 B [M, plan]); streaming each checked lamp's units to the
store as it is read removes that limit.

**Estimate, one agent, wall-clock [E]** (stage 3's items took 4 to 5 h each, read from the commit gaps; the FILTER 2
overrun of section 10 holds): DSP (request page, slots, DSP relocation, unpatch, the runner step's cases: load,
unload, reload elsewhere, pool full, a request while busy, hostile requests) 10-16 h; ColdFire (wanted set on picks
and LOADs, allocator, status, the emulator step) 8-12 h; the guard's reserve and the cold block 2-4 h; relevant gate
steps on sandbox 2-3 h. **About 22-35 h**, then the limits 3-5 h. The DN2 round (the main session) on top: the guard's
SKIPS during a kit LOAD, the copy's cycles.

### 10.3 Load on use, built: the store in DDR, MDMA1, a full pool refuses (M1 for review, 2026-12-14)

**The User's decisions (14 Dec):** the L2 pool holds ONLY the genies the project's tracks, inserts and FX use; a genie is
copied in when a slot takes it (a pick, a kit / sound / project / pattern LOAD, an insert or FX pick) and removed when no
slot uses it. NO genie ever runs from DDR: DDR is the store (every installed lamp's units, sent at power-on as today's
library), a unit goes DDR -> L2 by MDMA1 when needed. Pool full = REFUSE: the track silent, a POOL FULL notice in our popup
(msg.c `lc_msg_local`, never stock's SAY 0x4005628c); a genie a slot plays is never evicted. The 59 KB below the floor:
not used. The store probe's numbers: store-probe.md 5. Tags: [M] measured, [D] read in code, [E] estimate, [I] inference.

**What changes against 10.2:** no DDR place and no road (a) (nothing runs from the store); the copy is MDMA1, not the core
(64 KB in one 667 us block in the background, setup 236 cycles [M]); a genie that does not fit is refused, never run from
DDR; the units keep their link place (the ColdFire no longer moves them at power-on: it checks them), and the DSP relocates
a copy for its L2 place.

**The store (library format 3, lamps.c -> wr_ld):** as today's library (after the tables, its own sum, LIB_READY), but
each unit record keeps its relocations (header word 6 = R, after the patches: the lamp's own record), and its code starts
on a 32-byte boundary in DDR (header word 7 = the pad words between the header and the code: MDMA1 moves 32-byte bursts,
the probe's MSIZE). The ColdFire checks each record as now (`relocate` as a dry run, nothing moved) and keeps a unit table
(genie id, unit k, code bytes, record offset) for the planner. The library's room ends 4 KB before READY (the request page
and the DSP's state, below).

**The pool (M2, today's room [M, 10.2]):** two blocks, places on 0x100: 0x20098300..0x2009B400 (12,544 B of the 12,740 at
0x2009823C) and 0x200E7400..0x200E9000 (7,168 B of PERC's free 7,176), both declared as our L2 spans (`dsp.py`: the floor
rule and rammap see them). Each moves with its neighbour's size (PERC's tail): computed per build, never typed in.

**Who decides: the ColdFire (`csrc/sampler/lou.c`, new; Python reference `dnfw.waverider.lou`).**
- Every 8 link periods (~5 ms) it works out the wanted set: the genie ids of the 16 tracks' machine types (the kit, as
  link.c's `L_TYPE` reads it) and of the 32 insert slots' types (an FX genie's later, the same way). Polling the kit catches
  every road (MACHINE SEL, the insert page, a kit / sound / project / pattern LOAD) without a hook in each.
- Against the pool's table (what the DSP last reported LIVE or LOADING): unloads of genies no slot wants, then loads of the
  missing ones in track order (track 1's machine, its inserts, then track 2 ...), each placed first-fit over the two
  blocks (lamps.c's `first_fit`, per block). One that does not fit is REFUSED: no op, the track stays silent, and POOL FULL
  shows once (2 s) for each genie newly refused; it is tried again only when the pool shrinks or the wanted set changes.
- A wanted genie is never in an unload op. An unload the DSP refuses (a voice slot still on its type) is tried again
  every ~50 ms; its room stays taken until it goes.
- One request in flight: a new one only once the DSP's page names the last one done; a change meanwhile waits for it.

**The link message (`lou` packets, link.c, like FILTER 2's and the monitor's word packets):** one TDM packet of up to 124
words (RX_WORDS) written to the request page, POOL_DDR + TABLE_READY - 4096 (0x8BFDEE00, 512 B), sent 3 times
(INS_REPEAT: a lost packet); the DSP acts on a seq once.

| word | request page |
|---|---|
| 0 | 'WLRQ' |
| 1 | seq (1.., never 0; this boot's: the boot part zeroes word 1 in its first block, as it clears LIB_READY) |
| 2 | m, ops (0..60) |
| 3 | sum: words 0..2 and the 2m op words, plus a seed |
| 4 + 2j | op j: kind << 24 \| slot << 16 \| unit k (kind 1 LOAD, 2 UNLOAD; slot 0..31) |
| 5 + 2j | LOAD: the L2 place (a DM byte address); UNLOAD: 0 |

The DSP's answer rides in wr_ld's own monitor page (the MBX packet, `OUT_TAG`): page 1, sent every 4th block in turn with
page 0, words DONE (the seq last finished), TAKEN (the seq running), LIVE (bit s, slot s), LOADING, REFUSED (bit j, op j of
DONE), WHY (the first refusal: op j \| code << 8), INUSE (slots whose unload was refused). link.c hands an OUT_TAG page to
lou.c before the monitor's hold logic (lou.c never depends on the debug monitor's state).

**Who copies: wr_ld (`dnfw.waverider.loader`, regenerated ldr.asm), one step a block.**
- Power-on: 0 wait (LIB_READY), 1 the library's sum (CHUNK 512), 2 each unit's header checked (magic, sizes, R <= RELOC_MAX,
  its code on 32 B, its link place) into the unit index; then the cache steps once (the library's lines out of the
  D-cache: MDMA reads DDR, not the cache); ST 5 = serving. Nothing is copied, nothing patched, nothing LIVE.
- Serving: a request whose seq is not DONE is checked whole (magic, m, sum) or ignored (DONE = seq, REFUSED all, WHY bad).
  Then op by op:
  - UNLOAD s: refused (INUSE) while any voice slot's type (PERC's TYPES_OFF words, 16) or any insert record's type
    (inserts.program TABLE, 32) is the genie's; else every patched byte back (the words saved at patch time, by mask), the
    cache steps, RETIRED for one block, FREE.
  - LOAD s, k, place: refused unless slot s is FREE, unit k indexed and in no other slot, the place on 0x100 and
    [place, place + code rounded to 32 B) inside ONE pool block and clear of every slot not FREE. Then LOADING: MDMA1 started
    (the probe's setup; the channel found enabled or running = refused); each block one look at its STAT (IRQERR or 10
    blocks: refused); done: the cache steps (no stale D-cache line of the place is read), verify (the place's sum = the
    record's, CHUNK words a block), relocate (RCHUNK = 32 relocations a block: each field checked inside the unit at its link
    place, the move added), VERIFIED; then the patches (their JUMP fields relocated too, each word in a dispatch range as
    now, the old word saved in the DSP's state page), the cache steps, LIVE. Any refusal leaves the patches untouched and
    the slot FREE.
  - The DSP's state (32 slots: state, unit, place, bytes; up to 16 saved words a slot): DDR, POOL_DDR + TABLE_READY - 3584,
    3.5 KB, the DSP's own (wr_ld's wait phase zeroes the slot states). A refused or hostile request never writes outside it.
- **What plays:** the changing track only is silent until LIVE (a machine genie's type stays on the MIDI machine's silent
  slot until its lookup word is patched, as with no lamp). An insert genie not LIVE passes its track dry (`wr_in_gnone`, as
  with no lamp today): [open, below]. Other tracks: untouched; MDMA1 moves the bytes, the core only checks and patches.

**Per-block worst case of wr_ld while serving [E from the code shape and dsp-cost.md's model; M where marked]:** one step
a block, the largest: the cache steps ~2.3k cycles (a LIVE, an unload, the copy's end); verify 512 L2 words ~2.5k;
relocate 32 ~1.3k; the request's check (up to 124 DDR words) ~1.7k; the in-use check (16 + 32 types) ~0.5k; MDMA1's
setup 236 [M] and a look ~50. **At most ~3k cycles a block (0.45 % of the 666,667-cycle frame), plus the cold block after
each LIVE / unload** (the I-cache and D-cache refilled once: up to ~7k for the I-cache's 16 KB at L2's cold cost [E,
probe 4's 3.66 against 1.12 cycles an instruction]; the D-cache's refill not estimated: the DN2 measures it). wr_ld runs
after MARK0 and before the voices, so the frame guard sees its time; the reserve is for the guardrail (a kit MACHINE SEL
allows must lose no voice while a copy runs): its OVERHEAD (30,000) gains the loader's block and the cold block, LIMIT
320,000 -> ~310,000 [E] (seven P-I tracks, 315,245, would no longer be allowed): [open, below].

**Times [E, from the measured copy]:** a small genie (TRX-SD 2,036 B, 14 relocations [M]): request seen, MDMA, its end,
verify, relocate, patch + LIVE: ~6 blocks, ~4 ms; with the ColdFire's poll and the packet, a pick plays in ~10 ms. An MD
group (~70 KB, 1,211 relocations, after the format limits): ~80 blocks, ~55 ms of that track's silence.

**Tests first (M2), relevant gate steps only:**
- `test/test_lou.py`: the request format, the planner (wanted set, unloads first, track order, first-fit over two
  blocks, refuse + notice once, no eviction, retry of an unload refused in use), its C twin's answers equal (lou.c).
- SHARC runner (`scripts/sharc_loader_step.py`, an MDMA1 model: a transfer started in a block completes at its end, STAT
  then idle; a case holds it running to test the look): load, unload, reload at another place, a LOAD over a LIVE slot /
  outside the blocks / of a unit in another slot (refused), an UNLOAD in use (refused), a request while one runs, hostile
  requests (sum, magic, m, slot, unit, place), TRX-SD playing from L2 after LIVE (its render counts), and every other
  track's output bit-identical to a run with no request while a copy runs.
- ColdFire emulator step `lou` (new, `scripts/emu_lou.py`, under the RAM guard): a MACHINE SEL pick of TRX-SD's genie
  type, a kit LOAD switching genies (old unloaded, new loaded), pool full (a test-only lamp POOLFILL of ~12 KB, made by
  the test, never shipped) -> refused + the POOL FULL box drawn, an unload on a track's change, no eviction of a genie a
  track plays.
- Gate steps: `--only preflight,code-fresh,rebuild,dsp-identity,hwrules,symbols,coldfire,overbridge,rammap,boot,machines,
  engine,abi,msel,mgsel,genietype,livesel,lists,link16,loader,lou` + SHARC stockout and guard + the steps that play the
  genies (the insert genies' steps). No full gate, no gate_parallel.

**Files:** `src/dnfw/waverider/loader.py` (wr_ld, its constants; ldr.asm, ldrb.asm regenerated), `src/dnfw/waverider/mdma.py`
(MDMA1's registers and setup, from storeprobe.py, shared), `src/dnfw/waverider/lou.py` (new: formats, planner reference),
`src/dnfw/waverider/dsp.py` (the pool's blocks as spans, the DDR pages), `src/dnfw/sampler/machines.py` (LOU_REQ_OFF,
LOU_STATE_OFF), `src/dnfw/waverider/cpage.py` (the C constants), `src/dnfw/sampler/guardrail.py` (the reserve, once
decided), `csrc/sampler/lamps.c` (format 3, the unit table), `csrc/sampler/lou.c` (new), `csrc/sampler/link.c` (the `lou`
packets, page 1 to lou.c), the RAM declaration (`dnfw.mods.waverider.ram`), `scripts/sharc_loader_step.py`,
`scripts/emu_lou.py`, `scripts/ship_gate.py` (the `lou` step), `scripts/gate_times.json`, `scripts/loader_read.py` (page 1),
`tools/dn2lou.py` (the DN2 round's readout), tests.

**Room:** wr_ld is 1,946 of 3,584 B today [M, gen_loader]; serving adds ~1.4-1.8 KB [E] (M1's copy-to-DDR phase goes),
so it may not fit its 3,504 B (less the 80 B tail). If it does not: its room grows into the pool's first block (2 KB of
the 12,544 B; the M2 genies need 3.7 KB): [open, below].

**Estimate, one agent, wall-clock [E]** (stage 3's items 4-5 h each; FILTER 2's overrun): DSP (wr_ld serving, MDMA, relocate,
unpatch, in-use refusal, the state page) 10-14 h; the runner's MDMA model and its cases 5-7 h; ColdFire (format 3, lou.c,
link.c, the notice, the emulator step) 9-13 h; Python reference and tests 2-3 h; the guard's reserve 1-2 h; the gate
steps on sandbox 3-5 h; the build, the lamps and the DN2 round script 1-2 h. **About 31-46 h** to M2's report, then the
format limits 3-5 h after the go.

**Open for the User / the main session (M1):**
1. An insert genie not yet LIVE (or refused): its track passes dry, as with no lamp today (proposed), or silent?
2. The reserve: lower the guardrail's LIMIT now by the loader's block and an estimated cold block (~320,000 -> ~310,000:
   seven P-I tracks no longer allowed), or keep LIMIT until the DN2's heavy-kit round measures the cold block?
   (2026-12-14, after the DN2 round: 320,000 is upstream's guardrail, which is not in our build; the loader's reserve
   belongs to VOICE BUDGET and the frame guard: load-on-use.md 3.1 has the proposal.)
3. wr_ld's room, if serving does not fit 3,504 B: 2 KB from the pool's first block (proposed), or elsewhere?
4. Pool full on the DN2 (today's genies, 3.7 KB, cannot fill 19.7 KB): a test-only POOLFILL lamp installed for the round
   (proposed), or only the emulator's check?

### 10.4 Stage 4: the `wishes` effects: units, needs, room, order (stage 1, 2026-12-15)

The brief (the main session, 2026-12-15, the User's "start agents on porting the machines"): the remaining Wishes effects
leave the base for the `wishes` lamp, as RECT, FLNG and FILT did in stage 3 (item 6). This is the stage-1 survey; nothing is
moved yet. **[M]** measured on claude/lamp-fx = claude/lamp-base a3c3a191 with `scripts/effects_inventory.py` in the bench
container on sandbox (selas resolves every text; 129 MB peak): the voice inserts were made genies all at once the way
item 6 made FLNG and FILT (`genie_call` around each run), and the other passes measured by leaving each type out.
**[E]** estimates.

**What there is (DSP code, bytes) [M]:**

| Family | Pass, today in L2 | Per type (its unit, or what leaving it out saves) | Shared, stays in the base |
|---|---|---|---|
| voice inserts (pre pass, per voice, before the filter; also FX 1/3's A/B/C swaps) | inserts.asm 10,262 at 0x200ACC80 | units as genies: TAPE 1,168, FOLD 836, GATER 780, HARM 676, SUB 534, DIST 350, RING 338, FUZZ 238 (8 new, 4,920 B); RECT 428, FLNG 484, FILT 702 (stage 3, run count off) | the pass 5,668 B with all eleven out; FUZZ / DIST / RECT's shared loop `fz_loop` stays in it |
| post inserts (stereo, after the pan, INSERT 1 only) | inspost.asm 7,626 at 0x200AFB00 | CHOR 1,616, JUNO 1,554, WIDE 1,202 (leave-one-out) | the pass 2,868 B with all three out; JUNO's one copy is also the chorus SEND's TYPE JUNO (jsend.asm 934 enters it) |
| bus inserts + send FX engines | fdn8.asm 10,204 at 0x200AA000, xdly.asm 4,644 at 0x200B3E00; insbus.asm 3,490 (the bus pass) | FDN8 (+ LONG, HALF) ~10.0 KB, XDLY ~4.4 KB as units [E: the object less its entry, the TYPE test and the JUMP back to stock] | the entries (the reverb / delay send's call site lands there: TYPE STOCK jumps on to stock's own code), insbus.asm whole |
| A2 filter models (FILTER 1 types 7..11; FILTER 2's ANALOG types call the same code, wr_a2f_half) | a2f.asm 6,580 at 0x200B2400 | SVF 1,024, DIOD 980, MS20 520, OTA 394, LADR 372 (3,290 B; one model alone builds 3,456..3,960) | the slot loop, envelope, cutoffs, controls: 3,290 B |
| FILTER 2 (every slot's envelope; stock's six types through stock's code; the A2 types through a2f) | f2.asm 4,816 + f2cap.asm 240, **below the floor** (0x20088600) | one unit, ~4.8 KB | f2cap (the PAR input copy, at the chain's exit), ampsw's hook A |

- **The FX swaps are not code of their own:** FX 1/3's A/B/C swaps hold voice insert types (fxs.c); moving the voice inserts
  moves them. fxs.c, ins.c, f2_page.c and the overview stay in the base (ColdFire code, a kind 3 unit later: section 6).
- **The send FX:** the reverb send's TYPE FDN8 / LONG, the delay send's XDLY and the chorus send's JUNO run the same code as
  the inserts FDN8, XDLY and JUNO. One unit serves both roads, so a project wants the genie when an INSERT 1 holds the type
  OR the send's TYPE is it.
- **Leaf calls into the base [M]:** the eight new units call `exp2` (all), `fz_peak` (FUZZ, DIST), `recip` (DIST), `sine` (TAPE),
  and three base subroutines not yet DSP services: `ins_auto_pre` 222 B and `ins_auto_post` 74 B (AUTO: TAPE, FOLD, HARM) and
  `tp_sat` 116 B (TAPE alone). `design.ABI_DSP` grows by three, appended (a new lamp ABI version anyway: the base key moves).
  tp_sat could go inside TAPE's unit instead, but a unit has no leaf subroutines of its own today (`_via_abi` routes every
  leaf call to the table): kept as a service.
- **Relocations [E: the asm's label references, which matched RECT's 6 exactly]:** FDN8 ~145-190, XDLY ~90-110, over
  `RELOC_MAX` 64; the others under it. FDN8 and XDLY wait for the format limits (10.2: 64 -> 2,048).
- **Data stays where it is:** every L1/L2/DDR area of 2.3 (insert state, FDN8's diffusers 36 KB and rings, the A2 state in
  L1, FILTER 2's combs) stays a base span, as MD's tables stay in 10.1. Only code moves. Handing data out per genie (section
  6's three pools) is not built; FDN8's 28 KB of bus diffusers (0x200EE000) would be the largest L2 gain from it. (Built
  2026-12-18 for those, for PARA's 32 KB and for MACHINEDRUM's 96 KB of L1: dsp-room-2026-12-17.md 10.)

**Can each be a genie with today's loader?**
- Voice inserts: yes, exactly item 6's pattern (one gtab entry, 3 patches, a unit each).
- Post inserts: yes, with a genie table the post pass jumps through (the same kind of 48-bit JUMP entries, inside a dispatch
  range: either inserts.asm's wr_in_gtab grown, or a range of its own: a loader range is a list entry in ldserve). The post
  pass returns through its own word, as the pre pass does through C['gl']. JUNO's table entry is entered by jsend too.
- FDN8, XDLY: yes, after RELOC_MAX is raised. They are subroutines today (the send's call and the bus pass's leaf call both
  land on wr_fdn8 / wr_xdly): the entry stays base, its body JUMPs through a table entry.
- A2 models: yes as "insert-like" units (a table entry per model, called by a2f's slot loop and by FILTER 2), but they need
  a filter key, not an insert's (below). Per voice is not a problem: the unit is code; the voices' state is the base's.
- FILTER 2: yes as one unit behind ampsw's hook A (a table entry: with no lamp, FILTER 2 is off and the chain is stock's,
  as today without the ColdFire's MAGIC). Its envelopes start from rest when it goes LIVE.

**What they need from the shared loader files (the core agent's; each a separate minimal commit in stage 2):**
1. **lou.c / lou.py (wanted set):** today a unit is wanted by a track's machine type or by one of its insert / swap types
   (`want_all`, key >= INS_KEY). New: an insert key also wanted by the sends' TYPE (FDN8 / LONG -> FDN8, XDLY, JUNO: the
   send pages' words the ColdFire already keeps); a filter key (new range, e.g. 0x200 + model) wanted by a track's FILTER 1
   type 7..11 (the kit's filter type) or its FILTER 2 TYPE 7..11 (f2.c); a FILTER 2 key wanted while any track's FILTER 2
   TYPE is not OFF.
2. **ldserve (`_x_inuse`, `_x_key`):** in use for a filter key: a voice slot's frame filter type (a2f's FTYPE, 16 s16) or its
   FILTER 2 slot TYPE (f2's slot words in DDR) on the model; for FILTER 2: any slot ON; for FDN8 / XDLY / JUNO also the send
   TYPE words. `_x_key` compares one insert type at a time today (5 instructions each): 8 more genies is ~200 B in ldr2,
   which has 136 B left (1,912 of 2,048 [M, load-on-use.md 1]); proposed: a range test (INS_KEY .. INS_KEY + 31, then the
   base's genie mask) instead of one compare a type.
3. **The pool's room: a third block.** Today block A 10,496 + block B 6,912 = 17,408 B. The effects' code sits in one run,
   0x200AA000..0x200B50A4 (fdn8, inserts, inspost, DRONE's BEAT blocks 2,304 B of data, a2f, xdly: 45,220 B). With the
   effects out and the base's passes packed at its start (inserts 5,668, inspost 2,868, a2f 3,290, the FDN8 / XDLY entries
   ~400 [E], BEAT moved after them) **~30 KB [E from M] is free in one block C**. `lou.blocks()` and lou.c (`LOU_BLOCKS == 2`,
   static-asserted) and ldserve's `_x_room` (a loop over `lou.blocks()` already) take a third block.
4. **The unit cap:** `MAX_UNITS` 32 (LIVE / LOADING / INUSE bits, UIDX_WORDS). The effects are 22 units (11 voice, 3 post,
   FDN8, XDLY, 5 A2 models, FILTER 2); with the machine groups of 10.1 (md, mnm, dn2mk2, TRX-SD, the seven engines) 33.
   Either the cap goes to 64 (two-word masks in the page and the request) or units are grouped (the five A2 models as one
   3,290 B unit: 18 effect units, 29 in all).
5. **RELOC_MAX** 64 -> 2,048 (already planned, 10.2): FDN8, XDLY.
6. **The lamp file:** the effects' units are ~37 KB [E]; with the seven engines (~79.1 KB, 10.2) in the same `wishes` lamp
   ~120 KB against LAMP_FILE_MAX 128 KiB after the raise: it fits, with little left.

**The pool with them all wanted at once (load on use):** every effect genie in one project (16 tracks' INSERT 1 and swaps on
every voice type, CHOR, WIDE and JUNO, the reverb send on FDN8, the delay on XDLY, all five A2 models over FILTER 1 and 2,
FILTER 2 on) = 6,534 (voice) + 4,372 (post) + ~14,850 (FDN8, XDLY) + 3,290 (A2) + ~4,820 (FILTER 2) = **~33.9 KB, ~36.7 KB
with each unit's place on 0x100 [E from M]**.
- **In today's pool (17,408 B), a heavy project REFUSES early:** FDN8 (~10.0 KB) fits only block A, alone; XDLY (~4.4 KB)
  then block B; after TAPE and CHOR (~2.9 KB with their rounding) block B is full. A project with the FDN8 reverb, XDLY
  delay, two or three different insert types and an A2 filter already gets POOL FULL for the rest (silent / dry, below).
  With TRX-SD on a track, sooner.
- **With block C (~30 KB): ~48 KB, everything of the effects fits at once (~36.7 KB)**, ~11 KB left for machine genies until
  the machine groups free PERC's room (10.2: ~193 KB). Then ~223 KB against ~207 KB for every machine and effect genie at once
  [E]: it fits by ~16 KB on paper if the blocks pack well; `dt2` and `rift` do not fit beside that.
- So block C comes first: without it, moving FDN8 alone turns a project that plays today into a POOL FULL.

**Order proposed:**
1. Block C and the key range in `_x_key` (core: lou.c, lou.py, ldserve), the post pass's genie table, the three new ABI
   services: one base change, one new lamp ABI version.
2. The eight voice inserts (item 6's pattern; the runner's `inserts` / `insall` / `insmove` on the preloaded image).
3. CHOR, WIDE, JUNO (post table; jsend through JUNO's entry; the `inspost` and `jsend` runner steps).
4. A2 models (filter key, in use by FTYPE and FILTER 2's slots; runner `a2f`, `a2fdef`, the FILTER 2 steps that play ANALOG).
5. FILTER 2 (hook A's entry; `f2env`, `f2page`, the f2 runner steps).
6. FDN8, XDLY last (they need RELOC_MAX, and the send TYPE keys; runner `fdn8`, `xdly`, the bus steps, `mainmix`).
Each moved family: stockout unchanged (stock types never reach a genie: every hook still jumps on to stock's code), its
runner steps bit for bit on the image the loader leaves (`loader.preloaded`, as stage 3), the loader step's `insert` case
grown, link16's `lamps` / `lou` scenarios, genietype for a missing effect genie. No full gate.

**What a DN2 pass looks like (for the main session's round, when stage 2 has a build):** `tools/dn2lamps.py status` lists
the `wishes` lamp with every effect genie IN (kind insert, its type and name); with the lamp installed, each moved effect
sounds as before (A/B by recording against 1.1.0 on the same kit); `tools/dn2lou.py state`: picking an effect makes exactly
its unit LIVE, taking it off unloads it; a project with every effect at once shows no POOL FULL once block C is in; with
the lamp deleted, every slot that held a moved effect is kept, shown "?" and passes dry.

**Decisions for the User (stage 2 waits for them):**
1. **ColdFire descriptions of the moved effects:** (a, proposed) presence only, as MD's in 10.1: the base keeps ins.c's
   tables (names, labels, page 2 of FUZZ / TAPE, SUB's hidden field, AUTO, WIDE's MODE switch, GATER's editor) and a lamp's
   description only lists the type; or (b) full descriptions as RECT / FLNG / FILT, which needs a description format 3
   (page 2 places, fields past 6, the AUTO / PGAIN fields) and ~1-1.5 days more [E].
2. **A filter genie not LIVE (refused, or being copied: ~10 ms from a pick):** the voice passes unfiltered (proposed: as an insert passes
   dry; a closed low-pass then sounds open for those blocks), or silent.
3. **A send TYPE genie not LIVE (FDN8, XDLY, JUNO):** the stock send FX plays in its place (proposed: the hook's STOCK road),
   or the send returns silence.
4. **FILTER 2:** a genie (frees ~4.8 KB of the DSP boot stream; frees no pool room, its code is below the floor; its
   envelopes start from rest when it is loaded) or kept in the base.
5. **The unit cap (with the main session and the core agent):** 64 units, or the five A2 models as one unit.

**Estimate for stage 2 [E]:** the base changes (block C, the key range, the post table, the ABI) 6-9 h; the voice inserts
5-8 h; the post inserts 4-6 h; the A2 models with the filter key 5-8 h; FILTER 2 3-5 h; FDN8 and XDLY with the send keys
6-9 h (after RELOC_MAX); the lamp packing, the emulator steps and the runner steps on sandbox 6-9 h. **About 35-54 h, 4.5-7
agent days**, against 3-6 in 10.1's table: the post table, the filter key, the send keys and block C were not in it. Stage
3's items took 4-5 h each, and FILTER 2's 2 h became 8: the high end is the likely one. With decision 1 as (b): +1-1.5 days.

#### 10.4.1 Stage 2, family 1: the eight voice inserts as genies (2026-12-15)

The User's choices (via the main session, 2026-12-15): block C from the freed effects run; presence-only descriptions; a
filter genie not LIVE plays unfiltered; a send genie not LIVE plays stock's FX; FILTER 2 a genie; the unit cap 64.

- **DSP:** `design.GENIE` adds FUZZ TAPE FOLD HARM SUB DIST GATER RING (each through `genie_call`, as RECT); the base
  keeps three new services for them (`ABI_DSP` += `ins_auto_pre`, `ins_auto_post`, `tp_sat`: AUTO's two halves and TAPE's
  saturator, shared). `loader.INS_UNITS` follows `design.GENIE`; the run counters stay 8 (`loader.COUNTED`: the L1 words
  up to `LOU_W` are full), the first eight genies counted.
- **ColdFire, presence only:** `design.GDESC` (RECT FLNG FILT) are the genies whose page, labels, defaults, routes and
  swap holds come from their description (`INS_GDESC_MASK`, `genies.c ins_gfull`). The other genies keep all of that in
  ins.c's tables, and their description (`lampdesc.PRESENCE`: msel's name and icon) only says the lamp is in. Without the
  lamp they are not listed, a slot that holds one shows "?" and is sent as OFF, as RECT's.
- **Keys:** inserts `0x100 + type`, machines `0x200 + type`, filters `0x400 + type` (7..11), FILTER 2 `0x480` (the core
  agent's page-mask `x_key`).
- **Two lamps (the User, 2026-12-15):** `wish-ins` (WISHES INS: RECT FLNG FILT and the eight, `dn2lamps.py pack-wishes`)
  and `wish-fx` (WISHES FX: FDN8, XDLY, CHOR / WIDE / JUNO, the A2 models, FILTER 2, `pack-fx`). A lamp id has 8
  characters at most, hence `wish-ins` / `wish-fx`.
- **When merged into 2.0 (claude/v2):** this branch's `wish-ins` (all 11 small inserts) supersedes lamp-syn's
  `wish-ins` (RECT FLNG FILT only): keep this one (`pack_wishes` on `loader.VOICE_UNITS`). This branch's lamp ABI 0.12
  is private: the merged base appends the real version and key. The loader step's `REST_MAX`: keep the largest measured
  bound of the branches (this one: 800, TRX-SD's note rests ~400 blocks after the refused UNLOAD, 408 measured on
  134f7c40).

#### 10.4.2 Stage 2, family 2: CHOR, WIDE, JUNO (the post pass) as genies, in WISHES FX (2026-12-15)

- **DSP:** `design.POST_GENIE` (CHOR WIDE JUNO) joins `design.GENIE` (after the voice genies: `loader.VOICE_UNITS`, then
  `loader.POST_UNITS`). inspost.asm gets its own genie table (`wr_ip_gtab`, one entry a genie) and `wr_ip_gnone`, a bare
  `JUMP (M14, I12)`: the post pass calls a genie with its return address in I12 (as `juno_call` always did), the unit
  keeps it in `C["jret"]` while its leaf calls take I12, and returns through it. With no lamp the slot's block passes as it
  came (dry). WIDE and CHOR are emitted at their call (its I-register biases, as inline before), JUNO at the end (no bias,
  as its one copy was). JUNO's table entry is also `wr_ip_juno`, where the post pass and jsend enter.
- **Leaf calls:** the post units call the base's copies straight (`wr_ip_sub_span`, `exp2`, `recip`, `sine`), not through
  an ABI table: inspost.asm is in the base key (`loader.bound_spans`), so a base that moves them has another key and the
  lamp is refused.
- **The chorus send (jsend):** TYPE JUNO first compares JUNO's table entry's words with the built ones
  (`loader.entry_words`); all as built (no lamp made JUNO LIVE), it plays the stock chorus, exactly as TYPE STOCK (the
  User's default). The ColdFire asks for JUNO's unit while the send's TYPE is JUNO (`genies.c fxg_wants_global`,
  `INS_JUNO_KEY` 0x10D).
- **Loader:** each genie's table is its host object's (`loader.HOSTS`, `host_of`); `table_ranges` lists the post table
  before the insert one (the insert table stays last).
- **Checks:** `sharc:inspost` adds the no-lamp run (every slot dry, registers back), `sharc:jsend` the no-lamp TYPE JUNO
  run (as stock's, word for word); `test_insert_genie_table` holds both tables.

#### 10.4.3 Stage 2, family 3: block C (2026-12-16)

- **The repack:** the inserts' span 0x2E80 -> 0x1800 (5,668 B of code left), the post pass right after it at
  0x200AE480 (0x2000 -> 0x1000, 3,482 B), XDLY after that at 0x200AF480 (its span unchanged, 0x1A00, to 0x200B0E80;
  0x200B3E00 until then). FDN8, the side blocks (0x200B1B00) and A2F (0x200B2400) stay where they were.
- **Block C:** `dsp.POOL_C` = [0x200B3E00, 0x200B5800), 6,656 B: XDLY's old span. Its top is the P-I curve table's
  start (`PI_CURVE_L2`, opt-md's, copied at power-on), not smp.asm's 0x200B6000. When the A2 models are genies (family 4),
  A2F's span joins it from below (LO 0x200B2400, 13,312 B). FDN8 and XDLY (family 6) sit below the side blocks, so their
  room cannot join C unless the side blocks move: that decision belongs to family 6.
- **Checks:** XDLY's own parts (`sharc:xdly`, `sharc:insbus`) join the family's run; `test_dsp_claims` claims block C.

#### 10.4.4 Stage 2, family 4: the A2 filter models (2026-12-16)

- **The split:** a2f.asm keeps the pass, the slot's work (`wr_a2f_slot`) and the entry of the models' one copy
  (`wr_a2f_half`, with its return word `HALF_RET`). The entry now picks the slot's model (the word `model`) and JUMPs to its
  entry in a2f.asm's own genie table (`wr_a2f_gtab`, one 48-bit JUMP a model, to `wr_a2f_gnone` as built). Each model is
  a unit (`u_svf`, `u_ladr`, `u_ota`, `u_diod`, `u_ms20`: the model's arm of `models.half`, emitted from no bias as the
  copy was, its own copies of the leaf subroutines a2rc, a2th, a2lad), returning through `HALF_RET`. `wr_a2f_gnone`
  returns at once: a model with no lamp leaves the samples unfiltered (the User's default). FILTER 2's ANALOG types run
  the same copy (`wr_a2f_slot`), so the same units. Run mode (the model) is unchanged: the units LIVE are the copy.
- **Keys:** a model's genie word is `lou.FILT_KEY` + its ColdFire filter type (0x407..0x40B). `genies.c
  fxg_wants_track` wants one for a track whose filter 1 type is that type or whose FILTER 2 TYPE is (`f2_type`). The units
  carry no description (the filter list keeps its five types): LAMPS STATUS op 3 shows them with no kind or name.
- **Room:** a2f.asm 6,580 -> 3,022 B; it moves into the free 0x200B0E80..0x200B1B00 (between XDLY and the side
  blocks, span 0xC80), and block C grows down to the side blocks' end: `POOL_C_LO` 0x200B2400, 13,312 B. The units take
  4,788 B. The loader's link slot `SLOT` 0x10000 -> 0x8000: 20 units at 64 KB passed the pool's 1 MiB (lamps.c W_RECORD).
- **The DSP's in-use check** (`ldserve x_inuse`) knew no filter key until 2026-12-18: an UNLOAD of a model was never
  refused, the slot played unfiltered from the next block. Now a model sounds while a slot on its type (a2f's TAG) or with it
  as FILTER 2 TYPE has a sample at -96 dB or more in its last block (load-on-use.md 5, D).
- **Checks:** `sharc:a2f` adds the no-lamp run (every A2 slot unfiltered); the FILTER 2 runner steps (`f2dsp`, `f2env`,
  `f2stock`, `f2switch`) run on `loader.preloaded`; `a2fdef`, `f2page`, `f2seq` join the family's run.


#### 10.4.5 Stage 2, family 5: FILTER 2 (2026-12-16)

- **The split:** f2.asm (below the floor, at `F2_L2`) keeps FILTER 2's entry from ampsw's hook A (`I5 = BASE`, every
  register saved), its genie table's one entry (`wr_f2_gt_filter2_run`, reached by falling through, a 48-bit JUMP to
  `wr_f2_gnone` as built) and `wr_f2_gnone` (= `wr_f2_out`): the released voices' fade (`dnfw.perc.fresh`, a base pass that
  only shares the place), the registers put back, the two displaced instructions, back to the chain at sw 0x1c99b8. The
  pass (every slot's envelope and every ON slot's filter, `dnfw.filter2.program.body`) is the unit `u_filter2`
  (`loader.F2_UNITS`, genie word `lou.F2_KEY` 0x480, in `wish-fx`, no description), entered with I5 and the saves in place,
  JUMPing back to `wr_f2_gnone`. Its leaf calls (a2f.asm's `wr_a2f_slot`, stock's filter functions) are absolute: f2 joins
  `loader.bound_spans` (a2f was there already).
- **No lamp:** FILTER 2 does nothing (no envelope steps, no slot filtered): the chain is stock's, as before the ColdFire's
  MAGIC. Its state stays a base span in L1 (`design.STATE`); a slot's state is made afresh by its TYPE tag (TTAG) when it
  is next used.
- **In use (send core, genies.c `fxg_wants_track`):** `F2_GENIE_KEY` wanted by a track whose FILTER 2 TYPE is not OFF
  (`f2_type`). With every TYPE OFF none is wanted, so an unload is asked for only
  once FILTER 2 is off everywhere; since 2026-12-18 `ldserve x_inuse` also refuses it while a slot with a TYPE sounds.
- **Room [M]:** f2.asm 4,816 -> 500 B (the DSP boot stream ~4.3 KB smaller); the unit u_filter2 4,328 B of the pool. No pool room is freed (its code was below the floor).
- **Checks:** `sharc:f2dsp` runs on `loader.preloaded` and adds R7 (no lamp, FILTER 2 ON on slot 0: every slot as it came,
  the main mix as R0's); `f2env`, `f2stock`, `f2switch` find the pass's labels where the preloaded image runs them
  (`loader.preloaded_sw`); `test_insert_genie_table` holds f2.asm's table and the unit's way back.

#### 10.4.6 Stage 2, family 6: FDN8 and XDLY (2026-12-16)

- **The split:** fdn8.asm and xdly.asm keep the entry the send's call site and the bus inserts call: every register saved,
  a genie table of one entry (`wr_fdn_gt_fdn8_run`, `wr_xdl_gt_xdly_run`; reached by falling through, a JUMP to the host's
  `gnone` as built) and `absent`. The engine, with its own restore and exits, is the unit `u_fdn8` / `u_xdly`
  (`loader.BUS_UNITS`, keys 0x107 / 0x108, in `wish-fx`, presence only).
- **No lamp, the sends (the User's default):** stock's reverb / delay plays whatever TYPE asks. If the engine was the send's
  when its unit left, stock's buffers are cleared first (silent blocks, as a TYPE switch back to stock), so no old tail.
- **No lamp, the bus inserts:** `inserts.bus.live` compares the engine's table entry with the words as built; not LIVE,
  the slot runs nothing (dry) and its instance is made fresh when the unit is there.
- **In use (send core):** an INSERT slot wants its type as every insert; `fxg_wants_global` adds the sends' TYPE words
  (reverb TYPE FDN8 or LONG, delay TYPE XDLY), once a kit is there. `ldserve x_inuse` covers the inserts and, since
  2026-12-18, the sends (the reverb, delay and chorus engines' own "running" words: ldserve `send_words`).
- **Room [M]:** fdn8.asm 10,204 -> 788 B, xdly.asm 4,644 -> 652 B (the DSP boot stream smaller by as much); the base passes are packed down to 0x200AA000 (FDN8 0x400, XDLY 0x400, inserts, inspost, a2f, the side blocks), so
  block C is 0x200AE600..0x200B5800 (29,184 B) and the pool 46,592 B: every genie of stage 4 fits at once.
- **ldr2:** two more patch ranges left its 4 KB room 4 B short; `x_trel`'s two range tests share `x_tin` and `x_room`'s
  blocks chain without a NOP (dnfw.waverider.ldserve).

### 10.6 Stage 4: the `wishes` lamp, our seven synth engines (branch claude/lamp-syn, 2026-12-15)

The User's plan (2026-12-15): `wishes` = our synths; `wish-ins` ("WISHES INS", the small inserts; a lamp id is 8 bytes)
and the FX lamp are the effects agent's; `md` the MD agent's; MNM (SID/DPRO/VO-6) its own `mnm` lamp (not here); FM+ is `dn2mk2`
(10.7).

**Survey [M]** (`scripts/lamp_groups.py --engines`, on lamp-core 41751e5b): each engine's own step bodies and the helpers
only it reaches.

| Engine (type) | Code B | Relocations | Base names it calls |
|---|---:|---:|---:|
| PLAITS (55) | 29,310 | 520 | 70 |
| DRUM (56) | 16,526 (perc 14,734, perc2a 1,730, perc2b 62) | 451 | 61 |
| ANALOG2 (51) | 10,526 | 254 | 26 |
| TB303 (54) | 4,484 | 58 | 12 |
| SOPHIE (53) | 3,552 | 80 | 10 |
| DRONE (52) | 3,278 | 48 | 6 |
| JUNO (57) | 3,164 | 73 | 8 |

Every unit is under RELOC_MAX 1,024, so no lib units are needed. What stays in the base, because two or more owners use
it:
- every engine's host step, MNM's shared `wr_pk_md_host_34_388`;
- the helpers a2inc / a2lad / a2rc (ANALOG2 + JUNO, 922 B);
- pl_sinp / pldk_soft / pldk_svf / pldk_svfset (DRUM + PLAITS, 426 B);
- pldk_exp2 (ANALOG2 + DRONE + PLAITS);
- ol10, ol17, exp2 and recip.

**As built.** Each engine is one genie on TRX-SD's pattern (item 7): one unit `u_<name>`, genie word 0x200 + type.
- Its dispatch entries in the steps it owns (render, trig, init; `dnfw.md.voice.syn_owned`) jump to the step's end until
  its unit patches them.
- Its type's lookup16 word reads the MIDI machine's slot (4, silent) until the unit's last patch sets PERC's (5).
- Subroutines called from one unit only go into that unit (`emit_subs(own=)`, MD's change); outlined runs are never
  shared between units and the base.
- The description is presence-only, as the effects agent's: class 2, the engine's name, short name and icon. The base
  keeps its pages and names.
- No wishes lamp at power-on: mg_ready (`csrc/msel/mgenie.c` syn_ready) takes the seven out of MACHINE SEL, and a
  track already on one shows "?" in its box (its short name in the page tables).
- Lamp ABI 0.11, base key 0xb25e3734 (`lamp_abi.json`). MD's and FX's branches each append their own 0.11: the merge
  renumbers.
- A fix to carry to MD: on claude/lamp-md, `loader.base_word` read lookup16 one word low. It was right only because the
  type below had the same word. Here it reads `LOOKUP16_DM - 4 + 4 (t + 1)`.

**Measured on the build [M]** (gen_loader, eced88b4):

| Item | Before | After |
|---|---:|---:|
| PERC perc | 169,076 B | 100,718 B (−68,358) |
| PERC perc2a | 16,534 B | 14,804 B (−1,730) |
| PERC perc2b | 3,868 B | 3,132 B (−736) |

- Units (code B / relocations / patches): PLAITS 29,320 / 522 / 6; DRUM 16,536 / 453 / 6; ANALOG2 10,528 / 257 / 5;
  TB303 4,492 / 60 / 5; SOPHIE 3,560 / 82 / 5; DRONE 3,280 / 51 / 6; JUNO 3,164 / 76 / 5.
- The pool:
  - block A is 10,496 B;
  - block B grew to 74,752 B (PERC's tail .. LDR_DM);
  - 85,248 B in all.
- All seven engines and the three insert genies are LIVE together: 74,600 B, first-fit. That leaves 10.6 KB, so TRX-SD
  (2,036 B) loads on use beside them.
- The library is 81,864 B. `wishes.lamp` is 78,468 B (under FILE_MAX 128 KiB) and `wish-ins.lamp` 2,396 B.
- The SHARC steps that build their own image (ampdsp, ownfilter, f2dsp, f2env, mbxdsp, partstale, cost) run it as the
  loader leaves it (`loader.preloaded`), like the m5 steps.

### 10.7 Stage 4: the `dn2mk2` lamp, upstream's FM+ (branch claude/lamp-syn, the User 2026-12-15)

FM+ STAT, PAR and DYN (types 18, 19, 20; upstream De-Pattern's code, AGPL-3.0) leave the base on the same pattern as
the engines.
- **Three genies, one a type, in one lamp.** Section 11 proposed one genie. That needs two loader changes:
  - a type alias in lou.c's want_all and in ldserve's x_inuse (the core agent offered it);
  - more than MAX_PATCHES 16 patch words (three types' entries over three steps, plus three lookup words).

  Three genies need neither. The cost is that what the three share stays in the base. One genie later = the alias plus
  a MAX_PATCHES raise, together.
- Measured [M]: FM+PAR 1,616 B / 17 relocations / 6 patches; FM+STAT 912 / 12 / 5; FM+DYN 1,180 / 21 / 5. Each owns
  render, trig and init; the host stays the base's.
- PERC perc goes from 100,718 to 97,632 B, and perc2b from 3,132 to 3,012 B. Block B is now 77,824 B.
- All seven engines, FM+ and the three insert genies are LIVE together. The lamp ABI 0.11 base key is now 0x7d2039bb.
- Types 18..20 are below 32, so their presence descriptions go through MACH_GENIE_LO, as MACHINEDRUM's does.
- `dn2lamps pack-dn2mk2`: id "dn2mk2", shown "DN2MK2 FM+". The AGPL notice and the corresponding source
  (github.com/w0ts/dn2-wishes, THIRD-PARTY.md) go in `dn2mk2.lamp.info.json`, a repository index's `notes` (4.1): the
  lamp file has no info field. Nothing is published upstream.
- The core agent's dialog names a missing lamp (LOAD ANYWAY / CANCEL). Here, without the lamp, FM+ leaves MACHINE SEL,
  exactly as the engines do.

**The DN2 pass list (guest in a +Drive slot, with `wishes.lamp` and `dn2mk2.lamp`; never flashed).**
1. Install the guest, `wishes.lamp` and `dn2mk2.lamp`, then power on. LAMPS shows:
   - WISHES OK with 7 genies (PLAITS, DRUM, ANALOG2, TB303, SOPHIE, DRONE, JUNO);
   - DN2MK2 FM+ OK with 3 (FM+ PAR, FM+ STAT, FM+ DYN).
2. For each of the ten machines: MACHINE SEL lists it with its usual name and icon. Pick it on track 1. A note plays at
   once and sounds as on 1.1.0, to the ear and by an A/B recording over USB against the 1.1.0 build.
3. The seven engines on tracks 1-7, FM+ STAT / PAR / DYN on 8-10, and RECT / FLNG / FILT on three inserts, all at once:
   everything plays, with no POOL FULL notice.
4. A project saved on 1.1.0 with PLAITS, DRUM, JUNO and FM+ PAR tracks loads and plays the same.
5. Delete `wishes.lamp` and power on. The seven engines are gone from MACHINE SEL, and a track that was on one shows
   "?" in its box and plays nothing. FM+ and every other machine are unaffected. Put the lamp back and power on: all
   seven return.
6. The same with `dn2mk2.lamp`: the three FM+ machines leave and come back, and the engines are unaffected.
7. STOP held at power-on still boots stock 1.12 (the guest rule).

### 10.8 The `rift` lamp, stage 1: what RIFT is on each core, and what a port needs (2026-12-15)

(Numbered 10.8 so it does not clash with the `md` and effects branches' 10.4 / 10.5.) RIFT is the machine set of
De-Pattern's DN2-Rift firmware (AGPL-3.0; read from our fork w0ts/DN2-Rift, branch `multitone-112`, 2fd901ac: RIFT on
stock 1.12 as Multitone member 4, VERSION 0.56). Measured with `scripts/rift_inventory.py RIFT_TREE` (new; static, from
DN2-Rift's own generated objects, nothing of DN2-Rift imported or built). Tags as above.

**What RIFT is on the DSP [M unless tagged].** Not one machine and not PERC-dispatched units: ONE program, `wr_fsc`
(`fascia.asm`, 158,618 B of L2 code at 0x200BC000), chained after smp.asm. It walks the 16 voice slots (PERC's ORDER,
newest first), dispatches on the slot's machine type, runs each engine inside DN2-Rift's own frame guard
(`perc.guard.around`: expected cost, strikes, steal, stamps), then the sanitizer and a JUMP to the shared tail. Every
engine keeps its voice in the slot's ONE state record (DN2-Rift's `FSC_STATE`, 3,968 B a slot, 63,488 B for 16, in L2)
[D, DN2-Rift dsp.py / organ.program]. The 158,618 B split exactly:

| Engine | Type (registry line 4) | Listed in RIFT | Own code (walk block + routines + own leaves) | Relocations inside (as one unit) | Tables (DDR, sent by RIFT's link) [D] |
|---|---:|---|---:|---:|---:|
| FASCIA | 36 | yes | 35,006 | 1,088 | ~1.2 KB + the shared sine table |
| SILT | 38 | yes | 32,972 | 836 | 0.7 KB; a 768 KB delay area (16 x 48 KB) |
| LIGATURE | 39 | yes | 26,164 | 762 | 6.8 KB + its wirings (in the sample pool) |
| JUNCTION | 40 | yes | 21,592 | 496 | 14.5 KB; 1 KB of L1 (`JUNCTION_METAL_L1`) |
| ORGAN | 37 | yes | 13,942 | 398 | 15.5 KB |
| STRATA | 47 | yes | 8,168 | 170 | 1.7 KB |
| SPALL | 42 | yes | 5,288 | 179 | 0.3 KB |
| CONTOUR | 41 | yes | 4,226 | 154 | 0.3 KB |
| CHORUS (an FX machine) | 44 | yes | 4,130 | 78 | 0.8 KB; its DDR ring |
| CONTACT (an FX machine) | 43 | no (pulled 2026-12-04) | 2,536 | 56 | 0.3 KB; its DDR ring |
| **All ten** | | | **154,024** | **4,217** | **~41 KB** + the DDR work areas |

- The rest of `wr_fsc`: the walk's own code 1,950 B (dispatch, "not ready", the guard's shared "left out") and the leaves
  two or more engines reach, 2,644 B: DN2-Rift's guard halves `gbefore2` 712 + `gafters` 872 + `half` 48, and the maths
  `o_exp2` 156, `o_sinf` 200, `tanh` 178, `o_sint` 162, `exp2` 130, `rsqrt` 82, `recip` 60, `frac` 44 (1,012 B).
  154,024 + 1,950 + 2,644 = 158,618: nothing unattributed. No jump leaves `wr_fsc` except its tail (into DN2-Rift's
  ping.asm and a2f.asm).
- Outside `wr_fsc`, not machines of the walk: SMEAR (type 35, a sample machine inside DN2-Rift's smp.asm chain, smear.asm
  6,890 B), the master plate reverb (mverb 3,620), the routes (route 1,518, ColdFire route.c 23 KB), pvmix 2,486, MSTR DRIVE
  in smp.asm, PLATEAU (46, off the DSP since RIFT v0.21), GLASS (off since v0.28). A2 filters RIFT took from Wishes.
- **Every engine names data by DN2-Rift's layout, which is not ours:** the slot state at 0x20098400 / 0x200A9400 (ours:
  pool block A and MNM scratch's neighbour), the transient scratch 0x2E6400..0x2E7000 in L1 (ours: FDN8's state at
  0x2E6400), the guard's words from 0x2DE000 (ours has its own guard there), PERC's ORDER / RESTS / cost / strikes in the
  MNM scratch, its tables at DN2-Rift's link-table offsets. Stock's per-voice frame words (L1 0x254A60..0x25C5B4) are
  1.12's on both. So no byte of `fascia.asm` can be lifted: each engine has to be **generated again** from DN2-Rift's
  Python models onto our layout and our PERC voice dispatch (render step per slot), with our frame guard around it.
- DN2-Rift's SHARC DSL and guard have moved on from ours (`perc/dsl.py` differs in ~1,000 diff lines, `perc/guard.py`
  ~1,800 [M, diff]); the engines' generators (fascia 7,490 lines, silt 4,706, junction 4,582, ligature 3,069, organ 2,575,
  strata 1,400, contour 1,009, spall 985, chorus 787 [M, wc]) are written against DN2-Rift's. A port vendors them (AGPL,
  with RIFT's LICENSE, THIRD-PARTY.md and authorship) under a package of their own, beside our DSL, not into it.

**What RIFT is on the ColdFire [D].** Each engine's controls ride stock parameter records: FASCIA's 32 controls on
WaveTone's records and FM Tone's spares 227..237 and 208..211 (`fascia/machines.py` SLOTS), four pages of 8, a ColdFire hook
(`param_set_slot_to_id`) answering slots 50..64 of a RIFT sound with FM Tone's records, `fmt.c` formatters for its
choices, an LFO mask (ATK, FDBK, VARY have none), LIGATURE's own page (lig.c 10.6 KB), the routes page (route.c). Our
machine descriptions (kind 2, the mnm_* row format) put a machine's controls on PERC's 16 records, two pages. RIFT's
layout does not fit them: 32 controls on other records.

**Against our kit format (an old RIFT project).** Not checked on data: no RIFT project is at hand [open]. From the code:
a RIFT track stores its type (35..47) and its controls in the stock records above. In our build types 35..49 are
reserved (`dnfw.mnm.machines` FREE up to REGISTRY_TOP 62): such a track loads as itself, plays silent, shows "?", and its
records are kept as stock keeps them. Playing it as RIFT did needs the RIFT genies on the same types AND the same records;
a genie on PERC's records would open every old RIFT project with wrong values.

**Type ids: RIFT's own, 35..47** (the User's rule (A), 2026-12-12: every genie keeps its Multitone registry number;
registry line 4 gives RIFT 35..48; its 49 went to Overtone 2026-12-17): FASCIA 36, ORGAN 37, SILT 38, LIGATURE 39, JUNCTION 40, CONTOUR 41, SPALL 42,
CONTACT 43, CHORUS 44, STRATA 47 (SMEAR 35, PLATEAU 46 if ever). Genie words 0x200 + type. `engines.machines.GENIE_TYPES`
admits only 58..62 today; it would admit 35..47 (no clash: our engines are 51..57, FM+ 18..20, MD 5).

**Room.**
- Code, per engine as one unit (plus ~0.4-0.65 KB of maths leaves each copied in, 10.8's lib answer below): CONTACT,
  CHORUS, CONTOUR, SPALL and STRATA (2.7-8.7 KB) fit today's block A (10,496 B) [M against D: block sizes from 10.4 on
  claude/lamp-md]; ORGAN (~14.5 KB), JUNCTION (~22 KB), LIGATURE (~26.7 KB), SILT (~33.6 KB) and FASCIA (~35.5 KB) fit no
  block today. After the MD move (block B 61,696 B, block A ~30 KB) and the effects' block C (~30 KB) each fits one block
  alone, with MD's ~73 KB and the effects' ~37 KB competing for the same ~121 KB.
- FASCIA's 1,088 relocations exceed `reloc.RELOC_MAX` 1,024: FASCIA as two parts (multi-part genies exist, c06624b0), or
  RELOC_MAX 2,048 (the core agent's).
- **The voice state is the blocker:** 63,488 B of L2 (16 slots x 3,968 B) that the engines read and write every sample
  block, today in L2 in DN2-Rift. This base has no such L2 room beside the pool, and the pool's whole room after every
  planned move is ~121 KB for code. Options below (decision 2).
- L1: a 3 KB transient scratch (all engines) and JUNCTION's 1 KB. Our L1 is full (section 2.3); the reserved genie L1 pool
  (section 6) is not built.
- The lamp: ~154 KB of code + ~9 KB of copied leaves + ~4,200 relocations (~17 KB) + ~41 KB of tables = **~220 KB [E]**,
  over `LAMP_FILE_MAX` 128 KiB: two lamps (e.g. `rift` and `rift2`), or a larger file limit.
- The tables (~41 KB) and the DDR work areas (SILT's 768 KB, the rings) have no place in a lamp today: kind 1 is code only.
  A genie DDR data entry (placed by the ColdFire, handed to the unit by a relocation or a fixed DDR span) is new loader
  work (the core agent's files).

**The shared-lib question.** What RIFT's engines share is (1) DN2-Rift's walk and guard (1,950 + 1,632 B): replaced by our
PERC dispatch and our frame guard, not carried; (2) the maths leaves (1,012 B in all; 378-650 B per engine). Proposed: each
genie carries its own copy of the leaves it reaches (at most ~650 B a genie, ~4.5 KB over nine), no `rift` lib: lib units
(5.1 option a) are not built, and our base's `exp2` / `recip` services are not DN2-Rift's bit for bit.

**CPU [D, DN2-Rift docs/rift.md 2026-11-13, not measured here].** A FASCIA voice 69,867 cycles (memory clock) at the median
of its 30 patches: every RIFT engine is a star genie (7.1) at 16 voices.

**Bit for bit, what can be compared.** DN2-Rift's own tests hold each engine's SHARC code to its Python model's run mode
bit for bit (e.g. test_organ_program, the runner's `organ` part). The same holds after a port only for the engine's voice
code, fed the same frame words, state and tables: the walk, the guard and the slot order are ours. Proposed check: our
SHARC runner plays each RIFT genie's unit (loaded on use) on a voice with fixed controls and notes, and every output word
equals DN2-Rift's model run mode (`run_voice`) for the same inputs; plus a DN2-Rift runner render of the same scene as a
second reference where its bench is available (it is private: De-Pattern/DN2-Rift-bench; our fork has no access) [open].

**Estimate for a port [E, wall-clock, one agent; stage 3's 4-5 h items and the overruns of section 10]:** vendor and adapt
the generators (DSL / guard differences) 2-3 days; the genie adapter per engine (render step, state, scratch, tables) 2-3
days; ColdFire (the record map in the description or a kind 3 unit, four pages, formatters, LIGATURE's page) 2-4 days;
loader work by the core agent (DDR data entry, limits, the state room) 1-2 days; the runner's bit-exact checks 1-2 days;
the relevant gate steps 0.5-1 day. **About 9-15 agent days**, before the DN2 round.

**Decisions for the User (asked through the main session, 2026-12-15):**
1. **Which machines.** Proposed: the eight listed voice engines (FASCIA, ORGAN, SILT, LIGATURE, JUNCTION, CONTOUR, SPALL,
   STRATA) and CHORUS; not CONTACT (pulled in RIFT), PLATEAU, GLASS, SMEAR (inside RIFT's sampler), the plate reverb,
   routes or MSTR DRIVE (not machines). Or start with FASCIA alone as the pilot (it is RIFT's first and largest engine).
2. **The 63.5 KB voice state.** (a) in DDR (the engines' state reads through the D-cache: cost not measured; a runner
   measure first, cheap); (b) L2 for fewer RIFT voices (e.g. 8 slots, 31.7 KB, from the pool after the MD move); (c) a
   state part loaded on use like code, in the pool, only while a RIFT genie is LIVE (new loader work). Proposed: measure
   (a) on the runner first, then decide.
3. **Parameters.** Keep RIFT's own records (old RIFT projects open as they sounded; the base learns a record map per genie
   and RIFT's four pages) (proposed), or our PERC records (two pages of 8: RIFT's 32 controls do not fit).
4. **The lamp's size.** Two lamps (`rift`, `rift2`) under today's 128 KiB, or a larger LAMP_FILE_MAX (the core agent's).
5. **Go for the port** at 9-15 agent days (with 1-4), or wait until the MD and effects moves have freed the pool (blocks B
   and C): before them, only the five small engines fit, and none has room for its state.


### 10.9 Genie memory: the state pool, wider descriptions, longer relocation lists (design, 2026-12-15)

The User, 2026-12-15: "we should pool memory, just like we pool/reuse dsp memory. loading an engine requires resources
if they are not free, we cannot load it." Also decided the same day: a machine genie's description grows to 4 pages /
32 parameter records with a record map, so a ported machine keeps its own records and its old projects open as they
sounded. The first user is RIFT (10.8 on claude/lamp-rift): 3,968 B of state per voice (63,488 B for 16), ~41 KB of
tables, DDR work areas up to 768 KB (SILT), a 3-4 KB L1 scratch, and FASCIA's 1,088 relocations. Marks as above.

**1. Areas: what a unit declares besides its code.** A unit record's header word 7 (zero until now) is
`A | W << 8`: A the number of its areas (0..4), W the words after its relocations (so the DSP's index steps over them).
After its relocations come A pairs of words: `kind << 28 | flags << 20 | log2(align) << 16 | key`, `bytes` (a voice's
with PERVOICE); then each const area's bytes, padded to a word (as built, `reloc.Area`, `areas_words`, `word7`). Flags:
PERVOICE 1 (16 x the stride), NOZERO 2, FALLBACK 4 (an L1 area to L2's blocks, an L2 area to the DDR pool, when its own
pool has no room), SHARED 8 (below). Alignment 2^2..2^12. The kinds:

| Kind | Where lou places it | Lifetime | Filled with |
|---|---|---|---|
| 1 L2 state | the L2 pool's blocks (A, B, C), first fit beside the code, on 0x100 | from LOAD to UNLOAD | zeros (the DSP clears it before LIVE) |
| 2 DDR work | the DDR area pool (below), first fit on 0x1000 | from LOAD to UNLOAD | zeros, or (flag `NOZERO`) left as found: the genie clears what it reads (a delay line) |
| 3 L1 scratch | the L1 area pool (below) | from LOAD to UNLOAD | zeros |
| 4 const | none: the bytes are in the record, after the pairs; the area IS the record's copy in the store (DDR) | while the library is in (power-on to power-off) | the record's bytes, read only |

**SHARED (the main session, 2026-12-15, for RIFT's transient scratch: without it every RIFT genie after the first runs
its scratch from L2, FASCIA +9.6 % of the frame a voice, JUNCTION +6.4 % [M, the rift agent]).** A shared area carries
a 16-bit key (1..0xFFFF; a key only with SHARED) and NOZERO (its holders write it before they read it; it is never
cleared); never const; a unit names a key once. Every area of one key gets one grant: the first holder's place and
size. A later area takes the grant when its bytes fit the largest held room, its alignment and its pools allow the
place; a larger one is refused (POOL FULL). The grant is free once no slot holds the key. The DSP's LOAD check treats an
entry of another slot with the same key at the same place as the same grant, not an overlap.

Kind 4 is how ~41 KB of tables ride a lamp: they never move, cost no pool room and no copy; their place is the
record's address in the store, which the DSP knows when it loads the unit. A unit's areas count against LAMP_FILE_MAX
only for kind 4 (bytes in the file); the others are sizes.

**2. Relocation of data references.** A relocation word with bit 31 set is a data reference (bit 31 refuses a unit
today, so no old unit has one): bits 28-29 the area index j, bits 0-27 the byte offset of a 48-bit instruction in the
code. Its **32-bit** field (the instruction's low 32 bits: bytes X+4, X+5, X+2, X+3) holds, at link time, `AREA_LINK[j] +
offset in the area`, AREA_LINK = 0x90000000 + j << 24 (an address no unit names otherwise). The DSP checks the field is
inside `[AREA_LINK[j], AREA_LINK[j] + bytes)` and adds `place_j - AREA_LINK[j]`. The ColdFire checks the same at take
time (lamps.c, as it checks the code's), so a unit whose data references leave its areas is refused before it is
stored. The generator emits these relocations from the same label notes as the code's (`reloc.code_relocs` learns a
`// -> area j` note).

**3. Placing and refusing (lou.c, `lou.plan` the reference).** A LOAD needs the code's span AND each area's room. The
planner places the code first-fit as now, then each area in its pool, first-fit; if any does not fit, nothing of the
genie is placed and the load is refused as POOL FULL (the track silent, as for code). UNLOAD gives every area back.
Multi-part genies: a part's areas are its own; "all parts or none" covers them. A genie a slot plays is never evicted,
so its areas never move while it sounds. The request's LOAD op carries the areas' places: one `AREA` op (kind 3: slot,
area j, place) before the LOAD op for each area. As built, the DSP keeps them in an array of its own after the unit
index (`lou.APAIR_OFF`: 4 words an area, lo, hi, key, 0; 32 slots x 64 B), not in the slot's words (SLOT_WORDS stays 24;
`lou.AREA` 4 KB -> 8 KB). wr_ld (ldr2, `dnfw.waverider.ldareas`): a request taken zeroes every FREE slot's entries
(`x_azero`); AREA sets lo (`x_aop`, W_AREA past AREA_MAX, W_BUSY on a slot not FREE); LOAD checks the code clear of
every slot's areas (`x_croom`, W_OVER), then, once the slot is LOADING and before MDMA1 starts, each area of the record
(`x_areas`): its place set, on its alignment, inside its pools (`ldareas.pool_table`, data at ldr2's end), clear of its
own code, of every slot not FREE (code and areas, the shared exemption) and of its earlier areas; a const area's place
is its bytes in the record. Any refusal: W_AREA, the slot FREE again. GROW 0x800 -> 0x1000 (the main session,
2026-12-15): ldr2 3,934 of 4,096 B with the area code [M, gen_loader]; block A 10,496 -> 8,448 B.

**4. Where the pools come from (measured where marked).**
- *L2 state:* the code's own pool blocks: A 10,496 B, B 7,168 B, C 0 on this branch today [M, lou.blocks]; ~193 KB after
  stage 4's moves (10.2). The User's word is one pool for both, so state and code compete: RIFT's 63,488 B fits only
  after the MD move and the effects' block C (10.8's room), and only with little code beside it. A genie may declare a
  smaller state (fewer voices of it, the genie's own choice; decision 10.8 #2 (b)).
- *DDR work:* a new DDR area pool, **0x81600000..0x82000000 (10 MiB)**: after GRAN's buffers (0x81400000 + 16 x 0x20000
  ends 0x81600000) and before MD's tables (0x82000000). No DDR address constant of ours names that range and no loaded
  span is there [D: every DDR constant in src/dnfw, dsp.ddr_spans]. It goes into dsp.py's DDR claims as a reserved span,
  so `_check_ddr` fails any later claim that overlaps it. SILT's 768 KB fits thirteen times over.
- *L1 scratch:* the free run in L1 block 2, **0x31A940..0x31B000 (1,728 B)** [D] (`lou.L1_POOL`; dsp.py checks it lies
  after the inserts' XBUF and before FILTER 2's data), and since 2026-12-18 MACHINEDRUM's P-I lines, 0x302000..0x31A000
  (98,304 B), while its lamp is not in (dsp-room-2026-12-17.md 10). The main session, 2026-12-15: no fixed allotment; an L1 area is an
  area like any other, L1 preferred and, with FALLBACK, L2's blocks when L1 has no room; refused only if neither has
  room. RIFT's hot scratch (at most 1,728 B, 98.7-100 % of its scratch accesses [M, the rift agent]) is one SHARED key.

**5. Clearing.** As built, serving phase 6 after the relocations (`x_aclr`), before the patches make the unit LIVE:
each area not const and not NOZERO cleared, CHUNK words a block (512). RIFT's 63,488 B: 31 blocks [E]; 768 KB of DDR: 384 blocks, about 1 s at the
block rate [E], hence NOZERO for delay lines.

**6. Wider descriptions (class 3).** Kind 2 entry, class 3 "a machine genie with a record map", variable size
(version 2, 2026-12-15: the main session approved a top and a choice-name table per knob for DN2-Rift's ports; the
ColdFire agent owns the format, `lampdesc.py` is its reference):
`'WDSC'`, class 3, type, pages (1..4, = ceil(n / 8)), knobs n (1..32), the name (7), the short name (4), the icon (5),
then n knobs of 10 bytes: label (5), default (the knob value k, 0..127), record (u16: the stock parameter record the
knob's value is stored in and read from), top (0 = 127, else 1..127), choices c (0 = none, 2..32; one choice is a plain
knob). Then the name table: for each knob with c > 0, in knob order, c names of 8 bytes (7 characters at most, zeros
after); 64 names at most. Size 24 + 10 n + 8 x (the names): 856 bytes at most (936 from 2.0: 40 knobs on 5 pages,
`wide-40.md`). Two records may not repeat; a record must be one a machine track stores (the base's list; a wide machine's
own 40 from 2.0, `dnfw.engines.machines WIDE_RECORD_MAP`).
- *The knob and the record* (DN2-Rift's rule, `dnfw.rift.<engine>.machines`): v = clamp(word >> 8, 0, top); the knob
  shows k = v when top is 127, else k = (v x 254 + top) // (2 x top); a turn to k writes the nearest v.
- *A choice knob* shows `names[min((k x c) >> 7, c - 1)]`; a choice picked from the list writes the middle k of its span.
lamps.c takes up to 48 class-3 and class-4 descriptions (16 and 8,192 B until 2026-12-18) into one pool of 24,576 B of .data, one after another (`smp_lamps_d3(type)`;
DN2-Rift's ten engines take about 5 KB [E]); the RAM check `rammap` decides whether that fits. What the base does with
the map (drawing four pages, a knob turn writing record r, LFO destinations, old projects) is ColdFire page work outside
the loader: DN2-Rift's (main session, 2026-12-15), on top of the format and the accessor (`mg_desc3(type)`), with
class 2 unchanged; the GENIE_TYPES entries and the FM Tone slot shim are DN2-Rift's as well, reviewed by the ColdFire
agent.

**7. Relocation limit.** RELOC_MAX 1,024 -> 2,048 (FASCIA 1,088; the DSP applies them RCHUNK a block, so a longer list
costs blocks, not room); the 128 KiB file limit stays (a 2,048-relocation unit adds 8 KB). Per-part limits are not
needed while one part fits 2,048.

**Build order (each a small commit, its host tests; the loader and louisr / link16 steps on a test build):**
(a) RELOC_MAX 2,048; (b) the area format and checks (lamp.py, lamps.c, reloc.py), units without areas unchanged;
(c) lou's planner with the three pools and POOL FULL (lou.py, lou.c, the soak); (d) the DSP: AREA ops, the clear phase,
data relocations (ldserve), kind 4 from the record's address; (e) class 3 descriptions (lampdesc.py, lamps.c, accessor).
As split by the User (2026-12-15): (b) and (d) by the core agent (claude/lamp-core); (c), (e) and the missing-lamp
dialog by the ColdFire agent (claude/lamp-cf, from 2b71c66d).
Estimate [E, wall clock]: (a) 1 h; (b) half a day; (c) half a day; (d) 1 day with its emulator checks; (e) half a day.

**Built on claude/lamp-cf (2026-12-15), (c) and (e):**
- *The planner's random test* (`test/lou_host.c`, `test/test_lou_c.py`, as Optimist's arena test): lou.c on the host
  against a model of the DSP's checks; random libraries (genies of 1-4 parts, every area kind, per voice, fallbacks,
  F_SHARED keys), 300,000 track switches a run, UNLOADs and LOADs refused at random. Invariants: no room over another
  but its key's own at its place; areas in their pools, aligned; a genie whole or none; lou.c holds what the DSP holds;
  the pool empties (no leak); alone and fitting: placed; too large: refused and named. 30 runs x 300,000 switches on two
  pool geometries: 0 fails [M].
- *A shared area waits while its key's holder leaves* (found by the test): when a slot holding key K is unloaded in the
  same request (first try, or a retry whose room is kept), a new holder of K with no staying holder, or larger than what
  the staying holders hold, is not placed now but at the next plan, after the DSP's answer; it is not refused and
  nothing is said (lou.c `gone_key`, `WAIT`; lou.py `place_areas` `WAIT`). Placed at once, it could grow K's grant past
  its largest held room (the DSP still checks the room past the grant against every other room: memory stays safe).
- *POOL FULL names what did not fit*: "POOL FULL: NAME" (the genie's name from its description), " +M" for more genies
  refused in the same plan.
- *Class 3*: `lampdesc.MachineDesc3` (version 2: tops and choice names), lamps.c `desc3_bad` (16 at most, an 8 KB pool,
  `smp_lamps_d3`), `mg_desc3(type)`, LAMPS STATUS op 3 names it. `test/lamps3_host.c` builds lamps.c's intake on the host
  with the build's constants and checks it against `lamp._desc_why` (sizes, names, tops, the 16 and the pool limits). A knob's record is one of `lampdesc.MACHINE_RECORDS`: WaveTone's 238..262 and FM Tone's
  208..211, 227..237 (FM Tone's ride the base's slot shim, `coldfire.py slot_shim`, built for RIFT's types; a wide machine,
  class 4, names its own 40 records instead, one a frame slot 25..64, `wide-40.md`, 2026-12-20). Its type must be one the base
  keeps for machine genies (`GENIE_TYPES`, `LAMP_TYPES`), as for class 2; a type has one description, class 2 or 3. The
  class number 3 was lampgen.c's placeholder for FX descriptions, which no lamp had: an FX class takes 4.
- *The missing-lamp dialog* (`csrc/msel/lmiss.c`, the main session's rulings of 2026-12-15): after a project LOAD,
  once its tracks' records are read and no stock dialog is up, ONE box in our popup frame lists every genie the project
  uses whose lamp is not in, each once: a machine (`mg_dead`) named from the sound's WT_GENIE ("LAMP: NAME", else
  "MACHINE ?<type>"), an insert or FX 1/3 swap with no description named from the new record WT_INSG (0x001A: lamp +
  name per slot, written by `wish_save` beside WT_GENIE; else "INSERT ?<type>"). UP / DOWN scroll three lines.
  YES: LOAD ANYWAY. NO: the project before the LOAD loaded again as last saved, through stock's job queue as stock's
  PROJECT > LOAD posts it (the job "Project Load": the slot on the drive, the engine readied, `0x40042E6E`, the UI's
  refresh); the project before never saved: the box only closes ("NO: CLOSE (UNSAVED BEFORE)"). Keys and knobs are the
  box's while it is up. Gate step `lmiss` (`scripts/emu_lmiss.py`, 16 facts, a real reload included) [M].
  Not yet seen on the DN2: the box's last line names the previous project from its slot header (`0xBEEFBACE`, name at
  +8); in the emulator it read the number ("PROJECT 1"), the header read not verified.

### 10.10 The preset preview wants its genie (the User's 2.0 report, 2026-12-16)

On the DN2, browsing presets (PRESET > LOAD, the highlighted preset playing) gave no sound on 2.0; it played on 1.1.x.
Measured in the ColdFire emulator (the build 007a0b11 on its own snapshot, the ISR running, wr_ld played by Python):
- Stock's list loads the highlighted preset at each cursor move (`0x400f742c`: the library's load, then 1,163 bytes
  into one of two preview sounds, `0x400db5b0`'s double buffer at `0x42c64cd0`, the index at `0x42c64ccc` flipped)
  and plays that sound on the active track's voices (the frame's machine word took the preview's type at the trigger).
  The kit's sound is never written: its 16 types stayed as they were through every move, stock 1.12 the same [M].
- lou.c wanted only the kit's types, so a preview of a genie machine (MACHINEDRUM, a `wishes` engine, ...) never asked
  for its genie and played the silent stub. A preview of a stock machine reaches the frame with its type (stock
  machines are always resident) [M]; whether its audio was heard was not checked on the coupled emulator.

The fix (`csrc/sampler/lou.c`, "The preset preview"): while stock's preset list (its view class `0x401ee154`) is
one of the screen's views, `want_all` also wants the preview's machine type (the buffer written last: the one the
index no longer names) on the active track. The cursor moving to a stock preset, or the list closing, lets it go as
a track's machine would (the DSP keeps it while a voice still sounds it). No stock code is patched. Gate step
`pvlamp` (`scripts/emu_preset_preview.py`): a preset made a MACHINEDRUM one is LOADed (both parts, part order, LIVE),
UNLOADed on the next preset, LOADed again on the way back, UNLOADed when NO closes the list; a stock preset asks for
nothing; the kit unchanged. On 007a0b11 (`--expect-bug`) the same preview asks for nothing [M]. Not yet heard on
the DN2.

## 11. Study: the DT2 machines (upstream dn2mk2's) as a lamp (the User's request, 2026-12-15; a study, nothing moved)

**Correction (the User, 2026-12-15): "DT2 are the machines coming from dn2mk2".** The `dt2` lamp of section 7 and of
the table in 5 holds the sample machines that upstream (De-Pattern's dn2mk2-firmware, merged into our main) brought;
it is not about the Digitakt II's own firmware. An earlier text of this section studied the Digitakt II's engines; it
rested on that misreading and is withdrawn.

Marks: [M] measured in this repository, [D] read from code or a document, [E] an estimate.

**Which machines.** Upstream's types [D, `docs/design/machines/machine-types.md`, `src/dnfw/sampler/machines.py`]:
the sample machines ONESHOT, WERP, STRETCH, REPITCH, GRID, SLICE (8-13) and FLEX (17; BOUNCE opens as FLEX), FM+ STAT,
PAR and DYN (18-20), and MACHINEDRUM (5, already a lamp of its own: `md`). Types 21..49 are kept for upstream; ours
are 50-58. Section 7's decision stands: FM+ goes to the `dn2mk2` lamp, the sample machines (FLEX among them) to `dt2`.

**Their DSP code.**
- *Sample machines:* one program, `smp.asm`, generated by `scripts/gen_smp_asm.py` from `dnfw.sampler`
  (`program.py`), entry `wr_smp`, placed at SMP_L2_LOAD 0x200B6000 in a 0x6000 B span: 22,886 B, 570 relocations,
  0 references into the base [M, on 4f0737ab]. It holds the voices, the recorder and the machines together; no size
  per machine is recorded. It is not a unit today: cutting it out is new work.
- *Shared state:* the voice state at 0x2DEF00 and scratch at 0x2DF700 (L1), the recorder's stage, the link scratch
  (SMP_LINK_DM), the decimators (SMP_DEC_DM), and the pvmix inside smp's span [D]. smp is PERC's exit path and the
  frame guard's, so the base calls into it every frame.
- *FM+:* 4,934 B, 68 relocations, 18 references into the base; 312 B would stay in the base [M]. Its three machines
  share 1,510 B (section 5.1), so one genie (or a lib "fm") is the choice.
- *Tables:* the polyphase table, 6,144 B at 0x200A0000 (L2); DTAB 20 B (L1); the sample pool in DDR at 0x84000000,
  400 MB [D]. These stay in the base or the lamp gets a data section (the loader has none).
- *ColdFire side:* `smp_page.c`, `rec_dt2.c`, `rec.c`, `rectrig.c`, `slice.c`, `link.c`, `pools.c`; the parameter
  RECORDS in `sampler/machines.py` [D]. The recorder and the sample link stay in the base whatever moves: the pool and
  the link serve every sample track.

**Cost and room.** Per voice: sample machines 28,800-29,400 cycles (STRETCH 11,278); FM+ PAR 29,731, STAT 22,010, DYN
21,976 [D]. A lamp runs from the L2 pool like today, so no change in cost is expected [E]. The pool holds
about 17.6 KB today and ~193 KB once PERC's groups move out (section 10.2); FM+ (4.9 KB) fits today, the sampler's
22.9 KB only after the PERC move. With every other genie placed (~187 KB) they do not all fit at once: the pool-full
rule of 10.2 applies. Note: POOL_C_HI = 0x200B6000 is smp.asm's start, so once smp is a genie its 24 KB span can
become part of block C.

**Loader limits.** smp's 22,886 B / 570 relocations and FM+'s 4,934 B / 68 fit LAMP_FILE_MAX 128 KiB, RELOC_MAX 1,024
and MAX_UNITS 64 (2.0 stage 2). No new loader change is needed for the code. Open needs: the 18 base references of
FM+ (the ABI table of section 5), and the tables (kept in the base, the simplest).

**Old projects.** The types never change in a project. The MD rule would apply: with the lamp the machine plays;
without it the track is silent and its data is kept, behind the B2 guard [D]. Hidden types are kept as today. No plan
exists yet for sample types in LAMP_TYPES (only 5 MACHINEDRUM is there).

**License.** Upstream's code is AGPL-3.0 and is already in our tree (README, THIRD-PARTY.md, CHANGES-FROM-UPSTREAM.md)
[D]. The repository has no rule on what an AGPL lamp file carries. Proposed: the lamp's info names upstream and the
license and points to the corresponding source (this repository), as plugins.md asks of credits on the info page.
Nothing is ever published, committed or signed at De-Pattern.

**Estimate [E, wall clock].**
- `dn2mk2` (FM+ as one genie): a few hours to a day, once the base ABI table covers its 18 references.
- `dt2` (the sample machines): 1.5-3 days to cut smp.asm into the machines' genie(s) with the recorder, link and
  voice frame left in the base; after the PERC move for room.

**The User's decisions.**
1. Section 7 has FM+ in `dn2mk2` and the sample machines in `dt2`: keep two lamps (recommended), or one?
2. Old projects: a sample machine without its lamp is silent with its data kept (the MD rule)?
3. The recorder and the sample link stay in the base, only the machines move (recommended)?
4. What an AGPL lamp carries: a notice plus a source link in its info?
5. When: `dn2mk2` any time; `dt2` after stage 4's PERC move (room)?

### 10.4 The `md` lamp, stage 1: the unit measured, the pool, what changes (2026-12-15)

Measured on claude/lamp-md (= claude/lamp-base a3c3a191) with `scripts/md_unit.py` (new; it extends `lamp_groups.py`'s
`md` group) in the bench container on sandbox: static, from the build's own objects, nothing assembled. Tags as above.

**The unit [M].** 71,544 B: the 34 machines' step bodies and the 38 helpers only they reach.

| Object | Bytes | Of which |
|---|---:|---|
| perc (every block) | 55,288 | render 49,582, trig 2,250, helpers 3,456 |
| perc2a (events) | 14,322 | host 12,472, helpers 1,850 |
| perc2b (events) | 1,934 | init 1,858, helpers 76 |

- MACHINEDRUM's machines are `dnfw.md.voice.ALL` indices 0..33, contiguous: the unit's own dispatch is one 34-entry
  JUMP table a step, indexed as the base's is (`R0 = MIN(R0, ...)`, `JUMP (M14, I12)`).
- Left in the base: `ol17` (24 B, shared with 9 machines outside MD) and TRX-XT's init body `wr_pk_md_init_3`, which a
  machine outside MD shares; the unit's init table jumps to that body in the base.
- **Literals pointing into the moved code [M]:** 1,067 inside it (perc -> perc 669, perc2a -> perc2a 364, perc2a ->
  perc 20, perc2b -> perc2b 14); 132 in the base's four dispatch tables (they become JUMPs to the genie stubs); **0 in
  any other base code**. TRX-SD's genie unit (`u_trxsd`, type 58) has **none**: it reaches only the four step ends, so
  it is unchanged by the move.
- **Literals in the moved code pointing at the base [M]:** 125: the step ends (host 34, render 32, trig 30, init 27)
  and `ol17` (2). Absolute, bound by the base id (3.2).
- No render or trig code reaches the events objects. The only call from the events code into perc is `trx_coefs`
  (600 B, 20 calls from host bodies) [M].

**The pool: one 71.5 KB unit does not fit anywhere in L2 [M].** Today block A is 10,496 B (0x20098B00..0x2009B400) and
block B 6,400 B (0x200E7700..0x200E9000). After the move, PERC's code is 113,788 B and **block B becomes 61,696 B**
(0x200D9F00..0x200E9000). The unit's span is 71,552 B. Block A cannot grow past perc2a's span (0x2009B400..0x200A0000):
emptied of MD it keeps 2,212 B of other machines' host bodies. Block A over perc2a is 27,612 B with that code at the
span's top, or **29,952 B with it moved into perc2b's span** (perc2b keeps 1,934 B in 6,144). No block holds 71.5 KB.
The only contiguous L2 that would is below the gate's floor (0x20089A00..0x200A0000, 91,648 B, with ldr2 moved): the
User ruled it out on 2026-12-14.

**Proposed: one genie, two units (the split the layout already has).**

| Unit | Holds | Code [M + E] | Relocations [M + E] | Goes into |
|---|---|---:|---:|---|
| `md` render | perc's part (render, trig, their helpers), a dispatcher and table for render and trig | 55,288 + ~470 = ~55.8 KB | 669 + 68 table JUMPs + 4 = ~741 | block B (61,696 B): ~5.9 KB left |
| `md` events | perc2a's and perc2b's parts (host, init), its own copy of `trx_coefs`, a dispatcher and table for host and init | 16,256 + 600 + ~470 = ~17.3 KB | 364 + 20 + 14 + `trx_coefs`' own + 68 + 4 = ~480 | block A over perc2a (29,952 B): ~12.6 KB left for TRX-SD and the insert genies |

- Copying `trx_coefs` into the events unit (600 B) removes the only call between the two units: no relocation from
  one unit into another (a new format feature) is needed.
- Load order: events first, then render, whose patches end with type 5's lookup word (silent MIDI slot 4 -> PERC's 5).
  Unload: render first. A track on 5 plays only when both are LIVE. One refused (POOL FULL): the other is not loaded,
  or is unloaded.
- The four dispatch steps: the base's 34 MD entries in each table become JUMPs to four base stubs `md_genie_<step>`
  (each a JUMP to its step's end); the render unit patches two of them, the events unit the other two. Patches:
  render 2 JUMPs + the lookup word, events 2 JUMPs, inside `MAX_PATCHES` 16.
- **CPU [E, not measured]:** both units run from L2 through the I-cache, as MD does today. What the move adds is the
  hop a step: the stub's JUMP, the unit's dispatcher (~5 instructions), its table's JUMP: ~10-20 cycles a voice a step
  call, at most ~16 x 2 render + trig calls a block, ~0.05 % of the frame. Stage 2 measures it with the runner
  (`sharc_cost` on the moved build against the built-in) and the DN2 measures the I-cache's part (the code's
  addresses change, so its conflicts do). Probe 4's DDR cost (10.2: up to ~47k cycles a block for a 16-voice kit) does
  not apply: no genie runs from DDR (the User, 2026-12-14). The brief's "runs from DDR" is that older design.
- **Load time [E]:** render ~55 blocks (MDMA1 1-2, verify 28 at 512 words, relocations 24 at 32), events ~26: about
  81 blocks, ~54 ms of silence on the track that takes MACHINEDRUM. wr_ld's own cycles a block stay bounded (LMAX,
  14,096 measured for TRX-SD) because each phase is bounded.

**What changes in the loader files (the core agent's; separate, minimal commits):**
- `reloc.RELOC_MAX` 64 -> **1,024** (the largest unit ~741; 2,048 is not needed for MD). The DSP checks it in the index
  (ldserve), lamps.c in its record check.
- `LAMP_FILE_MAX` 64 KiB -> **128 KiB**: the `md` lamp is ~80 KB [E: 73.1 KB of code, 4 x ~1,221 relocations,
  TRX-SD's 2,220 B record, the descriptions, headers]. The library's room after the tables shrinks by 64 KiB (10.2:
  299,524 -> 233,988 B [M, plan]; 3,072 B less since lampgen), still above every machine group together.
- lamps.c's "no byte touched twice" check: `rel_spots[3 x RELOC_MAX]` (12 KiB of .data at 1,024, O(n^2)) replaced by the
  rule "relocations in rising order, each at least 6 bytes after the last" (reloc.py the same), as 10.2 proposed.
- lamps.c, lampgen.c: a genie of **several units** (a part number in the unit's genie word, e.g. bit 15): today a unit
  whose machine an earlier unit has is refused (why 4); parts of one genie are allowed; op 3 shows the genie once
  (or each part, marked). The class 2 description's type check (`mach_desc_bad`: 32..63, `MACH_GENIE_HI`) admits 5.
- lou.c (and `dnfw.waverider.lou`): the parts of a genie planned together: both placed or neither (POOL FULL for the
  genie), events before render, unloads render first. Today it plans unit by unit.
- ldserve (ldr2, 1,912 of 2,048 B): `x_key` maps MD's genie words to key 5 (+~40-70 B [E]: it fits); `x_inuse`
  already keys a machine genie by its type (TYPES_OFF holds 5 for MD's voices [D]), so both parts are held while a
  voice sounds MD. A DSP-side guard against loading render before events: proposed as a check in the lookup patch
  (the lookup word written only when the genie's other part is LIVE), ~30 B more [E].
- wr_ld (3,390 of 3,584 B): no change beyond RELOC_MAX.

**The emulator steps that need MACHINEDRUM's description put in (as `emu_fx1_swap.py` puts in the insert genies')
[D, from the scripts; the stage 2 run settles it]:** those that walk MACHINE SEL's list or read its rows: machines,
voices1, msel, msel_draw, colsw, lists, livesel, mgsel, genietype (which also gains type 5 with no lamp), keepsamp,
presettrack. Those that set type 5 directly (`set_machine(..., 5)`: knobnotch_func, drone_hold, slides, line_redraw,
modulation, amp_switch, flexcore, rectrig, destpop, cushion, coupled_*) are unaffected **if** md_page.c still draws a
track on 5 with no lamp, and change if the page shows "?". Proposed: the page draws as today; only MACHINE SEL, the
track box ("?") and the DSP side are behind the lamp. A shared emulib helper puts the `md` description in on every
snapshot, so no step is missed.

**The proof (unchanged from 10.1)** applies per unit: `reloc_proof` on each, `loader.preloaded` grows to the machine
units (both parts, at lou's places), m5's MD steps, stress, chords, garbage, pitrack, the ghost steps, clipinner,
dacover / levels, ampsw's drumamp and sharc_cost on the preloaded image, bit for bit; the loader step's new `md` case
(the A/B against 5d5e9b6c-style built-in MD, at the link place and moved); stockout unchanged; link16 `lamps` and
`lou` with the `md` lamp; genietype with type 5 and no lamp.

**Decisions for the User:**
1. MACHINEDRUM as **one genie of two units** (render ~55.8 KB in block B, events ~17.3 KB in block A over perc2a's
   emptied span, perc2a's other 2.2 KB moved into perc2b's span) (proposed). The alternative is one unit in the L2
   below the gate's floor (91.6 KB there with ldr2 moved), which reverses the 2026-12-14 ruling.
2. With no lamp, MD's page still draws on a track on type 5 (proposed: only MACHINE SEL, the track box and the DSP are
   behind the lamp), or the page shows "?" too.

**Stage 2 estimate [E], one agent, wall-clock** (stage 3's items 4-5 h each; the overruns of section 10 hold): the two
units and the stubs in the PERC generator, the perc2a code moved, `trx_coefs` copied 8-12 h; the format limits and
genie parts (reloc, lamps.c, lampgen, lou.c / lou.py, ldserve) 6-9 h; ColdFire type 5 behind the lamp, its
description, `pack-md`, the emulator steps 8-12 h; the runner's preload and A/B, reloc_proof 4-6 h; the relevant gate
steps on sandbox 3-5 h (the MD runner steps 20-45 min each, in parallel). **About 29-44 h, 3.5-5.5 agent days**, above
10.1's 2-3.5 (the split and the genie parts are new). The DN2 round on top.

**What a DN2 pass looks like (stage 2's round, the main session):** `tools/dn2lamps.py status`: the `md` lamp IN,
MACHINEDRUM (two parts) and TRX-SD listed with their names. With no lamp: MACHINEDRUM not in MACHINE SEL, an old
project's MD track silent and shown "?", saved back byte for byte. With the lamp: a track picked to MACHINEDRUM ->
`tools/dn2lou.py state` shows two slots LIVE (render in block B, events in block A), it plays all 34 TYPEs; an A/B
recording against 1.1.0's built-in MD on the same project equal to the noise floor; a 16-track MD kit: the frame
guard's SKIPS 0 and SP_IDLE within a few percent of 1.1.0's; LMAX near 14,096 while loading; the USB glitch takes
(load-on-use.md 6) 0 blocks hit.

### 10.5 The `md` lamp, stage 2: built (2026-12-15)

The User's picks (2026-12-15): one genie, two units; with no lamp a type-5 track shows MD's page, "?" in its track box.
Built on `claude/lamp-core` (genie parts, RELOC_MAX 1,024, 128 KiB lamp files, the table-driven patch ranges).

- **Generator** (`dnfw.waverider.mdgenie`, `dnfw.md.voice._md_genie`): each of the four dispatch tables keeps MD's 34
  entries as JUMPs to one stub a step (`md_genie_<step>`, a JUMP to the step's end). The four stubs sit together in PERC's
  main span, so the loader patches them as ONE range. Each unit has its own dispatcher and its own 34-entry table (spans
  `u_mde`: host and init; `u_mdr`: render and trig). A subroutine goes into a unit only when that unit alone calls it
  (`Prog.emit_subs(own=...)`, checked after emission). So `trx_coefs` (called by both) stays in the base, instead of
  stage 1's copy. Outlined runs are never shared between a unit and the base or between units (`outline._group`).
  perc2a's other code is in perc2b's span; perc2a's span is the end of block A.
- **Sizes [M]:**

  | Object | Bytes | Instructions |
  |---|---:|---:|
  | MD-E (`u_mde`) | 16,752 | 3,553 |
  | MD-R (`u_mdr`) | 55,168 | 12,844 |
  | perc | 114,400 | |
  | perc2b | 4,178 | of 6,144 |

  The library is 81,024 B. ldr2 fits after the core's table-driven ranges.
- **Loader:**
  - The units come after the insert genies.
  - Genie words: `0x205` (MD-E, part 0) and `0x1205` (MD-R, part 1).
  - MD-R's patches are its two stubs, then type 5's machine lookup word, last.
  - The base's lookup keeps type 5 on the MIDI machine's silent slot until MD-R is LIVE.
  - The runner's `preloaded()` puts both units LIVE in part order, and `unloaded()` puts back every patched word.
  - **For whoever merges the unit families (MD, syn, FX):** `loader.unit_steps(k)` returns the dispatch steps a unit
    enters: an insert genie's `ins_steps`, MACHINEDRUM's `mdgenie.STEPS`, else all four. `reloc_proof.prove`,
    `unit_entries`, `_sites` and `test_lamp` iterate it. Each family needs its own branch there, giving exactly the steps
    its `unit_entries(k)` has entries for. The lamp-syn branch hit the same error (KeyError 'host').
  - **Base-key ABI entries:** core's 0.11 is genie memory (10.9); this branch adds 0.12 (base key 0x0356ca77), provisional. FX
    and syn add their own entries too (syn will also want 0.12). The final numbers are given in merge order when 2.0
    lands on main.
- **ColdFire** (`csrc/msel/mgenie.c md_ready`): MACHINEDRUM's names, pages and MACHINE SEL row stay built in.
  - Without a class 2 description of type 5, at power-on, type 5 leaves `msel_list`. A track on it shows MACHINE SEL's
    "?" row, and its track box reads "?" (`md_page.c`). The page and the track's values are unchanged.
  - The md lamp (`tools/dn2lamps.py pack-md`) carries MD-E with MACHINEDRUM's description, MD-R, and TRX-SD with its own.
  - The emulator's `mgsel` step puts the md lamp's descriptions in (`lampdesc.md_lamp_machines`). It also checks the
    no-lamp case (MACHINEDRUM out of the list, `mg_md_missing`).
- **Load time [M]** (the loader step's `copy` case, wr_ld in the SHARC runner): a LOAD of an effect unit takes 8 blocks,
  MD-E 28 (4,188 words, 444 relocations), MD-R 55 (13,792 words, 732 relocations; verify 512 words a block, relocations
  32 a block). Picking MACHINEDRUM therefore loads both parts in about 83 blocks, during which the track is silent.
- **Checks on test build `DN2wishes_v1.1.0_12-15_md_3b5caa80_TEST.syx`** (sha256 223b6bcb…, base 3b5caa80 on lamp-core
  4eb6b03d) [M, sandbox, relevant steps only, no full gate]:
  - pass: the preflight set, abi (0.12, base key 0x0356ca77, provisional), rammap, boot, bootpoison, wsguard, machines,
    engine, dronehold, genietype, mgsel, msel, lists, fuzz (3/3), paravoice (30/30), link16 (16/16);
  - the SHARC runner: stock, stockout and pitrack PASS, "types 0-4 bit-identical to stock". The MD steps (mgsel,
    garbage, stress, chords, ghost-d/h/z, drum-kick/snare/hats, clipinner) passed on the preloaded image (MD-E and MD-R
    LIVE as the loader leaves them) in the stage-2 batch. The regeneration on 4eb6b03d left u_mde, u_mdr and perc2b
    byte for byte, so they were not rerun;
  - loader: every case passes after the harness follows the md build (`scripts/sharc_loader_step.py`):
    - a request's stuck bound and run length come from its LOADs (`stuck_blocks`);
    - `empty` and `copy` expect type 5 silent without the md lamp;
    - REST_MAX is 450, because the `rests` voice rested 404 blocks after its rest step.
    `empty` and `copy` passed in one run, `rests` in another, and the other cases in the batch run on the same build.

## 12. ABI 1.0 freeze: plan (stage 1, 2026-12-22; nothing in the firmware changed)

The User, 2026-12-22: "we will do it as we release 2.0. ABI version 1.0. we can prepare for it now." This replaces Q7's
"freeze at stage 5": the lamp ABI freezes at **1.0** with Wishes 2.0. From then on a lamp declares ABI major 1 and a lowest
minor. It loads on every build whose ABI is 1.m with m at or above that minor, whatever the exact build. Today a lamp
names the **base key**, the tables' checksum with `BSID`, the CRC of the spans a unit binds to (3.2). So any rebuild
refuses every lamp (`LS_BASE`). Marks: [M] measured this session, [D] read in the code, [E] an estimate.

### 12.1 What a lamp still binds to, per build

The counts come from a scan of the 45 unit assemblies in `csrc/waverider/sharc/u_*.asm` on claude/tabroom fc955e1f [M]. The
scan counted every literal address outside the unit's own span. It did not count addresses built in registers, so the
counts are lower bounds.

| # | What | Count [M] | Behind the ABI today? |
|---|---|---|---|
| 1 | **The unit's own addresses** (JUMPs to its labels, return addresses) | every unit | yes: relocated (3.1, `reloc.code_relocs`) |
| 2 | **Areas** (L2, DDR, L1, const; `AREA_LINK` data relocations) | RIFT, MD, lampise units | yes: relocated (10.9) |
| 3 | **Link place in the pool** (`POOL_DM`, `UNIT_ALIGN`) | every unit | yes: the ColdFire places the unit first-fit |
| 4 | **Calls into the DSP service table** `wr_in_abi_*` (8 services: exp2, recip, sine, fz_peak, tp_sat, ins_auto_pre/post, none) | 45 jumps, 11 insert units | half: the list is append-only (`lamp_abi.json` `dsp_services`), but the table's **address** lies inside inserts.asm and moves with it |
| 5 | **Jumps to PERC's step ends** `wr_pk_md_{render,trig,init,host}_end` | 157 jumps, 14 units (the wishes/dn2mk2 engines, MD, TRX-SD) | no: absolute |
| 6 | **PERC's shared helpers** `wr_pk_sub_*` (recip, exp2, pldk_exp2/soft/svf/svfset, pl_sinp, a2rc, a2inc, fm_level/ramped/decimate/feedback/carrier2, trx_coefs, md_init_3) | 17 targets, ~250 jumps | no: absolute (5.1 sends them to libs, which are not built yet) |
| 7 | **Other hosts' helpers and returns**: `wr_ip_sub_*` (exp2, sine, span, recip), a2f's and f2's return words, FDN8/XDLY host returns | 8 targets | no: absolute |
| 8 | **The base's data words, absolute DM**: PERC's scratch 0x2DDE80.. (74 addresses, 19 units); the insert pass's C words 0x2E3000.. (81, 14); the Monomachine render scratch 0x2E5400.. (44, 11); the guard, block counter, MARK0 0x2DE000.. (11, 23); the RIFT walk's words and the loader's counts 0x26FC00..0x26FFxx (15, 20); PARA 0x2E0E44 and the cue output words (2); post aux L2 0x200A7440.. (1); FDN8/XDLY state 0x2E6400.. (190, 2) | ~420 addresses, 2,928 accesses | no: absolute. BSID only notices that they moved |
| 9 | **Stock 1.12's words**: the frame copy and trigger and note-off words 0x25C4xx (6), ENGINE 0x241298 (1) | 7 | stable while the base is stock 1.12; not ours to move |
| 10 | **Patches**: absolute DM words in the dispatch tables (PERC's 4 step tables, the machine lookup words, MD's stubs, the genie tables of inserts/inspost/a2f/f2/fdn8/xdly, the RIFT walk table) | ≤16 a unit, every unit | no, apart from the **wide machines**: lamps.c writes their patch from `LD_WIDE_GTAB` + slot (3.5). That is already "the base computes the site" |
| 11 | **Genie numbers**: machine types (`SG.TYPES`, `MACHINE_GENIES`, `RIFT_TYPE`, MD 5), insert types (`INS_GENIE_MASK`), filter and F2 keys (`lou.FILT_KEY`, `F2_KEY`), wide owner:machine | every genie | numbers, stable unless renumbered; the base's lists (`GENIE_TYPES`, `MACH_GENIE_HI/LO`) must keep them |
| 12 | **ColdFire descriptions** (kinds 2, 3, 4): stock record numbers (`MACHINE_RECORDS`, `WIDE_RECORD_MAP`), class formats, the size limits (`DESC_MAX`, 936 B) | every genie | data only, no addresses. Stable once listed |
| 13 | **Formats**: lamp header format 1, unit entry version 2, library format 3, header word 7 (areas), `RELOC_MAX` 1,024 (2,048 planned), `MAX_PATCHES` 16, `MAX_UNITS` 192, `LAMP_FILE_MAX` | n/a | versioned, but not yet in `lamp_abi.json` |
| 14 | **The register and entry contract**: PERC's entry saves R0-R15, I0-I5, I12, M0-M4, I6; return via `I12`/`M14` or `RET_WORD`; the M5-M7 and M13-M15 constants; the L registers | every unit | written down only in docs (lampise.md 4, rift walk) |
| 15 | **The base key itself** (header +36, exact match, `lamps.c` `LS_BASE`) | every lamp | this is the check to replace |

CF code (kind 3) does not exist yet (`CF ABI` header word = 0), so the ColdFire has no address bindings. Lampised units
(digikit, TERRAIN) bind to rows 1-3, 8 (walk words, `BUFFERS`), 9, 10 (wide, already computed) and 14 only. They are
the closest to free already.

Totals by kind: relocated already, 3 kinds; half behind the ABI, 1 kind (the service list); build-specific, 5 kinds of
address binding (rows 5-8 and 10: ~45 code targets, ~420 data addresses, the patch sites); stable numbers or data, 4
kinds (9, 11, 12, 14); formats, 1; the check, 1.

### 12.2 The design: imports, not fixed addresses

Freezing rows 5-8 at fixed places would freeze most of the DSP memory map, and the 2.0 room work moved it often (0.15-0.23).
So the plan takes the import idea of Multitone's `docs/lamp-abi.md` ("can the freeze take the ABI as an import list?":
yes):

- **An import list, `ABI_IMPORTS`**, append-only and numbered, replaces the table at a fixed address. Each entry has a
  name, a kind and a meaning:
  - *code*: a 24-bit JUMP or CALL target (the 8 services, the 4 step ends, the 17 PERC helpers, the 8 host helpers and
    returns);
  - *block*: a 32-bit data base with a frozen field list (PERC scratch, the C words, the render scratch, guard/clock,
    walk words, PARA, post aux, stock's frame words).

  A unit's reference becomes an **import relocation**: a relocation word with bit 30 set, the import index and the
  instruction's byte offset. It uses the same field rules as rows 1 and 2. At link time the field holds
  `IMPORT_LINK[i] + offset`, a window no unit names otherwise (like `AREA_LINK`). The ColdFire adds
  `base_address[i] - IMPORT_LINK[i]`.
- **The base ships its resolution table**: a generated header (`LD_IMPORTS[]`, as `LD_WIDE_GTAB` is today), the base's
  address of each import. lamps.c resolves the imports at take time. An index past the base's list refuses that unit
  (`why` 3). The DSP's loader does not change: it still receives a resolved unit, as with placement (3.1).
- **Patches named, not addressed**: generalise the wide path (row 10). A lamp names its sites by its genie word and
  step. lamps.c computes each JUMP's DM address from a base-generated site table (machine step tables by type, lookup
  word, MD stubs, each host's genie table, RIFT walk, wide slots). ldr2's range check stays as the DSP's own guard. Lamps
  then carry no base address at all.
- **Frozen blocks (the "fixed spans")**: a block's address is free (imported). Its **field layout** is frozen: name ->
  offset, append-only, recorded in `lamp_abi.json`. Moving a field inside a block is a major. Before the freeze, two
  blocks should become areas: they are a genie's own state, not base state. These are FDN8/XDLY's 190 words (an L1
  area of each bus genie) and the 1-word post aux of DRUM. That leaves ~10 blocks to freeze.
- **The header (format 2)**: +36 the base key, **0 = an ABI lamp**; +40 lamp ABI `major << 16 | min minor`; the CF ABI
  moves to +56 (0 until kind 3). lamps.c accepts:
  - format 2 with key 0 when major == `LD_ABI` major and min minor ≤ the base's minor;
  - format 2 with a key, or format 1, by exact key only, as now. Test lamps and lamps from before the freeze keep working
    on their own build.

  A new state, **10 "needs ABI x.y"**, replaces `LS_BASE` for ABI lamps. The power-on notice reads
  `LAMP rift: NEEDS ABI 1.3` [E: wording to try].
  **2.1 (the User, 2026-12-25) replaces this rule:** "refuse. wrong abi. why make it more complexe that it needs to be",
  and "at power we load the lamps we can. we should not display an error if we have lamps for an old version of wishes".
  An ABI lamp loads only on a base of exactly its lamp ABI (major and minor). Different Multitone slots run different
  Wishes, so 2.0.0's 1.0 lamps and 2.1's 1.1 lamps share the +Drive: a lamp of another ABI is skipped quietly, state
  **11 "for another Wishes version"** (`LS_OTHER`), no error, no notice, nothing of it in; it is never in, so the one id,
  one lamp rule (`LS_DUP`) never counts it. State 10 is 2.0.0's only. Installing a lamp (lib.c's END,
  `smp_lamp_replace`) deletes the older lamps of its id **and its lamp ABI word** (+40) only: the 1.0 lamp of the id
  stays. A lamp's version (+16) is its lamp ABI and a build: major u16, minor u8, build u8 ("1.1.0"; the build goes up
  when the lamp changes at the same ABI: `abipack.BUILDS`, held by `wishes_lamps.check_builds`); a lamp before 2.1 says
  0.1, the same bytes as u16, u16. The gate's `abi-old` step holds it: the published 1.0 lamps skipped, this build's
  lamps all in beside them.
- **Versioning (`lamp_abi.json`)**: the 0.x entries stay as history. Entry "1.0" holds `imports` (name, kind, meaning), `blocks` (field lists), `sites` (the
  site kinds), `formats` (row 13's limits), `contract` (row 14, as text with a hash), `dsp_services`. It holds **no
  base key**: the key goes to each build's gate record. Rules: append an import, a block field or a site kind = minor + 1;
  change or remove one = major + 1 (a 2.0 ABI; 1.x lamps then refused with "needs ABI 1.x"). A build that changes
  nothing in the list keeps its minor. Wishes X.Y.Z → lamp X.Y in Q7's installer rule becomes "lamps of ABI 1.x on every
  Wishes 2.*".
- **1.1 (2026-12-25, for Wishes 2.1)** adds three imports, all FILTER 2's: `wr_a2f_half` (code), `vcright` and `f2right` (blocks): voice-chain.md
  section 24 and "FILTER 2 in stereo". A lamp holds imports by number, so they come after 1.0's 59 (36 code, then 23 blocks): numbers 59, 60, 61. A code
  import can now follow a block, so `lamps.c` tells the kinds apart by the extent (0: code), not by where the blocks begin. (Until then
  the tree put the new code import before the blocks, only with the switch on, in no release: every block of a 1.0 lamp would have been one number off.) A base made with
  `DN2_CHAIN=0` or `DN2_STEREO=0` lacks them and says 1.0 (`lamp.abi`).
  A fourth, the block `percexp2` (number 62, PERC's exp2 table, its L1 copy at `dsp.PERC_EXP2_DM`, 513 words), came the same day,
  1.1 being in no release yet (the User): SOPHIE's exp2 written out in its sample loop (`sophie.INLINE_EXP2`) reads the table by
  address. A base without the switches lacks it too, and SOPHIE's exp2 there stays PERC's call (`sophie.exp2_inline`).
  The last, the block `inslbuf` (number 74, the inserts' L1 scratch `inserts.program.LBUF`, 32 floats), came on 2026-12-26, 1.1
  still in no release (main's go): TAPE's saturation two samples at a time (`program.TAPE_SIMD`) keeps its y there between its
  SIMD pass and the ring's copy, since a SIMD store cannot reach the DDR ring. No other code uses those words (the DSP claims'
  inserts area; the lamps' L1 pool starts after XBUF). A 1.1 lamp packed before it keeps every number and loads; a TAPE unit
  packed after it needs 75 imports, so an older 2.1 base refuses that unit.
- **1.2 (2026-12-27, for Wishes 2.1.x; the User)** raises one format limit and nothing else: `reloc_max` 1,024 -> 4,096 relocations a
  unit (`reloc.RELOC_MAX`: lamps.c's `LD_RELOC_MAX`, wr_ld's index check in ldr, the lamp builders). It is a check, not a table: wr_ld
  relocates from the record in DDR, `lou.RCHUNK` (32) a block, so a 4,096 LOAD spends 128 blocks relocating, each block's work as
  before (the runner's `loader-reloc4k`). A limit that only rises is a minor (`abi1.GROW_FORMATS`); lowering it, or any other format
  changed, stays a major. The two lines never meet: 2.1's base (1.1) skips every 1.2 lamp and this base every 1.1 lamp (LS_OTHER,
  the exact-ABI rule above), so a 1.1 lamp next to its 1.2 copy on one +Drive loads on its own Wishes only. STRETCH's merged DT2
  (1,019) and Voyce (1,017) had reached the old wall.
- **1.2's ColdFire parts (2026-12-27, layer B; the User: "all our lamps must be using this pool")**: a lamp may also
  carry one entry of kind 3, a WCFM module (`cflamp.py`, `csrc/sampler/cfmods.c`): code, constants, data, bss, its
  relocations and its hooks, keyed to one build (the C chunk's CRC-32). It is checked before the lamp's units and a
  refused part refuses the whole lamp (LS_CF, why W_CF / W_CF_KEY / W_CF_ROOM / W_CF_DUP); it is placed first fit in
  the 512 KB pool at power-on, its hooks written last, and a hook no module took stays the stub. The order the lamps move
  in: `docs/design/system/cf-lamps-migration.md`.

### 12.3 Steps, each with its check (one agent, wall clock [E])

| Step | Work | Check | [E] |
|---|---|---|---|
| A | Decide the frozen set: which imports (rows 4-7) and which blocks (row 8). Move FDN8/XDLY state and DRUM's aux word into areas | host tests of the generators; `loader` and `stockout` steps on a sandbox build | 1.5 d |
| B | `lamp_abi.json` 1.0 schema; `lamp.abi_problems` checks imports, blocks, sites, formats, append-only | `test_lamp.py` (host) | 0.5 d |
| C | The generators write `// import NAME+off` notes; `reloc.code_relocs` emits import relocations; `IMPORT_LINK` windows | a new proof in `scripts/reloc_proof.py`: the unit assembled again with every import moved = the ColdFire's resolved code, byte for byte | 1.5 d |
| D | lamps.c and `lamp.py`: import relocations, `LD_IMPORTS` header, named sites, header format 2, state 10, LAMPS STATUS op 1 (the lamp's ABI) | `test_lamp*.py`, a lamps3_host-style C-against-Python test, link16 `lamps` (new cases: older minor in, newer minor refused, other major refused, unknown import refused, format 1 by key still in) | 2 d |
| E | Pack every lamp as format 2 (dn2lamps.py, lampise pack, the wide record) | the SHARC runner: each unit on a base with every import and site moved (a `moved` case, as TRX-SD's) bit-identical to the built-in reference | 1 d + sandbox runs |
| F | Gate: the `abi` step holds the tree's lists to the last *release* entry (append-only, field by field). New step `abi-old`: the previous release's lamp files (from the `builds` branch) load on this build (link16) and render bit-identical (runner) | the steps themselves on the 2.0 batch | 1 d |
| G | Tools and pages: `wishes_lamps.py` (three keys → one ABI), `wishes.json` `lamp_abi`, `site/wishes-lamps.js` (line 30 compares keys), Multitone's `lamps.html` and DN2Lamps parser (states, header +40), `dn2lamps.py` docs, `lamps.json` `base_abi` → `abi` | `web_bundle.py --check-site wishes`, `web_lamps_check.mjs` | 1 d (+ Multitone session) |

Total ≈ 9-10 working days [E] before the 2.0 batch's one full gate. Steps C-E are the most work. A and F need the User's
OK on what freezes. Per the batch rule, everything merges first, then ONE full gate runs.

### 12.3a The left-out import word: completeness (2026-12-22, step E)

An ABI unit carries its references to the base as import words; lamps.c rewrites only the fields those words name. A
reference **left out** of the words keeps its link value in the code (0xE00000 + i for a code import, 0xA0000000 + ..
for a block field), so the DSP would JUMP to, or write to, an address no base has. Neither lamps.c nor the DSP's loader
can see it: a 32-bit field that looks like a link is often a constant (measured: 106 such fields in our 45 units, and
FDN8's 0x40E00000 is the float 7.0), so a check from the lamp alone cannot tell. Completeness needs the unit's source.

- **Our tools refuse it.** `lamp.abi_unit_entry(record, words, genie, refs)` takes REFS, every reference the unit's
  assembly makes to the base (`imports.unit_refs` / `imports.refs_of`: the object and its `.asm`), and refuses
  (`lamp.IncompleteImports`) when a reference has no word, a word names no reference, a word is given twice, or a field
  does not hold its link value (`abirec.incomplete`). `dnfw.waverider.abipack` packs every lamp through it: this build's
  units are found by their code (each lamp record and RIFT wide record the build links -> its `u_*.json` and `.asm`), a
  lampised unit gives its own assembly (`dnfw.lampise.pack.unit_refs`); a unit of no known code is not packed. Only the
  hostile test lamps build entries by hand (`lamp.raw_abi_entry`). Tests: `test/test_abipack.py`.
- **The gate holds every lamp we ship to it.** The `abi` step runs `scripts/abi_entry.py --check-release`: every lamp of
  `scripts/wishes_lamps.py`'s release, packed in that process, must load on the build and be complete.
- **A lamp built by other tools must pass the same check** before it is offered anywhere (the `lamps` repository's
  index, a gate record):

      python3 scripts/abi_entry.py --check-lamp FILE.lamp --source UNIT.json [--source UNIT2.json ...]

  Each `--source` is one unit's object as JSON (`object_parcels_be`, `instruction_offsets`, `load_sw`, the shape of
  `csrc/waverider/sharc/u_*.json`) with its assembly beside it (`UNIT.asm`); the references come from the
  assembly's operands, as for our units. It checks: the header (format 2, key 0, the lamp ABI it needs fits this build);
  every unit resolves here (`lamp.py`'s intake, which `test/test_lamps_abi.py` holds to lamps.c); and every unit's import
  words cover its source's references exactly. A unit whose code matches no source fails ("no source for its code").
  A unit's code is matched with its fields' link values allowed to differ, so a left-out word is named, not hidden.
- **The shrink pass (2026-12-22, the coordinator's addition):** the frozen list was measured against the 9 shipped
  lamps' import links (all 45 units ship, digikit and terrain lampised beside them): every block field listed is read or
  written by a shipped unit (627 of 627, the 564 of our blocks plus stock112's 56 and stockddr's 7), and 35 of the 36
  code imports are called. The 36th, `wr_in_abi_none` (DSP service 0), stays: the services are the first 8 code imports
  in `dsp_services`' order. Nothing was dropped. FDN8's 153 fields and XDLY's 64 are read by FDN8 and XDLY themselves,
  and by their hosts in the base: those blocks are shared state, so their layout is a contract either way.

### 12.4 Brick and DN2 risks

- **Power-on code (lamps.c), in the ColdFire before READY.** A resolver bug, such as an index past the table or a bad
  site computation, runs at every boot while the lamp is on the +Drive. Mitigations:
  - every index and site is bounds-checked before any write;
  - link16 `lamps` runs the hostile cases under the RAM guard;
  - a boot that crashes there leaves STOP-at-power-on (stock 1.12, Multitone) as the way out, and the lamp is deleted
    from there.

  No flash layout changes. Stage 1 is untouched.
- **A wrongly resolved import on the DSP**: a JUMP to the wrong code, or a write to the wrong words, happens again at
  every power-on with that lamp. The DSP's patch-range check still guards the patches, but not imports. The step C
  proof and the step E `moved` case are the guard. Add a DSP-side check that every resolved code import lands on an
  entry the base lists (ldr2 was at 3,934 of 4,096 B in 10.9; its room today is not measured here; a ColdFire-only check is the fallback).
- **The silent break**: a frozen block whose meaning changes while its layout stays. An old lamp then writes words that
  now mean something else. No check can see a meaning. `abi-old` (old lamps, bit-identical output) catches what
  changes the sound. The rule "meaning changes = new field" must be in the generators' notes.
- **The frame guard**: an old lamp's declared cost was measured on an older base. The cold measure stays the lamp's.
  `abi-old` re-measures it on the new base.

### 12.5 The release pipeline for 2.0 (lamps on GitHub, installed with Wishes)

Today [M, 2026-12-22]:
- The packers are in dn2-wishes (`tools/dn2lamps.py pack-*`, `src/dnfw/lampise`, `lamp.py`, lamps.c). The units come
  out of the base's own generators.
- `scripts/wishes_lamps.py` packs every lamp in the same sandbox process as the cleared build, into the release's bundle
  (`wishes.json` row: `lamp_abi`, `lamps`; `lamp_key` until ABI 1.0). `site/wishes-lamps.js` offers them after Wishes
  as a checklist (every lamp ticked; the user can untick some or decline: Q7) and installs the ones ticked.
- `~/GitHub/lamps` holds the standard and manifests only (no file, sha or ABI filled in). It was never pushed:
  w0ts/lamps does not exist (the coordinator's check).
- Multitone's Lamps tab (`site/parts/lamps.html`) installs local `.lamp` files only. It has no repository list and no
  index fetch.

Plan:

| Part | What | [E] |
|---|---|---|
| Sources | Stay in dn2-wishes: units are emitted by the base's generators (PERC program, inserts, rift, lampise), so splitting them out splits the generator. w0ts/lamps is the **published repository** only (standard, `lamps.json`, files, gate records), as 4.1 says | 0 |
| Build | `scripts/lamps_release.py` on sandbox (selas runs on Linux; no GitHub runner has it, and WOTS's WSL selas is unverified). It packs one lamp version once for ABI 1.m, not once per build, and runs its own checks (row E's runner case, cold cost, link16 `lamps`, the description fuzz) | 1 d |
| Gate record per lamp | `<file>.gate.json`: sha256, ABI min, the steps and their verdicts, the build they ran on. Each later Wishes release's `abi-old` appends "loads on vX.Y.Z" | 0.5 d |
| Publish | The script writes the w0ts/lamps tree: `lamps.json` built from the headers (the lamps repository's own tool), files, records. GitHub Pages serves it with CORS (4.1, measured). **Creating w0ts/lamps and its first push wait for the User's yes** | 0.5 d |
| Lamps tab | Add 4.1's repository list (localStorage, ours first), fetch the index, offer files whose ABI fits LAMPS STATUS, check size/sha256/CRC, then install as now (BEGIN/WRITE/END). Multitone's code: coordinate with its session | 1.5 d |
| Installer | The builder page (and the Wishes app) *offers* the lamps after Wishes (Q7: the user can decline): a checklist from w0ts/lamps filtered by the build's ABI, not a per-release bundle | 1 d |

The pipeline adds about 4.5 days [E]. Lamp installs stay CRC-checked on the DN2 and take effect at the next power-on, as now.

**Decided (the User, 2026-12-22):**
0. **ABI 1.0 comes before the 2.0 gate:** the 2.0 batch and upstream v1.15 merge first, then ABI 1.0 is built on that line, and ONE full gate clears everything before the 2.0 release.
1. **The PERC-engine lamps (wishes, dn2mk2, md) are ABI 1.0 too, through imports** (the User, 2026-12-22, replacing
   "tied to each release" of the same day: "we could expose the address of the functions the lamp need/uses in wishes, and
   the lamp would just update its addresses"). The core's routines they call (PERC's step ends, `wr_pk_sub_*`, the other
   hosts' helpers) and the data they use (PERC scratch, the walk's words) go into `ABI_IMPORTS` (12.2); lamps.c writes their
   addresses into the lamp at power-on. The core itself keeps changing in 2.x (faster code, moved code, new routines); it only
   stays compatible: every listed routine keeps its contract (registers in and out, what it touches) and every listed data
   block its field layout. A new behaviour is a new entry (a minor bump); breaking a listed one is an ABI change (a major bump).
2. **No w0ts/lamps repository** ("just keep them in wishes repo. simpler."): the published lamp files, their gate
   records and `lamps.json` live in dn2-wishes and are served by its own Pages site (the `wishes-pages` workflow,
   which sends the CORS header). The Publish row above writes into that site instead of a separate repository.

**A field our units stop using stays (2026-12-25).** A lamp built for 1.0 may still write it, so the entry keeps it, with the reason why the
base still lays it out: a block's `kept` list, written by `scripts/abi_entry.py 1.1 "why" --replace --keep mnm+2436:w="..."`. Without a
`--keep` for each such field the entry is refused, and the gate's abi step fails: a field that disappears is otherwise one that moved.

