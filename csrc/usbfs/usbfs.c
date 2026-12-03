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
 * The record (usbfs_rec) is always on, in the C chunk's RAM, so the debug monitor's PEEK reads what the unit saw: the answer to
 * "what does PORTSC say at the first SETUP, and which entry did P choose" (the study's one unmeasured question). */
typedef unsigned int u32;
typedef unsigned char u8;
typedef unsigned short u16;

#define D __attribute__((section(".data")))

#define MODE   (*(volatile u32 *)0x4058F2A8u)           /* stock's USB mode word (getter 0x40006c4a): 5 AUDIO/MIDI, 6 Overbridge */
#define ENTRY  (*(volatile u32 *)0x4058F2A4u)           /* the current mode's table entry */
#define PORTSC (*(volatile u32 *)0xFC0B0184u)           /* the controller's port status: bits 27:26 PSPD (00 full, 01 low, 10 high) */
#define STOCK_ENTRY5 (0x40287AF0u + 5u * 40u)

extern void usbfs_setup(void);                          /* usbfs.S: stock's 0x400040a6 with the full-speed constants */

/* The full-speed configuration is stock's own configuration table (0x402fc3c3, 0x148 bytes, in RAM) with these nine bytes changed while the host is
 * full speed and put back for a high-speed one (the image has no room for a second copy: docs/design/system/usb-fs-audio.md section 14). Offsets
 * in the configuration: iso OUT 0x03's and iso IN 0x83's wMaxPacketSize 56 -> 392, the feedback endpoint's 4 -> 3, the MIDI bulk endpoints' 512 -> 64.
 * (wTotalLength is stock's own: its code writes it at 0x40006800.) */
#define STOCK_CFG 0x402FC3C3u
struct patch { u16 at; u8 fs, hs; };
static const struct patch PATCH[9] = {
    {0x0A3, 0x88, 0x38}, {0x0A4, 0x01, 0x00}, {0x0B2, 0x03, 0x04}, {0x0E1, 0x88, 0x38}, {0x0E2, 0x01, 0x00},
    {0x130, 0x40, 0x00}, {0x131, 0x00, 0x02}, {0x13E, 0x40, 0x00}, {0x13F, 0x00, 0x02},
};

static void patch_cfg(int fs)
{
    for (u32 i = 0; i < 9u; i++)
        *(volatile u8 *)(STOCK_CFG + PATCH[i].at) = fs ? PATCH[i].fs : PATCH[i].hs;
}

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
    u32 chose_fs, chose_stock, chose_none;
    u32 portsc;                                         /* PORTSC at the last SETUP */
    u32 mode_chose;                                     /* mode << 8 | CHOSE_*, the last SETUP's */
    u32 entry;                                          /* 0x4058f2a4 after P */
    u32 swaps;                                          /* the entry pointer changed */
    u32 ring_portsc[REC_N];                             /* unused since the image has no room (stay 0): portsc / mode_chose above hold the last SETUP */
    u32 ring_mode_chose[REC_N];                         /* ... and their mode << 8 | CHOSE_* (parallel arrays: the ColdFire has no x8 index) */
    /* stage 2 (the audio path, usbfs.S stubs; counted only while usbfs_on) */
    u32 in_pkts;                                        /* +0x64 IN packets queued (one a millisecond: 1,000 a second; usbfs.S usbfs_in_rate counts it, while usbfs_on) */
    u32 in_frames;                                      /* +0x68 unused, stays 0 */
    u32 in_min, in_max;                                 /* +0x6C, +0x70 unused (in_min starts at 0xFFFFFFFF), stay */
    u32 in_odd;                                         /* +0x74 unused, stays 0 */
    u32 in_primes;                                      /* +0x78 unused since the build uses stock's IN prime (11 silent packets of 6 frames); stays 0 */
    u32 out_posts;                                      /* +0x7C unused (no room for the OUT counters): stays 0 */
    u32 out_done;                                       /* +0x80 unused, stays 0 */
    u32 out_bytes;                                      /* +0x84 unused, stays 0 */
    u32 out_odd;                                        /* +0x88 unused, stays 0 */
    u32 fb_posts;                                       /* +0x8C unused, stays 0 */
    u32 fb_last;                                        /* +0x90 unused, stays 0 */
    u32 fb_odd;                                         /* +0x94 unused (fb_last shows it); stays 0 */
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

/* usbfs.S usbfs_speed_hook: once a SETUP packet, before its request is dispatched */
void usbfs_speed(void)
{
    u32 sc = PORTSC, mode = MODE, cur = ENTRY, chose = CHOSE_NONE;
    u32 fs = ((sc >> 26) & 3u) == 0u;
    if (usbfs_saved && mode != 5u)
        usbfs_saved = 0u;                               /* the menu chose a mode meanwhile: it wins */
    if (usbfs_saved && !fs) {                           /* a high-speed host while switched: back to the saved mode */
        u32 back = usbfs_saved;
        usbfs_saved = 0u;
        usbfs_on = 0u;
        usbfs_rec.ring_portsc[1]++;                     /* +0x28 restores of the saved mode */
        usbfs_rec.ring_portsc[2] = 0u;
        SELECT_MODE(back);
        usbfs_rec.setups++;
        usbfs_rec.mode_chose = mode << 8 | CHOSE_NONE;
        usbfs_rec.entry = ENTRY;
        return;
    }
    if (!usbfs_saved && fs && (mode == 6u || mode == 2u)) {     /* a full-speed host on Overbridge or MIDI only: audio + MIDI */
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
    if (mode == 5u && (cur == STOCK_ENTRY5 || cur == (u32)usbfs_entry)) {
        u32 want = ((sc >> 26) & 3u) == 0u ? (u32)usbfs_entry : STOCK_ENTRY5;
        chose = want == STOCK_ENTRY5 ? CHOSE_STOCK : CHOSE_FS;
        ENTRY = want;
        patch_cfg(want == (u32)usbfs_entry);
    }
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
    if (back && MODE == 5u) {
        usbfs_saved = 0u;
        usbfs_on = 0u;
        usbfs_rec.ring_portsc[1]++;
        usbfs_rec.ring_portsc[2] = 0u;
        SELECT_MODE(back);
    } else
        usbfs_saved = 0u;
}

/* usbfs.S usbfs_notew, with the C scratch registers saved: what the audio path did, in the record. KIND 0: an IN packet of V frames was queued;
 * 1: a feedback packet with the 10.14 value V was posted; 2: the reader took an OUT packet of V bytes */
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
