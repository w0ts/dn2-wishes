/* USB TRANSFER: a USB mode of our own with one fast channel (2026-12-25, docs/design/system/usb-transfer-mode.md).
 *
 * Stock's USB MIDI device plus a vendor interface (bulk OUT 0x02, IN 0x82). Stock's mode word stays 2 (USB MIDI): while
 * xf_on is set, usbfs.c usbfs_speed puts xf_entry in stock's entry pointer before each SETUP. The mode is asked with
 * command 87, code 18 (usbtmp.c).
 *
 * Stage 1: a library sample's frames as raw blocks. 18 BEGIN and 20 END stay as they are; 101 START says that the frames
 * come on EP2. Each block is a 32-byte header (its own USB transfer), then its data, straight into one of two 64 KB
 * buffers. Who does what:
 *   the USB bottom half   xf_hdr_done, xf_data_done: check the header, post the data's descriptors, mark the buffer full
 *   our task (xf_main)    the sums, then lib.c's smp_lib_raw_put (lib_wr's bounds); the buffer is free again
 * With both buffers full nothing is posted: the controller NAKs and the host waits. */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))
typedef unsigned short u16;

/* stock 1.12 */
#define DTD_GET   ((u32 (*)(void))0x40005764u)              /* a free transfer descriptor, or 0 (in d0: never declared a pointer) */
#define DTD_FREE  ((void (*)(u32 *))0x40005878u)
#define DTD_QUEUE ((int (*)(u32, u32 *))0x40005A86u)        /* (pipe, descriptor): < 0 not queued; pipe 2 = EP2 OUT */
#define RETIRE    ((void (*)(u32))0x400059AAu)              /* a flushed pipe's descriptors freed */
#define REPLY     ((void (*)(u32, const void *))0x40005F30u)   /* (bytes, data): a control IN's data; data is copied */
#define MIDI_SETUP    ((void (*)(u32))0x400044B8u)
#define MIDI_TEARDOWN ((void (*)(void))0x4000436Eu)
#define TASK_CREATE ((void (*)(void *, void (*)(void), u32, void *, u32))0x400012C8u)   /* (tcb, entry, prio, stack, bytes) */
#define TASK_START  ((void (*)(void *))0x40001314u)
#define EV_WAIT   ((void (*)(void *))0x4000141Au)
#define EV_SIGNAL ((void (*)(void *))0x4000155Cu)
#define SETUP0    (*(volatile u32 *)0x4664BF10u)            /* bmRequestType, bRequest, wValue low, high */
#define SETUP1    (*(volatile u32 *)0x4664BF14u)            /* wIndex low, high, wLength low, high */
#define ENDPTFLUSH (*(volatile u32 *)0xFC0B01B4u)
#define ENDPTSTAT  (*(volatile u32 *)0xFC0B01B8u)
#define ENDPTCTRL2 (*(volatile u32 *)0xFC0B01C8u)
#define DQH(n)    ((volatile u32 *)(0x80000000u + 64u * (n)))
#define TICKS     (*(volatile u32 *)0xFC07000Cu)            /* the free-running counter stock times itself with */
#define END_OF_LIST 0xDEAD0001u

#define BLOCK   0x10000u
#define HDR     32u
#define PIECE   0x4000u                                     /* one descriptor: four whole pages */
#define ALIAS   0x08000000u                                 /* the uncached view of RAM */
#define BUF0    (SMP_MIRROR + 0x124000u)                    /* lib.c LSTAGE */
#define BUF1    (SMP_MIRROR + 0x448000u)                    /* .. 0x458000: free up to ident.c's table at + 0x460000 */
#define STACK   (SMP_MIRROR + 0x458000u)
#define STACK_BYTES 0x2000u
#define HDRBUF  (SMP_MIRROR + 0x45A000u)
_Static_assert(!(BUF0 & 0xFFFu) && !(BUF1 & 0xFFFu), "a descriptor's pages");
_Static_assert(0x45A000u + HDR <= 0x460000u, "below the identities");

#define MAGIC   0x31305857u                                 /* 'WX01', little-endian on the wire */
#define KIND_DATA 1u                                        /* 2 COMMAND and 3 ELEKTRON: later stages */
#define VENDOR_MS 0x20u                                     /* bRequest: the Microsoft OS 2.0 set */
#define VENDOR_STATUS 0x21u

enum { X_IDLE = 0, X_RUN = 1, X_DONE = 2, X_ERROR = 3 };
enum { E_NONE = 0, E_HEADER = 1, E_ORDER = 2, E_SHORT = 3, E_SUM = 4, E_WRITE = 5, E_NODTD = 6, E_ENDED = 7 };
enum { B_FREE = 0, B_FILLING = 1, B_FULL = 2 };

u32 xf_on D = 0;                                            /* the mode is on (usbtmp.c sets it) */
volatile u32 xf_state D = 0, xf_err D = 0;
static volatile u32 b_state[2] D = {0, 0};
static u32 b_len[2] D = {0, 0}, b_at[2] D = {0, 0}, b_s1[2] D = {0, 0}, b_s2[2] D = {0, 0};
static u32 fill D = 0, take D = 0;                          /* the buffer filled next, written next */
static u32 total D = 0, asked D = 0, got D = 0;             /* the sample's bytes, the bytes headers named, this block's bytes */
static u32 seq D = 0, dry D = 0;
static volatile u32 done D = 0, writing D = 0;
static u32 wr_ticks D = 0, wr_worst D = 0;
static u32 t_made D = 0;
static u32 tcb[24] D = {0};
static u32 event[2] D = {0, 0};

extern u32 le32(const u8 *p);
extern void put_le32(u8 *p, u32 v);
extern int smp_lib_raw_open(u32 *bytes);
extern int smp_lib_raw_put(u32 at, u32 n, u8 *buf);
extern void smp_lib_raw_drop(void);

static u32 irq_off(void)
{
    u32 sr;
    __asm__ volatile("move.w %%sr, %0\n\tmove.w #0x2700, %%sr" : "=d"(sr) : : "cc", "memory");
    return sr;
}

static void irq_back(u32 sr) { __asm__ volatile("move.w %0, %%sr" : : "d"(sr) : "cc", "memory"); }

static void cache_push(u32 a, u32 n)
{
    for (u32 e = a + n; a < e; a += 16u)
        __asm__ volatile("cpushl %%dc, (%0)" : : "a"(a) : "memory");
}

/* -- receiving: the USB bottom half ------------------------------------------------------------------------------------- */

static void fail(u32 why)
{
    if (xf_state != X_RUN)
        return;
    xf_err = why;
    xf_state = X_ERROR;
    ENDPTCTRL2 |= 1u;                                       /* EP2 OUT stalls: the host's next send fails at once */
}

static int post(u32 at, u32 n, void (*cb)(int, u32))
{
    u32 *t = (u32 *)DTD_GET();
    if (!t)
        return -1;
    t[0] = END_OF_LIST;
    t[1] = n << 16 | 0x80u;
    for (u32 k = 0; k < 5u; k++)
        t[2 + k] = at + ALIAS + 0x1000u * k;
    t[8] = n;
    t[9] = (u32)cb;
    if (DTD_QUEUE(2u, t) >= 0)
        return 0;
    DTD_FREE(t);
    return -1;
}

static void xf_hdr_done(int n, u32 buf);

/* the next header, if a block is still to come and its buffer is free (the bottom half, or with interrupts off) */
static void next_header(void)
{
    if (xf_state != X_RUN || asked >= total || b_state[fill] != B_FREE)
        return;
    b_state[fill] = B_FILLING;
    if (post(HDRBUF, HDR, xf_hdr_done) != 0)
        fail(E_NODTD);
}

static void xf_data_done(int n, u32 buf)
{
    (void)buf;
    if (xf_state != X_RUN)
        return;
    u32 left = b_len[fill] - got, want = left < PIECE ? left : PIECE;
    if (n != (int)want) {
        fail(E_SHORT);
        return;
    }
    got += want;
    if (got < b_len[fill])
        return;
    b_state[fill] = B_FULL;
    fill ^= 1u;
    EV_SIGNAL(event);
    next_header();
}

static void xf_hdr_done(int n, u32 buf)
{
    const u8 *h = (const u8 *)(HDRBUF + ALIAS);
    (void)buf;
    if (xf_state != X_RUN)
        return;
    u32 at = le32(h + 12), len = le32(h + 16);
    if (n != (int)HDR || le32(h) != MAGIC || le32(h + 4) != KIND_DATA) {
        fail(E_HEADER);
        return;
    }
    if (le32(h + 8) != seq || at != asked || len != (total - asked < BLOCK ? total - asked : BLOCK)) {
        fail(E_ORDER);
        return;
    }
    b_at[fill] = at;
    b_len[fill] = len;
    b_s1[fill] = le32(h + 20);
    b_s2[fill] = le32(h + 24);
    got = 0;
    seq++;
    asked += len;
    u32 to = fill ? BUF1 : BUF0;
    for (u32 k = 0; k < len; k += PIECE)
        if (post(to + k, len - k < PIECE ? len - k : PIECE, xf_data_done) != 0) {
            fail(E_NODTD);
            return;
        }
}

/* -- writing: our task -------------------------------------------------------------------------------------------------- */

/* two running sums over the block's big-endian words (a short last word filled with zeros) */
static int sums_ok(u32 k, const u32 *p)
{
    u32 a = 0, b = 0;
    for (u32 n = (b_len[k] + 3u) >> 2; n; n--) {
        a += *p++;
        b += a;
    }
    return a == b_s1[k] && b == b_s2[k];
}

static void write_one(u32 k)
{
    u8 *p = (u8 *)(k ? BUF1 : BUF0);
    u32 e = E_NONE, t = 0;
    for (u32 z = b_len[k]; z & 511u; z++)
        p[z] = 0;
    if (!sums_ok(k, (const u32 *)p))
        e = E_SUM;
    else if (!dry) {
        t = TICKS;
        if (smp_lib_raw_put(b_at[k], b_len[k], p) != 0)
            e = E_WRITE;
        t = TICKS - t;
    }
    if (dry || e)
        cache_push((u32)p, BLOCK);                          /* (stock's block write pushes the lines itself) */
    u32 sr = irq_off();
    wr_ticks += t;
    if (t > wr_worst)
        wr_worst = t;
    if (e)
        fail(e);
    else if (xf_state == X_RUN) {
        done += b_len[k];
        if (done == total)
            xf_state = X_DONE;
    }
    b_state[k] = B_FREE;
    next_header();
    irq_back(sr);
}

void xf_work(void)                                          /* the full buffers, in order (its own function: the checks) */
{
    while (xf_state == X_RUN && b_state[take] == B_FULL) {
        writing = 1;
        write_one(take);
        take ^= 1u;
        writing = 0;
    }
}

void xf_main(void)
{
    for (;;) {
        EV_WAIT(event);
        xf_work();
    }
}

/* -- the mode ------------------------------------------------------------------------------------------------------------ */

/* EP2 OUT emptied. Interrupts off */
static void flush_ep2(void)
{
    do {
        ENDPTFLUSH = 4u;
        while (ENDPTFLUSH & 4u)
            ;
    } while (ENDPTSTAT & 4u);
    RETIRE(2u);
}

static void end_all(void)
{
    if (xf_state == X_RUN) {
        xf_err = E_ENDED;
        xf_state = X_ERROR;
    }
    smp_lib_raw_drop();
}

static void xf_setup(u32 config)
{
    MIDI_SETUP(config);
    for (u32 q = 4; q <= 5u; q++) {                         /* EP2 OUT, EP2 IN: 512 bytes, no zero-length packet */
        volatile u32 *h = DQH(q);
        h[0] = 0x22000000u;
        h[1] = 0;
        h[2] = END_OF_LIST;
        h[3] = 0;
        h[12] = 0;                                          /* stock's list head and tail */
        h[13] = 0;
    }
    ENDPTCTRL2 = 0x00C800C8u;                               /* both ways: bulk, enabled, data toggles reset */
}

static void xf_teardown(void)
{
    u32 sr = irq_off();
    end_all();
    ENDPTCTRL2 = 0;
    flush_ep2();
    irq_back(sr);
    MIDI_TEARDOWN();
}

/* stock's USB MIDI configuration (0x402fc1ce, 0x65 bytes) with its function named and our interface after it */
#define STOCK_CFG ((const u8 *)0x402FC1CEu)
#define CFG_BYTES 0x84u
static u8 cfg[CFG_BYTES] D = {0};
static const u8 MIDI_FN[8] = {8, 11, 0, 2, 1, 1, 0, 0};
static const u8 OURS[23] = {9, 4, 2, 0, 2, 0xFF, 0, 0, 0, 7, 5, 0x02, 2, 0, 2, 0, 7, 5, 0x82, 2, 0, 2, 0};
_Static_assert(9u + sizeof MIDI_FN + 0x5Cu + sizeof OURS == CFG_BYTES, "the configuration");
/* USB 2.01 (a BOS is asked for), one product ID of our own: a PROTOTYPE's, the User decides the released one */
static const u8 DEVICE[18] = {18, 1, 0x01, 2, 0xEF, 2, 1, 64, 0x35, 0x19, 0x58, 0x57, 1, 0, 1, 2, 3, 1};
u32 xf_entry[10] D = {(u32)xf_setup, (u32)xf_teardown, (u32)DEVICE, (u32)cfg, CFG_BYTES, 0, 0, 0x40287C08u, 9, 1};

/* before the mode's first SETUP (usbtmp.c) */
void xf_ready(void)
{
    u32 n = 0;
    for (u32 k = 0; k < 9u; k++)
        cfg[n++] = STOCK_CFG[k];
    for (u32 k = 0; k < sizeof MIDI_FN; k++)
        cfg[n++] = MIDI_FN[k];
    for (u32 k = 9; k < 0x65u; k++)
        cfg[n++] = STOCK_CFG[k];
    for (u32 k = 0; k < sizeof OURS; k++)
        cfg[n++] = OURS[k];
    cfg[2] = (u8)CFG_BYTES;
    cfg[3] = 0;
    cfg[4] = 3;
}

/* -- the control requests stock does not know --------------------------------------------------------------------------- */

#define MS_BYTES 178u
static const u8 BOS[33] = {5, 15, 33, 0, 1,
    28, 16, 5, 0, 0xDF, 0x60, 0xDD, 0xD8, 0x89, 0x45, 0xC7, 0x4C, 0x9C, 0xD2, 0x65, 0x9D, 0x9E, 0x64, 0x8A, 0x9F,
    0, 0, 3, 6, MS_BYTES, 0, VENDOR_MS, 0};
/* the set for Windows 8.1 and later; configuration 0; our function from interface 2: WINUSB; its interface GUID */
static const u8 MS_HEAD[46] = {10, 0, 0, 0, 0, 0, 3, 6, MS_BYTES, 0,  8, 0, 1, 0, 0, 0, 168, 0,  8, 0, 2, 0, 2, 0, 160, 0,
    20, 0, 3, 0, 'W', 'I', 'N', 'U', 'S', 'B', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
static const char MS_NAME[21] = "DeviceInterfaceGUIDs";
static const char MS_GUID[40] = "{6B0C2F5E-3D41-4C8A-9E57-1A7D20C4B863}\0";

static void reply_ms(u32 want)
{
    u8 b[MS_BYTES];
    u32 n = 0;
    for (; n < sizeof MS_HEAD; n++)
        b[n] = MS_HEAD[n];
    b[n++] = 132; b[n++] = 0; b[n++] = 4; b[n++] = 0;       /* a registry property: REG_MULTI_SZ */
    b[n++] = 7; b[n++] = 0; b[n++] = 42; b[n++] = 0;
    for (u32 k = 0; k < 21u; k++) {
        b[n++] = (u8)MS_NAME[k];
        b[n++] = 0;
    }
    b[n++] = 80; b[n++] = 0;
    for (u32 k = 0; k < 40u; k++) {
        b[n++] = (u8)MS_GUID[k];
        b[n++] = 0;
    }
    REPLY(want < n ? want : n, b);
}

/* 32 bytes, little-endian: also command 101's answer */
u32 xf_status(u8 *b)
{
    b[0] = 1;                                               /* the format's version */
    b[1] = (u8)xf_state;
    b[2] = (u8)xf_err;
    b[3] = (u8)(xf_on | dry << 1);
    put_le32(b + 4, total);
    put_le32(b + 8, asked);
    put_le32(b + 12, done);
    put_le32(b + 16, wr_ticks);
    put_le32(b + 20, wr_worst);
    put_le32(b + 24, BLOCK);
    put_le32(b + 28, TICKS);
    return 32u;
}

/* usbfs.S xf_request_hook, the first instruction of stock's request handler -> 1: answered here */
int xf_request(void)
{
    if (!xf_on)
        return 0;
    u32 r = SETUP0, i = SETUP1, want = (i >> 8 & 0xFFu) | (i & 0xFFu) << 8;
    if (r == 0x8006000Fu) {                                 /* GET_DESCRIPTOR, BOS */
        REPLY(want < sizeof BOS ? want : sizeof BOS, BOS);
        return 1;
    }
    if (r >> 16 == (0xC000u | VENDOR_MS) && i >> 16 == 0x0700u) {   /* wIndex 7: the OS 2.0 set */
        reply_ms(want);
        return 1;
    }
    if (r >> 16 == (0xC100u | VENDOR_STATUS)) {
        u8 b[32];
        u32 n = xf_status(b);
        REPLY(want < n ? want : n, b);
        return 1;
    }
    return 0;
}

/* -- command 101 (link.c smp_rx, the MIDI task): op 0 STATUS, 1 START flags (bit 0: received and dropped), 2 STOP ------- */

int xf_busy(void) { return xf_state == X_RUN || writing; }

NOJT u32 xf_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4u ? rq[3] : 0xFFu, bytes = 0;
    if (op == 1u && n == 5u) {
        if (!xf_on || xf_busy() || !smp_lib_raw_open(&bytes)) {
            *st = 4;
            return r + xf_status(rp + r);
        }
        if (!t_made) {
            t_made = 1;
            TASK_CREATE(tcb, xf_main, 4u, (void *)STACK, STACK_BYTES);
            TASK_START(tcb);
        }
        cache_push(BUF0, BLOCK);                            /* no line of an earlier use may land on what USB writes */
        cache_push(BUF1, BLOCK);
        cache_push(HDRBUF, HDR);
        u32 sr = irq_off();
        flush_ep2();
        b_state[0] = b_state[1] = B_FREE;
        fill = take = asked = got = seq = done = wr_ticks = wr_worst = 0;
        total = bytes;
        dry = rq[4] & 1u;
        xf_err = E_NONE;
        xf_state = X_RUN;
        next_header();
        irq_back(sr);
    } else if (op == 2u && n == 4u) {
        u32 sr = irq_off();
        end_all();
        if (xf_on)
            flush_ep2();
        irq_back(sr);
    } else if (op != 0u || n != 4u)
        *st = 2;
    return r + xf_status(rp + r);
}
