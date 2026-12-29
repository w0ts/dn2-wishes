/* FILTER 2's ColdFire half: its values, the field, FILTER 2 SEL's pick, the frame's words (the User, 2026-11-22;
 * docs/design/effects/filter2.md, dnfw.filter2.design). OS 1.12. The pages: f2_page.c.
 *
 * 2026-11-26 (the User: "the same as filter 1, plus OFF"): FILTER 2's TYPE is OFF or one of filter 1's 11 filter types
 * (f2.h), its pages filter 1's for that type, knob for knob, plus MIX (SER / PAR on its push) and DRIV.
 *
 * The values: the sound's wishes record field WT_FLT2 (f2_get: no field = OFF), 20 bytes, saved with the sound. A field
 * of an older build (10 bytes until 2026-11-25, 16 until 2026-11-26) is converted once to the nearest new settings and
 * written as 20 bytes (f2_poll, convert): its sound may change (the old ANALOG FILTER 2 was one A2 filter, the new one is
 * filter 1's ANALOG machine). A trig held, a knob turned sets that step's lock (csrc/slides kinds SL_K_F2.., ids
 * 218..230, heads 0x62..0x6E; kind 0 TYPE retired: never set, ignored). The knobs are the matrix's destinations
 * 0xCE + kind (csrc/matrix/matrix.c MX_F2_DEST: the voice knob row's cells 22..35; 0xCE TYPE retired: f2_frame takes
 * TYPE from the track). BASE, WDTH, BW.RT, PAR and RSET are the track's (no lock, no route).
 *
 * Per voice, every frame (the audio interrupt): f2_prep, before the matrix's voice loop, writes each voice's SET (its
 * track's knobs from the UI pass's f2_tcell, its last trig's locks over them) into f2_vrow; the loop copies it into
 * the voice's cells and the routes add; f2_frame, after it, packs half the voices' cells a frame (every voice every
 * 2nd frame, the same work every frame) into the DSP's words (dnfw.filter2.design.pack_slot; slot s = voice s) and
 * moves f2_gen when a word changed. csrc/sampler/link.c sends the slots' 64 words (F2_SLOTS_OFF), then the header's 2
 * (F2_POOL_OFF), so a header never reaches the DSP ahead of its slots.
 */
#include "../include/sram_pool.h"
#include "f2.h"

#define SOUND_SLOT(s, k) (*(volatile u16 *)((s) + 0x14u + 2u * (u32)(k)))   /* a sound's value slot, 0..127 high byte */
#define VSOUND     ((volatile u32 *)0x800052A8u)              /* the sound voice v plays (matrix.c) */

/* the words (dnfw.filter2.design; cpage.py defines F2_MAGIC, F2_HDR_WORDS 2, F2_SLOT_WORDS 64, F2_WORDS 66): f2_pkt
 * holds the header's 2 words, then 4 a voice slot */
_Static_assert(F2_WORDS == F2_HDR_WORDS + F2_SLOT_WORDS && F2_SLOT_WORDS == 4 * 16, "FILTER 2's words: 2 + 4 x 16");
_Static_assert(F2_TAG_NONE == 16 + 1, "f2_frame: a voice of no track (16) is tagged 16 + 1");

/* by TYPE (f2.h): OFF shows MULTI-MODE's page (its values kept for when a type is picked) */
const u16 f2_rec_freq[N_TYPES] = {36, 36, 39, 41, 54, 57, 318, 36, 36, 36, 36, 36};
const u16 f2_rec_res[N_TYPES] = {37, 37, 40, 42, 55, 58, 319, 37, 37, 37, 37, 37};
const u16 f2_rec_g[N_TYPES] = {38, 38, 0, 43, 56, 59, 320, 38, 38, 38, 38, 38};
const u8 f2_g_top[N_TYPES] = {127, 127, 0, 127, 127, 2, 127, 127, 127, 127, 127, 127};
const u8 f2_g_def[N_TYPES] = {0, 0, 0, 0, 127, 0, 127, 0, 0, 0, 0, 0};     /* the records' defaults (stock 1.12) */
const u8 f2_res_def[N_TYPES] = {0, 0, 0, 64, 0, 0, 0, 0, 0, 0, 0, 0};      /* (EQUALIZER's GAIN: 64, 0 dB) */

static const u8 TOP[N_K] = {N_TYPES - 1, 127, 127, KEYT_TOP, 127, 127, 127, 127, 127, 127, 127, 127, 127};
static const u8 VAT[N_K] = {V_TYPE, V_G, V_DRIV, V_KEYT, V_FHI, V_RES, V_ENV, V_MIX, V_ATK, V_DEC, V_SUS, V_REL,
                            V_DEL};
/* OFF; G 0; no drive; no key tracking; open; no reso; ENV 0; MIX full; stock's filter envelope's defaults (records
 * 44..48: DEL 0, ATK 0, DEC 64, SUS 0, REL 64); RSET OFF; BASE 0, WDTH 127, BW.RT PRE (records 52, 53, 60) */
static const u8 DEF[V_N] = {0, 0, 0, 0, 64, 127, 0, 0, 127, 0, 0, 64, 0, 64, 0, 0, 0, 127, 0, F2_VERSION};
/* the old fields' MODE (LP12 LP24 BP HP NOTCH) -> ANALOG's MODE knob: the middle of the mode's fifth of 0..127 */
static const u8 MODE_G[5] = {13, 38, 64, 89, 114};

u32 f2_gen F2D = 0;                             /* moves when the words change (link.c sends them) */
u32 f2_pkt[F2_WORDS] F2D;                       /* MAGIC | counter, ON | PAR << 16, then 4 words a voice slot */
/* each track's knobs as cells; row 16: no track. (2026-12-02, round 2 B) in P0 (sram_pool.h SP_F2T): zero from the
 * load (matrix.c sp2_home) as main's .data was, written by f2_poll (the UI pass), read by f2_prep (the frame) */
#define f2_tcell ((u16 (*)[N_C])SP_F2T)
void sp2_home(void);                    /* csrc/matrix/matrix.c: f2_tcell zeroed once a load (row 16 stays 0) */
_Static_assert(17u * N_C * 2u == 476u, "sram_pool.h SP_F2T: 17 rows of N_C cells");
/* (2026-12-02, sram-p0) each voice's SET: written straight into its knob row's FILTER 2 cells (matrix.c, in the
 * DSP frame's on-chip SRAM, csrc/include/sram_pool.h F: the frame's scratch between the send and the build), the
 * routes then added there; was f2_vrow, copied in by the voice loop */
#define F2_VROW(v) ((u16 *)(SP_B + 2u * SP_B_CELLS * (u32)(v) + 2u * 22u))
u8 f2_vlk[16][N_K] F2D;                         /* each voice's last trig's locks, 0xff none */
u16 f2_vlocked F2D = 0;                         /* bit v: voice v's last trig held one */
u8 f2_vtrack[16] F2D;                           /* each voice's track this frame (16: none) */
u32 f2_par F2D = 0;                             /* bit t: track t's FILTER 2 is PAR */
u32 f2_rset F2D = 0;                            /* bit t: track t's FILTER 2 envelope's RSET is ON */
u32 f2_bwrt F2D = 0;                            /* bit t: track t's BW.RT is POST */
u32 f2_on F2D = 0;                              /* bit t: track t's TYPE is not OFF */
u8 f2_type[16] F2D;                             /* track t's TYPE (csrc/load: its cost) */
u8 f2_tbw[16][2] F2D;                           /* track t's BASE, WDTH */
u32 f2_packs F2D = 0, f2_converts F2D = 0, f2_picks F2D = 0;   /* (the checks) frames packed; fields converted; picks */
static u32 seen_edits F2D = 0xFFFFFFFFu;
static u32 seen_kit F2D = 0;
static int retry F2D = 0;                       /* a conversion not written yet (the record not read): again */
static int phase F2D = 0;
/* (2026-12-27, the User's DN2: 20-50 ms of a new note unfiltered) a voice whose track changed since the last frame (a new
 * note): f2_prep turns the frame's half to the voice's, so f2_frame packs it in this frame (it waited up to a frame),
 * and asks link.c for an urgent packet: sent after a command or the inserts' packet, without the 2-period wait and
 * ahead of the FX page's, TAPE's, the levels' and the ASSIGN's (they waited for those: under traffic, never). 2: the
 * packet of this frame and of the next (a note whose voices are in both halves); link.c halves it at each packet */
u32 f2_urgent F2D = 0;

/* -- the values ----------------------------------------------------------------------------------------------- */

static void defaults(u8 *v)
{
    for (int i = 0; i < V_N; i++)
        v[i] = DEF[i];
}

static u8 clamp(int x, int top)
{
    return (u8)(x < 0 ? 0 : x > top ? top : x);
}

/* a field of an older build (10 or 16 bytes, its first 16 in V) -> the nearest new settings (the User, 2026-11-26):
 * MODL 1..5 -> TYPE 6 + MODL; MODE m -> G the middle of ANALOG MODE's fifth m; KEY.T k (2 x k/127 x (note - 60)) ->
 * min(100, round(200 k / 127)) % (filter 1's law, clamped at its 1x); ENV e (+-6 octaves) -> 64 + round((e - 64) x
 * 128 / 126); FREQ RES DRIV MIX PAR ATK DEC RSET kept; an ANALOG type's second filter transparent: FRQ2 127, RES2 0,
 * MOD2 LP12 in SUS, REL, DEL's places (OFF keeps them; 2026-12-20: one ANALOG filter, SUS REL read by nothing on an
 * ANALOG type, DEL its envelope's delay: 0); BASE WDTH BW.RT the defaults. A 10-byte field first takes
 * filter 1's envelope of the same sound (its value slots 70 DEL .. 75 RSET), as it was heard */
static void convert(u32 s, u8 *v, int n)
{
    static const u8 OLD_SLOT[6] = {71, 72, 73, 74, 70, 75};            /* ATK DEC SUS REL DEL RSET */
    if (n == V_OLD)
        for (int i = 0; i < 6; i++) {
            u32 x = SOUND_SLOT(s, OLD_SLOT[i]) >> 8;
            v[V_ATK + i] = (u8)(V_ATK + i == V_RSET ? x != 0 : x > 127u ? 127u : x);
        }
    int m = v[V_TYPE] > 5 ? 5 : v[V_TYPE], mode = v[V_G] > 4 ? 4 : v[V_G];
    int k = v[V_KEYT] > 127 ? 127 : v[V_KEYT], e = (v[V_ENV] > 127 ? 127 : v[V_ENV]) - 64;
    v[V_TYPE] = (u8)(m ? 6 + m : 0);
    v[V_G] = MODE_G[mode];
    v[V_KEYT] = clamp((200 * k + 63) / 127, KEYT_TOP);
    e *= 128;
    v[V_ENV] = clamp(64 + (e >= 0 ? (e + 63) / 126 : -((63 - e) / 126)), 127);
    v[V_RSET] = v[V_RSET] != 0;
    if (m) {
        v[V_SUS] = 127;
        v[V_REL] = 0;
        v[V_DEL] = 0;
    }
    v[V_BASE] = DEF[V_BASE];
    v[V_WDTH] = DEF[V_WDTH];
    v[V_BWRT] = DEF[V_BWRT];
    v[V_VER] = F2_VERSION;
}

/* (2026-12-20, the User: "Reset DEL to 0 on load") a 20-byte field of version 2 or before: an ANALOG type's DEL was its
 * second filter's MOD2 -> 0 (-> 1, the field to be written again: f2_poll); any other type keeps its DEL. Version 3 */
static int got_old F2D = 0;                     /* get_len's last field was a version 2 ANALOG one, changed in V */

static int upgrade(u8 *v)
{
    int analog = v[V_VER] < F2_VERSION && f2_type_of(v) >= T_ANALOG;
    if (v[V_VER] < F2_VERSION) {
        if (analog)
            v[V_DEL] = 0;
        v[V_VER] = F2_VERSION;
    }
    return analog;
}

/* sound S's field (-> its stored length: an old field converted in V), else the defaults (OFF) (-> 0) */
static int get_len(u32 s, u8 *v)
{
    got_old = 0;
    u8 b[96];                                   /* (2026-12-10) the field whole: MOD SETUP's marks run to 96 bytes */
    int n = s ? wish_get(s, WT_FLT2, b, sizeof b) : -1;
    if (n > 0 && n <= (int)sizeof b && wish_old_marks(b, n))
        n = -1;                                 /* MOD SETUP's marks saved at the shared old tag: not FILTER 2's */
    for (int i = 0; i < V_N; i++)
        v[i] = b[i];
    if (n >= V_N) {
        got_old = upgrade(v);
        return n;                               /* (a longer field of a later build: its first 20 bytes) */
    }
    if (n == V_OLD || n == V_OLD16) {
        convert(s, v, n);
        return n;
    }
    defaults(v);
    return 0;
}

void f2_get(u32 s, u8 *v)
{
    get_len(s, v);
}

int f2_type_of(const u8 *v)
{
    return v[V_TYPE] < N_TYPES ? v[V_TYPE] : 0;
}

int f2_top(const u8 *v, int k)
{
    return k == K_G ? f2_g_top[f2_type_of(v)] : TOP[k];
}

int f2_knob(const u8 *v, int k)                 /* kind K's value 0..top */
{
    int x = v[VAT[k]], top = f2_top(v, k);
    return x > top ? top : x;
}

static u16 cell(const u8 *v, int k)             /* kind K as a cell (the knob << 8; FREQ its stored word) */
{
    if (k == K_FREQ) {
        u32 f = (u32)v[V_FHI] << 8 | v[V_FLO];
        return (u16)(f > 0x7F00u ? 0x7F00u : f);
    }
    return (u16)(f2_knob(v, k) << 8);
}

void f2_set_knob(u8 *v, int k, int x)
{
    v[VAT[k]] = (u8)x;
    if (k == K_FREQ)
        v[V_FLO] = 0;
}

/* the field written, or removed when it is the defaults (OFF: no field, as an old sound reads) */
int f2_put(u32 s, const u8 *v)
{
    int same = 1;
    for (int i = 0; i < V_N; i++)
        same &= v[i] == DEF[i];
    int r = wish_marks_out(s);                  /* (2026-12-10) MOD SETUP's marks saved at 0x0015: moved first */
    return r < 0 ? r : wish_put(s, WT_FLT2, v, same ? 0u : (u32)V_N);
}

u32 f2_ui_sound(void)
{
    return KIT ? SOUND(UI_TRACK & 15u) : 0;
}

/* 2026-12-20 (the User: "Reset DEL to 0 on load"): an ANALOG filter type (SVF .. MS20, sound byte 0xDF 7..11) is ONE
 * filter since 2026-12-20, and record 44, its second filter's MOD2 before, is its envelope's DEL. A sound whose filter 1
 * is an ANALOG type and whose wishes record has no WT_A1F mark is one of an older build: its DEL is set 0 once (stock's
 * setter, as msel.c flt_commit sets its defaults) and the mark written (a1f_poll: one track a UI pass, so a sound loaded
 * at any time is seen). msel.c flt_commit marks a sound committed to an ANALOG type (its DEL is this build's from then
 * on). Any other filter type: nothing read, nothing written. FILTER 2's own field: F2_VERSION 3 (get_len) */
#define SND_FILTER(s) (*(volatile u8 *)((s) + 0xDFu))
#define A1F_PARAM_SET ((u32 (*)(u32, u32, u32))0x40041A40u)          /* (msel.c A2D_*: measured in the 1.12 image) */
#define A1F_SET_VALUE ((u32 (*)(u32, u32, u32, u32, u32, u32, u32))0x40037326u)
#define A1F_UI_OWNER  ((u32 (*)(void))0x4018AC5Au)
#define A1F_DEL_ID    44u
#define A1F_DEL_SLOT  70
#define A1F_VERSION   1u
u32 f2_a1f_dels F2D = 0;                        /* (the checks) old sounds' DEL set 0 */
static int a1f_t F2D = 0;

static int a1f_analog(u32 s)
{
    u8 f = SND_FILTER(s);
    return f >= T_ANALOG && f < N_TYPES;
}

static int a1f_marked(u32 s)
{
    u8 b[4];
    return wish_get(s, WT_A1F, b, sizeof b) > 0;
}

void f2_a1f_mark(int track)
{
    static const u8 V[1] = {A1F_VERSION};
    u32 s = KIT ? SOUND(track & 15) : 0;
    if (s && a1f_analog(s) && !a1f_marked(s))
        wish_put(s, WT_A1F, V, 1u);             /* (no room: marked on a later commit; until then it reads as old) */
}

static void a1f_poll(void)
{
    int t = a1f_t;
    a1f_t = (t + 1) & 15;
    u32 s = KIT ? SOUND(t) : 0;
    if (!s || !a1f_analog(s) || a1f_marked(s))
        return;
    if (SOUND_SLOT(s, A1F_DEL_SLOT) != 0) {
        u32 owner = A1F_UI_OWNER(), ps = owner ? A1F_PARAM_SET(owner, A1F_DEL_ID, (u32)t) : 0;
        if (!ps)
            return;                             /* (no owner yet: again on this track's next turn) */
        A1F_SET_VALUE(ps, A1F_DEL_ID, 0u, (u32)t, 0, 0, 1);
        if (SOUND_SLOT(s, A1F_DEL_SLOT) != 0)
            return;
        f2_a1f_dels++;
    }
    f2_a1f_mark(t);
}

/* page.c wr_poll, every UI pass: each track's knobs as cells, again when the kit or any record moved; an old field
 * written once as 20 bytes (convert) */
void f2_poll(void)
{
    {
        extern void f2_page_poll(void);
        f2_page_poll();                         /* FILTER 2 OFF: its pages close (f2_page.c, 2026-12-11) */
    }
    a1f_poll();                                 /* (2026-12-20) an older build's ANALOG filter 1: DEL 0, once */
    u32 kit = KIT;
    if (!kit || (kit == seen_kit && wish_edits == seen_edits && !retry))
        return;
    sp2_home();                         /* (2026-12-02, round 2 B) f2_tcell in P0 zeroed once at the load, before this */
    seen_kit = kit;
    seen_edits = wish_edits;
    retry = 0;
    u32 par = 0, on = 0, rset = 0, bwrt = 0;
    for (int t = 0; t < 16; t++) {
        u8 v[V_N];
        int n = get_len(SOUND(t), v);
        if (n == V_OLD || n == V_OLD16 || got_old) {
            if (f2_put(SOUND(t), v) == 0)
                f2_converts++;
            else
                retry = 1;
        }
        for (int k = 0; k < N_K; k++)
            f2_tcell[t][k] = cell(v, k);
        f2_tcell[t][N_K] = 0;
        int ty = f2_type_of(v);
        f2_type[t] = (u8)ty;
        f2_tbw[t][0] = clamp(v[V_BASE], 127);
        f2_tbw[t][1] = clamp(v[V_WDTH], 127);
        on |= (ty != 0) << t;
        par |= (v[V_PAR] != 0) << t;
        rset |= (v[V_RSET] != 0) << t;
        bwrt |= (v[V_BWRT] != 0) << t;
    }
    f2_par = par;
    f2_on = on;
    f2_rset = rset;
    f2_bwrt = bwrt;
}

/* -- FILTER 2 SEL (csrc/msel/msel.c): its rows are the types, OFF + filter 1's 11 ------------------------------ */

int f2_sel_row(int t)                           /* track T's row: its TYPE */
{
    u8 v[V_N];
    if (!KIT || t < 0 || t > 15)
        return 0;
    f2_get(SOUND(t), v);
    return f2_type_of(v);
}

/* track T's FILTER 2 set to type ROW (OFF keeps every value) -> 1 when it changed. A type whose RES or G means something
 * else than the type before's (EQUALIZER's GAIN, the combs' LPF, LEGACY's TYPE 0..2) takes their defaults (2026-11-26,
 * in STATE.md's COLDFIRE QUESTIONS for the User); FREQ and the rest are kept */
int f2_sel_pick(int t, int row)
{
    u8 v[V_N];
    if (!KIT || t < 0 || t > 15 || row < 0 || row >= N_TYPES || row == f2_sel_row(t))
        return 0;
    u32 s = SOUND(t);
    f2_get(s, v);
    int o = f2_type_of(v);
    v[V_TYPE] = (u8)row;
    if (row && o) {
        if (f2_res_def[o] != f2_res_def[row])
            v[V_RES] = f2_res_def[row];
        if (f2_g_def[o] != f2_g_def[row] || f2_g_top[o] != f2_g_top[row])
            v[V_G] = f2_g_def[row];
    }
    if (row && v[V_G] > f2_g_top[row])
        v[V_G] = f2_g_top[row];
    f2_put(s, v);
    f2_picks++;
    smp_overlay_dirty = 1;
    return 1;
}

/* LIVE SELECT (msel.c ls_save / ls_revert): track T's field as it is (-> its length, -1 none; OUT holds 32 bytes, at
 * most V_N copied), and put back */
int f2_save(int t, u8 *out)
{
    return KIT && t >= 0 && t < 16 ? wish_get(SOUND(t), WT_FLT2, out, V_N) : -1;
}

void f2_restore(int t, const u8 *v, int n)
{
    if (!KIT || t < 0 || t > 15)
        return;
    u8 now[V_N];
    if (wish_get(SOUND(t), WT_FLT2, now, V_N) == n) {
        int same = 1;
        for (int i = 0; i < n && i < V_N; i++)
            same &= now[i] == v[i];
        if (same)
            return;                             /* (as it was: no record written) */
    }
    wish_put(SOUND(t), WT_FLT2, v, n > 0 ? (u32)(n > V_N ? V_N : n) : 0u);
}

/* -- the frame ------------------------------------------------------------------------------------------------ */

/* csrc/slides sl_apply: voice V's trig's FILTER 2 locks (LK[k] 0..127, 0xffff none), 0: none. Kind 0 (TYPE) is retired
 * (picked in FILTER 2 SEL, not lockable): ignored. G (kind 1) is clamped by the voice's type in f2_frame */
void f2_trig(u32 v, const u16 *lk)
{
    if (v > 15u)
        return;
    int any = 0;
    for (int k = 0; k < N_K; k++) {
        u32 x = lk && k > K_TYPE ? lk[k] : 0xFFFFu;
        f2_vlk[v][k] = x > 127u ? 0xFFu : (u8)(x > TOP[k] ? TOP[k] : x);
        any |= f2_vlk[v][k] != 0xFFu;
    }
    f2_vlocked = (u16)(any ? f2_vlocked | 1u << v : f2_vlocked & ~(1u << v));
}

/* matrix.c mx_eval, before its voice loop: each voice's SET (its track's knobs, its trig's locks over them).
 * (2026-12-20, cpucut2: the same work, fewer instructions) each voice's sound read once a frame (it was read twice) and
 * the lock bits once a frame (they were read once a voice): a write landing in the middle of this loop now counts from
 * the next frame for the whole voice, where before part of it could see the old value and part the new. The track is
 * found as before: the quotient of the offset by 1,163 (off x 3,607 >> 22, exact for 16 x 1,163 > off), kept only
 * when the offset is that track's start (a quotient of 16 never is: the offset is below 16 x 1,163) */
void f2_prep(u32 kit52)
{
    const u32 locked = f2_vlocked;
    u16 *row = F2_VROW(0);
    for (u32 v = 0; v < 16u; v++, row += SP_B_CELLS) {
        const u32 off = VSOUND[v] - kit52;
        u32 t = 16u;                                /* (no sound of the kit, or inside one, not its start) */
        if (off < 16u * 1163u) {
            const u32 q = (off * 3607u) >> 22;
            if (off == 1163u * q)
                t = q;
        }
        if (f2_vtrack[v] != t) {
            phase = (int)(v >> 3) ^ 1;              /* (f2_frame turns it first) */
            f2_urgent = 2;
        }
        f2_vtrack[v] = (u8)t;
        typedef u32 u32a __attribute__((may_alias));
        const u32a *src = (const u32a *)(const void *)f2_tcell[t];
        u32a *dst = (u32a *)(void *)row;
        dst[0] = src[0];
        dst[1] = src[1];
        dst[2] = src[2];
        dst[3] = src[3];
        dst[4] = src[4];
        dst[5] = src[5];
        dst[6] = src[6];
        if (locked >> v & 1u)
            for (int k = K_G; k < N_K; k++)
                if (f2_vlk[v][k] != 0xFFu)
                    row[k] = (u16)(f2_vlk[v][k] << 8);
    }
}

static u32 hi(u16 c, u32 top)                   /* a cell's knob, clamped to TOP */
{
    u32 x = (u32)c >> 8;
    return x > top ? top : x;
}

/* matrix.c mx_eval, after its voice loop (E2ROW the voice knob rows, the routes added; 0 when the matrix is not laid
 * out: the SET alone): half the voices' words a frame (voices 0..7, then 8..15: every voice every 2nd frame, the same
 * work every frame); f2_gen moves when a word changed. Every voice that plays a sound of the kit has its words, ON or
 * not (its envelope runs on the DSP whatever FILTER 2 is); TYPE, BASE, WDTH, BW.RT, RSET and PAR are its track's.
 * design.pack_slot:
 *   w0 = FREQ (15 bits) | RES << 15 | G << 22 | RSET << 29 | BW.RT << 30
 *   w1 = ENV | KEY.T << 7 | DRIV << 14 | MIX << 21 | TYPE << 28
 *   w2 = ATK | DEC << 7 | SUS << 14 | REL << 21      (ANALOG: ATK DEC; SUS REL unread, FRQ2 RES2 until 2026-12-20)
 *   w3 = DEL | BASE << 7 | WDTH << 14 | TAG << 21    (ANALOG: DEL its delay, MOD2 until 2026-12-20)
 * (2026-12-29, F2ATK) TAG: the voice's track + 1 (F2_TAG_NONE: no track of the kit). The DSP holds a voice's filter-envelope
 * trigger until its words carry the track the frame's slot map gives that slot (at most design.TRIG_WAIT blocks): a word
 * arriving after the note no longer starts the envelope on another track's knobs (the User's DN2: ATK 0 there, the level at
 * 1.0 at once, held by SUS 127: the note not filtered at all) */
void f2_frame(const u16 *krow)
{
    if (!krow) {                                /* (no matrix pass this frame: f2_prep did not run either) */
        u32 kit = KIT;
        if (!kit)
            return;
        f2_prep(kit + 52u);
    }
    phase ^= 1;                                 /* (2026-12-27: after f2_prep, which may set it for a new voice) */
    u32 v0 = phase ? 8u : 0u, on = 0, par = 0, changed = 0;
    const u16 *c = F2_VROW(v0);                 /* (sram-p0) the knob rows: the SET, the routes added if any;
                                                 * (cpucut2) a pointer stepped, was a multiply a voice */
    for (u32 v = v0; v < v0 + 8u; v++, c += SP_B_CELLS) {
        u32 t = f2_vtrack[v];
        u32 w0 = 0, w1 = 0, w2 = 0, w3 = (t + 1u) << F2_TAG_SHIFT;   /* (t 16: F2_TAG_NONE) */
        if (t < 16u) {
            u32 ty = f2_type[t] < N_TYPES ? f2_type[t] : 0u, f = c[K_FREQ] > 0x7F00u ? 0x7F00u : c[K_FREQ];
            w0 = f | hi(c[K_RES], 127) << 15 | hi(c[K_G], f2_g_top[ty]) << 22 | (f2_rset >> t & 1u) << 29
                 | (f2_bwrt >> t & 1u) << 30;
            w1 = hi(c[K_ENV], 127) | hi(c[K_KEYT], KEYT_TOP) << 7 | hi(c[K_DRIV], 127) << 14 | hi(c[K_MIX], 127) << 21
                 | ty << 28;
            w2 = hi(c[K_ATK], 127) | hi(c[K_DEC], 127) << 7 | hi(c[K_SUS], 127) << 14 | hi(c[K_REL], 127) << 21;
            w3 |= hi(c[K_DEL], 127) | (u32)f2_tbw[t][0] << 7 | (u32)f2_tbw[t][1] << 14;
            if (ty) {
                on |= 1u << v;
                par |= (f2_par >> t & 1u) << v;
            }
        }
        u32 *p = f2_pkt + F2_HDR_WORDS + 4u * v;
        changed |= (p[0] ^ w0) | (p[1] ^ w1) | (p[2] ^ w2) | (p[3] ^ w3);
        p[0] = w0;
        p[1] = w1;
        p[2] = w2;
        p[3] = w3;
    }
    u32 half = 0xFFu << v0, m = (f2_pkt[1] & ~(half | half << 16)) | on | par << 16;
    changed |= f2_pkt[1] ^ m;
    f2_pkt[1] = m;
    f2_packs++;
    if (changed || (f2_pkt[0] & 0xFFFF0000u) != F2_MAGIC) {
        f2_pkt[0] = F2_MAGIC | ((f2_pkt[0] + 1u) & 0xFFFFu);
        f2_gen++;
    }
}

/* link.c (the audio interrupt, as f2_frame): the words (header, then the slots) into W when they moved since *SEEN
 * -> 1 */
int f2_take(u32 *w, u32 *seen)
{
    u32 g = f2_gen;
    if (g == *seen)
        return 0;
    for (int i = 0; i < F2_WORDS; i++)
        w[i] = f2_pkt[i];
    if (f2_gen != g)
        return 0;                               /* rewritten as it was read: the next period */
    *seen = g;
    return 1;
}
