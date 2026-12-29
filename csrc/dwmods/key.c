/* SPDX-License-Identifier: GPL-3.0-or-later */
/* What the Deja vu waves and the TM arp share (Digiwerk's, dw2.h): the random source and the track's key. */
#include "dw2.h"

/* xorshift32; a state of 0 is seeded from SALT and the frame clock (so another sequence after each power-on); a test
 * sets the state beforehand for a fixed one. Digiwerk's rnd(), its A and its arp each with their own state. */
u32 dw2_rnd(u32 *state, u32 salt)
{
    u32 x = *state;

    if (!x) {
        x = salt ^ DW2_CLOCK;
        if (!x)
            x = salt;
    }
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *state = x;
    return x;
}

/* -> track T's scale as classes counted from its root (bit c: class c; all twelve for Chromatic, MODE CHORD MEMORY
 * or no pattern), the root (0..11) at *ROOT. KEYBOARD SETUP's fields in the pattern playing: the track's at
 * + 0x6a5 t + 0x492 (SCALE) / 0x493 (MODE) / 0x494 (ROOT), the pattern's at + 0x1dd40 + 0x1d / 0x1e / 0x1f; the
 * per-track byte + 0x1dd40 + 0x21 picks each from the track (bit 0 MODE, bit 1 ROOT, bit 2 SCALE). A scale: -1
 * Chromatic, 0..34 a row of the stock table. Digiwerk arp-modes 0.4's tm_scale (research findings of
 * dn2_firmware_explore, angellinares); lfo-dejavu 0.2's KEY read the root with the scale (bit 2): the 0.4 reading here
 * for both. */
int dw2_key(int t, int *root)
{
    const u8 *p = DW2_PLAYING;
    const u8 *tr, *hd;
    int sc, rt, md, sw, i, m = 0;

    *root = 0;
    if (!p)
        return DW2_ALL12;
    tr = p + 0x6a5 * (t & 15);
    hd = p + 0x1dd40;
    sw = hd[0x21];
    sc = (signed char)(sw & 4 ? tr[0x492] : hd[0x1d]);
    rt = (signed char)(sw & 2 ? tr[0x494] : hd[0x1f]);
    md = (signed char)(sw & 1 ? tr[0x493] : hd[0x1e]);
    rt %= 12;
    if (rt < 0)
        rt += 12;
    *root = rt;
    if (sc < 0 || sc > 34 || md == 5)
        return DW2_ALL12;
    for (i = 0; i < 8; i++) {
        int n = (int)DW2_SCALES[8 * sc + i];
        if (n < 0)
            break;
        m |= 1 << (n % 12);
    }
    return m ? m : DW2_ALL12;
}
