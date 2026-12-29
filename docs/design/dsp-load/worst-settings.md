# The worst settings: each machine's dearest strike and held block (2026-12-25)

The User, 2026-12-25: "You can try to find the worst setting for all machines?", then "We should have a memory of this most worst
settings". The frame guard reserves, for each voice, what its strike or its held block can cost. That number has to be the
dearest setting's cost, not the bench's default panel's. This page records how those settings are found and where they are kept.

- **The record:** `src/dnfw/load/worst_settings.json`. Per machine it holds:
  - the bench default and the top 3 settings for each objective (strike and held);
  - each knob by page, encoder (A..H), name and value, and for a choice knob the option the DN2 shows (`shows`);
  - each setting's model cost and the note it costs most at;
  - the model, the commit and date it was found on, and a hash of the machine's code (`code`);
  - a `dn2` field that the bench fills with the DN2's measured cycles for the top 2.
- **The script:** `scripts/worst_settings.py`. Subcommands:
  - `search` finds the settings;
  - `report` prints them as the bench sets them (the knobs that differ from the defaults);
  - `check` exits 1 when a machine's code changed after its entry was recorded, so the entry has to be searched again.
- **The test:** `test/test_worst_settings.py` checks the record's format: every machine, every row, the knob names in
  page order, the ranking, and that a fixed knob such as JUNCTION's drum stays where it is.

## How a machine is searched

The search is per objective, strike first, then held:

1. It starts from the dearest of these panels:
   - the machine's defaults;
   - the dearest panels found before (`sharc_rift_step.py` LOUD, and DRUM_PANELS for JUNCTION's drums);
   - 24 panels drawn at random. Knobs interact: one stage costs only while another is on.
2. Every knob is tried alone at 0, 32, 64, 96 and 127 and at each option's middle.
3. The knobs that raised the cost are combined, dearest first; each is kept only if the cost still rises.
4. Two rounds of coordinate search follow from the best setting found.
5. The top 3 settings by each objective are tried at notes 24 to 108 and kept at their dearest note.

A voice is fresh for each setting:

- block 0 is silent;
- the note is struck at block 1 (note 60, velocity 127) and held to block 11;
- **strike** = the dearer of blocks 1 and 2;
- **held** = the dearest of blocks 4 to 11.

SILT starts with its lines already clear, as a voice that has played before, and as the runner's guard cases do. Without that,
its first note waits 24 blocks for them.

JUNCTION asks by its drum (`dnfw.rift.asks` DRUMS), so it is searched as six machines, `JUNCTION KICK` to `JUNCTION TOM`.
Each drum's TYPE stays at that drum.

## The models

- **rift** (RIFT's ten machines): the host bench, `dnfw.rift.bench.GenieDsp`.
  - This is the genie's run mode: the instructions of the unit the lamp assembles, counted as they run.
  - Each memory access is counted by where the loader puts its area (rift-lamp.md, "A genie unit", "The tables are in DDR"):
    area 0, the state, in L2; area 1, the hot scratch, in L1; area 2, the tables, in DDR (the lamp's record in the store);
    area 3 in DDR.
  - cost = instructions + 0.95 × (4 × L2 + 10 × DDR accesses), the "H" of rift-lamp.md.
  - It agrees with rift-lamp.md's H and the runner at the defaults [M]: STRATA 10,115 (its H 10,115), ORGAN 8,484 (H 8,485),
    CHORUS's first note 51,764 (H 51,764), JUNCTION KICK 21,047 (R 21,712), SILT 18,195 (R 19,298).
  - It shows no stall. The DN2 takes 1.0 to 1.6 × the runner's cycles, by machine (rift-lamp.md).

The model ranks the settings; the DN2 decides their cost. The bench measures each machine's top 2 with the guard off (the
measuring build, `DN2_GUARD=0`, guard.py), and the guard's asks are set from those numbers.

## Rerun

    PYTHONPATH=src:scripts python scripts/worst_settings.py search --family rift --jobs 8      # FASCIA about an hour, the rest ~15 min [M, sandbox]
    PYTHONPATH=src:scripts python scripts/worst_settings.py search --family rift --only SILT   # one machine
    PYTHONPATH=src:scripts python scripts/worst_settings.py check
    PYTHONPATH=src:scripts python scripts/worst_settings.py report --top 2

Each search writes its machines into the record. A machine keeps its `dn2` numbers only while its code hash is the same;
when the code changed, `dn2` is cleared and the bench measures that machine again.

## What each machine's worst knobs are

Searched 2026-12-25 on sandbox (rift family; 7 CPUs, about 15 min for the fourteen; FASCIA alone, about an hour) [M].

How to read the table:
- Costs are host-model cycles a voice a block, written strike / held [M, the model].
- S is the dearest strike #1, H the dearest held #1.
- A machine's rows #2 and #3 mostly cost the same as #1. They differ only in knobs that cost nothing there, so the bench
  measures S and H.

| machine | default | S | H | what makes it dear |
|---|---:|---:|---:|---|
| FASCIA | 66,954 / 49,881 | 213,927 / 175,454 | 211,103 / 183,052 | exciter A BOW, B DUST; both bodies CHIME (S) or GLASS (H); TZFM, GEOM, MORPH, RING, FOLD, CHAR, CLIK, BUZZ at 127, XMOD TRADE; strike at note 96 |
| CONTOUR | 14,498 / 14,503 | 21,758 / 21,541 | 21,590 / 21,765 | SURF on BITS; both sizes and DRFT at 96; FOLD, GRIT, FM: every stage on |
| SPALL | 4,848 / 4,702 | 8,728 / 8,583 | 8,727 / 8,879 | TYPE TONE, ALG SUM, FRQA and FRQB at 127; GAP 127 for the strike, DENS 127 held |
| ORGAN | 8,484 / 7,875 | 27,687 / 27,403 | 27,685 / 27,407 | every rank at 127, STOP TRUMPET, CHIFF and AIR; dearest at notes 94 to 100 (cost grows with the pitch) |
| STRATA | 10,115 / 7,930 | 14,961 / 12,779 | = S | the rift step's LOUD panel (DENS, MASS, LEV at 127); nothing dearer was found |
| CONTACT | 1,888 / 1,880 | 2,080 / 2,072 | = S | cheap at any panel: its cost does not depend on what it reads |
| CHORUS | 51,764 / 10,482 | 51,956 / 10,674 | = S | its first note on a track clears a line, whatever the knobs |
| LIGATURE | 11,934 / 8,363 | 19,363 / 15,886 | = S | the DRONE panel with TUNE and FINE at 127; note 96 |
| SILT | 18,195 / 16,528 | 48,319 / 44,799 | 46,467 / 45,624 | MAT SILT, GEST FRACT, MODE SWARM, VOICES 127, QUAL DEEP, GRAIN and VISC high; strike at note 84 |
| JUNCTION KICK | 21,047 / 9,960 | 25,012 / 14,308 | = S | PITCH INHARM, RAIL REACT, JUNC TRANS, QUAL NORM, LAYER and MEM at 127 |
| JUNCTION SNARE | 23,942 / 12,210 | 34,131 / 19,082 | 33,456 / 20,944 | layers O1 and O4 on, PICK BUS, PITCH INHARM, RAIL REACT, QUAL NORM |
| JUNCTION HAT | 24,331 / 12,489 | 32,413 / 16,761 | 31,641 / 17,083 | PICK BUS, INJ OPPOS, PITCH INHARM, RAIL REACT, QUAL NORM |
| JUNCTION CLAP | 24,937 / 12,048 | 37,707 / 23,853 | 35,383 / 24,723 | layers O1 and O2 on, DEC 127, PICK BUS, PITCH INHARM, QUAL NORM |
| JUNCTION CYMBAL | 28,208 / 15,194 | 43,231 / 24,665 | 41,765 / 26,375 | the dearest drum: every layer, PICK BUS, PITCH INHARM, RAIL REACT, QUAL NORM |
| JUNCTION TOM | 22,954 / 12,502 | 29,325 / 15,661 | 29,129 / 17,541 | PICK BUS, PITCH INHARM, RAIL REACT, QUAL NORM |


## The asks of 2.1 (`dnfw.rift.asks`)

Each ask is the entry's S strike x what the DN2 took over the model x 1.15, never under FLOOR (30,000).

- **The DN2 factor** comes from the guard-off run of 2026-12-25 (kits BENCH 6 and 7):
  - the strike a voice on the DN2, the higher of UNISON and staggered notes;
  - over the model's strike at the same panel and note;
  - taken as at least 1, since the DN2 takes no fewer cycles than instructions.
- **The asks:**
  - ORGAN 32,000 (was 80,000)
  - SILT 81,000 (109,000)
  - LIGATURE 30,000 (78,000)
  - CONTOUR 30,000 (34,000)
  - STRATA 30,000 (107,000)
- **JUNCTION** asks by its panel, and its rows are fitted the same way. Its dearest panel now asks 51,000; it asked 153,000.
- **CHORUS** keeps 71,000 (not measured on the DN2).
- **FASCIA** asks for its own room by its panel (`fascia_room.py`). Its strike's base and parts are scaled apart
  (`STRIKE_DN2` = 0.33, 1.57) from its own DN2 numbers: alone in an empty project at its defaults a strike took 72,687, a going block
  47,500 [M, 2.1.0-rc2]. The least default ask that covers the model x 1.086 x 1.15 on 168 panels is 83,668 at the defaults (was
  106,500) and 309,600 at S (266,900 needed). Its going parts stay the runner's. (The 117,524 of BENCH 7 was the D peak over the
  idle, not FASCIA's cost.)

`test_rift_asks.py` checks each ask against its entry here, so an entry searched again and found dearer fails it.

## Candidate known issue for 2.2.0 (2026-12-29)

- **A track at knobs far dearer than its defaults loses voices on its first notes.** load.c prices a voice at its table cost (the defaults) until the DSP has measured the track (load_meas); notes struck before that all get in, and the frame guard then leaves some out. Runner, 16 DPRO-DENS voices at its dearest kit (24,392 a voice against 6,942) struck at once: 6 left out, then 3, our voices end at 0.62 of the frame at most, no overrun; the measure prices the next notes.
