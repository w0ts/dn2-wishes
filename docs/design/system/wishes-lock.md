# The wishes table's lock (lanezero, 2026-12-17)

**What went wrong.** From 1.1.0 to 2.0, the wishes table's lock (`wish_busy`, `csrc/wishes/table.c`) stayed taken
from boot on the DN2. Every save then stored the sound without its Wishes link. The matrix routes were lost, and a
converted LFO's DEP was saved as A. Matrix edits did not go live either: `mx_poll` could never take the lock. The
emulator never showed it, because it has no data cache.

## The cause: tas.b against a copyback cache

`try_take` (1.1.0, commit 71a0cf8b) took the lock with `tas.b wish_busy`, and `wish_give` released it with a plain
`wish_busy = 0`. On the MCF5441x the two do not reach the same memory:

- Reference manual (MCF54418RM), data cache: *"A TAS data access that does not hit in the RAMBAR is
  non-cacheable and precise"* and *"Valid cache entries that match during cache-inhibited address accesses are
  neither pushed nor invalidated"*.
- Stock 1.12 sets ACR0 = `0x4007e020`, which makes DDR `0x40000000..0x47FFFFFF` copyback. Its CACR = `0xa50ce100`
  leaves everything else, the `0x4E...` alias included, cache-inhibited and precise. Our table lives at `0x46...`,
  inside ACR0.

So `tas.b` sets bit 7 in DDR and leaves any cached copy of the line as it is. The plain store of 0 goes only to
that cached line. From then on the CPU reads 0 (the cache), while the next `tas` sees 0x80 (DDR) and fails. The
lock stays taken until the line is evicted and written back. With the table's hot counters on the same line, that
eviction almost never comes.

`mx_poll` (07fc0131) retries every track on each UI pass, and a failed take sets `mx_laid = 0`. That gives 16
refused takes per pass, about 400 a second, each counted in `wish_reentered`.

## Measured

| where | build | `wish_busy` (CPU read) | `wish_reentered` | saves, links out |
|---|---|---|---|---|
| DN2 | 2.0 8f4b5289 | 0 | 1,240,260 -> 1,283,350, ~407/s | 3808, 278: frozen |
| DN2, slot 3, ~50 s after a fresh boot, no app, no edits | 1.1.1 d69e1af6 | 0 (`wish_n` 18) | 18,919, then +3,970, +3,889, +3,827 per 10 s (~390/s) | 2484, 2: frozen; loads 2467, edits 2721 frozen |
| emulator + cache model (`scratch`, then the gate step `lockcache`) | 2.0 8f4b5289, main 8b33cd9e | cache 0, DDR 0x80 | 223 refused of 224 takes in 14 `mx_poll` calls | every kit read's 16 lanes empty |
| emulator, no cache model | same | 0 | 0 | lanes linked |

So the 1.1.x line is stuck from boot on the real hardware, as the cache model predicts. CPU reads (PEEK, devtest
cmd 35) see the cache, so `wish_busy` reads 0 while the lock is taken in DDR.

Open, not measured: `wish_saves` stayed frozen on the DN2 while kit reads were supposed to be running. `wish_saves++`
comes before the take, so the converter hook was not reached at all in that window. Either stock answers the 0e
read from a copy it already holds, or no read came in. To check: PEEK `wish_saves` around one 0e read made right
after a kit edit.

## The fix

1. **No tas.** `try_take` does its test and set with every interrupt masked (`irq_off()` / `irq_restore()`; the
   DN2 has one ColdFire core). It uses plain loads and stores, so every access to `wish_busy` goes through the same
   cache line. `cbuild` refuses any tas when it links our code, and `check_coldfire.py` refuses one in any of our
   chunks. The gate's coldfire step plants 1.1.1's `try_take` and checks that the scan catches it.
2. **A save that finds the lock taken never stores an empty lane.** Whoever holds the lock is a caller this save
   interrupted, so it cannot run again until the save returns. A spin or an RTOS wait would never end, and some
   callers of stock's converter 0x400dd80a (the 0e kit read, the mirror job, Overbridge class 4, project, kit and
   preset saves) are not known to run in a task where a delay is legal. So `save_busy`:
   - reads the table without the lock. This is safe only while `wish_wseq` is even: a holder makes it odd while it
     changes the index or moves entries (`wish_mut_on` / `wish_mut_off`, top-level held operations only);
   - writes the stored DEP C (`mxa_save_ro`, which changes nothing in the table) and the link, taking the hash from
     the entry, or hashing into locals if the record is dirty;
   - queues `Q_SETTLE` for the holder: re-hash, queue the +Drive write, update the cache;
   - stores no link and counts `wish_save_lost` when the sequence is odd or moves during the read, or when the
     record would have to change (DEP not yet converted).
3. **A load that finds the lock taken is queued** (`Q_LOAD`) and run by the holder in `wish_give`. Before, it was
   dropped.
4. **`mx_poll` counts its own refused takes** (`mx_take_fails`), apart from `wish_reentered`.

## Counters (fixed build 34f90112, layout of `src/dnfw/mods/waverider_code.json`)

| counter | address | healthy |
|---|---|---|
| `wish_busy` | 0x46ac2884 | 0 between edits |
| `wish_n` | 0x46ac288a | records in the table |
| `wish_reentered` | 0x46ac287c | flat when idle |
| `mx_take_fails` | 0x46ab2050 | flat when idle |
| `wish_saves` | 0x46ac286c | rises with every save |
| `wish_links_out` | 0x46ac2868 | rises with saves of sounds that have a record |
| `wish_save_busy` | 0x46ac2850 | saves that found the lock taken (rare) |
| `wish_save_lost` | 0x46ac284c | of those, saved without a link (should stay 0) |
| `wish_save_stale` | 0x46ac2848 | records edited again before the holder settled them |
| `wish_wseq` | 0x46ac2844 | even when read from outside |
| `wish_queued` | 0x46ac2728 | queue length now |

## Checks

- `lockcache` (`scripts/emu_lanezero.py --part lockcache`) models the DN2's cache for the lock byte: a tas goes to
  DDR, plain accesses go to the cache. Its control is 1.1.1's `try_take` planted under the model, which must stay
  taken while a plain read says free. It then checks: no tas on `wish_busy` in our code; a route edit followed by
  60 M instructions of UI with no refused take; three Overbridge kit reads with all 16 lanes linked.
- `lanezero` (`--part lanezero`) checks that a sound saved with the lock held is byte for byte the free save,
  counted. With the sequence odd, no link and a count in `wish_save_lost`. A load while held is queued and done at
  the release. A kit saved while held is byte for byte the free save, every lane linked, T2's stored DEP C. The kit
  LOAD gives back T1's routes and T2's LFO field.
- Host tests in `test/test_wishes_c.py`: the busy save equals the free save; a dirty busy save is settled by the
  holder; stale and odd-sequence saves are counted; every held change moves `wish_wseq` by 2; a busy load is queued.
  The negative control `-DWISH_NO_BUSY_SAVE` stores an empty lane. `test/test_tas_scan.py` covers the tas pattern.
- Negative control on the bench: the old build 8b33cd9e fails `lockcache` (2 tas sites, 223 refused takes, empty
  lanes) and `lanezero` (an empty lane when held, routes lost, DEP saved as A).

## Not covered

- `wish_put` (tlv.c) edits an entry's record outside the lock, after `wish_add`. This race existed before;
  `wish_save_stale` counts the visible case.
- `store.c`'s `fill` and `queue_again` are not bracketed by `wish_wseq`. They write single flag bytes and W_WANT
  records, never the index.
- 2.0 needs its own port: its `wish_save` reads genie fields and calls `wish_init()` / `mg_field` before the take.
