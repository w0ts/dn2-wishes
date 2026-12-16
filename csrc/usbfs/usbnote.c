/* What the USB link switched to, said once in our message box (2026-12-02, the User: "when the USB/jank state changes,
 * show a short popup on the DN2 telling what it switched to"; then "use the popup layout we use everywhere else").
 *
 * Once a UI pass (page.c wr_poll, after jank.c jk_poll), three states are watched; each must stay the same for its settle time
 * before it counts (a re-enumeration, the auto switch's own detach and attach, a lease that lapses and is asked again at once
 * show nothing), and a note is shown only when the settled state differs from the one last said:
 *   live control  off / jank / jank with a Launchpad (live.c lc_on: 0, LC_DAC or on without the note push, LC_NOTES)
 *                 -> "JANK OFF" / "JANK ON" / "LAUNCHPAD"; off settles in 2 s (jank asks again at once when the lease lapses)
 *   the USB mode  usbfs.c's automatic switch (usbfs_saved != 0: a full-speed host made USB CUE out of 6, 2 or 5; since
 *                 2026-12-05 "USB CUE", was "USB AUDIO+MIDI") -> "USB CUE"; back (usbfs_saved 0 and the mode word is the
 *                 saved one again) -> "USB OVERBRIDGE" / "USB MIDI" / "USB AUDIO/MIDI"; a mode the menu chose says
 *                 nothing new (the menu shows it)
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
static const char *const TEXT[UN_KINDS] = {"", "JANK ON", "LAUNCHPAD", "JANK OFF", "USB CUE", "USB OVERBRIDGE",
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

static u32 live_state(void)                                 /* 0 off, 1 jank, 2 jank with a Launchpad */
{
    extern volatile u8 lc_on;
    u8 on = lc_on;
    return !on ? 0u : (on & 5u) ? 2u : 1u;                  /* (LC_NOTES or, protocol 16, LC_STEPS: a Launchpad) */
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

static u32 live_kind(u32 st)
{
    return st == 0u ? UN_JANK_OFF : st == 1u ? UN_JANK_ON : UN_LAUNCHPAD;
}

/* page.c wr_poll, once a UI pass; DIALOG: a stock dialog is up */
void un_poll(int dialog)
{
    extern u32 usbfs_saved;
    u32 now = FRAMES, sv = usbfs_saved, st;
    if (sv)
        saved_mode = sv;
    if (!due) {                                             /* one change at a time: the others settle once it is said */
        st = live_state();
        if (settle(&w_live, now, st, st ? SETTLE : SETTLE_OFF))
            due = (u8)live_kind(st);
    }
    if (!due) {
        st = sv != 0u;
        if (settle(&w_mode, now, st, SETTLE)) {
            if (st)
                due = UN_AUDIO;
            else if (MODE == saved_mode && (saved_mode == 6u || saved_mode == 2u || saved_mode == 5u))
                due = saved_mode == 6u ? UN_BACK_OB : saved_mode == 2u ? UN_BACK_MIDI : UN_BACK_AM; /* (the menu's own
                                                                                                      * choice: nothing said) */
        }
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
