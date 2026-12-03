/* Multitone boot probe (docs/design/multitone/multiboot.md, U5 and U13; a TEST build's, 2026-11-25): a 104 B record in SAFE
 * MODE's reserved RAM (sm.h: the mark is the first 32 B of 256; this is 0x80..0xE8), which our soft reset keeps (K2,
 * on the DN2 2026-11-25) and the remote UI channel's PEEK reads (0x40000000..0x48000000).
 *
 * Per boot (the newest first, three kept): the DMA timer 0 count (132 MHz, free running since the bootstrap set it
 * up; the OS never writes it, docs/guides/tools/remote-ui.md) at
 *   t_init  the kernel's init, before `main` (kernel.c sm_init; caches off: the cached address is the RAM)
 *   t_late  the eMMC-ready point 0x400cf0f2 = the decision point (normal.c sm_late; not run in SAFE MODE)
 *   t_ui    the first UI pass (normal.c sm_poll; not run in SAFE MODE)
 * and stock's button state (0x445A2E30, one byte per panel channel; PLAY = channel 2 bit 3, STOP = channel 2 bit 4)
 * at t_late and t_ui: is a key held since power-on reported by then (U13)?
 * After the caches are on, it is written through the uncached alias (as the SAFE mark), so a soft reset loses none.
 * Reads nothing but the timer and the button state; writes nothing but these 104 B. */
#ifndef MTPROBE_H
#define MTPROBE_H

#include <stdint.h>
#include "sm.h"

#define MTP_ADDR     (SM_RAM + 0x80u)
#define MTP_ADDR_UC  (SM_MARK_UC + 0x80u)
#define MTP_MAGIC    0x4D545052u                     /* 'MTPR' */
#define MTP_DTCN0    (*(volatile uint32_t *)0xFC07000Cu)
#define MTP_KEYS     ((volatile const uint8_t *)0x445A2E30u)
#define MTP_BOOTS    3u

struct mtp_boot {                                    /* 32 B */
    uint32_t t_init, t_late, t_ui;
    uint8_t keys_late[8], keys_ui[8];
    uint32_t kind;                                   /* the SAFE MODE mark's kind this boot (sm.h SM_KIND_*) */
};

struct mtp {                                         /* 104 B */
    uint32_t magic, seq;
    struct mtp_boot b[MTP_BOOTS];
};

/* the kernel's init (caches off): a new boot at the head */
static inline void mtp_boot_start(uint32_t kind)
{
    volatile struct mtp *p = (volatile struct mtp *)MTP_ADDR;
    uint32_t now = MTP_DTCN0;
    if (p->magic != MTP_MAGIC) {                     /* power-on RAM: start afresh */
        for (uint32_t k = 0; k < sizeof(struct mtp) / 4u; k++)
            ((volatile uint32_t *)p)[k] = 0;
        p->magic = MTP_MAGIC;
    }
    for (uint32_t i = MTP_BOOTS - 1u; i > 0; i--)
        for (uint32_t k = 0; k < sizeof(struct mtp_boot) / 4u; k++)
            ((volatile uint32_t *)&p->b[i])[k] = ((volatile uint32_t *)&p->b[i - 1u])[k];
    for (uint32_t k = 0; k < sizeof(struct mtp_boot) / 4u; k++)
        ((volatile uint32_t *)&p->b[0])[k] = 0;
    p->b[0].t_init = now;
    p->b[0].kind = kind;
    p->seq = p->seq + 1u;
}

/* later stamps (caches on): through the uncached alias. which 0: the decision point, 1: the first UI pass */
static inline void mtp_stamp(uint32_t which)
{
    volatile struct mtp *p = (volatile struct mtp *)MTP_ADDR_UC;
    uint32_t now = MTP_DTCN0;
    if (p->magic != MTP_MAGIC)
        return;
    volatile uint8_t *keys = which ? p->b[0].keys_ui : p->b[0].keys_late;
    for (uint32_t c = 0; c < 8u; c++)
        keys[c] = MTP_KEYS[c];
    if (which)
        p->b[0].t_ui = now;
    else
        p->b[0].t_late = now;
}

#endif
