# USB without 5 V on VBUS (2026-12-05)

**Result: dropped (the User, 2026-12-05: "drop the idea. remove the code ... i will use the usb hub").** Measured on the
DN2: hook N connected without VBUS (connects 1, about 5 s with RS 1 and no VBUS) and jank never saw the DN2. The DN2's
ULPI PHY read itself as vendor 0x0424, product 0x0004: an SMSC/Microchip **USB3300** by its datasheet (other SMSC parts'
IDs not checked). The USB3300 has no register that makes the PHY report VBUS present: its external VBUS indicator follows
the EXTVBUS pin, a board signal. So no firmware change can do it; a powered hub (or a 5 V injector on the DN2's side) is
the way. The code (`csrc/usbfs/novbus.*`, the `novbus` gate step, `scripts/emu_usb_novbus.py`) was not merged; what
follows is the design as tried.

The User: *"My whole point is that my host cannot provide 5v"*. jank (ESP32-S3 boards) and the FM-1 (Optimist) are USB hosts
that give no 5 V on VBUS. Stock 1.12 attaches only when it sees VBUS, so today a powered hub that injects 5 V is needed.
A computer (Overbridge, USB MIDI, USB audio), which gives 5 V, must behave exactly as before.

Marks: **[D]** read in stock 1.12's code (objdump of section 3), **[M]** measured in the emulator
(`scripts/emu_usb_novbus.py`), **[I]** inferred, **[O]** open: only the DN2 can answer.

## 1. Stock's attach and detach [D]

| address | what it does |
|---|---|
| `0x40005cde` connect | returns unless `0x4058f28c` (USB on) and `0x4058f2a8` (the USB mode) are non-zero; BURSTSIZE `0x204`; clears `0x4058f238`; USBMODE `0x1e` (device); PORTSC PFSC (bit 24) set or cleared from the mode entry's HS flag (`+0x24`); ENDPOINTLISTADDR `0x80000000`; EP0 OUT/IN dQHs at `0x80000000`/`0x80000040` (max packet 64, next dTD terminate); USBINTR `0x157`; USBCMD ITC cleared, **RS set**: the controller runs and the D+ pull-up goes on |
| `0x40005dcc` disconnect | USBCMD RS cleared (pull-up off), USBINTR 0; the mode entry's teardown (`+4`), `0x400055ce(mode, 0)`, configured `0x4058f288` = 0; clears `0x4058f2ac` |
| `0x40005e10` USB interrupt, OTG part | OTGSC (`+0x1a4`) BSVIS (bit 19) set: BSV (bit 11) 1 calls connect, 0 calls disconnect; then BSVIS cleared |
| `0x4000713e` the 4 ms tick | counts `0x4058f280` down; at 0, kind `0x4058f27c` 2: controller reset, `0x40006c52`, connect if BSV (`0x40007104`); kind 1: `0x40006bc6`: USB on again, connect if RS is 0 and BSV is 1 |
| `0x40006c16` mode switch, `0x40006b8c` / `0x40006bac` / `0x40006ada` | USB off (`0x4058f28c` = 0), disconnect, countdown 30 ticks with kind 0/1/2 |
| `0x40006dba` bus reset | endpoints flushed; outside a port reset: controller reset, `0x40006c52`, connect (no BSV test) |
| `0x40006ee0` bottom half, suspend | USBSTS SLI: the mode's teardown (entry `+4`), `0x400055ce(mode, 0)`, configured = 0 (RS stays 1); a resume after a configuration sets it up again |

So stock connects **only** through BSV (the OTG interrupt, or the tick's deferred reconnect after a mode switch) or through a
bus reset that only a host that already sees the pull-up can send. OTGSC BSV is the only VBUS sense in MAIN OS (three reads:
`0x40005e3e..0x40005e60`, `0x40006bf6`, `0x4000712c`).

## 2. The change: hook N

One test in stock's own 4 ms tick, after its countdown (`0x40007182`, `lea 0x4664bf20,%a2` replaced by a `jsr` that replays it;
`csrc/usbfs/novbus.c`, `novbus.S`). When, for **250 ticks in a row (1 s)**:

- USBCMD RS is 0 (the controller is stopped),
- OTGSC BSV is 0 (no VBUS seen),
- `0x4058f28c` is non-zero and `0x4058f2a8` is non-zero (stock's own two conditions for connect),
- `0x4058f280` is 0 (no reconnect of stock's pending),

it calls stock's connect `0x40005cde`. That is the whole change: the same function, from the same task stock calls it from.

| case | what happens |
|---|---|
| a host with VBUS (computer, powered hub) | BSV 1: the test never passes; stock's path alone, unchanged [M] |
| power-on, no host or a host without VBUS | 1 s after USB is up the pull-up goes on; a host without VBUS sees the attach, resets the bus, enumerates (stock's code from there) |
| a host without VBUS unplugged | the bus idles, the controller reports suspend, stock tears the mode down as for any suspend; RS stays 1, so the next host attaches as soon as it is plugged |
| a VBUS host unplugged | stock's disconnect (RS 0); 1 s later hook N connects again and the DN2 waits, pull-up on |
| a VBUS host plugged while waiting | the OTG interrupt calls connect again with RS already 1: the same register writes on a bus that is still idle (the host waits at least 100 ms after an attach before its reset) [I] |
| mode switch (USB CONFIG, the full-speed auto switch, Outbox 8) | stock's countdown runs first; hook N acts only after it, and only if stock did not connect (no BSV) |
| USB off / no mode | never (stock's own conditions) |

Not changed: the OTG interrupt, the bus reset, the suspend teardown, the mode switch, USB CONFIG, every descriptor, the
Outbox 8 path, the ULPI PHY (never written). Independent of the USB CONFIG row: whatever mode stock has, it attaches.

**Risks.** The D+ pull-up stays on with nothing plugged: 1.5 kΩ to 3.3 V on an open line, no current [I]. A host that sleeps
and still gives VBUS is stock's path. A host that suspends the bus without VBUS gets stock's suspend teardown and a fresh
enumeration on resume-by-reset (the same as a host waking from sleep).

## 3. What only the DN2 can tell [O]

- **Whether the pull-up goes on at all without VBUS.** The controller drives the external ULPI PHY (its part not identified,
  `docs/design/sampling/cue-study.md` (2)); some PHYs or boards gate the D+ pull-up, or the PHY's own supply, on VBUS. If the DN2
  stays invisible to a host without VBUS with this build, that is the answer, and the next step is the PHY's part number (a
  photograph of the chip by the USB connector) and its ULPI registers (VBUS override), read over the viewport `+0x170`.
- Whether the controller runs (SOF, FRINDEX moving) without a session.
- Whether jank's ESP32-S3 host stack enumerates a device on a port it gives no VBUS (jank's side).

**Stage 1 on the DN2 (f6a4b26c, 2026-12-05) [M on the unit]:** `novbus_rec` read magic NVB1, connects 1, OTGSC at the connect
`0x08303100` (BSVIE; ID 1, BSE 1 (below session end), BSV 0; BSEIS, 1msS), 81,188 ticks with VBUS, 13,260 ticks (~53 s) with RS 1
and no VBUS; jank (no VBUS, straight cable) never saw the DN2. So hook N runs and the controller stays running; the pull-up does
not reach the bus, or the host ignores it [I]. No controller reset happened in those 53 s (connects stayed 1), so stock's PHY
watchdog's viewport reads kept completing: the PHY was clocked without VBUS [I].

## 3b. Stage 2: the PHY's registers, read once (never written)

Two one-time snapshots through the ULPI viewport (`+0x170`), from hook N's tick (`novbus.c` `ulpi_snap`):
**A** at the record's tick 25 (100 ms; without VBUS the controller is still stopped), **B** after 500 ticks (2 s) with RS 1 and
no VBUS following a connect made by hook N (the link has asked for the pull-up if it ever will). Stock uses the viewport the same
way (its PHY watchdog `0x40006af8` writes `0x48000000`, a read of register 0, and tests ULPIRUN ten of its ticks later; `0x4058f298`
is 1 while that read is out). A snapshot waits while `0x4058f298` is 1; each read is one transaction with interrupts masked: viewport
idle (else BUSY), ULPIRUN + address (ULPIRW 0), ULPIRUN polled at most 256 times (else TIMEOUT, the snapshot stops), the byte
from bits 15:8. Never read: `0x14` (Interrupt Latch, a read clears it), the Set/Clear aliases, the extended range.

Registers, in order (`v[0..27]`): `0x00 0x01` Vendor ID low/high, `0x02 0x03` Product ID low/high, `0x04` Function Control,
`0x07` Interface Control, `0x0A` OTG Control, `0x0D` USB Interrupt Enable Rising, `0x10` Enable Falling, `0x13` USB Interrupt
Status (bit 1 VbusValid, 2 SessValid, 3 SessEnd, 4 IdGnd: the PHY's own comparators), `0x15` Debug (bits 1:0 LineState: D+ D-),
`0x16` Scratch, `0x30..0x3F` the immediate vendor range.

**How to read the answer.** B's Function Control (`v[4]`): XcvrSelect (bits 1:0) = 01, TermSelect (bit 2) = 1, OpMode
(bits 4:3) = 00, SuspendM (bit 6) = 1 means the controller did ask the PHY for the D+ pull-up: the PHY or the board does not
present it, or the host ignores it. OpMode 01 (non-driving) or TermSelect 0 means the controller itself held back (it gates the
attach on the VBUS state the PHY reports in RXCMD). With jank plugged in before power-on, B's Debug LineState (`v[10]` bits 1:0)
shows what is on the wires: 01 (J: D+ high) = the pull-up is there.

PEEK `novbus_rec` (layout name in `src/dnfw/mods/waverider_code.json`; `0x46ac3a1c` in the stage-2 build): `+0x0C` connects made
by hook N, `+0x10` OTGSC at the last one, `+0x14` ticks with BSV 1, `+0x18` ticks with RS 1, `+0x1C` ticks a snapshot waited for
stock's watchdog; snapshot A at `+0x20`, B at `+0x4C`, each: `+0x00` tick taken, `+0x04` viewport before (bit 27 ULPISS: PHY in
sync), `+0x08` 0xffffffff not taken / 0 complete / `reg << 16 | 0x100 BUSY or 0x200 TIMEOUT`, `+0x0C` fewest polls left,
`+0x10..+0x2B` the 28 bytes.

## 3c. Candidate PHYs and what firmware could set (datasheets read 2026-12-05)

| Vendor/Product ID | PHY | without VBUS (datasheet) | a VBUS-valid override over ULPI writes |
|---|---|---|---|
| 0x0424 / 0x0004 | Microchip (SMSC) USB3300 (DS00001783C); the ULPI PHY on Freescale's TWR-SER2 tower board | nothing says the pull-up needs VBUS; a peripheral should use SessVld, not VbusVld (Table 6-10 note) | none fixed: OTG Control `0x0A` bit 7 UseExternalVbusIndicator + Interface Control `0x07` bit 6 IndicatorPassThru take RXCMD VbusValid from the EXTVBUS **pin** (a board signal); SessValid has no override |
| 0x0424 / 0x0006 | USB3315/3316/3317/3319 (Linux "USB331x") | datasheet not read | not verified |
| 0x0424 / 0x0007 | USB3320 | VBAT may come from VBUS on bus-powered boards (a wiring option) | the same indicator bits as USB3300 [I] |
| 0x0424 / 0x0009 | USB3340/3343/3347 (USB334x) | "used as a Device only the VbusValid Comparator should be disabled" | **yes, RXCMD VbusValid only**: `0x0A` bit 7 = 1, `0x07` bit 6 = 1, bit 5 = 0 gives VbusValid "Fixed 1" (EXTVBUS is internally high; Table 5.5). Writes: 0x80 to `0x0B` (OTG Control set), 0x40 to `0x08` (Interface Control set). SessValid/SessEnd untouched |
| 0x0451 / 0x1507, 0x1508 | TI TUSB1210 / TUSB1211 | "does not strictly require VBUS to function" (needs VBAT and VDDIO) | none: `0x0A` bit 7 exists but no external indicator input on TUSB1210 (TUSB1211: the FAULT pin); vendor registers 0x80..0x87 hold no override |
| 0x04CC / 0x1504, 0x1506 | NXP ISP1504 / ISP1506 | ISP1504x1: the VBUS pin is "required in all configurations, except ... host-only with an external 5 V source" | none: `0x0A` bit 7 uses the FAULT pin |

Not checked: USB3311/3330, ISP1507/1508, Cypress, Maxim, ST STULPI01. The MCF54418 reference manual (24.3.4.1) says RS "causes
the controller to enable a pull-up on DP and initiate an attach event" and states no VBUS condition; that is not proof the
controller does not gate on the RXCMD VBUS state.
Sources: microchip.com 00001783C (USB3300); SMSC USB334x rev 1.2 Table 5.5; ti.com SLLSE09 (TUSB1210) section 9, SLLSE80
(TUSB1211); NXP ISP1504A1/C1 rev 01, ISP1506; NXP MCF54418RM chapter 24; Linux drivers/usb/phy/phy-ulpi.c (the ID table).

## 4. Checks

`scripts/emu_usb_novbus.py` (gate step `novbus`): no VBUS, connect at exactly tick 250 with stock's register words, once;
a pending reconnect waited for; with VBUS stock's reconnect at the countdown's end with the same words as on stock's own
image and never hook N (the viewport aside: snapshot A's one read); USB off or no mode: never; stock's own image never
attaches without VBUS (the problem). Stage 2: without a PHY each snapshot stops at its first read (A TIMEOUT, B BUSY), nothing
written over an unfinished read; with a modelled PHY every byte where the record says, every viewport write a read command
(ULPIRW 0) in order, 0x14 never; a snapshot waits while stock's watchdog read is out.
