/* 2.0 (plugins.md 10.9, the main session's rulings 2026-12-15): the missing-lamp dialog. After stock's project LOAD, ONE
 * box lists every genie the project uses whose lamp is not in: a track's machine on a type no lamp fills (mgenie.c
 * mg_dead), an insert slot or an FX 1/3 swap holding an insert genie with no description (genies.c). The project is
 * loaded already and plays as it does with a lamp missing: '?' rows, the slots sent as OFF, their data kept and saved
 * back as loaded (ins.c ins_held, mgenie.c, fmt.c).
 *
 *   YES  LOAD ANYWAY: the box goes, the project stays as loaded.
 *   NO   CANCEL: the previous project loaded again, as last saved (stock's LOAD never writes the open project to its
 *        slot), through stock's own job queue as stock's PROJECT > LOAD posts it (reload() below); the previous project
 *        never saved (slot -1): the box goes, "NO: CLOSE (UNSAVED BEFORE)".
 *   UP / DOWN  the list, three lines at a time.
 * While it is up every key and knob is the box's (rec.c smp_ui_pop drops them, as the system meter's), and it is never
 * drawn over a stock dialog (page.c dialog_yield, the `dlg` it is polled with).
 *
 * The names: a machine genie's from the sound's WT_GENIE (lamp and name, written while its lamp was in: table.c), an
 * insert genie's from WT_INSG (below: lm_field, written beside it), else "MACHINE ?<type>" / "INSERT ?<type>"; a wide sound's
 * machine (another firmware's, or a lamp's: wide_line) from the same field, or by its owner's registry number. The box
 * opens once the LOAD is over, its sounds' wishes records read (W_WANT, store.c) and our message box gone or WAIT_MAX, and
 * no stock dialog is up. An Overbridge recall (csrc/recall/set.c) counts as a LOAD: stock makes it live by another routine,
 * which no LOAD counter sees; its own message ("2 SAMPLES MISSING") is read first, this box would cover it (2026-12-18). What
 * comes of a recall's box is told to the host (lm_told: csrc/recall/host.c); a LOAD's box is never told as a recall's.
 * Our popup frame (csrc/livectl/msg.c's box and font), taller: a title, three lines, two key lines. */
#include "../recall/recall.h"
#include "mlamp.h"

#define NOJT __attribute__((optimize("no-jump-tables")))

#define TEXT ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573Cu)
#define FONT 0x44508ED8u                                    /* the grid's label font (msg.c's) */
#define SET_DIRTY ((void (*)(void *))0x4011D5DEu)
#define FRAMES (*(volatile u32 *)0x4058F8D4u)               /* 1,500 a second */
#define ACTIVE_PROJECT (*(volatile signed char *)0x405CE899u)   /* pools.c's: 0..127, -1 unsaved */
#define BLK_READ ((int (*)(u32, u32, void *))0x4012C87Au)    /* pools.c's */
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)
#define KIT (*(volatile u32 *)0x800052A0u)                  /* tune.c's: the kit, track t's live sound at 52 + 1163 t */
#define SOUND_TYPE 0xDEu

#define SETTLE (FRAMES_S / 2u)                              /* the LOAD over: half a second before the records count */
#define FRAMES_S 1500u
#define WAIT_MAX (6u * FRAMES_S)                             /* records still wanted then: the box opens anyway */
#define LM_MAX 16                                           /* lines kept (more: the last says "+N MORE") */
#define LM_TEXT 21                                          /* 20 characters and the NUL */
#define LM_ROWS 3
#define SLOT_SECTOR(p) ((((u32)(p) + 11u) << 24) >> 9)      /* project slot P's header (drive-storage-research.md) */
#define SLOT_MAGIC 0xBEEFBACEu

#define K_YES 10u
#define K_UP 11u
#define K_NO 12u
#define K_DOWN 14u
#define F_PRESS 0x01u
#define F_REPEAT 0x08u
#define F_RELEASE 0x10u

/* the box (the canvas counts y up from the bottom; stock's title bar is y 54..63) */
#define BOX_X0 2
#define BOX_X1 125
#define BOX_Y0 1
#define BOX_Y1 52
#define ROW_Y(r) (44 - 8 * (r))                             /* text rows 0 (the title) .. 5 */

extern volatile u32 smp_pj_loads, smp_pj_begins, smp_pj_ends;
extern int lc_msg_visible(void);
extern u8 ins_sel[16][2];
extern int fxs_get(int t, int k);
extern int ins_genie(int y);
extern const u8 *ins_gdesc(int y);
extern int mg_dead(int t);
extern int lc_char_adv(u32 ch);
extern void cv_fill(void *cv, int x0, int y0, int x1, int y1, int on);

enum { ST_IDLE, ST_WAIT, ST_UP };
static u32 st D_ = ST_IDLE;
static u32 seen_loads D_ = 0, seen_recalls D_ = 0;
static int recalled D_ = 0;                                 /* the box, or the wait for it, is the last recall's */
volatile u32 lm_told D_ = 0;                                /* that recall's box for the host (recall.h) */
static int quiet_slot D_ = -1;                              /* ACTIVE_PROJECT while no LOAD runs */
static int back_slot D_ = -1;                               /* the project before the LOAD */
static u32 since D_ = 0;
static int drawn D_ = 0;                                    /* the box on the last frame (a redraw when it changes) */
static int top D_ = 0;
static int n_lines D_ = 0, more D_ = 0;
char lm_lines[LM_MAX][LM_TEXT] D_;                          /* the box's lines (the checks read them) */
char lm_back[LM_TEXT + 12] D_;                              /* its last line */
#ifdef WR_SEC_LMISS                                 /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC) */
static u8 *const hdr = (u8 *)WR_SEC_LMISS;
#else
static u8 hdr[512] __attribute__((section(".data"), aligned(4)));
#endif
static u32 eat D_ = 0;                                      /* keys whose press the box took (their releases too) */
volatile u32 lm_shown D_ = 0;                               /* boxes opened (the checks read them) */
volatile u32 lm_yes D_ = 0, lm_no D_ = 0;
volatile u32 lm_n D_ = 0;                                   /* the last box's lines (the checks) */

/* -- the names ------------------------------------------------------------------------------------------------------ */
static int put(char *to, int at, const char *s, int max)     /* S appended at AT (cut at MAX), -> the new end */
{
    while (*s && at < max)
        to[at++] = *s++;
    to[at] = 0;
    return at;
}

static int put_num(char *to, int at, int v, int max)
{
    char d[5];                                              /* (a lamp's registry number has 5 digits) */
    int n = 0;
    do
        d[n++] = (char)('0' + v % 10);
    while ((v /= 10) && n < 5);
    while (n && at < max)
        to[at++] = d[--n];
    to[at] = 0;
    return at;
}

static int name_ok(const u8 *v, u32 n)                       /* a printable name NUL-ended within N, zeros after */
{
    u32 k = 0;
    while (k < n && v[k] >= ' ' && v[k] <= '~')
        k++;
    if (k == n)
        return 0;
    for (; k < n; k++)
        if (v[k])
            return 0;
    return 1;
}

static void lamp_name(char *out, const u8 *lamp, u32 ln, const u8 *name, u32 nn)
{
    int at = put(out, 0, (const char *)lamp, (int)ln - 1);
    at = put(out, at, ": ", LM_TEXT - 1);
    put(out, at, (const char *)name, at + (int)nn - 1 < LM_TEXT - 1 ? at + (int)nn - 1 : LM_TEXT - 1);
}

static void fallback(char *out, const char *what, int type)
{
    put_num(out, put(out, 0, what, LM_TEXT - 1), type, LM_TEXT - 1);
}

/* WT_GENIE (mgenie.c's field): version 1, the type, the lamp's name (8), the genie's name (7), the short name (4) */
static int machine_name(char *out, u32 sound, int type)     /* -> 1 named */
{
    u8 v[21];
    if (wish_get(sound, WT_GENIE, v, sizeof v) != (int)sizeof v || v[0] != 1u || v[1] != (u8)type
        || !name_ok(v + 2, 8u) || !name_ok(v + 10, 7u) || !v[2] || !v[10])
        return 0;
    lamp_name(out, v + 2, 8u, v + 10, 7u);
    return 1;
}

/* WT_INSG (lm_field): version 1, then up to 5 of {slot (0, 1 the inserts, 2..4 the FX 1/3 swaps), type, the lamp's name
 * (8), the genie's name (5)} */
#define IG_V 1u
#define IG_E 15u
#define IG_MAX (2u + 5u * IG_E)
_Static_assert(IG_MAX == LM_FIELD, "WT_INSG's bytes (wish.h LM_FIELD)");

static int insert_name(char *out, u32 sound, u32 slot, int type)    /* -> 1 named */
{
    u8 v[IG_MAX];
    int n = wish_get(sound, WT_INSG, v, sizeof v);
    if (n >= 2 && n <= (int)IG_MAX && v[0] == IG_V && (u32)n == 2u + v[1] * IG_E)
        for (u32 k = 0; k < v[1]; k++) {
            const u8 *e = v + 2 + k * IG_E;
            if (e[0] == slot && e[1] == (u8)type && name_ok(e + 2, 8u) && name_ok(e + 10, 5u) && e[2] && e[10]) {
                lamp_name(out, e + 2, 8u, e + 10, 5u);
                return 1;
            }
        }
    return 0;
}

static void add_line(const char *s)                          /* once each */
{
    for (int k = 0; k < n_lines; k++) {
        int i = 0;
        while (s[i] && s[i] == lm_lines[k][i])
            i++;
        if (s[i] == lm_lines[k][i])
            return;
    }
    if (n_lines == LM_MAX) {
        more++;
        return;
    }
    put(lm_lines[n_lines++], 0, s, LM_TEXT - 1);
}

static u32 sound_of(int t) { return KIT + 52u + 1163u * (u32)t; }

static int missing_insert(int y) { return ins_genie(y) && !ins_gdesc(y); }

static int track_type(int t) { return (int)*(volatile signed char *)(sound_of(t) + SOUND_TYPE); }

static int slot_type(int t, u32 j) { return j < 2u ? ins_sel[t][j] : fxs_get(t, (int)j - 2); }

/* a genie once, named from the first track whose record names it (a track saved before its record existed has none) */
static void machine_line(int t0, int type, char *s)
{
    for (int t = t0; t < 16; t++)
        if (track_type(t) == type && machine_name(s, sound_of(t), type))
            return;
    const char *rift = mg3_rift_name(type);                 /* RIFT's types are named without a record: "RIFT: CONTOUR" */
    if (rift)
        put(s, put(s, 0, "RIFT: ", LM_TEXT - 1), rift, LM_TEXT - 1);
    else
        fallback(s, "MACHINE ?", type);
}

/* (2026-12-18, wide machine types: wish.h WT_UNKNOWN) a sound whose machine this build does not play names it by its
 * owner's registry number and that owner's machine: "LAMP 8193:5", "FIRMWARE 7:2"; no WTYPE in its record: "MACHINE ?" */
static void wide_line(u32 sound, u32 byte, char *s)
{
    const struct wish *w = wish_find(sound);
    u32 owner = 0, machine = 0;
    int at, r = MT_WIDE_LOST;

    if (machine_name(s, sound, 0))                          /* (saved here with its lamp in: mgenie.c mg_field) */
        return;
    if (w && !(w->flags & W_WANT))
        r = mt_wtype_read(byte, w->rec, w->len, (w->flags & W_V2) ? 2u : 1u, &owner, &machine);
    if (r != MT_WIDE) {
        put(s, 0, "MACHINE ?", LM_TEXT - 1);
        return;
    }
    at = put(s, 0, owner >= MT_OWNER_LAMP ? "LAMP " : "FIRMWARE ", LM_TEXT - 1);
    at = put(s, put_num(s, at, (int)owner, LM_TEXT - 1), ":", LM_TEXT - 1);
    put_num(s, at, (int)machine, LM_TEXT - 1);
}

static void insert_line(int t0, int type, char *s)
{
    for (int t = t0; t < 16; t++)
        for (u32 j = 0; j < 5u; j++)
            if (slot_type(t, j) == type && insert_name(s, sound_of(t), j, type))
                return;
    fallback(s, "INSERT ?", type);
}

static void scan(void)
{
    char s[LM_TEXT];
    u32 seen_m[2] = {0, 0}, seen_i = 0;
    n_lines = more = 0;
    for (int t = 0; t < 16; t++) {
        int type = track_type(t);
        u32 wide = wish_wide(sound_of(t));
        if (wide) {                                         /* (the same one twice: once, add_line) */
            wide_line(sound_of(t), wide, s);
            add_line(s);
        } else if (type >= 0 && type < 64 && mg_dead(type) && !(seen_m[type >> 5] >> (type & 31) & 1u)) {
            seen_m[type >> 5] |= 1u << (type & 31);
            machine_line(t, type, s);
            add_line(s);
        }
        for (u32 j = 0; j < 5u; j++) {
            int y = slot_type(t, j);
            if (y > 0 && y < 32 && missing_insert(y) && !(seen_i >> y & 1u)) {
                seen_i |= 1u << y;
                insert_line(t, y, s);
                add_line(s);
            }
        }
    }
}

/* -- WT_INSG, written by table.c wish_save beside WT_GENIE --------------------------------------------------------- */
/* LIVE (a kit track's live sound): its track's genie inserts and swaps whose lamp is in, as WT_INSG -> its bytes, 0 none
 * (not a kit track, or no genie with its lamp in) */
u32 lm_field(u32 live, u8 *v)
{
    u32 k0 = KIT + 52u;
    if (live < k0 || (live - k0) % 1163u || (live - k0) / 1163u >= 16u)
        return 0;
    int t = (int)((live - k0) / 1163u);
    u32 n = 0;
    for (u32 j = 0; j < 5u; j++) {
        int y = j < 2u ? ins_sel[t][j] : fxs_get(t, (int)j - 2);
        const u8 *d = y && ins_genie(y) ? ins_gdesc(y) : 0;
        int l = d ? ml_lamp(&msel_iset, y) : -1;
        if (!d)
            continue;
        u8 *e = v + 2 + n * IG_E;
        e[0] = (u8)j;
        e[1] = (u8)y;
        const char *ln = l >= 0 ? msel_iset.name[l] : "?";
        u32 k = 0;
        for (; k < 7u && ln[k] >= ' ' && ln[k] <= '~'; k++)
            e[2 + k] = (u8)ln[k];
        for (; k < 8u; k++)
            e[2 + k] = 0;
        for (k = 0; k < 4u && d[8 + k] >= ' ' && d[8 + k] <= '~'; k++)
            e[10 + k] = d[8 + k];
        for (; k < 5u; k++)
            e[10 + k] = 0;
        n++;
    }
    if (!n)
        return 0;
    v[0] = IG_V;
    v[1] = (u8)n;
    return 2u + n * IG_E;
}

/* -- the previous project's name ------------------------------------------------------------------------------------ */
static int back_there(void) { return back_slot >= 0 && back_slot <= 127; }   /* NO loads the project before again */

static void back_text(void)
{
    int at;
    if (!back_there()) {
        put(lm_back, 0, "NO: CLOSE (UNSAVED BEFORE)", (int)sizeof lm_back - 1);
        return;
    }
    at = put(lm_back, 0, "NO: LOAD ", (int)sizeof lm_back - 1);
    int named = 0;
    if (BLK_READY && BLK_READ(SLOT_SECTOR(back_slot), 512u, hdr) == 0
        && ((u32)hdr[0] << 24 | (u32)hdr[1] << 16 | (u32)hdr[2] << 8 | hdr[3]) == SLOT_MAGIC && hdr[8]) {
        char nm[17];
        int k = 0;
        for (; k < 16 && hdr[8 + k] >= ' ' && hdr[8 + k] <= '~'; k++)
            nm[k] = (char)hdr[8 + k];
        while (k && nm[k - 1] == ' ')
            k--;
        nm[k] = 0;
        if (k) {
            at = put(lm_back, at, nm, (int)sizeof lm_back - 1);
            named = 1;
        }
    }
    if (!named)
        at = put_num(lm_back, put(lm_back, at, "PROJECT ", (int)sizeof lm_back - 1), back_slot + 1,
                     (int)sizeof lm_back - 1);
    put(lm_back, at, " AGAIN", (int)sizeof lm_back - 1);
}

/* -- NO: the previous project again, as stock's PROJECT > LOAD does it ------------------------------------------------
 * Stock's LOAD (the confirm lambda 0x4009EC2A, 1.12) posts the job "Project Load" (0x400F25F8(queue 0x4018D3CA(), name,
 * &job, &done)); the job (0x4009C3F0) checks the slot is on the drive (0x4012D802(0x4018E0A8(), slot)), readies the
 * engine (0x40133DE6(0x4019EBB6())), loads it (0x40042E6E(project 0x4018AC5A(), slot, &progress)), posts the UI's
 * refresh (0x4002E014(0x4018CBBC(), &fn): its invoker 0x4009BCF2 calls 0x4002C854(UI) and never reads its functor), then
 * 0x40027C60(-1, 0x40). Ours is that job, its functor the slot kept in place (safemode/question.c's manager), no
 * progress callback (empty: stock's own reads test it), no "Wait" view and a done function that does nothing. */
#define JOB_QUEUE ((u32 (*)(void))0x4018D3CAu)       /* (stock returns pointers in d0: u32, never void *) */
#define JOB_POST ((void (*)(u32, const char *, u32 *, u32 *))0x400F25F8u)
#define JOB_NAME ((const char *)0x402197DDu)                /* stock's "Project Load" */
#define ENGINE ((u32 (*)(void))0x4019EBB6u)
#define ENGINE_READY ((void (*)(u32))0x40133DE6u)
#define DRIVE ((u32 (*)(void))0x4018E0A8u)
#define SLOT_ON_DRIVE ((int (*)(u32, int))0x4012D802u)
#define PROJECT ((u32 (*)(void))0x4018AC5Au)
#define PJ_LOAD ((int (*)(u32, int, u32 *))0x40042E6Eu)
#define UI_QUEUE ((u32 (*)(void))0x4018CBBCu)
#define UI_POST ((void (*)(u32, u32 *))0x4002E014u)
#define UI_REFRESH 0x4009BCF2u                              /* stock's invoker: 0x4002C854(UI) */
#define TRACKS_DIRTY ((void (*)(int, int))0x40027C60u)
#define FN_FREE ((void (*)(u32 *))0x40188366u)              /* ~std::function */

volatile u32 lm_reloads D_ = 0, lm_reload_ran D_ = 0;      /* posted, run (the checks) */
volatile int lm_reload_rc D_ = -1;                          /* the last run's: 1 loaded, 0 not, 2 not on the drive */

static int manage(u32 *dest, const u32 *src, int op)        /* a functor of 8 bytes kept in place */
{
    if (op == 0)                                             /* __get_type_info: none */
        dest[0] = 0;
    else if (op == 1)                                        /* __get_functor_ptr */
        dest[0] = (u32)src;
    else if (op == 2) {                                      /* __clone_functor */
        dest[0] = src[0];
        dest[1] = src[1];
    }
    return 0;                                                /* (3, __destroy_functor: nothing to free) */
}

static void fn_set(volatile u32 *f, u32 functor, u32 mgr, u32 inv)   /* (no initialiser: no memset to link) */
{
    f[0] = functor;
    f[1] = 0;
    f[2] = mgr;
    f[3] = inv;
}

static void done(void *functor, u32 rc) { (void)functor; (void)rc; }

static int job(const u32 *functor)                          /* the job queue's task: -> 0 loaded (as stock's) */
{
    int slot = (int)functor[0], ok;
    lm_reload_ran++;
    if (!(SLOT_ON_DRIVE(DRIVE(), slot) & 0xFF)) {          /* (stock: then a NEW project in it; ours: nothing) */
        lm_reload_rc = 2;
        return 1;
    }
    ENGINE_READY(ENGINE());
    u32 none[4], ui[4];
    fn_set(none, 0u, 0u, 0u);
    ok = PJ_LOAD(PROJECT(), slot, none) & 0xFF;
    fn_set(ui, 0u, (u32)manage, UI_REFRESH);
    UI_POST(UI_QUEUE(), ui);
    FN_FREE(ui);
    TRACKS_DIRTY(-1, 0x40);
    lm_reload_rc = ok ? 1 : 0;
    return !ok;
}

static int reload_at D_ = -1;                               /* NO's slot, waiting for the next poll */

static void reload(int slot)
{
    u32 fn[4], fin[4];
    fn_set(fn, (u32)slot, (u32)manage, (u32)job);
    fn_set(fin, 0u, (u32)manage, (u32)done);
    lm_reloads++;
    lm_reload_rc = -1;
    JOB_POST(JOB_QUEUE(), JOB_NAME, fn, fin);
    FN_FREE(fin);
    FN_FREE(fn);
}

/* -- the poll ------------------------------------------------------------------------------------------------------- */
static int records_read(void)                                /* every track's record read (or found missing) */
{
    for (int t = 0; t < 16; t++) {
        const struct wish *w = wish_find(sound_of(t));
        if (w && (w->flags & W_WANT) && !(w->flags & W_MISSING))
            return 0;
    }
    return 1;
}

static void tell(u32 box, u32 no, u32 missing)
{
    lm_told = (seen_recalls & 0xFFFFu) << 16 | box << 12 | no << 8 | (missing < 255u ? missing : 255u);
}

/* a LOAD or a recall succeeded: whose box comes next, and what the host hears of the last recall's. Both since the last
 * pass: a recall leaves the project in no slot, a LOAD in one */
static void follow(u32 loads, u32 recalls)
{
    int came = recalls != seen_recalls, is = came && (loads == seen_loads || ACTIVE_PROJECT < 0);

    if (came || (recalled && st != ST_IDLE)) {
        seen_recalls = recalls;
        tell(is ? LB_SOON : LB_CLOSED, LN_STAYS, 0);
    }
    seen_loads = loads;
    recalled = is;
}

static void reload_over(void)                               /* NO's LOAD has run: what came of it */
{
    int rc = lm_reload_rc;

    if (reload_at < 0 && rc >= 0 && (lm_told >> 8 & 0xFFu) == (LB_NO << 4 | LN_LOADS))
        tell(LB_NO, rc == 1 ? LN_LOADED : rc == 2 ? LN_STAYS : LN_FAILED, lm_told & 0xFFu);
}

static void close_box(void *screen)
{
    st = ST_IDLE;
    if (drawn) {
        drawn = 0;
        SET_DIRTY(screen);
    }
}

int lm_visible(void) { return st == ST_UP && drawn; }

/* page.c wr_poll, once a pass; DIALOG a stock dialog up */
NOJT void lm_poll(void *screen, int dialog)
{
    u32 loads = smp_pj_loads, recalls = trc_loads, busy = smp_pj_begins != smp_pj_ends || trc_busy();
    if (reload_at >= 0) {
        int slot = reload_at;
        reload_at = -1;
        reload(slot);
    }
    reload_over();
    if (loads != seen_loads || recalls != seen_recalls) {   /* the project before it is the last seen */
        follow(loads, recalls);
        back_slot = quiet_slot;
        st = ST_WAIT;
        since = FRAMES;
        if (drawn) {
            drawn = 0;
            SET_DIRTY(screen);
        }
        return;
    }
    if (!busy && st != ST_WAIT)
        quiet_slot = ACTIVE_PROJECT;
    if (st == ST_WAIT) {
        if (busy) {
            since = FRAMES;
            return;
        }
        u32 age = FRAMES - since;
        if (dialog || age < SETTLE || (age < WAIT_MAX && (lc_msg_visible() || !records_read())))
            return;
        quiet_slot = ACTIVE_PROJECT;
        scan();
        if (!n_lines) {
            st = ST_IDLE;
            if (recalled)
                tell(LB_NONE, LN_STAYS, 0);
            return;
        }
        back_text();
        top = 0;
        st = ST_UP;
        lm_shown++;
        lm_n = (u32)(n_lines + more);
        if (recalled)
            tell(LB_WAITS, back_there() ? LN_LOADS : LN_STAYS, lm_n);
    }
    if (st == ST_UP && drawn != !dialog) {                  /* under a stock dialog: hidden, back after it */
        drawn = !dialog;
        SET_DIRTY(screen);
    }
}

/* rec.c smp_ui_pop, every item: -> 1 the box takes it (dropped) */
int lm_key(const u8 *it, void *screen)
{
    if (it[0] > 1u)
        return 0;
    u32 code = it[7], fl = it[11];
    int down = (fl & F_PRESS) && !(fl & F_RELEASE), fresh = down && !(fl & F_REPEAT);
    if (it[0] == 0 && code < 32u && (eat >> code & 1u) && !fresh) {   /* a taken key's repeat or release */
        if (!down)
            eat &= ~(1u << code);
        return 1;
    }
    if (!lm_visible())
        return 0;
    if (it[0] == 1)
        return 1;                                           /* the knobs do nothing while it is up */
    if (!down)
        return 0;                                           /* (a key that went down before it opened) */
    if (code < 32u)
        eat |= 1u << code;
    int last = n_lines + (more ? 1 : 0) - LM_ROWS;
    if (code == K_UP && top > 0)
        top--;
    else if (code == K_DOWN && top < last)
        top++;
    else if (code == K_YES && fresh) {
        lm_yes++;
        if (recalled)
            tell(LB_YES, LN_STAYS, lm_n);
        close_box(screen);
        return 1;
    } else if (code == K_NO && fresh) {
        lm_no++;
        if (recalled)
            tell(LB_NO, back_there() ? LN_LOADS : LN_STAYS, lm_n);
        close_box(screen);
        if (back_there())
            reload_at = back_slot;                          /* posted by lm_poll (never inside the item pop) */
        return 1;
    } else
        return 1;
    SET_DIRTY(screen);
    return 1;
}

/* -- the drawing ---------------------------------------------------------------------------------------------------- */
static void row_text(void *canvas, int r, const char *s)
{
    char cut[LM_TEXT + 12];
    int w = 0, k = 0;
    for (; s[k] && k < (int)sizeof cut - 1; k++) {
        int a = lc_char_adv((u8)s[k]);
        if (w + a > BOX_X1 - BOX_X0 - 4)
            break;
        w += a;
        cut[k] = s[k];
    }
    cut[k] = 0;
    TEXT(canvas, FONT, BOX_X0 + 3, ROW_Y(r), 0, "%s", cut);
}

/* page.c wr_screen, last: the box over the finished frame */
void lm_draw(void *canvas)
{
    if (!lm_visible())
        return;
    char title[LM_TEXT];
    int total = n_lines + (more ? 1 : 0);
    cv_fill(canvas, BOX_X0, BOX_Y0, BOX_X1, BOX_Y1, 0);
    cv_fill(canvas, BOX_X0, BOX_Y0, BOX_X1, BOX_Y0, 1);     /* the frame */
    cv_fill(canvas, BOX_X0, BOX_Y1, BOX_X1, BOX_Y1, 1);
    cv_fill(canvas, BOX_X0, BOX_Y0, BOX_X0, BOX_Y1, 1);
    cv_fill(canvas, BOX_X1, BOX_Y0, BOX_X1, BOX_Y1, 1);
    int at = put(title, 0, "LAMPS MISSING ", LM_TEXT - 1);
    if (total > LM_ROWS) {
        at = put_num(title, at, top + 1, LM_TEXT - 1);
        at = put(title, at, "/", LM_TEXT - 1);
    }
    put_num(title, at, n_lines + more, LM_TEXT - 1);
    row_text(canvas, 0, title);
    cv_fill(canvas, BOX_X0, ROW_Y(0) - 2, BOX_X1, ROW_Y(0) - 2, 1);
    for (int r = 0; r < LM_ROWS && top + r < total; r++) {
        char m[LM_TEXT];
        if (top + r < n_lines)
            row_text(canvas, 1 + r, lm_lines[top + r]);
        else {
            put(m, put_num(m, put(m, 0, "+", LM_TEXT - 1), more, LM_TEXT - 1), " MORE", LM_TEXT - 1);
            row_text(canvas, 1 + r, m);
        }
    }
    cv_fill(canvas, BOX_X0, ROW_Y(3) - 2, BOX_X1, ROW_Y(3) - 2, 1);
    row_text(canvas, 4, "YES: LOAD ANYWAY");
    row_text(canvas, 5, lm_back);
}
