/* The machines a pattern's sound locks play (docs/design/dsp-load/dsp-room-2026-12-17.md 11). A step with a sound lock
 * plays a sound of the project's pool instead of its track's, so its machine is in no track: lou.c wanted none for it (a
 * lamp's step was silent, and WAVETONE's or SWARMER's tables could be out at that step). Here the playing pattern's locks
 * are looked at once when it becomes the playing one, and the next pattern's as soon as it is known (armed, cued, or the
 * chain's next), so what a step needs is in the pool before the step plays.
 *
 *   the look   stock 1.12 keeps a byte a step, track + 1024 + step: 0..127 the pool's sound, 0xFF none [M: the trig
 *              builder, 0x400d89d0]. 2,048 bytes a pattern, four at a time, LK_SLICE tracks a poll. It notes which of the
 *              pool's 128 sounds a step with a trig plays
 *   the types  read from the pool when lou.c plans (slk_types), never here: a pool sound that changes needs no new look
 *   again      after an edit (chg.c lc_edits: stock's own change notices), at most every LK_EDIT periods, and after a
 *              project load or NEW. What was seen before stands until a look is whole
 *   not seen   the song's next pattern (the song player gives none before the change: looked at when it plays), and what a
 *              sound lock brings besides its machine (inserts and filters belong to the track)
 * Between changes a poll is a few compares and reads nothing of a pattern. */
#ifdef LOCKS_HOST                                   /* (test/locks_host.c) */
typedef unsigned long uptr;
typedef unsigned int u32;
typedef unsigned char u8;
#define D_
extern uptr lk_host_playing, lk_host_next;
extern unsigned long lk_host_reads;
extern u32 lk_host_type(u32 n);
#define LK_PLAYING lk_host_playing
#define LK_NEXT() lk_host_next
#define POOL_TYPE(n) lk_host_type(n)
#define FOUR(p) (lk_host_reads++, (u32)(p)[0] << 24 | (u32)(p)[1] << 16 | (u32)(p)[2] << 8 | (p)[3])
#else
typedef unsigned int u32;
typedef unsigned char u8;
typedef u32 uptr;
#define D_ __attribute__((section(".data")))
#define LK_PLAYING (*(volatile u32 *)0x42C5B9A0u)   /* the playing pattern (lp-research.md (c)) */
extern u32 lc_next_addr(void);                      /* (csrc/livectl/seq.c) the next one's address, 0 unknown */
#define LK_NEXT() lc_next_addr()
#define POOL_TYPE(n) (*(volatile u8 *)(0x4240DBCBu + 1163u * (n) + 0xDEu))  /* a pool sound's machine type */
#define FOUR(p) (*(const volatile u32 *)(p))        /* (no alignment needed on this ColdFire) */
#endif

#define LK_TRACK 1701u                              /* a pattern's tracks, from its start */
#define LK_LOCKS 1024u                              /* ... a track's lock bytes; its steps' flags, 16 bits each, at + 0 */
#define LK_STEPS 128u
#define LK_SLICE 4u                                 /* tracks a poll */
#define LK_EVERY 8u                                 /* periods between polls (lou.c LOU_EVERY) */
#define LK_EDIT 75u                                 /* ... between two looks for edits (50 ms) */

extern volatile u32 lc_edits, smp_pj_loads, smp_pj_news;

struct look {
    uptr pat;                                       /* the pattern, 0 none */
    u32 sign, at;                                   /* the edits and loads this look has seen; when it began */
    u32 busy, t;                                    /* under way: its next track */
    u32 snd[4], got[4];                             /* the pool sounds its locks play: as last known; so far */
};
static struct look look[2] D_;                      /* the playing pattern's and the next one's: look[cur], the other */
static u32 cur D_ = 0;
u32 slk_gen D_ = 0;                                  /* goes up when the locked sounds change (lou.c's record) */

static void known(struct look *e, const u32 *m)
{
    u32 d = 0;
    for (u32 i = 0; i < 4u; i++) {
        d |= e->snd[i] ^ m[i];
        e->snd[i] = m[i];
    }
    slk_gen += d != 0u;
}

static void begin(struct look *e, uptr pat, u32 sign, u32 now)
{
    e->pat = pat, e->sign = sign, e->at = now, e->t = 0, e->busy = pat != 0u;
    for (u32 i = 0; i < 4u; i++)
        e->got[i] = 0;
    if (!pat)
        known(e, e->got);
}

static void slice(struct look *e)
{
    for (u32 n = 0; n < LK_SLICE; n++, e->t++) {
        const u8 *tr = (const u8 *)e->pat + LK_TRACK * e->t, *l = tr + LK_LOCKS;
        for (u32 s = 0; s < LK_STEPS; s += 4u) {
            if (FOUR(l + s) == 0xFFFFFFFFu)
                continue;
            for (u32 k = s; k < s + 4u; k++)
                if (l[k] < 128u && (tr[2u * k + 1u] & 1u))
                    e->got[l[k] >> 5] |= 1u << (l[k] & 31u);
        }
    }
    if (e->t >= 16u) {
        e->busy = 0;
        known(e, e->got);
    }
}

/* the UI pass (lou.c lou_poll), NOW link.c's periods */
void slk_poll(u32 now)
{
    static u32 last D_ = 0;
    if (now - last < LK_EVERY)
        return;
    last = now;
    uptr p[2] = {LK_PLAYING, LK_NEXT()};
    u32 sign = lc_edits + smp_pj_loads + smp_pj_news;
    if (p[1] == p[0])
        p[1] = 0;
    if (p[0] != look[cur].pat && p[0] == look[cur ^ 1u].pat && !look[cur ^ 1u].busy)
        cur ^= 1u;                                  /* the next one plays now: known already (the one before: the next
                                                     * again in a chain of two) */
    for (u32 i = 0; i < 2u; i++) {
        struct look *e = &look[cur ^ i];
        if (p[i] != e->pat || (sign != e->sign && !e->busy && now - e->at >= LK_EDIT))
            begin(e, p[i], sign, now);
    }
    if (look[cur].busy)
        slice(&look[cur]);
    else if (look[cur ^ 1u].busy)
        slice(&look[cur ^ 1u]);
}

/* the machine types both patterns' locks play, a bit each (0..127), into M */
void slk_types(u32 *m)
{
    for (u32 i = 0; i < 4u; i++)
        m[i] = 0;
    for (u32 i = 0; i < 4u; i++)
        for (u32 w = look[0].snd[i] | look[1].snd[i], n = 32u * i; w; w >>= 1, n++)
            if (w & 1u) {
                u32 ty = POOL_TYPE(n);
                if (ty < 128u)
                    m[ty >> 5] |= 1u << (ty & 31u);
            }
}
