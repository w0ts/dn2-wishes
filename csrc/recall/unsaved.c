/* A recalled project is in no slot of the +Drive, and the plugin never SAVEs it. Stock keeps it over a power-off all the same,
 * in its working image; inserts and the sample list have a place of their own for that. The tuning, PERFORM and the sections of
 * other firmwares have theirs here. No project slot is written.
 *
 *   0x5EF200 + c          copy c (0, 1): 'DN2R', version, sequence, the project's id, the sections' bytes, CRC and place, the
 *                         tuning at 32, PERFORM at 228, a check at 508
 *   0x5EF202 + 1024 a     place a (0, 1): the sections as they came, 512 KB at most
 *
 * The id is the one stock draws for every project it loads, makes or recalls (live project + 8, saved at +24 of its working
 * image): after a power-off it says whether the project that came back is the one this was written for.
 *
 * Order: the sections into the place the newest copy does not name, then the header into the older copy. Cut at any write, the
 * newest copy and its sections are still whole. */
#include "recall.h"

#define AT 0x5EF200u
#define PLACE_SECTORS 1024u
#define END (AT + 2u + 2u * PLACE_SECTORS)
_Static_assert(AT > 0x5EF1FFu && END <= 0x5F0000u, "past the sample identities (DN2H), below the old bank lists B");
#define MAGIC 0x444E3252u               /* 'DN2R' */
#define CHECK_XOR 0x52454341u
enum { H_MAGIC, H_VERSION, H_SEQ, H_ID, H_BYTES, H_CRC, H_PLACE, H_WORDS = 8 };
#define TUNING_AT (4u * H_WORDS)
#define PERFORM_AT (TUNING_AT + RP_TUNING_N)
#define CHECK_AT 508u
_Static_assert(PERFORM_AT + RP_PERFORM_N <= CHECK_AT, "both fit the header's sector");
#define CALL_BYTES 65536u               /* one call of stock's block driver, as pools.c's */

#define BLK_READ ((int (*)(u32, u32, void *))0x4012C87Au)
#define BLK_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)
#define LIVE_ID (*(volatile u32 *)0x41219978u)
#define ACTIVE (*(volatile signed char *)0x405CE899u)

#ifdef WR_SEC_RECALL                    /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC) */
static u8 *const sec = (u8 *)WR_SEC_RECALL;
#else
static u8 sec[512] __attribute__((section(".data"), aligned(16)));
#endif
#define W(k) (((u32 *)sec)[k])

extern int smp_er_lock, tn_owner, pf_owner, ins_st_booted;
extern int dm_ok(void), tn_ok(const u8 *b), pf_ok(const u8 *b), tn_unsaved(void), pf_unsaved(void);
extern void tn_export(u8 *o), pf_export(u8 *o), tn_recall(int how, const u8 *b), pf_recall(int how, const u8 *b);

u32 uns_id D_ = 0;                       /* the project the newest copy was written for, while it is the live one; 0: none */
u32 uns_writes D_ = 0, uns_fails D_ = 0;
int uns_booted D_ = 0;                   /* (the checks' power cycle sets it to 0) */
static int due D_ = 0;
static u32 seq D_ = 0, copy D_ = 1, place D_ = 1, bytes D_ = 0, crc D_ = 0;     /* the newest copy's */

static int ready(void)
{
    return BLK_READY && BLK_SECTORS >= END && !smp_er_lock && dm_ok();
}

static u32 check(void)
{
    u32 a = 1, b = 0, k;

    for (k = 0; k < CHECK_AT; k++) {
        a += sec[k];
        b += a;
    }
    return (b << 16 ^ a) ^ CHECK_XOR;
}

/* copy C into sec -> 1 whole */
static int read_copy(u32 c)
{
    return BLK_READ(AT + c, 512u, sec) == 0 && W(H_MAGIC) == MAGIC && W(H_VERSION) == 1u && W(H_PLACE) < 2u
           && W(H_BYTES) <= 512u * PLACE_SECTORS && W(CHECK_AT / 4u) == check();
}

/* N bytes at P, a block rounded up to whole sectors, to or from place A -> 1 */
static int sections(int write, u32 a, u32 p, u32 n)
{
    u32 at, s = AT + 2u + PLACE_SECTORS * a;

    for (at = 0; at < n; at += CALL_BYTES) {
        u32 b = n - at < CALL_BYTES ? (n - at + 511u) & ~511u : CALL_BYTES;
        if (write ? BLK_WRITE(s + at / 512u, b, (const void *)(p + at)) : BLK_READ(s + at / 512u, b, (void *)(p + at)))
            return 0;
    }
    return 1;
}

/* the header for the live project into the older copy -> 1 */
static int write_header(void)
{
    u32 k;

    for (k = 0; k < 128u; k++)
        W(k) = 0;
    W(H_MAGIC) = MAGIC;
    W(H_VERSION) = 1u;
    W(H_SEQ) = seq + 1u;
    W(H_ID) = LIVE_ID;
    W(H_BYTES) = bytes;
    W(H_CRC) = crc;
    W(H_PLACE) = place;
    tn_export(sec + TUNING_AT);
    pf_export(sec + PERFORM_AT);
    W(CHECK_AT / 4u) = check();
    if (BLK_WRITE(AT + (copy ^ 1u), 512u, sec)) {
        uns_fails++;
        return 0;
    }
    copy ^= 1u;
    seq++;
    uns_id = LIVE_ID;
    uns_writes++;
    return 1;
}

/* the newest copy's place in the state; what the live project has in it, live again */
static void power_on(void)
{
    u32 c, s[2], mine = 2, block = 0;

    seq = bytes = crc = uns_id = 0;
    copy = place = 1;
    for (c = 0; c < 2u; c++) {
        s[c] = read_copy(c) ? W(H_SEQ) : 0;
        if (s[c] && W(H_ID) == LIVE_ID && (mine == 2u || s[c] > s[mine]))
            mine = c;
        if (s[c] > seq) {
            seq = s[c];
            copy = c;
            place = W(H_PLACE);
        }
    }
    if (mine == 2u || !LIVE_ID || !read_copy(mine))
        return;
    if (ACTIVE < 0 && tn_ok(sec + TUNING_AT) && pf_ok(sec + PERFORM_AT)) {
        tn_recall(1, sec + TUNING_AT);
        pf_recall(1, sec + PERFORM_AT);
    }
    copy = mine;
    place = W(H_PLACE);
    bytes = W(H_BYTES);
    crc = W(H_CRC);
    uns_id = LIVE_ID;
    if (bytes)
        block = TRC_NEW((bytes + 511u) & ~511u);
    if (block && (!sections(0, place, block, bytes) || mrl_crc(0, (const u8 *)block, bytes) != crc || !trc_keep(block, bytes)))
        TRC_DELETE(block);
}

/* (set.c, the UI pass) the recalled project's values are live: KEPT its N bytes of other firmwares' sections. -> 0: filed,
 * -1: not (no +Drive), 1: filed without the sections, which do not fit */
int uns_recalled(u32 kept, u32 n)
{
    u32 fits = n <= 512u * PLACE_SECTORS;

    uns_id = 0;
    due = 0;
    if (!ready())
        return -1;
    if (!uns_booted) {                           /* (a recall at the very start) */
        uns_booted = 1;
        power_on();
    }
    bytes = crc = 0;
    if (n && fits) {
        place ^= 1u;
        if (!sections(1, place, kept, n)) {
            uns_fails++;
            return -1;
        }
        bytes = n;
        crc = mrl_crc(0, (const u8 *)kept, n);
    }
    return !write_header() ? -1 : fits ? 0 : 1;
}

/* once a UI pass, while no recall is under way: after a power-on once; a tuning or PERFORM edit in a recalled project */
void uns_poll(void)
{
    if (!uns_booted) {
        if (!ins_st_booted || tn_owner == -2 || pf_owner == -2 || !ready())
            return;
        uns_booted = 1;
        power_on();
        return;
    }
    if (!uns_id || uns_id != LIVE_ID)
        return;
    due |= tn_unsaved() | pf_unsaved();
    if (due && ready() && write_header())
        due = 0;
}
