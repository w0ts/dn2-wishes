/* FILTER 2's pages, FLTR 3/4 and 4/4 (the User, 2026-11-25/26; docs/design/effects/filter2.md). OS 1.12. The values: f2.c.
 *
 * Stock's FLTR page is one view (class FLTR_VTABLE) whose word +0x90 is its sub-page, 0 for 1/2 and 1 for 2/2 (measured
 * in the 1.12 emulator, scripts/emu_fltr_subpage.py). Ours open over stock's 2/2 and stock stays on 2/2 under them, so:
 *   - [FLTR] tapped on 2/2 or on ours (stock's own step is on a tap's release): csrc/inserts/ovw.c holds the press back
 *     as it does FX's and plays the tap after the release (ovw_poll). On 2/2 the played press opens 3/4 here, on 3/4 it
 *     goes to 4/4 (eaten, its release with it); on 4/4 it goes on to stock (2/2 -> 1/2) and ours closes.
 *   - DOWN: 2/4 -> 3/4 -> 4/4 (stops there); UP: 4/4 -> 3/4 -> 2/4 (ours closes).
 *   - NO, or a key that leaves (not FUNC, YES, the arrows, the trig keys, the pushes), closes ours, as the INSERT pages.
 *
 * 2026-11-26 (the User: "the same as filter 1"): the pages are filter 1's FLTR 1/2 and 2/2 for FILTER 2's TYPE, knob for
 * knob, drawn by stock's own cell widget (the FLTR view's +180, 0x4006448A) with stock's record ids and FILTER 2's
 * values, then stock's envelope drawing (SHAPE_FENV), the type's response curve (as stock's 0x4006ECA8 switch) and on
 * 4/4 the BASE / WDTH band, as stock's FLTR draws (0x4006EABE, 0x4006E7D4). While they draw, f2_field_drawn tells
 * page.c's wr_cell hook the cells are ours (no filter 1 value painted over them), and page.c wr_flt_as gives the
 * records the names and value texts of FILTER 2's type (an ANALOG type's MODE, else stock's).
 *   3/4: A ATK  B DEC  C SUS  D REL  | E FREQ F RESO G TYPE H ENV   (per type: E/F/G as filter 1's, LOWPASS 4 no G;
 *        ANALOG: C, D empty, G MODE); FUNC held: A is DEL, as stock's FLTR 1/2
 *   4/4: A DEL  B -    C DRIV D KEY.T| E BASE F WDTH G BW.RT H RSET. DRIV is FILTER 2's own (a plain dial)
 *   (2026-12-20, the User: one ANALOG filter: its second filter's FRQ2 RES2 places, 3/4's C D, are empty; its MOD2
 *   place is DEL's, the ANALOG envelope's delay, so A is DEL on every type. ROUT (SERIAL / PARALLEL) and MIX moved to
 *   stock's FLTR 2/4, B and C, drawn and turned here while FILTER 2 is on: stock2_draw, stock2_turn)
 */
#include "f2.h"
#include "../knobs/knob.h"
#include "../waverider/widgets.h"

#define KEY_HELD   ((int (*)(u32))0x4011FAC4u)
#define PAGE_DOTS  ((void (*)(void *, void *, int, int, int))0x4006598Au)
#define LOCK_FILL  ((void (*)(void *, int, int, int, int, int))0x40114B22u)
#define EMPTY      0x446462A8u                                 /* the sheet stock blits for a place with no record */
#define FLTR_VTABLE 0x401E24C4u                                /* stock's FLTR page view (ins.c) */
#define FLTR_SUB   0x90u                                       /* its sub-page word: 0 FLTR 1/2, 1 2/2 (measured) */
#define ANIM       ((u32 (*)(u32, u32))0x40113626u)            /* (page + 148, place): stock's knob animation */
#define SHAPE_FENV ((void (*)(u32, void *, int, int, s32, s32, s32, s32, s32))0x400654ACu)  /* DEL ATK DEC SUS REL */
#define CURVE_MM   ((void (*)(u32, void *, int, int, s32, s32, s32))0x4006604Eu)          /* FREQ RESO TYPE */
#define CURVE_LP   ((void (*)(u32, void *, int, int, s32, s32, s32))0x40065D9Eu)          /* FREQ RESO code */
#define CURVE_COMB ((void (*)(u32, void *, int, int, s32, s32, s32, s32))0x4006626Au)     /* FREQ FDBK LPF sign */
#define BAND       ((void (*)(u32, void *, int, int, s32, s32))0x400665DCu)               /* BASE WDTH */
#define RECORD_FMT_AT(id) (*(void (**)(int, char *))(REC_BASE + 60u * (id) + 0x34u))     /* the value's text */
typedef void (*knob_fn)(u32, void *, int, int, u32, s32, u32, u32, u32, u32, u32);
#define IT_KEY     0
#define IT_KNOB    1
#define K_FLTR     3u
#define K_UP       11u
#define K_NO       12u
#define K_DOWN     14u
#define K_FUNC     17u
#define K_ENC_A    41u
#define K_ENC_H    48u
#define F_PRESS    0x01u
#define F_REPEAT   0x08u
#define F_RELEASE  0x10u

/* the pages' places: a kind, or one of the track's own values, or P_NONE (stock's empty place) */
#define P_NONE     (-1)
#define P_BASE     20
#define P_WDTH     21
#define P_BWRT     22
#define P_RSET     23
/* (2026-12-20, the User) 4/4's B is empty: MIX and SER / PAR (ROUT) moved to stock's FLTR 2/4, B and C (stock2_*) */
static const s8 PLACE[2][8] = {{K_ATK, K_DEC, K_SUS, K_REL, K_FREQ, K_RES, K_G, K_ENV},
                               {K_DEL, P_NONE, K_DRIV, K_KEYT, P_BASE, P_WDTH, P_BWRT, P_RSET}};
/* stock's record ids for the places (0: ours, a plain dial; E F G by type: f2_rec_*) */
static const u16 REC[2][8] = {{45, 46, 47, 48, 0, 0, 0, 49}, {44, 0, 0, 51, 52, 53, 60, 50}};
#define REC_DEL    44u
#define F2_DEST    0xCEu                                       /* matrix.c MX_F2_DEST */

static const char *const KNAME[N_K] = {"TYPE", "G", "DRIV", "KEY.T", "FREQ", "RESO", "ENV", "MIX",
                                       "ATK", "DEC", "SUS", "REL", "DEL"};
static const char *const G_NAME[N_TYPES] = {"TYPE", "TYPE", "-", "Q", "LPF", "TYPE", "LPF", "MODE", "MODE", "MODE",
                                            "MODE", "MODE"};
static const char *const RES_NAME[N_TYPES] = {"RESO", "RESO", "RESO", "GAIN", "FDBK", "RESO", "FDBK", "RESO", "RESO",
                                              "RESO", "RESO", "RESO"};

int f2_up F2D = 0;                              /* FILTER 2's page up: 0, 3 (FLTR 3/4) or 4 (4/4) (the checks read it) */
u32 f2_turns F2D = 0, f2_opens F2D = 0, f2_toggles F2D = 0, f2_draws F2D = 0;   /* (the checks) */
static int f2_drawing F2D = 0;                  /* f2_draw's walk going on (f2_field_drawn) */
static int touched F2D = -1;                    /* the place last turned: its value shown */
static char ttl[24] F2D;                        /* our title, "FILTER 2 (n/4)" */
static u32 title_from F2D = 0;                  /* the stock title last renamed */
static char sname[16] F2D;                      /* stock's FLTR title's name (before " (n/2)") */

extern u32 ins_view_of(u32 cls);                /* csrc/inserts/ins.c */
extern void ins_say(const char *text, int slide);
extern const char *ins_title_now(void);
extern int smp_values_held(void);
extern void wr_flt_as(int ftype);               /* page.c: the records' names / texts as filter type FTYPE's (-2 back) */
extern int wr_flt_mode(void *canvas, int x0, int y0, u32 id, int v, int ftype);   /* page.c: an ANALOG MODE's text; -> its
                                                 * list's place (at << 12 | n << 8 | list), -1 none */
extern const char *wr_flt_mode_name(int i, int arg);   /* page.c: the list's names (ARG & 0xFF) */
extern int wr_flt_mode_step(int arg, int v, int d);    /* page.c: a record value D entries on, its band's middle */
typedef const char *(*wpop_name_fn)(int i, int arg);
typedef void (*wpop_move_fn)(int d, int arg);
extern void wpop_offer_mv(int slot, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg,
                          wpop_move_fn move);

static u32 fltr_view(void)
{
    return ins_view_of(FLTR_VTABLE);
}

static int stock_sub(void)                      /* stock's FLTR sub-page (0, 1), -1 not up */
{
    u32 v = fltr_view();
    return v ? (int)(*(volatile u32 *)(v + FLTR_SUB) & 1u) : -1;
}

int f2_visible(void)
{
    return f2_up;
}

/* page.c wr_cell: the cell being drawn is one of FILTER 2's (no hook of filter 1's paints over it) */
int f2_field_drawn(u32 id)
{
    (void)id;
    return f2_drawing;
}

/* csrc/inserts/ins.c ins_title_icon: FILTER 2's TYPE while its page is up (the title bar's icon is FILTER 2's type's, not
 * filter 1's; 2026-11-26, the User), else -1. TYPE has no lock: the UI sound's field */
int f2_title_type(void)
{
    if (f2_up != 3 && f2_up != 4)
        return -1;
    u8 v[V_N];
    f2_get(f2_ui_sound(), v);
    return f2_type_of(v);
}

/* csrc/inserts/ovw.c: [FLTR]'s press is ours (held back, its tap played): our pages up, or stock's FLTR 2/2 */
static int ui_type(void);
static int stock2_on(void);
static int stock2_touched F2D = -1;           /* (2026-12-20) stock's FLTR 2/4: B or C last turned */

/* 2026-12-11 (the User: "can we have only 2 pages when filter 2 is off ?"): FILTER 2 OFF on the track (TYPE 0): stock's
 * FLTR page alone, 1/2 and 2/2 as stock's (its dots, its titles, [FLTR] and DOWN as stock's); FILTER 2 is picked as
 * before with RIGHT (FILTER 2 SEL, csrc/msel), then 3/4 and 4/4 are there. Picked OFF on 3/4 or 4/4: ours closes */
static int f2_pages(void)
{
    return ui_type() != 0;
}

int f2_fltr_ours(void)
{
    return f2_up || (stock_sub() == 1 && f2_pages());
}

static void title_name(char *out, const char *t, int page)  /* T's text before " (", then " (PAGE/4)" (/2: f2_pages) */
{
    int n = 0;
    while (t && t[n] && n < 14 && !(t[n] == ' ' && t[n + 1] == '('))
        n++;
    for (int i = 0; i < n; i++)
        out[i] = t[i];
    out[n++] = ' ';
    out[n++] = '(';
    out[n++] = (char)('0' + page);
    out[n++] = '/';
    out[n++] = f2_pages() ? '4' : '2';
    out[n++] = ')';
    out[n] = 0;
}

static void show(int page)                      /* our page PAGE (3, 4) up, its title said */
{
    if (!f2_up)
        f2_opens++;
    f2_up = page;
    touched = -1;
    smp_overlay_dirty = 1;
    title_name(ttl, "FILTER 2", page);
    ins_say(ttl, 1);
}

static void close(void)
{
    f2_up = 0;
    smp_overlay_dirty = 1;
    title_from = 0;                             /* stock's title renamed again (f2_dots) */
    if (stock_sub() == 1) {                     /* (UP, NO: stock's 2/2 shows again, its title not posted anew: ours
                                                 * says it; [FLTR] then steps stock to 1/2, which posts its own) */
        static char t2[24] F2D;
        title_name(t2, sname[0] ? sname : "FILTER", 2);
        ins_say(t2, 1);
    }
}

/* f2.c f2_poll, every UI pass: FILTER 2 OFF while 3/4 or 4/4 is up (the FLT2 list's OFF once the list has closed, a
 * preset, a kit change): ours closes, stock's 2/2 (2026-12-11: in f2_draw it waited for a redraw that need not come) */
void f2_page_poll(void)
{
    extern int msel_fp_open(void);
    if (f2_up && !f2_pages() && !msel_fp_open())
        close();
    if (!stock2_on())
        stock2_touched = -1;                    /* stock's FLTR 2/4 left: B and C show their names again */
}

/* page knob K's place on the page up for TYPE (a kind, a track value, P_NONE); FUNC held on 3/4: A is DEL */
static int place_of(int k, int type)
{
    if (f2_up != 3 && f2_up != 4)
        return P_NONE;
    int p = PLACE[f2_up - 3][k & 7];
    if (f2_up == 3 && (k & 7) == 0 && KEY_HELD(K_FUNC))
        p = K_DEL;
    if (type >= T_ANALOG && (p == K_SUS || p == K_REL))
        return P_NONE;                          /* (2026-12-20) the second filter's FRQ2 RES2 places, gone: empty (its
                                                 * MOD2 place is DEL's, the ANALOG envelope's delay since) */
    return p == K_G && !f2_g_top[type] ? P_NONE : p;
}

static int ui_type(void)
{
    u8 v[V_N];
    f2_get(f2_ui_sound(), v);
    return f2_type_of(v);
}

static const char *kind_name(int p, int type)   /* kind P's name as FILTER 2's TYPE calls it */
{
    if (p == K_G)
        return G_NAME[type];
    if (p == K_RES)
        return RES_NAME[type];
    return KNAME[p];
}

/* routes_pop.c: knob K (0 A .. 7 H) of our page: its destination (F2_DEST + kind), 0 none (the track's values, the
 * empty places, and B on 4/4: its push is SER / PAR) */
u32 f2_route_dest(u32 k, const char **name)
{
    int type = ui_type();
    if (!f2_up || k >= 8u || (f2_up == 4 && k == 1u))
        return 0;
    int p = place_of((int)k, type);
    if (p <= K_TYPE || p >= N_K)
        return 0;
    *name = kind_name(p, type);
    return F2_DEST + (u32)p;
}

static int def_of(const u8 *v, int p)           /* place P's default (the type's for RES and G) */
{
    int type = f2_type_of(v);
    static const u8 DEF_K[N_K] = {0, 0, 0, 0, 127, 0, 64, 127, 0, 64, 0, 64, 0};
    return p == K_G ? f2_g_def[type] : p == K_RES ? f2_res_def[type] : p == P_WDTH ? 127 : p < N_K && p >= 0 ? DEF_K[p]
           : 0;
}

static u8 *track_byte(u8 *v, int p)             /* a track value's byte */
{
    return v + (p == P_BASE ? V_BASE : p == P_WDTH ? V_WDTH : p == P_BWRT ? V_BWRT : V_RSET);
}

/* routes_pop.c, FUNC + long push on our page: knob K back to its default */
void f2_knob_reset(int k)
{
    u32 s = f2_ui_sound();
    u8 v[V_N];
    if (!s)
        return;
    f2_get(s, v);
    int p = place_of(k, f2_type_of(v));
    if (p == P_NONE || p == K_TYPE)
        return;
    if (p >= P_BASE)
        *track_byte(v, p) = (u8)def_of(v, p);
    else
        f2_set_knob(v, p, def_of(v, p));
    f2_put(s, v);
    smp_overlay_dirty = 1;
}

/* place P (knob K) of TYPE's stock record (its knob, label and, 2026-12-10, its FUNC + turn kind); 0 FILTER 2's own */
static u32 place_rec(int k, int p, int type)
{
    u32 id = f2_up == 3 && p == K_DEL ? REC_DEL : REC[f2_up - 3][k & 7];
    if (f2_up == 3 && (p == K_FREQ || p == K_RES || p == K_G))
        id = p == K_FREQ ? f2_rec_freq[type] : p == K_RES ? f2_rec_res[type] : f2_rec_g[type];
    return id;
}

static void turn_p(u32 s, u8 *v, int k, int p, u32 fid, int d);

static void turn(int k, int d)
{
    u32 s = f2_ui_sound();
    u8 v[V_N];
    if (!s || !d)
        return;
    f2_get(s, v);
    int p = place_of(k, f2_type_of(v));
    if (p == P_NONE)
        return;
    /* (2026-12-10, the User: "i want our pages to work as stock!") FUNC held: the jump of the place's stock record, as
     * stock's FLTR pages (notch.c kn_func_rec; FUNC + A is DEL, which turns as ever, as stock's); FILTER 2's own (MIX,
     * DRIV) as our plain controls (knob.h KN_REC_MID) */
    u32 fid = place_rec(k, p, f2_type_of(v));
    turn_p(s, v, k, p, fid ? fid : KN_REC_MID, d);
}

/* (2026-12-20, the User: "serial parallel and mix could be B and C page 2, WHEN filter 2 is on") stock's FLTR 2/4 with
 * FILTER 2 on: B is ROUT (FILTER 2's PAR byte, V_PAR: a turn right PARALLEL, left SERIAL), C is MIX (its MIX knob, K_MIX,
 * the field's V_MIX byte, 0..127, its locks as on our pages). Stock's empty places there; FILTER 2 OFF: stock's */
static int stock2_on(void)
{
    return !f2_up && stock_sub() == 1 && f2_pages();
}

static void stock2_turn(int k, int d)
{
    u32 s = f2_ui_sound();
    u8 v[V_N];
    if (!s || !d)
        return;
    f2_get(s, v);
    stock2_touched = k;
    smp_overlay_dirty = 1;
    if (k == 1) {
        u8 x = d > 0;
        f2_turns++;
        if (v[V_PAR] != x) {
            v[V_PAR] = x;
            f2_put(s, v);
            f2_toggles++;
        }
        return;
    }
    turn_p(s, v, k, K_MIX, KN_REC_MID, d);
}

static void turn_p(u32 s, u8 *v, int k, int p, u32 fid, int d)
{
    f2_turns++;
    touched = k;
    smp_overlay_dirty = 1;
    if (p >= P_BASE) {                          /* the track's own: no lock (BASE WDTH 0..127; BW.RT RSET right ON) */
        u8 *b = track_byte(v, p);
        int top = p == P_BASE || p == P_WDTH ? 127 : 1, o = *b > top ? top : *b;
        int x = o + (top == 1 ? d : kn_units(d));
        x = x < 0 ? 0 : x > top ? top : x;
        x = kn_func_rec(fid, o, x, 0, top, def_of(v, p));
        if (x != o) {
            *b = (u8)x;
            f2_put(s, v);
        }
        return;
    }
    int top = f2_top(v, p), units = top <= 2 ? d : kn_units(d);
    u32 lk = sl_f2_held((u32)p);
    if (lk != 0x10000u) {                       /* a trig held: its lock, from the knob's value */
        int o = lk != 0xFFFFu ? (int)(lk > (u32)top ? (u32)top : lk) : f2_knob(v, p), x = o + units;
        x = x < 0 ? 0 : x > top ? top : x;
        x = kn_func_rec(fid, o, x, 0, top, def_of(v, p));
        if (p == K_ENV)
            x = kn_value(KN_KEY_POP | 0x4000u | KN_KEY_LOCK | (u32)p, o, x, 64);
        if (x != o || lk == 0xFFFFu)
            sl_f2_set((u32)p, (u32)x);
        return;
    }
    int o = f2_knob(v, p), x = o + units;
    x = x < 0 ? 0 : x > top ? top : x;
    x = kn_func_rec(fid, o, x, 0, top, def_of(v, p));
    if (p == K_ENV)
        x = kn_value(KN_KEY_POP | 0x4000u | (u32)p, o, x, 64);
    if (x == o)
        return;
    f2_set_knob(v, p, x);
    f2_put(s, v);
}

static int leaves(u32 code)                     /* a key that closes our page (it does what it does) */
{
    return !(code == K_FUNC || (code >= 10u && code <= 15u) || (code >= 25u && code <= 48u));
}

static int page_keys(u32 code, int press, int repeat)    /* [FLTR] and the arrows -> 1 eaten, 0 on, -1 not these */
{
    if (code == K_FLTR && press && !repeat) {
        if (KEY_HELD(K_FUNC)) {                 /* FUNC + [FLTR]: stock's; ours closes */
            if (f2_up)
                close();
            return 0;
        }
        if (f2_up == 3) {                       /* (the tap ovw.c played) 3/4 -> 4/4 */
            show(4);
            return 1;
        }
        if (f2_up) {                            /* 4/4: on to stock, 2/2 -> 1/2 */
            close();
            return 0;
        }
        if (stock_sub() == 1 && f2_pages()) {   /* stock's FLTR 2/2: ours, 3/4 (FILTER 2 OFF: stock's, 2/2 -> 1/2) */
            show(3);
            return 1;
        }
        return 0;
    }
    if (press && (code == K_UP || code == K_DOWN) && !KEY_HELD(K_FUNC) && !KEY_HELD(K_FLTR)) {
        if (f2_up) {
            if (code == K_UP && f2_up == 4)
                show(3);
            else if (code == K_UP)
                close();                        /* FLTR 2/4: stock's, under ours all along */
            else if (f2_up == 3)
                show(4);                        /* (DOWN on 4/4: nothing, the end) */
            return 1;
        }
        if (code == K_DOWN && stock_sub() == 1 && f2_pages()) {
            show(3);
            return 1;
        }
        return 0;
    }
    return -1;
}

/* rec.c smp_ui_pop, beside ins_pop: 1 when the item is ours (then dropped; a press's release with it) */
int f2_pop(u8 *it)
{
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int press = (flags & F_PRESS) && !(flags & F_RELEASE), repeat = (flags & F_REPEAT) != 0;
    if (it[0] == IT_KEY) {
        int r = page_keys(code, press, repeat);
        if (r >= 0)
            return r;
    }
    if (stock2_on()) {                          /* stock's FLTR 2/4, FILTER 2 on: B ROUT, C MIX are ours */
        if (it[0] == IT_KNOB && (code == 2u || code == 3u)) {
            stock2_turn((int)code - 1, (s8)it[8]);
            return 1;
        }
        if (it[0] == IT_KEY && (code == K_ENC_A + 1u || code == K_ENC_A + 2u)) {
            if (code == K_ENC_A + 2u && press && !repeat && sl_f2_held(K_MIX) != 0x10000u) {
                sl_f2_set(K_MIX, 0xFFFFu);      /* a trig held + C pushed: MIX's lock cleared, as stock's */
                smp_overlay_dirty = 1;
            }
            return 1;
        }
    }
    if (!f2_up)
        return 0;
    if (it[0] == IT_KEY && code >= K_ENC_A && code <= K_ENC_H) {
        int k = (int)(code - K_ENC_A), p = place_of(k, ui_type());
        if (press && !repeat && p > K_TYPE && p < N_K && sl_f2_held((u32)p) != 0x10000u) {
            sl_f2_set((u32)p, 0xFFFFu);         /* a trig held + a push: that knob's lock cleared, as stock's */
            smp_overlay_dirty = 1;
        }
        return 1;                               /* (stock's page under ours does not switch to its values) */
    }
    if (it[0] == IT_KEY && press && !repeat) {
        if (code == K_NO) {
            close();
            return 1;
        }
        if (leaves(code))
            close();
        return 0;
    }
    if (it[0] == IT_KNOB && code >= 1u && code <= 8u) {
        turn((int)code - 1, (s8)it[8]);
        return 1;
    }
    return 0;
}

/* -- drawing ------------------------------------------------------------------------------------------------------ */

static void fill(void *c, int x0, int y0, int x1, int y1, int on)
{
    extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
    cv_fill(c, x0, y0, x1, y1, on);
}

static const char *number(int x)                /* our own dials' value text */
{
    static char b[8] F2D;
    int n = 0;
    if (x >= 100)
        b[n++] = (char)('0' + x / 100);
    if (x >= 10)
        b[n++] = (char)('0' + x / 10 % 10);
    b[n++] = (char)('0' + x % 10);
    b[n] = 0;
    return b;
}

static void value_label(void *c, int k, const char *text)    /* the label's place: the value as it turns */
{
    fill(c, wg_x(k), wg_y(k), wg_x(k) + 23, wg_y(k) + 6, 0);
    wg_label(c, k, text);
}

/* the values the page shows: the sound's, a held trig's locks over them (LOCKED bit k) */
static void shown(u8 *v, u32 *locked)
{
    f2_get(f2_ui_sound(), v);
    *locked = 0;
    for (int p = K_G; p < N_K; p++) {
        u32 lk = sl_f2_held((u32)p);
        if (lk <= 127u) {
            int top = f2_top(v, p);
            f2_set_knob(v, p, (int)(lk > (u32)top ? (u32)top : lk));
            *locked |= 1u << p;
        }
    }
}

static s32 rec_value(const u8 *v, int p)        /* place P's value in record units */
{
    if (p == K_FREQ)
        return (s32)((u32)v[V_FHI] << 8 | v[V_FLO]) > 0x7F00 ? 0x7F00 : (s32)((u32)v[V_FHI] << 8 | v[V_FLO]);
    if (p >= P_BASE)
        return (s32)(p == P_BASE || p == P_WDTH ? (v[p == P_BASE ? V_BASE : V_WDTH] & 0x7F) : v[p == P_BWRT ? V_BWRT
                                                                                                       : V_RSET] != 0)
               << 8;
    return (s32)f2_knob(v, p) << 8;
}

/* stock's knob flag (the walks' last but one argument): 0 for 1/2's TYPE-like records and ENV, 2/2's DEL RSET KEY.T
 * BW.RT (read, 0x4006ed90.. and 0x4006e944..) */
static u32 flag_of(u32 id)
{
    if (f2_up == 3)
        return !(id == 38u || id == 43u || id == 59u || id == 49u);
    return id == 52u || id == 53u;
}

static void curve(u32 page, void *c, const u8 *v, int type)    /* E + F's response curve, as stock's 0x4006ECA8 */
{
    s32 f = rec_value(v, K_FREQ), r = rec_value(v, K_RES);
    int g = f2_knob(v, K_G), cf = type >= 1 && type < T_ANALOG ? type - 1 : 0;   /* (ANALOG, OFF: Multi-Mode's) */
    if (cf == 0)
        CURVE_MM(page, c, 0, 1, f, r, g);
    else if (cf == 1)
        CURVE_LP(page, c, 0, 1, f, r, 0);
    else if (cf == 2)
        CURVE_LP(page, c, 0, 1, f, r, g % 31 + 2);
    else if (cf == 4)
        CURVE_LP(page, c, 0, 1, f, r, g > 1 ? -1 : g > 0 ? 1 : 0);
    else
        CURVE_COMB(page, c, 0, 1, f, r, g, cf == 3 ? -1 : 1);
}

/* (2026-12-10, the User: the two-column list "everywhere there is a list of items") an ANALOG FILTER 2's MODE list
 * popup moved D entries: FILTER 2's own byte (ARG: k << 8 | page.c's list), the middle of the entry's band */
static void list_move(int d, int arg)
{
    u32 s = f2_ui_sound();
    u8 v[V_N];
    if (!s)
        return;
    f2_get(s, v);
    int p = place_of(arg >> 8, f2_type_of(v));
    if (p < 0 || p >= N_K)
        return;
    int x = wr_flt_mode_step(arg, rec_value(v, p), d) >> 8, top = f2_top(v, p);
    f2_set_knob(v, p, x > top ? top : x);
    f2_put(s, v);
    smp_overlay_dirty = 1;
}

static void place_draw(u32 page, void *c, knob_fn knob, const u8 *v, u32 locked, int k, int type)
{
    int p = place_of(k, type), x = wg_x(k), y = wg_y(k), show_v = smp_values_held() || k == touched;
    if (p == P_NONE) {                          /* stock's empty place */
        WG_BLIT(c, (const void *)EMPTY, x + 1, y + 7, 0);
        return;
    }
    u32 id = place_rec(k, p, type);
    int lk = p >= 0 && p < N_K && (locked >> p & 1u);
    if (!id) {                                  /* FILTER 2's own: DRIV (MIX: stock's FLTR 2/4, stock2_draw) */
        int x7 = f2_knob(v, p);
        wg_knob(c, k, x7);
        wg_label(c, k, show_v ? number(x7) : KNAME[p]);
        if (lk)
            LOCK_FILL(c, x - 3, y + 6, x + 21, y + 24, -1);
        return;
    }
    s32 val = rec_value(v, p);
    knob(page, c, x, y, id, val, ANIM(page + 148u, (u32)k), (u32)lk, (u32)lk, flag_of(id), 0);
    if (type >= T_ANALOG && id == 38u) {        /* MODE: the mode's name, as filter 1's ANALOG
                                                 * page, and its list popup */
        int a = wr_flt_mode(c, x, y, id, val, type);
        if (a >= 0)
            wpop_offer_mv(k, *(const char **)(REC_BASE + 60u * id + 0x30u), a >> 8 & 15, a >> 12, wr_flt_mode_name, 0,
                          k << 8 | (a & 0xFF), list_move);
    }
    if (show_v) {
        char b[12];
        b[0] = 0;
        RECORD_FMT_AT(id)(val, b);              /* the record's own text (an ANALOG type's: page.c's) */
        b[7] = 0;
        value_label(c, k, b);
    }
}

/* page.c wr_screen, after stock's FLTR page, while ours is up: stock's title bar and left panel kept */
void f2_draw(void *c)
{
    u32 page = fltr_view(), locked;
    u8 v[V_N];
    fill(c, 18, 0, 127, 53, 0);
    if (!page || (f2_up != 3 && f2_up != 4))
        return;
    shown(v, &locked);
    int type = f2_type_of(v);
    knob_fn knob = (knob_fn)(*(const u32 *const *)page)[180 / 4];
    f2_draws++;
    wr_flt_as(type >= T_ANALOG ? type : -1);    /* the records' names and texts: the ANALOG type's, else stock's */
    f2_drawing = 1;
    for (int k = 0; k < 8; k++)
        place_draw(page, c, knob, v, locked, k, type);
    f2_drawing = 0;
    if (f2_up == 3) {                           /* the envelope, as filter 1's stock drawing (ANALOG too) */
        SHAPE_FENV(page, c, 0, 0, rec_value(v, K_DEL), rec_value(v, K_ATK), rec_value(v, K_DEC), rec_value(v, K_SUS),
                   rec_value(v, K_REL));
        curve(page, c, v, type);
    } else {
        BAND(page, c, 0, 1, rec_value(v, P_BASE), rec_value(v, P_WDTH));
    }
    wr_flt_as(-2);                              /* filter 1's names back */
    PAGE_DOTS(0, c, 4, f2_up == 4 ? 3 : 2, 7);
}

/* page.c wr_screen, after stock's page when nothing of ours covers it: on stock's FLTR page, four dots and its title
 * "(n/2)" renamed "(n/4)" (once a title: stock's message line through ins_say, as AMP's).
 * 2026-12-01 (the User: "FILTER page: the page dots on the right are broken, two lit at once"): stock has drawn its own
 * two dots there (centred: rows 33 and 40 from the top, its page's filled), and our four (rows 26, 33, 40, 47) went over
 * them without a clear, so stock's filled one stayed beside ours (measured in the emulator: FLTR 1/4 lit rows 26 and 33,
 * 2/4 rows 33 and 40). The dots' column (x 124..127, under the title bar; nothing else of the page reaches it) is
 * cleared first, as f2_draw's own page clears it */
static void stock2_draw(void *c)                /* stock's FLTR 2/4, FILTER 2 on: B ROUT, C MIX over its empty places */
{
    u8 v[V_N];
    u32 locked;
    shown(v, &locked);
    int show_v = smp_values_held();
    for (int k = 1; k <= 2; k++) {
        int x = wg_x(k), y = wg_y(k), sv = show_v || k == stock2_touched;
        fill(c, x - 2, y, x + 24, y + 26, 0);
        if (k == 1) {                           /* the choice in its box (4 characters: SERIAL / PARALLEL do not fit
                                                 * the box nor the label's place, measured 2026-12-20: "PARALLE" ran
                                                 * into A's label) */
            wg_choice(c, k, v[V_PAR] ? "PAR" : "SER");
            wg_label(c, k, "ROUT");
        } else {
            int m = f2_knob(v, K_MIX);
            wg_knob(c, k, m);
            wg_label(c, k, sv ? number(m) : "MIX");
            if (locked >> K_MIX & 1u)
                LOCK_FILL(c, x - 3, y + 6, x + 21, y + 24, -1);
        }
    }
}

void f2_dots(void *c)
{
    int sub = stock_sub();
    if (sub < 0 || f2_up || !f2_pages())        /* FILTER 2 OFF: stock's two dots and "(n/2)" as they are */
        return;
    if (sub == 1)
        stock2_draw(c);
    fill(c, 124, 0, 127, 53, 0);
    PAGE_DOTS(0, c, 4, sub, 7);
    const char *t = ins_title_now();
    if (!t)
        return;
    int n = 0;
    while (t[n] && n < 30)
        n++;
    if (n >= 5 && t[n - 1] == ')' && t[n - 2] == '2' && t[n - 3] == '/' && t[n - 5] == '(' && (u32)t != title_from) {
        static char name[24] F2D;
        title_name(name, t, sub + 1);
        for (n = 0; n < 15 && name[n] && !(name[n] == ' ' && name[n + 1] == '('); n++)
            sname[n] = name[n];
        sname[n] = 0;
        ins_say(name, 1);
        title_from = (u32)ins_title_now();
    }
}
