/* v0.39: ERASE MOD DATA (docs/design/system/erase-mod-data.md; owner-approved 2026-11-02); since 2026-12-10 ERASE THIS
 * FIRMWARE'S DATA (the User's rule of 2026-11-27: a firmware erases only its own data; never the samples, never another
 * firmware's data, never a slot; docs/design/multitone/erase-split.md).
 *
 * Erases exactly the mod's own +Drive regions (docs/research/coldfire/memory-map.md's +Drive table) with the
 * eMMC's erase command, the stock block driver's TRIM (0x4012c792(sector, count): CMD35
 * start, CMD36 end, CMD38 argument 1), in calls of 2,048 sectors (1 MiB) as stock's FORMAT
 * +DRIVE makes them (0x4012f6ac): the call size proven on every unit. Then reads back every
 * header sector and a sampled set across every range: each must read as erased (all 0x00 or
 * all 0xFF, the card's ERASED_MEM_CONT).
 *
 *   the bank lists (pools.c, v0.65)    0x5E0000 .. 0x5EE7FF, 0x5F0000 .. 0x5FE7FF (v0.65.1: ours)
 *   the pool image (link.c)            0x600000 .. 0x6C8000   (header 0x600000)
 *   the per-project lists (pools.c)    0x6D0000 .. 0x6E02FF   (superblocks 0x6D0000/1)
 *   the microtuning records (tune.c)   0x6E0400 .. 0x6E04FF   (DN2T; 2026-12-10: missed until then)
 *   the PERFORM records (perf.c)       0x6E0500 .. 0x6E05FF   (DN2P; 2026-12-10: missed until then)
 *   the inserts' records (store.c)     0x5FF000 .. 0x5FF101   (DN2I; not their move mark 0x5FF102)
 *   the DSP program's copy (lzma7cache.c) 0x5FF200 .. 0x5FFA00 (DN7C: decoded once; a boot after the
 *                                      erase decodes and writes it again)
 *   SAFE MODE's record, stock's DSP    0x5FFB00, 0x5EE800 .. 0x5EF000 (DN2B-SM, DN7S)
 *   the wishes record's cells          0x5D8000 .. 0x5EE7FF   (DN2W, csrc/wishes/store.c: kept when a cell holds
 *                                      another firmware's section)
 *   a recalled project (unsaved.c)     0x5EF200 .. 0x5EFA01   (DN2R, 2026-12-18)
 *   the stored analysis (peaks.c)      0x5F0000 .. 0x5FC000   (DN2Y, 2.1: its header first; made again after)
 *   the settings sectors (jump.c)      0x6FF000, 0x5FFD00     (DN2S, WSET)
 *   (never the move record 0x5FFC00 nor the inserts' move mark 0x5FF102: a move would run again)
 *   (not the library: shared, the samples; 2026-11-28 only Multitone's SAMPLES erase names it, at power-on)
 *
 * Nothing below 0x5E0000 is ever named (0x600000 until v0.65.1): the stock store (below 0x458000) and the factory
 * buffer (0x458000 .. 0x5D7FFF) are below every region, which the static asserts tie to the
 * other files' constants, and every call passes er_guard (the assertion): a range outside
 * the four regions, or past the device, is refused before the driver is called and the
 * erase stops there.
 *
 * Order (power loss at any point boots safely; docs/design/system/erase-mod-data.md): every header first
 * -- the pool's, the lists' region (its superblocks and every list's header), the settings,
 * the library's superblock, index and folders -- so after the first few calls each part
 * already reads as empty to its own boot code (each treats a missing or invalid header as
 * empty); then the bulk (the pool's frames, the library's frames).
 *
 * From the first call on, smp_er_lock is set and stays set until power-off: every writer of
 * ours (link.c image_write / header_write, pools.c pl_wr, lib.c lib_wr, jump.c's settings)
 * refuses, so nothing in RAM is written back over the erased regions. The screen then asks
 * for a restart: the mod comes up as on a fresh install.
 *
 * Started from the browser's top (rec.c: +DRIVE, RIGHT, ERASE MOD DATA, two questions) or by
 * link command 28 (link.c); stepped from the UI loop (page.c's wr_poll) about 40 ms a pass.
 *
 * v0.40 (a unit's report: "TRIM ERROR AT 817905", then further on a second try): the stock
 * TRIM returns non-zero only when one of CMD35/36/38 got no answer (its ISR 0x4012bc7e sets -1
 * on the controller's command timeout, CTOE, and on nothing else), and a card answers no
 * CMD35 while it is still programming the previous erase. Stock's own wait for that (0x4012c80c:
 * the DAT0 edge interrupt armed BEFORE DAT0 is tested) leaves a stale post when DAT0 rises in
 * between -- likely after a short TRIM of an unmapped range -- and the next TRIM's wait then
 * returns at once with the card still busy. So before every call we read the eSDHC's present
 * state (PRSSTAT, read-only, as 0x4012c824 does) and call only when the card is idle: DAT0 high,
 * no command or data inhibit. A call that still fails is tried again after a pause (ER_TRIES in
 * all), as is a verify read; a failure leaves the place it stopped, and asking again (without a
 * restart) carries on from there. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#define D_ __attribute__((section(".data")))

#if !defined(POOL_BYTES)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif

#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)          /* (sector, bytes, buf) -> 0 ok */
#define BLK_TRIM  ((int (*)(u32, u32))0x4012C792u)                  /* (sector, count) -> 0 ok: CMD35/36/38(1) */
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)
#define FRAMES_NOW (*(volatile u32 *)0x4058F8D4u)                   /* 1,500 a second */
/* v0.40: the eSDHC's present state (MCF5441x PRSSTAT): bit 24 DAT0's level (low: the card is
 * busy), bit 1 CDIHB, bit 0 CIHB. Only ever read (stock's TRIM tests the same bit 24) */
#define SD_PRSSTAT (*(volatile u32 *)0xFC0CC024u)
#define SD_IDLE(p) (((p) & (1u << 24)) && !((p) & 3u))
/* the EXT_CSD as the driver read it at power-on (docs/research/storage/drive-storage-research.md: byte-swapped
 * per word; SEC_COUNT, byte 212, at 0x4e6f11d4 in 1.11), for the status only.
 * OS 1.12: the driver's buffers moved +0x8000 (0x4e6f11d4 -> 0x4e6f91d4, 2 sites each image) */
#define EXT_CSD 0x4E6F9100u
#define CSD_BYTE(b) (*(volatile u8 *)(EXT_CSD + ((u32)(b) & ~3u) + (3u - ((u32)(b) & 3u))))

/* the regions, as the files that own them define them */
#define STOCK_STORE_END 0x458000u                                   /* the stock store ends below */
#define FACTORY_END 0x5D8000u                                       /* the factory buffer 0x458000..0x5D7FFF */
#define ER_FLOOR 0x5D8000u                                          /* nothing below is ever named (v0.69.2: the wishes record; 0x5E0000, 0x600000 before) */
#define POOL_SECTOR 0x600000u                                       /* link.c STORE_SECTOR */
#define POOL_STORE_END (0x600000u + 1u + POOL_BYTES / 512u)         /* link.c: its image ends below */
#define PL_SB 0x6D0000u                                             /* pools.c */
#define PL_END (0x6D0100u + 2u * 129u * 256u)
#define SET_SECTOR 0x6FF000u                                        /* jump.c */
#define BL_A 0x6E0600u                                              /* v0.65, pools.c: the bank lists (v0.69.2: upstream's place again), */
#define BL_A_END (BL_A + 2u * 64u * 464u)                           /* projects 0..63 */
#define BL_B 0x6F0800u                                              /* .. and 64..127 */
#define BL_B_END (BL_B + 2u * 64u * 464u)
#define LIB_SECTOR 0x700000u                                        /* lib.c */
#define LIB_HI_AT 0x6FF800u                                         /* v0.43, lib.c: folders 64..127, 2026-12-25: 128..223 */
#define LIB_HI_END (0x6FF808u + 1u + 6u)
#define LIB_X_AT 0x6F0000u                                          /* v0.45, lib.c: entries 2,048..16,383 */
#define LIB_X_END (LIB_X_AT + 1u + 1792u)
#define LIB_DATA (LIB_SECTOR + 1u + 256u + 4u)                      /* lib.c: superblock, index, folders */
#define INS_AT 0x5FF000u                                            /* 2026-11-11, inserts/store.c INS_BASE (2026-11-22: here) */
#define INS_END (INS_AT + 2u * 129u)                                /* store.c INS_END: 129 records x 2 copies */
#define SB_AT 0x5FFB00u                                             /* 2026-11-21, SAFE MODE's boot record (v0.69.2: dmove.h DM_SAFE_NEW) */
#define SB_END (SB_AT + 1u)
#define DN7C_AT 0x5FF200u                                           /* 2026-11-11, the DSP program's copy (v0.69.2: dmove.h DM_DSP_NEW) */
#define DN7C_END (DN7C_AT + 1u + 2048u)                             /* lzma7cache.c C_END: header + 1 MiB */
#define S7_AT 0x5EE800u                                             /* 2026-11-22, stock's DSP program for SAFE MODE (safemode/stock7.h S7_HDR) */
#define S7_AT_END (S7_AT + 1u + 2048u)                              /* stock7.h S7_END: its header first */
#define WISH_AT 0x5D8000u                                           /* csrc/wishes/store.c CELL0 (v0.69.2: here, 92,160 cells) */
#define WISH_END (WISH_AT + 92160u)
#define WSET_AT 0x5FFD00u                                           /* 2026-11-25: Wishes' own settings (jump.c WSET) */
#define TUNE_AT 0x6E0400u                                           /* 2026-12-10: the microtuning records (DN2T, dmove.h DM_TUNE_NEW) */
#define TUNE_END (TUNE_AT + 256u)                                   /* 2 copies x 128 projects (tune.c) */
#define PERF_AT 0x6E0500u                                           /* 2026-12-10: the PERFORM records (DN2P, perf.c PF_AT) */
#define PERF_END (PERF_AT + 256u)                                   /* perf.c PF_END */
#define RCL_AT 0x5EF200u                                            /* 2026-12-18: a recalled project in no slot (DN2R, recall/unsaved.c AT) */
#define RCL_END (RCL_AT + 2u + 2048u)                               /* unsaved.c END: two headers, two places of 512 KB */
#define PK_AT 0x5F0000u                                             /* 2.1: the stored analysis (DN2Y, peaks.c PK_AT) */
#define PK_END (PK_AT + 1u + 3u * 16384u)                           /* peaks.c PK_END: the header, 16,384 x 3 sectors */
#define ER_CHUNK 2048u                                              /* stock FORMAT's call */
#define ER_TRIES 5u                     /* v0.40: a call (TRIM or a verify read) tried at most 5 times */
#define ER_PAUSE_FR 300u                /* 200 ms between tries (or ER_PAUSE_PASSES passes ... */
#define ER_PAUSE_PASSES 8u              /* ... when the frame counter is not running) */
#define ER_BUSY_FR 15000u               /* the card busy 10 s on end: CARD BUSY (or ... */
#define ER_BUSY_PASSES 250u             /* ... 250 passes when the frame counter is not running) */
#define ER_SPIN 4000u                   /* PRSSTAT reads in one pass before it waits for the next */

_Static_assert(ER_FLOOR >= FACTORY_END && FACTORY_END > STOCK_STORE_END, "nothing stock at or above the floor");
_Static_assert(POOL_SECTOR >= ER_FLOOR, "the pool image lies above the floor");
_Static_assert(POOL_STORE_END == 0x6C8001u, "the pool image ends at 0x6C8000 (docs/research/coldfire/memory-map.md)");
_Static_assert(PL_SB >= POOL_STORE_END && PL_END == 0x6E0300u, "the lists: 0x6D0000..0x6E02FF");
_Static_assert(SET_SECTOR >= PL_END && SET_SECTOR < LIB_SECTOR, "the settings sector between the lists and the library");
_Static_assert(LIB_HI_AT > SET_SECTOR && LIB_HI_END <= LIB_SECTOR, "v0.43: folders 64..127 between the settings and the library");
_Static_assert(LIB_X_AT >= PL_END && LIB_X_END <= SET_SECTOR, "v0.45: the library's extension between the lists and the settings");
_Static_assert(LIB_SECTOR > SET_SECTOR && LIB_DATA == 0x700105u, "the library's headers: 0x700000..0x700104");
_Static_assert(WISH_AT >= FACTORY_END && WISH_AT >= ER_FLOOR && WISH_END == 0x5EE800u, "v0.69.2: the wishes record's cells past the factory buffer");
_Static_assert(INS_AT >= WISH_END && INS_END == 0x5FF102u && DN7C_AT > INS_END && DN7C_END <= SB_AT && SB_END < POOL_SECTOR,
               "v0.69.2: the inserts' records (their mark at INS_END), the DSP program's copy, SAFE MODE's record: below the pool image (the move record 0x5FFC00 is never erased)");
_Static_assert(S7_AT >= WISH_END && S7_AT_END <= 0x5F0000u && S7_AT_END <= INS_AT,
               "2026-11-22: stock's DSP program between the wishes record and the old bank lists B");
_Static_assert(PK_AT >= RCL_END && PK_END <= 0x5FE800u && PK_END <= INS_AT, "2.1: the stored analysis, in the bank lists' old place");
_Static_assert(RCL_AT >= S7_AT_END + 0x1FFu && RCL_END <= 0x5F0000u,
               "2026-12-18: the recalled project's, past the sample identities (DN2H), below the old bank lists B");
_Static_assert(BL_A >= 0x6E0500u && BL_A_END <= LIB_X_AT && BL_B >= LIB_X_END && BL_B_END <= SET_SECTOR,
               "v0.69.2: the bank lists at upstream's places, around the library's extension");
_Static_assert(TUNE_AT >= PL_END && TUNE_END == PERF_AT && PERF_END == BL_A,
               "2026-12-10: the tunings and PERFORM between the lists and the bank lists (DN2T, DN2P)");

/* 2026-11-25, Multitone's erase rule (spec/data-rule.md 4; the User): ERASE MOD DATA erases this firmware's formats
 * and sections only. The cells (DN2W) are the kernel's, shared: a record there may hold another firmware's section,
 * so they are read first, and erased only when none does (the kernel's own section, 1, and ours, 3, are this
 * firmware's to erase); otherwise they are kept for ERASE ALL MOD DATA and smp_er_kept_cells says so. The library
 * is erased up to its ceiling (lib.c): the device's top is the registered ranges'. */
extern u32 smp_lib_ceil(void);                  /* lib.c */
int smp_er_kept_cells D_ = 0;                   /* the cells hold another firmware's sections: not erased */
static u32 er_scan D_ = 0;                      /* the cells read so far (job 8's look before it erases) */
int smp_er_lock D_ = 0;                 /* set at the first erase call; every writer of ours refuses */
int smp_er_req D_ = 0;                  /* link command 28: start at the next UI pass (2026-11-26: 2 for 70, 3 for 71) */
int smp_er_state D_ = 0;                /* 0 idle, 1 erasing, 2 verifying, 3 ERASED, 4 failed */
int smp_er_err D_ = 0;                  /* 1 guard (refused before the driver), 2 TRIM's error, 3 a read
                                         * failed, 4 a sector not erased, 5 the +Drive not up,
                                         * 6 the card stayed busy (v0.40) */
u32 smp_er_sector D_ = 0;               /* the failing sector */
u32 smp_er_value D_ = 0;                /* the driver's return, or the sector's first word */
u32 smp_er_done D_ = 0;                 /* sectors erased (of smp_er_total) */
u32 smp_er_total D_ = 0;
u32 smp_er_trims D_ = 0;                /* TRIM calls made */
u32 smp_er_reads D_ = 0;                /* sectors read back */
u32 smp_er_checks D_ = 0;               /* of smp_er_nchecks */
u32 smp_er_nchecks D_ = 0;
int smp_er_job D_ = 0;
u32 smp_er_retries D_ = 0;              /* v0.40: calls tried again (all of them) */
u32 smp_er_waits D_ = 0;                /* v0.40: passes that found the card busy */
int smp_er_resume D_ = 0;               /* v0.40: 1 or 2 (the state to go back to) after a failure
                                         * a new try may get past: asking again carries on */
static u32 er_tries D_ = 0;             /* this call's failed tries */
static u32 er_hold_fr D_ = 0, er_hold_n D_ = 0;     /* a pause or a busy wait: since (frames), passes */
static int er_hold D_ = 0;              /* 0 none, 1 a pause before a try again, 2 waiting for the card */
static u32 er_pos D_ = 0;               /* the next sector of the job */
#ifdef WR_SEC_ERASE                                  /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC, 2026-12-12) */
static u8 *const er_buf = (u8 *)WR_SEC_ERASE;
#else
static u8 er_buf[512] __attribute__((section(".data"), aligned(16)));
#endif

/* job -> [start, end) */
#define ER_JOBS 16
extern int er_x_njobs(int own), er_x_job(int j, int own, u32 *a, u32 *b), er_x_inside(u32 s, u32 n);   /* eraseall.c */
extern u32 er_x_nchecks(u32 own);
extern int er_x_check(u32 k, u32 own, u32 *sector);
extern int smp_er_mode;                         /* eraseall.c: 0 ERASE MOD DATA, 1 ERASE ALL MOD DATA, 2 REMOVE FIRMWARE */
static void er_job(int j, u32 *a, u32 *b)
{
    if (er_x_job(j, ER_JOBS, a, b))
        return;                                 /* 2026-11-26: ERASE ALL MOD DATA's spans, REMOVE FIRMWARE's slot */
    switch (j) {
    case 0: *a = POOL_SECTOR; *b = POOL_SECTOR + 1u; return;       /* the pool image's header */
    case 1: *a = PL_SB; *b = PL_END; return;                        /* the lists (superblocks first) */
    case 2: *a = SET_SECTOR; *b = SET_SECTOR + 1u; return;          /* the settings */
    case 3: *a = TUNE_AT; *b = TUNE_END; return;                    /* 2026-12-10: the microtuning records */
    case 4: *a = PERF_AT; *b = PERF_END; return;                    /* 2026-12-10: the PERFORM records */
    case 5: *a = PK_AT; *b = PK_END; return;                        /* 2.1: the stored analysis (its header first).
                                                                     * (2026-11-28 until 2.1 nothing: the library is
                                                                     * shared, the samples; only Multitone's SAMPLES
                                                                     * erase names it, stage 1, s1erase.c) */
    case 6: *a = INS_AT; *b = INS_END; return;                      /* 2026-11-11: the inserts' records */
    case 7: *a = DN7C_AT; *b = DN7C_END; return;                    /* 2026-11-11: the DSP program's copy */
    case 8: *a = WISH_AT; *b = WISH_END; return;                    /* the wishes record's cells (no header: a cell
                                                                     * erased reads as empty, alone) */
    case 9: *a = BL_A; *b = BL_A_END; return;                       /* v0.65: the bank lists (v0.65.1: their place) */
    case 10: *a = BL_B; *b = BL_B_END; return;
    case 11: *a = POOL_SECTOR + 1u; *b = POOL_STORE_END; return;    /* the pool's frames */
    case 12: *a = SB_AT; *b = SB_END; return;                       /* 2026-11-21: SAFE MODE's boot record */
    case 13: *a = S7_AT; *b = S7_AT_END; return;                    /* 2026-11-22: stock's DSP program (its header first) */
    case 14: *a = RCL_AT; *b = RCL_END; return;                     /* 2026-12-18: a recalled project in no slot */
    case 15: *a = WSET_AT; *b = WSET_AT + 1u; return;               /* 2026-11-25: Wishes' own settings */
    default: *a = *b = 0; return;                                   /* (job 14 was the library's frames: likewise) */
    }
}

/* the assertion: [s, s + n) inside exactly one of the regions, never below ER_FLOOR,
 * never past the device, at most one stock-sized call */
static int er_inside(u32 s, u32 n)
{
    u32 dev = BLK_SECTORS;
    int x = er_x_inside(s, n);                  /* 2026-11-26: the other two modes' own bounds (eraseall.c) */
    if (x >= 0)
        return x;
    if (!BLK_READY || n == 0 || n > ER_CHUNK || s < ER_FLOOR || s >= dev || n > dev - s)
        return 0;
    if (s >= POOL_SECTOR && s + n <= POOL_STORE_END)
        return 1;
    if (s >= PL_SB && s + n <= PL_END)
        return 1;
    if (s == SET_SECTOR && n == 1u)
        return 1;
    if (s >= INS_AT && s + n <= INS_END)        /* 2026-11-11: the inserts' records */
        return 1;
    if (s >= DN7C_AT && s + n <= DN7C_END)      /* 2026-11-11: the DSP program's copy */
        return 1;
    if (s >= SB_AT && s + n <= SB_END)          /* 2026-11-21: SAFE MODE's boot record */
        return 1;
    if (s >= S7_AT && s + n <= S7_AT_END)       /* 2026-11-22: stock's DSP program for SAFE MODE */
        return 1;
    if (s >= WISH_AT && s + n <= WISH_END)      /* 2026-11-11: the wishes record */
        return 1;
    if ((s >= BL_A && s + n <= BL_A_END) || (s >= BL_B && s + n <= BL_B_END))   /* v0.65 */
        return 1;
    if (s == WSET_AT && n == 1u)                /* 2026-11-25: Wishes' own settings */
        return 1;
    if (s >= RCL_AT && s + n <= RCL_END)        /* 2026-12-18: a recalled project in no slot */
        return 1;
    if (s >= PK_AT && s + n <= PK_END)          /* 2.1: the stored analysis (DN2Y) */
        return 1;
    if (s >= TUNE_AT && s + n <= PERF_END)      /* 2026-12-10: the tunings and PERFORM (DN2T, DN2P) */
        return 1;
    return 0;
}

/* -- the cells' look (2026-11-25) -- a cell holds another firmware's section? (csrc/wishes/store.c's layout: 'DN2W',
 * version 1, the record at +20 for its length at +6; byte 19 the spelling: 2 an envelope, else our fields alone) */
static u32 be16(const u8 *p) { return (u32)p[0] << 8 | p[1]; }

static int er_cell_foreign(const u8 *c)
{
    u32 len = be16(c + 6), k = 0;
    if (c[0] != 'D' || c[1] != 'N' || c[2] != '2' || c[3] != 'W' || c[4] != 1u || c[19] != 2u || len > 488u)
        return 0;                               /* not a cell, or our fields alone */
    while (k + 4u <= len) {
        u32 number = be16(c + 20u + k) & 0x3FFFu, n = be16(c + 22u + k);
        if (number != 1u && number != 3u)
            return 1;
        k += 4u + n;
    }
    return 0;
}


static void er_fail(int err, u32 sector, u32 value)
{
    /* v0.40: a TRIM or read error, or a card that stayed busy, may pass on a new try: asking
     * again carries on from this call (the headers are long gone; nothing of ours writes) */
    smp_er_resume = (err == 2 || err == 3 || err == 6) ? smp_er_state : 0;
    smp_er_err = err;
    smp_er_sector = sector;
    smp_er_value = value;
    smp_er_state = 4;
    er_hold = 0;
    er_tries = 0;
}

/* v0.40: -> 1 when the card may be given a command now. Otherwise this pass ends: a pause
 * after a failed try runs out, or the card's busy line is waited for (CARD BUSY once it has
 * been busy too long, SECTOR the call's) */
static u32 er_since(u32 *n)
{
    u32 fr = FRAMES_NOW - er_hold_fr;
    *n = er_hold_n;
    return fr;
}

static int er_ready(u32 sector)
{
    u32 n, fr;
    if (er_hold == 1) {                         /* the pause before a try again */
        fr = er_since(&n);
        er_hold_n++;
        if (fr < ER_PAUSE_FR && !(fr == 0 && n >= ER_PAUSE_PASSES))
            return 0;
        er_hold = 0;
    }
    for (u32 k = 0; k < ER_SPIN; k++)
        if (SD_IDLE(SD_PRSSTAT)) {
            er_hold = 0;
            return 1;
        }
    smp_er_waits++;
    if (er_hold != 2) {
        er_hold = 2;
        er_hold_fr = FRAMES_NOW;
        er_hold_n = 0;
        return 0;
    }
    fr = er_since(&n);
    er_hold_n++;
    if (fr >= ER_BUSY_FR || (fr == 0 && n >= ER_BUSY_PASSES))
        er_fail(6, sector, SD_PRSSTAT);
    return 0;
}

/* v0.40: a call failed (R its return): -> 1 if it is tried again after a pause, 0 if that was
 * its last try (the caller fails) */
static int er_again(void)
{
    if (++er_tries >= ER_TRIES)
        return 0;
    smp_er_retries++;
    er_hold = 1;
    er_hold_fr = FRAMES_NOW;
    er_hold_n = 0;
    return 1;
}

/* job 8 (the cells) before it erases: read every cell, a few hundred a pass -> 1 the look is done, 0 not yet */
static int er_scan_cells(u32 t0, int *calls)
{
    while (er_scan < WISH_END - WISH_AT && (int)(FRAMES_NOW - t0) < 60 && *calls < 256) {
        u32 s = WISH_AT + er_scan;
        if (!er_ready(s))
            return 0;
        int r = BLK_READ(s, 512u, er_buf);
        (*calls)++;
        if (r != 0) {
            if (!er_again())
                er_fail(3, s, (u32)r);
            return 0;
        }
        er_tries = 0;
        if (er_cell_foreign(er_buf)) {
            smp_er_kept_cells = 1;              /* another firmware's: the cells stay for ERASE ALL MOD DATA */
            er_scan = WISH_END - WISH_AT;
            break;
        }
        er_scan++;
    }
    return er_scan >= WISH_END - WISH_AT;
}

static int er_trim(u32 s, u32 n)
{
    if (!er_inside(s, n)) {
        er_fail(1, s, n);
        return -1;
    }
    smp_er_trims++;
    int r = BLK_TRIM(s, n);
    if (r != 0) {
        if (!er_again())
            er_fail(2, s, (u32)r);
        return -1;                              /* (tried again on a later pass, or failed) */
    }
    er_tries = 0;
    return 0;
}

/* the verify's list: K -> a sector. Every header sector first (the pool's; the lists'
 * superblocks and each list copy's header; the settings; the library's superblock, index,
 * folders), then 64 a range spread over it, its first and last among them (the pool's frames, the
 * lists, 2026-11-11 the inserts' records, the DSP program's copy: its header first, the wishes record's cells;
 * 2026-12-10 the tunings and PERFORM) */
#define ER_SPREAD 64u
static u32 er_nhead(void) { return 1u + 2u + 2u * 129u + 1u + 1u + 1u; }   /* 2026-11-28: no library headers; 2.1: + DN2Y's */
#define ER_SPANS_CHECKED 13u                     /* the spread ranges (spread_job) */

static u32 er_check_sector(u32 k)
{
    u32 h = er_nhead(), xs;
    if (er_x_check(k, h + ER_SPANS_CHECKED * ER_SPREAD, &xs))
        return xs;                              /* 2026-11-26: a span's or the slot's (eraseall.c) */
    if (k == 0)
        return POOL_SECTOR;
    if (k <= 2)
        return PL_SB + (k - 1u);
    if (k < 3u + 258u)
        return 0x6D0100u + 256u * (k - 3u);
    if (k == 3u + 258u)
        return SET_SECTOR;
    if (k == 3u + 259u)
        return WSET_AT;                         /* 2026-11-25 */
    if (k == 3u + 260u)
        return PK_AT;                           /* 2.1: the stored analysis' header */
    k -= h;
    u32 j = k / ER_SPREAD, i = k % ER_SPREAD, a, b;
    static const u8 spread_job[ER_SPANS_CHECKED] = {11, 1, 6, 7, 8, 9, 10, 12, 13, 3, 4, 14, 5};   /* (2026-11-28: not 14) */   /* (WSET: a header, er_check_sector) */   /* the pool's frames, the lists, the library,
                                                                  * the inserts, the DSP program's copy, the wishes,
                                                                  * v0.65 the bank lists */
    er_job(spread_job[j < ER_SPANS_CHECKED ? j : ER_SPANS_CHECKED - 1u], &a, &b);   /* (2026-11-21: + SAFE MODE's one sector; 2026-11-22: + stock's
                                                     * DSP program) */
    if (b <= a)
        return a;
    u32 span = b - a - 1u;
    /* i of 63 along the range, nudged off the 1 MiB grid by a little (never past its end) */
    u32 at = a + (span / (ER_SPREAD - 1u)) * i + (span % (ER_SPREAD - 1u)) * i / (ER_SPREAD - 1u);   /* (32-bit) */
    u32 nudge = (i * 2654435761u >> 20) & 1023u;
    return (i == 0 || i == ER_SPREAD - 1u || at + nudge >= b) ? at : at + nudge;
}

static int er_erased(const u8 *p)
{
    u8 v = p[0];
    if (v != 0x00 && v != 0xFF)
        return 0;
    for (int k = 1; k < 512; k++)
        if (p[k] != v)
            return 0;
    return 1;
}

extern int smp_overlay_dirty;

int er_begin(int lock);
/* MODE 0 ERASE MOD DATA (this file, link command 28), 1 ERASE ALL MOD DATA (eraseall.c): a failure a new try may get
 * past carries on in the mode it failed in, whichever is asked */
int er_start_as(int mode)
{
    if (smp_er_state == 3 && smp_er_mode == 2 && !smp_er_lock)
        smp_er_state = 0;                       /* 2026-11-26: a REMOVE FIRMWARE done locks nothing */
    if (smp_er_state == 1 || smp_er_state == 2 || smp_er_state == 3)
        return -1;                              /* under way, or done: restart first */
    if (smp_er_resume && smp_er_lock && BLK_READY) {
        /* v0.40: asked again after a failure a new try may get past: on from the call that
         * failed (the erase's place and counts kept; it reads every check again from there) */
        smp_er_state = smp_er_resume;
        smp_er_resume = 0;
        smp_er_err = 0;
        er_hold = 0;
        er_tries = 0;
        smp_overlay_dirty = 1;
        return 0;
    }
    smp_er_resume = 0;
    smp_er_mode = mode;
    return er_begin(1);
}

int smp_er_start(void)
{
    return er_start_as(0);
}

/* the erase's start in any mode (eraseall.c: REMOVE FIRMWARE locks nothing, LOCK 0) */
int er_begin(int lock)
{
    if (!BLK_READY || BLK_SECTORS <= LIB_DATA) {
        er_fail(5, 0, BLK_SECTORS);
        return -1;
    }
    extern void rec_halt(void), smp_lib_preview_stop(void);
    if (lock) {
        smp_er_lock = 1;                        /* from here on nothing of ours writes */
        rec_halt();                             /* a recording stops (its take is not kept) */
        smp_lib_preview_stop();
    }
    smp_er_err = 0;
    smp_er_sector = smp_er_value = 0;
    smp_er_done = smp_er_trims = smp_er_reads = smp_er_checks = 0;
    smp_er_retries = smp_er_waits = 0;
    er_hold = 0;
    er_tries = 0;
    smp_er_total = 0;
    smp_er_kept_cells = 0;
    er_scan = 0;
    for (int j = 0; j < er_x_njobs(ER_JOBS); j++) {
        u32 a, b;
        er_job(j, &a, &b);
        smp_er_total += b - a;
    }
    smp_er_nchecks = er_x_nchecks(er_nhead() + ER_SPANS_CHECKED * ER_SPREAD);     /* (v0.65: and the two bank-list ranges) */
    u32 end;
    smp_er_job = 0;
    er_job(0, &er_pos, &end);
    smp_er_state = 1;
    smp_overlay_dirty = 1;
    return 0;
}

/* from the UI loop (page.c's wr_poll), every pass: about 40 ms of work */
void smp_er_poll(void)
{
    if (smp_er_req) {
        extern int smp_er_start_mode(int mode, u32 slot);
        extern u32 smp_er_req_slot;
        int m = smp_er_req;
        smp_er_req = 0;
        if (m == 1)
            smp_er_start();
        else                                    /* 2026-11-26: link 70 (2) ERASE ALL MOD DATA, 71 (3) REMOVE FIRMWARE */
            smp_er_start_mode(m - 1, smp_er_req_slot);
    }
    if (smp_er_state != 1 && smp_er_state != 2)
        return;
    u32 t0 = FRAMES_NOW;
    int calls = 0;
    smp_overlay_dirty = 1;                      /* the progress redrawn */
    while (smp_er_state == 1 && (int)(FRAMES_NOW - t0) < 60 && calls < 256) {
        u32 a, b;
        er_job(smp_er_job, &a, &b);
        if (er_pos < a)
            er_pos = a;
        if (er_pos >= b) {
            if (++smp_er_job >= er_x_njobs(ER_JOBS)) {
                smp_er_state = 2;               /* all erased: read back */
                break;
            }
            er_job(smp_er_job, &er_pos, &b);
            continue;
        }
        if (smp_er_job == 8 && smp_er_mode == 0 && !er_scan_cells(t0, &calls))
            return;                             /* 2026-11-25: the cells read first (next pass goes on) */
        if (smp_er_job == 8 && smp_er_kept_cells) {
            smp_er_done += b - er_pos;          /* kept: counted as done, never erased */
            er_pos = b;
            continue;
        }
        u32 n = b - er_pos > ER_CHUNK ? ER_CHUNK : b - er_pos;
        if (!er_ready(er_pos))
            return;                             /* v0.40: the card busy, or a pause: next pass */
        if (er_trim(er_pos, n) != 0)
            return;
        er_pos += n;
        smp_er_done += n;
        calls++;
    }
    while (smp_er_state == 2 && (int)(FRAMES_NOW - t0) < 60 && calls < 256) {
        if (smp_er_checks >= smp_er_nchecks) {
            smp_er_state = 3;                   /* ERASED */
            return;
        }
        u32 s = er_check_sector(smp_er_checks);
        if (smp_er_kept_cells && s >= WISH_AT && s < WISH_END) {
            smp_er_checks++;                    /* 2026-11-25: kept cells are not read back as erased */
            continue;
        }
        if (!er_inside(s, 1u)) {
            er_fail(1, s, 1u);
            return;
        }
        if (!er_ready(s))
            return;                             /* v0.40: as the TRIMs */
        int r = BLK_READ(s, 512u, er_buf);
        smp_er_reads++;
        calls++;
        if (r != 0) {
            if (!er_again())
                er_fail(3, s, (u32)r);
            return;
        }
        er_tries = 0;
        if (!er_erased(er_buf)) {
            er_fail(4, s, (u32)er_buf[0] << 24 | (u32)er_buf[1] << 16 | (u32)er_buf[2] << 8 | er_buf[3]);
            return;
        }
        smp_er_checks++;
    }
}

/* for link command 29 (link.c): the state, then the card's EXT_CSD as read at power-on (if
 * the driver's copy is still the card's: its SEC_COUNT is the device's size) */
static void put(u8 *p, u32 v)
{
    p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v;
}

u32 smp_er_status(u8 *rp, u32 r)
{
    rp[r++] = (u8)smp_er_state;
    rp[r++] = (u8)smp_er_err;
    rp[r++] = (u8)smp_er_job;
    rp[r++] = (u8)smp_er_lock;
    u32 v[8] = {smp_er_done, smp_er_total, smp_er_sector, smp_er_value, smp_er_trims, smp_er_reads,
                smp_er_checks, smp_er_nchecks};
    for (int k = 0; k < 8; k++, r += 4)
        put(rp + r, v[k]);
    u32 cnt = (u32)CSD_BYTE(212) | (u32)CSD_BYTE(213) << 8 | (u32)CSD_BYTE(214) << 16 | (u32)CSD_BYTE(215) << 24;
    int ok = BLK_READY && cnt == BLK_SECTORS;
    rp[r++] = (u8)ok;
    rp[r++] = ok ? CSD_BYTE(231) : 0;          /* SEC_FEATURE_SUPPORT */
    rp[r++] = ok ? CSD_BYTE(181) : 0;          /* ERASED_MEM_CONT */
    rp[r++] = ok ? CSD_BYTE(192) : 0;          /* EXT_CSD_REV */
    put(rp + r, BLK_SECTORS); r += 4;
    put(rp + r, smp_er_retries); r += 4;        /* v0.40: calls tried again, passes the card was */
    put(rp + r, smp_er_waits); r += 4;          /* busy, and whether asking again carries on */
    rp[r++] = (u8)smp_er_resume;
    extern u32 smp_er_slot;                     /* 2026-11-26: the mode (eraseall.c) and REMOVE FIRMWARE's slot */
    rp[r++] = (u8)smp_er_mode;
    rp[r++] = (u8)smp_er_slot;
    return r;
}

/* the browser's screen (smp_page.c): 0 none of ours, 1 erasing, 2 verifying, 3 ERASED, 4 failed */
int smp_er_can_resume(void) { return smp_er_resume != 0; }
int smp_er_shown(void) { return smp_er_state; }
u32 smp_er_percent(void)
{
    if (smp_er_state == 2)
        return smp_er_nchecks ? smp_er_checks * 100u / smp_er_nchecks : 0;
    u32 per = (smp_er_total + 99u) / 100u;     /* (32-bit: the total is up to ~2^26 sectors) */
    return per ? smp_er_done / per : 0;
}
