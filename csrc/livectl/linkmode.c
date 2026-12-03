/* Live control, stage 9 (2026-11-25, docs/design/live-control/live-control.md "Stage 9"): LINK MODE. While the host turns it on, [PLAY] and
 * [STOP] ask the host (the User's jank, Ableton Link) instead of starting / stopping the sequencer: the host starts it
 * on the next bar (MIDI START, its RECORD 58 first when RECORD was held) and stops it (MIDI STOP, TRANSPORT 61 op 0).
 *
 *   65 LINK MODE     host -> DN2: u8 op: 0 OFF, 1 ON, 2 PENDING u16 ms + u8 request id (a start request acked; the bar
 *                    is MS away), 3 CANCEL (the pending start dropped), 4 ACK u8 request id (a stop request acked),
 *                    255 READ -> u8 on, u8 pending (1 a start waits), u8 transport (0 stopped, 1 playing, 2 paused)
 *   66 LINK REQUEST  push 0xC2: u16 push seq, 0xC2, 0, u8 op (0 stop, 1 start), u8 flags (bit 0 RECORD held, bit 1 a
 *                    second STOP within 400 ms, bit 2 it was paused), u8 transport, u8 request id
 *
 * The keys (lk_pop, from rec.c smp_ui_pop, the UI task; link mode on and live control on; a fresh press, FUNC not held):
 *   PLAY, stopped or paused            -> a start request (a start pending: the PLAY LED blinks green, "LINK: START AT BAR")
 *   RECORD held + PLAY, stopped/paused -> a start request, flag RECORD
 *   PLAY, playing                      -> a stop request (the User: "stop because when we play we start on bar")
 *   STOP, playing / paused / pending   -> a stop request (flag 2: the second press within 400 ms); the pending start ends
 *   STOP, stopped, nothing pending     -> stock's
 *   PLAY while live recording runs, RECORD + PLAY while playing, PLAY with STOP held, FUNC + PLAY / STOP, RECORD + STOP
 *                                      -> stock's
 * A key taken: its repeats and release are dropped too. The host's TRANSPORT 61 and MIDI START / STOP never pass the key
 * queue: no loop. A request is pushed once, and once more 500 ms later unless acked (65 PENDING / ACK with its id, 65
 * CANCEL, or the transport moved as asked).
 *
 * Off at power-on; 65 ON needs live control (status 4 before LIVE ON, 7 with REMOTE CONTROL OFF). At the first UI pass
 * after live control ends (LIVE OFF, the 10 s lease, REMOTE CONTROL OFF, USB down) link mode, the pending start and
 * the LED claim are cleared: [PLAY] / [STOP] are stock's again. A pending start also ends after 10 s. Nothing here
 * writes TRANSPORT / CLOCK RECEIVE.
 *
 * The LED: the compose's view walk (rec.c bn_led_walk, LED_SITE) claims PLAY (logical 11) first while a start is
 * pending, green (2, 33) and unlit (1, 1) in turn, 250 ms each: lk_poll asks a compose (LED_DIRTY) at each change.
 * Stock 1.12 stores an LED's mode (LED_SET's third argument) but nothing reads modes 3 / 4 back to blink it [R]: the
 * mode is only LED_SET's "claimed" test and mode 1's forced backlight; the driver 0x40132428 sends the value alone
 * ([0xB9, phys, value]); with mode 3 the emulator's driver value stayed 33 for 0.6 s [M]. So the blinking is ours. The notice: stock's 0x4005628c(record object, text), as
 * seq.c's "Live Rec" (the UI pass). */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* 1,500 a second */
#define REC_OBJ (*(u8 *volatile *)0x446488C8u)             /* stock's record state object */
#define LIVE_GET ((u32 (*)(u32))0x40055DECu)                /* (obj): live recording runs (stock's own test) */
#define SEQ_PLAYING (*(volatile u32 *)0x42C5B918u)
#define SEQ_STARTED (*(volatile u32 *)0x42C5B994u)
#define LED_MGR ((u32 (*)(void))0x4018AD9Cu)
#define LED_SET ((void (*)(u32, u32, u32, u32))0x4002C318u)
#define LED_DIRTY ((void (*)(void *))0x4011D5F4u)
#define LED_PLAY 11u
#define LED_STEADY 2u
#define LED_UNLIT 1u
#define LED_GREEN 33u
#define BLINK_FRAMES 375u                                   /* 250 ms a phase */
#define NOTE_100MS 20u                                      /* the notice's time in the box: 2 s (usbnote.c's) */

#define ST_ARGS 2
#define ST_LEASE 4
#define ST_FULL 5

#define IT_KEY 0
#define F_PRESS 0x01u
#define F_REPEAT 0x08u
#define F_RELEASE 0x10u
#define K_RECORD 19u
#define K_PLAY 20u
#define K_STOP 21u

#define CMD_REQ 66u
#define RQ_STOP 0u
#define RQ_START 1u
#define RF_RECORD 0x01u
#define RF_SECOND 0x02u
#define RF_PAUSED 0x04u
#define SECOND_FRAMES 600u                                  /* 400 ms */
#define RESEND_FRAMES 750u                                  /* 500 ms */
#define PEND_FRAMES (1500u * 10u)                           /* 10 s */
#define OPQ 4u                                              /* a power of two */

extern volatile u8 lc_on;
extern u32 smp_held_lo;                                     /* rec.c: the keys held (bit = code) */
extern int smp_func_held;
extern void *wr_screen_obj;
extern u32 lc_push(u8 *body, u32 n);
extern void lc_msg_local(const char *text, u32 dur_100ms);  /* msg.c: our message box */

volatile u8 lk_on D = 0;
volatile u8 lk_pend D = 0;                                  /* a start request waits for the bar */
static u32 pend_at D = 0;
volatile u16 lk_ms D = 0;                                   /* the host's last PENDING: ms to the bar */
volatile u8 lk_id D = 0;                                    /* the last request's id */
volatile u8 lk_rq[4] D = {255, 0, 0, 0};                    /* the last request: op, flags, transport, id */
volatile u8 lk_acked D = 1;
static u8 sends D = 0;                                      /* pushes due for the last request (2, 1, 0) */
static u32 sent_at D = 0;
static u8 led D = 0;                                        /* what the compose claims: 0 nothing, 1 green, 2 unlit */
static u8 say_due D = 0;
static u32 last_stop D = 0;
static u32 taken D = 0;                                     /* PLAY / STOP taken: their repeats and release dropped */
volatile u32 lk_reqs D = 0, lk_pushes D = 0, lk_claims D = 0, lk_says D = 0;
static volatile u8 opq[OPQ][4] D;                           /* the host's 65 writes, for the UI pass */
static volatile u32 oq_head D = 0, oq_tail D = 0;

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

static u32 transport(void)                                  /* 0 stopped, 1 playing, 2 paused (seq.c's) */
{
    u32 a = SEQ_PLAYING, b = SEQ_STARTED;
    if ((a | b) == 1u)
        return 1;
    return a == 2u || b == 2u ? 2 : 0;
}

static void request(u32 op, u32 flags, u32 st)
{
    lk_id++;
    lk_rq[0] = (u8)op;
    lk_rq[1] = (u8)flags;
    lk_rq[2] = (u8)st;
    lk_rq[3] = lk_id;
    lk_acked = 0;
    sends = 2;
    sent_at = FRAMES;
    lk_reqs++;
    if (op == RQ_START) {
        lk_pend = 1;
        pend_at = FRAMES;
        say_due = 1;
    } else {
        lk_pend = 0;
    }
}

/* rec.c smp_ui_pop (a stock question not up): -> 1 when the item is link mode's (then dropped) */
NOJT int lk_pop(const u8 *it)
{
    if (it[0] != IT_KEY || it[4] || it[5] || it[6] || (it[7] != K_PLAY && it[7] != K_STOP))
        return 0;
    u32 code = it[7], bit = 1u << (code - K_PLAY);
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    if (taken & bit) {
        if (!down)
            taken &= ~bit;
        return 1;
    }
    if (!down || (flags & F_REPEAT) || !lk_on || !lc_on || smp_func_held)
        return 0;
    int rec = (smp_held_lo >> K_RECORD) & 1u, stop = (smp_held_lo >> K_STOP) & 1u;
    u32 st = transport(), paused = st == 2u ? RF_PAUSED : 0u;
    u32 obj = (u32)REC_OBJ;
    if (code == K_PLAY) {
        if (stop || !obj)
            return 0;
        if (rec) {
            if (st == 1u)
                return 0;                                   /* RECORD + PLAY while playing: stock's */
            request(RQ_START, RF_RECORD | paused, st);
        } else {
            if (LIVE_GET(obj) & 0xFFu)
                return 0;                                   /* live recording runs: stock's punch-out */
            if (st == 1u)
                request(RQ_STOP, 0, st);
            else
                request(RQ_START, paused, st);
        }
    } else {
        if (rec || (st == 0u && !lk_pend))
            return 0;                                       /* RECORD + STOP; STOP with nothing to stop: stock's */
        u32 now = FRAMES, second = lk_rq[0] == RQ_STOP && now - last_stop < SECOND_FRAMES ? RF_SECOND : 0u;
        last_stop = now;
        request(RQ_STOP, second | paused, st);
    }
    taken |= bit;
    return 1;
}

/* live.c lc_poll, live control on: the request's push due, if any -> 1 when one went (or waits for room) */
NOJT int lk_push(void)
{
    if (!sends || lk_acked)
        return 0;
    if (sends == 1u && FRAMES - sent_at < RESEND_FRAMES)
        return 0;
    u8 b[8];
    b[2] = CMD_REQ | 0x80u;
    b[3] = 0;
    b[4] = lk_rq[0];
    b[5] = lk_rq[1];
    b[6] = lk_rq[2];
    b[7] = lk_rq[3];
    if (lc_push(b, 8)) {
        sends--;
        sent_at = FRAMES;
        lk_pushes++;
    }
    return 1;
}

/* our notices go in live control's MESSAGE box (msg.c lc_msg_local), never stock's title-bar line (the User, 2026-12-02: "use the popup
 * layout we use everywhere else"; usbnote.c 835c8c7d) */
static void say(const char *text)
{
    lc_msg_local(text, NOTE_100MS);
    lk_says++;
}

static void apply(const volatile u8 *o)
{
    u32 op = o[0];
    if (op == 0u) {
        lk_on = 0;
        lk_pend = 0;
        sends = 0;
    } else if (op == 1u) {
        lk_on = 1;
    } else if (op == 2u) {
        if (o[3] == lk_id && lk_rq[0] == RQ_START) {
            lk_acked = 1;
            lk_ms = (u16)(o[1] << 8 | o[2]);
        }
    } else if (op == 3u) {
        lk_pend = 0;
        lk_acked = 1;
    } else if (o[1] == lk_id && lk_rq[0] == RQ_STOP) {      /* 4 ACK */
        lk_acked = 1;
    }
}

/* once a UI pass (live.c lc_poll, the UI task): the host's writes, the request's end, the LED, the notice */
NOJT void lk_poll(void)
{
    if (!lc_on) {
        oq_tail = oq_head;
        lk_on = 0;
        lk_pend = 0;
        sends = 0;
        say_due = 0;
    } else {
        while (oq_tail != oq_head) {
            apply(opq[oq_tail & (OPQ - 1u)]);
            oq_tail++;
        }
        u32 st = transport();
        if (!lk_acked && sends != 2u && ((lk_rq[0] == RQ_START && st == 1u)
                                         || (lk_rq[0] == RQ_STOP && st != 1u && st != lk_rq[2])))
            lk_acked = 1;                                   /* the transport moved as asked */
        if (lk_pend && (st == 1u || FRAMES - pend_at > PEND_FRAMES))
            lk_pend = 0;
        if (!lk_on)
            lk_pend = 0;
        if (say_due && lk_pend) {
            say_due = 0;
            say("LINK: START AT BAR");
        }
    }
    u8 want = lk_pend ? (u8)(1u + ((FRAMES / BLINK_FRAMES) & 1u)) : 0u;
    if (want != led && wr_screen_obj) {
        led = want;
        LED_DIRTY(wr_screen_obj);
    }
}

/* rec.c bn_led_walk, the compose's view walk first: PLAY blinking while a start is pending (the first write wins) */
void lk_led(void)
{
    if (!led)
        return;
    u32 lm = LED_MGR();
    if (lm) {
        if (led == 1u)
            LED_SET(lm, LED_PLAY, LED_STEADY, LED_GREEN);
        else
            LED_SET(lm, LED_PLAY, LED_UNLIT, 1u);
        lk_claims++;
    }
}

/* 65 LINK MODE (the MIDI task): checked, queued for the UI pass; READ answered now */
NOJT u32 lk_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4u ? rq[3] : 256u;
    u32 need = op == 2u ? 7u : op == 4u ? 5u : 4u;
    if ((op > 4u && op != 255u) || n != need) {
        *st = ST_ARGS;
        return r;
    }
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    if (op == 255u) {
        rp[r++] = lk_on;
        rp[r++] = lk_pend;
        rp[r++] = (u8)transport();
        return r;
    }
    u32 sr = irq_off();
    if (oq_head - oq_tail >= OPQ) {
        irq_on(sr);
        *st = ST_FULL;
        return r;
    }
    volatile u8 *d = opq[oq_head & (OPQ - 1u)];
    for (u32 k = 0; k < 4u; k++)
        d[k] = k + 3u < n ? rq[3 + k] : 0;
    oq_head++;
    irq_on(sr);
    return r;
}

/* LIVE STATUS's LINK MODE part (10 bytes): on, pending, the last request's op (255 none), flags, id, acked, requests
 * made (u32) */
u32 lk_status(u8 *rp, u32 r)
{
    rp[r++] = lk_on;
    rp[r++] = lk_pend;
    rp[r++] = lk_rq[0];
    rp[r++] = lk_rq[1];
    rp[r++] = lk_rq[3];
    rp[r++] = lk_acked;
    u32 v = lk_reqs;
    rp[r++] = (u8)(v >> 24); rp[r++] = (u8)(v >> 16); rp[r++] = (u8)(v >> 8); rp[r++] = (u8)v;
    return r;
}
