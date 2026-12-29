/* 2.0 stage 3 item 3 (docs/design/dsp-load/plugins.md 3.2, kind 2): the insert genies' ColdFire side. An insert type the
 * base runs as a genie (dnfw.inserts.design.GENIE, INS_GENIE_MASK) has no description in the base: its name, its six
 * labels, defaults, routes, switches and what a swap holds come from a lamp's kind 2 entry, which csrc/sampler/lamps.c
 * took at power-on (smp_lamps_desc; dnfw.waverider.lampdesc writes it). With no lamp the type is not listed (INSERT SEL,
 * M.SEL, the FX swaps), and a slot that holds it is kept byte for byte, sent as OFF and shown "?" (the User's rulings,
 * 2026-12-13). The description's layout: lampdesc's head comment. */

typedef unsigned int u32;
typedef unsigned char u8;

#if !defined(INS_GENIE_MASK) || !defined(INS_GDESC_MASK) || !defined(INS_DESC_BYTES) || !defined(INS_JUNO_KEY) \
    || !defined(A2F_GENIE_MASK) || !defined(A2F_FILT_KEY) || !defined(F2_GENIE_KEY) || !defined(INS_FDN8_KEY) \
    || !defined(INS_XDLY_KEY) || !defined(INS_CMP3_KEY)
#error "the constants are passed by the build (dnfw.waverider.cpage)"
#endif

#define DESC_BYTES INS_DESC_BYTES
#define TYPES_MAX 32

extern u8 smp_lamps_desc[][DESC_BYTES];
extern u32 smp_lamps_ndesc;

int ins_genie(int y)                            /* type Y is a genie of this base (its description only from a lamp) */
{
    return y >= 0 && y < TYPES_MAX && (INS_GENIE_MASK >> y & 1u);
}

/* (2.0 stage 4, plugins.md 10.4: the User's "presence only", 2026-12-15) a genie whose page, labels, defaults, routes and
 * swap holds come from its description (INS_GDESC_MASK: RECT, FLNG, FILT). The other genies keep all that in the base
 * (ins.c's tables); their description only says the lamp is in (listed, sent, named and drawn as before) */
int ins_gfull(int y)
{
    return ins_genie(y) && (INS_GDESC_MASK >> y & 1u);
}

const u8 *ins_gdesc(int y)                      /* genie type Y's description, or 0 (no lamp gave one) */
{
    if (!ins_genie(y))
        return 0;
    for (u32 k = 0; k < smp_lamps_ndesc; k++)
        if (smp_lamps_desc[k][4] == 1u && smp_lamps_desc[k][5] == (u8)y)   /* (item 7) an insert's, class 1 */
            return smp_lamps_desc[k];
    return 0;
}

const char *ins_gname(int y)                    /* its name (4 characters at most), "?" with no description */
{
    static char names[TYPES_MAX][5];
    const u8 *d = ins_gdesc(y);
    if (!d)
        return "?";
    for (int k = 0; k < 4; k++)
        names[y][k] = (char)d[8 + k];
    names[y][4] = 0;
    return names[y];
}

const char *ins_glabel(int y, int k)            /* place K's label (lamps.c: ended by a zero), "" with no description */
{
    const u8 *d = ins_gdesc(y);
    return d && k >= 0 && k < 6 ? (const char *)d + 12 + 6 * k : "";
}

int ins_gfield(int y, int k)                    /* (item 6) place K's stored field (the place map), K with no description */
{
    const u8 *d = ins_gdesc(y);
    return d && k >= 0 && k < 6 ? (int)d[66 + k] : k;
}

u32 ins_gdefault(int y, int k)                  /* field K's default, 0 with no description */
{
    const u8 *d = ins_gdesc(y);
    return d && k >= 0 && k < 6 ? d[48 + k] : 0u;
}

u32 ins_groute(int y)                           /* the stored fields a route may move (bit k: field k) */
{
    const u8 *d = ins_gdesc(y);
    return d ? d[6] : 0u;
}

u32 ins_gswitch(int y)                          /* the places that are switches (bit k: place k, 0 / 127) */
{
    const u8 *d = ins_gdesc(y);
    return d ? d[7] : 0u;
}

u32 ins_ghold(int y, int i)                     /* what a swap holds on K(I + 1) (I 1..5), 0xFF its default */
{
    const u8 *d = ins_gdesc(y);
    return d && i >= 0 && i < 6 ? d[54 + i] : 0xFFu;
}

int ins_gmix_always(int y)                      /* a swap's MIX: 1 always 127, 0 by its amount */
{
    const u8 *d = ins_gdesc(y);
    return d ? d[60] : 0;
}

const u8 *ins_gicon(int y)                      /* its icon (5 rows of 7 bits, as msel_fx_icon's), 0 with no description */
{
    const u8 *d = ins_gdesc(y);
    return d ? d + 61 : 0;
}

#define KIT_P (*(volatile u32 *)0x800052A0u)  /* the kit; track t's sound at + 52 + 1163 t, its filter type at + 0xDF */
extern u8 f2_type[16];                          /* (csrc/filter2/f2.c) track t's FILTER 2 TYPE: 0 OFF, 1..11 filter 1's */

/* (2.0 stage 2, lou.c want_all) whether track T wants the filter genie KEY (dnfw.waverider.lou FILT_KEY + a filter type).
 * (stage 4 family 4) an A2 model (A2F_GENIE_MASK: the filter types 7..11 whose model is a genie, dnfw.waverider.loader
 * FILT_UNITS) is wanted by a track whose filter 1 type is that type, or whose FILTER 2 TYPE is (FILTER 2's ANALOG types
 * run a2f.asm's models: the same units). Not LIVE, the slot passes unfiltered (the User's default).
 * (family 5) FILTER 2's unit (F2_GENIE_KEY, dnfw.waverider.lou F2_KEY; 0: built in) is wanted by a track whose FILTER 2
 * TYPE is not OFF. Not LIVE, FILTER 2 does nothing (the chain is stock's) */
int fxg_wants_track(int t, u32 key)
{
    u32 y = key - A2F_FILT_KEY, kit = KIT_P;
    if (F2_GENIE_KEY != 0u && key == F2_GENIE_KEY)
        return t >= 0 && t <= 15 && f2_type[t] != 0;
    if (t < 0 || t > 15 || y > 31u || !(A2F_GENIE_MASK >> y & 1u))
        return 0;
    if (f2_type[t] == y)
        return 1;
    return kit && (u32)(int)*(volatile signed char *)(kit + 52u + 1163u * (u32)t + 0xDFu) == y;
}

extern int fxp_chorus_type(void);              /* (csrc/fxpage/fxp.c) 1 when the chorus send's TYPE is JUNO */

/* (stage 4 family 6) the send TYPE words of the frame the DSP gets (csrc/fdn8/ui.c, csrc/xdly/ui.c FRAME_TYPE): the Reverb
 * page's 0 FDN8, 0x200 LONG, else stock; the Delay page's 0 XDLY, else stock */
#define REV_TYPE (*(volatile unsigned short *)0x80006888u)
#define DLY_TYPE (*(volatile unsigned short *)0x80006878u)

/* (stage 4 family 2) the chorus send's TYPE JUNO wants JUNO's unit (INS_JUNO_KEY: its genie key, 0 when JUNO is built
 * in); not LIVE, the send plays the stock chorus (jsend). (family 6) the reverb send's TYPE FDN8 or LONG wants FDN8's, the
 * delay send's XDLY wants XDLY's (INS_FDN8_KEY, INS_XDLY_KEY: the bus inserts' units too); not LIVE, stock's reverb, delay */
extern int cmp3_on(void);                       /* (csrc/cmp3/cmp3.c) CMP3's module is in and the master's TYPE is CMP3 */

int fxg_wants_global(u32 key)
{
    if (INS_CMP3_KEY != 0u && key == INS_CMP3_KEY)
        return cmp3_on();                       /* (2.2.0) CMP3's unit; not LIVE, the master's stock compressor */
    if (INS_JUNO_KEY != 0u && key == INS_JUNO_KEY)
        return fxp_chorus_type() == 1;
    if (!KIT_P)                                 /* (no kit yet: the frame's words say nothing) */
        return 0;
    if (INS_FDN8_KEY != 0u && key == INS_FDN8_KEY) {
        u32 y = REV_TYPE;
        return y == 0u || y == 0x200u;
    }
    return INS_XDLY_KEY != 0u && key == INS_XDLY_KEY && DLY_TYPE == 0u;
}

/* (lou.c plan_due, 2026-12-17: plan on change) all that fxg_wants_track reads of track T, in one word: when it is the same
 * as at the last plan, fxg_wants_track answers every key as it did then */
u32 fxg_track_word(int t)
{
    u32 kit = KIT_P;
    if (t < 0 || t > 15)
        return 0;
    return (u32)f2_type[t] | (kit ? (u32)*(volatile unsigned char *)(kit + 52u + 1163u * (u32)t + 0xDFu) : 0x100u) << 8;
}

/* (lou.c plan_due) all that fxg_wants_global decides on, in one word: the answer for each of its keys */
u32 fxg_global_word(void)
{
    u32 w = fxp_chorus_type() == 1 ? 1u : 0u;
    if (KIT_P) {
        u32 y = REV_TYPE;
        w |= (y == 0u || y == 0x200u ? 2u : 0u) | (DLY_TYPE == 0u ? 4u : 0u) | 8u;
    }
    return w | (INS_CMP3_KEY != 0u && cmp3_on() ? 16u : 0u);
}
