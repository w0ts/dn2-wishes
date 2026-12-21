/* Wishes' side of Multitone's LOAD / NEW question on stock 1.12's screen (2026-11-29, the User: "the project by other
 * project popup, we need to fix also in wishes").
 *
 * The question itself is boot112.c's (shared with stage 1, byte for byte): mt112_poll opens its window (stock's
 * MultiChoiceWindow as a two-row list since 2026-12-16, UP / DOWN redraw it by themselves; ConfirmWindow before) over
 * MainScreenView and returns 1 on every pass while it is up. wr_poll turned that 1 into stock's dirty byte (SET_DIRTY)
 * on every pass, so stock redrew the whole screen on every UI pass for as long as the question was up (the CPU, and a
 * window that could open over a page still being built or over the screen saver).
 *
 * Here, as stage 1's csrc/multitone/s1quest.c does (copied, not included: stage 1's build stays byte-identical):
 *   - the question waits for stock's UI to be up and idle on its main page: MainScreenView this screen's, the
 *     screen's view list unchanged from pass to pass with no screen saver on top, and stock's dirty byte clear, all
 *     for IDLE_TICKS panel ticks in a row over at least IDLE_PASSES passes; if that never happens, it still opens
 *     after LATE_TICKS of passes with MainScreenView this screen's (a hold with no question would leave only stock's
 *     own PROJECT menu to release it);
 *   - the screen is marked dirty ONCE when the window opens (mt112_asked 0 -> 1) and once when it closes (1 -> 2
 *     START NEW or 3 LOAD A PROJECT), never on the passes in between: stock's own isDirty decides then, as for its own questions.
 * mt112_poll still runs every pass once the question may open (the hold's release by stock's LOAD / NEW, the stamps),
 * and on every pass when nothing is held. */
#include "../mtdata/boot.h"

typedef unsigned int u32;

#define SET_DIRTY   ((void (*)(void *))0x4011D5DEu)  /* stock: screen + 32 = 1 (the draw 0x4011d60a reads it) */
#define TICK        (*(volatile u32 *)0x466768B0u)  /* stock's panel tick, 0..4095 (wraps), 121 a second */
#define TICK_MASK   0xFFFu
#define MAIN_VIEW   0x44648980u                      /* MainScreenView's shared_ptr (boot112.c Q_MAIN_VIEW) */
#define LIST_WALK   32                               /* views looked at, at most (7 at rest on the main page) */
#define SAVER_VT    0x40205C94u                      /* TimeoutView, the screen saver's black view (page.c) */
#define IDLE_TICKS  30u                              /* ~0.25 s of a quiet main page */
#define IDLE_PASSES 3u
#define LATE_TICKS  1210u                            /* ~10 s: the question opens anyway */

#define D_ __attribute__((section(".data")))
volatile u32 wr_q_idle D_ = 0;                       /* ticks the main page has been quiet (the checks read them) */
volatile u32 wr_q_passes D_ = 0;                     /* quiet passes in a row */
volatile u32 wr_q_up D_ = 0;                         /* ticks since MainScreenView was first this screen's */
volatile u32 wr_q_dirty D_ = 0;                      /* screens marked dirty here (open + close) */
volatile u32 wr_q_late D_ = 0;                       /* 1: opened by LATE_TICKS, not by a quiet main page */
static volatile u32 tick_at D_ = 0, ticking D_ = 0, asked_seen D_ = 0, list_count D_ = 0, list_top D_ = 0;

static int ram_ok(u32 a)
{
    return a >= 0x40000000u && a < 0x48000000u && !(a & 3u);
}

/* MainScreenView is this screen's (MINE), and its view list is the same as on the last pass with no screen saver on
 * top: -> 1. The list as stock's draw 0x4011d60a walks it (the first node at +28, the end at +20, the view at
 * node + 8, the next node at node + 0). */
static int page_settled(void *screen, u32 *mine)
{
    u32 s = (u32)screen, mv = *(volatile u32 *)MAIN_VIEW, end, n, top = 0, count;
    int same;

    *mine = ram_ok(mv) && *(volatile u32 *)(mv + 44u) == s;
    if (!*mine)
        return 0;
    end = s + 20u;
    n = *(volatile u32 *)(s + 28u);
    for (count = 0; count < LIST_WALK && n != end; count++) {
        if (!ram_ok(n))
            return 0;
        top = *(volatile u32 *)(n + 8u);
        n = *(volatile u32 *)n;
    }
    same = n == end && count == list_count && top == list_top;
    list_count = count;
    list_top = top;
    return same && count && ram_ok(top) && *(volatile u32 *)top != SAVER_VT;
}

/* the question may open on this pass: stock's main page up and quiet (IDLE_TICKS, IDLE_PASSES), or LATE_TICKS */
static int ready(void *screen, int dirty)
{
    u32 mine, now = TICK & TICK_MASK, dt = ticking ? (now - tick_at) & TICK_MASK : 0u;
    int settled = page_settled(screen, &mine);

    tick_at = now;
    ticking = 1;
    if (!mine) {
        wr_q_idle = wr_q_passes = wr_q_up = 0;
        return 0;
    }
    wr_q_up += dt;
    if (settled && !dirty) {
        wr_q_idle += dt;
        wr_q_passes++;
    } else
        wr_q_idle = wr_q_passes = 0;
    if (wr_q_idle >= IDLE_TICKS && wr_q_passes >= IDLE_PASSES)
        return 1;
    if (wr_q_up >= LATE_TICKS) {
        wr_q_late = 1;
        return 1;
    }
    return 0;
}

/* from wr_poll, every pass; DIRTY: stock's dirty byte as wr_poll finds it here */
void wr_quest_poll(void *screen, int dirty)
{
    if (mt112_armed && !mt112_asked && !ready(screen, dirty))
        return;                                     /* not yet: stock's page as it is, nothing of ours */
    mt112_poll(screen);                             /* (its 1 "the window is up" is not a redraw: see above) */
    if (mt112_asked != asked_seen) {                /* opened, answered (or a new hold): one redraw */
        asked_seen = mt112_asked;
        wr_q_dirty++;
        SET_DIRTY(screen);
    }
}
