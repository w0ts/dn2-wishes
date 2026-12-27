/* Live control's shared words (live.c, rt.c; docs/design/live-control/live-control.md) */
#ifndef LIVECTL_LIVE_H
#define LIVECTL_LIVE_H
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))
#define NOJT __attribute__((optimize("no-jump-tables")))

#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* audio frames, 1,500 a second */
#define SEQ_PLAYING (*(volatile u32 *)0x42C5B918u)          /* 1 running (0 or 2 when not) */
#define SEQ_STARTED (*(volatile u32 *)0x42C5B994u)          /* 1 started (set before 0x42c5b918 by the start 0x400d806a) */
#define SEQ_RUNNING() ((SEQ_STARTED | SEQ_PLAYING) == 1u)

/* LIVE ON {1, what}: bit 0 the note push (jank with a Launchpad), bit 1 the host's role "jank is the audio DAC, no
 * Launchpad" (protocol 15), bit 2 the step push (protocol 16: 79 STEP PUSH, each track's playhead as it moves), bit 3 the
 * host's DAC follows the cue's VOL (protocol 17, 2026-12-11, the User: "we have on the cue screen on the dn2 a cue volume,
 * why not send that to set the dac volume ??"): VOL is then left out of the USB gains here (cue.c cue_frame) and the host
 * sets its DAC from LIVE STATUS byte 129; bit 4 the host is the User's own app (protocol 18, 2026-12-17, the User: "No
 * popup for the app"): usbnote.c shows no note for live control while it is set, neither on nor off, whatever other bits
 * come with it; everything else as any live control (the writes need live control on, the lease); bit 5 the cue pair on
 * Overbridge (protocol 21, 2026-12-20, the User, for the Fades DJ app: "only when the host asks"): while it is held, in
 * Overbridge mode, channels 40 / 41 (the INPUT pair) carry the cued track raw, or zeros with no cue (csrc/obfast obf_cue);
 * without it (clear, the lease lapsed, live control off) they are stock's input bytes; bit 6 the host draws the JANK
 * menu (protocol 23, 2026-12-22, the User: the JANK row "only when a real jank or optimist (emulating jank) is
 * connected"): SETTINGS shows its JANK row only while live control is on with it (jank.c jk_row); the User's jank and
 * Optimist set it, Fades and the Wishes app never do */
#define LC_NOTES  0x01u
#define LC_DAC    0x02u
#define LC_STEPS  0x04u
#define LC_DACVOL 0x08u
#define LC_APP    0x10u
#define LC_OBCUE  0x20u
#define LC_MENU   0x40u

#define LC_RING 128u                                        /* the notes ready to go: a power of two */
#define LC_PER_MSG 16u
#define CHORD_MAX 8
#define CMD_PUSH 47u
#define CMD_STEP_PUSH 79u                                   /* protocol 16: a push only (never a request) */
#define ST_OK 0

/* event flags (the push's sixth byte) */
#define EV_MIDI 0x01u                                       /* a MIDI track */
#define EV_START 0x02u                                      /* from 0x400d907a (PLAY's first step, a preview), not the tick */
#define EV_CHORD 0x04u                                      /* not the step's first note */
#define EV_DEFAULT 0x08u                                    /* the trig has no note entry: the track's NOTE/VEL/LEN */

struct lc_ev { u8 trk, step, note, vel, len, flags; };

extern volatile u8 lc_on;
extern volatile u32 lc_made, lc_sent, lc_lost, lc_msgs, lc_waits, lc_dropped;

u32 lc_irq_off(void);
void lc_irq_on(u32 sr);
u32 lc_collect(u32 rec, const u32 *a, u32 src, struct lc_ev *out);
u32 lc_play_step(const u8 *pat, u32 trk, u32 step);
u32 lc_push_tx(u8 *tx, u8 *body, u32 n);
int lc_usb_up(void);
u32 lc_pend_take(struct lc_ev *out, u32 cap, u8 *steps, u16 *mask);

/* rt.c: the notes and the playhead on stock's MIDI-out schedule */
void lc_rt_drop(void);
void lc_rt_kick(void);
void lc_rt_stale(void);
#endif
