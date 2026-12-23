/* FX 1/3's swaps (2026-11-28, the User): on stock's track FX page (FX 1/3), BR (A, bit reduction), OVER (B, overdrive)
 * and SRR (C, sample-rate reduction) each pick stock's effect or one of our cheap voice inserts.
 *
 *   - A long push (FXS_LONG, 0.5 s) on A, B or C with nothing else opens the list (2026-11-29: INSERT SEL's grid, msel.c
 *     msel_swap_list, "BR > TRACK t"): the stock effect first, then DIST FILT FLNG FOLD FUZZ GATR HARM RECT RING SUB TAPE
 *     (2026-12-12: RECT FLNG FILT added; FILT picked sets the stock knob to 64, its dry: filt_dry). That knob's
 *     turns and LEVEL/DATA's (2026-11-30: stock's SETTINGS rate, knob.h kn_list_rows) and UP / DOWN move it (LEFT /
 *     RIGHT a column), YES or the knob's push picks; [FX]
 *     closes it and stays (fxs_fx_key), NO leaves it as it was; another knob or key closes it as
 *     NO and does what it does; a [TRIG] key and FUNC go on. A short push is the routes popup's, as ever (its pending
 *     plain push is cancelled once ours opens: routes_pop.c mxp_cancel_plain); FUNC + push and turning stay stock's.
 *   - The pick is the sound's wishes record field WT_FX1 (3 bytes, A B C: 0 stock, else the insert's type number);
 *     no field: all stock (an old sound, a preset). All stock removes the field, so a stock sound stays byte for byte.
 *   - Stock's effect is held neutral: the knob stays stock's parameter (the sound, its p-locks, its LFO and matrix
 *     routes, PERFORM, all stock's), and in the frame (fxs_frame, link.c smp_mod_apply, after stock's modulation and
 *     PERFORM) each voice playing a track with a swap has that cell (records 301 BR slot 95, 304 OVER 98, 302 SRR 96)
 *     read into fxs_vcell, then set to 0 (stock's "off", each record's default), so stock's DSP code gets 0.
 *   - Our effect runs in its own insert slot, the DSP's record 4 t + 1 + k (A, B, C after INSERT 1; ins.c swap_words), per
 *     voice before the filter (stock's place). Its amount knob (K1: FUZZ DRIV, TAPE DRIV, FOLD AMNT, HARM AMNT, DIST
 *     DRIV, RING FREQ, GATR DPTH, SUB LEV, RECT RECT, FLNG DPTH, FILT FILT) is the stock cell's value as the track's last
 *     voice heard it (matrix.c mx_ins_group -> ins_swamt); its other knobs as ins.c swap_knob, MIX 127 (0 at amount 0;
 *     FILT 127 always), TAPE's PGAIN 0 dB.
 *   - The label: the record's short label, long name and value text follow the active track's pick (as fxp.c's chorus
 *     JUNO); stock's own pointers as constants, never saved at run time.
 *   - VOICE BUDGET: load.c adds each swap picked (fxs_pick) as an insert of its type.
 *   - An old project's INSERT 2 (gone 2026-11-28): fxs_migrate, from ins.c ins_loaded.
 * docs/design/effects/inserts.md "FX 1/3's swaps". */
#include "../wishes/wish.h"
#include "fxs_icons.h"
#include "../knobs/knob.h"

typedef signed char s8;

#define KIT        (*(volatile u32 *)0x800052A0u)
#define SOUND(t)   (KIT + 52u + 1163u * (u32)(t))
#define UI_TRACK   (*(volatile u8 *)0x42432A6Cu)
#define FRAMES_NOW (*(volatile u32 *)0x4058F8D4u)          /* 1,500 a second */
#define VOICE_SOUND(b) (*(volatile u32 *)(0x800052A8u + 4u * (u32)(b)))
#define MIRROR_CELL(b, s) ((volatile u16 *)(0x800068E4u + 34u + 202u * (u32)(b) + 2u * (u32)(s)))
#define REC_AT(id)    (REC_BASE + 60u * (id))
#define REC_LONG(id)  (*(const char **)(REC_AT(id) + 0x28u))
#define REC_SHORT(id) (*(const char **)(REC_AT(id) + 0x30u))
#define REC_FMT(id)   (*(void **)(REC_AT(id) + 0x34u))
#define PLAIN_FMT     0x400E3030u                          /* stock's plain 0..127 value text */

#define IT_KEY     0
#define IT_KNOB    1
#define F_PRESS    0x01u
#define F_REPEAT   0x08u
#define F_RELEASE  0x10u
#define K_YES      10
#define K_UP       11
#define K_NO       12
#define K_LEFT     13
#define K_DOWN     14
#define K_RIGHT    15
#define K_FUNC     17
#define K_TRIG1    25
#define K_PUSH0    41                                      /* encoder A's push .. H's 48 */
#define FXS_N      3                                       /* A BR, B OVER, C SRR */
#define FXS_LONG   750u                                    /* 0.5 s of FRAMES */
#define ROWS       12                                      /* (2026-12-12) stock + 11: INSERT SEL's 2 x 6 grid */
#define LIST_COL   6                                       /* LEFT / RIGHT: a column of INSERT SEL's grid (msel.c ROWS) */
#define TYPES      17                                      /* ins.c TYPES */
#define T_FILT     16                                      /* (2026-12-12) FILT: its stock knob set to 64 at the pick */

const u8 fxs_cell[FXS_N] = {95, 98, 96};                   /* the voice-row slots of records 301, 304, 302 */
static const u16 rid_of[FXS_N] = {301, 304, 302};
static const char *const stock_short[FXS_N] = {"BR", "OVER", "SRR"};
/* stock 1.12's own: long name, short label, value text of records 301, 304, 302 (read from section 3) */
static const u32 stock_ptr[FXS_N][3] = {{0x4021C59Fu, 0x4021C5ADu, 0x400E3B54u},
                                        {0x40210BFFu, 0x40220F57u, 0x400E3030u},
                                        {0x4021C5B0u, 0x4021C5C2u, 0x400E3030u}};
/* the rows: 0 stock, then the voice inserts by their type number (dnfw.inserts.design) */
/* (2026-11-29, the User: INSERT SEL's list) stock, then A-Z as INSERT SEL lists them: DIST FILT FLNG FOLD FUZZ GATR HARM RECT
 * RING SUB TAPE (2026-12-12: RECT 14, FLNG 15, FILT 16 added, fx-ports-plan.md); the icons' order (dnfw.fxswap.icons ORDER)
 * is by type (icon_row), not by this row */
static const signed char row_type[ROWS] = {0, 10, 16, 15, 3, 1, 11, 6, 14, 12, 9, 2};
static const char *const tname[TYPES] = {"", "FUZZ", "TAPE", "FOLD", "", "", "HARM", "", "", "SUB", "DIST", "GATR",
                                         "RING", "", "", "", ""};
static const char *const tlong[TYPES] = {"", "Fuzz Drive", "Tape Drive", "Fold Amount", "", "", "Harm Amount", "", "",
                                         "Sub Level", "Dist Drive", "Gater Depth", "Ring Freq", "", "", "", ""};
/* (2.0 stage 3 item 3) an insert genie (RECT; item 6 FLNG, FILT) has no names here: its lamp's description's name for both ("?" without a
 * lamp), and the list offers it only with that description, or while it is the knob's pick (kept, sent as OFF: ins.c) */
extern int ins_genie(int y);
extern const u8 *ins_gdesc(int y);
extern const char *ins_gname(int y);
extern int ins_gfull(int y);
/* (stage 4, presence only) a genie with its lamp keeps the base's names unless its description carries its data */
static const char *short_of(int y)
{
    return ins_gfull(y) || (ins_genie(y) && !ins_gdesc(y)) ? ins_gname(y) : tname[y];
}
static const char *long_of(int y)
{
    return ins_gfull(y) || (ins_genie(y) && !ins_gdesc(y)) ? ins_gname(y) : tlong[y];
}
static signed char rows_now[ROWS] __attribute__((section(".data")));
static int rows_n __attribute__((section(".data"))) = 0;
static void rows_build(int held)                /* row_type without a genie that has no description, but HELD */
{
    rows_n = 0;
    for (int r = 0; r < ROWS; r++) {
        int y = row_type[r];
        if (!ins_genie(y) || ins_gdesc(y) || y == held)
            rows_now[rows_n++] = (signed char)y;
    }
}

extern u8 ins_sel[16][2];                                  /* csrc/inserts/ins.c: the user's types */
extern int ins_fx_page(void), ins_visible(void);
extern int mxp_visible(void);
extern void mxp_cancel_plain(void);
extern void msel_swap_list(void *c, const char *label, int track, const signed char *rows, int n, int at, int mine,
                           const char *stock_name);
extern int smp_overlay_dirty;
extern int smp_func_held;
extern int smp_fb_open, smp_lst_open;
extern int msel_visible(void);
extern u32 smp_held_lo, smp_held_hi;

u8 fxs_pick[16][FXS_N] __attribute__((section(".data")));  /* each track's picks (the field, read by fxs_poll) */
u16 fxs_and[17][4] __attribute__((section(".data"), aligned(4)));   /* the frame's masks: 0 a swapped cell, else all */
u16 fxs_vcell[16][4] __attribute__((section(".data"), aligned(4))); /* each voice's cells before the frame zeroed them */
int fxs_open __attribute__((section(".data"))) = 0;        /* the list up: 1..3 (A..C) */
int fxs_at __attribute__((section(".data"))) = 0;          /* its lit row */
u32 fxs_opens __attribute__((section(".data"))) = 0, fxs_picks __attribute__((section(".data"))) = 0;   /* the checks */
u32 fxs_frames __attribute__((section(".data"))) = 0;
u32 fxs_fxcloses __attribute__((section(".data"))) = 0;   /* the checks: lists closed by [FX] (fxs_fx_key) */
u32 fxs_knobs __attribute__((section(".data"))) = 0, fxs_kseen __attribute__((section(".data"))) = 0;
static int inited __attribute__((section(".data"))) = 0;
static int op_track __attribute__((section(".data"))) = 0;
static int pend_k __attribute__((section(".data"))) = 0;   /* a plain push of A..C held on FX 1/3: 1..3 */
static u32 pend_at __attribute__((section(".data"))) = 0;
static int pend_turn __attribute__((section(".data"))) = 0; /* the pushed knob's counts while it is held */
/* the checks (the DN2): pushes held, and why a held push gave no list: 0 let go early, 1 a knob turned, 2 another key
 * pressed, 3 the tracker lost the push, 4 the page left or FUNC, 5 another key held at the push */
u32 fxs_pends __attribute__((section(".data"))) = 0;
u32 fxs_cancels[6] __attribute__((section(".data")));
u32 fxs_pknobs __attribute__((section(".data"))) = 0;    /* knob items seen while a push is held: count, last code/turn */
u32 fxs_pkseen __attribute__((section(".data"))) = 0;
static void pend_cancel(int why)
{
    pend_k = 0;
    fxs_cancels[why]++;
}
static u32 eat[2] __attribute__((section(".data")));       /* keys the list took: their repeats and release (bit by code) */
static int eaten(u32 c) { return c < 64u && (eat[c >> 5] >> (c & 31u) & 1u); }
static void eat_set(u32 c, int on)
{
    if (c < 64u)
        eat[c >> 5] = on ? eat[c >> 5] | 1u << (c & 31u) : eat[c >> 5] & ~(1u << (c & 31u));
}
static int rel_k __attribute__((section(".data"))) = 0;    /* the opening push's release, still to come: passed on */
static u32 seen_kit __attribute__((section(".data"))) = 0, seen_ed __attribute__((section(".data"))) = 0xFFFFFFFFu;
static int lbl_state[FXS_N] __attribute__((section(".data"))) = {-1, -1, -1};   /* the label shown: -1 stock's */

static void init(void)
{
    if (inited)
        return;
    for (int t = 0; t < 17; t++)
        for (int k = 0; k < 4; k++)
            fxs_and[t][k] = 0xFFFFu;
    inited = 1;
}

/* track T's picks into P (no field, or a kit not there: all stock) */
static void read_picks(int t, u8 *p)
{
    u8 v[FXS_N];
    int n = KIT ? wish_get(SOUND(t), WT_FX1, v, FXS_N) : -1;
    for (int k = 0; k < FXS_N; k++) {
        u8 y = n == FXS_N ? v[k] : 0;
        int ok = 0;
        for (int r = 1; r < ROWS; r++)
            ok |= row_type[r] == y;
        p[k] = ok ? y : 0;                      /* a type this build does not offer: stock */
    }
}

/* sound S's pick for knob K (0..2) set to TYPE (0 stock) -> 0, or < 0 */
int fxs_set(u32 s, int k, int type)
{
    u8 v[FXS_N] = {0, 0, 0};
    if (wish_get(s, WT_FX1, v, FXS_N) != FXS_N)
        v[0] = v[1] = v[2] = 0;
    v[k] = (u8)type;
    return wish_put(s, WT_FX1, v, v[0] | v[1] | v[2] ? (u32)FXS_N : 0u);
}

/* -> track T's pick for knob K, as the frame and the slots have it */
int fxs_get(int t, int k)
{
    return t >= 0 && t < 16 && k >= 0 && k < FXS_N ? fxs_pick[t][k] : 0;
}

/* the frame's masks: a picked knob's cell held at 0 */
static void assign(int t)
{
    for (int k = 0; k < FXS_N; k++)
        fxs_and[t][k] = fxs_pick[t][k] ? 0u : 0xFFFFu;
}

/* (2026-11-29, fx-cost) any track with a swap: fxs_frame works only then (0.73 % of the CPU on the DN2 with none) */
int fxs_any __attribute__((section(".data"))) = 0;

/* (2026-11-28) an old project's INSERT 2 of voice type Y (ins.c ins_loaded): into the first of A, B, C of track T's sound
 * whose pick is stock and whose stock value is 0, as that pick with the stock value K1 (INSERT 2's amount knob) -> 1, or
 * 0 when none is free (dropped). The sound's word for record 301 / 304 / 302 is the value << 8 (load.c WORD) */
int fxs_migrate(int t, int y, int k1)
{
    if (!KIT || t < 0 || t > 15)
        return 0;
    u8 v[FXS_N] = {0, 0, 0};
    if (wish_get(SOUND(t), WT_FX1, v, FXS_N) != FXS_N)
        v[0] = v[1] = v[2] = 0;
    for (int k = 0; k < FXS_N; k++) {
        volatile u16 *w = (volatile u16 *)(SOUND(t) + 0x14u + 2u * fxs_cell[k]);
        if (v[k] || (*w >> 8))
            continue;
        if (fxs_set(SOUND(t), k, y) < 0)
            return 0;
        *w = (u16)((k1 & 0x7F) << 8);
        return 1;
    }
    return 0;
}

/* the labels of the active track: stock's, or the pick's */
static void labels(void)
{
    int t = UI_TRACK & 15;
    for (int k = 0; k < FXS_N; k++) {
        int y = fxs_pick[t][k], want = y ? y : -1;
        if (want == lbl_state[k])
            continue;
        u32 id = rid_of[k];
        if (!y) {
            REC_LONG(id) = (const char *)stock_ptr[k][0];
            REC_SHORT(id) = (const char *)stock_ptr[k][1];
            REC_FMT(id) = (void *)stock_ptr[k][2];
        } else {
            REC_LONG(id) = long_of(y);
            REC_SHORT(id) = short_of(y);
            REC_FMT(id) = (void *)PLAIN_FMT;
        }
        lbl_state[k] = want;
        smp_overlay_dirty = 1;                  /* the page drawn again */
    }
}

static void show(void)
{
    smp_overlay_dirty = 1;                      /* (2026-11-29) the list is drawn by fxs_draw: the page again */
}

static int on_page(void)
{
    return ins_fx_page() && !ins_visible() && !mxp_visible() && !msel_visible() && !smp_fb_open && !smp_lst_open;
}

static void open_list(int k)
{
    int t = UI_TRACK & 15;
    op_track = t;
    fxs_open = k;
    fxs_at = 0;
    kn_list_open();
    rows_build(fxs_pick[t][k - 1]);
    for (int r = 0; r < rows_n; r++)
        if (rows_now[r] == fxs_pick[t][k - 1])
            fxs_at = r;
    mxp_cancel_plain();                         /* the routes popup does not open at this push's release */
    rel_k = k;
    pend_k = 0;
    fxs_opens++;
    show();
}

/* (2026-12-12, fx-ports, the User) FILT's knob is 64 for the dry (below a low-pass closing, above a high-pass opening), but
 * the stock knob under a swap keeps stock's value, BR / OVER / SRR usually 0: a low-pass fully closed. FILT picked sets
 * that knob to 64 through stock's own knob path (the UI's owner, the parameter's set on the track, setValue(set, id,
 * value << 8, track, rec 0, midi 0, announce 1): as csrc/sampler/rec.c buf_turn and csrc/para/vmenu.c turn a record; undo,
 * the kit and the frame all see it) */
#define UI_OWNER  ((u32 (*)(void))0x4018AC5Au)
#define PARAM_SET ((u32 (*)(u32, u32, u32))0x40041A40u)
#define SET_VALUE ((u32 (*)(u32, u32, u32, u32, u32, u32, u32))0x40037326u)
#define FILT_DRY  64u
u32 fxs_filt_sets __attribute__((section(".data"))) = 0;   /* the checks: FILT picks that set the stock knob */
static void filt_dry(int t, int k)
{
    u32 owner = UI_OWNER();
    u32 ps = owner ? PARAM_SET(owner, rid_of[k], (u32)t) : 0;
    if (!ps)
        return;
    SET_VALUE(ps, rid_of[k], FILT_DRY << 8, (u32)t, 0, 0, 1);
    fxs_filt_sets++;
}

static void close_list(int pick)
{
    if (pick && KIT) {
        int t = op_track, k = fxs_open - 1;
        int y = fxs_at >= 0 && fxs_at < rows_n ? rows_now[fxs_at] : 0;
        if (y != fxs_pick[t][k]) {
            fxs_set(SOUND(t), k, y);
            if (y == T_FILT)
                filt_dry(t, k);
            fxs_picks++;
        }
    }
    fxs_open = 0;
    smp_overlay_dirty = 1;
}

/* 90 WISHES EDIT (csrc/livectl/wedit.c): the list's pick for track T, knob K (0..2), type Y (0 stock), as close_list makes
 * it (FILT: the stock knob to 64) -> the reason (routes.h MXE_*: 0 done, 2 a type the list does not offer now, 9 / 10 /
 * 11 wish_put's). The list's own track (fxs_list_track) is refused by the caller first */
u32 fxs_host_pick(u32 t, u32 k, u32 y)
{
    if (!KIT || t > 15u || k >= (u32)FXS_N || y >= (u32)TYPES)
        return 2u;
    u8 now[FXS_N];
    read_picks((int)t, now);
    int ok = y == 0u;                           /* rows_build's offer, without touching the list's own rows */
    for (int r = 1; r < ROWS; r++)
        ok |= (u32)row_type[r] == y && (!ins_genie((int)y) || ins_gdesc((int)y) || y == now[k]);
    if (!ok)
        return 2u;
    if (now[k] == y)
        return 0u;
    int r = fxs_set(SOUND(t), (int)k, (int)y);
    if (r < 0)
        return r == -2 ? 9u : r == -3 ? 10u : 11u;
    if (y == T_FILT)
        filt_dry((int)t, (int)k);
    fxs_picks++;
    smp_overlay_dirty = 1;
    return 0u;
}

/* the swap list's track while it is up, else 0xFF (wedit.c: no host pick under it) */
u32 fxs_list_track(void)
{
    return fxs_open ? (u32)op_track & 15u : 0xFFu;
}

/* (2026-11-29, fx-cost, the User: "far too sensitive, hard to stop on one FX"; 2026-11-30, the User: "the same speed as is
 * used by the main setting stock menu (setting button) when turning level/data encoder") the list's knob and
 * LEVEL/DATA move it at stock's SETTINGS rate (knob.h kn_list_rows: 6 counts a row once the knob's rest is used, the
 * leftover dropped with each row). FXS_DIV stays the push's wobble: a pushed knob turned this many counts is stock's
 * push-and-turn, not a long push */
#define FXS_DIV     3
#define KNOB_LEVEL  9                                      /* LEVEL/DATA's knob item */
static void move(int d)
{
    int to = fxs_at + d;
    fxs_at = to < 0 ? 0 : to >= rows_n ? rows_n - 1 : to;
    show();
}

/* page.c wr_poll, every UI pass: the picks (again when the kit or a record moved), the slots, the labels, a long push */
void fxs_poll(void)
{
    init();
    u32 kit = KIT;
    if (kit != seen_kit || wish_edits != seen_ed) {
        seen_kit = kit;
        seen_ed = wish_edits;
        for (int t = 0; t < 16; t++)
            read_picks(t, fxs_pick[t]);
    }
    int any = 0;
    for (int t = 0; t < 16; t++) {
        assign(t);
        any |= fxs_pick[t][0] | fxs_pick[t][1] | fxs_pick[t][2];
    }
    fxs_any = any != 0;
    labels();
    if (fxs_open && ((UI_TRACK & 15) != op_track || !ins_fx_page() || ins_visible()))
        close_list(0);                          /* the page or the track went */
    if (pend_k) {
        int held = (int)(smp_held_hi >> (K_PUSH0 - 32 + pend_k - 1) & 1u);
        if (!held || !on_page() || smp_func_held)
            pend_cancel(!held ? 3 : 4);
        else if (FRAMES_NOW - pend_at >= FXS_LONG)
            open_list(pend_k);
    }
}

/* (2026-11-29, the User) inserts/ovw.c ovw_key, first, for a [FX] key item: with the list up its press closes it (no pick)
 * and stays on the page; the press, its repeats and its release are ours (stock's page change and the FX key's
 * overview never see them) -> 1 when the item is ours */
#define K_FX 5
int fxs_fx_key(u32 flags)
{
    int release = (flags & F_RELEASE) != 0, repeat = (flags & F_REPEAT) && !release;
    if (eaten(K_FX)) {
        if (release)
            eat_set(K_FX, 0);
        return 1;
    }
    if (!fxs_open || release || repeat || !(flags & F_PRESS))
        return 0;
    close_list(0);
    eat_set(K_FX, 1);
    fxs_fxcloses++;
    return 1;
}

/* (2026-11-29, the DN2: SYN and YES read "held" with no key down, and the list never opened) another key than SELF held:
 * a bit of rec.c's tracker that stock's own key state (KEY_HELD, jump.c) confirms; a stale bit counts for nothing */
#define KEY_HELD ((int (*)(u32))0x4011FAC4u)
static int others_held(u32 self)
{
    for (u32 c = 0; c < 64u; c++) {
        u32 w = c < 32u ? smp_held_lo : smp_held_hi;
        if (c != self && (w >> (c & 31u) & 1u) && KEY_HELD(c))
            return 1;
    }
    return 0;
}

/* rec.c smp_ui_pop, before the routes popup: -> 1 when the item is ours (dropped) */
int fxs_pop(const u8 *it)
{
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int release = (flags & F_RELEASE) != 0, repeat = (flags & F_REPEAT) && !release;
    int press = (flags & F_PRESS) && !release && !repeat;
    if (it[0] == IT_KEY && eaten(code)) {
        if (release)
            eat_set(code, 0);
        return 1;                               /* a key the list took: its repeats and release */
    }
    if (!fxs_open) {
        if (it[0] == IT_KEY && code >= K_PUSH0 && code < K_PUSH0 + FXS_N) {
            int k = (int)(code - K_PUSH0) + 1;
            if (press && !smp_func_held && on_page() && others_held(code))
                fxs_cancels[5]++;               /* (the checks) another key held at the push: stock's combination */
            else if (press && !smp_func_held && on_page()) {
                pend_k = k;                     /* a plain push: stock's and the routes popup's as ever; held */
                pend_at = FRAMES_NOW;           /* FXS_LONG, ours (fxs_poll) */
                pend_turn = 0;
                fxs_pends++;
            } else if (release && rel_k == k)
                rel_k = 0;
            if (release && pend_k == k)
                pend_cancel(0);
            return 0;
        }
        if (!pend_k)
            return 0;
        /* (2026-11-29, the User: "sometimes the long press does not bring up the fx selector") a knob pushed moves a
         * count or two by itself, and another key's release (FX let go just after A went down) is no new gesture: only
         * the pushed knob turned a row's worth (FXS_DIV counts: stock's push-and-turn), another knob turned, or another
         * key pressed cancels the list */
        if (it[0] == IT_KNOB) {
            fxs_pknobs++;
            fxs_pkseen = (u32)code << 8 | it[8];
            pend_turn += (s8)it[8];
            if (code != (u32)pend_k || pend_turn >= FXS_DIV || pend_turn <= -FXS_DIV)
                pend_cancel(1);
        } else if (it[0] == IT_KEY && press)
            pend_cancel(2);
        return 0;
    }
    if (it[0] == IT_KNOB) {
        fxs_knobs++;                            /* (the checks: a knob item while the list is up, its code and turn) */
        fxs_kseen = (u32)code << 8 | it[8];
        if (code == (u32)fxs_open || code == KNOB_LEVEL) {   /* its knob (1..3), LEVEL/DATA: the list moves */
            int r = kn_list_rows((s8)it[8]);
            if (r)
                move(r);
            return 1;
        }
        close_list(0);
        return 0;
    }
    if (it[0] != IT_KEY)
        return 0;
    if (code >= K_TRIG1 && code < K_TRIG1 + 16u)
        return 0;                               /* a [TRIG] key: the list stays */
    if (code == K_FUNC)
        return 0;
    if (code == K_PUSH0 + (u32)fxs_open - 1u) {
        if (rel_k == fxs_open) {                /* the opening push's own release (and repeats): stock's */
            if (release)
                rel_k = 0;
            return 0;
        }
        if (press) {
            close_list(1);
            eat_set(code, 1);                /* its repeats and release */
        }
        return 1;
    }
    if (repeat && (code == K_UP || code == K_DOWN)) {
        move(code == K_UP ? -1 : 1);
        return 1;
    }
    if (!press)
        return 0;
    if (code == K_UP || code == K_DOWN || code == K_LEFT || code == K_RIGHT) {
        move(code == K_UP ? -1 : code == K_DOWN ? 1 : code == K_LEFT ? -LIST_COL : LIST_COL);
        eat_set(code, 1);
        return 1;
    }
    if (code == K_YES || code == K_NO) {
        close_list(code == K_YES);
        eat_set(code, 1);
        return 1;
    }
    close_list(0);                              /* another key: it does what it does */
    return 0;
}

/* link.c smp_mod_apply, every frame after stock's modulation and PERFORM: each voice's three cells kept for its insert,
 * then 0 where its track has a swap (row 16: a voice on no track's sound, nothing changed). The same work every frame
 * while any track has a swap; none (fxs_any 0, set by fxs_poll): nothing, the cells stock's */
void fxs_frame(void)
{
    if (!inited || !fxs_any)
        return;
    const u32 kit52 = KIT + 52u;
    for (u32 b = 0; b < 16u; b++) {
        u32 off = VOICE_SOUND(b) - kit52;
        u32 t = off < 16u * 1163u ? (off * 3607u) >> 22 : 16u;
        if (t < 16u && 1163u * t != off)
            t = 16u;
        volatile u16 *c = MIRROR_CELL(b, 95);
        const u16 *m = fxs_and[t];
        u16 *v = fxs_vcell[b];
        u16 br = c[0], srr = c[1], ov = c[3];
        v[0] = br;
        v[1] = ov;
        v[2] = srr;
        c[0] = (u16)(br & m[0]);
        c[3] = (u16)(ov & m[1]);
        c[1] = (u16)(srr & m[2]);
    }
    fxs_frames++;
}

/* (2026-11-29, fx-cost, the User) page.c wr_screen, after stock drew its FX 1/3 page: each knob of A, B, C that is
 * swapped gets its FX's icon (csrc/fxswap/fxs_icons.h, dnfw.fxswap.icons) in place of stock's BR / OVER / SRR drawing,
 * at the step of the knob's value (the sound's, as stock's own drawing follows it). The box is stock's: place k's
 * column wg_x = 24 + 26 k, rows 13..29 from the top (the canvas's y 34..50, counted from the bottom); written a column
 * word at a time into the canvas as page.c cv_fill does (bit 31 - (y & 31) of long x * stride + (y >> 5)) */
#define ICON_X0(k) (24 + 26 * (k))
#define ICON_Y_TOP 50                                      /* the canvas's y of the icon's row 0 */
#define ICON_Y_LOW (ICON_Y_TOP - FXS_ICON_W + 1)
u32 fxs_draws __attribute__((section(".data"))) = 0;      /* the checks: icons drawn */
static const u8 icon_type[FXS_ICON_N] = {1, 3, 10, 2, 6, 12, 9, 11, 14, 15, 16};   /* dnfw.fxswap.icons ORDER, by type */
_Static_assert(FXS_ICON_N == 11, "fxs_icons.h: one drawing a voice insert offered (icon_type)");
static int icon_row(int y)                      /* -> 1 + the drawing's index for type Y, 0 none (a genie without its
                                                 * lamp: none, stock's drawing stays) */
{
    if (ins_genie(y) && !ins_gdesc(y))
        return 0;
    for (int r = 0; r < FXS_ICON_N; r++)
        if (icon_type[r] == y)
            return r + 1;
    return 0;
}
void fxs_draw(void *c)
{
    if (fxs_open && ins_fx_page() && !ins_visible()) {   /* (2026-11-29) the list up: INSERT SEL's drawing */
        int t = op_track, k = fxs_open - 1;
        msel_swap_list(c, stock_short[k], t, rows_now, rows_n, fxs_at, fxs_pick[t][k], stock_short[k]);
        fxs_draws++;
        return;
    }
    if (!inited || !fxs_any || !KIT || !ins_fx_page() || ins_visible())
        return;
    const int *h = (const int *)c;
    int w = h[1], ht = h[2], stride = h[3];
    u32 *bits = (u32 *)h[4];
    if (ht <= ICON_Y_TOP || (ICON_Y_LOW >> 5) != (ICON_Y_TOP >> 5))
        return;                                 /* (one long a column holds the box: the stock 128 x 64 canvas) */
    int t = UI_TRACK & 15;
    for (int k = 0; k < FXS_N; k++) {
        int r = icon_row(fxs_pick[t][k]);
        if (!r)
            continue;
        u32 v = *(volatile u16 *)(SOUND(t) + 0x14u + 2u * fxs_cell[k]) >> 8;
        int step = (int)((v > 127u ? 127u : v) * (FXS_ICON_STEPS - 1) + 63u) / 127;
        const unsigned short *col = FXS_ICON[r - 1][step];
        u32 top = FXS_ICON_TOP[r - 1][step];    /* row 16, the columns' bit 16 */
        u32 sh = 31u - (u32)(ICON_Y_TOP & 31);  /* row 0's bit; row r's: sh + r */
        u32 box = ((1u << FXS_ICON_W) - 1u) << sh;
        for (int x = -1; x <= FXS_ICON_W; x++) {   /* stock's drawing cleared one column wider each side */
            int cx = ICON_X0(k) + 1 + x;
            if (cx < 0 || cx >= w)
                continue;
            u32 *p = bits + cx * stride + (ICON_Y_TOP >> 5);
            u32 m = x >= 0 && x < FXS_ICON_W ? (col[x] | (top >> x & 1u) << 16) << sh : 0u;
            *p = (*p & ~box) | m;
        }
    }
    fxs_draws++;
}
