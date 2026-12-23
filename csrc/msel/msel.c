/* MACHINE SEL in two columns (2026-11-11, the User's design E: scratch/lists/E1..E3, approved with continuous
 * lines between the groups; 2026-11-20 the lines and their cells removed).
 *
 * Stock's MachineListView (vtable 0x401dfde8, constructor 0x4005b56e) stays as it is: its rows, its cursor,
 * UP / DOWN / YES / NO / LEFT / RIGHT. Measured in the 1.12 emulator: the view's +420 is the cursor's row
 * (dividers counted), +424 the page (0 the machines, 1 the filter machines), +412 the track's machine type,
 * +416 its filter type. When the screen is drawn (page.c wr_screen, after stock) this draws over everything
 * under the title bar: two columns of six cells over the full width, each a 7 x 5 icon and a name of up to
 * 12 characters in the list's own font (VAL, the record stock draws MACHINE SEL's rows with), the screen of
 * twelve that holds the cursor (cells never change column), the selected cell inverted, the track's machine
 * a dot left of its icon (no line where stock puts its dotted divider, and no cell: 2026-11-20, the User:
 * "remove the lines --------------"), the scrollbar and, under it,
 * the two pages' dots. The rows and names are dnfw.waverider.msel's (wr_gen.h), made from the same lists
 * stock's view is given; the emulator test holds them to stock's.
 *
 * FUNC + SYN (SRC) while it is up: stock closes MACHINE SEL; here it switches the page instead, by handing
 * stock its own RIGHT (to the filters) or LEFT (back), FUNC's bit taken off (msel_key, from rec.c smp_ui_pop).
 * 2026-11-25 (the User, "FILTER 2 like filter 1"): a third page, FILTER 2 SEL (below), after the filters: FUNC + SYN
 * cycles the three, RIGHT on the filters opens it, LEFT on it goes back.
 *
 * FUNC + turn G on the FLTR page (2026-11-11, the User: "we could switch filter one type with FUNCT + G (with list
 * popup)", "FUNC + turn G opens the list"): the filter types in a list (popup.c wpop_modal), FILTER SEL's rows and
 * names, the track's own lit. The first turn opens it, each further turn moves it (stopping at the ends); FUNC let
 * go, YES or G pushed picks, NO or any other key or knob leaves the type as it was. The pick is what MACHINE SEL's
 * filter page does on YES (0x4005bbbe): the stock commit, only when the type changes. It replaces stock's FUNC + turn
 * on G of the FLTR page only (flt_pop, from rec.c smp_ui_pop); FUNC + push G is stock's while the list is shut.
 */
typedef unsigned int u32;
typedef unsigned char u8;
typedef signed char s8;

#include "wr_gen.h"
#include "../knobs/knob.h"
#include "mlamp.h"

/* (2026-11-30, the User: "the same speed as is used by the main setting stock menu (setting button) when turning
 * level/data encoder") the lists of ours here (the FUNC + G filter list, INSERT SEL, FILTER 2 SEL) move at stock's
 * SETTINGS rate on their knob and on LEVEL/DATA (knob.h kn_list_rows) */

#define SET_PIXEL ((void (*)(void *, int, int, int))0x40113E70u)
#define D_TEXT    ((void (*)(void *, const void *, int, int, int, const char *, ...))0x4011573Cu)   /* align 8: inverted */
#define D_BADGE   ((void (*)(void *, int, int, int, int, int))0x40114C34u)  /* -1: inverts */
#define FONT_VT   0x402069DCu
#define FR_VAL    0x40294710u                   /* the list's font (3 x 5), MACHINE SEL's own */
#define F_TITLE   0x44508EF8u                   /* the font object stock's MACHINE SEL title is drawn with */
/* stock's track number for the title (0x4005b7f0): the current track's object, its index */
#define TRK_CUR   ((u32 (*)(void))0x4018AC5Au)
#define TRK_OBJ   ((u32 (*)(u32))0x4003E40Eu)
#define TRK_INDEX ((int (*)(u32))0x40046BFEu)
#define MSEL_VTABLE 0x401DFDE8u
#define V_CURSOR  420
#define V_PAGE    424
#define V_TYPE    412
#define V_FILTER  416
#define K_SRC     2
#define K_UP      11
#define K_LEFT    13
#define K_DOWN    14
#define K_RIGHT   15
#define F_FUNC    0x02                          /* an item's flag while FUNC is held (rec.c) */
/* the FLTR page's view class, measured in the 1.12 emulator (2026-11-11, the screen's view list on [FLTR];
 * SYN's is 0x401D4DB0, AMP's 0x401E2320) */
#define FLTR_VTABLE 0x401E24C4u
/* MACHINE SEL's model (the view's +132) is the UI owner's +0xF4 (rec.c smp_assign); its filter page reads the type
 * with getFilterType(model, track) and commits with (model, track, type, 1, 1), measured in the 1.12 image */
#define FILTER_GET    ((int (*)(u32, int))0x400313A6u)
#define FILTER_COMMIT ((u32 (*)(u32, int, int, int, int))0x40031A56u)

/* 2026-12-04 (the User: "some filters are SUPER quiet. basically all our filters"; gate step a2fdef).
 * An A2 filter machine (SVF .. MS20, flt_filters) reads Multi-Mode's records; its second filter's FRQ2 RES2 MOD2 are
 * the filter envelope's SUS REL DLY (records 47 48 44), whose defaults (0, 64, 0) make filter 2 a 12 dB low-pass at
 * 30 Hz: 24 to 38 dB under stock's filters on the same sound. A commit of a track's filter from any other type to an
 * A2 machine (stock's YES on FILTER SEL, its call at 0x4005bbe0; LIVE SELECT's and the FUNC + G list's picks) sets
 * filter 2 transparent, as FILTER 2's convert does for its ANALOG types: FRQ2 127, RES2 0, MOD2 LP12. A commit from
 * one A2 machine to another, a sound load, a kit and LIVE SELECT's revert keep what the sound holds. */
#define A2D_PARAM_SET ((u32 (*)(u32, u32, u32))0x40041A40u)
#define A2D_SET_VALUE ((u32 (*)(u32, u32, u32, u32, u32, u32, u32))0x40037326u)
#define A2D_UI_OWNER  ((u32 (*)(void))0x4018AC5Au)
#define A2D_FRQ2  47u                                /* the records (Multi-Mode's SUS REL DLY) and their values */
#define A2D_RES2  48u
#define A2D_MOD2  44u
u32 flt_defaults __attribute__((section(".data"))) = 0;  /* commits that set them (the gate's step a2fdef reads it) */

static int a2_machine(int f)
{
#if FLT_SETS
    for (int k = 0; k < FLT_SETS; k++)
        if (f == flt_filters[k])
            return 1;
#else
    (void)f;
#endif
    return 0;
}

static void a2d_put(u32 owner, u32 id, u32 value, u32 track)
{
    u32 ps = A2D_PARAM_SET(owner, id, track);
    if (ps)
        A2D_SET_VALUE(ps, id, value, track, 0, 0, 1);
}

extern void f2_a1f_mark(int track);              /* csrc/filter2/f2.c (2026-12-20): the sound's DEL is this build's */

u32 flt_commit(u32 model, int track, int type, int a, int b)
{
    int was = (track >= 0 && track < 16) ? FILTER_GET(model, track) : type;
    u32 r = FILTER_COMMIT(model, track, type, a, b);
    if (was != type && a2_machine(type) && !a2_machine(was) && FILTER_GET(model, track) == type) {
        u32 owner = A2D_UI_OWNER();
        if (owner) {
            a2d_put(owner, A2D_FRQ2, 127u << 8, (u32)track);
            a2d_put(owner, A2D_RES2, 0u, (u32)track);
            a2d_put(owner, A2D_MOD2, 0u, (u32)track);
            flt_defaults++;
        }
    }
    if (a2_machine(type) && track >= 0 && track < 16 && FILTER_GET(model, track) == type)
        f2_a1f_mark(track);                     /* (2026-12-20) its DEL is this build's: never reset as an old one's */
    return r;
}
#define IT_KEY    0
#define IT_KNOB   1
#define K_YES     10
#define K_NO      12
#define K_FUNC    17
#define KNOB_G    7
#define KNOB_LEVEL 9                            /* LEVEL/DATA's knob item (rec.c) */
#define K_PUSH_G  47                            /* encoder G pushed (K_ENC_A + 6) */
#define K_TRIG1   25                            /* the sixteen [TRIG] keys: 25..40 (rec.c) */

#define ROWS      6                             /* a column's cells */
#define CELLS     (2 * ROWS)                    /* a screen */
#define COLW      61
#define X0        2
#define TOP       12                            /* the first row's glyph top, from the screen's top */
#define H         64

typedef const char *(*msel_name_fn)(int i, int arg);
typedef const u8 *(*msel_icon_fn)(int i, int arg);

static const u32 F_LIST[2] = {FONT_VT, FR_VAL};

extern u32 ins_view_of(u32 cls);                /* csrc/inserts/ins.c: the screen's view of a class */
extern int smp_func_held;                       /* rec.c */

static u32 view(void)
{
    return ins_view_of(MSEL_VTABLE);
}

int msel_visible(void)
{
    return view() != 0;
}

static void px(void *c, int x, int y, int on)   /* y from the top, as the mock-ups */
{
    if (x >= 0 && x < 128 && y >= 0 && y < H)
        SET_PIXEL(c, x, H - 1 - y, on);
}

/* a rectangle, y from the top (2026-11-30: page.c cv_fill, a column word at a time: the same pixels as the SET_PIXEL
 * loop it replaces, 7,296 calls for the list's clear) */
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);

static void fill(void *c, int x0, int y0, int x1, int y1, int on)
{
    cv_fill(c, x0, H - 1 - y1, x1, H - 1 - y0, on);
}

static void cell(void *c, int k, const char *name, const u8 *icon, int sel, int cur)
{
    int x = X0 + (k / ROWS) * COLW, y = TOP + 8 * (k % ROWS);
    if (sel) {                                  /* the selection: an inverted bar, its corners round */
        fill(c, x - 1, y - 2, x + COLW - 3, y + 5, 1);
        px(c, x - 1, y - 2, 0);
        px(c, x + COLW - 3, y - 2, 0);
        px(c, x - 1, y + 5, 0);
        px(c, x + COLW - 3, y + 5, 0);
    }
    for (int r = 0; icon && r < 5; r++)
        for (int i = 0; i < 7; i++)
            if (icon[r] >> (6 - i) & 1)
                px(c, x + 1 + i, y + r, !sel);
    if (name)                                   /* (no icon: the name where the icon would be, 2026-11-30) */
        D_TEXT(c, F_LIST, x + (icon ? 10 : 1), H - 1 - (y + 4), sel ? 8 : 0, "%.12s", name);
    if (cur) {                                  /* the track's own: a dot left of its icon (selected: a notch) */
        px(c, x - 1, y + 2, !sel);
        if (sel)
            px(c, x, y + 2, 0);
    }
}

/* the scrollbar (x 124..127, y 12..47): the screen of CELLS from FIRST among SHOWN */
static void scrollbar(void *c, int first, int shown)
{
    int t0 = 12, t1 = 47, len = t1 - t0 + 1;
    fill(c, 124, t0, 124, t1, 1);
    fill(c, 127, t0, 127, t1, 1);
    int a = t0 + len * first / shown, b = t0 + len * (first + CELLS < shown ? first + CELLS : shown) / shown - 1;
    fill(c, 125, a, 126, b, 1);
}

/* the list as MACHINE SEL draws it (2026-11-20: MACHINE SEL, FILTER SEL and INSERT SEL, one drawing; 2026-11-30 the list
 * popup's and the FUNC + G list's too): N entries, ENT(i, ARG, &name, &icon) the i-th's type (< 0: one of stock's dividers,
 * no cell: 2026-11-20, the User: "remove the lines --------------"), its NAME and ICON (0: none); AT the cursor's entry,
 * MINE the track's type (a dot). Everything under the title bar: the screen of twelve that holds the cursor (cells never
 * change column), the scrollbar */
typedef int (*grid_fn)(int i, int arg, const char **name, const u8 **icon);

static void grid(void *c, int n, int at, int mine, grid_fn ent, int arg)
{
    const char *nm = 0;
    const u8 *ic = 0;
    if (at < 0 || at >= n)
        at = 0;
    int shown = 0, s_at = 0;
    for (int i = 0; i < n; i++) {
        if (i == at)
            s_at = shown;
        shown += ent(i, arg, &nm, &ic) >= 0;
    }
    if (!shown)
        return;
    int first = s_at / CELLS * CELLS;
    fill(c, 0, 7, 127, H - 1, 0);               /* stock's picture, < SYN >, its rows, its scrollbar */
    for (int i = 0, k = -first; i < n && k < CELLS; i++) {
        int type = ent(i, arg, &nm, &ic);
        if (type < 0)
            continue;
        if (k >= 0)
            cell(c, k, nm, ic, i == at, type == mine);
        k++;
    }
    scrollbar(c, first, shown);
}

/* MACHINE SEL's, FILTER SEL's, INSERT SEL's: ROWS (types, dividers < 0), each type's NAME and ICON; PAGE (0, 1) the dot
 * filled under the scrollbar */
static struct {
    const signed char *rows;
    const char *const *name;
    const u8 (*icon)[5];
} sd __attribute__((section(".data")));

static int sd_ent(int i, int arg, const char **name, const u8 **icon)
{
    int type = sd.rows[i];
    (void)arg;
    if (type >= 0) {
        *name = sd.name[type];
        *icon = sd.icon[type];
    }
    return type;
}

/* 2.0 (mlamp.c): LS the list's lamps: the lamps on the left, the cursor lamp's entries on the right (0: the grid) */
static void sel_draw(void *c, const signed char *rows, int n, const char *const *name, const u8 (*icon)[5], int at,
                     int mine, int page, int pages, const struct ml_set *ls)
{
    if (ls)
        ml_draw(c, rows, n, name, icon, at, mine, ls);
    else {
        sd.rows = rows;
        sd.name = name;
        sd.icon = icon;
        grid(c, n, at, mine, sd_ent, 0);
    }
    /* the pages' dots under it: the machines, the filters, FILTER 2 (INSERT SEL: INSERT 1, INSERT 2; filled: this one);
     * two at y 52, 58, three at 50, 55, 60 */
    for (int p = 0; p < pages; p++) {
        int y = pages > 2 ? 50 + 5 * p : 52 + 6 * p;
        if (p == page)
            fill(c, 124, y, 127, y + 3, 1);
        else
            fill(c, 125, y + 1, 126, y + 2, 1);
    }
}

static void title(void *c, const char *fmt, int a, int b)   /* the title bar, drawn as stock draws its (0x4005b7d4) */
{
    fill(c, 0, 0, 127, 6, 0);
    D_TEXT(c, (const void *)F_TITLE, 62, 58, 2, fmt, a, b);
    D_BADGE(c, 0, 57, 127, 63, -1);
}

/* (2026-11-29, the User) FX 1/3's swap list (csrc/fxswap/fxs.c) in INSERT SEL's drawing: the title "LABEL > TRACK t",
 * ROWS (N, insert types; type 0 the stock row, named STOCK_NAME with the OFF mark), AT the cursor's row, MINE the pick.
 * The same cells, icons and scrollbar as INSERT SEL (sel_draw); the names are INSERT SEL's but for the stock row */
/* (2.0 stage 3 item 3) the insert lists' names and icons now: msel's tables, an insert genie's from its lamp's description
 * (csrc/inserts/genies.c; "?" and no icon without one). INSERT SEL's rows: msel_irows without a genie that has no
 * description, but for the type the slot holds (its row shows "?") */
extern int ins_genie(int y);
extern const u8 *ins_gdesc(int y), *ins_gicon(int y);
extern const char *ins_gname(int y);
extern int ins_gfull(int y);
/* (stage 4, presence only) a genie with its lamp but no data in its description: the base's name and icon */
static int ins_gbase(int y)
{
    return ins_genie(y) && !ins_gfull(y) && ins_gdesc(y);
}
#define NI ((int)(sizeof msel_iname / sizeof msel_iname[0]))
static const char *iname_now[NI] __attribute__((section(".data")));
static u8 iicon_now[NI][5] __attribute__((section(".data")));
static signed char irows_now[MSEL_IROWS] __attribute__((section(".data")));
static int irows_n __attribute__((section(".data"))) = MSEL_IROWS;
static const signed char *msel_irows_now(void)
{
    return irows_now;
}
static void inames_now(void)
{
    for (int y = 0; y < NI; y++) {
        const u8 *ic = ins_genie(y) && !ins_gbase(y) ? ins_gicon(y) : msel_iicon[y];
        iname_now[y] = ins_genie(y) && !ins_gbase(y) ? ins_gname(y) : msel_iname[y];
        for (int r = 0; r < 5; r++)
            iicon_now[y][r] = ic ? ic[r] : 0;
    }
}
static int irow_ok(int type, int held)          /* a row of type TYPE is listed (HELD: the type the slot has) */
{
    return type < 0 || !ins_genie(type) || ins_gdesc(type) || type == held;
}
static void irows_build(int held)
{
    inames_now();
    irows_n = 0;
    for (int i = 0; i < MSEL_IROWS; i++)
        if (irow_ok(msel_irows[i], held))
            irows_now[irows_n++] = msel_irows[i];
}
#define ICONS_NOW ((const u8 (*)[5])iicon_now)

void msel_swap_list(void *c, const char *label, int track, const signed char *rows, int n, int at, int mine,
                    const char *stock_name)
{
    static const char *names[NI] __attribute__((section(".data")));
    inames_now();
    for (int i = 0; i < NI; i++)
        names[i] = iname_now[i];
    names[0] = stock_name;
    title(c, "%s \x9b TRACK %d", (int)label, track + 1);
    sel_draw(c, rows, n, names, ICONS_NOW, at, mine, 0, 1, &msel_sset);
}

/* (2026-11-30, the User: "list items: can you make them all 2 columns as requested and discussed") a list of items
 * in MACHINE SEL's drawing, for the list popup and the FUNC + G filter list (csrc/waverider/popup.c): N entries, the
 * i-th NAME(i, ARG) and ICON(i, ARG) (no ICON, or 0: no icon, the name where it would be), AT the lit one (the value);
 * the title bar LABEL, the place ("3/13") and TAG (the lit entry's second text, or 0) */
static struct {
    msel_name_fn name;
    msel_icon_fn icon;
} gp __attribute__((section(".data")));

static int gp_ent(int i, int arg, const char **name, const u8 **icon)
{
    *name = gp.name(i, arg);
    *icon = gp.icon ? gp.icon(i, arg) : 0;
    return 0;
}

void msel_grid(void *c, const char *label, const char *tag, int n, int at, msel_name_fn name, msel_icon_fn icon,
               int arg)
{
    gp.name = name;
    gp.icon = icon;
    grid(c, n, at, -1, gp_ent, arg);
    fill(c, 0, 0, 127, 6, 0);
    D_TEXT(c, (const void *)F_TITLE, 62, 58, 2, "%.6s %d/%d %.11s", label, at + 1, n, tag ? tag : "");
    D_BADGE(c, 0, 57, 127, 63, -1);
}

static int f2s_up(void);                        /* FILTER 2 SEL (below) */
static void f2s_draw(void *c);

static int ls_live_type(u32 v);                 /* (below) the view's track's machine, from its sound */
static u32 ls_live_sound(u32 v);                /* (below) the view's track's live sound */

void msel_draw(void *c)
{
    u32 v = view();
    if (!v)
        return;
    if (f2s_up()) {                             /* FILTER 2 SEL over stock's filter page */
        f2s_draw(c);
        return;
    }
    int page = *(volatile int *)(v + V_PAGE) ? 1 : 0;
    int at = *(volatile int *)(v + V_CURSOR);
    /* (2026-12-12, the DN2's M9 round) the machine page marks the type the track's sound has now, not stock's +412: a
     * type changed under the list with no model change (a byte written by the debug channel) left +412 behind */
    int mine = page ? *(volatile int *)(v + V_FILTER) : ls_live_type(v);
    if (page) {                                 /* the filter page's own title (the machine page's is stock's) */
        title(c, "FILTER SEL \x9b TRACK %d", TRK_INDEX(TRK_OBJ(TRK_CUR())) + 1, 0);
        sel_draw(c, msel_frows, MSEL_FROWS, msel_fname, msel_ficon, at, mine, 1, 3, &msel_fset);
    } else {
        static s8 rows[2 * MSEL_LIST_MAX] __attribute__((section(".data")));   /* stock's rows (mlamp.c) */
        ml_unknown = mg_missing(ls_live_sound(v), mine);   /* (2.0 stage 3 item 8) the "?" row's "?NAME" */
        sel_draw(c, rows, msel_mrows_now(rows), msel_mname, msel_micon, at, mine, 0, 3, &msel_mset);
    }
}

/* the FX icons' one table (dnfw.waverider.msel FX_ICONS): the INSERT page's M.SEL box (ins.c), the FX overview
 * (csrc/inserts/ovw_draw.c) */
const u8 *msel_fx_icon(int type)
{
    if (ins_genie(type) && !ins_gbase(type))    /* (item 3) its lamp's icon, none without it */
        return ins_gicon(type);
    return type >= 0 && type < (int)(sizeof msel_iicon / sizeof msel_iicon[0]) ? msel_iicon[type] : 0;
}

/* the title bar's icon (csrc/inserts/ins.c ins_title_icon): KIND 1 a machine, 2 a filter, 3 an insert, 4 FILTER 2's TYPE
 * (2026-11-26: FILTER 2 SEL's icon for it, OFF's too); 0 none */
const u8 *msel_icon_of(int kind, int type)
{
    if (type < 0)
        return 0;
    if (kind == 4)
        return type < (int)(sizeof msel_f2icon / sizeof msel_f2icon[0]) ? msel_f2icon[type] : 0;
    if (kind == 1)
        return type < (int)(sizeof msel_micon / sizeof msel_micon[0]) && msel_mname[type] ? msel_micon[type] : 0;
    if (kind == 2)
        return type < (int)(sizeof msel_ficon / sizeof msel_ficon[0]) && msel_fname[type] ? msel_ficon[type] : 0;
    return kind == 3 ? msel_fx_icon(type) : 0;
}

static void ls_key(u32 code);                   /* LIVE SELECT (below) */

static void f2s_open_now(u32 v);
static void f2s_shut(void);

/* from rec.c smp_ui_pop, every key item: FUNC + SYN while MACHINE SEL is up becomes stock's RIGHT / LEFT
 * (its own page switch), the press and its release; -> 1 when the item was changed (its code at it[7]), 2 when it is
 * dropped (2026-11-25: FUNC + SYN cycles the machines -> the filters -> FILTER 2 SEL -> the machines: on the filters it
 * opens ours, stock never sees it; on ours, ours closes and stock is handed LEFT) */
#define TOOK_DROP 0xFF

/* 2.0 (mlamp.c): FUNC + UP / DOWN on stock's machine or filter page: the first row of the lamp before / after the
 * cursor's. Stock's cursor (+420) is put one row short of it and stock is handed its own UP / DOWN (FUNC's bit taken
 * off), which steps onto it, scrolls and draws as ever (0x4005baca: +420 moved, dividers stepped over); no lamp
 * there: the press dropped. Its release goes the same way. -> as msel_key */
static int mk_jump(u8 *it, u32 code, int down)
{
    static int took __attribute__((section(".data"))) = 0;   /* 0, the code handed on, or TOOK_DROP */
    u32 v = view();
    if (down && smp_func_held && v && !f2s_up()) {
        static s8 rows[2 * MSEL_LIST_MAX] __attribute__((section(".data")));
        int page = *(volatile int *)(v + V_PAGE) ? 1 : 0, at = *(volatile int *)(v + V_CURSOR);
        int n = page ? MSEL_FROWS : msel_mrows_now(rows);
        const s8 *r = page ? msel_frows : rows;
        int d = code == K_UP ? -1 : 1, to = ml_jump(r, n, at, page ? &msel_fset : &msel_mset, d);
        if (to == at)
            took = TOOK_DROP;
        else {
            *(volatile int *)(v + V_CURSOR) = to - d;
            took = (int)code;
        }
    } else if (down || !took)
        return 0;
    int was = took;
    if (!down)
        took = 0;
    if (was == TOOK_DROP)
        return 2;
    it[11] &= (u8)~F_FUNC;
    return 1;
}

static void ls_moved(void);                     /* (below) a key that moves the cursor */

int msel_key(u8 *it, u32 code, int down)
{
    static int took __attribute__((section(".data"))) = 0;
    if (down && (code == K_YES || code == K_NO))
        ls_key(code);
    if (down && (code == K_UP || code == K_DOWN || code == K_LEFT || code == K_RIGHT))
        ls_moved();                           /* LIVE SELECT: then stock's YES / NO as ever */
    if (code == K_UP || code == K_DOWN)
        return mk_jump(it, code, down);
    if (code != K_SRC)
        return 0;
    u32 v = view();
    if (down && smp_func_held && v) {
        if (f2s_up()) {
            f2s_shut();
            took = K_LEFT;
        } else if (*(volatile int *)(v + V_PAGE)) {
            f2s_open_now(v);
            took = TOOK_DROP;
        } else
            took = K_RIGHT;
    } else if (down || !took)
        return 0;
    if (took == TOOK_DROP) {
        if (!down)
            took = 0;
        return 2;
    }
    it[4] = it[5] = it[6] = 0;
    it[7] = (u8)took;
    it[11] &= (u8)~F_FUNC;
    if (!down)
        took = 0;
    return 1;
}

/* LIVE SELECT (2026-11-12, the User: "preview/load the engine on the arrows, confirm and exit on YES, discard and
 * revert on NO"; a PERSONALIZE row, csrc/msel/live.c, default on). While it is on, in MACHINE SEL (both pages) and in
 * the FUNC + G filter list: the machine (filter) under the cursor is committed once the cursor has rested REST_MS
 * (as stock's YES commits it: 0x4005bb7e, 0x4005bbbe); YES commits what is still pending, then stock's YES closes
 * (the cursor's type is the track's by then); NO puts the type it had at the opening back through the same commit and
 * then the track's whole sound as it was, byte for byte (a commit resets the machine's or filter's parameters to their
 * defaults: measured in the 1.12 emulator, sound +70..+128), and stock's NO closes. Off: stock's YES and NO.
 * 2026-11-27 (the User: "if I navigate to another page and did not press YES, it should revert the engine/filter that
 * was active before"): a list that closes any other way (a page key, FUNC + TRIG, ...) with a preview committed since
 * its baseline puts back what NO puts back. The baseline is the opening, or the last YES that left the list open
 * (stock's rule: a new row picked stays), which makes what it picked the state a later close goes back to. A YES that
 * closes and NO revert nothing more (ls_dirty: a LIVE SELECT commit since the baseline). MACHINE SEL is closed when
 * its view is no longer in the screen's view list (view(): it stays there under FILTER 2 SEL, a [TRIG] key, the knob
 * popups), or when it shows another track; the model is kept from the opening (ls_model), as the view is gone. */
#define KIT_POINTER (*(u8 *volatile *)0x800052A0u)
#define SOUND_AT    52                          /* a track's sound: kit + 52 + 1163 t */
#define SOUND_LEN   1163
#define TICK        (*(volatile u32 *)0x466768B0u)   /* the panel module's tick, 0..4095: 120.0 a second on the unit
                                                      (measured 2026-11-14 on r5, docs/design/ui/live-select.md) */
#define TICK_MASK   0xFFFu
#define TICK_HZ     120                         /* the tick's rate on the unit (docs/design/ui/live-select.md) */
#define REST_MS     250                         /* the cursor rests this long before its machine is committed */
#define REST        ((REST_MS * TICK_HZ + 500) / 1000)   /* in ticks: 30, 250 ms (150 until now: 1.25 s) */
#define MACHINE_COMMIT ((u32 (*)(u32, int, int, int, int))0x40031880u)
extern u32 smp_machine_commit(u32 model, u32 track, u32 type, u32 a, u32 b);   /* csrc/sampler/rec.c */
#define TYPE_AT     ((int (*)(u32))0x4005B162u) /* the type under MACHINE SEL's cursor (stock's YES reads it) */
#define V_TRACK     128
#define V_MODEL     132

extern int vc_track_voices(u32 t);             /* rec.c: the track's VOICES (-1 without a pattern) */
extern void vc_set_track_voices(u32 t, int n);  /* ... set through the VOICE SETUP page's setter */
extern int live_on(void);                       /* live.c */
extern int f2_save(int t, u8 *out);             /* csrc/filter2/f2.c: track T's FILTER 2 field (-> its length, -1 none) */
extern void f2_restore(int t, const u8 *v, int n);
extern int f2_sel_row(int t);                   /* ... track T's FILTER 2 SEL row (0 OFF) */
extern int f2_sel_pick(int t, int row);         /* ... set to TYPE ROW -> 1 when it changed */
extern int f2_visible(void);                    /* ... FILTER 2's pages up */
extern void wish_copy(u32 dst, u32 src);        /* csrc/wishes/table.c: DST's wishes record made SRC's (none: none) */

static u8 ls_sound[SOUND_LEN] __attribute__((section(".data")));
static u8 *ls_at __attribute__((section(".data"))) = 0;     /* the saved track's sound (0: none saved) */
static int ls_type __attribute__((section(".data"))) = 0;    /* its machine and filter when saved */
static int ls_filter __attribute__((section(".data"))) = 0;
static int ls_track __attribute__((section(".data"))) = 0;
static int ls_voices __attribute__((section(".data"))) = -1;  /* v0.79: its track's VOICES when saved (-1 none) */
static u32 ls_model __attribute__((section(".data"))) = 0;   /* the saved track's model (the view's +132 when saved) */
static int ls_dirty __attribute__((section(".data"))) = 0;   /* a LIVE SELECT commit since the save: a close reverts */
static int ls_again __attribute__((section(".data"))) = 0;   /* YES pressed: saved again on the next pass if still up */
static u8 ls_f2[32] __attribute__((section(".data")));       /* the track's FILTER 2 field when saved (2026-11-25; f2.c
                                                              * f2_save copies up to its V_N, 20 since 2026-11-26) */
static int ls_f2n __attribute__((section(".data"))) = -1;    /* its length, -1 none */
static u32 ls_v __attribute__((section(".data"))) = 0;       /* the MACHINE SEL view seen open */
static int ls_page __attribute__((section(".data"))) = 0, ls_cur __attribute__((section(".data"))) = 0;
static int ls_due __attribute__((section(".data"))) = 0;     /* a commit waiting for the rest */
static u32 ls_when __attribute__((section(".data"))) = 0;
static u32 ls_mono __attribute__((section(".data"))) = 0, ls_tick __attribute__((section(".data"))) = 0;
u32 ls_commits __attribute__((section(".data"))) = 0;        /* the checks read these */
u32 ls_reverts __attribute__((section(".data"))) = 0;
u32 ls_stock_moves __attribute__((section(".data"))) = 0;    /* cursor moves of stock's own, not previewed */

static u32 ls_now(void)                         /* the tick, unwrapped (every UI pass reads it) */
{
    u32 t = TICK;
    ls_mono += (t - ls_tick) & TICK_MASK;
    ls_tick = t;
    return ls_mono;
}

static void ls_copy(u8 *to, const u8 *from)
{
    for (int i = 0; i < SOUND_LEN; i++)
        to[i] = from[i];
}

static u8 *ls_sound_of(int track)
{
    return KIT_POINTER + SOUND_AT + SOUND_LEN * track;
}

static int ls_live_type(u32 v)
{
    return (int)(s8)ls_sound_of(TRK_INDEX(*(volatile u32 *)(v + V_TRACK)))[0xDE];
}

static u32 ls_live_sound(u32 v)
{
    return (u32)ls_sound_of(TRK_INDEX(*(volatile u32 *)(v + V_TRACK)));
}

/* (2026-12-12, the DN2's M9 round) a cursor move previews only when the User moved it: a key that moves it, or a knob,
 * within MOVE_WINDOW. Stock moves it by itself too: at the opening, on a type no row has (a type with no genie: row 0,
 * FM TONE) after the view was seen, and on a model change; LIVE SELECT previewed that row (FM TONE committed, NO put
 * the type back) */
#define MOVE_WINDOW (TICK_HZ / 2)               /* 0.5 s in ticks */
static u32 ls_move_at __attribute__((section(".data"))) = 0;
static int ls_move_seen __attribute__((section(".data"))) = 0;   /* a moving input since the baseline */
static u32 ls_knobs __attribute__((section(".data"))) = 0;      /* rec.c smp_knob_n as last seen */
extern u32 smp_knob_n;                          /* rec.c: knob events, one each */

static void ls_moved(void)
{
    ls_move_at = ls_now();
    ls_move_seen = 1;
}

static int ls_users(u32 now)                    /* the cursor's move is the User's */
{
    return ls_move_seen && (int)(now - ls_move_at) <= MOVE_WINDOW;
}

/* the track's sound and types, as the list opens */
static void ls_save(int track, u32 model)
{
    ls_track = track;
    ls_model = model;
    ls_dirty = 0;
    ls_at = ls_sound_of(track);
    ls_copy(ls_sound, ls_at);
    ls_type = ls_at[0xDE];
    ls_voices = vc_track_voices((u32)track);
    ls_filter = FILTER_GET(model, track);
    ls_f2n = f2_save(track, ls_f2);
    wish_copy((u32)ls_sound, (u32)ls_at);      /* 1.0.1: its whole wishes record, keyed by our copy's address */
    ls_due = 0;
}

/* NO: the types back through stock's commits, then the sound as it was */
static void ls_revert(u32 model, u32 view)
{
    ls_due = 0;
    ls_dirty = 0;
    if (!ls_at || ls_at != ls_sound_of(ls_track))     /* no save, or another kit since: leave it */
        return;
    if (ls_at[0xDE] != ls_type) {
        if (view)
            *(volatile int *)(view + V_TYPE) = ls_type;
        MACHINE_COMMIT(model, ls_track, ls_type, 1, 1);
    }
    if (FILTER_GET(model, ls_track) != ls_filter) {
        if (view)
            *(volatile int *)(view + V_FILTER) = ls_filter;
        FILTER_COMMIT(model, ls_track, ls_filter, 1, 1);
    }
    ls_copy(ls_at, ls_sound);
    wish_copy((u32)ls_at, (u32)ls_sound);      /* 1.0.1: and its record as it was (the VOICES kept by rec.c vc_keep,
                                                * what a preview's commit reset or dropped) */
    if (ls_voices >= 0)                        /* v0.79: VOICES as they were (a preview on PERC set 1; stock's commit does not undo it) */
        vc_set_track_voices((u32)ls_track, ls_voices);
    f2_restore(ls_track, ls_f2, ls_f2n);       /* FILTER 2 as it was (its own record field, not the sound's bytes) */
    ls_reverts++;
}

/* MACHINE SEL: the cursor's type committed as stock's YES commits it (the view's own record first) */
static void ls_commit(u32 v)
{
    u32 model = *(volatile u32 *)(v + V_MODEL);
    int track = TRK_INDEX(*(volatile u32 *)(v + V_TRACK));
    int t = TYPE_AT(v);
    ls_due = 0;
    if (t < 0)
        return;
    if (*(volatile int *)(v + V_PAGE)) {
        if (t != *(volatile int *)(v + V_FILTER)) {
            *(volatile int *)(v + V_FILTER) = t;
            flt_commit(model, track, t, 1, 1);
            ls_commits++;
            ls_dirty = 1;
        }
    } else if (t != *(volatile int *)(v + V_TYPE)) {
        *(volatile int *)(v + V_TYPE) = t;
        smp_machine_commit(model, (u32)track, (u32)t, 1, 1);   /* (our wrapper of stock's: a sample kept, LEN, a
                                         * Monomachine machine's own start values; 2026-11-12, found by mnmdefaults) */
        *(volatile int *)(v + V_FILTER) = FILTER_GET(model, track);
        ls_commits++;
        ls_dirty = 1;
    }
}

static void fp_poll(void);
static void is_poll(void);

/* page.c wr_poll, every UI pass */
static void f2s_poll(void);

/* MACHINE SEL closed (or on another track) without YES or NO since its last commit: as NO, the view gone */
static void ls_closed(void)
{
    if (ls_dirty && live_on())
        ls_revert(ls_model, 0);
    ls_dirty = 0;
    ls_again = 0;
    ls_v = 0;
}

/* (2.0 stage 3 item 7's fix, 2026-12-14: S8's DN2 round, TRX-SD drawn in its lamp but never under the cursor) stock
 * builds MACHINE SEL's rows ONCE, in the view's constructor (0x4005b56e; the view made once and kept: inferred, as only
 * this fix made the emulator step pass):
 * ROW_BUILD clears the rows (+388..+392, 8 bytes each) and makes them from the list (0x4004d8b6's copy, which mgenie.c
 * keeps equal to msel_list). A machine genie that joined msel_list after that is drawn here but has no row of stock's.
 * So when stock's rows are fewer or more than msel_list makes, they are made again. At the opening, on the machine page,
 * the cursor goes on the track's type (stock's rule at the opening: its row, else row 0).
 * (2026-12-20, the User's DN2 on the 2.0 test build a47cc1d5: "cannot go past MONOMACHINE") that test ran only when the
 * list opened: stock's cursor stops at the last row it has (0x4005a92c: the count is +388..+392's), and with MACHINE SEL
 * already up when the lamps joined (mg_ready) its rows stayed the 28 of the built-in lamps (the last MONOMACHINE) while
 * the drawing showed the 45 of msel_list: TRX-SD, RIFT's lamp and OTHER drawn, never reached (step mselall). Now it runs
 * on every pass the list is up; made again then, the cursor stays on the type it was on (else the track's, else row 0).
 * -> 1 when the rows were made again */
#define ROW_BUILD ((void (*)(u32))0x4005B2C0u)
#define V_ROWS    388
#define ROW_BYTES 8u

static int rows_again(u32 v, int opening)
{
    static s8 rows[2 * MSEL_LIST_MAX] __attribute__((section(".data")));
    static u32 built_v __attribute__((section(".data"))) = 0;   /* the view and row count last made again: never again on */
    static int built_n __attribute__((section(".data"))) = -1;  /* every pass if stock's count still differs (its copy) */
    int n = msel_mrows_now(rows);
    u32 b = *(volatile u32 *)(v + V_ROWS), e = *(volatile u32 *)(v + V_ROWS + 4);
    if (e >= b && (e - b) / ROW_BYTES == (u32)n)
        return 0;
    if (!opening && built_v == v && built_n == n)
        return 0;
    built_v = v;
    built_n = n;
    int page = *(volatile int *)(v + V_PAGE);
    int was = page || opening ? -1 : TYPE_AT(v);    /* (stock's reader: -1 off its rows) */
    ROW_BUILD(v);
    if (page)
        return 1;
    int t = was >= 0 ? was : *(volatile int *)(v + V_TYPE), at = -1;
    for (int pass = 0; pass < 2 && at < 0; pass++, t = *(volatile int *)(v + V_TYPE))
        for (int i = 0; i < n; i++)
            if (rows[i] == t) {
                at = i;
                break;
            }
    *(volatile int *)(v + V_CURSOR) = at < 0 ? 0 : at;
    return 1;
}

void msel_poll(void)
{
    u32 now = ls_now();
    fp_poll();
    is_poll();
    f2s_poll();
    u32 v = view();
    if (!v) {
        if (ls_v)
            ls_closed();
        return;
    }
    int page = *(volatile int *)(v + V_PAGE), cur = *(volatile int *)(v + V_CURSOR);
    if (smp_knob_n != ls_knobs) {               /* a knob turned since the last pass */
        ls_knobs = smp_knob_n;
        ls_moved();
    }
    if (v == ls_v && TRK_INDEX(*(volatile u32 *)(v + V_TRACK)) != ls_track)
        ls_closed();                            /* (the list on another track: the old one's preview ends) */
    if (v != ls_v) {                            /* opened: the sound saved, whatever the setting */
        if (ls_v)
            ls_closed();
        rows_again(v, 1);                       /* (item 7's fix) stock's rows as msel_list's, before the baseline */
        page = *(volatile int *)(v + V_PAGE);
        cur = *(volatile int *)(v + V_CURSOR);
        ls_v = v;
        ls_page = page;
        ls_cur = cur;
        ls_move_seen = 0;
        ls_save(TRK_INDEX(*(volatile u32 *)(v + V_TRACK)), *(volatile u32 *)(v + V_MODEL));
        return;
    }
    if (rows_again(v, 0)) {                     /* (2026-12-20) the list changed while up: stock's rows made again, the
                                                 * cursor kept on its type; that move is no preview */
        cur = *(volatile int *)(v + V_CURSOR);
        ls_cur = cur;
        ls_due = 0;
    }
    if (ls_again) {                             /* a YES that left it open (a new row picked): the new baseline */
        ls_again = 0;
        ls_save(ls_track, ls_model);
    }
    if (page != ls_page) {                      /* the other page: its cursor is the track's own */
        ls_page = page;
        ls_cur = cur;
        ls_due = 0;
    } else if (cur != ls_cur) {
        ls_cur = cur;
        if (!page) {                            /* (the box about the machine the cursor rested on goes with it) */
            extern void lou_note_off(int t);
            lou_note_off(*(volatile int *)(v + V_TYPE));
        }
        if (ls_users(now)) {
            ls_due = live_on();
            ls_when = now + REST;
        } else {                                /* stock's own move: no preview, and none pending */
            ls_due = 0;
            ls_stock_moves++;
        }
    }
    if (ls_due && (int)(now - ls_when) >= 0)
        ls_commit(v);
}

/* from rec.c smp_ui_pop through msel_key: YES and NO while MACHINE SEL is up, before stock has them */
static void ls_key(u32 code)
{
    u32 v = view();
    if (!v || !live_on() || v != ls_v)
        return;
    if (code == K_YES) {
        if (ls_due)
            ls_commit(v);
        ls_save(ls_track, ls_model);            /* kept: a close from here goes back to this */
        ls_again = 1;                           /* (and to what stock's YES or FILTER 2 SEL's picks, if it stays) */
    } else if (code == K_NO)
        ls_revert(*(volatile u32 *)(v + V_MODEL), v);
}

/* FUNC + turn G on the FLTR page: the filter type's list (2026-11-25: on FILTER 2's pages, FILTER 2's: FLT2, its 12 rows,
 * the same keys and LIVE SELECT; a pick is FILTER 2 SEL's, f2.c f2_sel_pick) */
extern void wpop_modal(const char *label, int n, int cur, const char *(*name)(int, int), int arg, msel_icon_fn icon);
extern int smp_fb_open, smp_lst_open;           /* the folder browser, the sample list (over the page) */

static int fp_open __attribute__((section(".data"))) = 0;    /* 1 the filter types (FLT1), 2 FILTER 2's (FLT2) */
static int fp_at __attribute__((section(".data"))) = 0;      /* the lit row of msel_frows (FLT2: of msel_f2rows) */
static int fp_was __attribute__((section(".data"))) = 0;     /* the track's type when it opened */
static u32 fp_eat __attribute__((section(".data"))) = 0;     /* YES, NO, G pushed: taken, their repeats and release too */

static const char *fp_name(int i, int arg)
{
    return arg == 2 ? msel_f2name[msel_f2rows[i]] : msel_fname[msel_frows[i]];
}

static const u8 *fp_icon(int i, int arg)        /* (2026-11-30) the grid's icons: FILTER SEL's, FILTER 2 SEL's */
{
    return arg == 2 ? msel_f2icon[msel_f2rows[i]] : msel_ficon[msel_frows[i]];
}

static int fp_rows(void)
{
    return fp_open == 2 ? MSEL_F2ROWS : MSEL_FROWS;
}

static int fp_track(void)
{
    return TRK_INDEX(TRK_OBJ(TRK_CUR()));
}

static u32 fp_model(void)
{
    return TRK_CUR() + 0xF4u;
}

/* (2.0, plugins.md 7: "FUNC + G's filter popup", 2026-12-12) the list in the two columns, as FILTER SEL and FILTER 2 SEL:
 * the lamps left (the cursor's inverted), the cursor lamp's entries right, the track's own type a dot; the title bar
 * LABEL and the place ("3/13"). popup.c wpop_draw's list the user moves (ARG: fp_open, 1 FLT1, 2 FLT2) */
void msel_fp_draw(void *c, const char *label, int n, int at, int arg)
{
    if (arg == 2)
        ml_draw(c, msel_f2rows, MSEL_F2ROWS, msel_f2name, msel_f2icon, at, f2_sel_row(fp_track()), &msel_f2set);
    else
        ml_draw(c, msel_frows, MSEL_FROWS, msel_fname, msel_ficon, at, FILTER_GET(fp_model(), fp_track()), &msel_fset);
    fill(c, 0, 0, 127, 6, 0);
    D_TEXT(c, (const void *)F_TITLE, 62, 58, 2, "%.6s %d/%d", label, at + 1, n);
    D_BADGE(c, 0, 57, 127, 63, -1);
}

static int fp_due __attribute__((section(".data"))) = 0;      /* LIVE SELECT: a commit waiting for the rest */
static u32 fp_when __attribute__((section(".data"))) = 0;

/* the lit row's type committed, if it is not the track's already (FLT2: FILTER 2 SEL's pick, f2.c) */
static void fp_commit(void)
{
    int type = msel_frows[fp_at];
    fp_due = 0;
    if (fp_open == 2) {
        if (f2_sel_pick(fp_track(), msel_f2rows[fp_at])) {
            ls_commits++;
            ls_dirty = 1;
        }
        return;
    }
    if (type != FILTER_GET(fp_model(), fp_track())) {
        flt_commit(fp_model(), fp_track(), type, 1, 1);
        ls_commits++;
        ls_dirty = 1;
    }
}

/* PICK: YES, G pushed, FUNC let go (the lit type); DISCARD: NO; OTHER: another key or knob (stock: as it was;
 * LIVE SELECT: as NO when a preview was committed, 2026-11-27) */
enum { DISCARD, PICK, OTHER };

static void fp_close(int how)
{
    int type = msel_frows[fp_at];
    if (live_on()) {
        if (how == DISCARD || (how == OTHER && ls_dirty))
            ls_revert(fp_model(), 0);
        else if (how == PICK && fp_due)
            fp_commit();
        fp_due = 0;
        ls_dirty = 0;
    } else if (how == PICK && fp_open == 2)
        f2_sel_pick(fp_track(), msel_f2rows[fp_at]);
    else if (how == PICK && type != fp_was)
        flt_commit(fp_model(), fp_track(), type, 1, 1);
    fp_open = 0;
    wpop_modal(0, 0, 0, 0, 0, 0);
}

int msel_fp_open(void)                          /* the FLT1 / FLT2 list is up (f2_page.c: FILTER 2's pages close after it) */
{
    return fp_open;
}

/* msel_poll, every UI pass: a resting cursor's type committed (LIVE SELECT) */
static void fp_poll(void)
{
    if (fp_open && fp_due && (int)(ls_mono - fp_when) >= 0)
        fp_commit();
}

static u32 fp_bit(u32 code)
{
    return code == K_YES ? 1u : code == K_NO ? 2u : code == K_PUSH_G ? 4u
           : code == K_UP ? 8u : code == K_DOWN ? 16u : code == K_LEFT ? 32u : code == K_RIGHT ? 64u : 0u;
}

/* the lit row D on, stopping at the ends (the knob, and the arrows: UP / DOWN one, LEFT / RIGHT a page, 2026-11-12, the
 * User: "up and down keys should navigate in the open list (whichever kind); left/right page one page up/down";
 * 2026-11-30, the grid: a page is a column, six); LIVE SELECT: committed once it rests */
static void fp_move(int d)
{
    int was = fp_at;
    fp_at += d;
    fp_at = fp_at < 0 ? 0 : fp_at >= fp_rows() ? fp_rows() - 1 : fp_at;
    if (fp_at != was && live_on()) {
        fp_due = 1;
        fp_when = ls_mono + REST;
    }
    wpop_modal(fp_open == 2 ? "FLT2" : "FLT1", fp_rows(), fp_at, fp_name, fp_open, fp_icon);
}

/* from rec.c smp_ui_pop, every item while no screen of ours is up: -> 1 when the item is the list's (dropped) */
static int isel_item(const u8 *it, u32 code, int down, int func_held);

static int f2s_item(const u8 *it, u32 code, int down, int func_held);

int flt_pop(const u8 *it, u32 code, int down, int func_held)
{
    if (!fp_open && f2s_item(it, code, down, func_held))    /* FILTER 2 SEL (below) */
        return 1;
    if (!fp_open && isel_item(it, code, down, func_held)) {  /* INSERT SEL (below) */
        extern void ins_func_push(void);
        ins_func_push();                        /* (FUNC's release after FUNC + A is no FUNC tap: ins.c) */
        return 1;
    }
    if (it[0] == IT_KEY && code >= K_TRIG1 && code < K_TRIG1 + 16u)
        return 0;                               /* a [TRIG] key: the list stays, the key does what it does (2026-11-12,
                                                 * the User: "should not close when I press one of the 16 track
                                                 * buttons"; with FUNC held that is stock's FUNC + TRIG) */
    if (it[0] == IT_KEY) {
        u32 b = fp_bit(code);
        if (fp_eat & b) {                       /* a key the list took: its repeats and its release */
            if (!down)
                fp_eat &= ~b;
            else if (fp_open && b >= 8u)        /* an arrow held: on it goes */
                fp_move(code == K_UP ? -1 : code == K_DOWN ? 1 : code == K_LEFT ? -ROWS : ROWS);
            return 1;
        }
        if (!fp_open || (!down && code != K_FUNC))
            return 0;
        if (code == K_FUNC) {                   /* FUNC let go: the pick (FUNC goes on to stock) */
            if (!down)
                fp_close(PICK);
            return 0;
        }
        if (b >= 8u) {                          /* an arrow: the list moves */
            fp_eat |= b;
            fp_move(code == K_UP ? -1 : code == K_DOWN ? 1 : code == K_LEFT ? -ROWS : ROWS);
            return 1;
        }
        if (b) {
            fp_eat |= b;
            fp_close(code != K_NO ? PICK : DISCARD);
            return 1;
        }
        fp_close(OTHER);                        /* another key: it does what it does */
        return 0;
    }
    if (it[0] != IT_KNOB)
        return 0;
    if (code != KNOB_G && (code != KNOB_LEVEL || !fp_open)) {   /* (2026-11-30: LEVEL/DATA moves it too) */
        if (fp_open)
            fp_close(OTHER);
        return 0;
    }
    if (!fp_open) {
        if (!func_held || smp_fb_open || smp_lst_open || msel_visible() || !ins_view_of(FLTR_VTABLE))
            return 0;
        fp_open = f2_visible() ? 2 : 1;         /* (2026-11-25) on FILTER 2's pages: FILTER 2's list, FLT2 */
        fp_was = fp_open == 2 ? f2_sel_row(fp_track()) : FILTER_GET(fp_model(), fp_track());
        fp_at = 0;
        for (int i = 0; i < fp_rows(); i++)
            if ((fp_open == 2 ? msel_f2rows[i] : msel_frows[i]) == fp_was)
                fp_at = i;
        fp_due = 0;
        ls_save(fp_track(), fp_model());        /* the sound as it was, for NO (LIVE SELECT) */
    } else {
        fp_move(kn_list_rows((s8)it[8]));   /* (2026-11-30) stock's SETTINGS rate, knob.h */
        return 1;
    }
    kn_list_open();                   /* (the first turn opens it: its knob taken up as one left alone) */
    wpop_modal(fp_open == 2 ? "FLT2" : "FLT1", fp_rows(), fp_at, fp_name, fp_open, fp_icon);
    return 1;
}

/* INSERT SEL (2026-11-20, the User: "same code/ui as filter and synth engine => coherence and less code"): the insert
 * types of the INSERT page's slot in MACHINE SEL's page, drawn by its code (sel_draw, cell), OFF then A-Z
 * (dnfw.waverider.msel fx_rows, as ins.c ORDER), each with its icon; the title "INSERT n > TRACK t". Stock has no view
 * for it, so the cursor and the keys are kept here, as stock's MachineListView keeps its (measured in the 1.12
 * emulator, 2026-11-20): UP / DOWN one row, stopping at the ends; LEFT / RIGHT the pages, here INSERT 1 and INSERT 2
 * (the INSERT page under it follows), stopping at the ends; on another page the cursor on that slot's own type.
 * Opened on an INSERT page by pushing A (M.SEL), or by FUNC + turning A (as FUNC + turning G opens the filter list on
 * FLTR). YES picks the row's type (stock's YES on MACHINE SEL) and closes, NO closes. With LIVE SELECT on, as MACHINE
 * SEL: the type under a cursor that has rested REST_MS is picked, YES picks what is still pending, NO puts both slots
 * back as they were when it opened. A pick is M.SEL's own (ins.c ins_isel_pick: MIX 0, AUTO OFF). Knob A moves the
 * cursor too; the other knobs do nothing while it is up. A [TRIG] key and FUNC go on as ever; any other key closes it
 * and does what it does. */
#define K_ENC_A   41                            /* encoder A pushed; the eight: 41..48 */
extern int ins_visible(void);
extern int ins_isel_type(int j);
extern void ins_isel_pick(int j, int type);
extern void ins_isel_keep(void);
extern int ins_isel_back(void);
extern void ins_isel_show(int j);
extern int ins_up;
extern int smp_overlay_dirty;
extern u32 smp_key_seq, smp_ui_seq;             /* rec.c: a key's order (the knob popup goes on a key) */

int isel_open __attribute__((section(".data"))) = 0;      /* the checks read these three */
int isel_slot __attribute__((section(".data"))) = 0;      /* 0, 1: INSERT 1, 2 */
static int is_track __attribute__((section(".data"))) = 0;
int isel_at __attribute__((section(".data"))) = 0;        /* the cursor's row of irows_now */
static int is_due __attribute__((section(".data"))) = 0;      /* LIVE SELECT: a pick waiting for the rest */
static int is_live __attribute__((section(".data"))) = 0;     /* LIVE SELECT: a pick since it opened (a close puts back) */
static u32 is_when __attribute__((section(".data"))) = 0;
static u32 is_eat __attribute__((section(".data"))) = 0;      /* keys taken: their repeats and their release too */
u32 isel_opens __attribute__((section(".data"))) = 0;         /* the checks read these */
u32 isel_picks __attribute__((section(".data"))) = 0;

/* (2026-12-19, lou.c lou_poll) LIVE SELECT: the cursor of MACHINE SEL or INSERT SEL has moved and its row is not picked yet */
int msel_moving(void)
{
    return (ls_due && view() != 0u) || (is_due && isel_open);
}

static int is_row_of(int type)
{
    irows_build(ins_isel_type(isel_slot));
    for (int i = 0; i < irows_n; i++)
        if (irows_now[i] == type)
            return i;
    return 0;
}

int isel_up(void)
{
    if (isel_open && (!ins_visible() || ((ins_up - 1) & 1) != isel_slot || fp_track() != is_track)) {
        isel_open = 0;                            /* the page went, or another slot or track under it (2026-11-27: a */
        is_due = 0;                               /* preview picked is put back on the next pass, is_poll) */
    }
    return isel_open;
}

void isel_draw(void *c)
{
    title(c, "INSERT %d \x9b TRACK %d", isel_slot + 1, is_track + 1);
    irows_build(ins_isel_type(isel_slot));
    sel_draw(c, msel_irows_now(), irows_n, iname_now, ICONS_NOW, isel_at, ins_isel_type(isel_slot), isel_slot, 1,
             &msel_iset);
}

static void is_dirty(void)
{
    smp_overlay_dirty = 1;
}

static void is_pick(void)                       /* the cursor's type, if it is not the slot's already */
{
    is_due = 0;
    int type = isel_at >= 0 && isel_at < irows_n ? irows_now[isel_at] : 0;
    if (type != ins_isel_type(isel_slot)) {
        ins_isel_pick(isel_slot, type);
        isel_picks++;
        ls_commits++;
        is_live = 1;
    }
}

static void is_back(void)                       /* LIVE SELECT: both slots as when it opened, if a preview was picked */
{
    if (is_live && live_on() && ins_isel_back())
        ls_reverts++;
    is_live = 0;
}

static void is_open_now(void)
{
    is_back();                                  /* (one closed under it and not yet put back: first) */
    isel_open = 1;
    isel_slot = (ins_up - 1) & 1;
    is_track = fp_track();
    isel_at = is_row_of(ins_isel_type(isel_slot));
    is_due = 0;
    is_live = 0;
    ins_isel_keep();                            /* both slots as they are, for NO (LIVE SELECT) */
    kn_list_open();
    smp_key_seq = ++smp_ui_seq;                 /* the M.SEL knob's list popup goes, as on a key */
    isel_opens++;
    is_dirty();
}

static void is_close(int how)                   /* PICK (YES), DISCARD (NO), OTHER (another key: as NO when a
                                                 * preview was picked, 2026-11-27) */
{
    isel_open = 0;
    if (live_on()) {
        if (how == DISCARD && ins_isel_back())
            ls_reverts++;
        else if (how == OTHER)
            is_back();
        else if (how == PICK && is_due)
            is_pick();
    } else if (how == PICK)
        is_pick();
    is_due = 0;
    is_live = 0;
    is_dirty();
}

static void is_move(int d)                      /* the cursor D rows on, stopping at the ends */
{
    int was = isel_at;
    isel_at += d;
    isel_at = isel_at < 0 ? 0 : isel_at >= irows_n ? irows_n - 1 : isel_at;
    if (isel_at != was) {
        is_due = live_on();
        is_when = ls_mono + REST;
        is_dirty();
    }
}

static void is_page(int to)                     /* LEFT / RIGHT: the other slot, stopping at the ends (2026-11-28:
                                                 * INSERT 1 alone, INSERT 2 gone: nothing) */
{
    if (to == isel_slot || to > 0)
        return;
    is_due = 0;                                 /* (as MACHINE SEL's page switch: a pending pick dropped) */
    isel_slot = to;
    ins_isel_show(to);                          /* the INSERT page under it: that slot's */
    isel_at = is_row_of(ins_isel_type(to));
    is_dirty();
}

/* msel_poll, every UI pass: a resting cursor's type picked (LIVE SELECT) */
static void is_poll(void)
{
    if (!isel_up()) {
        if (is_live) {                          /* closed under it (the page, slot or track went): as NO */
            is_back();
            is_dirty();
        }
        return;
    }
    if (is_due && (int)(ls_mono - is_when) >= 0) {
        is_pick();
        is_dirty();
    }
}

static u32 is_bit(u32 code)
{
    return code == K_YES ? 1u : code == K_NO ? 2u : code == K_UP ? 4u : code == K_DOWN ? 8u : code == K_LEFT ? 16u
           : code == K_RIGHT ? 32u : code >= K_ENC_A && code < K_ENC_A + 8u ? 64u << (code - K_ENC_A) : 0u;
}

static int is_step(u32 code, int func_held)    /* UP / DOWN: a row; with FUNC (2.0, mlamp.c) to the next lamp's first */
{
    int d = code == K_UP ? -1 : 1;
    return func_held ? ml_jump(irows_now, irows_n, isel_at, &msel_iset, d) - isel_at : d;
}

/* from flt_pop, every item: -> 1 when the item is INSERT SEL's (dropped) */
static int isel_item(const u8 *it, u32 code, int down, int func_held)
{
    if (!isel_up()) {                           /* shut: push A, or FUNC + turn A, on an INSERT page opens it */
        if (!ins_visible() || smp_fb_open || smp_lst_open || msel_visible())
            return 0;
        if (it[0] == IT_KEY && code == K_ENC_A && down && !func_held && !(is_eat & is_bit(code))) {
            is_eat |= is_bit(code);
            is_open_now();
            return 1;
        }
        if (it[0] == IT_KNOB && code == 1 && func_held) {
            is_open_now();                      /* (the first turn opens it, as FUNC + G's list) */
            return 1;
        }
        if (it[0] == IT_KEY && !down && (is_eat & is_bit(code))) {
            is_eat &= ~is_bit(code);            /* the release of a key it took (closed since) */
            return 1;
        }
        return 0;
    }
    if (it[0] == IT_KNOB) {                     /* A and (2026-11-30) LEVEL/DATA: stock's SETTINGS rate */
        if (code == 1 || code == KNOB_LEVEL)
            is_move(kn_list_rows((s8)it[8]));
        return 1;
    }
    if (it[0] != IT_KEY || code == K_FUNC || (code >= K_TRIG1 && code < K_TRIG1 + 16u))
        return 0;                               /* a [TRIG] key, FUNC: as ever, the page stays */
    u32 b = is_bit(code);
    if (!down) {
        if (is_eat & b) {
            is_eat &= ~b;
            return 1;
        }
        return 0;
    }
    if (is_eat & b) {                           /* a held key's repeat: UP / DOWN step on */
        if (code == K_UP || code == K_DOWN)
            is_move(is_step(code, func_held));
        return 1;
    }
    if (!b) {
        is_close(OTHER);                        /* another key: it does what it does */
        return 0;
    }
    is_eat |= b;
    if (code == K_UP || code == K_DOWN)
        is_move(is_step(code, func_held));
    else if (code == K_LEFT || code == K_RIGHT)
        is_page(code == K_RIGHT);
    else if (code == K_YES || code == K_NO)
        is_close(code == K_YES ? PICK : DISCARD);
    return 1;                                   /* (an encoder's push: nothing) */
}

/* FILTER 2 SEL (2026-11-25, the User: "FILTER 2 like filter 1", worktrees/f2like1-scratch/design.md 1b): MACHINE SEL's
 * third page, FILTER 2's types (2026-11-26, the User: "the same as filter 1, plus OFF"): OFF, then filter 1's 11 filter
 * types with filter 1's names and icons in filter 1's list order (dnfw.waverider.msel f2_rows, wr_gen.h msel_f2*: the
 * rows' TYPEs, the names and icons by TYPE), drawn by MACHINE SEL's code (sel_draw, cell) over stock's view, which stays up on its filter page
 * underneath; its cursor and keys are kept here, as INSERT SEL's are. RIGHT on stock's filter page opens it (the item
 * dropped: stock never sees it), LEFT closes it (stock's filter page shows again), RIGHT on it does nothing (the end, as
 * stock stops at its ends); FUNC + SYN cycles the three pages (msel_key). UP / DOWN (and their repeats) one row,
 * stopping at the ends. YES: the row differs from the track's: picked, it stays (stock's rule); the same: it closes,
 * stock's cursor is put on the track's filter row and the YES goes on to stock, which then closes MACHINE SEL by its own
 * path. NO: LIVE SELECT's revert (ls_key, from msel_key: FILTER 2 back as well), then the NO goes on to stock. A [TRIG]
 * key, FUNC and the knobs go on as ever, it stays; any other key closes it and goes on. A pick writes FILTER 2's TYPE
 * (f2.c f2_sel_pick: the type's RES and G defaults when they mean something else). LIVE SELECT: the row under a cursor that rested REST_MS is picked, YES picks what
 * is pending. */
int f2sel_open __attribute__((section(".data"))) = 0;     /* the checks read these */
int f2sel_at __attribute__((section(".data"))) = 0;       /* the cursor's row (msel_f2rows: its TYPE) */
static int f2s_track __attribute__((section(".data"))) = 0;
static int f2s_due __attribute__((section(".data"))) = 0;     /* LIVE SELECT: a pick waiting for the rest */
static u32 f2s_when __attribute__((section(".data"))) = 0;
static u32 f2s_eat __attribute__((section(".data"))) = 0;     /* keys taken: their repeats and their release too */
u32 f2sel_opens __attribute__((section(".data"))) = 0;        /* the checks read these */
u32 f2sel_picks __attribute__((section(".data"))) = 0;

static int f2s_track_of(u32 v)
{
    return TRK_INDEX(*(volatile u32 *)(v + V_TRACK));
}

static int f2s_up(void)
{
    u32 v = view();
    if (f2sel_open && (!v || *(volatile int *)(v + V_PAGE) != 1 || f2s_track_of(v) != f2s_track)) {
        f2sel_open = 0;                         /* MACHINE SEL went, or its page or track changed under it */
        f2s_due = 0;
    }
    return f2sel_open;
}

static void f2s_draw(void *c)
{
    title(c, "FILTER 2 SEL \x9b TRACK %d", f2s_track + 1, 0);
    sel_draw(c, msel_f2rows, MSEL_F2ROWS, msel_f2name, msel_f2icon, f2sel_at, f2_sel_row(f2s_track), 2, 3,
             &msel_f2set);
}

static void f2s_open_now(u32 v)
{
    f2sel_open = 1;
    f2s_track = f2s_track_of(v);
    int ty = f2_sel_row(f2s_track);
    f2sel_at = 0;
    for (int i = 0; i < MSEL_F2ROWS; i++)       /* (2026-11-26) the rows in filter 1's list order: the track's TYPE's */
        if (msel_f2rows[i] == ty)
            f2sel_at = i;
    f2s_due = 0;
    kn_list_open();
    f2sel_opens++;
    is_dirty();
}

static void f2s_shut(void)                      /* closed, stock's filter page under it shows again */
{
    f2sel_open = 0;
    f2s_due = 0;
    is_dirty();
}

static int f2s_pick(void)                       /* -> 1 when FILTER 2's type changed */
{
    int changed = f2_sel_pick(f2s_track, msel_f2rows[f2sel_at]);
    f2s_due = 0;
    if (changed) {
        f2sel_picks++;
        ls_commits++;
    }
    is_dirty();
    return changed;
}

static void f2s_move(int d)
{
    int was = f2sel_at;
    f2sel_at += d;
    f2sel_at = f2sel_at < 0 ? 0 : f2sel_at >= MSEL_F2ROWS ? MSEL_F2ROWS - 1 : f2sel_at;
    if (f2sel_at != was) {
        f2s_due = live_on();
        f2s_when = ls_mono + REST;
        is_dirty();
    }
}

/* msel_poll, every UI pass: a resting cursor's row picked (LIVE SELECT) */
static void f2s_poll(void)
{
    if (f2s_up() && f2s_due && (int)(ls_mono - f2s_when) >= 0 && f2s_pick())
        ls_dirty = 1;                           /* (MACHINE SEL's: a close puts FILTER 2 back with the rest) */
}

static u32 f2s_bit(u32 code)
{
    return code == K_YES ? 1u : code == K_NO ? 2u : code == K_UP ? 4u : code == K_DOWN ? 8u : code == K_LEFT ? 16u
           : code == K_RIGHT ? 32u : 0u;
}

static int f2s_step(u32 code, int func_held)   /* UP / DOWN: a row; with FUNC (2.0, mlamp.c) to the next lamp's first */
{
    int d = code == K_UP ? -1 : 1;
    return func_held ? ml_jump(msel_f2rows, MSEL_F2ROWS, f2sel_at, &msel_f2set, d) - f2sel_at : d;
}

/* from flt_pop, every item: -> 1 when the item is FILTER 2 SEL's (dropped) */
static int f2s_item(const u8 *it, u32 code, int down, int func_held)
{
    u32 v = view();
    u32 b = it[0] == IT_KEY ? f2s_bit(code) : 0u;
    if (!f2s_up()) {                            /* shut: RIGHT on stock's filter page opens it */
        if (it[0] != IT_KEY || !v)
            return 0;
        if (code == K_RIGHT && down && !func_held && !(f2s_eat & b) && *(volatile int *)(v + V_PAGE) == 1) {
            f2s_eat |= b;
            f2s_open_now(v);
            return 1;
        }
        if (!down && (f2s_eat & b)) {
            f2s_eat &= ~b;                      /* the release of a key it took (closed since) */
            return 1;
        }
        return 0;
    }
    if (it[0] == IT_KNOB && code == KNOB_LEVEL) {   /* (2026-11-30) LEVEL/DATA: ours, at stock's SETTINGS rate (under
                                                 * it stock's filter page would move its own cursor) */
        f2s_move(kn_list_rows((s8)it[8]));
        return 1;
    }
    if (it[0] != IT_KEY || code == K_FUNC || (code >= K_TRIG1 && code < K_TRIG1 + 16u))
        return 0;                               /* the knobs A..H, a [TRIG] key, FUNC: as ever, it stays */
    if (!down) {
        if (f2s_eat & b) {
            f2s_eat &= ~b;
            return 1;
        }
        return 0;
    }
    if (f2s_eat & b) {                          /* a held key's repeat: UP / DOWN step on */
        if (code == K_UP || code == K_DOWN)
            f2s_move(f2s_step(code, func_held));
        return 1;
    }
    if (!b) {
        f2s_shut();                             /* another key: it does what it does */
        return 0;
    }
    if (code == K_NO) {                         /* (LIVE SELECT's revert ran in msel_key) on to stock: it closes */
        f2s_shut();
        return 0;
    }
    if (code == K_YES) {
        if (f2s_due)
            f2s_pick();                         /* LIVE SELECT: what is pending */
        if (msel_f2rows[f2sel_at] != f2_sel_row(f2s_track)) {
            f2s_eat |= b;
            f2s_pick();                         /* stock's rule: a new type picked, the list stays */
            return 1;
        }
        int ft = *(volatile int *)(v + V_FILTER), row = 0;
        for (int i = 0; i < MSEL_FROWS; i++)
            if (msel_frows[i] == ft)
                row = i;
        *(volatile int *)(v + V_CURSOR) = row;  /* stock's cursor on the track's filter: its YES closes (same type) */
        f2s_shut();
        return 0;
    }
    f2s_eat |= b;
    if (code == K_UP || code == K_DOWN)
        f2s_move(f2s_step(code, func_held));
    else if (code == K_LEFT)
        f2s_shut();
    return 1;                                   /* (RIGHT: the end, nothing) */
}

/* 90 WISHES EDIT (csrc/livectl/wedit.c): the track a DN2 list of ours or stock's is open on (MACHINE SEL with its pages, LIVE
 * SELECT and FILTER 2 SEL; the FUNC + G filter list; INSERT SEL), else 0xFF: a host edit of that track waits (reason 12) */
u32 msel_list_track(void)
{
    u32 v = view();
    if (v)
        return (u32)TRK_INDEX(*(volatile u32 *)(v + V_TRACK)) & 15u;
    if (fp_open)
        return (u32)fp_track() & 15u;
    if (isel_open)
        return (u32)is_track & 15u;
    return 0xFFu;
}
