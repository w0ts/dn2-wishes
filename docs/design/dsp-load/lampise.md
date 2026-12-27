# Lampise: digikit machine modules as Wishes lamp genies (build time)

Status: **design + first build, branch `claude/lampise`** (from `claude/tabroom` 242daa7b), 2026-12-20. The User: "could we
make a digikit adapter to lampise digikit?", then "just do them all"; the order agreed: PD end to end, then ANALOG, BD,
PLUCK; TERRAIN waits for wider pages (asked of the wishes session: 5 pages / 40 knobs and the FM Tone slot shim).

Marks: **[M]** read or measured this session, **[S]** proposed, **[?]** not checked yet.

## 1. What digikit gives (ElekLabs/digikit 40e1f995add1, AGPL-3.0) [M]

- A machine module: `module.toml`, ColdFire C (`src/module.c`: builder calls `dk_machine_add`, `dk_machine_add_page`,
  `dk_machine_page_add_param(page, long, short, default)`), DSP assembly (`src/dsp/*.s`, selas syntax).
- The DSP contract (`sdk/include/dk/machines/gen/machine.h`, `sdk/dsp/contract/dk_machine.inc`, `sdk/dsp/REGISTERS.md`):
  - `dk_machine_desc` (8 words; older modules carry 10: max cycles a block and at note-on): magic, contract (v1, | STEREO,
    | GATE), n_params (`DK_MAX_PARAMS` 8), voices, state_bytes, state_clear_bytes, max_call_depth, stack_bytes.
  - entries `_<id>_note_on` and `_<id>_render`: R4 = the voice's state, R8 = `dk_voice_in`, R12 = the parameter words;
    entered with I12 = entry, I13 = return; return `JUMP (M13, I13)`, R0 = 0 or a fault. digikit's own adapter pins
    M13 = 0 (dsp-voice-dn2.s).
  - `dk_voice_in`: pitch (semitones << 8, note 60 = 60 << 8), velocity (0..127 << 8), block (since note-on, 0 on its
    block), out (32 floats), track, out_r (stereo), gate (DN2: always 1).
  - registers: clobber R0-R15, I0-I5, I12, M1-M4, B3, MR, PX, ASTAT, STKY, LCNTR, USTAT1-4, PX1, PX2, BFF*; keep
    I6, I8-I11, I14, I15, M0, M8-M12, M14, M15, B0-B2, B4-B6, B8-B15, L0-L5, L8-L15, S0-S15, MODE1, MODE2; I7 the stack;
    never written: B7, L6, L7, M5-M7, M13, IMASK, IMASKP, IRPTL, MMASK, TPERIOD, TCOUNT, FLAGS.
- Shared DSP helpers a module may CALL (`runtime/platform/dsp-voice/src/dsp/dsp-voice-dn2.s`: `_dv_exp2` ...) and
  macros (`sdk/dsp/osc/oscillator.inc`: `DK_SINE_POLY_STEP`).

## 2. Where a lampised machine runs in Wishes [M]

A **wide machine** (docs/design/dsp-load/wide-types-adoption.md), as the `widetest` lamp's WIDE1 / WIDE2: the RIFT walk
(`dnfw.rift.walk`) calls the wide slot's entry of `wr_rift_gtab` under our frame guard; the loader patches that entry to
the unit (`loader.wide_lamp_record`, `lamp.wide_patch`); the page is a class 4 description (`lampdesc.pack_wide`) the base
draws; the machine's number is (the lamp's registry number : the genie's machine id). Nothing in the base, the loader or
the lamp format changes.

The genie contract (walk.py): slot in `T_WORD`, `FRESH_WORD` 1 on a new machine, 32 samples into the slot's buffer
(pointer at `BUFFERS + 4 t`, 0x254A60; floats, written by post-increment: fascia `zeros`), return
`I12 = DM(RET_WORD); JUMP (M14, I12);` (RET_WORD holds the return address - 1, M14 = 1). The guard keeps nothing of its
own across the body but memory words.

## 3. The map, digikit -> Wishes [M unless marked]

| digikit | Wishes |
|---|---|
| `pitch` | the frame copy's header word 2 + 2 t (the trig's note << 8 \| fine: `fascia.program NOTE_OFFSET`): the same format |
| `velocity` | header word 52 + 2 t (velocity << 8: `VEL_OFFSET`): the same format |
| note-on | the trig word (0x25C4AC) bit 16 + t, or FRESH_WORD |
| `gate` | 1 (digikit's DN2 value); [S] later: the note-off word 0x25C4B0 bit t |
| `block` | a word of the shim's own in the voice's state (0 on the note-on block, +1 a block) |
| `out` | the slot's buffer pointer (BUFFERS + 4 t) |
| `out_r` | none: a stereo module (contract \| DK_MACHINE_STEREO) is refused for now [S] |
| `track` | t |
| parameter word i | the frame record of knob i (168 + 2 record-slot + 146 t, the raw word, value << 8: digikit's unit * 256) |
| state (state_bytes a voice) | area 0: L2, PERVOICE, FALLBACK to DDR (as the RIFT genies) |
| `.PKBSS` lines (PLUCK) | [S] an area of their own, DDR, PERVOICE or shared, NOZERO when the module writes before it reads |
| knobs (module.c builder calls) | a class 4 description: label (4 characters), default, record (WaveTone's 238..262 first) |
| `DK_P_ENUM` | a choice knob [S] (no module of the first four uses one) |

## 4. The shim and the rewrites [M: built for PD, ANALOG, BD, PLUCK, 2026-12-20]

`dnfw.lampise` (dkmodule reads, asm rewrites and wraps, resolve assembles, pack makes the record and the lamp). The unit is
one text: the shim, then the module's code, then the dsp-voice helpers it calls (vendored, `_dv_exp2` alone).

The shim (asm.shim, plain assembly text, its entry the code's first instruction):

0. A module with data words (PLUCK's `_pk_rng`, its noise seed shared by all voices): on the unit's first run, area 1
   (zero at load) gets their load-time values and its flag word is set: digikit's loader writes them at load.
1. t = T_WORD; the voice = area 0 + t × stride (stride = the module's state, then 16 words of ours: `dk_voice_in`, 8
   parameter words, the block counter; a power of two up to 4 KB, else a multiple of 4 KB: 128 B for PD, ANALOG and
   BD, 20,480 B for PLUCK, whose 16 KB delay line is in its state). t × stride by shifts and adds (no multiply).
2. FRESH: zero what the note path does not (2.1: the state past `state_clear_bytes`, and the shim's words; before, the
   whole voice, 20 KB for PLUCK), then the note path. Else the trig bit 16 + t: the note path; else straight to the
   block. Zeroing: unrolled up to 8 words, else a counted loop of 4 stores a pass (1.5 instructions a word).
3. The note path (digikit's adapter): zero `state_clear_bytes`, block = 0, build the input, enter `note_on` with
   R4 state, R8 `dk_voice_in`, R12 the parameters, I13 = its return address - 1.
   **PLUCK's lazy line (2.1, `dnfw.lampise.lazy`)**: its note path zeroes nothing. Read in pluck.s (its sha256 pinned in
   the plan): note_on writes every row word it or render reads, and fills the line's last N0 + 1 samples (S = 4095 - N0
   on); render writes 0 .. w - 1 since the note. A block reads x' = w + 4095 - N and the 32 samples after it; only
   samples in U = [w, S - 1] can be unwritten by this note, and only when N > N0 + w (the pitch went down). A hook after
   `_pk_run` (N of the block known) zeroes the reads that fall in U, 33 samples at most and none at a steady pitch; the
   shim's word `lz` holds S (set after note_on) and goes 0 once w + 32 >= S. Every read is then of a word this note
   wrote or zeroed, as after the adapter's clear.
4. The block: build the input again, enter `render` the same way; then block += 1 and `I12 = DM(RET_WORD); JUMP (M14,
   I12)` back to the walk.
5. The input: pitch = the frame's note half (note << 8 | fine), velocity = vel << 8, block, out = the slot's buffer,
   track = t, out_r = 0, gate = 1; parameter k = the record's frame half (knob << 8: digikit's scale, no rescaling).

No register is saved: PERC's entry saves R0-R15, I0-I5, I12, M0-M4 and I6 and restores them at its exit; between the genie
and that exit the walk (rift.asm) uses no M1-M4 and no hardware loop [M]. digikit keeps the M5-M7, M13-M15 constants and
the L registers our code relies on.

The module's text, rewritten (each refused when it does not fit, with the reason):

- `#include` expanded from the vendored SDK; `#define`s expanded here (object-like by word, function-like one statement a
  line), any other `#` line refused: m3._selas labels every instruction line, which must never fall inside a macro;
- its sections: the program kept, the data (the descriptor) dropped; each file's sections its own;
- the symbols' stem from the module's `.GLOBAL _<stem>_render` / `_<stem>_note_on` (ANALOG's is `va`, PLUCK's `pk`); its
  descriptor's names from dk_machine.inc and the module's own `#define`s;
- its data words (`.VAR name = number;` beside the descriptor) at area 1's addresses; any other data line refused;
- every label prefixed (`lp_<machine>_`); `label: instruction` split onto two lines; two statements on a line (PLUCK's
  `DM(1, I3) = R0;    R0 = 0;`) split too: m3._selas labels a line as one instruction;
- every `JUMP label` / `IF cc JUMP label` / `CALL label` in the near form (`(PC, n); // -> label.`), resolved from
  selas's layout until it settles; the DO loop's end label needs nothing (selas writes it PC-relative);
- its returns `JUMP (M13, I13)` as `JUMP (M14, I13)` (I13 = return - 1); any other use of M13 refused;
- `DM(0, Ii) = F3;` ... `MODIFY(Ii, 4);` folded into `DM(Ii, M6) = F3;` ... (±4 bytes only; the last `DM(0, Ii)` access
  before it, with straight-line code between that never names Ii, Bi or Li: BD's is 9 instructions back; a label on the
  MODIFY only when it is a DO loop's end, moved onto the instruction before it): our code never assembles a MODIFY (the bench's
  selas reads `Ii = MODIFY (Ii, M6) (NW)` as a symbol named MODIFY, and selas once wrote MODIFY in a pre-SHARC+ layout,
  docs/guides/tools/selas-encoding.md); digikit's immediate counts bytes (its selas-pitfalls.md);
- the shim's halfword read branches around its shift (`IF EQ JUMP`), as rift.perc.program does: the runner refuses a
  conditional shift by an immediate.

The record (pack.record): a wide machine's, as loader.wide_lamp_record makes one: code linked after the build's last unit,
the walk's wide entry patched (lamp.wide_patch), relocations = the two return addresses (`I13 = ...`), the areas'
references (the shim's and the data words': a module literal of its own inside the areas' link window is refused, a tiny
negative float could fall there) and the patch's JUMP, last. Area 0: L2, per voice, fallback (PLUCK: 16 × 20 KB). Area 1
(data words, then the flag): L2, once, zero at load, fallback. The page: class 4 under the test owner 0x3F7F,
machines from 400; knobs on WaveTone's full-range records 241, 253..258, 260 (0..127 = the word's top byte).

## 5. Checks [M: PD, ANALOG, BD, PLUCK pass all, 2026-12-20]

- `test/test_lampise.py` (anywhere): the reader, the descriptor (8 and 10 words), refusals, the macro expansion, every
  rewrite, the layout, the knob map, the resolver's literals settling.
- `scripts/lampise_check.py` (the bench container on sandbox, `scripts/sandbox_bench.sh`), a module passes when:
  1. the unit assembles through m3._selas with its checks, and digikit's decoder walks it on selas's boundaries with no
     unknown form;
  2. at its lamp place in stock 1.12's DSP image it breaks no hardware rule (gate_hwrules_units' way): PD's DO loop is
     fine;
  3. its lamp packs, and lamps.c's model (lamp.library) takes it: one genie accepted, a wide slot taken and described;
  4. digikit's own code, untouched (its branches linked absolute, its MODIFY as digikit's selas writes it, called as
     digikit's adapter calls it) and the lamp unit (through the walk's contract, from a frame) give the same 32 floats every
     block, bit for bit, slots 0 and 5, four cases (defaults; knobs moving every block; all up with retriggers; a low
     note at zero), 24 blocks each; and at least half the cases sound (peak > 1e-4), so it is not silence against silence.
     2.1 (2026-12-26) adds: the voice NaN in every word before its first note (what is read unwritten shows); the
     defaults over 130 blocks (PLUCK's line is first read some 128 blocks on); a retrigger on a string that has filled its
     line, the pitch then falling to note 0 (200 blocks: PLUCK reads further back than the new note wrote); and 16 notes
     struck in one block, every slot's voice after the other as the walk calls them, each against digikit's code on its
     own state, 130 blocks (the frame's trig word keeps slot 15's note in its low half).

Results (2026-12-20, one bench run of all four: 32 of 32 run cases bit for bit, container peak 118 MB):

| module | unit instructions / code | lamp file | sounding cases | instructions a note block: unit / digikit's own |
|---|---|---|---|---|
| fadedlimes/pd | 500 / 2,264 B | 2,532 B | 8 / 8 | 4,597 / 4,330 |
| fadedlimes/analog | 441 / 2,060 B | 2,328 B | 8 / 8 | 4,922 / 4,640 |
| fadedlimes/bd | 418 / 1,888 B | 2,156 B | 8 / 8 | 3,783 / 3,498 |
| digikit/pluck | 524 / 2,228 B | 2,524 B | 6 / 8 | up to 22,356 / 8,204 |

The shim costs about 280 instructions a block. PLUCK's note block is heavier on our side because the shim itself clears
its 16.5 KB state (digikit's adapter clears it too, outside the reference's count: the check pokes it), and the first
block of a new machine clears the whole 20 KB voice. PLUCK's note-0 case is silent in 24 blocks in digikit's own code
as well: the line is first read N samples (about 4,090, 128 blocks) after the note.

Not done here: a DN2 round (no install from this branch), the cost the guard learns on the device (digikit's own
module.toml: 5,386 cycles a voice on DN2), the TERRAIN-size pages.

**2.1, PLUCK's lazy line (claude/pluckfast, 2026-12-26)** [M: the bench, all five modules, every case bit for bit with
the voice poisoned; the DN2]:

| | unit instructions, before | after | digikit's own |
|---|---|---|---|
| PLUCK note block, defaults (a new machine's first block) | 18,808 | 5,015 | 4,660 |
| PLUCK note block, knobs moving | 22,352 | 8,559 | 8,204 |
| PLUCK retrigger (note 72) | 16,844 | 2,997 | 2,696 |
| PLUCK note 0 (fills 4,091 samples: note_on's own loops) | 80,688 | 66,897 | 66,540 |
| PLUCK, worst other block of a note's first 130 (the hook clearing as the pitch falls) | | 1,283 | |
| PLUCK, 16 init notes struck in one block / a ringing block of 16 | (16 x 18.8k) | 80,212 / 18,800 | |
| PD / ANALOG / BD / TERRAIN dearest block (a fresh voice zeroing only what the note path does not) | 4,597 / 4,922 / 3,783 / 9,836 | 4,587 / 4,920 / 3,773 / 9,442 | |

On the DN2 (slot 5, main 544d41e5, code CRC ce254617, guard on; BENCH 6 track 3, worktrees/bench-plan bench_plus): with
the new digikit lamp PLUCK plays **16 voices, clean, twice** (x16 D max 508,000 and 474,000; x16 staggered 551,334 and
554,667; idle 308k); with main's lamp, the same slot and kit, 4 (x5 skips, x16 D max 617,334). PLUCK's row in
voices.csv is 16. What still limits it: a low note's note_on fills N + 1 samples (with its mean and comb loops, about 16
instructions a sample: 66.5k at note 0), digikit's own code, which a bit-exact unit cannot spread; 16 low notes at once
would be some 1.07M instructions in one block. At its init note (60) a strike is 4,660 of digikit's own.

## 6. Limits [M]

- Class 3: 32 knobs, 4 pages. Class 4 (wide-40.md): 40 knobs on 5 pages, frame slots 25..64; TERRAIN uses it (section
  7).
- SHOT imports digikit's sample pool service: refused. digikit's TB-303 duplicates ours: not taken.
- A module's link place: after the build's last unit (`loader.pool_room_left`), so the lamp is tied to the base key, as
  every format 1 lamp.

## 7. TERRAIN (terrain-dn2 1722b406929f, AGPL-3.0) [M: bench, 2026-12-20; not on a DN2]

TERRAIN by em: the machine module `em/terreno` 3.3.1 of terrain-dn2 (<https://github.com/ycmdynp9vw-coder/terrain-dn2>),
derived from digikit (its NOTICE, kept in `src/dnfw/lampise/vendor/terrain-dn2/`). Vendored as it is: `module.toml`,
`src/module.c`, `src/dsp/terreno.s`; its graphics pages (`pagine`) are not taken: the lamp's pages are plain knobs.
terrain-dn2 builds on digikit 5f6be832 with a patch (40 parameters a machine; its adapter hands knobs 0..39 = frame
slots 25..64 as the raw halfwords); its `dk_voice_in` and `_dv_exp2` are the same as the vendored 40e1f995's.

What the lampiser added for it (asm.py, dkmodule.py, pack.py, resolve.py; the four digikit modules' units and lamp are
byte for byte what they were):

- **Entry modules** (dkmodule.read_entries): no `[[machine]]`, `entry` + `[[params]]` with ids; words on slots 25 + k,
  pages from the toml. Labels drop dots past four characters (N.HLD -> NHLD); the name MACHINE SEL shows is TERRN
  (pack.NAMES), short TER. Machine 404 under the test owner, lamp id `terrain`.
- **40 parameters**: read as one row from the frame (two halfwords a load). Each word is the knob's record word (the
  record's range: slot 25 0x400..0x7c00, slots 58..61 0..0x7ffe, others 0..0x7f00); where the module's range is narrower
  the shim fixes it (pack.fix_of): BANK 0..0x700 and WAVX / WAVY 0..0x300 are lists of 8 and 4 (word >> 12 / >> 13, the
  names SEL's own choice rule shows: CLSC HARM EDGE CHAO FM FOLD BITS CHEB; SINE TRI SQR SAW); TUNX / TUNY clamp to
  0x400..0x7c00; SDEP NHLD NDEC BASE (58..61) clamp to 0..0x7f00. TUNE (slot 25) is its record's own range.
- **802 data words** (a 801-word sine table and a seed the note writes): an area of the voices' data (area 1) filled once
  from a constants area (area 2, A_CONST, in the lamp) by a copy loop, not 802 stores.
- **`Ii = Ij; MODIFY(Ii, N)`** (N = 184..536 bytes): `M4 = N/4; Ii = Ij; Rd = DM(Ii, M4)`, Rd a register the code after it
  writes before it reads (asm._dead). M4 is the contract's; TERRAIN never names it. (A load into M3 was tried first:
  digikit's runner took it as a pre-modify.)
- **`R0 = R0 + Rx`** written `R0 = Rx + R0` (same sum and flags): selas writes the first as a 16-bit compute 0xc00x whose
  bits are also a Type 2b's first parcel, and digikit's decoder read it as 32 bits after `R1 = 1024`. `R0 = R0 + R0`
  (two lines) becomes `R0 = LSHIFT R0 BY 1` where no condition reads the flags before a later add sets them. Which
  reading the DSP itself takes is not settled: stock 1.11 has 3 such words among the 931 short computes of the code scanned (sw 0x1c0000..0x1d8000); we write none.
- **`Rn = ASHIFT Rx BY k`** (10 lines): selas writes shifter op 0x20; the DSP's own code (102 in stock) has 0x01, with
  0x78 in bits 30:27 when k < 0 (stock 1.11). resolve.fix_ashift_imm sets those bytes after selas; any other form is refused.

Results (2026-12-20, scripts/lampise_check.py em/terreno, sandbox, container peak 122 MB): 7,892 instructions, 44,828 B
of code, hwrules 0 violations, lamp 48,836 B accepted (lamp.py, and lamps.c in test_lampdesc3); 8 of 8 run cases bit for
bit (slots 0 and 5; defaults, knobs moving every block, all knobs up with retriggers, low note knobs zero), all sounding.
Instructions a block: 4,980 ours against 4,673 digikit's own (the 40-word row costs about 300); the first block of a
note 9,289 (the state clear and, on a machine's first block, the 802-word copy). digikit's own module.toml says 6,400
cycles a voice on the DN2; not measured here.

Not done: a DN2 round (pages, sound, CPU), the guard's learned cost, TERRAIN's 60 s self-stop (DK_DONE) heard on the
device.
