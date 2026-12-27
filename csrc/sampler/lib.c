/* v0.31: the +Drive's sample LIBRARY (docs/design/sampling/drive-library-plan.md, section 9): every sample
 * you keep, in folders, beside the pool (the samples a project holds, link.c). The pool is
 * what the DSP plays; the library is where samples wait until LOAD TO PROJECT copies one
 * into a pool slot.
 *
 * The region: sector LIB_SECTOR (3.5 GiB) to the device's end, above the pool's image
 * (0x600000 .. below 0x6C8001), far above the stock store (below 0x458000). Every read and
 * write is checked against it before the block driver is called (lib_rd, lib_wr).
 *
 *   LIB_SECTOR + 0          the superblock: 'DN2L', version, capacity, its own check
 *   + 1 .. + 256            the index: LIB_CAP entries of 64 bytes, 8 a sector
 *   + 257 .. + 260          LIB_FOLDERS names of 32 bytes (0 INCOMING, 1 RECORDED)
 *                           v0.40: byte 31 0 (a top-level folder, every folder written before
 *                           v0.40) or 0x80 | its parent's index (a folder inside a folder; its
 *                           name then at most 30 characters, byte 30 0). See folder_tree.
 *   + 261 ..                the frames: each sample one extent of whole sectors
 *
 * v0.43 (Wolljamin: "failed: command 30: refused", the 64 folders full): folders 64..127 live
 * below the library, between Direct Jump's settings and LIB_SECTOR (nothing else uses those
 * sectors: erase.c, pools.c), as the first 64 do: LIB_HI_AT a header ('DN2F', version, its
 * check), then four sectors of 16 records. A header that does not check (every library before
 * v0.43) is no folders there: the first folder made past 63 writes the records, then the
 * header. A record's tag (byte 31) names a parent 0..63 as 0x80 | parent (v0.40), 64..127 as
 * 0xC0 | (parent - 64) (an older build reads that as a top-level folder: nothing is lost).
 *
 * An entry: +0 its first sector (0: free), +4 frames, +8 rate (the pool's float ratio),
 * +12 format (the pool's), +13 folder, +14 flags, +16 a check of its frames (adler-32),
 * +20 its sectors, +24 its name (36), +60 a check of bytes 0..59. An entry whose check
 * fails is free: a sector half written leaves nothing. The frames are written first, the
 * entry last.
 *
 * Nothing here writes anything but its RAM (SMP_MIRROR + 0x100000, inside the mirror's
 * declared 5 MB and used by nothing else) and the region above. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#if !defined(SMP_MIRROR) || !defined(POOL_BYTES)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif

#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)          /* (sector, bytes, buf) -> 0 ok */
#define BLK_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)

#define POOL_STORE_END (0x600000u + 1u + POOL_BYTES / 512u)         /* link.c's image ends here */
#define LIB_SECTOR 0x700000u
#define LIB_SECTOR_C 0x700000u
#define LIB_MAGIC 0x444E324Cu                                       /* 'DN2L' */
#define LIB_VERSION 1u
/* v0.45 (spacem0nkey: "maxed out the amount despite having 18gb of memory left"): 16,384
 * entries. The first 2,048 stay where every build keeps them (LIB_INDEX); 2,048..16,383 are
 * the extension, LIB_X_AT: a header ('DN2X', version, capacity, its check) and then 1,792
 * sectors of entries, below the library between the per-project lists (pools.c, to
 * 0x6E02FF) and Direct Jump's settings (0x6FF000), sectors nothing else uses (pools.c,
 * erase.c). Like v0.43's folders past 64, it is made the first time an entry past 2,047 is
 * written: the entries first, the header last, so a power cut leaves the first 2,048 as they
 * were and none past them. The superblock is untouched (version 1, capacity 2,048): an older
 * build reads the library's first 2,048 entries as always and never sees the rest. */
#include "frame.h"                              /* bytes a frame of each format; STEREO */
#define LIB_CAP 16384
#define LIB_CAP_LO 2048                                             /* on the +Drive at LIB_INDEX */
#define LIB_ENTRY 64u
#define LIB_INDEX_SECTORS (LIB_CAP_LO * LIB_ENTRY / 512u)             /* 256 */
#define LIB_X_AT 0x6F0000u
#define LIB_X_IDX (LIB_X_AT + 1u)
#define LIB_X_SECTORS ((LIB_CAP - LIB_CAP_LO) * LIB_ENTRY / 512u)    /* 1,792 */
#define LIB_X_MAGIC 0x444E3258u                                     /* 'DN2X' */
_Static_assert(LIB_X_AT >= 0x6E0300u && LIB_X_IDX + LIB_X_SECTORS <= 0x6FF000u,
               "the extension: between the per-project lists and the settings sector");
/* 2026-12-25 (the User's 420 files stopped at the 129th folder): 224 folders. 128..223 in sectors of their own with a header of
 * their own, so what an older build reads (the header of 64..127, its 128) stays as it was. An older build takes an entry
 * whose folder byte is past 127 for a free one, its sectors free too: so an entry in a folder past 127 keeps 0 (INCOMING)
 * in byte 13 and its folder in byte 14 (zero until now): older builds list it in INCOMING (folder_at, folder_to) */
#define LIB_FOLDERS 224                                             /* (64 until v0.43, 128 until now; smp_page.c's SMP_LIB_FOLDERS) */
#define LIB_FOLDERS_OLD 128                                         /* those an older build knows */
#define LIB_FOLDERS_LO 64                                           /* in the library's headers */
#define LIB_FOLDER_BYTES 32u
#define LIB_FOLDER_SECTORS (LIB_FOLDERS_LO * LIB_FOLDER_BYTES / 512u)   /* 4 */
#define LIB_HI_AT 0x6FF800u                                         /* v0.43: folders 64..127's header */
#define LIB_HI_REC (LIB_HI_AT + 1u)                                 /*   and their four sectors */
#define LIB_HI_SECTORS ((LIB_FOLDERS_OLD - LIB_FOLDERS_LO) * LIB_FOLDER_BYTES / 512u)
#define LIB_H2_AT 0x6FF808u                                         /* 2026-12-25: folders 128..223's header, */
#define LIB_H2_SECTORS ((LIB_FOLDERS - LIB_FOLDERS_OLD) * LIB_FOLDER_BYTES / 512u)      /* their six sectors after it */
#define LIB_HI_MAGIC 0x444E3246u                                    /* 'DN2F' */
_Static_assert(LIB_HI_AT > 0x6FF000u && LIB_HI_REC + LIB_HI_SECTORS <= LIB_H2_AT && LIB_H2_AT + 1u + LIB_H2_SECTORS <= LIB_SECTOR_C, "between the settings sector and the library");
#define LIB_INDEX (LIB_SECTOR + 1u)
#define LIB_FOLDER_AT (LIB_INDEX + LIB_INDEX_SECTORS)
#define LIB_DATA (LIB_FOLDER_AT + LIB_FOLDER_SECTORS)
#define LIB_NAME 36u
/* v0.40: folders inside folders (takton's TRANCE STARTER PACK/KICKS/..: the import page sent
 * each path as one flat name, cut at 31). A top-level folder is depth 1; LIB_DEPTH deep at most */
#define LIB_DEPTH 6
#define FTAG(f) (FOLD[LIB_FOLDER_BYTES * (u32)(f) + LIB_FOLDER_BYTES - 1u])
#define FNAMED(f) (FOLD[LIB_FOLDER_BYTES * (u32)(f)] != 0)
_Static_assert(LIB_SECTOR >= POOL_STORE_END, "the library lies above the pool's image");

#define LIB_RAM (SMP_MIRROR + 0x100000u)
#define SB ((u32 *)LIB_RAM)                                         /* one sector */
#define IDX ((u8 *)(LIB_RAM + 0x200u))                              /* LIB_CAP_LO x 64 */
#define FOLD ((u8 *)(LIB_RAM + 0x200u + LIB_CAP_LO * LIB_ENTRY))    /* LIB_FOLDERS x 32 */
/* v0.45: entries 2,048..16,383 (896 KB), and the extents' scratch for lib_room (128 KB), in
 * the mirror's free part above the per-project pools' SSUM (link.c, to + 0x22CA14) */
#define IDXH ((u8 *)(SMP_MIRROR + 0x300000u))
#define EXT ((u32 *)(SMP_MIRROR + 0x3E8000u))
_Static_assert(0x300000u + (LIB_CAP - LIB_CAP_LO) * LIB_ENTRY <= 0x3E0000u
               && 0x3E8000u + LIB_CAP * 8u <= SMP_MIRROR_BYTES, "the extension's RAM inside the mirror");
#define LSTAGE ((u8 *)(LIB_RAM + 0x24000u))                         /* 64 KB */
#define LCHUNK 0x10000u
_Static_assert(0x200u + LIB_CAP_LO * LIB_ENTRY + LIB_FOLDERS * LIB_FOLDER_BYTES <= 0x24000u, "the index fits before the stage");
_Static_assert(0x100000u + 0x24000u + 0x10000u <= 0x500000u, "inside the mirror's 5 MB");

int smp_lib_state __attribute__((section(".data"))) = 0;   /* 0 not read, 1 none (no superblock), 2 ready, -1 the device refused */
u32 smp_lib_writes __attribute__((section(".data"))) = 0;  /* sectors written, for the gate */

u32 le32(const u8 *p);                          /* one copy in the chunk (room, 2026-12-05): sampler/link.c */
int smp_lib_lamp_of(int k);
void put_le32(u8 *p, u32 v);

static u32 adler(const u8 *p, u32 n, u32 s)
{
    u32 a = s & 0xFFFFu, b = s >> 16;
    for (u32 k = 0; k < n; k++) {
        a = (a + p[k]) % 65521u;
        b = (b + a) % 65521u;
    }
    return b << 16 | a;
}

/* 2026-11-25, Multitone's library ceiling (the Multitone repository's spec/data-rule.md 2; the User: "we own"):
 * the library places new samples only below CEIL = the device's sectors less 1 GiB, rounded down to 1 MiB, so the
 * device's top is free for the ranges Multitone's registry gives, from the end down. Computed from the device,
 * never a constant. Samples placed above it before stay there and stay readable; nothing new is written there. */
#define LIB_TOP_RESERVE 0x200000u                                   /* 1 GiB of sectors */
#define LIB_CEIL_ALIGN 0x800u                                       /* 1 MiB */

/* the first sector the library never takes for a new sample (LIB_DATA: nothing new placed, the device not up or too
 * small for a reserve) */
u32 smp_lib_ceil(void)
{
    if (!BLK_READY || BLK_SECTORS <= LIB_DATA + LIB_TOP_RESERVE + LIB_CEIL_ALIGN)
        return LIB_DATA;
    return (BLK_SECTORS - LIB_TOP_RESERVE) & ~(LIB_CEIL_ALIGN - 1u);
}

/* the region up to END (the device's end to read, the ceiling to write), or nothing */
static int lib_in_to(u32 sector, u32 bytes, u32 end)
{
    u32 n = bytes / 512u;
    if (BLK_READY && !(bytes & 511u) && bytes && BLK_SECTORS > LIB_DATA && sector >= LIB_HI_AT
        && sector + n <= LIB_H2_AT + 1u + LIB_H2_SECTORS)
        return 1;                               /* v0.43: folders 64..127; 2026-12-25: 128..223 */
    if (BLK_READY && !(bytes & 511u) && bytes && BLK_SECTORS > LIB_DATA && sector >= LIB_X_AT
        && sector + n <= LIB_X_IDX + LIB_X_SECTORS)
        return 1;                               /* v0.45: entries 2,048..16,383 */
    return BLK_READY && !(bytes & 511u) && bytes && sector >= LIB_SECTOR
           && BLK_SECTORS > LIB_DATA && end <= BLK_SECTORS && sector < end && n <= end - sector;
}

static int lib_in(u32 sector, u32 bytes)
{
    return lib_in_to(sector, bytes, BLK_SECTORS);
}

static int lib_rd(u32 sector, u32 bytes, void *buf)
{
    return lib_in(sector, bytes) ? BLK_READ(sector, bytes, buf) : -1;
}

extern int smp_er_lock;                         /* v0.39: ERASE MOD DATA (erase.c) */
static int lib_wr(u32 sector, u32 bytes, const void *buf)
{
    if (smp_er_lock || !lib_in_to(sector, bytes, smp_lib_ceil()))
        return -1;                              /* (2026-11-25: never at or above the ceiling) */
    smp_lib_writes += bytes / 512u;
    return BLK_WRITE(sector, bytes, buf);
}

#define E(k) ((u32)(k) < LIB_CAP_LO ? IDX + LIB_ENTRY * (u32)(k) : IDXH + LIB_ENTRY * ((u32)(k) - LIB_CAP_LO))

#define ONCE __attribute__((noinline))          /* one copy in the chunk, for its room (2026-12-25) */
static u32 entry_check(const u8 *e) { return adler(e, 60, 1u) ^ 0x4C494245u; }

/* which entries hold a sample, worked out once when the index is read or changes (the
 * browser asks thousands of times a frame: the check itself is far too slow for that) */
/* v0.92: in our RAM (the mirror, between the editor's frames, ending at 0x7D200, and LOAD TO PROJECT's
 * queue at 0x7E000), not 2 KB of zeros in the page renderer's image: used_all fills it whole before
 * smp_lib_state is 2, and nothing reads it before (smp_lib_used) */
#define used_bits ((u32 *)(SMP_MIRROR + 0x7D400u))
_Static_assert(0x7D400u + LIB_CAP / 8u <= 0x7E000u, "the library's used bits lie below LOAD TO PROJECT's queue");
#define fold_n ((u16 *)(SMP_MIRROR + 0x7DC00u))     /* samples in each folder (used_all fills it, as used_bits) */
_Static_assert(0x7DC00u + 2u * LIB_FOLDERS <= 0x7E000u, "after the used bits, below LOAD TO PROJECT's queue");
/* v0.40: each folder's parent as the browser takes it (-1: the top), and its depth (1: top) */
static u8 fold_par[LIB_FOLDERS] __attribute__((section(".data")));     /* (0xFF: the top) */
static u8 fold_dep[LIB_FOLDERS + 64] __attribute__((section(".data")));    /* (+ 64: .data as long as with 128 folders, the hot data after it in its cache sets) */
static int fpar(int f) { return fold_par[f] == 0xFFu ? -1 : fold_par[f]; }

/* the folder of entry E (byte 14: one past 127, while it has a name; else INCOMING, as an older build shows it) */
ONCE static u32 folder_at(const u8 *e)
{
    u32 f = e[13], h = e[14];
    return !f && h >= LIB_FOLDERS_OLD && h < LIB_FOLDERS && FNAMED(h) ? h : f;
}

static void folder_to(u8 *e, u32 f)
{
    e[13] = (u8)(f < LIB_FOLDERS_OLD ? f : 0u);
    e[14] = (u8)(f < LIB_FOLDERS_OLD ? 0u : f);
}

/* v0.40: the tree, worked out from the folder records whenever they or the index change.
 * Whatever the records hold (a parent dropped by an older build, a sector torn by a power
 * cut, a loop), the result is a tree LIB_DEPTH deep at most and every folder is in it: a
 * folder whose parent is not a named folder, or whose line of parents does not reach the
 * top within LIB_DEPTH, is taken as a top-level folder. Nothing is written: a record is only
 * read differently, so no sample is ever lost or hidden. */
/* a record's tag T -> the parent it names: 0x80 | p (v0.40; v0.43: to 127), 2026-12-25: 1.. = p - 127 (an older build: the top) */
static u32 fold_tag(u32 t) { return !t ? 0xFFu : t & 0x80u ? t & 0x7Fu : t + 127u; }

static void folder_tree(void)
{
    for (int f = 0; f < LIB_FOLDERS; f++)       /* a byte 31 (a tag) after 31 letters: no tag (a */
        if (FTAG(f) && FOLD[LIB_FOLDER_BYTES * (u32)f + LIB_FOLDER_BYTES - 2u])    /* torn record) */
            FTAG(f) = 0;                        /* so every name ends inside its record */
    for (int f = 0; f < LIB_FOLDERS; f++) {
        u32 t = FTAG(f), p = fold_tag(t);
        fold_par[f] = (u8)(p < LIB_FOLDERS && FNAMED(f) && p != (u32)f && FNAMED(p)
                           && !FOLD[LIB_FOLDER_BYTES * (u32)f + LIB_FOLDER_BYTES - 2u] ? p : 0xFFu);
    }
    for (int f = 0; f < LIB_FOLDERS; f++) {
        int p = fpar(f), d = 1;
        while (p >= 0 && d <= LIB_DEPTH) {
            p = fpar(p);
            d++;
        }
        if (p >= 0 || d > LIB_DEPTH)            /* a loop, or too deep: from here, the top */
            fold_par[f] = 0xFFu;
    }
    for (int f = 0; f < LIB_FOLDERS; f++) {
        int p = fpar(f), d = 1;
        while (p >= 0 && d <= LIB_DEPTH) {
            p = fpar(p);
            d++;
        }
        fold_dep[f] = (u8)d;
    }
}

/* 2.0 lamps (docs/design/dsp-load/plugins.md 3.2, csrc/sampler/lamps.c): an entry of format LIB_LAMP_FMT holds a lamp
 * file, not a sample. It is no sample to anything here or outside (smp_lib_used 0: the pages, LOAD TO PROJECT, the
 * Samples tab, LIST, backups), but its sectors are taken (lib_room) and it is listed in lamp_k for lamps.c. Its +4 is
 * its length in bytes (one byte a "frame"), its +8 the order LAMP ORDER sets (the rate of a sample). A build before
 * this one reads a lamp entry as a 16-bit sample in the LAMPS folder */
#define LIB_LAMP_FMT 0x4Cu
#define LIB_LAMPS_MAX 32
static short lamp_k[LIB_LAMPS_MAX] __attribute__((section(".data")));
static int lamp_n __attribute__((section(".data"))) = 0;

static int entry_ok(const u8 *e)
{
    return le32(e) >= LIB_DATA && le32(e + 60) == entry_check(e) && e[13] < LIB_FOLDERS_OLD;
}

static void used_set(int k)
{
    const u8 *e = E(k);
    u32 b = 1u << (k & 31);
    if (entry_ok(e) && e[12] != LIB_LAMP_FMT)
        used_bits[k >> 5] |= b;
    else
        used_bits[k >> 5] &= ~b;
}

u32 smp_lib_rev __attribute__((section(".data"))) = 0;   /* v0.33: bumped whenever the index may have changed */

static void used_all(void)
{
    smp_lib_rev++;
    for (int k = 0; k < LIB_CAP / 32; k++)
        used_bits[k] = 0;
    lamp_n = 0;
    for (int k = 0; k < LIB_CAP; k++) {
        used_set(k);
        if (lamp_n < LIB_LAMPS_MAX && E(k)[12] == LIB_LAMP_FMT && entry_ok(E(k)))
            lamp_k[lamp_n++] = (short)k;
    }
    for (int f = 0; f < LIB_FOLDERS; f++)
        fold_n[f] = 0;
    for (int k = 0; k < LIB_CAP; k++)
        if ((used_bits[k >> 5] >> (k & 31)) & 1u)
            fold_n[folder_at(E(k))]++;
    folder_tree();
}

int smp_lib_used(int k)                         /* entry K holds a sample */
{
    if (smp_lib_state != 2 || k < 0 || k >= LIB_CAP)
        return 0;
    return (used_bits[k >> 5] >> (k & 31)) & 1u;
}

/* v0.43: folders 64..127 (LIB_HI_AT): their header, read at boot; none there until it checks */
#ifdef WR_SEC_LIB_HI                                  /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC, 2026-12-12) */
static u32 *const hi_sec = (u32 *)WR_SEC_LIB_HI;
#else
static u32 hi_sec[128] __attribute__((section(".data"), aligned(16)));
#endif
int smp_lib_hi __attribute__((section(".data"))) = 0;        /* 1: the header checks (records read) */
static u32 hi_check(void) { return ~hi_sec[0] ^ hi_sec[1] ^ hi_sec[2] ^ 0x3CC35AA5u; }

/* the folders past 63: H 0 the records 64..127, H 1 128..223 (2026-12-25), each a header, then its sectors */
#define HI_AT(h) ((h) ? LIB_H2_AT : LIB_HI_AT)
#define HI_FROM(h) ((h) ? LIB_FOLDERS_OLD : LIB_FOLDERS_LO)
#define HI_SECS(h) ((h) ? LIB_H2_SECTORS : LIB_HI_SECTORS)
#define HI_TO(h) ((h) ? LIB_FOLDERS : LIB_FOLDERS_OLD)

ONCE static void hi_read(int h)
{
    u8 *hi = FOLD + HI_FROM(h) * LIB_FOLDER_BYTES;
    u32 n = 512u * HI_SECS(h);
    if (lib_rd(HI_AT(h), 512u, hi_sec) == 0 && hi_sec[0] == LIB_HI_MAGIC && hi_sec[1] == 1u
        && hi_sec[2] == (u32)HI_TO(h) && hi_sec[3] == hi_check() && lib_rd(HI_AT(h) + 1u, n, hi) == 0) {
        smp_lib_hi |= 1 << h;
        return;
    }
    smp_lib_hi &= ~(1 << h);                    /* none there (an older library) */
    for (u32 k = 0; k < n; k++)
        hi[k] = 0;
}

/* the records (all their sectors, as they are in RAM), then the header that makes them count */
ONCE static int hi_format(int h)
{
    if (lib_wr(HI_AT(h) + 1u, 512u * HI_SECS(h), FOLD + HI_FROM(h) * LIB_FOLDER_BYTES) != 0)
        return -1;
    for (int k = 0; k < 128; k++)
        hi_sec[k] = 0;
    hi_sec[0] = LIB_HI_MAGIC;
    hi_sec[1] = 1u;
    hi_sec[2] = (u32)HI_TO(h);
    hi_sec[3] = hi_check();
    if (lib_wr(HI_AT(h), 512u, hi_sec) != 0)
        return -1;
    smp_lib_hi |= 1 << h;
    return 0;
}

static u32 sb_check(void) { return ~SB[0] ^ SB[1] ^ SB[2] ^ 0x5AA5C33Cu; }

static int sb_write(void)
{
    for (int k = 0; k < 128; k++)
        SB[k] = 0;
    SB[0] = LIB_MAGIC;
    SB[1] = LIB_VERSION;
    SB[2] = LIB_CAP_LO;                         /* v0.45: the superblock's capacity stays 2,048 (the extension's header says 16,384) */
    SB[3] = sb_check();
    return lib_wr(LIB_SECTOR, 512u, SB);
}

/* v0.45: the extension (entries 2,048..16,383) -- its header, read at boot; none there until it checks */
#ifdef WR_SEC_LIB_X                                  /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC, 2026-12-12) */
static u32 *const x_sec = (u32 *)WR_SEC_LIB_X;
#else
static u32 x_sec[128] __attribute__((section(".data"), aligned(16)));
#endif
int smp_lib_x __attribute__((section(".data"))) = 0;         /* 1: the header checks (entries read) */
static u32 x_check(void) { return ~x_sec[0] ^ x_sec[1] ^ x_sec[2] ^ 0xA55AC33Cu; }

static void x_read(void)
{
    smp_lib_x = 0;
    for (u32 k = 0; k < (LIB_CAP - LIB_CAP_LO) * LIB_ENTRY; k++)
        IDXH[k] = 0;
    if (lib_rd(LIB_X_AT, 512u, x_sec) != 0 || x_sec[0] != LIB_X_MAGIC || x_sec[1] != 1u
        || x_sec[2] != LIB_CAP || x_sec[3] != x_check())
        return;                                 /* none there (a library before v0.45) */
    for (u32 s = 0; s < LIB_X_SECTORS; s += 64u)
        if (lib_rd(LIB_X_IDX + s, 64u * 512u, IDXH + 512u * s) != 0) {
            for (u32 k = 0; k < (LIB_CAP - LIB_CAP_LO) * LIB_ENTRY; k++)
                IDXH[k] = 0;
            return;
        }
    smp_lib_x = 1;
}

/* every extension sector as it is in RAM (all free but what is being written now), then the
 * header that makes them count */
static int x_format(void)
{
    for (u32 s = 0; s < LIB_X_SECTORS; s += 64u)
        if (lib_wr(LIB_X_IDX + s, 64u * 512u, IDXH + 512u * s) != 0)
            return -1;
    for (int k = 0; k < 128; k++)
        x_sec[k] = 0;
    x_sec[0] = LIB_X_MAGIC;
    x_sec[1] = 1u;
    x_sec[2] = LIB_CAP;
    x_sec[3] = x_check();
    if (lib_wr(LIB_X_AT, 512u, x_sec) != 0)
        return -1;
    smp_lib_x = 1;
    return 0;
}

static int index_sector_write(int k)            /* the index sector entry K is in */
{
    if ((u32)k < LIB_CAP_LO) {
        u32 s = (u32)k / (512u / LIB_ENTRY);
        return lib_wr(LIB_INDEX + s, 512u, IDX + 512u * s);
    }
    if (!smp_lib_x)                             /* v0.45: the first entry past 2,047 */
        return x_format();
    u32 s = ((u32)k - LIB_CAP_LO) / (512u / LIB_ENTRY);
    return lib_wr(LIB_X_IDX + s, 512u, IDXH + 512u * s);
}

/* power-on (link.c's smp_boot, once the device is up): the superblock, the index, the
 * folders. No superblock: nothing is written until the first send (lib_format). */
void smp_lib_boot(void)
{
    if (smp_lib_state != 0)
        return;
    if (lib_rd(LIB_SECTOR, 512u, SB) != 0) {
        smp_lib_state = -1;
        return;
    }
    if (SB[0] != LIB_MAGIC || SB[1] != LIB_VERSION || SB[2] != LIB_CAP_LO || SB[3] != sb_check()) {
        smp_lib_state = 1;
        return;
    }
    if (lib_rd(LIB_INDEX, LIB_INDEX_SECTORS * 512u, IDX) != 0
        || lib_rd(LIB_FOLDER_AT, LIB_FOLDER_SECTORS * 512u, FOLD) != 0) {
        smp_lib_state = -1;
        return;
    }
    hi_read(0);
    hi_read(1);
    x_read();
    used_all();
    smp_lib_state = 2;
}

/* folder F's record: NAME, at the top (PARENT -1: 31 characters at most, byte 31 0, as
 * every build before v0.40 wrote) or inside PARENT (30 at most, byte 31 its tag) */
static void folder_set_in(int f, const char *name, int parent)
{
    u8 *d = FOLD + LIB_FOLDER_BYTES * (u32)f;
    u32 k = 0, max = parent >= 0 ? LIB_FOLDER_BYTES - 2u : LIB_FOLDER_BYTES - 1u;
    for (; k < max && name[k]; k++)
        d[k] = (u8)name[k];
    for (; k < LIB_FOLDER_BYTES; k++)
        d[k] = 0;
    if (parent >= 0 && name[0])                 /* v0.43: a parent past 63, 0xC0 | (it - 64) */
        d[LIB_FOLDER_BYTES - 1] = (u8)(parent < LIB_FOLDERS_OLD ? 0x80u | (u32)parent : (u32)parent - 127u);
}

static void folder_set(int f, const char *name) { folder_set_in(f, name, -1); }

/* v0.40: one folder record's sector (16 records a sector): a change to a folder writes the
 * one sector it is in, never the other three (before: all four, 2 KB, at each change) */
static int folder_write(int f)
{
    u32 s = (u32)f / (512u / LIB_FOLDER_BYTES);
    if (f < LIB_FOLDERS_LO)
        return lib_wr(LIB_FOLDER_AT + s, 512u, FOLD + 512u * s);
    int h = f >= LIB_FOLDERS_OLD;
    if (!(smp_lib_hi >> h & 1))                 /* v0.43: the first folder past 63 (127): all of them, the header */
        return hi_format(h);
    return lib_wr(HI_AT(h) + 1u + (s - HI_FROM(h) / 16u), 512u, FOLD + 512u * s);
}

/* a fresh, empty library: the folders, the index zeroed, then the superblock last */
static int lib_format(void)
{
    if (smp_lib_state != 1)
        return smp_lib_state == 2 ? 0 : -1;
    for (u32 k = 0; k < LIB_CAP_LO * LIB_ENTRY; k++)
        IDX[k] = 0;
    for (u32 k = 0; k < (LIB_CAP - LIB_CAP_LO) * LIB_ENTRY; k++)
        IDXH[k] = 0;                            /* (the extension: made with its first entry) */
    for (u32 k = 0; k < LIB_FOLDERS * LIB_FOLDER_BYTES; k++)
        FOLD[k] = 0;
    folder_set(0, "INCOMING");
    folder_set(1, "RECORDED");
    for (int k = 0; k < 128; k++)
        x_sec[k] = 0;                           /* v0.45: an older library's extension, if any, no longer counts */
    smp_lib_x = 0;
    if (lib_wr(LIB_INDEX, LIB_INDEX_SECTORS * 512u, IDX) != 0
        || lib_wr(LIB_FOLDER_AT, LIB_FOLDER_SECTORS * 512u, FOLD) != 0 || hi_format(0) != 0 || hi_format(1) != 0
        || lib_wr(LIB_X_AT, 512u, x_sec) != 0 || sb_write() != 0)
        return -1;
    used_all();
    smp_lib_state = 2;
    return 0;
}

int smp_lib_count(void)
{
    int n = 0;
    for (int k = 0; k < LIB_CAP; k++)
        n += smp_lib_used(k);
    return n;
}

ONCE static u8 *entry_of(int k) { return smp_lib_used(k) ? E(k) : 0; }
ONCE static u32 entry_word(int k, u32 at)      /* entry K's word at AT, 0: no sample there */
{
    const u8 *e = entry_of(k);
    return e ? le32(e + at) : 0;
}

const char *smp_lib_folder_name(int f)
{
    if (smp_lib_state != 2 || f < 0 || f >= LIB_FOLDERS)
        return "";
    return (const char *)(FOLD + LIB_FOLDER_BYTES * (u32)f);
}

int smp_lib_folder_of(int k) { return smp_lib_used(k) ? (int)folder_at(E(k)) : -1; }
const char *smp_lib_name(int k) { return smp_lib_used(k) ? (const char *)(E(k) + 24) : ""; }
u32 smp_lib_frames(int k) { return entry_word(k, 4u); }

/* the first free sector run of SECTORS from LIB_DATA among the entries' extents -> its
 * first sector, 0: none. v0.45: the extents sorted by their start (a shell sort in the
 * mirror's scratch), then one pass: 16,384 entries in a few hundred thousand steps (v0.31..
 * v0.44 moved a candidate past overlapping extents pass after pass: up to n^2, too slow at
 * 16,384) */
static u32 lib_room(u32 sectors)
{
    u32 n = 0;
    for (int k = 0; k < LIB_CAP; k++)
        if (smp_lib_used(k)) {
            EXT[2 * n] = le32(E(k));
            EXT[2 * n + 1] = le32(E(k)) + le32(E(k) + 20);
            n++;
        }
    for (int i = 0; i < lamp_n; i++) {          /* 2.0: the lamps' sectors are taken too */
        EXT[2 * n] = le32(E(lamp_k[i]));
        EXT[2 * n + 1] = le32(E(lamp_k[i])) + le32(E(lamp_k[i]) + 20);
        n++;
    }
    for (u32 gap = n / 2; gap > 0; gap = gap == 2 ? 1 : gap * 5 / 11) {
        for (u32 i = gap; i < n; i++) {
            u32 a = EXT[2 * i], z = EXT[2 * i + 1], j = i;
            while (j >= gap && EXT[2 * (j - gap)] > a) {
                EXT[2 * j] = EXT[2 * (j - gap)];
                EXT[2 * j + 1] = EXT[2 * (j - gap) + 1];
                j -= gap;
            }
            EXT[2 * j] = a;
            EXT[2 * j + 1] = z;
        }
    }
    u32 cand = LIB_DATA;
    for (u32 i = 0; i < n; i++) {
        if (EXT[2 * i] >= cand + sectors)
            break;                              /* the run before this extent is free */
        if (EXT[2 * i + 1] > cand)
            cand = EXT[2 * i + 1];
    }
    u32 top = smp_lib_ceil();                   /* 2026-11-25: new samples below the ceiling only */
    return cand < top && sectors <= top - cand ? cand : 0;
}

/* -- a send from the computer: BEGIN, WRITE in order, END ------------------------------- */
static int w_idx __attribute__((section(".data"))) = -1;
static u32 w_start __attribute__((section(".data"))) = 0;
static u32 w_bytes __attribute__((section(".data"))) = 0;   /* the frames' bytes */
static u32 w_at __attribute__((section(".data"))) = 0;      /* how many came, in order */
static u32 w_sum __attribute__((section(".data"))) = 1;
static u32 w_block __attribute__((section(".data"))) = 0xFFFFFFFFu;
static u8 w_entry[64] __attribute__((section(".data")));
static u32 w_raw __attribute__((section(".data"))) = 0;   /* 1: its frames come by USB TRANSFER */
static int w_own __attribute__((section(".data"))) = 0;      /* v0.46: 0 a send from the computer, 1 a recording (link.c) */
/* 2026-12-10: the sample's identity (the Multitone standard, ident.c), computed as its frames pass: int16 only */
#include "../mtdata/services.h"                   /* (through Multitone's services: svstub.c; none: no identity) */
static struct mt_l3 w_l3 __attribute__((section(".data")));
static u32 w_id_on __attribute__((section(".data"))) = 0, w_id_carry __attribute__((section(".data"))) = 0;
extern void smp_id_lib_put(int k, u32 hash);

/* v0.46: the send's three steps as functions, so a recording (link.c's rs_poll) goes into the
 * library by the very path a send takes: BEGIN finds the entry and its room, PUT writes the
 * frames in order into free sectors (nothing names them yet), END writes the entry last, one
 * sector: a power cut anywhere leaves the library without the sample or with all of it */
static int w_flush(void);
static int w_begin(u32 frames, u32 fmt, u32 folder, u32 rate, const u8 *name, u32 nlen, int own)
{
    if (w_idx >= 0 && w_own != own)
        return 4;                               /* the other one is writing */
#if STEREO
    if (fmt > FMT_ST && fmt != LIB_LAMP_FMT)
        return 1;                               /* no format of ours */
#endif
    if (lib_format() != 0)
        return 1;
    u32 per = fmt == LIB_LAMP_FMT ? 1u : FRAME_BYTES(fmt);     /* 2.0: a lamp's "frames" are its bytes */
    u32 bytes = frames * per;
    int k = 0;
    while (k < LIB_CAP && (smp_lib_used(k) || (E(k)[12] == LIB_LAMP_FMT && entry_ok(E(k)))))
        k++;
    u32 sectors = (bytes + 511u) / 512u;
    u32 at = frames && bytes / per == frames && k < LIB_CAP && folder < LIB_FOLDERS
             && (fmt != LIB_LAMP_FMT || lamp_n < LIB_LAMPS_MAX) ? lib_room(sectors) : 0;
    if (!at)
        return 2;                               /* no room, or nothing to keep */
    for (u32 b = 0; b < 64; b++)
        w_entry[b] = 0;
    put_le32(w_entry, at);
    put_le32(w_entry + 4, frames);
    put_le32(w_entry + 8, rate);
    w_entry[12] = (u8)fmt;
    folder_to(w_entry, folder);
    put_le32(w_entry + 20, sectors);
    for (u32 c = 0; c < LIB_NAME - 1 && c < nlen && name[c]; c++)
        w_entry[24 + c] = name[c];
    w_idx = k;
    w_own = own;
    w_start = at;
    w_bytes = bytes;
    w_at = 0;
    w_sum = 1;
    w_block = 0xFFFFFFFFu;
#if STEREO                                       /* int16 of one side or two: the standard hashes L R L R, as it comes */
    w_id_on = (fmt == 1u || IS_ST(fmt)) && !mt_sid_begin(&w_l3, IS_ST(fmt) ? 2u : 1u, bytes, 0, 0, MT_SID_LOOP_NONE);
#else
    w_id_on = fmt == 1u && !mt_sid_begin(&w_l3, 1u, bytes, 0, 0, MT_SID_LOOP_NONE);
#endif
    w_id_carry = 0;
    w_raw = 0;
    return 0;
}

static int w_put(const u8 *p, u32 m)            /* -> 0, 1 not in order or too much, 3 the +Drive refused */
{
    if (w_idx < 0 || m > w_bytes - w_at)
        return 1;
    for (u32 j = 0; j < m; j++) {
        u32 a = w_at, b = a & ~(LCHUNK - 1u);
        if (b != w_block) {
            if (w_flush() != 0) {
                w_idx = -1;
                return 3;
            }
            w_block = b;
            for (u32 z = 0; z < LCHUNK; z++)
                LSTAGE[z] = 0;
        }
        LSTAGE[a - b] = p[j];
        w_at = a + 1;
    }
    w_sum = adler(p, m, w_sum);
    if (w_id_on)
        mt_sid_feed_le(&w_l3, p, m, &w_id_carry);
    return 0;
}

/* (2.0.1) six small cold routines in the hot text's padding (cpage.HOT, entries lib_ga..lib_ge after five pinned hot
 * entries), so .text keeps 2.0.0's end below .rodata's window with the lamp replace (lamps.c smp_lamp_replace) in it:
 * every hot routine, .rodata and .data stay where 2.0.0 put them (their cache sets). LIB_GB holds two routines, the
 * others one; a routine here that grows past its padding fails the link (the next pin's ASSERT) */
#define LIB_GA __attribute__((section(".text.lib_ga")))
#define LIB_GB __attribute__((section(".text.lib_gb")))
#define LIB_GC __attribute__((section(".text.lib_gc")))
#define LIB_GD __attribute__((section(".text.lib_gd")))
#define LIB_GE __attribute__((section(".text.lib_ge")))
extern void smp_lamp_replace(int k, u8 *f);   /* (2.0.1, lamps.c) the older lamps of K's id deleted */
static int w_end(void)                          /* -> 0 (the entry written), 1, 3 */
{
    if (w_idx < 0 || w_at != w_bytes || w_flush() != 0) {
        w_idx = -1;
        return 1;
    }
    put_le32(w_entry + 16, w_sum);
    put_le32(w_entry + 60, entry_check(w_entry));
    for (u32 b = 0; b < 64; b++)
        E(w_idx)[b] = w_entry[b];
    int r = 0;
    if (index_sector_write(w_idx) != 0) {
        r = 3;
        for (u32 b = 0; b < 64; b++)
            E(w_idx)[b] = 0;
    }
    used_all();
    if (!r && w_id_on)
        smp_id_lib_put(w_idx, mt_sid_end(&w_l3));   /* 2026-12-10: its identity, after the entry (ident.c) */
    w_id_on = 0;
    if (!r && w_entry[12] == LIB_LAMP_FMT)
        smp_lamp_replace(w_idx, LSTAGE);        /* (2.0.1) a lamp: the older ones of its id deleted (LSTAGE: free) */
    return r;
}

/* 2026-12-25, USB TRANSFER (usbfs/usbxfer.c): a send's frames as raw blocks, from its task. The send BEGIN opened and nothing
 * written yet (not a lamp's: its END reads LSTAGE) -> 1, its bytes */
int smp_lib_raw_open(u32 *bytes)
{
    if (w_idx < 0 || w_own != 0 || w_at != 0 || w_block != 0xFFFFFFFFu || w_entry[12] == LIB_LAMP_FMT)
        return 0;
    *bytes = w_bytes;
    w_raw = 1;
    w_id_on = 0;                                /* no identity from here (ident.c) */
    return 1;
}

/* a raw send dropped (STOP, unplug, the mode left): its BEGIN is no longer open, or USB MODE would find the library busy for good
 * (the DN2, 2026-12-25). A block being written ends in its free sectors; until then xf_busy refuses a new BEGIN */
void smp_lib_raw_drop(void)
{
    if (w_raw && w_own == 0)
        w_idx = -1;
    w_raw = 0;
}

/* the N bytes at AT, in order, BUF filled with zeros to the sector -> 0 written */
int smp_lib_raw_put(u32 at, u32 n, u8 *buf)
{
    if (w_idx < 0 || !w_raw || at != w_at || (at & 511u) || !n || n > w_bytes - at)
        return 1;
    if (lib_wr(w_start + at / 512u, (n + 511u) & ~511u, buf) != 0)
        return 3;
    w_at = at + n;
    return 0;
}

static int w_flush(void)
{
    if (w_block == 0xFFFFFFFFu)
        return 0;
    u32 n = w_at - w_block;
    n = (n + 511u) & ~511u;
    int r = n ? lib_wr(w_start + w_block / 512u, n, LSTAGE) : 0;
    w_block = 0xFFFFFFFFu;
    return r;
}

ONCE static int folder_store(int f, const char *name, int parent)      /* folder F's record, its sector, the tree */
{
    folder_set_in(f, name, parent);
    int r = folder_write(f);
    folder_tree();
    if (r == 0)
        smp_lib_rev++;
    return r;
}

/* v0.40: the folder NAME inside PARENT (-1: the top), made if MAKE and new -> its index, or -1.
 * A top-level name compares as before (31 characters); one inside a folder is cut to 30. A
 * new folder goes into the first empty record; any folder whose record still names that
 * record as its parent (left by an older build's DELETE: shown at the top) is written as a
 * top-level folder first, so it never turns up inside the new one. Each write is the one
 * sector a record is in: a power cut leaves the folder made or not, never half. */
static int folder_find_in(int parent, const u8 *name, int make)
{
    int empty = -1;
    u32 max = parent >= 0 ? LIB_FOLDER_BYTES - 2u : LIB_FOLDER_BYTES - 1u;
    if (parent >= LIB_FOLDERS || (parent >= 0 && !FNAMED(parent)))
        return -1;
    for (int f = 0; f < LIB_FOLDERS; f++) {
        const u8 *d = FOLD + LIB_FOLDER_BYTES * (u32)f;
        if (!d[0]) {
            if (empty < 0)
                empty = f;
            continue;
        }
        if (fpar(f) != parent)
            continue;
        u32 k = 0;                              /* (a record's name ends by its byte 31: folder_tree) */
        while (k < max && d[k] && d[k] == name[k])
            k++;
        if (!d[k] && (k == max || !name[k]))    /* (NAME past MAX: cut there, as it is made) */
            return f;
    }
    if (!make || empty < 0 || !name[0] || (parent >= 0 && fold_dep[parent] >= LIB_DEPTH))
        return -1;
    for (int g = 0; g < LIB_FOLDERS; g++)
        if (g != empty && FNAMED(g) && fold_tag(FTAG(g)) == (u32)empty) {
            FTAG(g) = 0;
            if (folder_write(g) != 0)
                return -1;
        }
    return folder_store(empty, (const char *)name, parent) != 0 ? -1 : empty;
}

/* v0.40: link 17's name is a path, "TRANCE STARTER PACK/KICKS/808": each level found or
 * made inside the one before ('/' between levels; empty levels skipped). Past LIB_DEPTH the
 * rest of the path is not made: the deepest folder is the answer (its samples go there).
 * A name with no '/' is the top-level folder it always was. -> the last level's index, -1 */
static int folder_path(const u8 *path, u32 n, int *capped)
{
    int at = -1;
    u32 k = 0;
    *capped = 0;
    while (k < n && path[k]) {
        u8 part[LIB_FOLDER_BYTES];
        u32 j = 0;
        while (k < n && path[k] && path[k] != '/') {
            if (j < LIB_FOLDER_BYTES - 1u)
                part[j++] = path[k];
            k++;
        }
        int sep = k < n && path[k] == '/';
        while (sep && j > 0 && part[j - 1] == ' ')  /* "PACK / KICKS": "PACK", then "KICKS" (a */
            j--;                                /* name with no '/' is kept as it came) */
        for (u32 z = j; z < LIB_FOLDER_BYTES; z++)
            part[z] = 0;
        if (sep) {
            k++;
            while (k < n && path[k] == ' ')
                k++;
        }
        if (!j)
            continue;
        if (at >= 0 && fold_dep[at] >= LIB_DEPTH) {
            *capped = 1;
            break;
        }
        int f = folder_find_in(at, part, 1);
        if (f < 0)
            return -1;
        at = f;
    }
    return at;
}

/* the SysEx commands 16..23 (link.c's smp_rx: RQ, its N bytes; the reply's data from RP + R)
 * -> the reply's length; *ST its status (0 ok) */

/* 102 PAGE (2026-12-25, the User: faster lists): the samples (OP 0) or folders (OP 1) from entry FROM on, the empty ones left
 * out, whole names, as many as the longest reply holds:
 *   u8 op, u16 next (where the next page starts, 0xFFFF: no more), u16 count (all the samples), then
 *   op 0: u16 k, u32 frames, u8 folder, u8 format, u8 letters, the name     op 1: u8 folder, u8 parent (0xFF: the top),
 *   u8 letters, the name.   All little-endian. A library not read yet: no entry, count 0, as LIST */
#define LINK_RP 1992u                           /* link.c RP_MAX: its reply buffer */
static u32 lib_page(u32 op, u32 from, u8 *rp, u32 r)
{
    u32 head = r, cap = op ? LIB_FOLDERS : LIB_CAP, most = op ? 3u + LIB_FOLDER_BYTES : 9u + LIB_NAME, k = from;
    u32 all = smp_lib_state == 2 ? (u32)smp_lib_count() : 0u;
    r += 5u;
    for (; smp_lib_state == 2 && k < cap && r + most <= LINK_RP; k++) {
        const u8 *name = op ? FOLD + LIB_FOLDER_BYTES * k : E(k) + 24;
        u32 max = op ? LIB_FOLDER_BYTES : LIB_NAME, len = 0;
        if (op ? !*name : !smp_lib_used((int)k))
            continue;
        rp[r++] = (u8)k;
        if (op) {
            rp[r++] = fold_par[k];
        } else {
            rp[r++] = (u8)(k >> 8);
            put_le32(rp + r, le32(E(k) + 4)); r += 4u;
            rp[r++] = (u8)folder_at(E(k));
            rp[r++] = E(k)[12];
        }
        for (; len < max && name[len]; len++)
            rp[r + 1u + len] = name[len];
        rp[r] = (u8)len;
        r += 1u + len;
    }
    if (smp_lib_state != 2 || k >= cap)
        k = 0xFFFFu;
    rp[head] = (u8)op;
    rp[head + 1u] = (u8)k; rp[head + 2u] = (u8)(k >> 8);
    rp[head + 3u] = (u8)all; rp[head + 4u] = (u8)(all >> 8);
    return r;
}

u32 smp_lib_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    extern int xf_busy(void);                   /* 2026-12-25: raw blocks coming in: only what reads the index */
    if (xf_busy() && cmd != 16 && cmd != 17 && cmd != 21 && cmd != 31 && cmd != 81 && cmd != 82) {
        *st = 4;
        return r;
    }
    if (smp_lib_state == 0)
        smp_lib_boot();
    if (cmd == 16) {                            /* INFO */
        put_le32(rp + r, (u32)smp_lib_state); r += 4;
        put_le32(rp + r, LIB_CAP); r += 4;
        put_le32(rp + r, smp_lib_state == 2 ? (u32)smp_lib_count() : 0); r += 4;
        put_le32(rp + r, smp_lib_ceil()); r += 4;  /* 2026-11-25: the library's end, the ceiling (was the device's end) */
        put_le32(rp + r, LIB_DATA); r += 4;
        put_le32(rp + r, LIB_FOLDERS); r += 4;     /* v0.43: the folders it holds (64 before) */
        return r;
    }
    if (cmd == 17) {                            /* FOLDER name -> its index (made if new); */
        int capped;                             /* v0.40: a path, each level inside the last */
        int f = lib_format() == 0 && n > 3 ? folder_path(rq + 3, n - 3 > 200u ? 200u : n - 3, &capped) : -1;
        if (f < 0)
            *st = 1;
        rp[r++] = (u8)(f < 0 ? 0xFF : f);
        return r;
    }
    if (cmd == 30) {                            /* v0.40: FOLDER IN parent (0xFF: the top), name */
        u8 name[LIB_FOLDER_BYTES];              /*   -> its index, flags (1 made, 2 the parent at */
        int parent = n >= 4 && rq[3] != 0xFFu ? rq[3] : -1;     /* LIB_DEPTH: the parent given) */
        for (u32 k = 0; k < LIB_FOLDER_BYTES; k++)
            name[k] = 4 + k < n && k < LIB_FOLDER_BYTES - 1 ? rq[4 + k] : 0;
        int f = -1, fl = 0;
        if (n >= 5 && lib_format() == 0 && parent < LIB_FOLDERS && (parent < 0 || FNAMED(parent))) {
            if (parent >= 0 && fold_dep[parent] >= LIB_DEPTH) {
                f = parent;
                fl = 2;
            } else {
                int was = folder_find_in(parent, name, 0);
                f = was >= 0 ? was : folder_find_in(parent, name, 1);
                fl = was < 0 && f >= 0;
            }
        }
        if (f < 0)
            *st = 1;
        rp[r++] = (u8)(f < 0 ? 0xFF : f);
        rp[r++] = (u8)fl;
        return r;
    }
    if (cmd == 31) {                            /* v0.40: TREE -> LIB_DEPTH, then each folder's */
        rp[r++] = LIB_DEPTH;                    /*   parent as the browser takes it (0xFF the top) */
        /* v0.43: 64 folders a reply from folder rq[3] (the reply holds 132 bytes; 0 without it,
         * as v0.40..v0.42 answered), so the page asks again at 64 when INFO says 128 */
        int from = n >= 4 ? (int)rq[3] : 0;
        for (int f = from; f < from + 64; f++)
            rp[r++] = f < LIB_FOLDERS && smp_lib_state == 2 ? fold_par[f] : 0xFFu;
        return r;
    }
    if (cmd == 18) {                            /* BEGIN frames, fmt, folder, rate bits, name */
        int e = n < 3 + 10 ? 1 : w_begin(le32(rq + 3), rq[7], rq[8], le32(rq + 9), rq + 13, n - 13, 0);
        if (e) {
            *st = (u8)(e == 4 ? 2 : e == 2 ? 2 : 1);   /* busy (a recording going in) reads as no room now */
            return r;
        }
        put_le32(rp + r, (u32)w_idx); r += 4;
        put_le32(rp + r, w_start); r += 4;
        return r;
    }
    if (cmd == 19) {                            /* WRITE offset, data: in order */
        u32 at = n >= 7 ? le32(rq + 3) : 0xFFFFFFFFu, m = n >= 7 ? n - 7 : 0;
        if (w_idx < 0 || w_own != 0 || at != w_at || m > w_bytes - w_at) {
            *st = 1;
            put_le32(rp + r, w_at); r += 4;        /* where it wants the next */
            return r;
        }
        int e = w_put(rq + 7, m);
        if (e) {
            *st = (u8)e;
            return r;
        }
        put_le32(rp + r, w_at); r += 4;
        return r;
    }
    if (cmd == 20) {                            /* END check: the entry, last */
        u32 want = n >= 7 ? le32(rq + 3) : 0;
        if (w_raw && w_idx >= 0)
            w_sum = want;                       /* raw: each block had its sums, the host gives the whole's */
        if (w_idx < 0 || w_own != 0 || w_at != w_bytes || want != w_sum) {
            *st = 1;
            if (w_own == 0)
                w_idx = -1;
            return r;
        }
        int k = w_idx, e = w_end();
        if (e)
            *st = (u8)e;
        put_le32(rp + r, (u32)k); r += 4;
        w_idx = -1;
        return r;
    }
    if (cmd == 21) {                            /* LIST from K: four entries */
        u32 k = n >= 5 ? (u32)(rq[3] | rq[4] << 8) : 0;
        put_le32(rp + r, smp_lib_state == 2 ? (u32)smp_lib_count() : 0); r += 4;
        for (int j = 0; j < 4; j++, k++) {
            int used = k < LIB_CAP && smp_lib_used((int)k);
            rp[r++] = (u8)k; rp[r++] = (u8)(k >> 8);
            put_le32(rp + r, used ? le32(E(k) + 4) : 0); r += 4;
            rp[r++] = used ? folder_at(E(k)) : 0xFF;
            for (u32 c = 0; c < 24; c++)
                rp[r++] = used ? E(k)[24 + c] : 0;
        }
#if STEREO                                       /* the four's formats, after all an older page reads: their sizes */
        for (k -= 4u, n = 0; n < 4; n++, k++)
            rp[r++] = k < LIB_CAP && smp_lib_used((int)k) ? E(k)[12] : 0;
#endif
        return r;
    }
    if (cmd == 102) {                           /* 2026-12-25: PAGE op, u16 FROM: as many as a long reply holds (lib_page) */
        if (n != 6u || rq[3] > 1u) {
            *st = 2;
            return r;
        }
        return lib_page(rq[3], (u32)(rq[4] | rq[5] << 8), rp, r);
    }
    if (cmd == 103) {                           /* 2026-12-25: RENAME u8 kind (0 a sample, 1 a folder), u16 K, its name */
        extern u8 smp_lib_name_set(const u8 *rq, u32 n);
        *st = smp_lib_name_set(rq, n);          /* (no name: refused, so a host can ask if the command is there) */
        return r;
    }
    if (cmd == 81) {                            /* up085 (link 10; upstream v0.82's 34): the names' ends from K, four entries */
        u32 k = n >= 5 ? (u32)(rq[3] | rq[4] << 8) : 0;
        put_le32(rp + r, smp_lib_state == 2 ? (u32)smp_lib_count() : 0); r += 4;
        for (int j = 0; j < 4; j++, k++) {      /* LIST sends a name's first 24 of its 35 letters */
            int used = k < LIB_CAP && smp_lib_used((int)k);
            rp[r++] = (u8)k; rp[r++] = (u8)(k >> 8);
            for (u32 c = 24; c < LIB_NAME; c++)
                rp[r++] = used ? E(k)[24 + c] : 0;
        }
        return r;
    }
    if (cmd == 82) {                            /* up085 (upstream v0.82's 35): the folders' names' ends from F, four */
        u32 f = n >= 4 ? rq[3] : 0;              /* FOLDERS sends 24 of a name's 30 or 31 letters */
        for (int j = 0; j < 4; j++, f++)
            for (u32 c = 24; c < LIB_FOLDER_BYTES - 1u; c++)
                rp[r++] = f < LIB_FOLDERS && smp_lib_state == 2 ? FOLD[LIB_FOLDER_BYTES * f + c] : 0;
        return r;
    }
    if (cmd == 22) {                            /* DELETE K */
        u32 k = n >= 5 ? (u32)(rq[3] | rq[4] << 8) : 0xFFFFu;
        extern int smp_lib_delete(int k);
        if (smp_lib_delete((int)k) != 0)
            *st = 1;
        return r;
    }
    if (cmd == 26) {                            /* v0.35: DROP FOLDER F (empty, not 0 or 1) */
        u32 f = n >= 4 ? rq[3] : 0xFFu;
        extern int smp_lib_folder_drop(int f);
        if (f >= LIB_FOLDERS || smp_lib_folder_drop((int)f) != 0)
            *st = 1;
        return r;
    }
    if (cmd == 77) {                            /* upstream v0.79 (its link 8, cmd 32; ours link 9, cmd 77): MOVE K (u16) into folder F */
        u32 k = n >= 5 ? (u32)(rq[3] | rq[4] << 8) : 0xFFFFu, f = n >= 6 ? rq[5] : 0xFFu;
        extern int smp_lib_move(int k, int f);
        if (smp_lib_state != 2 || k >= LIB_CAP || f >= LIB_FOLDERS || smp_lib_move((int)k, (int)f) != 0)
            *st = 1;
        return r;
    }
    if (cmd == 78) {                            /* upstream v0.79 (its link 8, cmd 33; ours link 9, cmd 78): MOVE FOLDER F into P (0xFF: the top) */
        u32 f = n >= 4 ? rq[3] : 0xFFu;
        int parent = n >= 5 && rq[4] != 0xFFu ? rq[4] : -1;
        extern int smp_lib_folder_move(int f, int parent);
        if (f >= LIB_FOLDERS || smp_lib_folder_move((int)f, parent) != 0)
            *st = 1;
        return r;
    }
    if (cmd == 23) {                            /* FOLDERS from F: four names */
        u32 f = n >= 4 ? rq[3] : 0;
        for (int j = 0; j < 4; j++, f++)
            for (u32 c = 0; c < 24; c++)
                rp[r++] = f < LIB_FOLDERS && smp_lib_state == 2 ? FOLD[LIB_FOLDER_BYTES * f + c] : 0;
        return r;
    }
    if (cmd == 15) {                            /* link 8: ENTRY K -> K, then its 64-byte index entry as */
        u32 k = n >= 5 ? (u32)(rq[3] | rq[4] << 8) : 0xFFFFu;   /* the +Drive holds it (start sector, */
        rp[r++] = (u8)k; rp[r++] = (u8)(k >> 8);                 /* frames, rate, format, ..., sectors, */
        if (k >= LIB_CAP || !smp_lib_used((int)k)) {             /* name): what READ needs for its frames */
            *st = 1;
            return r;
        }
        for (u32 b = 0; b < LIB_ENTRY; b++)
            rp[r++] = E(k)[b];
        return r;
    }
    *st = 2;
    return r;
}

int smp_lib_delete(int k)
{
    if (!smp_lib_used(k) && smp_lib_lamp_of(k) < 0)  /* a sample, or (2.0) a lamp */
        return -1;
    for (u32 b = 0; b < 64; b++)
        E(k)[b] = 0;
    used_all();
    return index_sector_write(k);
}

ONCE static int entry_put(int k, u8 *e)        /* entry K, at E, changed in RAM: its check, the counts, its sector */
{
    put_le32(e + 60, entry_check(e));
    used_all();
    return index_sector_write(k);
}

/* v0.33: MOVE SELECTED / MOVE HERE (as the DT2's 13.6.5): entry K into folder F */
ONCE int smp_lib_move(int k, int f)
{
    u8 *e = entry_of(k);
    if (!e || (u32)f >= LIB_FOLDERS || !FNAMED(f))
        return -1;
    if (folder_at(e) == (u32)f)
        return 0;
    folder_to(e, (u32)f);
    return entry_put(k, e);
}

/* folder F as NAME (zero-terminated; F's own record too) in PARENT (-1: the top): one record's sector. -1: too long there,
 * taken there (by F itself too: nothing to change), or the +Drive refused */
ONCE static int folder_put(int f, const char *name, int parent)
{
    u32 len = 0;
    while (len < LIB_FOLDER_BYTES && name[len])
        len++;
    if (len > LIB_FOLDER_BYTES - (parent >= 0 ? 2u : 1u) || folder_find_in(parent, (const u8 *)name, 0) >= 0)
        return -1;
    return folder_store(f, name, parent);
}

/* v0.79 (link 8; the owner, 2026-11-30: "move folders from one to another, even sub-folders"):
 * folder F, with everything inside it, into PARENT (-1: the top). Refused (-1): INCOMING or
 * RECORDED, PARENT inside F (or F itself), past LIB_DEPTH with F's deepest folder, a folder of
 * the same name already in PARENT, or a 31-letter name going inside a folder (30 there: rename
 * it first). One record's sector is written: a power cut leaves F where it was or moved. */
ONCE int smp_lib_folder_move(int f, int parent)
{
    if (smp_lib_state != 2 || f < 2 || f >= LIB_FOLDERS || !FNAMED(f) || parent >= LIB_FOLDERS
        || parent == f || (parent >= 0 && !FNAMED(parent)))
        return -1;
    if (fpar(f) == parent)
        return 0;
    for (int g = parent, d = 0; g >= 0 && d <= LIB_DEPTH; g = fpar(g), d++)
        if (g == f)                             /* into itself or a folder inside it */
            return -1;
    int high = 1;                               /* F's levels: F alone 1 */
    for (int g = 0; g < LIB_FOLDERS; g++) {
        if (!FNAMED(g))
            continue;
        int d = 1;
        for (int h = g; h >= 0 && d <= LIB_DEPTH; h = fpar(h), d++)
            if (h == f) {
                if (d > high)
                    high = d;
                break;
            }
    }
    if ((parent >= 0 ? fold_dep[parent] : 0) + high > LIB_DEPTH)
        return -1;
    return folder_put(f, (const char *)(FOLD + LIB_FOLDER_BYTES * (u32)f), parent);
}

/* 2026-12-25, link 103 RENAME (the User: "create folder, rename etc."): RQ+3 u8 kind, u16 K, then the name, to N: sample
 * K's or folder K's -> 0, 1 refused: no name or a longer one than fits (35 letters; a folder's 31, 30 inside one),
 * INCOMING or RECORDED, a folder's name taken in its place. What projects find a sample by (its frames' hash, its sum) is
 * not its name */
ONCE u8 smp_lib_name_set(const u8 *rq, u32 n)
{
    u8 nm[LIB_NAME];
    int k = rq[4] | rq[5] << 8;
    if (n < 7u || n >= 6u + LIB_NAME)
        return 1;
    for (u32 c = 0; c < LIB_NAME; c++)
        nm[c] = c + 6u < n ? rq[c + 6u] : 0;
    if (rq[3])
        return rq[3] != 1u || smp_lib_state != 2 || (u32)k - 2u >= LIB_FOLDERS - 2u || !FNAMED(k)
               || folder_put(k, (const char *)nm, fpar(k)) != 0;
    u8 *e = entry_of(k);
    if (!e)
        return 1;
    for (u32 c = 0; c < LIB_NAME; c++)
        e[24 + c] = nm[c];
    return entry_put(k, e) != 0;
}

/* v0.33: CREATE FOLDER: NAME's folder (made if new) -> its index, -1 none (full, or the
 * +Drive refused) */
int smp_lib_folder_make_in(int parent, const char *name)    /* v0.40: inside PARENT (-1 the top) */
{
    u8 nm[LIB_FOLDER_BYTES];
    for (u32 k = 0; k < LIB_FOLDER_BYTES; k++)
        nm[k] = 0;
    for (u32 k = 0; k < LIB_FOLDER_BYTES - 1 && name[k]; k++)
        nm[k] = (u8)name[k];
    return lib_format() == 0 ? folder_find_in(parent, nm, 1) : -1;
}

int smp_lib_folder_make(const char *name) { return smp_lib_folder_make_in(-1, name); }

/* v0.33: DELETE on an empty folder takes the folder away (the 64 are not used up by NEW
 * FOLDER's); INCOMING (0) and RECORDED (1) stay */
int smp_lib_folder_drop(int f)
{
    if (smp_lib_state != 2 || f < 2 || f >= LIB_FOLDERS || fold_n[f] > 0 || !FOLD[LIB_FOLDER_BYTES * (u32)f])
        return -1;
    for (int g = 0; g < LIB_FOLDERS; g++)       /* v0.40: nor while a folder is inside it */
        if (fpar(g) == f)
            return -1;
    folder_set(f, "");
    used_all();
    return folder_write(f);
}

/* v0.40: the tree, for the browser (smp_page.c) */
int smp_lib_folder_parent(int f) { return smp_lib_state == 2 && f >= 0 && f < LIB_FOLDERS ? fpar(f) : -1; }
int smp_lib_folder_depth(int f) { return smp_lib_state == 2 && f >= 0 && f < LIB_FOLDERS ? fold_dep[f] : 0; }
LIB_GA int smp_lib_folder_under(int g, int f)   /* G is F or inside it, any depth */
{
    if (smp_lib_state != 2 || f < 0 || f >= LIB_FOLDERS)
        return 0;
    for (int d = 0; (u32)g < LIB_FOLDERS && d <= LIB_DEPTH; d++, g = fold_par[g])     /* (0xFF: past them) */
        if (g == f)
            return 1;
    return 0;
}
int smp_lib_folder_room(int f)                  /* a folder can be made inside F (-1: the top) */
{
    return f < 0 || (smp_lib_state == 2 && f < LIB_FOLDERS && FNAMED(f) && fold_dep[f] < LIB_DEPTH);
}

/* read N bytes of entry K's frames from byte OFF (512-aligned) into BUF */
int smp_lib_read(int k, u32 off, u32 bytes, void *buf)
{
    if (!smp_lib_used(k) || (off & 511u) || ((off + bytes + 511u) & ~511u) > le32(E(k) + 20) * 512u)
        return -1;
    return lib_rd(le32(E(k)) + off / 512u, (bytes + 511u) & ~511u, buf);
}

u32 smp_lib_rate(int k) { return entry_word(k, 8u); }
/* v0.39: the adler-32 of entry K's frames (its +16, checked at END): what it is, wherever it lies */
u32 smp_lib_sum(int k) { return entry_word(k, 16u); }
u32 smp_lib_first(int k) { return entry_word(k, 0u); }   /* 2026-12-10: its first sector (ident.c's tie) */
int smp_lib_cap(void) { return LIB_CAP; }       /* v0.92: link.c's samples coming back look through every entry */
int smp_lib_fmt(int k) { return smp_lib_used(k) ? E(k)[12] : 0; }

/* 2.0 lamps (lamps.c): the lamp entries, in index order; I counts 0 .. smp_lib_lamps() - 1 */
LIB_GE int smp_lib_lamps(void) { return smp_lib_state == 2 ? lamp_n : 0; }
int smp_lib_lamp_entry(int i) { return i >= 0 && i < smp_lib_lamps() ? lamp_k[i] : -1; }
LIB_GB u32 smp_lib_lamp_bytes(int i) { int k = smp_lib_lamp_entry(i); return k < 0 ? 0 : le32(E(k) + 4); }
u32 smp_lib_lamp_order(int i) { int k = smp_lib_lamp_entry(i); return k < 0 ? 0 : le32(E(k) + 8); }
const char *smp_lib_lamp_name(int i) { int k = smp_lib_lamp_entry(i); return k < 0 ? "" : (const char *)(E(k) + 24); }

int smp_lib_lamp_of(int k)                      /* entry K -> its lamp index I, or -1 */
{
    for (int i = 0; i < smp_lib_lamps(); i++)
        if (lamp_k[i] == k)
            return i;
    return -1;
}

int smp_lib_lamp_read(int i, u32 off, u32 bytes, void *buf)    /* whole sectors from OFF (a multiple of 512) */
{
    int k = smp_lib_lamp_entry(i);
    if (k < 0 || (off & 511u) || ((off + bytes + 511u) & ~511u) > le32(E(k) + 20) * 512u)
        return -1;
    return lib_rd(le32(E(k)) + off / 512u, (bytes + 511u) & ~511u, buf);
}

int smp_lib_lamp_set_order(int i, u32 order)   /* LAMP ORDER: the entry's +8, one index sector */
{
    int k = smp_lib_lamp_entry(i);
    if (k < 0)
        return -1;
    u8 *e = E(k);
    u32 was = le32(e + 8);
    if (was == order)
        return 0;
    put_le32(e + 8, order);
    put_le32(e + 60, entry_check(e));
    if (index_sector_write(k) != 0) {
        put_le32(e + 8, was);
        put_le32(e + 60, entry_check(e));
        return -1;
    }
    return 0;
}

/* v0.46: a recording into +DRIVE > RECORDED (folder 1), for link.c's rs_poll. BEGIN -> 0 started,
 * 1 no library/refused, 2 no room (the library full: the recording stays in the pool only),
 * 4 a send from the computer is writing (try later); PUT the frames in order; END -> the entry
 * (written last), or -1; ABORT drops it (nothing names the sectors written) */
/* v0.46: the superblock sector as read at boot: never written (all 0x00 or all 0xFF) */
static int sb_blank(void)
{
    u32 a = 0, o = 0xFFFFFFFFu;
    for (u32 k = 0; k < 128u; k++) {
        a |= SB[k];
        o &= SB[k];
    }
    return a == 0u || o == 0xFFFFFFFFu;
}

int smp_lib_put_begin(u32 frames, int fmt, u32 rate, const char *name)
{
    if (smp_lib_state == 0)
        smp_lib_boot();
    if (w_idx >= 0)
        return 4;
    /* a recording makes a new library only on a +Drive that never held one: a superblock that
     * was read but does not check (another build's library, or a damaged one) is left alone,
     * and the recording stays in the project (a send from the computer still formats, as since
     * v0.31) */
    if (smp_lib_state == 1 && !sb_blank())
        return 3;
    u32 nl = 0;
    while (nl < LIB_NAME - 1 && name[nl])
        nl++;
    return w_begin(frames, (u32)fmt, 1u, rate, (const u8 *)name, nl, 1);
}
int smp_lib_put(const u8 *p, u32 m) { return w_own == 1 ? w_put(p, m) : 1; }
int smp_lib_put_end(void)
{
    if (w_own != 1 || w_idx < 0)
        return -1;
    int k = w_idx, e = w_end();
    w_idx = -1;
    w_own = 0;
    return e ? -1 : k;
}
LIB_GD void smp_lib_put_abort(void)
{
    if (w_own == 1) {
        w_idx = -1;
        w_own = 0;
    }
}

u8 *smp_lib_stage(void) { return LSTAGE; }      /* link.c's LOAD TO PROJECT copies through it */
LIB_GC int smp_lib_busy(void) { return w_idx >= 0; }   /* a send from the computer is using it */

LIB_GB void smp_lib_refresh(void) { if (smp_lib_state == 2) used_all(); }   /* the index changed in RAM */

int smp_lib_folder_count(int f)                 /* samples in folder F */
{
    return smp_lib_state == 2 && f >= 0 && f < LIB_FOLDERS ? fold_n[f] : 0;
}
