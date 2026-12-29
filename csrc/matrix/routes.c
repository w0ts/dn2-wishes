/* An LFO's routes, as the popups read and write them (the User, 2026-11-18: "i would not use the stock modulation
 * destination, we keep it just for backward compatibility ... we save the first one of modulation, it is for
 * compatibility with stock"; design B, "neutralise and mirror"). OS 1.12, LFO1-3.
 *
 * Our matrix is the only source of an LFO's routes; stock's DEST and DEP are the copy of its FIRST route, kept in the
 * sound so that a stock unit, Overbridge and the plugin read the main route as stock does:
 *   - an LFO's first route IS its DEST and DEP (the sound's own cells): a sound loaded with DEST set has its first
 *     route at once (nothing written: an unmodified project stays as it is, byte for byte), and an outside change of
 *     DEST or DEP (a load, the plugin, CC, Overbridge, a DEP or DEST p-lock) is the first route's change;
 *   - its other routes are the record's (WT_MX_ROUTES, matrix.c), 4 bytes each;
 *   - a muted first route keeps DEST and DEP (it is saved as it is: a stock unit plays it) and gets the record's mark
 *     MX_FIRST | MX_MUTED with its LFO and the DEST it muted; each frame, the voices playing that track's sound then
 *     see DEST none for that LFO (matrix.c mx_dmask, hooks.S mods_fast: after MOD SETUP). The mark belongs to that route: a DEST moved from outside plays, put back it is muted again;
 *     a sound-locked voice is not muted;
 *   - live, the first route is added by stock's evaluator from the voice row's DEST and DEP cells, LFO3, LFO2, LFO1,
 *     then the record's routes (mx_eval): the order and the arithmetic of stock's route 1, so a sound without routes
 *     of ours plays bit for bit as before.
 * When an LFO's first route goes (deleted, turned to 0), its next route of the record takes its place in DEST and DEP
 * (its mute as the mark), so the sound keeps its main route on stock firmware. A DEST into an LFO's controls (slots
 * 1..24, LFO4's 101..108) has no route of the record (it would land after that LFO read it): it can only be a first
 * route, it cannot be muted.
 */
#include "../wishes/wish.h"
#include "routes.h"

typedef signed char s8;


const u8 mxr_dest_rec[3] = {78, 88, 98};                /* LFO1-3 DEST, DEP (stock's records) */
const u8 mxr_dep_rec[3] = {83, 93, 103};

/* What reads or writes stock's objects (the kit, the records, setValue, the parameter set's slot lookup): the firmware's
 * here; under MXR_HOST (test/test_routes_c.py) the host's fakes, so that the rules below run unchanged on the host. */
int ins_route_ok(u32 t, u32 i);                         /* csrc/inserts/ins.c: insert knob I of track T may be routed */
#define NONE_REC 19u                                    /* stock's "None" entry */
#define SOUND_PAGES 16u                                 /* a record's page id: 0..15 the sound's own pages (routes_pop.c) */

#ifndef MXR_HOST
#define RECORD(id) ((const int *)(REC_BASE + 60u * (id)))   /* +0 page, +4 slot, +16 default */
#define KIT_POINTER (*(u8 *volatile *)0x800052A0u)
#define UI_OWNER   ((u32 (*)(void))0x4018AC5Au)
#define PARAM_SET  ((u32 (*)(u32, u32, u32))0x40041A40u)
#define SET_VALUE  ((u32 (*)(u32, u32, u32, u32, u32, u32, u32))0x40037326u)
#define MIDI_TYPE  4

u32 mxr_sound(u32 t)
{
    u8 *kit = KIT_POINTER;
    return kit && t < 16u ? (u32)kit + 52u + 1163u * t : 0u;
}

u32 mxr_stock(u32 t, u32 rid)                           /* the sound's stored value of a stock record */
{
    u32 s = mxr_sound(t);
    return s ? *(const u16 *)(s + 20u + 2u * (u32)RECORD(rid)[1]) : 0u;   /* the sound's cells: +20, a word a slot */
}

void mxr_stock_set(u32 t, u32 rid, u32 value)           /* as a knob writes it (stock's setValue) */
{
    u32 owner = UI_OWNER(), ps;
    if (!owner || !(ps = PARAM_SET(owner, rid, t)))
        return;
    SET_VALUE(ps, rid, value, t, 0, 0, 1);
}

u32 mxr_midi(u32 t)                                     /* a MIDI track (the sound's machine byte, dest_pop.c's test) */
{
    u32 s = mxr_sound(t);
    return !s || *(const s8 *)(s + 0xDEu) == MIDI_TYPE;
}

/* the DEST popup's walk, one slot (dest_pop.c build; ldp_valid's one lookup): the sound's parameter set (the object
 * PARAM_SET returns for LFO1's DEST on track T), its entry for SLOT through the set's vtable + 80 */
u32 mxr_entry_at(u32 t, u32 slot)
{
    u32 owner = UI_OWNER(), obj = owner ? PARAM_SET(owner, mxr_dest_rec[0], t) : 0u;
    if (!obj || slot > 100u)
        return 0u;
    return ((u32 (*)(u32, u32))(*(u32 **)obj)[20])(obj, slot);
}

u32 mod_lfo_mask(u32 rec, u32 want);                    /* csrc/modulation: the list's mask */
u32 mxr_lfo_offers(u32 e, u32 src)
{
    static const u16 want[5] = {0x1E00, 0x0E00, 0x0600, 0x0200, 0x0200};   /* dest_pop.c WANT; ENV: MOD SETUP's list */
    u32 w = src < 5u ? want[src] : 0u;
    return w && !(~mod_lfo_mask(e, w) & w);
}

u32 mxr_rec_page(u32 e)
{
    return (u32)RECORD(e)[0];
}

#endif

u32 mxr_rec_flags(u32 t)
{
    const struct wish *w = wish_find(mxr_sound(t));
    return w ? w->flags & (W_WANT | W_LOCKED) : 0u;
}

int mxr_get(u32 t, u8 *v)                               /* the record's routes into V (MXR_BUF) -> bytes */
{
    int n = wish_get(mxr_sound(t), WT_MX_ROUTES, v, MXR_BUF);
    return n < 0 ? 0 : n > (int)MXR_BUF ? (int)MXR_BUF & ~3 : n & ~3;
}

int mxr_put(u32 t, const u8 *v, int n)                 /* -> wish_put's: 0, or < 0 (the record not editable, no room) */
{
    return wish_put(mxr_sound(t), WT_MX_ROUTES, v, (u32)n);
}

u32 mxr_dest(u32 t, u32 l)
{
    return l < 3u ? mxr_stock(t, mxr_dest_rec[l]) >> 8 : 0u;
}

/* (2026-11-19, the User: DEP is the LFO's global attenuverter; atten.c) LFO L's first route's own depth: the record's
 * (WT_MX_LFO) on a converted sound; on one not converted (its record not read yet, locked) DEP is still its depth */
extern int mxa_is_converted(u32 sound);  /* (2026-11-21) only the UI pass converts (with the table: matrix.c mx_poll) */
u32 mxr_first_dep(u32 t, u32 l)
{
    u8 f[12];
    u32 s = mxr_sound(t);
    if (l > 2u || !s)
        return MXR_NONE;
    if (!mxa_is_converted(s) || wish_get(s, WT_MX_LFO, f, sizeof f) < (int)(4u * l + 4u))
        return mxr_stock(t, mxr_dep_rec[l]);
    return (u32)f[4u * l + 2u] << 8 | f[4u * l + 3u];
}

void mxr_first_set(u32 t, u32 l, u32 dep)
{
    u8 f[12];
    u32 s = mxr_sound(t);
    if (l > 2u || !s)
        return;
    if (!mxa_is_converted(s) || wish_get(s, WT_MX_LFO, f, sizeof f) != (int)sizeof f) {
        mxr_stock_set(t, mxr_dep_rec[l], dep);          /* not converted: DEP is its depth, as stock's */
        return;
    }
    f[4u * l + 2u] = (u8)(dep >> 8);
    f[4u * l + 3u] = (u8)dep;
    wish_put(s, WT_MX_LFO, f, sizeof f);
}

int mxr_is_mark(const u8 *e)
{
    return (e[0] & (MXR_MUTED | MXR_FIRST)) == (MXR_MUTED | MXR_FIRST);
}

int mxr_mark_at(const u8 *v, int n, u32 l)              /* LFO L's mark (its first route muted): its byte, -1 none */
{
    for (int i = 0; i + 4 <= n; i += 4)
        if (mxr_is_mark(v + i) && (v[i] & 3u) == l)
            return i;
    return -1;
}

int mxr_first_muted(u32 t, u32 l)                       /* the mark names the first route DEST is now (a DEST moved
                                                         * from outside is a new route: it plays, matrix.c mx_dmask) */
{
    u8 v[MXR_BUF];
    u32 s = mxr_dest(t, l);
    int at = l < 3u && s ? mxr_mark_at(v, mxr_get(t, v), l) : -1;
    return at >= 0 && v[at + 1] == s;
}

int mxr_ctrl_slot(u32 s)                                /* an LFO's control: never a route of the record */
{
    return (s >= 1u && s <= 24u) || (s >= 101u && s <= 108u);
}

int mxr_drop(u8 *v, int n, int at)                      /* the 4 bytes at AT removed -> bytes */
{
    for (int i = at; i + 4 < n; i++)
        v[i] = v[i + 4];
    return n - 4;
}

/* LFO L's first route muted (ON) or not: the record's mark. -> 1 changed, 0 nothing, -1 it cannot be (no first
 * route, or into an LFO's controls) or the record has no room */
int mxr_mute_first(u32 t, u32 l, int on)
{
    u8 v[MXR_BUF + 4];
    u32 s = mxr_dest(t, l);
    if (l > 2u || !s || mxr_ctrl_slot(s))
        return -1;
    int n = mxr_get(t, v), at = mxr_mark_at(v, n, l);
    if ((at >= 0 && v[at + 1] == s) == !!on)            /* (a mark of another DEST: not this route's) */
        return 0;
    if (on) {
        if (at < 0) {
            if (n + 4 > (int)MXR_BUF)
                return -1;
            at = n;
            n += 4;
        }
        u32 dep = mxr_first_dep(t, l);
        v[at] = (u8)(l | MXR_FIRST | MXR_MUTED);
        v[at + 1] = (u8)s;
        v[at + 2] = (u8)(dep >> 8);
        v[at + 3] = (u8)dep;
    } else
        n = mxr_drop(v, n, at);
    mxr_put(t, v, n);
    return 1;
}

/* LFO L's first route gone (DEST 0, its depth none, the mark dropped), then its next route of the record, if any,
 * takes its place (mxr_settle). (2026-11-19) DEP and its p-locks are the LFO's attenuverter: kept */
void mxr_drop_first(u32 t, u32 l)
{
    u8 v[MXR_BUF];
    if (l > 2u)
        return;
    int n = mxr_get(t, v), at = mxr_mark_at(v, n, l);
    if (at >= 0)
        mxr_put(t, v, mxr_drop(v, n, at));
    mxr_stock_set(t, mxr_dest_rec[l], 0);
    mxr_first_set(t, l, MXR_NONE);
    mxr_settle(t, l);
}

/* With LFO L's DEST free: its first route of the record (in the record's order) moves into DEST and DEP, its mute as
 * the mark; with none, a mark left alone goes. -> 1 when a route moved */
int mxr_settle(u32 t, u32 l)
{
    u8 v[MXR_BUF];
    if (l > 2u || mxr_dest(t, l))
        return 0;
    int n = mxr_get(t, v), at = mxr_mark_at(v, n, l);
    if (at >= 0)
        n = mxr_drop(v, n, at);
    for (int i = 0; i + 4 <= n; i += 4) {
        if (mxr_is_mark(v + i) || (v[i] & ~MXR_MUTED) != l || v[i + 1] < 25u || v[i + 1] > 100u)
            continue;
        u32 slot = v[i + 1], dep = (u32)v[i + 2] << 8 | v[i + 3], muted = v[i] & MXR_MUTED;
        if (muted) {                                    /* the mark in the route's place: the same bytes */
            v[i] = (u8)(l | MXR_FIRST | MXR_MUTED);
        } else
            n = mxr_drop(v, n, i);
        mxr_put(t, v, n);
        mxr_first_set(t, l, dep);
        mxr_stock_set(t, mxr_dest_rec[l], slot << 8);
        return 1;
    }
    if (at >= 0)
        mxr_put(t, v, n);
    return 0;
}

/* the routes of the LFOs' shared pool (MXR_POOL, 11): their DESTs and the record's LFO routes (a mark is not a route) */
u32 mxr_pool(u32 t)
{
    u8 v[MXR_BUF];
    int n = mxr_get(t, v);
    u32 c = 0;
    for (u32 l = 0; l < 3u; l++)
        c += mxr_dest(t, l) != 0u;
    for (int i = 0; i + 4 <= n; i += 4)
        c += !mxr_is_mark(v + i) && MXR_POOLED(v[i] & ~MXR_MUTED);
    return c;
}

/* the record's routes (marks left out): all of them, and the LFOs' */
u32 mxr_count(const u8 *v, int n, int lfo_only)
{
    u32 c = 0;
    for (int i = 0; i + 4 <= n; i += 4)
        if (!mxr_is_mark(v + i))
            c += !lfo_only || MXR_POOLED(v[i] & ~MXR_MUTED);
    return c;
}

/* --- the edits (2026-12-17): one set of rules for the DEST popup, the routes popup and MATRIX EDIT (mxedit.c) ----------
 *
 * The User, 2026-12-17: "one shared set". Before, each popup had its own copy, and the routes popup checked the LFOs'
 * pool alone: with an LFO's DEST free, routes into the inserts', FILTER 2's or SPREAD's knobs went to the record past
 * the 8 the frame hears (matrix.c mx_lay). Now every add is checked against the pool (11), the record's LFO routes (8),
 * an envelope's (4) and the record's (16), as the DEST popup did. Each edit answers a reason (routes.h MXE_*). */

/* -> 0, or why track T's routes cannot be edited from afar now (MATRIX EDIT: a record not read yet, or locked, would
 * take a first route's change but drop a record route's; the popups edit what they can, as before) */
u32 mxr_editable(u32 t)
{
    u32 f;
    if (t > 15u || !mxr_sound(t) || mxr_midi(t))
        return MXE_MIDI;
    f = mxr_rec_flags(t);
    return f & W_WANT ? MXE_WANT : f & W_LOCKED ? MXE_LOCKED : MXE_DONE;
}

static u32 put_why(int r)                               /* wish_put's answer -> a reason */
{
    return r >= 0 ? MXE_DONE : r == -2 ? MXE_WANT : r == -3 ? MXE_LOCKED : MXE_ROOM;
}

static int in_range(u32 d, u32 base, u32 n)
{
    return d >= base && d < base + n;
}

/* destination DEST offered to source SRC on track T -> 0, MXE_DEST or MXE_SELF. What either popup offers: an LFO's
 * control (1..24) on that LFO's stock DEST list and not its own (dest_pop.c build); a slot 25..100 that is a sound page's
 * parameter (routes_pop.c why_not) or on the source's list (dest_pop.c: an LFO's, ENV2's MOD SETUP list); an insert
 * knob its type routes (ins.c ROUTE_OK, MIX always); FILTER 2's places G .. DEL; SPREAD; ENV2's (LFO 4's) knobs, never
 * from source 4 itself */
u32 mxr_dest_ok(u32 t, u32 src, u32 dest)
{
    u32 e;
    if (src >= MXR_SRCS || !dest)
        return MXE_DEST;
    if (in_range(dest, MXR_E2_DEST, MXR_E2_N))
        return src == 4u ? MXE_SELF : MXE_DONE;
    if (in_range(dest, MXR_INS_DEST, MXR_INS_N))
        return ins_route_ok(t, dest - MXR_INS_DEST) ? MXE_DONE : MXE_DEST;
    if (in_range(dest, MXR_F2_DEST + 1u, MXR_F2_N - 2u) || dest == MXR_SP_DEST)
        return MXE_DONE;
    if (dest > 100u)
        return MXE_DEST;
    e = mxr_entry_at(t, dest);
    if (!e || e == NONE_REC || e == mxr_dest_rec[0] || e == mxr_dest_rec[1] || e == mxr_dest_rec[2])
        return MXE_DEST;
    if (dest <= 24u)
        return src < 3u && (dest - 1u) / 8u != src && mxr_lfo_offers(e, src) ? MXE_DONE : MXE_DEST;
    return mxr_rec_page(e) < SOUND_PAGES || mxr_lfo_offers(e, src) ? MXE_DONE : MXE_DEST;
}

/* the route SRC -> DEST on track T: 0 none, 1 the LFO's first route (DEST and DEP), 2 the record's at byte *AT; *MUTED,
 * *DEP its depth (MXR_NONE when none). The first one found, as both popups always looked */
int mxr_find(u32 t, u32 src, u32 dest, int *at, int *muted, u32 *dep)
{
    u8 v[MXR_BUF];
    *at = -1;
    *muted = 0;
    *dep = MXR_NONE;
    if (!dest || src >= MXR_SRCS)
        return 0;
    if (src < 3u && mxr_dest(t, src) == dest) {
        *muted = mxr_first_muted(t, src);
        *dep = mxr_first_dep(t, src);
        return 1;
    }
    int n = mxr_get(t, v);
    for (int i = 0; i + 4 <= n; i += 4)
        if (!mxr_is_mark(v + i) && (v[i] & ~MXR_MUTED) == src && v[i + 1] == dest) {
            *at = i;
            *muted = (v[i] & MXR_MUTED) != 0;
            *dep = (u32)v[i + 2] << 8 | v[i + 3];
            return 2;
        }
    return 0;
}

/* where a new route SRC -> DEST would go: MXR_K_FIRST (an LFO with its DEST free, a slot of the voice row), MXR_K_REC,
 * or -reason (full, an LFO's control while its DEST is in use, ENV2 into itself). The destination's offer is not
 * checked here (mxr_dest_ok: the popups list only what they offer) */
int mxr_add_kind(u32 t, u32 src, u32 dest)
{
    u8 v[MXR_BUF];
    u32 c = 0;
    if (src >= MXR_SRCS || !dest)
        return -(int)MXE_DEST;
    if (src == 4u && in_range(dest, MXR_E2_DEST, MXR_E2_N))
        return -(int)MXE_SELF;
    int n = mxr_get(t, v);
    if (MXR_POOLED(src)) {                              /* (2.2.0) a follower: the LFOs' pool, the record's routes only */
        if (mxr_pool(t) >= MXR_POOL)
            return -(int)MXE_FULL;
        if (src < 3u && !mxr_dest(t, src) && dest <= 100u)
            return MXR_K_FIRST;
        if (src >= MXR_FOL && dest <= 24u)
            return -(int)MXE_DEST;                      /* the record never routes into an LFO's controls */
        if (mxr_ctrl_slot(dest))
            return -(int)MXE_CTRL;
        if (mxr_count(v, n, 1) >= MXR_LFO)
            return -(int)MXE_FULL;
    } else {
        if (dest <= 24u)
            return -(int)MXE_DEST;                      /* the record never routes into an LFO's controls */
        for (int i = 0; i + 4 <= n; i += 4)
            c += !mxr_is_mark(v + i) && (v[i] & ~MXR_MUTED) == src;
        if (c >= MXR_ENV)
            return -(int)MXE_FULL;
    }
    if (mxr_count(v, n, 0) >= MXR_ROUTES || n + 4 > (int)MXR_BUF)
        return -(int)MXE_FULL;
    return MXR_K_REC;
}

static void settle_lfo(u32 t, u32 src)                  /* an LFO whose DEST is free takes its next route there */
{
    if (src < 3u)
        mxr_settle(t, src);
}

/* a new route SRC -> DEST at depth DEP (not MXR_NONE): an LFO's first route when its DEST is free (DEST and DEP, no mark
 * left from before: a stock unit plays it), else the record's, at its end */
u32 mxr_add(u32 t, u32 src, u32 dest, u32 dep)
{
    u8 v[MXR_BUF + 4];
    int at, muted, k;
    u32 d, why;
    if (mxr_midi(t))
        return MXE_MIDI;
    if (dep == MXR_NONE)
        return MXE_NOROUTE;                             /* a route at no depth is none */
    if (dep > MXR_DEP_TOP)
        dep = MXR_DEP_TOP;
    if (mxr_find(t, src, dest, &at, &muted, &d))
        return MXE_EXISTS;
    if ((k = mxr_add_kind(t, src, dest)) < 0)
        return (u32)-k;
    if (k == MXR_K_FIRST) {
        mxr_mute_first(t, src, 0);
        mxr_first_set(t, src, dep);
        mxr_stock_set(t, mxr_dest_rec[src], dest << 8);
        return MXE_DONE;
    }
    int n = mxr_get(t, v);
    v[n] = (u8)src;
    v[n + 1] = (u8)dest;
    v[n + 2] = (u8)(dep >> 8);
    v[n + 3] = (u8)dep;
    if ((why = put_why(mxr_put(t, v, n + 4))) != 0)
        return why;
    settle_lfo(t, src);
    return MXE_DONE;
}

/* the route's depth set to DEP; MXR_NONE removes it at once (the popups' knob turned to 0). A muted route stays muted */
u32 mxr_depth(u32 t, u32 src, u32 dest, u32 dep)
{
    u8 v[MXR_BUF];
    int at, muted, where;
    u32 d, why;
    if (mxr_midi(t))
        return MXE_MIDI;
    if (dep > MXR_DEP_TOP)
        dep = MXR_DEP_TOP;
    where = mxr_find(t, src, dest, &at, &muted, &d);
    if (!where)
        return MXE_NOROUTE;
    if (where == 1) {
        if (dep == MXR_NONE)
            mxr_drop_first(t, src);
        else
            mxr_first_set(t, src, dep);
    } else {
        int n = mxr_get(t, v);
        if (dep == MXR_NONE)
            n = mxr_drop(v, n, at);
        else {
            v[at + 2] = (u8)(dep >> 8);
            v[at + 3] = (u8)dep;
        }
        if ((why = put_why(mxr_put(t, v, n))) != 0)
            return why;
    }
    settle_lfo(t, src);
    return MXE_DONE;
}

/* a popup's knob or YES: the route's depth, or (none yet, DEP not 0) a new route */
u32 mxr_turn(u32 t, u32 src, u32 dest, u32 dep)
{
    int at, muted;
    u32 d;
    if (mxr_find(t, src, dest, &at, &muted, &d))
        return mxr_depth(t, src, dest, dep);
    return dep == MXR_NONE ? MXE_NOROUTE : mxr_add(t, src, dest, dep);
}

/* the route muted (ON) or not: a record route's MUTED, a first route's mark (DEST and DEP kept). A record route at
 * depth none is none (the routes popup's rule). *CHANGED 1 when something changed */
u32 mxr_mute(u32 t, u32 src, u32 dest, int on, int *changed)
{
    u8 v[MXR_BUF];
    int at, muted, where;
    u32 d, why;
    *changed = 0;
    if (mxr_midi(t))
        return MXE_MIDI;
    where = mxr_find(t, src, dest, &at, &muted, &d);
    if (!where || (where == 2 && d == MXR_NONE))      /* (a DEST at no depth is still the first route: the DEST popup
                                                         * lists it, and mutes it) */
        return MXE_NOROUTE;
    if (where == 1) {
        int r = mxr_mute_first(t, src, on);
        if (r < 0)
            return MXE_NOMUTE;
        *changed = r > 0;
    } else if (muted != !!on) {
        int n = mxr_get(t, v);
        v[at] = (u8)(on ? v[at] | MXR_MUTED : v[at] & ~MXR_MUTED);
        if ((why = put_why(mxr_put(t, v, n))) != 0)
            return why;
        *changed = 1;
    }
    settle_lfo(t, src);
    return MXE_DONE;
}

/* the route deleted: a first route as routes.c drops it (its next route of the record takes DEST and DEP; DEP and its
 * p-locks, the LFO's attenuverter, kept), a record route dropped */
u32 mxr_remove(u32 t, u32 src, u32 dest)
{
    u8 v[MXR_BUF];
    int at, muted, where;
    u32 d, why;
    if (mxr_midi(t))
        return MXE_MIDI;
    where = mxr_find(t, src, dest, &at, &muted, &d);
    if (!where)
        return MXE_NOROUTE;
    if (where == 1)
        mxr_drop_first(t, src);
    else if ((why = put_why(mxr_put(t, v, mxr_drop(v, mxr_get(t, v), at)))) != 0)
        return why;
    settle_lfo(t, src);
    return MXE_DONE;
}
