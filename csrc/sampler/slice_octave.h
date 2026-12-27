#ifndef SMP_SLICE_OCTAVE_H
#define SMP_SLICE_OCTAVE_H

/* 2026-12-25 (the User), OCT on SLICE and GRID: with SLCE at NOTE, the note that plays the first slice. A value counts
 * only as the knob writes it, the note in the high byte and SMP_OCT_TAG in the low byte; any other word (the record's
 * default, a lock left by another machine) is SMP_SLICE_BASE, as before the knob. The DSP decodes it the same way
 * (dnfw.sampler.program.slice_base; the constants are dnfw.sampler.machines', through wr_gen.h). */
static inline int smp_oct_base(unsigned int word)
{
    int note = (int)(word >> 8 & 0xFFu);
    if ((word & 0xFFu) != SMP_OCT_TAG)
        return SMP_SLICE_BASE;
    return note > SMP_OCT_TOP ? SMP_OCT_TOP : note;
}

/* the word DIR octaves (+1 / -1) from first note BASE, held at the first and last */
static inline unsigned int smp_oct_step(int base, int dir)
{
    int note = base + 12 * dir;
    if (note < 0 || note > SMP_OCT_TOP)
        note = base;
    return (unsigned int)note << 8 | SMP_OCT_TAG;
}

/* a note that plays slice IDX of N (IDX < N) with the first slice on BASE: past note 127, the same slice N notes down */
static inline int smp_oct_note(int base, int idx, int n)
{
    int note = base + idx;
    while (note > 127)
        note -= n;
    return note;
}

#endif
