/* THRU's ColdFire part (2.2): the thru lamp's kind 3 module (dnfw.waverider.cflamp; built by dnfw.thru.lamp, which writes
 * th_frame_gen.h beside a copy of this file). It takes one hook, HOOK_FRAME: every frame, in the audio interrupt, after
 * stock's copy and MUTE SRC's fade (csrc/sampler/rectrig.c ms_frame), with the frame about to go to the DSP.
 *
 * For each THRU track (its sound's type a wide machine whose word is THRU's, TH_WORD) whose voice is the one that took the
 * track's last note (the voice the DSP side plays: dnfw.thru.genie owner), its knobs are read from that voice's frame
 * words (p-locks and modulation in them): SRC, MIX, LAYR. When SRC is another track S that is not THRU itself:
 *
 * - MIX's other half: every voice of S has the frame's LEVEL and its three FX sends times (127 - MIX) / 127, faded TH_STEP
 *   a frame (MUTE SRC's MS_STEP) toward it; MIX 127 takes S out of the mix (heard through THRU alone), MIX 0 leaves it.
 *   The DSP side's tap (the track's block after its amp, before LEVEL, pan and sends) is not touched: THRU still hears S.
 * - LAYR ON, the layering: a note-on of S opens THRU's voice in the same frame (its note-on bit), and S's note-off closes
 *   it when the opening was ours; a note-on of THRU's own track opens S's last voice the same way. So a trig on either
 *   track plays both, the source's arpeggiator included (its notes are note-ons of S).
 *
 * It reaches the base's smp_wide_word (lamps.c: a type byte's wide machine) and stock 1.12's RAM words below. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#include "th_frame_gen.h"   /* TH_WORD, TH_NSRC, TH_SLOT_SRC, TH_SLOT_MIX, TH_SLOT_LAYR, TH_KIT, TH_VT, TH_WIDE_FIRST/_N */


u32 smp_wide_word(u32 type);

#ifndef TH_FRAME_OF                                 /* (test/thru_frame_host.c: its own frame, a 64-bit host's pointer) */
#define TH_FRAME_OF(x) ((volatile u16 *)(unsigned long)(x))
#endif

#define TH_NOTE_ON 17u                              /* the frame's u16 words: byte 34, note-on bit v */
#define TH_NOTE_OFF 18u                             /* byte 36, note-off bit v */
#define TH_LEVEL(v) (58u + (v))                     /* byte 116 + 2 v */
#define TH_SLOT(v, s) (84u + (s) + 73u * (v))       /* byte 168 + 2 s + 146 v */
#define TH_STRIDE 1163u                             /* a sound in the kit: + 52 + 1163 t, its live type at + 0xDE */
#define TH_TYPE (52u + 0xDEu)
#define TH_STEP 8u                                  /* of 256, a frame (MUTE SRC's MS_STEP) */
#define TH_NONE 0xFFu

static u8 th_last[16];     /* track t's voice of its last note-on + 1 (0: none yet) */
static u8 th_ours[16];     /* voice v: its open note was opened by the layering */
static u16 th_att[16];     /* voice v: 256 - its gain (0: as stock sent it) */
static u8 th_att_t[16];    /* voice v: the track its gain was for, + 1 */
u32 th_frames;             /* frames seen (the gate reads it) */
u32 th_thru_mask;          /* the THRU tracks at the last frame */
u32 th_on_added, th_off_added;    /* the note bits the last frame added */

static u32 knob(volatile u16 *f, u32 v, u32 slot)  /* the voice's knob k, 0..127 */
{
    u32 k = f[TH_SLOT(v, slot)] >> 8;
    return k > 127u ? 127u : k;
}

static u8 th_vt[16];       /* this frame: voice v's track (TH_VT, read once a frame), 16 none */
static u16 th_tv[16];      /* this frame: track t's voices, a bit a voice */

static void tracks_of_voices(void)                  /* th_vt, th_tv from stock's voice -> track words, once a frame */
{
    for (u32 t = 0; t < 16u; t++)
        th_tv[t] = 0;
    for (u32 v = 0; v < 16u; v++) {
        u32 t = TH_VT[v];
        th_vt[v] = (u8)(t < 16u ? t : 16u);
        if (t < 16u)
            th_tv[t] |= (u16)(1u << v);
    }
}

static int voice_of(u32 t)                          /* track T's last voice, still T's, else -1 */
{
    int v = (int)th_last[t] - 1;
    return v >= 0 && th_vt[v] == t ? v : -1;
}

static u32 thru_tracks(void)
{
    const u8 *kit = TH_KIT;
    u32 m = 0;
    if (!kit)
        return 0;
    for (u32 t = 0; t < 16u; t++) {
        u32 ty = kit[TH_TYPE + TH_STRIDE * t];
        if (ty - TH_WIDE_FIRST < TH_WIDE_N && smp_wide_word(ty) == TH_WORD)
            m |= 1u << t;
    }
    return m;
}

/* the layering between THRU track T (its voice V) and its source S, from stock's bits ON / OFF; *ADD_ON, *ADD_OFF grow */
static void layer(u32 t, u32 v, u32 s, u32 on, u32 off, u32 *add_on, u32 *add_off)
{
    u32 sv = th_tv[s], tv = th_tv[t];
    int s_last = voice_of(s);
    if (on & (1u << v))
        th_ours[v] = 0;                             /* THRU's own note */
    if ((on & sv) && !(on & (1u << v))) {
        *add_on |= 1u << v;                         /* the source plays: THRU opens with it */
        th_ours[v] = 1;
    }
    if ((off & sv) && th_ours[v] && !((on | *add_on) & (1u << v))) {
        *add_off |= 1u << v;
        th_ours[v] = 0;
    }
    if (s_last >= 0) {
        u32 b = 1u << (u32)s_last;
        if ((on & tv) && !(on & sv)) {
            *add_on |= b;                           /* THRU's own trig: the source plays too */
            th_ours[s_last] = 1;
        } else if (on & b)
            th_ours[s_last] = 0;
        if ((off & tv) && th_ours[s_last] && !((on | *add_on) & b)) {
            *add_off |= b;
            th_ours[s_last] = 0;
        }
    }
}

static void fade(volatile u16 *f, const u16 *target)   /* each voice's gain toward its track's TARGET (256 - gain) */
{
    for (u32 v = 0; v < 16u; v++) {
        u32 t = th_vt[v];
        u32 want = t < 16u ? target[t] : 0u, a = th_att[v];
        if (th_att_t[v] != (u8)(t + 1u)) {          /* the voice now plays another track: no fade over */
            th_att_t[v] = (u8)(t + 1u);
            a = want;
        } else if (a < want)
            a = a + TH_STEP < want ? a + TH_STEP : want;
        else if (a > want)
            a = a > want + TH_STEP ? a - TH_STEP : want;
        th_att[v] = (u16)a;
        if (!a)
            continue;
        u32 g = 256u - a;
        f[TH_LEVEL(v)] = (u16)((f[TH_LEVEL(v)] * g) >> 8);
        for (u32 s = 86u; s <= 88u; s++)
            f[TH_SLOT(v, s)] = (u16)((f[TH_SLOT(v, s)] * g) >> 8);
    }
}

int th_frame(int fp, int b, int c, int d)
{
    (void)b, (void)c, (void)d;
    volatile u16 *f = TH_FRAME_OF(fp);
    u32 on = f[TH_NOTE_ON], off = f[TH_NOTE_OFF], add_on = 0, add_off = 0;
    u16 target[16];
    th_frames++;
    tracks_of_voices();
    for (u32 v = 0; v < 16u; v++) {
        u32 t = th_vt[v];
        if ((on >> v & 1u) && t < 16u)
            th_last[t] = (u8)(v + 1u);
    }
    for (u32 t = 0; t < 16u; t++)
        target[t] = 0;
    u32 thru = thru_tracks();
    th_thru_mask = thru;
    for (u32 t = 0; thru && t < 16u; t++) {
        int vv = (thru >> t & 1u) ? voice_of(t) : -1;
        if (vv < 0)
            continue;
        u32 v = (u32)vv;
        u32 src = (knob(f, v, TH_SLOT_SRC) * TH_NSRC) >> 7;
        if (src < 1u || src > 16u)
            continue;                               /* OFF, IN: no track to take down or layer */
        u32 s = src - 1u;
        if (s == t || (thru >> s & 1u))
            continue;                               /* refused (the DSP side plays silence) */
        u32 a = ((127u - knob(f, v, TH_SLOT_MIX)) << 8) / 127u;
        a = 256u - a;
        if (a > target[s])
            target[s] = (u16)a;                     /* (two THRUs on one source: the deeper cut) */
        if ((knob(f, v, TH_SLOT_LAYR) * 2u) >> 7)
            layer(t, v, s, on, off, &add_on, &add_off);
    }
    if (add_on)
        f[TH_NOTE_ON] = (u16)(on | add_on);
    if (add_off)
        f[TH_NOTE_OFF] = (u16)(off | add_off);
    th_on_added = add_on;
    th_off_added = add_off;
    fade(f, target);
    return 0;
}
