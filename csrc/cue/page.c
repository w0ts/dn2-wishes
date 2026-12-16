/* The cue screen (v1.0.1, the User 2026-12-04: "when we double tap funct: the screen should swich to a screen with two
 * knobs. Knob A: main/cue mix for the usb out ... Knob B: usb volume out"; docs/design/sampling/cue-usb.md section 10).
 *
 * Shown while cue mode is held (cue.c: FUNC clicked, then pressed and held, only in USB CUE), over
 * whatever page is up; stock's page is back when FUNC is let go. Drawn by page.c wr_screen as our other full pages
 * (PERFORM, the JANK page): the canvas cleared, a title bar as stock's (its text, the bar inverted round it), and the
 * two knobs in stock's own cell widgets and places (widgets.h, as the send pages' second page, csrc/fxpage):
 *   A (place 0)  MIX  cue_bal 0..127: 0 main alone, 127 the cue alone, both full at 63 / 64 (1.1.0; cue.c the law;
 *                with nothing cued at 127: the USB pair silent)
 *   B (place 1)  VOL  cue_vol 0..127: the USB out volume (cue.c applies it, or the host's DAC with LIVE ON's LC_DACVOL)
 * each over its label, its value under it. The title's right end names the cued track (T1..T16) or "--". */
typedef unsigned int u32;
typedef unsigned char u8;
typedef unsigned short u16;

#include "../waverider/widgets.h"

#define TITLE_FONT 0x44508EF8u                  /* MACHINE SEL's and PERFORM's title (perf.c) */
#define VALUE_Y    15                           /* the values' row: under the labels (y 27), above the bottom */

extern volatile u8 cue_on, cue_vol, cue_bal;
extern volatile u16 cue_state;
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);

int cue_visible(void)
{
    return cue_on != 0;
}

/* stock's title bar: black text on the lit bar (perf.c title): the text drawn, then the bar inverted round it */
static void invert(void *c, int x0, int y0, int x1, int y1)
{
    const int *cv = (const int *)c;
    u32 *bits = (u32 *)cv[4];
    for (int x = x0; x <= x1; x++)
        for (int y = y0; y <= y1; y++)
            if (x >= 0 && y >= 0 && x < cv[1] && y < cv[2])
                bits[x * cv[3] + (y >> 5)] ^= 0x80000000u >> (y & 31);
}

static void knob(void *c, int s, const char *name, int v)
{
    wg_knob(c, s, v);
    wg_label(c, s, name);
    WG_LABEL(c, WG_FONT_LABEL, wg_x(s) + 9, VALUE_Y, 1, 0, "XXXX", "%d", v);
}

void cue_draw(void *c)
{
    u32 st = cue_state, mode = (st >> 8) & 3u;
    cv_fill(c, 0, 0, 127, 63, 0);
    WG_TEXT(c, TITLE_FONT, 2, 56, 0, "%s", "CUE");
    if (mode)
        WG_LABEL(c, WG_FONT_LABEL, 112, 57, 1, 0, "XXXX", "T%u", (st & 15u) + 1u);
    else
        WG_LABEL(c, WG_FONT_LABEL, 112, 57, 1, 0, "XXXX", "--");
    invert(c, 0, 55, 127, 63);
    knob(c, 0, "MIX", cue_bal);
    knob(c, 1, "VOL", cue_vol);
}
