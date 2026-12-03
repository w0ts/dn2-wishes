# Overbridge with the mod (v0.41)

The owner asked (2026-11-05, ROADMAP 1b) whether Overbridge is supported on the mod, after
Pablo Se7en's report that Overbridge did not detect his DN2.

## What is known

- **Pablo's report was the Overbridge suite's version, not the mod.** The plugin said the OS
  version was incompatible and asked to update the suite: Overbridge 2.26.10 is the first to
  support Digitone II OS 1.11. ptkrm confirmed v0.39 + Overbridge 2.26.10 + Windows 11 + Live
  12 works (Discord, 2026-11-05).
- **The mod never touches** the USB descriptors or Elektron's OS version string
  (`dnfw/safety.py`, `modversion.py`): to the computer it is a Digitone II on OS 1.11.
- **Overbridge's channels and the mod's link are apart** (`docs/research/sharc/link-research.md`): Overbridge
  moves SHARC TDM slots 0..13 (main, tracks 1..16, FX returns, the input) and the reply
  records; the mod's sample link uses TX slots 8..15 (which mode 6 leaves alone on frames
  without USB data) and RX slots 14..15.
- **A tempo-follow report (Pablo, 2026-11-06)**: with Overbridge's plugin the Digitone
  follows the DAW's tempo even with CLOCK RECEIVE off. That is Overbridge's own sync, set in
  the plugin, not MIDI clock and not the mod.

## What the gate proves (step `overbridge`, `scripts/gate_overbridge.py`)

No byte the build changes lies in an instruction Overbridge's audio path can run. From the
mode-6 packet builder (`0x40003118`), the USB-to-TX input (`0x40003376`), the USB writer
(`0x40004734`), the USB mode's getter (`0x40006c4a`) and the audio interrupt up to the
link's hook, the stock code is followed through every branch and call (1,907 instructions
on v0.41): none is patched. The audio interrupt's only patch is the link's documented hook
at `0x40026098`, where every transmit-fill mode has already run. A negative control, rooted
at a site the build does patch (the lock applier), must find it, so the detector is shown
to work every run. Indirect calls (38, through function pointers) are not followed; they are
listed in the step's record.

## What only the unit can confirm (the owner's checklist)

1. **Detection.** Overbridge 2.26.10 or later. SETTINGS > SYSTEM > USB CONFIG: OVERBRIDGE.
   Overbridge Engine shows the Digitone II, online.
2. **Streams.** In the DAW, the plugin (or the Overbridge audio device): main, a few tracks,
   the input. Put a sample machine, a Waverider, a Machinedrum and a Monomachine machine on
   tracks; each track's channel carries its track.
3. **The plugin with our machines.** Open the plugin's sound page on a track with one of our
   machines: it should show the track (parameter names may be generic); nothing crashes.
4. **The sample link while streaming.** With Overbridge streaming: load a sample to the
   project (+DRIVE, LOAD TO PROJECT), record a take, play a REC buffer. Audio keeps streaming,
   and the take and the sample are right.
5. **DSP load.** Hold FUNC on a busy pattern (the load meter) with and without Overbridge
   streaming: report both numbers.
6. **The +DRIVE preview** is not heard through Overbridge (paQ, v0.35): expected, as the
   preview is added to the analog main after the mix Overbridge takes. Note if that matters.

If the plugin refuses a kit with our machines, use Overbridge's audio device in the DAW
without the plugin. If Overbridge itself fails, that is found before anything else ships.

## Streaming's CPU cost (2026-11-29, branch claude/ob-fast)

The User: "I want to be able to use Overbridge". Measured on the DN2 with the CPU profiler (`dn2test profile`): the
ColdFire 97 % busy with Overbridge streaming against 80 % without. The PC of each sample says where the streaming part
goes (1 % of the CPU is ~1,667 cycles of a 32-frame period at 250 MHz):

| where | % of the CPU | what |
|---|---:|---|
| the builder's receive-frame reads (`obf_build_pair`) | 3.0 | 14 precise uncached loads a sample (448 a period), ~10 cycles each |
| the builder's records copy | 1.06 | 84 B a sample, SRAM to SRAM |
| the builder's loop and per-sample overlap tests | 0.76 | |
| `0x40003118`'s packet bookkeeping | 1.23 | globals re-read a packet, the header loops |
| `0x40005a86` (stock's USB "add a transfer descriptor") | 1.72 | 1.1 of it inside its level-7 section: ~8 USB controller register accesses a packet (the hardware's handshake and prime). Not touched |
| the input (`obf_in32` + `0x40003376`) | +1.0 net | without streaming `obf_clr` clears the same transmit frames |

The rest of the 17 % was not streaming: PARA's `pv_out` (+3.2 %: the two runs' chords differed) and ~3 % spread
over our engines (state or bus contention, not settled).

Changes, each bit-identical (`scripts/check_stocklink.py` obbuild / obcache / obin, the gate's linkfast; Unicorn, a
period of 32 frames):

1. **The input as one loop** (`obf_in_loop`, site 0x40003480): one 32-byte movem a frame, no call, save or overlap
   test a frame when the run cannot overlap: 1,224 -> 487 instructions (stock 1,736).
2. **The builder's overlap tests once a call**: 1,903 -> 1,401 instructions (stock 4,305).
3. **The receive frames through the cache** (the runtime switch `OBCACHE`, off by default): each frame's four lines
   pushed (CPUSHL by physical address, CACR SPA; DPI clear: invalidated), then read as line fills: 448 -> 0
   uncached loads a period. The emulator proves the routine's bytes from the same DDR words, not the cache: the DN2
   A/B with the switch decides both its time (the fills against what they evict) and that no line is ever stale.

Not done: `0x40003118`'s bookkeeping (~100 removable instructions a period, ~0.1 %); stock's USB driver; the eDMA
copy (free channels by a static read of stock 1.12, as `cpu-dma.md`: 0..13, 16..27, 30..33, 38..47, 49, 51..58, 60..63; no free
SRAM for a staging buffer, and the builder's destinations are known only packet by packet, so a DMA version means
re-implementing the packet bookkeeping and an eDMA model in the Unicorn harness, for a gain that overlaps item 3's).
