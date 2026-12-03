/* The type guard (the User, 2026-12-01: B1 + B2), in stage 1's debug chunk: a Wishes sound opened by stock 1.12 keeps its
 * machine.
 *
 * Measured (worktrees/typeguard-scratch rt.py, rp.py): stock 1.12's sound loader 0x400dd34e keeps a stored machine type
 * only when (type + 1) & 0xff < 6 (0..4 and 255; `moveq #6,%d2` at 0x400dd3ea, the test at 0x400dd41c); any other
 * becomes 0 (FM TONE) with every value kept. A stock load + save of a Wishes ANALOG 2 / PLAITS / TB-303 sound changes
 * exactly the stored type (byte 244 -> 0) and Wishes' link (zeroed); every other byte is the same, and the same file
 * with byte 244 put back loads in Wishes as the original, byte for byte. So:
 *
 *   B2  at every load (S1T_LOAD_SITE, the loader just past its value loop), the stored type stock is about to change is
 *       stashed for that live sound with a hash of its values (stored bytes 94..241: the bytes a stock round trip keeps;
 *       242/243 it does not); a load of any other sound clears its stash. At every save (S1T_SAVE_SITE, the saver's copy
 *       of the type, live 222 -> stored 244), a sound whose live type is still 0, whose stored type is 0 and whose
 *       values still hash the same is saved with its stashed type. An edited sound (any value of 94..241 changed), a
 *       machine change (its values reset) or a pasted sound (another sound's values) is saved as stock saves it.
 *   B1  a load that stock changes arms the hold: every project slot write-protected for this session (slotchk112.c's
 *       mt_ro_bits: SAVE and SAVE AS show stock's "WRITE PROTECTED"), and the power-off write of the working project
 *       deferred (0x40296048 kept at -1, as boot112.c's hold; re-picked at the release). Once the loads have been quiet
 *       for half a second, stock's YES/NO window on a quiet main page:
 *           WISHES MACHINES
 *           SAVING LOSES THEM
 *       YES: the hold released (the user saves anyway: B2 still keeps every untouched sound's machine); NO: the hold
 *       stays for this session. A later load that stock changes (another project) arms it and asks again.
 *
 * STOP held at power-on stays stock byte for byte: the two sites are written only from mt1_member_late (a member boot:
 * s1dbg_poll with a 0 screen), into the RAM copy of MAIN OS (0x40000400.., code in the DDR, writable: ACR0 0x4007E020 has
 * no write protect), through the DDR's uncached alias (+0x08000000: the write reaches the DDR whatever the copyback data
 * cache holds), interrupts masked, the jump's address first and its opcode last; then CACR = stock's own value
 * (0xA50CE100, its start-up's one write, 0x4000055a) less DCINVA: the instruction and branch caches invalidated, the
 * data cache left as it is. A site whose bytes are not stock's is left alone (nothing patched, s1t_state 3). */

#include "../devtest/devtest.h"

#ifndef S1T_MEMBER
#error "S1T_MEMBER and the kernel's other addresses: scripts/gen_multitone_code.py"
#endif
#define MEMBER      (*(volatile u32 *)S1T_MEMBER)        /* mt1_mem.member */
#define RO_BITS     ((volatile u32 *)S1T_RO_BITS)        /* mt_ro_bits (slotchk112.c), 0..127 in words 0..3 */
#define BOOT_ARMED  (*(volatile u32 *)S1T_ARMED)         /* mt112_armed: the boot hold's question first */
#define BOOT_ASKED  (*(volatile u32 *)S1T_ASKED)         /* mt112_asked: 1 while its window is up */
#define SC_STATE    (*(volatile u32 *)S1T_SC_STATE)      /* mt_sc_state: a slot question up or pending */

#define ALIAS       0x08000000u
#define LOAD_SITE   0x400DD3E6u                           /* mvs.b 28(%a2),%d0 ; moveq #6,%d2 */
#define SAVE_SITE   0x400DD8B2u                           /* move.b 222(%a3),244(%a2) */
#define CACR_STOCK_NODCINVA 0xA40CE100u                   /* 0xA50CE100 less bit 24 (DCINVA) */

#define TYPE_LIVE   222u
#define TYPE_STORED 244u
#define HASH_LO     94u
#define HASH_HI     242u                                  /* (exclusive) */

#define KIT0        0x4210D08Cu                           /* the live kits (csrc/wishes/item.c) */
#define KIT_BYTES   23921u
#define KITS        129u
#define KIT_SOUND0  52u
#define SOUND_BYTES 1163u
#define TRACKS      16u
#define KIT_SOUNDS  (KITS * TRACKS)
#define OTHERS      128u                                  /* any other live sound (the pool, a clipboard): a ring */

#define NEXT_BANK   (*(volatile int *)0x40296048)
#define PICK_NEXT   ((void (*)(void))0x400F2008u)
#define FRAMES      (*(volatile u32 *)0x4058F8D4u)        /* 1,500 a second */
#define QUIET       750u                                  /* half a second without a changed load */

#define Q_NEW        ((u32 (*)(u32))0x40120544u)
#define Q_STR        ((void (*)(void *, const char *, void *))0x401CEAB8u)
#define Q_STR_FREE   ((void (*)(void *))0x401CD008u)
#define Q_FN_FREE    ((void (*)(void *))0x40188366u)
#define Q_WINDOW     ((void (*)(void *, void *, void *, void *, int))0x40112D0Eu)
#define Q_OPEN       ((void (*)(void *, void *, int))0x4011CB9Eu)
#define Q_COUNT_FREE ((void (*)(void *))0x401883ACu)
#define Q_MAIN_VIEW  0x44648980u
#define Q_BLOCK_VT   0x401DD7E4u
#define Q_BYTES      0x8Cu

#define D_ __attribute__((section(".data")))

extern void s1t_load_stub(void), s1t_save_stub(void);   /* s1type.S */

/* the state (PEEK through the debug channel) */
u32 s1t_state D_ = 0;           /* 0 not patched, 1 patched, 3 a site not stock's (nothing patched) */
u32 s1t_mapped D_ = 0;          /* loads whose type stock changed */
u32 s1t_restored D_ = 0;        /* saves given back their type */
u32 s1t_mismatch D_ = 0;        /* saves of a stashed sound not restored (its values or type changed) */
u32 s1t_held D_ = 0;            /* 1 while the hold is on */
u32 s1t_asked D_ = 0;           /* 0 none, 1 the window up, 2 YES, 3 NO */
u32 s1t_asks D_ = 0, s1t_next_held D_ = 0;
static u32 seen D_ = 0, at D_ = 0, ro_ours[4] D_ = {0, 0, 0, 0};

/* the stash: a type (0 none) and its values' hash per live sound */
static u8 k_type[KIT_SOUNDS] D_;
static u32 k_hash[KIT_SOUNDS] D_;
static u32 o_addr[OTHERS] D_, o_hash[OTHERS] D_;
static u8 o_type[OTHERS] D_;
static u32 o_next D_ = 0;

static u32 hash(const u8 *stored)
{
    u32 h = 2166136261u;                                  /* FNV-1a */
    for (u32 k = HASH_LO; k < HASH_HI; k++)
        h = (h ^ stored[k]) * 16777619u;
    return h;
}

/* -> the kit index of LIVE, or -1 when it is not a kit's sound */
static int kit_index(u32 live)
{
    if (live < KIT0 + KIT_SOUND0 || live >= KIT0 + KITS * KIT_BYTES)
        return -1;
    u32 off = live - KIT0, n = off / KIT_BYTES, in = off % KIT_BYTES;
    if (in < KIT_SOUND0 || (in - KIT_SOUND0) % SOUND_BYTES || (in - KIT_SOUND0) / SOUND_BYTES >= TRACKS)
        return -1;
    return (int)(n * TRACKS + (in - KIT_SOUND0) / SOUND_BYTES);
}

static int other_index(u32 live)
{
    for (u32 k = 0; k < OTHERS; k++)
        if (o_addr[k] == live)
            return (int)k;
    return -1;
}

static int mapped(u32 type)
{
    return ((type + 1u) & 0xFFu) >= 6u;                   /* stock's test, 0x400dd416..0x400dd41e */
}

static void hold(void)
{
    for (u32 w = 0; w < 4u; w++) {
        ro_ours[w] |= ~RO_BITS[w];
        RO_BITS[w] = 0xFFFFFFFFu;
    }
    if (NEXT_BANK >= 0) {
        NEXT_BANK = -1;
        s1t_next_held = 1;
    }
    s1t_held = 1;
}

static void release(void)
{
    for (u32 w = 0; w < 4u; w++) {
        RO_BITS[w] &= ~ro_ours[w];
        ro_ours[w] = 0;
    }
    s1t_held = 0;
    if (s1t_next_held) {
        s1t_next_held = 0;
        PICK_NEXT();
    }
}

/* s1type.S at the loader's site: LIVE is being filled from STORED (its type not yet tested) */
void s1t_load(u32 live, const u8 *stored)
{
    u32 type = stored[TYPE_STORED];
    int k = kit_index(live);
    if (!mapped(type)) {                                  /* a sound stock keeps as it is: no stash */
        if (k >= 0)
            k_type[k] = 0;
        else if ((k = other_index(live)) >= 0)
            o_type[k] = 0;
        return;
    }
    u32 h = hash(stored);
    if (k >= 0) {
        k_type[k] = (u8)type;
        k_hash[k] = h;
    } else {
        if ((k = other_index(live)) < 0) {
            k = (int)o_next;
            o_next = (o_next + 1u) % OTHERS;
        }
        o_addr[k] = live;
        o_type[k] = (u8)type;
        o_hash[k] = h;
    }
    s1t_mapped++;
    at = FRAMES;
    if (!s1t_held)
        hold();
}

/* s1type.S at the saver's site: STORED[244] has just been written from LIVE[222] */
void s1t_save(u8 *stored, u32 live)
{
    int k = kit_index(live);
    u32 type, h;
    if (k >= 0) {
        type = k_type[k];
        h = k_hash[k];
    } else if ((k = other_index(live)) >= 0) {
        type = o_type[k];
        h = o_hash[k];
    } else
        return;
    if (!type)
        return;
    if (((const u8 *)live)[TYPE_LIVE] != 0u || stored[TYPE_STORED] != 0u || hash(stored) != h) {
        s1t_mismatch++;
        return;
    }
    stored[TYPE_STORED] = (u8)type;
    s1t_restored++;
}

static u32 mask(void)
{
    u32 sr;
    __asm__ volatile("move.w %%sr,%0\n\tmove.w #0x2700,%%sr" : "=d"(sr) :: "memory");
    return sr;
}

static void unmask(u32 sr)
{
    __asm__ volatile("move.w %0,%%sr" :: "d"(sr) : "memory");
}

static int stock_at(u32 site, u16 w0, u16 w1, u16 w2)
{
    const volatile u16 *p = (const volatile u16 *)site;
    return p[0] == w0 && p[1] == w1 && p[2] == w2;
}

static void jmp_at(u32 site, u32 to)
{
    volatile u16 *p = (volatile u16 *)(site + ALIAS);
    p[1] = (u16)(to >> 16);
    p[2] = (u16)to;
    p[0] = 0x4EF9u;                                       /* jmp (xxx).l, written last */
}

/* mt1_member_late (a member boot), before stock reads the working project */
void s1t_boot(void)
{
    if (s1t_state || !MEMBER)
        return;
    if (!stock_at(LOAD_SITE, 0x712Au, 0x001Cu, 0x7406u) || !stock_at(SAVE_SITE, 0x156Bu, 0x00DEu, 0x00F4u)) {
        s1t_state = 3;
        return;
    }
    u32 sr = mask();
    jmp_at(LOAD_SITE, (u32)s1t_load_stub);
    jmp_at(SAVE_SITE, (u32)s1t_save_stub);
    __asm__ volatile("nop\n\tmovec %0,%%cacr\n\tnop" :: "d"(CACR_STOCK_NODCINVA) : "memory");
    unmask(sr);
    s1t_state = 1;
}

/* -- the question ------------------------------------------------------------------------------------------------ */

static int ram_ok(u32 a)
{
    return a >= 0x40000000u && a < 0x48000000u && !(a & 3u);
}

static void answer(void *functor, u32 yes)
{
    (void)functor;
    if (s1t_asked == 1u)
        s1t_asked = (yes & 0xFFu) ? 2u : 3u;
}

static int manage(u32 *dest, const u32 *src, int op)
{
    if (op == 0)
        dest[0] = 0;
    else if (op == 1)
        dest[0] = (u32)src;
    else if (op == 2) {
        dest[0] = src[0];
        dest[1] = src[1];
    }
    return 0;
}

static void ask(void *screen)
{
    u32 main_view = *(volatile u32 *)Q_MAIN_VIEW;
    char alloc = 0;
    u32 s_title = 0, s_line = 0, fn[4], sp[2], *blk;

    if (!ram_ok(main_view) || *(volatile u32 *)(main_view + 44u) != (u32)screen)
        return;                                           /* not on a quiet main page: the next pass tries again */
    blk = (u32 *)Q_NEW(Q_BYTES);
    if (!ram_ok((u32)blk))
        return;
    blk[0] = Q_BLOCK_VT;
    blk[1] = 1;
    blk[2] = 1;
    blk[3] = (u32)blk + 16u;
    fn[0] = 0;
    fn[1] = 0;
    fn[2] = (u32)manage;
    fn[3] = (u32)answer;
    Q_STR(&s_title, "WISHES MACHINES", &alloc);
    Q_STR(&s_line, "SAVING LOSES THEM", &alloc);
    Q_WINDOW(blk + 4, &s_title, &s_line, fn, 0);
    Q_STR_FREE(&s_line);
    Q_STR_FREE(&s_title);
    Q_FN_FREE(fn);
    sp[0] = (u32)blk + 16u;
    sp[1] = (u32)blk;
    s1t_asked = 1;
    s1t_asks++;
    Q_OPEN((void *)main_view, sp, 0);
    Q_COUNT_FREE(&sp[1]);
}

/* the UI loop, every pass (STOP boots too: then nothing was patched and nothing happens) */
void s1t_poll(void *screen)
{
    if (s1t_state != 1u)
        return;
    if (s1t_held && NEXT_BANK >= 0) {                     /* the application task picked the bank since: deferred */
        NEXT_BANK = -1;
        s1t_next_held = 1;
    }
    if (s1t_asked == 2u) {
        s1t_asked = 0;
        seen = s1t_mapped;
        release();
        return;
    }
    if (s1t_asked == 3u) {
        s1t_asked = 0;
        seen = s1t_mapped;
        return;                                           /* NO: held for this session */
    }
    if (s1t_asked || seen == s1t_mapped || FRAMES - at < QUIET)
        return;
    if (BOOT_ARMED || BOOT_ASKED == 1u || SC_STATE)
        return;                                           /* another question first */
    if (!s1t_held)
        hold();                                           /* (released by an earlier YES: a new load arms it again) */
    ask(screen);
}
