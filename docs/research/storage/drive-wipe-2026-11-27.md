# The +Drive wipe of 2026-11-27: what made stock 1.12 initialise the +Drive

Study of 2026-11-27 (branch `claude/drive-wipe`). No fix. The DN2 was not touched. Marks: **[R]** read in
the stock 1.12 image (`scratch/dup-study/stock112.dis`, `scratch/sec112/section_3_MAIN_OS.bin`, base
`0x40000400`) or in our code; **[E]** seen in the emulator; **[I]** inferred, not measured; **[O]** open.

## What happened (the facts handed to this study)

- 11-26 ~14:10: the root's no-reset route switched on (`MT1_ROOT_NOBS`); then several boots of the Wishes 0.75.1
  guest from slot 6, stage 1 `s1name_a19e069d`.
- 11-26 ~16:40, in a guest boot: PRESETS empty, the manager showed bank A 0 of 256, `MT_READY` (`0x4461C68C`) false,
  the receiver at status 4, no Wishes erase ran.
- Two guest tries used up on 11-26. 11-27, a power-on with no key: stock showed the factory install, and all user
  content was gone. The root survived ("2 of 2 tries", pending), so this boot was stock run by stage 1's fallback [I].

## 1. How stock 1.12 decides to initialise the +Drive

The application task `0x4002ed34` (the boot task) runs once per power-on [R]:

```
4002ed56  jsr 0x4018e0a8        the MmcFs singleton (built on its first call: 0x4012d614)
4002ed5e  jsr 0x4012d484        the store's state: 0 unreadable, 1 no magic, 2 formatted
4002ed66  cmp #1 ; beq -> d4 = 1, d5 = 1        state 1: FORMAT, then the factory content
4002ed6c  else if (0x40287a60 & 0x10) -> the same
4002fbe0  else d4 = 0, d5 = (0x40287a60 >> 1) & 1      (bit 1: the factory content alone)
4002edba  the job 0x4002ea7c with a4[0] = d4, a4[1] = d5 ("Factory reset", 0x40214180)
4002eb10  tstb a4[0] -> 0x4012f612 FORMAT ("INITIALIZING +DRIVE...", TRIMs, the header 0xBEEFBACE)
4002eb64  tstb a4[1] -> 0x4012f8e8 the factory project, sounds and kits ("FACTORY ... +DRIVE...")
```

- **The "byte at *(*arg0)" is not a stored flag.** It is `d4`, computed at every boot from two inputs [R].
- **Input 1, the store's state `0x4012d484`** [R]: the MmcFs constructor (`0x4012d614` -> mount `0x4012d4e6`) reads
  **8 bytes of sector 0** into `obj+0x1de70` (`0x4012d394(obj, 0, 8, obj+0x1de70)` -> `0x4012c87a`) and sets the
  mounted byte `obj+0x1de6c` when the read returned 0. `0x4012d484` returns 0 when not mounted, **1 when mounted and
  the first word is not `0xBEEFBACE`**, 2 when it is. The MmcFs object is built in the boot task itself (after the
  decision point `0x400cf0f2`), so the read and the check are back to back.
- **Input 2, the boot flags `0x40287a60` bit 4** [R]: the bootstrap's word (passed at the entry's 4(sp),
  `0x400004ec`), OR-ed at `0x400f21d4` with the working-state record's flags: the record `'COKi'` at sector
  `0x40000` (copy B `0x48000`), its word +0x14 (`0x405ce870`): bit 1 -> flags |= `0x92` (bit 4: format + factory),
  bit 0 -> flags |= 2 (factory content only). The bootstrap's own source of bit 4 is its Early Start-up Menu
  (`3 ... FACTORY RESET`, FUNC held at power-on) [R strings, I mapping].
- **Who arms the record's bit 1/0** [R]: only the service code: `#RESET_ARM` (`0x400ce5ae`: flags |= 2, written by
  `0x400bb67e`) and `0x400cd2a2` (flags = 2, written at once by `0x400f1f68`), reached from the factory-test UI
  (`0x400cfee8`). The defaults `0x400bb4f8` set flags 0. `0x400bbc70`, after the job is posted, clears the bit.
  **No Multitone or Wishes code writes sectors `0x40000`/`0x48000`** (boot.c only reads them) [R].
- **Who writes sector 0** [R]: MmcFs's write `0x4012e866` refuses sector 0 unless its last argument is set; the only
  call that sets it is the header writer `0x4012e942`, and its only caller is the format (`0x4012f810`). The direct
  writers of the block driver (`0x400cd68c` #RECEIVE_AUDIO from `0x458000`, the stream writer `0x400f077c` /
  `0x400f0ab2`, the record `0x400f1834` / `0x400f2096`) are not sector-0 writers by their callers' math.

## 2. The hypotheses

### H1: a failed guest mount armed a persistent "initialise at next boot" flag — **refuted as stated** [R]

- There is no such flag set on a failed mount. The decision is recomputed at every boot (section 1).
- In a guest whose drive is down (`MT_READY` 0): the block driver refuses every read and write (`0x4012c8e2`,
  `0x4012cac8`, TRIM `0x4012c7b4` test `MT_READY` first); MmcFs stays unmounted, so `0x4012d484` = 0 -> **no format
  in that boot**; the record read fails, the kernel answers the three NOR `COKi` probes as erased, so `0x400f2022`
  returns -1 and the defaults (flags 0) stay in RAM; nothing can be written, so nothing is armed.
- **A no-drive guest boot always counts as a failed try** [R]: `mt_healthy` (guestrx.c) needs `drive_ok()`
  (`MT_READY` and the size past `MT1_DRV_END`), else `hl_state` 2 and the root keeps `pending`/`tries`. Two such boots
  -> the next power-on is stage 1's fallback (stage1.c `MT1_WHY_FALLBACK`): stock 1.12 itself, boot task included.
- So the 11-26 boots without a drive explain the fallback, not the wipe. **The wipe needs, at the 11-27 boot, either
  sector 0's first word not `0xBEEFBACE` (with the card readable), or boot-flag bit 4.** Bit 4 needs FUNC + 3 at
  power-on or a service command; neither is reported [I].

### H2: one of our writers hit stock's sectors — **not found** [R]

Every +Drive write and TRIM of ours goes through stock's driver (`0x4012ca60`, `0x4012c792`), which refuses all I/O
while `MT_READY` is 0; the write refuses a sector at or past the size (`0x4461C6B0`); **the TRIM has no bound of its
own** (only `MT_READY`), so our callers' guards are the only ones.

| writer | sectors | bound |
|---|---|---|
| stage 1 / guestrx root (`root_put`, `mt1_root_write`) | `0x4D8000` | constant |
| guestrx slot header / payload (`do_write`) | `0x4D8000 + n*0x4000 (+1 + at/512)` | slot 1..62, `at` < the BEGIN length checked against the part |
| boot.c / boot112.c stamps (`MT_STAMP_WS`, `MT_STAMP_SLOT(n)`) | `0x4D8001`, `0x4D8002 + n` (n <= 128) | constant + n |
| s1member.c / wishes store.c cells | `0x5D8000 + (h % 92160)` | modulo |
| SAFE MODE normal.c | `0x5FFB00`, `0x5FFC00`, `SM_SECTOR` | constants |
| stock7rx.c | `0x5EE800 (+1 + at/512)` | header length |
| dmove.c / lzma7cache.c | `0x5FF200..`, `0x5FFC00`, `0x6E0400..`, `0x6E0600..`, `0x6F0800..`, `0x5D8000..` | constants + spans |
| inserts store.c | `0x5FF000 + 2p + c`, mark | p, c bounded |
| jump.c settings | `0x6FF000`, `0x5FFD00` | constants |
| link.c pool | `0x600000 (+1 + off/512)` | the image's length |
| pools.c lists | `0x6D0000 + c`, `0x6D0100 + span*(2p + c)` | p < PL_N |
| perf.c / tune.c | `0x6E0500..+256`, `0x6E0400..+256` | explicit `s < END` |
| lib.c | `0x6F0000..`, `0x6FF800..`, `0x700000..` ceiling | `lib_in_to` |
| erase.c / eraseall.c TRIM | `er_inside`: never below `0x5D8000`, never past the device | explicit |

- Stock's store is sectors `0..0x457FFF` (docs/research/storage/drive-storage-research.md); Multitone is
  `0x4D8000..0x5D7FFF`; Wishes from `0x5D8000`. No overlap; nothing of ours is below `0x4D8000` [R].
- Not exhaustively proved: each writer's index bounds were read, not fuzzed; a u32 wrap to a sector below the size
  would be needed to reach sector 0.

### H3: the no-reset route leaves the card or eSDHC in a state stock mis-handles — **plausible for the 11-26 no-drive boots; no path to sector 0 found**

- **Addressing** [R]: `0x4461C6B4` is set at every init from CMD1's OCR (bit 30: 1 sector mode, else 512); `MT_READY`
  is cleared at the init's start (`0x4012be6c`) and set only at its end (`0x4012c3b4`); all three words are in the
  guest's BSS, cleared at its start (`0x400004ba`). Sector 0 is sector 0 in either mode. No path found where
  `MT_READY` is 1 with a wrong multiplier.
- **What runs before the reset of the controller** [R]: the guest's start-up reaches `0x400cf09a jsr 0x4012bddc`
  *before* `0x4012be52` (RSTA, CMD0, CMD1, ...). `0x4012bddc` switches a pin to GPIO (`0xEC09404E &= ~0x30`), drives
  port D bit 4 high and low ten times (`PPDSDR_D 0xEC09401B`, `PCLRR_D 0xEC094027`) and reads port C bit 3
  (`PPDSDR_C 0xEC09401A`); if the input does not follow, it returns 1 and **the eMMC init is skipped**
  (`0x4243989C` = 1, `MT_READY` stays 0). On the no-reset route the eSDHC is not reset before this test (nobs.c
  only masks its interrupts) and its clock and pins are as the host left them; on the reset route SOFTRST resets
  them first. **This is the one nobs-only difference found on the init path** [I that it is the cause of 16:40].
  The other failure codes there: `0x4012c620`'s checks (6..9 in `0x4243989C`), or `0x4012be52` failing.
- **DMA** [R]: reads go through eDMA channel 59 into stock's bounce buffer `0x4E6F9300` when the buffer is short or
  unaligned (the mount's 8-byte read is); nobs stops the channel, the guest reprograms the TCD per transfer.
- **What the emulator cannot model**: pins (the loopback reads whatever the model answers), the eMMC's internal state
  (busy after a write, its cache, its FTL), real timing, the SD clock running into the guest.

## 3. The emulator check of the 11-27 boot path

`fmtcheck.py` (not committed): stage 1 `s1name_a19e069d` from reset, a card whose sector 0 holds `0xBEEFBACE`, run to
`0x4002ed64` (just after `0x4012d484`); case `fallback` (pick 1, pending 1, tries 2: today's boot) against `nopick`.

[E], both cases, 900 M instructions each (bench container, 1 CPU, 5 GiB cap):

| case | the mount (`0x4012d776`, at n) | `obj+0x1de6c` | `obj+0x1de70` (sector 0) | `MT_READY` | flags | format `0x4012f612` |
|---|---|---|---|---|---|---|
| fallback | 472,726,533 | 1 | `beefbace 00000001` | 1 | `0x80008404` (bit 4 clear) | not reached |
| nopick | 472,531,180 | 1 | `beefbace 00000001` | 1 | `0x80008404` | not reached |

- Stage 1's fallback path (the 11-27 boot's) does not disturb the mount: sector 0 is read right, the store reads as
  formatted, the boot flags carry no bit 4, and no format starts. So on this path `0x4012d484` would return 2.
- Limit: the boot task's own call (`0x4002ed5e`) was not reached in 900 M (it waits on the intro semaphore; the run
  stopped first), so the value is read from the object, not from the call. The card model returns what the image
  holds: a card whose sector 0 really changed, or a read the real eSDHC delivered wrong, is outside it.

## 4. The verdict

- **Most likely** [I]: the 11-27 boot read sector 0 and did not find `0xBEEFBACE`, so stock formatted. Nothing of ours
  writes sector 0 or arms the reset; so either sector 0 was changed on the card between the last good mount and
  11-27, by something outside the software paths read here (the eMMC itself after the no-reset route's handling of a
  live card: an init sequence run on a card and controller the host left running, see H3), or the read returned
  other bytes. The 11-26 no-drive boots are most likely the guest's stock init being skipped or failing on the
  no-reset route; they made the two failed tries and the fallback, which is the first stock boot task to look at
  sector 0 since the route was switched on (a chained host never reaches its boot task).
- **The one test** (on the bench card first, never the User's data): with the no-reset route on, boot the guest
  and PEEK `0x4243989C`, `0x4461C68C`, `0x4461C6B4`, `0x4012bddc`'s return; then (stock boot, STOP held) read sector
  0's first 8 bytes before and after each no-reset guest boot. A failing code 1 confirms the pin check; a sector 0
  that changes confirms the card is damaged by the route.

## 5. What a fix would need (not built)

1. **Stop the format on a fallback boot**: stage 1 could check sector 0 itself at the decision point (it reads the
   +Drive already) and, when the store's header is gone, refuse to go on as stock without asking (STOP to confirm),
   or hold the boot task's state 1 like boot112.c holds the working project.
2. **No-reset route**: reset the eSDHC (RSTA) and stop its clock in `quiesce()` before the jump, wait for the card
   to be idle (CMD13 / DAT0 high), and leave the pins as the bootstrap leaves them, so `0x4012bddc` sees what it sees
   after SOFTRST; or keep the route off until a DN2 test proves both points of section 4's test.
3. **Never count a no-drive boot as the firmware's failure** without telling the User: a guest whose drive did not come
   up should say so on screen, and stage 1 should name it at the fallback.
