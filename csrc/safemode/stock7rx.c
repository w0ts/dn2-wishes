/* SAFE MODE with the stock DSP program: the copy's way in (stock7.h; docs/design/system/safe-mode-stock-dsp.md, stage 1).
 *
 * The builder page holds the User's stock 1.12 .syx (checked by its sha256); it sends section 7 as stored, once,
 * over its own SysEx channel, in the NORMAL boot only (this file runs from the SysEx router hook; SAFE MODE puts
 * stock's bytes back there, so nothing here runs in SAFE MODE and SAFE MODE never writes the +Drive).
 *
 *   F0 00 20 3C 7D 02 <pack7 body> F7, USB only (the sample link is 7D 01, the probe 7D 00)
 *   request  <u16 seq, u8 cmd, args>        reply  <u16 seq, u8 cmd|0x80, u8 status, data>
 *   1 INFO    -> u32 proto (1), u32 state (0 none, 1 a stock copy is there, 2 receiving), u32 next offset,
 *                u32 the length and u32 the CRC-32 this build accepts, u32 the header's sector
 *   2 BEGIN   u32 length, u32 CRC-32 -> refused (1) unless they are stock 1.12's section 7 (stock7.h);
 *                the header sector is zeroed FIRST, so an old copy is never used once a new one starts
 *   3 WRITE   u32 offset, 512 B (the last: the rest) -> u32 next; one sector a message, in order. The sector
 *                just written may come again (a reply lost): answered, written again. Anything else: status 1
 *   4 END     -> u32 the CRC-32 read back; every sector read back from the +Drive, the CRC the constant, THEN
 *                the header written (last): status 0. A CRC that is not the constant: status 3, no header
 *   5 FORGET  -> the header zeroed (SAFE MODE then runs silent, as today)
 *
 * A cut transfer (the page closed, a cable, a power loss) leaves the header zero: no copy. INFO's next offset lets
 * the page go on within one boot; after a restart it begins again (about 1,176 messages). Only S7_HDR .. S7_END-1
 * is ever written, and nothing while ERASE MOD DATA runs (status 4, as with no +Drive). ERASE MOD DATA erases the
 * copy (erase.c job 13). */

#include "stock7.h"

typedef uint32_t u32;
typedef uint8_t u8;

#ifndef S7_WRITE
#define S7_READ ((int (*)(u32, u32, void *))0x4012C87Au)
#define S7_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define S7_READY (*(volatile u32 *)0x4461C68Cu)
#define S7_DEV_SECTORS (*(volatile u32 *)0x4461C6B0u)
#define S7_SEND(buf, n) ((int (*)(const u8 *, u32, void *, u32))0x401236D2u)(buf, n, 0, 2u)
#endif

#ifndef S7_LOCKED                                  /* ERASE MOD DATA under way (erase.c): every writer of ours refuses */
extern int smp_er_lock;
#define S7_LOCKED smp_er_lock
#endif

#ifdef BANK_RAM
/* the +Drive's DMA slot: the unused tail of pools.c's bank list staging, after normal.c's +0x3F000, lzma7cache.c's
 * +0x3F200 and inserts/store.c's +0x3F400 (BL_H starts at +0x40000) */
#define sec ((u8 *)(BANK_RAM + 0x80000u + 0x3F600u))
#else
static u8 sec[512] __attribute__((section(".data"), aligned(16)));
#endif

#define S7_PROTO 1u
#define RQ_MAX 600u
static u8 rq[RQ_MAX] __attribute__((section(".data")));
static u8 rp[48] __attribute__((section(".data")));
static u8 tx[64] __attribute__((section(".data")));
static u32 s7_rx_on __attribute__((section(".data"))) = 0;       /* 1 between BEGIN and END */
static u32 s7_next __attribute__((section(".data"))) = 0;        /* the next offset expected */
static const u8 s7_sx[6] = {0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x02};

static u32 unpack7(const u8 *src, u32 n, u8 *dst, u32 room)
{
    u32 out = 0;
    for (u32 i = 0; i < n; i += 8) {
        u8 top = src[i];
        for (u32 k = 0; k < 7 && i + 1 + k < n; k++) {
            if (out >= room)
                return out;
            dst[out++] = (u8)(src[i + 1 + k] | ((top << (k + 1)) & 0x80));
        }
    }
    return out;
}

static u32 pack7(const u8 *src, u32 n, u8 *dst)
{
    u32 out = 0;
    while (n) {
        u8 *head = dst + out++;
        u8 top = 0;
        for (int k = 0; k < 7 && n; k++, n--) {
            u8 b = *src++;
            if (b & 0x80)
                top |= (u8)(0x40 >> k);
            dst[out++] = b & 0x7F;
        }
        *head = top;
    }
    return out;
}

static int drive_ok(void)
{
    return S7_READY && S7_DEV_SECTORS >= S7_END;
}

static int header_put(int valid)
{
    for (u32 i = 0; i < 512u; i++)
        sec[i] = 0;
    if (valid) {
        s7_put32(sec + S7_H_MAGIC, S7_MAGIC);
        s7_put32(sec + S7_H_VERSION, S7_VERSION);
        s7_put32(sec + S7_H_SLEN, S7_STORED_LEN);
        s7_put32(sec + S7_H_SCRC, S7_STORED_CRC);
        s7_put32(sec + S7_H_TLEN, S7_STREAM_LEN);
        s7_put32(sec + S7_H_TCRC, S7_STREAM_CRC);
        s7_put32(sec + S7_H_CHECK, ~s7_crc_more(0xFFFFFFFFu, sec, S7_CHECKED));
    }
    return S7_WRITE(S7_HDR, 512u, sec);
}

static u32 state(void)
{
    if (s7_rx_on)
        return 2;
    if (!drive_ok() || S7_READ(S7_HDR, 512u, sec))
        return 0;
    return s7_header_ok(sec) ? 1u : 0u;
}

/* every stored sector read back: the CRC-32 of the section's bytes as the +Drive holds them */
static u32 read_back(int *fail)
{
    u32 c = 0xFFFFFFFFu, left = S7_STORED_LEN;
    *fail = 0;
    for (u32 s = 0; s < S7_SECTORS; s++) {
        if (S7_READ(S7_DATA + s, 512u, sec)) {
            *fail = 1;
            return 0;
        }
        u32 n = left < 512u ? left : 512u;
        c = s7_crc_more(c, sec, n);
        left -= n;
    }
    return ~c;
}

static u32 do_write(const u8 *a, u32 n, u8 *st)
{
    u32 at = n >= 7 ? s7_get32(a + 3) : 0xFFFFFFFFu, k = n >= 7 ? n - 7 : 0;
    u32 want = S7_STORED_LEN - at < 512u ? S7_STORED_LEN - at : 512u;
    int again = s7_next >= 512u && at == s7_next - 512u;        /* the last sector once more (a lost reply) */
    if (!s7_rx_on || (at != s7_next && !again) || at >= S7_STORED_LEN || (at & 511u) || k != want) {
        *st = 1;
        return s7_next;
    }
    for (u32 i = 0; i < 512u; i++)
        sec[i] = i < k ? a[7 + i] : 0;
    if (S7_WRITE(S7_DATA + at / 512u, 512u, sec)) {
        *st = 3;
        s7_rx_on = 0;                                          /* begin again */
        return s7_next;
    }
    if (!again)
        s7_next = at + k;
    return s7_next;
}

/* -> 1 when MSG was ours (answered), 0 when it is someone else's */
int s7_rx(const u8 *msg, u32 len, u32 source)
{
    if (source != 2u || len < 10u || len > 7u + (RQ_MAX * 8u) / 7u || msg[len - 1] != 0xF7)
        return 0;
    for (int k = 0; k < 6; k++)
        if (msg[k] != s7_sx[k])
            return 0;
    u32 n = unpack7(msg + 6, len - 7, rq, RQ_MAX);
    if (n < 3)
        return 1;
    u8 cmd = rq[2];
    u32 r = 4;
    rp[0] = rq[0];
    rp[1] = rq[1];
    rp[2] = cmd | 0x80;
    rp[3] = 0;
    if (!drive_ok() || S7_LOCKED) {                          /* (no +Drive, or ERASE MOD DATA under way) */
        s7_rx_on = 0;
        rp[3] = 4;
    } else if (cmd == 1) {                                     /* INFO */
        s7_put32(rp + r, S7_PROTO); r += 4;
        s7_put32(rp + r, state()); r += 4;
        s7_put32(rp + r, s7_next); r += 4;
        s7_put32(rp + r, S7_STORED_LEN); r += 4;
        s7_put32(rp + r, S7_STORED_CRC); r += 4;
        s7_put32(rp + r, S7_HDR); r += 4;
    } else if (cmd == 2) {                                     /* BEGIN */
        s7_rx_on = 0;
        s7_next = 0;
        if (n < 11 || s7_get32(rq + 3) != S7_STORED_LEN || s7_get32(rq + 7) != S7_STORED_CRC)
            rp[3] = 1;
        else if (header_put(0))
            rp[3] = 3;
        else
            s7_rx_on = 1;
    } else if (cmd == 3) {                                     /* WRITE */
        s7_put32(rp + r, do_write(rq, n, &rp[3])); r += 4;
    } else if (cmd == 4) {                                     /* END */
        int fail;
        u32 crc = 0;
        if (!s7_rx_on || s7_next != S7_STORED_LEN)
            rp[3] = 1;
        else if (crc = read_back(&fail), fail)
            rp[3] = 3;
        else if (crc != S7_STORED_CRC)
            rp[3] = 3;
        else if (header_put(1))
            rp[3] = 3;
        s7_rx_on = 0;
        s7_put32(rp + r, crc); r += 4;
    } else if (cmd == 5) {                                     /* FORGET */
        s7_rx_on = 0;
        s7_next = 0;
        if (header_put(0))
            rp[3] = 3;
    } else {
        rp[3] = 2;
    }
    for (int k = 0; k < 6; k++)
        tx[k] = s7_sx[k];
    u32 m = 6 + pack7(rp, r, tx + 6);
    tx[m++] = 0xF7;
    S7_SEND(tx, m);
    return 1;
}
