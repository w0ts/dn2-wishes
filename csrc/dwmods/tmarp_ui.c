/* SPDX-License-Identifier: GPL-3.0-or-later */
/* The ARP menu's SHUF, RAND and TM (tmarp.c; Digiwerk's arp-modes 0.4 menu, ported: credits in dw2.h). The UI task
 * only: MODE's name, knob A (MODE) and knob E (LOOP CHANGE in TM, STEP OFFSET otherwise), and the step graph of the
 * TM loop. Its stock sites: dnfw.waverider.coldfire AM_*_SITE (the menu's vtable slots 4 and 11, MODE's name table,
 * three calls), each checked stock there. */
#include "dw2.h"

/* the menu's stock helpers (the ARP menu finds its sound the same way; Digiwerk's research). Stock returns every
 * value in d0, pointers too, where our gcc reads a pointer result from a0: the routines that return a pointer are
 * declared returning u32 and cast (the symbols gate step) */
#define PROJECT    ((u32 (*)(void))0x4018ac5a)
#define P_TRACKS   ((u32 (*)(u32))0x4003e40e)
#define P_SOUNDS   ((u32 (*)(u32))0x4003e41a)
#define TRACK_OF   ((int (*)(u32))0x40046bfe)
#define SOUND_OF   ((u32 (*)(u32, int))0x40030e66)
#define GET_MODE   ((int (*)(void *))0x4004be74)
#define SET_MODE   ((void (*)(void *, int))0x4004bea4)
#define GET_LENM1  ((int (*)(void *))0x4004bba0)
#define GET_RANGE  ((int (*)(void *))0x4004c0aa)
#define STEP_ON    ((int (*)(void *, int))0x4004bd06)
#define GET_OFS    ((int (*)(void *, int))0x4004bc3c)
#define SET_OFS    ((void (*)(void *, int, int))0x4004bc84)
#define MENU_DRAW  ((void (*)(void *, void *))0x40018818)  /* ArpSetupMenuView slot 4 */
#define MENU_TICK  ((void (*)(void *))0x40019a72)          /* ArpSetupMenuView slot 11 */
#define INVALIDATE ((void (*)(void *))0x4011ca9a)
#define FILL       ((void (*)(void *, int, int, int, int, int))0x40114b22)   /* x0, y0, x1, y1 (inclusive), colour */
#define HLINE      ((void (*)(void *, int, int, int, int))0x40113fd4)        /* x0, y, x1, colour */
#define DOTS_V     ((void (*)(void *, int, int, int, int))0x40114346)        /* x, y0, y1, colour: dotted */
#define FONT       ((u32 (*)(void *))0x40115fe4)
#define TEXT       ((void (*)(void *, void *, int, int, int, int, const char *, const char *, ...))0x40115948)
#define SMALL      ((void *)0x44508ed8)                 /* the font of the menu's knob labels */
#define T_XXX      ((const char *)0x40217572)           /* "XXX", the value's width */
#define T_D        ((const char *)0x4021517a)           /* "%d" */
/* The screen's y runs up from the bottom row (0) to the top (63). */

const char am_s_tm[] = "TM";                            /* MODE's eighth name (0x401d4f38) */
static const char am_s_loop[] = "LOOP";
static const char am_s_change[] = "CHANGE";
u32 am_drawn;           /* what the ARP menu drew last in TM; its tick redraws when the loop has moved since */

static int ui_track(void)
{
    return TRACK_OF(P_TRACKS(PROJECT())) & 15;
}

static void *ui_sound(int t)
{
    return (void *)SOUND_OF(P_SOUNDS(PROJECT()), t);
}

static int mode_of(void *snd)
{
    return (signed char)GET_MODE(snd);
}

static int tm_len(int len_m1)
{
    int len = len_m1 + 1;

    return len < 1 ? 1 : len > 16 ? 16 : len;
}

/* the menu's MODE name (jsr from 0x400188de, for getMode): TM's for TM, CYCL's for what plays as CYCL */
int am_mode_name(void *snd)
{
    int m = mode_of(snd);

    if (am_is_tm(m))
        return 7;
    if (m < 0 || m > 7)
        return 4;
    return m;
}

/* knob A (jsr from 0x40018eee, for setMode(snd, MODE + the turn)): OFF .. RAND, TM, holding at TM */
void am_knob_mode(void *snd, int v)
{
    int cur = mode_of(snd), t = ui_track(), at, to;
    int d = (signed char)(v - cur);                     /* the turn (the stock adds it to MODE in 8 bits) */

    at = am_is_tm(cur) ? 7 : cur < 0 || cur > 7 ? 4 : cur;
    to = at + d;
    if (to < 0)
        to = 0;
    if (to > 7)
        to = 7;
    if (am_is_tm(cur)) {
        if (to == 7)
            return;
        am_chg[t] = (u8)(cur - 7);
    }
    if (to == 7) {
        if (am_chg[t] > 100)
            am_chg[t] = 0;
        am_seed(&am_tml[t]);
        SET_MODE(snd, 7 + am_chg[t]);
    } else
        SET_MODE(snd, to);
}

/* knob E (jsr from 0x400190ae, for setOffset(snd, step, offset + the turn)): in TM, LOOP CHANGE 0..100 */
void am_knob_e(void *snd, int step, int v)
{
    int cur = mode_of(snd), c;

    if (!am_is_tm(cur)) {
        SET_OFS(snd, step, v);
        return;
    }
    c = cur - 7 + (v - GET_OFS(snd, step));
    if (c < 0)
        c = 0;
    if (c > 100)
        c = 100;
    am_chg[ui_track()] = (u8)c;
    if (c != cur - 7)
        SET_MODE(snd, 7 + c);
}

/* the loop's bars, 1..21 for each step: the step's note's place in the pool (or its value with no note held) */
static void tm_bars(int t, void *snd, int len, u8 *h)
{
    struct am_tm *s = &am_tml[t];
    int lo = am_held_note(DW2_HELD + 4 * t, 0), n = 0;
    struct am_pool p;

    if (lo >= 0) {
        am_pool(&p, t, lo, (signed char)GET_RANGE(snd));
        n = p.n;
    }
    for (int i = 0; i < len; i++) {
        if (n > 1)
            h[i] = (u8)(1 + am_place(s->v[i], n) * 20 / (n - 1));
        else if (lo >= 0)
            h[i] = 1;
        else
            h[i] = (u8)(1 + s->v[i] * 20 / 255);
    }
}

static u32 mix(u32 x, u32 y)
{
    return (x << 5 | x >> 27) ^ y;
}

/* what the graph shows: the loop, the notes and scale it is put on, LEN, the step playing */
static u32 tm_sig(int t, void *snd)
{
    struct am_tm *s = &am_tml[t];
    int root, cls = dw2_key(t, &root);                  /* the key first: C leaves the order of mix's arguments open */
    u32 x = mix((u32)cls, (u32)root);

    for (int i = 0; i < 16; i++)
        x = mix(x, s->v[i]);
    x = mix(x, (u32)am_held_note(DW2_HELD + 4 * t, 0));
    x = mix(x, (u32)(u8)GET_LENM1(snd));
    x = mix(x, (u32)(u8)GET_RANGE(snd));
    x = mix(x, (u32)(u8)GET_MODE(snd));
    x = mix(x, DW2_HEADS[t] ? *(volatile u32 *)(void *)(DW2_ARPST + 40 * t) : 0xffu);
    return x | 1u;
}

/* ArpSetupMenuView slot 4: the stock menu, then in TM LOOP CHANGE on knob E and the loop in the step graph */
void am_menu_draw(void *view, void *bm)
{
    int t, m, len;
    void *snd, *font;
    u8 h[16];

    MENU_DRAW(view, bm);
    t = ui_track();
    snd = ui_sound(t);
    m = mode_of(snd);
    if (!am_is_tm(m)) {
        am_drawn = 0;
        return;
    }
    len = tm_len(GET_LENM1(snd));
    FILL(bm, 0, 8, 0x1b, 0x21, 0);                      /* knob E's column, above its (E) */
    font = (void *)FONT(SMALL);
    TEXT(bm, font, 0xf, 0x19, 1, 0, am_s_loop, am_s_loop);
    TEXT(bm, font, 0xf, 0x13, 1, 0, am_s_change, am_s_change);
    TEXT(bm, font, 0xf, 9, 1, 0, T_XXX, T_D, m - 7);
    FILL(bm, 0x1e, 4, 0x63, 0x1f, 0);                   /* the step graph, above the row of squares */
    tm_bars(t, snd, len, h);
    for (int i = 0; i < len; i++) {
        int x = 0x21 + 4 * i;
        if ((u8)STEP_ON(snd, i))
            FILL(bm, x, 7, x + 2, 8 + h[i], 1);         /* 3 px at least */
        else
            FILL(bm, x + 1, 7, x + 1, 7, 1);            /* a rest: one dot */
    }
    if (DW2_HEADS[t]) {                                 /* the arp is playing: its step */
        int p = (int)*(volatile u32 *)(void *)(DW2_ARPST + 40 * t);
        if (p >= 0 && p < len)
            HLINE(bm, 0x21 + 4 * p, 5, 0x23 + 4 * p, 1);
    }
    DOTS_V(bm, 0x21 + 4 * len, 7, 0x1f, 1);             /* the loop's end, as the stock marks LEN */
    am_drawn = tm_sig(t, snd);
}

/* ArpSetupMenuView slot 11, the menu's tick: the stock tick, then a redraw in TM when the loop has moved */
void am_menu_tick(void *view)
{
    int t;
    void *snd;

    MENU_TICK(view);
    t = ui_track();
    snd = ui_sound(t);
    if (am_is_tm(mode_of(snd)) && tm_sig(t, snd) != am_drawn)
        INVALIDATE(view);
}
