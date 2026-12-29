/* GROOVE's tick side (docs/design/modulation/groove.md): the offset of the step a track has just built, in stock
 * swing's place. Run by hooks.S gr_tick inside the sequencer's timer ISR, only while gr_cur names a table (a pattern
 * with a GROOVE field plays); 32-bit integer arithmetic, the same as dnfw.groove.offset on the host. */
#include "groove.h"

struct gr_tab gr_tabs[2] GR_D = {{0}};                  /* the UI pass writes the one gr_cur does not name */
struct gr_tab *volatile gr_cur GR_D = 0;
u32 gr_ticks GR_D = 0;                           /* steps given an offset (the checks) */
u32 gr_clamped GR_D = 0;                         /* ... that would have been before now */

/* A x NUM / DEN toward 0 in 32 bits (A 900,000, |NUM| <= 16 x 1,536 x 48, DEN <= 1,536: no product overflows) */
static s32 muldiv(u32 a, s32 num, u32 den)
{
    u32 u = num < 0 ? (u32)-num : (u32)num;
    u32 r = (a / den) * u + ((a % den) * u) / den;
    return num < 0 ? -(s32)r : (s32)r;
}

/* DRIFT's nudge of master step J in cycle CYCLE: up to a quarter of a step either way at 127, the same for every track */
s32 gr_nudge(u32 cycle, u32 j, u32 tps, u32 drift)
{
    u32 x = cycle * 16u + j;
    x *= 0x9E3779B1u;
    x ^= x >> 15;
    x *= 0x85EBCA6Bu;
    x ^= x >> 13;
    s32 rnd = (s8)(x >> 24);
    s32 amp = (s32)(tps * (u32)(GR_TICK_TIME / 4) / GR_DRIFT_MAX * drift);
    return amp * rnd / 128;
}

/* the step whose boundary is D4 ticks from the tick's (its time (D4 - 1) x 900,000 + now), MICRO its micro timing and
 * SWING stock's swing for it (time units): -> its offset in swing's place. The cycle runs on the global position since
 * PLAY in master steps; no earlier than now. Not the playing pattern's table (a switch the UI pass has not seen yet):
 * stock's swing */
s32 gr_offset(s32 d4, s32 micro, s32 swing)
{
    const struct gr_tab *t = gr_cur;
    s32 sc = SEQ_MSCALE;
    if (!t || t->pat != SEQ_PLAYPAT || !t->len || !t->wsum || sc < 0 || sc > 6 || d4 < 1)
        return swing;
    u32 tps = (u32)SEQ_TPS[sc];
    u32 L = t->len;
    u32 pos = SEQ_GLOBAL * tps + SEQ_GSUB + (u32)d4;
    u32 c = L * tps;
    u32 n = pos / c, q = pos - n * c;
    u32 j = q / tps, r = q - j * tps;
    s32 num = (s32)(L * ((u32)t->cum[j] * tps + (u32)t->w[j] * r)) - (s32)(q * t->wsum);
    s32 off = muldiv(GR_TICK_TIME, num, t->wsum);
    if (t->drift)
        off += gr_nudge(n, j, tps, t->drift);
    s32 lo = -(d4 - 1) * GR_TICK_TIME;
    if (micro < 0)
        lo -= micro;
    gr_ticks++;
    if (off < lo) {
        gr_clamped++;
        off = lo;
    }
    return off;
}
