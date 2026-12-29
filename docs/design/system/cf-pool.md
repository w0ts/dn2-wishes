# The ColdFire code pool: the cold half and the lamps' modules (2.1.x)

The User, 2026-12-27: "dont we have memory pooling for coldfire too? if not, we need to implement that. we will not be
able to add new lamps and hope they always fit", then "both now", then "it means of course all our lamps must be using
this pool otherwise it makes no sense". Two layers:

- **A, the cold half** (claude/cfcold): Wishes' own UI-task code that belongs to no lamp, linked with the rest of the C
  but placed at `pages.C_COLD_LOAD`, in a CODE chunk of its own. There is no loader and nothing to relocate: one link.
- **B, the lamps' modules** (kind 3 lamp entries, `dnfw.waverider.cflamp`, `csrc/sampler/cfmods.c`): every lamp's
  ColdFire part (its machines' pages, tables and hooks), relocatable, placed into `pages.CF_POOL` by the lamp loader at
  power-on.

This file is the contract between them: where each region is, and how a module finds Wishes' routines.
Tags: [M] measured on claude/cfcold, [R] read in the source, [D] decided here.

## 1. The regions

| region | range | what | writer |
|---|---|---|---|
| resident C chunk | `C_LOAD` 0x46A40000 .. `MOD_RAM` 0x46AF8000 | the hot code (cpage.HOT's pins), every routine the audio interrupt or the sequencer tick runs or can reach, every assembly hook stock jumps into, and their data | the platform loader, once at boot |
| cold half | `C_COLD_LOAD` 0x46800000, `C_COLD_ROOM` 512 KB | cpage.COLD: Wishes' UI-task objects (pages, popups, editors, recall, USB transfer, devtest) | the platform loader, once at boot |
| module pool | `CF_POOL` 0x46880000, `CF_POOL_BYTES` 512 KB | the lamps' kind 3 modules | the lamp loader (cfmods.c), at power-on only |
| kept free for the pool | 0x467B8684 .. 0x46800000 (about 290 KB), 0x46900000 .. 0x46960000 (384 KB) | nothing: the pool may grow here without another move | none |
| MD graphics | `MDUI_LOAD` 0x46960000, 8 KB | data, read by md_page.c | the platform loader |

All of it is cached DDR (ACR0, copyback): the same memory, so a call between regions is an ordinary absolute `jsr`
and costs the same. Every region is declared RAM of ours: `dnfw.mods.waverider.ram()`, which rammap and
`stockram.ours()` read. Stock 1.12 writes none of it [M: stockram's measured map]. Wishes' registry RAM
(0x4670C000..0x47800000) holds all of it. Other members of the registry may use the same RAM, because one firmware
runs at a time.

Figures [M, claude/cfcold on 2.1.0's main]:
- Resident: 435,960 B of image plus 75,984 B of BSS. 241,720 B stay free under `MOD_RAM` (about 9.7 KB before).
- Cold half: 173,892 B of code, 16,232 B of constants, 199,288 B of image plus 32,220 B of BSS. That is 231,508 B of its
  512 KB.

## 2. The cache rule

The audio interrupt runs about 17 KB of code a frame against the 8 KB I-cache. Its code stays resident and pinned
(cpage.HOT), so moving UI code changes none of its fetch addresses. Gate step `isrcold` (scripts/emu_isr_cold.py) fails a
build in which the interrupt or the sequencer tick runs a PC in the cold half (16 tracks of held notes, stopped, playing).

**A module hook that runs in the audio interrupt is the exception.** Its code lies in the pool, which is not pinned. It
costs I-cache fills that only the frame guard sees. Each such hook says so in its lamp's description, and its lamp's
gate measures its frame cost the way a DSP genie's is measured.

## 3. How a module finds Wishes' routines

There are two kinds of module, told apart by the record's base key (cflamp.py, word 28).

**Keyed modules (key = the base's own key): all of Wishes' own lamps.** A lamp built by this repository is built with the
base, against the same C link. It calls Wishes' routines and reads its data **by their linked addresses**: resident ones
and cold ones alike, from the link's symbol table (`cpage.compile_page`'s symbols, `waverider_code.json` layout and
`c_text_symbols`). The base key ties the module to that one link, and another build refuses it whole (W_CF_KEY). No
table and no indirection: a call costs what it costs inside the base. Nothing in a module may assume a region's
address beyond the symbols it was linked against.

**ABI modules (key = 0): a module built apart from the base (a third party's, or one meant to outlive base builds).**
- [D] It reaches the base only through the **export table**, `cf_exports`. This is a resident, constant table:
  - a header word `'CFX1'` and the ABI version (u16 major, u16 minor);
  - then N entries of {u32 id, u32 address}, sorted by id, where id = FNV-1a 32 of the exported name in ASCII.
  - A record of the base (layout `cf_exports`, `cf_exports_n`) tells the lamp loader where it is.
- [D] The module carries an import list (a record version 2 field after the hooks): I entries of {u32 offset of a
  big-endian 32-bit word of the image, u32 id}. The loader writes the export's address into each word before the
  module's hooks are written.
- [D] A missing id, or a major version other than the module's, refuses the module whole (a new reason, W_CF_IMPORT).
  Its hooks stay at their stubs.
- [D] A minor version only adds exports. Removing an export, or changing its arguments or meaning, takes a new major.
- [D] What is exported is a named list in cpage (`CF_EXPORTS`), each entry with its C prototype in
  `csrc/include/cf_abi.h`. Only routines meant for modules go in: drawing (the screen, text, the popups), the knobs and
  keys of a page, the lamp's own sound and kit records, and memcpy / memset.
- [D] Until that list exists, key 0 stays refused (as cflamp.py does today).

**For both kinds:**
- Build: cbuild's flags (`-mcpu=5475 -Os -fno-pic -ffreestanding -fno-builtin -nostdlib`, the same refusals: no FPU
  instruction, no `tas`, no scaled index of 8, no libgcc 64-bit helpers).
- Calling convention: gcc's m68k default. Arguments go on the stack; d0/d1/a0/a1 are scratch; the result is in d0.
- A module's code and constants are never written after the loader's copy and relocation. Its data and BSS are its own.
- A module never patches stock's code. Stock reaches it only through a resident hook word (cfmods.c's table), which
  stays at its stub (returns 0, the feature absent) until a module takes it.

## 4. Who builds what

- claude/cfcold (this file):
  - the regions and their constants (`pages.C_COLD_LOAD`, `C_COLD_ROOM`, `CF_POOL`, `CF_POOL_BYTES`);
  - cbuild's cold half (`HotLayout.cold`), cpage.COLD, the cold CODE chunk and its BSS;
  - the RAM declarations, the code guard and RAM guard over the cold half, and the `isrcold` step.
- LAMPABI12: kind 3 (the record, cfmods.c's loader and hook table, the pool's first-fit placement), each lamp's
  ColdFire part moved into its module, and the export table and import list above when the first key-0 module needs
  them.
- Sizes (main, 2026-12-27): C_COLD was 1 MiB at first. It is 512 KB now, because the cold half uses 231,508 B [M].
  The pool is 512 KB: LAMPABI12 measured about 196 KB of lamp-owned UI code in the link map, and about 20 KB more is
  planned. pages.py derives `CF_POOL` from `C_COLD_ROOM`. The pool can grow into the 384 KB above it, up to the MD
  graphics.
