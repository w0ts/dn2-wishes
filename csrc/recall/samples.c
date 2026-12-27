/* The sample list in the recall trailer (recall.h): which sample sits in which slot, named so that another DN2 can find it
 * in its own +Drive library. The frames do not travel. The pool's pages are read in RAM as the UI keeps them (link.c,
 * pools.c); only a host tool's slice table is read from the +Drive. */
#include "recall.h"
#include "../sampler/banks.h"
#include "../sampler/frame.h"

extern u8 *smp_pl_dirp(void), *smp_pl_metap(void), *smp_pl_areap(void), *smp_pl_bankp(int b);
extern u32 smp_pl_slot_sum(int k);
extern int smp_dir_ok, smp_meta_ok, smp_folder_count(void);
extern const char *smp_folder_name(int f);
extern const u8 *smp_id_frames(u32 addr, u32 off, u32 bytes, u8 *buf);
extern u32 le32(const u8 *p);

#define SLICES 64u
#define SLICE_TB 768u
#define SLOT_META (12u + META_FOLDERS * META_FOLDER_BYTES)
#define LONG_NAME 36u
_Static_assert(RP_SLOT == 4u + 16u + 8u + NAME_BYTES + LONG_NAME && META_SLOT_BYTES == 4u + LONG_NAME, "a slot's entry");

struct page { const u8 *dir, *meta, *slices; };

static int page_of(u32 b, struct page *p)
{
    if (!smp_dir_ok || !smp_bank_live((int)b))
        return 0;
    p->dir = b ? smp_pl_bankp((int)b) : smp_pl_dirp();
    p->meta = b ? p->dir + BANK_META : smp_meta_ok ? smp_pl_metap() : 0;
    p->slices = b ? p->dir + BANK_SLICES : smp_pl_areap();
    return 1;
}

static int in_use(const u8 *e)
{
    return le32(e) >= SMP_POOL_DDR + DATA_OFFSET && le32(e + 4) != 0;
}

int trc_samples_n(void)
{
    struct page p;
    u32 b, s;
    int n = 0;

    for (b = 0; b < BANK_N; b++)
        for (s = 0; page_of(b, &p) && s < (b ? 127u : POOL_SLOTS); s++)
            n += in_use(p.dir + 8u + 16u * s);
    return n;
}

/* entry E's slices (N of them), big-endian as everything in the trailer -> 0, -1 not read */
static int put_slices(struct mrl_w *w, const struct page *p, u32 s, const u8 *e, u32 n, u8 *buf)
{
    const u8 *t = p->slices + SLICE_TB * s;
    u32 k;

    if (!w->p || !n) {
        mrl_room(w, 12u * n);
        return 0;
    }
    if (!(e[14] & 1u)) {                        /* a host tool's: behind its frames, on the +Drive */
        u32 off = (le32(e) - SMP_POOL_DDR + le32(e + 4) * FRAME_BYTES(e[12]) + 3u) & ~3u;
        t = smp_id_frames(SMP_POOL_DDR, off, 12u * n, buf);
        if (!t)
            return -1;
    }
    for (k = 0; k < 3u * n; k++)
        mrl_u32(w, le32(t + 4u * k));
    return 0;
}

static int put_slot(struct mrl_w *w, const struct page *p, u32 b, u32 s, u8 *buf)
{
    const u8 *e = p->dir + 8u + 16u * s, *m = p->meta ? p->meta + SLOT_META + META_SLOT_BYTES * s : 0;
    u32 id = !b && s >= REC_FIRST ? 0u : le32(p->dir + LIBID_OFFSET + 4u * s);    /* (a recorder's slot keeps none) */
    u32 n = e[13] > SLICES ? SLICES : e[13], k;

    mrl_u16(w, (u32)G_OF(b, s));
    mrl_u8(w, n);
    mrl_u8(w, m ? m[0] : 0xFFu);
    for (k = 0; k < 4u; k++)
        mrl_u32(w, le32(e + 4u * k));
    mrl_u32(w, smp_pl_slot_sum(G_OF(b, s)));
    mrl_u32(w, id ? id ^ le32(e) * 0x9E3779B1u : 0u);           /* link.c lib_id: the library's own sum again */
    mrl_bytes(w, p->dir + NAMES_OFFSET + NAME_BYTES * s, NAME_BYTES);
    for (k = 0; k < LONG_NAME; k++)
        mrl_u8(w, m ? m[4u + k] : 0u);
    return put_slices(w, p, s, e, n, buf);
}

int trc_samples(struct mrl_w *w)
{
    struct page p;
    u32 b, s, block = 0;
    int f, n = smp_folder_count(), r = 0;

    if (w->p) {
        block = TRC_NEW(4608u);                 /* (a slice table's sectors: link.c smp_id_frames) */
        if (!block)
            return -1;
    }
    if (n) {
        mrl_part(w, RP_FOLDERS);
        for (f = 0; f < n; f++)
            mrl_bytes(w, (const u8 *)smp_folder_name(f), META_FOLDER_BYTES);
    }
    mrl_part(w, RP_SAMPLES);
    for (b = 0; b < BANK_N && !r; b++)
        for (s = 0; page_of(b, &p) && s < (b ? 127u : POOL_SLOTS) && !r; s++)
            if (in_use(p.dir + 8u + 16u * s))
                r = put_slot(w, &p, b, s, (u8 *)block);
    if (block)
        TRC_DELETE(block);
    return r;
}
