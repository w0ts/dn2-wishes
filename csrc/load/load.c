/* The DSP load budget at note-on (2026-11-12, the User: "voices are not equal in cost... a big voice uses one voice but
 * blocks the budget of another, and we keep 16 voices"; docs/design/dsp-load/load-budget.md).
 *
 * All 16 voice slots and stock's VOICES settings stay as they are. Each sounding voice spends its variant's cost
 * (dnfw.load's generated table, wr_gen.h: load_md, load_mnm, load_plaits ...) from one DSP budget, LOAD_AVAIL. At a
 * note-on, before stock's allocator (0x4002a6a2) picks the note's slots, load_pre adds up what the 16 slots cost now:
 *   - a slot whose last owner is a stock-machine track (FM TONE, WAVETONE, FM DRUM, SWARMER): that machine's cost,
 *     always (stock renders every such voice every block, sounding or not: measured, docs/design/dsp-load/load-budget.md);
 *   - a slot of one of our machines: its track's cost while its key is held, or while the DSP still reports it busy
 *     (its release: the telemetry's per-slot cost, link.c smp_tlm_cost, over LOAD_TAIL); else nothing;
 *   - the send FX and the bus inserts (load_fx), and FILTER 2's fixed part while a track has it ON (2026-11-26);
 *   - FILTER 2 (2026-12-09, issue #7, one rule with #6's): a track's FILTER 2 TYPE costs load_f2[TYPE] on every slot
 *     whose voice is the track's, sounding or not (the DSP runs it on each ON slot), so it is in a voice's price
 *     (track_cost), on top of the DSP's measure of a voice (which never holds it), and in a quiet slot's cost; a
 *     voice released for a heavy note frees its voice, not its FILTER 2. A stock machine's slots carry it always
 *     (load_stock), and a stock note still never steals: stock decides (the User, 2026-11-23).
 * If the new note's voices do not fit, the allocator is made to STEAL rather than take a free slot: for this one
 * call its live masks (the shared pool, and the track's own if it has reserved voices) keep only the held slots, so
 * stock steals the oldest of them by its own STEAL mode and the new note retriggers it (its cost freed at once).
 * load_post puts the hidden free slots back, and if the steal did not free enough (a heavy voice replacing a light
 * one) releases the next oldest held voices with stock's own one-slot note-off, until it fits.
 *
 * A note on a stock machine's track, a kit that fits, and the setting off (SETTINGS > PERSONALIZE, VOICE BUDGET: the
 * settings sector's flag bit 3) leave stock's allocation exactly as it is. The DSP's frame guard stays the safety net.
 * The per-track costs are computed in the UI loop (load_poll); the interrupt only adds them up.
 *
 * 2026-11-13 (the unit, r14b: JUNO with a long release, 16 short notes piled up to 12 sounding voices, the guard then
 * dropped voices and inserts; the budget never stole). Three things were wrong, all fixed here:
 *   - the steal took only HELD slots: released voices still sounding (their release tails, as costly as a held voice)
 *     were never candidates, so a run of short notes always found "nothing held" and took a free slot. Now the
 *     candidates are the slots still sounding (held, or the DSP's cost over LOAD_TAIL), released ones first;
 *   - the room was a fixed LOAD_AVAIL (310,000 less our fixed work): the unit's stock took ~66 % of that kit's frame,
 *     so the guard ran out at ~110,000 of ours. Now, while the DSP reports it (the idle packet's units 58..61, link.c
 *     smp_room_now: each insert pass's room before its deadline as the last packet gave it), a note fits when its cost
 *     and a margin fit in the least of those rooms, less the bus inserts still to run and what notes since that packet
 *     took (load_pend). LOAD_AVAIL stays the fallback while no room is reported;
 *   - a voice's cost was its table value at the default knobs (JUNO 8,815 + its filter; the unit measured ~10,700 a
 *     voice, ~15,000 in its note block): now the larger of that and its track's measured voices (load_meas).
 */
typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#include "wr_gen.h"
#include "../para/para.h"                     /* para_track, para_value */
#include "../para/one.h"                      /* pv_chord: a PARA chord's notes (2026-11-21) */
extern pv_chord pv_ch[16];                      /* csrc/para/one.c: a chord per slot (its leader) */

#define KIT       (*(volatile u32 *)0x800052A0u)
#define SOUND(t)  ((volatile u8 *)(KIT + 52u + 1163u * (u32)(t)))
#define WORD(t, s) (*(volatile u16 *)(KIT + 52u + 1163u * (u32)(t) + 0x14u + 2u * (u32)(s)))
/* the allocator's own state (docs/design/dsp-load/load-budget.md, OS 1.12): per slot v its voice record (+1 the last owner track,
 * +8 its start stamp, +12 its release stamp), the held slots, the tick, each track's voices a note, the live masks
 * (the shared pool, then each track's reserved slots, then a byte a track: has a reservation) copied from the staging
 * block once a tick (0x4002a414, when 0x4059dafc is set) */
#define VOICE(v)   ((volatile u8 *)(0x40288304u + 20u * (u32)(v)))
#define HELD       (*(volatile u32 *)0x4059DD1Cu)
#define TICK       (*(volatile u32 *)0x4059DB04u)
#define PER_NOTE   ((volatile signed char *)0x4059DA00u)
#define LIVE_POOL  (*(volatile u32 *)0x4059D96Cu)
#define LIVE_MASK  ((volatile u32 *)0x4059D970u)
#define LIVE_HAS   ((volatile u8 *)0x4059D9B0u)
#define TICK_DUE   (*(volatile u32 *)0x4059DAFCu)
#define TICK_COPY  ((void (*)(void))0x4002A414u)
/* stock's one-slot note-off (as at 0x40026df4): the key up, the ISR's gate masks, the voice state, its gate timers */
#define KEY_UP     ((void (*)(u32))0x4002B06Eu)
#define VSTATE     (*(volatile u32 *)0x80005348u)
#define GATE_A     ((volatile u32 *)0x80005220u)
#define GATE_B     ((volatile u32 *)0x80005260u)
#define SET_BUDGET_OFF 8u                       /* the settings sector's flag bit 3, VOICE BUDGET OFF (jump.c keeps bits
                                                 * 0, 1 itself and carries the others; bit 2 LIVE SELECT's) */

extern int set_flag(u32 bit);                   /* jump.c */
/* 2026-12-25: a measuring build (DN2_GUARD=0, dnfw.perc.guard) has no VOICE BUDGET, whatever the setting says */
#ifdef DN2_GUARD_OFF
#define BUDGET_OFF_NOW() 1
#else
#define BUDGET_OFF_NOW() set_flag(SET_BUDGET_OFF)
#endif
extern volatile u16 smp_tlm_cost[16];           /* link.c: the DSP's cost of each slot / 16, the last idle packet's */
extern volatile u16 smp_room_now[4];            /* link.c: each insert pass's room before its deadline, the last packet's:
                                                 * (room + 2^19) / 16, 0xFFFF none (2026-11-13) */
extern volatile u32 smp_room_at;                /* link.c: when they came (periods | 1), 0 never */
extern volatile u16 smp_ins_tail;               /* link.c: the guard's TAIL / 16, the last packet's (2026-11-25) */
extern volatile u32 smp_periods;                /* link.c: the periods (audio ISR calls) */
#define ROOM_FRESH   150u                       /* a room older than 0.1 s is not trusted: LOAD_AVAIL instead */
#define ROOM_MARGIN  6000u                      /* cycles kept free besides a note's half again (its note block costs
                                                 * ~1.4 x its steady blocks: JUNO 15,000 / 10,700 on the unit) */

/* 2026-11-13 (the coupled proof: the budget stole, the guard still skipped): the room a note of NEED (N voices of ONE)
 * asks of the DSP's bus-pass room. The guard admits a voice at its turn only if max(1.5 x its last cost,
 * LOAD_GUARD_FLOOR) still fits before its limit, so the room left after every voice must keep LOAD_GUARD_FLOOR less a
 * voice's own cost free for the last one; then the note itself, half again for its note block, and a margin. */
static int room_asked(u32 need, u32 one, u32 floor)
{
    u32 floor_part = floor > one ? floor - one : 0u;
    return (int)(need + need / 2u + floor_part + ROOM_MARGIN);
}

/* 2026-11-25 (the User: JUNO / ANALOG chords, UNISON and PARA played one voice with nothing else playing; the coupled
 * sweep, idle D 0.67: bus-pass room ~45,000, the voices' ~135,000, every note after the first made to steal). The
 * guard's FLOOR is tested against the VOICES' limit (guard.around), not the bus pass's deadline: asking it of the bus
 * room charged ~52,000 the bus inserts never need. The bus room asks the note's cost, half again, and the margin. */
static int bus_asked(u32 need)
{
    return (int)(need + need / 2u + ROOM_MARGIN);
}

/* the note fits both rooms; FREED what the steals gave back */
static int room_fits(u32 need, u32 one, u32 floor, int bus, int voices, int freed)
{
    return room_asked(need, one, floor) <= voices + freed && bus_asked(need) <= bus + freed;
}
extern u8 ins_sel[16][2];                       /* ins.c: each track's two insert types */
extern u8 fxs_pick[16][3];                      /* csrc/fxswap/fxs.c: each track's swaps (0 stock) */
#define LOAD_INS_N ((int)(sizeof load_ins / sizeof load_ins[0]))   /* (2026-12-12) a voice insert's type 0..16 (FILT 16) */
extern u8 f2_type[16];                          /* csrc/filter2/f2.c: each track's FILTER 2 TYPE (0 OFF) */
extern u32 f2_on;                               /* ... bit t: track t's FILTER 2 is not OFF */
extern int rvt_state, dlt_state;                /* fdn8/ui.c, xdly/ui.c: 1 when the send is FDN8 / XDLY */
extern int fxp_chorus_type(void);               /* fxpage/fxp.c: 1 when the chorus send is JUNO */

/* 2026-12-09 (issue #7, one budget rule with #6): FILTER 2 of track T a slot, cycles (load_f2 by its TYPE; 0 OFF). It
 * runs on every slot whose voice is the track's, sounding or not (csrc/filter2/f2.c: a slot's ON bit is its track's
 * TYPE), after the voice: the DSP's per-slot measure (smp_tlm_cost, the voice's own span) never holds it */
static u32 f2_slot(int t)
{
    u32 m = f2_type[t];
    return load_f2[m < sizeof load_f2 / sizeof load_f2[0] ? m : 0u];
}

u16 load_voice[16] = {0};   /* a voice of track t (one of ours), cycles; 0 stock, MIDI */
u16 load_extra[16] = {0};   /* what a note of track t's block costs over its voice
                                                               * (a sample machine's retrigger, load_type_extra; 2026-12-07) */
u16 load_stock[16] = {0};   /* a slot of track t (a stock machine's), cycles, always */
u32 load_fx = 0;            /* the send FX and the bus inserts */
u32 load_busins = 0;        /* the bus inserts alone (they run after the rooms' pass) */
u16 load_meas[16] = {0};    /* track t's voices as the DSP measured them, cycles, the
                                                               * largest lately (eased by 1/64 a UI loop) */
u32 load_pend = 0;          /* cycles the notes took since the rooms' packet */
u32 load_pend_at = 0;       /* ... that packet (smp_room_at) */
u32 load_tails = 0;         /* steals made of released voices still sounding */
u32 load_by_room = 0;       /* note-ons judged by the DSP's room (not LOAD_AVAIL) */
int load_last_free = 0;     /* the last note's room (cycles; LOAD_AVAIL's if none) */
int load_last_vfree = 0;    /* ... and the voices' own room (2026-11-25) */
u8 load_off = 0;            /* the setting: 1 off */
/* the checks read these */
u32 load_checks = 0;        /* note-ons on our tracks looked at */
u32 load_over = 0;          /* ... that did not fit: made to steal */
u32 load_keyups = 0;        /* further voices released for a heavy note */
u32 load_last_sum = 0;      /* the last note's slots' cost before it, and its need */
u32 load_last_need = 0;
u32 load_sp_min = 0xFFFFFFFFu;   /* the lowest stack pointer seen in the interrupt */
u32 load_ret = 0;           /* hooks.S: the call site's return address */
static u32 hid_pool = 0;    /* the free slots hidden for this call (0: none) */
static u32 hid_mask = 0;
static int hid_t = -1;
static u32 need_now = 0;
static u32 pend_now = 0;    /* ... and what it takes of the rooms till the next packet */
static u32 extra_got = 0;   /* track_cost: the track's note-block extra */
static u32 one_now = 0;
static u32 floor_now = 0;
static u32 sum_now = 0;
/* 2026-12-26 (mddrop, the User's option 2): the note was made to steal a release tail (keep == tails). Its slot's tail
 * gives way to the note, about cost for cost; a held voice released for it would free nothing, as the DSP renders a
 * released voice through its release (measured on the DN2: TRX-CY's tails at ~17,100 cycles each for ~1.5 s after the
 * note-off). So load_post releases nothing more for such a note (the guard stays the safety net). Before, at 16 notes
 * struck again while their tails still sounded, each note released the oldest held one: 1 voice held of 16 */
static u8 tail_now = 0;
static u16 cost_was[16] = {0};
static u16 voice_was[16] = {0};
/* 2026-11-22 (the system meter's CUT, csrc/meter/skips.c): stock's own steals. Before each note-on's allocation, the
 * slots sounding (held, latched by DRONE HOLD / HOLD, or one of our machines' release tails the DSP still reports) that
 * another track owns, and their start stamps; after it, those whose stamp changed were taken by the note: a steal.
 * Counted only when VOICE BUDGET did not make it (load_over counts those). A track taking back its own voice (a mono
 * retrigger, or a track over its VOICES) is not counted, nor a stock machine's release tail taken (not known here). */
u32 load_stock_steals = 0;
static u32 stl_cand = 0;
static u32 stl_at[16] = {0};

static void stl_pre(const u32 *a)
{
    stl_cand = 0;
    if (a[2] != 1u || a[0] > 15u)
        return;
    extern u32 hold_latch(void);
    u32 snd = HELD | hold_latch();
    for (int v = 0; v < 16; v++) {
        int o = VOICE(v)[1];
        if (o == (int)a[0] || o > 15)
            continue;
        if ((snd & (1u << v)) || (!load_stock[o] && smp_tlm_cost[v] > LOAD_TAIL)) {
            stl_cand |= 1u << v;
            stl_at[v] = *(volatile u32 *)(VOICE(v) + 8);
        }
    }
}

static void stl_post(void)
{
    if (stl_cand && hid_t < 0)
        for (int v = 0; v < 16; v++)
            if ((stl_cand & (1u << v)) && *(volatile u32 *)(VOICE(v) + 8) != stl_at[v])
                load_stock_steals++;
    stl_cand = 0;
}

/* -- the UI loop: each track's cost ----------------------------------------------------------------------------- */

static int clampi(int v, int lo, int hi)
{
    return v < lo ? lo : v > hi ? hi : v;
}

/* the choice of control J (of N) of track T's Monomachine-style machine, as the DSP reads it: trunc(v / top x 128) x
 * N >> 7 (MODL). (Until 2026-12-20 also "frac", min(N - 1, v N / top), for ANALOG 2's FLT2: its own filter is gone) */
static int choice(int t, int j, int n)
{
    int top = mnm_top[j];
    int v = clampi((WORD(t, mnm_slot[j]) >> 8) - mnm_lo[j], 0, top);
    return clampi(((v * 128 / top) * n) >> 7, 0, n - 1);
}

/* place P's cost a voice (2026-11-21: the table was stale, 15 places for 55, and JUNO, DRONE, TB303, DRUM and
 * MONOMACHINE's engines 2-5 were read past load_mnm's end: whatever came next, JUNO load_md's 4,531). wr_gen.h now
 * refuses a table that does not cover MNM_N; a place outside it still costs the dearest place's, never a stray word */
static u32 mnm_cost(int p)
{
    return p >= 0 && p < LOAD_MNM_N ? load_mnm[p] : LOAD_MNM_MAX;
}

/* what track T's voice runs beside its machine, cycles: its filter type, INSERT 1 and the swaps of BR OVER SRR, its
 * FILTER 2 (track_cost's, 2026-11-22..28; the overviews' star prices a RIFT voice with it too, 2026-12-26) */
static u32 voice_extras(int t)
{
    volatile u8 *s = SOUND(t);
    u32 c = 0;
    int f = s[0xDF];
    if (f >= 0 && f < 16)
        c += load_filter[f];
    for (int j = 0; j < 4; j++) {   /* (2026-11-28) INSERT 1, then the swaps of BR OVER SRR (csrc/fxswap) */
        int y = j ? fxs_pick[t][j - 1] : ins_sel[t][0];
        if (y < LOAD_INS_N && !(LOAD_BUS_MASK & (1u << y)))
            c += load_ins[y];
    }
    return c + f2_slot(t);                      /* (2026-11-22) FILTER 2, by its TYPE (2026-11-26; csrc/filter2/f2.c) */
}

/* a voice of track T, cycles; *STOCK set for a stock machine (whose slots cost it always) */
static u32 track_cost(int t, int *stock)
{
    volatile u8 *s = SOUND(t);
    int ty = (signed char)s[0xDE];
    u32 c = 0;
    *stock = 0;
    extra_got = 0;
    if (ty >= 0 && ty <= 3) {
        *stock = 1;
        c = load_type[ty];
    } else if (ty == 5) {                       /* MACHINEDRUM: its TYPE picks the machine */
        int v = clampi(WORD(t, LOAD_TYPE_SLOT) >> 8, 0, 127);
        c = load_md[clampi((v * LOAD_MD_N) >> 7, 0, LOAD_MD_N - 1)];
    } else {
        int mi = mnm_index(ty - 4);
        if (mi >= 0 && mi == LOAD_MI_PLAITS)
            c = load_plaits[choice(t, LOAD_J_PLAITS, sizeof load_plaits / sizeof load_plaits[0])];
        else if (mi >= 0 && mi == LOAD_MI_SOPHIE)
            c = load_sophie[choice(t, LOAD_J_SOPHIE, sizeof load_sophie / sizeof load_sophie[0])];
        else if (mi >= 0)                       /* a host: its choice's place (MONOMACHINE's ENGN, DRUM's TYPE) */
            c = mnm_cost(mnm_live(mi, WORD(t, mnm_slot[mnm_sel_j(mi)])));
        else if (ty > 0 && ty < 32) {
            c = load_type[ty];                  /* the sample machines, at their steady block (2026-12-07, issue 6) */
            extra_got = load_type_extra[ty];
        }
    }
    if (c)                                      /* the filter, the inserts a voice runs, its FILTER 2 */
        c += voice_extras(t);
    return c > 65535u ? 65535u : c;
}

/* page.c wr_poll, once a UI loop: the costs the interrupt adds up */
void load_poll(void)
{
    load_off = (u8)BUDGET_OFF_NOW();
    if (!KIT)
        return;
    u32 fx = 0;
    u32 meas[16];
    for (int t = 0; t < 16; t++)                /* (a loop: no memset in the chunk) */
        meas[t] = 0;
    for (int v = 0; v < 16; v++) {              /* the DSP's measure of each sounding voice, by its track */
        int own = VOICE(v)[1];
        u32 c = (u32)smp_tlm_cost[v] * 16u;
        if (own <= 15 && smp_tlm_cost[v] > LOAD_TAIL && c > meas[own])
            meas[own] = c;
    }
    for (int t = 0; t < 16; t++) {
        int stock;
        u32 c = track_cost(t, &stock);
        if (c != voice_was[t])                  /* another machine or variant: its old measure is not its own */
            load_meas[t] = 0;
        voice_was[t] = (u16)c;
        load_voice[t] = (u16)(stock ? 0 : c);
        load_extra[t] = (u16)(stock || !c ? 0 : extra_got);
        load_stock[t] = (u16)(stock ? c : 0);
        u32 m = load_meas[t];
        m -= m >> 6;
        if (meas[t] > m)
            m = meas[t];
        load_meas[t] = (u16)(m > 65535u ? 65535u : m);
        for (int j = 0; j < 2; j++) {
            int y = ins_sel[t][j];
            if (y < 16 && (LOAD_BUS_MASK & (1u << y)))
                fx += load_bus[y];
        }
    }
    load_busins = fx;
    fx += rvt_state == 1 ? LOAD_SEND_FDN8 : 0;
    fx += dlt_state == 1 ? LOAD_SEND_XDLY : 0;
    fx += fxp_chorus_type() == 1 ? LOAD_SEND_JUNO : 0;
    fx += f2_on ? LOAD_F2_ON : 0;               /* (2026-11-26) FILTER 2 ON on any track: its fixed part (the 16
                                                 * envelopes, the words' decode, the input and the mix; dnfw.load) */
    load_fx = fx;
}

/* the AMP overview (csrc/inserts/ovw_draw.c): track T's voices sounding (the slots it last owned that are held, or that
 * the DSP still reports busy: the per-slot cost over LOAD_TAIL), and *CYCLES its DSP cycles: the DSP's measure of each
 * of its sounding slots on one of our machines, the table's cost of every slot it last owned on a stock machine (stock
 * renders those always, docs/design/dsp-load/load-budget.md) */
int load_ovw(int t, u32 *cycles)
{
    int n = 0;
    u32 c = 0, held = HELD;
    for (int v = 0; v < 16; v++) {
        if (VOICE(v)[1] != (u8)t)
            continue;
        int busy = smp_tlm_cost[v] > LOAD_TAIL;
        n += busy || (held >> v & 1u);
        if (load_stock[t])
            c += load_stock[t];
        else if (busy)
            c += (u32)smp_tlm_cost[v] * 16u;
    }
    *cycles = c;
    return n;
}

/* the SYN and FILTER overviews' star (2026-12-26, docs/design/ui/overview-star.md): 0 none; 1 steady, track T's machine
 * cannot play 16 voices at its init sound (dnfw.load.ovstar's table; a wide machine: MACHINE SEL's star); 2 blinking,
 * it can, but not with this track's settings and the project's send FX and bus inserts now. The lists' test (load_fit):
 * 16 x a voice over LOAD_AVAIL, less load_fx; all 16 slots the track's. A RIFT voice (no price in the budget) is its
 * init price (the guard's ask) and what it runs beside it. Stock's machines, MIDI: none (stock plays its 16 itself) */
int load_ovs(int t)
{
    extern unsigned char msel_mstar[];          /* csrc/msel (dnfw.waverider.msel): MACHINE SEL's star by type */
    if (!KIT || t < 0 || t > 15)
        return 0;
    int ty = (signed char)SOUND(t)[0xDE];
    if (ty < 5)                                 /* stock's machines, MIDI, none */
        return 0;
    if (ty >= LOAD_OVS_TYPES)                   /* a wide machine (64..95, given at power-on) */
        return ty <= 95 && msel_mstar[ty] ? 1 : 0;
    if (load_ovs_def[ty])
        return 1;
    u32 c = load_ovs_own[ty] ? load_ovs_own[ty] + voice_extras(t) : load_voice[t];
    u32 room = LOAD_AVAIL > load_fx ? LOAD_AVAIL - load_fx : 0u;
    return c && (u32)LOAD_VOICES * c > room ? 2 : 0;
}

/* the READY page (csrc/meter/ready.c, 2026-12-27): track T's voice in the model's parts, cycles, as load_poll last
 * priced it: P[0] its machine (a RIFT voice: its init price, as load_ovs), P[1] the FLTR page's filter, P[2] INSERT 1
 * (a voice insert), P[3] the a/b/c swaps, P[4] FILTER 2, P[5] its type (SOUND +0xDE). -> 0 no voice (MIDI, none), 1 a
 * machine priced by its type (stock's, the sample machines), 2 one of ours (a wide machine: no model price, P[0] 0) */
int load_parts(int t, u32 *p)
{
    volatile u8 *s = SOUND(t);
    int ty = (signed char)s[0xDE], f = s[0xDF];
    p[5] = (u32)ty;
    p[1] = f >= 0 && f < 16 ? load_filter[f] : 0u;
    p[2] = p[3] = 0;
    for (int j = 0; j < 4; j++) {               /* as voice_extras */
        int y = j ? fxs_pick[t][j - 1] : ins_sel[t][0];
        if (y < LOAD_INS_N && !(LOAD_BUS_MASK & (1u << y)))
            p[j ? 3 : 2] += load_ins[y];
    }
    p[4] = f2_slot(t);
    u32 x = p[1] + p[2] + p[3] + p[4], c = load_stock[t] ? load_stock[t] : load_voice[t];
    if (!c && ty >= 5 && ty < LOAD_OVS_TYPES && load_ovs_own[ty])
        c = load_ovs_own[ty] + x;
    p[0] = c > x ? c - x : 0u;
    if (ty < 0 || ty == 4 || (!c && ty < LOAD_OVS_TYPES)) {
        p[0] = p[1] = p[2] = p[3] = p[4] = 0;
        return 0;
    }
    return ty <= 3 || (ty != 5 && ty < LOAD_OVS_TYPES && mnm_index(ty - 4) < 0) ? 1 : 2;
}

/* (2.2.0, the DN2's prices: csrc/meter/ready.c dn2_parts) track T's items as load_parts reads them: IT[0] its type
 * (SOUND +0xDE), IT[1] the FLTR page's filter (+0xDF), IT[2] INSERT 1, IT[3..5] the a/b/c swaps, IT[6] FILTER 2's TYPE */
void load_items(int t, u8 *it)
{
    volatile u8 *s = SOUND(t);
    it[0] = s[0xDE];
    it[1] = s[0xDF];
    it[2] = ins_sel[t][0];
    for (int j = 0; j < 3; j++)
        it[3 + j] = fxs_pick[t][j];
    it[6] = f2_type[t];
}

/* how many voices of a variant costing C fit with the kit's stock slots and sends (the lists' tag, informational) */
int load_fit(u32 c)
{
    u32 fixed = load_fx;
    for (int t = 0; t < 16; t++)
        fixed += load_stock[t] ? load_stock[t] : 0;      /* (a stock track: at most its own slots; counted once) */
    if (!c || fixed >= LOAD_AVAIL)
        return fixed >= LOAD_AVAIL ? 0 : LOAD_VOICES;
    u32 n = (LOAD_AVAIL - fixed) / c;
    return n > LOAD_VOICES ? LOAD_VOICES : (int)n;
}

/* -- the interrupt: before and after stock's allocator, at a note-on --------------------------------------------- */

/* a voice of track T, cycles: its table cost, or its track's measured voices when dearer (2026-11-13), FILTER 2 on top
 * of the measure (2026-12-09: the table's price has it, the measure has not) */
static u32 voice_cost(int t)
{
    u32 c = load_voice[t];
    u32 m = load_meas[t] ? load_meas[t] + f2_slot(t) : 0u;
    return c && m > c ? m : c;
}

/* PARA (ANALOG 2, JUNO). Since 2026-11-16 a chord plays on ONE slot, its leader (csrc/para/one.c,
 * docs/design/dsp-load/paraphonic-onevoice.md): a note joining a held chord takes no slot and never reaches load_pre (pv_pre joins
 * it first); a PARA note that does reach it starts a new chord: one voice, or one copy of the chord a UNISON voice
 * (2026-11-25, the User: each unison voice carries a copy of the whole chord; csrc/para/one.c), so the note asks
 * PER_NOTE x a chord of one, and each copy's slot is priced by its own chord below. The chord's slot renders every sounding
 * note (shadows inside the leader's voice), so it is priced by its notes (2026-11-21, scripts/para_cost.py, the
 * one-voice chords measured): the track's voice + LOAD_PARA_BASE (the pass watching the slot) + load_para_add[N]
 * (N sounding notes, the joined notes' shadows and the pass's share). Joined notes reach the budget at once through
 * the chord's slot (each later note-on adds them up), not a few blocks late through the DSP's measure. Until then
 * the two-voice design's member costs (2026-11-16) priced a chord's slot as one member. */
/* hold.c hold_latch(): DRONE HOLD's latched voices and HOLD's (stock sustain, 2026-11-20): never stolen, never released
 * for another note; pv_pre hides other tracks' from the allocator before load_pre runs */
_Static_assert(LOAD_PARA_NOTES == PARA_NOTES, "the PARA cost table has a cost for every chord size");

static int para_on_track(int t)
{
    return para_track(t) && para_value(t) != 0;
}

/* slot V's chord on track T: its sounding notes (1 at least: the leader's own, or a chord just started) */
static int para_notes(int v, int t)
{
    const pv_chord *c = &pv_ch[v];
    int n = 0;
    if (c->live && c->track == (u8)t)
        for (int k = 0; k < PV_PLACES; k++)
            n += (c->e[k].flags & PV_SOUND) != 0;
    return n < 1 ? 1 : n > LOAD_PARA_NOTES ? LOAD_PARA_NOTES : n;
}

/* a PARA chord of N notes on track T: the track's voice (its table cost: load_meas holds its chords' measures, not one
 * voice's), the pass's share and the joined notes */
static u32 para_chord(int t, int n)
{
    int juno = para_type(t) == PARA_TYPE_JUNO;
    return load_voice[t] + (juno ? LOAD_PARA_JUNO_BASE : LOAD_PARA_BASE)
           + (juno ? load_para_juno_add[n] : load_para_add[n]);
}

/* slot V sounds: held, or released and the DSP still reports it busy (its release tail) */
static int sounding(int v)
{
    return (HELD & (1u << v)) || smp_tlm_cost[v] > LOAD_TAIL;
}

static u32 slot_cost(int v)
{
    int own = VOICE(v)[1];
    if (own > 15)
        return 0;
    if (load_stock[own])
        return load_stock[own];
    if (!sounding(v))
        return f2_slot(own);                    /* (2026-12-09: a quiet slot of a track with FILTER 2 still runs it) */
    u32 c = para_on_track(own) ? para_chord(own, para_notes(v, own)) : voice_cost(own),
        m = (u32)smp_tlm_cost[v] * 16u + f2_slot(own);
    return m > c ? m : c;                       /* (2026-11-13: what the DSP measured, when dearer, FILTER 2 on top
                                                 * (2026-12-09); 2026-11-21: a PARA track's slot is its chord, by its
                                                 * sounding notes) */
}

/* 2026-11-25: the voices' own room from the first insert pass after them (the A2 filters', else the pre pass's: both
 * start as our voices end, so INS_DEADLINE less where they start), less what INS_DEADLINE runs past the voices' LIMIT:
 * guard.tail_limit, LIMIT = min(0.6016 P, max(INS_DEADLINE, P/4)), INS_DEADLINE = P - P/8 - TAIL. The bus room when
 * neither pass reported one (as before: the stricter). */
static int voices_room(int bus)
{
    u32 m = smp_room_now[0] != 0xFFFFu ? smp_room_now[0] : smp_room_now[1];
    if (m == 0xFFFFu)
        return bus;
    const int P = (int)LOAD_FRAME_P;
    int dl = P - P / 8 - (int)smp_ins_tail * 16;
    int lim = P / 2 + P / 16 + P / 32 + P / 128;
    int over = dl > lim ? dl - lim : 0;
    return (int)(m * 16u) - (1 << 19) - over - (int)load_pend;
}

/* the DSP's rooms now (cycles, may be negative), from the last idle packet: 1 when reported and fresh. BUS the bus
 * pass's, less the bus inserts still to run; VOICES the voices' own (voices_room); both less what notes since took */
static int room_now(int *bus, int *voices)
{
    u32 at = smp_room_at;
    if (!at || (int)(smp_periods - at) > (int)ROOM_FRESH)   /* (signed: at is periods | 1, a period ahead at most) */
        return 0;
    u32 m = smp_room_now[3];                    /* the bus pass's: the last of ours in the frame, all our voices and the
                                                 * earlier insert passes already spent (inserts/bus.py, ins_start 3) */
    if (m == 0xFFFFu)                           /* no deadline known */
        return 0;
    if (load_pend_at != at) {                   /* a new packet: what earlier notes took is in its rooms */
        load_pend_at = at;
        load_pend = 0;
    }
    *bus = (int)(m * 16u) - (1 << 19) - (int)load_busins - (int)load_pend;
    *voices = voices_room(*bus);
    return 1;
}

/* what the DSP's frame guard expects of a voice of track T at least (2026-12-06, vo6poly): a Monomachine-style machine's
 * voice, once the DSP has measured it, is expected at 1.25 x its cost and at least PLAITS_FLOOR (dnfw.perc.program
 * MNM_START: every such machine takes PLAITS' guard path), every other machine's at FLOOR. Asking FLOOR of VO-6 kept
 * ~40,000 cycles free that no VO-6 voice needs, and made the second note of a chord steal the first. */
static u32 guard_floor(int t)
{
    int ty = (signed char)SOUND(t)[0xDE];
    return mnm_index(ty - 4) >= 0 ? LOAD_GUARD_FLOOR_MNM : LOAD_GUARD_FLOOR;
}

/* the note fits: by the DSP's rooms while reported (2026-11-13, 2026-11-25), else by LOAD_AVAIL */
static int fits_now(u32 sum, u32 need, u32 one, u32 floor)
{
    int bus, voices;
    if (room_now(&bus, &voices)) {
        load_by_room++;
        load_last_free = bus;
        load_last_vfree = voices;
        return room_fits(need, one, floor, bus, voices, 0);
    }
    load_last_free = (int)LOAD_AVAIL - (int)sum;
    return sum + need <= LOAD_AVAIL;
}

/* hooks.S: A the allocator's nine arguments (track, note, event (1 note-on), ...) */
void load_pre(const u32 *a)
{
    u32 sp;
    __asm__ volatile ("move.l %%sp, %0" : "=r" (sp));
    if (sp < load_sp_min)
        load_sp_min = sp;
    hid_pool = hid_mask = 0;
    hid_t = -1;
    stl_pre(a);
    if (load_off || a[2] != 1u || a[0] > 15u)
        return;
    int t = (int)a[0];
    u32 one = voice_cost(t);
    if (!one)                                   /* a stock machine's or MIDI's note: stock's allocation, FILTER 2 ON or
                                                 * not. (2026-11-22..23: a FILTER 2 note was checked as ours; over the
                                                 * room it could only steal a held slot of a stock machine, which frees
                                                 * nothing, as stock renders those slots always: on the DN2 every trig
                                                 * took the same slot, and the early TICK_COPY handed a trig another
                                                 * step's locks. FILTER 2's cost stays in load_stock: every other note
                                                 * is judged with it. The User accepted this, 2026-11-23, replacing
                                                 * the 2026-11-22 check.) */
        return;
    if (para_on_track(t))                       /* a PARA note here starts a chord (a join never gets here); with UNISON
                                                 * n copies of it (2026-11-25): n x the chord, below */
        one = para_chord(t, 1);
    int n = PER_NOTE[t] > 0 ? PER_NOTE[t] : 1;
    u32 sum = load_fx;
    for (int v = 0; v < 16; v++) {
        u32 c = slot_cost(v);
        cost_was[v] = (u16)c;
        sum += c;
    }
    load_checks++;
    load_last_sum = sum;
    load_last_need = one * (u32)n;
    u32 floor = guard_floor(t);
    /* 2026-12-07 (issue 6): a note is judged at its voice's price (a sample machine's steady block) but takes the
     * rooms by its note block (one + load_extra: the retrigger, 26,928 of a ONESHOT's 15,837), so the notes of one
     * tick, before the DSP's next packet shows them, are not admitted into a room too big by up to 11,000 each */
    u32 pend = (one + (para_on_track(t) ? 0u : load_extra[t])) * (u32)n;
    if (fits_now(sum, one * (u32)n, one, floor)) {
        load_pend += pend;                      /* (the DSP's next packet will show it) */
        return;
    }
    if (TICK_DUE)                               /* this tick's copy first (the allocator would make it, over ours) */
        TICK_COPY();
    extern u32 hold_latch(void);
    u32 lat = hold_latch();                     /* (2026-11-19: never a DRONE HOLD latch, held or not; 2026-11-20 nor a
                                                 * HOLD (stock sustain) latch: hold.c) */
    u32 held = HELD & ~lat, tails = 0;
    for (int v = 0; v < 16; v++) {              /* released voices still sounding, of our machines (2026-11-13) */
        int o = VOICE(v)[1];
        if (!(HELD & (1u << v)) && !(lat & (1u << v)) && o <= 15 && !load_stock[o]
            && smp_tlm_cost[v] > LOAD_TAIL)
            tails |= 1u << v;
    }
    int own = LIVE_HAS[t] != 0;
    u32 cand = own ? LIVE_MASK[t] : LIVE_POOL;
    u32 keep = cand & tails ? tails : held;     /* a release tail first, else a held voice */
    if (!(cand & keep)) {                       /* nothing sounding to steal: let it take a free slot (the guard decides) */
        load_pend += pend;                      /* (2026-12-07: it takes the rooms all the same: the tick's next note sees it) */
        return;
    }
    tail_now = keep == tails;
    if (tail_now)
        load_tails++;
    load_over++;
    need_now = one * (u32)n;
    pend_now = pend;
    one_now = one;
    floor_now = floor;
    sum_now = sum;
    hid_t = t;
    hid_pool = LIVE_POOL & ~keep;
    LIVE_POOL &= keep;
    if (own) {
        hid_mask = LIVE_MASK[t] & ~keep;
        LIVE_MASK[t] &= keep;
    }
}

/* hooks.S: TAKEN the slots the allocator gave the note, FP the interrupt's frame */
void load_post(u32 taken, u8 *fp)
{
    stl_post();
    if (hid_t < 0)
        return;
    LIVE_POOL |= hid_pool & ~taken;             /* the hidden free slots back for the tick's other notes */
    if (hid_mask)
        LIVE_MASK[hid_t] |= hid_mask & ~taken;
    u32 sum = sum_now, freed = 0;
    for (int v = 0; v < 16; v++)
        if (taken & (1u << v)) {
            sum -= cost_was[v];                 /* what the stolen voices cost */
            freed += cost_was[v];
        }
    int bus = 0, voices = 0, by_room = room_now(&bus, &voices);
    u32 now = TICK;
    extern u32 hold_latch(void);
    u32 lat = hold_latch();                     /* DRONE HOLD's and HOLD's latches (hold.c) */
    while (!tail_now && (by_room ? !room_fits(need_now, one_now, floor_now, bus, voices, (int)freed)
                                 : sum + need_now > LOAD_AVAIL)) {   /* a heavy note: the next oldest held voices
                                                                       * released (never for a tail's steal: tail_now) */
        int best = -1;
        u32 at = 0;
        for (int v = 0; v < 16; v++) {
            u32 b = 1u << v;
            u32 st = *(volatile u32 *)(VOICE(v) + 8);
            int own = VOICE(v)[1];
            if (!(HELD & b) || (taken & b) || !cost_was[v] || st >= now || own > 15 || load_stock[own]
                || para_on_track(own) || (lat & b))
                continue;                       /* (a stock machine's slot costs as much released: not this way; nor a
                                                 * PARA chord's: hold.c keeps its note-off back while the chord is held;
                                                 * nor a DRONE HOLD latch, 2026-11-19: never let go for another note) */
            if (best < 0 || st < at) {
                best = v;
                at = st;
            }
        }
        if (best < 0)
            break;
        u32 b = 1u << best;
        KEY_UP((u32)best);
        *(volatile u32 *)(fp - 172) &= ~b;
        *(volatile u32 *)(fp - 164) |= b;
        if (VSTATE & b) {
            *(volatile u32 *)(fp - 160) &= ~b;
            *(volatile u32 *)(fp - 168) |= b;
            VSTATE &= ~b;
        }
        GATE_A[best] = 0;
        GATE_B[best] = 0;
        *(volatile u32 *)(VOICE(best) + 12) = 0;
        u32 gone = cost_was[best] - f2_slot(VOICE(best)[1]);   /* (2026-12-09: FILTER 2 runs on on the released
                                                                * slot, its track's still: not freed) */
        sum -= gone;
        freed += gone;                          /* (its release still sounds a while: the guard covers that) */
        taken |= b;                             /* (not picked twice) */
        load_keyups++;
    }
    load_pend += pend_now > freed ? pend_now - freed : 0;
    hid_t = -1;
}

/* -- the setting: SETTINGS > PERSONALIZE, VOICE BUDGET (after LIVE SELECT's row, made the same way: csrc/msel/live.c) */

#define NEW       ((u32 (*)(u32))0x40120544u)
#define ITEM_CTOR ((void (*)(u32, void *, void *, void *, void *, int, int))0x401173B8u)
#define MENU_ADD  ((void (*)(u32, u32))0x40116BEEu)
#define FN_DTOR   ((void (*)(void *))0x40188366u)
#define REDRAW    ((void (*)(u32))0x4011CA9Au)
#define MGR4      0x400A983Cu

struct fn { u32 store, pad, mgr, inv; };

extern void set_flag_put(u32 bit, int on);      /* jump.c */
extern char load_label[], load_box[];           /* hooks.S */

u32 load_rows = 0;

int load_on(void)
{
    return !BUDGET_OFF_NOW();
}

static void load_put(int on)
{
    if (on != load_on())
        set_flag_put(SET_BUDGET_OFF, !on);
}

const char *load_text(void)
{
    return "VOICE BUDGET";
}

void load_yes(u32 **fd)
{
    load_put(!load_on());
    REDRAW((*fd)[0] + 56);
}

void load_delta(u32 **fd, u32 unused, int delta)
{
    (void)unused;
    load_put(load_on() + delta > 0);
    REDRAW((*fd)[0] + 56);
}

static void fn_make(struct fn *f, u32 inv, u32 view)
{
    u32 *c = (u32 *)NEW(4);
    c[0] = view;
    f->store = (u32)c;
    f->pad = 0;
    f->mgr = MGR4;
    f->inv = inv;
}

/* live.c live_row, after LIVE SELECT's row */
void load_row(u32 view)
{
    struct fn f[4];
    u32 item = NEW(0x54);
    fn_make(&f[0], (u32)load_label, view);
    fn_make(&f[1], (u32)load_yes, view);
    fn_make(&f[2], (u32)load_box, view);
    fn_make(&f[3], (u32)load_delta, view);
    ITEM_CTOR(item, &f[0], &f[1], &f[2], &f[3], -1, 8);
    MENU_ADD(view, item);
    for (int i = 3; i >= 0; i--)
        FN_DTOR(&f[i]);
    load_rows++;
}

/* -- the lists' tag: how many voices of a choice fit (informational) --------------------------------------------- */

#define UI_TRACK_NOW (*(volatile u8 *)0x42432A6Cu)   /* the active track (page.c UI_TRACK) */
static char tagbuf[12];

static const char *fits(u32 c)
{
    int t = UI_TRACK_NOW;
    if (load_off || !c || t > 15 || !KIT)
        return 0;
    volatile u8 *s = SOUND(t);
    int f = s[0xDF];
    if (f >= 0 && f < 16)
        c += load_filter[f];
    for (int j = 0; j < 4; j++) {   /* (2026-11-28) INSERT 1, then the swaps of BR OVER SRR (csrc/fxswap) */
        int y = j ? fxs_pick[t][j - 1] : ins_sel[t][0];
        if (y < LOAD_INS_N && !(LOAD_BUS_MASK & (1u << y)))
            c += load_ins[y];
    }
    c += f2_slot(t);                            /* (2026-12-09) and its FILTER 2, as track_cost */
    int n = load_fit(c);
    if (n >= LOAD_VOICES)
        return 0;                               /* all 16 fit: the list's own tag */
    if (n <= 0)
        return "DSP FULL";
    int k = 0;
    if (n >= 10)
        tagbuf[k++] = (char)('0' + n / 10);
    tagbuf[k++] = (char)('0' + n % 10);
    const char *w = n == 1 ? " VOICE" : " VOICES";
    while (*w)
        tagbuf[k++] = *w++;
    tagbuf[k] = 0;
    return tagbuf;
}

/* page.c perc_tag: MACHINEDRUM's TYPE list, machine I */
const char *load_tag_md(int i)
{
    return i >= 0 && i < LOAD_MD_N ? fits(load_md[i]) : 0;
}

/* md_page.c mnm_pop_tag: choice C of control J of Monomachine-style machine MI, where the choice is an engine */
const char *load_tag_mnm(int mi, int j, int c)
{
    if (mi == LOAD_MI_PLAITS && j == LOAD_J_PLAITS && c < (int)(sizeof load_plaits / sizeof load_plaits[0]))
        return fits(load_plaits[c]);
    if (mi == LOAD_MI_SOPHIE && j == LOAD_J_SOPHIE && c < (int)(sizeof load_sophie / sizeof load_sophie[0]))
        return fits(load_sophie[c]);
    int h = mnm_host(mi);                       /* a host's SEL (MONOMACHINE's ENGN, DRUM's TYPE): its place's */
    if (h >= 0 && j == mnm_host_j[h] && c >= 0 && c < mnm_host_n[h])
        return fits(mnm_cost(mnm_host_place[mnm_host_at[h] + c]));
    return 0;
}

