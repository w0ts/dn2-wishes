/* Live control, stage 5 (2026-11-24, docs/design/live-control/live-control.md "Stage 5"): PLAY, notes played on a track as stock's own
 * keyboard plays them. Only while live control is on (REMOTE CONTROL ON and the host's lease, live.c lc_on); else
 * status 4 (7 with REMOTE CONTROL OFF, as every live request).
 *
 *   53 PLAY  u8 track (0..15, 255 the active track), u8 op, u8 note, u8 vel -> u8 track, u8 op
 *            op 0 note off (note 255: the track's own note that op 2 started), 1 note on (vel 0: the track's VEL),
 *            2 note on with the track's own NOTE and VEL, 3 every note PLAY holds on the track off (255: every track)
 *
 * The MIDI task (lc_rx) only checks and queues; the UI task plays the queue at its next pass (lc_play_poll, from live.c
 * lc_poll), where stock's keyboard plays its keys: a [TRIG] key in KEYBOARD mode calls 0x400576a4 in the UI task, which
 * calls stock's note on 0x40121db2(track, note, vel, 0x40, 0, -1, -1, -1, -1), and on the key's release 0x4005776c
 * calls stock's note off 0x40121b0a(track, note, 0x40) [M] (the emulator: the keys' calls and arguments logged). Those
 * two are called here with the keys' own arguments: the track's sound (or, on a MIDI track, its MIDI out), its
 * transpose and scale are then stock's own work, after them [R]. The keyboard's TRIG KEY DST echo to the MIDI out
 * (0x400576a4's jmp 0x40123510, on the track's channel) is not made: PLAY plays the track itself, whatever the MIDI
 * settings.
 *
 * Every note PLAY starts is counted per track and note in our RAM; when live control ends (LIVE OFF, the lease, REMOTE
 * CONTROL OFF, USB down; live.c) the next UI pass sends a note off for each, so nothing stays held. */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define SEQ_PATTERN (*(u8 *volatile *)0x42C5B9A0u)          /* the playing pattern */
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)              /* the active track, 0..15 */
#define TRK_STRIDE 1701u
#define T_VEL 0x480u                                        /* the track's VEL (what the keys play, [M]) */
#define T_NOTE 0x485u                                       /* the track's NOTE */
/* stock's note on / off as the keyboard calls them (0x4005771c, 0x400577ce): (track, note, vel, source 0x40 the keys,
 * 0 (play it; the keys' held-step test), -1, -1, -1, -1) and (track, note, source) */
#define NOTE_ON ((void (*)(u32, u32, u32, u32, u32, u32, u32, u32, u32))0x40121DB2u)
#define NOTE_OFF ((void (*)(u32, u32, u32))0x40121B0Au)
#define SRC_KEYS 0x40u
#define NONE 0xFFFFFFFFu

#define ST_ARGS 2
#define ST_LEASE 4
#define ST_FULL 5

extern volatile u8 lc_on;

#define PQ_N 32u                                            /* a power of two */
struct lc_pl { u8 trk, op, note, vel; };
static struct lc_pl pq[PQ_N] D;
static volatile u32 pq_head D = 0, pq_tail D = 0;           /* head: the MIDI task; tail: the UI task */
static u8 held[16][128] D;                                  /* note ons PLAY sent, not yet ended, per track and note */
static u16 held_n[16] D;                                    /* ... their sum per track */
static u8 def_note[16] D = {255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255, 255};
volatile u16 lc_held D = 0;                                 /* bit t: track t holds a PLAY note */
volatile u32 lc_plays D = 0, lc_pdrop D = 0;                /* PLAY ops played; dropped (live control ended first) */

static void note_on(u32 t, u32 n, u32 v)
{
    NOTE_ON(t, n, v, SRC_KEYS, 0, NONE, NONE, NONE, NONE);
    if (held[t][n] < 255u) {
        held[t][n]++;
        held_n[t]++;
    }
    lc_held |= (u16)(1u << t);
}

static void note_off(u32 t, u32 n)
{
    NOTE_OFF(t, n, SRC_KEYS);
    if (held[t][n]) {
        held[t][n]--;
        if (held_n[t])
            held_n[t]--;
    }
    if (!held_n[t])
        lc_held &= (u16)~(1u << t);
}

static void track_off(u32 t)
{
    if (!((lc_held >> t) & 1u))
        return;
    for (u32 n = 0; n < 128u; n++)
        while (held[t][n])
            note_off(t, n);
    def_note[t] = 255;
    lc_held &= (u16)~(1u << t);
}

static u32 track_vel(u32 t)
{
    const u8 *pat = SEQ_PATTERN;
    int v = pat ? (int)(signed char)pat[TRK_STRIDE * t + T_VEL] : 100;
    return v < 1 ? 1u : v > 127 ? 127u : (u32)v;
}

static void apply(const struct lc_pl *p)
{
    u32 t = p->trk;
    if (p->op == 3u) {
        if (t == 255u)
            for (u32 k = 0; k < 16u; k++)
                track_off(k);
        else
            track_off(t);
    } else if (p->op == 0u) {
        u32 n = p->note == 255u ? def_note[t] : p->note;
        if (n < 128u && held[t][n]) {                       /* only what PLAY holds: a key of the User's is left alone */
            note_off(t, n);
            if (p->note == 255u && !held[t][n])
                def_note[t] = 255;
        }
    } else if (p->op == 1u) {
        note_on(t, p->note, p->vel ? p->vel : track_vel(t));
    } else {
        const u8 *pat = SEQ_PATTERN;
        int n = pat ? (int)(signed char)pat[TRK_STRIDE * t + T_NOTE] : 60;
        u32 note = n < 0 ? 0u : n > 127 ? 127u : (u32)n;
        note_on(t, note, track_vel(t));
        def_note[t] = (u8)note;
    }
    lc_plays++;
}

/* once a UI pass (live.c lc_poll), the UI task: live control on, the queue played; off, every note PLAY holds ended */
NOJT void lc_play_poll(void)
{
    if (!lc_on) {
        if (pq_tail != pq_head) {
            lc_pdrop += pq_head - pq_tail;
            pq_tail = pq_head;
        }
        if (lc_held)
            for (u32 t = 0; t < 16u; t++)
                track_off(t);
        return;
    }
    while (pq_tail != pq_head) {
        apply(&pq[pq_tail & (PQ_N - 1u)]);
        pq_tail++;
    }
}

static void put32(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 24); p[1] = (u8)(v >> 16); p[2] = (u8)(v >> 8); p[3] = (u8)v;
}

/* LIVE STATUS's stage-5 part (11 bytes) */
u32 lc_play_status(u8 *rp, u32 r)
{
    rp[r++] = (u8)(lc_held >> 8);
    rp[r++] = (u8)lc_held;
    u32 n = 0;
    for (u32 t = 0; t < 16u; t++)
        n += held_n[t];
    rp[r++] = (u8)(n > 255u ? 255u : n);
    put32(rp + r, lc_plays); r += 4;
    put32(rp + r, lc_pdrop); r += 4;
    return r;
}

/* 53 PLAY (the MIDI task: checked and queued for the UI pass) */
NOJT u32 lc_play_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (n < 7) {
        *st = ST_ARGS;
        return r;
    }
    struct lc_pl p = {rq[3], rq[4], rq[5], rq[6]};
    if ((p.trk > 15u && p.trk != 255u) || p.op > 3u || (p.note > 127u && !(p.note == 255u && p.op == 0u))
        || p.vel > 127u) {
        *st = ST_ARGS;
        return r;
    }
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    if (p.trk == 255u && p.op != 3u)
        p.trk = UI_TRACK & 15u;
    if (pq_head - pq_tail >= PQ_N) {
        *st = ST_FULL;
        return r;
    }
    pq[pq_head & (PQ_N - 1u)] = p;
    pq_head++;
    rp[r++] = p.trk;
    rp[r++] = p.op;
    return r;
}
