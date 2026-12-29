| SPDX-License-Identifier: GPL-3.0-or-later
| The Deja vu waves' entries (csrc/dwmods/dejavu.c; Digiwerk's lfo-dejavu dv.s, ported: credits in dw2.h). The LFO
| evaluator is Wishes' lfo_fast (csrc/modulation/hooks.S), which calls the first two; the last two are stock sites
| (dnfw.waverider.coldfire DV_*_SITE, their stock bytes checked there).

| dv_wave_s: from lfo_fast's .Lf_dv, at the waveform's call (WAVE 14..23 in %d3, the phase already stored at 80(%a2),
| %a2 + 80 the LFO's 40-byte state, %a4 its parameters, %a5 the voice row; in lfo_fast's frame the trig flag at 44(%sp)
| and the LFO's counter at 48(%sp), +4 here for the return address) -> %d0 the value, as a waveform leaves it (%d1,
| %a0, %a1 changed, as theirs).
        .section .text.dv_wave_s, "ax", @progbits
        .globl  dv_wave_s
dv_wave_s:
        move.l  52(%sp), -(%sp)         | the LFO: 2, 1, 0 (the 4th: -1)
        move.l  52(%sp), -(%sp)         | trig (48(%sp) before the push)
        mvs.b   80(%a4), %d0
        move.l  %d0, -(%sp)             | MODE: the loop's length
        mvs.w   78(%a4), %d0
        asr.l   #8, %d0
        move.l  %d0, -(%sp)             | SPH: the mutation
        move.l  %d3, -(%sp)             | WAVE
        move.l  %a5, -(%sp)             | the voice row
        pea     80(%a2)                 | the LFO's state
        jsr     dv_wave_a
        lea     28(%sp), %sp
        rts

| dv_quant_s: from lfo_fast's .Ld_dvq, at the DEST write (WAVE's byte 16.. in %d1, the value after the add and clamp in
| %d0, DEST in %d7, the voice row %a5) -> %d0 the value stored (%d1, %a0, %a1 changed: free there)
        .section .text.dv_quant_s, "ax", @progbits
        .globl  dv_quant_s
dv_quant_s:
        move.l  %a5, -(%sp)             | the voice row
        move.l  %d7, -(%sp)             | DEST
        move.l  %d1, -(%sp)             | WAVE
        move.l  %d0, -(%sp)             | the value
        jsr     dv_quant_a
        lea     16(%sp), %sp
        rts

| dv_mode_b: evaluator B (a MIDI track's three LFOs, 0x401376bc), at 0x40137770 in place of its
| mvs.b 46(%a4),%d7 ; mvs.b 42(%a4),%d3 (MODE, WAVE; jsr here + nop). B is stock's with lfowaves' bound 13: a MIDI
| track's LFO on a Deja vu wave plays RAND (WAVE 6), MODE as set. The code after it sets the flags it tests.
        .section .text.dv_mode_b, "ax", @progbits
        .globl  dv_mode_b
dv_mode_b:
        mvs.b   46(%a4), %d7
        mvs.b   42(%a4), %d3
        cmpi.l  #14, %d3
        blt.s   1f
        moveq   #6, %d3
1:      rts

| dv_glyph: the [MOD] page's LFO glyph, at 0x4010e5ac in place of asr.l #8,%d6 ; asr.l #8,%d5 ; asr.l #8,%d4 (MODE,
| SPH, WAVE as the composite widget 0x4010df62 takes them). lfowaves' widget clamps WAVE to 13 and would draw WTB3: a
| Deja vu wave draws RAND's glyph (WAVE 6, SPH no phase shift: as stock draws RAND), as Digiwerk's does.
        .section .text.dv_glyph, "ax", @progbits
        .globl  dv_glyph
dv_glyph:
        asr.l   #8, %d6
        asr.l   #8, %d5
        asr.l   #8, %d4
        cmpi.l  #14, %d4
        blt.s   1f
        moveq   #6, %d4
1:      rts
