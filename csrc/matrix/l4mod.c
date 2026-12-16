/* LFO 4 is the 4th page of the MOD key (the User, 2026-12-08: "a 4th page of the MOD key's pages, added dynamically: the
 * page exists only for a track whose LFO 4 is on; on that page, a track switch to a track without it goes to LFO 1's
 * page"). OS 1.12; the measurements: scratch/lfo4-modpage-design.md.
 *
 * Stock's MOD key is ONE view (class 0x40205ACC, the sound tracks' LFO pages; a second of the class, never shown to a
 * sound track, holds the MIDI tracks' two). Its pages are a vector of view ids (+0x7C begin, +0x80 end, +0x84 capacity
 * end: {4, 5, 6}), its page the index +0x90. Stock's page-key handler (0x40068080), the arrows, the title "MOD (n/3)"
 * and the page dots all read that vector's length, and every index change goes through set_page (0x40063ADE: clamp to
 * the count, store +0x90, the view's vtable +80). So for a track whose LFO 4 is on (env2_page.c env2_lfo4) the vector
 * is ours, {4, 5, 6, 6} (the 4th entry draws LFO3's page under ours, which is drawn over it: env2_page.c env2_draw),
 * and stock does the stepping, the wrap, the numbering and the dots; any other track has stock's own three pointers
 * back. A track switch writes nothing of the index in stock (measured): the poll sets it to 0 when the page it stands
 * on goes away. Nothing is freed or allocated: the stock vector's block is only left and taken back.
 *
 * The view is found when it is first up (ins_view_of: the screen's views; the MIDI view has 0x23 as its first id and
 * is never taken) and kept: both views exist from the UI's start (measured), and every use checks the class word and
 * the vector's shape again. Not on screen, only the pointers (and an index 3 -> 0) are written; on screen, stock's
 * set_page runs, for the title and the dots (the same index when only the count moved). */
typedef unsigned int u32;
typedef unsigned char u8;

#define D_ __attribute__((section(".data")))
#define MOD_VT   0x40205ACCu
#define SET_PAGE ((void (*)(u32, u32))0x40063ADEu)      /* (view, index): stock's set_page (clamps; the vtable +80 hook) */
#define V_BEG    0x7Cu
#define V_END    0x80u
#define V_CAP    0x84u
#define V_PAGE   0x90u
#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)
#define ID_FIRST 4u                                     /* the sound tracks' view: its first page id */

#define W(a) (*(volatile u32 *)(a))

extern u32 ins_view_of(u32 cls);                        /* csrc/inserts/ins.c: the screen's view of a class, 0 */
extern int env2_lfo4(u32 t);                            /* env2_page.c: track T's LFO 4 is on */
extern void ins_say(const char *text, int slide);       /* csrc/inserts/ins.c: the title bar */

static const u32 ours[4] = {ID_FIRST, 5u, 6u, 6u};      /* the page list: LFO1 LFO2 LFO3, LFO 4 (drawn as LFO3's, covered) */
static u32 view D_ = 0;                                 /* the MOD view of the sound tracks, 0 not seen yet */
static u32 sel[6] D_;                                   /* the vector's begin, end, capacity end: [0..2] stock's, [3..5] ours */

/* the list for WANT (LFO 4 on: ours, four long; else stock's three), SHOWN (the view is on screen): through stock's
 * set_page (the page's own rebuild and the dots); the 4th page gone: LFO 1's -> 1 when the list changed */
static int apply(int want, int shown)
{
    const u32 *l = sel + 3 * want;
    u32 page = W(view + V_PAGE);
    if (W(view + V_BEG) == l[0])
        return 0;
    W(view + V_BEG) = l[0];
    W(view + V_END) = l[1];
    W(view + V_CAP) = l[2];
    if (!want && page > 2u)
        page = 0;
    if (shown)
        SET_PAGE(view, page);                           /* the dots again */
    else
        W(view + V_PAGE) = page;
    return 1;
}

/* wr_poll, every UI pass */
void l4m_poll(void)
{
    u32 shown = ins_view_of(MOD_VT), b = shown ? W(shown + V_BEG) : 0;
    if (!view) {
        if (!shown || W(shown + V_END) - b != 12u || W(b) != ID_FIRST)
            return;                                     /* (not seen yet, or the MIDI view) */
        view = shown;
        sel[0] = b;
        sel[1] = W(shown + V_END);
        sel[2] = W(shown + V_CAP);
        sel[3] = (u32)ours;
        sel[4] = sel[5] = (u32)ours + 16u;
    }
    b = W(view + V_BEG);
    if (W(view) != MOD_VT || (b != sel[0] && b != sel[3]))
        return;                                         /* (the view is not what was seen: left alone) */
    apply(env2_lfo4(UI_TRACK & 15u), shown == view);
}

/* MOD (4/4) is up: ours is the list, its page the 4th, the page itself on screen, the track has LFO 4 */
int l4m_visible(void)
{
    return view && W(view + V_PAGE) == 3u && ins_view_of(MOD_VT) == view && W(view + V_BEG) == sel[3]
           && env2_lfo4(UI_TRACK & 15u);
}

/* scope.c scope_pop (2026-12-10, the User: "NO always exits"): NO on MOD (4/4) closes ours to the stock page under it,
 * LFO3's (MOD 3/4), through stock's set_page as UP would (the title and the dots); its release is stock's (nothing there) */
void l4m_back(void)
{
    SET_PAGE(view, 2u);
    ins_say("MOD (3/4)", 1);
}

/* env2_page.c l4_turn: E turned LFO 4 off (the record is written): stock's three pages now, LFO 1's, and its title (stock
 * writes the title when a page key is tapped, so none comes of the page change alone) */
void l4m_off(void)
{
    if (apply(0, 1))
        ins_say("MOD (1/3)", 1);
}
