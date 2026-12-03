/* The USB black box (2026-11-26, docs/research/coldfire/usb-stall.md): the DN2 sometimes stops answering USB SysEx while its port stays
 * listed on the host. This small record says, at the next stall, where the USB MIDI path stands. Nothing here changes
 * how the DN2 behaves: it reads stock's words, counts what passes through our own code, and shows the result.
 *
 *   ubx_rx      every SysEx the MIDI task routes (link.c smp_rx, first): the last 16 kept (time, length, source,
 *               kind, command), counted
 *   ubx_sample  once a UI pass (live.c lc_poll) and at every USBBOX request (the MIDI task): stock 1.12's USB and
 *               MIDI words read [R] (docs/research/coldfire/usb-stall.md, "The words"), their worst values kept, and since when each
 *               wait has had a waiter
 *   ubx_send_ok our replies and pushes: 1 when stock's sender will neither spin on its ring nor wait for a free
 *               transfer descriptor (a host that has stopped reading: it would spin until stock's 50 ms watchdog);
 *               0: the message is left out and counted
 *   39 USBBOX   (link.c smp_rx, always, REMOTE CONTROL ON or OFF; read-only): sub 0 the summary, sub 1 the last 16
 *               messages
 *   the panel   [TEMPO] held 6 s: this record in seven lines (ubx_draw) over the page body, until [TEMPO] is let go
 *               (2026-11-28: the 1 s hold no longer shows the system meter, which [TEMPO] tapped twice toggles;
 *               csrc/inserts/ovw.c sets meter.c's mtr_box)
 *
 * Stock 1.12's words (read from the code, docs/research/coldfire/usb-stall.md): */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* audio frames, 1,500 a second */
#define W(a) (*(volatile u32 *)(a))
#define USB_STATE    0x4058F220u                            /* 1 up; 0 not configured, or the watchdog found the host not
                                                               reading (0x400042ba) */
#define USB_QUEUED   0x4058F224u                            /* bytes on the IN ring not yet sent */
#define USB_WOFF     0x4058F228u                            /* the ring's write offset */
#define USB_RXPOSTED 0x4058F234u                            /* OUT transfers posted (2 when well) */
#define USB_WDOG_ID  0x4058F214u                            /* the watchdog's timer id: new at every SET_CONFIGURATION */
#define USB_HW       0xFC0B01C4u                            /* ENDPTCTRL1: 0 after a bus reset until configured */
#define DTD_FREE     0x4058F364u                            /* the 32 transfer descriptors' free list (next at +52) */
#define DTD_LO       0x80000200u
#define DTD_HI       0x80000A00u
#define SX_SEM       0x4664C37Cu                            /* SysEx messages the receive path may still post (128) */
#define SX_BITMAP    0x4664C384u                            /* 1,024 SysEx blocks of 160 bytes, a bit each */
#define SX_BLOCKS    0x4664E810u
#define SX_STATUS    0x445090ACu                            /* the receive parser's status byte (0xF0: a SysEx open) */
#define MIDI_TCB     0x445E7764u                            /* the MIDI input task (prio 7) */
#define MIDI_IDLE_W  0x445F03BCu                            /* its input event's waiter: MIDI_TCB while it waits for input */

/* the waits watched: the word holding the waiter (or owner), since when it has held one */
#define NWAIT 6
static const u32 wait_at[NWAIT] = {
    0x4664BDE4u,                                            /* stock's USB writer mutex: owner */
    0x4667BD00u,                                            /* the storage (block I/O) mutex: owner */
    0x4058F354u,                                            /* the transfer descriptors' event: a sender waiting for one */
    0x445FB6B4u,                                            /* the RPC job event: the MIDI task waiting for the main app */
    0x4664C380u,                                            /* SX_SEM's waiter: the receive path waiting, in an interrupt */
    0x4664C808u,                                            /* the SysEx blocks' event: likewise, no block free */
};
static const char *const wait_name[NWAIT] = {"WR", "STO", "DTD", "RPC", "SX", "BLK"};

#define HIST 16u
/* two parallel arrays (an 8-byte struct array indexes with a scale of 8, which the ColdFire has not): the time, and
 * len << 16 | (kind << 4 | source) << 8 | command; kind 0 ours, 1 the RPC (0x10), 2 any other */
static u32 hist_at[HIST] D, hist_w[HIST] D;
static u32 hist_n D = 0;

/* counters (the summary); the stock fix's own (ubx_lone_f7 ..) live in usbrx.c */
volatile u32 ubx_rx_n D = 0, ubx_rx_ours D = 0, ubx_rx_rpc D = 0;
volatile u32 ubx_replies D = 0, ubx_reply_skips D = 0, ubx_push_skips D = 0;
volatile u32 ubx_send_at D = 0;                             /* FRAMES | 1 while one of our sends is in stock's sender */
static u8 last_reply_cmd D = 0;
static u16 last_reply_len D = 0;
static u32 last_reply_at D = 0;
/* sampled */
static u32 wait_who[NWAIT] D, wait_since[NWAIT] D;
static u32 busy_since D = 0;                                /* FRAMES | 1: the MIDI task away from its input wait since */
static u32 q_max D = 0, blk_max D = 0, trips D = 0, configs D = 0, samples D = 0, sample_at D = 0;
static u32 free_min D = 0xFFu, sem_min D = 0xFFFFu, was_state D = 0, was_wd D = 0;
u32 ubx_lone_f7 D = 0, ubx_abandoned D = 0, ubx_freed D = 0, ubx_full_drops D = 0;   /* the stock fix (usbrx.c) */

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

/* the free transfer descriptors, walked with interrupts masked (at most 32, each link checked) */
static u32 dtd_free(void)
{
    u32 sr = irq_off(), n = 0, p = W(DTD_FREE);
    while (p && n < 32u && p >= DTD_LO && p < DTD_HI && !((p - DTD_LO) & 63u)) {
        n++;
        p = W(p + 52u);
    }
    irq_on(sr);
    return n;
}

static u32 blocks_used(void)
{
    u32 n = 0;
    for (u32 k = 0; k < 32u; k++) {
        u32 v = W(SX_BITMAP + 4u * k);
        while (v) {
            v &= v - 1u;
            n++;
        }
    }
    return n;
}

static int sx_sem(void)
{
    return (int)W(SX_SEM);
}

static int midi_idle(void)
{
    return W(MIDI_IDLE_W) == MIDI_TCB;
}

NOJT void ubx_sample(void)
{
    u32 f = FRAMES, st = W(USB_STATE), q = W(USB_QUEUED), wd = W(USB_WDOG_ID);
    if (q > q_max && q < 0x10000u)
        q_max = q;
    if (was_state == 1u && st == 0u && W(USB_HW))
        trips++;                                            /* stock's watchdog: the host stopped reading for 50 ms */
    was_state = st;
    if (wd && wd != was_wd)
        configs++;                                          /* a SET_CONFIGURATION (plug, a host's reopen, a bus reset) */
    was_wd = wd;
    u32 fr = dtd_free();
    if (fr < free_min)
        free_min = fr;
    u32 b = blocks_used();
    if (b > blk_max)
        blk_max = b;
    int s = sx_sem();
    if (s >= 0 && (u32)s < sem_min)
        sem_min = (u32)s;
    for (u32 k = 0; k < NWAIT; k++) {
        u32 who = W(wait_at[k]);
        if (who != wait_who[k])
            wait_since[k] = who ? (f | 1u) : 0;
        wait_who[k] = who;
    }
    if (midi_idle())
        busy_since = 0;
    else if (!busy_since)
        busy_since = f | 1u;
    samples++;
    sample_at = f | 1u;
}

static u32 age(u32 since)
{
    return since ? (FRAMES | 1u) - since : 0;              /* (stamps are FRAMES | 1) */
}

/* link.c smp_rx, first: every SysEx the router hands it (ours, Elektron's RPC, any other) */
NOJT void ubx_rx(const u8 *msg, u32 len, u32 source)
{
    u32 kind = 2, cmd = 0;
    if (len >= 12 && msg[1] == 0x00 && msg[2] == 0x20 && msg[3] == 0x3C) {
        if (msg[4] == 0x7D && msg[5] == 0x01) {             /* ours: pack7(seq, seq, cmd, ..): cmd the group's third */
            kind = 0;
            cmd = msg[9] | ((msg[6] & 0x10u) ? 0x80u : 0u);
            ubx_rx_ours++;
        } else if (msg[4] == 0x10 && msg[5] == 0x00) {      /* the RPC: pack7(seq, seq, 0, 0, op, ..): op the fifth */
            kind = 1;
            cmd = msg[11] | ((msg[6] & 0x04u) ? 0x80u : 0u);
            ubx_rx_rpc++;
        }
    }
    u32 k = hist_n & (HIST - 1u);
    hist_at[k] = FRAMES | 1u;                               /* (| 1: never 0, which reads as an empty entry) */
    hist_w[k] = (len > 0xFFFFu ? 0xFFFFu : len) << 16 | (kind << 4 | (source & 15u)) << 8 | (cmd & 0xFFu);
    hist_n++;
    ubx_rx_n++;
}

/* stock's sender would send LEN bytes now without spinning or waiting (USB down: it drops them at once, also fine) */
NOJT int ubx_send_ok(u32 len, u32 keep)
{
    if (W(USB_STATE) != 1u || !W(USB_HW))
        return 1;
    u32 chunks = (len + 143u) / 144u;                       /* SYSEX_SEND's chunks: a transfer descriptor each */
    int q = (int)W(USB_QUEUED), w = (int)W(USB_WOFF), need = (int)((len + 2u) / 3u) * 4;
    if (q < 0 || q + need > 4091 - (int)keep)
        return 0;
    if (len > 47u && w > 4031 && q >= w - 63)
        return 0;
    return dtd_free() >= chunks + 1u;                       /* one left for the next OUT transfer's repost */
}

void ubx_sent(u32 cmd, u32 len)
{
    last_reply_cmd = (u8)cmd;
    last_reply_len = (u16)len;
    last_reply_at = FRAMES | 1u;
    ubx_replies++;
}

static void put32(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 24); p[1] = (u8)(v >> 16); p[2] = (u8)(v >> 8); p[3] = (u8)v;
}

static void put16(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 8); p[1] = (u8)v;
}

static u32 clamp16(u32 v)
{
    return v > 0xFFFFu ? 0xFFFFu : v;
}

/* 39 USBBOX: sub 0 the summary (156 bytes, docs/research/coldfire/usb-stall.md "USBBOX"), sub 1 the last 16 messages */
NOJT u32 ubx_req(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 sub = n >= 4 ? rq[3] : 0;
    ubx_sample();
    if (sub == 1) {
        u32 sr = irq_off();
        u32 h = hist_n;
        irq_on(sr);
        put32(rp + r, h); r += 4;
        for (u32 k = 0; k < HIST; k++) {                    /* oldest first */
            u32 j = (h + k) & (HIST - 1u);
            put32(rp + r, hist_at[j] ? age(hist_at[j]) : 0xFFFFFFFFu); r += 4;
            put32(rp + r, hist_w[j]); r += 4;               /* len u16, kind << 4 | source, command */
        }
        return r;
    }
    if (sub != 0) {
        *st = 2;
        return r;
    }
    u32 q = W(USB_QUEUED);
    int s = sx_sem();
    rp[r++] = 'U'; rp[r++] = 'B'; rp[r++] = 'X'; rp[r++] = '1';
    put32(rp + r, FRAMES); r += 4;
    rp[r++] = (u8)W(USB_STATE);
    rp[r++] = (u8)W(USB_RXPOSTED);
    rp[r++] = (u8)dtd_free();
    rp[r++] = (u8)free_min;
    put16(rp + r, clamp16(q)); r += 2;
    put16(rp + r, clamp16(q_max)); r += 2;
    put16(rp + r, clamp16(W(USB_WOFF))); r += 2;
    put16(rp + r, blocks_used()); r += 2;
    put16(rp + r, blk_max); r += 2;
    put16(rp + r, s < 0 ? 0u : clamp16((u32)s)); r += 2;
    put16(rp + r, sem_min); r += 2;
    rp[r++] = *(volatile u8 *)SX_STATUS;
    rp[r++] = (u8)((midi_idle() ? 1u : 0u) | (ubx_send_at ? 2u : 0u));
    put32(rp + r, age(busy_since)); r += 4;
    put32(rp + r, ubx_rx_n); r += 4;
    put32(rp + r, ubx_rx_ours); r += 4;
    put32(rp + r, ubx_rx_rpc); r += 4;
    put32(rp + r, ubx_replies); r += 4;
    put32(rp + r, ubx_reply_skips); r += 4;
    extern volatile u32 lc_msgs, lc_waits;
    put32(rp + r, lc_msgs); r += 4;
    put32(rp + r, lc_waits + ubx_push_skips); r += 4;
    put16(rp + r, clamp16(trips)); r += 2;
    put16(rp + r, clamp16(configs)); r += 2;
    put32(rp + r, ubx_lone_f7); r += 4;
    put32(rp + r, ubx_abandoned); r += 4;
    put32(rp + r, ubx_freed); r += 4;
    put32(rp + r, ubx_full_drops); r += 4;
    for (u32 k = 0; k < NWAIT; k++) {
        put32(rp + r, wait_who[k]); r += 4;
        put32(rp + r, age(wait_since[k])); r += 4;
    }
    put32(rp + r, age(ubx_send_at)); r += 4;
    u32 j = (hist_n - 1u) & (HIST - 1u), w = hist_n ? hist_w[j] : 0;
    rp[r++] = (u8)w;
    rp[r++] = (u8)(w >> 8);
    put16(rp + r, w >> 16); r += 2;
    put32(rp + r, hist_n && hist_at[j] ? age(hist_at[j]) : 0xFFFFFFFFu); r += 4;
    rp[r++] = last_reply_cmd;
    rp[r++] = 0;
    put16(rp + r, last_reply_len); r += 2;
    put32(rp + r, age(last_reply_at)); r += 4;
    put32(rp + r, samples); r += 4;
    put32(rp + r, age(sample_at)); r += 4;
    return r;
}

/* ---- the panel: [TEMPO] held 6 s (ovw.c, meter.c mtr_box) ---- */
#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573Cu)
#define FONT 0x44508ED8u                                    /* the grid's label font (msg.c's) */
extern int mtr_big, mtr_box;
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
u32 ubx_draws D = 0;

int ubx_view(void)
{
    return mtr_big && mtr_box;
}

struct line { char s[40]; u32 n; };

static void s_add(struct line *l, const char *t)
{
    while (*t && l->n < sizeof l->s - 1u)
        l->s[l->n++] = *t++;
    l->s[l->n] = 0;
}

static void n_add(struct line *l, u32 v)
{
    char t[11];
    u32 k = 0;
    do {
        t[k++] = (char)('0' + v % 10u);
        v /= 10u;
    } while (v && k < 10u);
    while (k && l->n < sizeof l->s - 1u)
        l->s[l->n++] = t[--k];
    l->s[l->n] = 0;
}

static void secs_add(struct line *l, u32 frames)            /* seconds, one decimal under 100 s */
{
    u32 ds = frames / 150u;
    if (ds < 1000u) {
        n_add(l, ds / 10u);
        s_add(l, ".");
        n_add(l, ds % 10u);
    } else {
        n_add(l, ds / 10u);
    }
    s_add(l, "S");
}

static void kv(struct line *l, const char *k, u32 v)
{
    if (l->n)
        s_add(l, " ");
    s_add(l, k);
    n_add(l, v);
}

NOJT void ubx_draw(void *canvas)
{
    static const int y[7] = {47, 40, 33, 26, 19, 12, 5};
    struct line L[7];
    for (u32 k = 0; k < 7u; k++) {
        L[k].n = 0;
        L[k].s[0] = 0;
    }
    ubx_sample();
    int s = sx_sem();
    kv(&L[0], "USB S", W(USB_STATE));
    kv(&L[0], "RX", W(USB_RXPOSTED));
    kv(&L[0], "Q", W(USB_QUEUED));
    kv(&L[0], "HI", q_max);
    kv(&L[1], "DTD ", dtd_free());
    kv(&L[1], "MIN ", free_min);
    kv(&L[1], "TRIP ", trips);
    kv(&L[1], "CFG ", configs);
    kv(&L[2], "SX ", s < 0 ? 0u : (u32)s);
    kv(&L[2], "MIN ", sem_min);
    kv(&L[2], "BLK ", blocks_used());
    kv(&L[2], "HI ", blk_max);
    if (midi_idle()) {
        s_add(&L[3], "MIDI IDLE");
    } else {
        s_add(&L[3], "MIDI BUSY ");
        secs_add(&L[3], age(busy_since));
    }
    if (hist_n) {
        u32 j = (hist_n - 1u) & (HIST - 1u), w = hist_w[j], kind = w >> 12 & 15u;
        static const char *const kn[3] = {" IN ", " IN RPC ", " IN ? "};
        s_add(&L[3], kn[kind < 3u ? kind : 2u]);
        n_add(&L[3], w & 0xFFu);
        s_add(&L[3], " ");
        secs_add(&L[3], age(hist_at[j]));
    }
    s_add(&L[4], "WAIT");
    u32 any = 0;
    for (u32 k = 0; k < NWAIT; k++)
        if (wait_who[k] && L[4].n < 30u) {
            s_add(&L[4], " ");
            s_add(&L[4], wait_name[k]);
            s_add(&L[4], " ");
            secs_add(&L[4], age(wait_since[k]));
            any = 1;
        }
    if (!any)
        s_add(&L[4], " -");
    kv(&L[5], "IN ", ubx_rx_n);
    kv(&L[5], "OUT ", ubx_replies);
    kv(&L[5], "SKIP ", ubx_reply_skips);
    extern volatile u32 lc_waits;
    kv(&L[5], "PW ", lc_waits + ubx_push_skips);
    kv(&L[6], "F7 ", ubx_lone_f7);
    kv(&L[6], "CUT ", ubx_abandoned);
    kv(&L[6], "DROP ", ubx_full_drops);
    if (ubx_send_at) {
        s_add(&L[6], " SEND ");
        secs_add(&L[6], age(ubx_send_at));
    }
    cv_fill(canvas, 0, 0, 127, 53, 0);
    for (u32 k = 0; k < 7u; k++)
        TEXT(canvas, FONT, 1, y[k], 0, "%s", L[k].s);
    ubx_draws++;
}
