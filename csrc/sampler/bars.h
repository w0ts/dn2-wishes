#ifndef SMP_BARS_H
#define SMP_BARS_H

/* 2026-12-25 (the User), BARS 16 and 32 on STRETCH and REPITCH: 8's value with a mark in the low byte (dnfw.sampler.machines BARS_MARKS;
 * the DSP decodes it the same way, dnfw.sampler.program tempo). The mark counts in 8's zone alone, any other low byte is 8, and WERP
 * ends at 8, as an older build does: it reads the high byte only. */
#define SMP_BARS_8 3                            /* the choices: 0..3 1, 2, 4, 8 bars; 4, 5 16, 32 */
#define SMP_BARS_N 6

#define SMP_BARS_LONGER(ty) ((unsigned int)(ty) - SMP_STRETCH_TYPE < 2u)          /* STRETCH, REPITCH: the machines with 16 and 32 */

static inline int smp_bars_index(unsigned int word, int ty)     /* TY the sound's machine */
{
    unsigned int k = ((word >> 8 & 0xFFu) + 12u) / 25u, mark = word & 0xFFu;     /* from 13, 38, 63 on (BARS_STEPS) */
    if (k < SMP_BARS_8)
        return (int)k;
    if (!SMP_BARS_LONGER(ty))
        return SMP_BARS_8;
    return mark == SMP_BARS_MARK16 ? SMP_BARS_8 + 1 : mark == SMP_BARS_MARK32 ? SMP_BARS_8 + 2 : SMP_BARS_8;
}
int smp_bars_at(unsigned int word, int ty);     /* fmt.c: the same, once in the code (its room is short) */

/* the word the knob writes for 16 (K 4) and 32 (K 5) */
static inline int smp_bars_long(int k)
{
    return SMP_BARS_TOP << 8 | (k == SMP_BARS_8 + 1 ? SMP_BARS_MARK16 : SMP_BARS_MARK32);
}

#endif
