/* RIFT's machines' pages: what the resident part (core.c) and the pages' ColdFire module (page.c, every RIFT lamp's
 * kind 3 entry: dnfw.waverider.cfparts) share (2.2.0, POOL22). DN2-Rift by De-Pattern, AGPL-3.0 (src/dnfw/rift). */
#ifndef RIFT_RIFT_H
#define RIFT_RIFT_H
#include "wr_gen.h"
#include "../sampler/detents.h"
#include "../knobs/knob.h"

#ifndef RP_HOST                                         /* (test/rift_page_host.c gives its own) */
#define D_
#define NO_JUMP_TABLE __attribute__((optimize("no-jump-tables")))
#define ONE_CALL __attribute__((noipa))
#define GET_VALUE  ((int (*)(void *, u32, u8 *))0x4006538E)         /* (view, id, &flag): flag: p-locked */
#define LABEL_TEXT ((void (*)(void *, u32, int, int, int, int, const char *, const char *, ...))0x40115948)
#define RECORD_FMT(id) (*(void **)(REC_BASE + 60u * (id) + 0x34u))
#define SOUND_SLOT(id) ((u32)((const int *)(REC_BASE + 60u * (id)))[1])
#define FRAMES_NOW (*(volatile u32 *)0x4058F8D4u)                   /* 1,500 a second */
#define KIT        (*(u8 *volatile *)0x800052A0u)
#define UI_TRACK   (*(volatile u8 *)0x42432A6Cu)
#define STEP_WORDS(id) ((u32 *)(0x4243425Cu + 68u * (id) + 8u))     /* stock's 0x400c257c: the record's kind (rift_steps) */
/* the canvas, as stock's 0x40113e70 reads it: +4 width, +8 height, +12 words a column, +16 the bits */
#define CV_W(c) (((const int *)(c))[1])
#define CV_H(c) (((const int *)(c))[2])
#define CV_STRIDE(c) (((const int *)(c))[3])
#define CV_BITS(c) (((u32 **)(c))[4])
#endif
#define LABEL_FONT 0x40291CA0u                          /* stock's cells' labels (csrc/waverider/widgets.h) */
#define SOUND_VALUES 0x14u
#define TRACK_SOUND(t) (KIT + 52u + 1163u * (t))

extern const u8 *mg_desc3(int t);                       /* csrc/msel/mgenie.c */
extern unsigned short mg3_word(int knob, int top);
extern int smp_values_held(void);                       /* rec.c: SYN held long: the pages show their values */
extern int smp_knob_code, smp_knob_d, smp_func_held, smp_click;
extern u32 smp_knob_at, wr_draws;
extern void mv_knob(void *canvas, int x, int y, int w, u32 id, int lo, int hi);     /* csrc/modulation/moving.c */
extern void mxp_cell(int x0, int y0, u32 id);           /* csrc/matrix/routes_pop.c */
typedef const char *(*rp_name_fn)(int i, int arg);
typedef void (*rp_move_fn)(int d, int arg);
extern void wpop_offer_mv(int slot, const char *label, int n, int cur, rp_name_fn name, rp_name_fn tag, int arg,
                          rp_move_fn move);             /* csrc/waverider/popup.c */
extern int smp_param_put(u32 id, int value, int click); /* rec.c */


/* (core.c) the machine: type T's place in the table, its description in rift_rp_desc */
extern const u8 *rift_rp_desc;
int rift_rp_of(int t);
#define rp_desc rift_rp_desc
#define rp_of rift_rp_of

static inline int act_type(void)
{
    u8 tr = UI_TRACK;
    return tr > 15 || !KIT ? -1 : (int)(signed char)TRACK_SOUND(tr)[0xDE];
}

static inline const u8 *kn_of(const u8 *d, int j) { return d + 24 + 10 * j; }          /* knob J's ten bytes */
static inline u32 rid_of(const u8 *d, int j) { return (u32)(kn_of(d, j)[6] | kn_of(d, j)[7] << 8); }
static inline int top_of(const u8 *d, int j) { return kn_of(d, j)[8] ? kn_of(d, j)[8] : 127; }
static inline int cho_of(const u8 *d, int j) { return kn_of(d, j)[9]; }

static inline const char *choice_of(const u8 *d, int j, int o) /* choice knob J's name O */
{
    const u8 *p = kn_of(d, d[7]);
    for (int k = 0; k < j; k++)
        p += 8 * cho_of(d, k);
    return (const char *)p + 8 * o;
}

static inline int knob_of(int top, int v)                      /* a record's 0..top -> the panel's 0..127 */
{
    v = v < 0 ? 0 : v > top ? top : v;
    return top == 127 ? v : (v * 254 + top) / (2 * top);
}

static inline int opt_of(int k, int n)
{
    int o = (k * n) >> 7;
    return o > n - 1 ? n - 1 : o;
}

static inline int put(char *b, const char *s, int max)
{
    int n = 0;
    for (; n < max && s[n]; n++)
        b[n] = s[n];
    b[n] = 0;
    return n;
}

static inline int put_num(char *b, int v)                      /* 0..999 */
{
    int n = 0;
    if (v >= 100) b[n++] = (char)('0' + v / 100 % 10);
    if (v >= 10) b[n++] = (char)('0' + v / 10 % 10);
    b[n++] = (char)('0' + v % 10);
    b[n] = 0;
    return n;
}

#endif
