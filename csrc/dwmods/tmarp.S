| SPDX-License-Identifier: GPL-3.0-or-later
| The arp step's entry into SHUF, RAND and TM (csrc/dwmods/tmarp.c; Digiwerk's arp-modes am.s 0.4, ported: credits in
| dw2.h). At 0x4002a13c, in the arp's step 0x4002a0bc, the stock moveq #3,%d0 ; cmp.l %d4,%d0 ; beq.w ; bra.w (DOWN,
| else CYCL's way) becomes jmp am_mode (dnfw.waverider.coldfire AM_STEP_SITE, its stock bytes checked there).
| Registers there: %d1 the track, %a0 its arp state, %a1 the sound, %d4 MODE (0..4 the stock ones there already
| returned: 0..2 are taken before). Runs in the voice interrupt.
        .section .text.am_mode, "ax", @progbits
        .globl  am_mode
am_mode:
        moveq   #3, %d0
        cmp.l   %d4, %d0
        bne.s   1f
        jmp     0x4002a208              | DOWN, as stock
1:      moveq   #5, %d0
        cmp.l   %d4, %d0
        beq.s   2f
        moveq   #6, %d0
        cmp.l   %d4, %d0
        beq.s   2f
        moveq   #7, %d0
        cmp.l   %d0, %d4
        blt.s   9f
        moveq   #107, %d0
        cmp.l   %d0, %d4
        ble.s   3f
9:      jmp     0x4002a28a              | CYCL and anything else, as stock
2:      move.l  %a0, -(%sp)
        move.l  %a1, -(%sp)
        move.l  %d4, -(%sp)             | MODE
        move.l  %a1, -(%sp)             | the sound
        move.l  %a0, -(%sp)             | the arp state
        move.l  %d1, -(%sp)             | the track
        jsr     am_pick
        lea     16(%sp), %sp
        move.l  (%sp)+, %a1
        move.l  (%sp)+, %a0
        jmp     0x4002a376              | the common tail: + 12 x octave + the step's offset (inkey's arpscale there)
3:      move.l  %d4, -(%sp)             | MODE
        move.l  %a1, -(%sp)             | the sound
        move.l  %a0, -(%sp)             | the arp state
        move.l  %d1, -(%sp)             | the track
        jsr     am_tm
        lea     16(%sp), %sp
        jmp     0x4002a39c              | the routine's end with %d0: TM adds no step offset
