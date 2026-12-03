# Full-speed USB AUDIO/MIDI on the DN2: feasibility (read-only study, 2026-11-29)

Nothing built, run or flashed. Source: stock 1.12 disassembly `scratch/filter-pages/locks/main112.dis`, bytes of
`scratch/sec112/section_3_MAIN_OS.bin`. Tags: [D] read, [I] inferred, [O] open.

## 0. Two corrections to the earlier notes

- **The section file starts at 0x40000400, not 0x40000000** [D: the bytes of `0x40005d16` sit at file offset 0x5916].
  `usbdesc_static.py` uses BASE 0x40000000, so its addresses are 0x400 low: the descriptor table is really
  `0x402fc1bc..0x402fc530`; "0x402fbfb1" is really the device descriptor at `0x402fc3b1`.
- **pid 0x0b34 is Overbridge; class-compliant AUDIO/MIDI is pid 0x1034** [D: mode table below, and
  `docs/research/coldfire/service-commands.md`]. The UAC2 config (2 ch x 32 bit, iso OUT 0x03 / IN 0x83 mps 56,
  feedback 0x82 mps 4, MIDI bulk 0x01/0x81 mps 512) is `0x402fc3c3`, 0x148 bytes, and belongs to pid 0x1034.

## 1. Does the firmware know the speed? What drives PFSC?

- **USB mode table** `0x40287af0`, 7 entries x 40 B, picked by `0x40006c16`/`0x40006c52` (mode in `0x4058f2a8`,
  entry pointer in `0x4058f2a4`) [D]. Entry = {setup fn, teardown fn, device desc, config desc, config len, 0, 0,
  string table, 9, **HS flag**}:

  | mode | pid | config | HS flag | what |
  |---|---|---|---|---|
  | 1 / 2 | 0x0134 | MIDI only, bulk 64 / 512 | 0 / 1 | USB MIDI, FS / HS variant |
  | 3 / 4 | 0xffff | CDC, 64 / 512 | 0 / 1 | service serial, FS / HS |
  | 5 | 0x1034 | UAC2 + MIDI (0x148 B) | 1 | **USB AUDIO/MIDI** |
  | 6 | 0x0b34 | vendor (Overbridge) | 1 | OVERBRIDGE |

- **PFSC is the entry's HS flag, nothing else** [D]: `0x40005d16 cmpl a0@(36),#1` -> HS flag 0 sets PORTSC bit 24
  (force full speed), 1 clears it. USB CONFIG setting -> mode: 0 -> 2, 1 -> 6, 2 -> 5 (`0x400cf216` at boot,
  `0x400f46d6`, `0x40104dc2..0x40104e02`) [D]. Modes 1 and 3 (the FS twins) have no caller with those numbers [D for
  the call sites found; I that they are dead]. So there is no hidden "force full speed" for AUDIO/MIDI: its entry
  says HS. A forced-FS AUDIO/MIDI mode is exactly the pattern stock already has for MIDI and CDC.
- **PSPD is never read** [D]: PORTSC (`+0x184`) has three accesses: the PFSC write above, PTS = ULPI at `0x40006d1c`,
  and `btst #8` (port reset) at `0x40006df2`. No `%aN@(388)` access to the block (the one indirect base, `0x400064ce`,
  is ENDPTCTRLn). No descriptor choice, packet size or SOF handling depends on the connected speed. No
  OTHER_SPEED_CONFIGURATION / DEVICE_QUALIFIER (stalls live) [D].

## 2. The iso path (mode 5) and what a full-speed variant changes

- **Endpoint setup** `0x400040a6` (mode 5's setup fn) [D]: dQH caps EP2 IN (feedback) `0x40040000` = Mult 1, mps 4;
  EP3 IN and OUT `0x40380000` = Mult 1, mps 56; ENDPTCTRL2/3 iso (`0x00c40000`, `0x00c400c4`); MIDI via `0x400044b8`
  (the HS 512 path; `0x400044c2` is the FS 64 one); rate table `0x4058eef8..f04` = `0x00060000` (6.0 frames);
  registers the rate meter `0x40003732` as a SOF callback.
- **Pipe -> dQH** (`0x401d0a4c`): 3 = EP3 OUT, 6 = EP2 IN (feedback), 7 = EP3 IN [D].
- **IN** `0x40003d00` (called from the SSI ISR's mode-5 fill, 32 frames per 0.67 ms) [D]: one dTD per packet into a
  16 x 56 B ring at `0x80009000` (SRAM); frames per packet = integer part of a 16.16 accumulator of the rate
  `0x40287a84` (6.0 nominal); dTD token = bytes<<16 | active, no MultO; queued on pipe 7. The controller sends one
  dTD per (micro)frame at Mult 1, so **the clock is the bus frame**, not the SOF interrupt [I from ChipIdea].
- **OUT** `0x400038a0`: 56 B receive dTDs, buffers `0x80009380` + 56 x i (16), pipe 3; the reader `0x40003ede` takes
  frames = received bytes / 8, so it adapts to any packet length [D for the code; I for FS].
- **Feedback** `0x4000396e`: after each OUT completion, 4 bytes (byte-reversed 16.16 rate `0x40287a7c`) from
  `0x4e709300`, pipe 6, dTD 4 bytes [D]. HS format 16.16 frames per microframe.
- **Rate meter** `0x40003732` (SOF callback; SOF interrupt enabled only to take one stamp pair): DMA timer
  `0xfc07800c` ticks (24.576 MHz = 512 per frame [I from 6.0 = 3072/512]) over FRINDEX deltas (>= 1024 units),
  IIR 82/4014 >> 12, every 1024 packets into the 4-slot table [D].
- **Full-speed variant needs** [I]:
  1. descriptors: FS device desc + FS config: iso IN/OUT mps >= 392 (49 frames x 8 B; 0x188), feedback mps 3,
     MIDI bulk 64, bInterval 1 (= 1 ms at FS) unchanged;
  2. dQH caps: 56 -> 392 (EP3 IN/OUT), 4 -> 3 (EP2 IN); MIDI through `0x400044c2`;
  3. per-packet frames x8: rate init `0x00300000`, the meter's `lsrl #3` at `0x40003810` dropped (if FRINDEX at FS
     still counts 8 per ms, [O]: the emulator assumes 8/ms; NXP device-mode FRINDEX at FS is not checked);
  4. ring strides 56 -> 392 (IN `0x40003dbe..c4`, OUT `0x400038fc..0x40003904` and token `0x00380080`), ring
     bases moved: 2 x 16 x 392 = 12.5 KiB (or 2 x 8 = 6.3 KiB) of SRAM or uncached SDRAM [O: free SRAM, our own
     mods' SRAM use];
  5. feedback 10.14 in 3 bytes = (16.16 rate x 8) >> 2, dTD 3 bytes (`0x00040080` -> `0x00030080`, `#4` -> `#3`);
  6. the SOF stamp table use in `0x40003a06` / `0x40003a52` (index `0x4664bf40`) [O].

## 3. Size, risk, host acceptance, proof

- **Shape** [I]: a new **mode 7 = AUDIO/MIDI FS** (HS flag 0, so stock's own PFSC code forces full speed on every
  host, the Mac included; no PSPD detection, no dual descriptors). Mode 5 and 6 code paths stay as they are: every
  hook tests `0x4058f2a8 == 7` and falls through to the stock instructions. Chosen by a hidden mod setting that
  turns the AUDIO/MIDI choice into 7 at the 3 mode-select sites (or a 4th USB CONFIG item [O: menu table]).
- **Size** [I]: mode table relocated to 8 entries (2 `addil` sites), 3 select sites, a copied setup fn (~0x110 B
  with new constants), ~8 hooks in the IN/OUT/feedback/meter code (6-byte jsr each + ~0x150 B of mod code), data
  ~0x170 B (descriptors) + the rings. About **0.6-0.8 KB code+data, ~14 sites inside Elektron's USB driver**, all
  in the audio-streaming ISR path. Overbridge (mode 6) never reaches any hook.
- **Risk** [I]: the hooks sit in interrupt code; a mistake hangs USB or the audio ISR, not the flash. HS behaviour is
  the same instruction stream except the extra test-and-branch (a few cycles per packet). USB is not covered by the
  `stockout` step (that is DSP audio).
- **Hosts** [I]: macOS and Linux accept UAC2 at full speed (Linux snd-usb-audio reads 3- or 4-byte feedback; macOS
  wants 3-byte 10.14 at FS [O]); jank's own host driver already parses UAC2 and wants "a packet that holds a
  millisecond" with mps <= 600 (`jank/core/jank_uacdesc.h` JU_MPS_MAX) [D], so 392 fits; FS frame budget
  392 + 392 + 3 + bulk < 1500 B [I].
- **Proof**: (a) emulator gate step on `emu_usb_stall.py`'s base (it already drives stock's SET_CONFIGURATION and
  models FRINDEX/prime): mode 5 must write the same dQH/dTD/token words as stock, packet for packet; mode 7 must queue
  48 +- 1-frame packets, 392-byte OUT dTDs and 3-byte feedback; (b) the real DN2 on the Mac in mode 7 (forced FS, no
  hub needed) and then through the hub on jank. Enumeration and streaming are hardware-only [I].

## 4. Verdict

**Feasible, medium (not small, not big).** No missing capability: the controller, PFSC switch and FS twins exist,
and nothing depends on the detected speed. Main blocker: ~14 hooks inside stock's USB audio ISR path plus 6-12 KiB
of DMA-reachable ring memory [O: where], and one unknown that decides the rate maths: what FRINDEX counts at full
speed on this core (one usbprobe read in a forced-FS mode answers it).

## 5. Measured on the DN2 (2026-11-29, a side session)

- Monitor CALL 0x40006c16(1) switches USB to stock mode 1 (FS MIDI) and (6) back; both worked, the port re-enumerated as "Digitone MIDI" / back to "Digitone OB". [M]
- **FRINDEX at full speed counts 8 per ms**, the same as high speed: PORTSC speed bits 0 (FS), mode word 1, five 0.5 s intervals 7.98-8.01 per ms against DTCN0 at 132 MHz; HS control (mode 6, speed bits 2) 7.99-8.01. [M]
- So fs-patch.md section 2 item 3 stands as written: per-packet frames x8, the meter keeps its lsrl #3. Open left: buffer RAM, feedback format on macOS.
