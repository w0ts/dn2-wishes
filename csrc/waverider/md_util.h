/* The Machinedrum's screen drawing (MDUI's fonts) that PERC's pages (md_draw.c, the md lamp's ColdFire module) and
 * the MNM machines' pages (md_page.c, resident) both use (2.2.0, POOL22): each file its own copy (static) */
#ifndef WR_MD_UTIL_H
#define WR_MD_UTIL_H
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#define GET_VALUE ((int (*)(void *, u32, u8 *))0x4006538E)
#define SET_PIXEL ((void (*)(void *, int, int, int))0x40113E70)
#define RECORD(id) ((const int *)(REC_BASE + 60u * (id)))
#define FRAMES (*(volatile u32 *)0x4058F8D4u)                      /* 1,500 a second */
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)
#define MDUI ((const u8 *)MDUI_LOAD)
#define NAME_SHORT_OF(id) (*(const char **)(REC_BASE + 60u * (id) + 0x30u))

enum { SMALL, SYM, BIG };

/* csrc/modulation/moving.c: a modulated control's line, as on stock's pages (2026-11-12) */
extern void mv_cell(void *canvas, int x0, int y0, u32 id);
extern void mv_cell_span(void *canvas, int x0, int y0, u32 id, int lo, int hi);
extern void mxp_note(u32 id);

static int ok(void)
{
    return MDUI[0] == 'M' && MDUI[1] == 'D' && MDUI[2] == 'U' && MDUI[3] == 'I'
           && (MDUI[4] << 8 | MDUI[5]) == MDUI_VERSION;
}

static void put(void *c, int x, int y, int on)
{
    if (x >= 0 && x < 128 && y >= 0 && y < 64)
        SET_PIXEL(c, x, y, on);
}

static void fill(void *c, int x0, int y0, int x1, int y1, int on)
{
    extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
    cv_fill(c, x0, y0, x1 > 127 ? 127 : x1, y1 > 63 ? 63 : y1, on);   /* put's 128 x 64 clip, then SET_PIXEL's:
                                                         * the same pixels a column word at a time (2026-11-17) */
}

static const u8 *glyph(int font, int ch)
{
    if (ch < 32 || ch > 127)
        ch = '?';
    return MDUI + MDUI_FONT + MDUI_FONT_BYTES * font + 1 + MDUI_FONT_STRIDE * (ch - 32);
}

/* text from X, its bottom row at Y; LIT 0 cuts it out of a filled area. -> its width */
static inline int text(void *c, int font, int x, int y, const char *s, int n, int lit)
{
    int x0 = x, rows = MDUI[MDUI_FONT + MDUI_FONT_BYTES * font];
    for (int k = 0; k < n && s[k]; k++) {
        const u8 *g = glyph(font, (u8)s[k]);
        for (int col = 0; col < g[0]; col++)
            for (int r = 0; r < rows; r++)
                if (g[1 + col] >> r & 1)
                    put(c, x + col, y + r, lit);
        x += g[0] + 1;
    }
    return x - x0;
}

/* v0.34: FUNC held, within two seconds of the DSP's output guard wiping a voice: "V" + the
 * voice (1..16, as VOICE SETUP counts; 'A'..'G' for 10..16 in three characters) + where its
 * memory first went non-finite: D its delay lines, S its stream, X neither (the input or the
 * effects) -> 1; else 0. docs/research/coldfire/timing-model.md: the unit says what poisons a voice */
static int blown_text(char *b)
{
    extern int smp_blown_recent(void);
    extern volatile u32 smp_blown_info, smp_blown_where;
    if (!smp_blown_recent())
        return 0;
    u32 t = smp_blown_info & 15u, w = smp_blown_where;
    b[0] = 'V';
    b[1] = t < 9 ? (char)('1' + t) : (char)('A' + t - 9);
    b[2] = w == 0xFFFFu ? 'X' : (w & 0x8000u) ? 'D' : 'S';
    b[3] = 0;
    return 1;
}

static int fmt_int(char *b, int v, int sign)
{
    int n = 0;
    if (v < 0) { b[n++] = '-'; v = -v; }
    else if (sign && v > 0) b[n++] = '+';
    char t[4];
    int k = 0;
    do { t[k++] = (char)('0' + v % 10); v /= 10; } while (v && k < 4);
    while (k)
        b[n++] = t[--k];
    b[n] = 0;
    return n;
}

/* a control's knob position 0..127, as the DSP reads it (dnfw.perc.live: the nearest of
 * the Machinedrum's 128) */
static inline int knob(void *view, u32 id)
{
    u8 flag;
    const int *r = RECORD(id);
    int lo = r[2] >> 8, top = (r[3] >> 8) - lo;
    int v = (GET_VALUE(view, id, &flag) >> 8) - lo;
    if (top <= 0) return 0;
    if (v < 0) v = 0;
    if (v > top) v = top;
    return (v * 127 + top / 2) / top;
}

/* v0.27: a p-locked control drawn as stock draws it, its cell inverted (owner's photo: a
 * trig held, its locked parameters lit). The stock getter's flag (0x4006538e's third
 * argument) is what the stock grid (0x40017498) tests to draw a cell highlighted. The
 * canvas, as 0x40113e70 reads it: +4 width, +8 height, +12 words a column, +16 the bits
 * (a column's words, bit 31 - (y & 31) of word y >> 5). */
static int locked(void *view, u32 id)
{
    u8 flag = 0;
    if (!id)
        return 0;
    (void)GET_VALUE(view, id, &flag);
    return flag != 0;
}

static void invert(void *c, int x0, int y0, int x1, int y1)
{
    const int *cv = (const int *)c;
    u32 *bits = (u32 *)cv[4];
    for (int x = x0; x <= x1; x++)
        for (int y = y0; y <= y1; y++)
            if (x >= 0 && y >= 0 && x < cv[1] && y < cv[2] && y <= 53)
                bits[x * cv[3] + (y >> 5)] ^= 0x80000000u >> (y & 31);
}

/* v0.44 (owner, 2026-11-08: "bigger knobs, a bigger value font; no BPM, no >MNM, no
 * machine line"): the pages laid out as the DN2's own SYN pages are, for reading at a
 * glance. Under the DN2's header (y 54..63, its title: stock's, untouched):
 *
 *   left, x 0..30: the track box (inverted: TRK:nn and the machine's name) over LEV;
 *   right, x 32..127: two rows of four cells 24 wide, each its control (a knob of
 *     radius 8, or a choice's picture and its value) over its name, both names and values
 *     in stock's own grid font (0x4011573c with the font page.c's grid uses).
 *
 * A row is 27 high: the name at its bottom (from base + 2), the control above it (the
 * knob centred at base + 18). The top row's base is 27, the bottom row's 0. The FUNC-held
 * readout (DSP %, CPU %, free heap) is the system meter's, in the title bar's corner
 * (csrc/meter): drawn over stock's header while FUNC is held, never here. */
#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573C)   /* (1.11: 0x4011545c) */
#define FONT 0x44508ED8u                /* the grid's label font (page.c's FONT) */
#define CENTRED 2
/* 2026-11-09: the cells' geometry, knob, name and lit cell are stock's own (widgets.h; until
 * then drawn here: CELL_X 32, CELL_W 24, a radius-8 knob) */

/* the left column as stock draws it (2026-11-09, docs/design/ui/widgets.md): the track box (stock's frame
 * for the track, NAME3 where stock writes SYN; the guard's V<n><where> while FUNC is held just
 * after it wiped a voice) and LEV (stock's fader; until 2026-11-10 "CPU" as its label while the DSP
 * left voices out for time, v0.30: now the title bar's DSP label, on every page, csrc/meter) */
static void left_panel(void *view, void *c, const char *name3)
{
    extern int smp_func_held;
    char v[4];
    if (smp_func_held && blown_text(v))
        name3 = v;
    u8 flag;
    wg_left_panel(c, UI_TRACK, name3, GET_VALUE(view, TRACK_LEVEL_ID, &flag), "LEV");
}

/* p-locked: the cell inverted, as stock lights it (its widget and label) */
static void wg_lit(void *c, int s)
{
    invert(c, wg_x(s) - 3, wg_y(s), wg_x(s) + 21, wg_y(s) + 26);
}

#endif
