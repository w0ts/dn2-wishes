# When a voice rests: the note is over, not the track silent (2026-12-19)

A resting voice is not rendered until its slot's next note, so it costs nothing (`dnfw.perc.program.mnm_ages`; PERC's
and the Monomachine-style machines, 16 voice slots).

## The fault

Until Wishes 1.1.1's last build a voice rested after 64 blocks (43 ms) in which its track's buffer, after the AMP and
VOL, stayed under -96 dB, whatever its key did. On the User's DN2 (2026-12-19) a held note on DPRO, FM+ STAT/PAR/DYN,
PLAITS, TB-303, DRONE, ANALOG 2 and JUNO stayed silent for good after VOL 0 for 1.2 s; stock's FM TONE came back.
An LFO on VOL does the same.

The rest itself is needed: the voices of finished notes held the load guard's budget, and a third Monomachine track
stayed silent (v0.29).

## The rule

Each block, for each slot whose track's buffer was under `MNM_QUIET_LEVEL` (-96 dB) after the AMP, the slot's count
(`RESTS_OFF`) grows by what `_over` finds:

| the block | counts | the voice rests after |
|---|---|---|
| stock's AMP envelope of the slot is closed (its level word, `AMP_LEVEL`, under -96 dB) | 32 | 64 blocks, 43 ms, as before |
| the envelope is open, a drum machine (MACHINEDRUM, SOPHIE, DRUM), its own sound under -96 dB | 32 | 64 blocks, 43 ms, as before |
| the envelope is open, another machine, its own sound under -96 dB | 1 | 2,048 blocks, 1.37 s |
| the envelope is open and the voice itself sounds: the track is only turned down | 0, and the count starts over | never |

The voice rests at `MNM_REST_AT` (2,048); the count stops there. A block that sounds, and a new note, set it to 0. A
voice the load guard has stolen (three strikes) keeps resting until its next note, as before.

"Its own sound" is the peak of the voice's last rendered block, before the filter, AMP and VOL (`md.voice`, frame word
`peak`). PARA's leader adds its members before that point, so its peak is the chord's.

Why these parts:

- **The envelope, not the key.** The envelope's level says when a note is over for every case at once: let go and
  decayed, SUS 0 with the key held, AHD mode. VOL, a track level and an LFO on VOL do not move it.
- **The voice's own sound** is for AMP envelopes that stay open: AMP OFF, or a one-shot sound under a long hold.
- **1.37 s for the pitched machines**, because their own sound can be silent for a while inside a held note.
- **43 ms for the drum machines**, as before: a drum whose sound has ended never returns without a note.

## The level

-96 dB for the voice's own sound is the level the rest used before. The machines that decide it are those that never
reach digital silence (the model, one hit, default knobs): TRX-CP ends in a tail at -105 dB, EFM-XT at -114 dB, PI-RC
at -120 dB. At -102 dB they still rest; at -108 dB TRX-CP does not. Some knob settings end higher and do not rest at
any useful level: TRX-CP with its second knob at 0 (-90 dB), EFM-XT with its second knob at the top. They did
not rest before either. GND-SN at its default decay sounds for more than 6 s (over -96 dB until then).

Each 6 dB lower keeps a decaying drum rendering longer: 20 to 35 blocks (13 to 23 ms) for most TRX machines, 50 to 75
(33 to 50 ms) for TRX-BD, TRX-XT and TRX-B2, 120 to 250 (80 to 170 ms) for PI-BD and TRX-CY.

## Known limits

- **A held note whose own level is modulated slowly.** An LFO on the machine's own level (not the track's VOL) that
  keeps it under -96 dB for more than 1.37 s rests the voice, and it stays silent until its next note. Until this rule
  it did after 43 ms. Accepted for 1.1.1.
- **A drum with AMP OFF that rings on after its key is up**, its track then turned down for 43 ms, rests and stays silent
  until its next note, as before. AMP OFF only takes the envelope out of the sound: its level word still opens with the
  note and closes after the note-off (measured), and the DSP has no flag of AMP OFF for a voice slot.
- PLAITS' drum models (BD, SD, HH) are one machine with its pitched ones, so under an open AMP envelope they take
  1.37 s to rest after their sound has ended, instead of 43 ms.
- A held note turned down keeps its cost, as an audible one has: it is a sounding voice for the load guard.

## The sample machines (2026-12-22)

On the User's DN2, ONESHOT and GRID voices on PLAY FWD LOOP ran on after their note (6,000..10,000 cycles each, silent
under the closed AMP), and STOP STOP did not end them: the sample voices never read the rest count. Now a sample voice
whose slot rests ends (`dnfw.sampler.program.rest_end`: `on` and WERP's `walive` set to 0) and renders silence until its
next note. Its slot has no `md.voice` peak, so under an open AMP envelope a sample slot counts 0 (`_over`): a held loop
turned down plays on; it rests only after the envelope has closed (a note-off and its release, SUS 0, or STOP STOP),
43 ms after its track went silent. `test/test_sampler_rest.py` holds the three cases (ONESHOT, GRID, STRETCH, WERP).

## Checked by

- `test/test_perc_rest_rule.py`: the rule in the model, per machine and per cause (VOL, a square LFO, release, SUS 0,
  the drum machines, the third track, paired voices, the count's stop).
- `test/test_a2_para.py`: a chord turned down whose first note has been let go.
- The SHARC runner's step `heldnote` (`scripts/sharc_heldnote_step.py`): this build's DSP under Elektron's own envelope
  and VOL. The steps `voice` and `mnm` (part B) close the envelope with a note-off before they expect a rest, and hold
  the same silence under a held note as the control.
