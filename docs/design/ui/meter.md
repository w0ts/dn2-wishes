# The system meter (OS 1.12 fork, not released)

**[TEMPO] tapped twice** (2026-11-28, the User: "[TEMPO] double tap toggles the CPU meter"; 2026-11-21..27 it was up
while [TEMPO] was held past a second, 2026-11-19..21 FUNC tapped then pressed again). The second press must be one stock's
own key task marks a double press (flag `0x04` on the item, which stock itself reads for SRC, STOP and SONG only, below;
measured in the emulator 2026-11-28: the second press within about 30 panel ticks, 250 ms, of the first press: 8 + 22 ticks double, 8 + 24 single, 20 + 15
single), after a plain tap (let go within a second, no other key or knob between, FUNC not held). Both taps go on to
stock: the first release opens its TEMPO screen, the second closes it (stock 1.12, measured: a [TEMPO] tap on its TEMPO
screen closes it), so the screen is the one before the double tap. FUNC + [TEMPO] (tap tempo) stays stock's however fast.
The meter turned on (`mtr_on`, csrc/meter/meter.c) **stays up through the other keys and the knobs** (under a stock view of its own it gives way, below) until [TEMPO]
is tapped twice again or **a page key is pressed** (2026-11-28, the User on the DN2: "pressing any pages should exit
it"): TRIG, SRC, FLTR, AMP, FX, MOD, PRESET, SETTINGS (codes 1..8), LEVEL, VOICE, ARP (49..51). `mtr_key` turns it off at
the key's press (`mtr_page_offs` counts it) and the key goes on to stock, whose page opens as usual; the meter's going
redraws the screen whole. Gate: `meter` and `longkeys` (the page key's page pixel for pixel as without the meter; a
knob turned leaves it up); a stock dialog (an OS upgrade's screens, the NAME screen, the screen saver) and the transfer
pause (csrc/sampler/pause.c) hide it while they are up, and it comes back after. It is off after every power-on.
**NO and the other keys (2026-12-01, the User: "NO exits (standard everywhere); while it is up, knobs and keys do nothing (today they change the page under it)").** While the meter is on the glass (`mtr_key`, not under a stock dialog, a stock view of its own or the transfer pause) NO's press turns it off (`mtr_no_offs`; its repeats and release go with it) and a knob's turn is dropped (`mtr_dropped`). Until 2026-12-15 every other key was dropped too but a page key's, [TEMPO]'s and PLAY / STOP; since 2026-12-16 the keys are stock's (below). Gate: `longkeys` (a turn dropped, YES and a push not; NO: the page exactly as before the meter; the control: the same turn without the meter changes the page) and `noexits`.

**The keys work as on any page (2026-12-16, the User: "the keys dont work while in the cpu/dsp meter, can we fix please? (the trk, ptn, song, the 16 pads, the keyboard button etc)"; how they should behave: "like on other pages. this page should not be special").** Measured first on main c28bea10 in the emulator: with the meter on, TRK + TRIG 3, TRIG 5, PTN, SONG and KEYBOARD were each dropped by `mtr_key` (press and release, `mtr_dropped` +2 a key) and stock's state did not move (the active track stayed 1 where the meter-off run went to 3 and 5). Now every key but NO goes on to stock with the meter on: TRK, PTN, SONG, the trigs, KEYBOARD, YES, FUNC and its combos, UP and DOWN, the encoders' pushes; **since 2026-12-27 (2.1.1, the User: "Meter takes LEFT/RIGHT") plain LEFT and RIGHT are the meter's too**: with the meter on the glass (turned on, not covered, not on the numbers page) RIGHT shows the READY page (`csrc/meter/ready.c`, docs/design/ui/ready-page.md: will the project fit the DSP, and the three changes that gain the most) and LEFT the meter page again; **since 2026-12-28 (2.2.0, issue 10, the User: "on cpu meter plus left arrow") LEFT on the meter shows the LAMPS page** (`csrc/meter/lamps_page.c`: each genie the tracks want and each one in the pool, a row each: the track or LK, its name, IN with its slot, NO with the DSP loader's reason (`lou.WHY_TEXT`) and its refusals in a row, POOL FULL, NO SLOT (2026-12-29: every one of the 31 lamp slots held, so the plan sends no LOAD and the DSP loader's REFUSED stays 0), LOADING, NO ANSWER (the request resent), NOT IN, and the room it takes; the header the pool's percent and the counts, or why the loader does not serve), and RIGHT the meter again. The pages are a row: LAMPS < meter > READY; their repeats and releases dropped; FUNC + an arrow and an arrow with another key held (a trig, TRK) stay stock's (gate: `ready`). Until then the arrows went on to stock, and on our own pages under the meter (SLICE, PERFORM, TUNE) moved their hidden cursors. A page key does its stock thing, which leaves the page: the meter goes off with it, as before. **A stock menu, popup or screen wins the glass.** Stock puts each on its screen's view list after the page's own views (measured from the SYN page: seven views; PTN's pattern select adds one at the end, SONG's another; TRK + a trig, a trig and KEYBOARD add none). `covered` (csrc/meter/meter.c) takes the list as the meter came (its length and its last view's class) as the base, again whenever the list is shorter (the second tap's TEMPO screen can still be on it at the coming); while the list is longer or ends in another class, the turned-on meter is down (`mtr_covers` counts the passes), NO and every key are stock's, and it comes back with one full draw when the list is the base again. With the meter covered, [TEMPO] held a second shows the meter while held, as with it off; on the glass it switches to the numbers page as before. Gate: `meterkeys` (scripts/emu_meter_keys.py: each key from the SYN page on fresh machines, meter off and on: nothing dropped, stock's state words and views the same; PTN's and SONG's views over the meter pixel for pixel the meter-off screen and the meter back after the same key again; NO after the others the meter-off screen; stock 1.12 with [TEMPO] tapped twice first, the control). **Knobs act on what is on the screen; with the meter up they do nothing** (the 2026-12-01 ruling, confirmed 2026-12-16 by the User: "the knob do what is on the screen! so knob should not act on hidden page."): knob turns stay dropped with the meter on the glass. **[TEMPO] held a second** (2026-11-21..27, again since 2026-12-01: the User: "a long press on [TEMPO] showed the detailed stats and now does nothing: restore it") shows the meter while it stays held (`mtr_hold`, csrc/inserts/ovw.c), its release dropped (no TEMPO screen); 2026-11-28..30 it did what stock does. **[TEMPO] held 6 s** shows the USB
black box (csrc/livectl/usbbox.c, `mtr_box`) until [TEMPO] is let go; its release is dropped (no TEMPO screen), and any
other key, push or turn takes the box down.

**The double press and the numbers page (2026-12-01, the User: "double press on tempo button does not work"; "double
press on tempo should bring the cpu meter page and leave it on. WHILE on that page, long press on tempo should bring
the page we had before with all the numbers").** The double tap no longer waits for stock's `0x04` flag: on main
227de46d a 12-tick press and a 25-tick gap (305 ms press to press, a person's double press) toggled nothing in the
emulator, 12 + 18 did. The second press now counts when it comes within 48 panel ticks (0.4 s, `DTAP_TICKS`,
csrc/inserts/ovw.c) of the first tap's release; a slower pair (70 ticks apart) is two plain taps. **With the meter on,
[TEMPO] held a second** switches to its **numbers page**: the USB black box's lines (`mtr_nums`, `mtr_box`, the page
[TEMPO] held showed after the meter 2026-11-26..27), and held again back to the meter (`ovw_tempo_pages`). The page
stays after the release (dropped: no TEMPO screen); NO, a page key or a double tap turn the meter and its numbers page
off; the next double tap starts on the meter. With the meter off, the 1 s and 6 s holds are as above. Gate:
`longkeys` (a person's double press 12 + 25 and 15 + 40 ticks, on and off; the numbers page, its staying, the meter
back, NO, the double tap off; stock 1.12 with the same taps: the screen before).

While on, a black box
over the page body (rows 0..53, under the title bar) shows four rows (2026-12-16; three until then), each named in large letters, with a
large figure and a bar 66 px long filled to it; the DSP's RAM (2026-12-17) as two small lines, each with its name (2026-12-18),
a small figure and a thin bar:

    DSP   42  ##############|         (| : the peak tick, the last 3 s's highest, on DSP and CPU)
     dsp ram  84  ====================              (the DSP's whole fast memory; small capitals, 3 x 5)
     lamps     4  =                                 (the lamp space)
    CPU   61  ###################|
     cpu ram   9  ==                                (the ColdFire's main heap; 2.2.0)
     lamps     1  =                                 (the ColdFire lamps' module pool; 2.2.0)

**The DSP's RAM** (2026-12-16 as DRAM, the User: "where is the dsp ram meter next to the cpu meter"; 2026-12-17 the
User: the word " RAM", indented one letter under DSP, and both figures, "the meters can be thinner"; 2026-12-18 the User:
"in front of the two dsp lines for ram, can you put smaller text for each of them": the large word gone, each line its own
name, DSP RAM and LAMPS, from the same indent, x 9). Two lines, each a name and a figure in the labels' 3 x 5 glyphs and a
bar 3 px high:

- **the whole memory** (top): the share of the DSP's fast memory (L1, 640 KB, and L2, 1 MB) in use, rounded: this build's
  own use before any lamp (`dnfw.waverider.dspmem`: stock's boot stream, stock's caches and non-cacheable L2 window,
  every area of ours in `dsp.regions()`, less the lamp pool's blocks; a build-time constant, `DSPM_STATIC` of
  `DSPM_TOTAL`) plus what the loaded lamps take (`csrc/sampler/lou.c` `lou_fast_bytes`: their code and L2 areas in the L2
  pool, their areas in L1's pool). With the loader not serving it is the build's own use alone. DDR is left out: 512 MB,
  of which the sample pool alone reserves 400 MB; on one bar with L1 and L2 it would read the same whatever lamps do.
  Measured 2026-12-17 (4edc7661): 1,434,802 of 1,703,936 B, 84 %, before any lamp; the lamp pool 161,984 B more (9.5 %).
- **the lamp space** (bottom): the share of the L2 pool (`dnfw.waverider.lou.blocks`) the loaded genies take, their
  code and their areas in L2, as the DSP last said (`lou_pool_pct`), rounded up. 0 with no lamp machine or effect in use;
  `--` until the DSP's loader serves. A genie can be refused (POOL FULL) below 100: it needs its room in one piece.

**The ColdFire's RAM** (2.2.0, the User 2026-12-28: "We just need to add a second line in cpu meter like for dsp lamps"):
the fourth row the same two small lines, CPU RAM (the main buddy heap's used share, as RAM was) and LAMPS (the ColdFire
lamps' module pool in use, `csrc/sampler/cfmods.c` `cf_pool_used` of `CF_POOL_BYTES`, 512 KB, rounded up so a module in
never reads 0). POOL FULL on the machine's page stays the signal that a lamp was refused now. Gate: `meter`.

Gate: `pvlamp` (both figures and bars with no lamp, with MACHINEDRUM
loaded and with the loader not serving), the host tests `test/test_lou_c.py` (against a word map of the pools) and
`test/test_dspmem.py`.

Its coming and its going: one full redraw each, stock's page back as it was. **A plain FUNC hold shows nothing**, so
FUNC's combos are quiet. A figure not known yet reads `--`: its bar is a dotted floor and it has no tick.

(2026-11-19..21: FUNC tapped then pressed again within 0.35 s, `TAP_MAX` / `TAP_GAP` in FRAMES; gone since.)

**Stock and FUNC double taps (checked before building, 2026-11-19).** Stock 1.12's key task marks a key's second press
within its own window with flag bit 2 (`0x5`, its repeats `0xd`; read in the emulator from the UI queue's items). Its
one reader is the key event's accessor `0x4011637c`, called from five places only: `0x4005a0a2` and `0x4005f3ca` (code
2, SRC), `0x40073068` (code 21, STOP: reached by a STOP double tap in the emulator), `0x4007e766` and `0x4008095e` (code
24, SONG; their switches' jump tables decoded). None for FUNC (code 17), whose cases go elsewhere in both switches. In
the emulator (stock 1.12, `ui1200M`), on TRIG, SYN, FLTR, AMP, FX and MOD: a FUNC tap changes nothing; a fast double tap
with the second press held shows exactly what a plain FUNC hold shows (FLTR's ATK reads DEL while FUNC is down), and
nothing after.

**On the send Delay (XDLY) and Reverb (FDN8, LONG) pages** a FUNC tap switches page 1 <-> 2 (csrc/fxpage): the gesture's
first tap does that too (it reaches everything, as any tap); the release that ends the meter is not taken as a tap
(`mtr_func_ended`), so those pages switch once.

**Drawing.** (2026-12-16: four rows of 12 px, DSP glass rows 42..53, the DSP's RAM 30..41, CPU 18..29, RAM 6..17; the
word x 1..34 (the DSP's RAM: the two small names from x 9), the figure x 37..58, the bar x 61..126, 8 px high, the tick 10 px; the DSP's RAM since
2026-12-17: its two figures end at x 58, rows 41..37 and 35..31, their bars 3 px high on rows 40..38 and 34..32. Until
then:) Rows of 16 px (until 2026-11-22 on page boundaries, DSP pages 4-5, CPU 2-3, RAM 0-1; now 6 px
up, the bottom line under them: "What was left out" below): the word (x 1..26; the User,
2026-11-19: "DSP", "CPU", "RAM", not D / C / M) and the figure (right-aligned, x 29..50) at twice the labels' 3 x 5 glyphs
(M 5 wide), the bar at x 53..126 (74 px; 90 with the one-letter names), 8 px high, the tick 12 px. The meter's coming, and every full draw of
stock's while it is up, draws the box whole (`mtr_draw` after everything of ours but the overviews). Every quarter
second (`REDRAW`) `mtr_poll` draws again only the rows whose figure or tick changed, into BACK (the frame on the glass),
and sends only their changed 8-pixel groups through stock's sender (`big_update`, as the load labels' blink and the
moving lines); nothing changed, nothing sent. While it is up nothing of ours is drawn alone under it: page.c `wr_poll`
does not call the moving lines', the scope's, the routes popup's, the DEST popup's or the MIXER meters' polls (the box
covers what they draw; since 2026-11-28 it stays up through turns and the keys that are not page keys, and they run again once it is off); the list popup's poll now runs before them, so those four come last
under one test. The title bar stays stock's, with the load labels.

| | what | from |
|---|---|---|
| **DSP** (D) | the DSP's load, percent, the last half second's peak; `--` with no reading for a second | the SHARC's idle packets, unit 18 (`guard.meter`, v0.32), `link.c` `smp_dsp_load()` |
| **CPU** (C) | the ColdFire's load, percent, over the last half second; `--` before the first window | idle time credited at the context switch (the idle task's spin and, since 2026-11-17, stock's prio-2 file worker), less the audio ISR's time inside it (`csrc/meter/hooks.S`, usbprobe's method, `docs/guides/tools/usbprobe.md`) |
| **RAM** (M) | the main buddy heap's used share, percent: 1 - free / total | free: the heap's free lists walked under its own mutex, as digihealth walks it; total: the heap descriptor's `+0x14` in 16-byte units (stock 1.12: `0x200000`, 32 MB = 2^ the top order 21, read in the emulator) (`csrc/meter/meter.c`) |

## What was left out (2026-11-22)

The User: "on the cpu/ram/dsp page we should add the number of skipped notes, number of disabled engines/fx/etc.";
then (the answers to the design, scratch/ovw-skips/DESIGN.md): keep the meter as it is, ONE line at the bottom, totals
since power-on, the guard's refusals only (not settings, not FULL), and two more counts: stock's own voice steals and
the guard's cut voices. The three rows moved 6 px up into the blank strip under the title bar (DSP glass rows 38..53,
CPU 22..37, RAM 6..21; the bottom had no free row), and the line takes rows 0..5:

    NOTE 3      CUT 14     FX 43

| figure | what | from |
|---|---|---|
| **NOTE** | new notes whose voice the DSP's guard did not play (a chord of three refused: 3) | the idle packet's unit 17 (`SKIPMASK`: for PERC / Monomachine-style machines only while the key is under 100 ms old; every refusal for the sample machines): a slot refused after 100 ms without a refusal is one note |
| **CUT** | voices cut short | the guard's steals (`perc.guard.STEALS`, new: a voice stolen for time, or a sample voice stopped after its second refusal; unit 42), VOICE BUDGET's notes made to steal and its further releases (`load_over`, `load_keyups`), stock's own steals (`load_stock_steals`, new) |
| **FX** | effects dropped | each insert type's refusals and the bus inserts faded out, each under its type (units 43..57 = `INS_TSKIP` words 1..15, FDN8 and XDLY inserts included: one per refusal; the instance then stays out until 64 blocks in a row fit; word 14 RECT, word 15 FLNG and FILT together), and the ANALOG 2 filter voices left dry, a run of dry blocks counted once (unit 23's blocks that no type counted) |

Counted in `csrc/meter/skips.c` (`skc_packet`), called by link.c with every idle packet before it stamps the packet's
skips. The DSP's counts are 16 bits and wrap (`INS_SKIPS` can wrap in under a second with many instances out), so the
totals add each packet's 16-bit difference. While the DSP has not reported for a second (a restart starts its counts
again from 0) and until the start-up is over (`startup.c`), a packet only takes the baseline. The totals are code data:
0 after every load (power-on). Each figure shows up to 99,999.

**2026-12-12 (fx-ports, `docs/design/effects/fx-ports-plan.md`).** Until then word 14 counted the blocks an insert was
held out after a refusal (also counted in `INS_SKIPS`) and word 15 the bus fades; with types 14..16 every unit of the
packet is taken, so a bus fade counts under its own type (FDN8, XDLY: the FX figure unchanged), the held-out blocks go to
the DSP's word 0 (not sent) and out of `INS_SKIPS`, and a refusal counts under word MIN(type, 15). `skc_figures` adds
words 1..15.

**Unit 42.** It carried `INS_TSKIP[0]` (type OFF), which no gate counts; it now carries the guard's `STEALS` (low 16
bits; the word after `CLIPTRK`, 0x2DDFEC, whatever RAM held at power-on: only differences are used). The DSP change is
four instructions in each of the guard's two steal paths (only when a voice is ended for time) and three in the idle
packet; nothing in the audio.

**Stock's steals** (`csrc/load/load.c`, the existing note-on hook around stock's allocator, no new site): before the
allocation, the slots sounding (held, DRONE HOLD / HOLD latches, or one of our machines' release tails the DSP still
reports busy) that another track owns, and their start stamps; after it, those whose stamp changed were taken: one
steal each, unless VOICE BUDGET made the allocator steal (counted as `load_over`). Not counted: a track taking back its
own voice (a mono retrigger cannot be told from it here), and a stock machine's release tail taken (its sound is not
known to the ColdFire).

**Drawing.** Each band (the rows, the line) is drawn into its own image and put into the frame within its own
rows (`big_put`, a mask a page: the rows now straddle pages); the quarter-second update redraws the bands whose figures
changed and sends their changed groups, the line's included.

**Not counted here:** the idle savings (the FDN8 send's quiet gate, idle stock voices, the track chain at its fixed
point, inserts on silent slots): nothing audible is left out. FULL (an FDN8 / XDLY slot with no instance) stays the RAM
label's. Not verified on the DN2: the figures under real load.

Checks: `test/test_meter_skips.py` (the counting over a model of the packets: edges, wraps, a DSP restart, A2 runs, the
three figures; the DSP side's word and unit); `lineonly` `bigmeter` (the rows named at their new places, the line read
pixel for pixel with poked totals, its update alone, the glass always a full redraw's).

**Checked (2026-11-19, the 1.12 emulator, build 09e11dfe on its own snapshot).** `meter` (ship_gate): a FUNC hold
alone and a slow double tap (1,000 frames) show nothing and leave the page as it was; tap + hold 300 frames apart shows
the meter; its release brings the page back as it was; FUNC + SRC with it up takes it down at the SRC press and opens
MACHINE SEL exactly as a plain FUNC + SRC. `lineonly` `bigmeter`: also a long first press (900 frames); the meter over
rows 0..53 only (the title bar untouched); every quarter-second update alone (18, 10, 0 and 39 groups: nothing sent
when nothing changed), the glass always what a full redraw draws; lines moving under it change nothing on the glass;
its release leaves the page body exactly as before it; an encoder turn takes it down. Main's build (3c0ef6a8) fails
these.

With the rows named in words (build b09ec5e6 on its own snapshot, 2026-11-19): `meter` and `lineonly` pass, `bigmeter`
also checking columns 0..28 of each row hold exactly DSP, CPU, RAM at twice the glyphs; the updates alone sent 16, 12, 0
and 37 groups.

Costs (emulator instructions, `lineonly` `costs` and one traced pass, WaveTone's SYN page at rest):

| | main 3c0ef6a8 | this build |
|---|---|---|
| UI pass (wr_poll), meter down | 4,656 (one traced pass: 4,667) | 4,650 (4,661) |
| full draw + panel_diff, meter down | 113,359 | 113,361 |
| UI pass, meter up, nothing due | | 4,679 |
| UI pass with a quarter-second update (alone) | | 27,544 / 34,061 / 29,184 |
| full draw + panel_diff with the meter | | 153,414 |

The audio frame's part (`mtr_isr_out`, `mtr_switch`) is the same code as main's. `mtr_key` costs about 10
instructions for each UI item that is not a key or a knob, about 20-30 for a key's. The page keys' latency
(`emu_page_keys.py`) is unchanged to the 0.1 ms.

The heap is walked as the meter comes and then once a second while it is up (every 2 s otherwise, for the RAM
label). The PERC/MnM pages' DSP % in the tempo's place (v0.32) is unchanged.

## Where it hooks (stock 1.12, each byte-checked by `coldfire.compose`)

| site | stock bytes | to |
|---|---|---|
| `0x40000438`, the context switch | `203cffffdfff` (move.l #0xffffdfff,%d0) | `mtr_switch` |
| `0x40027b82`, the audio ISR's frame count before its rte | `52b94058f8d4` (FRAMES, 1.11's +0x1000) | `mtr_isr_out` |
| (no new site) the link's existing ISR hook `0x40026098` | | `smp_tdm_hook` stamps `mtr_t_in` |

**The ISR's start is the link hook, not the ISR's entry.** The ISR's instructions from its
entry `0x40025e36` up to the link hook are Overbridge's audio path, which the build never
touches (v0.41, `scripts/gate_overbridge.py`; a first version hooked `0x40025e3e` and that
gate refused it). So the ISR time subtracted from idle runs from the link hook to the frame
count: the entry, the register save and the transmit fills before the hook count as idle when
they interrupt the idle task, and **C reads low by their share** (unmeasured; usbprobe, which
timed the whole ISR on 1.11, read 58-61 %).

Data: `CUR_TCB` `0x4664bcdc`, idle task (prio 1) TCB `0x4243d900` parked at `0x400cf246`,
DTCN0 `0xfc07000c`, heap control block `0x4029f0dc` (+4 units base, +0xc free-list heads,
+0x10 top order), its mutex `0x445e2e40`, take `0x40001608` / give `0x4000172a`. None is in
the uncached `0x4e…` block stock 1.12 moved by +0x8000. Proof of each address against stock
1.12 and 1.11: dn2mk2-scratch `docs/meter-plan.md`, `bench/map112.py`. The drawing runs from
`wr_screen` and `wr_poll` (`csrc/waverider/page.c`).

**State: in RAM above BSS, not in the code chunk.** The counters and figures live in the
meter's own 256-byte block at `0x46aff000` (`pages.METER_RAM`, between the MD graphics and the
pool's mirror, declared by `dnfw.mods.waverider.ram`), zeroed by the first poll (magic `MTR1`).
A first version kept them in the C chunk's `.data`: the switch hook writes them at every
context switch, and the gate's `engine` step (every CODE chunk must stay the loader's image)
failed on it.

Cost: two new sites and two instructions in the link hook; the C chunk +~1.1 KB; USB image +1,111 B
(11,603 B left under the 2 MiB limit). No DSP code.

**The bars (2026-11-08, the owner on the unit: "make the meter visual").** The bar is the
figure itself; the tick on D and C is its highest value over the last 3 s (`PEAK_HOLD`, kept
in the meter's RAM block). D's figure was already the half second's peak, so its tick holds
that peak longer. Emulator screenshots with C and its peak poked (the emulator has no DSP and
no audio ISR, so D reads `--` and C is not measured there): a stock page, PERC, the
Monomachine VO-6 and a sample page, each with FUNC held and after the release.

## Checked, and not

(Until 2026-11-19 the meter was a corner of the title bar, x 74..127, shown while FUNC was held; the first checks below
are that version's.)

- Emulator (1.12, `ui800M-v014`): the corner on a stock page, PERC, SID and a sample page; with
  FUNC up every page equals the base build's (1cc3084) pixel for pixel, and after the release it
  equals the page before the press; the number formats (D63 C61 H812K, D100 C0 H10M) with the
  values poked (and H1.5M); a run of about 4,000 M instructions with ten FUNC presses: no fault, 0 heap-walk
  faults, the switch hook counting (226,622 switches). `gate_overbridge.py`: 0 of 1,907 Overbridge path instructions touched.
- **Not checkable in the emulator:** the C and D values (it runs no audio ISR and holds DMA
  timer 0; no DSP), so the CPU figure reads `--` there. On the unit, usbprobe read 58-61 % on
  1.11; 1.12 is unmeasured until the owner holds FUNC.
- Gate on 1.12 (meter build c7a11b44 vs base 80d35b4b, 2026-11-08): every step that passes on
  base passes on the meter build, except `engine` (fixed above) and `erase` (flaky: passed on
  rerun). After the fix (fa4bb891): engine, coldfire, overbridge, hooks, meter, code-fresh,
  preflight, erase pass. The SHARC steps failed on both builds for a missing cached init
  snapshot in the fresh trees; the DSP is unchanged.
- Not on hardware yet.

## The load labels (2026-11-10)

The User: "a little shark/cpu/memory icon blinking when we are over dsp/cpu/memory, on the right of the
title bar"; drawn icons were tried and refused ("they dont work... what about CPU / DSP / RAM ?"). So, on
every page (stock's and ours), the title bar's right end shows a word in a black box for
each limit hit, while it is and a second after (`ICON_HOLD`), blinking at 2 Hz; the lit ones packed to
the right, over the tempo, which comes back when they go; one `!` in its own black box at the group's left
while any is lit (something is over its limit). (Until 2026-11-19 a held FUNC's corner covered them; the big meter is
below the title bar and leaves them shown.)

| label | lit when | from |
|---|---|---|
| **DSP** | the DSP's guard left a voice out for time, or passed an insert block through for time; or the DSP's load peak at 99 % (`ICON_DSP_PCT`, off under 97 %; the unit idle reads D 94 %) | voices: the idle packet's unit 17 (`smp_skipped_any`); inserts: **unit 23, new**, the guard's `INS_SKIPS` count (`sampler/program.py`, 3 DSP instructions; `link.c` `smp_ins_skip_at`); load: unit 18 |
| **CPU** | the ColdFire's load over the last half second at 90 % (`ICON_CPU_PM`, off under 85 %) | the meter's C (`cpu_window`, computed every half second, FUNC or not) |
| **RAM** | an FDN8 / XDLY insert found no instance free (FULL), or the main heap 90 % used (`ICON_HEAP_PCT`) | `ins.c` `ins_full_any`; the heap walked every 2 s (`ICON_HEAP_EVERY`) under its own lock |

The PERC / Monomachine pages' "CPU" under LEV (v0.30) is gone: LEV always reads LEV, the title bar's DSP
says it (the User). State: the meter's RAM block, words 25..29 (`MTR_ICON_*`); `MTR_ICON_FORCE`
(`METER_RAM + 0x74`, bits D C M) shows a label steadily, for the emulator's screenshots (no DSP, no audio
ISR, a frame counter standing still there). Not measured: the audio ISR's lateness, a task's deadline.
Not on hardware yet; the thresholds are first guesses.

### Stock's file worker counts as idle (2026-11-17)

The User, v0.57.1 on the User's DN2: "creating / initialising a new project shows an error popup", the project made and
working. Measured on the unit (remote UI, a8fbf921): no stock ERROR anywhere; the box was this meter's "!CPU".
Stock's project work runs in its file worker, the one task at prio 2 (TCB `0x42c6a1d0` on the unit and in the
emulator, made at run time; its +8 is its ready-table slot `0x4664bca4` = `0x4664bc9c + 4 * 2`): a LOAD's read,
its working-copy write for ~15 s after the load bar, INIT NEW's "CLEARING...", SAVE. Prio 2 runs only when every
task above it waits, so its time is time nobody else wanted; counted as load it read C 100 % for ~17 s on a
LOAD (a 24 s profile: 18 % the worker's, 71 % at the audio interrupt's level; idle C 73 %, a separate report)
and lit the label. Now `mtr_switch` opens the idle interval for the worker as for the idle task (all of the
worker's time; only the spin for the idle task), and the audio ISR inside it still counts as load. C is the
load of every task above the worker. Gate: `newproj` (`ship_gate.py` 6n2): CREATE NEW and INIT NEW through the
panel, SUCCESS and no ERROR, no fault, and every switch into the worker opens the interval (on a8fbf921: 94
switches, 0 opened).

### The CPU label while stock loads or upgrades (2026-11-14)

The User: "Disable during firmware upgrade and until loading notification is gone". CPU lit at boot while
"Loading..." showed and while an OS upgrade arrived: stock busy on purpose, not over a limit. While
`mtr_quiet_why()` (`csrc/meter/quiet.c`) says stock is loading or upgrading, the CPU label stays unlit, its
hold and its hysteresis cleared; after, it reads C again only from the second half-second window after
the quiet (`CPU_FRESH`), never from the load stock had meanwhile. DSP, RAM and the meter's C are
unchanged. Pure reads of stock's own state, no hook. Each address traced in stock 1.12's code:

| state | stock 1.12 | quiet while |
|---|---|---|
| loading | the view at `*0x44648980` (weak_ptr, control block `*0x44648984`, +4 its use count; built by `0x40060e72`, 0x228 B, +504 = 0 and +508 = -1 there). That constructor installs the lambda `0x4005e28a` (every tick, capturing the view): not ready, +504 counts up and at 2 posts "Loading..." (`0x402161d7`) through SAY `0x4005628c` on +156; ready, +504 = 0 and +508 = -1 (`0x4005e380`). `0x4005bd70` animates +508 (0..9) while +504 > 2 | the view never built (boot); or held (use count > 0) with +504 not 0 or +508 not -1. A view no one holds is not read |
| loading | the title's message line `*0x446488c8` (built by `0x4018b2a4`, never freed): SAY writes its text (a one-pointer std::string) at +72 and its countdown at +76 | +76 > 0 and the text is "Loading..." |
| upgrade | `MidiRpcDispatcher` (RTTI) at `0x445fb5cc`, static, built at the first RPC message (guard `0x445fb6a8`, `0x40125d64`); +4 its `OsUpgradeState` (RTTI, vtable `0x40208548`, +4 cleared by its constructor `0x40129860`). Its +4 is written 1 (`0x401298be`, OsUpgradeStart), 2 (`0x40129f56`, the first write), 3 (`0x4012a10c`, written to flash), 5 (failed or cancelled, `0x40129f5e` and five more); nothing else | 1, 2 or 3 |

The upgrade state is Transfer's route; the bootloader's OS UPGRADE runs without this OS. An upgrade cut off
without a cancel leaves 1 or 2 until the next boot: CPU unlit until then. The emulator's loading workers
never report ready, so there the CPU label stays unlit after boot (the proof pokes the ready branch's
values). Checked: `test/test_meter_quiet.py` (the reads over a model of that memory); the emulator from
`boot400M` with C poked to 950 permille (unlit while loading and while an upgrade's state is 1..3, lit two
windows after).

### The DSP and CLIP labels while the DN2 starts (2026-11-20)

The User, on the mixer-meter build: "at boot it says !CLIP and !DSP... I suppose it's the boot-up, but can we fix
it?". At power-on the labels see the DSP's first reports (the guard's skips and load while every voice and machine
is set up) and the clip word of our DSP program's first blocks, when stock's buffers (the input's block, the main
mix, the send effects) may not have been written yet: not a clip or an overload of the instrument in use. Which of
these lit them on the unit was not measured (a read of `mix_clip_at`, `smp_skip_at` and `smp_load_peak` right after
a boot would tell). `csrc/meter/startup.c` keeps DSP and CLIP unlit from the load (every boot) until stock's loading
is over (`QUIET_LOADING`) and our DSP program has reported (`smp_dsp_load() >= 0`) without a break for 2 s; every clip
stamped meanwhile is forgotten (the label's 3 s and the MIXER pages' latches), DSP's stamp and hysteresis cleared.
After, nothing changes: a clip or an overload lights them at once. CPU keeps its own quiet (above); RAM unchanged.
The emulator's DSP never reports, so there the start-up never ends by itself: the checks that light the labels set
`mtr_start_done` first (`emu_mixmeter.py`, `emu_line_redraw.py` labels). Checked: `test/test_meter_startup.py`;
`emu_mixmeter.py` (start-up: a clip and a 100 % load unlit and the clip forgotten while the DSP is silent and for 2 s
of its reports; after, DSP and CLIP lit at once, as the forced labels draw them).
