/* Multitone stage 1's own firmware receiver (7D 03): stage 1 runs itself, 1.12 + Multitone (no pick, STOP held, PLAY
 * -> 1.12 + MULTITONE, a fallback) and the page (site/wishes-multitone.js) and scripts/mt_cli.py still list, install, pick and forget
 * firmwares. The protocol and its code are Wishes' own (guestrx.c, included here with MT_RX_STAGE1): protocol 3, the
 * same commands 1-9 (BEGIN2 8, ROUTE 9), the same replies, INFO's 12 words with booted-as-a-guest and the healthy
 * words 0.
 *
 * It is called from stock's SysEx router, in the MIDI input task, by the edit Wishes makes for its sample link
 * (0x4012197a `lea 0x40207f9e,%a3` -> `jsr mt1_rx_hook`, s1rxhook.S); mt_rx answers only F0 00 20 3C 7D 03 from USB and
 * returns at once for every other message, which goes on to stock as before.
 *
 * The +Drive: stock's block driver (read 0x4012c87a, write 0x4012ca60), as Wishes' receiver calls it from the same
 * task. Stock 1.12's read and write each call 0x400015a0(0x4667bd00) before touching the eSDHC and
 * 0x400016d2(0x4667bd00) after (read in the disassembly: 0x4012c8cc / 0x4012ca46, write 0x4012cab2; a call over 64 KiB
 * is split into calls that each do so); that pair is taken to be the RTOS's mutex take and give, by its use, not
 * traced inside the RTOS. The receiver has its own sector buffer (guestrx.c's `sec`), never stage1.c's: the list (UI task) and the receiver
 * (MIDI task) never share one.
 *
 * Held (status 4, nothing read or written) until stage 1's decision is taken: mt1_state.why is 0 while mt1_late runs
 * (its scan of the root and the slots, its read of a pick's container) and CHAINED from the root's write to our soft
 * reset; every other value is written as mt1_late's last step, when it returns and stock goes on. So a receive never
 * overlaps the decision point's reads or its write. */

#define MT_RX_STAGE1 1

#include "s1.h"

extern struct mt1_state mt1_state;                     /* stage1.c */

static int mt1_rx_held(void)
{
    uint32_t why = mt1_state.why;
    return why == MT1_WHY_NOT_RUN || why == MT1_WHY_CHAINED;
}

#include "guestrx.c"
#include "s1erase.c"                                 /* a scheduled erase, at the decision point */

/* the debug channel (s1dbg.c, 2026-11-29): its own CODE chunk at S1DBG_LOAD, found by its head; absent (a harness that
 * places the kernel alone) or not its head: nothing is called. S1DBG_LOAD and S1DBG_END come from
 * scripts/gen_multitone_code.py, which links that chunk first. */
#ifndef S1DBG_LOAD
#define S1DBG_LOAD 0u
#define S1DBG_END  0u
#endif
#define S1DBG_MAGIC 0x4D544442u                      /* 'MTDB' */

struct s1dbg_head {
    uint32_t magic, version;
    int (*rx)(const uint8_t *, uint32_t, uint32_t);
    int (*poll)(void *);                             /* (2026-12-01) the UI loop's screen; 0 at mt1_member_late */
    void (*hlog)(uint32_t, uint32_t, const uint8_t *);   /* version 2 (2026-11-30): the header recorder (hlrec.h) */
};

static const struct s1dbg_head *s1dbg(void)
{
    const struct s1dbg_head *h = (const struct s1dbg_head *)S1DBG_LOAD;
    if (!S1DBG_LOAD || h->magic != S1DBG_MAGIC || h->version != 2u)
        return 0;
    uint32_t rx = (uint32_t)h->rx, poll = (uint32_t)h->poll;
    if (((rx ^ S1DBG_LOAD) | (poll ^ S1DBG_LOAD)) & ((0u - (S1DBG_END - S1DBG_LOAD)) | 1u))
        return 0;                                    /* (2026-12-01) both inside the chunk's window and even: the window
                                                        is 64 KiB at a 64 KiB boundary (gen_multitone_code.py checks it),
                                                        so one mask test (the kernel's room paid for the type guard's call;
                                                        hlog: built with them, same head version; not checked again: the
                                                        kernel has no room left, 2026-11-30) */
    return h;
}

/* the header recorder (guestrx.c's hl_log): the entry stored by the debug chunk (hlrec.h, its own buffer, s1dbg_hlog:
 * CMD, SLOT, the request's first two bytes, its seq); no chunk: nothing recorded */
static void hl_log(uint32_t cmd, uint32_t slot)
{
    const struct s1dbg_head *h = s1dbg();
    if (h)
        h->hlog(cmd, slot, rq);
}

/* the SysEx router's hook (s1rxhook.S): the firmware receiver (7D 03) first, then the debug channel (7D 01) */
int mt1_rx_any(const uint8_t *msg, uint32_t len, uint32_t source)
{
    if (mt_rx(msg, len, source))
        return 1;
    const struct s1dbg_head *h = s1dbg();
    return h ? h->rx(msg, len, source) : 0;
}

/* the UI loop (mt1_poll, every pass, every boot: SCREEN), and mt1_member_late on a member boot (SCREEN 0): the debug
 * channel's keys and auto-disarm, the type guard (s1type.c) */
int mt1_dbg_poll(void *screen)
{
    const struct s1dbg_head *h = s1dbg();
    return h ? h->poll(screen) : 0;
}
