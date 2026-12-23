/* The play mode on the [PTN] / [SONG] keys' LEDs (2026-12-02, the User: "could the song and ptn button be dimmed on
 * when in song or pattern mode, to reflect the current mode"). docs/research/coldfire/leds.md has the LED path.
 *
 * Stock 1.12 (docs/research/coldfire/leds.md, "The play mode on PTN / SONG"):
 *   - PATTERN is LED id 4, SONG id 5 (the firmware's LED name table 0x401f393c; phys = id - 1);
 *   - the mode is project settings + 48 (u32 at 0x42432a91, an odd address: 0 pattern, 1 song, 2 chain; stock's getter
 *     0x40047386, setter 0x40047320);
 *   - the compose (0x4002c854) clears the LedManager, walks the views (each claims what it lights, the first write
 *     wins), then gives every LED nobody claimed the backlight (1, 1).
 *
 * ml_led runs in rec.c bn_led_walk AFTER stock's view walk: in song mode (1) it lights SONG, otherwise (pattern or
 * chain mode) PTN, steady dim white (2, ML_DIM). Stock's views have claimed first, so wherever stock lights the key
 * (pressed, its menu up) LED_SET returns at once and stock's light stays exactly stock's; only the backlight a key
 * would otherwise get is replaced. ml_poll (rt_poll, every UI pass) asks for one compose when the mode changes.
 * Nothing runs per audio frame.
 *
 * [TRK] red while TRK SELECT is SILENT (2026-12-23, the User: "when track select is in silent mode, can the track
 * button be red (unless set to another color by a mode like mutes etc)"). TRACK is LED id 1; TRK SELECT is stock's
 * PERSONALIZE byte 0x405CE8A9 (0 NORMAL, 1 SILENT, 2 MANUAL, 3 INVERTED; our [TRK] double press toggles it through
 * stock's setter, csrc/livectl/pagefill.c). Same scheme as the mode light: ml_led, after stock's view walk, claims
 * TRACK steady red (2, TR_RED) while SILENT, so only the backlight stock gives an unclaimed [TRK] is replaced; every
 * state a stock view lights (held, mute mode, ...) stays stock's. NORMAL: nothing claimed. ml_poll's signature holds
 * the setting too (bit 1), so a change asks one compose. Kept to a few instructions: the page renderer's .text ended
 * 74 bytes before its .rodata window (cpage.py HOT rodata_at); past it the image skips a 2 KiB window. */
typedef unsigned int u32;
typedef unsigned char u8;

#define D __attribute__((section(".data")))

#define LED_MGR     ((u32 (*)(void))0x4018AD9Cu)
#define LED_SET     ((void (*)(u32, u32, u32, u32))0x4002C318u)
#define LED_DIRTY   ((void (*)(void *))0x4011D5F4u)
#define MODE_AT     0x42432A91u                         /* project settings + 48: 0 pattern, 1 song, 2 chain */
#define MODE_SONG   1u
#define LED_PATTERN 4u
#define LED_SONG    5u
#define LED_STEADY  2u
#define LED_TRACK   1u
#define TSL_AT      0x405CE8A9u                         /* stock's TRK SELECT byte (getter 0x400BBB0E) */
#define TSL_SILENT  1u
#define TR_RED      17u                                 /* palette: red 2..17, the brightest (the recorder trig's) */
#define ML_DIM      102u                                /* palette: white 98..113, level 5 (16/16/16 at LED
                                                         * INTENSITY's middle; stock's full white 113 is 48/48/48) */

u32 ml_claims D = 0;                                    /* (the checks) composes that asked for the mode light */
u32 ml_marks D = 0;                                     /* (the checks) composes asked by a mode change */
static u32 ml_seen D = 0xFFu;

static u32 tr_silent(void)
{
    return *(const volatile u8 *)TSL_AT == TSL_SILENT;
}

static u32 ml_song(void)
{
    const volatile u8 *p = (const volatile u8 *)MODE_AT;
    u32 m = (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3];
    return m == MODE_SONG;
}

/* rec.c bn_led_walk, after stock's view walk: only a key no view claimed gets it */
void ml_led(void)
{
    u32 lm = LED_MGR();
    if (!lm)
        return;
    LED_SET(lm, ml_song() ? LED_SONG : LED_PATTERN, LED_STEADY, ML_DIM);
    ml_claims++;
    if (tr_silent())                                    /* [TRK] red where stock leaves it unlit */
        LED_SET(lm, LED_TRACK, LED_STEADY, TR_RED);
}

/* rec.c rt_poll, every UI pass: a compose asked once when the mode changes */
void ml_poll(void)
{
    extern void *wr_screen_obj;
    u32 s = ml_song() | tr_silent() << 1;               /* the mode, and TRK SELECT SILENT */
    if (s != ml_seen && wr_screen_obj) {
        ml_seen = s;
        LED_DIRTY(wr_screen_obj);
        ml_marks++;
    }
}
