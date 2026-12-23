/* The DN2's parameter reports to the host at one fixed rate (the User, 2026-12-20: "no matter the amount of moving
 * parameters, we should try to send the same number of events per second"). OS 1.12.
 *
 * Stock [R: docs/design/system/overbridge.md "Parameter reports"]: a value set on the DN2 (a knob, a lock, MIDI) reaches
 * the sound's observer 0x4003f6a0, which sends class 05 at once through 0x400d5a54 -> SEND 0x40132eae: one message
 * `30 05 | track | id | value` (6 bytes of payload), its own USB transfer (SEND ends with the stream's flush,
 * 0x401330c8 -> 0x4000501e). One knob turned: about 40 a second, two knobs 80, eight 320.
 *
 * Here SEND's top jumps to obr_send (hooks.S). A class-05 report is not sent: it goes into a queue of (track, id,
 * value), the newest value of a (track, id) replacing the one waiting (its place in the queue kept). The UI pass
 * (page.c wr_poll -> obr_poll) sends the queue's head, one message every OBR_TICKS panel ticks (121 a second): 30 a
 * second, however many values move. Each message is stock's, sent by stock's SEND, so the host reads the same bytes.
 * Every value that moved arrives: a (track, id) leaves the queue only when its newest value is sent.
 *
 * Order: any other message (a host's answer, the active track, a machine's header, ...) first sends the whole queue,
 * then itself: what the host reads is never older than a message stock would have sent before it. A full queue sends
 * its oldest entry at once (stock's way) to make room. The queue is emptied under SEND's own mutex (ob + 1052,
 * stock's recursive lock), so two tasks never send one (track, id) out of order; entries are taken and put with the
 * interrupts off.
 *
 * obr_on (default 1): 0 = every report goes at once, as stock (what is waiting is sent at the next UI pass). */
#include "../wishes/wish.h"

#define D __attribute__((section(".data")))
#define PANEL_TICK  (*(volatile u32 *)0x466768B0u)          /* 121 a second, wraps at 4,096 */
#define OBR_SLOTS   128u                                    /* (track, id) waiting at most */
#define OBR_TICKS   4u                                      /* panel ticks a message: 30.25 a second */
#define OBR_BURST   2u                                      /* messages a UI pass at most (after a long pass) */
#define KIND_REPORT 0x30u
#define CLASS_VALUE 0x05u
#define SEND_MUTEX  1052u                                   /* SEND's lock: ob + 1052 (0x40132ec0) */

typedef u32 (*lock_fn)(void *mutex);
#define MUTEX_LOCK   ((lock_fn)0x40001608u)                 /* stock's recursive mutex */
#define MUTEX_UNLOCK ((lock_fn)0x4000172Au)

extern u32 lc_irq_off(void);
extern void lc_irq_on(u32 sr);
extern u32 obr_real_send(u32 ob, u32 kind, u32 cls, u32 w, const u8 *payload, u32 len, u32 x);   /* stock's SEND (hooks.S) */

struct obr_ent { u16 track, id, value; };

volatile u32 obr_on D = 1;
static struct obr_ent q[OBR_SLOTS] D;
static u32 q_head D = 0, q_n D = 0;
static u32 q_ob D = 0;                                      /* the sender object of the reports waiting */
static u32 credit D = 0, last_tick D = 0;
/* counters for the checks (scripts/emu_obrate.py) */
u32 obr_queued D = 0, obr_merged D = 0, obr_sent D = 0, obr_full D = 0, obr_before D = 0;

/* the head taken (interrupts off) -> 1, or 0 when nothing waits */
static int take(struct obr_ent *e, u32 *ob)
{
    u32 sr = lc_irq_off();
    if (!q_n) {
        lc_irq_on(sr);
        return 0;
    }
    *e = q[q_head];
    *ob = q_ob;
    q_head = (q_head + 1u) % OBR_SLOTS;
    q_n--;
    lc_irq_on(sr);
    return 1;
}

static void send_one(u32 ob, const struct obr_ent *e)
{
    u8 p[6];
    p[0] = (u8)(e->track >> 8); p[1] = (u8)e->track;
    p[2] = (u8)(e->id >> 8);    p[3] = (u8)e->id;
    p[4] = (u8)(e->value >> 8); p[5] = (u8)e->value;
    obr_real_send(ob, KIND_REPORT, CLASS_VALUE, 0u, p, 6u, 0xFFFFFFFFu);
    obr_sent++;
}

/* up to MAX entries sent, oldest first, under SEND's mutex -> how many */
static u32 drain(u32 max)
{
    u32 ob = q_ob, n = 0;
    struct obr_ent e;
    if (!q_n || !ob)
        return 0;
    MUTEX_LOCK((void *)(ob + SEND_MUTEX));
    while (n < max && take(&e, &ob)) {
        send_one(ob, &e);
        n++;
    }
    MUTEX_UNLOCK((void *)(ob + SEND_MUTEX));
    return n;
}

static int is_report(const u32 *a)
{
    return (a[1] & 0xFFu) == KIND_REPORT && (a[2] & 0xFFu) == CLASS_VALUE && (a[3] & 0xFFFFu) == 0u
           && a[5] == 6u && a[6] == 0xFFFFFFFFu && a[4];
}

/* A report queued (interrupts off) -> 1; 0: the queue is full or belongs to another sender */
static int put(u32 ob, const u8 *p)
{
    u32 t = (u32)p[0] << 8 | p[1], id = (u32)p[2] << 8 | p[3], v = (u32)p[4] << 8 | p[5];
    u32 sr = lc_irq_off();
    if (q_n && q_ob != ob) {
        lc_irq_on(sr);
        return 0;
    }
    for (u32 k = 0, at = q_head; k < q_n; k++, at = (at + 1u) % OBR_SLOTS)
        if (q[at].track == t && q[at].id == id) {
            q[at].value = (u16)v;                       /* the newest value, in the place of the first */
            obr_merged++;
            lc_irq_on(sr);
            return 1;
        }
    if (q_n == OBR_SLOTS) {
        lc_irq_on(sr);
        return 0;
    }
    struct obr_ent *e = &q[(q_head + q_n) % OBR_SLOTS];
    e->track = (u16)t; e->id = (u16)id; e->value = (u16)v;
    q_ob = ob;
    q_n++;
    obr_queued++;
    lc_irq_on(sr);
    return 1;
}

/* SEND's top (hooks.S obr_send, with obr_on set): A = SEND's arguments (ob, kind, class, w, payload, length, x).
 * -> 1: queued, SEND returns "sent"; 0: SEND sends it itself, now */
u32 obr_take(const u32 *a)
{
    if (is_report(a)) {
        for (u32 tries = 0; tries <= OBR_SLOTS; tries++) {
            if (put(a[0], (const u8 *)a[4]))
                return 1;
            obr_full++;
            if (!drain(1u))                             /* the oldest out to make room (or another sender's: all) */
                break;
        }
        return 0;
    }
    if (q_n) {
        obr_before++;
        drain(OBR_SLOTS);                               /* everything waiting goes before any other message */
    }
    return 0;
}

/* once a UI pass (page.c wr_poll): one message every OBR_TICKS ticks; all at once when switched off */
void obr_poll(void)
{
    u32 now = PANEL_TICK & 0xFFFu;
    credit += (now - last_tick) & 0xFFFu;
    last_tick = now;
    if (credit > OBR_BURST * OBR_TICKS)
        credit = OBR_BURST * OBR_TICKS;
    if (!q_n) {
        if (credit > OBR_TICKS)
            credit = OBR_TICKS;                         /* idle: the next report goes at once, no burst saved up */
        return;
    }
    if (!obr_on) {
        drain(OBR_SLOTS);
        return;
    }
    u32 n = drain(credit / OBR_TICKS);
    credit -= n * OBR_TICKS;
}
