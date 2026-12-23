/* What the DSP's guard left out, counted since power-on (2026-11-22, the User: "on the cpu/ram/dsp page we should add
 * the number of skipped notes, number of disabled engines/fx/etc."; then: since power-on, one line at the bottom of
 * the system meter, the guard's refusals only; docs/design/ui/meter.md, "What was left out").
 *
 * Fed by link.c with every idle packet (smp_pos_in's caller, the audio interrupt), BEFORE link.c stamps the packet's
 * skips and load, so the stamps here are the previous packet's:
 *   unit 17  the slots whose NEW note's voice the guard refused since the last packet (perc.guard SKIPMASK: set only
 *            while the voice's key is under 100 ms old for PLAITS; every refusal for the other machines). A slot's bit
 *            after SKC_NOTE_GAP periods without one is one note left out; a chord of three is three.
 *   unit 22  the output guard's wipes (a voice gone non-finite), low 16 bits, cumulative
 *   unit 23  the guard's INS_SKIPS: every block an insert is refused or faded and every block an A2 filter voice is left
 *            dry, low 16 bits (2026-12-12: the blocks an insert is held out after a refusal no longer counted here)
 *   unit 42  the guard's voice steals (perc.guard STEALS, 2026-11-22: a voice the guard ended for time, cut short;
 *            until then this unit was INS_TSKIP[0], type OFF, which nothing counts), low 16 bits
 *   units 43..57  INS_TSKIP[1..15]: an insert of type MIN(type, 15) refused (the block it was taken out: one drop;
 *            it stays out until 64 blocks in a row fit), or a bus insert (FDN8, XDLY) faded out under its own type
 *            (refused within its grace: one drop too). 2026-12-12 (fx-ports-plan.md, the packet is full): word 14 is
 *            RECT, word 15 FLNG and FILT together; the blocks held out are the DSP's word 0, not sent (until then
 *            word 14 counted them and word 15 the bus fades)
 * The DSP's counts are 16 bits wide and wrap: INS_SKIPS can wrap in under a second with many instances out, so the
 * totals here are built from each packet's (u16) difference, never from the units themselves. A DSP restart (power-on,
 * the image loaded again) starts its counts from 0 again: while the DSP has not reported for a second, and until the
 * start-up is over (startup.c: what the guard does while every machine is set up is not the instrument in use), a
 * packet only takes the baseline.
 *
 * The A2 filter voices left dry have no count of their own on the DSP: they are INS_SKIPS's blocks that no type
 * counted, in blocks. A run of them is one drop: dry blocks after SKC_NOTE_GAP periods without any.
 *
 * Read by meter.c (the system meter's bottom line) and the telemetry; nothing here is drawn or sent. */

typedef unsigned int u32;
typedef unsigned short u16;

#ifndef SKC_HOST
#define D __attribute__((section(".data")))
#else
#define D
#endif

#define SKC_NOTE_GAP 150u               /* periods (1,500 a second): 100 ms, the guard's NEW_NOTE_BLOCKS */
#define SKC_SILENT   1500u              /* periods: the DSP silent a second, its counts may have started again */

/* the totals since power-on (code data: 0 after every load) */
u32 skc_notes D = 0;                    /* new notes' voices left out (unit 17's edges) */
u32 skc_cuts D = 0;                     /* voices the guard cut short (unit 42) */
u32 skc_wipes D = 0;                    /* voices wiped, non-finite (unit 22) */
u32 skc_type[16] D = {0};               /* [1..15] each insert type's drops (refusals, a bus insert's fades), [14]
                                         * RECT, [15] FLNG and FILT (2026-12-12); [0] unused */
u32 skc_a2 D = 0;                       /* A2 filter voices left dry: runs of dry blocks */
u32 skc_a2_blocks D = 0;                /* ... their blocks */
u32 skc_ins_blocks D = 0;               /* every block left out (unit 23) */
u32 skc_rebase D = 0;                   /* (the checks) packets that only took the baseline */
u32 skc_packets D = 0;                  /* (the checks) packets counted */
/* the last packet's units, and when the A2 voices were last left dry */
static u16 last[64] D = {0};
static u32 a2_at D = 0;                 /* periods | 1 of the last dry block, 0 none */

extern volatile u32 smp_skip_at[16];    /* link.c: when each slot was last refused (periods | 1), the previous packet's */
extern volatile u32 smp_load_seen;      /* link.c: when the DSP's load was last reported (periods | 1), 0 never */
extern u32 mtr_start_done;              /* startup.c: 1 once the start-up is over */

static void baseline(const u16 *v)
{
    last[22] = v[22];
    last[23] = v[23];
    for (int k = 42; k < 58; k++)
        last[k] = v[k];
    skc_rebase++;
}

/* link.c, an idle packet's 64 units V, the period count NOW */
void skc_packet(const u16 *v, u32 now)
{
    if (!mtr_start_done || !smp_load_seen || (int)(now - smp_load_seen) > (int)SKC_SILENT) {
        baseline(v);
        return;
    }
    skc_packets++;
    u32 m = v[17];
    for (int t = 0; m; t++, m >>= 1)
        if ((m & 1u) && (!smp_skip_at[t] || (int)(now - smp_skip_at[t]) >= (int)SKC_NOTE_GAP))
            skc_notes++;
    if (v[22] != last[22]) {
        skc_wipes += (u16)(v[22] - last[22]);
        last[22] = v[22];
    }
    if (v[42] != last[42]) {
        skc_cuts += (u16)(v[42] - last[42]);
        last[42] = v[42];
    }
    if (v[23] == last[23])                      /* every type's count moves with INS_SKIPS: nothing left out */
        return;
    u32 all = (u16)(v[23] - last[23]), typed = 0;
    last[23] = v[23];
    for (int k = 1; k < 16; k++) {
        u32 d = (u16)(v[42 + k] - last[42 + k]);
        last[42 + k] = v[42 + k];
        skc_type[k] += d;
        typed += d;
    }
    skc_ins_blocks += all;
    if (all > typed) {                          /* blocks no type counted: the A2 filter voices left dry */
        if (!a2_at || (int)(now - a2_at) >= (int)SKC_NOTE_GAP)
            skc_a2++;
        skc_a2_blocks += all - typed;
        a2_at = now | 1u;
    }
}

/* the system meter's three figures: notes left out; voices cut short (the guard's, VOICE BUDGET's steals, its
 * further releases and stock's own steals: load.c); effects dropped (every insert type's drops, the bus fades among
 * them, and the A2 voices' runs) */
extern u32 load_over, load_keyups, load_stock_steals;

void skc_figures(u32 *f)
{
    u32 fx = skc_a2;
    for (int k = 1; k < 16; k++)
        fx += skc_type[k];
    f[0] = skc_notes;
    f[1] = skc_cuts + load_over + load_keyups + load_stock_steals;
    f[2] = fx;
}
