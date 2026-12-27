/* v0.38: per-project sample pools (docs/design/sampling/project-pools.md; the research and the owner's four
 * decisions: docs/research/storage/project-pools-research.md).
 *
 * The pool image (link.c, sectors 0x600000..) stays what it was: the DSP's pool byte for
 * byte, a shared heap of frames. What is new is a LIST per project: which samples sit in
 * which of its 128 slots -- a copy of the image's directory page (entries, short names, the
 * meta pointer), its meta block (long names, folders) and its slice tables. A LOAD makes
 * the loaded project's list the image's directory and sends the DSP what it needs.
 *
 *   0x6D0000, 0x6D0001   the superblock, two copies written in turn ('DN2J')
 *   0x6D0100 + 256 x (2p + c)   list p (0..127 the projects, 128 the LEGACY list: the pool
 *                        of every project made before this feature), copy c (0, 1):
 *                          +0 header ('DN2K', version, p, sequence, generation, flags,
 *                             the checks of each part, its own check), written LAST
 *                          +1 the slots' sums (128 x u32, 0: not known)
 *                          +2..+9 the directory page (4 KB)
 *                          +10..+25 the meta block (8 KB), if the list has one
 *                          +26..+217 the slice area (96 KB), if any slot has a table there
 *   .. 0x6E02FF          the lists' end; 0x6E0300..0x6FFFFF free
 *
 * All of it is above the pool image's last sector (0x6C8000) and below the library
 * (0x700000), checked before every read and write (pl_in).
 *
 * Power loss: a list is written into its OLDER copy, parts first, header last; a reader
 * takes the copy with the higher sequence whose header and every part check out, so a list
 * cut half way leaves the previous one in force. The superblock likewise. A frame extent
 * that any list names is never given to a new sample or recording (smp_pl_clash), so a
 * switch never loses one; and each slot's sum (link.c, of its frames as the loader read
 * them) is checked when a list is loaded again: frames that changed behind our back (an
 * older build after a downgrade) play as silence, never as a wrong sample.
 *
 * Nothing here writes anything but its RAM (SMP_MIRROR + 0x140000 .. + 0x214000) and the
 * region above; the pool image only through link.c's bounded image_write. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#include "banks.h"                              /* v0.65: global slots, the banks */
#include "frame.h"
#include "../recall/stage.h"                    /* (2026-12-18) a recalled project's list */
#define D_ __attribute__((section(".data")))

#if !defined(SMP_MIRROR) || !defined(POOL_BYTES) || !defined(META_PTR) || !defined(SLICE_AREA)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif

#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)
#define BLK_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)
/* the active project's slot: 0..127, -1 unsaved (docs/research/storage/project-pools-research.md section 1) */
#define ACTIVE_PROJECT (*(volatile signed char *)0x405CE899u)

#define POOL_STORE_END (0x600000u + 1u + POOL_BYTES / 512u)   /* link.c's image ends below */
#define LIB_SECTOR 0x700000u                                   /* lib.c's library */
#define PL_SB 0x6D0000u
#define PL_LISTS 0x6D0100u
#define PL_SPAN 256u
#define PL_N 129
#define PL_LEGACY 128
#define PL_END (PL_LISTS + 2u * (u32)PL_N * PL_SPAN)
_Static_assert(PL_SB >= POOL_STORE_END, "the lists lie above the pool image");
_Static_assert(PL_END <= LIB_SECTOR, "the lists lie below the library");
#define JUMP_SETTINGS 0x6FF000u                                /* Direct Jump's settings sector ('DN2S') */
_Static_assert(PL_END <= JUMP_SETTINGS, "the lists lie clear of Direct Jump's settings sector");
/* v0.65 (docs/design/system/banks.md): each project's banks B..D, a second list beside its bank A list: two
 * copies of BL_SPAN sectors (header last, as the lists), in the free range above them. Per bank
 * its directory page, its meta block and its sums; then the slice tables made on the instrument,
 * packed (slot, count, the slices), BL_SPAN's rest at most. The legacy list has none (banks came
 * after it) */
/* two ranges, upstream v0.65's own: around the library's extension (0x6E0600.., 0x6F0800..). v0.65.1..v0.69.1
 * had them at 0x5E0000 / 0x5F0000 (those sectors were our tunings, DSP copy and wishes cells); v0.69.2 moves them
 * back (csrc/sampler/dmove.c, once) and reads them only once every move is done (smp_pl_boot) */
#define BL_SPAN 464u
#define BL_LISTS 0x6E0600u
#define BL_END (BL_LISTS + 2u * 64u * BL_SPAN)
#define BL_LISTS2 0x6F0800u
#define BL_END2 (BL_LISTS2 + 2u * 64u * BL_SPAN)
_Static_assert(BL_LISTS >= 0x6E0500u && BL_END <= 0x6F0000u, "projects 0..63's bank lists: past the tunings, below the library's extension");
_Static_assert(BL_LISTS2 >= 0x6F0000u + 1u + 1792u && BL_END2 <= JUMP_SETTINGS, "64..127's: past the extension, below Direct Jump's sector");
#define BL_MAGIC 0x444E3242u                                   /* 'DN2B' */
#define BL_BANK (DATA_OFFSET / 512u + 0x2000u / 512u + 1u)    /* a bank's sectors: dir, meta, sums */
#define BL_PACK (1u + 3u * BL_BANK)                            /* the packed slice tables */
#define BL_PACK_BYTES ((BL_SPAN - BL_PACK) * 512u)
/* our RAM for them, past link.c's BANK_RAM: the staging (a list as on the +Drive), the sums and
 * entries a load must meet for banks B..D's slots, and each list's bank entries (res_build) */
#define BLR (BANK_RAM + 0x80000u)
#define BL_W ((u8 *)BLR)                                       /* sectors 1.. of a list */
#define BL_H ((u32 *)(BLR + 0x40000u))                         /* its header */
#define EXPECT_B ((u32 *)(BLR + 0x40200u))                     /* 384 sums */
#define EXPECT_BE(k) ((u8 *)(BLR + 0x40800u + 16u * ((u32)(k) - POOL_SLOTS)))   /* .. their entries */
#define BLENT(p, b) ((u8 *)(BLR + 0x42000u + 0x800u * (3u * (u32)(p) + (u32)(b) - 1u)))   /* list P's bank B entries */
#define BLVALID ((u8 *)(BLR + 0x42000u + 0x800u * 384u))      /* 128: list P's entries are there */
#define RES_BIG 0x10000u                                       /* v0.65: the reserved extents (every bank's) */
#define RLO_B ((u32 *)(BLR + 0x110000u))
#define RHI_B ((u32 *)(BLR + 0x150000u))
_Static_assert(BL_SPAN * 512u <= 0x40000u && 0x40800u + 16u * 384u <= 0x42000u
               && 0x42000u + 0x800u * 384u + 128u <= 0x110000u, "the bank lists' staging fits");
_Static_assert(0x80000u + 0x150000u + 4u * RES_BIG <= 0x700000u, "below the stack's 8 MB");

#define DIR_BYTES DATA_OFFSET
#define META_ROOM 0x2000u
#define SLICE_TB 768u
#define SLAREA_BYTES (POOL_SLOTS * SLICE_TB)
#define L_SUMS 1u
#define L_DIR 2u
#define L_META (L_DIR + DIR_BYTES / 512u)
#define L_AREA (L_META + META_ROOM / 512u)
_Static_assert(L_AREA + SLAREA_BYTES / 512u <= PL_SPAN, "a list fits its span");
_Static_assert(META_BYTES <= META_ROOM, "the meta block fits a list");

#define SB_MAGIC 0x444E324Au                                   /* 'DN2J' */
#define L_MAGIC 0x444E324Bu                                    /* 'DN2K' */
#define PL_VERSION 1u
#define F_META 1u
#define F_AREA 2u

/* our RAM */
#define PLR (SMP_MIRROR + 0x140000u)
#define SBUF ((u32 *)PLR)
#define HBUF ((u32 *)(PLR + 0x200u))
#define LDIR(p) ((u8 *)(PLR + 0x1000u + 0x1000u * (u32)(p)))   /* each list's directory page */
#define LSUM(p) ((u32 *)(PLR + 0x82000u + 0x200u * (u32)(p)))  /* .. and its sums */
#define W_BASE (PLR + 0x93000u)                                /* a list's sectors 1.., as on the +Drive */
#define W_SUMS ((u32 *)W_BASE)
#define W_DIR ((u8 *)(W_BASE + 0x200u))
#define W_META ((u8 *)(W_BASE + 0x200u + DIR_BYTES))
#define W_AREA ((u8 *)(W_BASE + 0x200u + DIR_BYTES + META_ROOM))
#define RLO RLO_B                                              /* reserved extents: starts (v0.65: BLR's) */
#define RHI RHI_B                                              /* .. and ends */
#define RES_MAX RES_BIG
#define EXPECT ((u32 *)(PLR + 0xD2000u))                       /* the sums this load must meet */
#define EXPECT_E(k) ((u8 *)(PLR + 0xD2200u + 16u * (u32)(k)))   /* .. for these entries */
#define LINFO ((struct linfo *)(PLR + 0xD3000u))
_Static_assert(0x93000u + 0x200u + DIR_BYTES + META_ROOM + SLAREA_BYTES <= 0xB0000u, "the staging fits");
_Static_assert(0x140000u + 0xD4000u <= 0x220000u, "below link.c's resident spans");
_Static_assert(RES_MAX >= (u32)PL_N * (POOL_SLOTS + 1u) + 128u * 3u * 127u, "every list's extents fit (v0.65: and its banks')");

struct linfo { u8 valid, copy, flags, pad; u32 seq; u32 spare[2]; };   /* 16 B: no 8-byte index (ColdFire) */

extern int smp_dir_ok, smp_meta_ok;
extern int mk2_ro(int p);                       /* mk2.c: slot P is open read-only */
extern int mk2_look;                            /* ... or may be in a moment (-1: none) */
extern void mk2_opened(int p, int how);         /* ... and the look at a slot just opened */
extern u32 smp_hi;
extern u8 *smp_pl_dirp(void);
extern u8 *smp_pl_metap(void);
extern u8 *smp_pl_areap(void);
extern int smp_pl_image_read(u32 off, u32 bytes, void *buf);
extern int smp_pl_image_write(u32 off, u32 bytes, const void *buf);
extern int smp_pl_dir_commit(u32 bytes);
extern void smp_pl_read_image(void);
extern u32 smp_pl_slot_sum(int k);
u32 smp_pl_expect(int k, const u8 *e);
extern void smp_pl_quiesce(void);
extern int smp_pl_idle(int force);
extern int smp_pl_list_ok(void);
extern int smp_pl_bad_any(void);
extern void smp_pl_bad_fix(void);
extern int smp_area_ok(void);
extern void smp_load(void);
extern int smp_lstate;
extern volatile u32 smp_periods;
extern int rec_busy(void);
extern int rec_running(void);

/* the hooks' counters (hooks.S): the OS's LOAD (0x40042E6E) begun, succeeded (with the slot),
 * ended; its NEW (0x400428C0, with the slot); which came last (1 LOAD, 2 NEW). Written by
 * the OS's own task, read here in the UI task. */
volatile u32 smp_pj_begins D_ = 0;
volatile u32 smp_pj_ends D_ = 0;
volatile u32 smp_pj_loads D_ = 0;
volatile u32 smp_pj_news D_ = 0;
volatile int smp_pj_slot D_ = -1;
volatile int smp_pj_newslot D_ = -1;
volatile u32 smp_pj_last D_ = 0;

int smp_pl_on D_ = 0;                   /* 0 off (one pool, as v0.37), 1 on */
int smp_pl_owner D_ = -1;               /* whose pool the image's directory is */
int smp_pl_state D_ = 0;                /* 0 idle, 1 a LOAD running, 2 a switch waiting, 3 restoring */
u32 smp_pl_writes D_ = 0;               /* sectors written, for the gate */
u32 smp_pl_switches D_ = 0;             /* switches applied */
u32 smp_pl_lists_written D_ = 0;
u32 smp_pl_events D_ = 0;               /* LOAD / NEW events taken */
int smp_pl_src D_ = -2;                 /* the last switch's source: a list, -1 empty */
int smp_pl_boot_case D_ = 0;            /* what the power-on found (docs/design/sampling/project-pools.md) */
u32 smp_pl_gen D_ = 0;

static u32 sb_seq D_ = 0, sb_dirsum D_ = 0, sb_tdirsum D_ = 0;
static int sb_cur D_ = -1;              /* the sector holding the newest superblock */
static int sb_pend D_ = 0, sb_pslot D_ = -1;
static int dirty D_ = 0;                /* the pool changed since its list was written */
static u32 seen_loads D_ = 0, seen_news D_ = 0;
static int sw_kind D_ = 0, sw_slot D_ = -1;
static u32 sw_since D_ = 0, end_at D_ = 0;
static int sw_blank2 D_ = 0, sw_rec D_ = 0;
static u32 res_rev D_ = 1, res_built D_ = 0;
static u32 res_gen D_ = 1;                      /* bumped by every res_build: RLO, RHI, res_n are new */
static u32 res_n D_ = 0;
static int res_owner D_ = -2;

u32 le32(const u8 *p);                          /* one copy in the chunk (room, 2026-12-05): sampler/link.c */
void put_le32(u8 *p, u32 v);
/* v0.88 (from RIFT, the owner: "the 32 MB record space MUST clear with a new project"): an entry
 * whose frames lie in the recordings' area. That area is the open project's alone now
 * (link.c smp_rec_place), so another project may have recorded over a take this list names: one
 * with a known sum is checked by the loader as ever (wrong -> silent, NOT LOADED); one without
 * is held silent (a sum nothing meets), never played as someone else's frames, and kept */
static int area_entry(const u8 *e)
{
    u32 a = le32(e), f = le32(e + 4);
    return f && a >= SMP_POOL_DDR + REC_OFFSET && a < SMP_POOL_DDR + REC_END;
}
#define AREA_UNKNOWN 0xFFFFFFFFu

static u32 csum(const u8 *p, u32 n)            /* link.c's checksum (the image header's) */
{
    u32 a = 1, b = 0;
    for (u32 k = 0; k < n; k++) {
        a += p[k];
        b += a;
    }
    return b << 16 ^ a;
}

static void copy(u8 *d, const u8 *s, u32 n) { for (u32 k = 0; k < n; k++) d[k] = s[k]; }
static void zero(u8 *d, u32 n) { for (u32 k = 0; k < n; k++) d[k] = 0; }

/* -- the region, bounded --------------------------------------------------------------- */

static int pl_in(u32 sector, u32 bytes)
{
    u32 n = bytes / 512u;
    if (BLK_READY && bytes && !(bytes & 511u) && sector >= BL_LISTS && sector < BL_END
        && n <= BL_END - sector && BLK_SECTORS >= BL_END2)
        return 1;                               /* v0.65: the bank lists */
    if (BLK_READY && bytes && !(bytes & 511u) && sector >= BL_LISTS2 && sector < BL_END2
        && n <= BL_END2 - sector && BLK_SECTORS >= BL_END2)
        return 1;
    return BLK_READY && bytes && !(bytes & 511u) && sector >= PL_SB && sector < PL_END
           && n <= PL_END - sector && BLK_SECTORS >= PL_END;
}

static int pl_rd(u32 sector, u32 bytes, void *buf)
{
    return pl_in(sector, bytes) ? BLK_READ(sector, bytes, buf) : -1;
}

extern int smp_er_lock;                         /* v0.39: ERASE MOD DATA (erase.c) */
static int pl_wr(u32 sector, u32 bytes, const void *buf)
{
    if (smp_er_lock || !pl_in(sector, bytes))
        return -1;
    smp_pl_writes += bytes / 512u;
    return BLK_WRITE(sector, bytes, buf);
}

static u32 list_sector(int p, int c) { return PL_LISTS + PL_SPAN * (2u * (u32)p + (u32)c); }

static int active(void)
{
    int a = ACTIVE_PROJECT;
    return a >= 0 && a < 128 ? a : -1;
}

/* -- the superblock ---------------------------------------------------------------------- */

static u32 sb_check(const u32 *s) { return csum((const u8 *)s, 40) ^ 0x504C5342u; }

static int sb_load(void)                       /* -> 1 found, 0 none, -1 the device refused */
{
    int best = -1;
    u32 bseq = 0;
    for (int c = 0; c < 2; c++) {
        if (pl_rd(PL_SB + (u32)c, 512u, SBUF) != 0)
            return -1;
        if (SBUF[0] != SB_MAGIC || SBUF[1] != PL_VERSION || SBUF[10] != sb_check(SBUF))
            continue;
        if (best < 0 || SBUF[2] > bseq) {
            best = c;
            bseq = SBUF[2];
        }
    }
    if (best < 0)
        return 0;
    if (pl_rd(PL_SB + (u32)best, 512u, SBUF) != 0)
        return -1;
    sb_cur = best;
    sb_seq = SBUF[2];
    smp_pl_gen = SBUF[3];
    smp_pl_owner = (int)SBUF[4];
    if (smp_pl_owner < -1 || smp_pl_owner > 127)
        smp_pl_owner = -1;
    sb_pend = (int)SBUF[5];
    sb_pslot = (int)SBUF[6];
    sb_dirsum = SBUF[7];
    sb_tdirsum = SBUF[8];
    return 1;
}

/* into the older copy; the newer stays until this one is whole */
static int sb_store(void)
{
    for (int k = 0; k < 128; k++)
        SBUF[k] = 0;
    SBUF[0] = SB_MAGIC;
    SBUF[1] = PL_VERSION;
    SBUF[2] = sb_seq + 1u;
    SBUF[3] = smp_pl_gen;
    SBUF[4] = (u32)smp_pl_owner;
    SBUF[5] = (u32)sb_pend;
    SBUF[6] = (u32)sb_pslot;
    SBUF[7] = sb_dirsum;
    SBUF[8] = sb_tdirsum;
    SBUF[9] = 0;
    SBUF[10] = sb_check(SBUF);
    int c = sb_cur == 0 ? 1 : 0;
    if (pl_wr(PL_SB + (u32)c, 512u, SBUF) != 0)
        return -1;
    sb_cur = c;
    sb_seq++;
    return 0;
}

/* -- the lists --------------------------------------------------------------------------- */

static u32 h_check(const u32 *h) { return csum((const u8 *)h, 44) ^ 0x504C4B31u; }

static int h_ok(const u32 *h, int p)
{
    return h[0] == L_MAGIC && h[1] == PL_VERSION && h[2] == (u32)p && h[4] == smp_pl_gen
           && h[11] == h_check(h);
}

/* list P's copy C into W_*: its header in HBUF, every part checked -> 0 */
static int copy_read(int p, int c)
{
    u32 s = list_sector(p, c);
    if (pl_rd(s, 512u, HBUF) != 0 || !h_ok(HBUF, p))
        return -1;
    u32 fl = HBUF[5];
    if (pl_rd(s + L_SUMS, 512u + DIR_BYTES, (void *)W_BASE) != 0
        || csum((const u8 *)W_SUMS, 512u) != HBUF[6] || csum(W_DIR, DIR_BYTES) != HBUF[7]
        || le32(W_DIR) != POOL_MAGIC)
        return -1;
    if (fl & F_META) {
        if (pl_rd(s + L_META, META_ROOM, W_META) != 0 || csum(W_META, META_ROOM) != HBUF[8])
            return -1;
    }
    if (fl & F_AREA) {
        if (pl_rd(s + L_AREA, SLAREA_BYTES, W_AREA) != 0 || csum(W_AREA, SLAREA_BYTES) != HBUF[9])
            return -1;
    }
    return 0;
}

/* the newest whole copy of list P into W_* (and the cache) -> 0; -1 none */
static int list_read(int p)
{
    u32 hs[2] = {0, 0};
    int ok[2] = {0, 0};
    for (int c = 0; c < 2; c++)
        if (pl_rd(list_sector(p, c), 512u, HBUF) == 0 && h_ok(HBUF, p)) {
            ok[c] = 1;
            hs[c] = HBUF[3];
        }
    struct linfo *li = &LINFO[p];
    u32 top = hs[0] > hs[1] ? hs[0] : hs[1];
    int first = ok[1] && (!ok[0] || hs[1] > hs[0]) ? 1 : 0;   /* the newer header first */
    for (int t = 0; t < 2; t++) {
        int c = t == 0 ? first : 1 - first;
        if (!ok[c] || copy_read(p, c) != 0)
            continue;
        li->valid = 1;
        li->copy = (u8)c;
        li->flags = (u8)HBUF[5];
        li->seq = top;                          /* the next write goes past both */
        copy(LDIR(p), W_DIR, DIR_BYTES);
        copy((u8 *)LSUM(p), (const u8 *)W_SUMS, 512u);
        res_rev++;
        return 0;
    }
    li->valid = 0;
    li->seq = top;
    res_rev++;
    return -1;
}

static void empty_dir(u8 *d)
{
    zero(d, DIR_BYTES);
    put_le32(d, POOL_MAGIC);
}

/* (2026-12-18, csrc/recall) slot K's sum for a list, E its entry: the frames' own, or, the loader not through with them, the
 * one they must still meet. A sample on its way back from the library lies elsewhere until then (a recalled list's slot: at
 * no place of its own), so a list saved meanwhile without it would play another sample's frames */
u32 smp_pl_list_sum(int k, const u8 *e)
{
    u32 s = smp_pl_slot_sum(k);
    return s ? s : smp_pl_expect(k, e);
}

/* W_* := the pool as it is now (the image's directory, meta block and slice area) ->
 * its flags, or -1 */
static int snapshot(void)
{
    u8 *dir = smp_pl_dirp();
    int fl = 0;
    if (!smp_dir_ok || !smp_hi || le32(dir) != POOL_MAGIC) {
        empty_dir(W_DIR);
        for (int k = 0; k < 128; k++)
            W_SUMS[k] = 0;
        return 0;
    }
    copy(W_DIR, dir, DIR_BYTES);
    for (int k = 0; k < 128; k++)
        W_SUMS[k] = k < POOL_SLOTS ? smp_pl_list_sum(k, dir + 8 + 16 * k) : 0;
    if (smp_meta_ok && le32(dir + META_PTR) == META_PTR_MAGIC) {
        copy(W_META, smp_pl_metap(), META_ROOM);
        fl |= F_META;
    }
    int area = 0;
    for (u32 k = 0; k < POOL_SLOTS; k++)
        if (dir[8 + 16 * k + 14] & 1)
            area = 1;
    if (area && smp_area_ok()) {
        /* the +Drive's slice area (link.c writes a table there before its entry's
         * directory: no edit is pending while a list is written, smp_pl_list_ok) */
        if (smp_pl_image_read(SLICE_AREA, SLAREA_BYTES, W_AREA) != 0)
            return -1;
        fl |= F_AREA;
    }
    return fl;
}

/* W_* (with FL) as list P: into its older copy, the parts, then the header -> 0 */
static int list_write(int p, int fl)
{
    if (p < 0 || p >= PL_N || fl < 0)
        return -1;
    struct linfo *li = &LINFO[p];
    int c = li->valid ? 1 - li->copy : 0;
    u32 s = list_sector(p, c), seq = li->seq + 1u;
    u32 *h = HBUF;
    for (int k = 0; k < 128; k++)
        h[k] = 0;
    h[0] = L_MAGIC;
    h[1] = PL_VERSION;
    h[2] = (u32)p;
    h[3] = seq;
    h[4] = smp_pl_gen;
    h[5] = (u32)fl;
    h[6] = csum((const u8 *)W_SUMS, 512u);
    h[7] = csum(W_DIR, DIR_BYTES);
    h[8] = fl & F_META ? csum(W_META, META_ROOM) : 0;
    h[9] = fl & F_AREA ? csum(W_AREA, SLAREA_BYTES) : 0;
    h[10] = META_ROOM;
    h[11] = h_check(h);
    if (pl_wr(s + L_SUMS, 512u + DIR_BYTES, (const void *)W_BASE) != 0
        || ((fl & F_META) && pl_wr(s + L_META, META_ROOM, W_META) != 0)
        || ((fl & F_AREA) && pl_wr(s + L_AREA, SLAREA_BYTES, W_AREA) != 0)
        || pl_wr(s, 512u, h) != 0) {
        li->seq = seq;                          /* that copy is not to be trusted now */
        if (li->valid && li->copy == (u8)c)
            li->valid = 0;
        return -1;
    }
    li->valid = 1;
    li->copy = (u8)c;
    li->flags = (u8)fl;
    li->seq = seq;
    copy(LDIR(p), W_DIR, DIR_BYTES);
    copy((u8 *)LSUM(p), (const u8 *)W_SUMS, 512u);
    res_rev++;
    smp_pl_lists_written++;
    return 0;
}

/* -- v0.65: the bank lists ----------------------------------------------------------------- */

extern u8 *smp_pl_bankp(int b);
extern void smp_pl_bank_blank(int b);
extern int smp_pl_banks_write(void);
extern int smp_bank_blocked;
static u8 bl_valid[128] D_;
static u8 bl_copy[128] D_;
static u32 bl_seq[128] D_;
static u32 bl_sum[128] D_;                      /* each valid list's body's sum (unchanged banks: no write) */
#define BL_BODY ((BL_SPAN - 1u) * 512u)

static u32 bl_sector(int p, int c)
{
    return p < 64 ? BL_LISTS + BL_SPAN * (2u * (u32)p + (u32)c) : BL_LISTS2 + BL_SPAN * (2u * (u32)(p - 64) + (u32)c);
}
static u32 bl_check(const u32 *h) { return csum((const u8 *)h, 44) ^ 0x424C4B31u; }
static int bl_hok(const u32 *h, int p)
{
    return h[0] == BL_MAGIC && h[1] == PL_VERSION && h[2] == (u32)p && h[4] == smp_pl_gen
           && h[11] == bl_check(h);
}
static u8 *bl_part(u32 b) { return BL_W + (b - 1u) * BL_BANK * 512u; }   /* bank B's dir, meta, sums */

static void bl_cache(int p)                     /* list P's bank entries, for res_build */
{
    for (u32 b = 1; b < BANK_N; b++)
        copy(BLENT(p, b), bl_part(b) + 8, 16u * POOL_SLOTS);
    BLVALID[p] = 1;
    res_rev++;
}

/* BL_W := banks B..D as the pages are now: each live page's directory, meta block and sums;
 * then every slice table made on the instrument, packed (as many as BL_PACK_BYTES hold) */
static void bl_snapshot(void)
{
    zero(BL_W, BL_BODY);
    u8 *pk = BL_W + (BL_PACK - 1u) * 512u;
    u32 at = 0;
    for (u32 b = 1; b < BANK_N; b++) {
        u8 *pg = smp_pl_bankp((int)b), *w = bl_part(b);
        if (!pg || !smp_bank_live((int)b))
            continue;                           /* (a page not in use: zeros, restored empty) */
        copy(w, pg, DIR_BYTES);
        copy(w + DIR_BYTES, pg + BANK_META, 0x2000u);
        u32 *sums = (u32 *)(w + DIR_BYTES + 0x2000u);
        for (u32 s = 0; s < POOL_SLOTS; s++)
            sums[s] = smp_pl_list_sum(G_OF(b, s), pg + 8u + 16u * s);
        for (u32 s = 0; s < 127u; s++) {
            const u8 *e = pg + 8u + 16u * s;
            u32 n = e[13] > 64u ? 64u : e[13];
            if (!(e[14] & 1u) || !n || at + 4u + 12u * n + 2u > BL_PACK_BYTES)
                continue;
            u32 g = (u32)G_OF(b, s);
            pk[at] = (u8)g;
            pk[at + 1] = (u8)(g >> 8);
            pk[at + 2] = (u8)n;
            pk[at + 3] = 0;
            copy(pk + at + 4, pg + BANK_SLICES + 768u * s, 12u * n);
            at += 4u + 12u * n;
        }
    }
    pk[at] = 0xFF;
    pk[at + 1] = 0xFF;
}

/* BL_W as project P's bank list: into its older copy, the body, then the header -> 0 */
static int bl_write(int p)
{
    if (p < 0 || p >= 128)
        return 0;                               /* (the legacy list has no banks) */
    u32 body = csum(BL_W, BL_BODY);
    if (bl_valid[p] && bl_sum[p] == body)
        return 0;                               /* the banks as that list has them: nothing to write */
    int c = bl_valid[p] ? 1 - bl_copy[p] : 0;
    u32 s = bl_sector(p, c), seq = bl_seq[p] + 1u;
    u32 *h = BL_H;
    for (int k = 0; k < 128; k++)
        h[k] = 0;
    h[0] = BL_MAGIC;
    h[1] = PL_VERSION;
    h[2] = (u32)p;
    h[3] = seq;
    h[4] = smp_pl_gen;
    h[5] = body;
    h[11] = bl_check(h);
    for (u32 o = 0; o < BL_BODY; o += 0x10000u) {
        u32 n = BL_BODY - o < 0x10000u ? BL_BODY - o : 0x10000u;
        if (pl_wr(s + 1u + o / 512u, n, BL_W + o) != 0) {
            bl_seq[p] = seq;
            if (bl_valid[p] && bl_copy[p] == (u8)c)
                bl_valid[p] = 0;
            return -1;
        }
    }
    if (pl_wr(s, 512u, h) != 0) {
        bl_seq[p] = seq;
        if (bl_valid[p] && bl_copy[p] == (u8)c)
            bl_valid[p] = 0;
        return -1;
    }
    bl_valid[p] = 1;
    bl_copy[p] = (u8)c;
    bl_seq[p] = seq;
    bl_sum[p] = body;
    bl_cache(p);
    return 0;
}

/* the newest whole copy of project P's bank list into BL_W -> 0; -1 none */
static int bl_read(int p)
{
    if (p < 0 || p >= 128)
        return -1;
    u32 hs[2] = {0, 0};
    int ok[2] = {0, 0};
    for (int c = 0; c < 2; c++)
        if (pl_rd(bl_sector(p, c), 512u, BL_H) == 0 && bl_hok(BL_H, p)) {
            ok[c] = 1;
            hs[c] = BL_H[3];
        }
    bl_seq[p] = hs[0] > hs[1] ? hs[0] : hs[1];
    int first = ok[1] && (!ok[0] || hs[1] > hs[0]) ? 1 : 0;
    for (int t = 0; t < 2; t++) {
        int c = t == 0 ? first : 1 - first;
        if (!ok[c] || pl_rd(bl_sector(p, c), 512u, BL_H) != 0)
            continue;
        u32 want = BL_H[5], bad = 0;
        for (u32 o = 0; o < BL_BODY && !bad; o += 0x10000u) {
            u32 n = BL_BODY - o < 0x10000u ? BL_BODY - o : 0x10000u;
            bad = pl_rd(bl_sector(p, c) + 1u + o / 512u, n, BL_W + o) != 0;
        }
        if (bad || csum(BL_W, BL_BODY) != want)
            continue;
        bl_valid[p] = 1;
        bl_copy[p] = (u8)c;
        bl_sum[p] = want;
        bl_cache(p);
        return 0;
    }
    bl_valid[p] = 0;
    BLVALID[p] = 0;
    res_rev++;
    return -1;
}

/* the pages := BL_W (OK), or every bank empty; what the loader must find for their slots */
static void bl_restore(int ok)
{
    for (u32 b = 1; b < BANK_N; b++) {
        u8 *pg = smp_pl_bankp((int)b), *w = bl_part(b);
        smp_pl_bank_blank((int)b);
        if (ok && le32(w) == BANK_MAGIC && le32(w + 4) <= POOL_SLOTS) {
            copy(pg, w, DIR_BYTES);
            copy(pg + BANK_META, w + DIR_BYTES, 0x2000u);
        }
        const u32 *sums = (const u32 *)(w + DIR_BYTES + 0x2000u);
        for (u32 s = 0; s < POOL_SLOTS; s++) {
            int g = G_OF(b, s);
            EXPECT_B[g - POOL_SLOTS] = ok ? sums[s] : 0u;
            copy(EXPECT_BE(g), pg + 8u + 16u * s, 16);
            if (!EXPECT_B[g - POOL_SLOTS] && area_entry(pg + 8u + 16u * s))
                EXPECT_B[g - POOL_SLOTS] = AREA_UNKNOWN;   /* v0.88: held silent */
        }
    }
    if (!ok)
        return;
    const u8 *pk = BL_W + (BL_PACK - 1u) * 512u;
    for (u32 at = 0; at + 4u <= BL_PACK_BYTES;) {
        u32 g = pk[at] | (u32)pk[at + 1] << 8, n = pk[at + 2];
        if (g == 0xFFFFu || g < POOL_SLOTS || g >= (u32)SMP_ALL || n > 64u || at + 4u + 12u * n > BL_PACK_BYTES)
            break;
        u8 *pg = smp_pl_bankp((int)G_BANK(g));
        copy(pg + BANK_SLICES + 768u * G_SLOT(g), pk + at + 4, 12u * n);
        at += 4u + 12u * n;
    }
}

/* -- extents no new sample may take ------------------------------------------------------- */

/* v0.92 (POOL FULL in a new project, a tester's report 2026-12-07): 1 while link.c's pool_room
 * looks for room a second time, the first having found none. Then another project's bank A
 * sample that the +Drive library can give back (its LIBID, a slot below the recorder's, no slice
 * table after its frames, not in the recordings' area) holds nothing; a recording, a sample with
 * no library identity, banks B..D's samples (their lists keep no LIBID) and every meta block
 * still hold theirs. That project's slot fails its sum when it is loaded again and comes back
 * from the library (link.c bk_queue): never wrong, never lost while the library keeps it */
int smp_pl_soft D_ = 0;
static int res_soft D_ = 0;
u32 smp_pl_res_soft D_ = 0;                     /* extents the last soft build left free (the gate) */
/* (the second review of the same fix in its sister code, P-A1 and P-A2:) a slot gives its room only if
 * its list holds its sum and the library holds its copy NOW: the frames, the format and the sum its
 * LIBID names (lib_id: the sum mixed with its address). A sample deleted from the +Drive library since,
 * or one with no sum, keeps its room. The library's (sum, frames | format) pairs, sorted by sum, in
 * our RAM for the soft build (only when the pool is otherwise full) */
#define LXS ((u32 *)(SMP_MIRROR + 0x410000u))  /* sums */
#define LXF ((u32 *)(SMP_MIRROR + 0x420000u))  /* frames | format << 31 (parallel: no 8-scaled index) */
_Static_assert(0x420000u + 16384u * 4u <= SMP_MIRROR_BYTES, "the library's sorted sums inside the mirror");
extern int smp_lib_cap(void), smp_lib_used(int k), smp_lib_fmt(int k);
extern u32 smp_lib_sum(int k), smp_lib_frames(int k);
static u32 lx_n D_ = 0;
#if STEREO                                       /* stereo: bit 30 (a sample's frames are below 2^30: the pool is 400 MB) */
#define LX_KEY(fr, fmt) (((fr) & 0x3FFFFFFFu) | (u32)((fmt) != 0) << 31 | (u32)IS_ST(fmt) << 30)
#else
#define LX_KEY(fr, fmt) (((fr) & 0x7FFFFFFFu) | (u32)((fmt) != 0) << 31)
#endif

static void lx_build(void)
{
    int cap = smp_lib_cap();
    if (cap > 16384)
        cap = 16384;
    lx_n = 0;
    for (int k = 0; k < cap; k++)
        if (smp_lib_used(k)) {
            LXS[lx_n] = smp_lib_sum(k);
            LXF[lx_n] = LX_KEY(smp_lib_frames(k), smp_lib_fmt(k));
            lx_n++;
        }
    for (u32 gap = lx_n / 2u; gap > 0; gap /= 2u)
        for (u32 i = gap; i < lx_n; i++) {
            u32 a = LXS[i], f = LXF[i], j = i;
            while (j >= gap && LXS[j - gap] > a) {
                LXS[j] = LXS[j - gap];
                LXF[j] = LXF[j - gap];
                j -= gap;
            }
            LXS[j] = a;
            LXF[j] = f;
        }
}

/* the library holds a sample of SUM with FR frames of format FMT */
static int lx_has(u32 sum, u32 fr, u32 fmt)
{
    u32 lo = 0, hi = lx_n, want = LX_KEY(fr, fmt);
    while (lo < hi) {
        u32 mid = (lo + hi) / 2u;
        if (LXS[mid] < sum)
            lo = mid + 1u;
        else
            hi = mid;
    }
    for (; lo < lx_n && LXS[lo] == sum; lo++)
        if (LXF[lo] == want)
            return 1;
    return 0;
}

static void res_add(u32 lo, u32 hi)
{
    if (hi > lo && res_n < RES_MAX) {
        RLO[res_n] = lo;
        RHI[res_n] = hi;
        res_n++;
    }
}

/* every frame extent and meta block a list other than the owner's names (the owner's pool is
 * the image's directory, which link.c's own checks already keep), sorted and merged */
static void res_build(void)
{
    res_n = 0;
    smp_pl_res_soft = 0;
    if (smp_pl_soft)
        lx_build();
    for (int p = 0; p < PL_N; p++) {
        if (!LINFO[p].valid || p == smp_pl_owner)
            continue;
        const u8 *d = LDIR(p);
        for (u32 k = 0; k < POOL_SLOTS; k++) {
            const u8 *e = d + 8 + 16 * k;
            u32 addr = le32(e), fr = le32(e + 4), fmt = e[12];
            if (addr < SMP_POOL_DDR + DATA_OFFSET || !fr)
                continue;
            u32 lo = addr - SMP_POOL_DDR, n = fr * FRAME_BYTES(fmt);
            u32 ns = e[13] > 64 ? 64u : e[13];
            if (ns && !(e[14] & 1))
                n = (((lo + n + 3u) & ~3u) - lo) + 12u * ns;
            u32 id = le32(d + LIBID_OFFSET + 4u * k);
            if (smp_pl_soft && k < REC_FIRST && id && LSUM(p)[k] && !(ns && !(e[14] & 1))
                && !(lo < REC_END && lo + n > REC_OFFSET) && lx_has(id ^ addr * 0x9E3779B1u, fr, fmt)) {
                smp_pl_res_soft++;                  /* (the library gives it back: v0.92) */
                continue;
            }
            res_add(lo & ~511u, (lo + n + 511u) & ~511u);
        }
        if (le32(d + META_PTR) == META_PTR_MAGIC) {
            u32 mo = le32(d + META_PTR + 4), mn = le32(d + META_PTR + 8);
            if (mn <= META_ROOM)
                res_add(mo & ~511u, (mo + mn + 511u) & ~511u);
        }
        if (p < 128 && BLVALID[p])              /* v0.65: and its banks' */
            for (u32 b = 1; b < BANK_N; b++)
                for (u32 k = 0; k < 127u; k++) {
                    const u8 *e = BLENT(p, b) + 16u * k;
                    u32 addr = le32(e), fr = le32(e + 4), fmt = e[12];
                    if (addr < SMP_POOL_DDR + DATA_OFFSET || !fr)
                        continue;
                    u32 lo = addr - SMP_POOL_DDR, n = fr * FRAME_BYTES(fmt);
                    u32 ns = e[13] > 64 ? 64u : e[13];
                    if (ns && !(e[14] & 1))
                        n = (((lo + n + 3u) & ~3u) - lo) + 12u * ns;
                    res_add(lo & ~511u, (lo + n + 511u) & ~511u);
                }
    }
    /* shell sort by lo, then merge */
    for (u32 gap = res_n / 2u; gap > 0; gap /= 2u)
        for (u32 i = gap; i < res_n; i++) {
            u32 lo = RLO[i], hi = RHI[i], j = i;
            while (j >= gap && RLO[(j - gap)] > lo) {
                RLO[j] = RLO[(j - gap)];
                RHI[j] = RHI[(j - gap)];
                j -= gap;
            }
            RLO[j] = lo;
            RHI[j] = hi;
        }
    u32 m = 0;
    for (u32 i = 0; i < res_n; i++) {
        if (m && RLO[i] <= RHI[(m - 1)]) {
            if (RHI[i] > RHI[(m - 1)])
                RHI[(m - 1)] = RHI[i];
            continue;
        }
        RLO[m] = RLO[i];
        RHI[m] = RHI[i];
        m++;
    }
    res_n = m;
    res_gen++;                                  /* (smp_pl_banks_clash: the extents are new) */
    res_built = res_rev;
    res_owner = smp_pl_owner;
    res_soft = smp_pl_soft;
}

static inline __attribute__((always_inline)) void res_fresh(void)   /* (in line: asked per slot, 2026-12-17) */
{
    if (res_built != res_rev || res_owner != smp_pl_owner || res_soft != smp_pl_soft)
        res_build();
}

/* [LO, HI) of the pool (byte offsets) against every other list's extents -> the end of the
 * first reserved extent it meets (all free up to the next), 0: none */
u32 smp_pl_clash(u32 lo, u32 hi)
{
    if (!smp_pl_on || hi <= lo)
        return 0;
    res_fresh();
    u32 a = 0, b = res_n;                       /* the first extent whose end is past LO */
    while (a < b) {
        u32 m = (a + b) / 2u;
        if (RHI[m] <= lo)
            a = m + 1;
        else
            b = m;
    }
    return a < res_n && RLO[a] < hi ? RHI[a] : 0;
}

/* (2026-12-17, load-2.0 cut 1) link.c smp_bank_live's question, smp_pl_clash(BANK_AREA, TABLE_AREA) != 0: asked for
 * every slot of banks B..D at every UI pass (the identity engine's sweep, 384 slots, twice each), its answer kept
 * while the extents it was worked out from are the same ones (res_gen): the same answer as smp_pl_clash's, always */
static u32 bc_gen D_ = 0, bc_val D_ = 0;
int smp_pl_banks_clash(void)
{
    if (!smp_pl_on)
        return 0;
    res_fresh();
    if (bc_gen != res_gen) {
        bc_val = smp_pl_clash(BANK_AREA, TABLE_AREA) != 0;
        bc_gen = res_gen;
    }
    return (int)bc_val;
}

/* the first reserved extent starting at or after AT -> its start, 0xFFFFFFFF none */
u32 smp_pl_next(u32 at)
{
    if (!smp_pl_on)
        return 0xFFFFFFFFu;
    res_fresh();
    for (u32 i = 0; i < res_n; i++)
        if (RLO[i] >= at)
            return RLO[i];
    return 0xFFFFFFFFu;
}

int smp_pl_res_count(void) { if (!smp_pl_on) return 0; res_fresh(); return (int)res_n; }
u32 smp_pl_res_end(int i) { return i >= 0 && (u32)i < res_n ? RHI[i] : 0; }

/* the sum the loader must find for slot K's frames, whose entry is E: what the list it came
 * from recorded for that very entry; 0: none asked (another entry, or not known) */
u32 smp_pl_expect(int k, const u8 *e)
{
    if (smp_pl_on && k >= POOL_SLOTS && k < SMP_ALL && EXPECT_B[k - POOL_SLOTS]) {   /* v0.65: banks B..D */
        const u8 *x = EXPECT_BE(k);
        for (int j = 0; j < 16; j++)
            if (x[j] != e[j])
                return 0;
        return EXPECT_B[k - POOL_SLOTS];
    }
    if (!smp_pl_on || k < 0 || k >= POOL_SLOTS || !EXPECT[k])
        return 0;
    const u8 *x = EXPECT_E(k);
    for (int j = 0; j < 16; j++)
        if (x[j] != e[j])
            return 0;
    return EXPECT[k];
}

static void expect_clear(void)
{
    for (int k = 0; k < POOL_SLOTS; k++)
        EXPECT[k] = 0;
    for (int k = POOL_SLOTS; k < SMP_ALL; k++)
        EXPECT_B[k - POOL_SLOTS] = 0;
}

int smp_pl_busy(void) { return smp_pl_on && smp_pl_state != 0; }

/* -- a switch ----------------------------------------------------------------------------- */

/* the end of the directory's extents: the image header's bytes */
static u32 dir_extent_end(const u8 *d)
{
    u32 top = DIR_BYTES;
    for (u32 k = 0; k < POOL_SLOTS; k++) {
        const u8 *e = d + 8 + 16 * k;
        u32 addr = le32(e), fr = le32(e + 4);
        if (addr < SMP_POOL_DDR + DATA_OFFSET || !fr)
            continue;
        u32 end = addr - SMP_POOL_DDR + fr * FRAME_BYTES(e[12]) + 12u * 64u;
        if (end > top && end <= POOL_BYTES)
            top = end;
    }
    if (le32(d + META_PTR) == META_PTR_MAGIC) {
        u32 end = le32(d + META_PTR + 4) + le32(d + META_PTR + 8);
        if (end > top && end <= POOL_BYTES)
            top = end;
    }
    return (top + 511u) & ~511u;
}

static int meta_place_ok(const u8 *d)
{
    u32 off = le32(d + META_PTR + 4), n = le32(d + META_PTR + 8);
    n = (n + 511u) & ~511u;
    return le32(d + META_PTR) == META_PTR_MAGIC && n && n <= META_ROOM && !(off & 511u)
           && off >= DATA_OFFSET && off + n <= POOL_BYTES && !(off < REC_END && off + n > REC_OFFSET)
           && !(off < SLICE_AREA + SLAREA_BYTES && off + n > TABLE_AREA);
}

/* (2026-12-18, csrc/recall/set.c) KIND 3 of apply: the list a recall brought with it. Its bytes stay where they are until
 * smp_pl_settled; smp_pl_absent: the slots this DN2 has no sample for, 0xFFFFFFFF: no memory, the pool as it was */
static const u8 *rl_list D_ = 0, *rl_folders D_ = 0;
static u32 rl_n D_ = 0, rl_nf D_ = 0;
u32 smp_pl_absent D_ = 0;

/* one of our lists names entry E (its place, frames, rate, format), of frames with this SUM: they are still there, since
 * no new sample gets a place a list names. (A bank's entry is taken without a sum: the loader checks the frames) */
int smp_pl_named(const u8 *e, u32 sum)
{
    const u32 *x = (const u32 *)e;
    for (int p = 0; p < PL_N; p++) {
        const u32 *d = (const u32 *)(LDIR(p) + 8);
        for (u32 k = 0; LINFO[p].valid && k < POOL_SLOTS; k++)
            if (d[4 * k] == x[0] && d[4 * k + 1] == x[1] && d[4 * k + 2] == x[2] && d[4 * k + 3] == x[3] && LSUM(p)[k] == sum)
                return 1;
        d = p < 128 ? (const u32 *)BLENT(p, 1) : d;
        for (u32 k = 0; p < 128 && BLVALID[p] && k < (BANK_N - 1u) * POOL_SLOTS; k++)
            if (d[4 * k] == x[0] && d[4 * k + 1] == x[1] && d[4 * k + 2] == x[2] && d[4 * k + 3] == x[3])
                return 1;
    }
    return 0;
}

static int stage_recall(void)                   /* W_* and BL_W := the recalled list -> its flags, -1 */
{
    struct trc_stage o;                         /* (field by field: no memcpy of a constant one) */
    o.dir = W_DIR;
    o.meta = W_META;
    o.area = W_AREA;
    o.sums = W_SUMS;
    o.bl = BL_W;
    o.bank_bytes = BL_BANK * 512u;
    o.pack_at = (BL_PACK - 1u) * 512u;
    o.pack_bytes = BL_PACK_BYTES;
    if (trc_pool(&o, rl_list, rl_n, rl_folders, rl_nf, &smp_pl_absent) == 0)
        return F_META | F_AREA;
    smp_pl_absent = 0xFFFFFFFFu;
    return -1;
}

/* the pool becomes project SLOT's: KIND 1 its list (or the legacy one, if it has none), 2 an
 * empty pool (NEW), 3 the list a recall brought. The image's directory, meta block and slice area are rewritten, the
 * superblock names the new owner, and the loader sends the DSP what the new pool needs (the
 * kit's samples first; a sample already in the DSP's memory costs nothing). -> 0 */
static int apply(int kind, int slot)
{
    int src = -1;
    if (kind == 1) {
        if (slot >= 0 && LINFO[slot].valid && list_read(slot) == 0)
            src = slot;
        else if (LINFO[PL_LEGACY].valid && list_read(PL_LEGACY) == 0)
            src = PL_LEGACY;
    }
    int fl = kind == 3 ? stage_recall() : 0;
    if (fl < 0) {                               /* (no memory: the samples stay, of a project in no slot now) */
        smp_pl_owner = slot;
        sb_pend = 0;
        sb_store();
        smp_load();
        return -1;
    }
    if (kind == 3) {
        ;
    } else if (src < 0) {
        empty_dir(W_DIR);
        for (int k = 0; k < 128; k++)
            W_SUMS[k] = 0;
    } else {
        fl = LINFO[src].flags;
    }
    /* the switch's intent first: a power cut from here on finishes it at the next power-on
     * (or puts the old pool back, if the OS did not keep the new project) */
    sb_pend = kind;
    sb_pslot = slot;
    sb_tdirsum = csum(W_DIR, DIR_BYTES);
    if (sb_store() != 0)
        return -1;
    u8 *dir = smp_pl_dirp();
    copy(dir, W_DIR, DIR_BYTES);
    smp_dir_ok = 1;
    for (int k = 0; k < POOL_SLOTS; k++) {
        EXPECT[k] = W_SUMS[k];
        copy(EXPECT_E(k), dir + 8 + 16 * (u32)k, 16);
        if (!EXPECT[k] && area_entry(dir + 8 + 16 * (u32)k))
            EXPECT[k] = AREA_UNKNOWN;           /* v0.88: held silent */
    }
    if ((fl & F_META) && meta_place_ok(dir)) {
        copy(smp_pl_metap(), W_META, META_ROOM);
        u32 n = (le32(dir + META_PTR + 8) + 511u) & ~511u;
        smp_pl_image_write(le32(dir + META_PTR + 4), n, W_META);
    }
    if ((fl & F_AREA) && smp_area_ok()) {
        copy(smp_pl_areap(), W_AREA, SLAREA_BYTES);
        smp_pl_image_write(SLICE_AREA, SLAREA_BYTES, W_AREA);
    }
    /* v0.65: banks B..D -- the project's own bank list (a NEW project's, the legacy list's: none,
     * every bank empty), its pages written into the image before the header that checks them */
    bl_restore(kind == 3 || (kind == 1 && src == slot && slot >= 0 && bl_read(slot) == 0));
    u32 hi = dir_extent_end(dir);
    if (hi < smp_hi)
        hi = smp_hi;
    if (!smp_bank_blocked) {
        if (smp_pl_banks_write() != 0)
            return -1;
        if (hi < TABLE_AREA)
            hi = TABLE_AREA;
    }
    if (smp_pl_dir_commit(hi) != 0)
        return -1;
    /* a NEW project's empty pool is its own at once (the owner's decision 1): a LOAD of it
     * later gives it back, not the legacy pool */
    if (kind == 2 && slot >= 0) {
        empty_dir(W_DIR);
        for (int k = 0; k < 128; k++)
            W_SUMS[k] = 0;
        list_write(slot, 0);
        bl_snapshot();                          /* v0.65: its banks, empty */
        bl_write(slot);
    }
    smp_pl_owner = slot;
    sb_pend = 0;
    sb_pslot = -1;
    sb_dirsum = csum(dir, DIR_BYTES);
    sb_store();
    smp_pl_src = src;
    smp_pl_switches++;
    dirty = 0;
    res_rev++;
    smp_load();
    return 0;
}

/* the owner's list := the pool as it is (the owner's decision 2: at once) */
static int write_owner(void)
{
    if (smp_pl_owner >= 0 && smp_pl_owner == mk2_look) {
        dirty = 1;                              /* the poll writes it once that is known */
        return -1;
    }
    if (smp_pl_owner >= 0 && mk2_ro(smp_pl_owner)) {    /* (2026-12-26) a project opened read-only: its lists stay as they */
        dirty = 0;                              /* are; SAVE AS makes the pool the new slot's (smp_pl_poll) */
        return 0;
    }
    if (smp_pl_owner >= 0) {
        int fl = snapshot();
        if (fl < 0 || list_write(smp_pl_owner, fl) != 0)
            return -1;
        bl_snapshot();                          /* v0.65: and its banks B..D */
        if (bl_write(smp_pl_owner) != 0)
            return -1;
    }
    sb_dirsum = smp_dir_ok && smp_hi ? csum(smp_pl_dirp(), DIR_BYTES) : 0;
    sb_store();
    dirty = 0;
    return 0;
}

/* from link.c when it has written the image's directory (an edit, a recording kept) */
volatile u32 smp_pl_edits __attribute__((section(".data"))) = 0;        /* each of them (csrc/recall/host.c) */

void smp_pl_changed(void)
{
    smp_pl_edits++;
    if (smp_pl_on)
        dirty = 1;
}

/* -- power-on ------------------------------------------------------------------------------- */

/* link.c's smp_boot, once the library is read and before the pool loads. -> 1 if it has
 * started the load itself (a switch), 0: smp_boot loads the image as it is */
int smp_pl_boot(void)
{
    smp_pl_on = 0;
    smp_pl_state = 0;
    res_n = 0;
    res_rev++;
    expect_clear();
    for (int p = 0; p < PL_N; p++) {
        LINFO[p].valid = 0;
        LINFO[p].seq = 0;
    }
    for (int p = 0; p < 128; p++) {             /* v0.65 */
        bl_valid[p] = 0;
        bl_seq[p] = 0;
        BLVALID[p] = 0;
    }
    if (!BLK_READY || BLK_SECTORS < PL_END)
        return 0;                               /* no room for the lists: one pool, as before */
    extern int dm_run(void);                    /* v0.69.2: the +Drive moves first (dmove.c): until every one is */
    if (!dm_run())                              /* done the bank lists are not read or written: one pool, as with */
        return 0;                               /* no room (the next power-on goes on) */
    smp_pl_read_image();                        /* the image's directory and meta, as they are */
    u8 *dir = smp_pl_dirp();
    u32 imgsum = smp_dir_ok ? csum(dir, DIR_BYTES) : 0;
    int act = active();
    int r = sb_load();
    if (r < 0)
        return 0;                               /* the device refused: one pool */
    if (r == 0) {
        /* first power-on with this feature: today's pool is the legacy list, every project
         * shares it until its pool changes (decision 3). Nothing else is written. */
        smp_pl_gen = 1;
        sb_cur = -1;
        sb_seq = 0;
        int fl = snapshot();
        if (fl < 0 || list_write(PL_LEGACY, fl) != 0)
            return 0;
        smp_pl_owner = act;
        sb_pend = 0;
        sb_pslot = -1;
        sb_dirsum = imgsum;
        sb_tdirsum = 0;
        if (sb_store() != 0)
            return 0;
        smp_pl_on = 1;
        smp_pl_boot_case = 1;
        mk2_opened(act, 1);
        seen_loads = seen_news = 0;
        return 0;
    }
    for (int p = 0; p < PL_N; p++)
        list_read(p);
    for (int p = 0; p < 128; p++)               /* v0.65: and the projects' bank lists */
        bl_read(p);
    smp_pl_on = 1;
    seen_loads = seen_news = 0;
    mk2_opened(act, 1);                         /* (2026-12-26) before anything below writes the owner's list */
    if (!LINFO[PL_LEGACY].valid) {              /* after a send from the computer: the new pool */
        int fl = snapshot();
        if (fl >= 0)
            list_write(PL_LEGACY, fl);
    }
    /* the image newer than its owner's list (a power cut between the two, or an older build
     * in between that changed the pool): the image is the newest pool there is, and its
     * owner's -- unless it is a switch's new pool, cut before the superblock said so */
    if (smp_dir_ok && imgsum != sb_dirsum && !(sb_pend && sb_tdirsum && imgsum == sb_tdirsum)) {
        smp_pl_boot_case = 6;
        write_owner();
    }
    if (smp_pj_loads || smp_pj_news) {          /* the OS loaded a project already: the poll's */
        smp_pl_boot_case = 2;
        return 0;
    }
    if (!smp_dir_ok) {                          /* the image's directory is unreadable: from the lists */
        smp_pl_boot_case = 5;
        int k = sb_pend && act == sb_pslot && sb_pend == 2 ? 2 : 1;
        return apply(k, act) == 0;
    }
    if (sb_pend) {                              /* a switch cut by power-off */
        int k = sb_pend, s = sb_pslot;
        if (act == s && (k == 1 || k == 2)) {
            smp_pl_boot_case = 3;
            return apply(k, s) == 0;
        }
        if (sb_tdirsum && imgsum == sb_tdirsum && sb_tdirsum != sb_dirsum) {
            /* the image holds the new pool, but the OS kept the old project: its pool back */
            smp_pl_boot_case = 4;
            return apply(1, act) == 0;
        }
        sb_pend = 0;
        sb_pslot = -1;
        sb_store();
    }
    if (act != smp_pl_owner) {
        if (act >= 0 && LINFO[act].valid) {
            smp_pl_boot_case = 7;
            return apply(1, act) == 0;
        }
        smp_pl_boot_case = 8;
        smp_pl_owner = act;
        sb_store();
        return 0;
    }
    if (smp_pl_boot_case != 6)
        smp_pl_boot_case = 9;
    return 0;
}

/* -- every UI pass ---------------------------------------------------------------------------- */

static int last_lstate D_ = 0, fill_due D_ = 0;

static int same(const u8 *a, const u8 *b, u32 n)
{
    for (u32 k = 0; k < n; k++)
        if (a[k] != b[k])
            return 0;
    return 1;
}

/* the list the pool is (the owner's own, or the legacy one it still shares), if it lacks a
 * sum the loader now knows for the same entry -> it, -1 none */
static int fill_list(void)
{
    u8 *dir = smp_pl_dirp();
    int p = -1;
    if (smp_pl_owner >= 0 && LINFO[smp_pl_owner].valid)
        p = smp_pl_owner;
    else if (LINFO[PL_LEGACY].valid && smp_dir_ok && same(dir, LDIR(PL_LEGACY), DIR_BYTES))
        p = PL_LEGACY;
    if (p < 0)
        return -1;
    for (int k = 0; k < POOL_SLOTS; k++) {
        u32 s = smp_pl_slot_sum(k);
        if (s && !LSUM(p)[k] && same(LDIR(p) + 8 + 16 * k, dir + 8 + 16 * k, 16))
            return p;
    }
    if (p == smp_pl_owner && p < 128)           /* v0.65: a bank slot's sum its list lacks */
        for (int g = POOL_SLOTS; g < SMP_ALL; g++)
            if (smp_pl_slot_sum(g) && !EXPECT_B[g - POOL_SLOTS])
                return p;
    return -1;
}

static void quiesce(void)
{
    sw_rec = rec_running();
    sw_blank2 = 0;
    smp_pl_quiesce();                           /* the recorder stopped, the loader's work dropped, K_BLANK */
}

/* (2026-12-18, csrc/recall) the pool is the live project's: no switch running or due */
int smp_pl_settled(void)
{
    return !smp_pl_on || (smp_pl_state == 0 && smp_pj_loads == seen_loads && smp_pj_news == seen_news);
}

/* (csrc/recall/set.c, the UI pass) the switch to a recalled project's list (N bytes, NF folder names) -> 1 under way, 0: the
 * lists are off */
int smp_pl_recall(const u8 *list, u32 n, const u8 *folders, u32 nf)
{
    if (!smp_pl_on)
        return 0;
    rl_list = list;
    rl_n = n;
    rl_folders = folders;
    rl_nf = nf;
    seen_loads = smp_pj_loads;
    seen_news = smp_pj_news;
    if (smp_pl_state != 1 && smp_pl_state != 2)
        quiesce();
    sw_kind = 3;
    sw_slot = -1;
    sw_since = smp_periods;
    smp_pl_events++;
    sb_pend = 3;                                /* (a power cut in between: power-on drops the switch) */
    sb_pslot = -1;
    sb_tdirsum = 0;
    sb_store();
    smp_pl_state = 2;
    return 1;
}

static void rr_poll(void);                      /* link 8's REREAD and PUT (below) */

void smp_pl_poll(void)
{
    extern volatile u32 trc_hold;
    if (!smp_pl_on || trc_hold)                 /* (trc_hold: a recall, its list comes first: csrc/recall/set.c) */
        return;
    rr_poll();
    u32 L = smp_pj_loads, N = smp_pj_news, B = smp_pj_begins, E = smp_pj_ends;
    if (L != seen_loads || N != seen_news) {
        seen_loads = L;
        seen_news = N;
        int kind = smp_pj_last == 2 ? 2 : 1;
        int s = kind == 2 ? smp_pj_newslot : smp_pj_slot;
        if (s < -1 || s > 127)
            s = -1;
        mk2_opened(s, kind == 2 ? 2 : 0);       /* (2026-12-26) a dn2mk2 project: read-only, the window */
        if (smp_pl_state != 1 && smp_pl_state != 2)
            quiesce();
        sw_kind = kind;
        sw_slot = s;
        sw_since = smp_periods;
        smp_pl_events++;
        sb_pend = kind;                         /* remembered before anything moves */
        sb_pslot = s;
        sb_tdirsum = 0;
        sb_store();
        smp_pl_state = 2;
    } else if (B != E && smp_pl_state == 0) {
        quiesce();                              /* a LOAD has begun: silence first */
        smp_pl_state = 1;
        end_at = 0;
    }
    if (smp_pl_state == 1) {
        if (B != E) {
            end_at = 0;
            return;
        }
        if (!end_at)
            end_at = smp_periods | 1u;
        /* half a second for a NEW that may follow. v0.40 review: signed, as rec.c/slice.c: with
         * smp_periods even, end_at (| 1) is one ahead and the unsigned difference 0xffffffff */
        if ((int)(smp_periods - end_at) < 750)
            return;
        if (!smp_pl_idle(0))
            return;
        smp_pl_state = 0;                       /* it failed: the pool as it was */
        smp_load();
        return;
    }
    if (smp_pl_state == 2) {
        if (B != E)
            return;
        /* a recording stopped by the switch: its slot blanked again once the DSP has let go */
        if (sw_rec && !sw_blank2 && !rec_running() && (smp_lstate == 0 || smp_lstate == 4)) {
            sw_blank2 = 1;
            smp_pl_quiesce();
        }
        int force = smp_periods - sw_since > 9000u;   /* six seconds: whatever still runs is cut */
        if (!smp_pl_idle(force))
            return;
        if (dirty)                              /* the old project's last changes, into its list */
            write_owner();
        smp_pl_state = 0;
        apply(sw_kind, sw_slot);
        return;
    }
    /* no event: the slot byte moved anyway (SAVE AS, DELETE of the active slot, a project
     * received as SysEx, FORMAT): the pool stays, and is the new slot's */
    int act = active();
    if (act != smp_pl_owner && B == E) {
        smp_pl_owner = act;
        dirty = 1;
        res_rev++;
    }
    if (smp_pl_bad_any() && (smp_lstate == 0 || smp_lstate == 4)) {
        smp_pl_bad_fix();                       /* slots whose frames no longer match: emptied */
        return;
    }
    if (dirty && smp_pl_list_ok()) {
        write_owner();
        return;
    }
    /* a load has finished: the sums it read, into the list the pool came from, where that
     * list did not know them yet (a list written before its slot's frames went through the
     * loader: the legacy list at the migration, a LOAD TO PROJECT's slot) */
    if (smp_lstate == 4 && last_lstate != 4)
        fill_due = 1;
    last_lstate = smp_lstate;
    if (fill_due && smp_pl_list_ok() && smp_lstate == 4) {
        fill_due = 0;
        int p = fill_list();
        if (p == smp_pl_owner && p >= 0)
            write_owner();
        else if (p == PL_LEGACY) {
            int fl = snapshot();
            if (fl >= 0)
                list_write(PL_LEGACY, fl);
        }
    }
}

/* -- a send from the computer replaces every project's pool, as before -------------------- */

void smp_pl_reset(void)                         /* BEGIN or FORGET: every list is void */
{
    if (!smp_pl_on)
        return;
    smp_pl_gen++;
    for (int p = 0; p < PL_N; p++)
        LINFO[p].valid = 0;
    for (int p = 0; p < 128; p++) {             /* v0.65: the bank lists, as void */
        bl_valid[p] = 0;
        BLVALID[p] = 0;
    }
    smp_pl_owner = active();
    sb_pend = 0;
    sb_pslot = -1;
    sb_dirsum = 0;
    sb_store();
    res_rev++;
    dirty = 0;
    expect_clear();
}

void smp_pl_after_send(void)                    /* END, FORGET: the new pool is the legacy list */
{
    if (!smp_pl_on)
        return;
    int fl = snapshot();
    if (fl >= 0)
        list_write(PL_LEGACY, fl);
    sb_dirsum = smp_dir_ok && smp_hi ? csum(smp_pl_dirp(), DIR_BYTES) : 0;
    sb_store();
}

/* -- link 8 (linkread.c, docs/design/sampling/sampler.md "Reading back (backup)"): a list described, read
 * again, and put back ---------------------------------------------------------------------
 *
 * POOL LIST answers from what this file already keeps (LINFO, the bank lists' copies): it
 * reads nothing. REREAD asks the UI pass to read a list again from the +Drive (list_read: the
 * staging W_* belongs to the UI task, never to the MIDI task the link runs in). PUT takes a
 * list exactly as READ gives it (its header sector, then sectors 1.. of the copy), streams
 * the parts into the list's OLDER copy as they arrive (one sector at a time, through pl_wr),
 * checks every part against the header it came with, and writes that header last, with this
 * +Drive's generation, the next sequence and the project put into: the power-cut rule of
 * list_write. A cut before the header leaves the newer copy in force (the older's parts no
 * longer match its old header). The UI pass then reads the list again (REREAD's way).
 * Refused: the lists off, the legacy list (the UI pass writes it itself), the project whose
 * pool the image's directory is (the owner: its list is written from the image), a switch
 * running. Checked again at END: the owner, the switch, the generation and the list's
 * sequence (nothing else wrote it meanwhile). */
#define PUT_RAM (PLR + 0xB0000u)                               /* past the staging (to + 0xAE200) */
#define PUT_H ((u32 *)PUT_RAM)                                 /* the header as it came */
#define PUT_S ((u8 *)(PUT_RAM + 0x200u))                       /* the sector being filled */
/* (linkread.c's READ buffer: PLR + 0xB0400, 512 bytes) */
_Static_assert(0xAE200u <= 0xB0000u && 0xB0000u + 0x600u <= 0xD2000u, "PUT's buffers lie between the staging and EXPECT");
#define PUT_IDLE 15000u                                        /* 10 s without a piece: dropped */

static int put_p D_ = -1, put_c D_ = 0, put_bad D_ = 0;
static u32 put_seq D_ = 0, put_gen D_ = 0, put_bytes D_ = 0, put_at D_ = 0, put_crc D_ = 0, put_want D_ = 0;
static u32 put_last D_ = 0, put_magic D_ = 0;
static u32 put_a[4] D_, put_b[4] D_;                           /* each part's running csum: sums, dir, meta, area */
static u8 put_e[16] D_;                                        /* the directory entry coming in */
static volatile u8 rr_req[PL_N] D_;                            /* REREAD asked (the MIDI task sets, the UI pass clears) */
u32 smp_pl_puts D_ = 0;                                        /* lists put, for the gate */

static u32 crc32_step(u32 c, u8 x)
{
    c ^= x;
    for (int k = 0; k < 8; k++)
        c = c & 1u ? (c >> 1) ^ 0xEDB88320u : c >> 1;
    return c;
}

static u32 put_span(u32 fl) { return fl & F_AREA ? L_AREA + SLAREA_BYTES / 512u : fl & F_META ? L_AREA : L_META; }

int smp_pl_put_active(void)
{
    if (put_p >= 0 && smp_periods - put_last > PUT_IDLE)
        put_p = -1;                             /* the host went away: nothing names what was written */
    return put_p >= 0;
}

void smp_pl_reread(int p)
{
    if (p >= 0 && p < PL_N)
        rr_req[p] = 1;
}

static void rr_poll(void)                       /* from smp_pl_poll, the UI task */
{
    for (int p = 0; p < PL_N; p++)
        if (rr_req[p]) {
            rr_req[p] = 0;                      /* cleared first: a request made during the read stays */
            list_read(p);
        }
}

static void info_list(u8 *o, int p)             /* +2 flags, +3 copy, +4 sector, +8 sectors, +12 seq */
{
    const struct linfo *li = &LINFO[p];
    o[2] = li->flags;
    o[3] = li->copy;
    put_le32(o + 4, list_sector(p, li->copy));
    put_le32(o + 8, put_span(li->flags));
    put_le32(o + 12, li->seq);
}

/* POOL LIST P (0..127, 128 the legacy list, 255 the pool loaded now) into O (48 bytes) -> 0, 1 refused */
int smp_pl_info(int p, u8 *o)
{
    zero(o, 48);
    if (!(p >= 0 && p < PL_N) && p != 255)
        return 1;
    o[0] = (u8)p;
    u32 fl = smp_pl_on ? 1u : 0u;
    if (p == 255) {
        o[3] = 0xFF;
        put_le32(o + 4, 0x600001u);             /* the image's directory page */
        put_le32(o + 8, DIR_BYTES / 512u);
        fl |= 8u | (dirty ? 16u : 0u);
    } else if (smp_pl_on) {
        int own = LINFO[p].valid != 0;
        if (own)
            fl |= 2u;
        if (p == smp_pl_owner)
            fl |= 8u | (dirty ? 16u : 0u);
        if (own)
            info_list(o, p);
        else if (p < PL_LEGACY && LINFO[PL_LEGACY].valid) {
            fl |= 4u;                           /* it loads the legacy list */
            info_list(o, PL_LEGACY);
        }
        if (p < 128 && bl_valid[p]) {
            fl |= 32u;
            put_le32(o + 24, bl_sector(p, bl_copy[p]));
            put_le32(o + 28, BL_SPAN);
        }
    }
    if (put_p >= 0)
        fl |= 64u;
    o[1] = (u8)fl;
    put_le32(o + 16, smp_pl_gen);
    put_le32(o + 20, (u32)smp_pl_owner);
    put_le32(o + 32, 0x600000u);                /* the pool image: its header sector, the sectors in use */
    put_le32(o + 36, smp_hi ? 1u + (smp_hi + 511u) / 512u : 0u);
    put_le32(o + 40, SMP_POOL_DDR);
    put_le32(o + 44, DATA_OFFSET);
    return 0;
}

/* PUT BEGIN: project P, BYTES of the list (its header sector first), their CRC-32 -> 0, 1 refused, 4 busy */
int smp_pl_put_begin(int p, u32 bytes, u32 crc)
{
    if (!smp_pl_on || p < 0 || p >= PL_LEGACY || (bytes != 512u * L_META && bytes != 512u * L_AREA
        && bytes != 512u * (L_AREA + SLAREA_BYTES / 512u)))
        return 1;
    if (smp_pl_state != 0 || p == smp_pl_owner || smp_er_lock)
        return 4;
    put_p = p;
    put_c = LINFO[p].valid ? 1 - LINFO[p].copy : 0;
    put_seq = LINFO[p].seq + 1u;
    put_gen = smp_pl_gen;
    put_bytes = bytes;
    put_at = 0;
    put_crc = 0xFFFFFFFFu;
    put_want = crc;
    put_bad = 0;
    put_magic = 0;
    put_last = smp_periods;
    for (int k = 0; k < 4; k++) {
        put_a[k] = 1;
        put_b[k] = 0;
    }
    return 0;
}

static void put_entry_check(void)               /* a directory entry: inside the pool, or empty */
{
    u32 addr = le32(put_e), fr = le32(put_e + 4), w = FRAME_BYTES(put_e[12]);
    if (!addr || !fr)
        return;
    if (addr < SMP_POOL_DDR + DATA_OFFSET || addr - SMP_POOL_DDR >= POOL_BYTES || fr > POOL_BYTES / w
        || fr * w > POOL_BYTES - (addr - SMP_POOL_DDR))
        put_bad = 1;
}

/* PUT WRITE: N bytes at AT (in order) -> 0, 1 not in order / too much, 3 the +Drive refused, 4 busy */
int smp_pl_put_write(u32 at, const u8 *d, u32 n, u32 *next)
{
    *next = put_at;
    if (!smp_pl_put_active() || at != put_at || n > put_bytes - put_at)
        return 1;
    if (smp_pl_state != 0 || put_p == smp_pl_owner || smp_er_lock)
        return 4;
    u32 s = list_sector(put_p, put_c);
    for (u32 j = 0; j < n; j++) {
        u32 o = put_at + j;
        u8 x = d[j];
        put_crc = crc32_step(put_crc, x);
        if (o < 512u) {
            ((u8 *)PUT_H)[o] = x;
            continue;
        }
        int part = o < 1024u ? 0 : o < 512u * L_META ? 1 : o < 512u * L_AREA ? 2 : 3;
        put_a[part] += x;
        put_b[part] += put_a[part];
        if (o >= 1024u && o < 1028u)
            put_magic |= (u32)x << (8u * (o - 1024u));
        if (o >= 1032u && o < 1032u + 16u * POOL_SLOTS) {
            put_e[(o - 1032u) & 15u] = x;
            if (((o - 1032u) & 15u) == 15u)
                put_entry_check();
        }
        PUT_S[o & 511u] = x;
        if ((o & 511u) == 511u && pl_wr(s + o / 512u, 512u, PUT_S) != 0) {
            put_p = -1;
            return 3;
        }
    }
    put_at += n;
    put_last = smp_periods;
    *next = put_at;
    return 0;
}

static u32 put_sum(int k) { return put_b[k] << 16 ^ put_a[k]; }

/* PUT END -> 0 (the header written: the list is in force), 1 refused (incomplete, CRC, a part
 * that does not check, an entry outside the pool), 3 the +Drive refused, 4 busy or changed */
int smp_pl_put_end(u32 *seq, u32 *copy)
{
    if (!smp_pl_put_active())
        return 1;
    int p = put_p;
    put_p = -1;
    u32 *h = PUT_H, fl = h[5];
    if (put_at != put_bytes || ~put_crc != put_want || put_bad || put_magic != POOL_MAGIC
        || h[0] != L_MAGIC || h[1] != PL_VERSION || h[11] != h_check(h) || (fl & ~3u) || h[10] != META_ROOM
        || put_bytes != 512u * put_span(fl) || put_sum(0) != h[6] || put_sum(1) != h[7]
        || ((fl & F_META) && put_sum(2) != h[8]) || ((fl & F_AREA) && put_sum(3) != h[9]))
        return 1;
    if (smp_pl_state != 0 || p == smp_pl_owner || smp_er_lock || smp_pl_gen != put_gen
        || LINFO[p].seq + 1u != put_seq)
        return 4;
    h[2] = (u32)p;
    h[3] = put_seq;
    h[4] = put_gen;
    h[11] = h_check(h);
    LINFO[p].seq = put_seq;                     /* the next write goes past it, whatever comes of this one */
    if (pl_wr(list_sector(p, put_c), 512u, h) != 0)
        return 3;
    *seq = put_seq;
    *copy = (u32)put_c;
    smp_pl_puts++;
    rr_req[p] = 1;                              /* the UI pass takes it (LDIR, the reserved extents) */
    return 0;
}
