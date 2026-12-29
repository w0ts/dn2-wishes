/* The SYN pages of our machines on the ColdFire: PERC (type 5, docs/design/machines/perc.md),
 * RESONATOR (6) and CZ (7). (v0.45: the TYPE cell of PING's filter page went with PING.)
 *
 * The layout is Tonverk's Wavefinder page (User Manual OS 1.4.1, p. 94), on a screen of
 * the same size, drawn with our own widgets: encoders A..D are a strip above a picture,
 * E..H a strip below it, and each control is its label with a small indicator, not a
 * dial. (Waverider, type 5 until v0.11, drew its wave there; PERC draws its machine's
 * name.) `docs/waverider-m7-pages.md`, "M8.1".
 *
 * Entered from `wr_grid` (dnfw.waverider.pages) in place of the stock grid
 * `0x40017428(view, canvas)`, on one of our tracks only. It keeps the grid's own
 * tail: the level meter on the left (`view->vtable[184]`) and the page dots on
 * the right (`0x4006598a`). The encoders, the value line in the header, p-locks
 * and SAVE/LOAD are untouched: they go through the page descriptor's record ids,
 * which stay WaveTone's.
 *
 * Coordinates are the canvas's own: 128 x 64, y counting up from the bottom
 * edge (the SYN page's blits place cell row 0 at y 34..51). The header takes
 * the top ten rows, the level meter and track box the left 18 columns.
 *
 * One subject: drawing the page. What the controls are is `wr_gen.h`, generated
 * from dnfw.waverider.pages.
 */
#include "wr_gen.h"
#include "../sampler/slice_select.h"

/* REC_BASE, LFO_LIVE, LFO_STRIDE: stock's parameter records and live LFO state (dnfw.waverider.pages; LFO4, which
 * moved them behind DN2_LFO4, was removed 2026-11-29). */

typedef unsigned int u32;
typedef unsigned char u8;

#define GET_VALUE  ((int (*)(void *, u32, u8 *))0x4006538E)   /* (view, id, &flag) */
#define SET_PIXEL  ((void (*)(void *, int, int, int))0x40113E70)  /* (canvas, x, y, on) */
#define TEXT       ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573C)
#define PAGE_COUNT ((int (*)(void *))0x400173CA)
#define PAGE_DOTS  ((void (*)(void *, void *, int, int, int))0x4006598A)
#define IS_DIRTY   ((int (*)(void *))0x4011D5D4u)               /* screen: a redraw due? */
#define SET_DIRTY  ((void (*)(void *))0x4011D5DEu)              /* screen: ask for one */
#define FRAMES_NOW (*(volatile u32 *)0x4058F8D4u)               /* 1,500 a second */
#define REC_REDRAW 60u                                          /* the recorder's: 25 a second */
#define PH_REDRAW 40u                                           /* v0.40: a playhead's, 37 a second at most */
#define FONT       0x44508ED8u                                  /* the grid's label font */
#define CENTRED    2                                            /* TEXT flag: x is the centre */

/* a parameter record: +8 min, +12 max, +16 default (TUN1: 0x400, 0x7c00, 0x4000) */
#define RECORD(id) ((const int *)(REC_BASE + 60u * (id)))

/* W2: the record's name pointers, as every stock reader takes them (0x401f83a4 +
 * 60 id, then +0x28 the long name, +0x30 the short one: getLongName 0x400365c8,
 * getShortName 0x400372da, and the eleven places that read +0x30 directly, among
 * them the LFO destination list's row label 0x40105e52) */
#define NAME_LONG(id)  (*(const char **)(REC_BASE + 60u * (id) + 0x28u))
#define NAME_SHORT(id) (*(const char **)(REC_BASE + 60u * (id) + 0x30u))
#define KIT_POINTER (*(unsigned char *volatile *)0x800052A0u)
#define UI_TRACK    (*(volatile u8 *)0x42432A6Cu)

/* 2026-11-09: the list popup (popup.c): a list place offered as it is drawn */
typedef const char *(*wpop_name_fn)(int i, int arg);
extern void wpop_offer(int slot, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg);
extern int wpop_slot_of(int x0, int y0);

/* the strips: four columns of 25 across x 22..121 */
#define COL0  22
#define COLW  25
#define TOP_LABEL_Y 46
#define TOP_BAR_Y   43
#define BOT_BAR_Y   9
#define BOT_LABEL_Y 1
#define BAR_HALF    10

/* the wave, and the position bar under it */
#define WAVE_X  24
#define WAVE_CY 28
#define WAVE_AMP 11
#define POS_Y   15
#define CURSOR_Y (POS_Y - 2)    /* the LFO's position cursor: under the bar (owner) */
#define MARK    3

#define WR_WIDTH 96              /* the picture's width, from WAVE_X */

static void refused_poll(void *screen);         /* (2026-12-19) below, at wr_page_draw */

/* is the active track one of ours? (pages.is_wr's test: the active track's sound,
 * [0x800052a0] + 52 + 1163 t, has machine type 5..12 at +0xDE) -> 1 PERC,
 * 2 RESONATOR, 3 CZ, 4..8 the sample machines (types 8..12, docs/design/sampling/sampler.md), 0 none */
static int act_type(void)                       /* the active track's machine type, -1 none */
{
    u8 t = UI_TRACK;
    unsigned char *kit = KIT_POINTER;
    return t > 15 || !kit ? -1 : (int)(signed char)kit[52u + 1163u * t + 0xDEu];
}

static int wr_active(void)
{
    int m = act_type();
    if (m > WR_STORED_LAST && m <= WR_TYPES_LAST)   /* (2026-12-18) a wide machine's type: type 50's Removed place */
        return WR_SLOT_KIND;
    return m >= 5 && m <= WR_TYPES_LAST ? m - 4 : 0;   /* v0.19: 13 SLICE; v0.26: the Monomachine's 14.. */
}

#if DN2_STOCK_UNITS
int wr_track_ours(void)                         /* the active track's machine is ours (md_page.c stu_fmt) */
{
    return wr_active() != 0;
}
#endif

/* v0.22: the LFOs' destination list (0x4003951e) asks each of the track's 101 slots'
 * record for its modulation mask (0x400dc472) and lists it if the LFO's bit is set. On a
 * track of ours, a WaveTone record our machine does not use (its name made "-" by
 * wr_names) answers 0, and is left out of the list. Every other record, and every other
 * track, as stock. */
#define STOCK_MASK ((u32 (*)(u32))0x400DC472u)

/* 2026-11-11 (owner: "Open 13 closed controls"; docs/design/modulation/modulation-more.md): the thirteen per-voice
 * records stock 1.12 ships with mask 0 are offered with an ordinary parameter's 0x1e00, to every
 * LFO and to MOD SETUP: PTIM, PORT, the amp envelope's DEL, MODE and RSET, and FM TONE's ATRG,
 * ARST, BTRG, BRST, PHRT, KSA, KSB1, KSB2. Only the list changes: the evaluator never reads the
 * mask, and on 1.11 the same thirteen, opened in the table, listed and modulated on the unit
 * (docs/research/parameters/modulation-mask.md, 2026-09-12). Every list goes through this lookup (the builder
 * 0x4003951e is the only reader of a non-DEST record's mask; the step code and the cascades read
 * the DEST records' bits 16..18 only). */
static const unsigned short wr_opened[] = {34, 35, 61, 73, 74, 221, 222, 224, 225, 226, 235, 236, 237};
#define WR_OPEN_MASK 0x1E00u

u32 wr_lfo_mask(u32 rec)
{
    if (rec >= 238u && rec <= 262u && wr_active()) {
        const char *sh = NAME_SHORT(rec);
        if (sh && sh[0] == '-' && sh[1] == 0)
            return 0;
    }
    u32 m = STOCK_MASK(rec);
    if (m == 0)
        for (unsigned k = 0; k < sizeof wr_opened / sizeof wr_opened[0]; k++)
            if (wr_opened[k] == rec)
                return WR_OPEN_MASK;
    return m;
}

/* TYPE's value (0..0x7f00) -> the machine, as the DSP reads it (dnfw.perc.program) */
static int perc_of(int v)
{
    v >>= 8;
    if (v < 0) v = 0;
    if (v > 127) v = 127;
    return (v * PERC_N) >> 7;
}

/* the machine the PERC page last read from TYPE (GET_VALUE, as the page draws it). v0.11
 * read the sound's target array instead, and on the instrument that did not follow TYPE:
 * every machine kept one set of names. */
static int perc_seen = 0;

/* v0.35: the names follow the ACTIVE track's TYPE, read from its sound in the kit (the value
 * word at +0x14 + 2 slot, as smp_quant reads and the setter writes it). perc_seen alone was
 * the last PERC page drawn: on a stock page (the LFO's), TRK to another PERC track left the
 * first track's names on the DEST list and the header (B10, a tester, v0.30+). The page
 * draw still reads its own view's TYPE (GET_VALUE). */
static int perc_type(void)
{
    u8 t = UI_TRACK;
    unsigned char *kit = KIT_POINTER;
    if (t > 15 || !kit)
        return perc_seen;
    return perc_of((int)*(volatile unsigned short *)(kit + 52u + 1163u * t + 0x14u + 2u * PERC_TYPE_SLOT));
}

/* While the active track is one of ours, WaveTone's records carry our names, so the LFO
 * and modulation destination lists, the LFO page's DEST field, the header's parameter
 * line and our own page all say what the record does on this machine; as soon as it is
 * not, the stock pointers go back. On a PERC track the parameters' names follow TYPE
 * (perc_short / perc_long). Only the two name pointers of the records in wr_named_ids are
 * written, and only on a change. The table is in RAM, and ACR0 (0x4007e020, set at
 * 0x40000564) leaves 0x40000000-0x47ffffff writable: its W bit is clear. */
static const char *stock_long[WR_NAMED];
static const char *stock_short[WR_NAMED];
static int names_on = -1;

/* the active track's Monomachine place (KIND as is_wr answers it): a host's (MONOMACHINE by ENGN, DRUM by TYPE,
 * 2026-11-20: the word of its SEL in the track's sound, as perc_type reads TYPE's) its choice's place (fmt.c
 * smp_formats), any other machine's own; -1 for any other kind */
int wr_mnm_mi(int kind)
{
    int mi = mnm_index(kind);
    u8 t = UI_TRACK;
    unsigned char *kit = KIT_POINTER;
    if (mnm_host(mi) < 0 || t > 15 || !kit)
        return mi;
    return mnm_live(mi, *(volatile unsigned short *)(kit + 52u + 1163u * t + 0x14u + 2u * mnm_slot[mnm_sel_j(mi)]));
}

static void wr_names(void)
{
    int on = wr_active();
    /* 2026-11-11: MONOMACHINE: one set of names an engine; 2026-11-20: every host's place (DRUM's types): a place
     * past the types' its own row (wr_extra_*), else the kind's. PERC's keys are negative (its machine's) */
    int mi = on > 1 ? wr_mnm_mi(on) : -1;
    int x = mi >= MNM_N0 ? mi - MNM_N0 : -1;
    int key = on == 1 ? -2 - perc_type() : on + 64 * (x + 1);
    /* (2026-12-14) a machine genie with its lamp in names its records itself (csrc/msel/mgenie.c mg_label); the lamp's
     * coming (mg_ready, at power-on) changes the names of the same kind, so it is part of the key */
    extern int mg_listed(int t);
    extern const char *mg_label(int t, unsigned int id);
    extern int rift_names_sel(int t);           /* (RIFT's pages, csrc/rift/page.c) */
    extern void rift_formats(int t);
    int ty = act_type(), genie = on > 1 && mg_listed(ty);
    if (genie)                                  /* (2026-12-18) its type too: the wide machines share one kind */
        key = (1 << 20) + ty + (rift_names_sel(ty) << 8);   /* (JUNCTION's TYPE, LIGATURE's PATCH name controls) */
    if (key == names_on)
        return;
    extern void smp_formats(int kind);
    rift_formats(0);                            /* (its value texts out before ours and stock's go in) */
    smp_formats(on);                            /* v0.15: the sample machines' value text */
    rift_formats(genie ? ty : 0);
    for (int k = 0; k < WR_NAMED; k++) {
        u32 id = wr_named_ids[k];
        if (names_on == -1) {                   /* the first call: keep the stock pointers */
            stock_long[k] = NAME_LONG(id);
            stock_short[k] = NAME_SHORT(id);
        }
        const char *l = on ? (x >= 0 ? wr_extra_long[x][k] : wr_named_long[on - 1][k]) : 0;
        const char *sh = on ? (x >= 0 ? wr_extra_short[x][k] : wr_named_short[on - 1][k]) : 0;
        if (on == 1)
            for (int j = 0; j < 8; j++)
                if (perc_param_ids[j] == id) {
                    l = perc_longs[perc_long[-2 - key][j]];
                    sh = perc_short[-2 - key][j];
                }
        const char *g = genie ? mg_label(ty, id) : 0;
        if (g)
            l = sh = g;                         /* (the description has one name a control: the label, both) */
        NAME_LONG(id) = l ? l : stock_long[k];
        NAME_SHORT(id) = sh ? sh : stock_short[k];
    }
    /* (RIFT's lamps) FM Tone's records a class 3 machine's knobs ride (msel.py mgenie3_c): its labels while it is on
     * the active track, the stock names otherwise */
    static const char *fm_long[MG3_FM_N];
    static const char *fm_short[MG3_FM_N];
    static u8 fm_kept;
    for (int k = 0; k < MG3_FM_N; k++) {
        u32 id = mg3_fm_ids[k];
        if (!fm_kept) {
            fm_long[k] = NAME_LONG(id);
            fm_short[k] = NAME_SHORT(id);
        }
        const char *g = genie ? mg_label(ty, id) : 0;
        NAME_LONG(id) = g ? g : fm_long[k];
        NAME_SHORT(id) = g ? g : fm_short[k];
    }
    fm_kept = 1;
    names_on = key;
}

/* (RIFT's lamps, option A) pages.py wr_grid: the active track's machine is a class 3 one -> its names (wr_names), and 1:
 * stock's grid draws its page from the descriptor mg3_page gave; 0 otherwise, and on RIFT's own machines (2026-12-19):
 * wr_page_draw draws their pages (csrc/rift/page.c) */
static void *method(void *obj, int offset);
int wr_grid3(void *view, void *canvas)          /* (pages.py wr_grid pushes the view and the canvas) */
{
    extern const unsigned char *mg3_active(void);
    extern int rift_page_of(int t);
    (void)canvas;
    if (!mg3_active())
        return 0;
    wr_names();
    extern int lou_type_refused(int t);
    int grid = !rift_page_of(act_type()) && !lou_type_refused(act_type());   /* (a refused one: wr_page_draw says so) */
    if (grid) {                                 /* (2.2) the CUST picker: which page the SRC knob's push finds up */
        extern void ssp_page_seen(int page);
        ssp_page_seen(((int (*)(void *))method(view, 132))(view));
    }
    return grid;
}

#if FLT_SETS
static void px(void *c, int x, int y);
/* 2026-11-10: the A2 filter machines (src/dnfw/engines/analog2/filters/pages.py; PING's mechanism, removed in v0.45): while
 * the active track's filter is one of them (types 7..11, the byte at sound+0xDF), Multi-Mode's and the
 * filter envelope's records whose meaning they change carry their names; the stock pointers go back
 * when it is not. The same mechanism as wr_names, on records it does not touch. */
static const char *flt_stock_long[FLT_NAMED];
static const char *flt_stock_short[FLT_NAMED];
static int flt_on = -2;   /* -2: not yet run */

/* the same records' formatters (the header's value as a knob turns, the SYN-held cells): in Hz, ms, %, the modes'
 * names (csrc/waverider/md_page.c mu_flt, dnfw.engines.units FLT_UNITS); stock's go back with the names */
extern const char *mu_flt(int w, int k);
static const unsigned short flt_fmt_ids[] = FLT_UNIT_IDS;
#define NFFMT ((int)(sizeof flt_fmt_ids / sizeof flt_fmt_ids[0]))
#define RECORD_FMT_AT(id) (*(void **)(REC_BASE + 60u * (id) + 0x34u))
static void *flt_stock_fmt[NFFMT];
static void flt_fmt(int w, int v, char *buf)
{
    int k = (v >> 8) & 0xFF;
    const char *t = mu_flt(w, k > 127 ? 127 : k);
    int n = 0;
    while (t && t[n] && n < 7) {
        buf[n] = t[n];
        n++;
    }
    buf[n] = 0;
}
#define FFN(w) static void flf##w(int v, char *b) { flt_fmt(w, v, b); }
FFN(0) FFN(1) FFN(2) FFN(3) FFN(4) FFN(5)
static void (*const flt_fmts[NFFMT])(int, char *) = {flf0, flf1, flf2, flf3, flf4, flf5};
_Static_assert(NFFMT == 6, "one formatter (flf0..flf5) a FLT_UNIT_IDS record");

/* 2026-11-26 (csrc/filter2/f2_page.c): while FILTER 2's page draws, the records' names and texts are its type's,
 * not filter 1's: wr_flt_as(filter type) for the draw, wr_flt_as(-2) after it (-2: the active track's filter again) */
static int flt_as_type = -2;

static int flt_set_of(int f)                    /* filter type F -> which of flt_filters it is, or -1 */
{
    for (int k = 0; k < FLT_SETS; k++)
        if (f == flt_filters[k])
            return k;
    return -1;
}

/* -> which of flt_filters the active track's filter is (0..FLT_SETS-1), or -1 */
static int flt_active(void)
{
    u8 t = UI_TRACK;
    unsigned char *kit = KIT_POINTER;
    if (flt_as_type != -2)
        return flt_set_of(flt_as_type);
    if (t > 15 || !kit)
        return -1;
    return flt_set_of((signed char)kit[52u + 1163u * t + 0xDFu]);
}

static void flt_names(void)
{
    int on = flt_active();
    if (on == flt_on)
        return;
    for (int k = 0; k < FLT_NAMED; k++) {
        u32 id = flt_named_ids[k];
        if (flt_on == -2) {                     /* the first call: keep the stock pointers */
            flt_stock_long[k] = NAME_LONG(id);
            flt_stock_short[k] = NAME_SHORT(id);
        }
        const char *l = on >= 0 ? flt_named_long[on][k] : 0;
        const char *sh = on >= 0 ? flt_named_short[on][k] : 0;
        NAME_LONG(id) = l ? l : flt_stock_long[k];
        NAME_SHORT(id) = sh ? sh : flt_stock_short[k];
    }
    for (int k = 0; k < NFFMT; k++) {
        if (flt_on == -2)
            flt_stock_fmt[k] = RECORD_FMT_AT(flt_fmt_ids[k]);
        RECORD_FMT_AT(flt_fmt_ids[k]) = on >= 0 ? (void *)flt_fmts[k] : flt_stock_fmt[k];
    }
    flt_on = on;
}

/* their MODE (record 38) cell as the mode's name (MOD2, 44, the second filter's until 2026-12-20), a dot a choice under it: record ID's value V (record
 * units) in filter set SET. -> the list popup's place (2026-12-10, the User: the two-column list "everywhere there is a
 * list of items"): at << 12 | n << 8 | set * FLT_TEXT_IDS + ti, or -1 (not a mode cell) */
static int flt_mode_draw(void *canvas, int x0, int y0, u32 id, int v, int set)
{
    int ti = -1;
    for (int k = 0; k < FLT_TEXT_IDS; k++)
        if (id == flt_text_ids[k])
            ti = k;
    if (ti < 0 || set < 0 || !flt_type_count[set][ti])
        return -1;
    for (int x = x0; x < x0 + 24; x++)
        for (int y = y0 + 8; y < y0 + 24; y++)
            SET_PIXEL(canvas, x, y, 0);
    const int *r = RECORD(id);
    int n = flt_type_count[set][ti], span = r[3] - r[2];
    v -= r[2];
    int at = span > 0 ? v * n / span : 0;     /* as the DSP: trunc(v / span * n), the top clamped */
    if (at < 0) at = 0;
    if (at >= n) at = n - 1;
    TEXT(canvas, FONT, x0 + 12, y0 + 14, CENTRED, "%.4s", flt_type_text[set][ti][at]);
    for (int j = 0; j < n; j++) {
        int cx = x0 + 12 + (2 * j - (n - 1)) * 3;
        px(canvas, cx, y0 + 10);
        if (j == at) {
            px(canvas, cx, y0 + 11);
            px(canvas, cx + 1, y0 + 10);
            px(canvas, cx + 1, y0 + 11);
        }
    }
    return at << 12 | n << 8 | (set * FLT_TEXT_IDS + ti);
}

/* the mode list's names (ARG & 0xFF: set * FLT_TEXT_IDS + ti, flt_mode_draw's) */
const char *wr_flt_mode_name(int i, int arg)
{
    arg &= 0xFF;
    return flt_type_text[arg / FLT_TEXT_IDS][arg % FLT_TEXT_IDS][i];
}

/* record value V (record units) of the mode list ARG moved D entries, to the middle of that entry's band (the DSP's
 * trunc(v / span * n), as drawn), the ends kept */
int wr_flt_mode_step(int arg, int v, int d)
{
    arg &= 0xFF;
    const int *r = RECORD(flt_text_ids[arg % FLT_TEXT_IDS]);
    int n = flt_type_count[arg / FLT_TEXT_IDS][arg % FLT_TEXT_IDS], span = r[3] - r[2];
    if (span <= 0 || n <= 0)
        return v;
    int at = (v - r[2]) * n / span + d;
    at = at < 0 ? 0 : at >= n ? n - 1 : at;
    return r[2] + ((span * (2 * at + 1) / (2 * n)) & ~0xFF);
}

typedef void (*wpop_move_fn)(int d, int arg);
extern void wpop_offer_mv(int slot, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg,
                          wpop_move_fn move);
extern int smp_param_put(u32 id, int value, int click);   /* rec.c */
static void *flt_pop_view = 0;

static void flt_pop_move(int d, int arg)        /* filter 1's MODE: the record, as its knob writes it */
{
    u8 flag;
    u32 id = flt_text_ids[(arg & 0xFF) % FLT_TEXT_IDS];
    if (flt_pop_view)
        smp_param_put(id, wr_flt_mode_step(arg, GET_VALUE(flt_pop_view, id, &flag), d), 0);
}

static void flt_cell(void *view, void *canvas, int x0, int y0, u32 id)
{
    u8 flag;
    int set = flt_active();
    int a = set >= 0 ? flt_mode_draw(canvas, x0, y0, id, GET_VALUE(view, id, &flag), set) : -1;
    if (a < 0)
        return;
    flt_pop_view = view;
    wpop_offer_mv(wpop_slot_of(x0, y0), NAME_SHORT(id), a >> 8 & 15, a >> 12, wr_flt_mode_name, 0, a & 0xFF,
                  flt_pop_move);
}

/* csrc/filter2/f2_page.c: the names and texts as filter type FTYPE's while FILTER 2's page draws (-2: back) */
void wr_flt_as(int ftype)
{
    flt_as_type = ftype;
    flt_names();
}

/* ... an ANALOG FILTER 2's MODE (38) cell, value V (record units), as its filter type FTYPE's; -> its list
 * popup's place (flt_mode_draw's), offered by FILTER 2's page with its own move */
int wr_flt_mode(void *canvas, int x0, int y0, u32 id, int v, int ftype)
{
    return flt_mode_draw(canvas, x0, y0, id, v, flt_set_of(ftype));
}
#else
void wr_flt_as(int ftype)
{
    (void)ftype;
}

int wr_flt_mode(void *canvas, int x0, int y0, u32 id, int v, int ftype)
{
    (void)canvas, (void)x0, (void)y0, (void)id, (void)v, (void)ftype;
    return -1;
}

const char *wr_flt_mode_name(int i, int arg)
{
    (void)i, (void)arg;
    return "";
}

int wr_flt_mode_step(int arg, int v, int d)
{
    (void)arg, (void)d;
    return v;
}
#endif

/* v0.22: the UI loop's draw of its screen (0x4011d60a(screen, canvas), at 0x4002e4ca),
 * then, while it is up, the RECORDER over all of it (rec.c, smp_page.c) */
#define SCREEN_DRAW ((void (*)(void *, void *))0x4011D60Au)
u32 wr_drawn_at __attribute__((aligned(4))) = 0;    /* the panel tick at the end of the last full draw */
void *wr_screen_obj __attribute__((aligned(4))) = 0;   /* v0.30: its views (rec.c) */
u32 wr_draws __attribute__((aligned(4))) = 0;   /* v0.40: the screen's draws (smp_page.c) */

/* 2026-11-22 (the User, an OS upgrade sent with the scope up: "UPGRADE OS NOW?" not shown, the scope drawn on top: "we
 * should make sure all our screens are not showing on top of the upgrade stuff for sure. bug!"). ONE check for every
 * screen of ours: a stock system dialog or state is up -- an OS upgrade arriving or being written (OsUpgradeState 1..3,
 * csrc/meter/quiet.c: its receiving screen, UPGRADE OS NOW?, PREPARING / ERASING), a stock question (ConfirmWindow:
 * SAVE ...?, UPGRADE OS NOW?), its SAVING bar or message (rec.c smp_question_up), the NAME screen (sn_up). While it is,
 * wr_screen draws nothing of ours over stock's frame, wr_poll draws nothing alone into the glass, and the overlays that
 * sit on top of a page close (the scope, the page keys' overviews, the big system meter); our own full pages (RECORDER,
 * browser, PERFORM, ...) are only hidden and come back when the dialog is gone. emu_dialogs.py proves it (gate step
 * `dialogs`). */
u32 wr_dialog_draws __attribute__((aligned(4))) = 0;   /* draws with a dialog up (the checks read it) */

/* 2026-11-25 (the User: "some of our page resist the screen saver. the paging dots remained while the rest of the
 * screen was off. sometime other parts"). Stock 1.12's screen saver: the UI loop (0x4002e322) counts idle passes at
 * UI+228; past the first time (UI+236) it dims the panel (state UI+232 = 1, 0x4011fb28: the whole glass), past the
 * second (UI+240) it pushes a TimeoutView(0) onto the screen's views (state 2; ctor 0x4010e9aa, vtable 0x40205c94,
 * draw 0x4010e6d0: a count of 0 fills all 128 x 64 black), and the first key takes it away. Everything of ours drawn
 * after stock's views (the page dots, the overlays, the lines drawn alone) showed on the black. So the saver counts as
 * a stock dialog. Read from the screen's own view list, as its draw 0x4011d60a walks it (the first node at +28, the
 * end at +20, the view at node+8, the next node at node+0): exact on the very pass a key takes the view away. The
 * screen is UI+64, the object wr_screen and wr_poll are handed. */
#define SAVER_VTABLE 0x40205C94u                /* TimeoutView's vtable (stock 1.12) */
#define SAVER_WALK   16                         /* views looked at, at most (the list holds a few) */
static int saver_ram(u32 a)
{
    return a >= 0x40000000u && a < 0x48000000u && !(a & 1u);
}

int wr_saver_up(void)
{
    u32 s = (u32)wr_screen_obj;
    if (!saver_ram(s))
        return 0;
    u32 end = s + 20u, n = *(volatile u32 *)(s + 28u);
    for (int k = 0; k < SAVER_WALK && n != end; k++) {
        if (!saver_ram(n))
            return 0;
        u32 v = *(volatile u32 *)(n + 8u);
        if (saver_ram(v) && *(volatile u32 *)v == SAVER_VTABLE)
            return 1;
        n = *(volatile u32 *)n;
    }
    return 0;
}

int wr_dialog_up(void)
{
    extern int mtr_upgrading(void), smp_question_up(void), sn_up(void);
    return mtr_upgrading() || smp_question_up() || sn_up() || wr_saver_up();
}

static void dialog_yield(void)                  /* our overlays closed, every "drawn alone next" buffer forgotten */
{
    extern void scope_yield(void), ovw_yield(void), mtr_yield(void), lc_msg_yield(void), jk_yield(void);
    scope_yield();
    ovw_yield();
    mtr_yield();
    lc_msg_yield();                             /* live control's MESSAGE (csrc/livectl/msg.c) */
    jk_yield();                                 /* live control's JANK page closes (csrc/livectl/jank.c, reason 4) */
}

void wr_screen(void *screen, void *canvas)
{
    wr_screen_obj = screen;
    wr_draws++;
    extern int rec_visible(void);
    extern void rec_screen_draw(void *canvas);
    extern int slc_visible(void);
    extern void slc_draw(void *canvas);
    extern int smp_fb_visible(void);
    extern void smp_fb_draw(void *canvas, int samp);
    extern int smp_samp_of(int track);
    extern unsigned int smp_samp_word(int track);
    extern int smp_list_visible(void);
    extern void smp_list_draw(void *canvas);
    extern void sl_screen(int phase, int covered);      /* parameter slides (csrc/slides) */
    extern void ins_title(void);
    extern void wpop_begin(void);
    extern void wpop_draw(void *canvas);
    int ttl_icon = 0;                           /* ins_title_icon drew this frame (again after stock's strip, below) */
    wpop_begin();                               /* the list popup: offered as the page draws */
    { extern void fxp_begin(void); fxp_begin(); }   /* the send pages' second page (csrc/fxpage) */
    { extern void vm_begin(void); vm_begin(); }     /* PARA on the VOICE menu's B (csrc/para) */
    ins_title();                                /* the FX key's page names (csrc/inserts) */
    sl_screen(0, 0);
    extern void mv_begin(void);
    mv_begin();                                 /* moving controls: this draw's cells (csrc/modulation) */
    { extern void mxp_draw_begin(void); mxp_draw_begin(); }   /* the routes popup: the page's places anew (csrc/matrix) */
    { extern void ldp_draw_begin(void); ldp_draw_begin(); }   /* the DEST popup: knob D anew (csrc/matrix/dest_pop.c) */
    extern void mv_end(void *canvas, int drew);
    int drew = (IS_DIRTY(screen) & 0xFF) != 0;  /* stock draws only when its byte is set (isDirty: move.b, %d0's low byte only) */
    SCREEN_DRAW(screen, canvas);
    if (wr_dialog_up()) {                       /* a stock dialog (v0.54: the NAME screen; 2026-11-22: every one, the OS
                                                 * upgrade's screens too): nothing of ours over it, nothing alone after */
        wr_dialog_draws++;
        dialog_yield();
        sl_screen(1, 1);
        mv_end(canvas, 0);                      /* moving controls: no line moves alone over it */
        { extern void scope_end(void *canvas, int clean); scope_end(canvas, 0); }
        { extern void mxp_end(void *canvas, int clean); mxp_end(canvas, 0); }
        { extern void mix_end(void *canvas, int clean); mix_end(canvas, 0); }
        { extern void ldp_end(void *canvas, int clean); ldp_end(canvas, 0); }
        { extern void ovw_end(void *canvas, int drew); ovw_end(canvas, 0); }
        wr_drawn_at = *(volatile u32 *)0x466768B0u;   /* the panel tick (wr_poll's turns) */
        return;
    }
    extern int tn_visible(void);                /* v0.61: TUNING (csrc/sampler/tune.c) */
    extern void tn_draw(void *canvas);
    extern void tn_kb_draw(void *canvas);
    extern int pf_visible(void);                /* v0.69: PERFORM (csrc/sampler/perf.c) */
    extern void pf_draw(void *canvas);
    extern int jk_visible(void);                /* 2026-11-25: live control's JANK page (csrc/livectl/jank.c) */
    extern void jk_draw(void *canvas);
    extern int cue_visible(void);               /* v1.0.1: the cue screen (csrc/cue/page.c) */
    extern void cue_draw(void *canvas);
    extern int gr_visible(void);                /* 2.2.0: the GROOVE page (csrc/groove/page.c) */
    extern void gr_draw(void *canvas);
    extern int ssp_visible(void);               /* (2.2) the CUST picker (csrc/srcsel/pick.c) */
    extern void ssp_draw(void *canvas);
    {   /* (2026-11-19: the scope covers TRIG page 2's SLD and SLEN too: E and F are its, not the slides') */
        extern int scope_visible(void);
        sl_screen(1, rec_visible() || slc_visible() || smp_fb_visible() || smp_list_visible() || scope_visible()
                     || tn_visible() || pf_visible() || jk_visible() || cue_visible() || gr_visible() || ssp_visible());
    }
    if (ssp_visible())                          /* (2.2) the CUST picker, over its machine's SYN page (pick.c) */
        ssp_draw(canvas);
    else if (cue_visible())                          /* v1.0.1: the cue screen while cue mode is held (csrc/cue/page.c) */
        cue_draw(canvas);
    else if (gr_visible())                      /* 2.2.0: the GROOVE page (csrc/groove/page.c) */
        gr_draw(canvas);
    else if (jk_visible())                      /* the JANK page, over SETTINGS (jank.c) */
        jk_draw(canvas);
    else if (pf_visible())                      /* v0.69: PERFORM (csrc/sampler/perf.c) */
        pf_draw(canvas);
    else if (tn_visible()) {                         /* (as REC and SLICE: no routes or DEST popup under it) */
        tn_draw(canvas);
        wpop_draw(canvas);                      /* 2026-12-01: its TUNE list (tune.c) */
    }
    else if (rec_visible())
        rec_screen_draw(canvas);
    else if (slc_visible())
        slc_draw(canvas);
    else if (smp_fb_visible())                  /* v0.25: the folder browser (ASSIGN SAMPLE) */
        { extern int smp_fb_browse;             /* (browse only: no track's sample to mark) */
          smp_fb_draw(canvas, smp_fb_browse ? 0 : (int)smp_samp_word(UI_TRACK)); }   /* v0.65: the whole word (its bank) */
    else if (smp_list_visible())                /* v0.25: the sample list, over the title bar too */
        smp_list_draw(canvas);
    else {
        extern int ins_visible(void);
        extern void ins_draw(void *canvas);
        extern void ins_dots(void *canvas);
        extern int scope_visible(void);
        extern void scope_draw(void *canvas);
        extern void scope_dots(void *canvas);
        extern int env2_visible(void);
        extern void env2_draw(void *canvas);
        extern int fpg_visible(void);
        extern void fpg_draw(void *canvas);
        extern int msel_visible(void);
        extern void msel_draw(void *canvas);
        extern int f2_visible(void);
        extern void f2_draw(void *canvas), f2_dots(void *canvas);
        if (msel_visible()) {                   /* MACHINE SEL in two columns (csrc/msel, 2026-11-11) */
            wpop_begin();
            msel_draw(canvas);
        } else if (ins_visible()) {             /* the per-track inserts' page (csrc/inserts) */
            wpop_begin();                       /* (the stock page under it offers nothing of ours) */
            ins_draw(canvas);
        } else if (scope_visible()) {           /* the oscilloscope, over stock's TRIG page (csrc/scope) */
            wpop_begin();
            scope_draw(canvas);
        } else if (fpg_visible()) {             /* (2.2.0) FOLLOW, the MOD key's last page (csrc/follow/page.c) */
            wpop_begin();
            fpg_draw(canvas);
        } else if (env2_visible()) {            /* AMP's ENV2 page (csrc/matrix/env2_page.c) */
            wpop_begin();
            env2_draw(canvas);
        } else if (f2_visible()) {              /* FILTER 2's page, FLTR 3/3 (csrc/filter2) */
            wpop_begin();
            f2_draw(canvas);
        } else {
            ins_dots(canvas);                   /* stock's FX page: FX 1/2's dots */
            { extern void fxs_draw(void *canvas); fxs_draw(canvas); }   /* FX 1/3's swapped knobs: their FX's icon (csrc/fxswap) */
            scope_dots(canvas);                 /* stock's AMP page: AMP 1/2's dots */
            f2_dots(canvas);                    /* stock's FLTR page: FLTR 1/3, 2/3 (csrc/filter2) */
            { extern void fxp_draw(void *canvas); fxp_draw(canvas); }   /* XDLY's and FDN8's page 1/2, 2/2 */
            { extern void vm_draw(void *canvas); vm_draw(canvas); }     /* PARA on the VOICE menu's B */
            { extern void mac_draw(void *canvas); mac_draw(canvas); }   /* MACROS' top lines (csrc/macros) */
            tn_kb_draw(canvas);                 /* v0.61: KB SETUP's H slot (TUNE), when KB SETUP is on top */
            { extern void mix_draw(void *canvas); mix_draw(canvas); }   /* the MIXER pages' meters (csrc/meter/mixer.c) */
        }
        { extern void wr_dots_star(void *canvas); wr_dots_star(canvas); }   /* the overview's star in the dots (dots.c) */
        {   /* the item's icon in the title bar while it names the page (csrc/inserts/ins.c; not under a list of ours) */
            extern void ins_title_icon(void *canvas);
            extern int isel_up(void);
            ttl_icon = !msel_visible() && !isel_up();
            if (ttl_icon)
                ins_title_icon(canvas);
        }
        wpop_draw(canvas);                      /* the list popup, over the page */
        { extern void mxp_draw(void *canvas); mxp_draw(canvas); }   /* the routes popup, over everything of ours (csrc/matrix) */
        { extern void ldp_draw(void *canvas); ldp_draw(canvas); }   /* the DEST popup, over everything of ours (csrc/matrix) */
    }
    /* upstream v0.80: stock's pop-up strip (KB Octave, a parameter's "Name=value", SLCE / LEN's read-outs) again over
     * our page, as a stock dialog wins over our pages (wr_dialog_up, above). Stock draws it as part of the screen (its
     * view, vtable 0x402008e8 (1.11: 0x402004d8), draw slot 4 = 0x400f8716 (1.11: 0x400f854a): the strip, sliding
     * in over 9 frames, only while its counter is above 0); our page, drawn after stock's, covered it. The same call
     * on the same view: the same pixels, the same timing, nothing drawn when no pop-up is up. Under the meter's box,
     * the overview and live control's messages, which stay over everything. Not over the browser and the sample
     * list: they own the title bar (the path, AUTO) and the keys, so a pop-up there is the page's underneath
     * ("Oneshot (1/2)" over the browser's path, measured 2026-12-02) */
    if (!smp_fb_visible() && !smp_list_visible() && !cue_visible() && !gr_visible()) {   /* (v1.0.1: nor over the cue screen; 2.2.0: GROOVE) */
        extern u32 smp_view_of(u32 want);
        u32 popv = smp_view_of(0x402008E8u);
        if (popv) {
            ((void (*)(void *, void *))0x400F8716u)((void *)popv, canvas);
            /* 2026-12-04 (v1.0.0's gate: insel, f2page, updown): the page name's strip stays up as long as the name
             * is shown, so this redraw covered our title-bar marks for good; they are drawn again over it, as before
             * v0.80, unless one of our list popups is open over the page */
            extern void ins_title_icon(void *canvas);
            extern int wpop_shown(void), mxp_visible(void), ldp_visible(void);
            if (ttl_icon && !wpop_shown() && !mxp_visible() && !ldp_visible())
                ins_title_icon(canvas);
        }
    }
    extern void mtr_draw(void *canvas);
    mtr_draw(canvas);                           /* the system meter's box (and the load labels), over everything */
    extern int lc_msg_visible(void);            /* 2026-11-24: live control's MESSAGE, over everything (csrc/livectl/msg.c): */
    extern void lc_msg_draw(void *canvas);      /* while it is up, nothing of ours is drawn alone over this frame */
    extern int ps_visible(void);                /* 2026-11-28: the transfer pause's message (csrc/sampler/pause.c) */
    extern void ps_draw(void *canvas);
    extern int pt_visible(void);                /* 2026-11-30: live control's PRESET preview modal (csrc/livectl/preset.c) */
    extern void pt_draw(void *canvas);
    extern int lm_visible(void);                /* 2.0: the missing-lamp dialog after a LOAD (csrc/msel/lmiss.c) */
    extern void lm_draw(void *canvas);
    int lcm = lc_msg_visible() || jk_visible() || cue_visible() || gr_visible() || ps_visible() || pt_visible() || lm_visible();   /* (2026-11-25: and nothing alone over the JANK page either) */
    { extern int ovw_visible(void); extern void ovw_draw(void *canvas); extern void ovw_end(void *canvas, int drew);
      if (ovw_visible()) ovw_draw(canvas);     /* a page key's overview, held a second, over the meter's icons too
                                                 * (its own title bar carries its figures; csrc/inserts/ovw.c) */
      ovw_end(canvas, drew && !lcm); }         /* ... its next frames alone over this one (ovw.c) */
    if (lc_msg_visible())
        lc_msg_draw(canvas);
    lm_draw(canvas);                            /* the missing-lamp dialog, over the message */
    pt_draw(canvas);                            /* the preview modal, over the message too */
    ps_draw(canvas);                            /* the transfer pause's message, over everything */
    mv_end(canvas, drew && !lcm);               /* moving controls: which lines may move alone, the frame complete */
    {   /* the scope's next frames may be drawn alone over this one if nothing of ours drew over it (csrc/scope) */
        extern void scope_end(void *canvas, int clean);
        extern int wpop_shown(void);
        extern int mxp_visible(void);
        extern int ovw_visible(void);
        extern int ldp_visible(void);
        scope_end(canvas, drew && !lcm && !wpop_shown() && !mxp_visible() && !ldp_visible() && !ovw_visible());
        extern void mxp_end(void *canvas, int clean);   /* the routes popup's moving layer alone, likewise: only the
                                                         * meter's title-bar icons may come after it (csrc/matrix) */
        mxp_end(canvas, drew && !lcm && !ovw_visible());
        extern int mtr_big;                     /* the mixer meters' updates alone over this frame (csrc/meter/mixer.c) */
        extern void mix_end(void *canvas, int clean);
        mix_end(canvas, drew && !lcm && !wpop_shown() && !mxp_visible() && !ldp_visible() && !ovw_visible() && !mtr_big);
    }
    {   /* the DEST popup's next frames may be drawn alone over this one if nothing of ours drew over it */
        extern int ovw_visible(void);
        extern void ldp_end(void *canvas, int clean);
        ldp_end(canvas, !lcm && !ovw_visible());
    }
    wr_drawn_at = *(volatile u32 *)0x466768B0u; /* the panel tick: a knob turning, the next full draw TURN_GAP after this one (wr_poll) */
}

/* ENV2's page is drawn over stock's AMP page in this draw: wr_screen reaches env2_draw (csrc/matrix/env2_page.c
 * env2_amp_draw: stock's knobs and shape are not drawn under it). The same tests, in the same order, as wr_screen's */
int wr_env2_covers(void)
{
    extern int sn_up(void), rec_visible(void), slc_visible(void), smp_fb_visible(void), smp_list_visible(void);
    extern int msel_visible(void), ins_visible(void), scope_visible(void), env2_visible(void);
    extern int tn_visible(void), jk_visible(void), cue_visible(void), gr_visible(void);
    return !sn_up() && !cue_visible() && !gr_visible() && !jk_visible() && !tn_visible() && !rec_visible() && !slc_visible() && !smp_fb_visible() && !smp_list_visible()
           && !msel_visible() && !ins_visible() && !scope_visible() && env2_visible();
}

#include "cvfill.h"                         /* cv_fill: a rectangle of stock's canvas set or cleared */

/* Knob turns drawn together (2026-11-18, the User: "High cpu is bad. Ui lags like crazy"; scratch/unit-now/cpu-spikes.md).
 * Stock's UI loop takes one queue item at a time, and every knob item asks for a full redraw; the redraw comes with
 * the loop's next tick item (0x4002e322: this test, the screen's draw 0x4011d60a, panel_diff). With the audio
 * interrupt at about 84.5 % of the ColdFire, a page's draw and present take about 40 ms of the UI's time: a fast turn's
 * items (one every four panel ticks) then each wait behind a whole draw, and the screen goes on moving 0.5-0.9 s after
 * the hand stops (the coupled emulator, scripts/emu_ui_turns.py: one knob item, one draw, the queue growing).
 * So, while a knob turns (a knob item taken within TURN_LIVE), the full redraw waits:
 *   - until TURN_GAP after the last full draw ended (40 ms between draws at least, plus the draw's own time);
 *   - while a knob's item already waits in the UI queue behind this pass (up to TURN_STALE after the last draw), so
 *     the items taken first are drawn together.
 * Only the drawing waits: every item is taken and its value set as stock sets it, at once. The screen's dirty byte stays
 * set, so a later pass draws (the loop's tick items keep coming), and the last value is always drawn. */
#define UI_QUEUE   ((volatile u32 *)0x4059E214u)   /* the UI queue (0x40001896 / 0x40001928): +4 items waiting, +16 the
                                                    * index mask, +20 the ring of item pointers, +28 the next read */
/* Timed by the panel module's tick (devtest.c: 0x466768b0, 121 a second, wrapping at 4,096), not by the audio frames:
 * the tick runs whatever the audio interrupt does (and in every emulator harness) */
#define PANEL_TICK (*(volatile u32 *)0x466768B0u)
#define TICKS(a, b) (((a) - (b)) & 0xFFFu)
#define TURN_LIVE  36u                          /* ticks: a knob item taken within 300 ms: a turn */
#define TURN_GAP   5u                           /* ticks: 41 ms from the end of a full draw */
#define TURN_STALE 10u                          /* ticks: drawn 83 ms after the last draw, items waiting or not */
u32 wr_turn_held __attribute__((aligned(4))) = 0;   /* redraws held back (the checks) */
static u32 turn_seq = 0;    /* smp_knob_seq when last seen */
static u32 turn_at = 0;     /* the tick it moved at */
static u32 turn_live = 0;   /* a turn going on (cleared once TURN_LIVE has passed,
                                                               * looked at every UI pass: the tick's wrap never
                                                               * brings an old turn back) */

/* a knob turned within TURN_LIVE (csrc/modulation/moving.c: the lines' bookkeeping waits too) */
int wr_turning(void)
{
    extern u32 smp_knob_seq;                    /* rec.c smp_ui_pop: every knob item taken moves it */
    if (smp_knob_seq != turn_seq) {
        turn_seq = smp_knob_seq;
        turn_at = PANEL_TICK;
        turn_live = 1;
    }
    if (turn_live && TICKS(PANEL_TICK, turn_at) >= TURN_LIVE)
        turn_live = 0;
    return (int)turn_live;
}

/* a knob's item (type 1, code 1..8) waits in the UI queue */
static int knob_waiting(void)
{
    volatile u32 *q = UI_QUEUE;
    u32 n = q[1], mask = q[4], rd = q[7];
    const u32 *ring = (const u32 *)q[5];
    if (!ring || n > mask + 1u)
        return 0;
    for (u32 k = 0; k < n && k < 32u; k++) {
        const u8 *it = (const u8 *)ring[(rd + k) & mask];
        if (it && it[0] == 1 && !it[4] && !it[5] && !it[6] && it[7] >= 1 && it[7] <= 8)
            return 1;
    }
    return 0;
}

/* -> 1: this pass's redraw waits. Never more than TURN_PASSES passes in a row, whatever the tick says (should it ever
 * stand still, a turn's redraws still come, one pass in TURN_PASSES + 1) */
#define TURN_PASSES 4u
static u32 turn_row = 0;    /* passes held in a row */
static int turn_hold(void)
{
    u32 since = TICKS(PANEL_TICK, wr_drawn_at);
    int hold = turn_row < TURN_PASSES
               && (since < TURN_GAP || (since < TURN_STALE && knob_waiting()));
    turn_row = hold ? turn_row + 1u : 0u;
    return hold;
}

/* the last UI pass held a full redraw back for a turn (csrc/modulation/moving.c mv_poll: the lines may go alone
 * meanwhile; BACK is still the frame on the glass) */
int wr_redraw_held(void)
{
    return turn_row != 0;
}

/* the UI loop's redraw test, as stock (and the names kept current, once a loop; and
 * v0.15: the sample link's +Drive copy loaded once the device is up) */
extern void smp_boot(void);

int wr_poll(void *screen)
{
    extern void rec_poll(void);
    extern int rec_visible(void);
    extern void jmp_poll(void);
    extern void smp_er_poll(void);
    extern void mtr_poll(void *screen);
    extern int mtr_big;
    wr_screen_obj = screen;                     /* the same screen wr_screen draws (UI+64): wr_saver_up reads its views */
    int dlg = wr_dialog_up();                  /* 2026-11-22: a stock dialog up: our overlays closed, nothing alone */
    if (dlg)
        dialog_yield();
    extern int ps_poll(void *screen);
    int xfer = ps_poll(screen);                 /* 2026-11-28: a sample transfer active (csrc/sampler/pause.c): the work that
                                                 * can wait is skipped below and in mtr_poll, its message over the page */
    { extern int ins_strip_moving(void); if (ins_strip_moving()) SET_DIRTY(screen); }   /* stock's title strip sliding:
                                                 * drawn in full, never left half way by the alone updates below (ins.c) */
    { extern void obr_poll(void); obr_poll(); }   /* 2026-12-20: the parameter reports to the host, one fixed rate (csrc/obrate) */
    { extern void vc_poll(void); vc_poll(); }   /* 2.2.0: the one-voice rule however a machine changes (sampler/rec.c) */
    mtr_poll(screen);                           /* the system meter, FUNC tapped then held, every page (csrc/meter) */
    { extern void ovw_poll(void *screen); ovw_poll(screen); }   /* the page keys' overviews, FX's tap (csrc/inserts/ovw.c) */
    extern void wpop_poll(void *screen);
    if (!dlg && !xfer)
        wpop_poll(screen);                      /* the list popup's redraws (popup.c; 2026-11-19: before the lines, so the
                                                 * polls that draw alone into BACK come last, together) */
    if (!mtr_big && !dlg && !xfer) {                    /* (2026-11-19: the meter's box covers the page body: nothing of ours is
                                                 * drawn alone into BACK under it; any key or turn takes it down first) */
        { extern void mv_poll(void *screen); mv_poll(screen); }   /* moving controls: a line moved (csrc/modulation) */
        { extern void scope_poll(void *screen); scope_poll(screen); }   /* the scope's frames, 15 a second */
        { extern void mxp_poll(void *screen); mxp_poll(screen); }   /* the routes popup: FUNC + long push, its redraws (csrc/matrix) */
        { extern void ldp_poll(void *screen); ldp_poll(screen); }   /* the DEST popup: the long NO, its frames (csrc/matrix) */
        { extern void mix_poll(void *screen); mix_poll(screen); }   /* the MIXER pages' meters (csrc/meter/mixer.c) */
    }
    smp_er_poll();                              /* v0.39: ERASE MOD DATA, a step a pass (erase.c) */
    { extern void trc_poll(void); trc_poll(); }   /* Overbridge's recall: what came with it made live (csrc/recall/set.c) */
    { extern void kc_poll(int xfer); kc_poll(xfer); }   /* 2.0: KIT (92) and PRESET STORE (93), a host's job (csrc/kitcmd) */
    { extern void mt_slotchk_poll(void); mt_slotchk_poll(); }   /* a slot LOAD after its YES (csrc/mtdata/slotchk112.c) */
    if (!xfer) {                                /* (2026-11-28: both catch up 2 s after a transfer) */
        { extern void wish_poll(void); wish_poll(); }   /* the wishes record's cells, read and written (csrc/wishes) */
        { extern void mxe_poll(void); mxe_poll(); }     /* 2.0: MATRIX EDIT's queued edits, generations, notice (csrc/matrix/mxedit.c) */
        { extern void we_poll(void); we_poll(); }       /* 2.0: WISHES EDIT's queued edits, generations, notice (csrc/livectl/wedit.c) */
        { extern void mx_poll(void); mx_poll(); }       /* the matrix's routes laid out for the frame (csrc/matrix) */
    }
    { extern void ins_ui_poll(void); ins_ui_poll(); }   /* the inserts: MIX 0 kept running under a MIX route or lock (csrc/inserts) */
    smp_boot();
    jmp_poll();                                 /* DIRECT JUMP's setting, read and written (csrc/jump) */
    { extern void mt_rx_poll(void); mt_rx_poll(); }   /* Multitone's RESTART (10): the reset 200 ms after it (csrc/multitone/guestrx.c) */
    { extern void ut_poll(void); ut_poll(); }   /* 2026-12-17: 87 USB MODE's switch, 200 ms after its accept went out (csrc/usbfs/usbtmp.c) */
    { extern void msel_poll(void); msel_poll(); }   /* LIVE SELECT: MACHINE SEL's resting cursor, FUNC + G (csrc/msel) */
    { extern void ins_title_poll(void); ins_title_poll(); }   /* a page name slid in: its icon with it (csrc/inserts/ins.c) */
    { extern void load_poll(void); load_poll(); }   /* the DSP load budget: each track's cost (csrc/load) */
    rec_poll();
    { extern void mono_poll(void); mono_poll(); }   /* 2026-11-11: a host's SEL turned (MONOMACHINE's ENGN, DRUM's TYPE): that place's start (rec.c) */
    { extern void as_poll(void); as_poll(); }       /* 2026-11-20: AMP ON/OFF's mask for the DSP (csrc/msel/ampsw.c) */
    { extern void fxs_poll(void); fxs_poll(); }     /* 2026-11-28: FX 1/3's swaps: picks, slots, labels (csrc/fxswap) */
    { extern void ins_snd_poll(void); ins_snd_poll(); }   /* 2026-12-22: the inserts travel with the sound (csrc/inserts/snd.c) */
    { extern void f2_poll(void); f2_poll(); }       /* 2026-11-22: FILTER 2's knobs, each track's (csrc/filter2) */
    { extern void l4m_poll(void); l4m_poll(); }     /* 2026-12-08: LFO 4 as the MOD key's 4th page (csrc/matrix/l4mod.c) */
    if (!dlg) { extern void mac_poll(void *screen); mac_poll(screen); }   /* 2026-12-01: MACROS opened (csrc/macros) */
    { extern void hold_poll(void); hold_poll(); }   /* DRONE's HOLD latch (csrc/hold) */
    { extern int dt_poll(void); if (dt_poll()) SET_DIRTY(screen); }   /* the test channel's keys; a redraw turns the glass (csrc/devtest) */
    { extern void lc_poll(void); lc_poll(); }       /* 2026-11-23: live control's note push, one message a pass at most (csrc/livectl) */
    { extern void lc_msg_poll(void *screen, int dialog); lc_msg_poll(screen, dlg); }   /* 2026-11-24: its MESSAGE up or gone (msg.c) */
    { extern void jk_poll(void *screen, int dialog); jk_poll(screen, dlg); }   /* 2026-11-25: its JANK page (jank.c) */
    { extern void gr_poll(void *screen); gr_poll(screen); }
    { extern void fol_poll(void); fol_poll(); }     /* 2.2.0: the followers' settings from each track's sound (csrc/follow) */   /* 2.2.0: GROOVE: the playing pattern's laid out for the tick (csrc/groove) */
    { extern void un_poll(int dialog); un_poll(dlg); }   /* 2026-12-02: what the USB link switched to, in the MESSAGE box (csrc/usbfs/usbnote.c) */
    { extern void lou_poll(int dialog); lou_poll(dlg); }
    refused_poll(screen);                       /* (2026-12-19) NOT LOADED on the machine's page, or its knobs again */
    { extern void lm_poll(void *screen, int dialog); lm_poll(screen, dlg); }   /* 2.0: the missing-lamp dialog (csrc/msel/lmiss.c) */   /* 2.0 load on use: POOL FULL in the MESSAGE box (csrc/sampler/lou.c) */
    { extern void sm_poll(void); sm_poll(); }       /* 2026-11-21: SAFE MODE's healthy mark and STOP entry (csrc/safemode) */
    { extern void wr_quest_poll(void *screen, int dirty); wr_quest_poll(screen, IS_DIRTY(screen) & 0xFF); }   /* 2026-11-26: Multitone's
                                                 * LOAD / NEW question and +Drive stamps (csrc/mtdata/boot112.c); 2026-11-29: it opens on a
                                                 * quiet main page, one redraw when it opens and one when it closes (wquest.c) */
    wr_names();
#if FLT_SETS
    flt_names();                                /* the A2 filter machines' FLTR names */
#endif
#if DN2_STOCK_UNITS
    { extern void stu_poll(void); stu_poll(); }    /* stock records' units, a build option (md_page.c) */
#endif
    extern void rvt_poll(void);
    rvt_poll();                                 /* FDN8: the Reverb page's TYPE and names (csrc/fdn8) */
    extern void dlt_poll(void);
    dlt_poll();                                 /* XDLY: the Delay page's TYPE and names (csrc/xdly) */
    extern void fxp_chorus_poll(void);
    fxp_chorus_poll();                          /* the chorus send's JUNO: DPTH / SPD names and values (csrc/fxpage) */
    extern void cmp3_poll(void);
    cmp3_poll();                                /* (2.2.0) CMP3's words for the DSP, from its module (csrc/cmp3) */
    /* the RECORDER's meter and state move: a redraw asked for as stock asks (the dirty
     * byte), 25 times a second. v0.15..v0.19 answered 1 here without setting the byte:
     * the loop then pushed its other buffer undrawn (0x4011d60a draws only when the byte
     * is set), and the page flashed between the last two screens it had (owner, v0.19) */
    static u32 rec_next = 0;
    extern void slc_poll(void);
    extern int slc_visible(void);
    extern int slc_busy(void);
    slc_poll();
    static int slc_was = 0;
    int slc = slc_visible() || slc_busy();      /* v0.23: SLICE's menus, and their notes */
    extern int smp_wants_redraw(void);          /* v0.25: a sample page's moving playhead */
    extern int smp_overlay_dirty;               /* v0.25: the sample list and the browser */
    extern int slc_state;                       /* v0.25: a SLICE/GRID menu opening or moving */
    static int slc_last = 0;   /* on is drawn at once, not */
    if (smp_overlay_dirty || slc_state != slc_last) {            /* at the next redraw tick */
        smp_overlay_dirty = 0;
        slc_last = slc_state;
        SET_DIRTY(screen);
    }
    if ((rec_visible() || slc || slc_was) && (int)(FRAMES_NOW - rec_next) >= 0) {
        rec_next = FRAMES_NOW + REC_REDRAW;
        SET_DIRTY(screen);
        slc_was = slc;                          /* once more after it closes: the page again */
    }
    /* v0.40: a sample page's playhead (and SLICE / GRID's playing slice): redrawn as soon as
     * its column moves (smp_page.c), 37 a second at most; v0.25..v0.39: 25 a second, and
     * not at all once the page had gone 1.2 s undrawn (the owner: the marker lagged) */
    static u32 ph_next = 0;
    extern int rift_wants_redraw(void);         /* (2026-12-19) a RIFT choice's word scrolling in (csrc/rift/page.c) */
    if ((smp_wants_redraw() || rift_wants_redraw()) && (int)(FRAMES_NOW - ph_next) >= 0) {
        ph_next = FRAMES_NOW + PH_REDRAW;
        SET_DIRTY(screen);
    }
    int turning = wr_turning();                 /* (every pass: a turn's start and end seen) */
    int dirty = IS_DIRTY(screen) & 0xFF;        /* (stock tests the low byte: tst.b %d0) */
    if (dirty && turning && turn_hold()) {     /* a knob turning: drawn with the items after it (above) */
        wr_turn_held++;
        return 0;
    }
    if (!turning)
        turn_row = 0;
    {   /* 2026-11-20 (the User: "10 per sec is fine"): on stock's MIXER, its redraws at most 10 a second, a key or a
         * knob at once (csrc/meter/mixer.c) */
        extern u32 mix_dirty(int dirty);
        return (int)mix_dirty(dirty);
    }
}

static void *method(void *obj, int offset)
{
    return *(void **)(*(char **)obj + offset);
}

static void px(void *c, int x, int y)
{
    SET_PIXEL(c, x, y, 1);
}

static void column(void *c, int x, int y0, int y1)
{
    if (y0 > y1) {
        int t = y0; y0 = y1; y1 = t;
    }
    for (int y = y0; y <= y1; y++)
        px(c, x, y);
}

/* A control's value under its label: a dotted track with the value filled in,
 * from the left, or from the centre for a control whose default is the middle
 * of its range (TUNE). A control of a few steps (TBL: 0..0x100) is drawn as
 * that many segments with the current one filled. */
static void indicator(void *c, int cx, int y, u32 id, int v)
{
    const int *r = RECORD(id);
    int lo = r[2], hi = r[3], def = r[4], span = hi - lo;
    if (span <= 0)
        return;
    if (v < lo) v = lo;
    if (v > hi) v = hi;
    int x0 = cx - BAR_HALF, x1 = cx + BAR_HALF;

    if (span % 0x100 == 0 && span / 0x100 < 8) {
        int n = span / 0x100 + 1, at = (v - lo) / 0x100;
        int w = (x1 - x0 + 2) / n;
        for (int k = 0; k < n; k++) {
            int a = x0 + k * w, b = a + w - 2;
            for (int x = a; x <= b; x++) {
                px(c, x, y);
                if (k == at)
                    px(c, x, y + 1);
            }
        }
        return;
    }

    for (int x = x0; x <= x1; x += 2)
        px(c, x, y);
    int at = x0 + (v - lo) * (x1 - x0) / span;
    int from = (2 * def == lo + hi) ? cx : x0;
    column(c, at, y, y + 1);
    for (int x = (from < at ? from : at); x <= (from < at ? at : from); x++)
        px(c, x, y + 1);
}

/* PERC's picture: the machine TYPE selects, its name and what it is, in the middle,
 * with its place among the machines as a row of dots under them */
static void perc_picture(void *c, void *view)
{
    u8 flag;
    int k = perc_of(GET_VALUE(view, PERC_TYPE_ID, &flag));
    TEXT(c, FONT, WAVE_X + WR_WIDTH / 2, 30, CENTRED, "%.6s", perc_machine[k]);
    TEXT(c, FONT, WAVE_X + WR_WIDTH / 2, 20, CENTRED, "%.11s", perc_what[k]);
    for (int j = 0; j < PERC_N; j++) {
        int x = WAVE_X + 12 + j * 3;
        px(c, x, 15);
        if (j == k) {
            px(c, x, 16);
            px(c, x + 1, 15);
            px(c, x + 1, 16);
        }
    }
}

/* v0.26: the Monomachine's machines (types 6, 7: docs/design/md-mnm/mnm.md), each one page of its eight
 * parameters on PERC's eight records. A parameter's knob (0..127) as the DSP reads it
 * (dnfw.perc.program: p = clamp((value >> 8) - lo, 0, top) / top, knob = p x 127, rounded);
 * an enumerated one shows its choice by name, as the Monomachine's screen does. */
static int mnm_knob_of(int w, int j)            /* the value word -> the knob */
{
    int v = (w >> 8) - mnm_lo[j];
    int top = mnm_top[j];
    v = v < 0 ? 0 : v > top ? top : v;
    return (v * 127 * 2 + top) / (2 * top);
}

static int mnm_knob(void *view, int j)
{
    u8 flag;
    return mnm_knob_of(GET_VALUE(view, perc_param_ids[j], &flag), j);
}

static const char *mnm_text_k(int m, int j, int k);

static const char *mnm_text(void *view, int m, int j)
{
    if (!mnm_choices[m][j])
        return 0;                                   /* a knob */
    return mnm_text_k(m, j, mnm_knob(view, j));
}

static const char *mnm_text_k(int m, int j, int k)  /* machine M's control J at knob K, by name */
{
    static char num[6];
    int n = mnm_choices[m][j];
    if (mnm_cont(n))                                /* v0.60: DYN's 1FRQ / 2FRQ: x.x / x.xx */
        return mnm_cont_text(n, k > 127 ? 127 : k, num);
    if (n == MNM_PCH || n == MNM_FLIST)             /* DENS's PCH2..4, FM+'s listed: the ROM's tables */
        return mnm_choice_names[mnm_choice_at[m][j] + mnm_choice(n, k)];
    int c = (k * n) >> 7;
    if (n == MNM_WAVES || n == 2 * MNM_WAVES) {     /* the ROM waves: S01..S32 (DDRW, DENS: the */
        c &= MNM_WAVES - 1;                         /* Digibank's 64, here the 32 twice) */
        num[0] = 'S'; num[1] = '0' + (c + 1) / 10; num[2] = '0' + (c + 1) % 10; num[3] = 0;
        return num;
    }
    if (MNM_RETIRED(m, j, c))                       /* 2026-11-09: shown as the one before */
        c--;
    return mnm_choice_names[mnm_choice_at[m][j] + c];
}

/* The sample machines (docs/design/sampling/sampler.md). A control's 0..top value, as the DSP reads it
 * (dnfw.sampler.program.ctl). */
static int smp_get(void *view, u32 id)
{
    u8 flag;
    int v = GET_VALUE(view, id, &flag) >> 8;
    const int *r = RECORD(id);
    int lo = r[2] >> 8, top = (r[3] >> 8) - lo;
    v -= lo;
    return v < 0 ? 0 : v > top ? top : v;
}

/* v0.48: STRT, LEN, LOOP's place across W from the whole word, 0..120.00 (dnfw.sampler.program.ctl_pos) */
static int smp_pos(void *view, u32 id, int w)
{
    u8 flag;
    int v = GET_VALUE(view, id, &flag);
    v = v < 0 ? 0 : v > 0x7800 ? 0x7800 : v;
    return v * w / 0x7800;
}

/* the pool's names: the sample link's (csrc/sampler/link.c) once a pool has been sent,
 * the built-in test sounds until then; 0 for a slot the pool does not hold (K from 1) */
extern int smp_count(void);
extern const char *smp_name(int k);

extern int smp_view_bank(void *view), smp_bank_count(int b);
static const char *sound_name(void *view, int k)  /* v0.65: in SAMP's bank */
{
    int b = smp_view_bank(view);
    int n = b ? smp_bank_count(b) : smp_count();
    if (n >= 0)
        return k <= n && k <= 127 ? smp_name(b * 128 + k - 1) : 0;
    return k <= SMP_SOUNDS ? smp_sound[k - 1] : 0;
}

static const char *smp_text(void *view, u32 id, int kind, const char *label)
{
    static char buf[6];
    if (id == SMP_PLAY_ID) {
        int k = smp_get(view, id) * 4 / 128;
        return smp_play[k > 3 ? 3 : k];
    }
    if (id == SMP_SAMP_ID) {
        int k = smp_get(view, id);
        if (k == 0)
            return "OFF";
        const char *nm = sound_name(view, k);
        if (nm && nm[0])
            return nm;
        buf[0] = '0' + k / 100; buf[1] = '0' + k / 10 % 10; buf[2] = '0' + k % 10; buf[3] = 0;
        return buf[0] == '0' ? buf + 1 : buf;
    }
    if (id == SMP_BARS_ID) {                    /* the DSP's index: the thresholds it compares */
        int v = smp_get(view, id), k = 0;
        while (k < 7 && v >= smp_bars_steps[k])
            k++;
        return smp_bars[k];
    }
    if (id == SMP_SEG_ID) {                     /* a segment, 1/n of a bar: 32 >> index (v0.18) */
        int v = smp_get(view, id), k = 0;
        while (k < 7 && v >= smp_seg_steps[k])
            k++;
        int n = 32 >> k;
        buf[0] = 'S';
        if (n >= 100) { buf[1] = '1'; buf[2] = '2'; buf[3] = '8'; buf[4] = 0; }
        else if (n >= 10) { buf[1] = '0' + n / 10; buf[2] = '0' + n % 10; buf[3] = 0; }
        else { buf[1] = '0' + n; buf[2] = 0; }
        return buf;
    }
    if (id == SMP_MODE_ID) {
        int k = smp_get(view, id) * 4 / 128;
        return smp_play[k > 3 ? 3 : k];
    }
    if (kind == SMP_GRID_KIND && id == SMP_GRID_ID) {
        int g = smp_get(view, id) / 24;
        int n = smp_grids[g > 4 ? 4 : g];
        buf[0] = 'G'; buf[1] = '0' + n / 10; buf[2] = '0' + n % 10; buf[3] = 0;
        if (n < 10) { buf[1] = '0' + n; buf[2] = 0; }
        return buf;
    }
    return label;
}

/* the picture: the machine and the sound in the middle; under them the sample as a bar,
 * the part that plays solid (STRT..STRT+LEN, or GRID's slice) and LOOP's point marked */
static void smp_picture(void *c, void *view, int kind)
{
    int k = smp_get(view, SMP_SAMP_ID);
    const char *snd = k == 0 ? "OFF" : sound_name(view, k);
    if (!snd)
        snd = "EMPTY";
    TEXT(c, FONT, WAVE_X + WR_WIDTH / 2, 30, CENTRED, "%.7s", smp_machine[SMP_IDX(kind)]);
    TEXT(c, FONT, WAVE_X + WR_WIDTH / 2, 21, CENTRED, "%.5s", snd);
    int w = WR_WIDTH - 8, x0 = WAVE_X + 4, a, b, loop = -1;
    if (kind == SMP_GRID_KIND) {
        int g = smp_get(view, SMP_GRID_ID) / 24, n = smp_grids[g > 4 ? 4 : g];
        int s = smp_slice_number(smp_get(view, SMP_SLICE_ID));   /* v1.14: the cell the DSP plays (min(s, n) - 1; NOTE: 0) */
        s = s <= 0 ? 0 : (s > n ? n : s) - 1;
        int len = (smp_get(view, SMP_SLEN_ID) >> 1) + 1;
        a = s * w / n;
        b = (s + len > n ? n : s + len) * w / n;
        for (int j = 0; j <= n && n <= 32; j++)
            px(c, x0 + j * w / n, POS_Y + 2);
    } else if (kind == SMP_WERP_KIND) {         /* the whole sample, its segments ticked */
        int v = smp_get(view, SMP_SEG_ID), j = 0;
        while (j < 7 && v >= smp_seg_steps[j])
            j++;
        int n = 32 >> j;                        /* (per bar; the ticks are drawn up to 32) */
        a = 0;
        b = w;
        for (int i = 0; i <= n && n <= 32; i++)
            px(c, x0 + i * w / n, POS_Y + 2);
    } else {
        a = smp_pos(view, SMP_STRT_ID, w);     /* v0.48: the fine word (fmt.c smp_fine) */
        b = a + smp_pos(view, SMP_LEN_ID, w);
        loop = smp_pos(view, SMP_LOOP_ID, w);
    }
    if (b > w) b = w;
    for (int x = 0; x <= w; x += 2)
        px(c, x0 + x, POS_Y);
    for (int x = a; x <= b; x++) {
        px(c, x0 + x, POS_Y);
        px(c, x0 + x, POS_Y + 1);
    }
    if (loop >= 0) {
        int pmode = smp_get(view, SMP_PLAY_ID) * 4 / 128;
        if (pmode == 1 || pmode == 2)               /* REVL, FWDL: the loop point */
            column(c, x0 + loop, POS_Y - 2, POS_Y + 3);
    }
}

/* Every cell widget of a stock page is drawn by 0x4006448a(view, canvas, x, y, id, ...),
 * and as each one finishes (wr_cell_tail) this is told which: parameter slides draw their
 * marks there, and a stock list offers the list popup (popup_stock.c). (Until v0.44 it also drew
 * PING's TYPE cell as a name; v0.45: PING removed.) */
void wr_cell(void *view, void *canvas, int x0, int y0, u32 id)
{
    extern int f2_field_drawn(u32 id);          /* (2026-11-26) FILTER 2's page draws its own values through stock's
                                                 * cells (csrc/filter2/f2_page.c): nothing of filter 1's over them (its
                                                 * ANALOG MODE, the routes popup's places, the lists, the moving lines) */
    if (f2_field_drawn(id))
        return;
    extern void sl_cell(void *view, void *canvas, int x, int y, u32 id);
    sl_cell(view, canvas, x0, y0, id);          /* parameter slides: SLD/SLEN on TRIG page 2 */
    extern void rvt_cell(void *view, void *canvas, int x, int y, u32 id);
    rvt_cell(view, canvas, x0, y0, id);         /* FDN8: the Reverb page's TYPE (csrc/fdn8) */
    extern void dlt_cell(void *view, void *canvas, int x, int y, u32 id);
    dlt_cell(view, canvas, x0, y0, id);         /* XDLY: the Delay page's TYPE (csrc/xdly) */
    extern void fxp_cell(u32 id);
    fxp_cell(id);                               /* the Chorus page is up (its TYPE, csrc/fxpage) */
    extern void fxp_cmp3_cell(u32 id);
    fxp_cmp3_cell(id);                          /* (2.2.0) CMP3's module: the Compressor page is up (csrc/cmp3) */
#if FLT_SETS
    flt_cell(view, canvas, x0, y0, id);         /* the A2 filter machines' MODE (2026-11-10) */
#endif
    extern void wpop_stock_cell(void *view, int x0, int y0, u32 id, int ours);
    extern int env2_field_drawn(u32 id);        /* (lfo4) ENV2's / LFO 4's own knobs (csrc/matrix/env2_page.c): their
                                                 * values are the track's record, not the stock record drawn (LFO 4's
                                                 * WAVE and MODE are LFO1's lists 79, 82: no popup moving LFO1's) */
    wpop_stock_cell(view, x0, y0, id, id == 122u || id == 131u || env2_field_drawn(id));   /* a stock list: the popup
                                                                                     * (popup_stock.c) */
    extern void mxp_cell(int x0, int y0, u32 id);
    mxp_cell(x0, y0, id);                       /* the routes popup: which parameter each knob turns (csrc/matrix) */
    extern void ldp_cell(int x0, int y0, u32 id);
    ldp_cell(x0, y0, id);                       /* the DEST popup: an LFO's DEST on knob D (csrc/matrix) */
    extern void mv_cell(void *canvas, int x0, int y0, u32 id);
    mv_cell(canvas, x0, y0, id);                /* moving controls: the heard value's line (csrc/modulation) */
}

/* the arrows (popup.c wpop_arrow): TYPE D machines on, the middle of its band of the knob (perc_of's inverse) */
typedef void (*wpop_move_fn)(int d, int arg);
extern void wpop_offer_mv(int slot, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg,
                          wpop_move_fn move);
extern int smp_param_put(u32 id, int value, int click);   /* rec.c */

static void perc_move(int d, int arg)
{
    (void)arg;
    int to = perc_type() + d;
    to = to < 0 ? 0 : to >= PERC_N ? PERC_N - 1 : to;
    smp_param_put(PERC_TYPE_ID, ((to * 128 + 64) / PERC_N) << 8, 0);
}

static const char *perc_name(int i, int arg)
{
    (void)arg;
    return perc_machine[i];
}

static const char *perc_tag(int i, int arg)
{
    extern const char *load_tag_md(int i);      /* 2026-11-12: "N VOICES" when fewer than 16 fit (csrc/load) */
    const char *v = load_tag_md(i);
    (void)arg;
    if (v)
        return v;
    static char up[12];   /* (2026-12-08, room) the description in capitals, made here
                                                             * (the popup draws each tag before it asks for the next) */
    for (int k = 0; k < 11; k++) {
        char ch = perc_what[i][k];
        up[k] = ch >= 'a' && ch <= 'z' ? (char)(ch - 32) : ch;
    }
    return up;
}

/* (2026-12-19) a machine the pool has no room for (POOL FULL, csrc/sampler/lou.c): its track is silent, and its page says so
 * in place of its knobs for as long as it is refused. The box says it once, for two seconds */
static int refused_seen = 0;
static int refused_draw(void *view, void *canvas)
{
    extern int lou_type_refused(int t);
    extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
    refused_seen = lou_type_refused(act_type());
    if (!refused_seen)
        return 0;
    cv_fill(canvas, 20, 0, 123, 53, 0);
    TEXT(canvas, FONT, 72, 30, CENTRED, "%s", "NOT LOADED");
    TEXT(canvas, FONT, 72, 18, CENTRED, "%s", "POOL FULL");
    ((void (*)(void *, void *, int))method(view, 184))(view, canvas, 0);
    return 1;
}

/* the UI pass: the answer changed since the page was drawn (a plan refused it, or found it room): one redraw */
static void refused_poll(void *screen)
{
    extern int lou_type_refused(int t);
    if (lou_type_refused(act_type()) != refused_seen) {
        refused_seen = !refused_seen;
        SET_DIRTY(screen);
    }
}

void wr_page_draw(void *view, void *canvas)
{
    int page = ((int (*)(void *))method(view, 132))(view);
    int kind = wr_active();
    if (refused_draw(view, canvas))
        return;
    extern int rift_page_draw(void *view, void *canvas, int t, int page);
    int rift = rift_page_draw(view, canvas, act_type(), page);      /* (2026-12-19) RIFT's machines: wr_grid3 gave their names */
    if (rift) {
        if (rift == 1)                          /* (2: LIGATURE's PATCH page, over the left strip too) */
            ((void (*)(void *, void *, int))method(view, 184))(view, canvas, 0);
        int n = PAGE_COUNT(view);
        if (n > 1)
            PAGE_DOTS(view, canvas, n, page, 7);
        return;
    }
    int mi = mnm_index(kind);                   /* v0.26: a Monomachine machine's: one page */
    int mnm = mi >= 0;
    if (mnm && mnm_host(mi) >= 0) {            /* 2026-11-11: MONOMACHINE: its engine's page (ENGN, as the page */
        u8 flag;                                /* draws it), as PERC's follows TYPE; 2026-11-20: DRUM's by TYPE */
        mi = mnm_live(mi, GET_VALUE(view, mnm_rid[mnm_sel_j(mi)], &flag));
    }
    int smp = SMP_IDX(kind) >= 0;   /* a sample machine's (v0.44: BOUNCE's kind 13 too) */
    if (page < 0 || page >= (smp ? 2 : mnm ? mnm_npages[mi] : WR_PAGES))   /* 2026-11-10: DRONE, ANALOG2: 2 */
        page = 0;
    if (kind == 1) {                            /* PERC: the names TYPE has now */
        u8 flag;
        perc_seen = perc_of(GET_VALUE(view, PERC_TYPE_ID, &flag));
    }
    wr_names();
    if (kind == 1)                              /* TYPE: the list popup (popup.c) */
        for (int s = 0; s < 8; s++)
            if (wr_ids[page][s] == PERC_TYPE_ID)
                wpop_offer_mv(s, "TYPE", PERC_N, perc_seen, perc_name, perc_tag, 0, perc_move);
    if (mnm) {                                  /* MODL ..: the list popup (md_page.c) */
        extern void mnm_pop_offer(void *view, int mi, int page);
        mnm_pop_offer(view, mi, page);
    }
    if (kind == 1) {                            /* v0.20: the Machinedrum's own screen */
        extern int md_page_draw(void *view, void *canvas, int page, int type);
        if (md_page_draw(view, canvas, page, perc_seen))
            return;
    }

    if (smp) {                                  /* the DT2's SRC pages 1 and 2 (v0.22: the recorder is FUNC + VOICE) */
        extern void smp_page_draw(void *view, void *canvas, int kind, int wave);
        smp_page_draw(view, canvas, kind, page == 1);
        ((void (*)(void *, void *, int))method(view, 184))(view, canvas, 0);
        int n = PAGE_COUNT(view);
        if (n > 1)
            PAGE_DOTS(view, canvas, n, page, 7);
        return;
    }
    if (mnm) {                                  /* v0.27: the Monomachine's own screen */
        extern int mnm_page_draw(void *view, void *canvas, int mi, int page);
        if (mnm_page_draw(view, canvas, mi, page)) {
            if (mnm_npages[mi] > 1)             /* 2026-11-10: page 2's dots */
                PAGE_DOTS(view, canvas, mnm_npages[mi], page, 7);
            return;
        }
    }
    if (mnm) {                                  /* the Monomachine's grid of eight (no MD OS read) */
        extern void smp_knob_page(void *view, void *canvas, const unsigned short *ids,
                                  const char *const *labels, const char *const *texts);
        const char *labels[8], *texts[8];
        for (int i = 0; i < 8; i++) {
            labels[i] = mnm_labels[mi][i];
            texts[i] = mnm_text(view, mi, i);
        }
        smp_knob_page(view, canvas, perc_param_ids, labels, texts);
        ((void (*)(void *, void *, int))method(view, 184))(view, canvas, 0);
        int n = PAGE_COUNT(view);
        if (n > 1)
            PAGE_DOTS(view, canvas, n, page, 7);
        return;
    }
    if (smp)
        smp_picture(canvas, view, kind);
    else
        perc_picture(canvas, view);

    for (int i = 0; i < 8; i++) {
        int top = i < 4;
        int cx = COL0 + COLW * (i & 3) + COLW / 2;
        u32 id = smp ? smp_ids[SMP_IDX(kind)][i] : wr_ids[page][i];
        const char *label = smp ? "-" : wr_labels[page][i];
        if (id)
            label = NAME_SHORT(id);             /* PERC, samples: the name wr_names gave the record */
        if (smp && id)
            label = smp_text(view, id, kind, label);
        extern int smp_values_held(void);
        char vb[32];
        if (smp_values_held() && id) {             /* v0.35: SYN held: the value (O14) */
            u8 fl;
            vb[0] = 0;
            ((void (*)(int, char *))(*(void **)(REC_BASE + 60u * id + 0x34u)))(GET_VALUE(view, id, &fl), vb);
            vb[6] = 0;
            label = vb;
        }
        TEXT(canvas, FONT, cx, top ? TOP_LABEL_Y : BOT_LABEL_Y, CENTRED, "%.6s", label);
        if (!id || (label[0] == '-' && !label[1]))
            continue;                           /* an empty place, or a parameter this machine lacks */
        u8 flag;
        int set = GET_VALUE(view, id, &flag);
        indicator(canvas, cx, top ? TOP_BAR_Y : BOT_BAR_Y, id, set);
    }

    /* the stock grid's own tail: the level meter, then the page dots */
    ((void (*)(void *, void *, int))method(view, 184))(view, canvas, 0);
    int n = PAGE_COUNT(view);
    if (n > 1)
        PAGE_DOTS(view, canvas, n, page, 7);
}

/* -- 2026-11-17: the SYN and FLTR overviews (csrc/inserts/ovw_draw.c): each track's machine and engine by name, as its
 * sound holds them (the engine as the machine's page names it) ------------------------------------------------------ */
static const char *const ovw_mach4[] = {"FMT", "WAV", "FMD", "SWR", "MID", "", "", "", "ONE", "WRP", "STR", "RPT",
                                        "GRD", "SLC", "", "", "", "FLX"};   /* dnfw.overviews.MACHINE4 */

static int ovw_word(int t, int slot)
{
    return *(volatile unsigned short *)(KIT_POINTER + 52u + 1163u * (u32)t + 0x14u + 2u * (u32)slot);
}

/* track T's Monomachine-style control J by name (its machine's place MI), 0 a knob */
static const char *ovw_choice(int t, int mi, int j)
{
    if (!mnm_choices[mi][j])
        return 0;
    return mnm_text_k(mi, j, mnm_knob_of(ovw_word(t, mnm_slot[j]), j));
}

void wr_ovw_names(int t, const char **mach, const char **eng)
{
    static char md[2][4];
    *mach = *eng = 0;
    if (!KIT_POINTER || t < 0 || t > 15)
        return;
    int ty = (signed char)KIT_POINTER[52u + 1163u * (u32)t + 0xDEu];
    if (ty < 0)
        return;
    if (ty == 5) {                              /* MACHINEDRUM: its machine, "TRX-BD" as TRX over BD */
        const char *n = perc_machine[perc_of(ovw_word(t, PERC_TYPE_SLOT))];
        int i = 0, k = 0;
        while (n[i] && n[i] != '-' && i < 3)
            md[0][i] = n[i], i++;
        md[0][i] = 0;
        if (n[i] == '-')
            i++;
        while (n[i] && k < 3)
            md[1][k++] = n[i++];
        md[1][k] = 0;
        *mach = md[0];
        *eng = md[1];
        return;
    }
    extern const char *mg3_short_of(int t);
    const char *wide = mg3_short_of(ty);        /* (2026-12-18) a wide machine: its description's short name */
    if (wide) {
        *mach = wide;
        return;
    }
    int mi = mnm_index(ty - 4);
    if (mi >= 0) {                              /* ours: MACHINE SEL's short name, the engine its list names */
        int live = mnm_live(mi, ovw_word(t, mnm_slot[mnm_sel_j(mi)]));
        *mach = mnm_name_short[mi];
        if (mnm_host(mi) >= 0)                  /* a host: its SEL's choice (MONOMACHINE's engine, DRUM's type) */
            *eng = ovw_choice(t, live, mnm_sel_j(mi));
        else if (mi == LOAD_MI_PLAITS)
            *eng = ovw_choice(t, mi, LOAD_J_PLAITS);
        else if (mi == LOAD_MI_SOPHIE)
            *eng = ovw_choice(t, mi, LOAD_J_SOPHIE);
        return;                                 /* (ANALOG 2's FLT2 until 2026-12-20: its own filter is gone) */
    }
    if (ty < (int)(sizeof ovw_mach4 / sizeof ovw_mach4[0]))
        *mach = ovw_mach4[ty];
}
