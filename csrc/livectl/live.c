/* Live control (2026-11-23, docs/design/live-control/live-control.md): a USB host (the User's jank, driving a Launchpad X) follows
 * the sequencer and reads the mixer and step pages. Stage 1: read-only. Nothing here writes the pattern, the
 * kit, a setting or the screen.
 *
 *   lc_note   from 0x400d907a (hooks.S lc_start): each track's start record's notes and step, kept until PLAY plays
 *             them. The tick's notes and the playhead are rt.c's (2026-12-03, protocol 16): they leave with stock's
 *             MIDI out, in the MIDI-out task's pass, never from the UI pass.
 *   lc_poll   once a UI pass (page.c wr_poll, the UI task): the requests' polls, the lease, one stage-9 push; rt.c's
 *             notes only when they missed their pass (a message of ours in stock's sender) or waited 100 ms.
 *   lc_rx     the requests 44 LIVE, 45 MIXER, 46 STEPS, from link.c smp_rx (the MIDI input task), as the
 *             test channel's (same framing, docs/guides/tools/remote-ui-protocol.md); 48, 49 stage 2 (edit.c); 50..52 stage 4
 *             (info.c, read-only); 53 PLAY, 54 MESSAGE stage 5 (play.c, msg.c); 55 SCALE SET, 56 MIXER SET, 57 MUTE
 *             SET stage 6 (set.c); 58 RECORD stage 7 (rec.c); 59 CHAIN, 60 PATTERN, 61 TRANSPORT stage 8 (seq.c);
 *             62 JANK PAGE, 64 JANK OPEN (jank.c), 65 LINK MODE (linkmode.c) stage 9.
 *   lc_push   one push message of any kind (47 notes; stage 9: 63 JANK KEY, 64 JANK OPEN, 66 LINK REQUEST): one push
 *             seq for all of them (lc_push_tx: also rt.c's 47 and 79 from the MIDI-out task), one stage-9 push a UI pass.
 *
 * The push is off at power-on. It is on only while REMOTE CONTROL (USB CONFIG) is ON and the host keeps it
 * on: LIVE ON starts it, and any live request (44..46) within LC_LEASE frames keeps it; LIVE OFF, REMOTE
 * CONTROL OFF or LC_LEASE frames of silence stop it. So a unit with no host sends nothing, as stock. */
#include "live.h"

#define SYSEX_SEND ((int (*)(const u8 *, u32, void *, u32))0x401236D2u)   /* (buf, len, abort*, port) */
#define PORT_USB 2u
/* stock's USB MIDI sender 0x40004734 (OS 1.12, read from the code): it drops a message unless 0x4058f220 == 1
 * and 0xfc0b01c4 != 0; SYSEX_SEND sends nothing while 0x446488d0 == 0. Its ring holds 0x4058f224 bytes queued
 * (4-byte USB packets, 3 SysEx bytes each), at most 4,091: it SPINS while a packet would pass that, and, for a
 * message over 47 bytes with its write offset 0x4058f228 past 4,031, until the queue is under (offset - 63) */
#define USB_STATE (*(volatile u32 *)0x4058F220u)
#define USB_HW (*(volatile u32 *)0xFC0B01C4u)
#define SX_ON (*(volatile u32 *)0x446488D0u)
#define USB_QUEUED (*(volatile int *)0x4058F224u)
#define USB_WOFF (*(volatile int *)0x4058F228u)
#define USB_RING_MAX 4091
#define USB_HEADROOM 1024                                   /* left free for stock's own senders */

/* the sequencer (OS 1.12, read from the code; docs/design/live-control/live-control.md "Hook points") */
#define SEQ_PATTERN (*(u8 *volatile *)0x42C5B9A0u)          /* the playing pattern */
/* stage 6: "the sequencer plays" (live.h SEQ_RUNNING) is stock's own test 0x400d86c0, (0x42c5b994 | 0x42c5b918) == 1,
 * what its UI asks (0x40055dec, 0x4001fd52) [R]; [M] 1 after PLAY and after a MIDI START or CONTINUE, 0 after STOP, 2
 * after a MIDI STOP */
#define SEQ_STEP ((volatile u8 *)0x42C5B964u)               /* each track's step, as the tick hands it to the builders */
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)              /* the active track, 0..15 */
#define KIT_POINTER (*(u8 *volatile *)0x800052A0u)          /* the playing kit (the ISR's copy) */
#define MUTE_MASK (*(volatile u32 *)0x80005218u)
#define SOLO_MASK (*(volatile u32 *)0x8000521Cu)
#define TRK_STRIDE 1701u
#define P_NOTE_POOL 0x6A50u                                 /* 6-byte note entries */
#define P_FIRST 0x12A50u                                    /* s16 [16][128]: a step's first entry, -1 none */
#define P_NEXT 0x13A50u                                     /* s16 [8192]: the chord's next entry, -1 end */
#define P_LEN 0x1DD54u                                      /* s16 the pattern's length */
#define P_MODE 0x1DD59u                                     /* 1: each track its own length */
#define P_INDEX 0x1DE6Au                                    /* u32 the pattern's own index 0..127 */
#define T_PLAYN 0x5A4u                                      /* the played pages' list: its count (u8, 0 = all pages) ... */
#define T_PLAYL 0x5A5u                                      /* ... and the steps, u16 each, big-endian [M] */
#define T_LEN 0x48Cu                                        /* s16 a track's length (per-track mode) */
#define T_VEL 0x480u
#define T_LENGTH 0x481u
#define T_NOTE 0x485u
#define KIT_MIDI_MASK 0x5CDAu                               /* u16: bit t, track t is a MIDI track */
#define SOUND_BASE 52u
#define SOUND_STRIDE 1163u
#define SLOT(s) (0x14u + 2u * (s))                          /* a sound's parameter slot, u16, 0..127 in the high byte */
#define KIT_LEVEL(t) (0x14u + 2u * (t))                     /* stage 4: track t's LEVEL, u16 in the kit, 0..127 in the high
                                                               byte ([R] 0x40032a2e, [M] the LEVEL encoder's writes) */
#define POOL_N 8192

/* records the builders return (read from the code): the voice builder 0x400d87b8's own (+32 the step's first
 * note entry, +38/+39/+40 note, velocity, length when it has none); the MIDI builder 0x400d8cbe's node, whose
 * MIDI record is at +24 (that record's +24 first entry, +38.. the same) */
#define VREC_FIRST 32u
#define VREC_DEF 38u
#define MNODE_REC 24u
#define MREC_FIRST 24u
#define MREC_DEF 38u

#define LC_LEASE (1500u * 10u)                              /* frames: 10 s */
#define LC_PROTO 24u                                        /* 2: stage 2 (ERASE, STEP, TRACK; edit.c); 3: stage 4 (MIXER's
                                                               LEVEL, SCALE, PATTERNS, SONG; info.c); 4: stage 5 (PLAY, play.c;
                                                               MESSAGE, msg.c; TRACK read, edit.c); 5: stage 6 (SCALE SET,
                                                               MIXER SET, MUTE SET, set.c; SCALE's root and key mode; STEPS'
                                                               playing byte from stock's own test); 6: stage 7 (RECORD, rec.c;
                                                               LIVE STATUS's record byte); 7: stage 8 (CHAIN,
                                                               PATTERN, TRANSPORT, seq.c; LIVE STATUS's sequencer part); 8:
                                                               stage 9 (JANK MENU, jank.c; LINK MODE, linkmode.c; LIVE
                                                               STATUS's JANK and LINK parts, 116 bytes); 9: PAGES (set.c): STEPS'
                                                               trailing mask byte (105 bytes), LIVE STATUS's last byte (117); 10: LOOP, LENGTH (set.c): STEPS'
                                                               loop start and length (107 bytes), LIVE STATUS's (119); 11: change signals (chg.c): LIVE STATUS's 5 more bytes (124); 12: the mixer counter (byte 124, 125 bytes); 13: PRESET (72, preset.c), no new bytes;
                                                               14: CUE SET 76 (csrc/cue): LIVE STATUS's cue part (125..130, 131 bytes);
                                                               15: LIVE ON's role bit 1 (LC_DAC: jank is the audio DAC, no
                                                               Launchpad), LIVE STATUS byte 1 may say 2 or 3 (no new bytes);
                                                               16: the notes and the playhead in real time (rt.c): LIVE ON's
                                                               bit 2 (LC_STEPS) adds 79 STEP PUSH; 47 keeps its format and now
                                                               leaves with stock's MIDI out; LIVE STATUS's ring size 128 (no
                                                               new bytes); 17: LIVE ON's bit 3 (LC_DACVOL: the host's DAC
                                                               follows the cue's VOL, cue.c leaves VOL out; no new bytes); 18:
                                                               LIVE ON's bit 4 (LC_APP: the User's own app, no usbnote popup
                                                               for live control; LIVE STATUS byte 1 says it; no new bytes); 19: 90 WISHES EDIT and its 91 push
                                                               (wedit.c; no new bytes); 20: a machine type may
                                                               be 64..95, a lamp's machine on its runtime slot (LAMPS STATUS
                                                               op 4 names it, csrc/sampler/lamps.c; no new bytes); 21:
                                                               LIVE ON's bit 5 (LC_OBCUE: the cue pair on Overbridge's
                                                               40 / 41, csrc/obfast obf_cue; no new bytes); 22: 94 TRACK FILL
                                                               (tfill.c, per-track fill; no new bytes); 23: LIVE ON's bit 6
                                                               (LC_MENU: the host draws the JANK menu; SETTINGS shows the
                                                               JANK row only while it is held, jank.c; no new bytes); 24: 57 MUTE
                                                               SET's solo removed (which 1: status 2; set.c), LIVE STATUS
                                                               still reports the solo mask (no new bytes) */
#define ST_ARGS 2
#define ST_OFF 7

extern u8 set_remote;                                       /* jump.c: REMOTE CONTROL ON (1) or OFF (0) */
/* stage 2 (edit.c) */
extern void lc_edit_poll(void);
extern void lc_edit_off(void);
extern u32 lc_edit_status(u8 *rp, u32 r);
extern void lc_erase_set(const u8 *rq, u32 n, u8 *st);
extern u32 lc_edit_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
/* stage 4 (info.c) */
extern u32 lc_info_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
/* stage 5 (play.c, msg.c) */
extern void lc_play_poll(void);
extern u32 lc_play_status(u8 *rp, u32 r);
extern u32 lc_play_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
extern u32 lc_msg_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
/* stage 6 (set.c) */
extern void lc_set_poll(void);
extern u32 lc_set_status(u8 *rp, u32 r);
extern u32 lc_set_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
extern u32 lc_loop_put(u8 *rp, u32 r);                     /* the played-page mask (0 = all) of the UI pattern when it plays, the loop's start, length */
/* stage 7 (rec.c) */
extern void lc_rec_poll(void);
extern u32 lc_rec_status(u8 *rp, u32 r);
extern u32 lc_rec_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
/* stage 8 (seq.c) */
extern void lc_seq_poll(void);
/* stage 13 (preset.c) */
extern void lc_preset_poll(void);
extern u32 lc_preset_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
/* stage 12 (chg.c) */
extern void lc_chg_poll(void);
extern u32 lc_chg_status(u8 *rp, u32 r);
extern u32 lc_seq_status(u8 *rp, u32 r);
extern u32 lc_seq_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
/* stage 9 (jank.c, linkmode.c) */
extern int jk_push(void);
extern void jk_off(void);
extern u32 jk_status(u8 *rp, u32 r);
extern u32 jk_page_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
extern u32 jk_open_rx(u8 *rp, u32 r, u8 *st);
extern void lk_poll(void);
extern int lk_push(void);
extern u32 lk_status(u8 *rp, u32 r);
extern u32 lk_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);

static struct lc_ev pend[16][CHORD_MAX] D;                  /* each track's start record's notes (lc_note src 1) */
static u8 pend_n[16] D;
static u8 pend_step[16] D;                                  /* ... and its step (the playhead PLAY starts at) */
static u16 pend_smask D = 0;
volatile u8 lc_pend D = 0;
/* 2026-12-02 (docs/design/sampling/cue-usb.md section 8): LIVE ON {1, what}: bit 0 the note push (jank with a Launchpad), bit 1
 * the host's declared role "jank is the audio DAC, no Launchpad" (protocol 15); bit 2 the step push (16); bit 3 the host's
 * DAC follows the cue's VOL (17, cue.c leaves VOL out of the USB gains while it is set); bit 4 the User's own app (18:
 * usbnote.c shows no note for it, on or off). Live control is on while lc_on != 0: the
 * requests, the lease, the JANK page, the pushes of keys and link requests; the note push only with bit 0. A host that sends
 * neither bit (jank alone before protocol 15) turns live control off, as before */
volatile u8 lc_on D = 0;                                    /* LC_NOTES | LC_DAC | LC_STEPS | LC_DACVOL | LC_APP | LC_OBCUE | LC_MENU, 0 off */
volatile u32 lc_at D = 0;                                   /* FRAMES at the last live request */
/* counters (LIVE STATUS) */
volatile u32 lc_made D = 0, lc_sent D = 0, lc_lost D = 0, lc_msgs D = 0, lc_waits D = 0, lc_dropped D = 0;
static u16 lc_seq D = 0;
static u8 lc_tx[160] D;

u32 lc_irq_off(void)
{
    u32 sr;
    __asm__ volatile("move.w %%sr,%0\n\tmove.w #0x2700,%%sr" : "=d"(sr) : : "cc", "memory");
    return sr;
}

void lc_irq_on(u32 sr)
{
    __asm__ volatile("move.w %0,%%sr" : : "d"(sr) : "cc", "memory");
}

static int s8v(u8 b)
{
    return (int)(signed char)b;
}

static int s16at(const u8 *p)
{
    return (int)(short)((u16)p[0] << 8 | p[1]);
}

/* one note, from a pattern entry IDX (or the track's defaults when IDX < 0 and DEF is 0: DEF the record's) */
static void put_note(const u8 *pat, u32 trk, int idx, const u8 *def, struct lc_ev *e)
{
    const u8 *tb = pat + TRK_STRIDE * trk;
    int note, vel, len;
    if (idx >= 0) {
        const u8 *n = pat + P_NOTE_POOL + 6u * (u32)idx;
        note = s8v(n[2]);
        vel = s8v(n[3]);
        len = s8v(n[4]);
    } else {
        note = def ? s8v(def[0]) : s8v(tb[T_NOTE]);
        vel = def ? s8v(def[1]) : -1;
        len = def ? s8v(def[2]) : -1;
        e->flags |= EV_DEFAULT;
    }
    if (vel < 0)
        vel = s8v(tb[T_VEL]);
    if (len < 0)
        len = s8v(tb[T_LENGTH]);
    e->note = (u8)note;
    e->vel = (u8)vel;
    e->len = (u8)len;
}

/* the notes of builder record REC for track TRK (step, kit, pattern from A) into OUT -> how many */
u32 lc_collect(u32 rec, const u32 *a, u32 src, struct lc_ev *out)
{
    u32 trk = a[0], step = a[3], n = 0;
    const u8 *pat = (const u8 *)a[1], *kit = (const u8 *)a[2];
    int midi = (s16at(kit + KIT_MIDI_MASK) >> trk) & 1;
    const u8 *r = (const u8 *)rec;
    if (midi)
        r = *(const u8 *const *)(r + MNODE_REC);
    if (!r)
        return 0;
    int idx = *(const int *)(r + (midi ? MREC_FIRST : VREC_FIRST));
    const u8 *def = r + (midi ? MREC_DEF : VREC_DEF);
    while (n < CHORD_MAX) {
        struct lc_ev *e = &out[n];
        e->trk = (u8)trk;
        e->step = (u8)step;
        e->flags = (u8)((midi ? EV_MIDI : 0u) | (src ? EV_START : 0u) | (n ? EV_CHORD : 0u));
        put_note(pat, trk, idx, idx < 0 ? def : 0, e);
        n++;
        if (idx < 0 || idx >= POOL_N)
            break;
        idx = s16at(pat + P_NEXT + 2u * (u32)idx);
        if (idx < 0 || idx >= POOL_N)
            break;
    }
    return n;
}

/* the step track TRK plays at its position STEP: the played pages' list when it has one (the builders play
 * list[step mod N]), as STEPS reports it */
u32 lc_play_step(const u8 *pat, u32 trk, u32 step)
{
    const u8 *tb = pat + TRK_STRIDE * trk;
    if (tb[T_PLAYN] != 0u) {
        u32 i = 2u * (step % tb[T_PLAYN]);
        step = (u32)tb[T_PLAYL + i] << 8 | tb[T_PLAYL + i + 1u];
    }
    return step;
}

/* (masked; rt.c, the audio ISR) the start records' notes (with NOTES; else only cleared), and with STEPS their steps,
 * ready with TAG -> how many */
u32 lc_pend_flush(u32 tag, u32 notes, u32 steps)
{
    extern void lc_rt_put(const struct lc_ev *e, u32 n, u32 tag);
    extern void lc_rt_step(u32 trk, u32 step, u32 tag);
    u32 n = 0;
    for (u32 t = 0; t < 16; t++) {
        if (notes) {
            lc_rt_put(pend[t], pend_n[t], tag);
            n += pend_n[t];
        }
        pend_n[t] = 0;
        if (steps && ((pend_smask >> t) & 1u)) {
            lc_rt_step(t, pend_step[t], tag);
            n++;
        }
    }
    pend_smask = 0;
    lc_pend = 0;
    return n;
}

/* 0x400d907a made a record (hooks.S lc_start): REC its builder's result (0: nothing to play), A its arguments (track,
 * pattern, kit, step, ...): each track's start record, built ahead: at STOP for the next PLAY, at a pattern's switch,
 * a preview (measured: PLAY plays the one STOP built, the tick's first call is the next step). Its notes and step are
 * kept per track whatever the push (REC 0 clears that track's notes) and go out when the sequencer plays them
 * (rt.c lc_rt_isr). The tick's own records go through rt.c lc_built. Masked: written from the ISR and from tasks. */
NOJT void lc_note(u32 rec, const u32 *a, u32 src)
{
    u32 trk = a[0];
    if (!src || trk > 15u || !a[1] || !a[2])
        return;
    struct lc_ev ev[CHORD_MAX];
    u32 n = rec ? lc_collect(rec, a, src, ev) : 0;
    u32 step = lc_play_step((const u8 *)a[1], trk, a[3]);
    u32 sr = lc_irq_off();
    for (u32 k = 0; k < n; k++)
        pend[trk][k] = ev[k];
    pend_n[trk] = (u8)n;
    pend_step[trk] = (u8)step;
    pend_smask |= (u16)(1u << trk);
    if (n)
        lc_pend = 1;
    lc_irq_on(sr);
}

static u32 pack7(const u8 *src, u32 n, u8 *dst)
{
    u32 out = 0;
    while (n) {
        u8 *head = dst + out++;
        u8 top = 0;
        for (u32 k = 0; k < 7 && n; k++, n--) {
            u8 b = *src++;
            if (b & 0x80)
                top |= (u8)(0x40 >> k);
            dst[out++] = b & 0x7F;
        }
        *head = top;
    }
    return out;
}

int lc_usb_up(void)
{
    return USB_STATE == 1u && USB_HW != 0u && SX_ON != 0u;
}

/* 2026-12-01 (jank on the batch build: LIVE STATUS push 0 / lease 0 about a third of the time, requests status 4,
 * JANK NOT CONNECTED; measured, scripts/emu_usb_stall.py part lease): stock's watchdog 0x400042ba sets 0x4058f220 = 0
 * whenever the host has not read IN for 50 ms with a reply or push pending, and back to 1 as soon as it polls again
 * (docs/research/coldfire/usb-stall.md). A full-speed host that is busy for 50 ms trips it; that alone ended live
 * control. Now: ENDPTCTRL1 0 (a bus reset, not configured) or SysEx off end it at once, as before; a state 0 with the
 * endpoint still configured only holds the pushes, and ends live control once it has lasted LC_USB_GRACE */
#define LC_USB_GRACE 1500u                                  /* frames: 1 s */
static u32 lc_down_at D = 0;                                /* FRAMES | 1 when USB was first seen down, 0 up */

static int usb_gone(void)
{
    if (lc_usb_up()) {
        lc_down_at = 0;
        return 0;
    }
    if (USB_HW == 0u || SX_ON == 0u)
        return 1;
    if (!lc_down_at)
        lc_down_at = FRAMES | 1u;
    return (int)(FRAMES - lc_down_at) > (int)LC_USB_GRACE;    /* signed: the stamp's | 1 may be a frame ahead */
}

/* stock's sender would not spin on a message of LEN SysEx bytes now (with room left for stock's own) */
static int usb_room(u32 len)
{
    int need = (int)((len + 2u) / 3u) * 4, q = USB_QUEUED, w = USB_WOFF;
    if (q < 0 || q + need > USB_RING_MAX - USB_HEADROOM)
        return 0;
    if (len > 47u && w > 4031 && q >= w - 63)
        return 0;
    return 1;
}

/* one push message, built in TX: BODY's first two bytes get the push seq; the rest (the reply's shape: cmd | 0x80,
 * status, data) the caller's -> 1 sent, 0 stock's USB ring has no room now (counted; the caller tries again later).
 * Called from the UI task (lc_push) and the MIDI-out task (rt.c): the seq is taken masked, each sender has its TX */
u32 lc_push_tx(u8 *tx, u8 *body, u32 n)
{
    static const u8 hdr[6] = {0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01};
    u32 m = 6u + n + (n + 6u) / 7u + 1u;                    /* pack7's length, the header, F7 */
    if (!usb_room(m)) {
        lc_waits++;
        return 0;
    }
    /* 2026-11-26 (docs/research/coldfire/usb-stall.md, measured: scripts/emu_usb_stall.py): each message takes one of stock's 32 transfer
     * descriptors, and a host that stops reading keeps them; 30 small pushes leave none while the ring is still far
     * from full, and the next send waits in stock's allocator until the 50 ms watchdog. So a push also needs a
     * descriptor to spare (usbbox.c ubx_send_ok); else it waits for a later pass, as above */
    extern int ubx_send_ok(u32 len, u32 keep);
    extern volatile u32 ubx_push_skips, ubx_send_at;
    if (!ubx_send_ok(m, USB_HEADROOM)) {
        ubx_push_skips++;
        return 0;
    }
    u32 sr = lc_irq_off();
    u16 seq = lc_seq++;
    lc_irq_on(sr);
    body[0] = (u8)(seq >> 8);
    body[1] = (u8)seq;
    for (u32 k = 0; k < 6; k++)
        tx[k] = hdr[k];
    m = 6 + pack7(body, n, tx + 6);
    tx[m++] = 0xF7;
    ubx_send_at = FRAMES | 1u;
    SYSEX_SEND(tx, m, 0, PORT_USB);
    ubx_send_at = 0;
    return 1;
}

/* one push of the UI task (stage 9's keys, OPEN, LINK REQUEST): then what rt.c held while it was in the sender */
u32 lc_push(u8 *body, u32 n)
{
    u32 ok = lc_push_tx(lc_tx, body, n);
    lc_rt_kick();
    return ok;
}

static void drop_all(void)
{
    lc_rt_drop();
}

/* once a UI pass: the requests' polls, the lease, at most one stage-9 push; the notes and the playhead are rt.c's */
NOJT void lc_poll(void)
{
    extern void ubx_sample(void);
    ubx_sample();                                           /* the USB black box (usbbox.c), every UI pass */
    {
        extern void dl_poll(void);
        dl_poll();                                          /* 100 DEBUG LOG: our line once a second with USB CUE (dbglog.c) */
    }
    {
        extern void tf_poll(void);
        tf_poll();                                          /* per-track FILL: a STOP the hooks do not see (tfill.c) */
    }
    lc_edit_poll();
    lc_preset_poll();                                       /* stage 13: PRESET's queue, the unit's YES / NO, live control on or not */
    lc_chg_poll();                                          /* stage 12: the change counters, live control on or not */
    lc_play_poll();                                         /* stage 5: PLAY's notes; live control off: every one ended */
    lc_set_poll();                                          /* stage 6: SCALE / MIXER / MUTE SET; off: dropped */
    lc_rec_poll();                                          /* stage 7: RECORD; off: dropped (stock's state left as it is) */
    lc_seq_poll();                                          /* stage 8: CHAIN / PATTERN / TRANSPORT, in order; off: dropped */
    lk_poll();                                              /* stage 9: LINK MODE; off: link mode, its request, the LED cleared */
    if (!lc_on) {
        drop_all();
        jk_off();
        return;
    }
    /* stage 5: USB down (not configured, SysEx off) ends live control too, so PLAY's notes end at once; stock's watchdog
     * state 0 (the host paused reading) only after LC_USB_GRACE (usb_gone) */
    if (!set_remote || FRAMES - lc_at > LC_LEASE || usb_gone()) {
        lc_on = 0;
        lc_down_at = 0;
        lc_edit_off();
        lc_play_poll();
        lc_set_poll();
        lc_rec_poll();
        lc_seq_poll();
        lk_poll();
        jk_off();
        drop_all();
        return;
    }
    if (!lc_usb_up())                                          /* stock's watchdog holds sends: the pushes wait (usb_gone) */
        return;
    if (!(lc_on & (LC_NOTES | LC_STEPS)))                   /* protocol 15: on with the DAC role alone: no note push */
        drop_all();
    else
        lc_rt_stale();                                      /* what missed its MIDI-out pass (held), or waited 100 ms */
    if (!lk_push())                                         /* stage 9: one push a pass, LINK REQUEST first */
        jk_push();
}

void put32(u8 *p, u32 v);                       /* one copy in the chunk (room, 2026-12-05): sampler/link.c */

static u32 track_len(const u8 *pat, u32 t)
{
    int len = pat[P_MODE] == 1 ? s16at(pat + TRK_STRIDE * t + T_LEN) : s16at(pat + P_LEN);
    return len < 1 ? 1u : len > 128 ? 128u : (u32)len;
}

static u32 live_status(u8 *rp, u32 r)
{
    rp[r++] = LC_PROTO;
    rp[r++] = lc_on;
    u32 left = lc_on && FRAMES - lc_at <= LC_LEASE ? (LC_LEASE - (FRAMES - lc_at)) / 1500u : 0;
    rp[r++] = (u8)left;
    rp[r++] = (u8)LC_RING;                                  /* (protocol 16: 128) */
    rp[r++] = (u8)LC_PER_MSG;
    put32(rp + r, lc_made); r += 4;
    put32(rp + r, lc_sent); r += 4;
    put32(rp + r, lc_lost); r += 4;
    put32(rp + r, lc_dropped); r += 4;
    put32(rp + r, lc_msgs); r += 4;
    put32(rp + r, lc_waits); r += 4;
    rp[r++] = (u8)(lc_seq >> 8);
    rp[r++] = (u8)lc_seq;
    r = lc_edit_status(rp, r);                              /* protocol 2: stage 2's part */
    r = lc_play_status(rp, r);                              /* protocol 4: stage 5's part */
    r = lc_set_status(rp, r);                               /* protocol 5: stage 6's part */
    r = lc_rec_status(rp, r);                               /* protocol 6: stage 7's record byte */
    r = lc_seq_status(rp, r);                               /* protocol 7: stage 8's sequencer part */
    r = jk_status(rp, r);                                   /* protocol 8: stage 9's JANK MENU part */
    r = lk_status(rp, r);                                   /* ... and its LINK MODE part */
    r = lc_loop_put(rp, r);                                 /* protocol 9: the played-page mask (byte 116), 10: the loop's start, length (117, 118) */
    r = lc_chg_status(rp, r);                               /* protocol 11: bytes 119..123, 12: 124 (chg.c) */
    extern u32 cue_status(u8 *rp, u32 r);
    return cue_status(rp, r);                               /* protocol 14: bytes 125..130, the cue (csrc/cue) */
}

static u32 mixer(u8 *rp, u32 r)
{
    const u8 *kit = KIT_POINTER;
    put32(rp + r, MUTE_MASK); r += 4;
    put32(rp + r, SOLO_MASK); r += 4;
    rp[r++] = UI_TRACK;
    rp[r++] = 16;
    for (u32 t = 0; t < 16; t++) {
        const u8 *s = kit ? kit + SOUND_BASE + SOUND_STRIDE * t : 0;
        static const u8 slots[5] = {90, 89, 86, 87, 88};    /* VOL, PAN, DEL, REV, CHR */
        for (u32 k = 0; k < 5; k++)
            rp[r++] = s ? s[SLOT(slots[k])] : 0xFFu;
        rp[r++] = kit ? kit[KIT_LEVEL(t)] : 0xFFu;          /* track LEVEL (stage 4) */
    }
    return r;
}

static u32 steps(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    const u8 *pat = SEQ_PATTERN;
    u32 trk = n >= 4 ? rq[3] : 255u, page = n >= 5 ? rq[4] : 255u;
    if (trk == 255u)
        trk = UI_TRACK & 15u;
    if (trk > 15u || !pat) {
        *st = ST_ARGS;
        return r;
    }
    u32 len = track_len(pat, trk), pages = (len + 15u) / 16u;
    int playing = SEQ_RUNNING();
    const u8 *tb = pat + TRK_STRIDE * trk;
    u32 now = playing ? lc_play_step(pat, trk, SEQ_STEP[trk]) : 255u;   /* (the step the tick builds: one ahead) */
    if (page == 255u)
        page = playing && now < 128u ? now / 16u : 0u;
    if (page >= pages) {
        *st = ST_ARGS;
        return r;
    }
    rp[r++] = (u8)trk;
    rp[r++] = (u8)page;
    rp[r++] = (u8)pages;
    rp[r++] = (u8)len;
    rp[r++] = (u8)now;
    rp[r++] = (u8)playing;
    rp[r++] = UI_TRACK;
    rp[r++] = (u8)*(const u32 *)(pat + P_INDEX);
    for (u32 k = 0; k < 16; k++) {
        u32 s = page * 16u + k;
        u16 fl = (u16)((u16)tb[2u * s] << 8 | tb[2u * s + 1u]);
        int idx = s16at(pat + P_FIRST + 256u * trk + 2u * s);
        struct lc_ev e = {0, 0, 0, 0, 0, 0};
        u32 count = 0;
        if (idx >= 0 && idx < POOL_N) {
            put_note(pat, trk, idx, 0, &e);
            for (int j = idx; j >= 0 && j < POOL_N && count < 255u; j = s16at(pat + P_NEXT + 2u * (u32)j))
                count++;
        } else {
            put_note(pat, trk, -1, 0, &e);
        }
        rp[r++] = (u8)(fl >> 8);
        rp[r++] = (u8)fl;
        rp[r++] = e.note;
        rp[r++] = e.vel;
        rp[r++] = e.len;
        rp[r++] = (u8)count;
    }
    return lc_loop_put(rp, r);                              /* protocol 9: the played-page mask (104), 10: the loop's start, length (105, 106) */
}

/* 44 LIVE, 45 MIXER, 46 STEPS; 48 STEP, 49 TRACK (edit.c); 50 SCALE, 51 PATTERNS, 52 SONG (info.c); 53 PLAY (play.c),
 * 54 MESSAGE (msg.c); 55 SCALE SET, 56 MIXER SET, 57 MUTE SET, 67 PAGES, 68 LOOP, 69 LENGTH (set.c); 58 RECORD (rec.c); 59 CHAIN, 60 PATTERN,
 * 61 TRANSPORT (seq.c); 62 JANK PAGE, 64 JANK OPEN (jank.c), 65 LINK MODE (linkmode.c); 76 CUE SET (csrc/cue), 94 TRACK FILL (tfill.c), 100 DEBUG
 * LOG (dbglog.c) (link.c smp_rx: RQ
 * its N bytes, the reply's data from RP + R, room to 160) */
NOJT u32 lc_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 sub = n >= 4 ? rq[3] : 0xFFu;
    if (!set_remote && !(cmd == 44u && sub == 0u)) {
        *st = ST_OFF;
        return r;
    }
    if (set_remote)
        lc_at = FRAMES;
    if (cmd == 44u) {
        if (sub == 1u) {
            u8 want = n >= 5 ? rq[4] : LC_NOTES;
            if (want & ~(LC_NOTES | LC_DAC | LC_STEPS | LC_DACVOL | LC_APP | LC_OBCUE | LC_MENU)) {
                *st = ST_ARGS;
                return r;
            }
            if (want && !lc_on)
                drop_all();
            lc_on = want;
            if (!want)
                lc_edit_off();
        } else if (sub == 2u) {
            lc_on = 0;
            lc_edit_off();
        } else if (sub == 3u) {
            lc_erase_set(rq, n, st);
            if (*st)
                return r;
        } else if (sub != 0u) {
            *st = ST_ARGS;
            return r;
        }
        return live_status(rp, r);
    }
    if (cmd == 45u)
        return mixer(rp, r);
    if (cmd == 46u)
        return steps(rq, n, rp, r, st);
    if (cmd == 48u || cmd == 49u || (cmd >= 73u && cmd <= 75u))   /* 73 GRID SPEED, 74 STEP NOTES, 75 STEP MUTE (stage 15) */
        return lc_edit_rx(cmd, rq, n, rp, r, st);
    if (cmd >= 50u && cmd <= 52u)
        return lc_info_rx(cmd, rq, n, rp, r, st);
    if (cmd == 53u)
        return lc_play_rx(rq, n, rp, r, st);
    if (cmd == 54u)
        return lc_msg_rx(rq, n, rp, r, st);
    if ((cmd >= 55u && cmd <= 57u) || (cmd >= 67u && cmd <= 69u))
        return lc_set_rx(cmd, rq, n, rp, r, st);
    if (cmd == 58u)
        return lc_rec_rx(rq, n, rp, r, st);
    if (cmd >= 59u && cmd <= 61u)
        return lc_seq_rx(cmd, rq, n, rp, r, st);
    if (cmd == 72u)
        return lc_preset_rx(rq, n, rp, r, st);
    if (cmd == 62u)
        return jk_page_rx(rq, n, rp, r, st);
    if (cmd == 64u)
        return jk_open_rx(rp, r, st);
    if (cmd == 65u)
        return lk_rx(rq, n, rp, r, st);
    if (cmd == 76u) {
        extern u32 cue_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        return cue_rx(rq, n, rp, r, st);                    /* 76 CUE SET (csrc/cue) */
    }
    if (cmd == 94u) {
        extern u32 tf_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        return tf_rx(rq, n, rp, r, st);                     /* 94 TRACK FILL (tfill.c, 2026-12-21, protocol 22) */
    }
    if (cmd == 100u) {
        extern u32 dl_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        return dl_rx(rq, n, rp, r, st);                     /* 100 DEBUG LOG (dbglog.c, 2026-12-11) */
    }
    *st = ST_ARGS;
    return r;
}
