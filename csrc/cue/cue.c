/* CUE to USB (2026-11-30, the User; docs/design/sampling/cue-usb.md has the design and the measurements).
 *
 * CUE MODE, "click and a half" on FUNC: FUNC pressed and let go, then pressed again within a second AND HELD: cue mode,
 * for as long as FUNC stays down (momentary, as a held FUNC page); letting FUNC go leaves it. A plain FUNC held + [TRIG]
 * stays stock's quick mute, untouched. While in cue mode:
 *   [TRIG n] tapped: track n DIM, held 0.4 s: BRIGHT. Both route the same since v1.0.1 (2026-12-04, the User: "audio
 *                                   goes to USB OR main out"): cue only: off the main bus (MAIN OUT, the headphones,
 *                                   USB / Overbridge main) and its three sends at 0. The two states stay (LIVE STATUS
 *                                   126, CUE SET 76 modes 1 / 2) so the FM-1 and jank keep parsing them;
 *   MULTI-TRACK CUE (2026-12-22, the User: "implement it but we will need to find some cpu savings"; until then one
 *   track at a time, "one single/solo cued track (to be cpu aware)"): a [TRIG] on a track not cued adds it to the cue
 *   (tapped DIM, held BRIGHT: the cue's mode, one for all); on a cued track the cue's own gesture takes it out (a tap in
 *   DIM, a hold in BRIGHT) and the other one switches the mode, as with one track. Every cued track is off
 *   the main bus and its sends; the cue is their sum at unity (no gain drop), made by the DSP in the lowest cued
 *   track's block (the carrier: cue_mask_poll below), so the USB pair, Overbridge's 40 / 41 and MAIN OUT's HP MIX
 *   take one pair as before and every cued track's own Overbridge channel is silent. The [TRIG] LEDs: every cued
 *   track's key bright purple, the others very dim;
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
 *   KNOB F, VOL: the USB out volume 0..127 (cue_vol; until v1.0.0 knob A, then B, and F too from 2026-12-21; F alone
 *           since 2026-12-22, the User: "B should not move vol"), APPLIED HERE since v1.0.2 (2026-12-05, the
 *           User: "always applied on the DN2, jank and FM-1 included"): both gains x B / 127; reported in LIVE STATUS
 *           byte 129. A host that declares its DAC follows VOL (LIVE ON bit 3, LC_DACVOL, protocol 17; 2026-12-11, the
 *           User, jank's DAC: "we have on the cue screen on the dn2 a cue volume, why not send that to set the dac
 *           volume ??") sets its DAC's analog volume from byte 129, and VOL is then left out here (the gains as at
 *           B 127) while live control holds the bit; when the lease lapses or the host goes, VOL is applied here again.
 *           A host without the bit (the FM-1, a jank before protocol 17) keeps its DAC at full, VOL applied here;
 *   KNOB G, USB and KNOB H, OUT: two toggles (2026-12-21, the User: "one toggle for main output (replace main output on
 *           dn2 with cue) and one toggle for enabling the usb audio (ch 3/4) or overbridge (input channels) cue output";
 *           the layout: "cue screen A for mix, E for mix. G usb/overbrige out, H: main/headphone out = cue/normal"; they
 *           replace the day's OUT = MAIN / HP MIX selector on C, its HP MIX now H's CUE). Both OFF at the first power-on.
 *           Only A turns MIX and only F turns VOL (2026-12-22, the User: "remove the knob displayed on E. only keep the
 *           crossfader on A"; E's MIX value is gone from the screen); B, C, D and E do nothing.
 *           H's CUE is called MAIN ON below (cue_out), its NORMAL MAIN OFF.
 *           MAIN ON (cue_out): MAIN OUT and the headphones play the headphone mix (the cue output below), in USB CUE and
 *           in Overbridge. USB ON (cue_usbon): USB CUE's channels 3 / 4 carry the headphone mix to a high-speed host
 *           (OFF: silent; channels 1 / 2 are the main mix either way), and in Overbridge 40 / 41 carry the cued track
 *           (OFF: only while a host holds LC_OBCUE, as before). A full-speed host's 2 channels (jank, the FM-1) are the
 *           headphone mix whatever USB says (they are the headphones);
 *   both 127 at the first power-on and remembered globally (the User: "remember the setting globally"): the instrument's,
 *   not a project's, in Wishes' settings sector (jump.c WSET word 4), put when cue mode is left with one of them turned
 *   and written by jump.c's poll, never from the audio ISR; CUE SET's values (the host's) are not written;
 *   the 16 [TRIG] LEDs all purple: the cued one (DIM or BRIGHT) at full brightness (97), the other 15 very dim (83);
 *   with no track cued, all 16 very dim (2026-12-01, the User: "all the keys purple, very dimmed, and only the
 *   active/cued one very bright purple").
 * Outside cue mode the [TRIG] LEDs are stock's (2026-12-01, the User on the DN2: the purple only while cue mode is held);
 * the cue itself stays set and heard.
 * The cue itself is run-time only (never saved); it lasts only while cue mode is available (a host streaming in USB CUE
 * or Overbridge; cue_poll clears it otherwise).
 * ONLY WITH A HOST STREAMING, IN USB CUE OR OVERBRIDGE (2026-12-05, v1.0.2, the User; replaces 2026-12-01's "only with
 * jank as the DAC"; Overbridge added 2026-12-20, below; since 2026-12-22 the mode alone is not enough: a host must have
 * the mode's audio stream open, cue_host() below): cue mode is entered while cue_host() holds, one of the modes:
 *   USB CUE active           usbfs.c usbcue_on(): mode 5 and either USB CONFIG's USB CUE row (stock's setting 2 + WSET
 *                            bit 12) or the automatic switch (a full-speed host made it USB CUE (AUTO) for the
 *                            connection); any host, either speed, with the audio stream open (since 2026-12-22), a Launchpad
 *                            declared or not (2026-12-05, the User: the FM-1 with a Launchpad on its hub declares one,
 *                            LIVE ON bit 0; cue mode worked there before protocol 15). A key cue and a CUE SET cue (the
 *                            Launchpad's cue pads) set the same cue: the last one wins (cue_set).
 *   or OVERBRIDGE            (2026-12-20, the User, for the Fades DJ app's DN2 deck: "bind cue output an overbridge
 *                            output") the USB mode word is 6 and an Overbridge client streams (since 2026-12-22). The cue is the same (off
 *                            main and the sends; since 2026-12-21 its own Overbridge channel is silent too, obf_cue). The cue output, only
 *                            when a host asks (LIVE ON's bit 5, LC_OBCUE, protocol 21; the User: the Wishes app uses
 *                            40 / 41 as the DN2's input): while live control holds the bit, Overbridge's INPUT pair
 *                            (channels 40 / 41) carries the cued track's pair raw, or zeros with no cue; without it
 *                            40 / 41 are stock's input bytes, a cue or not. No mix here: MIX and VOL (knobs A / F) are
 *                            kept and reported in LIVE STATUS as in USB CUE and Fades (or an external mixer) mixes. No USB pair: skl_usbout runs in mode
 *                            5 only, so cue_usb (still made by cue_frame) is read by nothing; cue_frame is the same
 *                            code in both modes.
 * and a host's audio stream open in it (cue_stream; a stream stopped for less than a second still counts).
 * Otherwise the click and a half is not ours: FUNC and every key go to stock (FUNC held + [TRIG] its quick mute), the
 * knobs too. When it stops holding (USB CUE or Overbridge left: the host gone after an automatic switch, another row chosen;
 * or the host's stream stopped for a second: the host closed, unplugged), at
 * the next UI pass: cue mode is left as if FUNC were let go (the [TRIG] LEDs stock's again; a
 * [TRIG] still down keeps its release dropped but decides nothing; FUNC's release is no tap), and ANY cue is
 * cleared, the keys' and CUE SET's alike (the track back on main and its sends, the USB pair stock's): nothing could undo
 * it otherwise (2026-12-06, measured on the DN2: a cue left on T1 after the USB mode switched away from USB CUE kept T1
 * off the main bus, and the key gesture is refused outside USB CUE). A CUE SET (76, e.g. jank's Launchpad cue pads)
 * while neither USB CUE nor Overbridge is the mode is cleared at the next UI pass too; while one is, it stays, unchanged.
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
 *   - Overbridge's cue output: the packet builder (it runs in mode 6 only; csrc/obfast obf_cue, at obf_build_pair's
 *     loop end) reads cue_route (the routing the frame words carry: it changes at the switch's silent point) and, while
 *     a track t is routed and a host holds LC_OBCUE, copies its pair over the INPUT pair (bytes 134..139) of every
 *     140-byte sample it built (zeros with no track routed): T1..T6
 *     the low 3 bytes of its two receive-slot words (offsets 9 + 8t, 13 + 8t), T7..T16 its 6-byte reply record pair
 *     (56 + 6 (t - 6)). No LC_OBCUE: nothing written.
 * The state is one u16 (cue_state: the cued tracks' mask, bit t = track t + 1; their mode in cue_md; until 2026-12-22
 * mode << 8 | track: the cue is never saved, so no old value is ever read back, and the wire's form, CUE SET's and
 * LIVE STATUS's u16 mask, was a mask already: a one-bit mask means what it meant), stored at once by the UI task
 * (keys) or the MIDI task (CUE SET, live.c 76), read by the audio ISR; USB CUE active is one u8 (cue_dac) the UI task stores at each pass (cue_poll),
 * read by the ISR too. With no cue ever set and USB CUE never active, nothing here writes a stock word. */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef signed char s8;

#define D __attribute__((section(".data")))

#define FRAMES       (*(volatile u32 *)0x4058F8D4u)       /* 1,500 a second */
#define USB_MODE     (*(volatile u32 *)0x4058F2A8u)       /* stock's USB mode word: 5 AUDIO/MIDI, 6 Overbridge (usbfs.c) */
#define MODE_OB      6u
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
#define KNOB_F       6u
#define KNOB_G       7u
#define KNOB_H       8u


#define CUE_RAMP     8u                                   /* frames a half of the switch's crossfade (cue_route_now) */
#define VOICE_TRACK  ((volatile u32 *)0x80005308u)        /* each DSP voice's track (rectrig.c) */
#define CUE_NONE     0u
#define CUE_DIM      1u
#define CUE_BRIGHT   2u

volatile u16 cue_state D = 0;                             /* the cued tracks, bit t = track t + 1 (0: no cue; until
                                                           * 2026-12-22 mode << 8 | track, one track) */
volatile u8 cue_md D = 0;                                 /* their mode: 1 DIM, 2 BRIGHT (the last track added's), 0 none */
volatile u8 cue_on D = 0;                                 /* cue mode: FUNC held after the click */
volatile u8 cue_vol D = 127;                              /* knob F, VOL: the USB out volume (applied here, or by the host's DAC: LC_DACVOL) */
volatile u8 cue_bal D = 127;                              /* knob A, MIX: the main / cue fader (127: the cue alone) */
volatile u8 cue_out D = 0;                                /* knob H, CUE / NORMAL: 1 = MAIN OUT and the headphones play the headphone mix (USB CUE or Overbridge) */
volatile u8 cue_usbon D = 0;                              /* knob G, USB: 1 = the cue on USB: USB CUE's channels 3 / 4, Overbridge's 40 / 41 */
volatile u8 cue_dac D = 0;                                /* USB CUE active (cue_poll): the fader with no cue */
volatile u8 cue_avail D = 0;                              /* cue mode available (cue_poll): USB CUE or Overbridge */
volatile u32 cue_usb[5] D = {0, 0, 0, 0, 0};              /* skl_usbout: on, d3, d4, channel L, channel R (cue_frame) */
u32 cue_sets D = 0;                                       /* (the checks) gestures and CUE SETs applied */
u32 cue_frames D = 0;                                     /* (the checks) frames with a cue */
u32 cue_led_claims D = 0;                                 /* (the checks) LED claims */
u32 cue_refused D = 0;                                    /* (the checks) click and a half refused: not in USB CUE */
u32 cue_drops D = 0;                                      /* (the checks) cue mode left because USB CUE stopped */
static u32 was_off D = 0, was_usb D = 0;                  /* (the ISR) what the last frame wrote */
u32 cue_route D = 0;                                     /* (the ISR) the carrier the words carry: 0x100 | track, or 0 */
u32 cue_rmask D = 0;                                      /* (the ISR) the cued tracks the words carry (bit t) */
static u32 car_t D = 0, car_fade D = 0;                   /* (the ISR) the carrier's track; the last switch moved it */
u32 cue_fade_g D = CUE_RAMP;                              /* (the ISR) the moved tracks' gain, 0..CUE_RAMP */
u32 cue_fade_mask D = 0;                                  /* (the ISR) the moved tracks (bit t) */
u32 cue_fades D = 0;                                      /* (the checks) frames cue_fade scaled */
static u32 func_at D = 0, func_alone D = 0, armed_until D = 0, armed D = 0;
static u32 eaten D = 0;                                   /* the [TRIG] keys whose press was ours: their repeats, release */
static u32 trig_pend D = 0;                               /* the [TRIG]s pressed in cue mode, not decided yet (several at once: the
                                                           * User on the DN2, 2026-12-22: "pressing multiple track buttons does not work") */
static u32 trig_at[16] D;                                 /* when each was pressed */
static u32 led_sig D = 0xFFFFFFFFu, chg_seen D = 0;
static u8 knob_moved D = 0;                               /* MIX or VOL turned in this cue mode: put when it is left */
static u32 set_gen_seen D = 0;                            /* jump.c's set_cue_gen taken */
static u32 scr_sig D = 0xFFFFFFFFu, scr_msk D = 0;        /* what the cue screen shows (a redraw when it changes) */
static u32 out_sent D = 0, out_at D = 0;                  /* the cue output's last CMD_CUEOUT word (0: never), its frame */
u32 cue_outs D = 0;                                       /* (the checks) CMD_CUEOUT commands queued */
u32 cue_saves D = 0;                                      /* (the checks) MIX / VOL put to the settings sector */
u32 cue_trk_claims D = 0;                                 /* (the checks) [TRK]-held claims of the cued track's key */

static u32 rd32(u32 a)                                    /* the settings' longs sit at odd addresses */
{
    const volatile u8 *p = (const volatile u8 *)a;
    return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3];
}

u32 cue_mode(void)
{
    return cue_state ? (u32)cue_md : CUE_NONE;
}

static u32 low_t(u32 m)                                   /* the lowest set bit's track (M not 0) */
{
    u32 t = 0;
    while (!(m >> t & 1u))
        t++;
    return t;
}

u32 cue_track(void)                                       /* the carrier: the lowest cued track (0 with none) */
{
    u32 m = cue_state;
    return m ? low_t(m) : 0u;
}

/* MULTI-TRACK CUE (2026-12-22, the User: "implement it but we will need to find some cpu savings"): several tracks at
 * once, the mask in cue_state. The one setter: mode 0 or no track clears; otherwise MASK is the cue (one aligned u16
 * store, read by the ISR), MODE their mode */
void cue_setm(u32 mode, u32 mask)
{
    mask &= 0xFFFFu;
    if (mode == CUE_NONE || !mask) {
        cue_state = 0;
        cue_md = CUE_NONE;
    } else {
        cue_md = (u8)mode;
        cue_state = (u16)mask;
    }
    cue_sets++;
}

/* MODE on track T alone (the checks' and the old callers' form); mode 0 clears */
void cue_set(u32 mode, u32 t)
{
    cue_setm(mode, 1u << (t & 15u));
}

/* cue mode available (the head's rule): USB CUE (chosen in USB CONFIG, or the automatic switch's), at either speed,
 * whatever the host; a Launchpad declared by a live-control host no longer refuses it (the User, 2026-12-05); or
 * Overbridge (the mode word 6, 2026-12-20) */
static int cue_usbcue(void)
{
    extern u32 usbcue_on(void);
    return usbcue_on() != 0u;
}

/* A HOST CONNECTED AND STREAMING (2026-12-22, the User: "can the cue mode be enabled only when someone is connected in
 * overbridge mode (being in overbridge mode is not enough)"; asked about USB audio: also a USB audio host). The mode
 * alone no longer makes cue mode available: a host must have opened the mode's audio stream. Stock's own stream words,
 * which its SET_INTERFACE handler 0x40006514 starts (alternate setting 1) and stops (0) and its teardowns (unplug, bus
 * reset, a mode switch: 0x400035ee, 0x40004054) stop (usbtmp.c reads the same words for USB MODE's reasons 9 / 10):
 *   Overbridge (mode 6):  0x4030628c the IN stream on, or 0x40306264 the OUT stream's dTD head (an Overbridge client:
 *                         the Overbridge engine or a plug-in, the Wishes app, Fades);
 *   USB CUE (mode 5):     0x4058eedc the IN stream on (our full-speed start usbfs_in_prime sets it too: jank), or
 *                         0x4058eeb0 the OUT stream's dTD head: a computer recording USB CUE's 4 channels, or playing to
 *                         the DN2, and a full-speed host's 2 channels (jank, the FM-1) alike: any host with the audio
 *                         stream open counts.
 * A stream that stops for less than HOST_GRACE (a host restarting its stream, a sample-rate change re-selecting the
 * alternate setting) does not drop cue mode; a mode left (another USB CONFIG row, the automatic switch gone) still drops
 * it at the next UI pass. Read by the UI task only (cue_key, cue_poll). */
#define OB_IN_ON     (*(volatile u32 *)0x4030628Cu)
#define OB_OUT_HD    (*(volatile u32 *)0x40306264u)
#define AM_IN_ON     (*(volatile u32 *)0x4058EEDCu)
#define AM_OUT_HD    (*(volatile u32 *)0x4058EEB0u)
#define HOST_GRACE   1500u                                /* frames: a second */
static u32 host_at D = 0;                                 /* FRAMES | 1 when a stream was last seen (0: none since the mode) */

static int cue_stream(void)                               /* the mode's audio stream open, -1: not a cue mode */
{
    if (USB_MODE == MODE_OB)
        return OB_IN_ON != 0u || OB_OUT_HD != 0u;
    if (cue_usbcue())
        return AM_IN_ON != 0u || AM_OUT_HD != 0u;
    return -1;
}

static int cue_host(void)
{
    int s = cue_stream();
    if (s < 0) {
        host_at = 0;
        return 0;
    }
    if (s) {
        host_at = FRAMES | 1u;
        return 1;
    }
    return host_at != 0u && FRAMES - host_at < HOST_GRACE;
}

/* a track not cued joins the cue in MODE; a cued one leaves it by the gesture of the cue's mode (a tap in DIM, a hold in
 * BRIGHT), the other gesture switches the cue's mode (as one track's DIM -> BRIGHT did) */
static void toggle(u32 mode, u32 t)
{
    u32 m = cue_state, bit = 1u << t;
    if (!(m & bit))
        cue_setm(mode, m | bit);
    else if (mode == cue_md)
        cue_setm(mode, m & ~bit);
    else
        cue_setm(mode, m);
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
        set_cue_put(cue_vol | (cue_out ? 0x80u : 0u), cue_bal | (cue_usbon ? 0x80u : 0u));   /* (MAIN: WSET word 4's bit 15,
                                                                                              USB: bit 7) */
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
            cue_bal = (u8)clamp127((int)cue_bal + d);     /* MIX, the crossfader: A alone (2026-12-22, the User: "only
                                                           * keep the crossfader on A"; E turned it 12-21 .. 12-22) */
            knob_moved = 1;
        } else if (code == KNOB_F) {
            cue_vol = (u8)clamp127((int)cue_vol + d);     /* VOL: F alone (2026-12-22, the User: "B should not move vol") */
            knob_moved = 1;
        } else if (code == KNOB_G && d) {
            cue_usbon = d > 0;                            /* USB: right ON, left OFF */
            knob_moved = 1;
        } else if (code == KNOB_H && d) {
            cue_out = d > 0;                              /* the outputs: right CUE (MAIN ON), left NORMAL */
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
        if ((trig_pend & bit) && (!down || FRAMES - trig_at[t] >= HOLD_FR)) {
            toggle(FRAMES - trig_at[t] >= HOLD_FR ? CUE_BRIGHT : CUE_DIM, t);   /* held 0.4 s (a repeat) or let go */
            trig_pend &= ~bit;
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
                cue_on = 0;                               /* no host streaming in USB CUE or Overbridge: stock's FUNC */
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
    trig_pend |= bit;                                     /* in cue mode: decided on its release or at 0.4 s */
    trig_at[code - K_TRIG1] = FRAMES;
    eaten |= bit;
    return 1;
}

/* link.c smp_mod_apply, every frame after stock's modulation (before the frame fill reads 0x80005374 and the USB fill
 * reads cue_usb): see the head */

/* the switch's crossfade (v1.0.1, the User 2026-12-04: "when switching track cue there are little glitches. we should do
 * a short xfade on the dn2 (usb and main out)"). The main bus can only take a track whole or leave it (TO MAIN is a bit
 * in stock's DSP loop, no gain), so the switch is made in silence: the tracks it moves (the one leaving the cue, the one
 * entering it) fade out over CUE_RAMP frames (their LEVEL and three sends in the frame, cue_fade; the cued track's USB
 * gain too), the routing words change at 0, then they fade in over CUE_RAMP frames. 8 + 8 frames of 1/1500 s: 5.3 ms
 * out, 5.3 ms in, 10.7 ms the switch. A new cue during the fade goes on from where it is (no jump). */
/* MULTI-TRACK CUE (2026-12-22): the switch fades only the tracks it moves (the old mask XOR the new one); the cue's
 * USB gain fades with them only when the carrier (the lowest cued track, whose block the DSP fills with the cue's sum,
 * dnfw.inserts.bus cue) changes, so adding or removing a track above it never dips the others */
/* the switch itself, at its silent point (once a switch: out of line, so cue_frame keeps its hot pin's room) */
static __attribute__((noinline)) void cue_switch(u32 want)
{
    cue_rmask = want;
    car_t = want ? low_t(want) : 0u;
    cue_route = want ? 0x100u | car_t : 0u;
}

static u32 cue_route_now(void)
{
    u32 want = cue_state, have = cue_rmask;
    if (want != have) {                                   /* going down, or already at 0: the switch */
        cue_fade_mask = want ^ have;
        car_fade = (want & (0u - want)) != (have & (0u - have));
        if (cue_fade_g)
            cue_fade_g--;
        else
            cue_switch(want);
    } else if (cue_fade_g < CUE_RAMP) {
        cue_fade_g++;                                     /* (cue_fade_mask: the tracks of the switch made) */
    }
    return cue_rmask;
}

/* the track of voice slot B's sound, or 16 when it is none of the kit's 16: VOICE_SOUND = KIT + 52 + 1163 t. t = d x
 * 3607 >> 22 is exact for every d = 1163 t, t < 16 (3607 / 2^22 = 1 / 1163 x (1 + 1.5e-4)), d x 3607 < 2^32 below 16
 * tracks; any other d fails the check t x 1163 == d. Two multiplies, no divide */
static u32 voice_track(u32 b)
{
    u32 d = VOICE_SOUND(b) - (KIT + 52u);
    if (d >= 16u * 1163u)
        return 16u;
    u32 t = (d * 3607u) >> 22;
    return t * 1163u == d ? t : 16u;
}

/* G x V / 127, rounded down, without a 64-bit product (G <= 2^31, V <= 127); V 127: G itself */
static u32 vol_of(u32 g, u32 v)
{
    return v >= 127u ? g : (g / 127u) * v + (g % 127u) * v / 127u;
}

void cue_frame(void)
{
    u32 rm = cue_route_now(), t = car_t;
    u32 off = rm != 0u;                                   /* DIM and BRIGHT alike: off main and the sends (v1.0.1) */
    extern u32 usbcue4;                                   /* (csrc/usbfs: 4 channels to a high-speed host) */
    u32 usb = off || cue_dac || usbcue4;                  /* the fader: a cue, or USB CUE with no cue (always with 4
                                                           * channels: skl_usbout's cue branch fills them) */
    if (!usb && !was_usb)
        return;                                           /* no cue nor USB CUE now nor last frame: nothing written */
    if (off) {
        ISR_TO_MAIN = rd32(SET_TO_MAIN) | rm;             /* every cued track off main (the DSP skips them) */
        for (u32 b = 0; b < 16u; b++) {                   /* the voices playing a cued track: their sends at 0 */
            if (!(rm >> voice_track(b) & 1u))             /* (16: none, bit 16 of RM is 0) */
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
            if (car_fade && cue_fade_g < CUE_RAMP)
                g = (g / CUE_RAMP) * cue_fade_g;          /* the carrier moved: the cue's share faded through the switch */
            cue_usb[2] = 0u - g;
            cue_usb[3] = 2u + 2u * t;
            cue_usb[4] = 3u + 2u * t;
            cue_frames++;
        } else {                                          /* no cue: main x (127 - B) / 127, y = main again at 0 */
            cue_usb[2] = 0;
            cue_usb[3] = 0;
            cue_usb[4] = 1;
        }
        if (usbcue4 && !cue_usbon) {                      /* (2026-12-21) USB OFF: channels 3 / 4 silent (1 / 2 main) */
            cue_usb[1] = 0;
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
    return !cue_on && cue_avail && cue_mode() != CUE_NONE && KEY_HELD(K_TRK);
}

/* rec.c bn_led_walk, the compose's view walk first (the first write wins) */
void cue_led(void)
{
    u32 m = cue_state;                                    /* every cued track (2026-12-22: several) */
    int trk = trk_claim();
    if (!cue_on && !trk)                                  /* outside cue mode and [TRK]'s: stock's LEDs */
        return;
    u32 lm = LED_MGR();
    if (!lm)
        return;
    if (trk) {                                            /* each cued key: bright when selected, dim when not */
        for (u32 k = 0; k < 16u; k++)
            if (m >> k & 1u)
                LED_SET(lm, LED_TRIG0 + k, LED_STEADY, k == (u32)UI_TRACK ? CUE_FULL_LED : CUE_IDLE_LED);
        cue_trk_claims++;
        return;
    }
    for (u32 k = 0; k < 16u; k++)
        LED_SET(lm, LED_TRIG0 + k, LED_STEADY, (m >> k & 1u) ? CUE_FULL_LED : CUE_IDLE_LED);
    cue_led_claims++;
}

/* rec.c rt_poll, every UI pass: a compose asked when what the LEDs show changes; LIVE STATUS's mix counter (byte 121)
 * moved on a cue change */
/* THE CUE OUTPUT (2026-12-21, the User: "when cue mode is one with overbridge, main/headphone output become the cue
 * output"; docs/design/sampling/cue-usb.md sections 15, 16). The cue screen's OUT (knob H, CUE = MAIN ON, cue_out, remembered in WSET
 * word 4's bit 15): ON makes MAIN OUT and the headphones (one codec pair) play the headphone mix while cue mode applies
 * (USB CUE or Overbridge; until 2026-12-21 Overbridge only): main x M(MIX) + the cued track x C(MIX), x VOL / 127 (always: the host's DAC
 * does not set these outputs), the law of the USB pair above. The DSP blends it into the main mix after Overbridge's
 * main is made (dnfw.sampler.program.cue_out, at the driver's master-mix call): Overbridge / USB main, every track's
 * channel and the records keep the true main mix (Fades plays them). In every other mode, and with MAIN OFF, the
 * outputs are stock's: the DSP's words idle, nothing of it runs. Sent here (the UI task) through the DSP's command
 * queue as CMD_CUEOUT when what it says changes, and again every half second while on (a DSP load zeroes the words:
 * MAIN OFF until the next one);
 * the DSP moves its gains at most a quarter a block (about 2.7 ms end to end) and lets a moved cue's old track fade
 * to 0 before the new one comes in; the track's own LEVEL fade (cue_fade) runs as before. */
#define CMD_CUEOUT    11u                                 /* dnfw.sampler.machines.CMD_CUEOUT .. CUEOUT_MASK */
#define CUEOUT_MAGIC  0xC0E00000u
#define OUT_AGAIN     750u                                /* frames: half a second */

/* MULTI-TRACK CUE's DSP part (2026-12-22; dnfw.inserts.bus cue, docs/design/sampling/cue-usb.md section 18): the DSP's
 * bus pass, right before stock's main-bus sum, adds the block of every cued track that is off main this block (the
 * mask AND stock's TO MAIN word, which cue_frame sets at the switch's silent point) into the carrier's (the lowest
 * one's) and zeroes theirs. So everything that took one track's pair takes the cue's sum from the carrier, unchanged:
 * the USB pair (skl_usbout, cue_usb), Overbridge's 40 / 41 (obf_cue, cue_route), MAIN OUT's HP MIX (CMD_CUEOUT's
 * track); and every cued track's own Overbridge channel is silent (the carrier's by obf_cue, the others' blocks are
 * zeros). The ColdFire's cost does not grow with the number of tracks. The mask goes as CMD_CUEMASK (src = MAGIC | mask,
 * dest = ~src) when it changes, and again every half second while not 0 (a DSP load zeroes the DSP's word). */
#define CMD_CUEMASK    12u                                /* dnfw.sampler.machines.CMD_CUEMASK .. CUEMASK_MAGIC */
#define CUEMASK_MAGIC  0xC0F00000u
static u32 msk_sent D = 0, msk_at D = 0;                  /* the last mask sent | bit 31 (0: never), its frame */
u32 cue_msks D = 0;                                       /* (the checks) CMD_CUEMASK commands queued */
static void cue_mask_poll(u32 m)
{
    extern u32 smp_command(u32 cmd, u32 src, u32 chan, u32 thres, u32 dest_frames);
    u32 key = 1u << 31 | m;
    if (key == msk_sent && (!m || FRAMES - msk_at < OUT_AGAIN))
        return;
    if (!msk_sent && !m)
        return;                                           /* never a cue since power-on: the DSP's word is 0 */
    u32 src = CUEMASK_MAGIC | m;
    smp_command(CMD_CUEMASK, src, 0u, 0u, ~src);
    cue_msks++;
    msk_sent = key;
    msk_at = FRAMES;
}

static void cue_out_poll(void)
{
    extern u32 smp_command(u32 cmd, u32 src, u32 chan, u32 thres, u32 dest_frames);
    u32 on = cue_out && cue_avail;                        /* (2026-12-21: USB CUE too, the User's MAIN toggle) */
    u32 st = cue_state, cued = st != 0u;
    u32 b = cue_bal > 127u ? 127u : cue_bal, v = cue_vol > 127u ? 127u : cue_vol;
    cue_mask_poll(st);
    u32 src = on ? 0x100u | cue_track() : 0u;             /* the DSP's word: on, the carrier (+ the magic): its block
                                                           * holds the sum of every cued track (cue_mask_poll) */
    u32 key = 1u << 31 | src | (on ? cued << 4 | b << 9 | v << 16 : 0u);  /* what it says (bit 31: sent) */
    if (key == out_sent && (!on || FRAMES - out_at < OUT_AGAIN))
        return;
    if (!out_sent && !on)
        return;                                           /* never on since power-on: the DSP's words are idle */
    u32 gm = vol_of(b <= 64u ? 0x80000000u : (127u - b) * 34087042u, v);
    u32 gc = cued ? vol_of(b >= 63u ? 0x80000000u : b * 34087042u, v) : 0u;
    src |= CUEOUT_MAGIC;
    smp_command(CMD_CUEOUT, src, on ? gm >> 1 : 0u, on ? gc >> 1 : 0u, ~src);  /* the gains in Q30 (1.0 fits) */
    cue_outs++;
    out_sent = key;
    out_at = FRAMES;
}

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
        cue_out = (u8)(set_cue >> 15 & 1u);
        cue_usbon = (u8)(set_cue >> 7 & 1u);
    }
    int dac = cue_host();
    cue_dac = (u8)(cue_usbcue() != 0);                    /* USB CUE active: the ISR's fader with no cue (cue_frame) */
    cue_avail = (u8)(dac != 0);
    if (!dac) {                                           /* USB CUE / Overbridge left: see the head */
        if (cue_on) {
            leave_mode();
            trig_pend = 0;
            cue_drops++;
        }
        if (cue_state)                                    /* the keys' cue and CUE SET's alike (2026-12-06) */
            cue_set(CUE_NONE, 0);
    }
    u32 st = cue_state;
    if ((st | (u32)cue_md << 16) != chg_seen) {           /* the mask or the mode (LIVE STATUS 126..128) */
        chg_seen = st | (u32)cue_md << 16;
        lc_mixchg++;
    }
    int trk = trk_claim();                                /* [TRK] held: the cued key's purple follows the selection */
    u32 sig = st | (u32)(cue_on != 0) << 18 | (u32)trk << 19 | (trk ? (u32)UI_TRACK << 20 : 0u);
    if (sig != led_sig && wr_screen_obj) {
        led_sig = sig;
        LED_DIRTY(wr_screen_obj);
    }
    /* the cue screen (cue/page.c): drawn anew when it opens, closes, or what it shows changes */
    u32 ss = cue_on ? 1u << 31 | (u32)(cue_out != 0) << 30 | (u32)(cue_usbon != 0) << 29 | (u32)cue_vol << 7 | cue_bal : 0u;
    u32 sm = cue_on ? st : 0u;                            /* (the cued tracks: the title's map, 16 bits of their own) */
    if (ss != scr_sig || sm != scr_msk) {
        scr_sig = ss;
        scr_msk = sm;
        smp_overlay_dirty = 1;
    }
    cue_out_poll();
}

/* 76 CUE SET (live.c lc_rx, the MIDI task): u8 mode (0 off, 1 DIM, 2 BRIGHT), u16 mask (bit t = track t + 1; at most
 * any number of bits since 2026-12-22, multi-track cue: until then at most one, a host's one-bit mask reads as before;
 * 0 = off) [, u8 vol, u8 mix (0..127)] -> the cue's LIVE STATUS bytes (below). No data reads. Status 2: a mode over
 * 2, A or B over 127, or another length */
#define ST_ARGS 2
u32 cue_status(u8 *rp, u32 r);
u32 cue_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (n == 6u || n == 8u) {
        u32 mode = rq[3], mask = (u32)rq[4] << 8 | rq[5];
        if (mode > CUE_BRIGHT || (n == 8u && (rq[6] > 127u || rq[7] > 127u))) {
            *st = ST_ARGS;
            return r;
        }
        if (n == 8u) {
            cue_vol = rq[6];
            cue_bal = rq[7];
        }
        cue_setm(mode, mask);                             /* (2026-12-22: any mask; one bit reads as before) */
    } else if (n != 3u) {
        *st = ST_ARGS;
        return r;
    }
    return cue_status(rp, r);
}

/* LIVE STATUS's protocol 14 part (bytes 125..130), and CUE SET's answer: u8 cue mode (1 while FUNC is held in it),
 * u8 mode (0 none, 1 DIM, 2 BRIGHT), u16 mask, u8 vol (VOL, knob F since 2026-12-22, B v1.0.1 .. 2026-12-21), u8 mix (MIX, knob A); the bytes kept where they were */
u32 cue_status(u8 *rp, u32 r)
{
    u32 mode = cue_mode(), mask = cue_state;
    rp[r++] = cue_on;
    rp[r++] = (u8)mode;
    rp[r++] = (u8)(mask >> 8);
    rp[r++] = (u8)mask;
    rp[r++] = cue_vol;
    rp[r++] = cue_bal;
    return r;
}
