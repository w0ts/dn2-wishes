/* The sample list of a recalled project (recall.h): the list pools.c switches to, built from the trailer's part. The frames
 * do not travel, so each slot takes the first of these this DN2 has:
 *   its very frames: a list of this DN2 names the same entry with the same sum, or the slot holds it now;
 *   the same sample in the +Drive library (its sum, frames and format): the slot comes back from there as any library
 *   sample does whose room was given away (link.c bk_queue), silent until it is back;
 *   neither: the slot keeps what it has now, and the screen says how many.
 * Runs in the UI pass, from pools.c apply(): nothing is moving in the pool. */
#include "recall.h"
#include "../sampler/banks.h"
#include "../sampler/frame.h"

extern u8 *smp_pl_dirp(void), *smp_pl_metap(void), *smp_pl_areap(void), *smp_pl_bankp(int b);
extern u32 smp_pl_slot_sum(int k), smp_pl_list_sum(int k, const u8 *e), smp_pl_expect(int k, const u8 *e);
extern u32 smp_pool_room(u32 bytes, int soft);
extern int smp_dir_ok, smp_meta_ok, smp_pl_named(const u8 *e, u32 sum);
extern int smp_lib_state, smp_lib_cap(void), smp_lib_fmt(int k);
extern u32 smp_lib_sum(int k), smp_lib_frames(int k);
extern u32 le32(const u8 *p);
extern void put_le32(u8 *p, u32 v);

#define SLICES 64u
#define SLICE_TB 768u
#define META_ROOM 0x2000u
#define META_SLOTS (12u + META_FOLDERS * META_FOLDER_BYTES)
#define LONG_NAME 36u
#define NONE 0xFFFFu
#define UNKNOWN 0xFFFFFFFFu             /* pools.c AREA_UNKNOWN: a sum no frames meet: held silent */
#define BITS 4096u

struct page { u8 *dir, *meta, *area; u32 *sums; };
struct work {
    u16 at[SMP_ALL];                    /* a slot's entry in the part, in 4 B (0xFFFF none) */
    u16 lib[SMP_ALL];                   /* its library sample (0xFFFF none) */
    u32 want[BITS / 32u];               /* the sums looked for, by their low bits */
    u8 slices[SLICE_TB];                /* a table as the pool has it, little-endian */
    u32 pack;                           /* bytes of the banks' slice tables laid down */
};

static void copy(u8 *d, const u8 *s, u32 n) { for (u32 k = 0; k < n; k++) d[k] = s[k]; }
static void zero(u8 *d, u32 n) { for (u32 k = 0; k < n; k++) d[k] = 0; }

int trc_list_ok(const u8 *list, u32 n)
{
    u32 at = 0, k, had[SMP_ALL / 32];

    for (k = 0; k < (u32)SMP_ALL / 32u; k++)
        had[k] = 0;
    while (at < n) {
        const u8 *q = list + at;
        u32 g;
        if (n - at < RP_SLOT || q[2] > SLICES || n - at < RP_SLOT + 12u * q[2])
            return 0;
        g = mrl_be16(q);
        if (g >= (u32)SMP_ALL || (G_BANK(g) && G_SLOT(g) > 126u) || (had[g >> 5] >> (g & 31u) & 1u))
            return 0;
        had[g >> 5] |= 1u << (g & 31u);
        at += RP_SLOT + 12u * q[2];
    }
    return 1;
}

static void read_list(struct work *w, const u8 *list, u32 n)   /* (checked before the load: trc_list_ok) */
{
    u32 at = 0, k;

    for (k = 0; k < (u32)SMP_ALL; k++)
        w->at[k] = w->lib[k] = NONE;
    for (k = 0; k < BITS / 32u; k++)
        w->want[k] = 0;
    while (at < n) {
        const u8 *q = list + at;
        u32 id = mrl_be32(q + 24);
        w->at[mrl_be16(q)] = (u16)(at >> 2);
        if (id)
            w->want[(id & (BITS - 1u)) >> 5] |= 1u << (id & 31u);
        at += RP_SLOT + 12u * q[2];
    }
}

/* the library once through: each slot's sample in it */
static void find_library(struct work *w, const u8 *list)
{
    int j, cap = smp_lib_state == 2 ? smp_lib_cap() : 0;
    u32 g;

    for (j = 0; j < cap; j++) {
        u32 sum = smp_lib_sum(j);
        if (!sum || !(w->want[(sum & (BITS - 1u)) >> 5] >> (sum & 31u) & 1u))
            continue;
        for (g = 0; g < (u32)SMP_ALL; g++) {
            const u8 *q = list + 4u * w->at[g];
            if (w->at[g] != NONE && w->lib[g] == NONE && mrl_be32(q + 24) == sum && mrl_be32(q + 8) == smp_lib_frames(j)
                && (mrl_be32(q + 16) & 0xFFu) == (u32)smp_lib_fmt(j))
                w->lib[g] = (u16)j;
        }
    }
}

static void stage_page(const struct trc_stage *o, u32 b, struct page *p)
{
    p->dir = b ? o->bl + (b - 1u) * o->bank_bytes : o->dir;
    p->meta = b ? p->dir + DATA_OFFSET : o->meta;
    p->sums = b ? (u32 *)(p->meta + META_ROOM) : o->sums;
    p->area = b ? 0 : o->area;
}

static void live_page(u32 b, struct page *p)
{
    p->dir = b ? smp_pl_bankp((int)b) : smp_pl_dirp();
    p->meta = b ? p->dir + BANK_META : smp_meta_ok ? smp_pl_metap() : 0;
    p->area = b ? p->dir + BANK_SLICES : smp_pl_areap();
    p->sums = 0;
}

/* slot G's slice table T (N, as the pool has them) into the list: bank A's area, the banks' packed tables */
static void put_slices(const struct trc_stage *o, struct work *w, u32 g, const u8 *t, u32 n)
{
    u8 *pk = o->bl + o->pack_at + w->pack;

    if (!G_BANK(g)) {
        copy(o->area + SLICE_TB * g, t, 12u * n);
        return;
    }
    if (!n || w->pack + 4u + 12u * n + 2u > o->pack_bytes)
        return;
    pk[0] = (u8)g;
    pk[1] = (u8)(g >> 8);
    pk[2] = (u8)n;
    pk[3] = 0;
    copy(pk + 4, t, 12u * n);
    w->pack += 4u + 12u * n;
}

static int in_use(const u8 *e)
{
    return le32(e) >= SMP_POOL_DDR + DATA_OFFSET && le32(e + 4) != 0;
}

/* slot G holds what it holds now */
static void keep(const struct trc_stage *o, struct work *w, u32 g)
{
    u32 s = G_SLOT(g), n;
    struct page to, from;
    const u8 *e;

    if (!smp_dir_ok || !smp_bank_live((int)G_BANK(g)))
        return;
    stage_page(o, G_BANK(g), &to);
    live_page(G_BANK(g), &from);
    e = from.dir + 8u + 16u * s;
    if (!in_use(e))
        return;
    copy(to.dir + 8u + 16u * s, e, 16u);
    copy(to.dir + NAMES_OFFSET + NAME_BYTES * s, from.dir + NAMES_OFFSET + NAME_BYTES * s, NAME_BYTES);
    if (G_BANK(g) || s < REC_FIRST)
        copy(to.dir + LIBID_OFFSET + 4u * s, from.dir + LIBID_OFFSET + 4u * s, 4u);
    if (from.meta)
        copy(to.meta + META_SLOTS + META_SLOT_BYTES * s + 4u, from.meta + META_SLOTS + META_SLOT_BYTES * s + 4u, LONG_NAME);
    to.sums[s] = smp_pl_list_sum((int)g, e);
    n = e[13] > SLICES ? SLICES : e[13];
    if (e[14] & 1u)
        put_slices(o, w, g, from.area + SLICE_TB * s, n);
}

static void entry_of(const u8 *q, u8 *e)
{
    for (u32 k = 0; k < 4u; k++)
        put_le32(e + 4u * k, mrl_be32(q + 4u + 4u * k));
}

/* slot G as the trailer's entry Q has it, its pool entry E and sum */
static void put(const struct trc_stage *o, struct work *w, u32 g, const u8 *q, const u8 *e, u32 sum)
{
    u32 s = G_SLOT(g), n = q[2], k, id = mrl_be32(q + 24);
    u8 *m;
    struct page to;

    stage_page(o, G_BANK(g), &to);
    copy(to.dir + 8u + 16u * s, e, 16u);
    copy(to.dir + NAMES_OFFSET + NAME_BYTES * s, q + 28, NAME_BYTES);
    to.dir[NAMES_OFFSET + NAME_BYTES * s + NAME_BYTES - 1u] = 0;
    if (id && (G_BANK(g) || s < REC_FIRST)) {
        id ^= le32(e) * 0x9E3779B1u;            /* link.c lib_id */
        put_le32(to.dir + LIBID_OFFSET + 4u * s, id ? id : 1u);
    }
    m = to.meta + META_SLOTS + META_SLOT_BYTES * s;
    m[0] = q[3];
    copy(m + 4, q + 36, LONG_NAME);
    m[META_SLOT_BYTES - 1u] = 0;
    to.sums[s] = sum;
    for (k = 0; k < 3u * n; k++)
        put_le32(w->slices + 4u * k, mrl_be32(q + RP_SLOT + 4u * k));
    if (e[14] & 1u)
        put_slices(o, w, g, w->slices, n);
}

/* what the slot holds now is what the trailer's entry says: its sum, or (none known) its name as well */
static int is_now(u32 g, const u8 *q, const u8 *e)
{
    u32 s = G_SLOT(g), sum = mrl_be32(q + 20), now, k;
    struct page p;

    if (!smp_dir_ok || !smp_bank_live((int)G_BANK(g)))
        return 0;
    live_page(G_BANK(g), &p);
    for (k = 0; k < 16u; k++)
        if (p.dir[8u + 16u * s + k] != e[k])
            return 0;
    now = smp_pl_slot_sum((int)g);
    if (now && sum)
        return now == sum;
    if (!now && smp_pl_expect((int)g, e))       /* its frames not read yet, or still on their way from the library */
        return 0;
    for (k = 0; k < NAME_BYTES; k++)
        if (p.dir[NAMES_OFFSET + NAME_BYTES * s + k] != q[28u + k])
            return 0;
    return 1;
}

/* -> 1: in the list; 0: this DN2 does not have the sample, the slot as it is now */
static int put_slot(const struct trc_stage *o, struct work *w, u32 g, const u8 *q)
{
    u8 e[16];
    u32 sum = mrl_be32(q + 20), bytes;

    entry_of(q, e);
    if (in_use(e) && is_now(g, q, e)) {
        put(o, w, g, q, e, sum ? sum : smp_pl_slot_sum((int)g));
        return 1;
    }
    if (in_use(e) && sum && smp_pl_named(e, sum)) {
        put(o, w, g, q, e, sum);
        return 1;
    }
    bytes = le32(e + 4) * FRAME_BYTES(e[12]);
    if (w->lib[g] != NONE && (G_BANK(g) || G_SLOT(g) < REC_FIRST) && le32(e + 4) < REC_OFFSET / 4u
        && DATA_OFFSET + bytes <= REC_OFFSET) {
        put_le32(e, SMP_POOL_DDR + DATA_OFFSET);    /* any place: its frames are not there, the loader finds that and */
        if (q[2])                                   /* bk_queue gives the sample a room of its own */
            e[14] |= 1u;                            /* (a host tool's slices lay behind its frames: now in the area) */
        put(o, w, g, q, e, UNKNOWN);
        return 1;
    }
    keep(o, w, g);
    return 0;
}

static void blank(const struct trc_stage *o, const u8 *folders, u32 nf)
{
    u32 b, s, mo = 0;
    const u8 *dir = smp_pl_dirp();
    struct page p;

    zero(o->area, POOL_SLOTS * SLICE_TB);
    zero(o->bl, o->pack_at + o->pack_bytes);
    for (b = 0; b < BANK_N; b++) {
        stage_page(o, b, &p);
        zero(p.dir, DATA_OFFSET);
        zero(p.meta, META_ROOM);
        put_le32(p.dir, b ? BANK_MAGIC : POOL_MAGIC);
        put_le32(p.meta, META_MAGIC);
        put_le32(p.meta + 4, 1u);
        for (s = 0; s < POOL_SLOTS; s++) {
            p.sums[s] = 0;
            p.meta[META_SLOTS + META_SLOT_BYTES * s] = 0xFF;
        }
    }
    put_le32(o->meta + 8, nf);
    copy(o->meta + 12, folders, nf * META_FOLDER_BYTES);
    for (b = 0; b < nf; b++)
        o->meta[12u + META_FOLDER_BYTES * b + META_FOLDER_BYTES - 1u] = 0;
    /* bank A's names and folders: where the pool has them now (every list writes its own there), else a room of their own */
    if (smp_dir_ok && le32(dir + META_PTR) == META_PTR_MAGIC && le32(dir + META_PTR + 8) >= META_BYTES)
        mo = le32(dir + META_PTR + 4);
    else if (smp_dir_ok)
        mo = smp_pool_room(META_ROOM, 1);
    if (mo) {
        put_le32(o->dir + META_PTR, META_PTR_MAGIC);
        put_le32(o->dir + META_PTR + 4, mo);
        put_le32(o->dir + META_PTR + 8, META_BYTES);
    }
}

int trc_pool(const struct trc_stage *o, const u8 *list, u32 n, const u8 *folders, u32 nf, u32 *missing)
{
    struct work *w = (struct work *)TRC_NEW(sizeof(struct work));
    u32 g;
    struct page p;

    *missing = 0;
    if (!w)
        return -1;
    read_list(w, list, n);
    find_library(w, list);
    blank(o, folders, nf);
    w->pack = 0;
    for (g = 0; g < (u32)SMP_ALL; g++) {
        if (w->at[g] == NONE)
            continue;
        *missing += !put_slot(o, w, g, list + 4u * w->at[g]);
        stage_page(o, G_BANK(g), &p);
        if (in_use(p.dir + 8u + 16u * G_SLOT(g)))
            put_le32(p.dir + 4, G_SLOT(g) + 1u);
    }
    put_le32(o->bl + o->pack_at + w->pack, UNKNOWN);    /* (0xFFFF: the packed tables' end) */
    TRC_DELETE((u32)w);
    return 0;
}
