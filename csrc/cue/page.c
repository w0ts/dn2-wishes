/* The cue screen (v1.0.1, the User 2026-12-04: "when we double tap funct: the screen should swich to a screen with two
 * knobs. Knob A: main/cue mix for the usb out ... Knob B: usb volume out"; docs/design/sampling/cue-usb.md section 10).
 * Redesigned (2026-12-21, the User: "the mix button should be a left right slider, with main on left and cue on right.
 * redesign the CUE screen so that is looks nice").
 *
 * Shown while cue mode is held (cue.c: FUNC clicked, then pressed and held, a host streaming in USB CUE or Overbridge), over
 * whatever page is up; stock's page is back when FUNC is let go. Drawn by page.c wr_screen as our other full pages
 * (PERFORM, the JANK page): the canvas cleared, a title bar as stock's (its text, the bar inverted round it):
 *   title        CUE, and at its right end the 16 tracks as a map in fours (2026-12-22, multi-track cue): a 3 x 5 box
 *                for each cued track, a dot for the others (until then the one cued track, T1..T16, or "--")
 *   MIX (knob A, the only MIX control) a left-right slider, MAIN on the left, CUE on the right, its thumb at cue_bal 0..127 (0 main alone,
 *                127 the cue alone, both full at noon, 63 / 64: cue.c's law), a tick at noon; under it, centred, the
 *                fader's position as the cue's share in % (2026-12-22, the User: "keep the a button for mix, but just
 *                put the percentage of cue (not 0-127) there"): "CUE 0%" at 0 (all main) .. "CUE 50%" at noon (63 /
 *                64) .. "CUE 100%" at 127 (all cue); the position, not the law's gains (until 2026-12-22 each end
 *                showed its side's gain, M(A) / C(A))
 *   the bottom row, in the places of knobs F..H (2026-12-21, the User: "cue screen A for mix, E for mix. G usb/overbrige
 *   out, H: main/headphone out = cue/normal"; 2026-12-22: "B should not move vol. remove the knob displayed on E. only
 *   keep the crossfader on A"):
 *   E  (empty: MIX is A's slider alone)
 *   F  VOL   stock's dial, cue_vol 0..127 (knob F alone)
 *   G  USB   stock's toggle: ON = the cue on USB, USB CUE's channels 3 / 4 or Overbridge's 40 / 41 (cue_usbon; the User:
 *            "one toggle for enabling the usb audio (ch 3/4) or overbridge (input channels) cue output")
 *   H  OUT   stock's toggle, its label the value: CUE = MAIN OUT and the headphones play the headphone mix, NORMAL =
 *            stock's main mix (cue_out; the User: "one toggle for main output (replace main output on dn2 with cue)") */
typedef unsigned int u32;
typedef unsigned char u8;
typedef unsigned short u16;

#include "../waverider/widgets.h"

#define TITLE_FONT 0x44508EF8u                  /* MACHINE SEL's and PERFORM's title (perf.c) */
#define TEXT_FONT  0x44508ED8u                  /* the grid's label font (msg.c's, the JANK page's) */
#define CENTRED    2

/* the MIX slider (canvas y counts up from the bottom) */
#define SL_X0      26                           /* its rail's ends: 77 pixels, noon (63.5) at x 64 */
#define SL_X1      102
#define SL_Y       41                           /* the rail's row */
#define SL_SIDE_Y  38                           /* MAIN / CUE beside it */
#define SL_PCT_Y   29                           /* the cue's share under it */

/* the title's track map (2026-12-22, multi-track cue): 16 cells of 4 pixels, a 2-pixel gap after each four, x 58..124 */
#define MAP_X      58
#define MAP_Y      57

/* the bottom row: the cells of knobs F..H (E's left empty), 32 pixels each, stock's widgets 7 pixels in (as widgets.h's grid) */
#define CELL_W     32
#define F_X        32
#define G_X        64
#define H_X        96
#define ROW_Y      1

extern volatile u8 cue_on, cue_vol, cue_bal, cue_out, cue_usbon;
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

/* the fader's position as the cue's share in %, rounded: 0 -> 0, 63 and 64 -> 50, 127 -> 100 */
static int cue_share(int a)
{
    return (a * 200 + 127) / 254;
}

static void slider(void *c, int a)
{
    int x = SL_X0 + (a * (SL_X1 - SL_X0) + 63) / 127;
    WG_TEXT(c, TEXT_FONT, 12, SL_SIDE_Y, CENTRED, "%s", "MAIN");
    WG_TEXT(c, TEXT_FONT, 116, SL_SIDE_Y, CENTRED, "%s", "CUE");
    cv_fill(c, SL_X0, SL_Y, SL_X1, SL_Y, 1);                    /* the rail */
    cv_fill(c, SL_X0, SL_Y - 2, SL_X0, SL_Y + 2, 1);            /* its end stops */
    cv_fill(c, SL_X1, SL_Y - 2, SL_X1, SL_Y + 2, 1);
    cv_fill(c, 64, SL_Y + 3, 64, SL_Y + 5, 1);                  /* noon, above and under */
    cv_fill(c, 64, SL_Y - 5, 64, SL_Y - 3, 1);
    cv_fill(c, x - 3, SL_Y - 4, x + 3, SL_Y + 4, 0);            /* the thumb: a box with a dark notch */
    cv_fill(c, x - 2, SL_Y - 4, x + 2, SL_Y + 4, 1);
    cv_fill(c, x, SL_Y - 2, x, SL_Y + 2, 0);
    WG_LABEL(c, WG_FONT_LABEL, 64, SL_PCT_Y, 1, 0, "XXXXXXXX", "CUE %d%%", cue_share(a));
}

static void toggle(void *c, int x, const char *name, int on)
{
    WG_TOGGLE(0, on ? 0x100 : 0, c, x + 7, ROW_Y + 7, 0);
    WG_LABEL(c, WG_FONT_LABEL, x + CELL_W / 2, ROW_Y, 1, 0, "XXXXXX", "%s", name);
}

static void bottom_row(void *c)
{
    WG_KNOB(0, cue_vol << 8, c, F_X + 7, ROW_Y + 7, 0);                              /* F: VOL */
    WG_LABEL(c, WG_FONT_LABEL, F_X + CELL_W / 2, ROW_Y, 1, 0, "XXXX", "%s", "VOL");
    toggle(c, G_X, "USB", cue_usbon);                                                /* G: USB / Overbridge */
    toggle(c, H_X, cue_out ? "CUE" : "NORMAL", cue_out);                             /* H: MAIN OUT, headphones */
}

void cue_draw(void *c)
{
    u32 m = cue_state;
    cv_fill(c, 0, 0, 127, 63, 0);
    WG_TEXT(c, TITLE_FONT, 2, 56, 0, "%s", "CUE");
    for (int k = 0; k < 16; k++) {                              /* the 16 tracks, in fours: a box cued, a dot not */
        int x = MAP_X + 4 * k + 2 * (k >> 2);
        if (m >> k & 1u)
            cv_fill(c, x, MAP_Y, x + 2, MAP_Y + 4, 1);
        else
            cv_fill(c, x + 1, MAP_Y, x + 1, MAP_Y, 1);
    }
    invert(c, 0, 55, 127, 63);
    slider(c, cue_bal);
    bottom_row(c);
}
