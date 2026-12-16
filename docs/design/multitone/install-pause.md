# The install pause: what the DN2 stops while a firmware goes into a slot (design, stage 1)

2026-12-01. The User: *"when we copy a firmware to slot, we should also stop stuff, like we do when we transfer
samples etc."* A slot install (`scripts/mt_cli.py install`, the web manager's firmware panel) sends about 4.5 MB as
7D 03 WRITEs, 512 B each (about 8,800 round trips), to the receiver in the running Wishes guest
(`csrc/multitone/guestrx.c`, `multiboot.md`) while the engine, the sequencer, the modulation and the UI keep running.

This is stage 1: what exists, what stock does, a proposal, and the questions for the User. No firmware was built, the
DN2 was not used. Labels: **[M]** measured (emulator or unit, with the source), **[R]** read in code or disassembly
in this session, **[E]** inferred, not measured.

## 0. Decision and what was built (2026-12-01)

The User: **reuse the existing transfer pause** for slot installs, exactly what a sample transfer does today: no new
tiers, nothing extra frozen, the sequencer untouched. Built on `claude/install-pause`:

- **The receiver turns that same pause on for every install, any host** (`csrc/multitone/guestrx.c`, Wishes only;
  stage 1's code is unchanged, `gen_multitone_code.py --check`), from BEGIN / BEGIN2 through the end of END (its
  read-back included). Released on END (2 s after, with the result shown), on an error (a WRITE that fails, the install
  closed by a hold) and after **10 s without one of the install's messages** (BEGIN, WRITE, END); never latched: the
  pause reads the phase every UI pass (`csrc/sampler/pause.c ip_active`), and a later WRITE of the same install takes
  it again. END's phase is held at most 120 s (the hosts' END time-out).
- **`scripts/mt_cli.py install` sets bit 15** on every message, as the web manager (`stock7_cli.Link.pause`; its seq
  now counts in bits 0..14).
- **The screen, both:** the box holds `TRANSFER: ENGINE PAUSED` and under it `INSTALLING SLOT n  p%`, then
  `CHECKING SLOT n` during END, then `INSTALLED SLOT n` / `INSTALL FAILED` for 2 s.
- **Checked:** the gate step `xferpause` (`scripts/emu_xfer_pause.py`, case 5).

### 0.1 Stage 1's box (Multitone 1.0.1, 2026-12-05)

The User: *"this EXISTS IN WISHES. im asking you to back port it to multitone"*. An install into stage 1 itself (1.12 +
MULTITONE, STOP held, or no pick) now shows the same line, alone in Wishes' one-line box (x 2..125, canvas y 22..38,
stock's grid label font): `INSTALLING SLOT n  p%`, `CHECKING SLOT n`, `INSTALLED SLOT n`, `INSTALL FAILED`, with the
same phases and timings (10 s quiet, END at most 120 s, the result 2 s). Stage 1 pauses nothing (stock 1.12 has none of
Wishes' UI work to skip), so there is no `TRANSFER: ENGINE PAUSED` line.

- **Shared code:** `csrc/multitone/ipbox.h` holds the phases, timings, `ip_set`, `ip_active` and the line, included by
  Wishes' `pause.c` and stage 1's `s1ipbox.c`; `cv_fill` (`csrc/waverider/cvfill.h`) and the font's widths
  (`csrc/livectl/glyphw.h`) likewise. Wishes' C chunk is unchanged byte for byte (`gen_waverider_code.py --check`).
- **Where it runs:** the kernel had 32 B left, so the box lives in the debug chunk (`s1dbg.c`, head version 3). The
  kernel's SysEx hook (`s1rx.c mt1_rx_any`) hands every message to the chunk's `rx`, which runs the kernel's
  unchanged `mt_rx` with the phases set around it at the points where Wishes' receiver sets them inside it
  (`s1ipbox.c s1ip_rx`; `guestrx.c`'s `IP_*` macros stay no-ops in stage 1's build). Without the chunk, `mt_rx` runs
  alone. The UI loop's redraw test (`mt1_poll` -> the chunk's `poll`) marks the screen dirty once each time the line
  changes. A new edit of the UI loop's draw (`0x4002e4ca`, the site Wishes' `wr_screen` uses) -> `mt1_screen` -> the
  chunk's `screen`: stock's draw, then the box. The box is not drawn while stage 1's LOAD / NEW question or slot-check
  window is up, or while the screen saver is on. The kernel now has 0 B left.
- **Checked:** the stage-1 gate step `rx-box` (`scripts/emu_multitone_ipbox.py`); the `rx` step also checks the phases
  of its real install (INSTALLED, one start, one end).

Sections 1 to 5 below are the stage-1 study as written before the decision; the tiers B and C and the live-control
part of A were not taken.

## 1. What already exists

### 1.1 The transfer pause is on `main` (the prototype `claude/tempo-pause`, merged)

`claude/tempo-pause` was merged on 2026-11-28 (`ac21331c`, then `65245663`); the branch no longer exists [R]. Its
code is `csrc/sampler/pause.c` [R]:

- **Trigger.** A 7D 01 (our sample link) or 7D 03 (Multitone) message whose u16 seq has **bit 15** set ("pause
  engine", `protocol-7d03.md` section 1) stamps the time (`link.c smp_rx` -> `xfer_wants_pause` -> `ps_stamp`, in the
  MIDI task, before the message is routed). The pause is on while such a message came within the last **2 s**
  (`ACTIVE_FRAMES`). No start or end command; nothing latches, so it can never stay on [R].
- **What it stops** (all UI-task work): the moving lines, the scope's frames (the scope and an overview are closed),
  the routes / DEST / list popups' redraws, the MIXER meters, the wishes record's cells, the matrix's route layout,
  and the system meter's poll (its CPU window and its heap walk under the heap's lock) [R]. The screen shows
  `TRANSFER: ENGINE PAUSED` in a box over the page, never over a stock dialog [R].
- **What it leaves alone:** the sequencer, the audio interrupt (our matrix, LFO4, smoother included), live control's
  pushes, stock's file worker [R]. The gate step `xferpause` (`scripts/emu_xfer_pause.py`) checks that the polls
  stop, the box is drawn, the sequencer's playing word is untouched, and that it ends by itself 2 s after the last
  message [M, emulator, the step's facts].

### 1.2 Who sets bit 15 during an install

- **The web manager: yes.** `MultitoneFw.createManager().install` runs inside `transfer()`, which sets
  `seq | 0x8000` on every message while `o.pause !== false` (the default) [R, `third_party/multitone/site/multitone-fw.js`].
- **`mt_cli.py`: no.** Its link (`stock7_cli.Link`) counts seq from 1 upward and never sets bit 15 on purpose; an
  install is about 8,800 messages, so the counter never reaches 0x8000 [R]. **A CLI install pauses nothing today.**

### 1.3 Where the install's work runs, and what competes with it

| piece | runs in | read |
|---|---|---|
| WRITE: one 512 B block write `0x4012CA60`, then the reply | the **MIDI task, prio 7** (higher number runs first) | [R] `guestrx.c do_write`; task priorities `coldfire-tasks.md` |
| the block driver's lock | `0x400015a0(0x4667BD00)` around every read and write; stock's MmcFs writes (the file worker, **prio 2**) take the same lock | [R] disassembly at `0x4012CAB2`; `s1rx.c`, `lock.md` |
| the reply | stock's `SYSEX_SEND 0x401236D2` called directly (`MT_SEND`): it can spin or wait in the MIDI task when stock's USB IN ring or its 32 transfer descriptors are full. The 7D 01 replies have the black box's guard (`ubx_send_ok`); the 7D 03 replies do not | [R] `guestrx.c` 1080, `link.c` 3716; `usb-stall.md` case (a) [M] |
| END: every sector read back (up to 14,335) and checked | the MIDI task, one request, no messages meanwhile | [R] |
| our UI work (what the pause skips) | the UI task, **below** the MIDI task | [R] |
| our audio-rate work (matrix 10.7..14.6 %, smoother 8.8 %, ...: about 30-35 % of all ColdFire time that stock does not do) | the audio interrupt, above every task | [M] on the DN2, `cpu-look-2026-11-28.md` |
| live control's pushes (jank, the web manager's LIVE pages) | the UI task; each takes a USB IN descriptor | [R]; 30 pushes leave none [M] `usb-stall.md` |

Two consequences [E]:

1. Skipping UI-task work does **not** give the receiver CPU directly: the MIDI task already runs before the UI task.
   It helps only the tasks below (the file worker, prio 2), and through them a WRITE that waits for the block
   driver's lock held by the file worker (a priority inversion; whether stock's lock lends priority is not read).
2. **END runs unpaused.** While END reads back the slot (seconds), the host sends nothing, so the 2 s window ends
   in the middle of the heaviest step.

### 1.4 The break-offs ("no answer to command 3", 2026-11-30)

The cause is **not measured**. Candidates, each with what would name it:

| candidate | how it would show | read by |
|---|---|---|
| the reply waits or is lost in stock's sender (IN ring / descriptors full: live-control pushes, a host reading IN slowly) | the black box's send counters, the WAIT fields; the request was written (the next WRITE is "the sector just written", taken again) | `usbbox.c` (records the storage lock's owner too) |
| the WRITE waits on the block driver's lock held by the file worker (prio 2) starved by the UI task + audio interrupt | the black box: `0x4667BD00`'s owner = the file worker while MIDI BUSY ages | same |
| one slow eMMC write (the card's housekeeping) longer than the host's 3 s | a single long gap, the lock owned by the MIDI task itself | per-WRITE timings on the host |
| USB receive itself (stock's parser waiting inside the interrupt, `usb-stall.md` cause 1) | BLK near 1,024, WAIT SX / WAIT BLK; then a power cycle is needed | same |

## 2. What stock 1.12 does during a transfer

- **The DN2 has no sample transfer in stock.** Its RPC list advertises no `FsSample*` opcode and the class that
  serves them on the Digitakt II has no trace in DN2 1.11 [R, `midi-rpc-dispatch.md`, `drive-storage-research.md`].
  "Like we do when we transfer samples" is therefore **Wishes' own** transfer pause (1.1), not a stock mode.
- **Elektron Transfer's preset / project / kit transfers** (the `Data*` RPCs) have no screen of their own in the
  image's strings: only RPC error texts (`File transfer is inactive`, `No transfer is active`, ...) [R, strings of
  section 3]. Whether stock changes anything else during them: not read.
- **The SysEx dump receive** (`SYSEX DUMP RECEPTION`, `SysexReceiveMenuView`, `Received KIT %d`) is a menu the user
  opens in SETTINGS, not a mode a host starts [R, strings / RTTI].
- **The OS upgrade over USB** is stock's one real "transfer mode" and the closest relative of a slot install:
  - `OsUpgradeStart` (`0x4012989E`) only sets `OsUpgradeState +4 = 1` [R]; its RPC handler posts a job to the main
    application (`0x40129C56`, the kernel's SITE 2 at `0x4012681C`) whose invoker `0x4012A256` builds the
    `OsUpgradeMenuView` (`0x401BF7E8` -> `0x401092F0`) and hands it to the screen (`0x4011D9FE`) [R].
  - From then on that view is **the screen's only view** ("OS UPGRADE / Waiting for SysEx / Receiving" and its
    progress) [M, emulator, `scripts/emu_dialogs.py`, `rec.c` UPGRADE_VTABLE note]; keys go to its
    `consumeKeyEvent` (`CANCEL OS UPGRADE?`), the end asks `UPGRADE OS NOW?` and then `performFlashInBackground`
    writes the NOR [R, RTTI names].
  - Whether it stops the sequencer or mutes: **not read**. Cheap to measure: `emu_dialogs.py` already drives
    Start + Write; reading the sequencer's playing word (`0x42C5B918`, as `emu_xfer_pause.py` does) during it
    answers it in one run.
  - **Not reusable for an install.** The view is bound to `OsUpgradeState` and its end path flashes the NOR; a
    Wishes guest refuses `OsUpgradeStart` on purpose (kernel site U). Opening it with a forged state, or answering its
    questions for it, is brick-adjacent: proposed **no** (and it would need the User's OK even as an idea).
- **Stock's own progress bar** (the SAVING bar, class `0x4020734C`) exists and our code already recognises it
  (`rec.c PROGRESS_VTABLE`) [R]. Borrowing it for the install's progress would look like stock; how to drive it
  without stock's save behind it is not read.

**Conclusion:** there is no stock "transfer mode" to call that fits. The proposal reuses **our** transfer pause and
takes from stock only the shape of the OS upgrade: one screen for the whole install, a progress, and the end message.

## 3. Proposal: what the receiver does from BEGIN to END

### 3.1 The states (the receiver's own, no new command)

| state | entered by | the pause | the screen |
|---|---|---|---|
| IDLE | power-on, the end of the others | off (unless bit 15 as today) | the page |
| INSTALLING | BEGIN / BEGIN2 taken (`rx_on = 1`) | on | `INSTALLING SLOT n` and `42 %` (`rx_next / rx_len`) |
| CHECKING | END received, its read-back running | on | `CHECKING SLOT n` |
| DONE / FAILED | END's answer (status 0 / not 0), a WRITE that fails (`rx_on = 0`), or the timeout below | off after **2 s** | `INSTALLED` / `INSTALL FAILED` for those 2 s |

### 3.2 It never stays paused

- The pause is a **condition read every UI pass**, never a latch (as `ps_poll` today):
  `on = (rx_on && now - last_7D03 < 10 s) || end_running || bit15_within_2s`.
- `last_7D03` is stamped by every 7D 03 message (any command, bit 15 or not) and once more when END finishes, so a
  long END never drops the pause halfway, and a host that vanishes mid-install releases it **10 s** after its last
  message (the host's own give-up is 4 tries x 3 s = 12 s; 10 s keeps the DN2 first).
- `rx_on` itself stays as the protocol defines it (a later WRITE of the same install may still come); only the pause
  and the screen end. A power cycle clears everything (`.data`).
- A stock dialog (`wr_dialog_up`), an OS upgrade (`mtr_upgrading`) or ERASE MOD DATA keep their priority: the box is
  never drawn over them (as today).

### 3.3 What is paused (tiers: the User picks, question 1)

| tier | what | effect on sound | expected benefit [E] |
|---|---|---|---|
| **A** (today's pause, extended) | the UI work of 1.1, **plus live control's pushes** (held, the next one sends the current state) and the meter | none | fewer USB IN descriptors taken while the receiver replies; the file worker gets its turn, so the block lock is free sooner |
| **B** | A + our audio-rate extras held at their current values: the matrix's routes (`mx_eval`), LFO4 / cascades | modulation freezes on its last value until the end | the largest single slice of ours (10-15 % of the CPU) back for every task |
| **C** | B + stock's sequencer stopped through its own STOP (as the STOP key does) | the music stops | everything stock does during playback; nearer to "an install is maintenance" |

Not proposed: muting or stopping stock's DSP audio path (no ColdFire time won, the DSP is separate), anything in the
NOR or OS-upgrade path.

The CLI: `mt_cli.py install` sets bit 15 on every message of an install (as the web manager), so both hosts behave the
same even on an older receiver that only knows the bit.

### 3.4 Implementation sketch (stage 2, after the answers)

- `guestrx.c`: stamp `last_7D03` on every 7D 03 message; `end_running` around `cmd_end`; expose
  `mt_rx_progress(&slot, &done, &total, &phase)` (RAM reads only).
- `pause.c`: `ps_poll` takes the receiver's condition beside bit 15; `ps_draw` draws the install's lines when the
  receiver is the reason (one box, same place as today).
- live control: `lc_push` returns 0 while `ps_on` (a skipped push is already handled: the next push carries state).
- tier B/C only if chosen: the matrix's hold flag read in the audio interrupt (one load and branch); STOP through the
  transport the live control's TRANSPORT command already uses.
- `scripts/mt_cli.py` / `stock7_cli.Link`: a `pause` flag that ORs 0x8000 into seq.
- Gate: extend `xferpause` (an install's BEGIN, WRITEs, a slow END, a vanished host: the 10 s release; no fault; the
  screen back exactly); the receiver's own install step (`slotchk` / the install snapshot) unchanged. Relevant steps
  only before the merge (no full gate per feature).

## 4. Expected effect (to be measured, none of it is)

- **Speed.** An install is one request at a time, so its time is about 8,800 x (USB round trip + one block write +
  the MIDI task's wait). Every millisecond per WRITE is about 9 s per install. Tier A changes little of that directly
  (1.3, consequence 1) [E]; tier B gives back 10-15 % of the CPU to every task [E from M]. Measure: `mt_cli.py`'s
  per-WRITE time (min / median / max) with the pause off and on, same DN2, same project.
- **Reliability.** Depends on which cause of 1.4 it is. Tier A removes the live-control pushes' share of the IN
  descriptors and helps a lock held by the file worker; it does nothing for a slow eMMC write or the parser's leak.
  Measure first: one install with the black box read after a break-off names the cause.

## 5. Open questions for the User

1. **What should stop during an install?** A: our screen work and live-control pushes only, the sound untouched
   (recommended to start) / B: also freeze our modulation (matrix, LFO4) on its current values / C: also stop the
   sequencer (stock's STOP).
2. **Who decides?** The firmware pauses for every install, whatever the host sends (recommended) / only when the host
   asks (bit 15, today's rule; `mt_cli.py` gets the flag either way).
3. **The screen during an install?** Our box with the slot, the percent, CHECKING and INSTALLED / FAILED
   (recommended) / keep `TRANSFER: ENGINE PAUSED` / try stock's own progress-bar look.
4. **Measure before building?** Claude times the WRITEs and reads the black box during one install on the DN2 when it
   is free (about 10 minutes, nothing flashed; recommended) / build tier A straight away.
5. **Stock's OS upgrade and the sequencer:** measure in the emulator whether stock stops the sequencer during an
   OS upgrade, to copy it exactly (one emulator run) / not needed.
