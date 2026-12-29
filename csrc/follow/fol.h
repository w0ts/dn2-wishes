/* Envelope followers (2.2.0, docs/design/modulation/followers.md; dnfw.follow is the same arithmetic on the host): two
 * a sound, matrix sources FOL1 / FOL2 (source bytes 5 and 6), heard at the matrix's rate. A re-implementation from
 * Overtone 2.3's README description; none of its code or values.
 *
 * A follower's source is SRC, one of the shared source selector's 24 choices (dnfw.srcsel CHOICES: OFF, T1..T16, MAIN,
 * IN, CUST, USB, CHO, DEL, REV), CUST a mask of its 22 taps. The levels come from the DSP's levels packet (link.c ->
 * meter/mixer.c mix_lvl_in -> fol_lvl_in, 375 a second while asked: fol_want), each channel's peak since the last
 * packet: fol_tap, 0..0x7FFF; each follower's level is the largest of its taps' (fol_x). Each frame (fol_frame, before
 * the evaluator) each follower moves toward it (ATK rising, DEC falling: one-pole), less THR, and each voice's row
 * (fol_rows, 32 bytes a voice like env_out's) gets its track's two values, where the matrix's routes read them. */
#ifndef FOL_H
#define FOL_H

typedef unsigned int u32;
typedef int s32;
typedef unsigned short u16;
typedef unsigned char u8;

#define FOL_TAG 0x001Du                     /* a sound's field: version, then SRC ATK DEC THR M0 M1 M2 for FOL1, FOL2 */
#define FOL_VERSION 1u
#define FOL_FIELD 15u
#define FOL_EACH 7u                         /* a follower's bytes in the field */
#define FOL_N 2u
#define FOL_TAPS 22u                        /* dnfw.srcsel TAPS: T1..T16, MAIN, IN, USB, CHO, DEL, REV (bit = tap) */
#define FOL_CHOICES 24u                     /* SRC: dnfw.srcsel CHOICES */
#define FOL_CUST 19u                        /* SRC's CUST: the mask (M0..M2, 22 bits); past it, choice i is tap i - 2 */
#define FOL_MASK 0x3FFFFFu
#define FOL_KNOB_MAX 127u
#define FOL_ROW_W 8u                        /* fol_rows' s32 words a voice (two used): env_out's stride */

struct fol_cfg { u8 src, atk, dec, thr; } __attribute__((aligned(4)));   /* src: the SRC choice, 0 OFF; one long */

extern volatile u16 fol_tap[FOL_TAPS];      /* the DSP's levels, by tap */
extern s32 fol_rows[16 * FOL_ROW_W];        /* each voice's FOL1, FOL2 (1.31, 0..full scale) */
extern s32 fol_out[FOL_N][16];              /* each track's: FOL1's 16, then FOL2's */
extern struct fol_cfg fol_cfg[16 * FOL_N];  /* 2 t + k */
extern u32 fol_mask[16 * FOL_N];            /* each follower's taps (2 t + k), 0 OFF */
void fol_frame(void);
void fol_pre(void);
void fol_poll(void);
void fol_lvl_in(const u16 *u);              /* a levels packet's units (meter/mixer.c mix_lvl_in) */
extern volatile u32 fol_want;
u32 fol_coef(u32 knob);
u32 fol_mask_of(u32 src, u32 cust);         /* SRC (and CUST's mask) -> the taps' mask */
int fol_get(u32 t, u8 *v);                  /* track T's field (FOL_FIELD bytes, a default when none) -> 0, or -1 */
int fol_put(u32 t, const u8 *v);            /* -> 0, or < 0 */

#endif
