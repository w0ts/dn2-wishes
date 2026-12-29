/* Wishes' section of the recall trailer (recall.h): what the project keeps beside stock's image, but for its items. */
#include "recall.h"

extern void ins_record(int t, int j, u8 *f);                    /* csrc/inserts/ins.c */
extern void fxp_record(u8 *f);                                  /* csrc/fxpage/fxp.c */
extern int fxp_default(void);
extern void tn_export(u8 *o);                                   /* csrc/sampler/tune.c */
extern void pf_export(u8 *o);                                   /* csrc/sampler/perf.c */
extern int pf_default(void);
extern int tn_settled(void), pf_settled(void), ins_st_settled(void), smp_pl_settled(void);
extern void cmp3_record(u8 *f);                                 /* (2.2.0) csrc/cmp3/cmp3.c */
extern int cmp3_default(void);

int trc_settled(void)
{
    return !trc_busy() && tn_settled() && pf_settled() && ins_st_settled() && smp_pl_settled();
}

int trc_ours_default(void)
{
    u8 b[RP_TUNING_N];
    u32 k;

    for (k = 0; k < 32u; k++) {
        ins_record((int)(k >> 1), (int)(k & 1u), b);
        if (b[0])
            return 0;                           /* an insert that is on */
    }
    tn_export(b);
    for (k = 0; k < RP_TUNING_N; k++)
        if (b[k])
            return 0;
    return fxp_default() && pf_default() && cmp3_default();
}

int trc_ours(struct mrl_w *w)
{
    u8 b[RP_PERFORM_N];
    u32 k;

    _Static_assert(RP_INSERTS_N == 32u * 8u, "16 tracks, two slots, a record of 8 bytes");
    mrl_part(w, RP_INSERTS);
    for (k = 0; k < 32u; k++) {
        ins_record((int)(k >> 1), (int)(k & 1u), b);
        mrl_bytes(w, b, 8u);
    }
    mrl_part(w, RP_SEND2);
    fxp_record(b);
    mrl_bytes(w, b, RP_SEND2_N);
    mrl_part(w, RP_TUNING);
    tn_export(b);
    mrl_bytes(w, b, RP_TUNING_N);
    mrl_part(w, RP_PERFORM);
    pf_export(b);
    mrl_bytes(w, b, RP_PERFORM_N);
    int r = trc_samples(w);
    if (r != 0)
        return r;
    _Static_assert(RP_CMP3_N == CMP3_REC_BYTES && RP_CMP3_N <= RP_PERFORM_N, "CMP3's record, whole");
    mrl_part(w, RP_CMP3);                       /* (2.2.0) after the sample list: the tags rise */
    cmp3_record(b);
    mrl_bytes(w, b, RP_CMP3_N);
    return 0;
}
