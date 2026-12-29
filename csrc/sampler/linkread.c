/* link 8: reading back (docs/design/sampling/sampler.md, "Reading back (backup)"). A host backs up what the
 * +Drive holds of ours -- the pool image, the per-project lists, the library -- and can put a
 * project's list back. Commands (link.c's smp_rx; replies little-endian, as lib.c's):
 *
 *   11 READ   u32 sector, u8 quarter (0..3) -> u32 sector, u8 quarter, 128 bytes: that quarter
 *             of the sector. A reply holds 160 bytes (link.c's rp, packed into tx's 192), so a
 *             sector takes four requests; each reads the whole sector again (nothing cached,
 *             nothing stale). Only inside our region: sector 0x600000 up to the device's end,
 *             with the bounds lib.c's lib_in uses before the stock block driver is called.
 *             2026-12-25: quarter 0x81..0x83 -> that many whole sectors from SECTOR on (512 bytes each) in one
 *             long reply (link.c RP_MAX), each still read by itself; an older firmware refuses it (status 1).
 *   14 POOL   u8 op: 0 LIST p, 1 PUT BEGIN, 2 PUT WRITE, 3 PUT END, 4 REREAD p (pools.c).
 *
 * Statuses: 0 ok, 1 refused (an argument, a bound, a list that does not check), 3 the +Drive
 * refused, 4 busy: a whole-image send, a library send or a recording going into it, a
 * recording or its save, LOAD TO PROJECT's queue, a project switch, ERASE MOD DATA, a PUT
 * (READ only). Nothing here writes anything but through pools.c's bounded pl_wr. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#if !defined(SMP_MIRROR)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif

#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)          /* (sector, bytes, buf) -> 0 ok */
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)
#define LR_FLOOR 0x600000u                                          /* our region's first sector (the pool image) */
#define LR_BUF ((u8 *)(SMP_MIRROR + 0x140000u + 0xB0400u))          /* pools.c's PLR + 0xB0400: 512 bytes, ours */
#define LR_PART 128u
#define LR_MANY 3u                                                  /* whole sectors in one reply */
_Static_assert(4u + 5u + 512u * LR_MANY <= 1992u, "a reply of whole sectors fits link.c's RP_MAX");

extern int smp_link_sending(void), smp_lib_busy(void), rec_busy(void), smp_lib_pending(void);
extern int smp_pl_busy(void), smp_pl_put_active(void);
extern int smp_er_lock, smp_er_state;
extern int smp_pl_info(int p, u8 *o);
extern int smp_pl_put_begin(int p, u32 bytes, u32 crc);
extern int smp_pl_put_write(u32 at, const u8 *d, u32 n, u32 *next);
extern int smp_pl_put_end(u32 *seq, u32 *copy);
extern void smp_pl_reread(int p);

u32 smp_lr_reads = 0;    /* sectors read, for the gate */

u32 le32(const u8 *p);                          /* one copy in the chunk (room, 2026-12-05): sampler/link.c */
void put_le32(u8 *p, u32 v);

/* something of ours is writing the +Drive, or is about to */
static int lr_busy(void)
{
    return smp_link_sending() || smp_lib_busy() || rec_busy() || smp_lib_pending() || smp_pl_busy()
           || smp_er_lock || smp_er_state == 1 || smp_er_state == 2 || smp_er_state == 3;
}

/* lib.c's lib_in, from our region's first sector: the device up, the sectors all on it */
static int lr_in(u32 sector, u32 count)
{
    return BLK_READY && sector >= LR_FLOOR && sector < BLK_SECTORS && count <= BLK_SECTORS - sector;
}

static u32 lr_read(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 sector = n >= 8 ? le32(rq + 3) : 0xFFFFFFFFu, q = n >= 8 ? rq[7] : 0xFFu;
    put_le32(rp + r, sector); r += 4;
    rp[r++] = (u8)q;
    u32 many = q > 0x80u && q <= 0x80u + LR_MANY ? q - 0x80u : 0u, at = r;
    if (n < 8 || (q > 3u && !many) || !lr_in(sector, many ? many : 1u)) {
        *st = 1;
        return r;
    }
    if (lr_busy() || smp_pl_put_active()) {
        *st = 4;
        return r;
    }
    for (u32 s = 0; s < (many ? many : 1u); s++) {
        if (BLK_READ(sector + s, 512u, LR_BUF) != 0) {
            *st = 3;
            return at;
        }
        smp_lr_reads++;
        for (u32 k = 0; k < (many ? 512u : LR_PART); k++)
            rp[r++] = LR_BUF[(many ? 0u : LR_PART * q) + k];
    }
    return r;
}

static u32 lr_pool(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4 ? rq[3] : 0xFFu;
    rp[r++] = (u8)op;
    if (op == 0) {                              /* LIST p -> 48 bytes (pools.c smp_pl_info) */
        if (n < 5 || smp_pl_info(rq[4], rp + r) != 0) {
            *st = 1;
            return r;
        }
        return r + 48u;
    }
    if (op == 4) {                              /* REREAD p: the UI pass reads list p again */
        if (n < 5 || rq[4] > 128u)
            *st = 1;
        else
            smp_pl_reread(rq[4]);
        return r;
    }
    if (op == 1) {                              /* PUT BEGIN u8 p, u32 bytes, u32 crc32 */
        if (n < 13) {
            *st = 1;
            return r;
        }
        *st = (u8)(lr_busy() ? 4 : smp_pl_put_begin(rq[4], le32(rq + 5), le32(rq + 9)));
        return r;
    }
    if (op == 2) {                              /* PUT WRITE u32 offset, data -> u32 the next offset */
        u32 next = 0;
        int e = n < 8 ? 1 : lr_busy() ? 4 : smp_pl_put_write(le32(rq + 4), rq + 8, n - 8, &next);
        *st = (u8)e;
        put_le32(rp + r, next); r += 4;
        return r;
    }
    if (op == 3) {                              /* PUT END -> u32 the list's sequence, u8 its copy */
        u32 seq = 0, copy = 0xFFu;
        *st = (u8)(lr_busy() ? 4 : smp_pl_put_end(&seq, &copy));
        put_le32(rp + r, seq); r += 4;
        rp[r++] = (u8)copy;
        return r;
    }
    *st = 1;
    return r;
}

/* usbxfer.c's READ (2026-12-28, fast transfer reading back): READ 11's bounds and its "nothing of ours writing" for COUNT
 * sectors from SECTOR -> 0 ok, 1 out of bounds (none, or past the device), 4 busy */
int smp_lr_may(u32 sector, u32 count)
{
    if (!count || !lr_in(sector, count))
        return 1;
    return lr_busy() || smp_pl_put_active() ? 4 : 0;
}

u32 smp_lr_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (cmd == 11)
        return lr_read(rq, n, rp, r, st);
    if (cmd == 14)
        return lr_pool(rq, n, rp, r, st);
    *st = 2;
    return r;
}
