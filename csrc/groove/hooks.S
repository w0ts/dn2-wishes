| GROOVE's hook in the sequencer's timer ISR, stock OS 1.12 (csrc/groove/rt.c, docs/design/modulation/groove.md).
|
| 0x400da0e0 (was: move.l 0x42c5b9a8,%d6; reached after each track's step is built, a note or not, and after its micro
| timing was scaled into 92(%sp)): while a pattern with a GROOVE field plays (gr_cur set) and the builder made a record
| (%d5), the step's offset (gr_offset) goes into 96(%sp), the builder's swing out: stock adds it to the record's base
| time (0x400da176) and its queue time, and to the step's callback (0x400da13a). Off: the replay alone (two tests).
| %d4 is the step's tick count ((d4 - 1) x 900000 + now); d0, d1, a0, a1 are kept around the C.

        .text
        .globl  gr_tick
gr_tick:
        tst.l   gr_cur
        beq.s   9f
        tst.l   %d5
        beq.s   9f
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  16+96(%sp), -(%sp)              | stock's swing for the step (kept when the table is not the pattern's)
        move.l  16+92+4(%sp), -(%sp)            | its micro timing, in time units
        move.l  %d4, -(%sp)                     | its tick count
        jsr     gr_offset
        lea     12(%sp), %sp
        move.l  %d0, 16+96(%sp)                 | in stock swing's place
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
9:      move.l  0x42c5b9a8, %d6
        jmp     0x400da0e6
