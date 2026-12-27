/* Live control, stage 9 (2026-11-25, docs/design/live-control/live-control.md "Stage 9"): JANK MENU. A row JANK in stock's SETTINGS menu,
 * below SYSTEM; YES on it opens our page over the screen, a menu the USB host (the User's jank) draws line by line and
 * drives with the DN2's own keys.
 *
 *   62 JANK PAGE  host -> DN2: u8 flags (bit 0 CLOSE, bit 1 line 0 is a title), u8 sel (255 none), u8 cursor column
 *                 (255 none), u8 n (0..7), n x {u8 len, len & 31 characters 0x20..0x7e} -> no data; the len byte:
 *                 bits 0..4 the length, bit 5 0, bit 6 centred, bit 7 split at the first double space (the part
 *                 after it right-aligned, ending at x 126); bits 6 and 7 not both (stage 9b, 2026-11-26)
 *   63 JANK KEY   push 0xBF: u16 push seq, 0xBF, 0, u8 n (1..8), n x {u8 kind (1 down, 2 up, 3 turn), u8 code, s8 delta}
 *   64 JANK OPEN  push 0xC0 (a request 64 reads the same): u8 open, u8 reason, u16 pages drawn
 *
 * The row (the SETTINGS rebuild 0x4009fbe0, jank.S jk_menu_hook at 0x4009ff88, after SYSTEM's row): one MenuItem made as
 * stock makes its nine (0x40117504(NEW(0x54), label, &yes, icon, &turn), the view's vtable + 8 adds it), YES a
 * std::function {closure {view}, stock's 4-byte closure manager 0x4009f89c, jk_yes}, the turn empty, MIDI CONFIG's icon.
 * Last, so the cursor indexes of stock's rows do not move; every rebuild (at boot, from the menu's constructor, and when
 * its listener fires) adds it again.
 *
 * Only while a menu host is connected (protocol 23, 2026-12-22, the User: "could the jank menu entry only appear when a
 * real yank or optimist (emulating jank) is connected ?"): jk_row adds the row only while live control is on with
 * LIVE ON's bit 6 (live.h LC_MENU, which the User's jank and Optimist set; Fades and the Wishes app never do). Opening
 * SETTINGS does not rebuild its rows, so when that changes jk_poll asks the menu's own rebuild 0x4009fbe0 (what its
 * listener runs) the first UI pass the menu is the screen's top view: at once while SETTINGS is open, else when it
 * next opens. The cursor comes back through stock's setter, which keeps it on a row (the JANK row gone under it: SYSTEM).
 * The page open when the host leaves or drops the bit closes (reason 3).
 *
 * The page is an overlay as TUNING is (page.c wr_screen draws it over the finished frame; the SETTINGS list stays
 * under it): 7 lines of up to 31 characters in the grid label font (TEXT 0x4011573c, 0x44508ed8), 9 px apart (text
 * bottoms 56, 47, .. 2), each at the left, centred or split (left part / right part), line 0 may be a title (a rule
 * under it, never highlighted); on the selected line, no cursor: the line inverted; a cursor: only its character cell
 * inverted (a block cursor). Whole characters only: one that would pass column 126 is not drawn (a split line drops
 * the left part's last ones, never the right part's). Live
 * control off: "JANK NOT CONNECTED" / "NO: BACK"; on, no page yet a second after the open: "WAITING FOR
 * JANK...".
 *
 * Keys while open (jk_pop, from rec.c smp_ui_pop, the UI task): NO closes the page here (reason 1; its press, repeats
 * and release taken from stock, never pushed: the User 2026-12-01, "no should exit"); UP, DOWN, LEFT, RIGHT (jank's
 * navigation), YES, FUNC and the encoder
 * pushes are taken from stock and pushed (press and release; repeats dropped), the encoder turns too (as deltas); the
 * [TRIG] keys, KEYBOARD, RECORD, PLAY, STOP stay stock's; any other key (the page keys 1..8, SETTINGS included, TEMPO,
 * TRK, PAGE, PTN, SONG, LEVEL, VOICE, ARP, PLUS, STACK, MINUS) closes the page (reason 1) and goes on to stock. A stock
 * dialog or the screen saver closes it (page.c dialog_yield, reason 4).
 *
 * Reasons (64): 0 opened from the menu, 1 closed by a key, 2 closed by the host (62 CLOSE), 3 the menu host left while
 * open (protocol 23: the page closes with the row; live control still on without LC_MENU: OPEN (0, 3) pushed; until
 * protocol 22 the page stayed, NOT CONNECTED, and the OPEN push said open 1, reason 3 when it was back; that path is
 * left only for a page opened from a row the menu had not yet rebuilt away), 4 a stock dialog or the screen saver.
 * OPEN is pushed at every change and again every second while open and no page has come since the open (or since live
 * control came back). The pushes go out from live.c lc_poll (one push a UI pass, the shared push seq). */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* 1,500 a second */
#define SET_DIRTY ((void (*)(void *))0x4011D5DEu)
#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573Cu)
#define FONT 0x44508ED8u                                    /* the grid's label font (msg.c's) */
#define CENTRED 2
/* the SETTINGS row (stock 1.12, the rebuild 0x4009fbe0 [R]; coldfire.py JANK_MENU_SITE and LC_GUARDS) */
#define NEW ((u32 (*)(u32))0x40120544u)                     /* operator new: answers in d0 (declared u32, usbcfg.c) */
#define ITEM_MAKE ((void (*)(u32, const char *, void *, u32, void *))0x40117504u)
#define FN_DTOR ((void (*)(void *))0x40188366u)             /* std::function's destructor */
#define MGR_VIEW 0x4009F89Cu                                /* the rows' 4-byte closure {view}: clone, free, typeid */
#define ICON_MIDI 0x44645D5Cu                               /* MIDI CONFIG's icon object */
#define ITEM_BYTES 0x54u
#define REBUILD ((void (*)(u32))0x4009FBE0u)                /* the rows rebuilt, the cursor kept (its listener's call) */
#define MENU_VT 0x401EC7C8u                                 /* DigisharcSettingsMenu, ... */
#define MENU_VIEW_VT 0x401EC864u                            /* ... its View at + 56 (what the screen's view list holds) */
#define MENU_VIEW 56u
#define LC_MENU 0x40u                                       /* live.h: LIVE ON's bit 6, the host draws the JANK menu */

#define ST_ARGS 2
#define ST_LEASE 4

#define IT_KEY 0
#define IT_KNOB 1
#define F_PRESS 0x01u
#define F_REPEAT 0x08u
#define F_RELEASE 0x10u
enum { K_YES = 10, K_NO = 12, K_FUNC = 17, K_KEYBOARD = 18, K_RECORD = 19, K_STOP = 21, K_TRIG1 = 25, K_ENC_A = 41,
       K_ENC_H = 48 };

#define LINES 7u
#define LINE_MAX 31u
#define PAGE_BYTES (4u + LINES * (1u + LINE_MAX))           /* 228 */
#define ROW_Y(i) (56 - 9 * (int)(i))
#define X0 2
#define X_LAST 126                                          /* the last column a character may reach */
#define WAIT_FRAMES 1500u                                   /* a second */
#define KEY_RING 16u                                        /* a power of two */
#define KEYS_PER_PUSH 8u
#define CMD_KEY 63u
#define CMD_OPEN 64u
#define PF_CLOSE 0x01u
#define PF_TITLE 0x02u
#define LB_LEN 0x1Fu                                        /* a line's len byte: the length, */
#define LB_ZERO 0x20u                                       /* a bit that must be 0, */
#define LB_CENTRE 0x40u                                     /* centred between x 1 and 126, */
#define LB_SPLIT 0x80u                                      /* split at its first double space */
#define X_CENTRE0 1                                         /* the centred lines' span: x 1..126 */
#define SPLIT_GAP 2                                         /* the dark columns at least between a split line's parts */
#define CELL_END 3                                          /* the cursor's cell past a part's last character */

enum { R_MENU, R_KEY, R_HOST, R_LEASE, R_DIALOG };

struct jk_page { u8 flags, sel, cur, n; u8 len[LINES], al[LINES]; char txt[LINES][LINE_MAX + 1]; };

extern volatile u8 lc_on;
extern void *wr_screen_obj;
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
extern int lc_char_adv(u32 ch);                             /* msg.c: a character's advance in the font (width + 1) */
extern u32 lc_push(u8 *body, u32 n);                        /* live.c: one push (the shared seq) -> 1 sent */

static struct jk_page next D;                               /* written by the MIDI task (masked) */
static volatile u32 next_seq D = 0;
static u32 seen_seq D = 0;
static struct jk_page page D;                               /* the UI's */
volatile u8 jk_open D = 0;
volatile u8 jk_reason D = R_MENU;
volatile u8 jk_have D = 0;                                  /* a page came since the open (or since live control came back) */
volatile u16 jk_drawn D = 0;                                /* pages shown */
volatile u32 jk_pages D = 0, jk_keys D = 0, jk_klost D = 0; /* pages received; key events pushed, lost */
volatile u32 jk_rows D = 0, jk_opens D = 0;                 /* rows made (the checks), opens from the menu */
volatile u32 jk_rebuilds D = 0;                             /* the menu's rebuild asked here (the row came or went) */
volatile u8 jk_built D = 0;                                 /* the menu's last rebuild added the row */
static u8 asked D = 0xFFu;                                  /* the row state the last rebuild here was asked for */
static u8 was_menu D = 0;
static u32 open_at D = 0;
static u8 open_due D = 0;                                   /* an OPEN push to send */
static u32 open_sent D = 0;
static u8 was_on D = 0;
static u8 shown D = 0;                                      /* what the glass shows: 0 page, 1 blank, 2 waiting, 3 off */
static u8 dirty D = 0;
static u32 taken_lo D = 0, taken_hi D = 0;                  /* keys whose press the page took: their repeats and release too */
static u32 fwd_lo D = 0, fwd_hi D = 0;                      /* ... and pushed: their release is pushed too */
struct jk_ev { u8 kind, code, delta; };
static struct jk_ev ring[KEY_RING] D;
static u32 k_head D = 0, k_tail D = 0;                      /* both the UI task's */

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

/* -- the row -------------------------------------------------------------------------------------------------- */

struct fn { u32 store, pad, mgr, inv; };                    /* a std::function: closure storage, manager, invoker */

void jk_yes(u32 **store, void *item);

/* a menu host is connected: live control on with LC_MENU (live.c lc_poll clears lc_on when the lease, REMOTE CONTROL
 * or USB ends it) */
static u32 menu_host(void)
{
    return (lc_on & LC_MENU) != 0u;
}

/* jank.S jk_menu_hook, from the SETTINGS rebuild after SYSTEM's row: the JANK row, while a menu host is connected */
void jk_row(u32 view)
{
    struct fn yes, turn;
    jk_built = (u8)menu_host();
    if (!jk_built)
        return;
    u32 *cl = (u32 *)NEW(4);
    cl[0] = view;
    yes.store = (u32)cl;
    yes.pad = 0;
    yes.mgr = MGR_VIEW;
    yes.inv = (u32)jk_yes;
    turn.store = turn.pad = turn.mgr = turn.inv = 0;        /* empty, as stock's rows' */
    u32 item = NEW(ITEM_BYTES);
    ITEM_MAKE(item, "JANK", &yes, ICON_MIDI, &turn);
    void (*add)(u32, u32) = (*(void (***)(u32, u32))view)[2];   /* the view's vtable + 8 */
    add(view, item);
    FN_DTOR(&turn);
    FN_DTOR(&yes);
    jk_rows++;
}

static void set_open(u32 on, u32 why)
{
    jk_open = (u8)on;
    jk_reason = (u8)why;
    jk_have = 0;
    open_at = FRAMES;
    open_due = 1;
    dirty = 1;
    if (!on) {
        u32 sr = irq_off();                                 /* keys not yet pushed go with the page */
        k_tail = k_head;
        irq_on(sr);
    }
}

/* YES on the row (the UI task, stock's menu): the page opens over the list */
void jk_yes(u32 **store, void *item)
{
    (void)store;
    (void)item;
    if (!jk_open) {
        set_open(1, R_MENU);
        jk_opens++;
    }
}

int jk_visible(void)
{
    return jk_open;
}

/* page.c dialog_yield: a stock dialog or the screen saver up: the page closes */
void jk_yield(void)
{
    if (jk_open)
        set_open(0, R_DIALOG);
}

/* -- the keys ------------------------------------------------------------------------------------------------- */

static int bit_get(u32 lo, u32 hi, u32 code)
{
    return (int)((code < 32u ? lo >> code : hi >> (code - 32u)) & 1u);
}

static void bit_put(u32 *lo, u32 *hi, u32 code, int on)
{
    u32 *w = code < 32u ? lo : hi, b = 1u << (code & 31u);
    *w = on ? *w | b : *w & ~b;
}

static void key_ev(u32 kind, u32 code, int delta)
{
    if (!lc_on)
        return;
    if (k_head - k_tail >= KEY_RING) {
        jk_klost++;
        return;
    }
    struct jk_ev *e = &ring[k_head & (KEY_RING - 1u)];
    e->kind = (u8)kind;
    e->code = (u8)code;
    e->delta = (u8)delta;
    k_head++;
}

static int forwarded(u32 code)                              /* the keys the page takes and pushes */
{
    return (code >= K_YES && code <= 15u) || code == K_FUNC || (code >= K_ENC_A && code <= K_ENC_H);
}

static int stays_stock(u32 code)                            /* the keys that stay stock's under the page */
{
    return (code >= K_TRIG1 && code < K_TRIG1 + 16u) || code == K_KEYBOARD || (code >= K_RECORD && code <= K_STOP);
}

/* rec.c smp_ui_pop (a stock question not up): -> 1 when the item is the page's (then dropped) */
NOJT int jk_pop(u8 *it)
{
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    if (it[0] == IT_KEY && code < 64u && bit_get(taken_lo, taken_hi, code)) {
        if (!down) {                                        /* the release of a key the page took */
            bit_put(&taken_lo, &taken_hi, code, 0);
            if (bit_get(fwd_lo, fwd_hi, code) && jk_open)
                key_ev(2, code, 0);
            bit_put(&fwd_lo, &fwd_hi, code, 0);
        }
        return 1;                                           /* (its repeats too) */
    }
    if (!jk_open)
        return 0;
    if (it[0] == IT_KNOB) {
        if (code >= 1u && code <= 8u) {
            key_ev(3, code, (signed char)it[8]);
            return 1;
        }
        return 0;
    }
    if (it[0] != IT_KEY || !down || code >= 64u)
        return 0;                                           /* a release whose press the page did not take: stock's */
    if (forwarded(code)) {
        bit_put(&taken_lo, &taken_hi, code, 1);
        if (flags & F_REPEAT)
            return 1;                                       /* (a key held since before the open) */
        if (code == K_NO) {
            set_open(0, R_KEY);                             /* NO closes here, as every page of ours (the OPEN push says so) */
            return 1;
        }
        if (!lc_on)
            return 1;
        bit_put(&fwd_lo, &fwd_hi, code, 1);
        key_ev(1, code, 0);
        return 1;
    }
    if (!stays_stock(code))
        set_open(0, R_KEY);                                 /* a page key and the like: ours closes, stock's acts */
    return 0;
}

/* -- the UI pass ---------------------------------------------------------------------------------------------- */

static int ram_ptr(u32 p)
{
    return p >= 0x44000000u && p < 0x48000000u && !(p & 1u);
}

/* the SETTINGS menu when its View is the screen's top view (the walk of inserts/ovw.c top_view), else 0 */
static u32 settings_top(void)
{
    u32 s = (u32)wr_screen_obj;
    if (!ram_ptr(s))
        return 0;
    u32 node = *(volatile u32 *)(s + 28);
    if (!ram_ptr(node) || node == s + 20)
        return 0;
    u32 v = *(volatile u32 *)(node + 8);
    if (!ram_ptr(v) || *(volatile u32 *)v != MENU_VIEW_VT || *(volatile u32 *)(v - MENU_VIEW) != MENU_VT)
        return 0;
    return v - MENU_VIEW;
}

/* the row comes or goes with the menu host: the menu's own rebuild, once per change, when SETTINGS is the top view */
static void row_follow(u32 want)
{
    if (want == jk_built) {
        asked = 0xFFu;
        return;
    }
    if (asked == want)
        return;
    u32 menu = settings_top();
    if (!menu)
        return;
    asked = (u8)want;
    jk_rebuilds++;
    REBUILD(menu);
    dirty = 1;                                              /* the list redrawn (jk_poll's SET_DIRTY) */
}

static u32 want_shown(void)
{
    if (!lc_on)
        return 3;
    if (jk_have)
        return 0;
    return FRAMES - open_at >= WAIT_FRAMES ? 2 : 1;
}

/* once a UI pass (page.c wr_poll, after live.c lc_poll): a new page taken, the waiting texts, the OPEN pushes due */
NOJT void jk_poll(void *screen, int dialog)
{
    if (dialog)
        jk_yield();
    if (next_seq != seen_seq) {
        u32 sr = irq_off();
        seen_seq = next_seq;
        const u8 *a = (const u8 *)&next;
        u8 *b = (u8 *)&page;
        for (u32 k = 0; k < sizeof page; k++)
            b[k] = a[k];
        irq_on(sr);
        if (page.flags & PF_CLOSE) {
            if (jk_open)
                set_open(0, R_HOST);
        } else if (jk_open) {
            jk_have = 1;
            jk_drawn++;
            dirty = 1;
        }
    }
    u8 on = lc_on;
    u8 host = (u8)menu_host();
    if (host != was_menu) {
        was_menu = host;
        if (!host && jk_open)
            set_open(0, R_LEASE);                           /* the menu host left or dropped the bit: the page goes */
    }
    row_follow(host);
    if (on != was_on) {
        was_on = on;
        if (jk_open) {
            jk_reason = R_LEASE;
            jk_have = 0;
            open_at = FRAMES;
            open_due = on;
            dirty = 1;
        }
    }
    if (jk_open && on && !jk_have && FRAMES - open_sent >= WAIT_FRAMES)
        open_due = 1;                                       /* until a page comes */
    if (jk_open && want_shown() != shown)
        dirty = 1;
    if (dirty && screen) {
        dirty = 0;
        SET_DIRTY(screen);
    }
}

static void put16(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 8);
    p[1] = (u8)v;
}

/* live.c lc_poll, live control on: the OPEN or KEY push due, if any -> 1 when one went (or waits for room) */
NOJT int jk_push(void)
{
    u8 b[5 + 3 * KEYS_PER_PUSH];
    if (open_due) {
        b[2] = CMD_OPEN | 0x80u;
        b[3] = 0;
        b[4] = jk_open;
        b[5] = jk_reason;
        put16(b + 6, jk_drawn);
        if (lc_push(b, 8)) {
            open_due = 0;
            open_sent = FRAMES;
        }
        return 1;
    }
    u32 n = k_head - k_tail;
    if (!n)
        return 0;
    if (n > KEYS_PER_PUSH)
        n = KEYS_PER_PUSH;
    b[2] = CMD_KEY | 0x80u;
    b[3] = 0;
    b[4] = (u8)n;
    for (u32 k = 0; k < n; k++) {
        const struct jk_ev *e = &ring[(k_tail + k) & (KEY_RING - 1u)];
        b[5 + 3 * k] = e->kind;
        b[6 + 3 * k] = e->code;
        b[7 + 3 * k] = e->delta;
    }
    if (lc_push(b, 5 + 3 * n)) {
        k_tail += n;
        jk_keys += n;
    }
    return 1;
}

/* live.c, live control ended: the keys not pushed are dropped (counted lost) */
void jk_off(void)
{
    jk_klost += k_head - k_tail;
    k_tail = k_head;
    open_due = 0;
}

/* -- the draw ------------------------------------------------------------------------------------------------- */

/* the canvas's pixels x0..x1, y0..y1 inverted (stock's canvas: +4 width, +8 height, +12 longs a column, +16 the bits;
 * pixel (x, y) is bit 31 - (y & 31) of long x * stride + (y >> 5), as page.c cv_fill) */
static void invert(void *cv, int x0, int y0, int x1, int y1)
{
    const int *h = (const int *)cv;
    int w = h[1], ht = h[2], stride = h[3];
    u32 *bits = (u32 *)h[4];
    if (x0 < 0)
        x0 = 0;
    if (y0 < 0)
        y0 = 0;
    if (x1 >= w)
        x1 = w - 1;
    if (y1 >= ht)
        y1 = ht - 1;
    for (int x = x0; x <= x1; x++)
        for (int y = y0; y <= y1; y++)
            bits[x * stride + (y >> 5)] ^= 0x80000000u >> (y & 31);
}

/* a run of a line's characters drawn from x: characters FROM .. FROM + N - 1 */
struct seg { int x; u32 from, n; };

/* how many of T's first MAX characters, drawn from X0, end by XMAX (whole characters) */
static u32 fit(const char *t, u32 max, int x0, int xmax)
{
    u32 k = 0;
    for (int x = x0; k < max; k++) {
        int adv = lc_char_adv((u8)t[k]);
        if (x + adv - 2 > xmax)
            break;
        x += adv;
    }
    return k;
}

static int adv_sum(const char *t, u32 from, u32 n)          /* the run's advance: its width + 1 (0 when empty) */
{
    int w = 0;
    for (u32 k = from; k < from + n; k++)
        w += lc_char_adv((u8)t[k]);
    return w;
}

/* column COL's cell in run G (its x and width into *CX, *CW); past the run's end, CELL_END wide if it fits */
static void seg_cell(const char *t, const struct seg *g, u32 col, int *cx, int *cw)
{
    if (col < g->from)
        return;
    if (col < g->from + g->n) {
        int x = g->x + adv_sum(t, g->from, col - g->from);
        *cx = x;
        *cw = lc_char_adv((u8)t[col]) - 1;
        return;
    }
    if (col != g->from + g->n)
        return;
    int x = g->x + adv_sum(t, g->from, g->n);
    if (x + CELL_END - 1 <= X_LAST) {
        *cx = x;
        *cw = CELL_END;
    }
}

/* the first double space of T (LEN characters) -> its index, LEN when none */
static u32 dbl_space(const char *t, u32 len)
{
    for (u32 k = 0; k + 1u < len; k++)
        if (t[k] == ' ' && t[k + 1u] == ' ')
            return k;
    return len;
}

/* line I laid out: its runs (1 or 2) into G -> how many; the cursor column's cell into *CX, *CW (*CX -1: none) */
static u32 lay(u32 i, u32 col, struct seg *g, int *cx, int *cw)
{
    const char *t = page.txt[i];
    u32 len = page.len[i], al = page.al[i];
    u32 p = al & LB_SPLIT ? dbl_space(t, len) : len;
    *cx = -1;
    *cw = 0;
    if (p < len) {                                      /* split: the right part first, whole, ending at X_LAST */
        u32 rf = p + 2u, k = len;
        int w = 0;
        while (k > rf) {
            int adv = lc_char_adv((u8)t[k - 1u]);
            if (w + adv - 1 > X_LAST - X0 + 1)
                break;                                  /* (wider than the line alone: its first characters go) */
            w += adv;
            k--;
        }
        g[1].from = k;
        g[1].n = len - k;
        g[1].x = X_LAST + 2 - w;                        /* (its width is w - 1: the last pixel at X_LAST) */
        g[0].from = 0;
        g[0].x = X0;
        g[0].n = fit(t, p, X0, g[1].n ? g[1].x - 1 - SPLIT_GAP : X_LAST);
        if (col < g[0].n)
            seg_cell(t, &g[0], col, cx, cw);            /* (a left character not drawn: no cell) */
        else if (col >= p && col < rf) {                /* on the double space: at the end of the left part */
            int x = X0 + adv_sum(t, 0, g[0].n);
            if (x + CELL_END - 1 <= X_LAST) {
                *cx = x;
                *cw = CELL_END;
            }
        } else if (col >= rf)
            seg_cell(t, &g[1], col, cx, cw);
        return 2;
    }
    int x0 = al & LB_CENTRE ? X_CENTRE0 : X0;
    g[0].from = 0;
    g[0].n = fit(t, len, x0, X_LAST);
    g[0].x = x0;
    if (al & LB_CENTRE) {
        int w = adv_sum(t, 0, g[0].n) - 1;          /* first pixel to last: 0..126 (it fits) */
        if (w < 0)
            w = 0;
        g[0].x = X_CENTRE0 + ((X_LAST - X_CENTRE0 + 1 - w) >> 1);
    }
    if (col < g[0].n || (col == len && g[0].n == len))
        seg_cell(t, &g[0], col, cx, cw);                /* (a character not drawn: no cell) */
    return 1;
}

static void centred(void *c, int y, const char *s)
{
    TEXT(c, FONT, 64, y, CENTRED, "%s", s);
}

/* page.c wr_screen, while the page is open: over everything of stock's */
void jk_draw(void *c)
{
    shown = (u8)want_shown();
    cv_fill(c, 0, 0, 127, 63, 0);
    if (shown == 3) {
        centred(c, 34, "JANK NOT CONNECTED");
        centred(c, 20, "NO: BACK");
        return;
    }
    if (shown == 2)
        centred(c, 28, "WAITING FOR JANK...");
    if (shown)
        return;
    int title = (page.flags & PF_TITLE) != 0;
    for (u32 i = 0; i < page.n && i < LINES; i++) {
        struct seg g[2];
        int cx, cw, y = ROW_Y(i);
        int sel = i == page.sel && !(title && i == 0);
        u32 runs = lay(i, sel ? page.cur : 255u, g, &cx, &cw);
        for (u32 r = 0; r < runs; r++) {
            char s[LINE_MAX + 1];
            u32 k = 0;
            for (; k < g[r].n; k++)
                s[k] = page.txt[i][g[r].from + k];
            s[k] = 0;
            if (k)
                TEXT(c, FONT, g[r].x, y, 0, "%s", s);
        }
        if (title && i == 0)
            cv_fill(c, 0, y - 2, 127, y - 2, 1);           /* the rule under the title */
        if (sel && page.cur == 255u)
            invert(c, 1, y - 1, 126, y + 6);               /* no cursor: the line */
        else if (sel && cx >= 0)
            invert(c, cx - 1, y - 1, cx + cw - 1, y + 6);  /* a cursor: its cell alone */
    }
}

/* -- the requests (the MIDI task) ----------------------------------------------------------------------------- */

/* 62 JANK PAGE: checked whole, then copied for the UI pass (masked; by hand: no memcpy in the chunk) */
NOJT u32 jk_page_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    (void)rp;
    u32 close = n >= 4u ? rq[3] & PF_CLOSE : 0u;
    if (n < 4u || (rq[3] & ~(PF_CLOSE | PF_TITLE))) {
        *st = ST_ARGS;
        return r;
    }
    if (!close) {
        if (n < 7u || rq[6] > LINES || (rq[4] >= rq[6] && rq[4] != 255u) || (rq[5] > LINE_MAX && rq[5] != 255u)) {
            *st = ST_ARGS;
            return r;
        }
        u32 at = 7;
        for (u32 i = 0; i < rq[6]; i++) {
            u32 lb = at < n ? rq[at] : 255u, len = lb & LB_LEN;
            if ((lb & LB_ZERO) || (lb & (LB_CENTRE | LB_SPLIT)) == (LB_CENTRE | LB_SPLIT) || at + 1u + len > n) {
                *st = ST_ARGS;
                return r;
            }
            for (u32 k = 0; k < len; k++) {
                u8 ch = rq[at + 1u + k];
                if (ch < 0x20u || ch > 0x7Eu) {
                    *st = ST_ARGS;
                    return r;
                }
            }
            at += 1u + len;
        }
        if (at != n) {
            *st = ST_ARGS;
            return r;
        }
    }
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    u32 sr = irq_off();
    next.flags = rq[3];
    next.sel = close ? 255u : rq[4];
    next.cur = close ? 255u : rq[5];
    next.n = close ? 0u : rq[6];
    for (u32 i = 0, at = 7; i < next.n; i++) {
        u32 len = rq[at] & LB_LEN;
        for (u32 k = 0; k < len; k++)
            next.txt[i][k] = (char)rq[at + 1u + k];
        next.txt[i][len] = 0;
        next.len[i] = (u8)len;
        next.al[i] = rq[at] & (LB_CENTRE | LB_SPLIT);
        at += 1u + len;
    }
    next_seq++;
    jk_pages++;
    irq_on(sr);
    return r;
}

/* 64 JANK OPEN read */
NOJT u32 jk_open_rx(u8 *rp, u32 r, u8 *st)
{
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    rp[r++] = jk_open;
    rp[r++] = jk_reason;
    put16(rp + r, jk_drawn);
    return r + 2;
}

static void put32(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 24); p[1] = (u8)(v >> 16); p[2] = (u8)(v >> 8); p[3] = (u8)v;
}

/* LIVE STATUS's JANK MENU part (17 bytes): open, reason, sel (the page shown's, 255 none), pages drawn, pages received,
 * key events pushed, key events lost */
u32 jk_status(u8 *rp, u32 r)
{
    rp[r++] = jk_open;
    rp[r++] = jk_reason;
    rp[r++] = jk_have ? page.sel : 255u;
    put16(rp + r, jk_drawn); r += 2;
    put32(rp + r, jk_pages); r += 4;
    put32(rp + r, jk_keys); r += 4;
    put32(rp + r, jk_klost); r += 4;
    return r;
}
