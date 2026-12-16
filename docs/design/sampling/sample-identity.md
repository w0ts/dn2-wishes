# The sample identity and the sample sidecar in Wishes (2026-12-10)

The formats are Multitone's: the identity is the Digitakt II's (the Multitone repository's
`spec/sample-identity.md`, "the Multitone standard"), the sidecar is `MTSP` (`spec/sample-sidecar.md`). This page says
what Wishes does with them. Code: `csrc/sampler/ident.c` (the job), `csrc/mtdata/lookup3_dt2.c` (the identity),
`csrc/mtdata/sidecar.c` (the format, shared with stage 1), `csrc/sampler/lib.c` (the identity at import),
`csrc/sampler/link.c` (the pool's slots, the quiet test), `csrc/sampler/smp_page.c` and `rec.c` (USED IN).

## The identity

lookup3 (DT2's hashbig, initial value 0x43FA243A) over the 64-byte header (type 0, channels - 1, PCM bytes, 48000,
loop 0, 0, 0x7F: the User's D1), the frames big-endian, 16 zero bytes; then `| 1`. Size = 64 + PCM bytes.

## Where it is computed

| where a sample enters | identity |
|---|---|
| a library import from a host, or a recording saved to +DRIVE (`lib.c` w_begin / w_put / w_end) | computed from the frames as they pass, kept in `DN2H` |
| a library sample from before (the User's D2) | the background hasher: one sample at a time, 4 KB a UI pass, from the library |
| a pool slot loaded from the library (its LIBID) | the library entry's, looked up (2,048 entries a pass) |
| any other int16 pool slot (a recording kept in the pool, the host tools' samples) | the background hasher, from the pool's image, only while nothing else of ours uses it (`smp_id_quiet`) |
| a float32 slot | none (NOTPCM16 \| NOHASH) |

## `DN2H` (Wishes' own range, registry formats line 23, owner 3)

Sectors `0x5EF100..0x5EF1FF`: 16,384 hashes (`0x5EF100` + k / 128), then 16,384 ties (`0x5EF180` + k / 128),
big-endian u32, one per `DN2L` entry. Entry k holds when its hash has bit 0 set and its tie is the library entry's now:
`sum ^ first_sector * 0x9E3779B1 ^ frames * 0x85EBCA6B` (a RENAME or a MOVE keeps it; a deleted entry refilled does
not). The hash's sector is written first, the tie's last: a write cut between them leaves a tie that does not hold.
A whole copy lives in RAM. ERASE MOD DATA leaves it (the ties keep it right).

## The sidecar

Stock's slot write calls `mt112_slot_written` (the slot stamp), which notes the slot (`smp_sp_note`). The UI loop
writes place n once the pool is that project's (no switch running, its owner the slot, the active project the slot:
rule 2), within 20 s, else the note is dropped: every pool slot by `where` = bank x 128 + slot, REFERENCED from
`smp_fb_unused_scan` (every kit's sounds, every pattern's SAMP p-locks), PENDING while an identity is missing. Once a
whole sweep of the pool finds every identity, a PENDING sidecar is written again if its tie still holds (rule 6).
Writer 3, flags POOLS | ENGINES | REFS, version from Wishes' identity, PID none, SAVES 1.

## USED IN

The +DRIVE browser's SAMPLE ACTION gets USED IN for a library sample: two places a UI pass, each read whole, checked
(current, CRC) and searched for (hash, size). The screen: the progress, the projects' names, `n UNKNOWN` (a project
whose sidecar is none, stale, broken, or PENDING without it), or `NOT HASHED YET` for a sample the hasher has not
reached.

## SIDECAR (7D 03 command 16)

Answered by the shared receiver (`csrc/multitone/guestrx.c`, `mt_sp_cmd`); INFO's capabilities bit 5.

## RAM

`SMP_MIRROR + 0x460000 .. + 0x4A8000`: the two `DN2H` arrays (128 KiB), the pool's hashes and keys, the hasher's
buffer, USED IN's names, one whole sidecar (32 KiB).

## Room (measured 2026-12-10)

Wishes' image must fit the 2 MiB USB upgrade buffer. Main dd762792 has 2,311 B left; this code needs about 3.9 KB
more: it does not fit as it is. The choice is the User's (what goes, or a chunk loaded from the +Drive).
