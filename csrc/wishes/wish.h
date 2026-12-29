/* The wishes record: a record of ours beside every stock sound (docs/design/system/wishes-record.md; the User's option D,
 * 2026-11-11: "link + blob").
 *
 * A stored sound is 359 bytes and every stock path that moves one is compiled code we cannot widen, so a sound's
 * extension (the matrix's routes, its two envelopes, later features) never goes inside it. Instead:
 *
 *   - **in RAM**, a side table keyed by the live sound's address (table.c), carried by the hooks at stock's
 *     memcpy / memset (as LFO4's on 1.11), filled by the stored-sound loader and read by the saver (hooks.S);
 *   - **in the stored sound**, a 14-byte link in the lane stock neither keeps nor reads (ids 4..28 = stored bytes
 *     36, 44, .. 84): 'W', the link's version, the record's 64-bit hash, its length and a 16-bit check;
 *   - **on the +Drive**, the record itself, in a cell of ours filed under that hash (store.c), written once and
 *     never changed, so a link can never name different data and a copy is a copy of the same hash.
 *
 * A record is a list of fields, tag u16, length u16, value, sorted by tag (tlv.c): the same content is always the
 * same bytes, so the same hash. Tag bit 15: must understand (a build that does not know it keeps the record but
 * will not edit it); bit 14: depends on the stock part (dropped when the sound's machine changes). Unknown tags are
 * kept verbatim. A tag number is never reused; a field grows only at its end. */
#ifndef WISH_H
#define WISH_H

#include "../mtdata/mtdata.h"           /* Multitone's shared record: the link, the envelope, the stamp */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
typedef int s32;
#ifdef __m68k__
#define D_ __attribute__((section(".data")))
#else
#define D_                              /* the host tests */
#endif

#define WISH_SOUND 1163u                /* a live sound's bytes (pea.w 0x48b, 32 sites) */
#define WISH_N 8192u                    /* sounds with a record: 2,192 live, the pool, clipboards and undo */
#define WISH_MAX 488u                   /* a record's bytes: what one +Drive cell holds */
#define WISH_ENTRY 512u                 /* an entry in RAM: the header below, then the record */
#define WISH_CACHE 16384u               /* hash -> an entry that holds it (a lookup, never trusted unchecked) */
#define WISH_PEND 512u                  /* cells waiting for the +Drive (a ring: one writer, one reader) */

/* The RAM above BSS that holds it all (dnfw.waverider.pages.WISH_RAM, declared in dnfw.mods.waverider.ram(),
 * docs/research/coldfire/memory-map.md): nothing zeroes it at
 * power-on, so table.c's wish_init sets up what it reads before the first entry is made. */
#ifdef WISH_HOST                                                        /* test/test_wishes.py */
extern u8 wish_host_area[];
extern u32 host_shift_moves;                                            /* keys table.c's shift() moved */
#define WISH_AREA wish_host_area
#define WISH_SHIFT_MOVED() (host_shift_moves++)
#define WISH_DM_OK() 1                                                  /* (no +Drive moves on the host) */
#elif !defined(WISH_AREA)
#error "WISH_AREA: dnfw.waverider.pages.WISH_RAM, passed by cpage.compile_page"
#endif
#ifndef WISH_SHIFT_MOVED
#define WISH_SHIFT_MOVED() ((void)0)                                    /* counted on the host only */
#endif
#define WISH_AT(o) ((u8 *)(WISH_AREA) + (o))
#define WISH_O_KEYS   0u                                                /* u32[WISH_N], ascending */
#define WISH_O_SLOTS  (WISH_O_KEYS + 4u * WISH_N)                       /* u16[WISH_N]: key k's entry */
#define WISH_O_FREE   (WISH_O_SLOTS + 2u * WISH_N)                      /* u16[WISH_N]: free entries, a stack */
#define WISH_O_HCACHE (WISH_O_FREE + 2u * WISH_N)                       /* u16[WISH_CACHE], 0xffff empty */
#define WISH_O_PCELLS (WISH_O_HCACHE + 2u * WISH_CACHE)                 /* WISH_PEND x 512 B, cells to write */
#define WISH_O_IO     (WISH_O_PCELLS + 512u * WISH_PEND)                /* one sector, read and written */
#define WISH_O_CARRY  (WISH_O_IO + 512u)                                /* u32[WISH_N] + u16[WISH_N]: a carry's copies */
#define WISH_O_SLAB   (WISH_O_CARRY + 6u * WISH_N)                      /* WISH_N x WISH_ENTRY */
#define WISH_O_END    (WISH_O_SLAB + WISH_ENTRY * WISH_N)
#define WISH_BYTES WISH_O_END                                          /* 4,497 KB: dnfw.waverider.pages.WISH_BYTES */

/* An entry. The record bytes follow the header; `len` 0 never stays in the table (an empty record is no record), but for a
 * wide sound's (2026-12-18): its machine byte is kept though its link is gone. */
struct wish {
    u32 h0, h1;                         /* the record's hash, valid unless DIRTY */
    u16 len;                            /* the record's bytes */
    u8 flags;
    u8 pad;                             /* an item's type (WI_*); a sound's: 0, or its wide machine byte (below) */
    u8 rec[WISH_MAX];
};
#define W_DIRTY   0x01                  /* edited since its hash was taken: the next save re-hashes it */
#define W_DISK    0x02                  /* its cell is on the +Drive, or queued for it */
#define W_WANT    0x04                  /* only the link is known: the record is read from the +Drive (store.c) */
#define W_MISSING 0x08                  /* ... and no cell holds it: it plays stock, the link is kept */
#define W_LOCKED  0x10                  /* a must-understand field this build does not know: no edits */
#define W_ATT     0x20                  /* (2026-11-19, csrc/matrix/atten.c) RAM only: this live sound's DEPs are the LFOs'
                                         * attenuverters (converted); the loader leaves a sound stored (DEP = C) */
#define W_V2      0x40                  /* (2026-11-25, Multitone's shared record) the record is spelt as an envelope
                                         * (link version 2: one section per firmware, ours is section 3); clear: our
                                         * fields alone (link version 1). csrc/mtdata/record.c re-spells it at every edit */

/* Wide machine types (2026-12-18; Multitone's spec/envelope.md 3.1 and 5, csrc/mtdata/wtype.c;
 * docs/design/dsp-load/wide-types-adoption.md). A stored sound's machine byte 0x80..0xFE names a machine by its owner, a
 * firmware or a lamp, with WTYPE in the sound's record. Such a sound is live on WT_UNKNOWN, a retired number of ours
 * ("?", silent, never listed, never given again: dnfw.mnm.machines RETIRED), its byte in its entry's `pad`, so every copy
 * of the sound carries it (copy_entry), and the saver puts the byte back (wish_save). `pad` stays when the track's machine
 * changes: MACHINE SEL left with NO, or a track swap undone, sets WT_UNKNOWN again */
#define WT_UNKNOWN 50
#define WISH_WIDE(b) ((b) >= 0x80u && (b) != 0xFFu)     /* (0xFF is stock's: no machine) */
/* a wide machine whose lamp is in plays on a runtime type byte, WIDE_FIRST.. (csrc/sampler/lamps.c smp_wide, by the word
 * 0x80000000 | owner << 9 | machine; csrc/wishes/wide.c) */
#ifndef WIDE_FIRST
#error "WIDE_FIRST: dnfw.engines.machines, passed by cpage.page_defines"
#endif
#define WIDE_WORD(owner, machine) (0x80000000u | (owner) << 9 | (machine))
#define WIDE_OWNER(word) (((word) & 0x7FFFFFFFu) >> 9)
#define WIDE_MACHINE(word) ((word) & 0x1FFu)
extern u32 smp_wide_n, smp_wide_gen;                                    /* lamps.c: machines in, the builds counted */
u32 smp_wide_word(u32 type);                                            /* a type byte's wide machine, 0 none */
u32 smp_wide_slot(u32 word);                                            /* a wide machine's type byte, 0 not in */
#define WISH_TYPE_STORED 244u
#define WISH_TYPE_LIVE 0xDEu
#ifndef WISH_LIVE_TYPE                  /* (the host tests' live sounds are numbers, not memory) */
#define WISH_LIVE_TYPE(live) (*(const volatile u8 *)((live) + WISH_TYPE_LIVE))
#endif

/* The link, in the stored sound: lane id k is stored bytes 28 + 2k, big-endian, at any alignment. */
#define WL_MAGIC 0x57u                  /* 'W' */
#define WL_VERSION 1u
#define WL_ID_HEAD 4u                   /* 'W', version */
#define WL_ID_HASH 8u                   /* 8, 12, 16, 20: h0 hi, h0 lo, h1 hi, h1 lo */
#define WL_ID_LEN 24u
#define WL_ID_CHECK 28u                 /* over the twelve bytes above */
#define WL_STORED(id) (28u + 2u * (id))

/* Tags (tlv.c). Bit 15 must understand, bit 14 tied to the stock part; the rest the field's number, never reused. */
#define WT_MUST 0x8000u
#define WT_MACHINE 0x4000u
#define WT_MX_ROUTES 0x0010u           /* the matrix's routes (csrc/matrix/matrix.c, docs/design/modulation/matrix.md) */
#define WT_MX_ENV 0x0011u              /* ENV2: ATK HOLD DEC SUS REL MODE RSET, a byte kept 0 (csrc/matrix/env2_page.c) */
#define WT_LFO4 0x0012u                /* LFO4: SPD MULT FADE DEST WAVE SPH MODE DEP, 8 x u16 (LFO4 removed 2026-11-29: the tag stays reserved) */
#define WT_MX_LFO 0x0013u              /* LFO1-3 {u16 DEP as saved, u16 the first route's depth} (csrc/matrix/atten.c) */
#define WT_AMP_SW 0x0014u              /* AMP ON/OFF on the drum machines: 1 byte, 1 = ON; no field = OFF (csrc/msel/ampsw.c) */
#define WT_FX1 0x0016u                 /* FX 1/3's swaps: 3 bytes, BR OVER SRR, 0 stock or the insert type picked (csrc/fxswap/fxs.c); no field = all stock */
#define WT_VOICES_WAS 0x0017u          /* (1.0.1) the track's VOICES before the one-voice rule set 1: 2 bytes, track, VOICES (0 DYN); no field = none kept (csrc/sampler/rec.c) */
#define WT_FLT2 0x0015u                /* FILTER 2: 20 bytes since 2026-11-26 (csrc/filter2/f2.h V_*: TYPE G DRIV KEY.T ENV MIX PAR RES FREQ(u16, x 256) ATK DEC SUS REL DEL RSET BASE WDTH BW.RT VERSION; 10 and 16 converted once); no field = OFF */
#define WT_MX_SETUP 0x0018u            /* MOD SETUP's muted entries' marks, {list << 2 | place, slot, depth(s16)} 4 bytes each (csrc/matrix/setup.c).
                                         * 0x0015 until 2026-12-10, a tag FILTER 2's field had too (wish_marks_get, tlv.c) */
#define WT_GENIE 0x0019u               /* (2.0 stage 3 item 8) a machine genie's names, written when the sound is saved with its
                                         * lamp in: 21 bytes, version 1, the type, the lamp's name (8), the genie's name (7) and
                                         * short name (4), each NUL-terminated, printable; from the lamp's own description only.
                                         * Without the lamp MACHINE SEL shows "?NAME" (csrc/msel/mgenie.c); a field that is not
                                         * exactly that, or of another type (a machine changed since), is ignored ("?") */
#define WT_A1F 0x001Bu                 /* (2026-12-20) the sound's filter 1 is this build's one ANALOG filter: 1 byte, version 1, written
                                         * on an ANALOG filter type's sound (csrc/filter2/f2.c a1f_poll, msel.c flt_commit); such a
                                         * sound without it is an older build's: its DEL (record 44, MOD2 before) set 0 once */
#define WT_INSG 0x001Au                /* (2.0, plugins.md 10.9) the insert genies' names of the sound's track, written when it is
                                         * saved with their lamps in: version 1, n, then n x 15 bytes {slot (0, 1 the inserts, 2..4
                                         * the FX 1/3 swaps), type, the lamp's name (8), the genie's name (5)}, each NUL-terminated,
                                         * printable. The missing-lamp dialog names a slot from it (csrc/msel/lmiss.c), else
                                         * "INSERT ?<type>" */
#define WT_INS 0x001Cu                 /* (2026-12-22, the User: "a preset ... load/set the whole track") the track's INSERT 1/2: 17 bytes,
                                         * version 1, then each slot's 8 as store.c kept them (type, MIX | AUTO << 7, the type's K1..K6
                                         * with TAPE's PGAIN in their bit 7; an OFF slot all 0). No field = both OFF. Written from the
                                         * track when its knobs settle and at every save, read into the track when the sound changes
                                         * (csrc/inserts/snd.c; docs/design/effects/inserts.md "Saving (with the sound)") */
#define WT_FOL 0x001Du                 /* (2.2.0) the envelope followers FOL1, FOL2: 9 bytes, version 1, then SRC ATK DEC THR each
                                         * (SRC 0 OFF, 1..16 T1..T16, 17 MAIN, 18 IN); no field = both OFF (csrc/follow, dnfw.follow) */
/* a PATTERN's fields (0x02xx; a kit's are 0x01xx: csrc/fxpage/fxp.c) */
#define WT_GROOVE 0x0201u              /* (2.2.0) GROOVE: 20 bytes, version 1, LEN 1..16, DRIFT 0..127, PRESET (255 edited), 16 weights 1..96
                                         * (24 straight); no field = OFF, stock's swing (csrc/groove, dnfw.groove) */
#define INS_FIELD 17u
int ins_field(u32 live, u8 *v);                                         /* snd.c: LIVE's track's field -> 17, 0 none, -1 leave it */

/* The project's own objects, the only ones whose records a save stores: 128 patterns, 129 kits and their 16 sounds, 17
 * songs, the 128 pool sounds (stock: 0x4240dbcb + 1163 n, 0x400d8c3c), the settings, in one run of RAM. The table keeps
 * room for all of them, always (table.c add_room): any other address (a clipboard, an undo, a task's own copy) is refused
 * first, so a sound of the project never loses its record, nor a wide machine its number, to a full table */
#ifndef WISH_HOME0
#define WISH_HOME0 0x4121998Cu
#define WISH_HOME1 (0x42432A61u + 738u)
#endif
#define WISH_HOME_MAX (128u + 129u + 129u * 16u + 17u + 128u + 1u)      /* 2,467 */
static inline int wish_home(u32 at) { return at - WISH_HOME0 < WISH_HOME1 - WISH_HOME0; }
#ifndef WISH_KIT0
#define WISH_KIT0 0x4210D08Cu                                           /* the live kits (item.c KIT0) */
#endif
#define WISH_KIT_BYTES 23921u
#define WISH_KITS 129u

/* wide.c */
extern u32 wish_wide_set, wish_wide_fresh;     /* (2.2.0) wide.c: sounds whose missing record gave way to a machine */
void wish_wide_ask(void);
u32 wish_wide_now(u32 live);
int wish_wide_put(struct wish *w, u32 word);
int wish_wide_held(const struct wish *w, u32 word);
void wish_wide_poll(void);
u32 wish_wide_waits(u32 sound, u32 *byte);
void wish_wide_keep(u32 sound, u32 byte, u32 word);
void wish_project_wuses(struct mt_wuses *u);
int wish_wide_runs(mt_u32 owner, mt_u32 machine);

/* table.c */
extern u8 wish_busy;
extern u32 wish_n, wish_ready, wish_reentered, wish_full;
extern u32 wish_q_head, wish_q_tail, wish_queued, wish_q_max;   /* (2026-11-21) copies queued for the lock's holder */
extern u32 wish_wants;
extern u32 wish_loads, wish_links_in, wish_saves, wish_links_out, wish_copies, wish_carries, wish_clears;
extern volatile u32 wish_edits;        /* any entry's record changed (made, copied, cleared, put, read): the matrix re-reads */
extern volatile u32 wish_newing;       /* (2026-12-18) 1 while stock's NEW writes the live project: no sound is converted */
/* (2026-12-17, lanezero) a save that found the lock taken: linked anyway from the whole table (wish_save_busy), not
 * linked (wish_save_lost: the table mid-change, or the record had to change), its link named a record edited again
 * before the holder filed it (wish_save_stale). docs/design/system/wishes-lock.md */
extern u32 wish_save_busy, wish_save_lost, wish_save_stale;
extern u32 wish_wide_in, wish_wide_out, wish_wide_lost;   /* (2026-12-18) wide sounds loaded, saved, saved without their
                                            * byte (the table full, or mid-change: save_busy) */
extern u32 wish_save_noname;               /* (2.0) a busy save that could not keep the genie names (table.c save_busy) */
/* odd while a lock holder changes the index or moves an entry (wish_mut_on / wish_mut_off, never nested): a save that
 * finds the lock taken reads the table only when it is even (the holder, interrupted, cannot change it meanwhile) */
extern volatile u32 wish_wseq;
static inline void wish_mut_on(void)
{
    wish_wseq++;
    __asm__ volatile ("" : : : "memory");
}
static inline void wish_mut_off(void)
{
    __asm__ volatile ("" : : : "memory");
    wish_wseq++;
}
void wish_init(void);
int wish_take(void);
void wish_give(void);
struct wish *wish_find(u32 sound);
struct wish *wish_add(u32 sound);
void wish_drop(u32 sound);
void wish_copy(u32 dst, u32 src);
void wish_carry(u32 dst, u32 src, u32 n);
void wish_clear(u32 at, u32 n);
struct wish *wish_entry(u32 slot);
u32 wish_slot_of(const struct wish *w);
void wish_cache_put(const struct wish *w);
struct wish *wish_cache_get(u32 h0, u32 h1);
void wish_load(u32 live, const u8 *stored);                             /* a sound: its link and its machine byte */
void wish_save(u8 *stored, u32 live);
void wish_link_load(u32 live, const u8 *lane);                        /* any other item: the link alone (item.c) */
void wish_link_save(u8 *lane, u32 live);
u32 wish_wide(u32 sound);                                               /* SOUND's wide machine byte while it is on WT_UNKNOWN, 0 */
void mxa_save(struct wish *w, u8 *stored, u32 live);                  /* csrc/matrix/atten.c */
#define MG_FIELD 21u                                                    /* WT_GENIE's bytes */
u32 mg_field(u32 live, u8 *v);                                          /* csrc/msel/mgenie.c: LIVE's WT_GENIE, 0 none */
#define LM_FIELD 77u                                                    /* WT_INSG's bytes at most: 2 + 5 x 15 */
u32 lm_field(u32 live, u8 *v);                                          /* csrc/msel/lmiss.c: LIVE's WT_INSG, 0 none */
int mxa_save_ro(const struct wish *w, u8 *stored, u32 live);          /* the same, W left as it is: -> 1 if it had to change */
int wish_link_read(const u8 *stored, u32 *h0, u32 *h1, u32 *len);    /* -> the link's version (1, 2), 0: none */
void wish_link_write(u8 *stored, u32 h0, u32 h1, u32 len, u32 version);

/* tlv.c (the bytes themselves: csrc/mtdata/record.c, Multitone's shared record) */
u32 wish_xxh32(const u8 *p, u32 n, u32 seed);
void wish_hash(const u8 *rec, u32 len, u32 *h0, u32 *h1);
int wish_hash_ok(const u8 *rec, u32 len, u32 h0, u32 h1);
int wish_tlv_valid(const u8 *rec, u32 len);
int wish_tlv_find(const u8 *rec, u32 len, u32 tag, u32 *at, u32 *vlen);
int wish_tlv_put(u8 *rec, u32 len, u32 tag, const u8 *v, u32 vlen);   /* -> the new length, or -1 */
int wish_tlv_locked(const u8 *rec, u32 len, u32 version);
int wish_rec_find(const struct wish *w, u32 tag, u32 *at, u32 *vlen); /* our field (section 3) in W's record */
int wish_rec_put(struct wish *w, u32 number, u32 tag, const u8 *v, u32 vlen);   /* -> the new length, or -1 */
u32 wish_tlv_drop_machine(u8 *rec, u32 len);
int wish_get(u32 sound, u32 tag, u8 *out, u32 max);                   /* -> the value's bytes, or -1 */
int wish_put(u32 sound, u32 tag, const u8 *v, u32 vlen);              /* vlen 0 removes; -> 0, or < 0 */
int wish_known(u32 tag);
/* (2026-12-10) a 0x0015 field saved before MOD SETUP's marks left that tag: what its bytes are (tlv.c) */
int wish_old_marks(const u8 *v, int n);                               /* -> 1: MOD SETUP's marks, 0: FILTER 2's */
int wish_marks_get(u32 sound, u8 *out, u32 max);                      /* WT_MX_SETUP, else marks at 0x0015 -> len, -1 */
int wish_marks_out(u32 sound);                                        /* marks at 0x0015 moved to WT_MX_SETUP -> 0, < 0 */

/* item.c: kits and patterns, keyed by their live object's address as sounds are (docs/design/system/wishes-record.md, "Every
 * item type"). An entry's `pad` is its item type (0: a sound, as phase 1 makes it); the cell's kind byte too. */
#define WI_SOUND 1u
#define WI_KIT 2u
#define WI_PATTERN 3u
#define WI_SONG 4u                      /* index 0 the work song, 1..16 the songs */
#define WI_PROJECT 5u                   /* index 0: the project's settings (one live project) */
#define WI_LINK 14u                     /* 'W', version, h0, h1, length, check: the sound link's words, in a row */
extern u32 wish_item_loads, wish_item_saves, wish_item_nolane, wish_item_dropped;
u32 wish_item(u32 type, u32 index);    /* -> the live object's address (then wish_get / wish_put on it), or 0 */
/* the live kit the sequencer plays: written by the pattern/kit switch 0x400d93b0 (kit 128 when 0x42432b75 bit 0
 * is set) and four more sites, read by the engine (16 references in 1.12) */
#define WISH_KIT_PLAYING (*(volatile u32 *)0x42C5B9ACu)
#define WISH_PATTERN_PLAYING (*(volatile u32 *)0x42C5B9A0u)
void wish_kit_load(u32 live, const u8 *stored);
void wish_kit_save(u8 *stored, u32 live);
void wish_pattern_load(u32 live, const u8 *stored);
void wish_pattern_save(u8 *stored, u32 live);
void wish_song_load(u32 live, const u8 *stored);
void wish_song_save(u8 *stored, u32 live);
void wish_settings_load(u32 live, const u8 *stored);
void wish_settings_save(u8 *stored, u32 live);

/* stampw.c: Multitone's project stamp and checks on Wishes' side (csrc/mtdata/stamp.c, the shared part) */
extern const u8 wish_mt_desc[];
extern u32 wish_stamps, wish_stamp_skips;
int wish_self(struct mt_self *s);
void wish_project_uses(struct mt_uses *u);             /* (stampw.c; the +Drive stamps, bootw.c) */
void wish_stamp_settings(u32 live);

/* store.c */
extern u32 wish_cells_written, wish_cells_found, wish_cells_read, wish_resolved, wish_missing;
extern volatile u32 wish_pend_head, wish_pend_tail;
extern u32 wish_pend_lost, wish_io_fails;
extern volatile u32 wish_put_wait, wish_got_state;
extern u32 wish_puts, wish_gets;
int wish_enqueue(const struct wish *w);
#ifndef WISH_HOST
int trc_record(struct wish *w);          /* csrc/recall/set.c: an entry made from a link, its record from a recall -> 1 */
#else
static inline int trc_record(struct wish *w) { (void)w; return 0; }
#endif
int wish_cell_read(u32 h0, u32 h1, u8 *io);          /* a record's cell, by its hash, from any task (csrc/recall) */
void wish_poll(void);
u32 wish_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);   /* link.c: PUT 12, GET 13 */

#endif
