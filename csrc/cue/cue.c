/* CUE to USB (2026-11-30, the User; docs/design/sampling/cue-usb.md has the design and the measurements).
 *
 * CUE MODE, "click and a half" on FUNC: FUNC pressed and let go, then pressed again within a second AND HELD: cue mode,
 * for as long as FUNC stays down (momentary, as a held FUNC page); letting FUNC go leaves it. A plain FUNC held + [TRIG]
 * stays stock's quick mute, untouched. While in cue mode:
 *   [TRIG n] tapped: track n DIM   (dim purple): its dry pair to the cue AND it stays on main and its sends;
 *   [TRIG n] held 0.4 s: BRIGHT    (bright purple): cue only: off the main bus (MAIN OUT, the headphones, USB /
 *                                   Overbridge main) and its three sends at 0;
 *   the same on the cued track turns it off; another track moves the cue (ONE track at a time, the User: "one single/solo
 *   cued track (to be cpu aware)");
 *   KNOB A: the cue volume 0..127, never applied here: reported in LIVE STATUS for jank (its analog DAC volume);
 *   KNOB B: the balance 0..127 of the HEADPHONE MIX the USB stereo pair carries while a track is cued:
 *           L = main L x (127 - B) / 127 + track L x B / 127, R the same (B 0: main alone, 127: the track alone);
 *   the 16 [TRIG] LEDs all purple: the cued one (DIM or BRIGHT) at full brightness (97), the other 15 very dim (83);
 *   with no track cued, all 16 very dim (2026-12-01, the User: "all the keys purple, very dimmed, and only the
 *   active/cued one very bright purple").
 * Outside cue mode the [TRIG] LEDs are stock's (2026-12-01, the User on the DN2: the purple only while cue mode is held);
 * the cue itself stays set and heard.
 * The cue, A and B are run-time only (never saved); the cue stays whatever the USB host does.
 * ONLY WITH JANK AS THE DAC (2026-12-01, the User: "can the cue mode only enable when jank is connected and in audio/dac
 * mode?", "audio/dac mode" = jank with NO Launchpad). Cue mode is entered only while jank_dac() holds, all four of:
 *   usbfs_on                 mode 5 on the full-speed configuration: the host is full speed only (jank's ESP32-S3) and
 *                            the DN2 is in USB AUDIO/MIDI (csrc/usbfs);
 *   the IN stream runs       usbfs_rec.in_pkts (+0x64, one a millisecond while the host reads the audio) moved within
 *                            the last second (sampled at each UI pass and at the FUNC press);
 *   live control's host      REMOTE CONTROL ON (set_remote) and a live request within the 10 s lease (live.c lc_at);
 *   no Launchpad             (2026-12-02, protocol 15) the role jank declared: LIVE ON with bit 1 (LC_DAC, "jank is the
 *                            audio DAC, no Launchpad") and not bit 0 (the note push, a Launchpad). A jank image from before
 *                            protocol 15 declares nothing: it sends LIVE ON 0 alone (jank firmware/main/usb_lp.c live_pump:
 *                            jdl_want_push(s_lpx_up)), which leaves live control off; for it, as before, lc_on 0 with a
 *                            live request within the lease counts as jank alone.
 * Otherwise the click and a half is not ours: FUNC and every key go to stock (FUNC held + [TRIG] its quick mute), the
 * knobs too. When it stops holding (jank unplugged, a Launchpad plugged, the stream stopped, the lease over), at the next
 * UI pass: cue mode is left as if FUNC were let go (the [TRIG] LEDs stock's again; a [TRIG] still down keeps its release
 * dropped but decides nothing; FUNC's release is no tap), and a cue made by the keys is cleared (a BRIGHT track back on
 * main and its sends, the USB pair stock's): without jank nothing could undo it. A cue made by CUE SET (76, the host's,
 * e.g. jank's Launchpad cue pads) is the host's and stays.
 * The system meter does not read FUNC (since 2026-11-28 it is [TEMPO] tapped twice; meter.c mtr_key only clears
 * mtr_func_ended on FUNC items), so the click and a half belongs to the cue alone.
 *
 * How (no DSP code changes; every frame word is one stock's ColdFire itself sends):
 *   - the main bus: stock's AUDIO ROUTING TO MAIN, the project settings' long + 264 (bit t set: off main), copied by
 *     0x40025a58 to 0x80005374 on a settings change and by the audio ISR into the frame (+0x2c / +0x2e, 0x4002748a) every
 *     frame (measured); the DSP skips bit t's track in its main-bus sum (sw 0x1c2038), its own stereo block untouched.
 *     cue_frame (link.c smp_mod_apply, earlier in the same ISR) writes 0x80005374 = settings + 264 | the cue's bit while
 *     BRIGHT, and the settings' word once when it ends;
 *   - the sends: each voice slot playing the cued track gets 0 in its DEL / REV / CHR cells (86, 87, 88, measured:
 *     stock's setter ids 68 / 69 / 67) of the modulated row, after stock's modulation, as fxs_frame does;
 *   - the USB pair: stock's mode-5 fill (stocklink hooks.S skl_usbout) makes each sample as two EMAC products,
 *     -(d3 x ch A) - (d4 x ch A+1) (stock's mono fold, 0.5 / 0.5); with a cue it takes cue_usb: x = main (channels 0, 1),
 *     y = the track's pair (2 + 2t, 3 + 2t), d3 = -(127 - B) / 127, d4 = -B / 127 (Q31; B 0 gives d3 = -1.0 exactly:
 *     main as stock's USB OUT MAIN sends it). The same two products a sample as stock's mono path, two more channel reads.
 * The state is one u16 (cue_state: mode << 8 | track), stored at once by the UI task (keys) or the MIDI task (CUE SET,
 * live.c 76), read by the audio ISR. With no cue ever set, nothing here writes a stock word. */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef signed char s8;

#define D __attribute__((section(".data")))

#define FRAMES       (*(volatile u32 *)0x4058F8D4u)       /* 1,500 a second */
#define SETTINGS     0x42432A61u                          /* the project settings (mute + 36, 0x42432a85) */
#define SET_TO_MAIN  (SETTINGS + 264u)                    /* AUDIO ROUTING TO MAIN, bit t set: off main (0x40025ae4) */
#define ISR_TO_MAIN  (*(volatile u32 *)0x80005374u)
#define KIT          (*(volatile u32 *)0x800052A0u)
#define VOICE_SOUND(b) (*(volatile u32 *)(0x800052A8u + 4u * (u32)(b)))
#define MIRROR_CELL(b, s) ((volatile u16 *)(0x800068E4u + 34u + 202u * (u32)(b) + 2u * (u32)(s)))
#define CELL_DEL     86u
#define CELL_REV     87u
#define CELL_CHR     88u

#define LED_MGR      ((u32 (*)(void))0x4018AD9Cu)
#define LED_SET      ((void (*)(u32, u32, u32, u32))0x4002C318u)
#define LED_DIRTY    ((void (*)(void *))0x4011D5F4u)
#define LED_TRIG0    26u
#define LED_STEADY   2u
#define CUE_IDLE_LED 83u                                  /* palette: magenta 82..97 (no purple): level 2, 4/0/4 of 63
                                                             in all three LED INTENSITY sets (82 is 1/0/1 at low, middle) */
#define CUE_FULL_LED 97u                                  /* ... the brightest (32 / 48 / 63) */

#define IT_KEY       0
#define IT_KNOB      1
#define F_PRESS      0x01u
#define F_REPEAT     0x08u
#define F_RELEASE    0x10u
#define K_FUNC       17u
#define K_TRIG1      25u
#define TAP_MAX      750u                                 /* frames: FUNC down at most 0.5 s is a click */
#define ARM_FOR      1500u                                /* frames: the second press within a second of the click */
#define HOLD_FR      600u                                 /* frames: a [TRIG] held 0.4 s is a hold */
#define KNOB_A       1u
#define KNOB_B       2u

#define LC_LEASE     (1500u * 10u)                        /* live.c's lease: a live request within 10 s */
#define STREAM_FOR   1500u                                /* frames: an IN packet within the last second */
#define REC_IN_PKTS  (0x64u / 4u)                         /* usbfs_rec.in_pkts, as a word index */

#define CUE_NONE     0u
#define CUE_DIM      1u
#define CUE_BRIGHT   2u

volatile u16 cue_state D = 0;                             /* mode << 8 | track; mode 0: no cue */
volatile u8 cue_on D = 0;                                 /* cue mode: FUNC held after the click */
volatile u8 cue_vol D = 100;                              /* knob A: the cue volume, reported only */
volatile u8 cue_bal D = 64;                               /* knob B: the headphone mix's balance */
volatile u32 cue_usb[5] D = {0, 0, 0, 0, 0};              /* skl_usbout: on, d3, d4, channel L, channel R (cue_frame) */
u32 cue_sets D = 0;                                       /* (the checks) gestures and CUE SETs applied */
u32 cue_frames D = 0;                                     /* (the checks) frames with a cue */
u32 cue_led_claims D = 0;                                 /* (the checks) LED claims */
u32 cue_refused D = 0;                                    /* (the checks) click and a half refused: not jank as the DAC */
u32 cue_drops D = 0;                                      /* (the checks) cue mode left because jank stopped being the DAC */
static u8 by_key D = 0;                                   /* the cue was made by the keys (cleared when jank goes) */
static u32 pk_seen D = 0, pk_at D = 0;                    /* the last in_pkts seen, FRAMES | 1 when it moved */
static u32 was_bright D = 0, was_usb D = 0;               /* (the ISR) what the last frame wrote */
static u32 func_at D = 0, func_alone D = 0, armed_until D = 0, armed D = 0;
static u32 eaten D = 0;                                   /* the [TRIG] keys whose press was ours: their repeats, release */
static u32 trig_t D = 0xFFu, trig_at D = 0;               /* the [TRIG] pressed in cue mode, not decided yet */
static u32 led_sig D = 0xFFFFFFFFu, chg_seen D = 0;

static u32 rd32(u32 a)                                    /* the settings' longs sit at odd addresses */
{
    const volatile u8 *p = (const volatile u8 *)a;
    return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3];
}

u32 cue_mode(void)
{
    return (u32)(cue_state >> 8) & 3u;
}

u32 cue_track(void)
{
    return (u32)cue_state & 15u;
}

/* the one setter: mode 0 clears; anything else is MODE on track T (one at a time: it moves) */
void cue_set(u32 mode, u32 t)
{
    cue_state = mode == CUE_NONE ? 0 : (u16)(mode << 8 | (t & 15u));
    cue_sets++;
}

/* jank as the DAC (the head): full-speed mode 5, its IN stream running, live control's host, no Launchpad */
static int jank_dac(void)
{
    extern u8 set_remote;
    extern volatile u8 lc_on;
    extern volatile u32 lc_at;
    extern u32 usbfs_on;
    extern volatile u32 usbfs_rec[];
    u32 now = FRAMES, pk = usbfs_rec[REC_IN_PKTS];
    if (pk != pk_seen) {
        pk_seen = pk;
        pk_at = now | 1u;
    }
    /* signed: the stamp's | 1 may be a frame ahead, and the MIDI task may stamp lc_at after NOW was read */
    u8 role = lc_on;
    int alone = (role & 3u) == 2u || role == 0u;            /* declared DAC (protocol 15), or an older jank's LIVE ON 0 */
    return usbfs_on && pk_at && (int)(now - pk_at) <= (int)STREAM_FOR && set_remote && lc_at &&
           (int)(now - lc_at) <= (int)LC_LEASE && alone;
}

static void toggle(u32 mode, u32 t)                       /* the same again turns it off, else MODE on T */
{
    by_key = 1;
    if (cue_mode() == mode && cue_track() == t)
        cue_set(CUE_NONE, 0);
    else
        cue_set(mode, t);
}

static u32 clamp127(int v)
{
    return v < 0 ? 0u : v > 127 ? 127u : (u32)v;
}

/* rec.c smp_ui_pop, after FUNC's state is known, every key and knob item: 1 when the item is ours (dropped). FUNC itself
 * always goes on (stock's, and the send / insert pages' FUNC tap) */
int cue_key(const u8 *it, u32 code, u32 flags, int func_held)
{
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    int repeat = (flags & F_REPEAT) != 0;
    (void)func_held;
    if (it[0] == IT_KNOB) {
        func_alone = 0;
        armed = 0;
        if (cue_on && (code == KNOB_A || code == KNOB_B)) {
            int d = (s8)it[8];
            if (code == KNOB_A)
                cue_vol = (u8)clamp127((int)cue_vol + d);
            else
                cue_bal = (u8)clamp127((int)cue_bal + d);
            return 1;
        }
        return 0;
    }
    if (it[0] != IT_KEY)
        return 0;
    int trig = code >= K_TRIG1 && code < K_TRIG1 + 16u;
    u32 bit = trig ? 1u << (code - K_TRIG1) : 0;
    if (trig && (eaten & bit)) {                          /* the press was ours: its repeats and its release too */
        u32 t = code - K_TRIG1;
        if (t == trig_t && (!down || FRAMES - trig_at >= HOLD_FR)) {
            toggle(FRAMES - trig_at >= HOLD_FR ? CUE_BRIGHT : CUE_DIM, t);   /* held 0.4 s (a repeat) or let go */
            trig_t = 0xFFu;
        }
        if (!down)
            eaten &= ~bit;
        return 1;
    }
    if (code == K_FUNC) {
        if (repeat)
            return 0;
        if (down) {
            cue_on = armed && (int)(armed_until - FRAMES) >= 0;   /* pressed again within a second of the click */
            if (cue_on && !jank_dac()) {
                cue_on = 0;                               /* not jank as the DAC: stock's FUNC */
                cue_refused++;
            }
            func_at = FRAMES;
            func_alone = !cue_on;
            armed = 0;
            if (cue_on) {
                extern void ins_func_push(void), fxp_func_used(void);
                ins_func_push();                          /* FUNC held for the cue: its release is no FUNC tap */
                fxp_func_used();
            }
        } else if (cue_on) {
            cue_on = 0;                                   /* FUNC let go: cue mode left */
        } else if (func_alone && FRAMES - func_at <= TAP_MAX) {
            func_alone = 0;
            armed = 1;
            armed_until = FRAMES + ARM_FOR;
        }
        return 0;
    }
    if (!down || repeat)
        return 0;
    func_alone = 0;                                       /* any other press: FUNC is a modifier now */
    armed = 0;
    if (!cue_on || !trig)
        return 0;
    trig_t = code - K_TRIG1;                              /* in cue mode: decided on its release or at 0.4 s */
    trig_at = FRAMES;
    eaten |= bit;
    return 1;
}

/* link.c smp_mod_apply, every frame after stock's modulation (before the frame fill reads 0x80005374 and the USB fill
 * reads cue_usb): see the head */
void cue_frame(void)
{
    u32 st = cue_state, mode = (st >> 8) & 3u, t = st & 15u;
    u32 bright = mode == CUE_BRIGHT, usb = mode != CUE_NONE;
    if (!usb && !was_usb)
        return;                                           /* no cue now nor last frame: nothing written */
    if (bright) {
        ISR_TO_MAIN = rd32(SET_TO_MAIN) | 1u << t;
        u32 snd = KIT + 52u + 1163u * t;
        for (u32 b = 0; b < 16u; b++) {
            if (VOICE_SOUND(b) != snd)
                continue;
            *MIRROR_CELL(b, CELL_DEL) = 0;
            *MIRROR_CELL(b, CELL_REV) = 0;
            *MIRROR_CELL(b, CELL_CHR) = 0;
        }
    } else if (was_bright) {
        ISR_TO_MAIN = rd32(SET_TO_MAIN);                  /* back to what stock copied from the settings */
    }
    if (usb) {
        u32 b = cue_bal > 127u ? 127u : cue_bal;
        /* -g in Q31: 127 -> 0x80000000 (-1.0 exactly), else -(g x 16909320) (2^31 / 127, rounded down) */
        cue_usb[1] = b == 0u ? 0x80000000u : (u32)-(int)((127u - b) * 16909320u);
        cue_usb[2] = b == 127u ? 0x80000000u : (u32)-(int)(b * 16909320u);
        cue_usb[3] = 2u + 2u * t;
        cue_usb[4] = 3u + 2u * t;
        cue_usb[0] = 1;
        cue_frames++;
    } else {
        cue_usb[0] = 0;
    }
    was_bright = bright;
    was_usb = usb;
}

/* rec.c bn_led_walk, the compose's view walk first (the first write wins) */
void cue_led(void)
{
    u32 mode = cue_mode();
    if (!cue_on)                                          /* outside cue mode: stock's LEDs */
        return;
    u32 lm = LED_MGR();
    if (!lm)
        return;
    for (u32 k = 0; k < 16u; k++)
        LED_SET(lm, LED_TRIG0 + k, LED_STEADY, mode != CUE_NONE && k == cue_track() ? CUE_FULL_LED : CUE_IDLE_LED);
    cue_led_claims++;
}

/* rec.c rt_poll, every UI pass: a compose asked when what the LEDs show changes; LIVE STATUS's mix counter (byte 121)
 * moved on a cue change */
void cue_poll(void)
{
    extern void *wr_screen_obj;
    extern volatile u8 lc_mixchg;
    if (!jank_dac()) {                                    /* jank gone (or a Launchpad, no stream): see the head */
        if (cue_on) {
            cue_on = 0;
            trig_t = 0xFFu;
            cue_drops++;
        }
        if (by_key && cue_state)
            cue_set(CUE_NONE, 0);
    }
    u32 st = cue_state;
    if (st != chg_seen) {
        chg_seen = st;
        lc_mixchg++;
    }
    u32 sig = st | (u32)(cue_on != 0) << 18;
    if (sig != led_sig && wr_screen_obj) {
        led_sig = sig;
        LED_DIRTY(wr_screen_obj);
    }
}

/* 76 CUE SET (live.c lc_rx, the MIDI task): u8 mode (0 off, 1 DIM, 2 BRIGHT), u16 mask (bit t = track t + 1; at most
 * one bit; 0 = off) [, u8 A, u8 B (0..127)] -> the cue's LIVE STATUS bytes (below). No data reads. Status 2: a mode over
 * 2, more than one bit, A or B over 127, or another length */
#define ST_ARGS 2
u32 cue_status(u8 *rp, u32 r);
u32 cue_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (n == 6u || n == 8u) {
        u32 mode = rq[3], mask = (u32)rq[4] << 8 | rq[5];
        if (mode > CUE_BRIGHT || (mask & (mask - 1u)) || (n == 8u && (rq[6] > 127u || rq[7] > 127u))) {
            *st = ST_ARGS;
            return r;
        }
        by_key = 0;                                       /* the host's cue */
        if (n == 8u) {
            cue_vol = rq[6];
            cue_bal = rq[7];
        }
        if (mode == CUE_NONE || !mask) {
            cue_set(CUE_NONE, 0);
        } else {
            u32 t = 0;
            while (!(mask >> t & 1u))
                t++;
            cue_set(mode, t);
        }
    } else if (n != 3u) {
        *st = ST_ARGS;
        return r;
    }
    return cue_status(rp, r);
}

/* LIVE STATUS's protocol 14 part (bytes 125..130), and CUE SET's answer: u8 cue mode (1 while FUNC is held in it),
 * u8 mode (0 none, 1 DIM, 2 BRIGHT), u16 mask, u8 A (volume), u8 B (balance) */
u32 cue_status(u8 *rp, u32 r)
{
    u32 mode = cue_mode(), mask = mode ? 1u << cue_track() : 0;
    rp[r++] = cue_on;
    rp[r++] = (u8)mode;
    rp[r++] = (u8)(mask >> 8);
    rp[r++] = (u8)mask;
    rp[r++] = cue_vol;
    rp[r++] = cue_bal;
    return r;
}
