/* The pages of RIFT's ten machines (2.0, the rift lamps; docs/design/dsp-load/rift-lamp.md "The pages"; the User,
 * 2026-12-19). Each control is a symbol that moves with its value, a choice its word in a box, the label under it in
 * stock's label font; while a knob turns (or SYN is held) its value stands in the label's place on a lit bar; a p-locked
 * cell is inverted, as stock's.
 *
 * The drawing code (sp .. line_glyph, the choice's box, LIGATURE's patch page), the value texts and the choices' knob
 * steps are RIFT's own: DN2-Rift by De-Pattern, AGPL-3.0 (src/dnfw/rift/LICENSE, NOTICE.md), csrc/sampler/smp_page.c and
 * fmt.c at the commit src/dnfw/rift/VENDOR.json records, put on this base's canvas and popups.
 *
 * What a page shows comes from two places: the machine's records, tops, defaults and choices' names from its lamp's
 * class 3 description (csrc/msel/mgenie.c mg_desc3: its format is unchanged); each control's symbol, real label and
 * middle from the base's table (dnfw.rift.pagetab, in wr_gen.h), by the type: RIFT's own types only, never a wide
 * machine's runtime type. A description with another count of knobs than the table's keeps stock's grid.
 *
 * Screen rows count from the top here (row r = canvas y 63 - r), as in RIFT's code. */
#include "wr_gen.h"
#include "../knobs/knob.h"

#ifndef RP_HOST                                         /* (test/rift_page_host.c gives its own) */
#define D_ __attribute__((section(".data")))
#define NO_JUMP_TABLE __attribute__((optimize("no-jump-tables")))
#define ONE_CALL __attribute__((noipa))
#define GET_VALUE  ((int (*)(void *, u32, u8 *))0x4006538E)         /* (view, id, &flag): flag: p-locked */
#define LABEL_TEXT ((void (*)(void *, u32, int, int, int, int, const char *, const char *, ...))0x40115948)
#define RECORD_FMT(id) (*(void **)(REC_BASE + 60u * (id) + 0x34u))
#define SOUND_SLOT(id) ((u32)((const int *)(REC_BASE + 60u * (id)))[1])
#define FRAMES_NOW (*(volatile u32 *)0x4058F8D4u)                   /* 1,500 a second */
#define KIT        (*(u8 *volatile *)0x800052A0u)
#define UI_TRACK   (*(volatile u8 *)0x42432A6Cu)
#define STEP_WORDS(id) ((u32 *)(0x4243425Cu + 68u * (id) + 8u))     /* stock's 0x400c257c: the record's kind (rift_steps) */
/* the canvas, as stock's 0x40113e70 reads it: +4 width, +8 height, +12 words a column, +16 the bits */
#define CV_W(c) (((const int *)(c))[1])
#define CV_H(c) (((const int *)(c))[2])
#define CV_STRIDE(c) (((const int *)(c))[3])
#define CV_BITS(c) (((u32 **)(c))[4])
#endif
#define LABEL_FONT 0x40291CA0u                          /* stock's cells' labels (csrc/waverider/widgets.h) */
#define SOUND_VALUES 0x14u
#define TRACK_SOUND(t) (KIT + 52u + 1163u * (t))

extern const u8 *mg_desc3(int t);                       /* csrc/msel/mgenie.c */
extern unsigned short mg3_word(int knob, int top);
extern int smp_values_held(void);                       /* rec.c: SYN held long: the pages show their values */
extern int smp_knob_code, smp_knob_d, smp_func_held, smp_click;
extern u32 smp_knob_at, wr_draws;
extern void mv_knob(void *canvas, int x, int y, int w, u32 id, int lo, int hi);     /* csrc/modulation/moving.c */
extern void mxp_cell(int x0, int y0, u32 id);           /* csrc/matrix/routes_pop.c */
typedef const char *(*rp_name_fn)(int i, int arg);
typedef void (*rp_move_fn)(int d, int arg);
extern void wpop_offer_mv(int slot, const char *label, int n, int cur, rp_name_fn name, rp_name_fn tag, int arg,
                          rp_move_fn move);             /* csrc/waverider/popup.c */
extern int smp_param_put(u32 id, int value, int click); /* rec.c */

/* -- the machine --------------------------------------------------------------------------------------------------- */

static const u8 *rp_desc D_ = 0;                        /* the last rp_of's description */

static int rp_of(int t)                                 /* type T's place in the table (its description in rp_desc), or -1 */
{
    for (int g = 0; g < RP_N; g++)
        if (rp_type[g] == t) {
            const u8 *d = mg_desc3(t);
            rp_desc = d;
            return d && d[7] == rp_at[g + 1] - rp_at[g] ? g : -1;
        }
    return -1;
}

int rift_page_of(int t) { return rp_of(t) >= 0; }       /* page.c wr_grid3: type T's pages are drawn here */

static int act_type(void)
{
    u8 tr = UI_TRACK;
    return tr > 15 || !KIT ? -1 : (int)(signed char)TRACK_SOUND(tr)[0xDE];
}

static const u8 *kn_of(const u8 *d, int j) { return d + 24 + 10 * j; }          /* knob J's ten bytes */
static u32 rid_of(const u8 *d, int j) { return (u32)(kn_of(d, j)[6] | kn_of(d, j)[7] << 8); }
static int top_of(const u8 *d, int j) { return kn_of(d, j)[8] ? kn_of(d, j)[8] : 127; }
static int cho_of(const u8 *d, int j) { return kn_of(d, j)[9]; }

static const char *choice_of(const u8 *d, int j, int o) /* choice knob J's name O */
{
    const u8 *p = kn_of(d, d[7]);
    for (int k = 0; k < j; k++)
        p += 8 * cho_of(d, k);
    return (const char *)p + 8 * o;
}

static int knob_of(int top, int v)                      /* a record's 0..top -> the panel's 0..127 */
{
    v = v < 0 ? 0 : v > top ? top : v;
    return top == 127 ? v : (v * 254 + top) / (2 * top);
}

static int opt_of(int k, int n)
{
    int o = (k * n) >> 7;
    return o > n - 1 ? n - 1 : o;
}

static int view_knob(void *view, const u8 *d, int j, u8 *lock)          /* knob J as the view has it (a held trig's lock too) */
{
    *lock = 0;
    return knob_of(top_of(d, j), GET_VALUE(view, rid_of(d, j), lock) >> 8);
}

static int sound_knob(const u8 *d, int j)               /* ... as the active track's sound has it */
{
    const u8 *w = TRACK_SOUND(UI_TRACK) + SOUND_VALUES + 2u * SOUND_SLOT(rid_of(d, j));
    return knob_of(top_of(d, j), *w);
}

/* what the first knob decides about the names: JUNCTION's TYPE names O1..E8, LIGATURE's PATCH its blocks' settings */
static int sel_of(int t, int k)
{
    return t == RP_JNC_TYPE ? opt_of(k, RP_OWN_TYPES) : t == RP_LIG_TYPE ? opt_of(k, RP_LIG_NP) : 0;
}

int rift_names_sel(int t)                               /* page.c wr_names' key: the active track's */
{
    return (t == RP_JNC_TYPE || t == RP_LIG_TYPE) && rp_of(t) >= 0 ? sel_of(t, sound_knob(rp_desc, 0)) : 0;
}

/* RIFT v0.12: a LIGATURE settings knob's label from the wiring its PATCH plays: the block's number and its setting's
 * name for the block's type (4CUT, 4RES); an empty block "4---" */
static char lig_lab[RP_KNOBS][6] D_ = {{0}};

static int lig_type_ix(int p, int blk)
{
    int ty = (int)(lig_factory[p][2 * blk] & 0xFFu);
    for (int q = 0; q < RP_LIG_NT; q++)
        if (lig_types[q] == ty)
            return q;
    return -1;
}

static const char *lig_set_label(int p, int j)
{
    int blk = (j - 8) >> 1, ti = lig_type_ix(p, blk), n = 0;
    const char *nm = ti >= 0 ? lig_tset[ti][(j - 8) & 1] : "---";
    char *o = lig_lab[j];
    o[n++] = lig_bchar[blk];
    for (int q = 0; q < 4 && nm[q]; q++)
        o[n++] = nm[q];
    o[n] = 0;
    return o;
}

static const char *label_of(int g, int j, int sel)      /* control J's label, SEL as sel_of gives it */
{
    if (rp_type[g] == RP_JNC_TYPE && j >= RP_OWN_AT && j < RP_OWN_AT + RP_OWN_N)
        return rp_own_label[sel][j - RP_OWN_AT];
    if (rp_type[g] == RP_LIG_TYPE && j >= 8)
        return lig_set_label(sel, j);
    return rp_label[rp_at[g] + j];
}

const char *rift_label(int t, int j)                    /* mgenie.c mg_label: control J's real label, or 0 */
{
    int g = rp_of(t);
    return g >= 0 ? label_of(g, j, rift_names_sel(t)) : 0;
}

/* -- the value texts ----------------------------------------------------------------------------------------------- */

static int put(char *b, const char *s, int max)
{
    int n = 0;
    for (; n < max && s[n]; n++)
        b[n] = s[n];
    b[n] = 0;
    return n;
}

static int put_num(char *b, int v)                      /* 0..999 */
{
    int n = 0;
    if (v >= 100) b[n++] = (char)('0' + v / 100 % 10);
    if (v >= 10) b[n++] = (char)('0' + v / 10 % 10);
    b[n++] = (char)('0' + v % 10);
    b[n] = 0;
    return n;
}

static void gain_text(int k, char *b)                   /* CONTACT's and CHORUS's GAIN: 0 OFF, else (k - 96) x 12/31 dB */
{
    if (k <= 0) {
        put(b, "OFF", 3);
        return;
    }
    int t = (k - 96) * 120, neg = t < 0, n = 0;         /* tenths of a dB x 31 */
    t = ((neg ? -t : t) + 15) / 31;                     /* rounded to a tenth */
    if (t)
        b[n++] = neg ? '-' : '+';
    n += put_num(b + n, t / 10);
    b[n++] = '.';
    put_num(b + n, t % 10);
}

static void knob_text(int g, const u8 *d, int j, int k, char *b)        /* knob J at K 0..127: at most 7 characters */
{
    int n = cho_of(d, j), f = rp_flag[rp_at[g] + j];
    if (f & RPF_UNUSED)
        put(b, "--", 2);
    else if (f & RPF_GAIN)
        gain_text(k, b);
    else if (n)
        put(b, choice_of(d, j, opt_of(k, n)), 7);
    else if ((f & RPF_MIDDLE) && k != 64) {
        b[0] = k > 64 ? '+' : '-';
        put_num(b + 1, k > 64 ? k - 64 : 64 - k);
    } else
        put_num(b, f & RPF_MIDDLE ? 0 : k);
}

/* a record's formatter is handed the value only, so one a knob: the knob of the machine on the active track */
static void rp_fmt(int j, int v, char *b)
{
    int g = rp_of(act_type());
    if (g < 0 || j >= rp_desc[7])
        put_num(b, (v >> 8) & 0xFF);
    else
        knob_text(g, rp_desc, j, knob_of(top_of(rp_desc, j), (v >> 8) & 0xFF), b);
}
#define RP_EACH(X) X(0) X(1) X(2) X(3) X(4) X(5) X(6) X(7) X(8) X(9) X(10) X(11) X(12) X(13) X(14) X(15) \
    X(16) X(17) X(18) X(19) X(20) X(21) X(22) X(23) X(24) X(25) X(26) X(27) X(28) X(29) X(30) X(31)
#define RP_DEF(j) static void rp_f##j(int v, char *b) { rp_fmt(j, v, b); }
#define RP_REF(j) rp_f##j,
RP_EACH(RP_DEF)
static void (*const rp_fns[RP_KNOBS])(int, char *) = {RP_EACH(RP_REF)};
static void *rp_kept[RP_RECS] D_ = {0};                 /* the formatters found when ours went in */
static u8 rp_swapped D_ = 0;

/* page.c wr_names, around fmt.c smp_formats: T 0 before it (what was there goes back), the active track's type after it
 * (on one of RIFT's, its records read as its knobs do) */
void rift_formats(int t)
{
    if (rp_swapped)
        for (int k = 0; k < RP_RECS; k++)
            RECORD_FMT(rp_recs[k]) = rp_kept[k];
    rp_swapped = 0;
    if (rp_of(t) < 0)
        return;
    for (int k = 0; k < RP_RECS; k++)
        rp_kept[k] = RECORD_FMT(rp_recs[k]);
    for (int j = 0; j < rp_desc[7]; j++)
        for (int k = 0; k < RP_RECS; k++)               /* (a record outside the list keeps its text: it is never put back) */
            if (rp_recs[k] == rid_of(rp_desc, j))
                RECORD_FMT(rp_recs[k]) = (void *)rp_fns[j];
    rp_swapped = 1;
}

/* -- the knobs' steps ---------------------------------------------------------------------------------------------- */

/* 2026-12-19 (the DN2: JUNCTION's WARP turned ten times slower than the knob beside it). Stock turns FM Tone's ratio
 * offsets (208..211) and WAVETONE's OFS1, OFS2 (246, 250) by 1/256 a count: three words of the record's kind say so (+8
 * the pushed turn's multiplier, +12 its grid, +16 the knob step's table). On a RIFT machine these records are plain
 * knobs: they turn as a normal record does, with that record's own three words (257, WAVETONE's noise base).
 * rec.c smp_ui_pop calls this for every knob item, before stock handles it: only a knob's handling reads the words, so
 * they always fit the active track's machine, also when the track or its machine changed and no page was drawn since.
 * What stood there is kept when ours go in, and goes back.
 * (2026-12-20, docs/design/dsp-load/wide-40.md) A wide machine's knobs are plain knobs too: its fine records turn as 257 does
 * while a wide machine with its description is on the active track: 208..211 (FM Tone's ratio offsets, slots 58..61) and FM
 * DRUM's 264 STIM, 270 FOLD, 271 DEC A, 272 END (slots 26, 28, 33, 34; 6 counts moved them 6/256, scripts/emu_wide40.py).
 * No RIFT machine rides 211 or FM DRUM's: on a RIFT machine their words change for nothing read */
#define STEP_LIKE 257u
#define STEP_N 3
static const unsigned short rs_recs[] = {208, 209, 210, 211, 246, 250, 264, 270, 271, 272};
#define RS_RECS (sizeof rs_recs / sizeof rs_recs[0])
static u32 rs_kept[RS_RECS][STEP_N] D_ = {{0}};
static u8 rs_in D_ = 0;

void rift_steps(void)
{
    int t = act_type();
    u8 in = rp_of(t) >= 0 || (t >= (int)WIDE_FIRST && t < (int)(WIDE_FIRST + WIDE_N) && mg_desc3(t));
    if (in == rs_in)
        return;
    const u32 *like = STEP_WORDS(STEP_LIKE);
    for (u32 k = 0; k < RS_RECS; k++) {
        u32 *w = STEP_WORDS(rs_recs[k]);
        for (u32 i = 0; i < STEP_N; i++) {
            if (in)
                rs_kept[k][i] = w[i];
            w[i] = in ? like[i] : rs_kept[k][i];
        }
    }
    rs_in = in;
}

#define KNOB_FRESH 150u                                 /* 100 ms: the turn this write comes from (fmt.c) */
#define DETENTS 4                                       /* a choice: steps of the knob (RIFT's FSC_DETENTS) */

static int choice_word(int top, int n, int o)           /* the coarse value in the middle of choice O's knob range */
{
    int a = (o * 128 + n - 1) / n, b = ((o + 1) * 128 + n - 1) / n - 1;
    return mg3_word((a + b) / 2, top) >> 8;
}

/* fmt.c smp_quant: a knob (or a list's arrow) on sound S, a RIFT machine's, is about to write VALUE over OLD (words) in
 * record ID: -> the word to write, or -1 for a record that is not the machine's. Any other write (a load, a CC, MACHINE
 * SEL's defaults) goes as it comes. A choice moves one name every DETENTS steps, one a click with FUNC or an arrow; with
 * FUNC, FASCIA's TUNE goes by octaves, a knob with a middle to it and then to the end (RIFT's), a plain knob to the
 * machine's default (this base's rule, the User, 2026-12-10: as stock's plain knobs) */
int rift_quant(const u8 *s, int old, int value, u32 id)
{
    static const u8 oct[5] = {0, 32, 64, 96, 127};
    static int acc D_ = 0;
    static u32 acc_at D_ = 0, acc_id D_ = 0;
    int g = rp_of((signed char)s[0xDE]), j = 0;
    const u8 *d = rp_desc;
    if (g < 0)
        return -1;
    while (j < d[7] && rid_of(d, j) != id)
        j++;
    if (j == d[7])
        return -1;
    if (!smp_click && !kn_driving())
        return value;
    int n = cho_of(d, j), f = rp_flag[rp_at[g] + j], top = top_of(d, j), o = old >> 8;
    int func = !smp_click && smp_func_held && smp_knob_d && FRAMES_NOW - smp_knob_at <= KNOB_FRESH;
    if (n) {
        int dir = smp_click ? smp_click : func ? smp_knob_d : (value >> 8) - o;
        if (!dir)
            return value;
        if (!smp_click && !func && (dir > 8 || dir < -8))                       /* a jump: the choice it lands in */
            return choice_word(top, n, opt_of(knob_of(top, value >> 8), n)) << 8;
        dir = dir > 0 ? 1 : -1;
        if (!smp_click && !func) {
            u32 now = FRAMES_NOW;
            if (now - acc_at > 3000u || (acc > 0) != (dir > 0) || acc_id != id)         /* 2 s, or a turn back */
                acc = 0;
            acc_at = now;
            acc_id = id;
            acc += dir;
            if (acc > -DETENTS && acc < DETENTS)
                return old;                             /* not yet: the choice stays */
            acc = 0;
        }
        int c = opt_of(knob_of(top, o), n) + dir;
        return choice_word(top, n, c < 0 ? 0 : c > n - 1 ? n - 1 : c) << 8;
    }
    if (!func)
        return value;
    if (f & RPF_OCTAVE) {
        int to = o;
        for (int i = 0; i < 5; i++) {
            int k = oct[smp_knob_d > 0 ? i : 4 - i];
            if (smp_knob_d > 0 ? k > o : k < o) {
                to = k;
                break;
            }
        }
        return to << 8;
    }
    if ((f & RPF_MIDDLE) && top == 127)
        return (smp_knob_d > 0 ? (o < 64 ? 64 : 127) : (o > 64 ? 64 : 0)) << 8;
    int x = kn_func_rec(KN_REC_DEF, o, o, 0, top, mg3_word(kn_of(d, j)[5], top) >> 8);
    return x == o ? old : x << 8;
}

/* -- RIFT's drawing ------------------------------------------------------------------------------------------------ */

/* RIFT v0.19: a symbol is drawn in its 17 x 12 design and scaled to stock's 22 x 16: while gs_on, a design pixel (x, r)
 * inside the symbol at (gs_x, gs_r) fills its scaled block at (gs_X, gs_R) */
static int gs_on D_ = 0, gs_x D_ = 0, gs_r D_ = 0, gs_X D_ = 0, gs_R D_ = 0;
#define GS_W 17
#define GS_H 12
#define PX_X1 123                                       /* the last column ours (the page dots stand from 125) */
#define PX_R0 10                                        /* the first row under the title */

/* the canvas of the draw (rift_page_draw: 128 x 64 or nothing is drawn): its bits, its words a column. A page is some
 * hundreds of single pixels, and drawn at every step of a knob: a pixel is one word written, a rectangle a word a column */
static u32 *px_b D_ = 0;
static int px_s D_ = 0;

static void dot(int x, int r)                           /* a screen pixel lit: ours only */
{
    if ((unsigned)x > PX_X1 || (unsigned)(r - PX_R0) > 63u - PX_R0)
        return;
    int y = 63 - r;
    px_b[x * px_s + (y >> 5)] |= 0x80000000u >> (y & 31);
}

enum { R_CLEAR, R_LIT, R_INVERT };
static void rect(int x0, int r0, int x1, int r1, int how)       /* ... columns X0 .. X1, rows R0 .. R1 */
{
    x0 = x0 < 0 ? 0 : x0;
    x1 = x1 > PX_X1 ? PX_X1 : x1;
    r0 = r0 < PX_R0 ? PX_R0 : r0;
    r1 = r1 > 63 ? 63 : r1;
    if (r0 > r1)
        return;
    for (int w = 0; w < 2; w++) {
        int a = 63 - r1 - 32 * w, b = 63 - r0 - 32 * w;         /* its rows in the column's word W: bits A .. B */
        a = a < 0 ? 0 : a;
        b = b > 31 ? 31 : b;
        if (a > b)
            continue;
        u32 m = (0xFFFFFFFFu >> a) & (0xFFFFFFFFu << (31 - b)), *p = px_b + x0 * px_s + w;
        for (int x = x0; x <= x1; x++, p += px_s)
            *p = how == R_LIT ? *p | m : how == R_CLEAR ? *p & ~m : *p ^ m;
    }
}

/* a column's rows R .. as bits of M (bit 0: row R), lit, or cleared; the caller's rows are all on the page */
static void col(int x, int r, u32 m, int lit)
{
    if ((unsigned)x > PX_X1)
        return;
    u32 *p = px_b + x * px_s, hi = r < 32 ? m << r : 0, lo = r >= 32 ? m << (r - 32) : r ? m >> (32 - r) : 0;
    if (lit)
        p[1] |= hi, p[0] |= lo;
    else
        p[1] &= ~hi, p[0] &= ~lo;
}

static u32 gs_col[GS_W] D_ = {0};                       /* the symbol being drawn: its columns, each the scaled rows' bits */

static void gs_flush(void)                              /* ... onto the screen: design column K is 22 / 17 wide */
{
    static const u8 of[22] = {0, 1, 2, 3, 3, 4, 5, 6, 6, 7, 8, 9, 10, 10, 11, 12, 13, 13, 14, 15, 16, 16};
    for (int x = 0; x < 22; x++)
        if (gs_col[of[x]])
            col(gs_X + x, gs_R, gs_col[of[x]], 1);
    for (int k = 0; k < GS_W; k++)
        gs_col[k] = 0;
}

static void sp(int x, int r)
{
    static const unsigned short rows[GS_H] = {0x0001, 0x0002, 0x000C, 0x0010, 0x0020, 0x00C0, 0x0100, 0x0200, 0x0C00,
                                              0x1000, 0x2000, 0xC000};          /* design row K: its 16 / 12 rows */
    if (!gs_on) {
        dot(x, r);
        return;
    }
    unsigned lx = (unsigned)(x - gs_x), lr = (unsigned)(r - gs_r);
    if (lx >= GS_W || lr >= GS_H)
        return;
    gs_col[lx] |= rows[lr];
}

static void sline(int x0, int r0, int x1, int r1)
{
    int dx = x1 > x0 ? x1 - x0 : x0 - x1, sx = x0 < x1 ? 1 : -1;
    int dy = r1 > r0 ? r0 - r1 : r1 - r0, sy = r0 < r1 ? 1 : -1, e = dx + dy;
    for (int n = 0; n < 256; n++) {
        sp(x0, r0);
        if (x0 == x1 && r0 == r1)
            break;
        int e2 = 2 * e;
        if (e2 >= dy) { e += dy; x0 += sx; }
        if (e2 <= dx) { e += dx; r0 += sy; }
    }
}

static void shl(int x0, int x1, int r, int every)
{
    if (!every && !gs_on) {
        rect(x0, r, x1, r, R_LIT);
        return;
    }
    for (int x = x0; x <= x1; x += every ? every : 1)
        sp(x, r);
}

static void svl(int x, int r0, int r1, int every)
{
    if (!every && !gs_on) {
        rect(x, r0, x, r1, R_LIT);
        return;
    }
    for (int r = r0; r <= r1; r += every ? every : 1)
        sp(x, r);
}

static int slen(const char *t, int n) { int k = 0; while (k < n && t[k]) k++; return k; }

/* text in the 3 x 5 font, its top at row R, from column X; rows outside LO..HI are cut */
static void stext(int x, int r, const char *t, int n, int lit, int lo, int hi)
{
    u32 m = 31;
    for (int k = 0; k < 5; k++)
        if (r + k < lo || r + k > hi)
            m &= ~(1u << k);
    if (!m)
        return;
    for (int k = 0; k < n && t[k]; k++, x += 4) {
        unsigned g = (unsigned)(t[k] >= 'a' && t[k] <= 'z' ? t[k] - 32 : t[k]) - 32u;
        for (int b = 0; g < 64u && b < 3; b++)
            col(x + b, r, rp_font[g][b] & m, lit);
    }
}
#define TW(n) (4 * (n) - 1)

static int sin256(int x)
{
    static const signed char q[17] = {0, 12, 25, 37, 49, 60, 71, 81, 90, 98, 106, 112, 117, 122, 125, 126, 127};
    x &= 255;
    int s = x < 128 ? 1 : -1;
    x &= 127;
    int i = x < 64 ? x : 128 - x;                       /* 0..64 */
    int a = q[i >> 2], b = q[(i >> 2) + (i < 64 ? 1 : 0)];
    return s * (a + (b - a) * (i & 3) / 4);
}
static int cos256(int x) { return sin256(x + 64); }

/* RIFT v0.43: JUNCTION's icons move with the knob. CHARGE: a bolder stretch of the line travels through the symbol;
 * GROW: from 55 % to full size about its middle; SCATTER: its pixels thrown apart and gathered again; DEGRADE: worn away
 * to about half, then rebuilt. A pixel's own scatter and wear come from a fixed hash of its place */
static void jn_glyph(int b, int x, int r, int v)
{
    int m = jn_mode[b], band = v * 16 / 127;
    int amt = v < 64 ? v : 127 - v;                     /* SCATTER and DEGRADE: most at mid-turn, whole at both ends */
    for (int yy = 0; yy < 11; yy++) {
        unsigned row = jn_bmp[b][yy];
        for (int xx = 0; xx < 17; xx++) {
            if (!((row >> (16 - xx)) & 1u))
                continue;
            unsigned h = (unsigned)(xx * 73 + yy * 151 + b * 37) * 2654435761u >> 24;
            int px = x + xx, py = r + yy;
            if (m == 1) {                               /* GROW */
                int s = 70 + v * 58 / 127;              /* /128 */
                px = x + 8 + ((xx - 8) * s + (xx >= 8 ? 64 : -64)) / 128;
                py = r + 5 + ((yy - 5) * s + (yy >= 5 ? 64 : -64)) / 128;
            } else if (m == 2) {                        /* SCATTER (v0.46: each pixel lets go at its own point of the turn) */
                int t = (int)(h % 40u);
                if (amt > t) {
                    unsigned g = (unsigned)(xx * 29 + yy * 97 + b * 11) * 2246822519u >> 24;    /* its direction */
                    int d = 1 + (amt - t) / 10;
                    int sx = xx < 8 ? -1 : xx > 8 ? 1 : (g & 1u ? 1 : -1);
                    int sy = yy < 5 ? -1 : yy > 5 ? 1 : (g & 2u ? 1 : -1);
                    int k = (int)((g >> 2) % 3u);       /* out along x and y, x alone or y alone */
                    if (d > 3)
                        d = 3;
                    if (k != 2)
                        px += sx * d;
                    if (k != 1)
                        py += sy * ((d + 1) / 2);
                    if (px < x || px > x + 16 || py < r || py > r + 10)
                        continue;
                }
            } else if (m == 3) {                        /* DEGRADE */
                if ((int)(h & 127u) < amt)
                    continue;
            }
            sp(px, py);
            if (m == 0 && xx >= band - 1 && xx <= band + 1)
                sp(px, py + 1);                      /* CHARGE: the bolder stretch */
        }
    }
}

/* symbol G (LG_*), 17 x 12, its top left at (X, R), for a knob at V 0..127. (No jump table: cbuild's ColdFire check reads
 * one as code, csrc/waverider/md_page.c unit_text_of) */
NO_JUMP_TABLE static void line_glyph(int g, int x, int r, int v)
{
    static const signed char dots[22][2] = {{3, 2}, {11, 7}, {6, 9}, {14, 3}, {1, 6}, {9, 1}, {16, 8},
        {4, 10}, {12, 5}, {7, 4}, {15, 10}, {2, 8}, {10, 10}, {13, 1}, {5, 6}, {8, 7}, {0, 3}, {16, 5},
        {11, 2}, {3, 5}, {14, 7}, {6, 1}};
    static const signed char noise[17] = {0, 3, -2, 4, -1, 3, -4, 2, 1, -3, 4, -2, 0, 3, -1, -4, 2};
    static const unsigned char strc[9][7] = {{1, 3, 6, 8, 10, 13, 15}, {1, 3, 4, 7, 9, 12, 15},
        {1, 2, 4, 6, 9, 12, 15}, {1, 2, 4, 6, 8, 11, 15}, {1, 2, 4, 6, 8, 11, 15}, {1, 2, 4, 6, 8, 11, 15},
        {1, 2, 4, 6, 9, 11, 15}, {1, 2, 4, 6, 9, 12, 15}, {1, 2, 4, 8, 11, 13, 15}};
    int i, k, px = -1, pr = 0;
    switch (g) {
    case LG_TUNE: {
        int off = (((v - 64) * 48 / 128) % 4 + 4) % 4;
        shl(x, x + 16, r + 10, 0);
        for (k = -1; k < 6; k++) {
            int tx = x + 1 + 4 * k - off;
            if (tx >= x && tx <= x + 16)
                svl(tx, (k & 1) ? r + 7 : r + 5, r + 9, 0);
        }
        sp(x + 8, r + 1); shl(x + 7, x + 9, r + 2, 0); sp(x + 8, r + 3);
        break;
    }
    case LG_LEV: {
        int n = (v * 5 + 63) / 127;
        for (k = 0; k < 5; k++) {
            int bx = x + 1 + 3 * k, top = r + 10 - 2 * k - 2;
            if (k < n) { svl(bx, top, r + 10, 0); svl(bx + 1, top, r + 10, 0); }
            else svl(bx, top, r + 10, 2);
        }
        break;
    }
    case LG_DAMP:                                       /* v0.32: DAMP up, a shorter ring: DECAY's curve, the knob turned round */
        v = 127 - v;
        /* fall through */
    case LG_DECAY: {
        int tau16 = 16 + v * 224 / 127, a = 8 << 8, f = 256 - 4096 / tau16;
        for (i = 0; i <= 16; i++) {
            int rr = r + 10 - ((a + 128) >> 8);
            if (px >= 0) sline(px, pr, x + i, rr);
            px = x + i; pr = rr;
            a = a * f >> 8;
        }
        shl(x, x + 16, r + 11, 2);
        break;
    }
    case LG_ATTACK: {
        int a = 1 + v * 12 / 127;
        sline(x, r + 10, x + a, r + 1);
        shl(x + a, x + 16, r + 1, 0);
        break;
    }
    case LG_PULSE: {
        int w = (127 - v) * 6 / 127 + 1;
        shl(x, x + 16, r + 10, 2);
        for (i = -w; i <= w; i++) {
            int h = 8 * w * w / (w * w + 2 * i * i);
            if (h > 0) svl(x + 8 + i, r + 10 - h, r + 10, 0);
        }
        break;
    }
    case LG_DOTS: {
        int n = 6 + v * 16 / 127;
        for (k = 0; k < n; k++)
            sp(x + dots[k][0], r + dots[k][1]);
        shl(x, x + 16, r + 11, 4);
        break;
    }
    case LG_FM: case LG_SINE: case LG_RATE: case LG_FOLD: {
        for (i = 0; i <= 16; i++) {
            int ph = i * 16, y;
            if (g == LG_FM)
                y = 4 * sin256(ph + v * 123 * sin256(3 * ph) / (127 * 127)) / 127;
            else if (g == LG_RATE)
                y = 4 * sin256(ph * (1 + v * 3 / 127)) / 127;
            else if (g == LG_SINE)
                y = 4 * sin256(ph * (127 + v) / 127) / 127;
            else {
                int u = 4 * sin256(ph) * (127 + 3 * v) / (127 * 127);
                for (k = 0; k < 4 && (u > 4 || u < -4); k++)
                    u = u > 4 ? 8 - u : -8 - u;
                y = u;
            }
            int rr = r + 5 - y;
            if (px >= 0) sline(px, pr, x + i, rr);
            px = x + i; pr = rr;
        }
        break;
    }
    case LG_POS: {
        svl(x, r + 4, r + 9, 0); svl(x + 16, r + 4, r + 9, 0);
        shl(x, x + 16, r + 7, 0);
        int p = x + 1 + v * 14 / 127;
        sp(p, r + 3); shl(p - 1, p + 1, r + 2, 0); shl(p - 2, p + 2, r + 1, 0);
        break;
    }
    case LG_RAYS: {
        int cx = x + 8, cr = r + 5, n = 3 + v * 5 / 127, L = 1 + v * 2 / 127;
        sp(cx - 1, cr); sp(cx + 1, cr); sp(cx, cr - 1); sp(cx, cr + 1);
        for (k = 0; k < n; k++) {
            int a = k * 256 / n - 64;
            sline(cx + 3 * cos256(a) / 127, cr + 3 * sin256(a) / 127,
                  cx + (3 + L) * cos256(a) / 127, cr + (3 + L) * sin256(a) / 127);
        }
        break;
    }
    case LG_SPREAD:
        for (k = 0; k < 5; k++) {
            int dx = (k - 2) * (32 + v * 40 / 127) / 16, d = k > 2 ? k - 2 : 2 - k;     /* 2 apart at least */
            svl(x + 8 + dx, r + 3 + d, r + 10, 0);
        }
        break;
    case LG_NOISE:
        for (i = 0; i <= 16; i++) {
            int rr = r + 5 + noise[i] * (1 + v * 4 / 127) / 4;
            if (px >= 0) sline(px, pr, x + i, rr);
            px = x + i; pr = rr;
        }
        break;
    case LG_STRC: {
        const unsigned char *t = strc[(v * 8 + 63) / 127];
        shl(x, x + 16, r + 11, 2);
        for (k = 0; k < 7; k++)
            svl(x + t[k], r + 2 + k, r + 10, 0);
        break;
    }
    case LG_PIPE: {
        int h = 3 + v * 7 / 127;
        svl(x + 6, r + 10 - h, r + 10, 0); svl(x + 10, r + 10 - h, r + 10, 0);
        shl(x + 6, x + 10, r + 10 - h, 0); sp(x + 8, r + 12 - h);
        break;
    }
    case LG_BOW:
        shl(x, x + 16, r + 6, 0);
        sline(x + 2, r + 1 + v * 2 / 127, x + 14, r + 9 - v * 2 / 127);
        break;
    case LG_GAP: {                                      /* v0.25 SPALL: pairs of dots, the space between them growing */
        int gap = 1 + v * 6 / 127;
        for (i = 0; i <= 16; i += 2 + gap) {
            sp(x + i, r + 6);
            if (i + 1 <= 16) sp(x + i + 1, r + 6);
        }
        shl(x, x + 16, r + 11, 4);
        break;
    }
    case LG_CLMP: {                                     /* eight dots, even, gathering into two tight clumps */
        static const signed char ev[8] = {1, 3, 5, 7, 9, 11, 13, 15}, cl[8] = {3, 4, 5, 6, 10, 11, 12, 13};
        for (k = 0; k < 8; k++)
            sp(x + ev[k] + (cl[k] - ev[k]) * v / 127, r + 4 + (k & 1) * 3);
        shl(x, x + 16, r + 11, 4);
        break;
    }
    case LG_MEM: {                                      /* a phrase and its repeat: a loop bracket as long as MEM */
        int L = 3 + v * 13 / 127;
        static const unsigned char ph[8] = {0, 2, 3, 6, 8, 11, 12, 15};
        for (k = 0; k < 8; k++)
            svl(x + ph[k], r + 7, r + 9, 0);
        svl(x, r + 2, r + 4, 0);
        svl(x + L, r + 2, r + 4, 0);
        shl(x, x + L, r + 2, 0);
        break;
    }
    case LG_SIZE: {                                     /* one particle, wider with SIZE */
        int w = v * 7 / 127;
        shl(x + 8 - w, x + 8 + w, r + 5, 0);
        shl(x + 8 - w, x + 8 + w, r + 6, 0);
        sp(x + 8 - w - 1, r + 4); sp(x + 8 + w + 1, r + 4);
        sp(x + 8 - w - 1, r + 7); sp(x + 8 + w + 1, r + 7);
        shl(x, x + 16, r + 11, 4);
        break;
    }
    case LG_PEAK: {                                     /* a resonance: a narrow peak sliding along the spectrum */
        int pk = v * 16 / 127;
        for (i = 0; i <= 16; i++) {
            int d = i - pk, h = 36 / (4 + d * d);
            int rr = r + 10 - h;
            if (px >= 0) sline(px, pr, x + i, rr);
            px = x + i; pr = rr;
        }
        break;
    }
    default:
        if (g >= LG_JB0 && g < LG_JB0 + LG_JB_N) {
            jn_glyph(g - LG_JB0, x, r, v);
            break;
        }
        {                                               /* LG_ARC, v0.23: a one-pixel 270-degree ring at the page's own size
                                                         * and a pointer from its centre */
        enum { R = 7 };
        static u8 ring[97][2] D_ = {{0}};               /* its pixels from its centre, + R (worked out once: the sines of
                                                         * 97 angles a knob were most of a page's time) */
        static int ring_n D_ = 0;
        int cx = gs_X + 11, cr = gs_R + 7;
        if (!ring_n)
            for (k = 0; k <= 96; k++) {
                int a = 160 - 192 * k / 96, co = cos256(a), si = sin256(a);
                int qx = R + (R * co + (co < 0 ? -63 : 63)) / 127, qr = R - (R * si + (si < 0 ? -63 : 63)) / 127;
                for (i = 0; i < ring_n && (ring[i][0] != qx || ring[i][1] != qr); i++)
                    ;
                if (i == ring_n)
                    ring[ring_n][0] = (u8)qx, ring[ring_n++][1] = (u8)qr;
            }
        gs_on = 0;
        for (k = 0; k < ring_n; k++)
            dot(cx - R + ring[k][0], cr - R + ring[k][1]);
        int a = 160 - 192 * v / 127;
        sline(cx, cr, cx + (R - 1) * cos256(a) / 127, cr - (R - 1) * sin256(a) / 127);
        gs_on = 1;
        }
    }
}

/* -- the page ------------------------------------------------------------------------------------------------------ */

#define VALUE_SHOW 1500u                                /* a second of frames (smp_page.c) */
static int shows(int i)                                 /* place I shows its value: SYN held, or its knob just turned */
{
    return smp_values_held() || (smp_knob_code == i + 1 && FRAMES_NOW - smp_knob_at < VALUE_SHOW);
}

static const char *box_word(const char *name)           /* a choice's word in its box (four letters drawn) */
{
    for (int k = 0; k < RP_BOX_N; k++) {
        int q = 0;
        while (q < 7 && name[q] && rp_box[k][0][q] == name[q])
            q++;
        if (rp_box[k][0][q] == name[q])
            return rp_box[k][1];
    }
    return name;
}

static void label(void *c, int cx, int top, const char *t)      /* T in stock's label font, its five rows from row TOP */
{
    LABEL_TEXT(c, LABEL_FONT, cx, 63 - (top + 4), 1, 0, "XXXX", "%.6s", t);
}

/* a choice that changed scrolls its word in over 180 frames (120 ms); while one moves the screen is asked for again */
static u8 ln_opt[8] D_ = {0}, ln_old[8] D_ = {0};
static u32 ln_at[8] D_ = {0};
static int ln_key D_ = -1, ln_anim D_ = 0;
static u32 ln_draw_n D_ = 0xFFFFFFFFu;

int rift_wants_redraw(void)                             /* page.c wr_poll (37 a second at most) */
{
    return ln_anim && ln_draw_n == wr_draws;
}

static void choice_box(const u8 *d, int i, int j, int o, int cx, int r, int fresh)
{
    u32 now = FRAMES_NOW;
    if (fresh) {
        ln_opt[i] = ln_old[i] = (u8)o;
        ln_at[i] = now - 4096u;
    } else if (o != ln_opt[i]) {
        ln_old[i] = ln_opt[i];
        ln_opt[i] = (u8)o;
        ln_at[i] = now;
    }
    int bx = cx - 12;                                   /* 25 x 15, rows r .. r + 14 */
    shl(bx + 1, bx + 23, r, 0);
    shl(bx + 1, bx + 23, r + 14, 0);
    svl(bx, r + 1, r + 13, 0);
    svl(bx + 24, r + 1, r + 13, 0);
    const char *w = box_word(choice_of(d, j, o));
    u32 el = now - ln_at[i];
    int f = el < 180u ? (int)(el * 10u / 180u) : 10;
    if (f < 10) {
        const char *ow = box_word(choice_of(d, j, ln_old[i]));
        ln_anim = 1;
        stext(cx - TW(slen(ow, 4)) / 2, r + 5 - f, ow, 4, 1, r + 2, r + 12);
        stext(cx - TW(slen(w, 4)) / 2, r + 15 - f, w, 4, 1, r + 2, r + 12);
    } else
        stext(cx - TW(slen(w, 4)) / 2, r + 5, w, 4, 1, r + 2, r + 12);
}

/* the list popup of a choice (popup.c: offered as it is drawn, up while its knob turns; lists of four and more) */
static void *pop_view D_ = 0;

static const char *pop_name(int i, int j)
{
    int g = rp_of(act_type());
    return g >= 0 && j < rp_desc[7] && i < cho_of(rp_desc, j) ? choice_of(rp_desc, j, i) : "";
}

static void pop_move(int n, int j)                      /* the arrows: one name a click (rift_quant) */
{
    int dir = n > 0 ? 1 : -1;
    u8 flag;
    if (!pop_view || rp_of(act_type()) < 0 || j >= rp_desc[7])
        return;
    u32 id = rid_of(rp_desc, j);
    for (n = n < 0 ? -n : n; n > 0; n--)
        smp_param_put(id, GET_VALUE(pop_view, id, &flag) + dir * 0x100, dir);
}

/* (a call of its own, its column never known to the compiler: a fixed one is an index scaled by 8, which the V4e has not) */
ONE_CALL static int lit_at(void *c, int x, int y) { return (int)(CV_BITS(c)[x * CV_STRIDE(c) + (y >> 5)] >> (31 - (y & 31)) & 1u); }

/* RIFT v0.41: on CONTACT's and CHORUS's pages stock's SYN above the track's number reads FX, in stock's own 3 x 6 letters
 * (a filled box while TRK is held: FX cut out of it) */
static void fx_box(void *c)
{
    static const u8 fx[2][6] = {{7, 4, 6, 4, 4, 4}, {5, 5, 2, 2, 5, 5}};
    int filled = lit_at(c, 2, 48);
    rect(2, 15, 12, 20, filled ? R_LIT : R_CLEAR);
    for (int r = 0; r < 6; r++)
        for (int k = 0; k < 2; k++)
            for (int b = 0; b < 3; b++)
                if (fx[k][r] & (4 >> b))
                    rect(4 + 4 * k + b, 15 + r, 4 + 4 * k + b, 15 + r, filled ? R_CLEAR : R_LIT);
}

/* -- LIGATURE's PATCH page, RIFT v0.12: the wiring its PATCH plays. The grid: tiles 24 x 9 at x 4 + 30 col, rows 12, 24,
 * 36; a block's number and its type's four letters; an empty block dotted; the OUT block a second bar at its right.
 * Cables run from a block's right edge to the A (r + 2) or B (r + 6) port at another's left, along the gutters; one to an
 * earlier block or itself dotted. Below, two rows of four cells, each in its knob's place: an inverted three-letter name,
 * then the value. (Here PATCH picks one of RIFT's factory patches: its name's word, not a wiring's number) */
#define LG_X(col) (4 + 30 * (col))
#define LG_R(row) (12 + 12 * (row))

static void lig_tile(int p, int i, int is_out)
{
    int x0 = LG_X(i & 3), r = LG_R(i >> 2), ti = lig_type_ix(p, i), gap = ti < 0 ? 2 : 0;
    shl(x0, x0 + 23, r, gap);
    shl(x0, x0 + 23, r + 8, gap);
    svl(x0, r, r + 8, gap);
    svl(x0 + 23, r, r + 8, gap);
    stext(x0 + 2, r + 2, lig_bchar + i, 1, 1, 10, 63);
    if (ti >= 0)
        stext(x0 + 7, r + 2, lig_tshort[ti], 4, 1, 10, 63);
    if (is_out)
        svl(x0 + 25, r + 2, r + 6, 0);
}

static void lig_cable(int s, int d, int port)
{
    int sx = LG_X(s & 3) + 23, sr = LG_R(s >> 2) + 4;
    int dx = LG_X(d & 3), dr = LG_R(d >> 2) + (port ? 6 : 2);
    int gap = s >= d ? 2 : 0;
    if ((s >> 2) == (d >> 2) && (d & 3) == (s & 3) + 1) {
        sline(sx + 1, sr, dx - 1, dr);               /* (s < d here: never dotted) */
        return;
    }
    /* the channel: the gutter row above the destination's tile row; for the top row the one below it */
    int gx = LG_X(s & 3) + 27, hr = (d >> 2) ? LG_R(d >> 2) - 2 : LG_R(0) + 10, lx = dx - 3;
    shl(sx + 1, gx, sr, gap);
    svl(gx, sr < hr ? sr : hr, sr < hr ? hr : sr, gap);
    shl(gx < lx ? gx : lx, gx < lx ? lx : gx, hr, gap);
    svl(lx, hr < dr ? hr : dr, hr < dr ? dr : hr, gap);
    shl(lx, dx - 1, dr, gap);
}

static void lig_page(void *view, int g, const u8 *d)
{
    static const char nm[8][4] = {"PAT", "TUN", "FIN", "LF1", "LF2", "VSN", "DRV", "LEV"};
    u8 lk;
    int p = sel_of(RP_LIG_TYPE, view_knob(view, d, 0, &lk));
    const unsigned int *w = lig_factory[p];
    rect(0, PX_R0, PX_X1, 63, R_CLEAR);
    for (int i = 0; i < RP_LIG_NB; i++) {
        u32 w0 = w[2 * i], w1 = w[2 * i + 1];
        int sa = (int)(w0 >> 8 & 0xFF), sb = (int)(w0 >> 16 & 0xFF);
        if (lig_type_ix(p, i) < 0)
            continue;
        if (sa >= 1 && sa <= RP_LIG_NB && (w1 & 0xFF))
            lig_cable(sa - 1, i, 0);
        if (sb >= 1 && sb <= RP_LIG_NB && (w1 >> 8 & 0xFF))
            lig_cable(sb - 1, i, 1);
    }
    for (int i = 0; i < RP_LIG_NB; i++)
        lig_tile(p, i, i == (int)(w[2 * RP_LIG_NB] & 0xFF));
    for (int q = 0; q < 8; q++) {
        int x = 2 + 31 * (q & 3), r = q < 4 ? 47 : 56, k = view_knob(view, d, q, &lk);
        char vb[12];
        rect(x, r - 1, x + 12, r + 5, R_LIT);
        stext(x + 1, r, nm[q], 3, 0, 10, 63);
        knob_text(g, d, q, k, vb);
        stext(x + 14, r, q ? vb : box_word(vb), 4, 1, 10, 63);
        if (lk)
            rect(x + 13, r - 1, x + 30, r + 5, R_INVERT);
        mxp_cell(24 + 26 * (q & 3), q < 4 ? 27 : 0, rid_of(d, q));
    }
}

/* page PAGE of the active track's machine of type T. -> 0 not one of RIFT's (nothing drawn), 1 drawn, 2 drawn over the left
 * strip too (LIGATURE's PATCH page): no level meter on it */
int rift_page_draw(void *view, void *c, int t, int page)
{
    int g = rp_of(t);
    const u8 *d = rp_desc;
    if (g < 0)
        return 0;
    if (page < 0 || page >= d[6])
        page = 0;
    if (CV_W(c) != 128 || CV_H(c) != 64)                /* (stock's only one) */
        return 1;
    px_b = CV_BITS(c);
    px_s = CV_STRIDE(c);
    u8 lk;
    int first = view_knob(view, d, 0, &lk), sel = sel_of(t, first), key = t * 8 + page, fresh = key != ln_key;
    ln_key = key;
    ln_anim = 0;
    ln_draw_n = wr_draws;
    pop_view = view;
    if (t == RP_LIG_TYPE && page == 0) {
        wpop_offer_mv(0, label_of(g, 0, sel), cho_of(d, 0), opt_of(first, cho_of(d, 0)), pop_name, 0, 0,
                      pop_move);
        lig_page(view, g, d);
        return 2;
    }
    rect(20, PX_R0, PX_X1, 63, R_CLEAR);
    if (t == RP_FX_A || t == RP_FX_B)
        fx_box(c);
    for (int i = 0; i < 8 && 8 * page + i < d[7]; i++) {
        /* (v0.41) the cells 26 columns apart, centred on cx; the symbol's rows from r, the label's five from lb */
        int j = 8 * page + i, cx = 33 + 26 * (i & 3), r = i < 4 ? 12 : 39, lb = i < 4 ? 31 : 58;
        int k = view_knob(view, d, j, &lk), n = cho_of(d, j), o = n ? opt_of(k, n) : 0;
        u32 id = rid_of(d, j);
        const char *lab = label_of(g, j, sel);
        if (n) {
            choice_box(d, i, j, o, cx, r, fresh);
            wpop_offer_mv(i, lab, n, o, pop_name, 0, j, pop_move);
        } else {
            int own = t == RP_JNC_TYPE && j >= RP_OWN_AT && j < RP_OWN_AT + RP_OWN_N;
            gs_on = 1; gs_x = cx - 9; gs_r = r; gs_X = cx - 11; gs_R = r;
            line_glyph(own ? rp_own_glyph[sel][j - RP_OWN_AT] : rp_glyph[rp_at[g] + j], cx - 9, r, k);
            gs_flush();
            gs_on = 0;
        }
        if (shows(i) && !n) {                           /* the value in the label's place, on a lit bar */
            char vb[12];
            knob_text(g, d, j, k, vb);
            label(c, cx, lb, vb);
            if (!lk)
                rect(cx - 12, lb - 1, cx + 12, lb + 5, R_INVERT);
        } else
            label(c, cx, lb, lab);
        /* this base's heard-value line: in the free row between the symbol and the label (stock's cells have it on the row
         * above their label, which is this label's first) */
        mv_knob(c, cx - 8, 63 - (lb - 2), 21, id, 0, top_of(d, j) << 8);
        if (lk)                                         /* p-locked, its trig held: the cell inverted, as stock */
            rect(cx - 13, r - 1, cx + 12, lb + 5, R_INVERT);
    }
    return 1;
}
