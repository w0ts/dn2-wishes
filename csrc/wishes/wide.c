/* Wide machines at run time (2026-12-18, docs/design/dsp-load/wide-types-adoption.md): a lamp's machine is stored by its number
 * (owner : machine, csrc/mtdata/wtype.c: the sound's byte 0x80..0xFE and WTYPE in its record) and plays on a runtime type
 * byte, 64..95, that csrc/sampler/lamps.c gives it at power-on. This file is the way between the two:
 *
 *   in    a sound loaded with a wide byte is on WT_UNKNOWN (types.S), its byte in its entry's `pad`. wish_wide_now, in the
 *         loader, puts it on its slot at once when its record is in RAM; else wish_wide_poll does, in the UI loop, once the
 *         record is read (store.c fill), over the project's own sounds only (wish_home: never a clipboard's or a stack's
 *         address, whose bytes may be another object's by then). No lamp has the machine: it stays on WT_UNKNOWN, "?".
 *   out   wish_wide_put, under the lock: WTYPE in the sound's record and the byte in `pad`, from the type it is on. SAVE
 *         calls it (table.c), and the UI loop a track a pass (keep_one), so a machine picked in MACHINE SEL has its number
 *         in the record before any save. A slot never goes into a stored sound (types.S writes WT_UNKNOWN first).
 *
 * A save that could not keep a machine's number (wish_wide_lost) says so on the screen: never silently. */
#include "wish.h"

#define KEYS ((const u32 *)WISH_AT(WISH_O_KEYS))
#define SLOTS ((const u16 *)WISH_AT(WISH_O_SLOTS))
#define PER_PASS 64u                            /* sounds looked at in a UI pass while a walk is on */
#define SOUND0 52u                              /* a kit's track sounds */

#ifndef WISH_HOST
#define KIT (*(volatile u32 *)0x800052A0u)      /* the kit that plays: track t's live sound at + 52 + 1163 t */
#define SET_TYPE(live, t) (*(volatile u8 *)((live) + WISH_TYPE_LIVE) = (u8)(t))
/* stock: the sound's machine and its MOD SETUP into every voice of track T (0x4002591e): without it a voice keeps the
 * type it had until the track's next change [M] */
#define TO_VOICES(live, t) ((void (*)(u32, u32))0x4002591Eu)(live, t)
#endif
#define LIVE_TYPE WISH_LIVE_TYPE
extern void lc_msg_local(const char *text, u32 dur_100ms);  /* csrc/livectl/msg.c: our message box */

static u32 walk_on D_ = 0, walk_at D_ = 0;      /* the walk over the index: on, the next key (an address: keys move) */
static u32 gen_seen D_ = 0, lost_said D_ = 0, keep_t D_ = 0;
u32 wish_wide_set D_ = 0;                       /* sounds put on their machine's slot (the checks) */
u32 wish_wide_fresh D_ = 0;                     /* (2.2.0) sounds whose missing record gave way to a machine picked */

/* the project's sounds have changed or the slots are given: look at them again (any task, under the lock or not) */
void wish_wide_ask(void)
{
    walk_at = 0;
    walk_on = 1;
}

/* the runtime type byte of the machine W's sound names, 0: none (no wide byte, its record not read or without WTYPE, or
 * no lamp that is in has the machine) */
static u32 slot_of(const struct wish *w)
{
    u32 owner, machine;

    if (!w || !WISH_WIDE(w->pad) || (w->flags & W_WANT)
        || mt_wtype_read(w->pad, w->rec, w->len, (w->flags & W_V2) ? 2u : 1u, &owner, &machine) != MT_WIDE)
        return 0;
    return smp_wide_slot(WIDE_WORD(owner, machine));
}

/* types.S wish_type_load_stub: LIVE has just been loaded with a wide byte (wish_load made its entry) -> the type byte it
 * gets: its slot when its record is in RAM, else WT_UNKNOWN for now */
u32 wish_wide_now(u32 live)
{
    u32 t;

    if (!wish_take())
        return WT_UNKNOWN;
    t = slot_of(wish_find(live));
    wish_give();
    wish_wide_set += t != 0;
    return t ? t : WT_UNKNOWN;
}

/* W (its entry, under the lock) is of a sound on wide machine WORD (lamps.c smp_wide_word): its number in the record and
 * the byte in `pad` -> 0, or -1 when the record cannot take it (not read yet, not ours to edit, full) */
int wish_wide_put(struct wish *w, u32 word)
{
    u32 owner = WIDE_OWNER(word), machine = WIDE_MACHINE(word), o, m;
    u32 v = (owner & 0x7Fu) << 9 | machine;
    u8 byte = (u8)(MT_WIDE_FLAG | owner >> 7), b[2];

    if ((w->flags & (W_WANT | W_MISSING)) == W_WANT)
        return -1;                              /* its record not read yet: the next pass (keep_one) */
#ifdef WISH_NO_FRESH                            /* (the host tests' negative control: the build before) */
    if (w->flags & W_WANT)
        return -1;
#endif
    if (w->flags & W_WANT) {                    /* (2.2.0) no cell of this +Drive holds its record (store.c fill): the
                                                 * machine just picked wins over the link, which names fields this sound
                                                 * never played (it plays stock). A record of its own starts here; until
                                                 * 2.1 the machine was refused ("MACHINE NOT SAVED") */
        w->h0 = w->h1 = 0;
        w->len = 0;
        w->flags = 0;
        wish_wide_fresh++;
    }
    if (w->len && mt_wtype_read(byte, w->rec, w->len, (w->flags & W_V2) ? 2u : 1u, &o, &m) == MT_WIDE && o == owner
        && m == machine) {
        w->pad = byte;
        return 0;
    }
    if (w->flags & W_LOCKED)
        return -1;
    b[0] = (u8)(v >> 8);
    b[1] = (u8)v;
    if (wish_rec_put(w, MT_SEC_KERNEL, MT_K_WTYPE, b, 2u) < 0
        && (wish_rec_put(w, MT_SEC_WISHES, WT_GENIE, 0, 0) < 0     /* full: the machine's number before its names */
            || wish_rec_put(w, MT_SEC_KERNEL, MT_K_WTYPE, b, 2u) < 0))
        return -1;
    w->pad = byte;
    w->flags |= W_DIRTY;
    w->flags &= (u8)~W_DISK;
    wish_edits++;
    return 0;
}

/* 1 when W holds WORD's number already (a save that found the lock taken: nothing may change) */
int wish_wide_held(const struct wish *w, u32 word)
{
    u32 o, m;

    return w && !(w->flags & W_WANT) && w->len
           && mt_wtype_read(MT_WIDE_FLAG | WIDE_OWNER(word) >> 7, w->rec, w->len, (w->flags & W_V2) ? 2u : 1u, &o, &m)
              == MT_WIDE && o == WIDE_OWNER(word) && m == WIDE_MACHINE(word);
}

/* the machine SOUND waits for on WT_UNKNOWN -> its word, 0: its record is not read or does not say; *BYTE its wide byte, 0:
 * SOUND waits for none. With wish_wide_keep, for what takes a sound's record away and leaves its machine (init.c) */
u32 wish_wide_waits(u32 sound, u32 *byte)
{
    const struct wish *w = wish_find(sound);
    u32 o, m;

    *byte = wish_wide(sound);
    if (!*byte || (w->flags & W_WANT)
        || mt_wtype_read(w->pad, w->rec, w->len, (w->flags & W_V2) ? 2u : 1u, &o, &m) != MT_WIDE)
        return 0;
    return WIDE_WORD(o, m);
}

void wish_wide_keep(u32 sound, u32 byte, u32 word)
{
    struct wish *w;

    if (!byte || !wish_add(sound) || !wish_take())
        return;
    if ((w = wish_find(sound)) != 0) {
        wish_mut_on();
        if (!word || wish_wide_put(w, word) < 0)
            w->pad = (u8)byte;
        wish_mut_off();
    }
    wish_give();
}

/* what the project's stamps say of the wide machines its kits use (stampw.c, bootw.c): those on a slot by the slot, those
 * on WT_UNKNOWN by their record */
void wish_project_wuses(struct mt_wuses *u)
{
    u32 n, t, o, m;

    mt_wuses_clear(u);
    for (n = 0; n < WISH_KITS; n++)
        for (t = 0; t < 16u; t++) {
            u32 at = WISH_KIT0 + WISH_KIT_BYTES * n + SOUND0 + WISH_SOUND * t, ty = LIVE_TYPE(at), word;
            const struct wish *w;
            if (ty >= WIDE_FIRST && ty < 0x80u) {
                if ((word = smp_wide_word(ty)) != 0)
                    mt_wuses_add(u, WIDE_OWNER(word), WIDE_MACHINE(word));
            } else if (ty == WT_UNKNOWN && (w = wish_find(at)) != 0 && WISH_WIDE(w->pad) && !(w->flags & W_WANT)
                       && mt_wtype_read(w->pad, w->rec, w->len, (w->flags & W_V2) ? 2u : 1u, &o, &m) == MT_WIDE)
                mt_wuses_add(u, o, m);
        }
}

/* (decision 4, the User 2026-12-18) a project's wide machines are never a reason to ask before it opens: a lamp's that is
 * not in is the missing-lamp dialog's (lmiss.c), after the load. Another firmware's own machines are (csrc/mtdata:
 * MT_WIDE_RUNS) */
int wish_wide_runs(mt_u32 owner, mt_u32 machine)
{
    (void)machine;
    return owner >= MT_OWNER_LAMP;
}

/* one of the playing kit's tracks a pass: a sound on a slot has its machine's number in its record */
static void keep_one(void)
{
    u32 t = keep_t++ & 15u, kit = KIT, live = kit + SOUND0 + WISH_SOUND * t, word;
    struct wish *w;

    if (!kit || (word = smp_wide_word(LIVE_TYPE(live))) == 0 || wish_wide_held(wish_find(live), word)
        || (!wish_find(live) && !wish_add(live)) || !wish_take())
        return;
    if ((w = wish_find(live)) != 0) {
        wish_mut_on();
        wish_wide_put(w, word);                 /* (-1: the save counts it) */
        wish_mut_off();
    }
    wish_give();
}

/* store.c wish_poll, every UI pass */
void wish_wide_poll(void)
{
    u32 kit, tracks = 0, k, n, t;

    if (wish_wide_lost != lost_said) {
        lost_said = wish_wide_lost;
        lc_msg_local("MACHINE NOT SAVED", 30u);
    }
    if (gen_seen != smp_wide_gen) {
        gen_seen = smp_wide_gen;
        wish_wide_ask();
    }
    if (!smp_wide_n)                            /* no wide machine is in: nothing to put, nothing to keep */
        return;
    keep_one();
    if (!walk_on || !wish_take())
        return;
    kit = KIT;
    for (k = 0, n = wish_n; k < n;) {           /* the first key >= walk_at */
        u32 mid = (k + n) >> 1;
        if (KEYS[mid] < walk_at)
            k = mid + 1u;
        else
            n = mid;
    }
    for (n = 0; n < PER_PASS && k < wish_n; n++, k++) {
        const struct wish *w = wish_entry(SLOTS[k]);
        u32 live = KEYS[k];
        if (!WISH_WIDE(w->pad) || !wish_home(live) || LIVE_TYPE(live) != WT_UNKNOWN || (t = slot_of(w)) == 0)
            continue;
        SET_TYPE(live, t);
        wish_wide_set++;
        wish_edits++;                           /* (the matrix lays its track out again) */
        if (live >= kit + SOUND0 && live < kit + SOUND0 + 16u * WISH_SOUND)
            tracks |= 1u << (live - kit - SOUND0) / WISH_SOUND;
    }
    if (k < wish_n)
        walk_at = KEYS[k];
    else
        walk_on = 0;
    wish_give();
    for (t = 0; t < 16u; t++)                   /* (after the lock: stock's copy calls what may take it) */
        if (tracks >> t & 1u)
            TO_VOICES(kit + SOUND0 + WISH_SOUND * t, t);
}
