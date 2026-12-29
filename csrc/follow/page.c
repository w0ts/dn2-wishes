/* FOLLOW, the envelope followers' page (2.2.0, docs/design/modulation/followers.md): the MOD key's last page on every
 * sound track (MOD 4/4, or 5/5 with LFO 4: csrc/matrix/l4mod.c), drawn over LFO3's page under it, as LFO 4's is.
 *
 *   A SRC1  B ATK1  C DEC1  D THR1     FOL1
 *   E SRC2  F ATK2  G DEC2  H THR2     FOL2
 *
 * SRC is one of the source selector's 24 choices (dnfw.srcsel CHOICES: OFF, T1..T16, MAIN, IN, CUST, USB, CHO, DEL, REV),
 * one a detent; ATK, DEC, THR 0..127 at our knobs' rate (csrc/knobs kn_units). SRC at CUST, its knob pushed and let go
 * with no turn opens the CUST picker (csrc/srcsel/pick.c ssp_open) on that follower's 22-bit mask. Every change is put
 * in the track's sound's wishes record at once (fol.h FOL_TAG): saved, copied and loaded with the sound. Not lockable,
 * not destinations: a trig held changes nothing here. NO goes back to LFO3's page (l4m_back), as on LFO 4's. Every knob
 * and knob push is ours while the page is up (stock's LFO3 page is under it); the other keys stay stock's (the page
 * keys, the arrows: stock's own page steps). */
#include "fol.h"
#include "../waverider/widgets.h"

typedef signed char s8;

#define IT_KEY 0
#define IT_KNOB 1
#define F_PRESS 0x01u
#define F_REPEAT 0x08u
#define F_RELEASE 0x10u
#define K_NO 12u
#define K_ENC_A 41u
#define K_ENC_H 48u
#define TEXT_FONT 0x44508ED8u
#define PAGE_DOTS ((void (*)(void *, void *, int, int, int))0x4006598Au)
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)
#define FP_D __attribute__((section(".data")))

typedef u32 (*ssp_get_fn)(int arg);
typedef void (*ssp_set_fn)(u32 mask, int arg);
extern void ssp_open(const char *title, ssp_get_fn get, ssp_set_fn set, int arg);   /* csrc/srcsel/pick.c */
extern int ssp_visible(void);
extern int l4m_fol_visible(void);                       /* csrc/matrix/l4mod.c: FOLLOW is up */
extern void l4m_back(void);
extern u32 l4m_pages(void);                             /* ... its pages now (4, or 5 with LFO 4) */
extern int kn_units(int d);                             /* csrc/knobs */
extern int smp_overlay_dirty;
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);

static const char *const NAME[FOL_CHOICES] = {"OFF", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11",
                                              "T12", "T13", "T14", "T15", "T16", "MAIN", "IN", "CUST", "USB", "CHO",
                                              "DEL", "REV"};
static const char *const LABEL[8] = {"SRC1", "ATK1", "DEC1", "THR1", "SRC2", "ATK2", "DEC2", "THR2"};

u32 fpg_turns FP_D = 0, fpg_draws FP_D = 0;             /* (the checks) */
static u32 pend FP_D = 0;                               /* SRC's push at CUST, waiting for its release: knob + 1, 0 none */
static u32 eaten FP_D = 0;                              /* the knob pushes taken (bit k): their releases too */

int fpg_visible(void)
{
    return l4m_fol_visible();
}

/* the UI track's field, a default (both OFF) when it has none */
static void field(u8 *v)
{
    fol_get(UI_TRACK & 15u, v);
}

static void put(const u8 *v)
{
    if (fol_put(UI_TRACK & 15u, v) == 0) {
        fpg_turns++;
        smp_overlay_dirty = 1;
    }
}

static int clampi(int x, int lo, int hi)
{
    return x < lo ? lo : x > hi ? hi : x;
}

/* knob K (0 A .. 7 H) turned D detents */
static void turn(u32 k, int d)
{
    u8 v[FOL_FIELD];
    field(v);
    u8 *f = v + 1u + FOL_EACH * (k >> 2);
    u32 c = k & 3u;
    int top = c ? (int)FOL_KNOB_MAX : (int)FOL_CHOICES - 1;
    int x = clampi((int)f[c] + (c ? kn_units(d) : d), 0, top);
    if (x == f[c])
        return;
    f[c] = (u8)x;
    put(v);
}

/* the CUST picker's get and set: follower ARG's mask (its SRC stays CUST) */
static u32 cust_get(int arg)
{
    u8 v[FOL_FIELD];
    field(v);
    const u8 *f = v + 1u + FOL_EACH * (u32)(arg & 1);
    return ((u32)f[4] | (u32)f[5] << 8 | (u32)f[6] << 16) & FOL_MASK;
}

static void cust_set(u32 mask, int arg)
{
    u8 v[FOL_FIELD];
    field(v);
    u8 *f = v + 1u + FOL_EACH * (u32)(arg & 1);
    mask &= FOL_MASK;
    f[4] = (u8)mask;
    f[5] = (u8)(mask >> 8);
    f[6] = (u8)(mask >> 16);
    put(v);
}

/* rec.c smp_ui_pop (with GROOVE's gr_key, never over the CUST picker): -> 1 when the item is the page's (then dropped) */
int fpg_key(const u8 *it)
{
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    if (it[0] == IT_KEY && code >= K_ENC_A && code <= K_ENC_H && (eaten >> (code - K_ENC_A) & 1u)) {
        u32 k = code - K_ENC_A;
        if (!down) {                                    /* a push let go: CUST's picker when nothing turned meanwhile */
            eaten &= ~(1u << k);
            if (pend == k + 1u && fpg_visible())
                ssp_open(k < 4u ? "FOL1 CUST" : "FOL2 CUST", cust_get, cust_set, (int)(k >> 2));
            pend = 0;
        }
        return 1;
    }
    if (!fpg_visible())
        return 0;
    if (it[0] == IT_KNOB) {
        if (code >= 1u && code <= 8u && (s8)it[8]) {
            if (pend == code)
                pend = 0;                               /* (a push with a turn stays a turn) */
            turn(code - 1u, (s8)it[8]);
        }
        return 1;                                       /* every knob ours: stock's LFO3 page is under the page */
    }
    if (it[0] != IT_KEY || !down)
        return 0;
    if (code >= K_ENC_A && code <= K_ENC_H) {
        u32 k = code - K_ENC_A;
        eaten |= 1u << k;
        if (!(flags & F_REPEAT)) {
            u8 v[FOL_FIELD];
            field(v);
            pend = (k & 3u) == 0u && v[1u + FOL_EACH * (k >> 2)] == FOL_CUST ? k + 1u : 0u;
        }
        return 1;
    }
    if (code == K_NO && !(flags & F_REPEAT)) {
        l4m_back();
        return 1;
    }
    return 0;
}

/* page.c wr_screen, over LFO3's page while FOLLOW is up: the eight cells (stock's title bar and left panel kept) */
void fpg_draw(void *c)
{
    u8 v[FOL_FIELD];
    field(v);
    cv_fill(c, 18, 0, 127, 53, 0);
    for (u32 k = 0; k < 8u; k++) {
        const u8 *f = v + 1u + FOL_EACH * (k >> 2);
        u32 col = k & 3u;
        int x = wg_x((int)k), y = wg_y((int)k);
        wg_label(c, (int)k, LABEL[k]);
        if (col == 0u)
            WG_TEXT(c, TEXT_FONT, x + 11, y + 12, 2, "%s", NAME[f[0] < FOL_CHOICES ? f[0] : 0]);
        else
            WG_KNOB(0, (int)(f[col] > FOL_KNOB_MAX ? FOL_KNOB_MAX : f[col]) << 8, c, x, y + 7, 0);
    }
    u32 n = l4m_pages();
    PAGE_DOTS(0, c, (int)n, (int)n - 1, 7);             /* (MOD's dots, the last lit: the fill cleared stock's) */
    fpg_draws++;
}
