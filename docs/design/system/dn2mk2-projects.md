# Projects and sounds made with dn2mk2

2026-12-26, for 2.1. dn2mk2 is De-Pattern's firmware (upstream), on OS 1.11. The User: "dont destroy their data", "load it",
"warn the user not when saving, but loading. ask them to resave now as a new project". Best effort: Wishes does not
support dn2mk2's projects in full. Code: `csrc/wishes/mk2.c`, `csrc/wishes/types.S`, `csrc/sampler/dmove.c`,
`csrc/sampler/pools.c`, `tune.c`, `perf.c`.

## 1. Nothing of dn2mk2's is cleared

dn2mk2's tunings (`0x6E0400`) and its lists of banks B to D (`0x6E0600`, `0x6F0800`) lie where ours lie since v0.69.2, in the
same format. Until 2.0.1 the one-time moves cleared every such record that had no older record of ours behind it: at the first
power-on with Wishes, the tunings and those lists of **every** dn2mk2 project were lost. Now
a move only copies ours and clears nothing. A +Drive already started with Wishes 2.0.1 or older has lost them.

## 2. The sounds, converted as they load

In RAM only; the stored sound is read, never written (`mk2_type`, from stock's sound loader).

| dn2mk2's machine | type there | here |
|---|---|---|
| SID 6581 | 6 | MONOMACHINE, ENGN on SID 6581 |
| DPRO WAVE | 7 | MONOMACHINE, ENGN on DPRO-WAVE |
| DPRO DDRW | 14 | MONOMACHINE, ENGN on DPRO-DDRW |
| DPRO DENS | 15 | MONOMACHINE, ENGN on DPRO-DENS |
| VO-6 | 16 | MONOMACHINE, ENGN on VO-6 |

TUNE moves from page 1 H (0..100) to page 2 H (0..127), the middle on the middle; the other seven controls stay. The other
machines (PERC, the sample machines, FLEX, FM+) have the same type in both and are not converted.

Type 6 is ours too. The record's version does not tell them apart (OS 1.11 and 1.12 both write 3). Three words do: dn2mk2
writes page 1 only, after stock's machine change has put every slot at its own start, so its SID always has slot 38 (our TUNE)
at 0, slot 34 at `0x3200` and slot 45 at `0x7F00` (measured on dn2mk2 v1.16 in the emulator, from 15 other machines). Our MACHINE
SEL writes 0 in slots 34 and 45, and our shipped presets hold 0 and 0 or `0x0100`, so a MONOMACHINE of ours stays as it is, with
TUNE all the way down too. A converted sound has slot 45 at 0: it is ours from then on. So a SID preset on its own is converted
as well.

Not converted: parameter locks and LFO destinations on dn2mk2's TUNE. They move ENGN here.

## 3. The project: read-only, and the window at the LOAD

dn2mk2 stamps nothing. A slot is taken for dn2mk2's when its stamp is missing or not tied to its header, and

- a second after the LOAD (or after the +Drive's first power-on with Wishes) a track is on a type from 5 to 20, or
- a sound is converted later, with another pattern's kit.

The slot gets a bit in `WSET` (words 6 to 9), so it is read-only at the next power-on as well.

Not taken for dn2mk2's: a slot with an inserts' record (`DN2I`), a Wishes older than the stamps.

Then, for the session: stock's SAVE refuses the slot (WRITE PROTECTED; Multitone's read-only set), our sample lists, tuning and
PERFORM records of it are not written, and stock's window says **DN2MK2 PROJECT / SAVE AS NEW NOW**. SAVE AS NEW makes a project
of ours, with the lists and the tuning; the dn2mk2 project stays as it was.

Known: a dn2mk2 project whose first kit has stock's machines only, and PERC, sample machines or FM+ in another pattern, is not
noticed: those types are the same here.

Known: a Wishes project saved again later with stock 1.12 can be taken for dn2mk2's (its stamp is not tied any more),
as can a stock project after a preset of dn2mk2's Monomachine is loaded into it. It
opens, read-only, with the same window.

## Checks

`test/test_mk2_c.py` (the conversion, with sounds dn2mk2 v1.16 saved itself, `test/data/mk2/sounds.json`, and every shipped
MONOMACHINE preset with TUNE at 0), `slotchk` (`scripts/emu_slotchk.py --scenario mk2`: the window, read-only, stock's sound
loader), `drivemove` fact 10 (a dn2mk2 +Drive stays byte for byte). No real dn2mk2 project was loaded yet, in the emulator or
on a DN2.
