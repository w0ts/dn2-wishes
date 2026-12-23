| KIT (92) and PRESET STORE (93), wire 2 (csrc/kitcmd/kitcmd.c, app/design/kit-preset-commands.md section 9): the
| directory serials. Stock 1.12 refreshes one entry of the +Drive library's directory in RAM from the drive in ONE routine
| per directory, called by every SAVE, delete, rename, received kit or preset and the power-on scan (after power-on it is
| the only writer of the directory: every instruction that names the directory's offsets is in it or in the library's
| constructor 0x4012d614, read in stock 1.12):
|   kits     0x40130c84(lib, index, flag)   (callers 0x400ee0ca, 0x40130eba, 0x40130f6a, 0x40130fbe, 0x4013108e, 0x40131160)
|   presets  0x4012e288(lib, index, flag)   (callers 0x4002b6cc, 0x400ecb22, 0x4012e58c, 0x4012e618, 0x4012e666, 0x4012e742,
|                                            0x4012efa6)
| Each routine's first 8 bytes jump here (coldfire.py KC_DIR_SITES): the counter + 1, the routine called with the
| caller's three arguments (copied: it reads them at 4, 8 and 12 + 3 from its entry and nothing above), the counter + 1
| again, back to the caller with the routine's d0. So a host that reads the serial before and after its pages sees a
| change that overlapped them. Registers: only the stack pointer moves; d0 (the result) and every other register as the
| routine leaves them; the flags differ (no caller tests them: each one's next instruction is a move or a lea).
| Never in the audio interrupt: the routines take the library's mutex.

        .text

        .globl  kc_kdir_hook
kc_kdir_hook:
        addq.l  #1, kc_kser
        move.l  12(%sp), -(%sp)                 | the flag
        move.l  12(%sp), -(%sp)                 | the index
        move.l  12(%sp), -(%sp)                 | the library
        jsr     kc_kdir_body
        lea     12(%sp), %sp
        addq.l  #1, kc_kser
        rts
kc_kdir_body:                                   | the two instructions replaced, then stock's routine goes on
        lea     -64(%sp), %sp
        movem.l %d2-%d7/%a2-%a5, (%sp)
        jmp     0x40130c8c

        .globl  kc_pdir_hook
kc_pdir_hook:
        addq.l  #1, kc_pser
        move.l  12(%sp), -(%sp)
        move.l  12(%sp), -(%sp)
        move.l  12(%sp), -(%sp)
        jsr     kc_pdir_body
        lea     12(%sp), %sp
        addq.l  #1, kc_pser
        rts
kc_pdir_body:
        lea     -432(%sp), %sp
        move.b  447(%sp), %d1
        jmp     0x4012e290
