# Erasing, stage A: scheduled erases, run by stage 1 at the next power-on (design, 2026-11-28)

Stage A of the erase split (`erase-split.md`, the User's decisions of 2026-11-27), with the manager's request of
2026-11-28 (FORGET a slot, then "erase this firmware's data too?") and **the User's answers of 2026-11-28** (section
9). **Built 2026-11-28 (branch `claude/lock-erase`), emulator only, no DN2:** the receivers' 12 and 13 and INFO's
16 words (`guestrx.c`); stage 1's executor (`s1erase.c`: rules, plan and id, guard, TRIM, checkpoints and resume,
read-back, result, FAILED / GAVE_UP; the 7 worked ids of 2.6.2 match; DATA's cells pass; SAMPLES' phase 0, the
index's extents above the ceiling); SLOT EMPTY (`MT1_ROOT_GONE`, stage 1's list titled PICK WHAT TO BOOT after a
"SLOT EMPTY / PICK WHAT TO BOOT" frame: the 21-column title row cannot hold the whole phrase); the slot identity
(the User, 2026-11-28: no free-text name; BEGIN2's `desc_off`, IDENT 12 with indexes 1..8 (8: number 0, a stage-1 image, 2026-11-28), `MTID` at the header
sector's 128..191 with the build date from an MTFW layout-2 descriptor, SLOT part 1); Wishes' ERASE MOD DATA without
the library; the emulator cases (`scripts/emu_mt_erase.py`: `gate_stage1.py` erase:*; `emu_multitone_rx.py`), the
kit's plan and fake (multitone `conformance/mtkit/erase.py`). **Not built:** the shared driver `erdrv.c` (stage 1
has its own loop), ERASE SLOT / EVERYTHING setting GONE (FORGET does), the stock-1.12 slot's synthetic identity.

Grades: **[D]** read in our code, the registry or the specs in this session; **[S]** proposed here; **[I]** an
estimate, not measured; **[U]** only the DN2 can tell.

Read for it: `erase-split.md`, `shared-data-plan.md` (C13), `lock.md` (branch `claude/mt-lock`), the multitone
repository's `spec/data-rule.md`, `identity.md`, `envelope.md`, `boot-rule.md`, `sample-sidecar.md`,
`registry/firmwares.txt`, `formats.txt`, `docs/protocol-7d03.md`; `csrc/multitone/guestrx.c`, `s1rx.c`, `menu.c`,
`progress.h`, `csrc/sampler/erase.c`, `eraseall.c`, `src/dnfw/multitone/mtfw.py`.

## 0. In short

- **The tools live in the web manager only.** Nothing on the DN2 starts an erase (the User: no tools in the PLAY list).
- **The manager only SCHEDULES.** 7D 03 **12 ERASE** writes a request record (`MTER`) in Multitone's part 0: op,
  target, the plan's id, the confirm word. **Any receiver accepts it** (stage 1 and Wishes: it writes only that
  record); op 0 **cancels** a pending request. The manager never restarts the DN2.
- **Stage 1 erases, at the next power-on, at the decision point, before stock starts** (no task, no stock writer, no
  receiver): it works the plan out again, runs it only when its id is the request's, shows MULTITONE / version /
  ERASING ... / the bar, writes a result record, clears the request, then boots as usual.
- **13 ERASE STATUS** (any receiver) reads the request, the checkpoint and the last result: the manager reads what
  happened after the power-on.
- **A power cut mid-erase:** the request stays; checkpoints say how far it got; the next power-on resumes from there
  (a TRIM made twice is harmless).
- **A removed pick:** FORGET of the picked slot marks the root; at the next power-on stage 1 shows the PLAY list titled
  **SLOT EMPTY, PICK WHAT TO BOOT** instead of booting.
- **"The same firmware" = the registry number** (brand . name, the version ignored), from the slot's `MTID` record
  written at install. **A slot not identified never blocks anything** and counts as sharing nothing.
- **A firmware's data** = the formats it owns or implements, less the shared samples, less the kernel's; a format is
  kept while another identified slot's firmware owns or implements it. Cells: only those holding the target alone.

## 1. What is on the +Drive, and whose it is [D: registry, 2026-11-28]

| sectors | format | owner | who else writes it | class |
|---|---|---|---|---|
| 0 .. 0x4D7FFF | stock's store, factory buffer | 0 STOK | stock's own code only | **never named by any erase** |
| 0x4D8000 | MTRO the root | 1 MBK1 | stage 1, every receiver | kernel |
| 0x4D8001 .. 0x4D8082 | MTWS the stamps | 1 | every member at saves | kernel |
| 0x4D80E0 | MTHL the slot-header recorder (2026-11-30, `hdrlog.md`) | 1 | every receiver (Wishes; stage 1 through its debug chunk) | kernel (erased by EVERYTHING only) |
| 0x4D80F0 .. 0x4D80F3 | **MTER the erase request, checkpoints, result [S, new]** | 1 | every receiver (the request), stage 1 | kernel |
| 0x4D8100 .. 0x4DA13F | MTSP the sidecars (proposed, `sample-sidecar.md`) | 1 | Wishes, stage 1 | kernel |
| 0x4DC000 .. 0x5D7FFF | MTSL slots 1..63 | 1 | every receiver | kernel (the firmware list) |
| 0x5D8000 .. 0x5EE7FF | DN2W the cells | 1 | every member that runs the kernel | kernel, **sections per firmware** |
| 0x5EE800 .. 0x5FFFFF | DN7S, DN2I, DN2M, DN7C, DN2B-SM, **DN2V**, WSET | 3 WISH | none | Wishes' own |
| 0x600000 .. 0x6FFFFF | DN2Q, DN2J, DN2K, DN2T, DN2P, DN2B, DN2S | 2 DPAT | **Wishes** (its line implements them) | DPAT's, shared with Wishes |
| 0x6F0000 .. 0x6F0700, 0x6FF800 .. 0x6FF80E | DN2X, DN2F (the library's index extension, folders 64..223; 64..127 until stage 1 1.3.0) | 2 | Wishes | **samples** |
| 0x700000 .. CEIL-1 | DN2L the library | 2 | Wishes | **samples** |
| CEIL .. END | the top 1 GiB, registered ranges from the end down (2026-12-12: 4 RIFT END-0x7FF..END with RSET, 6 DigiRust END-0xFFF..END-0x800 with DRSS, 5 Overtone END-0x17FF..END-0x1000 with OVSS); old samples above the ceiling | 4, 5, 6 | - | per line; SAMPLES' phase 0 keeps them (4.4) |

CEIL = (sectors - 0x200000) rounded down to 0x800: 0x2C1A000 on the 48,340,992-sector unit (`data-rule.md` 2). The
gap 0x4D8083 .. 0x4D80FF is free today [D: formats.txt, `sample-sidecar.md` 3]; MTER takes four sectors of it.
`formats.txt` gains `MTER | 1 | 0x4D80F0..0x4D80F3`, and Wishes' line adds MTER to its formats (its receiver writes
the request).

Wishes' ERASE MOD DATA today [D: erase.c] erases Wishes' own range (less DN2V), DPAT's pool, lists, bank lists and
settings, **the library to its ceiling**, and the cells unless one holds a section of a firmware other than 1 and 3.

## 2. The wire format [S]

The next protocol after LOCK's: **protocol 6** with LOCK at 5 (the format guard took 4). Numbering (the User):
**LOCK 11, ERASE 12, ERASE STATUS 13, SIDECAR 14** (`sample-sidecar.md` 6.1 must move SIDECAR from 11 to 14).

### 2.1 Commands

| cmd | name | args | args bytes | reply data |
|---|---|---|---|---|
| 12 | ERASE | u32 op, u32 target, u32 plan id, u32 confirm | 16 | u32 reason (0: scheduled or cancelled) |
| 13 | ERASE STATUS | none | 0 | 96 B (2.4) |

| op | name | target | confirm | what stage 1 erases (section 4) |
|---|---|---|---|---|
| 0 | CANCEL | 0 | `STOP` 0x53544F50 | nothing: the pending request is withdrawn |
| 1 | SAMPLES | 0 | `SMPL` 0x534D504C | the shared library: DN2L (to the ceiling and its extents above it), its index extension DN2X, its folders DN2F |
| 2 | DATA | a firmware number | `DATA` 0x44415441 | that firmware's data (4.2) |
| 3 | SLOT | a slot, 1..62 | `SLOT` 0x534C4F54 | the slot's 16,384 sectors (FORGET first, 4.4); its data stays |
| 4 | EVERYTHING | 0 | `EVRY` 0x45565259 | every sector from 0x4D8000 to the device's end but DN2V (4.4) |

**ERASE (op 1..4) in the receiver** (MIDI task; no plan code there): checks the op, the target and the confirm word
(2.6.1); refuses DATA of 0 or 1 (TARGET); refuses while an install is open (OPEN), while a request is already pending
(PENDING: cancel it first), and SLOT n while slot n holds a valid header (IN_USE: FORGET it first); then writes the
request sector (one write) and answers 0. **CANCEL** (target 0, plan id 0, confirm `STOP`): zeroes the request
sector when one is pending, else writes nothing; 0 either way (idempotent); **allowed while an install is open** (it
touches only the request sector). Status: 0 done; 1 refused with its reason; 2 unknown command (a build before
protocol 6); 3 the write failed; 4 held (as every command).

**The plan's id** is the manager's, byte for byte as stage 1 makes it (2.6.2). The manager computes it from the
registry, the device's size (INFO word 14) and every slot's identity (SLOT part 1). Stage 1 computes the same from its
compiled table at the power-on; **a different id: nothing erased, result CHANGED**, the request cleared, and the
manager schedules again. The id covers the spans, not the table's version: a newer registry on the page matters only
when it changes what is erased (then CHANGED, which erases nothing).

**INFO, from protocol 6 only** (a receiver of protocol 5 or less sends 12 words; a page reads these only when word 0
is 6 or more): word 12 capabilities (bit 0 LOCK, bit 1 ERASE scheduling, bit 2 identity records, 2.5; other bits 0),
word 13 the answering firmware's registry number (0 stage 1's stock 1.12, 3 Wishes), word 14 the device's sectors (the
plan's CEIL and END), word 15 the pending request's op (0 none). INFO's reply is then 16 words, 64 B.

### 2.2 The records in part 0 (exact layouts: 2.6.3)

| sector | record | written by | fields |
|---|---|---|---|
| 0x4D80F0 | **request** `MTER` | a receiver (ERASE), cleared by CANCEL or stage 1 | magic, layout 1, op, target, plan id, confirm, a serial (the receiver's count of requests, from the old record + 1), CRC |
| 0x4D80F1, 0x4D80F2 | **checkpoint A / B** `MTEC` | stage 1 only | the request's serial and plan id, a sequence number, the phase (0 extents, 1 headers, 2 bulk, 3 cells, 4 read-back), the job, the next sector, sectors done, the boots that started it (tries), CRC |
| 0x4D80F3 | **result** `MTEZ` | stage 1 only | the serial, op, target, plan id, outcome (2.3), reason, sectors erased and planned, checks done and planned, the failing sector and value, cells erased and kept, formats kept (a bit per `formats.txt` line), slots that kept them (62 bits), TRIM retries, CRC |

- The request is never rewritten by stage 1 except to clear it at the end: a torn write of it can only make it read
  as "none" (its CRC), never as another request.
- Checkpoints alternate A and B (the higher valid sequence counts), so a power cut during a checkpoint write leaves the
  other one good. One every 256 TRIM calls (512 MiB) and at each phase change [S]: about 80 writes for EVERYTHING.

### 2.3 Outcomes and reasons

| reason (the receiver's refusal) | when |
|---|---|
| 1 OP | an unknown op, a target out of range, a wrong confirm word, a short request |
| 2 TARGET | DATA of 0 (stock) or 1 (the kernel) |
| 3 OPEN | an install is open (BEGIN/BEGIN2 to END) |
| 4 PENDING | a request is already pending: CANCEL first |
| 5 IN_USE | SLOT n while slot n holds a valid header: FORGET first |

| outcome (the result record) | meaning |
|---|---|
| 1 DONE | erased and read back |
| 2 CHANGED | stage 1's plan id differs from the request's, or SLOT n's slot holds a valid header again: nothing erased |
| 3 HELD | DATA: an identified slot holds the same firmware: nothing erased (its slot in the mask) |
| 4 UNKNOWN_NUMBER | DATA of a number stage 1's table does not know: nothing erased |
| 5 FAILED | the driver stopped (reason: GUARD, TRIM, READ, NOT_ERASED, DRIVE, CARD_BUSY, as erase.c's errors 1..6); the request stays for the next power-on (4.5) |
| 6 GAVE_UP | FAILED on 3 power-ons in a row: the request cleared, the rest left as it is (each format valid or empty) |
| 7 REFUSED | the request's confirm word is not its op's, or its op or target is out of range (only a broken writer makes one): nothing erased, the request cleared |

The driver's reason byte (with FAILED and GAVE_UP): 1 GUARD, 2 TRIM, 3 READ, 4 NOT_ERASED, 5 DRIVE, 6 CARD_BUSY
(erase.c's errors 1..6); 0 with every other outcome.

### 2.4 ERASE STATUS's reply (96 B)

Exact offsets in 2.6.4. Read from the four MTER sectors at each request (in the MIDI task), never cached.

### 2.5 The slot's identity record (install, protocol 6)

- **BEGIN2 gains an optional trailing u32 `desc_off`**: the MTFW descriptor's offset in the image (the page already
  reads the descriptor for its registry-line check, `protocol-7d03.md` 2.8). A receiver of protocol 5 or less ignores
  bytes past 108 (it checks a minimum length only [D: cmd_begin]); 0xFFFFFFFF or no word: none.
- **END** checks it in the read-back it already makes: the bytes at `desc_off` are `MTFW`, layout 1, a size 76 ..
  2,124, and the CRC at its end matches (a running CRC over the window). When the receiver's table knows the number,
  brand and name must match it. A claim that fails: status 1, new install reason **IDENT** (12), no header.
  Index 8 (the User, 2026-11-28: "we should actually refuse such image"): number 0, registry line 0, is Multitone's
  stage 1 (stock 1.12 + the kernel, the OS of the flash), never a slot's firmware; plain stock 1.12 carries no
  descriptor and still installs. The page (`multitone-fw.js`) and `scripts/mt_cli.py` refuse it before sending.
- END then writes **one** sector, as now: the header at 0..127 and an **`MTID` record** (`identity.md` 3.2) at
  128..191. No extra write.
- **SLOT** gains an optional u32 `part`: 1 returns bytes 128..255 (the record). An older receiver ignores it.
- The record is taken only when its magic is `MTID`, its layout 1, its size 64 and its CRC good; anything else is
  **not identified** (both sides must read the same identities; a later layout comes with a protocol change).
- No record (installed before protocol 6, a v1 slot, a build with no MTFW): **not identified**. A slot whose
  `img_crc` is stock 1.12's (0x16e8f3f1) is STOK. There is no scan of the image: stage 1 and the manager see exactly
  the same identities, so their plan ids agree.
- Stage 1's boot reads only the header's own bytes [D for guestrx.c `slot_valid`; to check in s1slot.c, list.c].

### 2.6 Byte for byte (the manager and stage 1 must agree exactly) [S, 2026-11-28]

All words big-endian. CRC-32 = zlib's (`crc32`, init and final xor 0xFFFFFFFF), as every other CRC of Multitone.

#### 2.6.1 ERASE's argument rules

| op | target | plan id | confirm | else |
|---|---|---|---|---|
| 0 CANCEL | 0 | 0 | 0x53544F50 `STOP` | OP |
| 1 SAMPLES | 0 | the plan's | 0x534D504C `SMPL` | OP |
| 2 DATA | 2 .. 0x3FFF (0, 1: TARGET; above 0x3FFF: OP) | the plan's | 0x44415441 `DATA` | OP |
| 3 SLOT | 1 .. 62 | the plan's | 0x534C4F54 `SLOT` | OP |
| 4 EVERYTHING | 0 | the plan's | 0x45565259 `EVRY` | OP |

An op above 4, or a body shorter than 3 + 16 bytes: OP. Bytes past the 16 are ignored. A DATA number 2 .. 0x3FFF that
stage 1's table does not know is scheduled; stage 1 answers it UNKNOWN_NUMBER.

#### 2.6.2 The plan's id

    id = CRC-32 of:  u32 op, u32 target, then for each span u32 first, u32 last (both included), then u32 cells

- No span count. The spans are absolute sectors on this device (CEIL and END resolved with INFO word 14), sorted by
  first sector; spans that overlap or touch (next first <= this last + 1) are merged into one before hashing, across
  format boundaries.
- `cells` is 1 for DATA, 0 for every other op. CANCEL's id is 0 (nothing hashed).
- The spans:
  - **SAMPLES:** DN2X, DN2F and DN2L as `formats.txt` gives them (DN2L to CEIL-1). The extents above the ceiling are
    **not** in the id: they are found at power-on and covered by a rule (4.4).
  - **DATA(n):** the line's own ranges less every range of a format that is samples (DN2L, DN2X, DN2F), the kernel's
    (MTRO, MTWS, MTSL, DN2W, MTER, MTSP), DN2V, or **kept**; plus the ranges of each format its line implements that
    is none of those. A format is kept when an **identified** slot's firmware other than n owns or implements it. A
    slot not identified, or identified with a number the table does not know, keeps nothing. The cells are not
    spans: `cells` = 1 stands for their rule (4.2).
  - **SLOT n:** one span, 0x4D8000 + n x 0x4000 .. that + 0x3FFF. Its contents are not in the id: a rule covers them
    (4.4: the receiver refuses SLOT n while the slot holds a valid header; stage 1 erases it only while it still does
    not, else CHANGED).
  - **EVERYTHING:** 0x4D8000 .. END (the device's last sector), less DN2V.
- Stage 1's order of checks at power-on: the request's CRC (bad: no request), the 2.6.1 rules (else REFUSED), DATA's
  number in the table (else UNKNOWN_NUMBER), HELD (an identified slot with number n), SLOT n's header (valid:
  CHANGED), the id (different: CHANGED); then the erase.

**Worked examples** (48,340,992 sectors, CEIL 0x2C1A000, the registry of 2026-11-28; ids from the Python model used
for this note):

| case | spans (first..last) | sectors | id |
|---|---|---|---|
| SAMPLES | 0x6F0000..0x6F0700, 0x6FF800..0x6FF80E, 0x700000..0x2C19FFF | 38,905,616 | `58c20536` |
| DATA(3), no other slot identified | 0x5EE800..0x5FFBFF, 0x5FFC01..0x6C8000, 0x6D0000..0x6D0001, 0x6D0100..0x6E02FF, 0x6E0400..0x6EEDFF, 0x6F0800..0x6FF000 | 1,076,227 | `02326120` |
| DATA(3), a dn2mk2 slot identified | 0x5EE800..0x5FFBFF, 0x5FFC01..0x5FFFFF | 71,679 | `4462ca43` |
| DATA(2), a Wishes slot identified | 0x6C8001..0x6CFFFF, 0x6D0002..0x6D00FF, 0x6E0300..0x6E03FF, 0x6EEE00..0x6EFFFF, 0x6F0701..0x6F07FF, 0x6FF001..0x6FF7FF, 0x6FF80F..0x6FFFFF | 42,220 | `a9c71fc3` |
| DATA(2), no other slot identified | 0x600000..0x6EFFFF, 0x6F0701..0x6FF7FF, 0x6FF80F..0x6FFFFF | 1,046,768 | `49350240` |
| SLOT 5 | 0x4EC000..0x4EFFFF | 16,384 | `87752d36` |
| EVERYTHING | 0x4D8000..0x5FFBFF, 0x5FFC01..0x2E19FFF | 43,261,951 | `59b5f3b5` |

These rows become the `check:erase` examples of `protocol-7d03.md`, checked against the page, the kit and stage 1's
host-compiled plan.

#### 2.6.3 The records on the +Drive (each record at its sector's byte 0, the rest of the sector zero)

**Request `MTER`, sector 0x4D80F0** (written by a receiver; zeroed by CANCEL and by stage 1 at the end)

| offset | size | field |
|---|---|---|
| 0 | 4 | 0x4D544552 `MTER` |
| 4 | 2 | layout 1 |
| 6 | 2 | size 32 |
| 8 | 4 | op |
| 12 | 4 | target |
| 16 | 4 | plan id |
| 20 | 4 | confirm |
| 24 | 4 | serial: the result record's serial + 1 (1 when there is no valid result) |
| 28 | 4 | CRC-32 of bytes 0..27 |

**Checkpoint `MTEC`, sectors 0x4D80F1 (A) and 0x4D80F2 (B)** (stage 1 only; the valid one with the higher sequence
counts; one whose serial or plan id is not the request's is ignored)

| offset | size | field |
|---|---|---|
| 0 | 4 | 0x4D544543 `MTEC` |
| 4 | 2 | layout 1 |
| 6 | 2 | size 40 |
| 8 | 4 | serial (the request's) |
| 12 | 4 | plan id (the request's) |
| 16 | 4 | sequence (1, 2, ...; written to A when odd, B when even) |
| 20 | 1 | phase: 0 extents (SAMPLES), 1 headers, 2 bulk, 3 cells, 4 read-back |
| 21 | 1 | tries: power-ons that ran this request and failed |
| 22 | 2 | job (the span's index in the plan's erase order) |
| 24 | 4 | the next sector to erase in that job (or the next cell, or the next check) |
| 28 | 4 | sectors erased so far |
| 32 | 4 | sectors in the plan |
| 36 | 4 | CRC-32 of bytes 0..35 |

**Result `MTEZ`, sector 0x4D80F3** (stage 1 only)

| offset | size | field |
|---|---|---|
| 0 | 4 | 0x4D54455A `MTEZ` (2026-11-28: was printed 0x4D45545A, which spells METZ) |
| 4 | 2 | layout 1 |
| 6 | 2 | size 68 |
| 8 | 1 | outcome (2.3) |
| 9 | 1 | reason (the driver's, 2.3; 0 otherwise) |
| 10 | 1 | op |
| 11 | 1 | tries |
| 12 | 4 | target |
| 16 | 4 | plan id as stage 1 computed it (the manager compares it on CHANGED) |
| 20 | 4 | serial (the request's) |
| 24 | 4 | sectors erased |
| 28 | 4 | sectors in the plan |
| 32 | 2 | read-back checks done |
| 34 | 2 | read-back checks in the plan |
| 36 | 4 | the failing sector (FAILED, GAVE_UP), else 0 |
| 40 | 4 | the driver's return or the sector's first word (FAILED, GAVE_UP), else 0 |
| 44 | 4 | cells erased |
| 48 | 4 | cells kept (they hold another section) |
| 52 | 4 | formats kept: bit i (bit 0 the least significant) = the i-th format line of `formats.txt`, 0-based, comments skipped |
| 56 | 4 | slots that kept something or HELD it, high word: bit k-1 for slot k = 33..62, taken from the u64 below |
| 60 | 4 | the same, low word: bit k-1 for slot k = 1..32 |
| 64 | 4 | CRC-32 of bytes 0..63 |

(The slot mask is one u64, big-endian across offsets 56..63, bit k-1 = slot k. After EVERYTHING the result is erased
with the rest: ERASE STATUS shows no result, and the request is gone.)

#### 2.6.4 ERASE STATUS's reply data (96 B)

| offset | size | field |
|---|---|---|
| 0 | 1 | request present (1: a valid `MTER`; then 1..19 hold it, else zeros) |
| 1 | 1 | op |
| 2 | 2 | 0 |
| 4 | 4 | target |
| 8 | 4 | plan id |
| 12 | 4 | serial |
| 16 | 4 | confirm |
| 20 | 1 | checkpoint present (1: a valid `MTEC` with the request's serial and plan id; then 21..39 hold it) |
| 21 | 1 | phase |
| 22 | 1 | tries |
| 23 | 1 | 0 |
| 24 | 4 | serial |
| 28 | 4 | sectors erased |
| 32 | 4 | sectors in the plan |
| 36 | 4 | sequence |
| 40 | 1 | result present (1: a valid `MTEZ`; then 41..95 hold it) |
| 41 | 1 | outcome |
| 42 | 1 | reason |
| 43 | 1 | op |
| 44 | 4 | target |
| 48 | 4 | plan id (stage 1's) |
| 52 | 4 | serial |
| 56 | 4 | sectors erased |
| 60 | 4 | sectors in the plan |
| 64 | 2 | read-back checks done |
| 66 | 2 | read-back checks in the plan |
| 68 | 4 | failing sector |
| 72 | 4 | the driver's return or the sector's first word |
| 76 | 4 | cells erased |
| 80 | 4 | cells kept |
| 84 | 4 | formats kept (as the result) |
| 88 | 8 | slots, u64: bit k-1 = slot k |

The manager tells "done for my request" by the result's serial equal to the serial it read in the request it wrote.

## 3. Who executes, and its cost [S]

### 3.1 Stage 1, at the decision point

- `mt1_late` (the eMMC up, no DSP program, no UI, no task; stage 1 already reads the root and the slots there [D:
  s1rx.c]) reads the request first. **STOP held at power-on: nothing is read or done** (`data-rule.md` 5.5, recovery
  stays the simplest path): the request waits, and the manager can cancel it from stock + the receiver.
- A valid request: stage 1 reads every slot header (62 reads), works the plan out from its compiled table and the
  device's size, compares the id; then runs the driver in a loop, drawing **MULTITONE / its version / ERASING SAMPLES
  (or ERASING <NAME> DATA, REMOVING SLOT n, ERASING EVERYTHING) / the bar** in the boot screen's style (`msg.c`,
  `progress.h`); writes checkpoints, then the result, then clears the request.
- Then the usual decision: the pick, or the PLAY list when the pick is gone (3.3), or 1.12 + MULTITONE.
- Nothing else runs then: no stock writer of the stamps or cells, no receiver (it is held until the decision point
  has passed [D: s1rx.c]), no stock UI. No lock is needed.
- [to check] no watchdog fires during a decision point of minutes (the PLAY menu already waits up to 60 s there);
  the TRIM routine's interrupt wait works at that point (stage 1's reads there use the same driver).

### 3.2 The driver

erase.c's machine, made generic and moved to `csrc/mtdata/erdrv.c` (plain C, linked by stage 1 and Wishes): a list
of spans, headers first; before every call PRSSTAT says the card is idle (DAT0 high, no inhibit); a failed TRIM or
read tried again after 200 ms, 5 tries; 10 s busy = CARD_BUSY; then the read-back: every header sector of the plan
and 64 sectors spread over each span, first and last included, each all 0x00 or all 0xFF. Every TRIM and read passes
the guard (4.1). Wishes keeps its own ERASE THIS FIRMWARE'S DATA (its menu, link 28) on the same driver and the
same plan code, run by Wishes itself with its writers locked (it erases only its own data); `eraseall.c`, modes 1 and
2 and link commands 70 / 71 go.

### 3.3 A removed pick: SLOT EMPTY, PICK WHAT TO BOOT

- FORGET (command 6) of the root's pick already writes pick 0 [D: cmd_pick]; it now also sets **root flags bit 1,
  `MT1_ROOT_GONE`** (bit 0 is the withdrawn route). Op SLOT and EVERYTHING set it too when they take the pick.
- At power-on (no key held), when GONE is set or the pick names a slot without a valid header, stage 1 shows the PLAY
  list (`menu.c`) titled **SLOT EMPTY, PICK WHAT TO BOOT**, then clears the bit when it writes the User's choice. The
  menu's time-out (60 s) gives 1.12 + MULTITONE and clears the bit too.
- After EVERYTHING the root is gone: the list is empty, stage 1 says the same title over 1.12 + MULTITONE alone, then
  goes on.

### 3.4 Cost on the 48,340,992-sector unit (calls of 2,048 sectors)

| op | sectors | TRIM calls | reads |
|---|---|---|---|
| SAMPLES | 38,903,808 (DN2L to the ceiling) + 1,798 (DN2X, DN2F) + the extents above the ceiling | about 19,000 | the index (257) first; read-back ~450 |
| DATA(3) Wishes, a dn2mk2 slot identified | 71,679 (Wishes' range, less DN2V) + its cells | 36 + one per run of cells | slots 62 + 92,160 cells in 720 reads of 64 KiB; read-back ~200 |
| DATA(3), no identified slot writes DPAT's formats | 1,076,227: + 1,004,548 (the ranges of DN2Q, DN2J, DN2K, DN2T, DN2P, DN2B, DN2S; not DPAT's gaps, which are DPAT's alone) | about 530 | the same |
| DATA(2) dn2mk2, a Wishes slot identified | 42,220 (DPAT's gaps: sectors of its line no format names) | 24 | slots 62 + the cells |
| DATA(2), no other slot identified | 1,046,768 (DPAT's line less DN2X, DN2F; DN2L is samples) | 512 | the same |
| SLOT n | 16,384 | 8 | 64 |
| EVERYTHING | 43,261,951 (0x4D8000 .. END, less DN2V) | about 21,125 | read-back ~1,000 |

- **TRIM** (CMD35/36/38 with argument 1) marks the sectors erased without writing them; stock's FORMAT +DRIVE makes the
  same calls over the whole device [D: erase.c]. **Its time per call on the unit is [U]**: never timed
  (`erase-mod-data.md`: "expect tens of seconds to a few minutes" for ~20,400 calls). So the boot that runs SAMPLES or
  EVERYTHING may take minutes; the bar shows it, and the result records the count for the manager.
- Reads: about 8 to 19 MB/s for large reads [I, `multiboot.md`'s reading, not a measurement]: the cells' 45 MiB in
  about 3 to 6 s. Their buffer is the staging window at 0x47800000 (free at the decision point before a chain).
- Cells: a cell is erased by a TRIM of its sector; consecutive ones go in one call (at most 2,048).

## 4. The safety rules [S]

### 4.1 The guard (every op)

1. **Nothing below 0x4D8000 is ever named.** Stock's store and factory buffer (`0 .. 0x4D7FFF`) and sector 0
   (`0xBEEFBACE`, `boot-rule.md`) are below every span; a static assert ties it and the guard refuses any call there.
2. **Every TRIM and read-back sector lies inside one span of the current plan**; the plan's spans come only from the
   compiled table (4.3); never past the device's last sector. A call outside: GUARD, stopped before the driver.
3. **Headers first** (each format's first sectors: the slot headers, the library's superblock, index and folders, the
   pool's header, the lists' superblocks, WSET; from the table), then the bulk. A power cut leaves each format valid or
   empty to its own reader (erase.c's rule, kept).
4. **Floors per op:** SAMPLES and DATA never name 0x4D8000 .. 0x5D7FFF (the root, the stamps, MTER, the sidecars, the
   slots); only SLOT (its one part) and EVERYTHING do.
5. **DN2V is never erased**, by any op, as today (erase.c, `mtfw.ERASE_KEEP`): an erased move record would make the
   next Wishes copy its old places again.
6. **The request is checked twice**: by the receiver (op, target, confirm) and by stage 1 (its CRC, the confirm word,
   the plan id). A request the User did not schedule cannot run: it needs the op's confirm word and the plan's id.

### 4.2 DATA(n): only THAT firmware's

1. Refused for n = 0 (stock) and 1 (the kernel). A number stage 1's table does not know: UNKNOWN_NUMBER, nothing
   erased.
2. **The firmware running never has its data erased:** stage 1 erases before any firmware runs. A firmware erases
   its own data on its own only from its own menu (Wishes: ERASE THIS FIRMWARE'S DATA).
3. **HELD:** nothing erased when an identified slot holds the number n (two Wishes versions share one data set). The
   manager FORGETs the slot first: the slot it removes no longer counts.
4. **The formats** (the User: DATA keeps formats another slot writes): those n owns (its whole line, the gaps between
   formats included) and those its line implements, **less** the shared samples (DN2L, DN2X, DN2F), **less** the
   kernel's (MTRO, MTWS, MTER, MTSP, MTSL, DN2W as ranges), **less** DN2V; a format is **kept while another identified
   slot's firmware owns or implements it** (the result's masks say which and why). Wishes' data with a dn2mk2 slot
   identified keeps the pool, the lists, the bank lists, PERFORM, the tunings and DN2S; with none, they go too.
5. **Not identified = shares nothing** (the User): a slot with no `MTID` record, or with a number stage 1's table
   does not know, keeps nothing and blocks nothing (HELD still counts a slot whose number is the target's). The
   manager lists every slot, known or not, and any slot can be deleted.
6. **The cells** (the User: only when they hold the target alone): read every cell; erase it only when every section
   in it is n's (a cell spelt 0 or 1 is Wishes' section alone, `envelope.md` 4). A cell with any other section, the
   kernel's project stamp included, is kept and never rewritten: a rewrite changes the record's hash and every stock
   item's link to it would stop matching.
7. **Never the shared samples**, never another firmware's format, never a kernel range.

### 4.3 The mapping: slot -> identity -> ranges

1. **Slot -> identity:** the header valid (`slot_valid`), then its `MTID` record (CRC checked); else stock 1.12 by its
   image CRC; else not identified (2.5).
2. **The same firmware = the same registry number** (brand . name; the version ignored). The 32-B display name is
   never used.
3. **Identity -> ranges:** a table compiled into stage 1 from the registry by `mtfw.py` beside `erase_all` (the same
   parser, CEIL and END bases): per format its spans and owner; per number its brand, name, owned spans and implemented
   formats; the sets SAMPLES, KERNEL, KEEP. The manager's plan (a JS port of the Python plan in `conformance/mtkit`)
   and stage 1's C plan are fed the same cases and must agree, as `mt_compatible` and `compatible` do.
4. A new member in the registry is erasable by number after a stage-1 update; until then its DATA is UNKNOWN_NUMBER.

### 4.4 SAMPLES, SLOT, EVERYTHING

- **SAMPLES** (the User: the library, its folders and its index only): phase 0 reads the index and erases each extent
  above the ceiling that lies outside every registered range (the index is still whole, so a resume can read it
  again); phase 1 the headers (superblock, index, DN2X, DN2F); phase 2 the frames to the ceiling. **Kept: the pools
  (DN2Q, DN2J, DN2K) and the sidecars.**
- **SAMPLES' extents above the ceiling (the rule, not in the id):** each extent the library's index names, clipped
  to CEIL .. END, less every range of the registry table other than DN2L's; nothing else above the ceiling.
- **SLOT n:** the manager FORGETs n first (command 6, at once); the receiver refuses SLOT n while the slot holds a
  valid header (IN_USE). At power-on stage 1 erases the part's 16,384 sectors only when its header is still not valid;
  a slot installed again meanwhile is CHANGED, nothing erased (its spans never depend on its contents, so the id alone
  could not see it). An install begun but not ended (BEGIN zeroed the header) is erased with the part. Never part 0.
- **EVERYTHING:** the root and every slot header first (stage 1 then boots plain 1.12 + MULTITONE whatever happens),
  then every format's header, then 0x4D8000 .. END in bulk, less DN2V and less the MTER sectors; **MTER last** (its
  erase is the request's clear; the result is then lost with it, so stage 1 shows ERASED EVERYTHING on screen and
  INFO word 15 reads 0). Stock's store untouched. WSET goes with it, so RESTART is refused until Wishes writes its
  settings again.

### 4.5 A power cut mid-erase, a failure, a cancel

- **Power cut:** at the next power-on the request is still there. Stage 1 recomputes the plan (the same inputs: the
  slots' headers are erased only by SLOT and EVERYTHING, whose plans do not read them back) and resumes from the newer
  checkpoint's phase, job and sector (the last chunk is erased again: harmless). A checkpoint whose serial or plan id
  is not the request's is ignored (a fresh start).
- **A driver failure** (TRIM, READ, NOT_ERASED, CARD_BUSY): result FAILED, the request stays, the checkpoint's tries
  count up, stage 1 boots on as usual. At the third failing power-on: GAVE_UP, the request cleared. Nothing is ever
  left half-headed: each format is valid or empty.
- **Cancel:** CANCEL zeroes the request whenever a receiver runs, so only between power-ons. A request already
  started (a checkpoint exists) can be cancelled too; what was erased stays erased, each format valid or empty, and
  the result says how far it went.
- **STOP held:** the request waits (3.1).

## 5. The manager's flows [S]

- **Remove a firmware:** FORGET (6) at once -> SLOT part 1 of every slot -> when no other identified slot holds the
  same number: "ERASE THIS FIRMWARE'S DATA TOO?" (showing what is kept and by which slot) -> on YES, ERASE DATA
  pending -> "RESTART THE DN2 TO ERASE" (the manager never restarts it) -> after the power-on, ERASE STATUS shows the
  result. One request at a time, so the slot's own sectors are left to a later SLOT request or to the next install
  over them (FORGET already makes the slot unbootable; Q-A).
- **Erase samples, erase everything:** two asks in the manager, then the request, then the restart message.
- **System view:** every slot, identified or not, with its number, name and whether a request touches it; any slot
  can be removed.

## 6. Test plan [S]

### 6.1 Host (the Mac, seconds)

- `mtfw.erase_table()` against the registry: every span inside its owner's line or an implemented format; nothing
  below 0x4D8000; SAMPLES = DN2L + DN2X + DN2F; DATA never names a kernel format, MTER or DN2V; the initializer
  round-trips.
- The plan in C (host-compiled `csrc/mtdata/erplan.c`), Python (`conformance/mtkit/erase.py`) and JS (the page): one
  case table (slot sets, both device sizes, unidentified slots, unknown numbers): equal spans, masks and ids.
- The records: request, checkpoints, result pack and unpack the same in the three; a torn checkpoint (A bad) picks B.

### 6.2 Emulator (stage 1: `gate_stage1.py`; Wishes: `ship_gate.py --only erase,...`)

A +Drive image with stock's store, sector 0, a root, slots (Wishes v2 with `MTID`, Wishes v2 without, a dn2mk2 build
without MTFW, stock 1.12), cells spelt {3}, {1, 3}, {1}, {2, 3}, Wishes' range, DPAT's formats, a library with an
extent above the ceiling. **For every case: the changed sectors are a subset of the plan's spans plus the MTER
sectors, stock's store and sector 0 are byte for byte, and the power-on after it boots** (the boot step's machine).

1. Scheduling through Wishes' receiver and through stage 1's (both write the same request); refusals OP, TARGET, OPEN, IN_USE,
   PENDING; CANCEL with and without a request; ERASE STATUS before and after.
2. SAMPLES at power-on: the library's spans only; the pools and sidecars unchanged; the screen's frames (ERASING
   SAMPLES, the bar) as the boot screen's checks read them.
3. DATA(3) with a Wishes slot identified: HELD, nothing erased. FORGET it, DATA(3) with the dn2mk2 slot (not
   identified): DPAT's formats erased too (it shares nothing); with a dn2mk2 slot identified: kept (mask). Cells {3}
   erased; {1, 3}, {1}, {2, 3} kept.
4. DATA(2) with a Wishes slot: DPAT's gaps only. DATA(99): UNKNOWN_NUMBER.
5. SLOT n: only part n; the pick gone -> the PLAY list titled SLOT EMPTY, PICK WHAT TO BOOT; YES on a firmware boots it
   and clears GONE; the time-out gives 1.12 + MULTITONE.
6. EVERYTHING: 0x4D8000 .. END erased but DN2V; the power-on after: plain 1.12 + MULTITONE.
7. A request whose plan id is not stage 1's: CHANGED, nothing erased, the request cleared.
8. A forged span (a test hook): GUARD, nothing outside written. The flaky-card cases of `emu_erase.py` v0.40:
   retries, CARD_BUSY -> FAILED, then a power-on resumes; three failing power-ons -> GAVE_UP.
9. Power cuts after k calls (1, inside the headers, inside the bulk, during a checkpoint write, inside the cells, in
   SAMPLES' phase 0): the next power-on resumes and ends DONE; the images match an uninterrupted run's.
10. STOP held with a request pending: nothing erased, stock runs, the request still pending; CANCEL then clears it.
11. The receiver: END writes `MTID` when `desc_off` is right; IDENT on a wrong offset, CRC or registry mismatch;
    nothing when the word is absent; SLOT part 1. Wishes: ERASE THIS FIRMWARE'S DATA no longer touches 0x700000 and
    above; links 70 / 71 unknown.

### 6.3 The conformance kit

- `fake_dn2.py` learns 12 and 13 and the power-on that runs a request (`FakeDN2.boot`), from `protocol-7d03.md`
  (a `check:erase` table, `check:frames` examples); `test_protocol.py` covers 2.1-2.4.
- `hostcheck.py`: a host that sends ERASE without the op's confirm word, with a plan id it did not compute from SLOT
  part 1 and INFO's device size, or to a receiver below protocol 6, fails the replay.
- `check.py --erase-drive BEFORE AFTER --op OP[,TARGET]`: the changed sectors against the Python plan, for images the
  User takes on the DN2 before and after.
- `registry/check.py`: the erase table builds; MTER inside the kernel's part.

### 6.4 The DN2 (the User; only on a stage-1 build that passed its full gate)

The time of one 2,048-sector TRIM and of each op at power-on; what the card reads after a TRIM (0x00 or 0xFF); no
watchdog during a long decision point.

## 7. The gate

Stage 1 is the flash: `ship_gate.py --profile stage1` in full, once, on the final file (CLAUDE.md rule 2). Wishes: the
`erase` step rewritten, the receiver's step, then its usual gate.

## 8. Size and stage 1's byte budget [I unless marked]

| part | lines | stage-1 bytes |
|---|---|---|
| `csrc/mtdata/erdrv.c` (erase.c's driver made generic; erase.c shrinks, eraseall.c goes) | +350 / -350 | ~4,500 |
| `csrc/mtdata/erplan.c` (identities, the table, kept rules, plan id, the cells pass) | ~300 | ~3,000 + the table ~600 |
| guestrx.c: 12 (schedule, cancel), 13, BEGIN2's `desc_off`, END's record, SLOT part, INFO words, GONE | ~220 | ~1,500 |
| stage 1: the request at the decision point, checkpoints, result, the ERASING screen, the SLOT EMPTY title | ~250 | ~2,000 |
| `mtfw.py` table, Python plan, kit, protocol doc | ~900 | - |
| the manager page (plan in JS, flows, system view, results) | ~450 | - |
| emulator steps (6.2) | ~750 | - |

**Stage 1's room (the chunk must end below the mark 0x47F0FF00):**

| | bytes | source |
|---|---|---|
| room on main (the chunk 42,672 B, ends 0x47F0A6B0) | 22,608 | [D] `multitone_code.json` on main (the same file as `claude/format-guard`'s) |
| the boot screen (`claude/bootscreen`: 43,536 B) | -864 | [D] that branch's json |
| LOCK | -950 | [I] `lock.md` 7, a draft's measure |
| the format guard's further work (the coordinator's figure) | -3,000 .. -4,000 | [I] |
| **the erase (this design)** | **-11,600** | [I] |
| **left** | **about 5,200 .. 6,200** | [I] |

It fits, with about a quarter of today's room left. If the format guard grows past its figure, the first thing to
move out of the chunk is the cells pass (~1 KB: DATA could leave the cells to EVERYTHING). About 3,000 lines in all.

## 9. The User's answers (2026-11-28) and what is still open

| | answer | where |
|---|---|---|
| Q1 PLAY list tools | none on the DN2: the web manager only | 0, 5 |
| Q2 / Q9 how it runs | the manager schedules; stage 1 erases at the next power-on, before stock, with the boot screen's bar; a removed pick gives the PLAY list SLOT EMPTY, PICK WHAT TO BOOT; any receiver accepts the request; cancel; resume after a power cut | 2, 3, 4.5 |
| Q3 room | everything in stage 1; the budget | 8 |
| Q4 shared formats | DATA keeps formats another slot writes | 4.2 |
| Q5 samples | the library, its folders and its index; pools and sidecars kept | 4.4 |
| Q6 cells | only cells holding the target alone | 4.2 |
| Q7 unidentified slots | never block; treated as sharing nothing; every slot listed and deletable | 2.5, 4.2 |
| Q8 who answers | stage 1 erases; every receiver schedules | 2.1, 3.1 |
| Q10 numbering | LOCK 11, ERASE 12, ERASE STATUS 13, SIDECAR 14 | 2 |

Still open (small, for the builder to settle with the User):

- **Q-A.** REMOVE in the manager schedules DATA alone (the slot's sectors stay until reinstalled over; FORGET already
  makes them unbootable) **(recommended)**, or SLOT and DATA as two requests over two power-ons, or a request that
  holds two ops.
- **Q-B.** STOP held at power-on leaves a pending request waiting **(recommended, recovery stays plain)**, or STOP also
  cancels it.
