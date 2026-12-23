| The wishes record's hooks (csrc/wishes/wish.h; docs/design/system/wishes-record.md), OS 1.12: LFO4's on 1.11
| (csrc/lfo4/hooks.S) as to what they see, but memcpy and memset are reached through their callers.
|
| memcpy 0x40134770 and memset 0x401347b8 stay stock, byte for byte: they are on Overbridge's audio path
| (scripts/gate_overbridge.py). Instead every reference to them in MAIN OS -- jsr, jmp, lea, move.l #, 1,001
| of them -- names these stubs (dnfw.waverider.coldfire WISH_KEEP: the User, 2026-11-11, "A: keep
| Overbridge stock"), except the four in Overbridge's own code, which copy audio and never a sound. A stub
| is entered as the routine would be (the caller's return, then dst, src or fill, n), calls C only when
| there can be work (the table holds a sound, and the block is a sound or larger), and goes on into
| stock's routine with the stack as the caller left it: 3 instructions more than stock (table empty) or 6.
| No register is saved: the C keeps the convention stock's callers expect, and the routine loads its own.
|
| The stored-sound loader 0x400dd34e and saver 0x400dd80a, just past their value loops, where the live
| sound and the stored one are in a2 / a3 (in opposite roles) and d0, d1, a0, a1 are live:
|   load  0x400dd3e6  mvs.b 28(%a2),%d0 ; moveq #6,%d2          a2 live, a3 stored (6 bytes: jmp)
|   save  0x400dd888  mvs.b 54(%a2),%d0 ; move.l (%a0,%d0*4),%d0  a2 stored, a3 live (8 bytes: jmp ; nop)
| **One owner for the load site.** Waverider raises the machine-type bound there (`moveq #6,%d2` ->
| `moveq #WR_LOAD_BOUND,%d2`: our machine types load as themselves, dnfw.waverider.coldfire LOAD_BOUND), and
| that `moveq` is inside the 6 bytes this jump displaces, so the stub replays waverider's version and the
| composer makes no edit of its own there (test/test_wishes.py checks the replayed bytes).

#define SOUND_BYTES 1163
#define MEMCPY 0x40134770
#define MEMSET 0x401347B8
| (2026-11-29: LFO4, which went on from these stubs into its own, was removed; they go on into stock's.)
#define MEMCPY_ON MEMCPY
#define MEMSET_ON MEMSET
#define LOAD_SITE 0x400DD3E6
#define SAVE_SITE 0x400DD888

        .text
        .globl  wish_memcpy_stub
wish_memcpy_stub:
        tst.l   wish_n
        beq.s   wish_memcpy_stock       | nothing tracked: nothing to carry
        move.l  12(%sp), %d0
        cmp.l   #SOUND_BYTES, %d0
        bcs.s   wish_memcpy_stock       | smaller than a sound: not ours
        move.l  12(%sp), -(%sp)         | n
        move.l  12(%sp), -(%sp)         | src
        move.l  12(%sp), -(%sp)         | dst
        jsr     wish_on_memcpy
        lea     12(%sp), %sp
wish_memcpy_stock:
        jmp     MEMCPY_ON

| 2026-11-18 (the User's CPU, constant load: the same copies, fewer instructions). The audio interrupt's voice loop
| (0x400274fa, once a voice, 16 a frame) copies four runs of the voice's smoothed row (%a5) into its DSP frame record
| (%a4) through memcpy (%d4, the stub above): 82, 28 and 26 bytes, then 10 (rows +84 / +166 / +194 / +224 into the
| record's +218 / +300 / +328 / +354: the first three one run of 136 bytes, the record's 146 bytes one run). Entered by
| a jsr in place of the four calls (dnfw.waverider.coldfire VOICE_COPY_SITE); the same bytes in the same order, the
| row and the record apart (0x800068e4.. and 0x80005e60..); then the loop's own steps (%a5 += 202, %a4 += 146).
| %d0, %d1, %a0, %a1 left as the fourth memcpy left them: dst, 28, src + 10, dst + 10.
        .globl  wish_voice_copy
wish_voice_copy:
        lea     84(%a5), %a0
        lea     218(%a4), %a1
        .rept   34
        move.l  (%a0)+, (%a1)+
        .endr
        lea     224(%a5), %a0
        lea     354(%a4), %a1
        move.l  %a1, %d0
        move.l  (%a0)+, (%a1)+
        move.l  (%a0)+, (%a1)+
        move.w  (%a0)+, (%a1)+
        moveq   #28, %d1
        lea     202(%a5), %a5
        lea     146(%a4), %a4
        rts

| 2026-12-14 (the User's DN2, 1.1.0 RC: a project with all 16 tracks on MIDI idles at 71 % DSP). The same loop then
| writes each voice's machine type into the frame (frame + 148 + 2 v) from the voice's mirror (0x80003af0 + 153 v +
| 3468), the sound a note last copied into it (0x4002549c); the DSP renders every voice by that type, sounding or
| not. A voice keeps its sound when its track goes to MIDI (a MIDI track's note never reaches a voice), so those
| idle voices went on costing their synth's render (a silent FM TONE ~11k DSP cycles). Entered by a jsr in place of
| the type's `move.b 3468(%a0),%d0 ; ext.w %d0` (dnfw.waverider.coldfire VOICE_TYPE_SITE): stock's two
| instructions, then, while no track of the playing kit (0x800052a0: kit + 52 + 1163 t + 0xDE) is on anything but
| MIDI (4), type 4 for every voice. The voices' stored sounds and mirrors are not touched: the first frame with a
| track off MIDI again (MACHINE SEL, a kit loaded) carries each voice's own type, and a note copies its sound in
| before the frame it starts in, as stock. The kit is read once a frame, at its first voice (%d2 = 2 v + 2 = 2),
| into wish_vt_midi. %d1 and %a1 are free here (the loop's next write of each comes before any read: wish_voice_copy
| sets %d1, the loop's top %a1); %d0's high half is never read before the loop's move.l into it.
| In its own section, the hot list's last entry (dnfw.waverider.cpage HOT, 2026-12-22): this file's .text fills its pin.
        .section .text.wish_voice_type, "ax", @progbits
        .globl  wish_voice_type
wish_voice_type:
        moveq   #2, %d1
        cmp.l   %d1, %d2
        bne.s   4f                      | voices 1..15: the frame's first voice decided
        moveq   #0, %d1                 | not masked unless every track is MIDI
        move.l  0x800052A0, %d0         | the playing kit (stock's kit load, 0x40025af4)
        beq.s   3f                      | none yet (power-on)
        movea.l %d0, %a1
        lea     52+0xDE(%a1), %a1       | track 0's machine type
        moveq   #16, %d1
1:      moveq   #0, %d0
        move.b  (%a1), %d0
        subq.l  #4, %d0
        bne.s   2f                      | a track off MIDI: every voice keeps its type
        lea     1163(%a1), %a1
        subq.l  #1, %d1
        bne.s   1b
        moveq   #1, %d1                 | all 16 on MIDI
        bra.s   3f
2:      moveq   #0, %d1
3:      move.l  %d1, wish_vt_midi
4:      move.b  3468(%a0), %d0          | stock's: the voice's type, from its mirror
        ext.w   %d0
        tst.l   wish_vt_midi
        beq.s   5f
        moveq   #4, %d0                 | no track can play it: MIDI, rendered as nothing
5:      rts

        .data
        .align  2
        .globl  wish_vt_midi
wish_vt_midi:   .long   0               | 1 while every track of the playing kit is MIDI (wish_voice_type, a frame)
        .text

| 2026-11-18 (the same): just past that loop the interrupt copies 18, 16, 22 and 16 bytes through memcpy, one run of 72
| (its %a2 + 3330 into 0x80006868: the source 0x80003af0.. and the destination apart), then steps %a2 by 3402 and pops
| their arguments. Entered by a jsr in place of the four (POST_COPY_SITE); %d0, %d1, %a0, %a1 as the fourth memcpy
| left them (0x800068a0, 28, src end, 0x800068b0).
        .globl  wish_post_copy
wish_post_copy:
        lea     3330(%a2), %a0
        lea     0x80006868, %a1
        .rept   18
        move.l  (%a0)+, (%a1)+
        .endr
        move.l  #0x800068a0, %d0
        moveq   #28, %d1
        lea     3402(%a2), %a2
        rts

        .globl  wish_memset_stub
wish_memset_stub:
        tst.l   wish_n
        beq.s   wish_memset_stock
        move.l  12(%sp), %d1
        cmp.l   #SOUND_BYTES, %d1
        bcs.s   wish_memset_stock
        move.l  12(%sp), -(%sp)         | n
        move.l  12(%sp), -(%sp)         | fill
        move.l  12(%sp), -(%sp)         | dst
        jsr     wish_on_memset
        lea     12(%sp), %sp
wish_memset_stock:
        jmp     MEMSET_ON

        .globl  wish_load_stub
wish_load_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %a3, -(%sp)             | stored
        move.l  %a2, -(%sp)             | live
        jsr     wish_load
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        .globl  wish_load_displaced
wish_load_displaced:
        mvs.b   28(%a2), %d0
        moveq   #WR_LOAD_BOUND, %d2
        jmp     LOAD_SITE + 6

        .globl  wish_save_stub
wish_save_stub:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %a3, -(%sp)             | live
        move.l  %a2, -(%sp)             | stored
        jsr     wish_save
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        .globl  wish_save_displaced
wish_save_displaced:
        mvs.b   54(%a2), %d0
        move.l  (%a0,%d0.l*4), %d0
        jmp     SAVE_SITE + 8
