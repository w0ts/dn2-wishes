/* Live control, stage 8 (2026-11-25, docs/design/live-control/live-control.md "Stage 8"): CHAIN, PATTERN, TRANSPORT through stock's own
 * code. Only while live control is on (REMOTE CONTROL ON and the host's lease, live.c lc_on); else status 4 (7 with
 * REMOTE CONTROL OFF, as every live request); bad arguments status 2; 8 writes already waiting status 5.
 *
 *   59 CHAIN      u8 op: 0 SET u8 n (2..64), n x u8 pattern (0..127); 1 CLEAR; 255 READ [u8 first]
 *                 SET / CLEAR -> u8 op, u8 n (CLEAR: 1); READ -> u8 mode, u16 count, u16 position (0xFFFF cued),
 *                 u8 first, u8 k, k x u8 pattern (255: an entry that is not one of the 128 patterns)
 *   60 PATTERN    u8 pattern (0..127), u8 how: 0 cue, 1 jump -> u8 pattern, u8 how;
 *                 255 read -> u8 playing, u8 next (255 = the same), u8 mode, u8 transport, u8 jump bits
 *   61 TRANSPORT  u8 op: 0 STOP, 1 PLAY, 2 PAUSE -> u8 op; 255 read -> u8 state (0 stopped, 1 playing, 2 paused)
 *
 * The MIDI task (lc_rx) checks and queues the writes (8 places, one queue, in the order they came); the UI task applies
 * them at its next pass (lc_seq_poll from live.c lc_poll), the task stock's own keys run in:
 *
 *   CHAIN SET   what the PTN view does when a chain is made (0x400fa9c4: PTN held, TRIGs held): the mode set to 2 (chain)
 *               as 0x400fa044 does (stock's getter 0x40047386, its setter 0x40047320(app + 48, 2) only when it differs;
 *               the setter's listener installs the pattern provider), then 0x400fa480(view, vector of pattern numbers):
 *               the entries, stock's "Playing Chain!" notice (0x4005628c(view[120], text)), the cue 0x400d9554(list, n)
 *               and its signal. 0x400fa480 reads nothing of the view but + 120 [R]: a stand-in (lc_ptnv) holds it.
 *   CHAIN CLEAR what PTN + TRIG does on the playing pattern (0x400fadd8: 0x400fa2ea(view, pattern), then 0x400fa044(view,
 *               0)): the UI pattern, the cue of one entry and its signal, the mode 0. 0x400fa2ea reads + 128 (app + 48),
 *               + 160 (0: no kit change cued), + 120 only for that notice, and its 0x4011ca9a(view) + 20 / + 23 / + 44
 *               (+ 44 0: no view to redraw) [R]: the same stand-in.
 *   PATTERN     the program change's way (stock's consumer 0x4002f4a8: SysEx on 0x446488d0, the pattern <= 127, one entry
 *               built on the stack, 0x400d9554(list, 1)): the switch at the pattern's end, the UI pattern left as it is;
 *               the mode set to 0 first when it differs (its listener cues the UI pattern; the cue right after replaces
 *               it). how 1 (jump): then, while the sequencer plays (0x42c5b918 == 1, as jump.c jmp_cued), the DIRECT JUMP
 *               mod's jmp_armed, whatever the DIRECT JUMP setting: the switch at the next step (csrc/jump).
 *   TRANSPORT   STOP what [STOP] does (TransportView 0x40073034, RECORD not held): live recording's window closed when
 *               live (0x40055b68), live recording off (0x40055e06(obj, 0)), stock's stop 0x400d97ca(0, 0).
 *               PLAY what [PLAY] does (0x40072df6, RECORD and STOP not held) when the transport model (0x4018ad00(),
 *               + 72, 0x400f6f90) says it is not playing: stock's start 0x400d806a(0) (a start, or a continue when
 *               paused), then, when live recording runs, the "Live Rec: Quantized" / "Unquantized" notice; nothing when
 *               it plays. PAUSE what [PLAY] does while it plays: live recording off when live (0x40055e06(obj, 0),
 *               0x40055b68), else stock's pause 0x400d929c; nothing when it does not play.
 *
 * All addresses stock OS 1.12, their bytes checked at build time (coldfire.py LC_GUARDS). */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define APP ((u32 (*)(void))0x4018AC5Au)
#define APP_SETTINGS 48u
#define REC_OBJ (*(u8 *volatile *)0x446488C8u)             /* stock's record state object (0x4018b2a4's) */
#define RO_LIVE 625u
#define SX_ON (*(volatile u32 *)0x446488D0u)                /* the program change consumer's test (0x4002f4b8) */
#define MODE_WORD (*(volatile u32 *)0x42432A91u)            /* project settings + 48: 0 pattern, 1 song, 2 chain */
#define UI_PATTERN (*(volatile u32 *)0x42432A81u)           /* project settings + 32 */
#define MODE_GET ((u32 (*)(u32))0x40047386u)                /* (app + 48) */
#define MODE_SET ((void (*)(u32, u32))0x40047320u)          /* (app + 48, mode): the listener told */
#define VIEW_CHAIN ((void (*)(void *, void *))0x400FA480u)  /* (PTN view, vector of u32 patterns) */
#define VIEW_CUE ((void (*)(void *, u32))0x400FA2EAu)       /* (PTN view, pattern) */
#define CUE ((void (*)(void *, u32))0x400D9554u)            /* (entries, n) */
#define Q_POS (*(volatile int *)0x42C4F910u)
#define Q_COUNT (*(volatile u32 *)0x42C4F914u)
#define Q_LIST ((const volatile u8 *)0x42C4F918u)
#define Q_ENTRY 24u
#define PROVIDER (*(volatile u32 *)0x42C5BAC0u)
#define PROV_PATTERN 0x4028C728u                            /* the pattern / chain provider (the song player: 0x402a131c) */
#define SEQ_PATTERN (*(volatile u32 *)0x42C5B9A0u)
#define SEQ_NEXT (*(volatile u32 *)0x42C5B9A4u)             /* the pattern armed for the next boundary */
#define SEQ_ARMED (*(volatile u32 *)0x42C5BAACu)
#define SEQ_PLAYING (*(volatile u32 *)0x42C5B918u)
#define SEQ_STARTED (*(volatile u32 *)0x42C5B994u)
#define P0 0x4121998Cu
#define P_SIZE 122478u
#define KIT0 0x4210D08Cu
#define KIT_SIZE 23921u
#define SEQ_MODEL ((u32 (*)(void))0x4018AD00u)              /* the transport model; + 72 playing as the UI knows it */
#define MODEL_PLAYING ((u32 (*)(u32))0x400F6F90u)
#define SEQ_START ((void (*)(u32))0x400D806Au)
#define SEQ_PAUSE ((void (*)(void))0x400D929Cu)
#define SEQ_STOP ((void (*)(u32, u32))0x400D97CAu)
#define LIVE_GET ((u32 (*)(u32))0x40055DECu)                /* (obj): running and + 625 */
#define LIVE_SET ((void (*)(u32, u32))0x40055E06u)
#define WINDOW_END ((void (*)(u32))0x40055B68u)
#define QUANTISE (*(volatile u32 *)0x42432B4Du)             /* project settings + 236 (0x4004875e) */
#define STR_NEW ((void (*)(void *, const char *, void *))0x401CEAB8u)
#define STR_FREE ((void (*)(void *))0x401CD008u)
#define SAY ((void (*)(u32, void *))0x4005628Cu)            /* (notice object, std::string) */
#define TXT_LIVE_Q ((const char *)0x4021775Au)              /* stock's "Live Rec: Quantized" */
#define TXT_LIVE_U ((const char *)0x4021776Eu)              /* "Live Rec: Unquantized" */

#define ST_ARGS 2
#define ST_LEASE 4
#define ST_FULL 5

#define CH_MAX 64u
#define SQ_N 8u                                             /* a power of two */
enum { OP_CHAIN, OP_CLEAR, OP_CUE, OP_JUMP, OP_STOP, OP_PLAY, OP_PAUSE };
struct lc_sq { u8 op, n, pat[CH_MAX]; };
static struct lc_sq q[SQ_N] D;
static volatile u32 q_head D = 0, q_tail D = 0;             /* head: the MIDI task; tail: the UI task */
volatile u32 lc_qdone D = 0, lc_qrefused D = 0;             /* writes applied; refused at the UI pass or dropped */

/* the PTN view's stand-in: + 20 / + 23 / + 44 (0x4011ca9a), + 120 the notice object, + 128 app + 48, + 160 */
#define PV_NOTICE 30u
#define PV_SETTINGS 32u
u32 lc_ptnv[42] D;
static u32 lc_vec[CH_MAX] D;                                /* the chain's pattern numbers, a std::vector's storage */
static u32 lc_vhdr[3] D;                                    /* ... begin, end, capacity */

extern volatile u8 lc_on;
extern u8 jmp_armed, jmp_pending;                           /* csrc/jump/jump.c: DIRECT JUMP's cue to take */

static u32 pnum(u32 p)                                      /* a pattern's address -> 0..127, else 255 */
{
    u32 d = p - P0;
    return p >= P0 && d % P_SIZE == 0u && d / P_SIZE < 128u ? d / P_SIZE : 255u;
}

static void *ptn_view(u32 app)
{
    for (u32 k = 0; k < 42u; k++)
        lc_ptnv[k] = 0;
    lc_ptnv[PV_NOTICE] = (u32)REC_OBJ;
    lc_ptnv[PV_SETTINGS] = app + APP_SETTINGS;
    return lc_ptnv;
}

static void mode_to(u32 app, u32 m)                         /* as 0x400fa044: the setter only for another mode */
{
    if (MODE_GET(app + APP_SETTINGS) != m)
        MODE_SET(app + APP_SETTINGS, m);
}

static void say(u32 obj, const char *text)
{
    static u32 s[4] D;
    static u32 alloc D;
    s[0] = s[1] = s[2] = s[3] = 0;
    STR_NEW(s, text, &alloc);
    SAY(obj, s);
    STR_FREE(s);
}

/* the program change's cue (0x4002f4cc..0x4002f530): one entry, its padding as stock leaves it unset */
static void cue_one(u32 p)
{
    static u8 e[Q_ENTRY] D;
    u32 a = P0 + P_SIZE * p, k = KIT0 + KIT_SIZE * p;
    e[0] = (u8)(a >> 24); e[1] = (u8)(a >> 16); e[2] = (u8)(a >> 8); e[3] = (u8)a;
    e[4] = (u8)(k >> 24); e[5] = (u8)(k >> 16); e[6] = (u8)(k >> 8); e[7] = (u8)k;
    e[8] = e[9] = e[10] = e[11] = 0xFFu;                    /* +8, +10 s16 -1 */
    e[12] = e[13] = 0;                                      /* +12 u16 0 */
    e[16] = e[17] = e[18] = e[19] = 0xFFu;                  /* +16 -1 */
    e[20] = 0xFFu;
    CUE(e, 1);
}

u32 transport(void)                                         /* 0 stopped, 1 playing, 2 paused (stock's words); linkmode.c's too */
{
    u32 a = SEQ_PLAYING, b = SEQ_STARTED;
    if ((a | b) == 1u)
        return 1;
    return a == 2u || b == 2u ? 2 : 0;
}

static int apply(const struct lc_sq *s)
{
    u32 app = APP(), obj = (u32)REC_OBJ;
    if (!app || !obj)
        return 0;
    switch (s->op) {
    case OP_CHAIN:
        mode_to(app, 2);
        for (u32 k = 0; k < s->n; k++)
            lc_vec[k] = s->pat[k];
        lc_vhdr[0] = (u32)lc_vec;
        lc_vhdr[1] = lc_vhdr[2] = (u32)(lc_vec + s->n);
        VIEW_CHAIN(ptn_view(app), lc_vhdr);
        return 1;
    case OP_CLEAR: {
        u32 p = pnum(SEQ_PATTERN);
        if (p > 127u)
            return 0;
        void *v = ptn_view(app);
        VIEW_CUE(v, p);
        mode_to(app, 0);
        return 1;
    }
    case OP_CUE:
    case OP_JUMP:
        if (!SX_ON || s->pat[0] > 127u)                     /* the program change consumer's guards */
            return 0;
        mode_to(app, 0);
        cue_one(s->pat[0]);
        if (s->op == OP_JUMP) {
            if (SEQ_PLAYING == 1u) {
                jmp_armed = 1;
            } else {
                jmp_armed = 0;
                jmp_pending = 0;
            }
        }
        return 1;
    case OP_STOP:
        if (LIVE_GET(obj) & 0xFFu)
            WINDOW_END(obj);
        LIVE_SET(obj, 0);
        SEQ_STOP(0, 0);
        return 1;
    case OP_PLAY:
        if (MODEL_PLAYING(SEQ_MODEL()) & 0xFFu)
            return 1;                                       /* it plays: [PLAY] would pause; PLAY does nothing */
        if (LIVE_GET(obj) & 0xFFu) {                        /* as the key (0x40072e00): never reached stopped [I] */
            LIVE_SET(obj, 0);
            WINDOW_END(obj);
            return 1;
        }
        SEQ_START(0);
        if (LIVE_GET(obj) & 0xFFu)
            say(obj, QUANTISE ? TXT_LIVE_Q : TXT_LIVE_U);
        return 1;
    default:                                                /* OP_PAUSE */
        if (LIVE_GET(obj) & 0xFFu) {                        /* [PLAY] while live recording: it ends live recording */
            LIVE_SET(obj, 0);
            WINDOW_END(obj);
            return 1;
        }
        if (MODEL_PLAYING(SEQ_MODEL()) & 0xFFu)
            SEQ_PAUSE();
        return 1;
    }
}

/* once a UI pass (live.c lc_poll), the UI task: live control on, the queue applied in order; off, dropped */
NOJT void lc_seq_poll(void)
{
    if (!lc_on) {
        if (q_tail != q_head) {
            lc_qrefused += q_head - q_tail;
            q_tail = q_head;
        }
        return;
    }
    while (q_tail != q_head) {
        if (apply(&q[q_tail & (SQ_N - 1u)]))
            lc_qdone++;
        else
            lc_qrefused++;
        q_tail++;
    }
}

static void put16(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 8); p[1] = (u8)v;
}

static void put32(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 24); p[1] = (u8)(v >> 16); p[2] = (u8)(v >> 8); p[3] = (u8)v;
}

static u32 mode_now(void)
{
    u32 m = MODE_WORD;
    return m > 2u ? 2u : m;                                 /* as the setter clamps it */
}

/* the address of the pattern the sequencer takes at the next pattern end: armed, the one armed; else the pattern provider's
 * peek (0x400d788c: the entry after the position, the first when cued or past the end); the song player's: unknown (0).
 * (csrc/sampler/locks.c too: its sound locks' machines are looked up before it plays) */
u32 lc_next_addr(void)
{
    if (SEQ_ARMED)
        return SEQ_NEXT;
    if (PROVIDER != PROV_PATTERN)
        return 0;
    int pos = Q_POS;
    u32 i = pos < 0 ? 0u : (u32)pos + 1u;
    if (i >= Q_COUNT)
        i = 0;
    const volatile u8 *e = Q_LIST + Q_ENTRY * i;
    return (u32)e[0] << 24 | (u32)e[1] << 16 | (u32)e[2] << 8 | e[3];
}

static u32 next_pattern(void)                               /* its number, 255 unknown */
{
    return pnum(lc_next_addr());
}

static u32 jump_bits(void)
{
    return (jmp_armed ? 1u : 0u) | (jmp_pending ? 2u : 0u) | (SEQ_ARMED ? 4u : 0u);
}

/* LIVE STATUS's stage-8 part (16 bytes) */
u32 lc_seq_status(u8 *rp, u32 r)
{
    u32 play = pnum(SEQ_PATTERN), nx = next_pattern();
    int pos = Q_POS;
    rp[r++] = (u8)transport();
    rp[r++] = (u8)play;
    rp[r++] = (u8)(nx == play ? 255u : nx);
    rp[r++] = (u8)mode_now();
    put16(rp + r, Q_COUNT > 0xFFFFu ? 0xFFFFu : Q_COUNT); r += 2;
    put16(rp + r, pos < 0 ? 0xFFFFu : (u32)pos); r += 2;
    put32(rp + r, lc_qdone); r += 4;
    put32(rp + r, lc_qrefused); r += 4;
    return r;
}

static u32 chain_read(const u8 *rq, u32 n, u8 *rp, u32 r)
{
    u32 first = n >= 5 ? rq[4] : 0, cnt = Q_COUNT;
    if (cnt > 2048u)                                        /* stock's queue holds 2048 (0x400d9554) */
        cnt = 2048u;
    int pos = Q_POS;
    rp[r++] = (u8)mode_now();
    put16(rp + r, cnt > 0xFFFFu ? 0xFFFFu : cnt); r += 2;
    put16(rp + r, pos < 0 ? 0xFFFFu : (u32)pos); r += 2;
    rp[r++] = (u8)first;
    u32 k = first < cnt ? cnt - first : 0;
    if (k > 128u)
        k = 128u;
    rp[r++] = (u8)k;
    for (u32 j = 0; j < k; j++) {
        const volatile u8 *e = Q_LIST + Q_ENTRY * (first + j);
        rp[r++] = (u8)pnum((u32)e[0] << 24 | (u32)e[1] << 16 | (u32)e[2] << 8 | e[3]);
    }
    return r;
}

/* 59 CHAIN, 60 PATTERN, 61 TRANSPORT (the MIDI task: checked; a write waits for the UI pass) */
NOJT u32 lc_seq_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    struct lc_sq s;
    u32 echo = 0;
    s.n = 0;
    if (cmd == 59u) {
        u32 op = n >= 4 ? rq[3] : 256u;
        if (op == 0u) {
            u32 k = n >= 5 ? rq[4] : 0;
            if (k < 2u || k > CH_MAX || n < 5u + k) {
                *st = ST_ARGS;
                return r;
            }
            for (u32 j = 0; j < k; j++) {
                if (rq[5 + j] > 127u) {
                    *st = ST_ARGS;
                    return r;
                }
                s.pat[j] = rq[5 + j];
            }
            s.op = OP_CHAIN;
            s.n = (u8)k;
        } else if (op == 1u) {
            s.op = OP_CLEAR;
            s.n = 1;
        } else if (op != 255u) {
            *st = ST_ARGS;
            return r;
        }
        if (!lc_on) {
            *st = ST_LEASE;
            return r;
        }
        if (op == 255u)
            return chain_read(rq, n, rp, r);
        echo = op << 8 | s.n;
    } else if (cmd == 60u) {
        if (n < 5 || (rq[4] > 1u && rq[4] != 255u) || (rq[4] != 255u && rq[3] > 127u)) {
            *st = ST_ARGS;
            return r;
        }
        if (!lc_on) {
            *st = ST_LEASE;
            return r;
        }
        if (rq[4] == 255u) {
            u32 play = pnum(SEQ_PATTERN), nx = next_pattern();
            rp[r++] = (u8)play;
            rp[r++] = (u8)(nx == play ? 255u : nx);
            rp[r++] = (u8)mode_now();
            rp[r++] = (u8)transport();
            rp[r++] = (u8)jump_bits();
            return r;
        }
        s.op = rq[4] ? OP_JUMP : OP_CUE;
        s.pat[0] = rq[3];
        echo = (u32)rq[3] << 8 | rq[4];
    } else {
        u32 op = n >= 4 ? rq[3] : 256u;
        if (op > 2u && op != 255u) {
            *st = ST_ARGS;
            return r;
        }
        if (!lc_on) {
            *st = ST_LEASE;
            return r;
        }
        if (op == 255u) {
            rp[r++] = (u8)transport();
            return r;
        }
        s.op = (u8)(OP_STOP + op);
        rp[r++] = (u8)op;
    }
    if (q_head - q_tail >= SQ_N) {
        if (cmd == 61u)
            r--;
        *st = ST_FULL;
        return r;
    }
    struct lc_sq *d = &q[q_head & (SQ_N - 1u)];            /* (no memcpy in the chunk: by hand) */
    d->op = s.op;
    d->n = s.n;
    for (u32 j = 0; j < (s.op == OP_CHAIN ? s.n : 1u); j++)
        d->pat[j] = s.pat[j];
    q_head++;
    if (cmd != 61u) {
        rp[r++] = (u8)(echo >> 8);
        rp[r++] = (u8)echo;
    }
    return r;
}
