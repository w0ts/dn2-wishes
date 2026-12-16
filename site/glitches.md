# Playing without glitches

When the DSP runs out of time, Wishes leaves the oldest voices out for a moment: no crackles, but notes that drop
out or stop early. Keep each track at or under its count below and it will not happen.

## 16 voices

- **Elektron's own machines** (they cost the same playing or silent: 65 to 73 % for one track of 16 voices)
- **JUNO**, **DRONE**, **TB-303**, **SID 6581**
- **ANALOG**, with any of its filters
- **DPRO:** WAVE, DDRW, DENS
- **PLAITS:** WS, NOIS, HH, VA, SWRM, BD
- **DRUM:** KICK, CLAP, SNAR, OPHH, RIDE, TOM
- **MACHINEDRUM:** every type but those below
- **Samples:** STRETCH

## 14 voices

- **DRUM:** CRSH, CLHH
- **MACHINEDRUM:** TRX-S2, EFM-SD
- **Samples:** ONESHOT, WERP, REPITCH

## 12 voices

- **PLAITS:** MDAL, ADD, SD
- **SOPHIE:** FUSE, SHRD, PIPE, BOOM
- **FM+:** STAT, DYN
- **VO-6**
- **MACHINEDRUM:** EFM-CB
- **Samples:** GRID

## 10 voices

- **PLAITS:** FM
- **SOPHIE:** STAK, SPLT, KICK
- **MACHINEDRUM:** EFM-RS
- **Samples:** SLICE

## 8 voices or fewer

- **PLAITS:** STRG, PART (8)
- **FM+:** PAR (8)
- **MACHINEDRUM:** EFM-CY (6)

Lower VOICES on the VOICE page to stay inside these.

## Check these: they add load

- **FILTER 2:** Elektron's types add about 0.5 to 1 % a voice, playing or not. The ANALOG types add about 1.7 % a
  voice even when silent: a 16-voice track with ANALOG DIODE plays 8 voices clean.
- **Inserts:** cheap. One on every track adds about 1 %.
- Several tracks playing at once add up: the counts above are for one track alone.

## Send FX: ours fit in stock's budget

Each of our send FX costs less than the stock effect it replaces, so choosing one frees room for voices:

- **Reverb:** FDN8 about 3 %, stock about 13 %.
- **Delay:** XDLY about 1.5 %, stock about 4.5 %.
- **Chorus:** JUNO about 1 %, stock about 9 %.

These come from the DSP model, not the DN2. FDN8 and XDLY together freed about 13 % at idle in the same model.

## The meter

- Tap [TEMPO] twice and watch **DSP**. Nothing is cut below 85 %; notes start to be cut at about 87 to 88 %.
- NOTE, CUT and FX under it at 0: nothing was cut since power-on.
- Hold [AMP] 1 s: the busiest track is lit.

## Coming next: faster machines (not in 1.1.0)

Work in progress for the release after 1.1.0. The sound stays exactly the same; only the DSP time goes down. These
are estimates from the DSP model; the counts above change only once each one is measured on a DN2.

- **Samples** (ONESHOT, WERP, REPITCH, GRID, SLICE): 10 to 14 voices today, 16 next. Built, every check passed.
- **DRUM** CRSH, CLHH and **MACHINEDRUM** TRX-S2, EFM-SD: 14 today; 7 to 11 % cheaper a voice, 16 likely. Built, every
  check passed.
- **MACHINEDRUM** EFM-CB: 12 today; about 10 % cheaper a voice, still under 16. Built, every check passed.
- **PLAITS** SD: 12 today, about 14 next (16 % cheaper a voice). In progress.
- **SOPHIE** FUSE, SHRD, PIPE, BOOM: 12 today, about 13 next. In progress.
- **VO-6**, **PLAITS** MDAL and ADD: 12 today. Not started yet.
- **MIDI tracks:** a track set to MIDI still costs DSP time today. Next, 16 MIDI tracks should go from about 71 % to
  about 46 % (estimated), leaving that room for the other tracks.

## How we measured

On a DN2 with Wishes 1.1.0: one track, VOICES DYN, notes held over MIDI, the DSP load and the meter's totals read
over USB. The rest of the project was silent (idle 44 to 46 %). The sample machines were measured with a 7-second sample; BOUNCE is not in the lists.
