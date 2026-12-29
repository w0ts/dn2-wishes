/* CMP3's ColdFire module (kind 3, the wish-fx lamp; docs/design/effects/digiwerk-stage2.md; the hook CF_HOOK_CMP3, whose
 * resident side is csrc/cmp3/cmp3.c): the Compressor page's FUNC-tap pages and the offset rule.
 *
 *   - Page 1 is stock's page, as stock draws it, its title too (op 6, TITLE, is not answered: see cmp3_mod).
 *   - A FUNC tap on the Compressor page (fxpage.md's gesture: FUNC pressed and released, nothing between) opens page 2:
 *     A TYPE (STCK, CMP3), with CMP3 B XLO and C XHI. More taps: LOW, MID, HIGH (A..F: THR RAT ATK REL MUP MIX), then
 *     page 1 again; with STCK page 2 goes back to page 1. NO closes a page 2..5 to page 1.
 *   - FUNC + turn on a page 2..5: the jump to the next of 0, the default, the top (as XDLY's page 2).
 *   - TYPE turned to CMP3 takes page 1's six values in force as the references (REC_REF); from then on each band's
 *     value moves by page 1's change since its reference, held at the band's ends (dnfw.cmp3.design.effective);
 *   - WORDS: the 22 parameter words (design.par_words) of the effective values, MAGIC with CMP3, 0 with STCK.
 *
 * Its only ways into the base: cmp3_ptr (the record and the base's words), the C link's text symbols (wg_label, cv_fill,
 * smp_values_held, wr_dots_*: a keyed module, dnfw.waverider.cflamp.build) and stock 1.12's fixed addresses. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef signed char s8;

#if !defined(CMP3_DEF) || !defined(CMP3_REC_BYTES) || !defined(CMP3_PAR_WORDS) || !defined(REC_BASE)
#error "the constants are passed by the build (dnfw.cmp3.cfmod defines)"
#endif

#include "../waverider/widgets.h"

/* No tail calls: a module is moved to its place in the pool, the base is not, and a tail call to a base routine is a
 * PC-relative bra.l whose displacement changes with the move (cflamp.relocations refuses it). A plain call is a jsr to
 * the routine's absolute address. */
#pragma GCC optimize("no-optimize-sibling-calls")

#define OP_BEGIN 1
#define OP_CELL  2
#define OP_POP   3
#define OP_DRAW  4
#define OP_WORDS 5

#define KEY_HELD  ((int (*)(u32))0x4011FAC4u)
#define IT_KEY    0
#define IT_KNOB   1
#define K_NO      12
#define K_FUNC    17
#define CELL_THR  150u                          /* the Compressor page's THR record: its cell drawn = that page is up */
/* the kit's compressor values, value << 8: the kit in use (0x800052A0) + 0x48E4 + 2 x kit slot (csrc/livectl/wedit.c
 * KIT_FX). Stock's records 150..158 name slots 60..67 (THR ATK REL MUP RAT SCS SCF MIX; 156 shares SCS's 65): read in
 * the 1.12 emulator by scripts/emu_cmp3_pages.py, with the record defaults in those words */
#define KIT_NOW     (*(volatile u32 *)0x800052A0u)
#define KIT_FX0     0x48E4u
#define REC_FMT(id) (*(void (**)(int, char *))(REC_BASE + 60u * (id) + 0x34u))
#define MAGIC     0x434D5033u

enum { R_TYPE = 0, R_XLO = 1, R_XHI = 2, R_BAND = 3, R_REF = 21 };
enum { THR, RAT, ATK, REL, MUP, MIX, N_KNOBS };

extern void *cmp3_ptr(u32 k);
extern int smp_values_held(void);
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
extern int wr_dots_read(void *c, int *at);
extern void wr_dots_draw(void *c, int n, int at);

static const u8 TOP[N_KNOBS] = {127, 8, 127, 127, 127, 127};
static const u8 SLOT[N_KNOBS] = {60, 64, 61, 62, 63, 67};     /* page 1's THR RAT ATK REL MUP MIX */
static const u8 STOCK_ID[N_KNOBS] = {150, 154, 151, 152, 153, 158};
static const char *const NAME[N_KNOBS] = {"THR", "RAT", "ATK", "REL", "MUP", "MIX"};
static const char *const BAND[3] = {"LOW", "MID", "HIGH"};
static const u16 XLO_HZ[128] = CMP3_XLO_HZ;     /* (dnfw.cmp3.design xlo_hz / xhi_hz, rounded) */
static const u16 XHI_HZ[128] = CMP3_XHI_HZ;
static const u8 DEF[CMP3_REC_BYTES] = CMP3_DEF;

/* (global, not static: scripts/emu_cmp3_pages.py reads them by the module's link) */
int page;             /* 0 stock's page 1, 2 TYPE, 3..5 LOW MID HIGH */
int seen;             /* stock drew the Compressor page this time */
int armed;            /* FUNC went down on the Compressor page and nothing since */
int touched = -1;

static u8 *rec(void) { return (u8 *)cmp3_ptr(0); }

static int kit_value(u32 slot)                  /* page 1's value of SLOT, 0 while no kit is in use */
{
    u32 kit = KIT_NOW;
    return kit ? *(volatile u16 *)(kit + KIT_FX0 + 2u * slot) >> 8 & 0x7F : 0;
}

static int page1(int k)
{
    return kit_value(SLOT[k]);
}

static int clamp(int v, int lo, int hi)
{
    return v < lo ? lo : v > hi ? hi : v;
}

static void edited(void)
{
    ++*(u32 *)cmp3_ptr(1);                      /* ins_edits: store.c saves the working copy */
    *(int *)cmp3_ptr(2) = 1;                    /* smp_overlay_dirty: page.c redraws */
}

static int next(int p)
{
    if (p == 0)
        return 2;
    if (p == 2)
        return rec()[R_TYPE] == 1 ? 3 : 0;
    return p < 5 ? p + 1 : 0;
}

/* a turn of knob K (1..8) by DELTA on page 2..5 -> 1 when it is ours */
static int turn(int k, int delta)
{
    u8 *r = rec();
    int i, top, def;
    if (page == 2) {
        if (k == 1) {
            int t = delta > 0 ? 1 : delta < 0 ? 0 : r[R_TYPE];
            if (t != r[R_TYPE]) {
                if (t == 1)
                    for (int n = 0; n < N_KNOBS; n++)
                        r[R_REF + n] = (u8)page1(n);    /* the references of the offset rule */
                r[R_TYPE] = (u8)t;
                edited();
            }
            touched = 0;
            return 1;
        }
        if (r[R_TYPE] != 1 || (k != 2 && k != 3))
            return 1;                           /* (an empty place: the turn is ours, nothing moves) */
        i = k == 2 ? R_XLO : R_XHI;
        top = 127;
    } else {
        if (k > N_KNOBS)
            return 1;
        i = R_BAND + N_KNOBS * (page - 3) + (k - 1);
        top = TOP[k - 1];
    }
    def = DEF[i];
    int v = r[i];
    if (KEY_HELD(K_FUNC))
        v = delta > 0 ? (v < def ? def : top) : (v > def ? def : 0);
    else
        v = clamp(v + delta, 0, top);
    touched = k - 1;
    if (v != r[i]) {
        r[i] = (u8)v;
        edited();
    }
    return 1;
}

static int pop(const u8 *it)
{
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int down = (flags & 1u) && !(flags & 0x10u);
    if (it[0] == IT_KEY) {
        if (code == K_FUNC) {
            if (flags & 8u)
                return 0;                       /* an auto-repeat */
            if (down) {
                armed = seen;
            } else if (armed) {
                armed = 0;
                if (seen && !*(u32 *)cmp3_ptr(3)) {     /* (not the release that took the system meter down) */
                    page = next(page);
                    touched = -1;
                    *(int *)cmp3_ptr(2) = 1;
                }
            }
            return 0;                           /* FUNC goes on to stock, as ever */
        }
        armed = 0;
        if (down && !(flags & 8u) && code == K_NO && page && seen) {
            page = 0;                           /* NO always exits (2026-12-01, the User), to page 1 */
            touched = -1;
            *(int *)cmp3_ptr(2) = 1;
            return 1;
        }
        return 0;
    }
    if (it[0] == IT_KNOB) {
        armed = 0;
        if (page && seen && code >= 1 && code <= 8) {
            turn((int)code, (s8)it[8]);
            *(int *)cmp3_ptr(2) = 1;
            return 1;
        }
    }
    return 0;
}

static void put_num(char *b, int v, const char *unit)
{
    char t[8];
    int n = 0, k = 0;
    if (v < 0) {
        b[k++] = '-';
        v = -v;
    }
    do
        t[n++] = (char)('0' + v % 10);
    while ((v /= 10) && n < 6);
    while (n)
        b[k++] = t[--n];
    while (*unit && k < 7)
        b[k++] = *unit++;
    b[k] = 0;
}

/* place K's value in its unit: Hz for the crossovers, stock's own texts for the band's knobs (its formatters: THR dB,
 * RAT its ratio, ATK REL ms, MUP dB, MIX %), 1:1 for RAT 0 (ours) */
static const char *value_text(int k, int v)
{
    static char b[8];
    if (page == 2) {
        put_num(b, k == 1 ? XLO_HZ[v & 127] : XHI_HZ[v & 127], "");
        return b;
    }
    if (k == RAT && v == 0)
        return "1:1";
    REC_FMT(STOCK_ID[k])((k == RAT ? v - 1 : v) << 8, b);
    b[7] = 0;
    return b;
}

static void place(void *c, int s, int v, const char *label)
{
    wg_knob(c, s, v);
    const char *t = (smp_values_held() || s == touched) ? value_text(s, v) : 0;
    wg_label(c, s, t ? t : label);
}

static void draw(void *c)
{
    if (!seen) {
        page = 0;                               /* stock moved to another page */
        return;
    }
    if (!page)
        return;                                 /* page 1: stock's, as stock drew it */
    const u8 *r = rec();
    int dots_at, dots_n = wr_dots_read(c, &dots_at);    /* (before the fills clear the column) */
    cv_fill(c, 18, 0, 127, 26, 0);
    cv_fill(c, 22, 27, 127, 53, 0);
    if (page == 2) {
        wg_choice(c, 0, r[R_TYPE] == 1 ? "CMP3" : "STCK");
        wg_label(c, 0, "TYPE");
        if (r[R_TYPE] == 1) {
            place(c, 1, r[R_XLO], "XLO");
            place(c, 2, r[R_XHI], "XHI");
        }
    } else {
        const u8 *b = r + R_BAND + N_KNOBS * (page - 3);
        for (int k = 0; k < N_KNOBS; k++)
            place(c, k, k == RAT ? (b[k] * 127 + 4) / 8 : b[k], NAME[k]);
        wg_label(c, 7, BAND[page - 3]);
    }
    if (!dots_n)
        dots_n = 1;
    wr_dots_draw(c, dots_n + 1, dots_n);        /* one dot more, lit: a FUNC page */
}

/* the 22 words of the effective values into W (design.PAR_NAMES' order) -> 1 */
static int words(u32 *w)
{
    const u8 *r = rec();
    int on = r[R_TYPE] == 1;
    w[0] = on ? MAGIC : 0u;
    w[1] = r[R_XLO];
    w[2] = r[R_XHI];
    for (int b = 0; b < 3; b++)
        for (int k = 0; k < N_KNOBS; k++)
            w[3 + N_KNOBS * b + k] = (u32)clamp(r[R_BAND + N_KNOBS * b + k] + page1(k) - r[R_REF + k], 0, TOP[k]);
    w[3 + 3 * N_KNOBS] = (u32)kit_value(66);  /* SCF: page 1's G, the detectors' filter for all three bands */
    return 1;
}

/* (op 6, TITLE: not answered, 0.) The MIXER's title is not made by stock's page title routine whose exit ins.c
 * ins_page_title hooks (measured by scripts/emu_cmp3_pages.py: on entering the Compressor page op 6 comes once, for the
 * page left), so "CMP3" on page 1's title needs a hook of its own; until then the title stays stock's. */

int cmp3_mod(int op, int a, int b, int d)
{
    (void)b, (void)d;
    switch (op) {
    case OP_BEGIN:
        seen = 0;
        return 1;
    case OP_CELL:
        if ((u32)a == CELL_THR)
            seen = 1;
        return 1;
    case OP_POP:
        return pop((const u8 *)a);
    case OP_DRAW:
        draw((void *)a);
        return 1;
    case OP_WORDS:
        return words((u32 *)a);
    default:
        return 0;
    }
}
