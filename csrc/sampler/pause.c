/* The transfer pause, a prototype (2026-11-28, the User: "the unit cannot cope with transfer plus daily duties"; !CPU lit
 * and the UI stalled while the web manager sent samples). No start or end command: the DN2 sees a transfer by its
 * messages. A transfer is active while a transfer message asking for the pause (xfer_wants_pause, from link.c smp_rx) came
 * within the last ACTIVE_FRAMES (2 s). The design (the User, 2026-11-28): every message of a transfer whose "pause engine"
 * attribute is on (the host's default) carries the bit, bit 15 of its u16 seq (Multitone's docs/protocol-7d03.md
 * section 1): body bytes 0..1, big-endian, so body byte 0's bit 7, on Multitone's 7D 03 and on our sample link's 7D 01
 * alike. The host counts seq in bits 0..14; the replies echo all 16 bits unchanged (link.c), and nothing of ours compares
 * a host's seq. Stock's own SysEx (Elektron's protocol: presets, kits) cannot carry it.
 *
 * While it is active:
 *   - TRANSFER: ENGINE PAUSED over the page (ps_draw, page.c wr_screen after everything of ours; never over a stock dialog,
 *     wr_screen returns before it then), and nothing of ours drawn alone over that frame;
 *   - our UI-pass work that can wait is skipped (page.c wr_poll): the moving lines, the scope's frames, the routes, DEST
 *     and list popups' redraws, the MIXER pages' meters (all of them redraws the message covers), the system meter's poll
 *     (its CPU window, its heap walk under the heap's lock, the load labels' blinks and redraws), the wishes record's
 *     cells and the matrix's route layout (both catch up 2 s after); the scope and a page key's overview are closed when
 *     it starts.
 * The sequencer and the audio path are left alone. ACTIVE_FRAMES after the last transfer message the message goes (stock
 * redraws its page) and everything runs again.
 *
 * 2026-12-01, the install pause (the User: "when we copy a firmware to slot, we should also stop stuff, like we do when we
 * transfer samples"; docs/design/multitone/install-pause.md): the same pause for EVERY slot install, whatever the host
 * sends, from BEGIN through the end of END (its read-back included). Multitone's receiver (csrc/multitone/guestrx.c, the
 * MIDI task; Wishes only, stage 1 has none of it) tells the phase (ip_set): 1 installing (a BEGIN taken), 2 checking
 * (END reading the slot back), 3 installed, 4 failed (END's status not 0, a WRITE that failed, the install closed by a
 * hold); each of the install's messages (BEGIN, WRITE, END) stamps ip_last. Nothing latches: the install keeps the pause
 * on while (phase 1) its install is open and its last message came within IP_QUIET (10 s), (phase 2) END runs, at most
 * IP_END_MAX (the host's own END time-out), (phase 3, 4) IP_SHOW (2 s) after END. The box then holds two lines:
 * TRANSFER: ENGINE PAUSED and INSTALLING SLOT n  42% / CHECKING SLOT n / INSTALLED SLOT n / INSTALL FAILED. */
#include "../devtest/devtest.h"

#define D __attribute__((section(".data")))

#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573Cu)
#define FONT 0x44508ED8u                                    /* the grid's label font (popup.c's, msg.c's) */
#define SET_DIRTY ((void (*)(void *))0x4011D5DEu)
#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* 1,500 a second */
#define ACTIVE_FRAMES (1500u * 2u)                          /* a transfer active: a message within the last 2 s */
/* the box: the canvas counts y up from the bottom (row 63 the top); stock's title bar is y 54..63 */
#define BOX_X0 2
#define BOX_X1 125
#define BOX_Y0 22
#define BOX_Y1 38
#define TEXT_Y 28

extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);
extern int lc_char_adv(u32 ch);                             /* the font's advance (csrc/livectl/msg.c) */

#define IP_QUIET (1500u * 10u)                              /* an install silent this long: the pause released */
#define IP_END_MAX (1500u * 120u)                           /* END's read-back, at most (the hosts' END time-out) */
#define IP_SHOW (1500u * 2u)                                /* INSTALLED / INSTALL FAILED shown */
/* the box with the install's line: two lines (the canvas's y up from the bottom) */
#define IP_Y0 13
#define IP_Y1 42
#define IP_TEXT1_Y 32
#define IP_TEXT2_Y 19

volatile u32 ps_last D = 0;                                 /* FRAMES | 1 of the last transfer message (link.c smp_rx) */
int ps_on D = 0;                                            /* a transfer active (meter.c, page.c read it) */
u32 ps_starts D = 0, ps_ends D = 0, ps_draws D = 0, ps_msgs D = 0;   /* (the checks) */

volatile u32 ip_phase D = 0;                                /* 0 none, 1 installing, 2 checking, 3 installed, 4 failed */
volatile u32 ip_last D = 0;                                 /* FRAMES | 1 of the install's last message or phase */
volatile u32 ip_slot D = 0;                                 /* the slot being installed */
u32 ip_starts D = 0, ip_ends D = 0;                         /* (the checks: phases 1 and 3/4 entered) */
static u32 ip_key D = 0;                                    /* the install line drawn last (phase, percent) */
static char ip_text[24] D = {0};

static const char LINE[] = "TRANSFER: ENGINE PAUSED";

static int text_width(const char *s)
{
    int w = 0;
    for (; *s; s++)
        w += lc_char_adv((u8)*s);
    return w > 0 ? w - 1 : 0;
}

/* link.c smp_rx (the MIDI task), every SysEx from USB (MSG, LEN bytes F0..F7) -> it asks the pause: F0 00 20 3C 7D 01
 * (ours) or 7D 03 (Multitone's), then the body packed 7 to 8 (pack7: a head byte, then 7 bytes without their top bits,
 * the head's 0x40 the first one's): seq's bit 15 is the first body byte's top bit, the first head's 0x40 */
int xfer_wants_pause(const u8 *msg, u32 len)
{
    return len > 9u && msg[1] == 0x00u && msg[2] == 0x20u && msg[3] == 0x3Cu && msg[4] == 0x7Du
           && (msg[5] == 0x01u || msg[5] == 0x03u) && (msg[6] & 0x40u) != 0u;
}

/* link.c smp_rx (the MIDI task): a transfer message that asks the pause */
void ps_stamp(void)
{
    ps_last = FRAMES | 1u;
    ps_msgs++;
}

/* guestrx.c (the MIDI task): one of the install's messages (BEGIN, WRITE, END) */
void ip_msg(void)
{
    ip_last = FRAMES | 1u;
}

/* guestrx.c (the MIDI task): the install's phase (SLOT 0: the one already set); the stamp first, then the phase */
void ip_set(u32 phase, u32 slot)
{
    ip_last = FRAMES | 1u;
    if (slot)
        ip_slot = slot;
    if (phase == 1u)
        ip_starts++;
    else if (phase >= 3u)
        ip_ends++;
    ip_phase = phase;
}

/* the install's phase while it holds the pause, else 0 (signed ages: a stamp is FRAMES | 1, see ps_poll) */
static u32 ip_active(u32 *pct)
{
    extern u32 mt_rx_progress(u32 *next, u32 *len);         /* (guestrx.c) the install open, its next offset, length */
    u32 ph = ip_phase, at = ip_last, next = 0, len = 0;
    if (!ph || !at)
        return 0;
    int age = (int)(FRAMES - at);
    if (ph == 1u) {
        if (!mt_rx_progress(&next, &len) || age >= (int)IP_QUIET)
            return 0;
        *pct = len ? next / (len / 100u + 1u) : 0u;          /* (no overflow; 99 at most until END) */
        if (*pct > 99u)
            *pct = 99u;
        return 1;
    }
    if (ph == 2u)
        return age < (int)IP_END_MAX ? 2u : 0u;
    return age < (int)IP_SHOW ? ph : 0u;
}

static char *put_str(char *d, const char *s)
{
    while (*s)
        *d++ = *s++;
    return d;
}

static char *put_num(char *d, u32 v)
{
    char t[10];
    int n = 0;
    do {
        t[n++] = (char)('0' + v % 10u);
        v /= 10u;
    } while (v && n < 10);
    while (n)
        *d++ = t[--n];
    return d;
}

/* the install's line for PHASE (and PCT) into ip_text */
static void ip_line(u32 phase, u32 pct)
{
    static const char *const WHAT[] = {"", "INSTALLING SLOT ", "CHECKING SLOT ", "INSTALLED SLOT ", "INSTALL FAILED"};
    char *d = put_str(ip_text, WHAT[phase]);
    if (phase != 4u)
        d = put_num(d, ip_slot);
    if (phase == 1u) {
        d = put_str(d, "  ");
        d = put_num(d, pct);
        *d++ = '%';
    }
    *d = 0;
}

/* once a UI pass (page.c wr_poll, before the meter) -> a transfer active now */
int ps_poll(void *screen)
{
    u32 at = ps_last, pct = 0;
    u32 ip = ip_active(&pct);
    int on = (at != 0u && (int)(FRAMES - at) < (int)ACTIVE_FRAMES) || ip != 0u;   /* (signed: the stamp is FRAMES | 1, one
                                                 * ahead of an even FRAMES until the clock moves; unsigned that read as long
                                                 * past) */
    u32 key = ip ? (ip << 8) | pct : 0u;
    if (key != ip_key) {                                    /* the install's line changed: drawn again */
        ip_key = key;
        if (ip)
            ip_line(ip, pct);
        if (on == ps_on)
            SET_DIRTY(screen);
    }
    if (on != ps_on) {
        ps_on = on;
        if (on) {
            extern void scope_yield(void), ovw_yield(void);
            scope_yield();                                  /* the scope and a page key's overview closed */
            ovw_yield();
            ps_starts++;
        } else {
            ps_ends++;
        }
        SET_DIRTY(screen);                                  /* the message drawn, or stock's page back whole */
    }
    return on;
}

int ps_visible(void)
{
    return ps_on;
}

/* page.c wr_screen, last: the message over the frame */
void ps_draw(void *canvas)
{
    if (!ps_on)
        return;
    int two = ip_key != 0u;                                 /* an install: its line under the pause's */
    int y0 = two ? IP_Y0 : BOX_Y0, y1 = two ? IP_Y1 : BOX_Y1;
    cv_fill(canvas, BOX_X0, y0, BOX_X1, y1, 0);
    cv_fill(canvas, BOX_X0, y0, BOX_X1, y0, 1);             /* the frame */
    cv_fill(canvas, BOX_X0, y1, BOX_X1, y1, 1);
    cv_fill(canvas, BOX_X0, y0, BOX_X0, y1, 1);
    cv_fill(canvas, BOX_X1, y0, BOX_X1, y1, 1);
    TEXT(canvas, FONT, (128 - text_width(LINE)) / 2, two ? IP_TEXT1_Y : TEXT_Y, 0, "%s", LINE);
    if (two)
        TEXT(canvas, FONT, (128 - text_width(ip_text)) / 2, IP_TEXT2_Y, 0, "%s", ip_text);
    ps_draws++;
}
