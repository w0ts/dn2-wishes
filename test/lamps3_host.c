/* (plugins.md 10.9 #6) csrc/sampler/lamps.c's description intake on the host: desc_take, desc3_bad and the class 3 pool,
 * against dnfw.waverider.lamp _desc_why (test/test_lampdesc3.py builds it with the build's own constants). Only the
 * description path runs here: the rest of lamps.c is compiled, its outside calls stubbed. */
#include <string.h>

#define D_
#include "../csrc/sampler/lamps.c"
/* (lamp ABI 1.2) cfmods.c on the host: its pool a buffer, its key the host test's, no cache steps */
#define CF_HOST
static unsigned char host_pool[CF_POOL_BYTES];
static u32 host_key = 1u;
#define CF_AT(a) (host_pool + ((a) - CF_POOL))
#define CF_KEY_OF() host_key
#include "../csrc/sampler/cfmods.c"

u32 le32(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24; }
void put_le32(u8 *p, u32 v) { p[0] = (u8)v, p[1] = (u8)(v >> 8), p[2] = (u8)(v >> 16), p[3] = (u8)(v >> 24); }
int smp_lib_state;
void smp_lib_boot(void) {}
/* (2.1) a model of lib.c's lamp list for smp_lamp_replace: each lamp's first sector and its entry, in entry order; a delete
 * takes its index out (lib.c used_all), the ones after it move down. Empty unless a test adds lamps */
#define HOST_LAMPS 16
static u8 host_head[HOST_LAMPS][512];
static int host_n, host_entry[HOST_LAMPS], host_del[HOST_LAMPS], host_ndel;
void host_lib_clear(void) { host_n = 0, host_ndel = 0; }
int host_lib_add(int entry, const u8 *head)    /* -> its index; HEAD: its first 512 bytes */
{
    memcpy(host_head[host_n], head, 512u);
    host_entry[host_n] = entry;
    return host_n++;
}
int host_lib_n(void) { return host_n; }
int host_lib_entry(int i) { return host_entry[i]; }
int host_lib_deleted(int j) { return j < host_ndel ? host_del[j] : -1; }
int host_lib_ndeleted(void) { return host_ndel; }
void host_replace(int k, u8 *f) { smp_lamp_replace(k, f); }
int smp_lib_lamps(void) { return host_n; }
int smp_lib_lamp_entry(int i) { return i >= 0 && i < host_n ? host_entry[i] : -1; }
int smp_lib_lamp_of(int k)
{
    for (int i = 0; i < host_n; i++)
        if (host_entry[i] == k)
            return i;
    return -1;
}
u32 smp_lib_lamp_bytes(int i) { (void)i; return 0; }
u32 smp_lib_lamp_order(int i) { (void)i; return 0; }
int smp_lib_lamp_read(int i, u32 off, u32 bytes, void *buf)
{
    if (i < 0 || i >= host_n || off + bytes > 512u)
        return -1;
    memcpy(buf, host_head[i] + off, bytes);
    return 0;
}
int smp_lib_lamp_set_order(int i, u32 order) { (void)i, (void)order; return -1; }
int smp_lib_delete(int k)                       /* (208be936: smp_lamp_replace's delete; here the model's) */
{
    int i = smp_lib_lamp_of(k);
    if (i < 0)
        return -1;
    host_del[host_ndel++] = k;
    for (int j = i; j + 1 < host_n; j++) {
        memcpy(host_head[j], host_head[j + 1], 512u);
        host_entry[j] = host_entry[j + 1];
    }
    host_n--;
    return 0;
}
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

int host_ls_other(void) { return LS_OTHER; }

int host_ls_abi(void) { return LS_ABI; }

u32 host_base_abi(void) { return LD_ABI; }

/* (lamp ABI 1.2) cf_take, cfmods.c, held to dnfw.waverider.cflamp.load */
void host_cf_reset(u32 key)
{
    host_key = key;
    cf_key = 0;
    cf_mods_in = cf_pool_used = cf_chain_n = 0;
    for (u32 k = 0; k < CF_HOOK_N; k++)
        cf_hook[k] = cf_stub;
    memset(host_pool, 0xA5, sizeof host_pool);
}
u32 host_cf_take(const u8 *r, u32 len)            /* as lamps.c cf_part: in already (cf_same) taken as it is, else cf_check,
                                                 * then cf_commit when it passes */
{
    if (cf_same(r, len))
        return 0;
    u32 why = cf_check(r, len);
    if (!why)
        cf_commit(r);
    return why;
}
u32 host_cf_hook(u32 k) { return cf_hook[k] == cf_stub ? 0u : (u32)(unsigned long)cf_hook[k]; }
u32 host_cf_used(void) { return cf_pool_used; }
/* (2.2.0, POOL22) the shared hooks' chain: its length, each taker's id and entry */
u32 host_cf_chain_n(void) { return cf_chain_n; }
u32 host_cf_chain_id(u32 j) { return cf_chain_id[j]; }
u32 host_cf_chain_fn(u32 j) { return (u32)(unsigned long)cf_chain_fn[j]; }
const u8 *host_cf_pool(void) { return host_pool; }
