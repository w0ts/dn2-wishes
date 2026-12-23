# Overbridge Engine local protocol (as Elektron's Digitone II app 2.26.10 uses it)

Measured 2026-12-17 from two localhost captures (`capture/ob1.pcap`: knob moves; `capture/ob2.pcap`: app start),
Overbridge Engine on macOS, DN2 running dn2-wishes 2.0.0 on OS 1.12. **[M]** measured, **[I]** inferred.

## Processes and ports [M]

```
DN2 -USB- DriverKit dext - Overbridge Engine (master, 46000) - per-device slave (46010, 46011, 46012)
                                     \- OverbridgeCoreAudioPlugin.driver -> CoreAudio device "Digitone II NAME"
```

| port | used for | framing |
|---|---|---|
| 46000 | device list, connect request (answer: name "Digitone II NAME", UID, ports) | `b1 68 de 3a` + u32 LE length + body |
| 46010 | plugin async: the DN2's requests/answers and parameter messages | `79 a3 71 36` + u32 LE length + body |
| 46011 | RPC async; opens with ASCII `OBAWG<hex id>` | not decoded yet |
| 46012 | audio port (no traffic seen: audio is in shared memory `OB0x2`) [I] | |

The slave's log names them: `pluginAsyncPort`, `rpcAsyncPort`, `audioPort`, `audioStreamId: OB0x2`.

## A client session, and its traps [M] (2026-12-17, `capture/probe.py` reads the kit this way)

1. 46000: send `01` (version 5), `04` (list). Read `02` (device attached, 12-byte UID) and `05` (description).
2. Send `07` + UID. Answer `08`: plugin async port, audio port, rpc port, audio stream id (`OB0x2`, `OB0x3`, ...).
3. Open the audio port (46011) and send `OBAWG` + 32 hex chars (the app's looks random per session [I]).
4. Open the plugin async port (46010); wait for the Engine's first `e0` message; then send requests.
5. Close 46010 and 46011 (TCP close is enough: the slave logs "IPC disconnected" and its counts go to 0).

- **`09` is NOT a client message.** It is the DN2 slave process's own client-count report to the master
  (`[async u16][audio u16]`, from the slave's connection, port 50016 here). A client sending it corrupts the
  master's view.
- **The master hands the ports to ONE client and keeps them reserved until that client really connects to them
  and leaves.** A client that takes the `08` answer and never connects blocks every later client (`-1` ports,
  Elektron's app included). Recovery seen: open 46011 + 46010 and close them; or the slave restarting.
- One async client at a time: our app and Elektron's app (or its VST3) cannot be connected together.

## Port 46010 bodies [M]

- `e0 02 00 00 | dir | seq | ff ff ff ff | 00 00 00 00 | message` : unsolicited messages.
  dir `02` app->Engine, `04`/`05` Engine->app. All-zero message every 3 s = heartbeat.
- `e1 02 00 00 | dir | seq | u32 BE request seq | u32 BE offset | piece` : requests (dir 00) and their answers (dir 02).
  **The answers' dir byte is not fixed [M 2026-12-17]:** `02` this morning (Wishes 2.0 test build, via the Engine),
  `00` later through the Engine (Wishes 1.1.1 TEST from slot 3: `e1 02 00 00 00 19 00 00 00 64 00 00 00 00 21 0e 00
  00 80 00 04 34 03 e0`, 1,020 B, + a 112-B piece at offset `03 e0`), and `00` straight over USB. Readers tell an
  answer by `e1 02 00 00` + the `21 TT` piece header and accept dir `00` or `02` (`obclient::kit::Reassembler`).

### Requests: `20 TT 00 II 00 00 00 08 00 08 ...`; answers `21 TT 00 II ...`

Large answers come in pieces of <= 992 B; each piece = 14-byte header
`21 TT 00 II 80 00 | u16 BE total | u16 BE piece length | u16 checksum | 00 00` + data. The joined data is an
**LZ4 frame** (`04 22 4d 18`).

| TT | index | decompressed | content |
|---|---|---|---|
| `0e` | 0 | 10,752 B | **active kit**: `be ef ba ce`, version 4, name "KIT 1"; 16 track sounds of 359 B, names at 72 + 359 t; then MIDI track records ("MIDI 1", VAL1..) |
| `28` | 0..7 | 6,144 B each | sound library (Preset Browser) pages: names + tags |
| `2a` | 0..7 | 2,560 B each | +Drive kit library, banks A..H (SOLID, VERB, ...) |
| `1a` | 0 | 1,024 B | not decoded (settings?) |
| `26` | 0 | 3,072 B | not decoded |
| `11` | 0 | 79 B plain | not decoded (mixer / routing? `81 20` x16) |
| `0a` | 0x10 | 18 B plain | the master compressor's routing: the 4-byte mask after the 14-byte piece header [R, 0x400d5e32] ("Compressor routing" below) |
| `2e` | | 16 B plain | not decoded |

**Machine type in the kit:** sound record byte 244 (from the record's start, name at +12): measured
`[4, 2, 56, 0, 0, 52, ...]` for T1..T6; T1..T3 equal the firmware's own STATE (4 MIDI, 2 FM Drum, 56 DRUM).
This is the firmware's stored-sound layout (dn2-wishes `docs/design/machines/machine-list.md`: `stored[244]`):
**our machines' sounds arrive raw through Elektron's own channel**; the app decodes them with our tables.

### Parameter messages (20-byte message, 34 B body) [M]

`KK 05 | 2 B | 2 B | 00 06 | 00 06 | 4 B checksum | 00 TT | PP PP | VV VV`

- `KK` = `10` app->DN2 (set), `30` DN2->app (changed). Payload = 6 bytes: track `00 TT` (0-based),
  parameter id `PP PP` (u16 BE), value `VV VV` (u16 BE: high byte = the 0..127 value, low byte = fine).
- Checksum = byte sum of the 6 payload bytes; the DN2 puts it in the field's first half (`00 76 00 00`), the
  app in its second half (`00 00 00 7d`). Both checked on every captured message.
- Examples: app TRK 2 Tune: track 01, param `01 3c`, `3f 00` (63). DN2 T3 DRUM knob A (TUNE): track 02,
  param `01 02`, `67 0a`.
- On T3 (our DRUM) 22 parameter ids were seen (`0027`, `0030..0033`, `00fe..0116`); about 6 of them changed
  every ~70 ms together (`00fe 00ff 0102 0106 010a 0110`): the sequencer's p-locks or a modulation playing
  [I, not checked].
- **Parameter id = field +0x20 of the firmware's parameter record** (stock 1.12: 321 records of 60 B at
  0x401f83a4; unique, 0x0000..0x0183 with holes), NOT the record's index [R+M]: FM Drum Tune = record 263,
  +0x20 = 0x013c (seen on the wire); Active Track = record 15, 0x000f (seen). Names, ranges, CCs:
  `design/params.json`. Wishes 2.0 changes no id.
- **Our machines reuse WaveTone's ids 0x00fe..0x0116**: an id's meaning depends on the track's machine type
  (id 0x0006), and for DRUM / MONOMACHINE on the selector (id 0x0100), for PERC on its TYPE (0x010d).
- **DRUM: 0x0102 = DCAY (knob B)** [M 2026-12-17]: `dn2app --set 3 0x0102 0x5600` turned T3's DCAY 81 -> 86 in
  the kit read back (nothing else changed), `0x5100` restored 81. The code reading (A = TUNE = 0x00fe) holds;
  in the recordings the User turned B first.
- **Writes are not echoed**: the DN2 sends no `30 05` for a value the app set; check a write by reading the kit
  (`0e`) back [M].
- `30 1b ... 00 TT 00 0f 00 TT`: the active track changed (T2 -> `01`, T3 -> `02`) [M].

### Message classes, app -> DN2 (`10 cc`) [M emulator, R code] (2026-12-17)

Measured on stock OS 1.12 in the dn2-wishes ColdFire emulator (its Overbridge parser 0x40132dd8 fed the same `e0`
bodies the app sends, then the kit read back with `20 0e`); the class dispatch read from the 1.12 code (0x400d6842).
General form: `10 cc | 00 01 | u32 BE payload length | u16 BE payload length | 00 00 | u16 BE byte sum | payload`.
**The app sends only the five classes below; `obclient::send` is the one allow-list (any other class is refused
before a transport sees it).**

| class | payload | what it does |
|---|---|---|
| `05` | `00 TT \| id \| value` | a sound parameter, stored in track TT's record. **Never a kit FX id:** `10 05` with THR (0x00a0) changed T1's own record (rec+164 = `44 + 2*slot`), DEC rec+128, MOVD rec+178: it corrupts the track's sound. Ids 0x0006 (machine type), 0x0007 Solo, 0x0008 Mute, 0x000a Track Level: no kit byte changed, no machine commit |
| `06` | 125 B sound header (`obclient::header`) | **the only message that commits a machine** (0x40031880 when the type differs): T2 FM Tone -> WaveTone, machine block to defaults, every other header field stored 1:1 in the record. The app builds it from the current record and changes only the type |
| `09` | `00 10 \| id \| value` | a kit FX / master value (track field 0x10): cell `5760 + 2c` of the kit (`obclient::send::kit_fx_cell`). Measured: chorus DPTH 5810, delay TIME 5824, reverb DEC 5844 (u16), ext IN 5858, MOVD 5880, THR 5882, SCS 5892 (0x00a5 and 0x00a6 alike), pattern VOL 5898 |
| `0f` | `00 TT \| 00 0a \| value` | track level: kit header `28 + 2*TT` (T1 0x4000 -> 0x40, T6 0x5500 -> 0x55) |
| `0a` | the mask, u32 BE (4 B, no track field) | the master compressor's routing, every bit at once [R only: read from the 1.12 code 2026-12-21; not yet measured on a DN2 or in the emulator] ("Compressor routing" below) |

Others the 1.12 parser takes and the app never sends: `10`, `11` (16 x 4 bytes: the `11` object's layout, not
decoded), `13`, `1b`, `1d`, `2d`, `2e`. A machine changed on the DN2 makes it send `30 04 ... 00 TT 00 00 00 01`
(the track's sound was replaced) [M].

**Class `09` here is NOT the control `09`.** This `09` is the second byte of a 20+ byte parameter message inside an
`e0` async body on the plugin channel (46010 through the Engine, USB EP 0x02 direct). The control `09` above is a
46000 frame body (`09 00 00 00` + counts) the DN2 slave sends its master; a client sending it corrupted the Engine
master. `OverbridgeTransport::send_checked` writes only on 46010 (`send_async`); nothing in the app writes 46000
except `01`, `04`, `07` and the `0e` keep-alive.

### Compressor routing (KIT menu > COMPRESSOR ROUTING) [R 2026-12-21, captured kits M]

Which sources feed the master compressor: one u32 mask per kit (`obclient::comproute`). Read from stock 1.12's code:
the menu view `CompressorRoutingMenuView` (draw 0x400740f6, keys 0x40074822) tests bits of the kit FX storage's u32 at
+202 (0x4002fda6) and sets them (0x4002fd14).

- **Bits:** 0..15 = T1..T16, 16 = IN L, 17 = IN R, 18 = the send FX (page 2 draws L, R, FX for bits 16 + i). MIDI tracks
  cannot be selected on the DN2. With Dual Mono off (record 148, id 0x9c) a key on IN L or IN R sets both bits to the
  opposite of the pressed one (0x40074894).
- **In the kit object (`20 0e`): offset 5956, u32 BE.** The FX object's mirror pointer is kit + 5804 (0x40031f8c) and the
  serializer 0x400dcf34 copies 70 cells through the table 0x401fd160, then the mask storage +202 to mirror +152, and clears
  mirror +156..+160. Measured: every captured kit (`testdata/kit_probe.raw`, `live-kit.raw`, `kit-with-links.raw`) has
  `00 00 ff ff | 00 00 00 00` there: tracks on, inputs and FX off.
- **Write: `10 0a`, payload = the mask (4 B).** The class dispatch (0x400d6c4c) passes the payload's first long to the
  mask setter 0x4002fde0; there is no range check, so `obclient::send` refuses bits 19 and up.
- **Read alone:** `20 0a 00 10` is answered `21 0a 00 10` + 4 B (0x400d5e32). The app reads the kit instead.
- Not known: whether the DN2 tells a host when the routing is changed on the DN2 (no `30 0a` seen yet); the app sees
  it at the next kit read (2 s).

### dn2-wishes' own values: FILTER 2, ENV2, LFO 4, the matrix (stage 2b, static) [R]

None of them is in the 359-B sound record and none has a parameter id. dn2-wishes keeps them in a **wishes record**
(TLV: WT_MX_ROUTES 0x0010, WT_MX_ENV 0x0011 = ENV2 or LFO 4, WT_MX_LFO 0x0013, WT_FLT2 0x0015, WT_MX_SETUP 0x0018) in
RAM and on its +Drive; the stored sound carries a 14-byte **link** in lane ids 4..28 = record bytes 36, 44, .. 84
(the LFO region's first cells; dn2-wishes `csrc/wishes/wish.h`). The kit object therefore shows only the link
(`obclient::wishes::sound_link`; captured: T1, T4 linked). The record is readable only through dn2-wishes' SysEx GET
(command 13, by hash), not Overbridge. Their edits go through `wish_put`, not stock's setValue: no `30 05` [I]; no id
to write with `10 05`. The LFO DEP cells hold the stored form (route depth x the LFO's attenuverter), not the knob.
Between two kit reads the link lane and the DEP cells moved on T4, T7, T16 (capture/obj2 vs kit_probe.raw) [M].

## Next

1. Map the parameter messages: track, parameter id, value width, for stock and our machines (dn2-wishes knows each
   machine's slots 25..64).
2. The other object types; 46011 RPC; writing a kit/sound back (Load/Save) only after reads are understood.
3. A Rust client that connects like the app (46000 connect, then 46010) and prints the kit.
