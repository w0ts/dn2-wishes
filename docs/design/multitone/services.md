# Multitone's services (MTSV, stage 1 1.1, 2026-12-10)

**Why.** The sample identity engine and the sidecar writer (`csrc/mtdata/ids.c`, `sidecar.c`, `lookup3_dt2.c`)
cost Wishes about 1.6 KB of its 2 MiB USB image. The User: "Can we call multitone function from flash? That would be
better". Stage 1 keeps the code resident; a guest carries 8-byte forwarders.

**Where.** A third CODE chunk of stage 1's image at `MT_SV_AT` 0x47EF0000, the top 64 KiB of the window's container
part. `mt.h MT_WIN_END` is lowered to it, so `MT1_CONT_MAX` is 3 MiB - 64 KiB (2 MiB - 64 KiB since stage 1 1.3.0, MT1_IMG_MAX 5 MiB; nothing staged is near it: Wishes'
ranges 703,417 B, RIFT's 820,863 B, stock's 754,718 B). The platform loader copies it at every boot, before the
kernel's chunk (`dnfw.mods.multitone.apply` joins [services, kernel, debug channel]): the kernel's `mt_init` may chain
a guest from the loader's call (nobs2 B2). Measured: no guest writes the window (Wishes boot + engine, RIFT boot).

**The table** (`csrc/mtdata/services.h`): magic `MTSV`, version major << 16 | minor (1.0; 1.1 since 2026-12-12, entry 16 below), count, len, CRC-32 of the
chunk from byte 24, stage 1's release (1.1.0 = 0x010100), then {fn, caps} per entry. An index never changes; a new
entry is appended with minor + 1. `scripts/gen_multitone_code.py` links it (`services.c` first), refuses any data,
BSS or address outside the chunk, and writes len and the CRC.

**The rules of its code.** No data, no BSS, no stock call or address: the +Drive through the caller's `struct
mt_io`, the sampler through `struct mt_ids_host`, every state in the caller's RAM (`struct mt_ids`). It runs in the
caller's task and stack.

**A guest's side.** `svstub.c` checks the table once a boot (magic, major, bounds, CRC, the entry inside the chunk);
`svstub.S` forwards each call (`moveq #idx,d0; jmp sv_go`), or answers 0 and calls nothing. Wishes' `svneed.c`
(`mt_sv_need`) tells the User once a boot per service, in our message box, only at the action that needs it:

| Multitone | a SAVE (the sidecar) | USED IN |
|---|---|---|
| none (flashed as the OS, STOP) | SIDECAR:NO MULTITONE | USED IN:NO MULTITONE |
| stage 1 1.0.x (no services) | SIDECAR NEEDS MT 1.1 | USED IN NEEDS MT 1.1 |
| a chunk whose CRC fails | MULTITONE DAMAGED | MULTITONE DAMAGED |
| 1.1 | written, no message | the list, no message |

The silent paths (the background hasher, an import's identity, SIDECAR from the computer: status 1) use `mt_sv()`
alone. Stage 1's own `s1sp.c` (the empty sidecar after stock's slot write) goes through the same forwarders.

**Checks.** Wishes: `wsidecar` (`scripts/emu_wsidecar.py`, the four rows above; 1.1 under a RAM-guard row: the whole
chunk constant). Stage 1: `coldfire` scans the services' code, `s1sidecar:member` (the sidecar through the services),
`s1sidecar:badsv` (a broken chunk: the stamp alone, SIDECAR status 1), and the RAM guard gives the chunk a
whole-constant row (`emulib/ramguard.py`).

## Wishes' own copy (MT_SV_OWN, 2026-12-13)

**Why.** The User: a Wishes without Multitone keeps the sample record on SAVE and USED IN. `dnfw.waverider.cpage`
`SV_OWN` (True since 1.1.0 (batch)) links the kit's `sidecar.c`, `ids.c` and `lookup3_dt2.c` into Wishes' chunk and defines
`MT_SV_OWN`: `svstub.S` builds no forwarders, `guestrx.c` always offers SIDECAR (INFO bit 5), `ident.c` needs no
service, and `svneed.c`'s messages (the table above) are never told (not linked). `svstub.c` stays: the guest-size
limits are still read from stage 1's entry 16 when stage 1 is there. `SV_OWN = False` gives the services route back.

**Its cost** (measured 2026-12-13, fed468d4 + SV_OWN): text +4,712 B; the image as the USB upgrade counts it 2,100,093
of 2,097,152 B (-2,941; main with the services route +89). As a Multitone guest it fits every bound (the MAIN OS
unpacked 3,858,932 of 4,194,304 B); flashed as the OS it would not. The User (2026-12-13): "wishes is guest only for
now, we will slim it later (2.0), if needed": the guest checks bind (`dnfw.safety` rule 6, `guestfit`), the 2 MiB is
printed as information, as for 1.1.0.

**Checks.** `wsidecar` with the own engine (no `mt_sv_need` in the build's symbols): in all four cases no message,
place 5's sidecar written and valid by Multitone's reference (`conformance/mtkit/sidecar.py`), USED IN run by
Wishes' own `mt_ids_uin_start`, no service of the chunk called; under 1.1 the cross-check: Wishes' copy and stage 1's
services, on the same inputs, give the same identities, state words and sidecar bytes, and the identities equal the
reference (`conformance/mtkit/sampleid.py`). `emu_mt_route` expects INFO's capabilities + 32.

## The guest-size limits (services 1.1, entry 16 `MT_SV_LIMITS`; 2026-12-12)

**Why.** The User: a later change of the guest size limits must need only a new stage 1 (and the web page), never a
guest recompile. Every member that vendors `csrc/multitone/guestrx.c` checks a BEGIN2 (and a slot header it lists)
against the limits of the stage 1 that booted it, read from this entry at run time.

**Where.** Entry 16 of the table (`MT_SV_MINOR` 1, `MT_SV_COUNT` 17) is not code: its `fn` is the address of a record,
right after the table (0x47EF00B0 in 1.1.0: 24 + 8 x 17 bytes in), its caps bit 0 set. The chunk's code starts after
the record (the ColdFire check scans from there; `gen_multitone_code.py SV_FRONT`).

**The record** (`services.h struct mt_sv_limits`, 16 big-endian words, 64 bytes):

| word | field | 1.1.0 |
|---|---|---|
| 0 | magic `MTLM` 0x4D544C4D | |
| 1 | version, major << 16 \| minor | 0x00010000 (1.0) |
| 2 | size, the record's bytes | 64 |
| 3 | `img_max`: the unpacked MAIN OS of a v2 slot (`s1.h MT1_IMG_MAX`) | 0x500000 (stage 1 1.3.0; 0x400000 in 1.1..1.2.x) |
| 4 | `v2_room`: the v2 ranges' staged bytes, each padded to 4 (`MT1_V2_ROOM`) | 0x1EFE00 (1.3.0; 0x2EFE00 before) |
| 5 | `v1_room`: a v1 container's bytes (`MT1_CONT_MAX - 512`) | 0x1EFE00 (1.3.0; 0x2EFE00 before) |
| 6..14 | spare, 0: a later minor gives them a meaning (e.g. the slot span a guest may use) | 0 |
| 15 | check: ~ (XOR of words 0..14) | |

A new field takes a spare word and bumps the record's minor; a reader takes any minor of major 1 and reads only the
fields it knows. A record that needs more than 16 words is a new major (and a new entry), so an old reader keeps its
compiled limits instead of misreading it.

**The reader** (`s1.h mt1_lim_get`, self-contained: no `svstub.c`, so any member that vendors `guestrx.c` and `s1.h`
has it). It takes the record only when: the table's magic is `MTSV`, its major 1, count above 16 and at most 64, len
at most 64 KiB and holding the table and a record; entry 16's caps bit 0 is set and its address, 4-aligned, points
inside the chunk after the table; the record's magic is `MTLM`, its major 1, its size 64, its check word right; and its
values are sane (`img_max` at least `MT_IMG_MIN`, every value at most 16 MiB, `MT1_LIM_CAP`: a bound against nonsense,
not the RAM, since stage 1 itself places a slot with its own limits and a later stage 1 may move the window). Otherwise (stage 1 1.0.x: 16 entries, no record; no stage 1; a broken chunk) it keeps the values compiled in
`s1.h`, today's. The record carries its own check word, so the reader needs no CRC of the whole chunk.
`mt1_slot2_room_rt` is `mt1_slot2_room` with those limits; `guestrx.c` uses it in a guest build, and stage 1's own
receiver (the kernel chunk, `MT1_KERNEL`) keeps its compiled limits, which are the ones it publishes.

**Checks.** `emu_mt_route.py` (in stage 1's `rx-checks`, on the guest build): BEGIN2 of 0x4FFE00 B (over the compiled
4 MiB) taken under a record with `img_max` 0x500000, refused under no table, a 1.0 table, a wrong check word and a
record over 16 MiB; with this tree's own services chunk, taken when its record says 0x500000 and refused as built (4 MiB);
4 MiB taken under each.
