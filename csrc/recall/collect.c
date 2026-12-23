/* The records an image's links name (recall.h): the links walked in the image that is being sent, so the records are the
 * ones its sounds, kits, patterns, songs and settings were stored with, whatever is edited meanwhile. A record is taken
 * wherever its bytes are, and only when they hash to what the link says: no lock is needed to read beside the UI. */
#include "recall.h"

#define KITS 11403776u
#define KIT 10752u
#define KIT_SOUNDS 60u
#define STORED_SOUND 359u
#define KIT_LINK 10416u
#define POOL_SOUNDS 12790788u          /* (after the pool's own version word) */
#define PATTERNS 512u
#define PATTERN 89088u
#define PATTERN_LOCKS 68148u
#define LOCK 258u
#define LOCKS 80u
#define SONGS 12837888u
#define SONG 3072u
#define SONG_LINK 2900u

static u32 place(const struct trc_set *s, u32 h0, u32 h1)      /* H0:H1's head, or the free one it would take */
{
    u32 k = h0 & (TRC_HEADS - 1u);

    while (s->head[k] && (s->l[s->head[k] - 1u].h0 != h0 || s->l[s->head[k] - 1u].h1 != h1))
        k = (k + 1u) & (TRC_HEADS - 1u);        /* (more places than links: there is always a free one) */
    return k;
}

struct trc_link *trc_find(const struct trc_set *s, u32 h0, u32 h1)
{
    u32 k = s->head[place(s, h0, h1)];

    return k ? (struct trc_link *)&s->l[k - 1u] : 0;
}

struct trc_link *trc_add(struct trc_set *s, u32 kind, u32 ver, u32 h0, u32 h1, u32 len)
{
    u32 k = place(s, h0, h1);
    struct trc_link *l;

    if (s->head[k] || s->n >= TRC_LINKS)
        return 0;
    l = &s->l[s->n++];
    l->h0 = h0;
    l->h1 = h1;
    l->at = 0;
    l->len = (u16)len;
    l->kind = (u8)kind;
    l->ver = (u8)ver;
    s->head[k] = (u16)s->n;
    s->bytes += MRL_REC_HEAD + len;
    return l;
}

void trc_clear(struct trc_set *s)
{
    u32 k;

    s->n = s->bytes = 0;
    for (k = 0; k < TRC_HEADS; k++)
        s->head[k] = 0;
}

static int add_item(struct trc_set *s, u32 kind, const u8 *link)
{
    struct mt_link k;

    if (!mt_link_decode(link, &k))
        return 0;
    trc_add(s, kind, k.version, k.h0, k.h1, k.len);
    return 1;
}

static void add_sounds(struct trc_set *s, const u8 *stored, u32 n)
{
    u32 h0, h1, len;

    for (; n; n--, stored += STORED_SOUND) {
        int ver = wish_link_read(stored, &h0, &h1, &len);
        if (ver)
            trc_add(s, WI_SOUND, (u32)ver, h0, h1, len);
    }
}

static void add_pattern(struct trc_set *s, const u8 *stored)    /* item.c wish_pattern_load's search */
{
    const u8 *pool = stored + PATTERN_LOCKS;
    u32 i;

    for (i = LOCKS; i-- > 0;) {
        const u8 *rec = pool + LOCK * i;
        if (rec[0] == 0xFFu && rec[1] == 0xFFu && add_item(s, WI_PATTERN, rec + 2))
            return;
    }
}

void trc_walk(struct trc_set *s, const u8 *image)
{
    u32 k;

    trc_clear(s);
    add_item(s, WI_PROJECT, image + TRC_SETTINGS_LINK);
    for (k = 0; k < 129u; k++) {
        const u8 *kit = image + KITS + KIT * k;
        add_item(s, WI_KIT, kit + KIT_LINK);
        add_sounds(s, kit + KIT_SOUNDS, 16u);
    }
    add_sounds(s, image + POOL_SOUNDS, 128u);
    for (k = 0; k < 128u; k++)
        add_pattern(s, image + PATTERNS + PATTERN * k);
    for (k = 0; k < 17u; k++)
        add_item(s, WI_SONG, image + SONGS + SONG * k + SONG_LINK);
}

/* LEN bytes at REC, said to be H0:H1's: copied to their link's place if a link asks for them and they are that record */
static void offer(struct trc_set *s, u8 *t, u32 h0, u32 h1, u32 len, const u8 *rec)
{
    u32 k;
    struct trc_link *l = trc_find(s, h0, h1);

    if (!l || (l->ver & 0x80u) || l->len != len)
        return;
    for (k = 0; k < len; k++)
        t[l->at + k] = rec[k];
    if (wish_hash_ok(t + l->at, len, h0, h1))   /* (the copy: the entry may have changed under it) */
        l->ver |= 0x80u;
}

void trc_fill(struct trc_set *s, u8 *t)
{
    u32 k;

    if (wish_ready)
        for (k = 0; k < WISH_N; k++) {          /* every record in RAM, by place: an entry does not move */
            const struct wish *w = wish_entry(k);
            if (w->len && w->len <= WISH_MAX && !(w->flags & W_WANT))
                offer(s, t, w->h0, w->h1, w->len, w->rec);
        }
    for (k = 0; wish_pend_tail && k < WISH_PEND; k++) {     /* the cells queued for the +Drive, the written ones too */
        const u8 *p = WISH_AT(WISH_O_PCELLS + 512u * k);
        u32 len = mrl_be16(p + 6);
        if (len && len <= WISH_MAX)
            offer(s, t, mrl_be32(p + 8), mrl_be32(p + 12), len, p + 20);
    }
}

int trc_fetch_cells(struct trc_set *s, u8 *t)
{
    u32 k;

    for (k = 0; k < s->n; k++) {
        struct trc_link *l = &s->l[k];
        int r;
        if (l->ver & 0x80u)
            continue;
        r = wish_cell_read(l->h0, l->h1, s->io);
        if (r < 0)
            return -1;
        if (r)
            offer(s, t, l->h0, l->h1, mrl_be16(s->io + 6), s->io + 20);
    }                                           /* (on no cell: lost before this GET; its link travels, as on this DN2) */
    return 0;
}
