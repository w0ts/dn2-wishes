/* 2026-12-25: which projects use each sample of the +Drive library, kept here and sent with its list (the User: "it should
 * be computed and kept on the dn2. and when we send the sample info from dn2, we send the list of project in which it is
 * used"; docs/design/sampling/sample-identity.md). From the project slots' sidecars (MTSP) by identity and size, as the
 * browser's USED IN (the kit's ids.c), but for every sample at once.
 *
 * RAM (nothing on the +Drive: worked out again after a power-on, a few seconds in the background), above the identity
 * engine's block in the mirror's free top: a bit a sample for each project (COL), the identities the last whole sweep
 * looked for (SWEPT) and those the sweep running looks for (SNAP).
 * A project's column is worked out when: a sweep comes by (the first one; again when library identities were added);
 * its sidecar was written (a SAVE); its slot's first sector is not the one seen last (copied, erased, written by a
 * host: one slot is looked at every half second). A sample whose identity is not the one the last whole sweep looked for
 * is NOT KNOWN, never "not used"; so is a project without a current, complete sidecar. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#include "../mtdata/services.h"
#include "../mtdata/boot.h"
#include "banks.h"
#include "frame.h"

#define UIN_AT (0x460000u + MT_IDS_BYTES)
#define COL(s) ((u32 *)(SMP_MIRROR + UIN_AT + 2048u * (u32)(s)))
#define SWEPT ((u32 *)(SMP_MIRROR + UIN_AT + 0x40000u))
#define SNAP ((u32 *)(SMP_MIRROR + UIN_AT + 0x50000u))
struct uin {
    u32 known[4], tie[128], at, left, writes, puts, last, next, row[128];
};
#define U ((struct uin *)(SMP_MIRROR + UIN_AT + 0x60000u))
_Static_assert(UIN_AT + 0x60000u + sizeof(struct uin) <= SMP_MIRROR_BYTES - 0x1000u, "inside the mirror's free top");
_Static_assert(MT_IDS_LIB == 16384u, "2 KB a column");

#define FRAMES (*(volatile u32 *)0x4058F8D4u)
#define STEP_FAST 60u                           /* a slot every 40 ms while a sweep runs */
#define STEP_SLOW 750u                          /* else one every half second: is its slot the one seen? */
#define SWEEP_GAP 45000u                        /* a sweep for new identities 30 s after the last at the earliest */
#define LINK_RP 1992u                           /* link.c RP_MAX */

extern int smp_lib_state, smp_er_lock;
extern int smp_lib_busy(void), smp_lib_used(int k), smp_lib_fmt(int k);
extern u32 smp_lib_sum(int k), smp_lib_frames(int k), smp_lib_first(int k);
extern struct mt_ids *smp_uin_ids(void);
extern void smp_id_lib_put(int k, u32 hash);

static u32 be32(const u8 *p) { return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3]; }
static u32 le32(const u8 *p) { return p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24; }

void smp_uin_init(void)
{
    for (u32 i = 0; i < sizeof(struct uin) / 4u; i++)
        ((u32 *)U)[i] = 0;
    for (u32 k = 0; k < MT_IDS_LIB; k++)
        SWEPT[k] = 0;
}

/* project S's column from its sidecar, whole and checked in SC -> 1, 0: a library sample in it has no identity yet */
static int column(struct mt_ids *st, int s, const u8 *sc)
{
    u32 *c = COL(s), *seen = (u32 *)((u8 *)st + MT_IDS_BUF), n = (u32)sc[36] << 8 | sc[37], ok = 1;
    for (u32 i = 0; i < 512u; i++)
        c[i] = 0;
    for (u32 i = 0; i < 128u; i++)
        seen[i] = 0;
    for (u32 i = 0; i < n; i++) {
        const u8 *e = sc + MT_SP_H + MT_SP_E * i;
        u32 h = be32(e) >> 1;
        if (e[8] & MT_SP_NOHASH)
            ok &= !(e[8] & MT_SP_LIBRARY);
        else
            seen[h >> 5 & 127u] |= 1u << (h & 31u);
    }
    for (u32 k = 0; k < MT_IDS_LIB; k++) {
        u32 v = SNAP[k], h = v >> 1;
        if (!(v & 1u) || !(seen[h >> 5 & 127u] >> (h & 31u) & 1u))
            continue;
        u32 size = 64u + FRAME_BYTES(smp_lib_fmt((int)k)) * smp_lib_frames((int)k);
        for (u32 i = 0; i < n; i++) {
            const u8 *e = sc + MT_SP_H + MT_SP_E * i;
            if (be32(e) == v && be32(e + 4) == size) {
                c[k >> 5] |= 1u << (k & 31u);
                break;
            }
        }
    }
    return (int)ok;
}

/* the UI loop, every pass (ident.c smp_id_poll) */
void smp_uin_poll(const struct mt_io *io, struct mt_ids *st)
{
    struct uin *u = U;
    u32 now = FRAMES;
    if (st->id_state != 1 || st->h_kind == 1 || st->uin_state == 1 || smp_lib_state != 2 || smp_er_lock || smp_lib_busy()
        || now - u->last < (u->left ? STEP_FAST : STEP_SLOW))
        return;
    if (!u->left && (!u->puts || (u->puts != st->id_writes + 1u && now - u->at >= SWEEP_GAP))) {
        const u32 *ids = (const u32 *)((const u8 *)st + MT_IDS_IDH);
        for (u32 k = 0; k < MT_IDS_LIB; k++)    /* a sweep: for the identities held now */
            SNAP[k] = ids[k];
        u->puts = st->id_writes + 1u;
        u->left = 128;
    }
    u->last = now;
    int s = u->left ? (int)(128u - u->left) : (int)(u->next++ & 127u);
    if (u->writes != st->sp_writes) {           /* a SAVE's sidecar: that project now */
        u->writes = st->sp_writes;
        if ((u32)st->sp_last < 128u)
            u->known[st->sp_last >> 5] &= ~(1u << (st->sp_last & 31));
        if (!u->left)
            s = st->sp_last & 127;
    }
    u8 *sc = (u8 *)st + MT_IDS_SC;
    u32 bit = 1u << (s & 31), *known = &u->known[s >> 5];
    if (io->read(mt_slot_sector((u32)s), sc))
        return;                                 /* (the same slot at the next step) */
    u32 used = (u32)mt_slot_used(sc), tie = mt_slot_tie(sc);
    if (u->left || !(*known & bit) || u->tie[s] != tie) {
        u->tie[s] = tie;
        *known &= ~bit;
        if (!used)
            sc[36] = sc[37] = 0;                /* an empty slot: no sample, known */
        if ((!used || mt_sp_lists(io, (u32)s, sc, 0, 1u) == 0) && column(st, s, sc))
            *known |= bit;
    }
    if (u->left && !--u->left) {
        for (u32 k = 0; k < MT_IDS_LIB; k++)
            SWEPT[k] = SNAP[k];
        u->at = now;
    }
}

/* the link's 104 USED IN (link.c): RQ + 3 u8 op,
 *   0 READ, u16 from  -> u8 0, u16 next (0xFFFF: no more), 16 bytes: the projects known (bit S & 7 of byte S >> 3), then u16 k
 *     and 16 bytes, the projects that use sample k; or u16 k | 0x8000: not known (yet). A sample not there: used by none
 *   1 IDENTITY, u16 k, u32 sum, u32 hash -> the identity of a sample the host sent as raw blocks (nothing hashed those here),
 *     refused (1) when the library's sample k has another sum
 * all little-endian. -> the reply's length, *ST its status */
u32 smp_uin_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    struct mt_ids *ids = smp_uin_ids();
    struct uin *u = U;
    u32 k = n >= 6u ? (u32)rq[4] | (u32)rq[5] << 8 : MT_IDS_LIB;
    if (!ids || ids->id_state != 1 || smp_lib_state != 2) {
        *st = 4;
        return r;
    }
    if (rq[3] == 1u) {
        if (n < 14u || k >= MT_IDS_LIB || !smp_lib_used((int)k) || smp_lib_sum((int)k) != le32(rq + 6) || !(rq[10] & 1u))
            *st = 1;
        else
            smp_id_lib_put((int)k, le32(rq + 10));
        return r;
    }
    if (rq[3] || k >= MT_IDS_LIB) {
        *st = 1;
        return r;
    }
    const u32 *idh = (const u32 *)((const u8 *)ids + MT_IDS_IDH), *idt = (const u32 *)((const u8 *)ids + MT_IDS_IDT);
    u32 head = r, w = 0xFFFFFFFFu;
    r += 3u;
    for (u32 s = 0; s < 128u; s += 8u)
        rp[r++] = (u8)(u->known[s >> 5] >> (s & 31u));
    for (; k < MT_IDS_LIB && r + 18u <= LINK_RP; k++) {
        if (!smp_lib_used((int)k))
            continue;
        u32 tie = smp_lib_sum((int)k) ^ smp_lib_first((int)k) * 0x9E3779B1u ^ smp_lib_frames((int)k) * 0x85EBCA6Bu;
        u32 lost = !(idh[k] & 1u) || idt[k] != tie || SWEPT[k] != idh[k], any = 0;
        if (!lost && w != k >> 5) {
            w = k >> 5;                         /* 32 samples' word of each project, read once */
            for (u32 s = 0; s < 128u; s++)
                u->row[s] = COL(s)[w];
        }
        for (u32 b = 0; b < 16u; b++) {
            u32 v = 0;
            for (u32 j = 0; !lost && j < 8u; j++)
                v |= (u->row[8u * b + j] >> (k & 31u) & 1u) << j;
            rp[r + 2u + b] = (u8)v;
            any |= v;
        }
        if (!lost && !any)
            continue;
        rp[r] = (u8)k;
        rp[r + 1u] = (u8)(k >> 8 | (lost ? 0x80u : 0u));
        r += lost ? 2u : 18u;
    }
    if (k >= MT_IDS_LIB)
        k = 0xFFFFu;
    rp[head] = 0;
    rp[head + 1u] = (u8)k;
    rp[head + 2u] = (u8)(k >> 8);
    return r;
}
