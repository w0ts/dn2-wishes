/* Live control, stage 14 (2026-11-30, docs/design/ui/preset-to-track.md, docs/design/live-control/live-control.md "Stage 14"): PRESET (72),
 * "Load in current track" from the Multitone manager. A +Drive preset goes into a track's sound as a preview; the DN2's YES keeps it,
 * NO (or the host's DISCARD) puts the track's own sound back.
 *
 *   72 PRESET  u8 op:
 *     0 LOAD     u8 bank (0..7 = A..H), u16 slot (1..256), u8 track (0..15, 255 = the active track)
 *                -> u8 state (2: queued, applied at the next UI pass), u8 track (0-based), u8 machine (0), name[16] (NUL)
 *     1 KEEP     -> u8 state (0), u8 was
 *     2 DISCARD  -> u8 state (0), u8 was
 *     3 STATE    -> u8 state (0 none, 1 pending, 2 a LOAD queued), u8 track, u16 seconds pending, u8 how it last ended,
 *                   u8 machine, name[16] (NUL padded ASCII)
 *   how: 0 none, 1 kept by the host, 2 discarded by the host, 3 kept on the DN2 (YES), 4 discarded on the DN2 (NO), 5 dropped (the
 *        kit or the UI pattern changed under it: nothing restored), 6 refused (not now), 7 the slot is empty or unreadable.
 *   Statuses: 2 bad arguments; 4 live control not on (every op, STATE too); 5 queue full; 6 not now (another track holds a preview:
 *   answered at once; the other refusals come at the UI pass and show in STATE's how); 7 REMOTE CONTROL OFF (lc_rx).
 *   KEEP and DISCARD with nothing pending answer status 0 with was 0.
 *
 * The load is the call stock's SysEx "Received PRESET" path makes [R: 0x400d64c4, the case with the library index <= 2047 and the track
 * <= 15]: the library's loader 0x4012f422 (library singleton 0x4018e0a8, vtable + 48; the result a shared pointer in memory, its address
 * in %a0, the arguments (library, index) on the stack) and then the kit's set-sound 0x40031ba4(kit = app + 244, live sound, track),
 * which checks the track, copies the 1,163 bytes into the track's sound through stock's memcpy (the wishes record follows), and tells
 * the views. The library index is bank x 256 + slot - 1 [I]. DISCARD calls the same set-sound with the snapshot as the sound. The
 * snapshot is taken at the first LOAD with the wishes memcpy stub (so the record's entry follows it) and dropped with the memset stub.
 * The PRESET view's own YES lambda 0x400b05a4 is NOT this path: it copies the track's sound out (a save), measured by reading it. */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* 1,500 a second */
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)
#define UI_PATTERN (*(volatile u32 *)0x42432A81u)
#define KIT_POINTER (*(u8 *volatile *)0x800052A0u)
#define APP ((u32 (*)(void))0x4018AC5Au)
#define LIB_GET ((u32 (*)(void))0x4018E0A8u)
#define APP_MODEL ((u32 (*)(u32))0x4003E41Au)               /* (app) -> the object the machine getter reads */
#define MACHINE ((int (*)(u32, u32))0x4003134Eu)            /* (that object, track) -> the machine type; 4 MIDI, -1 none */
#define KIT_SET ((u32 (*)(u32, u32, u32))0x40031BA4u)       /* (kit object, live sound, track) */
#define SR_RELEASE ((void (*)(void *))0x401883ACu)          /* (&shared pointer's control block pointer) */
#define SET_DIRTY ((void (*)(void *))0x4011D5DEu)
#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573Cu)
#define FONT 0x44508ED8u
#define APP_KIT 244u
#define KIT_TRACK0 0x6Cu                                    /* the kit object + 0x6c + 960 t: track t's sound model */
#define KIT_TRACK_STRIDE 960u
#define SOUND_BYTES 1163u
#define NAME_AT 4u                                          /* the live sound's name: 16 bytes at + 4 [R: 0x40043f5e copies them] */
#define MACHINE_AT 222u                                     /* the byte 0x40031ba4 reads as the machine [I] */
#define F_PRESS 0x01u
#define F_REPEAT 0x08u
#define F_RELEASE 0x10u
#define IT_KEY 0
#define K_YES 10u
#define K_NO 12u
#define CMD_PRESET 72u
#define ST_ARGS 2
#define ST_LEASE 4
#define ST_FULL 5
#define ST_NOW 6

enum { H_NONE, H_HOST_KEEP, H_HOST_DISCARD, H_DN2_KEEP, H_DN2_DISCARD, H_DROPPED, H_REFUSED, H_EMPTY };
enum { O_LOAD, O_KEEP, O_DISCARD, O_STATE };

extern volatile u8 lc_on;
extern void *wr_screen_obj;
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
extern int wr_dialog_up(void);
extern int jk_visible(void);
extern void *wish_memcpy_stub(void *dst, const void *src, u32 n);
extern void *wish_memset_stub(void *dst, int c, u32 n);

struct pt_rq { u8 op, trk; u16 idx; };
#define PQ_N 4u                                             /* a power of two */
static struct pt_rq pq[PQ_N] D;
static volatile u32 pq_head D = 0, pq_tail D = 0;           /* head: the MIDI task; tail: the UI task */

static volatile u8 pt_st D = 0;                             /* 0 none, 1 pending */
static volatile u8 pt_how D = 0;
static u8 p_trk D = 0, p_mach D = 0;
static u8 p_name[16] D;
static u32 p_kit D = 0, p_ui D = 0, p_at D = 0;
static volatile u8 ans D = 0;                               /* the DN2's key: 1 YES, 2 NO */
static u8 taken D = 0;                                      /* keys whose press the modal took: bit 0 YES, bit 1 NO */
static u8 shown D = 0;
static u8 snap[SOUND_BYTES] D;                              /* the track's own sound while a preview is pending */
volatile u32 pt_loads D = 0, pt_refused D = 0;

/* track t's live sound: the model's vtable + 40 answers the data's address [R: 0x40031ba4 does the same] */
static u8 *live_of(u32 kit, u32 t)
{
    u32 obj = kit + KIT_TRACK0 + KIT_TRACK_STRIDE * t;
    u32 vt = *(const u32 *)obj;
    if (!vt)
        return 0;
    return (u8 *)((u32 (*)(u32))*(const u32 *)(vt + 40u))(obj);
}

/* stock's library loader: the result (live sound pointer, control block) in RET, its address in %a0 */
static u8 *lib_load(u32 idx, u32 ret[2])
{
    u32 lib = LIB_GET();
    ret[0] = ret[1] = 0;
    __asm__ volatile("move.l %2,-(%%sp)\n\tmove.l %1,-(%%sp)\n\tmove.l %0,%%a0\n\tjsr 0x4012f422\n\taddq.l #8,%%sp"
                     : : "d"(ret), "d"(lib), "d"(idx) : "d0", "d1", "a0", "a1", "cc", "memory");
    return (u8 *)ret[0];
}

static int blocked(void)
{
    return wr_dialog_up() || jk_visible();
}

static void drop_snap(void)
{
    wish_memset_stub(snap, 0, SOUND_BYTES);
}

static void finish(u8 how)
{
    pt_st = 0;
    pt_how = how;
    drop_snap();
}

static void do_load(const struct pt_rq *q)
{
    u32 app = APP(), t = q->trk;
    if (!app || !KIT_POINTER || blocked() || (pt_st && t != p_trk)) {
        pt_how = H_REFUSED;
        pt_refused++;
        return;
    }
    int mt = MACHINE(APP_MODEL(app), t);
    if (mt == 4 || mt == -1) {                              /* stock's own refusal for a MIDI track */
        pt_how = H_REFUSED;
        pt_refused++;
        return;
    }
    u32 kit = app + APP_KIT;
    u8 *lv = live_of(kit, t);
    if (!lv) {
        pt_how = H_REFUSED;
        pt_refused++;
        return;
    }
    if (!pt_st)
        wish_memcpy_stub(snap, lv, SOUND_BYTES);            /* the first LOAD only: the original, record and all */
    u32 ret[2];
    u8 *obj = lib_load(q->idx, ret);
    if (!obj) {                                             /* an empty or unreadable slot: nothing changed */
        if (!pt_st)
            drop_snap();
        pt_how = H_EMPTY;
        pt_refused++;
        return;
    }
    for (u32 k = 0; k < 16u; k++) {
        u8 ch = obj[NAME_AT + k];
        p_name[k] = ch >= 0x20u && ch <= 0x7Eu ? ch : 0;
    }
    p_mach = obj[MACHINE_AT];
    KIT_SET(kit, (u32)obj, t);
    SR_RELEASE(&ret[1]);
    if (!pt_st) {
        p_trk = (u8)t;
        p_kit = (u32)KIT_POINTER;
        p_ui = UI_PATTERN;
        p_at = FRAMES;
        pt_st = 1;
    }
    pt_loads++;
}

/* KEEP: the previewed sound is already the track's; DISCARD: the snapshot goes in by the same set-sound */
static void answer(u32 discard, u8 how)
{
    if (!pt_st)
        return;
    if (discard) {
        u32 app = APP();
        if (app && (u32)KIT_POINTER == p_kit && UI_PATTERN == p_ui)
            KIT_SET(app + APP_KIT, (u32)snap, p_trk);
        else {
            finish(H_DROPPED);                              /* the kit or the pattern is not the one it belongs to */
            return;
        }
    }
    finish(how);
}

/* once a UI pass (live.c lc_poll), live control on or not: the queue, the unit's keys, a changed kit or pattern, the modal's redraw */
NOJT void lc_preset_poll(void)
{
    while (pq_tail != pq_head) {
        struct pt_rq q = pq[pq_tail & (PQ_N - 1u)];
        pq_tail++;
        if (q.op == O_LOAD)
            do_load(&q);
        else
            answer(q.op == O_DISCARD, q.op == O_DISCARD ? H_HOST_DISCARD : H_HOST_KEEP);
    }
    if (ans) {
        u8 a = ans;
        ans = 0;
        answer(a == 2u, a == 2u ? H_DN2_DISCARD : H_DN2_KEEP);
    }
    if (pt_st && ((u32)KIT_POINTER != p_kit || UI_PATTERN != p_ui))
        finish(H_DROPPED);
    u8 want = pt_st && !blocked();
    if (want != shown) {
        shown = want;
        if (wr_screen_obj)
            SET_DIRTY(wr_screen_obj);
    }
}

/* rec.c smp_ui_pop (a stock question not up): the unit's YES / NO answer a pending preview; a press's repeats and release go with it */
NOJT int pt_pop(const u8 *it)
{
    if (it[0] != IT_KEY)
        return 0;
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    if (code != K_YES && code != K_NO)
        return 0;
    u8 b = code == K_YES ? 1u : 2u;
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    if (taken & b) {
        if (!down)
            taken &= (u8)~b;
        return 1;
    }
    if (!pt_st || !down || (flags & F_REPEAT) || ans || blocked())
        return 0;
    taken |= b;
    ans = code == K_YES ? 1 : 2;
    return 1;
}

int pt_visible(void)
{
    return shown;
}

/* 90 WISHES EDIT (wedit.c): the track a preview is pending on, else 0xFF (its DISCARD puts back a snapshot without a host's
 * edit: refused meanwhile, reason 17) */
u32 pt_track(void)
{
    return pt_st == 1u ? (u32)p_trk & 15u : 0xFFu;
}

/* page.c wr_screen, after the other overlays: the small modal */
void pt_draw(void *cv)
{
    if (!shown)
        return;
    static const char head[] = "PREVIEW TRACK ";
    char l1[18];
    u32 k0 = 0;
    for (; head[k0]; k0++)
        l1[k0] = head[k0];
    if (p_trk + 1u >= 10u)
        l1[k0++] = (char)('0' + (p_trk + 1u) / 10u);
    l1[k0++] = (char)('0' + (p_trk + 1u) % 10u);
    l1[k0] = 0;
    char name[17];
    for (u32 k = 0; k < 16u; k++)
        name[k] = p_name[k] ? (char)p_name[k] : ' ';
    name[16] = 0;
    cv_fill(cv, 2, 12, 125, 48, 0);
    cv_fill(cv, 2, 12, 125, 12, 1);
    cv_fill(cv, 2, 48, 125, 48, 1);
    cv_fill(cv, 2, 12, 2, 48, 1);
    cv_fill(cv, 125, 12, 125, 48, 1);
    TEXT(cv, FONT, 6, 38, 0, "%s", l1);
    TEXT(cv, FONT, 6, 28, 0, "%s", name);
    TEXT(cv, FONT, 6, 17, 0, "YES KEEP   NO DISCARD");
}

/* 72 PRESET (the MIDI task: checked and queued for the UI pass) */
NOJT u32 lc_preset_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4 ? rq[3] : 0xFFu;
    if (op > O_STATE || (op == O_LOAD && n < 8u)) {
        *st = ST_ARGS;
        return r;
    }
    struct pt_rq q = {(u8)op, 0, 0};
    if (op == O_LOAD) {
        u32 bank = rq[4], slot = (u32)rq[5] << 8 | rq[6], t = rq[7];
        if (bank > 7u || slot < 1u || slot > 256u || (t > 15u && t != 255u)) {
            *st = ST_ARGS;
            return r;
        }
        q.idx = (u16)(bank * 256u + slot - 1u);
        q.trk = (u8)(t == 255u ? (UI_TRACK & 15u) : t);
    }
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    u8 now = pt_st, how = pt_how;
    if (op == O_STATE) {
        u32 secs = now ? (FRAMES - p_at) / 1500u : 0u;
        u8 queued = pq_head != pq_tail;
        rp[r++] = now ? now : (queued ? 2u : 0u);
        rp[r++] = now ? p_trk : (u8)(UI_TRACK & 15u);
        rp[r++] = (u8)(secs > 65535u ? 255u : secs >> 8);
        rp[r++] = (u8)(secs > 65535u ? 255u : secs);
        rp[r++] = how;
        rp[r++] = now ? p_mach : 0u;
        for (u32 k = 0; k < 16u; k++)
            rp[r++] = now ? p_name[k] : 0u;
        return r;
    }
    if (op == O_LOAD && now && q.trk != p_trk) {            /* one preview at a time, on one track */
        pt_how = H_REFUSED;
        pt_refused++;
        *st = ST_NOW;
        return r;
    }
    u8 queued_load = 0;
    for (u32 k = pq_tail; k != pq_head; k++)
        queued_load |= pq[k & (PQ_N - 1u)].op == O_LOAD;
    if (op != O_LOAD && !now && !queued_load) {             /* nothing to answer: idempotent */
        rp[r++] = 0;
        rp[r++] = 0;
        return r;
    }
    if (pq_head - pq_tail >= PQ_N) {
        *st = ST_FULL;
        return r;
    }
    pq[pq_head & (PQ_N - 1u)] = q;
    pq_head++;
    if (op == O_LOAD) {
        rp[r++] = 2;
        rp[r++] = q.trk;
        rp[r++] = 0;
        for (u32 k = 0; k < 16u; k++)
            rp[r++] = 0;
    } else {
        rp[r++] = 0;
        rp[r++] = now ? now : 2u;
    }
    return r;
}
