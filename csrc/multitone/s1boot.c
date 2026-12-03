/* The stock 1.12 glue of the boot check, the hold, LOAD / NEW and the stamps (csrc/mtdata/boot112.c, the same file
 * Wishes builds) in stage 1's kernel chunk: its DMA sector is stage 1's own (s1member.c mt1_dma); mt112_self and
 * mt112_uses are s1member.c's (both refuse on a STOP boot, so nothing there writes).
 */
#define mt_crc32 mtd_crc32                       /* (kernel.c has its own mt_crc32) */
extern unsigned char mt1_dma[];
#define MT112_DMA mt1_dma
#include "../mtdata/boot112.c"
