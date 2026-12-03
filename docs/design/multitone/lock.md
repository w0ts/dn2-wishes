# LOCK: 7D 03 command 11, stock's protection set from the web manager

Status: **built 2026-11-28** (branch `claude/lock-erase`, `csrc/multitone/guestrx.c`: `lock_take`, `lock_run`), as
protocol **5** (the install checks took 4). Stage A (design and emulator proof), 2026-11-27. The User decided the command
(2026-11-27): the web manager locks and unlocks sounds (presets), kits and projects on the DN2.

Grades: **[R]** read in stock 1.12's code (MAIN OS disassembled at 0x40000400), **[E]** seen in the emulator
(`scripts/emu_lock.py`, stock 1.12's UI snapshot ui1200M, 54 checks, all pass), **[U]** not known yet (the DN2 only).

## 1. Stock's protection, as 1.12 has it

| | sound (preset) | kit | project |
|---|---|---|---|
| items, id | 2,048: `bank * 256 + n` | 1,024: `bank * 128 + n` | 128: slot `0..127` (128, the working project, never) |
| listing path | `/soundbanks/<A-H>/<n+1>` [R] | `/kits/<A-H>/<n+1>` [R] | `/projects/<slot+1>` [R] |
| bitmap in MmcFs | `+0x1de89`, 256 B | `+0x1df89`, 128 B | `+0x1de79`, 16 B |
| **SET** `(fs, id, state)` | `0x4012ea46` | `0x4013132e` | `0x4012eb5c` |
| TOGGLE (stock's menus) | `0x4012eafa` (caller `0x400ac54e`) | `0x401313e4` (caller `0x40084a3a`) | `0x4012edac` (list, caller `0x4009ab84`) |
| is-protected query | MmcFs vtable +8 (`0x4012d05a`) | vtable +132 (`0x401311ac`) | `isWriteProtected 0x4012d888` |
| listing mask | `0x12` when occupied (vtable +16) and protected, else `0x7e` (`0x400ed45a`) | same with vtable +84 / +132 (`0x400eea08`) | `0x12` when `isWriteProtected` (`0x400eb926`) |

[R] for every row; the SETs, queries and masks also [E].

- **The object:** `fs = 0x4018e0a8()`, the MmcFs singleton (its constructor `0x4012d614`). The bit for id `i` is
  byte `i / 8`, bit `i & 7` (bit 0 first) of the kind's bitmap. The three bitmaps are one 400-byte block at
  `fs+0x1de79`; `fs+0x1de78` is its valid byte (0: every query answers "protected").
- **What each SET does** [R]: takes the MmcFs mutex (`fs+0x1e030`, an RTOS mutex made by `0x4000158c`; recursive:
  the TOGGLEs call the SET while holding it [E]); refuses (returns 0, writes nothing) when the valid byte is 0 or the
  item is empty (sound: vtable +16; kit: vtable +84; project: `0x4012d802`, a lock only: an empty project can be
  unlocked); clears the valid byte; sets or clears the bit; then `0x4012e9c4` writes the bitmap and sets the valid
  byte to 1 if the write worked, 0 if not. Returns 1 when written.
- **Stock's name rule** [R][E]: a sound or kit lock clears the bit instead when the item's name is empty (fs+8
  vtable +68, fs+12 vtable +56). The factory items have names; empty slots have none.
- **Stock's own quirk** [R]: the project SET with slot 128 clears the valid byte and returns without writing: every
  item then reads as protected until the next good write or boot. LOCK never passes 128.
- **No protection setter on the wire** [R]: the brief's reading holds; stock 1.12's storage RPC has none. Stock
  changes protection only from its menus (the TOGGLEs above), its factory install (`0x4012fb1e` sounds 0..426,
  `0x4012fc0e` kits 0..13: the range setters `0x4012ecd0`, `0x4013124c`), and a project's save and erase
  (`0x4012fa08`, `0x4012ec16`: the project SET with 0).

## 2. Persistence: sector 0x800, written by stock

- `0x4012e9c4` writes **sector 0x800, 400 bytes**, through MmcFs's write `0x4012e866` and the block driver
  `0x4012ca60` [R], once per SET [E]: one write, nothing read, nothing else on the card changed.
- At boot the MmcFs constructor reads it back: `0x4012d594` (called at `0x4012d778`) reads 400 bytes of sector 0x800
  into the bitmap and sets the valid byte [R]. The emulator's "reboot" wipes the RAM bitmap and its valid byte and
  calls that read: the bitmap and every query come back as they were [E]. (A full power-on with the card image is a
  stage-B gate step, below.)
- The block driver writes one 512-byte block for a 400-byte call (CMD23 with the reliable-write bit; the buffer is
  odd, so it goes through the bounce buffer `0x4e6f9300`) [R]. What the card gets in the block's last 112 bytes is
  [U] (the emulator's stub writes zeros); stock never reads them (its read is 400 bytes) [R].
- The 1.11 notes' sector 0x800 holds for 1.12 [R][E].

## 3. Data safety (spec/boot-rule.md, multitone repo)

The bitmap is stock's store (sector 0x800 is below 0x458000), so it is written only by stock's own code: LOCK calls
stock's SET, which writes it with stock's own writer, under stock's own checks. The receiver never writes sector
0x800, never edits the bitmap in RAM, never calls a TOGGLE (a retry would flip it back [E]), never the range setters
(they skip the empty-slot test). [E]: over the whole run (15 SETs, 2 TOGGLEs, a refused SET, the reboot read) the
only sector written is 0x800; sector 0, stock's presets, kits and projects, Multitone's range, the shared-data cells
and Wishes' settings sector are byte for byte as they were.

## 4. The wire format (protocol 5)

    request  u16 seq, u8 11, u32 kind (0 sound, 1 kit, 2 project), u32 state (0 unlocked, 1 locked),
             u32 bank (sound, kit: 0..7 = A..H; project: 0), u32 count (1..32), count x u32 n (0-based in the bank:
             sound 0..255, kit 0..127, project 0..127)
    reply    u16 seq, u8 0x8B, u8 status, u32 count, count x u8 item
             item: bit 0 the item's bit after (what LOCK set and what the card keeps), bit 1 stock's query now
             (Wishes: a project opened read-only this session also answers 1), bit 7 stock's SET refused it

| status | meaning |
|---|---|
| 0 | every item is now in the asked state |
| 1 | refused, nothing done: a bad kind, state, bank, count, n or length; an install open (BEGIN/BEGIN2 to END) |
| 2 | unknown command (a build before protocol 5) |
| 3 | stock's bitmap write failed: the valid byte is 0, so stock shows **everything** protected until a later good write or the next boot; the host says so and may retry |
| 4 | no +Drive, or held (ERASE MOD DATA, REMOVE FIRMWARE, FORGET; stage 1: its decision not taken) |
| 5 | done, but some items are not in the asked state (an empty slot, a nameless sound or kit): their item bytes say which |
| 6 | busy: an earlier LOCK not answered yet (the host waits for it, then sends again) |

- **A SET, never a toggle:** sending the same request twice gives the same state [E], so the host retries freely
  after a lost reply. INFO's first word becomes 5 or more (protocol 5: LOCK taken; 6 with ERASE).
- **No reply at once.** The receiver (MIDI task) checks the request and keeps it; the UI task runs it and sends the
  reply (section 5). Refusals (1, 4, 6) are answered at once by the receiver. The host waits about 3 s, then sends
  the same request again.
- **One bank per message, at most 32 items:** a whole kit bank is 4 messages, a sound bank 8. Each item is one
  sector write by stock (section 7).

## 5. Where it runs: the UI task

The SETs run in the UI task, from `mt_rx_poll` (Wishes: page.c; stage 1: `mt1_poll`), as RESTART's reset does:

- it is the task stock's own callers run them in (the three menu TOGGLEs) [R];
- each item is a card write under the MmcFs mutex; a request of 32 items in the MIDI task would hold it for 32 writes,
  and a MIDI task that does not take messages makes the USB parser wait inside its interrupt once 128 SysEx queue up
  (`docs/research/coldfire/usb-stall.md`, (b));
- locking against stock's own file work [R]: the MmcFs mutex is held across test, change and write, and the order is
  always MmcFs mutex, then the block driver's (`0x4667bd00`), as in every stock MmcFs write; the receiver's other
  commands take only the block driver's. No new order, so no deadlock. A stock save or transfer in progress makes
  the SET wait for it.
- the reply is sent from the UI task with its own buffers (`lock_rp`, `lock_tx`; never the receiver's `rp`, `tx`, `sec`),
  through stock's sender, which takes its writer mutex (`0x4664bde4`) [R]; Wishes' live control already sends from
  the UI task.

Calling the SETs straight from the MIDI task would also be correct for locking (same mutex, same order) [R]; it is
not chosen because of the MIDI task's hold time. Whether stock's own Data API runs MmcFs work in the MIDI task was
not traced [U].

## 6. Where it is allowed: no REMOTE CONTROL needed

Agreed with the User: LOCK is a manager feature, and it gives a USB host no power it does not already have. Stock's
Data API, with no setting, already lets any USB host overwrite or delete sounds, kits and projects; LOCK only changes
stock's protection flag, through stock's own code, and the DN2's own menus do the same with no setting. The one thing
that argues for care: an unlock removes stock's guard against an overwrite, so the manager asks before an unlock of
many items. RESTART keeps its REMOTE CONTROL rule (it restarts the DN2).

## 7. Size and what only the DN2 can confirm

Measured on a draft (receiver part + UI-task part, compiled with the chunk's flags, not built in):
**Wishes' guestrx.o 5,120 -> 6,104 B (+984 B), stage 1's s1rx.o 4,946 -> 5,894 B (+948 B)**, code and data. Room:
Wishes' page renderer has 491,756 of its 720,896 B used; the stage-1 kernel ends at `0x47f05de0`, about 40 KB below
the mark at `0x47f0ff00`.

Only the DN2 can confirm:
1. The time a SET takes (one reliable 512-byte write): it sets the UI's pause for a 32-item request [U].
2. That the lock is kept over a real power cycle, the listing (web manager) shows `0x12` / `0x7e`, and the DN2's
   own menus show the lock.
3. The block's last 112 bytes on the card (harmless either way: never read).

## 8. Stage B: what to build and gate

- `csrc/multitone/guestrx.c`: command 11 (the receiver keeps the request; `mt_rx_poll` runs stock's SETs and replies),
  PROTO 4, the reply buffers. The draft measured in section 7 is the shape. The protocol doc
  (`docs/protocol-7d03.md` in the multitone repo) gains 2.8 LOCK; its conformance fake (`fake_dn2.py`) learns it.
- Gate steps:
  1. `scripts/emu_lock.py` (this proof, stock's setters on 1.12): both gates (`ship_gate.py`, `gate_stage1.py`),
     seconds.
  2. `scripts/emu_multitone_rx.py` gains LOCK end to end through the MIDI task and `mt1_poll`: lock and unlock a
     sound, a kit and a project; the same request twice; a bad kind, bank, n, count; an install open (1); a second
     LOCK before the first is run (6); held (4); an empty slot (5, its item byte); the card: only sector 0x800
     written. Wishes gets the same through its own receiver (no 7D 03 step in `ship_gate.py` today).
  3. A power-on from reset (the boot step's machine) on the card image after the LOCKs: the bitmap read back, the
     listing's masks.

## 9. Open questions

1. A 32-item request in the UI task: is the pause visible on the DN2 (item 1 in section 7)? If it is, the count
   drops, or the sound and kit banks get stock's range setters as a second form (one write; they skip the empty-slot
   test, but stock's name rule still leaves empty slots unlocked [E]).
2. Wishes' read-only slots: a project opened read-only this session answers protected whatever its bit; the reply's
   bit 1 shows it. Should the manager show such a project as locked?
3. A failed bitmap write (status 3) leaves stock showing everything protected until the next good write or boot
   (stock's own behaviour). Retry once, then tell the User?
