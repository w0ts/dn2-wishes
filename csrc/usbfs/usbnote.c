/* What the USB link switched to, said once in our message box (2026-12-02, the User: "when the USB/jank state changes,
 * show a short popup on the DN2 telling what it switched to"; then "use the popup layout we use everywhere else").
 *
 * Once a UI pass (page.c wr_poll, after jank.c jk_poll), three states are watched; each must stay the same for its settle time
 * before it counts (a re-enumeration, the auto switch's own detach and attach, a lease that lapses and is asked again at once
 * show nothing), and a note is shown only when the settled state differs from the one last said:
 *   live control  off / jank / jank with a Launchpad (live.c lc_on: 0, LC_DAC or on without the note push, LC_NOTES)
 *                 -> "HOST DISCONNECTED" / "HOST CONNECTED" / "LAUNCHPAD" (the User, 2026-12-21: generic, was "JANK OFF" / "JANK ON"); off settles in 2 s (jank asks again at once when the lease lapses)
 *                 (protocol 18, 2026-12-17, the User: "No popup for the app") live control with LIVE ON's LC_APP (0x10, the
 *                 User's own Mac app) set, whatever other bits come with it: no note at all, neither when it comes nor
 *                 when it ends; a jank after it says HOST CONNECTED / LAUNCHPAD as usual
 *   the USB mode  usbfs.c's automatic switch (usbfs_saved != 0: a full-speed host made USB CUE out of 6, 2 or 5; since
 *                 2026-12-05 "USB CUE", was "USB AUDIO+MIDI") -> "USB CUE"; back (usbfs_saved 0 and the mode word is the
 *                 saved one again) -> "USB OVERBRIDGE" / "USB MIDI" / "USB AUDIO/MIDI"; a mode the menu chose says
 *                 nothing new (the menu shows it); 2026-12-17: 87 USB MODE's temporary mode (usbtmp.c ut_mode, a host's app
 *                 asked) -> the same three names for the mode it switched to, and for the mode it went back to (ut_back;
 *                 0 when a USB CONFIG row ended it: the menu shows that)
 *   USB clock     MIDI clock (0xF8) coming in over USB: the USB MIDI parser 0x4011f3c0 puts every real-time byte in a ring of
 *                 256 four-byte slots at 0x4664c404, its next index at 0x445090a4 (0x4011f2ca) [R]; a clock byte within the
 *                 last 0.25 s = clock in -> "USB CLOCK IN" when it starts after 2 s without; its end says nothing (jank
 *                 sends clock only while it plays). Whether the DN2 follows it is stock's CLOCK RECEIVE / INPUT FROM.
 * The note is live control's MESSAGE box (csrc/livectl/msg.c lc_msg_local: the centred box over the finished frame that
 * jank's Launchpad feedback uses, 2 s; a newer note or MESSAGE replaces it). Stock's title-bar pop-up (popup_show
 * 0x400562e6) is not used: on the DN2 it showed only as stock's small strip, hidden by menus and our overlays (measured
 * 2026-12-02). Never while a stock dialog is up (page.c wr_dialog_up): a change waits for the dialog to go. One note at
 * a time: while one waits, the other states are not settled (they settle after it). */
typedef unsigned int u32;
typedef unsigned char u8;

#define D __attribute__((section(".data")))

#define FRAMES     (*(volatile u32 *)0x4058F8D4u)          /* audio frames, 1,500 a second */
#define MODE       (*(volatile u32 *)0x4058F2A8u)          /* stock's USB mode word: 2 MIDI, 5 AUDIO/MIDI, 6 Overbridge */
#define RT_NEXT    (*(volatile u32 *)0x445090A4u)          /* the USB parser's real-time ring: the next slot, 0..255 */
#define RT_RING    ((volatile u8 *)0x4664C404u)            /* 256 x 4 bytes, the byte first */
#define RT_SLOTS   256u
#define CLOCK      0xF8u

#define SETTLE     750u                                     /* frames: 0.5 s */
#define SETTLE_OFF 3000u                                    /* 2 s: live control off, USB clock gone */
#define CLOCK_GAP  375u                                     /* 0.25 s: no clock byte for this long = no clock */
#define NOTE_100MS 20u                                      /* a note's time in the box: 2 s */

extern void lc_msg_local(const char *text, u32 dur_100ms);  /* csrc/livectl/msg.c: our message box */

enum { UN_NONE, UN_JANK_ON, UN_LAUNCHPAD, UN_JANK_OFF, UN_AUDIO, UN_BACK_OB, UN_BACK_MIDI, UN_CLOCK, UN_BACK_AM, UN_KINDS };
static const char *const TEXT[UN_KINDS] = {"", "HOST CONNECTED", "LAUNCHPAD", "HOST DISCONNECTED", "USB CUE", "USB OVERBRIDGE",
                                           "USB MIDI", "USB CLOCK IN", "USB AUDIO/MIDI"};

struct watch { u8 cand, said; u32 since; };

static struct watch w_live D = {0, 0, 0}, w_mode D = {0, 0, 0}, w_clock D = {0, 0, 0};
static u32 rt_seen D = 0, clock_at D = 0;                   /* the ring slot read up to; FRAMES | 1 at the last clock byte */
static u8 rt_started D = 0;                                 /* the first pass takes the ring as it is (old slots are not news) */
static u32 saved_mode D = 0;                                /* the mode the automatic switch will go back to */
static u8 due D = UN_NONE;                                  /* a note waiting (a stock dialog up) */
u32 un_count[UN_KINDS] D = {0};                             /* notes shown, each kind (the emulator check reads them) */
u32 un_last D = 0;                                          /* the last kind shown */

/* the settled value of W given its value now: -> 1 when it has just changed (W->said is the new one) */
static int settle(struct watch *w, u32 now, u32 v, u32 hold)
{
    if (v != w->cand) {
        w->cand = (u8)v;
        w->since = now;
        return 0;
    }
    if (v == w->said || now - w->since < hold)
        return 0;
    w->said = (u8)v;
    return 1;
}

#define LIVE_APP 3u                                         /* live_state: the User's own app (no note) */
#define LC_APP_BIT 0x10u                                    /* (csrc/livectl/live.h LC_APP, protocol 18) */

static u32 live_state(void)                                 /* 0 off, 1 jank, 2 jank with a Launchpad, 3 the User's app */
{
    extern volatile u8 lc_on;
    u8 on = lc_on;
    if (on & LC_APP_BIT)                                    /* whatever other bits come with it */
        return LIVE_APP;
    return !on ? 0u : (on & 5u) ? 2u : 1u;                  /* (LC_NOTES or, protocol 16, LC_STEPS: a Launchpad) */
}

/* the live watch just settled to ST (it was PREV) -> its note: none for the User's app, nor for its end */
static u32 live_note(u32 st, u32 prev)
{
    if (st == LIVE_APP || (st == 0u && prev == LIVE_APP))
        return UN_NONE;
    return st == 0u ? UN_JANK_OFF : st == 1u ? UN_JANK_ON : UN_LAUNCHPAD;
}

static u32 clock_state(u32 now)                             /* 1 while clock bytes come in over USB */
{
    u32 next = RT_NEXT & (RT_SLOTS - 1u);
    if (!rt_started) {
        rt_started = 1;
        rt_seen = next;
    }
    for (u32 k = 0; rt_seen != next && k < RT_SLOTS; k++) {
        if (RT_RING[4u * rt_seen] == CLOCK)
            clock_at = now | 1u;
        rt_seen = (rt_seen + 1u) & (RT_SLOTS - 1u);
    }
    return clock_at && (int)(now - clock_at) < (int)CLOCK_GAP;     /* signed: the stamp's | 1 may be a frame ahead */
}

static u32 mode_kind(u32 word)                              /* a mode word -> its note (UN_NONE: none) */
{
    return word == 6u ? UN_BACK_OB : word == 2u ? UN_BACK_MIDI : word == 5u ? UN_BACK_AM : UN_NONE;
}

#define ST_TEMP 16u                                         /* the mode watch: 0 none, 1 the automatic switch, 16 + word temporary */

/* the mode watch's state just settled to ST (it was PREV) -> the note */
static u32 mode_note(u32 st, u32 prev)
{
    extern u32 ut_back;
    if (st == 1u)
        return UN_AUDIO;
    if (st >= ST_TEMP)
        return mode_kind(st - ST_TEMP);
    if (prev >= ST_TEMP)                                    /* the temporary mode ended: the mode it went back to */
        return ut_back && MODE == ut_back ? mode_kind(ut_back) : UN_NONE;
    if (MODE == saved_mode)                                 /* the automatic switch went back (the menu's own choice: nothing said) */
        return mode_kind(saved_mode);
    return UN_NONE;
}

/* page.c wr_poll, once a UI pass; DIALOG: a stock dialog is up */
void un_poll(int dialog)
{
    extern u32 usbfs_saved, ut_mode;
    u32 now = FRAMES, sv = usbfs_saved, tm = ut_mode, st;
    if (sv)
        saved_mode = sv;
    if (!due) {                                             /* one change at a time: the others settle once it is said */
        u32 prev = w_live.said;
        st = live_state();
        if (settle(&w_live, now, st, st ? SETTLE : SETTLE_OFF))
            due = (u8)live_note(st, prev);
    }
    if (!due) {
        u32 prev = w_mode.said;
        st = sv ? 1u : tm ? ST_TEMP + tm : 0u;
        if (settle(&w_mode, now, st, SETTLE))
            due = (u8)mode_note(st, prev);
    }
    st = clock_state(now);                                  /* (the ring is read every pass) */
    if (!due && settle(&w_clock, now, st, st ? SETTLE : SETTLE_OFF) && st)
        due = UN_CLOCK;
    if (!due || dialog)
        return;
    lc_msg_local(TEXT[due], NOTE_100MS);
    un_count[due]++;
    un_last = due;
    due = UN_NONE;
}
