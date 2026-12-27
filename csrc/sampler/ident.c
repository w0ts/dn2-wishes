/* 2026-12-10: the sample identity and the sample sidecar in Wishes (the Multitone repository's spec/sample-identity.md,
 * spec/sample-sidecar.md 5.2, 5.3, 6.1; docs/design/sampling/sample-identity.md), through Multitone's services
 * (csrc/mtdata/services.h: the identity engine, ids.c, runs from stage 1's resident chunk; the User, 2026-12-10: "Can
 * we call multitone function from flash?"). Wishes keeps the engine's view of its sampler (struct mt_ids_host), the
 * RAM block, the slot noted by stock's saver task and USED IN's list for its page; svstub.c forwards each call.
 *
 * Without the services (no stage 1, a stage 1 without them, a broken chunk): no identity, no sidecar written, USED IN
 * "no identity yet"; the User is told once a boot, when a SAVE would have written a sidecar or when he opens USED IN
 * (csrc/multitone/svneed.c). 2026-12-13, MT_SV_OWN (dnfw.waverider.cpage SV_OWN, in the batch build): the
 * engine is Wishes' own copy, linked here; no service is needed and none of that is told.
 *
 * RAM: SMP_MIRROR + 0x460000, MT_IDS_BYTES (the mirror's free top: the slides end at + 0x448000; nothing else of
 * anyone's above it). +Drive writes: DN2H's sectors and the MTSP places, nothing else; none while an erase runs. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#include "../mtdata/services.h"
#include "banks.h"

#if !defined(SMP_MIRROR) || !defined(SMP_MIRROR_BYTES)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif

#define D_ __attribute__((section(".data")))
#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)
#define BLK_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)
#define FRAMES (*(volatile u32 *)0x4058F8D4u)
#define ACTIVE_PROJECT (*(volatile signed char *)0x405CE899u)

#define ID_END (MT_IDS_SECTOR + 256u)
_Static_assert(MT_IDS_SECTOR > 0x5EF000u && ID_END <= 0x5F0000u, "DN2H: between DN7S and the old bank lists B");
#define IDS ((struct mt_ids *)(SMP_MIRROR + 0x460000u))
_Static_assert(SMP_ALL <= MT_IDS_POOL && 0x460000u + MT_IDS_BYTES <= SMP_MIRROR_BYTES,
               "the identities' RAM inside the mirror's free top");

extern int smp_lib_state, smp_er_lock, smp_pl_on, smp_pl_owner, smp_fb_open, smp_fb_menu, smp_overlay_dirty;
extern int smp_lib_used(int k), smp_lib_fmt(int k), smp_lib_busy(void), smp_pl_busy(void);
extern u32 smp_lib_sum(int k), smp_lib_frames(int k), smp_lib_first(int k);
extern int smp_lib_read(int k, u32 off, u32 bytes, void *buf);
extern int smp_id_slot(int k, u32 *addr, u32 *frames, u32 *fmt, u32 *libid);   /* link.c */
extern int smp_id_quiet(void);
extern const u8 *smp_id_frames(u32 addr, u32 off, u32 bytes, u8 *buf);
extern const char *smp_long_name(int k);
extern int smp_fb_unused_scan(u32 used[SMP_ALL / 32]);                          /* smp_page.c */
extern int mt112_self(struct mt_self *s);

#ifdef MT_SV_OWN
/* 2026-12-13 (the User: a Wishes flashed without Multitone keeps the sample record on SAVE and USED IN): the engine is
 * Wishes' own copy (dnfw.waverider.cpage SV_OWN: the kit's ids.c, sidecar.c, lookup3_dt2.c linked here), so every
 * action has it and nothing is told */
#define NEED(u) 1
#else
static const struct mt_sv_use use_sidecar = {MT_SV_IDS_POLL, 0, 0, "SIDECAR:NO MULTITONE", "SIDECAR NEEDS MT 1.1"};
static const struct mt_sv_use use_usedin = {MT_SV_IDS_UIN_START, 0, 1, "USED IN:NO MULTITONE", "USED IN NEEDS MT 1.1"};
#define NEED(u) mt_sv_need(u)
#endif

/* -- the engine's view of the sampler ----------------------------------------------------------------------------- */

static int rd_io(u32 s, u8 *b) { return BLK_READY ? BLK_READ(s, 512u, b) : -1; }
static int wr_io(u32 s, const u8 *b)
{
    if (!BLK_READY || smp_er_lock || !(s - MT_IDS_SECTOR < 256u || s - MT_SP_FIRST < 64u * MT_SP_PLACES))
        return -1;
    return BLK_WRITE(s, 512u, b);
}
static const struct mt_io io = {rd_io, wr_io};

static const struct mt_ids_host host = {
    &io, BLK_READ, &BLK_READY, &BLK_SECTORS, &smp_er_lock, &smp_lib_state, &smp_pl_on, &smp_pl_owner, &ACTIVE_PROJECT,
    &FRAMES, &smp_fb_open, &smp_fb_menu, &smp_overlay_dirty, smp_pl_busy, smp_lib_busy, smp_lib_used, smp_lib_fmt,
    smp_lib_sum, smp_lib_frames, smp_lib_first, smp_lib_read, smp_id_slot, smp_id_quiet, smp_id_frames, smp_long_name,
    smp_fb_unused_scan,
};

extern void smp_uin_init(void), smp_uin_poll(const struct mt_io *io, struct mt_ids *st);          /* usedin.c */
static int up D_ = 0;                   /* the block set up this boot */

static void set_up(void)
{
    struct mt_ids *st = IDS;
    struct mt_self me;
    for (u32 i = 0; i < sizeof *st / 4u; i++)
        ((u32 *)st)[i] = 0;
    st->writer = 3;                                          /* Wishes (MTSP's writer numbers) */
    st->version = mt112_self(&me) ? 0u : (u32)me.id[4] << 24 | (u32)me.id[5] << 16 | (u32)me.id[6] << 8 | me.id[7];
    st->pool_n = SMP_ALL;
    st->note_slot = st->sp_slot = st->sp_redo = st->sp_last = st->x_slot = -1;
    smp_uin_init();
    up = 1;
}

/* -- for lib.c (an import's identity) and stock's saver task ------------------------------------------------------ */

void smp_id_lib_put(int k, u32 hash)
{
    if (up)
        mt_ids_lib_put(&host, IDS, k, hash);
}

void smp_sp_note(u32 slot)
{
    if (up)
        IDS->note_slot = (int)slot;
}

/* -- for the stored analysis (peaks.c, DN2Y): the identities its records are keyed by ---------------------------- */

/* pool slot K's identity -> 1 known (*HASH, 0: none), 0 not yet, -1 an empty slot; library entry K's -> 1 held, 0 not
 * yet, -1 none. Wishes' own engine only (SV_OWN): the services' table has no such entry, so without it: not yet */
int smp_id_pool_hash(int k, u32 *hash)
{
#ifdef MT_SV_OWN
    return up ? mt_ids_pool_hash(&host, IDS, k, hash) : 0;
#else
    (void)k; (void)hash;
    return 0;
#endif
}

int smp_id_lib_hash(int k, u32 *hash)
{
#ifdef MT_SV_OWN
    return up ? mt_ids_lib_hash(&host, IDS, k, hash) : 0;
#else
    (void)k; (void)hash;
    return 0;
#endif
}

int smp_id_ready(void) { return up && IDS->id_state == 1; }

/* -- USED IN (smp_page.c draws it, rec.c's keys) ------------------------------------------------------------------ */

/* the state USED IN's page reads -> 0 before the first poll */
struct mt_ids *smp_uin_ids(void) { return up ? IDS : 0; }

void smp_uin_start(int libk)
{
    if (up && NEED(&use_usedin))
        mt_ids_uin_start(&host, IDS, libk);
}

void smp_uin_stop(void) { IDS->uin_state = 0; }

/* the I-th project listed (0..found-1) -> its slot, or -1 */
int smp_uin_slot(int i) { return mt_ids_uin_slot(IDS, i); }

const char *smp_uin_name(int slot) { return (const char *)IDS + MT_IDS_UNAME + 17 * slot; }

/* -- the UI loop (link.c's poll, every pass) ---------------------------------------------------------------------- */
void smp_id_poll(void)
{
    if (!up)
        set_up();
    if (IDS->note_slot >= 0 && !NEED(&use_sidecar))
        IDS->note_slot = -1;                                 /* a SAVE, no services: told, nothing written */
    mt_ids_poll(&host, IDS);
    smp_uin_poll(&io, IDS);                                  /* 2026-12-25: who uses what, for the link (usedin.c) */
}
