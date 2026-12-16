/* The overview's star in the page dots (2026-12-01, the User: "Pages with an overview (like SYN): show a star as an
 * extra 'virtual page' in the page dots, so the user knows there is more").
 *
 * The page keys whose hold shows an overview (csrc/inserts/ovw.c: SYN the machines, FLTR the filters, AMP the load,
 * FX the inserts, MOD the LFOs and routes; TRIG's hold is the scope, VOICE and FUNC + MOD have no page dots): on each
 * of their pages the dots' column gets one dot more, the last, drawn as a star. Stock's 0x4006598a draws the dots
 * (x 125..127, one a page, 7 rows apart, centred on row 37 from the top; the page's filled 3 x 3, the others a pixel at
 * x 126); a page of one has none, and gets its dot and the star.
 *
 * page.c wr_screen calls wr_dots_star last of the page's own drawing (stock's, then ours: f2_dots, scope_dots,
 * ins_dots, our pages' PAGE_DOTS), before the popups and the overview. It reads what was drawn: the dots in the column
 * (how many, which filled), so whoever drew them (stock, FILTER 2's four, AMP's two, FX's two, a machine of ours) is
 * followed as it is; clears the column, draws them again one more, and turns the last into the star.
 *
 * Only on the page itself: the page's view (by its class) among the screen's views, and the screen's last view stock's
 * own last one (0x402008e8, measured in the 1.12 emulator: SYN, FLTR, AMP, FX and MOD alike; a stock window over the
 * page, PTN's, comes after it; TEMPO's and KB SETUP's screens replace the list), or, with FUNC held, that one followed
 * by FUNC's own view 0x401e1eb4 (stock adds it while FUNC is down: the star stays, as the page does). Not under MACHINE SEL, FILTER 2 SEL or
 * INSERT SEL (their own pages' dots), nor with an overview up. */
typedef unsigned int u32;

#define PAGE_DOTS ((void (*)(void *, void *, int, int, int))0x4006598Au)   /* (-, canvas, n, page, 7) */
#define VT_LAST   0x402008E8u                   /* the page screen's last view (measured) */
#define VT_FUNC   0x401E1EB4u                   /* FUNC held: stock adds this view after VT_LAST (measured 2026-12-01,
                                                   SYN FLTR AMP FX MOD alike; gone at the release) */
#define DOT_X     126                           /* the dots' middle column */
#define COL_TOP   53                            /* the column, canvas rows (from the bottom) 0..53: under the title bar */

static const u32 pages_vt[5] = {
    0x401D4DB0u,                                /* SYN */
    0x401E24C4u,                                /* FLTR */
    0x401E2320u,                                /* AMP */
    0x401E1448u,                                /* FX */
    0x40205ACCu,                                /* MOD: the LFO pages (measured) */
};

/* the star, a 3 x 3 '+' at x 125..127, centred on the dots' x 126 and on the last dot's row, a dot's size (2026-12-01,
 * the User: smaller and cleaner than the 5 x 5 star first drawn) */
static const unsigned char star[3] = {0x2, 0x7, 0x2};     /* rows from the top, bit 2 = x 125 */

extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
extern void *wr_screen_obj;
extern int msel_visible(void), isel_up(void), ovw_visible(void);

static int ram_ok(u32 a)
{
    return a >= 0x40000000u && a < 0x48000000u && !(a & 3);
}

static int px_on(void *cv, int x, int y)       /* the canvas as cv_fill reads it (page.c) */
{
    const int *h = (const int *)cv;
    const u32 *bits = (const u32 *)h[4];
    return x >= 0 && x < h[1] && y >= 0 && y < h[2] && (bits[x * h[3] + (y >> 5)] >> (31 - (y & 31)) & 1u);
}

static int overview_page(void)
{
    u32 s = (u32)wr_screen_obj, last = 0, prev = 0;
    int page = 0;
    if (!ram_ok(s))
        return 0;
    u32 node = *(volatile u32 *)(s + 28);
    for (int n = 0; n < 32 && ram_ok(node) && node != s + 20; n++) {
        u32 v = *(volatile u32 *)(node + 8);
        if (ram_ok(v)) {
            prev = last;
            last = *(volatile u32 *)v;
            for (int k = 0; k < 5; k++)
                page |= last == pages_vt[k];
        }
        node = *(volatile u32 *)node;
    }
    return page && (last == VT_LAST || (last == VT_FUNC && prev == VT_LAST));
}

/* routes_pop.c mxp_page_key: the page of page key CODE (TRIG 1, SYN 2, FLTR 3, AMP 4, FX 5, MOD 6) is under what is up:
 * its stock view among the screen's views (TRIG's view: csrc/scope/scope.c TRIG_PAGE_VTABLE) */
int wr_key_page_up(u32 code)
{
    static const u32 key_vt[6] = {0x401E2180u, 0x401D4DB0u, 0x401E24C4u, 0x401E2320u, 0x401E1448u, 0x40205ACCu};
    u32 s = (u32)wr_screen_obj;
    if (code < 1u || code > 6u || !ram_ok(s))
        return 0;
    u32 node = *(volatile u32 *)(s + 28);
    for (int n = 0; n < 32 && ram_ok(node) && node != s + 20; n++) {
        u32 v = *(volatile u32 *)(node + 8);
        if (ram_ok(v) && *(volatile u32 *)v == key_vt[code - 1u])
            return 1;
        node = *(volatile u32 *)node;
    }
    return 0;
}

/* the dots already in the column, as stock or whoever drew them left them: their count (0 for none) and the page's (the
 * filled one) in *AT. Shared with the send pages (csrc/fxpage/fxp.c), which add one dot of their own */
int wr_dots_read(void *c, int *at)
{
    int n = 0;
    *at = 0;
    for (int y = COL_TOP; y >= 0; y--) {        /* from the top: a pixel at x 126 starts a dot */
        if (!px_on(c, DOT_X, y))
            continue;
        if (px_on(c, DOT_X - 1, y) && px_on(c, DOT_X + 1, y)) {
            *at = n;                            /* the page's, 3 rows */
            y -= 2;
        }
        n++;
    }
    return n;
}

/* the column again, N dots with dot AT filled (stock's routine, as every page of ours draws them) */
void wr_dots_draw(void *c, int n, int at)
{
    cv_fill(c, DOT_X - 2, 0, DOT_X + 1, COL_TOP, 0);
    PAGE_DOTS(0, c, n, at, 7);
}

void wr_dots_star(void *c)
{
    if (msel_visible() || isel_up() || ovw_visible() || !overview_page())
        return;
    int at, n = wr_dots_read(c, &at);
    if (!n)
        n = 1;                                  /* a page of one: stock drew none */
    wr_dots_draw(c, n + 1, at);
    int ly = -1;                                /* the last dot: the lowest pixel at x 126 (never the page's) */
    for (int y = 0; y <= COL_TOP && ly < 0; y++)
        if (px_on(c, DOT_X, y))
            ly = y;
    if (ly < 0)
        return;
    cv_fill(c, DOT_X, ly, DOT_X, ly, 0);
    for (int r = 0; r < 3; r++)
        for (int i = 0; i < 3; i++)
            if (star[r] >> (2 - i) & 1u)
                cv_fill(c, DOT_X - 1 + i, ly + 1 - r, DOT_X - 1 + i, ly + 1 - r, 1);
}
