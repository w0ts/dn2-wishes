| The wishes record's hooks at the kit's and the pattern's loader and saver (csrc/wishes/item.c;
| docs/design/system/wishes-record.md, "Every item type"), OS 1.12. As hooks.S's at the sound's: each site is a jmp
| here, past stock's own work, where both the live object and the stored one are in registers; the
| scratch registers are kept, the displaced instructions replayed, and stock goes on.
|
|   kit load   0x400ddf52  pea 10264(%a2) ; lea 23840(%a3),%a3          a3 live, a2 stored (8 B: jmp ; nop)
|   kit save   0x400de0ce  moveq #4,%d0 ; move.l %d0,4(%a2)              a3 live, a2 stored (6 B)
|   pat load   0x400de85e  move.l #122474,%d0                            a2 live, d2 stored + 68148 (6 B)
|   pat save   0x400de9b2  movea.l %d2,%a0 ; moveq #4,%d1 ; move.l %d1,(%a0)
|                                                                        d3 live + 97872, d2 stored (6 B)
|   song load  0x400dec52  move.l 3679(%a2),%d1 ; clr.l %d0             a2 live, a3 stored (6 B)
|   song save  0x400dedb8  clr.l (%a2) ; lea 12(%sp),%sp                a2 stored, live at 40(%sp) (6 B)
|   settings load 0x400df58c  move.w 236(%a3),%d1 ; mvs.w %d1,%d0       a2 live, a3 stored (6 B)
|   settings save 0x400df89e  moveq #2,%d0 ; move.l %d0,(%a2) ; moveq #1,%d0   a2 stored, a3 live (6 B)
| The song's and the settings' save sites lie after the stock memset / zero loop over the tail the link
| goes in; 0x400df58c is a branch target (0x400df584) and its jmp replaces the whole instruction there.
| The kit's sites lie after its 16 sounds were loaded or saved (hooks.S's site ran 16 times by then),
| the pattern's after its lock pool. 0x400de85e is a branch target (the lock loader's success test,
| 0x400de852): the jmp replaces that whole instruction, so the branch lands on the jmp.

#define KIT_LOAD 0x400DDF52
#define KIT_SAVE 0x400DE0CE
#define PAT_LOAD 0x400DE85E
#define PAT_SAVE 0x400DE9B2
#define SONG_LOAD 0x400DEC52
#define SONG_ROWS 99                  /* rows a stored and a live song hold (songguard.py) */
#define SONG_SAVE 0x400DEDB8
#define PS_LOAD 0x400DF58C
#define PS_SAVE 0x400DF89E

        .text
        .globl  wish_kit_load_stub
wish_kit_load_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %a2, -(%sp)             | stored
        move.l  %a3, -(%sp)             | live
        jsr     wish_kit_load
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        pea     10264(%a2)
        lea     23840(%a3), %a3
        jmp     KIT_LOAD + 8

        .globl  wish_kit_save_stub
wish_kit_save_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %a3, -(%sp)             | live
        move.l  %a2, -(%sp)             | stored
        jsr     wish_kit_save
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        moveq   #4, %d0
        move.l  %d0, 4(%a2)
        jmp     KIT_SAVE + 6

        .globl  wish_pat_load_stub
wish_pat_load_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %d2, %d0
        sub.l   #68148, %d0
        move.l  %d0, -(%sp)             | stored
        move.l  %a2, -(%sp)             | live
        jsr     wish_pattern_load
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        move.l  #122474, %d0
        jmp     PAT_LOAD + 6

        .globl  wish_pat_save_stub
wish_pat_save_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %d3, %d0
        sub.l   #97872, %d0
        move.l  %d0, -(%sp)             | live
        move.l  %d2, -(%sp)             | stored
        jsr     wish_pattern_save
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        movea.l %d2, %a0
        moveq   #4, %d1
        move.l  %d1, (%a0)
        jmp     PAT_SAVE + 6

        .globl  wish_song_load_stub
wish_song_load_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %a3, -(%sp)             | stored
        move.l  %a2, -(%sp)             | live
        jsr     wish_song_load
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        move.l  3679(%a2), %d1          | the song's row count, copied from the stored song: the loop's bound
        moveq   #SONG_ROWS, %d0         | (2026-12-18) stock never checks it: a damaged project (21,503 rows, 2026-09-26)
        cmp.l   %d0, %d1                | overwrote RAM here. Above 99, or negative: an empty song, as songguard.py's
        bls.s   1f                      | (1.11), in the live song too, so that a save does not carry it on
        clr.l   %d1
        move.l  %d1, 3679(%a2)
1:      clr.l   %d0
        jmp     SONG_LOAD + 6

        .globl  wish_song_save_stub
wish_song_save_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  56(%sp), -(%sp)         | live: the saver's second argument (40(%sp) at the site)
        move.l  %a2, -(%sp)             | stored
        jsr     wish_song_save
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        clr.l   (%a2)
        lea     12(%sp), %sp
        jmp     SONG_SAVE + 6

        .globl  wish_ps_load_stub
wish_ps_load_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %a3, -(%sp)             | stored
        move.l  %a2, -(%sp)             | live
        jsr     wish_settings_load
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        move.w  236(%a3), %d1
        mvs.w   %d1, %d0
        jmp     PS_LOAD + 6

        .globl  wish_ps_save_stub
wish_ps_save_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %a3, -(%sp)             | live
        move.l  %a2, -(%sp)             | stored
        jsr     wish_settings_save
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        moveq   #2, %d0
        move.l  %d0, (%a2)
        moveq   #1, %d0
        jmp     PS_SAVE + 6

| 2026-12-18 A NEW PROJECT starts with no record of ours. Stock's NEW (0x400428c0: CREATE NEW, INIT NEW) has its project
| initialiser 0x400e7aa4(project) write a kit's, its sounds', a pattern's, the songs' and the settings' fields one by one
| over the live project (no memset of a whole sound: hooks.S's stub never saw one), then copy that kit and that pattern
| 128 times through memcpy, our records with them: the old project's routes, ENV2, first routes' depths and kit values
| went on in every kit of the new one. wish_new_stub is entered by the jsr at 0x40042968 in the initialiser's place: every
| entry inside the live project goes first, so the copies carry nothing. wish_new_end is entered where NEW has set its
| slot, on its way to smp_pj_new_hook (sampler/hooks.S). In between wish_newing is 1: NEW runs in stock's lowest task, so
| the UI pass comes in between, and it must not convert a sound (matrix.c mx_poll) whose fields are only half written.
| Here and not in hooks.S: that file's place in the instruction cache is the audio interrupt's (cpage.HOT).
#define LIVE_BYTES 18977747
#define PROJECT_INIT 0x400E7AA4
        .globl  wish_new_stub
wish_new_stub:
        moveq   #1, %d0
        move.l  %d0, wish_newing
        move.l  #LIVE_BYTES, -(%sp)
        move.l  8(%sp), -(%sp)          | the project
        jsr     wish_clear
        addq.l  #8, %sp
        jmp     PROJECT_INIT

        .globl  wish_new_end
wish_new_end:
        clr.l   wish_newing
        jmp     smp_pj_new_hook

| 2026-12-18 A CLEARED or INIT item keeps no record of ours. Stock's three initialisers write an item's fields one by one
| (no memset: hooks.S's stub never sees them); every clear ends in them, in the live object (TRK + PLAY, CLEAR KIT, CLEAR
| PATTERN) or in heap memory then saved (CLEAR PRESET and the kit and pattern managers' clears: an older object's record
| may still be filed under that address). Entered by a jmp in place of their prologues, which the *_body routines replay:
| stock's work first, then our records go, so the UI pass never finds a half-written sound with no record (it would
| convert it: matrix.c mx_poll). Stock's UNDO copies the old object back through memcpy, our record with it.
|   sound    0x400e7eb0(sound, name, type, filter)   init.c wish_sound_init (what an INIT keeps)
|   kit      0x400e71a8(kit)                         its 16 sounds' too
|   pattern  0x400e78a4(pattern, x)
#define SOUND_INIT 0x400E7EB0
#define KIT_INIT 0x400E71A8
#define PAT_INIT 0x400E78A4
        .globl  wish_sound_body
wish_sound_body:
        lea     -40(%sp), %sp
        movem.l %d2-%d3/%a2-%fp, (%sp)
        jmp     SOUND_INIT + 8

        .globl  wish_kit_init
wish_kit_init:
        move.l  4(%sp), -(%sp)
        jsr     kit_body
        move.l  #23921, (%sp)           | (the argument's place taken by the length)
        move.l  8(%sp), -(%sp)
        jsr     wish_clear
        addq.l  #8, %sp
        rts
kit_body:
        lea     -32(%sp), %sp
        clr.l   %d0
        movem.l %d2-%d4/%a2-%fp, (%sp)
        jmp     KIT_INIT + 10

        .globl  wish_pat_init
wish_pat_init:
        move.l  8(%sp), -(%sp)
        move.l  8(%sp), -(%sp)
        jsr     pat_body
        move.l  #122478, %d0            | (the arguments' places taken: the pattern, the length)
        move.l  %d0, 4(%sp)
        move.l  12(%sp), (%sp)
        jsr     wish_clear
        addq.l  #8, %sp
        rts
pat_body:
        lea     -24(%sp), %sp
        movem.l %d2-%d5/%a2-%a3, (%sp)
        jmp     PAT_INIT + 8
