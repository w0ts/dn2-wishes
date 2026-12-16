/* Live control in real time (2026-12-03, docs/design/live-control/live-control.md "Timing"): the notes the sequencer
 * plays and each track's playhead leave on stock's own MIDI-out schedule, in the MIDI-out task's pass that sends
 * stock's MIDI out for the same moment, whatever the UI does (the User: "this is midi it should be sent like midi,
 * tight"; "notes, playhead, must be tight"). Everything else of live control stays on the UI pass (live.c lc_poll).
 *
 * Stock 1.12 (read in the code, measured in the emulator; docs/design/live-control/live-control.md):
 *   - the tick ISR builds each track's step ONE STEP AHEAD and queues its records with their due time
 *     (0x40138e3c(record, time) at 0x400da184; a track's step change is a type-9 record due at
 *     (d4 - 1) x 900000 + 0x42c4f900, its notes at that plus their micro timing);
 *   - the audio ISR releases what is due (time - now < 0, 0x40026efa) and at 0x40026f26 posts a type-1 message
 *     (now at +8) to the MIDI-out task (prio 8, TCB 0x46679e7c, queue 0x445ff870), which sends the MIDI bytes
 *     (0x4012a36c: DIN, USB 0x40004734) and waits again at 0x4012ac98.
 *
 *   lc_built   hooks.S lc_tick (the tick ISR, each track whose step starts): the step change, due at the step's own
 *              time, and the built record's notes, staged (their time is not known yet)
 *   lc_due     hooks.S lc_ins (the tick's call that queues the record, 0x400da184): those notes' due time, the queue's
 *   lc_rt_isr  hooks.S lc_isr (the audio ISR at 0x40026f26, after its release loop): what is due now -> ready, tagged
 *              with now; when stock posts nothing this call, one type-1 message of our own (no list: the task only
 *              flushes its empty buffers), so the task still runs its pass now
 *   lc_rt_mout hooks.S lc_mout (the MIDI-out task at 0x4012ac98, after a type-1 pass): everything ready whose tag is the
 *              pass's message's now (or older) goes out: 79 STEP PUSH first, then 47 notes, 16 notes a message
 * A message of ours still in stock's sender (ubx_send_at: a lower-priority task's reply or push between two
 * 144-byte chunks) holds them, so nothing lands inside it: they go as soon as it ends (lc_rt_kick), counted in
 * lc_rt_late. No USB room: lc_waits (lc_push_tx), the next pass. Push off (lc_on 0): one test in each hook. */
#include "live.h"

#define BASE_TIME (*(volatile u32 *)0x42C4F900u)          /* the sequencer's time base the tick adds its offsets to */
#define TICK_UNITS 900000                                   /* stock's multiplier of the tick count */
#define MSG_ALLOC ((u32 (*)(void))0x40025E0Au)             /* the audio ISR's message ring (32 x 20 bytes, no free) */
/* (v0.93's symbols check, 2026-12-10) it returns the message's address in d0; a0 holds only its offset in the ring
 * (20 x the index: lea (a1,d0.l*4),a0; move.l a0,d0; addi.l #0x4058f560,d0), and gcc reads a returned pointer from
 * a0, so it is declared as returning u32 and cast */
#define MSG_LO 0x4058F560u
#define MSG_N 32u
#define MSG_SIZE 20u
#define POST ((int (*)(u32, u32 *))0x40001896u)            /* (queue, message): stock's post */
#define Q_MOUT 0x445FF870u
#define MSG_W4 (*(volatile u32 *)0x80005398u)               /* what stock writes at a message's +4 ... */
#define MSG_W12 (*(volatile u32 *)0x4058F554u)              /* ... and +12 */
#define STAGE_N 64u
#define STAGE_AGE 6000u                                     /* frames (4 s): a staged note whose record never got a time */
#define STALE 150u                                          /* frames (100 ms): what waited this long goes from lc_poll */
#define K_NOTE 1u
#define K_STEP 2u

struct stg { u32 due; u32 rec; struct lc_ev e; u8 kind; u8 pad; };
static struct stg stg[STAGE_N] D;
static u32 stg_n D = 0, stg_known D = 0, stg_min D = 0;    /* staged; of them with a due time; the earliest */

struct lc_ev lc_ring[LC_RING] D;                            /* ready notes: written by the audio ISR, sent by lc_rt_mout */
static u32 ring_tag[LC_RING] D, ring_at[LC_RING] D;        /* the ISR's now when released; FRAMES then */
volatile u32 lc_head D = 0, lc_tail D = 0;
static u8 stp[16] D;                                        /* ready step changes, one a track (the newest wins) */
static u32 stp_tag[16] D, stp_at[16] D;
static volatile u32 stp_mask D = 0;
volatile u8 lc_rt_rdy D = 0;                                /* something ready: lc_mout's one test */
volatile u32 lc_rt_seen D = 0;                              /* the now of the last message the MIDI-out task handled */
static volatile u8 rt_busy D = 0;
static volatile u8 rt_again D = 0;                          /* a higher-priority send came while rt_busy: the holder does it */
static volatile u8 rt_held D = 0;                           /* something waited for a message of ours to end (lc_rt_kick) */
static u8 was_running D = 0;
static u8 rt_tx[160] D;
/* counters (the checks read them; lc_waits / lc_lost / lc_made / lc_sent / lc_msgs are LIVE STATUS's) */
volatile u32 lc_rt_posts D = 0, lc_rt_late D = 0, lc_rt_age_max D = 0, lc_rt_steps D = 0, lc_rt_smsgs D = 0,
             lc_rt_over D = 0, lc_rt_passes D = 0;

static void known(u32 due)
{
    if (!stg_known++ || (int)(due - stg_min) < 0)
        stg_min = due;
}

/* (masked) one entry staged: DUE known (REC 0) or the record whose queue time lc_due will give */
static void stage(u32 kind, u32 due, u32 rec, const struct lc_ev *e)
{
    if (stg_n >= STAGE_N) {
        if (kind == K_NOTE)
            lc_lost++;
        else
            lc_rt_over++;
        return;
    }
    struct stg *s = &stg[stg_n++];
    s->kind = (u8)kind;
    s->rec = rec;
    s->e = *e;
    s->due = rec ? FRAMES : due;                            /* (a note waiting for its time: when it was staged) */
    if (!rec)
        known(due);
}

/* (masked) N notes ready, TAG the ISR's now; those that do not fit are counted lost */
void lc_rt_put(const struct lc_ev *e, u32 n, u32 tag)
{
    for (u32 k = 0; k < n; k++) {
        if (lc_head - lc_tail >= LC_RING) {
            lc_lost += n - k;
            return;
        }
        u32 i = lc_head & (LC_RING - 1u);
        lc_ring[i] = e[k];
        ring_tag[i] = tag;
        ring_at[i] = FRAMES;
        lc_head++;
        lc_made++;
        lc_rt_rdy = 1;
    }
}

/* (masked) track TRK's playhead moved to STEP */
void lc_rt_step(u32 trk, u32 step, u32 tag)
{
    u32 bit = 1u << trk;
    if (stp_mask & bit)
        lc_rt_over++;                                       /* its last change not sent yet: the newer one wins */
    stp[trk] = (u8)step;
    stp_tag[trk] = tag;
    stp_at[trk] = FRAMES;
    stp_mask |= bit;
    lc_rt_rdy = 1;
}

/* the tick ISR: track a[0]'s step a[3] starts building; REC the builder's record (0: no note), TICKS the tick's d4 */
NOJT void lc_built(u32 rec, const u32 *a, int ticks)
{
    u32 trk = a[0], on = lc_on;
    if (trk > 15u || !a[1] || !a[2] || !(on & (LC_NOTES | LC_STEPS)))
        return;
    struct lc_ev ev[CHORD_MAX];
    u32 n = (on & LC_NOTES) && rec ? lc_collect(rec, a, 0, ev) : 0;
    struct lc_ev s = {(u8)trk, (u8)lc_play_step((const u8 *)a[1], trk, a[3]), 0, 0, 0, 0};
    u32 due = (u32)((ticks - 1) * TICK_UNITS) + BASE_TIME;  /* as stock's type-9 record (0x400da05e) */
    u32 sr = lc_irq_off();
    if (on & LC_STEPS)
        stage(K_STEP, due, 0, &s);
    for (u32 k = 0; k < n; k++)
        stage(K_NOTE, 0, rec, &ev[k]);
    lc_irq_on(sr);
}

/* the tick ISR queues record REC at TIME (0x400da184): its staged notes get that due time */
NOJT void lc_due(u32 rec, u32 time)
{
    if (!rec)
        return;
    u32 sr = lc_irq_off();
    for (u32 i = 0; i < stg_n; i++) {
        if (stg[i].rec == rec) {
            stg[i].rec = 0;
            stg[i].due = time;
            known(time);
        }
    }
    lc_irq_on(sr);
}

/* (masked) what is due at NOW -> ready, in order; the rest kept -> how many moved */
static u32 release(u32 now)
{
    u32 moved = 0, j = 0, kn = 0, min = 0;
    for (u32 i = 0; i < stg_n; i++) {
        struct stg *s = &stg[i];
        if (s->rec) {
            if (FRAMES - s->due > STAGE_AGE) {
                lc_lost++;
                continue;
            }
        } else if ((int)(s->due - now) < 0) {
            if (s->kind == K_STEP)
                lc_rt_step(s->e.trk, s->e.step, now);
            else
                lc_rt_put(&s->e, 1, now);
            moved++;
            continue;
        } else if (!kn++ || (int)(s->due - min) < 0) {
            min = s->due;
        }
        if (j != i) {                                       /* (field by field: no memcpy here) */
            stg[j].due = s->due;
            stg[j].rec = s->rec;
            stg[j].e = s->e;
            stg[j].kind = s->kind;
        }
        j++;
    }
    stg_n = j;
    stg_known = kn;
    stg_min = min;
    return moved;
}

/* the audio ISR at 0x40026f26 (lc_isr, live control on): LIST stock's MIDI-out list this call (0: stock posts
 * nothing), NOW its time */
NOJT void lc_rt_isr(u32 list, u32 now)
{
    extern u32 lc_pend_flush(u32 tag, u32 notes, u32 steps);
    extern volatile u8 lc_pend;
    u32 on = lc_on, moved = 0;
    if (!(on & (LC_NOTES | LC_STEPS)))
        return;
    u32 sr = lc_irq_off();
    int run = SEQ_RUNNING();
    if (run && !was_running)
        moved += lc_pend_flush(now, on & LC_NOTES, on & LC_STEPS);   /* PLAY: the start step STOP built plays now */
    else if (run && lc_pend)
        moved += lc_pend_flush(now, on & LC_NOTES, 0);      /* a pattern's switch: its first notes */
    /* (stopped: what is staged stays, as stock's queue keeps it: a record queued when STOP came is released after the
     * next PLAY at its own time [M], and goes then) */
    was_running = (u8)run;
    if ((stg_known && (int)(stg_min - now) < 0) || stg_n > stg_known)
        moved += release(now);
    lc_irq_on(sr);
    if (moved && !list) {                                   /* stock posts nothing now: our own message, as stock's */
        u32 *m = (u32 *)MSG_ALLOC();
        m[0] = 1;
        m[1] = MSG_W4;
        m[2] = now;
        m[3] = MSG_W12;
        m[4] = 0;
        POST(Q_MOUT, m);
        lc_rt_posts++;
    }
}

static void late_at(u32 at)                                 /* lc_rt_age_max: the oldest ready entry at its send, frames */
{
    u32 d = FRAMES - at;
    if (d > lc_rt_age_max)
        lc_rt_age_max = d;
}

static int due(u32 tag, u32 upto, int all)
{
    return all || (int)(tag - upto) <= 0;
}

/* 79 STEP PUSH: u16 mask (bit t: track t's playhead moved), then one u8 step a set bit, in track order -> 0 no room */
static int send_steps(u32 upto, int all)
{
    u8 body[6 + 16];
    u32 tag[16], mask = 0, b = 6, sent = 0;
    u32 sr = lc_irq_off();                                  /* (the audio ISR moves them: one consistent copy) */
    for (u32 t = 0; t < 16; t++) {
        if (((stp_mask >> t) & 1u) && due(stp_tag[t], upto, all)) {
            mask |= 1u << t;
            tag[t] = stp_tag[t];
            body[b++] = stp[t];
            late_at(stp_at[t]);
            sent++;
        }
    }
    lc_irq_on(sr);
    if (!mask)
        return 1;
    body[2] = CMD_STEP_PUSH | 0x80u;
    body[3] = ST_OK;
    body[4] = (u8)(mask >> 8);
    body[5] = (u8)mask;
    if (!lc_push_tx(rt_tx, body, b))
        return 0;
    sr = lc_irq_off();
    for (u32 t = 0; t < 16; t++)
        if (((mask >> t) & 1u) && stp_tag[t] == tag[t])     /* (a newer change since stays) */
            stp_mask &= ~(1u << t);
    lc_irq_on(sr);
    lc_rt_steps += sent;
    lc_rt_smsgs++;
    return 1;
}

/* 47 the notes, as before: u8 n, u16 lost, n x {trk, step, note, vel, len, flags} -> 0 no room */
static int send_notes(u32 upto, int all)
{
    for (;;) {
        u32 t = lc_tail, h = lc_head, n = 0;
        while (n < LC_PER_MSG && t + n != h && due(ring_tag[(t + n) & (LC_RING - 1u)], upto, all))
            n++;
        if (!n)
            return 1;
        u8 body[7 + 6 * LC_PER_MSG];
        u32 b = 2, lost = lc_lost + lc_dropped;
        body[b++] = CMD_PUSH | 0x80u;
        body[b++] = ST_OK;
        body[b++] = (u8)n;
        body[b++] = (u8)(lost >> 8);
        body[b++] = (u8)lost;
        for (u32 k = 0; k < n; k++) {
            const struct lc_ev *e = &lc_ring[(t + k) & (LC_RING - 1u)];
            body[b++] = e->trk;
            body[b++] = e->step;
            body[b++] = e->note;
            body[b++] = e->vel;
            body[b++] = e->len;
            body[b++] = e->flags;
        }
        late_at(ring_at[t & (LC_RING - 1u)]);
        if (!lc_push_tx(rt_tx, body, b))
            return 0;
        u32 sr = lc_irq_off();
        if (lc_tail == t)                                   /* (a drop since: already counted) */
            lc_tail = t + n;
        lc_irq_on(sr);
        lc_sent += n;
        lc_msgs++;
    }
}

/* everything ready whose tag is UPTO or older (ALL: everything) out, unless a message of ours is in stock's sender.
 * A send that finds another one running (a lower-priority task's, preempted by the MIDI-out task) leaves its work to
 * it: that one goes on up to the newest pass's now as soon as it runs again, so nothing waits for a later pass. */
static void send(u32 upto, int all)
{
    extern volatile u32 ubx_send_at;
    u32 sr = lc_irq_off();
    if (rt_busy) {
        rt_again = 1;
        lc_irq_on(sr);
        return;
    }
    rt_busy = 1;
    lc_irq_on(sr);
    for (;;) {
        int held = ubx_send_at || !lc_usb_up();
        if (held || !send_steps(upto, all) || !send_notes(upto, all)) {
            lc_rt_late++;                                   /* held: lc_rt_kick when that message ends, else the next pass */
            rt_held = (u8)held;
        } else {
            rt_held = 0;
        }
        sr = lc_irq_off();
        if (!rt_again)
            break;
        rt_again = 0;
        upto = lc_rt_seen;
        lc_irq_on(sr);
    }
    lc_rt_rdy = (u8)(stp_mask || lc_head != lc_tail);
    rt_busy = 0;
    lc_irq_on(sr);
}

/* the MIDI-out task at its wait 0x4012ac98 (lc_mout, something ready): MSG the message its pass just handled */
NOJT void lc_rt_mout(u32 msg)
{
    lc_rt_passes++;
    if (msg < MSG_LO || msg >= MSG_LO + MSG_N * MSG_SIZE || (msg - MSG_LO) % MSG_SIZE)
        return;                                             /* (only stock's ring's messages carry a now) */
    const u32 *m = (const u32 *)msg;
    if (m[0] != 1u)                                         /* (a type 3 of the same ISR call comes first: stock's note-on
                                                               goes with the type 1) */
        return;
    lc_rt_seen = m[2];
    send(m[2], 0);
}

/* after a message of ours left stock's sender (lc_push, link.c's replies): what it held goes now */
void lc_rt_kick(void)
{
    if (rt_held)
        send(lc_rt_seen, 0);
}

/* the UI pass (lc_poll): what missed its pass, and what waited STALE frames (the MIDI-out task never ran) */
void lc_rt_stale(void)
{
    if (!lc_rt_rdy)
        return;
    int old = lc_head != lc_tail && FRAMES - ring_at[lc_tail & (LC_RING - 1u)] > STALE;
    for (u32 t = 0; t < 16 && !old; t++)
        old = ((stp_mask >> t) & 1u) && FRAMES - stp_at[t] > STALE;
    if (old || rt_held)                                     /* (else the MIDI-out task's pass sends them: no race) */
        send(lc_rt_seen, old);
}

/* push off, USB gone: nothing staged or ready is sent (notes counted dropped) */
void lc_rt_drop(void)
{
    u32 sr = lc_irq_off();
    stg_n = stg_known = 0;
    lc_dropped += lc_head - lc_tail;
    lc_tail = lc_head;
    stp_mask = 0;
    lc_rt_rdy = 0;
    was_running = (u8)SEQ_RUNNING();
    lc_irq_on(sr);
}
