/* The send DELAY and REVERB pages' second page (docs/design/effects/fxpage.md; 2026-11-11, the User: "fct pressed and
 * release switch sub page"): while the Delay page's TYPE is XDLY, or the Reverb page's FDN8 or LONG, a FUNC TAP
 * (FUNC pressed and released with no other key, push or turn between) switches between page 1, stock's eight
 * places as they are, and page 2, eight more parameters of the engine. A small tag at the title bar's right end
 * says 1/2 or 2/2. STOCK type: no page 2, no tag, stock's page untouched.
 *
 *   - FUNC + turn stays stock's coarse jump on page 1 (we take no item there); on page 2 it jumps the
 *     value to the next of 0, its default, 127 (the direction of the turn);
 *   - FUNC + push (the modulation popup) and FUNC + long push (reset) are keys: they disarm the tap and are
 *     passed on; so does any other key, FUNC + FX (the way the send pages are entered, FUNC still down on
 *     arrival: the press of FX disarms it) and any FUNC + turn;
 *   - the delay's TIME (place A) is on both pages: on page 2 that place is stock's, left as stock drew it and
 *     its knob passed on;
 *   - the values are the project's (csrc/inserts/store.c keeps them beside the inserts': fxp_record,
 *     fxp_set_record), sent to the DSP with the change word in the directory page at 0xED0 (link.c).
 *
 * The page hooks, as the INSERT pages' (csrc/inserts/ins.c): fxp_pop (rec.c smp_ui_pop, before stock sees an
 * item), fxp_begin / fxp_draw (page.c wr_screen), fxp_seen (fdn8/ui.c rvt_cell and xdly/ui.c dlt_cell say which
 * page stock drew and which type it holds).
 *
 * 2026-11-12 (the User): the send CHORUS page's TYPE on its empty place E: STOCK (first) or JUNO (Optimist's
 * Juno-106 chorus, dnfw.inserts.jsend). The chorus has no spare stock record (its kit slots 25..31 are all its
 * knobs'; record 111 "Chorus Mix Vol." shares 110's index), so TYPE is the KIT's wishes record (csrc/wishes, tag
 * 0x0101, u8 0 STOCK / 1 JUNO; no field: STOCK), travelling with the kit as delay / reverb TYPE do; chr_get /
 * chr_set are its only readers and writer. Sent as the twelfth word (w[11]; 0 until sent: STOCK). The page
 * is known by stock drawing its DPTH cell (fxp_cell). With JUNO, DPTH is the MIX and SPD the MODE (I / II / I+II):
 * their values stay stock's, kit-stored; their labels are drawn over and their names and value texts swapped
 * (fxp_chorus_poll; stock 1.12's own pointers as constants, never saved at run time).
 *
 * 2026-12-23 (the User: "i wish the reverb could be louder compared to the dry signal ... we have knob H that is not used";
 * "0 +12db ... increments of 3db"; "reverb boost should just be a bitshift"): the Reverb page 1's empty place H (every
 * TYPE) is BOOST, the send reverb's wet gain: 0, 3, 6, 9, 12 dB, shown as a dial and its dB. It is the KIT's wishes record (tag
 * 0x0102, u8 step 1..4; no field: 0 dB, so every kit saved before plays as before), sent in the high byte of the Reverb
 * engine's change word w[6] (the DSP's wr_rvboost, dnfw.fdn8.boost, does the gain). Its code and the code it touched
 * (fxp_cell, fxp_chorus_poll) sit in the hot text's padding (FXP_G* sections, cpage.HOT):
 * .text after the hot routines shorter, .rodata and .data unchanged, so .rodata / .data keep their cache
 * sets (cpage.HOT rodata_at / data_at). chr_seen: 1 the Chorus page is up, 2 the Reverb page. */
typedef unsigned int u32;
typedef unsigned char u8;
typedef signed char s8;

#define SET_PIXEL ((void (*)(void *, int, int, int))0x40113E70u)
#ifndef KEY_HELD                                /* (the host test defines its own) */
#define KEY_HELD  ((int (*)(u32))0x4011FAC4u)
#endif
#define IT_KEY    0
#define IT_KNOB   1
#define K_UP      11
#define K_DOWN    14
#define K_NO      12
#define K_FUNC    17
#define PAGE_DELAY  1                           /* fxp_seen's and fxp_up's page: the Delay page (XDLY), */
#define PAGE_REVERB 2                           /* the Reverb page (FDN8 / LONG) */
#define CHR_DPTH  105u                          /* the Chorus page's DPTH record: its cell drawn = the page is up */
#define CHR_SPD   106u
#define CHR_TAG   0x0101u                       /* the chorus send's TYPE in the kit's wishes record: 0 STOCK, 1 JUNO */
#ifndef CHR_KIT                                 /* (the host test defines its own) */
#define CHR_KIT   (*(volatile u32 *)0x42C5B9ACu) /* the kit the sequencer plays (wish.h WISH_KIT_PLAYING) */
#endif
extern int wish_get(u32 item, u32 tag, u8 *out, u32 max);              /* csrc/wishes/wish.h */
extern int wish_put(u32 item, u32 tag, const u8 *v, u32 vlen);
extern volatile u32 wish_edits;
#define CHR_PLACE 4                             /* E */
#define REV_PRE   123u                          /* the Reverb page's PRE record: its cell drawn = that page is up */
#define RVB_TAG   0x0102u                       /* the send reverb's BOOST in the kit's wishes record: u8 knob 1..127 */
#define RVB_PLACE 7                             /* H */
#define RVB_STEPS 5                             /* 0, 3, 6, 9, 12 dB (dnfw.fdn8.boost STEPS) */
#define RVB_SHIFT 24                            /* the step's place in the change word w[6] (boost.SHIFT) */
/* in the hot text's padding (cpage.HOT pins them): see the top */
#define FXP_GA __attribute__((noinline, section(".text.fxp_ga")))
#define FXP_GB __attribute__((noinline, section(".text.fxp_gb")))
#define FXP_GC __attribute__((noinline, section(".text.fxp_gc")))
#define FXP_GD __attribute__((noinline, section(".text.fxp_gd")))

#include "../waverider/widgets.h"
extern int smp_values_held(void);
extern int smp_overlay_dirty;
extern u32 ins_edits;                           /* moves on every edit: store.c saves the working copy */

struct fxp_param {
    const char *label;                          /* 4 characters at most; "" a place with no parameter yet */
    u8 def;                                     /* the knob 0..127 that is the DSP's value of before this page */
};

/* page 2's places A..H of each page; a parameter's mapping is in the DSP (dnfw.xdly / dnfw.fdn8 design) */
#include "fxp_params.h"

u8 fxp_v[2][8];       /* [page - 1][place]: the knobs 0..127 */
u32 fxp_gen = 0;      /* moves on every change: the link sends */
int fxp_up = 0;       /* page 2 up: 0 none, PAGE_DELAY or PAGE_REVERB */
static int seen = 0;  /* the page stock drew this time (0 none, or not ours) */
static int armed = 0; /* FUNC went down on one of our pages and nothing since */
static int want = 0;  /* UP / DOWN from a page 2: the page whose page 2 opens once
                                                         * stock has drawn it (fxp_draw) */
static int touched = -1;
static int inited = 0;
static int chr_seen = 0;     /* stock drew the Chorus (1) / Reverb (2) page this time */
static int chr_touched = 0;
static u32 chr_kit = 0;       /* chr_get's cache: the kit and wish_edits it read */
static u32 chr_ed = 0xFFFFFFFFu;
static u8 chr_val = 0;
static int chr_sent = 0;     /* the TYPE | BOOST << 8 the last words carried */

/* the playing kit's chorus TYPE (0 STOCK, 1 JUNO): read again only when the kit or a record changed */
static int chr_get(void)
{
    u32 kit = CHR_KIT, ed = wish_edits;
    if (kit != chr_kit || ed != chr_ed) {
        u8 t = 0;
        chr_val = kit && wish_get(kit, CHR_TAG, &t, 1) == 1 && t == 1;
        chr_kit = kit;
        chr_ed = ed;
    }
    return chr_val;
}

/* TYPE V into the playing kit's record (STOCK: the field removed, as a kit that never had one). The record is
 * linked into the stored kit at stock's next save of it (KitActive's mirror, kit SAVE, project SAVE) */
static void chr_set(int v)
{
    u32 kit = CHR_KIT;
    u8 t = (u8)v;
    if (!kit || v == chr_get())
        return;
    wish_put(kit, CHR_TAG, &t, v ? 1u : 0u);
    chr_ed = 0xFFFFFFFFu;                       /* read it back */
}

/* the playing kit's reverb BOOST knob, 0..127 (2026-12-23, the User: "the button moves too fast, it should move like other
 * buttons": a knob turned through 0..127 like the inserts' TYPE, its five steps bands of it) */
static FXP_GB int rvb_pos(void)
{
    u8 s = 0;
    u32 kit = CHR_KIT;
    return kit && wish_get(kit, RVB_TAG, &s, 1) == 1 && s < 128 ? s : 0;
}

/* the playing kit's reverb BOOST step, 0..4: the knob's band */
static FXP_GB int rvb_get(void)
{
    return rvb_pos() * RVB_STEPS >> 7;
}

static const char *text(int page, int i, int v);

static const struct fxp_param *table(int page)
{
    return page == PAGE_DELAY ? fxp_delay : fxp_reverb;
}

/* every value to its default (power-on, a NEW project, a project saved before this build) */
void fxp_defaults(void)
{
    for (int g = 0; g < 2; g++)
        for (int k = 0; k < 8; k++)
            fxp_v[g][k] = table(g + 1)[k].def;
    inited = 1;
    fxp_gen++;
}

static void init(void)
{
    if (!inited)
        fxp_defaults();
}

int fxp_default(void)                           /* (2026-12-18, csrc/recall) every value is its default */
{
    init();
    for (int g = 0; g < 2; g++)
        for (int k = 0; k < 8; k++)
            if (fxp_v[g][k] != table(g + 1)[k].def)
                return 0;
    return 1;
}

/* store.c's view: the sixteen bytes as saved, and set back */
void fxp_record(u8 *f)
{
    init();
    for (int g = 0; g < 2; g++)
        for (int k = 0; k < 8; k++)
            f[8 * g + k] = fxp_v[g][k];
}

void fxp_set_record(const u8 *f)
{
    init();
    for (int g = 0; g < 2; g++)
        for (int k = 0; k < 8; k++)
            fxp_v[g][k] = f[8 * g + k] & 0x7F;
    fxp_gen++;
}

/* the words link.c sends to the directory page (design.EX): the Delay engine's change word and its five values
 * (kf kn wl wr sn: the formulas of fxp_derive.h), the Reverb engine's the same way (none yet: change word 0) */
#define FXP_WORDS 12
#include "fxp_derive.h"

/* 2026-12-05 (Wishes 1.0.1: EXCEPTION V0B, a Line-F trap, at fxp_words + 2 on the DN2): the DN2's ColdFire, an
 * MCF5441x, has NO floating-point unit, and this used to be float C (-mcpu=5475 compiled it to FPU instructions,
 * which the emulator's generic m68k core ran). Now integers only: a value is held as an integer V at the scale
 * 2^-FXP_Q (the constants of fxp_derive.h, exact there), and each float32 operation of the formulas is the exact
 * integer result rounded to 24 significant bits (r24: to nearest, ties to even, as the FPU's fsmul / fsadd did and
 * numpy's float32 does). test/test_fxpage.py holds every knob of every parameter to the design and to the old float
 * formulas, bit for bit. All values here are normal floats (no zero but 0 itself, no subnormal, no overflow). */
#define FX_ONE (1u << FXP_Q)                    /* 1.0 at the scale */
#define F_ONE  0x3F800000u                      /* float32 1.0 */

/* the top set bit of V > 0 */
static int top(u32 v)
{
    int p = 31;
    while (!(v >> p))
        p--;
    return p;
}

/* V rounded to 24 significant bits (to nearest, ties to even), at V's own scale */
static u32 r24(u32 v)
{
    if (!v || top(v) < 24)
        return v;
    int s = top(v) - 23;
    u32 rem = v & ((1u << s) - 1), half = 1u << (s - 1);
    v -= rem;
    if (rem > half || (rem == half && (v >> s & 1)))
        v += 1u << s;
    return v;
}

/* the float32 bits of V x 2^-Q (V of 24 significant bits at most, from r24; 0 gives 0.0) */
static u32 pack(u32 v, int q)
{
    if (!v)
        return 0;
    int p = top(v);
    u32 m = p >= 23 ? v >> (p - 23) : v << (23 - p);
    return (u32)(p - q + 127) << 23 | (m & 0x7FFFFFu);
}

/* K x C: one float32 multiply of the knob K by the constant C (fixed), rounded */
static u32 mul(int k, u32 c)
{
    return r24((u32)k * c);
}

/* WDTH's two words, (1 + x) / 2 and (1 - x) / 2 of x = K x C: each sum rounded, the halving exact */
static void width(u32 *w, int k, int def, u32 c)
{
    w[0] = F_ONE;
    w[1] = 0;
    if (k != def) {
        u32 x = mul(k, c);
        w[0] = pack(r24(FX_ONE + x), FXP_Q + 1);
        w[1] = pack(r24(FX_ONE - x), FXP_Q + 1);
    }
}

/* the Reverb engine's change word w[6]: the change count (the DSP reads 0 as nothing received, so never 0) with the BOOST
 * step in its high byte */
static FXP_GA u32 rvb_w6(void)
{
    u32 g = fxp_gen & 0x00FFFFFFu;
    return (g ? g : 1u) | (u32)rvb_get() << RVB_SHIFT;
}

void fxp_words(u32 *w)
{
    init();
    for (int k = 0; k < FXP_WORDS; k++)
        w[k] = 0;
    const u8 *d = fxp_v[0];
    w[0] = fxp_gen;
    w[1] = xd_kf_bits[d[1] & 127];
    w[2] = d[2] == XD_KN_DEF ? XD_KNEE_BITS : pack(r24(mul(d[2], XD_KN_STEP_Q) + XD_KN_LO_Q), FXP_Q);
    width(w + 3, d[3], XD_WD_DEF, XD_WD_K_Q);
    int n = (int)d[4] - 64;                     /* (k - 64) x IN_K: 0 at the default */
    w[5] = n < 0 ? pack(mul(-n, XD_IN_K_Q), FXP_Q) | 0x80000000u : pack(mul(n, XD_IN_K_Q), FXP_Q);
    const u8 *r = fxp_v[1];                     /* the Reverb engine's: sd f wl wr (dnfw.fdn8.design.derive) */
    w[7] = r[0] == FD_DF_DEF ? F_ONE : pack(mul(r[0], FD_DF_K_Q), FXP_Q);
    w[8] = r[2] == FD_FZ_DEF ? 0 : pack(mul(r[2], FD_FZ_K_Q), FXP_Q);
    width(w + 9, r[1], FD_WD_DEF, FD_WD_K_Q);
    w[6] = rvb_w6();
    w[11] = (u32)chr_get();                     /* the chorus send's TYPE (dnfw.inserts.design.JS_TYPE) */
    chr_sent = (int)(w[11] | w[6] >> RVB_SHIFT << 8);
}

/* page.c wr_poll, once a UI loop: with JUNO, records 105 / 106 named Mix / Mode, their values MIX % and I / II / I+II;
 * stock's names and formatter otherwise (stock 1.12's own: 0x40210a01 "Depth", 0x40210a3b "Speed", 0x400e3030) */
#define REC_AT(id)    (REC_BASE + 60u * (id))
#define REC_LONG(id)  (*(const char **)(REC_AT(id) + 0x28u))
#define REC_FMT(id)   (*(void **)(REC_AT(id) + 0x34u))
#define STOCK_FMT     0x400E3030u
static int chr_state = -1;

static void put(char *b, const char *s)
{
    int k = 0;
    while (s[k]) {
        b[k] = s[k];
        k++;
    }
    b[k] = 0;
}

static void chr_mix(int v, char *b)
{
    if (!chr_get()) {
        ((void (*)(int, char *))STOCK_FMT)(v, b);
        return;
    }
    put(b, text(0, 0, (v >> 8) & 0x7F));
}

static void chr_mode(int v, char *b)
{
    static const char *const m[3] = {"I", "II", "I+II"};
    if (!chr_get()) {
        ((void (*)(int, char *))STOCK_FMT)(v, b);
        return;
    }
    put(b, m[(((v >> 8) & 0x7F) * 3) >> 7]);
}

FXP_GB void fxp_chorus_poll(void)
{
    init();
    int j = chr_get();
    if ((j | rvb_get() << 8) != chr_sent)
        fxp_gen++;                              /* TYPE or BOOST moved (turned, or another kit / record): the link sends */
    if (j == chr_state)
        return;
    REC_FMT(CHR_DPTH) = (void *)chr_mix;
    REC_FMT(CHR_SPD) = (void *)chr_mode;
    REC_LONG(CHR_DPTH) = j ? "Mix" : (const char *)0x40210A01u;
    REC_LONG(CHR_SPD) = j ? "Mode" : (const char *)0x40210A3Bu;
    chr_state = j;
}

/* 1 when any value is not at its default: the DSP then needs the words (link.c); at the defaults it runs the old constants */
int fxp_active(void)
{
    init();
    for (int g = 0; g < 2; g++)
        for (int k = 0; k < 8; k++)
            if (fxp_v[g][k] != table(g + 1)[k].def)
                return 1;
    return chr_get() | rvb_get();
}

/* page.c wr_screen: before stock draws */
extern int cmp3_hook(u32 op, u32 a, u32 b);     /* (2.2.0, csrc/cmp3/cmp3.c) CMP3's module: 0 without it */
#define C3_BEGIN 1u
#define C3_CELL 2u
#define C3_POP 3u
#define C3_DRAW 4u

void fxp_begin(void)
{
    seen = 0;
    chr_seen = 0;
    cmp3_hook(C3_BEGIN, 0, 0);
}

/* (2.2.0) page.c wr_cell, beside fxp_cell (which sits in the hot text's padding): CMP3's module sees the cell stock drew */
void fxp_cmp3_cell(u32 id)
{
    cmp3_hook(C3_CELL, id, 0);
}

/* page.c wr_cell: stock drew cell ID (the Chorus page's DPTH: that page is up) */
FXP_GD void fxp_cell(u32 id)
{
    if (id == CHR_DPTH)
        chr_seen = 1;
    else if (id == REV_PRE)
        chr_seen = 2;
}

int fxp_chorus_type(void)
{
    return chr_get();
}

/* fdn8/ui.c rvt_cell, xdly/ui.c dlt_cell: stock drew the TYPE cell of page PAGE, whose type is ours (1) or stock's (0) */
void fxp_seen(int page, int ours)
{
    seen = ours ? page : 0;
}

int fxp_visible(void)
{
    return fxp_up && fxp_up == seen;
}

static int clamp(int v, int lo, int hi)
{
    return v < lo ? lo : v > hi ? hi : v;
}

/* a turn of knob K (1..8) on page 2, DELTA clicks; FUNC held: the jump to the next of 0, the default, 127 */
static void turn(int k, int delta)
{
    int g = fxp_up - 1, i = k - 1;
    const struct fxp_param *p = &table(fxp_up)[i];
    if (!p->label[0])
        return;
    int v = fxp_v[g][i];
    if (KEY_HELD(K_FUNC)) {
        int lo = 0, mid = p->def, hi = 127;
        if (delta > 0)
            v = v < mid ? mid : hi;
        else
            v = v > mid ? mid : lo;
    } else {
        v = clamp(v + delta, 0, 127);
    }
    touched = i;
    if (v != fxp_v[g][i]) {
        fxp_v[g][i] = (u8)v;
        fxp_gen++;
        ins_edits++;
    }
}

/* UP / DOWN on a page 2 (2026-11-20, the User: "It already pages through Delay/Reverb etc. but stays within the FUNC /
 * no-FUNC pages: no mixing of groups, two different sets of pages"). On page 1 the arrows stay stock's (Delay ->
 * Reverb -> Chorus, stopping at the ends, measured on stock 1.12: scripts/emu_updown_pages.py). On a page 2 they step
 * among the page 2s only: the next / previous send page's page 2 when its TYPE has one (XDLY; FDN8 or LONG), else
 * nowhere (never a page 1). The step is stock's own (the item goes on); fxp_draw opens page 2 of the page it drew.
 * FUNC held: stock's. -> 1 when the item is ours (dropped: no step) */
static int arrow(u32 code)
{
    extern int dlt_state, rvt_state;            /* csrc/xdly/ui.c, csrc/fdn8/ui.c: the TYPE is ours (1) */
    if (KEY_HELD(K_FUNC))
        return 0;
    int to = fxp_up + (code == K_DOWN ? 1 : -1);
    if (!(to == PAGE_DELAY ? dlt_state == 1 : to == PAGE_REVERB ? rvt_state == 1 : 0))
        return 1;
    want = to;
    return 0;
}

/* 2026-11-30 (csrc/cue): FUNC + [TRIG] taken by CUE before this saw the [TRIG]: FUNC is a modifier now, its release no tap */
void fxp_func_used(void)
{
    armed = 0;
}

/* a turn of D on the Reverb page 1's BOOST (H): the knob moved by D like any knob, held at 0 and 127; 0 removes the field,
 * as a kit that never had one (its page 2 takes H first: fxp_pop) */
static FXP_GC void rvb_turn(int d)
{
    u32 kit = CHR_KIT;
    if (!kit)
        return;
    int s = rvb_pos() + d;
    u8 v = (u8)(s < 0 ? 0 : s > 127 ? 127 : s);
    wish_put(kit, RVB_TAG, &v, v ? 1u : 0u);
}

/* rec.c smp_ui_pop, after ins_pop: 1 when the item is ours (it is dropped) */
int fxp_pop(u8 *it)
{
    if (cmp3_hook(C3_POP, (u32)it, 0))
        return 1;                               /* (2.2.0) the Compressor page's FUNC tap and pages 2..5 (CMP3's module) */
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int down = (flags & 1u) && !(flags & 0x10u);
    if (it[0] == IT_KEY) {
        if (code == K_FUNC) {
            if (flags & 8u)
                return 0;                       /* an auto-repeat */
            if (down) {
                armed = seen != 0 || fxp_visible();     /* FUNC went down on one of our pages */
            } else if (armed) {
                armed = 0;                      /* the tap: FUNC up with nothing between */
                extern u32 mtr_func_ended;      /* (2026-11-19: not the release that ends the system meter, a FUNC
                                                 * held after a tap: csrc/meter/meter.c) */
                if (seen && !mtr_func_ended) {
                    fxp_up = fxp_up == seen ? 0 : seen;
                    touched = -1;
                    smp_overlay_dirty = 1;
                }
            }
            return 0;                           /* FUNC goes on to stock, as ever */
        }
        armed = 0;                              /* any other key: FUNC is a modifier now */
        if (down)
            want = 0;                           /* (another press before stock drew the step: no page 2 opened) */
        if (down && !(flags & 8u) && code == K_NO && fxp_visible()) {
            fxp_up = 0;                         /* 2026-12-01 (the User: "NO always exits"): page 2 closes to its page 1
                                                 * (stock's, under it; stock's NO there does nothing: emu_no_exits) */
            touched = -1;
            smp_overlay_dirty = 1;
            return 1;                           /* (rec.c takes its repeats and release with it) */
        }
        if (down && (code == K_UP || code == K_DOWN) && fxp_visible())
            return arrow(code);                 /* (a repeat too, as stock's pages step on it) */
        return 0;
    }
    if (it[0] == IT_KNOB) {
        armed = 0;
        if (chr_seen == 1 && code == CHR_PLACE + 1) {   /* the Chorus page's TYPE: a turn right JUNO, left STOCK */
            int v = (s8)it[8] > 0 ? 1 : (s8)it[8] < 0 ? 0 : chr_get();
            chr_set(v);
            chr_touched = 1;
            smp_overlay_dirty = 1;
            return 1;
        }
        if (fxp_visible() && code >= 1 && code <= 8 && !(fxp_up == PAGE_DELAY && code == 1)) {
            turn((int)code, (s8)it[8]);
            smp_overlay_dirty = 1;
            return 1;
        }
        if (chr_seen == 2 && code == RVB_PLACE + 1) {   /* the Reverb page 1's BOOST (its page 2 took H above) */
            rvb_turn((s8)it[8]);
            smp_overlay_dirty = 1;
            return 1;
        }
    }
    return 0;
}

/* 90 WISHES EDIT (csrc/livectl/wedit.c, docs/design/live-control/wishes-edit.md): area 5's own items. ITEM 0 the Chorus
 * TYPE (0 STOCK, 1 JUNO: chr_set, as the page's E); 8 + place the Delay page 2's, 16 + place the Reverb page 2's (a
 * labelled place, not the Delay's TIME), 0..127, as the page's turn -> the reason (routes.h MXE_*: 0 done, 2 no such
 * place, 11 the kit's record took no field) */
u32 fxp_host_set(u32 item, u32 v)
{
    init();
    if (item == 0u) {
        if (v > 1u)
            return 2u;
        if ((int)v == chr_get())
            return 0u;
        chr_set((int)v);
        if (chr_get() != (int)v)
            return 11u;
        smp_overlay_dirty = 1;
        return 0u;
    }
    u32 g = item >= 16u ? 1u : 0u, i = item - 8u - 8u * g;
    if (item < 8u || item > 23u || !table((int)g + 1)[i].label[0] || (g == 0u && i == 0u) || v > 127u)
        return 2u;
    if (fxp_v[g][i] == v)
        return 0u;
    fxp_v[g][i] = (u8)v;
    fxp_gen++;
    ins_edits++;
    smp_overlay_dirty = 1;
    return 0u;
}

/* wedit.c's READ: the Chorus TYPE, then page 2's sixteen values (Delay A..H, Reverb A..H) */
void fxp_host_read(u8 *out)
{
    init();
    out[0] = (u8)chr_get();
    for (int k = 0; k < 16; k++)
        out[1 + k] = fxp_v[k >> 3][k & 7];
}

static void fill(void *c, int x0, int y0, int x1, int y1, int on)
{
    extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
    cv_fill(c, x0, y0, x1, y1, on);             /* (2026-11-17) the same pixels a column word at a time: page.c */
}

/* The page dots (the User, 2026-12-12: the "1/2" tag covered stock's tempo in the title bar, so it is gone; "page
 * dots, the way our machine pages do"). One column, x 125..127, as stock's send pages draw it (one dot a page, the
 * page's filled); a page 2 is one dot more at its end, the way FILTER 2, AMP and FX extend the same column (csrc/
 * waverider/dots.c reads and redraws it): page 1 shows stock's dots and the extra one, unlit, so FUNC's page 2 is
 * seen; page 2 lights it (its own fills wipe the column, so the dots are read before them). A second column beside
 * the first was not used: the places' labels reach x 120, and the star, FUNC and the other pages know one column only. */
extern int wr_dots_read(void *c, int *at);
extern void wr_dots_draw(void *c, int n, int at);

/* a place's value in its unit (md_page.c mu_fxp, dnfw.engines.units _fxp_units: 2026-11-13, the User: no bare
 * 0..127): SLEW ms, KNEE dB, INPT signed %, DIFF %; a place without one in % */
extern const char *mu_fxp(int page, int place, int k);

static const char *text(int page, int i, int v)
{
    static char b[8];
    const char *u = page == PAGE_DELAY || page == PAGE_REVERB ? mu_fxp(page - 1, i, v) : 0;   /* (0: JUNO's chorus MIX, a %) */
    if (u)
        return u;
    int pc = (v * 100 + 63) / 127, n = 0;
    if (pc >= 100)
        b[n++] = '1';
    if (pc >= 10)
        b[n++] = (char)('0' + (pc / 10) % 10);
    b[n++] = (char)('0' + pc % 10);
    b[n++] = '%';
    b[n] = 0;
    return b;
}

/* the Chorus page: TYPE at E; with JUNO, A and B relabelled MIX and MODE */
static void chorus_draw(void *c)
{
    int j = chr_get();
    fill(c, wg_x(CHR_PLACE) - 2, wg_y(CHR_PLACE), wg_x(CHR_PLACE) + 24, wg_y(CHR_PLACE) + 26, 0);
    wg_choice(c, CHR_PLACE, j ? "JUNO" : "STCK");
    wg_label(c, CHR_PLACE, "TYPE");
    if (j && !smp_values_held()) {
        wg_label(c, 0, "MIX");
        wg_label(c, 1, "MODE");
    }
}

/* the Reverb page 1's BOOST at H: a dial at the step, its dB as the label (stock's empty box there wiped first; the page
 * dots' column, x 125..127, is left alone) */
static FXP_GA void boost_draw(void *c)
{
    int s = rvb_get(), db = 3 * s, n = 0;
    char v[5];
    if (db >= 10)
        v[n++] = '1';
    v[n++] = (char)('0' + db % 10);
    v[n++] = 'd';
    v[n++] = 'B';
    v[n] = 0;
    fill(c, wg_x(RVB_PLACE) - 1, wg_y(RVB_PLACE), wg_x(RVB_PLACE) + 21, wg_y(RVB_PLACE) + 26, 0);
    wg_knob(c, RVB_PLACE, (s * 127 + 2) / (RVB_STEPS - 1));
    wg_label(c, RVB_PLACE, v);
}

/* page.c wr_screen, after stock's screen (and the other pages' dots) */
void fxp_draw(void *c)
{
    init();
    cmp3_hook(C3_DRAW, (u32)c, 0);              /* (2.2.0) CMP3's module: its title and pages on the Compressor page */
    if (chr_seen == 1)
        chorus_draw(c);
    else if (chr_seen && !fxp_visible())
        boost_draw(c);                          /* (the Reverb page 1, every TYPE) */
    if (want && seen != fxp_up) {               /* stock stepped its page on UP / DOWN from a page 2: */
        if (seen == want)                       /* that page's page 2 (else: its TYPE was not ours after all) */
            fxp_up = seen;
        want = 0;
        touched = -1;
    }
    if (fxp_up && fxp_up != seen)
        fxp_up = 0;                             /* stock moved to another page (or the TYPE is stock's) */
    if (!seen)
        return;
    int dots_at, dots_n = wr_dots_read(c, &dots_at);    /* (before page 2's fills clear the column) */
    if (!dots_n)
        dots_n = 3;                             /* (stock's send pages: Delay, Reverb, Chorus) */
    if (!fxp_up) {
        wr_dots_draw(c, dots_n + 1, dots_at);   /* page 1: the extra dot unlit */
        return;
    }
    const struct fxp_param *p = table(fxp_up);
    int g = fxp_up - 1;
    fill(c, 18, 0, 127, 26, 0);                 /* the places (the bottom row's wide cell starts at x 20); the Delay's A (TIME) stays stock's */
    fill(c, fxp_up == PAGE_DELAY ? wg_x(1) - 2 : 22, 27, 127, 53, 0);
    for (int s = 0; s < 8; s++) {
        if (!p[s].label[0] || (fxp_up == PAGE_DELAY && s == 0))
            continue;
        wg_knob(c, s, fxp_v[g][s]);
        const char *vt = (smp_values_held() || s == touched) ? text(fxp_up, s, fxp_v[g][s]) : 0;
        wg_label(c, s, vt ? vt : p[s].label);
    }
    wr_dots_draw(c, dots_n + 1, dots_n);        /* (page 2 has no tag: its own title says it) the extra dot lit */
}
