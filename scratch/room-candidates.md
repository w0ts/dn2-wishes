# Room for the 2 MiB USB upgrade buffer (2026-12-07, claude/room)

Start: main 82d7bde8, 2,097,164 of 2,097,152 bytes (-12): section 3 stored 1,390,156, section 7 stored 554,332.
The buffer counts 101-byte SysEx packets, so the preflight figure moves in steps of 101; the real slack is
`20763 x 101 - declared_size` (the container's declared size). Measured: before 9 B over, after the applied change 199 B under.

Every row was measured by regenerating `src/dnfw/mods/waverider_code.json` (`gen_waverider_code.py`, source date pinned to the
recorded one) and rebuilding on the sandbox with only that change on 82d7bde8, then reading the section 3 sizes and the room line.
Rows marked "est." were not rebuilt: standalone aPLib size of the table, an upper bound on what its removal would give.

| # | Candidate | Unpacked | Stored (measured) | Room line | Proof it is equivalent or dead | Risk | Status |
|---|-----------|----------|-------------------|-----------|--------------------------------|------|--------|
| 1 | `mnm_labels[MNM_N][MNM_J][6]` -> `[5]` (pages.py; labels are 4 characters and a NUL) | -2,048 B | **-208 B** (1,390,156 -> 1,389,948) | +190 | Columns 4 and 5 of all 56 x 24 rows are zero in the built image (measured on the sec3 dump); every reader takes a row as a `const char *` (page.c:1206, md_page.c:669 and 705, fmt.c:231 reads [0], [1]); the generator now raises if a label is longer than 4 | lowest: data width only, a guard in the generator | APPLIED |
| 2 | `FXS_ICON` as `u16` low bits + `FXS_ICON_TOP` mask for row 16 (gen_fxs_icons.py, fxs.c) | -4,096 B | -80 B (1,390,076) | +89 | Values are 17 bits (max 0x1c040); row 16 is lit in 28 of 2,176 columns, all kept in the mask; only fxs_draw reads it (cold UI); needs the `fx1swap` emulator step | low, touches draw code | measured, not applied |
| 3 | `FXS_ICON` as 3 bytes a column | -2,176 B | est. -55 B (standalone aPLib 1,296 -> 1,241) | - | same data, more code in fxs_draw | low | superseded by 2 |
| 4 | `mx_atab` (2 KiB, 512 x s32 whose entries are `byte << 24`, clamped) computed instead of tabled | -2,048 B | est. up to -461 B (standalone aPLib) | - | Values are a closed form of the index, but it is read in the hot `lfo_fast` (hooks.S) and the table is named in cpage.py's layout list and read by scripts/emu_matrix.py | high: hot assembly, cache layout, a gate step reads it | rejected |
| 5 | `perc_what_upper` (408 B) derived from `perc_what` | -408 B | est. -175 B | - | upper-case copy of a table; needs code | medium | not measured |
| 6 | Unreferenced leftovers the linker keeps (reachability from the layout names over the link's relocations): `n.0` 16 B, `mt_build_name` 32 B zeros, `CSWTCH.258/.305` 10 B, 12 more zero-size or 4-17 B zero variables | -80 B | est. under 20 B | - | each has no incoming relocation; most are zero data that aPLib already folds | low, no gain | not worth a build |
| 7 | Identical duplicate functions/tables (`ram_ok` x3, `manage` x3, `get32`/`be32` x7, `ENV_DEC` = `ENV_REL`) | ~300 B | est. under 25 B | - | aPLib matches a repeat in a few bytes; `ENV_DEC`/`ENV_REL` are already one object (same address, GCC merged them) | - | not worth a build |

Already harvested or empty (checked): `-Os`, `-ffunction-sections` + `--gc-sections` are on; the DSP's `BYP_EMIT` (fix5auto) is off;
`stockfx.ENABLED` False emits nothing; `DN2_ROUTE8` / `DN2_ROUTE_PROBE` are off by default and excluded by the preprocessor; the
only reachability left in the ColdFire C chunk after gc is the 16 symbols of row 6 (3,874 symbols, 3,858 reachable from the
layout names). No compiler flag was changed: every function is already `-Os`, and a global flag moves the hot layout.
The 2 KiB alignments before `.rodata` / `.data` are the hot-cache layout (HotLayout) and cost a few bytes of zero run each.
