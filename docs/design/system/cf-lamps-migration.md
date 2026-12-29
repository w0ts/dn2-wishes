# Our lamps' ColdFire code into their lamps (kind 3): measure, size, order

The User's ruling, 2026-12-27: "all our lamps must be using this pool". Each lamp of ours carries its ColdFire part in its
own file, next to its DSP units: one header, lamp ABI 1.2. If the part is refused, the whole lamp is refused (LS_CF, one
status). A lamp that is absent or refused leaves its hooks at their stubs.

## 1. Measured: today's C chunk, by lamp (claude/lampabi12, 2026-12-27)

Method: the C chunk's link with `-Wl,-Map`. Every input section (-ffunction-sections, -fdata-sections) is summed by object
file. The sizes are taken before string merging: they sum to 759,726 B, against 746,084 B linked. Each object is put under
the lamp it serves, judged by its source and its symbol prefixes. The hot-pinned sections (cpage.HOT, the audio
interrupt's) are counted apart; they stay resident.

| lamp | objects (bytes) | could leave | stays (hot) |
|---|---|---|---|
| md (MD, TRX-SD) | md_page.c 16,571; page.c perc_* 2,864 | 19,435 | 0 |
| rift16, riftx, riftxb | rift/page.c 19,751 (one copy, shared by the three) | 19,751 | 0 |
| wishes (7 engines) | page.c wr_* 20,884, mnm_* 19,465, flt_* 9,896 (shared with PERC) | about 50,000 | 0 |
| dt2 (SMP+) | smp_page.c 31,891; slice.c 12,241; rec_dt2.c 5,602 | up to 49,734 | smp_list_up 28 |
| wish-ins (11 inserts) | inserts/ (ins.c 22,763, ovw_draw 6,081, ovw 4,028, store, snd, genies, hooks) | 37,335 | 2,200 |
| wish-fx (5 FX) | fxswap/fxs.c 11,267; fdn8/ui.c 1,280; xdly/ui.c 1,128 | 13,479 | 196 (fxs_frame) |
| fmx, digikit, terrain | no object of their own (description-driven pages: mgenie.c) | 0 | 0 |

wish-ins' hot 2,200 B: ins_period, ins_take, ins_next_group, ins_defaults, pack_group, swap_type.
What could leave adds up to about 190 KB. This is an estimate: wishes and dt2 have to be split by function first. The
MD graphics stay in the cold RAM where ROOM211 put them.

## 2. The pool: 512 KB at 0x46880000 (main, 2026-12-27; CFCOLD sets C_COLD_ROOM 0x80000)
- Ours is about 190 KB. The new lamps are estimated from the 2.1.x counts: Digiwerk 5.4-6.8 KB, Voyce 1.5-2.5 KB, LOOP
  6-10 KB, THRU not counted. Together about 210 KB plus THRU: 256 KB would leave only about 16 % free.
- The room is checked at every power-on. A part that does not fit is refused (W_CF_ROOM, shown on the Lamps page), never
  cut. The pool takes at most 32 modules (cflamp.MODS_MAX).

## 3. What stays resident
- What the audio interrupt runs: the hot pins above, 2,424 B (measured). A lamp reaches its module through hooks. A hook
  run in the interrupt has to be marked and its frame cost measured per lamp (cf-pool.md); none is planned.
- What a stock hook needs before the lamps load at power-on: not measured yet. For each lamp, boot and bootpoison name
  those hooks, and its report lists them. Until the load, a page drawn gets the stub (0: the stock page).
- The sample machines' core (+Drive library, link) and the recorder: no lamp's.

## 4. Order (one lamp a step: a build, the crash steps, link16 `lamps`, the lamp's own steps, the pool guard)
1. **Proof: XDLY's page** (csrc/xdly/ui.c, 1,128 B, the smallest UI code). Hooks: dlt_poll (page.c wr_poll), dlt_cell
   (page.c wr_cell), dlt_step (fmt.c). dlt_state stays resident, because load.c and ready.c read it. The module is linked
   against the base's symbols (cbuild `base_symbols`, PROVIDEs), and pack-fx adds the kind-3 entry. After it come
   FDN8's page and the cold part of fxs.c. Linked so far (2026-12-27, on the sandbox, against this build's C link):
   image 1,124 B (1,092 code and constants), 47 relocations, 3 hooks, cflamp.check passes, check_coldfire clean.
   Still to do: the resident switch (page.c and fmt.c call through cf_hook) and pack-fx.
2. rift16/riftx/riftxb: one rift/page.c module. A second lamp carrying the same part would be W_CF_DUP: give it a lamp
   of its own (to decide).
3. md: md_page.c, PERC's names. 4. wish-ins: inserts/ without the hot six. 5. wishes and dt2: first split page.c and smp_page.c by function (main, 2026-12-27). The recorder stays resident.

## 5. Done: steps 1-4 (claude/pool22, 2026-12-28; sizes on the sandbox bench, against main 439618df's link)

| step | module (cfparts.PARTS) | its sources | span in the pool | base freed |
|---|---|---|---|---|
| 1 | wish-fx | cmp3/module.c, xdly/ui.c, fdn8/ui.c, fxswap/fxs.c | 14,320 B, 11 hooks | resident -9,028 B (fxs.c), cold -2,295 B (the two pages) |
| 2 | rift (in every RIFT lamp) | rift/page.c | 19,184 B, 6 hooks | resident -17,628 B |
| 3 | md | waverider/md_draw.c | 1,552 B, 1 hook | cold -1,064 B |
| 4 | wish-ins | inserts/ovw_draw.c | 6,048 B, 2 hooks | resident -6,842 B |

Pool: 41,104 of 524,288 B (7.8 %), 4 of 32 modules, before Waverider's own. Base: resident C code and constants 411,061 ->
377,563 B, cold 191,148 -> 187,805 B (36,841 B in all; the modules are larger by the helpers each carries and their
relocations).

- **W_CF_DUP for RIFT (step 2, decided):** every RIFT lamp carries the same module; the loader takes a record that is byte
  for byte one already in as in, with nothing more loaded (cfmods.c cf_same; cflamp.same, lamp.py). A differing record on
  the same hooks is still W_CF_DUP. The 2.0 lamps rift and rift2 (no longer shipped) carry none: both would pass FILE_MAX.
- **A hook whose 0 is not safe** names its answer (Part.absent): rift_quant answers -1 without its module.
- **Resident, and why:** fxswap/core.c (the picks, fxs_frame, what load and the checks read); rift/core.c (the machine's
  lookup, the wide machines' texts through cf_ask, rift_steps for rec.c); md_page.c's MNM pages and unit texts and page.c's
  perc_* (step 5, with page.c's split); inserts/: store.c and snd.c (the inserts saved with the project and the sound: an
  absent lamp must not lose them), ovw.c (the page keys for the meter, presets and MIXER too), genies.c (wish-fx's genies
  too), ins.c (its page shares static helpers and state with the insert machinery: a split by function first). So step 4
  moved 6 KB of the 37 KB counted above.
- **Before the lamps load:** boot and bootpoison name the module hooks called before any lamp is in: none.
- **A lamp absent:** the gate step cfabsent (scripts/emu_cf_absent.py) boots the build with each module left out (and all),
  from stock's early snapshot, walks the pages and checks stubs, no exception, no fault, SYN's page as with every module;
  ovw.c opens no overview without wish-ins (ovw_drawn).
- **The coldfire step** builds each module for the build, checks it as the loader does and scans its code.

