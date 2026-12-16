# SAFE MODE with Elektron's stock DSP program: a study (not built)

**2026-12-05 (the User's cut, for room in the image): SAFE MODE's normal-boot half is gone from Wishes.** `csrc/safemode/normal.c` keeps only Multitone's boot probe, the guest's bar and its healthy report; the boot record, STOP held alone at power-on, the crash-loop SAFE reset and `stock7rx.c` (the 7D 02 receiver) were removed, and the `safeboot` gate step with them. Multitone replaced SAFE MODE: a guest keeps stage 1's STOP at power-on and its failed-boot counter; a Wishes flashed directly as the OS has no STOP recovery of its own. The kernel chunk (`dnfw.mods.safemode`, `safeboot-table`) still ships, but nothing can enter it. The text below is the design as it was.

The User, 2026-11-22: in SAFE MODE, make the unit run Elektron's **stock** DSP program (a "dual boot": stock's DSP
image instead of ours when SAFE MODE is entered). This note says whether it can be done, where the image would come
from, what the ColdFire side needs, and the risk. Nothing here is built.

## Today (docs/design/system/safe-mode.md)

In SAFE MODE the ColdFire runs stock Digitone II OS 1.12 byte for byte (the kernel's unpatch table), and the DSP gets
**no program**: override O1 turns the uploader's `jsr 0x40136820` (stock's aPLib depack) into `jsr sm_refuse7`,
which answers `0x100000` so the uploader takes its own error path. Stock's aPLib never reads our section 7, which is
LZMA (`DN7Z`), not aPLib. The unit boots to the UI without sound.

## Measured (2026-11-22, `dnfw.firmware.load`, `dnfw.image.bootstream`; build v0.69.1 440085e4)

| | stock 1.12 | ours (v0.69.1) |
|---|---:|---:|
| section 7 as stored in the `.syx` | 602,076 B (aPLib) | 549,672 B (LZMA) |
| the boot stream it decodes to | 836,956 B, 95 blocks (sha256 `336e340a...`) | 1,042,988 B, 190 blocks |
| the stream, LZMA-packed (preset 9e) | 479,828 B | - |

- Ours is not stock plus appended blocks only: 95 blocks are inserted before stock's final one, one stock block
  changes kind (a fill becomes a payload), and **67,578 of the bytes stock loads are loaded differently in 457 runs**
  (our patches, tables and the stock code changed under the `stockout` rule). A record of what to put back (address,
  length, stock's bytes) is 71,234 B, 62,120 B LZMA-packed. It changes with every build that changes the DSP.
- Our USB upgrade room is **57,356 B** (v0.69.2). Neither the stock stream (480 KB packed) nor the diff (62 KB packed)
  fits in the firmware. **The stock DSP program cannot ship inside our firmware.**
- The uploader's buffer holds DN7_MAX = 1,048,575 B: stock's 836,956-byte stream fits.

## Where the stock image could come from

1. **Inside our firmware:** no (sizes above).
2. **Rebuilt on the unit from ours:** needs the 62 KB diff, which is the same size problem, and it would come from a
   build that may be the broken one. No.
3. **A copy on the +Drive** (recommended): stock's boot stream (836,956 B, 1,635 sectors) in a range of ours below
   `0x600000` (`docs/research/coldfire/memory-map.md`: `0x5EE800..0x5FEFFF` is free), with a header (magic, length, CRC-32). It has to
   reach the +Drive once from outside: the patcher page already holds the stock `.syx` the User flashes from, and our
   SysEx link already carries samples to the +Drive (whether a 837 KB image fits its commands as they are is not checked). So the patcher would send it once, after the
   first flash of a build that knows the place. The User would not need to do anything else; a unit without the copy
   behaves as today.

## What the ColdFire side needs (SAFE MODE only; the normal boot is untouched)

- **The upload after the eMMC's set-up.** Stock uploads the DSP program at `0x400cf086`, *before* the eMMC driver is
  set up: the +Drive cannot be read there. Our normal boot moves the call to `0x400cf0f2` (`dn7_late`); SAFE MODE puts
  stock's bytes back, so the upload is early again. A new kernel override (O5) would move the upload late again, to
  a kernel-side trampoline (`dn7_late` lives in the page renderer's chunk, which SAFE MODE does not run).
- **O1 changed:** `sm_refuse7` becomes `sm_stock7(src, dst)`: read the copy's header; when its magic, length and the
  CRC-32 of the 836,956 bytes (read into `dst`, the uploader's own buffer) match the kernel's constants for stock
  1.12's stream, answer the length; anything else (no copy, a failed read, a wrong CRC) answers `0x100000` as today.
  Stock's own uploader then sends `0x03` + the stream to the SHARC as it always does.
- **Nothing else:** the ColdFire in SAFE MODE *is* stock 1.12, so it drives stock's DSP program with stock's own
  frames, TDM and replies. No code of ours runs on either processor.
- Size: a +Drive read loop, a CRC-32 (the kernel has one), the trampoline: a few hundred bytes in the kernel chunk
  (`0x476F8100..`, about 10 KB used of 32 KB).

## Risk

- The SAFE path gains a +Drive read at boot. A read that fails or a copy that does not check out falls back to
  today's behaviour (no DSP program). The one new failure mode is a read that **hangs** in the stock driver at the
  upload point: the SAFE boot would hang where today it boots silent. The normal boot already reads the +Drive at
  that point every boot (`dn7_late`: the DSP copy, SAFE MODE's record), so the driver is proven there, but SAFE MODE
  exists for when something is wrong, and the +Drive could be the wrong thing.
- Stock ColdFire + stock DSP stream is the known-good pair (a stock unit). The CRC guarantees the bytes are stock's.
- Mitigation: SAFE MODE's own counter already gives up after `safe_tries` 2 and boots normal; a kernel flag could skip
  the stock DSP on the second SAFE try in a row, so a hang there costs one power cycle, not a loop.

## How it would be proven (when built)

- `safeboot` part s: a +Drive with the stock copy: SAFE MODE applied, the SHARC receives `0x03` + stock's stream byte
  for byte (the emulator compares the pushed bytes with stock section 7), the UI composes; part s2: a copy with one
  byte wrong, no copy, a failed read: no DSP program, as today; part s3: the normal boot never reads the copy.
- On the unit: SAFE MODE (STOP held at start) makes sound with a stock sound; leaving it (NO) boots ours.

## Verdict

Feasible, with the stock image on the +Drive (sent once by the patcher), a late upload and a checked read in the
SAFE MODE kernel. It cannot come from our firmware itself. Not built: waiting for the User's go.

## Stage 1 design (2026-11-22, branch claude/dualboot from v0.69.2 7a50a405)

### 1. What is stored, and where

**Stock's section 7 exactly as Elektron's `.syx` stores it** (the aPLib section with its 8-byte header), not the
decoded stream and not an LZMA repack. Measured on `Digitone_II_OS1.12.syx` (`dnfw.firmware.load`,
`dnfw.codec.aplib`):

| form | bytes | sectors | CRC-32 |
|---|---:|---:|---|
| stored section 7 (aPLib, 1 pad byte) | 602,076 | 1,176 | `0x0A87E630` |
| the boot stream it depacks to (= `scratch/sec112/section_7_BLOB.bin`) | 836,956 | 1,635 | `0xB11C7D76` |
| the stored section, xz -9e | 582,576 | - | - |

Why the stored form: it is the smallest to send and to read (a repack gains 3 %), and in SAFE MODE MAIN OS *is*
stock 1.12, so stock's own aPLib depack (`0x40136820`) turns it into the stream exactly as a stock unit does at every
boot (25.3 M emulator instructions, `docs/design/system/lzma7.md`), with no decoder of ours in the kernel. The raw stream would need
no depack but is 39 % more to send and read; LZMA would need a decoder in the kernel.

**Where:** sectors `0x5EE800` (header) .. `0x5EF000` (1 + 2,048 reserved, 1,177 used). `0x5EE800..0x5EFFFF` was never
assigned by any version (`csrc/include/dmove.h`: the old bank lists A end at `0x5EE7FF`); the study's wider
`0x5EE800..0x5FEFFF` is not used because `0x5F0000..0x5FE7FF` (the old bank lists B) is still read once by the
v0.69.2 move on a unit that has not moved yet. `stock7.h` asserts both neighbours.

**Header** (`DN7S`, big-endian words): magic, version 1, stored length, stored CRC, stream length, stream CRC, a CRC
of those 24 bytes. A header is valid only when every field equals stock 1.12's constants compiled into the build:
**no other DSP program can ever be accepted** for SAFE MODE.

### 2. How it gets there: a channel of ours, `F0 00 20 3C 7D 02` (`csrc/safemode/stock7rx.c`)

The sample link (`7D 01`) cannot carry it: its WRITE goes only into the pool image at `0x600000..` and is
upstream's. A separate sub-id keeps upstream's command numbers free. One sector a message (512 B payload, 601 B on the
wire, under the 600-byte request buffer the link also uses), one 512-byte +Drive write each, in order:

- `INFO` -> proto, state (none / a stock copy / receiving), next offset, the length and CRC this build accepts;
- `BEGIN len crc` -> refused unless they are stock's; the **header is zeroed first** (an old copy is dead from here);
- `WRITE off data` -> next; out of order refused; the last sector may come again (a lost reply);
- `END` -> every sector **read back** from the +Drive, the CRC must be stock's, **then** the header is written;
- `FORGET` -> header zeroed.

A cut anywhere leaves no header: SAFE MODE stays silent, as today. Within one boot the page resumes from INFO's next
offset; after a restart it begins again. It runs only in the normal boot (from the SysEx router hook, which SAFE MODE
puts back to stock), so **SAFE MODE never writes the +Drive**.

The page (not written yet): the builder already holds the stock `.syx` checked by its sha256 (`built.stock`); after
a flash (or on demand, connected), INFO, then BEGIN / 1,176 WRITEs / END with the reply awaited each time, as
`wishes-flash.js` does. A build that does not answer INFO does not have the channel.

### 3. The SAFE boot (kernel, `csrc/safemode/kernel.c` + `stock7load.c`)

Only when this SAFE boot tries the stock program (4, below); otherwise SAFE MODE is today's byte for byte:

- **O5** `0x400cf086` `jsr 0x400cf4b0` (stock, measured) -> three nops; **O6** `0x400cf0f2`
  `move.l %d0,0x4243989c` (stock, measured) -> `jsr sm_late7`, a kernel trampoline: the store replayed, then
  `jmp 0x400cf4b0`. Exactly the normal boot's two edits (`coldfire.py` `UPLOAD_EARLY_SITE` / `UPLOAD_LATE_SITE`,
  `dn7_late` without `sm_late`), so the uploader runs after the eMMC's set-up. Both sites join the "stock after the
  table" check; if either is not stock, the boot is today's silent SAFE MODE (not a normal boot).
- **O1** -> `jsr sm_stock7` instead of `sm_refuse7`. `sm_stock7(src, dst)`: the +Drive up and big enough; the header
  read (into `src`) and equal to the constants; the 1,176 sectors read into `src` (the uploader's 1 MiB source buffer,
  `malloc 0x100000` at `0x400cf6b0`, measured in the bytes) in 64 KB calls; their CRC stock's; stock's depack
  `0x40136820(src, dst)`; its answer accepted only if it is 836,956 B with the stream's CRC. Anything else answers
  `0x100000`: the uploader's own error path, no DSP program, as today. `s7_state` says which step stopped it.

### 4. Safety: the stock program at most once in a row

The kernel cannot write, so the normal half decides and the mark carries it:

- the record's `spare` word becomes `stock_tries`; every SAFE mark the normal boot issues (`sm_late`, the STOP
  entry) carries `try_stock = (stock_tries == 0)` in `spare[0]`, and the record is written with `stock_tries + 1` in
  the same write that already precedes the reset;
- `stock_tries = 0` when a normal boot becomes healthy (30 s) or answers the NORMAL-ONCE mark (NO), and a new build's
  record starts at 0;
- so a SAFE boot that hangs in the +Drive read costs one power cycle: the next SAFE boot (crash path `safe_tries` 2,
  or STOP held again) has `try_stock = 0` and is today's SAFE MODE. Nothing new is written in SAFE MODE.

Cost: a second SAFE boot in a row is silent even when the first one's stock program worked (the kernel cannot record
that it did without a +Drive write in SAFE MODE).

### 5. Proof

**Done (host, `test/test_stock7.py`, 18 pass):** stock7rx.c and stock7load.c built for the host, the block driver
played over the reservation only, stock's depack played by its known answer for its exact input; Elektron's file
read from `00_Resources`. Proven: the constants are Elektron's; a whole copy is written header last and the SAFE
read gives stock's stream byte for byte with no +Drive write; no copy, a copy without END, a damaged header or body
(magic, length, check, middle, last byte, pad byte), a failed header/span read, a +Drive not up: `0x100000`; only
stock's length and CRC are taken, and other bytes announced as stock's fail END's read-back (no header); a new BEGIN
unmakes the old copy before anything else; out-of-order and repeated sectors; a resume within a boot; a failed
write at the header, the first, a middle or the last sector never leaves a header; every driver call inside the
reservation, sector aligned, at most 64 KB.

**Not done (stage 2, after the User's go):** the ColdFire build of both files (cross-compile, the chunks' room); O5/O6
and the mark/record changes in kernel.c/normal.c; the hook in `smp_rx`; the page. Then the emulator (`safeboot`): part
s, a +Drive with the copy: the SHARC receives `0x03` + stock's 836,956 B (compared with stock section 7's stream),
the upload after the eMMC's set-up, the UI composes, no +Drive write; part s2, no copy / one byte wrong / a failed
read: no DSP push, as today; part s3, the mark's `try_stock` 0 (second try): no +Drive read at all, O5/O6 not
written; part s4, the normal boot never reads the copy. The ColdFire check already scans the whole kernel range
(`ship_gate.py` `safemode_code()`), so the new kernel code is covered as it grows.
