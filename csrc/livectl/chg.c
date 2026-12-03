/* Live control, stage 12 (2026-11-30, docs/design/live-control/live-control.md "Stage 12"): change signals, so the host need not poll
 * the pattern. LIVE STATUS (protocol 11) bytes 119..123, protocol 12 adds 124:
 *
 *   119 edit counter (u8, wraps): the low byte of lc_edits. It goes up by one for every change notice a pattern model or a track
 *       model sends its views (hooks.S lc_edit_trk, lc_edit_pat: the two vtable slots 16, patched in coldfire.py), by one when
 *       the UI pattern changes (the UI pass, below), and by one after STEP's note bytes (edit.c, which writes them past stock).
 *   120 the active track, 0..15 (stock's UI track, read when the answer is made)
 *   121 mute / solo counter (u8, wraps): the mute mask or the solo mask changed (settings + 36, + 40; the UI pass)
 *   122 loop / length counter (u8, wraps): the played-page byte, the loop (start, length) as LIVE STATUS reports them, the
 *       pattern's length, its per-track mode or any track's length changed (the UI pass)
 *   123 the UI pattern's index 0..127 (255 when out of range)
 *   124 mixer counter (u8, wraps, protocol 12): any track's VOL, PAN, DEL, REV, CHR or LEVEL (the six bytes MIXER reports for each of the 16
 *       tracks, read from the playing kit as live.c mixer() reads them) differs from the last UI pass: 96 bytes compared
 *
 * Cost: the mixer compare is 96 byte loads and compares in the UI pass (counted by emu_live_ctl13.py); the two hooks are two instructions each, only when a model sends a change notice (an edit, never the tick or the
 * audio path). The UI pass compares 25 words (about 150 instructions); no pattern data is scanned or hashed.
 *
 * All addresses stock OS 1.12, their bytes checked at build time (coldfire.py LC_GUARDS). */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define SEQ_PATTERN (*(u8 *volatile *)0x42C5B9A0u)          /* the playing pattern (what STEPS reads) */
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)
#define UI_PATTERN (*(volatile u32 *)0x42432A81u)           /* project settings + 32 */
#define REC_MUTE (*(volatile u32 *)0x42432A85u)             /* + 36 */
#define REC_SOLO (*(volatile u32 *)0x42432A89u)             /* + 40 */
#define TRK_STRIDE 1701u
#define T_LEN 0x48Cu
#define P_LEN 0x1DD54u
#define P_MODE 0x1DD59u
#define KIT_POINTER (*(u8 *volatile *)0x800052A0u)          /* the playing kit (the ISR's copy), as live.c */
#define SOUND_BASE 52u
#define SOUND_STRIDE 1163u
#define SLOT(s) (0x14u + 2u * (s))
#define KIT_LEVEL(t) (0x14u + 2u * (t))

volatile u32 lc_edits D = 0;                                /* hooks.S counts into it; a u32 so an addq.l is atomic */
volatile u8 lc_mixchg D = 0, lc_lenchg D = 0, lc_fadchg D = 0;
static u8 chg_fad[96] D;                                    /* the last pass's mixer bytes: 16 tracks x (VOL, PAN, DEL, REV, CHR, LEVEL) */
static u32 chg_ready D = 0, chg_ui D = 0, chg_mute D = 0, chg_solo D = 0, chg_loop D = 0;
static u16 chg_len[18] D;

extern u32 lc_loop_put(u8 *rp, u32 r);

static u32 s16(const u8 *p)
{
    return (u32)((u16)((u16)p[0] << 8 | p[1]));
}

/* once a UI pass (live.c lc_poll), live control on or not: the counters stay true whatever the host did */
NOJT void lc_chg_poll(void)
{
    u32 ui = UI_PATTERN, mute = REC_MUTE, solo = REC_SOLO, loop = 0;
    u16 len[18];
    u8 lp[3] = {0, 0, 0};
    const u8 *pat = SEQ_PATTERN;
    lc_loop_put(lp, 0);
    loop = (u32)lp[0] << 16 | (u32)lp[1] << 8 | lp[2];
    for (u32 k = 0; k < 18u; k++)
        len[k] = 0;
    if (pat) {
        len[16] = (u16)s16(pat + P_LEN);
        len[17] = pat[P_MODE];
        for (u32 t = 0; t < 16u; t++)
            len[t] = (u16)s16(pat + TRK_STRIDE * t + T_LEN);
    }
    u32 fdiff = 0;
    const u8 *kit = KIT_POINTER;
    for (u32 t = 0; t < 16u; t++) {                         /* the mixer's bytes, as live.c mixer() reads them: no scan, 96 loads */
        const u8 *sd = kit ? kit + SOUND_BASE + SOUND_STRIDE * t : 0;
        u8 *old = chg_fad + 6u * t;
        u8 v[6];
        v[0] = sd ? sd[SLOT(90)] : 0xFFu;
        v[1] = sd ? sd[SLOT(89)] : 0xFFu;
        v[2] = sd ? sd[SLOT(86)] : 0xFFu;
        v[3] = sd ? sd[SLOT(87)] : 0xFFu;
        v[4] = sd ? sd[SLOT(88)] : 0xFFu;
        v[5] = kit ? kit[KIT_LEVEL(t)] : 0xFFu;
        for (u32 k = 0; k < 6u; k++) {
            fdiff |= v[k] != old[k];
            old[k] = v[k];
        }
    }
    u32 ldiff = loop != chg_loop;
    for (u32 k = 0; k < 18u; k++)
        ldiff |= len[k] != chg_len[k];
    if (chg_ready) {
        if (ui != chg_ui)
            lc_edits++;                                     /* a pattern switch: every step of the UI pattern is another */
        if (mute != chg_mute || solo != chg_solo)
            lc_mixchg++;
        if (ldiff)
            lc_lenchg++;
        if (fdiff)
            lc_fadchg++;
    }
    chg_ready = 1;
    chg_ui = ui;
    chg_mute = mute;
    chg_solo = solo;
    chg_loop = loop;
    for (u32 k = 0; k < 18u; k++)
        chg_len[k] = len[k];
}

/* LIVE STATUS's protocol 11 part (5 bytes) and protocol 12's (1 byte) */
u32 lc_chg_status(u8 *rp, u32 r)
{
    u32 ui = UI_PATTERN;
    rp[r++] = (u8)lc_edits;
    rp[r++] = UI_TRACK & 15u;
    rp[r++] = lc_mixchg;
    rp[r++] = lc_lenchg;
    rp[r++] = ui < 128u ? (u8)ui : 0xFFu;
    rp[r++] = lc_fadchg;                                    /* protocol 12: the mixer counter */
    return r;
}
