/* Live control, stage 2 (2026-11-24, docs/design/live-control/live-control.md "Stage 2"): a USB host edits the sequencer. Only while
 * live control is on (REMOTE CONTROL ON and the host's lease, live.c lc_on); every write refused (status 4) else.
 *
 *   ERASE    (44 LIVE sub 3, u16 tracks): the playhead deletes each step of those tracks as it reaches it, BEFORE
 *            it plays. lc_erase runs in the sequencer's tick ISR right before the note builder reads the step
 *            (hooks.S lc_pre, 0x400da036): the step's trig bits go as stock's trig removal clears them
 *            (bit 0 and 0x7800), so the builder finds no trig and builds nothing on that very pass. The step's
 *            note entries are not freed there (the pool's allocation map belongs to the UI task): the step is
 *            queued, and the UI task (lc_edit_poll, the next UI pass) runs stock's own trig removal on it
 *            (0x40054850(track, step, 0)), so the pattern ends exactly as a trig removed by hand leaves it.
 *   STEP     (48): clear / set a trig / set its note, velocity, length; queued by the MIDI task, applied by the UI
 *            task between two ticks through stock's trig toggle (0x40054850: what GRID RECORDING's [TRIG] calls,
 *            it allocates the step's note entry), the entry's three bytes written with interrupts masked.
 *   TRACK    (49): the active track, through stock's own select (0x400717f8: what [TRK] + [TRIG n] calls); with no
 *            argument (stage 5) the active track read back, in the MIDI task.
 *
 * All addresses stock OS 1.12 [R] (read from the code), the call paths measured in the emulator (a GRID RECORDING
 * trig placed and removed, [TRK] + [TRIG], every write logged). */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define SEQ_PATTERN (*(u8 *volatile *)0x42C5B9A0u)
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)
#define APP ((u32 (*)(void))0x4018AC5Au)
#define TRIG_SET ((void (*)(u32, u32, u32))0x40054850u)     /* (track object, step, on): stock's trig toggle */
#define TRACK_SELECT ((void (*)(u32))0x400717F8u)           /* (track): [TRK] + [TRIG n]'s select */
#define TRACK_LENGTH ((u32 (*)(u32))0x4004F896u)            /* (track object) -> the track's length */
/* the UI pattern's track objects (0x4003efa8, 0x4003b2ea): app + 17428 + 2388 x the UI's pattern index, then
 * + 112 (0x70) + 132 x track; the object's +16 is that track's data in the pattern (pattern + 1701 x track) */
#define TRK_BASE ((u32 (*)(u32))0x4003EFA8u)
#define TOBJ_TRACK 16u
#define TRK_STRIDE 1701u
#define P_NOTE_POOL 0x6A50u
#define P_FIRST 0x12A50u
#define POOL_N 8192
#define TRIG_BITS 0x7801u                                   /* what stock's trig removal clears (0x40054850 off) */
/* stage 14 (the Launchpad's chord gesture): stock's "set a step's whole chord" 0x400350b6(note model, track, step, vector): the
 * model is the track object's +48, the track number its +60 (what the trig toggle's note-entry maker 0x400544d8 passes); the vector
 * is {begin, end, ...} of 4-byte records {note, vel, len, +5}; it frees the step's chord, allocates one entry per record (the
 * pool's own allocator), links them, and tells the views (docs/design/live-control/live-control.md "Stage 14") */
#define CHORD_SET ((void (*)(u32, u32, u32, const void *))0x400350B6u)
#define P_NEXT 0x13A50u                                     /* s16 [8192]: the chord's next entry, -1 end */
#define TOBJ_MODEL 48u
#define TOBJ_TRKNO 60u
#define CHORD_MAX 8u                                        /* the Digitone's chord list: 8 notes */
#define T_VEL 0x480u                                        /* a track's default velocity, length (s8) */
#define T_LENGTH 0x481u
/* stage 14, STEP MUTE: stock's setter of a step's flag bit 2 (value 4), 0x40054988(track object, step, on): the generic flag setter
 * 0x40054690(obj, step, 4, on) and its change notice. The sequencer's builders make no note for a step whose flags have bit 4 set
 * (0x400d8d4a: `moveq #4,%d0 ; and.l %d3,%d0`, then a non-zero result returns no record on both paths) */
#define MUTE_SET ((void (*)(u32, u32, u32))0x40054988u)
#define OP_MUTE 5u                                          /* queue only (cmd 75): 5 mute, 6 unmute; STEP (48) refuses them */
#define OP_UNMUTE 6u
/* stage 15, GRID SPEED (cmd 73): a track's step division 1/4, 1/8, 1/16, 1/32 = the Digitone's speed index 5, 4, 2, 0 (the step
 * length table 0x401dbe40 / 0x401f6f18 reads 3 4 6 8 12 24 48 for the indices 0..6, in 1/96 notes: 6 is 1/16, so index i is
 * 1/32, 3/2x..., 1/16, 3/4x, 1/8, 1/4, 1/2). Per-track mode (pattern +0x1dd59 == 1): the track's own byte +0x48f, set by stock's
 * 0x4004fe7c(track object, index); per-pattern mode: the pattern's byte +0x1dd5a for every track, set by stock's 0x4003a88a(the
 * pattern settings object = track object +64, +44, index) */
#define TRACK_SPEED_SET ((void (*)(u32, u32))0x4004FE7Cu)
#define PAT_SPEED_SET ((void (*)(u32, u32))0x4003A88Au)
#define P_MODE 0x1DD59u
#define P_SPEED 0x1DD5Au
#define T_SPEED 0x48Fu
#define TOBJ_PATSET 64u
#define PATSET_OFF 44u
#define OP_GRID 7u                                          /* queue only (cmd 73): note = the speed index */
#define OP_ADD 3u
#define OP_REMOVE 4u

#define ST_OK 0
#define ST_ARGS 2
#define ST_LEASE 4
#define ST_FULL 5

extern volatile u8 lc_on;

volatile u16 lc_erm D = 0;                                  /* ERASE: bit t, track t (the ISR's test, hooks.S) */
#define EQ_N 64u                                            /* a power of two */
static u32 eq_pat[EQ_N] D;
static u8 eq_trk[EQ_N] D, eq_step[EQ_N] D;
static volatile u32 eq_head D = 0, eq_tail D = 0;
volatile u32 lc_erased D = 0, lc_cleared D = 0, lc_eskip D = 0;
volatile u32 lc_ops D = 0, lc_orefused D = 0;
extern volatile u32 lc_edits;                               /* chg.c: the edit counter (the entry's bytes are written past stock's notice) */

#define OQ_N 16u
struct lc_op { u8 trk, step, op, note, vel, len; };
static struct lc_op oq[OQ_N] D;
static volatile u32 oq_head D = 0, oq_tail D = 0;           /* head: the MIDI task; tail: the UI task */
static volatile u8 lc_seltrk D = 0xFF;                      /* SET TRACK waiting for the UI pass */

static u32 irq_off(void)
{
    u32 sr;
    __asm__ volatile("move.w %%sr,%0\n\tmove.w #0x2700,%%sr" : "=d"(sr) : : "cc", "memory");
    return sr;
}

static void irq_on(u32 sr)
{
    __asm__ volatile("move.w %0,%%sr" : : "d"(sr) : "cc", "memory");
}

static u16 flags_at(const u8 *pat, u32 t, u32 s)
{
    const u8 *f = pat + TRK_STRIDE * t + 2u * s;
    return (u16)((u16)f[0] << 8 | f[1]);
}

/* the tick ISR, before the builder reads track TRK's step STEP of PAT (hooks.S lc_pre; only while lc_erm != 0) */
NOJT void lc_erase(u32 trk, u8 *pat, u32 step)
{
    if (trk > 15u || step > 127u || !pat || !((lc_erm >> trk) & 1u))
        return;
    u16 fl = flags_at(pat, trk, step);
    if (!(fl & 1u))
        return;
    fl &= (u16)~TRIG_BITS;
    u8 *f = pat + TRK_STRIDE * trk + 2u * step;
    f[0] = (u8)(fl >> 8);
    f[1] = (u8)fl;
    lc_erased++;
    if (eq_head - eq_tail >= EQ_N) {
        lc_eskip++;                                         /* its note entries stay taken until the pattern is cleared */
        return;
    }
    u32 k = eq_head & (EQ_N - 1u);
    eq_pat[k] = (u32)pat;
    eq_trk[k] = (u8)trk;
    eq_step[k] = (u8)step;
    eq_head++;
}

/* the UI pattern's object for track T, if its data is PAT's (else 0: another pattern, or none) */
static u32 track_obj(const u8 *pat, u32 t)
{
    u32 app = APP();
    if (!app || !pat || t > 15u)
        return 0;
    u32 obj = TRK_BASE(app) + 112u + 132u * t;
    if (*(const u32 *)(obj + TOBJ_TRACK) != (u32)(pat + TRK_STRIDE * t))
        return 0;
    return obj;
}

static int s16_at(const u8 *p)
{
    return (int)(short)((u16)p[0] << 8 | p[1]);
}

/* a step's chord as stock keeps it: the pool entries chained from P_FIRST by P_NEXT, each as the 4-byte record {note, vel, len, +5}
 * (entry bytes +2..+5); at most CHORD_MAX + 1 are read (a longer or looping chain reads as one over) -> how many */
static u32 chord_get(const u8 *pat, u32 t, u32 s, u8 (*rec)[4])
{
    int idx = s16_at(pat + P_FIRST + 256u * t + 2u * s);
    u32 n = 0;
    while (idx >= 0 && idx < POOL_N && n <= CHORD_MAX) {
        const u8 *e = pat + P_NOTE_POOL + 6u * (u32)idx;
        rec[n][0] = e[2];
        rec[n][1] = e[3];
        rec[n][2] = e[4];
        rec[n][3] = e[5];
        n++;
        idx = s16_at(pat + P_NEXT + 2u * (u32)idx);
    }
    return n;
}

/* the step's whole chord replaced by N records, through stock's own routine (UI task, as stock's grid recording calls it) */
static void chord_put(u32 obj, u32 t, u32 s, const u8 (*rec)[4], u32 n)
{
    u32 vec[3] = {(u32)rec, (u32)(rec + n), (u32)(rec + n)};
    CHORD_SET(*(const u32 *)(obj + TOBJ_MODEL), *(const u32 *)(obj + TOBJ_TRKNO), s, vec);
    (void)t;
}

/* op 3 ADD / op 4 REMOVE on a step that has its trig (a step without one: ADD is op 2, REMOVE nothing) */
static void chord_op(u32 obj, const u8 *pat, const struct lc_op *o)
{
    u8 rec[CHORD_MAX + 1u][4];
    u32 n = chord_get(pat, o->trk, o->step, rec);
    u32 k = 0;
    while (k < n && rec[k][0] != o->note)
        k++;
    if (o->op == OP_ADD) {
        if (k < n)
            return;                                         /* the note is in the chord already */
        if (n >= CHORD_MAX) {
            lc_orefused++;
            return;
        }
        rec[n][0] = o->note;
        rec[n][1] = o->vel;                                 /* 0xff (-1): the track's VEL */
        rec[n][2] = o->len;                                 /* 0xff (-1): the track's LEN */
        rec[n][3] = 0;
        n++;
    } else {
        if (k >= n)
            return;                                         /* not in the chord: nothing */
        if (n == 1u) {
            TRIG_SET(obj, o->step, 0);                      /* the last note: stock's trig removal (frees the entry) */
            return;
        }
        for (; k + 1u < n; k++) {
            rec[k][0] = rec[k + 1u][0];
            rec[k][1] = rec[k + 1u][1];
            rec[k][2] = rec[k + 1u][2];
            rec[k][3] = rec[k + 1u][3];
        }
        n--;
    }
    chord_put(obj, o->trk, o->step, (const u8 (*)[4])rec, n);
    lc_edits++;                                             /* the change notice reaches the counter itself; this one is for a chord stock did not tell */
}

static void apply_op(const struct lc_op *o)
{
    const u8 *pat = SEQ_PATTERN;
    u32 obj = track_obj(pat, o->trk);
    if (!obj || o->step >= TRACK_LENGTH(obj)) {
        lc_orefused++;
        return;
    }
    if (o->op == OP_GRID) {                                 /* 73 GRID SPEED (the step argument is not used) */
        u32 ps = *(const u32 *)(obj + TOBJ_PATSET);
        if (pat[P_MODE] == 1u)
            TRACK_SPEED_SET(obj, o->note);
        else if (ps)
            PAT_SPEED_SET(ps + PATSET_OFF, o->note);
        else
            lc_orefused++;
        lc_ops++;
        return;
    }
    if (o->op >= OP_MUTE && o->op <= OP_UNMUTE) {           /* 75 STEP MUTE: stock's trig-mute flag setter (flags bit 2) */
        MUTE_SET(obj, o->step, o->op == OP_MUTE);
        lc_ops++;
        return;
    }
    u32 on = flags_at(pat, o->trk, o->step) & 1u;
    if (o->op >= OP_ADD && on) {
        chord_op(obj, pat, o);
        lc_ops++;
        return;
    }
    if (o->op == OP_REMOVE) {                               /* no trig: no note to take out */
        lc_ops++;
        return;
    }
    if (o->op == 0) {
        if (on)
            TRIG_SET(obj, o->step, 0);
    } else {
        if (!on)
            TRIG_SET(obj, o->step, 1);
        if (o->op >= 2u) {                                  /* 2 SET NOTE; 3 ADD on a step with no trig is the same */
            const u8 *fp = pat + P_FIRST + 256u * o->trk + 2u * o->step;
            int idx = (int)(short)((u16)fp[0] << 8 | fp[1]);
            if (idx < 0 || idx >= POOL_N) {
                lc_orefused++;
                return;
            }
            u8 *e = (u8 *)pat + P_NOTE_POOL + 6u * (u32)idx;
            u32 sr = irq_off();
            e[2] = o->note;
            e[3] = o->vel;                                  /* 0xff (-1): the track's VEL */
            e[4] = o->len;                                  /* 0xff (-1): the track's LEN */
            lc_edits++;
            irq_on(sr);
        }
    }
    lc_ops++;
}

/* once a UI pass (live.c lc_poll): the erased steps' entries freed through stock's trig removal; then, live control
 * on, the queued STEP writes and SET TRACK */
NOJT void lc_edit_poll(void)
{
    while (eq_tail != eq_head) {
        u32 k = eq_tail & (EQ_N - 1u);
        const u8 *pat = (const u8 *)eq_pat[k];
        u32 t = eq_trk[k], s = eq_step[k];
        u32 obj = track_obj(pat, t);
        if (obj && !(flags_at(pat, t, s) & 1u)) {           /* not placed back meanwhile */
            TRIG_SET(obj, s, 0);
            lc_cleared++;
        } else {
            lc_eskip++;
        }
        eq_tail++;
    }
    if (!lc_on)
        return;
    while (oq_tail != oq_head) {
        apply_op(&oq[oq_tail & (OQ_N - 1u)]);
        oq_tail++;
    }
    u8 t = lc_seltrk;
    if (t < 16u) {
        lc_seltrk = 0xFF;
        TRACK_SELECT(t);
        lc_ops++;
    }
}

/* live control off (LIVE OFF, the lease, REMOTE CONTROL OFF): ERASE off, the writes not yet applied dropped (the
 * erased steps already queued are still cleared) */
void lc_edit_off(void)
{
    lc_erm = 0;
    lc_orefused += oq_head - oq_tail;
    oq_tail = oq_head;
    lc_seltrk = 0xFF;
}

static void put32(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 24); p[1] = (u8)(v >> 16); p[2] = (u8)(v >> 8); p[3] = (u8)v;
}

/* LIVE STATUS's stage-2 part (22 bytes) */
u32 lc_edit_status(u8 *rp, u32 r)
{
    rp[r++] = (u8)(lc_erm >> 8);
    rp[r++] = (u8)lc_erm;
    put32(rp + r, lc_erased); r += 4;
    put32(rp + r, lc_cleared); r += 4;
    put32(rp + r, lc_eskip); r += 4;
    put32(rp + r, lc_ops); r += 4;
    put32(rp + r, lc_orefused); r += 4;
    return r;
}

/* 44 sub 3 ERASE u16 tracks (the caller answers LIVE STATUS) */
void lc_erase_set(const u8 *rq, u32 n, u8 *st)
{
    if (n < 6) {
        *st = ST_ARGS;
        return;
    }
    if (!lc_on) {
        *st = ST_LEASE;
        return;
    }
    lc_erm = (u16)((u16)rq[4] << 8 | rq[5]);
}

/* 48 STEP u8 track, u8 step, u8 op, u8 note, u8 vel, u8 len -> u8 track, u8 step, u8 op, u8 writes waiting;
 * 49 TRACK u8 track -> u8 track (the MIDI task: queued for the UI pass); 49 TRACK with no argument -> u8 the active track
 * (stage 5, answered here, read only) */
/* 74 STEP NOTES (stage 15, read only, answered here in the MIDI task): u8 track (0..15), u8 step (0..127) -> u8 track, u8 step, u8 n
 * (0..8), then n x {u8 note, u8 vel, u8 len}: the step's whole chord in its order (the first is the step's main note), vel / len as
 * STEPS gives them (an entry's -1 is the track's VEL / LEN). A step with no trig: n 0. Status 2: a track over 15, a step over 127, no
 * arguments. Reads the playing pattern, as STEPS. */
static u32 chord_read_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    const u8 *pat = SEQ_PATTERN;
    if (n < 5 || rq[3] > 15u || rq[4] > 127u || !pat) {
        *st = ST_ARGS;
        return r;
    }
    u32 t = rq[3], s = rq[4];
    u8 rec[CHORD_MAX + 1u][4];
    u32 c = (flags_at(pat, t, s) & 1u) ? chord_get(pat, t, s, rec) : 0u;
    if (c > CHORD_MAX)
        c = CHORD_MAX;
    const u8 *tb = pat + TRK_STRIDE * t;
    rp[r++] = (u8)t;
    rp[r++] = (u8)s;
    rp[r++] = (u8)c;
    for (u32 k = 0; k < c; k++) {
        rp[r++] = rec[k][0];
        rp[r++] = (rec[k][1] & 0x80u) ? tb[T_VEL] : rec[k][1];
        rp[r++] = (rec[k][2] & 0x80u) ? tb[T_LENGTH] : rec[k][2];
    }
    return r;
}

NOJT u32 lc_edit_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (cmd == 74u)
        return chord_read_rx(rq, n, rp, r, st);
    if (cmd == 73u) {                                       /* 73 GRID SPEED u8 track [, u8 grid 0..3] -> u8 track, u8 grid, u8 index, u8 mode */
        const u8 *pat = SEQ_PATTERN;
        static const u8 idx_of[4] = {5, 4, 2, 0};           /* 1/4, 1/8, 1/16, 1/32 */
        if (n < 4 || rq[3] > 15u || (n >= 5 && rq[4] > 3u) || !pat) {
            *st = ST_ARGS;
            return r;
        }
        u32 mode = pat[P_MODE] == 1u;
        u32 i = mode ? pat[TRK_STRIDE * rq[3] + T_SPEED] : pat[P_SPEED];
        u32 g = i == 5u ? 0u : i == 4u ? 1u : i == 2u ? 2u : i == 0u ? 3u : 0xFFu;
        if (n >= 5) {
            if (!lc_on) {
                *st = ST_LEASE;
                return r;
            }
            if (oq_head - oq_tail >= OQ_N) {
                *st = ST_FULL;
                return r;
            }
            struct lc_op m = {rq[3], 0, OP_GRID, idx_of[rq[4]], 0xFF, 0xFF};
            oq[oq_head & (OQ_N - 1u)] = m;
            oq_head++;
        }
        rp[r++] = rq[3];
        rp[r++] = (u8)g;                                    /* the division now (a write shows at the next read), 255: another speed */
        rp[r++] = (u8)i;
        rp[r++] = (u8)mode;                                 /* 1: per-track speeds; 0: the pattern's one speed (a write changes every track) */
        return r;
    }
    if (cmd == 75u) {                                       /* 75 STEP MUTE u8 track, u8 step, u8 mute (1 muted, 0 on) -> as STEP */
        if (n < 6 || rq[3] > 15u || rq[4] > 127u || rq[5] > 1u) {
            *st = ST_ARGS;
            return r;
        }
        if (!lc_on) {
            *st = ST_LEASE;
            return r;
        }
        if (rq[5] && SEQ_PATTERN && !(flags_at(SEQ_PATTERN, rq[3], rq[4]) & 1u)) {
            *st = ST_ARGS;                                  /* nothing to mute: the step has no trig */
            return r;
        }
        if (oq_head - oq_tail >= OQ_N) {
            *st = ST_FULL;
            return r;
        }
        struct lc_op m = {rq[3], rq[4], rq[5] ? OP_MUTE : OP_UNMUTE, 0, 0xFF, 0xFF};
        oq[oq_head & (OQ_N - 1u)] = m;
        oq_head++;
        rp[r++] = m.trk;
        rp[r++] = m.step;
        rp[r++] = rq[5];
        rp[r++] = (u8)(oq_head - oq_tail);
        return r;
    }
    if (cmd == 49u) {
        if (n <= 3) {                                       /* stage 5: no argument, the active track now (read only) */
            if (!lc_on) {
                *st = ST_LEASE;
                return r;
            }
            rp[r++] = UI_TRACK;
            return r;
        }
        if (rq[3] > 15u) {
            *st = ST_ARGS;
            return r;
        }
        if (!lc_on) {
            *st = ST_LEASE;
            return r;
        }
        lc_seltrk = rq[3];
        rp[r++] = rq[3];
        return r;
    }
    if (n < 9) {
        *st = ST_ARGS;
        return r;
    }
    struct lc_op o = {rq[3], rq[4], rq[5], rq[6], rq[7], rq[8]};
    if (o.op == OP_REMOVE)
        o.vel = o.len = 0xFFu;                              /* REMOVE names the note only */
    if (o.trk > 15u || o.step > 127u || o.op > OP_REMOVE || o.note > 127u || (o.vel > 127u && o.vel != 0xFFu) || o.vel == 0u
        || (o.len > 127u && o.len != 0xFFu)) {
        *st = ST_ARGS;
        return r;
    }
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    if (o.op == OP_ADD && SEQ_PATTERN && (flags_at(SEQ_PATTERN, o.trk, o.step) & 1u)) {
        u8 rec[CHORD_MAX + 1u][4];                          /* a full chord: refused now (status 2), not at the UI pass */
        u32 n = chord_get(SEQ_PATTERN, o.trk, o.step, rec), k = 0;
        while (k < n && rec[k][0] != o.note)
            k++;
        if (k == n && n >= CHORD_MAX) {
            *st = ST_ARGS;
            return r;
        }
    }
    if (oq_head - oq_tail >= OQ_N) {
        *st = ST_FULL;
        return r;
    }
    oq[oq_head & (OQ_N - 1u)] = o;
    oq_head++;
    rp[r++] = o.trk;
    rp[r++] = o.step;
    rp[r++] = o.op;
    rp[r++] = (u8)(oq_head - oq_tail);
    return r;
}
