/* WISHES EDIT (link command 90) and WISHES NOTICE (91, a push): a host (the User's Mac app) reads and edits Wishes' own
 * values while the DN2 plays: FILTER 2, ENV2 / LFO 4, the FX 1/3 swaps and their stock amounts, the track's INSERT slot,
 * the send TYPEs and the Delay / Reverb page 2 (the User, 2026-12-17; docs/design/live-control/wishes-edit.md). OS 1.12.
 *
 * No REMOTE CONTROL (status 7 is never sent), never a lock (U3), no notice on the DN2's screen (U7). Two tasks, as 88
 * (csrc/matrix/mxedit.c). The MIDI task (link.c smp_rx -> we_rx) checks a request's static ranges, queues a SET (8 at
 * most, with the kit it was meant for; a SET of a track / area / item already queued takes its place, the older ticket
 * ends "superseded") and answers READ from the snapshot the UI pass made; it never reads a sound, a record or the
 * pages' arrays. The UI pass (page.c wr_poll -> we_poll, beside mxe_poll, only while no sample transfer runs) applies
 * up to four SETs a pass through the setter the DN2's own page calls, keeps each track's and the kit's generation, makes
 * the snapshot asked for and sends the notice. What crosses between them is copied with the interrupts off.
 *
 * Wire (big-endian u16s, as live control's): see the design doc §3.
 *   request: seq, 90, op, args
 *     0 READ    u8 track (255: the active one)
 *     1 SET     u8 track, u8 area, u8 item, u16 value, u8 base_gen (0xFF: no check)
 *     2 NOTICES u16 lease in s (0 off, 1..3600)
 *     3 RECALL  none: Total Recall as our own app sees it (csrc/recall/host.c; 2026-12-18)
 *   reply: seq, 0xDA, status (0 ok, 2 bad args, 5 ask again, 6 not now), data
 *   notice: seq, 0xDB, 0, ver, u16 changed tracks, u8 kit changed, 16 x u8 gen, u8 kit gen
 *
 * Every request renews the activity window (10 s) and, while NOTICES is on, its lease. The generations are kept only
 * while a host is active: idle, the UI pass costs one compare. */
#include "../wishes/wish.h"
#include "../matrix/routes.h"

#ifndef WE_HOST
#define D __attribute__((section(".data")))
#define FRAMES     (*(volatile u32 *)0x4058F8D4u)       /* 1,500 a second */
#define UI_TRACK   (*(volatile u8 *)0x42432A6Cu)
#define KIT_NOW    ((u32)(*(u8 *volatile *)0x800052A0u))
/* the kit's FX words: kit + 52 + 16 x 1163 + 2 x kit slot (measured in the 1.12 emulator, 2026-12-17: stock's setValue
 * on records 122 and 131 wrote kit + 0x4934 and kit + 0x4944, slots 40 and 48) */
#define KIT_FX(s)  (*(volatile u16 *)(KIT_NOW + 0x48E4u + 2u * (u32)(s)))
/* stock's knob path (rec.c, fxs.c filt_dry): the UI's owner, the record's parameter set on a track (the kit FX set for
 * records 122 / 131 on any track, measured), setValue(set, id, value << 8, track, rec 0, midi 0, announce 1) */
#define UI_OWNER   ((u32 (*)(void))0x4018AC5Au)
#define PARAM_SET  ((u32 (*)(u32, u32, u32))0x40041A40u)
#define SET_VALUE  ((u32 (*)(u32, u32, u32, u32, u32, u32, u32))0x40037326u)
static u32 stock_put(u32 t, u32 rid, u32 v)            /* -> 0, or 1 when no parameter set answers */
{
    u32 owner = UI_OWNER(), ps = owner ? PARAM_SET(owner, rid, t) : 0u;
    if (!ps)
        return 1u;
    SET_VALUE(ps, rid, v, t, 0, 0, 1);
    return 0u;
}
#else
#define D
extern u32 host_frames, host_kit;                       /* test/test_wedit_c.py */
extern u8 host_ui_track;
extern u16 host_kitfx[64];
extern u32 stock_put(u32 t, u32 rid, u32 v);
#define FRAMES     (*(volatile u32 *)&host_frames)
#define UI_TRACK   (*(volatile u8 *)&host_ui_track)
#define KIT_NOW    host_kit
#define KIT_FX(s)  host_kitfx[s]
#endif

#define VER        1u
#define OP_READ    0u
#define OP_SET     1u
#define OP_NOTICES 2u
#define OP_RECALL  3u
#define ST_ARGS    2u
#define ST_AGAIN   5u
#define ST_NOTNOW  6u
#define QN         8u                                   /* SETs queued at most */
#define PER_PASS   4u                                   /* SETs applied a UI pass at most */
#define RESULTS    8u
#define NO_GEN     0xFFu
#define GENS       255u                                 /* a generation runs 0..254 */
#define ACTIVE     15000u                               /* frames: 10 s after a request the generations are kept */
#define GAP        300u                                 /* frames: 200 ms between notices */
#define LEASE_MAX  3600u
#define PER_S      1500u
#define NO_TRACK   0xFFu
#define A_F2       0u                                   /* the areas */
#define A_ENV      1u
#define A_SWAP     2u
#define A_AMT      3u
#define A_INS      4u
#define A_KIT      5u
#define R_SUPER    16u                                  /* reasons of ours past routes.h's MXE_* (0..15) */
#define R_PREVIEW  17u
#define R_STOCK    18u
#define F2_N       20u                                  /* filter2/f2.h V_N */
#define F2_TYPES   12u
#define ENV_N      8u
#define INS_RD     11u
#define FXP_RD     17u
#define SNAP_N     86u                                  /* READ's data from byte 2 (track) to the end */
#define S_QUEUED   4u                                   /* ... its places filled when READ answers */
#define S_RESULTS  5u
#define S_FLAGS    3u
#define S_FLAGS2   85u
#define F_NOTICES  0x01u                                /* flags 2 */
#define F_LFO4     0x02u

extern int smp_er_req, smp_er_state;                    /* erase.c: ERASE MOD DATA asked for, running */
extern int smp_overlay_dirty;
extern u32 trc_rx(u32 n, u8 *rp, u32 r, u8 *st);       /* recall/host.c */
extern u32 lc_irq_off(void);
extern void lc_irq_on(u32 sr);
extern u32 lc_push(u8 *body, u32 n);                    /* live.c: a push from the UI task, 0 no room now */
/* the pages' own setters and readers */
extern const u8 f2_g_top[F2_TYPES];                     /* filter2/f2.c */
extern void f2_get(u32 s, u8 *v);
extern int f2_put(u32 s, const u8 *v);
extern int f2_sel_row(int t);
extern int f2_sel_pick(int t, int row);
extern void env2_get(u32 sound, u8 *v);                 /* matrix/env2_page.c */
extern int env2_lfo4(u32 t);
extern u32 env2_host_set(u32 t, u32 b, u32 v);
extern u32 fxs_host_pick(u32 t, u32 k, u32 y);          /* fxswap/fxs.c */
extern u32 fxs_list_track(void);
extern u32 ins_host_set(u32 t, u32 f, u32 v);           /* inserts/ins.c */
extern void ins_host_read(u32 t, u8 *out);
extern u32 fxp_host_set(u32 item, u32 v);               /* fxpage/fxp.c */
extern void fxp_host_read(u8 *out);
extern u32 msel_list_track(void);                       /* msel/msel.c */
extern u32 pt_track(void);                              /* livectl/preset.c */

struct we_edit {
    u32 kit;
    u16 value;
    u8 track, area, item, gen, ticket, pad;
};

static const u16 AMT_REC[3] = {301, 304, 302};          /* FX 1/3's BR, OVER, SRR (fxs.c rid_of) */
static const u8 KIT_REC[3] = {0, 122, 131}, KIT_SLOT[3] = {0, 40, 48};   /* area 5 items 1, 2: Delay, Reverb TYPE */

static struct we_edit q[QN] D;
static u32 q_head D = 0, q_tail D = 0;
static u8 taking D = 0;                                 /* the UI pass holds a copy of the head: never replaced */
static u8 ticket D = 0;
static u8 results[2u * RESULTS] D;                      /* {ticket, reason}, newest first */
static u8 snap[SNAP_N] D;                               /* the UI pass's READ, the track in snap[0] */
static u8 snap_ok D = 0;
static u8 gen[16] D, kgen D = 0;
static u32 sig[16] D, recsig[16] D, ksig D = 0;
static u8 own[16] D, base[16] D, kown D = NO_GEN, kbase D = 0;   /* a run of our own edits: the gen made, the one begun on */
static u32 seen_edits D = 0, seen_kit D = 0;
static u32 live_until D = 0;                            /* FRAMES: generations kept until then */
static u32 lease_until D = 0, lease_len D = 0;          /* NOTICES: on until then; its length */
static u32 notice_at D = 0;
static u16 pend D = 0;                                  /* tracks changed since the last notice */
static u8 kpend D = 0;
static u8 want D = NO_TRACK;                            /* READ asked for this track's snapshot */
static u8 started D = 0;
/* counters (the emulator's checks) */
u32 we_reqs D = 0, we_queued D = 0, we_applied D = 0, we_done D = 0, we_notices D = 0, we_waits D = 0, we_scans D = 0,
    we_supers D = 0;

static u32 be16(const u8 *p)
{
    return (u32)p[0] << 8 | p[1];
}

static int after(u32 a, u32 b)                          /* frame A is after B (wrapping) */
{
    return (int)(a - b) > 0;
}

static int erasing(void)
{
    return smp_er_req || smp_er_state == 1 || smp_er_state == 2;
}

static void push_result(u32 tk, u32 why)               /* the interrupts off */
{
    for (u32 k = 2u * RESULTS - 1u; k >= 2u; k--)
        results[k] = results[k - 2u];
    results[0] = (u8)tk;
    results[1] = (u8)why;
}

/* --- the MIDI task ------------------------------------------------------------------------------------------- */
static void renew(void)
{
    u32 now = FRAMES;
    live_until = now + ACTIVE;
    if (lease_len)
        lease_until = now + lease_len;
}

static u32 read_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 t = n >= 5u ? rq[4] : NO_TRACK - 1u, at = r;
    if (t == NO_TRACK)
        t = UI_TRACK & 15u;
    if (t > 15u) {
        *st = ST_ARGS;
        return r;
    }
    u32 sr = lc_irq_off();
    if (!started || !snap_ok || snap[0] != t || snap[1] != gen[t] || snap[2] != kgen) {
        want = (u8)t;
        lc_irq_on(sr);
        we_waits++;
        *st = ST_AGAIN;                                 /* the UI pass makes it: ask again */
        return r;
    }
    rp[at++] = VER;
    rp[at++] = OP_READ;
    for (u32 k = 0; k < SNAP_N; k++)
        rp[at++] = snap[k];
    rp[r + 2u + S_QUEUED] = (u8)(q_tail - q_head);      /* queued, now */
    for (u32 k = 0; k < 2u * RESULTS; k++)              /* the results, now */
        rp[r + 2u + S_RESULTS + k] = results[k];
    if (lease_len && after(lease_until, FRAMES))
        rp[r + 2u + S_FLAGS2] |= F_NOTICES;
    lc_irq_on(sr);
    return at;
}

static u32 notices_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (n < 6u || be16(rq + 4) > LEASE_MAX) {
        *st = ST_ARGS;
        return r;
    }
    u32 s = be16(rq + 4), sr = lc_irq_off();
    lease_len = s * PER_S;
    lease_until = FRAMES + lease_len;
    notice_at = FRAMES - GAP - 1u;                      /* the first notice at the next pass */
    if (s) {
        pend = 0xFFFFu;                                 /* the first notice: every track and the kit */
        kpend = 1;
    }
    lc_irq_on(sr);
    rp[r++] = VER;
    rp[r++] = OP_NOTICES;
    rp[r++] = (u8)(s >> 8);
    rp[r++] = (u8)s;
    rp[r++] = s != 0u;
    return r;
}

/* area A's item I with value V inside its static range (the ones that depend on the type or mode: the UI pass's) */
static int static_ok(u32 a, u32 i, u32 v)
{
    if (a == A_F2) {
        if (i > 18u || i == 9u)
            return 0;
        u32 top = i == 0u ? F2_TYPES - 1u : i == 3u ? 100u : i == 8u ? 0x7F00u : (i == 6u || i == 15u || i == 18u) ? 1u : 127u;
        return v <= top;
    }
    if (a == A_ENV)
        return i < ENV_N && v <= (i == 6u ? 2u : 127u);
    if (a == A_SWAP)
        return i < 3u && v <= 16u;
    if (a == A_AMT)
        return i < 3u && v <= 127u;
    if (a == A_INS) {
        u32 f = i & 15u;
        if (i >> 4 || f > 9u)
            return 0;                                   /* slot 1 (gone since 2026-11-28) and fields past PGAIN */
        return f == 0u ? v <= 16u : f == 9u ? v >= 32u && v <= 95u : v <= 127u;
    }
    if (a == A_KIT) {
        if (i <= 2u)
            return v <= (i == 2u ? 2u : 1u);
        return ((i >= 9u && i <= 12u) || (i >= 16u && i <= 18u)) && v <= 127u;
    }
    return 0;
}

static u32 set_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    struct we_edit e;
    if (n < 10u) {
        *st = ST_ARGS;
        return r;
    }
    e.area = rq[5];
    e.item = rq[6];
    e.value = (u16)be16(rq + 7);
    e.gen = rq[9];
    e.track = e.area == A_KIT ? NO_TRACK : rq[4] == NO_TRACK ? (u8)(UI_TRACK & 15u) : rq[4];
    e.pad = 0;
    if ((e.area != A_KIT && e.track > 15u) || !static_ok(e.area, e.item, e.value) || (e.gen >= GENS && e.gen != NO_GEN)) {
        *st = ST_ARGS;
        return r;
    }
    if (erasing()) {
        *st = ST_NOTNOW;
        return r;
    }
    e.kit = KIT_NOW;
    u32 sr = lc_irq_off(), at = q_tail;
    for (u32 k = q_head + taking; k != q_tail; k++) {   /* the same knob queued: this SET takes its place */
        struct we_edit *o = &q[k % QN];
        if (o->track == e.track && o->area == e.area && o->item == e.item) {
            push_result(o->ticket, R_SUPER);
            we_supers++;
            at = k;
            break;
        }
    }
    if (at == q_tail && q_tail - q_head >= QN) {
        lc_irq_on(sr);
        *st = ST_AGAIN;
        return r;
    }
    if (++ticket == 0)
        ticket = 1;
    e.ticket = ticket;
    q[at % QN] = e;
    if (at == q_tail)
        q_tail++;
    u32 queued = q_tail - q_head;
    lc_irq_on(sr);
    we_queued++;
    rp[r++] = VER;
    rp[r++] = OP_SET;
    rp[r++] = e.ticket;
    rp[r++] = (u8)queued;
    rp[r++] = e.track;
    return r;
}

/* link.c smp_rx: command 90 (RQ, N bytes: seq, cmd, op, args) -> the reply's length in RP, its status in *ST */
u32 we_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4u ? rq[3] : 0xFFu;
    we_reqs++;
#ifndef WE_HOST
    if (op == OP_RECALL)
        return trc_rx(n, rp, r, st);            /* (no edit of an area: the activity window stays as it is) */
#endif
    if (op > OP_NOTICES) {
        *st = ST_ARGS;
        return r;
    }
    renew();
    if (op == OP_READ)
        return read_rx(rq, n, rp, r, st);
    if (op == OP_NOTICES)
        return notices_rx(rq, n, rp, r, st);
    return set_rx(rq, n, rp, r, st);
}

/* --- the UI pass ----------------------------------------------------------------------------------------------- */
static u32 mix(u32 h, u32 v)                            /* FNV-1a, a word at a time */
{
    return (h ^ v) * 16777619u;
}

static u32 mix_bytes(u32 h, const u8 *b, u32 n)
{
    for (u32 i = 0; i < n; i++)
        h = mix(h, b[i]);
    return h;
}

static u32 rec_sig(u32 t)                               /* track T's record side: FILTER 2, ENV2 / LFO 4, the swaps */
{
    u8 b[F2_N];
    u32 s = mxr_sound(t), h = 2166136261u;
    if (!s)
        return h;
    f2_get(s, b);
    h = mix_bytes(h, b, F2_N);
    env2_get(s, b);
    h = mix_bytes(h, b, ENV_N);
    int n = wish_get(s, WT_FX1, b, 3u);
    h = mix_bytes(mix(h, (u32)n), b, n == 3 ? 3u : 0u);
    return mix(h, mxr_rec_flags(t));
}

static u32 cell_sig(u32 t)                              /* ... and every pass: the stock amounts, the insert slot */
{
    u8 b[INS_RD];
    u32 h = recsig[t];
    for (u32 k = 0; k < 3u; k++)
        h = mix(h, mxr_stock(t, AMT_REC[k]));
    ins_host_read(t, b);
    return mix_bytes(h, b, INS_RD);
}

static u32 kit_sig(void)                                /* the kit's: the Chorus TYPE, Delay / Reverb TYPE, page 2 */
{
    u8 b[FXP_RD];
    fxp_host_read(b);
    u32 h = mix_bytes(2166136261u, b, FXP_RD);
    return KIT_NOW ? mix(mix(h, KIT_FX(KIT_SLOT[1])), KIT_FX(KIT_SLOT[2])) : h;
}

static u8 next_gen(u8 old, int mine, u8 *ow, u8 *bs)    /* a generation moved; a run of our own edits keeps its base */
{
    u8 g = (u8)((old + 1u) % GENS);
    if (mine) {
        if (*ow != old)
            *bs = old;
        *ow = g;
    } else
        *ow = NO_GEN;
    return g;
}

/* the tracks whose values changed since the last look: their generations move -> the mask; the kit's into *KCH. MINE,
 * KMINE: what this pass's own edits changed */
static u32 detect(u32 mine, int kmine, u8 *kch)
{
    u32 kit = KIT_NOW, changed = 0;
    if (kit != seen_kit || wish_edits != seen_edits) {
        seen_kit = kit;
        seen_edits = wish_edits;
        we_scans++;
        for (u32 t = 0; t < 16u; t++)
            recsig[t] = rec_sig(t);
    }
    for (u32 t = 0; t < 16u; t++) {
        u32 h = cell_sig(t);
        if (h == sig[t])
            continue;
        sig[t] = h;
        gen[t] = next_gen(gen[t], (int)(mine >> t & 1u), &own[t], &base[t]);
        changed |= 1u << t;
    }
    u32 k = kit_sig();
    if (k != ksig) {
        ksig = k;
        kgen = next_gen(kgen, kmine, &kown, &kbase);
        *kch = 1;
    }
    return changed;
}

static int stale(u32 g, u8 now, u8 ow, u8 bs)
{
    return g != NO_GEN && g != now && !(now == ow && g == bs);
}

static u32 put_why(int r)                               /* wish_put's answer -> a reason (routes.c's) */
{
    return r >= 0 ? MXE_DONE : r == -2 ? MXE_WANT : r == -3 ? MXE_LOCKED : MXE_ROOM;
}

static u32 apply_f2(u32 t, u32 i, u32 v)
{
    u8 b[F2_N];
    u32 s = mxr_sound(t);
    if (i == 0u) {                                      /* TYPE: FILTER 2 SEL's pick */
        if ((u32)f2_sel_row((int)t) == v)
            return MXE_DONE;
        f2_sel_pick((int)t, (int)v);
        return (u32)f2_sel_row((int)t) == v ? MXE_DONE : MXE_ROOM;
    }
    f2_get(s, b);
    u32 type = b[0] < F2_TYPES ? b[0] : 0u;
    if (i == 1u && v > f2_g_top[type])
        return MXE_DEST;                                /* (2: not offered now) G over the type's top */
    if (i == 8u ? ((u32)b[8] << 8 | b[9]) == v : b[i] == v)
        return MXE_DONE;
    if (i == 8u) {
        b[8] = (u8)(v >> 8);
        b[9] = (u8)v;
    } else
        b[i] = (u8)v;
    u32 why = put_why(f2_put(s, b));
    if (why == MXE_DONE)
        smp_overlay_dirty = 1;
    return why;
}

static u32 apply_stock(u32 t, u32 rid, u32 v, int kit_slot)
{
    u32 now = kit_slot >= 0 ? KIT_FX(kit_slot) >> 8 : mxr_stock(t, rid) >> 8;
    if (now == v)
        return MXE_DONE;
    if (stock_put(t, rid, v << 8))
        return R_STOCK;
    now = kit_slot >= 0 ? KIT_FX(kit_slot) >> 8 : mxr_stock(t, rid) >> 8;
    if (now != v)
        return R_STOCK;
    smp_overlay_dirty = 1;
    return MXE_DONE;
}

static u32 apply_kit(const struct we_edit *e)
{
    if (stale(e->gen, kgen, kown, kbase))
        return MXE_STALE;
    if (e->item == 1u || e->item == 2u)
        return apply_stock(UI_TRACK & 15u, KIT_REC[e->item], e->value, KIT_SLOT[e->item]);
    return fxp_host_set(e->item, e->value);
}

static u32 apply(const struct we_edit *e)               /* -> the reason */
{
    u32 t = e->track, a = e->area, f;
    if (e->kit != KIT_NOW)
        return MXE_DROPPED;
    if (erasing())
        return MXE_NOTNOW;
    if (a == A_KIT)
        return apply_kit(e);
    if (!mxr_sound(t) || mxr_midi(t))
        return MXE_MIDI;
    if (msel_list_track() == t || fxs_list_track() == t)
        return MXE_POPUP;                               /* (U4: a DN2 list open on the track keeps control) */
    if (a <= A_AMT && pt_track() == t)
        return R_PREVIEW;
    if (a <= A_SWAP && (f = mxr_rec_flags(t)) != 0u)
        return f & W_WANT ? MXE_WANT : MXE_LOCKED;
    if (stale(e->gen, gen[t], own[t], base[t]))
        return MXE_STALE;
    if (a == A_F2)
        return apply_f2(t, e->item, e->value);
    if (a == A_ENV)
        return env2_host_set(t, e->item, e->value);
    if (a == A_SWAP)
        return fxs_host_pick(t, e->item, e->value);
    if (a == A_AMT)
        return apply_stock(t, AMT_REC[e->item], e->value, -1);
    return ins_host_set(t, e->item & 15u, e->value);
}

static u32 apply_queued(int *kmine)                     /* -> the tracks edited */
{
    u32 mine = 0;
    for (u32 k = 0; k < PER_PASS; k++) {
        struct we_edit e;
        u32 sr = lc_irq_off();
        if (q_head == q_tail) {
            lc_irq_on(sr);
            break;
        }
        e = q[q_head % QN];
        taking = 1;
        lc_irq_on(sr);
        u32 why = apply(&e);
        sr = lc_irq_off();
        push_result(e.ticket, why);
        if (why == MXE_DONE && snap_ok) {               /* the snapshot holds the values before this edit and its */
            snap_ok = 0;                                /* generation moves only in detect: READ asks again until */
            if (want == NO_TRACK)                       /* this pass has made the new one */
                want = snap[0];
        }
        q_head++;                                       /* taken after its result, so READ's queued never misses it */
        taking = 0;
        lc_irq_on(sr);
        we_applied++;
        if (why == MXE_DONE) {
            we_done++;
            if (e.area == A_KIT)
                *kmine = 1;
            else
                mine |= 1u << e.track;
        }
    }
    return mine;
}

static u32 flags_of(u32 t)                              /* READ's byte 5 */
{
    u8 b[96];
    u32 s = mxr_sound(t), x = 0, f = mxr_rec_flags(t);
    if (s) {
        x |= wish_get(s, WT_FLT2, b, sizeof b) >= (int)F2_N ? 0x01u : 0u;
        x |= wish_get(s, WT_MX_ENV, b, ENV_N) == (int)ENV_N ? 0x02u : 0u;
        x |= wish_get(s, WT_FX1, b, 3u) == 3 ? 0x04u : 0u;
    }
    x |= !s || mxr_midi(t) ? 0x08u : 0u;
    x |= f & W_WANT ? 0x10u : 0u;
    x |= f & W_LOCKED ? 0x20u : 0u;
    x |= msel_list_track() == t || fxs_list_track() == t ? 0x40u : 0u;
    x |= pt_track() == t ? 0x80u : 0u;
    return x;
}

static void snap_make(u32 t, u8 *b)                     /* READ's data from its byte 2 (track) */
{
    u32 s = mxr_sound(t);
    for (u32 k = 0; k < SNAP_N; k++)
        b[k] = 0;
    b[0] = (u8)t;
    b[1] = gen[t];
    b[2] = kgen;
    b[S_FLAGS] = (u8)flags_of(t);
    if (s) {
        f2_get(s, b + 21);
        env2_get(s, b + 41);
    }
    u8 x[FXP_RD];
    if (s && wish_get(s, WT_FX1, x, 3u) == 3)          /* the picks as the record holds them (fxs_poll's copy may lag a pass) */
        for (u32 k = 0; k < 3u; k++)
            b[49u + k] = x[k];
    for (u32 k = 0; k < 3u; k++)
        b[52u + k] = (u8)(mxr_stock(t, AMT_REC[k]) >> 8);
    ins_host_read(t, b + 55);
    fxp_host_read(x);                                   /* the Chorus TYPE, then page 2's sixteen */
    b[66] = x[0];
    for (u32 k = 0; k < 16u; k++)
        b[69u + k] = x[1u + k];
    b[67] = KIT_NOW ? (u8)(KIT_FX(KIT_SLOT[1]) >> 8) : 0u;
    b[68] = KIT_NOW ? (u8)(KIT_FX(KIT_SLOT[2]) >> 8) : 0u;
    b[S_FLAGS2] = env2_lfo4(t) ? F_LFO4 : 0u;
}

static void snap_refresh(void)
{
    u8 b[SNAP_N];
    u32 t = want != NO_TRACK ? want : snap_ok ? snap[0] : NO_TRACK;
    if (t > 15u)
        return;
    if (want == NO_TRACK && snap[1] == gen[t] && snap[2] == kgen) {
        u8 f = (u8)flags_of(t);                         /* a list or a preview moves no generation: its flags anew */
        u32 sr = lc_irq_off();
        snap[S_FLAGS] = f;
        lc_irq_on(sr);
        return;
    }
    snap_make(t, b);
    u32 sr = lc_irq_off();
    for (u32 k = 0; k < SNAP_N; k++)
        snap[k] = b[k];
    snap_ok = 1;
    if (want == t)
        want = NO_TRACK;
    lc_irq_on(sr);
}

static void notice(u32 now)
{
    u8 body[8u + 16u + 1u];
    if ((!pend && !kpend) || !lease_len || !after(lease_until, now) || !after(now, notice_at + GAP))
        return;
    body[0] = body[1] = 0;                              /* (lc_push's: the shared push sequence) */
    body[2] = 0xDB;
    body[3] = 0;
    body[4] = VER;
    body[5] = (u8)(pend >> 8);
    body[6] = (u8)pend;
    body[7] = kpend;
    for (u32 t = 0; t < 16u; t++)
        body[8u + t] = gen[t];
    body[24] = kgen;
    if (lc_push(body, sizeof body)) {                   /* no room now: the next pass tries again */
        pend = 0;
        kpend = 0;
        notice_at = now;
        we_notices++;
    }
}

/* page.c wr_poll, every UI pass while no sample transfer runs, beside mxe_poll */
void we_poll(void)
{
    u32 now = FRAMES;
    int noticing = lease_len && after(lease_until, now);
    if (!after(live_until, now) && !noticing && q_head == q_tail && want == NO_TRACK) {
        started = 0;                                    /* idle: the generations are made again when a host comes */
        return;
    }
    if (!started) {                                     /* a host came: every track looked at anew */
        seen_kit = ~KIT_NOW;
        for (u32 t = 0; t < 16u; t++)
            own[t] = NO_GEN;
        kown = NO_GEN;
        started = 1;
        snap_ok = 0;
    }
    u8 kch = 0;
    int kmine = 0;
    u32 changed = detect(0, 0, &kch);
    u32 mine = apply_queued(&kmine);
    if (mine || kmine)
        changed |= detect(mine, kmine, &kch);           /* (a setter's wish_put moved wish_edits: the records read again) */
    pend |= (u16)changed;
    kpend |= kch;
    snap_refresh();
    notice(now);
}

#ifdef WE_HOST
void we_host_reset(void)                                /* test/test_wedit_c.py: a fresh start */
{
    q_head = q_tail = 0;
    taking = 0;
    ticket = 0;
    for (u32 k = 0; k < 2u * RESULTS; k++)
        results[k] = 0;
    snap_ok = 0;
    for (u32 t = 0; t < 16u; t++)
        gen[t] = own[t] = base[t] = 0, sig[t] = recsig[t] = 0;
    kgen = kbase = 0;
    kown = NO_GEN;
    ksig = 0;
    seen_edits = seen_kit = live_until = lease_until = lease_len = notice_at = 0;
    pend = 0;
    kpend = 0;
    want = NO_TRACK;
    started = 0;
    we_reqs = we_queued = we_applied = we_done = we_notices = we_waits = we_scans = we_supers = 0;
}
#endif
