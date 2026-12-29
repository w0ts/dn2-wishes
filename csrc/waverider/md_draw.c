/* PERC's pages drawn as the Machinedrum's main screen (docs/design/md-mnm/md.md, "The page", v0.20; v0.44 laid out as
 * the DN2's own SYN pages, md_util.h). (2.2.0, POOL22) The md lamp's ColdFire module (dnfw.waverider.cfparts): page.c
 * calls md_page_draw through its trampoline; without the lamp (or without the MD's fonts at MDUI_LOAD) it answers 0
 * and page.c draws the page as before. */
#include "wr_gen.h"
#include "widgets.h"                   /* 2026-11-09: stock's own widgets (docs/design/ui/widgets.md) */

#include "md_util.h"

static int text_w(int font, const char *s, int n)
{
    int w = 0;
    for (int k = 0; k < n && s[k]; k++)
        w += glyph(font, (u8)s[k])[0] + 1;
    return w;
}

/* PAGE 0: the machine's first seven, TYPE; PAGE 1: AMD AMF EQF EQG / FLTF FLTW FLTQ, the machine's eighth
 * (2026-11-11, the User: the engine on page 1 knob H on every machine with engines) */
int md_page_draw(void *view, void *c, int page, int type)
{
    if (!ok() || page < 0 || page > 1 || type < 0 || type >= PERC_N)
        return 0;
    const u8 *mach = MDUI + MDUI_MACH + MDUI_MACH_BYTES * type;
    u32 mnib = (u32)mach[0] << 24 | (u32)mach[1] << 16 | (u32)mach[2] << 8 | mach[3], nib = mnib;
    if (page == 1)
        nib = MD_FX_NIBBLES;
    nib = (nib & ~15u) | (page == 0 ? 1u : (mnib & 15u));   /* H: TYPE always; the eighth where the machine has it */
    fill(c, 0, 0, 127, 53, 0);
    for (int s = 0; s < 8; s++) {
        int n = nib >> (28 - 4 * s) & 15, x0 = wg_x(s), base = wg_y(s);
        u32 id = wr_ids[page][s];
        if (!(n & 1) || !id)
            continue;
        const char *name = NAME_SHORT_OF(id);
        char vb[8];
        extern int smp_values_held(void);
        if (smp_values_held() && id != PERC_TYPE_ID) {     /* v0.35: SYN held: the value (O14) */
            fmt_int(vb, knob(view, id), 0);
            name = vb;
        }
        wg_label(c, s, name);
        if (id == PERC_TYPE_ID) {                       /* TYPE: the machine, not a knob */
            const char *syn = (const char *)mach + 4, *m = (const char *)mach + 7;
            WG_RECT(c, x0, base + 7, x0 + 18, base + 23, 1);
            TEXT(c, FONT, x0 + 9, base + 16, CENTRED, "%.3s", syn);
            text(c, SYM, x0 + (19 - text_w(SYM, m, 2)) / 2, base + 9, m, 2, 1);
        } else {
            wg_knob(c, s, knob(view, id));              /* 2026-11-09: stock's knob */
        }
        mv_cell(c, x0, base, id);                       /* 2026-11-12: the heard value's line (csrc/modulation) */
        if (id == PERC_TYPE_ID)                         /* (2026-11-20) a machine swap: read at the note's start only */
            mxp_note(id);                               /* (the routes popup says PER NOTE, csrc/matrix/routes_pop.c) */
        if (locked(view, id))                           /* v0.27: p-locked, as stock lights it */
            wg_lit(c, s);
    }
    extern int mg_md_missing(void);                 /* (2.0 stage 4) csrc/msel/mgenie.c: no md lamp -> "?" */
    left_panel(view, c, mg_md_missing() ? "?" : (const char *)mach + 4);
    return 1;
}
