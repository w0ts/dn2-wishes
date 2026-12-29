/* csrc/rift/page.c (RIFT's machines' pages) on the host, over a screen, a sound and records of the test's own
 * (test/test_rift_page.py): what it draws, writes and steps, with every word around the screen guarded. */
#include <string.h>

typedef unsigned int u32_h;
typedef struct { int pad, w, h, stride; u32_h *bits; } canvas_t;
#define GUARD 64
static u32_h mem[128 * 2 + 2 * GUARD];
static canvas_t cv = {0, 128, 64, 2, mem + GUARD};
static unsigned char kit_mem[52 + 1163 * 16 + 512], *kit = kit_mem, desc[1024];
static int desc_type = -1, values[512], flags_[512];
static void *fmts[512];
static u32_h frames = 100000;
static struct { int x, y; char t[16]; } labels[64];
static int n_labels;
static struct { int slot, n, cur, arg; char label[16]; } pops[16];
static int n_pops, n_lines;
static struct { int x, y, hi; u32_h id; } lines[16];

#define RP_HOST
#define D_
#define NO_JUMP_TABLE
#define ONE_CALL
#define GET_VALUE(view, id, flag) ((void)(view), *(flag) = (unsigned char)flags_[id], values[id])
#define LABEL_TEXT(c, font, x, y, a, b, tmpl, fmt, s) ((void)(c), host_label((x), (y), (s)))
#define RECORD_FMT(id) (fmts[id])
#define SOUND_SLOT(id) ((id) - 200u)
static u32_h kinds[321][17];                            /* stock's entry a record: its step is words 2, 3, 4 */
#define STEP_WORDS(id) (&kinds[id][2])
#define FRAMES_NOW frames
#define KIT kit
#define UI_TRACK 0
#define WIDE_FIRST 64u                     /* (the build passes dnfw.engines.machines WIDE_FIRST, WIDE_N: cpage.py) */
#define WIDE_N 32u
#define CV_W(c) (((canvas_t *)(c))->w)
#define CV_H(c) (((canvas_t *)(c))->h)
#define CV_STRIDE(c) (((canvas_t *)(c))->stride)
#define CV_BITS(c) (((canvas_t *)(c))->bits)
static void host_label(int x, int y, const char *s);
#include "../csrc/rift/core.c"                 /* (2.2.0, POOL22) the resident half, then the module's */
#include "../csrc/rift/page.c"
#include "detents_fmt.h"                    /* csrc/sampler/fmt.c smp_detents (test_rift_page.py detents_source) */

int smp_knob_code, smp_knob_d, smp_func_held, smp_click, host_held, host_drive;
u32 smp_knob_at, wr_draws;

static void host_label(int x, int y, const char *s)
{
    labels[n_labels].x = x, labels[n_labels].y = y;
    strncpy(labels[n_labels].t, s, 15);
    n_labels++;
}
const u8 *mg_desc3(int t) { return t == desc_type ? desc : 0; }
unsigned short mg3_word(int knob, int top)              /* csrc/msel/mgenie.c's */
{
    int best = 0, dist = 1000;
    top = top ? top : 127;
    for (int v = 0; v <= top; v++) {
        int k = (254 * v + top) / (2 * top), dd = k > knob ? k - knob : knob - k;
        if (dd < dist)
            dist = dd, best = v;
    }
    return (unsigned short)(best << 8);
}
int smp_values_held(void) { return host_held; }
int kn_driving(void) { return host_drive; }
s32 kn_func_rec(u32 id, s32 old, s32 now, s32 lo, s32 hi, s32 def) { (void)id, (void)old, (void)now, (void)lo, (void)hi; return def; }
void mv_knob(void *c, int x, int y, int w, u32 id, int lo, int hi)
{
    (void)c, (void)w, (void)lo;
    lines[n_lines].x = x, lines[n_lines].y = y, lines[n_lines].id = id, lines[n_lines].hi = hi;
    n_lines++;
}
void mxp_cell(int x0, int y0, u32 id) { (void)x0, (void)y0, (void)id; }
void wpop_offer_mv(int slot, const char *label, int n, int cur, rp_name_fn name, rp_name_fn tag, int arg, rp_move_fn move)
{
    (void)name, (void)tag, (void)move;
    pops[n_pops].slot = slot, pops[n_pops].n = n, pops[n_pops].cur = cur, pops[n_pops].arg = arg;
    strncpy(pops[n_pops].label, label, 15);
    n_pops++;
}
int smp_param_put(u32 id, int value, int click) { (void)click; values[id] = value; return 0; }
/* -- the test's side ----------------------------------------------------------------------------------------------- */
void h_machine(int type, const u8 *d, int n) { desc_type = type; memcpy(desc, d, (size_t)n); kit[52 + 0xDE] = (u8)type; }
void h_value(int id, int word, int lock)
{
    values[id] = word, flags_[id] = lock;
    kit[52 + 0x14 + 2 * (id - 200)] = (u8)(word >> 8), kit[52 + 0x14 + 2 * (id - 200) + 1] = (u8)word;
}
void h_knob(int code, int at_ago, int held) { smp_knob_code = code, smp_knob_at = frames - (u32)at_ago, host_held = held; }
void h_turn(int drive, int func, int d, int click)
{
    host_drive = drive, smp_func_held = func, smp_knob_d = d, smp_click = click, smp_knob_at = frames;
}
void h_frames(int more) { frames += (u32)more; }
void h_screen(u32 fill) { for (unsigned k = 0; k < sizeof mem / sizeof mem[0]; k++) mem[k] = fill; }
int h_pixel(int x, int r) { return (int)(mem[GUARD + 2 * x + ((63 - r) >> 5)] >> (31 - ((63 - r) & 31)) & 1u); }
int h_guard(u32 fill)                                   /* 1: no word beside the screen's was written */
{
    for (int k = 0; k < GUARD; k++)
        if (mem[k] != fill || mem[GUARD + 256 + k] != fill)
            return 0;
    return 1;
}
int h_draw(int type, int page) { n_labels = n_pops = n_lines = 0; wr_draws++; return rift_page_draw(0, &cv, type, page); }
int h_again(void) { return rift_wants_redraw(); }
int h_labels(void) { return n_labels; }
int h_label(int k, int *x, int *y, char *t) { *x = labels[k].x, *y = labels[k].y; strcpy(t, labels[k].t); return 0; }
int h_pops(void) { return n_pops; }
int h_pop(int k, int *slot, int *n, int *cur, char *t) { *slot = pops[k].slot, *n = pops[k].n, *cur = pops[k].cur; strcpy(t, pops[k].label); return 0; }
int h_lines(void) { return n_lines; }
int h_line(int k, int *x, int *y, int *hi) { *x = lines[k].x, *y = lines[k].y, *hi = lines[k].hi; return (int)lines[k].id; }
int h_name(int type, int j, char *t) { const char *s = rift_label(type, j); strcpy(t, s ? s : "?"); return s != 0; }
int h_quant(int id, int old, int value) { return rift_quant(kit + 52, old, value, (u32)id); }
void h_fmt_stock(void) { for (int k = 0; k < 512; k++) fmts[k] = (void *)(size_t)(0x1000 + k); }
int h_fmt_stock_left(void) { int n = 0; for (int k = 0; k < 512; k++) n += fmts[k] != (void *)(size_t)(0x1000 + k); return n; }
void h_formats(int t) { rift_formats(t); }
void h_active(int type) { kit[52 + 0xDE] = (u8)type; }
void h_kinds(const u32 *from) { memcpy(kinds, from, sizeof kinds); }
void h_kinds_now(u32 *to) { memcpy(to, kinds, sizeof kinds); }
void h_steps(void) { rift_steps(); }
int h_text(int id, int word, char *t)                   /* record ID's text as its formatter writes it, with a guard */
{
    if (fmts[id] == (void *)(size_t)(0x1000 + id))
        return 0;
    char b[33];
    memset(b, 0x55, sizeof b);
    ((void (*)(int, char *))fmts[id])(word, b);
    strcpy(t, b);
    return 1;
}
void h_glyph(int g, int v)                              /* symbol G alone, as the first cell draws it */
{
    px_b = cv.bits, px_s = cv.stride;
    gs_on = 1, gs_x = 24, gs_r = 12, gs_X = 22, gs_R = 12;
    line_glyph(g, 24, 12, v);
    gs_flush();
    gs_on = 0;
}
