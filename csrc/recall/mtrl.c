/* The recall trailer's bytes (mtrl.h). */
#include "mtrl.h"

mt_u32 mrl_be16(const mt_u8 *p)
{
    return (mt_u32)p[0] << 8 | p[1];
}

mt_u32 mrl_be32(const mt_u8 *p)
{
    return (mt_u32)p[0] << 24 | (mt_u32)p[1] << 16 | (mt_u32)p[2] << 8 | p[3];
}

static mt_u32 le32(const mt_u8 *p)
{
    return (mt_u32)p[3] << 24 | (mt_u32)p[2] << 16 | (mt_u32)p[1] << 8 | p[0];
}

static void put_be32(mt_u8 *p, mt_u32 v)
{
    p[0] = (mt_u8)(v >> 24);
    p[1] = (mt_u8)(v >> 16);
    p[2] = (mt_u8)(v >> 8);
    p[3] = (mt_u8)v;
}

static void put_le32(mt_u8 *p, mt_u32 v)
{
    p[0] = (mt_u8)v;
    p[1] = (mt_u8)(v >> 8);
    p[2] = (mt_u8)(v >> 16);
    p[3] = (mt_u8)(v >> 24);
}

mt_u32 mrl_crc(mt_u32 crc, const mt_u8 *p, mt_u32 n)        /* half a byte at a time: 16 words, not 256 */
{
    static const mt_u32 T[16] = {
        0x00000000u, 0x1DB71064u, 0x3B6E20C8u, 0x26D930ACu, 0x76DC4190u, 0x6B6B51F4u, 0x4DB26158u, 0x5005713Cu,
        0xEDB88320u, 0xF00F9344u, 0xD6D6A3E8u, 0xCB61B38Cu, 0x9B64C2B0u, 0x86D3D2D4u, 0xA00AE278u, 0xBDBDF21Cu};
    mt_u32 c = ~crc, k;

    for (k = 0; k < n; k++) {
        c ^= p[k];
        c = c >> 4 ^ T[c & 15u];
        c = c >> 4 ^ T[c & 15u];
    }
    return ~c;
}

mt_u32 mrl_frame(const mt_u8 *p, mt_u32 n)
{
    mt_u32 at, flags, b;

    if (n < 11u || le32(p) != MRL_LZ4_FRAME)
        return 0;
    flags = p[4];
    at = 7u + (flags & 8u ? 8u : 0u) + (flags & 1u ? 4u : 0u);     /* the content's size, the dictionary's number */
    for (;;) {
        if (at > n || n - at < 4u)
            return 0;
        b = le32(p + at);
        at += 4u;
        if (b == 0u)
            break;                                                  /* the end mark */
        b = (b & 0x7FFFFFFFu) + (flags & 16u ? 4u : 0u);            /* a block, its own check */
        if (b > n - at)
            return 0;
        at += b;
    }
    if (flags & 4u)
        at += 4u;                                                   /* the content's check */
    return at <= n ? at : 0u;
}

/* -- writing ---------------------------------------------------------------------------------------------------- */

void mrl_begin(struct mrl_w *w, mt_u8 *p, mt_u32 cap)
{
    w->p = p;
    w->cap = cap;
    w->at = MRL_HEAD;
    w->sec = w->part = w->last = 0;
    w->n = 0;
    w->full = cap < MRL_HEAD;
}

void mrl_room(struct mrl_w *w, mt_u32 n)
{
    if (w->full || n > w->cap - w->at)
        w->full = 1;
    else
        w->at += n;
}

void mrl_bytes(struct mrl_w *w, const mt_u8 *b, mt_u32 n)
{
    mt_u32 at = w->at, k;

    mrl_room(w, n);
    if (w->full || !w->p)
        return;
    for (k = 0; k < n; k++)
        w->p[at + k] = b[k];
}

void mrl_u8(struct mrl_w *w, mt_u32 v)
{
    mt_u8 b = (mt_u8)v;
    mrl_bytes(w, &b, 1u);
}

void mrl_u16(struct mrl_w *w, mt_u32 v)
{
    mt_u8 b[2];
    b[0] = (mt_u8)(v >> 8);
    b[1] = (mt_u8)v;
    mrl_bytes(w, b, 2u);
}

void mrl_u32(struct mrl_w *w, mt_u32 v)
{
    mt_u8 b[4];
    put_be32(b, v);
    mrl_bytes(w, b, 4u);
}

static void close_part(struct mrl_w *w)
{
    if (w->part && !w->full && w->p)
        put_be32(w->p + w->part + 2u, w->at - w->part - MRL_PART_HEAD);
    w->part = 0;
}

static void close_section(struct mrl_w *w)
{
    close_part(w);
    if (w->sec && !w->full && w->p)
        put_be32(w->p + w->sec + 4u, w->at - w->sec - MRL_SEC_HEAD);
    w->sec = 0;
}

void mrl_section(struct mrl_w *w, mt_u32 number, mt_u32 flags)
{
    close_section(w);
    if (number <= w->last || w->n >= MRL_SECTIONS)
        w->full = 1;                            /* (a caller's error: no trailer rather than a wrong one) */
    w->last = number;
    w->n++;
    w->sec = w->at;
    mrl_u16(w, number);
    mrl_u16(w, flags);
    mrl_u32(w, 0);
}

void mrl_part(struct mrl_w *w, mt_u32 tag)
{
    close_part(w);
    w->part = w->at;
    mrl_u16(w, tag);
    mrl_u32(w, 0);
}

void mrl_record(struct mrl_w *w, mt_u32 kind, mt_u32 spelling, mt_u32 h0, mt_u32 h1, const mt_u8 *rec, mt_u32 n)
{
    mrl_u8(w, kind);
    mrl_u8(w, spelling);
    mrl_u16(w, n);
    mrl_u32(w, h0);
    mrl_u32(w, h1);
    mrl_bytes(w, rec, n);
}

mt_u32 mrl_end(struct mrl_w *w)
{
    mt_u8 *p = w->p;

    close_section(w);
    if (w->full || !w->n)
        return 0;
    if (!p)
        return w->at;
    put_le32(p, MRL_LZ4_SKIP);
    put_le32(p + 4, w->at - 8u);
    put_be32(p + 8, MRL_MAGIC);
    p[12] = MRL_VERSION;
    p[13] = 0;
    p[14] = (mt_u8)(w->n >> 8);
    p[15] = (mt_u8)w->n;
    put_be32(p + 16, w->at - MRL_HEAD);
    put_be32(p + 20, 0);
    put_be32(p + 24, mrl_crc(0, p + MRL_HEAD, w->at - MRL_HEAD));
    return w->at;
}

mt_u32 mrl_body_crc(const mt_u8 *t)
{
    return mrl_be32(t + 24);
}

void mrl_tie(mt_u8 *t, mt_u32 crc)
{
    put_be32(t + 20, crc);
}

/* -- reading ---------------------------------------------------------------------------------------------------- */

/* the sections of N bytes at D: numbers ascending, COUNT of them, nothing left over */
static int sections_ok(const mt_u8 *d, mt_u32 n, mt_u32 count)
{
    mt_u32 at = 0, last = 0, k;

    for (k = 0; k < count; k++) {
        mt_u32 number, b;
        if (n - at < MRL_SEC_HEAD)
            return 0;
        number = mrl_be16(d + at);
        b = mrl_be32(d + at + 4u);
        at += MRL_SEC_HEAD;
        if (number <= last || b > n - at)
            return 0;
        last = number;
        at += b;
    }
    return at == n;
}

int mrl_check(const mt_u8 *t, mt_u32 n, mt_u32 crc)
{
    mt_u32 b, count;

    if (!n)
        return MRL_NONE;
    if (n < 12u)
        return MRL_DAMAGED;
    if (le32(t) != MRL_LZ4_SKIP || mrl_be32(t + 8) != MRL_MAGIC)
        return MRL_FOREIGN;
    if (n < MRL_HEAD || le32(t + 4) != n - 8u)
        return MRL_DAMAGED;
    b = mrl_be32(t + 16);
    if (b != n - MRL_HEAD || mrl_be32(t + 24) != mrl_crc(0, t + MRL_HEAD, b))
        return MRL_DAMAGED;
    if (t[12] != MRL_VERSION || t[13] != 0)
        return MRL_NEWER;                       /* whole, but laid out in a way this build does not know */
    count = mrl_be16(t + 14);
    if (!count || count > MRL_SECTIONS || !sections_ok(t + MRL_HEAD, b, count))
        return MRL_DAMAGED;
    return mrl_be32(t + 20) == crc ? MRL_OK : MRL_OTHER_IMAGE;
}

int mrl_next(const mt_u8 *t, mt_u32 *at, struct mrl_sec *s)
{
    const mt_u8 *p = t + MRL_HEAD + *at;

    if (*at >= mrl_be32(t + 16))
        return 0;
    s->number = mrl_be16(p);
    s->flags = mrl_be16(p + 2);
    s->n = mrl_be32(p + 4);
    s->d = p + MRL_SEC_HEAD;
    *at += MRL_SEC_HEAD + s->n;
    return 1;
}

int mrl_find(const mt_u8 *t, mt_u32 number, struct mrl_sec *s)
{
    mt_u32 at = 0;

    while (mrl_next(t, &at, s))
        if (s->number == number)
            return 1;
    return 0;
}

int mrl_rec(const struct mrl_sec *s, mt_u32 *at, struct mrl_rec *r)
{
    const mt_u8 *p = s->d + *at;

    if (*at > s->n || s->n - *at < MRL_REC_HEAD)
        return 0;
    r->kind = p[0];
    r->spelling = p[1];
    r->n = mrl_be16(p + 2);
    r->h0 = mrl_be32(p + 4);
    r->h1 = mrl_be32(p + 8);
    r->rec = p + MRL_REC_HEAD;
    if (r->n > s->n - *at - MRL_REC_HEAD)
        return 0;
    *at += MRL_REC_HEAD + r->n;
    return 1;
}

static int rec_ok(const struct mrl_rec *r)
{
    mt_u32 h0, h1;

    if (!r->n || r->n > MT_REC_MAX || !r->kind || (r->spelling != 1u && r->spelling != 2u)
        || !mt_rec_valid(r->rec, r->n, r->spelling))
        return 0;
    mt_hash(r->rec, r->n, &h0, &h1);
    return h0 == r->h0 && h1 == r->h1;
}

int mrl_records(const struct mrl_sec *s, const mt_u8 **stamp, mt_u32 *stamp_n, mt_u32 *at)
{
    struct mrl_rec r;
    mt_u32 n, b, count, k;

    if (s->n < 4u)
        return -1;
    n = mrl_be16(s->d);
    if (n > s->n - 4u)
        return -1;
    count = mrl_be16(s->d + 2u + n);
    b = 4u + n;
    for (k = 0; k < count; k++)
        if (!mrl_rec(s, &b, &r) || !rec_ok(&r))
            return -1;
    if (b != s->n)
        return -1;
    *stamp = s->d + 2;
    *stamp_n = n;
    *at = 4u + n;
    return (int)count;
}

int mrl_parts_ok(const struct mrl_sec *s)
{
    mt_u32 at = 0, last = 0;

    while (at < s->n) {
        mt_u32 tag, b;
        if (s->n - at < MRL_PART_HEAD)
            return 0;
        tag = mrl_be16(s->d + at);
        b = mrl_be32(s->d + at + 2u);
        at += MRL_PART_HEAD;
        if (tag <= last || b > s->n - at)
            return 0;
        last = tag;
        at += b;
    }
    return 1;
}

int mrl_part_find(const struct mrl_sec *s, mt_u32 tag, const mt_u8 **d, mt_u32 *n)
{
    mt_u32 at = 0;

    while (at < s->n) {
        mt_u32 b = mrl_be32(s->d + at + 2u);
        if (mrl_be16(s->d + at) == tag) {
            *d = s->d + at + MRL_PART_HEAD;
            *n = b;
            return 1;
        }
        at += MRL_PART_HEAD + b;
    }
    return 0;
}

/* -- the mark --------------------------------------------------------------------------------------------------- */

void mrl_mark_make(mt_u8 *m, mt_u32 flags, mt_u32 body_crc)
{
    put_be32(m, MRL_MAGIC);
    m[4] = MRL_VERSION;
    m[5] = (mt_u8)flags;
    m[6] = m[7] = 0;
    put_be32(m + 8, body_crc);
    put_be32(m + 12, mrl_crc(0, m, 12u));
}

int mrl_mark_read(const mt_u8 *m, mt_u32 *flags, mt_u32 *body_crc)
{
    if (mrl_be32(m) != MRL_MAGIC || m[4] != MRL_VERSION || mrl_be32(m + 12) != mrl_crc(0, m, 12u))
        return 0;
    *flags = m[5];
    *body_crc = mrl_be32(m + 8);
    return 1;
}
