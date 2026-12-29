# Playing without glitches

When the DSP runs out of time, Wishes leaves the oldest voices out for a moment: no crackles, but notes that drop
out or stop early.

## The star

A machine or filter marked with a star (NAME*) in MACHINE SEL cannot play 16 voices at once. On a starred machine,
MACHINE SEL shows how many it plays beside the star: MAX 12. Give its track that many voices or fewer (VOICE page).

<img src="img/shot-msel-star.png" alt="MACHINE SEL on the DN2: FM+ STAT marked with a star, MAX 10 beside it" width="512" height="256" style="image-rendering: pixelated; max-width: 100%; height: auto">

## Will it fit? Three safe rules

The DN2 plays 16 voices at once over all its tracks. Count each voice in points: 16 points fit, whatever you play.

<!-- voices:rules -->
<ol>
<li><b>Nothing to count:</b> machines without a star, FILTER 2 OFF, no FX insert and no a/b/c swap of ours, stock's send FX. Then every note plays, whatever you play.</li>
<li><b>Count the points.</b> A voice is 1 point on a machine without a star (some cost less: the card below), 16 / MAX on a starred machine (MAX 8: 2 points). Each extra on a track adds half a point to every voice of that track: FILTER 2 ON, an ANALOG 2 filter, the FX insert of ours, each a/b/c slot swapped. Once for the project: FILTER 2 ON on any track half a point, an FDN8 or XDLY FX insert 1.5 points each, our reverb FDN8 1 point, our delay XDLY half a point and our chorus JUNO half a point.</li>
<li><b>Add up the 16 dearest voices</b> the project can play at once: each track up to its VOICES (DYN: up to 16), the dearest first, then the once-only points. 16 or less: it fits, whatever you play. Over: give the dearest tracks fewer VOICES, or drop an extra. The system meter's READY page ([TEMPO] tapped twice, then RIGHT) does this sum for you and names the changes that gain the most.</li>
</ol>
<!-- /voices:rules -->

### The points card

<!-- voices:points -->
<p>1 point is one voice's share of the DSP when 16 must fit (18,541 DSP cycles a block). <b>DN2</b>: measured on the DN2 (a machine that plays n voices costs at most 16 / n points); <b>model</b>: the DSP model's price, which the VOICE BUDGET uses; where both exist, the higher one.</p>
<div class="wrapt"><table class="vt"><thead><tr><th>A voice</th><th>Points</th><th>From</th></tr></thead><tbody>
<tr><td class="v16">a machine without a star</td><td class="n v16">1 at most</td><td>DN2</td></tr>
<tr><td class="v12">a starred machine, MAX 14</td><td class="n v12">1.1</td><td>DN2</td></tr>
<tr><td class="v12">a starred machine, MAX 12</td><td class="n v12">1.3</td><td>DN2</td></tr>
<tr><td class="v8">a starred machine, MAX 10</td><td class="n v8">1.6</td><td>DN2</td></tr>
<tr><td class="v8">a starred machine, MAX 8</td><td class="n v8">2</td><td>DN2</td></tr>
<tr><td class="v0">a starred machine, MAX 6</td><td class="n v0">2.7</td><td>DN2</td></tr>
<tr><td class="v0">a starred machine, MAX 5</td><td class="n v0">3.2</td><td>DN2</td></tr>
<tr><td class="v0">a starred machine, MAX 4</td><td class="n v0">4</td><td>DN2</td></tr>
<tr><td class="v0">a starred machine, MAX 3</td><td class="n v0">5.3</td><td>DN2</td></tr>
<tr><td class="v0">a starred machine, MAX 2</td><td class="n v0">8</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">FM DRUM</span></td><td class="n v16">0.58</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">FM TONE</span></td><td class="n v16">0.64</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">GRID</span></td><td class="n v16">0.43</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">ONESHOT</span></td><td class="n v16">0.48</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">REPITCH</span></td><td class="n v16">0.48</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">SLICE</span></td><td class="n v16">0.47</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">STRETCH</span></td><td class="n v16">0.63</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">SWARMER</span></td><td class="n v16">0.58</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">WAVETONE</span></td><td class="n v16">0.48</td><td>DN2</td></tr>
<tr><td class="v16"><span class="ind">WERP</span></td><td class="n v16">0.53</td><td>DN2</td></tr>
</tbody></table></div>
<div class="wrapt"><table class="vt"><thead><tr><th>Extra</th><th>Points</th><th>Counts as</th><th>From</th></tr></thead><tbody>
<tr><td>FILTER 2 on the track (its TYPE)</td><td class="n f2" style="width:auto">0.16 to 0.25 (OTA), each voice</td><td class="n f2">0.5</td><td>DN2 / model</td></tr>
<tr><td>an ANALOG 2 filter on the FLTR page</td><td class="n f2" style="width:auto">0.13 to 0.36 (A2 OTA), each voice</td><td class="n f2">0.5</td><td>DN2 / model</td></tr>
<tr><td>the FX insert (one of ours)</td><td class="n f2" style="width:auto">0.17 to 0.43 (CHOR), each voice</td><td class="n f2">0.5</td><td>DN2 / model</td></tr>
<tr><td>each a/b/c slot swapped from stock</td><td class="n f2" style="width:auto">0.17 to 0.41 (SUB), each voice</td><td class="n f2">0.5</td><td>DN2 / model</td></tr>
<tr><td>FILTER 2 ON on any track</td><td class="n f2" style="width:auto">0.20, once</td><td class="n f2">0.5</td><td>model</td></tr>
<tr><td>an FDN8 FX insert</td><td class="n f2" style="width:auto">1.3, once</td><td class="n f2">1.5</td><td>DN2 / model</td></tr>
<tr><td>an XDLY FX insert</td><td class="n f2" style="width:auto">1.2, once</td><td class="n f2">1.5</td><td>DN2 / model</td></tr>
<tr><td>the send reverb FDN8</td><td class="n f2" style="width:auto">0.94, once</td><td class="n f2">1</td><td>model</td></tr>
<tr><td>the send delay XDLY</td><td class="n f2" style="width:auto">0.41, once</td><td class="n f2">0.5</td><td>model</td></tr>
<tr><td>the send chorus JUNO</td><td class="n f2" style="width:auto">0.26, once</td><td class="n f2">0.5</td><td>model</td></tr>
</tbody></table></div>
<div class="wrapt"><table class="vt"><thead><tr><th>Example</th><th>The 16 dearest voices</th><th>READY page</th></tr></thead><tbody>
<tr><td>16 tracks of FM TONE, VOICES DYN, nothing of ours</td><td>16 x 0.64 (FM TONE)</td><td class="v16">READY 10.2 / 16</td></tr>
<tr><td>T1 FM+ PAR at VOICES 4, T2..T16 ONESHOT at DYN, the reverb FDN8</td><td>4 x 2 (FM+ PAR) + 12 x 0.48 (ONESHOT) + 0.94 (FDN8)</td><td class="v16">READY 14.7 / 16</td></tr>
<tr><td>the same, T1 at VOICES DYN</td><td>16 x 2 (FM+ PAR) + 0.94 (FDN8)</td><td class="v0">OVER 33.0 / 16: up to 9 voices left out</td></tr>
</tbody></table></div>
<p>Each count is the fewest voices the DN2 played at any sound measured: the machine's first sound, the bench kit's, the worst-settings kits'. The worst settings of every machine are still being searched, so a few counts may drop in a later update.</p>
<!-- /voices:points -->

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
<tr class="m"><td class="grp" rowspan="10">RIFT</td><td class="v12">CONTOUR<span class="star">*</span></td><td class="n v12">12</td></tr>
<tr class="m"><td class="v0">FASCIA<span class="star">*</span></td><td class="n v0">2</td></tr>
<tr class="m"><td class="vh">JUNCTION<span class="star">*</span></td><td class="n vh"></td></tr>
<tr class="t"><td class="v0"><span class="ind">HAT</span></td><td class="n v0">6</td></tr>
<tr class="t"><td class="v0"><span class="ind">CLAP, KICK, TOM</span></td><td class="n v0">5</td></tr>
<tr class="t"><td class="v0"><span class="ind">CYMBAL, SNARE</span></td><td class="n v0">4</td></tr>
<tr class="m"><td class="v12">LIGATURE<span class="star">*</span></td><td class="n v12">12</td></tr>
<tr class="m"><td class="v12">ORGAN<span class="star">*</span></td><td class="n v12">12</td></tr>
<tr class="m"><td class="v0">SILT<span class="star">*</span></td><td class="n v0">4</td></tr>
<tr class="m"><td class="v12">STRATA<span class="star">*</span></td><td class="n v12">14</td></tr>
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
