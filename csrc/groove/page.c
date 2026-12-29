/* The GROOVE page (2.2.0, docs/design/modulation/groove.md): the playing pattern's groove, a weight a step.
 *
 * Opened with [PTN] held and [TEMPO] pressed (rec.c smp_ui_pop, before the meter's [TEMPO] taps see it); [NO] closes it, as
 * every page of ours; a page key closes it and opens its page; [TRIG]s, [PLAY], [STOP], [RECORD] and KEYBOARD stay stock's.
 * Drawn by page.c wr_screen as our other full pages:
 *   title    GROOVE and the preset's name (OFF: stock's swing plays; CUSTOM once a weight is edited)
 *   the bars the LEN steps of the cycle, each its weight's height, a dot at the straight weight's height; past LEN a dot;
 *            the cursor's step underlined
 *   E  WGHT  the cursor's step's weight, 1..96 (24 straight); [UP] / [DOWN] the same by one
 *   F  PRST  the presets (dnfw.groove.PRESETS, the same order)
 *   G  DRFT  DRIFT, 0..127: a fresh nudge each cycle
 *   H  LEN   the cycle's length, 1..16 master steps
 *   [LEFT] / [RIGHT] the cursor; [YES] the cursor's step back to straight
 * Every change is put in the pattern's wishes record at once (GR_TAG; OFF removes it); it reaches the stored pattern at
 * stock's next save of it (as the chorus TYPE in the kit's: docs/design/effects/inserts.md).
 * gr_poll lays the playing pattern's field out for the tick (rt.c gr_cur) whenever the pattern or a record changed. */
#include "groove.h"
#include "../waverider/widgets.h"

#define IT_KEY 0
#define IT_KNOB 1
#define F_PRESS 0x01u
#define F_REPEAT 0x08u
#define F_RELEASE 0x10u
enum { K_TEMPO = 9, K_YES = 10, K_UP = 11, K_NO = 12, K_LEFT = 13, K_DOWN = 14, K_RIGHT = 15, K_FUNC = 17,
       K_KEYBOARD = 18, K_RECORD = 19, K_STOP = 21, K_PTN = 23, K_TRIG1 = 25, K_ENC_A = 41, K_ENC_H = 48 };
enum { KNOB_E = 5, KNOB_F = 6, KNOB_G = 7, KNOB_H = 8 };

#define TITLE_FONT 0x44508EF8u                  /* MACHINE SEL's and PERFORM's title (cue/page.c) */
#define TEXT_FONT  0x44508ED8u
#define SET_DIRTY ((void (*)(void *))0x4011D5DEu)
#define BAR_X0 1                                /* the 16 bars: 8 pixels a step, 6 lit */
#define BAR_Y0 29                               /* their foot (canvas y counts up; the knobs reach y 25) */
#define BAR_H 24                                /* weight 96: up to y 52, under the title bar */
#define CELL_W 32
#define ROW_Y 1

extern int wish_get(u32 item, u32 tag, u8 *out, u32 max);              /* csrc/wishes/wish.h */
extern int wish_put(u32 item, u32 tag, const u8 *v, u32 vlen);
extern volatile u32 wish_edits;
extern u32 smp_held_lo;                                                 /* rec.c: the keys held */
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
extern void lc_msg_local(const char *text, u32 dur_100ms);             /* csrc/livectl/msg.c */

struct preset { char name[5]; u8 len; u8 w[4]; };
/* dnfw.groove.PRESETS: OFF, STRT, swing on 16ths (S54..S71: the first of each pair that % of the pair), on 8ths
 * (E54..E71), PUSH, SHFL (2:1), LAZY. Ours (no other firmware's values) */
static const struct preset presets[] = {
    {"OFF", 0, {0}}, {"STRT", 2, {24, 24}},
    {"S54", 2, {54, 46}}, {"S58", 2, {58, 42}}, {"S62", 2, {62, 38}}, {"S66", 2, {66, 34}}, {"S71", 2, {71, 29}},
    {"E54", 4, {54, 54, 46, 46}}, {"E58", 4, {58, 58, 42, 42}}, {"E62", 4, {62, 62, 38, 38}},
    {"E66", 4, {66, 66, 34, 34}}, {"E71", 4, {71, 71, 29, 29}},
    {"PUSH", 2, {44, 56}}, {"SHFL", 2, {64, 32}}, {"LAZY", 4, {26, 25, 24, 21}},
};
#define PRESETS (sizeof presets / sizeof presets[0])

static u8 open_ = 0, cur = 0, shown_dirty = 0;
static u32 taken = 0;                           /* keys whose press the page took: their repeats and release too */
static u32 seen_pat = 0, seen_edits = 0xFFFFFFFFu;
volatile u32 gr_layouts = 0, gr_puts = 0, gr_refused = 0, gr_opens = 0;

/* the field (GR_FIELD bytes) of the playing pattern -> 1 and V, 0: none (or not one this build plays: then OFF) */
static int field_of(u32 pat, u8 *v)
{
    if (!pat || wish_get(pat, GR_TAG, v, GR_FIELD) != (int)GR_FIELD)
        return 0;
    if (v[0] != GR_VERSION || v[1] < 1u || v[1] > GR_STEPS || v[2] > GR_DRIFT_MAX)
        return 0;
    for (u32 j = 0; j < v[1]; j++)
        if (v[4 + j] < GR_W_MIN || v[4 + j] > GR_W_MAX)
            return 0;
    return 1;
}

static void layout(u32 pat)
{
    u8 v[GR_FIELD];
    if (!field_of(pat, v)) {
        gr_cur = 0;
        return;
    }
    struct gr_tab *t = gr_cur == &gr_tabs[0] ? &gr_tabs[1] : &gr_tabs[0];
    u32 sum = 0;
    for (u32 j = 0; j < GR_STEPS; j++) {
        t->cum[j] = (u16)sum;
        t->w[j] = v[4 + j];
        if (j < v[1])
            sum += v[4 + j];
    }
    t->pat = pat;
    t->len = v[1];
    t->wsum = (u16)sum;
    t->drift = v[2];
    gr_cur = t;                                 /* one long: the tick sees the old table or the new one */
    gr_layouts++;
}

void gr_poll(void *screen)
{
    u32 pat = SEQ_PLAYPAT, ed = wish_edits;
    if (pat != seen_pat || ed != seen_edits) {
        seen_pat = pat;
        seen_edits = ed;
        layout(pat);
        if (open_)
            shown_dirty = 1;
    }
    if (open_ && shown_dirty && screen) {
        shown_dirty = 0;
        SET_DIRTY(screen);
    }
}

int gr_visible(void)
{
    return open_ != 0;
}

/* the field to edit: the pattern's, or a straight one of LEN 2 when it has none */
static void current(u8 *v)
{
    if (field_of(SEQ_PLAYPAT, v))
        return;
    v[0] = GR_VERSION;
    v[1] = 2;
    v[2] = 0;
    v[3] = 1;
    for (u32 j = 0; j < GR_STEPS; j++)
        v[4 + j] = GR_W_STRAIGHT;
}

static void put(const u8 *v, u32 n)
{
    u32 pat = SEQ_PLAYPAT;
    if (pat && wish_put(pat, GR_TAG, v, n) == 0)
        gr_puts++;
    else
        gr_refused++;
    shown_dirty = 1;
}

static void set_preset(u32 i)
{
    u8 v[GR_FIELD];
    const struct preset *p = &presets[i];
    if (!p->len) {
        put(v, 0);                              /* OFF: no field, stock's swing */
        return;
    }
    current(v);
    v[1] = p->len;
    v[3] = (u8)i;
    for (u32 j = 0; j < GR_STEPS; j++)
        v[4 + j] = p->w[j % p->len];
    put(v, GR_FIELD);
}

static int clampi(int x, int lo, int hi)
{
    return x < lo ? lo : x > hi ? hi : x;
}

static u32 preset_now(void)
{
    u8 v[GR_FIELD];
    if (!field_of(SEQ_PLAYPAT, v))
        return 0;
    return v[3] < PRESETS ? v[3] : GR_CUSTOM;
}

static void turn(u32 knob, int d)
{
    u8 v[GR_FIELD];
    if (knob == KNOB_F) {
        u32 p = preset_now();
        set_preset((u32)clampi((p == GR_CUSTOM ? 1 : (int)p) + d, 0, (int)PRESETS - 1));
        return;
    }
    current(v);
    if (knob == KNOB_E) {
        if (cur >= v[1])
            return;
        v[4 + cur] = (u8)clampi(v[4 + cur] + d, GR_W_MIN, GR_W_MAX);
        v[3] = GR_CUSTOM;
    } else if (knob == KNOB_G) {
        v[2] = (u8)clampi(v[2] + d, 0, GR_DRIFT_MAX);
    } else if (knob == KNOB_H) {
        v[1] = (u8)clampi(v[1] + d, 1, GR_STEPS);
        v[3] = GR_CUSTOM;
        if (cur >= v[1])
            cur = (u8)(v[1] - 1u);
    } else {
        return;
    }
    put(v, GR_FIELD);
}

static int stays_stock(u32 code)
{
    return (code >= K_TRIG1 && code < K_TRIG1 + 16u) || code == K_KEYBOARD || (code >= K_RECORD && code <= K_STOP)
           || code == K_FUNC || code == K_PTN;
}

static void set_open(int on)
{
    open_ = (u8)on;
    shown_dirty = 1;
    if (on) {
        cur = 0;
        gr_opens++;
    }
}

static void key(u32 code)
{
    u8 v[GR_FIELD];
    current(v);
    if (code == K_LEFT && cur > 0)
        cur--;
    else if (code == K_RIGHT && cur + 1u < v[1])
        cur++;
    else if (code == K_UP || code == K_DOWN)
        turn(KNOB_E, code == K_UP ? 1 : -1);
    else if (code == K_YES && cur < v[1] && field_of(SEQ_PLAYPAT, v)) {
        v[4 + cur] = GR_W_STRAIGHT;
        v[3] = GR_CUSTOM;
        put(v, GR_FIELD);
    }
    shown_dirty = 1;
}

/* rec.c smp_ui_pop, before the meter's [TEMPO] taps (ovw_key): -> 1 when the item is the page's (then dropped) */
int gr_key(const u8 *it)
{
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    if (it[0] == IT_KEY && code < 32u && (taken >> code & 1u)) {
        if (!down)
            taken &= ~(1u << code);
        else if (open_ && !(flags & F_REPEAT))
            key(code);                          /* a press again before its release came (a stock screen took it) */
        else if (open_ && (code == K_UP || code == K_DOWN))
            key(code);                          /* a held arrow: stock's repeats step on */
        return 1;
    }
    if (it[0] == IT_KEY && down && !(flags & F_REPEAT) && code == K_TEMPO && (smp_held_lo >> K_PTN & 1u)
        && !(smp_held_lo >> K_FUNC & 1u)) {
        taken |= 1u << K_TEMPO;
        set_open(!open_);
        return 1;
    }
    if (!open_)
        return 0;
    if (it[0] == IT_KNOB) {
        if (code >= KNOB_E && code <= KNOB_H) {
            int d = (s8)it[8];
            if (d)
                turn(code, d);
        }
        return 1;                               /* the page covers stock's: every knob ours */
    }
    if (it[0] != IT_KEY || !down || code >= 64u || stays_stock(code))
        return 0;
    if (code < 32u)
        taken |= 1u << code;
    if (flags & F_REPEAT)
        return 1;
    if (code == K_NO) {
        set_open(0);
        return 1;
    }
    if ((code >= K_YES && code <= K_RIGHT) || (code >= K_ENC_A && code <= K_ENC_H)) {
        key(code);
        return 1;
    }
    set_open(0);                                /* a page key: ours closes, stock's acts */
    taken &= code < 32u ? ~(1u << code) : ~0u;
    return 0;
}

/* stock's title bar: the text drawn, then the bar inverted round it (cue/page.c) */
static void invert(void *c, int x0, int y0, int x1, int y1)
{
    const int *cv = (const int *)c;
    u32 *bits = (u32 *)cv[4];
    for (int x = x0; x <= x1; x++)
        for (int y = y0; y <= y1; y++)
            if (x >= 0 && y >= 0 && x < cv[1] && y < cv[2])
                bits[x * cv[3] + (y >> 5)] ^= 0x80000000u >> (y & 31);
}

static int bar_h(u32 w)
{
    return (int)((w * BAR_H + GR_W_MAX / 2u) / GR_W_MAX);
}

static void bars(void *c, const u8 *v, int on)
{
    int straight = bar_h(GR_W_STRAIGHT);
    for (u32 j = 0; j < GR_STEPS; j++) {
        int x = BAR_X0 + 8 * (int)j;
        if (!on || j >= v[1]) {
            cv_fill(c, x + 2, BAR_Y0, x + 3, BAR_Y0, 1);
            continue;
        }
        int h = bar_h(v[4 + j]);
        cv_fill(c, x, BAR_Y0, x + 5, BAR_Y0 + h - 1, 1);
        if (h < straight)
            cv_fill(c, x + 2, BAR_Y0 + straight - 1, x + 3, BAR_Y0 + straight - 1, 1);
        else
            cv_fill(c, x + 2, BAR_Y0 + straight - 1, x + 3, BAR_Y0 + straight - 1, 0);
        if (j == cur)
            cv_fill(c, x, BAR_Y0 - 2, x + 5, BAR_Y0 - 2, 1);
    }
}

void gr_draw(void *c)
{
    u8 v[GR_FIELD];
    int on = field_of(SEQ_PLAYPAT, v);
    if (!on)
        current(v);
    u32 p = on ? (v[3] < PRESETS ? v[3] : GR_CUSTOM) : 0;
    cv_fill(c, 0, 0, 127, 63, 0);
    WG_TEXT(c, TITLE_FONT, 2, 56, 0, "%s", "GROOVE");
    WG_TEXT(c, TITLE_FONT, 84, 56, 0, "%s", p == GR_CUSTOM ? "CUSTOM" : presets[p].name);
    invert(c, 0, 55, 127, 63);
    bars(c, v, on);
    int w = on && cur < v[1] ? v[4 + cur] : GR_W_STRAIGHT;
    WG_KNOB(0, (w * 127 / (int)GR_W_MAX) << 8, c, 0 * CELL_W + 7, ROW_Y + 7, 0);
    WG_LABEL(c, WG_FONT_LABEL, 0 * CELL_W + CELL_W / 2, ROW_Y, 1, 0, "XXXX", "W%d", w);
    WG_LABEL(c, WG_FONT_LABEL, 1 * CELL_W + CELL_W / 2, ROW_Y + 9, 1, 0, "XXXXXX", "%s",
             p == GR_CUSTOM ? "CUST" : presets[p].name);
    WG_LABEL(c, WG_FONT_LABEL, 1 * CELL_W + CELL_W / 2, ROW_Y, 1, 0, "XXXX", "%s", "PRST");
    WG_KNOB(0, (on ? v[2] : 0) << 8, c, 2 * CELL_W + 7, ROW_Y + 7, 0);
    WG_LABEL(c, WG_FONT_LABEL, 2 * CELL_W + CELL_W / 2, ROW_Y, 1, 0, "XXXX", "%s", "DRFT");
    WG_KNOB(0, ((int)v[1] * 127 / (int)GR_STEPS) << 8, c, 3 * CELL_W + 7, ROW_Y + 7, 0);
    WG_LABEL(c, WG_FONT_LABEL, 3 * CELL_W + CELL_W / 2, ROW_Y, 1, 0, "XXXX", "LEN%d", (int)v[1]);
}
