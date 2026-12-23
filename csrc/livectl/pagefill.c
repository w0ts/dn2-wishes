/* The per-track fill mode on [PAGE] (2026-12-21, the User's decisions; docs/design/live-control/live-control.md "94 TRACK
 * FILL", "The fill mode on [PAGE]").
 *
 * Stock 1.12 (read from the code): the TransportView's key handler takes [PAGE]'s press at 0x4006c440: with YES held and
 * the record object's +701 set, stock's latched fill (0x40136d30); else, outside GRID RECORDING (0x40055cca: record object
 * +617 and +624), the global fill on (0x40136cf6: 0x4463fcb9 = 1), and it notes the press (view + 136). The release
 * (0x4006c484) clears the global fill (0x40136d00(1)) when it saw the press, and in GRID RECORDING turns the page.
 *
 * Ours, on a [PAGE] press with nothing else held (no other key down, FUNC and YES included), no stock question or dialog
 * up, not in GRID RECORDING, the RECORDER and FLEX REC closed (rec.c smp_ui_pop decides the last two):
 *   - the press is held back (stock does not see it). Let go within PFL_HOLD_TICKS: a tap, dropped with its release
 *     (no fill at all). Still held after PFL_HOLD_TICKS: the press goes on to stock as it came (smp_ui_pop serves it
 *     from pfl_due), and stock's global fill runs until the release, as before but PFL_HOLD_TICKS later. Another key
 *     pressed while the press waits: the press goes on at once (PAGE was a modifier).
 *   - a second press within PFL_DTAP_TICKS of a tap's release (no key or knob between) enters the mode, while it stays
 *     held: tf_on (tfill.c) takes the last selection at once; each [TRIG] press toggles its track's tf_on and does
 *     nothing else (its repeats and release dropped too, even after the mode ends); the 16 [TRIG] LEDs are ours, dim
 *     green, bright green where the track fills (tf_on). [PAGE]'s release stops every fill of ours (tf_on cleared) and
 *     ends the mode; stock never saw the press, so its release is dropped too.
 *   - the selection is the tf_on mask after each toggle in the mode (pfl_sel), kept until the next double tap.
 * Live only, never saved. Nothing runs per audio frame: the UI task only (smp_ui_pop, rt_poll, bn_led_walk).
 *
 * [TRK] double press: SETTINGS > PERSONALIZE > TRK SELECT between NORMAL and SILENT (2026-12-22, the User: "double press on
 * track toggle the setting "personalise: track select": normal/silent. with a short notice popup").
 *
 * Stock 1.12 (read from the code): TRK SELECT is the byte 0x405ce8a9 of stock's settings block, 0 NORMAL, 1 SILENT,
 * 2 MANUAL, 3 INVERTED (the menu's names, 0x401e9f40); its getter 0x400bbb0e and its setter 0x400bbb2e (the byte, through
 * 0x400bb65c, which also clears the block's header word 0x405ce85c) are the ones PERSONALIZE's row calls (0x40096a0c); the
 * row reads the getter each time it draws. [TRK] held is stock's TrackSelectionView (key handler 0x40072510): [TRIG] n
 * selects track n (0x400717f8), [TRK]'s release closes the view; nothing else happens on a press or a release.
 *
 * Ours watches [TRK]'s items and never holds one back or drops one: stock sees every press and release exactly as before,
 * with no delay. A press within PFL_DTAP_TICKS of the release of a short press (a tap: let go within TSL_TAP_TICKS), with no
 * other key or knob between and nothing else held, no stock question or dialog up and the RECORDER and FLEX REC closed,
 * puts SILENT if the setting is SILENT -> NORMAL, else (NORMAL, MANUAL, INVERTED) -> SILENT, through stock's setter, and
 * shows "TRACK SELECT: <new value>" in our message box (msg.c lc_msg_local) for 1 s. That press still goes on to stock
 * (its track select while held, as any press). */
#include "live.h"

#define KEY_HELD   ((int (*)(u32))0x4011FAC4u)              /* (code) -> 1 while held */
#define TICK       (*(volatile u32 *)0x466768B0u)           /* the panel tick, 0..4095, 121 a second */
#define REC_OBJ    (*(u8 *volatile *)0x446488C8u)           /* stock's record state object (livectl/rec.c) */
#define RO_ALLOWED 617u
#define RO_GRID    624u
#define LED_MGR    ((u32 (*)(void))0x4018AD9Cu)
#define LED_SET    ((void (*)(u32, u32, u32, u32))0x4002C318u)
#define LED_DIRTY  ((void (*)(void *))0x4011D5F4u)
#define LED_TRIG0  26u
#define LED_STEADY 2u
#define PFL_DIM    22u                                      /* palette green 18..33: level 5 (as stock's dim white 102) */
#define PFL_BRIGHT 33u                                      /* the brightest green (stock's grid page green) */
#define IT_KEY     0
#define IT_KNOB    1
#define F_PRESS    0x01u
#define F_REPEAT   0x08u
#define F_RELEASE  0x10u
#define K_PAGE     22u
#define K_TRIG1    25u
#define K_LAST     54u
#define PFL_ITEM   16u
#define PFL_HOLD_TICKS 18u                                  /* 0.15 s: a press held longer is a hold (stock's own hold
                                                             * reading, its first repeat, is 24 ticks, 0.2 s) */
#define PFL_DTAP_TICKS 36u                                  /* the second press within 0.3 s of the tap's release */
#define K_TRK      16u
#define TSL_TAP_TICKS 36u                                   /* [TRK]'s first press let go within 0.3 s: a tap */
#define TSL_GET    ((u32 (*)(void))0x400BBB0Eu)             /* stock's TRK SELECT getter: 0..3 */
#define TSL_SET    ((void (*)(u32))0x400BBB2Eu)             /* and its setter (PERSONALIZE's row) */
#define TSL_NORMAL 0u
#define TSL_SILENT 1u
#define TSL_100MS  10u                                      /* the notice: 1 s */

enum { PFL_IDLE, PFL_WAIT, PFL_STOCK, PFL_MODE };

extern volatile u8 tf_on[16];
extern void lc_msg_local(const char *text, u32 dur_100ms);  /* msg.c: our message box */

volatile u32 pfl_state D = PFL_IDLE;
volatile u32 pfl_sel D = 0;                                 /* the last selection (bit t: track t + 1) */
volatile u32 pfl_taps D = 0, pfl_holds D = 0, pfl_modes D = 0, pfl_toggles D = 0, pfl_ends D = 0;   /* (the checks) */
volatile u32 pfl_hold_ticks D = 0;                          /* the last hold's wait, press to its press served (ticks) */
static u32 pfl_at D = 0;                                    /* the held-back press, in ticks */
static u32 pfl_tap_at D = 0;
static u32 pfl_tapped D = 0;                                /* the last [PAGE] item was a tap's release */
static u32 pfl_now D = 0;                                   /* serve the held-back press at the next pop */
static u32 pfl_serving D = 0;                               /* the press being served is ours */
static u32 pfl_eaten D = 0;                                 /* [TRIG]s whose press the mode took */
static u32 pfl_sig D = 0;
static u8 pfl_item[PFL_ITEM] __attribute__((aligned(4))) D = {0};
volatile u32 tsl_toggles D = 0, tsl_taps D = 0;             /* (the checks) */
static u32 tsl_down_at D = 0;                               /* [TRK]'s last press, in ticks */
static u32 tsl_down D = 0;                                  /* that press counts toward a double press */
static u32 tsl_tap_at D = 0;
static u32 tsl_tapped D = 0;                                /* the last [TRK] item was a tap's release */

static u32 ticks_since(u32 at)
{
    return (TICK - at) & 0xFFFu;
}

static u32 tf_mask(void)
{
    u32 m = 0;
    for (u32 t = 0; t < 16u; t++)
        if (tf_on[t])
            m |= 1u << t;
    return m;
}

static int grid_rec(void)
{
    const u8 *o = REC_OBJ;
    return o && o[RO_ALLOWED] && o[RO_GRID];
}

static int others_held(u32 self)
{
    for (u32 k = 1; k <= K_LAST; k++)
        if (k != self && KEY_HELD(k))
            return 1;
    return 0;
}

static void mode_end(void)
{
    for (u32 t = 0; t < 16u; t++)
        tf_on[t] = 0;
    pfl_state = PFL_IDLE;
    pfl_ends++;
}

/* rec.c smp_ui_pop, before the UI queue's receive: the held-back press, when it is due (a hold), else 0 */
u8 *pfl_due(void)
{
    if (pfl_serving) {                              /* served at the last pop and not seen by pfl_key (an earlier hook
                                                     * dropped it): stock's anyway, never held back again */
        pfl_serving = 0;
        if (pfl_state == PFL_WAIT)
            pfl_state = PFL_STOCK;
        return 0;
    }
    if (pfl_state != PFL_WAIT)
        return 0;
    if (!pfl_now && ticks_since(pfl_at) < PFL_HOLD_TICKS)
        return 0;
    if (!KEY_HELD(K_PAGE))
        return 0;                                   /* (its release is on the way: a tap) */
    pfl_now = 0;
    pfl_serving = 1;
    pfl_hold_ticks = ticks_since(pfl_at);
    return pfl_item;
}

static int page_item(const u8 *it, int down, u32 flags, int allowed)
{
    if (pfl_serving && it == pfl_item) {            /* the held-back press, served: stock's from here on */
        pfl_serving = 0;
        pfl_state = PFL_STOCK;
        pfl_holds++;
        return 0;
    }
    if (down && !(flags & F_REPEAT)) {
        if (pfl_state == PFL_MODE)
            mode_end();                             /* (a press with no release seen: the mode is over) */
        if (!allowed || others_held(K_PAGE) || grid_rec()) {
            pfl_state = PFL_STOCK;
            pfl_tapped = 0;
            return 0;
        }
        if (pfl_tapped && ticks_since(pfl_tap_at) <= PFL_DTAP_TICKS) {
            pfl_tapped = 0;
            for (u32 t = 0; t < 16u; t++)
                tf_on[t] = (u8)(pfl_sel >> t & 1u);
            pfl_state = PFL_MODE;
            pfl_modes++;
            return 1;
        }
        for (u32 k = 0; k < PFL_ITEM; k++)
            pfl_item[k] = it[k];
        pfl_at = TICK;
        pfl_tapped = 0;
        pfl_now = 0;
        pfl_state = PFL_WAIT;
        return 1;
    }
    if (down)                                       /* a repeat: stock's only once it had the press */
        return pfl_state == PFL_WAIT || pfl_state == PFL_MODE;
    if (pfl_state == PFL_WAIT) {                    /* let go before the hold: a tap, no fill */
        pfl_state = PFL_IDLE;
        pfl_tapped = 1;
        pfl_tap_at = TICK;
        pfl_taps++;
        return 1;
    }
    if (pfl_state == PFL_MODE) {
        mode_end();
        return 1;
    }
    pfl_state = PFL_IDLE;
    return 0;
}

static void tsl_toggle(void)
{
    u32 v = TSL_GET() == TSL_SILENT ? TSL_NORMAL : TSL_SILENT;
    TSL_SET(v);
    lc_msg_local(v == TSL_SILENT ? "TRACK SELECT: SILENT" : "TRACK SELECT: NORMAL", TSL_100MS);
    tsl_toggles++;
}

/* [TRK]'s item (never dropped: stock sees it as it came) */
static void trk_item(int down, u32 flags, int allowed)
{
    if (flags & F_REPEAT)
        return;
    if (down) {
        int ok = allowed && !others_held(K_TRK);
        if (ok && tsl_tapped && ticks_since(tsl_tap_at) <= PFL_DTAP_TICKS) {
            tsl_tapped = 0;
            tsl_down = 0;
            tsl_toggle();
            return;
        }
        tsl_tapped = 0;
        tsl_down = (u32)ok;
        tsl_down_at = TICK;
        return;
    }
    if (tsl_down && ticks_since(tsl_down_at) <= TSL_TAP_TICKS) {
        tsl_tapped = 1;
        tsl_tap_at = TICK;
        tsl_taps++;
    }
    tsl_down = 0;
}

/* rec.c smp_ui_pop, every item (ALLOWED: the RECORDER and FLEX REC closed): -> 1 when it is dropped */
NOJT int pfl_key(const u8 *it, u32 code, u32 flags, int allowed)
{
    extern int wr_dialog_up(void);
    if (it[0] == IT_KNOB) {
        pfl_tapped = 0;
        tsl_tapped = 0;
        tsl_down = 0;
        return 0;
    }
    if (it[0] != IT_KEY)
        return 0;
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    if (code == K_PAGE) {
        tsl_tapped = 0;
        tsl_down = 0;
        return page_item(it, down, flags, allowed && !wr_dialog_up());
    }
    if (code == K_TRK)
        trk_item(down, flags, allowed && !wr_dialog_up());
    else if (down && !(flags & F_REPEAT)) {
        tsl_tapped = 0;                             /* another key between [TRK]'s two presses: not a double press */
        tsl_down = 0;
    }
    if (down && !(flags & F_REPEAT)) {
        pfl_tapped = 0;                             /* another key between two taps: not a double tap */
        if (pfl_state == PFL_WAIT)
            pfl_now = 1;                            /* PAGE a modifier: its press goes on at the next pop */
    }
    if (code >= K_TRIG1 && code < K_TRIG1 + 16u) {
        u32 t = code - K_TRIG1, bit = 1u << t;
        if (pfl_state == PFL_MODE && down && !(flags & F_REPEAT)) {
            tf_on[t] = tf_on[t] ? 0u : 1u;
            pfl_sel = tf_mask();
            pfl_eaten |= bit;
            pfl_toggles++;
            return 1;
        }
        if (pfl_eaten & bit) {
            if (!down)
                pfl_eaten &= ~bit;
            return 1;
        }
    }
    return 0;
}

/* rec.c bn_led_walk, before the other claims: the mode's [TRIG] LEDs */
void pfl_led(void)
{
    if (pfl_state != PFL_MODE)
        return;
    u32 lm = LED_MGR();
    if (!lm)
        return;
    for (u32 k = 0; k < 16u; k++)
        LED_SET(lm, LED_TRIG0 + k, LED_STEADY, tf_on[k] ? PFL_BRIGHT : PFL_DIM);
}

/* rectrig.c rt_poll, every UI pass: the mode ends if [PAGE] is up without its release seen; the LEDs follow */
void pfl_poll(void)
{
    extern void *wr_screen_obj;
    if (pfl_state == PFL_MODE && !KEY_HELD(K_PAGE))
        mode_end();
    if (pfl_state == PFL_WAIT && !pfl_serving && !KEY_HELD(K_PAGE) && ticks_since(pfl_at) > 4u * PFL_HOLD_TICKS)
        pfl_state = PFL_IDLE;                       /* (a release no one handed us) */
    u32 sig = pfl_state == PFL_MODE ? 0x10000u | tf_mask() : 0u;
    if (sig != pfl_sig && wr_screen_obj) {
        pfl_sig = sig;
        LED_DIRTY(wr_screen_obj);
    }
}
