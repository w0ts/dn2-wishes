/* Full-speed USB AUDIO/MIDI, stage 1: enumeration only (docs/design/system/usb-fs-audio.md sections 2, 6; 2026-11-29).
 *
 * Mode 5 (USB AUDIO/MIDI) keeps its number and its table entry's HS flag 1: the controller negotiates as it always did. A
 * full-speed-only host (jank's ESP32-S3) never completes the high-speed chirp, so the port settles at full speed by itself.
 * Stock never reads the speed (PORTSC bits 27:26, PSPD); this does, once per SETUP packet (usbfs.S usbfs_speed_hook, hook P at
 * 0x40006f94, the first instruction of the bottom half's setup branch: the reset is over, the host has not been answered):
 *   mode 5, PSPD 00 (full)   the entry pointer 0x4058f2a4 -> our copy of entry 5 (usbfs_entry): the full-speed configuration
 *                            descriptor (stock's table patched in place: iso mps 392, feedback 3, MIDI bulk 64) and the setup (usbfs.S usbfs_setup)
 *   mode 5, any other speed  stock's entry 5 (0x40287af0 + 5 x 40)
 *   any other mode           nothing is touched (usbfs_on cleared)
 * The device descriptor (PID 0x1034), the strings and the teardown are stock's. No audio code changes in stage 1: a full-speed
 * host that opens a stream gets stock's 56-byte packets (stage 2 changes them).
 *
 * The record (usbfs_rec) is always on, in the C chunk's RAM, so the debug monitor's PEEK reads what the unit saw: PORTSC at the
 * last SETUP, the entry P chose, the SETUPs and choices, the automatic switch's switches and restores, and at full speed the audio
 * path's counts (usbfs_note). (2026-12-05 they went for room; 2026-12-12 back, the User: Wishes is a Multitone guest, no 2 MiB
 * bound; docs/design/system/usb-fs-audio.md section 16.) */
typedef unsigned int u32;
typedef unsigned char u8;
typedef unsigned short u16;

#define D __attribute__((section(".data")))

#define MODE   (*(volatile u32 *)0x4058F2A8u)           /* stock's USB mode word (getter 0x40006c4a): 5 AUDIO/MIDI, 6 Overbridge */
#define ENTRY  (*(volatile u32 *)0x4058F2A4u)           /* the current mode's table entry */
#define PORTSC (*(volatile u32 *)0xFC0B0184u)           /* the controller's port status: bits 27:26 PSPD (00 full, 01 low, 10 high) */
#define STOCK_ENTRY5 (0x40287AF0u + 5u * 40u)
#define STOCK_ENTRY2 (0x40287AF0u + 2u * 40u)

extern void usbfs_setup(void);                          /* usbfs.S: stock's 0x400040a6 with the full-speed constants */

/* The full-speed configuration is stock's own configuration table (0x402fc3c3, 0x148 bytes, in RAM) with these nine bytes changed while the host is
 * full speed and put back for a high-speed one (the image has no room for a second copy: docs/design/system/usb-fs-audio.md section 14). Offsets
 * in the configuration: iso OUT 0x03's and iso IN 0x83's wMaxPacketSize 56 -> 392, the feedback endpoint's 4 -> 3, the MIDI bulk endpoints' 512 -> 64.
 * (wTotalLength is stock's own: its code writes it at 0x40006800.) */
#define STOCK_CFG 0x402FC3C3u
/* (2026-12-05, USB CUE at high speed; docs/design/sampling/cue-usb.md section 12) a third column: the 4-channel configuration, stock's
 * high-speed one with terminal 5's channels (+0x44) and AS_GENERAL's (+0xD1) 2 -> 4 and iso IN 0x83's wMaxPacketSize 56 -> 112.
 * Columns: 0 stock (high speed), 1 full speed, 2 USB CUE at high speed */
struct patch { u16 at; u8 v[3]; };
static const struct patch PATCH[11] = {
    {0x0A3, {0x38, 0x88, 0x38}}, {0x0A4, {0x00, 0x01, 0x00}}, {0x0B2, {0x04, 0x03, 0x04}}, {0x0E1, {0x38, 0x88, 0x70}},
    {0x0E2, {0x00, 0x01, 0x00}}, {0x130, {0x00, 0x40, 0x00}}, {0x131, {0x02, 0x00, 0x02}}, {0x13E, {0x00, 0x40, 0x00}},
    {0x13F, {0x02, 0x00, 0x02}}, {0x044, {0x02, 0x02, 0x04}}, {0x0D1, {0x02, 0x02, 0x04}},
};

static void patch_cfg(u32 k)
{
    for (u32 i = 0; i < 11u; i++)
        *(volatile u8 *)(STOCK_CFG + PATCH[i].at) = PATCH[i].v[k];
}

/* 1 while the host was given the 4-channel configuration (a high-speed host, USB CUE): the IN path's units (usbfs.S), the
 * 4-channel buffer filled and sent (csrc/stocklink skl_usbout: frame i = main L, main R, the cue pair's L, R, 16 bytes) */
u32 usbcue4 D = 0;
u32 usbcue_out4[128] D = {0};

/* the table entry (40 bytes): setup, teardown, device descriptor, configuration, its length, 0, 0, strings, 9, HS flag.
 * Stock's entry 5 except the setup function and the configuration; the HS flag stays 1 (PFSC is never forced) */
u32 usbfs_entry[10] D = {(u32)usbfs_setup, 0x40004054u, 0x402FC50Bu, STOCK_CFG, 0x148u, 0u, 0u, 0x40287C08u, 9u, 1u};

#define REC_N 8
#define CHOSE_STOCK 0u                                  /* mode 5, entry = stock's */
#define CHOSE_FS    1u                                  /* mode 5, entry = ours */
#define CHOSE_NONE  2u                                  /* another mode (or an entry that is neither): untouched */

struct usbfs_record {
    u32 magic;                                          /* 'UFS1' */
    u32 setups;                                         /* SETUP packets seen */
    u32 chose_fs, chose_stock, chose_none;              /* which entry P chose (chose_none: never counted) */
    u32 portsc;                                         /* PORTSC at the last SETUP */
    u32 mode_chose;                                     /* mode << 8 | CHOSE_*, the last SETUP's */
    u32 entry;                                          /* 0x4058f2a4 after P */
    u32 swaps;                                          /* the entry pointer changed */
    u32 ring_portsc[REC_N];                             /* [0] +0x24 switches to mode 5, [1] +0x28 restores of the saved mode, [2] +0x2C the
                                                         * mode to go back to (0: none); the rest stay 0 */
    u32 ring_mode_chose[REC_N];                         /* ... and their mode << 8 | CHOSE_* (parallel arrays: the ColdFire has no x8 index) */
    /* stage 2 (the audio path, usbfs.S stubs; counted only while usbfs_on: full speed) */
    u32 in_pkts;                                        /* +0x64 IN packets queued (one a millisecond; usbfs_in_rate) */
    u32 in_frames;                                      /* +0x68 their frames */
    u32 in_min, in_max;                                 /* +0x6C, +0x70 the fewest and most frames a packet (in_min starts at 0xFFFFFFFF) */
    u32 in_odd;                                         /* +0x74 packets outside 47..49 frames */
    u32 in_primes;                                      /* +0x78 full-speed IN primes (usbfs_in_start) */
    u32 out_posts;                                      /* +0x7C OUT dTDs posted (usbfs_out_len) */
    u32 out_done;                                       /* +0x80 OUT packets taken by the reader (usbfs_out_rd, site R) */
    u32 out_bytes;                                      /* +0x84 their bytes */
    u32 out_odd;                                        /* +0x88 taken packets of 0, over 392 or not whole frames */
    u32 fb_posts;                                       /* +0x8C feedback packets posted (usbfs_fb_value) */
    u32 fb_last;                                        /* +0x90 the last feedback value (10.14 frames a ms) */
    u32 fb_odd;                                         /* +0x94 feedback values outside 46.5..49.5 */
};
struct usbfs_record usbfs_rec D = {0x55465331u, 0, 0, 0, 0, 0, 0, 0, 0, {0}, {0},
                                   0, 0, 0xFFFFFFFFu, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0};
_Static_assert(__builtin_offsetof(struct usbfs_record, in_pkts) == 0x64 && __builtin_offsetof(struct usbfs_record, in_primes) == 0x78 &&
               __builtin_offsetof(struct usbfs_record, out_posts) == 0x7C && __builtin_offsetof(struct usbfs_record, fb_odd) == 0x94,
               "usbfs.S addresses in_primes and out_posts by these offsets");
u32 usbfs_on D = 0;                                     /* 1 while the current entry is ours */

/* The automatic switch (2026-11-30, the User: "set it automatically upon detecting jank, and back to whatever it was when not"):
 * a full-speed host on the saved mode 6 (Overbridge) or 2 (MIDI only) gets mode 5 for this connection. Stock's own mode switch (0x40006c16,
 * only the USB mode menu calls it) tears the old mode down, stores the mode word and the entry, and re-attaches deferred; the saved
 * setting is the menu's own value and is never written here. usbfs_saved is the mode to go back to (0: nothing switched); it goes back
 * on unplug/suspend (usbfs.S usbfs_unplug_hook, after stock's teardown), on a high-speed SETUP, and is forgotten if the menu changes the mode. */
#define SELECT_MODE ((void (*)(u32))0x40006C16u)
u32 usbfs_saved D = 0;

/* USB CUE (2026-12-05, the User; docs/design/sampling/cue-usb.md section 11): USB CONFIG's fourth row. Mode 5 underneath,
 * saved as stock's setting 2 (USB AUDIO/MIDI) and WSET bit 12: stock 1.12, Multitone's pick 0 or an older build read plain
 * USB AUDIO/MIDI (stock's getter clamps to 0..2, but its power-on pick 0x400cf216 reads the byte raw: a 3 would boot USB
 * MIDI under a USB AUDIO/MIDI tick, so the byte never holds one). The bit alone, the byte not 2, means nothing. The
 * automatic switch puts the unit in USB CUE for the connection (usbfs_saved != 0, "USB CUE (AUTO)" in USB CONFIG) */
#define SETTING_GET ((u32 (*)(void))0x400BB798u)       /* stock's saved setting: 0 MIDI, 1 OVERBRIDGE, 2 AUDIO/MIDI */
#define SETTING_PUT ((void (*)(u32))0x400BB7BAu)
#define SET_USBCUE 0x1000u                              /* jump.c WSET bit 12 */
extern int set_flag(u32 bit);
extern void set_flag_put(u32 bit, int on);
u32 usbcue_hands D = 0;                                 /* (the checks) hook S: a row chosen by hand */

u32 usbcue_chosen(void)                                 /* USB CUE is the saved row */
{
    return set_flag(SET_USBCUE) && (SETTING_GET() & 0xFFu) == 2u;
}

u32 usbcue_on(void)                                     /* USB CUE now: chosen, or the automatic switch on */
{
    return MODE == 5u && (usbfs_saved != 0u || usbcue_chosen());
}

/* Hook M (usbfs.S usbfs_mode_hook): the USB mode has just left 6 (Overbridge). Elektron's host sync (a DAW's clock and transport,
 * 0x4013831c) is read, and its time-out counted (100 audio interrupts, 67 ms), only in mode 6: a host in charge at the switch
 * stayed in charge for good, so in its states 2 (stop) and 3 (start) stock's test 0x400256b8 refused PLAY, PAUSE and STOP, and
 * the tempo could not be set, until mode 6 came back. Here what stock's time-out does (0x40138346): the clock source's bit 2
 * cleared, with stock's event for the UI, and the state 0. The pattern plays on, as after the time-out. Also dropped, as nothing
 * takes them outside mode 6 and they would act on the next connection: the message kept for the next interrupt (0x4058f884),
 * the two phase markers and the count. No host sync: all of them are 0 already, nothing changes. The mode word is written before
 * this and both callers' levels (a task, the USB bottom half at 4) are below the audio interrupt's 5: no message comes between */
#define HS_KEPT    (*(volatile u32 *)0x4058F884u)
#define HS_LEFT    (*(volatile u32 *)0x4464167Cu)
#define HS_STATE   (*(volatile u32 *)0x446416A8u)       /* 0 none, 1 follow, 2 stop, 3 start */
#define HS_MARK_A  (*(volatile u32 *)0x446416ACu)
#define HS_MARK_B  (*(volatile u32 *)0x446416BCu)
#define CLOCK_BITS (*(volatile u32 *)0x402A1330u)       /* 1 internal, 2 MIDI clock, 4 the host */
#define CLOCK_POST ((u32 (*)(void))0x4013747Au)         /* the queue the UI's event goes to */
#define CLOCK_OFF  ((void (*)(u32, u32))0x4013740Eu)    /* (source, queue) */

void usbfs_ob_left(void)
{
    HS_KEPT = 0u;
    HS_MARK_A = 0u;
    HS_MARK_B = 0u;
    HS_LEFT = 0u;
    if (CLOCK_BITS & 4u)
        CLOCK_OFF(2u, CLOCK_POST());
    HS_STATE = 0u;
}

/* hook S (usbfs.S usbfs_hand_hook), the entry of stock's setter 0x400bb7ba, whose only callers are USB CONFIG's three rows'
 * YES and turn (0x40104dc2 / dd8 / df0) and our USB CUE row (usbcue_choose): a row chosen by hand wins, the automatic
 * switch is forgotten (the saved mode is the one chosen now) and USB CUE's bit cleared (usbcue_choose sets it after) */
#define DETACH ((void (*)(void))0x40006BACu)          /* stock's switch's two halves: the teardown (detach) ... */
#define ATTACH ((void (*)(void))0x40006BC6u)          /* ... and the deferred attach (0x40006c16 calls them around the mode word) */

/* (2026-12-05) USB AUDIO/MIDI and USB CUE are both mode 5, so stock's switch does nothing between them; a high-speed host
 * would keep the configuration it read (2 or 4 channels). The host is made to enumerate again, as stock's switch does for
 * a new mode: its teardown, then its deferred attach (the next SETUPs pick the configuration) */
void usbcue_again(void)
{
    DETACH();
    ATTACH();
}

void usbfs_hand(u32 setting)
{
    extern void ut_hand(void);
    usbcue_hands++;
    usbfs_saved = 0u;
    ut_hand();                                          /* (2026-12-17) USB MODE's temporary mode ends too (usbtmp.c) */
    if (set_flag(SET_USBCUE))
        set_flag_put(SET_USBCUE, 0);
    if (usbcue4 && setting == 2u)                         /* USB CUE's 4 channels -> USB AUDIO/MIDI's 2, mode 5 still */
        usbcue_again();
}

/* USB CONFIG's USB CUE row, YES: stock's setter (hook S runs), the bit, mode 5. Already USB CUE: nothing. From USB
 * AUDIO/MIDI with a high-speed host connected (PORTSC CCS, PSPD 10): a new enumeration, for the 4 channels */
void usbcue_choose(void)
{
    u32 was = MODE, sc = PORTSC;
    if (was == 5u && usbcue_chosen())
        return;
    SETTING_PUT(2u);
    set_flag_put(SET_USBCUE, 1);
    SELECT_MODE(5u);
    if (was == 5u && (sc & 1u) && ((sc >> 26) & 3u) == 2u)
        usbcue_again();
}

/* usbfs.S usbfs_speed_hook: once a SETUP packet, before its request is dispatched */
void usbfs_speed(void)
{
    extern u32 ut_mode;                                 /* (2026-12-17) USB MODE's temporary mode (usbtmp.c): never switched over */
    u32 sc = PORTSC, mode = MODE, cur = ENTRY, chose = CHOSE_NONE, c4 = 0u;
    u32 fs = ((sc >> 26) & 3u) == 0u && !ut_mode;
    if (usbfs_saved && mode != 5u)
        usbfs_saved = 0u;                               /* the menu chose a mode meanwhile: it wins */
    if (usbfs_saved && !fs) {                           /* a high-speed host while switched: back to the saved mode */
        u32 back = usbfs_saved;
        usbfs_saved = 0u;
        usbfs_on = 0u;
        usbfs_rec.ring_portsc[1]++;                     /* +0x28 restores of the saved mode */
        usbfs_rec.ring_portsc[2] = 0u;
        if (back == 5u)
            goto pick;                                  /* (a saved USB AUDIO/MIDI: the mode is 5 already, stock's entry
                                                         * and configuration below) */
        SELECT_MODE(back);
        usbfs_rec.setups++;
        usbfs_rec.mode_chose = mode << 8 | CHOSE_NONE;
        usbfs_rec.entry = ENTRY;
        return;
    }
    if (!usbfs_saved && fs && (mode == 6u || mode == 2u)) {     /* a full-speed host on Overbridge or MIDI only: USB CUE */
        usbfs_saved = mode;
        usbfs_on = 0u;
        usbfs_rec.ring_portsc[0]++;                     /* +0x24 switches to mode 5 */
        SELECT_MODE(5u);
        usbfs_rec.setups++;
        usbfs_rec.mode_chose = mode << 8 | CHOSE_NONE;
        usbfs_rec.entry = ENTRY;
        usbfs_rec.ring_portsc[2] = usbfs_saved;         /* +0x2C the mode to go back to (0: none) */
        return;
    }
    if (!usbfs_saved && fs && mode == 5u && !usbcue_chosen()) { /* (2026-12-05) on a saved USB AUDIO/MIDI: USB CUE too, the
                                                                 * mode already 5 (no new enumeration); the entry below */
        usbfs_saved = 5u;
        usbfs_rec.ring_portsc[0]++;
        usbfs_rec.ring_portsc[2] = usbfs_saved;
    }
pick:
    if (mode == 5u && (cur == STOCK_ENTRY5 || cur == (u32)usbfs_entry)) {
        c4 = !fs && usbcue_chosen();                    /* USB CUE at high speed: our entry (its setup: EP3 IN 112), 4 channels */
        u32 want = fs || c4 ? (u32)usbfs_entry : STOCK_ENTRY5;
        chose = fs ? CHOSE_FS : CHOSE_STOCK;
        ENTRY = want;
        patch_cfg(fs ? 1u : c4 ? 2u : 0u);
    }
    extern u32 xf_on, xf_entry[10];                     /* (2026-12-25) USB TRANSFER (usbxfer.c): mode 2 with our entry */
    if (mode == 2u && (cur == STOCK_ENTRY2 || cur == (u32)xf_entry))
        ENTRY = xf_on ? (u32)xf_entry : STOCK_ENTRY2;
    usbcue4 = c4;                                       /* written once (the audio interrupt reads it; never a 0 between two 1s) */
    usbfs_on = chose == CHOSE_FS;
    usbfs_rec.chose_fs += chose == CHOSE_FS;
    usbfs_rec.chose_stock += chose == CHOSE_STOCK;
    usbfs_rec.setups++;
    usbfs_rec.portsc = sc;
    usbfs_rec.mode_chose = mode << 8 | chose;
    usbfs_rec.entry = ENTRY;
}

/* usbfs.S usbfs_unplug_hook: the host went away (suspend / disconnect), stock's teardown has run: the saved mode again */
void usbfs_unplug(void)
{
    u32 back = usbfs_saved;
    usbcue4 = 0u;
    if (back && MODE == 5u) {
        usbfs_saved = 0u;
        usbfs_on = 0u;
        usbfs_rec.ring_portsc[1]++;
        usbfs_rec.ring_portsc[2] = 0u;
        SELECT_MODE(back);
    } else
        usbfs_saved = 0u;
    extern void ut_unplug(void);
    ut_unplug();                                        /* (2026-12-17) USB MODE's temporary mode ends with the host (usbtmp.c) */
}

/* usbfs.S usbfs_notew, with the C scratch registers saved: what the audio path did, in the record. KIND 0: an IN packet of V frames was queued;
 * 1: a feedback packet with the 10.14 value V was posted; 2: the reader took an OUT packet of V bytes (2026-12-12: back, as before 2026-12-05) */
void usbfs_note(u32 kind, u32 v)
{
    if (kind == 0u) {
        usbfs_rec.in_pkts++;
        usbfs_rec.in_frames += v;
        if (v < usbfs_rec.in_min)
            usbfs_rec.in_min = v;
        if (v > usbfs_rec.in_max)
            usbfs_rec.in_max = v;
        if (v < 47u || v > 49u)
            usbfs_rec.in_odd++;
    } else if (kind == 1u) {
        usbfs_rec.fb_posts++;
        usbfs_rec.fb_last = v;
        if (v < 0xBA000u || v > 0xC6000u)               /* 46.5 .. 49.5 frames a ms */
            usbfs_rec.fb_odd++;
    } else {
        usbfs_rec.out_done++;
        usbfs_rec.out_bytes += v;
        if (v == 0u || v > 392u || (v & 7u))
            usbfs_rec.out_odd++;
    }
}
