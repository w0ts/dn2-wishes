/* Live control, stage 4 (2026-11-24, docs/design/live-control/live-control.md "Stage 4"): more read-only requests for the USB host, in the
 * style of MIXER and STEPS: answered in the MIDI input task (link.c smp_rx -> live.c lc_rx) when asked, nothing pushed,
 * nothing run when not asked. Nothing here writes anything but the reply.
 *
 *   50 SCALE     the scale a track plays now (its name index), its root and key mode (stage 6) and stock's own scale
 *                names, a page at a time
 *   51 PATTERNS  which patterns of a bank hold trigs, by stock's own test
 *   52 SONG      a song's rows (pattern, repeats, label, tempo, mutes, length) and where song mode is in it
 *
 * All addresses stock OS 1.12. [R] read from the code, [M] measured in the emulator (docs/design/live-control/live-control.md). */
#include "../devtest/devtest.h"

#define NOJT __attribute__((optimize("no-jump-tables")))

#define SEQ_PATTERN (*(u8 *volatile *)0x42C5B9A0u)          /* the playing pattern */
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)              /* the active track, 0..15 */
#define TRK_STRIDE 1701u
#define P_INDEX 0x1DE6Au                                    /* u32 the pattern's own index 0..127 */

/* SCALE [R] 0x4003bdb2 / 0x4003ac0c / 0x40050744 / 0x4003aa0a, [M] (the KEYBOARD SETUP page draws name value + 1):
 * the pattern settings' byte +0x21 bit 2 set: each track its own scale (track +0x492), else the pattern's (+0x1dd5d);
 * the value s8, below 0 = none (-1), over 34 = 34; stock's name for it is entry value + 1 of its 36 (0 Chromatic) */
#define P_KB_FLAGS 0x1DD61u
#define KB_SCALE_PER_TRACK 0x04u
#define P_SCALE 0x1DD5Du
#define T_SCALE 0x492u
#define SCALE_MAX 34
#define SCALE_NAMES 36u
/* stage 6, ROOT [R] 0x4003bce2 / 0x4005096c / 0x4003af20, [M] (the page's ROOT encoder, scripts/emu_live_ctl6.py): bit 1
 * of the same byte set: the track's (+0x494, stored 0..11 by the setter 0x4005099c, its octave at +0x491), else the
 * pattern's (+0x1dd5f, stored mod 12 by 0x4003af50). KEY MODE (the page's field E) [R] 0x4003bc16 / 0x4005062c /
 * 0x4003aea8, [M] (encoder E): bit 0 set: the track's s8 +0x493, else the pattern's +0x1dd5e; 0 none, 1 Folded,
 * 2 Ch.Root, 3 Ch.Center, 4 Ch.Spread, 5 Chord Memory (stock's names at 0x401dfec4, entry 0 an empty string) */
#define KB_KEY_PER_TRACK 0x01u
#define KB_ROOT_PER_TRACK 0x02u
#define T_ROOT 0x494u
#define P_ROOT 0x1DD5Fu
#define T_KEY 0x493u
#define P_KEY 0x1DD5Eu
/* (name index 0..35) -> the name's address, in d0 (stock's getters leave the table's base in a0, where GCC looks for a
 * returned pointer: so they are called as returning a u32) */
#define SCALE_LONG ((u32 (*)(int))0x40150386u)              /* "Chromatic" .. */
#define SCALE_SHORT ((u32 (*)(int))0x40150376u)             /* "CHRO" .. */
#define NAME_MAX 15u
#define SCALE_ROOM 98u                                      /* reply data bytes for names (one SYSEX_SEND chunk): 106 with
                                                               the 8 bytes before them (100 before stage 6's root, key mode) */

/* PATTERNS [R] 0x4003b3fa (pattern data -> 1 when none of its 16 tracks holds a trig: 0x40050ab4, a track's
 * u16 flags bit 0 over its 128 steps, or its +0x4a4 entries when its +0x498 is set), the 128 patterns at
 * 0x4121998c + 122,478 n [M] (each block's own index word, +0x1de6a, is n) */
#define PAT_EMPTY ((u8 (*)(const u8 *))0x4003B3FAu)     /* a bool in d0's low byte (clr.b when not empty) */
#define PAT_ARRAY 0x4121998Cu
#define PAT_SIZE 122478u

/* SONG [R] the song loader 0x400debce, the row getters 0x40049fe2.. (row r at L + 16 + 37 r, r < [L + 3679] <= 99),
 * the player 0x40136d9c..0x4013732c; [M] (scripts/emu_live_ctl4.py's measurement): song s (0..15) is the 37-byte-row
 * block L = 0x423ff4eb + 3,694 s (stock's song object's own pointer), rows made by stock's insert and setters, song
 * mode on by stock's mode setter: the sequencer's provider becomes the song's, it plays row 0's pattern repeats + 1
 * times at the row's tempo for the row's length, then the next rows, then loops */
#define SONG_BASE 0x423FF4EBu
#define SONG_SIZE 3694u
#define SONG_ROWS_MAX 99u
#define S_ROWS 3679u                                        /* u32 rows */
#define S_END 3687u                                         /* s8: -1 LOOP, -2 STOP */
#define S_TEMPO 3688u                                       /* u32 BPM x 120, the song's */
#define S_PER_SONG 3693u                                    /* u8: not 0, the song's tempo (PER SONG), else each row's */
#define R_PTN 0u                                            /* u32 0..127 */
#define R_REPEAT 4u                                         /* u32 0..31: the row plays it + 1 times */
#define R_LABEL 8u                                          /* u8 0 none, 1 the pattern's name, 2.. stock's labels */
#define R_TEMPO 9u                                          /* u32 BPM x 120 */
#define R_MUTE 13u                                          /* u16 bit t: track t muted */
#define R_LENGTH 15u                                        /* u32 steps; 0 and 1: the pattern's own */
#define ROW_STRIDE 37u
#define SONG_SEL (*(volatile u32 *)0x42432A8Du)             /* the selected song 0..15 (project settings +44) */
#define SEQ_PROVIDER (*(volatile u32 *)0x42C5BAC0u)         /* the sequencer's pattern provider */
#define SONG_PROVIDER 0x402A131Cu                           /* ... the song player's: song mode is on */
#define PL_SONG (*(volatile u32 *)0x4463FCFCu)              /* the song the player is in (its L) */
#define PL_ROW (*(volatile int *)0x4463FD04u)               /* its row now, -1 none */
#define PL_CUE (*(volatile int *)0x4463FD08u)               /* the row cued next, -1 none */
#define PL_REP (*(volatile int *)0x4463FD10u)               /* the times the row has played before this one */
#define SONG_ROW_BYTES 9u
#define SONG_ROOM 90u

#define ST_ARGS 2

static u32 scale_index(const u8 *pat, u32 t)
{
    int v = (pat[P_KB_FLAGS] & KB_SCALE_PER_TRACK) ? (signed char)pat[TRK_STRIDE * t + T_SCALE]
                                                   : (signed char)pat[P_SCALE];
    if (v < 0)
        v = -1;
    if (v > SCALE_MAX)
        v = SCALE_MAX;
    return (u32)(v + 1);
}

static u32 root_of(const u8 *pat, u32 t)
{
    u32 v = (pat[P_KB_FLAGS] & KB_ROOT_PER_TRACK) ? pat[TRK_STRIDE * t + T_ROOT] : pat[P_ROOT];
    return v % 12u;
}

static u32 key_mode_of(const u8 *pat, u32 t)
{
    return (pat[P_KB_FLAGS] & KB_KEY_PER_TRACK) ? pat[TRK_STRIDE * t + T_KEY] : pat[P_KEY];
}

/* 50 SCALE: u8 track (255 the active), u8 first name, u8 kind (0 long, 1 short) -> u8 track, u8 scale (name index the
 * track plays now), u8 per track (1) or the pattern's (0), u8 names (36), u8 first, u8 n, then (stage 6, protocol 5)
 * u8 root (0..11), u8 key mode (0..5), then n x {u8 length, chars} */
static u32 scale(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    const u8 *pat = SEQ_PATTERN;
    u32 trk = n >= 4 ? rq[3] : 255u, first = n >= 5 ? rq[4] : 0u, kind = n >= 6 ? rq[5] : 0u;
    if (trk == 255u)
        trk = UI_TRACK & 15u;
    if (trk > 15u || first >= SCALE_NAMES || kind > 1u || !pat) {
        *st = ST_ARGS;
        return r;
    }
    rp[r++] = (u8)trk;
    rp[r++] = (u8)scale_index(pat, trk);
    rp[r++] = (u8)((pat[P_KB_FLAGS] & KB_SCALE_PER_TRACK) ? 1u : 0u);
    rp[r++] = (u8)SCALE_NAMES;
    rp[r++] = (u8)first;
    u32 at_n = r++, cnt = 0, room = SCALE_ROOM;
    rp[r++] = (u8)root_of(pat, trk);                        /* stage 6: data[6] root, data[7] key mode, names from data[8] */
    rp[r++] = (u8)key_mode_of(pat, trk);
    for (u32 i = first; i < SCALE_NAMES; i++) {
        const char *s = (const char *)(kind ? SCALE_SHORT((int)i) : SCALE_LONG((int)i));
        u32 len = 0;
        while (s && len < NAME_MAX && s[len])
            len++;
        if (len + 1u > room)
            break;
        rp[r++] = (u8)len;
        for (u32 k = 0; k < len; k++)
            rp[r++] = (u8)s[k];
        room -= len + 1u;
        cnt++;
    }
    rp[at_n] = (u8)cnt;
    return r;
}

/* 51 PATTERNS: u8 bank (0..7, 255 the playing pattern's) -> u8 bank, u8 playing pattern index, u16 mask (bit k:
 * pattern 16 bank + k holds a trig) */
static u32 patterns(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    const u8 *pat = SEQ_PATTERN;
    u32 bank = n >= 4 ? rq[3] : 255u;
    u32 now = pat ? *(const u32 *)(pat + P_INDEX) : 0u;
    if (bank == 255u)
        bank = (now & 127u) / 16u;
    if (bank > 7u) {
        *st = ST_ARGS;
        return r;
    }
    u32 mask = 0;
    for (u32 k = 0; k < 16u; k++)
        if (!PAT_EMPTY((const u8 *)(PAT_ARRAY + PAT_SIZE * (16u * bank + k))))
            mask |= 1u << k;
    rp[r++] = (u8)bank;
    rp[r++] = (u8)now;
    rp[r++] = (u8)(mask >> 8);
    rp[r++] = (u8)mask;
    return r;
}

static u32 be(const u8 *p, u32 n)                           /* a big-endian field at any address (L is odd) */
{
    u32 v = 0;
    while (n--)
        v = v << 8 | *p++;
    return v;
}

static u32 clip(int v, int lo, int hi)
{
    return (u32)(v < lo ? lo : v > hi ? hi : v);
}

/* 52 SONG: u8 song (0..15, 255 the selected), u8 first row -> u8 song, u8 song mode on, u8 rows, u8 row now (255 none),
 * u8 times played, u8 cued row (255 none), u8 end (0 LOOP, 1 STOP), u8 tempo per song, u16 song tempo (BPM x 120),
 * u8 first, u8 n, n x {u8 pattern, u8 repeats, u8 label, u16 tempo, u16 mute mask, u16 length} */
static u32 song(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 sg = n >= 4 ? rq[3] : 255u, first = n >= 5 ? rq[4] : 0u;
    if (sg == 255u)
        sg = SONG_SEL;
    if (sg > 15u || first >= SONG_ROWS_MAX) {
        *st = ST_ARGS;
        return r;
    }
    const u8 *L = (const u8 *)(SONG_BASE + SONG_SIZE * sg);
    u32 rows = clip((int)be(L + S_ROWS, 4), 0, (int)SONG_ROWS_MAX);
    u32 on = SEQ_PROVIDER == SONG_PROVIDER, here = on && PL_SONG == (u32)L;
    int now = here ? PL_ROW : -1, cue = here ? PL_CUE : -1, rep = here ? PL_REP : 0;
    rp[r++] = (u8)sg;
    rp[r++] = (u8)on;
    rp[r++] = (u8)rows;
    rp[r++] = (u8)(now >= 0 && (u32)now < rows ? (u32)now : 255u);
    rp[r++] = (u8)clip(rep, 0, 255);
    rp[r++] = (u8)(cue >= 0 && (u32)cue < rows ? (u32)cue : 255u);
    rp[r++] = (u8)((signed char)L[S_END] <= -2 ? 1u : 0u);
    rp[r++] = (u8)(L[S_PER_SONG] ? 1u : 0u);
    u32 tempo = be(L + S_TEMPO, 4);
    rp[r++] = (u8)(tempo >> 8);
    rp[r++] = (u8)tempo;
    rp[r++] = (u8)first;
    u32 at_n = r++, cnt = 0;
    for (u32 k = first; k < rows && (cnt + 1u) * SONG_ROW_BYTES <= SONG_ROOM; k++, cnt++) {
        const u8 *w = L + 16u + ROW_STRIDE * k;
        u32 t = be(w + R_TEMPO, 4), m = be(w + R_MUTE, 2), len = be(w + R_LENGTH, 4);
        rp[r++] = (u8)clip((int)be(w + R_PTN, 4), 0, 127);
        rp[r++] = (u8)clip((int)be(w + R_REPEAT, 4), 0, 255);
        rp[r++] = w[R_LABEL];
        rp[r++] = (u8)(t >> 8);
        rp[r++] = (u8)t;
        rp[r++] = (u8)(m >> 8);
        rp[r++] = (u8)m;
        rp[r++] = (u8)(len >> 8);
        rp[r++] = (u8)len;
    }
    rp[at_n] = (u8)cnt;
    return r;
}

/* from live.c lc_rx, live control's lease and REMOTE CONTROL already checked */
NOJT u32 lc_info_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (cmd == 50u)
        return scale(rq, n, rp, r, st);
    if (cmd == 51u)
        return patterns(rq, n, rp, r, st);
    if (cmd == 52u)
        return song(rq, n, rp, r, st);
    *st = ST_ARGS;
    return r;
}
