/* Live control, stage 7 (2026-11-25, docs/design/live-control/live-control.md "Stage 7"): RECORD, stock's own live recording. Only while
 * live control is on (REMOTE CONTROL ON and the host's lease, live.c lc_on); else status 4 (7 with REMOTE CONTROL OFF,
 * as every live request); bad arguments status 2.
 *
 *   58 RECORD  u8 on (0 off, 1 on, 255 read) -> u8 on (the live record state after the next UI pass; 255: now)
 *
 * Stock's record state is one object, 0x4018b2a4() (its pointer kept at 0x446488c8 from power-on) [R]: +617 recording
 * allowed, +624 GRID RECORDING, +625 LIVE RECORDING (armed), +626 STEP RECORDING [R]; stock's live test 0x40055dec(obj)
 * = the sequencer running (0x400d86c0 == 1) and +625 [R]; the RECORD LED is lit exactly when that test is 1 [M].
 * [RECORD] + [PLAY] (TransportView's key handler 0x40072b9e, PLAY with RECORD held, not live: 0x40072e38) calls
 * 0x40055d48(obj, 0) (GRID off), 0x40055e48(obj, 0) (STEP off), 0x40055e06(obj, 1) (LIVE on), then gives the KEYBOARD
 * back when GRID RECORDING took it (TransportView + 136 set: + 136 cleared, 0x40047002(TransportView[116], 1)), and
 * starts the sequencer when it is stopped; [PLAY] alone while live (0x40072e0e) calls 0x40055e06(obj, 0) and
 * 0x40055b68(obj) [R], [M].
 * RECORD 1 runs the same steps, in the UI task (lc_rec_poll from live.c lc_poll), whenever the key would (stock's live
 * test 0), GRID and STEP RECORDING included (the User, 2026-11-25), and never starts or stops the sequencer: the host
 * is the clock.
 * Armed while stopped, stock records from the next start; stock's own STOP clears +625 [M]. RECORD 0 runs [PLAY]'s.
 * The notes: stock's note on 0x40121db2 records them itself while live recording is on (the keys' and PLAY's alike) [M].
 *
 * The TransportView (stock's one, the key handler's object): MainScreenView's own field + 420 (0x40060e72 keeps it there,
 * 0x400619c4), MainScreenView kept at 0x44648980 by 0x4018ea30 (its control block 0x44648984) [R], [M]; used only when
 * its vtable is 0x401e2ca4 and its + 108 is the record object; else a RECORD 1 from GRID or STEP RECORDING is not
 * applied (counted in lc_rrefused) rather than leave the KEYBOARD unlike the key's. Status 6 is no longer used.
 *
 * All addresses stock OS 1.12, their bytes checked at build time (coldfire.py LC_GUARDS). */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define REC_OBJ (*(u8 *volatile *)0x446488C8u)             /* stock's record state object (0x4018b2a4's) */
#define RO_ALLOWED 617u
#define RO_GRID 624u
#define RO_LIVE 625u
#define RO_STEP 626u
#define SEQ_PLAYING (*(volatile u32 *)0x42C5B918u)
#define SEQ_STARTED (*(volatile u32 *)0x42C5B994u)
#define SEQ_RUNNING() ((SEQ_STARTED | SEQ_PLAYING) == 1u)  /* stock's running test 0x400d86c0 */
#define QUANTISE (*(volatile u32 *)0x42432B4Du)            /* project settings + 236: live rec quantised (0x4004875e) */
#define GRID_SET ((void (*)(u32, u32))0x40055D48u)          /* (obj, on): GRID RECORDING */
#define STEP_SET ((void (*)(u32, u32))0x40055E48u)          /* (obj, on): STEP RECORDING (clears +625 too) */
#define LIVE_SET ((void (*)(u32, u32))0x40055E06u)          /* (obj, on): +625, the views told */
#define WINDOW_END ((void (*)(u32))0x40055B68u)             /* (obj): the double-press window (+76) closed */
#define KB_SET ((void (*)(u32, u32))0x40047002u)            /* (TransportView[116], on): KEYBOARD, the views told */
#define MSV (*(u8 *volatile *)0x44648980u)                 /* MainScreenView (0x4018ea30's shared pointer) */
#define MSV_CB (*(u8 *volatile *)0x44648984u)              /* ... its control block (+ 4: the use count) */
#define MSV_TV 420u                                         /* MainScreenView's TransportView */
#define TV_VTABLE 0x401E2CA4u
#define TV_REC 108u
#define TV_SETTINGS 116u
#define TV_KB_TAKEN 136u                                    /* GRID RECORDING took the KEYBOARD (0x40072d8c / 0x40072de4) */

#define ST_ARGS 2
#define ST_LEASE 4

#define RB_ARMED 0x01u                                      /* LIVE STATUS's record byte */
#define RB_RECORDING 0x02u
#define RB_QUANTISED 0x04u
#define RB_GRID 0x08u
#define RB_STEP 0x10u

extern volatile u8 lc_on;

static volatile u8 rec_want D = 0xFFu;                      /* 0 / 1 asked, 0xFF nothing; the MIDI task writes, the UI task reads */
volatile u32 lc_recs D = 0, lc_rrefused D = 0;              /* RECORD sets applied; refused at the UI pass or dropped */

/* the record byte, from stock's state as its getters read it (0x40055dec, 0x40055cca, 0x40055e38, 0x4004875e) */
u32 lc_rec_bits(void)
{
    const u8 *o = REC_OBJ;
    if (!o)
        return 0;
    u32 b = 0;
    if (o[RO_LIVE]) {
        b |= RB_ARMED;
        if (SEQ_RUNNING())
            b |= RB_RECORDING;
    }
    if (QUANTISE)
        b |= RB_QUANTISED;
    if (o[RO_ALLOWED]) {
        if (o[RO_GRID])
            b |= RB_GRID;
        if (o[RO_STEP])
            b |= RB_STEP;
    }
    return b;
}

/* stock's TransportView, or 0 when any link or check fails (the UI task) */
static u8 *lc_tview(u32 o)
{
    const u8 *m = MSV, *cb = MSV_CB;
    if (!m || !cb || !*(const volatile u32 *)(cb + 4u))
        return 0;
    u8 *tv = *(u8 *const volatile *)(m + MSV_TV);
    if (!tv || *(const volatile u32 *)tv != TV_VTABLE || *(const volatile u32 *)(tv + TV_REC) != o)
        return 0;
    return tv;
}

/* once a UI pass (live.c lc_poll), the UI task: live control on, the RECORD asked applied; off, dropped */
NOJT void lc_rec_poll(void)
{
    u8 w = rec_want;
    if (w == 0xFFu)
        return;
    rec_want = 0xFFu;
    u32 o = (u32)REC_OBJ;
    if (!lc_on || !o) {
        lc_rrefused++;
        return;
    }
    const u8 *p = (const u8 *)o;
    if (w && !(lc_rec_bits() & RB_RECORDING)) {            /* as [RECORD] + [PLAY] (0x40072e38: stock's live test 0) */
        u8 *tv = lc_tview(o);
        if (!tv) {
            if (lc_rec_bits() & (RB_GRID | RB_STEP)) {
                lc_rrefused++;
                return;
            }
        }
        GRID_SET(o, 0);
        STEP_SET(o, 0);
        LIVE_SET(o, 1);
        if (tv && tv[TV_KB_TAKEN]) {                        /* the KEYBOARD back, as 0x40072e62..0x40072e7c */
            tv[TV_KB_TAKEN] = 0;
            KB_SET(*(const volatile u32 *)(tv + TV_SETTINGS), 1);
        }
    } else if (!w && p[RO_LIVE]) {                          /* as [PLAY] while live (0x40072e0e) */
        LIVE_SET(o, 0);
        WINDOW_END(o);
    }
    lc_recs++;
}

/* LIVE STATUS's stage-7 part (1 byte) */
u32 lc_rec_status(u8 *rp, u32 r)
{
    rp[r++] = (u8)lc_rec_bits();
    return r;
}

/* 58 RECORD (the MIDI task: checked; a set waits for the UI pass) */
NOJT u32 lc_rec_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (n < 4 || (rq[3] > 1u && rq[3] != 255u)) {
        *st = ST_ARGS;
        return r;
    }
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    u8 on = rq[3];
    if (on == 255u) {
        rp[r++] = (u8)(lc_rec_bits() & RB_ARMED);
        return r;
    }
    rec_want = on;
    rp[r++] = on;
    return r;
}
