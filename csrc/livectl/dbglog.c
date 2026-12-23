/* The debug log (2026-12-11, the User: jank's DAC counters recorded on the DN2 itself and read afterwards over USB; jank
 * cannot keep its own record: unplugged it loses its power, and a flash write while it plays stalls its audio).
 * docs/design/live-control/live-control.md, "100 DEBUG LOG".
 *
 *   100 DEBUG LOG  (live control's commands, REMOTE CONTROL ON): u8 bytes[1..40], kept as sent (the host's own format, its
 *                 first byte a format byte by convention). Reply: u32 the entry's number, u32 entries dropped so far.
 *                 Status 2: no bytes, or more than 40. More than 20 a second (1,500 FRAMES): not kept, counted as
 *                 dropped, status 0 (the host need not slow down; the log says how much it lost).
 *   dl_poll       once a UI pass (live.c lc_poll): while USB CUE is active (cue_dac), one entry of ours a second,
 *                 source 1, format 1: our side of the USB audio (below).
 *
 * The record: DL_N entries of DL_E bytes, entry k at (k % DL_N) * DL_E: u8 length, u8 source (0 the host, 1 ours),
 * u16 the entry's number's low half, u32 FRAMES when it was kept (1,500 a second), then the bytes (DL_MAX at most, the
 * rest 0). dl_seq counts every entry kept: the newest DL_N are k = dl_seq - DL_N .. dl_seq - 1. RAM only: lost at power
 * off, kept while the DN2 stays on (the USB cable moved from the host to the Mac). Read over USB with the test channel's
 * PEEK (scripts/dn2_debuglog.py). Entries are written with interrupts masked (the MIDI task and the UI task both write).
 *
 * Ours, format 1 (source 1), big-endian u32s: cue_frames (audio frames that built a cue mix, csrc/cue), skl_fcount (the
 * frame counter the last audio push to the DSP sent, stocklink), skl_wd_fires (the push watchdog's fires), stock's IN
 * rate word 0x40287a84 (frames per packet, 16.16), usbfs_on << 8 | usbcue4, stock's USB mode word. */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))
#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* audio frames, 1,500 a second */
#define USB_MODE (*(volatile u32 *)0x4058F2A8u)             /* stock's USB mode word: 5 AUDIO/MIDI */
#define IN_RATE (*(volatile u32 *)0x40287A84u)              /* stock's IN rate, frames per packet (16.16) */

#define DL_MAX 40u                                          /* a host entry's bytes at most */
#define DL_E 48u                                            /* an entry: 8 bytes of head + DL_MAX */
#define DL_N 340u                                           /* entries kept: 16,320 bytes */
#define DL_RATE 20u                                         /* host entries a second at most */
#define DL_SEC 1500u                                        /* FRAMES a second */
#define ST_ARGS 2

u8 dl_ring[DL_N * DL_E] D = {0};
volatile u32 dl_seq D = 0;                                  /* entries kept, ever (since power-on) */
volatile u32 dl_dropped D = 0;                              /* host entries over DL_RATE a second */
static u32 dl_win_at D = 0, dl_win_n D = 0;                 /* the host's rate window: its start (FRAMES | 1), entries in it */
static u32 dl_ours_at D = 0;                                /* FRAMES at our last entry (1 for a FRAMES of 0), 0 none yet */

static u32 irq_off(void)
{
    u32 sr;
    __asm__ volatile("move.w %%sr,%0\n\tmove.w #0x2700,%%sr" : "=d"(sr) : : "cc", "memory");
    return sr;
}

static void irq_on(u32 sr)
{
    __asm__ volatile("move.w %0,%%sr" : : "d"(sr) : "cc", "memory");
}

/* one entry, kept whole with interrupts masked; returns its number */
static u32 dl_put(u32 source, const u8 *b, u32 n)
{
    u32 sr = irq_off();
    u32 k = dl_seq, i;
    u8 *e = dl_ring + (k % DL_N) * DL_E;
    u32 now = FRAMES;
    e[0] = (u8)n;
    e[1] = (u8)source;
    e[2] = (u8)(k >> 8);
    e[3] = (u8)k;
    e[4] = (u8)(now >> 24);
    e[5] = (u8)(now >> 16);
    e[6] = (u8)(now >> 8);
    e[7] = (u8)now;
    for (i = 0; i < DL_MAX; i++)
        e[8 + i] = i < n ? b[i] : 0u;
    dl_seq = k + 1u;
    irq_on(sr);
    return k;
}

static u32 put32(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 24);
    p[1] = (u8)(v >> 16);
    p[2] = (u8)(v >> 8);
    p[3] = (u8)v;
    return 4u;
}

/* 100 DEBUG LOG: RQ's bytes from rq[3] (N - 3 of them) */
NOJT u32 dl_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 len = n > 3u ? n - 3u : 0u, now = FRAMES, k = 0xFFFFFFFFu;
    if (len == 0u || len > DL_MAX) {
        *st = ST_ARGS;
        return r;
    }
    if (!dl_win_at || now - (dl_win_at & ~1u) >= DL_SEC) {
        dl_win_at = now | 1u;
        dl_win_n = 0;
    }
    if (dl_win_n < DL_RATE) {
        dl_win_n++;
        k = dl_put(0u, rq + 3, len);
    } else {
        dl_dropped++;
    }
    r += put32(rp + r, k);
    r += put32(rp + r, dl_dropped);
    return r;
}

/* once a UI pass: our entry, once a second while USB CUE is active */
NOJT void dl_poll(void)
{
    extern volatile u8 cue_dac;
    extern u32 cue_frames, skl_fcount, skl_wd_fires, usbfs_on, usbcue4;
    u8 b[1 + 6 * 4];
    u32 n = 0, now = FRAMES;
    if (!cue_dac) {
        dl_ours_at = 0;
        return;
    }
    if (dl_ours_at && now - dl_ours_at < DL_SEC)
        return;
    dl_ours_at = now ? now : 1u;                            /* (2026-12-21: was now | 1, which made the gap 1,499 after
                                                               an odd FRAMES; emu_cue's debuglog check saw it) */
    b[n++] = 1u;
    n += put32(b + n, cue_frames);
    n += put32(b + n, skl_fcount);
    n += put32(b + n, skl_wd_fires);
    n += put32(b + n, IN_RATE);
    n += put32(b + n, usbfs_on << 8 | usbcue4);
    n += put32(b + n, USB_MODE);
    dl_put(1u, b, n);
}
