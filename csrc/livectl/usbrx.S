| Stock 1.12's USB MIDI receive parser 0x4011f3c0, run in the USB interrupt's bottom half: two sites (usbrx.c says why;
| docs/research/coldfire/usb-stall.md). The parser's registers: d2 the byte (its low byte), d4 the end, a2 the next byte; its loop's top
| 0x4011f3ee reads only those. Every register comes back as the replaced code leaves it, but d0 as noted.
        .text

| at 0x4011f422, every status byte but the real-time ones (was: move.l %d2,%d0 ; andi.l #0xf0,%d0 -- 8 bytes; now a
| jsr and a nop): d0 = d2 & 0xf0 as before; or, for a lone F7, back to the loop's top (the byte dropped)
        .globl  ubx_status_hook
ubx_status_hook:
        lea     -12(%sp), %sp
        movem.l %d1/%a0-%a1, (%sp)
        moveq   #0, %d0
        move.b  %d2, %d0
        move.l  %d0, -(%sp)
        jsr     ubx_status
        addq.l  #4, %sp
        tst.l   %d0
        movem.l (%sp), %d1/%a0-%a1
        lea     12(%sp), %sp
        bne.s   1f
        move.l  %d2, %d0
        andi.l  #0xf0, %d0
        rts
1:      move.l  #0x4011F3EE, (%sp)
        rts

| at 0x4011f5c2, a whole SysEx about to be posted (was: pea 0x4664c37c ; jsr (%fp) ; addq.l #4,%sp -- stock's wait on
| the message count, inside the interrupt; 10 bytes, now a jsr and two nops): on to the post, or (none left) back to
| the loop's top with the message left out
        .globl  ubx_take_hook
ubx_take_hook:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        jsr     ubx_take
        tst.l   %d0
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        bne.s   1f
        move.l  #0x4011F3EE, (%sp)
1:      rts
