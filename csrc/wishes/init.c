/* A sound cleared or INIT (2026-12-18; docs/design/system/wishes-record.md, "How a sound keeps its record"): entered in
 * place of stock's sound initialiser 0x400e7eb0 (items.S, with the kit's and the pattern's). */
#include "wish.h"

#ifndef WISH_MEM
#define WISH_MEM(a) ((const volatile u8 *)(a))  /* stock's RAM (the host tests map it) */
#endif

/* what stays through an INIT that keeps the track's machine (stock's passes the sound's own type back in): the fields
 * that belong to the machine or to the track, not to the sound's values. Stock keeps the machine and VOICES too, so
 * the VOICES the one-voice rule put aside are still needed */
static const u16 INIT_KEEPS[] = {WT_VOICES_WAS};
#define KEEP_BYTES 2u
#define N_KEEPS (sizeof INIT_KEEPS / sizeof INIT_KEEPS[0])

void wish_sound_body(u32 sound, u32 name, u32 type, u32 filter);        /* stock's initialiser */

void wish_sound_init(u32 sound, u32 name, u32 type, u32 filter)
{
    u8 kept[N_KEEPS][KEEP_BYTES];
    int len[N_KEEPS];
    u32 k;
    int same = wish_n && sound && type != 0xFFFFFFFFu && *WISH_MEM(sound + 0xDEu) == (u8)type;

    for (k = 0; k < N_KEEPS; k++)
        len[k] = same ? wish_get(sound, INIT_KEEPS[k], kept[k], KEEP_BYTES) : -1;
    wish_sound_body(sound, name, type, filter);
    wish_clear(sound, 1163u);
    for (k = 0; k < N_KEEPS; k++)
        if (len[k] > 0 && len[k] <= (int)KEEP_BYTES)
            wish_put(sound, INIT_KEEPS[k], kept[k], (u32)len[k]);
}
