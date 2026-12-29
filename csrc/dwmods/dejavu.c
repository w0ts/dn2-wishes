/* SPDX-License-Identifier: GPL-3.0-or-later */
/* The Deja vu LFO waves: Digiwerk's lfo-dejavu engine (0.2, with KEY), ported to Wishes' LFO evaluator (credits in
 * dw2.h; docs/design/modulation/dejavu-tm.md). WAVE after lfowaves' STEP .. WTB3 (7..13):
 *
 *   14 DV-F  a free-running loop of stored random values
 *   15 DV-T  the same; a trig (LFO.T) restarts it at its first value, the values kept
 *   16..22   PMAJ PMIN HIRA WTON DORI LYDI OCTA: DV-F; when DEST is the machine's tuning (FM TONE PITCH, WAVETONE TUN1
 *            TUN2 MAST, FM DRUM and SWARMER TUNE) the result is rounded to the nearest note of the scale, counted in
 *            semitones from TUNE 0; on any other DEST these are DV-F
 *   23 KEY   the same in the track's own key (KEYBOARD SETUP's scale and root, the voice's note counted in, so the note
 *            heard is in the scale; Chromatic gives semitones)
 *
 * On these waves MODE is the loop's length (FREE 2, TRIG 4, HOLD 8, ONE 16, HALF 32 values; lfo_fast runs them as
 * FREE) and SPH the mutation at each step: SPH 0..63 (the knob's -64..-1) the visited value replaced by a new random
 * one with the chance ((64 - SPH) / 64)^2, 64 (the knob's 0) kept, 65..127 swapped with a random value of the loop with
 * the chance ((SPH - 64) / 63)^2. The loop steps 16 times a cycle (SPD and MULT as on every wave). The values belong to
 * the track and its LFO (every voice of a track reads the same loop; LFO 1-3 and the 4th LFO each their own), the
 * read position to the voice's LFO state (its 40 bytes' +0x26 / +0x27, which no stock code writes: Digiwerk's).
 * Nothing is saved: the loops are made at their first use after power-on, from the frame clock.
 *
 * Runs in the audio interrupt (hooks.S lfo_fast, through dv_wave_s): most frames read the stored value and write
 * nothing; a new step costs a mutation at most. Digiwerk's code but for: the loops x 4 (the 4th LFO), the machine
 * read from the playing kit (Wishes' copy of the machine records keeps only the bytes it reads, not the type), the
 * key read as arp-modes 0.4 reads it (dw2_key), and with half-rate LFOs one mutation per step per loop over a pair of
 * frames (a voice's turn is every second frame). */
#include "dw2.h"

#define A_STEP 86400000u                                /* 1,382,400,000 / 16: a sixteenth of the cycle */
#define NV 32                                           /* values stored a loop */

struct loop {
    s16 v[NV];
    u32 stamp;                                          /* the frame (pair) of its last mutation */
    u8 mpos;                                            /* the place it was made at */
    u8 init;                                            /* 1: filled */
    u8 pad[2];
};

struct loop dv_loop[64] __attribute__((aligned(4)));   /* track t, LFO l (0..3) at 4 t + l */
u32 dv_rng;                                             /* 0: not seeded yet (a test may set it) */
u32 dv_calls, dv_steps;                                 /* calls, and calls that stepped (the gate's dejavu step) */

#ifdef DW2_HOST
u32 dw2_host_frame;
#define FRAME() (dw2_host_frame)
#elif DN2_LFO_HALFRATE
extern u32 lh_n;                                        /* cascade.c: frames counted (a voice steps every second) */
#define FRAME() (lh_n >> 1)
#else
#define FRAME() (dv_calls)                              /* every LFO at its own frame: no two visits deduped */
#endif

static u32 rnd(void)
{
    return dw2_rnd(&dv_rng, 0x6d2b79f5u);
}

/* the visited value's mutation (SPH as above) */
static void mutate(struct loop *lp, int p, int len, int sph)
{
    u32 d, prob;

    if (sph < 64) {
        d = (u32)(64 - sph);
        prob = d * d * 16u;                             /* of 65536: 64^2 x 16 = always */
        if ((rnd() >> 16) < prob)
            lp->v[p] = (s16)(rnd() >> 16);
    } else if (sph > 64) {
        d = (u32)(sph - 64);
        if (d > 63u)
            d = 63u;
        prob = d * d * 65536u / 3969u;                  /* 63^2: always */
        if ((rnd() >> 16) < prob) {
            int j = (int)(rnd() >> 16) & (len - 1);
            s16 t = lp->v[p];
            lp->v[p] = lp->v[j];
            lp->v[j] = t;
        }
    }
}

/* one LFO, on a new step, a DV-T trig or the first look -> the waveform's value (full scale +-2^31) */
static s32 dv_step(u32 *phase, u8 *ps, struct loop *lp, int wave, int sph, int len, int trig, u32 s)
{
    int p, visit = 0;

    if (!lp->init) {
        for (int i = 0; i < NV; i++)
            lp->v[i] = (s16)(rnd() >> 16);
        lp->init = 1;
        lp->mpos = 0xff;
    }
    p = ps[0] & (NV - 1);
    if (wave == 8 && trig) {                            /* DV-T: back to the start, the values kept */
        *phase = 0;
        p = 0;
        s = 0;
        visit = 1;
    } else if ((ps[1] & 0x80) && (u32)(ps[1] & 0x7f) != s) {   /* a new sixteenth of the cycle: the next value */
        p++;
        visit = 1;
    }
    p &= len - 1;
    if (visit && sph != 64 && !(lp->mpos == p && lp->stamp == FRAME())) {
        mutate(lp, p, len, sph);
        lp->mpos = (u8)p;
        lp->stamp = FRAME();
    }
    ps[0] = (u8)p;
    ps[1] = (u8)(0x80 | s);
    dv_steps++;
    return (s32)lp->v[p] << 16;
}

/* the loop's length from MODE (0..4: 2, 4, 8, 16, 32) */
static inline int dv_len(int mode)
{
    if ((u32)mode > 4u)
        mode = mode < 0 ? 0 : 4;
    return 2 << mode;
}

/* REC = the LFO's 40-byte state (the phase at +0), ROW the voice row, WAVE 14..23, SPH 0..127 (its cell >> 8), MODE,
 * TRIG this frame, L the LFO (0..2; the 4th LFO 3, lfo_fast's -1) -> the value, before FADE and DEP */
s32 dv_wave_a(u8 *rec, int row, int wave, int sph, int mode, int trig, int l)
{
    struct loop *lp;
    u8 *ps = rec + 0x26;
    u32 s = *(u32 *)(void *)rec / A_STEP;
    int len = dv_len(mode);

    dv_calls++;
    wave -= DV_OFS;                                     /* Digiwerk's numbers: 7 DV-F, 8 DV-T, 9..16 the scales */
    if ((u32)l > 3u)
        l = 3;
    lp = &dv_loop[4 * (DW2_OWNER(row) & 15) + (u32)l];
    if (s > 15u)
        s = 15u;
    if (ps[1] == (0x80 | s) && lp->init && !(trig && wave == 8))
        return (s32)lp->v[ps[0] & (len - 1)] << 16;
    return dv_step((u32 *)(void *)rec, ps, lp, wave, sph, len, trig, s);
}

/* the scales as semitone classes from TUNE 0 (bit c: class c), and for each class o the scale's last note at or below
 * it (lo) and its first note above it (hi, 12 = the next octave's 0) */
static const u8 dv_lo[7][12] = {
    {0, 0, 2, 2, 4, 4, 4, 7, 7, 9, 9, 9}, {0, 0, 0, 3, 3, 5, 5, 7, 7, 7, 10, 10}, {0, 0, 2, 3, 3, 3, 3, 7, 8, 8, 8, 8},
    {0, 0, 2, 2, 4, 4, 6, 6, 8, 8, 10, 10}, {0, 0, 2, 3, 3, 5, 5, 7, 7, 9, 10, 10},
    {0, 0, 2, 2, 4, 4, 6, 7, 7, 9, 9, 11}, {0, 1, 1, 3, 4, 4, 6, 7, 7, 9, 10, 10},
};
static const u8 dv_hi[7][12] = {
    {2, 2, 4, 4, 7, 7, 7, 9, 9, 12, 12, 12}, {3, 3, 3, 5, 5, 7, 7, 10, 10, 10, 12, 12},
    {2, 2, 3, 7, 7, 7, 7, 8, 12, 12, 12, 12}, {2, 2, 4, 4, 6, 6, 8, 8, 10, 10, 12, 12},
    {2, 2, 3, 5, 5, 7, 7, 9, 9, 10, 12, 12}, {2, 2, 4, 4, 6, 6, 7, 9, 9, 11, 11, 12},
    {1, 3, 3, 4, 6, 6, 7, 9, 9, 10, 12, 12},
};
/* the k of each machine's tuning rows, 0 = none (type 0 FM TONE, 1 WAVETONE, 2 FM DRUM, 3 SWARMER) */
static const u8 dv_tune_k[4][3] = {{50, 0, 0}, {25, 31, 48}, {25, 0, 0}, {25, 0, 0}};

/* (2.2.0) each track's key as dw2_key read it, and the frame it was read in (the worst frame: 48 LFOs on KEY) */
static u32 dv_kstamp[16];                               /* (arrays, not 8-byte records: no scale-8 index on the V4e) */
static u16 dv_kcls[16];
static u8 dv_kroot[16], dv_kok[16];

/* on WAVE 16..23: X = row[DEST] after the stock add and clamp (0..0x7f00, 0x4000 TUNE 0, 256 a semitone), DEST the
 * cell, ROW the voice row -> the value stored (X on a DEST that is not the machine's tuning, or another machine) */
s32 dv_quant_a(s32 x, int wave, int dest, int row)
{
    const u8 *kit = DW2_KIT;
    int t = (int)(DW2_OWNER(row) & 15), m, sc = wave - DV_OFS - 9, s, o, base, lo, hi, q;
    s32 rel, y;

    if (sc > 7)                                         /* a WAVE cell modulated past KEY plays KEY (lfo_fast) */
        sc = 7;
    if (!kit || sc < 0 || dest <= 0)
        return x;
    m = DW2_KIT_TYPE(kit, t);
    if (m > 3 || (dest != dv_tune_k[m][0] && dest != dv_tune_k[m][1] && dest != dv_tune_k[m][2]))
        return x;
    rel = x - 0x4000;                                   /* 1/256 semitone from TUNE 0 */
    if (sc == 7) {                                      /* KEY: from the scale's root, the voice's note counted in */
        int root, cls, from;
        if (!dv_kok[t] || dv_kstamp[t] != FRAME()) {    /* the track's key read once a frame (its LFOs share it) */
            dv_kcls[t] = (u16)dw2_key(t, &root);
            dv_kroot[t] = (u8)root;
            dv_kstamp[t] = FRAME();
            dv_kok[t] = 1;
        }
        cls = dv_kcls[t];
        root = dv_kroot[t];
        from = (int)((DW2_NOTE(row) >> 16) & 0x7f) - root;
        rel += from * 256;
        s = rel >> 8;
        o = s % 12;
        if (o < 0)
            o += 12;
        base = s - o;
        for (lo = o; !(cls >> lo & 1); lo--)            /* class 0, the root, is in every scale */
            ;
        for (hi = o + 1; hi < 12 && !(cls >> hi & 1); hi++)
            ;
        lo += base;
        hi += base;
        q = (hi * 256 - rel < rel - lo * 256) ? hi : lo;
        y = 0x4000 + (q - from) * 256;
        if (y > 0x7f00)
            y = 0x4000 + (lo - from) * 256;
        if (y < 0)
            y = 0x4000 + (hi - from) * 256;
        return y;
    }
    s = rel >> 8;                                       /* floor */
    o = s % 12;
    if (o < 0)
        o += 12;
    base = s - o;
    lo = base + dv_lo[sc][o];
    hi = base + dv_hi[sc][o];
    q = (hi * 256 - rel < rel - lo * 256) ? hi : lo;
    y = 0x4000 + q * 256;
    if (y > 0x7f00)
        y = 0x4000 + lo * 256;
    if (y < 0)
        y = 0x4000 + hi * 256;
    return y;
}

/* ---- the WAVE value text: the three WAVE records' formatter (+0x34) and the short-name twin's two table entries
 * (dnfw.waverider.coldfire DV_FMT_SITES): (value, out) as stock's, -> what sprintf returns; below 14 lfowaves' */
#define FMT_LONG ((int (*)(int, char *))0x400e3610)    /* lfowaves' formatter (its stub at stock's entry) */
#define FMT_SHORT ((int (*)(int, char *))0x4000766c)

static const char n7[] = "DV-F", n8[] = "DV-T", n9[] = "PMAJ", n10[] = "PMIN", n11[] = "HIRA", n12[] = "WTON",
                  n13[] = "DORI", n14[] = "LYDI", n15[] = "OCTA", n16[] = "KEY";
const char *const dv_names[10] __attribute__((aligned(4))) = {n7, n8, n9, n10, n11, n12, n13, n14, n15, n16};
static const char q7[] = "DVF", q8[] = "DVT", q9[] = "MAJ", q10[] = "MIN", q11[] = "HIR", q12[] = "WTN",
                  q13[] = "DOR", q14[] = "LYD", q15[] = "OCT", q16[] = "KEY";
const char *const dv_short[10] __attribute__((aligned(4))) = {q7, q8, q9, q10, q11, q12, q13, q14, q15, q16};

static int put(char *out, const char *s)
{
    int n = 0;

    while ((out[n] = s[n]) != 0)
        n++;
    return n;
}

int dv_fmt(int value, char *out)
{
    int v = value >> 8;

    if (v >= DV_FIRST && v <= DV_LAST)
        return put(out, dv_names[v - DV_FIRST]);
    return FMT_LONG(value, out);
}

int dv_fmt_short(int value, char *out)
{
    int v = value >> 8;

    if (v >= DV_FIRST && v <= DV_LAST)
        return put(out, dv_short[v - DV_FIRST]);
    return FMT_SHORT(value, out);
}
