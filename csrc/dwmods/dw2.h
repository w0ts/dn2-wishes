/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Digiwerk's random-melody LFO waves (Deja vu) and its arp modes (SHUF, RAND, TM) in Wishes 2.2.0 (the User,
 * 2026-12-27: "Yes, all in 2.2.0"; docs/design/modulation/dejavu-tm.md). Ported from Digiwerk
 * (github.com/naturarum/dn2-cfw, its elekloader fork's examples/lfo-dejavu-dn2 0.2 / 0.3 and examples/arp-modes-dn2
 * 0.4; naturarum and contributors, GPL-2.0-or-later, used here under GPL-3.0-or-later, THIRD-PARTY.md). Their credits
 * stay: the Deja vu loops in the spirit of Emilie Gillet's Marbles (her design, no code of it), with the behaviour and
 * names of Kari Gardarsson's Digitakt II "Musical WAVE / Deja Vu" (after Bezronczek's Syntakt Firmware Workbench);
 * TM after Tom Whitwell's Turing Machine (Music Thing Modular); the KEYBOARD SETUP fields and the arp's stock
 * routines after research findings of dn2_firmware_explore (angellinares).
 *
 * DW2_HOST: a host test (test/test_dwmods_c.py) gives its own memory for every stock address. */
#ifndef DW2_H
#define DW2_H

typedef unsigned int u32;
typedef int s32;
typedef short s16;
typedef unsigned short u16;
typedef unsigned char u8;

#ifdef DW2_HOST
extern u8 *dw2_host_playing;
extern u8 *dw2_host_kit;
extern s32 dw2_host_scales[35 * 8];
extern u32 dw2_host_clock, dw2_host_owner[16], dw2_host_note[16], dw2_host_held[64], dw2_host_heads[16];
extern u8 dw2_host_arpst[16 * 40];
#define DW2_PLAYING (dw2_host_playing)
#define DW2_KIT (dw2_host_kit)
#define DW2_SCALES (dw2_host_scales)
#define DW2_CLOCK (dw2_host_clock)
#define DW2_OWNER(r) (dw2_host_owner[(r) & 15])
#define DW2_NOTE(r) (dw2_host_note[(r) & 15])
#define DW2_HELD (dw2_host_held)
#define DW2_HEADS (dw2_host_heads)
#define DW2_ARPST (dw2_host_arpst)
#else
/* stock 1.12 (Digiwerk's research, its notes T2.8 and BA04; checked on our image: docs/design/modulation/dejavu-tm.md) */
#define DW2_PLAYING (*(u8 *volatile *)0x42c5b9a0u)     /* the pattern playing (the sequencer's pointer) */
#define DW2_KIT (*(u8 *volatile *)0x800052a0u)         /* the playing kit (wishes/hooks.S wish_voice_type reads it) */
#define DW2_SCALES ((const s32 *)0x4020e358u)          /* the stock scales: 35 rows of 8 notes, -1 after the last */
#define DW2_CLOCK (*(volatile u32 *)0x80005398u)       /* the frame clock */
#define DW2_OWNER(r) (((volatile u32 *)0x80005308u)[(r) & 15])  /* the track voice row r belongs to */
#define DW2_NOTE(r) (((volatile u32 *)0x8000dda0u)[(r) & 15])   /* voice r's note << 16, the transposes added */
#define DW2_HELD ((volatile u32 *)0x40599728u)         /* the arp's held notes: 4 words a track */
#define DW2_HEADS ((volatile u32 *)0x4059d868u)        /* the arp's key list per track: 0 while none is held */
#define DW2_ARPST ((volatile u8 *)0x405994a8u)         /* the arp's state, 40 bytes a track (+0 the step playing) */
#endif

#define DW2_ALL12 0xfff
#define DW2_KIT_TYPE(kit, t) ((kit)[52 + 1163 * (t) + 0xde])   /* a track's machine type in the kit */

u32 dw2_rnd(u32 *state, u32 salt);                     /* xorshift32, seeded at its first use from the frame clock */
int dw2_key(int t, int *root);                          /* track t's KEYBOARD SETUP scale: classes from the root */

/* the Deja vu waves: Wishes' WAVE 14..23 (after lfowaves' 7..13); inside, Digiwerk's numbers 7..16 */
#define DV_FIRST 14
#define DV_LAST 23
#define DV_OFS (DV_FIRST - 7)
s32 dv_wave_a(u8 *rec, int row, int wave, int sph, int mode, int trig, int l);
s32 dv_quant_a(s32 x, int wave, int dest, int row);
int dv_fmt(int value, char *out);
int dv_fmt_short(int value, char *out);
extern const char *const dv_names[10];
extern const char *const dv_short[10];

/* the arp: SHUF (MODE 5), RAND (6), TM (7..107: LOOP CHANGE 0..100) */
struct am_tm {
    u8 v[16];           /* the loop: each step's value, 0..255, put on the notes the loop plays when the step plays */
    u8 made;            /* 1: seeded */
    u8 pad[3];
};
struct am_pool {        /* the notes the loop plays: from the lowest note held (lo) up to below hi, those of the scale */
    int lo, hi;
    int cls, root;      /* the scale */
    int n;              /* how many */
};
extern struct am_tm am_tml[16];
extern u8 am_chg[16];
int am_pick(int t, u8 *st, const u8 *sound, int mode);
int am_tm(int t, u8 *st, const u8 *sound, int mode);
int am_is_tm(int mode);
void am_seed(struct am_tm *s);
void am_pool(struct am_pool *p, int t, int lo, int range);
int am_place(int v, int n);
int am_held_note(const volatile u32 *w, int k);

#endif
