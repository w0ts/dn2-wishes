# Wide machine types in Wishes 2.0: the adoption plan, and the review of `lamp-abi.md`

Status: **decided by the User (section 11) and built: stage A, steps 1 to 3 (section 14), and stage B, steps 4 to 7 (section
15)**; not yet on the DN2. 2026-12-18, branch `claude/mt120` (Multitone 1.2.0 in `third_party/multitone`). The format is Multitone's `spec/envelope.md` 3.1 and `docs/wide-machine-types.md`.

Marks: **[M]** measured this session, **[R]** read in code (file and line), **[I]** inferred, **[E]** estimated.

## 1. The short version

- **No machine that exists today changes its number.** Only new lamp machines take a wide type.
- **The two extra bytes need no new place in a stock object.** They are a field (WTYPE) of the record every sound can
  already have on the +Drive, named by the 14-byte link in the stored sound.
- **In RAM a wide machine is a runtime slot, 64..95,** given at power-on. `sound+0xDE` stays a small positive number,
  so no signed read breaks. The wide byte exists only in stored sounds; LOAD and SAVE translate.
- **"No conversion of old projects" can hold.**
- **The hard part is the order of things at LOAD and SAVE** (section 4), not the size.
- A release that does not know wide types turns such a sound into FM TONE at its first save. So 2.0 should at least
  read and keep them, even if no machine uses one yet.

## 2. Which machines

| machines | type today | 2.0 |
|---|---|---|
| stock | 0..4 | as is |
| MACHINEDRUM (the md lamp) | 5 | as is |
| samplers, MNM, BOUNCE, FM+ | 6..20 | as is |
| RIFT's engines (rift lamps) | 36..44, 47 | as is |
| ANALOG2, DRONE, SOPHIE, TB303, PLAITS, DRUM, JUNO | 51..57 | as is |
| TRX-SD | 58 (for good: `engines/machines.py` GENIE_TYPES) | as is |
| **a new machine in a lamp, ours or another author's** | none | **wide: the lamp's number : the genie's id** |
| a new machine built into the base | a free number of 59..62 | narrow while they last |

Lamps get registry numbers 0x2000.. in Multitone's `registry/lamps.txt`. Ours are registered (section 11), although their
present genies keep narrow numbers: a later genie in them needs the owner number.

**Only genies on the RIFT walk's contract can be wide at first.** The walk picks a genie by the slot's type through a
table (`rift/walk.py` FIRST, N, `gtab_label`), which a runtime slot can extend. A genie on PERC's dispatch (TRX-SD's
way) is bound to a machine index fixed when the base is built (`perc/program.py:44` GENIE_VOICES).

## 3. Where the two bytes are stored

**A sound.** Stored: 359 B. Byte 244 is the type; 245 (filter type) and 246 are taken. The record's link is in the
"lane", stored bytes 36, 44, .. 84 (14 B; `wish.h` WL_STORED). The record (488 B at most) is a cell on the +Drive,
found by the link's hash (`store.c` CELL0 0x5D8000, 92,160 cells). WTYPE is 6 B in it plus a section header.

| object | where its sounds' WTYPE is | evidence |
|---|---|---|
| preset, pool sound | its own record | the lane: stock's saver writes zeros there [M, below]; nothing else of the sound changes |
| kit | its 16 stored sounds, each with its own link | `wishes-record.md`: each goes through 0x400DD34E / 0x400DD80A |
| pattern, song | nothing to store: no machine type of their own; a sound lock names a pool sound | [I]: to be checked in step 1 |
| project settings | WUSES, the list of wide types used, in the stamp | stored 542..1,023 is zeroed by the saver 0x400DF6DE and never read by the loader 0x400DF050 (`wishes-record.md`); our link is there already |

**Measured [M]** with stock's own loader and saver in the ColdFire emulator (a Wishes sound with a valid link; type
bytes 0x00, 0x04, 0x33, 0x3F, 0x80, 0x81, 0xBF, 0xC0, 0xC1, 0xFE, 0xFF; no fault):

| the stored byte | stock 1.12: live, saved | this 2.0 build: live, saved | link after the save |
|---|---|---|---|
| 0x80..0xFE (each one tried) | 0, 0 | 0, 0 | stock: zeroed. 2.0: kept, byte for byte |
| 0xFF | 0xFF, 0xFF | 0xFF, 0xFF | the same |
| 0x33 (ANALOG 2) | 0, 0 | 0x33, 0x33 | the same |

No other stored byte differed from a type 0 sound's round trip.

## 4. LOAD, SAVE and machine changes

What the code does now, and what that means:

1. **The type is not known when the sound loads.** `wish_load` gets the link; the record is usually read later by the
   UI loop (`table.c` load_held: W_WANT; `store.c` resolve_one, up to 4 cells a pass). So a wide sound first loads on
   the **unknown machine, type 50** (JUNO's retired number: every table has its row, its name is "?", the DSP's lookup
   gives it the silent slot; this plan first said a new slot, 96): silent, "?". When its record arrives (`store.c` fill, every live sound with that hash)
   the slot becomes the machine's. With the hash in RAM it resolves at once.
2. **Stock's bound test runs after our load hook** (hook 0x400DD3E6, test at 0x400DD41C): it would write 0 over our
   slot. The type must be written after it: one more site. Do **not** raise the bound (`hooks.S` WR_LOAD_BOUND): a
   stored narrow 64..95 must stay FM TONE.
3. **Stock writes stored byte 244 after our save hook** (hook 0x400DD888, write at 0x400DD8B2: `156b 00de 00f4` [M]).
   A second save hook there writes the wide byte. Multitone's stage 1 patches the same instruction in its own stock;
   that is another firmware image, so no clash.
4. **A save that finds the table's lock taken cannot edit a record** (`table.c` save_busy; it counts `wish_save_lost`).
   So WTYPE is put in the record **when the machine is chosen**, and the save only checks it.
5. **The machine setter** (0x4004CC08, type written at 0x4004CC94) and TRK + CLEAR (0x400E7EB0) are the places where a
   sound changes machine. To a wide machine: write WTYPE. To a narrow one: remove it. The "tied" rule is not
   implemented: `wish_tlv_drop_machine` (`tlv.c:122`) has no caller and handles version 1 records only.
   **An INIT keeps the machine** (2026-12-18, `csrc/wishes/init.c`): stock passes the sound's own type back in. The sound's
   record goes, so with the lamp not in, the only place that says which machine it is would go too: `wish_wide_waits` reads
   it first and `wish_wide_keep` puts it back. With the lamp in, the next UI pass writes it from the slot. CLEAR of a kit or
   a pattern gives each sound stock's default machine, and nothing of the lamp's stays. Not kept: the machine's number, when
   the INIT comes before the sound's record was read from the +Drive, or when the record is not there; then only the byte
   (the owner's upper half) stays. Checked: `test/test_wishes_init_c.py`, `scripts/emu_clears.py --part wide`.
6. **A wide byte whose WTYPE is lost** must be saved back as it came. The entry's spare byte (`wish.h` struct wish,
   `pad`) can hold it. With no link at all the sound needs an entry with an empty record, which `table.c` drops today.
7. **How a late type reaches the voices** (measured, section 14): each voice has its own copy of the sound from 0xDE on,
   and the frame sends the voice's. A note copies the sound again only into a voice that had another sound, so a voice the
   track already had keeps the old type for good. Stage B calls stock's 0x4002591e(sound, track) after it writes the type:
   the track's voices take it at once. The setter cannot be used: it resets the sound's values.

## 5. The runtime slots

- **Why 64..95:** every stored narrow type is 0..62, so a slot can never be confused with one; 63 stays unused; an
  unresolved one is on 50 (section 4). Positive in a signed byte. 32 slots; the library holds 64 units (`loader.py:228`), the pool 32 at once.
- **Who gets one:** the wide machines of the accepted lamps, in LAMP ORDER, at power-on. One past 32 is refused alone,
  as a genie that finds no room is today.
- **The alternative, slots 59..62,** needs no table growth but gives 4 machines and spends our last free numbers.

What must grow or move:

| what | today | needed |
|---|---|---|
| DSP machine lookup (`dsp.py:444`) | 63 words, exactly up to the sample voices' state at 0x2DEF00 | 96 words + the guard word = 388 B at a new address (one constant at sw 0x1C2958). The memory map's keeper allots it. The base key changes |
| the walk's genie table (`rift/walk.py`) | 12 entries of 6 B; the walk is 772 B of its 1,024 | 32 more entries and the second range: **1,006 B** assembled [M], and 128 B of zeros must follow (`L2_TAIL`): 1,134 B, **110 B more than its span**, and MNM_SCRATCH_L2 follows it |
| MACHINE SEL's name and attribute rows (`coldfire.py` MCHUNK, "one run from 5") | 272 B free in the chunk [M] | 34 rows of 16 B = 544 B: **does not fit**, the rows move to the C chunk |
| class 3 descriptions (`lamps.c:107`) | 16, RIFT uses 10 | 42, and the pool: RIFT's 10 take 4,168 B (417 B each, 856 B at most [M]), so 32 more need 13.3 KB as those, 27.4 KB at most |

## 6. Every place that uses the type byte

**A. Breaks or lies if a slot reaches it unchanged (must change)**

| place | today |
|---|---|
| `csrc/wishes/hooks.S`, `table.c` | section 4 |
| `waverider/coldfire.py` slot_shim, canon_valid, the getMachineType shim (300, 323, 337, 349, 438), rows (1288) | `5..TYPES_LAST` is ours; past it stock code gets the raw number. One constant means three things (our range, the LOAD bound, the rows): split it first |
| `waverider/pages.py` 1011, 1287..1302, 1360, 1462; `csrc/waverider/page.c:91` | the same range; WR_KINDS tables one row a type |
| `csrc/msel/mgenie.c:103` mg_dead, `lmiss.c:217` | types 0..63, two 32-bit masks |
| `csrc/msel/mgenie.c` mg_field / mg_missing (WT_GENIE) | holds the type in one byte: a slot number would be saved in a record. Store 0 and compare the WTYPE |
| `csrc/msel/mlamp.c`, `msel.py` mgenie3_c | lamp and place tables are built with the firmware: wide slots need them filled at power-on |
| `csrc/sampler/lamps.c:365`, 402, 422..472; `lampdesc.py:307`; `lamp.py:327` | a description's type must be in a fixed mask, 63 at most |
| `csrc/wishes/stampw.c:63` | counts every type under 0x80 into USES: slots 64..95 must go to WUSES instead (a kept wide sound's 50 is left out already) |
| `csrc/slides/slide.c:386` | velocity only for 5..SL_TYPES_LAST. (2026-12-19: raising that limit to the wide types overwrote their knob on record 235, frame slot 62, with the note's velocity; now `SL_VEL_TYPE`, dnfw.slides `vel_types`: only the types whose voice host reads it) |
| `csrc/presets/engfilt.c` eng_match | stock's index holds the stored byte sign-extended (0x4012E3CC, 0x4012E436 [R]): a wide one is -128..-2, "none" is -1. The preset is hidden as soon as an engine is ticked. See question 5 |
| `waverider/dsp.py` lookup16, `rift/walk.py` | section 5. The lookup is indexed without a mask: a type past its end reads other data |
| `multitone/registry.py:17`, `mtfw.py` types_run | stay 62: slots are never declared |

**B. Correct as they are: they test for exact types, or only for MIDI and "none"** [R]

`modulation/moving.c`, `cascade.c`; `matrix/routes.c`, `routes_pop.c`; `para/*`; `hold/hold.c`; `inserts/ovw_draw.c`;
`sampler/rec.c`, `tune.c`, `slice.c`, `rectrig.c`, `smp_page.c`, `fmt.c`, `link.c` (SAMP); `msel/ampsw.c`;
`load/load.c` (its cost for an unknown type must be checked against the walk's guard); `sampler/lou.c` want_all (a
genie's key is under 0x100). On the DSP: PERC's masks and OURS_RANGE 51..57, the sampler's walk.

**C. Show or send the type**

- STATE (38) `i8 machine type[16]` (`devtest.c:810`), the monitor's `mtype`, PRESET STATE's `u8 machine`
  (`livectl/preset.c:161`), LAMPS STATUS op 3's byte 5, and stock's own messages at 0x400D5BD6 / 0x400D68C2.
- `tools/dn2tools` (`dumpcmd.py`, `sim_monitor.py`), `scripts/presets_sync.py:45`.
- The manager: `library.js:117` already says "a lamp's wide machine"; it cannot name it, since a preset read has no WTYPE.
- Gate scripts: `ship_gate.py:1500` and `emu_mirror.py:177` walk every type to TYPES_LAST; `emu_genie_type.py` PAST.

## 7. Presets and the link protocol

- **Presets on the DN2** need nothing more: the link is in the stored sound, the record on the same +Drive.
- **A preset file** already carries the record as a third entry and sends it with PUT (12). Checked for a wide
  sound's record on the host (`test_wishes_c.py`); its cell then says "version 1" in byte 19, which no code of ours reads
  back [R]. A preset moved by
  Elektron's Transfer or a SysEx dump carries the link only. On another DN2 it is "?" and silent, kept whole, and it
  plays as soon as the record arrives. Matrix routes behave the same way today.
- **Protocol 20:** every reply keeps its length and its bytes; a wide track reads 64..95, or 50. One new read, LAMPS STATUS
  **op 4**: slot -> owner, machine, name. An app that does not know it (overcarpet's Mac app today) shows an unknown
  machine number and nothing else changes. Sending the wide byte instead would read as negative in STATE's `i8`,
  where -1 means "no machine".
- WISHES EDIT (90) and its push (91) carry no machine type.

## 8. Projects that already exist, and other firmwares

| case | what happens |
|---|---|
| a project saved by 1.x or a 2.0 test build, opened in the new 2.0 | nothing changes: every stored type is 0..62. **No conversion is needed, the ruling of 2026-11-18 holds** |
| a project with no wide machine, saved by the new 2.0 | the same bytes as today: no WTYPE, no WUSES |
| a project with a wide machine, opened in Wishes 1.x or a 2.0 test build | that sound is FM TONE with its values. Saved there: type 0 for good; the record and an unused WTYPE stay [M for the byte and the link]. WUSES does not warn: those builds do not read it |
| the same, in stock 1.12 outside Multitone | FM TONE; the save also drops the link [M] |
| the same, in Multitone's stage 1 (stock 1.12) | its guard puts byte 244 back on an untouched save, **but stock zeroed the link**: back in Wishes the sound is wide without WTYPE, "?" and silent (`s1type.c` lines 7..8 [R]). `spec/envelope.md` 3.1 says such a sound "comes back whole": **not so through stage 1** |
| RIFT, DigiRust, Overtone | FM TONE if they only raise stock's bound [I: their sources were not read here]. They adopt on their own |

## 9. Size and time

| | |
|---|---|
| ColdFire code | the kit's `wtype.c` 1,118 B compiled for the DN2's processor [M]. Hooks, slot map, op 4, tables: 2.5..4 KB [E]. Room in the C chunk after stage A: 106,008 B [M] (220,798 B here before counted its initialised data as room) |
| ColdFire RAM | slot map 32 x 8 B, rows 544 B, descriptions ~12 KB [E] |
| DSP | +140 B of table, +192 B of jumps [E] |
| audio interrupt, ColdFire | nothing: the frame takes one byte a track as today |
| DSP per block | one more range test a slot in the walk, a few dozen cycles for 16 slots [E] |
| UI pass | nothing at rest. A wide sound's first load: its map lookup when its record is read, which happens anyway |
| project save | WUSES from the same walk over 2,064 sounds that USES makes now |

## 10. Steps

Each is a commit set of its own on the 2.0 line. Tests are named by their gate step or file.

| # | step | tests |
|---|---|---|
| 1 | **Measure first, no product code:** how a type written after LOAD reaches the voices; that sound locks go through the pool; stock's index sign; the working project's way to the +Drive | emulator scripts only |
| 2 | Split TYPES_LAST into three names (our range, LOAD bound, rows). No byte of the build changes | the build's sha256 equal, `code-fresh` |
| 3 | **Keep:** a wide byte loads on type 50, silent, "?", and is saved back; WTYPE and link untouched; also with the lock taken and with no link | `genietype` (wide bytes added), `wishes`, `lanezero`, `lockcache`, `wishitems`, `test_wishes_c`, `boot`, `rammap` |
| 4 | The slot map, the DSP lookup's move, the walk's table, rows and descriptions | `abi` (new key), `dsp-identity`, `hwrules`, `symbols`, `loader`, the SHARC `stockout` and `rift` parts, `machines`, `engine` |
| 5 | Play: resolve at fill, the setter writes and removes WTYPE, MACHINE SEL, the missing-lamp dialog, the page | `mgsel`, `lmiss`, `msel`, `pvlamp`, `louisr`, `fuzz`, with a test lamp that has one wide machine |
| 6 | WUSES in the stamp and the checks (`mt_wide_compatible`) | `test_stampw_c`, `test_mtboot_c`, `test_slotchk_c`, `slotchk`, `wsguard`; the kit's `test_wide.py` |
| 7 | Protocol 20, op 4, the ENGINE filter, presets, the manager's names, `dn2tools` | `link16`, `lists`, `test_lampgen_c`, `test_web_manager_tabs`; overcarpet's author told before the merge |
| 8 | One build; crash tests, then the DN2: a wide machine saved, power cycled, opened in 1.1.1 and back | rule 2, then the User's DN2 |

Steps 2 and 3 alone make 2.0 safe for projects made later. Steps 4 to 7 are needed only when a wide machine ships.

## 11. Decisions (the User, 2026-12-18)

1. **Everything goes into 2.0**: load, save, play, list, protocol (steps 1..7). In two stages: A = steps 1..3, done; B = the rest.
2. Only new lamp machines are wide.
3. **32 installed at once**; the lamps are rebuilt once more.
4. A project whose lamp is missing loads, and today's missing-lamp dialog names the machine; no extra question. Wishes tells
   the check that it runs every lamp machine; `spec/data-rule.md` 5.1 should allow that.
5. The preset ENGINE filter gets one row, LAMPS, from the byte alone.
6. Our lamps' numbers are registered now, in one block: 0x2000 `wishes`, 0x2001 `dn2mk2`, 0x2002 `md`, 0x2003 `wish-ins`,
   0x2004 `wish-fx` (`registry/lamps.txt`).

1 and 3 are the User's answers; 2, 4, 5 and 6 are the plan's defaults, shown to the User and not objected to.

## 12. Review of Multitone's `docs/lamp-abi.md` from the Wishes side

What is right: imports instead of addresses, refusing a genie alone, append-only services, machines first. What it
would miss or break against the base key and lamp ABI 0.14:

1. **The import is a new relocation kind.** A relocation today is an offset in the unit's code, a dispatch table's
   address, or (bit 31) a data area with its number in bits 28..29 (`plugins.md` 3.1, 10.9). Bit 30 is free [R], but use it only
   without bit 31: with bit 31 set today's loaders ignore it (`reloc.py:248`, `lamps.c:261`) instead of refusing. The
   spec must fix the bit, the field (the low 24 bits of a 48-bit jump, as for code) and the check on the host.
2. **Not every import is a jump.** Genies also use base data: the slot buffers, STRIKES and STOLEN, the walk's T_WORD,
   FRESH_WORD and RET_WORD, the frame header. Those need data imports, or must arrive in registers.
3. **Say what today's key protects.** `BSID` covers PERC's spans and the insert pass because units use their addresses,
   C words and register habits. Each of those must become a numbered import with its registers and delay slots written
   down, or stay forbidden to a format 2 lamp.
4. **The eight services of ABI 0.14 are not a voice ABI.** They are `none`, `exp2`, `fz_peak`, `recip`, `sine`,
   `ins_auto_pre`, `ins_auto_post`, `tp_sat`: for inserts and effects. ABI v1 for machines needs its own list. Number
   it from zero, apart from ours.
5. **The contract in 3.3 is not yet what the walk does.** The walk passes no parameter block: the genie reads its
   records from the frame. It has no `init` or `off` entry: FRESH_WORD says that the type changed. The genie returns
   through RET_WORD and may use only the registers the guard's body may use. Write down one or change the other.
6. **PERC genies do not fit it, to answer question 2:** MD, MNM and our seven engines render a 44.1 kHz stream that
   PERC resamples and scales, and share PERC's C words and table memory. They stay Wishes-only under the base key. The
   32-sample, 48 kHz buffer is right for RIFT-style genies.
7. **So "the same `md` lamp in RIFT" (4, step 3) cannot be the proof.** Use one of RIFT's engines, or a small new lamp.
8. **The freeze (question 2):** yes, the freeze can take an import list instead of fixed addresses, and that is better
   for us: the base could move code without a new key. Until then format 1 and the key must stay side by side, and the
   loader must refuse a format 2 lamp that has any absolute address outside its imports and areas.
9. **The type field is one byte** in descriptions of class 2 and 3, in the duplicate-machine check, in the unit's genie
   word and in LAMPS STATUS op 3. Format 2 needs (lamp number, 9-bit genie id) there, and op 4 of section 7.
10. **Header room:** the format 1 header has 8 free bytes, 56..63 [R]: lamp number u16, ABI major u16, minimum minor u16
    fit. Neither CRC covers them (`lamps.c:509`: the header's is over 0..51, the file's over 64..end), so format 2 must move or extend one.
11. **Who may carry a narrow number?** TRX-SD 58 and RIFT's 36..47 are types of one registry line. The lamp file must
    say "this genie is narrow type N", and a host must accept it only from the lamp that owns N.
12. **Class 3 descriptions name stock record numbers** of 1.12 (WaveTone's 238..262, FM Tone's 208..211 and 227..237),
    and the FM Tone ones need a shim in the host. That is an import of the ColdFire side: give it a version too.
13. **The host's duties are longer than 3.3 says:** placing areas (L1, L2, DDR, shared keys, 4 KB alignment), clearing
    them, the cache steps after a copy, the order "relocate, clear, patch, LIVE", and POOL FULL. Two hosts that differ
    in pool size will refuse different lamps: the header should state a lamp's needs so the manager can say so before
    an install.
14. **Cost:** the guard needs one worst-case number a genie, with its measuring conditions. The walk uses one floor for
    all (30,000). Kind 6 is specified but nothing reads it [I].
15. **Libraries:** the header lists libs, but no lamp provides one, and a lamp that names one is refused. Leave libs out
    of v1.
16. **Version words:** ours is "0.14", private, and changes with any base. Call the public one something else.
17. **Trust:** a lamp is code with full access to the DSP. CRCs find damage, not intent. With more hosts the manager
    should show the publisher of `lamps.txt` and refuse a lamp id whose number is someone else's.
18. **Stage 1's guard:** section 8 here: correct the sentence in `spec/envelope.md` 3.1, or let stage 1 put back the
    14 link bytes together with the type. The second needs a stage 1 change and its own gate.

## 13. Not verified

- The DN2 itself: every measurement here is from the emulator.
- Sound locks and pool sounds on the note's path; patterns and songs holding no type of their own [I].
- The working project's way to the +Drive: checked only as stock's kit saver and loader (section 14).
- How RIFT, DigiRust and Overtone load a wide byte.
- The estimates of section 9 marked [E].

## 14. Stage A: what was measured and what was built

**Measured [M]** (emulator, the build before, track 2, the type byte written into the live sound with nothing else):

| after the write | the track's voices | the frame's machine word |
|---|---|---|
| nothing more | the old type | the old type |
| the next notes | each voice the note takes from another sound: the new type; a voice the track already had: the old type, still after 20 notes | the voice's |
| stock's 0x4002591e(sound, track) | the new type in all the track's voices, at once | the new type |
| stock's 0x40025b52(track), then notes | the new type in every voice, as each is played | the voice's |

Stock's kit sync (0x40025af4) ends by giving every voice a default sound (0x40025444): after a kit LOAD the voices get
the sounds' types from the notes, through 0x4002549c.

**Built.** `csrc/wishes/types.S` (the two sites where stock writes the machine's byte: 0x400DD426, 0x400DD8B2), `table.c`,
`wish.h` (WT_UNKNOWN, WISH_WIDE), `store.c`, `stampw.c`, `csrc/msel/lmiss.c`:

- a stored byte 0x80..0xFE loads as type 50; the byte is in the table entry's spare byte, so copies of the sound, kits and
  undo carry it; an entry without a record stays for such a sound;
- SAVE puts the byte back while the sound is on 50, also with the table's lock taken and with the load still queued;
- another machine chosen on the sound saves as that machine; its WTYPE leaves the record when that sound is next edited;
- the missing-lamp dialog says "LAMP 8193:5", "FIRMWARE 7:2", or "MACHINE ?" when the record has no WTYPE;
- WUSES came with stage B, and so did the table's room for a full project (section 15).

**Checks:** the gate step `widetype` (`scripts/emu_widetype.py`), `mirror` and `lmiss` with wide sounds added,
`test/test_wishes_c.py`, `test/test_wishes.py`, `test/test_stampw_c.py`.

## 15. Stage B: wide machines play (2026-12-18)

**The lamp file.** A wide unit's genie word is `0x80000000 | owner << 9 | machine`; its description is class 4: class 3's bytes, then
that word. `lampdesc.wide_entries` makes both from RIFT's unit and description. The unit is built for slot 64;
`csrc/sampler/lamps.c` writes its one jump again for the slot it gives, checked as `lamp.py` checks it. A 33rd machine is refused
alone (why 8, "no slot left").

**Runtime slots 64..95** are given at power-on in the order the lamps are read. They are never stored. Type 63 stays unused.

| part | what it does |
|---|---|
| DSP | the machine lookup is 96 words (dsp-room-2026-12-17.md 12); 64..95 go to PERC's slot, whose RIFT walk has an entry for each; a slot without a live unit is silent |
| LOAD | the sound is on its slot at once when its record is in RAM (`wide.c` wish_wide_now), else on 50 until the record is read; then the UI pass puts it on its slot and gives stock's voices the type (0x4002591e), 64 sounds a pass |
| SAVE | the wide byte and WTYPE, never the slot's number. One track of the playing kit a UI pass gets its WTYPE before any save |
| MACHINE SEL | one lamp more, OTHER (LAMPS until 2026-12-20), the last, shown only when a wide machine is in; names, icon, page and knobs from the description |
| missing lamp | the dialog names the machine from the names kept in the sound, else "LAMP 8193:5" |
| preset filter | one row, LAMPS, after the engines: every sound with a wide byte |
| project stamp | WUSES lists the wide machines the kits use. Another firmware's machine asks before the project opens; a lamp's never does (decision 4) |
| link | LIVE STATUS protocol 20; LAMPS STATUS op 4: slot, owner, machine, name, 8 a reply (plugins.md 3.5) |

**When a number cannot be kept.** The table always has room for the project's 2,467 objects (docs/design/system/wishes-record.md), so a
full table costs a clipboard or undo copy its record, never a sound of the project. A record too full for WTYPE gives up the
genie's display names first. What is left (a record not read from the +Drive yet, or one another task is changing) saves type
50 and says "MACHINE NOT SAVED" on the screen.

**Cost, ColdFire [M]** (instructions, the merged base against this stage; `emu_cpu_ab.py` on stock's snapshot and the widetype
bench):

| | before | now, no wide machine in | now, three wide machines in |
|---|---|---|---|
| the audio interrupt, stopped, playing, 16 notes | the same count | +0 | not measured: nothing in it looks at a slot |
| a note's copy of the sound | 822 | 822 | 825 for a wide sound |
| a UI pass (wish_poll) | 45 | 61 | 92; 540 to 550 when a track's record is checked after a change |
| LOAD of a sound | 5,028 | 5,028 | 5,879 for a wide sound |
| SAVE of a sound | 2,262 | 2,293 | 3,065 for a wide sound |

The pass that gives the slots after power-on or a project's load: 2,871, once for every 64 sounds.

**Cost, DSP [M]** (`scripts/sharc_cost.py`, the counted cost of dsp-cost.md, the merged base against this stage): all 81
machines and stock's five cost the same, steady, on a note and at their start. The loop around the voices costs 0 or 3 more a block (10,043 to
10,046 of the block's 666,667). RIFT's walk makes two compares more for a track on type 48 or above. `stockout`: stock's
machines are bit-identical.

**"In use" for the RIFT walk's types (fixed here).** The loader keeps a unit while a voice sounds it. For a machine it read
PERC's count of quiet blocks, which PERC keeps only for the types it plays itself: for RIFT's types and the wide slots it was
the number the slot's last machine left. So an UNLOAD could go through while the voice sounded (its tail cut, then silence), or be
refused for a silent voice. Found by the loader's case `wide`; the RIFT genie had it before. Now these types are in use while the
slot's last block has a sample at -96 dB or over, as the filters (`ldserve x_inuse`, `lou.walk_in_use`). Nothing more runs a block.
`ldr2` is 3,810 B of the 3,812 it may have: the next addition to it needs room first.

**Lamp owner 0x3F7F** is the tests' (`registry/lamps.txt`, `tools/dn2lamps.py pack-widetest`), never published.

**Checks:** gate steps `widetype` (lamps in, kits, voices, WUSES, a picked machine), `widesel` (MACHINE SEL, page, knobs), `link16`
(the lamp through `lamps.c`, op 4), `loader-wide` (two copies loaded, played, refused while in use, unloaded), `sharc:rift`
(slots 64 and 95 against the model; in the gate since this stage), `stockout`; `recall`, `recall-wide` and `recall-new` (an Overbridge
Total Recall: [recall-records.md](../system/recall-records.md), "Wide machines"); host tests `test_wishes_c`, `test_stampw_c`,
`test_lampdesc3`, `test_lampgen_c`, `test_dsp_claims`, `test_genie_type`, `test_mlamp`.
