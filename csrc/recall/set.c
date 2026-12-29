/* Overbridge's SET 10 1d with our data (recall.h). trc_set takes the place of stock's unpacker call (jsr 0x40133c20 at
 * 0x400d70ba): it looks at what lies behind the image's frame, gives stock that frame alone (with anything behind it stock
 * refuses the whole recall), and keeps a trailer that passes every check. trc_load takes the place of the load's call
 * (jsr 0x400403d6 at 0x400d70fa): while stock makes the image live, each link's record comes from the trailer (table.c
 * load_held), so no +Drive cell is needed. trc_poll then, in the UI pass, makes the rest live: inserts, send page 2,
 * tuning, PERFORM, the sample list. Until it has, trc_hold keeps their own polls from taking the old project's values for
 * the new one's. Then it files what a power-off would lose, for a recalled project is in no slot: tuning, PERFORM and other
 * firmwares' sections (unsaved.c), each record in its cell. Stock's worker needs about a second to make the working image the
 * recalled project's, so ours is on the +Drive before it.
 *
 * A trailer that fails one check is not used at all: the image loads as stock loads it, and the screen says so.
 *
 * Who owns the blocks: the USB task from TS_IDLE until it posts TS_LOADED, then the UI pass until TS_IDLE. A SET waits for
 * TS_IDLE, so one recall is whole before the next begins. */
#include "recall.h"

#define UNPACK ((u32 (*)(u32, u32, u32, struct trc_vec *))0x40133C20u)
#define LOAD ((u32 (*)(u32, u32))0x400403D6u)                  /* (project, image) -> its low byte 0: not loaded */
#define WAITS 40000u                    /* +Drive reads waited for the recall before, about 20 s */
#define FILED_A_PASS 8u                 /* records filed in one UI pass */
#define BOOT_FRAMES 15000u              /* 10 s: the polls' own power-on work */

enum { TS_IDLE, TS_HELD, TS_LOADING, TS_LOADED, TS_POOL };
volatile u32 trc_state D_ = TS_IDLE, trc_hold D_ = 0;
volatile u32 trc_sets D_ = 0, trc_result D_ = 0, trc_given D_ = 0, trc_missing D_ = 0;    /* (the checks read these) */
volatile u32 trc_loads D_ = 0;                  /* recalls loaded */
static u32 t_at D_ = 0;                         /* the trailer, a copy of our own */
static u32 t_set D_ = 0;                        /* .. a struct trc_set: where each record is in it */
static volatile u32 index_now D_ = 0;           /* .. while the records table may ask (cleared under its lock) */
static u32 keep_at D_ = 0, keep_n D_ = 0, keep_loads D_ = 0, keep_news D_ = 0;
static u32 loaded_at D_ = 0, ring_at D_ = 0, filed D_ = 0;

extern volatile u32 smp_pj_loads, smp_pj_news, ins_wr_head;
extern int tn_ok(const u8 *b), pf_ok(const u8 *b), tn_owner, pf_owner, ins_st_booted, smp_booted;
extern void tn_recall(int how, const u8 *b), pf_recall(int how, const u8 *b);
extern void ins_st_recall(int how, const u8 *ins, const u8 *fx, u32 old_writes);
extern int smp_pl_recall(const u8 *list, u32 n, const u8 *folders, u32 nf), smp_pl_settled(void);
extern u32 smp_pl_absent;

static void give_back(u32 *block)
{
    u32 b = *block;

    *block = 0;
    if (b)
        TRC_DELETE(b);
}

static void let_go(void)
{
    give_back(&t_at);
    give_back(&t_set);
}

/* -- the checks ------------------------------------------------------------------------------------------------- */

/* every part of Wishes' section as this build knows it, or not there -> 1 */
static int parts_fit(const struct mrl_sec *s)
{
    const u8 *d;
    u32 n;

    if (!mrl_parts_ok(s))
        return 0;
    return (!mrl_part_find(s, RP_INSERTS, &d, &n) || n == RP_INSERTS_N)
           && (!mrl_part_find(s, RP_SEND2, &d, &n) || n == RP_SEND2_N)
           && (!mrl_part_find(s, RP_TUNING, &d, &n) || (n == RP_TUNING_N && tn_ok(d)))
           && (!mrl_part_find(s, RP_PERFORM, &d, &n) || (n == RP_PERFORM_N && pf_ok(d)))
           && (!mrl_part_find(s, RP_FOLDERS, &d, &n) || (!(n % META_FOLDER_BYTES) && n <= META_FOLDERS * META_FOLDER_BYTES))
           && (!mrl_part_find(s, RP_SAMPLES, &d, &n) || trc_list_ok(d, n))
           && (!mrl_part_find(s, RP_CMP3, &d, &n) || n == RP_CMP3_N);
}

/* section 1's records by their hash, each with its place in the trailer -> 1, 0: not whole */
static int make_index(const u8 *t, struct trc_set *s)
{
    struct mrl_sec sec;
    struct mrl_rec r;
    const u8 *stamp;
    u32 at, stamp_n;
    int k, n;

    trc_clear(s);
    if (!mrl_find(t, MT_SEC_KERNEL, &sec))
        return 1;
    n = mrl_records(&sec, &stamp, &stamp_n, &at);
    if (n < 0 || n > (int)TRC_LINKS)
        return 0;
    for (k = 0; k < n; k++) {
        struct trc_link *l;
        if (!mrl_rec(&sec, &at, &r))
            return 0;
        l = trc_add(s, r.kind, r.spelling, r.h0, r.h1, r.n);
        if (l)
            l->at = (u32)(r.rec - t);
    }
    return 1;
}

static u32 of_check(int r)
{
    return r == MRL_OK ? TR_WHOLE : r == MRL_FOREIGN ? TR_FOREIGN : r == MRL_NEWER ? TR_NEWER
           : r == MRL_OTHER_IMAGE ? TR_OTHER : TR_DAMAGED;
}

/* the N bytes at T behind the packed image (F bytes at P), the mark M in the unpacked one: what they are, and a copy of
 * them kept when they are whole. The copy's memory is asked for only now: stock's unpacker does not check its own */
static u32 judge(const u8 *p, u32 f, u32 n, const u8 *m)
{
    const u8 *t = p + f;
    struct mrl_sec s;
    u32 flags = 0, body = 0, why, k;
    int marked = mrl_mark_read(m, &flags, &body);

    if (!n)
        return !marked ? TR_NONE : !flags ? TR_EMPTY : TR_MISSING;
    why = of_check(mrl_check(t, n, mrl_crc(0, p, f)));
    if (why != TR_WHOLE)
        return why;
    if (!marked || !(flags & MRL_M_FOLLOWS) || body != mrl_body_crc(t))
        return TR_OTHER;
    if (mrl_find(t, MT_SEC_WISHES, &s) && !parts_fit(&s))
        return TR_DAMAGED;
    t_set = TRC_NEW(sizeof(struct trc_set));
    t_at = t_set ? TRC_NEW(n) : 0;
    if (!t_at)
        return TR_MEMORY;
    if (!make_index(t, (struct trc_set *)t_set))
        return TR_DAMAGED;
    for (k = 0; k < n; k++)
        ((u8 *)t_at)[k] = t[k];
    return TR_WHOLE;
}

static int wait_idle(void)                      /* the recall before this one, whole in the UI pass -> 1 */
{
    u32 k, io;

    if (trc_state == TS_IDLE || trc_state == TS_HELD)
        return 1;                               /* (held and never loaded: stock refused that image) */
    io = TRC_NEW(512u);
    for (k = 0; io && trc_state != TS_IDLE; k++)
        if (k >= WAITS || wish_cell_read(0, 0, (u8 *)io) < 0)
            break;                              /* (the read gives the other tasks their time) */
    give_back(&io);
    return trc_state == TS_IDLE;
}

/* the N bytes at FIRST, ASKED: the player has said YES to them -> stock's unpacker's answer; V left empty: stock loads nothing */
static u32 set_one(u32 ctx, u32 first, u32 n, struct trc_vec *v, int asked)
{
    u32 f = mrl_frame((const u8 *)first, n), r, k;

    trc_sets++;
    if (!wait_idle()) {
        trc_say("RECALL BUSY, AGAIN", 50u);
        return 0;                               /* nothing unpacked: stock loads nothing */
    }
    let_go();
    trc_state = TS_IDLE;
    trc_result = TR_NONE;
    trc_given = trc_missing = 0;
    r = UNPACK(ctx, first, first + (f ? f : n), v);
    if (!f || v->end - v->begin != TRC_IMAGE)
        return r;                               /* (no whole image: stock's own answer to it) */
    trc_result = judge((const u8 *)first, f, n - f, (const u8 *)(v->begin + MRL_MARK_AT));
    if (trc_result == TR_WHOLE && !asked && trc_ask((const u8 *)first, n, (const u8 *)first + f)) {
        let_go();
        trc_result = TR_NONE;
        v->end = v->begin;                      /* as an image that stock could not unpack: nothing loads now */
        return 0;
    }
    if (trc_result != TR_WHOLE)
        let_go();
    for (k = 0; trc_result != TR_NONE && k < MRL_MARK; k++)
        ((u8 *)(v->begin + MRL_MARK_AT))[k] = 0;        /* (a later save by any firmware must not promise a trailer) */
    trc_state = TS_HELD;
    return r;
}

u32 trc_set(u32 ctx, u32 first, u32 last, struct trc_vec *v)
{
    u32 n = last - first, r;
    int asked = trc_ask_take(&first, &n);       /* after a YES the kept message takes the place of ours */

    if (asked < 0)
        return 0;
    r = set_one(ctx, first, n, v, asked);
    if (asked)
        trc_ask_done();
    return r;
}

/* -- the load --------------------------------------------------------------------------------------------------- */

/* table.c load_held, under the table's lock: W, an entry made from a link alone, gets its record from the trailer -> 1.
 * Not W_DISK: no cell of this +Drive is known to hold it, so the next save files it */
int trc_record(struct wish *w)
{
    const struct trc_set *s = (const struct trc_set *)index_now;
    const struct trc_link *l = s ? trc_find(s, w->h0, w->h1) : 0;
    u32 k, v2 = w->flags & W_V2;

    if (!l || l->len != w->len)
        return 0;
    for (k = 0; k < l->len; k++)
        w->rec[k] = ((const u8 *)t_at)[l->at + k];
    w->flags = (u8)(v2 | (wish_tlv_locked(w->rec, w->len, v2 ? 2u : 1u) ? W_LOCKED : 0));
    wish_cache_put(w);
    trc_given++;
    return 1;
}

static int others(const struct mrl_sec *s)
{
    return s->number != MT_SEC_KERNEL && s->number != MT_SEC_WISHES;
}

/* the sections of other firmwares, kept byte for byte for the next GET (get.c) -> why the player should know, or 0 */
static const char *keep_others(void)
{
    struct mrl_sec s;
    u32 at, n = 0, must = 0, k;

    give_back(&keep_at);
    keep_n = 0;
    if (!t_at)
        return 0;
    for (at = 0; mrl_next((const u8 *)t_at, &at, &s);)
        if (others(&s)) {
            n += MRL_SEC_HEAD + s.n;
            must |= s.flags & MRL_MUST;
        }
    if (!n)
        return 0;
    keep_at = TRC_NEW((n + 511u) & ~511u);      /* (whole sectors: unsaved.c) */
    if (!keep_at)
        return "RECALL: NO MEMORY";
    for (at = 0; mrl_next((const u8 *)t_at, &at, &s);)
        for (k = 0; others(&s) && k < MRL_SEC_HEAD + s.n; k++)
            ((u8 *)keep_at)[keep_n++] = (s.d - MRL_SEC_HEAD)[k];
    keep_loads = smp_pj_loads;
    keep_news = smp_pj_news;
    return must ? "PART NOT SUPPORTED" : 0;
}

/* every section of N bytes whole, and the live project's from here on (unsaved.c: after a power-off) */
int trc_keep(u32 block, u32 n)
{
    const u8 *p = (const u8 *)block;
    u32 at = 0;

    while (at < n && n - at >= MRL_SEC_HEAD && mrl_be32(p + at + 4u) <= n - at - MRL_SEC_HEAD)
        at += MRL_SEC_HEAD + mrl_be32(p + at + 4u);
    if (at != n || trc_kept_n())
        return 0;
    give_back(&keep_at);
    keep_at = block;
    keep_n = n;
    keep_loads = smp_pj_loads;
    keep_news = smp_pj_news;
    return 1;
}

u32 trc_kept_n(void)
{
    return keep_at && keep_loads == smp_pj_loads && keep_news == smp_pj_news ? keep_n : 0u;
}

void trc_kept(struct mrl_w *w, u32 lo, u32 hi)
{
    const u8 *p = (const u8 *)keep_at;
    u32 at = 0, n = trc_kept_n();

    while (at < n) {
        u32 number = mrl_be16(p + at), bytes = mrl_be32(p + at + 4u);
        if (number >= lo && number <= hi) {
            mrl_section(w, number, mrl_be16(p + at + 2u));
            mrl_bytes(w, p + at + MRL_SEC_HEAD, bytes);
        }
        at += MRL_SEC_HEAD + bytes;
    }
}

static const char *words_of(u32 why)
{
    static const char *const W[] = {0, 0, 0, "RECALL DATA MISSING", "RECALL DATA DAMAGED", "RECALL DATA TOO NEW",
                                    "RECALL DATA UNKNOWN", "RECALL DATA MISMATCH", "RECALL: NO MEMORY"};
    _Static_assert(sizeof W / sizeof W[0] == TR_N, "a text for each result");
    return W[why];
}

u32 trc_load(u32 project, u32 image)
{
    const char *say;
    u32 r;

    if (trc_state != TS_HELD)                   /* (an image that did not come through trc_set whole) */
        trc_result = TR_NONE;
    ring_at = ins_wr_head;                      /* the slots stock wrote until here are the project's before */
    trc_hold = 1;
    index_now = t_set;
    trc_state = TS_LOADING;
    r = LOAD(project, image);
    if (!(r & 0xFFu)) {                         /* stock did not take it: the project before stays */
        trc_result = TR_NONE;
        trc_state = TS_POOL;                    /* (the UI pass gives the blocks back) */
        trc_hold = 0;
        return r;
    }
    say = keep_others();
    if (words_of(trc_result))
        say = words_of(trc_result);
    trc_loads++;
    if (say)
        trc_say(say, 50u);
    loaded_at = TRC_LIVE_FRAMES;
    trc_state = TS_LOADED;
    return r;
}

/* -- the UI pass ------------------------------------------------------------------------------------------------ */

int trc_busy(void)
{
    return trc_state == TS_LOADING || trc_state == TS_LOADED || trc_state == TS_POOL;
}

/* TAG's bytes of the trailer's section 3, 0: none */
static const u8 *part(u32 tag, u32 *n)
{
    struct mrl_sec s;
    const u8 *d = 0;

    *n = 0;
    if (!t_at || !mrl_find((const u8 *)t_at, MT_SEC_WISHES, &s) || !mrl_part_find(&s, tag, &d, n))
        return 0;
    return d;
}

static void apply(void)
{
    /* 0: what is live stays (an image without our data), 1: the trailer's, 2: a project that had nothing of ours */
    int how = trc_result == TR_WHOLE ? 1 : trc_result == TR_EMPTY ? 2 : 0;
    u32 n, nf;
    extern void cmp3_recall(int how, const u8 *f);  /* (2.2.0) csrc/cmp3/cmp3.c */
    const u8 *a, *b = part(RP_CMP3, &n), *folders;

    cmp3_recall(how == 1 && !b ? 0 : how, b);   /* (before ins_st_recall: its record 128 keeps CMP3's too) */
    a = part(RP_INSERTS, &n);
    b = part(RP_SEND2, &n);
    ins_st_recall(how, a, b, ring_at);
    b = part(RP_TUNING, &n);
    tn_recall(how == 1 && !b ? 0 : how, b);
    b = part(RP_PERFORM, &n);
    pf_recall(how == 1 && !b ? 0 : how, b);
    folders = part(RP_FOLDERS, &nf);
    b = part(RP_SAMPLES, &n);
    smp_pl_absent = 0;
    if ((b || how == 2) && !smp_pl_recall(b, n, folders, nf / META_FOLDER_BYTES) && n)
        smp_pl_absent = SMP_PL_NONE;
    filed = 0;
    if (uns_recalled(keep_at, trc_kept_n()))
        trc_say("PART NOT FILED", 50u);         /* (too large for its place, or the +Drive did not take it: until the power goes) */
}

/* the next records of the trailer each in its cell of this +Drive -> 1 all done */
static int file_records(void)
{
    struct trc_set *s = (struct trc_set *)t_set;
    u32 k;

    for (k = 0; s && filed < s->n && k < FILED_A_PASS; k++, filed++) {
        const struct trc_link *l = &s->l[filed];
        if (!wish_file_record(l->kind, l->ver & 0x7Fu, l->h0, l->h1, (const u8 *)t_at + l->at, l->len, s->io))
            return 1;                           /* (not now: each object's next save files them) */
    }
    return !s || filed >= s->n;
}

static void say_missing(u32 n)
{
    static const char W[] = " SAMPLES MISSING";
    char s[24];
    u32 at = 0, k, d;

    if (n == SMP_PL_NONE) {
        trc_say("SAMPLES NOT RECALLED", 50u);
        return;
    }
    for (d = 100u; d; d /= 10u)
        if (n >= d || d == 1u)
            s[at++] = (char)('0' + n / d % 10u);
    for (k = 0; k < sizeof W; k++)
        s[at++] = W[k];
    trc_say(s, 50u);
}

static void finish(void)
{
    if (wish_busy || !wish_take())
        return;                                 /* a load still queued for the table may ask for its record: next pass */
    index_now = 0;
    wish_give();
    let_go();
    trc_missing = trc_result == TR_NONE ? 0u : smp_pl_absent;
    if (trc_missing)
        say_missing(trc_missing);
    trc_state = TS_IDLE;
}

static int booted(void)                         /* the polls' power-on work is done, or will not be */
{
    return (ins_st_booted && tn_owner != -2 && pf_owner != -2 && smp_booted == 2)
           || TRC_LIVE_FRAMES - loaded_at > BOOT_FRAMES;
}

/* once a UI pass (page.c wr_poll), before the polls it holds */
void trc_poll(void)
{
    trc_ask_poll();
    if (trc_state == TS_LOADED && booted()) {
        apply();
        trc_hold = 0;
        trc_state = TS_POOL;
        return;
    }
    if (trc_state == TS_POOL && file_records() && smp_pl_settled())
        finish();                               /* (the sample list is read until pools.c has switched) */
    if (!trc_busy())
        uns_poll();
}
