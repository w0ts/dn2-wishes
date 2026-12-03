# The frame record ring (remote debugging, step 3; 2026-11-28)

[R] measured / read, [I] inferred, [O] open. Plan: `remote-debug-plan.md` section 2, item 3.

**What it is.** The ColdFire pushes one frame (2,688 B) to the DSP every audio frame (1,500 a second) through
`skl_fill` (csrc/stocklink, only with `DN2_STOCK_LINK_FAST`, on by default). When that frame carries a trigger mask
(the frame's +34 note on, +36 note off, +38 filter envelope trig, +40 filter envelope off; one bit a DSP slot,
`mute-research.md`) `skl_frring` copies what the DSP was told into a ring in ColdFire RAM. Nothing in the firmware reads
the ring; the host reads it with PEEK. Mute, [STOP] and every knob ride in the same header, so the ring also shows the
state each note-on arrived with. ColdFire only: no DSP code, no DSP room.

**Why only frames with a mask.** The pushes are 1,500 a second; a ring of every one would hold 0.1 s. A frame with a mask
is an event (a note on or off, a filter trig): far rarer [I: not measured on the unit; the project had 109 note-ons in
a session of the drum bug, drum.md "A frame played twice"]. The push count and frame clock stored in each entry show the
gaps (`skl_pushes` is also PEEKable on its own). A stuck link still records: the ColdFire keeps building frames, so a
frame played twice by the DSP shows as ONE record here (the DSP's side of that is `dnfw.perc.fresh`).

## Layout (all big-endian, the ColdFire's own words)

RAM `0x476E5000..0x476F0000` (`pages.FR_RAM`, `FR_BYTES` 0xB000 = 45,056 B), in the gap between the wishes record
(ends `0x476E4200`) and the matrix (`0x476F0000`); 43,584 B used. Inside the test channel's PEEK window
(`0x40000000..0x48000000`, csrc/devtest/whitelist.c): no whitelist change. Declared in `dnfw.mods.waverider.ram()`,
checked by the `rammap` gate step.

| ring header (64 B) | |
|---|---|
| +0 | magic `0x46525231` ("FRR1"): written at the first record since the load; RAM from a restart that kept it is not trusted |
| +4 | entry size, 272 |
| +8 | entries, 160 (`pages.FR_N`) |
| +12 | total records since the load (the newest entry's sequence number) |
| +16 | header bytes copied from the frame's byte 0: 220 |
| +20 | where the slot-map copy starts in the frame: 2,648 |
| +24 | its length: 36 |

| entry (272 B) at `0x476E5040 + ((seq - 1) % 160) x 272` | |
|---|---|
| +0 | sequence number, 1-based; **written last** (0 while the entry is written), so a reader sees a whole entry or none |
| +4 | the frame clock `0x4058F8D4` (1,500 a second) at the push |
| +8 | the frame counter the push sent (`skl_fcount`, frame bytes 42..43, 1..0xFFFF) |
| +12 | pushes made (`skl_pushes`) at the push |
| +16 | the frame's bytes 0..219: the 218-byte header (notes at 2+2t, trigger masks 34..40, levels 116, machines 148, filters 180, `dnfw.waverider.frame`) and slot 0's first half |
| +236 | the frame's bytes 2,648..2,683: the slot map is the 16 words at 2,650 (the track of each DSP slot) |

Valid entries: sequence numbers `max(1, total - 159) .. total`, each in the slot its number gives. Anything else in the
RAM is stale (an old run) and ignored; `dn2tools.framering.read_ring` does exactly that, re-reads the entry's number after
its bytes and retries a torn read (the audio interrupt may write while a PEEK is served).

## Budget and cost

- **Size** from the measured free gap: 48,640 B free between the wishes record and the matrix [R: pages.py asserts]; the
  ring takes 43,584 B and leaves 3.5 KB beside the wishes record. 160 events: about 1.3 s at 120 events/s (a note is
  two events) [I].
- **Cost** (emulator, instructions on the fill routine, ~3,580 a push with the ring off): every push **+8** (four
  halfword loads and ORs for the mask test, then a branch); a push with a mask **+84** (about 90 instructions: a copy of
  63 longs and a handful of stores). 1,500 pushes/s x 8 + ~100 events/s x 84 = ~20,000 instructions a second [R:
  scripts/check_stocklink.py `ring`]. No heap, no lock, no stack beyond one return address; writes only the ring and
  `skl_fr_ptr` (the next entry, in our code's data: 0 after every load, so the first record rebuilds the header).
- Registers: d0, d2, a0, a1, free in `skl_fill`; the fill check holds every other byte and register to stock's.

## Host

`tools/dn2tools/src/dn2tools/framering.py`: `read_ring(channel, last=None) -> dict` (anything with
`peek(address, length)`; `last=40` reads only the newest 40 records: each entry is 272 B = 3 PEEKs, the whole ring ~340
PEEKs), `decode_entry`, `format_text(ring)`. Record fields: `seq, frames, t_s, counter, pushes, masks, slots` (the DSP
slots each mask names), `slot_map` (track of each slot), `notes, levels, machines, filters` (per track, raw words),
`header_hex`. It is independent of `dn2test`: `dn2test snapshot` can import it.

## Gate

- `scripts/check_stocklink.py` (the `linkfast` step; `fill` holds the ring writes outside the comparison, as the code's
  own chunk, `ring` proves them): 500 pushes through the real fill on stock 1.12's code with random frames (a third with
  masks), the ring stale-filled first and wrapped (170 records into 160 entries); read back with `read_ring` over the
  emulator's memory: exactly the pushes with a mask, the newest 160, each with its frame's header, slot map, clock,
  counter and push count; a push without a mask writes nothing. Negative controls: the mask test patched to record
  nothing, to record every push.
- `rammap`: the new range is declared and clear of what stock writes. `test_framering.py`: the decoder (wrap, stale
  entries, torn read, no ring) and that its constants are the firmware's.

## Needs the DN2 [O]

Nothing here ran on the unit: that a build with the ring boots and plays (the fill runs in the audio interrupt: the
brick-risk steps `boot`, `engine` and the rest of the gate have not been run on a build with it), that PEEK reads the ring
back, how many events a real pattern makes, and the ColdFire % with it (expected under 0.05 %: ~20,000 instructions a
second).
