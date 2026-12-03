| SPREAD (the VOICE menu's knob H) as the matrix's destination (csrc/matrix/matrix.c MX_SP_DEST, docs/design/modulation/matrix.md
| "SPREAD as a destination", 2026-11-25).
|
| Stock's per-frame unison loop (0x4002736c..0x400273f2, after the evaluator, so after our routes) asks every voice slot's
| SPREAD through %a5, loaded once by `lea 0x4002b16a,%a5` (0x40027380): jsr (%a5) with the slot's track on the stack,
| d5 = 0x80005308 + 4 v (the slot's entry, stepped after the call). That `lea` points here. Voice v's mx_sp_val (matrix.c
| mx_eval, this frame) is the SPREAD a route made, 0..127; -1 (no route moved it) goes on to stock's getter, which reads
| the track's byte as before: with no route the loop's pitch and pan words are stock's bit for bit.
| Stock's getter's convention: d0 the answer, d1 a0 scratch; the loop keeps d2-d7 a2-a6 and the EMAC (ACC, MACSR) across
| the call. Only d0 and a0 are written here; nothing touches the EMAC. A d5 outside the 16 entries (never: the loop is
| the only jsr (%a5) before a5 is loaded again at 0x400274c4) goes to stock's getter too.

        .text
        .globl  sp_get
sp_get:
        move.l  %d5, %d0
        subi.l  #0x80005308, %d0                | 4 v
        cmpi.l  #60, %d0
        bhi.s   1f                              | (unsigned: not one of the 16 entries)
        lea     0x80001990, %a0                 | mx_sp_val, (2026-12-02, round 2 B) in O (sram_pool.h SP_SPV)
        move.l  (%a0,%d0.l), %d0
        bmi.s   1f                              | -1: stock's getter
        addq.l  #1, sp_hits                     | (the checks: answers given from a route)
        rts
1:      jmp     0x4002B16A                      | stock's getter, its argument on the stack as the loop pushed it

