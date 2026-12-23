/* Multitone on stock 1.12, Wishes' side (csrc/mtdata/boot112.c is the glue Wishes and stage 1 share): this build's
 * identity (its MTFW descriptor, stampw.c), what the live project uses (its kits' sounds, its records), and the
 * project switches stock made (csrc/sampler/hooks.S counts every LOAD that succeeded and every NEW). */
#include "wish.h"
#include "../mtdata/boot.h"

int mt112_self(struct mt_self *s)
{
    return wish_self(s);
}

void mt112_uses(struct mt_uses *u)
{
    wish_project_uses(u);
}

void mt112_wuses(struct mt_wuses *u)            /* (2026-12-18) the wide machines, for the +Drive stamps (MT_WIDE_RUNS) */
{
    wish_project_wuses(u);
}

mt_u32 mt112_switched(void)
{
    extern u32 smp_pj_loads, smp_pj_news;
    return smp_pj_loads + smp_pj_news;
}
