/* 2026-11-26: ERASE ALL MOD DATA and REMOVE FIRMWARE, beside ERASE MOD DATA (erase.c, the same driver: its TRIM calls
 * of at most 2,048 sectors, its busy waits and tries again, its read-back; the User's decision C13 of 2026-11-25,
 * docs/design/multitone/shared-data-plan.md sections 8 and 14).
 *
 *   ERASE MOD DATA        (mode 0, erase.c)  Wishes' own formats and sections, as before.
 *   ERASE ALL MOD DATA    (mode 1)           every firmware's: every +Drive range of every registry line but stock's,
 *                                            less Multitone's root, stamps and slots, and Wishes' move record
 *                                            (dnfw.multitone.mtfw.erase_all, compiled in as MT_ERASE_ALL); the
 *                                            library's part to its ceiling. Wishes' own header jobs run first (each
 *                                            part reads as empty after the first few calls, as ERASE MOD DATA), then
 *                                            the registered spans whole. Every writer of ours is locked until power-off.
 *   REMOVE FIRMWARE n     (mode 2)           Multitone's slot n (1..63) forgotten as the 7D 03 FORGET does (its header
 *                                            zeroed, the root's pick cleared when it was n: the root stays consistent),
 *                                            then its 16,384 sectors erased and read back. Never the slot this
 *                                            firmware was booted from; nothing of ours is locked (Wishes' data is not
 *                                            touched), and it may be asked again without a restart.
 *
 * FORGET itself is Multitone's (csrc/multitone/guestrx.c on the stage-1 line): this file calls mt_forget(slot) and
 * mt_booted_slot(), which that line provides; a build without them (no Multitone receiver) refuses REMOVE FIRMWARE
 * (error 7) and touches nothing.
 *
 * Every TRIM still passes erase.c's er_inside, here widened per mode: mode 1 inside one resolved span (never below
 * the floor, never past the device), mode 2 inside the chosen slot's part only (never part 0, the root). */

typedef unsigned int u32;
typedef unsigned char u8;
#define D_ __attribute__((section(".data")))

#ifndef MT_ERASE_ALL
#error "MT_ERASE_ALL: dnfw.multitone.mtfw.erase_all_initializer(), passed by dnfw.waverider.cpage"
#endif

#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)

#define MT_PART0 0x4D8000u                      /* Multitone's range: part 0 the root and the stamps (s1.h MT1_DRV_BASE) */
#define MT_PART 0x4000u                         /* .. 8 MiB a part (MT1_DRV_PART) */
#define MT_PARTS 64u                            /* .. parts 1..63 the slots (MT_SLOTS) */
#define MT_RANGE_END 0x5D8000u
#define STOCK_STORE_END 0x458000u
#define ALL_FLOOR 0x5D8000u                     /* erase.c's ER_FLOOR: no span of ERASE ALL MOD DATA starts below */
#define SPREAD 64u

_Static_assert(MT_PART0 + MT_PARTS * MT_PART == MT_RANGE_END && MT_PART0 >= STOCK_STORE_END,
               "Multitone's 64 parts above stock's store, below the cells");

static const u32 all_spans[] = MT_ERASE_ALL;     /* (lo base, lo offset, hi base, hi offset) a span; hi excluded */
#define ALL_N (sizeof all_spans / sizeof all_spans[0] / 4u)
_Static_assert(sizeof all_spans % 16u == 0 && ALL_N >= 1u && ALL_N <= 16u, "ERASE ALL MOD DATA's spans: 1..16");

extern u32 mt_forget(u32 slot) __attribute__((weak));       /* Multitone's FORGET (guestrx.c): 0 done */
extern u32 mt_booted_slot(void) __attribute__((weak));      /* the slot this firmware was booted from, 0 none */
extern u32 smp_lib_ceil(void);
/* through these (their addresses, 0 when the build has no Multitone receiver), so a check can point them at a stub */
u32 (*smp_er_forget)(u32 slot) D_ = mt_forget;
u32 (*smp_er_booted)(void) D_ = mt_booted_slot;

int smp_er_mode D_ = 0;                         /* 0 ERASE MOD DATA, 1 ERASE ALL MOD DATA, 2 REMOVE FIRMWARE */
u32 smp_er_slot D_ = 0;                         /* REMOVE FIRMWARE's slot */
u32 smp_er_all_n D_ = ALL_N;                    /* (the gate reads it) */
u32 smp_er_req_slot D_ = 0;                     /* link 71's slot, for erase.c's poll */

/* a span's sector: BASE 0 absolute, 1 the library's ceiling, 2 the device's size (its last sector + 1) */
static u32 at(u32 base, u32 off)
{
    return (base == 1u ? smp_lib_ceil() : base == 2u ? BLK_SECTORS : 0u) + off;
}

static void span(u32 i, u32 *a, u32 *b)
{
    const u32 *s = all_spans + 4u * i;
    u32 dev = BLK_SECTORS;
    *a = at(s[0], s[1]);
    *b = at(s[2], s[3]);
    if (*b > dev)
        *b = dev;
    if (*a < ALL_FLOOR || *a > *b)
        *a = *b;                                /* (never below the floor: an empty span) */
}

u32 er_x_slot_sector(u32 n)
{
    return MT_PART0 + n * MT_PART;
}

/* the number of jobs in this mode (OWN: erase.c's) */
int er_x_njobs(int own)
{
    return smp_er_mode == 2 ? 1 : smp_er_mode == 1 ? own + (int)ALL_N : own;
}

/* job J in this mode -> 1 and [a, b) when it is this file's, 0 when erase.c's own; in mode 1 erase.c's bulk jobs
 * (the pool's frames, the cells, the library's frames: the spans cover them) are left empty */
int er_x_job(int j, int own, u32 *a, u32 *b)
{
    if (smp_er_mode == 2) {
        *a = er_x_slot_sector(smp_er_slot);
        *b = *a + MT_PART;
        return 1;
    }
    if (smp_er_mode == 1 && j >= own) {
        span((u32)(j - own), a, b);
        return 1;
    }
    if (smp_er_mode == 1 && (j == 8 || j == 11 || j == 14)) {
        *a = *b = 0x5D8000u;
        return 1;
    }
    return 0;
}

/* -> -1: erase.c decides (mode 0); else 1 when [s, s + n) may be erased in this mode, 0 not */
int er_x_inside(u32 s, u32 n)
{
    u32 dev = BLK_SECTORS, a, b;
    if (smp_er_mode == 0)
        return -1;
    if (!BLK_READY || n == 0 || n > 2048u || s >= dev || n > dev - s)
        return 0;
    if (smp_er_mode == 2) {
        a = er_x_slot_sector(smp_er_slot);
        return smp_er_slot >= 1u && smp_er_slot < MT_PARTS && s >= a && s + n <= a + MT_PART;
    }
    if (s < ALL_FLOOR)
        return 0;
    for (u32 i = 0; i < ALL_N; i++) {
        span(i, &a, &b);
        if (s >= a && s + n <= b)
            return 1;
    }
    return 0;
}

/* the read-back's count in this mode (OWN: erase.c's) */
u32 er_x_nchecks(u32 own)
{
    return smp_er_mode == 2 ? SPREAD : smp_er_mode == 1 ? own + ALL_N * SPREAD : own;
}

/* check K -> 1 and its sector when it is this file's (a span's, or the slot's: SPREAD along it, the first and the
 * last among them), 0 when erase.c's own */
int er_x_check(u32 k, u32 own, u32 *sector)
{
    u32 a, b, i;
    if (smp_er_mode == 2) {
        a = er_x_slot_sector(smp_er_slot);
        b = a + MT_PART;
        i = k;
    } else if (smp_er_mode == 1 && k >= own) {
        span((k - own) / SPREAD, &a, &b);
        i = (k - own) % SPREAD;
    } else {
        return 0;
    }
    if (b <= a) {
        *sector = a;
        return 1;
    }
    u32 n = b - a - 1u;
    *sector = a + (n / (SPREAD - 1u)) * i + (n % (SPREAD - 1u)) * i / (SPREAD - 1u);
    return 1;
}

/* ERASE ALL MOD DATA (1) or REMOVE FIRMWARE SLOT (2): -> 0 started, -1 refused (smp_er_err says why: 7 no Multitone
 * in this build, 8 not a slot, 9 the slot this firmware runs from, 10 FORGET failed; 5 the +Drive not up) */
int smp_er_start_mode(int mode, u32 slot)
{
    extern int smp_er_state, smp_er_err, smp_er_lock;
    extern int er_begin(int lock), er_start_as(int mode);
    if (smp_er_state == 1 || smp_er_state == 2)
        return -1;
    if (mode == 1) {
        if (smp_er_state == 3 && smp_er_mode == 2 && !smp_er_lock)
            smp_er_state = 0;                   /* a REMOVE FIRMWARE done: ERASE ALL may follow */
        return er_start_as(1);
    }
    if (mode != 2 || smp_er_lock)
        return -1;                              /* (an ERASE MOD DATA done: restart first) */
    smp_er_err = 0;
    if (!smp_er_forget)
        smp_er_err = 7;
    else if (slot < 1u || slot >= MT_PARTS)
        smp_er_err = 8;
    else if (smp_er_booted && smp_er_booted() == slot)
        smp_er_err = 9;
    else if (!BLK_READY || BLK_SECTORS < MT_RANGE_END)
        smp_er_err = 5;
    if (smp_er_err) {
        smp_er_mode = 2;
        smp_er_slot = slot;
        smp_er_state = 4;
        return -1;
    }
    smp_er_mode = 2;
    smp_er_slot = slot;
    if (smp_er_forget(slot) != 0) {                 /* FORGET first: never booted again, the root's pick cleared */
        smp_er_err = 10;
        smp_er_state = 4;
        return -1;
    }
    return er_begin(0);
}

/* -- the +DRIVE menu's three rows (rec.c's keys, smp_page.c's screens) -- */
#define BLK_READ ((int (*)(u32, u32, void *))0x4012C87Au)
#define MT_MAGIC_SLOT 0x4D54534Cu               /* 'MTSL' (s1.h) */
#define FW_NAME 13u
int smp_er_pick D_ = 0;                         /* the row: 0 ERASE MOD DATA, 1 ERASE ALL MOD DATA, 2 REMOVE FIRMWARE */
u32 smp_er_fw D_ = 0;                           /* REMOVE FIRMWARE's slot as chosen (0: none found) */
static u8 fw_used[MT_PARTS] D_ = {0};
static char fw_name[MT_PARTS][FW_NAME] D_ = {{0}};
#ifdef WR_SEC_ERASEALL                                  /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC, 2026-12-12) */
static u8 *const fw_sec = (u8 *)WR_SEC_ERASEALL;
#else
static u8 fw_sec[512] __attribute__((section(".data"), aligned(16)));
#endif

/* every slot's header read once the row is first chosen (63 sector reads): which hold a firmware, and its name */
void smp_er_fw_scan(void)
{
    smp_er_fw = 0;
    for (u32 n = 1; n < MT_PARTS; n++) {
        fw_used[n] = 0;
        fw_name[n][0] = 0;
        if (!BLK_READY || BLK_SECTORS < MT_RANGE_END || BLK_READ(er_x_slot_sector(n), 512u, fw_sec) != 0)
            continue;
        u32 m = (u32)fw_sec[0] << 24 | (u32)fw_sec[1] << 16 | (u32)fw_sec[2] << 8 | fw_sec[3];
        if (m != MT_MAGIC_SLOT)
            continue;
        fw_used[n] = 1;
        u32 k = 0;
        for (; k < FW_NAME - 1u && fw_sec[24u + k] >= 0x20u && fw_sec[24u + k] < 0x7Fu; k++) {
            char c = (char)fw_sec[24u + k];
            fw_name[n][k] = c >= 'a' && c <= 'z' ? (char)(c - 'a' + 'A') : c;
        }
        fw_name[n][k] = 0;
        if (!smp_er_fw)
            smp_er_fw = n;
    }
}

/* the next (D > 0) or the previous firmware slot */
void smp_er_fw_step(int d)
{
    u32 n = smp_er_fw;
    for (u32 k = 1; k < MT_PARTS; k++) {
        n = d > 0 ? (n % (MT_PARTS - 1u)) + 1u : (n <= 1u ? MT_PARTS - 1u : n - 1u);
        if (fw_used[n]) {
            smp_er_fw = n;
            return;
        }
    }
}

const char *smp_er_fw_name(void)
{
    return smp_er_fw && smp_er_fw < MT_PARTS ? fw_name[smp_er_fw] : "";
}
