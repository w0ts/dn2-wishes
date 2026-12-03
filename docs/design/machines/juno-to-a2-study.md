# JUNO -> ANALOG 2 + presets: study (2026-11-28, finished 2026-12-01)

Study only: no firmware change. Parts 1-2 on 2026-11-28 (branch claude/juno-a2-study); JUNO was then retired (type 50,
merge 34b68ad9) and parts 3-4 were finished on 2026-12-01 (branch claude/juno-presets): the eight JUNO presets are
now ANALOG 2 presets `presets/AN2/AN2 25..32`, `presets/JUN/` is gone. Tags: [measured] run in this study, [read] read
in the code or docs, [inferred] reasoned.

Base: main 065667ed. Builds made with `tools/patcher/dn2patch.build` (the browser's way) from the Mac's stock files,
nice 19. PERC's DSP code is committed asm/objects: leaving the part out (`DN2MK2_PARTS` MNM_JUNO=0) changes nothing in
section 7 until `scripts/gen_perc_asm.py` and `scripts/gen_waverider_sharc.py --assemble` are run with the same parts
[measured: same 1,047,502 B unpacked before regenerating].

## 1. What dropping JUNO frees

| what | with JUNO | without | freed |
|---|---:|---:|---:|
| perc.asm (L2, every block) | 170,600 B, 39,891 instr | 167,408 B, 39,102 instr | **3,192 B** [measured] |
| perc2a.asm (host bodies) | 16,878 B | 16,878 B | 0 [measured] |
| perc2b.asm (init bodies) | 3,960 B | 3,876 B | **84 B** [measured] |
| section 7 unpacked (limit 1,048,575) | 1,047,502 (1,073 free) | 1,044,226 (4,349 free) | **3,276 B** [measured] |
| USB image (limit 2,097,152) | 2,091,912 | 2,090,801 | 1,111 B [measured] |

- JUNO's ladder is ANALOG 2's OTA core subroutine (`ladder_core`, shared): it stays; only JUNO's own DCO/env/DAC/HPF
  code goes [read: juno.py docstring; measured: only 3.3 KB leave].
- Tables: JUNO's 1,793 Q23 words (`JU_WORDS`, KR-106 curve, RES k, pull, drive, SUB/NOISE levels) are appended to the
  Monomachine table run shipped over the link at power-on (DDR, not section 7), **always**, even with MNM_JUNO=0
  (`dnfw.mnm.tables.table_words` does not consult the selection) [read]; the 84,424 B RAM run did not shrink [measured].
  Dropping them needs that line changed and `Layout.JU` kept or removed [inferred].
- State: JUNO's 34 slot words (S_END 17 + 17 per-block words) live in the voice slot's shared machine words, a union
  with every other machine: nothing per voice is freed [read: juno.py S_*/D_* in `C.K.NS`]. L1 F4 0x2E2500..0x2E3000
  (claimed "juno-engine" by the arbiter) is used by `perc/pairs.py`, not by JUNO's voice [read].
- ColdFire: MACHINE SEL entry, pages/units (`units.py` JUNO, `pages.py`), `load` rows `JUNO` 8,015 and `para_juno`,
  presets set JUN [read]; bytes not measured separately (the USB image shrank 1,111 B in total) [measured].
- Load: ANALOG 2 LADR/OTA LP24 cost 8,733 / 8,855 per voice-block against JUNO's 8,015 (`load/table.json`): the
  replacement costs ~+9-10 % per voice [read].
- Side finding: `scripts/gen_waverider_sharc.py` on main calls `dsp.mbx_sw()`, which does not exist (`dsp.MBX_SW` does):
  `--assemble` crashes on main 065667ed [measured; patched only in the scratch copy, reverted].

## 2. What a third insert slot costs (estimate; the fx1-swap agent owns the work)

- The passes loop over `RECORDS = TRACKS x SLOTS` (inserts/program.py `loop_r(..., D.RECORDS, ...)`): a third slot is
  mostly constants, not a third copy of the type code [read]. Code bytes: small, unmeasured [inferred].
- State: `STATE_WORDS` 8 a (voice, slot): 32 records x 32 B = 1,024 B -> 48 records 1,536 B (**+512 B L1**); AUTO/quiet
  words 4 a record in L2 (+64 B..+256 B) [read + inferred]. If those zeros are loaded through section 7 they count
  against the upload (dsp.py: "each span's zeros counted") [read]; zeroing them by code at power-on avoids it [inferred].
- Records: 32 records x 8 fields x 7 bits fill PACK 0xF20..0x1000 exactly (56 words; assert in design.py); a third
  slot needs 84 words: **no room in the directory page**, a new DDR place and a ColdFire/DSP link change [read].
- Time: an insert type costs 3,006..7,135 a voice-block (`load/table.json` "ins": types 5 .. 4), avail 296,968 a
  block [read]: a third active slot on 16 voices at the worst type is ~114 k (38 % of avail) [inferred].
- Fit: 3,276 B freed + 1,073 B free = 4,349 B. A third slot's code + 512 B zeros (if in section 7) fits on these
  numbers [inferred]; not built.

## 3. How close ANALOG 2 gets to Juno-106 patches

### 3a. Generic patches (2026-11-28; 1 of 6 run, superseded by 3b for the presets)

Method (`scripts/juno_a2_compare.py`): both engines rendered on PERC's run-mode model (the program the SHARC runs),
held note, 48 kHz voice output, engine levels included. JUNO's VCF envelope is replayed on ANALOG 2's CUT knob
block by block (the matrix route ENV -> CUT; 1 knob step = 0.86 semitone), JUNO's cutoff mapped to Hz through KR-106's
curve (`G1Q`) and to ANALOG 2's 30 Hz x 533^(k/127); a grid over OTA/LADR LP24, CUT offset, RES (or MIX/DTN). Distance =
RMS dB of 1/3-octave bands (time segments of 4,096 samples, level matched each).

| patch | JUNO | best ANALOG 2 | bands | level | harmonics 1..6 dB (JUNO / A2) |
|---|---|---|---:|---:|---|
| saw bass (C3, 16') | SAW, CUT 40, RES 40, ENV +, DEC 52 ms, SUS 0 | SAW, OTA LP24, CUT +4, RES 50 | **1.87 dB** (LADR 1.92; worst cell 5.93) | JUNO -13.9 dB, A2 -10.8 (**+3.1 dB**) | 0 -4.7 -20.3 -31.3 -40.0 -47.4 / 0 -3.6 -18.4 -29.1 -38.2 -45.5 [measured] |
| pwm pad | PULSE, PW LFO | 2 saws, DTN (no width in A2) | not run | | |
| sub bass | PULSE + SUB | SQR + osc 2 SQR SEMI -12 | not run | | |
| brass | SAW, ENV attack 80 ms | SAW + replayed env | not run | | |
| strings | SAW, HPF 236 | SAW + one-pole HP 236 (stand-in) | not run | | |
| noise sweep | NOIS only, RES 100 | NOIS + osc at note 0 SIN (A2 cannot mute its oscillators) | not run | | |

What cannot be matched, from the code [read]:
- **Saw + pulse + sub at once**: ANALOG 2 has two oscillators (MIX crossfades osc 1 -> osc 2: g1 + g2 = 1/2);
  JUNO sums SAW, PULSE, SUB and NOISE with their own levels.
- **Pulse width / PWM**: ANALOG 2's PWM wave plays the 50 % square (no width parameter); stand-in: two detuned saws.
- **Oscillators off** (pure noise or self-oscillation patches): MIX always leaves an oscillator in.
- **HPF BOOST / 236 / 754**: no high-pass after ANALOG 2's own filter; FILTER 2 (or filter 1) HP must do it, not the
  same one-pole curve and not BOOST's shelf.
- **Cutoff curve**: KR-106's measured curve vs ANALOG 2's exponential 30 Hz .. 16 kHz; a static CUT maps, a sweep through
  a matrix route does not keep the Juno's shape (and steps at 0.86 semitone a knob step).
- **VCF ADSR**: ANALOG 2 has none; the track's ENV1/ENV2 routed to CUT (matrix) is the stand-in.
- **Level**: ~+3 dB louder for the saw bass: the presets need a trim [measured, one patch].

`scripts/juno_a2_compare.py` no longer renders JUNO on main (the machine is gone from `MNM_TYPES`); 3b's script takes
the JUNO side from a tree that still has it.

### 3b. The eight JUNO presets (2026-12-01, `scripts/juno_presets_fit.py`)

**How a VCF envelope can travel in a preset.** ANALOG 2 has no filter envelope, and the matrix's ENV routes live in
the wishes record, which Transfer does not carry (matrix.md phase 5) [read]. The User's ruling for the earlier
ANALOG 2 presets (2026-11-11, `scratch/presets-work/make_presets.py` CHOICES `fenv: dn2filter`) puts an envelope on
the DN2's own FLTR page [read]. Here the FLTR page takes the **A2 OTA filter machine** (filter type 9: ANALOG 2's own
OTA model, "IR3109, Juno-style", `dnfw.engines.analog2.filters`) [read]: filter 1 = the Juno's VCF, LP24; its
attack-decay envelope (cutoff units the same as ANALOG 2's CUT: 0.856 semitone) = the Juno's ADSR with the sustain
level as FREQ (the machine's envelope decays to 0, i.e. to FREQ) and the peak as ENV; filter 2 = the Juno's HPF
(HP at 236 Hz = 42, 754 Hz = 65; FLAT and BOOST: HP at its bottom, 30 Hz). ANALOG 2's own filter is opened (SVF LP12,
CUT 127, RES 0). INIT and ORGAN (no envelope, HPF FLAT) keep ANALOG 2's own filter (OTA LP24) and the stock FLTR page.

**Method.** JUNO's references rendered from f4984c7c's tree (JUNO still in it), ANALOG 2 from this branch (its
filters changed since); one voice, C4 held, no AMP envelope (both sounds share the DN2's), 0.4 s (STRNG 0.6, PWM PD 0.8).
The filter machine is run in its float model `filters.ref.pass_ref` (checked bit-identical to the DSL pass `live.run`
on a SYNCL record, 12 blocks [measured]). Mapping first (JUNO's DAC -> KR-106 curve -> Hz -> CUT units; ATK
1.5 ms x 2000^q -> 0.1 ms x 4000^ATK; DEC 1.5 ms x 8000^q -> 2 ms x 5000^DEC; KEY's slope about C4 -> KEY.T), then a
grid: the oscillator choices, FREQ -6..+6, RES x 0.6..1.4, ENV depth x 0.75 / 1 / 1.25 (2,038 candidates; 40 ANALOG 2
renders, ~10 min on 5 workers at nice 19 [measured]). Distance as 3a. The level difference becomes the sound's VOL
(40 log10(VOL / 127) dB; VOL cannot go above 127, so a sound quieter than the JUNO's stays at 127).

| preset | file | ANALOG 2 (page 1-2) | FLTR | bands | level vs JUNO (after VOL) |
|---|---|---|---|---:|---:|
| INIT | AN2 25 JUNO INIT | SAW, own OTA LP24 CUT 127 | stock (open) | **1.62 dB** | -0.08 dB (VOL 107, -2.98 dB) [measured] |
| STRNG | AN2 26 STRNG | SAW | OTA: FREQ 89 RES 6 ENV 66 ATK 112 DEC 76, HP 42 (236 Hz), KEY.T 62 | **2.15 dB** | +0.03 dB (VOL 119) [measured] |
| PWM PD | AN2 27 PWM PD | SAW + osc 2 SQR -12 (sub) MIX 24 | OTA: FREQ 75 RES 11 ENV 65 ATK 127 DEC 86, KEY.T 47 | **6.92 dB** | **-1.61 dB** (VOL 127) [measured] |
| BRASS | AN2 28 BRASS | SAW + osc 2 SQR -12 MIX 40 | OTA: FREQ 111 RES 12 ENV 88 ATK 55 DEC 65, KEY.T 78 | **1.58 dB** | -0.13 dB (VOL 127) [measured] |
| BASS | AN2 29 BASS | SAW + osc 2 SQR -12 MIX 56 (OCTAVE -12 kept) | OTA: FREQ 56 RES 48 ENV 127 ATK 41 DEC 52, KEY.T 95 | **2.66 dB** | **-12.15 dB** (VOL 127) [measured] |
| SYNCL | AN2 30 SYNCL | SAW | OTA: FREQ 78 RES 98 ENV 114 ATK 41 DEC 44, HP 42, KEY.T 100 | **3.84 dB** | -0.04 dB (VOL 122) [measured] |
| HOLLOW | AN2 31 HOLLOW | SQR + osc 2 SAW MIX 16, NOIS 30 | OTA: FREQ 30 RES 108 ENV 47 ATK 68 DEC 65, HP 65 (754 Hz), KEY.T 100 | **4.03 dB** | **-16.46 dB** (VOL 127) [measured] |
| ORGAN | AN2 32 ORGAN | SQR + osc 2 SQR -12 MIX 64, own OTA LP24 CUT 107 | stock (open) | **0.47 dB** | **-7.01 dB** (VOL 127) [measured] |

Every number in the table is the file read back and rendered (`verify` in the branch's scratch: the stored knobs ->
ANALOG 2 -> the filter machine when FLTR is type 9 -> VOL): all eight make sound; the read-back equals the fit
[measured]. The AMP envelope, sends, PAN, OVER, OCTAVE and tags are the JUN presets'; the rest is `AN2 00 INIT`.

**Lossy** (the closest picked, as measured):
- **Pulse width / PWM** (PWM PD PW 40 + LFO, SYNCL PW 90, HOLLOW PW 20): no width on ANALOG 2. A square has no even
  harmonics; at 69 % the Juno's 2nd harmonic is -5.7 dB: the best square candidate scored 22.2 dB (first round), a saw 6.9 dB [measured].
  So PWM PD and SYNCL play a saw, HOLLOW (58 %, near a square) a square with a saw at MIX 16 for its small evens.
  The PWM movement (LFO1 -> PW in the JUN preset) is dropped: its record is ANALOG 2's DTN, and a detuned pair
  scored worse than the saw + sub (every pair >= 22.2 dB in the first round, the best 6.9) [measured].
- **BOTH + SUB** (BASS): saw + pulse + sub at once; ANALOG 2 has two oscillators that crossfade, so saw + sub, the
  pulse lost. The Juno sums its sources at their own levels: the BASS is 12 dB louder than ANALOG 2 can get [measured].
- **BOOST** (BASS's HPF): its low shelf is lost (filter 2 at its bottom).
- **Levels**: PWM PD, ORGAN, BASS and HOLLOW are 1.6 / 7.0 / 12.2 / 16.5 dB quieter than their JUNO originals at
  VOL 127 [measured]: VOL cannot raise them; the track's level must. HOLLOW was already quiet on JUNO (-33 dB RMS
  at C4: its LP sits at 157 Hz below the note with RES 90, its 754 Hz HP above it; mostly the resonance ringing on
  its noise) [measured].
- **VCF release**: the machine's envelope is attack-decay; after the note-off it stays at FREQ where the Juno's
  release closes towards CUT (the amp's release hides most of it) [inferred].
- **KEY.T moves filter 2 too** (the machine tracks both cutoffs): the HPF of STRNG, SYNCL and HOLLOW rises with the
  note where the Juno's stays [read].
- **Attack above 400 ms**: PWM PD's VCF attack (713 ms) is clamped to the machine's 400 ms; its ENV depth is +1 step [measured].
- **Needs the A2 OTA filter machine** in the build (builder part `FLT_A2OTA`; on in the shipped selection [read]). A
  build without it loads the six FLTR-machine sounds with another filter type [inferred, not tried].
- Not tried on the DN2 (no unit for this work): the FLTR MODE byte (offset 174 = 38: LP24) and the type byte
  (245 = 9) are read from the code (RECORD_FIELDS, filters.design), not seen on the unit's screen.

## 4. Old projects with JUNO tracks (outline; the presets done)

- A JUNO track is machine type 50 with its 8 page-1 knobs on PERC's records and page 2 on the 7 FX records; ANALOG 2
  is type 51 on the same records (page 3: two more) [read]. Without JUNO in the build, type 50 is RESERVED (left out):
  its track is silent [read: machines.py RESERVED / builder].
- A conversion would rewrite, at project load, type 50 -> 51 and each knob through a table (WAVE/SUB -> WAVE, WAV2,
  SEMI, MIX; CUT through the Hz map of part 3; RES; HPF -> FILTER 2 HP; ENV/ADSR -> an ENV route to CUT), as FILTER 2's
  `f2.c convert` converts old fields once [read precedent; inferred design]. PW/PWM, BOTH+SUB and BOOST are lossy.
- The User ruled out converting old projects when machine ids moved (memory "machine-ids-high-block", 2026-11-18)
  [read]: whether JUNO's removal gets a conversion is the User's call.
- Presets: done (3b): `presets/JUN/`'s 8 are `presets/AN2/AN2 25..32`; the JUN set is removed (`presets_sets.py`).
