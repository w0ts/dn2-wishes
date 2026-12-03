/* Stock 1.12's USB MIDI receive path, three of its faults closed (2026-11-26, docs/research/coldfire/usb-stall.md "The fix in the receive
 * path"; a CHANGE TO STOCK'S BEHAVIOUR, the User decides). Measured in the emulator (scripts/emu_usb_stall.py, part rx)
 * on stock's own code: the parser 0x4011f3c0 runs in the USB interrupt's bottom half and keeps a SysEx in 160-byte
 * blocks (1,024, a bitmap at 0x4664c384), each whole message counted down on a semaphore (0x4664c37c, 128):
 *   cut      a SysEx cut by the next status byte (a new F0, a sender gone mid-message, two senders mixed) keeps its
 *            blocks marked for good: enough cuts and no block is left, and the parser then waits for one inside the
 *            interrupt (0x4664c804), in whatever task it interrupted, for good (no one frees a cut message's blocks)
 *   lone F7  an F7 with no SysEx open posts the previous message a second time (the MIDI task takes it twice and
 *            releases its blocks twice, maybe another message's by then)
 *   full     the 129th whole SysEx not yet taken by the MIDI task makes the parser wait on 0x4664c37c inside the
 *            interrupt, in whatever task it interrupted (the MIDI task itself: for good)
 * The fix (usbrx.S, two sites in the parser): a cut SysEx's blocks are freed when the next status byte comes; a lone
 * F7 is dropped; with 128 already waiting the new message is left out (its blocks freed) instead of waiting. Counted
 * in the black box (usbbox.c). Nothing else of the parser changes. */
#include "../devtest/devtest.h"

#define SX_STATUS (*(volatile u8 *)0x445090ACu)             /* the parser's status byte: 0xF0 while a SysEx is open */
#define SX_SLOT   (*(volatile u32 *)0x445090B8u)            /* the open (or just ended) SysEx's first block */
#define SX_SEM    (*(volatile int *)0x4664C37Cu)            /* messages the parser may still post */
#define BITMAP    ((volatile u32 *)0x4664C384u)             /* block k: bit k & 31 of word k >> 5 (0x4011f2f6, 0x4011f1b8) */
#define BLOCKS    0x4664E810u
#define NBLOCKS   1024u
#define BLOCK     160u                                      /* [0] length, [4] the next block, then 151 bytes */
#define SIGNAL    ((void (*)(void *))0x4000155Cu)           /* stock's post, as the parser posts the MIDI task's event */
#define EV_BLOCK  ((void *)0x4664C804u)                     /* a block freed: what the parser's allocator waits on */

extern u32 ubx_lone_f7, ubx_abandoned, ubx_freed, ubx_full_drops;

/* the blocks of the chain from B unmarked (each checked: in the pool, on a block's start, marked); the walk stops at the
 * first that is not -> blocks freed */
static u32 free_chain(u32 b)
{
    u32 n = 0;
    for (u32 k = 0; k < NBLOCKS && b; k++) {
        u32 off = b - BLOCKS;
        if (off >= NBLOCKS * BLOCK || off % BLOCK)
            break;
        u32 i = off / BLOCK, bit = 1u << (i & 31u), next = *(volatile u32 *)(b + 4u);
        if (!(BITMAP[i >> 5] & bit))
            break;
        BITMAP[i >> 5] &= ~bit;
        n++;
        b = next;
    }
    if (n) {
        ubx_freed += n;
        SIGNAL(EV_BLOCK);
    }
    return n;
}

/* usbrx.S ubx_status_hook: every status byte but the real-time ones, before the parser acts on it -> 1: drop it */
int ubx_status(u32 st)
{
    if (SX_STATUS == 0xF0u) {
        if (st == 0xF7u)
            return 0;                                       /* the SysEx ends as it should */
        ubx_abandoned++;                                    /* cut: another message starts */
        free_chain(SX_SLOT);
        return 0;
    }
    if (st == 0xF7u) {
        ubx_lone_f7++;                                      /* no SysEx open: stock would post the last one again */
        return 1;
    }
    return 0;
}

/* usbrx.S ubx_take_hook: a whole SysEx about to be posted -> 1 post it (counted down, as stock's wait did when it had
 * a count), 0 left out (its blocks freed): 128 are already waiting for the MIDI task */
int ubx_take(void)
{
    int c = SX_SEM;
    if (c > 0) {
        SX_SEM = c - 1;
        return 1;
    }
    ubx_full_drops++;
    free_chain(SX_SLOT);
    return 0;
}
