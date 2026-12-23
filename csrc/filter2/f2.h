/* FILTER 2's ColdFire half, shared between f2.c (the values, the field, the frame's words, FILTER 2 SEL) and f2_page.c
 * (its two pages: keys, turns, drawing). docs/design/effects/filter2.md, dnfw.filter2.design (the words' contract).
 *
 * 2026-11-26 (the User: "the same as filter 1, plus OFF"): FILTER 2's TYPE is filter 1's filter types plus OFF:
 *   0 OFF, 1..6 filter 1's ColdFire types 0..5 (MULTI-MODE, LOWPASS 4, EQUALIZER, COMB -, LEGACY LP/HP, COMB +),
 *   7..11 filter 1's ANALOG types 7..11 (SVF, LADR, OTA, DIODE, MS-20).
 * G is the type's third knob (MULTI-MODE TYPE, EQUALIZER Q, the combs' LPF, LEGACY's TYPE, ANALOG's MODE; LOWPASS 4 has
 * none). Every value is filter 1's record value >> 8 (FREQ its 15-bit word). */
#ifndef F2_H
#define F2_H

#include "../wishes/wish.h"

typedef signed char s8;
typedef short s16;

#define F2D __attribute__((section(".data")))
#define KIT        (*(volatile u32 *)0x800052A0u)
#define SOUND(t)   (KIT + 52u + 1163u * (u32)(t))
#define UI_TRACK   (*(volatile u8 *)0x42432A6Cu)

/* the kinds: a voice's cells, the locks' kinds (ids 218 + k), the routes' destinations (0xCE + k), in this order. Kind 0
 * (TYPE, MODL before 2026-11-26) is picked in FILTER 2 SEL: never locked or routed (its id and destination retired). Kind
 * 1 is G (MODE before 2026-11-25: lock id 219, destination 0xCF, revived 2026-11-26) */
#define N_K        13
#define N_C        14                           /* a voice's cells (one pad: whole longs) */
enum { K_TYPE, K_G, K_DRIV, K_KEYT, K_FREQ, K_RES, K_ENV, K_MIX, K_ATK, K_DEC, K_SUS, K_REL, K_DEL };

/* the field WT_FLT2 (2026-11-26): 20 bytes, the 16 before (TYPE in MODL's place, G in MODE's) + BASE WDTH BW.RT and a
 * version byte. 10 bytes (until 2026-11-25) and 16 bytes (until 2026-11-26) are converted once (f2.c convert); a 20-byte
 * field of version 2 (until 2026-12-20) with an ANALOG type gets DEL 0 once (f2.c get_len) */
enum { V_TYPE, V_G, V_DRIV, V_KEYT, V_ENV, V_MIX, V_PAR, V_RES, V_FHI, V_FLO, V_ATK, V_DEC, V_SUS, V_REL, V_DEL,
       V_RSET, V_BASE, V_WDTH, V_BWRT, V_VER, V_N };
#define V_OLD      10
#define V_OLD16    16
#define F2_VERSION 3                            /* 3 (2026-12-20): an ANALOG type's DEL is its one filter's envelope
                                                 * delay; a version 2 field of an ANALOG type had MOD2 there: DEL 0 */

#define N_TYPES    12
#define T_LP4      2                            /* LOWPASS 4: no G */
#define T_ANALOG   7                            /* 7..11 */
#define KEYT_TOP   100                          /* KEY.T 0..100 %, filter 1's record 51 */

/* by TYPE: filter 1's record ids for FREQ, RES (RESO / GAIN / FDBK) and G; G's top and the type's defaults */
extern const u16 f2_rec_freq[N_TYPES], f2_rec_res[N_TYPES], f2_rec_g[N_TYPES];
extern const u8 f2_g_top[N_TYPES], f2_g_def[N_TYPES], f2_res_def[N_TYPES];

/* f2.c */
extern int f2_up;                               /* FILTER 2's page up: 0, 3 (FLTR 3/4) or 4 (4/4) */
void f2_get(u32 s, u8 *v);                      /* sound S's values (defaults: OFF) */
int f2_put(u32 s, const u8 *v);                 /* written (or removed when the defaults) -> wish_put's */
int f2_type_of(const u8 *v);                    /* the field's TYPE, 0..11 */
int f2_top(const u8 *v, int k);                 /* kind K's top for the field's TYPE */
int f2_knob(const u8 *v, int k);                /* kind K's value 0..top */
void f2_set_knob(u8 *v, int k, int x);
u32 f2_ui_sound(void);

/* csrc/slides */
extern u32 sl_f2_held(u32 j);                   /* a held trig's lock, 0xffff none, 0x10000 none held */
extern int sl_f2_set(u32 j, u32 value);
extern int smp_overlay_dirty;

#endif
