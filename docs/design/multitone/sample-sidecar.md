# The sample sidecar in Wishes and stage 1: firmware notes (stage A, design only)

The shared format is the Multitone repository's `spec/sample-sidecar.md` (format `MTSP`, owner the kernel, sectors
0x4D8100..0x4DA13F, one place of 64 sectors per project slot). This page is where it would go in this repository's
code. Nothing is built. **[R]** read in code, **[E]** seen in the emulator, **[I]** inferred.

## 1. What exists to hang it on

| what | where | grade |
|---|---|---|
| stock's slot write 0x40040190, its one exit 0x40040282 -> `jmp mt112_slot_tail` -> `mt112_slot_written(slot, ok)` | `csrc/mtdata/boot112.S`, `boot112.c`; site `MT_SLOT_SITE` in `dnfw.waverider.coldfire`, `dnfw.mods.multitone` (stage 1) | [R] |
| it writes the slot stamp `MTWS` at 0x4D8002 + n, tie = CRC-32 of the slot's first sector read back (`mt_slot_stamp`) | `csrc/mtdata/boot.c` | [R] |
| the settings' SAVE hook (`mt1_ps_save_stub`, 0x400df89e): stock's saver task, before the slot is written: RAM only | `csrc/multitone/s1hook.S`, `s1member.c`; Wishes' own `wish_ps_save_stub` | [R] |
| the project's PID: the kernel's section of the settings record (`mt1_mem` rec, Wishes' record) | `s1member.c`, `csrc/mtdata/stamp.c` | [R] |
| the pool: bank A's directory page (mirror `DIR`, little-endian, `u32 address, u32 frames, f32 rate, u8 format`), banks B..D in `BANK_RAM`, names at +2056, long names in the meta block, the library id per slot (`LIBID`) | `csrc/sampler/link.c`, `banks.h`; `dnfw.sampler.machines` | [R] |
| who owns the pool now, a switch running, the list written: `pools.c` (`smp_pl_poll`, the superblock's owner) | `csrc/sampler/pools.c` | [R] |
| frames passing through the ColdFire: the loader (64 KB chunks, CMD_VERIFY sums), LOAD TO PROJECT's 64 KB stage, a recording's CMD_SEND windows, a host send | `csrc/sampler/link.c`, `rec.c`, `lib.c` | [R] |
| the library entry's adler-32 of the frames (+16; frames are little-endian int16, as the host tool packs them `<h`) | `csrc/sampler/lib.c`, `tools/dn2samples.py` | [R] |
| the 7D 03 receiver shared by stage 1 and Wishes (`PROTO 3`, commands 1..10) | `csrc/multitone/guestrx.c` (stage 1 via `s1rx.c`) | [R] |
| part 0 of Multitone's range: only the root (0x4D8000) and `MTWS` (0x4D8001..0x4D8082) are used; ERASE ALL MOD DATA never reaches below 0x5D8000 | `s1.h`, `mtdata.h`, `csrc/sampler/eraseall.c` | [R] |

## 2. The plan, file by file (stage B, after the User's answers)

1. **`csrc/mtdata/sidecar.c` + `sidecar.h`** (plain C, no stock address, as `stamp.c`): `mt_sc_build(out, max, hdr,
   entries, n)` (sorts, fills L, the CRC), `mt_sc_read(buf, len, slot_head) -> state`, `mt_sc_place(n)`. A host test
   compiles it on the Mac against the kit's Python (`conformance/mtkit/sidecar.py` in Multitone).
2. **`csrc/mtdata/xxh64.c`**: xxHash64 with ColdFire's multiplies (no 32x32->64), streaming (`init`, `update`,
   `final`) so a 64 KB chunk can be fed at a time; DNX's vectors in the host test.
3. **`boot112.c`**: `mt112_slot_written` calls one more build-provided function, `mt112_sidecar(slot, tie)`, after
   the stamp (the tie is the one `mt_slot_stamp` just computed; it returns it instead of dropping it).
   - **stage 1** (`s1member.c`): writes place `slot`'s first sector at once (N 0, flags 0, PID from its record,
     SAVES from the place's previous sector when its PID is the same): one read, one write, in stock's task like the
     stamp.
   - **Wishes** (`csrc/sampler/sidecar_w.c`, new): notes (slot, tie) only. Its UI-loop job (called from the pools'
     poll) writes the sidecar when `pools.c` says the owner is that slot and no switch runs; a newer note for the same
     slot replaces an older one; slot 128 is skipped.
4. **Wishes' identity table** (RAM, 512 global slots x 24 B: hash, adler-32, size, the slot's address and frames, a
   state): filled where the frames pass (the loader's chunk loop, LOAD TO PROJECT's stage, the recording's windows);
   kept with a resident span on a switch; cleared when a slot's frames change (where `LIBID` is cleared today). A
   slot whose state is not "done" goes out NOHASH with the header's PENDING; the job writes the sidecar again when
   the table is complete and the slot's first sector still gives the same tie. The adler-32 uses a deferred modulo
   (zlib's NMAX), not `lib.c`'s two divisions a byte.
5. **7D 03 SIDECAR (11)** in `guestrx.c`, `PROTO` 4: two sector reads a request (the slot's first sector and the
   place's sector holding the offset; the place's first sector too when the offset is past it), nothing cached.
6. **USED IN** in the +DRIVE browser's SAMPLE ACTION (`smp_page.c`, `rec.c`): a walk of places 0..127, a few sectors
   a UI pass, matching (adler-32, size) with the library entry's.
7. **ERASE**: nothing changes unless the User answers Q2 with "erase them" (then one span in `MT_ERASE_ALL` and
   `eraseall.c`'s floor).
8. **Gate steps**: `emu_sidecar.py` (stage 1 and Wishes cases of the spec's section 8), added to `ship_gate.py` in the
   same commit; stage 1 in `--profile stage1`.

## 3. Numbers behind the spec's section 5.3

xxHash64's lane (one 8-byte input) compiled for the DN2's core (`m68k-linux-gnu-gcc` 13, `-mcpu=5475 -O2`, in the
`dn2mk2-m68k` container): **123 instructions, 14 multiplies** (4 `mulu.w`, 10 `muls.l`), a 64-bit product made from
16-bit and 32-bit ones, as the core has no 32x32->64 multiply (gcc's own `u64` code calls `__muldi3` 8 times a
32-byte stripe) [R, static count]. About 16 instructions a byte; at the rough 105 M instructions/s of
`multiboot.md` that is 4..7 MB/s [I]. The pool is up to 400 MB and lives in the DSP's DDR, so hashing at save would
read it back from the +Drive (about 16.5 MB/s [I]): about 4 s for 20 MB, 90 s for 400 MB [I]. Hence: hash as the
frames pass (the loader's pace is the link's 0.7 MB/s: about 10 % of the ColdFire while a pool loads [I]).

## 4. Measurements stage B starts with

M1 the tie's strength (does the slot's first sector change on every save?), M2 xxHash64's real pace in the emulator,
M3 the loader's UI pass with hashing: the spec's section 8.
