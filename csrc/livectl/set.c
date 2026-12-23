/* Live control, stage 6 (2026-11-24, docs/design/live-control/live-control.md "Stage 6"): a USB host sets the scale, the mixer and the
 * mutes through stock's own setters. Only while live control is on (REMOTE CONTROL ON and the host's lease, live.c
 * lc_on); else status 4 (7 with REMOTE CONTROL OFF, as every live request); bad arguments status 2; 16 writes already
 * waiting status 5.
 *
 *   55 SCALE SET  u8 track (255 the active), u8 scale (0..35: 0 Chromatic = stock's -1, i = stock's i - 1),
 *                 u8 root (0..11, 255 unchanged) -> u8 track, u8 scale, u8 root
 *   56 MIXER SET  u8 track (255 the active), u8 param (0 VOL, 1 PAN, 2 DEL, 3 REV, 4 CHR, 5 LEVEL), u8 value (0..127)
 *                 -> u8 track, u8 param, u8 value
 *   57 MUTE SET   u8 which (0 mute; 1, solo, refused since 2026-12-22, below), u16 mask (bit t: track t + 1) -> u8 which,
 *                 u16 the mask asked
 *
 * The MIDI task (lc_rx) only checks and queues; the UI task applies the queue at its next pass (lc_set_poll, from live.c
 * lc_poll), where stock's own pages call the same setters [M] (the emulator: the KEYBOARD SETUP page's encoders E/F/G,
 * the AMP / FX pages' encoders, the LEVEL encoder, [FUNC] + [TRIG], every call and its arguments logged):
 *
 *   scale  the pattern settings' byte +0x21 (P + 0x1dd61) bit 2 set: the track model's setter 0x4005077e(track model,
 *          value) (track + 0x492), else the pattern settings model's 0x4003aa44(model + 44, value) (P + 0x1dd5d);
 *   root   bit 1 set: 0x4005099c(track model, octave x 12 + root) (track + 0x494 the root, + 0x491 the octave, kept:
 *          the octave is read back by stock's getter 0x40050564 first), else 0x4003af50(model + 44, root) (P + 0x1dd5f);
 *          what the page's encoders call through 0x4003be0c / 0x4003bd40 for the active track; here for any track. The
 *          model is the UI pattern's (0x4003efa8(app)), its track models at + 112 + 132 t: used only while that
 *          pattern is the playing one (else refused, counted);
 *   mixer  VOL / PAN / sends: the track's sound model (0x400312fe(app + 244, track)) and stock's setter 0x40037326(model,
 *          parameter id (72 VOL, 71 PAN, 68 DEL, 69 REV, 67 CHR), u16 value, track, p-lock record, 1, 1, 1): what the
 *          page's encoder reaches through the model's vtable + 44 (0x4003780e: the value turned by the encoder's delta,
 *          then that setter with the record flag 1); here the flag is 0 (a host's set never records a lock while live
 *          recording); stock clamps it, writes the kit's slot, tells the views and the frame's voice parameters
 *          (0x4002585a).
 *          The value's low byte is the slot's own, kept, as the encoders keep it; LEVEL: stock's 0x40049556(app + 48,
 *          track, value << 8, 0) as the LEVEL encoder calls it but without its MIDI echo (the low byte is cleared there);
 *   mute   stock's mute setter 0x40049746(app + 48, track, on, 0) for each track whose bit differs ([FUNC] + [TRIG]
 *          calls it with 1, which also echoes CC 94 out when the MIDI settings ask; a CC 94 received from MIDI calls it
 *          with 0, as here).
 *   solo   REMOVED (2026-12-22, the User: "solo does not exist on the dn2 and we should drop that"): which 1 is refused
 *          with status 2, as an unknown which. Stock's solo (project settings + 40, copied to 0x8000521c) silences the
 *          sequencer's trigs of every track outside it while their keys still play (the ISR's test 0x40025ed2 /
 *          0x400264c2), and the DN2's panel can neither show nor clear it. That night a Launchpad's mixer pads, SOLO pads
 *          once the cue had dropped, left T9, T13 and T14 soloed: T1's four trigs went silent until a restart. A solo
 *          set by MIDI CC 93 still reaches stock; LIVE STATUS keeps reporting the solo mask, read only, so a host can warn.
 *
 *   67 PAGES     u8 mask (bit i: page i + 1 = TRIG 9 + i; 0 = all pages) -> u8 mask (the one asked; the mask now in the
 *                 RAM is read back by STEPS' trailing byte and LIVE STATUS's last byte, protocol 9)
 *                 stock's TRIG 9-16 with PAGE held (grid recording): the pattern model's u8 at +0x938 (0x4003b6a0 reads it)
 *                 set by 0x4003b5b0(pattern model, mask), which writes each track's playlist (0x4005147a), then the re-seek
 *                 of every track's next notes 0x400d907a(-1) and a LED redraw. Applied only while the UI pattern is the
 *                 playing one (as SCALE SET; else refused, counted).
 *
 *   68 LOOP      u8 start_step (0..127), u8 len_steps (1..128; 0 = clear: every step plays) -> the two bytes asked (an echo;
 *                 the loop applied is read back by STEPS' data[105..106], LIVE STATUS bytes 117..118, protocol 10; 11 since stage 12)
 *                 the Launchpad's step loop: every track's playlist (data + 0x5a4 count N, + 0x5a5 + 2 i the steps) is written
 *                 here as steps start .. start + len - 1 clipped to that track's length (stock's lists are pages), the byte
 *                 at +0x938 = the pages the loop touches, then the re-seek and the redraw as PAGES.
 *   69 LENGTH    u8 track (255 = every track; 0..15 one track, per-track mode only), u8 steps (1..128) -> the two bytes asked
 *                 stock's 0x4003b620(pattern model, track, steps) (PAGE SETUP's length: stock keeps 2 as the least, and the
 *                 steps past the old length as they were). Per-track mode: 255 sets each track in turn. Stock re-runs its
 *                 page setter after a track's length, so a loop is written again afterwards (clipped to the new lengths).
 *
 * All addresses stock OS 1.12, their bytes checked at build time (coldfire.py LC_GUARDS). */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define SEQ_PATTERN (*(u8 *volatile *)0x42C5B9A0u)          /* the playing pattern */
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)              /* the active track, 0..15 */
#define KIT_POINTER (*(u8 *volatile *)0x800052A0u)          /* the playing kit */
#define REC_MUTE (*(volatile u32 *)0x42432A85u)             /* project settings + 36: the mute mask stock's setter keeps */
#define APP ((u32 (*)(void))0x4018AC5Au)
#define TRK_BASE ((u32 (*)(u32))0x4003EFA8u)                /* (app) -> the UI pattern's model */
#define TRK_SCALE_SET ((void (*)(u32, int))0x4005077Eu)     /* (track model, -1..34) */
#define PS_SCALE_SET ((void (*)(u32, int))0x4003AA44u)      /* (pattern settings model, -1..34) */
#define TRK_OCT_GET ((u32 (*)(u32))0x40050564u)             /* (track model) -> the root's octave (+0x491) */
#define TRK_ROOT_SET ((void (*)(u32, int))0x4005099Cu)      /* (track model, octave x 12 + root) */
#define PS_ROOT_SET ((void (*)(u32, int))0x4003AF50u)       /* (pattern settings model, root; stored mod 12) */
#define SND_MODEL ((u32 (*)(u32, u32))0x400312FEu)          /* (app + 244, track) -> the track's sound model */
#define LEVEL_SET ((void (*)(u32, u32, u32, u32))0x40049556u)   /* (app + 48, track, u16, MIDI echo) */
#define MUTE_SET ((void (*)(u32, u32, u32, u32))0x40049746u)    /* (app + 48, track, on, MIDI echo) */
/* (sound model, id, u16, track, p-lock record when live recording, after-hook, tell the views, 1) */
#define SND_SET ((void (*)(u32, u32, u32, u32, u32, u32, u32, u32))0x40037326u)
#define APP_KIT 244u
#define APP_SETTINGS 48u
#define TB_PS 44u                                           /* the pattern model + 44: its settings model */
#define TB_TRACK0 112u                                      /* ... + 112 + 132 t: track t's model */
#define TB_TRACK_STRIDE 132u
#define TOBJ_TRACK 16u                                      /* a track model's + 16: its data (pattern + 1701 t) */
#define TRK_STRIDE 1701u
#define P_KB_FLAGS 0x1DD61u                                 /* bit 1 ROOT, bit 2 SCALE per track */
#define P_SCALE 0x1DD5Du
#define P_ROOT 0x1DD5Fu
#define T_SCALE 0x492u
#define T_ROOT 0x494u
#define SCALE_MAX 34
#define PAGES_SET ((void (*)(u32, u32))0x4003B5B0u)         /* (pattern model, mask & 0xff): stores +0x938, the playlists */
#define RESEEK ((void (*)(u32))0x400D907Au)                 /* (-1): every track's next notes sought again */
#define LED_DIRTY ((void (*)(void *))0x4011D5F4u)
#define LEN_SET ((void (*)(u32, u32, u32))0x4003B620u)      /* (pattern model, track, steps): PAGE SETUP's length */
#define TRK_LEN ((u32 (*)(u32))0x4004F896u)                 /* (track model) -> the track's length in steps */
#define TB_PAGES 0x938u                                     /* the pattern model's played-page mask (u8) */
#define T_PLAYN 0x5A4u                                      /* a track's played list: count (u8), + 1 the steps (u16 each) */
#define P_MODE 0x1DD59u                                     /* the pattern's per-track length mode */
#define SOUND_BASE 52u
#define SOUND_STRIDE 1163u
#define SLOT(s) (0x14u + 2u * (s))

#define ST_ARGS 2
#define ST_LEASE 4
#define ST_FULL 5

extern volatile u8 lc_on;
extern void *wr_screen_obj;

#define SQ_N 16u                                            /* a power of two */
struct lc_set { u8 cmd, trk, a, b, c; };
static struct lc_set sq[SQ_N] D;
static volatile u32 sq_head D = 0, sq_tail D = 0;           /* head: the MIDI task; tail: the UI task */
volatile u32 lc_sets D = 0, lc_srefused D = 0;              /* writes applied; refused at the UI pass or dropped */

static const u8 mix_id[5] = {72, 71, 68, 69, 67};           /* VOL PAN DEL REV CHR: stock's parameter ids [M] */
static const u8 mix_slot[5] = {90, 89, 86, 87, 88};         /* ... their sound slots (stock's 0x400dbe28) [M] */

/* the UI pattern's model, if it is the playing pattern (its track T's data is the playing pattern's), else 0 */
static u32 pattern_model(const u8 *pat, u32 t, u32 *trk)
{
    u32 app = APP();
    if (!app || !pat || t > 15u)
        return 0;
    u32 tb = TRK_BASE(app);
    u32 obj = tb + TB_TRACK0 + TB_TRACK_STRIDE * t;
    if (*(const u32 *)(obj + TOBJ_TRACK) != (u32)(pat + TRK_STRIDE * t))
        return 0;
    *trk = obj;
    return tb;
}

static int set_scale(const struct lc_set *s)
{
    const u8 *pat = SEQ_PATTERN;
    u32 trk = 0, tb = pattern_model(pat, s->trk, &trk);
    if (!tb)
        return 0;
    u8 fl = pat[P_KB_FLAGS];
    const u8 *tp = pat + TRK_STRIDE * s->trk;
    int v = (int)s->a - 1;                                  /* name index -> stock's value (0 Chromatic = -1) */
    int now = (signed char)((fl & 0x04u) ? tp[T_SCALE] : pat[P_SCALE]);
    now = now < 0 ? -1 : now > SCALE_MAX ? SCALE_MAX : now; /* as stock's getters read it (0x40050744, 0x4003aa0a) */
    if (v != now) {                                         /* the page calls a setter only for a new value [M] */
        if (fl & 0x04u)
            TRK_SCALE_SET(trk, v);
        else
            PS_SCALE_SET(tb + TB_PS, v);
    }
    if (s->b < 12u && s->b != ((fl & 0x02u) ? tp[T_ROOT] : pat[P_ROOT])) {
        if (fl & 0x02u)
            TRK_ROOT_SET(trk, (int)(TRK_OCT_GET(trk) & 0xFFu) * 12 + (int)s->b);
        else
            PS_ROOT_SET(tb + TB_PS, (int)s->b);
    }
    return 1;
}

static u8 lp_s D = 0, lp_n D = 0, lp_m D = 0;               /* the loop set by 68: start, steps, the page byte it wrote (0: none) */

/* the loop written as every track's list, clipped to the track's length (stock's own getter 0x4004f896), and the byte of
 * the pages it touches (bit i: steps 16 i ..; 0 when no loop) */
static void put_lists(u32 tb)
{
    u32 e = lp_s + lp_n - 1u;
    lp_m = lp_n ? 0xFFu << (lp_s >> 4) & 0xFFu >> (7u - (e >> 4)) : 0u;
    for (u32 t = 0; t < 16u; t++) {
        u32 obj = tb + TB_TRACK0 + TB_TRACK_STRIDE * t, len = TRK_LEN(obj), n = 0;
        u8 *td = *(u8 **)(obj + TOBJ_TRACK);
        for (u32 i = lp_s; n < lp_n && i < len; i++, n++) {
            td[T_PLAYN + 1u + 2u * n] = 0;                  /* the step, u16 big-endian, below 128 */
            td[T_PLAYN + 2u + 2u * n] = (u8)i;
        }
        td[T_PLAYN] = (u8)n;
    }
    *(u8 *)(tb + TB_PAGES) = lp_m;
}

/* 67 PAGES, 68 LOOP, 69 LENGTH: all three end with the re-seek and the redraw stock's TRIG 9-16 handler makes */
static int set_pages(const struct lc_set *s)
{
    u32 trk = 0, tb = pattern_model(SEQ_PATTERN, 0, &trk);
    if (!tb)
        return 0;
    if (s->cmd == 67u) {
        PAGES_SET(tb, s->a);
        lp_m = 0;
    } else if (s->cmd == 68u) {
        lp_s = s->trk;
        lp_n = s->a > 128u - lp_s ? 128u - lp_s : s->a;     /* steps past 127 do not exist */
        put_lists(tb);
    } else {
        u32 t = s->trk == 255u ? 0u : s->trk, last = s->trk == 255u ? 15u : t;
        for (; t <= last; t++)                              /* pattern-wide mode: the track is not read, once is enough but 16 are the same */
            LEN_SET(tb, t, s->a);
        if (lp_m && *(const u8 *)(tb + TB_PAGES) == lp_m)   /* stock's setter wrote its pages' lists again */
            put_lists(tb);
    }
    RESEEK(0xFFFFFFFFu);
    if (wr_screen_obj)
        LED_DIRTY(wr_screen_obj);                           /* stock redraws its page LEDs from the mask on compose */
    return 1;
}

/* STEPS and LIVE STATUS: the played-page mask of the UI pattern when it is the playing one (else 0), then the loop's start and
 * length (0, 0 when none is set, or the byte is not the loop's: PAGES or the panel's own gesture set it) */
u32 lc_loop_put(u8 *rp, u32 r)
{
    u32 trk = 0, tb = pattern_model(SEQ_PATTERN, 0, &trk), m = tb ? *(const u8 *)(tb + TB_PAGES) : 0u, on = m && m == lp_m;
    rp[r++] = (u8)m;
    rp[r++] = on ? lp_s : 0u;
    rp[r++] = on ? lp_n : 0u;
    return r;
}

static int set_mixer(const struct lc_set *s)
{
    u32 app = APP();
    const u8 *kit = KIT_POINTER;
    if (!app || !kit)
        return 0;
    u32 t = s->trk, v = s->b;
    if (s->a == 5u) {
        LEVEL_SET(app + APP_SETTINGS, t, v << 8, 0);
        return 1;
    }
    u32 obj = SND_MODEL(app + APP_KIT, t);
    if (!obj || !*(const u32 *)obj)
        return 0;
    const u8 *slot = kit + SOUND_BASE + SOUND_STRIDE * t + SLOT(mix_slot[s->a]);
    SND_SET(obj, mix_id[s->a], v << 8 | slot[1], t, 0, 1, 1, 1);
    return 1;
}

static int set_mute(const struct lc_set *s)
{
    u32 app = APP();
    if (!app)
        return 0;
    u32 want = (u32)s->a << 8 | s->b, now = REC_MUTE;   /* (which is 0: lc_set_rx refuses the solo) */
    for (u32 t = 0; t < 16u; t++) {
        u32 on = (want >> t) & 1u;
        if (((now >> t) & 1u) == on)
            continue;
        MUTE_SET(app + APP_SETTINGS, t, on, 0);
    }
    return 1;
}

/* once a UI pass (live.c lc_poll), the UI task: live control on, the queue applied; off, it is dropped */
NOJT void lc_set_poll(void)
{
    if (!lc_on) {
        if (sq_tail != sq_head) {
            lc_srefused += sq_head - sq_tail;
            sq_tail = sq_head;
        }
        return;
    }
    while (sq_tail != sq_head) {
        const struct lc_set *s = &sq[sq_tail & (SQ_N - 1u)];
        int ok = s->cmd == 55u ? set_scale(s) : s->cmd == 56u ? set_mixer(s) : s->cmd >= 67u ? set_pages(s) : set_mute(s);
        if (ok)
            lc_sets++;
        else
            lc_srefused++;
        sq_tail++;
    }
}

static void put32(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 24); p[1] = (u8)(v >> 16); p[2] = (u8)(v >> 8); p[3] = (u8)v;
}

/* LIVE STATUS's stage-6 part (8 bytes) */
u32 lc_set_status(u8 *rp, u32 r)
{
    put32(rp + r, lc_sets); r += 4;
    put32(rp + r, lc_srefused); r += 4;
    return r;
}

/* 55 SCALE SET, 56 MIXER SET, 57 MUTE SET, 67 PAGES, 68 LOOP, 69 LENGTH (the MIDI task: checked and queued for the UI pass) */
NOJT u32 lc_set_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (n < (cmd == 67u ? 4u : cmd > 67u ? 5u : 6u)) {
        *st = ST_ARGS;
        return r;
    }
    struct lc_set s = {(u8)cmd, rq[3], n > 4u ? rq[4] : 0u, n > 5u ? rq[5] : 0u, 0};
    int bad;
    if (cmd == 67u) {                                       /* PAGES: the mask is the only argument (any u8) */
        s.trk = 0;
        s.a = rq[3];
        bad = 0;
    } else if (cmd == 68u)                                  /* LOOP: start 0..127 (trk), length 0..128 (a) */
        bad = s.trk > 127u || s.a > 128u;
    else if (cmd == 69u)                                    /* LENGTH: track (trk), steps 1..128 (a); one track: per-track mode */
        bad = (s.trk > 15u && s.trk != 255u) || s.a < 1u || s.a > 128u || (s.trk != 255u && !(SEQ_PATTERN && SEQ_PATTERN[P_MODE]));
    else if (cmd == 57u)
        bad = s.trk != 0u;                                  /* which: 0 mute only (solo removed, above); the mask is any u16 */
    else if (cmd == 55u)
        bad = (s.trk > 15u && s.trk != 255u) || s.a > 35u || (s.b > 11u && s.b != 255u);
    else
        bad = (s.trk > 15u && s.trk != 255u) || s.a > 5u || s.b > 127u;
    if (bad) {
        *st = ST_ARGS;
        return r;
    }
    if (!lc_on) {
        *st = ST_LEASE;
        return r;
    }
    if (cmd < 58u && cmd != 57u && s.trk == 255u)
        s.trk = UI_TRACK & 15u;
    if (sq_head - sq_tail >= SQ_N) {
        *st = ST_FULL;
        return r;
    }
    sq[sq_head & (SQ_N - 1u)] = s;
    sq_head++;
    if (cmd != 67u) {
        rp[r++] = s.trk;
        rp[r++] = s.a;
        if (cmd < 58u)
            rp[r++] = s.b;
    } else
        rp[r++] = s.a;
    return r;
}
