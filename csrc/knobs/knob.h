/* Knob precision: virtual notches and our popups' slow turns (the User, 2026-11-19; docs/design/ui/knob-notch.md). OS 1.12.
 *
 * The encoders have no physical detents: the panel sends counts, about 15 records a second (one every 4 ticks of
 * the 60 Hz timer wheel, clamped to +/-30), each carrying the counts turned since the last. Everything here is in
 * those counts. Stock's own integer knobs move one step every 3 counts (the knob step 0x4011364e's divisor), so
 * "a small move" below is 3 counts.
 *
 * The constants are the tuning: change them here, rebuild, nothing else moves. */
#ifndef KNOB_H
#define KNOB_H

typedef unsigned int u32;                               /* (as every C file of ours: identical typedefs) */
typedef unsigned char u8;
typedef unsigned short u16;
typedef int s32;

/* the notch */
#define KN_HOLD        9        /* counts held at the notch once caught: 3 small moves (stock's 3 counts a step) */
#define KN_PASS       12        /* a record of this many counts or more is a fast turn: it passes the notch (12 in
                                 * 1/15 s = 180 counts a second, where stock's integer knobs start to accelerate) */
#define KN_HOLD_END 2250u       /* frames (1,500 a second): a pause of 1.5 s ends a hold */

/* our popups' turns (routes popup, DEST popup, ENV2's page): units moved for a record of D counts */
#define KN_POP_SLOW    4        /* a record of at most this many counts is a slow turn ... */
#define KN_POP_DIV     3        /* ... moving 1 unit every KN_POP_DIV counts (stock's integer knobs' rate) */
#define KN_POP_FAST   12        /* a record of this many counts or more: KN_POP_FAST_MUL units a count; between the two,
                                 * 1 unit a count (the popups' rate before 2026-11-19) */
#define KN_POP_FAST_MUL 2
#define KN_REM_END  3000u       /* frames: a slow turn's leftover counts are kept 2 s (and dropped on a turn back) */

/* (2026-11-20, the User: "if the knob is pressed and moved less than ~3-5 counts, revert the counts") a plain push's
 * own knob turned while held: under this many counts (summed, either way) it is a push that wobbled, not stock's
 * push + turn. Those counts are held back (no value moves) and the routes popup opens at the release; at this many
 * counts they all go on to stock at once (its push + turn's big steps) and no popup opens (csrc/matrix/routes_pop.c) */
#define KN_PUSH_WOBBLE 4

/* (2026-12-10, the User: "i want our pages to work as stock!") FUNC held while turning: stock's own jump of a stock
 * record's kind at stock's knob rate (notch.c kn_func_rec; it replaced 2026-12-07's steps of 4 and 10 %). The records
 * whose kinds our places borrow where they have no stock record of their own: */
#define KN_REC_MID      71      /* PAN: min / centre / max in the turn's way (FILTER 2's MIX and DRIV) */
#define KN_REC_DEF      46      /* FLTR DEC: to the default, as stock SYN's plain knobs (our machines' plain controls) */
#define KN_REC_DEP      83      /* LFO1 DEP: the same on a bipolar depth (ENV2's H, the route depths) */
#define KN_DEP_TOP   32766      /* a route's depth: 0 .. 0x7FFE (1/256 units), 0x4000 its 0 */

/* the knob of the UI item being handled (1 A .. 8 H), 0 none; its counts (rec.c smp_ui_pop -> kn_item) */
extern u32 kn_cur, kn_tcb;
extern int kn_d;

void kn_item(const u8 *it);
/* a knob-driven write of the value of KEY from OLD to NOW, with its notch at N: -> the value to write. Outside a
 * knob item (CC, NRPN, Overbridge, a load, our own writes) -> NOW as it is */
s32 kn_value(u32 key, s32 old, s32 now, s32 n);
/* a knob-driven turn with FUNC held, from OLD to NOW (whole units in LO .. HI, DEF its default): stock record ID's jump
 * at stock's steps, OLD between them; every other write (FUNC not held, not a knob item), NOW as it is */
int kn_funcing(void);                           /* a knob-driven write with FUNC held (the knob item's own task) */
int kn_driving(void);                           /* (2026-12-14) a knob-driven write (the knob item's own task), FUNC or not */
s32 kn_func_rec(u32 id, s32 old, s32 now, s32 lo, s32 hi, s32 def);
/* ... a route's depth (0 .. KN_DEP_TOP, 1/256 units, 0x4000 its 0) turned from OLD to NOW: LFO1 DEP's jump (-100 %, 0,
 * +100 %; 0 deletes the route, as a turn to it does) */
s32 kn_func_dep(s32 old, s32 now);
/* stock's records: the notch of record ID (its value at the centre, units of 1/256), -1 none */
s32 kn_centre(u32 id);
/* our popups: the units a record of D counts moves (the current knob's leftover kept) */
int kn_units(int d);
/* a depth (0 .. top, 1/256 units, a route's or the attenuverter's) turned by UNITS whole units: kept on whole units
 * (a fraction is dropped by the first turn), clamped to 0 .. TOP */
s32 kn_whole(s32 dep, int units, s32 top);

/* (2026-11-30, the User: "the same speed as is used by the main setting stock menu (setting button) when turning
 * level/data encoder ... this is THE reference for list of item + encoders") every list of items (the list popup,
 * the FUNC + G filter list, INSERT SEL, FILTER 2 SEL, FX 1/3's swap list) moves as stock's SETTINGS list moves on
 * LEVEL/DATA. Measured in the stock 1.12 emulator (docs/design/ui/popups.md "The list rate"): the menu's item handler
 * 0x4011c304 hands LEVEL (encoder 9) on a row to stock's knob step 0x4011364e with the table 0x44508dec (MACHINE SEL's
 * LEVEL the same, 0x4005b22a): per record of D counts, the counts are added up the way they turn (a turn back starts
 * again); while the knob's rest is above KN_LIST_GUARD the record moves nothing and takes KN_LIST_COST x |D| off the
 * rest (floor 0); else the sum moves sum / KN_LIST_DIV rows (toward zero, no acceleration: the table's multiplier is
 * 0), and a move drops the leftover and adds KN_LIST_REST to the rest. The rest refills by 1 a knob tick (10 a second)
 * up to KN_LIST_REST; a knob left alone is at KN_LIST_REST. */
#define KN_LIST_DIV     6       /* counts a row (the host model's; the instrument runs stock's own step) */
#define KN_LIST_GUARD  24       /* a rest above this eats the record */
#define KN_LIST_COST    3       /* rest taken a count eaten */
#define KN_LIST_REST   48       /* the rest of a knob left alone, and what a move adds */
#define KN_LIST_TICK  150u      /* frames (1,500 a second) a knob tick: stock's, 10 a second */

/* one list of ours is up at a time: one state. On the instrument it is stock's own (the knob step 0x4011364e and its
 * tick 0x40113594 run on it, with stock's table 0x44508dec: the SETTINGS list's rate exactly); the host tests run the
 * model in notch.c. A list opened (or its knob taken up): as a knob left alone */
void kn_list_open(void);
/* -> the rows a record of D counts moves the list (stock's SETTINGS rate) */
int kn_list_rows(int d);

#define KN_KEY_LOCK   0x10000u  /* stock's records: a p-lock's key (the record id beside it) */
#define KN_KEY_POP    0x20000u  /* our popups: + (popup << 12) + the row */

#endif
