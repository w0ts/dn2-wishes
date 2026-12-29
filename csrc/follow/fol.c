/* Envelope followers (fol.h, docs/design/modulation/followers.md): the frame's part and the UI pass's layout. */
#include "fol.h"

#ifdef MX_HOST
extern u32 mx_host_vtrack[16];
extern u32 mx_host_kit;
#define VTRACK mx_host_vtrack
#define KIT_NOW() mx_host_kit
#define FOL_D
#else
#define VTRACK ((volatile u32 *)0x80005308u)          /* the track voice slot v belongs to (matrix.c) */
#define KIT_NOW() (*(volatile u32 *)0x800052A0u)    /* the playing kit (filter2/f2.c KIT) */
#define FOL_D __attribute__((section(".data")))       /* code data: set at every load */
#endif
#define SOUND(kit, t) ((kit) + 52u + 1163u * (u32)(t))
#define FULL 0x7FFFFFFF

extern int wish_get(u32 item, u32 tag, u8 *out, u32 max);              /* csrc/wishes/wish.h */
extern int wish_put(u32 item, u32 tag, const u8 *v, u32 vlen);
extern volatile u32 wish_edits;

volatile u16 fol_tap[FOL_TAPS];                  /* (BSS: zero after every load, as the rest below) */
s32 fol_rows[16 * FOL_ROW_W] __attribute__((aligned(16)));
s32 fol_out[FOL_N][16];                           /* FOL1's 16 tracks, then FOL2's */
static s32 level[16 * FOL_N];                     /* each follower's level, 2 t + k */
struct fol_cfg fol_cfg[16 * FOL_N];               /* 2 t + k; zero: every follower OFF */
u32 fol_mask[16 * FOL_N];                         /* each follower's taps, 2 t + k */
static volatile s32 fol_x[16 * FOL_N];            /* each follower's level (the largest of its taps') << 16 */
static u32 coef_a[16 * FOL_N], coef_d[16 * FOL_N];  /* each follower's ATK and DEC as fol_coef's, 2 t + k */
volatile u32 fol_frames FOL_D = 0, fol_layouts FOL_D = 0, fol_lvls FOL_D = 0;
volatile u32 fol_want;                            /* a follower has a source: the DSP's levels asked (meter/mixer.c) */
static u32 seen_kit FOL_D = 0, seen_edits FOL_D = 0xFFFFFFFFu;

/* a knob 0..127 -> the one-pole's step (Q16): 65536 at 0 (the level at once, exactly), halving every 12, 42 at 127 */
u32 fol_coef(u32 knob)
{
    static const u32 c12[12] = {65536, 61858, 58386, 55109, 52016, 49097, 46341, 43740, 41285, 38968, 36781, 34716};
    if (knob > FOL_KNOB_MAX)
        knob = FOL_KNOB_MAX;
    return c12[knob % 12u] >> (knob / 12u);
}

/* one follower a frame: toward its level X (ATK rising, DEC falling), THR off it -> its value */
static inline s32 one(const struct fol_cfg *c, s32 x, s32 *lv, u32 ra, u32 rd)
{
    s32 y = *lv;
    s32 d = x - y;
    u32 r = d < 0 ? rd : ra;
    y += (d >> 16) * (s32)r + (s32)(((u32)d & 0xFFFFu) * r >> 16);   /* floor(d r / 65536) exactly: at 65536 the level
                                                                     * itself, falling reaches 0 */
    *lv = y;
    s32 thr = (s32)((u32)c->thr << 24);
    return y > thr ? y - thr : 0;
}

/* every frame, before the evaluator (fol_pre): each follower, then each voice's row from its track. The same work
 * whatever is set (an OFF follower's level is 0): the frame's cost does not move. Running pointers and k-major outputs:
 * no 8-byte stride, which the ColdFire cannot index (cbuild) */
void fol_frame(void)
{
    const struct fol_cfg *cf = fol_cfg;
    const volatile s32 *xp = fol_x;
    s32 *lv = level;
    const u32 *ad = coef_a, *dd = coef_d;
    for (u32 t = 0; t < 16u; t++, cf += FOL_N, xp += FOL_N, lv += FOL_N, ad += FOL_N, dd += FOL_N) {
        fol_out[0][t] = one(cf, xp[0], lv, ad[0], dd[0]);
        fol_out[1][t] = one(cf + 1, xp[1], lv + 1, ad[1], dd[1]);
    }
    s32 *row = fol_rows;
    for (u32 v = 0; v < 16u; v++, row += FOL_ROW_W) {
        u32 t = VTRACK[v] & 15u;
        row[0] = fol_out[0][t];
        row[1] = fol_out[1][t];
    }
    fol_frames++;
}

/* the frame's pre-pass (hooks.S mod_eval, in place of its call of mod_eval_pre: mod_eval_pre's pin has no room for
 * another call, cpage.HOT): the cascade's pass, then the followers, both before stock's evaluator and mx_eval */
void fol_pre(void)
{
    extern void mod_eval_pre(void);
    mod_eval_pre();
    fol_frame();
}

/* a levels packet (link.c -> meter/mixer.c mix_lvl_in: LV_CH units, 1.0 = 0x4000, each the channel's peak since the
 * last packet, 375 a second while asked) -> the taps, 0..0x7FFF (full scale and over: 0x7FFF): T1..T16 the tracks'
 * channels (units 0..15), MAIN the larger of the analog outputs (19, 20) and Overbridge / USB main (22, 23), IN the
 * input (21), USB none (the packet has no USB input channel: 0), CHO / DEL / REV the send returns (units 18, 16, 17:
 * the delay's, reverb's and chorus's blocks in that order, program.py LV_RET_B); then each follower's level, the
 * largest of its taps' (the 22 bits at most: bounded) */
static u16 tap_of(u32 x)
{
    return (u16)(x >= 0x4000u ? 0x7FFFu : x << 1);
}

/* the largest tap of each four-tap group's 16 subsets (nib[g][s]: taps 4g.. in S), so a follower's level is six
 * lookups whatever its mask: the same work every packet, every follower CUST or none (3,215 instructions measured,
 * in the TDM interrupt; a set bit at a time was 15,000 with every follower CUST, measured) */
static u16 nib[6][16];

void fol_lvl_in(const u16 *u)
{
    u16 t[24];
    for (u32 k = 0; k < 16u; k++)
        t[k] = tap_of(u[k]);
    u32 m = u[19];
    if (u[20] > m) m = u[20];
    if (u[22] > m) m = u[22];
    if (u[23] > m) m = u[23];
    t[16] = tap_of(m);
    t[17] = tap_of(u[21]);
    t[18] = 0;
    t[19] = tap_of(u[18]);
    t[20] = tap_of(u[16]);
    t[21] = tap_of(u[17]);
    t[22] = t[23] = 0;
    volatile u16 *tp = fol_tap;
    for (u32 k = 0; k < FOL_TAPS; k++)
        tp[k] = t[k];
    const u16 *tg = t;
    u16 *n = nib[0];
    for (u32 g = 0; g < 6u; g++, tg += 4, n += 16) {
        n[0] = 0;
        for (u32 k = 0, h = 1; k < 4u; k++, h <<= 1) {
            u32 v = tg[k];
            for (u32 j = 0; j < h; j++) {
                u32 a = n[j];
                n[h + j] = (u16)(a > v ? a : v);
            }
        }
    }
    const u32 *mp = fol_mask;
    volatile s32 *xp = fol_x;
    for (u32 i = 0; i < 16u * FOL_N; i++) {
        u32 b = *mp++, x = nib[0][b & 15u], y;
        y = nib[1][b >> 4 & 15u]; if (y > x) x = y;
        y = nib[2][b >> 8 & 15u]; if (y > x) x = y;
        y = nib[3][b >> 12 & 15u]; if (y > x) x = y;
        y = nib[4][b >> 16 & 15u]; if (y > x) x = y;
        y = nib[5][b >> 20 & 15u]; if (y > x) x = y;
        *xp++ = (s32)(x << 16);
    }
    fol_lvls++;
}

/* SRC (and CUST's mask) -> the taps' mask: 0 OFF, 1..18 T1..IN (tap src - 1), CUST the mask, past it tap src - 2 */
u32 fol_mask_of(u32 src, u32 cust)
{
    if (!src || src >= FOL_CHOICES)
        return 0;
    if (src == FOL_CUST)
        return cust & FOL_MASK;
    return 1u << (src < FOL_CUST ? src - 1u : src - 2u);
}

/* track T's field: FOL_FIELD bytes into V (version 1; no field, a later version or a short one: both OFF) */
int fol_get(u32 t, u8 *v)
{
    u32 kit = KIT_NOW();
    for (u32 k = 0; k < FOL_FIELD; k++)
        v[k] = 0;
    v[0] = FOL_VERSION;
    if (!kit || t > 15u)
        return -1;
    u8 g[FOL_FIELD];
    if (wish_get(SOUND(kit, t), FOL_TAG, g, FOL_FIELD) == (int)FOL_FIELD && g[0] == FOL_VERSION)
        for (u32 k = 0; k < FOL_FIELD; k++)
            v[k] = g[k];
    return 0;
}

int fol_put(u32 t, const u8 *v)
{
    u32 kit = KIT_NOW();
    if (!kit || t > 15u)
        return -1;
    return wish_put(SOUND(kit, t), FOL_TAG, v, FOL_FIELD);
}

/* the UI pass (page.c wr_poll): each track's two followers from its sound's field, again when the kit or a record moved.
 * What the field does not hold right (no field, a later version, a short one, values past their tops): OFF / 0 */
void fol_poll(void)
{
    u32 kit = KIT_NOW();
    if (!kit || (kit == seen_kit && wish_edits == seen_edits))
        return;
    seen_kit = kit;
    seen_edits = wish_edits;
    u32 want = 0;
    struct fol_cfg *cp = fol_cfg;
    u32 *ap = coef_a, *dp = coef_d, *mp = fol_mask;
    volatile s32 *xp = fol_x;
    for (u32 t = 0; t < 16u; t++) {
        u8 v[FOL_FIELD];
        fol_get(t, v);
        for (u32 k = 0; k < FOL_N; k++) {
            const u8 *f = v + 1u + FOL_EACH * k;
            struct fol_cfg c;
            c.src = f[0] < FOL_CHOICES ? f[0] : 0u;
            c.atk = f[1] <= FOL_KNOB_MAX ? f[1] : 0u;
            c.dec = f[2] <= FOL_KNOB_MAX ? f[2] : 0u;
            c.thr = f[3] <= FOL_KNOB_MAX ? f[3] : 0u;
            u32 m = fol_mask_of(c.src, (u32)f[4] | (u32)f[5] << 8 | (u32)f[6] << 16);
            *ap++ = fol_coef(c.atk);
            *dp++ = fol_coef(c.dec);
            *cp++ = c;                          /* (aligned: one long) */
            *mp++ = m;
            if (!m)
                *xp = 0;                        /* OFF: its level now (no packet may come again to clear it) */
            xp++;
            want |= m;
        }
    }
    fol_want = want != 0;
    fol_layouts++;
}
