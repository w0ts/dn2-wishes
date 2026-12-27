/* DIRECT JUMP (docs/design/ui/jump.md): a pattern cued with PTN + TRIG while the sequencer plays starts
 * at once, from where the playing pattern was (Elektron's rule), instead of at the end of
 * the playing pattern. Off unless the user turns it on: hold PTN and press YES (on) or NO (off);
 * the screen says DIRECT JUMP ON / OFF. The setting is the instrument's, kept in the mod's
 * own settings sector on the +Drive (SET_SECTOR, in our region), not in a project.
 *
 * Stock 1.11's sequencer tick (the timer ISR 0x400d987a) already does everything a pattern
 * change needs; this only moves WHEN it arms and WHERE the new pattern starts:
 *
 *   the cue (0x400fa3a6, the PTN view's single-pattern cue, jsr 0x400d9554)
 *       -> jmp_cue: stock's cue, then jmp_cued() arms if the setting is on and it plays
 *   the tick's "tick 2 of the step" test (0x400da56a, moveb 0x42c5b91e,%d1)
 *       -> jmp_tick: armed, on tick 2 (stock's) or a tick past it, takes the tick-2 path;
 *          already armed (ours, or stock's own change at the end), the switch is made ours
 *   that path's change-length test (0x400da5be, mvsw 0x42c5bab4,%d1)
 *       -> jmp_arm: armed and the queue's head is another pattern: straight to stock's
 *          arming (0x400da636), skipping the "is this the last step" test
 *   the switch, at the next step boundary (0x400da84a, lea 0x42c5b9c4,%a1)
 *       -> jmp_switch: for our jump, the start step (0x42c5b9c4) from jmp_position(), and
 *          stock's per-track position code reads the new pattern (a5)
 *   that code's end (0x400daa30, pea 0x401f6f35)
 *       -> jmp_tracks: each track goes on from its own step, wrapped by its new length
 *
 * Chains, songs and MIDI program changes cue through other callers of 0x400d9554 and never
 * arm, so they keep stock's behaviour; with the setting off nothing here changes what stock
 * does. Everything here is RAM in .data (the chunk has no BSS) and one 512-byte sector. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef short s16;
typedef unsigned char u8;
typedef signed char s8;

#if !defined(POOL_BYTES)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif

/* -- stock 1.11 ----------------------------------------------------------------------- */
#define PTN_VIEW_KEY ((int (*)(void *, void *))0x400FA88Au)   /* the PTN view's key handler */
#define KEY_HELD ((int (*)(u32))0x4011FAC4u)                  /* (code) -> 1 while held */
#define EV_PRESSED ((int (*)(void *))0x4011639Cu)              /* a fresh press, not a repeat */
#define EV_FUNC ((int (*)(void *))0x4011638Cu)                 /* FUNC held with it */
#define NOTE_100MS 20u                                          /* a notice's time in the MESSAGE box: 2 s */
#define K_YES 10u
#define K_NO 12u
#define K_FUNC 17u
#define K_PTN 23u

#define SEQ_PLAYING (*(volatile u32 *)0x42C5B918u)             /* 1 while it plays */
#define SEQ_PATTERN (*(volatile u32 *)0x42C5B9A0u)             /* the playing pattern */
#define SEQ_PREVIOUS (*(volatile u32 *)0x42C5B9A8u)            /* the one before the switch */
#define TRACK_NEXT ((volatile u16 *)0x42C5B9EAu)               /* each track's start step at a switch */
#define TRACK_CUR ((volatile u8 *)0x42C5B984u)                 /* each track's step now playing */
#define SEQ_COUNTER (*(volatile u16 *)0x42C5B91Cu)             /* the master counter, advanced at the boundary */
#define PAT_LENGTH 122196                                      /* s16: the pattern's (master) length */
#define PAT_MODE 122201                                        /* u8: 0 per pattern, else per track */
#define TRK_STRIDE 1701                                        /* the pattern's tracks, from +0 */
#define TRK_LENGTH 1164                                        /* s16: a track's length */

/* -- the +Drive -------------------------------------------------------------------------- */
#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)          /* (sector, bytes, buf) -> 0 ok */
#define BLK_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)
/* our region (link.c, lib.c): the stock store ends below 0x458000; the pool's image is
 * 0x600000 .. POOL_STORE_END; the library starts at 0x700000. The sector between them is
 * written by nothing else */
#define STOCK_STORE_END 0x458000u
#define POOL_STORE_END (0x600000u + 1u + POOL_BYTES / 512u)
#define LIB_SECTOR 0x700000u
#define SET_SECTOR 0x6FF000u
#define SET_MAGIC 0x444E3253u                                   /* 'DN2S': the mod's settings */
#define SET_VERSION 1u
#define SET_JUMP 1u                                             /* flags bit 0: DIRECT JUMP on */
#define SET_REMOTE_OFF 2u                                       /* flags bit 1: REMOTE CONTROL off (csrc/devtest/usbcfg.c) */
/* the startup menu's choice, as the bootstrap hands it to MAIN OS (its entry keeps it here for the whole boot):
 * bit 1 FACTORY RESET (bootstrap 0x80002fbc; also set when the factory armed one, 0x400f21c4), bit 0 EMPTY RESET */
#define BOOT_FLAGS (*(volatile u32 *)0x40287A60u)
#define BOOT_FACTORY_RESET 2u
#define SET_OWN (SET_JUMP | SET_REMOTE_OFF)                     /* the flags this file keeps itself */
/* the other flags (bit 2 up) are other settings' (set_flag, set_flag_put): bit 2 LIVE SELECT off (csrc/msel/live.c),
 * bit 3 VOICE BUDGET off (csrc/load/load.c), bit 11 AUTO-PREVIEW on (csrc/sampler/rec.c, 2026-12-02: WSET only), bit 12
 * USB CUE (csrc/devtest/usbcfg.c, 2026-12-05: WSET only) */
_Static_assert(SET_SECTOR >= POOL_STORE_END && SET_SECTOR < LIB_SECTOR && SET_SECTOR >= STOCK_STORE_END,
               "the settings sector lies in our region, between the pool's image and the library");
/* 2026-11-25, one sector one owner (Multitone's spec/data-rule.md 1.5): DN2S is upstream's (DIRECT JUMP's bit 0);
 * Wishes' own bits (1 REMOTE CONTROL OFF, 2 LIVE SELECT OFF, 3 VOICE BUDGET OFF, 4..10 the scope) live in WSET, a
 * sector of Wishes' range, at the same bit positions. The one-time move: while no WSET is on the +Drive, the bits
 * are DN2S's; the first poll that finds some there writes WSET, then DN2S without them. A WSET that checks is the
 * move's mark. */
#define WSET_SECTOR 0x5FFD00u
#define WSET_MAGIC 0x57534554u                                  /* 'WSET': Wishes' settings */
#define WSET_VERSION 1u
#define SET_WISHES 0x7FEu                       /* Wishes' bits 1..10 (1..3 above; 4..10 the scope's gain and span,
                                                 * csrc/scope/scope.c), in DN2S until the move */
#define SET_WISHES_W 0x1FFEu                    /* WSET's bits: those, bit 11 AUTO-PREVIEW (2026-12-02, the browser's;
                                                 * never in DN2S: upstream's v0.80 keeps its own AUTO-PREVIEW in DN2S's
                                                 * bit 1, which an earlier Wishes wrote as REMOTE CONTROL OFF) and bit 12
                                                 * USB CUE (2026-12-05, csrc/devtest/usbcfg.c: the row chosen, with stock's
                                                 * USB setting 2; WSET only) */
_Static_assert(WSET_SECTOR > 0x5FFC00u && WSET_SECTOR < 0x600000u,
               "WSET: Wishes' range, after the move record (0x5FFC00), below upstream's 0x600000");

/* the state, exported for the emulator check (scripts/emu_jump.py) */
u8 jmp_on __attribute__((section(".data"))) = 0;          /* the setting */
u8 jmp_armed __attribute__((section(".data"))) = 0;       /* a cue to take on the next tick */
u8 jmp_pending __attribute__((section(".data"))) = 0;     /* armed by us: the switch is ours */
u8 jmp_fix __attribute__((section(".data"))) = 0;         /* the tracks' steps to wrap */
u8 jmp_forced __attribute__((section(".data"))) = 0;      /* v0.40: the queue's path run past tick 2 */
u32 jmp_from __attribute__((section(".data"))) = 0;       /* the pattern playing when armed */
u32 jmp_to __attribute__((section(".data"))) = 0;         /* the pattern armed */
u32 jmp_count __attribute__((section(".data"))) = 0;      /* jumps made */
u32 jmp_last __attribute__((section(".data"))) = 0;       /* the last one's start step */
int jmp_loaded __attribute__((section(".data"))) = 0;     /* the sector read (or found absent) */
u8 jmp_dirty __attribute__((section(".data"))) = 0;       /* to be written */
u32 jmp_reads __attribute__((section(".data"))) = 0;      /* sectors read / written, for the check */
u32 jmp_writes __attribute__((section(".data"))) = 0;
/* 2026-11-12: REMOTE CONTROL (USB CONFIG, csrc/devtest/usbcfg.c): ON until the sector says OFF; a FACTORY RESET
 * turns it OFF. The sector keeps it inverted (bit 1 set = OFF), so a sector written before it, or none, reads ON */
u8 set_remote __attribute__((section(".data"))) = 1;
u8 set_reset_seen __attribute__((section(".data"))) = 0;   /* this boot was a FACTORY RESET (and it was applied) */
#ifdef WR_SEC_JUMP                                  /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC, 2026-12-12) */
static u32 *const sector = (u32 *)WR_SEC_JUMP;
#else
static u32 sector[128] __attribute__((section(".data")));
#endif
u32 set_bits __attribute__((section(".data"))) = 0;      /* the flags as read, kept when written */
static u32 dn2s_rest __attribute__((section(".data"))) = 0;   /* DN2S's bits 4.. as read: not ours, kept */
u8 set_move __attribute__((section(".data"))) = 0;       /* 2026-11-25: our bits found in DN2S: move them to WSET */
u32 set_moves __attribute__((section(".data"))) = 0;     /* moves made (the gate step reads it) */
static u32 set_changed __attribute__((section(".data"))) = 0;   /* bits set_flag_put changed before the sectors were
                                                                * read: the read keeps them, takes only the others */
/* 2026-12-04 (v1.0.1, the User: the cue screen's two knobs "remember the setting globally"): the cue's MIX and VOL in
 * WSET's word 4 (SET_CUE_TAG | vol << 8 | mix) with ~word 4 in word 5; words 0..3 as before, so an earlier build reads
 * this WSET as its own (and writes words 4.. as 0: the cue's values back to their defaults, nothing else lost). Put by
 * csrc/cue/cue.c when cue mode is left with a knob turned (set_cue_put), written by jmp_poll as every other setting */
#define SET_CUE_TAG 0x43550000u                                 /* 'CU' in the top half: the word holds the cue's two */
#define SET_CUE_MASK 0xFFFF0000u                                /* the tag; bit 15 the cue screen's MAIN, bit 7 its USB
                                                                * (2026-12-21: 1 ON; a build before reads such a word as
                                                                * none, its MIX and VOL at their defaults) */
u32 set_cue __attribute__((section(".data"))) = 0;      /* the word (0: none read or put) */
u32 set_cue_gen __attribute__((section(".data"))) = 0;  /* bumped when a read found one: cue.c takes it */
static u8 cue_put_early __attribute__((section(".data"))) = 0;   /* put before the read: the read keeps ours */

/* 2026-12-26 (csrc/wishes/mk2.c): a bit a slot, its project came from dn2mk2: one of dn2mk2's, or ours saved from one. WSET's
 * words 6..9. An earlier build writes them as 0: none */
u32 set_mk2[4] __attribute__((section(".data"))) = {0, 0, 0, 0};

void set_cue_put(u32 vol, u32 mix)
{
    set_cue = SET_CUE_TAG | (vol & 255u) << 8 | (mix & 255u);   /* (vol's bit 7: MAIN, mix's: USB, cue.c) */
    if (!jmp_loaded)
        cue_put_early = 1;                      /* written once the sectors are read (jmp_poll), as they are then */
    else
        jmp_dirty = 1;
}

/* another setting's flag in the sector: its value, and a change (written by jmp_poll) */
int set_flag(u32 bit)
{
    return (set_bits & bit) != 0;
}

void set_flag_put(u32 bit, int on)
{
    set_bits = on ? set_bits | bit : set_bits & ~bit;
    if (!jmp_loaded)
        set_changed |= bit;
    jmp_dirty = 1;
}

static int set_ok(void)
{
    return BLK_READY && BLK_SECTORS > SET_SECTOR;
}

static u32 set_check(const u32 *s)
{
    return ~s[0] ^ s[1] ^ s[2];
}

/* from the UI loop (page.c's wr_poll), every pass: the setting read once the device is up,
 * then written whenever it changed */
void jmp_poll(void)
{
    /* v0.40: stopped, nothing armed is kept for the next PLAY (the tick runs only while it
     * plays; a cue arms only while it plays; this and the cue are both the UI's) */
    if (SEQ_PLAYING != 1)
        jmp_armed = jmp_pending = 0;
    if ((BOOT_FLAGS & BOOT_FACTORY_RESET) && !set_reset_seen) {
        set_reset_seen = 1;                     /* OFF at once, before the device is up; written once it is */
        set_remote = 0;
        jmp_dirty = 1;
    }
    if (!set_ok())
        return;
    if (!jmp_loaded) {
        u32 sflags = 0, ours = 0;
        int svalid = 0, wvalid = 0;
        jmp_loaded = 1;
        if (BLK_READ(SET_SECTOR, 512u, sector) == 0) {
            jmp_reads++;
            if (sector[0] == SET_MAGIC && sector[1] == SET_VERSION && sector[3] == set_check(sector)) {
                svalid = 1;
                sflags = sector[2];
                dn2s_rest = sflags & ~(SET_JUMP | SET_WISHES);
            }
        }
        if (BLK_READ(WSET_SECTOR, 512u, sector) == 0) {
            jmp_reads++;
            if (sector[0] == WSET_MAGIC && sector[1] == WSET_VERSION && sector[3] == set_check(sector)) {
                wvalid = 1;
                ours = sector[2] & SET_WISHES_W;
                if ((sector[4] & SET_CUE_MASK) == SET_CUE_TAG && sector[5] == ~sector[4] && !cue_put_early) {
                    set_cue = sector[4];        /* the cue's MIX and VOL (cue.c takes them at its next poll) */
                    set_cue_gen++;
                }
                for (int k = 0; k < 4; k++)
                    set_mk2[k] = sector[6 + k];
            }
        }
        if (!wvalid) {
            ours = sflags & SET_WISHES;         /* not moved yet: they are still DN2S's */
            set_move = (u8)(svalid && ours);    /* ... and move once (nothing to move: nothing written) */
        }
        if (set_reset_seen) {                   /* the FACTORY RESET changes REMOTE CONTROL only */
            if (svalid)
                jmp_on = (sflags & SET_JUMP) != 0;
            set_bits = (ours & ~SET_OWN & ~set_changed) | (set_bits & set_changed);
        } else if (!jmp_dirty) {                /* nothing changed before the read: the sectors' settings */
            if (svalid)
                jmp_on = (sflags & SET_JUMP) != 0;
            set_remote = (ours & SET_REMOTE_OFF) == 0;
            set_bits = ours & ~SET_OWN;
        } else                                  /* a set_flag_put before the read: its bits kept, the others read */
            set_bits = (ours & ~SET_OWN & ~set_changed) | (set_bits & set_changed);
        if (cue_put_early) {                    /* the cue's put before the read: written now, the rest as read */
            cue_put_early = 0;
            jmp_dirty = 1;
        }
    }
    extern int smp_er_lock;                     /* v0.39: ERASE MOD DATA (erase.c): nothing written */
    if ((jmp_dirty || set_move) && !smp_er_lock) {
        for (int k = 0; k < 128; k++)
            sector[k] = 0;
        sector[0] = WSET_MAGIC;                 /* ours first: DN2S loses our bits only once WSET holds them */
        sector[1] = WSET_VERSION;
        sector[2] = (set_bits & SET_WISHES_W & ~SET_OWN) | (set_remote ? 0 : SET_REMOTE_OFF);
        sector[3] = set_check(sector);
        sector[4] = set_cue;                    /* the cue's word, kept as read (or put) */
        sector[5] = set_cue ? ~set_cue : 0u;
        for (int k = 0; k < 4; k++)
            sector[6 + k] = set_mk2[k];
        if (BLK_WRITE(WSET_SECTOR, 512u, sector) != 0)
            return;                             /* tried again next pass */
        jmp_writes++;
        sector[0] = SET_MAGIC;
        sector[1] = SET_VERSION;
        for (int k = 4; k < 10; k++)            /* WSET's alone (DN2S as before: words 4.. 0) */
            sector[k] = 0;
        sector[2] = dn2s_rest | (jmp_on ? SET_JUMP : 0);
        sector[3] = set_check(sector);
        if (BLK_WRITE(SET_SECTOR, 512u, sector) != 0)
            return;
        jmp_writes++;
        if (set_move)
            set_moves++;
        jmp_dirty = 0;
        set_move = 0;
    }
}

/* our notices go in live control's MESSAGE box (msg.c lc_msg_local, 2 s as usbnote.c), never the PTN view's stock message line
 * (the User, 2026-12-03: "all of them"; 2026-12-02: "use the popup layout we use everywhere else") */
static void say(const char *text)
{
    extern void lc_msg_local(const char *text, u32 dur_100ms);
    lc_msg_local(text, NOTE_100MS);
}

/* v0.64 KEYBOARD HOLD (rec.c smp_ui_pop catches PTN + KEYBOARD: stock takes KEYBOARD before
 * any view): its message on the PTN view's line, that view found in the screen's list by its
 * class (0x40200cd4, measured: put at the list's end when PTN goes down; rec.c smp_view_of) */
#define PTN_VIEW_VT 0x40200CD4u
u32 kh_close __attribute__((section(".data"))) = 0;
void jmp_hold_say(u32 on)
{
    extern u32 smp_view_of(u32 want);
    u32 v = smp_view_of(PTN_VIEW_VT);
    if (v)
        say(on ? "KB HOLD ON" : "KB HOLD OFF");
}

/* v0.81 (QA 2026-12-02, docs/research/storage/poweron-restore.md): the power-on restore's record, read-only.
 * Power-on restores the working project from the mirror image a power-fail routine dumped to
 * one of two eMMC banks, never from the +Drive. Taken once, at the first rec_poll after boot
 * (the restore has run; nothing of ours touches it): stock's boot flags, the bank it read, its
 * "restore failed" and "header rejected" words, and how many of the mirror's 129 kit records
 * hold any machine but FM TONE (0 when every kit came back as stock's default). Shown with PTN held + FUNC + NO as stock's own
 * pop-up. Nothing here writes anything but these words.
 * OS 1.12 (up085): upstream's 1.11 addresses ported with port_os112.py (0x40287520 and 0x40295b0c
 * +0x540 with their code region, the BSS words +0x1000; each 1.12 word has as many absolute users in
 * 1.12 as the 1.11 word in 1.11). A read-out on request, not a notice: stock's pop-up as upstream's,
 * as smp_page.c's Name=value read-outs (our notices go in msg.c's box). */
#define BOOT_FLAGS (*(volatile u32 *)0x40287A60u)
#define BOOT_BANK (*(volatile u32 *)0x4029604Cu)
#define BOOT_FAILED (*(volatile u32 *)0x405CE858u)
#define BOOT_REJECTED (*(volatile u32 *)0x42432D44u)
#define MIRROR_KITS ((const volatile u8 *)(0x405CE96Cu + 0xAE0200u))
#define POPUP_SHOW ((void (*)(u32, const char *, ...))0x400562E6u)
#define POPUP_HOLDER (*(volatile u32 *)0x446488C8u)
u32 boot_rec[6] __attribute__((section(".data"))) = {0, 0, 0, 0, 0, 0};  /* taken, flags, bank, failed, rejected, kits not all FM TONE */
u32 boot_shown __attribute__((section(".data"))) = 0;                    /* (for the gate) */

void boot_rec_take(void)
{
    if (boot_rec[0])
        return;
    u32 fm = 0;
    for (u32 k = 0; k < 129u; k++) {
        const volatile u8 *kit = MIRROR_KITS + 0x2A00u * k;
        u32 t = 0;
        while (t < 16u && kit[0x3Cu + 0x167u * t + 244u] == 0)
            t++;
        fm += t != 16u;
    }
    boot_rec[1] = BOOT_FLAGS;
    boot_rec[2] = BOOT_BANK;
    boot_rec[3] = BOOT_FAILED;
    boot_rec[4] = BOOT_REJECTED;
    boot_rec[5] = fm;
    boot_rec[0] = 1;
}

/* the PTN view's key handler (its vtable slot 0x40200cdc points here): PTN held, a fresh
 * YES or NO without FUNC sets DIRECT JUMP on or off (stock: either closes the PTN view);
 * v0.81: PTN held, FUNC + NO shows the power-on record; everything else is stock's */
int jmp_key(void *view, void *ev)
{
    u32 code = *(u32 *)((u8 *)ev + 12);
    if (kh_close == 2) {                        /* v0.64: rec.c's NO after PTN + KEYBOARD: stock's */
        kh_close = 0;
        return PTN_VIEW_KEY(view, ev);
    }
    if ((code == K_YES || code == K_NO) && EV_PRESSED(ev) && !EV_FUNC(ev)
        && KEY_HELD(K_PTN) && !KEY_HELD(K_FUNC)) {
        jmp_on = code == K_YES;
        jmp_dirty = 1;
        say(jmp_on ? "DIRECT JUMP ON" : "DIRECT JUMP OFF");
        return 1;
    }
    if (code == K_NO && EV_PRESSED(ev) && KEY_HELD(K_FUNC) && KEY_HELD(K_PTN) && boot_rec[0]) {
        u32 p = POPUP_HOLDER;
        if (p) {
            POPUP_SHOW(p, "BOOT B%d F%x R%d H%d K%d", (int)boot_rec[2], boot_rec[1],
                       (int)(boot_rec[3] != 0), (int)(boot_rec[4] != 0), (int)boot_rec[5]);
            boot_shown++;
        }
        return 1;
    }
    return PTN_VIEW_KEY(view, ev);
}

/* after stock's cue (jmp_cue in hooks.S): arm if the setting is on and the sequencer plays */
void jmp_cued(void)
{
    if (jmp_on && SEQ_PLAYING == 1) {
        jmp_armed = 1;
    } else {
        jmp_armed = 0;
        jmp_pending = 0;
    }
}

/* at the switch (jmp_switch): -> the new pattern's start step, or -1 when the switch is not
 * one we made ours (then stock's 0 stands). Ours: armed by jmp_arm, or stock's own change
 * at the pattern's end that a cue came after (jmp_tick); either way from jmp_from, and to
 * whatever the switch installs (v0.40: not only jmp_to -- a second cue before the boundary
 * replaces the first in stock's list, and the switch takes it). Elektron's DIRECT JUMP rule: the new pattern
 * goes on from where the playing one was. The switch is at a step boundary, after this
 * boundary's step of the playing pattern has been taken, so the step that starts is the one
 * after it: per pattern, the playing pattern's step (each track's, 0x42c5b984) + 1; per
 * track, its master counter (0x42c5b91c, already advanced: 0 after a wrap is its length).
 * Wrapped by the new pattern's length (stock: 1 or less is no wrap, INF). Each track's own
 * start comes after (jmp_wrap_tracks). The cue is taken: nothing stays armed */
int jmp_position(void)
{
    u32 p = SEQ_PATTERN;
    if (!p || !jmp_from || p == jmp_from || SEQ_PREVIOUS != jmp_from)
        return -1;
    jmp_armed = 0;
    jmp_to = p;
    const u8 *pat = (const u8 *)p, *old = (const u8 *)jmp_from;
    u32 next;
    if (old[PAT_MODE] == 0) {
        next = (u32)TRACK_CUR[0] + 1u;
    } else {
        next = SEQ_COUNTER;
        s16 olen = *(const s16 *)(old + PAT_LENGTH);
        if (next == 0 && olen > 1)
            next = (u32)olen;
    }
    s16 len = *(const s16 *)(pat + PAT_LENGTH);
    if (len > 1)
        next %= (u32)len;
    jmp_fix = 1;
    jmp_last = next;
    jmp_count++;
    return (int)next;
}

/* after stock's per-track positions (jmp_tracks): each track goes on from its own step in the
 * playing pattern, the step after it, wrapped by its length in the new one (the pattern's,
 * per pattern; the track's, per track) */
void jmp_wrap_tracks(void)
{
    const u8 *pat = (const u8 *)SEQ_PATTERN;
    if (!pat)
        return;
    int per_track = pat[PAT_MODE] != 0;
    for (int t = 0; t < 16; t++) {
        s16 len = per_track ? *(const s16 *)(pat + TRK_STRIDE * t + TRK_LENGTH)
                            : *(const s16 *)(pat + PAT_LENGTH);
        u32 next = (u32)(u8)(TRACK_CUR[t] + 1u);
        if (len >= 1)
            next %= (u32)(u16)len;
        TRACK_NEXT[t] = (u16)next;
    }
}
