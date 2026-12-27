/* 2.1 (the User, 2026-12-25): the stored sample analysis, format DN2Y (docs/design/sampling/load-speed.md 14).
 *
 * What the slice editor's analysis computes from a sample's frames alone -- the fine waveform, the first 128
 * transients, and the slot's overview -- kept on the +Drive by the sample's identity, so a sample analysed once opens
 * its editor, its TR.DET grid and TRIM at once afterwards. Made on the DN2 only, by link.c at an analysis' end; read
 * at an analysis' start; a record is used only when its every field checks and its key is the slot's own.
 *
 *   0x5F0000                the store's header: 'DN2Y', version 1, the buckets, the record's sectors, a CRC
 *   0x5F0001 .. 0x5FC000    16,384 buckets of 3 sectors: bucket B at 0x5F0001 + 3B
 *
 * The bucket of an identity H is (H >> 1) mod 16,384, else one of the next 7 (linear probing). The key: the identity
 * (Multitone's lookup3 of the frames, bit 0 set; ident.c, from the slot's library entry) and the PCM bytes and the
 * format. Only slots that came from the library (a LIBID): a recording's identity is not tied to its frames.
 *
 * Never written: before the bank lists 64..127 left this place (the move record's DM_BLB bit, dmove.c); while an
 * erase runs; when the header is another's (another magic, an unknown version or layout, a bad CRC: the store is then
 * absent this boot and the range left alone, Multitone's data rule). Every write passes pk_wr's range check.
 *
 * RAM (the mirror's free part above the loader's second stage): + 0x240000 the directory (each bucket's identity
 * and PCM bytes, 128 KB), + 0x260000 a 64 KB read buffer, + 0x270000 the sweep's live bits, + 0x271000 a record. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#include "../include/dmove.h"
#include "banks.h"

#if !defined(SMP_MIRROR) || !defined(SMP_MIRROR_BYTES) || !defined(SMP_ALL)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif

#define D_ __attribute__((section(".data")))
#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)
#define BLK_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)

#define PK_AT 0x5F0000u
#define PK_BUCKETS 16384u
#define PK_SECTORS 3u
#define PK_END (PK_AT + 1u + PK_BUCKETS * PK_SECTORS)                  /* 0x5FC001: the last sector + 1 */
#define PK_PROBE 8u
#define PK_VERSION 1u
#define PK_REC_BYTES (512u * PK_SECTORS)
#define PK_ONS_MAX 128u
#define PK_OVW 100u
#define PK_HIRES 1024u
#define PK_CHUNK_BUCKETS 42u                                          /* 126 sectors, 63 KB a read */
_Static_assert(PK_END - 1u == 0x5FC000u && PK_END <= 0x5FE800u && PK_AT >= 0x5EFA02u,
               "DN2Y: past the recalled project (DN2R), inside the bank lists' old place 0x5F0000..0x5FE7FF");

#define PK_DH ((u32 *)(SMP_MIRROR + 0x240000u))                       /* bucket B's identity, and (two arrays: */
#define PK_DB ((u32 *)(SMP_MIRROR + 0x250000u))                       /* no 8-byte stride) its PCM bytes */
#define PK_BUF ((u8 *)(SMP_MIRROR + 0x260000u))
#define PK_LIVE ((u32 *)(SMP_MIRROR + 0x270000u))
#define PK_REC ((u8 *)(SMP_MIRROR + 0x271000u))
_Static_assert(0x240000u + 4u * PK_BUCKETS <= 0x250000u && 0x250000u + 4u * PK_BUCKETS <= 0x260000u && 0x260000u + 512u * 3u * PK_CHUNK_BUCKETS <= 0x270000u
               && 0x270000u + PK_BUCKETS / 8u <= 0x271000u && 0x271000u + PK_REC_BYTES <= 0x300000u
               && 0x300000u <= SMP_MIRROR_BYTES, "DN2Y's RAM: between the loader's second stage and the library's");

/* the record's fields (load-speed.md 14.2) */
#define R_MAGIC 0u
#define R_VERSION 4u
#define R_SECTORS 6u
#define R_HASH 8u
#define R_BYTES 12u
#define R_FMT 16u
#define R_NONS 20u
#define R_OVWOK 22u
#define R_CRC 24u
#define R_OVW 32u
#define R_ONS 132u
#define R_HIRES 512u
_Static_assert(R_ONS + 2u * PK_ONS_MAX <= R_HIRES && R_HIRES + PK_HIRES == PK_REC_BYTES, "a record's fields");

extern int smp_er_lock, smp_lib_state;
extern u32 dm_bits, smp_lib_rev;
extern int smp_id_quiet(void), smp_lib_busy(void), smp_id_ready(void);
extern int smp_id_pool_hash(int k, u32 *hash), smp_id_lib_hash(int k, u32 *hash);
extern int smp_id_slot(int k, u32 *addr, u32 *frames, u32 *fmt, u32 *libid);

int smp_pk_state D_ = 0;        /* 0 not started, 1 the directory being read, 2 ready, -1 absent this boot */
u32 smp_pk_hits D_ = 0, smp_pk_misses D_ = 0, smp_pk_puts D_ = 0, smp_pk_bad D_ = 0;   /* (for the gate) */
u32 smp_pk_swept D_ = 0, smp_pk_sweeps D_ = 0, smp_pk_fails D_ = 0;
static int pk_fresh D_ = 0;     /* the header reads as never written: written before the first record */
static u32 pk_at D_ = 0;        /* the directory's next chunk (in buckets) */
static int pk_tries D_ = 0;
static int pk_sw D_ = 0;        /* the sweep: 0 waiting, 1 marking the library, 2 marking the pool, 3 erasing */
static u32 pk_sw_at D_ = 0, pk_sw_rev D_ = 0, pk_sw_done_rev D_ = 0xFFFFFFFFu, pk_sw_wait D_ = 0;

static u32 rd32(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24; }
static u32 rd16(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8; }
static void wr32(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); p[2] = (u8)(v >> 16); p[3] = (u8)(v >> 24); }
static void wr16(u8 *p, u32 v) { p[0] = (u8)v; p[1] = (u8)(v >> 8); }

static u32 crc32(const u8 *p, u32 n, u32 skip)      /* CRC-32 (zlib's), a nibble at a time; the 4 bytes at SKIP as 0 */
{
    static const u32 t[16] = {0x00000000u, 0x1DB71064u, 0x3B6E20C8u, 0x26D930ACu, 0x76DC4190u, 0x6B6B51F4u,
                              0x4DB26158u, 0x5005713Cu, 0xEDB88320u, 0xF00F9344u, 0xD6D6A3E8u, 0xCB61B38Cu,
                              0x9B64C2B0u, 0x86D3D2D4u, 0xA00AE278u, 0xBDBDF21Cu};
    u32 c = 0xFFFFFFFFu;
    for (u32 i = 0; i < n; i++) {
        u32 b = i - skip < 4u ? 0u : p[i];
        c ^= b;
        c = c >> 4 ^ t[c & 15u];
        c = c >> 4 ^ t[c & 15u];
    }
    return ~c;
}

static int writable(void) { return BLK_READY && !smp_er_lock && (dm_bits & DM_BLB) && smp_pk_state == 2; }

/* the one write of this file: [S, S + N) inside the store, the store ours and writable */
static int pk_wr(u32 s, u32 n, const u8 *buf)
{
    if (!writable() || n == 0 || s < PK_AT || s >= PK_END || n > PK_END - s)
        return -1;
    return BLK_WRITE(s, 512u * n, buf);
}

static u32 home(u32 h) { return (h >> 1) & (PK_BUCKETS - 1u); }
static u32 bucket_sector(u32 b) { return PK_AT + 1u + PK_SECTORS * b; }

/* the header sector at P: 1 ours, 0 never written (all 0x00 or all 0xFF), -1 another's */
static int header_is(const u8 *p)
{
    u32 z = 0, f = 0;
    for (u32 i = 0; i < 512u; i++) {
        z += p[i] == 0u;
        f += p[i] == 0xFFu;
    }
    if (z == 512u || f == 512u)
        return 0;
    if (p[0] != 'D' || p[1] != 'N' || p[2] != '2' || p[3] != 'Y' || rd16(p + 4) != PK_VERSION
        || rd16(p + 6) != PK_SECTORS || rd32(p + 8) != PK_BUCKETS || rd32(p + 12) != crc32(p, 512u, 12u))
        return -1;
    for (u32 i = 16; i < 512u; i++)
        if (p[i])
            return -1;
    return 1;
}

static void header_make(u8 *p)
{
    for (u32 i = 0; i < 512u; i++)
        p[i] = 0;
    p[0] = 'D'; p[1] = 'N'; p[2] = '2'; p[3] = 'Y';
    wr16(p + 4, PK_VERSION);
    wr16(p + 6, PK_SECTORS);
    wr32(p + 8, PK_BUCKETS);
    wr32(p + 12, crc32(p, 512u, 12u));
}

/* the record at P (PK_REC_BYTES), checked whole -> its transients (1..128), else 0 */
static u32 record_ok(const u8 *p)
{
    if (p[0] != 'D' || p[1] != 'N' || p[2] != '2' || p[3] != 'Y' || rd16(p + R_VERSION) != PK_VERSION
        || rd16(p + R_SECTORS) != PK_SECTORS || !(rd32(p + R_HASH) & 1u) || !rd32(p + R_BYTES)
        || rd16(p + R_OVWOK) > 1u || rd32(p + 28) || rd32(p + R_CRC) != crc32(p, PK_REC_BYTES, R_CRC))
        return 0;
    u32 n = rd16(p + R_NONS);
    if (n < 1u || n > PK_ONS_MAX || rd16(p + R_ONS))
        return 0;                                           /* (the first transient is the sample's start) */
    for (u32 j = 1; j < n; j++)
        if (rd16(p + R_ONS + 2u * j) <= rd16(p + R_ONS + 2u * (j - 1u)))
            return 0;                                       /* rising, each under 65,536 */
    for (u32 j = n; j < PK_ONS_MAX; j++)
        if (rd16(p + R_ONS + 2u * j))
            return 0;
    return n;
}

/* -- the directory, once a boot ------------------------------------------------------------------------------------ */

static int idle(void) { return BLK_READY && !smp_er_lock && smp_id_quiet() && !smp_lib_busy(); }

static void dir_poll(void)
{
    if (smp_pk_state == 0) {
        if (!(dm_bits & DM_BLB))
            return;                                         /* the old bank lists may still lie here: not ours yet */
        if (BLK_READ(PK_AT, 512u, PK_BUF) != 0) {
            if (++pk_tries >= 8)
                smp_pk_state = -1;
            return;
        }
        int h = header_is(PK_BUF);
        if (h < 0) {
            smp_pk_state = -1;                              /* another's: left alone */
            return;
        }
        pk_fresh = h == 0;
        for (u32 i = 0; i < PK_BUCKETS; i++)
            PK_DH[i] = PK_DB[i] = 0;
        pk_at = 0;
        pk_tries = 0;
        smp_pk_state = 1;
        return;
    }
    u32 nb = PK_BUCKETS - pk_at < PK_CHUNK_BUCKETS ? PK_BUCKETS - pk_at : PK_CHUNK_BUCKETS;
    if (BLK_READ(bucket_sector(pk_at), 512u * PK_SECTORS * nb, PK_BUF) != 0) {
        if (++pk_tries >= 8)
            smp_pk_state = -1;
        return;
    }
    pk_tries = 0;
    for (u32 j = 0; j < nb; j++) {
        const u8 *r = PK_BUF + PK_REC_BYTES * j;
        u32 b = pk_at + j, ok = record_ok(r);
        PK_DH[b] = ok ? rd32(r + R_HASH) : 0u;
        PK_DB[b] = ok ? rd32(r + R_BYTES) : 0u;
    }
    pk_at += nb;
    if (pk_at >= PK_BUCKETS)
        smp_pk_state = 2;
}

/* -- the key of slot K ---------------------------------------------------------------------------------------------- */

/* slot K's identity, for a record -> 0 when it has none to key by (not from the library, not known yet) */
static u32 slot_hash(int k)
{
    u32 addr, frames, fmt, libid, h = 0;
    if (smp_id_slot(k, &addr, &frames, &fmt, &libid) || !libid || smp_id_pool_hash(k, &h) != 1)
        return 0;
    return h & 1u ? h : 0u;
}

/* slot K's key (its identity), as an analysis starts -> 0: no record for it */
u32 smp_pk_key(int k) { return smp_pk_state == 2 ? slot_hash(k) : 0u; }

/* the bucket holding the key (H, BYTES) -> it, else -1 */
static int find(u32 h, u32 bytes)
{
    for (u32 i = 0; i < PK_PROBE; i++) {
        u32 b = (home(h) + i) & (PK_BUCKETS - 1u);
        if (PK_DH[b] == h && PK_DB[b] == bytes)
            return (int)b;
    }
    return -1;
}

/* slot K's record (FMT, BYTES: its frames' format and PCM bytes) -> its transients (OVW, HIRES, ONS filled), 0 none */
u32 smp_pk_get(int k, u32 fmt, u32 bytes, u8 *ovw, int *ovw_ok, u8 *hires, u16 *ons)
{
    u32 h;
    if (smp_pk_state != 2 || !BLK_READY || smp_er_lock || !(h = slot_hash(k)))
        return 0;
    int b = find(h, bytes);
    if (b < 0) {
        smp_pk_misses++;
        return 0;
    }
    u32 n;
    if (BLK_READ(bucket_sector((u32)b), PK_REC_BYTES, PK_REC) != 0 || !(n = record_ok(PK_REC))
        || rd32(PK_REC + R_HASH) != h || rd32(PK_REC + R_BYTES) != bytes || rd32(PK_REC + R_FMT) != fmt) {
        PK_DH[(u32)b] = PK_DB[(u32)b] = 0;   /* not this key's after all: made again at the end */
        smp_pk_bad++;
        return 0;
    }
    for (u32 j = 0; j < PK_OVW; j++)
        ovw[j] = PK_REC[R_OVW + j];
    *ovw_ok = rd16(PK_REC + R_OVWOK) == 1u;
    for (u32 j = 0; j < PK_HIRES; j++)
        hires[j] = PK_REC[R_HIRES + j];
    for (u32 j = 0; j < n; j++)
        ons[j] = (u16)rd16(PK_REC + R_ONS + 2u * j);
    smp_pk_hits++;
    return n;
}

/* slot K's analysis, just done: its record made (OVW 0: no whole overview). KEY: the slot's identity when the
 * analysis started; the slot's now must be the same (the frames analysed are the ones the key names) */
void smp_pk_put(int k, u32 key, u32 fmt, u32 bytes, const u8 *ovw, const u8 *hires, const u16 *ons, u32 n)
{
    u32 h;
    if (!writable() || n < 1u || n > PK_ONS_MAX || !bytes || !(h = slot_hash(k)) || h != key)
        return;
    int b = find(h, bytes);
    for (u32 i = 0; b < 0 && i < PK_PROBE; i++) {
        u32 c = (home(h) + i) & (PK_BUCKETS - 1u);
        if (!PK_DH[c])
            b = (int)c;                                     /* an empty one */
    }
    if (b < 0)
        b = (int)home(h);                                   /* all 8 taken: the first, made again when asked */
    if (pk_fresh) {
        header_make(PK_REC);
        if (pk_wr(PK_AT, 1u, PK_REC) != 0) {
            smp_pk_fails++;
            return;
        }
        pk_fresh = 0;
    }
    u8 *r = PK_REC;
    for (u32 i = 0; i < PK_REC_BYTES; i++)
        r[i] = 0;
    r[0] = 'D'; r[1] = 'N'; r[2] = '2'; r[3] = 'Y';
    wr16(r + R_VERSION, PK_VERSION);
    wr16(r + R_SECTORS, PK_SECTORS);
    wr32(r + R_HASH, h);
    wr32(r + R_BYTES, bytes);
    wr32(r + R_FMT, fmt);
    wr16(r + R_NONS, n);
    wr16(r + R_OVWOK, ovw ? 1u : 0u);
    for (u32 j = 0; ovw && j < PK_OVW; j++)
        r[R_OVW + j] = ovw[j];
    for (u32 j = 0; j < n; j++)
        wr16(r + R_ONS + 2u * j, ons[j]);
    for (u32 j = 0; j < PK_HIRES; j++)
        r[R_HIRES + j] = hires[j];
    wr32(r + R_CRC, crc32(r, PK_REC_BYTES, R_CRC));
    PK_DH[(u32)b] = PK_DB[(u32)b] = 0;
    if (pk_wr(bucket_sector((u32)b), PK_SECTORS, r) != 0) {
        smp_pk_fails++;
        return;
    }
    PK_DH[(u32)b] = h;
    PK_DB[(u32)b] = bytes;
    PK_LIVE[(u32)b >> 5] |= 1u << ((u32)b & 31u);          /* (a sweep under way keeps it) */
    smp_pk_puts++;
}

/* -- the sweep: every record whose identity no library entry and no pool slot has, erased --------------------------- */

static void mark(u32 h)
{
    for (u32 i = 0; i < PK_PROBE; i++) {
        u32 b = (home(h) + i) & (PK_BUCKETS - 1u);
        if (PK_DH[b] == h)
            PK_LIVE[b >> 5] |= 1u << (b & 31u);
    }
}

#define SW_LIB_PASS 1024u
#define SW_RETRY 200u                                       /* passes before an unfinished identity is asked again */
static void sweep_poll(void)
{
    if (pk_sw == 0) {
        if (pk_sw_wait) {
            pk_sw_wait--;
            return;
        }
        if (smp_lib_state != 2 || !smp_id_ready() || smp_lib_rev == pk_sw_done_rev)
            return;
        for (u32 i = 0; i < PK_BUCKETS / 32u; i++)
            PK_LIVE[i] = 0;
        pk_sw_rev = smp_lib_rev;
        pk_sw_at = 0;
        pk_sw = 1;
        return;
    }
    if (pk_sw == 1 || pk_sw == 2) {
        u32 all = pk_sw == 1 ? 16384u : (u32)SMP_ALL, end = pk_sw_at + SW_LIB_PASS < all ? pk_sw_at + SW_LIB_PASS : all;
        for (; pk_sw_at < end; pk_sw_at++) {
            u32 h = 0;
            int r = pk_sw == 1 ? smp_id_lib_hash((int)pk_sw_at, &h) : smp_id_pool_hash((int)pk_sw_at, &h);
            if (r == 0) {                                   /* an identity not known yet: the whole sweep later */
                pk_sw = 0;
                pk_sw_wait = SW_RETRY;
                return;
            }
            if (r == 1 && (h & 1u))
                mark(h);
        }
        if (pk_sw_at >= all) {
            pk_sw = pk_sw == 1 ? 2 : 3;
            pk_sw_at = 0;
        }
        return;
    }
    for (; pk_sw_at < PK_BUCKETS; pk_sw_at++) {             /* 3: one record erased a pass */
        u32 b = pk_sw_at;
        if (PK_DH[b] && !(PK_LIVE[b >> 5] >> (b & 31u) & 1u)) {
            u8 *z = PK_REC;
            for (u32 i = 0; i < 512u; i++)
                z[i] = 0;
            if (pk_wr(bucket_sector(b), 1u, z) != 0) {
                smp_pk_fails++;
                pk_sw = 0;
                pk_sw_wait = SW_RETRY;
                return;
            }
            PK_DH[b] = PK_DB[b] = 0;
            smp_pk_swept++;
            pk_sw_at++;
            return;
        }
    }
    pk_sw = 0;
    pk_sw_done_rev = pk_sw_rev;
    smp_pk_sweeps++;
}

/* the UI loop, every pass (link.c) */
void smp_pk_poll(void)
{
    if (smp_pk_state < 0 || !idle())
        return;
    if (smp_pk_state < 2) {
        dir_poll();
        return;
    }
    if (writable())
        sweep_poll();
}
