/* The wishes record in RAM: which live sound has a record, and the record (wish.h).
 *
 * **Keyed by the live sound's address**, as LFO4's table on 1.11 (csrc/lfo4/ext.c, which passed on the
 * hardware), so correctness is one question: does every way a live sound moves carry its entry? The ways are
 * stock's memcpy and memset of a sound or of something holding sounds (hooks.S, by range: a kit, a pattern, the
 * pool), and the stored-sound loader and saver (wish_load, wish_save).
 *
 * **A sorted index, not LFO4's hash.** LFO4's 256 entries were too few for 2,192 sounds, and a copy of a block
 * (a kit, a pattern) has to find every tracked sound inside it: a hash table walks all of its slots for that, on
 * every large copy near a tracked sound. Here the keys are kept in ascending order: a lookup is a binary search
 * (13 steps at 8,192), and the sounds inside a block are one run of keys, found by one search and moved as one
 * block. An insert or a drop moves the keys after it (at most 8,192 x 6 B, on a load or an edit, never per frame).
 * Each key names an entry of 512 B in the slab; a copy copies the entry, a drop gives it back to the free stack.
 *
 * **Who calls, and when.** memcpy and memset run in every task and in interrupts. Every mutator here takes
 * wish_busy first. (2026-11-21) A copy, carry or clear (stock's memcpy / memset) that finds it taken (an interrupt's
 * copy while a task is in here, a task that preempted the holder) is queued, never dropped: the holder does it under
 * the lock before it lets go (wish_give), in the order they came; only a full queue drops one and counts
 * wish_reentered (as every other mutator that finds the lock taken still does). LFO4 measured that counter at 0 on
 * 1.11 (scripts/emu_lfo4_boot.py); the gate reads it. Before, such a copy was dropped: a kit sound copied while the
 * lock was held lost its record (and W_ATT: the attenuverter then converted it a second time, csrc/matrix/atten.c).
 * The audio interrupt never reads this table (the matrix reads per-track lists the UI task builds), and its own
 * memcpys (the voice rows, wish_voice_copy) are all smaller than a sound: it never reaches the queue
 * (scripts/emu_wish_isr.py). */
#include "wish.h"

#define KEYS ((u32 *)WISH_AT(WISH_O_KEYS))
#define SLOTS ((u16 *)WISH_AT(WISH_O_SLOTS))
#define FREE ((u16 *)WISH_AT(WISH_O_FREE))
#define HCACHE ((u16 *)WISH_AT(WISH_O_HCACHE))
#define NONE 0xFFFFu

u32 wish_n D_ = 0;                      /* keys in the index (hooks.S tests it: 0 = nothing to carry) */
u32 wish_ready D_ = 0;                  /* wish_init has run since power-on (.data is reloaded at boot) */
u8 wish_busy D_ = 0;                    /* the lock: tested and set with every interrupt masked (try_take; never tas.b) */
static u32 nfree D_ = 0;
u32 wish_reentered D_ = 0, wish_full D_ = 0;
u32 wish_loads D_ = 0, wish_links_in D_ = 0, wish_saves D_ = 0, wish_links_out D_ = 0;
u32 wish_wants D_ = 0;                  /* entries made from a link alone since store.c last looked */
u32 wish_copies D_ = 0, wish_carries D_ = 0, wish_clears D_ = 0;
volatile u32 wish_edits D_ = 0;
volatile u32 wish_newing D_ = 0;        /* (2026-12-18) stock's NEW is writing the live project (items.S wish_new_stub) */
u32 wish_save_busy D_ = 0, wish_save_lost D_ = 0, wish_save_stale D_ = 0;   /* (2026-12-17) wish.h */
volatile u32 wish_wseq D_ = 0;          /* odd while a holder changes the index or moves an entry (wish.h) */

void wish_init(void)
{
    u32 k;

    if (wish_ready)
        return;
    for (k = 0; k < WISH_N; k++)
        FREE[k] = (u16)(WISH_N - 1u - k);       /* entry 0 on top */
    nfree = WISH_N;
    for (k = 0; k < WISH_CACHE; k++)
        HCACHE[k] = NONE;
    wish_n = 0;
    wish_ready = 1;
}

struct wish *wish_entry(u32 slot)
{
    return (struct wish *)WISH_AT(WISH_O_SLAB + WISH_ENTRY * slot);
}

u32 wish_slot_of(const struct wish *w)
{
    return (u32)((const u8 *)w - WISH_AT(WISH_O_SLAB)) / WISH_ENTRY;
}

/* the first index whose key is >= key */
static u32 lower(u32 key)
{
    u32 lo = 0, hi = wish_n;

    while (lo < hi) {
        u32 mid = (lo + hi) >> 1;
        if (KEYS[mid] < key)
            lo = mid + 1;
        else
            hi = mid;
    }
    return lo;
}

/* the index's [at, wish_n) moved by `by` places (up when by > 0) */
static void shift(u32 at, s32 by)
{
    u32 k;

    if (!by)                            /* 2026-11-14: wish_carry passes 0 when it carried nothing; no walk */
        return;
    if (by > 0)
        for (k = wish_n; k-- > at;) {
            KEYS[k + (u32)by] = KEYS[k];
            SLOTS[k + (u32)by] = SLOTS[k];
            WISH_SHIFT_MOVED();
        }
    else
        for (k = at; k < wish_n; k++) {
            KEYS[k - (u32)-by] = KEYS[k];
            SLOTS[k - (u32)-by] = SLOTS[k];
            WISH_SHIFT_MOVED();
        }
}

static void copy_entry(struct wish *to, const struct wish *from)
{
    const u32 *s = (const u32 *)from;
    u32 *d = (u32 *)to;
    u32 k, words = (12u + from->len + 3u) >> 2;

    for (k = 0; k < words; k++)
        d[k] = s[k];
    wish_edits++;
}

static void clear_entry(struct wish *w)
{
    w->h0 = w->h1 = 0;
    w->len = 0;
    w->flags = 0;
    w->pad = 0;
    wish_edits++;
}

/* (2026-11-21) every interrupt masked around the queue's few words (the producer may be an interrupt, the holder a
 * task): the holder's last look at the queue and its release are one step, so nothing queued is left behind. Task
 * code here runs in supervisor mode (csrc/devtest/devtest.c irq_off, the same instructions) */
#if defined(__m68k__)
static inline u32 irq_off(void)
{
    u32 sr;
    __asm__ volatile ("move.w %%sr, %0\n\tmove.w #0x2700, %%sr" : "=d"(sr) : : "memory");
    return sr;
}

static inline void irq_restore(u32 sr)
{
    __asm__ volatile ("move.w %0, %%sr" : : "d"(sr) : "memory");
}
#else
static inline u32 irq_off(void) { return 0; }
static inline void irq_restore(u32 sr) { (void)sr; }
#endif

/* -> 1 with the lock, 0 (counted) when another caller holds it: an interrupt's copy, or a task this one interrupted.
 * (2026-12-17, lanezero) Not tas.b: on the DN2's MCF5441x "a TAS data access that does not hit in the RAMBAR is
 * non-cacheable and precise" (MCF54418RM, the MMU chapter), and "valid cache entries that match during cache-inhibited
 * accesses are neither pushed nor invalidated" (the cache chapter), while stock's ACR0 makes all of DDR copyback. So
 * tas.b set the byte in DDR and wish_give's 0 went to the cache line: the lock stayed taken in DDR until that line was
 * pushed, while every plain read (op_locked, a PEEK) saw it free. Measured on the DN2 (1.1.1 and 2.0): wish_busy read
 * 0 while wish_reentered rose ~400 a second from boot (mx_poll, 16 tracks a UI pass) and every save stored an empty
 * lane. The test and the set are now two plain accesses with every interrupt masked: one core, so nothing runs between
 * them, and every access to wish_busy goes through the same cache line (docs/design/system/wishes-lock.md) */
static int try_take(void)                /* -> 1 with the lock; 0 (not counted) when it is held */
{
    u32 sr;
    int was;

    wish_init();
    sr = irq_off();
    was = wish_busy;
    wish_busy = 0x80;
    irq_restore(sr);
    return !was;
}

int wish_take(void)
{
    if (!try_take()) {
        wish_reentered++;
        return 0;
    }
    return 1;
}

/* the queue of copies, carries and clears that found the lock taken (see the top): the holder's to do */
enum { Q_COPY = 1, Q_CARRY, Q_CLEAR, Q_SETTLE, Q_LOAD };   /* (2026-12-17) Q_SETTLE: a save made while the lock was
                                                             * taken (save_busy); Q_LOAD: a load that found it taken */
#define WISH_Q 16u
static u32 q_a[WISH_Q] D_, q_b[WISH_Q] D_, q_n[WISH_Q] D_, q_c[WISH_Q] D_;
static u8 q_op[WISH_Q] D_;
u32 wish_q_head D_ = 0, wish_q_tail D_ = 0;
u32 wish_queued D_ = 0, wish_q_max D_ = 0;   /* the checks: ops queued, the deepest the queue got */

static void run_op(u32 op, u32 a, u32 b, u32 n, u32 c);

void wish_give(void)
{
    for (;;) {
        u32 sr = irq_off();
        if (wish_q_tail == wish_q_head) {
            wish_busy = 0;
            irq_restore(sr);
            return;
        }
        u32 k = wish_q_tail % WISH_Q;
        u32 op = q_op[k], a = q_a[k], b = q_b[k], n = q_n[k], c = q_c[k];
        wish_q_tail++;
        irq_restore(sr);
        run_op(op, a, b, n, c);         /* under the lock, still held */
    }
}

/* OP now with the lock, or queued for its holder */
static void op_locked(u32 op, u32 a, u32 b, u32 n, u32 c)
{
    if (try_take()) {
        run_op(op, a, b, n, c);
        wish_give();
        return;
    }
#ifdef WISH_NO_QUEUE
    wish_reentered++;                   /* (the host tests' negative control: the build before, the op dropped) */
    return;
#endif
    u32 sr = irq_off();
    if (!wish_busy) {                   /* let go between the two looks: ours now */
        wish_busy = 0x80;
        irq_restore(sr);
        run_op(op, a, b, n, c);
        wish_give();
        return;
    }
    if (wish_q_head - wish_q_tail >= WISH_Q) {
        wish_reentered++;               /* the queue full: dropped, counted */
        irq_restore(sr);
        return;
    }
    u32 k = wish_q_head % WISH_Q;
    q_op[k] = (u8)op;
    q_a[k] = a;
    q_b[k] = b;
    q_n[k] = n;
    q_c[k] = c;
    wish_q_head++;
    wish_queued++;
    if (wish_q_head - wish_q_tail > wish_q_max)
        wish_q_max = wish_q_head - wish_q_tail;
    irq_restore(sr);
}

#define take wish_take
#define give wish_give

static struct wish *find(u32 sound)
{
    u32 i = lower(sound);

    return i < wish_n && KEYS[i] == sound ? wish_entry(SLOTS[i]) : 0;
}

static struct wish *add(u32 sound)
{
    u32 i = lower(sound);
    struct wish *w;

    if (i < wish_n && KEYS[i] == sound)
        return wish_entry(SLOTS[i]);
    if (!nfree) {
        wish_full++;
        return 0;
    }
    shift(i, 1);
    KEYS[i] = sound;
    SLOTS[i] = FREE[--nfree];
    wish_n++;
    w = wish_entry(SLOTS[i]);
    clear_entry(w);
    return w;
}

/* the index's [i, i + n) removed, their entries freed */
static void remove_run(u32 i, u32 n)
{
    u32 k;

    if (!n)
        return;
    for (k = 0; k < n; k++) {
        clear_entry(wish_entry(SLOTS[i + k]));  /* so the hash cache never answers with it */
        FREE[nfree++] = SLOTS[i + k];
    }
    shift(i + n, -(s32)n);
    wish_n -= n;
}

static void drop(u32 sound)
{
    u32 i = lower(sound);

    if (i < wish_n && KEYS[i] == sound)
        remove_run(i, 1);
}

struct wish *wish_find(u32 sound)
{
    if (!wish_ready || !wish_n)
        return 0;
    return find(sound);
}

struct wish *wish_add(u32 sound)
{
    struct wish *w;

    if (!sound || !take())
        return 0;
    wish_mut_on();
    w = add(sound);
    wish_mut_off();
    give();
    return w;
}

void wish_drop(u32 sound)
{
    if (!wish_n || !take())
        return;
    wish_mut_on();
    drop(sound);
    wish_mut_off();
    give();
}

/* (2026-11-19, csrc/matrix/atten.c) a converted sound's copies (W_ATT: its DEPs the attenuverters), for the UI pass
 * to store unless they land in the playing kit (mxa_moved): a sound copied into the pool (a sound lock plays it as
 * stock does, DEP its depth) must hold C. A ring, written under the table's lock, read by the UI pass */
#define WISH_ATT_RING 32u
u32 wish_att_ring[WISH_ATT_RING] D_;
u32 wish_att_head D_ = 0, wish_att_tail D_ = 0, wish_att_lost D_ = 0;

static void att_moved(const struct wish *from, u32 dst)
{
    if (!(from->flags & W_ATT))
        return;
    if (wish_att_head - wish_att_tail >= WISH_ATT_RING) {
        wish_att_lost++;
        return;
    }
    wish_att_ring[wish_att_head % WISH_ATT_RING] = dst;
    wish_att_head++;
}

/* one sound copied over another: the copy holds what the source holds, or nothing */
static void copy_held(u32 dst, u32 src)
{
    struct wish *from, *to;

    wish_copies++;
    from = find(src);
    if (!from)
        drop(dst);
    else if ((to = add(dst)) != 0) {
        copy_entry(to, find(src));      /* add() moved keys, not entries: from is still good */
        att_moved(to, dst);
    }
}

void wish_copy(u32 dst, u32 src)
{
    if (!wish_n || dst == src)
        return;
    op_locked(Q_COPY, dst, src, 0, 0);
}

/* a block of N bytes copied from SRC to DST: every tracked sound that starts inside the source is now also at the
 * same offset in the destination, and nothing that was tracked inside the destination is any more. The copies are
 * made before the destination's old entries go, so a source inside the destination (an overlap) is read whole. */
static void carry_held(u32 dst, u32 src, u32 n)
{
    u32 *at = (u32 *)WISH_AT(WISH_O_CARRY);        /* as many as the table holds: no batch limit */
    u16 *made = (u16 *)WISH_AT(WISH_O_CARRY + 4u * WISH_N);
    u32 i, j, k, taken = 0;

    wish_carries++;
    for (i = lower(src); i < wish_n && KEYS[i] - src < n; i++) {
        if (!nfree) {
            wish_full++;                /* the rest are not carried: counted, never carried wrong */
            break;
        }
        made[taken] = FREE[--nfree];
        copy_entry(wish_entry(made[taken]), wish_entry(SLOTS[i]));
        att_moved(wish_entry(made[taken]), dst + (KEYS[i] - src));
        at[taken++] = dst + (KEYS[i] - src);
    }
    i = lower(dst);
    for (j = i; j < wish_n && KEYS[j] - dst < n; j++)
        ;
    remove_run(i, j - i);
    shift(i, (s32)taken);
    for (k = 0; k < taken; k++) {
        KEYS[i + k] = at[k];
        SLOTS[i + k] = made[k];
    }
    wish_n += taken;
}

void wish_carry(u32 dst, u32 src, u32 n)
{
    if (!wish_n || dst == src || !n)
        return;
    op_locked(Q_CARRY, dst, src, n, 0);
}

/* N bytes overwritten at AT: no tracked sound starts inside them any more */
static void clear_held(u32 at, u32 n)
{
    u32 i, j;

    wish_clears++;
    i = lower(at);
    for (j = i; j < wish_n && KEYS[j] - at < n; j++)
        ;
    remove_run(i, j - i);
}

void wish_clear(u32 at, u32 n)
{
    if (!wish_n || !n)
        return;
    op_locked(Q_CLEAR, at, 0, n, 0);
}

/* (2026-12-17) a save made while the lock was taken (save_busy) linked LIVE's record by H0:H1; the holder finishes it
 * as a save under the lock would have: re-hashed if edited, filed for the +Drive, put in the hash cache. Edited again
 * in between (another hash now): the link names a record no entry holds, counted */
static void settle_held(u32 live, u32 h0, u32 h1)
{
    struct wish *w = find(live);

    if (!w)
        return;
    if ((w->flags & W_DIRTY) && w->len) {
        wish_hash(w->rec, w->len, &w->h0, &w->h1);
        w->flags &= (u8)~(W_DIRTY | W_DISK);
    }
    if (w->h0 != h0 || w->h1 != h1) {
        wish_save_stale++;
        return;
    }
    if (!(w->flags & (W_DISK | W_WANT)) && wish_enqueue(w) == 0)
        w->flags |= W_DISK;
    wish_cache_put(w);
}

static void load_held(u32 live, u32 h0, u32 h1, u32 len, u32 version);

static void run_op(u32 op, u32 a, u32 b, u32 n, u32 c)
{
    if (!wish_n && op != Q_LOAD)        /* (queued: the table may have emptied meanwhile; a load makes it) */
        return;
    wish_mut_on();
    if (op == Q_COPY)
        copy_held(a, b);
    else if (op == Q_CARRY)
        carry_held(a, b, n);
    else if (op == Q_SETTLE)
        settle_held(a, b, n);
    else if (op == Q_LOAD)
        load_held(a, b, n, c & 0xFFFFu, c >> 16);
    else
        clear_held(a, n);
    wish_mut_off();
}

/* hooks.S: stock's memcpy(dst, src, n) and memset(dst, fill, n), only when n >= a sound and wish_n != 0 */
void wish_on_memcpy(u32 dst, u32 src, u32 n)
{
    if (n == WISH_SOUND)
        wish_copy(dst, src);
    else
        wish_carry(dst, src, n);
}

void wish_on_memset(u32 dst, u32 fill, u32 n)
{
    (void)fill;
    wish_clear(dst, n);
}

/* -- the hash cache: an entry that holds a record, by its hash (a load finds its record without the +Drive) -- */

void wish_cache_put(const struct wish *w)
{
    if (wish_ready && !(w->flags & (W_DIRTY | W_WANT)))
        HCACHE[w->h0 & (WISH_CACHE - 1u)] = (u16)wish_slot_of(w);
}

/* checked: the slot may since hold another record, or none (its key gone) */
struct wish *wish_cache_get(u32 h0, u32 h1)
{
    u32 s;
    struct wish *w;

    if (!wish_ready || (s = HCACHE[h0 & (WISH_CACHE - 1u)]) == NONE)
        return 0;
    w = wish_entry(s);
    if (w->h0 != h0 || w->h1 != h1 || !w->len || (w->flags & (W_DIRTY | W_WANT)))
        return 0;
    return w;                           /* (a freed entry is cleared: remove_run) */
}

/* -- the link -- */

static u32 get16(const u8 *s, u32 id)
{
    return (u32)s[WL_STORED(id)] << 8 | s[WL_STORED(id) + 1u];
}

static void put16(u8 *s, u32 id, u32 v)
{
    s[WL_STORED(id)] = (u8)(v >> 8);
    s[WL_STORED(id) + 1u] = (u8)v;
}

/* -> the link's version (1: our fields alone; 2: Multitone's shared envelope) and the link, 0 when the lane holds
 * none this build reads (stock's zeros, another firmware's bytes, a link version from a later build) */
int wish_link_read(const u8 *stored, u32 *h0, u32 *h1, u32 *len)
{
    u32 head = get16(stored, WL_ID_HEAD);

    if (head != (WL_MAGIC << 8 | WL_VERSION) && head != (WL_MAGIC << 8 | 2u))
        return 0;
    *h0 = get16(stored, WL_ID_HASH) << 16 | get16(stored, WL_ID_HASH + 4u);
    *h1 = get16(stored, WL_ID_HASH + 8u) << 16 | get16(stored, WL_ID_HASH + 12u);
    *len = get16(stored, WL_ID_LEN);
    if (!*len || *len > WISH_MAX || get16(stored, WL_ID_CHECK) != mt_link_check(head, *h0, *h1, *len))
        return 0;
    return (int)(head & 0xFFu);
}

void wish_link_write(u8 *stored, u32 h0, u32 h1, u32 len, u32 version)
{
    u32 head = WL_MAGIC << 8 | version;

    put16(stored, WL_ID_HEAD, head);
    put16(stored, WL_ID_HASH, h0 >> 16);
    put16(stored, WL_ID_HASH + 4u, h0);
    put16(stored, WL_ID_HASH + 8u, h1 >> 16);
    put16(stored, WL_ID_HASH + 12u, h1);
    put16(stored, WL_ID_LEN, len);
    put16(stored, WL_ID_CHECK, mt_link_check(head, h0, h1, len));
}

/* LIVE gets the record H0:H1 (LEN bytes, link VERSION), under the lock */
static void load_held(u32 live, u32 h0, u32 h1, u32 len, u32 version)
{
    struct wish *w = add(live);
    const struct wish *have;

    if (!w)
        return;
    have = wish_cache_get(h0, h1);
    if (have && have != w)
        copy_entry(w, have);
    else if (have != w) {
        clear_entry(w);
        w->h0 = h0;
        w->h1 = h1;
        w->len = (u16)len;
        w->flags = (u8)(W_WANT | W_DISK | (version == 2 ? W_V2 : 0));   /* store.c reads the cell */
        wish_wants++;
    }
    w->flags &= (u8)~W_ATT;                     /* (2026-11-19) a loaded sound is stored: its DEP is C until it is
                                                 * converted (csrc/matrix/atten.c) */
}

/* hooks.S, at the end of stock's stored -> live (0x400dd34e): the loaded sound has the stored sound's record.
 * (2026-12-17) The lock taken: queued for its holder, as a copy is (op_locked), never dropped: the link's words are
 * read now, the stored sound may be gone when the holder lets go */
void wish_load(u32 live, const u8 *stored)
{
    u32 h0, h1, len;
    int version;

    wish_loads++;
    wish_edits++;                               /* (2026-11-19) a sound loaded: the matrix lays its track out again (its
                                                 * DEP, the attenuverter, converted: csrc/matrix/atten.c) */
    if ((version = wish_link_read(stored, &h0, &h1, &len)) == 0) {
        wish_drop(live);
        return;
    }
    wish_links_in++;
    op_locked(Q_LOAD, live, h0, h1, (len & 0xFFFFu) | (u32)version << 16);
}

/* hooks.S, at the end of stock's live -> stored (0x400dd80a): stock has written the lane as zeros; a sound with a
 * record gets its link, and the record goes to the +Drive if it is not there yet */
/* (2026-12-17, lanezero) wish_save with the lock taken. Its holder is a caller this save interrupted (a task it
 * preempted, the code under an interrupt): it cannot run again until this returns, so waiting for it would never end
 * (and no stock delay call is known here). Every change to the index or move of an entry is bracketed by wish_wseq
 * (wish.h): even, the table is whole, and stays so until this returns. The link is then written from it without
 * changing anything; what a save under the lock would change (the hash of a record edited since, the +Drive's queue)
 * is queued for the holder (Q_SETTLE). A converted sound whose record must take a new DEP (mxa_save_ro) cannot be
 * linked without that change: its stored DEP is still C, as a stock unit reads it, and it is counted (wish_save_lost) */
static void save_busy(u8 *stored, u32 live)
{
    u32 seq = wish_wseq, h0, h1;
    struct wish *w;

    wish_save_busy++;
    if (seq & 1u) {
        wish_save_lost++;                       /* the holder is mid-change: nothing can be read */
        return;
    }
    w = find(live);
    if (!w)
        return;                                 /* no record: the zero lane is the answer */
#ifndef WISH_HOST
    if (mxa_save_ro(w, stored, live) > 0) {
        wish_save_lost++;
        return;
    }
#endif
    if (w->flags & W_DIRTY) {
        if (!w->len)
            return;                             /* emptied: a save under the lock drops it, no link either */
        wish_hash(w->rec, w->len, &h0, &h1);
    } else {
        h0 = w->h0;
        h1 = w->h1;
    }
    if (wish_wseq != seq) {
        wish_save_lost++;
        return;
    }
    wish_link_write(stored, h0, h1, w->len, (w->flags & W_V2) ? 2u : 1u);
    wish_links_out++;
    if ((w->flags & W_DIRTY) || !(w->flags & (W_DISK | W_WANT)))
        op_locked(Q_SETTLE, live, h0, h1, 0);
}

void wish_save(u8 *stored, u32 live)
{
    struct wish *w;

    wish_saves++;
    if (!wish_n)
        return;
    if (!take()) {
#ifdef WISH_NO_BUSY_SAVE                        /* (the host tests' negative control: the build before, no link) */
        (void)save_busy;
#else
        save_busy(stored, live);
#endif
        return;
    }
    wish_mut_on();
    w = find(live);
#ifndef WISH_HOST
    if (w)
        mxa_save(w, stored, live);              /* (2026-11-19) a converted sound stored as stock reads it (atten.c) */
#endif
    if (w && (w->flags & W_DIRTY)) {
        if (!w->len) {
            drop(live);
            w = 0;
        } else {
            wish_hash(w->rec, w->len, &w->h0, &w->h1);
            w->flags &= (u8)~(W_DIRTY | W_DISK);
        }
    }
    if (w) {
        wish_link_write(stored, w->h0, w->h1, w->len, (w->flags & W_V2) ? 2u : 1u);
        wish_links_out++;
        if (!(w->flags & (W_DISK | W_WANT)) && wish_enqueue(w) == 0)
            w->flags |= W_DISK;
        wish_cache_put(w);
    }
    wish_mut_off();
    give();
}
