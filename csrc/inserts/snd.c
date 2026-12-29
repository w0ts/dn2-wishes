/* The inserts travel with the sound (2026-12-22; the User: "a preset, unless i am wrong, load/set the whole track";
 * docs/design/effects/inserts.md "Saving (with the sound)").
 *
 * A track's INSERT 1/2 (each slot's type, MIX with AUTO, the type's K1..K6 with TAPE's PGAIN) are a field of its sound's
 * wishes record, WT_INS (csrc/wishes/wish.h), as ENV2 and FX 1/3's swaps are. So every way stock moves a sound carries
 * them: a preset loaded (the list's preview sound copied over the track's), a kit loaded or changed, a project loaded,
 * a sound pasted, INIT (no record: both OFF). The track's live values stay ins.c's (the frame, the DSP's records, the page);
 * this file keeps the two in step from the UI pass (ins_snd_poll, page.c wr_poll beside fxs_poll; it runs with or
 * without the DSP's link, as the page does):
 *
 *   - the sound changed (its field is not what was last seen for that track, or the track's sound is another address:
 *     a kit change): the track takes the field (ins.c ins_track_set; no field: both OFF) unless it holds it already;
 *   - the track edited (ins_edits, the knobs, INSERT SEL, a host's WISHES EDIT): the field is written from the track once
 *     the edits have settled for SETTLE frames; a kit left with edits not written yet writes them into the kit it left;
 *   - a save (table.c save_link, ins_field): the stored sound's record gets the track as it is at that moment, so a SAVE
 *     to a preset, a kit or the project never misses an edit still settling;
 *   - stock busy with a project (a LOAD under way, NEW writing, a recall held): nothing, until it is done; after it, every
 *     track takes its sound's field again.
 * A sound whose record is still being read from the +Drive (W_WANT) is left until it is read.
 *
 * Old projects (store.c's per-project records, written by a build before this one, without its 'SND1' mark): their
 * inserts are imported once into every kit's sound of that track that has no field (ins_snd_import), as the matrix
 * imports the stock LFO DEST once; then the sounds are the truth. store.c still writes its record (the send pages' second
 * page rides in it, and an older build reads the inserts from it) with the mark, so its insert bytes are never imported
 * again. P-locks of the insert knobs (patterns, stored ids 211..217) are untouched. */
#include "../wishes/wish.h"

#ifndef KIT                                                 /* (the host tests: their own, test/test_ins_snd_c.py) */
#define KIT         (*(volatile u32 *)0x800052A0u)
#endif
#define SOUND(k, t) ((k) + 52u + 1163u * (u32)(t))
#ifdef WISH_FRAMES
#define FRAMES_NOW  WISH_FRAMES
#else
#define FRAMES_NOW  (*(volatile u32 *)0x4058F8D4u)          /* 1,500 a second */
#endif
#define SETTLE      150u                                     /* 0.1 s after the last edit */
#define IMPORT_WAIT 15000u                                   /* 10 s: a record not read by then is not waited for */
#define F_N         16u                                      /* two slots of 8 bytes */
#define F_VERSION   1u

extern u32 ins_edits;
extern volatile u32 smp_pj_loads, smp_pj_news, smp_pj_begins, smp_pj_ends;
extern volatile u32 trc_hold;
extern void ins_track_set(int t, const u8 *f);
extern void ins_track_get(int t, u8 *f);

u32 ins_snd_applied D_ = 0, ins_snd_written D_ = 0, ins_snd_imported D_ = 0, ins_snd_fails D_ = 0;   /* the checks */
u32 ins_snd_forgets D_ = 0;
static u8 sync[16][F_N] D_;                     /* each track's field as last seen (read or written) */
static u32 sync_at[16] D_;                      /* ... for that sound; 0: none (the track takes its sound's field) */
static u32 seen_kit D_ = 0, seen_ed D_ = 0, seen_loads D_ = 0, seen_news D_ = 0;
static u32 edits_seen D_ = 0, edits_last D_ = 0, edits_at D_ = 0;
static int inited D_ = 0;
static u8 imp[16][F_N] D_;                      /* an old project's inserts, to be imported */
static u16 imp_left[WISH_KITS] D_;              /* bit t: kit k's sound t still to do */
static u32 imp_on D_ = 0, imp_at D_ = 0;

static int same(const u8 *a, const u8 *b)
{
    for (u32 k = 0; k < F_N; k++)
        if (a[k] != b[k])
            return 0;
    return 1;
}

static void copy(u8 *d, const u8 *s)
{
    for (u32 k = 0; k < F_N; k++)
        d[k] = s[k];
}

static void off_zero(u8 *f)                     /* an OFF slot: all 0 (one spelling, so one hash) */
{
    for (u32 j = 0; j < 2u; j++)
        if (!f[8u * j])
            for (u32 k = 0; k < 8u; k++)
                f[8u * j + k] = 0;
}

/* sound S's field into F -> 1; 0 when its record is not read yet (wait) */
static int field(u32 s, u8 *f)
{
    u8 v[INS_FIELD];
    const struct wish *w = wish_find(s);
    if (w && (w->flags & W_WANT))
        return 0;
    int n = wish_get(s, WT_INS, v, INS_FIELD);
    for (u32 k = 0; k < F_N; k++)
        f[k] = n >= (int)INS_FIELD && v[0] >= F_VERSION ? v[1 + k] : 0;   /* (a later version: grown at its end) */
    off_zero(f);
    return 1;
}

/* sound S's field set to F (both OFF: no field, a stock sound stays byte for byte) -> wish_put's */
static int put(u32 s, const u8 *f)
{
    u8 v[INS_FIELD];
    v[0] = F_VERSION;
    copy(v + 1, f);
    return wish_put(s, WT_INS, v, f[0] | f[8] ? INS_FIELD : 0u);
}

static void forget(void)
{
    for (int t = 0; t < 16; t++)
        sync_at[t] = 0;
    edits_seen = edits_last = ins_edits;
    ins_snd_forgets++;
}

/* (store.c) the project was replaced (a recall): every track takes its sound's field again, edits not written dropped */
void ins_snd_forget(void)
{
    forget();
}

/* (store.c) an old project's record, as the track holds it after store.c loaded it (REC: 16 tracks x 16 bytes): imported
 * into every kit's sound of each track with an insert on that has no field yet */
void ins_snd_import(const u8 *rec)
{
    u32 any = 0;
    for (int t = 0; t < 16; t++) {
        copy(imp[t], rec + F_N * (u32)t);
        off_zero(imp[t]);
        any |= (u32)(imp[t][0] | imp[t][8]) ? 1u << t : 0u;
    }
    for (u32 k = 0; k < WISH_KITS; k++)
        imp_left[k] = (u16)any;
    imp_on = any != 0;
    imp_at = FRAMES_NOW;
    forget();
}

/* one pass of the import: every sound read already done -> 1 when all are */
static int import_step(void)
{
    u32 todo = 0;
    int late = FRAMES_NOW - imp_at >= IMPORT_WAIT;
    for (u32 k = 0; k < WISH_KITS; k++) {
        for (int t = 0; imp_left[k] && t < 16; t++) {
            if (!(imp_left[k] >> t & 1u))
                continue;
            u32 s = SOUND(WISH_KIT0 + WISH_KIT_BYTES * k, t);
            const struct wish *w = wish_find(s);
            if (w && (w->flags & W_WANT) && !late) {
                todo++;
                continue;
            }
            u8 v[INS_FIELD];
            if (!(w && (w->flags & (W_WANT | W_MISSING | W_LOCKED))) && wish_get(s, WT_INS, v, INS_FIELD) < 0) {
                if (put(s, imp[t]) == 0)
                    ins_snd_imported++;
                else
                    ins_snd_fails++;
            }
            imp_left[k] &= (u16)~(1u << t);
        }
    }
    return !todo;
}

/* the track's edits not written yet, into kit KIT's sounds it is leaving */
static void flush(u32 kit)
{
    for (int t = 0; t < 16; t++) {
        u32 s = SOUND(kit, t);
        u8 l[F_N];
        if (sync_at[t] != s)
            continue;
        ins_track_get(t, l);
        if (!same(l, sync[t]) && put(s, l) == 0)
            ins_snd_written++;
    }
}

/* from page.c's UI pass (wr_poll), beside fxs_poll */
void ins_snd_poll(void)
{
    u32 kit = KIT;
    if (!kit || smp_pj_begins != smp_pj_ends || trc_hold || wish_newing)
        return;                                 /* stock busy with the project: after it */
    if (!inited || smp_pj_loads != seen_loads || smp_pj_news != seen_news) {
        inited = 1;
        seen_loads = smp_pj_loads;
        seen_news = smp_pj_news;
        forget();                               /* another project: the sounds are its own */
    }
    if (imp_on) {
        if (!import_step())
            return;                             /* (the tracks wait for the import: it is what they take) */
        imp_on = 0;
    }
    int edited = ins_edits != edits_seen;
    if (edited && ins_edits != edits_last) {
        edits_last = ins_edits;
        edits_at = FRAMES_NOW;
    }
    int settled = edited && FRAMES_NOW - edits_at >= SETTLE;
    if (kit != seen_kit) {
        if (seen_kit && edited)
            flush(seen_kit);                    /* (sync_at no longer names the new kit's sounds: they are taken below) */
        seen_kit = kit;
    }
    int stale = 0;
    for (int t = 0; t < 16; t++)
        stale |= sync_at[t] != SOUND(kit, t);
    if (!stale && !settled && wish_edits == seen_ed)
        return;                                 /* nothing moved */
    for (int t = 0; t < 16; t++) {
        u32 s = SOUND(kit, t);
        u8 f[F_N], l[F_N];
        if (!field(s, f))
            continue;                           /* its record not read yet: a later pass */
        ins_track_get(t, l);
        if (sync_at[t] != s || !same(f, sync[t])) {
            if (!same(f, l)) {                  /* the sound changed: the track takes it */
                ins_track_set(t, f);
                ins_snd_applied++;
            }
            copy(sync[t], f);
            sync_at[t] = s;
        } else if (settled && !same(l, f)) {    /* the track edited: its sound takes it */
            if (put(s, l) == 0) {
                copy(sync[t], l);
                ins_snd_written++;
            } else
                ins_snd_fails++;
        }
    }
    if (settled)
        edits_seen = edits_last;
    seen_ed = wish_edits;
}

/* (table.c save_link) LIVE stored now: its track's field as the track holds it -> INS_FIELD (V), 0 none (both OFF), -1 leave
 * the record as it is (not a track of the live kit, the track not followed yet, its sound changed since the poll looked, or
 * the field already what the track holds) */
int ins_field(u32 live, u8 *v)
{
    u32 kit = KIT, o = live - (kit + 52u);
    if (!kit || o % 1163u || o / 1163u >= 16u)
        return -1;
    int t = (int)(o / 1163u);
    u8 f[F_N], *l = sync[t];
    if (imp_on || sync_at[t] != live || !field(live, f) || !same(f, l))
        return -1;
    ins_track_get(t, l);                        /* (2026-12-27, the User's DN2 2026-12-26: TAPE's MIX 127 read back 0) into
                                                 * the poll's own copy: the field the save writes is the track's, as a put's.
                                                 * Else the next poll took it for a new sound and set the track back to it,
                                                 * undoing an edit made in between (a host's SET, applied before ins_snd_poll),
                                                 * and a second save before that poll left the record as the first wrote it */
    if (same(l, f))
        return -1;
    if (!(l[0] | l[8]))
        return 0;
    v[0] = F_VERSION;
    copy(v + 1, l);
    return (int)INS_FIELD;
}
