| Live control's sequencer hooks in stock OS 1.12 (csrc/livectl/live.c, rt.c, docs/design/live-control/live-control.md).
| Each replaces one 6-byte stretch with a jmp (lc_ins: a jsr); the shim replays the replaced instructions and jumps
| back. Push off (lc_on 0; lc_mout: nothing ready): one test and the replay, nothing else. Otherwise d0, d1, a0, a1 are
| saved around the C (every register is live in the ISRs; the C keeps the rest).
|   lc_tick  the tick ISR, after a track's step is built (one step AHEAD of its sound): rt.c lc_built
|   lc_ins   the tick ISR's call that queues the built record with its due time: rt.c lc_due
|   lc_isr   the audio ISR, after it released what is due, where it posts to the MIDI-out task: rt.c lc_rt_isr
|   lc_mout  the MIDI-out task, its pass done, before it waits again: rt.c lc_rt_mout (the notes and steps out)

        .text

| The sequencer tick's per-track trigger 0x400da0b8 (was: move.l %d0,%d5 ; lea 28(%sp),%sp; then 0x400da0be
| beq.s on the flags the move set). Reached from both builders' calls (0x400da098, 0x400da0b4), for each track whose
| step starts, a note or not (d0 0). %d4 is the tick count the step's time is made of ((d4 - 1) x 900000 + 0x42c4f900).
        .globl  lc_tick
lc_tick:
        tst.b   lc_on
        beq.s   9f
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %d4, -(%sp)                     | the tick count
        pea     20(%sp)                         | the builder's arguments
        move.l  %d0, -(%sp)                     | its record (0: none)
        jsr     lc_built
        lea     12(%sp), %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
9:      move.l  %d0, %d5
        lea     28(%sp), %sp
        jmp     0x400da0be

| The tick's call 0x400da184 (was: jsr 0x40138e3c, the queue's insert (record, time); now jsr lc_ins): every built
| record that plays goes through it with its due time. lc_due gives that time to the record's staged notes, then the
| insert itself with the caller's arguments and return address untouched.
        .globl  lc_ins
lc_ins:
        tst.b   lc_on
        beq.s   9f
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  24(%sp), -(%sp)                 | the time (the insert's second argument)
        move.l  24(%sp), -(%sp)                 | the record (its first)
        jsr     lc_due
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
9:      jmp     0x40138e3c

| The audio ISR at 0x40026f26 (was: tst.l -180(%fp) ; beq.s 0x40026f68: stock's MIDI-out list, posted at 0x40026f2c
| when there is one). %fp is the ISR's frame: -48 its now (the due test's), -180 the list. lc_rt_isr moves what is due
| to ready and posts a message of its own when stock posts none; then stock's test, its branches made absolute.
        .globl  lc_isr
lc_isr:
        tst.b   lc_on
        beq.s   8f
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  -48(%fp), -(%sp)                | now
        move.l  -180(%fp), -(%sp)               | stock's list (0: stock posts nothing this call)
        jsr     lc_rt_isr
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
8:      tst.l   -180(%fp)
        beq.s   9f
        jmp     0x40026f2c
9:      jmp     0x40026f68

| The MIDI-out task's loop head 0x4012ac98 (was: pea 0x445ff870, then jsr 0x40001928 its wait): reached after each
| pass, when stock's MIDI bytes of that pass are out (0x4012a36c). %a5 is the message the pass handled (0x4012aca8).
| Nothing ready (lc_rt_rdy 0): one test and the replay.
        .globl  lc_mout
lc_mout:
        tst.b   lc_rt_rdy
        beq.s   9f
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  %a5, -(%sp)                     | the message
        jsr     lc_rt_mout
        addq.l  #4, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
9:      pea     0x445ff870
        jmp     0x4012ac9e

| 0x400d907a's per-track trigger 0x400d9236 (each track's start record, built ahead: at STOP for the next PLAY, at a
| pattern's switch, a preview from the UI) (was: lea 28(%sp),%sp ; tst.l %d0; then 0x400d923c beq.s). Reached from both
| builders' calls (0x400d91ea, 0x400d9232). Always calls lc_note, a record or not (that track's kept notes follow the
| record; this path is not the tick's, it runs at STOP, a switch, an edit).
        .globl  lc_start
lc_start:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        pea     1.w                             | src 1: 0x400d907a
        pea     20(%sp)
        move.l  %d0, -(%sp)
        jsr     lc_note
        lea     12(%sp), %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        lea     28(%sp), %sp
        tst.l   %d0
        jmp     0x400d923c

| Stage 2 (2026-11-24): ERASE. The tick's per-track trigger, BEFORE the builder reads the step: 0x400da036 (was:
| movea.l 0x42c5b9ac,%a0, the kit; 6 bytes). Here %d2 is the track, %d5 the pattern the builder is handed, %d7 the
| track's step byte (0x42c5b964 + t). ERASE off (lc_erm 0): one test, the replay, the jmp. On: lc_erase(track,
| pattern, step) deletes the step's trig before the builder sees it (live.c / edit.c), d0, d1, a0, a1 saved.
        .globl  lc_pre
lc_pre:
        tst.w   lc_erm
        beq.s   9f
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        movea.l %d7, %a0
        moveq   #0, %d0
        move.b  (%a0), %d0
        move.l  %d0, -(%sp)                     | the step
        move.l  %d5, -(%sp)                     | the pattern
        move.l  %d2, -(%sp)                     | the track
        jsr     lc_erase
        lea     12(%sp), %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
9:      movea.l 0x42c5b9ac, %a0
        jmp     0x400da03c

| Stage 12 (2026-11-30): change signals. The vtable slot 16 (the change notice every model sends its views) of the track model
| class (0x401def50, was 0x40052ed2) and of the pattern model class (0x401dc688, was 0x4003c51a) point here (coldfire.py LC_VT_SLOTS):
| one counter, then stock's own function with the caller's arguments untouched. The notice's callers pass everything on the
| stack, a0 held the function pointer and is dead. Never reached from the tick or the audio path (measured idle and playing: none).
        .globl  lc_edit_trk
lc_edit_trk:
        lea     lc_edits, %a0
        addq.l  #1, (%a0)
        jmp     0x40052ed2

        .globl  lc_edit_pat
lc_edit_pat:
        lea     lc_edits, %a0
        addq.l  #1, (%a0)
        jmp     0x4003c51a
