/* (2.2) The CUST picker: the source selector's taps as 22 switches (dnfw.srcsel; docs/design/sampling/loop.md, "CUST").
 * One page for every user of the selector: LOOP, THRU and the envelope followers.
 *
 * A machine opens it by itself: on its SYN page, the knob labelled SRC (its 24 choices srcsel.CHOICES) pushed and let go
 * with no turn while it stands at CUST (in place of the routes popup a plain push opens elsewhere, csrc/matrix/routes_pop.c;
 * a push with a turn stays a turn) opens the picker on the active track's four knobs labelled CST1..CST4 (CST1 T1..T6,
 * CST2 T7..T12, CST3 T13..T16, MAIN, IN, 6 bits each, top 63; CST4 USB, CHO, DEL, REV, top 15), found in the machine's
 * class 3 description (csrc/msel/mgenie.c mg3_active). Each
 * change writes them as a knob does (stock's setValue, csrc/matrix/routes.c mxr_stock_set): saved, copied and undone with the
 * sound. Another user (the followers, whose mask is not a machine's knobs) opens it with ssp_open and its own get / set.
 *
 * The page: the 16 tracks' switches in a row (filled: on), MAIN, IN, USB and CHO, DEL, REV in two rows below; the
 * cursor's switch marked. A moves the
 * cursor, B sets the cursor's switch (right on, left off), C the active track's own (as TUNING's TRK), D all of them.
 * YES flips the cursor's switch, LEFT / RIGHT move the cursor. NO, or a page key, closes it. */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#define D_ __attribute__((section(".data")))

#define UI_TRACK (*(volatile u8 *)0x42432A6Cu)
#define SET_PIXEL ((void (*)(void *, int, int, int))0x40113E70)
#define TEXT      ((void (*)(void *, u32, int, int, int, const char *, ...))0x4011573C)
#define FONT      0x44508ED8u
#define LABEL_FONT 0x40291ca0u
#define LABEL_TEXT ((void (*)(void *, u32, int, int, int, int, const char *, const char *, ...))0x40115948u)
#define LABEL(c, x, y, fmt, ...) LABEL_TEXT((c), LABEL_FONT, (x), (y), 1, 0, 0, fmt, __VA_ARGS__)
#define CENTRED 2

#define IT_KEY 0
#define IT_KNOB 1
#define F_PRESS 0x01
#define F_REPEAT 0x08
#define F_RELEASE 0x10
enum { K_YES = 10, K_NO = 12, K_LEFT = 13, K_RIGHT = 15, K_FUNC = 17, K_ENC_A = 41, K_ENC_H = 48 };

#define SSP_TAPS 22                                     /* srcsel: T1..T16, MAIN, IN, USB, CHO, DEL, REV */
#define SSP_ALL ((1u << SSP_TAPS) - 1u)
#define SSP_BITS 6                                      /* srcsel.CUST_BITS: a CST knob's */
#define SSP_NCST 4                                      /* srcsel.CUST_LABELS */
#define SSP_CHOICES 24                                  /* srcsel.CHOICES: OFF, T1..T16, MAIN, IN, CUST, USB, CHO, DEL, REV */
#define SSP_CUST 19
#define SSP_BUSES (SSP_TAPS - 16)
/* the screen: y up, a text's y its bottom (as TUNING's) */
#define Y_TITLE 44                              /* (under stock's title bar, drawn over 53..63) */
#define Y_TRK0 32
#define Y_TRK1 38
#define Y_MARK 29
#define Y_BUSA 22                               /* the buses' two rows: a box's bottom (5 high), its label's */
#define Y_BUSB 15
#define X_BUS0 10                               /* the buses' three columns */
#define X_BUSSTEP 42
#define Y_KVALUE 9
#define Y_KLABEL 0

typedef u32 (*ssp_get_fn)(int arg);
typedef void (*ssp_set_fn)(u32 mask, int arg);

extern const u8 *mg3_active(void);                      /* csrc/msel/mgenie.c: the active track's class 3 description */
extern u32 mxr_stock(u32 t, u32 rid);                    /* csrc/matrix/routes.c */
extern void mxr_stock_set(u32 t, u32 rid, u32 value);
extern int smp_overlay_dirty;
extern u32 wr_draws;

int ssp_ui D_ = 0;                                       /* the picker is up */
u32 ssp_mask D_ = 0;                                     /* what it shows */
int ssp_cur D_ = 0;                                      /* the cursor: 0..15 the tracks, 16.. the buses (srcsel's bits) */
u32 ssp_opens D_ = 0, ssp_sets D_ = 0;                   /* (the checks) */
u32 ssp_seen D_ = 0xFFFFFFFFu;                           /* wr_draws when a SYN page was drawn (page.c wr_page_draw) */
int ssp_seen_page D_ = -1;
static ssp_get_fn ssp_get D_ = 0;
static ssp_set_fn ssp_set D_ = 0;
static int ssp_arg D_ = 0;
static const char *ssp_title D_ = "CUST";
static u32 ssp_eaten D_ = 0;                             /* the knob pushes we took (41..48): their release too */
static u32 ssp_pend D_ = 0;                              /* SRC's push, waiting for its release (0 none) */
static u16 m_rid[SSP_NCST] D_ = {0, 0, 0, 0};            /* the machine's CST1..4 records (machine_src) */
static const u8 m_top[SSP_NCST] = {63, 63, 63, 15};     /* srcsel.CUST_TOPS */
static int m_track D_ = 0;

static int clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }

static int label_is(const u8 *kn, const char *s)        /* a class 3 knob's label (5 bytes, NUL-filled) is S */
{
    for (int i = 0; i < 5; i++) {
        if (kn[i] != (u8)s[i])
            return 0;
        if (!s[i])
            return 1;
    }
    return 1;
}

static const u8 *knob_at(const u8 *d, int k) { return d + 24 + 10 * k; }    /* lampdesc _K3FMT: label 5, default, rid, top, n */
static u32 rid_of(const u8 *kn) { return (u32)(kn[6] | kn[7] << 8); }

/* -- the machine's binding: its CST knobs ---------------------------------------------------------------------------- */

static u32 machine_get(int arg)
{
    (void)arg;
    u32 m = 0;
    for (int k = 0; k < SSP_NCST; k++)
        m |= ((mxr_stock((u32)m_track, m_rid[k]) >> 8) & m_top[k]) << (SSP_BITS * k);
    return m;
}

static void machine_set(u32 mask, int arg)
{
    (void)arg;
    for (int k = 0; k < SSP_NCST; k++) {
        u32 v = mask >> (SSP_BITS * k) & m_top[k];
        if (((mxr_stock((u32)m_track, m_rid[k]) >> 8) & m_top[k]) != v)
            mxr_stock_set((u32)m_track, m_rid[k], v << 8);
    }
}

/* the active machine's SRC knob at place K (0..39) of its description, or -1; CST1..4's records into m_rid (0 if missing) */
static int machine_src(const u8 *d)
{
    int n = d[7], src = -1;
    static const char *const cst[SSP_NCST] = {"CST1", "CST2", "CST3", "CST4"};
    for (int k = 0; k < SSP_NCST; k++)
        m_rid[k] = 0;
    for (int k = 0; k < n; k++) {
        const u8 *kn = knob_at(d, k);
        if (label_is(kn, "SRC") && kn[9] == SSP_CHOICES)
            src = k;
        for (int j = 0; j < SSP_NCST; j++)
            if (label_is(kn, cst[j]) && kn[8] == m_top[j])
                m_rid[j] = (u16)rid_of(kn);
    }
    for (int j = 0; j < SSP_NCST; j++)
        if (!m_rid[j])
            return -1;
    return src;
}

/* -- open, change, close -------------------------------------------------------------------------------------------- */

void ssp_open(const char *title, ssp_get_fn get, ssp_set_fn set, int arg)
{
    ssp_title = title ? title : "CUST";
    ssp_get = get;
    ssp_set = set;
    ssp_arg = arg;
    ssp_mask = get ? get(arg) & SSP_ALL : 0;
    ssp_cur = clamp(ssp_cur, 0, SSP_TAPS - 1);
    ssp_ui = 1;
    ssp_opens++;
    smp_overlay_dirty = 1;
}

static void put(u32 mask)
{
    mask &= SSP_ALL;
    if (mask == ssp_mask)
        return;
    ssp_mask = mask;
    if (ssp_set)
        ssp_set(mask, ssp_arg);
    ssp_sets++;
    smp_overlay_dirty = 1;
}

static void close_it(void)
{
    ssp_ui = 0;
    smp_overlay_dirty = 1;
}

void ssp_page_seen(int page)                            /* page.c wr_page_draw: a SYN page drawn */
{
    ssp_seen = wr_draws;
    ssp_seen_page = page;
}

int ssp_visible(void) { return ssp_ui; }

/* -- the page ------------------------------------------------------------------------------------------------------- */

static void clear(void *c, int x0, int y0, int x1, int y1)
{
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++)
            SET_PIXEL(c, x, y, 0);
}

static void box(void *c, int x0, int y0, int x1, int y1, int filled)
{
    for (int y = y0; y <= y1; y++)
        for (int x = x0; x <= x1; x++)
            if (filled || y == y0 || y == y1 || x == x0 || x == x1)
                SET_PIXEL(c, x, y, 1);
}

static int count(u32 m)
{
    int n = 0;
    for (; m; m &= m - 1u)
        n++;
    return n;
}

void ssp_draw(void *c)
{
    if (ssp_get)                                        /* (what the sound holds now: an undo, a remote edit) */
        ssp_mask = ssp_get(ssp_arg) & SSP_ALL;
    clear(c, 0, 0, 127, 63);
    LABEL(c, 64, Y_TITLE, "%s", ssp_title);
    for (int t = 0; t < 16; t++) {
        int x0 = 1 + 8 * t, x1 = x0 + 5;
        box(c, x0, Y_TRK0, x1, Y_TRK1, (int)(ssp_mask >> t & 1u));
        if (t == ssp_cur)
            box(c, x0, Y_MARK, x1, Y_MARK, 1);
    }
    static const char *const bus[SSP_BUSES] = {"MAIN", "IN", "USB", "CHO", "DEL", "REV"};
    static const u8 bus_n[SSP_BUSES] = {4, 2, 3, 3, 3, 3};
    for (int b = 0; b < SSP_BUSES; b++) {
        int x0 = X_BUS0 + X_BUSSTEP * (b % 3), y0 = b < 3 ? Y_BUSA : Y_BUSB, x1 = x0 + 5, y1 = y0 + 4;
        box(c, x0, y0, x1, y1, (int)(ssp_mask >> (16 + b) & 1u));
        if (ssp_cur == 16 + b)
            box(c, x0 - 3, y0, x0 - 2, y1, 1);           /* (the mark at the box's left: no room above) */
        LABEL(c, x1 + 3 + 2 * bus_n[b], y0, "%s", bus[b]);   /* centred: ~4 px a letter */
    }
    static const char *const lab[4] = {"SEL", "ON", "TRK", "ALL"};
    for (int k = 0; k < 4; k++)
        LABEL(c, 16 + 32 * k, Y_KLABEL, "%s", lab[k]);
    if (ssp_cur < 16)
        TEXT(c, FONT, 16, Y_KVALUE, CENTRED, "T%d", ssp_cur + 1);
    else
        TEXT(c, FONT, 16, Y_KVALUE, CENTRED, "%s", bus[ssp_cur - 16]);
    TEXT(c, FONT, 48, Y_KVALUE, CENTRED, "%s", ssp_mask >> ssp_cur & 1u ? "ON" : "OFF");
    TEXT(c, FONT, 80, Y_KVALUE, CENTRED, "%s", ssp_mask >> (UI_TRACK & 15) & 1u ? "ON" : "OFF");
    TEXT(c, FONT, 112, Y_KVALUE, CENTRED, "%d", count(ssp_mask));
}

/* -- the keys and knobs (rec.c smp_ui_pop, before stock) ------------------------------------------------------------- */

static void knob(int k, int d)
{
    u32 bit = 1u << ssp_cur, tb = 1u << (UI_TRACK & 15);
    if (k == 1)
        ssp_cur = clamp(ssp_cur + (d > 0 ? 1 : -1), 0, SSP_TAPS - 1), smp_overlay_dirty = 1;
    else if (k == 2)
        put(d > 0 ? ssp_mask | bit : ssp_mask & ~bit);
    else if (k == 3)
        put(d > 0 ? ssp_mask | tb : ssp_mask & ~tb);
    else if (k == 4)
        put(d > 0 ? SSP_ALL : 0);
}

/* a push of knob PLACE (0..7) on the SYN page drawn last: the SRC knob at CUST of the active machine (1, m_track set) */
static int machine_push(int place)
{
    const u8 *d = mg3_active();
    if (!d || ssp_seen != wr_draws)
        return 0;
    int k = machine_src(d);
    if (k < 0 || k / 8 != ssp_seen_page || k % 8 != place)
        return 0;
    int t = UI_TRACK & 15, n = SSP_CHOICES;
    int v = (int)(mxr_stock((u32)t, rid_of(knob_at(d, k))) >> 8) & 127;
    if (((v * n) >> 7 < n - 1 ? (v * n) >> 7 : n - 1) != SSP_CUST)
        return 0;
    m_track = t;
    return 1;
}

int ssp_pop(u8 *it)                                     /* 1: the item was ours (the caller drops it) */
{
    u32 code = (u32)it[4] << 24 | (u32)it[5] << 16 | (u32)it[6] << 8 | it[7];
    u32 flags = (u32)it[8] << 24 | (u32)it[9] << 16 | (u32)it[10] << 8 | it[11];
    int down = (flags & F_PRESS) && !(flags & F_RELEASE);
    if (it[0] == IT_KEY && code >= K_ENC_A && code <= K_ENC_H) {
        u32 b = 1u << (code - K_ENC_A);
        if (ssp_eaten & b) {                            /* a push we took: its repeat and release too */
            if (!down) {
                ssp_eaten &= ~b;
                if (ssp_pend == code && !ssp_ui && (UI_TRACK & 15) == m_track)
                    ssp_open("CUST", machine_get, machine_set, 0);
                if (ssp_pend == code)
                    ssp_pend = 0;
            }
            return 1;
        }
        if (down && !(flags & F_REPEAT) && !ssp_ui && machine_push((int)(code - K_ENC_A))) {
            ssp_eaten |= b;
            ssp_pend = code;
            return 1;
        }
        return ssp_ui;
    }
    if (ssp_pend && it[0] == IT_KNOB && !ssp_ui) {
        ssp_pend = 0;                                   /* turned while pushed: a turn (its release still ours) */
        return 0;
    }
    if (!ssp_ui)
        return 0;
    if (ssp_get == machine_get && (UI_TRACK & 15) != m_track) {
        close_it();                                     /* another track: its machine's page, not this picker */
        return 0;
    }
    if (it[0] == IT_KEY && down && code >= 1 && code <= 8) {
        close_it();                                     /* a page or menu key: stock's, and ours closes */
        return 0;
    }
    if (it[0] == IT_KNOB) {
        if (code >= 1 && code <= 4)
            knob((int)code, (signed char)it[8]);
        return 1;                                       /* E..H: nothing under our page */
    }
    if (it[0] != IT_KEY || code == K_FUNC)
        return 0;
    if (code == K_YES || code == K_NO || code == K_LEFT || code == K_RIGHT) {
        if (down && !(flags & F_REPEAT)) {
            if (code == K_NO)
                close_it();
            else if (code == K_YES)
                put(ssp_mask ^ 1u << ssp_cur);
            else
                ssp_cur = clamp(ssp_cur + (code == K_RIGHT ? 1 : -1), 0, SSP_TAPS - 1), smp_overlay_dirty = 1;
        }
        return 1;
    }
    return 0;                                           /* the [TRIG] keys, the keyboard: stock plays them */
}

/* the checks': open it on the active track's machine as its push would (1: it opened) */
int ssp_test_open(void)
{
    const u8 *d = mg3_active();
    if (!d || machine_src(d) < 0)
        return 0;
    m_track = UI_TRACK & 15;
    ssp_open("CUST", machine_get, machine_set, 0);
    return 1;
}
