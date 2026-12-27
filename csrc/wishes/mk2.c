/* 2026-12-26: projects and sounds made with dn2mk2 (De-Pattern's firmware, upstream; the User: "dont destroy their data",
 * "load it", "warn the user ... ask them to resave now as a new project"; docs/design/system/dn2mk2-projects.md).
 *
 * 1. The sounds. dn2mk2 keeps the Monomachine's ports on five machine types: 6 SID 6581, 7 DPRO WAVE, 14 DDRW, 15 DENS,
 *    16 VO-6, each with TUNE on page 1 H. Here they are one machine, MONOMACHINE on type 6: page 1 H is ENGN and TUNE is on
 *    page 2 H (dnfw.mnm.machines). mk2_type (types.S, stock's stored-sound loader) turns the live sound into ours as it
 *    loads; the stored one is only read. Types 7, 14, 15 and 16 are nobody else's (RETIRED). Type 6 is ours too: a SID of
 *    dn2mk2's is known by three words it always leaves at stock's own starts, whatever machine was there before (measured
 *    on dn2mk2 v1.16): page 2 H 0, slot 34 0x3200, slot 45 0x7F00. A MONOMACHINE of ours starts with 0 in both slots, so
 *    one with TUNE all the way down is not taken for a SID. Slot 45 is cleared, so a converted sound is ours from then on.
 *    A p-lock or an LFO on dn2mk2's TUNE moves ENGN here: patterns are not converted.
 * 2. The project. dn2mk2 stamps nothing, so its project passed Multitone's check of a slot (slotchk112.c) as stock's. A slot
 *    whose stamp is missing or not tied to its header is dn2mk2's when, a second after a LOAD, a track is on a machine stock
 *    does not have, or when a sound is converted later (another pattern's kit). It is then read-only, at the next power-on
 *    again, as a project opened with OPEN READ-ONLY (mt_ro_bits: stock's SAVE refuses it, and our lists, tuning and PERFORM
 *    records of it are not written), and stock's ConfirmWindow says to save it as a new project now. */

#include "wish.h"
#include "../mtdata/slotchk.h"
#ifndef MK2_HOST
#include "wr_gen.h"
#endif

#define VALUES 0x14u                            /* a live sound's values, a 16-bit word a slot */
#define WORD_AT(live, slot) (*(volatile u16 *)((live) + VALUES + 2u * (slot)))

u32 mk2_converted D_ = 0;                       /* (the checks read these) */
u32 mk2_found D_ = 0, mk2_said D_ = 0;

static void convert(u8 *live, u32 e)            /* dn2mk2's words of engine E -> ours */
{
    volatile u16 *engn = &WORD_AT(live, mnm_slot[MNM_MONO_J]);
    volatile u16 *tn = &WORD_AT(live, mnm_slot[MNM_MONO_TUNE_J]);
    u32 tune = *engn >> 8;                      /* 0..100 there, 0..127 here: the middle to the middle */

    tune = tune >= 100u ? 127u : (tune * 127u + 50u) / 100u;
    *tn = (u16)(tune << 8);
    WORD_AT(live, 45u) = 0;                     /* (ours: a TUNE turned to 0 later is not a SID's) */
    *engn = mnm_default[mnm_host_place[mnm_host_at[0] + e]][MNM_MONO_J];
    mk2_converted++;
}

/* TYPE: the stored type within the loader's bound -> the type to load, LIVE's words made ours */
u32 mk2_type(u32 type, u8 *live, const u8 *stored)
{
    static const signed char engine[] = {0, 1, -1, -1, -1, -1, -1, -1, 2, 3, 4};     /* types 6..16 */
    u32 k = stored[WISH_TYPE_STORED] - 6u;
    int e = k < sizeof engine ? engine[k] : -1;

    if (e < 0 || e >= MNM_MONO_N)               /* (a build without the engine) */
        return type;
    if (!e && (WORD_AT(live, mnm_slot[MNM_MONO_TUNE_J]) || WORD_AT(live, 34u) != 0x3200u || WORD_AT(live, 45u) != 0x7F00u))
        return type;                            /* type 6, ours */
    convert(live, (u32)e);
    return MNM_MONO_TYPE;
}

/* the slot is open read-only (slotchk112.c's set) */
extern u32 mt_ro_bits[];
int mk2_ro(int p)
{
    return p >= 0 && mt_ro_has(mt_ro_bits, (u32)p);
}

#ifndef MK2_HOST
#define BLK_READ ((int (*)(u32, u32, void *))0x4012C87Au)       /* pools.c's */
#define KIT (*(volatile u32 *)0x800052A0u)
#define FRAMES (*(volatile u32 *)0x4058F8D4u)                   /* 1,500 a second */
#define SOUND_AT(t) (KIT + 52u + 1163u * (u32)(t))
#ifdef WR_SEC_MK2                               /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC) */
static u8 *const sec = (u8 *)WR_SEC_MK2;
#else
static u8 sec[512] __attribute__((section(".data"), aligned(4)));
#endif
#define ACTIVE (*(volatile signed char *)0x405CE899u)           /* the live project's slot (pools.c) */
#define LOOK 1500u                                              /* a second after the LOAD: the kit is its own */
#define INS_BASE 0x5FF000u                                      /* csrc/inserts/store.c: 'DN2I' */
#define INS_MAGIC 0x444E3249u

extern void jmp_poll(void);
extern u32 dm_first, set_mk2[4];                /* dmove.c; jump.c, a bit a slot: its project came from dn2mk2 */
extern unsigned char jmp_dirty;
extern volatile u32 smp_pj_begins, smp_pj_ends, smp_pj_loads, smp_pj_news;
static int cur D_ = -1;                         /* the live project's slot as last seen here */
static int from D_ = 0, fixed D_ = 0;           /* it came from dn2mk2, or nobody stamped it; its first kit was looked at */
int mk2_look D_ = -1;                           /* (pools.c write_owner waits for it) */
static int say D_ = 0;                          /* the slot whose machines are looked at in a moment; the window is due */
static int watch_p D_ = -1;                     /* a slot nobody stamped: a sound converted later tells */
static u32 look_at D_ = 0, watch_n D_ = 0;
static u32 at D_ = 0;                           /* the LOADs and NEWs counted when `cur` was opened */

static int settled(void)      /* no LOAD runs, and the project is the one mk2_opened was told of */
{
    return smp_pj_begins == smp_pj_ends && smp_pj_loads + smp_pj_news == at;
}

static __attribute__((noinline)) void from_put(int p, int on)
{
    u32 bit = 1u << (p & 31), *w = &set_mk2[p >> 5 & 3];

    if (p < 0 || !(*w & bit) == !on)
        return;
    *w ^= bit;
    jmp_dirty = 1;
}

#define WORD0 (*(volatile u32 *)sec)

/* slot P was saved last by a firmware that does not stamp (stock, dn2mk2), not by an old Wishes -> 1 */
static int unstamped(int p)
{
    const u8 *k;
    u32 n, c, tie;

    if (BLK_READ(mt_slot_sector((u32)p), 512u, sec) || !mt_slot_used(sec))
        return 0;
    tie = mt_slot_tie(sec);
    if (BLK_READ(MT_STAMP_SLOT((u32)p), 512u, sec) || mt_stamp_read(sec, tie, &k, &n))
        return 0;
    if (WORD0 == MT_STAMP_MAGIC)
        return 1;                               /* stamped once, saved since without one */
    for (c = 0; c < 2u; c++)                    /* a Wishes older than the stamps left its inserts' record */
        if (BLK_READ(INS_BASE + 2u * (u32)p + c, 512u, sec) || WORD0 == INS_MAGIC)
            return 0;
    return 1;
}

static __attribute__((noinline)) void found(int p)
{
    mt_ro_mark(mt_ro_bits, (u32)p);             /* this session's */
    from_put(p, 1);                             /* for the next power-on */
    mk2_look = watch_p = -1;
    say = 1;
    mk2_found++;
}

/* pools.c: slot P was opened, HOW: 0 by a LOAD, 1 at power-on, 2 a NEW. After a LOAD the tracks' machines are as saved, so they
 * tell; at power-on they may be the user's own unsaved ones, so they tell only on a +Drive new to Wishes, and else the
 * slot's bit does */
void mk2_opened(int p, int how)
{
    int was;

    mk2_look = watch_p = -1;
    say = from = fixed = 0;
    cur = p;
    at = smp_pj_loads + smp_pj_news;
    look_at = FRAMES;
    if (p < 0)
        return;
    jmp_poll();                                 /* (set_mk2 is read) */
    if (how == 2) {
        from_put(p, 0);
        return;
    }
    was = from = (int)(set_mk2[p >> 5] >> (p & 31) & 1u);
    if (!unstamped(p))
        return;
    from = 1;
    if (was && (how || mk2_ro(p))) {
        found(p);                               /* found before: said again */
        return;
    }
    watch_p = p;
    if (!how || dm_first)
        mk2_look = p;
}

/* -- the window: stock's ConfirmWindow, opened as slotchk112.c opens its question; YES and NO both close it */
static void closed(void *functor, u32 yes) { (void)functor; (void)yes; }
static int manage(void) { return 0; }          /* the window's std::function's manager: `closed` keeps nothing to copy or free */

static void window(void)                        /* up, `say` cleared; else the next pass tries again */
{
    u32 main_view = *(volatile u32 *)0x44648980u, s1 = 0, s2 = 0, fn[4], sp[2], *blk;
    char alloc = 0;

    extern void *wr_screen_obj;
    if (!main_view || *(volatile u32 *)(main_view + 44u) != (u32)wr_screen_obj)
        return;                                 /* not up yet (power-on) */
    blk = (u32 *)((u32 (*)(u32))0x40120544u)(0x8Cu);     /* (operator new: never 0) */
    blk[0] = 0x401DD7E4u;
    blk[1] = blk[2] = 1;
    blk[3] = (u32)blk + 16u;
    fn[0] = fn[1] = 0;
    fn[2] = (u32)manage;
    fn[3] = (u32)closed;
    ((void (*)(void *, const char *, void *))0x401CEAB8u)(&s1, "DN2MK2 PROJECT", &alloc);
    ((void (*)(void *, const char *, void *))0x401CEAB8u)(&s2, "SAVE AS NEW NOW", &alloc);
    ((void (*)(void *, void *, void *, void *, int))0x40112D0Eu)(blk + 4, &s1, &s2, fn, 0);
    ((void (*)(void *))0x401CD008u)(&s2);
    ((void (*)(void *))0x401CD008u)(&s1);
    ((void (*)(void *))0x40188366u)(fn);
    sp[0] = (u32)blk + 16u;
    sp[1] = (u32)blk;
    say = 0;                                    /* before the open: it runs a UI pass, and that pass mk2_poll */
    mk2_said++;
    ((void (*)(void *, void *, int))0x4011CB9Eu)((void *)main_view, sp, 0);
    ((void (*)(void *))0x401883ACu)(&sp[1]);
}

/* the UI loop, before the tuning's and PERFORM's polls */
void mk2_poll(void)
{
    extern u32 mt_sc_state;
    int t, p = mk2_look, theirs = 0;

    if (!settled())
        return;
    if (ACTIVE != cur) {
        cur = ACTIVE;                           /* SAVE AS: the project keeps where it came from */
        from_put(cur, from);
        watch_p = -1;
    }
    if (watch_p >= 0 && fixed && mk2_converted != watch_n)
        found(watch_p);                         /* another pattern's kit had one of its sounds */
    if (from && KIT && FRAMES - look_at > LOOK) {
        for (t = 0; t < 16; t++)                /* dn2mk2's machines, the converted ones among them */
            theirs |= (u32)((u8 *)SOUND_AT(t))[WISH_TYPE_LIVE] - 5u <= 15u;
        fixed = 1;
        watch_n = mk2_converted;
        mk2_look = -1;
        if (p >= 0 && theirs)
            found(p);
    }
    if (say && !mt_sc_state)
        window();
}
#endif
