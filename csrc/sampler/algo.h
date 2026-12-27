#ifndef SMP_ALGO_H
#define SMP_ALGO_H

/* 2026-12-25 (the User), STRETCH's ALGO on knob C, in OCT's record: a value counts only as the knob writes it, its place in the names in
 * the high byte and SMP_ALGO_MARK in the low byte. Any other word (an older project's, SLICE's OCT) is the first, SMOOTH. The DSP reads
 * the same words (dnfw.sampler.stretch _algo); names, order and mark are dnfw.sampler.machines ALGOS and ALGO_MARK, through wr_gen.h. */
static inline unsigned int smp_algo_index(unsigned int word)
{
    unsigned int k = word >> 8 & 0xFFu;
    return (word & 0xFFu) == SMP_ALGO_MARK && k < SMP_ALGO_N ? k : 0;
}

/* the word MOVE places on from WORD's, held at the first and last */
static inline int smp_algo_step(unsigned int word, int move)
{
    int k = (int)smp_algo_index(word) + move;
    return (k < 0 ? 0 : k >= SMP_ALGO_N ? SMP_ALGO_N - 1 : k) << 8 | (int)SMP_ALGO_MARK;
}

#endif
