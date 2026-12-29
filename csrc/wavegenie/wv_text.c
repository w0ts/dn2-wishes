/* Waverider's value texts on the DN2's wide-machine page (2.2): the ColdFire module of the waverid lamp (kind 3,
 * dnfw.waverider.cflamp; built by dnfw.wavegenie.lamp, which writes wv_text_gen.h beside a copy of this file). It takes
 * the shared hook HOOK_WIDE_TEXT (csrc/rift/page.c wide_formats, cfmods.c cf_ask): asked (word, -1, -1, 0) it claims
 * Waverider's machine (WV_WORD: the lamp's owner 0x2008, machine 0); asked (word, j, value, text) for knob J of its
 * description (page order) it writes TUNE (OSC 1) and DETN (OSC 2) in semitones, as the genie reads them
 * (dnfw.wavegenie.genie _semis: the word / 256 - 64), and answers 0 for every other knob (TBL and MOVE then read as their
 * choice's names, the rest as numbers). Another machine's word: 0, so the next taker on the chain is asked.
 *
 * A whole semitone reads "+12", "-5", "0"; a word with a fine part (its low byte) reads in tenths, rounded: "+0.5".
 * It reaches nothing of the base. */

#include "wv_text_gen.h"                        /* WV_WORD, WV_J_TUNE, WV_J_DETN */

#define WV_ZERO 0x4000                          /* the word of 0 semitones: 64 x 256 */
#ifndef WV_OUT                                  /* (test_wavegenie builds it on a 64-bit host: its own buffer) */
#define WV_OUT(o) ((char *)(unsigned long)(o))  /* the text buffer's address, as the base passes it */
#endif

static int put_digits(char *b, int v)           /* 0..999 (a word past the knob's 127: up to 192 semitones) */
{
    int n = 0;
    if (v >= 100)
        b[n++] = (char)('0' + v / 100), v %= 100;
    if (n || v >= 10)
        b[n++] = (char)('0' + v / 10);
    b[n++] = (char)('0' + v % 10);
    return n;
}

static void semis(char *b, int w)               /* the word W (0..0xFFFF) -> its semitones' text, 6 characters at most */
{
    int d = (w & 0xFFFF) - WV_ZERO, a = d < 0 ? -d : d, n = 0;
    if (d)
        b[n++] = d < 0 ? '-' : '+';
    if (!(a & 0xFF)) {
        n += put_digits(b + n, a >> 8);
    } else {
        int t = (a * 10 + 128) >> 8;            /* tenths, rounded */
        n += put_digits(b + n, t / 10);
        b[n++] = '.';
        b[n++] = (char)('0' + t % 10);
    }
    b[n] = 0;
}

int wv_text(int word, int j, int w, int out)
{
    if ((unsigned)word != WV_WORD)
        return 0;
    if (j < 0)
        return 1;                               /* the claim: this machine's texts are ours */
    if (j != WV_J_TUNE && j != WV_J_DETN)
        return 0;
    semis(WV_OUT(out), w);
    return 1;
}
