/* Voyce's value texts on the DN2's wide-machine page (2.2): the ColdFire module of the voyce lamp (kind 3,
 * dnfw.waverider.cflamp; built by dnfw.voyce.lamp, which writes vy_text_gen.h beside a copy of this file). It takes one
 * hook, HOOK_WIDE_TEXT (csrc/rift/page.c wide_formats): asked (word, -1, -1, 0) it claims Voyce's machine (VY_WORD: the
 * lamp's owner 0x2007, machine 0); asked (word, j, value, text) for knob J of its description (page order) it writes
 * SYL as the syllable's name in the track's voice and PTCH in semitones and tenths, and answers 0 for every other knob
 * (VOICE then reads as its choice's name, the rest as numbers 0..127).
 *
 * From Voyce's own page code (github.com/shhimhuntingrabbits/digivoice-voyce f5f3f61, engine/voyce/cf/vy_page.c,
 * AGPL-3.0-or-later): coarse(), tenths() and the syllable lists of vy_pages.py (vy_page_gen.h's vy_syl, vy_count), put
 * on this base's page: the voice is read from the track's sound word of slot 25 with the genie's rule
 * (dnfw.voyce.genie: k = min(word >> 8, 127), voice = min((k * 6) >> 7, 5)), not from Voyce's own 1.11 record.
 * It reaches nothing of the base but two words of stock 1.12's RAM (VY_KIT, VY_TRACK: csrc/rift/page.c KIT, UI_TRACK) */

typedef unsigned char u8;

#include "vy_text_gen.h"                        /* VY_WORD, VY_J_SYL, VY_J_PTCH, VY_KIT, VY_TRACK, vy_syl, vy_count */

#define VY_STRIDE 1163u                         /* a sound in the kit: + 52 + 1163 t */
#define VY_VALUES 20u                           /* its value words: + 20 + 2 slot, big-endian */
#define VY_VOICE_SLOT 25u

static int coarse(int w, int hi)                /* a record's word -> its value, at most HI */
{
    int c = (w & 0xFFFF) >> 8;
    return c > hi ? hi : c;
}

static int tenths(int w)                        /* PTCH: 64 is 0, 15/8 tenths a step, rounded */
{
    int c = (((w & 0xFFFF) >> 8) - 64) * 15;
    return c < 0 ? -((4 - c) >> 3) : (c + 4) >> 3;
}

static int voice_now(void)                      /* the active track's voice (its sound may sit at an odd address) */
{
    const u8 *kit = *(const u8 *const volatile *)VY_KIT;
    u8 t = *(const volatile u8 *)VY_TRACK;
    if (!kit || t > 15u)
        return 0;
    const u8 *v = kit + 52u + VY_STRIDE * t + VY_VALUES + 2u * VY_VOICE_SLOT;
    int k = v[0] > 127 ? 127 : v[0];            /* (the word's high byte: word >> 8) */
    int o = (k * VY_VOICES) >> 7;
    return o > VY_VOICES - 1 ? VY_VOICES - 1 : o;
}

static int put_digits(char *b, int v)           /* 0..99 */
{
    int n = 0;
    if (v >= 10)
        b[n++] = (char)('0' + v / 10);
    b[n++] = (char)('0' + v % 10);
    return n;
}

int vy_text(int word, int j, int w, int out)
{
    if ((unsigned)word != VY_WORD)
        return 0;
    if (j < 0)
        return 1;                               /* the claim: this machine's texts are ours */
    char *b = (char *)(unsigned long)out;
    if (j == VY_J_SYL) {
        int v = voice_now();
        const char *s = vy_syl[v][coarse(w, vy_count[v] - 1)];
        int n = 0;
        for (; n < 7 && s[n]; n++)
            b[n] = s[n];
        b[n] = 0;
        return 1;
    }
    if (j == VY_J_PTCH) {
        int t = tenths(w), a = t < 0 ? -t : t, n = 0;
        if (t < 0)
            b[n++] = '-';
        n += put_digits(b + n, a / 10);
        b[n++] = '.';
        b[n++] = (char)('0' + a % 10);
        b[n] = 0;
        return 1;
    }
    return 0;
}
