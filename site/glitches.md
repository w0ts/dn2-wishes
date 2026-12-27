# Playing without glitches

When the DSP runs out of time, Wishes leaves the oldest voices out for a moment: no crackles, but notes that drop
out or stop early.

## The star

A machine or filter marked with a star (NAME*) in MACHINE SEL cannot play 16 voices at once. On a starred machine,
MACHINE SEL shows how many it plays beside the star: MAX 12. Give its track that many voices or fewer (VOICE page).

<img src="img/shot-msel-star.png" alt="MACHINE SEL on the DN2: FM+ STAT marked with a star, MAX 10 beside it" width="512" height="256" style="image-rendering: pixelated; max-width: 100%; height: auto">

## Synth

### Machines

<!-- voices:machines -->
<p>Every machine and model not listed plays 16 voices.</p>
<div class="wrapt"><table class="vt"><thead><tr><th>Group</th><th>Machine / type</th><th>Voices</th></tr></thead><tbody>
<tr class="m"><td class="grp" rowspan="4">WISHES</td><td class="vh">PLAITS</td><td class="n vh"></td></tr>
<tr class="t"><td class="v12"><span class="ind">MDAL</span></td><td class="n v12">14</td></tr>
<tr class="t"><td class="v12"><span class="ind">FM</span></td><td class="n v12">12</td></tr>
<tr class="t"><td class="v8"><span class="ind">PART, STRG</span></td><td class="n v8">10</td></tr>
<tr class="m"><td class="grp" rowspan="3">DN2MK2</td><td class="v8">FM+ DYN<span class="star">*</span></td><td class="n v8">10</td></tr>
<tr class="m"><td class="v8">FM+ PAR<span class="star">*</span></td><td class="n v8">8</td></tr>
<tr class="m"><td class="v8">FM+ STAT<span class="star">*</span></td><td class="n v8">10</td></tr>
<tr class="m"><td class="grp" rowspan="5">MD+MNM</td><td class="vh">MACHINEDRUM</td><td class="n vh"></td></tr>
<tr class="t"><td class="v12"><span class="ind">EFM-HH, PI-HH, PI-RS, PI-SD, TRX-S2</span></td><td class="n v12">14</td></tr>
<tr class="t"><td class="v12"><span class="ind">EFM-CB</span></td><td class="n v12">12</td></tr>
<tr class="t"><td class="v8"><span class="ind">EFM-RS</span></td><td class="n v8">10</td></tr>
<tr class="t"><td class="v0"><span class="ind">EFM-CY</span></td><td class="n v0">5</td></tr>
<tr class="m"><td class="grp" rowspan="6">RIFT</td><td class="v0">FASCIA<span class="star">*</span></td><td class="n v0">2</td></tr>
<tr class="m"><td class="vh">JUNCTION<span class="star">*</span></td><td class="n vh"></td></tr>
<tr class="t"><td class="v0"><span class="ind">HAT, KICK</span></td><td class="n v0">6</td></tr>
<tr class="t"><td class="v0"><span class="ind">CLAP, TOM</span></td><td class="n v0">5</td></tr>
<tr class="t"><td class="v0"><span class="ind">CYMBAL, SNARE</span></td><td class="n v0">4</td></tr>
<tr class="m"><td class="v8">SILT<span class="star">*</span></td><td class="n v8">8</td></tr>
</tbody></table></div>
<!-- /voices:machines -->

### FILTER 2

FILTER 2 runs per voice, on top of the machine. On the DN2, 16 FM TONE voices play with every FILTER 2 type, at its
default knobs and at its heaviest setting (SVF, LOWPASS 4 and COMB + with RES, DRIV and ENV at 127). What each type adds
to every voice, on the DSP model:

<!-- voices:filter2 -->
<div class="wrapt"><table class="vt"><thead><tr><th>FILTER 2 type</th><th>Adds to each voice</th></tr></thead><tbody>
<tr><td class="v16">MULTI-MODE</td><td class="n f2 v16">+26 % of a voice</td></tr>
<tr><td class="v12">LOWPASS 4</td><td class="n f2 v12">+33 % of a voice</td></tr>
<tr><td class="v12">EQUALIZER</td><td class="n f2 v12">+31 % of a voice</td></tr>
<tr><td class="v12">COMB -</td><td class="n f2 v12">+34 % of a voice</td></tr>
<tr><td class="v16">LEGACY LP/HP</td><td class="n f2 v16">+29 % of a voice</td></tr>
<tr><td class="v12">COMB +</td><td class="n f2 v12">+34 % of a voice</td></tr>
<tr><td class="v8">SVF</td><td class="n f2 v8">+43 % of a voice</td></tr>
<tr><td class="v12">LADR</td><td class="n f2 v12">+30 % of a voice</td></tr>
<tr><td class="v12">OTA</td><td class="n f2 v12">+30 % of a voice</td></tr>
<tr><td class="v12">DIOD</td><td class="n f2 v12">+31 % of a voice</td></tr>
<tr><td class="v16">MS20</td><td class="n f2 v16">+29 % of a voice</td></tr>
</tbody></table></div>
<!-- /voices:filter2 -->

A machine with a star already uses more than its share: with FILTER 2 on, give it fewer voices than its MAX.

## FX

### Inserts

<!-- voices:inserts -->
<p><b>The FX insert</b> and the <b>a/b/c inserts</b> (FX page 1's three stock slots, when one of ours replaces BR, OVER or SRR) run the same code. Most run once on every voice, so their cost grows with the voices; FDN8 and XDLY run once for the whole track. On the DN2, 16 FM TONE voices play with the dearest ones (SUB, CHOR, TAPE, every knob at 127). The table: what each costs at its heaviest setting on a track playing 16 voices, measured on the DN2.</p>
<div class="wrapt"><table class="vt"><thead><tr><th>Insert</th><th>On a track playing 16 voices</th></tr></thead><tbody>
<tr><td class="v8">CHOR</td><td class="n f2 v8" style="width:auto">as much as 6.9 voices</td></tr>
<tr><td class="v16">DIST</td><td class="n f2 v16" style="width:auto">as much as 4.3 voices</td></tr>
<tr><td class="v16">FDN8</td><td class="n f2 v16" style="width:auto">as much as 1.3 voices</td></tr>
<tr><td class="v16">FILT</td><td class="n f2 v16" style="width:auto">as much as 2.7 voices</td></tr>
<tr><td class="v16">FLNG</td><td class="n f2 v16" style="width:auto">as much as 4.1 voices</td></tr>
<tr><td class="v16">FOLD</td><td class="n f2 v16" style="width:auto">as much as 4.1 voices</td></tr>
<tr><td class="v16">FUZZ</td><td class="n f2 v16" style="width:auto">as much as 4.1 voices</td></tr>
<tr><td class="v12">GATR</td><td class="n f2 v12" style="width:auto">as much as 5.2 voices</td></tr>
<tr><td class="v16">HARM</td><td class="n f2 v16" style="width:auto">as much as 3.3 voices</td></tr>
<tr><td class="v12">JUNO</td><td class="n f2 v12" style="width:auto">as much as 4.9 voices</td></tr>
<tr><td class="v16">RECT</td><td class="n f2 v16" style="width:auto">as much as 4.3 voices</td></tr>
<tr><td class="v12">RING</td><td class="n f2 v12" style="width:auto">as much as 5 voices</td></tr>
<tr><td class="v8">SUB</td><td class="n f2 v8" style="width:auto">as much as 6.6 voices</td></tr>
<tr><td class="v16">TAPE</td><td class="n f2 v16" style="width:auto">as much as 4.2 voices</td></tr>
<tr><td class="v16">WIDE</td><td class="n f2 v16" style="width:auto">as much as 2.8 voices</td></tr>
<tr><td class="v16">XDLY</td><td class="n f2 v16" style="width:auto">as much as 1.2 voices</td></tr>
</tbody></table></div>
<p>In an a/b/c slot, the share of the whole DSP each one takes. One voice costs about 1 % of the DSP or less, so it only adds up on a track playing many voices. Ours cost 8 to 19 times stock's BR, and stock's stage keeps running underneath (measured on the DN2):</p>
<div class="wrapt"><table class="vt"><thead><tr><th>a/b/c insert</th><th>One voice</th><th>A track playing 16 voices</th></tr></thead><tbody>
<tr><td class="v16">stock BR</td><td class="n f2 v16">0.06 %</td><td class="n f2 v16">0.96 %</td></tr>
<tr><td class="v16">stock OVER</td><td class="n f2 v16">0.00 %</td><td class="n f2 v16">0.02 %</td></tr>
<tr><td class="v16">stock SRR</td><td class="n f2 v16">0.02 %</td><td class="n f2 v16">0.30 %</td></tr>
<tr><td class="v8">DIST</td><td class="n f2 v8">0.74 %</td><td class="n f2 v8">11.8 %</td></tr>
<tr><td class="v12">FILT</td><td class="n f2 v12">0.47 %</td><td class="n f2 v12">7.5 %</td></tr>
<tr><td class="v8">FLNG</td><td class="n f2 v8">0.74 %</td><td class="n f2 v8">11.8 %</td></tr>
<tr><td class="v8">FOLD</td><td class="n f2 v8">0.70 %</td><td class="n f2 v8">11.2 %</td></tr>
<tr><td class="v8">FUZZ</td><td class="n f2 v8">0.69 %</td><td class="n f2 v8">11.0 %</td></tr>
<tr><td class="v8">GATR</td><td class="n f2 v8">0.91 %</td><td class="n f2 v8">14.6 %</td></tr>
<tr><td class="v8">HARM</td><td class="n f2 v8">0.57 %</td><td class="n f2 v8">9.2 %</td></tr>
<tr><td class="v8">RECT</td><td class="n f2 v8">0.86 %</td><td class="n f2 v8">13.8 %</td></tr>
<tr><td class="v8">RING</td><td class="n f2 v8">0.87 %</td><td class="n f2 v8">13.9 %</td></tr>
<tr><td class="v8">SUB</td><td class="n f2 v8">1.2 %</td><td class="n f2 v8">18.4 %</td></tr>
<tr><td class="v8">TAPE</td><td class="n f2 v8">0.72 %</td><td class="n f2 v8">11.5 %</td></tr>
</tbody></table></div>
<!-- /voices:inserts -->

### Send FX

<!-- voices:send -->
<p>Stock's sends run all the time, fed or not. FDN8, LONG and XDLY stop when nothing feeds them; JUNO runs all the time, like stock's; all of ours cost less than stock's even when fed. Measured on the DN2's DSP meter.</p>
<div class="wrapt"><table class="vt"><thead><tr><th>Send</th><th>Ours</th><th>Against stock, on the DN2</th></tr></thead><tbody>
<tr><td class="grp">Reverb</td><td class="v16">FDN8</td><td class="v16">less (2 % of the DSP less)</td></tr>
<tr><td class="grp">Reverb</td><td class="v16">LONG</td><td class="v16">less (2.5 % less)</td></tr>
<tr><td class="grp">Delay</td><td class="v16">XDLY</td><td class="v16">less (2.5 % less)</td></tr>
<tr><td class="grp">Chorus</td><td class="v16">JUNO</td><td class="v16">less (2.8 % less)</td></tr>
</tbody></table></div>
<!-- /voices:send -->
