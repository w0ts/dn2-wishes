| Wide machine types (csrc/wishes/wish.h WT_UNKNOWN, csrc/mtdata/wtype.c; docs/design/dsp-load/wide-types-adoption.md),
| OS 1.12: where the stored-sound loader 0x400dd34e and saver 0x400dd80a write the machine's byte.
|
|   load  0x400dd426  move.b %d0,222(%a2) ; move.b 245(%a3),%d0   %a2 live, %a3 stored, %d0 the type within the bound
|                                                                  (hooks.S WR_LOAD_BOUND); 8 bytes: jmp ; nop
|   save  0x400dd8b2  move.b 222(%a3),244(%a2)                     %a2 stored, %a3 live; 6 bytes: jmp
|
| A stored byte 0x80..0xFE (a wide type) loads as its machine's runtime type (64..95) when its record is in RAM and its
| lamp is in (wide.c wish_wide_now), else as WT_UNKNOWN, where the bound makes it FM TONE. A live WT_UNKNOWN, and a live
| runtime type, is saved as the wide byte wish_save has just put at 244(%a2) (table.c: it clears the byte first), else as
| WT_UNKNOWN: a runtime type is never stored. %d0 and %d1 are free at both (the next use of each is a write); %d2 (the loader's next bound) is kept. Not in hooks.S: that file is one
| of the audio frame's hot ones, at a fixed place (cpage.HOT).

#define TYPE_LOAD_SITE 0x400DD426
#define TYPE_SAVE_SITE 0x400DD8B2
| wish.h WT_UNKNOWN (test/test_wishes.py holds the two together)
#define TYPE_UNKNOWN 50

        .text
        .globl  wish_type_load_stub
wish_type_load_stub:
        move.b  244(%a3), %d1
        bpl.s   4f                      | 0..127: a narrow type
        cmpi.b  #0xFF, %d1
        beq.s   1f                      | stock's own "no machine"
        move.l  %a0, -(%sp)
        move.l  %a1, -(%sp)
        move.l  %a2, -(%sp)
        jsr     wish_wide_now           | (%a2 live) -> its type in %d0
        addq.l  #4, %sp
        move.l  (%sp)+, %a1
        move.l  (%sp)+, %a0
1:      move.b  %d0, 222(%a2)
        move.b  245(%a3), %d0
        jmp     TYPE_LOAD_SITE + 8
4:      cmpi.b  #6, %d1                 | (2026-12-26) dn2mk2's Monomachine machines, 6, 7, 14, 15, 16: MONOMACHINE on
        bcs.s   1b                      | their engine (mk2.c mk2_type); the values are live already
        cmpi.b  #16, %d1
        bhi.s   1b
        move.l  %a0, -(%sp)
        move.l  %a1, -(%sp)
        move.l  %a3, -(%sp)
        move.l  %a2, -(%sp)
        move.l  %d0, -(%sp)
        jsr     mk2_type                | (the type within the bound, %a2 live, %a3 stored) -> its type in %d0
        lea     12(%sp), %sp
        move.l  (%sp)+, %a1
        move.l  (%sp)+, %a0
        bra.s   1b

        .globl  wish_type_save_stub
wish_type_save_stub:
        move.b  222(%a3), %d0
        cmpi.b  #WIDE_FIRST_A, %d0
        bge.s   3f                      | 64..127: a runtime type
        cmpi.b  #TYPE_UNKNOWN, %d0
        bne.s   1f
3:      tst.b   244(%a2)
        bmi.s   2f                      | the wide byte, put by wish_save
        moveq   #TYPE_UNKNOWN, %d0
1:      move.b  %d0, 244(%a2)
2:      jmp     TYPE_SAVE_SITE + 6
