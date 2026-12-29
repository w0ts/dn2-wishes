# MDUI: Wishes 2.1.0 MD/MNM pages next to dn2mk2 v1.16 (2026-12-28, look and compare only)

Why: a user wrote that Wishes' MD and MNM machines "look totally different to dn2mk2".

## How the shots were made [M]

- dn2mk2 v1.16 (upstream `builds` branch, OS 1.11) booted from stock 1.11's `boot400M.snap` with the build
  installed (`scripts/emu_install_snapshot.py --save-at 800000000`, the v1.16 tree's own script), Wishes 2.1.0
  (`worktrees/rel210/out/DN2wishes_v2.1.0_12-27_177b2f96.syx`) the same way from stock 1.12's. About 3 min each,
  2 GB peak, in the bench image on sandbox (`mdui_run.sh`: 4 CPUs, 8 GiB cap, nice 19).
- Pages driven with each tree's own `scripts/emu_waverider_menu.py`: MACHINE SEL, YES, SYN. Other MD machines by
  writing TYPE's word (sound slot 38), other Wishes MONOMACHINE engines by writing ENGN's (slot 29). Knob positions
  are therefore not comparable between the two sides (their sounds hold different words); layouts are.
- Both builds read the same MD OS 1.63 and MNM OS 1.32B. The MNM OS gives only the DSP's tables in both firmwares;
  no page graphics come from it. Wishes' builder asks for all four files for every release (`wishes/wishes.json`).
- `mdsize.py`: md_page.c compiled alone with each build's own flags.
  dn2mk2: text 5,912 B, rodata 2,813 B. Wishes: text 6,404 B, rodata 17,057 B, data 13,308 B
  ([E, not traced] Wishes' rodata/data are mostly wr_gen.h tables (units, lists) that md_page.c now reads; text is the comparable number).

## Files

- `shots/*.png`: pairs, dn2mk2 left, Wishes right; `shots/overview.png` five of them; `shots/raw/` every shot.
- `shots/upstream-readme/`: upstream's own README screenshots (2026-11-23), the same look as v1.16 today.

## Stage 2 (2026-12-28): the wave selector

- 01e69f85: DDRW WAV1/WAV2 and DENS WAVE drawn as dn2mk2's bar along a line, the wave's name under it (md_page.c wg_waves); mnm_page_draw 732 -> 948 B, cold chunk 199,900 -> 200,116 B.
- Build sha256 13e0de29 (tree at 01e69f85 on main cf3351a9). Passed on sandbox: preflight unit (29 checks), rammap, linkfast, boot, bootpoison, machines, engine, fuzz, paravoice, dronehold, drumamp, wsguard (5810 s), mnmpages, modulation, widetype; pytest of the 10 files naming md_page (100 passed, 2 skipped); gen_waverider_code --check 0.
- Shots: shots/stage2/ddrw_before_after.png, dens_before_after.png, sid_unchanged.png (notes/mdui/shots.sh, bld.py).
