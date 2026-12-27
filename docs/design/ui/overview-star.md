# The overviews' star: tracks that cannot play 16 voices (2.1)

The User, 2026-12-26: in the SYN overview (SYN held a second) and the FILTER overview, a star next to the track
number of a track whose machine cannot play 16 voices. Picked: **"Fixed star + blink when short now"**.

## What it shows

| star | when |
|---|---|
| none | 16 voices of the track's machine fit at its init sound, and with the track's settings in this project |
| steady | the machine cannot play 16 voices at its init sound (a fixed property of the machine) |
| blinking | the machine can at its init sound, but with this track's settings now (its choice, filter, inserts, FILTER 2) and the project's send FX and bus inserts, 16 voices do not fit |

A machine with the steady star stays steady (it never blinks): otherwise, with main's numbers, every starred
machine would blink all the time and the steady star would never be seen (no setting makes a starred machine
cheaper than its init sound: JUNCTION's init panel is already its cheapest; the other RIFT asks are one number a
type). **Open for the User:** blink a steady-star machine as well when it is short now (a one-line change).

## Where it draws

`csrc/inserts/ovw_draw.c`, after `layout()` in `syn_view` and `flt_view` only: a `*` (the 3x5 font's star,
`src/dnfw/font3x5.json`, added to the overviews' characters) at x+12..x+14 of the track's number row (rb..rb+4).
The numbers are centred at x+4..x+10 ("16") or x+7..x+9 ("1"), so the star never touches them. On the active
track's lit box it is drawn unlit, as the number. Blinking: the existing `BLINK_TICKS` half second (the
inserts' FUL), drawn in the on half only. `dnfw.overviews` gets the same star (`render(..., stars=)`), pixel for
pixel.

## What it reads, and how it decides

`csrc/load/load.c load_ovs(t)`: 0 none, 1 steady, 2 blinking. (2.1, the User 2026-12-26) The steady star is the DN2's
own count: a machine whose init sound plays fewer than 16 voices on the DN2 (`src/dnfw/load/voices.csv`, the ONE table
of measured counts, `dnfw.load.voices`; the same table gives MACHINE SEL's "MAX n" and star). The blink's test is the
lists' own (`load_fit`, MACHINE SEL's
"N VOICES" tag and its star, `dnfw.waverider.msel.stars`): **16 x a voice's price > LOAD_AVAIL** (296,650 cycles,
`table.json` "avail": the frame guard's room for our voices, 310,000, less the measured fixed work), less, for
"now", `load_fx` (the send FX, the bus inserts, FILTER 2 ON's fixed part). All 16 slots are the track's in that
test, so no other track's slot is counted.

- **Init sound (steady):** `dnfw.load.voices.steady()` (`dnfw.load.ovstar.steady`) -> `load_ovs_def[64]` (in the load
  header, `dnfw.load.c_header`): the types whose DN2 count at their init sound (one track alone, the guard on, the
  bench's `bench_plus.py`) is under 16. A machine with types (MACHINEDRUM, SOPHIE, PLAITS, DRUM, MONOMACHINE, JUNCTION)
  is counted at its init type (the User, 2026-12-26). A machine whose row is still '?' has no star until its count comes.
- **RIFT's machines:** the kit load check gives them no price (their notes are the frame guard's alone:
  `track_cost` returns 0). Their price is the frame guard's ask of a strike (`dnfw.rift.asks.floor_of`: by type,
  JUNCTION by its init panel) where the machine has an ask of its own; FASCIA, SPALL and CONTACT ask only the
  guard's shared FLOOR (30,000), which is not their cost, so theirs is the measured dearest strike on the table's
  scale (MACHINE SEL's star cost). Kept in `load_ovs_own[64]` for "now". (2.1, the User 2026-12-26: "Cap prices at
  the DN2 count") A RIFT machine the DN2 plays 16 voices of at its init sound (`voices.csv`) is capped at
  `avail // 16` = 296,650 // 16 = **18,540** (`dnfw.load.ovstar.cap`, `own_prices`): at the init sound alone
  `voice_extras` is 0 and `load_fx` is 0, so 16 x 18,540 = 296,640 <= 296,650 never blinks (18,541 would: 296,656);
  the 0.15 margin is inside the table's prices, `load_ovs` adds none. Capped: ORGAN 32,000, LIGATURE, CONTOUR and
  STRATA 30,000, SPALL 20,620, CHORUS 71,000, all to 18,540. A filter, an insert, FILTER 2 (its TYPE, and ON's fixed
  part in `load_fx`) or our send FX still add on top, so such a track still blinks. Every other machine keeps load.c's
  own price; `ovstar.check_counts` stops the build if one the DN2 plays 16 of would blink at its init sound.
- **Now (blink):** our machines: `load_voice[t]`, which `load_poll` already works out every UI loop (`track_cost`:
  the machine's current choice, its filter, INSERT 1 and the swaps, FILTER 2 by TYPE); RIFT: `load_ovs_own[type]`
  plus the same filter / insert / FILTER 2 prices (`voice_extras`, taken out of `track_cost` unchanged).
- **Never a star:** stock's machines and MIDI (the check never refuses a stock note; stock renders its 16 voices
  itself), a type with no measurement (FLEX), no kit.
- **Wide machines (64..95):** MACHINE SEL's own star (`msel_mstar`, set at power-on by `mgenie.c fill3`) as the
  steady star; no blink (the ColdFire has no price for them).
- The VOICE BUDGET setting does not change it (with the budget off the guard skips voices instead).

What this does not model: the guard's FLOOR kept free for the last voice, and the DSP's live room
(`smp_room_now`): the star is the static verdict, like MACHINE SEL's, never the live load.

## Cost per pass

Nothing while no overview is up. Up (4 redraws a second): 16 x (one type byte, one table byte, one `u16` read,
a multiply and a compare); for a RIFT track also its filter / 4 inserts / FILTER 2 lookups. Under 1,000
instructions a redraw; no state kept.

## The steady star with the DN2's counts (main 8cdf310f, 2026-12-26)

| type | machine | DN2 count at init (published) | star |
|---|---|---:|---|
| 53 | SOPHIE (KICK) | 13 (12) | steady |
| 18, 19, 20 | FM+ STAT, FM+ PAR, FM+ DYN | 11 (10), 8, 11 (10) | steady |
| 36, 38, 40 | FASCIA, SILT, JUNCTION (KICK) | 2, 9 (8), 6 | steady |
| 37, 39, 41, 42, 43, 44, 47 | ORGAN, LIGATURE, CONTOUR, SPALL, CONTACT, CHORUS, STRATA | 16 | none |
| 5, 6, 51, 52, 54, 55, 56, 57, 58, 8-13 | MACHINEDRUM (TRX-BD), MONOMACHINE (SID 6581), ANALOG, DRONE, TB-303, PLAITS (WS), DRUM (KICK), JUNO, TRX-SD, the sample machines | 16 | none |
| 17, 4 | BOUNCE (not measured), MIDI (no DSP voice) | 16 | none, never a MAX |
| 64..95 | wide machines | their row's count (MSEL_WIDE_STAR): digikit's PLUCK 4, PD/ANALOG/BD and TERRAIN 16; a word not in the table: the star alone | |

The bench kits' louder sounds (ORGAN 12, LIGATURE 13, CONTOUR and STRATA 14, SILT 4, FASCIA 3 at its defaults, JUNCTION's
kick panel 5) are TYPE.BENCH place rows: the page lists them, they never set MAX or the star.

Blinking examples (none measured on the DN2; from the table): SPALL (20,620) and CHORUS (71,000) at any sound, though
the DN2 plays 16 of each at init (the blink keeps the kit check's prices; claude/f2price owns them); CONTACT (3,943)
with a filter and FILTER 7 (+3,781, +12,759); any of ours at 12,000+ with one insert (+2,673 .. 7,024) or FILTER 2 (+6,652 .. 12,759); SOPHIE (17,555)
with FDN8 on the reverb send (budget less 17,364).

## The lamp lists (the User, 2026-12-26: users pick the 16-voice-ready lamps)

The same steady star, per machine, where a release's lamps are listed, from the same table (never a list kept by
hand: another agent is retuning the guard's estimates, so the starred machines will change):

- `tools/dn2lamps.py lamp_short16(lid)`: a lamp's machines with the steady star, by the names its "adds" line uses
  (`dnfw.load.ovstar.steady`; a lampised wide machine by MACHINE SEL's star, as the firmware). Packed beside the lamp
  in its `.info.json` as `"short16"`, so each release's row in `wishes/wishes.json` carries it (`scripts/wishes_lamps.py`
  INFO_KEYS). With the DN2's counts (2026-12-26): WISHES: SOPHIE; DN2MK2: FM+ PAR, FM+ STAT, FM+ DYN; RIFT 1: FASCIA;
  RIFT 2: SILT, JUNCTION; DIGIKIT: PLUCK; the others none.
- The builder page's lamp checklist (`site/builder.html iChoose`): a `*` after each such machine in the lamp's line,
  and "* cannot play 16 voices at its default settings." under the list when any has one.
- Multitone's Lamps tab (`site/parts/lamps.html`, Multitone branch `claude/ovstar`): a lamp's genie list stars the
  genies named in its release row's `short16` (the lamp of that id and version), with the same line under them.
  Wishes shows it once its Multitone pin includes that commit.

## The split lamps (the User, 2026-12-26: "lamp and lamp*")

FM+ and RIFT ship as 16-voice lamps and starred lamps (`tools/dn2lamps.py split_lamps`), grouped by the steady star at
build time (the DN2's counts, the User 2026-12-26: "follow the counts"); a group past one lamp file (128 KiB) goes on in a second or third lamp of it, the machines in their base
order. Ids new in 2.1 (`fm16`, `fmx`, `rift16`, `riftx`, `riftxb`, ... as the counts need them; the 2.0 lamps were `dn2mk2`, `rift`,
`rift2`), version 1.1.0 (the lamp ABI, build 0). A machine keeps its type, so a project finds it in whichever lamp
holds it (`test_every_split_machine_type_lives_in_exactly_one_21_lamp`). `scripts/wishes_lamps.py RELEASE_GROUPS` names
the families; `RELEASE_LAMPS` is worked out from them when first read. With the DN2's counts (2026-12-26):

| lamp | name | machines |
|---|---|---|
| rift16 | RIFT | CONTOUR, SPALL, ORGAN, STRATA, CONTACT, CHORUS, LIGATURE |
| riftx | RIFT* | SILT, JUNCTION |
| riftxb | RIFT* 2 | FASCIA |
| fmx | FM+* | FM+ PAR, FM+ STAT, FM+ DYN (no fm16: every FM+ machine has the star) |

A new count in `voices.csv` changes these by itself: nothing here lists machines.

## What is in a lamp (the User, 2026-12-26)

- A lamp file's descriptions are read from its bytes (`dnfw.waverider.lamp.contents`; Multitone's
  `DN2Lamps.contents` in `mt/multitone-lamps.js`, the same reading, held equal by
  `test_the_pages_read_a_lamp_files_contents_as_python_does`): kind, type, the name the DN2 shows, a wide machine's
  number.
- A lamp's info carries `star16`: its starred machines by those names (`lamp_star16`), beside `short16` (the names of
  its "adds" line).
- The Manager's Lamps tab: each installed lamp's machines under its name, read once with LAMPS STATUS op 3 and kept
  (starred from its release row's `star16`); a picked file says what it holds before and after sending; "Add this
  release's lamps…" lists each lamp's machines, starred, in its question.

## Tests

`scripts/emu_overviews.py` (the overviews' step): the kit gains a RIFT track (steady), a track made short now by
its settings (blinking: both halves of the blink captured), and a 16-voice control (no star); SYN's and FILTER's
screens pixel for pixel `dnfw.overviews.render` with the stars from `dnfw.load.ovstar` and the model of `load_ovs`.
`test/test_ovstar.py`: the table, the steady list above, the model's rule.
