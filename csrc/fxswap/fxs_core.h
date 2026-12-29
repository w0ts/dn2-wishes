/* FX 1/3's swaps: what the page (fxs.c, wish-fx's ColdFire module) and the resident part (core.c) share (2.2.0, POOL22) */
#ifndef FXS_CORE_H
#define FXS_CORE_H

#define FXS_KIT      (*(volatile u32 *)0x800052A0u)
#define FXS_SOUND(t) (FXS_KIT + 52u + 1163u * (u32)(t))
#define FXS_N        3                         /* A BR, B OVER, C SRR */
#define FXS_ROWS     12                        /* (2026-12-12) stock + 11: INSERT SEL's 2 x 6 grid */
#define FXS_TYPES    17                        /* ins.c TYPES */
#define FXS_T_FILT   16                        /* (2026-12-12) FILT: its stock knob set to 64 at the pick */

extern const u8 fxs_cell[FXS_N];
extern const u16 fxs_rid_of[FXS_N];
extern const signed char fxs_row_type[FXS_ROWS];
extern u8 fxs_pick[16][FXS_N];
extern u16 fxs_and[17][4];
extern int fxs_open, fxs_at, fxs_op_track, fxs_inited, fxs_any;
extern u32 fxs_opens, fxs_picks, fxs_fxcloses, fxs_knobs, fxs_kseen, fxs_pends, fxs_cancels[6], fxs_pknobs, fxs_pkseen;
extern u32 fxs_draws;

void fxs_init(void);
void fxs_read_picks(int t, u8 *p);
int fxs_set(u32 s, int k, int type);
void fxs_filt_dry(int t, int k);

#endif
