# The device manager page (design, stage 1)

> Moved (2026-11-25): the manager is Multitone's now (w0ts/multitone, `docs/embedding.md`), embedded here as the
> submodule `third_party/multitone` on the Manager page (`site/manager.html`). The paths below are this design's,
> as it was.

The sample import page (`site/index.html`, served as `samples.html`) becomes the DN2's
manager: one page, six tabs, Web MIDI, nothing uploaded anywhere. The User, 2026-11-25: "backup
project (including samples !!), full backup, preset management, kit management, firmware
management"; read and write in one stage; the page replaces the import page.

## Tabs

| tab | what it does | through |
|---|---|---|
| **Samples** | today's import page as is: send into the +Drive library, browse, folders, delete | our sample link (`F0 00 20 3C 7D 01`, `csrc/sampler/link.c`, `lib.c`) |
| **Projects** | the 128 slots: name, size, its sample count; download one (with its samples), upload one into a slot, rename, delete, copy/move between slots | DNX core (stock file API `0x53..0x5e`) + our link for the samples |
| **Presets** | the 2,048 presets by bank: list, search, rename, download, upload, delete | DNX core (`library.ts`, `safewrite.ts`) |
| **Kits** | the 1,024 kits by bank: the same actions | DNX core |
| **Backup** | full backup and restore: everything below, into one file | DNX core + our link |
| **Firmware** | the Multitone slots: list, install, pick the boot one, forget, root state | `site/wishes-multitone.js` (multitone session, `claude/mt-page` c4d994f3), mounted as is |

## DNX

[NoiseAndMatter/DNX](https://github.com/NoiseAndMatter/DNX) (AGPL-3.0, like us) already speaks
stock's +Drive file API on a DN2 (list, read, write, move, copy, delete at ~350 KB/s) with write
safeguards, and its `.dnx` backup (a zip with a manifest). It is a **git submodule** at
`third_party/DNX`, pinned to a commit. Its platform-free core (`packages/core`, no runtime
dependencies) is compiled to browser JS by `site/dnx/tsconfig.json` (TypeScript from DNX's
own dev dependencies); `scripts/make_site.sh` and the `wishes-pages` workflow build it (the workflow
checks out submodules). Credit and licence on the page and in `THIRD-PARTY.md`.

Known limits we inherit, from DNX's own docs: a sound or kit **write** has been proven on a
Digitone 1, never on a DN2; a project write has. The instrument's global settings are not on the
+Drive and no backup holds them.

## Samples: the firmware part

Our link has **no read-back**: it can send, list and delete library samples, never return their
frames, and nothing reads a project's pool list. Backing up samples needs three new link commands
(proto 8), all bounded to our region of the +Drive (`0x600000..` the device's end):

| cmd | name | what |
|---|---|---|
| 33 | **READ** sector, count (≤ 1 sector a reply) | raw sectors of our region; refused outside it. Read only |
| 34 | **POOL LIST** project → its list's sectors and size (none: the shared pool) | read only |
| 35 | **POOL LIST PUT** project, then WRITE pieces, then END check | writes one project's list, checked before its superblock entry flips (the same power-cut rule as `pools.c`) |

Library samples restore through the existing lib-send path (16..23, 30); pool frames restore by
re-sending each sample into the pool and writing the project's list after (35).

These are a ColdFire change: they go through the gate (a new `linkread` emulator step: every
refusal at the region's edges, a power cut during 35, the lists read back equal), and the DN2
needs a build with them before the Samples part of a backup works. An instrument without proto 8
gets the stock parts of a backup and the page says which parts it left out.

## Backups

- **Full backup** = a `.dnx` file DNX can still open: DNX's projects, soundbanks (presets) and kits,
  plus a `wishes/` folder that DNX skips: every library sample as WAV with its folder path, the
  pool image's frames, the 128 pool lists, the library's index, and a `wishes/manifest.json`
  (firmware version, link proto, sha256 of every file).
- **Project backup** (per project, from the Projects tab) = the project's `.dn2prj` + the samples
  its pool names as WAV (portable: restores on another DN2 into its library and pool) + its raw
  pool list (exact: restores slot for slot on the same DN2).
- **Restore** is per item or all at once, always after a read of what is there now (kept in the
  browser's download folder as a `before-restore` backup), and verified by reading back.

## Writing safely

From DNX, unchanged: writing is off until the **WRITE** switch is on, and a red edge surrounds the
page while it is; every replace saves a copy first and reads back after; a backup from another
model is refused. Ours on top: one port, one job at a time (the flasher, Multitone and the manager
share an interlock, as `builder.html` already does with `fl.mtbusy`).

## Stages

1. **(this)** the design, DNX as a submodule compiled for the browser, the page's tabs with Samples
   (today's code) and Firmware (mt-page's module) working, Projects/Presets/Kits **listing** from
   the DN2.
2. Downloads and the stock half of backups; uploads, rename, delete, copy/move with the
   safeguards. Tested on the DN2 after a full backup of it.
3. Firmware link commands 33-35 (a gated build), then samples in project and full backups, and
   their restore.
