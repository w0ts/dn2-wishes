| Stock's DSP link and USB passes in the audio interrupt, the same bytes with less work (OS 1.12; the study
| scratch/dup-study.md, the User 2026-11-18: items 1, 2, 3). Each is entered by a jmp (jsr for the installer) at a
| whole stock instruction, replays what the jump displaced where needed, and leaves memory, the stack above its
| entry, the peripherals and every register the interrupt reads afterwards as stock's instructions leave them.
| Proofs: test/stocklink/ (unicorn harnesses: stock's code and ours on the same random inputs, every byte and
| every peripheral write compared, with negative controls).
|
| 1. skl_fill (0x400cfa5a in the SPI frame routine 0x400cf922, after its eDMA set-up, before the DMA start): the
|    staging buffer 0x80002510 of the DSPI's eDMA (ch 29) holds a PUSHR long an entry: command 0x8001 above a data
|    word. Stock writes the command and copies the data 7 instructions an entry (1,344 entries), then the command
|    alone into entries 1,344..1,373, then turns the last one's command into 0x0801 (CONT off, EOQ on). Here, for
|    the interrupt's frame (2,688 bytes, the boot's length 2,748): each data entry as one long (the command kept in
|    the register's high half), 2 instructions an entry; the tail commands stored; the same bytes. No state: every
|    byte stock writes is written each call. Any other length: stock's own instructions (replayed, then 0x400cfa62).
| 2. The TDM transmit half (0x4e6e8100 + h << 11, 2 KB uncached): outside mode 6 stock clears it whole every frame
|    (0x4013419c), then the USB-in loop (mode 5, while 0x80005366 is set) writes two slot columns and smp_tdm (our
|    link) may write slots 8..15 of every frame. Here a half is cleared only where something wrote since its last
|    clear: skl_tx_dirty[h] holds the columns (16 slots, 32 frames each) written at the half's last use; the clears
|    are made after smp_tdm (skl_tx_after), of the dirty columns this frame does not write again. A half nothing can
|    vouch for (power-on, mode 6 = Overbridge wrote it, a USB-in slot outside 0..15, the audio interrupt installed
|    again after the service one: skl_isr_install) is cleared whole, as stock. The same words at DMA time.
| 3. skl_usbout (0x400276b2, mode 5 USB audio out): stock calls the getter 0x400253d0 128 times a frame: slots A,
|    A+1 (loop 1) and B-1, B (loop 2) of each of the 32 frames, each an uncached read. Here each distinct channel is
|    read once a frame, and the partner channels are not read at all in stereo (their weight d4 is 0: the MAC is
|    still made, with 0 in the register: the same accumulator and flags). The MAC operations, their order and the
|    stores' order are stock's.

| 7. skl_rcopy (0x400cf956, the same routine's copy of the previous frame's reply, 2,748 B, 0x80001a20 ->
|    0x800053a4): stock's memcpy 0x40134770 in 32-byte blocks instead of 16, then longs, then bytes, its registers
|    left as stock's leaves them (d0 dst, d1 16, a0/a1 past the ends); stock's own routine for a copy under 32 bytes
|    or whose two areas overlap (there the block size could change the bytes).
| 10. (2026-12-02, DN2_REPLY2X, dnfw.waverider.pages.reply2x_on) the audio frame's copy is not made: the two buffers
|    swap roles (section 10 below), stock's readers of the copy and of the raw reply follow two pointers.
|
| All of it only with DN2_STOCK_LINK_FAST (dnfw.waverider.pages.stock_link_fast_on, on by default; the User
| 2026-11-18: "allow if bit identical yes and add a flag to switch back if needed"): off, nothing here is built, no
| stock site is edited and smp_tdm_hook is main's.

#if DN2_STOCK_LINK_FAST
        .text

| ---- 1. the SPI frame's staging fill --------------------------------------------------------------------------
| in: a2 the frame's length (arg 1), a3 the frame (arg 2), d1 L = min(boot length, 2800). d0/d2/a0/a1 free (the
| routine saved d2/a2/a3; after 0x400cfab4 only d0 is written before they are restored).
| 2026-11-26 (t9: the DRUM buzz on the User's DN2, docs/design/machines/drum.md "A frame played twice"): the link's own record,
| read only by the host (the test channel's PEEK, worktrees' capture_next2.py; nothing in the firmware reads it). This
| is reached only by a push the SR test let through (stock skips the whole routine while DSPI SR bit 28 is clear, with
| no timeout: one transfer that never ends stops every later push), so for the audio interrupt's frame:
|   skl_pushes     pushes made (cumulative)
|   skl_push_at    the frame count (0x4058f8d4) at the last one: FRAMES - skl_push_at = audio frames since
|   skl_push_gap   the most audio frames between two pushes since power-on (1: none skipped; the boot's hold-off
|                  of 1,500 frames comes before the first push and is not counted)
|   skl_rx_last    the DSP's block count (block_count.asm, reply word 2) in the last transfer's reply
|   skl_rx_same    pushes whose reply carried the same count as the push before (the SHARC sent no new reply)
|   skl_rx_run, skl_rx_runmax   such pushes in a row now, and the most in a row
| It writes only these words (in our chunk) and d0/d2 (free here; a3 still the frame, a2 its length; with DN2_REPLY2X a0 too, free as well); the flags are
| set again by the cmpa after it. scripts/check_stocklink.py's fill check holds every other byte and register to
| stock's.
FRAMES  = 0x4058F8D4
        .globl  skl_fill
skl_fill:
        cmpa.l  #0x80005E60, %a3                | the audio interrupt's frame (the service push sends 0x4244198c)
        bne.w   8f
        move.l  FRAMES, %d0
        move.l  %d0, %d2
        sub.l   skl_push_at, %d2                | audio frames since the last push
        move.l  %d0, skl_push_at
        tst.l   skl_pushes
        beq.s   1f                              | the first push: no gap yet
        cmp.l   skl_push_gap, %d2
        bls.s   1f
        move.l  %d2, skl_push_gap
1:      addq.l  #1, skl_pushes
        move.l  skl_fcount, %d0                 | 2026-11-26 (link-wd): the frame counter, 1..0xFFFF (never 0: 0 is
        addq.l  #1, %d0                         | "no counter" to the DSP, as stock's frame has it)
        andi.l  #0xFFFF, %d0
        bne.s   3f
        moveq   #1, %d0
3:      move.l  %d0, skl_fcount
        mvz.w   34(%a3), %d2                    | 2026-11-28 (the frame record ring, below): a frame with a trigger mask
        mvz.w   36(%a3), %d0                    | (note on / note off / filter env trig / off: the frame's +34..+41)
        or.l    %d0, %d2
        mvz.w   38(%a3), %d0
        or.l    %d0, %d2
        mvz.w   40(%a3), %d0
        or.l    %d0, %d2
        beq.s   6f
        bsr.w   skl_frring                      | is recorded (one in ~100 pushes: events are rare)
6:
#if DN2_REPLY2X
        jsr     skl_rxw2                        | (10.: the same 6 bytes, the hot code after it unmoved) the DSP's
                                                | block count in the last transfer's reply (word 2): the published one
#else
        move.l  0x80001A28, %d0                 | the DSP's block count in the last transfer's reply (word 2)
#endif
        cmp.l   skl_rx_last, %d0
        bne.s   2f
        addq.l  #1, skl_rx_same
        addq.l  #1, skl_rx_run
        move.l  skl_rx_run, %d0
        cmp.l   skl_rx_runmax, %d0
        bls.s   8f
        move.l  %d0, skl_rx_runmax
        bra.s   8f
2:      move.l  %d0, skl_rx_last
        clr.l   skl_rx_run
8:
        cmpa.l  #2688, %a2
        bne.w   9f
        cmpi.l  #2748, %d1
        bne.w   9f
        lea     0x80002510, %a0
        tst.l   skl_cmds                        | (2026-12-22, cfcpu) the command halves already as this path lays them?
        bne.s   10f
| (2026-12-22, cfcpu, the User's CPU: the same bytes, half the work) the staging's only writer is this routine
| (0x400cf922: this path and stock's below; the watchdog only reads it, the reset clears it, and no DMA writes it).
| Its command halves are laid once: 0x8001 in entries 0..1,372, 0x0801 (CONT off, EOQ on) in 1,373, as the full fill
| left them (stock's: the data entries' and the tail's commands, the last turned into 0x0801), and skl_cmds says so
| until stock's path writes the staging again (9: below clears it; 0 at every load, .data). Each fill then writes
| only the 1,344 data halves, one move a word (was two, with the commands): the same 5,496 bytes at the DMA start
| (the tail's data halves 1,344..1,373 kept, as before). The DMA is not running here: SR bit 28 let the push through.
        move.w  #0x8001, %d0
        move.l  #1373, %d2
13:     move.w  %d0, (%a0)
        addq.l  #4, %a0
        subq.l  #1, %d2
        bne.s   13b
        move.w  #0x0801, (%a0)                  | entry 1,373
        moveq   #1, %d0
        move.l  %d0, skl_cmds
        lea     0x80002510, %a0
10:     moveq   #84, %d2                        | 1,344 data halves: 84 x 16
12:
        .irp    k, 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15
        move.w  (%a3)+, 4*\k+2(%a0)
        .endr
        lea     64(%a0), %a0
        subq.l  #1, %d2
        bne.s   12b
11:     cmpa.l  #0x80005E60 + 2688, %a3         | 2026-11-26 (link-wd): the audio interrupt's frame (a3 past it): the
        bne.s   7f                              | frame counter into entry 21's data half (the frame's bytes 42..43)
        move.l  skl_fcount, %d0
        move.w  %d0, 0x80002510 + 4*21 + 2
7:      jmp     0x400CFAB4                      | the DMA start, as stock
9:      clr.l   skl_cmds                        | (cfcpu) stock's fill below lays its own command halves
        move.l  %a2, %d0                        | any other length: stock's (the two instructions the jmp displaced)
        cmpa.l  #2800, %a2
        jmp     0x400CFA62                      | (ble.s on these flags)

| ---- the frame record ring (2026-11-28, remote debugging step 3; docs/design/system/frame-ring.md) ----------------------
| Called from skl_fill (above) for a push of the audio interrupt's frame whose +34..+41 trigger masks are not all 0. Copies
| the frame's 220-byte header (note, trigger, level, machine, filter arrays), the slot map's words (2,648..2,683: the track
| of each slot at 2,650 + 2 s) and the push's clock, counter and push count into the next of FR_N entries of FR_ENTRY bytes
| at FR_RAM (header FR_HEAD = 64 B: magic 'FRR1', entry size, entries, total, then the three layout words), and moves on.
| Read only by the host (PEEK, dn2tools.framering): nothing in the firmware reads it. The entry's first word (its sequence
| number = the new total) is written last, 0 while the entry is written, so a reader sees a whole entry or none.
| in: a3 the frame. Uses d0, d2, a0, a1 (all free in skl_fill); writes only the ring and skl_fr_ptr.
        .globl  skl_frring
skl_frring:
        move.l  skl_fr_ptr, %d0
        bne.s   4f
        lea     FR_RAM, %a0                     | the first record since the load: the header (the RAM may hold the
        move.l  #0x46525231, (%a0)              | last run's ring: entries are trusted only by their sequence numbers)
        move.l  #FR_ENTRY, %d2
        move.l  %d2, 4(%a0)
        move.l  #FR_N, %d2
        move.l  %d2, 8(%a0)
        clr.l   12(%a0)
        move.l  #220, %d2
        move.l  %d2, 16(%a0)                   | the header bytes copied from the frame's byte 0
        move.l  #2648, %d2
        move.l  %d2, 20(%a0)                  | where the slot-map words copied start in the frame
        move.l  #36, %d2
        move.l  %d2, 24(%a0)                    | ... and how many bytes
        lea     64(%a0), %a0
        move.l  %a0, %d0
4:      movea.l %d0, %a0
        clr.l   (%a0)+
        move.l  FRAMES, (%a0)+
        move.l  skl_fcount, (%a0)+
        move.l  skl_pushes, (%a0)+
        movea.l %a3, %a1
        .rept   55
        move.l  (%a1)+, (%a0)+
        .endr
        lea     2648(%a3), %a1
        .rept   9
        move.l  (%a1)+, (%a0)+
        .endr
        move.l  FR_RAM + 12, %d2
        addq.l  #1, %d2
        move.l  %d2, FR_RAM + 12
        movea.l %d0, %a0
        move.l  %d2, (%a0)                      | the sequence number last
        lea     FR_ENTRY(%a0), %a0
        cmpa.l  #FR_RAM + 64 + FR_N * FR_ENTRY, %a0
        blo.s   5f
        lea     FR_RAM + 64, %a0
5:      move.l  %a0, skl_fr_ptr
        rts

| ---- 9. the push watchdog (2026-11-26, link-wd; docs/design/machines/drum.md "A frame played twice", "The watchdog") ----------
| At 0x400cf960 (the SR test: move.l 0xec03802c,%d0 ; btst #28,%d0; then beq.w to the routine's exit 0x400cfb04).
| Stock skips the push while DSPI SR bit 28 (EOQF) is clear, with no timeout: one transfer that never ends stops
| every later push until power-off. Here, as stock, with three additions:
|  - a push that passes records the DSPI's transfer count (TCR, its high half TCNT: the 16-bit SPI frames clocked
|    out since power-on) in skl_wd_tcnt0 and sets the skip run to 0;
|  - a skip of the audio interrupt's frame (a3 0x80005e60; the service push 0x4244198c is not counted) adds 1 to
|    skl_wd_run; under WD_N in a row it is stock's skip (d0 the SR word, as stock leaves it);
|  - the WD_N-th skip in a row re-arms the link (skl_wd_fire below) and counts it (skl_wd_fires).
| A healthy transfer (2,748 bytes at SCK = f/3) ends within its frame; WD_N = 16 frames (10.7 ms) would need SCK under
| 2.1 MHz. Nothing here runs on a push that passes but the TCR read and two stores.
DSPI_MCR  = 0xEC038000
DSPI_TCR  = 0xEC038008
DSPI_SR   = 0xEC03802C
EDMA_ES   = 0xFC044004
EDMA_ERRL = 0xFC04402C                          | write 1 to clear (channels 0..31)
EDMA_SERQ = 0xFC044018                          | (stock's own order: CERQ 29, 28 before a push, SERQ 29, 28 after)
EDMA_CERQ = 0xFC044019
TCD28     = 0xFC045380                          | eDMA 28: POPR -> 0x80001a20 (the reply), 16-bit
TCD29     = 0xFC0453A0                          | eDMA 29: 0x80002510 (the staging, a PUSHR long an entry) -> PUSHR
MCR_RUN   = 0x80010C00                          | stock's init (0x400cf5fa): master, PCS0 idle high, both FIFOs
                                                | cleared, not halted
WD_N      = 16
        .globl  skl_wd
skl_wd:
        move.l  DSPI_SR, %d0                    | stock's two instructions (0x400cf960)
        btst    #28, %d0
        beq.s   1f
        movea.l DSPI_TCR, %a0                   | a push: the count before it (a0/a1: the push sets both before
        move.l  %a0, skl_wd_tcnt0               | it reads them; the fill check skips them as for skl_fill)
        clr.l   skl_wd_run
        jmp     0x400CF96E                      | the push, as stock (its cmpa sets the flags again)
1:      cmpa.l  #0x80005E60, %a3                | the audio interrupt's frame only
        bne.s   8f
        movea.l skl_wd_run, %a0
        addq.l  #1, %a0
        move.l  %a0, skl_wd_run
        cmpa.l  #WD_N, %a0
        bcc.w   skl_wd_fire
8:      jmp     0x400CFB04                      | stock's skip (d0 the SR word, the flags of its btst unread there)

| The re-arm. Each step names the fact it rests on; anything not proved on the unit says so (docs/design/machines/drum.md).
|  1. eDMA 29 and 28's requests off (stock's CERQ, as before each push); wait (bounded) for a minor loop under way.
|  2. The record: SR, MCR, the eDMA error status and error bits, TCNT, CITER and CSR of eDMA 29.
|  3. k, the words of the stopped frame the SHARC already holds, two ways:
|       kt = TCNT now - TCNT at the push (16 bits: the frames clocked out; the documented TCNT, never read by stock:
|            unverified on the unit),
|       kd = the entries eDMA 29 took from the staging (1374 - CITER, or all when its DONE is set) - TXCTR (SR 15:12,
|            the entries still in the transmit FIFO).
|     Resume only when both agree and 0 < k < W (W = the frame's words: min(link length, 2800) / 2, 1,374):
|     the rest of the SAME staged frame (entries k .. W-1, still intact: only the push's fill writes the staging)
|     is sent, so the SHARC's receive DMA, k words into its frame, completes it in step; this frame's push is
|     skipped (the resumed transfer is this frame's), the next one is normal. Otherwise (k = 0: nothing went out;
|     the two counts disagree; k out of range or the counter wrapped) the link is re-armed fresh and this frame's
|     push goes (stock's push from 0x400cf96e: both TCDs, the FIFOs, the flags, the requests). Whether the SHARC's
|     SPI re-synchronises on chip select by itself is unverified (no ADSP-2156x manual here).
|  4. Both ways: the DSPI halted, its FIFOs cleared, the eDMA error bits of 28/29 cleared (ERRL, write-1-to-clear),
|     the DSPI running again as stock's init leaves it (MCR_RUN).
| Uses d0-d2/a0/a1 (d1/d2 saved; d0, a0, a1 are the push's or free at stock's exit). Peripheral writes: listed
| one by one in scripts/check_stocklink.py's wd check, which holds them.
skl_wd_fire:
        lea     -8(%sp), %sp
        movem.l %d1-%d2, (%sp)
        clr.l   skl_wd_run
        addq.l  #1, skl_wd_fires
        move.l  0x4058F8D4, %d0                 | the frame count at the re-arm
        move.l  %d0, skl_wd_at
        moveq   #29, %d0                        | 1. requests off
        move.b  %d0, EDMA_CERQ
        moveq   #28, %d0
        move.b  %d0, EDMA_CERQ
        moveq   #64, %d1                        | a minor loop under way (CSR ACTIVE, bit 6) ends in a few cycles
2:      mvz.w   TCD29 + 0x1E, %d0
        btst    #6, %d0
        beq.s   3f
        subq.l  #1, %d1
        bne.s   2b
3:      move.l  DSPI_SR, %d0                    | 2. the record
        move.l  %d0, skl_wd_sr
        move.l  DSPI_MCR, %d0
        move.l  %d0, skl_wd_mcr
        move.l  EDMA_ES, %d0
        move.l  %d0, skl_wd_es
        move.l  EDMA_ERRL, %d0
        move.l  %d0, skl_wd_err
        mvz.w   TCD29 + 0x14, %d0               | CITER (ELINK off: 15 bits)
        move.l  %d0, skl_wd_citer
        mvz.w   TCD29 + 0x1E, %d0
        move.l  %d0, skl_wd_csr
        move.l  DSPI_TCR, %d0                   | 3. kt
        move.l  %d0, skl_wd_tcnt
        sub.l   skl_wd_tcnt0, %d0
        swap    %d0
        andi.l  #0xFFFF, %d0
        move.l  %d0, skl_wd_kt
        move.l  0x42441958, %d1                 | W = min(the link length, 2800) / 2, as the push's
        cmpi.l  #2800, %d1
        bls.s   4f
        move.l  #2800, %d1
4:      lsr.l   #1, %d1
        move.l  skl_wd_csr, %d2                 | kd = (DONE ? W : W - CITER) - TXCTR
        btst    #7, %d2
        bne.s   5f
        move.l  skl_wd_citer, %d2
        andi.l  #0x7FFF, %d2
        bra.s   6f
5:      moveq   #0, %d2
6:      neg.l   %d2
        add.l   %d1, %d2
        move.l  skl_wd_sr, %d0
        lsr.l   #8, %d0
        lsr.l   #4, %d0
        andi.l  #0xF, %d0
        sub.l   %d0, %d2
        move.l  %d2, skl_wd_kd
        move.l  skl_wd_kt, %d0
        cmp.l   %d0, %d2                        | the two counts agree?
        bne.w   20f
        tst.l   %d0
        beq.w   20f                             | k = 0: nothing went out
        cmp.l   %d1, %d0
        bcc.w   20f                             | k >= W: out of range
        | -- resume: entries k .. W-1 of the staged frame, replies to 0x80001a20 + 2k (d0 = k, d1 = W)
        addq.l  #1, skl_wd_resumes
        move.l  %d0, skl_wd_k
        sub.l   %d0, %d1                        | d1 = W - k, the words left
        bsr.w   skl_wd_halt                     | 4.
        move.l  %d0, %d2
        lsl.l   #2, %d2
        addi.l  #0x80002510, %d2
        move.l  %d2, TCD29 + 0x00               | eDMA 29, as the push programs it but from entry k
        move.w  #0x0202, %d2
        move.w  %d2, TCD29 + 0x04
        moveq   #4, %d2
        move.w  %d2, TCD29 + 0x06
        move.l  %d2, TCD29 + 0x08
        moveq   #0, %d2
        move.l  %d2, TCD29 + 0x0C
        move.l  #0xEC038034, %d2
        move.l  %d2, TCD29 + 0x10
        move.w  %d1, TCD29 + 0x14
        moveq   #0, %d2
        move.w  %d2, TCD29 + 0x16
        move.l  %d2, TCD29 + 0x18
        move.w  %d1, TCD29 + 0x1C
        moveq   #8, %d2
        move.w  %d2, TCD29 + 0x1E
        move.l  #0xEC03803A, %d2                | eDMA 28, its replies from word k on
        move.l  %d2, TCD28 + 0x00
        move.w  #0x0101, %d2
        move.w  %d2, TCD28 + 0x04
        moveq   #0, %d2
        move.w  %d2, TCD28 + 0x06
        moveq   #2, %d2
        move.l  %d2, TCD28 + 0x08
        moveq   #0, %d2
        move.l  %d2, TCD28 + 0x0C
        move.l  %d0, %d2
        add.l   %d2, %d2
#if DN2_REPLY2X
        add.l   skl_rdst, %d2                   | (10.: the buffer the stopped push was filling)
#else
        addi.l  #0x80001A20, %d2
#endif
        move.l  %d2, TCD28 + 0x10
        move.w  %d1, TCD28 + 0x14
        moveq   #2, %d2
        move.w  %d2, TCD28 + 0x16
        moveq   #0, %d2
        move.l  %d2, TCD28 + 0x18
        move.w  %d1, TCD28 + 0x1C
        moveq   #8, %d2
        move.w  %d2, TCD28 + 0x1E
        move.l  DSPI_SR, %d2                    | every flag cleared, as the push (0x400cfae4)
        bset    #28, %d2
        move.l  %d2, DSPI_SR
        moveq   #29, %d2                        | requests on, as the push (0x400cfaf4)
        move.b  %d2, EDMA_SERQ
        moveq   #28, %d2
        move.b  %d2, EDMA_SERQ
        movem.l (%sp), %d1-%d2
        lea     8(%sp), %sp
        jmp     0x400CFB04                      | this frame's push skipped: the resumed transfer is its
20:     | -- fresh: the link re-armed, then this frame's push as stock
        clr.l   skl_wd_k                        | (0: the last re-arm was a fresh one)
        bsr.w   skl_wd_halt                     | 4.
        movem.l (%sp), %d1-%d2
        lea     8(%sp), %sp
        jmp     0x400CF96E                      | the push, as stock

| 4.: halt the DSPI with both FIFOs cleared, the error bits of eDMA 28/29 cleared, the DSPI running as stock's init
| leaves it. d2 used.
skl_wd_halt:
        move.l  #MCR_RUN + 1, %d2               | HALT (bit 0) with CLR_TXF/CLR_RXF
        move.l  %d2, DSPI_MCR
        move.l  #0x30000000, %d2                | ERRL bits 29, 28
        move.l  %d2, EDMA_ERRL
        move.l  #MCR_RUN, %d2
        move.l  %d2, DSPI_MCR
        rts

| ---- 7. the reply copy -----------------------------------------------------------------------------------------
MEMCPY  = 0x40134770
| in: the caller's return, dst, src, n (stock's memcpy's arguments, jsr'd at 0x400cf956)
#if DN2_REPLY2X
        .globl  skl_rcopy0                      | (10.: skl_rcopy is the flip's entry, which comes here for any copy
skl_rcopy0:                                     | but the audio frame's; this code unmoved in the hot layout)
#else
        .globl  skl_rcopy
skl_rcopy:
#endif
        movea.l 4(%sp), %a1                     | dst
        movea.l 8(%sp), %a0                     | src
        move.l  12(%sp), %d0                    | n
        moveq   #32, %d1
        cmp.l   %d1, %d0
        blt.s   8f                              | under 32 bytes: stock's
        move.l  %a1, %d1                        | the areas overlap (dst - src or src - dst under n): stock's
        sub.l   %a0, %d1
        bpl.s   1f
        neg.l   %d1
1:      cmp.l   %d0, %d1
        bcs.s   8f
        lea     -28(%sp), %sp
        movem.l %d2-%d7/%a2, (%sp)
        moveq   #32, %d1
        sub.l   %d1, %d0
2:      movem.l (%a0), %d1-%d7/%a2
        lea     32(%a0), %a0
        movem.l %d1-%d7/%a2, (%a1)
        lea     32(%a1), %a1
        subi.l  #32, %d0
        bge.s   2b
        movem.l (%sp), %d2-%d7/%a2
        lea     28(%sp), %sp
        moveq   #28, %d1
        add.l   %d1, %d0                        | what is left, less 4
        bra.s   4f
3:      move.l  (%a0)+, (%a1)+
        subq.l  #4, %d0
4:      bge.s   3b
        addq.l  #4, %d0
        ble.s   6f
5:      move.b  (%a0)+, (%a1)+
        subq.l  #1, %d0
        bgt.s   5b
6:      moveq   #16, %d1                        | as stock's leaves it
        move.l  4(%sp), %d0                     | dst
        rts
8:      jmp     MEMCPY                          | (the stack as the caller left it: stock's returns there)

| ---- 2. the transmit half's clears ----------------------------------------------------------------------------
TX      = 0x4E6E8100
CLEAR   = 0x4013419C                            | stock's clear (dst, n): longs; after 2 KB d0 = 0, d1 = 16, a0 the end

| skl_clr: the half H (d0, 0 or 1) is to be cleared as stock clears it. A half nobody vouches for: stock's clear,
| now (stock's order). Else its dirty columns are noted, to clear after smp_tdm. Keeps all but d0/d1/a0.
skl_clr:
        move.l  %d0, skl_tx_h
        moveq   #1, %d1
        move.l  %d1, skl_tx_armed
        moveq   #0, %d1
        move.l  %d1, skl_tx_written
        move.l  skl_tx_unknown, %d1
        btst    %d0, %d1
        beq.w   1f
        bclr    %d0, %d1
        move.l  %d1, skl_tx_unknown
        moveq   #0, %d1
        move.l  %d1, skl_tx_pending
        lea     skl_tx_dirty, %a0
        move.l  %d1, (%a0,%d0.l*4)
        moveq   #11, %d1
        lsl.l   %d1, %d0
        addi.l  #TX, %d0
        movea.l %d0, %a0                        | (2026-11-21, the User's CPU) stock's clear's 512 long stores, in its
        lea     -24(%sp), %sp                   | order, 8 a movem (stock: 4 clr.l and a 2-instruction loop a 16 B);
        movem.l %d2-%d7, (%sp)                  | then its registers: d0 = 0, d1 = 16, a0 = the half's end
        moveq   #0, %d0
        moveq   #0, %d1
        moveq   #0, %d2
        moveq   #0, %d3
        moveq   #0, %d4
        moveq   #0, %d5
        moveq   #0, %d6
        moveq   #0, %d7
        .irp    k, 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63
        movem.l %d0-%d7, 32*\k(%a0)
        .endr
        lea     0x800(%a0), %a0
        movem.l (%sp), %d2-%d7
        lea     24(%sp), %sp
        moveq   #16, %d1
        rts
1:      lea     skl_tx_dirty, %a0
        move.l  (%a0,%d0.l*4), %d1
        move.l  %d1, skl_tx_pending
        rts

| skl_cols: zero the columns D1 (bit c: slot c, all 32 frames) of half D0. Keeps all but d0/d1/a0.
skl_cols:
        lsl.l   #8, %d0
        lsl.l   #3, %d0
        addi.l  #TX, %d0
        movea.l %d0, %a0
        moveq   #0, %d0
1:      tst.l   %d1
        beq.w   9f
        lsr.l   #1, %d1
        bcc.w   5f
        .irp    f, 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31
        move.l  %d0, 64*\f(%a0)
        .endr
5:      addq.l  #4, %a0
        bra.w   1b
9:      rts

| the registers stock's clear leaves for the code after it (d0 = 0, d1 = 16, a0 = the half's end), from d0 = H
skl_clr_regs:
        moveq   #11, %d1
        lsl.l   %d1, %d0
        addi.l  #TX + 0x800, %d0
        movea.l %d0, %a0
        moveq   #0, %d0
        moveq   #16, %d1
        rts

| 0x40025f66 (was: move.l -56(%fp),%d0 ; moveq #11,%d1): mode 5. Stock: clear (the half), 0x40003ede(0x4664bf4c,
| 32), the mode again; still 5 and the USB-in flag set: slot A (0x80005367) and B (0x80005368) of each frame <- the
| USB-in samples >> 8. Then 0x40026098. The clear's two arguments pushed as stock's (they stay under the next call's
| and are popped with them).
        .globl  skl_mode5
skl_mode5:
        move.l  -56(%fp), %d0
        bsr.w   skl_clr
        move.l  -56(%fp), %d0
        moveq   #11, %d1
        lsl.l   %d1, %d0
        addi.l  #TX, %d0
        pea     0x800
        move.l  %d0, -(%sp)
        move.l  -56(%fp), %d0
        bsr.w   skl_clr_regs
        pea     0x20
        pea     0x4664BF4C
        jsr     0x40003EDE
        jsr     (%a2)                           | the mode (a2 = 0x40006c4a, d5 = 5: stock's)
        lea     16(%sp), %sp
        cmp.l   %d0, %d5
        bne.w   8f
        tst.b   0x80005366
        beq.w   8f
        | the columns the loop writes; a slot outside 0..15 lands elsewhere: the pending clears now (stock's order:
        | zeros before the samples), and nobody vouches for either half from here
        mvs.b   0x80005367, %d3                 | A
        mvs.b   0x80005368, %d4                 | B
        moveq   #15, %d2
        cmp.l   %d3, %d2
        bcs.s   5f                              | (unsigned: also below 0)
        cmp.l   %d4, %d2
        bcs.s   5f
        moveq   #0, %d2
        bset    %d3, %d2
        bset    %d4, %d2
        move.l  %d2, skl_tx_written
        bra.s   6f
5:      move.l  skl_tx_pending, %d1
        move.l  skl_tx_h, %d0
        bsr.w   skl_cols
        moveq   #0, %d2
        move.l  %d2, skl_tx_pending
        moveq   #3, %d2
        move.l  %d2, skl_tx_unknown
        | stock's loop (0x40025fa6..0x40026000), its registers as it leaves them
6:      move.l  -56(%fp), %d0
        moveq   #9, %d2
        mvs.b   0x80005368, %d1
        lea     0x4664BF4C, %a1
        lsl.l   %d2, %d0
        mvs.b   0x80005367, %d2
        lea     0x4664BF50, %a0
        add.l   %d0, %d2
        add.l   %d0, %d1
        lsl.l   #2, %d2
        lsl.l   #2, %d1
        clr.l   %d0
        addi.l  #TX, %d2
        addi.l  #TX, %d1
7:      move.l  %d0, %d4
        movea.l %d2, %a2
        lsl.l   #3, %d4
        move.l  (%a1,%d0.l), %d3
        asr.l   #8, %d3
        movea.l %d1, %a3
        move.l  %d3, (%a2,%d4.l)
        move.l  (%a0,%d0.l), %d3
        asr.l   #8, %d3
        addq.l  #8, %d0
        move.l  %d3, (%a3,%d4.l)
        cmpi.l  #256, %d0
        bne.s   7b
8:      jmp     0x40026098

| 0x40026080 (was: moveq #11,%d4 ; lsl.l %d4,%d1 ; pea 0x800): neither mode 5 nor 6: stock clears the half (d1 = H)
| and goes on at 0x40026098 (d4 = 11, the clear's registers).
        .globl  skl_modex
skl_modex:
        move.l  %d1, %d0
        bsr.w   skl_clr
        move.l  -56(%fp), %d0
        bsr.w   skl_clr_regs
        moveq   #11, %d4
        jmp     0x40026098

| after smp_tdm (csrc/sampler/hooks.S smp_tdm_hook): skl_tx_after(h, sent). A frame that did not come through skl_clr
| (mode 6: Overbridge wrote the half): nobody vouches for that half. Else: a packet sent fills slots 8..15 of every
| frame (link.c's 256 units, RX_WORDS 124); the dirty columns not written this frame are cleared now; the columns
| written this frame become the half's dirty ones. C ABI: d0/d1/a0/a1 free.
        .globl  skl_tx_after
skl_tx_after:
        move.l  4(%sp), %d0                     | h
        tst.l   skl_tx_armed
        bne.s   1f
        move.l  skl_tx_unknown, %d1
        bset    %d0, %d1
        move.l  %d1, skl_tx_unknown
        rts
1:      moveq   #0, %d1
        move.l  %d1, skl_tx_armed
        move.l  skl_tx_written, %d1
        tst.l   8(%sp)
        beq.s   2f
        ori.l   #0xFF00, %d1
2:      move.l  skl_tx_h, %d0
        lea     skl_tx_dirty, %a0
        move.l  %d1, (%a0,%d0.l*4)
        not.l   %d1
        and.l   skl_tx_pending, %d1             | to clear: dirty before, not written now
        moveq   #0, %d0
        move.l  %d0, skl_tx_pending
        move.l  skl_tx_h, %d0
        bra.w   skl_cols                        | (its rts returns to the hook)

| 0x40025576 (was: move.l #0x40025e36,%d0): the audio interrupt installed (power-on, or back from the service
| interrupt 0x400d10f4, which writes the transmit halves itself): nobody vouches for either half.
        .globl  skl_isr_install
skl_isr_install:
        moveq   #3, %d0
        move.l  %d0, skl_tx_unknown
        moveq   #0, %d0
        move.l  %d0, skl_tx_armed
        move.l  #0x40025E36, %d0
        rts

| ---- 8. mode 6's receive-half clear ---------------------------------------------------------------------------
| (2026-11-21, the User's CPU: stock's clear 0x4013419c, 2.4-2.8 % of the CPU on the unit in mode 6, Overbridge
| connected, streaming or not; found by an emulator trace of the interrupt, through stock's indirect jsr (%a2)) at
| 0x400279e8 (was: move.l -56(%fp),%d0 ; moveq #11,%d3 ; pea 0x800): stock then clears the receive half
| (0x4e6e7100 + H << 11, 2 KB, uncached) and the 84 B at 0x800053c0, each through jsr (%a2), a2 = 0x4013419c. Here
| the half as 64 movem.l of 8 zero registers (its 512 long stores ascending, as stock's), the 84 B as 3 movem; the
| four arguments stock pushed left on the stack, its registers and flags as its second clear leaves them (d0 0 from
| -4 + 4, d1 16, a0 0x80005414, a2 0x4013419c, d3 11); on at 0x40027a10.
RX_HALF = 0x4E6E7100
        .globl  skl_rxclr
skl_rxclr:
        move.l  -56(%fp), %d0
        moveq   #11, %d3
        pea     0x800
        lsl.l   %d3, %d0
        addi.l  #RX_HALF, %d0
        move.l  %d0, -(%sp)
        movea.l %d0, %a0
        lea     -20(%sp), %sp
        movem.l %d2/%d4-%d7, (%sp)
        moveq   #0, %d0
        moveq   #0, %d1
        moveq   #0, %d2
        moveq   #0, %d3
        moveq   #0, %d4
        moveq   #0, %d5
        moveq   #0, %d6
        moveq   #0, %d7
        .irp    k, 0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,56,57,58,59,60,61,62,63
        movem.l %d0-%d7, 32*\k(%a0)
        .endr
#if DN2_REPLY2X
        jsr     skl_rrec                        | (10.: the published reply's records; 6 bytes as the lea)
#else
        lea     0x800053C0, %a0
#endif
        movem.l %d0-%d7, (%a0)
        movem.l %d0-%d7, 32(%a0)
        movem.l %d0-%d4, 64(%a0)
        movem.l (%sp), %d2/%d4-%d7
        lea     20(%sp), %sp
        pea     0x54
#if DN2_REPLY2X
        jsr     skl_rrec                        | (10.: stock's arguments and a0, of the published buffer; 12 bytes
        move.l  %a0, -(%sp)                     | as stock's two instructions)
        lea     0x54(%a0), %a0
#else
        pea     0x800053C0
        lea     0x80005414, %a0
#endif
        lea     0x4013419C, %a2
        moveq   #11, %d3
        moveq   #16, %d1
        moveq   #-4, %d0                        | stock's last: addq.l #4,%d0 on -4: 0, Z C X set
        addq.l  #4, %d0
        jmp     0x40027A10

| ---- 3. mode 5's USB audio out ---------------------------------------------------------------------------------
GETTER  = 0x400253D0
RXB     = 0x4E6E7100
OUT1    = 0x4664C074
| in: d0 = 5, d5 = 5, a2 = 0x40006c4a; fp the interrupt's. Out at 0x40027768 with stock's registers but d6 (dead
| there: written before read up to the rte) and, in stereo, nothing read for the partners.
| The frame on the stack: 0 nd (distinct channels), 4..19 their channels, 20..35 their bases (0: through stock's
| getter), 36..51 the operands' slots (x1, y1, x2, y2: an index 0..4, 4 the zero), 52..71 v[0..4], 72.. the loop-2
| operands (32 x 8 B).
        .equ    F_ND, 0
        .equ    F_CH, 4
        .equ    F_BASE, 20
        .equ    F_IX, 36
        .equ    F_V, 52
        .equ    F_L2, 72
        .equ    F_SIZE, 72 + 256
        .globl  skl_usbout
skl_usbout:
        lea     OUT1, %a4
        tst.l   cue_usb                         | 2026-11-30: a track cued (csrc/cue): the headphone mix, below
        bne.w   20f
        tst.b   0x80005362
        bne.s   1f
        clr.l   %d0                             | not streaming: stock's clear of both channels (0x4002777e)
        lea     OUT1 + 4, %a0
2:      clr.l   (%a4,%d0.l)
        clr.l   (%a0,%d0.l)
        addq.l  #8, %d0
        cmpi.l  #256, %d0
        bne.s   2b
        jmp     0x40027768
1:      tst.b   0x80005363
        bne.s   3f
        move.l  #0x80000000, %d3
        clr.l   %d4
        bra.s   4f
3:      move.l  #0xC0000000, %d3
        move.l  %d3, %d4
4:      lea     -F_SIZE(%sp), %sp
        movea.l %sp, %a3                        | the frame
        clr.l   F_ND(%a3)
        clr.l   F_V+16(%a3)                     | v[4] = 0: the operand for a weight of 0
        mvs.b   0x80005364, %d5                 | A
        move.l  %d5, %d0
        bsr.w   skl_ch                          | x1 <- A
        move.l  %d0, F_IX+0(%a3)
        moveq   #4, %d0
        tst.l   %d4
        beq.s   5f
        move.l  %d5, %d0
        addq.l  #1, %d0
        bsr.w   skl_ch                          | y1 <- A + 1 (mono only)
5:      move.l  %d0, F_IX+4(%a3)
        mvs.b   0x80005365, %d5                 | B
        move.l  %d5, %d0
        bsr.w   skl_ch                          | x2 <- B
        move.l  %d0, F_IX+8(%a3)
        moveq   #4, %d0
        tst.l   %d4
        beq.s   6f
        move.l  %d5, %d0
        subq.l  #1, %d0
        bsr.w   skl_ch                          | y2 <- B - 1 (mono only)
6:      move.l  %d0, F_IX+12(%a3)
        | loop 1: per frame the distinct channels read once, then stock's two MACs (A's by d3, A+1's by d4), the store
21:     clr.l   %d2                             | the frame i
7:      bsr.w   skl_reads
        move.l  F_IX+0(%a3), %d0
        move.l  F_V(%a3,%d0.l*4), %d6
        move.l  F_IX+4(%a3), %d0
        move.l  F_V(%a3,%d0.l*4), %d0
        msac.l  %d3, %d6, %acc0
        msac.l  %d4, %d0, %acc0
        movclr.l %acc0, %d0
        move.l  %d2, %d1
        lsl.l   #3, %d1
        move.l  %d0, (%a4,%d1.l)
        lea     usbcue_out4, %a0                | (2026-12-05, USB CUE's 4 channels: frame i at 16 i: x1 as read, then the
        move.l  %d6, (%a0,%d1.l*2)              | pair's L; usbfs.S counts it in 8-byte units; unread unless usbcue4)
        move.l  %d0, 8(%a0,%d1.l*2)
        move.l  F_IX+8(%a3), %d0                | loop 2's operands kept for its pass
        move.l  F_V(%a3,%d0.l*4), %d0
        move.l  %d0, F_L2(%a3,%d1.l)
        move.l  F_IX+12(%a3), %d0
        move.l  F_V(%a3,%d0.l*4), %d0
        move.l  %d0, F_L2+4(%a3,%d1.l)
        addq.l  #1, %d2
        moveq   #32, %d0
        cmp.l   %d2, %d0
        bne.s   7b
        | loop 2: B's by d3, then B-1's by d4 (stock's order), the store at 0x4664c078 + 8 i
        lea     OUT1 + 4, %a2
        lea     usbcue_out4, %a0
        clr.l   %d2
8:      move.l  %d2, %d1
        lsl.l   #3, %d1
        move.l  F_L2(%a3,%d1.l), %d0
        move.l  F_L2+4(%a3,%d1.l), %d6
        addq.l  #8, %a2
        move.l  %d0, 4(%a0,%d1.l*2)             | (4 channels: x2 as read, then the pair's R)
        msac.l  %d3, %d0, %acc0
        msac.l  %d4, %d6, %acc0
        movclr.l %acc0, %d0
        move.l  %d0, -8(%a2)
        move.l  %d0, 12(%a0,%d1.l*2)
        addq.l  #1, %d2
        moveq   #32, %d1
        cmp.l   %d2, %d1
        bne.s   8b
        move.l  skl_cue_macsr, %d6              | (the cue's mix: stock's mode bits back, the flags as the MACs left
        beq.s   12f                             | them; d0/d1 as stock's, d6 set again just below)
        clr.l   skl_cue_macsr
        move.l  %d0, -(%sp)
        move.l  %macsr, %d0
        andi.l  #0x0F0F, %d0
        andi.l  #0x00F0, %d6
        or.l    %d6, %d0
        move.l  %d0, %macsr
        move.l  (%sp)+, %d0
12:     | stock's registers after its last getter call (B, frame 31): a0, a1; d5 = B, d7 = B - 1, a3 the getter
        move.l  %d5, %d7
        subq.l  #1, %d7
        moveq   #13, %d6
        cmp.l   %d5, %d6
        blt.s   9f
        lea     RXB, %a0
        lea     -56(%fp), %a1
        bra.s   10f
#if DN2_REPLY2X
9:      movea.l skl_rpub, %a0                   | (10.: as the getter's movea at 0x4002540c leaves it)
#else
9:      lea     0x800053A4, %a0
#endif
        move.l  %d5, %d6
        addi.l  #-14, %d6
        asr.l   #1, %d6
        movea.l %d6, %a1
        adda.l  %d6, %a1
        adda.l  %d6, %a1                        | 3 x ((B - 14) >> 1), as the getter's lea
10:     lea     F_SIZE(%sp), %sp
        lea     GETTER, %a3
        tst.l   usbcue4
        bne.s   11f
        jmp     0x40027768
11:     pea     64                              | (2026-12-05) USB CUE's 4 channels (csrc/usbfs): stock's fill given the
        pea     usbcue_out4                     | 4-channel buffer, 64 units of 8 bytes, then stock's own path after it
        jsr     0x40003D00
        addq.l  #8, %sp
        jmp     0x4002777A

| 2026-11-30 (csrc/cue/cue.c): a track cued: the USB pair is the headphone mix, stock's two products a sample with
| x = main (channels 0 and 1), y = the cued track's pair, d3 / d4 the balance's gains (cue_frame's cue_usb: on, d3,
| d4, L, R), whatever USB OUT says (OFF included). The loops and the tail are the ones above (B = 1, main R).
20:     move.l  cue_usb + 4, %d3
        move.l  cue_usb + 8, %d4
        lea     -F_SIZE(%sp), %sp
        movea.l %sp, %a3
        clr.l   F_ND(%a3)
        clr.l   F_V+16(%a3)
        moveq   #0, %d0
        bsr.w   skl_ch                          | x1 <- main L
        move.l  %d0, F_IX+0(%a3)
        move.l  cue_usb + 12, %d0
        bsr.w   skl_ch                          | y1 <- the track's L
        move.l  %d0, F_IX+4(%a3)
        moveq   #1, %d0
        bsr.w   skl_ch                          | x2 <- main R
        move.l  %d0, F_IX+8(%a3)
        move.l  cue_usb + 16, %d0
        bsr.w   skl_ch                          | y2 <- the track's R
        move.l  %d0, F_IX+12(%a3)
        moveq   #1, %d5                         | B (the tail's registers as after a getter call of channel 1)
        | 2026-12-11 (the User: the cue MIX's noon is both at 100 %, csrc/cue/cue.c): main + the track can pass full
        | scale, which wraps unless the EMAC saturates. It saturates (MACSR's OMC, bit 7) for this mix only: stock's
        | MACSR is kept (bit 31 marks it) and its mode bits (7..4) put back after loop 2 (stock's getter uses no MAC)
        move.l  %macsr, %d0
        move.l  %d0, %d1
        ori.l   #0x80000000, %d1
        move.l  %d1, skl_cue_macsr
        ori.l   #0x80, %d0
        move.l  %d0, %macsr
        bra.w   21b

| skl_ch: channel D0 -> its index among this frame's distinct channels (added when new). Keeps d2-d7/a2-a4.
skl_ch:
        move.l  F_ND+4(%sp), %d1                | (the frame is at 4(%sp): our return address under it)
        lea     4(%sp), %a0
        moveq   #0, %d6
        bra.s   2f
1:      cmp.l   F_CH(%a0,%d6.l*4), %d0
        beq.s   9f
        addq.l  #1, %d6
2:      cmp.l   %d1, %d6
        bne.s   1b
        move.l  %d0, F_CH(%a0,%d6.l*4)          | new: its base, or 0 for stock's getter (channels 14 and up)
        addq.l  #1, %d1
        move.l  %d1, F_ND(%a0)
        moveq   #13, %d1
        cmp.l   %d0, %d1
        blt.s   3f
        move.l  -56(%fp), %d1                   | the getter's address: RXB + 4 (ch + 16 (i + 32 h)), here i = 0
        lsl.l   #5, %d1
        lsl.l   #4, %d1
        add.l   %d0, %d1
        lsl.l   #2, %d1
        addi.l  #RXB, %d1
        move.l  %d1, F_BASE(%a0,%d6.l*4)
        bra.s   9f
3:      clr.l   F_BASE(%a0,%d6.l*4)
9:      move.l  %d6, %d0
        rts

| skl_reads: frame D2's distinct channels into v[]: an uncached read << 8 (the getter's), or stock's getter
skl_reads:
        lea     4(%sp), %a0
        move.l  F_ND(%a0), %d6
        subq.l  #1, %d6
1:      move.l  F_BASE(%a0,%d6.l*4), %d0
        beq.s   2f
        move.l  %d2, %d1
        lsl.l   #6, %d1
        movea.l %d0, %a1
        move.l  (%a1,%d1.l), %d0
        lsl.l   #8, %d0
        move.l  %d0, F_V(%a0,%d6.l*4)
        bra.s   3f
2:      move.l  %d6, -(%sp)
        move.l  %a0, -(%sp)
        move.l  %d2, -(%sp)                     | the frame
        move.l  F_CH(%a0,%d6.l*4), -(%sp)       | the channel
        lea     -56(%fp), %a1
        jsr     GETTER
        addq.l  #8, %sp
        movea.l (%sp)+, %a0
        move.l  (%sp)+, %d6
        move.l  %d0, F_V(%a0,%d6.l*4)
3:      subq.l  #1, %d6
        bge.s   1b
        rts

| ---- 10. the reply as a flipped double buffer (2026-12-02, claude/reply2x; docs/design/system/reply-double-buffer.md) --
| Stock: eDMA 28 writes each transfer's reply into RB0 (0x80001a20); at the next frame's link call (order 5, before its
| push) memcpy copies RB0 -> RB1 (0x800053a4, 2,748 B), and every reader reads RB1. Here the two buffers swap roles
| instead: skl_rpub is the published one (stock's RB1: what every reader of the copy reads), skl_rdst the one eDMA 28
| fills (stock's RB0). At the audio frame's link call, when a full 2,748-byte push follows (link length 2,748, DSPI SR
| EOQF set: the transfer into skl_rdst is complete), the two swap: the reply just received is published, the next
| push fills the other buffer. That is the moment stock's copy is made, so every reader, early or late in the frame,
| reads the same bytes as stock's copy (the early ones the previous reply, as before). Otherwise (no push now, or not a
| full one) stock's copy is made, from skl_rdst into skl_rpub. A push of any length but 2,748 while RB1 is the
| destination (it would run past RB1 into the frame at 0x80005e60) first goes back to stock's roles (skl_unflip).
| The readers follow the pointers: stock's sites (jsr to the stubs below, scripts/check_stocklink.py rsites, rflip)
| and ours (csrc/include/reply.h). Power-on: stock's roles (RB0 filled, RB1 published).
RB0     = 0x80001A20
RB1     = 0x800053A4
RLEN    = 2748
#if DN2_REPLY2X
| Its own section, last in the hot layout (dnfw.waverider.cpage HOT): the hot code before it keeps its addresses.
        .section .text.skl_reply, "ax", @progbits
| skl_rcopy (0x400cf956, the jsr in place of stock's memcpy): the audio frame's copy (dst RB1, src RB0, n RLEN) goes
| to the flip, any other to section 7's copy (skl_rcopy0).
        .globl  skl_rcopy
skl_rcopy:
        move.l  4(%sp), %d0
        cmpi.l  #RB1, %d0
        bne.s   10f
        move.l  8(%sp), %d0
        cmpi.l  #RB0, %d0
        bne.s   10f
        move.l  12(%sp), %d0
        cmpi.l  #RLEN, %d0
        beq.s   skl_rflip
        move.l  %d0, -(%sp)                     | any other length (stock never asks it: its two calls copy 2,748
        move.l  skl_rdst, -(%sp)                | bytes or none): stock's copy as ours holds it, from the buffer
        move.l  skl_rpub, -(%sp)                | eDMA 28 fills into the published one
        jsr     skl_rcopy0
        lea     12(%sp), %sp
        rts
10:     jmp     skl_rcopy0
| in: the audio frame's copy. Out: stock's memcpy's registers (d0 RB1, d1 16, a0 RB0 + n, a1 RB1 + n).
skl_rflip:
        move.l  0x42441958, %d0                 | the link length: a full 2,748-byte transfer follows only then
        cmpi.l  #RLEN, %d0
        bne.s   2f
        move.l  DSPI_SR, %d0                    | EOQF: the last transfer is done, the push follows (skl_wd reads
        btst    #28, %d0                        | the same sticky bit: nothing clears it in between)
        beq.s   2f
        movea.l skl_rdst, %a0                   | the flip: the buffer just filled is published,
        movea.l skl_rpub, %a1
        move.l  %a1, skl_rdst                   | the published one is the next push's
        bsr.w   skl_rset
        bra.s   9f
2:      movea.l skl_rdst, %a0                   | stock's copy, from the buffer eDMA 28 fills into the published one
        movea.l skl_rpub, %a1
        bsr.w   skl_cp
9:      move.l  #RB1, %d0
        moveq   #16, %d1
        lea     RB0 + RLEN, %a0
        lea     RB1 + RLEN, %a1
        rts

| skl_rrec (skl_rxclr): a0 = the published reply's records (+0x1c). The flags kept.
skl_rrec:
        movea.l skl_rpub, %a0
        lea     0x1C(%a0), %a0
        rts

| skl_rxw2 (skl_fill's link record): d0 = the published reply's word 2 (the last transfer's, at the push). Uses a0.
        .globl  skl_rxw2
skl_rxw2:
        movea.l skl_rpub, %a0
        move.l  8(%a0), %d0
        rts

| skl_rset: a0 published.
skl_rset:
        move.l  %a0, skl_rpub
        rts

| skl_cp: RLEN bytes from a0 to a1 (long-aligned, apart): 85 x 32 + 28. Uses d0/d1/a0/a1.
skl_cp:
        lea     -28(%sp), %sp
        movem.l %d2-%d7/%a2, (%sp)
        moveq   #85, %d0
1:      movem.l (%a0), %d1-%d7/%a2
        lea     32(%a0), %a0
        movem.l %d1-%d7/%a2, (%a1)
        lea     32(%a1), %a1
        subq.l  #1, %d0
        bne.s   1b
        movem.l (%a0), %d1-%d7
        movem.l %d1-%d7, (%a1)
        movem.l (%sp), %d2-%d7/%a2
        lea     28(%sp), %sp
        rts

| skl_daddr (0x400cf9c8, the push, in place of lea 0x80001a20,%a0: eDMA 28's destination): a0 = skl_rdst. d1 is the
| transfer's bytes (min(link length, 2800)); with RB1 the destination and any length but 2,748, stock's roles first.
| Keeps every other register and X (N Z V C: the next instruction, move.l %a0,0xfc045390, sets them).
        .globl  skl_daddr
skl_daddr:
        movea.l skl_rdst, %a0
        cmpa.l  #RB1, %a0
        bne.s   1f
        cmpi.l  #RLEN, %d1
        beq.s   1f
        bsr.w   skl_unflip
        movea.l skl_rdst, %a0
1:      rts

| skl_unflip: from RB0 published / RB1 filled to stock's roles. The two buffers' bytes are exchanged: RB1 gets the
| published reply (stock's copy), RB0 the last transfer's reply not yet published (stock's RB0 before this push: the
| bytes past a shorter transfer stay that reply's, as in stock), then RB1 is published, RB0 the destination. Keeps
| every register and the flags (X too).
skl_unflip:
        lea     -44(%sp), %sp
        movem.l %d0-%d7/%a0-%a1, (%sp)
        move.w  %ccr, %d0
        move.w  %d0, 40(%sp)
        lea     RB0, %a0
        lea     RB1, %a1
1:      movem.l (%a0), %d0-%d3                  | 171 x 16 bytes, then 12
        movem.l (%a1), %d4-%d7
        movem.l %d4-%d7, (%a0)
        movem.l %d0-%d3, (%a1)
        lea     16(%a0), %a0
        lea     16(%a1), %a1
        cmpa.l  #RB0 + 171 * 16, %a0
        bne.s   1b
        movem.l (%a0), %d0-%d2
        movem.l (%a1), %d4-%d6
        movem.l %d4-%d6, (%a0)
        movem.l %d0-%d2, (%a1)
        lea     RB1, %a0
        bsr.w   skl_rset
        lea     RB0, %a0
        move.l  %a0, skl_rdst
        move.w  40(%sp), %d0
        move.w  %d0, %ccr
        movem.l (%sp), %d0-%d7/%a0-%a1
        lea     44(%sp), %sp
        rts

| stock's reads of the copy, each a jsr over the whole 6-byte instruction (scripts/check_stocklink.py rsites):
| skl_rlea (0x4002540c, the mode-5 USB getter 0x400253d0, in the interrupt): lea 0x800053a4,%a0 -> the published
| buffer. skl_rlea16 (0x4002795a, mode 6): lea 0x800053ba,%a0 -> its word at +0x16. Both keep the flags (movea).
        .globl  skl_rlea, skl_rlea16, skl_rpea, skl_rw11
skl_rlea:
        movea.l skl_rpub, %a0
        rts
skl_rlea16:
        movea.l skl_rpub, %a0
        lea     0x16(%a0), %a0
        rts
| skl_rpea (0x400277ac, 0x40027978, 0x40027a08, 0x40027a10, 0x40027a34, mode 6): pea 0x800053c0 -> the published
| buffer's records (+0x1c) pushed. Keeps every register and X; N Z V C are left changed: at each site the next
| instruction sets them before any reads them (lsl.l, move.l, move.l, move.l, lsl.l; 0x40027a08's a jsr).
skl_rpea:
        move.l  (%sp), -(%sp)                   | the return address, one long lower
        move.l  %a0, -(%sp)
        movea.l skl_rpub, %a0
        lea     0x1C(%a0), %a0
        move.l  %a0, 8(%sp)                     | the value where the return address was
        movea.l (%sp)+, %a0
        rts
| skl_rw11 (0x400cfbf4: stock's getter move.w 0x80001a36,%d0 ; rts, read by a UI routine, 0x40070412): the raw
| reply's word 11, from the buffer eDMA 28 fills (stock's RB0). The same flags (move.w), a0 kept.
skl_rw11:
        move.l  %a0, -(%sp)
        movea.l skl_rdst, %a0
        move.w  0x16(%a0), %d0
        movea.l (%sp)+, %a0
        rts
#endif

        .data
        .align  2
        .globl  skl_tx_dirty, skl_tx_unknown, skl_tx_pending, skl_tx_written, skl_tx_armed, skl_tx_h
skl_tx_dirty:   .long   0, 0                    | per half: the columns written at its last use (bit c: slot c)
skl_tx_unknown: .long   3                       | bit h: half h must be cleared whole (power-on: both)
skl_tx_pending: .long   0                       | this frame's half: its dirty columns, to clear after smp_tdm
skl_tx_written: .long   0                       | this frame's half: the columns written
skl_tx_armed:   .long   0                       | 1 from skl_clr to skl_tx_after (a frame that cleared)
skl_tx_h:       .long   0
        .globl  skl_cue_macsr
skl_cue_macsr:  .long   0                       | 3.: stock's MACSR | bit 31 while the cue's mix saturates, else 0
| The words a push touches, packed in three 16-byte lines (2026-12-02, reply2x: the two roles of 10. with them,
| no DDR line more a frame; skl_fr_ptr, read only when a frame is recorded, after them).
        .balign 16
        .globl  skl_pushes, skl_push_at, skl_push_gap, skl_rx_last, skl_rx_same, skl_rx_run, skl_rx_runmax
        .globl  skl_fcount, skl_wd_run, skl_wd_tcnt0, skl_wd_fires, skl_wd_resumes, skl_wd_at, skl_wd_k
        .globl  skl_wd_kt, skl_wd_kd, skl_wd_sr, skl_wd_mcr, skl_wd_es, skl_wd_err, skl_wd_citer, skl_wd_csr
        .globl  skl_wd_tcnt, skl_fr_ptr
skl_pushes:     .long   0                       | 2026-11-26 (t9): skl_fill's link record (above)
skl_push_at:    .long   0
skl_push_gap:   .long   0
skl_rx_last:    .long   0
skl_rx_same:    .long   0
skl_rx_run:     .long   0
skl_rx_runmax:  .long   0
skl_fcount:     .long   0                       | 2026-11-26 (link-wd): the frame counter the last audio push sent
skl_wd_run:     .long   0                       | the push watchdog (9.): skips of the audio frame in a row now
skl_wd_tcnt0:   .long   0                       | DSPI TCR at the last push
#if DN2_REPLY2X
        .globl  skl_rpub, skl_rdst
skl_rpub:       .long   RB1                     | 10.: the published reply (stock's copy), power-on as stock
skl_rdst:       .long   RB0                     | the buffer eDMA 28 fills
#endif
        .globl  skl_cmds
skl_cmds:       .long   0                       | (cfcpu) 1: the staging's command halves are skl_fill's (its 1. above)
skl_fr_ptr:     .long   0                       | the frame ring's next entry (0: not started since the load)
skl_wd_fires:   .long   0                       | re-arms (cumulative)
skl_wd_resumes: .long   0                       | ... of them resumes of a stopped frame
skl_wd_at:      .long   0                       | the frame count (0x4058f8d4) at the last re-arm
skl_wd_k:       .long   0                       | the last re-arm's k (0: fresh)
skl_wd_kt:      .long   0                       | its two counts: TCNT's and the eDMA's
skl_wd_kd:      .long   0
skl_wd_sr:      .long   0                       | at the last re-arm: DSPI SR, MCR, eDMA ES, ERRL, eDMA 29 CITER, CSR, TCR
skl_wd_mcr:     .long   0
skl_wd_es:      .long   0
skl_wd_err:     .long   0
skl_wd_citer:   .long   0
skl_wd_csr:     .long   0
skl_wd_tcnt:    .long   0
#endif
