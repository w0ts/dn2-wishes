/* csrc/sampler/lib.c, the +Drive library, on this computer (test/test_stereo_import.py): LIB_C is a copy of it whose four
 * fixed addresses of stock's +Drive driver are the names below; its RAM and its +Drive are arrays here. Its outside calls that
 * no sample's import needs are stubbed. */
#include <string.h>
#define __attribute__(x)                         /* (sections of the ColdFire's own layout) */
typedef unsigned int host_u32;
#define DISK_FIRST 0x6F0000u                      /* the part of the +Drive the library's start is in (96 MB) */
#define DISK_SECTORS 0x30000u

unsigned char host_ram[SMP_MIRROR_BYTES];
static unsigned char disk[DISK_SECTORS][512];
volatile host_u32 host_ready = 1, host_sectors = 62160896u /* the +Drive's size */;
host_u32 host_writes, host_id;
int host_id_k = -1;

static int outside(host_u32 s, host_u32 n) { return s < DISK_FIRST || s - DISK_FIRST + (n + 511u) / 512u > DISK_SECTORS; }
int host_read(host_u32 s, host_u32 n, void *b)
{
    if (outside(s, n))
        return -1;
    memcpy(b, disk[s - DISK_FIRST], n);
    return 0;
}
int host_write(host_u32 s, host_u32 n, const void *b)
{
    if (outside(s, n))
        return -1;
    memcpy(disk[s - DISK_FIRST], b, n);
    host_writes++;
    return 0;
}

#include LIB_C

u32 le32(const u8 *p) { return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24; }
void put_le32(u8 *p, u32 v) { p[0] = (u8)v, p[1] = (u8)(v >> 8), p[2] = (u8)(v >> 16), p[3] = (u8)(v >> 24); }
int smp_er_lock;
int xf_busy(void) { return 0; }                  /* no USB TRANSFER running (csrc/usbfs/usbxfer.c) */
void smp_id_lib_put(int k, u32 hash) { host_id_k = k, host_id = hash; }
void smp_lamp_replace(int k, u8 *f) { (void)k, (void)f; }

/* the first N entries taken, 1 frame of int16 each, as a full library has them (their sectors do not matter here) */
void host_fill(int n)
{
    for (int k = 0; k < n; k++) {
        u8 *e = E(k);
        memset(e, 0, 64);
        put_le32(e, LIB_DATA + (u32)k);
        put_le32(e + 4, 1);
        e[12] = 1;
        put_le32(e + 20, 1);
        e[24] = 'F';
        put_le32(e + 60, entry_check(e));
    }
    used_all();                                  /* (as the boot counts them) */
}
u32 host_adler(const u8 *b, u32 n) { return adler(b, n, 1); }
