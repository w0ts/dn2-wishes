| JANK's row in stock's SETTINGS menu (csrc/livectl/jank.c, docs/design/live-control/live-control.md "Stage 9").

        .text

| The SETTINGS rebuild 0x4009fbe0 at 0x4009ff88, its nine rows added (SYSTEM's functions destroyed) and before the cursor
| is put back (was: movea.l (%a2),%a0 ; pea 2; then 0x4009ff8e move.l %d4,-(%sp) ; move.l %a2,-(%sp) ; movea.l 28(%a0),%a0
| ; jsr (%a0)). %a2 the view, %d4 the cursor (kept by C); d0, d1, a0, a1 are dead here (a0 is written next).
        .globl  jk_menu_hook
jk_menu_hook:
        move.l  %a2, -(%sp)
        jsr     jk_row
        addq.l  #4, %sp
        movea.l (%a2), %a0
        pea     2
        jmp     0x4009FF8E
