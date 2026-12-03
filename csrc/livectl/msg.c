/* Live control, stage 5 (2026-11-24, docs/design/live-control/live-control.md "Stage 5"): MESSAGE, a short text from the USB host shown on
 * the DN2's screen for a while. It changes no parameter and draws only over the page, as our other overlays do.
 *
 *   54 MESSAGE  u8 duration in 100 ms units (0: 1 s), then 1..20 characters 0x20..0x7e -> no data
 *
 * The MIDI task (lc_rx) checks it and leaves it for the UI task under masked interrupts; the UI pass (lc_msg_poll, page.c
 * wr_poll) takes the newest, asks stock for a redraw, and page.c wr_screen draws the box over the finished frame
 * (lc_msg_draw, after everything of ours). When its time is up (or a stock dialog comes up: page.c dialog_yield, the
 * `dialogs` rule) it goes and stock redraws its page. A new message replaces the one showing. Its letters are stock's
 * own (TEXT 0x4011573c with the grid label font, as the list popup, csrc/waverider/popup.c); every character 0x21..0x7e
 * draws in it [M] (the emulator: each one's pixels). */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573Cu)
#define FONT 0x44508ED8u                                    /* the grid's label font (popup.c's) */
#define SET_DIRTY ((void (*)(void *))0x4011D5DEu)
#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* 1,500 a second */
#define PER_100MS 150u
#define DEFAULT_100MS 10u
#define MSG_MAX 20u
/* the box: the canvas counts y up from the bottom (row 63 the top); stock's title bar is y 54..63 */
#define BOX_X0 2
#define BOX_X1 125
#define BOX_Y0 22
#define BOX_Y1 38
#define TEXT_Y 28

#define ST_ARGS 2
#define ST_LEASE 4

extern volatile u8 lc_on;
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);

/* the width of each character 0x21..0x7e in the font, in pixels ([M]: each drawn alone); the next starts one column
 * after it, a space is 2 columns */
static const u8 GLYPH_W[94] = {
    1, 3, 5, 5, 3, 3, 1, 2, 2, 3, 3, 2, 3, 1, 3,             /* ! " # $ % & ' ( ) * + , - . / */
    3, 3, 3, 3, 3, 3, 3, 3, 3, 3,                            /* 0..9 */
    1, 2, 3, 3, 3, 3, 5,                                     /* : ; < = > ? @ */
    3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3,   /* A..Z */
    2, 3, 2, 3, 3, 2,                                        /* [ \ ] ^ _ ` */
    3, 3, 3, 3, 3, 2, 3, 3, 1, 2, 3, 1, 3, 3, 3, 3, 3, 3, 3, 2, 3, 3, 3, 3, 3, 3,   /* a..z */
    3, 1, 3, 4,                                              /* { | } ~ */
};

static char next_text[MSG_MAX + 1] D;                       /* written by the MIDI task (masked) */
static u32 next_dur D = 0;
static volatile u32 next_seq D = 0;
static u32 seen_seq D = 0;
static char text_now[MSG_MAX + 1] D;
static u32 until D = 0;
static int text_x D = 0;
volatile u8 lc_msg_up D = 0;
volatile u32 lc_msgs_shown D = 0;

static u32 irq_off(void)
{
    u32 sr;
    __asm__ volatile("move.w %%sr,%0\n\tmove.w #0x2700,%%sr" : "=d"(sr) : : "cc", "memory");
    return sr;
}

static void irq_on(u32 sr)
{
    __asm__ volatile("move.w %0,%%sr" : : "d"(sr) : "cc", "memory");
}

static int text_width(const char *s)
{
    int w = 0;
    for (; *s; s++)
        w += (*s == ' ' ? 2 : GLYPH_W[(u8)*s - 0x21u] + 1);
    return w > 0 ? w - 1 : 0;
}

/* a character's advance in the font: its width + 1 (a space 2); stage 9's page (jank.c) lays its lines out by it */
int lc_char_adv(u32 ch)
{
    return ch >= 0x21u && ch <= 0x7Eu ? GLYPH_W[ch - 0x21u] + 1 : 2;
}

int lc_msg_visible(void)
{
    return lc_msg_up;
}

/* page.c dialog_yield: a stock dialog up, the message goes (nothing of ours over it) */
void lc_msg_yield(void)
{
    lc_msg_up = 0;
}

/* once a UI pass (page.c wr_poll): a new message up, or the one showing gone when its time is up (a redraw asked for
 * either way: stock's page comes back by its own draw) */
NOJT void lc_msg_poll(void *screen, int dialog)
{
    if (next_seq != seen_seq) {
        u32 sr = irq_off();
        seen_seq = next_seq;
        for (u32 k = 0; k <= MSG_MAX; k++)
            text_now[k] = next_text[k];
        u32 dur = next_dur;
        irq_on(sr);
        if (dialog)                                         /* a stock dialog up: not shown at all */
            return;
        text_x = (128 - text_width(text_now)) / 2;
        until = FRAMES + dur * PER_100MS;
        lc_msg_up = 1;
        lc_msgs_shown++;
        SET_DIRTY(screen);
        return;
    }
    if (lc_msg_up && (int)(FRAMES - until) >= 0) {
        lc_msg_up = 0;
        SET_DIRTY(screen);
    }
}

/* page.c wr_screen, last: the box over the finished frame */
void lc_msg_draw(void *canvas)
{
    if (!lc_msg_up)
        return;
    cv_fill(canvas, BOX_X0, BOX_Y0, BOX_X1, BOX_Y1, 0);
    cv_fill(canvas, BOX_X0, BOX_Y0, BOX_X1, BOX_Y0, 1);     /* the frame */
    cv_fill(canvas, BOX_X0, BOX_Y1, BOX_X1, BOX_Y1, 1);
    cv_fill(canvas, BOX_X0, BOX_Y0, BOX_X0, BOX_Y1, 1);
    cv_fill(canvas, BOX_X1, BOX_Y0, BOX_X1, BOX_Y1, 1);
    TEXT(canvas, FONT, text_x, TEXT_Y, 0, "%s", text_now);
}

/* 2026-12-02 (the User: "use the popup layout we use everywhere else"): a note of our own in this same box
 * (csrc/usbfs/usbnote.c: what the USB link switched to), handed over exactly as the MIDI task's MESSAGE: the next
 * lc_msg_poll takes it (not under a stock dialog), lc_msg_draw draws it, a newer one replaces it. Not tied to live
 * control (JANK OFF shows with it off). TEXT 1..20 characters 0x20..0x7e (cut at 20); DUR_100MS its time (0: 1 s) */
void lc_msg_local(const char *text, u32 dur_100ms)
{
    u32 sr = irq_off();
    u32 m = 0;
    for (; m < MSG_MAX && text[m]; m++)
        next_text[m] = text[m];
    next_text[m] = 0;
    next_dur = dur_100ms ? dur_100ms : DEFAULT_100MS;
    next_seq++;
    irq_on(sr);
}

/* 54 MESSAGE (the MIDI task) */
NOJT u32 lc_msg_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    (void)rp;
    if (n < 5 || n - 4u > MSG_MAX) {
        *st = ST_ARGS;
        return r;
    }
    for (u32 k = 4; k < n; k++)
        if (rq[k] < 0x20u || rq[k] > 0x7Eu) {
            *st = ST_ARGS;
            return r;
        }
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    u32 sr = irq_off();
    u32 m = n - 4u;
    for (u32 k = 0; k < m; k++)
        next_text[k] = (char)rq[4 + k];
    next_text[m] = 0;
    next_dur = rq[3] ? rq[3] : DEFAULT_100MS;
    next_seq++;
    irq_on(sr);
    return r;
}
