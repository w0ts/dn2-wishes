/* An LFO's routes as the popups read and write them (routes.c): the first route in stock's DEST and DEP, the others in
 * the record (WT_MX_ROUTES), a muted first route marked in the record. */
#ifndef MX_ROUTES_H
#define MX_ROUTES_H

#define MXR_MUTED 0x80u                 /* matrix.c MX_MUTED */
#define MXR_FIRST 0x40u                 /* matrix.c MX_FIRST: with MXR_MUTED, LFO (byte & 3)'s first route muted */
#define MXR_ROUTES 16                   /* matrix.c MX_SLOTS: the routes laid out (2026-11-30, the User: 16, was 23) */
#define MXR_LFO 8                       /* matrix.c MX_LFO (was 15) */
#define MXR_POOL (MXR_LFO + 3)          /* the LFOs' shared pool: their DESTs and the record's LFO routes (was 16) */
#define MXR_REC 23                      /* matrix.c MX_REC: the routes an older record may hold, read and kept whole */
#define MXR_BUF (4u * (MXR_REC + 3u))   /* the routes and three marks */
#define MXR_NONE 0x4000u                /* a depth that adds nothing */

extern const u8 mxr_dest_rec[3], mxr_dep_rec[3];
u32 mxr_sound(u32 t);
u32 mxr_stock(u32 t, u32 rid);
void mxr_stock_set(u32 t, u32 rid, u32 value);
int mxr_get(u32 t, u8 *v);
int mxr_put(u32 t, const u8 *v, int n);
u32 mxr_dest(u32 t, u32 l);
u32 mxr_first_dep(u32 t, u32 l);
void mxr_first_set(u32 t, u32 l, u32 dep);
int mxr_is_mark(const u8 *e);
int mxr_mark_at(const u8 *v, int n, u32 l);
int mxr_first_muted(u32 t, u32 l);
int mxr_ctrl_slot(u32 s);
int mxr_drop(u8 *v, int n, int at);
int mxr_mute_first(u32 t, u32 l, int on);
void mxr_drop_first(u32 t, u32 l);
int mxr_settle(u32 t, u32 l);
u32 mxr_pool(u32 t);
u32 mxr_count(const u8 *v, int n, int lfo_only);

/* (2026-12-17) The edits themselves, one set of rules for the DEST popup, the routes popup and MATRIX EDIT (link command
 * 88, mxedit.c; docs/design/modulation/matrix-edit.md). A route is (source, destination): source 0..2 LFO1-3, 3 ENV1,
 * 4 ENV2 (LFO 4 on a track whose ENV2 is OFF); destination the record's code. Each answers one of these reasons; they
 * are MATRIX EDIT's wire values, so never renumber them. */
#define MXE_DONE    0u                  /* done */
#define MXE_MIDI    1u                  /* a MIDI track, or no sound */
#define MXE_DEST    2u                  /* the destination is not offered to this source */
#define MXE_CTRL    3u                  /* an LFO's control: only as that LFO's first route, and its DEST is in use */
#define MXE_SELF    4u                  /* ENV2 / LFO 4 into its own knobs (0xE0..0xE7) */
#define MXE_FULL    5u                  /* the LFO pool (11), the 8 heard, an envelope's 4, the record's 16 */
#define MXE_EXISTS  6u                  /* ADD: the route is there already */
#define MXE_NOROUTE 7u                  /* no such route */
#define MXE_NOMUTE  8u                  /* a first route into an LFO's control cannot be muted */
#define MXE_WANT    9u                  /* the sound's record is not read from the +Drive yet */
#define MXE_LOCKED  10u                 /* the record holds a field this build must not edit around */
#define MXE_ROOM    11u                 /* the record or the table is full */
#define MXE_POPUP   12u                 /* (mxedit.c) the DN2's DEST or routes popup is open on that track */
#define MXE_STALE   13u                 /* (mxedit.c) the track's routes changed since the host's generation */
#define MXE_DROPPED 14u                 /* (mxedit.c) the kit changed between the request and its turn */
#define MXE_NOTNOW  15u                 /* (mxedit.c) not now (ERASE MOD DATA, a project switch) */

#define MXR_SRCS 7u                     /* LFO1-3, ENV1, ENV2, (2.2.0) FOL1, FOL2 (csrc/follow) */
#define MXR_FOL 5u                      /* the followers' first source byte */
#define MXR_POOLED(src) ((src) < 3u || (src) >= MXR_FOL)   /* a source of the LFO routes' pool (the followers share it) */
#define MXR_OWN4(src) ((src) == 3u || (src) == 4u)          /* an envelope: its own four routes */
#define MXR_ENV 4u                      /* each envelope's routes (matrix.c MX_ENVR) */
#define MXR_DEP_TOP 0x7FFEu             /* a depth's top (stock DEP's) */
#define MXR_E2_DEST 0xE0u               /* ENV2's (LFO 4's) knobs, 0xE0..0xE7 (matrix.c MX_E2_DEST) */
#define MXR_E2_N 8u
#define MXR_INS_DEST 0xC0u              /* the inserts' knobs, 0xC0 + 7 j + i (matrix.c MX_INS_DEST) */
#define MXR_INS_N 14u
#define MXR_F2_DEST 0xCEu               /* FILTER 2's places, 0xCE + p; 0xCE (TYPE, retired) and 0xDB (the pad) no destination */
#define MXR_F2_N 14u
#define MXR_SP_DEST 0xDCu               /* SPREAD (matrix.c MX_SP_DEST) */
#define MXR_K_FIRST 1                   /* mxr_add_kind: the LFO's first route (its DEST and DEP) */
#define MXR_K_REC 2                     /* ... a route of the record */

u32 mxr_midi(u32 t);                                     /* a MIDI track, or no sound */
u32 mxr_entry_at(u32 t, u32 slot);                      /* the track's parameter set's entry at SLOT (0..100), 0 none */
u32 mxr_lfo_offers(u32 e, u32 src);                     /* stock's DEST list of LFO SRC (0..2), or MOD SETUP's (3, 4), holds E */
u32 mxr_rec_page(u32 e);                                /* record E's page id (0..15: the sound's own pages) */
u32 mxr_rec_flags(u32 t);                               /* the track's record's W_WANT / W_LOCKED, 0 none */
u32 mxr_editable(u32 t);
u32 mxr_dest_ok(u32 t, u32 src, u32 dest);
int mxr_find(u32 t, u32 src, u32 dest, int *at, int *muted, u32 *dep);
int mxr_add_kind(u32 t, u32 src, u32 dest);
u32 mxr_add(u32 t, u32 src, u32 dest, u32 dep);
u32 mxr_depth(u32 t, u32 src, u32 dest, u32 dep);
u32 mxr_turn(u32 t, u32 src, u32 dest, u32 dep);
u32 mxr_mute(u32 t, u32 src, u32 dest, int on, int *changed);
u32 mxr_remove(u32 t, u32 src, u32 dest);

#endif
