/* The list popup: a parameter of our machines or FX whose value is a list of names (PERC's
 * TYPE, SOPHIE's and PLAITS' MODL, the two INSERT pages' M.SEL, FDN8's and XDLY's TYPE, the
 * sample machines' PLAY / MODE) shows the list round its value while its
 * knob turns, as Optimist's list popup does (optimist firmware/src/ui/optimist/op_preset.c,
 * pop_kind 3; GPL-3.0-only, the User's own, its behaviour borrowed here with credit):
 *
 *   - it opens on the knob's turn (rec.c smp_ui_pop notes which of A..H and when), on the page
 *     that draws that knob's place as a list, the value set as the knob sets it (nothing here
 *     changes a value: the popup only shows it);
 *   - (2026-11-30, the User: "list items: can you make them all 2 columns") the list in MACHINE
 *     SEL's drawing (msel.c msel_grid): two columns of six cells under the title bar, the screen
 *     of twelve that holds the value, the value's cell lit, an icon beside each name when the list
 *     has them (INSERT M.SEL's), the scrollbar; the title bar the parameter's label, the place in
 *     the list ("3/13") and the lit entry's tag (PERC's family, "N VOICES");
 *   - (2026-11-30, the User: "the same speed as is used by the main setting stock menu (setting
 *     button) when turning level/data encoder") with the popup up, its knob's turns and LEVEL/DATA's
 *     move the list at stock's SETTINGS rate (knob.h kn_list_rows) through the list's own MOVE
 *     (wpop_turn, from rec.c smp_ui_pop; the item goes no further), as the arrows do;
 *   - it goes POP_HOLD after the last turn, or at once on any key press (a page key, TRK, a
 *     trig ...);
 *   - a trig held: the page shows the trig's p-lock, and so does the popup (the value it is
 *     given is the one the page draws);
 *   - the turn that opens it moves nothing (2026-11-11, the User: "for all list popup that open
 *     on knob twist for first knob twist only open the popup"): rec.c smp_ui_pop asks
 *     wpop_first_turn before it notes the turn, and takes one detent off that item (the item
 *     goes when it held one); the turns after it, a fast turn's next items included, move the
 *     value as before.
 *
 * Stock OS 1.12 has no such popup (its lists, MachineListView, ModDestListView, are modal menus
 * opened with a key), so it is drawn here, over the page, by MACHINE SEL's drawing (msel.c).
 *
 * The pages offer (wpop_offer) each list place as they draw it; wr_screen (page.c) clears the
 * offer before the draw (wpop_begin) and draws the popup last (wpop_draw); wr_poll (wpop_poll)
 * asks for the redraws: one when a knob turns, one when the popup goes.
 *
 * Two parts, each its own switch (cpage.py POPUP_OURS / POPUP_STOCK): WPOP_OURS our machines'
 * and FX's lists (wpop_offer), WPOP_STOCK stock parameters' (popup_stock.c, wpop_offer_stock).
 */
typedef unsigned int u32;
typedef unsigned char u8;

#define TEXT       ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573C)
#define SET_DIRTY  ((void (*)(void *))0x4011D5DEu)
#define FRAMES_NOW (*(volatile u32 *)0x4058F8D4u)       /* 1,500 a second */
#define FONT       0x44508ED8u                          /* the grid's label font (page.c's) */

#define POP_HOLD   2250u                                /* 1.5 s after the last turn (Optimist's toast) */
#define POP_COL    6                                    /* a column of the grid: LEFT / RIGHT move this many */

#include "../knobs/knob.h"

typedef const char *(*wpop_name_fn)(int i, int arg);
typedef const u8 *(*wpop_icon_fn)(int i, int arg);      /* an entry's 7 x 5 icon (msel.c's), 0 none */
typedef void (*wpop_move_fn)(int d, int arg);           /* the value moved D entries, as the knob would set it */
extern void msel_grid(void *c, const char *label, const char *tag, int n, int at, wpop_name_fn name, wpop_icon_fn icon,
                      int arg);

extern int smp_pop_knob;                                /* rec.c: the last knob turned, 1..8 (A..H) */
extern u32 smp_knob_at;                                 /* ... and when (FRAMES) */
extern u32 smp_knob_seq, smp_key_seq;                   /* rec.c: the turn's and the last key press's place
                                                         * in the UI items' order */

static struct {
    const char *label;
    int n, cur, arg, slot;
    wpop_name_fn name, tag;
    wpop_icon_fn icon;
    wpop_move_fn move;
} pop __attribute__((section(".data")));
static int pop_offered __attribute__((section(".data"))) = 0;    /* in this draw */
static u32 pop_listing __attribute__((section(".data"))) = 0;    /* the places offered as lists in this draw */
static u32 pop_listed __attribute__((section(".data"))) = 0;     /* ... in the last draw the popup could show on */
static int pop_shown __attribute__((section(".data"))) = 0;      /* drawn in the last draw */
static u32 pop_knob_seen __attribute__((section(".data"))) = 0;  /* smp_knob_seq at the last poll */

/* the knob is turning: the last turn within POP_HOLD, no key pressed since */
static int pop_live(void)
{
    u32 now = FRAMES_NOW;
    return smp_knob_seq && now - smp_knob_at < POP_HOLD && (int)(smp_knob_seq - smp_key_seq) > 0;
}

void wpop_begin(void)
{
    pop_offered = 0;
    pop_listing = pop_listed = 0;                       /* a screen that never reaches wpop_draw lists none */
}

/* rec.c smp_ui_pop, a turn of KNOB (1..8: A..H) before it is noted: -> 1 when the turn opens the
 * popup (the page's place there is a list, and its popup is not up: another knob turned last, or
 * POP_HOLD gone, or a key pressed since) */
int wpop_first_turn(int knob)
{
    if (knob < 1 || knob > 8 || !(pop_listed >> (knob - 1) & 1u) || (smp_pop_knob == knob && pop_live()))
        return 0;
    kn_list_open();                            /* (2026-11-30) its knob taken up as one left alone */
    return 1;
}

/* a page draws place SLOT (0..7, knob A..H) as a list of N names, CUR the value (0..N-1, as the
 * page shows it); NAME(i, ARG) the i-th's text, TAG(i, ARG) an optional second column; MOVE(d, ARG) the
 * value moved d entries (the arrows, wpop_arrow; 0: the arrows close it as any key) */
wpop_icon_fn wpop_icons __attribute__((section(".data"))) = 0;  /* (2026-11-30) the next offer's icons (ins.c sets it
                                                                  * right before its offer), taken by it */

static void offer(int slot, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg,
                  wpop_move_fn move)
{
    wpop_icon_fn icon = wpop_icons;
    wpop_icons = 0;
    if (n < WPOP_MIN || !name)                          /* (WPOP_MIN: cpage.py POPUP_MIN) */
        return;
    if (slot >= 0 && slot < 8)
        pop_listing |= 1u << slot;
    if (slot != smp_pop_knob - 1 || !pop_live())
        return;
    pop.label = label;
    pop.n = n;
    pop.cur = cur < 0 ? 0 : cur >= n ? n - 1 : cur;
    pop.name = name;
    pop.tag = tag;
    pop.arg = arg;
    pop.move = move;
    pop.icon = icon;
    pop.slot = slot;
    pop_offered = 1;
}

/* our machines' and FX's lists (WPOP_OURS); _mv with the turns' and arrows' MOVE */
void wpop_offer_mv(int slot, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg,
                   wpop_move_fn move)
{
#if WPOP_OURS
    offer(slot, label, n, cur, name, tag, arg, move);
#else
    (void)slot; (void)label; (void)n; (void)cur; (void)name; (void)tag; (void)arg; (void)move;
    wpop_icons = 0;
#endif
}

void wpop_offer(int slot, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg)
{
    wpop_offer_mv(slot, label, n, cur, name, tag, arg, 0);
}

/* stock parameters' lists (popup_stock.c, WPOP_STOCK) */
void wpop_offer_stock(int slot, const char *label, int n, int cur, wpop_name_fn name, int arg, wpop_move_fn move)
{
    offer(slot, label, n, cur, name, 0, arg, move);
}

/* the screen's place SLOT from a stock cell's widget at X0, Y0 (page.c wr_cell: the cells are
 * x = 24 + 26 col, the top row at y 27, the bottom at 0) */
int wpop_slot_of(int x0, int y0)
{
    int col = (x0 - 24 + 13) / 26;
    col = col < 0 ? 0 : col > 3 ? 3 : col;
    return col + (y0 < 13 ? 4 : 0);
}

/* the list in MACHINE SEL's grid (msel.c msel_grid; 2026-11-18's CPU rule kept: its fills a column word at a time),
 * the lit entry's TAG in the title bar */
static void draw_list(void *c, const char *label, int n, int cur, wpop_name_fn name, wpop_name_fn tag, int arg,
                      wpop_icon_fn icon)
{
    msel_grid(c, label, tag ? tag(cur, arg) : 0, n, cur, name, icon, arg);
}

/* A list the user moves through (2026-11-11, msel.c's filter type on FUNC + G): drawn (2.0, 2026-12-12) in FILTER SEL's
 * two columns by msel.c msel_fp_draw, over the knob's popup, until it is closed (LABEL 0), its entries' ICONs beside the names (2026-11-30). Closing it ends the knob's popup too, as a key press does: the knob's own list does not
 * follow it onto the page. */
static struct {
    const char *label;
    int n, cur, arg;
    wpop_name_fn name;
    wpop_icon_fn icon;
} modal __attribute__((section(".data")));
static int modal_dirty __attribute__((section(".data"))) = 0;
extern u32 smp_ui_seq;                                  /* rec.c */

void wpop_modal(const char *label, int n, int cur, wpop_name_fn name, int arg, wpop_icon_fn icon)
{
    if (!label && modal.label)
        smp_key_seq = ++smp_ui_seq;
    modal.label = label;
    modal.n = n;
    modal.cur = cur;
    modal.name = name;
    modal.arg = arg;
    modal.icon = icon;
    modal_dirty = 1;
}

void wpop_draw(void *c)
{
    pop_listed = pop_listing;
    if (modal.label) {                                  /* (2.0, 2026-12-12) FUNC + G's list: the two columns (msel.c) */
        extern void msel_fp_draw(void *c, const char *label, int n, int at, int arg);
        msel_fp_draw(c, modal.label, modal.n, modal.cur, modal.arg);
        return;
    }
    pop_shown = pop_offered && pop_live();
    if (!pop_shown)
        return;
    draw_list(c, pop.label, pop.n, pop.cur, pop.name, pop.tag, pop.arg, pop.icon);
}

/* the scope's frames alone (csrc/scope/scope.c): the popup drew over the page in the last draw */
int wpop_shown(void)
{
    return modal.label != 0 || pop_shown;
}

/* page.c wr_poll, once a UI loop: a redraw on a knob's turn (so the popup opens even where the
 * value did not move: a list's end), and one when it goes */
void wpop_poll(void *screen)
{
    if (modal_dirty) {                                  /* the list the user moves: opened, moved, closed */
        modal_dirty = 0;
        SET_DIRTY(screen);
    }
    if (smp_knob_seq != pop_knob_seen) {
        pop_knob_seen = smp_knob_seq;
        SET_DIRTY(screen);
    }
    if (pop_shown && !pop_live()) {
        pop_shown = 0;
        SET_DIRTY(screen);
    }
}

/* rec.c smp_ui_pop, an arrow key's press or repeat (2026-11-12, the User: "up and down keys should navigate in the
 * open list (whichever kind); left/right page one page up/down"): with the knob's popup up and its list able to
 * move, UP / DOWN move the value one entry, LEFT / RIGHT a page (2026-11-30: a column of the grid, six), stopping at
 * the ends, as the knob would set it; the popup stays up as after a turn. -> 1 when the key is the popup's. Not with a [TRIG] held (the
 * page shows its p-lock, and the move would set the sound's value) */
#define POP_PAGE   POP_COL
#define K_UP       11
#define K_LEFT     13
#define K_DOWN     14
#define K_RIGHT    15
extern u32 smp_held_lo, smp_held_hi;                    /* rec.c: keys held, by code */

/* the value D entries on, stopping at the ends, as the knob would set it; the popup up as after a turn -> 1 */
static int pop_go(int d)
{
    int to = pop.cur + d;
    to = to < 0 ? 0 : to >= pop.n ? pop.n - 1 : to;
    if (to != pop.cur)
        pop.move(to - pop.cur, pop.arg);
    pop.cur = to;                                       /* (a second arrow before the next draw moves on from it) */
    smp_knob_at = FRAMES_NOW;                           /* up as after a turn, and redrawn (wpop_poll) */
    smp_knob_seq = ++smp_ui_seq;
    return 1;
}

int wpop_arrow(unsigned code)
{
    int d = code == K_UP ? -1 : code == K_DOWN ? 1 : code == K_LEFT ? -POP_PAGE : code == K_RIGHT ? POP_PAGE : 0;
    if (!d || modal.label || !pop_shown || !pop_live() || !pop.move)
        return 0;
    if ((smp_held_lo >> 25) || (smp_held_hi & 0x1FFu))  /* [TRIG] 1..16: codes 25..40 */
        return 0;
    return pop_go(d);
}

/* rec.c smp_ui_pop, a knob's item (CODE 1..8: A..H, 9: LEVEL/DATA; D counts) before the page's own knob code sees it
 * (2026-11-30, the User: "can you use the same speed as is used by the main setting stock menu (setting button) when
 * turning level/data encoder ? this is THE reference for list of item + encoders"): with the popup up (drawn), its own
 * knob or LEVEL/DATA moves the list kn_list_rows(D) entries (stock's SETTINGS rate, knob.h) through its MOVE, stopping
 * at the ends, as the arrows move it, and it stays up as after a turn. -> 1 when the turn is the list's (the item goes
 * no further). Not with a [TRIG] held (the page shows its p-lock: the knob's own path, as before), nor under the FUNC +
 * G list; a turn before the popup was first drawn goes the knob's own way, as before. (The opening turn only opens it:
 * rec.c, wpop_first_turn.) */
int wpop_turn(unsigned code, int d)
{
    int knob = smp_pop_knob;
    if (modal.label || !pop_live() || (code != 9u && (int)code != knob) || !pop_shown || pop.slot != knob - 1
        || !pop.move || (smp_held_lo >> 25) || (smp_held_hi & 0x1FFu))
        return 0;
    return pop_go(kn_list_rows(d));
}
