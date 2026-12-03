| Full-speed USB AUDIO/MIDI, stage 1 (docs/design/system/usb-fs-audio.md; usbfs.c says what and why).
        .text

| Hook P, at 0x40006f94 in stock 1.12's USB bottom half (0x40006e9a), the first instruction of the SETUP branch (was:
| move.l #1000,%d0 -- 6 bytes, now a jsr). Runs once a SETUP packet, before the request is dispatched. Replays the move;
| every other register comes back as it was (d1, a0, a1 are C's scratch: saved here).
        .globl  usbfs_speed_hook
usbfs_speed_hook:
        lea     -12(%sp), %sp
        movem.l %d1/%a0-%a1, (%sp)
        jsr     usbfs_speed
        movem.l (%sp), %d1/%a0-%a1
        lea     12(%sp), %sp
        move.l  #1000, %d0
        rts

| Hook U, at 0x40006efe in the bottom half's suspend/disconnect branch, after stock's teardown (was: clr.l 0x4058f288 -- 6 bytes, now a jsr).
| Replays the clear, then lets the C side put the saved mode back when the mode was switched here.
        .globl  usbfs_unplug_hook
usbfs_unplug_hook:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        jsr     usbfs_unplug
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        clr.l   0x4058f288
        rts

| Mode 5's setup function for a full-speed link, the table entry's +0 (SET_CONFIGURATION calls it with the configuration in 4(%sp)): stock's
| 0x400040a6 as it is, then the three audio dQH capabilities it wrote for high speed made full speed (EP2 IN, the feedback: 0x40040000 -> 0x40030000,
| max packet 3; EP3 IN and OUT: 0x40380000 -> 0x41880000, max packet 392) and the MIDI endpoints configured again by stock's own full-speed variant
| 0x400044c2 (bulk 64; stock's setup used 0x400044b8, high speed). Nothing else of stock's setup depends on the speed.
        .globl  usbfs_setup
usbfs_setup:
        move.l  4(%sp), -(%sp)
        jsr     0x400040a6
        addq.l  #4, %sp
        move.l  #0x40030000, %d0
        move.l  %d0, 0x80000140
        move.l  #0x41880000, %d0
        move.l  %d0, 0x800001c0
        move.l  %d0, 0x80000180
        move.l  4(%sp), -(%sp)
        jsr     0x400044c2
        addq.l  #4, %sp
        rts

| ======================= stage 2: the audio path (docs/design/system/usb-fs-audio.md section 2) =======================
| Each stub replaces a window of stock instructions by a jsr and replays them; with usbfs_on == 0 it does exactly what the window
| did (every register, every byte written), with usbfs_on == 1 the full-speed value. FS_IN / FS_OUT: the SRAM rings, 16 packets of
| 392 bytes each, 0x80009700 .. 0x8000c800 (stock clears this range at SET_CONFIGURATION and uses nothing in it).
        .set    FS_IN,  0x80009700
        .set    FS_OUT, 0x8000af80

| F1 0x40003d1e (was moveq #6,%d0 ; moveq #-1,%d5 ; clr.l 0x4058eed0): the IN fill's restart: frames in the first packet
        .globl  usbfs_in_reset
usbfs_in_reset:
        moveq   #6, %d0
        tst.l   usbfs_on
        beq.s   1f
        moveq   #48, %d0
1:      moveq   #-1, %d5
        clr.l   0x4058eed0
        rts

| F2 0x40003dbe (was move.l %d1,%d5 ; lsl.l #3,%d5 ; lsl.l #6,%d1 ; sub.l %d5,%d1 ; add.l #0x80009000,%d1): IN ring slot
        .globl  usbfs_in_slot
usbfs_in_slot:
        move.l  %d1, %d5
        lsl.l   #3, %d5
        tst.l   usbfs_on
        bne.s   1f
        lsl.l   #6, %d1
        sub.l   %d5, %d1
        add.l   #0x80009000, %d1
        rts
1:      bsr.w   usbfs_x392                      | d1 = idx x 392 (d5 = idx x 8 as stock leaves it)
        add.l   #FS_IN, %d1
        rts

| F3 0x40003ea6 (was move.l 0x40287a84,%d0): the rate added per packet: x8 (frames per FRINDEX unit -> per 1 ms frame); the
| packet just queued (0x40287a8c frames) is noted
        .globl  usbfs_in_rate
usbfs_in_rate:
        move.l  0x40287a84, %d0
        tst.l   usbfs_on
        beq.s   1f
        move.l  0x40287a8c, -(%sp)
        clr.l   -(%sp)
        bsr.w   usbfs_notew
        addq.l  #8, %sp
        lsl.l   #3, %d0
1:      rts

| F6 0x40003a2e (was move.b #31,%d1 ; and.l %d0,%d1): the SOF phase of the IN callback, in frames: up to 48 at full speed
        .globl  usbfs_cb_mask
usbfs_cb_mask:
        move.b  #31, %d1
        tst.l   usbfs_on
        beq.s   1f
        move.b  #63, %d1
1:      and.l   %d0, %d1
        rts

| O1 0x400038cc (was move.l #0x380080,%d3): the OUT dTD's token: 56 bytes (392), interrupt on completion, active
        .globl  usbfs_out_tok
usbfs_out_tok:
        move.l  #0x00380080, %d3
        tst.l   usbfs_on
        beq.s   1f
        move.l  #0x01880080, %d3
1:      rts

| O2 0x400038fc (was move.l %d0,%d1 ; lsl.l #3,%d1 ; lsl.l #6,%d0 ; sub.l %d1,%d0 ; add.l #0x80009380,%d0): OUT ring slot
        .globl  usbfs_out_slot
usbfs_out_slot:
        move.l  %d0, %d1
        lsl.l   #3, %d1
        tst.l   usbfs_on
        bne.s   1f
        lsl.l   #6, %d0
        sub.l   %d1, %d0
        add.l   #0x80009380, %d0
        rts
1:      move.l  %d5, -(%sp)                     | stock's O2 leaves d5 alone: kept
        move.l  %d0, %d1
        bsr.w   usbfs_x392                      | d1 = idx x 392, d5 = idx x 8
        move.l  %d1, %d0
        move.l  %d5, %d1                        | d1 = idx x 8 as stock leaves it
        move.l  (%sp)+, %d5
        add.l   #FS_OUT, %d0
        rts

| O3 0x4000391e (was moveq #56,%d0 ; move.l #0xdead0001,%a0@): the OUT dTD's length for the reader; counts a post
        .globl  usbfs_out_len
usbfs_out_len:
        moveq   #56, %d0
        tst.l   usbfs_on
        beq.s   1f
        move.l  #392, %d0
        addq.l  #1, usbfs_rec+0x7c
1:      move.l  #0xdead0001, (%a0)
        rts

| B1 0x400039a8 (was move.l 4(%sp),%d1 ; byterev %d1 ; move.l %d1,%a1@(0,%d0:l:4)): the feedback value. The argument is the
| 16.16 rate (frames per FRINDEX unit); at full speed 10.14 frames per ms = x8 / 4 = x2; stock's byterev then gives the
| little-endian bytes, the dTD sends the first three
        .globl  usbfs_fb_value
usbfs_fb_value:
        move.l  8(%sp), %d1                     | (the jsr pushed 4)
        tst.l   usbfs_on
        beq.s   1f
        add.l   %d1, %d1
        move.l  %d1, -(%sp)
        pea     1
        bsr.w   usbfs_notew
        addq.l  #8, %sp
1:      .short  0x02c1                          | byterev %d1
        move.l  %d1, (%a1,%d0.l*4)
        rts

| B2 0x400039d4 (was move.l #0x40080,%d0): the feedback dTD's token: 4 bytes (3)
        .globl  usbfs_fb_tok
usbfs_fb_tok:
        move.l  #0x00040080, %d0
        tst.l   usbfs_on
        beq.s   1f
        move.l  #0x00030080, %d0
1:      rts

| B3 0x400039e8 (was moveq #4,%d1 ; move.l %d1,%a0@(32)): the feedback dTD's length for the bookkeeping
        .globl  usbfs_fb_len
usbfs_fb_len:
        moveq   #4, %d1
        tst.l   usbfs_on
        beq.s   1f
        moveq   #3, %d1
1:      move.l  %d1, 32(%a0)
        rts

| d1 = d1 x 392 (x 256 + x 128 + x 8; the ColdFire's mulu.l takes no immediate); d5 = d1 x 8 on return (the IN ring slot's stock leftover)
usbfs_x392:
        move.l  %d1, -(%sp)
        lsl.l   #8, %d1
        move.l  (%sp), %d5
        lsl.l   #7, %d5
        add.l   %d5, %d1
        move.l  (%sp)+, %d5
        lsl.l   #3, %d5
        add.l   %d5, %d1
        rts

| F5 0x4000655e (was jsr 0x40003b32): the IN start (SET_INTERFACE alt != 0, interface 2): stock's, or the full-speed prime
        .globl  usbfs_in_start
usbfs_in_start:
        tst.l   usbfs_on
        bne.s   1f
        jmp     0x40003b32
1:      jmp     usbfs_in_prime

| stock 1.12's IN start 0x40003b32 .. 0x40003bff (208 bytes), the full-speed copy: changed -- 2 packets (stock 11), each 48 frames
| (384 bytes, token 0x01800080; stock 6 frames, 48), the ring slot as usbfs_in_slot; the pc-relative lea and the closing braw made
| absolute. The callback pointer of the first packet stays stock's 0x400039fe (usbfs_cb_mask widens its mask)
        .globl  usbfs_in_prime
usbfs_in_prime:
        lea     -28(%sp), %sp
        moveq   #1, %d0
        movem.l %d2-%d4/%a2-%a5, (%sp)
        move.l  32(%sp), %d4
        clr.l   %d3
        move.l  %d0, 0x4058eedc
        move.l  %d0, 0x4058eed4
        move.l  %d0, 0x4058eed0
        lea     0x400036c0, %a4
        lea     0x4013419c, %a5
        lea     0x40005a86, %a3
        addq.l  #1, usbfs_rec+0x78
2:      jsr     (%a4)
        move.l  0x4058eea0, %d2
        moveq   #15, %d1
        movea.l %d0, %a2
        move.l  %d2, %d0
        addq.l  #1, %d0
        cmp.l   %d0, %d1
        bcs.s   3f
        move.l  %d0, 0x4058eea0
        bra.s   4f
3:      clr.l   0x4058eea0
4:      pea     0x180
        move.l  %d2, %d0                        | x 392 = x 256 + x 128 + x 8
        lsl.l   #8, %d2
        move.l  %d0, %d1
        lsl.l   #7, %d1
        add.l   %d1, %d2
        lsl.l   #3, %d0
        add.l   %d0, %d2
        add.l   #FS_IN, %d2
        move.l  %d2, -(%sp)
        jsr     (%a5)
        move.l  %d2, 8(%a2)
        add.l   #4096, %d2
        addq.l  #8, %sp
        and.l   #-4096, %d2
        move.l  #0x01800080, %d0
        move.l  #384, %d1
        move.l  %d2, 12(%a2)
        move.l  %d0, 4(%a2)
        move.l  #0xdead0001, (%a2)
        move.l  %d1, 32(%a2)
        tst.l   %d3
        bne.s   5f
        move.l  #0x400039fe, %d0
        move.l  %d0, 36(%a2)
        bra.s   6f
5:      clr.l   36(%a2)
6:      move.l  %a2, -(%sp)
        pea     7
        jsr     (%a3)
        addq.l  #1, %d3
        addq.l  #8, %sp
        moveq   #2, %d1
        cmp.l   %d3, %d1
        bne.w   2b
        move.l  %d4, 0x4058eebc
        movem.l (%sp), %d2-%d4/%a2-%a5
        lea     28(%sp), %sp
        jmp     0x40003a92

| R 0x40003f8a (was move.w 4(%a2),%d1 ; move.l 0x4058ee74,%d4 ; mvz.w %d1,%d1 ; sub.l %d1,%d0 ; lsr.l #3,%d0): the OUT reader, bytes of the packet it took
| (a2 the dTD, d0 its length): counted, then the frames as stock
        .globl  usbfs_out_rd
usbfs_out_rd:
        move.w  4(%a2), %d1
        move.l  0x4058ee74, %d4
        .short  0x73c1                          | mvz.w %d1,%d1
        sub.l   %d1, %d0
        tst.l   usbfs_on
        beq.s   1f
        tst.l   %d4                             | d4 = the offset already read: only a packet's first visit is counted
        bne.s   1f
        move.l  %d0, -(%sp)
        pea     2
        bsr.w   usbfs_notew
        addq.l  #8, %sp
1:      lsr.l   #3, %d0
        rts

| the counters' common wrapper: the kind and the value pushed by the stub (kind on top), the stub pops them; d0, d1, a0, a1 come back as they were
usbfs_notew:
        lea     -16(%sp), %sp
        movem.l %d0-%d1/%a0-%a1, (%sp)
        move.l  24(%sp), -(%sp)                 | the value
        move.l  24(%sp), -(%sp)                 | the kind
        jsr     usbfs_note
        addq.l  #8, %sp
        movem.l (%sp), %d0-%d1/%a0-%a1
        lea     16(%sp), %sp
        rts

