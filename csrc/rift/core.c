/* RIFT's machines' pages, the resident part (2.2.0, POOL22: dnfw.waverider.cfparts). The pages themselves (the
 * drawing, RIFT's value texts, the choices' knob steps, the labels) are page.c, the ColdFire module every RIFT lamp
 * carries (one copy in the pool: cfmods.c cf_same). Here what is not RIFT's lamps' alone: the wide machines' value
 * texts (Voyce's, Waverider's: cf_ask), the knobs' steps of a RIFT or wide machine (rec.c, every knob item), and the
 * machine's lookup both halves use. With no RIFT lamp in no RIFT description is either (a refused module refuses its
 * lamp whole): rift_rp_of is -1 for every type, and the module's hooks answer as its code would (0; rift_quant -1).
 * DN2-Rift by De-Pattern, AGPL-3.0 (src/dnfw/rift/LICENSE, NOTICE.md). */
#include "rift.h"

/* -- the machine --------------------------------------------------------------------------------------------------- */

const u8 *rift_rp_desc D_ = 0;                        /* the last rp_of's description */

int rift_rp_of(int t)                                 /* type T's place in the table (its description in rp_desc), or -1 */
{
    for (int g = 0; g < RP_N; g++)
        if (rp_type[g] == t) {
            const u8 *d = mg_desc3(t);
            rp_desc = d;
            return d && d[7] == rp_at[g + 1] - rp_at[g] ? g : -1;
        }
    return -1;
}

int rift_page_of(int t) { return rp_of(t) >= 0; }       /* page.c wr_grid3: type T's pages are drawn here */

/* -- (2.2, Voyce) a wide machine's value texts from its lamp's ColdFire module -------------------------------------------
 * A wide machine (types WIDE_FIRST..) shows its records' stock texts (its labels are its description's: mg_label). A lamp
 * whose kind 3 module takes the hook CF_HOOK_WIDE_TEXT (dnfw.waverider.cflamp HOOK_WIDE_TEXT) may give its own: the hook
 * is asked (word, -1, -1, 0) for the machine's genie word (lamps.c smp_wide_word) and answers 1 to claim it; then, while
 * that machine is on the active track, each of its description's records reads as knob j: (word, j, its word, text
 * buffer) writes at most 7 characters and a NUL and answers 1, or answers 0 and the knob reads as a choice's name or its
 * number (RIFT's rules: knob_text without the table's flags). No module, a refused one, or a machine it does not claim:
 * nothing changes (no taker answers). (2.2.0, POOL22) A shared hook (cfmods.c cf_ask): every lamp's module may take it,
 * each claims its own machines' words (Voyce's, Waverider's); the first that answers wins */
#if defined(CF_HOOK_WIDE_TEXT) && !defined(RP_HOST)
extern int cf_ask(unsigned int id, int a, int b, int c, int d);   /* (2.2.0, POOL22) a shared hook: every lamp its own */
extern u32 smp_wide_word(u32 type);
#define WP_KNOBS 40
static void *wp_kept[WP_KNOBS] D_ = {0};               /* the formatters found when ours went in, by knob */
static unsigned short wp_rid[WP_KNOBS] D_ = {0};
static u8 wp_n D_ = 0;                                  /* knobs swapped (0: none) */

static const u8 *wp_desc(int t)                         /* T's description when its module claims it, else 0 */
{
    if (t < (int)WIDE_FIRST || t >= (int)(WIDE_FIRST + WIDE_N))
        return 0;
    const u8 *d = mg_desc3(t);
    return d && d[7] && d[7] <= WP_KNOBS && cf_ask(CF_HOOK_WIDE_TEXT, (int)smp_wide_word((u32)t), -1, -1, 0) == 1 ? d : 0;
}

static void wp_fmt(int j, int v, char *b)
{
    int t = act_type();
    const u8 *d = wp_desc(t);
    if (!d || j >= d[7]) {
        put_num(b, (v >> 8) & 0xFF);
        return;
    }
    int k = knob_of(top_of(d, j), (v >> 8) & 0xFF), n = cho_of(d, j);
    b[0] = 0;
    if (cf_ask(CF_HOOK_WIDE_TEXT, (int)smp_wide_word((u32)t), j, v & 0xFFFF, (int)(unsigned long)b) == 1) {
        b[7] = 0;                               /* (the hook's text: 7 characters at most, whatever it wrote) */
        return;
    }
    if (n)
        put(b, choice_of(d, j, opt_of(k, n)), 7);
    else
        put_num(b, k);
}
#define WP_EACH(X) X(0) X(1) X(2) X(3) X(4) X(5) X(6) X(7) X(8) X(9) X(10) X(11) X(12) X(13) X(14) X(15) X(16) X(17) \
    X(18) X(19) X(20) X(21) X(22) X(23) X(24) X(25) X(26) X(27) X(28) X(29) X(30) X(31) X(32) X(33) X(34) X(35) X(36) \
    X(37) X(38) X(39)
#define WP_DEF(j) static void wp_f##j(int v, char *b) { wp_fmt(j, v, b); }
#define WP_REF(j) wp_f##j,
WP_EACH(WP_DEF)
static void (*const wp_fns[WP_KNOBS])(int, char *) = {WP_EACH(WP_REF)};

static void wide_formats(int t)                         /* as rift_formats: 0 puts back, a claimed wide type swaps */
{
    for (int j = wp_n - 1; j >= 0; j--)                 /* (back in the reverse order: a record twice gets its first) */
        RECORD_FMT(wp_rid[j]) = wp_kept[j];
    wp_n = 0;
    const u8 *d = wp_desc(t);
    if (!d)
        return;
    for (int j = 0; j < d[7]; j++) {
        wp_rid[j] = (unsigned short)rid_of(d, j);
        wp_kept[j] = RECORD_FMT(wp_rid[j]);
        RECORD_FMT(wp_rid[j]) = (void *)wp_fns[j];
        wp_n = (u8)(j + 1);
    }
}
#else
static void wide_formats(int t) { (void)t; }
#endif

/* page.c wr_names, around fmt.c smp_formats: T 0 before it (what was there goes back), the active track's type
 * after it: a wide machine's texts here, RIFT's own (rift_swap) in the RIFT lamps' module */
extern void rift_swap(int t);
void rift_formats(int t)
{
    wide_formats(0);
    rift_swap(0);
    if (t) {
        wide_formats(t);
        rift_swap(t);
    }
}

/* -- the knobs' steps ---------------------------------------------------------------------------------------------- */

/* 2026-12-19 (the DN2: JUNCTION's WARP turned ten times slower than the knob beside it). Stock turns FM Tone's ratio
 * offsets (208..211) and WAVETONE's OFS1, OFS2 (246, 250) by 1/256 a count: three words of the record's kind say so (+8
 * the pushed turn's multiplier, +12 its grid, +16 the knob step's table). On a RIFT machine these records are plain
 * knobs: they turn as a normal record does, with that record's own three words (257, WAVETONE's noise base).
 * rec.c smp_ui_pop calls this for every knob item, before stock handles it: only a knob's handling reads the words, so
 * they always fit the active track's machine, also when the track or its machine changed and no page was drawn since.
 * What stood there is kept when ours go in, and goes back.
 * (2026-12-20, docs/design/dsp-load/wide-40.md) A wide machine's knobs are plain knobs too: its fine records turn as 257 does
 * while a wide machine with its description is on the active track: 208..211 (FM Tone's ratio offsets, slots 58..61) and FM
 * DRUM's 264 STIM, 270 FOLD, 271 DEC A, 272 END (slots 26, 28, 33, 34; 6 counts moved them 6/256, scripts/emu_wide40.py).
 * No RIFT machine rides 211 or FM DRUM's: on a RIFT machine their words change for nothing read */
#define STEP_LIKE 257u
#define STEP_N 3
static const unsigned short rs_recs[] = {208, 209, 210, 211, 246, 250, 264, 270, 271, 272};
#define RS_RECS (sizeof rs_recs / sizeof rs_recs[0])
static u32 rs_kept[RS_RECS][STEP_N] D_ = {{0}};
static u8 rs_in D_ = 0;

void rift_steps(void)
{
    int t = act_type();
    u8 in = rp_of(t) >= 0 || (t >= (int)WIDE_FIRST && t < (int)(WIDE_FIRST + WIDE_N) && mg_desc3(t));
    if (in == rs_in)
        return;
    const u32 *like = STEP_WORDS(STEP_LIKE);
    for (u32 k = 0; k < RS_RECS; k++) {
        u32 *w = STEP_WORDS(rs_recs[k]);
        for (u32 i = 0; i < STEP_N; i++) {
            if (in)
                rs_kept[k][i] = w[i];
            w[i] = in ? like[i] : rs_kept[k][i];
        }
    }
    rs_in = in;
}

