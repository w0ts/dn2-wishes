/* Where pools.c wants a recalled project's sample list (pool.c builds it there): a list as it lies on the +Drive, bank A's
 * parts, then the banks' list. Plain types: pools.c has its own short names. */
#ifndef RECALL_STAGE_H
#define RECALL_STAGE_H

struct trc_stage {
    unsigned char *dir, *meta, *area;           /* bank A: the directory page, the names and folders, the slice tables */
    unsigned int *sums;                         /* .. the sum the loader must find for each slot */
    unsigned char *bl;                          /* banks B..D, BANK_BYTES each: directory, names, sums */
    unsigned int bank_bytes, pack_at, pack_bytes;       /* .. and behind them the slice tables, packed */
};
/* the trailer's list (N bytes) and folder names (NF) into O -> 0, *MISSING the slots this DN2 has no sample for; -1: no memory */
int trc_pool(const struct trc_stage *o, const unsigned char *list, unsigned int n, const unsigned char *folders,
             unsigned int nf, unsigned int *missing);

#endif
