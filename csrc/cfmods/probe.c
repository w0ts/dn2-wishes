/* The test ColdFire module (dnfw.waverider.cflamp probe_module; kind 3, stage B1): the probe hook, which LAMPS STATUS op 5
 * calls. It reaches its parts only through absolute addresses the loader moved: a table of two routines in .data (two
 * relocations), a constant in .rodata through a pointer in .data (one more), and its call count in .bss (zeroed by the
 * loader). Its answer, ((a * 3 + b) ^ 0x5A5A0000 ^ calls), is cflamp.probe_want's: anything the loader got wrong (a move,
 * the bss, the caches on the DN2) gives another number or no answer. */

typedef unsigned int u32;

static u32 calls;                               /* .bss */
static const u32 salt = 0x5A5A0000u;            /* .rodata */

static __attribute__((noinline)) u32 times3(u32 a) { return a * 3u; }
static __attribute__((noinline)) u32 mix(u32 x, u32 b) { return x + b; }

static u32 (*volatile const step_one)(u32) = times3;       /* .data: absolute words the loader moves */
static u32 (*volatile step_two)(u32, u32) = mix;
static const u32 *volatile salt_at = &salt;

int cf_probe(int a, int b, int c, int d)
{
    (void)c, (void)d;
    calls++;
    return (int)(step_two(step_one((u32)a), (u32)b) ^ *salt_at ^ calls);
}
