/* MATRIX EDIT (link command 88) and MATRIX NOTICE (89, a push): a host (the User's Mac app) reads and edits a track's
 * modulation routes while the DN2 plays (the User, 2026-12-17; docs/design/modulation/matrix-edit.md). OS 1.12.
 *
 * No REMOTE CONTROL (status 7 is never sent). The sources are ours only: 0..2 LFO1-3, 3 ENV1, 4 ENV2 (LFO 4 on a track
 * whose ENV2 is OFF). A route is (source, destination), the record's code: an LFO's first route is its DEST and DEP,
 * the others are the record's (routes.c). The edits are the popups' own, with the same rules (routes.c mxr_add,
 * mxr_depth, mxr_mute, mxr_remove, mxr_dest_ok: one set, the User).
 *
 * Two tasks. The MIDI task (link.c smp_rx -> mxe_rx) only checks a request's ranges, queues an edit (8 at most, with
 * the kit it was meant for) and answers a LIST from the snapshot the UI pass made; it never reads the record or a sound.
 * The UI pass (page.c wr_poll -> mxe_poll, before mx_poll lays the routes out, only while no sample transfer runs)
 * applies up to four queued edits a pass, keeps each track's generation (a change of any track's routes, by anyone:
 * the popups, a load, a kit change, a remote edit, moves it), makes the snapshot asked for, and sends the notice.
 * What crosses between them is copied with the interrupts off (a few dozen bytes).
 *
 * Wire (big-endian u16s, as live control's):
 *   request: seq, 88, op, args
 *     0 LIST    u8 track (255: the active one)
 *     1 ADD     u8 track, u8 src, u8 dest, u16 depth (0..0x7FFE, not 0x4000), u8 base_gen (0xFF: no check)
 *     2 DEPTH   u8 track, u8 src, u8 dest, u16 depth (0x4000 removes), u8 base_gen
 *     3 MUTE    u8 track, u8 src, u8 dest, u8 on (0, 1), u8 base_gen
 *     4 REMOVE  u8 track, u8 src, u8 dest, u8 base_gen
 *     5 NOTICES u16 lease in s (0 off, 1..3600)
 *   reply: seq, 0xD8, status (0 ok, 2 bad args, 5 ask again, 6 not now), data
 *     an edit: ver, op, ticket (1..255), queued, track. The result comes with LIST (the last 8, newest first).
 *     LIST: ver, op, track, gen, flags, queued, pool (/11), LFO record routes (/8), ENV1's (/4), ENV2's (/4),
 *           8 x {ticket, reason}, n, n x {src | 0x80 muted | 0x40 first | 0x20 silent, dest, u16 depth}
 *     NOTICES: ver, op, u16 lease left (s), u8 on
 *   notice (a push while NOTICES is on, at most one per 200 ms): seq, 0xD9, 0, ver, u16 changed tracks, 16 x u8 gen
 *
 * Every request renews the activity window (10 s) and, while NOTICES is on, its lease. The generations are kept only
 * while a host is active: nothing of this runs in the UI pass otherwise but one compare. */
#include "../wishes/wish.h"
#include "routes.h"

#ifndef MXE_HOST
#define D
#define FRAMES     (*(volatile u32 *)0x4058F8D4u)       /* 1,500 a second */
#define UI_TRACK   (*(volatile u8 *)0x42432A6Cu)
#define KIT_NOW    ((u32)(*(u8 *volatile *)0x800052A0u))
#else
#define D
extern u32 host_frames, host_kit;                       /* test/test_mxedit_c.py */
extern u8 host_ui_track;
#define FRAMES     (*(volatile u32 *)&host_frames)
#define UI_TRACK   (*(volatile u8 *)&host_ui_track)
#define KIT_NOW    host_kit
#endif

#define VER        1u
#define OP_LIST    0u
#define OP_ADD     1u
#define OP_DEPTH   2u
#define OP_MUTE    3u
#define OP_REMOVE  4u
#define OP_NOTICES 5u
#define ST_ARGS    2u
#define ST_AGAIN   5u
#define ST_NOTNOW  6u
#define QN         8u                                   /* edits queued at most */
#define PER_PASS   4u                                   /* edits applied a UI pass at most */
#define RESULTS    8u
#define NO_GEN     0xFFu
#define GENS       255u                                 /* a generation runs 0..254 */
#define ACTIVE     15000u                               /* frames: 10 s after a request the generations are kept */
#define GAP        300u                                 /* frames: 200 ms between notices */
#define LEASE_MAX  3600u
#define PER_S      1500u
#define NO_TRACK   0xFFu
#define F_LFO4     0x01u                                /* LIST flags */
#define F_NOEDIT   0x02u
#define F_WANT     0x04u
#define F_LOCKED   0x08u
#define F_POPUP    0x10u
#define F_CONV     0x20u
#define F_NOTICES  0x40u
#define R_FIRST    0x40u                                /* a route's source byte */
#define R_SILENT   0x20u
#define SNAP_MAX   (4u * (MXR_REC + 3u))                /* 104: the record's routes, three first routes */
#define LIST_HEAD  27u

extern int smp_er_req, smp_er_state;                    /* erase.c: ERASE MOD DATA asked for, running */
extern int env2_lfo4(u32 t);                            /* env2_page.c: track T's ENV2 OFF, its LFO 4 on */
extern int mxa_is_converted(u32 sound);                 /* atten.c */
extern u32 ldp_track(void), mxp_track(void);            /* dest_pop.c, routes_pop.c: the track of the popup up, 0xFF */
extern u32 lc_irq_off(void);
extern void lc_irq_on(u32 sr);
extern u32 lc_push(u8 *body, u32 n);                    /* live.c: a push from the UI task, 0 no room now */

struct mxe_edit {
    u32 kit;
    u16 dep;
    u8 op, track, src, dest, on, gen, ticket, pad[3];
};

struct mxe_snap {                                       /* LIST's data from byte 2 (track) to the end, as sent */
    u8 ok, len, pad[2];
    u8 b[LIST_HEAD - 2u + SNAP_MAX];
};

/* the queue: the MIDI task writes it at the tail, the UI pass takes at the head (both under lc_irq_off) */
static struct mxe_edit q[QN] D;
static u32 q_head D = 0, q_tail D = 0;
static u8 ticket D = 0;
static u8 results[2u * RESULTS] D;                      /* {ticket, reason}, newest first */
static struct mxe_snap snap D;                          /* the UI pass's, the track in b[0] */
static u8 gen[16] D;
static u32 sig[16] D, recsig[16] D;
static u8 own[16] D, base[16] D;                        /* a run of our own edits: the gen they made, the one they began on */
static u32 seen_edits D = 0, seen_kit D = 0;
static u32 live_until D = 0;                            /* FRAMES: generations kept until then */
static u32 lease_until D = 0, lease_len D = 0;          /* NOTICES: on until then; its length */
static u32 notice_at D = 0;
static u16 pend D = 0;                                  /* tracks changed since the last notice */
static u8 want D = NO_TRACK;                            /* LIST asked for this track's snapshot */
static u8 started D = 0;
/* counters (the emulator's checks) */
u32 mxe_reqs D = 0, mxe_queued D = 0, mxe_applied D = 0, mxe_notices D = 0, mxe_waits D = 0, mxe_scans D = 0;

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

static u32 popup_on(u32 t)
{
    return ldp_track() == t || mxp_track() == t;
}

/* --- the MIDI task ------------------------------------------------------------------------------------------- */
static void renew(void)
{
    u32 now = FRAMES;
    live_until = now + ACTIVE;
    if (lease_len)
        lease_until = now + lease_len;
}

static u32 list_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 t = n >= 5u ? rq[4] : NO_TRACK - 1u, at = r;
    if (t == NO_TRACK)
        t = UI_TRACK & 15u;
    if (t > 15u) {
        *st = ST_ARGS;
        return r;
    }
    u32 sr = lc_irq_off();
    if (!started || !snap.ok || snap.b[0] != t || snap.b[1] != gen[t]) {
        want = (u8)t;
        lc_irq_on(sr);
        mxe_waits++;
        *st = ST_AGAIN;                                 /* the UI pass makes it: ask again */
        return r;
    }
    rp[at++] = VER;
    rp[at++] = OP_LIST;
    for (u32 k = 0; k < snap.len; k++)
        rp[at++] = snap.b[k];
    rp[r + 5u] = (u8)(q_tail - q_head);                 /* queued, now */
    for (u32 k = 0; k < 2u * RESULTS; k++)              /* the results, now */
        rp[r + 10u + k] = results[k];
    if (lease_len && after(lease_until, FRAMES))
        rp[r + 4u] |= F_NOTICES;
    if (popup_on(t))
        rp[r + 4u] |= F_POPUP;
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
    if (s)
        pend = 0xFFFFu;                                 /* the first notice: every track's generation */
    lc_irq_on(sr);
    rp[r++] = VER;
    rp[r++] = OP_NOTICES;
    rp[r++] = (u8)(s >> 8);
    rp[r++] = (u8)s;
    rp[r++] = s != 0u;
    return r;
}

/* an edit's arguments -> 1 when in range (the destination's offer is the UI pass's: mxr_dest_ok) */
static int edit_args(u32 op, const u8 *rq, u32 n, struct mxe_edit *e)
{
    static const u8 len[5] = {0, 10, 10, 9, 8};         /* body bytes: seq, cmd, op, args */
    if (n < len[op])
        return 0;
    e->op = (u8)op;
    e->track = rq[4];
    e->src = rq[5];
    e->dest = rq[6];
    e->dep = MXR_NONE;
    e->on = 0;
    if (op == OP_ADD || op == OP_DEPTH) {
        e->dep = (u16)be16(rq + 7);
        e->gen = rq[9];
    } else if (op == OP_MUTE) {
        e->on = rq[7];
        e->gen = rq[8];
    } else
        e->gen = rq[7];
    if (e->track == NO_TRACK)
        e->track = UI_TRACK & 15u;
    return e->track < 16u && e->src < MXR_SRCS && e->dest && e->on <= 1u && e->dep <= MXR_DEP_TOP
           && !(op == OP_ADD && e->dep == MXR_NONE) && (e->gen < GENS || e->gen == NO_GEN);
}

static u32 edit_rx(u32 op, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    struct mxe_edit e;
    if (!edit_args(op, rq, n, &e)) {
        *st = ST_ARGS;
        return r;
    }
    if (erasing()) {
        *st = ST_NOTNOW;
        return r;
    }
    e.kit = KIT_NOW;
    u32 sr = lc_irq_off();
    if (q_tail - q_head >= QN) {
        lc_irq_on(sr);
        *st = ST_AGAIN;
        return r;
    }
    if (++ticket == 0)
        ticket = 1;
    e.ticket = ticket;
    q[q_tail % QN] = e;
    q_tail++;
    u32 queued = q_tail - q_head;
    lc_irq_on(sr);
    mxe_queued++;
    rp[r++] = VER;
    rp[r++] = (u8)op;
    rp[r++] = e.ticket;
    rp[r++] = (u8)queued;
    rp[r++] = e.track;
    return r;
}

/* link.c smp_rx: command 88 (RQ, N bytes: seq, cmd, op, args) -> the reply's length in RP, its status in *ST */
u32 mxe_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4u ? rq[3] : 0xFFu;
    mxe_reqs++;
    if (op > OP_NOTICES) {
        *st = ST_ARGS;
        return r;
    }
    renew();
    if (op == OP_LIST)
        return list_rx(rq, n, rp, r, st);
    if (op == OP_NOTICES)
        return notices_rx(rq, n, rp, r, st);
    return edit_rx(op, rq, n, rp, r, st);
}

/* --- the UI pass ----------------------------------------------------------------------------------------------- */
static u32 mix(u32 h, u32 v)                            /* FNV-1a, a word at a time */
{
    return (h ^ v) * 16777619u;
}

static u32 rec_sig(u32 t)                               /* track T's record side: its routes, first depths, flags */
{
    u8 v[MXR_BUF], f[12];
    u32 s = mxr_sound(t), h = 2166136261u;
    if (!s)
        return h;
    int n = mxr_get(t, v), fn = wish_get(s, WT_MX_LFO, f, sizeof f);
    for (int i = 0; i < n; i++)
        h = mix(h, v[i]);
    for (int i = 0; i < fn; i++)
        h = mix(h, f[i]);
    return mix(mix(mix(h, (u32)n), mxr_rec_flags(t) | (u32)mxa_is_converted(s) << 8), (u32)env2_lfo4(t));
}

static u32 cell_sig(u32 t)                              /* the sound's DEST and DEP cells, every pass */
{
    u32 h = recsig[t];
    for (u32 l = 0; l < 3u; l++)
        h = mix(mix(h, mxr_stock(t, mxr_dest_rec[l])), mxr_stock(t, mxr_dep_rec[l]));
    return h;
}

/* the tracks whose routes changed since the last look: their generations move -> the mask. MINE: the tracks this pass
 * edited (a run of our own edits keeps its base: the next edit queued on the same LIST is not stale) */
static u32 detect(u32 mine)
{
    u32 kit = KIT_NOW, changed = 0;
    if (kit != seen_kit || wish_edits != seen_edits) {
        seen_kit = kit;
        seen_edits = wish_edits;
        mxe_scans++;
        for (u32 t = 0; t < 16u; t++)
            recsig[t] = rec_sig(t);
    }
    for (u32 t = 0; t < 16u; t++) {
        u32 h = cell_sig(t);
        if (h == sig[t])
            continue;
        sig[t] = h;
        u32 old = gen[t], g = (old + 1u) % GENS;
        if (mine >> t & 1u) {
            if (own[t] != old)                          /* a new run: it began on OLD */
                base[t] = (u8)old;
            own[t] = (u8)g;
        } else
            own[t] = NO_GEN;
        gen[t] = (u8)g;
        changed |= 1u << t;
    }
    return changed;
}

static int stale(u32 t, u32 g)
{
    return g != NO_GEN && g != gen[t] && !(gen[t] == own[t] && g == base[t]);
}

static u32 apply(const struct mxe_edit *e)              /* -> the reason */
{
    u32 t = e->track, why;
    int changed;
    if (e->kit != KIT_NOW)
        return MXE_DROPPED;
    if (erasing())
        return MXE_NOTNOW;
    if (popup_on(t))
        return MXE_POPUP;                               /* (the User, 2026-12-17: refused) */
    if ((why = mxr_editable(t)) != 0)
        return why;
    if (stale(t, e->gen))
        return MXE_STALE;
    if (e->op == OP_ADD)
        return (why = mxr_dest_ok(t, e->src, e->dest)) != 0 ? why : mxr_add(t, e->src, e->dest, e->dep);
    if (e->op == OP_DEPTH)
        return mxr_depth(t, e->src, e->dest, e->dep);
    if (e->op == OP_MUTE)
        return mxr_mute(t, e->src, e->dest, e->on, &changed);
    return mxr_remove(t, e->src, e->dest);
}

static void result(u32 tk, u32 why)
{
    u8 r[2u * RESULTS];
    r[0] = (u8)tk;
    r[1] = (u8)why;
    for (u32 k = 2; k < 2u * RESULTS; k++)
        r[k] = results[k - 2u];
    u32 sr = lc_irq_off();
    for (u32 k = 0; k < 2u * RESULTS; k++)
        results[k] = r[k];
    lc_irq_on(sr);
}

static u32 apply_queued(void)                           /* -> the tracks edited */
{
    u32 mine = 0;
    for (u32 k = 0; k < PER_PASS; k++) {
        struct mxe_edit e;
        u32 sr = lc_irq_off();
        if (q_head == q_tail) {
            lc_irq_on(sr);
            break;
        }
        e = q[q_head % QN];
        lc_irq_on(sr);
        u32 why = apply(&e);
        sr = lc_irq_off();
        q_head++;                                       /* taken after its result, so LIST's queued never misses it */
        lc_irq_on(sr);
        result(e.ticket, why);
        mxe_applied++;
        if (why == MXE_DONE)
            mine |= 1u << e.track;
    }
    return mine;
}

/* a record route is heard when the frame lays it out (matrix.c mx_lay: its destination, 8 LFO routes, 4 an envelope,
 * in the record's order, muted ones counted) */
static u32 silent(u32 src, u32 dest, u32 *lfo, u32 *envs)
{
    int e2 = dest >= MXR_E2_DEST && dest < MXR_E2_DEST + MXR_E2_N;
    int other = (dest >= MXR_INS_DEST && dest < MXR_INS_DEST + MXR_INS_N)
                || (dest >= MXR_F2_DEST && dest < MXR_F2_DEST + MXR_F2_N) || dest == MXR_SP_DEST;
    if (src >= MXR_SRCS || (!e2 && !other && (dest < 25u || dest > 100u)) || (e2 && src == 4u))
        return R_SILENT;
    if (MXR_POOLED(src))                                /* (2.2.0) the followers share the LFOs' 8 */
        return (*lfo)++ >= MXR_LFO ? R_SILENT : 0u;
    return envs[src - 3u]++ >= MXR_ENV ? R_SILENT : 0u;
}

static u32 flags_of(u32 t)
{
    u32 s = mxr_sound(t), f = mxr_rec_flags(t), x = 0;
    x |= env2_lfo4(t) ? F_LFO4 : 0u;
    x |= mxr_editable(t) ? F_NOEDIT : 0u;
    x |= f & W_WANT ? F_WANT : 0u;
    x |= f & W_LOCKED ? F_LOCKED : 0u;
    x |= s && mxa_is_converted(s) ? F_CONV : 0u;
    return x;
}

/* track T's LIST data from its track byte (B: track, gen, flags, queued, pool, lfo, env1, env2, results, n, routes) */
static u32 snap_make(u32 t, u8 *b)
{
    u8 v[MXR_BUF];
    u32 n = 0, at = LIST_HEAD - 2u, lfo = 0, envs[2] = {0, 0}, e1 = 0, e2 = 0;
    int vn = 0;
    b[0] = (u8)t;
    b[1] = gen[t];
    b[2] = (u8)flags_of(t);
    b[3] = 0;                                           /* queued: LIST's, when it answers */
    if (mxr_sound(t) && !mxr_midi(t)) {
        vn = mxr_get(t, v);
        for (u32 l = 0; l < 3u; l++) {
            u32 d = mxr_dest(t, l);
            if (!d)
                continue;
            u32 dep = mxr_first_dep(t, l);
            b[at++] = (u8)(l | R_FIRST | (mxr_first_muted(t, l) ? MXR_MUTED : 0u));
            b[at++] = (u8)d;
            b[at++] = (u8)(dep >> 8);
            b[at++] = (u8)dep;
            n++;
        }
        for (int i = 0; i + 4 <= vn && at + 4u <= sizeof snap.b; i += 4) {
            if (mxr_is_mark(v + i))
                continue;
            u32 src = v[i] & ~MXR_MUTED;
            e1 += src == 3u;
            e2 += src == 4u;
            b[at++] = (u8)(v[i] | silent(src, v[i + 1], &lfo, envs));
            b[at++] = v[i + 1];
            b[at++] = v[i + 2];
            b[at++] = v[i + 3];
            n++;
        }
        b[4] = (u8)mxr_pool(t);
        b[5] = (u8)mxr_count(v, vn, 1);
    } else
        b[4] = b[5] = 0;
    b[6] = (u8)e1;
    b[7] = (u8)e2;
    for (u32 k = 0; k < 2u * RESULTS; k++)
        b[8u + k] = 0;                                  /* LIST's, when it answers */
    b[LIST_HEAD - 3u] = (u8)n;
    return at;
}

static void snap_refresh(void)
{
    u8 b[sizeof snap.b];
    u32 t = want != NO_TRACK ? want : snap.ok ? snap.b[0] : NO_TRACK;
    if (t > 15u || (want == NO_TRACK && snap.b[1] == gen[t]))
        return;
    u32 len = snap_make(t, b), sr = lc_irq_off();
    for (u32 k = 0; k < len; k++)
        snap.b[k] = b[k];
    snap.len = (u8)len;
    snap.ok = 1;
    if (want == t)
        want = NO_TRACK;
    lc_irq_on(sr);
}

static void notice(u32 now)
{
    u8 body[5u + 2u + 16u];
    if (!pend || !lease_len || !after(lease_until, now) || !after(now, notice_at + GAP))
        return;
    body[2] = 0xD9;
    body[3] = 0;
    body[4] = VER;
    body[5] = (u8)(pend >> 8);
    body[6] = (u8)pend;
    for (u32 t = 0; t < 16u; t++)
        body[7u + t] = gen[t];
    if (lc_push(body, sizeof body)) {                   /* no room now: the next pass tries again */
        pend = 0;
        notice_at = now;
        mxe_notices++;
    }
}

/* page.c wr_poll, every UI pass while no sample transfer runs, before mx_poll */
void mxe_poll(void)
{
    u32 now = FRAMES;
    int noticing = lease_len && after(lease_until, now);
    if (!after(live_until, now) && !noticing && q_head == q_tail && want == NO_TRACK) {
        started = 0;                                    /* idle: the generations are made again when a host comes */
        return;
    }
    if (!started) {                                     /* a host came: every track looked at anew (what changed
                                                         * while none was here moves its generation now) */
        seen_kit = ~KIT_NOW;
        for (u32 t = 0; t < 16u; t++)
            own[t] = NO_GEN;
        started = 1;
        snap.ok = 0;
    }
    u32 changed = detect(0);
    u32 mine = apply_queued();
    if (mine)
        changed |= detect(mine);
    pend |= (u16)changed;
    snap_refresh();
    notice(now);
}

#ifdef MXE_HOST
void mxe_host_reset(void)                               /* test/test_mxedit_c.py: a fresh start (a new load) */
{
    q_head = q_tail = 0;
    ticket = 0;
    for (u32 k = 0; k < 2u * RESULTS; k++)
        results[k] = 0;
    snap.ok = 0;
    for (u32 t = 0; t < 16u; t++)
        gen[t] = own[t] = base[t] = 0, sig[t] = recsig[t] = 0;
    seen_edits = seen_kit = live_until = lease_until = lease_len = notice_at = 0;
    pend = 0;
    want = NO_TRACK;
    started = 0;
    mxe_reqs = mxe_queued = mxe_applied = mxe_notices = mxe_waits = mxe_scans = 0;
}
#endif
