/* Overbridge's GET 20 1d with our data (recall.h): trc_get takes the place of stock's packer call (jsr 0x40133c14 at
 * 0x400d6176) and answers as it does, the length stock sends from the vector's first byte. The trailer is made first, the
 * 16-byte mark that names it goes into the image for the time of the packing, then the trailer goes behind the packed
 * image.
 *
 * All or nothing: when a part cannot be read, there is no memory, or the whole is larger than stock's receiver takes back,
 * the image goes out as stock's, its mark says so, and so does the screen. A project with nothing of ours in it gets no
 * trailer, so that stock can open the song; its mark says that nothing is missing.
 *
 * Runs in stock's USB message task. It changes nothing of the project. */
#include "recall.h"

#define PACK ((u32 (*)(u32, u32, u32, struct trc_vec *))0x40133C14u)
#define STAMP_MAX WISH_MAX              /* room kept for the stamp until the settings' record is there */
_Static_assert(STAMP_MAX <= 512u, "the stamp is kept in the block's sector meanwhile");
#define SLACK 4096u                     /* the sample list may grow between the count and the writing */
#define WAITS 2000u                     /* +Drive reads waited for the project to be one moment's, 1 s about .. */
#define WAIT_FRAMES 15000u              /* .. and 10 s by the audio's clock, whichever is longer .. */
#define WAITS_MOST 40000u               /* .. but never more reads than these */
#define TRIES 3u                        /* trailers made when the links move meanwhile */

/* Stock's worker (a task of lower priority than ours) writes every change of the project into the working image, the image
 * that GET sends: one job a change, in their order (0x400f25f8 posts, 0x400f2498 runs the first and takes it off after). A
 * recall posts about 4,650 of them, and GETs without a pause keep the worker from all of them: each sent the project before
 * the recall (measured on the DN2, 2026-12-18). So when a job waits, or one of our records changed since (wish_edits: an edit
 * of a record alone writes nothing into the image, only the sound's announce after it posts a job), GET first saves the whole
 * live project into the image as the worker's own job does (0x4003e212). The jobs left write the same values again. Its queue
 * is a std::deque: the same first and next free place, none is left and none is running */
#define SAVE_INTO ((u32 (*)(u32, u32, u32, u32, const u32 *))0x400E15F8u)      /* (image, live, 0, all of it, progress) */
#define LIVE_PROJECT 0x41219970u
#define WORKER (*(const u32 *volatile *)0x44648930u)
#define JOB_FIRST 11u
#define JOB_NEXT 15u

static u32 saved_edits D_ = 0;                  /* wish_edits before the last of these saves */
volatile u32 trc_refreshed D_ = 0;              /* GETs that saved the live project into the image first */
volatile u32 trc_gets D_ = 0, trc_why D_ = 0, trc_sent D_ = 0, trc_records D_ = 0, trc_lost D_ = 0;

extern void lc_msg_local(const char *text, u32 dur_100ms);      /* csrc/livectl/msg.c: our message box, 20 letters */
void trc_say(const char *text, u32 dur_100ms)
{
    lc_msg_local(text, dur_100ms);
}

static void move_down(u8 *to, const u8 *from, u32 n)
{
    u32 k;

    if (to != from)
        for (k = 0; k < n; k++)
            to[k] = from[k];
}

/* the kernel's section of the settings' record (REC, N bytes, spelt VER) -> its bytes' length, 0 none */
static u32 stamp_of(const u8 *rec, u32 n, u32 ver, const u8 **d)
{
    u32 at, len;

    if (!mt_sec_find(rec, n, ver, MT_SEC_KERNEL, &at, &len))
        return 0;
    *d = rec + at;
    return len;
}

/* section 1 into W: every record in its place, then the ones found moved together behind the stamp -> why not, or 0 */
static u32 put_records(struct mrl_w *w, struct trc_set *s)
{
    u32 k, to, stamp_n = 0, found = 0, stamp_at;
    const u8 *stamp = 0;
    u8 *keep = s->io, *t = w->p;

    mrl_section(w, MT_SEC_KERNEL, 0);
    stamp_at = w->at;
    mrl_room(w, 2u + STAMP_MAX + 2u);
    for (k = 0; k < s->n; k++) {
        s->l[k].at = w->at + MRL_REC_HEAD;
        mrl_room(w, MRL_REC_HEAD + s->l[k].len);
    }
    if (w->full)
        return TW_SIZE;
    if (!t)
        return 0;
    trc_fill(s, t);
    if (trc_fetch_cells(s, t) != 0)
        return TW_DRIVE;
    if (s->n && s->l[0].kind == WI_PROJECT && (s->l[0].ver & 0x80u))
        stamp_n = stamp_of(t + s->l[0].at, s->l[0].len, s->l[0].ver & 0x7Fu, &stamp);
    for (k = 0; k < stamp_n; k++)
        keep[k] = stamp[k];
    to = stamp_at + 2u + stamp_n + 2u;
    for (k = 0; k < s->n; k++) {
        struct trc_link *l = &s->l[k];
        if (!(l->ver & 0x80u))
            continue;
        move_down(t + to + MRL_REC_HEAD, t + l->at, l->len);
        w->at = to;
        mrl_u8(w, l->kind);
        mrl_u8(w, l->ver & 0x7Fu);
        mrl_u16(w, l->len);
        mrl_u32(w, l->h0);
        mrl_u32(w, l->h1);
        to = w->at + l->len;
        found++;
    }
    w->at = stamp_at;
    mrl_u16(w, stamp_n);
    mrl_bytes(w, keep, stamp_n);
    mrl_u16(w, found);
    w->at = to;
    trc_records = found;
    trc_lost = s->n - found;
    return 0;
}

/* Wishes' section into W, twice alike: an edit in between would leave half of it */
static u32 put_ours(struct mrl_w *w)
{
    u32 tries, crc, start, last = 0;

    trc_kept(w, MT_SEC_KERNEL + 1u, MT_SEC_WISHES - 1u);
    mrl_section(w, MT_SEC_WISHES, 0);
    start = w->at;
    for (tries = 0; tries < 5u; tries++) {
        w->at = start;
        w->part = 0;
        if (trc_ours(w) != 0)
            return TW_DRIVE;
        if (w->full)
            return TW_CHANGED;                  /* (more than SLACK came in since the count) */
        crc = mrl_crc(0, w->p + start, w->at - start) ^ w->at;
        if (tries && crc == last) {
            trc_kept(w, MT_SEC_WISHES + 1u, 0xFFFFu);
            return 0;
        }
        last = crc;
    }
    return TW_CHANGED;
}

/* the settings' record alone, and nothing in it but the kernel's section: every project has that */
static int stamp_only(struct trc_set *s)
{
    const struct trc_link *l = &s->l[0];
    const struct wish *e;
    u32 k;

    if (!s->n)
        return 1;
    if (s->n != 1u || l->kind != WI_PROJECT || l->ver != 2u || !(e = wish_cache_get(l->h0, l->h1)))
        return 0;                               /* (a record not at hand: a trailer, as for any other) */
    for (k = 0; k < l->len; k++)
        s->io[k] = e->rec[k];
    return wish_hash_ok(s->io, l->len, l->h0, l->h1) && (mrl_be16(s->io) & MT_TAG_NUMBER) == MT_SEC_KERNEL
           && 4u + mrl_be16(s->io + 2) == l->len;
}

static int image_is_live(void)
{
    const volatile u32 *q = WORKER;

    return wish_edits == saved_edits && (!q || q[JOB_FIRST] == q[JOB_NEXT]);
}

/* the working image := the live project, when a change is still on its way there. The worker may be held up in the middle of
 * a save with the records' table taken: it gets the time to let go of it (IO: a sector's room for the read, or 0) */
static void make_current(u32 image, u8 *io)
{
    static const u32 no_progress[8] = {0};      /* (an empty std::function) */
    u32 k;
    int held = 0;

    if (image_is_live())
        return;
    for (k = 0; io && k < WAITS && !(held = wish_take()); k++)
        if (wish_cell_read(0, 0, io) < 0)
            break;
    if (held)
        wish_give();
    saved_edits = wish_edits;
    SAVE_INTO(image, LIVE_PROJECT, 0, 0xFFFFFFFFu, no_progress);
    trc_refreshed++;
}

/* what we keep beside the image is the live project's: no LOAD, NEW or recall still followed */
static int settled(struct trc_set *s)
{
    u32 k, from = TRC_LIVE_FRAMES;

    for (k = 0; !trc_settled(); k++)
        if ((k >= WAITS && TRC_LIVE_FRAMES - from >= WAIT_FRAMES) || k >= WAITS_MOST || wish_cell_read(0, 0, s->io) < 0)
            return 0;                           /* (the read gives the other tasks their time) */
    return 1;
}

static u32 links_sum(const struct trc_set *s)
{
    u32 k, x = s->n;

    for (k = 0; k < s->n; k++)
        x = (x << 5 | x >> 27) + (s->l[k].h0 ^ s->l[k].h1);
    return x;
}

/* the trailer for IMAGE in a block of its own (*T, *N), its image's CRC still open -> why not, or 0 */
static u32 make(const u8 *image, struct trc_set *s, u32 *t, u32 *n, u32 *links)
{
    struct mrl_w w;
    u32 why, size;

    trc_walk(s, image);
    *links = links_sum(s);
    if (stamp_only(s) && trc_ours_default() && !trc_samples_n() && !trc_kept_n())
        return TW_NOTHING;
    mrl_begin(&w, 0, TRC_LIMIT);                /* counted first */
    why = put_records(&w, s);
    if (why)
        return why;
    trc_kept(&w, MT_SEC_KERNEL + 1u, MT_SEC_WISHES - 1u);
    mrl_section(&w, MT_SEC_WISHES, 0);
    if (trc_ours(&w) != 0)
        return TW_DRIVE;
    trc_kept(&w, MT_SEC_WISHES + 1u, 0xFFFFu);
    size = mrl_end(&w);
    if (!size)
        return TW_SIZE;
    size += SLACK;
    *t = TRC_NEW(size);
    if (!*t)
        return TW_MEMORY;
    mrl_begin(&w, (u8 *)*t, size);
    why = put_records(&w, s);
    if (!why)
        why = put_ours(&w);
    if (!why && !(*n = mrl_end(&w)))
        why = TW_SIZE;
    return why;
}

/* the packed image (N bytes) in V and the trailer behind it -> why not, or 0 */
static u32 append(struct trc_vec *v, u32 n, u32 t, u32 size)
{
    u32 k, to;

    if (n + size > TRC_LIMIT)
        return TW_SIZE;
    if (v->cap - v->begin < n + size) {
        to = TRC_NEW(n + size);                 /* our own block: stock's vector does not check for 0 */
        if (!to)
            return TW_MEMORY;
        move_down((u8 *)to, (const u8 *)v->begin, n);
        TRC_DELETE(v->begin);
        v->begin = to;
        v->cap = to + n + size;
    }
    mrl_tie((u8 *)t, mrl_crc(0, (const u8 *)v->begin, n));
    for (k = 0; k < size; k++)
        ((u8 *)v->begin)[n + k] = ((const u8 *)t)[k];
    v->end = v->begin + n + size;
    return 0;
}

/* IMAGE packed by stock with our mark in it; the image is stock's working project: as it was again afterwards */
static u32 pack_marked(u32 ctx, u32 first, u32 last, struct trc_vec *v, u32 flags, u32 crc)
{
    u8 keep[MRL_MARK], *m = (u8 *)(first + MRL_MARK_AT);
    u32 k, n;

    for (k = 0; k < MRL_MARK; k++)
        keep[k] = m[k];
    mrl_mark_make(m, flags, crc);
    n = PACK(ctx, first, last, v);
    for (k = 0; k < MRL_MARK; k++)
        m[k] = keep[k];
    return n;
}

static void empty(struct trc_vec *v)            /* V as stock's packer wants it: empty */
{
    if (v->begin)
        TRC_DELETE(v->begin);
    v->begin = v->end = v->cap = 0;
}

/* one trailer (*T, *SIZE) and the packed image that names it -> its bytes; *WHY TW_CHANGED: a change of the project came
 * while they were made, and the links in the image are not the ones the trailer has the records of, or a link's record was
 * edited before it was copied */
static u32 get_once(u32 ctx, u32 first, u32 last, struct trc_vec *v, struct trc_set *s, u32 *t, u32 *size, u32 *why)
{
    u32 n, links = 0;
    int one = settled(s);

    make_current(first, s->io);
    *why = one ? make((const u8 *)first, s, t, size, &links) : TW_BUSY;
    n = pack_marked(ctx, first, last, v, *why ? (*why == TW_NOTHING ? 0u : MRL_M_NOT_MADE) : MRL_M_FOLLOWS,
                    *why ? 0u : mrl_body_crc((const u8 *)*t));
    if (n && (!*why || *why == TW_NOTHING)) {
        trc_walk(s, (const u8 *)first);
        if (links_sum(s) != links || (!*why && trc_lost && wish_edits != saved_edits))
            *why = TW_CHANGED;
    }
    return n;
}

u32 trc_get(u32 ctx, u32 first, u32 last, struct trc_vec *v)
{
    u32 s, t = 0, size = 0, why = TW_MEMORY, n = 0, k, again;

    trc_gets++;
    trc_sent = 0;
    if (last - first != TRC_IMAGE)
        return PACK(ctx, first, last, v);
    s = TRC_NEW(sizeof(struct trc_set));
    if (!s)
        make_current(first, 0);
    for (k = 0; s && (!k || (why == TW_CHANGED && k < TRIES)); k++) {
        empty(v);
        if (t)
            TRC_DELETE(t);
        t = 0;
        n = get_once(ctx, first, last, v, (struct trc_set *)s, &t, &size, &why);
    }
    if (s)
        TRC_DELETE(s);
    again = !s || why == TW_CHANGED;
    if (n && !why && (why = append(v, n, t, size)) != 0)
        again = 1;
    if (again) {
        empty(v);                               /* packed again: the mark in it may have promised a trailer */
        n = pack_marked(ctx, first, last, v, MRL_M_NOT_MADE, 0);
    }
    if (t)
        TRC_DELETE(t);
    trc_why = why;
    if (why && why != TW_NOTHING)
        trc_say("RECALL DATA NOT SENT", 50u);
    if (why || !n)
        return n;                               /* (0: stock sends no answer) */
    trc_sent = size;
    return n + size;
}
