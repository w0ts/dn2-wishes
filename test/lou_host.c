/* The genie memory planner (csrc/sampler/lou.c, docs/design/dsp-load/plugins.md 10.9) on the host, against a model of the
 * DSP's loader (ldserve's checks as 10.9 states them), in the manner of Optimist's arena test (tests/arena_test.c there):
 * random libraries of genies (one to four parts, code, L2 state / DDR work / L1 scratch / const areas, per-voice sizes,
 * fallbacks, F_SHARED keys), random switches of the 16 tracks' machines, the DSP refusing an UNLOAD now and then (a voice
 * still sounds it) or a LOAD (an MDMA1 error), and after every answer the invariants:
 *   - every op of a request checks as the DSP checks it: a LOAD's slot free, its code inside an L2 block, each area with
 *     room set by an AREA op, inside a pool its kind (and fallback) allows, aligned, over no other room but a room of the
 *     same F_SHARED key at the same place, a shared area no larger than the largest held room of its key; a later part
 *     only after its genie's earlier parts;
 *   - a genie is asked for whole: a genie none of whose parts is held gets every part's LOAD in one request, or none;
 *   - what lou.c holds (s_unit, s_place, s_ap) is what the DSP holds;
 *   - a genie's held parts are always parts 0..k (unloaded last part first);
 *   - no leak: with no track on a genie and no voice sounding, the pool empties, every room given back;
 *   - the meter's lamp space figure (lou_pool_pct) is the DSP's rooms in L2, marked word by word on a map of the pool's
 *     blocks; its fast bytes (lou_fast_bytes, the whole memory's figure) those and the areas in L1's pool;
 *   - the tables' room (lou_tab.h): a lamp's code or area
 *     goes there only when no other block (nor its fallback) has room; no room of a lamp in it while the tables are LIVE; they
 *     come back when nothing is there; no lamp is refused that fits there; a lamp a track plays is asked to leave only from
 *     that room, with the sequencer stopped; a boot whose copy failed (h_nocopy) never has a lamp there;
 *   - a genie alone in an empty pool that fits is placed; one whose area fits no pool is refused (POOL FULL said).
 * test/test_lou_c.py builds it with the constants dnfw.waverider.cpage passes (its own pool geometry) and runs it:
 *   lou_host SEED STEPS   -> "checks N fails M", each failure on a line of its own; exit 1 on a failure */

#define LOU_HOST 1
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../csrc/sampler/lou.c"

static unsigned long checks, fails;
#define CHECK(c, ...) do { checks++; if (!(c)) { fails++; if (fails <= 40) { printf("FAIL line %d: ", __LINE__); \
    printf(__VA_ARGS__); printf("\n"); } } } while (0)

/* -- what lou.c reads ---------------------------------------------------------------------------------------------- */
u32 smp_lamps_units, smp_lamps_umach[LD_MAX_UNITS], smp_lamps_ucode[LD_MAX_UNITS];
u32 smp_lamps_uarea[LD_MAX_UNITS][LD_AREA_MAX];
u16 smp_lamps_ukey[LD_MAX_UNITS][LD_AREA_MAX];
int smp_tables = 2;
u8 ins_sel[16][INS_SLOTS];
volatile u32 smp_periods;
signed char lou_host_type[16];
u32 lou_host_play;                                /* the sequencer runs (lou_tab.h) */
int lou_host_pv = -1;                            /* (lou.c the preset preview: no list up on the host) */
u8 smp_lamps_desc[1][INS_DESC_BYTES];
u32 smp_lamps_ndesc;
#define D3_HDR 24u
static u8 d3[LD_MAX_UNITS][D3_HDR];             /* each genie a class 3 description's head: its name "G" and its type */
static u32 n_d3;
const u8 *smp_lamps_d3(u32 type)
{
    for (u32 k = 0; k < n_d3; k++)
        if (d3[k][5] == type)
            return d3[k];
    return 0;
}
static u32 msgs;
static char msg_last[24];
static u32 box_seq, box_until, box_up;          /* (csrc/livectl/msg.c's box: up for its time, or until lc_msg_end) */
static int h_dialog;                            /* a stock dialog up */
static int h_moving;                            /* LIVE SELECT's cursor on its way */
int msel_moving(void) { return h_moving; }
u32 slk_gen;                                     /* (locks.c: its own test is test/locks_host.c) the locks' machines */
static u32 h_lock[4];
void slk_poll(u32 now) { (void)now; }
void slk_types(u32 *m) { for (u32 i = 0; i < 4u; i++) m[i] = h_lock[i]; }
int fxs_get(int t, int k) { (void)t, (void)k; return 0; }
u32 smp_lamps_noroom(char *out) { (void)out; return 0; }    /* (lamps.c: every lamp had room; its box: scripts/emu_lou.py) */
void lc_msg_local(const char *text, u32 dur_100ms)
{
    msgs++;
    CHECK(strlen(text) <= 20u, "the box's text %s: past 20 characters", text);
    snprintf(msg_last, sizeof msg_last, "%s", text);
    box_up = 1, box_until = smp_periods + dur_100ms * 150u;
    box_seq++;
}
u32 lc_msg_seq(void) { return box_seq; }
int lc_msg_end(u32 seq)
{
    int was = box_up && seq == box_seq && (int)(smp_periods - box_until) < 0;
    if (was)
        box_up = 0;
    return was;
}
int fxg_wants_track(int t, u32 key) { (void)t, (void)key; return 0; }
int fxg_wants_global(u32 key) { (void)key; return 0; }
u32 fxg_track_word(int t) { (void)t; return 0; }
u32 fxg_global_word(void) { return 0; }
u32 smp_lamps_gen;

/* (lou.c plan_due, plan on change) every plan the rule skips is run anyway here: it must ask for nothing and change
 * nothing a later plan or the box reads (lou_full, lou_said, note_new, note_due, the slots' waits) */
static unsigned long n_skips, n_skip_bad;
static void host_skip_check(u32 now)
{
    u32 full[MW], said[MW], nnew[MW], wait[LOU_SLOTS], due = note_due, reqs = lou_reqs, tw = tab_wait;
    memcpy(full, lou_full, sizeof full), memcpy(said, lou_said, sizeof said), memcpy(nnew, note_new, sizeof nnew);
    memcpy(wait, s_wait, sizeof wait);
    n_skips++;
    plan(now);
    int same = lou_reqs == reqs && !lou_req_n && !lou_new && note_due == due && !memcmp(full, lou_full, sizeof full)
               && !memcmp(said, lou_said, sizeof said) && !memcmp(nnew, note_new, sizeof nnew)
               && !memcmp(wait, s_wait, sizeof wait) && tw == tab_wait;
    n_skip_bad += !same;
    CHECK(same, "period %u: a plan skipped (nothing changed) would have asked %u op(s) or changed POOL FULL's state",
          now, lou_req[2]);
}


/* -- the library: genies of 1..4 parts, each part a unit ------------------------------------------------------------ */
#define TYPES 30                                /* machine types 32..61 */
static u32 n_gen, g_type[LD_MAX_UNITS], g_parts[LD_MAX_UNITS], g_unit[LD_MAX_UNITS][LOU_PARTS_MAX];
static int g_big[LD_MAX_UNITS];                 /* an area larger than any pool: always refused */

static u32 rnd(u32 n) { return (u32)(rand() % (int)n); }

static u32 pool_lo(const u32 (*b)[2], u32 nb, u32 *largest)
{
    u32 m = 0;
    for (u32 k = 0; k < nb; k++)
        m = b[k][1] - b[k][0] > m ? b[k][1] - b[k][0] : m;
    *largest = m;
    return nb;
}

static u32 area_word(u32 kind, u32 total, u32 alog, int fb)
{
    return total >> 2 | alog << LOU_AW_ALIGN_SHIFT | (fb ? LOU_AW_FALLBACK : 0u) | kind << LOU_AW_KIND_SHIFT;
}

static void make_unit(u32 u, u32 type, u32 part, int big)
{
    u32 l2, ddr, l1;
    pool_lo(blk, LOU_BLOCKS, &l2);
    pool_lo(ddr_blk, LOU_DDR_BLOCKS, &ddr);
    pool_lo(l1_blk, LOU_L1_BLOCKS, &l1);
    smp_lamps_umach[u] = (LOU_MACH_ID + type) | part << LOU_PART_SHIFT;
    smp_lamps_ucode[u] = 32u + rnd(l2 / 4u / 6u);   /* code: up to a sixth of the largest block */
    u32 na = rnd(LD_AREA_MAX + 1u), keys = 0;
    for (u32 j = 0; j < LD_AREA_MAX; j++)
        smp_lamps_uarea[u][j] = 0, smp_lamps_ukey[u][j] = 0;
    for (u32 j = 0; j < na; j++) {
        u32 kind = 1u + rnd(4u), alog = LD_ALIGN_LOG_MIN + rnd(LD_ALIGN_LOG_MAX - LD_ALIGN_LOG_MIN + 1u), sz;
        int fb = (kind == LD_A_L2 || kind == LD_A_L1) && rnd(2u);
        if (kind == LD_A_L2)
            sz = 16u + rnd(l2 / 4u);
        else if (kind == LD_A_DDR)
            sz = 4096u + rnd(ddr / 6u);
        else if (kind == LD_A_L1)
            sz = 16u + rnd(l1 + l1 / 2u);
        else
            sz = 4u + rnd(4096u);
        if (rnd(3u) == 0 && kind != LD_A_CONST)  /* per voice */
            sz = sz / LD_VOICES + 4u, sz *= LD_VOICES;
        sz = (sz + (1u << alog) - 1u) & ~((1u << alog) - 1u);
        smp_lamps_uarea[u][j] = area_word(kind, sz, alog, fb);
        if (kind != LD_A_CONST && rnd(4u) == 0) {   /* F_SHARED: keys 1..3, each once in a unit */
            u32 key = 1u + rnd(3u);
            if (!(keys >> key & 1u)) {
                keys |= 1u << key;
                smp_lamps_ukey[u][j] = (u16)key;
            }
        }
    }
    if (big)                                    /* larger than the DDR pool: refused wherever it would go */
        smp_lamps_uarea[u][0] = area_word(LD_A_DDR, (ddr + 0x1000u) & ~0xFFFu, 12u, 0), smp_lamps_ukey[u][0] = 0;
}

static void make_library(void)
{
    u32 u = 0, used = 0;
    n_gen = 0;
    while (u < LD_MAX_UNITS - LOU_PARTS_MAX && n_gen < TYPES && rnd(12u)) {
        u32 type;
        do
            type = 32u + rnd(TYPES);
        while (used >> (type - 32u) & 1u);
        used |= 1u << (type - 32u);
        u32 np = rnd(4u) ? 1u : 2u + rnd(LOU_PARTS_MAX - 1u);
        g_type[n_gen] = type, g_parts[n_gen] = np, g_big[n_gen] = rnd(25u) == 0;
        u8 *d = d3[n_gen];                       /* its name: "G" and the type (lou.c names it in POOL FULL) */
        memset(d, 0, D3_HDR);
        d[4] = 3u, d[5] = (u8)type, d[8] = 'G', d[9] = (u8)('0' + type / 10u), d[10] = (u8)('0' + type % 10u);
        for (u32 p = 0; p < np; p++) {
            g_unit[n_gen][p] = u;
            make_unit(u++, type, p, g_big[n_gen] && p == np - 1u);
        }
        n_gen++;
    }
    smp_lamps_units = u;
    smp_lamps_gen += 2u;                         /* (as smp_lamps_build: the units' table changed) */
    n_d3 = n_gen;
}

/* -- the DSP's model ------------------------------------------------------------------------------------------------ */
static u32 d_unit[LOU_SLOTS], d_place[LOU_SLOTS], d_ap[LOU_SLOTS][LD_AREA_MAX], pend[LOU_SLOTS][LD_AREA_MAX];
static int d_tab = 1, h_nocopy;                 /* stock's tables LIVE (slot LOU_TAB_SLOT); their copy failed at power-on */
static u32 pend_unit, pend_code;                /* (d_room_for) the unit being placed + 1, its code's place */
static unsigned long n_tab_out, n_tab_back, n_home, n_stay, n_in_tab, n_last;
static u32 p_inuse = 0, p_dmaerr = 0;           /* chances in 1,000 */
static u32 seq_done;
static u32 kept_now;                           /* slots whose UNLOAD the DSP refused in this request */
static unsigned long n_over;
static u32 lost_now;                            /* LOADs of this request the DSP refused, so far */
static u8 asked[LD_MAX_UNITS];                  /* units this request LOADs, so far */

static u32 abytes(u32 u, u32 j) { return a_bytes(u, j); }
static u32 akind(u32 u, u32 j) { return smp_lamps_uarea[u][j] >> LOU_AW_KIND_SHIFT; }

static int inside(const u32 (*b)[2], u32 nb, u32 lo, u32 n)
{
    if (b == blk && !d_tab && lo >= LOU_TAB_LO && lo + n <= LOU_TAB_HI)   /* (the tables' room, while they are out) */
        return 1;
    for (u32 k = 0; k < nb; k++)
        if (lo >= b[k][0] && n <= b[k][1] - b[k][0] && lo - b[k][0] <= b[k][1] - b[k][0] - n)
            return 1;
    return 0;
}

/* room I (0 code, 1 + j area j) of DSP slot S -> [lo, lo + n), its key; 0 none */
static int d_room(u32 s, u32 i, u32 *lo, u32 *n, u32 *key)
{
    if (!d_unit[s])
        return 0;
    u32 u = d_unit[s] - 1u;
    if (!i) {
        *lo = d_place[s], *n = span(u), *key = 0;
        return 1;
    }
    if (!abytes(u, i - 1u))
        return 0;
    *lo = d_ap[s][i - 1u], *n = abytes(u, i - 1u), *key = smp_lamps_ukey[u][i - 1u];
    return 1;
}

static u32 genie_of(u32 u)
{
    for (u32 g = 0; g < n_gen; g++)
        for (u32 p = 0; p < g_parts[g]; p++)
            if (g_unit[g][p] == u)
                return g;
    return ~0u;
}
static int d_holds(u32 u)
{
    for (u32 s = 0; s < LOU_SLOTS; s++)
        if (d_unit[s] == u + 1u)
            return 1;
    return 0;
}

/* a LOAD of unit U into slot S at AT with the areas set by AREA ops: as the DSP checks it -> 1 placed */
static int d_load(u32 s, u32 u, u32 at)
{
    CHECK(s < LOU_SLOTS && !d_unit[s], "LOAD into slot %u: not free", s);
    CHECK(u < smp_lamps_units && !d_holds(u), "LOAD of unit %u: none, or held already", u);
    if (s >= LOU_SLOTS || d_unit[s] || u >= smp_lamps_units || d_holds(u))
        return 0;
    u32 g = genie_of(u), p = smp_lamps_umach[u] >> LOU_PART_SHIFT;
    for (u32 q = 0; q < p; q++) {           /* (W_GENIE: refused when an earlier part this request asked for was) */
        CHECK(d_holds(g_unit[g][q]) || asked[g_unit[g][q]], "LOAD of unit %u (part %u): part %u neither live nor asked", u,
              p, q);
        if (!d_holds(g_unit[g][q]))
            return 0;
    }
    CHECK(!(at & (LOU_PLACE_ALIGN - 1u)) && inside(blk, LOU_BLOCKS, at, span(u)), "LOAD %u: code at %#x not in a block",
          u, at);
    u32 lo[1 + LD_AREA_MAX], n[1 + LD_AREA_MAX], key[1 + LD_AREA_MAX], has[1 + LD_AREA_MAX];
    lo[0] = at, n[0] = span(u), key[0] = 0, has[0] = 1;
    int over = 0;
    for (u32 j = 0; j < LD_AREA_MAX; j++) {
        u32 b = abytes(u, j), k = akind(u, j), a = pend[s][j], w = smp_lamps_uarea[u][j];
        u32 al = 1u << ((w >> LOU_AW_ALIGN_SHIFT) & 0xFu), fb = w & LOU_AW_FALLBACK;
        has[1 + j] = b != 0;
        if (!b) {
            CHECK(!a, "unit %u area %u: an AREA op for an area with no room", u, j);
            continue;
        }
        CHECK(a != 0, "unit %u area %u: no AREA op", u, j);
        CHECK(!(a & ((al < 4u ? 4u : al) - 1u)), "unit %u area %u at %#x: not on %u", u, j, a, al);
        int ok = (k == LD_A_L2 && (inside(blk, LOU_BLOCKS, a, b) || (fb && inside(ddr_blk, LOU_DDR_BLOCKS, a, b))))
                 || (k == LD_A_DDR && inside(ddr_blk, LOU_DDR_BLOCKS, a, b))
                 || (k == LD_A_L1 && (inside(l1_blk, LOU_L1_BLOCKS, a, b) || (fb && inside(blk, LOU_BLOCKS, a, b))));
        CHECK(ok, "unit %u area %u (kind %u, fallback %u) at %#x + %u: not in its pools", u, j, k, !!fb, a, b);
        lo[1 + j] = a, n[1 + j] = b, key[1 + j] = smp_lamps_ukey[u][j];
    }
    for (u32 i = 0; i <= LD_AREA_MAX; i++) {     /* over no room held (but one of its own key at its own place) */
        if (!has[i])
            continue;
        for (u32 i2 = 0; i2 < i; i2++)
            if (has[i2])
                CHECK(lo[i] >= lo[i2] + n[i2] || lo[i2] >= lo[i] + n[i], "unit %u: its rooms %u and %u overlap", u, i2, i);
        u32 grant = 0, gn = 0;
        for (u32 t = 0; t < LOU_SLOTS; t++)
            for (u32 r = 0; r <= LD_AREA_MAX; r++) {
                u32 l2, n2, k2;
                if (!d_room(t, r, &l2, &n2, &k2))
                    continue;
                int kept = kept_now >> t & 1u;  /* (lou.c gave its room to this request: the DSP refuses the LOAD) */
                if (key[i] && k2 == key[i]) {
                    grant = 1, gn = n2 > gn ? n2 : gn;
                    if (kept && l2 != lo[i])
                        over = 1;
                    else
                        CHECK(l2 == lo[i], "unit %u room %u key %u at %#x: its grant is at %#x", u, i, key[i], lo[i], l2);
                    continue;
                }
                if (kept && !(lo[i] >= l2 + n2 || l2 >= lo[i] + n[i]))
                    over = 1;
                else
                    CHECK(lo[i] >= l2 + n2 || l2 >= lo[i] + n[i],
                          "unit %u room %u [%#x +%u) over slot %u's room %u [%#x +%u)", u, i, lo[i], n[i], t, r, l2, n2);
            }
        if (grant && !over && n[i] > gn && lost_now)   /* (its grant's largest holder was in this request and the DSP
                                                 * refused it: the DSP refuses this one too, W_AREA) */
            over = 1;
        else if (grant && !over)
            CHECK(n[i] <= gn, "unit %u key %u: %u B, larger than its grant's %u B", u, key[i], n[i], gn);
    }
    if (over) {                                 /* W_OVER / W_AREA: refused, asked again at a later plan */
        n_over++;
        return 0;
    }
    if (rnd(1000u) < p_dmaerr)                  /* MDMA1 error: the slot stays free */
        return 0;
    d_unit[s] = u + 1u, d_place[s] = at;
    for (u32 j = 0; j < LD_AREA_MAX; j++)
        d_ap[s][j] = abytes(u, j) ? pend[s][j] : 0u;
    return 1;
}

/* BYTES on AL fit in a block of B beside every room the DSP holds (the request's AREA places for slot PS too) */
static int d_room_for(const u32 (*b)[2], u32 nb, u32 bytes, u32 al, u32 ps)
{
    for (u32 k = 0; k < nb; k++)
        for (u32 at = (b[k][0] + al - 1u) & ~(al - 1u); at + bytes <= b[k][1];) {
            u32 over = 0;
            for (u32 s = 0; s < LOU_SLOTS && !over; s++)
                for (u32 r = 0; r <= LD_AREA_MAX && !over; r++) {
                    u32 lo, n, key;
                    if (d_room(s, r, &lo, &n, &key) && at < lo + n && at + bytes > lo)
                        over = lo + n;
                }
            for (u32 j = 0; j < LD_AREA_MAX && !over; j++)
                if (pend[ps][j] && pend_unit && at < pend[ps][j] + a_bytes(pend_unit - 1u, j) && at + bytes > pend[ps][j])
                    over = pend[ps][j] + a_bytes(pend_unit - 1u, j);
            if (pend_code && !over && at < pend_code + span(pend_unit - 1u) && at + bytes > pend_code)
                over = pend_code + span(pend_unit - 1u);
            if (!over)
                return 1;
            at = (over + al - 1u) & ~(al - 1u);
        }
    return 0;
}

static int in_room(u32 at) { return at >= LOU_TAB_LO && at < LOU_TAB_HI; }
static int d_in_room(u32 u)                     /* a part of unit U's genie has a room in the tables' */
{
    for (u32 s = 0; s < LOU_SLOTS; s++)
        for (u32 r = 0; r <= LD_AREA_MAX && d_unit[s]; r++) {
            u32 lo, n, key;
            if (genie_of(d_unit[s] - 1u) == genie_of(u) && d_room(s, r, &lo, &n, &key) && in_room(lo))
                return 1;
        }
    return 0;
}

/* a LOAD of unit X (slot S, at AT) that puts something in the tables' room: each such thing fits nowhere else */
static void last_resort(u32 s, u32 x, u32 at, int unloads)
{
    if (unloads)                                /* (a room freed in this request: lou.c may count it held still) */
        return;
    pend_unit = x + 1u, pend_code = 0;
    u32 keep[LD_AREA_MAX];
    memcpy(keep, pend[s], sizeof keep);
    if (in_room(at)) {
        memset(pend[s], 0, sizeof pend[s]);
        CHECK(!d_room_for(blk, LOU_BLOCKS, span(x), LOU_PLACE_ALIGN, s), "unit %u's code in the tables' room, and a block has room", x);
        n_last++;
    }
    pend_code = at;
    for (u32 j = 0; j < LD_AREA_MAX; j++)
        pend[s][j] = 0;
    for (u32 j = 0; j < LD_AREA_MAX; j++) {     /* (its areas are placed in order, each beside those before it) */
        u32 w = smp_lamps_uarea[x][j], al = 1u << (w >> LOU_AW_ALIGN_SHIFT & 0xFu), fb = w & LOU_AW_FALLBACK;
        if (in_room(keep[j]) && !smp_lamps_ukey[x][j]) {
            CHECK(!d_room_for(blk, LOU_BLOCKS, a_bytes(x, j), al < 4u ? 4u : al, s), "unit %u's area %u there, and a block has room", x, j);
            CHECK(akind(x, j) != LD_A_L2 || !fb || !d_room_for(ddr_blk, LOU_DDR_BLOCKS, a_bytes(x, j), al < 4u ? 4u : al, s),
                  "unit %u's area %u there, and its fallback has room", x, j);
            n_last++;
        }
        pend[s][j] = keep[j];
    }
    pend_unit = pend_code = 0;
}

/* the request lou.c sent: every op, in order, as the DSP would; then its answer */
static void serve(void)
{
    const u32 *w;
    u32 n = lou_take(&w);
    if (!n)
        return;
    u32 m = w[2], sum = LOU_SEED;
    int unloads = 0, later;
    u8 room0[LD_MAX_UNITS];                     /* (before the request) a part of unit k's genie in the tables' room */
    for (u32 k = 0; k < smp_lamps_units; k++)
        room0[k] = (u8)d_in_room(k);
    CHECK(w[0] == LOU_REQ_MAGIC && n == 4u + 2u * m && m <= LOU_OPS_MAX, "request: magic, length");
    for (u32 i = 0; i < 3u; i++)
        sum += w[i];
    for (u32 i = 0; i < 2u * m; i++)
        sum += w[4u + i];
    CHECK(sum == w[3], "request: its sum");
    if (w[1] != seq_done) {                     /* (a resend of a seq done: acted on once) */
        u32 fresh[LD_MAX_UNITS] = {0}, loaded[LD_MAX_UNITS] = {0};
        for (u32 g = 0; g < n_gen; g++) {
            fresh[g] = 1;
            for (u32 p = 0; p < g_parts[g]; p++)
                fresh[g] &= !d_holds(g_unit[g][p]);
        }
        memset(pend, 0, sizeof pend);
        kept_now = 0;
        lost_now = 0;
        memset(asked, 0, sizeof asked);
        for (u32 i = 0; i < m; i++) {
            u32 kind = w[4u + 2u * i] >> 24, s = w[4u + 2u * i] >> 16 & 0xFFu, x = w[4u + 2u * i] & 0xFFFFu;
            u32 at = w[5u + 2u * i];
            if (s == LOU_TAB_SLOT) {            /* stock's tables */
                CHECK(x == smp_lamps_units && kind != LOU_AREA_OP && !h_nocopy, "the tables' slot: op %u, unit %u", kind, x);
                if (kind == LOU_UNLOAD) {
                    CHECK(d_tab && !at, "the tables leave: live %d, place %u", d_tab, at);
                    d_tab = 0, n_tab_out++;
                } else {
                    CHECK(!d_tab && at == LOU_TAB_LO, "the tables' LOAD: live %d, at %#x", d_tab, at);
                    int clear = 1;
                    for (u32 t = 0; t < LOU_SLOTS; t++)
                        for (u32 r = 0; r <= LD_AREA_MAX; r++) {
                            u32 l2, n2, k2;
                            clear &= !(d_room(t, r, &l2, &n2, &k2) && l2 < LOU_TAB_HI && l2 + n2 > LOU_TAB_LO);
                        }
                    CHECK(clear, "the tables' LOAD over a lamp's room");
                    if (clear && rnd(1000u) >= p_dmaerr)
                        d_tab = 1, n_tab_back++;
                }
                continue;
            }
            if (kind == LOU_UNLOAD) {
                unloads = 1;
                CHECK(!at, "UNLOAD with a place word %#x", at);
                if (x < smp_lamps_units && lou_want[x]) {   /* a lamp a track plays: sent home */
                    CHECK(!d_tab && !lou_host_play && room0[x], "unit %u, wanted, asked to leave: live %d, plays %u", x, d_tab, lou_host_play);
                    n_home++;
                }
                CHECK(s < LOU_SLOTS && d_unit[s] == x + 1u, "UNLOAD slot %u unit %u: not what it holds", s, x);
                u32 g = genie_of(x), p = smp_lamps_umach[x] >> LOU_PART_SHIFT;
                later = 0;
                for (u32 q = p + 1u; g < n_gen && q < g_parts[g]; q++)
                    later |= d_holds(g_unit[g][q]);
                CHECK(!later || lou_want[x], "UNLOAD of part %u while a later one is held", p);   /* (home: all in one request) */
                if (s < LOU_SLOTS && d_unit[s] == x + 1u && !later && rnd(1000u) >= p_inuse)
                    d_unit[s] = 0, memset(d_ap[s], 0, sizeof d_ap[s]);
                else if (s < LOU_SLOTS)
                    kept_now |= 1u << s;
            } else if (kind == LOU_AREA_OP) {
                CHECK(s < LOU_SLOTS && x < LD_AREA_MAX && at, "AREA op: slot %u area %u at %#x", s, x, at);
                if (s < LOU_SLOTS && x < LD_AREA_MAX)
                    pend[s][x] = at;
            } else if (kind == LOU_LOAD) {
                u32 g = genie_of(x);
                if (g < n_gen)
                    loaded[g]++;
                last_resort(s, x, at, unloads || lost_now);
                lost_now += !d_load(s, x, at);
                if (x < LD_MAX_UNITS)
                    asked[x] = 1;
                if (s < LOU_SLOTS)
                    memset(pend[s], 0, sizeof pend[s]);
            } else
                CHECK(0, "an op of kind %u", kind);
        }
        for (u32 g = 0; g < n_gen; g++)
            CHECK(!fresh[g] || !loaded[g] || loaded[g] == g_parts[g], "genie %u (type %u): %u of its %u parts asked for", g,
                  g_type[g], loaded[g], g_parts[g]);
        seq_done = w[1];
    }
    u32 live = 0;
    for (u32 s = 0; s < LOU_SLOTS; s++)
        live |= (u32)(d_unit[s] != 0) << s;
    live |= (u32)(d_tab && !h_nocopy) << LOU_TAB_SLOT;
    u16 page[15] = {0};
    page[0] = (u16)(ST_SERVING | 1u << 8);
    u32 words[7] = {seq_done, 0, 0, 0, 0, live, 0};
    for (u32 k = 0; k < 7u; k++)
        page[1 + 2 * k] = (u16)words[k], page[2 + 2 * k] = (u16)(words[k] >> 16);
    lou_in(page);
}

static u8 map_[1u << 17];
static unsigned long n_pct, n_pct_shared;
static void pool_figure(void)                   /* lou_pool_pct against the DSP model's rooms, word by word */
{
    u32 used = 0, room = 0, sum = 0;
    for (u32 k = 0; k < LOU_BLOCKS; k++) {
        u32 nw = (blk[k][1] - blk[k][0]) / 4u;
        memset(map_, 0, nw);
        for (u32 s = 0; s < LOU_SLOTS; s++)
            for (u32 i = 0; i <= LD_AREA_MAX; i++) {
                u32 lo, n, key;
                if (!d_room(s, i, &lo, &n, &key) || lo < blk[k][0] || lo >= blk[k][1])
                    continue;
                sum += n;
                memset(map_ + (lo - blk[k][0]) / 4u, 1, n / 4u);
            }
        for (u32 w = 0; w < nw; w++)
            used += 4u * map_[w];
        room += 4u * nw;
    }
    if (!h_nocopy) {                            /* (the tables' room: the pool's too) */
        u32 nw = TAB_BYTES / 4u;
        memset(map_, 0, nw);
        for (u32 s = 0; s < LOU_SLOTS; s++)
            for (u32 i = 0; i <= LD_AREA_MAX; i++) {
                u32 lo, n, key;
                if (!d_room(s, i, &lo, &n, &key) || lo < LOU_TAB_LO || lo >= LOU_TAB_HI)
                    continue;
                sum += n, n_in_tab++;
                memset(map_ + (lo - LOU_TAB_LO) / 4u, 1, n / 4u);
            }
        for (u32 w = 0; w < nw; w++)
            used += 4u * map_[w];
        room += 4u * nw;
    }
    CHECK(lou_tab_away() == (d_tab ? 0u : TAB_BYTES), "the meter: %u B of the tables' away, live %d", lou_tab_away(), d_tab);
    int want = (int)((100ull * used + room - 1u) / room), got = lou_pool_pct();
    CHECK(pool_used() == used && got == want, "the meter: %u B, %d %%: the DSP holds %u B, %d %%", pool_used(), got, used, want);
    u32 l1 = 0;                                 /* (2026-12-17) the whole memory's figure: the L2 pool's and L1's pool's */
    for (u32 k = 0; k < LOU_L1_BLOCKS; k++) {
        u32 nw = (l1_blk[k][1] - l1_blk[k][0]) / 4u;
        memset(map_, 0, nw);
        for (u32 s = 0; s < LOU_SLOTS; s++)
            for (u32 i = 1; i <= LD_AREA_MAX; i++) {
                u32 lo, n, key;
                if (!d_room(s, i, &lo, &n, &key) || lo < l1_blk[k][0] || lo >= l1_blk[k][1])
                    continue;
                memset(map_ + (lo - l1_blk[k][0]) / 4u, 1, n / 4u);
            }
        for (u32 w = 0; w < nw; w++)
            l1 += 4u * map_[w];
    }
    CHECK(lou_fast_bytes() == used + l1, "the meter's fast bytes: %u, the DSP holds %u + %u in L1", lou_fast_bytes(), used, l1);
    CHECK(got >= 0 && got <= 100, "the meter: %d %%", got);
    n_pct++, n_pct_shared += sum != used;
}

static void agree(void)                         /* lou.c holds what the DSP holds, a genie's parts a prefix */
{
    if (lou_req_n)
        return;
    for (u32 s = 0; s < LOU_SLOTS; s++) {
        CHECK(s_unit[s] == d_unit[s], "slot %u: lou.c holds %u, the DSP %u", s, s_unit[s], d_unit[s]);
        if (s_unit[s] && s_unit[s] == d_unit[s]) {
            CHECK(s_place[s] == d_place[s], "slot %u: place %#x, the DSP's %#x", s, s_place[s], d_place[s]);
            for (u32 j = 0; j < LD_AREA_MAX; j++)
                CHECK(s_ap[s][j] == d_ap[s][j], "slot %u area %u: %#x, the DSP's %#x", s, j, s_ap[s][j], d_ap[s][j]);
        }
    }
    if (!(smp_periods & 15u) && plan_at == last_at)   /* (right after a plan: the room it counted is the room now) */
        pool_figure();
    for (u32 s = 0; s < LOU_SLOTS && d_tab; s++)
        for (u32 i = 0; i <= LD_AREA_MAX; i++) {
            u32 lo, n, key;
            CHECK(!d_room(s, i, &lo, &n, &key) || lo >= LOU_TAB_HI || lo + n <= LOU_TAB_LO, "slot %u's room %u in the tables', LIVE", s, i);
        }
    for (u32 g = 0; g < n_gen; g++)
        for (u32 p = 1; p < g_parts[g]; p++)
            CHECK(!d_holds(g_unit[g][p]) || d_holds(g_unit[g][p - 1u]), "genie %u: part %u held without part %u", g, p,
                  p - 1u);
}

/* the box names a machine only while the plan refuses it: never one no track is on any more, neither when it is said (it may
 * have waited behind a stock dialog) nor for the rest of its time (2026-12-19, the DN2: MACHINE SEL's cursor rested on FASCIA,
 * LIVE SELECT put it on the track, and POOL FULL: FASCIA stood over the next machine, which was LIVE) */
static unsigned long n_named, n_taken_down;
static void box_true(u32 said_before)
{
    unsigned ty;
    if (!box_up || (int)(smp_periods - box_until) >= 0 || sscanf(msg_last, "POOL FULL: G%u", &ty) != 1)
        return;
    n_named += msgs != said_before;
    CHECK(lou_type_refused((int)ty), "period %u: the box says %s, %s: no track is refused it", smp_periods, msg_last,
          msgs != said_before ? "just said" : "still up");
}

static void run(u32 periods)                     /* the UI passes: lou_poll's plan, the DSP's answer at once */
{
    for (u32 k = 0; k < periods; k++) {
        u32 said = msgs;
        u32 up = box_up;
        smp_periods += 1u;
        lou_poll(h_dialog);
        CHECK(!h_dialog || msgs == said, "period %u: said under a dialog", smp_periods);
        n_taken_down += up && !box_up;
        box_true(said);
        serve();
        agree();
    }
}

static void reset_all(void)
{
    d_tab = 1, lou_live = 1u << LOU_TAB_SLOT, lou_tab_seen = 0, tab_wait = tab_went = 0;
    if (h_nocopy)
        lou_live = 0;
    memset(d_unit, 0, sizeof d_unit), memset(d_ap, 0, sizeof d_ap);
    memset(s_unit, 0, sizeof s_unit), memset(s_ap, 0, sizeof s_ap), memset(q_unit, 0, sizeof q_unit);
    memset(q_ap, 0, sizeof q_ap), memset(s_wait, 0, sizeof s_wait);
    lou_req_n = 0, lou_new = 0, lou_left = 0, lou_st = ST_SERVING, seq_done = 0, lou_done = 0;
    memset(lou_said, 0, sizeof lou_said);
    sig_epoch++;                                 /* (the pool's state set from outside: as an answer would) */
    for (int t = 0; t < 16; t++)
        lou_host_type[t] = 0;
}

static int empty(void)
{
    for (u32 s = 0; s < LOU_SLOTS; s++)
        if (d_unit[s] || s_unit[s])
            return 0;
    return d_tab;                                /* (and stock's tables are back) */
}

/* every genie alone in an empty pool: placed (or, with an area too large for any pool, refused and said) */
static void alone(void)
{
    p_inuse = 0, p_dmaerr = 0;
    for (u32 g = 0; g < n_gen; g++) {
        reset_all();
        u32 said = msgs;
        lou_host_type[rnd(16u)] = (signed char)g_type[g];
        run(64);
        int all = 1;
        for (u32 p = 0; p < g_parts[g]; p++)
            all &= d_holds(g_unit[g][p]);
        char want[24];
        snprintf(want, sizeof want, "POOL FULL: G%02u", g_type[g]);
        if (g_big[g])
            CHECK(!all && msgs > said && BIT(lou_full, g_unit[g][0]) && !strcmp(msg_last, want),
                  "genie %u: too large, yet placed or not said by name (%s)", g, msg_last);
        else if (!all)                          /* not placed alone: refused (POOL FULL), never left waiting */
            CHECK(BIT(lou_full, g_unit[g][0]) && msgs > said, "genie %u: not placed alone and not refused", g);
        CHECK(lou_type_refused(g_type[g]) == !all, "genie %u: its page says %s", g, all ? "NOT LOADED, yet it is LIVE" : "nothing, yet it is refused");
        CHECK(!lou_unit_noslot(g_unit[g][0]), "genie %u alone in an empty pool: refused for want of a slot", g);
        if (g_big[g]) {                         /* the cursor on its way: nothing said; gone on before it rested: never said */
            reset_all();
            said = msgs;
            h_moving = 1;
            lou_host_type[0] = (signed char)g_type[g];
            run(64);
            CHECK(msgs == said, "genie %u: said while the cursor is on its way", g);
            lou_host_type[0] = 0;
            run(64);
            h_moving = 0;
            run(64);
            CHECK(msgs == said, "genie %u: passed over, and said after the cursor rested elsewhere", g);
            lou_host_type[0] = (signed char)g_type[g];
            run(64);
            CHECK(msgs == said + 1u && box_up, "genie %u: rested on, and not said once (%u)", g, msgs - said);
        }
        if (g_big[g]) {                         /* MACHINE SEL's cursor off a row: only the box about that machine goes */
            lou_note_off((int)g_type[g] + 1), lou_note_off(-1);
            CHECK(box_up, "genie %u: the cursor left another machine's row, and its box went", g);
            lou_note_off((int)g_type[g]);
            CHECK(!box_up, "genie %u: the cursor left its row, and its box stayed", g);
        }
        CHECK(!lou_type_refused(-1) && !lou_type_refused(0), "a stock machine's page says NOT LOADED");
        {                                       /* (ins.c) the same unit as insert genie 5's: refused by its own key, no other's */
            u32 k = g_unit[g][0], was = u_key[k], is = BIT(lou_full, k) != 0;
            u_key[k] = LOU_INS_KEY + 5u;
            CHECK(lou_ins_refused(5) == (int)is && !lou_ins_refused(6) && !lou_ins_refused(0), "genie %u as an insert: FULL says %d", g, (int)is);
            u_key[k] = was;
        }
        for (u32 t = 0; t < 16; t++)
            lou_host_type[t] = 0;
        run(64);
        CHECK(!lou_type_refused(g_type[g]), "genie %u: on no track, and still NOT LOADED", g);
    }
}

/* a machine only a sound lock plays is held or refused as a track's is, never left out in silence */
static unsigned long n_locked;
static void locks_held(void)
{
    if (lou_req_n || lou_host_pv >= 0 || !(rnd(4u) == 0))
        return;
    u32 i0 = p_inuse, e0 = p_dmaerr;
    p_inuse = p_dmaerr = 0;
    run(3400u);                                 /* (past every refused UNLOAD's wait) */
    for (u32 g = 0; g < n_gen; g++) {
        if (!(h_lock[g_type[g] >> 5] >> (g_type[g] & 31u) & 1u))
            continue;
        int all = 1;
        for (u32 p = 0; p < g_parts[g]; p++)
            all &= d_holds(g_unit[g][p]);
        n_locked += all != 0;
        CHECK(all || lou_type_refused((int)g_type[g]), "genie %u: a sound lock plays it, neither held nor refused", g);
    }
    p_inuse = i0, p_dmaerr = e0;
}

/* the tables' room once everything settled (no error, no lamp sounding, the sequencer stopped): LIVE when nothing is there; no
 * lamp refused that fits there; and while it is lent, not every lamp there would fit in the other blocks (a lamp of code alone,
 * the only one there, is checked against the DSP's rooms) */
static unsigned long n_tab_checked;
static void tab_settled(void)
{
    if (lou_req_n || rnd(4u))
        return;
    u32 i0 = p_inuse, e0 = p_dmaerr, p0 = lou_host_play;
    p_inuse = p_dmaerr = lou_host_play = 0;
    run(2u * KEEP_MAX + 400u);
    int there = 0, refused = 0;
    u32 one = 0;
    for (u32 s = 0; s < LOU_SLOTS; s++)
        for (u32 i = 0; i <= LD_AREA_MAX; i++) {
            u32 lo, n, key;
            if (d_room(s, i, &lo, &n, &key) && in_room(lo))
                there++, one = d_unit[s];
        }
    for (u32 i = 0; i < MW; i++)
        refused |= lou_full[i] != 0;
    CHECK(d_tab || there, "nothing in the tables' room, and they are out");
    CHECK(!h_nocopy || !there, "the copy failed at power-on, and a lamp is in the tables' room");
    if (there == 1 && g_parts[genie_of(one - 1u)] == 1u && !smp_lamps_uarea[one - 1u][0] && smp_lamps_umach[one - 1u] >= LOU_MACH_ID) {
        CHECK(!d_room_for(blk, LOU_BLOCKS, span(one - 1u), LOU_PLACE_ALIGN, 0), "unit %u alone in the tables' room, and a block has room", one - 1u);
        n_stay++;
    }
    for (u32 k = 0; k < units_n() && refused && d_tab && !h_nocopy; k++)
        if (BIT(lou_full, k) && g_parts[genie_of(k)] == 1u && !smp_lamps_uarea[k][0])   /* (code alone: its room is plain) */
            CHECK(span(k) > TAB_BYTES, "unit %u refused, and it fits in the tables' room", k);
    n_tab_checked++;
    p_inuse = i0, p_dmaerr = e0, lou_host_play = p0;
}

/* the room lent and given back, step by step, on a library of three genies of one part that fill the pool's blocks and the
 * tables' room */
static void tab_cases(void)
{
    u32 big = LOU_BLOCKS, small = 0;
    n_gen = n_d3 = smp_lamps_units = LOU_BLOCKS + 1u;
    for (u32 g = 0; g < n_gen; g++) {            /* each fills a block; the last one fits where the first one was */
        u32 n = blk[g < LOU_BLOCKS ? g : 0u][1] - blk[g < LOU_BLOCKS ? g : 0u][0];
        g_type[g] = 32u + g, g_parts[g] = 1, g_unit[g][0] = g, g_big[g] = 0;
        smp_lamps_umach[g] = LOU_MACH_ID + 32u + g, smp_lamps_ucode[g] = n / 4u;
        memset(smp_lamps_uarea[g], 0, sizeof smp_lamps_uarea[g]), memset(smp_lamps_ukey[g], 0, sizeof smp_lamps_ukey[g]);
        memset(d3[g], 0, D3_HDR);
        d3[g][4] = 3u, d3[g][5] = (u8)(32u + g), d3[g][8] = 'G', d3[g][9] = '3', d3[g][10] = (u8)('2' + g);
    }
    smp_lamps_gen += 2u;
    p_inuse = p_dmaerr = 0, h_dialog = 0, lou_host_pv = -1, lou_host_play = 1;
    memset(h_lock, 0, sizeof h_lock), slk_gen++;
#define FULL_(g) lou_type_refused((int)g_type[g])
    reset_all();
    run(64);
    CHECK(d_tab, "nothing wanted: the tables are out");
    u32 said = msgs, out = (u32)n_tab_out;
    lou_host_type[8] = 1, lou_host_type[9] = 3;  /* (WAVETONE and SWARMER on tracks: they play on from the copy) */
    for (u32 g = 0; g < big; g++)
        lou_host_type[g] = (signed char)g_type[g];
    run(2000);
    CHECK(d_tab && n_tab_out == out, "the pool's blocks hold every lamp: the room was lent");
    lou_host_type[big] = (signed char)g_type[big];
    run(64);
    CHECK(!d_tab && d_holds(big) && msgs == said && n_tab_out == out + 1u, "the lamp with no other room: not there, or a notice");
    lou_host_type[small] = 0;                    /* a block is free again, the sequencer runs: the lamp stays where it is */
    run(3000);
    CHECK(!d_tab && d_holds(big), "the lamp moved while the sequencer runs");
    p_inuse = 1000u, lou_host_play = 0;          /* stopped, the lamp still sounds: the DSP refuses, asked less and less often */
    u32 h0 = (u32)n_home;
    run(3000);
    CHECK(!d_tab && d_holds(big) && n_home > h0 && n_home - h0 < 12u, "a sounding lamp: asked %lu times", n_home - h0);
    p_inuse = 0;
    run(2u * KEEP_MAX);                          /* silent: it goes home, and the tables come back */
    CHECK(d_tab && d_holds(big) && msgs == said, "the lamp is not home: live %d, held %d", d_tab, d_holds(big));
    lou_host_type[small] = (signed char)g_type[small];
    run(64);
    CHECK(!d_tab && d_holds(small) && d_holds(big), "the first one again: no room");
    lou_host_type[small] = 0;                    /* off its track: nobody is there, the tables come back while it plays */
    lou_host_play = 1;
    run(64);
    CHECK(d_tab && d_holds(big), "the lamp gone: the tables are out");
    h_nocopy = 1;                                /* a boot whose copy failed */
    reset_all();
    for (u32 g = 0; g < n_gen; g++)
        lou_host_type[g] = (signed char)g_type[g];
    run(300);
    CHECK(d_tab && !d_holds(big) && FULL_(big), "the copy failed, and a lamp is in the tables' room");
    h_nocopy = 0;
    reset_all();
}

/* the real library and one project (test_lou_song.py writes the file: the units, then the 16 tracks' types): which machines
 * are refused without the tables' room (argument "copy-failed": as before it) and with it. Prints "refused T..." and the room left */
static int song(const char *path, int nocopy)
{
    FILE *f = fopen(path, "r");
    u32 n = 0;
    int type, ok = f && fscanf(f, "%u", &n) == 1 && n <= LD_MAX_UNITS;
    smp_lamps_units = n;
    for (u32 k = 0; ok && k < n; k++) {
        ok = fscanf(f, "%u %u", &smp_lamps_umach[k], &smp_lamps_ucode[k]) == 2;
        for (u32 j = 0; ok && j < LD_AREA_MAX; j++)
            ok = fscanf(f, "%u %hu", &smp_lamps_uarea[k][j], &smp_lamps_ukey[k][j]) == 2;
    }
    h_nocopy = nocopy;
    smp_lamps_gen += 2u;
    reset_all();
    run(64);                                     /* (power-on, nothing wanted yet) */
    for (int t = 0; ok && t < 16; t++)
        if ((ok = fscanf(f, "%d", &type) == 1))
            lou_host_type[t] = (signed char)type;
    if (f)
        fclose(f);
    if (!ok)
        return printf("the file does not read\n"), 2;
    run(2000);
    printf("refused");
    for (int t = 0; t < 16; t++)
        if (lou_type_refused(lou_host_type[t]))
            printf(" %d", lou_host_type[t]);
    u32 room = tab_room(), big = 0;
    for (u32 k = 0; k < LOU_BLOCKS; k++)
        room += blk[k][1] - blk[k][0];
    tab_use = 1;
    for (u32 b = LOU_PLACE_ALIGN; first_fit(b, 0, 0); b += LOU_PLACE_ALIGN)
        big = b;
    printf("\nrequests %u tables %s used %u of %u largest-free %u held %d checks-failed %lu\n", lou_reqs, d_tab ? "in" : "out", pool_used(), room, big,
           __builtin_popcount(lou_live & ~(1u << LOU_TAB_SLOT)), fails);
    for (u32 s = 0; s < LOU_SLOTS; s++)
        if (d_unit[s])
            printf("slot %u unit %u type %u at %#x + %u\n", s, d_unit[s] - 1u, smp_lamps_umach[d_unit[s] - 1u] & 0x7Fu, d_place[s], span(d_unit[s] - 1u));
    return fails != 0;
}

/* (2026-12-29, the DN2: 31 slots LIVE, a 32nd genie silent) small genies fill every lamp slot: fifteen of two parts on
 * T1..T15, one of a part only a sound lock plays; then a one-part genie on T16 finds no slot. Refused and said (POOL FULL,
 * lou_unit_state 3), never left out in silence; with the lock gone (a slot free) it loads. Prints what it saw */
static void tiny_unit(u32 u, u32 type, u32 part)
{
    smp_lamps_umach[u] = (LOU_MACH_ID + type) | part << LOU_PART_SHIFT;
    smp_lamps_ucode[u] = 64u;
    for (u32 j = 0; j < LD_AREA_MAX; j++)
        smp_lamps_uarea[u][j] = 0, smp_lamps_ukey[u][j] = 0;
}

static int slots(void)
{
    u32 u = 0;
    n_gen = 0;
    for (u32 g = 0; g < 18u; g++) {             /* types 32..46 two parts; 47 (the lock's), 48 (T16's), 49 (T1's next) one */
        u32 np = g < 15u ? 2u : 1u, type = 32u + g;
        g_type[g] = type, g_parts[g] = np, g_big[g] = 0;
        u8 *d = d3[g];
        memset(d, 0, D3_HDR);
        d[4] = 3u, d[5] = (u8)type, d[8] = 'G', d[9] = (u8)('0' + type / 10u), d[10] = (u8)('0' + type % 10u);
        for (u32 p = 0; p < np; p++)
            g_unit[g][p] = u, tiny_unit(u++, type, p);
        n_gen++;
    }
    smp_lamps_units = u, n_d3 = n_gen;
    smp_lamps_gen += 2u;
    p_inuse = 0, p_dmaerr = 0;
    reset_all();
    run(64);
    for (u32 t = 0; t < 15u; t++)
        lou_host_type[t] = (signed char)g_type[t];
    memset(h_lock, 0, sizeof h_lock), slk_gen++;
    h_lock[g_type[15] >> 5] |= 1u << (g_type[15] & 31u);
    run(2000);
    u32 held = (u32)__builtin_popcount(lou_live & ~(1u << LOU_TAB_SLOT)), k = g_unit[16][0], said = msgs;
    printf("full: %u slots LIVE of %u\n", held, LOU_LAMP_SLOTS);
    CHECK(held == LOU_LAMP_SLOTS, "the fifteen and the lock's genie: %u slots LIVE, not every lamp slot", held);
    lou_host_type[15] = (signed char)g_type[16];
    run(2000);
    printf("T16: held %d state %u full %d noslot %u page-refused %d said %u (%s) no-slot plans %u\n", d_holds(k),
           lou_unit_state(k), BIT(lou_full, k) != 0, lou_unit_noslot(k), lou_type_refused((int)g_type[16]), msgs - said,
           msg_last, lou_noslots);
    CHECK(!d_holds(k) && lou_unit_state(k) == 3u && lou_type_refused((int)g_type[16]), "T16's genie: no slot, and not refused");
    CHECK(lou_unit_noslot(k) && lou_noslots >= 1u, "T16's genie: refused, not for want of a slot");
    for (u32 j = 0; j < smp_lamps_units; j++)
        CHECK(j == k || !lou_unit_noslot(j), "unit %u: no slot, yet it is held", j);
    CHECK(msgs > said && !strcmp(msg_last, "POOL FULL: G48"), "T16's genie: refused and not said by name (%s)", msg_last);
    memset(h_lock, 0, sizeof h_lock), slk_gen++;    /* the control: the lock's genie goes, its slot is free */
    run(4u * KEEP_MAX);
    printf("lock gone: T16 held %d state %u full %d\n", d_holds(k), lou_unit_state(k), BIT(lou_full, k) != 0);
    CHECK(d_holds(k) && lou_unit_state(k) == 2u && !lou_type_refused((int)g_type[16]), "a slot free: T16's genie still out");
    u32 h = (u32)__builtin_popcount(lou_live & ~(1u << LOU_TAB_SLOT)), k2 = g_unit[17][0], said2 = msgs, plans = lou_noslots;
    lou_host_type[0] = (signed char)g_type[17];    /* every slot held again: T1 from its two-part genie to a one-part one */
    run(2000);
    printf("T1 switched at %u slots: held %d state %u said %u (%s) no-slot plans %u\n", h, d_holds(k2), lou_unit_state(k2),
           msgs - said2, msgs - said2 ? msg_last : "-", lou_noslots - plans);
    CHECK(h == LOU_LAMP_SLOTS && d_holds(k2) && msgs == said2 && lou_noslots == plans,
          "a genie in place of one leaving its slots: not placed, or POOL FULL said while it waited for them");
    printf("checks %lu fails %lu\n", checks, fails);
    return fails != 0;
}

/* (2026-12-29) a DN2 project on the real library: the units as song's, the 16 tracks' types, their first insert slots, then
 * changes "TRACK TYPE" each followed by 2,000 UI passes. After the start and each change prints every wanted unit's state */
static void project_state(const char *when)
{
    printf("%s: LIVE %#x, %u slots, said %u (%s)\n", when, lou_live, __builtin_popcount(lou_live & ~(1u << LOU_TAB_SLOT)), msgs,
           msgs ? msg_last : "-");
    for (u32 k = 0; k < units_n(); k++)
        if (lou_want[k])
            printf("  unit %u key %#x part %u track %u state %u full %d\n", k, u_key[k], u_part[k], lou_want[k],
                   lou_unit_state(k), BIT(lou_full, k) != 0);
}

static int project(const char *path)
{
    FILE *f = fopen(path, "r");
    u32 n = 0;
    int type, ins, ok = f && fscanf(f, "%u", &n) == 1 && n <= LD_MAX_UNITS;
    smp_lamps_units = n;
    for (u32 k = 0; ok && k < n; k++) {
        ok = fscanf(f, "%u %u", &smp_lamps_umach[k], &smp_lamps_ucode[k]) == 2;
        for (u32 j = 0; ok && j < LD_AREA_MAX; j++)
            ok = fscanf(f, "%u %hu", &smp_lamps_uarea[k][j], &smp_lamps_ukey[k][j]) == 2;
    }
    n_gen = 0;                                   /* (the DSP model's genies: the units of one genie word, by part) */
    for (u32 k = 0; ok && k < n; k++) {
        u32 w = smp_lamps_umach[k] & ~(0xFFu << LOU_PART_SHIFT), p = smp_lamps_umach[k] >> LOU_PART_SHIFT, g = 0;
        while (g < n_gen && (smp_lamps_umach[g_unit[g][0]] & ~(0xFFu << LOU_PART_SHIFT)) != w)
            g++;
        if (g == n_gen)
            g_type[n_gen] = w & 0x7Fu, g_parts[n_gen] = 0, g_big[n_gen++] = 0;
        ok = p < LOU_PARTS_MAX;
        if (ok) {
            g_unit[g][p] = k;
            g_parts[g] = p + 1u > g_parts[g] ? p + 1u : g_parts[g];
        }
    }
    smp_lamps_gen += 2u;
    reset_all();
    run(64);
    for (int t = 0; ok && t < 16; t++)
        if ((ok = fscanf(f, "%d", &type) == 1))
            lou_host_type[t] = (signed char)type;
    for (int t = 0; ok && t < 16; t++)
        if ((ok = fscanf(f, "%d", &ins) == 1))
            ins_sel[t][0] = (u8)ins;
    if (!ok)
        return printf("the file does not read\n"), 2;
    run(2000);
    project_state("start");
    while (fscanf(f, "%d %d", &ins, &type) == 2 && ins >= 0 && ins < 16) {
        char when[32];
        lou_host_type[ins] = (signed char)type;
        run(2000);
        snprintf(when, sizeof when, "T%d to %d", ins + 1, type);
        project_state(when);
    }
    fclose(f);
    return fails != 0;
}

extern u32 lou_pv_wants;

/* (2026-12-28) every path test_lou_c asserts was met at least once: the meter's figure with a shared area, the preview,
 * POOL FULL's name and its taking down, a sound lock, the tables' room, plan on change. A seed meets the rarest of them
 * (ab, seed 7: a shared area in L2) at its own pace, so a run goes past its STEPS until each was met, 4 x STEPS at most */
static int covered(void)
{
    return n_pct && n_pct_shared && lou_pv_wants && n_named && n_taken_down && n_locked && n_tab_out && n_tab_back
        && n_home && n_stay && n_in_tab && n_last && n_tab_checked && n_skips;
}

static int more(unsigned long done, unsigned long steps)
{
    return done < steps || (!covered() && done < 4ul * steps);
}

int main(int argc, char **argv)
{
    if (argc == 4 && !strcmp(argv[1], "song"))
        return song(argv[2], !strcmp(argv[3], "copy-failed"));
    if (argc == 3 && !strcmp(argv[1], "project"))
        return project(argv[2]);
    if (argc == 2 && !strcmp(argv[1], "slots"))
        return slots();
    unsigned seed = argc > 1 ? (unsigned)atoi(argv[1]) : 1u;
    unsigned long steps = argc > 2 ? strtoul(argv[2], 0, 10) : 300000ul, done = 0;
    srand(seed);
    u32 libs = 0;
    tab_cases();
    while (more(done, steps)) {
        make_library();
        if (!n_gen)
            continue;
        libs++;
        h_nocopy = !rnd(8u);                     /* (a boot whose copy of the tables failed) */
        reset_all();
        p_inuse = rnd(3u) ? 50u : 300u, p_dmaerr = rnd(3u) ? 0u : 20u;
        for (u32 k = 0; k < 2000u && more(done, steps); k++, done++) {
            u32 nt = 1u + rnd(3u);
            for (u32 i = 0; i < nt; i++)
                lou_host_type[rnd(16u)] = rnd(4u) ? (signed char)g_type[rnd(n_gen)] : (signed char)rnd(12u);
            if (!rnd(4u))                        /* the preset list's preview: a genie's type, none, or a stock one */
                lou_host_pv = rnd(3u) ? (int)g_type[rnd(n_gen)] : (rnd(2u) ? -1 : (int)rnd(4u));
            if (!rnd(8u)) {                      /* the patterns' sound locks: one machine, two, or none */
                memset(h_lock, 0, sizeof h_lock), slk_gen++;
                for (u32 i = rnd(3u); i; i--) {
                    u32 ty = g_type[rnd(n_gen)];
                    h_lock[ty >> 5] |= 1u << (ty & 31u);
                }
            }
            if (!rnd(6u))
                lou_host_play = rnd(3u);
            locks_held();
            tab_settled();
            h_dialog = !rnd(6u);                 /* (a stock dialog over some of them: POOL FULL waits) */
            run(LOU_EVERY * (1u + rnd(4u)));
        }
        h_dialog = 0;
        p_inuse = 0, p_dmaerr = 0;               /* no track on a genie, no voice sounding: everything given back */
        lou_host_pv = -1;                        /* (the preset list closed) */
        memset(h_lock, 0, sizeof h_lock), slk_gen++;
        for (int t = 0; t < 16; t++)
            lou_host_type[t] = 0;
        run(4000u);
        CHECK(empty(), "library %u: the pool did not empty", libs);
        alone();
    }
    printf("libraries %u switches %lu refused-over %lu preview-wants %u figures %lu shared %lu skips %lu skip-bad %lu named %lu taken-down %lu locked %lu tab-out %lu tab-back %lu home %lu stay %lu in-tab %lu last %lu tab-checked %lu checks %lu fails %lu\n",
           libs, done, n_over, (unsigned)lou_pv_wants, n_pct, n_pct_shared, n_skips, n_skip_bad, n_named, n_taken_down, n_locked,
           n_tab_out, n_tab_back, n_home, n_stay, n_in_tab, n_last, n_tab_checked,
           checks, fails);
    return fails != 0;
}
