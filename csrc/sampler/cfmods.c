/* ColdFire lamps, stage B1 (worktrees/room211/cf-pool-plan.md 2.B; main 2026-12-27): a lamp entry of kind 3 is one
 * relocatable ColdFire module, taken at power-on by lamps.c (lamp_one) into the module pool, CF_POOL (256 KB in the
 * cold gap, declared by ROOM211). dnfw.waverider.cflamp is the reference this mirrors: the record's format, its checks,
 * the place (the modules one after another on 16 B: there is no unload, so first fit is the next free byte), the move.
 *
 * Keyed modules only: a module was linked against this build's C chunk and names its CF base key, the CRC-32 of the
 * chunk's code and constants (__image_start .. __rodata_end, as in RAM; 0 is taken as 1, 0 being an ABI module's),
 * computed here once, the first time a module is seen (as the DSP's base key is the tables' checksum, READY's). Another
 * build's module is refused whole (W_CF_KEY); an ABI module (key 0) too, until the ColdFire ABI exists
 * (docs/design/system/cf-pool.md).
 *
 * The dispatch table, cf_hook: one word a hook, each at the stub (returns 0: "not handled", md_page_draw's precedent)
 * until a module that checks writes its entry there, LAST: after its bytes are in place, its relocations added and its
 * lines pushed out of both caches. A module refused, missing or short of room leaves every one of its hooks at the stub:
 * nothing is half in. Refused (the module alone): a record that does not check (W_CF), another base (W_CF_KEY), no room
 * in the pool (W_CF_ROOM), a hook an earlier module took (W_CF_DUP).
 *
 * Caches (main, 2026-12-27, Q3): stock's DDR is copyback (ACR0). The module is written through the cached alias, then
 * each of its 16-byte lines is pushed out of the data cache and invalidated in both caches with CPUSHL in its address form
 * (`cpushl %bc,(%aN)`), the form stock's own code uses after its stores (`cpushl %dc,(%a0)` from 0x4000638c on, 57 in
 * MAIN OS; `%bc` 4): the form that searches the cache by address (CACR's SPA bit; stock's one CACR write, 0xA50CE100 at
 * 0x4000015a). Not checked here against the V4e manual's bit table. Stage B1 loads at power-on only, before any code in
 * the pool ever ran, so no instruction line of it can be in the cache; the data push is the step the fetch needs. The
 * emulator has no cache: the DN2 check (STATUS op 5's probe answer) is an open hardware test, and no module ships before
 * it passes. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#if !defined(CF_POOL) || !defined(CF_POOL_BYTES) || !defined(CF_HOOK_N) || !defined(CF_HOOK_SHARED) || !defined(CF_CHAIN_MAX)
#error "the constants are passed by the build (dnfw.waverider.cpage)"
#endif

#ifndef D_                                      /* (test/cfmods_host.c: empty) */
#define D_ __attribute__((section(".data")))
#endif

#define CF_MAGIC 0x4D464357u                    /* "WCFM" read little-endian */
#define CF_VERSION 1u
#define CF_HDR 36u
#define CF_HOOK 8u
#define CF_LINK 0x10000000u
#define CF_ALIGN 16u
#define CF_HOOKS_MAX 128u                       /* (2.2.0, POOL22: cflamp.HOOKS_MAX) */
#define CF_MODS_MAX 32u                         /* modules in the pool at most (cflamp.MODS_MAX) */
#define CF_RELOC_MAX 8192u
#define W_CF 10u
#define W_CF_KEY 11u
#define W_CF_ROOM 12u
#define W_CF_DUP 13u

u32 lamps_crc32_on(u32 crc, const u8 *p, u32 n);   /* lamps.c's CRC-32, zlib's crc32(p, crc) */
u32 le32(const u8 *p);

typedef int (*cf_fn)(int a, int b, int c, int d);
int cf_stub(int a, int b, int c, int d)         /* every hook's word until a module takes it: "not handled" */
{
    (void)a, (void)b, (void)c, (void)d;
    return 0;
}

cf_fn cf_hook[CF_HOOK_N] D_ = {[0 ... CF_HOOK_N - 1] = cf_stub};
u32 cf_mods_in D_ = 0;                          /* modules taken at this power-on */
u32 cf_pool_used D_ = 0;                        /* the pool's bytes they take, from CF_POOL */
u32 cf_mod_at[CF_MODS_MAX] D_;                  /* each module in: its place, */
u32 cf_mod_cend[CF_MODS_MAX] D_;                /* ... the end of its code and constants (never written once moved: the
                                                   RAM guard reads these; two arrays: the V4e has no scaled index of 8) */
u32 cf_key D_ = 0;                              /* the CF base key, once computed (0: not yet) */
/* (2.2.0, POOL22) each module in: its record's CRC-32 and length (cf_same: RIFT's page is one module in every RIFT lamp) */
u32 cf_mod_crc[CF_MODS_MAX] D_;
u32 cf_mod_len[CF_MODS_MAX] D_;

/* (2.2.0, POOL22) shared hooks (CF_HOOK_SHARED: a bit per hook id, cflamp.SHARED): several modules may take one, each lamp
 * its own (a wide machine's value texts: Voyce's, Waverider's). Each taker is put on the chain, in load order, and its
 * hook word stays at the stub; the base asks through cf_ask: each taker of the id in turn, the first answer that is not 0
 * wins, 0 ("not handled") when none answers. Never from the audio interrupt (cf-pool.md 2). Two arrays: the V4e has no
 * scaled index of 8. */
u32 cf_chain_n D_ = 0;                          /* takers on the chain */
u32 cf_chain_id[CF_CHAIN_MAX] D_;               /* each one's hook id, */
cf_fn cf_chain_fn[CF_CHAIN_MAX] D_;             /* ... and its entry */

#define CF_IS_SHARED(id) ((id) < 32u && (CF_HOOK_SHARED >> (id) & 1u))

int cf_ask(u32 id, int a, int b, int c, int d)
{
    for (u32 j = 0; j < cf_chain_n; j++)
        if (cf_chain_id[j] == id) {
            int r = cf_chain_fn[j](a, b, c, d);
            if (r)
                return r;
        }
    return 0;
}

#ifndef CF_KEY_OF                               /* (the host test gives its own range) */
/* the code and constants of both halves (a keyed module calls and reads either): the resident [__image_start,
 * __rodata_end), then the cold [__cold_start, __crodata_end), one CRC on (cflamp.base_key) */
extern const u8 __image_start[], __rodata_end[], __cold_start[], __crodata_end[];
#define CF_KEY_OF() lamps_crc32_on(lamps_crc32_on(0u, __image_start, (u32)(__rodata_end - __image_start)), \
                                   __cold_start, (u32)(__crodata_end - __cold_start))
#endif

u32 cf_base_key(void)
{
    if (!cf_key) {
        u32 k = CF_KEY_OF();
        cf_key = k ? k : 1u;
    }
    return cf_key;
}

static u32 be32(const u8 *p) { return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3]; }
static void put_be32(u8 *p, u32 v) { p[0] = (u8)(v >> 24), p[1] = (u8)(v >> 16), p[2] = (u8)(v >> 8), p[3] = (u8)v; }
static u32 le16c(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8; }

/* the record's relocations RS (NR) against its image IMG (N bytes, then BSS): rising, 4 apart, even, inside the image,
 * each word an address of the module (its end included) -> 0 */
static int relocs_bad(const u8 *img, const u8 *rs, u32 nr, u32 n, u32 bss)
{
    u32 last = 0;
    for (u32 j = 0; j < nr; j++) {
        u32 x = le32(rs + 4u * j);
        if ((x & 1u) || x > n - 4u || (j && x < last + 4u))
            return 1;
        u32 v = be32(img + x);
        if (v < CF_LINK || v - CF_LINK > n + bss)
            return 1;
        last = x;
    }
    return 0;
}

static int hooks_bad(const u8 *h, u32 nh, u32 n)
{
    for (u32 j = 0; j < nh; j++) {
        u32 id = le16c(h + CF_HOOK * j), off = le32(h + CF_HOOK * j + 4u);
        if (id >= CF_HOOK_N || le16c(h + CF_HOOK * j + 2u) || (off & 1u) || off >= n)
            return 1;
        for (u32 i = 0; i < j; i++)
            if (le16c(h + CF_HOOK * i) == id)
                return 1;
    }
    return 0;
}

#ifdef CF_HOST                                  /* (test/lamps3_host.c: the pool is a host buffer, no cache) */
#define lines_out(a, n) ((void)(a), (void)(n))
#else
static void lines_out(u32 a, u32 n)             /* each line of [A, A + N): pushed from the data cache, the instruction cache's invalidated */
{
    __asm__ volatile("nop" : : : "memory");     /* the store buffer empty first */
    for (u32 e = a + n; a < e; a += CF_ALIGN)
        __asm__ volatile("cpushl %%bc, (%0)" : : "a"(a) : "memory");
    __asm__ volatile("nop" : : : "memory");
}
#define CF_AT(a) ((u8 *)(unsigned long)(a))
#endif

/* one kind 3 entry, R (LEN bytes, in the lamp file's buffer), against the pool and the hooks now -> 0 when cf_commit can
 * take it, else its why. lamps.c asks before it takes any part of the lamp: a refused ColdFire part refuses the lamp whole */
u32 cf_check(const u8 *r, u32 len)
{
    if (len < CF_HDR)
        return W_CF;
    u32 n = le32(r + 12), bss = le32(r + 16), nr = le32(r + 20), nh = le32(r + 24), key = le32(r + 28);
    u32 cst = le32(r + 32);
    if ((cst & 1u) || cst > n || le32(r) != CF_MAGIC || le16c(r + 4) != CF_VERSION || le16c(r + 6) != CF_HDR || le32(r + 8) != CF_LINK
        || n == 0u || (n & 3u) || (bss & 3u) || n > CF_POOL_BYTES || bss > CF_POOL_BYTES || nr > CF_RELOC_MAX
        || nh == 0u || nh > CF_HOOKS_MAX || len != CF_HDR + CF_HOOK * nh + n + 4u * nr)
        return W_CF;
    if (key == 0u || key != cf_base_key())
        return W_CF_KEY;
    const u8 *h = r + CF_HDR, *img = h + CF_HOOK * nh, *rs = img + n;
    if (hooks_bad(h, nh, n) || relocs_bad(img, rs, nr, n, bss))
        return W_CF;
    u32 shared = 0;
    for (u32 j = 0; j < nh; j++) {
        u32 id = le16c(h + CF_HOOK * j);
        if (CF_IS_SHARED(id))
            shared++;                           /* (a shared hook: on the chain, never a W_CF_DUP) */
        else if (cf_hook[id] != cf_stub)
            return W_CF_DUP;
    }
    u32 span = (n + bss + CF_ALIGN - 1u) & ~(CF_ALIGN - 1u);
    return span > CF_POOL_BYTES - cf_pool_used || cf_mods_in >= CF_MODS_MAX || shared > CF_CHAIN_MAX - cf_chain_n
        ? W_CF_ROOM : 0u;
}

/* (2.2.0, POOL22) R (LEN bytes) is a record already in, byte for byte (its CRC-32 and length a module's taken at this
 * power-on) -> 1: lamps.c takes the lamp with nothing more of the pool, its module being in already (RIFT's page,
 * csrc/rift/page.c, is the same module in rift16, riftx and the others: whichever loads first brings it, the others find
 * it; any other record that takes a hook already taken stays W_CF_DUP) */
int cf_same(const u8 *r, u32 len)
{
    if (len < CF_HDR || le32(r) != CF_MAGIC)
        return 0;
    u32 crc = lamps_crc32_on(0u, r, len);
    for (u32 j = 0; j < cf_mods_in; j++)
        if (cf_mod_len[j] == len && cf_mod_crc[j] == crc)
            return 1;
    return 0;
}

/* R, which cf_check passed (nothing changed since): copied to the pool's next free byte, its bss zeroed, its own words
 * moved, its lines out of the caches, then (last) its hooks' words */
void cf_commit(const u8 *r)
{
    u32 n = le32(r + 12), bss = le32(r + 16), nr = le32(r + 20), nh = le32(r + 24);
    const u8 *h = r + CF_HDR, *img = h + CF_HOOK * nh, *rs = img + n;
    u32 span = (n + bss + CF_ALIGN - 1u) & ~(CF_ALIGN - 1u), place = CF_POOL + cf_pool_used;
    u8 *p = CF_AT(place);
    for (u32 k = 0; k < n; k++)
        p[k] = img[k];
    for (u32 k = n; k < span; k++)
        p[k] = 0;
    for (u32 j = 0; j < nr; j++) {
        u32 x = le32(rs + 4u * j);
        put_be32(p + x, be32(p + x) + place - CF_LINK);
    }
    lines_out(place, span);
    cf_mod_at[cf_mods_in] = place;
    cf_mod_cend[cf_mods_in] = place + le32(r + 32);
    cf_mod_len[cf_mods_in] = CF_HDR + CF_HOOK * nh + n + 4u * nr;
    cf_mod_crc[cf_mods_in] = lamps_crc32_on(0u, r, cf_mod_len[cf_mods_in]);
    cf_pool_used += span;
    cf_mods_in++;
    for (u32 j = 0; j < nh; j++) {              /* last: its entries (a shared hook's on the chain) */
        u32 id = le16c(h + CF_HOOK * j);
        cf_fn fn = (cf_fn)(unsigned long)(place + le32(h + CF_HOOK * j + 4u));
        if (CF_IS_SHARED(id)) {
            cf_chain_id[cf_chain_n] = id;
            cf_chain_fn[cf_chain_n] = fn;
            cf_chain_n++;
        } else
            cf_hook[id] = fn;
    }
}
