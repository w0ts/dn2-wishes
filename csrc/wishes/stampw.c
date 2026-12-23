/* Multitone's project stamp, Wishes' side (the Multitone repository's spec/envelope.md 5; csrc/mtdata/stamp.c is
 * the shared part, the same C stage 1's stock 1.12 runs).
 *
 * At every project settings SAVE (item.c, from stock's saver 0x400df6de through items.S's hook at 0x400df89e), before
 * the settings' record is hashed and linked, the kernel's section 1 of that record is brought up to date: PID and
 * MADE at the first stamped save, LAST = this build's identity, USES = the machine types the live project's sounds
 * use and the firmware sections its records carry. A field is put only when it changed, so a project saved twice
 * unchanged keeps one link (docs/design/system/wishes-record.md, rule 5). The settings' record therefore always carries the
 * kernel's section: it is an envelope (link version 2) from its first stamped save.
 *
 * What this build is comes from its MTFW descriptor (dnfw.multitone.mtfw, passed by dnfw.waverider.cpage as
 * MT_FW_DESC), which the conformance kit also reads (conformance/check.py --registry). */
#include "wish.h"

#ifdef WISH_HOST
extern u8 host_mt_desc[];
extern u32 host_mt_desc_bytes;
#define DESC host_mt_desc
#define DESC_BYTES host_mt_desc_bytes
#else
#ifndef MT_FW_DESC
#error "MT_FW_DESC: dnfw.multitone.mtfw's descriptor bytes, passed by dnfw.waverider.cpage"
#endif
const u8 wish_mt_desc[] = MT_FW_DESC;
#define DESC wish_mt_desc
#define DESC_BYTES ((u32)sizeof wish_mt_desc)
#endif

#ifndef WISH_FRAMES
#define WISH_FRAMES (*(volatile u32 *)0x4058F8D4u)                     /* stock's frame clock, 1,500 a second */
#endif
#define KIT_BYTES WISH_KIT_BYTES               /* the live kits, KitActive's array (wish.h WISH_KIT0) */
#define KITS WISH_KITS
#define KIT_SOUND0 52u                          /* a live kit's 16 sounds, 1,163 B each (csrc/sampler/smp_page.c) */
#define SOUND_TYPE 0xDEu                        /* a live sound's machine type, signed */
#define SETTINGS_BYTES 738u                     /* the live project settings (item.c PROJECT_SETTINGS) */
#ifndef WISH_MEM
#define WISH_MEM(a) ((const volatile u8 *)(a))  /* stock's RAM (the host tests map it) */
#endif

u32 wish_stamps D_ = 0, wish_stamp_skips D_ = 0;
static u32 pid_count D_ = 0;

/* this build's identity, open list and types run, read from its descriptor -> 0, or -1 (it does not check) */
int wish_self(struct mt_self *s)
{
    return mt_desc_self(DESC, DESC_BYTES, s);
}

/* what the live project uses: every live kit's sounds' machine types, and every record's sections (also the +Drive
 * stamps' USES: csrc/wishes/bootw.c) */
void wish_project_uses(struct mt_uses *u)
{
    const u16 *slots = (const u16 *)WISH_AT(WISH_O_SLOTS);
    u32 n, t, k;

    mt_uses_clear(u);
    for (n = 0; n < KITS; n++)
        for (t = 0; t < 16u; t++) {
            u32 at = WISH_KIT0 + KIT_BYTES * n + KIT_SOUND0 + 1163u * t, ty = *WISH_MEM(at + SOUND_TYPE);
            if (ty < WIDE_FIRST && !wish_wide(at))  /* (2026-12-18: a wide sound's is not a type of ours: WUSES) */
                mt_uses_type(u, ty);                /* (a negative type is none) */
        }
    for (k = 0; k < wish_n; k++) {
        const struct wish *w = wish_entry(slots[k]);
        if (w->len && !(w->flags & W_WANT))
            mt_uses_record(u, w->rec, w->len, (w->flags & W_V2) ? 2u : 1u);
    }
}

/* a project id nobody else has: the frame clock, a count and the settings' first bytes, hashed */
static void new_pid(u8 *pid, u32 live)
{
    u8 s[64];
    u32 a, b, k;

    for (k = 0; k < sizeof s; k++)
        s[k] = WISH_MEM(live)[k];
    a = mt_xxh32(s, sizeof s, WISH_FRAMES ^ ++pid_count);
    b = mt_xxh32(s, sizeof s, a ^ 0x9E3779B9u ^ WISH_FRAMES);

    for (k = 0; k < 4u; k++) {
        pid[k] = (u8)(a >> (24u - 8u * k));
        pid[4u + k] = (u8)(b >> (24u - 8u * k));
    }
}

/* the stamp written into W's record (held under the table's lock) -> 1 done (changed or not), 0 not done */
static int stamp_entry(struct wish *w, u32 live, const struct mt_self *me)
{
    struct mt_uses u;
    u8 pid[8];
    u32 version = (w->flags & W_V2) ? 2u : 1u, h0, h1, g0, g1;
    int len;

    if (w->flags & (W_WANT | W_LOCKED))
        return 0;                               /* not read yet, or a record this build must not edit */
    wish_project_uses(&u);
    new_pid(pid, live);
    mt_hash(w->rec, w->len, &h0, &h1);
    len = mt_stamp(w->rec, w->len, &version, WISH_MAX, me->id, &u, pid);
    if (len >= 0) {                             /* (2026-12-18) and the wide machines it uses (none: no field) */
        struct mt_wuses wu;
        wish_project_wuses(&wu);
        int wl = mt_wuses_put(w->rec, (u32)len, &version, WISH_MAX, me->id, &wu);
        len = wl < 0 ? len : wl;                /* (no room: the stamp without them) */
    }
    if (len < 0)
        return 0;                               /* no room in the record: saved unstamped (never cut a field) */
    mt_hash(w->rec, (u32)len, &g0, &g1);
    if ((u32)len != w->len || g0 != h0 || g1 != h1) {
        w->len = (u16)len;
        w->flags = (u8)((w->flags & ~(W_V2 | W_DISK)) | W_DIRTY | (version == 2u ? W_V2 : 0));
        wish_edits++;
    }
    return 1;
}

/* item.c, at the settings' SAVE, before item_save hashes and links the record */
void wish_stamp_settings(u32 live)
{
    struct mt_self me;
    struct wish *w;
    int done = 0;

    if (wish_self(&me) != 0 || (!wish_find(live) && !wish_add(live))) {
        wish_stamp_skips++;                     /* a descriptor that does not check; the table full */
        return;
    }
    if (wish_take()) {                          /* (wish_add takes the lock itself, so it is taken after) */
        w = wish_find(live);
        wish_mut_on();                          /* (2026-12-17) an entry's record changed: wish.h wish_wseq */
        done = w && stamp_entry(w, live, &me);
        wish_mut_off();
        wish_give();
    }
    if (done) {
        wish_stamps++;
        return;
    }
    wish_stamp_skips++;                         /* the next save stamps it */
    w = wish_find(live);
    if (w && !w->len)
        wish_drop(live);                        /* an entry added for the stamp and left empty is no record */
}

