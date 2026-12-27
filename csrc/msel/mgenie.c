/* 2.0 stage 3 item 7 (docs/design/dsp-load/plugins.md section 7): the machine genies' ColdFire side. A machine genie's type
 * (dnfw.engines.machines GENIE_TYPES: 58, TRX-SD's) is a reserved type in the base: no name, no page, never listed, silent
 * (the DSP's machine lookup keeps it on the MIDI machine's slot until the loader makes its unit live). Its lamp's kind 2
 * description (class 2, dnfw.waverider.lampdesc MachineDesc; csrc/sampler/lamps.c took it into smp_lamps_desc) gives it
 * the rest: mg_ready, at power-on once the lamps are read, fills the type's place in the page tables (mnm_labels,
 * mnm_widget, mnm_default, mnm_name_upper, mnm_name_short: one writable copy each, dnfw.waverider.pages) and MACHINE SEL's
 * name, icon and lamp (msel_mname, msel_micon, msel_mlamp_of), and puts the type in the list stock reads (msel_list, after
 * its lamp's last row) and, when stock has copied that list already, in its copy too (stock_list_again). With no
 * description nothing changes: the type stays "?". */

#include "../wishes/wish.h"                    /* (item 8) WT_GENIE: the genie's names kept in the sound's record */
#include "wr_gen.h"
#include "mlamp.h"

#if !defined(INS_DESC_BYTES)
#error "the constants are passed by the build (dnfw.waverider.cpage)"
#endif

#define DESC_BYTES INS_DESC_BYTES
#define KNOBS 8

extern u8 smp_lamps_desc[][DESC_BYTES];
extern u32 smp_lamps_ndesc;

static char mg_names[MG_N][8] __attribute__((section(".data")));
static char mg_upper[MG_N][8] __attribute__((section(".data")));
static char mg_short[MG_N][4] __attribute__((section(".data")));
static u8 mg_on[MG_N] __attribute__((section(".data")));

const u8 *smp_lamps_d3(u32 type);               /* lamps.c */

/* (plugins.md 10.9 #6) machine type T's class 3 description, or 0: a machine genie with a record map, as its lamp has it
 * (dnfw.waverider.lampdesc MachineDesc3; lamps.c desc3_bad checked it): 5 type, 6 pages (1..5), 7 knobs n (1..40), 8 name
 * (7), 15 short name (4), 19 icon (5), then from 24 knob k's 10 bytes: label (5), default (the knob, 0..127), record (u16,
 * little-endian; one a machine track stores, named once), top (0 = 127, else 1..127: the knob shows 0..127 from the
 * record's 0..top), choices c (0 or 2..32). After the n knobs, for each knob with c > 0 in knob order, c names of 8
 * (7 characters at most, zeros after). A choice knob at k shows name min((k * c) >> 7, c - 1). Knob k is page k / 8,
 * place k % 8. A type has one description, class 2 or 3 (lamps.c type_described); the page drawing and the knob -> record
 * answer read it here */
const u8 *mg_desc3(int t)
{
    return t >= 0 && t < 256 ? smp_lamps_d3((u32)t) : 0;
}

static const u8 *mg_desc(int t)                 /* machine type T's description (class 2), or 0 */
{
    for (u32 k = 0; k < smp_lamps_ndesc; k++)
        if (smp_lamps_desc[k][4] == 2u && smp_lamps_desc[k][5] == (u8)t)
            return smp_lamps_desc[k];
    return 0;
}

/* (2026-12-18) the class 3 machines: RIFT's own types (mg3_type), then the wide machines' runtime types WIDE_FIRST.., which
 * a lamp's description fills the same way (lamps.c gives the type; the sound stores the machine's number, csrc/wishes/wide.c) */
#define MG3_ALL (MG3_N + (int)WIDE_N)
static char mg3_names[MG3_ALL][8] __attribute__((section(".data")));
static char mg3_short[MG3_ALL][4] __attribute__((section(".data")));
static u8 mg3_on[MG3_ALL] __attribute__((section(".data")));

static int mg3_ix(int t)                        /* T's place among the class 3 types, or -1 */
{
    if (t >= (int)WIDE_FIRST)
        return t < (int)(WIDE_FIRST + WIDE_N) ? MG3_N + t - (int)WIDE_FIRST : -1;
    for (int g = 0; g < MG3_N; g++)
        if (mg3_type[g] == t)
            return g;
    return -1;
}

const char *mg3_rift_name(int t)                /* a RIFT type's whole name, its lamp in or not; 0: T is none */
{
    int g = t < (int)WIDE_FIRST ? mg3_ix(t) : -1;
    return g >= 0 ? mg3_full[g] : 0;
}

/* the two lamps of MACHINE SEL that are there only while a machine of theirs is: RIFT, and OTHER (the wide machines).
 * The first machine adds its lamp after the ones shown (mg_ready takes RIFT's machines first, so RIFT stands before
 * OTHER); a list never holds an empty lamp */
static signed char mg_added[2] __attribute__((section(".data"))) = {-1, -1};

static int new_lamp(int wide)
{
    if (mg_added[wide] < 0) {
        mg_added[wide] = (signed char)msel_mset.n;
        msel_mlamp[msel_mset.n++] = wide ? MSEL_WIDE_LAMP : MSEL_RIFT_LAMP;
    }
    return mg_added[wide];
}

int mg3_rift_in(void)
{
    return mg_added[0] >= 0;
}

int mg_listed(int t)                            /* type T is a machine genie its lamp gave a description (its row is in) */
{
    for (int g = 0; g < MG_N; g++)
        if (mg_type[g] == t)
            return mg_on[g];
    int g = mg3_ix(t);
    return g >= 0 && mg3_on[g] && mg_desc3(t);
}

/* (2026-12-14, the DN2 on S9: TRX-SD's knobs read "Unused=0.03") a machine genie's knobs are MACHINEDRUM's: its page's
 * eight controls are PERC's records (mnm_rid 0..7: TUN1 TUN2 HOLD LEV1 NLEV BASE CHAR PD1), turned, saved in the sound and
 * sent to the DSP exactly as on MACHINEDRUM (measured in the emulator: the same words, plain and pushed turns). What
 * differed is the records' names: page.c wr_names gave the type's row, the reserved types' one, "Unused" and "-". So, on
 * type T's genie with its lamp in, record ID's name (long and short) is the genie's label from its description (fill():
 * mnm_labels); 0 for any other record, type, or the genie without its lamp */
const char *mg_label(int t, unsigned int id)
{
    const u8 *d3 = mg3_ix(t) >= 0 ? mg_desc3(t) : 0;
    if (d3) {                                   /* class 3: knob k's label names its record (RIFT's: the base's table) */
        extern const char *rift_label(int t, int j);
        for (u32 k = 0; k < d3[7]; k++)
            if ((u32)(d3[24u + 10u * k + 6u] | d3[24u + 10u * k + 7u] << 8) == id) {
                const char *own = rift_label(t, (int)k);
                return own ? own : (const char *)d3 + 24u + 10u * k;
            }
        return 0;
    }
    for (int g = 0; g < MG_N; g++)
        if (mg_type[g] == t && mg_on[g]) {
            for (int j = 0; j < KNOBS; j++)
                if (mnm_rid[j] == id)
                    return mnm_labels[mg_place[g]][j];
            return 0;
        }
    return 0;
}

/* (2026-12-14) type T has no machine in this build now: a reserved type (its place Removed: MG_NONE_LO / HI, from
 * dnfw.waverider.msel) that no genie's description fills. The track's values on it belong to a machine this build has
 * not: fmt.c smp_quant keeps them from the knobs */
int mg_dead(int t)
{
    if (t >= (int)WIDE_FIRST && t < (int)(WIDE_FIRST + WIDE_N))
        return !mg_desc3(t);                    /* (2026-12-18) a wide machine whose lamp has no description of it */
    if (t < 0 || t > 63)
        return 0;
    unsigned int m = t < 32 ? MG_NONE_LO : MG_NONE_HI;
    return (m >> (t & 31) & 1u) && !mg_listed(t) && !mg_desc3(t);   /* (a class 3 description: never dead) */
}

static unsigned short knob_word(int knob, int j)   /* a knob 0..127 as record J's word (dnfw.perc.live knob_word) */
{
    int top = mnm_top[j], best = 0, dist = 1000;
    for (int v = 0; v <= top; v++) {
        int k = top ? (254 * v + top) / (2 * top) : 0, d = k > knob ? k - knob : knob - k;
        if (d < dist) {
            dist = d;
            best = v;
        }
    }
    return (unsigned short)((best + mnm_lo[j]) << 8);
}

static void join_list(int t, int lamp)          /* T into msel_list after LAMP's last row (or where the next lamp starts) */
{
    u32 *end = msel_list_end, *at = end;
    if (end >= msel_list + MSEL_LIST_MAX)
        return;
    for (u32 *p = msel_list; p < end; p++)
        if (ml_lamp(&msel_mset, (int)*p) > lamp) {
            at = p;
            break;
        }
    for (u32 *p = end; p > at; p--)
        p[0] = p[-1];
    *at = (u32)t;
    msel_list_end = end + 1;
}

static void fill(int g, const u8 *d)
{
    int mi = mg_place[g], t = mg_type[g];
    for (int i = 0; i < 7; i++) {
        char ch = (char)d[65 + i];
        mg_names[g][i] = ch;
        mg_upper[g][i] = ch >= 'a' && ch <= 'z' ? (char)(ch - 32) : ch;
    }
    for (int i = 0; i < 4; i++)
        mg_short[g][i] = (char)d[8 + i];
    for (int j = 0; j < KNOBS; j++) {           /* page 1: its eight knobs (pages 2 and 3 stay empty: Removed's) */
        for (int i = 0; i < 5; i++)
            mnm_labels[mi][j][i] = (char)d[12 + 5 * j + i];
        mnm_widget[mi][j] = MW_KNOB;
        mnm_default[mi][j] = knob_word(d[52 + j], j);
    }
    mnm_name_upper[mi] = mg_upper[g];
    mnm_name_short[mi] = mg_short[g];
    msel_mname[t] = mg_names[g];
    for (int r = 0; r < 5; r++)
        msel_micon[t][r] = d[60 + r];
    msel_mlamp_of[t] = mg_lamp[g];
    join_list(t, mg_lamp[g]);
    mg_on[g] = 1;
}

/* (item 7's fix, 2026-12-14) stock's copy of the list: 0x4004d8b6 copies msel_list..msel_list_end into a function-local
 * static vector (begin, end, capacity at MSEL_STOCK_VEC) once, the first time it asks for the list, and sets its guard
 * byte (MSEL_STOCK_GUARD); MACHINE SEL's rows and cursor come from that copy, msel.c's drawing from msel_list. On the DN2
 * (S8's round) the copy was made before the lamps were read: TRX-SD drawn, never under the cursor. So once a genie has
 * joined msel_list, a copy already made is made msel_list again (its storage holds MSEL_LIST_MAX longs: coldfire
 * LIST_ALLOC / LIST_CAP); before the copy, stock makes it from msel_list itself */
static void stock_list_again(void)
{
    u32 **vec = (u32 **)MSEL_STOCK_VEC;
    u32 *b = vec[0], *cap = vec[2], n = (u32)(msel_list_end - msel_list);
    if (!*(volatile u8 *)MSEL_STOCK_GUARD || !b || cap < b || (u32)(cap - b) < n)
        return;
    for (u32 k = 0; k < n; k++)
        b[k] = msel_list[k];
    vec[1] = b + n;
}

/* (2.0 stage 4, the wishes lamp: dnfw.waverider.syngenie; docs/design/dsp-load/plugins.md 10.6) our seven engines are
 * genies whose ColdFire side stays the base's: names, pages and MACHINE SEL rows built in. The lamp's class 2 description
 * of an engine's type only says it is in (presence only). Without it, at power-on, the type leaves MACHINE SEL's list (a
 * track already on it shows MACHINE SEL's "?" row: mlamp.c unknown) and its track box reads "?" (its short name in the page
 * tables, one writable copy); the DSP keeps it silent (its lookup word stays on the MIDI machine's slot until its unit is
 * LIVE). The page and the track's values stay as they are */
#if MG_SYN_N
static u8 mg_syn_off[MG_SYN_N] __attribute__((section(".data")));

static int syn_ready(void)                      /* 1 when a type left msel_list */
{
    int left = 0;
    for (int g = 0; g < MG_SYN_N; g++) {
        int t = mg_syn_type[g];
        if (mg_syn_off[g] || mg_desc(mg_syn_key[g]))   /* (2.1) a sample type: ONESHOT's description (the type alias) */
            continue;
        u32 *end = msel_list_end, *w = msel_list;
        for (u32 *p = msel_list; p < end; p++)
            if (*p != (u32)t)
                *w++ = *p;
        msel_list_end = w;
        msel_mlamp_of[t] = 255;                 /* no lamp holds it (ml_lamp: -1) */
        if (mg_syn_place[g] != 255u)            /* (2.1: a sample type has no place; its box keeps its name) */
            mnm_name_short[mg_syn_place[g]] = "?";
        mg_syn_off[g] = 1;
        left = 1;
    }
    return left;
}
#endif

u32 smp_wide_word(u32 type);                    /* lamps.c: type byte TYPE's wide machine (WIDE_BIT | owner << 9 | machine) */

/* (2026-12-21, plugins.md 7.1) a wide machine's star: its slot (64..95) is given at power-on, so the star is set here from
 * the machine's word: the lampised ones' (dnfw.waverider.msel wide_stars: MSEL_WIDE_WORDS, MSEL_WIDE_STAR; 2.1: the DN2's
 * count under 16, the star with "MAX n", 0 for 16), and for any other, which nobody has measured, -1: stored as 255, the
 * star with no count (unknown counts as over) */
static int wide_star(u32 word)
{
    static const u32 words[MSEL_WIDE_KNOWN] = MSEL_WIDE_WORDS;
    static const u8 star[MSEL_WIDE_KNOWN] = MSEL_WIDE_STAR;
    for (int k = 0; k < MSEL_WIDE_KNOWN; k++)
        if (words[k] == word)
            return star[k];
    return -1;
}

/* (RIFT's lamps, docs/design/dsp-load/rift-lamp.md) a class 3 machine's names, icon and MACHINE SEL row, from its
 * description D (mg_desc3's layout): the row in RIFT's lamp, with RIFT's whole name (mg3_full), or a wide machine's in
 * OTHER, with its description's (six characters) */
static void fill3(int g, const u8 *d)
{
    int wide = g >= MG3_N, t = wide ? (int)WIDE_FIRST + g - MG3_N : mg3_type[g];
    int lamp = new_lamp(wide);
    for (int i = 0; i < 7; i++) {
        char ch = (char)d[8 + i];
        mg3_names[g][i] = ch;
    }
    for (int i = 0; i < 4; i++)
        mg3_short[g][i] = (char)d[15 + i];
    mg3_short[g][3] = 0;
    if (wide) {                                 /* (no place of its own in the page tables: stock's rows name it) */
        msel_row_names[t][0] = mg3_names[g];
        msel_row_names[t][1] = mg3_short[g];
        msel_mstar[t] = (unsigned char)wide_star(smp_wide_word((u32)t));
    } else {
        mnm_name_upper[mg3_place[g]] = mg3_full[g];
        mnm_name_short[mg3_place[g]] = mg3_short[g];
    }
    msel_mname[t] = wide ? mg3_names[g] : mg3_full[g];
    for (int r = 0; r < 5; r++)
        msel_micon[t][r] = d[19 + r];
    msel_mlamp_of[t] = (unsigned char)lamp;
    join_list(t, lamp);
    mg3_on[g] = 1;
}

const char *mg3_short_of(int t)                 /* page.c wr_ovw_names: a class 3 machine's short name, 0: T is none */
{
    int g = mg3_ix(t);
    return g >= 0 && mg3_on[g] ? mg3_short[g] : 0;
}

/* the active track's class 3 description, or 0 (the page reader, the grid and the labels ask for the active track, as
 * pages.py is_wr does: the UI asks with the canonical type) */
#define ACT_KIT   (*(const u8 *volatile *)0x800052A0u)
#define ACT_TRACK (*(volatile u8 *)0x42432A6Cu)

static int act_type(void)
{
    u8 tr = ACT_TRACK;
    const u8 *kit = ACT_KIT;
    return tr > 15 || !kit ? -1 : (int)(signed char)kit[52u + 1163u * tr + 0xDEu];
}

const u8 *mg3_active(void)
{
    int t = act_type();
    return mg3_ix(t) >= 0 ? mg_desc3(t) : 0;
}

int mg3_npages(void)                            /* pages.py wr_count: the active class 3 machine's pages, else 0 */
{
    const u8 *d = mg3_active();
    return d ? d[6] : 0;
}

/* pages.py wr_page: page PAGE of the active class 3 machine, a stock descriptor (title, subtitle, 8 record ids, tag 10;
 * dnfw.waverider.pages): 0 no class 3 machine, 1 past its pages (the reader's empty page), else the descriptor. Knob
 * 8 p + s at place s; a place past the description's knobs is an empty entry, record 0 (stock's grid draws it as an
 * empty place and a turn there moves no record; 2026-12-21, the DN2: digikit's four-knob PLUCK showed knob 0's DECA on
 * E..H and they turned DECA).
 * (2026-12-20, docs/design/dsp-load/wide-40.md) 5 pages (40 knobs), and ONE set for all: the answer is always the active
 * track's machine (mg3_page reads act_type, never its argument), filled again on every call, as the title below; a set a
 * type was 7 KiB of RAM. Stock's SYN page setter takes any count (0x400168c8 clamps view +144 to count - 1) and its page
 * dots any count (0x4006598a) */
#define MG3_PAGES 5
static u32 mg3_desc[MG3_PAGES][11] __attribute__((section(".data")));

/* the descriptor's title is a std::string: stock reads its length and counts its copies in the twelve bytes before the
 * characters (dnfw.waverider.pages _rep; riftsel found the count written into the code beside a bare name, 2026-12-18).
 * Count -1: a copy clones it. One for all: only the active machine's page is drawn */
static struct { u32 len, cap; int refs; char s[12]; } mg3_title __attribute__((section(".data"))) = {0, 0, -1, ""};

static u32 title_of(const char *name)
{
    u32 n = 0;
    for (; name[n] && n < sizeof mg3_title.s - 1u; n++)
        mg3_title.s[n] = name[n] >= 'a' && name[n] <= 'z' ? (char)(name[n] - 32) : name[n];
    mg3_title.s[n] = 0;
    mg3_title.len = mg3_title.cap = n;
    return (u32)mg3_title.s;
}

u32 mg3_page(int page)
{
    int t = act_type(), g = mg3_ix(t);
    const u8 *d = g >= 0 ? mg_desc3(t) : 0;
    if (!d)
        return 0;
    if (page < 0 || page >= d[6] || page >= MG3_PAGES)
        return 1;
    u32 *o = mg3_desc[page];
    o[0] = o[1] = title_of(g < MG3_N ? mg3_full[g] : mg3_names[g]);
    for (u32 s = 0; s < 8u; s++) {
        u32 k = 8u * (u32)page + s, at = 24u + 10u * k;
        o[2 + s] = k < d[7] ? (u32)(d[at + 6u] | d[at + 7u] << 8) : 0u;
    }
    o[10] = 10u;
    return (u32)o;
}

/* knob KNOB (0..127) of a record shown 0..TOP (0 = 127) as the record's word (dnfw.waverider.lampdesc, as knob_word) */
unsigned short mg3_word(int knob, int top)
{
    top = top ? top : 127;
    int best = 0, dist = 1000;
    for (int v = 0; v <= top; v++) {
        int k = (254 * v + top) / (2 * top), dd = k > knob ? k - knob : knob - k;
        if (dd < dist) {
            dist = dd;
            best = v;
        }
    }
    return (unsigned short)(best << 8);
}

#if defined(MG_MD_TYPE)
/* (2.0 stage 4, the md lamp; docs/design/dsp-load/plugins.md 10.4) MACHINEDRUM (type 5) is a genie whose page stays the
 * base's: its names, pages and MACHINE SEL row are built in, as before. Its lamp's class 2 description of type 5 says the
 * lamp is in. Without it, at power-on, type 5 leaves MACHINE SEL's list (a track already on it shows MACHINE SEL's "?"
 * row: mlamp.c unknown) and its track box reads "?" (md_page.c, mg_md_missing); the DSP keeps it silent (its lookup word
 * stays on the MIDI machine's slot until MD-R is LIVE). The page and the track's values stay as they are */
static u8 mg_md_off __attribute__((section(".data")));

int mg_md_missing(void)
{
    return mg_md_off;
}

static int md_ready(void)                       /* 1 when type 5 left msel_list */
{
    if (mg_desc(MG_MD_TYPE) || mg_md_off)
        return 0;
    u32 *end = msel_list_end, *w = msel_list;
    for (u32 *p = msel_list; p < end; p++)
        if (*p != (u32)MG_MD_TYPE)
            *w++ = *p;
    msel_list_end = w;
    msel_mlamp_of[MG_MD_TYPE] = 255;            /* no lamp holds it (ml_lamp: -1) */
    mg_md_off = 1;
    return 1;
}
#else
int mg_md_missing(void)
{
    return 0;
}
#endif

void mg_ready(void)                             /* power-on, after the lamps (csrc/sampler/lamps.c smp_lamps_build) */
{
    int joined = 0;
#if MG_SYN_N
    joined = syn_ready();
#endif
#if defined(MG_MD_TYPE)
    joined |= md_ready();
#endif
    for (int g = 0; g < MG_N; g++) {
        const u8 *d = mg_on[g] ? 0 : mg_desc(mg_type[g]);
        if (d) {
            fill(g, d);
            joined = 1;
        }
    }
    for (int g = 0; g < MG3_ALL; g++) {
        const u8 *d = mg3_on[g] ? 0 : mg_desc3(g < MG3_N ? mg3_type[g] : (int)WIDE_FIRST + g - MG3_N);
        if (d) {
            fill3(g, d);
            joined = 1;
        }
    }
    if (joined)
        stock_list_again();
}

/* (2026-12-14, the DN2 on 486e90ec: with track 1 on TRX-SD the SRC page's title read "?") stock's page title (0x400177b2)
 * is the page descriptor's subtitle (dnfw.waverider.pages MNM_SUBTITLES), " (n/m)" after it on a page of two or more, and
 * every reserved type shares ONE descriptor (the pages assembly's Removed place), whose subtitle is "?" (dnfw.mnm.machines
 * REMOVED_NAMES), in a chunk no one may write (the RAM guard). csrc/inserts/ins.c ins_page_title, at that title's exit,
 * asks here: a title "?" (alone or before " (") on the active track's genie type whose lamp is in -> the genie's name from
 * its description (mg_names); without the lamp, or on any other type or title, 0: the title stays as stock made it */
#define TITLE_KIT   (*(const u8 *volatile *)0x800052A0u)   /* the kit, as page.c wr_active reads the active track's type */
#define TITLE_TRACK (*(volatile u8 *)0x42432A6Cu)          /* the active track, 0..15 */

const char *mg_title(const char *t)
{
    u8 tr = TITLE_TRACK;
    const u8 *kit = TITLE_KIT;
    if (t[0] != '?' || (t[1] && (t[1] != ' ' || t[2] != '(')) || tr > 15 || !kit)
        return 0;
    int type = (int)(signed char)kit[52u + 1163u * tr + 0xDEu];
    for (int g = 0; g < MG_N; g++)
        if (mg_type[g] == type && mg_on[g])
            return mg_names[g];
    return 0;
}

/* -- 2.0 stage 3 item 8: "?NAME". A sound saved on a machine genie while its lamp is in keeps the genie's names in its
 * wishes record (WT_GENIE, wish.h; table.c wish_save writes it); without the lamp MACHINE SEL's "?" row after the lamps
 * (mlamp.c unknown) shows "?" and the genie's name. The track box stays "?" (three characters, and the missing lamp's
 * sign stays seen: the main session, 2026-12-13; a UI choice the User can revisit). The names come only from the lamp's
 * own description (mg_names, mg_short: fill() above; lamps.c checked them) and the lamp file's (MG_LAMP_FILE); a field read
 * back is used only when it is exactly the 21 bytes below, version 1, the track's type, every name NUL-terminated and
 * printable.
 * (2026-12-18) A wide machine's sound keeps its names too, with type 0 (its runtime type means nothing the next time; no
 * genie has type 0), read back while it is on WT_UNKNOWN */

#define MG_FV 1u
#define F_LAMP 2u                               /* the field: version, type, lamp name (8), name (7), short name (4) */
#define F_NAME 10u
#define F_SHORT 17u

static void put_text(u8 *to, const char *from, u32 n)  /* at most N - 1 printable characters, NUL-filled */
{
    u32 k = 0;
    for (; from && k + 1u < n && from[k] >= ' ' && from[k] <= '~'; k++)
        to[k] = (u8)from[k];
    for (; k < n; k++)
        to[k] = 0;
}

static int text_ok(const u8 *v, u32 n)          /* a NUL-terminated printable name within N bytes, NUL-filled after */
{
    u32 k = 0;
    while (k < n && v[k] >= ' ' && v[k] <= '~')
        k++;
    if (k == n)
        return 0;
    for (; k < n; k++)
        if (v[k])
            return 0;
    return 1;
}

u32 mg_field(u32 live, u8 *v)                   /* wish_save: LIVE's WT_GENIE (MG_FIELD bytes) when its type is a genie
                                                 * whose lamp is in, 0 else */
{
    int t = (int)*(volatile signed char *)(live + 0xDEu);
    for (int g = 0; g < MG_N; g++)
        if (mg_type[g] == t && mg_on[g]) {
            v[0] = MG_FV;
            v[1] = (u8)t;
            put_text(v + F_LAMP, MG_LAMP_FILE, F_NAME - F_LAMP);    /* (the file to install, not MACHINE SEL's MD+MNM) */
            put_text(v + F_NAME, mg_names[g], F_SHORT - F_NAME);
            put_text(v + F_SHORT, mg_short[g], MG_FIELD - F_SHORT);
            return MG_FIELD;
        }
    if (t >= (int)WIDE_FIRST && mg3_short_of(t)) {
        int g = mg3_ix(t);
        v[0] = MG_FV;
        v[1] = 0;
        put_text(v + F_LAMP, MSEL_WIDE_LAMP, F_NAME - F_LAMP);
        put_text(v + F_NAME, mg3_names[g], F_SHORT - F_NAME);
        put_text(v + F_SHORT, mg3_short[g], MG_FIELD - F_SHORT);
        return MG_FIELD;
    }
    return 0;
}

const char *mg_missing(u32 sound, int t)        /* MACHINE SEL's "?" row for SOUND on type T (no lamp has it) */
{
    static char out[8] __attribute__((section(".data")));
    u8 v[MG_FIELD];
    u32 want = t == WT_UNKNOWN && wish_wide(sound) ? 0u : (u32)t;
    const char *rift = mg3_rift_name(t);        /* (the base names RIFT's types: the sound's record holds no name) */
    if (rift) {
        out[0] = '?';
        put_text((u8 *)out + 1, rift, 7u);      /* (the column's seven characters: "?CONTOU") */
        return out;
    }
    if (wish_get(sound, WT_GENIE, v, MG_FIELD) != (int)MG_FIELD || v[0] != MG_FV || v[1] != (u8)want
        || !text_ok(v + F_LAMP, F_NAME - F_LAMP) || !text_ok(v + F_NAME, F_SHORT - F_NAME)
        || !text_ok(v + F_SHORT, MG_FIELD - F_SHORT) || !v[F_NAME])
        return "?";
    out[0] = '?';
    for (u32 k = 0; k < 7u; k++)
        out[1 + k] = (char)v[F_NAME + k];       /* (six characters and its NUL at most: text_ok) */
    return out;
}
