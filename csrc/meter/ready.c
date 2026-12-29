/* The READY page (docs/design/ui/ready-page.md; 2.1.1, the User 2026-12-27: "going right we would have a "live"
 * readyness, with indications of what should be reduced to gain"): the system meter's second page. RIGHT on the meter
 * shows it, LEFT goes back (meter.c mtr_key). Will this project fit the DSP, whatever is played:
 *
 *     READY 13.5 / 16                  (or OVER 18.2 / 16)
 *     ##########################|....  a 3 px bar, 20 points wide, a tick at 16
 *     2.5 POINTS FREE                  (or UP TO 3 VOICES LEFT OUT)
 *     T3 FILTER 2 SVF > OFF      +3.4  the three changes that gain the most
 *
 * The sum (one voice point = LOAD_AVAIL / 16; dnfw.load.points, the points card's): the 16 dearest voices the project can
 * sound (each track up to its VOICES, DYN 16, the dearest first), plus what runs once (load_fx: our sends, the FDN8 /
 * XDLY FX inserts, FILTER 2's fixed part), over 16 points. A voice: its machine (the model's price, calibrated; a
 * machine priced by its type at most what the DN2's count allows, one of ours at least that: LOAD_AVAIL / MAX, MAX
 * MACHINE SEL's DN2 count), its filter, FX insert, a/b/c swaps and FILTER 2 (load.c load_parts), each times its
 * calibration (wr_gen.h READY_PCT_*, from dnfw.load.points.CALIB: ONE place for the card and this page). (2.2.0, the
 * DN2 run of 2026-12-28) Each item with a DN2 price (wr_gen.h ready_dn2_*: the machine, the FLTR filter, the insert, each
 * swap, FILTER 2, an FDN8 / XDLY FX insert) costs the higher of that and the model's x its calibration.
 * A gain: the same sum with one setting changed (FILTER 2 OFF, the FX insert OFF, the swaps back to stock's, an FDN8 /
 * XDLY FX insert OFF, a send back to stock's, a track's VOICES lowered: the most that fits, else half), in tenths of a
 * point as shown. Computed in the UI loop (meter.c big_poll, a quarter second on while the page is up), never in an
 * interrupt; the page redrawn whole only when a figure changed. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#include "wr_gen.h"

#define D
#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573Cu)
#define FONT 0x44508ED8u                                    /* the grid's label font (the numbers page's) */
#define KIT (*(volatile u32 *)0x800052A0u)
#define VC_UI ((u32 (*)(void))0x4018AC5Au)                  /* stock's VOICE SETUP (rec.c's) */
#define VC_PATTERN ((u32 (*)(u32))0x4003E41Au)
#define VC_OF ((u32 (*)(u32))0x40030AF8u)
#define VC_VOICES ((int (*)(u32, u32))0x40029054u)          /* 0 DYN, n locked */

extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
extern int load_parts(int t, u32 *p);
extern void load_items(int t, u8 *it);
extern u32 load_fx;
extern u8 ins_sel[16][2];
extern u8 f2_type[16];
extern u32 f2_on;
extern int rvt_state, dlt_state;
extern int fxp_chorus_type(void);
extern unsigned char msel_mstar[];
extern const char *ins_tname(int y);

enum { G_F2 = 1, G_INS, G_ABC, G_BUS, G_FDN8, G_XDLY, G_JUNO, G_VOICES };
#define GAIN(k, t, a, b, d) ((u32)(k) << 28 | (u32)(t) << 24 | (u32)(a) << 18 | (u32)(b) << 12 | (u32)(d))

/* the page as computed (the checks read it): [0] the sum in tenths of a point, [1] the voices left out over 16 points,
 * [2] the gains shown (0..3), [3..5] each gain: GAIN(kind, track, a, b, tenths), a and b the setting's (VOICES: from, to;
 * a bus insert: its type), [6] the sum, cycles, [7] the once-only part, cycles */
u32 rdy_st[8] D = {0};
static u32 rdy_was[8] D = {0};
u32 rdy_v[16] D = {0};                  /* (the checks) a voice of track t, calibrated cycles (0: none) */
u8 rdy_n[16] D = {0};                   /* ... its VOICES (DYN 16) */
u8 rdy_k[16] D = {0};                   /* ... load_parts's kind */
u16 rdy_p[16][5] D = {{0}};             /* ... its parts, the model's cycles */
u32 rdy_d[16][5] D = {{0}};             /* ... (2.2.0) its DN2 parts, cycles (dn2_parts; 0 none) */
u32 rdy_polls D = 0, rdy_draws D = 0;

static u32 pct(u32 c, u32 p)
{
    return c * p / 100u;
}

static u32 tenths(u32 c)                /* points x 10, rounded up (never READY by rounding) */
{
    if (c > 26000000u)
        c = 26000000u;
    return (c * 160u + LOAD_AVAIL - 1u) / LOAD_AVAIL;
}

/* the 16 dearest voices (track t: N[t] voices of V[t] cycles) plus ONCE, cycles; *LEFT (when given) the voices left out
 * over LOAD_AVAIL: the cheapest of those 16 first, until the excess is covered (dnfw.load.points.left_out) */
static u32 sum(const u32 *v, const u8 *n, u32 once, u32 *left)
{
    u8 rem[16], pk[16];
    u32 pv[16], tot = once;
    int np = 0, room = READY_VOICES;
    for (int t = 0; t < 16; t++)
        rem[t] = v[t] ? n[t] : 0;
    while (room > 0) {
        int b = -1;
        for (int t = 0; t < 16; t++)
            if (rem[t] && (b < 0 || v[t] > v[b]))
                b = t;
        if (b < 0)
            break;
        int k = rem[b] < room ? rem[b] : room;
        tot += (u32)k * v[b];
        room -= k;
        rem[b] = 0;
        pv[np] = v[b];
        pk[np++] = (u8)k;
    }
    if (left) {
        u32 x = 0, ex = tot > LOAD_AVAIL ? tot - LOAD_AVAIL : 0u;
        for (int i = np - 1; i >= 0 && ex; i--)
            for (int k = 0; k < pk[i] && ex; k++) {
                x++;
                ex = ex > pv[i] ? ex - pv[i] : 0u;
            }
        *left = x;
    }
    return tot;
}

/* (2.2.0, the DN2 run of 2026-12-28; dnfw.load.points.dn2_tables) track T's DN2 parts, cycles: its machine's, its FLTR
 * filter's, INSERT 1's, the swaps' (each swap the higher of the model's x CALIB and the DN2's, added) and FILTER 2's */
static int voice_ins(int y)
{
    return y > 0 && y < (int)(sizeof ready_dn2_ins / sizeof ready_dn2_ins[0]) && !(LOAD_BUS_MASK & (1u << y));
}

static void dn2_parts(int t, u32 *d)
{
    u8 it[7];
    load_items(t, it);
    int ty = (signed char)it[0];
    d[0] = ty >= 0 && ty < READY_DN2_TYPES ? ready_dn2_type[ty] : 0u;
    d[1] = it[1] < 16u ? ready_dn2_filter[it[1]] : 0u;
    d[2] = voice_ins(it[2]) ? ready_dn2_ins[it[2]] : 0u;
    d[3] = 0;
    for (int j = 3; j < 6; j++)
        if (voice_ins(it[j])) {
            u32 m = pct(load_ins[it[j]], READY_PCT_INSERT), x = ready_dn2_abc[it[j]];
            d[3] += m > x ? m : x;
        }
    d[4] = it[6] < sizeof ready_dn2_f2 / sizeof ready_dn2_f2[0] ? ready_dn2_f2[it[6]] : 0u;
}

static u32 part(u32 model, u32 pc, u32 dn2)    /* an item: the higher of the model's x CALIB and the DN2's */
{
    u32 m = pct(model, pc);
    return !model ? 0u : m > dn2 ? m : dn2;
}

/* a voice's cycles from its parts P (load_parts) and its DN2 parts D (dn2_parts) */
static u32 voice_of(const u32 *p, const u32 *d, int kind)
{
    int ty = (int)p[5];
    u32 m = pct(p[0], kind == 1 ? READY_PCT_TYPE : READY_PCT_MACHINE), n = ty >= 0 && ty <= 95 ? msel_mstar[ty] : 255u;
    u32 cap = LOAD_AVAIL / (n == 255u ? (u32)READY_UNKNOWN_N : n ? n : 16u);
    if (d[0] > m)
        m = d[0];
    if (kind == 1 ? m > cap : m < cap)
        m = cap;
    return m + part(p[1], READY_PCT_FILTER, d[1]) + part(p[2], READY_PCT_INSERT, d[2])
           + part(p[3], READY_PCT_INSERT, d[3]) + part(p[4], READY_PCT_F2, d[4]);
}

static int voices_of(u32 cfg, int t)
{
    int n = cfg ? VC_VOICES(cfg, (u32)t) : 0;
    return n > 0 && n < 16 ? n : 16;
}

static u32 best[3] D = {0};             /* (ready_poll's: the gains kept, the largest first) */

static void keep(u32 g)
{
    u32 d = g & 0xFFFu;
    if (!d)
        return;
    for (int i = 0; i < 3; i++)
        if (!best[i] || d > (best[i] & 0xFFFu)) {
            for (int j = 2; j > i; j--)
                best[j] = best[j - 1];
            best[i] = g;
            return;
        }
}

/* the tenths a change gains: track T's voice V2 and VOICES N2 (V2 0: unchanged), the once-only part ONCE2 */
static u32 gain(const u32 *v, const u8 *n, u32 once, u32 now, int t, u32 v2, int n2, u32 once2)
{
    u32 w[16];
    u8 m[16];
    for (int k = 0; k < 16; k++) {
        w[k] = v[k];
        m[k] = n[k];
    }
    if (t >= 0) {
        if (v2)
            w[t] = v2;
        m[t] = (u8)n2;
    }
    u32 after = tenths(sum(w, m, once2 == 0xFFFFFFFFu ? once : once2, 0)), d = now > after ? now - after : 0u;
    return d > 0xFFFu ? 0xFFFu : d;
}

static u32 bus_price(int y)             /* an FDN8 / XDLY FX insert, once: the higher of the model's x CALIB and the DN2's */
{
    u32 m = pct(load_bus[y], READY_PCT_ONCE), x = ready_dn2_bus[y];
    return m > x ? m : x;
}

static void track_gains(int t, const u32 *v, const u8 *n, u32 once, u32 now)
{
    u32 p[6], d[5];
    int kind = load_parts(t, p);
    for (int j = 0; j < 2; j++) {               /* an FDN8 / XDLY FX insert: once */
        int y = ins_sel[t][j];
        if (y < 16 && (LOAD_BUS_MASK & (1u << y)))
            keep(GAIN(G_BUS, t, y, 0, gain(v, n, once, now, -1, 0, 0, once - bus_price(y))));
    }
    if (!v[t])
        return;
    dn2_parts(t, d);
    u32 off[3] = {p[4], p[2], p[3]};            /* FILTER 2, INSERT 1, the swaps */
    for (int j = 0; j < 3; j++) {
        if (!off[j])
            continue;
        u32 q[6];
        for (int k = 0; k < 6; k++)
            q[k] = p[k];
        q[j ? j + 1 : 4] = 0;
        u32 o2 = j == 0 && f2_on == 1u << t ? once - pct(LOAD_F2_ON, READY_PCT_ONCE) : 0xFFFFFFFFu;
        u32 a = j == 0 ? f2_type[t] : j == 1 ? ins_sel[t][0] : 0u;
        keep(GAIN(j == 0 ? G_F2 : j == 1 ? G_INS : G_ABC, t, a & 63u, 0, gain(v, n, once, now, t, voice_of(q, d, kind), n[t],
                                                                         o2)));
    }
    if (n[t] > 1) {                             /* VOICES: the most that fits, else half */
        int to = n[t] / 2;
        if (now > 160u)
            for (int k = n[t] - 1; k >= 1; k--)
                if (now - gain(v, n, once, now, t, 0, k, 0xFFFFFFFFu) <= 160u) {
                    to = k;
                    break;
                }
        keep(GAIN(G_VOICES, t, n[t] == 16 ? 0 : n[t], to, gain(v, n, once, now, t, 0, to, 0xFFFFFFFFu)));
    }
}

/* (2.2.0, LIMIT22; the User 2026-12-28: "400 KB, measured") the lamp room: the DSP genies the project wants now
 * (lou.c lou_want: its tracks, inserts, swaps, filters, sends, sound locks and the preset preview, as the last plan saw
 * them) against the lamp slots and the room budget. A unit's room: its code span and its L2 areas with no DDR fallback,
 * an F_SHARED key's area once (its largest); RIFT's L2 areas fall back to DDR and are not counted. READY_ROOM_BUDGET
 * points of READY_ROOM_POINT bytes: below it no project was refused in about 23,000 planner runs on the real library
 * (lou.c on the host, LIMIT22). dnfw.load.points.room_bytes is the same sum */
extern u8 lou_want[LD_MAX_UNITS];
extern u32 smp_lamps_units, smp_lamps_ucode[LD_MAX_UNITS], smp_lamps_uarea[LD_MAX_UNITS][LD_AREA_MAX];
extern u16 smp_lamps_ukey[LD_MAX_UNITS][LD_AREA_MAX];
#define ROOM_KEYS 8                     /* shared keys held apart; past them an area counts whole (more, never less) */
u32 rdy_room[3] D = {0};                /* (the checks) the lamps wanted, their room in bytes, in points (rounded up) */

static void room_poll(void)
{
    u32 n = 0, bytes = 0, nu = smp_lamps_units < LD_MAX_UNITS ? smp_lamps_units : LD_MAX_UNITS, nk = 0;
    u32 kb[ROOM_KEYS];
    u16 ky[ROOM_KEYS];
    for (u32 k = 0; k < nu; k++) {
        if (!lou_want[k])
            continue;
        n++;
        bytes += (4u * smp_lamps_ucode[k] + LOU_SPAN_ALIGN - 1u) & ~(LOU_SPAN_ALIGN - 1u);
        for (u32 j = 0; j < LD_AREA_MAX; j++) {
            u32 w = smp_lamps_uarea[k][j], a = (w & LOU_AW_WORDS_MASK) << 2, key = smp_lamps_ukey[k][j], i = 0;
            if (w >> LOU_AW_KIND_SHIFT != LD_A_L2 || (w & LOU_AW_FALLBACK))
                continue;
            while (key && i < nk && ky[i] != key)
                i++;
            if (!key || i == ROOM_KEYS)
                bytes += a;
            else if (i == nk)
                ky[nk] = (u16)key, kb[nk++] = a;
            else if (a > kb[i])
                kb[i] = a;
        }
    }
    for (u32 i = 0; i < nk; i++)
        bytes += kb[i];
    rdy_room[0] = n;
    rdy_room[1] = bytes;
    rdy_room[2] = (bytes + READY_ROOM_POINT - 1u) / READY_ROOM_POINT;
}

/* meter.c big_poll, while the page is up: the page computed again; -> 1 when it differs from the one drawn */
int ready_poll(void)
{
    u32 v[16], left = 0, once = KIT ? pct(load_fx, READY_PCT_ONCE) : 0u;
    u8 n[16];
    u32 cfg = KIT ? VC_OF(VC_PATTERN(VC_UI())) : 0u;
    rdy_polls++;
    for (int t = 0; KIT && t < 16; t++)         /* (2.2.0) each FDN8 / XDLY FX insert: its DN2 price over the model's */
        for (int j = 0; j < 2; j++) {
            int y = ins_sel[t][j];
            if (y < 16 && (LOAD_BUS_MASK & (1u << y)))
                once += bus_price(y) - pct(load_bus[y], READY_PCT_ONCE);
        }
    for (int t = 0; t < 16; t++) {
        u32 p[6], d[5];
        int kind = KIT ? load_parts(t, p) : 0;
        if (kind)
            dn2_parts(t, d);
        else                                    /* (one by one: an initialiser here becomes a memset call) */
            d[0] = d[1] = d[2] = d[3] = d[4] = 0;
        v[t] = kind ? voice_of(p, d, kind) : 0u;
        for (int k = 0; k < 5; k++)
            rdy_d[t][k] = d[k];
        n[t] = (u8)voices_of(cfg, t);
        rdy_v[t] = v[t];
        rdy_n[t] = n[t];
        rdy_k[t] = (u8)kind;
        for (int k = 0; k < 5; k++)
            rdy_p[t][k] = (u16)(kind ? p[k] : 0u);
    }
    u32 tot = sum(v, n, once, &left), now = tenths(tot);
    best[0] = best[1] = best[2] = 0;
    for (int t = 0; t < 16; t++)
        track_gains(t, v, n, once, now);
    for (int k = 0; k < 3; k++) {               /* our sends back to stock's */
        int on = k == 0 ? rvt_state == 1 : k == 1 ? dlt_state == 1 : fxp_chorus_type() == 1;
        u32 c = k == 0 ? LOAD_SEND_FDN8 : k == 1 ? LOAD_SEND_XDLY : LOAD_SEND_JUNO;
        if (on)
            keep(GAIN(G_FDN8 + k, 0, 0, 0, gain(v, n, once, now, -1, 0, 0, once - pct(c, READY_PCT_ONCE))));
    }
    rdy_st[0] = now;
    rdy_st[1] = left;
    rdy_st[2] = (best[0] != 0) + (best[1] != 0) + (best[2] != 0);
    for (int i = 0; i < 3; i++)
        rdy_st[3 + i] = best[i];
    rdy_st[6] = tot;
    rdy_st[7] = once;
    u32 was_n = rdy_room[0], was_p = rdy_room[2];
    room_poll();
    int changed = rdy_room[0] != was_n || rdy_room[2] != was_p;
    for (int i = 0; i < 6; i++) {               /* (what is shown; the cycles are not) */
        changed |= rdy_st[i] != rdy_was[i];
        rdy_was[i] = rdy_st[i];
    }
    return changed;
}

/* FILTER 2's TYPEs 1..11, three letters each (the overviews' names) */
static const char F2N[] = "MLTLP4EQ CB-LEGCB+SVFLADOTADIOM20";

static void gain_line(void *cv, int y, u32 g)
{
    int kind = (int)(g >> 28), t = (int)(g >> 24 & 15u) + 1, a = (int)(g >> 18 & 63u), b = (int)(g >> 12 & 63u);
    u32 d = g & 0xFFFu;
    static const char *const SENDS[3] = {"REVERB FDN8", "DELAY XDLY", "CHORUS JUNO"};
    if (kind == G_F2)
        TEXT(cv, FONT, 1, y, 0, "T%d FILTER 2 %.3s > OFF", t, F2N + 3 * (a >= 1 && a <= 11 ? a - 1 : 0));
    else if (kind == G_INS || kind == G_BUS)   /* the FX insert, an FDN8 / XDLY FX insert: by its name */
        TEXT(cv, FONT, 1, y, 0, "T%d %.4s > OFF", t, ins_tname(a));
    else if (kind == G_ABC)
        TEXT(cv, FONT, 1, y, 0, "T%d A/B/C > STOCK", t);
    else if (kind == G_VOICES && a)
        TEXT(cv, FONT, 1, y, 0, "T%d VOICES %d > %d", t, a, b);
    else if (kind == G_VOICES)
        TEXT(cv, FONT, 1, y, 0, "T%d VOICES DYN > %d", t, b);
    else
        TEXT(cv, FONT, 1, y, 0, "%s > STOCK", SENDS[kind - G_FDN8]);
    TEXT(cv, FONT, 106, y, 0, "+%d.%d", (int)(d / 10u), (int)(d % 10u));
}

/* meter.c mtr_draw, the READY page up: the box (rows 0..53) whole, as the numbers page draws its lines */
void ready_draw(void *canvas)
{
    u32 s = rdy_st[0], x = s > 200u ? 200u : s;
    cv_fill(canvas, 0, 0, 127, 53, 0);
    TEXT(canvas, FONT, 1, 47, 0, "%s %d.%d / 16", s > 160u ? "OVER" : "READY", (int)(s / 10u), (int)(s % 10u));
    int w = (int)(x * 126u / 200u);
    if (w)
        cv_fill(canvas, 1, 41, w, 43, 1);       /* 20 points across, a tick at 16 */
    cv_fill(canvas, 101, 39, 101, 45, 1);
    if (s > 160u)
        TEXT(canvas, FONT, 1, 33, 0, rdy_st[1] == 1u ? "UP TO 1 VOICE LEFT OUT" : "UP TO %d VOICES LEFT OUT",
             (int)rdy_st[1]);
    else
        TEXT(canvas, FONT, 1, 33, 0, "%d.%d POINTS FREE", (int)((160u - s) / 10u), (int)((160u - s) % 10u));
    for (u32 i = 0; i < rdy_st[2] && i < 3u; i++)
        gain_line(canvas, 26 - 7 * (int)i, rdy_st[3 + i]);
    TEXT(canvas, FONT, 1, 5, 0, "LAMPS %d/%d ROOM %d/%d%s", (int)rdy_room[0], (int)LOU_LAMP_SLOTS, (int)rdy_room[2],
         READY_ROOM_BUDGET, rdy_room[0] > LOU_LAMP_SLOTS || rdy_room[2] > READY_ROOM_BUDGET ? "!" : "");
    rdy_draws++;
}
