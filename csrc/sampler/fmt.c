/* The sample machines' controls as the DT2 handles them (v0.15, docs/design/sampling/sampler.md):
 *
 *   smp_quant   one detent a choice. A control with a few choices (PLAY, MODE, BARS,
 *               SEG, GRID, SLCE, the recorder's SRC) sits on a record of 0..127 or so;
 *               the stock setter (0x40037b74) now asks smp_quant before it writes the
 *               value, and a small turn moves to the next choice instead of the next
 *               value. Only for a sound whose machine is one of ours, only these slots.
 *   smp_formats the value the header shows when a control moves: the choice's name
 *               (FWD, 1/4, 1/16, a sample's name, IN, TRK3, MONO L, ON ...) instead of
 *               WaveTone's (Prim., Harm., a number). The records' formatters are swapped
 *               while a sample machine's track is the active one, as wr_names swaps their
 *               names, and put back otherwise.
 */
#include "wr_gen.h"
#include "../knobs/knob.h"
#include "slice_select.h"
#include "algo.h"
#include "slice_octave.h"
#include "bars.h"
#include "detents.h"

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#define SEG_DETENTS 3                           /* v0.25: WERP's SEG, detents a choice */
#define CHOICE_DETENTS 4                        /* v0.26: PLAY, MODE, BARS, GRID */
#define PLAY_DETENTS 2                          /* v0.53 (owner: PLAY's four took too much turning, above all
                                                 * locking a trig): FWD .. RLOOP in 6 detents, not 12 */
#define SOUND_TYPE 0xDE                         /* the sound's machine type byte */
#define SOUND_VALUES 0x14                       /* its values, a 16-bit word a slot */
#define MNM_TUNE_J 7                            /* TUNE: knob H on the Monomachine's own machines (PLAITS' and SOPHIE's
                                                 * on G since 2026-11-11; only read under MNM_TUNE_MONO, off) */
#define MNM_TUNE_REC 240u                       /* its record (perc_param_ids[7]) */
/* Ours (the User, 2026-11-10: TUNE "as in b6"): v0.47's TUNE (the signed header, FUNC + turn by
 * semitones) is for the Monomachine's own machines, whose TUNE spans +-2 semitones (32 knob steps
 * each). None of them ships here (SID, the DPRO machines and VO-6 were removed 2026-11-08), and
 * SOPHIE, PLAITS and TB303 name their knob H TUNE too but span +-24 semitones (about 2.7 knob steps
 * each): v0.47's header would read knob units and FUNC + turn would jump an octave. So it is off. */
#define MNM_TUNE_MONO 0
#define RECORD_FMT(id) (*(void **)(REC_BASE + 60u * (id) + 0x34u))
#define RECORD_LO(id) (((const int *)(REC_BASE + 60u * (id)))[2] >> 8)

extern int smp_count(void);
extern const char *smp_name(int k);

static int zone_of(const struct smp_q *q, int c)
{
    int z = 0;
    while (z < q->n - 1 && c >= q->th[z])
        z++;
    return z;
}

/* v0.27: the Monomachine machines' choices (waves, switches, consonants, PCH's steps) as the
 * sample machines' (owner: "remember the detents ... on the ones with choices"): a short list
 * (8 or fewer) four detents a choice, a long one (the 32/64 waves, the 21 consonants, PCH's 33
 * steps) one detent a choice; a knob as it is. The choice is the page's (page.c mnm_text):
 * knob = the value over its record's span x 127, rounded; choice = knob x n / 128, or PCH's
 * table. A choice is written as the middle of its knob range. */
static int mnm_kn(int j, int v)
{
    int top = mnm_top[j];
    v -= mnm_lo[j];
    v = v < 0 ? 0 : v > top ? top : v;
    return (v * 254 + top) / (2 * top);
}

static int mnm_ch(int n, int k)
{
    return mnm_choice(n, k);                    /* v0.60: wr_gen.h's (PCH, FM+'s listed) */
}

static int mnm_rep(int j, int n, int c)        /* the value (coarse) in the middle of choice C */
{
    int a = -1, b = -1;
    for (int k = 0; k < 128; k++)
        if (mnm_ch(n, k) == c) {
            if (a < 0)
                a = k;
            b = k;
        }
    if (a < 0)
        a = b = 0;
    int k = (a + b) / 2, top = mnm_top[j];
    return mnm_lo[j] + (k * 2 * top + 127) / 254;
}

/* v0.47: the Monomachine's TUNE (owner: FUNC + turn did not snap; the header said 0%..100%).
 * TUNE is the Monomachine's knob 0..127, 64 in tune, 32 a semitone (dnfw.mnm.machines: F =
 * note x 2048 / 12 + TUNE x 683 / 128): -2..+2 semitones. Its record spans 0..100, and the
 * knob is that x 127 / 100, rounded (page.c mnm_knob, the DSP's), so not every knob is there:
 * a value is written as the record value whose knob is nearest (perc.live.knob_word). FUNC +
 * turn moves to the next semitone the knob's way: 0, 32, 64, 96, 127. */
static int mnm_val_for(int j, int k, int t, int dir)
{
    /* the record's coarse value whose knob is past K the knob's way and nearest T (a tie: the
     * one further that way), so a click always moves */
    int top = mnm_top[j], best = -1, bd = 1000;
    for (int v = 0; v <= top; v++) {
        int kv = (v * 254 + top) / (2 * top);
        if (dir > 0 ? kv <= k : kv >= k)
            continue;
        int d = kv - t;
        if (d < 0) d = -d;
        if (d < bd || (d == bd && dir > 0)) { bd = d; best = v; }
    }
    return best < 0 ? -1 : mnm_lo[j] + best;
}

static int mnm_tune_step(int old, int dir)
{
    int k = mnm_kn(MNM_TUNE_J, old >> 8), t;
    if (dir > 0)
        t = k >= 127 ? 127 : (k / 32 + 1) * 32;
    else
        t = k <= 0 ? 0 : ((k - 1) / 32) * 32;
    if (t > 127) t = 127;
    int v = mnm_val_for(MNM_TUNE_J, k, t, dir);
    return v < 0 ? old : v << 8;                /* at the end already: as it is */
}

/* v0.66 (owner, 2026-11-20: "i would like it to jump when func is held"): FUNC + turn on FM+
 * DYN's continuous frequencies jumps to the next whole ratio the knob's way, as TUNE jumps a
 * semitone; a plain turn stays continuous (the Monomachine's: "set continuously"). The ratio
 * is the page's (mnm_cont_text): 1FRQ (LIN2) 2 k / 128, 2FRQ (SQR4) 4 (k / 128)^2, so the
 * whole ratios sit at knob 0, 64, 127 (LIN2) and 0, 64, 91, 111, 127 (SQR4: 2.02 and 3.00,
 * the nearest the knob's 128 steps reach). */
static const unsigned char frq_lin2[] = {0, 64, 127};
static const unsigned char frq_sqr4[] = {0, 64, 91, 111, 127};
int mnm_frq_target(int n, int k, int dir)       /* the whole ratio's knob past K, or K */
{
    const unsigned char *w = n == MNM_LIN2 ? frq_lin2 : frq_sqr4;
    int c = n == MNM_LIN2 ? (int)sizeof frq_lin2 : (int)sizeof frq_sqr4;
    if (dir > 0) {
        for (int i = 0; i < c; i++)
            if (w[i] > k)
                return w[i];
    } else
        for (int i = c - 1; i >= 0; i--)
            if (w[i] < k)
                return w[i];
    return k;
}

static int mnm_frq_step(int j, int n, int old, int dir)
{
    int k = mnm_kn(j, old >> 8), t = mnm_frq_target(n, k, dir);
    if (t == k)
        return old;                             /* at the end already: as it is */
    int v = mnm_val_for(j, k, t, dir);
    return v < 0 ? old : v << 8;
}

static int fq_click __attribute__((section(".data"))) = 0;      /* v0.32: a FUNC click (+1/-1), else 0 */

static int mnm_quant(int mi, int slot, int old, int value)
{
    int j = 0;
    while (j < MNM_J && mnm_slot[j] != slot)
        j++;
    if (j == MNM_J || !mnm_choices[mi][j] || mnm_cont(mnm_choices[mi][j]))
        return value;                           /* not one of the eight, or a knob (v0.60: DYN's FRQs too) */
    int n = mnm_choices[mi][j], count = mnm_count(n);
    int oc = old >> 8, nc = (value >> 8) & 0xFF, d = nc - oc;
    if (nc == oc)
        return value;
    int c;
    if (d >= -8 && d <= 8) {
        static struct detents m_count __attribute__((section(".data"))) = {0, 0, ~0u};
        int dir = d > 0 ? 1 : -1;               /* v0.32: FUNC: one a click */
        if (!smp_detents(&m_count, dir, (u32)slot, fq_click ? 1 : count <= 8 ? 4 : 1))
            return old;                         /* not yet: the choice stays */
        c = mnm_ch(n, mnm_kn(j, oc)) + dir;
    } else {
        c = mnm_ch(n, mnm_kn(j, nc));          /* a jump: the choice it lands in */
    }
    if (c < 0) c = 0;
    if (c > count - 1) c = count - 1;
    if (MNM_RETIRED(mi, j, c))                  /* 2026-11-09: stepped past (PLAITS' GRAN): on */
        c += d > 0 && d <= 8 ? 1 : -1;          /* up, else to the one before, as it is shown */
    return mnm_rep(j, n, c) << 8;
}

/* v0.32: FUNC + turn on our machines' controls (a tester's list, v0.30; the owner: a
 * control that jumps with FUNC should go on jumping to its next value, one that does not
 * should not move). Stock gives some parameter records a FUNC jump (WaveTone's TUNE by
 * octaves, its waves). Our controls sit on stock records, and on most of the ones that
 * carry a jump the stock jump lands on one fixed value and stays there (TUNE at 50, BR1 SU
 * at 0, PLAY MODE at 0 ...). So, with FUNC held, a fresh knob turn and a track on one of
 * our machines, each control is one of:
 *   KEEP    stock's jump is right for it: the sample machines' TUNE and PERC's first
 *           control (record 238: by octaves), PERC's TYPE;
 *   CHOICE  a control of choices (waves, modes, voice types, SEG, BARS, PCH): the next
 *           choice the way the knob turned, one a click;
 *   NONE    anything else: it does not move, as a stock control with no jump.
 * The knob comes from the UI item (rec.c smp_ui_pop: smp_knob_d, smp_knob_at). */
extern int smp_func_held;
extern int smp_knob_d;
extern u32 smp_knob_at;
#define KNOB_FRESH 150u                         /* 100 ms: the turn this write comes from */
enum { F_OFF, F_KEEP, F_CHOICE, F_NONE, F_TUNE, F_FRQ };
#define OWN_REC_FIRST 238u                      /* our records (dnfw.perc / dnfw.sampler machines) */
#define OWN_REC_LAST 260u

extern int smp_click;                           /* rec.c smp_param_put: a list popup's arrow, one click (+1 / -1) */

static int func_kind(u8 *s, int slot, u32 id)
{
    if (!smp_click && (!smp_func_held || !smp_knob_d || *(volatile u32 *)0x4058F8D4u - smp_knob_at > KNOB_FRESH))
        return F_OFF;
    int ty = (signed char)s[SOUND_TYPE];
    /* v0.33: only our machines' own controls, records 238..260 (PERC's, the Monomachine's
     * and the sample machines' pages); LFO, filter, amp and FX keep stock's FUNC jumps (the
     * owner and a tester: LFO DEPTH and SPEED snapped to nothing on our tracks in v0.32) */
    if (id < OWN_REC_FIRST || id > OWN_REC_LAST)
        return F_OFF;
    if (ty == 5)                                /* PERC */
        return slot == PERC_PTCH_SLOT || slot == PERC_TYPE_SLOT ? F_KEEP : F_NONE;
    int mi = mnm_index(ty - 4);
    if (mi >= 0) {
        mi = mnm_live(mi, *(volatile u16 *)(s + SOUND_VALUES + 2 * mnm_slot[mnm_sel_j(mi)]));   /* 2026-11-11: MONOMACHINE's
                                                                * engine's controls; 2026-11-20: a host's place (DRUM's type) */
        for (int j = 0; j < MNM_J; j++)
            if (mnm_slot[j] == slot) {
                if (MNM_TUNE_MONO && j == MNM_TUNE_J && mnm_labels[mi][j][0] == 'T' && mnm_labels[mi][j][1] == 'U')
                    return F_TUNE;              /* v0.47: by semitones (the owner) */
                if (mnm_choices[mi][j] && mnm_cont(mnm_choices[mi][j]))
                    return F_FRQ;               /* v0.66: FM+ DYN's 1FRQ / 2FRQ by whole ratios */
                return mnm_choices[mi][j] ? F_CHOICE : F_NONE;
            }
        return F_NONE;
    }
    int type = SMP_IDX(ty - 4);                 /* v0.44: the sample row (BOUNCE's is 6, type 17) */
    if (type < 0)
        return F_OFF;                           /* a stock machine: stock's */
    if (slot == SMP_TUNE_SLOT)
        return F_KEEP;
    for (int k = 0; k < SMP_NQ; k++)
        if (smp_q[k].slot == slot && (smp_q[k].types & (1 << type)))
            return F_CHOICE;
    for (int k = 0; k < SMP_NQS; k++)
        if (smp_qs[k].slot == slot && (smp_qs[k].types & (1 << type)))
            return F_CHOICE;
    return F_NONE;
}

/* from the setter's write (hooks.S, smp_quant_hook): S = the sound, SLOT, VALUE the
 * value about to be written (coarse << 8 | fine), ID its record -> the value to write */
int smp_samp_direct __attribute__((section(".data"))) = 0;   /* v0.55: smp_set_samp's own write */

int smp_detents(struct detents *c, int delta, unsigned int key, int need)      /* detents.h */
{
    u32 now = *(volatile u32 *)0x4058F8D4u;
    if (now - c->at > 3000u || c->key != key || (c->acc > 0 && delta < 0) || (c->acc < 0 && delta > 0))
        c->acc = 0;                             /* 2 s, another control, or a turn back */
    c->at = now;
    c->key = key;
    c->acc += delta;
    int n = c->acc / need;                      /* (toward 0: the remainder kept) */
    c->acc -= n * need;
    return n;
}
static struct detents q_count __attribute__((section(".data"))) = {0, 0, ~0u};       /* the choice controls', by slot */

/* a turn of SLOT toward DIR, NEED detents a choice -> the choices to move. A knob's turn counts once however many words it writes
 * (several trigs held: each lock its own choice on); a click (NEED 1) and a write that is no knob's count each */
extern u32 smp_knob_n;                          /* rec.c smp_ui_pop: the knob turns, counted */
static u16 turn_n __attribute__((section(".data"))) = 0;
static short turn_move __attribute__((section(".data"))) = 0;
static __attribute__((noinline)) int turn_detents(int slot, int dir, int need)
{
    u16 turn = (u16)smp_knob_n;
    if (turn_n != turn || need == 1 || !kn_driving()) {
        turn_n = turn;
        turn_move = (short)smp_detents(&q_count, dir, (u32)slot, need);
    }
    return turn_move;
}

/* 2026-12-25, SLICE's and GRID's OCT: the note that plays the first slice (slice_octave.h) */
__attribute__((noinline)) int smp_oct_of(unsigned int word)     /* (once in the code: its room is short) */
{
    return smp_oct_base(word);
}

/* a write of OCT (on STRETCH: ALGO, algo.h) over OLD on sound S, its own (smp_quant) or a p-lock's (../knobs/notch.c lock_set: stock writes a lock
 * without smp_quant, and a word without the mark would be no octave): -> the word to write, -1 when S is no SLICE,
 * GRID or STRETCH. A knob's: CHOICE_DETENTS detents an octave or an algorithm, FUNC + turn one a click. Any other write (a load, MACHINE SEL's
 * reset) goes as it comes */
static int smp_oct_write(const u8 *s, int old, int value)
{
    int ty = (signed char)s[SOUND_TYPE];
    if (ty != SMP_GRID_KIND + 4 && ty != SMP_SLICE_KIND + 4 && ty != SMP_STRETCH_KIND + 4)
        return -1;
    if (!kn_driving() || !smp_knob_d)
        return value;
    int move = turn_detents(SMP_OCT_SLOT, smp_knob_d > 0 ? 1 : -1, kn_funcing() ? 1 : CHOICE_DETENTS);
    if (!move)
        return old;
    if (ty == SMP_STRETCH_KIND + 4)
        return smp_algo_step((unsigned int)old, move);
    return (int)smp_oct_step(smp_oct_of((unsigned int)old), move);      /* (a detent a turn: +-1) */
}

/* record ID written over OLD on sound S, the sound's own (smp_quant) or a knob's p-lock's (../knobs/notch.c lock_set; OLD the sound's
 * where the step has none): -> the word to write, -1 for another record. OCT, and STRETCH's and REPITCH's BARS, whose 16 and 32 are
 * marked words no plain turn would write */
static int quant_core(u8 *s, int slot, int value, u32 id, int old);
int smp_lock_write(u8 *s, u32 id, int old, int value)
{
    if (id == SMP_OCT_ID)
        return smp_oct_write(s, old, value);
    return id == SMP_BARS_ID && SMP_BARS_LONGER(s[SOUND_TYPE]) ? quant_core(s, SMP_BARS_SLOT, value, id, old) : -1;
}

/* (2026-11-19, the User: virtual notches, csrc/knobs) a knob-driven write of a bipolar value that crosses its 0 lands
 * on it (and is held there a little): stock's records by kn_centre; on our machines, whose records 238..260 mean
 * their own controls, the sample machines' TUNE alone (its record's centre) */
int smp_quant(u8 *s, int slot, int value, u32 id)
{
    int old = *(volatile u16 *)(s + SOUND_VALUES + 2 * slot);
    /* (2026-12-14) a track on a type with no machine in this build (a reserved type, a machine genie without its lamp:
     * csrc/msel/mgenie.c mg_dead): its values are that machine's, kept as they came. The knobs write nothing there (its
     * page is drawn empty); any other write (a load, a CC, MACHINE SEL's reset) as before */
    extern int mg_dead(int t);
    if (kn_driving() && mg_dead((signed char)s[SOUND_TYPE]))
        return old;
    extern int rift_quant(const u8 *s, int old, int value, u32 id);     /* (2026-12-19) RIFT's machines: csrc/rift/page.c */
    int rq = smp_lock_write(s, id, old, value);
    if (rq < 0)
        rq = rift_quant(s, old, value, id);
    if (rq >= 0)
        return rq & 0xFFFF;
    int v = quant_core(s, slot, value, id, old);
    if (!kn_cur)
        return v;
    int ty = (signed char)s[SOUND_TYPE];
    s32 n;
    if (id >= OWN_REC_FIRST && id <= OWN_REC_LAST && (ty == 5 || mnm_index(ty - 4) >= 0 || SMP_IDX(ty - 4) >= 0)) {
        const int *rw = (const int *)(REC_BASE + 60u * id);
        n = SMP_IDX(ty - 4) >= 0 && slot == SMP_TUNE_SLOT ? (rw[2] + rw[3]) / 2 : -1;
    } else
        n = kn_centre(id);
    return (int)kn_value(id, old, v, n) & 0xFFFF;
}

static int quant_core(u8 *s, int slot, int value, u32 id, int old)       /* OLD: the word it is written over */
{
    if (smp_samp_direct && slot == SMP_SAMP_SLOT) {     /* v0.55: smp_set_samp's own write */
        extern u32 smp_samp_turned;
        smp_samp_turned = *(volatile u32 *)0x4058F8D4u;    /* (as below, for every SAMP write) */
        if (smp_samp_direct & 0x10000)                     /* v0.65: a whole word (its bank) */
            return smp_samp_direct & 0xFFFF;
        return smp_samp_direct > 0 ? smp_samp_direct << 8 : value;
    }
    extern int mono_raw;                        /* 2026-11-11: rec.c mono_poll writing a place's start: as it is */
    if (mono_raw)
        return value;
    int fk = func_kind(s, slot, id);
    int old0 = old;
    if (fk == F_NONE) {                         /* (2026-12-10, the User: "as stock") a plain control: FUNC + turn jumps
                                                 * to its default, as stock SYN's plain knobs (knob.h KN_REC_DEF) */
        if (!kn_funcing())
            return value;                       /* (a CC or a load: as it comes, never stepped) */
        const int *rw = (const int *)(REC_BASE + 60u * id);
        int o = old0 >> 8;
        int x = kn_func_rec(KN_REC_DEF, o, o, rw[2] >> 8, rw[3] >> 8, rw[4] >> 8);
        return x == o ? old0 : x << 8;
    }
    if (fk == F_TUNE)
        return mnm_tune_step(old0, smp_knob_d > 0 ? 1 : -1);
    if (fk == F_FRQ) {                          /* v0.66: FM+ DYN's 1FRQ / 2FRQ */
        int mi = mnm_index((signed char)s[SOUND_TYPE] - 4), j = 0;
        while (j < 8 && mnm_slot[j] != slot)
            j++;
        if (mi < 0 || j == 8)
            return old0;
        return mnm_frq_step(j, mnm_choices[mi][j], old0, smp_knob_d > 0 ? 1 : -1);
    }
    if (fk == F_CHOICE) {                       /* one choice a click, the knob's way: a */
        fq_click = smp_click ? smp_click : smp_knob_d > 0 ? 1 : -1;     /* detent's worth past the old value, */
        int oc0 = old0 >> 8;                    /* each table's own step below */
        if ((oc0 == 0 && fq_click < 0) || (oc0 == 255 && fq_click > 0)) {
            fq_click = 0;
            return old0;                        /* at the end already */
        }
        value = (oc0 + fq_click) << 8;
    } else
        fq_click = 0;
    if (id == SMP_BUF_ID && (signed char)s[SOUND_TYPE] == SMP_BOUNCE_KIND + 4) {
        /* v0.54 (owner: BUF's detents are right, but the knob should not be seen moving
         * through them until the next buffer): FLEX's BUF holds one value a buffer, the one
         * rec.c buf_turn writes (lo + ceil(b x span / 8)), and moves a buffer every
         * CHOICE_DETENTS detents; in between the value, and the knob drawn from it, stay */
        extern unsigned int rt_buf_value(unsigned int v);
        int oc = old >> 8, nc = (value >> 8) & 0xFF, d = nc - oc;
        const int *rw = (const int *)(REC_BASE + 60u * SMP_BUF_ID);
        int lo = rw[2] >> 8, span = (rw[3] >> 8) - lo + 1;
        if (span < 8)
            span = 8;
        int b = (int)rt_buf_value((unsigned int)oc);
        if (d == 0)
            return old;                         /* a fine move: nothing to show */
        if (d >= -8 && d <= 8) {
            /* (0, not yet: on its own value) */
            b += smp_detents(&q_count, d > 0 ? 1 : -1, (u32)slot, CHOICE_DETENTS);
        } else
            b = (int)rt_buf_value((unsigned int)nc);                /* a jump: where it landed */
        b = b < 0 ? 0 : b > 7 ? 7 : b;
        return (lo + (b * span + 7) / 8) << 8;
    }
    int mi = mnm_index((signed char)s[SOUND_TYPE] - 4);     /* v0.27: is_wr's kind */
    if (mi >= 0) {
        /* 2026-11-11: MONOMACHINE: its engine's controls (ENGN, page 1 H); ENGN turned to another engine: that
         * engine's start (rec.c mono_poll, after this write, outside the setter), as MACHINE SEL sets a machine's.
         * 2026-11-20: every host (dnfw.mnm.machines HOSTS): DRUM's TYPE the same */
        int sj = mnm_slot[mnm_sel_j(mi)], h = mnm_host(mi);
        int w0 = *(volatile u16 *)(s + SOUND_VALUES + 2 * slot);
        int ew = *(volatile u16 *)(s + SOUND_VALUES + 2 * sj);
        int r = mnm_quant(mnm_live(mi, ew), slot, w0, value);
        if (h >= 0 && slot == sj
            && mnm_host_choice(h, (r >> 8) & 0xFF) != mnm_host_choice(h, (w0 >> 8) & 0xFF)) {
            extern void mono_engine_set(u8 *s, int h, int e);
            mono_engine_set(s, h, mnm_host_choice(h, (r >> 8) & 0xFF));
        }
        return r;
    }
    int type = SMP_IDX((signed char)s[SOUND_TYPE] - 4);   /* v0.44: BOUNCE's row too */
    if (type < 0)
        return value;
    if (slot == SMP_SAMP_SLOT) {                /* v0.27: SAMP turned by hand (smp_page.c's list) */
        extern u32 smp_samp_turned;
        smp_samp_turned = *(volatile u32 *)0x4058F8D4u;
    }
    if (slot == SMP_SAMP_SLOT && type < SMP_N0 && smp_knob_d
        && *(volatile u32 *)0x4058F8D4u - smp_knob_at <= KNOB_FRESH) {
        /* v0.55: past SAMP 127 the list goes on to the eight FLEX buffers, turned by the knob's
         * own steps. v0.65 (docs/design/system/banks.md): one run of rows, OFF, A001..A127, B001.., C.., D..,
         * then the FLEX buffers (smp_page.c smp_row_step: banks not in use skipped); the word
         * written carries the row's bank in its low byte */
        extern int smp_word_row(unsigned int w), smp_row_step(int r, int d);
        extern unsigned int smp_row_word(int r);
        return (int)smp_row_word(smp_row_step(smp_word_row((unsigned int)old), smp_knob_d));
    }
    /* (v0.65: any other write -- a MIDI CC, a sound or kit loaded -- is written as it comes: a CC
     * names a slot of bank A, as before; a loaded sound keeps the bank it was saved with) */
    int oc = old >> 8, nc = (value >> 8) & 0xFF, d = nc - oc;
    for (int k = 0; k < SMP_NQ; k++) {
        const struct smp_q *q = &smp_q[k];
        if (q->slot != slot || !(q->types & (1 << type)))
            continue;
        if (nc == oc)
            return value;                       /* a fine move: as it is */
        int zo = zone_of(q, oc), z = zone_of(q, nc), n = q->n;
        /* 2026-12-25: STRETCH's and REPITCH's BARS go on to 16 and 32 (bars.h): a host's marked word goes in as it comes */
        if (slot == SMP_BARS_SLOT && SMP_BARS_LONGER(s[SOUND_TYPE])) {
            if (!kn_driving() && smp_bars_at((unsigned int)value, s[SOUND_TYPE]) > SMP_BARS_8)
                return value;
            zo = smp_bars_at((unsigned int)old, s[SOUND_TYPE]);
            n = SMP_BARS_N;
        }
        if (d >= -8 && d <= 8) {
            /* a few detents a choice: v0.25, WERP's SEG three (owner: one detent each made
             * the middle choice easy to skip, and left the knob most of its turn with
             * nothing to do); v0.26, PLAY, MODE, BARS and GRID four (owner: their choices
             * sat in a sliver of the turn). A pause or a turn back starts the count again */
            int need = fq_click ? 1 : slot == SMP_SEG_SLOT ? SEG_DETENTS
                     : id == SMP_PLAY_REC ? PLAY_DETENTS : CHOICE_DETENTS;
            if (!turn_detents(slot, d > 0 ? 1 : -1, need))
                return old;                     /* not yet: the choice stays */
        }
        if ((d >= -8 && d <= 8) || (d > 0 && n > q->n && zo >= SMP_BARS_8)) {
            z = zo + (d > 0 ? 1 : -1);          /* a detent (or a pushed one): the next choice (past BARS 8 a fast one too) */
            if (z < 0) z = 0;
            if (z > n - 1) z = n - 1;
        }
        return z >= q->n ? smp_bars_long(z) : q->rep[z] << 8;
    }
    for (int k = 0; k < SMP_NQS; k++) {
        const struct smp_qs *q = &smp_qs[k];
        if (q->slot != slot || !(q->types & (1 << type)))
            continue;
        if (nc == oc)
            return value;
        if (id == SMP_SLICE_ID) {               /* v1.14: SLCE's last choice is 127 (slice 64), not 126 */
            int choice = smp_slice_number(nc);
            if (d >= -8 && d <= 8)
                choice = smp_slice_number(oc) + (d > 0 ? 1 : -1);
            return smp_slice_raw(choice < 0 ? 0 : choice) << 8;
        }
        int c = nc;
        if (d >= -8 && d <= 8)
            c = oc + (d > 0 ? q->step : -q->step);
        c = q->lo + (c - q->lo) / q->step * q->step;
        if (c < q->lo) c = q->lo;
        if (c > q->hi) c = q->hi - (q->hi - q->lo) % q->step;
        return c << 8;
    }
    return value;
}

/* 2026-11-11: the Reverb page's TYPE (record 131) and the Delay page's (122): FX records, written by the
 * kit setter 0x40037d86 (not the sound setter above): its store at 0x40037df6 (hooks.S, fx_type_hook).
 * A knob turn (fresh, as func_kind reads it) moves them in the list's order (STOCK first), not in the
 * stored values' (csrc/fdn8/ui.c rvt_step, csrc/xdly/ui.c dlt_step). BASE the kit's value words, SLOT
 * the record's place in them, VALUE the word stock is writing -> the word to write */
int fx_type_quant(u8 *base, int slot, int value, u32 id)
{
    /* the knob G's turn this write comes from: the last knob item was G's, no key pressed since it (a load, a page
     * change come by keys), within 2 s. (A 100 ms window, as func_kind has, can be missed on the unit when the UI
     * loop runs late: stock's raw order, 0 = FDN8 / XDLY, then showed through at the knob's left end) */
    extern int smp_pop_knob;
    extern u32 smp_knob_seq, smp_key_seq;
    if ((id == 131u || id == 122u) && smp_knob_d && smp_pop_knob == 7 && smp_knob_seq
        && (int)(smp_knob_seq - smp_key_seq) > 0 && *(volatile u32 *)0x4058F8D4u - smp_knob_at < 3000u) {
        extern int rvt_step(int old0, int d);
        extern int dlt_step(int old0, int d);
        int old0 = *(volatile u16 *)(base + 2 * slot);
        return id == 131u ? rvt_step(old0, smp_knob_d) : dlt_step(old0, smp_knob_d);
    }
    return value;
}

/* (2026-11-19, the User: virtual notches, csrc/knobs) the kit setter's write (hooks.S fx_type_hook): the TYPE lists'
 * order above, then the kit's bipolar values (delay WID, SCF, ext-in BAL, LPAN, RPAN): a knob-driven write that
 * crosses the centre lands on it */
int fx_type_knob(u8 *base, int slot, int value, u32 id)
{
    int old = *(volatile u16 *)(base + 2 * slot);
    int v = fx_type_quant(base, slot, value, id);
    return kn_cur ? (int)kn_value(id, old, v, kn_centre(id)) & 0xFFFF : v;
}

/* -- the header's text -------------------------------------------------------------------- */

static void put(char *buf, const char *s, int max)
{
    int k = 0;
    while (k < max && s[k]) {
        buf[k] = s[k];
        k++;
    }
    buf[k] = 0;
}

static void put_num(char *buf, int v)
{
    char t[8];
    int n = 0, neg = v < 0;
    if (neg) v = -v;
    do {
        t[n++] = '0' + v % 10;
        v /= 10;
    } while (v && n < 6);
    int k = 0;
    if (neg) buf[k++] = '-';
    while (n)
        buf[k++] = t[--n];
    buf[k] = 0;
}

static int coarse(int v, u32 id)
{
    return ((v >> 8) & 0xFF) - RECORD_LO(id);
}

static int steps_at(int v, const unsigned char *steps)
{
    int k = 0;
    while (k < 7 && v >= steps[k])
        k++;
    return k;
}

static void f_play(int v, char *buf)             /* PLAY, and WERP's MODE (both records from 0) */
{
    static const char *n[4] = {"REV", "REV LOOP", "FWD LOOP", "FWD"};
    int c = coarse(v, SMP_PLAY_REC) >> 5;
    put(buf, n[c > 3 ? 3 : c], 9);
}

static u8 bars_type __attribute__((section(".data"))) = 0;         /* the active track's machine (smp_formats) */
__attribute__((noinline)) int smp_bars_at(unsigned int word, int ty)
{
    return smp_bars_index(word, ty);
}

static void f_bars(int v, char *buf)
{
    put(buf, smp_bars[smp_bars_at((unsigned int)v, bars_type)], 4);
}

static void f_seg(int v, char *buf)
{
    buf[0] = '1';                               /* v0.18: 1/32, 1/16, 1/8 (the DT2's) */
    buf[1] = '/';
    put_num(buf + 2, 32 >> steps_at(coarse(v, SMP_SEG_REC), smp_seg_steps));
}

static void f_grid(int v, char *buf)
{
    int g = coarse(v, SMP_GRID_REC) / 24;
    put_num(buf, smp_grids[g > 4 ? 4 : g]);
}

static void f_samp(int v, char *buf)
{
    int s = coarse(v, SMP_SAMP_REC);
    if (s <= 0) {
        put(buf, "OFF", 4);
        return;
    }
    int n = smp_count();
    if (n >= 0 && s <= n) {                     /* your samples: their names */
        const char *nm = smp_name(s - 1);
        if (nm[0]) {
            put(buf, nm, 7);
            return;
        }
    }
    put_num(buf, s);                            /* nothing there (v0.20: no test sounds) */
}

static void f_slce(int v, char *buf)            /* GRID's SLCE: NOTE, then 1..64 (v1.14: 127 is 64) */
{
    int s = smp_slice_number(coarse(v, SMP_SLICE_ID));
    if (s <= 0)
        put(buf, "NOTE", 4);
    else
        put_num(buf, s);
}

static void f_slen(int v, char *buf)            /* GRID's LEN: how many slices, 1..64 */
{
    put_num(buf, (coarse(v, SMP_SLEN_ID) >> 1) + 1);
}

static char smp_algos[SMP_ALGO_N][8] __attribute__((section(".data"))) = SMP_ALGO_NAMES;       /* (.rodata has no room) */

static void f_oct(int v, char *buf)             /* OCT: the C of the first slice as the DN2 names it (note / 12): C0..C10. ALGO's name */
{
    if (bars_type == SMP_STRETCH_KIND + 4) {
        put(buf, smp_algos[smp_algo_index((unsigned int)v)], 7);
        return;
    }
    buf[0] = 'C';
    put_num(buf + 1, smp_oct_of((unsigned int)v) / 12);
}

static void f_buf(int v, char *buf)             /* v0.49 FLEX's BUF: 01..08, an eighth of the knob each */
{
    extern unsigned int rt_buf_value(unsigned int v);
    unsigned int b = rt_buf_value((unsigned int)(v >> 8) & 0xFFu) + 1u;
    buf[0] = '0';
    buf[1] = (char)('0' + b);
    buf[2] = 0;
}

/* v0.47: the Monomachine's TUNE as a signed knob, -64..+63 (0 in tune, 32 a semitone),
 * not stock's percentage of the record it sits on */
static void f_mtune(int v, char *buf)
{
    int k = mnm_kn(MNM_TUNE_J, (v >> 8) & 0xFF) - 64;
    if (k > 0) {
        buf[0] = '+';
        put_num(buf + 1, k);
    } else
        put_num(buf, k);
}

/* 2026-11-11 (the User: no bare 0..127): LEV, the gain LEV / SMP_LEV_UNITY (dnfw.sampler.program), as a percent
 * of the sample's own level: 100 % is the sample as recorded, 127 % the top */
static void f_lev(int v, char *buf)
{
    int k = coarse(v, SMP_LEV_REC) * 100 / SMP_LEV_UNITY;
    put_num(buf, k);
    int n = 0;
    while (buf[n])
        n++;
    buf[n++] = '%';
    buf[n] = 0;
}

/* the records whose text is ours on a sample machine's track; 239, SLCE's, LEN's and OCT's
 * records (the first FMT_SLICES) only on GRID's and SLICE's (ONESHOT's STRT, LOOP and CFAD are the same records) */
static const u16 fmt_ids[] = {SMP_SLICE_ID, SMP_SLEN_ID, SMP_OCT_ID, SMP_PLAY_REC, SMP_MODE_REC, SMP_BARS_REC, SMP_SEG_REC,
                              SMP_GRID_REC, SMP_SAMP_REC, SMP_BUF_ID, MNM_TUNE_REC, SMP_LEV_REC};
static void (*const fmt_fns[])(int, char *) = {f_slce, f_slen, f_oct, f_play, f_play, f_bars, f_seg,
                                               f_grid, f_samp, f_buf, f_mtune, f_lev};   /* (v0.22: the recorder's are a screen's now) */
#define FMT_SLICES 3
#define FMT_MTUNE 10                            /* f_mtune's row */
_Static_assert(MNM_TUNE_REC == SMP_BARS_REC, "f_mtune's row leaves its record's text to BARS' row");
#define NFMT (int)(sizeof fmt_ids / sizeof fmt_ids[0])
static void *stock_fmt[NFMT] __attribute__((section(".data")));
static int fmt_saved __attribute__((section(".data"))) = 0;

void smp_fine(int kind);
/* 2026-11-10 (the User: no bare 0..127): the header's value as a Monomachine-style machine's control turns
 * in its unit or choice name (csrc/waverider/md_page.c mu_value), the sixteen controls' records' formatters
 * swapped with the active track's machine as the sample machines' are */
extern const char *mu_value(int mi, int j, int k);
extern int mu_has(int mi, int j);
static int mf_mi __attribute__((section(".data"))) = -1;
__attribute__((used)) static void mf(int j, int v, char *buf)
{
    int k = mnm_kn(j, (v >> 8) & 0xFF);
    const char *t = mf_mi >= 0 ? mu_value(mf_mi, j, k) : 0;
    if (!t) {
        put_num(buf, k);
        return;
    }
    int n = 0;
    while (t[n] && n < 7) {
        buf[n] = t[n];
        n++;
    }
    buf[n] = 0;
}
#ifdef __m68k__
/* (2026-12-25) a formatter is called with the value and the text alone, so each control needs an entry of its own: 4 bytes each, its number
 * in %d0, into one body that calls mf with it (they were 24 functions of 22 to 24 bytes: .text must end below .rodata's window) */
__asm__(".text\n\t.even\n"
        "mf_all:\n\tmove.l 8(%sp),-(%sp)\n\tmove.l 8(%sp),-(%sp)\n\tmove.l %d0,-(%sp)\n\tjsr mf\n\tlea 12(%sp),%sp\n\trts\n");
#define MFN(j) void mf##j(int v, char *b); __asm__("mf" #j ":\n\tmoveq #" #j ",%d0\n\tbra.w mf_all\n");
#else
#define MFN(j) static void mf##j(int v, char *b) { mf(j, v, b); }
#endif
MFN(0) MFN(1) MFN(2) MFN(3) MFN(4) MFN(5) MFN(6) MFN(7) MFN(8) MFN(9) MFN(10) MFN(11) MFN(12) MFN(13) MFN(14) MFN(15)
MFN(16) MFN(17) MFN(18) MFN(19) MFN(20) MFN(21) MFN(22) MFN(23)                 /* 2026-11-11: page 3 */
static void (*const mnm_fmts[MNM_J])(int, char *) = {mf0, mf1, mf2, mf3, mf4, mf5, mf6, mf7, mf8, mf9, mf10,
                                                       mf11, mf12, mf13, mf14, mf15, mf16, mf17, mf18, mf19,
                                                       mf20, mf21, mf22, mf23};
static void *mnm_stock[MNM_J] __attribute__((section(".data")));
static int mnm_saved __attribute__((section(".data"))) = 0;

/* from wr_names, when the active track's machine changes: KIND as is_wr answers it
 * (SMP_KIND0.. for the sample machines) */
void smp_formats(int kind)
{
    if (!fmt_saved) {
        for (int k = 0; k < NFMT; k++)
            stock_fmt[k] = RECORD_FMT(fmt_ids[k]);
        fmt_saved = 1;
    }
    int smp = SMP_IDX(kind) >= 0;   /* (v0.26: 10.. the Monomachine's; v0.44: 13 BOUNCE) */
    bars_type = (u8)(kind + 4);
    for (int k = 0; k < NFMT; k++) {
        void *f = stock_fmt[k];
        if (k == FMT_MTUNE) {                   /* v0.47: on a Monomachine machine's track only. 2026-12-25: BARS' record too
                                                 * (above: its text, or stock's back), which this row put back to stock's: */
            if (MNM_TUNE_MONO && mnm_index(kind) >= 0)      /* the header said "75%" for BARS 8 */
                RECORD_FMT(MNM_TUNE_REC) = (void *)fmt_fns[k];
            continue;
        }
        int grid_only = fmt_ids[k] == SMP_GRID_REC;
        int slices = k < FMT_SLICES;            /* GRID's, SLICE's */
        if (smp && (!grid_only || kind == SMP_GRID_KIND)
            && (!slices || kind == SMP_GRID_KIND || kind == SMP_SLICE_KIND
                || (kind == SMP_STRETCH_KIND && fmt_ids[k] == SMP_OCT_ID))
            && (fmt_ids[k] != SMP_MODE_REC || kind == SMP_WERP_KIND)
            && (fmt_ids[k] != SMP_BUF_ID || kind == SMP_BOUNCE_KIND))     /* v0.46: 244 is stock's elsewhere */
            f = (void *)fmt_fns[k];
        RECORD_FMT(fmt_ids[k]) = f;
    }
    {
        extern int wr_mnm_mi(int kind);             /* page.c: a host's place (MONOMACHINE's engine's, 2026-11-11) */
        int mi = wr_mnm_mi(kind);                   /* the Monomachine-style machines' controls in their units */
        if (!mnm_saved) {
            for (int j = 0; j < MNM_J; j++)
                mnm_stock[j] = RECORD_FMT(mnm_rid[j]);
            mnm_saved = 1;
        }
        mf_mi = mi;
        for (int j = 0; j < MNM_J; j++) {
            int rid = mnm_rid[j], own = 0;
            for (int k = 0; k < NFMT; k++)
                if (fmt_ids[k] == rid)
                    own = 1;                        /* the loop above's (the sample machines', TUNE) */
            if (mi >= 0 && mu_has(mi, j) && !(own && mnm_stock[j] != RECORD_FMT(rid) && 0))
                RECORD_FMT(rid) = (void *)mnm_fmts[j];
            else if (!own)
                RECORD_FMT(rid) = mnm_stock[j];
        }
    }
    smp_fine(kind);                             /* last: STRT/LEN/LOOP (239, 258, 257) are also Monomachine-style
                                                 * records; on a sample machine the fine controls' word wins */
}

/* v0.48 (impbox, the owner: "exact dt2"): STRT, LEN and LOOP as the DT2's own controls.
 * Its 1.17 OS gives them fine-resolution records (range 0x7800 = 120.00, LEN's default
 * 120.00, the fine flag set), so the knob moves in 1/256 and the screen shows 0.00..120.00.
 * The DN2's own fine controls (FREQ, record 36) are the reference: while the active track is
 * ONESHOT (all three), STRETCH, REPITCH or BOUNCE (STRT and LEN), records 239/258/257 get
 * that range, default and flag, FREQ's value type (the 4 words at +4 of its runtime entry,
 * which the knob step 0x4011364e reads: 1/256 a count, push for whole steps) and FREQ's
 * two-decimal formatter (0x400e305a, generic); otherwise the stock words go back, so
 * WaveTone, GRID and SLICE see exactly what they had. To pull this out: drop the call above
 * (the records are never touched) and ctl_pos in dnfw.sampler.program (back to ctl). */
#define POS_RANGE 0x7800
#define FINE_REF 36u                            /* FREQ: stock's fine unipolar control */
#if DN2_STOCK_UNITS
/* with the stock records' units (md_page.c stu_poll) FREQ's own formatter is our Hz text: STRT, LEN and LOOP take
 * stock's own, the units table's for record 36 (stock's two-decimal one), never what record 36 holds now */
extern void *stu_stock_of(int id);
#define FINE_FMT (stu_stock_of(FINE_REF) ? stu_stock_of(FINE_REF) : RECORD_FMT(FINE_REF))
#else
#define FINE_FMT RECORD_FMT(FINE_REF)
#endif
#define REC_W(id) ((int *)(REC_BASE + 60u * (id)))
#define ENTRY_TYPE(id) ((u32 *)(0x4243425Cu + 68u * (id) + 4u))   /* the value type, 4 words */
static const u16 pos_ids[3] = {SMP_STRT_ID, SMP_LEN_ID, SMP_LOOP_ID};
static int pos_rec[3][3] __attribute__((section(".data")));   /* stock range, default, flag */
static u32 pos_type[3][4] __attribute__((section(".data")));
static void *pos_fmt[3] __attribute__((section(".data")));
static int pos_saved __attribute__((section(".data"))) = 0;
int smp_fine_on __attribute__((section(".data"))) = 0;   /* which of the three are fine now (bits) */

int smp_fine_mask(int kind)
{
    if (kind == SMP_KIND0)
        return 7;                               /* ONESHOT: STRT, LEN, LOOP */
    if (kind == SMP_STRETCH_KIND || kind == SMP_REPITCH_KIND || kind == SMP_BOUNCE_KIND)
        return 3;                               /* STRT, LEN */
    return 0;
}

void smp_fine(int kind)
{
    if (!pos_saved) {
        for (int k = 0; k < 3; k++) {
            int *r = REC_W(pos_ids[k]);
            pos_rec[k][0] = r[3];
            pos_rec[k][1] = r[4];
            pos_rec[k][2] = r[5];
            for (int j = 0; j < 4; j++)
                pos_type[k][j] = ENTRY_TYPE(pos_ids[k])[j];
            pos_fmt[k] = RECORD_FMT(pos_ids[k]);
        }
        pos_saved = 1;
    }
    int mask = smp_fine_mask(kind);
    for (int k = 0; k < 3; k++) {
        u32 id = pos_ids[k];
        int *r = REC_W(id);
        if (mask & (1 << k)) {
            r[3] = POS_RANGE;
            r[4] = id == SMP_LEN_ID ? POS_RANGE : 0;
            r[5] = REC_W(FINE_REF)[5];
            for (int j = 0; j < 4; j++)
                ENTRY_TYPE(id)[j] = ENTRY_TYPE(FINE_REF)[j];
            RECORD_FMT(id) = FINE_FMT;
        } else if (smp_fine_on & (1 << k)) {
            r[3] = pos_rec[k][0];
            r[4] = pos_rec[k][1];
            r[5] = pos_rec[k][2];
            for (int j = 0; j < 4; j++)
                ENTRY_TYPE(id)[j] = pos_type[k][j];
            if (RECORD_FMT(id) == FINE_FMT)
                RECORD_FMT(id) = pos_fmt[k];    /* (smp_formats has set GRID's/SLICE's own) */
        }
    }
    smp_fine_on = mask;
}
