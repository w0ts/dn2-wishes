/* GROOVE (2.2.0, docs/design/modulation/groove.md; dnfw.groove is the same arithmetic on the host): a weight a step in
 * place of swing. A re-implementation from Overtone 2.3's README description; none of its code or values.
 *
 *   rt.c    (resident: the sequencer tick runs it) gr_offset, the live table gr_cur
 *   hooks.S gr_tick: the tick ISR at 0x400da0e0, after a track's step is built and its micro timing scaled
 *   page.c  (the UI task) gr_poll: the playing pattern's field laid out for the tick; the GROOVE page */
#ifndef GROOVE_H
#define GROOVE_H

typedef unsigned int u32;
typedef int s32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef signed char s8;

#define GR_TAG 0x0201u                      /* a pattern's field (kits' fields are 0x01xx) */
#define GR_VERSION 1u
#define GR_FIELD 20u                        /* version, LEN, DRIFT, PRESET, 16 weights */
#define GR_STEPS 16u
#define GR_W_MIN 1u
#define GR_W_MAX 96u
#define GR_W_STRAIGHT 24u
#define GR_DRIFT_MAX 127u
#define GR_CUSTOM 255u
#define GR_TICK_TIME 900000                 /* the tick ISR's time a tick (0x400d9a18) */
#define GR_D __attribute__((section(".data")))   /* code data: set at every load (as wish.h D_) */

/* the sequencer (stock 1.12, measured in the emulator: scratch probe, docs/design/modulation/groove.md) */
#define SEQ_GLOBAL (*(volatile u32 *)0x42C5B9D0u)    /* master steps since PLAY */
#define SEQ_GSUB   (*(volatile u32 *)0x42C5B9D4u)    /* ... and ticks into the step */
#define SEQ_MSCALE (*(volatile s8 *)0x42C5B9D8u)     /* the master's scale (1x in per-track mode) */
#define SEQ_TPS    ((const volatile s32 *)0x401F6F18u)   /* ticks a step by scale: 3 4 6 8 12 24 48 */
#define SEQ_PLAYPAT (*(volatile u32 *)0x42C5B9A0u)   /* the playing pattern (live) */
#define PAT0 0x4121998Cu
#define PAT_BYTES 122478u
#define PATS 128u

/* the tick's table: laid out by the UI pass, read by the tick; gr_cur names a whole one (one long written) */
struct gr_tab {
    u32 pat;                                /* the live pattern it is of: another one playing, stock's swing */
    u16 len, wsum;                          /* LEN 1..16, the weights' sum */
    u16 cum[GR_STEPS];                      /* W[0] + .. + W[j-1] */
    u8 w[GR_STEPS];
    u8 drift, pad[3];
};

extern struct gr_tab *volatile gr_cur;      /* 0: GROOVE off (stock's swing) */
s32 gr_offset(s32 d4, s32 micro, s32 swing);
extern struct gr_tab gr_tabs[2];
void gr_poll(void *screen);
int gr_key(const u8 *it);
int gr_visible(void);
void gr_draw(void *canvas);
s32 gr_nudge(u32 cycle, u32 j, u32 tps, u32 drift);

#endif
