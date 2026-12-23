/* A sound cleared or INIT (2026-12-18; docs/design/system/wishes-record.md, "How a sound keeps its record"): entered in
 * place of stock's sound initialiser 0x400e7eb0 (items.S, with the kit's and the pattern's). */
#include "wish.h"

/* what stays through an INIT that keeps the track's machine (stock's passes the sound's own type back in): the fields
 * that belong to the machine or to the track, not to the sound's values. Stock keeps the machine, the inserts and
 * VOICES too, so the missing lamps' names and the VOICES the one-voice rule put aside are still needed. A sound that waits
 * for a lamp that is not in is on WT_UNKNOWN: which machine it is stands in its record alone, so that stays too (wide.c) */
static const u16 INIT_KEEPS[] = {WT_VOICES_WAS, WT_GENIE, WT_INSG};
#define N_KEEPS (sizeof INIT_KEEPS / sizeof INIT_KEEPS[0])

void wish_sound_body(u32 sound, u32 name, u32 type, u32 filter);        /* stock's initialiser */

void wish_sound_init(u32 sound, u32 name, u32 type, u32 filter)
{
    u8 kept[N_KEEPS][LM_FIELD];
    int len[N_KEEPS];
    u32 k, byte = 0, word;
    int same = wish_n && sound && type != 0xFFFFFFFFu && WISH_LIVE_TYPE(sound) == (u8)type;

    word = same ? wish_wide_waits(sound, &byte) : 0u;
    for (k = 0; k < N_KEEPS; k++)
        len[k] = same ? wish_get(sound, INIT_KEEPS[k], kept[k], LM_FIELD) : -1;
    wish_sound_body(sound, name, type, filter);
    wish_clear(sound, 1163u);
    wish_wide_keep(sound, byte, word);
    for (k = 0; k < N_KEEPS; k++)
        if (len[k] > 0 && len[k] <= (int)LM_FIELD)
            wish_put(sound, INIT_KEEPS[k], kept[k], (u32)len[k]);
}
