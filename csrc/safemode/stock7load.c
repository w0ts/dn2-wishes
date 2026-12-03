/* SAFE MODE with the stock DSP program, the kernel's half (stock7.h; docs/design/system/safe-mode-stock-dsp.md, stage 1).
 *
 * sm_stock7(src, dst): override O1's target when this SAFE boot tries the stock DSP program (the mark says so;
 * sm_refuse7 otherwise, as today). Called by stock's uploader at 0x400cf73a in place of stock's aPLib depack, with
 * the same arguments: SRC its 1 MiB source buffer (holding OUR section 7, read from flash), DST its second buffer
 * after the 0x03. The upload runs after the eMMC's set-up (override O5/O6 move it, as the normal boot's dn7_late).
 *
 *   1. the +Drive up and big enough; the header (S7_HDR) read and equal, field for field, to stock 1.12's
 *      section 7 as this build knows it (stock7.h's constants), its own CRC good;
 *   2. the stored section read into SRC (1,176 sectors, 64 KB calls), its CRC-32 the constant;
 *   3. stock's own aPLib depack (0x40136820) on it, as stock does at every boot;
 *   4. the answer accepted only if it is the stream's length and the stream's CRC-32.
 *
 * Anything else answers S7_REFUSE: the uploader's stock error path, no DSP program: SAFE MODE as today. Nothing is
 * written, to the +Drive or anywhere but SRC and DST (the uploader's own buffers). s7_state says what happened. */

#include "stock7.h"

#ifndef S7_READ                                    /* the stock block driver, as normal.c and lzma7cache.c use it */
#define S7_READ ((int (*)(uint32_t, uint32_t, void *))0x4012C87Au)    /* (sector, bytes, buf) -> 0 ok */
#define S7_READY (*(volatile uint32_t *)0x4461C68Cu)
#define S7_DEV_SECTORS (*(volatile uint32_t *)0x4461C6B0u)
#define S7_DEPACK ((long (*)(const uint8_t *, uint8_t *))0x40136820u)  /* stock's aPLib depack(src, dst) */
#endif

/* 0 not called, 1 the stock program answered, 2 no +Drive, 3 the header read failed, 4 no copy / not stock's
 * header, 5 the section read failed, 6 the section's CRC, 7 the depack's length, 8 the stream's CRC */
volatile uint32_t s7_state __attribute__((section(".data"))) = 0;

static long refuse(uint32_t why)
{
    s7_state = why;
    return (long)S7_REFUSE;
}

long sm_stock7(uint8_t *src, uint8_t *dst)
{
    if (!S7_READY || S7_DEV_SECTORS < S7_END)
        return refuse(2);
    /* the header goes through SRC's own first sector (the uploader's buffer, ours for this call) */
    if (S7_READ(S7_HDR, 512u, src))
        return refuse(3);
    if (!s7_header_ok(src))
        return refuse(4);
    uint32_t bytes = S7_SECTORS * 512u;
    for (uint32_t off = 0; off < bytes; off += S7_CHUNK) {
        uint32_t n = bytes - off < S7_CHUNK ? bytes - off : S7_CHUNK;
        if (S7_READ(S7_DATA + off / 512u, n, src + off))
            return refuse(5);
    }
    if (~s7_crc_more(0xFFFFFFFFu, src, S7_STORED_LEN) != S7_STORED_CRC)
        return refuse(6);
    long got = S7_DEPACK(src, dst);
    if (got != (long)S7_STREAM_LEN)
        return refuse(7);
    if (~s7_crc_more(0xFFFFFFFFu, dst, S7_STREAM_LEN) != S7_STREAM_CRC)
        return refuse(8);
    s7_state = 1;
    return got;
}
