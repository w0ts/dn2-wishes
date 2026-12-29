/* FX 1/3's swaps, the resident part (2.2.0, POOL22: dnfw.waverider.cfparts). fxs.c, the page (the long push, the list,
 * the labels, the icons), is wish-fx's ColdFire module; what the audio frame, the other parts of the base and the checks
 * read stays here: the picks and the frame's masks, fxs_frame (link.c smp_mod_apply, every frame: never a module's),
 * fxs_get (lou.c, lmiss.c), fxs_set / fxs_migrate (ins.c ins_loaded: an old project's INSERT 2 is never dropped because
 * a lamp is absent), the host's pick (livectl/wedit.c) and every counter the checks read by the C link's symbols.
 * With wish-fx absent nothing reads the picks (fxs_poll is the module's): fxs_any stays 0, the frame leaves stock's cells
 * as they are, and FX 1/3 is stock's page. docs/design/effects/inserts.md "FX 1/3's swaps". */
#include "../wishes/wish.h"
#include "fxs_core.h"

const u8 fxs_cell[FXS_N] = {95, 98, 96};                   /* the voice-row slots of records 301, 304, 302 */
const u16 fxs_rid_of[FXS_N] = {301, 304, 302};
/* the rows: 0 stock, then the voice inserts by their type number (dnfw.inserts.design) */
/* (2026-11-29, the User: INSERT SEL's list) stock, then A-Z as INSERT SEL lists them: DIST FILT FLNG FOLD FUZZ GATR HARM RECT
 * RING SUB TAPE (2026-12-12: RECT 14, FLNG 15, FILT 16 added, fx-ports-plan.md); the icons' order (dnfw.fxswap.icons ORDER)
 * is by type (icon_row), not by this row */
const signed char fxs_row_type[FXS_ROWS] = {0, 10, 16, 15, 3, 1, 11, 6, 14, 12, 9, 2};

extern int ins_genie(int y);
extern const u8 *ins_gdesc(int y);
extern int smp_overlay_dirty;

u8 fxs_pick[16][FXS_N] __attribute__((section(".data")));  /* each track's picks (the field, read by fxs_poll) */
u16 fxs_and[17][4] __attribute__((section(".data"), aligned(4)));   /* the frame's masks: 0 a swapped cell, else all */
u16 fxs_vcell[16][4] __attribute__((section(".data"), aligned(4))); /* each voice's cells before the frame zeroed them */
int fxs_open __attribute__((section(".data"))) = 0;        /* the list up: 1..3 (A..C) */
int fxs_at __attribute__((section(".data"))) = 0;          /* its lit row */
int fxs_op_track __attribute__((section(".data"))) = 0;    /* the list's track */
u32 fxs_opens __attribute__((section(".data"))) = 0, fxs_picks __attribute__((section(".data"))) = 0;   /* the checks */
u32 fxs_frames __attribute__((section(".data"))) = 0;
u32 fxs_fxcloses __attribute__((section(".data"))) = 0;   /* the checks: lists closed by [FX] (fxs_fx_key) */
u32 fxs_knobs __attribute__((section(".data"))) = 0, fxs_kseen __attribute__((section(".data"))) = 0;
int fxs_inited __attribute__((section(".data"))) = 0;
/* the checks (the DN2): pushes held, and why a held push gave no list: 0 let go early, 1 a knob turned, 2 another key
 * pressed, 3 the tracker lost the push, 4 the page left or FUNC, 5 another key held at the push */
u32 fxs_pends __attribute__((section(".data"))) = 0;
u32 fxs_cancels[6] __attribute__((section(".data")));
u32 fxs_pknobs __attribute__((section(".data"))) = 0;    /* knob items seen while a push is held: count, last code/turn */
u32 fxs_pkseen __attribute__((section(".data"))) = 0;
u32 fxs_filt_sets __attribute__((section(".data"))) = 0;   /* the checks: FILT picks that set the stock knob */
u32 fxs_draws __attribute__((section(".data"))) = 0;      /* the checks: icons drawn */
/* (2026-11-29, fx-cost) any track with a swap: fxs_frame works only then (0.73 % of the CPU on the DN2 with none) */
int fxs_any __attribute__((section(".data"))) = 0;

void fxs_init(void)
{
    if (fxs_inited)
        return;
    for (int t = 0; t < 17; t++)
        for (int k = 0; k < 4; k++)
            fxs_and[t][k] = 0xFFFFu;
    fxs_inited = 1;
}

/* track T's picks into P (no field, or a kit not there: all stock) */
void fxs_read_picks(int t, u8 *p)
{
    u8 v[FXS_N];
    int n = FXS_KIT ? wish_get(FXS_SOUND(t), WT_FX1, v, FXS_N) : -1;
    for (int k = 0; k < FXS_N; k++) {
        u8 y = n == FXS_N ? v[k] : 0;
        int ok = 0;
        for (int r = 1; r < FXS_ROWS; r++)
            ok |= fxs_row_type[r] == y;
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

/* (2026-11-28) an old project's INSERT 2 of voice type Y (ins.c ins_loaded): into the first of A, B, C of track T's sound
 * whose pick is stock and whose stock value is 0, as that pick with the stock value K1 (INSERT 2's amount knob) -> 1, or
 * 0 when none is free (dropped). The sound's word for record 301 / 304 / 302 is the value << 8 (load.c WORD) */
int fxs_migrate(int t, int y, int k1)
{
    if (!FXS_KIT || t < 0 || t > 15)
        return 0;
    u8 v[FXS_N] = {0, 0, 0};
    if (wish_get(FXS_SOUND(t), WT_FX1, v, FXS_N) != FXS_N)
        v[0] = v[1] = v[2] = 0;
    for (int k = 0; k < FXS_N; k++) {
        volatile u16 *w = (volatile u16 *)(FXS_SOUND(t) + 0x14u + 2u * fxs_cell[k]);
        if (v[k] || (*w >> 8))
            continue;
        if (fxs_set(FXS_SOUND(t), k, y) < 0)
            return 0;
        *w = (u16)((k1 & 0x7F) << 8);
        return 1;
    }
    return 0;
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
void fxs_filt_dry(int t, int k)
{
    u32 owner = UI_OWNER();
    u32 ps = owner ? PARAM_SET(owner, fxs_rid_of[k], (u32)t) : 0;
    if (!ps)
        return;
    SET_VALUE(ps, fxs_rid_of[k], FILT_DRY << 8, (u32)t, 0, 0, 1);
    fxs_filt_sets++;
}

/* 90 WISHES EDIT (csrc/livectl/wedit.c): the list's pick for track T, knob K (0..2), type Y (0 stock), as close_list makes
 * it (FILT: the stock knob to 64) -> the reason (routes.h MXE_*: 0 done, 2 a type the list does not offer now, 9 / 10 /
 * 11 wish_put's). The list's own track (fxs_list_track) is refused by the caller first */
u32 fxs_host_pick(u32 t, u32 k, u32 y)
{
    if (!FXS_KIT || t > 15u || k >= (u32)FXS_N || y >= (u32)FXS_TYPES)
        return 2u;
    u8 now[FXS_N];
    fxs_read_picks((int)t, now);
    int ok = y == 0u;                           /* rows_build's offer, without touching the list's own rows */
    for (int r = 1; r < FXS_ROWS; r++)
        ok |= (u32)fxs_row_type[r] == y && (!ins_genie((int)y) || ins_gdesc((int)y) || y == now[k]);
    if (!ok)
        return 2u;
    if (now[k] == y)
        return 0u;
    int r = fxs_set(FXS_SOUND(t), (int)k, (int)y);
    if (r < 0)
        return r == -2 ? 9u : r == -3 ? 10u : 11u;
    if (y == FXS_T_FILT)
        fxs_filt_dry((int)t, (int)k);
    fxs_picks++;
    smp_overlay_dirty = 1;
    return 0u;
}

/* the swap list's track while it is up, else 0xFF (wedit.c: no host pick under it) */
u32 fxs_list_track(void)
{
    return fxs_open ? (u32)fxs_op_track & 15u : 0xFFu;
}

/* link.c smp_mod_apply, every frame after stock's modulation and PERFORM: each voice's three cells kept for its insert,
 * then 0 where its track has a swap (row 16: a voice on no track's sound, nothing changed). The same work every frame
 * while any track has a swap; none (fxs_any 0, set by fxs_poll): nothing, the cells stock's */
#define VOICE_SOUND(b) (*(volatile u32 *)(0x800052A8u + 4u * (u32)(b)))
#define MIRROR_CELL(b, s) ((volatile u16 *)(0x800068E4u + 34u + 202u * (u32)(b) + 2u * (u32)(s)))
void fxs_frame(void)
{
    if (!fxs_inited || !fxs_any)
        return;
    const u32 kit52 = FXS_KIT + 52u;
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
