/* A recalled song that this firmware does not support (recall.h; docs/design/system/recall-records.md, section 5): the DN2
 * asks before anything is loaded, as for such a project in a slot (csrc/mtdata/slotchk112.c, whose window this is):
 *
 *     MADE WITH <NAME> <VER>        or  PART NOT SUPPORTED (another firmware's section that says it must be understood)
 *     LOAD IT? Y/N
 *
 * set.c keeps a copy of the packed message and gives stock nothing, so stock loads nothing and the host's session stays in
 * state 11, as during a long load. The window stays until it is answered. YES: a message of our own in stock's queue makes
 * stock's task come back to set.c, which takes the copy: the load runs where stock runs it, and stock tells the host (state
 * 2). NO: stock's own CANCEL RECALL (states 3 and 1); the DN2's project is untouched. The host leaves state 11 (its cancel,
 * a GET), or another project is loaded on the DN2: the window closes as a NO. A newer recall takes the older one's place.
 *
 * The copy is stock's message task's until QA_OPEN, then the UI pass's until QA_SENT, then the task's again. The UI pass
 * has the higher priority, so a task that is in the middle of its part says so (QA_TASK) and the UI pass waits. */
#include "recall.h"
#include "../mtdata/slotchk.h"

#define SESSION ((u32 (*)(void))0x4019EBB6u)            /* Overbridge's session; its state: + 28 */
#define CANCEL ((void (*)(u32))0x40133E20u)             /* stock's CANCEL RECALL (session) */
#define OB_BASE ((u32 (*)(void))0x4018FBA2u)
#define OB_RX(base) ((base) + 4u + 66632u)              /* the receiver of the first channel; + 1: in a message */
#define OB_QUEUE 0x44624648u                            /* what its task waits for: {u8 37, u32 bytes, u32 address} */
#define POST ((void (*)(u32, u32 *))0x40001896u)        /* (queue, item): stock's post */
#define ST_DATA 11u                                     /* the state in which the host sends the image */
#define Q_NEW ((u32 (*)(u32))0x40120544u)
#define Q_STR ((void (*)(void *, const char *, void *))0x401CEAB8u)     /* std::string(const char *, alloc) */
#define Q_STR_FREE ((void (*)(void *))0x401CD008u)
#define Q_FN_FREE ((void (*)(void *))0x40188366u)
#define Q_WINDOW ((void (*)(void *, void *, void *, void *, int))0x40112D0Eu)  /* ConfirmWindow::ConfirmWindow */
#define Q_OPEN ((void (*)(void *, void *, int))0x4011CB9Eu)             /* View::open(child shared_ptr, 0) */
#define Q_CLOSE ((void (*)(u32))0x4011CB3Eu)                            /* View::close(view): gone at the next screen pass */
#define Q_COUNT_FREE ((void (*)(void *))0x401883ACu)
#define Q_MAIN_VIEW (*(volatile u32 *)0x44648980u)
#define Q_BLOCK_VT 0x401DD7E4u                          /* _Sp_counted_ptr_inplace<ConfirmWindow> */
#define Q_BYTES 0x8Cu
#define HEAD 28u                                        /* an Overbridge message's head */
#define PAYLOAD 8u                                      /* ours: 'TRCY', the question's number */
#define MAGIC 0x54524359u
#define RX_WAIT 3000u                                   /* 2 s for a message of the host's that is half received */
#define TAKE_WAIT 15000u                                /* 10 s until the task has taken ours */

enum { QA_NONE, QA_TASK, QA_OPEN, QA_UP, QA_YES, QA_NO, QA_SENT };
volatile u32 trc_q_state D_ = QA_NONE, trc_q_last D_ = TQ_NONE, trc_q_asks D_ = 0;
char trc_q_line[MT_QLINE] D_ = {0};
static u32 kept_at D_ = 0, kept_n D_ = 0, number D_ = 0;        /* the packed message; the question's number */
static u32 window D_ = 0, loads D_ = 0, news D_ = 0, since D_ = 0;
static u32 item[3] D_ = {0};
static u8 message[HEAD + PAYLOAD] D_ = {0};

extern volatile u32 smp_pj_loads, smp_pj_news;
extern int mt_me(struct mt_self *s);

static u32 session_state(void)
{
    return *(volatile u8 *)(SESSION() + 28u);
}

static void drop_copy(u32 last)
{
    u32 b = kept_at;

    kept_at = kept_n = 0;
    trc_q_last = last;
    trc_q_state = QA_NONE;
    if (b)
        TRC_DELETE(b);
}

/* -- stock's message task ----------------------------------------------------------------------------------------- */

/* the trailer T's song is one this firmware does not support -> 1, the window's first line in LINE */
static int unsupported(const u8 *t, char *line)
{
    static const char PART[] = "PART NOT SUPPORTED";
    struct mt_self me;
    struct mrl_sec s;
    const u8 *stamp = 0;
    u8 last[MT_ID_BODY];
    u32 at = 0, n = 0, k;

    for (k = 0; k < MT_ID_BODY; k++)
        last[k] = 0;
    if (mrl_find(t, MT_SEC_KERNEL, &s) && mrl_records(&s, &stamp, &n, &at) >= 0 && n && mt_me(&me) == 0
        && mt_compatible(&me, stamp, n, last) != MT_OK) {
        mt_slot_line(last, line);
        return 1;
    }
    for (at = 0; mrl_next(t, &at, &s);)
        if (s.number != MT_SEC_KERNEL && s.number != MT_SEC_WISHES && (s.flags & MRL_MUST)) {
            for (k = 0; k < sizeof PART; k++)
                line[k] = PART[k];
            return 1;
        }
    return 0;
}

/* a checked message (N bytes at P, its trailer at T) that must not load before it is asked about -> 1 asked, 0 load it, -1
 * it should be asked about and there is no memory to keep it */
int trc_ask(const u8 *p, u32 n, const u8 *t)
{
    char line[MT_QLINE];
    u32 k;

    if (session_state() != ST_DATA || !unsupported(t, line))
        return 0;                               /* (in another state stock does not load it anyway) */
    if (trc_q_state == QA_TASK)
        return -1;                              /* (two hosts at once: the other channel's task is in the middle of this) */
    trc_q_state = QA_TASK;
    if (kept_at)
        TRC_DELETE(kept_at);
    kept_at = TRC_NEW(n);
    kept_n = kept_at ? n : 0u;
    for (k = 0; k < kept_n; k++)
        ((u8 *)kept_at)[k] = p[k];
    for (k = 0; k < MT_QLINE; k++)
        trc_q_line[k] = line[k];
    number++;
    trc_q_last = TQ_WAITS;
    trc_q_state = QA_OPEN;                      /* (without a copy as well: the UI pass then answers NO for the player) */
    return kept_at ? 1 : -1;
}

/* a SET's message *P, *N: ours after a YES -> 1 and the kept one in its place (trc_ask_done gives it back), -1 ours but
 * of a question that is over, 0 the host's */
int trc_ask_take(u32 *p, u32 *n)
{
    const u8 *m = (const u8 *)*p;

    if (*n != PAYLOAD || mrl_be32(m) != MAGIC)
        return 0;
    if (trc_q_state != QA_SENT || mrl_be32(m + 4) != number)
        return -1;
    trc_q_state = QA_TASK;
    *p = kept_at;
    *n = kept_n;
    return 1;
}

void trc_ask_done(void)
{
    drop_copy(TQ_YES);
}

/* -- the window, the UI pass ---------------------------------------------------------------------------------------- */

static void answer(void *functor, u32 yes)      /* the window's std::function: its invoker */
{
    if (trc_q_state == QA_UP && *(const u32 *)functor == number) {
        window = 0;                             /* (stock closes it after an answer) */
        trc_q_state = yes & 0xFFu ? QA_YES : QA_NO;
    }
}

static int manage(u32 *dest, const u32 *src, int op)    /* its manager: the functor is the question's number */
{
    if (op == 0)
        dest[0] = 0;
    else if (op == 1)
        dest[0] = (u32)src;
    else if (op == 2) {
        dest[0] = src[0];
        dest[1] = src[1];
    } else if (op == 3 && trc_q_state == QA_UP && dest[0] == number) {
        window = 0;                             /* the window went without an answer */
        trc_q_state = QA_NO;
    }
    return 0;
}

static int ram(u32 a)
{
    return a >= 0x40000000u && a < 0x48000000u && !(a & 3u);
}

static int open_window(void)                    /* as slotchk112.c ask() -> 1 up */
{
    u32 main_view = Q_MAIN_VIEW, s1 = 0, s2 = 0, fn[4], sp[2], *blk;
    char alloc = 0;

    if (!ram(main_view) || !ram((u32)(blk = (u32 *)Q_NEW(Q_BYTES))))
        return 0;
    blk[0] = Q_BLOCK_VT;
    blk[1] = 1;
    blk[2] = 1;
    blk[3] = (u32)blk + 16u;
    fn[0] = number;
    fn[1] = 0;
    fn[2] = (u32)manage;
    fn[3] = (u32)answer;
    Q_STR(&s1, trc_q_line, &alloc);
    Q_STR(&s2, "LOAD IT? Y/N", &alloc);
    Q_WINDOW(blk + 4, &s1, &s2, fn, 0);
    Q_STR_FREE(&s2);
    Q_STR_FREE(&s1);
    Q_FN_FREE(fn);
    sp[0] = (u32)blk + 16u;
    sp[1] = (u32)blk;
    window = sp[0];
    trc_q_state = QA_UP;                        /* before it: stock draws the screen in there, and that is a UI pass */
    Q_OPEN((void *)main_view, sp, 0);
    Q_COUNT_FREE(&sp[1]);
    return 1;
}

static void close_window(void)
{
    u32 w = window;

    window = 0;
    if (w)
        Q_CLOSE(w);
}

static void refuse(u32 last)                    /* nothing loads; a host that still waits is told as stock tells it */
{
    drop_copy(last);
    if (session_state() == ST_DATA)
        CANCEL(SESSION());
}

static void start(void)                         /* QA_OPEN */
{
    close_window();                             /* (an older question's) */
    loads = smp_pj_loads;
    news = smp_pj_news;
    if (!kept_at || !open_window()) {
        trc_say("RECALL: NO MEMORY", 50u);
        refuse(TQ_NO);
        return;
    }
    trc_q_asks++;
}

static void put32(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 24);
    p[1] = (u8)(v >> 16);
    p[2] = (u8)(v >> 8);
    p[3] = (u8)v;
}

/* QA_YES: SET 10 1d of PAYLOAD bytes into the task's queue. The head starts a message in stock's receiver and would cut one
 * of the host's that is half there, so it waits for that one's end */
static void send(void)
{
    u32 k, sum = 0;

    if (!since)
        since = TRC_LIVE_FRAMES | 1u;
    if (*(volatile u8 *)(OB_RX(OB_BASE()) + 1u) && TRC_LIVE_FRAMES - since < RX_WAIT)
        return;
    for (k = 0; k < HEAD; k++)
        message[k] = 0;
    message[0] = 0xE0u;                         /* the first channel */
    message[1] = 2;
    message[5] = 1;
    message[14] = 0x10u;                        /* SET .. */
    message[15] = 0x1Du;                        /* .. the project */
    message[21] = PAYLOAD;                      /* all of it, and this piece */
    message[23] = PAYLOAD;
    put32(message + HEAD, MAGIC);
    put32(message + HEAD + 4u, number);
    for (k = 0; k < PAYLOAD; k++)
        sum += message[HEAD + k];
    message[24] = (u8)(sum >> 8);
    message[25] = (u8)sum;
    item[0] = 37u << 24;
    item[1] = HEAD + PAYLOAD;
    item[2] = (u32)message;                     /* (stock's free takes only its own 32 buffers: 0x40004ea4) */
    since = TRC_LIVE_FRAMES;
    trc_q_state = QA_SENT;                      /* before the post: the task may run at once */
    POST(OB_QUEUE, item);
}

static void step(u32 q)
{
    if (q == QA_OPEN) {
        since = 0;
        start();
    } else if (q == QA_NO) {
        refuse(TQ_NO);
    } else if (q == QA_SENT) {
        if (TRC_LIVE_FRAMES - since > TAKE_WAIT) {
            trc_say("RECALL BUSY, AGAIN", 50u);
            refuse(TQ_CLOSED);
        }
    } else if (session_state() != ST_DATA || loads != smp_pj_loads || news != smp_pj_news) {
        close_window();
        refuse(TQ_CLOSED);
    } else if (q == QA_YES) {
        send();
    }
}

void trc_ask_poll(void)                         /* every UI pass; stock's window calls draw, which is a pass inside this one */
{
    static int inside D_ = 0;
    u32 q = trc_q_state;

    if (q == QA_NONE || q == QA_TASK || inside)
        return;
    inside = 1;
    step(q);
    inside = 0;
}
