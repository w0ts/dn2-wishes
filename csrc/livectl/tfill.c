/* Per-track FILL (2026-12-21, the User: "a MIDI CC switches fill for that track only"; docs/design/live-control/live-control.md
 * "94 TRACK FILL"). A track fills while stock's global fill is on (0x4463fcb9: [PAGE] held), or stock's own latched fill
 * of that track is on (0x4463fca9 + t: [PAGE] in latched mode, taken at the track's next loop from 0x4463fc99 + t), or
 * our byte tf_on[t] is set. tf_on is live only, never saved; STOP (stock's 0x40136d00(0): at its call 0x400d9908 in
 * tfill.S, and tf_poll for the other STOP) and a pattern switch while playing (stock's 0x40136c9e(0), its call
 * 0x400da800) clear it, where stock clears its own latched bytes; [PAGE]'s release (0x40136d00(1)) keeps it. The hooks are in tfill.S (coldfire.py TF_SITES): the trig condition test and the UI's fill state read
 * tf_on, the track CC handler writes it.
 *
 *   MIDI CC 15  on a track's MIDI channel (AUTO: the active track, stock's own routing): value > 63 sets tf_on[track],
 *               0..63 clears it. Not passed on to stock (stock 1.12 does nothing with CC 15 on a track: gate step tfill).
 *   94 TRACK FILL  (live control's commands, link.c -> live.c lc_rx; REMOTE CONTROL ON): u8 op [, u16 mask]: bit t of the
 *               mask = track t + 1, big-endian as 57 MUTE SET's.
 *                 0 SET  mask: tf_on = mask             1 ON  mask: the mask's tracks set
 *                 2 OFF  mask: the mask's tracks cleared 255 READ: nothing changed
 *               SET / ON / OFF need live control on (status 4 else); a missing mask or another op: status 2.
 *               Reply, every op: u8 op, u16 ours (tf_on), u16 stock latched (0x4463fca9), u16 stock pending (0x4463fc99),
 *               u8 stock global (0x4463fcb9, 1 while [PAGE] is held), u16 filling (what the trig conditions see:
 *               ours | latched, every track while global), u32 CC 15s taken, u32 STOP clears, u32 pattern-switch clears.
 * The MIDI task writes tf_on (CC 15, 94), the tick ISR and the UI read it, STOP and the tick clear it: single bytes,
 * no read-modify-write anywhere but the clears, which write zeros only. */
#include "live.h"

#define FILL_GLOBAL (*(volatile u8 *)0x4463FCB9u)
#define FILL_LATCHED ((volatile u8 *)0x4463FCA9u)
#define FILL_PENDING ((volatile u8 *)0x4463FC99u)
#define ST_ARGS 2
#define ST_LEASE 4

volatile u8 tf_on[16] __attribute__((aligned(4))) D = {0};   /* tfill.S clears it as four longs */
volatile u32 tf_ccs D = 0, tf_stops D = 0, tf_switches D = 0;

static u8 tf_was D = 0;                                     /* the sequencer ran at the last UI pass */

/* once a UI pass (live.c lc_poll): STOP 0x400d854e (reached through 0x401383fe) clears stock's fill at 0x400d8616, a call
 * in Overbridge's path that is not hooked: its stop is seen here, the sequencer running at the last pass and not now.
 * The other STOP (0x400d97ca, 0x400d9908) clears at once (tfill.S tf_stop). */
NOJT void tf_poll(void)
{
    u32 run = SEQ_RUNNING() ? 1u : 0u;
    if (tf_was && !run) {
        u32 any = 0;
        for (u32 t = 0; t < 16u; t++) {
            any |= tf_on[t];
            tf_on[t] = 0;
        }
        if (any)
            tf_stops++;
    }
    tf_was = (u8)run;
}

static u32 mask_of(const volatile u8 *b)
{
    u32 m = 0;
    for (u32 t = 0; t < 16u; t++)
        if (b[t])
            m |= 1u << t;
    return m;
}

static u32 put16(u8 *rp, u32 r, u32 v)
{
    rp[r++] = (u8)(v >> 8);
    rp[r++] = (u8)v;
    return r;
}

static u32 put32b(u8 *rp, u32 r, u32 v)
{
    return put16(rp, put16(rp, r, v >> 16), v & 0xFFFFu);
}

/* 94 TRACK FILL (live.c lc_rx, the MIDI task; REMOTE CONTROL already checked) */
NOJT u32 tf_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4u ? rq[3] : 0x100u;
    if (op != 255u) {
        if (op > 2u || n < 6u) {
            *st = ST_ARGS;
            return r;
        }
        if (!lc_on) {
            *st = ST_LEASE;
            return r;
        }
        u32 m = (u32)rq[4] << 8 | rq[5];
        for (u32 t = 0; t < 16u; t++) {
            u32 bit = (m >> t) & 1u;
            if (op == 0u)
                tf_on[t] = (u8)bit;
            else if (bit)
                tf_on[t] = op == 1u ? 1u : 0u;
        }
    }
    u32 ours = mask_of(tf_on), lat = mask_of(FILL_LATCHED), glob = FILL_GLOBAL ? 1u : 0u;
    rp[r++] = (u8)op;
    r = put16(rp, r, ours);
    r = put16(rp, r, lat);
    r = put16(rp, r, mask_of(FILL_PENDING));
    rp[r++] = (u8)glob;
    r = put16(rp, r, glob ? 0xFFFFu : (ours | lat));
    r = put32b(rp, r, tf_ccs);
    r = put32b(rp, r, tf_stops);
    return put32b(rp, r, tf_switches);
}
