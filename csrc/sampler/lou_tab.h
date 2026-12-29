/* 2.0, "the tables' room", the ColdFire's part (docs/design/dsp-load/dsp-room-2026-12-17.md section 11; the DSP's is
 * dnfw.waverider.ldtables). A part of lou.c, included there: the planner lends the lamps the room of stock's WAVETONE and
 * SWARMER tables (TAB, 296,960 bytes of L2). Stock's two machines always play: while the room is lent they read a copy of
 * their tables in DDR, the same words, which costs SWARMER up to 8.6 % of the DSP (16 voices, N.MOD 127; the DN2,
 * 2026-12-19) and WAVETONE up to 1 %.
 *   last    a lamp goes there only when it fits nowhere else, its fallback (DDR) included (lou.c place_areas); the tables
 *           leave for it first (their UNLOAD, then, once the DSP said so, the lamp's LOAD), and only when tab_may_lend says so
 *   back    when nothing is in the room, at once; and when every lamp there would fit in the pool's other blocks: those lamps
 *           leave and come back there, only while the sequencer is stopped, and the DSP refuses each one that still sounds
 *           (tab_home)
 *   never   until the DSP said once that the tables are LIVE (its copies in DDR compared at power-on): lou_tab_seen */

#define TAB_BYTES (LOU_TAB_HI - LOU_TAB_LO)
static const u32 tab_blk[1][2] = {{LOU_TAB_LO, LOU_TAB_HI}};
u32 lou_tab_seen D_ = 0;                        /* the DSP gave the tables LIVE once: the room may be lent */
static u32 tab_use D_;                          /* (plan) a lamp may be placed there now */
static u32 tab_leave D_;                        /* (plan) a lamp would fit if the tables left */
static u32 tab_try D_;                          /* (plan) tab_home's trial: no room is asked for */
static u32 tab_went D_;                         /* the slots the request in flight sends home */
static u32 tab_wait D_, tab_keep D_;            /* a lamp refused to go home, or the tables' LOAD failed: as s_wait, s_keep */
u32 lou_tab_homes D_ = 0;                       /* requests that sent lamps home (the host test's and the DN2's reading) */

#ifdef LOU_HOST
extern u32 lou_host_play;
#define PLAYING_() lou_host_play
#else
u32 transport(void);                            /* livectl/seq.c: 0 stopped, 1 playing, 2 paused */
#define PLAYING_() transport()
#endif

static u32 tab_in(void) { return ISR_(lou_live) >> LOU_TAB_SLOT & 1u; }

/* THE rule: may the room be lent now? Whatever machine plays (the User, 2026-12-19: "yes allow it, if we need more dsp ram
 * for new genies, offload the tables") */
static int tab_may_lend(void) { return lou_tab_seen && tab_in(); }

static int in_tab(u32 at) { return at >= LOU_TAB_LO && at < LOU_TAB_HI; }
static u32 tab_fit(u32 bytes, u32 al, u32 gone) { return tab_use ? fit(tab_blk, 1u, bytes, al, gone, 0) : 0u; }

/* the slots with their code or an area in the room, and those of their genies' other parts */
static u32 tab_holders(void)
{
    u32 m = 0, all = 0, n = units_n();
    for (u32 s = 0; s < LOU_LAMP_SLOTS; s++) {
        u32 hit = s_unit[s] && in_tab(s_place[s]);
        for (u32 j = 0; j < LD_AREA_MAX; j++)
            hit |= s_unit[s] && in_tab(s_ap[s][j]);
        m |= hit << s;
    }
    for (u32 s = 0; s < LOU_LAMP_SLOTS && m; s++)
        for (u32 t = 0; t < LOU_LAMP_SLOTS && s_unit[s]; t++)
            if ((m >> t & 1u) && (s == t || (s_unit[s] - 1u < n && s_unit[t] - 1u < n && u_key[s_unit[s] - 1u] != NOKEY
                                             && u_key[s_unit[s] - 1u] == u_key[s_unit[t] - 1u])))
                all |= 1u << s;
    return all;
}

static void op(u32 kind, u32 slot, u32 unit, u32 place);
static void take_back(u32 m0, const u8 *pk, u32 np);
static u32 try_genie(const u8 *pk, u32 np, u32 gone, u32 *waiting);

/* (plan, nothing else to ask) the lamps in the room go home, all together, when each fits in the other blocks with the
 * others gone: a trial of their placing, taken back; then their UNLOADs, a genie's last part first. The next plan places
 * them, and the tables come back. Never while the sequencer runs, nor with an effect there (an insert's lamp is in use as
 * long as a track has it: it would only be refused) */
static void tab_home(u32 now)
{
    u32 h = tab_holders(), n = units_n(), w[MW], ok = 1;
    for (u32 i = 0; i < MW; i++)
        w[i] = 0;
    if (!h || lou_req[2] || PLAYING_() || (tab_wait && (int)(now - tab_keep) < 0))
        return;
    for (u32 s = 0; s < LOU_LAMP_SLOTS; s++)
        if (h >> s & 1u)
            ok &= s_unit[s] - 1u < n && lou_want[s_unit[s] - 1u]
                  && (u_key[s_unit[s] - 1u] < LOU_INS_KEY || u_key[s_unit[s] - 1u] >= LOU_MACH_ID);
    tab_use = 0;
    tab_try = 1;
    for (u32 s = 0; s < LOU_LAMP_SLOTS && ok; s++) {
        u8 pk[LOU_PARTS_MAX];
        u32 np = h >> s & 1u ? parts_of(s_unit[s] - 1u, pk) : 0u;
        if (np && pk[0] == s_unit[s] - 1u)
            ok = !try_genie(pk, np, h, w);
        lou_req[2] = 0;                         /* (the trial's places stay marked, its ops are never sent) */
        q_at = &lou_req[4];
    }
    tab_try = 0;
    take_back(0, 0, 0);
    for (u32 p = LOU_PARTS_MAX; p-- && ok;)
        for (u32 s = 0; s < LOU_LAMP_SLOTS; s++)
            if ((h >> s & 1u) && u_part[s_unit[s] - 1u] == p)
                op(LOU_UNLOAD, s, s_unit[s] - 1u, 0);
    if (!ok)
        return;
    tab_went = h;
    lou_tab_homes++;
}

/* (plan, at its end) the tables leave for a lamp that has no other room; or, out with nothing in their room and nobody on
 * the way there, they come back */
static void tab_end(u32 now)
{
    if (!lou_tab_seen || lou_req[2] >= LOU_OPS_MAX)
        return;
    if (tab_in()) {
        if (tab_leave)
            op(LOU_UNLOAD, LOU_TAB_SLOT, units_n(), 0);
        return;
    }
    u32 hit = tab_holders();
    for (u32 s = 0; s < LOU_LAMP_SLOTS; s++) {
        hit |= q_unit[s] && in_tab(q_place[s]);
        for (u32 j = 0; j < LD_AREA_MAX; j++)
            hit |= (u32)in_tab(q_ap[s][j]);
    }
    if (!hit && (!tab_wait || (int)(now - tab_keep) >= 0))
        op(LOU_LOAD, LOU_TAB_SLOT, units_n(), LOU_TAB_LO);
    else if (hit)
        tab_home(now);
}

/* (answered) a lamp that refused to go home, or the tables' LOAD that failed (the copy is read on): left alone a while,
 * longer each time in a row */
static void tab_answered(u32 now)
{
    u32 bad = tab_went & ISR_(lou_live);
    for (u32 j = 0; j < lou_req[2]; j++)
        bad |= lou_req[4u + 2u * j] >> 16 == (LOU_LOAD << 8 | LOU_TAB_SLOT) && !tab_in();
    tab_went = 0;
    tab_wait = !bad ? 0u : !tab_wait ? KEEP : 2u * tab_wait < KEEP_MAX ? 2u * tab_wait : KEEP_MAX;
    tab_keep = now + tab_wait;
}

/* (the meter) the room as a part of the lamps' pool; and its bytes while stock's tables are out */
static u32 tab_room(void) { return lou_tab_seen ? TAB_BYTES : 0u; }
u32 lou_tab_away(void) { return lou_tab_seen && !tab_in() ? TAB_BYTES : 0u; }
