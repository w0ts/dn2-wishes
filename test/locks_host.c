/* csrc/sampler/locks.c on the host: the sound locks of the playing and the next pattern, against a whole look at both.
 * Random patterns, edits (counted as stock's change notices are), switches with and without the next pattern known, project
 * loads. After every change the set has to be the whole look's within the polls a look takes, and between changes nothing
 * of a pattern is read. test/test_locks_c.py builds and runs it:  locks_host SEED STEPS -> "checks N fails M ..." */
#define LOCKS_HOST 1
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../csrc/sampler/locks.c"

#define NPAT 6
static u8 pats[NPAT][LK_TRACK * 16u];
static u8 types[128];
uptr lk_host_playing, lk_host_next;
volatile u32 lc_edits, smp_pj_loads, smp_pj_news;
unsigned long lk_host_reads;
u32 lk_host_type(u32 n) { return types[n]; }

static unsigned long checks, fails;
#define CHECK(c, ...) do { checks++; if (!(c)) { fails++; if (fails <= 20) { printf("FAIL line %d: ", __LINE__); \
    printf(__VA_ARGS__); printf("\n"); } } } while (0)

static u32 rnd(u32 n) { return (u32)rand() % n; }

static void blank(u32 p)
{
    for (u32 t = 0; t < 16u; t++) {
        u8 *tr = pats[p] + LK_TRACK * t;
        memset(tr, 0, LK_TRACK);
        memset(tr + LK_LOCKS, 0xFF, LK_STEPS);
    }
}

static void lock(u32 p, u32 t, u32 s, int snd, int trig)
{
    u8 *tr = pats[p] + LK_TRACK * t;
    tr[2u * s + 1u] = (u8)(0x80u | (trig ? 1u : 0u));
    tr[LK_LOCKS + s] = (u8)snd;
}

static void whole(uptr at, u32 *m)                  /* every lock byte of the pattern, one by one -> its types */
{
    const u8 *p = (const u8 *)at;
    for (u32 t = 0; p && t < 16u; t++)
        for (u32 s = 0; s < LK_STEPS; s++) {
            u32 v = p[LK_TRACK * t + LK_LOCKS + s];
            if (v < 128u && (p[LK_TRACK * t + 2u * s + 1u] & 1u) && types[v] < 128u)
                m[types[v] >> 5] |= 1u << (types[v] & 31u);
        }
}

static u32 now = 0x7FFFFF00u;                       /* (over 2^31 on the way: the clock's sign never matters) */
static void polls(u32 n)
{
    for (u32 k = 0; k < n; k++)
        now += LK_EVERY, slk_poll(now);
}

static void same(const char *what)
{
    u32 a[4] = {0}, b[4] = {0};
    whole(lk_host_playing, a), whole(lk_host_next, a);
    slk_types(b);
    CHECK(!memcmp(a, b, sizeof a), "%s: %08x %08x %08x %08x, a whole look says %08x %08x %08x %08x", what, b[0], b[1],
          b[2], b[3], a[0], a[1], a[2], a[3]);
}

#define LOOK (16u / LK_SLICE + 1u)                  /* the polls one pattern's look takes */

int main(int argc, char **argv)
{
    srand(argc > 1 ? (unsigned)atoi(argv[1]) : 1u);
    u32 steps = argc > 2 ? (u32)atoi(argv[2]) : 20000u, held = 0, changes = 0;
    for (u32 k = 0; k < 128u; k++)
        types[k] = (u8)rnd(70u);
    for (u32 p = 0; p < NPAT; p++)
        blank(p);
    polls(3);                                       /* (power-on: no pattern yet) */
    same("no pattern");

    /* the next pattern known: its locks count before it plays, and at the change nothing is looked at again */
    types[7] = 3;
    lock(1, 15, 127, 7, 1);                         /* (the last step of the last track) */
    lk_host_playing = (uptr)pats[0];
    polls(2u * LOOK);
    same("a pattern plays");
    lk_host_next = (uptr)pats[1];
    polls(2u * LOOK);
    u32 m[4] = {0};
    slk_types(m);
    CHECK(m[0] >> 3 & 1u, "a lock of the next pattern is not seen before it plays");
    unsigned long r = lk_host_reads;
    lk_host_playing = lk_host_next, lk_host_next = 0;
    now += LK_EVERY, slk_poll(now);
    same("the change, at once");
    CHECK(lk_host_reads == r, "the change looked at a pattern it had looked at before");

    /* a lock with no trig, and a sound of no machine */
    blank(0), lock(0, 0, 0, 7, 0);
    lk_host_playing = (uptr)pats[0];
    polls(2u * LOOK);
    memset(m, 0, sizeof m), slk_types(m);
    CHECK(!(m[0] | m[1] | m[2] | m[3]), "a lock on a step with no trig counts");

    for (u32 i = 0; i < steps; i++) {
        u32 e = rnd(12u);
        changes++;
        if (e < 5u) {                               /* an edit, counted */
            u32 p = rnd(NPAT);
            lock(p, rnd(16u), rnd(128u), rnd(3u) ? (int)rnd(128u) : 0xFF, rnd(4u) != 0);
            lc_edits++;
        } else if (e == 5u) {
            blank(rnd(NPAT)), lc_edits++;
        } else if (e < 9u) {                        /* a pattern change, the next one known or not */
            lk_host_playing = rnd(2u) && lk_host_next ? lk_host_next : (uptr)pats[rnd(NPAT)];
            lk_host_next = rnd(2u) ? (uptr)pats[rnd(NPAT)] : 0;
        } else if (e == 9u) {                       /* a project: the same addresses, other patterns, other sounds */
            for (u32 p = 0; p < NPAT; p++) {
                blank(p);
                for (u32 n = rnd(6u); n; n--)
                    lock(p, rnd(16u), rnd(128u), (int)rnd(128u), 1);
            }
            for (u32 k = 0; k < 128u; k++)
                types[k] = (u8)rnd(140u);
            if (rnd(2u)) smp_pj_loads++; else smp_pj_news++;
        } else if (e == 10u)
            types[rnd(128u)] = (u8)rnd(70u);        /* a pool sound changed: read at the next plan, no look needed */
        else {                                      /* edits without end: a look still comes to its end */
            for (u32 k = 0; k < 8u * LOOK + LK_EDIT / LK_EVERY; k++) {
                lock(0, rnd(16u), rnd(128u), (int)rnd(128u), 1), lc_edits++;
                polls(1);
            }
            blank(0), lock(0, 3, 9, 5, 1);          /* ... also while the UI pass is slow: a look longer than LK_EDIT */
            lk_host_playing = (uptr)pats[0], lk_host_next = 0;
            for (u32 k = 0; k < 4u * LOOK; k++)
                now += LK_EDIT, lc_edits++, slk_poll(now);
            same("edits without end, a slow UI pass");
        }
        polls(3u * LOOK + LK_EDIT / LK_EVERY + 2u);
        same("after a change");
        r = lk_host_reads;
        u32 g = slk_gen;
        polls(20);
        held++;
        CHECK(lk_host_reads == r, "%lu reads of a pattern with nothing changed", lk_host_reads - r);
        CHECK(slk_gen == g, "slk_gen moved with nothing changed");
    }
    printf("changes %u held %u checks %lu fails %lu\n", changes, held, checks, fails);
    return fails != 0;
}
