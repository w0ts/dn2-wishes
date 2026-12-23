| Per-track FILL (2026-12-21, csrc/livectl/tfill.c, docs/design/live-control/live-control.md "94 TRACK FILL"): a track
| fills while stock's global fill is on (0x4463fcb9, [PAGE] held), or stock's own latched fill of that track is on
| (0x4463fca9 + t), or our byte tf_on[t] is set (MIDI CC 15 on the track's channel, or 94 TRACK FILL). Six sites in
| stock OS 1.12 (coldfire.py TF_SITES); each replaces 6 bytes. Registers come back as stock's own code leaves them,
| but where noted. tf_on[] is our data (tfill.c), never stock RAM.
        .text

| The trig-condition test 0x401369cc(track, step, cond, fill, prob, flag): its two reads of the global fill, at
| 0x401369ee (fill 1: a FILL trig) and 0x40136a0a (fill 0: a !FILL trig) (was: tst.b 0x4463fcb9, followed by bne.s
| at 0x401369f4 / 0x40136a10; now a jsr). %d3 is the track (0..15: stock indexes 0x4463fca9 with it). Z comes back
| clear when stock's global fill or our byte of that track is set, set otherwise: what the bne.s after it reads as
| "every track fills" (the latched byte 0x4463fca9 is still read by stock's own code when Z is set). Only %a0 is used:
| movea and rts leave the flags alone.
        .globl  tf_tst
tf_tst:
        move.l  %a0, -(%sp)
        tst.b   0x4463FCB9
        bne.s   1f
        lea     tf_on, %a0
        tst.b   (%a0,%d3.l)
1:      movea.l (%sp)+, %a0
        rts

| The UI's per-track fill state 0x40136d6a(t) = (global | latched[t]) + 2 x pending[t]: its read of the global fill at
| 0x40136d84 (was: move.b 0x4463fcb9,%d0; now a jsr). %d0 holds t (0..15), %d1 pending[t], %d2 latched[t], %a0 is
| reloaded from %d0 at 0x40136d90. On return %d0's low byte is the global byte or our byte of track t (1 when either
| is set): stock then ors latched[t] into it and keeps the low byte (mvz.b), as before.
        .globl  tf_ui
tf_ui:
        lea     tf_on, %a0
        move.b  (%a0,%d0.l), %d0
        tst.b   0x4463FCB9
        beq.s   1f
        moveq   #1, %d0
1:      rts

| The track CC handler 0x40122eec, after its range tests (%d2 the track 0..16: 16 the FX channel's; %d3 the CC, %d4
| the value): 0x40122f66 (was: move.b #66,%d0 ; cmp.l %d3,%d0 with %d0 = 16 from 0x40122f5e, so %d0 = 66; then
| 0x40122f6c beq.w / 0x40122f70 blt.s on those flags; now a jsr). CC 15 on a track 0..15: tf_on[track] = value > 63,
| then out through the handler's own exit 0x40123302 (its moveml restores %d2-%d7). Anything else: the replaced pair
| replayed, the flags of its cmp.l returned for the branches after it. %a0 is free here (every case after loads it).
        .globl  tf_cc
tf_cc:
        moveq   #15, %d0
        cmp.l   %d3, %d0
        bne.s   8f
        moveq   #16, %d0
        cmp.l   %d2, %d0
        bls.s   8f                              | track 16 (the FX channel): stock's
        lea     tf_on, %a0
        moveq   #63, %d0
        cmp.l   %d4, %d0
        slt     %d0                             | 0xff when value > 63
        neg.l   %d0
        move.b  %d0, (%a0,%d2.l)                | 1 or 0
        addq.l  #1, tf_ccs
        addq.l  #4, %sp                         | the jsr's return address
        jmp     0x40123302
8:      moveq   #66, %d0
        cmp.l   %d3, %d0
        rts

| STOP's clear of every fill: the call at 0x400d9908 in STOP 0x400d97ca (was: jsr 0x40136d00, its argument 0 pushed by
| the clr.l -(%sp) before it; now jsr tf_stop). tf_on cleared, then stock's clear with the caller's argument and return
| address. Not hooked: 0x40136d00 itself and STOP 0x400d854e's call 0x400d8616, which are in Overbridge's path
| (gate_overbridge); that STOP is seen by tf_poll (tfill.c) at the next UI pass. The [PAGE] release's call (0x4006c4a0,
| argument 1) is not hooked: ours kept there.
        .globl  tf_stop
tf_stop:
        lea     tf_on, %a0
        clr.l   (%a0)+
        clr.l   (%a0)+
        clr.l   (%a0)+
        clr.l   (%a0)
        addq.l  #1, tf_stops
        jmp     0x40136D00

| The tick's pattern switch: the call at 0x400da800 (was: jsr 0x40136c9e, the trig conditions' reset with 0, pushed by
| the clr.l -(%sp) before it, which clears stock's latched and pending fill; now jsr tf_switch), reached only when the
| playing pattern changes. tf_on cleared, then stock's reset with the caller's argument and return address. %a0 is free
| (stock's reset loads it before use; the caller reloads it at 0x400da808).
        .globl  tf_switch
tf_switch:
        lea     tf_on, %a0
        clr.l   (%a0)+
        clr.l   (%a0)+
        clr.l   (%a0)+
        clr.l   (%a0)
        addq.l  #1, tf_switches
        jmp     0x40136C9E
