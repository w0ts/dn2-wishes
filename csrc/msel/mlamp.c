/* Lamps in MACHINE SEL and the short lists (2.0, docs/design/dsp-load/plugins.md section 7).
 *
 * The list stock's MachineListView reads is here, in RAM: msel_list, LIST_MAX longs, the built-in lamps' types first
 * (dnfw.waverider.coldfire MACHINE_LAMPS), its end the word msel_list_end. Stock copies it once, the first time it
 * asks for the list (0x4004d8b6, a function-local static), from msel_list to *msel_list_end (coldfire's LIST_* edits);
 * a lamp's genies join it before that. Stock's group(type) jumps to msel_group: the type's lamp + 1, so stock's row
 * builder puts its divider row (-1) between two lamps, and its rows are the lamps' in order.
 *
 * The drawing (ml_draw, from msel.c sel_draw): under the title bar, the lamps of the list on the left (the cursor's
 * inverted, a dot on the one that holds the track's own type), a dotted line, and on the right the cursor lamp's
 * entries, six at a time, each a 7 x 5 icon and its name (msel.c's cell, wider; "NAME*": the star, plugins.md 7.1), the
 * cursor's inverted (2.1, the User 2026-12-26: a starred machine's there with "MAX n" at its right, the voices the DN2
 * plays of it at its init sound, dnfw.load.voices), the track's own a dot left of its icon; the scrollbar beside them counts the lamp's entries. FUNC + UP / DOWN (ml_jump): the first
 * row of the lamp before / after the cursor's.
 * (2.1, the User 2026-12-26: "a group without anything is not a group") a lamp with no row in the list (its lamp file
 * not in, unticked or refused: no lamp at all, the sample engines unticked) does not exist here: it is not drawn in the
 * lamps' column, which counts and pages the lamps that hold a row, and FUNC + UP / DOWN go past it to the next one that
 * holds one (before: they stopped in front of it). Every list's lamps (machines, filters, FILTER 2, inserts) the same way.
 */
typedef unsigned int u32;
typedef unsigned char u8;
typedef signed char s8;

#include "wr_gen.h"
#include "mlamp.h"

#define SET_PIXEL ((void (*)(void *, int, int, int))0x40113E70u)
#define D_TEXT    ((void (*)(void *, const void *, int, int, int, const char *, ...))0x4011573Cu)   /* align 8: inverted */
#define FONT_VT   0x402069DCu
#define FR_VAL    0x40294710u                   /* the list's font (3 x 5), MACHINE SEL's own */

#define H     64
#define TOP   12                                /* the first row's glyph top, from the screen's top (msel.c TOP) */
#define ROWS  6                                 /* a column's rows */
#define LX0   2                                 /* the lamps' column */
#define LX1   33
#define SEP   36                                /* the dotted line between the columns */
#define RX0   40                                /* the entries' column */
#define RX1   121

static const u32 F_LIST[2] = {FONT_VT, FR_VAL};

/* the list stock reads (coldfire LIST_ALLOC / LIST_END / LIST_CAP / LIST_BEGIN) */
u32 msel_list[MSEL_LIST_MAX] __attribute__((section(".data"))) = MSEL_LIST_INIT;
u32 *msel_list_end __attribute__((section(".data"))) = msel_list + MSEL_LIST0;

/* (2026-12-18) the rows stock's name and attribute accessors read (coldfire rows_header): long, short and third name by
 * type; mgenie.c gives a wide machine's row its lamp's names */
const char *msel_row_names[MSEL_ROWS_N][3] __attribute__((section(".data"))) = MSEL_ROW_NAMES;
unsigned char msel_row_attrs[MSEL_ROWS_N][4] __attribute__((section(".data"))) = MSEL_ROW_ATTRS;

/* the last two lamps, RIFT and OTHER (the wide machines'), join when their first machine is in (mgenie.c new_lamp):
 * msel_mset.n counts the lamps shown */
struct ml_set msel_mset __attribute__((section(".data"))) = {msel_mlamp, MSEL_MLAMPS - 2, msel_mlamp_of, MSEL_MLAMP_TOP, msel_mstar};
const struct ml_set msel_fset = {msel_flamp, MSEL_FLAMPS, msel_flamp_of, MSEL_FLAMP_TOP, msel_fstar};
const struct ml_set msel_iset = {msel_ilamp, MSEL_ILAMPS, msel_ilamp_of, MSEL_ILAMP_TOP, msel_istar};
const struct ml_set msel_f2set = {msel_f2lamp, MSEL_F2LAMPS, msel_f2lamp_of, MSEL_F2LAMP_TOP, msel_f2star};
static const char *const swap_lamp[MSEL_ILAMPS] = {"DN2", "WISHES"};   /* the swaps: type 0 is the stock effect */
const struct ml_set msel_sset = {swap_lamp, MSEL_ILAMPS, msel_ilamp_of, MSEL_ILAMP_TOP, msel_istar};

/* plugins.md 7.1: 16 voices of it do not fit (static). The byte: 0 no star; the filters, inserts and FILTER 2: 1
 * (FILTER 2's from the DN2's count, voices.csv 0.F2: none at 16); MACHINE SEL's machines (2.1): the DN2's count, 1..15,
 * or 255 (a wide machine nobody has measured: the star alone) */
static int starred(const struct ml_set *s, int type)
{
    return s->star && type >= 0 && type < s->top ? s->star[type] : 0;
}

int ml_lamp(const struct ml_set *s, int type)
{
    return type >= 0 && type < s->top && s->of[type] != 255 ? s->of[type] : -1;
}

/* stock's group(type) (coldfire GROUP_FN jumps here, its argument at 4(sp)): the lamp + 1, 0 for none */
int msel_group(int type)
{
    return ml_lamp(&msel_mset, type) + 1;
}

/* the machine page's rows as stock's row builder makes them: msel_list, a divider (-1) wherever the lamp changes.
 * ROWS holds 2 * MSEL_LIST_MAX; -> their count */
int msel_mrows_now(s8 *rows)
{
    int n = 0, last = -2;
    for (const u32 *t = msel_list; t < msel_list_end && t < msel_list + MSEL_LIST_MAX; t++) {
        int g = msel_group((int)*t);
        if (last != -2 && g != last)
            rows[n++] = -1;
        rows[n++] = (s8)*t;
        last = g;
    }
    return n;
}

static int lamp_at(const s8 *rows, int n, int at, const struct ml_set *s)   /* AT's lamp (a divider: the next row's) */
{
    for (int i = at < 0 ? 0 : at; i < n; i++)
        if (rows[i] >= 0)
            return ml_lamp(s, rows[i]);
    return -1;
}

static int first_row(const s8 *rows, int n, const struct ml_set *s, int l)   /* lamp L's first row, -1: it holds none */
{
    for (int i = 0; i < n; i++)
        if (rows[i] >= 0 && ml_lamp(s, rows[i]) == l)
            return i;
    return -1;
}

int ml_jump(const s8 *rows, int n, int at, const struct ml_set *s, int d)
{
    int step = d < 0 ? -1 : 1;
    for (int want = lamp_at(rows, n, at, s) + step; want >= 0 && want < s->n; want += step) {
        int i = first_row(rows, n, s, want);    /* (2.1) a lamp that holds no row is passed */
        if (i >= 0)
            return i;
    }
    return at;
}

static int shown_before(const s8 *rows, int n, const struct ml_set *s, int l)   /* the lamps before L that hold a row */
{
    int k = 0;
    for (int j = 0; j < l && j < s->n; j++)
        k += first_row(rows, n, s, j) >= 0;
    return k;
}

static void px(void *c, int x, int y, int on)   /* y from the top */
{
    if (x >= 0 && x < 128 && y >= 0 && y < H)
        SET_PIXEL(c, x, H - 1 - y, on);
}

extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);   /* page.c */

static void fill(void *c, int x0, int y0, int x1, int y1, int on)
{
    cv_fill(c, x0, H - 1 - y1, x1, H - 1 - y0, on);
}

static void bar(void *c, int x0, int y, int x1)  /* the selection: an inverted bar, its corners round (msel.c cell) */
{
    fill(c, x0, y - 2, x1, y + 5, 1);
    px(c, x0, y - 2, 0);
    px(c, x1, y - 2, 0);
    px(c, x0, y + 5, 0);
    px(c, x1, y + 5, 0);
}

static void entry(void *c, int y, const char *name, const u8 *icon, int sel, int cur, int star)
{
    if (sel)
        bar(c, RX0 - 1, y, RX1);
    for (int r = 0; icon && r < 5; r++)
        for (int i = 0; i < 7; i++)
            if (icon[r] >> (6 - i) & 1)
                px(c, RX0 + 1 + i, y + r, !sel);
    if (name)
        D_TEXT(c, F_LIST, RX0 + (icon ? 10 : 1), H - 1 - (y + 4), sel ? 8 : 0, "%.12s%s", name, star ? "*" : "");
    if (cur) {                                  /* the track's own: a dot left of its icon (selected: a notch) */
        px(c, RX0 - 1, y + 2, !sel);
        if (sel)
            px(c, RX0, y + 2, 0);
    }
}

static void lamps(void *c, const s8 *rows, int n, const struct ml_set *s, int lit, int mine)
{
    int first = lit < 0 ? 0 : shown_before(rows, n, s, lit) / ROWS * ROWS;
    for (int l = 0, v = 0; l < s->n && v < first + ROWS; l++) {
        if (first_row(rows, n, s, l) < 0)       /* (2.1) a lamp that holds no row is not drawn */
            continue;
        int k = v++ - first, y = TOP + 8 * k, sel = l == lit;
        if (k < 0)
            continue;
        if (sel)
            bar(c, LX0 - 1, y, LX1);
        D_TEXT(c, F_LIST, LX0 + 1, H - 1 - (y + 4), sel ? 8 : 0, "%.7s", s->name[l]);
        if (l == mine)                          /* the lamp that holds the track's own: a dot at its right */
            px(c, LX1 - 2, y + 2, !sel);
    }
    for (int y = 10; y < 60; y += 2)
        px(c, SEP, y, 1);
}

static void scrollbar(void *c, int first, int shown)   /* x 124..127, y 12..47: six of SHOWN from FIRST */
{
    int t0 = 12, t1 = 47, len = t1 - t0 + 1;
    fill(c, 124, t0, 124, t1, 1);
    fill(c, 127, t0, 127, t1, 1);
    int a = t0 + len * first / shown, b = t0 + len * (first + ROWS < shown ? first + ROWS : shown) / shown - 1;
    fill(c, 125, a, 126, b, 1);
}

/* (the User's (A), 2026-12-12) MACHINE SEL on a track whose machine this build has no genie for (a reserved type: another
 * member's, a retired or a left-out one; it plays silent and is saved back as it came): a "?" after the lamps, with the
 * track's dot, on the lamps' last page when it has room (five built-in lamps: it has); never a cursor's place. (2.0
 * stage 3 item 8) a machine genie's sound saved with its lamp in shows "?NAME" there (ml_unknown, mgenie.c mg_missing) */
const char *ml_unknown __attribute__((section(".data")));

static void unknown(void *c, const s8 *rows, int n, const struct ml_set *s, int lit)
{
    int first = lit < 0 ? 0 : shown_before(rows, n, s, lit) / ROWS * ROWS, k = shown_before(rows, n, s, s->n) - first;
    if (k < 0 || k >= ROWS)
        return;
    int y = TOP + 8 * k;
    D_TEXT(c, F_LIST, LX0 + 1, H - 1 - (y + 4), 0, "%.7s", ml_unknown ? ml_unknown : "?");
    px(c, LX1 - 2, y + 2, 1);
}

void ml_draw(void *c, const s8 *rows, int n, const char *const *name, const u8 (*icon)[5], int at, int mine,
             const struct ml_set *s)
{
    if (n <= 0)
        return;
    if (at < 0 || at >= n)
        at = 0;
    int lit = lamp_at(rows, n, at, s);
    while (at < n && rows[at] < 0)              /* (a divider: the row after it, as lamp_at) */
        at++;
    int shown = 0, s_at = 0;
    for (int i = 0; i < n; i++)
        if (rows[i] >= 0 && ml_lamp(s, rows[i]) == lit) {
            if (i == at)
                s_at = shown;
            shown++;
        }
    fill(c, 0, 7, 127, H - 1, 0);               /* stock's picture, < SYN >, its rows, its scrollbar */
    lamps(c, rows, n, s, lit, ml_lamp(s, mine));
    if (s == &msel_mset && mine >= 0 && ml_lamp(s, mine) < 0)
        unknown(c, rows, n, s, lit);
    if (!shown)
        return;
    int first = s_at / ROWS * ROWS;
    for (int i = 0, k = -first; i < n && k < ROWS; i++) {
        int type = rows[i];
        if (type < 0 || ml_lamp(s, type) != lit)
            continue;
        if (k >= 0) {
            int v = starred(s, type);
            entry(c, TOP + 8 * k, name[type], icon[type], i == at, type == mine, v);
            if (i == at && s == &msel_mset && v && v < 16)   /* (2.1) MAX n, right-aligned (msel.py max_x), inverted */
                D_TEXT(c, F_LIST, RX1 - 19 - 4 * (v > 9), H - 1 - (TOP + 8 * k + 4), 8, "MAX %d", v);
        }
        k++;
    }
    scrollbar(c, first, shown);
}
