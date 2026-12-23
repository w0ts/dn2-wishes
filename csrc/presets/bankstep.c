/* Bank step in the preset list (2026-12-22, docs/design/ui/engine-filter.md "Bank step").
 *
 * The User: "in preset selector, could funct+left/right move bank per bank ?", banks only. In stock's preset view
 * (PRESET > LOAD / SAVE / MANAGE), FUNC + RIGHT moves stock's own bank filter (SORTING > SEL BANK, the global
 * 0x4028c654: -1 ALL, 0..7 A..H) to the next bank and FUNC + LEFT to the one before, A..H wrapping at the ends; from ALL,
 * RIGHT gives A and LEFT gives H. ALL is not in the cycle. The bank is set through stock's own setter 0x400ac10e(view,
 * bank), the call SEL BANK's LEFT / RIGHT make (0x400b038c: the list rebuilt, the cursor placed), followed by the same
 * two calls on the view's menu (0x4011ca9a, 0x4011cad2). Stock's list has no bank header, so the bank goes in our
 * message box (msg.c lc_msg_local, "BANK C" as stock's own SELECT PRESET BANK box words it) for a second.
 *
 * Stock 1.12 (measured in the emulator, 2026-12-22): FUNC + RIGHT did nothing in the list, FUNC + LEFT opened SORTING as
 * a plain LEFT does (FUNC ignored). Plain LEFT and RIGHT stay stock's, and so does SEL BANK's own mode (view +1434):
 * the hooks (hooks.S bks_left_hook, bks_right_hook) hand every key there to stock first.
 */
typedef unsigned int u32;

#define D __attribute__((section(".data")))

#define BANK_SEL   (*(volatile int *)0x4028C654u)          /* stock's bank filter: -1 ALL, 0..7 A..H */
#define BANKS      8
#define SET_BANK   ((void (*)(u32, int))0x400AC10Eu)       /* stock's setter (the same bank again: ALL; never asked) */
#define MENU_A     ((void (*)(u32))0x4011CA9Au)            /* ... then these two on view +56, as stock's SEL BANK keys */
#define MENU_B     ((void (*)(u32))0x4011CAD2u)
#define EV_PRESSED ((int (*)(void *))0x4011639Cu)          /* a fresh press, not a repeat or a release */
#define EV_FUNC    ((int (*)(void *))0x4011638Cu)          /* FUNC held with it */
#define V_MENU     56
#define NOTE_100MS 10u

extern void lc_msg_local(const char *text, u32 dur_100ms);  /* csrc/livectl/msg.c: our message box */

u32 bks_steps D = 0;                                       /* banks stepped (the checks read it) */
int bks_own D = 0;                                         /* the dir of the arrow whose press was ours, 0 none */

/* the bank after CUR one step DIR (+1 / -1), A..H wrapping; ALL (-1) goes to A (RIGHT) or H (LEFT) */
int bks_next(int cur, int dir)
{
    if (cur < 0 || cur >= BANKS)
        return dir > 0 ? 0 : BANKS - 1;
    return (cur + dir + BANKS) % BANKS;
}

/* LEFT (DIR -1) or RIGHT (+1) in the preset view outside SEL BANK's mode -> 1: ours (stock's handler returns 1),
 * 0: stock's own path. A press with FUNC held steps the bank; that arrow's repeats and release are then ours too, so a
 * FUNC let go first does not reach stock as a plain arrow's release. */
int bks_key(u32 view, void *ev, int dir)
{
    static char note[] D = "BANK A";
    int b;
    if (!EV_PRESSED(ev))
        return bks_own == dir;
    bks_own = 0;
    if (!EV_FUNC(ev))
        return 0;
    bks_own = dir;
    b = bks_next(BANK_SEL, dir);
    SET_BANK(view, b);
    MENU_A(view + V_MENU);
    MENU_B(view + V_MENU);
    bks_steps++;
    note[5] = (char)('A' + b);
    lc_msg_local(note, NOTE_100MS);
    return 1;
}
