/* MACROS (2026-12-01, the User: "direct access for macros: funct + filter button twice ... we open one screen and we can
 * navigate with up and down and left right the list modulation, we can remove the line 'META' ... the top 3 lines ...
 * 'modulation setup' on the first line and below on two lines the list of modulations ... the active one is inverted. we
 * should remember the last item selected"; the answers: a double tap within 0.4 s, NO back to the page of before, one
 * source for all tracks until power off, stock's SETUP rows keep stock's page). Design: worktrees/macros-scratch.
 *
 * The six "macros" are the MOD SETUP sources at the bottom of stock's SETUP menu (FUNC + [FLTR], KitTrackSetupMenuView):
 * KEY TRACKING, VELOCITY MOD, AFTERTOUCH, PITCH BEND, MODULATION WHEEL, BREATH CTRL. Each row's action is a builder
 * (stock 1.12, measured in the emulator, worktrees/macros-scratch/probe_builder.py) that makes stock's ModSetupView
 * for the UI track and shows it on the screen (0x4011d9fe). A builder is a std::function invoker: its one argument
 * points at H, H at X, and X + 100 is the screen: the only thing it reads from its closure. Called from the page (no
 * SETUP menu up), NO and YES on the view go back to that page, a page key to its page, FUNC + [FLTR] to SETUP.
 *
 * So MACROS is stock's view, opened by us: the knobs, the destination list, undo, Overbridge and saving are stock's.
 * Ours: the gesture, the arrows (another source: its builder again), and the top of the glass, drawn after stock's
 * frame: "MODULATION SETUP" stays, its second line (the source) and the META line (each column's destination group)
 * go, the six names in two lines take their place, the active one inverted, the destination's name one line higher.
 *
 * The gesture: stock's FUNC + [FLTR] opens SETUP and a second one closes it. A second FUNC + [FLTR] within 0.4 s of the
 * first (FRAMES, 1,500 a second; no other key or knob between) is the double tap: when SETUP is up stock closes it as
 * usual, otherwise the press is ours (stock would open SETUP); the next UI pass (page.c wr_poll -> mac_poll) shows the
 * remembered source. A single FUNC + [FLTR] stays stock's. */
typedef unsigned int u32;
typedef unsigned char u8;

#define D __attribute__((section(".data")))

#define IT_KEY     0
#define IT_KNOB    1
#define K_UP       11u
#define K_NO       12u
#define K_LEFT     13u
#define K_DOWN     14u
#define K_RIGHT    15u
#define K_FLTR     3u
#define K_FUNC     17u
#define F_PRESS    0x01u
#define F_REPEAT   0x08u
#define F_RELEASE  0x10u
#define KEY_HELD   ((int (*)(u32))0x4011FAC4u)
#define FRAMES     (*(volatile u32 *)0x4058F8D4u)       /* audio frames, 1,500 a second */
#define SECOND     600u                                  /* 0.4 s */

#define SETUP_VT   0x401F1B84u                           /* stock's SETUP menu view (KitTrackSetupMenuView) */
#define MODSET_VT  0x40203E80u                           /* stock's ModSetupView */
#define D_TEXT     ((void (*)(void *, const void *, int, int, int, const char *, ...))0x4011573Cu)   /* align 8: inverted */
#define FONT_VT    0x402069DCu
#define FR_VAL     0x40294710u                           /* the 3 x 5 list font (SETUP's and MACHINE SEL's) */

#define N_SRC      6
#define TRIES      8                                     /* UI passes a pending open waits for SETUP to close */

/* stock's menu order; each source's builder (stock 1.12: KEY TRACKING 0x400ba2a8, VELOCITY 0x400baee4, AFTERTOUCH
 * 0x400bac58, PITCH BEND 0x400ba9f4, MOD WHEEL 0x400ba790, BREATH CONTROLLER 0x400ba52c, each title read on the glass) */
static const u32 BUILDER[N_SRC] = {0x400BA2A8u, 0x400BAEE4u, 0x400BAC58u, 0x400BA9F4u, 0x400BA790u, 0x400BA52Cu};
static const char *const NAME[N_SRC] = {"KEY TRACK", "VELOCITY", "AFTERTOUCH", "PITCH BEND", "MOD WHEEL", "BREATH CTL"};
static const u32 F_LIST[2] = {FONT_VT, FR_VAL};

u32 mac_src D = 1;                                       /* the remembered source (VELOCITY until one is picked) */
u32 mac_up D = 0;                                        /* MACROS is the view we opened */
u32 mac_pend D = 0;                                      /* an open asked: UI passes left */
u32 mac_opens D = 0, mac_doubles D = 0, mac_moves D = 0, mac_draws D = 0;   /* (the emulator check counts) */
static u32 tap_at D = 0, tap_armed D = 0, taken D = 0;   /* the first tap's frame; the keys whose release is ours */
static u32 x_block[26] D;                                /* the builder's closure: X, X + 100 the screen */
static u32 *h_cell D = 0;                                /* H -> X */
static u32 **any D = 0;                                  /* the argument -> H */

extern void *wr_screen_obj;
extern u32 smp_view_of(u32 want);
extern int smp_question_up(void);

static int ram_ok(u32 a)
{
    return a >= 0x40000000u && a < 0x48000000u && !(a & 3u);
}

static void open_src(void)
{
    u32 s = (u32)wr_screen_obj;
    if (!ram_ok(s) || mac_src >= N_SRC)
        return;
    x_block[25] = s;
    h_cell = x_block;
    any = &h_cell;
    ((void (*)(void *))BUILDER[mac_src])(&any);
    mac_up = 1;
    mac_opens++;
}

/* page.c wr_poll, once a UI pass (between items, outside the draw): the open asked by the double tap or an arrow */
void mac_poll(void *screen)
{
    (void)screen;
    if (mac_up && !smp_view_of(MODSET_VT))
        mac_up = 0;                                      /* left: NO, a page key, SETUP */
    if (!mac_pend)
        return;
    if (smp_question_up()) {
        mac_pend = 0;
        return;
    }
    if (smp_view_of(SETUP_VT)) {                         /* stock closes SETUP on the second tap: wait for it */
        mac_pend--;
        return;
    }
    mac_pend = 0;
    open_src();
}

static int arrow(u32 code)
{
    return code == K_UP || code == K_DOWN || code == K_LEFT || code == K_RIGHT;
}

static void step(u32 code)
{
    u32 s = mac_src;
    if (code == K_LEFT)
        s = (s + N_SRC - 1u) % N_SRC;
    else if (code == K_RIGHT)
        s = (s + 1u) % N_SRC;
    else
        s = (s + 3u) % N_SRC;                            /* UP / DOWN: the other line, the same column */
    mac_src = s;
    mac_moves++;
    mac_pend = TRIES;
}

/* rec.c smp_ui_pop (no stock question up): -> 1 when the item is ours (then dropped) */
int mac_pop(const u8 *it)
{
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    if (it[0] == IT_KNOB) {
        tap_armed = 0;
        return 0;
    }
    if (it[0] != IT_KEY || code >= 32u)
        return 0;
    if (taken >> code & 1u) {                            /* a key we took: its repeats and its release */
        if (!down)
            taken &= ~(1u << code);
        return 1;
    }
    if (!down || (flags & F_REPEAT))
        return 0;
    if (code == K_FLTR && KEY_HELD(K_FUNC)) {
        u32 now = FRAMES;
        if (tap_armed && now - tap_at <= SECOND) {
            tap_armed = 0;
            mac_doubles++;
            mac_pend = TRIES;
            if (smp_view_of(SETUP_VT))
                return 0;                                /* stock closes the SETUP the first tap opened */
            taken |= 1u << code;                         /* (stock would open SETUP) */
            return 1;
        }
        tap_armed = 1;
        tap_at = now;
        return 0;
    }
    if (code != K_FUNC)
        tap_armed = 0;
    if (mac_up && arrow(code) && smp_view_of(MODSET_VT)) {
        taken |= 1u << code;
        step(code);
        return 1;
    }
    return 0;
}

/* --- drawing: the canvas as stock's SET_PIXEL reads it (+4 width, +8 height, +12 longs a column, +16 the bits; pixel
 * (x, y) bit 31 - (y & 31) of long x * stride + (y >> 5), y up from the bottom); here y counts from the top --------- */
#define GLASS_H    64
#define BODY_X     18                                    /* right of the source's column (its level, its icon) */
#define META_Y     25                                    /* stock's META line, y 25..29 */
#define DEST_Y     31                                    /* stock's destination line, y 31..35 */
#define HEAD_Y0    5
#define HEAD_Y1    20
#define CELL_W     41

static int get_px(const int *cv, int x, int ty)
{
    int y = GLASS_H - 1 - ty;
    if (x < 0 || y < 0 || x >= cv[1] || y >= cv[2])
        return 0;
    return (int)(((const u32 *)cv[4])[x * cv[3] + (y >> 5)] >> (31 - (y & 31)) & 1u);
}

static void put_px(const int *cv, int x, int ty, int on)
{
    int y = GLASS_H - 1 - ty;
    if (x < 0 || y < 0 || x >= cv[1] || y >= cv[2])
        return;
    u32 *w = &((u32 *)cv[4])[x * cv[3] + (y >> 5)], b = 0x80000000u >> (y & 31);
    *w = on ? *w | b : *w & ~b;
}

extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);

static void fill(void *c, int x0, int ty0, int x1, int ty1, int on)
{
    cv_fill(c, x0, GLASS_H - 1 - ty1, x1, GLASS_H - 1 - ty0, on);
}

static int divider(int x, int ty)                        /* stock's dotted column lines: x 45, 73, 101, odd rows */
{
    return (x == 45 || x == 73 || x == 101) && (ty & 1);
}

/* the destination's name into META's line, once a stock draw (a second pass finds its line empty and does nothing) */
static void lift_dest(void *c)
{
    const int *cv = (const int *)c;
    int any_px = 0;
    for (int x = BODY_X; x < 128 && !any_px; x++)
        for (int ty = DEST_Y; ty < DEST_Y + 5; ty++)
            if (!divider(x, ty) && get_px(cv, x, ty)) {
                any_px = 1;
                break;
            }
    if (!any_px)
        return;
    for (int x = BODY_X; x < 128; x++) {
        for (int ty = META_Y; ty < META_Y + 5; ty++)
            put_px(cv, x, ty, get_px(cv, x, ty + (DEST_Y - META_Y)));
        for (int ty = META_Y + 5; ty <= DEST_Y + 5; ty++)
            put_px(cv, x, ty, divider(x, ty));
    }
}

static int text_w(const char *s)                         /* the list font: 4 px a glyph, 3 a space (SETUP's, measured) */
{
    int w = 0;
    for (; *s; s++)
        w += *s == ' ' ? 3 : 4;
    return w - 1;
}

static void name_cell(void *c, int i)
{
    const int *cv = (const int *)c;
    int x0 = 1 + 43 * (i % 3), ty0 = 6 + 7 * (i / 3), lit = (u32)i == mac_src;
    if (lit) {                                           /* stock's lit row: an inverted bar, its corners round */
        fill(c, x0, ty0, x0 + CELL_W - 1, ty0 + 6, 1);
        put_px(cv, x0, ty0, 0);
        put_px(cv, x0 + CELL_W - 1, ty0, 0);
        put_px(cv, x0, ty0 + 6, 0);
        put_px(cv, x0 + CELL_W - 1, ty0 + 6, 0);
    }
    int tx = x0 + (CELL_W - text_w(NAME[i])) / 2;
    D_TEXT(c, F_LIST, tx, GLASS_H - 1 - (ty0 + 5), lit ? 8 : 0, "%s", NAME[i]);
}

/* page.c wr_screen, after stock's frame (on a plain page: no page of ours over it): MACROS' top lines */
void mac_draw(void *canvas)
{
    if (!mac_up || !smp_view_of(MODSET_VT))
        return;
    mac_draws++;
    lift_dest(canvas);
    fill(canvas, 0, HEAD_Y0, 127, HEAD_Y1, 0);
    for (int i = 0; i < N_SRC; i++)
        name_cell(canvas, i);
}
