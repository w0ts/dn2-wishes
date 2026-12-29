/* The modulation matrix: more routes than stock's one per LFO, and two envelopes (the User, 2026-11-11: up to 16 LFO
 * routes a track, LFO1-3 sharing them, stock's route 1 of each LFO counting; ENV1 and ENV2 with four destinations
 * each; docs/design/modulation/matrix.md). OS 1.12.
 *
 * A sound's routes are a field of its wishes record (csrc/wishes, tag WT_MX_ROUTES): four bytes each, the source
 * (0 LFO1, 1 LFO2, 2 LFO3, 3 ENV1, 4 ENV2), the destination slot (25..100, a sound parameter's cell of the voice row),
 * and the depth in stock DEP's units (0..0x7ffe, 0x4000 none). A source byte with MX_MUTED (0x80) is a muted route (the
 * routes popup's NO, the User 2026-11-17): laid out in its place as at depth 0x4000 (d1 0: the cells as at depth 0,
 * the same cost; not an idle skip), its depth kept in the record. A build before the flag skips it (a source >= 5). ENV2's settings are another field (WT_MX_ENV:
 * ATK HOLD DEC SUS REL MODE RSET and a byte kept 0, stock's AMP envelope's own records' values; env2_page.c).
 *
 * Heard (mx_eval, from the frame's evaluator call, csrc/modulation/hooks.S mod_eval): after stock's evaluator
 * 0x40137a06 has run every voice row's LFO1-3 and their stock routes, each row steps its two envelopes, then gets its
 * track's routes, the same arithmetic as stock's route 1 (0x40137d6a): cell += mac((depth - 0x4000) x 2, source),
 * clamped to 0..0x7f00. An LFO's output is the one stock's route 1 uses (state + 84, after the fade); an envelope's
 * is its level, 0..0x7fffffff (unipolar: a depth under 0x4000 moves the parameter down). A route into an LFO's own
 * controls (slots 1..24) is not offered: it would come after that LFO has read them (stock's DEST, and
 * csrc/modulation's cascade, still reach them).
 *
 * The envelopes (the User, 2026-11-12: ENV1 IS stock's AMP envelope, still on the amp and now also routable; ENV2 "a
 * clone of env1"): a ColdFire clone of stock's AMP envelope, which runs on the SHARC (section 7) and is not read from
 * there. One pair a voice, stepped once a frame (the DSP's block, 32 samples): ENV1 from the voice row's own AMP
 * cells (ATK 81, HOLD 82, DEC 83, SUS 84, REL 85, MODE 91, RSET 92: what the DSP is sent, LFOs and locks included),
 * ENV2 from the track's record, a trig's ENV2 locks over it (csrc/slides, kinds 3..8). Measured in Elektron's own DSP code (the SHARC runner, scripts/gen_matrix_env.py's
 * table): the attack is linear (ATK a length in samples), the decay and release geometric (a ratio a block), knob
 * by knob. MODE 1 (ADSR): attack, decay to SUS, at the note-off a release to 0. MODE 0 (AHD): attack, HOLD (127 until
 * the note-off), then a decay to 0; a note-off during the attack starts that decay, one during a timed hold is not
 * heard. A note-on with RSET 1 restarts from 0, with RSET 0 the attack goes on from the level reached.
 * The amp's sound is untouched: nothing here is sent to the DSP.
 *
 * Constant cost (the User's choice): every row steps both envelopes and runs all MX_SLOTS routes each frame; an unused
 * route adds 0 into a scratch row of ours instead of a cell, so a frame costs the same with no route as with every
 * route set.
 *
 * Read in the UI pass, never in the frame (mx_poll, from page.c wr_poll): when a record changed (wish_edits) or the
 * kit moved, each track's fields are read from its sound's record and laid out into the track's spare table, which
 * then becomes the live one. The frame reads only those tables. A voice's track is the kit sound it plays (stock
 * keeps the sound a voice plays at 0x800052a8, written with the voice's parameters by 0x4002549c; LFO4 keyed on it
 * on 1.11, measured on the instrument): a voice playing any other sound gets no routes, its envelopes at rest.
 */
#include "../wishes/wish.h"
#include "env_table.h"
#include "../include/sram_pool.h"
#include "../follow/fol.h"                    /* (2.2.0) the followers: FOL1, FOL2 (fol_rows) */
#define FOL_ROWS fol_rows
_Static_assert(FOL_ROW_W == 8u, "fol_rows: env_out's stride (EO_W), so a route's source offset holds for every voice");

typedef signed short s16;
typedef unsigned long mx_addr;          /* an address: 32 bits here, the host's width in the host tests */

/* (2026-11-30, cpu-fix; the User: "16") 16 route slots a voice, from 23: 8 LFO routes of the record (stock's three first
 * routes beside them, LFO1-3 sharing the 8), each envelope's 4. A record holding more (an older project: up to 15 LFO
 * routes) keeps them all (MX_REC: the buffers read the whole field and nothing rewrites it shorter); the frame hears
 * the first 8 of its LFO routes in the record's order, the rest are laid out nowhere (silent, still listed, still
 * saved) */
#define MX_LFO 8                        /* the record's LFO routes heard (stock's three first routes beside them) */
#define MX_ENVR 4                       /* each envelope's routes */
#define MX_SLOTS (MX_LFO + 2 * MX_ENVR) /* LFO routes 0..7, ENV1's 8..11, ENV2's 12..15 */
#define MX_REC 23                       /* the routes a record may hold (the 23-slot builds' most): read whole */
_Static_assert(MX_SLOTS % 2 == 0, "the frame's route loop: pairs");
#if defined(DN2_ROUTE8) || defined(DN2_ROUTE_PROBE)
#error "DN2_ROUTE8 / DN2_ROUTE_PROBE (A/B switches, off) are laid out for 23 slots: not updated to 16"
#endif
#define MX_SRCS 7                       /* LFO1, LFO2, LFO3, ENV1, ENV2, (2.2.0) FOL1, FOL2 (csrc/follow) */
#define MX_FOL 5u                       /* the followers: the LFOs' 8 routes, their level as ENV1's (no attenuverter) */
#define MX_E2_DEST 0xE0u                /* (2026-11-18, the User) ENV2's knobs as destinations: 0xE0 ATK, 0xE1 HOLD, 0xE2 DEC,
                                         * 0xE3 SUS, 0xE4 REL; (2026-11-20, the User) 0xE5 MODE, 0xE6 RSET, 0xE7 H (its
                                         * attenuverter): 0xE0 + the knob's K_ index. A route of the record only (never an
                                         * LFO's first route: DEST is a voice-row slot for stock); a build before skips them
                                         * (a slot over 100); ENV2 into its own knobs is refused (it would land after
                                         * ENV2 stepped). MODE and RSET are switches, read as ENV1 reads the AMP cells'
                                         * (the high byte not 0: ADSR, RSET on); RSET is read at a note-on only */
#define MX_E2_N 8u                      /* ATK HOLD DEC SUS REL MODE RSET H: ENV2's knob row, a cell each */
#define MX_INS_DEST 0xC0u               /* (2026-11-20, the User: scratch/mod-live-design.md C) the track's inserts' knobs as
                                         * destinations: 0xC0 + 7 j + i, slot j's K1..K6 (i 0..5) and MIX (i 6); a route
                                         * of the record only (never an LFO's first route); a build before skips them (a
                                         * slot over 100, not ENV2's). Each voice's cells sit in its ENV2 knob row after
                                         * ENV2's (MX_INS_CELL..): the track's SET copied in each frame (csrc/inserts
                                         * ins_cell), the routes added; mx_eval works out the offset of each track's
                                         * last-played voice for the group the inserts pack next (ins_moff) */
#define MX_INS_N 14u
#define MX_INS_CELL 8u
_Static_assert(MX_INS_DEST + MX_INS_N <= MX_E2_DEST && MX_INS_DEST > 100u, "the inserts' codes: above the voice row's slots, "
               "below ENV2's");
_Static_assert(MX_INS_CELL >= MX_E2_N && MX_INS_CELL + MX_INS_N <= 101u, "the inserts' cells after ENV2's in the knob row");
#define MX_F2_DEST 0xCEu                /* (2026-11-22, the User) FILTER 2's knobs as destinations: 0xCE + k, MODL MODE DRIV
                                         * KEY.T FREQ RES ENV MIX, 2026-11-25 ATK DEC SUS REL DEL, k 13 a pad (2026-11-26:
                                         * 0xCE TYPE, MODL's, retired: f2_frame takes it from the track, never from the
                                         * cells; 0xCF is G, MODE's, revived: FILTER 2's type's third knob, clamped per
                                         * type, csrc/filter2/f2.h; BASE WDTH BW.RT are no destination); a route
                                         * of the record only. Each voice's cells sit in its knob row after the inserts'
                                         * (MX_F2_CELL..): the voice's SET (its track's knobs, its trig's locks: f2_vrow)
                                         * written before the routes, read by f2_frame after them */
#define MX_F2_N 14u
#define MX_F2_CELL 22u
_Static_assert(MX_F2_DEST == MX_INS_DEST + MX_INS_N && MX_F2_DEST + MX_F2_N <= MX_E2_DEST,
               "FILTER 2's codes: after the inserts', below ENV2's");
_Static_assert(MX_F2_CELL == MX_INS_CELL + MX_INS_N && MX_F2_CELL + MX_F2_N <= 101u, "FILTER 2's cells after the inserts'");
#define MX_SP_DEST 0xDCu                /* (2026-11-25, the User) the VOICE menu's SPREAD (knob H) as a destination: a route of
                                         * the record only. Each voice's cell sits in its knob row after FILTER 2's
                                         * (MX_SP_CELL): its slot's track's live SPREAD (stock's byte, << 8) written before
                                         * the routes; after them mx_sp_val[v] holds the cell's high byte when a route moved
                                         * it, else -1, and stock's per-frame unison loop (0x4002736c) reads it through
                                         * spread.S sp_get in place of stock's getter 0x4002b16a (-1: stock's getter) */
#define MX_SP_CELL 36u
_Static_assert(MX_SP_DEST == MX_F2_DEST + MX_F2_N && MX_SP_DEST < MX_E2_DEST, "SPREAD's code: after FILTER 2's, below ENV2's");
_Static_assert(MX_SP_CELL == MX_F2_CELL + MX_F2_N && MX_SP_CELL < 101u, "SPREAD's cell after FILTER 2's in the knob row");
#define MX_SINK_CELL 37u                /* (2026-12-02, sram-p0) where an unused route adds 0: the voice's own knob row */
#define MX_ROW_CELLS SP_B_CELLS         /* (2026-12-02, sram-p0) a knob row's stride in cells (was 101, a voice row's) */
_Static_assert(MX_SINK_CELL == MX_SP_CELL + 1u && MX_SINK_CELL < MX_ROW_CELLS, "the sink after SPREAD in the knob row");
#define MX_MUTED 0x80u                  /* a source byte's flag: the route muted (adds 0, costs the same) */
#define MX_FIRST 0x40u                  /* with MX_MUTED: not a route but the mark "LFO l's first route (its DEST and DEP)
                                         * muted" (the DEST popup's NO, the User 2026-11-18); the slot and depth bytes
                                         * hold DEST and DEP as they were (never read). A build before it skips the
                                         * entry (a source >= 5), and plays DEST as stock does */
#define MX_TOP 0x7F00                   /* the evaluator's clamp (0x40137da2) */
#define MX_DEP_TOP 0x7FFE              /* DEP's top (records 83, 93, 103): a route's depth, as stock's */
#define MX_NONE 0x4000u                 /* a depth that adds nothing */
#define MX_MAGIC (0x4D580000u | (u32)sizeof(struct mx_state))   /* 'MX' and the state's size: MX_RAM is not cleared at
                                         * power-on and outlives a flash, so a build whose layout differs lays it out anew */
#define MX_PASS 1                       /* (2026-11-19) a first route's word for "DEP is its depth": lfo_fast then runs
                                         * stock's route 1 itself (a -2 x depth word is even, never 1) */
#define MX_HNONE 1                      /* e2_hm: no H lock (a cell is even, never 1) */
#define ENV_FULL 0x7FFFFFFF
#define ENV_REST 0x100                  /* a fall this close to 0 is over */
#define HOLD_GATE 0xFFFFFFFFu           /* HOLD 127: until the note-off */
enum { E_REST, E_ATK, E_HOLD, E_DEC, E_REL, E_FALL };   /* E_FALL: AHD's decay to 0 */
enum { K_ATK, K_HOLD, K_DEC, K_SUS, K_REL, K_MODE, K_RSET, K_H, K_N = 8 };   /* K_H: the knob row's 8th cell only */

/* (2026-12-02, cpusafe 3a: the DN2's profiles, worktrees/cpuhot-scratch/hotspots.md item 3) env_out's row is a voice's
 * own 32 bytes, 16-byte aligned: ENV1, ENV2, then each LFO's two words (W_OUT, W_X1) side by side, two cache lines a
 * voice for everything mx_eval and lfo_fast read and write there (was: the LFO state's 120 B stride, so that one source
 * offset fit every row from LFO_OUT(v); words 2, 3, 12, 13, 22, 23: three or four lines a voice, each a miss every
 * frame). The routes' sources are now byte offsets from the voice's env_out row (MX_SRCB eo), as DN2_ROUTE8's were;
 * lfo_fast finds its words at mx_eow + 32 v + 8 l. The same words, the same values: only where they sit. */
#define EO_W 8u                         /* env_out's s32 words a voice */
#ifdef MX_HOST
#ifndef MX_HOST_LFO_W
#define MX_HOST_LFO_W 30u                /* test/test_matrix_c.py: stock's LFO state stride (words) */
#endif
#define LFO_W MX_HOST_LFO_W
#define LFO_N 3u
#else
#define LFO_N (LFO_STRIDE / 40u)        /* the LFOs lfo_fast runs a voice: 3 */
_Static_assert(LFO_STRIDE % 4u == 0u, "the LFO state's stride: whole s32 words");
#endif
_Static_assert(LFO_N == 3u && 2u + 2u * LFO_N <= EO_W, "env_out's row: ENV1, ENV2 and three LFOs' two words");

#define W_OUT(l) (2u + 2u * (l))       /* (2026-11-19) env_out's row: LFO l's output x DEP, negated (lfo_fast) */
#define W_X1(l) (3u + 2u * (l))        /* ... and its first route's -2 x (depth - 0x4000) (mx_eval) */

#ifndef MX_HOST
#define OUT_B 0x800068E4u               /* the evaluator's first argument: row v's slot s at OUT_B + 34 + 202 v + 2 s */
#define VSOUND ((volatile u32 *)0x800052A8u)    /* the sound voice v plays */
#define KIT_POINTER (*(u8 *volatile *)0x800052A0u)
#define LFO_OUT(v) ((volatile u8 *)(SP_LFO + 4u + LFO_STRIDE * (u32)(v)))   /* LFO l at + 40 l: state + 84; (2026-12-02,
                                         * round 2 B) stock's live LFO state moved to on-chip SRAM (sram_pool.h SP_LFO) */
#define VTRACK ((volatile u32 *)0x80005308u)  /* (2026-11-25) the track voice slot v belongs to (stock's unison loop's
                                         * argument to its SPREAD getter) */
#define SP_LIVE(t) (*(volatile signed char *)(0x4028884Cu + 1036u * (u32)(t)))   /* track t's live SPREAD (getter 0x4002b16a) */
/* (LFO_LIVE, LFO_STRIDE: stock's live LFO state, 120 B a voice: cpage) */
#endif

#ifndef DN2_ROUTE8
struct mx_e {
    s32 cell;                           /* the cell's byte offset from the row's slot 0, or the scratch row's */
    s32 d1;                             /* (depth - 0x4000) x 2, as stock's route 1 takes DEP */
    s32 src;                            /* the source's byte offset from the row's LFO1 output */
};
#define E_D1(e) ((e)->d1)
#define E_SET(e, c, d, s) ((e)->cell = (c), (e)->d1 = (d), (e)->src = (s))
#else
/* (2026-11-21, the User's A/B: DN2_ROUTE8, off by default) a route in 8 bytes, the same values: a table 220 B in place
 * of 312 (14 cache lines in place of 20 a voice, every frame read from the DDR). d1 is always even and in
 * -0x7ffc..+0x8000 (dep 0 on an LFO: +0x8000, one past s16), so its half is kept (-0x3ffe..+0x4000) and the frame
 * doubles it (add.l: exact); the source is the offset from the voice's own env_out row (0..92: every source is a
 * word of that row, lfo + src_of == eo + the same word's offset, the same address) */
struct mx_e {
    s32 cell;                           /* as above */
    s16 h;                              /* d1 / 2 */
    s16 src;                            /* the source's byte offset from the voice's env_out row */
};
#define E_D1(e) (2 * (s32)(e)->h)
#define E_SET(e, c, d, s) ((e)->cell = (c), (e)->h = (s16)((d) / 2), (e)->src = (s16)(s))
#endif
struct mx_env {
    s32 level;                          /* 1.31, 0..full scale */
    u32 hold;                           /* samples of HOLD left (HOLD_GATE: until the note-off) */
    u8 stage, on, off, pad;             /* on, off: a note-on / note-off since the last frame */
};
struct mx_tab {
    struct mx_e e[MX_SLOTS];
    u8 env2[K_N - 1];                   /* ENV2's knobs (the record's, else stock's defaults) */
    u8 mute1;                           /* bit l: LFO l's first route muted (the record's MX_FIRST mark; mx_dmask) */
    u16 e2w[MX_E2_N];                   /* (2026-11-18) ENV2's ATK..REL as cells (knob << 8): the frame copies them into
                                         * each voice's knob row (a word a knob, no shifts); (2026-11-20) MODE, RSET (0 or
                                         * 0x100) and H (the knob, 0..127 = -64..+63, << 8) too: 16 bytes, nx1 on 4 */
    s32 nx1[3];                         /* (2026-11-19) each LFO's first route, -2 x (its own depth - 0x4000), the word
                                         * the frame gives each voice of this table (MX_PASS: DEP is the depth, stock's
                                         * route 1: a sound not converted, a sound lock, before the load's first pass) */
} __attribute__((aligned(4)));          /* (2026-11-18) the m68k ABI aligns an s32 at 2: the tables sat at +654, every
                                         * route's longs and env_out (+10026, the ENV routes' source) misaligned, two
                                         * bus accesses each on the ColdFire; now all of them on 4 */
/* (lfo4, 2026-12-06, the User: ENV 2 set OFF is a 4th LFO) a voice's 4th LFO, one 64-byte line of MX_RAM: lfo_fast's
 * last pass of the voice (hooks.S .Lf_lfo with 48(%sp) = -1, 2026-12-20; 3 before) keeps stock's 40-byte LFO state in st (offsets as stock's
 * 80..119(%a2)), reads its eight cells from p as stock reads a row's 68..82(%a4) (SPD MULT FADE DEST WAVE SPH MODE DEP;
 * DEST unused: the output is a matrix source, ENV2's) and leaves -out x DEP in out. mx_eval (mx_env2) fills p from
 * the voice's ENV2 knob cells after their routes (the LFO runs a frame behind its cells) and gives out to the routes
 * as ENV2's word when the track's ENV2 byte (record byte 6, RSET's) is 2 */
struct mx_l4 {
    u32 st[10];
    u16 p[8];
    s32 out;
    u32 pad;
};
_Static_assert(sizeof(struct mx_l4) == 64u, "hooks.S: the 4th LFO's block is 64 bytes (lsl #6)");
#define K_LFO4 2u                       /* the record's RSET byte: 0 reset off, 1 on, 2 OFF = the 4th LFO */
struct mx_state {
    u32 magic;
    u32 edits;                          /* wish_edits when the tables were last laid out */
    u32 kit;                            /* the kit they were laid out for */
    u32 compiles, frames;               /* the checks' */
    u32 ons, offs;                      /* note-ons and note-offs the envelopes saw (the checks) */
    u32 sound[16];                      /* the sound track t's table was laid out from */
    u32 live[16];                       /* track t's live table: 0 or 1 */
    struct mx_env env[16][2];           /* each voice's ENV1, ENV2 */
    u8 e2_lock[16][7];                  /* each voice's ENV2 locks from its last trig (K_ order), 0xff none (a row of
                                         * 7: 8 would be indexed at scale 8, which the ColdFire has not) */
    s32 e2_hm[16];                      /* (2026-11-19) each voice's ENV2 H lock from its last trig; (2026-11-20) as its
                                         * cell (the knob << 8: H is routable, its scale taken after the routes), MX_HNONE none */
    u16 e2_locked;                      /* bit v: voice v's last trig held an ENV2 lock (only those are merged) */
    struct mx_tab tab[16][2];
    struct mx_tab none;                 /* every route unused, the envelopes still */
    /* (2026-12-02, sram-p0) env_out (EO_W words a voice: ENV1 and ENV2's levels at [EO_W v], [EO_W v + 1], each LFO's
     * W_OUT and W_X1) and each track's live table moved to on-chip SRAM: EOUT and mk_tabs below. The scratch row (an
     * unused route's sink) and e2row (each voice's knob row: ENV2's knobs, the inserts', FILTER 2's, SPREAD; written
     * every frame before the routes add to them) became the frame's scratch in on-chip SRAM: KROW below */
    u16 iroute[16];                     /* (2026-11-20) track t's routes into its inserts' knobs: bit i, knob i (any source,
                                         * muted too: csrc/inserts ins_keep reads MIX's) */
    struct mx_l4 l4[16] __attribute__((aligned(16)));   /* (lfo4) the voices' 4th LFOs: cleared with the rest by mx_zero */
};
_Static_assert(__builtin_offsetof(struct mx_state, tab) % 4u == 0, "the route tables long-aligned");
_Static_assert(EO_W * 4u == 32u, "env_out's row: two cache lines");
/* (2026-12-02, sram-p0: docs/design/system/sram-pool.md 7.5, csrc/include/sram_pool.h) the frame's hottest DDR data in
 * on-chip SRAM: env_out (O) and each track's live route table. MX->tab[t][live[t]] stays the master (the UI pass lays
 * the spare table out there, as before); the commit window (every interrupt masked) copies it to its SRAM copy as it
 * makes it live, so the frame reads the same bytes from SRAM. (2026-12-02, round 2 B) the copies moved from O and P0
 * to the mode-keyed homes (mk_tabs, mk_poll: sram_pool.h MK), the envelopes, stock's LFO state, mx_sp_val, mx_dmask
 * and f2_tcell / ins_cell into O and P0 in their place. Like MX_RAM, O and P0 outlive a restart that keeps the RAM
 * (the tail is cleared at reset, O reloaded from the image): trusted only once mx_zero laid them out (mx_loaded). */
#ifdef MX_HOST                                                          /* test/test_matrix_c.py */
extern struct mx_state mx_host_state;
extern u16 mx_host_rows[];
extern u32 mx_host_kit, mx_host_vsound[16];
extern s32 mx_host_lfo[16 * LFO_W];
extern s32 mx_host_eo[16 * EO_W];
extern struct mx_tab mx_host_tl[16];
#define MX (&mx_host_state)
#define EOUT mx_host_eo
#define ENVS (mx_host_state.env)
#define SNDC (mx_host_state.sound)
u32 mx_host_mk_off = 0;                 /* (round 2 B) 1: the frame reads the DDR master tables (no home armed) */
extern u16 mx_host_krow[16 * MX_ROW_CELLS];
#define KROW mx_host_krow
#define OUT_B ((mx_addr)mx_host_rows)
#define VSOUND mx_host_vsound
#define LFO_OUT(v) ((volatile u8 *)(mx_host_lfo + LFO_W * (u32)(v)))
extern u32 mx_host_vtrack[16];
extern signed char mx_host_spread[16];
#define VTRACK mx_host_vtrack
#define SP_LIVE(t) mx_host_spread[t]
#else
#define MX ((struct mx_state *)MX_RAM)
#define EOUT ((s32 *)SP_EO)
#define KROW ((u16 *)SP_B)              /* (2026-12-02, sram-p0) the knob rows: the frame's scratch in F (sram_pool.h) */
/* (2026-12-02, round 2 B: docs/design/system/sram-pool-round2.md section 11) the envelopes and a copy of each track's
 * sound in the persistent pools (P0, O); struct mx_state keeps their place (its size, MX_MAGIC, the harnesses' offsets
 * unchanged), unused. The live tables' copies moved to the mode-keyed homes (mk_tabs below) */
#define ENVS ((struct mx_env (*)[2])SP_ENV)
#define SNDC ((volatile u32 *)SP_SND)
_Static_assert(sizeof(struct mx_tab) == SP_TAB_B, "sram_pool.h: a live table's bytes");
_Static_assert(sizeof(((struct mx_state *)0)->env) == 384u && sizeof(((struct mx_state *)0)->sound) == 64u,
               "sram_pool.h: SP_ENV's 384 B, SP_SND's 64 B");
_Static_assert(SP_LFO == 0x80001210u && SP_DMASK == 0x8000FCF0u && SP_SPV == 0x80001990u && LFO_STRIDE == 120u
               && LFO_STRIDE * 16u == SP_LFO_BYTES,
               "hooks.S LF_LIVE, mods_fast's lea, spread.S sp_get name these as numbers");
_Static_assert((MX_RAM & 15u) == 0u, "MX_RAM on a cache line: env_out's rows two lines each");
_Static_assert(sizeof(struct mx_state) <= MX_BYTES, "the matrix's tables fit MX_RAM");
#endif

u32 mx_compiles D_ = 0;

/* the tracks' first-route masks, LFO by LFO ([l][t]: LFO1's 16, LFO2's, LFO3's), then the sound each track's masks are
 * for ([3][t]): all ones, or 0 where track t's record marks LFO l's first route muted (MX_FIRST) AND the sound's DEST is
 * still the one the mark names (the mark belongs to the route it muted: a DEST moved from outside, by CC, Overbridge or
 * the plugin, plays; put back, it is muted again). MOD SETUP's pass ANDs each voice row's DEST cells, after its sources,
 * with the voice's track's masks (hooks.S mods_fast) when the voice plays that track's sound (a sound-locked voice is
 * not muted: the mark is the track's sound's): a muted first route is DEST none for the frame, its DEST and DEP kept
 * in the sound. The code's own data: all ones (nothing muted) from the load on, before any UI pass */
#define ONES 0xFFFFFFFFu
#define ONES16 ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES, ONES
#ifdef MX_HOST
u32 mx_dmask[4][16] D_ = {{ONES16}, {ONES16}, {ONES16}, {0}};
#else
#define mx_dmask (*(u32 (*)[4][16])SP_DMASK)   /* (2026-12-02, round 2 B) in P0 (sram_pool.h SP_DMASK): hooks.S mods_fast
                                         * reads it there; laid out as main's initializer at the load (sp2_home) */
#endif
static u8 mx_mslot[3][16] D_;                           /* the slot each mark names (0: no mark) */
static u32 mx_nmarks D_ = 0;                            /* marks laid out: the UI pass looks at their DESTs */
u32 mx_take_fails D_ = 0;                                /* (2026-12-17) mx_poll found the table locked (a track waits) */
static u32 mx_laid D_ = 0;                              /* the masks laid out since the code was loaded (MX_RAM's
                                                         * tables can outlive a load: these, the code's data, not) */
#define DEST_SLOT(l) (4u + 8u * (l))                    /* LFO l's DEST cell (the sound's: + 20 + 2 slot, high byte) */

static void mask_marks(u32 kit)                         /* each marked (l, t): muted while the sound's DEST is the mark's */
{
#ifdef MX_HOST
    (void)kit;                                          /* (the host tests have no sounds behind the kit's address) */
#else
    for (u32 l = 0; l < 3u; l++)
        for (u32 t = 0; t < 16u; t++)
            if (mx_mslot[l][t]) {
                const u8 *snd = (const u8 *)(kit + 52u + 1163u * t);
                mx_dmask[l][t] = snd[20u + 2u * DEST_SLOT(l)] == mx_mslot[l][t] ? 0u : 0xFFFFFFFFu;
            }
#endif
}
#undef ONES16
#undef ONES

/* (2026-12-02, sram-p0) a route's cell: a voice row's (its byte offset from slot 0: 50..200) or the voice's knob row's
 * (its byte offset in the row - SP_BK0: negative); the frame adds the knob row's base for a negative one */
static s32 e2_cell(u32 k)                               /* the knob row's cell K */
{
    return (s32)(2u * k) - SP_BK0;
}

static s32 none_cell(void)
{
    return e2_cell(MX_SINK_CELL);
}

static s32 src_of(u32 src)               /* (2026-11-19) LFO l: its output x DEP, negated (lfo_fast, W_OUT); (2026-12-02)
                                         * the byte offset from the voice's env_out row, in both layouts of a route */
{
    if (src >= MX_FOL)                  /* (2.2.0) a follower: its word in the voice's row of fol_rows (csrc/follow, the
                                         * same 32-byte stride as env_out's), as an offset from the voice's env_out row */
        return (s32)((const volatile u8 *)(FOL_ROWS + (src - MX_FOL)) - (const volatile u8 *)EOUT);
    return src < 3u ? (s32)(4u * W_OUT(src)) : (s32)(4u * (src - 3u));
}

/* (2026-11-19, the User: DEP is the LFO's global attenuverter, -64..+63 = -100..+100 %, +63 and above exactly 100 %;
 * docs/design/modulation/matrix.md "DEP: the attenuverter") the scale of a DEP cell A, as hooks.S lfo_fast takes it at stock's DEP read:
 * mx_atab[A >> 7] = -a << 17, a = A - 0x4000 to the table's step (128: exact at every knob step, 0x100), stock's own
 * DEP scale (Q14); 16384 from +63 (0x7f00) up (MOD SETUP's 0x8000.. too), -16383 at the bottom step (M stays in 32
 * bits). So mac(out, M) = floor(-out x a / 2^14): exactly -out at 100 % */
#define MXA_A(i) ((i) == 0 ? -16383 : ((i) << 7) >= 0x7F00 ? 16384 : ((i) << 7) - 0x4000)
#define MXA(i) ((s32)((u32)MXA_A(i) * 0xFFFE0000u))
#define MXA8(i) MXA(i), MXA(i + 1), MXA(i + 2), MXA(i + 3), MXA(i + 4), MXA(i + 5), MXA(i + 6), MXA(i + 7)
#define MXA64(i) MXA8(i), MXA8(i + 8), MXA8(i + 16), MXA8(i + 24), MXA8(i + 32), MXA8(i + 40), MXA8(i + 48), MXA8(i + 56)
const s32 mx_atab[512] = {MXA64(0), MXA64(64), MXA64(128), MXA64(192), MXA64(256), MXA64(320), MXA64(384), MXA64(448)};

s32 mx_m_of(u32 a)
{
    return mx_atab[(a & 0xFFFFu) >> 7];
}

/* our two words for each LFO, in the voice's env_out row: LFO l at words 2 + 2 l (the scaled output, -out x DEP,
 * written by lfo_fast) and 3 + 2 l (the first route's -2 x (depth - 0x4000), mx_eval); (2026-12-02, 3a) lfo_fast
 * reaches them at mx_eow + 32 v + 8 l (voice v = its %a5, LFO l = its 48(%sp)); was mx_kof, an offset from its LFO
 * state pointer when the rows had the LFO state's stride */
#ifndef MX_HOST
const u32 mx_eow = SP_EO + 4u * W_OUT(0);   /* (2026-12-02, sram-p0) env_out in SRAM (O) */
const u32 mx_l4b = MX_RAM + __builtin_offsetof(struct mx_state, l4);   /* (lfo4) hooks.S: the voices' 4th LFO blocks */
_Static_assert(MX_RAM + sizeof(struct mx_state) <= 0x80000000u && SP_LFO >= 0x80000000u,
               "hooks.S lfo_fast (cpucut2): the 4th LFO's state (MX_RAM) below 0x80000000, LFO 1-3's (SP_LFO) above: "
               "it tells them apart by %a2's sign");
#endif
_Static_assert(W_X1(0) == W_OUT(0) + 1u && W_OUT(1) - W_OUT(0) == 2u && EO_W == 8u,
               "lfo_fast: W_OUT(l) at mx_eow + 32 v + 8 l, W_X1(l) 4 bytes after it");
/* route K of TAB. (DN2_ROUTE8) its byte offset hidden from the compiler: an 8-byte stride is otherwise indexed with a
 * scale of 8, a 68020 mode the ColdFire cannot execute (csrc/lfo4/carry.c; scripts/check_coldfire.py) */
static inline struct mx_e *mx_ent(struct mx_tab *tab, u32 k)
{
    u32 off = (u32)sizeof(struct mx_e) * k;
#if defined(__m68k__) && defined(DN2_ROUTE8)
    __asm__("" : "+d"(off));
#endif
    return (struct mx_e *)(void *)((u8 *)tab->e + off);
}

static void lay_none(struct mx_tab *t)
{
    for (u32 k = 0; k < MX_SLOTS; k++)
        E_SET(mx_ent(t, k), none_cell(), 0, 0);
    for (u32 k = 0; k < K_N - 1u; k++)
        t->env2[k] = 0;
    for (u32 k = 0; k < MX_E2_N; k++)
        t->e2w[k] = 0;
    t->e2w[K_H] = 0x7F00;               /* H 100 % (+63), as before: the source exactly -level */
    t->mute1 = 0;
    for (u32 l = 0; l < 3u; l++)
        t->nx1[l] = MX_PASS;            /* a voice on another sound: DEP is its first route's depth, as stock's */
}

/* a record's routes (VAL, N bytes) and ENV2's knobs (ENV, EN bytes) -> TAB; -> the routes laid out. Anything out of
 * range is left unused; no ENV2 field: stock's AMP defaults (records 62..66, 73, 74: ATK 8, HOLD 127, DEC 32,
 * SUS 96, REL 24, ADSR, RSET on). */
u32 mx_lay(const u8 *val, int n, const u8 *env, int en, struct mx_tab *tab)
{
    static const u8 plain[K_N] = {8, 127, 32, 96, 24, 1, 1, 0};
    u32 lfo = 0, envs[2] = {0, 0};

    lay_none(tab);
    for (int at = 0; at + 4 <= n; at += 4) {
        u32 src = val[at] & ~MX_MUTED, slot = val[at + 1], dep = (u32)val[at + 2] << 8 | val[at + 3], k;
        if ((val[at] & (MX_MUTED | MX_FIRST)) == (MX_MUTED | MX_FIRST)) {
            if ((src & ~MX_FIRST) < 3u)         /* LFO l's first route muted: its DEST is not a route of ours */
                tab->mute1 |= (u8)(1u << (src & ~MX_FIRST));
            continue;
        }
        int e2 = slot >= MX_E2_DEST && slot < MX_E2_DEST + MX_E2_N;
        int ins = slot >= MX_INS_DEST && slot < MX_INS_DEST + MX_INS_N;
        int f2 = slot >= MX_F2_DEST && slot < MX_F2_DEST + MX_F2_N;
        int sp = slot == MX_SP_DEST;
        if (src >= MX_SRCS || (!e2 && !ins && !f2 && !sp && (slot < 25u || slot > 100u)) || (e2 && src == 4u))
            continue;
        if (src < 3u || src >= MX_FOL) {
            if (lfo >= MX_LFO)
                continue;
            k = lfo++;
        } else {
            if (envs[src - 3u] >= MX_ENVR)
                continue;
            k = MX_LFO + MX_ENVR * (src - 3u) + envs[src - 3u]++;
        }
        if (dep > MX_DEP_TOP)
            dep = MX_DEP_TOP;
        if (val[at] & MX_MUTED)
            dep = MX_NONE;
        s32 d1 = ((s32)dep - (s32)MX_NONE) * 2;
        if (src != 3u && src < MX_FOL)  /* (2026-11-19) LFO1-3 and ENV2 are heard through their attenuverter: their
                                         * source is -level x DEP (H), so the depth is laid negated: the product is
                                         * stock's route 1's, bit for bit, at 100 % */
            d1 = -d1;
        E_SET(mx_ent(tab, k), e2 ? e2_cell(slot - MX_E2_DEST) : ins ? e2_cell(MX_INS_CELL + slot - MX_INS_DEST)
              : f2 ? e2_cell(MX_F2_CELL + slot - MX_F2_DEST) : sp ? e2_cell(MX_SP_CELL) : (s32)(2u * slot),
              d1, src_of(src));
    }
    if (en < (int)K_N)
        env = plain;
    const u32 l4 = env[K_RSET] == K_LFO4;                /* (lfo4) ENV2 OFF: its knobs are the 4th LFO's cells */
    for (u32 k = 0; k < K_N - 1u; k++)
        tab->env2[k] = (u8)(k == K_RSET ? (l4 ? K_LFO4 : env[k] != 0)
                            : k == K_MODE && !l4 ? env[k] != 0 : env[k] > 127u ? 127u : env[k]);
    for (u32 k = 0; k < K_H; k++)
        tab->e2w[k] = (u16)(tab->env2[k] << 8);
    tab->e2w[K_H] = (u16)((127u - (env[K_N - 1] > 127u ? 127u : env[K_N - 1])) << 8);   /* H: byte 7 is 127 - knob */
    return lfo + envs[0] + envs[1];
}

/* (2026-11-19) each LFO's first route's own depth into TAB: the record's WT_MX_LFO field (F, FN bytes: LFO1-3 each
 * {u16 DEP as saved, u16 the first route's depth}), on a sound that is converted (CONV: its DEP is the attenuverter,
 * atten.c); any other: MX_PASS (DEP is the depth, stock's route 1) */
void mx_lay_first(const u8 *f, int fn, int conv, struct mx_tab *tab)
{
    for (u32 l = 0; l < 3u; l++) {
        if (!conv || fn < (int)(4u * l + 4u)) {
            tab->nx1[l] = MX_PASS;
            continue;
        }
        u32 d = (u32)f[4u * l + 2u] << 8 | f[4u * l + 3u];
        tab->nx1[l] = -2 * ((s32)(d > MX_DEP_TOP ? MX_DEP_TOP : d) - (s32)MX_NONE);
    }
}

/* (2026-11-18) MX_RAM outlives a restart that keeps the RAM (its magic too): the tables, the envelopes and the locks
 * are trusted only once this load's first UI pass has cleared them (code data, 0 after every load): before it the
 * frame adds no route, as at power-on, instead of the last run's routes onto whatever the new load plays */
u32 mx_loaded D_ = 0;                   /* (the host tests and the emulator set it back to 0: a new load) */

static void mx_seed_out(void);

/* (2026-12-02, sram-p0) the guards of O and P0 (sram_pool.h): written at mx_zero, checked every UI pass; a word
 * found changed counts in sp_bad (the first changed address in sp_bad_at) and is written back. Nothing of stock's
 * should ever write there (the gate's srampool step); a count here is the DN2's own evidence that something did */
u32 sp_bad D_ = 0, sp_bad_at D_ = 0;
#ifdef MX_HOST
u32 mx_host_guard[12];
#define SP_GW(i) (&mx_host_guard[4u * (i)])
#else
#define SP_GW(i) ((volatile u32 *)((i) == 0u ? SP_O_GUARD : (i) == 1u ? SP_P0_GUARD : SP_P0_GUARD2))
#endif
static void sp_guards(void)
{
    for (u32 i = 0; i < 3u; i++)
        for (u32 k = 0; k < 4u; k++)
            SP_GW(i)[k] = SP_GUARD;
}

static void sp_check(void)
{
    for (u32 i = 0; i < 3u; i++)
        for (u32 k = 0; k < 4u; k++)
            if (SP_GW(i)[k] != SP_GUARD) {
                if (!sp_bad)
                    sp_bad_at = (u32)(mx_addr)&SP_GW(i)[k];
                sp_bad++;
                SP_GW(i)[k] = SP_GUARD;
            }
}

/* (2026-12-02, round 2 B: csrc/include/sram_pool.h MK, docs/design/system/sram-pool-round2.md section 11) each
 * track's live route table, a copy of MX->tab[t][MX->live[t]], in the USB area's part the current USB mode leaves
 * free (home A in mode 6, B in modes 5 and 2). mk_arm (DDR, 0 at every load) is the token of the mode the home was
 * armed for, mk_home its address; the frame (mk_tabs, once at its start) uses the home only when mk_arm and the home's
 * own first word are both the token of the mode word it reads; else the DDR masters. Stock's USB setups clear the
 * whole area upwards (the token first), so a cleared home falls back by itself, and a mode change by the token. */
#ifndef MX_HOST
#define MODE_W (*(volatile u32 *)USB_MODE_WORD)
#define MK_COPYING 0x4D4B4350u          /* 'MKCP': the home being copied in (mk_poll) */
u32 mk_arm D_ = 0, mk_home D_ = 0;
u32 mk_arms D_ = 0, mk_aborts D_ = 0, mk_drops D_ = 0, mk_bad D_ = 0, mk_bad_at D_ = 0, mk_chk D_ = 0;

static inline const u8 *mk_tabs(void)
{
    const u32 tok = MK_TOK(MODE_W);
    return mk_arm == tok && *(volatile u32 *)mk_home == tok ? (const u8 *)(mk_home + SP_MK_TABS) : 0;
}
#else
static inline const u8 *mk_tabs(void)
{
    return mx_host_mk_off ? 0 : (const u8 *)(const void *)mx_host_tl;
}
#endif


static void mx_zero(void)
{
    mx_loaded = 1;
    s32 keep[16][LFO_N];                /* (2026-11-19) lfo_fast's words (each LFO's output x DEP): LFO4's kept */
    for (u32 v = 0; v < 16u; v++)
        for (u32 l = 0; l < LFO_N; l++)
            keep[v][l] = EOUT[EO_W * v + W_OUT(l)];
    u32 *w = (u32 *)MX;
    for (u32 k = 0; k < sizeof(struct mx_state) / 4; k++)
        w[k] = 0;                       /* (the magic first: no frame reads a table or env_out until it is set again) */
    for (u32 k = 0; k < 16u * EO_W; k++)
        EOUT[k] = 0;                    /* (2026-12-02, sram-p0) env_out in SRAM, cleared as when it was in MX_RAM */
    for (u32 v = 0; v < 16u; v++)
        for (u32 l = 0; l < LFO_N; l++)
            EOUT[EO_W * v + W_OUT(l)] = keep[v][l];
    mx_seed_out();
    for (u32 v = 0; v < 16u; v++) {
        for (u32 j = 0; j < 7u; j++)
            MX->e2_lock[v][j] = 0xFF;
        MX->e2_hm[v] = MX_HNONE;
    }
    lay_none(&MX->none);
    for (u32 t = 0; t < 16; t++) {
        lay_none(&MX->tab[t][0]);
        lay_none(&MX->tab[t][1]);
#ifdef MX_HOST
        lay_none(&mx_host_tl[t]);       /* (the host's model of an armed home) */
#endif
    }
#ifndef MX_HOST
    {   /* (2026-12-02, round 2 B) the envelopes and the sounds' copy in SRAM, cleared as when they were in MX_RAM; no
         * home is used until mk_poll copies the tables in again (the homes themselves are not written here: only the
         * current mode's is free) */
        u32 *ew = (u32 *)(void *)ENVS;
        for (u32 k = 0; k < 384u / 4u; k++)
            ew[k] = 0;
        for (u32 t = 0; t < 16u; t++)
            SNDC[t] = 0;
        mk_arm = 0;
    }
#endif
    sp_guards();
    MX->edits = wish_edits - 1u;        /* the first pass lays everything out */
    MX->magic = MX_MAGIC;
}

int mxa_convert(u32 t, u32 sound);     /* atten.c (the host tests: their own) */
void mxa_moved(void);
#ifndef MX_HOST
u32 mxa_commit(u32 t, u32 sound);

static inline u32 mx_irq_off(void)      /* (csrc/devtest/devtest.c irq_off: the UI task runs in supervisor mode) */
{
    u32 sr;
    __asm__ volatile ("move.w %%sr, %0\n\tmove.w #0x2700, %%sr" : "=d"(sr) : : "memory");
    return sr;
}

static inline void mx_irq_restore(u32 sr)
{
    __asm__ volatile ("move.w %0, %%sr" : : "d"(sr) : "memory");
}

/* (2026-12-02, round 2 B) the data moved to the persistent pools that a load must find as main's code data had it:
 * stock's live LFO state (its block 0x44640c18 copied in: zero after a reset, as stock's BSS clear leaves it, and the
 * running state in the emulator's snapshots), mx_dmask (main's initializer), mx_sp_val (-1), f2_tcell (zero, as main's
 * .data). Once a load, every interrupt masked, before the first reader or writer: the frame's first call (cascade.c
 * mc_zero, before the LFO evaluator), the UI pass (mx_poll) or FILTER 2's first write (f2.c f2_poll), whichever comes
 * first. (ins_cell: zeroed by ins.c's own first init, which the frame's order 2 runs before any reader) */
u32 sp2_homed D_ = 0;

void sp2_home(void)
{
    if (sp2_homed)
        return;
    u32 sr = mx_irq_off();
    if (!sp2_homed) {
        const volatile u32 *a = (const volatile u32 *)LFO_LIVE;
        volatile u32 *d = (volatile u32 *)SP_LFO;
        for (u32 k = 0; k < SP_LFO_BYTES / 4u; k++)
            d[k] = a[k];
        for (u32 l = 0; l < 4u; l++)
            for (u32 t = 0; t < 16u; t++)
                mx_dmask[l][t] = l < 3u ? 0xFFFFFFFFu : 0u;
        for (u32 v = 0; v < 16u; v++)
            ((volatile s32 *)SP_SPV)[v] = -1;
        volatile u32 *f = (volatile u32 *)SP_F2T;
        for (u32 k = 0; k < 476u / 4u; k++)
            f[k] = 0;
        sp2_homed = 1;
    }
    mx_irq_restore(sr);
}
#endif

static s32 mx_scaled(u32 v, u32 l);

static void mx_x1_words(void);

/* (2026-12-02, sram-p0) track T's live table into its SRAM copy: with every interrupt masked (mx_poll's commit
 * window), so no frame reads a half-copied table */
static void mx_tcopy(u32 t, const struct mx_tab *src)
{
    const u8 *mk = mk_tabs();           /* (2026-12-02, round 2 B) the armed home's copy; none armed: mk_poll copies it in */
    if (!mk)
        return;
    const u32 *a = (const u32 *)(const void *)src;
    u32 *d = (u32 *)(void *)(mk + SP_TAB_B * t);
    for (u32 k = 0; k < SP_TAB_B / 4u; k++)
        d[k] = a[k];
}

#ifndef MX_HOST
/* (2026-12-02, round 2 B) the UI pass's side of the homes: a home armed for another mode (or cleared) is dropped; the
 * current mode's home is copied in from the DDR masters, one table at a time with every interrupt masked, each only
 * while the mode word is still the one it started for and the home's "copying" mark is intact (a USB setup's clear
 * zeroes it: the copy stops, nothing more is written), then armed; an armed home is compared with the masters, one
 * table a pass (a difference: disarmed, counted in mk_bad, copied in again at the next pass) */
static void mk_poll(void)
{
    const u32 mode = MODE_W;
    if (mk_arm) {
        u32 sr = mx_irq_off();
        if (mk_arm != MK_TOK(MODE_W) || *(volatile u32 *)mk_home != mk_arm) {
            mk_arm = 0;
            mk_drops++;
        }
        mx_irq_restore(sr);
    }
#if DN2_OB_RING12
    const u32 home = mode == 6u ? SP_MK_A : mode == 5u || mode == 2u ? SP_MK_B : 0u;
#else
    const u32 home = mode == 5u || mode == 2u ? SP_MK_B : 0u;   /* (stock's ring of 16: no room in mode 6) */
#endif
    if (!home)
        return;
    volatile u32 *h = (volatile u32 *)home;
    const u32 tok = MK_TOK(mode);
    if (mk_arm == tok) {
        const u32 t = mk_chk++ & 15u;
        const u32 *m = (const u32 *)(const void *)&MX->tab[t][MX->live[t] & 1u];
        const volatile u32 *c = h + (SP_MK_TABS + SP_TAB_B * t) / 4u;
        u32 sr = mx_irq_off();
        if (mk_arm == tok && h[0] == tok)
            for (u32 k = 0; k < SP_TAB_B / 4u; k++)
                if (c[k] != m[k]) {
                    if (!mk_bad)
                        mk_bad_at = (u32)&c[k];
                    mk_bad++;
                    mk_arm = 0;
                    if (MODE_W == mode)
                        h[0] = 0;       /* (the home is this mode's: free to write) */
                    break;
                }
        mx_irq_restore(sr);
        return;
    }
    u32 sr = mx_irq_off();
    if (MODE_W != mode) {
        mx_irq_restore(sr);
        mk_aborts++;
        return;
    }
    h[0] = MK_COPYING;
    h[1] = h[2] = h[3] = 0;
    mx_irq_restore(sr);
    for (u32 t = 0; t < 16u; t++) {
        const u32 *a = (const u32 *)(const void *)&MX->tab[t][MX->live[t] & 1u];
        volatile u32 *d = h + (SP_MK_TABS + SP_TAB_B * t) / 4u;
        sr = mx_irq_off();
        if (MODE_W != mode || h[0] != MK_COPYING) {
            mx_irq_restore(sr);
            mk_aborts++;
            return;
        }
        for (u32 k = 0; k < SP_TAB_B / 4u; k++)
            d[k] = a[k];
        mx_irq_restore(sr);
    }
    sr = mx_irq_off();
    if (MODE_W == mode && h[0] == MK_COPYING) {
        mk_home = home;
        h[0] = tok;
        mk_arm = tok;
        mk_arms++;
    } else
        mk_aborts++;
    mx_irq_restore(sr);
}
#endif

/* the UI pass: each track's table laid out again when any record changed or the kit moved */
void mx_poll(void)
{
    u8 buf[4 * (MX_REC + 3)], env[8];     /* the routes and the three LFOs' first-route marks (a whole record) */
    u8 first[12];                       /* (2026-11-19) WT_MX_LFO: LFO1-3 {DEP as saved, the first route's depth} */
    u32 kit, edits;

#ifndef MX_HOST
    sp2_home();                         /* (2026-12-02, round 2 B) before the frame's first call, if this pass is first */
#endif
    if (MX->magic != MX_MAGIC || !mx_loaded)
        mx_zero();
    sp_check();
#ifndef MX_HOST
    mk_poll();                          /* (2026-12-02, round 2 B) the live tables' home for this USB mode */
    mxa_moved();                        /* (2026-11-19) converted sounds copied out of the kit: stored (atten.c) */
#endif
#ifdef MX_HOST
    kit = mx_host_kit;
#else
    kit = (u32)KIT_POINTER;
#endif
    edits = wish_edits;
    if (kit && mx_nmarks && kit == MX->kit)
        mask_marks(kit);                /* every pass while a mark is laid out: a DEST moved from outside is seen */
    if (!kit || wish_newing || (edits == MX->edits && kit == MX->kit && mx_laid))
        return;                         /* (wish_newing: the sounds are half written, 2026-12-18) */
    mx_laid = 1;
    MX->edits = edits;                  /* first: a change meanwhile is seen at the next pass */
    MX->kit = kit;
    for (u32 t = 0; t < 16; t++) {
        u32 sound = kit + 52u + 1163u * t, spare = MX->live[t] ^ 1u;
        int n = wish_get(sound, WT_MX_ROUTES, buf, sizeof buf);
        if (n > (int)sizeof buf)
            n = (int)sizeof buf;        /* (wish_get gives the field's length: never read past what it copied) */
        int en = wish_get(sound, WT_MX_ENV, env, sizeof env);
        mx_lay(buf, n, env, en, &MX->tab[t][spare]);
        int conv = mxa_convert(t, sound);               /* (2026-11-19) atten.c: DEP the attenuverter, its first
                                                         * route's depth in the record (an old sound converted now) */
        mx_lay_first(first, wish_get(sound, WT_MX_LFO, first, sizeof first), conv, &MX->tab[t][spare]);
        for (u32 l = 0; l < 3u; l++) {                  /* the marks' slots (matrix.c MX_FIRST; routes.c) */
            mx_mslot[l][t] = 0;
            mx_dmask[l][t] = 0xFFFFFFFFu;
        }
        u32 ir = 0;
        for (int at = 0; at + 4 <= n; at += 4) {
            if ((buf[at] & (MX_MUTED | MX_FIRST)) == (MX_MUTED | MX_FIRST) && (buf[at] & 3u) < 3u && buf[at + 1])
                mx_mslot[buf[at] & 3u][t] = buf[at + 1];
            else if ((buf[at] & ~MX_MUTED) < MX_SRCS && buf[at + 1] >= MX_INS_DEST && buf[at + 1] < MX_INS_DEST + MX_INS_N)
                ir |= 1u << (buf[at + 1] - MX_INS_DEST);
        }
        MX->iroute[t] = (u16)ir;
#ifndef MX_HOST
        {
            extern void mxs_lay(u32 t, u32 sound);      /* (2026-11-21) MOD SETUP's muted entries (setup.c) */
            mxs_lay(t, sound);
        }
#endif
        mx_dmask[3][t] = sound;
#ifdef MX_HOST
        MX->live[t] = spare;            /* the frame takes the new table from its next row */
        MX->sound[t] = sound;
        mx_tcopy(t, &MX->tab[t][spare]);
#else
        /* (2026-11-21) the new table and a conversion staged for its sound (atten.c mxa_commit: DEP the attenuverter,
         * the voices' rows settled on it) go live in one step, every interrupt masked, under the table's lock: no
         * frame sees the converted DEP with stock's route 1 or the new first-route depth with the old DEP. The voices
         * playing the sound get their first routes' words and, for each LFO whose DEP moved, the scaled output as
         * lfo_fast works it out at the LFO's turn (a held half-rate output would keep the old DEP's scale for a frame).
         * The lock held elsewhere (a copy in another task): this track waits for the next pass, as it was */
        if (!wish_take()) {
            mx_take_fails++;            /* (2026-12-17, lanezero) its own count (wish_reentered counts every caller) */
            mx_laid = 0;                /* every track laid out again at the next pass */
            continue;
        }
        u32 sr = mx_irq_off();
        u32 moved = conv ? mxa_commit(t, sound) : 0;
        if (moved == 0xFFFFFFFFu) {     /* (atten.c MXA_FAIL) not converted after all: DEP is still the depth */
            moved = 0;
            for (u32 l = 0; l < 3u; l++)
                MX->tab[t][spare].nx1[l] = MX_PASS;
            mx_laid = 0;
        }
        MX->live[t] = spare;            /* the frame takes the new table from its next row */
        MX->sound[t] = sound;
        SNDC[t] = sound;                /* (2026-12-02, round 2 B) the frame's copy (O) */
        const struct mx_tab *nt = &MX->tab[t][spare];
        mx_tcopy(t, nt);                /* (2026-12-02, sram-p0) its SRAM copy, the one the frame reads (57 longs) */
        for (u32 v = 0; v < 16u; v++)
            if (VSOUND[v] == sound)
                for (u32 l = 0; l < 3u; l++) {
                    EOUT[EO_W * v + W_X1(l)] = nt->nx1[l];
                    if (moved & (1u << l))
                        EOUT[EO_W * v + W_OUT(l)] = mx_scaled(v, l);
                }
        mx_irq_restore(sr);
        wish_give();
#endif
    }
    mx_nmarks = 0;
    for (u32 l = 0; l < 3u; l++)
        for (u32 t = 0; t < 16u; t++)
            mx_nmarks += mx_mslot[l][t] != 0;
    mask_marks(kit);
    MX->compiles++;
    mx_compiles++;
    mx_x1_words();                      /* (2026-11-19) the first routes' words now, as mx_eval writes them each frame */
}

/* the lock applier's trig on voice V (csrc/slides sl_apply): its ENV2 locks (ATK DEC SUS REL MODE RSET H HOLD, slides'
 * kinds 3..10, 0xffff none; E2 0: none), which ENV2 takes in place of the record's knobs until the voice's next trig */
void mx_env2_locks(u32 v, const u16 *e2)
{
    static const u8 KNOB[6] = {K_ATK, K_DEC, K_SUS, K_REL, K_MODE, K_RSET};
    if (MX->magic != MX_MAGIC || !mx_loaded || v > 15u)
        return;
    u32 any = 0;
    for (u32 j = 0; j < 6u; j++) {
        u8 x = (u8)(!e2 || e2[j] > 127u ? 0xFFu : e2[j]);
        MX->e2_lock[v][KNOB[j]] = x;
        any |= x != 0xFFu;
    }
    u32 h = e2 ? e2[6] : 0xFFFFu;       /* (2026-11-19) H, ENV2's attenuverter: the knob 0..127 (slides' 7th kind) */
    MX->e2_hm[v] = h > 127u ? MX_HNONE : (s32)(h << 8);
    any |= h <= 127u;
    u8 hold = (u8)(!e2 || e2[7] > 127u ? 0xFFu : e2[7]);   /* (2026-11-20, the User) HOLD, lockable: slides' 8th kind */
    MX->e2_lock[v][K_HOLD] = hold;
    any |= hold != 0xFFu;
    MX->e2_locked = (u16)(any ? MX->e2_locked | 1u << v : MX->e2_locked & ~(1u << v));
}

/* a note-on on voice V (the frame, csrc/hold hold_len): its envelopes start at the frame's step */
void mx_env_on(u32 v)
{
    if (MX->magic != MX_MAGIC || !mx_loaded || v > 15u)
        return;
    ENVS[v][0].on = ENVS[v][1].on = 1;
    ENVS[v][0].off = ENVS[v][1].off = 0;
    MX->ons++;
}

/* the frame's note-off word (bit v: voice v's note ends; csrc/hold hold_final): heard at the frame's step */
void mx_env_off(u32 bits)
{
    if (MX->magic != MX_MAGIC || !mx_loaded || !(bits & 0xFFFFu))
        return;
    for (u32 v = 0; v < 16u; v++, bits >>= 1)
        if (bits & 1u)
            ENVS[v][0].off = ENVS[v][1].off = 1;
    MX->offs++;
}

static inline s32 mx_mac(s32 a, s32 b)
{
#ifdef __m68k__
    s32 r;
    __asm__ volatile ("mac.l %1,%2,%%acc0\n\tmovclr.l %%acc0,%0" : "=d"(r) : "d"(a), "d"(b));
    return r;
#else
    return (s32)(((long long)a * b) >> 31);         /* the host's model of the frame's fractional MACSR */
#endif
}

/* (2026-11-19) this load's first UI pass: each voice's LFO1-3 word (its output x DEP, negated) worked out now, as
 * lfo_fast does at the LFO's step, from its output and its row's DEP cell: a held output (half-rate LFOs, not its
 * voice's turn) is heard at its DEP from the first frame, not at the last run's */
static s32 mx_scaled(u32 v, u32 l)      /* voice V's LFO L: its output x its row's DEP cell, negated (lfo_fast's) */
{
    s32 out = *(volatile s32 *)(LFO_OUT(v) + 40u * l);
    u32 dep = ((volatile u16 *)(OUT_B + 34u + 202u * v))[8u + 8u * l];
    return mx_mac(out, mx_m_of(dep));
}

static void mx_seed_out(void)
{
    for (u32 v = 0; v < 16u; v++)
        for (u32 l = 0; l < 3u; l++)
            EOUT[EO_W * v + W_OUT(l)] = mx_scaled(v, l);
}

/* D after N samples of a geometric fall at R a sample (the rest of the block after the attack ends inside it) */
static s32 fall_samples(s32 d, s32 r, u32 n)
{
    for (; n >= 4u; n -= 4u) {                          /* four samples a pass (2026-11-17, the worst frame: every
                                                         * voice's attack ending at once): the same MACs in order */
        d = mx_mac(d, r);
        d = mx_mac(d, r);
        d = mx_mac(d, r);
        d = mx_mac(d, r);
    }
    while (n--)
        d = mx_mac(d, r);
    return d;
}

/* one frame of one envelope, its knobs K (0..127; MODE, RSET 0 / 1); -> its level. (2026-11-18) inlined into
 * mx_eval's voice loop, once for each envelope: the same steps, no call */
/* (2026-11-18) the knobs ATK HOLD DEC SUS REL read where they are, as the high bytes of five consecutive cells (ENV1:
 * the voice row's 81..85, clamped to 127 as before; ENV2: its knob row), each when its stage needs it; MODE and RSET
 * given (0 / 1). No copy of the knobs into an array (the stack) */
#ifdef __m68k__
#define ENV_HI(p, j) (((const u8 *)(p))[2u * (j)])                 /* a cell's high byte: big-endian (no write meets
                                                                     * them while an envelope steps) */
#else
#define ENV_HI(p, j) ((u32)(((const u16 *)(p))[j] >> 8))
#endif
#define EK(j) (clamp ? (ENV_HI(kc, j) > 127u ? 127u : (u32)ENV_HI(kc, j)) : (u32)ENV_HI(kc, j))
static inline __attribute__((always_inline)) s32 env_step(struct mx_env *e, const void *kc, const u32 clamp, u32 mode,
                                                          u32 rset)
{
    s32 x = e->level, s = (s32)ENV_ATK_S[EK(K_ATK)];
    s32 inc = s >= ENV_FULL / 32 ? ENV_FULL : s << 5;  /* a block's step (an attack inside one block: full scale) */
    int ahd = !mode;

    if (e->on) {                                        /* RSET: from 0, half a sample's step in; else on from the
                                                         * level reached (0 at rest), as the DSP does */
        e->on = 0;
        if (rset)
            x = s >> 1;
        e->stage = E_ATK;
    }
    if (e->off) {
        e->off = 0;
        /* (2026-11-20) E_DEC under AHD: only when MODE moved from ADSR during the note (a route or a lock into MODE);
         * the note-off then falls as AHD's would, instead of holding SUS until the next note (not measured on the DSP) */
        if (ahd ? (e->stage == E_ATK || e->stage == E_DEC || (e->stage == E_HOLD && ENV_HOLD[EK(K_HOLD)] == HOLD_GATE))
                : e->stage != E_REST)
            e->stage = ahd ? E_FALL : E_REL;
    }
    switch (e->stage) {
    case E_ATK:
        if (x >= ENV_FULL - inc) {                      /* full scale inside this block: the samples after it go
                                                         * on into the next stage, as the DSP's do */
            u32 used = s == ENV_FULL ? 0u : ((u32)(ENV_FULL - x) + (u32)s - 1u) / (u32)s;   /* ATK 0: none */
            u32 rest = used < 32u ? 32u - used : 0u;
            s32 sus = (s32)(EK(K_SUS) * (ENV_FULL / 127u)), r = (s32)ENV_DEC_S[EK(K_DEC)];
            x = ENV_FULL;
            if (ahd) {                                  /* AHD: the hold counts from that sample (e->hold: the samples
                                                         * held so far, as the DSP's own counter; scripts/measure_amp_hold.py) */
                u32 h = ENV_HOLD[EK(K_HOLD)];
                e->hold = rest;
                e->stage = E_HOLD;
                if (h != HOLD_GATE && rest > h) {
                    x = fall_samples(x, r, rest - h);
                    e->hold = 0;
                    e->stage = E_FALL;
                }
            } else {
                e->stage = E_DEC;
                x = sus + fall_samples(x - sus, r, rest);
            }
        } else
            x += inc;
        break;
    case E_HOLD: {                                      /* (2026-11-18) the samples held so far against HOLD's length NOW,
                                                         * as the DSP compares its counter every sample: a HOLD moved by a
                                                         * route or a lock during the hold is heard at once */
        u32 h = ENV_HOLD[EK(K_HOLD)];
        if (h == HOLD_GATE || e->hold + 32u <= h) {
            if (e->hold < 0xFFFFFF00u)
                e->hold += 32u;
        } else {                                        /* it runs out inside this block (or has already): the rest falls */
            x = fall_samples(x, (s32)ENV_DEC_S[EK(K_DEC)], e->hold >= h ? 32u : e->hold + 32u - h);
            e->hold = 0;
            e->stage = E_FALL;
        }
        break;
    }
    case E_DEC: {
        s32 sus = (s32)(EK(K_SUS) * (ENV_FULL / 127u));
        x = sus + mx_mac(x - sus, (s32)ENV_DEC[EK(K_DEC)]);
        break;
    }
    case E_REL:
    case E_FALL:
        x = mx_mac(x, (s32)(e->stage == E_REL ? ENV_REL[EK(K_REL)] : ENV_DEC[EK(K_DEC)]));
        if (x < ENV_REST) {
            x = 0;
            e->stage = E_REST;
        }
        break;
    case E_REST:                                        /* (listed: the six stages one table jump) */
    default:
        x = 0;
    }
    e->level = x;
    return x;
}
#undef EK

/* a source's value on voice V now (the routes popup's moving bar): LFO1-3's output, ENV1's and ENV2's level, 1.31 */
int mx_route_level(u32 v, u32 src)
{
    if (MX->magic != MX_MAGIC || !mx_loaded || v > 15u || src >= MX_SRCS)
        return 0;
    if (src >= MX_FOL)                  /* (2.2.0) a follower's level, as ENV1's */
        return FOL_ROWS[FOL_ROW_W * v + (src - MX_FOL)];
    if (src == 3u)
        return EOUT[EO_W * v];
    s32 x = EOUT[EO_W * v + (src < 3u ? W_OUT(src) : 1u)];   /* (2026-11-19) as heard: x DEP (H), negated */
    return x == (s32)0x80000000u ? 0x7FFFFFFF : -x;
}

/* (2026-11-20) csrc/inserts' UI pass: track T's routes into its inserts' knobs (bit i, MX_INS_DEST + i), 0 none */
u32 mx_ins_routes(u32 t)
{
    if (MX->magic != MX_MAGIC || !mx_loaded || t > 15u)
        return 0;
    return MX->iroute[t];
}

/* (2026-11-20) the inserts' group packed next (csrc/inserts ins_period): for each of its two tracks, the offset the routes
 * put on the knobs' SET this frame, on the voice the track last played (slides' sl_lastv) while it still plays the
 * track's sound; else held. The cells were SET (ins_cell[t]) when the voice loop began, the same row read here */
#ifdef MX_HOST
extern u16 ins_cell[17][MX_INS_N];
#else
#define ins_cell ((u16 (*)[MX_INS_N])SP_INSC)   /* (2026-12-02, round 2 B) csrc/inserts ins.c's, in P0 */
#endif
extern s16 ins_moff[16][MX_INS_N];
extern signed char sl_lastv[16];
u32 ins_next_group(void);
#ifndef MX_HOST
extern u16 ins_swamt[16][4];                           /* (2026-11-28) csrc/inserts/ins.c: the swaps' amounts */
extern u16 fxs_vcell[16][4];
void f2_prep(u32 kit52);
void f2_frame(const u16 *krow);
#endif
static inline __attribute__((always_inline)) void mx_ins_group(const struct mx_state *S, u32 g)
{
    (void)S;                                    /* (2026-12-02, round 2 B) the sounds read from their copy, SNDC */
    for (u32 t = 2u * g; t < 2u * g + 2u; t++) {
        s32 v = sl_lastv[t];
        if (v < 0 || v > 15 || VSOUND[v] != SNDC[t])
            continue;                           /* no voice yet, or it left the track: the last offsets held */
        const u16 *e = KROW + MX_ROW_CELLS * (u32)v + MX_INS_CELL, *c = ins_cell[t];
        s16 *o = ins_moff[t];
        /* (2026-12-22, cpucuts) three pointers walked (gcc -Os rebuilt both addresses from the index: 12 instructions a
         * cell, now 5); the same cells in the same order */
        for (s16 *const oe = o + MX_INS_N; o < oe; )
            *o++ = (s16)((s32)*e++ - (s32)*c++);
#ifndef MX_HOST
        /* (2026-11-28) FX 1/3's swaps (csrc/fxswap): each swap's amount, the stock cell the voice heard last frame
         * before fxs_frame held it at 0 (BR, OVER, SRR) */
        {   /* (byte offsets: a scaled index of 8 is no ColdFire mode) */
            const u16 *sv = (const u16 *)(const void *)((const u8 *)fxs_vcell + ((u32)v << 3));
            u16 *sa = (u16 *)(void *)((u8 *)ins_swamt + (t << 3));
            sa[0] = sv[0];
            sa[1] = sv[1];
            sa[2] = sv[2];
        }
#endif
    }
}

/* (2026-11-21) voice V's insert cells (MX_INS_CELL..) <- its track's SET (ins_cell[t], row 16: a voice on no track's
 * sound), before the voice loop (whose routes into them then add to it): V one of the two voices mx_ins_group reads
 * this frame; none (no voice yet: V < 0) nothing */
static inline __attribute__((always_inline)) void mx_ins_cells(s32 v, u32 kit52)
{
    if (v < 0 || v > 15)
        return;
    u32 off = VSOUND[v] - kit52;
    u32 t = off < 16u * 1163u ? (off * 3607u) >> 22 : 16u;
    typedef u32 u32a2 __attribute__((aligned(2), may_alias));
    const u32a2 *ic = (const u32a2 *)(const void *)ins_cell[t];
    u32a2 *d = (u32a2 *)(void *)(KROW + MX_ROW_CELLS * (u32)v + MX_INS_CELL);
    d[0] = ic[0];
    d[1] = ic[1];
    d[2] = ic[2];
    d[3] = ic[3];
    d[4] = ic[4];
    d[5] = ic[5];
    d[6] = ic[6];
}

/* the frame, after stock's evaluator: B its first argument (the mirror OUT_B). Every row, both envelopes, every
 * route.
 *
 * (2026-11-18, the User: the same work every frame, faster, bit-exact) per voice: the track's table found with one
 * multiply (284 x (2 t + live)), the kit's address read once a frame (mx_poll runs in the UI pass, never inside the
 * frame), ENV1's knobs read as the cells' high bytes, both envelopes stepped inline (no call), and the 23 routes
 * unrolled: each pair's two table rows (cell, d1, source: 24 bytes) in one movem, each route and its clamp as
 * before (stock's route 1), the cell read while the MAC runs. */
#ifndef DN2_ROUTE8
#define MX_TAB_B 228u                   /* sizeof(struct mx_tab) (16 routes; 312 with 23) */
#define MX_E_B 12u
#define MX_NX1_OFF 216u
#else
#define MX_TAB_B 220u                   /* (DN2_ROUTE8) 23 routes of 8 bytes */
#define MX_E_B 8u
#define MX_NX1_OFF 208u
#endif
_Static_assert(sizeof(struct mx_tab) == MX_TAB_B && sizeof(struct mx_e) == MX_E_B, "mx_eval: the tables' strides");
_Static_assert(__builtin_offsetof(struct mx_tab, nx1) == MX_NX1_OFF, "the first routes' words long-aligned, at +300 "
               "(+208 with DN2_ROUTE8; scripts/emulib/mxlayout.py)");
#ifdef __m68k__
#define MX_HI(row, slot) (((const volatile u8 *)(row))[2u * (slot)])    /* a cell's high byte: big-endian */
/* one route: C its cell's offset, D (depth - 0x4000) x 2, S the source's offset; N a label stem. In order: the
 * source read, the MAC, the cell read (sign-extended), the product, the clamp to 0..0x7f00, the store */
#define MX_ROUTE(C, D, S, N) \
    "move.l  (%[lfo]," S ".l)," S "\n\t" \
    "mac.l   " D "," S ",%%acc0\n\t" \
    "tst.l   " C "\n\t" \
    "bpl.s   3" N "f\n\t" \
    "add.l   %[dk]," C "\n" \
    "3" N ":\tmvs.w   (%[row]," C ".l)," D "\n\t" \
    "movclr.l %%acc0," S "\n\t" \
    "add.l   " D "," S "\n\t" \
    "bpl.s   1" N "f\n\t" \
    "clr.l   " S "\n\t" \
    "bra.s   2" N "f\n" \
    "1" N ":\tcmp.l   %[top]," S "\n\t" \
    "ble.s   2" N "f\n\t" \
    "move.l  %[top]," S "\n" \
    "2" N ":\tmove.w  " S ",(%[row]," C ".l)\n\t"
#define MX_PAIR(OFF, NA, NB) \
    "movem.l " OFF "(%[e]),%%d0-%%d5\n\t" \
    MX_ROUTE("%%d0", "%%d1", "%%d2", NA) MX_ROUTE("%%d3", "%%d4", "%%d5", NB)
_Static_assert(MX_SLOTS == 16 && MX_LFO == 8 && MX_ENVR == 4, "mx_eval's unrolled routes: 8 pairs");
/* (DN2_ROUTE8) route K's 8 bytes into C (the cell), D (d1: the half, doubled) and S (the source's offset from the
 * voice's env_out row, which the routes then read at %[lfo] = eo): the same three values MX_ROUTE takes */
#define MX_LD8(OC, OH, OS, C, D, S) \
    "move.l  " OC "(%[e])," C "\n\t" \
    "mvs.w   " OH "(%[e])," D "\n\t" \
    "add.l   " D "," D "\n\t" \
    "mvs.w   " OS "(%[e])," S "\n\t"
#define MX_R8(OC, OH, OS, N) MX_LD8(OC, OH, OS, "%%d0", "%%d1", "%%d2") MX_ROUTE("%%d0", "%%d1", "%%d2", N)
#define MX_R8B(OC, OH, OS, N) MX_LD8(OC, OH, OS, "%%d3", "%%d4", "%%d5") MX_ROUTE("%%d3", "%%d4", "%%d5", N)
#else
#define MX_HI(row, slot) (((const volatile u16 *)(row))[slot] >> 8)
#endif

/* (2026-11-18) the routes in three parts, the envelopes stepped between them: the LFO routes (0..14) first, so ENV1
 * reads the AMP cells as the DSP is sent them, a route of the record into ATK HOLD DEC SUS REL MODE RSET included
 * (before, only stock's: an LFO's first route, MOD SETUP; the amp heard the record's routes and the clone did not;
 * scratch/env2-mod.md). Then ENV1's routes (15..18), from this frame's level as before, ENV2's knobs among their
 * destinations; then ENV2 steps from its knob row (the record's or the trig's knobs, the routes into them added);
 * then ENV2's routes (19..22). The same arithmetic in the same table order: every cell and level is as before unless
 * a route goes into the AMP envelope's cells (ENV1 now follows an LFO's) or into ENV2's knobs. An envelope's routes
 * into the AMP cells still come after ENV1 stepped (docs/design/modulation/matrix.md, Known limits) */
static inline __attribute__((always_inline)) void mx_env1(struct mx_env *ev, s32 *eo, const u8 *row)
{
    eo[0] = env_step(ev, row + 2u * 81u, 1u, MX_HI(row, 91) != 0, MX_HI(row, 92) != 0);
}

/* ENV2's knobs on voice V before the routes: the record's, a trig's locks over them -> K2 (K_N) */
static inline __attribute__((always_inline)) const u8 *mx_e2_knobs(const struct mx_state *S, u32 v,
                                                                     const struct mx_tab *tab, u8 *merged)
{
    if (!(S->e2_locked >> v & 1u))
        return tab->env2;
    const u8 *lk = S->e2_lock[v];
    for (u32 j = 0; j < 7u; j++)
        merged[j] = lk[j] != 0xFFu ? lk[j] : tab->env2[j];
    merged[7] = 0;
    return merged;
}

static inline __attribute__((always_inline)) void mx_env2(struct mx_env *ev, s32 *eo, const u16 *e2, struct mx_l4 *l4,
                                                           u32 lfo)
{
    if (lfo) {                  /* (lfo4) ENV2 OFF: the 4th LFO's cells (SPD MULT FADE DEST WAVE SPH MODE DEP) from the
                                 * knob cells after their routes, its output (lfo_fast ran before this) as ENV2's word */
        l4->p[0] = e2[K_ATK];
        l4->p[1] = e2[K_HOLD];
        l4->p[2] = e2[K_DEC];
        l4->p[3] = e2[K_RSET];
        l4->p[4] = e2[K_SUS];
        l4->p[5] = e2[K_REL];
        l4->p[6] = e2[K_MODE];
        l4->p[7] = e2[K_H];
        eo[1] = l4->out;
        return;
    }
    /* 0..127: the routes clamp the cells to 0..0x7f00. (2026-11-19) The routes' source is the level x H, negated
     * (mx_m_of: exactly -level at 100 %); the envelope's own state is not scaled. (2026-11-20) MODE, RSET and H from
     * the knob row, after the routes into them: MODE and RSET as ENV1 reads its cells (the high byte not 0) */
    /* (2026-12-22, cpucuts) mx_m_of's table read inline (its call, push and return were 6 instructions a voice): the
     * same index, e2[] being 16 bits */
    eo[1] = mx_mac(env_step(ev + 1, e2, 0u, e2[K_MODE] >= 0x100u, e2[K_RSET] >= 0x100u), mx_atab[e2[K_H] >> 7]);
}

/* (2026-12-02, sram-p0) the voice whose ENV2 knob cells the UI shows (mx_e2_knob), and their copy as the frame left
 * them (the knob rows are rewritten by the DSP frame's build after the matrix's frame) */
u32 mx_hv D_ = 16, mx_heard_v D_ = 16;
u16 mx_heard[MX_E2_N] __attribute__((aligned(4))) D_ = {0};

/* the routes popup's moving line on ENV2's page (csrc/modulation/moving.c): ENV2's knob K (K_ATK..K_REL) on voice V as
 * heard this frame (*HEARD, the cell) and as set (*SET, the record's or the trig's lock, << 8); -> 0 none */
int mx_e2_knob(u32 v, u32 k, int *heard, int *set)
{
    struct mx_state *const S = MX;
    if (S->magic != MX_MAGIC || !mx_loaded || v > 15u || k >= MX_E2_N)
        return 0;
    u32 snd = VSOUND[v], off = snd - (S->kit + 52u);
    u32 t = off < 16u * 1163u ? (off * 3607u) >> 22 : 16u;
    const struct mx_tab *tab = t < 16u && snd == S->sound[t]
        ? (const struct mx_tab *)(const void *)((const u8 *)S->tab + MX_TAB_B * (2u * t + S->live[t])) : &S->none;
    u8 merged[K_N];
    if (k == K_H)                       /* (2026-11-20) H: the trig's lock (a cell) or the record's */
        *set = (S->e2_locked >> v & 1u) && S->e2_hm[v] != MX_HNONE ? (int)S->e2_hm[v] : (int)tab->e2w[K_H];
    else
        *set = (int)mx_e2_knobs(S, v, tab, merged)[k] << 8;
    mx_hv = v;                          /* (2026-12-02, sram-p0) the knob rows are the frame's scratch now: the frame
                                         * copies the watched voice's ENV2 cells out (mx_heard), from its next run on */
    if (mx_heard_v != v)
        return 0;                       /* (a voice not watched last frame: no line yet) */
    *heard = (int)mx_heard[k];
    return 1;
}

/* (2026-11-19) the frame's first call after a load (cascade.c mc_zero, before the evaluator): each voice's first-route
 * words to MX_PASS (stock's route 1, DEP its depth), so lfo_fast never reads a word left in MX_RAM by the last run (or
 * power-on's) before mx_eval has written this frame's */
void mx_pass_all(void)
{
    if (MX->magic == MX_MAGIC && mx_loaded)
        return;                         /* this load's UI pass came first: its words (mx_x1_words) */
    for (u32 v = 0; v < 16u; v++)
        for (u32 l = 0; l < LFO_N; l++)
            EOUT[EO_W * v + W_X1(l)] = MX_PASS;
}

/* (2026-11-19) each voice's first-route words from its track's table, as mx_eval writes them every frame (the UI pass,
 * after a layout: the frame before the next mx_eval reads them) */
static void mx_x1_words(void)
{
    struct mx_state *const S = MX;
    for (u32 v = 0; v < 16u; v++) {
        u32 snd = VSOUND[v], off = snd - (S->kit + 52u);
        u32 t = off < 16u * 1163u ? (off * 3607u) >> 22 : 16u;
        const struct mx_tab *tab = t < 16u && snd == S->sound[t]
            ? (const struct mx_tab *)(const void *)((const u8 *)S->tab + MX_TAB_B * (2u * t + S->live[t])) : &S->none;
        for (u32 l = 0; l < 3u; l++)
            EOUT[EO_W * v + W_X1(l)] = tab->nx1[l];
    }
}

/* (2026-11-25) SPREAD as heard (MX_SP_DEST): voice v's cell's high byte when a route moved it this frame, else -1
 * (spread.S sp_get then jumps to stock's getter: stock's byte, read as stock reads it, so with no route the unison
 * loop's pitch and pan words are stock's bit for bit). The code's own data: -1 from the load on */
#define SP_M4 -1, -1, -1, -1
#ifdef MX_HOST
s32 mx_sp_val[16] D_ = {SP_M4, SP_M4, SP_M4, SP_M4};
#else
#define mx_sp_val ((volatile s32 *)SP_SPV)  /* (2026-12-02, round 2 B) in O (spread.S sp_get reads it there); -1 from
                                             * the load on (sp2_home) */
#endif
#undef SP_M4
u32 sp_hits D_ = 0;                      /* spread.S: the loop's answers given from a route (the checks) */

void mx_eval(mx_addr b)
{
    struct mx_state *const S = MX;
    if (S->magic != MX_MAGIC || !mx_loaded) {   /* no UI pass yet since this load: no route of ours; each LFO's first
                                                 * route is stock's (DEP its depth: MX_PASS, lfo_fast reads it) */
        for (u32 v = 0; v < 16u; v++)
            for (u32 l = 0; l < LFO_N; l++)
                EOUT[EO_W * v + W_X1(l)] = MX_PASS;
        for (u32 v = 0; v < 16u; v++)
            mx_sp_val[v] = -1;                          /* (2026-11-25) SPREAD: stock's getter */
#ifndef MX_HOST
        f2_frame(0);                                    /* (2026-11-22) FILTER 2's words without routes */
#endif
        return;
    }
    S->frames++;
    const u32 kit52 = S->kit + 52u;
    u8 *row = (u8 *)(b + 34u);
#define MX_SRCB eo                                      /* the routes' sources: from the voice's env_out row (2026-12-02,
                                                         * 3a: both layouts of a route; was LFO_OUT(v) for 12 bytes) */
    u16 *e2 = KROW;                                     /* (2026-12-02, sram-p0) the voice's knob row (F) */
#ifdef __m68k__
    /* a route into the knob row (its cell < 0) is at the knob row's base + cell: the voice row's base + DK; DK steps by
     * the strides' difference a voice */
    mx_addr dk = (mx_addr)KROW + (mx_addr)SP_BK0 - (b + 34u);
#endif
    struct mx_env *ev = ENVS[0];                        /* each voice's two envelopes, its levels: pointers stepped
                                                         * ((2026-12-02, round 2 B) in P0) */
    const u8 *const mk = mk_tabs();                     /* (round 2 B) the live tables' armed home, or none: DDR */
    s32 *eo = EOUT;
    struct mx_l4 *l4 = S->l4;                           /* (lfo4) each voice's 4th LFO, stepped with the voice */
    /* (2026-11-21, the User's CPU) the inserts' cells are read only by mx_ins_group, on the voice each of its group's
     * two tracks last played (sl_lastv, set by the note path earlier in this same interrupt: unchanged during the
     * frame): only those voices' cells get SET copied in (the same cells, the same offsets; the other voices' insert
     * cells are written by their routes and read by nothing: mx_e2_knob reads ENV2's knobs 0..7 only) */
    const u32 ig = ins_next_group();
    for (u32 k = 2u * ig; k < 2u * ig + 2u; k++)       /* (2026-12-22, cpucuts) one body for the two voices (was inlined
                                                         * twice: 124 bytes of code fetched a frame); the same order */
        mx_ins_cells(sl_lastv[k], kit52);
#ifndef MX_HOST
    f2_prep(kit52);                                     /* (2026-11-22) each voice's FILTER 2 SET, (2026-12-02,
                                                         * sram-p0) into its knob row's cells directly */
#endif
    for (u32 v = 0; v < 16; v++, row += 202u, e2 += MX_ROW_CELLS, ev += 2, eo += EO_W, l4++) {
        u32 snd = VSOUND[v];
        u32 off = snd - kit52;
        u32 t = off < 16u * 1163u ? (off * 3607u) >> 22 : 16u;     /* off / 1163, exact for a whole sound 0..15 */
        const struct mx_tab *tab = &S->none;
        if (t < 16u && snd == SNDC[t])                  /* (round 2 B) the sounds' copy in O */
            tab = mk ? (const struct mx_tab *)(const void *)(mk + MX_TAB_B * t)   /* (round 2 B) its home's copy */
                : (const struct mx_tab *)(const void *)((const u8 *)S->tab + MX_TAB_B * (2u * t + S->live[t]));
        eo[W_X1(0)] = tab->nx1[0];                      /* (2026-11-19) each LFO's first route's depth for this voice:
                                                         * lfo_fast reads it next frame (DEP x it) */
        eo[W_X1(1)] = tab->nx1[1];
        eo[W_X1(2)] = tab->nx1[2];
        /* (2026-11-25) SPREAD's cell <- the slot's track's live SPREAD (stock's getter's byte), before the routes */
        const u32 vt = VTRACK[v];
        const s32 sb = vt < 16u ? (s32)SP_LIVE(vt) : 0;
        const u16 sbase = (u16)(sb > 0 ? sb << 8 : 0);
        e2[MX_SP_CELL] = sbase;
        if (!(S->e2_locked >> v & 1u)) {                /* ENV2's knob row: the routes into ENV2 add to it */
            const u16 *w = tab->e2w;
            e2[K_ATK] = w[K_ATK];
            e2[K_HOLD] = w[K_HOLD];
            e2[K_DEC] = w[K_DEC];
            e2[K_SUS] = w[K_SUS];
            e2[K_REL] = w[K_REL];
            e2[K_MODE] = w[K_MODE];                     /* (2026-11-20) MODE, RSET, H: cells too (routable) */
            e2[K_RSET] = w[K_RSET];
            e2[K_H] = w[K_H];
        } else {                                        /* a trig's ENV2 locks over the record's knobs */
            u8 merged[K_N];
            const u8 *k2 = mx_e2_knobs(S, v, tab, merged);
            for (u32 j = 0; j < K_H; j++)
                e2[j] = (u16)(k2[j] << 8);
            e2[K_H] = S->e2_hm[v] != MX_HNONE ? (u16)S->e2_hm[v] : tab->e2w[K_H];
        }
        const struct mx_e *e = tab->e;
#ifdef __m68k__
        /* stock's route 1 (0x40137d7e..0x40137db0) for each route: mac.l under the frame's MACSR (fractional, set by
         * the audio interrupt), the cell sign-extended, the sum clamped to 0..0x7f00; all 23 in table order, ENV1
         * stepped after the LFO routes (0..14), ENV2 after ENV1's (15..18) */
#ifdef DN2_ROUTE8
        /* (DN2_ROUTE8) the same 23 routes in the same order, each loaded from its 8 bytes (MX_LD8), the source read
         * from the voice's env_out row (eo): the same address as lfo + the 12-byte table's source */
        __asm__ volatile (
            MX_R8("0", "4", "6", "00") MX_R8B("8", "12", "14", "01") MX_R8("16", "20", "22", "02")
            MX_R8B("24", "28", "30", "03") MX_R8("32", "36", "38", "04") MX_R8B("40", "44", "46", "05")
            MX_R8("48", "52", "54", "06") MX_R8B("56", "60", "62", "07") MX_R8("64", "68", "70", "08")
            MX_R8B("72", "76", "78", "09") MX_R8("80", "84", "86", "10") MX_R8B("88", "92", "94", "11")
            MX_R8("96", "100", "102", "12") MX_R8B("104", "108", "110", "13") MX_R8("112", "116", "118", "14")
            :
            : [e] "a"(e), [lfo] "a"(eo), [row] "a"(row), [top] "d"((s32)MX_TOP), [dk] "a"(dk)
            : "d0", "d1", "d2", "d3", "d4", "d5", "cc", "memory");
        mx_env1(ev, eo, row);
        __asm__ volatile (
            MX_R8B("120", "124", "126", "15") MX_R8("128", "132", "134", "16") MX_R8B("136", "140", "142", "17")
            MX_R8("144", "148", "150", "18")
            :
            : [e] "a"(e), [lfo] "a"(eo), [row] "a"(row), [top] "d"((s32)MX_TOP), [dk] "a"(dk)
            : "d0", "d1", "d2", "d3", "d4", "d5", "cc", "memory");
        mx_env2(ev, eo, e2, l4, tab->env2[K_RSET] == K_LFO4);
        __asm__ volatile (
            MX_R8B("152", "156", "158", "19") MX_R8("160", "164", "166", "20") MX_R8B("168", "172", "174", "21")
            MX_R8("176", "180", "182", "22")
            :
            : [e] "a"(e), [lfo] "a"(eo), [row] "a"(row), [top] "d"((s32)MX_TOP), [dk] "a"(dk)
            : "d0", "d1", "d2", "d3", "d4", "d5", "cc", "memory");
#else
        __asm__ volatile (                              /* (2026-11-30) the LFO routes 0..7 */
            MX_PAIR("0", "00", "01") MX_PAIR("24", "02", "03") MX_PAIR("48", "04", "05")
            MX_PAIR("72", "06", "07")
            :
            : [e] "a"(e), [lfo] "a"(eo), [row] "a"(row), [top] "d"((s32)MX_TOP), [dk] "a"(dk)
            : "d0", "d1", "d2", "d3", "d4", "d5", "cc", "memory");
        mx_env1(ev, eo, row);
        __asm__ volatile (
            MX_PAIR("96", "08", "09") MX_PAIR("120", "10", "11")      /* ENV1's 8..11 */
            :
            : [e] "a"(e), [lfo] "a"(eo), [row] "a"(row), [top] "d"((s32)MX_TOP), [dk] "a"(dk)
            : "d0", "d1", "d2", "d3", "d4", "d5", "cc", "memory");
        mx_env2(ev, eo, e2, l4, tab->env2[K_RSET] == K_LFO4);
        __asm__ volatile (
            MX_PAIR("144", "12", "13") MX_PAIR("168", "14", "15")     /* ENV2's 12..15 */
            :
            : [e] "a"(e), [lfo] "a"(eo), [row] "a"(row), [top] "d"((s32)MX_TOP), [dk] "a"(dk)
            : "d0", "d1", "d2", "d3", "d4", "d5", "cc", "memory");
#endif
#else
        for (u32 k = 0; k < MX_SLOTS; k++, e++) {
            if (k == MX_LFO)
                mx_env1(ev, eo, row);
            if (k == MX_LFO + MX_ENVR)
                mx_env2(ev, eo, e2, l4, tab->env2[K_RSET] == K_LFO4);
            volatile s16 *cell = (volatile s16 *)(e->cell < 0 ? (u8 *)e2 + SP_BK0 + e->cell : row + e->cell);
            s32 x = (s32)*cell + mx_mac(E_D1(e), *(volatile s32 *)((volatile u8 *)MX_SRCB + e->src));
            *cell = (s16)(x < 0 ? 0 : x > MX_TOP ? MX_TOP : x);
        }
#endif
#ifdef __m68k__
        dk -= 202u - 2u * MX_ROW_CELLS;                 /* (sram-p0) the next voice: its knob row - its voice row */
#endif
        {   /* (2026-11-25) SPREAD as heard: the cell's whole step when a route moved it, else stock's (-1) */
            const u16 sc = ((volatile u16 *)e2)[MX_SP_CELL];
            mx_sp_val[v] = sc != sbase ? (s32)(sc >> 8) : -1;
        }
    }
    mx_ins_group(S, ig);
#ifndef MX_HOST
    f2_frame(KROW);                                     /* (2026-11-22) FILTER 2's words, the routes heard */
#endif
    {   /* (2026-12-02, sram-p0) the watched voice's ENV2 cells for the UI (mx_e2_knob): 4 longs */
        const u32 hv = mx_hv;
        if (hv < 16u) {
            typedef u32 u32a __attribute__((may_alias));
            const u32a *src = (const u32a *)(const void *)(KROW + MX_ROW_CELLS * hv);
            u32a *dst = (u32a *)(void *)mx_heard;
            dst[0] = src[0];
            dst[1] = src[1];
            dst[2] = src[2];
            dst[3] = src[3];
            mx_heard_v = hv;
        }
    }
}

#ifdef DN2_ROUTE_PROBE
/* (2026-11-21, the User: "measure", DN2_ROUTE_PROBE, off by default; ON only in a test build) the cost of reading the
 * route tables from the DDR, for the CPU profile: called from the frame just before mx_eval (hooks.S mod_eval), it
 * finds each voice's table as mx_eval does and reads one long in every 16 bytes of it, and its last long: every cache
 * line the table spans, so mx_eval then finds them in the cache. Its own share of the profile is then the line fills
 * (its instructions are few: 21 reads a voice, 15 with DN2_ROUTE8), and mx_eval's share drops by what they cost it.
 * Writes nothing; the same reads every frame (a voice on no track reads the unused table, as mx_eval does). */
__attribute__((noinline)) void mx_probe(void)
{
    const struct mx_state *const S = MX;
    if (S->magic != MX_MAGIC || !mx_loaded)
        return;                         /* mx_eval reads no table either */
    const u32 kit52 = S->kit + 52u;
    for (u32 v = 0; v < 16u; v++) {
        u32 snd = VSOUND[v], off = snd - kit52;
        u32 t = off < 16u * 1163u ? (off * 3607u) >> 22 : 16u;
        const struct mx_tab *tab = &S->none;
        if (t < 16u && snd == S->sound[t])
            tab = (const struct mx_tab *)(const void *)((const u8 *)S->tab + MX_TAB_B * (2u * t + S->live[t]));
#ifdef __m68k__
        /* one long in every 16 bytes and the last: every line the table spans (tst.l: a read, no write) */
#ifdef DN2_ROUTE8
        __asm__ volatile (
            "tst.l   0(%0)\n\t" "tst.l   16(%0)\n\t" "tst.l   32(%0)\n\t" "tst.l   48(%0)\n\t" "tst.l   64(%0)\n\t" "tst.l   80(%0)\n\t"
            "tst.l   96(%0)\n\t" "tst.l   112(%0)\n\t" "tst.l   128(%0)\n\t" "tst.l   144(%0)\n\t" "tst.l   160(%0)\n\t" "tst.l   176(%0)\n\t"
            "tst.l   192(%0)\n\t" "tst.l   208(%0)\n\t" "tst.l   216(%0)\n\t"
            : : "a"(tab) : "cc");
#else
        __asm__ volatile (
            "tst.l   0(%0)\n\t" "tst.l   16(%0)\n\t" "tst.l   32(%0)\n\t" "tst.l   48(%0)\n\t" "tst.l   64(%0)\n\t" "tst.l   80(%0)\n\t"
            "tst.l   96(%0)\n\t" "tst.l   112(%0)\n\t" "tst.l   128(%0)\n\t" "tst.l   144(%0)\n\t" "tst.l   160(%0)\n\t" "tst.l   176(%0)\n\t"
            "tst.l   192(%0)\n\t" "tst.l   208(%0)\n\t" "tst.l   224(%0)\n\t" "tst.l   240(%0)\n\t" "tst.l   256(%0)\n\t" "tst.l   272(%0)\n\t"
            "tst.l   288(%0)\n\t" "tst.l   304(%0)\n\t" "tst.l   308(%0)\n\t"
            : : "a"(tab) : "cc");
#endif
#else
        const volatile u32 *p = (const volatile u32 *)(const volatile void *)tab;
        for (u32 i = 0; i < MX_TAB_B / 4u; i += 4u)
            (void)p[i];
        (void)p[MX_TAB_B / 4u - 1u];
#endif
    }
}
#endif
