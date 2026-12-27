# Per-track inserts (OS 1.12 fork, not released)

**One FX insert per track** (INSERT 1), and the **a/b/c inserts**: FX page 1's three stock slots (knobs A, B, C,
stock's BR, OVER and SRR), each of which one of ours can replace per track (below, "FX 1/3's swaps"); the same code,
the same cost per type. From 2026-11-10 to 2026-11-28 a track had two FX insert slots (INSERT 2, the User; one
before): what this page says about slot 2 is that time's design, kept as its record (`design.py`: "2026-11-28: INSERT 2
gone"). Overtone's idea
(complex-ping/overtone, read only; nothing of its code taken): in the slot **M.SEL** picks the insert,
**MIX** mixes it in (dry / wet), and it has up to six knobs of its own. The eight, in build order: FUZZ,
TAPE, FOLD, CHOR, WIDE, HARM (2026-11-09), **FDN8 and XDLY** (2026-11-10: the send reverb's and the send
delay's engines, per track), then **SUB, DIST, GATER and RING** (2026-11-10, ported from Optimist: below,
"SUB, DIST, GATER, RING"). FUZZ, TAPE, FOLD, HARM, SUB, DIST, GATER and RING run on the mono voice before the filter, CHOR and
WIDE on the voice in stereo after the pan (below, "After the pan"), FDN8 and XDLY on the track's own bus
after the routing (below, "On the track's bus"). Within each of those stages slot 1 runs before slot 2.

**Slot order across the stages** (2026-11-11, the User: "i have the feeling insert 2 is BEFORE insert 1",
then "DSP: always run in slot order"). Until then the stage decided: a CHOR, WIDE, FDN8 or XDLY in slot 1
with a voice insert in slot 2 ran slot 2 first (measured in the SHARC runner on the unit's build and on
main 65edf070: e.g. XDLY | DIST entered DIST in the pre pass, XDLY after the routing). Now, in exactly that
pair (`design.MOVERS` in slot 1, a `design.BUILT` type in slot 2), **slot 2 moves to the track's bus**: the
pre pass leaves it out (`program.skip_moved`) and the bus pass runs it right after slot 1, on the track's
block x 1/14.125, L and R each with its own state (`bus.MV_STATE`, L2, zeros at power-on) and, for TAPE,
its own ring (`design.MV_RING_DDR`, 32 x 2 KB), then x 14.125 back. **The moved insert then acts on the
summed voices after the filter, amp and pan** (a chord distorted as a whole, not voice by voice; once a
track, not once a voice), as an insert after a reverb or chorus would in a studio chain. Every other pair
runs as before, bit for bit. Still by stage: slot 1 FDN8/XDLY with slot 2 CHOR/WIDE (CHOR/WIDE, after the
pan, runs before the bus; not part of the User's choice, left as it was).

The code is shared, not copied: the pre pass's one insert (`program.one`, the state load, the type's code,
the state store) is a callable at `design.INS_ONE_SW` (`INS_SW + 3`, after the pass's entry `JUMP`), entered
by the pre pass for each voice and by the bus pass for a moved slot 2, its return address in a scratch
word (it calls the leaf subroutines itself). inserts.asm grew to 6,850 B (span 0x1b00 -> 0x1c00, in the
L2 the pass's old state left free), insbus.asm to 3,742 B. The runner's `insorder` step
(`scripts/sharc_insorder_step.py`) holds the order of every kind of pair and both passes to their
references; `test/test_inserts_order.py` holds the models.

A type keeps its number for good (OFF 0, FUZZ 1 .. HARM 6, FDN8 7, XDLY 8, SUB 9, DIST 10, GATER 11,
RING 12): the saved records name types by number, and a build that does not know a number reads it as
OFF. SUB, DIST, GATER and RING are builder parts (`dnfw.builder.parts` INS_SUB .. INS_RING,
`design.PART`): a build that leaves one out does not emit it, and the type plays as OFF.

## The pages

Stock 1.12's track [FX] page is full: BR OVER SRR SR.RT / DEL REV CHR OD.RT, one page (measured in
the emulator). So M.SEL and MIX cannot sit on it, as Overtone puts them, without remapping stock's
FX page lists. Instead **the FX key has three pages** (2026-11-10, the User; two until then): **FX 1/3**
is stock's track FX page, **FX 2/3** the active track's **INSERT 1**, **FX 3/3** its **INSERT 2**.

- [FX] steps FX 1/3 -> 2/3 -> 3/3 -> 1/3; [FX] on any other page (a SEND page too) is stock's, to FX 1/3.
- FUNC + [FX] is stock's alone: the three SEND pages (Delay, Reverb, Chorus), never an INSERT page; from
  an INSERT page it closes it first.
- On each switch the title bar's message line says **FX (1/3)**, **FX (2/3)** or **FX (3/3)**, with
  stock's own routine (`SAY` 0x4005628c on the title view's message line, as stock's "Delay (1/3)";
  stock's own "FX" on entering FX 1/3 is renamed before it is drawn, its slide kept).
- Every page shows stock's page dots at the right edge (`0x4006598a`, three, the current one filled), as
  stock's multi-page pages do.
- NO or any page key closes an INSERT page.

The views are found in the screen's view list (as rec.c's question test): the FX page's class
`0x401e1448`, the title bar's `0x401e1d28` (its +120 is the message line; its text, a std::string at
+0x48), measured in the 1.12 emulator.

| A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|
| M.SEL | the insert's knob 1 | 2 | 3 | 4 | 5 | 6 | MIX |

M.SEL turns like a stock multi-choice (2026-11-09, the User: one detent per type was far too
sensitive): a 0..127 value turned as a knob, each type a band of it, `type = value x 13 / 128`
(OFF 0..9, FUZZ 10..19, TAPE 20..29, FOLD 30..39, CHOR 40..49, WIDE 50..59, HARM 60..68, FDN8 69..78,
XDLY 79..88, SUB 89..98, DIST 99..108, GATR 109..118, RING 119..127; with nine types, until 2026-11-10:
OFF 0..14 .. XDLY 114..127). A saved record keeps the type; loaded, M.SEL sits in the middle of its band. 2026-11-10 (the User): the list is sorted A-Z, OFF first (OFF CHOR DIST FDN8 FOLD FUZZ GATR HARM RING SUB TAPE WIDE XDLY), through `ORDER` / `POS` in ins.c: only the display order, a type's number (the saved byte) is unchanged; the bands above are by position. 2026-12-12 (fx-ports, `docs/design/effects/fx-ports-plan.md`): seventeen types, `type
= ORDER[value x 17 / 128]` (OFF 0..7, CHOR 8..15 .. XDLY 121..127), A-Z: OFF CHOR DIST FDN8 FILT FLNG FOLD FUZZ GATR HARM
JUNO RECT RING SUB TAPE WIDE XDLY.

| insert | B | C | D | E | F | G |
|---|---|---|---|---|---|---|
| FUZZ | DRIV | TONE | BIAS | PRE | GATE | PGAIN |
| TAPE | DRIV | WOW | WRAT | FLUT | AGE | HISS |
| FOLD | AMNT | SYMM | SHPE | TONE | PGAIN | |
| CHOR | DPTH | RATE | DLY | VOIC | WDTH | FDBK |
| WIDE | WDTH | TIME | BASS | TONE | MODE | |
| HARM | AMNT | FREQ | EVEN | TONE | | |
| FDN8 | PRE | SIZE | DAMP | MOD | HPF | LPF |
| XDLY | TIM1 | TIM2 | FDBK | MOD | TONE | |
| SUB | BAND | TONE | OCT | | | |
| DIST | DRIV | TONE | BIAS | LOW | PGAIN | |
| GATR (GATER) | DPTH | PATN | RATE | SHPE | SWNG | |
| RING | FREQ | SHPE | AM | | | |
| RECT | RECT | DRIV | TONE | LOW | PGAIN | AUTO |
| FLNG | DLY | DPTH | RATE | FDBK | | |
| FILT | FILT | RESO | | | | |

2026-12-12 (fx-ports): **RECT** (14) fields K1..K6 on places B..G, AUTO a switch as DIST's, set off by every pick;
DEFAULT RECT 127, DRIV 19, TONE 90, LOW 64, PGAIN 64, AUTO 0. **FLNG** (15) fields K1 DPTH, K2 DLY, K3 RATE, K4 FDBK, the
page DLY first (`ins.c field_of`: B field 1, C field 0, D 2, E 3); DEFAULT DPTH 127, DLY 127, RATE 45, FDBK 64;
readouts DLY in ms (the sweep's top, 0.25 + 4.75 p ms), DPTH %, RATE Hz (0.05 x 100^p), FDBK % (85 p). **FILT** (16)
K1 FILT, K2 RESO; DEFAULT 64 (off: the dry), 36; FILT reads OFF at 64, LP1..LP64 below, HP1..HP63 above; field 0 is
16 (`design.field0_of`, the same number). **WIDE's MODE** (K5, place F): a switch as AUTO, HAAS (0, every WIDE saved
before) / AP (127); not routed, lockable; FUNC + long push sets HAAS.

`csrc/inserts/ins.c` draws the page over the screen (page.c `wr_screen`) with **stock 1.12's own
widgets** (`csrc/waverider/widgets.h`, docs/design/ui/widgets.md): M.SEL a choice box, the insert's knobs and
MIX stock's dial, each with stock's label; stock's left panel (the track box, LEV) is the FX page's
own, and so is the title bar (pattern, name, tempo), left as stock drew them under ours. It takes its knobs (rec.c `smp_ui_pop` gives every item to
`ins_pop` first, the encoders' pushes too while it is up), as the RECORDER's page does. The labels
follow M.SEL because our code draws them. Each track keeps every insert's knobs, so switching M.SEL and
back keeps them. (An insert a build does not run shows SOON under M.SEL and passes the sound
through; none in this build.)

**Saved with the project** (2026-11-10, below "Saving"). Since 2026-11-20 each track's 14 knobs (each slot's
K1..K6 and MIX; M.SEL never) take p-locks and the matrix's routes ("Locks and live modulation", below).

## INSERT SEL and the FX icons (2026-11-20)

The User: "same code/ui as filter and synth engine => coherence and less code". On an INSERT page, pushing A (M.SEL)
or FUNC + turning A opens INSERT SEL: MACHINE SEL's page, drawn by the same code (`csrc/msel/msel.c` sel_draw and
cell, shared with MACHINE SEL and FILTER SEL), titled "INSERT n > TRACK t". The 17 types (2026-12-12; 14 until then), OFF then A-Z, each with
its 7 x 5 icon, in two columns of six: 12 on the first screen, RING SUB TAPE WIDE XDLY on the second, with the scrollbar.

- UP / DOWN: one row, stopping at the ends (as stock's MachineListView, measured in the 1.12 emulator). LEFT / RIGHT:
  INSERT 1 / INSERT 2 (as MACHINE SEL's LEFT / RIGHT switch the machine and filter pages; the two dots), the INSERT
  page under it following. Knob A moves the cursor; the other knobs do nothing while it is up.
- YES picks the row's type (as turning M.SEL there: MIX 0, AUTO OFF) and closes; NO closes. With LIVE SELECT on, as on
  MACHINE SEL: a cursor resting 250 ms picks, NO puts both slots back as they were when it opened.
- A [TRIG] key and FUNC go on as ever; any other key closes it and does what it does.
- The icons are one table, `dnfw.waverider.msel` FX_ICONS (drawn by the machine icons' rule: gear -> its look, a word
  -> the word, else the sound on a scope; the User's OK 2026-11-20). The same icons are in M.SEL's box over the name,
  in the FX overview's cells (the cell is 15 px: the icon replaces the 3 letters), and in the title bar.
- The title bar (place A): while its message line shows the page's name (once it has slid in), the item's icon at its
  right end (x 119, row 2): the machine's on the SYN pages, the filter's on FLTR, the insert's on an INSERT page. The
  draw is `ins.c` ins_title_icon; measured 38 instructions a draw with no page name up, about 230..280 with it, about
  860 the first draw of another item (its columns made once). Stock draws the slide's last step before it marks the
  line shown, so `ins_title_poll` (every UI pass, a few instructions) asks for one redraw when a page name has slid in.
- Checked by the gate's `insel` step; the overview by `insovw` and `overviews`.

## The values' way to the DSP

The link (`csrc/sampler/link.c` `smp_tdm`) sends them once every 8 DSP blocks in a fixed phase (since 2026-11-20,
"Locks and live modulation" below; until then whenever `ins_gen` moved, 3 times), after any recorder command and
before a load's next chunk: 58 words at the sample pool's
directory page `+0xf18` (`0x84000f18`), all that lies between the command block (`0xf00`, 6 words) and the
directory page's end; loads never write past the command block (a static assert in link.c).

32 records (track t's slot j is record 2 t + j), each eight 7-bit fields: **type | instance << 4**, MIX,
K1..K6 (0..127). 32 x 8 bytes do not fit `0xf18..0x1000` (232 bytes), so they are packed
(`dnfw.inserts.design.pack`, `ins.c ins_words`, held to each other by `test/test_inserts_c.py`): word 0 the
change word (`ins_gen`), word 1 zero (GATER's clock word, no writer yet), then 8 groups of 7 words, each 4 records' 32 fields: word w holds
fields 4w .. 4w+3 in its bits 0..27, fields 28..31 are the 7 words' top nibbles. The pre pass unpacks them
into its table (`design.TABLE`, L2 `0x200afb00`, 32 x 8 words) whenever the change word moved; the three
passes read the table. At power-on the pool's directory and the table are zeros: every insert OFF until
the ColdFire's first send. A slot whose FDN8 / XDLY found no instance (FULL) is sent as OFF.

**A slot at MIX 0 is sent as OFF** (2026-11-16, the User: an insert at no effect should cost nothing; `ins.c mix_off`).
Its record is exactly an OFF slot's at MIX 0: all eight fields 0, and TAPE's PGAIN byte 0 (so the DSP does exactly
what it does for OFF, the -0.0 and non-finite corners included). **Every M.SEL pick of another type sets MIX 0**
(the User, A): a type picked does nothing and costs nothing until MIX is turned up; a loaded project keeps its saved MIX.
Proved against 4ee6e25c's ins.c on 20,000 random projects: with MIX 1..127 every word sent and every record saved is
the same; with MIX 0, each MIX-0 record is an OFF slot's, the rest unchanged but for FDN8 / XDLY instance numbers (a
MIX-0 FDN8 / XDLY keeps its instance, so a ninth FDN8 is FULL even when one of the eight is at MIX 0).
The DSP's mix is `x + (wet - x) x MIX/127`: at MIX 0 the output is the dry (measured bit for bit on every type's
model, a sine and noise, 300 blocks), yet the type's code ran in full (the runner, the pass alone, 16 voices: FUZZ
46,195 against 1,358 with every insert OFF, TAPE 64,012, JUNO 51,185; a bus FDN8 12,140 against 245). Sent as OFF it
costs what an OFF slot costs. The DSP code does not change. Its MIX, knobs and FDN8 / XDLY instance stay on the ColdFire
(saved, shown, the instance held); when MIX leaves 0 the type is sent again and **starts from silence**, as every
insert that did not run does (2026-11-14, below: its state, ring, AUTO powers and GATER phase from zeros; a bus FDN8
clears its ring over 32 blocks). Against running the type at MIX 0 (the models, every type, knobs 0 / 127, AUTO on,
TAPE PGAIN +31 / -32, hot input): 0 values differ; only an input sample of -0.0 may come out -0.0 where the mix gave
+0.0, and a non-finite wet no longer reaches the output. **Kept:** slot 1 a CHOR, WIDE, JUNO, FDN8 or
XDLY at MIX 0 while slot 2 sends a voice insert: slot 1 is still sent, so slot 2 stays on the bus after it (`design.moved`;
sent OFF, slot 2 would go back to the voice, before the filter). Until this rule a picked type kept the slot's MIX (127,
fully wet, on a NEW slot); at the DEFAULT knobs every type changes the sound (+2 .. +19 dB of difference on noise), so
no type was at no effect when picked.

## Locks and live modulation (2026-11-20)

The User's picks (scratch/mod-live-design.md C, every first option). Code: `csrc/inserts/ins.c` (the live values),
`csrc/slides/slide.c` (the locks), `csrc/matrix/matrix.c` and `routes_pop.c` (the routes), `csrc/sampler/link.c`
(the packet). Tests: `test/test_ins_live_c.py`, the matrix step's scenarios `inslive` and `inslock`
(`scripts/emu_matrix.py`).

**P-locks.** Seven lock kinds, K1..K6 and MIX, stored ids **211..217** (heads 0x5B..0x61 in the pattern's lock pool,
as SLD / SLEN / REC / ENV2's): a step's u16 holds **slot 1 in its low byte, slot 2 in its high byte** (0xFF none).
A track fully locked uses 7 of the pattern's 80 records; a full pool refuses the lock, as stock does. The lock list's
tail moved to 1584 to carry them. On an INSERT page, a trig held and a knob turned locks every held step (from the
lock it holds, else the knob's value, as stock's locks start), drawn inverted as stock draws a p-lock; trig + push
clears it. M.SEL, FUZZ's and TAPE's AUTO and TAPE's PGAIN are not lockable. At a trig (`sl_apply` -> `ins_trig`) the
track's inserts take the step's locks in place of the knobs until the track's next trig; for a chord every voice
applies the same list. Notes of the track still sounding, and FDN8 / XDLY tails, hear the newest trig's values; a
trigless lock changes the insert with no note. Older builds and stock skip ids 211..217 (the locks dropped, the
values kept).

**Routes.** Destinations **0xC0 + 7 j + i** (slot j, knob i: K1..K6, MIX), ordinary routes of the track's LFO and
envelope routes (no extra cost in `mx_eval`); their cells sit in each voice's ENV2 knob row after ENV2's. The insert
is per track, the LFOs per voice: a track's inserts follow its **last-played voice** (slides' `sl_lastv`, the
moving line's voice); no voice yet: no offset; a voice that left the track holds its last offset. A plain push on an
INSERT page's knob opens the routes popup on it. **Not routable, still lockable** (no smoothing, so they would click or
jump): CHOR DLY / DPTH / VOIC, WIDE TIME, FDN8 PRE, SUB OCT, GATR PATN / RATE, JUNO MODE, the AUTO switches, and the
fields off the page (`ROUTE_OK`). MIX is routable on every type.

**The round-robin** (`ins_period`, every DSP block from `smp_tdm`): one group of 4 records (2 tracks) packed a block,
each from SET (the lock or the knob) plus the routes' offset that `mx_eval` worked out for that group in that frame;
every group every 8 blocks, **187.5 Hz a track**, the values at most 10.7 ms old. One 58-word packet every 8 blocks
after the last group (only commands go first); its change word moves only when the packed words differ from the last
packet's, so the DSP unpacks exactly as before and its code is unchanged. The same work with or without modulation.
Sample loading keeps 7 of 8 blocks (744 -> 651 KB/s). TAPE's PGAIN has its own change word (`ins_tpg_gen`).
A record's header (field 0, MIX 0 = OFF, which knobs its type routes) and TAPE's PGAIN byte are made again only for a
track marked changed (`ins_hdirty`: a type, instance, AUTO, MIX or PGAIN turn, a MIX lock or route appearing), when
its group is packed next (2026-11-21): never all 32 records in one block; a PGAIN turn reaches the DSP within 8 blocks.

**Lock timing.** A trig whose locks change a track's SET packs its group at once and sends the packet in the next
block (`ins_urgent`); at most 2 such groups a block besides the round-robin's (2026-11-21, the worst frame: 16 tracks'
trigs in one block are packed over 4 blocks, the last tracks' locks 2 ms later). Measured (the `inslock` scenario): the packet carrying the lock is the link's first period
after `sl_apply` (`smp_tdm`'s next call, one DSP block, 0.67 ms), not the round-robin's turn (up to 8 blocks).
Not measured through the DSP: the frame ISR applies a step's locks (`0x40026c20`) and fills the voices
(`0x400275b0`) after the link's hook (`0x40026098`), so the note's frame words and the lock's packet would leave in
the same next period; whether the DSP's pre pass unpacks it in the note's first block or one block later (0.67 ms
of the previous values) is still open.

**Cost** (the ColdFire emulator, the `inslive` scenario; 1 % of the CPU taken as 580 instructions a frame,
docs/design/ui/scope.md). Before 2026-11-21 / now: `ins_period` every block 1,001 / 605 instructions (1.7 / 1.0 % of the CPU);
the worst block after 16 tracks' trigs with MIX locks 18,012 / 2,894 (31 / 5.0 %; it was the full header rebuild and
all 8 groups packed at once); the same again with the MIX locks kept 8,774 / 1,475; the 16 `ins_trig` (in `sl_apply`)
6,272 / 4,624, one 461 / 312. `mx_eval` unchanged (5,892..6,062) with or without an insert route.

**MIX 0 = OFF** only when nothing can move MIX: no MIX route and no MIX lock in the UI track's pattern (`ins_keep`,
the UI pass's scan 5 times a second; a trig's MIX lock at once). A locked or modulated MIX at 0 is dry, never OFF
and on again (which would restart the type from silence and cut its tails).

## DSP

`dnfw.inserts.program` (`csrc/waverider/sharc/inserts.asm`, L2 `0x200ae000`, sw `0xbd7000`) is a
pass in our own per-block chain: the block counter, PERC, the sample machines, which now JUMP here,
then PING (which restores the chain's registers and returns to the stock chain).

**Voice slots, not tracks (fixed 2026-11-09, the User: "only track 1 works, track 2 farts"):** the
16 buffers are the DSP's voice slots, which the ColdFire's voice allocator gives to tracks; the
track a slot plays is the frame's halfword `0xa5a + 2 s`, at `0x257898 + 2 s` on the DSP
(link-research §7). The pass reads it for each slot and runs that track's insert (a track playing
on several voices gets it on each; a value past 15 plays nothing); a slot's state starts again
whenever its track or M.SEL changes. Until then slot s took track s's values: right only while
voice s played track s, so mostly on track 1.

**A PARA chord's members (2026-11-15):** a slot that plays as a member of a paraphonic chord, or is dropped
from one (`dnfw.engines.analog2.para` ROLE, docs/design/dsp-load/paraphonic.md), writes silence: its chord sounds on its leader.
Both voice-insert passes (this one and the post pass) play its inserts as OFF (`para_off`): they cost nothing,
and start from silence when the slot plays again. The leader runs the track's inserts on the whole chord.

**A PARA chord's level into the inserts (2026-12-22, the User on the DN2: FOLD on a PARA track "sounds very different",
FOLD off cured it).** The chord is summed at full level, so its leader's block drove INSERT 1 (and the FX swaps: every
record the pre pass runs) about sqrt(n) times harder than one note. The User: "the FX should be driven somewhat the same
whether we have 1 or more voice", "the level in of insert should take -3db per voice (and we re up by +3db after the
inserts)". So the pre pass's L1 copy of a slot's block (`block_in`) multiplies it by `gain_in(n)` = 10^(-DB log2 n / 20)
(DB = 3 dB a doubling, `dnfw.inserts.paragain.DB`: 1/sqrt(n) exactly; 2 notes -3 dB, 4 -6, 8 -9), and the copy back
(`block_out`) by `gain_out(n)` = 1 / gain_in(n): the dry and every level-linear insert come out as before.
- **n** (`paragain.count`): the notes the leader renders this block that are not fading: PARA's OWN word (the places
  with a playing shadow; a new shadow counts from its first block) plus the leader's own note while its ROLE FADE bits
  are 0; 1 at least, 8 at most. A dropped or ending note stops counting when its 2 ms fade starts; letting the keys of
  a held chord go changes nothing (HOLD keeps the note-offs). No chord (PARA OFF, other engines, no PARA lamp): 1.
- **No click:** a change of n ramps across the block, geometrically (an even step in dB), from the last block's n
  (`paragain.N_PREV`, one word a slot) to this block's; in and out ramps are each other's inverse sample by sample.
  A note-on on the slot starts at its own n (no ramp from the note it cuts).
- **Bit for bit where n is 1:** n 1 this block and last block runs the plain copies, no multiply: one note, PARA OFF
  and every other engine as before (stockout). The post pass (CHOR, WIDE, JUNO: linear in level) is unchanged.
- **Cost:** the count, ~40 instructions a slot a block where the pass copies its block; a leader with n > 1 two
  multiplies a sample each way (~140 a block). Memory: 54 words after the post pass's WIDE table, in its L1 claim
  (`paragain.AREA`, loaded with it: N_PREV, the out gain and ratio, four 9-entry tables). Code: 514 B, so inserts.asm's L2
  span takes 0x280 more from FDN8's unused span (`dsp.INS_L2_LOAD` 0x200AA580, `INS_L2_SPAN` 0x1980, `FDN8_L2_SPAN` 0x580).
- Checked: `test/test_para_insgain.py` (the model against the reference with the ramp, bit for bit; a chord of one
  as no chord; the 4-note chord's RMS into FOLD near one note's; n 1 -> 4 -> 1 with no step), the SHARC runner's step
  `parains` (`scripts/sharc_parains_step.py`, the gate's `sharc:parains`: the same on this build's DSP, with PARA OFF
  for comparison).

Every machine has rendered into its voice slot's buffer (`0x254a60` + 4 s), and the filter, amp and
pan are still to come.
So an insert works on the voice before the filter, mono, as a synth's drive does: each note on its
own. For each slot whose track's M.SEL is a built insert: the track's 8 bytes, the slot's state (L2
`0x200af800`, 8 words a slot), the insert over its 32 samples in place.

**FUZZ** (`dnfw.inserts.ref` spells out every operation): the input held to +-4; PRE pushes the
highs above 700 Hz into the clip (x 0..3); DRIV 0..48 dB; BIAS an offset into the clip (even
harmonics), its static part taken out after; a cubic soft clip; a 20 Hz DC blocker; TONE a one-pole,
300 Hz .. 12 kHz; GATE closes the output below 0..-26 dB (40 ms release, 10 ms smoothing; 0 off);
LEV the output level; MIX the dry / wet.

**TAPE**: DRIV x 1..8 into a soft saturation (a Pade tanh, x (27 + x^2) / (27 + 9 x^2), its input
held to +-3); a short delay per track (a 512-sample ring in DDR `0x82500000` + 2 KB t, zeros at
power-on and cleared whenever a track switches to TAPE) read 2.7 ms back, moved by the wow (WOW up to
1.5 ms either way at WRAT 0.1 .. 2 Hz) and a 7.3 Hz flutter (FLUT up to 0.25 ms), linear between two
samples, the move ramped across each block; AGE the high loss, a one-pole at 16 kHz x 2^(-3 AGE)
(16 .. 2 kHz); HISS white noise (a linear congruential generator) at HISS^2 x 0.03; MIX the dry / wet.

**FOLD**: AMNT gain x 1..16 and SYMM an offset (64 none) into a wavefolder, triangle at SHPE 0 and
sine at 127 (the sine from the same fold's phase); a 20 Hz DC blocker; TONE a one-pole (300 Hz ..
12 kHz); LEV; MIX.

**HARM**: the band above FREQ (a one-pole high-pass, 500 Hz .. 8 kHz) driven x 4 into b^2 (even) and
4 b^3 - 3 b (odd), mixed by EVEN; a DC blocker; TONE a one-pole; added to the dry track at AMNT x 0.5;
LEV; MIX.

## SUB, DIST, GATER, RING (ported from Optimist)

Ported from Optimist (GPL-3.0-only, the User's own): `firmware/src/fx/insfx/insfx.c` (`ifx_mod`: RING,
SUB), `firmware/src/fx/fx.c` (`dist_gains`, `dist_run`: DIST), `firmware/src/fx/insfx/gater.c` (GATER),
rewritten in float32 for the SHARC (`dnfw.inserts.ref` spells out every operation; `dnfw.inserts.program`
the code). First built on the one-slot design (ports3, 2026-11-09), re-ported 2026-11-10 onto the two
slots: types 9..12, mono, in the pass before the filter, in **either slot**; each (voice slot, insert
slot) has its own state (8 words at `STATE + 32 (2 s + j)`), so the same type in both slots of a track
runs twice, each its own (SUB into SUB is a sub of the sub). Optimist's fades in and out (2.9 ms) and
rest on silence are left out: MIX is the dry / wet, and a slot's state starts from zeros whenever its
track or its type changes, as for the others.

**An effect that comes back starts from silence** (2026-11-14, delay leaks; the User: "Fix all, start fresh").
Every insert's fresh start used to be checked only while it ran, so an instance that stopped (its voice slot
played another track or none, its M.SEL went OFF or to another type, no record of its kind so the pass did not
walk) resumed its frozen state and ring when it ran again: an old echo, long after (CHOR peak 1.39 for 131 ms,
a bus XDLY its 10.9 s lines). Now, in every pass:
- pre and post inserts: the walk zeroes the last M.SEL of each (voice slot, insert slot) it does not run
  (`program.forget`, `post.forget`), and a pass that does not walk zeroes all 32 (`forget_all`, L1 stores);
- the moved slot 2's engines: zeroed when the slot is not moved, all 32 when the bus pass does not walk;
- bus FDN8 / XDLY: an instance not claimed in the pass before starts fresh (`bus.LAST`, `PASSN`);
- the guard's hold (`perc.guard.ins_gate`): an instance back after it was held out starts from zeros (pre and
  post: its state words and ring, `restart`; bus: OWNER cleared while its out count is not 0);
- P-I voices (`md.voice.new_track`): a note on another track than the voice's last zeroes the delay lines when
  its machine uses them (2,048 DDR writes; the voice's last track in slot word 227).
Tests: each model test fails without its fix; runner steps inserts 2b, inspost 2b, insbus 2b / 2c, pitrack.

**SUB** (state: the band, its envelope, the square, two flip-flops and the trigger): the band under BAND
(a one-pole, 110 Hz x 8^p: 110 .. 880 Hz; Optimist's ~440 Hz at BAND 85); its envelope, up at 1/8 a
sample (~0.2 ms), down at 1/1024 (~21 ms); a Schmitt trigger at +-1/8 of the envelope turns a flip-flop on
each rising crossing (the octave down) and, OCT 64..127, a second flip-flop on the first's rising edges
(two octaves down); a square at the envelope's level, rounded by TONE (a one-pole, 60 Hz x 16^p: 60 ..
960 Hz; Optimist's ~220 Hz at TONE 59); out = DRY x the voice + LEV x the square, then MIX.

2026-11-11 (the User: "remove it", MIX does the dry / wet): SUB's **DRY knob is gone**, and its **LEV** with it
(below). Their values are still saved, loaded and sent (a project that has them plays as before); a NEW SUB
starts with DRY 0 (`SUB_DRY` in ins.c: the wet is the sub alone, MIX blends the voice) and LEV 100. **OCT**
reads **-1** (knob 0..63) and **-2** (64..127): the same two sounds as before, only the readout changed.

### What each LEV did (audit 2026-11-11, the User: "the level of the wet ... we have a dry wet. useless")

Every insert's LEV scaled the wet before MIX (`dnfw.inserts.ref`). Kept and renamed **PGAIN** where the wet's level is
set by the effect, not by the input, so only a gain stage after it can match it to the dry; removed from the page
where it only turned a wet already at the input's level down, which MIX (and the track's volume) does:

| insert | knob | in the DSP | now |
|---|---|---|---|
| FUZZ | K6 LEV | the clipped, toned signal (about full scale whatever the input) x LEV x the gate | kept, **PGAIN** |
| FOLD | K5 LEV | the folded signal (a triangle / sine of full scale) x LEV | kept, **PGAIN** |
| DIST | K5 LEV | the clip, brought back to the voice's peak, x LEV x 2 (a boost up to 2) | kept, **PGAIN** |
| HARM | K5 LEV | (dry + harmonics) x LEV, LEV at most 1 | removed from the page |
| SUB | K1 LEV | the square (at the band's envelope, so the input's level) x LEV, at most 1 | removed from the page |
| SUB | K5 DRY | the voice x DRY added to the sub | removed from the page |
| RING | K4 LEV | voice x carrier (at most the input's level) x LEV, at most 1 | removed from the page |

A removed knob's stored value stays in the record and goes to the DSP unchanged, so an old project sounds the
same; the page just cannot change it (a NEW insert starts at its DEFAULT: HARM 100, SUB LEV 100, RING 100,
SUB DRY 0). The place is left empty.

### Lever 5: FDN8's diffusers and XDLY's stores in faster memory (2026-11-13)

The User un-parked it; option (a): the arbiter's L2 in the Monomachine scratch (0x200a4000..0x200a6000) holds the
**four diffusers of the send (TYPE FDN8) and of the bus's FDN8 instance 0**, a 1,024-word ring each (aligned to its
size: their accesses keep one AND and one OR, as in the ring; the diffusers' 606-word span wraps in it as in the ring,
so their offsets do not change; `fdn8.program.diff_ring`, `DIFF_*`). The mask and base around the diffuser accesses
are swapped every sample (+4 instructions): every other instance, and LONG, swaps in its own ring's, the same words.
An L2 ring starts from zeros with the instance (`switch`, 1,024 stores in the clearing block). The **bus XDLY
instances' stores** move from L2 to the arbiter's L1 F2 0x2e1750..0x2e1980 (packed, zeros at power-on). Model, the
shared scale: bus FDN8 instance 0 28,735 -> 27,342 a block (-1,393), instances 1..7 +139; the clearing block +5.5k
(the L2 zeroing, once). The runner's and the tests' "ring word for word" read the diffusers from L2
(`fdn8.program.ring_view`). Not taken: the User's 64 KB L2 margin (all 9 sets).

### AUTO: the distortions' level follows the dry (2026-11-12)

The User: "the drive post gain is hard to control when the gain/drive is on max. Could we have an 'auto adjust
level'", and "put the post gain in the same position everywhere for all distos". On the distortions **PGAIN is knob F
and AUTO knob G**, an on/off switch (a turn right sets ON, left OFF; stored 127 / 0, the DSP reads ON above 63). Done
for **DIST, FOLD and HARM** (HARM's PGAIN is its stored LEV, K5, back on the page). **FUZZ** (2026-11-13): page 1
DRIV TONE BIAS PRE PGAIN AUTO, **GATE on a page 2** (a FUNC tap switches pages, as the send pages' second page, csrc/fxpage;
"PG 2" under M.SEL; [FX] goes on to the next FX page). Its stored fields do not move (ins.c `field_of`: a place -> a field); its AUTO has no field of
its own: on the ColdFire `ins_fza`, saved in the MIX byte's bit 7 (an older build masks it: the FUZZ loads without
AUTO), sent in field 0's bit 4 (`design.FZ_AUTO_BIT`; FUZZ has no instance), T its PGAIN. **TAPE** (2026-11-13): page 1
DRIV WOW WRAT FLUT PGAIN AUTO, **AGE and HISS on page 2**. TAPE never had a PGAIN: a new one, -32 .. +31 dB in 1 dB steps
(knob 64 0 dB), saved as 6-bit two's complement in K1..K6's bit 7 (an older build masks them), sent by link.c to its own
words, a byte a record, 7-bit two's complement (`design.TP_PG_DDR`: the arbiter's pool DDR `TABLE_READY` + 0x100 ..
+0x120, after the READY page's two words; sent only after K_READY has written that page, and once more then). A byte of
0 (every old project, and the words before the first send) is a gain of exactly 1.0: bit-identical. AUTO as FUZZ's;
T the PGAIN gain. **2026-11-30 (tapeclick; the User: "tape FX clicks like hell on start of note"):** TAPE's AUTO
measured its out power on the delayed wet (2.7 ms, 4 blocks back), so a note from silence fed Pin for 4 blocks while
Pout sat at its floor: the gain hit its x 64 limit (`AUTO_R_MAX`) and the note's first delayed samples came out up to
x 300 the steady level (a -12 dBFS saw: peaks of 62 against 0.2). Every FX 1/3 swap's TAPE has AUTO on, so every note
through one clicked. Pout is now the saturation's output before the delay (time-aligned with Pin), PGAIN left out and
T 1.0 (the same gain PGAIN x sqrt(Pin / Pout)); AGE's high loss is no longer made up (-0.6 dB at AGE 50 on that saw).
`test/test_inserts_tapeclick.py` and the inserts step's case 2d hold the onset to the steady part / the dry; the old
measure (`ref.Ref.tape_auto_late`) is their control. The value readout's dB shows -10 .. -32 without "dB" ("-24"), to keep four characters.

Measured on the reference models (110 Hz, MIX 127, defaults), the wet's level against the drive 0 .. 127 without
AUTO: FUZZ +1 .. +13 dB on a -12 dBFS sine (+2.5 dB at 0 dBFS), TAPE -0 .. +13, FOLD -2 .. +10, DIST -1 .. +1.5
(it already follows the voice's peak), HARM about -2 throughout. The rise depends on the input's level, so no
curve over the drive knob holds it; AUTO measures instead.

**ON**: the wet (after PGAIN, before MIX) is scaled by c = T x sqrt(Pin / Pout): Pin the dry's power (the clamped
input), Pout the wet's, each a one-pole of ~50 ms over the blocks' mean squares, both floored at 1e-8 (silence: c
= T), Pin / Pout held to 2^+-12; T is PGAIN's own gain (DIST 2 p, FOLD and HARM p). So turning the drive changes
the tone and not the level, PGAIN still sets the level (x T of the dry's), and a quiet note stays quieter than a
loud one (the levels are matched over ~50 ms, not per transient). c is computed once a block from the powers as
they stood (no ramp: they move ~1.3 % a block). The powers update every block, ON or OFF, so a switch to ON starts
from the voice's level; they start from zeros with the insert's state (a new type or track).

**AUTO is OFF by default** (2026-11-19, the User: "auto gain should be off by default on our disto FXs"). The
defaults were OFF already (DEFAULT's field 5 0 for DIST, FOLD and HARM; `ins_fza` 0 for FUZZ and TAPE; a NEW project and
power-on `ins_defaults`), but a pick could bring an ON back: a slot keeps every type's knobs (`ins_kv[track][slot][type]`)
and FUZZ and TAPE share one AUTO a slot (`ins_fza`), so picking a type gave the slot's last value of it, ON once it had
been turned on there (or on FUZZ, for TAPE), even from a project loaded earlier (a LOAD sets only the saved type's
knobs). Now **every M.SEL pick of a distortion sets its AUTO OFF** (`ins.c auto_off`, beside the pick's MIX 0); M.SEL
moved inside a type's band is no pick, and **a saved project keeps its AUTO** (a record's ON loads, plays and saves
back ON: no conversion). **FUNC + a long push** (0.6 s) on an INSERT page's knob B..G puts that place back to its
default, as stock's pages do (`ins_knob_reset`, from `csrc/matrix/routes_pop.c mxp_poll`, whose routes popup is refused
there): AUTO OFF, TAPE's PGAIN 0 dB, any other knob the type's DEFAULT; M.SEL and MIX are left as they are. A FUNC +
push there no longer counts as a FUNC tap on its release (`ins_func_push`: it switched FUZZ's or TAPE's page). The DSP
has no default of its own: it reads the fields it is sent. Checked by `test/test_inserts_c.py` (the C on the host) and
the `insovw` step's part 11 (the build in the emulator: every distortion picked through M.SEL's knob with AUTO ON
beforehand, then FUNC + long push G on TAPE and DIST).

**OFF** (0 in every record saved before AUTO: its place was empty, DEFAULT 0) multiplies the wet by exactly 1.0:
the inserts are bit-identical to before (checked against the previous reference over 400 random blocks of every
type, G anywhere in 0..63). State: two words per (voice slot, insert slot) at `design.AUTO_L2` (L2, after the bus
pass's moved state; zeros at power-on) and two per moved slot 2 side at `AUTO_MV_L2`.

**Cost**: 5 instructions a sample and ~100 once a block, in FUZZ's loop too (DIST shares it): about +265 a block on
FUZZ, FOLD, HARM and DIST, ON or OFF; their guard bounds rose by 1.5 x that (DIST 1.8 x): 6,100 6,700 5,100 5,900.
The per-block part is one leaf subroutine (`ins_auto_pre`, `ins_auto_post`, its 1/x and square root inline), so the
code grew ~640 B: the inserts' L2 span is 0x2000 (0x1c00 until then; the L2 to 0x200afa00 was unused).

**DIST**: Optimist's DIST, on FUZZ's sample loop (one copy of the loop, `fz_loop`, run after FUZZ's or
DIST's block values; DIST adds its block values only). The drive is relative to the voice's peak (FUZZ's
envelope follower, instant up, ~0.35 s down; floor 0.1), so DRIV clips a quiet and a loud note alike:
DRIV 0.5x .. 48x (0.5 x 96^p) of the peak into FUZZ's clip (BIAS, its static part out, the 20 Hz DC
blocker, TONE 300 Hz .. 12 kHz); the band under LOW (a one-pole, 20 Hz x 16^p: 20 .. 320 Hz; Optimist's
fixed 55 Hz) stays out of the clip and is added back dry; the clip's output goes back to the peak's level
with a make-up of 1 / (1.5 min(G, 1)); LEV x 2. (FUZZ's loop gained 6 instructions a sample for it: the
pre-filter and release from words, the dry share, the low band back.)

**DIST's onset (2026-11-21, dist-onset).** Until then the peak was the follower's value at the block's start, so
a hit lagged a block: after silence (or on a fresh instance, the floor 0.1) the first block was driven ~9x harder
at ~1/9 of its level, the gate smoothing faded it in over ~10 ms, and AUTO, following the powers, made that up
several times over (a hat peaking at 0.92: 6.7 at LEV 64, 26 at LEV 127; AUTO off, the first hat at half the
others' peak). Now: the peak is max(the follower, the block's largest |x|, 0.1), the block read once before the
loop (`program.fz_peak`, FUZZ's and DIST's: it also raises the input's clip flag for the block, which the loop did
sample by sample; the loop then reads the buffer again: main, 2026-11-21, no L1 copy, as its planned place
0x2E1750 holds the bus XDLY stores; on the unit the buffers are in L1 already, the runner's DDR scale sees about +300
a run); one reciprocal 1 / (pk h) gives both
G / pk and the make-up; gg is held at 1 (no fade-in: the guard's smoothing already covers an instance going out and
coming back); with AUTO on the wet's LEV x 2 is left out (AUTO's T is LEV x 2: it applied it twice when its powers
started from zero). AUTO off, the first hat on a fresh instance peaks as the warm ones; AUTO on, it stays under
AUTO's own target (T x the dry). Cost: DIST -21 a run, FUZZ -11 (tests' scale and with L1 buffers; the loop's ABS and the clip flag
out of the loop pay for the look at the block); FUZZ bit-identical.

**RING**: the voice times a sine of FREQ, 26 Hz x 100^p (26 Hz .. 2.6 kHz, Optimist's exponential knob);
SHPE drives the sine into a clip (x 1 .. 16: towards a square); AM lifts the carrier towards 1 (0 ring
modulation, 127 the dry); LEV; MIX.

**GATER** (GATR on the page): Optimist's trance gate. PATN one of Optimist's 16 patterns of 16 steps
(`design.GT_PAT`, `GT_PAT_NAMES`: 16TH 8TH 4TH HALF OFF8 OF16 DOT8 DOT4 TRN1..TRN4 GALP RGAL CLAV TRSL;
index = trunc(16 p)); RATE a step's note value (1/2 1/4 1/8 1/8T 1/16 1/16T 1/32 1/64; index =
trunc(8 p)). An open step is a pulse, open to its end, or to its middle when the next step is open too;
closed, the gain is 1 - DPTH. The gain follows at a bounded slope: SHPE a ramp of 2^((SHPE - 127) / 16) / 2
of a step, held to 1 ms .. 171 ms (48 .. 8192 samples). SWNG makes each pair's first step longer by 0 ..
50 %. GATER's tables (8 rates, 16 patterns: 96 B) are loaded with the pass's state, after its words
(`program.state_bytes`).

**GATER's clock.** The phase is Q28 a step, 2^32 the 16 steps (it wraps by itself), per (voice slot,
insert slot). It runs from the tempo: the frame copy's word 108 (`0x25c48c + 216`), BPM x 120 (120 BPM
when 0): (BPM x 120) / 112,500 ticks of 1/96 beat a block (a 16th = 24 ticks). The ColdFire's **clock
word** puts it on the sequencer's place: **the values' word 1** (`design.CLK`, `0x84000f1c`, between the
change word and the packed records; ports3 had it at `+0xf7c`, which the two slots' packed records now
fill; `ins.c ins_words` sends 0 there):

    bit 31      playing
    bits 0..11  the sequencer's place since PLAY, in ticks of 1/96 beat, modulo 3072 (8 bars)

The pass acts on the word only when it differs from the one the slot last saw: playing, the phase goes
to (place / RATE's ticks) mod 16 steps when it is more than 2 ticks off; bit 31 clear (or 0): the phase
runs on. **No ColdFire writes it yet**, so GATER free-runs from the tempo; a writer would have to send
word 1 on its own (the link sends the 58 words only when `ins_gen` moves).

**Cost** (2026-11-10, **the model's steps**, `dnfw.perc.dsl` run mode, one step an instruction; not run on
the SHARC runner, which read up to 20 % more than the model for the others; slot s playing track s, a
steady block; the pass with every insert OFF is 1,751):

| (model) | slot 1, one voice | both slots, one voice | slot 1, 16 voices | both slots, 16 voices |
|---|---|---|---|---|
| SUB | +2,143 | +4,281 | 35,692 | 69,447 |
| DIST | +2,946 | +5,892 | 48,887 | 96,023 |
| GATER | +1,610 | +3,220 | 27,511 | 53,271 |
| RING | +1,836 | +3,672 | 31,127 | 60,503 |
| (FUZZ, its loop shared) | +2,828 | +5,656 | 46,999 | 92,247 |

`design.COST` (the guard's bound): one unit's model steps x 1.2 x 1.5 (SUB 3,900, DIST 5,400, GATER 2,900,
RING 3,400), an estimate until the runner measures them.

**Code** (inserts.asm, assembled with selas at sw `0xbd7000`): 1,432 instructions, 6,384 B with the four
(936 / 4,124 B before); left out alone: SUB 139 instructions / 632 B, DIST 77 / 378 B, GATER 195 / 862 B,
RING 76 / 336 B; none of the four 945 / 4,176 B. **It does not fit `INS_L2_SPAN` (0x1400): 6,384 + 128
(L2_TAIL) = 6,512 B, 1,392 over.**

**Cost** (the SHARC runner, the pass called alone, slot s playing track s): per **voice**, since each
voice slot playing a track with an insert runs it (a chord on one track costs one insert a voice).

| | one voice | sixteen voices |
|---|---|---|
| every insert OFF (the 16 slots' track lookups) | 941 | |
| FUZZ | 3,772 | 46,252 (about 7 % of a frame) |
| TAPE | 5,410 | 72,460 (about 11 %) |
| FOLD | 4,150 | 52,300 (about 8 %) |
| HARM | 3,104 | 35,564 (about 5 %) |

**Cost after the pan** (the runner, the pass alone, its second call: no ring cleared; slot s playing
track s):

| | one slot | sixteen slots |
|---|---|---|
| every insert OFF (the 16 slots' lookups) | 859 | |
| WIDE | 3,098 | 36,683 (about 6 % of a frame) |
| CHOR, one voice | 3,948 | 50,283 (about 8 %) |
| CHOR, four voices | 8,615 | 124,955 (about 19 %) |

A slot whose track or M.SEL just changed also clears its 4 KB ring once (1,024 stores).

**Budget** (the build of sophie-v043-os112-chorwide, on GRAN's removal d208630): USB image 2,071,611 of
2,097,152 B (25,541 free), DSP upload 1,047,016 of 1,048,575 B (1,559 free). inspost.asm: 2,942 B (the
hook and the slots' lookups 1,238, WIDE 580, CHOR 1,124).

## After the pan: CHOR, WIDE and JUNO

`dnfw.inserts.post` (`csrc/waverider/sharc/inspost.asm`, L2 `0x200b0000`, sw `0xbd8000`; its state in L2
`0x200b1000`, its rings in DDR `0x82510000`, 16 x 4 KB, zeros at power-on).

**The hook.** The engine (sw `0x1c2712`) renders every voice through its chain (`CJUMP 0x1c8ef1` at sw
`0x1c3044`), which leaves each voice slot's block in stereo, then calls the FX sends with
`CJUMP 0x1c1738 (DB)` at sw `0x1c3054` (`04181c003817`, byte-checked on stock 1.12; R4, R8 and R12 set
before it, its two pushes in the delay slots), then the routing (`0x1c1f1e`). **The build changes only that
call's target**, to `wr_inpost`, as XDLY's is: it saves R0..R15, I0..I4, I12 and ASTAT, runs each slot's post
insert in place, restores them and JUMPs to `0x1c1738`, which runs as if the engine had called it. Every
insert OFF: the slots' blocks and every register at the sends' entry as they came (the runner, 24 blocks).

**The stereo blocks.** Slot s: L 32 floats at `0x257ee8 + 0x100 s`, R at `+ 0x80` (byte addresses), the
layout link-research §5 gave. The voice chain writes them every block for all 16 slots (sw `0x1c9af9`,
`0x1c9b0c`, `0x1c9b21`, measured: idle slots too, so working in place never feeds our own output back);
the sends (`0x1c179d`, `0x1c1800`, `0x1c1884`) and the routing (`0x1c1fb0`) read them, so an insert here is
heard on the main mix and in the FX sends, as a channel insert is. Each slot plays the track the slot map
says (as before the filter), so a track on several voices gets the insert on each.

**The emulator does not join them (measured 2026-11-09).** The voice chain writes through
`I1 = MODIFY(I0, M4)` with I0 = 0 and M4 the block's address; the emulator scales that modifier by 4
(byte-space address scaling) and stores the block at `0x95fba0 + 0x400 s`, while the readers' `I4 =
0x257ee8` is not scaled: in the runner the stock sends and routing read stale words there. On the unit
they meet (the stock FX sends sound), so the runner step copies each block from where the emulator put it
to `0x257ee8 + ...` before the pass, standing in for the unit. **The unit's blocks are at
`0x257ee8 + 0x100 s`: measured on hardware 2026-11-09** (build b5, d071dbc, sha `f7cc86f3...`: the User
heard CHOR and WIDE work on the unit, which they can only do reading and writing the blocks there).

| A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|
| M.SEL CHOR | DPTH | RATE | DLY | VOIC | WDTH | FDBK | MIX |
| M.SEL WIDE | WDTH | TIME | BASS | TONE | | | MIX |

**WIDE** (`dnfw.inserts.postref` spells out every operation): mid m = (L + R) / 2 and side s = (L - R) / 2;
the side x 2 WDTH (0: mono, 64: as it was, 127: about double), plus the mid delayed by TIME (0.5 .. 20 ms,
whole samples), high-passed at BASS (a one-pole, 40 .. 640 Hz: the lows stay in the middle) and through
TONE (300 Hz .. 12 kHz), x WDTH (the Haas widening, which a mono voice needs: its side is zero); L = m + s',
R = m - s'; MIX the dry / wet.

**CHOR**: one to four voices (VOIC: 1 + trunc(3.99 VOIC / 127)) reading one ring of the mid; voice v's delay
DLY (5 .. 15 ms) + DPTH (0 .. 4 ms) x a sine at RATE (0.05 .. 5 Hz), each voice a quarter turn on, moved
linearly across the block and read between two samples; even voices to the left, odd to the right by WDTH
(a voice alone stays centred), x 2 / voices; the ring takes the mid + FDBK (0 .. 0.97, below) x the wet's mid; MIX
the dry / wet (127: the wet alone, a vibrato). Every read is 48 samples or more back, so of an earlier
block.

**FDBK up to 0.97** (2026-11-16, the User: "why chor feed back goes only to 70 %?", then "as high as safe"):
FDBK = c0 - 0.03^(knob / 127), c0 the DSP's exp2(0) (1 - 2^-23: knob 0 gives exactly 0.0, branch-free) (`design.CH_FB_MAX`,
`CH_FB_LOG2`, `CH_FB_C0`; knob 64 0.83, 100 0.94, 127 0.97; the post pass's code stays 7,034 B: `chor_params` saved the 7
instructions it adds, the same values bit for bit), so
the feedback's decay time doubles every ~25 steps and the top is fine-grained (FDN8 SIZE's idea); the readout shows
it in %. Until then FDBK was 0.7 x knob / 127: every value but 0 now sounds different (more feedback at the same knob;
a saved project's FDBK is read on the new curve). **Why it is safe:** the loop's gain is at most FDBK at every setting
(each voice's read is a convex mix of two ring words; the voices' L + R gains sum to 2 / voices, so the wet's mid is
their mean), so any top under 1 is stable. Measured (a numpy copy of the reference, 1 ulp from it; 64 corners: 1..4
voices, DPTH RATE DLY WDTH at 0 / 127; full-scale inputs; the peak over the input's, the decay after it stops):

| top | sine on the comb's resonance | chirp | noise | square 110 Hz | slowest decay | -60 dB after | runaway |
|---|---|---|---|---|---|---|---|
| 0.70 (old) | +13.0 dB | +12.0 | +11.7 | +9.7 | -175.9 dB/s | 0.3 s | 0 / 256 |
| 0.90 | +22.5 | +18.2 | +17.4 | +15.3 | -52.9 | 1.1 | 0 / 256 |
| 0.95 | +28.1 | +21.1 | +20.1 | +17.9 | -25.8 | 2.3 | 0 / 256 |
| **0.97** | +31.6 | +22.9 | +21.9 | +19.4 | -15.4 | 3.9 | 0 / 256 |
| 0.98 | +33.7 | +24.4 | +23.5 | +20.3 | -10.2 | 5.9 | 0 / 256 |
| 0.99 | +36.1 | +27.3 | +25.6 | +22.3 | -5.1 | 11.7 | 0 / 256 |

The top is set by level and tail, not stability: the worst peak is up to 4/3 / (1 - FDBK) (3 voices at WDTH 127 put
two voices' 2/3 on one side). 0.97 keeps the tail under 4 s and real material about +10 dB over the old top.

A slot starts its post insert from zeros (state and ring) whenever its track or that track's M.SEL
changes.

**JUNO** (type 13, 2026-11-12, the User): Optimist's JUNO CHORUS (`firmware/src/fx/junocho/juno_cho.h`,
GPL-3.0-only, the User's own; fm-106's model of the Juno-106's MN3009 BBD chorus, after KR-106). One knob,
**MODE** (B): I / II / I+II, thirds of 0..127; **MIX** (H) as Optimist's: 0 the dry itself, 127 dry x 0.863 +
taps x 1.257 (the Juno's IC6 summer). The mid into the ring; two taps in antiphase around 3.5 ms (155 samples
at 44.1 kHz) moved by a triangle (MODE I 0.514 Hz +-47 samples, II 0.843 Hz +-37.5, I+II 7.86 Hz +-5, at
44.1 kHz), each read by 4-point Hermite and low-passed (the BBD's 2nd-order Butterworth, ~9.7 kHz); out
L = l x gd + tap L x gw, R = r x gd + tap R x gw. Optimist runs at 44.1 kHz in Q15: here its integers are
kept as times and Hz at 48 kHz, in float32 (`design.juno_consts`). The triangle is taken at the block's
two ends and the taps moved linearly between (exact but in the block that holds a corner). Its soft
limiter is left out, as Optimist's own header says (below its knee the two are the same).

- **Held to Optimist**: `postref.PostRef.juno` at 44.1 kHz with Optimist's own integers against
  `juno_cho.h` rendered on the host (`scripts/gen_juno_golden.py` -> `test/data/juno_cho_golden.npz`):
  -72 .. -78 dB error on a saw / sine mix, every mode, MIX 127 and 64 (the rest is its Q15 rounding).
- **Memory**: no new DDR or L1. The ring is the slot's post ring (1,024 floats); the ring stride grew
  from 4 KB + 8 to 4 KB + 16 for three mirror words before each ring (the Hermite's four reads at the
  ring's start), 32 x 8 B more inside the gap before the moved TAPE rings. Its six state words and
  scratch are CHOR's (`post.STATE`, `post.C`). Code: `inspost.asm` 4,496 -> 5,674 B (+1,178 B), 342 B
  left of its 0x1800 L2 span (with the 128 B tail).

## The chorus send: TYPE JUNO (2026-11-12)

The send **Chorus** page (FUNC + FX) gets a **TYPE** on its empty place **E**: **STOCK** (first, every project)
or **JUNO**, the same Juno-106 chorus as the JUNO insert, in the stock chorus's slot on the FX bus. With JUNO the
page's **DPTH** is the **MIX** and **SPD** the **MODE** (I / II / I+II); their labels are drawn as MIX / MODE, their
long names and value texts follow (Mix %, I / II / I+II). HPF, WDTH, DEL, REV, VOL keep doing what the bus does with
them (VOL the return's level, DEL / REV its sends on); HPF and WDTH are the stock chorus's own and do nothing to JUNO.

- **Why TYPE is not a stock record** (delay and reverb use their spare stock records 122 / 131): the stock
  parameter table gives the chorus kit slots 25..31, all its knobs'. Record 111 "Chorus Mix Vol." has no slot of its
  own: its index word is 0x1f, the same as 110 "Reverb Send"'s (as 120 "Delay Mix Vol." shares 119's). So TYPE is in
  the **kit's wishes record** (`csrc/wishes`, docs/design/system/wishes-record.md "Every item type"): tag **0x0101**, u8 0 STOCK /
  1 JUNO, no field = STOCK (every kit made before, and STOCK removes the field). It travels with the kit as delay /
  reverb TYPE do (copy, kit SAVE / LOAD, project, SysEx). `fxp.c` `chr_get` / `chr_set` are its only reader and writer
  (the playing kit, `0x42c5b9ac`; cached on the kit and `wish_edits`). **The record reaches the stored kit at stock's
  next save of it** (KitActive's mirror on a stock kit edit, kit SAVE, project SAVE); a TYPE turn alone with no save
  after it is lost at power-off. MIX and MODE are DPTH and SPD, stock's, kit-stored.
- **ColdFire** (`csrc/fxpage/fxp.c`): the page is known by stock drawing its DPTH cell (`fxp_cell`, from page.c
  `wr_cell`); knob E's turns are ours there (right JUNO, left STOCK); `fxp_draw` draws TYPE's box and the MIX / MODE
  labels; `fxp_chorus_poll` (page.c `wr_poll`) swaps records 105 / 106's long names and formatters (stock 1.12's own
  pointers as constants). TYPE goes to the DSP as the send pages' twelfth word (`fxp_words` w[11], directory page
  0xEFC; 0 until a value is sent: STOCK).
- **DSP** (`dnfw.inserts.jsend`, `jsend.asm`, L2 `0x200a1800`, sw `0xbd0c00`, 1,976 B in a 4 KB span): the FX bus's
  `CALL 0xb84d5c (DB)` at sw `0x1c1be1` (R4 the chorus's DDR state `0x80459388`, R8 its parameters `0x257950`,
  R12 the bus's I/O descriptor `0x257e6c`, measured in the runner) is retargeted to `wr_jsend`. TYPE not JUNO:
  everything restored, `JUMP 0xb84d5c`, the stock chorus as the bus called it (it does not run while JUNO does).
  JUNO: in L / R copied to out L / R, then `post.juno` (the insert's very code) in place there, MIX and MODE from
  the frame image's kit slots 25 / 26 (`0x25ce84` high half, `0x25ce88` low half; 8.8); back by the stock C
  epilogue. Its scratch is the post pass's (that pass has ended when the bus runs); its eight words and its ring
  (1,024 floats, three mirror words) in DDR `0x82550000..0x82551050` (zeros at power-on); a switch to JUNO starts
  from zeros. That switch also zeroes the stock chorus's sound state (`stock_fresh`, the User 2026-11-14: "start
  fresh"), so back on STOCK it starts from silence, not from the ring it held: its ring (1,088 words at base + 4),
  two 2-word filter states (base + `0x1190`, `0x1200`) and six filter sections' 4 state words (base + `0x1224`,
  `0x24` apart, between their coefficients). Those are exactly the struct words that differ, after a JUNO stretch,
  from a stock chorus never fed the sound (measured in the runner on the g14h snapshot, which models the chorus's
  DDR pointers as the unit does; g14f's put the ring 4 words long); its LFO and knob smoothing are left. About 1,120 stores, once, in the first JUNO block.
- **Checked**: `test/test_jsend.py` (the model against `postref.JsendRef` bit for bit through switches and knob
  moves; STOCK leaves the send to the stock chorus; every register back), `test/test_fxpage.py` (knob E, the word);
  SHARC runner step `jsend` (`scripts/sharc_jsend_step.py`): TYPE STOCK bit-identical to the stock image (outputs,
  registers, every word written but the send's own), TYPE JUNO bit-exact to the reference, registers back, no stray
  DDR write, its cost; STOCK -> JUNO -> STOCK: back on STOCK on silence within 1e-6 of a stock chorus never fed the
  noise (without `stock_fresh`: its ring replayed, 0.2-0.45 for 9 blocks); the clear exactly the words the noise
  left different, no other struct word changed (the 4 after the ring: `0x100`, then 264.1, 278.9 and 0.050, kept);
  a note after it within 1e-6 of the never-fed chorus's.

## On the track's bus: FDN8 and XDLY

`dnfw.inserts.bus` (`csrc/waverider/sharc/insbus.asm`, L2 `0x200bc000`, sw `0xbde000`, between the sample
machines' code and PERC's; its state after it to `0x200bfc00`). A reverb or a delay on a voice would lose
its tail with the voice (a stolen slot starts again) and cost once a voice, so FDN8 and XDLY run once a
**track**, on the block the routing makes of it:

- **The hook.** The routing (`0x1c1f1e`, called at sw `0x1c305d`) sums each voice slot's stereo block into
  the block of the track the slot plays (`0x258f68 + 0x100 t`, L 32 floats then R at `+ 0x80`, each voice x
  14.125; docs/research/sharc/link-research.md §5, §7; its loop ends at sw `0x1c1fec`), then sums the tracks' blocks into the
  main bus (`0x25bb68`, from sw `0x1c2038`; measured in the runner, the routing's masks 0), adds the send FX's
  returns and runs the master chain (`CJUMP 0xb8541d` at sw `0x1c215c`, then `0x1c6664`, `0x1cdc30`,
  `0xb82728`, each twice). **The build replaces the routing's first instruction after its per-track loop**
  (sw `0x1c1fef`, `R2 = DM(0x257980)`, `021025008079`, byte-checked on stock 1.12) with `JUMP wr_inbus`: it
  saves R0..R15, I0..I4, I12 and ASTAT, runs each track's bus inserts in place (slot 1, then slot 2),
  restores them, does `R2 = DM(0x257980)` and JUMPs back to sw `0x1c1ff2`. Nothing branches to either
  address (the routing's 48 branches read with selmap).
- **Heard where.** On the main mix, through the master chain as the track is, and on Overbridge's track
  outputs (the output stage `0x1c244d` reads the same blocks). **Not in the send FX**: the sends took their
  taps from the voice blocks before (an insert reverb's tail is not sent to the send reverb). A tail goes on
  after its notes, and after the track is muted (the routing's ramps are on its input).
- **2026-11-11, the User: "xdelay and fdn8 still dont work as insert".** Until then the pass was the target of
  the engine's call of the output stage (sw `0x1c307b`), after the routing had summed the main bus from the
  dry blocks: remoteui measured on the unit the track's Overbridge stream (SPI records) carrying FDN8's tail
  at ~200x the dry level, the main mix only the dry release. The runner's new step 3k3 (`mainmix`,
  `scripts/sharc_mainmix_step.py`) reproduced it on that build (the main bus equal to the blocks before the
  pass, bit for bit, FDN8 and XDLY at MIX 127) and holds the main bus to the blocks after it.
- **The engines are the send FX's own code.** FDN8's and XDLY's programs have a MODE word: the bus pass
  copies the send FX's words aside, copies an instance's words in (FDN8: 105 words and its 49-word variant
  table; XDLY: 35 words), sets MODE 1 and enters `wr_fdn8` / `wr_xdly` as a leaf call; they run one block
  of the instance and return with `JUMP (M14, I12)`; the bus pass copies the instance's words back, and
  at the end the send FX's. The send FX are unchanged (their runner steps, below), at the cost of three
  instructions a call.
- **Instances** (the User, 2026-11-10: as many as memory allows, never at the voices' cost): **8 FDN8**,
  each its own 512 KB ring (DDR `0x82800000 + 0x80000 k`, the LONG layout's size), **4 XDLY**, each two
  2 MB lines (DDR `0x83000000 + 0x400000 k`, 10.9 s each, as the send XDLY's): 20 MB of the 25.5 MB our
  DDR had free above `0x82680000`. The ColdFire gives a slot an instance when it takes the type (the
  lowest free) and keeps it while the slot keeps the type; a slot that finds none free shows **FULL**
  under M.SEL and is sent as OFF (dry). An instance run by another record or type than last time, or that no
  record claimed in the pass before (2026-11-14, delay leaks: a slot switched OFF or to another type and back
  gets the same instance again, and used to resume its frozen lines, the old tail replayed; `bus.LAST`,
  `PASSN`), starts as a new engine: its words zeroed, its ring or lines set, FDN8's LFO phases at their start, then the
  engine's own switch (FDN8 clears its ring, 32 silent blocks, 21 ms; XDLY reads nothing it has not
  written). Neither instance memory is loaded at power-on.
- **Levels.** The engine gets the track's block x 1/14.125 (a voice's level, as the routing's gain on a
  voice) and its wet comes back x 14.125; MIX: x' = x + (wet - x) MIX. FDN8's knobs are the send reverb's
  struct (PRE, SIZE, DAMP, MOD, HPF, LPF, each / 127); XDLY's: TIME 1 / 127, X 0, TIME 2 / 128, FDBK / 128,
  MOD (the send's HPF) / 127, TONE (LPF) / 127.
- `dnfw.inserts.busref` spells it out; `test/test_inserts_bus.py` holds the DSL model to it bit for bit.

| A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|
| M.SEL FDN8 | PRE | SIZE | DAMP | MOD | HPF | LPF | MIX |
| M.SEL XDLY | TIM1 | TIM2 | FDBK | MOD | TONE | | MIX |

## The FX key on its release, and the overview held (2026-11-17)

The User: "hold longer. and we should not change fx page on press, but on release of the button (and not change page if
held long of course)". Stock 1.12 uses the FX key held: on the FX page the labels read the values while it is down
(measured in the emulator, stock alone). So:

- **FX pressed**: nothing moves. On stock's FX page the press goes on to stock alone, so its value view shows while
  FX is down; on an INSERT page our labels read the values while FX is down (as SYN held).
- **Let go before the key repeats** (a tap): the tap of before, played then. Its press and release go in where the
  panel's own go (stock 0x4011fc8c, as the test channel's keys). So FX 1/3 -> 2/3 -> 3/3, stock's page change from
  any other page, and every popup that a key closes behave exactly as a tap did on its press.
- **Held until the key repeats, then let go**: nothing steps. This is stock's own test of a hold, the one the MOD key
  (the LFO pages) uses. The first repeat comes 24 ticks after the press (0.2 s on the unit; `0x4029f0c8`, then one every
  8 ticks). Measured on stock's MOD in the emulator: a 20-tick press steps, a 28-tick one does not. The first version
  (95a560a2) stepped on any release before one second. On the unit a hold of half a second showed the values and then
  stepped anyway (the User: "currently goes to next page even for long presses"). Found on the unit (2026-11-17,
  through the test channel): the second's mark and the overview worked; the gap was this shorter boundary.
- **Held a second** (121 ticks of the panel's clock): the **overview**, over everything. Let go: it closes, no page
  changes. Any other key or knob while FX is down closes it (or, before the second, cancels the tap and the overview)
  and then does what it does. AMP follows the same rules without the overview.
- **FUNC + FX**: stock's SEND pages, as stock; a stock question takes FX as stock.
- **From another page: on the press** (2026-11-18, the User: "switching to amp and FX page is slower than other
  pages", then: "the switch to next page on release yes. but coming from another page... it on press down"). When
  neither the key's stock page nor a page of ours of that key is up (FX or AMP from TRIG, SYN, ...), the press, its
  repeats and the release go on to stock as they come, as for TRIG, SYN, FLTR and MOD: stock enters page 1 (FX 1/3,
  ENV1/AMP) on the press, and the release steps nothing more, after a tap or a hold. FX held a second there still
  brings the overview; let go, FX 1/3. Already on the key's pages, the rules above hold: the next page on the
  release, a hold never steps. Stock's "Amplitude" is renamed ENV1/AMP where stock makes the page's name
  (`ins_header`), and stock's "FX" before the first draw with no slide after it, so the first frame names the page.
  Measured in the emulator (`scripts/emu_page_keys.py`: the panel UART at the unit's rate, the build's own snapshot,
  a tap of 8 ticks, from the press until the new page has fully left the UART): TRIG -> FX or AMP 240 ms before
  (the press held back, a tap played after the release, the name a draw later), 141 ms now, as FLTR and MOD (and
  stock 1.12). FX 2/3, 3/3 and AMP 2/3, 3/3 (on the release, their names slid in as stock's SEND pages slide
  theirs) stay at 225-235 ms: most of it is the UART carrying a page that differs in about 400 of 1,024 bytes.
  `emu_ins_overview.py` steps 1 and 10 check these rules.

The overview (the User's layout, 2026-11-17): the title bar "INSERTS n/32" (the slots the DSP runs) and "DSP nn%" (the
system meter's D: the last half second's peak; "--" with no reading); tracks 1-8 then 9-16, each a numbers row (the
active track lit) over its slot 1 and slot 2, a cell 16 px wide, in a 3x5 font of ours (stock's labels are wider
than 16 px for four letters):

| cell | the slot |
|---|---|
| lit box, the name dark | the DSP runs it (a slot-1 CHOR / WIDE / JUNO / FDN8 / XDLY at MIX 0 kept before a voice insert in slot 2 too) |
| the name lit | MIX 0: sent as OFF, it costs nothing |
| an outline "FUL", blinking | FDN8 / XDLY with no instance left (FULL: it passes the sound through) |
| a dot | OFF |

Names: FUZ TAP FLD CHO WID HRM FDN XDL SUB DST GAT RNG JUN. The picture is `dnfw.inserts.overview.render`, pixel for
pixel; `csrc/inserts/ovw.c` draws it. Checked: `test/test_ins_overview.py` (the letters and names are the model's),
ship_gate step `insovw` (`scripts/emu_ins_overview.py`, the emulator: tap, value view, all 32 slots, FULL, closing).

### The other page keys' overviews (2026-11-17)

The User: "lets try them all, we can revert what we dont like". The same second's hold on SYN, FLTR, MOD (the LFO
pages) and AMP shows an overview in the same layout (`csrc/inserts/ovw_draw.c`, the picture `dnfw.overviews`):

| key | title bar | a track's two rows |
|---|---|---|
| SYN | MACHINES, MUTED n | the machine (lit box; an outline when the track is muted: global, pattern or solo), its engine (PERC's family over its machine: TRX over BD; PLAITS' and SOPHIE's MODL, ANALOG 2's FLT2, MONOMACHINE's engine) |
| FLTR | FILTERS | FLT1, the filter machine (lit box), FLT2: a dot (ANALOG 2's own FLT2 until 2026-12-20, when the User removed ANALOG 2's filter) (the DN2's FLTR 2 page is the base-width filter, which has no type; the User, 2026-11-18) |
| MOD | LFO POOL n/256, MUTED m | LFO1-4: a mark each, filled when it modulates (stock's DEST, an unmuted route of the record, LFO4's DEST); the routes in use in a lit box, the muted ones beside it |
| AMP | VOICES n/16, C nn% D nn% | the voices sounding (held, or the DSP's per-slot cost over the tail), the track's share of the DSP's frame (our machines: the DSP's per-slot cost; a stock machine: the VOICE BUDGET's table cost of every slot it last owned); the busiest lit |

Names are 3 letters (4 fill the 16 px pitch and run into the next cell): a longer engine name loses its first vowel
after the first letter, else (two digits at its end) its second letter, else its last (STRG STR, SL12 S12). SYN, FLTR
and MOD are stock's keys: stock already steps them on a tap's release and shows their values while held, and every
item of theirs still goes on to stock (measured in the emulator, stock against ours: tap, 0.5 s, 2 s, the release);
the overview only covers stock's value view after the second and closes on the release, which stock takes as a hold.
Up, the overview is redrawn 4 times a second, alone over the glass when the last full draw ended with it on top (the
scope's method), with word fills; the scope and the moving lines draw nothing under it. Nothing runs while none is
up. Checked: `test/test_overviews.py`, ship_gate step `overviews` (`scripts/emu_overviews.py`).

### The VOICE key's overview (2026-11-19)

The User: "a long-press overview on the VOICE button: which tracks are in which mode -- unison, para -- and number of
voices". **Stock 1.12** (measured in the emulator, stock and ours pixel for pixel alike): VOICE's press and its hold
do nothing on the screen (3.3 s held); its **release** opens the VOICE menu (VOICE SETUP), or closes it when it is
open, however long the hold (the main key handler's VOICE case, 0x4005ef80, acts on the item's release bit; FUNC held
there was stock's UNISON toggle, ours opens the RECORDER). No long hold of its own.

**The build** (`csrc/inserts/ovw.c` voice_item, `ovw_draw.c` voice_view): every VOICE item still goes on to stock,
but one. Held a second (the overviews' 121 ticks), the overview comes over whatever is up (the VOICE menu too); it
stays while VOICE is held. Let go: it closes with one full redraw and that release is dropped, so the screen is left
as it was before the press (the menu neither opens nor closes). A tap, or a hold shorter than the second, is stock's:
the menu on the release, pixel for pixel. Another key or knob while it is up closes it and does what it does (VOICE's
release after it is still dropped); one before the second means no overview and stock's release. FUNC held at the
press (the RECORDER) or a stock question: no overview. The VOICE key's LED is untouched (stock's, and PARA's magenta).

The picture (`dnfw.overviews.voice_render`): the title bar "VOICE SETUP" and "DYN n" (the menu's "(n)": the DYN
voices, 16 less every track's fixed ones); the track numbers as the other overviews' (the active one lit); then
three rows a track, 7 px apart:

| row | shows |
|---|---|
| the machine | as SYN's overview names it (MID on a MIDI track; a dot with no machine) |
| the mode | **PAR** in a lit box: ANALOG 2 or JUNO with PARA ON (with UNISON on too: a copy of the chord on each unison voice, since 2026-11-25); **UNI** in an outline: UNISON on; **MON**: one fixed voice; **PLY**; a dot on a MIDI track |
| the voices | VOICES as the menu shows it: **DYN**, or the fixed count; a dot on a MIDI track |

The data is stock's own: VoiceMenuView's draw (0x400282c6) reaches the voice setup through the UI's model
(0x4018ac5a, 0x4003e41a, 0x40030af8); per track 5 bytes, read through stock's getters: VOICES 0x40029054 (+1, a
signed byte: 0 DYN), UNISON 0x40029126 (+2's bit 7 clear), the DYN pool 0x40028ffc. Cost: nothing while it is not up;
up, one draw when it opens and whenever stock redraws under it, no timed redraws (nothing on it moves). Checked:
`test/test_overviews.py` (the model, the C's labels, VOICE's code 50), ship_gate step `overviews`
(`scripts/emu_voice_overview.py`, run by `emu_overviews.py`: stock's menu on a tap and a 0.5 s hold against stock
1.12's own screens; the overview against the model for a project with ANALOG 2 PARA ON, JUNO with UNISON, MIDI, one
and four fixed voices; the release restoring the screen; FLTR closing it; FUNC + VOICE the RECORDER; stock 1.12 as
the negative control).

## RECT, FLNG, FILT and WIDE's AP mode (ported from Optimist, 2026-12-12)

The User's decisions (2026-12-12; `docs/design/effects/fx-ports-plan.md` holds the design, the laws and the proof): three
voice inserts for INSERT 1 and FX 1/3's swaps, and a second mode for WIDE. Optimist (GPL-3.0-only, the User's own),
rewritten in float32 as the others (`dnfw.inserts.ref` spells out every operation, `program` / `post` the code, held bit
for bit by test_inserts_fxports and the runner's inserts 2f and inspost 2c; the references held to Optimist's own C
compiled on the host by test_inserts_fxports_golden, `scripts/gen_fxports_golden.py`).

- **RECT** (type 14, per voice before the filter): DIST's path with a rectifier, u = max(u, c u), c = 1 - 2 p_RECT
  (Optimist's `ifx_drive` IFX_RECT blend exactly); 0 clean DIST, 64 the half wave, 127 the full wave (the octave up);
  FUZZ and DIST run c = 1.0 (bit for bit as before). Page RECT DRIV TONE LOW PGAIN AUTO MIX.
- **FLNG** (type 15, per voice, mono): Optimist's `ifx_fl_side` on the instance's TAPE ring (no new memory). Page DLY
  (the sweep's top, 0.25..5 ms) DPTH (down towards 0.25 ms) RATE (0.05 x 100^p Hz, 45 = Optimist's 0.256 Hz) FDBK
  (0..0.85) MIX; DLY 127 + DPTH 127 is Optimist's own sweep. Not a CHOR mode: CHOR is unchanged.
- **FILT** (type 16, per voice, mono): Optimist's DJ filter (`tflt_block` / `tflt_run`, a TPT SVF): FILT 64 the dry bit
  for bit (off), left a low-pass closing, right a high-pass opening, the cutoff gliding; RESO (default 36, Optimist's
  reso 60) and MIX on its page. **Its field 0 is 16**: the type nibble 0 with bit 4 set (OFF has no AUTO, so that word
  was never sent); the decode is the nibble, or 15 + (field 0 >> 4) when the nibble is 0 and field 0 is not
  (`design.type_of`, `program.type_of`). The saved record does not change.
- **WIDE AP** (WIDE's K5, MODE: HAAS 0 / AP 127, the DSP reads AP above 63): the delayed mid replaced by Optimist's four
  swept first-order all-passes less the mid (`ifx_width`'s difference), at its fixed 0.1 Hz, swept by the DSP's block
  counter (`perc.guard.BLOCKS`); HAAS (K5 0, every record before) is today's WIDE bit for bit. A mode switch starts the
  insert from silence. Its 18 coefficients (72 B) in the post pass's L1 claim (`post.WD_TAB`).
- **Memory**: the pre pass's L1 claim ends at 0x2E3A80 (`design.PRE_CLAIM_END`; 0x2E3A40 until then), the post claim
  starts there. L2: FDN8 0x200AA000 + 0x2C80, pre 0x200ACC80 + 0x2E80 (inserts.asm 11,678 B), post 0x200AFB00 + 0x2000
  (inspost.asm 7,626 B), the post span's end unchanged.
- **Swap levels**: in the table below. **Guard bounds and costs**: the plan's "Guard bounds" (the model's dearest block).

## FX 1/3's swaps (2026-11-28; levels, stock's stages, icons 2026-11-29)

On FX 1/3, knobs A, B and C (stock's BR, OVER, SRR) can each be swapped per track for a voice insert (a long push on the knob opens the list;
`csrc/fxswap/fxs.c`): stock, then DIST FILT FLNG FOLD FUZZ GATR HARM RECT RING SUB TAPE (2026-12-12: RECT, FLNG, FILT
added; INSERT SEL's A-Z order, exactly its 2 x 6 grid). The pick is the sound's wishes
field WT_FX1; all stock removes it. The swap runs in the track's records 4 t + 1 + k (k 0 A, 1 B, 2 C), per voice before
the filter, as INSERT 1 does: the same code, the same cost per type.

**The record** (`ins.c swap_fields` / `swap_words`): the type, MIX 127 (0 when the knob is at 0: the dry, bit for bit),
K1 the knob's value as the track's last voice heard it (`ins_swamt`), the other knobs the type's DEFAULT except:
AUTO on (FUZZ / TAPE field 0's bit, FOLD HARM DIST K6), LEV at unity (FUZZ K6, FOLD HARM K5, RING K4; DIST's 64 is its
unity), SUB's DRY 127 (the dry kept, LEV the amount). 2026-12-12: RECT as DIST (AUTO on, PGAIN 64: `[14, MIX, amount,
19, 90, 64, 64, 127]`), FLNG its DEFAULT (`[15, MIX, amount, 127, 45, 64, 0, 0]`: DLY 127, RATE 45, FDBK 64), FILT
`[16, 127, amount, 36, 0, 0, 0, 0]`: **MIX 127 at every amount** (amount 0 is its low-pass fully closed; 64 is the dry
by the DSP itself). FILT picked from the list sets the stock knob to 64 (`fxs.c filt_dry`: stock's own knob path,
`setValue` on record 301 / 304 / 302, as `rec.c buf_turn` and `vmenu.c` turn a record), since stock's BR / OVER / SRR
usually sit at 0 (a closed low-pass). Measured on a -12 dBFS saw (220 Hz, 100 Hz .. 8 kHz, the
reference, which the SHARC inserts steps hold to the DSP bit for bit), output minus input at knob 1 / 64 / 127:

| | before | after |
|---|---|---|
| FUZZ | +2.9 / +14.1 / +14.6 dB | +0.1 / +0.1 / +0.1 |
| TAPE | 0.0 / +8.3 / +14.1 | +0.1 / +0.1 / +0.1 |
| FOLD | -2.0 / +9.9 / +10.0 | +0.1 / +0.1 / +0.1 |
| HARM | -2.1 / -2.4 / -2.6 | 0.0 / 0.0 / 0.0 |
| SUB | -41.4 / -5.3 / +0.7 | 0.0 / +1.1 / +3.4 (the sub added) |
| DIST | -0.6 / +1.0 / +1.4 | +0.1 / +0.1 / +0.1 |
| GATR | 0.0 / -2.1 / -3.1 | the same (a gate only lowers) |
| RING | -5.1 / -6.7 / -5.1 | -3.0 / -4.6 / -3.0 (ring modulation's own loss) |
| RECT (2026-12-12) | | +0.1 / +0.1 / +0.1 (AUTO on, PGAIN 64) |
| FLNG (2026-12-12) | | -0.4 / -2.9 / -2.0 (the comb's own loss, over one whole sweep) |
| FILT (2026-12-12) | | -4.0 / 0.0 / -8.0 (64 the dry; what the low- / high-pass removes away from it) |

(The 2026-12-12 rows: `scripts/fxports_levels.py`, the same signal and records; FLNG over one whole sweep of its LFO,
5,860 blocks.)

**Stock's stage is left out** (the User: the swap replaces stock's work). **OFF since 2026-11-29 (fxfix, `dsp.BYP_ON`):** with the three call sites retargeted the DSP hung on the DN2 (no sound, no ColdFire frame taken after block 0; the SHARC runner did not show it). Stock's BR / OVER / SRR run again under a swap, at 0 (fxs_frame holds their cells); the entries below stay in inserts.asm, unused, until the cause is known. The chain (sw 0x1c8ef1) calls stock's BR
(sw 0xb8251b), OVER (0x1cdb56) and SRR (0xb8265b) for every voice slot every block, at any value (OVER's soft-clip loop
runs at 0 too). Their three calls (sw 0x1c9459, 0x1c95c9, 0x1c95b4, each `CJUMP (DB)` in a loop counting the slots in
R15) are retargeted to entries at the start of inserts.asm (`design.BYP_SITES`, `BYP_SW`, `program.bypass`): the slot's
track (the slot map) with that swap's record sent returns at once, as the stage would; otherwise JUMP to the stage,
stock bit for bit (`stockout`). A picked swap's record is sent at every value (MIX 0 at 0), so stock's stage never runs
under a swapped knob.

**The other fixes:** FUZZ with no gate starts its gate gain at 1 (as DIST; it crept up from 0 on every fresh state and
never rested on silence; INSERT 1's FUZZ with no gate too: no 10 ms fade-in on a fresh start); FOLD's SYMM 64 is no bias (`design.FD_SYMM_ZERO`; 0.5 left +0.0079, a DC tail), INSERT 1's
FOLD included (its bias moves by -0.0079 at every SYMM). `fxs_frame` does nothing while no track has a swap (0.73 % of
the ColdFire on the DN2 before).

**The page:** a swapped knob draws its FX's icon (the User's eight drawings, `dnfw.fxswap.icons`, 17 x 17, 16 steps
of the value; 2026-12-12 three more, waiting for the User's OK: RECT a sine over its zero line whose negative half folds
up, FLNG the comb's notches deepening, FILT a flat line at the middle step, a low-pass closing below it, a high-pass
opening above; `scripts/gen_fxs_icons.py` -> `csrc/fxswap/fxs_icons.h`, 11 drawings) in place of stock's BR / OVER / SRR
drawing, after stock's page (`fxs_draw`, a column word at a time). The list moves a row every 3 counts of its knob
(the leftover kept 2 s, dropped on a turn back), stock's integer knobs' rate; to be checked against the counts a
detent sends on the DN2 (`fxs_kseen`).

## Saving (with the sound, 2026-12-22)

The User (2026-12-22): "a preset, unless i am wrong, load/set the whole track". Until then the inserts were kept per
project slot (below), so a preset load left them as they were, while ENV2 and FX 1/3's swaps, fields of the sound's
wishes record, followed it (measured: `scripts/emu_preset_load.py`, cases 0-2, on the batch build 5d46123a: stock's list
loads the preset into a preview sound of its own through the stored -> live loader `0x400dd34e`, and its YES copies that
sound's 1,163 bytes over the track's through stock's memcpy; our hooks carry the record both times).

Now the track's INSERT 1/2 are a field of its sound's record too, **`WT_INS` (0x001C)**: 17 bytes, version 1, then each
slot's 8 bytes as the project record kept them (type, MIX with AUTO in bit 7, the type's K1..K6 with TAPE's PGAIN in their
bit 7; an OFF slot all 0). No field = both OFF, so a sound with no insert stays stock's byte for byte. The live values stay
`ins.c`'s; `csrc/inserts/snd.c` keeps the two in step from the UI pass (`page.c` `wr_poll`, beside `fxs_poll`):

| what happens | the inserts |
|---|---|
| the track's sound changes (a preset loaded, a kit loaded or changed, a project loaded, a paste, INIT): its field is not what was last seen for that track, or the track's sound is another address | the track takes the field (`ins_track_set`: no field = both OFF; the other types' knobs back to their defaults, the last trig's locks forgotten), unless it holds it already |
| an edit (the knobs, INSERT SEL, a host's WISHES EDIT: `ins_edits`) | written into the sound's field 0.1 s after the last edit; a kit change before that writes it into the kit left |
| a save of the sound (SAVE to a preset, a kit, the project; stock's saver -> `table.c` `save_link`, `ins_field`) | the stored record gets the track as it is then |
| stock busy with the project (a LOAD under way, NEW writing, a recall held) | nothing until it is done; then every track takes its sound's field |
| a sound whose record is still being read from the +Drive | left until it is read |

**Old projects.** The project record below still exists (the send pages' second page rides in it, and an older build reads
the inserts from it) and is written as before, with a mark, `'SND1'` (word 77). A record without the mark is an older
build's: when it is loaded (a LOAD, the power-on's working copy), its inserts, as the track holds them after the load (an
old INSERT 2 moved first, as before), go **once** into every kit's sound of that track that has no field yet, the 129 kits
in RAM (`ins_snd_import`), as the matrix imports the stock LFO DEST once. A record with the mark is never imported: the
sounds' fields are the truth, and the track, which `store.c` still sets from the record at the load, takes its sound's
field at the next pass. A recall (Overbridge) keeps the recalled sounds' fields; its insert bytes are not imported. P-locks
of the insert knobs (patterns, stored ids 211..217) are unchanged.

Gate step `presetload` (`scripts/emu_preset_load.py`): a stock preset over a track with ENV2, swaps and inserts (all
cleared), a preset carrying them (all set), the control, an edit written into the sound and SAVEd with it, an old
project's record imported into every kit. Host tests: `test/test_ins_snd_c.py`.

## Saving (with the project)

The User (2026-11-10): "works with project save". Stock has no record to hold them (16 tracks x 2 slots
x 8 values), so, as the per-project pools, they keep their own per project slot on the +Drive
(`csrc/inserts/store.c`), following stock's project code:

| stock does | the inserts |
|---|---|
| writes a project slot, `0x40040190(project, slot, cb)` (SAVE and SAVE AS write the slot and the temp slot 128; LOAD, NEW and the OS's autosave the temp slot) | the record of that slot is written from what they hold (hooks.S `ins_pj_write_hook` notes the slot; the UI pass writes) |
| LOAD of slot p (pools' hooks) | record p's values (none: every slot OFF), then record 128 written |
| NEW (into slot q) | every slot OFF, written as record 128 (and q's) |
| - | an edit by the knobs: record 128 written 2 s after the last |
| power-on (stock's working state) | record 128 if it was written for the project stock came back with, else that project's record, else every slot OFF |

Record p (0..127 the projects, 128 the working copy, as stock's temp slot): sectors `0x5ff000 + 2 p + c`
(v0.69.1; `0x6e0400 + 2 p + c` until v0.68.1, copied once at power-on: `store.c` `move_once`, its mark
`0x5ff102`, gate step `insmove`),
two copies, one sector each ('DN2I', version 1, p, sequence, the 32 records as type, MIX, the type's six
knobs, a check); written into the older copy, the newer whole copy read: a write cut by power-off leaves
the one before. Between the pools' lists (to `0x6e02ff`) and the library's index (`0x6f0000`). A record
keeps only the type's own knobs: after a LOAD the other types' knobs of a slot are their defaults. The
hook's site is checked byte for byte (`4fefffcc48d77c1c`, then `246f0040286f0038262f003c`); no stock branch
lands inside its 8 bytes (objdump of 1.12's section 3: the references are the calls at `0x400402ba`,
`0x4004034a`, `0x40042ec0` and the branch at `0x40040294`, all to its entry). ERASE MOD DATA does not erase
these sectors yet.

**Record 128 belongs to one project (2026-12-05).** On the DN2, TAPE on T2-T5 came back on a 16 FM TONE project that
never had them. Stock's power-on restores its working state from its own banks (sectors `0x40000` / `0x48000`,
`docs/research/storage/project-pools-research.md` "The temp slot (128)"), not from the temp slot, and that state can
be another project than the one record 128 was last written for: a crash before stock wrote its state, a LOAD in
stock 1.12 or a Multitone guest. So every record carries the project it was written for, word `W_FXP + 6`:
`'OWN'` and `ACTIVE_PROJECT`'s byte (`0x405ce899`, -1 for an unsaved project; older builds wrote 0 there and ignore
it). At power-on record 128 is loaded only when its owner is the project stock came back with; otherwise that
project's own record (its SAVEd inserts), otherwise every slot stays OFF. PERFORM (`perf.c`) and the pools
(`pools.c` `smp_pl_boot`) key on the same byte. A record 128 written before (no owner) is refused once. Writing
record 128 only when stock writes its temp slot was weighed and rejected: stock's unsaved edits survive a power
cycle (LFO4, 2026-09-26), so the inserts' unsaved edits would be lost at every power-off while stock's stay. Not
told apart: the same slot with other contents (two unsaved NEW projects; stock's state older than our unsaved edits
of the same project). Gate step `insowner` (`scripts/emu_ins_owner.py`).

## The guard: the inserts never cost a voice

The User (2026-11-10): the bus inserts "should not affect voices"; the same rule is applied to every
insert. Until now the insert passes ran in the stock tail the guard measures, so a heavy insert lowered
the voices' LIMIT from the next frame on (and a sudden one could run past the frame first). Now
(`dnfw.perc.guard`):

- each pass measures its own time (`INS_T0`, `INS_ACC`, `EMUCLK`), and the stock tail is measured without
  it: the voices' LIMIT is as if no insert ran;
- each insert, before it runs in a block, checks it is expected to end before **INS_DEADLINE = P - TAIL -
  P/8** cycles after the frame's start (the frame less the guard's margin and the stock's own tail), with
  its type's bound (`design.COST`: the runner's cost of one unit x 1.5, the DDR-heavy x 2; FDN8 charged by the block it will run since 2026-11-12, evening (`bus.fdn8_bound`): 60,000 while it clears its ring (a new owner, then 32 blocks; 1.2 x the clearing block's 49k on the shared scale), 34,200 after (1.2 x the steady 28k); 64,000 on every block in r11f, where the unit's skips rose 1,579 -> 40,041 a minute on pattern A09; 32,000 before that, under the clearing block),
  XDLY 20,000, CHOR 13,000, TAPE 8,200 ..; 2026-11-14, the loops made cheaper bit for bit: FDN8 23,400 (1.2 x its dearest
  steady block), XDLY 19,100, TAPE 7,300, FUZZ 4,800 ..., and the post pass's CHOR 11,400, JUNO 5,700 (insmf), docs/design/dsp-load/dsp-perf.md); one that would not end in time is left out of that block (the
  sound passes dry; its state kept; `INS_SKIPS` counts). Until a frame is measured (and in the runner,
  whose clock stands still) every insert runs.
- **2026-11-12, the hold (`guard.ins_gate`, `program.smooth`; main, after the unit's skips 1,579 -> 40,041 a minute on
  A09, each a wet / dry toggle of a sounding voice's insert, likely clicks):** a per-voice insert (the pre pass, and a
  moved slot 2) once refused stays out until it has fitted `INS_HOLD` (64) blocks in a row, ~43 ms, instead of coming
  back the next block. The block it goes out, the dry gets the last block's wet - dry difference at its last sample,
  fading to 0 over the block; the block it comes back, the wet gets dry - wet at its first sample, fading likewise
  (a step of 0.40 became 0.02 on a 220 Hz sine). One gate around the type's code, its bound from `COST_TAB`; the
  instance's out count and its last difference are words 2 and 3 of its aux words (`design.AUX_WORDS`, with AUTO's
  powers). A deadline of 0 (the runner) admits every block, so nothing changes there; `INS_TESTCLK` stands in for
  EMUCLK in the model's tests. The post pass (CHOR WIDE JUNO; the User: "juno in any insert => bad") holds the same
  way, L and R each smoothed (its aux and gate words in the Monomachine L2 scratch, `design.POST_AUX_L2`; its code
  from 0x200afa00, the arbiter). JUNO admitted every block is clean at its block edges (postref, a sine: the second
  difference at the edges as inside). The bus pass (FDN8 XDLY) holds the same way but fades as opt-host's
  `ins_fade` (its parked branch claude/insfade-wip): a refusal still within P/16 past the deadline runs the unit
  once more and `blend`'s MIX ramps to 0 over that block (it ends on the dry sample), back in it ramps up; past the
  grace it is out at once. MIX x g with g exactly 1.0 when not fading: the sound as before. One gate and one blend
  for both units (insbus.asm ~4.1 KB of its 4.2). A moved slot 2 still has the bus pass's own admit around it
  (MV_COST) besides the pre pass's hold inside.
- **2026-11-12, silent slots (`program.quiet`; opt-host's measure on A09: a per-voice insert runs on every slot the
  slot map gives its track, sounding or not; T9 owned slots 2..15, so its DIST ran 14 times a block, ~75.6k asked
  against ~70k of room):** a per-voice instance skips its block when its input is all exact zeros and its quiet mark
  (`design.QUIET_L2`) is the change word + 1: its last run had all-zero input, left all-zero output and its six state
  words and AUTO's powers as they were, under the same records. Running it again would give the same zeros and the
  same state, so the skip is bit-identical (the model runs it too; every test and runner step against the
  references holds). A type whose state moves on silence (TAPE's wow and hiss, RING's and GATER's phases, a gate
  still smoothing) never qualifies until it rests: DIST rests ~250 blocks into silence (its gate smoothing reaching
  its fixed point). Model: 14 slots on one DIST track, one sounding: 50,508 steps a block, 8,167 once at rest.
  Runner: the inserts step's 14-slot case (300 blocks). The gate's counts by type are opt-host's `INS_TSKIP`
  (`count_skip_r`): a refused block under its type, a held-out one under 14, a faded one (the bus) under 15.
- **2026-11-11 fix (`guard.ins_start`, `INS_DLP`):** INS_DEADLINE leaves room for the WHOLE stock tail, but only the
  pre pass and a2f run at its start. The post pass runs at the FX sends and the bus pass (FDN8/XDLY) just
  before the output stage, with most of the tail already done, so it was counted twice. The unit's
  telemetry showed it: the bus inserts passed through for thousands of blocks at a 60 % frame, no voice
  skipped. Each pass's deadline now adds back the stock's time done since our voices and before the pass,
  `INS_T0 - OURS_END - INS_ACC`, held to 0 .. TAIL - REST_OUT. REST_OUT is the stretch from the bus pass's end
  to the frame's busy end (the output stage), measured like TAIL. It is always kept in reserve, because
  TAIL can read low: its readings over 0.7 P are not taken. The runner's `insdl` step (moving clock, idle_load's
  AFTER moved, so TAIL is measured) shows the old rule skipping both bus inserts in every block with one
  ANALOG2 voice and the frame ending at 54 % of P; numbers in the step's report.
- Measured on the unit (b5diag): LIMIT about 355,000 and the rest of the DN2 about 43,000 a block, so with
  P about 592,000 the inserts have about 120,000 before the deadline when the voices use all of theirs
  (about three FDN8 at their bound), more when they do not. An FDN8 left out of a block is a gap in its
  tail (a click): the price of never costing a voice.
- **OPEN, 2026-12-19: the block the inserts start in can pass the frame** (measured on the SHARC runner with the clock fed,
  scripts/sharc_rift_frame.py, the cases "frame: start"; not a matter of RIFT's, our own machines do it alone). 16 voices
  struck with every knob up in the very block where TAPE on 16 tracks, CHOR on 8 and FDN8 and XDLY on the buses start, every
  send up, as a pattern or kit change does whose first step plays:

  | 16 voices of | The longest block, of the frame | Our voices end at (limit 0.439) | The inserts in that block | In the next |
  |---|---:|---:|---:|---:|
  | MACHINEDRUM (P-I) | 1.049 | 0.427 | 117,438 | 20,566 |
  | MONOMACHINE (VO-6, DENS) | 1.042 | 0.420 | 117,434 | 20,545 |
  | both, 8 each | 1.054 | 0.432 | | |

  One block each time; the one after it is back under 0.9. The voices hold their limit: it is the inserts. A fresh instance's
  first block costs more than its type's steady one (TAPE clears its 4 KB ring in it), and the guard lets it in at the steady
  charge (`design.COST`: TAPE 7,300). FDN8 already has a charge of its own for its clearing blocks (`bus.fdn8_bound`): the
  likely fix is the same for the others, a fresh instance's charge read by `guard.ins_gate`, so that the start spreads over
  as many blocks as it needs. Not fixed here.
- **2026-11-12 (round 13): what the unit says about the refusals.** On r11f the User's pattern A09 lost an insert on
  ~43 % of blocks (about 1.6 a block while T9 played) with our frame at 7-10 % of P, and the unit cannot read the
  guard's words (PEEK reaches ColdFire RAM only). So the DSP now reports them itself:
  - **per type** (`guard.INS_TSKIP`, L1 `0x2E1700`, 16 words): every block `ins_admit` leaves out, under its
    type (0..13, `design.NAMES`; a moved slot 2 under its own type); words 14 and 15 kept for the inserts' own gate
    (opt-inserts: held out, faded). Cumulative. The model never counts. **Since 2026-12-12 (fx-ports):** words 1..15
    are types, min(type, 15) (14 RECT, 15 FLNG and FILT); a refusal (2) or a fade (4) counts in INS_SKIPS and under its
    type; a block held out (3) counts in word 0 only (never sent: the idle packet's unit 42 carries STEALS) and no
    longer in INS_SKIPS, so `skips.c` does not take it for an A2 filter voice left dry;
    the ColdFire's `csrc/meter/skips.c` sums words 1..15.
  - **each pass's least room** (`guard.INS_ROOM`, after them, 4 words): `INS_DLP - (EMUCLK - MARK0)` as each pass
    starts (`ins_start(p, k)`: 0 the A2 filters, 1 pre, 2 post, 3 bus), the least since the last idle packet
    (`0x7FFFFFFF`: none seen). Negative: the pass started past its deadline, so all its inserts are left out.
  - **The way out:** the idle packet's units 42..57 (the counts, low 16 bits), 58..61 (each pass's least room, as
    `(room + 2^19) / 16` held to 0..0xFFFE; 0xFFFF none; the DSP's words reset after each packet) and 62 (TAIL /
    16). The ColdFire keeps the counts (`smp_ins_tskip`), the least room until DIAG reads it (`smp_ins_room`) and
    TAIL (`smp_ins_tail`). **DIAG** (link command 24) adds, after its words: 8 words of counts (two a word, type
    2k low, 2k+1 high), then rooms a2f | pre << 16, post | bus << 16, then TAIL / 16; reading DIAG resets the rooms.
  - Checked in the runner's `insdl` step: TIGHT's counts add up to `INS_SKIPS`, under FDN8 and XDLY only.
    `DNFW_INSDL_STUDY=1` runs the study instead (each insert type on ANALOG2 and the JUNO engine, the stock's tail
    raised by `DNFW_INSDL_EXTRA` cycles): numbers in its report.

## JUNO's and CHOR's taps through L1 (2026-11-12)

A tap's reads in a block (JUNO's four a sample, CHOR's two) lie in one span of its ring that the block does not
write (the ring is written after the taps). When that span does not wrap and fits, `post.span` (a leaf
subroutine) copies it once to `post.LINE`, 0x2e5400 (the Monomachine render scratch's IN: the arbiter's
transient 512 B, dead during this pass), and points the tap's ring base there: its inner loop is unchanged, the
same words are read, so the same output (`test_inserts_post`, `test_jsend` against the references; the runner's
inspost, jsend and insall steps). The JUNO send (jsend) takes the same path. Model, shared scale (instructions +
4 L2 + 10 DDR), one voice / 16: JUNO 8,197 -> 6,680 / 104,212 -> 79,990; CHOR 5,546 -> 5,326 / 61,796 ->
58,226. WIDE reads each word once: unchanged.

## Cost, two slots (2026-11-10)

The SHARC runner, each pass called alone (instructions a block; every access charged alike, so DDR's
extra cost on the unit is not in these):

| pass | case | cost |
|---|---|---|
| before the filter | every slot OFF (32 lookups, and the unpack check) | 2,145 |
| | FUZZ / TAPE / FOLD / HARM on 1 voice | 4,967 / 6,605 / 5,345 / 4,299 |
| | the same on 16 voices | 47,312 / 73,520 / 53,360 / 36,624 |
| after the pan | every slot OFF | 1,931 |
| | WIDE 1 / 16 voices | 4,162 / 37,627 |
| | CHOR 1 voice: 1 / 16 slots; 4 voices: 1 / 16 slots | 5,012 / 51,227; 9,679 / 125,899 |
| the track's bus | every slot OFF | 1,091 |
| | one FDN8, clearing / steady (the words swapped in and out included) | 11,210 / 19,194 |
| | one XDLY | 7,909 |
| | 8 FDN8 + 4 XDLY, steady | 161,167 |

A second slot costs what the first does. With every insert OFF the three passes add about 3,300 a block
to the one-slot build's 1,800.

## Checked, and not

- SUB, DIST, GATER, RING on two slots (ins47, 2026-11-10; tests in the session's scratch
  `ports3/ins47/test_ins47.py`): the DSL model equals `dnfw.inserts.ref` bit for bit over 260 blocks (the
  four in slot 1 and in slot 2, the same type in both slots of a track, DIST into FUZZ, TAPE into SUB, slot 2
  alone, types switched in either slot, knobs moved, tempo changes, clock words PLAY / jump / STOP, loud,
  quiet and silent input, the slot map rotating with a track on two voices); two GATERs in one track's
  slots keep their own phases; SUB peaks at f/2 and f/4, RING is the voice times its sine, DIST's shape
  follows the peak (x 10 in, x 10 out), GATER's steps at 120 and 150 BPM and the clock word, each in slot
  1 and slot 2; types the pass does not run (CHOR WIDE FDN8 XDLY, 13..15) untouched; builder subsets.
  `test/test_inserts.py`, `test_inserts_post.py`, `test_inserts_c.py`, `test_inserts_bus.py` pass. Not
  checked: the SHARC runner (step `inserts` covers the tree's four), the unit, the ColdFire page in the
  emulator, a clock word from the ColdFire (none is written).

- `test/test_inserts.py`: the DSL model equals `dnfw.inserts.ref` bit for bit over 120 blocks (two
  FUZZ tracks, knobs moved, the gate, one switched off and on, MIX 0, loud input); tracks with no
  insert, OFF, or a type not built untouched; every insert OFF leaves every buffer.
- SHARC runner step `inserts` (`scripts/sharc_inserts_step.py`), real blocks of the build with PERC
  voices sounding:
  - every insert OFF: every track buffer after the pass is the buffer before it (30 blocks);
  - FUZZ on two tracks: every buffer after the pass is the reference's (40 blocks), the others
    untouched;
  - the pass's cost alone (above).
- `test/test_inserts_post.py`: the post pass's DSL model equals `dnfw.inserts.postref` bit for bit over
  90 blocks (WIDE and CHOR on tracks 1, 2, 5, 16, the slot map rotating them over six slots, track 2 on
  two, knobs moved, one track WIDE -> CHOR, a pre insert's track untouched), every register back.
- SHARC runner step `inspost` (`scripts/sharc_inspost_step.py`), real blocks of the build with PERC voices
  on five slots: every insert OFF leaves every block and register (24 blocks); WIDE and CHOR as the
  reference, bit for bit, with the slot map rotating (40 blocks); the pass's cost (below).
- 2026-11-10, two slots and the bus inserts (sophie-v047-os112-inserts2):
  - `test/test_inserts.py`, `test_inserts_post.py`: the same, with 32 records, both slots on one voice
    (FUZZ into FOLD, TAPE into HARM, WIDE into CHOR), slot 2 alone, the packed values through the DSP's
    unpack (and only on a change);
  - `test/test_inserts_bus.py`: the bus pass's model equals `dnfw.inserts.busref` bit for bit over 70
    blocks (FDN8 half wet, XDLY wet only, FDN8 then XDLY on one track, a FULL slot, an XDLY instance moved
    to another track and started fresh), the send FX's words and every register back, the instances' DDR
    holding the sound and the send reverb's ring untouched; an XDLY and an FDN8 that went OFF (no walk), then
    unclaimed (a walk without them), then back with silent input give exact zeros (the runner's insbus 2b too);
  - `test/test_inserts_c.py`: ins.c compiled for the host: its packed words are `design.pack`'s, its
    instances given out as the DSP expects, a FULL slot sent as OFF, an unknown type read as OFF;
  - SHARC runner (the build's assembled code): `inserts` (the values sent packed, the pass's own unpack),
    `inspost`, `insbus` (as the test, 70 blocks, bit-exact; every register and the send FX's words back),
    `fdn8` and `xdly` (the send paths still stock's and the references', bit for bit), with decode, guard,
    rotate, stress, tdm, mnm, frame: 101 checks PASS; the control (rr-v0.47-ours-1.12) 46 PASS, every one
    of them passing here too;
  - `scripts/gate_hwrules.py` (now also over FDN8, XDLY, the bus pass and the output call's site): PASS;
  - the ColdFire emulator: the build boots from reset to 800 M instructions with its own DSP image, no
    fault; the three FX pages, FDN8 and XDLY on them (screens in dn2mk2-scratch/inserts2/png);
  - not checked: anything on the unit (the DDR cost, the bus blocks' level, the save hook on a real
    +Drive, the guard's deadline at work), a project saved and loaded in the emulator.
- On the unit (b5 d071dbc, sha `f7cc86f3...`, 2026-11-09): CHOR and WIDE work, so the stereo blocks are
  where the readers read them. Not checked: the cost on the unit,
  the values' packets on the unit's link, the page turning values in the emulator beyond what its
  screenshots show.
