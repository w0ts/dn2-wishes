/* AMP's ENV2 page (amp_pages.h AMP_ENV2; the User, 2026-11-12: ENV2 is "just a clone of env1 (how it is today)",
 * routed only; docs/design/modulation/matrix.md). OS 1.12.
 *
 * Drawn by stock's own AMP page code, with ENV2's values (the User, 2026-11-13: "why is ENV2 not like ENV1 (no shape
 * preview, knobs)"): stock's AMP draw (0x4006dfb6) walks the 8 places, takes each place's record id from the table
 * of the envelope's MODE (0x400c25d8: 14 AHD, 15 ADSR), its value from the sound (0x4006538e) and draws its knob
 * with the page's own method (+180), then the shape (0x40065766 AHD, 0x4006594c ADSR, from plain values). Here the
 * same walk on stock's AMP page object, the ids from ENV2's MODE and the values ENV2's: so the same knobs, labels,
 * lock look and shape. The places (measured in 1.12): ADSR A ATK, B DEC, C SUS, D REL, E RSET, F MODE; AHD A ATK,
 * B HOLD, C DEC, D none, E RSET, F MODE; G and H (records 71, 72: PAN, VOL) are the sound's, not ENV2's: drawn with
 * the sound's values as stock draws them (stock's getter), and their knobs left to stock's page beneath (scope.c). The values are a field of the track's sound's wishes record (WT_MX_ENV: ATK HOLD DEC SUS
 * REL MODE RSET, then a byte kept 0), saved with the sound; no record yet: stock's own defaults (each record's +16).
 *
 * Lockable (2026-11-12, the User: "Yes, p-lockable", ATK DEC SUS REL MODE RSET): a trig held, a knob turned sets
 * that step's lock on every held step (csrc/slides sl_e2_set: a lock record of ours, ids 203..208), and the page
 * shows the held trig's value as locked, as stock's knob shows a lock. (2026-11-20, the User) HOLD (AHD only) too: id
 * 210. A full lock pool refuses a lock, as stock's own.
 *
 * (lfo4, 2026-12-06, the User: "ENV 2 OFF gives a track a 4th LFO") knob E (RSET) has a third position, OFF: the record's
 * byte 6 = 2 (matrix.c K_LFO4; an older build reads any non-zero byte as RESET). Not lockable (a trig held, E stays
 * 0..1) and not routable (the frame decides OFF from the record's byte, never from the knob row's cell).
 * (2026-12-08, the User: LFO 4 is the 4th page of the MOD key, l4mod.c) With OFF this page, AMP 2/2, stays ENV2's: only E
 * is drawn, as the word OFF (turned down: ENV2 again), the other places empty and their knobs ignored (their bytes are
 * LFO 4's). LFO 4's own page is MOD (4/4), stock's page list with a 4th entry (l4mod.c), drawn here as stock's LFO page with LFO1's records (their labels, texts and ranges): A SPD, B MULT,
 * C FADE, D DEST, E WAVE, F SPH (SLEW when WAVE is RND, as stock's page), G MODE, H DEP. The record mapping (one field,
 * the same 8 bytes; docs/design/modulation/matrix.md "LFO 4"): byte 0 SPD, 1 MULT, 2 FADE, 3 WAVE, 4 SPH (SLEW), 5 MODE,
 * 6 = 2, 7 = 127 - DEP (DEP is ENV2's H, the attenuverter); DEST is not a byte: it is the record's routes from source 4
 * (ENV2's, WT_MX_ROUTES), which an OFF track's LFO 4 feeds: D opens the DEST popup on them (dest_pop.c), as ENV2's G.
 * Switching keeps every byte (ENV2's values read as LFO 4's and back): a switch back and forth loses nothing. E turned
 * below LFO 4's first wave (no trig held) is RESET again: ENV2's page, E on RSET. LFO 4's knobs are ENV2's (0xE0 + the
 * byte) as destinations and lock kinds: a lock or a route on them moves LFO 4's value on an OFF track.
 */
#include "../wishes/wish.h"
#include "../knobs/knob.h"
#include "../waverider/amp_pages.h"
#include "../waverider/widgets.h"

typedef signed char s8;

#define KIT_POINTER (*(u8 *volatile *)0x800052A0u)
#define UI_TRACK   (*(volatile u8 *)0x42432A6Cu)
#define RECORD(id) ((const int *)(REC_BASE + 60u * (id)))   /* +16 the default (units of 0x100) */
#define PAGE_DOTS  ((void (*)(void *, void *, int, int, int))0x4006598Au)
#define SET_PIXEL  ((void (*)(void *, int, int, int))0x40113E70u)
#define AMP_PAGE_VTABLE 0x401E2320u
#define MOD_PAGE_VTABLE 0x40205ACCu                     /* the MOD key's view (l4mod.c) */
#define PLACES     ((u32 (*)(u32))0x400C25D8u)          /* (14 AHD, 15 ADSR) -> +8: the 8 places' record ids */
#define HILITE     ((u32 (*)(u32, u32))0x40113838u)     /* (page + 148, place): stock's highlight */
#define ANIM       ((u32 (*)(u32, u32))0x40113626u)     /* (page + 148, place): stock's knob animation */
#define EMPTY      0x446462A8u                          /* the sheet stock blits for a place with no record */
#define VALUE_OF   ((s32 (*)(u32, u32, u8 *))0x4006538Eu)   /* (page, id, &locked): stock's value of a place */
#define SHAPE_AHD  ((void (*)(u32, void *, int, int, s32, s32, s32, s32))0x40065766u)   /* ATK HOLD DEC 0 */
#define SHAPE_ADSR ((void (*)(u32, void *, int, int, s32, s32, s32, s32))0x4006594Cu)   /* ATK DEC SUS REL */
typedef void (*knob_fn)(u32, void *, int, int, u32, s32, u32, u32, u32, u32, u32);
extern u32 ins_view_of(u32 cls);                        /* csrc/inserts/ins.c */

enum { F_ATK, F_HOLD, F_DEC, F_SUS, F_REL, F_MODE, F_RSET, F_H, F_N = 8 };
/* (2026-11-19, the User) G and H: ENV2's DEST (our DEST popup for ENV2's routes, dest_pop.c) and DEP (ENV2's
 * attenuverter, byte 7 of the field as 127 - the knob: 0, every record before, is +63 = 100 %), drawn as stock's LFO1
 * DEST and DEP knobs (records 78, 83: their labels and texts). The sound's PAN and VOL stay on AMP 1/3 */
#define REC_G 78u
#define REC_H 83u
static const u8 REC_OF[8] = {62, 63, 64, 65, 66, 73, 74, REC_H};

/* (lfo4) LFO 4's page: LFO1's records (cascade.c lfo_of: SPD 75 .. DEP 83, DEST 78, SLEW 80) */
#define L_DEST 78u
#define L_WAVE 79u
#define L_SLEW 80u
#define L_SPH  81u
#define WAVE_RND 6u                                     /* stock's RND: F shows SLEW (the same byte), as stock's page */
#define OFF    2u                                       /* the record's byte 6: ENV2 OFF, LFO 4 on (matrix.c K_LFO4) */
static const u8 L4_PLACE[8] = {75, 76, 77, L_DEST, L_WAVE, L_SPH, 82, 83};
static const s8 L4_FIELD[8] = {F_ATK, F_HOLD, F_DEC, -1, F_SUS, F_REL, F_MODE, F_H};   /* place -> the record's byte */

static int l4_shown = 0;                             /* the page drawn last is LFO 4's (the walk's own answer) */
extern int l4m_visible(void);
extern void l4m_off(void);                                                              /* (E turned LFO 4 off) */                                                           /* csrc/matrix/l4mod.c: MOD (4/4) is up */

/* a record id -> ENV2's field (L4: LFO 4's byte), -1 none */
static int field_in(u32 id, int l4)
{
    if (l4) {
        for (int p = 0; p < 8; p++)
            if (L4_PLACE[p] == id || (id == L_SLEW && L4_PLACE[p] == L_SPH))
                return L4_FIELD[p];
        return -1;
    }
    for (int f = 0; f < 8; f++)
        if (REC_OF[f] == id)
            return f;
    return -1;
}

static int field_of(u32 id)                            /* while the page is drawn: the page drawn */
{
    return field_in(id, l4_shown);
}

/* G's value: the slot of ENV2's first route in the record (its order), 0 none (the User, Q8) */
static u32 env2_first_slot(u32 sound)
{
    u8 r[4u * 26u];
    int n = wish_get(sound, WT_MX_ROUTES, r, sizeof r);
    for (int i = 0; i + 4 <= n && i + 4 <= (int)sizeof r; i += 4)
        if ((r[i] & 0x7Fu) == 4u && r[i + 1] >= 25u && r[i + 1] <= 100u)
            return r[i + 1];
    return 0;
}

/* a field -> its lock kind (slides: ATK DEC SUS REL MODE RSET H HOLD; 2026-11-20, the User: HOLD lockable, id 210) */
static const s8 KIND_OF[8] = {0, 7, 1, 2, 3, 4, 5, 6};

/* place P's record id on ENV2's page, by ENV2's MODE: stock's own table; G and H ours; 0 none */
static u32 place_id(u32 mode, u32 p)
{
    if (p == 6u || p == 7u)
        return p == 6u ? REC_G : REC_H;
    u32 t = p < 8u ? PLACES(mode ? 15u : 14u) : 0u;
    return t ? *(const u32 *)(t + 8u + 4u * p) : 0u;
}

/* (lfo4) place P's record id on LFO 4's page: F is SLEW while WAVE is RND (stock's page swaps the two the same way) */
static u32 l4_place_id(const u8 *v, u32 p)
{
    return p == 5u && v[F_SUS] == WAVE_RND ? L_SLEW : p < 8u ? L4_PLACE[p] : 0u;
}

static int knob_of(const u8 *v, u32 f)  /* the field's knob value 0..127 (H stored as 127 - the knob) */
{
    return f == F_H ? 127 - (v[F_H] > 127u ? 127 : v[F_H]) : v[f];
}

/* (lfo4) LFO 4's range of field F (record ID): the record's own (stock's min and max, units of 0x100; H the
 * attenuverter's 0..127) */
static void l4_range(u32 id, u32 f, int *lo, int *hi)
{
    int a = f == F_H ? 0 : RECORD(id)[2] >> 8, b = f == F_H ? 127 : RECORD(id)[3] >> 8;
    *lo = a < 0 ? 0 : a > 127 ? 127 : a;
    *hi = b < *lo ? *lo : b > 127 ? 127 : b;
}

static u32 sound_of_ui(void)
{
    u8 *kit = KIT_POINTER;
    return kit ? (u32)kit + 52u + 1163u * (UI_TRACK & 15u) : 0;
}

/* the track's ENV2: its record's field, else stock's defaults */
void env2_get(u32 sound, u8 *v)
{
    if (wish_get(sound, WT_MX_ENV, v, F_N) == F_N)
        return;
    for (u32 f = 0; f < 7u; f++)
        v[f] = (u8)(RECORD(REC_OF[f])[4] >> 8);
    v[F_H] = 0;                                         /* H 100 % */
}

/* (lfo4) track T's ENV2 is OFF (its LFO 4 on): dest_pop.c, routes_pop.c, scope.c name ENV2's source and page LFO4 */
int env2_lfo4(u32 t)
{
    u8 *kit = KIT_POINTER, v[F_N];
    if (!kit || t > 15u)
        return 0;
    env2_get((u32)kit + 52u + 1163u * t, v);
    return v[F_RSET] == OFF;
}

/* (lfo4mod) ENV2's page, or LFO 4's (MOD 4/4) up: the pages of ours that take the knobs and the popups */
int env2_visible(void)
{
    return amp_sub == AMP_ENV2 || l4m_visible();
}

static int env2_off(void)                               /* ENV2's own page up on a track whose ENV2 is OFF (LFO 4 on) */
{
    return amp_sub == AMP_ENV2 && env2_lfo4(UI_TRACK & 15u);
}

/* (lfo4) the knob ENV2's page opens the DEST popup on: G (ENV2's DEST), D on LFO 4's page (dest_pop.c); none (8) on
 * ENV2's page while it is OFF (G is not drawn) */
u32 env2_dest_knob(void)
{
    return l4m_visible() ? 3u : env2_off() ? 8u : 6u;
}

extern u32 sl_e2_held(u32 j);                           /* csrc/slides: a held trig's lock, 0x10000 none held */
extern int sl_e2_set(u32 j, u32 value);
extern int sl_trig_down(void);                          /* (lfo4) csrc/slides: a trig key down, even before a turn */

/* a knob's new value from O, UNITS turned, in LO..HI; H with the notch at its 0 (KEY: the knob's key for kn_value).
 * (2026-12-10, the User: "i want our pages to work as stock!") FUNC held: the jump of its stock record ID (notch.c
 * kn_func_rec; H the attenuverter's, LFO1 DEP's), its default the record's (H: 64, its 0); not E (RSET / OFF) */
static int turned(u32 f, u32 id, int o, int units, int lo, int hi, u32 key)
{
    int x = o + units;
    x = x < lo ? lo : x > hi ? hi : x;
    if (f != F_RSET) {
        int d = f == F_H ? 64 : RECORD(id)[4] >> 8;
        x = kn_func_rec(id, o, x, lo, hi, d < lo ? lo : d > hi ? hi : d);
    }
    return f == F_H ? kn_value(key, o, x, 64) : x;
}

/* (lfo4) a knob on LFO 4's page: K (0 A .. 7 H) turned STEP detents -> 1 when a value changed */
static int l4_turn(u32 sound, u8 *v, u32 k, int step)
{
    u32 id = l4_place_id(v, k);
    int f = L4_FIELD[k], lo, hi;
    if (f < 0)
        return 0;                                       /* D: the DEST popup's (dest_pop.c ldp_pop takes it first) */
    l4_range(id, (u32)f, &lo, &hi);
    int units = hi - lo < 32 ? step : kn_units(step), kind = KIND_OF[f];
    int now = knob_of(v, (u32)f);
    now = now < lo ? lo : now > hi ? hi : now;          /* (ENV2's bytes read as LFO 4's: shown and turned in range) */
    u32 lk = sl_e2_held((u32)kind);
    if (lk != 0x10000u) {                               /* a trig held: its lock, in range; never the switch */
        int o = lk != 0xFFFFu ? (int)lk : now, x = turned((u32)f, id, o, units, lo, hi, KN_KEY_POP | 0x4000u | KN_KEY_LOCK);
        if (x == o && lk != 0xFFFFu)
            return 0;
        return sl_e2_set((u32)kind, (u32)x);
    }
    if (f == F_SUS && now + units < lo) {               /* E below the first wave: RESET, ENV2's page again */
        if (sl_trig_down())
            return 0;                                   /* (a trig down, its first turn: never the switch) */
        v[F_RSET] = 1u;
        int ok = wish_put(sound, WT_MX_ENV, v, F_N) == 0;
        l4m_off();                                      /* (its 4th page gone: LFO 1's) */
        return ok;
    }
    int x = turned((u32)f, id, now, units, lo, hi, KN_KEY_POP | 0x4000u);
    if (x == knob_of(v, (u32)f))
        return 0;
    v[f] = (u8)(f == F_H ? 127 - x : x);
    return wish_put(sound, WT_MX_ENV, v, F_N) == 0;
}

/* scope.c scope_pop: knob K (0 A .. 7 H) turned STEP detents -> 1 when a value changed */
int env2_turn(u32 k, int step)
{
    u32 sound = sound_of_ui();
    u8 v[F_N];

    if (!sound || k >= 8u || !step)
        return 0;
    env2_get(sound, v);
    if (l4m_visible())
        return l4_turn(sound, v, k, step);
    u32 id = place_id(v[F_MODE], k);
    int fi = field_in(id, 0);
    if (fi < 0)
        return 0;                                       /* none, or the sound's own (stock's page turns those) */
    u32 f = (u32)fi;
    if (v[F_RSET] == OFF && (f != F_RSET || sl_trig_down() || sl_e2_held((u32)KIND_OF[F_RSET]) != 0x10000u))
        return 0;                                       /* (lfo4) OFF: only E, no lock; the other bytes are LFO 4's */
    int top = (f == F_MODE || f == F_RSET) ? 1 : 127, kind = KIND_OF[f];
    /* (2026-11-19, the User: knob precision, csrc/knobs) the 0..127 knobs turn as our popups: a slow turn 1 every 3
     * counts; H (the attenuverter, 64 its 0) has the notch at 0 */
    int units = top == 1 ? step : kn_units(step);
    u32 lk = kind >= 0 ? sl_e2_held((u32)kind) : sl_e2_held(0);
    if (lk != 0x10000u) {                               /* a trig held: its lock (from the sound's value); RSET 0..1:
                                                         * OFF is not lockable (lfo4) */
        if (kind < 0)
            return 0;                                   /* (every field has a kind since 2026-11-20) */
        int o = lk != 0xFFFFu ? (int)lk : knob_of(v, f);
        int x = turned(f, id, o, units, 0, top, KN_KEY_POP | 0x4000u | KN_KEY_LOCK);
        if (x == o && lk != 0xFFFFu)
            return 0;                                   /* (no lock yet: made at the value, as before) */
        return sl_e2_set((u32)kind, (u32)x);
    }
    /* (lfo4) RSET's top is OFF, but never with a trig down: a trig's first turn reaches here before stock marks it
     * held (sl_e2_held), and OFF is not lockable */
    int x = turned(f, id, knob_of(v, f), units, 0, f == F_RSET && !sl_trig_down() ? (int)OFF : top, KN_KEY_POP | 0x4000u);
    if (x == knob_of(v, f))
        return 0;
    v[f] = (u8)(f == F_H ? 127 - x : x);
    return wish_put(sound, WT_MX_ENV, v, F_N) == 0;
}

/* 90 WISHES EDIT (csrc/livectl/wedit.c, docs/design/live-control/wishes-edit.md): track T's byte B (0..7) of ENV2 / LFO 4
 * set to V as the pages' own turns write it (byte 7 the knob: stored 127 - V), never a lock (the User, U3) -> the reason
 * (routes.h MXE_*: 0 done, 2 out of the range for ENV2 or LFO 4 now, 9 / 10 / 11 wish_put's). ENV2 (byte 6 < 2): 0..4
 * 0..127, MODE 0..1, RSET 0..2 (2: ENV2 OFF, LFO 4 on); LFO 4 (byte 6 = 2): the ranges LFO 4's page turns (l4_range: LFO1's
 * records), byte 6 0..2. LFO 4 turned off while MOD 4/4 shows it: its page goes, as E's turn on the DN2 (l4m_off) */
u32 env2_host_set(u32 t, u32 b, u32 v)
{
    u8 *kit = KIT_POINTER, e[F_N];
    if (!kit || t > 15u || b >= F_N)
        return 2u;
    u32 sound = (u32)kit + 52u + 1163u * t;
    env2_get(sound, e);
    int lo = 0, hi = b == F_MODE ? 1 : b == F_RSET ? (int)OFF : 127;
    if (e[F_RSET] == OFF && b != F_RSET && b != F_H) {
        static const u8 L4_ID[6] = {75, 76, 77, L_WAVE, L_SPH, 82};   /* byte -> LFO1's record (LFO 4's page) */
        u32 id = b == F_REL && e[F_SUS] == WAVE_RND ? L_SLEW : L4_ID[b];
        l4_range(id, b, &lo, &hi);
    }
    if ((int)v < lo || (int)v > hi)
        return 2u;
    u32 now = (u32)knob_of(e, b);
    if (now == v)
        return 0u;
    int was_l4 = e[F_RSET] == OFF, shown = l4m_visible() && t == (UI_TRACK & 15u);
    e[b] = (u8)(b == F_H ? 127u - v : v);
    int r = wish_put(sound, WT_MX_ENV, e, F_N);
    if (r < 0)
        return r == -2 ? 9u : r == -3 ? 10u : 11u;
    extern int smp_overlay_dirty;
    smp_overlay_dirty = 1;                              /* (as scope.c after the page's own turn) */
    if (was_l4 && e[F_RSET] != OFF && shown)
        l4m_off();                                      /* (its 4th page gone: LFO 1's, as E turned down) */
    return 0u;
}

/* (2026-11-18, the User: "Ui lags like crazy"; scratch/unit-now/cpu-spikes.md: ENV2's page 4-5 screen updates a second
 * while a knob turns, stock's AMP page 9-11) stock's AMP page view's draw (its vtable + 0x10, 0x4006dfb6: the eight
 * knobs, the shape, then the level meter, vtable + 184) comes here (dnfw.waverider.coldfire AMP_DRAW_SLOT). While
 * ENV2's page is drawn over it (page.c wr_env2_covers: env2_draw clears x 18..127, y 0..53 and draws its own knobs and
 * shape there), stock's knobs and shape are not drawn under it: only the meter, as stock's draw ends. The same pixels
 * (everything stock's knobs and shape draw is in that rectangle), half the drawing. Any other time, stock's */
#define AMP_DRAW ((void (*)(u32, void *))0x4006DFB6u)
void env2_amp_draw(u32 view, void *canvas)
{
    extern int wr_env2_covers(void);
    if (!wr_env2_covers()) {
        AMP_DRAW(view, canvas);
        return;
    }
    ((void (*)(u32, void *, int))(*(const u32 *const *)view)[184 / 4])(view, canvas, 0);
}

/* (2026-11-18) while env2_draw draws ENV2's own knobs: their records are stock's AMP ones (62..66, 73, 74), and every
 * stock cell passes page.c wr_cell, where the moving lines (csrc/modulation/moving.c mv_knob) read the voice row's
 * cell of that record: ENV1's (the amp's), not ENV2's. ENV2's knobs are no destination (docs/design/modulation/matrix.md), so they get
 * no line; the sound's PAN and VOL, drawn in the same walk, keep theirs. (lfo4) LFO 4's knobs are LFO1's records: the
 * same, no line (the row's cells are LFO1's) */
static u32 env2_drawing = 0;

int env2_field_drawn(u32 id)
{
    return env2_drawing && (field_of(id) >= 0 || id == REC_G);
}

/* (2026-11-20) ID drawn as one of ENV2's own knobs -> its field (F_ATK .. F_H: ENV2's destination 0xE0 + it in the
 * matrix, matrix.c K_ order), -1 none (G, the sound's, or not ENV2's page). (lfo4) On LFO 4's page its knobs' bytes */
int env2_field_index(u32 id)
{
    return field_in(id, l4m_visible());
}

/* the routes popup (csrc/matrix/routes_pop.c), on ENV2's page: ID is one of ENV2's own knobs there (lfo4: LFO 4's,
 * its DEST the record's 78 as ENV2's G) */
int env2_field_drawn_page(u32 id)
{
    return env2_visible() && !env2_off() && (field_in(id, l4m_visible()) >= 0 || id == REC_G);
}

/* FUNC + long push on ENV2's page (routes_pop.c): ENV2's own knob back to its default (stock's record's, as ENV2 has
 * with no field); -> 1 when ID was ENV2's, 0 for stock to reset (PAN, VOL). (lfo4) LFO 4's: LFO1's record's default */
int env2_reset(u32 id)
{
    u32 sound = sound_of_ui();
    int l4 = l4m_visible(), f = field_in(id, l4);
    u8 v[F_N];
    if (env2_visible() && id == REC_G)
        return 1;                                       /* G: no default (its routes are the popup's) */
    if (env2_off())
        return 1;                                       /* (lfo4) OFF: nothing of ENV2's is drawn but E, whose reset is none */
    if (!env2_visible() || f < 0 || !sound)
        return 0;
    env2_get(sound, v);
    u32 def = (u32)(RECORD(l4 ? id : REC_OF[f])[4] >> 8);
    v[f] = (u8)(f == F_H ? 0 : !l4 && (f == F_MODE || f == F_RSET) ? def != 0 : def > 127u ? 127u : def);   /* H: 100 % */
    wish_put(sound, WT_MX_ENV, v, F_N);
    return 1;
}

static void fill(void *c, int x0, int y0, int x1, int y1, int on)
{
    extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
    cv_fill(c, x0, y0, x1, y1, on);             /* (2026-11-17) the same pixels a column word at a time: page.c */
}

/* place PLACE's knob: its record ID and value VAL (units of 0x100), LK locked; stock's AMP page's own knob method.
 * LABEL_ONLY is the method's tenth argument: nonzero skips the value/icon block (0x400644fa: tstb d7; bne), the label
 * alone. ENV2's page passes it for the shape's knobs (ids below 68: ATK DEC SUS REL, drawn by the shape; stock's AMP page
 * draws no value for them); LFO 4's page never. G (78) and H (83) and LFO1's records 75..83 show their value or icon
 * (measured: with `id > 74` flagged, G and H were labels only: 0 lit pixels above them) */
static void draw_knob(void *c, u32 page, u32 place, u32 id, s32 val, u8 lk, u32 label_only)
{
    knob_fn knob = (knob_fn)(*(const u32 *const *)page)[180 / 4];
    int x = 24 + 26 * (int)(place & 3u), y = place < 4u ? 27 : 0;
    u32 hi = lk ? 1u : HILITE(page + 148u, place) & 0xFFu;
    knob(page, c, x, y, id, val, ANIM(page + 148u, place), lk, hi, label_only, 0);
}

/* (2026-12-10, the User: the two-column list "everywhere there is a list of items") LFO 4's WAVE (E) and MODE (G) are
 * list popups in MACHINE SEL's grid, as LFO 1..3's are (popup_stock.c); LFO1's records' names. Their own move, not
 * stock's (which set LFO1's WAVE / MODE of the sound, c41e55db): l4_turn, D entries as D detents of the knob, so WAVE's
 * list starts with ENV2 (the knob below the first wave: RESET, ENV2's page again, l4m_off) */
typedef const char *(*wpop_name_fn)(int i, int arg);
typedef void (*wpop_move_fn)(int d, int arg);
extern void wpop_offer_mv(int slot, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg,
                          wpop_move_fn move);
extern const char *wpop_stock_name(int i, int id);     /* popup_stock.c: record ID's i-th entry, stock's text */
extern int smp_overlay_dirty;
static int l4_turn(u32 sound, u8 *v, u32 k, int step);

static const char *l4_pop_name(int i, int place)
{
    if (place == 4 && !i--)
        return "ENV2";
    return wpop_stock_name(i, L4_PLACE[place]);
}

static void l4_pop_move(int d, int place)
{
    u32 sound = sound_of_ui();
    u8 v[F_N];
    if (!sound || !l4m_visible())
        return;
    env2_get(sound, v);
    if (l4_turn(sound, v, (u32)place, d))
        smp_overlay_dirty = 1;
}

/* (lfo4) LFO 4's page: stock's LFO page's eight knobs (LFO1's records) with LFO 4's bytes; no shape */
static void l4_draw(void *c, u32 page, u32 sound, const u8 *v, const u8 *locked)
{
    for (u32 place = 0; place < 8u; place++) {
        u32 id = l4_place_id(v, place);
        int f = L4_FIELD[place], lo, hi;
        if (f < 0) {
            draw_knob(c, page, place, id, (s32)(env2_first_slot(sound) << 8), 0, 0);   /* D: LFO 4's first route */
            continue;
        }
        l4_range(id, (u32)f, &lo, &hi);
        int x = knob_of(v, (u32)f);
        x = x < lo ? lo : x > hi ? hi : x;
        draw_knob(c, page, place, id, (s32)x << 8, locked[f], 0);
        if (place == 4u || place == 6u) {               /* WAVE, MODE: the list (WAVE's ENV2 first) */
            int e = place == 4u;
            wpop_offer_mv((int)place, (const char *)(u32)RECORD(id)[12], hi - lo + 1 + e, x - lo + e, l4_pop_name, 0,
                          (int)place, l4_pop_move);
        }
    }
}

/* page.c wr_screen, after stock's AMP page, while ENV2's is up: stock's places and shape drawn again with ENV2's
 * values (stock's own walk, 0x4006dfb6, on its page object); stock's title bar and left panel kept */
void env2_draw(void *c)
{
    u32 sound = sound_of_ui(), page = ins_view_of(l4m_visible() ? MOD_PAGE_VTABLE : AMP_PAGE_VTABLE);   /* the page object's own
                                                         * knob method draws the cells (LFO 4's: the MOD view's) */
    u8 v[F_N], locked[F_N] = {0};

    fill(c, 18, 0, 127, 53, 0);
    if (!sound || !page)
        return;
    env2_get(sound, v);
    l4_shown = l4m_visible();                           /* (lfo4mod) MOD (4/4) is LFO 4's page; ENV2's page with the record
                                                         * OFF shows only E, OFF (a RSET lock, 0..1, left from an ON track,
                                                         * neither makes nor unmakes OFF) */
    int off = !l4_shown && v[F_RSET] == OFF;
    for (u32 f = 0; f < 8u; f++) {                      /* a trig held: its locks shown */
        u32 lk = KIND_OF[f] >= 0 ? sl_e2_held((u32)KIND_OF[f]) : 0x10000u;
        if (lk != 0x10000u && lk != 0xFFFFu && !((l4_shown || off) && f == F_RSET)) {
            v[f] = (u8)(f == F_H ? 127u - lk : lk);
            locked[f] = 1;
        }
    }
    env2_drawing = 1;                                   /* (moving.c: no line under ENV2's own knobs) */
    if (l4_shown) {
        l4_draw(c, page, sound, v, locked);
        env2_drawing = 0;
        PAGE_DOTS(0, c, 5, 3, 7);                       /* (MOD's five dots, the 4th lit: ours cleared stock's; 2.2.0 FOLLOW
                                                         * the 5th) */
        return;
    }
    for (u32 col = 0; col < 4u; col++)
        for (u32 row = 0; row < 2u; row++) {
            u32 place = col + 4u * row, id = place_id(v[F_MODE], place);
            if (!id || (off && field_of(id) != F_RSET)) {
                WG_BLIT(c, (const void *)EMPTY, 24 + 26 * (int)col + 1, (row ? 0 : 27) + 7, 0);
                continue;
            }
            int f = field_of(id);
            u8 lk = 0;
            if (off) {                                  /* (lfo4) E: the word OFF in the value's place */
                draw_knob(c, page, place, id, 0, 0, 1);
                WG_TEXT(c, 0x44508ED8u, 24 + 26 * (int)(place & 3u) + 11, (place < 4u ? 27 : 0) + 12, 2, "%s", "OFF");
                continue;
            }
            s32 val = id == REC_G ? (s32)(env2_first_slot(sound) << 8)        /* G: ENV2's first route */
                      : f >= 0 ? (s32)knob_of(v, (u32)f) << 8 : VALUE_OF(page, id, &lk);
            if (f >= 0)
                lk = locked[f];
            draw_knob(c, page, place, id, val, lk, id < 68u);
        }
    env2_drawing = 0;
    if (off)
        ;
    else if (v[F_MODE])
        SHAPE_ADSR(page, c, 0, 0, v[F_ATK] << 8, v[F_DEC] << 8, v[F_SUS] << 8, v[F_REL] << 8);
    else
        SHAPE_AHD(page, c, 0, 0, v[F_ATK] << 8, v[F_HOLD] << 8, v[F_DEC] << 8, 0);
    PAGE_DOTS(0, c, AMP_PAGES, AMP_ENV2, 7);
}
