# The debug monitor: a debugger inside the DN2 (stages 1 to 3, 2026-11-28)

The User, 2026-11-28: a real debugger entry inside the DN2 for Claude, on the existing test channel (SysEx 7D, `csrc/devtest`),
a few generic primitives and, next to them, convenience reads that live **in the unit**: `DUMP id`, a CPU stack trace, the
last fault. Context: `remote-debug-plan.md`. This is the design, what is built and proven, and what is not.

Marks: **[R]** read in our code or docs, **[M]** measured here (emulator, assembler, section-7 builder, gate steps), **[I]**
inferred, **[U]** unverified until the unit or the stated step, **[D]** design only.

## 0. Status

| part | state |
|---|---|
| ColdFire: PEEK anywhere readable, POKE with a region selector, CALL, LOG, the DUMP framework, DUMPs `DIR STATE LINK TASKS STACK FAULT` | built (`csrc/devtest/monitor.c`, `dumps.c`, `monitor.h`); 101 checks pass (2026-12-12) on a ColdFire V4e core through the host API (`scripts/emu_monitor.py`) **[M]**; in the build, not on the unit |
| The fault record: a hook at stock 1.12's exception reporter, RAM only | built (`fault.S`, `fault.c`); proven on the real OS 1.12 image in the emulator (`scripts/emu_fault_record.py`, 15 checks) **[M]** |
| Gate steps on a scratch image (never for flashing): preflight, code-fresh, rebuild, dsp-identity, hwrules, symbols, coldfire, overbridge, **rammap, boot, engine** | all PASS on the build with the monitor and the fault hook **[M]** (section 7) |
| Host API `mon_info peek_any peek_many select_region poke call dump dsp_peek dsp_regs dsp_stack mon_log`; simulator model of command 80 | built (`tools/dn2tools`, `sim_monitor.py`); 81 tests pass **[M]** |
| **DSP peek, stack and registers** (kinds 0, 1, 2) | built and run in the SHARC runner (`mbxdsp`, section 5): **398 B** of code at `0x2E0200`, **0 B** in `smp.asm` and `entry_mark.asm` (jumps in place of existing instructions); section 7 **1,073 B free** of 1,505 (432 B used); answers travel in the sample link's idle packet (`MBX_MAGIC`); not on the unit **[U]** |
| PCSTK | the registers `PCSTKP PCSTK LADDR CURLCNTR` **read only** (kind 2); the stack walk by writing `PCSTKP` is dropped (it would have moved the PC stack) |
| Bus-error guard for unmapped peripheral reads | dropped (the User, 2026-11-28: the `sensitive` flag only) |

## 1. Wire format: command 80 `MONITOR`

One command number, nine sub-commands (the test channel's framing, `remote-ui-protocol.md`; replies carry a status, data at
most 156 bytes). 80 is free in `link.c smp_rx` [R]; BUILDINFO capability bit 13 `MON`. **REMOTE CONTROL OFF: the whole command
answers status 7.** Statuses: 2 bad arguments, 3 not armed, 4 refused, 5 busy, 6 outside the allowed range, 7 REMOTE CONTROL off,
**8 no region selected (POKE)**.

| sub | name | request args | reply data | needs |
|---|---|---|---|---|
| 0 | INFO | | `'MON1', u8 proto 1, u8 max_peek 148, u16 caps (bit 0 PEEK 1 POKE 2 CALL 3 DUMP 4 DSP 5 LOG 6 SELECT), u8 dumps, u8 dsp, u32 call state, u32 call seq, u8 n regions, n x (u8 id, u8 flags, name[8])` | |
| 1 | PEEK | `u8 flags (bit 0 sensitive ok), u8 n (1..8), n x (u32 address, u8 length 1..148)` | `u8 n, n x (u8 status 0/4/6/9, u8 length, bytes)` | |
| 8 | SELECT | `u8 region id (0 clears)` | `u8 id, u8 flags, u8 n, n x (u32 lo, u32 hi)` | armed + destructive |
| 2 | POKE | `u8 length 1..16, u8 0, u32 address, bytes` | `u32 address, u8 length, the old bytes` | armed + destructive + the region selected |
| 3 | CALL | `u8 nargs 0..4, u32 function, nargs x u32` | `u8 state (1 queued), u32 seq` | armed + destructive |
| 4 | CALLRES | | `u8 state, u32 seq, u32 d0, u32 a0, u32 ticks (132 MHz), u32 age (panel ticks)` | |
| 5 | DUMP | `u8 id, u8 arg, u8 chunk, u8 flags (bit 0 build again)` | `u8 id, u8 chunks, u16 length, u8 chunk, u8 bytes, u32 hash, bytes (<= 128)` | |
| 6 | DSP | `u8 op: 0 status, 1 request (u8 kind 0 memory / 1 stack / 2 registers, u32 address, u8 words 1..7), 2 read` | `u32 seq` (read: + the seq it answers and 7 words) | the DSP peek in the build (INFO `dsp`; status 2 without) |
| 7 | LOG | `u32 since` | `u32 total, u32 first, u8 n (<= 8), n x (u32 tick, u8 kind, u32 address, u32 value)` | |

Four generic primitives (PEEK, POKE, CALL, the DSP peek) and, in the unit, the read layer (DUMP). INFO, CALLRES, LOG read the
monitor's own state.

**TRACE.** Every action is in the existing ring (kinds 10 `POKE` (a bytes, b address low 16), 11 `CALL`, 12 `CALLEND`, 13 `MONREF`
(a sub-command, b why: 1 range, 2 not armed, 3 not destructive, 4 sensitive/never-read, 5 never-writable), 14 `SELECT`
(a region)). The ring's `b` is 16 bits; the full address and value are in the monitor's 32-entry **LOG** (sub 7).

**Large reads.** 8 ranges and 151 reply bytes a request: `peek_many` packs scattered words; `peek_any` reads a long range in
148-byte blocks with a window of 4 requests in flight (`Unit.call_many` / `exchange_many`). **[M, guest instructions]** PEEK of
148 bytes 1,231, 8 ranges 979. Replies stay at 148 bytes (the User): `rp` is 160 bytes, `tx` 192, and stock's sender cuts a message
into 144-byte chunks, each a transfer descriptor of the 32 shared ones (`usb-stall.md`). **[U]** the USB round trip and so the
bytes a second; the window of 4 is a safe guess (4 of 32 descriptors). Measure 64 KB at windows 1, 2, 4, 8 on the unit
(read only) before relying on a figure.

## 2. Safety rules

### 2.1 Arming
POKE, CALL and SELECT need the existing handshake with the destructive flag, checked first (status 3, then 4), each refreshing the
auto-disarm clock. PEEK, DUMP, INFO, CALLRES, LOG need no arming; they need REMOTE CONTROL ON. A CALL queued and then disarmed is
cancelled, not run. Every positive in the emulator proof has its control beside it.

### 2.2 What may be read (`rd_class`)
| range | class |
|---|---|
| `0x40000000..0x48000000` SDRAM, `0x80000000..0x80010000` SRAM, `0x4E6E7100..0x4E6E8100` TDM window | readable |
| MBAR blocks our code already reads with no side effect: DMA timers `0xFC070000..`, INTC0/1 below their IACK, eDMA `0xFC044000..0xFC046000`, USB device `0xFC0B0000..0xFC0B1000` | readable |
| the rest of MBAR `0xFC000000..0xFC100000` | **sensitive**: only with `sensitive=True` (status 9 otherwise): a read can pop a FIFO (DSPI POPR `0xFC05C038`...) or clear a flag |
| eSDHC data port `0xFC0CC020..24`; INTC0/1 SWIACK and L1..L7IACK `0xFC0480E0..`, `0xFC04C0E0..` | **never** (status 4, flag or not): the +Drive controller's FIFO; an IACK read acknowledges an interrupt |
| anything else | refused (status 6) |

The eSDHC base is from our own code's use of `0xFC0CC000/24` [R]; that it is the MCF5441x eSDHC with `DATPORT` at +0x20 is from
that family's manual, not in this repo **[I]**. **Not covered:** a read inside a mapped MBAR block at an offset its module does not
decode may raise a bus error on the unit (the emulator stops instead, so it cannot be proven here). No guard (the User): the
`sensitive` flag is the only way into the unknown blocks; the first use on the unit is one register at a time, with a go.

### 2.3 What may be written: regions and the never-writable list
POKE writes 1..16 bytes (1, 2, 4 aligned: one access; else bytes with interrupts masked) **only inside the region the host selected**
(`SELECT`, sub 8), while armed with the destructive flag. **One region at a time** (a new select replaces the old). **The selection
ends** at DISARM (it belongs to one arm: `dt_arm_gen`), at the auto-disarm and REMOTE CONTROL off (the arm ends), and **60 s after the
select or the last poke**. A poke outside it: status 6; none selected or expired: status 8; both proven with the memory unchanged.

| id | region | ranges | flags |
|---|---|---|---|
| 1 | `SCRATCH` | the last 256 bytes of the monitor's own RAM | |
| 2 | `STOCKRAM` | stock's BSS and heap `0x402FC000..0x466B74D0`, **without** the three project objects below: `[0x402FC000,0x4121998C)`, `[0x423F890C,0x42432A00)`, `[0x42432C00,0x466B74D0)` | reboot risk, may hold saved objects not listed (songs, settings) |
| 3 | `SRAM` | stock's fast SRAM `0x80000000..0x80010000` | reboot risk |
| 4 | `KITS` | 128 kits x 23,921 B from `0x4210D08C` | **saved** |
| 5 | `PATTERNS` | 128 patterns x 122,478 B from `0x4121998C` (ends where the kits begin) | **saved** |
| 6 | `PROJECT` | the project settings object `0x42432A00..0x42432C00` (the UI track, song, mode, quantise live at `0x42432A61..`) | **saved** |

`saved` = the select reply and `MonInfo.regions[].saved` say: **the next SAVE may write what is poked there to the +Drive**. The pattern
and kit sizes and counts are `csrc/livectl/seq.c`'s; 128 x 122,478 lands exactly on the kits' start **[M]**; the project object's
extent (0x200 bytes round `+0x...A61`) and "128 kits" are **[I]**.

**The never-writable list** (`monitor.c nevers[]`, checked FIRST, whatever is selected, status 4): `0x00000000..0x40000000` (flash,
its XIP window, the boot ROM, the bootstrap and recovery area: **[I]** the ranges below SDRAM are not mapped in the repo's notes;
the whole window is refused), stock's image and vectors `0x40000000..0x402FC000`, **our chunk including its `.data`** (the arm state, the
switches, this monitor's own words: `[__image_start, __image_end)`), the mods' RAM above stock's BSS (`0x466B74D0..0x48000000`, the
profiler, the wishes record, SAFE MODE, Multitone, the fault record, the monitor's state: everything but `SCRATCH`), the aliases and DMA windows
(`0x48000000..0x80000000`) and **everything above the SRAM** (`0x80010000..0xFFFFFFFF`: all peripherals: eSDHC, the flash controller, DMA,
the interrupt controllers). A range that wraps or touches the last byte is refused. The regions all lie inside SDRAM or the SRAM, so
**no region reaches a peripheral or the flash even if `nevers[]` had an error**; `nevers[]` is also checked against every region by test.
Proven **[M]**: with each region selected in turn, **23 never-writable probes** (flash, the bootstrap area, stock's vectors, code and last
rodata bytes, our code and data and chunk end, the mods' RAM, the profiler's ring and state, the monitor's own state, SDRAM's last word,
the TDM window, past the SRAM, the eSDHC data port, a DMA timer, the interrupt controller's mask, the eDMA, the USB controller, the last
bytes of the address space, a wrapping address) are refused (status 4) with every mapped one unchanged; and each region's edge words are
writable while the words just outside are refused.

**What a bad poke can do:** crash or reboot the unit. It cannot brick it: nothing the monitor can write is flash, the boot window or a
peripheral, and a boot from reset reads the flash image, not RAM. In `STOCKRAM` and the project regions it can leave a bad value that
stock later writes to the +Drive: treated as user data, the same as a key press.

### 2.4 CALL
`CALL f(a0..a3)`: `f` even and inside stock's image or our text; at most 4 words, cdecl, result in `d0` (a returned pointer too: `a0` is read apart).
Queued by the MIDI task, **run by the UI task** in `dt_poll` (a UI pass), in task context with the mask at 0: never inside an interrupt.
One at a time (status 5). `d0 d1 a0 a1` are the callee's, the rest it keeps. **FPU registers are not saved [U]** (the context switch
`0x40000410` saves integer registers only [R]): call integer functions. **No timeout, and it cannot have one:** a function that never
returns hangs the UI task (the audio runs on); `CALLRES` shows state 2 with a growing age, `ch.call` raises `TimeoutError`, the unit
needs a power cycle. Every CALL is in TRACE and the LOG.

## 3. The DUMP layer

`DUMP id arg`: the unit runs the dump function in the MIDI task into `mon->dbuf`, then serves it in 128-byte chunks (chunk 0 or flag
bit 0 builds; later chunks serve the copy; the hash is in every chunk). **Reads only, no locks, bounded, never in an interrupt.**
The block is self-describing: 12 bytes (`'DMP1', id, arg, fields, bad, u16 table bytes, u16 value bytes`), the field table (18 bytes a
field: `name[8], type, width, count, address, stride`), then the values (big-endian). Types uint, int, hex, text, ptr; `| 0x80` computed
(no memory behind the value; a non-zero `address` is where its source is). Element `i` came from `address + i * (stride or width)`;
`bad` counts refused reads (those values are 0). `ch.dump(id_or_name, arg=0) -> Dump`: `.get(name).values`, `.addresses()`, `.as_dict()`.

| id | name | fields (stage 2) | build cost (guest instr) |
|---|---|---|---|
| 0 | DIR | `id[]`, `name[]` | |
| 1 | STATE | `frames tick kit mtype[16]` (each with its address kit + 52 + 1163 t + 0xDE) `insert[32] panel[7] fbfront fbback remote armed cstate` | 12,985 |
| 2 | LINK | `frames holdoff linklen reply[8] framehd[16] tdmrx[16]` (the addresses `link_capture.py` reads) | 13,834 |
| 3 | TASKS | 14 tasks: `tcb sp sr pc stacklo stacksz used`, `running` | 68,098 |
| 4 | STACK (arg = task index) | `regs[16] sr pc frame stacklo stackhi used btpc[] btkind[] rawstack[64]` | 65,204 |
| 5 | FAULT | `present`; if present: `count frames tcb frame spentry fhdr vector sr pc d0d1a0a1 regs[11] stackat rawstack[64]` | |

**ColdFire cost [M, `-Os`, the build's flags]:** `monitor.o` 3,412 B, `dumps.o` 4,625 B, `devtest.c` +128 B, `fault.c` + `fault.S` 338 B: about 8.5 KB. The
`.syx` the build made went from 2,083,630 to 2,088,882 bytes (+5,252) for monitor + dumps + fault: **8,270 B of the 2 MiB USB image
are left** [M]. The monitor's RAM is 16 KB at `PROF_RAM + 0xC1000`, inside the profiler's registered extent (`rammap` PASS, section 7).

**STATE is the seed.** Stage 2 holds only fields whose address is a stock address measured on 1.12 or a `devtest.c` symbol. The voice
slots, mute/level, pattern/kit/project, transport, PARA / FILTER 2 / VOICE BUDGET flags, the meter, watchdog fires, Multitone healthy: each is
one `dd_mem` line once its address is checked on the build (they exist in `waverider_code.json`'s `layout`). [D]

### 3.1 TASKS and STACK
The context switch (`0x40000410` in 1.12, disassembled **[M]**: `moveml d0-sp,12(a0)`, a0 fixed at +44) stores `d0..d7, a0..a7` at TCB
`+12..+75`, **a7 at +72**, pointing at the resume frame (long 0: format/status/vector/**SR**; long 1: **PC**). The running task is the word at
`0x4664BCDC`. The task table in `dumps.c` is `coldfire-tasks.md`'s (TCB, stack, size) **+ 0x1000**; the emulator's boot log of the real 1.12
image gave four of the fourteen TCBs and stacks at exactly +0x1000 (prio 0 `0x424398ac`, prio 1 `0x4243d900`, prio 9 `0x4058cee4`, prio 10
`0x4058e604`) **[M]**, plus the running-task word and the MIDI TCB [R]; the other ten are **[I]** by the same shift. `used` is a lower bound
(stacks start zeroed; sampled every 64 bytes, then the last block exactly).
**Certain:** the saved registers, the resume frame's SR and PC, the raw stack words (with their addresses: the host symbolizes them with the
code JSON matched by the BUILDINFO CRC and stock's names). **Strong** (`btkind` 1): the A6 chain, each link 4-aligned, inside the stack,
rising, its return address inside code and right after a call; our build omits frame pointers, so for our code the chain is empty. **Heuristic**
(`btkind` 2): every even word of the live stack (2 KB) that is in code and follows `jsr abs.l / bsr.l / jsr d16(An) / jsr (d8,An,Xn) /
jsr abs.w / bsr.w / jsr (An) / bsr.b`. A stale return address left in a dead slot of the live region passes the same test: the false-positive
rate is **[U]**, to be measured on a real 1.12 snapshot's stacks before a kind-2 line is trusted. The running task (the MIDI task, the one
answering) has no saved context: `running = 1`, no registers invented.

### 3.2 FAULT: the last exception's record
**The address:** the brief's `0x4011ea6a` is OS **1.11's** reporter; in **1.12** it is **`0x4011ed4a`** (it formats `EXCEPTION ... V%02x M%x P%08x`,
prints the frame and 12 stack words and halts; `emu_boot_check.py` hooks the same address; found here by the string's one reference
**[M]**). It is entered by the default handler `0x40001252`, which saved only `d0 d1 a0 a1` below the exception frame and calls the hook it was
given with the frame's address.
**The hook:** the reporter's first three instructions (`lea -56(%sp),%sp ; movem.l %d2-%d3/%a2-%a5,(%sp) ; movea.l 60(%sp),%a2`, 12 bytes) are
replaced by `jmp dt_fault_hook` + 3 NOPs; the hook saves `d2..d7/a2..a6` (still the faulting code's), calls `dt_fault_record(frame, regs)`
(plain C, no library, every pointer checked) and replays the three instructions, then jumps to `0x4011ed56`. The record (88 words at
`PROF_RAM + 0xC0200`, inside the profiler's extent, below the monitor's state): magic, count, audio frames, running TCB, frame, SP at entry, the
frame (format/vector/SR, PC), `d0 d1 a0 a1` from below the frame, the 11 live registers, the 64 stack words above the frame. **RAM only, no
+Drive write.** It survives a soft reset; a power cycle may leave it (that RAM is not initialised at boot [R]). `DUMP FAULT` returns it.
**Proof [M]** (`scripts/emu_fault_record.py`, the real image booted from reset in the emulator, an exception pushed as the CPU pushes it, the stock
default handler entered): the reporter is reached and runs to its `halt` in the control (the same build without the hook) and in the build; **the
reporter's output stream (262 bytes, the characters of the EXCEPTION screen) is byte for byte the control's** and reads `EXCEPTION DS0062V04 M0
P400D1234 ...`; the record holds the frame, `d0 d1 a0 a1`, the 11 live registers and the 64 stack words exactly; the control's block is untouched;
a second fault counts 2; a frame pointer that is not SDRAM records the registers only (`emu_monitor.py`). Not modelled: the real panel's display of
the UART stream (the stream is what draws the screen).
The edit is in `waverider_code.json` (regenerated; `test/test_devtest_fault.py`: the stock bytes, the replay, no other edit touches the reporter).

## 4. Read-path safety
An unreadable element is 0 and counted in `bad`, never faulted; the largest dumps cost about 70,000 guest instructions (a stack is sampled every
64 bytes after one range check); their wall time in the MIDI task is **[U]**.

## 5. The DSP peek and stack read (stage 3)

### 5.1 Design: where the answer goes, and why
Stage 2 found that the SPI reply has no room (our own sample link writes its status in the tail, words 1..4 and 6 are the idle / count / clip words,
the records are Overbridge's) and that the one-change hook in `entry_mark.asm` worked. Of the two paths offered (the TDM idle packet, the link's read-back)
the **TDM idle packet** was chosen: it is a path the sample link already uses for six packet kinds (`POS`, `LV`, `CLIP`, `LK`, `TX`, each in place of one idle packet,
decoded in `link.c smp_tdm`), it does not touch the sampler's state machines (the read-back path is the save's `sstate`), and a lost packet costs a retry only.
- **Request** (ColdFire -> DSP): two words in the pool's READY page after FILTER 2's header (`mbx.pool_off`), sent by a new `mbx` packet in `link.c` (like AMP ON/OFF's
  word; `mbx_take` hands it the monitor's request): word 0 = `seq << 16 | kind << 8 | words`, word 1 = the address. The page is zeroed at boot: word 0 = 0 is "nothing asked".
- **Service** (the DSP, once a block, `wr_mbx`, entered by `entry_mark.asm`'s last JUMP, which is the only edit there: 3 object bytes): a word 0 that is not the last one
  served makes it write the seq and the answer's words, each as its low and high 16 bits, to `MBX_UNITS` (15 words in the link buffer's spare end) and set `MBX_DUE`.
  `words` is the low 3 bits (1..7; 0: the seq alone; never more than the buffer holds).
  - **kind 0** `DM(address) ...` the memory (byte addresses, 4 a word);
  - **kind 1** `DM(I7 + address) ...` the software stack (`I7` at the service point; M7 steps down, so the older frames are above it);
  - **kind 2** the registers `PCSTKP, PCSTK, I6, I7, I12, LADDR, CURLCNTR`, **only read**: no pop, no `PCSTKP` write (stage 1's walk wrote `PCSTKP` and would have left the PC stack
    moved: dropped). The hardware PC stack and loop stack stay as they were; the runner models these reads.
- **Answer** (DSP -> ColdFire): `smp.asm`'s idle / link choice starts with the load of `LK_DUE`; that one instruction became a `JUMP` to `wr_mbx_pkt` (same size: `smp.asm` is
  22,886 bytes before and after). With `MBX_DUE` it builds an `MBX_MAGIC` (`0x5A38`) packet from `MBX_UNITS` (unit 1 the seq, units 2..15 the halves, the common end
  `_loop_done` writes the check), clears `MBX_DUE`, and jumps to the packet's common end (`wr_smp_tx_done`); otherwise it does the displaced load and jumps back
  (`wr_smp_lk_back`). `link.c smp_tdm` hands units 1..15 to the monitor (`mbx_in`); `DSP READ` answers status 5 until the answer's seq is the request's, then the seq and the 7 words. **The answer is held until READ (2026-12-12):** the 2.0 loader's page (`wr_ld`, seq `OUT_TAG` | ST)
  rides the same `MBX_MAGIC` packet every 4th block (~2.7 ms) and replaced every answer before the host's READ (stage 2 M6 on the DN2: status 5 on every peek **[M]**).
  `mbx_in` now drops other packets while an unread answer is there, at most `MBX_HOLD` (750, ~2 s of pages), until READ or a new REQUEST; the peek's seqs stay below
  `0x8000` (`MBX_SEQ_MASK`), so a page is never taken for an answer (`scripts/emu_monitor.py`: a page after every answer, the release after READ, the 750-packet end).
  The packet waits behind a levels, clip or SEND packet (it is an idle-packet kind): at most a few blocks.
- **Host:** `dsp_peek(address, words, kind=)`, `dsp_regs()`, `dsp_stack(words=21)` (the registers and raw stack words from `I7` up with their addresses; `code` lists the words in the
  DSP's code ranges: a heuristic, the raw words are the evidence).

**What it shows, and what it does not.** The DSP **at its service point**: the per-block call in the per-frame handler, once a block. The stack is that handler's
software stack (CALL (db) frames: the caller's frame pointer and return words), not the voice code's, and the hardware PC stack and loop registers as the hook sees
them. A DSP that is hung or never reaches the hook never answers: `READ` stays busy, `dsp_peek` raises, and the evidence is the DSP's own counters (`DUMP LINK`: the block count
in the SPI reply's word 2 stopping, `link_capture.py`).

### 5.2 Bytes **[M, the real section-7 builder]**
| piece | bytes | where |
|---|---|---|
| `mbx.asm`: the service (kinds 0, 1, 2) and `wr_mbx_pkt` | **398** | L1 block 1, `0x2E0200..0x2E0500` (768 B, unclaimed until now; 64 B of NOPs after it), claim added to the registry |
| `smp.asm`: the hook | **0** (a JUMP in place of a load; 22,886 B before and after) | |
| `entry_mark.asm`: the hook | 0 (the last JUMP's target) | |
| **section 7 unpacked** | **1,047,502 B: 1,073 B free** (was 1,505 on `claude/dsp-room`: **432 B used**; the 398 B of code, the rest the stream's block headers) | |

State: six words in the state block (`0x2DE150..0x2DE164`, free; claimed), the answer's units (15 words), `MBX_DUE` and a 7-word register staging in the link buffer's spare end
(`LINK_BUF + 0x340..0x3AC`, claimed through `dnfw.sampler.machines`).
The ColdFire side: `link.c` +24 lines (the request packet, the decode), `monitor.c` +40; the build's `.syx` has room (section 3).

### 5.3 Proof **[M]** (`scripts/sharc_mbx_step.py`, the gate's `mbxdsp` step; 10 runs of 6 blocks on this tree's image)
The runner calls the per-block routine without the handler where `entry_mark`'s hook sits, so the step starts each block with a fresh call of `wr_emark` itself (stopped where it
jumps on to the per-block call: `entry_mark -> wr_mbx -> back`), then runs the block (so `smp.asm`'s own hook and packet are the real code) and reads the TDM transmit pages.
Runs: Q (no request: the base), R0 (no request, `LK_DUE` forced: the displaced load), R1 (3 words of PERC's exp2 table), R2 (7 words of the frame copy), R3 (0 words), R4 (low bits `0xF`: 7 at
most), R5 (the stack, `DM(I7 + 0)`), R6 (the registers), R7 (served once, then a new request), R8 (a request and `LK_DUE` forced).
- every answer is a whole `MBX_MAGIC` packet (tagged, unit 0 the magic, the check right, `MBX_DUE` 0 after it) holding the seq and exactly the words the runner holds there; R5's stack words and R6's
  `I6 I7 I12` are the hook's own, `PCSTKP` the runner's PC stack depth;
- served once: no packet in the blocks after it (R7), a new word 0 is served again;
- **stock unchanged:** every block without an answer has the same transmit page as Q's bit for bit (the idle and, with `LK_DUE` set, the LK packet: the hook's replay), the main mix and the 16
  track buffers of every block, and every word of L1's state (`0x240000..0x2c0000`) but the mailbox's own, are Q's in all runs; the hook gives back R8..R12, I0, I1, I4, I7 (R4 is the displaced load's).
**`sharc:stockout` on the build with the hooks in: PASS** (`ship_gate.py ... --only dsp-identity,stockout`, 932 s: stock machines, the main mix, the tracks, the FX returns, TDM slots 0-13 and
the Overbridge records bit for bit every block; `smp.asm`'s hook runs in it, with no request: the displaced load replayed). `dsp-identity` and `hwrules` (61k instructions in 28 ranges, 534
multifunction words: the new object included) PASS too, with the preflight set, coldfire, overbridge, rammap, boot and engine on the same scratch image (`.syx` never flashed, deleted; its USB
image has 7,563 B left). The full gate is the main session's.

### 5.4 What remains for the unit
The runner proves the code, not the unit: **[U]** that a real request travels (the pool packet, the TDM packet's timing under load, `INS_REPEAT` copies of the request: the duplicate arrivals re-decode the
same word 0 and are ignored by the `LAST` test), the reply latency (a few blocks plus the packet's turn), the I-cache and PM effects of code at `0x2E0200`, and that reading `PCSTKP`/`PCSTK`/`LADDR`/`CURLCNTR` on the
silicon has no side effect (the manual says they are plain reads; the runner models them). Measure on the unit: `dsp_regs()`, `dsp_peek` of a known table, `dsp_stack()` while playing, read only, with a go.

## 6. Host API (exact names, `tools/dn2tools`)
`TestChannel(unit)`; each calls `require("MON")` first.

| name | returns | notes |
|---|---|---|
| `mon_info()` | `MonInfo(proto, max_peek, caps, dumps, dsp, call_state, call_seq, regions)` | `.has("POKE")`, `.region("KITS")` |
| `peek_any(address, length, *, sensitive=False, window=4)` | `bytes` | 148-byte blocks, `window` in flight |
| `peek_many([(address, length), ...], *, sensitive=False)` | `list[bytes]` | scattered words, 8 ranges / 151 bytes a request |
| `select_region(name)` | `RegionInfo(id, flags, name, ranges)` (`.saved`) | armed destructive; `"NONE"` clears; ends with the arm / 60 s |
| `poke(address, data)` | old bytes | **refused here** (ValueError) when no region is selected or the address is outside it; then status 3 / 4 / 6 / 8 |
| `call(function, *args, timeout_s=2.0)` | `CallResult(state, seq, d0, a0, ticks, age)` | `TimeoutError` if it does not return |
| `dump(id_or_name, arg=0)` | `Dump` | `DIR STATE LINK TASKS STACK FAULT` |
| `dsp_peek(address, words=1, *, kind=0, timeout_s=1.0)` | `list[int]` | kind 0 memory, 1 `DM(I7 + address)`, 2 the registers; status 5 until answered |
| `dsp_regs()` | `{pcstkp, pcstk, i6, i7, i12, laddr, curlcntr}` | read only |
| `dsp_stack(words=21)` | `{regs, stack: [(address, word)], code: [...]}` | the DSP's stack at its service point only |
| `mon_log(since=0)` | `(next_since, [MonLogEntry])` | |

`sim_channel.py` now models command 80 (`sim_monitor.py`: the same sub-commands, statuses, arming, regions, never list, selection expiry, dumps, a DSP
dictionary; faults `no_mon`, `no_dsp`): `dn2test shell` runs against the simulator. Its region and never tables are checked against the firmware's source
(`tests/test_sim_monitor.py`). For the firmware itself: `scripts/emu_monitor.py`'s `EmuUnit`, a `Unit` on the ColdFire emulator.

## 7. Proof **[M]**
- **`scripts/emu_monitor.py`** (the real `devtest.c`, `whitelist.c`, `monitor.c`, `dumps.c`, `fault.c` linked as the build links them, a ColdFire V4e core, the
  host API driving it): 93 checks, each positive with its control. POKE: refused unarmed / armed-not-destructive / no region / after DISARM / a new ARM /
  after 61 s; accepted in each region with the region selected; refused in another region, across a region's end, in the project objects while `STOCKRAM`
  is selected; the 23-probe never list in all six regions; `SAVE` flag in the reply. PEEK, CALL, TRACE/LOG, DUMP DIR/STATE/LINK/TASKS/STACK/FAULT, REMOTE
  CONTROL off as in stage 1; the fake link and DSP of the DSP peek (request packet, answer packet, `dsp_peek`, `dsp_regs`, `dsp_stack`); a build without it answers status 2.
- **`scripts/emu_fault_record.py`**: section 3.2.
- **Gate steps on a scratch image** (`.syx` built by `dnfw mods apply` from this tree, in the bench container at 4 CPUs / 12 GiB, nice 19, never flashed, deleted):
  `ship_gate.py ... --only preflight,code-fresh,rebuild,dsp-identity,hwrules,symbols,coldfire,overbridge,rammap` **PASS** (incl. "our RAM clear of what stock 1.12 writes:
  21 chunks and run-time areas"), `--only preflight,code-fresh,rebuild,boot,engine` **PASS** ("booted and drew its UI, no fault"; "engine + LOAD/SAVE: evaluator clean, CODE intact").
  (`safeboot`, `machines`, `fuzz` and the rest of the brick-risk list were not run: the brief named boot and engine.)
- **Tests:** `tools/dn2tools/tests/test_monitor.py`, `test_sim_monitor.py` (81 pass with the rest of dn2tools), `test/test_devtest_fault.py`. Pre-existing failures on the
  unchanged tree, not touched: `test_devtest_usbcfg` (a `jump.c` text), `test_f2_saves_what_it_uses...`, `test_dsp_claims[multitone STOCK_LEN]`.

**Not modelled by the emulator:** the OS image's tasks (the TASKS addresses are seeded from the document; four were seen in the boot log), the audio interrupt, USB, a
bus error, DMA timer 0 (`CALLRES.ticks` is computed on a counter held at 0), the panel's use of the UART stream, the SHARC (but the step above).

## 8. What remains, and open questions
1. **On the unit (a go each, read only):** `dsp_regs()`, a `dsp_peek` of a known table, `dsp_stack()` while playing, `DUMP LINK` beside them (5.4); the first sensitive MBAR read, one register
   at a time (2.2); the TCB table's other ten tasks on a snapshot (3.1); the false-positive rate of the ColdFire stack scan on real stacks (3.1); the USB bytes a second for `peek_any` (1).
2. **`sharc:stockout` and the full gate** are the main session's, with this build (the step `mbxdsp` and the monitor's emulator proofs are the ones for this change).
3. **The project regions' extents** (`KITS` 128, `PROJECT` 0x200 around the settings object) and `STOCKRAM`'s `F_OTHER` (songs and other saved objects are in it): split further, or accept?
4. **A DSP peek answer in a lower-priority packet:** it waits behind a levels, clip or SEND packet; if that matters under heavy sample traffic, the answer can take the packet first (a one-line
   order change in `idle_or_link`'s neighbours).
