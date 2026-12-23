# The test channel's protocol (version 1)

The wire format of the commands a **test build** answers over USB SysEx, so anyone can write a client.
`tools/dn2tools/src/dn2tools/protocol.py` is its executable form; `tools/dn2tools/tests/test_channel.py`
holds the two together (golden bytes, and the firmware's rules read from `csrc/devtest/*.c`). The firmware
is `csrc/devtest/devtest.c` (commands), `csrc/devtest/whitelist.c` (the only words it writes, the only
ranges it reads), dispatched from `csrc/sampler/link.c` `smp_rx`.

## Framing

    request  F0 00 20 3C 7D 01 <pack7( u16 seq, u8 cmd, args... )> F7
    reply    F0 00 20 3C 7D 01 <pack7( u16 seq, u8 cmd | 0x80, u8 status, data... )> F7

- USB only (the unit ignores this channel on its DIN ports). Big-endian numbers.
- `pack7`: each group of up to 7 bytes is preceded by one byte holding their top bits, bit 6 for the first
  byte of the group, bit 0 for the seventh; the bytes follow with their top bit cleared.
- `seq` is the host's; the reply echoes it. The unit answers every request it understands once, from the
  MIDI input task; it never answers from the audio interrupt.
- Stock firmware does not answer at all (a timeout). A build without the test channel answers commands
  33..43 with status 2 (a build before remoteui-5 answers 43 with status 2 too). Read BUILDINFO first.
- The longest reply's data is 156 bytes (the firmware's reply buffer is 160 bytes with the header).

## Statuses

| status | meaning |
|---|---|
| 0 | ok |
| 2 | bad arguments, an unknown sub-command, or a command this build does not have |
| 3 | not armed (KEY) |
| 4 | refused: the destructive blacklist, or a wrong / stale / spent nonce (ARM) |
| 5 | busy: the key queue (16 events) has no room for the whole message |
| 6 | outside the whitelist (PEEK range, SWITCH bounds) |
| 7 | REMOTE CONTROL is OFF on the unit (SETTINGS > SYSTEM > USB CONFIG; the USBCFG capability, 2026-11-12) |

**While REMOTE CONTROL is OFF** only these answer: BUILDINFO, COUNTERS, TRACE, STATE, SWITCH INFO and GET, ARM
DISARM and STATUS (`csrc/devtest/devtest.c` `off_ok`, `dn2tools.protocol.off_ok`). SWITCH SET, PEEK, SCREEN, ARM ASK
and CONFIRM, KEY and PROFILE answer status 7. Turned OFF while armed, the channel disarms at the next UI pass
(TRACE DISARM with a = 2), every injected key goes up and the glass turns upright. TLM (32) is the sample link's,
not the test channel's, and always answers.

## Commands

The channel's other commands (1..31: the sample link's image writes, the +Drive library, ERASE MOD DATA)
can change the unit's storage. **dn2tools refuses to encode anything but 1, 32 and 33..43.** A client of
your own should do the same.

### 1 HELLO, 32 TLM (from the telemetry build)

HELLO → `u16 link protocol (7)`, then the link's numbers. TLM → the 32-word telemetry frame,
`docs/guides/tools/device-tests.md` (word 0 `'TLM1'`, word 1 the build id).

### 33 BUILDINFO

args: none → data (36 bytes; 37 with the USBCFG capability; 66 from remoteui-6, whose extra fields name the build):

| offset | type | |
|---|---|---|
| 0 | 4 bytes | `DTB1` |
| 4 | u16 | test channel protocol (1) |
| 6 | 2 bytes | OS version, BCD (`01 12`) |
| 8 | u32 | capability bits: 0 TLM, 1 BUILDINFO, 2 SWITCH, 3 PEEK, 4 COUNTERS, 5 TRACE, 6 STATE, 7 SCREEN, 8 ARM, 9 KEY, 10 PROFILE (remoteui-5), 11 INVERT (the glass inverted while armed; STATE byte 88), 12 USBCFG (REMOTE CONTROL in USB CONFIG; byte 36 here), 13 MONITOR, 14 TURN, 15 RECALL (our records travel with a Total Recall: `docs/design/system/recall-records.md` section 6; 2026-12-18) |
| 12 | u8 | number of switches |
| 13 | u8, u8 | screen width, height (128, 64) |
| 15 | u8 | screen chunks (8) |
| 16 | 16 bytes | build label, NUL padded (`remoteui-1`) |
| 32 | u32 | the panel tick's rate the firmware measured (ticks a second; 1000 until the audio runs) |
| 36 | u8 | REMOTE CONTROL in USB CONFIG: 1 ON, 0 OFF (USBCFG only) |
| 37 | 8 bytes | remoteui-6: the mod's version (`VERSION`, e.g. `0.48`), NUL padded |
| 45 | u32 | remoteui-6: the start of the range the CRC covers (the C chunk's load address) |
| 49 | u32 | remoteui-6: its length: the C chunk's code and rodata (`__image_start` .. `__rodata_end`) |
| 53 | u32 | remoteui-6: CRC-32 (zlib's) of that range as the unit holds it; 0 until ready |
| 57 | u8 | remoteui-6: 1 = the CRC is ready. The first BUILDINFO asks for it; the UI task computes it 4 KB a pass |
| 58 | u32 | remoteui-6: DMA timer 0 ticks (132 MHz) the CRC has taken so far, interrupts that preempted it included |
| 62 | u32 | remoteui-6: the longest of its slices, in the same ticks |

The range is never written at run time: every emulator step of the gate watches it (`scripts/emulib/codeguard.py`),
so the CRC names the ColdFire code running. `dn2test info --file BUILD.syx` (or the build's `waverider_code.json`)
says whether it is that build's. It covers our C chunk only: a build that differs only in its DSP program, its
assembly chunks or its stock edits has the same CRC (the mod's version and the label tell those apart, if bumped).

### 34 SWITCH

Whitelisted RAM words the firmware reads at run time (`whitelist.c`): today `HOLD` (DRONE's HOLD latch,
0/1, default 1), `LABELS` (the load labels' events, 0/1, default 1), `ARMTIME` (30..1800 s, default 300).
They reset to their defaults at power-on.

| sub | args | data |
|---|---|---|
| 0 INFO | `u8 0, u8 k` | `u8 k, char name[8], u32 value, u32 min, u32 max, u32 default` |
| 1 GET | `u8 1` | `u8 n, u32 value[n]` |
| 2 SET | `u8 2, u8 k, u32 value` | `u8 k, u32 value now` (status 6 if out of bounds: unchanged) |

Every SET is logged in the trace.

### 35 PEEK

args `u32 address, u8 length (1..128)` → data `u32 address, bytes`. Only inside the whitelist's ranges
(0x40000000..0x48000000, 0x80000000..0x80010000, and since remoteui-4 the TDM receive window
0x4E6E7100..0x4E6E8100), else status 6.

### 36 COUNTERS

Ticks everywhere in this protocol are the panel tick **unwrapped** (the firmware's own counter wraps at 4,096).

args `u8 reset (0 read, 1 read then zero)` → data `u8 n (12), u32 counter[n], u32 trace total, u32 tick,
u32 audio frames`. Counters: commands, refused, keys down, keys up, encoder events, arms, disarms,
auto-disarms, screen snapshots, torn copies, switch writes, the DSP load's maximum (percent) since the reset.

### 37 TRACE

args `u32 since` → data `u32 total, u32 first, u8 n (<= 16), n x (u32 tick, u32 event)`. The ring keeps the
last 64 events; `since` older than that starts at the oldest kept. `event = kind << 24 | a << 16 | b`:

| kind | | a | b |
|---|---|---|---|
| 1 | ARM | destructive flag | |
| 2 | DISARM | 0 asked, 1 timed out, 2 REMOTE CONTROL turned OFF | |
| 3 | DOWN | key code | hold ms |
| 4 | UP | key code | |
| 5 | ENC | encoder | signed delta (16 bits) |
| 6 | SWITCH | switch | value (low 16 bits) |
| 7 | REFUSED | key code | 1 SETTINGS, 2 not with FUNC held, 3 FUNC over a held key |
| 8 | RESET | | |
| 9 | TORN | the copy's try | |

### 38 STATE

args none → data (89 bytes; 88 before capability 11): `u32 audio frames, u32 tick, u32 ticks a second, u8 armed, u8 flags (bit 0
destructive), u16 seconds until auto-disarm, u32 held keys (codes 1..32, bit code-1), u32 held keys (codes
33..54, bit code-33), u8 queued events, u8 panel state[7] (each channel's 8-bit mask as the UI last saw
it), i8 machine type[16] (each track's sound, -1 none), u8 insert type[16][2], u32 front buffer address,
u32 back buffer address, u8 glass inverted`.

`glass inverted` is 1 while the glass shows the frames inverted: from the first frame after ARM to the first
frame after DISARM or the auto-disarm (the firmware asks for a redraw, so an idle screen turns within a UI pass).
Only what is sent to the glass is inverted; the two buffers, and so SCREEN, always hold the frames upright.

### 39 USBBOX (2026-11-26)

args: u8 sub (0 the summary, 1 the last 16 SysEx messages) -> the USB black box (`csrc/livectl/usbbox.c`), read only.
Answers whether REMOTE CONTROL is ON or OFF, as TLM does. The layout: `docs/research/coldfire/usb-stall.md` ("The black box");
`scripts/usb_snapshot.py` decodes it. A build without it answers status 2.

### 40 SCREEN

args `u8 flags (bit 0 the frame being drawn instead of the one on the glass, bit 1 take a new frame), u8 chunk
(0..7, or 255 for no data)` → data `u8 chunk, u8 chunks (8), u8 tries, u8 whole, u32 frame seq, u32 hash, then 128 bytes`
(none for chunk 255).

The panel is double-buffered: after each swap one buffer (behind `0x402a10cc`) holds the frame on the glass,
untouched until the next swap, while the UI draws the next one into the other (`0x402a10c8`). The default is the
glass's: a copy of the one being drawn can be a frame paused half drawn. The unit copies the whole buffer (1,024
bytes) when asked for a new frame (or the other buffer), checks
the copy (the pointer did not move and a second read hashes the same; up to 4 tries; `whole` 0 if none
agreed) and serves that copy in 8 chunks until the next new frame. `hash` is FNV-1a 32 over the 1,024
bytes; a mirror polls `chunk 255, new frame` and fetches the chunks only when the hash changed.

Layout: 128 x 64, 1 bit a pixel, column-major: pixel (x, y) is bit `y % 8` of byte `8 x + 7 - y / 8`;
1 is lit.

### 41 ARM

Key injection is disarmed at power-on.

| sub | args | data |
|---|---|---|
| 0 ASK | `u8 0` | `u32 nonce`, then the status below |
| 1 CONFIRM | `u8 1, 'A' 'R' 'M' '!', u32 nonce, u8 flags (bit 0 destructive)` | status below; status 4 if the nonce is wrong, older than 10 s or already tried |
| 2 DISARM | `u8 2` | status below |
| 3 STATUS | `u8 3` | status below (and, armed, it counts as a command) |

Status data: `u8 armed, u8 flags, u32 ARMTIME`. The unit disarms itself ARMTIME seconds after the last
ARM or KEY command. Disarming lets every injected key go and drops the queue.

### 42 KEY

args `u8 n (1..16), n x (u8 kind, u8 code, u16 at ms, u16 value)`; all checked before any is queued;
data `u8 queued, u8 room left` (status 2 or 4: `u8 index of the bad event`; status 5: `u8 room`).

| kind | code | value |
|---|---|---|
| 1 PRESS | key code 1..54 | hold ms 1..10000: the unit lets the key go after it |
| 2 ENCODER | encoder 0..8 (A..H, LEVEL) | signed delta -30..30, not 0 |
| 3 RELEASE | key code | |

`at` (0..10000 ms) delays the event from the message's arrival. The unit plays due events in arrival order
once a UI pass, through the panel's own handlers (the same path as the panel's UART bytes), with
interrupts masked for the call. A key held on the panel stays held: the injected bit is set in (or cleared
from) the channel's real state.

Key codes: 1 TRIG, 2 SRC, 3 FLTR, 4 AMP, 5 FX, 6 MOD, 7 PRESET, 8 SETTINGS, 9 TEMPO, 10 YES, 11 UP, 12 NO,
13 LEFT, 14 DOWN, 15 RIGHT, 16 TRK, 17 FUNC, 18 KEYBOARD, 19 RECORD, 20 PLAY, 21 STOP, 22 PAGE, 23 PTN,
24 SONG, 25..40 the trigs 1..16, 41..48 the encoder pushes A..H, 49 LEVEL, 50 VOICE, 51 ARP, 52 PLUS,
53 STACK, 54 MINUS. Codes 1..48 are panel channel `(code-1)/8`, bit `(code-1)%8`; 49..54 channel 6 bits
1, 0, 4, 5, 6, 7.

**The firmware's blacklist** (unless armed destructive): SETTINGS is refused at the message (status 4)
and again when due; with FUNC held only 1..6, 11, 13, 14, 15, 20, 21, 22, 41..48 may go down; FUNC may not
go down while another key outside that set is held. A refusal when due is counted and traced, not
answered (the message was answered when it was queued).

### 80 MONITOR (2026-11-28; capability bit 13)

The debug monitor: peek of any readable range, POKE into one selected region (`SELECT` first; status 8 when none), armed CALL, `DUMP id`
(self-describing blocks, FAULT among them), the DSP peek (memory, software stack, registers: `dsp_peek`, `dsp_regs`, `dsp_stack`). Design, wire format and safety rules:
`docs/design/system/debug-monitor.md`; host API `TestChannel.peek_any / select_region / poke / call / dump / dsp_peek / dsp_regs / dsp_stack / mon_log`. Answers
status 7 while REMOTE CONTROL is OFF; SELECT, POKE and CALL need ARM with the destructive flag.

### 43 PROFILE (remoteui-5)

The CPU profiler (`csrc/devtest/prof.c`; what it measures and its bias: `docs/guides/tools/remote-ui.md`, "The CPU profiler").
Disarmed at power-on; nothing runs until START. No arming needed (it changes no setting and presses nothing),
but dn2tools counts it among the control commands.

| sub | args | data |
|---|---|---|
| 0 STATUS | `u8 0` | status below |
| 1 START | `u8 1, u8 source (1 TIMER, 2 AUDIO), u32 rate (samples a second: TIMER 10..10000, AUDIO 10..1500)` | status below; status 5 if one runs, 6 if the timer cannot be used (`why`), 2 bad source or rate |
| 2 STOP | `u8 2` | status below (the timer's registers and vector 96 put back) |
| 3 CLEAR | `u8 3` | status below (the samples dropped; status 5 while running) |
| 4 READ | `u8 4, u32 from` | `u32 samples, u32 from, u8 n (<= 12), n x record` |

Record (12 bytes): `u32 pc` (the interrupted PC), `u32 tcb` (the running task, `0x4664bcdc`), `u16 sr` (the
interrupted SR: bits 8..10 the interrupt mask), `u16 late` (DMA timer 0 ticks between the sample's due time
and its handler's first read, clamped to 65535; 0 for AUDIO).

The ring holds 65,536 records and **stops when full** (it never wraps): the TIMER handler then switches its
interrupt off itself. A READ may run while it records (the records below `samples` are whole).

Status (72 bytes): `u8 state (0 off, 1 running, 2 full, 3 stopped), u8 source (0 none, 1 timer, 2 audio),
u8 why, u8 record bytes (12)`, then u32 each: `samples, capacity (65,536), period (DTIM0 ticks), DTCN0 at
START, DTCN0 now (running) or at the stop, audio frames at START, frames now or at the stop, the handler's own
time (DTIM0 ticks, summed: its entry and rte aside), interrupts taken, samples more than a period late, the
latest (ticks), dropped (interrupts after the stop or the full ring), DTMR0 << 16 | DTXMR0 << 8 | DTER0, DTRR0,
ICR32 << 24 | IMRH bit 0 << 16 | starts since power-on, vector 96, the ring's address`.

`why` (START's refusal): 0 none, 1 DMA timer 0 not running from the bus clock, 2 it restarts at its reference
(FRR), 3 its reference interrupt or DMA in use, 4 its interrupt source set up or unmasked, 5 vector 96 not the
stock default, 6 rate out of range, 7 unknown source. DMA timer 0 counts at the bus clock (132 MHz, the OS's
own 10 s test) and wraps every 32.5 s: a host unwraps it from its status polls; elapsed time is the audio
frames' (1,500 a second).

