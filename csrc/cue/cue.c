/* CUE to USB (2026-11-30, the User; docs/design/sampling/cue-usb.md has the design and the measurements).
 *
 * CUE MODE, "click and a half" on FUNC: FUNC pressed and let go, then pressed again within a second AND HELD: cue mode,
 * for as long as FUNC stays down (momentary, as a held FUNC page); letting FUNC go leaves it. A plain FUNC held + [TRIG]
 * stays stock's quick mute, untouched. While in cue mode:
 *   [TRIG n] tapped: track n DIM, held 0.4 s: BRIGHT. Both route the same since v1.0.1 (2026-12-04, the User: "audio
 *                                   goes to USB OR main out"): cue only: off the main bus (MAIN OUT, the headphones,
 *                                   USB / Overbridge main) and its three sends at 0. The two states stay (LIVE STATUS
 *                                   126, CUE SET 76 modes 1 / 2) so the FM-1 and jank keep parsing them;
 *   the same on the cued track turns it off; another track moves the cue (ONE track at a time, the User: "one single/solo
 *   cued track (to be cpu aware)");
 *   THE CUE SCREEN (v1.0.1, the User 2026-12-04: "when we double tap funct: the screen should swich to a screen with
 *   two knobs"; cue/page.c): over the page while FUNC is held in cue mode, stock's page back when it is let go; every
 *   knob is the cue's then (the page under it is not turned blind). Two knobs, the values in cue_bal / cue_vol:
 *   KNOB A, MIX: the main / cue fader 0..127 of the HEADPHONE MIX the USB stereo pair carries (cue_bal; 127 = the cue
 *           alone, 0 = main alone; until v1.0.0 it was knob B):
 *           a track cued:  L = main L x M(A) + track L x C(A), R the same, the sum saturated (hooks.S 3.);
 *           none cued:     L = main L x M(A), R the same, while USB CUE is active (below; v1.0.1, the User:
 *                          the fader applies with no cue too): at 127 the USB pair is silent until A moves toward
 *                          main; otherwise stock's USB OUT, untouched;
 *           the law (1.1.0, the User 2026-12-11: "at noon both should be at 100%", as DJ mixers' CUE/MASTER knob):
 *           M(A) = 1 for A <= 64, else (127 - A) / 63; C(A) = 1 for A >= 63, else A / 63 (until 1.1.0 linear,
 *           M = (127 - A) / 127, C = A / 127, so each at half at noon);
 *   KNOB B, VOL: the USB out volume 0..127 (cue_vol; until v1.0.0 knob A), APPLIED HERE since v1.0.2 (2026-12-05, the
 *           User: "always applied on the DN2, jank and FM-1 included"): both gains x B / 127; reported in LIVE STATUS
 *           byte 129. A host that declares its DAC follows VOL (LIVE ON bit 3, LC_DACVOL, protocol 17; 2026-12-11, the
 *           User, jank's DAC: "we have on the cue screen on the dn2 a cue volume, why not send that to set the dac
 *           volume ??") sets its DAC's analog volume from byte 129, and VOL is then left out here (the gains as at
 *           B 127) while live control holds the bit; when the lease lapses or the host goes, VOL is applied here again.
 *           A host without the bit (the FM-1, a jank before protocol 17) keeps its DAC at full, VOL applied here;
 *   both 127 at the first power-on and remembered globally (the User: "remember the setting globally"): the instrument's,
 *   not a project's, in Wishes' settings sector (jump.c WSET word 4), put when cue mode is left with one of them turned
 *   and written by jump.c's poll, never from the audio ISR; CUE SET's values (the host's) are not written;
 *   the 16 [TRIG] LEDs all purple: the cued one (DIM or BRIGHT) at full brightness (97), the other 15 very dim (83);
 *   with no track cued, all 16 very dim (2026-12-01, the User: "all the keys purple, very dimmed, and only the
 *   active/cued one very bright purple").
 * Outside cue mode the [TRIG] LEDs are stock's (2026-12-01, the User on the DN2: the purple only while cue mode is held);
 * the cue itself stays set and heard.
 * The cue itself is run-time only (never saved); it lasts only while USB CUE is active (cue_poll clears it otherwise).
 * ONLY IN USB CUE (2026-12-05, v1.0.2, the User; replaces 2026-12-01's "only with jank as the DAC"): cue mode is entered
 * while cue_host() holds:
 *   USB CUE active           usbfs.c usbcue_on(): mode 5 and either USB CONFIG's USB CUE row (stock's setting 2 + WSET
 *                            bit 12) or the automatic switch (a full-speed host made it USB CUE (AUTO) for the
 *                            connection); any host, either speed, whether or not it reads the audio, a Launchpad
 *                            declared or not (2026-12-05, the User: the FM-1 with a Launchpad on its hub declares one,
 *                            LIVE ON bit 0; cue mode worked there before protocol 15). A key cue and a CUE SET cue (the
 *                            Launchpad's cue pads) set the same cue: the last one wins (cue_set).
 * Otherwise the click and a half is not ours: FUNC and every key go to stock (FUNC held + [TRIG] its quick mute), the
 * knobs too. When it stops holding (USB CUE left: the host gone after an automatic switch, another row chosen), at
 * the next UI pass: cue mode is left as if FUNC were let go (the [TRIG] LEDs stock's again; a
 * [TRIG] still down keeps its release dropped but decides nothing; FUNC's release is no tap), and ANY cue is
 * cleared, the keys' and CUE SET's alike (the track back on main and its sends, the USB pair stock's): nothing could undo
 * it otherwise (2026-12-06, measured on the DN2: a cue left on T1 after the USB mode switched away from USB CUE kept T1
 * off the main bus, and the key gesture is refused outside USB CUE). A CUE SET (76, e.g. jank's Launchpad cue pads)
 * while USB CUE is not active is cleared at the next UI pass too; while USB CUE is active it stays, unchanged.
 * The system meter does not read FUNC (since 2026-11-28 it is [TEMPO] tapped twice; meter.c mtr_key only clears
 * mtr_func_ended on FUNC items), so the click and a half belongs to the cue alone.
 *
 * How (no DSP code changes; every frame word is one stock's ColdFire itself sends):
 *   - the main bus: stock's AUDIO ROUTING TO MAIN, the project settings' long + 264 (bit t set: off main), copied by
 *     0x40025a58 to 0x80005374 on a settings change and by the audio ISR into the frame (+0x2c / +0x2e, 0x4002748a) every
 *     frame (measured); the DSP skips bit t's track in its main-bus sum (sw 0x1c2038), its own stereo block untouched.
 *     cue_frame (link.c smp_mod_apply, earlier in the same ISR) writes 0x80005374 = settings + 264 | the cue's bit while
 *     a track is cued (DIM or BRIGHT), and the settings' word once when it ends;
 *   - the sends: each voice slot playing the cued track gets 0 in its DEL / REV / CHR cells (86, 87, 88, measured:
 *     stock's setter ids 68 / 69 / 67) of the modulated row, after stock's modulation, as fxs_frame does;
 *   - the USB pair: stock's mode-5 fill (stocklink hooks.S skl_usbout) makes each sample as two EMAC products,
 *     -(d3 x ch A) - (d4 x ch A+1) (stock's mono fold, 0.5 / 0.5); with a cue it takes cue_usb: x = main (channels 0, 1),
 *     y = the track's pair (2 + 2t, 3 + 2t), d3 = -M(A) x VOL / 127, d4 = -C(A) x VOL / 127 (the law above; Q31; A 0 and
 *     VOL 127 give d3 = -1.0 exactly: main as stock's USB OUT MAIN sends it). The same two products a sample as stock's
 *     mono path, two more channel reads. With no cue in USB CUE: y = main too and d4 = 0 (the same two channel reads as
 *     stock's stereo MAIN).
 * The state is one u16 (cue_state: mode << 8 | track), stored at once by the UI task (keys) or the MIDI task (CUE SET,
 * live.c 76), read by the audio ISR; USB CUE active is one u8 (cue_dac) the UI task stores at each pass (cue_poll),
 * read by the ISR too. With no cue ever set and USB CUE never active, nothing here writes a stock word. */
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
#define KEY_HELD     ((int (*)(u32))0x4011FAC4u)          /* (code) -> 1 while held (jump.c) */
#define K_TRK        16u                                  /* [TRK]: held, stock's track select on the [TRIG] keys */
#define UI_TRACK     (*(volatile u8 *)0x42432A6Cu)        /* the selected track (perf.c) */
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


#define CUE_RAMP     8u                                   /* frames a half of the switch's crossfade (cue_route_now) */
#define VOICE_TRACK  ((volatile u32 *)0x80005308u)        /* each DSP voice's track (rectrig.c) */
#define CUE_NONE     0u
#define CUE_DIM      1u
#define CUE_BRIGHT   2u

volatile u16 cue_state D = 0;                             /* mode << 8 | track; mode 0: no cue */
volatile u8 cue_on D = 0;                                 /* cue mode: FUNC held after the click */
volatile u8 cue_vol D = 127;                              /* knob B, VOL: the USB out volume (applied here, or by the host's DAC: LC_DACVOL) */
volatile u8 cue_bal D = 127;                              /* knob A, MIX: the main / cue fader (127: the cue alone) */
volatile u8 cue_dac D = 0;                                /* USB CUE active (cue_poll): the fader with no cue */
volatile u32 cue_usb[5] D = {0, 0, 0, 0, 0};              /* skl_usbout: on, d3, d4, channel L, channel R (cue_frame) */
u32 cue_sets D = 0;                                       /* (the checks) gestures and CUE SETs applied */
u32 cue_frames D = 0;                                     /* (the checks) frames with a cue */
u32 cue_led_claims D = 0;                                 /* (the checks) LED claims */
u32 cue_refused D = 0;                                    /* (the checks) click and a half refused: not in USB CUE */
u32 cue_drops D = 0;                                      /* (the checks) cue mode left because USB CUE stopped */
static u32 was_off D = 0, was_usb D = 0;                  /* (the ISR) what the last frame wrote */
u32 cue_route D = 0;                                     /* (the ISR) the routing the words carry: 0x100 | track, or 0 */
u32 cue_fade_g D = CUE_RAMP;                              /* (the ISR) the moved tracks' gain, 0..CUE_RAMP */
u32 cue_fade_mask D = 0;                                  /* (the ISR) the moved tracks (bit t) */
u32 cue_fades D = 0;                                      /* (the checks) frames cue_fade scaled */
static u32 func_at D = 0, func_alone D = 0, armed_until D = 0, armed D = 0;
static u32 eaten D = 0;                                   /* the [TRIG] keys whose press was ours: their repeats, release */
static u32 trig_t D = 0xFFu, trig_at D = 0;               /* the [TRIG] pressed in cue mode, not decided yet */
static u32 led_sig D = 0xFFFFFFFFu, chg_seen D = 0;
static u8 knob_moved D = 0;                               /* MIX or VOL turned in this cue mode: put when it is left */
static u32 set_gen_seen D = 0;                            /* jump.c's set_cue_gen taken */
static u32 scr_sig D = 0xFFFFFFFFu;                       /* what the cue screen shows (a redraw when it changes) */
u32 cue_saves D = 0;                                      /* (the checks) MIX / VOL put to the settings sector */
u32 cue_trk_claims D = 0;                                 /* (the checks) [TRK]-held claims of the cued track's key */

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

/* USB CUE active (2026-12-05, the head's rule): the USB mode is USB CUE (chosen in USB CONFIG, or the automatic
 * switch's), at either speed, whatever the host; a Launchpad declared by a live-control host no longer refuses it
 * (the User, 2026-12-05) */
static int cue_host(void)
{
    extern u32 usbcue_on(void);
    return usbcue_on() != 0u;
}

static void toggle(u32 mode, u32 t)                       /* the same again turns it off, else MODE on T */
{
    if (cue_mode() == mode && cue_track() == t)
        cue_set(CUE_NONE, 0);
    else
        cue_set(mode, t);
}

static u32 clamp127(int v)
{
    return v < 0 ? 0u : v > 127 ? 127u : (u32)v;
}

/* cue mode left (FUNC let go, or USB CUE left): MIX and VOL put to the settings sector if one was turned (jump.c writes it
 * at its next poll, the UI task's) */
static void leave_mode(void)
{
    extern void set_cue_put(u32 vol, u32 mix);
    cue_on = 0;
    if (knob_moved) {
        knob_moved = 0;
        set_cue_put(cue_vol, cue_bal);
        cue_saves++;
    }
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
        if (!cue_on)
            return 0;
        int d = (s8)it[8];
        if (code == KNOB_A) {
            cue_bal = (u8)clamp127((int)cue_bal + d);     /* MIX (v1.0.1: A, was B) */
            knob_moved = 1;
        } else if (code == KNOB_B) {
            cue_vol = (u8)clamp127((int)cue_vol + d);     /* VOL (v1.0.1: B, was A) */
            knob_moved = 1;
        }
        return 1;                                         /* the cue screen covers the page: every knob ours */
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
            if (cue_on && !cue_host()) {
                cue_on = 0;                               /* not in USB CUE: stock's FUNC */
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
            leave_mode();                                 /* FUNC let go: cue mode left */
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
static u32 route_of(u32 st)                               /* DIM and BRIGHT alike: 0x100 | track, or 0 */
{
    return (st >> 8 & 3u) != CUE_NONE ? 0x100u | (st & 15u) : 0u;
}

static u32 bit_of(u32 route)
{
    return route ? 1u << (route & 15u) : 0u;
}

/* the switch's crossfade (v1.0.1, the User 2026-12-04: "when switching track cue there are little glitches. we should do
 * a short xfade on the dn2 (usb and main out)"). The main bus can only take a track whole or leave it (TO MAIN is a bit
 * in stock's DSP loop, no gain), so the switch is made in silence: the tracks it moves (the one leaving the cue, the one
 * entering it) fade out over CUE_RAMP frames (their LEVEL and three sends in the frame, cue_fade; the cued track's USB
 * gain too), the routing words change at 0, then they fade in over CUE_RAMP frames. 8 + 8 frames of 1/1500 s: 5.3 ms
 * out, 5.3 ms in, 10.7 ms the switch. A new cue during the fade goes on from where it is (no jump). */
static u32 cue_route_now(void)
{
    u32 want = route_of(cue_state);
    if (want != cue_route) {                              /* going down, or already at 0: the switch */
        cue_fade_mask = bit_of(cue_route) | bit_of(want);
        if (cue_fade_g)
            cue_fade_g--;
        else
            cue_route = want;
    } else if (cue_fade_g < CUE_RAMP) {
        cue_fade_g++;                                     /* (cue_fade_mask: the tracks of the switch made) */
    }
    return cue_route;
}

/* G x V / 127, rounded down, without a 64-bit product (G <= 2^31, V <= 127); V 127: G itself */
static u32 vol_of(u32 g, u32 v)
{
    return v >= 127u ? g : (g / 127u) * v + (g % 127u) * v / 127u;
}

void cue_frame(void)
{
    u32 st = cue_route_now(), t = st & 15u;
    u32 off = st != 0u;                                   /* DIM and BRIGHT alike: off main and the sends (v1.0.1) */
    extern u32 usbcue4;                                   /* (csrc/usbfs: 4 channels to a high-speed host) */
    u32 usb = off || cue_dac || usbcue4;                  /* the fader: a cue, or USB CUE with no cue (always with 4
                                                           * channels: skl_usbout's cue branch fills them) */
    if (!usb && !was_usb)
        return;                                           /* no cue nor USB CUE now nor last frame: nothing written */
    if (off) {
        ISR_TO_MAIN = rd32(SET_TO_MAIN) | 1u << t;
        u32 snd = KIT + 52u + 1163u * t;
        for (u32 b = 0; b < 16u; b++) {
            if (VOICE_SOUND(b) != snd)
                continue;
            *MIRROR_CELL(b, CELL_DEL) = 0;
            *MIRROR_CELL(b, CELL_REV) = 0;
            *MIRROR_CELL(b, CELL_CHR) = 0;
        }
    } else if (was_off) {
        ISR_TO_MAIN = rd32(SET_TO_MAIN);                  /* back to what stock copied from the settings */
    }
    if (usb) {
        extern volatile u8 lc_on;                         /* (csrc/livectl/live.c) LIVE ON's bits while live control is on */
        u32 b = cue_bal > 127u ? 127u : cue_bal, v = cue_vol > 127u ? 127u : cue_vol;
        if (lc_on & 0x08u)                                /* LC_DACVOL (live.h): the host's DAC applies VOL (protocol 17) */
            v = 127u;
        /* gains in Q31: 0x80000000 is 1.0 exactly, a step of 1/63 is 34087042 (2^31 / 63, rounded down): main full up
         * to A 64, the cue full from A 63 (the law above); x VOL / 127 (v1.0.2, the User 2026-12-05: VOL applied on
         * the DN2 for every host), stored negated (the EMAC's msac) */
        cue_usb[1] = 0u - vol_of(b <= 64u ? 0x80000000u : (127u - b) * 34087042u, v);
        if (off) {
            u32 g = vol_of(b >= 63u ? 0x80000000u : b * 34087042u, v);
            if (cue_fade_g < CUE_RAMP)
                g = (g / CUE_RAMP) * cue_fade_g;          /* the cued track's share, faded with its LEVEL */
            cue_usb[2] = 0u - g;
            cue_usb[3] = 2u + 2u * t;
            cue_usb[4] = 3u + 2u * t;
            cue_frames++;
        } else {                                          /* no cue: main x (127 - B) / 127, y = main again at 0 */
            cue_usb[2] = 0;
            cue_usb[3] = 0;
            cue_usb[4] = 1;
        }
        cue_usb[0] = 1;
    } else {
        cue_usb[0] = 0;
    }
    was_off = off;
    was_usb = usb;
}

/* rectrig.c ms_frame, after stock's frame copy and MUTE SRC's fade, every frame: while a switch fades, the moved
 * tracks' voices' LEVEL (frame byte 116 + 2v) and three sends (slots 86..88) x cue_fade_g / CUE_RAMP, as MUTE SRC fades
 * them (both scale what the frame has; neither is stored) */
void cue_fade(volatile u16 *f)
{
    u32 g = cue_fade_g, m = cue_fade_mask;
    if (g >= CUE_RAMP || !m)
        return;
    cue_fades++;
    for (u32 v = 0; v < 16u; v++) {
        u32 t = VOICE_TRACK[v];
        if (t > 15u || !(m >> t & 1u))
            continue;
        volatile u16 *lv = f + 58u + v, *sd = f + 84u + 86u + 73u * v;
        *lv = (u16)(*lv * g / CUE_RAMP);
        sd[0] = (u16)(sd[0] * g / CUE_RAMP);
        sd[1] = (u16)(sd[1] * g / CUE_RAMP);
        sd[2] = (u16)(sd[2] * g / CUE_RAMP);
    }
}

/* [TRK] held (stock's track select on the [TRIG] keys: the selected track red, the others white) while cue mode is
 * available (USB CUE) and a track is cued: the cued track's key purple, bright when it is the selected track,
 * dim when not; every other key stock's (v1.0.1, the User 2026-12-04: "we dont change anything for non cued tracks.
 * cued track are dimmed puprle when not selected, bright purple when selected", "only while the pruple cue mode is
 * available") */
static int trk_claim(void)
{
    return !cue_on && cue_dac && cue_mode() != CUE_NONE && KEY_HELD(K_TRK);
}

/* rec.c bn_led_walk, the compose's view walk first (the first write wins) */
void cue_led(void)
{
    u32 mode = cue_mode();
    int trk = trk_claim();
    if (!cue_on && !trk)                                  /* outside cue mode and [TRK]'s: stock's LEDs */
        return;
    u32 lm = LED_MGR();
    if (!lm)
        return;
    if (trk) {
        u32 t = cue_track();
        LED_SET(lm, LED_TRIG0 + t, LED_STEADY, t == (u32)UI_TRACK ? CUE_FULL_LED : CUE_IDLE_LED);
        cue_trk_claims++;
        return;
    }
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
    extern u32 set_cue, set_cue_gen;
    extern int smp_overlay_dirty;
    if (set_cue_gen != set_gen_seen) {                    /* the settings sector read: the remembered MIX and VOL */
        set_gen_seen = set_cue_gen;
        cue_vol = (u8)(set_cue >> 8 & 127u);
        cue_bal = (u8)(set_cue & 127u);
    }
    int dac = cue_host();
    cue_dac = (u8)(dac != 0);                             /* USB CUE active: the ISR's fader with no cue (cue_frame) */
    if (!dac) {                                           /* USB CUE left: see the head */
        if (cue_on) {
            leave_mode();
            trig_t = 0xFFu;
            cue_drops++;
        }
        if (cue_state)                                    /* the keys' cue and CUE SET's alike (2026-12-06) */
            cue_set(CUE_NONE, 0);
    }
    u32 st = cue_state;
    if (st != chg_seen) {
        chg_seen = st;
        lc_mixchg++;
    }
    int trk = trk_claim();                                /* [TRK] held: the cued key's purple follows the selection */
    u32 sig = st | (u32)(cue_on != 0) << 18 | (u32)trk << 19 | (trk ? (u32)UI_TRACK << 20 : 0u);
    if (sig != led_sig && wr_screen_obj) {
        led_sig = sig;
        LED_DIRTY(wr_screen_obj);
    }
    /* the cue screen (cue/page.c): drawn anew when it opens, closes, or what it shows changes */
    u32 ss = cue_on ? 1u << 31 | st << 14 | (u32)cue_vol << 7 | cue_bal : 0u;
    if (ss != scr_sig) {
        scr_sig = ss;
        smp_overlay_dirty = 1;
    }
}

/* 76 CUE SET (live.c lc_rx, the MIDI task): u8 mode (0 off, 1 DIM, 2 BRIGHT), u16 mask (bit t = track t + 1; at most
 * one bit; 0 = off) [, u8 vol, u8 mix (0..127)] -> the cue's LIVE STATUS bytes (below). No data reads. Status 2: a mode over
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
 * u8 mode (0 none, 1 DIM, 2 BRIGHT), u16 mask, u8 vol (VOL, knob B since v1.0.1), u8 mix (MIX, knob A); the bytes kept where they were */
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
