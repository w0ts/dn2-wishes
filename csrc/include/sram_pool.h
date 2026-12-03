/* The on-chip SRAM the audio frame borrows from stock 1.12 (2026-12-02, docs/design/system/sram-pool.md section 7).
 *
 * O, 0x80001000..0x80001a20 (2,592 B): the link send's overflow source (DSPI0, eDMA ch 15, 0x400cf7f8), used by stock
 *   only for a link frame longer than 2,800 B; 1.12 sends 2,688 (the frame, the service push) and 2,748 (the boot),
 *   so it is dead in 1.12. Reloaded from the image at reset (zeros), never cleared by a USB setup, no DMA points at it.
 *   scripts/check_sram_pool.py (the build) proves the two `pea 0xa80` sites and every caller of the send; the gate's
 *   `srampool` step proves in the emulator that nothing but our code reads or writes it.
 * P0, 0x8000f980..0x80010000 (1,664 B): the SRAM's free tail (cleared at reset, untouched after; stock's smoother
 *   state ends at 0x8000f978, 1,734 x 4 B from 0x8000de60).
 *
 * Owner of both: the matrix (csrc/matrix/matrix.c) and, since round 2 B (2026-12-02, claude/sram-r2b;
 * docs/design/system/sram-pool-round2.md section 11), the LFO evaluator (hooks.S lfo_fast), FILTER 2 (f2.c) and the
 * inserts (ins.c). Written by the audio frame and by the UI pass (with every interrupt masked where the frame reads the
 * same words); read by the frame. Persistent: mutable state lives here (it must survive a USB setup), read-only copies
 * whose master is in DDR go to the mode-keyed homes (MK below) when they do not fit.
 *
 * Layout (16-byte guards, SP_GUARD each word):
 *   O  0x80001000 guard 16 | 0x80001010 env_out 16 x 32 B (two cache lines a voice) | 0x80001210 stock's live LFO
 *      state, moved here (16 voices x 120 B: lfo_fast, matrix.c mx_scaled; stock's own block 0x44640c18 is copied in
 *      once at the load, then unused) | 0x80001990 mx_sp_val 16 x s32 | 0x800019d0 the sound each track's live table
 *      is for (16 x u32, a copy of struct mx_state's sound[]) | 0x80001a10..0x80001a20 spare
 *   P0 0x8000f980 guard 16 | 0x8000f990 the envelopes (struct mx_env [16][2], 384 B) | 0x8000fb10 f2_tcell (17 x 28
 *      B) | 0x8000fcf0 mx_dmask (4 x 16 x u32) | 0x8000fdf0 ins_cell (17 x 28 B) | 0x8000ffcc..0x8000ffd0 spare |
 *      0x8000ffd0 guard 16 | 0x8000ffe0..0x80010000 spare (32 B)
 *   (Until round 2 B, O and P0 held the 16 live route tables, 9 + 7 x 228 B: they moved to MK.)
 *
 * MK, the mode-keyed homes (round 2 B): each track's live route table (16 x 228 B, a copy: the master stays in DDR,
 * struct mx_state's tab[t][live[t]]) in the part of the USB area the current USB mode leaves free:
 *   A 0x8000bb70..0x8000cb40 (4,048 B): mode 6 (Overbridge), stock's packet ring cut from 16 buffers of 1,012 B to 12
 *     (coldfire.py OBRING_SITES: buffers 12..15 are never primed);
 *   B 0x8000cb40..0x8000db40 (4,096 B): modes 5 (HS and usbfs' FS) and 2; mode 6's bulk receive ring, no user in them.
 * A home: +0 its token (MK_TOK(mode): armed), +4..16 zero, +16 the 16 tables. Every stock USB setup clears the whole
 * area upwards from 0x80008000 (0x40003698 / 0x400036ac: 0x5b40 bytes), so the token, the home's lowest word, is the
 * first byte any clear zeroes: a cleared home is never used. The frame uses a home only when the DDR word mk_arm and
 * the home's token both equal MK_TOK of the mode word read at the frame's start; else the DDR master tables (as before
 * round 1). The UI pass (matrix.c mk_poll) copies the tables in one table at a time, each with every interrupt masked
 * and only while the mode is still the one it started for and its "copying" mark is intact, then arms.
 */
#ifndef SRAM_POOL_H
#define SRAM_POOL_H

#define SRAM_O          0x80001000u
#define SRAM_O_END      0x80001A20u
#define SRAM_P0         0x8000F980u
#define SRAM_P0_END     0x80010000u

#define SP_GUARD        0x53524D50u     /* 'SRMP' */
#define SP_TAB_B        228u            /* struct mx_tab (matrix.c MX_TAB_B) */
#define SP_O_GUARD      SRAM_O
#define SP_EO           (SRAM_O + 16u)                  /* env_out: 16 x 8 s32 */
/* (round 2 B) no u suffix on the next three: hooks.S and spread.S name them as plain numbers (asserted in matrix.c) */
#define SP_LFO          0x80001210                      /* stock's live LFO state: 16 x 120 B (LFO_STRIDE) */
#define SP_LFO_BYTES    1920
#define SP_SPV          0x80001990                      /* mx_sp_val[16] */
#define SP_SND          (SP_SPV + 64u)                  /* the sound each track's live table is for: u32[16] */
#define SP_P0_GUARD     SRAM_P0
#define SP_ENV          (SRAM_P0 + 16u)                 /* struct mx_env env[16][2]: 384 B */
#define SP_F2T          (SP_ENV + 384u)                 /* f2_tcell[17][14] u16: 476 B */
#define SP_DMASK        0x8000FCF0                      /* mx_dmask[4][16] u32: 256 B (hooks.S mods_fast) */
#define SP_INSC         (SP_DMASK + 256u)               /* ins_cell[17][14] u16: 476 B */
#define SP_P0_GUARD2    0x8000FFD0u
/* MK (round 2 B): the mode-keyed homes of the live route tables */
#define SP_MK_A         0x8000BB70u                     /* mode 6: stock's packet buffers 12..15 (the ring cut to 12) */
#define SP_MK_A_END     0x8000CB40u
#define SP_MK_B         0x8000CB40u                     /* modes 5 and 2: mode 6's bulk ring, unused there */
#define SP_MK_B_END     0x8000DB40u
#define SP_MK_TABS      16u                             /* the tables' offset in a home (the token, then 12 zero bytes) */
#define MK_TOK(mode)    (0x4D4B5200u ^ ((u32)(mode) << 4))   /* 'MKR' and the mode: a home armed for that mode */
#define USB_MODE_WORD   0x4058F2A8u                     /* stock's USB mode word (getter 0x40006c4a): 2, 5, 6 */

/* F, 0x80005f40..0x800068e0 (2,464 B): the DSP frame above its header words 0..111 (0x80005e60..0x80005f40, read by our
 * slides, sampler and cue code between the frame's orders 4 and 5). Stock sends the frame the previous interrupt built
 * at the interrupt's entry (0x40025e9e, a CPU copy into the DSPI staging) and rewrites it at order 5 (0x4002748a..
 * 0x4002767c, with our wish_voice_copy / wish_post_copy in place of its memcpys): between the two nobody needs it, so
 * the matrix's frame (mx_eval, order 4, level 5) uses it as scratch, never persistent. The word 0x80005f40 is left
 * alone: the gate's srampool step (2026-12-02) found the build does not rewrite it in most frames. The step proves in
 * the emulator that no other code reads a byte render wrote, and that the build rewrote every one of them before the
 * interrupt's rte (so before the next entry sends the frame).
 *   0x80005f50 B: each voice's knob row, 16 x 80 B (40 cells): ENV2's knobs 0..7, the inserts' 8..21, FILTER 2's
 *   22..35, SPREAD 36, the unused routes' sink 37, 2 spare | 0x80006450..0x800066e0 spare (656 B) |
 *   0x800066e0 K: order 4's stack (2026-12-02, sram-r2a; docs/design/system/sram-pool-round2.md #8), 512 B: the guard
 *   0x800066e0..0x800066f0 (SP_KGUARD x 4), the stack from 0x800068e0 down to 0x800066f0 (496 B).
 *
 * K: the frame's order 4 (csrc/modulation/hooks.S mod_eval: mod_eval_pre, the LFO evaluator / lfo_fast, mx_eval,
 * smp_lfo_fix) runs on its own stack here instead of the interrupted task's in DDR, so its pushes, locals and
 * arguments cost no line fill. mod_eval writes the guard at each entry (the build rewrote it at the last order 5) and
 * checks it at the exit (a damaged word counts in sp_kbad: the stack went 496 B deep, or something wrote below it).
 * A level-6/7 handler that comes during order 4 pushes its frame here too: the depth bound (order 4's own deepest
 * plus the deepest handler) is measured by the gate's srampool step (the SP's low-water mark in K, against the guard)
 * and in docs/design/system/sram-pool-round2.md. Like B, scratch of one interrupt: the build (order 5) rewrites every
 * byte before the rte. */
#define SRAM_F          0x80005F40u
#define SRAM_F_END      0x800068E0u
#define SP_B            0x80005F50u                     /* the voices' knob rows (above the word 0x80005f40: the emulator found it not rewritten by every build, so it is left alone) */
#define SP_B_CELLS      40u                             /* a row's cells (u16): 80 bytes, 5 cache lines' worth */
#define SP_B_BYTES      (16u * 2u * SP_B_CELLS)
#define SP_K            0x800066E0                      /* order 4's stack: the guard, then the stack (hooks.S mod_eval;
                                                         * no u suffix: the assembler reads these four) */
#define SP_K_BYTES      512
#define SP_K_TOP        (SP_K + SP_K_BYTES)             /* the first push lands at SP_K_TOP - 4 */
#define SP_KGUARD       0x4B535450                      /* 'KSTP' */
#define SP_BK0          0x400                           /* a route's cell into B: its byte offset in the voice's row
                                                         * - SP_BK0 (< 0: a mirror-row cell is 50..200), so the
                                                         * frame tells the two bases apart by the sign (matrix.c) */

#if !defined(__ASSEMBLER__)
_Static_assert((SP_EO & 15u) == 0u, "env_out's rows on cache lines");
_Static_assert(SP_LFO == SP_EO + 512u && SP_SPV == SP_LFO + SP_LFO_BYTES && SP_SND + 64u <= SRAM_O_END,
               "O: the guard, env_out, the LFO state, mx_sp_val, the sounds");
_Static_assert(SP_F2T + 476u <= SP_DMASK && (SP_DMASK & 15u) == 0u && SP_INSC + 476u <= SP_P0_GUARD2
               && SP_P0_GUARD2 + 16u <= SRAM_P0_END && (SP_ENV & 15u) == 0u && (SP_F2T & 15u) == 0u,
               "P0: the guard, env, f2_tcell, mx_dmask, ins_cell, the guard");
_Static_assert(SP_MK_A == 0x80008C00u + 12u * 1012u && SP_MK_A_END == 0x80008C00u + 16u * 1012u
               && SP_MK_A + SP_MK_TABS + 16u * SP_TAB_B <= SP_MK_A_END && SP_MK_B + SP_MK_TABS + 16u * SP_TAB_B <= SP_MK_B_END,
               "MK: 16 tables in each home (A: stock's packet buffers 12..15 of 1,012 B from 0x80008c00)");
_Static_assert((SP_B & 15u) == 0u && SP_B + SP_B_BYTES <= SRAM_F_END, "F: B on a 16-byte line, inside the frame");
_Static_assert(2u * SP_B_CELLS < (unsigned)SP_BK0, "F: every cell of a B row below the bias");
_Static_assert(SP_K >= SP_B + SP_B_BYTES && SP_K_TOP == SRAM_F_END && (SP_K & 15u) == 0u,
               "F: K above B, its top the frame's end, its guard on a line");
#endif
#endif
