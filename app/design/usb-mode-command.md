# USB MODE command (Wishes 2.0, design v1 + the User's choices of 2026-12-17 = FINAL for the app; NOT built yet)

The firmware side of the app's automatic switch to OVERBRIDGE mode. Final for the app side (the User settled the
choices on 2026-12-17):
1. REMOTE CONTROL is NOT required: SWITCH and SWITCH BACK are always allowed; status 7 and reason 3 are never sent;
   flags bit 4 only reports REMOTE CONTROL's state.
2. Streaming refused by default (reasons 9, 10), FORCE overrides; transfers always refused.
3. Lease optional (app: 10 s, READ every 3 s).
4. Mac sleep (suspend) ends the temporary mode (reason 14) like unplug: **the app switches again after wake**.
5. The DN2 shows the existing connect notice (as for jank / the FM-1); no wire change.
The wishes session reports when a test build exists.

## Framing (same family as HELLO / GET, see crates/wishmidi)

- request `F0 00 20 3C 7D 01 <pack7(u16 seq, u8 0x57, u8 op, args...)> F7`
- reply   `F0 00 20 3C 7D 01 <pack7(u16 seq, u8 0xD7, u8 status, data...)> F7`
- big-endian, USB MIDI port only; **seq bit 15 must be 0** (it is the "pause engine" bit).
- A build without the command answers status 2; stock / other firmware does not answer: 500 ms timeout = not supported.

## Ops

| op | args | meaning |
|---|---|---|
| 0 READ | none | state; also renews the lease; answers even with REMOTE CONTROL off |
| 1 SWITCH | u8 mode, u8 flags, u16 lease_s | flags bit 0 FORCE skips only the streaming checks (reasons 9, 10); lease 0 = none, 1..3600 = back by itself without a READ for lease_s; same mode = only the lease changes |
| 2 SWITCH BACK | none | back to the mode saved in USB CONFIG; nothing temporary = action 0 |

Status: 0 ok; 2 bad arguments or mode not offered; 4 busy (see reason); 7 REMOTE CONTROL off (ops 1, 2).

## Answer data (18 bytes, every op)

| byte | field |
|---|---|
| 0 | version (1) |
| 1 | op (echo) |
| 2 | reason |
| 3 | action: 0 none, 1 re-enumeration follows |
| 4..5 | u16 delay ms before drop-off (~200) |
| 6 | current mode code (before the switch) |
| 7 | flags: bit0 temporary on, bit1 auto switch on, bit2 switch pending, bit3 full-speed link, bit4 REMOTE CONTROL on |
| 8 | saved mode code (USB CONFIG) |
| 9 | stock mode word (raw) |
| 10 | busy reason now |
| 11 | last result |
| 12..13 | u16 lease seconds left |
| 14..17 | u32 offered modes (bit n = code n) |

Mode codes: 2 USB MIDI, 5 USB AUDIO/MIDI, 6 OVERBRIDGE (offered), 16 USB CUE (reported, not offered),
17 42-channel class-compliant (reserved); 0, 1, 3, 4 refused.

Reasons: 0 none, 1 mode not offered, 2 bad args, 3 REMOTE CONTROL off, 4 full-speed link / auto switch,
5 Wishes link / library / pool transfer, 6 Multitone install or restart, 7 Elektron Transfer, 8 transfer with
pause bit, 9 Overbridge streaming, 10 USB audio streaming, 11 USB busy, 12 accept reply not sent (switch dropped),
13 ended: USB CONFIG chosen on the DN2, 14 ended: unplug / suspend, 15 ended: lease ran out, 17 erase running.

The temporary mode is never saved. It ends on SWITCH BACK, unplug or suspend, lease expiry, USB CONFIG chosen by
hand, power-off, restart.

## Host rules

- Reply within ms; the device drops off ~200-300 ms later, reconnects ~120 ms after; total ~0.3-1 s (to be measured).
- After status 0 with action 1: **send nothing on MIDI until the new device is up** (a SysEx cut mid-way leaks
  stock's RX blocks).
- No disconnect within ~2.5 s: send READ; "last result" says why (11 or 12).
- The MIDI port name changes with the mode: find it again by "Elektron Digitone II".
- Recommended: lease 10 s, READ every 3 s while the app runs.

## Examples (pack7 applied)

- READ seq 1: `F0 00 20 3C 7D 01 00 00 01 57 00 F7`
- SWITCH to 6, lease 10 s, seq 2: `F0 00 20 3C 7D 01 00 00 02 57 01 06 00 00 00 0A F7`
- SWITCH BACK seq 3: `F0 00 20 3C 7D 01 00 00 03 57 02 F7`

## App side (B)

The switch only changes the DN2's mode. On this Mac, B also needs Elektron's driver extension off ("Overbridge
Engine" in Driver Extensions), or it claims interfaces 1-3 as soon as the DN2 enters mode 6. The app should say
so when `obusb::choose_link` finds the interfaces owned.
