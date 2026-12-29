# USB TRANSFER: a USB mode of our own, one fast channel for every transfer

2026-12-25. State: DESIGN, nothing built. The User picked "own USB mode right away". The User, the same day: "this increased transfer speed
should not be used only for samples but for projects/presets etc. and could be used in the app as well (faster
sample/preset listing)". So: one channel, both directions, one format for the web manager and the app.
[M] measured on the DN2, [R] read in stock's code, [G] not verified.

## 1. Why

Samples come as USB MIDI SysEx, 512 bytes a message: about 160 KB/s from Chrome, 170 to 199 KB/s from python-rtmidi [M].
About 70,000 ColdFire instructions a message [counted in Unicorn]. USB itself is not the limit.

A raw bulk endpoint needs no MIDI parsing and no copy. Overbridge's own (interface 3 of mode 6) is held by Elektron's
driver on macOS and Windows, so this is a mode of our own.

Goal: 5 MB/s or more. The limit is then probably the +Drive's write speed, which nobody has measured alone [G].

## 2. What the host sees

Stock's USB MIDI device plus one vendor interface:

| | |
|---|---|
| device | class EF/02/01, bcdUSB 0x0210, a product ID of our own, a bcdDevice of our own |
| interfaces 0, 1 | stock's USB MIDI, unchanged (EP1) |
| interface 2 | class FF, bulk OUT 0x02 and bulk IN 0x82, 512 bytes |
| BOS | the Microsoft OS 2.0 capability: Windows 8.1 and later bind WinUSB to interface 2 by themselves [G] |

Listings and downloads need the IN endpoint; the transfer's state is also read with a control request (section 4), which
answers even when the bulk pipes are stuck.

**The USB ID (the User, 2026-12-25: "A free pid.codes ID").** The vendor ID 0x1935 is Elektron's; the prototype uses it with
an unused product ID 0x5758. Requested (2026-12-28, not yet sent: the User's go first): **0x1209:0x5758** from pid.codes, the
same product number, so only the vendor ID changes. Each side writes it once: `csrc/usbfs/usbxfer.c` `XF_VID` / `XF_PID`,
Multitone's `site/manager/fastlink.js` `DEVICE`, the app's `crates/wishmidi/src/fastusb.rs` `FAST_VID` / `FAST_PID`;
`test/test_usb_id.py` fails when the three differ. The prototype ID stays until the ID is granted. A new ID is a new device to
the browser: Chrome asks for it once more.

## 3. Inside stock

- Stock's mode table has entries 0 to 6 only; what follows is other data [R]. The mode word therefore stays 2 (USB MIDI), and
  `usbfs_speed` (hook P, before each SETUP) puts our 40-byte entry in 0x4058F2A4 while the transfer mode is on, as USB
  CUE does in mode 5. From USB MIDI to TRANSFER the mode word does not change, so the switch is stock's detach (0x40006BAC) and
  attach (0x40006BC6), as in `usbcue_again`.
- Setup: stock's MIDI setup 0x400044B8, then EP2 OUT (queue head 0x80000100, ENDPTCTRL2 0xFC0B01C8). Teardown: EP2 flushed
  and its descriptors retired (0x400059AA, index 2), then stock's 0x4000436E. The teardown must run while our entry is
  still the current one.
- Stock neither answers nor stalls a BOS request [R: 0x400061A0 -> 0x40006766], so the request handler 0x40005FF6 needs a
  hook for BOS, the Microsoft vendor request and section 4's request. Replies go through 0x40005F30 (0x1000 bytes at most).
- The switch is asked with command 87 (`usb-temp-mode.md`): a new mode code 18, with its busy checks, lease and ends.

## 4. What goes over the channel

Every bulk transfer starts with the 32-byte header, whose kind says what follows:

| kind | direction | what |
|---|---|---|
| DATA | both | raw blocks up to 64 KB: samples, project images; reading back uses the same blocks |
| COMMAND | both | a command of our link (`F0 00 20 3C 7D 01`) as plain bytes, no 7-to-8 packing: every existing command, and answers longer than a SysEx allows (a whole listing in one) |
| ELEKTRON | both | Elektron's own messages (presets, projects, kits, their listings), carried to and from stock's handlers. OPEN: whether stock's handlers can be fed and answered without its USB MIDI path, and how fast they are themselves |

Stage 1 is DATA for samples, to measure the speed. COMMAND and the sample listing next, then ELEKTRON. The format is fixed
for all three from the start.

### Sending a sample

1. MIDI, as today: 18 BEGIN (the entry and its free sectors).
2. MIDI, new: START RAW, taken only between BEGIN and the first byte.
3. Bulk OUT: the frames, in order, as blocks:

| bytes | |
|---|---|
| 32 | header, its own USB transfer: magic, sequence, offset, length, sum, zeros |
| up to 65,536 | data; only the sample's last block may be shorter |

4. Control IN, vendor request STATUS: state, blocks written, bytes written, the first error, the longest write.
5. MIDI: 20 END, which writes the index entry last, as today. A cut transfer leaves no entry.

END's check is an Adler-32 of all the data, two divisions a byte on the ColdFire. It needs a faster form (sums kept over
runs of bytes, one division a run) or a cheaper check for raw blocks. The identity hash (about 21 instructions a byte)
moves after the transfer or to the host. To settle by counting.

## 5. Receiving

- Two 64 KB buffers: `LSTAGE` and SMP_MIRROR + 0x448000 (free up to the identity table at + 0x460000).
- More RAM (the User: "when we transfer we have stop engine. so we can potentially have loads of ram"): TRANSFER: ENGINE
  PAUSED skips our UI work only, the audio interrupt goes on (`csrc/sampler/pause.c`), so it frees no RAM today. More
  buffers hide a slow write now and then, they do not raise the average. Decided on the longest write measured (section 9).
- A block is posted as four descriptors of 16 KB straight into a free buffer, through the uncached alias as stock does.
- Completion (USB interrupt's bottom half): the buffer marked full, the next one posted if it is free, the writer woken.
  Nothing is posted while both are full, so the controller NAKs and the host waits.
- The writer checks the block and calls `lib_wr`, never `BLK_WRITE`, so every write stays inside the library's bounds.
  Stock's block write pushes the buffer's cache lines itself [R: 0x4012CB54].
- Which task writes: one of our own at a priority below the UI's, so the MIDI task keeps answering. We create no task today;
  if that proves a risk, the MIDI task writes, as now.
- While raw data is expected, 19, 20, 22, 26 and recordings into the library are refused.

## 6. Ends

Unplug, suspend, lease, SWITCH BACK, a USB CONFIG row: the transfer dropped (`w_idx` -1), a write in progress finished,
then the mode left. A bad header, sum or order: state "error", everything after it read and dropped until the host starts again.

### Reconnecting (the User, 2026-12-25: "the browser could be disconnected, or pc go to sleep. better to try to reconnect cleanly")

A dropped link must leave nothing behind that refuses the next try. On the DN2 (2026-12-28):

| the drop | before | now |
|---|---|---|
| the host enumerates the DN2 again inside a send (a bus reset, then SET_CONFIGURATION: a computer waking, a hub) | stock's reset re-initialised the descriptor pool under the send, which stayed "running" with nothing posted: START refused (busy), the BEGIN held the library and the switch back | `xf_setup` ends it: error 9, the BEGIN dropped; the next START is taken at once |
| the host goes away without an unplug (a closed or reloaded page, a crashed browser) | the send ran for good: same as above, until an unplug | 10 s without a header, a piece or a write: `xf_poll` (UI pass) ends it as STOP does, error 8, EP2 stalled so a late block fails at once |
| the lease runs out over a BEGIN that never got a byte | the BEGIN held the library, so the lease's switch back was refused every pass | the lease's end drops it (`smp_lib_host_gone`), then switches back |

On the host (Multitone `fastlink.js`): every open clears EP2's halt (an earlier page's error may have left it stalled); a block
not taken within 10 s makes the page ask the DN2 on the control pipe, and when its count does not move the connection is
given up, closed (which cancels what is pending: WebUSB has no timeout) and opened again; `reopenFast` waits for the MIDI link
and turns the mode on again, the Samples tab goes on from the same sample (it did since 2026-12-25 for a cable or the
computer's sleep), and after three tries without progress it asks, never on to MIDI by itself. Checked by `usbxfer`'s part
`reconnect` and Multitone's `web_fast_many_check.mjs` parts `stalled` and `hang`; on the DN2: not yet.

### Reading back (2026-12-28: "fast mode for the big things", the coordinator's ruling on the User's 12-25 "not only for samples")

What is big on the DN2 is sample data: a backup with samples, a project downloaded with its samples. Those read back as
blocks; everything small goes by MIDI with no mode switch, so it works in every browser and in the app:

| what | how | why |
|---|---|---|
| sample data (Samples tab's backup, a backup with samples, a project downloaded with its samples) | 101 READ on EP2 IN | megabytes: about 37 s by MIDI for a 12.9 MB region |
| projects (download, rename) | MIDI, their **stored** form (`dnx.js` `readProjectStored`: `readStoredFile` with the project's read form, as the backup already did) | tens of KB stored against 12.9 MB read raw |
| kits, presets | MIDI, stored form (as before) | small |

101 op 3 READ (u32 sector, u32 count, little-endian): taken only in TRANSFER mode with nothing open (no send, no BEGIN, no
write of our own: `smp_lr_may`, status 4) and only inside READ 11's bounds (our region, status 1); count at most 0x7FFFFF.
The task then reads with stock's block read (`0x4012C87A`) into the same two 64 KB buffers, one block at a time, and posts
each as its 32-byte header (the same `WX01` block header as a send: kind 1, sequence, offset, length, both sums) and
four 16 KB pieces on **pipe 6** (EP2 IN; stock's tables: pipes 0-3 are EP0-3 OUT, 4-7 EP0-3 IN, prime bit 0x40000).
At most two blocks are ahead of the host; nothing more is posted until it takes one, so the controller NAKs and the host
sets the pace. A failed read ends it with error 10 ("the +Drive refused a read") and a stall of EP2 IN (TXS); STOP, the
10 s idle end and a bus reset end it as they end a send, by direction. STATUS byte 3 bit 2 says a read runs; while it
runs, library writes are refused as during a send.

The host (`fastlink.js` `read`, `samplesback.js`, `readfast.js`; the app's `fastread.rs` + `fastpipe.rs`): a read of
128 sectors or more goes as blocks when fast mode opened, smaller ones by MIDI. Each block's header is checked against
its data (sums, sequence, offset). The mode is opened in a job that does not hold the engine (the DN2 refuses the switch
while it is held), then the reads run; a drop connects again and reads the same sectors again, after three drops in a
row without a read done it asks (yes: three more tries; no: the rest by MIDI, said in the result). A firmware without
READ answers status 2 and everything goes by MIDI. Checked by `usbxfer`'s part `read`, Multitone's
`web_fast_many_check.mjs` part `read` and `web_samplesback_check.mjs`, and the app's `fastread` unit tests; on the DN2:
not yet.

## 7. Room

728 bytes of C are left in `pages.C_SPAN`; this needs 3 to 4 KB [G]. Stereo's 4 KB come from the Machinedrum graphics' spare
room (6.8 of 32 KB used), and so would these.

## 8. Checks before the DN2

- A new emulator step `usbxfer`, on `emu_usb_fs.py`'s rig: descriptors, BOS and Microsoft requests byte for byte; blocks
  written to the right sectors and nowhere else; both buffers full; a bad sum; a wrong order; unplug and reset inside a
  block; modes 2, 5 and 6 unchanged.
- The existing `usbfs`, `usbtmp`, `usbstall`, `usbnote`, `overbridge`, `rammap`, `boot`, `bootpoison`, `fuzz`, preflight steps.
- First on the DN2 as a Multitone guest in slot 20 or above, on the User's go.

## 9. Measured first on the DN2

1. Receive and drop: the USB speed alone.
2. Receive and write into BEGIN's free sectors, never END: the +Drive's speed over 256 MB, average and longest write.
3. Whole samples, read back and compared.

From a small Chrome page, on the Mac with Elektron's driver on and off, then on Windows.

### Measured, 2026-12-25 (build bcf82f8a in slot 21, Chrome on the Mac, `scripts/usb_transfer_test.html`)

| | MB/s |
|---|---|
| receive only, 256 MB | 14.3 |
| received and written, 256 MB | 7.1 (the +Drive's writes alone 11.0; the slowest 64 KB block 24 ms) |
| a whole sample, BEGIN to END: 38 MB | 6.1 and 6.6 |
| 5 MB | 5.5 and 4.7 |
| 200 KB | 1.9, and once 0.19 (1.0 s, not looked into) |
| before, by MIDI (Chrome) | 0.16 |

A wrong sum was refused and the next send worked; the library had its 923 samples before and after. Two buffers are enough. A
found fault: after a receive-only send SWITCH BACK was refused (reason 5), its BEGIN was still open; now STOP, unplug and leaving
the mode drop it. Windowless Chrome gave no device chooser; a normal window did. Not done: reading the samples back, Windows, a
build with stereo samples, playing while it receives.

## Stereo samples stay stereo (the User, 2026-12-25: "we should not mix down to mono the sample we send")

- The channel carries bytes, so both sides pass: BEGIN with format 2 (`docs/design/sampling/stereo-import.md`), 4 bytes a frame.
  Checked by `scripts/emu_usb_xfer.py`'s `stereo` part on a build with DN2_STEREO: every byte on the +Drive, listed as stereo.
- A build without stereo samples refuses the blocks (error 2) and keeps nothing. Nothing is mixed on the way.
- The web manager's part of this channel is built on the manager that has "Keep stereo" (on by default; Multitone 53bb6af), not on
  the older one, which mixes every file to mono before it sends it.
- Playing both sides is the voice chain's work (`docs/design/dsp-load/voice-chain.md`).
