/* What our own app sees of Total Recall (docs/design/system/recall-records.md, section 6): command 90's op 3, RECALL, and the
 * capability bit that says a build has all of this. Elektron's plugin sees none of it. Runs in the MIDI task and only
 * reads: single words, each whole by itself. */
#include "recall.h"

#define MODIFIED (*(volatile u8 *)0x405CE89Au)          /* stock's "project changed" byte */
#define SLOT (*(volatile u8 *)0x405CE899u)              /* the live project's slot, 0xFF none */
#define PROJECT_ID (*(volatile u32 *)0x41219978u)       /* new at every LOAD, NEW and recall */
#define OP_RECALL 3u
#define VERSION 1u
#define F_MODIFIED 1u
#define F_BUSY 2u                                       /* a recall is being made live */
#define F_NO_SLOT 4u
#define CAP_AT 8u                                       /* BUILDINFO's capability word .. */
#define CAP_RECALL 0x8000u                              /* .. bit 15 */

extern volatile u32 smp_pl_edits, tn_edits, pf_edits;   /* pools.c, tune.c, perf.c: an edit by hand or by a host, each + 1 */
extern u32 ins_edits;                                   /* inserts, send page 2 */

static u32 w32(u8 *p, u32 at, u32 v)
{
    p[at] = (u8)(v >> 24);
    p[at + 1u] = (u8)(v >> 16);
    p[at + 2u] = (u8)(v >> 8);
    p[at + 3u] = (u8)v;
    return at + 4u;
}

/* wedit.c we_rx: 90 op 3 (no arguments) -> 28 bytes: version, op, flags, the question, the last recall's result, the last
 * GET's, u16 samples missing, u32 edits of what lies beside the image, u32 edits of records, u32 project id, u32 recalls;
 * then the missing-lamp box of the recall just counted: LB_, LN_, the genies missing, 0. A build before 2026-12-18's box
 * report answers the first 24: the length tells them apart */
u32 trc_rx(u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 missing = trc_missing == SMP_PL_NONE ? 0xFFFFu : trc_missing, recalls = trc_loads, box = lm_told;

    if (box >> 16 != (recalls & 0xFFFFu))       /* (the UI pass has not seen this recall yet) */
        box = (u32)LB_SOON << 12;

    if (n != 4u) {
        *st = 2;
        return r;
    }
    rp[r++] = VERSION;                          /* (as wedit.c's other answers begin) */
    rp[r++] = OP_RECALL;
    rp[r++] = (u8)((MODIFIED ? F_MODIFIED : 0u) | (trc_busy() ? F_BUSY : 0u) | (SLOT == 0xFFu ? F_NO_SLOT : 0u));
    rp[r++] = (u8)trc_q_last;
    rp[r++] = (u8)trc_result;
    rp[r++] = (u8)trc_why;
    rp[r++] = (u8)(missing >> 8);
    rp[r++] = (u8)missing;
    r = w32(rp, r, ins_edits + smp_pl_edits + tn_edits + pf_edits);
    r = w32(rp, r, wish_edits);
    r = w32(rp, r, PROJECT_ID);
    r = w32(rp, r, recalls);
    rp[r++] = (u8)(box >> 12 & 15u);
    rp[r++] = (u8)(box >> 8 & 15u);
    rp[r++] = (u8)box;
    rp[r++] = 0;
    return r;
}

/* link.c: BUILDINFO's answer, its data at D (N bytes): this build's records travel with the image */
void trc_cap(u8 *d, u32 n)
{
    if (n >= CAP_AT + 4u)
        d[CAP_AT + 2u] |= (u8)(CAP_RECALL >> 8);
}
