| The parameter reports at one fixed rate (csrc/obrate/obrate.c; the User, 2026-12-20). OS 1.12.
|
| SEND 0x40132eae (stock's Overbridge message sender: ob, kind, class, w, payload, length, x) enters here by a jmp
| over its first 6 bytes (link.w %fp,#-92 ; and the first word of move.b 15(%fp),%d1). With obr_on set, obr_take
| sees the message first: a class-05 report is queued (SEND returns 1, "sent", as stock's own success), anything
| else first sends what is queued. Then stock's SEND as it was: its two first instructions replayed, back at
| 0x40132eb6. obr_real_send is that same entry for obrate.c (the queue's own sends, never queued again).
| d0, d1, a0, a1 are SEND's scratch registers (a C function): the call clobbers nothing SEND's caller keeps.

SEND_BODY = 0x40132eb6

        .text
        .globl  obr_send
        .globl  obr_real_send
obr_send:
        tst.l   obr_on
        beq.s   obr_real_send
        pea     4(%sp)                          | SEND's arguments
        jsr     obr_take
        addq.l  #4, %sp
        tst.l   %d0
        beq.s   obr_real_send
        moveq   #1, %d0                         | queued
        rts
obr_real_send:
        link.w  %fp, #-92                       | stock's first two instructions
        move.b  15(%fp), %d1
        jmp     SEND_BODY
