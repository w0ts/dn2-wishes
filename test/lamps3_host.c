/* (plugins.md 10.9 #6) csrc/sampler/lamps.c's description intake on the host: desc_take, desc3_bad and the class 3 pool,
 * against dnfw.waverider.lamp _desc_why (test/test_lampdesc3.py builds it with the build's own constants). Only the
 * description path runs here: the rest of lamps.c is compiled, its outside calls stubbed. */
#include <string.h>

#define D_
#include "../csrc/sampler/lamps.c"

u32 le32(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24; }
void put_le32(u8 *p, u32 v) { p[0] = (u8)v, p[1] = (u8)(v >> 8), p[2] = (u8)(v >> 16), p[3] = (u8)(v >> 24); }
int smp_lib_state;
void smp_lib_boot(void) {}
int smp_lib_lamps(void) { return 0; }
int smp_lib_lamp_entry(int i) { (void)i; return 0; }
int smp_lib_lamp_of(int k) { (void)k; return 0; }
u32 smp_lib_lamp_bytes(int i) { (void)i; return 0; }
u32 smp_lib_lamp_order(int i) { (void)i; return 0; }
int smp_lib_lamp_read(int i, u32 off, u32 bytes, void *buf) { (void)i, (void)off, (void)bytes, (void)buf; return -1; }
int smp_lib_lamp_set_order(int i, u32 order) { (void)i, (void)order; return -1; }
void lg_note(u8 *g, u32 lamp, u32 entry, u32 genie, u32 state, u32 why, u32 unit)
{
    (void)g, (void)lamp, (void)entry, (void)genie, (void)state, (void)why, (void)unit;
}
void lg_desc(u8 *g, const u8 *d, u32 why) { (void)g, (void)d, (void)why; }
u32 lg_reply(const u8 *tab, u32 n, u32 lamp, u32 first, u32 (*pool)(u32), u8 *rp, u32 r)
{
    (void)tab, (void)n, (void)lamp, (void)first, (void)pool, (void)rp, (void)r;
    return 0;
}
u32 lou_unit_state(u32 k) { (void)k; return 0; }
void mg_ready(void) {}
u32 prof_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st) { (void)rq; (void)n; (void)rp; (void)st; return r; }
void ins_genies_ready(void) {}

void host_reset(void)                           /* as smp_lamps_build starts: no description taken */
{
    smp_lamps_ndesc = 0;
    smp_lamps_ndesc3 = 0;
    d3_used = 0;
    smp_wide_n = 0;                             /* (2026-12-18) nor a runtime slot given */
    for (u32 k = 0; k < WIDE_N; k++)
        smp_wide[k] = 0, smp_wide_d3[k] = 0;
}

int host_take(const u8 *d, u32 len)             /* desc_take: 0 taken, else its why (W_DESC, W_DESC_DUP) */
{
    return desc_take(d, len);
}

u32 host_why(int dup) { return dup ? W_DESC_DUP : W_DESC; }

u32 host_slot(u32 word) { return smp_wide_slot(word); }

const u8 *host_d3(u32 type) { return smp_lamps_d3(type); }

/* (ABI 1.0) abi_resolve on R (LEN bytes, the record) and its NI import words at IMP: 0 resolved in place, 1 refused */
int host_resolve(u8 *r, u32 len, const u8 *imp, u32 ni) { return abi_resolve(r, len, imp, ni); }

int host_abi_fits(u32 a) { return abi_fits(a); }

u32 host_base_abi(void) { return LD_ABI; }
