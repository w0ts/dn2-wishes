# 87 USB MODE: a host's temporary USB mode

2026-12-17, for Wishes 2.0. Code: `csrc/usbfs/usbtmp.c`; gate step `usbtmp` (`scripts/emu_usb_tmp.py`); DN2 probe of the
stream words: `scripts/usb_stream_probe.py`.

## 1. Why

The User's own Mac app speaks Overbridge over USB itself. It needs the DN2 in OVERBRIDGE (mode 6) while it runs, and the
User's saved USB CONFIG back afterwards, without a trip to the menu and without the setting being written. The automatic
switch (`usb-fs-audio.md`) keys on the host's speed and cannot tell that app from a DAW, so the app asks.

## 2. The User's choices (2026-12-17)

1. REMOTE CONTROL is **not** required: SWITCH and SWITCH BACK are always allowed. Flags bit 4 still reports it.
2. A running stream refuses (reasons 9 and 10); SWITCH's flags bit 0 FORCE overrides that only. Transfers always refuse.
3. The lease is optional (0 = none).
4. What it switched to is said by the existing USB note (`csrc/usbfs/usbnote.c`, the jank / FM-1 connect notice): no new
   row in USB CONFIG, no Multitone kit change.
5. Suspend (the Mac sleeping) ends the temporary mode, as unplug does (hook U, as usbfs does).

## 3. The wire format (v1; any change needs the main session)

Our family `F0 00 20 3C 7D 01`, body packed 7 to 8, `u16 seq` (bit 15 MUST be 0: it is the transfer pause bit), `u8 87`, then:

| op | args | |
|---|---|---|
| 0 READ | none | the state; renews the lease |
| 1 SWITCH | `u8 mode, u8 flags, u16 lease_s` | flags bit 0 FORCE (the stream checks skipped); other bits: status 2. lease 0 none, 1..3600 s |
| 2 SWITCH BACK | none | back to the mode USB CONFIG holds |

Reply: `u16 seq, u8 87|0x80, u8 status`, then always these 18 bytes:

| byte | | |
|---|---|---|
| 0 | version | 1 |
| 1 | op | as asked (0xFF: an op not known) |
| 2 | reason | why refused (0 when taken) |
| 3 | action | 1: a re-enumeration follows (the device goes away and comes back) |
| 4-5 | u16 delay_ms | 200 when action is 1: the earliest the switch is made |
| 6 | mode | the mode now: 2 USB MIDI, 5 USB AUDIO/MIDI, 6 OVERBRIDGE, 16 USB CUE |
| 7 | flags | bit 0 temporary, bit 1 the automatic switch, bit 2 a switch pending, bit 3 full-speed host, bit 4 REMOTE CONTROL on |
| 8 | saved | the mode USB CONFIG holds (same codes) |
| 9 | word | stock's mode word now (0x4058f2a8) |
| 10 | busy | the reason a switch would be refused now (0 none) |
| 11 | last | the last switch's result (0 made, else the reason it was dropped or ended) |
| 12-13 | u16 lease | seconds left (0: none) |
| 14-17 | u32 offered | bit m: mode m can be asked (bits 2, 5, 6; since 2026-12-25 also 18) |

Status: 0 taken, 2 bad arguments or a mode not offered, 4 busy (the reason says why).

Modes: 2, 5, 6 can be asked, and 18, USB TRANSFER (2026-12-25, `usb-transfer-mode.md`: stock's mode word stays 2, our own entry). 16 (USB CUE) is only reported; with USB CUE saved, mode 5 cannot be asked (it would be USB
CUE). 17 is kept for the 42-channel mode. 0, 1, 3, 4: status 2 reason 1.

Reasons: 0 none; 1 mode not offered; 2 bad arguments; 4 full-speed host or the automatic switch on; 5 a sample link transfer
(image send, library write or queue, pool put); 6 a Multitone install (receiving, or its phases 1 and 2); 7 an Elektron
transfer (bulk SysEx in the last 2 s); 8 a transfer with the pause bit in the last 2 s (the request itself included); 9 an
Overbridge stream; 10 a USB AUDIO/MIDI stream; 11 USB busy (a switch pending, stock's reconnect countdown, or 2 s without
an empty IN ring and a closed SysEx); 12 the accept could not be sent (the host not reading): nothing switched; 13 a USB
CONFIG row chosen by hand; 14 unplug or suspend; 15 the lease ran out; 17 ERASE MOD DATA. (3 and 7 as statuses are not
used: REMOTE CONTROL is not required.)

## 4. How the switch is made

- `link.c smp_rx` sends 87 to `ut_rx` (the MIDI task). A taken switch only records it (`ut_pend`).
- After `SYSEX_SEND` of that reply, `ut_sent` stamps it. A reply left out by `ubx_send_ok` (a host not reading) is never
  stamped: the UI pass drops it after 100 ms (reason 12).
- `page.c wr_poll` calls `ut_poll` each UI pass. 300 frames (200 ms) after the stamp, once stock's IN ring is empty
  (0x4058f224) and no SysEx is open in stock's parser (0x445090ac), with every check made again, it calls stock's own
  mode switch 0x40006c16 (the USB CONFIG rows' call: detach, the mode word and its entry, the reconnect 30 ticks of 4 ms
  later). Still busy 2 s later: dropped (the reason, as `last`).
- The setting (stock's byte 0x405ce898, Wishes' WSET) is never written. Power-off and restart forget the temporary mode.
- The app must send nothing between a taken switch and the new device appearing: a SysEx cut by the re-enumeration
  leaks stock's receive blocks for good (`docs/research/coldfire/usb-stall.md`).

## 5. Busy checks

Read each time (`busy()`): `usbfs_saved` or PORTSC's port speed 00 (4); `mt_rx_progress`, `ip_phase` 1 or 2 (6);
`smp_link_sending`, `smp_lib_busy`, `smp_lib_pending`, `smp_pl_put_active` (5); `smp_er_req`, `smp_er_lock`, `smp_er_state`
1 or 2 (17); `smp_bulk_recent` (7); `ps_last` within 2 s (8); stock's countdown 0x4058f280 (11); then the streams, skipped
by FORCE and by an expired lease:

- Overbridge (mode 6): 0x4030628c (IN on: set by 0x40003036, cleared by 0x4000307c) or 0x40306264 (the OUT dTD head:
  cleared by 0x400030e6). Both are started and stopped by stock's SET_INTERFACE handler 0x40006514 (interface 1 IN,
  interface 2 OUT, alternate setting 1 on, 0 off), and stopped by its teardown 0x400035ee.
- USB AUDIO/MIDI (mode 5): 0x4058eedc (IN on: 0x40003b32 / 0x40003c02) or 0x4058eeb0 (the OUT dTD head: 0x40003c38 /
  0x40003ca8); teardown 0x40004054.

These were read in stock's code [R], not yet seen on the DN2. `scripts/usb_stream_probe.py` reads them on the DN2 (PEEK,
read only) in the four states listed in its help; a state whose verdict is wrong means the flag is wrong.

## 6. The end of the temporary mode

| what | where | result |
|---|---|---|
| SWITCH BACK | `ut_rx`, then `ut_poll` | the saved mode, `last` 0 |
| SWITCH to the saved mode | the same | the same |
| unplug or suspend | hook U (`usbfs.c usbfs_unplug`, after stock's teardown) | the saved mode at once, `last` 14 |
| a USB CONFIG row chosen | hook S (`usbfs.c usbfs_hand`) | forgotten, nothing switched back over the menu, `last` 13 |
| the lease runs out (no READ or SWITCH to the same mode for lease_s) | `ut_poll` | the saved mode (streams not asked: the owner is gone; transfers are), `last` 15 |
| power-off, restart | | the saved mode |

While a temporary mode is on, the automatic switch (`usbfs_speed`) stays out.

**A DAW's host sync ends with mode 6 (2026-12-18).** Stock reads the host sync messages, and counts their 67 ms time-out,
only in mode 6. Left while a host was in charge, stock kept it in charge: in its states 2 (stop) and 3 (start) PLAY, PAUSE
and STOP were refused until mode 6 came back. Hook M (`usbfs.S usbfs_mode_hook`, at 0x40006c28 in stock's mode switch, which
every switch goes through, the USB CONFIG rows included) does what stock's time-out does: clock source bit 2 cleared, state 0.
The pattern plays on, at the host's last tempo. The message kept for the next interrupt and the phase markers are dropped.

## 7. The note

`usbnote.c`'s mode watch: 0 nothing, 1 the automatic switch, 16 + word the temporary mode. A temporary mode, settled 0.5 s,
says its name with the existing notes ("USB OVERBRIDGE", "USB MIDI", "USB AUDIO/MIDI"); its end says the mode it went back
to; ended by a USB CONFIG row it says nothing (the menu shows it). Never over a stock dialog.

## 8. Checks

- Emulator, gate step `usbtmp` (`scripts/emu_usb_tmp.py`): the reply out before anything changes, nothing switched in
  300 frames, then stock's switch; each busy reason refused with its flag set and taken with it clear; FORCE only over the
  streams; bad arguments; a full-speed host; the pause bit; the waits on the IN ring and an open SysEx and the 2 s give-up;
  an unsent accept dropped; a host sync in states 1, 2 and 3 ended by every way out of mode 6 (part `host`); suspend, a USB CONFIG row, the lease (renewed by READ, not held by a stream, held by a
  transfer); no automatic switch while temporary; the notes; the setting never written; the control: stock's own switch
  leaves the same USB state and controller registers.
- Not tested in the emulator: reasons 5 (image send, library write, pool put: only `smp_lib_pending` is forced) and 7 (no
  exported flag); the stream words on the DN2 (section 5).
- DN2: section 5's probe, then the Mac app's SWITCH 6 / SWITCH BACK with the DN2 saved in USB MIDI and in USB AUDIO/MIDI,
  the Mac sleeping while temporary, a lease that runs out with the app quit.
