/* 2.0 load on use, the ColdFire's part (docs/design/dsp-load/plugins.md 10.3; dnfw.waverider.lou is the reference: its
 * `plan` is this file's planner, test/test_lou.py holds them together). The User's decisions of 2026-12-14: the DSP's L2
 * pool holds only the genies the project's tracks, inserts and FX swaps use; a genie is copied in when something picks it
 * and leaves when nothing uses it; no genie runs from DDR; a genie that does not fit is refused (its track stays silent,
 * an insert passes dry) and POOL FULL shows; a genie a voice still plays is never evicted.
 *
 * All of it runs in the UI pass (lou_poll, page.c wr_poll), never in the audio interrupt (2026-12-15, the click: the plan
 * ran in link.c smp_tdm every 8 periods and took the interrupt past the USB fill's deadline: 4-8 frames of the next-but-one
 * half went out in every 8th period on USB audio, worse with fewer genies wanted). The interrupt only sends the page
 * (link.c lou_take) and takes wr_ld's answer (lou_in). The clock is link.c's periods (smp_periods).
 * Every LOU_EVERY periods, once wr_ld serves (its page's ST 5) and no request is in flight:
 *   wanted   the units the 16 tracks' machine types (L_TYPE), their insert slots (ins_sel) and FX 1/3's swaps (fxs_get)
 *            use, in track order, each once (lamps.c's unit table: a unit's genie word -> its type): one pass over the
 *            tracks (want_all), each unit's first track
 *   plan     every held unit no one wants unloaded first (but a slot whose UNLOAD the DSP refused lately: a voice still
 *            sounds it; tried again after KEEP periods, doubled at each refusal in a row up to KEEP_MAX), then each
 *            wanted unit not held loaded, first-fit in the pool's blocks (LOU_PLACE_ALIGN), into a free slot; a unit
 *            that does not fit is refused by the plan: POOL FULL. The room of a slot whose UNLOAD was refused before is
 *            given to no LOAD until the DSP says the slot is free (finding D, 2026-12-14: a waiting genie asked for
 *            ~16 times a second beside an UNLOAD refused each time)
 *   request  one page of 4 + 2 m words at LOU_REQ_OFF (link.c sends it, INS_REPEAT times), seq 1, 2, ...; the same
 *            page again after RESEND periods with no answer
 * The answer is wr_ld's page 1 (link.c: an OUT_TAG page in the debug monitor's mailbox packet, lou_in): DONE the seq,
 * LIVE the slots that hold a unit. What the pool holds is LIVE's, nothing else: a LOAD the DSP refused (its own checks)
 * leaves its slot free and is asked again at the next plan; a refused UNLOAD leaves it held and kept.
 * POOL FULL (our message box, csrc/livectl/msg.c lc_msg_local) is said once for each refusal, from the UI pass (lou_poll,
 * page.c), never over a stock dialog: a unit refused while it waits is said once (lou_said), again only after it stopped
 * waiting (no longer wanted, or placed) and was refused anew. dnfw.waverider.lou next_wait / Notices are the reference.
 * The box names a machine only while it is refused (note_true): LIVE SELECT puts each machine MACHINE SEL's cursor rests on
 * on the track, so a refusal may be over before its text is said or its 2 s are up. While the cursor is on its way to
 * another row nothing is said (msel_moving): the track still holds the row passed (the DN2: POOL FULL: MD over ORGAN).
 * In use (the DSP's W_INUSE, ldserve x_inuse): a voice slot SOUNDING the genie, not one whose word still names it after
 * its sound died away (the User, 2026-12-14: "silent voices let go").
 * (2.0 stage 2) A unit's genie word is an id and a part (dnfw.waverider.lou key_of): the units of one key are the parts
 * of one genie (MACHINEDRUM: events part 0, render part 1). A genie is placed whole or not at all, its parts in part
 * order (the DSP refuses a later part while no part of its genie is LIVE: ldserve x_key); a part is unloaded only once
 * no later part of its genie is held. The pool has LOU_BLOCKS blocks (A, B, C: as many as dnfw.waverider.lou.blocks
 * lists), the library up to LD_MAX_UNITS units (64: two words a unit mask). */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#if !defined(LOU_AREA) || !defined(LOU_REQ_OFF) || !defined(LOU_BLOCKS) || !defined(LOU_BLK) || !defined(LOU_KEY_MASK) \
    || !defined(LD_MAX_UNITS) || !defined(INS_DESC_BYTES) || !defined(LOU_ALIAS) || !defined(LOU_ALIAS_KEY)
#error "the constants are passed by the build (dnfw.waverider.cpage)"
#endif

#ifdef LOU_HOST                                 /* (test/test_lou_c.py: test/lou_host.c includes this file on the host) */
#define D_
extern signed char lou_host_type[16];
#define L_KIT 1u
#define L_TYPE(t) (lou_host_type[t])
extern int lou_host_pv;                         /* (the host's preview: a type, -1 none) */
#define pv_type() lou_host_pv
#define UI_TRACK_ 0u
#else
#define D_
#define L_KIT (*(volatile u32 *)0x800052A0u)
#define L_TYPE(t) (*(volatile signed char *)(L_KIT + 52u + 1163u * (u32)(t) + 0xDEu))
#define UI_TRACK_ ((u32)(*(volatile u8 *)0x42432A6Cu & 15u))
#endif

#define LOU_EVERY 8u                            /* periods between plans */
#define KEEP 75u                                /* periods a slot whose UNLOAD was refused is first left alone (50 ms) */
#define KEEP_MAX 1500u                          /* ... doubled at each refusal in a row, up to 1 s */
#define RESEND 1500u                            /* periods without an answer before the request goes again (1 s) */
#define ST_SERVING 5u
#define ST_BADLIB 6u                            /* (dnfw.waverider.loader ST_BADLIB, ST_L1, ST_X2) the DSP's loader stopped for good: */
#define ST_X2 8u                                /* the library refused, or its own code did not sum: no lamp plays */
#define INS_SLOTS 2
#define FX_SWAPS 3
#define NOTE_100MS 20u                          /* POOL FULL in the box: 2 s */
#define ROOM_100MS 50u                          /* NO ROOM after power-on: 5 s */

extern u32 smp_lamps_units, smp_lamps_umach[], smp_lamps_ucode[];
extern u32 smp_lamps_uarea[][LD_AREA_MAX];          /* (10.9) lamps.c: each unit's areas (lou.area_word) */
extern u16 smp_lamps_ukey[][LD_AREA_MAX];           /* (10.9) and their F_SHARED keys */
extern int smp_tables;
extern u8 ins_sel[16][INS_SLOTS];
extern int fxs_get(int t, int k);
extern void lc_msg_local(const char *text, u32 dur_100ms);
extern u32 lc_msg_seq(void);                    /* (msg.c) the newest message's number */
extern int lc_msg_end(u32 seq);                 /* ... message SEQ off the screen if it is (still) there -> 1 */
extern int msel_moving(void);                   /* (msel.c) LIVE SELECT: a list's cursor is on its way, no pick yet */
extern int fxg_wants_track(int t, u32 key);     /* (csrc/inserts/genies.c) track T wants a filter genie KEY */
extern int fxg_wants_global(u32 key);           /* (genies.c) a send FX's TYPE wants genie KEY, whatever the tracks */
extern u32 fxg_track_word(int t);               /* (genies.c) all fxg_wants_track reads of track T, in one word */
extern u32 fxg_global_word(void);               /* (genies.c) all fxg_wants_global decides on, in one word */
extern u32 smp_lamps_gen;                       /* (lamps.c) bumped by every smp_lamps_build: the units' table changed */
extern void slk_poll(u32 now);                   /* (locks.c) the sound locks of the playing and the next pattern, looked up */
extern void slk_types(u32 *m);                   /* ... the machine types they play, a bit each, into M's four words */
extern u32 slk_gen;                              /* ... goes up when they change */

#define MW ((LD_MAX_UNITS + 31u) / 32u)         /* words of a unit mask */
#define BIT(m, k) ((m)[(k) >> 5] >> ((k) & 31u) & 1u)
#define SETB(m, k) ((m)[(k) >> 5] |= 1u << ((k) & 31u))
#define NOKEY 0u                                /* (g_key) no genie this base knows */

static const u32 blk[LOU_BLOCKS][2] = LOU_BLK;  /* the pool's blocks [lo, hi), none empty */
static const u32 ddr_blk[LOU_DDR_BLOCKS + 1u][2] = LOU_DDR_BLK;   /* (10.9) the DDR areas' pool */
static const u32 l1_blk[LOU_L1_BLOCKS + 1u][2] = LOU_L1_BLK;      /* (10.9) the L1 areas' */
_Static_assert(LOU_BLOCKS >= 1u && LOU_SLOTS <= 32u, "the pool: a block at least, a slot a bit of LIVE");

/* the DSP's answer (page 1), as last read */
u32 lou_st D_ = 0, lou_done D_ = 0, lou_live D_ = 0, lou_loading D_ = 0, lou_why D_ = 0, lou_inuse D_ = 0,
    lou_refd D_ = 0, lou_pages D_ = 0;
/* what the pool holds: slot -> unit + 1 (0 free), its place; the request in flight */
static u8 s_unit[LOU_SLOTS] D_;
static u32 s_place[LOU_SLOTS] D_, s_keep[LOU_SLOTS] D_;
static u32 s_wait[LOU_SLOTS] D_;                /* (a slot's UNLOAD refused) its wait now, 0: never refused */
static u8 q_unit[LOU_SLOTS] D_;                 /* (the request's LOADs: slot -> unit + 1, its place) */
static u32 q_place[LOU_SLOTS] D_;
static u32 s_ap[LOU_SLOTS][LD_AREA_MAX] D_, q_ap[LOU_SLOTS][LD_AREA_MAX] D_;   /* (10.9) each area's place, 0 none */
u32 lou_req[4u + 2u * LOU_OPS_MAX] D_;          /* the request page */
u32 lou_req_n D_ = 0;                           /* its words (0: none) */
u32 lou_left D_ = 0;                            /* link.c: the page's sends still to go (INS_REPEAT, counted down) */
static u32 *q_at D_;                            /* (plan) where op writes the next op */
static u32 leaving D_;                          /* (plan, 10.9) the slots this request UNLOADs, refused before or not */
u32 lou_seq D_ = 0, lou_sent_at D_ = 0, lou_new D_ = 0;   /* lou_new: link.c sends the page (lou_take) */
u32 lou_reqs D_ = 0, lou_notes D_ = 0;           /* (the checks) requests made; notices shown */
u32 lou_resent D_ = 0;                          /* (the LAMPS page) the request in flight's resends: no answer in RESEND */
u32 lou_full[MW] D_;                            /* units the plan refuses (bit k) */
u32 lou_noslot[MW] D_;                          /* (2026-12-29) ... of them, those refused for want of a slot: every one of
                                                 * the LOU_LAMP_SLOTS held (no LOAD is sent: wr_ld's REFUSED stays 0) */
u32 lou_noslots D_ = 0;                         /* (the checks) plans where a genie was newly refused for want of a slot */
static u32 no_slot D_;                          /* (try_genie) its genie failed for want of a free slot */
static u32 lou_said[MW] D_;                     /* units POOL FULL was said for, still waiting (bit k) */
static u32 last_at D_ = 0, note_due D_ = 0;
static u32 sig_epoch D_ = 1;                    /* (plan_due) answered's count: what the pool holds may have changed */
u32 note_new[MW] D_;                            /* (POOL FULL's text) units newly refused since it was last said */
static u32 note_box[MW] D_;                     /* (note_true) the units the box last told of */
static u32 note_seq D_ = 0, note_key D_ = 0;    /* its message's number, and the key it names + 1 (0: nothing to take down) */
u8 lou_want[LD_MAX_UNITS] D_;                        /* (plan) unit k's first track + 1, 0: no track wants it (want_all) */
u16 u_key[LD_MAX_UNITS] D_;                     /* (want_all) unit k's key (g_key), its part */
static u8 u_part[LD_MAX_UNITS] D_;

/* written by the audio interrupt (link.c, lou_in), read here in the UI pass: read once each, as they are now */
#define ISR_(x) (*(volatile u32 *)&(x))
#define LOU_ORDER() __asm__ volatile ("" ::: "memory")   /* (the page's words stored before lou_req_n, it before lou_new) */
extern volatile u32 smp_periods;

/* link.c: an OUT_TAG page (u[0] its seq, then word k = u[1 + 2k] | u[2 + 2k] << 16) */
void lou_in(const u16 *u)
{
    u32 seq = u[0];
    lou_st = seq & 0xFFu;
    if (((seq >> 8) & 0xFu) != 1u)
        return;
    u32 w[7];
    for (u32 k = 0; k < 7u; k++)
        w[k] = (u32)u[1 + 2 * k] | (u32)u[2 + 2 * k] << 16;
    lou_loading = w[2];
    lou_why = w[3];
    lou_inuse = w[4];
    lou_live = w[5];
    lou_refd = w[6];
    lou_done = w[0];                            /* (last: DONE says LIVE is this request's) */
    lou_pages++;
}

/* link.c: the request page to send (INS_REPEAT times) -> its words, or 0 */
u32 lou_take(const u32 **w)
{
    if (!lou_new)
        return 0;
    lou_new = 0;
    *w = lou_req;
    return lou_req_n;
}

/* The preset preview (the User's 2.0 report, 2026-12-16: browsing presets on 2.0 played nothing). Stock's LOAD PRESET list
 * loads the highlighted preset at each cursor move (0x400f742c: the library's load, then 1,163 bytes into one of two
 * preview sounds, 0x400db5b0's double buffer at 0x42c64cd0, the index at 0x42c64ccc flipped) and plays that sound on the
 * active track's voices: the kit's sound, and so L_TYPE, never changes, and a genie wanted only for the kit's types was
 * never loaded for it (measured in the emulator, scripts/emu_preset_preview.py; plugins.md 10.10). The preview's
 * machine type (the buffer written last: the one the index no longer names) is wanted, on the active track, while stock's
 * preset list (its view class, PV_LIST_VT) is on the screen. When the list closes, or the cursor moves on, the type is no
 * longer wanted and goes as a track's would (the DSP keeps it while a voice still sounds it: W_INUSE). */
#define PV_LIST_VT 0x401EE154u                  /* stock 1.12: the preset list's view (PRESET > LOAD's) */
#define PV_SCREEN_OFF 20u                       /* the screen object: its views' list head (+20), each node's view at +8 */
#define PV_BUF 0x42C64CD0u                      /* stock 1.12: the two preview sounds (1,163 bytes each) */
#define PV_IDX (*(volatile u32 *)0x42C64CCCu)   /* ... the one the next load writes (0x400db5b0 flips it) */
int lou_pv_type D_ = -1;                        /* (the checks) the type the last plan wanted for the preview, -1 none */
u32 lou_pv_wants D_ = 0;                        /* (the checks) plans that wanted a previewed genie */

#ifndef LOU_HOST
extern void *wr_screen_obj;

/* stock's preset list on the screen: one of the screen's views (its list from the head at +20, each node's view at +8)
 * is of the list's class. Bounded: 16 nodes, each a RAM pointer */
static int pv_list_up(void)
{
    u32 s = (u32)wr_screen_obj, head, node;
    if (s < 0x40000000u || s >= 0x48000000u || (s & 1u))
        return 0;
    head = s + PV_SCREEN_OFF;
    node = *(volatile u32 *)head;
    for (int i = 0; i < 16 && node != head; i++) {
        if (node < 0x40000000u || node >= 0x48000000u || (node & 1u))
            return 0;
        u32 v = *(volatile u32 *)(node + 8u);
        if (v >= 0x40000000u && v < 0x48000000u && !(v & 1u) && *(volatile u32 *)v == PV_LIST_VT)
            return 1;
        node = *(volatile u32 *)node;
    }
    return 0;
}

/* the previewed preset's machine type, -1 when the list is not up */
static int pv_type(void)
{
    if (!pv_list_up())
        return -1;
    return *(volatile signed char *)(PV_BUF + 1163u * (1u - (PV_IDX & 1u)) + 0xDEu);
}
#endif

static u32 span(u32 k) { return (4u * smp_lamps_ucode[k] + LOU_SPAN_ALIGN - 1u) & ~(LOU_SPAN_ALIGN - 1u); }

static u32 units_n(void) { return smp_lamps_units < LD_MAX_UNITS ? smp_lamps_units : LD_MAX_UNITS; }

/* a unit's genie word G -> its key (dnfw.waverider.lou.key_of, ldserve x_key): a machine genie's type, any other genie's
 * id; NOKEY for a word this base knows no genie by */
static u32 g_key(u32 g)
{
    u32 id = g & LOU_ID_MASK, pg = id >> LOU_KEY_PAGE;
    if (g >> LOU_PART_SHIFT >= LOU_PARTS_MAX || pg >= 32u || !(LOU_KEY_MASK >> pg & 1u))
        return NOKEY;
    return (id & ~(LOU_MACH_SPAN - 1u)) == LOU_MACH_ID ? id - LOU_MACH_ID : id;
}

/* unit K's genie: its units in part order into OUT -> their count; 0 when its parts are not 0, 1, ... with none missing
 * (a part's lamp refused: the genie is never asked for, the DSP would refuse its later part at every plan) */
static u32 parts_of(u32 k, u8 *out)
{
    u32 n = units_n(), np = 0;
    if (u_key[k] == NOKEY) {
        out[0] = (u8)k;
        return 1;
    }
    for (u32 p = 0; p < LOU_PARTS_MAX; p++) {
        u32 at = np;
        for (u32 j = 0; j < n && np == at; j++)
            if (u_key[j] == u_key[k] && u_part[j] == p)
                out[np++] = (u8)j;
        if (np == at)
            break;
    }
    for (u32 j = 0; j < n; j++)
        if (u_key[j] == u_key[k] && u_part[j] >= np)
            return 0;
    return np;
}

/* a later part of unit K's genie held by a slot (K is unloaded only once none is) */
static int later_held(u32 k)
{
    for (u32 s = 0; s < LOU_SLOTS; s++) {
        u32 j = s_unit[s] - 1u;
        if (s_unit[s] && j < units_n() && u_key[k] != NOKEY && u_key[j] == u_key[k] && u_part[j] > u_part[k])
            return 1;
    }
    return 0;
}

#define LOCKS_T 17u                             /* (lou_want) wanted by a sound lock alone: planned after the 16 tracks' */
/* lou_want[k] = the first track (+ 1) whose machine type, insert slot or FX swap uses unit k, 0 if none: one pass over the
 * tracks, each track's six words read once (the planner asked a 16-track scan per unit and track before: ~16 x units
 * scans a plan) */
/* (2.1, the dt2 lamp) the type alias (dnfw.waverider.lou ALIAS): machine type TY as a machine genie's key sees it: a
 * sample type (9..13, 17) is the sample engines' one key (LOU_ALIAS_KEY, ONESHOT's 8), any other its own */
static u32 t_key(u32 ty)
{
    return ty < 32u && (LOU_ALIAS >> ty & 1u) ? LOU_ALIAS_KEY : ty;
}

static void want_all(void)
{
    u32 n = units_n(), left = 0;
    for (u32 k = 0; k < n; k++) {
        lou_want[k] = 0;
        u_key[k] = (u16)g_key(smp_lamps_umach[k]);
        u_part[k] = (u8)(smp_lamps_umach[k] >> LOU_PART_SHIFT);
        if (u_key[k] >= LOU_INS_KEY && fxg_wants_global(u_key[k]))
            lou_want[k] = 1;                         /* (a send FX's TYPE: as the first track's) */
        else if (u_key[k] != NOKEY)
            left++;
    }
    for (int t = 0; t < 16 && left; t++) {
        u32 y[INS_SLOTS + FX_SWAPS], ty = ~0u;
        for (int j = 0; j < INS_SLOTS; j++)
            y[j] = ins_sel[t][j];
        for (int j = 0; j < FX_SWAPS; j++)
            y[INS_SLOTS + j] = (u32)fxs_get(t, j);
        if (L_KIT)
            ty = (u32)(int)L_TYPE(t);
        for (u32 k = 0; k < n; k++) {
            if (lou_want[k] || u_key[k] == NOKEY)
                continue;
            u32 key = u_key[k], hit = 0;
            if (key < LOU_INS_KEY)              /* a machine genie: the track's type */
                hit = t_key(ty) == key;
            else if (key < LOU_MACH_ID) {       /* an insert genie: an insert slot or an FX swap */
                for (int j = 0; j < INS_SLOTS + FX_SWAPS; j++)
                    hit |= y[j] == key - LOU_INS_KEY;
            } else                              /* a filter genie, FILTER 2 */
                hit = fxg_wants_track(t, key) != 0;
            if (hit) {
                lou_want[k] = (u8)(t + 1);
                left--;
            }
        }
    }
    u32 lk[4];                                  /* the machines the patterns' sound locks play (locks.c) */
    slk_types(lk);
    if (lk[0] & LOU_ALIAS)                      /* (the alias) a lock that plays a sample type wants the engines' genie */
        lk[LOU_ALIAS_KEY >> 5] |= 1u << (LOU_ALIAS_KEY & 31u);
    for (u32 k = 0; k < n; k++)
        if (!lou_want[k] && u_key[k] != NOKEY && u_key[k] < 128u && lk[u_key[k] >> 5] >> (u_key[k] & 31u) & 1u)
            lou_want[k] = LOCKS_T;
    int pv = pv_type();                         /* the preset list's preview: its type, on the active track */
    lou_pv_type = pv;
    if (pv < 0)
        return;
    u32 any = 0;
    for (u32 k = 0; k < n; k++)
        if (u_key[k] != NOKEY && u_key[k] < LOU_INS_KEY && u_key[k] == t_key((u32)pv)) {
            any = 1;
            if (!lou_want[k])
                lou_want[k] = (u8)(UI_TRACK_ + 1u);
        }
    lou_pv_wants += any;
}

/* (10.9) unit K's area J: its room in bytes (0: none, or a const area: no room) and its kind */
static u32 a_bytes(u32 k, u32 j)
{
    u32 w = smp_lamps_uarea[k][j];
    return (w >> LOU_AW_KIND_SHIFT) == LD_A_CONST ? 0u : (w & LOU_AW_WORDS_MASK) << 2;
}

/* slot S's room I (0 its code, 1 + j its area j) as held (but GONE's) or asked for by this request -> [*lo, *hi), 0 none */
static int room_of(u32 s, u32 i, u32 gone, u32 *lo, u32 *hi)
{
    int held = s_unit[s] && !(gone >> s & 1u);
    u32 u = held ? s_unit[s] : q_unit[s];
    if (!u)
        return 0;
    if (!i) {
        *lo = held ? s_place[s] : q_place[s];
        *hi = *lo + span(u - 1u);
        return 1;
    }
    u32 at = held ? s_ap[s][i - 1u] : q_ap[s][i - 1u];
    if (!at)
        return 0;
    *lo = at;
    *hi = at + a_bytes(u - 1u, i - 1u);
    return 1;
}

/* the lowest place on ALIGN, block by block of B (NB blocks), where BYTES fit beside every room held (but GONE's) and
 * the request's so far -> the place, or 0 (dnfw.waverider.lou.fit). BACK: the last block first (an L2 area of
 * LOU_AREA_BIG bytes or more, lou.place_areas) */
static int clash(u32 at, u32 bytes, u32 gone)
{
    for (u32 s = 0; s < LOU_SLOTS; s++)
        for (u32 i = 0; i <= LD_AREA_MAX; i++) {
            u32 lo, hi;
            if (room_of(s, i, gone, &lo, &hi) && at < hi && at + bytes > lo)
                return 1;
        }
    return 0;
}
static u32 fit(const u32 (*b)[2], u32 nb, u32 bytes, u32 align, u32 gone, int back)
{
    for (u32 i_ = 0; i_ < nb; i_++) {
        u32 k = back ? nb - 1u - i_ : i_, lo = b[k][0], hi = b[k][1], best = 0;
        for (u32 s = 0; s <= LOU_SLOTS; s++)    /* the block's start, then each held end rounded up */
            for (u32 i = 0; i <= (s < LOU_SLOTS ? LD_AREA_MAX : 0u); i++) {
                u32 c = lo, l0, h0;
                if (s < LOU_SLOTS) {
                    if (!room_of(s, i, gone, &l0, &h0) || h0 < lo || h0 >= hi)
                        continue;
                    c = h0;
                }
                c = (c + align - 1u) & ~(align - 1u);
                if (c + bytes <= hi && (!best || c < best) && !clash(c, bytes, gone))
                    best = c;
            }
        if (best)
            return best;
    }
    return 0;
}
#include "lou_tab.h"                            /* the room of stock's WAVETONE and SWARMER tables */
/* (2.1, the main session 2026-12-25) BACK: from the last block back, the tables' room still last: the sample engines'
 * lamp (22.7 KB of code, no area) leaves the first blocks to the lamps' states (dnfw.waverider.lou.plan, BACK) */
static u32 first_fit(u32 bytes, u32 gone, int back)
{
    u32 at = fit(blk, LOU_BLOCKS, bytes, LOU_PLACE_ALIGN, gone, back);
    return at ? at : tab_fit(bytes, LOU_PLACE_ALIGN, gone);
}

/* (10.9, the main session 2026-12-15) KEY's grant among the rooms held (but GONE's) and asked for: its place, and
 * *bytes its largest room; 0 none (dnfw.waverider.lou.grants_of) */
static u32 grant(u32 key, u32 gone, u32 *bytes)
{
    u32 at = 0;
    *bytes = 0;
    for (u32 s = 0; s < LOU_SLOTS; s++)
        for (u32 j = 0; j < LD_AREA_MAX; j++) {
            u32 lo, hi, u = s_unit[s] && !(gone >> s & 1u) ? s_unit[s] : q_unit[s];
            if (!u || smp_lamps_ukey[u - 1u][j] != key || !room_of(s, j + 1u, gone, &lo, &hi))
                continue;
            at = at ? at : lo;
            *bytes = hi - lo > *bytes ? hi - lo : *bytes;
        }
    return at;
}

/* (10.9) KEY held by a slot this request unloads (GONE: GONE | leaving, refused before or not). Its grant stands until the
 * DSP says the UNLOAD was done (it may refuse it: a voice still sounds it). A new holder larger than what the staying
 * holders hold, or with no staying holder, would take the grant's place with a size the grant then no longer has: a grant
 * grown by a later holder, which 10.9 refuses (found by test/lou_host.c; the DSP still checks the room past the grant
 * against every other room, so memory is safe either way). It waits for the answer instead (dnfw.waverider.lou
 * place_areas, WAIT) */
static int gone_key(u32 key, u32 gone)
{
    for (u32 s = 0; s < LOU_SLOTS; s++)
        for (u32 j = 0; j < LD_AREA_MAX; j++)
            if ((gone >> s & 1u) && s_unit[s] && s_ap[s][j] && smp_lamps_ukey[s_unit[s] - 1u][j] == key)
                return 1;
    return 0;
}

/* place AT inside one block of B (NB blocks) */
static int in_blocks(const u32 (*b)[2], u32 nb, u32 at)
{
    for (u32 k = 0; k < nb; k++)
        if (at >= b[k][0] && at < b[k][1])
            return 1;
    return 0;
}

/* (10.9) slot SLOT's unit K, its code placed (q_unit, q_place set): each area placed (q_ap) -> 1, or 0 when one does not
 * fit (its places so far taken back). With its fallback an L2 area goes to the DDR pool when L2 has no room for it, an
 * L1 area to L2 when L1 has none (the main session, 2026-12-15); WAIT when a shared area's key is held only by a slot this
 * request unloads (gone_key: placed at a later plan, never refused for it) */
#define WAIT 2
static int in_l2(u32 at) { return in_blocks(blk, LOU_BLOCKS, at) || in_blocks(tab_blk, 1u, at); }   /* (lou_tab.h) */
static int place_areas(u32 slot, u32 k, u32 gone)
{
    for (u32 j = 0; j < LD_AREA_MAX; j++) {
        u32 w = smp_lamps_uarea[k][j], bytes = a_bytes(k, j), kind = w >> LOU_AW_KIND_SHIFT, at = 0;
        u32 al = 1u << ((w >> LOU_AW_ALIGN_SHIFT) & 0xFu);
        al = al < 4u ? 4u : al;
        if (!bytes)
            continue;
        u32 key = smp_lamps_ukey[k][j], gb, fb = w & LOU_AW_FALLBACK;
        u32 g = key ? grant(key, gone | leaving, &gb) : 0u;
        if (key && (!g || bytes > gb) && !tab_try && gone_key(key, gone | leaving)) {
            for (u32 i = 0; i < LD_AREA_MAX; i++)
                q_ap[slot][i] = 0;
            return WAIT;
        }
        if (g) {                                /* a shared area: its grant's place, when it fits it; else refused */
            int ok = bytes <= gb && !(g & (al - 1u))
                     && ((kind == LD_A_L2 && (in_l2(g) || (fb && in_blocks(ddr_blk, LOU_DDR_BLOCKS, g))))
                         || (kind == LD_A_L1 && (in_blocks(l1_blk, LOU_L1_BLOCKS, g) || (fb && in_l2(g))))
                         || (kind == LD_A_DDR && in_blocks(ddr_blk, LOU_DDR_BLOCKS, g)));
            at = ok ? g : 0u;
        } else {
            if (kind == LD_A_L2)
                at = fit(blk, LOU_BLOCKS, bytes, al, gone, bytes >= LOU_AREA_BIG);
            if (kind == LD_A_DDR || (kind == LD_A_L2 && !at && fb))
                at = fit(ddr_blk, LOU_DDR_BLOCKS, bytes, al, gone, 0);
            if (kind == LD_A_L1)
                at = fit(l1_blk, LOU_L1_BLOCKS, bytes, al, gone, 0);
            if (kind == LD_A_L1 && !at && fb)
                at = fit(blk, LOU_BLOCKS, bytes, al, gone, bytes >= LOU_AREA_BIG);
            if (!at && (kind == LD_A_L2 || (kind == LD_A_L1 && fb)))
                at = tab_fit(bytes, al, gone);  /* (the tables' room, the last of all) */
        }
        if (!at) {
            for (u32 i = 0; i < LD_AREA_MAX; i++)
                q_ap[slot][i] = 0;
            return 0;
        }
        q_ap[slot][j] = at;
    }
    return 1;
}

/* (10.9) unit K's areas that take room */
static u32 n_areas(u32 k)
{
    u32 m = 0;
    for (u32 j = 0; j < LD_AREA_MAX; j++)
        m += a_bytes(k, j) != 0u;
    return m;
}

static void op(u32 kind, u32 slot, u32 unit, u32 place)   /* (declared in lou_tab.h) */
{
    q_at[0] = kind << 24 | slot << 16 | unit;   /* (through q_at: an index of 2 words is a scale of 8, a 68020 mode) */
    q_at[1] = place;
    q_at += 2;
    lou_req[2]++;
}

/* (plan) the request's placements taken back to its first M0 ops: the LOADs of the NP units PK (all of them: PK 0) */
static void take_back(u32 m0, const u8 *pk, u32 np)
{
    lou_req[2] = m0;
    q_at = &lou_req[4];
    for (u32 i = m0; i; i--)                    /* (two words an op; no scaled index: a 68020 mode) */
        q_at += 2;
    for (u32 s = 0; s < LOU_SLOTS; s++) {
        int hit = !pk && q_unit[s];
        for (u32 i = 0; i < np; i++)
            hit |= q_unit[s] == pk[i] + 1u;
        if (!hit)
            continue;
        q_unit[s] = 0, q_place[s] = 0;
        for (u32 a = 0; a < LD_AREA_MAX; a++)
            q_ap[s][a] = 0;
    }
}

/* (plan) the genie of units PK (NP, in part order) asked for: each part not held placed first-fit, its areas, its ops; the
 * parts not held marked in WAITING -> 0; else nothing of it asked for -> 1 no room, WAIT its shared area waits */
static u32 try_genie(const u8 *pk, u32 np, u32 gone, u32 *waiting)
{
    u32 m0 = lou_req[2], fail = 0;
    no_slot = 0;
    for (u32 i = 0; i < np; i++) {
        u32 j = pk[i];
        int held = 0;
        for (u32 s = 0; s < LOU_SLOTS; s++)
            held |= (s_unit[s] == j + 1u && !(gone >> s & 1u)) || q_unit[s] == j + 1u;
        if (held)
            continue;
        SETB(waiting, j);
        u32 slot = LOU_LAMP_SLOTS;
        for (u32 s = 0; s < LOU_LAMP_SLOTS && slot == LOU_LAMP_SLOTS; s++)
            if (!s_unit[s] && !q_unit[s])       /* (not a slot unloaded now: its UNLOAD may be refused) */
                slot = s;
        u32 at = slot < LOU_LAMP_SLOTS && !fail ? first_fit(span(j), gone, u_key[j] == LOU_ALIAS_KEY && LOU_ALIAS != 0u) : 0u;
        if (!at) {                              /* (2026-12-29) every lamp slot held: not a matter of room. One this request
                                                 * UNLOADs is free at its answer: the genie waits for it, nothing said */
            u32 why = !fail && slot == LOU_LAMP_SLOTS && leaving << (32u - LOU_LAMP_SLOTS) ? (u32)WAIT : 1u;
            no_slot |= !fail && slot == LOU_LAMP_SLOTS && why == 1u;
            fail = fail ? fail : why;
            continue;
        }
        q_unit[slot] = (u8)(j + 1u);
        q_place[slot] = at;
        int pa = place_areas(slot, j, gone);
        if (pa != 1) {                          /* (10.9) an area that does not fit: the genie refused; or it waits */
            q_unit[slot] = 0;
            q_place[slot] = 0;
            fail = pa == WAIT ? (u32)WAIT : 1u;
            continue;
        }
        for (u32 a = 0; a < LD_AREA_MAX; a++)
            if (q_ap[slot][a])
                op(LOU_AREA_OP, slot, a, q_ap[slot][a]);
        op(LOU_LOAD, slot, j, at);
    }
    if (fail)                                   /* (the genie whole or not at all) */
        take_back(m0, pk, np);
    return fail;
}

/* (plan) every wanted genie in track order: the first track's first, the sound locks' last. FX_FIRST: the effects' before
 * the machines' (the tables' room is the last one placed: a machine nobody plays goes there before a sounding effect).
 * NOSLOT: the refused for want of a slot. -> a genie was refused */
static int place_all(int fx_first, u32 gone, u32 *refused, u32 *waiting, u32 *noslot)
{
    int any = 0;
    for (u32 ps = 0; ps < (fx_first ? 2u : 1u); ps++)
        for (u32 t = 1; t <= LOCKS_T; t++)
            for (u32 k = 0; k < units_n(); k++) {
                u8 pk[LOU_PARTS_MAX];
                if (lou_want[k] != t || (fx_first && (u_key[k] < LOU_INS_KEY) != (ps == 1u)))
                    continue;
                u32 np = parts_of(k, pk), nops = np;
                for (u32 i = 0; i < np; i++)
                    nops += n_areas(pk[i]);
                if (!np || pk[0] != k || lou_req[2] + nops > LOU_OPS_MAX)   /* (its first part asks for the genie) */
                    continue;
                u32 m0 = lou_req[2], r = try_genie(pk, np, gone, waiting);
                if (r == 1u && tab_may_lend()) {   /* (lou_tab.h) would it fit in the tables' room? */
                    tab_use = 1;
                    if (!try_genie(pk, np, gone, waiting)) {
                        take_back(m0, pk, np);
                        tab_leave = 1;
                        r = WAIT;               /* (they leave first) */
                    }
                    tab_use = 0;
                }
                if (r != 1u)                    /* (a genie that waits: not refused, nothing said) */
                    continue;
                any = 1;
                for (u32 i = 0; i < np; i++)
                    if (BIT(waiting, pk[i])) {
                        SETB(refused, pk[i]);
                        if (no_slot)
                            SETB(noslot, pk[i]);
                    }
            }
    return any;
}

static void request(u32 now)
{
    u32 m = lou_req[2], sum = LOU_SEED;
    if (!m)
        return;
    lou_req[0] = LOU_REQ_MAGIC;
    lou_req[1] = ++lou_seq;
    for (u32 i = 0; i < 3u; i++)
        sum += lou_req[i];
    for (u32 i = 0; i < 2u * m; i++)
        sum += lou_req[4u + i];
    lou_req[3] = sum;
    lou_sent_at = now;
    lou_resent = 0;
    lou_reqs++;
    LOU_ORDER();                                /* (the interrupt reads the page once lou_new is set: stored first) */
    lou_req_n = 4u + 2u * m;
    LOU_ORDER();
    ISR_(lou_new) = 1;
}

/* the plan and its request (dnfw.waverider.lou.plan; the tables' room: lou_tab.h) */
static void plan(u32 now)
{
    u32 gone = 0, refused[MW], waiting[MW], noslot[MW];
    leaving = tab_leave = 0;
    for (u32 i = 0; i < MW; i++)
        refused[i] = waiting[i] = noslot[i] = 0;
    take_back(0, 0, 0);
    want_all();
    for (u32 s = 0; s < LOU_LAMP_SLOTS; s++) {
        if (!s_unit[s])
            continue;
        if (s_unit[s] - 1u < units_n() && lou_want[s_unit[s] - 1u])
            s_wait[s] = 0;                      /* (wanted again: a later UNLOAD starts from KEEP) */
        else if (s_unit[s] - 1u < units_n() && later_held(s_unit[s] - 1u))
            continue;                           /* (its genie's later part first) */
        else if (!s_wait[s] || (int)(now - s_keep[s]) >= 0) {   /* (s_keep is set with s_wait: no wrap at 2^31) */
            if (!s_wait[s])                     /* (refused before: asked again, its room kept until it is free) */
                gone |= 1u << s;
            op(LOU_UNLOAD, s, s_unit[s] - 1u, 0);
            leaving |= 1u << s;
        }
    }
    u32 m0 = lou_req[2];
    tab_use = lou_tab_seen && !tab_in();
    if (place_all((int)lou_tab_seen, gone, refused, waiting, noslot) && lou_tab_seen) {   /* (no room for all: in track order, as ever) */
        take_back(m0, 0, 0);
        for (u32 i = 0; i < MW; i++)
            refused[i] = waiting[i] = noslot[i] = 0;
        tab_use = !tab_in(), tab_leave = 0;
        place_all(0, gone, refused, waiting, noslot);
    }
    tab_end(now);
    u32 short_ = 0;
    for (u32 i = 0; i < MW; i++) {
        lou_said[i] &= waiting[i];              /* (a unit no longer waiting: its next refusal is a new one) */
        if (refused[i] & ~lou_said[i])
            note_due = 1;
        note_new[i] |= refused[i] & ~lou_said[i];
        lou_said[i] |= refused[i];
        lou_full[i] = refused[i];
        short_ |= refused[i] & noslot[i] & ~lou_noslot[i];
        lou_noslot[i] = refused[i] & noslot[i];
    }
    lou_noslots += short_ != 0u;                /* (a plan where a genie newly found no slot) */
    request(now);
}

#ifndef LOU_HOST
extern void lp_answer(const u32 *req, u32 live, u32 refd, u32 why);   /* (issue 10) csrc/meter/lamps_page.c */
#endif

/* the answer to the request in flight: what the pool holds is LIVE's */
static void answered(u32 now)
{
    tab_answered(now);
    ISR_(lou_new) = 0;                          /* (a resend not taken yet: dropped; one taken: lou_left holds the plan) */
    u32 live_w = ISR_(lou_live);
#ifndef LOU_HOST
    lp_answer(lou_req, live_w, ISR_(lou_refd), ISR_(lou_why));   /* (the LAMPS page) each refused LOAD's unit and why */
#endif
    for (u32 s = 0; s < LOU_SLOTS; s++) {
        int live = (int)(live_w >> s & 1u);
        if (live && q_unit[s]) {                /* a LOAD done */
            s_unit[s] = q_unit[s];
            s_place[s] = q_place[s];
            for (u32 j = 0; j < LD_AREA_MAX; j++)
                s_ap[s][j] = q_ap[s][j];
            s_wait[s] = 0;
        } else if (live && s_unit[s]) {         /* held (an UNLOAD refused: kept a while, longer each time in a row) */
            for (u32 j = 0; j < lou_req[2]; j++)
                if (lou_req[4u + 2u * j] >> 24 == LOU_UNLOAD && (lou_req[4u + 2u * j] >> 16 & 0xFFu) == s) {
                    s_wait[s] = !s_wait[s] ? KEEP : 2u * s_wait[s] < KEEP_MAX ? 2u * s_wait[s] : KEEP_MAX;
                    s_keep[s] = now + s_wait[s];
                }
        } else {
            s_unit[s] = 0;
            s_wait[s] = 0;
            for (u32 j = 0; j < LD_AREA_MAX; j++)
                s_ap[s][j] = 0;                 /* (10.9) its areas given back */
        }
        q_unit[s] = 0;
        for (u32 j = 0; j < LD_AREA_MAX; j++)
            q_ap[s][j] = 0;
    }
    lou_req_n = 0;
    sig_epoch++;                                /* (what the pool holds may have changed: the next plan runs) */
}

/* Plan on change (2026-12-17, docs/design/dsp-load/load-2.0-2026-12-17.md section 5 cut 2: lou_period cost 0.47-0.62 %
 * of the CPU on the DN2, a plan every LOU_EVERY periods walking the wanted set while nothing changed). A plan is a pure
 * function of (a) what want_all reads (each track's type, insert slots, FX swaps and filter words, the send FX's types,
 * the preset preview and the active track), (b) the units' table (lamps.c, smp_lamps_gen), (c) what the pool holds
 * (s_unit, s_place, s_ap, s_wait: changed only by answered, sig_epoch) and (d) the clock, only through a refused UNLOAD's
 * keep time. With (a)-(c) as at the last plan and no keep time run out, a plan asks for nothing and changes nothing
 * (lou_said, lou_full, note_due as they are): it is skipped. The host test (test/lou_host.c, LOU_HOST) runs that plan
 * anyway at every skip and fails if it would have asked for anything or changed any of them. A plan still runs every
 * LOU_SAFE periods whatever the record says (a safety net for an input the record might miss: a plan that finds nothing
 * to do costs what it did before, once in LOU_SAFE / LOU_EVERY periods) */
#define LOU_SAFE 750u                           /* periods between plans when nothing changed (0.5 s) */
#define SIG_W (8u + 3u * 16u)                   /* the record's words: 8 global, 3 a track */
static u32 sig_last[SIG_W] D_;                  /* the record at the last plan */
static u32 sig_planned D_ = 0, plan_at D_ = 0;  /* sig_epoch at the last plan, and its period */

static void sig_take(u32 *w)
{
    int pv = pv_type();
    u32 kit = L_KIT;
    w[0] = kit;
    w[1] = smp_lamps_gen;
    w[2] = smp_lamps_units;
    w[3] = fxg_global_word();
    w[4] = (u32)pv;
    w[5] = pv < 0 ? 0u : UI_TRACK_;
    w[6] = slk_gen;
    w[7] = tab_in() | lou_tab_seen << 1 | (lou_tab_seen && !tab_in() && PLAYING_() ? 4u : 0u);
    for (int t = 0; t < 16; t++) {
        u32 *x = w + 8 + 3 * t;
        x[0] = (kit ? (u32)(u8)L_TYPE(t) : 0x100u) | (u32)ins_sel[t][0] << 9 | (u32)ins_sel[t][1] << 17;
        x[1] = (u32)(u8)fxs_get(t, 0) | (u32)(u8)fxs_get(t, 1) << 8 | (u32)(u8)fxs_get(t, 2) << 16;
        x[2] = fxg_track_word(t);
    }
}

#ifdef LOU_HOST
static void host_skip_check(u32 now);           /* (test/lou_host.c) the skipped plan run anyway: it must do nothing */
#endif

/* a plan is due: the record or the pool changed, a refused UNLOAD's keep time ran out, or LOU_SAFE periods went by */
static int plan_due(u32 now)
{
    u32 cur[SIG_W], d = sig_epoch != sig_planned || now - plan_at >= LOU_SAFE;
    sig_take(cur);
    d |= tab_wait && (int)(now - tab_keep) >= 0;
    for (u32 i = 0; i < SIG_W; i++) {
        d |= cur[i] ^ sig_last[i];
        sig_last[i] = cur[i];
    }
    for (u32 s = 0; s < LOU_SLOTS; s++)
        d |= s_unit[s] && s_wait[s] && (int)(now - s_keep[s]) >= 0;
    if (!d) {
#ifdef LOU_HOST
        host_skip_check(now);
#endif
        return 0;
    }
    sig_planned = sig_epoch;
    plan_at = now;
    return 1;
}

/* the UI pass (lou_poll), NOW link.c's periods: the answer, a resend, or a plan every LOU_EVERY periods. Never called
 * from the audio interrupt: it only sends the page (link.c lou_take: lou_new set last, cleared there) and takes the answer
 * (lou_in), so nothing here is torn by it: a plan writes the page only while lou_new and lou_left are 0 */
void lou_period(u32 now)
{
    if (ISR_(smp_tables) != 2 || ISR_(lou_st) != ST_SERVING || !smp_lamps_units)
        return;
    if (lou_req_n) {
        if (ISR_(lou_done) == lou_seq)
            answered(now);
        else if (now - lou_sent_at >= RESEND && !ISR_(lou_new) && !ISR_(lou_left)) {
            lou_sent_at = now;
            lou_resent++;
            ISR_(lou_new) = 1;                  /* the same page again (the DSP acts on a seq once) */
        }
        return;
    }
    if (now - last_at < LOU_EVERY || ISR_(lou_left) || ISR_(lou_new))   /* (the last page's repeats still going: a plan
                                                                          * would change their words) */
        return;
    last_at = now;
    lou_tab_seen |= tab_in();
    if (plan_due(now))
        plan(now);
}

/* (LAMPS STATUS op 3, lamps.c) unit K in the pool now: 2 LIVE (a slot holds it, as the DSP last said), 1 being copied in
 * (a LOAD of the request in flight), 3 refused by the plan (POOL FULL), 0 not in the pool (no slot uses it) */
u32 lou_unit_state(u32 k)
{
    for (u32 s = 0; s < LOU_SLOTS; s++)
        if (s_unit[s] == k + 1u)
            return 2u;
    for (u32 s = 0; s < LOU_SLOTS; s++)
        if (lou_req_n && q_unit[s] == k + 1u)
            return 1u;
    return k < LD_MAX_UNITS && BIT(lou_full, k) ? 3u : 0u;
}

/* (2026-12-29, the LAMPS page) unit K refused by the plan for want of a slot, not of room: every lamp slot held */
u32 lou_unit_noslot(u32 k)
{
    return k < LD_MAX_UNITS && lou_unit_state(k) == 3u && BIT(lou_noslot, k);
}

/* a genie of key KEY is refused by the plan (one of its units) */
static int key_refused(u32 key)
{
    u32 any = 0;
    for (u32 i = 0; i < MW; i++)
        any |= lou_full[i];
    for (u32 k = 0; any && k < LD_MAX_UNITS; k++)
        if (u_key[k] == key && BIT(lou_full, k))
            return 1;
    return 0;
}

/* (2026-12-19, page.c) the machine of type T is refused by the plan: its track is silent, its page says so for as long */
int lou_type_refused(int t)
{
    return t >= 0 && key_refused((u32)t);
}

/* (2026-12-19, ins.c) the insert genie of type Y is refused: its slots pass dry, and say FULL */
int lou_ins_refused(int y)
{
    return y > 0 && key_refused(LOU_INS_KEY + (u32)y);
}

/* (the meter's " RAM" row, meter.c) the bytes the held units' areas take inside the blocks B (NB of them), as the DSP
 * last said (a shared area's holders are at one place: counted once, the largest) */
static u32 areas_used(const u32 (*b)[2], u32 nb)
{
    u32 used = 0;
    for (u32 s = 0; s < LOU_SLOTS; s++) {
        if (!s_unit[s])
            continue;
        for (u32 j = 0; j < LD_AREA_MAX; j++) {
            u32 at = s_ap[s][j], n = at ? a_bytes(s_unit[s] - 1u, j) : 0u;
            if (!n || !in_blocks(b, nb, at))
                continue;
            for (u32 t = 0; t < LOU_SLOTS && n; t++)    /* another holder of this place counts it: larger, or as large and first */
                for (u32 i = 0; i < LD_AREA_MAX; i++) {
                    if (!s_unit[t] || s_ap[t][i] != at || (t == s && i == j))
                        continue;
                    u32 m = a_bytes(s_unit[t] - 1u, i);
                    if (m > n || (m == n && (t < s || (t == s && i < j)))) {
                        n = 0;
                        break;
                    }
                }
            used += n;
        }
    }
    return used;
}

/* the L2 pool's bytes taken by what it holds: each held unit's code and its areas in L2 (an area in DDR or L1 is not the
 * pool's) */
static u32 pool_used(void)
{
    u32 used = 0;
    for (u32 s = 0; s < LOU_SLOTS; s++)
        if (s_unit[s])
            used += span(s_unit[s] - 1u);
    return used + areas_used(blk, LOU_BLOCKS) + areas_used(tab_blk, 1u);
}

static int serving(void)
{
    return ISR_(smp_tables) == 2 && ISR_(lou_st) == ST_SERVING;
}

/* (the lamp space's figure) that in percent of the pool's blocks, rounded up (a unit in never reads 0); -1 while the
 * DSP's loader does not serve */
int lou_pool_pct(void)
{
    if (!serving())
        return -1;
    u32 room = tab_room();
    for (u32 k = 0; k < LOU_BLOCKS; k++)
        room += blk[k][1] - blk[k][0];
    return (int)((100u * pool_used() + room - 1u) / room);
}

/* (the whole memory's figure, 2026-12-17) the DSP's fast memory the lamps take at run time: the L2 pool's bytes and their
 * areas in L1's pool (lou.L1_POOL); 0 while the loader does not serve (nothing is held) */
u32 lou_fast_bytes(void)
{
    return serving() ? pool_used() + areas_used(l1_blk, LOU_L1_BLOCKS) : 0u;
}

/* (POOL FULL names what did not fit) unit K's genie's name from its lamp's description: a machine genie's (class 2: 6 at
 * 65; class 3, plugins.md 10.9 #6: 6 at 8), an insert genie's (class 1: 4 at 8); 0 none (a filter genie, or no
 * description taken) */
extern u8 smp_lamps_desc[][INS_DESC_BYTES];
extern u32 smp_lamps_ndesc;
const u8 *smp_lamps_d3(u32 type);
static const u8 *genie_name(u32 k, u32 *n)
{
    u32 key = u_key[k];
    if (key == NOKEY || key >= LOU_MACH_ID)
        return 0;
    u32 cls = key < LOU_INS_KEY ? 2u : 1u, type = key < LOU_INS_KEY ? key : key - LOU_INS_KEY;
    const u8 *d3 = cls == 2u ? smp_lamps_d3(type) : 0;
    if (d3) {
        *n = 6u;
        return d3 + 8;
    }
    for (u32 j = 0; j < smp_lamps_ndesc; j++)
        if (smp_lamps_desc[j][4] == cls && smp_lamps_desc[j][5] == type) {
            *n = cls == 2u ? 6u : 4u;
            return smp_lamps_desc[j] + (cls == 2u ? 65u : 8u);
        }
    return 0;
}

/* (issue 10, the LAMPS page: csrc/meter/lamps_page.c) unit K's slot (-1 none), its room in the pool (its span and its
 * areas' bytes) and its genie's name (genie_name: N characters, 0 none) */
int lou_unit_slot(u32 k)
{
    for (u32 s = 0; s < LOU_SLOTS; s++)
        if (s_unit[s] == k + 1u)
            return (int)s;
    return -1;
}

u32 lou_unit_room(u32 k)
{
    if (k >= units_n())
        return 0;
    u32 r = span(k);
    for (u32 j = 0; j < LD_AREA_MAX; j++)
        r += a_bytes(k, j);
    return r;
}

const u8 *lou_unit_name(u32 k, u32 *n)
{
    *n = 0;
    return k < units_n() ? genie_name(k, n) : 0;
}

/* the box's text: "POOL FULL: NAME" for the first genie newly refused, " +M" when M more were (each genie once, its parts
 * one); "POOL FULL" alone when it has no name. 20 characters at most (lc_msg_local) */
static void note_text(char *out)
{
    static const char head[] = "POOL FULL";
    u32 o = 0, first = LD_MAX_UNITS, more = 0;
    for (; head[o]; o++)
        out[o] = head[o];
    for (u32 k = 0; k < units_n(); k++) {
        if (!BIT(note_new, k))
            continue;
        int seen = 0;                           /* (a genie's other part counted already) */
        for (u32 j = 0; j < k && u_key[k] != NOKEY; j++)
            seen |= BIT(note_new, j) && u_key[j] == u_key[k];
        if (seen)
            continue;
        if (first == LD_MAX_UNITS)
            first = k;
        else
            more++;
    }
    u32 n = 0;
    const u8 *nm = first < LD_MAX_UNITS ? genie_name(first, &n) : 0;
    note_key = first < LD_MAX_UNITS ? u_key[first] + 1u : 0u;
    if (nm && nm[0] >= 0x21u && nm[0] < 0x7Fu) {
        out[o++] = ':', out[o++] = ' ';
        for (u32 i = 0; i < n && nm[i] >= 0x20u && nm[i] < 0x7Fu; i++)
            out[o++] = (char)nm[i];
        if (more) {                             /* (at most 9 + 2 + 6 + 3 = 20) */
            out[o++] = ' ', out[o++] = '+';
            out[o++] = (char)('0' + (more > 9u ? 9u : more));
        }
    }
    out[o] = 0;
    for (u32 i = 0; i < MW; i++) {
        note_box[i] = note_new[i];
        note_new[i] = 0;
    }
}

/* (2026-12-19) what is said is true: a unit no longer refused leaves the text that waits, and a box that names a genie no
 * longer refused goes (the others it counted, still refused, are said again by name). The DN2: the cursor rested on FASCIA,
 * RIFT's first row, on its way down the list, and POOL FULL: FASCIA stood over the next machine, which was LIVE */
static void note_true(void)
{
    u32 any = 0;
    if (note_key && !key_refused(note_key - 1u)) {
        note_key = 0;
        if (lc_msg_end(note_seq))
            for (u32 i = 0; i < MW; i++)
                note_new[i] |= note_box[i];
    }
    for (u32 i = 0; i < MW; i++)
        any |= note_new[i] &= lou_full[i];
    note_due = any != 0u;
}

/* (msel.c) MACHINE SEL's cursor left the row of type T, which LIVE SELECT had put on the track: a box about it goes at once */
void lou_note_off(int t)
{
    if (t >= 0 && note_key == (u32)t + 1u) {
        note_key = 0;
        lc_msg_end(note_seq);
    }
}

/* page.c wr_poll, the UI pass: the plan (lou_period), then POOL FULL once for each unit the plan newly refused; (2026-12-19)
 * once after power-on, NO ROOM for the genies the lamps' library had no room for (they are in no list: lamps.c) */
static u32 room_told D_ = 0;

u32 lou_dead_told D_ = 0;                       /* LAMPS NOT LOADED said, once a power-on */
/* (issue 10) the DSP's loader stopped with lamps in the library: all of them are silent, whatever LAMPS STATUS says */
static int lamps_dead(void)
{
    u32 st = ISR_(lou_st);
    return ISR_(smp_tables) == 2 && smp_lamps_units && st >= ST_BADLIB && st <= ST_X2;
}

void lou_poll(int dialog)
{
    extern u32 smp_lamps_noroom(char *out);
    char text[24];
    slk_poll(smp_periods);
    lou_period(smp_periods);                    /* (the plan: here, never in the audio interrupt) */
    note_true();
    if (!lou_dead_told && !dialog && lamps_dead()) {
        lou_dead_told = 1;
        lc_msg_local("LAMPS NOT LOADED", ROOM_100MS);
        return;
    }
    if (!room_told && !dialog && serving()) {
        room_told = 1;
        if (smp_lamps_noroom(text)) {
            lc_msg_local(text, ROOM_100MS);
            return;
        }
    }
    if (!note_due || dialog || msel_moving())
        return;
    note_due = 0;
    lou_notes++;
    note_text(text);
    lc_msg_local(text, NOTE_100MS);
    note_seq = lc_msg_seq();
}
