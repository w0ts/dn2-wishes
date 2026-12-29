/* The LAMPS page (issue 10; the User, 2026-12-28: "Could be on cpu meter plus left arrow ?"): the system meter's page to
 * the left. LEFT on the meter shows it, RIGHT goes back (meter.c mtr_key; READY stays RIGHT of the meter). For each genie
 * the project wants now (lou.c lou_want: its tracks' machines, inserts, FX swaps and filters, the sends' types), and each
 * one still in the pool, what load on use did with it:
 *
 *     LAMPS 28%  3 IN  1 NO            the pool's share in use (the meter's LAMPS row), genies in, genies not in
 *     T3  FASCIA  NO 13 x12     103K   the track (the first that wants it), its name, what happened, its room
 *     T1  JUNO    IN S0          36K   (IN: its slot; NO: the DSP refused its LOAD, the reason's number, how many
 *     T1  CHOR    IN S2           2K    times in a row; POOL FULL: the plan found no room; NO SLOT: every lamp
 *                                       slot is held (no LOAD sent: wr_ld's REFUSED stays 0); LOADING; NO ANSWER: the
 *     13 COPY DOES NOT SUM             request went again, the DSP did not answer in 1 s; NOT IN: wanted, not asked)
 *
 * The last line names, in words, the reason of the first row the DSP refused (dnfw.waverider.lou WHY_TEXT, shortened).
 * Refused first, POOL FULL, NO SLOT, loading, not in, then in: the rows that do not fit end in "+N MORE".
 * While the DSP's loader does not serve, the first line says so (its ST: the library refused, its code not summed).
 *
 * The record: lou.c answered calls lp_answer with each answer (its request, LIVE, REFUSED, WHY): a refused LOAD's unit
 * keeps the reason (the DSP sends one, the first refused op's: a later one of another slot reads LP_LATER) and counts
 * its refusals in a row; a LOAD that goes LIVE clears both. All of it in the UI pass (lou_poll), never in an interrupt.
 * test/test_lamps_page_c.py compiles this file for the host (LP_HOST) and holds the record and the rows. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#ifdef LP_HOST                                  /* (test/test_lamps_page_c.py) */
#define LD_MAX_UNITS 192u
#define LOU_LOAD 1u
#define LOU_OPS_MAX 64u
#define LOU_SLOTS 32u
#else
#include "wr_gen.h"
#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573Cu)
#define FONT 0x44508ED8u                        /* the grid's label font (the numbers page's, READY's) */
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
#endif

#define LP_LATER 0xFFu                          /* refused after the first refused op of the request: no code of its own */
#define LP_ROWS 8u
#define LP_ST_SERVING 5u
#define LP_LOCKS_T 17u                          /* (lou.c LOCKS_T) wanted by a sound lock alone */
enum { LP_NO, LP_FULL, LP_NOSLOT, LP_LOADING, LP_NOANS, LP_NOTIN, LP_IN, LP_KINDS };

extern u32 lou_unit_state(u32 k);               /* lou.c: 2 LIVE, 1 being copied in, 3 POOL FULL, 0 not in the pool */
extern u32 lou_unit_noslot(u32 k);              /* ... 3 for want of a slot: every lamp slot held (2026-12-29) */
extern int lou_unit_slot(u32 k);
extern u32 lou_unit_room(u32 k);
extern const u8 *lou_unit_name(u32 k, u32 *n);
extern int lou_pool_pct(void);
extern u8 lou_want[];
extern u16 u_key[];
extern u32 lou_st, lou_resent, lou_req_n, smp_lamps_units;

u8 lp_why[LD_MAX_UNITS];                        /* unit k's last refusal: the DSP's code, LP_LATER, 0 none */
u8 lp_nos[LD_MAX_UNITS];                        /* ... its refusals in a row (up to 255) */
u32 lp_answers = 0, lp_polls = 0, lp_draws = 0; /* (the checks) */
u32 lp_n = 0, lp_more = 0;                      /* the rows shown, and those that did not fit */
u32 lp_row[LP_ROWS];                            /* unit k | kind << 8 | slot + 1 << 12 | why << 18 | owner << 26 */
u32 lp_head[4];                                 /* the pool's percent + 1 (0: not serving), genies in, not in, ST */
static u32 lp_cnt[LP_ROWS];                     /* each row's refusals in a row */
static u32 lp_was[3u * LP_ROWS + 6u];           /* what the last draw showed */

/* lou.c answered: REQ the request page (its op count at 2, its ops from 4, two words each: kind << 24 | slot << 16 |
 * unit, place), LIVE the slots held, REFUSED its ops refused (bit min(j, 31)), WHY the first one's op j | code << 8 */
void lp_answer(const u32 *req, u32 live, u32 refd, u32 why)
{
    u32 m = req[2] < LOU_OPS_MAX ? req[2] : LOU_OPS_MAX, j0 = why & 0xFFu, code = why >> 8 & 0xFFu, s0 = 0x100u;
    const u32 *at = &req[4];                    /* (walked: an index of 2 words is a scale of 8, a 68020 mode) */
    for (u32 j = 0; j < m; j++, at += 2)
        if (code && j == j0)
            s0 = at[0] >> 16 & 0xFFu;           /* (its slot: an AREA op's refusal is its LOAD's) */
    at = &req[4];
    for (u32 j = 0; j < m; j++, at += 2) {
        u32 w = at[0], k = w & 0xFFFFu, s = w >> 16 & 0xFFu;
        if (w >> 24 != LOU_LOAD || k >= LD_MAX_UNITS)
            continue;
        if (refd >> (j < 31u ? j : 31u) & 1u) {
            lp_why[k] = (u8)(s == s0 ? code : LP_LATER);
            if (lp_nos[k] < 255u)
                lp_nos[k]++;
        } else if (s < LOU_SLOTS && (live >> s & 1u)) {
            lp_why[k] = 0;
            lp_nos[k] = 0;
        }
    }
    lp_answers++;
}

/* unit K's row kind, or LP_KINDS when it is not shown (nothing wants it and no slot holds it) */
static u32 kind_of(u32 k)
{
    u32 st = lou_unit_state(k);
    if (st == 2u)
        return LP_IN;
    if (!lou_want[k])
        return LP_KINDS;
    if (st == 3u && lou_unit_noslot(k))
        return LP_NOSLOT;
    if (st == 3u)
        return LP_FULL;
    if (st == 1u)
        return lou_resent ? LP_NOANS : LP_LOADING;
    return lp_why[k] ? LP_NO : LP_NOTIN;
}

/* meter.c big_poll, a quarter second on while the page is up: the rows -> 1 when what is shown changed */
int lp_poll(void)
{
    u32 n = smp_lamps_units < LD_MAX_UNITS ? smp_lamps_units : LD_MAX_UNITS, in = 0, out = 0, shown = 0, all = 0;
    int pct = lou_pool_pct();
    for (u32 kind = 0; kind < LP_KINDS; kind++)
        for (u32 k = 0; k < n; k++) {
            if (kind_of(k) != kind)
                continue;
            all++;
            in += kind == LP_IN;
            out += kind != LP_IN;
            if (shown >= LP_ROWS)
                continue;
            int s = lou_unit_slot(k);
            u32 owner = lou_want[k] > LP_LOCKS_T ? LP_LOCKS_T : lou_want[k];
            lp_row[shown] = k | kind << 8 | (u32)(s + 1) << 12 | (u32)lp_why[k] << 18 | owner << 26;
            lp_cnt[shown] = lp_nos[k];
            shown++;
        }
    lp_n = shown;
    lp_more = all - shown;
    lp_head[0] = pct < 0 ? 0u : (u32)pct + 1u;
    lp_head[1] = in;
    lp_head[2] = out;
    lp_head[3] = lou_st;
    lp_polls++;
    u32 now[3u * LP_ROWS + 6u], o = 0;
    for (u32 i = 0; i < 4u; i++)
        now[o++] = lp_head[i];
    now[o++] = lp_n;
    now[o++] = lp_more;
    for (u32 i = 0; i < LP_ROWS; i++) {
        now[o++] = i < lp_n ? lp_row[i] : 0u;
        now[o++] = i < lp_n ? lp_cnt[i] : 0u;
        now[o++] = i < lp_n ? (lou_unit_room(lp_row[i] & 0xFFu) + 1023u) >> 10 : 0u;
    }
    int changed = 0;
    for (u32 i = 0; i < o; i++) {
        changed |= now[i] != lp_was[i];
        lp_was[i] = now[i];
    }
    return changed;
}

#ifndef LP_HOST
/* the DSP's reasons (dnfw.waverider.lou W_*, WHY_TEXT), 25 characters at most */
static const char *why_text(u32 code)
{
    static const char *const T[] = {"", "REQUEST DID NOT CHECK", "SLOT PAST 31", "UNKNOWN OP", "SLOT NOT FREE",
        "NO SUCH UNIT", "IN ANOTHER SLOT", "GENIE OF NO KNOWN TYPE", "PLACE NOT IN THE POOL", "PLACE OVERLAPS A SLOT",
        "DMA BUSY, NOT OURS", "DMA ERROR", "DMA TIMEOUT", "COPY DOES NOT SUM", "A RELOCATION FAILED",
        "PATCH OUTSIDE TABLES", "UNLOAD: NOT LIVE", "STILL IN USE", "AREA DOES NOT FIT"};
    if (code == LP_LATER)
        return "AFTER THE FIRST REFUSAL";
    return code < sizeof T / sizeof T[0] ? T[code] : "UNKNOWN REASON";
}

static void row_line(void *cv, int y, u32 r, u32 cnt)
{
    u32 k = r & 0xFFu, kind = r >> 8 & 15u, slot = r >> 12 & 63u, why = r >> 18 & 0xFFu, owner = r >> 26 & 31u, n = 0;
    const u8 *nm = lou_unit_name(k, &n);
    char name[8];
    u32 i = 0;
    for (; nm && i < n && i < 6u && nm[i] >= 0x20u && nm[i] < 0x7Fu; i++)
        name[i] = (char)nm[i];
    name[i] = 0;
    if (!i) {                                   /* (a filter genie, or no description: its key, as a number) */
        u32 key = u_key[k], o = 0;
        name[o++] = '#';
        for (u32 d = 10000u; d; d /= 10u)
            if (key >= d || d == 1u || o > 1u)
                name[o++] = (char)('0' + key / d % 10u);
        name[o] = 0;
    }
    if (owner == LP_LOCKS_T)
        TEXT(cv, FONT, 1, y, 0, "LK  %s", name);
    else if (owner)
        TEXT(cv, FONT, 1, y, 0, "T%d %s", (int)owner, name);
    else
        TEXT(cv, FONT, 1, y, 0, "--  %s", name);
    if (kind == LP_IN)
        TEXT(cv, FONT, 56, y, 0, "IN S%d", (int)slot - 1);
    else if (kind == LP_NO && why != LP_LATER)
        TEXT(cv, FONT, 56, y, 0, cnt > 1u ? "NO %d x%d" : "NO %d", (int)why, (int)cnt);
    else if (kind == LP_NO)
        TEXT(cv, FONT, 56, y, 0, cnt > 1u ? "NO x%d" : "NO", (int)cnt);
    else
        TEXT(cv, FONT, 56, y, 0, kind == LP_FULL ? "POOL FULL" : kind == LP_NOSLOT ? "NO SLOT" : kind == LP_LOADING ? "LOADING"
                                 : kind == LP_NOANS ? "NO ANSWER" : "NOT IN");
    TEXT(cv, FONT, 106, y, 0, "%dK", (int)((lou_unit_room(k) + 1023u) >> 10));
}

/* meter.c mtr_draw, the LAMPS page up: the box (rows 0..53) whole, as READY draws it */
void lamps_draw(void *canvas)
{
    cv_fill(canvas, 0, 0, 127, 53, 0);
    if (!lp_head[0])
        TEXT(canvas, FONT, 1, 47, 0, lp_head[3] == 6u ? "DSP LOADER: LIBRARY REFUSED" : lp_head[3] == 8u
             ? "DSP LOADER: CODE NOT SUMMED" : "DSP LOADER NOT SERVING (%d)", (int)lp_head[3]);
    else
        TEXT(canvas, FONT, 1, 47, 0, "LAMPS %d%%  %d IN  %d OUT", (int)lp_head[0] - 1, (int)lp_head[1], (int)lp_head[2]);
    int foot = lp_n && (lp_row[0] >> 8 & 15u) == LP_NO;
    u32 fit = foot ? 5u : 6u, rows = lp_n;
    if (lp_more || rows > fit)
        rows = rows > fit - 1u ? fit - 1u : rows;
    for (u32 i = 0; i < rows; i++)
        row_line(canvas, 40 - 7 * (int)i, lp_row[i], lp_cnt[i]);
    if (rows < lp_n + lp_more && lp_n)
        TEXT(canvas, FONT, 1, 40 - 7 * (int)rows, 0, "+%d MORE", (int)(lp_n + lp_more - rows));
    if (!lp_n && lp_head[0])
        TEXT(canvas, FONT, 1, 40, 0, "NO GENIE WANTED");
    if (foot) {
        u32 why = lp_row[0] >> 18 & 0xFFu;
        if (why == LP_LATER)
            TEXT(canvas, FONT, 1, 5, 0, "%s", why_text(why));
        else
            TEXT(canvas, FONT, 1, 5, 0, "%d %s", (int)why, why_text(why));
    }
    lp_draws++;
}
#endif
