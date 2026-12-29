/* SPDX-License-Identifier: GPL-3.0-or-later */
/* The arp's SHUF, RAND and TM: Digiwerk's arp-modes 0.4 (credits in dw2.h; docs/design/modulation/dejavu-tm.md),
 * ported. The stock modes stay; these come after CYCL on knob A of the ARP menu:
 *
 *   SHUF (MODE 5)  every held note in every octave of RANGE once a cycle, in a new random order each cycle; a cycle
 *                  does not start on the note the one before ended on. More than 64 notes x octaves: as RAND.
 *   RAND (MODE 6)  a random held note in a random octave of RANGE at each step.
 *   TM (MODE 7..107)  a Turing Machine loop of notes: one value per step of ARP LENGTH (0..255, random at first),
 *                  put on the notes the loop plays: from the lowest note held up, those of the track's scale (KEYBOARD
 *                  SETUP) over the octaves of RANGE, lowest first; the other notes held are not used. Before an on
 *                  step plays, it takes another of those notes with the chance LOOP CHANGE / 100, LOOP CHANGE being
 *                  MODE - 7: 0 locks the loop, 100 makes every step new every time round; a change touches that step
 *                  only. The steps' offsets are not added.
 * All three take RANGE, the steps' on/off, LEN, SPEED and N.LEN as the stock modes do; SHUF and RAND add the steps'
 * offsets (Wishes' ARP OFS IN SCALE, inkey's arpscale, applies to them as to the stock modes), and their off steps
 * rest without using up a note. MODE is the sound's own byte, saved, loaded and recalled as stock's; the orders and
 * the loops are not saved (a new loop after each power-on).
 *
 * The ARP menu (ArpSetupMenuView): MODE's eighth name (CHRD, which no stock menu reaches) reads TM; knob A steps
 * OFF .. RAND, TM and holds there, and comes back into TM with the track's last LOOP CHANGE; in TM knob E is LOOP
 * CHANGE (0..100) where STEP OFFSET was, and the step graph shows the loop's notes, one bar a step, the playing step
 * marked above the row of squares; the menu's tick redraws it when the loop changes or moves on.
 *
 * The engine runs in the voice interrupt only (the arp's step, tmarp.S am_mode), as the stock arp does; the menu only
 * reads the loop (seeding one it has not made). Digiwerk's code but for the shared random source and key reading
 * (key.c) and without its settings byte and ARP OFS IN SCALE row (Wishes has inkey's). */
#include "dw2.h"

#ifdef DW2_HOST
#define HELD (DW2_HELD)
#define HEADS (DW2_HEADS)
#define ARPST (DW2_ARPST)
#else
#define HELD DW2_HELD
#define HEADS DW2_HEADS
#define ARPST DW2_ARPST
#endif

struct am_track {
    u32 sig;            /* the held set and RANGE the order was made for */
    u32 id;             /* the arp's id it was made in (a new arp starts a new order) */
    u8 m;               /* notes x octaves in the order */
    u8 pos;             /* the next place */
    u8 last;            /* the last slot played */
    u8 made;            /* 1: an order exists */
    u8 perm[64];
};

struct am_track am_tr[16] __attribute__((aligned(4)));
struct am_tm am_tml[16] __attribute__((aligned(4)));
u8 am_chg[16];          /* each track's LOOP CHANGE when it last left TM (knob A brings it back) */
u32 am_rng;             /* 0: not seeded yet (a test may set it) */
u32 am_picks, am_tms;   /* SHUF / RAND steps, TM steps (the gate's tmarp step) */

static u32 rnd(void)
{
    return dw2_rnd(&am_rng, 0x2545f491u);
}

static int held_count(const volatile u32 *w)
{
    int n = 0;

    for (int i = 0; i < 4; i++) {
        u32 x = w[i];
        while (x) {
            x &= x - 1;
            n++;
        }
    }
    return n;
}

/* the k-th held note, lowest first (k below the count) */
int am_held_note(const volatile u32 *w, int k)
{
    for (int note = 0; note < 128; note++)
        if ((w[note >> 5] >> (note & 31)) & 1)
            if (k-- == 0)
                return note;
    return -1;
}

static int clamp_range(int range)
{
    return range < 0 ? 0 : range > 9 ? 9 : range;
}

/* SHUF, RAND: -> the note (0..127), its octave stored at st + 0x1c, or -1 (a rest) */
int am_pick(int t, u8 *st, const u8 *sound, int mode)
{
    const volatile u32 *w = HELD + 4 * (t & 15);
    int range = (signed char)sound[0x161], n = held_count(w), m, k;

    am_picks++;
    if (n <= 0)
        return -1;
    range = clamp_range(range);
    m = n * (range + 1);
    if (mode == 6 || m > 64) {
        k = (int)(rnd() % (u32)m);
    } else {
        struct am_track *a = &am_tr[t & 15];
        u32 sig = w[0] ^ (w[1] * 3u) ^ (w[2] * 5u) ^ (w[3] * 7u) ^ ((u32)range << 28);
        u32 id = *(volatile u32 *)(void *)(st + 0x18);
        if (!a->made || a->sig != sig || a->id != id || a->m != m || a->pos >= m) {
            for (int i = 0; i < m; i++)
                a->perm[i] = (u8)i;
            for (int i = m - 1; i > 0; i--) {           /* Fisher-Yates */
                int j = (int)(rnd() % (u32)(i + 1));
                u8 x = a->perm[i];
                a->perm[i] = a->perm[j];
                a->perm[j] = x;
            }
            if (a->made && m > 1 && a->perm[0] == a->last) {   /* not the note the cycle before ended on */
                int j = 1 + (int)(rnd() % (u32)(m - 1));
                u8 x = a->perm[0];
                a->perm[0] = a->perm[j];
                a->perm[j] = x;
            }
            a->sig = sig;
            a->id = id;
            a->m = (u8)m;
            a->pos = 0;
            a->made = 1;
        }
        k = a->perm[a->pos++];
        a->last = (u8)k;
    }
    *(volatile u32 *)(void *)(st + 0x1c) = (u32)(k / n);
    return am_held_note(w, k % n);
}

/* ---- TM */
int am_is_tm(int mode)
{
    return mode >= 7 && mode <= 107;
}

void am_seed(struct am_tm *s)
{
    if (!s->made) {
        for (int i = 0; i < 16; i++)
            s->v[i] = (u8)rnd();
        s->made = 1;
    }
}

static int in_scale(const struct am_pool *p, int x)
{
    return (p->cls >> ((x + 12 - p->root) % 12)) & 1;
}

void am_pool(struct am_pool *p, int t, int lo, int range)
{
    p->cls = dw2_key(t, &p->root);
    p->lo = lo;
    p->hi = lo + 12 * (clamp_range(range) + 1);
    if (p->hi > 128)
        p->hi = 128;
    p->n = 0;
    for (int x = lo; x < p->hi; x++)
        p->n += in_scale(p, x);
}

/* the k-th note of the pool, lowest first (lo when the pool is empty: lo out of the scale near the top) */
static int tm_pick(const struct am_pool *p, int k)
{
    for (int x = p->lo; x < p->hi; x++)
        if (in_scale(p, x) && k-- == 0)
            return x;
    return p->lo;
}

/* the place in the pool of a value (0..255) */
int am_place(int v, int n)
{
    return (int)(((u32)v * (u32)n) >> 8);
}

/* an on step in TM -> the step's note, or -1 (none held). With the chance LOOP CHANGE / 100 the step first takes
 * another note of the pool (its value then the middle of that note's share of 0..255); no other step changes. The
 * octave above the lowest note held goes to st + 0x1c, the note less those octaves to + 0x0c. */
int am_tm(int t, u8 *st, const u8 *sound, int mode)
{
    struct am_tm *s = &am_tml[t & 15];
    int lo = am_held_note(HELD + 4 * (t & 15), 0), i = (int)(*(volatile u32 *)(void *)st & 15), c = mode - 7, k, x;
    struct am_pool p;

    am_tms++;
    am_seed(s);
    if (lo < 0)
        return -1;
    am_pool(&p, t & 15, lo, (signed char)sound[0x161]);
    k = am_place(s->v[i], p.n);
    if (p.n > 1 && (c >= 100 || (c > 0 && (int)(rnd() % 100u) < c))) {
        k = (k + 1 + (int)(rnd() % (u32)(p.n - 1))) % p.n;
        s->v[i] = (u8)((256 * k + 128) / p.n);
    }
    x = tm_pick(&p, k);
    *(volatile u32 *)(void *)(st + 0x1c) = (u32)((x - lo) / 12);
    *(volatile u32 *)(void *)(st + 0x0c) = (u32)(x - 12 * ((x - lo) / 12));
    return x;
}
