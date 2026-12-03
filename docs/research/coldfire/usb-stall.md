# The USB SysEx stall (2026-11-26)

**The report.** The DN2 sometimes stops answering USB SysEx while its USB MIDI port stays listed on the host
(2026-11-25 around 13:12 and 15:07, and once more; at 15:07 only a power cycle brought it back). Tools on the port:
the web manager (Chrome WebMIDI), jank (ESP32-S3 USB host, live control), flash_cli / remote_yes / dn2tools (the test
channel). Which were open at each stall is not known.

**Already found (host side).** Some silences were the web manager attaching twice to the port and taking another
session's reply (fixed in the manager: random first request ids). That does not explain a stall that needs a power
cycle.

`[D]` read from the disassembly of stock 1.12, `[M]` measured in the emulator (`scripts/emu_usb_stall.py`, stock's own
code), `[U]` not verified (needs the unit).

## The USB device path in stock 1.12 [D]

The controller is the ColdFire's USB OTG (EHCI-style device mode, registers at `0xfc0b0140..`): queue heads at
`0x80000000` (endpoint 1 OUT = queue head 2, endpoint 1 IN = 3; stock's own indexes 1 and 5), **32 transfer
descriptors (dTD) at `0x80000200`** shared by both directions (free list `0x4058f364`, next at +52), 8 more for the
short real-time messages at `0x8000db40`.

| piece | where | what it does |
|---|---|---|
| interrupt, top half | vector 134 | latches USBSTS into `0x4058f284`, forces the bottom half |
| bottom half | `0x40006e9a` (rte at `0x40007102`) | bus reset (bit 6) `0x40006dba`; setup packets; every completed dTD (its callback); the controller's timer (bit 24): the callbacks registered by `0x40006888` |
| send | `0x40004734`, under the writer mutex `0x4664bde4` (SYSEX_SEND `0x401236d2` cuts a message into 144-byte chunks) | drops the message unless `0x4058f220 == 1` and ENDPTCTRL1 `0xfc0b01c4 != 0`; packs it into the 4,096-byte ring `0x4e6cc000` (write offset `0x4058f228`); **busy-spins** while the ring would overflow (`0x400047a2`: queued `0x4058f224` + this message > 4,091; `0x40004774`: a message over 47 bytes near the ring's end); one dTD a chunk from the pool `0x400057b8`, which **waits** on `0x4058f350` when none is free |
| send done | `0x400041a8` | queued -= the bytes sent |
| the watchdog | `0x400042ba`, every tick of the controller's timer | a pending IN dTD older than 400 microframes (50 ms) while nothing completed for 50 ms: `0x4058f220 = 0` (every later send dropped) and endpoint 1 IN flushed; back to 1 once ENDPTNAK shows the host polling IN again; then re-posts the OUT dTDs |
| flush done | `0x4000713e`, the prio-10 task's 4 ms tick | ENDPTFLUSH clear: the flushed dTDs retired (their callbacks: queued -= their bytes) and freed |
| receive | dTD done `0x40004292` -> `0x40004504` (cables 0 / 1) -> **the parser `0x4011f3c0`, in the bottom half** | MIDI bytes -> messages; a SysEx in 160-byte blocks (1,024 at `0x4664e810`, a bitmap at `0x4664c384`, a 151-byte payload each, chained at +4); a whole SysEx posted to the MIDI task's queue `0x445f03e0`, counted down on `0x4664c37c` (128) |
| MIDI task | prio 7, TCB `0x445e7764`, loop `0x40120a02` | waits on `0x445f03b8`; takes a message, copies it (`0x4011f234`, up to 128 KB), routes it (our `smp_rx` first, then stock's SysEx router and RPC dispatcher), **then** releases its blocks (`0x4011f1b8`: bitmap bits cleared, `0x4664c804` and `0x4664c37c` posted) |
| RPC jobs | e.g. OsUpgradeWrite `0x40129c56`, Screenshot | post a job to the main application and wait (`0x4000141a`, no timeout) for its answer |
| bus reset | `0x40006dba` | flushes every endpoint, disables ENDPTCTRL1..3, re-initialises the dTD pool; the next SET_CONFIGURATION (`0x400044b8` -> `0x400043e2`) zeroes queued, the ring, the OUT count and registers a new watchdog (`0x4058f214` changes) |

Waits are `0x400013a6` (counting) / `0x4000141a` (event): **one waiter slot each**, and the wait blocks the *current
task*. Called from the bottom half (an interrupt), the task that happened to be interrupted is the one that waits.

## What was measured, case by case (`scripts/emu_usb_stall.py`, stock 1.12's code)

| case (the brief's) | result | words that change |
|---|---|---|
| (a) a host that stops reading IN, pushes at full rate | stock's sender: the 31st 100-byte message finds no dTD and **waits** (`0x4058f350`) in the sending task; 50 ms later the watchdog sets state 0 and flushes, the tick frees the dTDs, the sender goes on; state 0 drops every send until the host polls again. **Temporary (about 54 ms a message), never permanent.** [M] | `0x4058f220` 1 -> 0, queued up to 4,080, free dTDs 30 -> 0 |
| ... our pushes (live control) | before this branch: a push needed only ring room (3,067 bytes) but each takes a dTD: 30 small pushes leave none and the next one waits in the UI task. Now: also a dTD to spare; 29 pushes, then counted skips. [M] | `ubx_push_skips` |
| ... our replies (smp_rx, the MIDI task) | before: the same wait / spin in the MIDI task. Now: left out when the send would spin or wait, counted. [M] | `ubx_reply_skips` |
| (b) an RPC that waits for ever | the MIDI task waits for the main application with no timeout [D]; then every SysEx behind it waits too, and after **128 whole SysEx** not taken the parser **waits on `0x4664c37c` inside the interrupt**, in whatever task it interrupted [M]. If that task is the MIDI task, nothing can ever release it. Whether a stock job can hang for good: [U] (the black box shows it: MIDI BUSY, RPC wait) | `0x4664c37c` -> 0, waiter at `0x4664c380` |
| (c) two senders interleaved (packets mixed) | one block left marked for good; the mixed message posted, then **posted again** by the second F7 [M] | bitmap +1 for good |
| (d) a SysEx cut mid-message, then a new one | the cut one's blocks stay marked **for good** (F0 + 400 bytes: 3 blocks) [M]. A lone F7 posts the previous message a second time: the MIDI task takes it twice and releases its blocks twice (another message's by then: its data lost) [M] | bitmap; `0x4664c37c` |
| ... enough cuts | all 1,024 blocks marked: the parser **waits on `0x4664c804` inside the interrupt** for good (no one frees a cut message's blocks) [M]: USB receive dead, the port still enumerated (setup packets still answered), a power cycle needed. Every later OUT transfer that completes blocks one more interrupted task | bitmap full; waiter at `0x4664c808` |
| (e) unplug / replug during a push | the bus reset re-initialises the dTD pool under any sender that holds a dTD between `0x400057b8` and its prime (`0x40004608`); its next SET_CONFIGURATION zeroes the counters [D]. A window of a few instructions: not reproduced, [U] | `0x4058f214` changes |

**Ranked causes for a stall that needs a power cycle**

1. **The receive parser waits inside the interrupt** (stock): on its 1,024 SysEx blocks (leaked one cut or interleaved
   message at a time, never freed) or on its 128-message count (the MIDI task not taking messages). Measured on stock's
   code; how many cuts the unit saw on 2026-11-25 is unknown. The black box shows it: BLK near 1,024 or SX 0, WAIT SX /
   WAIT BLK.
2. **The MIDI task waiting for ever on a stock RPC job** (no timeout): [U]. The black box shows it: MIDI BUSY with a
   growing age, the last message an RPC opcode, WAIT RPC.
3. **A host that stops reading IN** (jank after IN errors, a page that stops reading): measured temporary (stock's
   50 ms watchdog); our pushes could hold the UI task about 54 ms each, fixed.

The ColdFire->DSP noise bug on track 9 (`worktrees/t9-scratch`, CPU meter at 100 %): a task blocked inside the bottom
half or the MIDI task spinning in the sender would not raise the CPU meter by itself (the meter counts the idle loop);
nothing here links the two [U]. A bottom half stuck in the idle task would make the idle loop count as busy: then the
meter reads 100 % (inferred, [U]).

## The black box (csrc/livectl/usbbox.c)

Read-only. Updated every UI pass (`lc_poll`) and at each USBBOX request; every SysEx the MIDI task routes is logged
(`smp_rx`, first). Nothing it does changes how the DN2 behaves, but the two send guards below.

**On the panel** (SysEx dead or not): hold **[TEMPO]**: the big system meter after a second; **keep holding 5 s more**:
seven lines, refreshed four times a second, until [TEMPO] is let go.

    USB S1 RX2 Q0 HI312          state (1 up, 0 host not reading / not configured), OUT dTDs posted, ring queued, its max
    DTD 30 MIN 26 TRIP 0 CFG 1   free dTDs, the least seen, watchdog trips (host stopped reading), SET_CONFIGURATIONs
    SX 128 MIN 120 BLK 0 HI 3    SysEx messages the parser may still post (128 idle), least seen, blocks marked, max
    MIDI IDLE IN 44 1.2S         MIDI task idle / BUSY for how long; the last SysEx in (ours / RPC / other, command, age)
    WAIT -                       each wait that has a waiter, and for how long: WR writer mutex, STO storage mutex,
                                 DTD descriptor event, RPC job event, SX message count, BLK block event
    IN 120 OUT 118 SKIP 0 PW 0   SysEx routed, our replies sent, replies left out, pushes that waited
    F7 0 CUT 0 DROP 0            the receive fix's counts (lone F7s dropped, cut SysEx freed, messages left out at 128)

A healthy unit: S1, RX2, DTD about 26-30, SX 128, BLK 0, MIDI IDLE, WAIT -.

**Over USB** (39 USBBOX, read only, answers whether REMOTE CONTROL is ON or OFF): `python scripts/usb_snapshot.py`
prints the summary, the last 16 messages and (REMOTE CONTROL ON) stock's words by PEEK.

USBBOX sub 0 (156 bytes, big-endian): `UBX1`, u32 FRAMES; u8 state, OUT posted, free dTDs, least; u16 queued, max, write
offset, blocks marked, max, message count, least; u8 parser status, flags (bit 0 MIDI idle, bit 1 inside our send);
u32 MIDI busy (frames); u32 routed, ours, RPC, replies, replies left out, pushes, pushes waited; u16 watchdog trips,
configurations; u32 lone F7, cut, blocks freed, left out at 128; 6 x (u32 waiter, u32 frames) in the order above; u32
inside our send (frames); the last message in (u8 command, u8 kind << 4 | source, u16 length, u32 age); the last reply
(u8 command, u8 0, u16 length, u32 age); u32 UI samples, u32 frames since the last. Sub 1: u32 count, then 16 x (u32
age, u32 length << 16 | kind << 12 | source << 8 | command), oldest first. Ages in audio frames (1,500 a second).

**At the next stall, before a power cycle:** 1. close every web page that talks MIDI, try one tool only; 2. hold
[TEMPO] 6 s and photograph the seven lines; 3. if SysEx answers: `python scripts/usb_snapshot.py`; 4. note whether the
UI responds and whether a USB replug alone helps.

## The fixes

- **Our pushes and replies** (`live.c lc_push`, `link.c smp_rx`, `usbbox.c ubx_send_ok`): sent only when stock's sender
  will neither spin on its ring nor wait for a dTD (one left for the next OUT repost); else a push waits for a later
  pass, a reply is left out (the host is not reading it), both counted. Our behaviour only.
- **The receive path** (`csrc/livectl/usbrx.c`, `usbrx.S`, two sites in stock's parser `0x4011f3c0`; its own commit:
  **a change to stock's behaviour, the User decides**). Stock itself deadlocks there (measured above: a wait inside
  the interrupt that nothing can end). With the fix [M]:
  - a SysEx cut by the next status byte: its blocks are freed at once (`ubx_abandoned`, `ubx_freed`): no block left;
  - a lone F7 (no SysEx open): dropped (`ubx_lone_f7`): the message is posted once;
  - a whole SysEx with 128 already waiting for the MIDI task: left out and its blocks freed (`ubx_full_drops`)
    instead of a wait inside the interrupt; once the MIDI task takes one, the next is posted again;
  - two senders mixed: one (mixed) message posted once, no block left.
  What it does not change: a single SysEx longer than the 1,024 blocks hold (about 154 KB) still makes the allocator
  wait (no client sends one); a mixed message's bytes are still mixed (the device cannot tell them apart).
  Without this commit the black box still shows these cases (BLK climbing, SX at 0, WAIT SX / BLK).
