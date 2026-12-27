/* KIT (link command 92) and PRESET STORE (93): a host (the User's Mac app) saves and loads kits and saves presets
 * (the User, 2026-12-20; app/design/kit-preset-commands.md). OS 1.12.
 *
 * Two kit stores (the User: both, a toggle): WHERE 0 the project's pattern kits (each pattern's kit saved in the project
 * slot on the +Drive), WHERE 1 the kit library (1,024 kits, 8 banks x 128). Presets: the preset library (2,048, 8 x 256).
 * Everything that touches the +Drive or a kit is stock's own routine, called in the UI task as stock's panel calls it;
 * no stock notice (SAY) is shown: our notice box (msg.c lc_msg_local) says what happened (the User).
 *
 * Two tasks, as 88 MATRIX EDIT. The MIDI task (link.c smp_rx -> kc_rx) only checks a request's ranges, queues ONE write
 * job, and answers STATE and LIST from the snapshot the UI pass made (status 5 "ask again" until it is there). The UI
 * pass (page.c wr_poll -> kc_poll) runs the job when nothing stands in the way (a stock dialog or menu, a transfer,
 * ERASE, a 72 preview), else waits up to 10 s and drops it. What crosses is copied with the interrupts off.
 *
 * Wire (big-endian, request: seq, cmd, op, args; reply: seq, cmd | 0x80, status, data):
 *   92 op 0 STATE   [ver]                          -> ver, 0, slot, flags, pattern, kit name[16], 4 x result
 *                   (ver 2 asked: + u32 preset serial, u32 kit library serial, u32 project kits serial, page max)
 *      op 1 LIST    where, u16 first, count 1..99 -> ver, 1, where, u16 first, n, n x {u16 index, flags, name[16]}
 *      op 2 SAVE    where, u16 target, flags, base_pattern, name[16]  -> ver, 2, ticket
 *      op 3 LOAD    where, u16 source, base_pattern                   -> ver, 3, ticket
 *   93 op 0 STATE   [ver]                          -> ver, 0, 0xFF, flags, track, sound name[16], 4 x result (+ as 92)
 *      op 1 LIST    bank, u16 first slot, count 1..99 -> ver, 1, bank, u16 first, n, n x {u16 slot, flags, machine, name[16]}
 *                   (+ u8 2 asked, 2026-12-25: ver 2, each entry + u32 tags, as many as fit: n of them)
 *      op 2 SAVE    track, bank, u16 slot, flags, name[16]            -> ver, 2, ticket
 *   a result: ticket, cmd, op, where, u16 target, outcome, code (8 bytes)
 *   statuses: 0 ok, 2 bad args, 5 ask again, 6 not now (a job pending: data = its ticket)
 *   outcomes: 0 done, 1 project not saved, 2 write-protected, 3 in use without OVERWRITE, 4 a stock view open, 5 +Drive
 *             error (code = stock's), 6 source empty, 7 pattern changed, 8 busy, 9 MIDI track, 10 dropped (10 s),
 *             11 the project has one kit for every pattern, 0xFF pending
 *
 * Wire 2 (2026-12-20, the Wishes app's preset browser; v1 requests answer as before, byte for byte): LIST takes up to
 * PAGE_MAX entries (the largest reply that leaves stock's USB senders live control's 1,024 B of the IN ring, link.c
 * RP_MAX), answered at once by the MIDI task from stock's directories in RAM (no file, no lock, no stock call; the
 * project's kits from KitActive's live names); STATE asked with ver 2 adds the directory serials: each changes whenever
 * an entry of its directory may have changed (stock's entry refresh, the only writer after power-on, counts at its start
 * and its end: hooks.S kc_kdir_hook / kc_pdir_hook; the write-protect bits and the ready flag hashed in; the project's
 * 129 live names hashed). A host reads STATE, its pages, STATE again: the same serial = the pages are one directory. */
#include "../wishes/wish.h"

#define D __attribute__((section(".data")))
#define FRAMES      (*(volatile u32 *)0x4058F8D4u)          /* 1,500 a second */
#define UI_TRACK    (*(volatile u8 *)0x42432A6Cu)

/* stock 1.12 [R: app/design/kit-preset-commands.md section 1] */
#define APP         ((u32 (*)(void))0x4018AC5Au)            /* the project manager (the lambdas' first argument) */
#define LIB_GET     ((u32 (*)(void))0x4018E0A8u)            /* the +Drive library (MmcFs) */
#define SEQ_GET     ((u32 (*)(void))0x4018AD00u)
#define CUR_PAT     ((int (*)(u32))0x400F6FC4u)             /* (seq) -> the active pattern */
#define PROJ_SLOT   ((int (*)(u32))0x4003EB8Au)             /* (mgr) -> the project's slot, -1 never saved */
#define SLOT_STATE  ((int (*)(u32, int))0x4012D9DAu)        /* (lib, slot) -> 5 ready */
#define SLOT_WP     ((u32 (*)(u32, int))0x4012D888u)        /* (lib, slot) -> write-protected (byte) */
#define ONE_KIT     ((u32 (*)(u32))0x40046DCEu)             /* (mgr + 48) -> bit 0: every pattern plays kit 128 */
#define KIT_WRITE   ((u32 (*)(u32, u32, u32))0x4003FF02u)   /* (mgr, temp, kit) -> ok (byte): live kit -> project slot */
#define KIT_READ    ((u32 (*)(u32, u32, u32))0x40040948u)   /* (mgr, temp, kit) -> ok (byte): project slot -> live kit */
#define SECT_READ   ((int (*)(u32, void *, int, u32, u32))0x4012DB0Eu)   /* (lib, buf, slot, sector, bytes) -> 0 ok */
#define KIT_CONV    ((u32 (*)(u32, const void *))0x400DDDB6u)  /* (kit, stored) -> ok (byte) */
#define KIT_APPLY   ((u32 (*)(u32, u32))0x40031CD6u)        /* (model, kit) -> the active pattern's kit = KIT, synced */
#define KIT_STAMP   ((void (*)(u32, u32, u32))0x40031508u)  /* (model, kit, v): kit + 16 = v (stock's SAVE KIT: 0) */
#define LKIT_SAVE   ((u32 (*)(u32, u32, u32))0x40131604u)   /* (lib, kit, index) -> 0 done */
#define LKIT_USED   ((u32 (*)(u32, u32))0x4013078Cu)        /* (lib, index) -> used (byte) */
#define LKIT_WP     ((u32 (*)(u32, u32))0x401311ACu)        /* (lib, index) -> 1 write-protected or not ready */
#define PRE_SAVE    ((u32 (*)(u32, u32, u32))0x4012F530u)   /* (lib, sound, index) -> 0 done */
#define PRE_USED    ((u32 (*)(u32, u32))0x4012D0F8u)        /* (lib, index) -> used (byte) */
#define PRE_WP      ((u32 (*)(u32, u32))0x4012D05Au)        /* (lib, index) -> 1 write-protected or not ready */
#define MACHINE     ((int (*)(u32, u32))0x4003134Eu)        /* (app + 244, track) -> 4 MIDI, -1 none */
#define SR_RELEASE  ((void (*)(void *))0x401883ACu)         /* (&a shared pointer's control block) */
#define MALLOC      ((u32 (*)(u32))0x40120544u)          /* operator new: answers in d0 (declared u32) */
#define FREE        ((void (*)(u32))0x40120550u)
#define KIT_NEW     0x401981EEu                             /* %a0 = &{kit, control}: a new empty kit */
#define LKIT_LOAD   0x4013151Cu                             /* %a0 = &{kit, control}; (lib, index): a library kit */
#define APP_MODEL   244u                                    /* app + 244: the kits' model (KitActive) */
#define KIT_TRACK0  0x6Cu                                   /* model + 0x6c + 960 t: track t's sound model (preset.c) */
#define KIT_STRIDE  960u
#define LIB_KDIR    77356u                                  /* lib + 77,356 + 32 i: kit i's entry; + 8 its name */
#define LIB_PDIR    3628u                                   /* lib + 3,628 + 36 i: preset i's entry; + 8 name, + 32 machine */
#define LIB_PTR     (*(volatile u32 *)0x44648940u)          /* the library singleton LIB_GET answers (0: not made yet) */
#define LIB_READY   122488u                                 /* lib + : the store ready (byte; else every entry protected) */
#define LIB_PWP     122505u                                 /* lib + : the presets' write-protect bits (preset i: bit i & 7
                                                               of byte i >> 3, only a used one), 256 B [R 0x4012d05a] */
#define LIB_KWP     122761u                                 /* lib + : the library kits' (128 B) [R 0x401311ac] */
#define KIT_LIVE    0x4210D08Cu                             /* KitActive's kit k at + 23,921 k (model vtable + 48's answer,
                                                               checked by scripts/emu_kitcmd.py) */
#define KIT_STORED  0x2A00u                                 /* a stored kit, 10,752 B */
#define KIT_AREA    0xAE0200u                               /* the project image's kits: + 10,752 n */
#define KIT_BYTES   23921u
#define SOUND_BYTES 1163u
#define NAME_AT     4u                                      /* a live sound's name: + 4, 16 B */
/* the views a remote write never runs under (their primary vtables, stock 1.12 [R]) */
#define VT_PKMENU   0x401E71B8u                             /* PresetKitMenuView */
#define VT_KITMGR   0x401E6700u                             /* KitManager */
#define VT_SNDMGR   0x401EFFC8u                             /* SoundManager */
#define VT_KITBRW   0x401E6A88u                             /* KitBrowser */
#define VT_SNDBRW   0x401EE08Cu                             /* SoundBrowser */
#define VIEW_WALK   16

#define VER       1u
#define VER2      2u                                        /* STATE asked with ver 2: the serials and the page size */
#define CMD_KIT   92u
#define CMD_PRE   93u
#define OP_STATE  0u
#define OP_LIST   1u
#define OP_SAVE   2u
#define OP_LOAD   3u
#define ST_ARGS   2u
#define ST_AGAIN  5u
#define ST_NOTNOW 6u
#define F_OVER    0x01u
#define PAGE_MAX  99u                                       /* LIST entries a reply holds at most (v1 hosts ask 1..7) */
#define LINK_RP   1992u                                     /* link.c RP_MAX: its reply buffer */
_Static_assert(4u + 6u + PAGE_MAX * 20u <= LINK_RP, "the longest LIST reply fits link.c's reply buffer");
#define RESULTS   4u
#define RES_BYTES 8u
#define WAIT      15000u                                    /* frames: 10 s, then a job is dropped */
#define FRESH     750u                                      /* frames: a snapshot answers for 0.5 s */
#define ACTIVE    15000u                                    /* frames: STATE kept fresh 10 s after a request */
#define OWN       0xFFFFu
#define NO_BASE   0xFFu

enum { O_DONE, O_UNSAVED, O_WP, O_USED, O_VIEW, O_DRIVE, O_EMPTY, O_PATTERN, O_BUSY, O_MIDI, O_DROPPED, O_ONEKIT,
       O_PENDING = 0xFF };
enum { S_SAVED = 1, S_WP = 2, S_VIEW = 4, S_JOB = 8 };

struct job {
    u32 at;
    u16 target;
    u8 cmd, op, where, flags, base, track, ticket, pad[3];
    u8 name[16];
};

struct stat {                                               /* STATE, as sent from byte 2 (without the results) */
    u32 at;
    u8 ok, one, pad[2];                                     /* one: the project plays one kit (92's) */
    u8 b[19];
};

extern int smp_er_req, smp_er_state;                        /* erase.c: ERASE MOD DATA asked for, running */
extern u32 pt_track(void);                                  /* preset.c: a 72 preview pending on that track, else 0xFF */
extern int wr_dialog_up(void);                              /* page.c */
extern int jk_visible(void);                                /* jank.c */
extern void *wr_screen_obj;
extern void lc_msg_local(const char *text, u32 dur_100ms);
extern void *wish_memcpy_stub(void *dst, const void *src, u32 n);
extern void *wish_memset_stub(void *dst, int c, u32 n);
extern u32 lc_irq_off(void);
extern void lc_irq_on(u32 sr);
extern void put32(u8 *p, u32 v);                            /* link.c */

static struct job jq D;                                     /* the one job; jq_on: queued, not yet taken */
static volatile u8 jq_on D = 0;
static u8 ticket D = 0;
static u8 results[RESULTS * RES_BYTES] D;                   /* newest first */
static struct stat st_kit D, st_pre D;
static volatile u8 want_stat D = 0;
static u32 active_until D = 0;
static u8 pre_buf[SOUND_BYTES + 1u] D;                      /* a named preset's copy of the sound */
/* counters (the emulator's checks) */
u32 kc_wait D = WAIT;                                       /* frames a job waits (the emulator shortens it) */
/* the directory counters: stock's entry refresh (hooks.S) adds 1 at its start and 1 at its end */
volatile u32 kc_kser D = 0, kc_pser D = 0;
u32 kc_reqs D = 0, kc_jobs D = 0, kc_done D = 0, kc_refused D = 0, kc_waits D = 0, kc_lists D = 0;

static u32 be16(const u8 *p)
{
    return (u32)p[0] << 8 | p[1];
}

static void put16(u8 *p, u32 v)
{
    p[0] = (u8)(v >> 8);
    p[1] = (u8)v;
}

static void copy(u8 *dst, const u8 *src, u32 n)
{
    for (u32 k = 0; k < n; k++)
        dst[k] = src[k];
}

static int named(const u8 *name)
{
    for (u32 k = 0; k < 16u; k++)
        if (name[k])
            return 1;
    return 0;
}

/* --- the MIDI task ------------------------------------------------------------------------------------------- */
static int ram(u32 a)
{
    return a >= 0x40000000u && a < 0x48000000u && !(a & 1u);
}

static u32 fnv(u32 h, const volatile u8 *p, u32 n)          /* FNV-1a over N bytes */
{
    for (u32 k = 0; k < n; k++)
        h = (h ^ p[k]) * 16777619u;
    return h;
}

/* the serials (wire 2): the counter, the write-protect bits and the ready flag; the project's live names */
static void serials(u8 *o, u32 one)
{
    u32 lib = LIB_PTR, pre = kc_pser, kit = kc_kser, prj = 2166136261u ^ one;
    if (ram(lib)) {
        u32 rd = fnv(2166136261u, (const volatile u8 *)(lib + LIB_READY), 1u);
        pre ^= fnv(rd, (const volatile u8 *)(lib + LIB_PWP), 256u);
        kit ^= fnv(rd, (const volatile u8 *)(lib + LIB_KWP), 128u);
    }
    for (u32 k = 0; k <= 128u; k++)
        prj = fnv(prj, (const volatile u8 *)(KIT_LIVE + KIT_BYTES * k), 16u);
    put32(o, pre);
    put32(o + 4, kit);
    put32(o + 8, prj);
    o[12] = (u8)PAGE_MAX;
}

static u32 state_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    struct stat *s = cmd == CMD_KIT ? &st_kit : &st_pre;
    u32 ver = n >= 5u && rq[4] >= VER2 ? VER2 : VER;        /* a v1 request is the op alone */
    u32 sr = lc_irq_off();
    if (!s->ok || FRAMES - s->at > FRESH) {
        want_stat |= cmd == CMD_KIT ? 1u : 2u;
        lc_irq_on(sr);
        *st = ST_AGAIN;
        return r;
    }
    rp[r++] = (u8)ver;
    rp[r++] = OP_STATE;
    copy(rp + r, s->b, sizeof s->b);
    r += sizeof s->b;
    copy(rp + r, results, sizeof results);
    r += sizeof results;
    u32 one = st_kit.one;
    lc_irq_on(sr);
    if (ver == VER2) {
        serials(rp + r, one);
        r += 13u;
    }
    return r;
}

/* the library kit / preset I's flags as stock's used (0x4013078c / 0x4012d0f8) and write-protected (0x401311ac /
 * 0x4012d05a) answer them, read from RAM: used = the entry's first byte; protected = the store not ready, or used and
 * its bit set [R] */
static u32 lib_flags(u32 lib, u32 dir, u32 bits, u32 i)
{
    u32 used = *(const volatile u8 *)dir;
    u32 wp = !*(const volatile u8 *)(lib + LIB_READY)
             || (used && (*(const volatile u8 *)(lib + bits + (i >> 3)) >> (i & 7u) & 1u));
    return (used & 1u) | wp << 2;
}

static u32 list_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (n < 8u) {
        *st = ST_ARGS;
        return r;
    }
    u32 where = rq[4], first = be16(rq + 5), count = rq[7];
    u32 bad = count < 1u || count > PAGE_MAX;
    if (cmd == CMD_KIT)
        bad |= where > 1u || (where == 0u ? first > 128u : first > 1023u);
    else
        bad |= where > 7u || first < 1u || first > 256u;
    if (bad) {
        *st = ST_ARGS;
        return r;
    }
    u32 lib = LIB_PTR, one = 0, pat = 0;
    if (cmd == CMD_KIT && where == 0u) {                    /* the active pattern and one-kit mode: the UI's snapshot */
        u32 sr = lc_irq_off();
        int fresh = st_kit.ok && FRAMES - st_kit.at <= FRESH;
        one = st_kit.one;
        pat = st_kit.b[2];
        if (!fresh)
            want_stat |= 1u;
        lc_irq_on(sr);
        if (!fresh) {
            *st = ST_AGAIN;
            return r;
        }
    } else if (!ram(lib)) {
        *st = ST_AGAIN;
        return r;
    }
    u32 tags = cmd == CMD_PRE && n >= 9u && rq[8] == VER2;   /* a host that shows the tags: no file read for them */
    rp[r++] = tags ? VER2 : VER;
    rp[r++] = OP_LIST;
    rp[r++] = (u8)where;
    put16(rp + r, first);
    r += 2u;
    u32 at_n = r++, got = 0;
    for (u32 k = 0; k < count; k++) {
        u32 i = first + k;
        u8 *e = rp + r;
        if (cmd == CMD_KIT && where == 0u) {                /* the live kits' names (the User: live names) */
            if (i > 128u || (i == 128u && !one) || (i < 128u && one))
                continue;
            put16(e, i);
            e[2] = (u8)(i == (one ? 128u : pat) ? 3u : 1u);
            copy(e + 3, (const u8 *)(KIT_LIVE + KIT_BYTES * i), 16u);
            r += 19u;
        } else if (cmd == CMD_KIT) {
            if (i > 1023u)
                break;
            u32 de = lib + LIB_KDIR + 32u * i;
            put16(e, i);
            e[2] = (u8)lib_flags(lib, de, LIB_KWP, i);
            copy(e + 3, (const u8 *)(de + 8u), 16u);
            r += 19u;
        } else {
            if (i > 256u || (tags && r + 24u > LINK_RP))
                break;
            u32 idx = where * 256u + i - 1u, de = lib + LIB_PDIR + 36u * idx;
            put16(e, i);
            e[2] = (u8)lib_flags(lib, de, LIB_PWP, idx);
            e[3] = ((const u8 *)de)[32];
            copy(e + 4, (const u8 *)(de + 8u), 16u);
            r += 20u;
            if (tags) {
                copy(rp + r, (const u8 *)(de + 24u), 4u);   /* the sound's tag bits, big-endian [D: engine-filter.md] */
                r += 4u;
            }
        }
        got++;
    }
    rp[at_n] = (u8)got;
    kc_lists++;
    return r;
}

static u32 job_rx(u32 cmd, u32 op, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    struct job j;
    wish_memset_stub(&j, 0, sizeof j);
    j.cmd = (u8)cmd;
    j.op = (u8)op;
    j.base = NO_BASE;
    j.track = 0xFFu;
    int bad = 0;
    if (cmd == CMD_KIT && op == OP_SAVE) {                  /* where, u16 target, flags, base, name[16] */
        bad = n < 25u;
        if (!bad) {
            j.where = rq[4];
            j.target = (u16)be16(rq + 5);
            j.flags = rq[7];
            j.base = rq[8];
            copy(j.name, rq + 9, 16u);
        }
    } else if (cmd == CMD_KIT && op == OP_LOAD) {           /* where, u16 source, base */
        bad = n < 8u;
        if (!bad) {
            j.where = rq[4];
            j.target = (u16)be16(rq + 5);
            j.base = rq[7];
        }
    } else if (cmd == CMD_PRE && op == OP_SAVE) {           /* track, bank, u16 slot, flags, name[16] */
        bad = n < 25u;
        if (!bad) {
            j.track = rq[4];
            j.where = rq[5];
            j.target = (u16)be16(rq + 6);
            j.flags = rq[8];
            copy(j.name, rq + 9, 16u);
        }
    } else
        bad = 1;
    if (!bad && cmd == CMD_KIT)
        bad = j.where > 1u || (j.where == 0u ? j.target > 127u && j.target != OWN : j.target > 1023u)
              || (j.base > 127u && j.base != NO_BASE);
    if (!bad && cmd == CMD_PRE)
        bad = (j.track > 15u && j.track != 0xFFu) || j.where > 7u || j.target < 1u || j.target > 256u;
    if (bad) {
        *st = ST_ARGS;
        return r;
    }
    u32 sr = lc_irq_off();
    if (jq_on || jq.ticket) {                               /* one job at a time: queued or running */
        u8 t = jq.ticket;
        lc_irq_on(sr);
        *st = ST_NOTNOW;
        rp[r++] = t;
        return r;
    }
    ticket = (u8)(ticket % 255u + 1u);
    j.ticket = ticket;
    j.at = FRAMES;
    wish_memcpy_stub(&jq, &j, sizeof j);
    jq_on = 1;
    lc_irq_on(sr);
    kc_jobs++;
    rp[r++] = VER;
    rp[r++] = (u8)op;
    rp[r++] = j.ticket;
    return r;
}

static u32 rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4u ? rq[3] : 0xFFu;
    kc_reqs++;
    active_until = FRAMES + ACTIVE;
    if (op == OP_STATE)
        return state_rx(cmd, rq, n, rp, r, st);
    if (op == OP_LIST)
        return list_rx(cmd, rq, n, rp, r, st);
    if (op == OP_SAVE || (op == OP_LOAD && cmd == CMD_KIT))
        return job_rx(cmd, op, rq, n, rp, r, st);
    *st = ST_ARGS;
    return r;
}

u32 kc_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    return rx(CMD_KIT, rq, n, rp, r, st);
}

u32 ps_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    return rx(CMD_PRE, rq, n, rp, r, st);
}

/* --- the UI pass ----------------------------------------------------------------------------------------------- */
/* a stock menu, manager or browser that lists or holds kits or presets is on the screen's view list (page.c's walk) */
int kc_menu_up(void)
{
    u32 s = (u32)wr_screen_obj;
    if (!ram(s))
        return 0;
    u32 end = s + 20u, nd = *(volatile u32 *)(s + 28u);
    for (int k = 0; k < VIEW_WALK && nd != end; k++) {
        if (!ram(nd))
            return 0;
        u32 v = *(volatile u32 *)(nd + 8u);
        if (ram(v)) {
            u32 vt = *(volatile u32 *)v;
            if (vt == VT_PKMENU || vt == VT_KITMGR || vt == VT_SNDMGR || vt == VT_KITBRW || vt == VT_SNDBRW)
                return 1;
        }
        nd = *(volatile u32 *)nd;
    }
    return 0;
}

static int view_up(void)
{
    return wr_dialog_up() || jk_visible() || kc_menu_up();
}

static int busy(int xfer)
{
    return xfer || smp_er_req || smp_er_state == 1 || smp_er_state == 2 || pt_track() != 0xFFu;
}

static u32 model(u32 app)
{
    return app + APP_MODEL;
}

static u32 kit_of(u32 app, u32 k)                           /* the live kit k's data (model vtable + 48) */
{
    u32 m = model(app);
    return ((u32 (*)(u32, u32)) * (u32 *)(*(u32 *)m + 48u))(m, k);
}

static void kit_notice(u32 app, u32 k)                      /* kit k changed (model vtable + 92, as stock's rename) */
{
    u32 m = model(app);
    ((void (*)(u32, u32, u32)) * (u32 *)(*(u32 *)m + 92u))(m, k, 0);
}

static u8 *sound_of(u32 app, u32 t)                         /* track t's live sound (preset.c live_of) */
{
    u32 obj = model(app) + KIT_TRACK0 + KIT_STRIDE * t;
    u32 vt = *(const u32 *)obj;
    return vt ? (u8 *)((u32 (*)(u32)) * (const u32 *)(vt + 40u))(obj) : 0;
}

static u32 pattern_now(void)
{
    int p = CUR_PAT(SEQ_GET());
    return p >= 0 && p < 128 ? (u32)p : 0;
}

static u32 one_kit(u32 app)
{
    return ONE_KIT(app + 48u) & 1u;
}

/* a function that returns a shared pointer in memory at %a0 (args on the stack): {object, control} */
static void sret(u32 fn, u32 out[2], u32 a1, u32 a2)
{
    out[0] = out[1] = 0;
    __asm__ volatile("move.l %3,-(%%sp)\n\tmove.l %2,-(%%sp)\n\tmove.l %0,%%a0\n\tmove.l %1,%%a1\n\tjsr (%%a1)\n\taddq.l #8,%%sp"
                     : : "a"(out), "a"(fn), "d"(a1), "d"(a2) : "d0", "d1", "a0", "a1", "cc", "memory");
}

static u32 proj_ready(u32 lib, int slot)                    /* -> 0 or the outcome */
{
    if (slot < 0 || slot > 127 || SLOT_STATE(lib, slot) != 5)
        return O_UNSAVED;
    if (SLOT_WP(lib, slot) & 0xFFu)
        return O_WP;
    return O_DONE;
}

/* the stored kit SRC of the project's slot into the active pattern's kit (0x40044aa0's steps, from the project's own
 * slot rather than the temp slot): read, convert into a new kit, apply as stock's KIT MANAGER load does */
static u32 load_stored(u32 app, u32 lib, int slot, u32 src, u8 *code)
{
    u8 *buf = (u8 *)MALLOC(KIT_STORED);
    if (!buf) {
        *code = 6;
        return O_DRIVE;
    }
    int rc = SECT_READ(lib, buf, slot, (KIT_AREA + KIT_STORED * src) >> 9, KIT_STORED);
    u32 out = O_DRIVE;
    *code = (u8)rc;
    if (rc == 0) {
        u32 k[2];
        sret(KIT_NEW, k, 0, 0);
        if (!k[0])
            *code = 6;
        else if (!(KIT_CONV(k[0], buf) & 0xFFu))
            out = O_EMPTY;
        else {
            KIT_APPLY(model(app), k[0]);
            out = O_DONE;
        }
        if (k[1])
            SR_RELEASE(&k[1]);
    }
    FREE((u32)buf);
    return out;
}

static u32 kit_save(const struct job *j, u32 app, u32 lib, u32 pat, u8 *code)
{
    u32 own = one_kit(app) ? 128u : pat;
    if (j->where == 0u) {
        int slot = PROJ_SLOT(app);
        u32 o = proj_ready(lib, slot);
        if (o)
            return o;
        u32 k = own;
        if (j->target != OWN && j->target != pat) {
            if (one_kit(app))
                return O_ONEKIT;
            if (!(j->flags & F_OVER))
                return O_USED;                              /* every pattern's slot holds a kit */
            k = j->target;
            wish_memcpy_stub((void *)kit_of(app, k), (const void *)kit_of(app, own), KIT_BYTES);
            kit_notice(app, k);
        }
        return KIT_WRITE(app, 0, k) & 0xFFu ? O_DONE : O_DRIVE;
    }
    if (LKIT_WP(lib, j->target) & 0xFFu)
        return O_WP;
    if ((LKIT_USED(lib, j->target) & 0xFFu) && !(j->flags & F_OVER))
        return O_USED;
    if (named(j->name)) {                                   /* stock's SAVE KIT names the pattern's kit, then saves it */
        copy((u8 *)kit_of(app, own), j->name, 16u);
        kit_notice(app, own);
    }
    KIT_STAMP(model(app), own, 0);
    u32 rc = LKIT_SAVE(lib, kit_of(app, own), j->target);
    *code = (u8)rc;
    return rc ? O_DRIVE : O_DONE;
}

static u32 kit_load(const struct job *j, u32 app, u32 lib, u32 pat, u8 *code)
{
    if (j->where == 0u) {
        int slot = PROJ_SLOT(app);
        u32 o = proj_ready(lib, slot);
        if (o == O_UNSAVED)
            return o;
        if (j->target == OWN || j->target == pat)           /* stock's RELOAD KIT FROM SAVED */
            return KIT_READ(app, 0, one_kit(app) ? 128u : pat) & 0xFFu ? O_DONE : O_DRIVE;
        if (one_kit(app))
            return O_ONEKIT;
        return load_stored(app, lib, slot, j->target, code);
    }
    if (!(LKIT_USED(lib, j->target) & 0xFFu))
        return O_EMPTY;
    u32 k[2];
    sret(LKIT_LOAD, k, lib, j->target);
    if (!k[0]) {
        *code = 6;
        return O_DRIVE;
    }
    KIT_APPLY(model(app), k[0]);
    if (k[1])
        SR_RELEASE(&k[1]);
    return O_DONE;
}

static u32 preset_save(const struct job *j, u32 app, u32 lib, u8 *code)
{
    u32 t = j->track == 0xFFu ? (u32)UI_TRACK & 15u : j->track;
    int type = MACHINE(model(app), t);
    if (type == 4 || type < 0)
        return O_MIDI;
    u32 idx = (u32)j->where * 256u + j->target - 1u;
    if (PRE_WP(lib, idx) & 0xFFu)
        return O_WP;
    if ((PRE_USED(lib, idx) & 0xFFu) && !(j->flags & F_OVER))
        return O_USED;
    u8 *s = sound_of(app, t);
    if (!s)
        return O_MIDI;
    u32 rc;
    if (named(j->name)) {                                   /* a copy carrying its wishes record, the name in it */
        wish_memcpy_stub(pre_buf, s, SOUND_BYTES);
        copy(pre_buf + NAME_AT, j->name, 16u);
        rc = PRE_SAVE(lib, (u32)pre_buf, idx);
        wish_memset_stub(pre_buf, 0, SOUND_BYTES);
    } else
        rc = PRE_SAVE(lib, (u32)s, idx);
    *code = (u8)rc;
    return rc ? O_DRIVE : O_DONE;
}

static void slot_text(char *o, u32 bank, u32 slot)          /* "A:001" */
{
    o[0] = (char)('A' + bank);
    o[1] = ':';
    o[2] = (char)('0' + slot / 100u);
    o[3] = (char)('0' + slot / 10u % 10u);
    o[4] = (char)('0' + slot % 10u);
    o[5] = 0;
}

static void notice(const struct job *j, u32 out, u32 pat)
{
    char t[24];
    const char *head = j->cmd == CMD_PRE ? "PRESET SAVED " : j->op == OP_SAVE ? "KIT SAVED " : "KIT LOADED ";
    const char *fail = j->cmd == CMD_PRE ? "PRESET NOT SAVED" : j->op == OP_SAVE ? "KIT NOT SAVED" : "KIT NOT LOADED";
    u32 n = 0;
    if (out != O_DONE) {
        lc_msg_local(fail, 15);
        return;
    }
    for (; head[n]; n++)
        t[n] = head[n];
    if (j->cmd == CMD_PRE)
        slot_text(t + n, j->where, j->target);
    else if (j->where == 1u)
        slot_text(t + n, j->target / 128u, j->target % 128u + 1u);
    else {                                                  /* a pattern: A01..H16 */
        u32 p = j->target == OWN ? pat : j->target;
        t[n] = (char)('A' + p / 16u);
        t[n + 1] = (char)('0' + (p % 16u + 1u) / 10u);
        t[n + 2] = (char)('0' + (p % 16u + 1u) % 10u);
        t[n + 3] = 0;
    }
    lc_msg_local(t, 15);
}

static void record(const struct job *j, u32 out, u32 code)
{
    u8 e[RES_BYTES];
    e[0] = j->ticket;
    e[1] = j->cmd;
    e[2] = j->op;
    e[3] = j->where;
    e[4] = (u8)(j->target >> 8);
    e[5] = (u8)j->target;
    e[6] = (u8)out;
    e[7] = (u8)code;
    u32 sr = lc_irq_off();
    for (u32 k = sizeof results; k-- > RES_BYTES;)
        results[k] = results[k - RES_BYTES];
    copy(results, e, RES_BYTES);
    jq.ticket = 0;                                          /* the next job may come */
    lc_irq_on(sr);
}

static void run_job(int xfer)
{
    struct job j;
    u32 sr = lc_irq_off();
    if (!jq_on && !jq.ticket) {
        lc_irq_on(sr);
        return;
    }
    jq_on = 0;                                              /* taken; jq.ticket stays set until recorded */
    wish_memcpy_stub(&j, &jq, sizeof j);
    lc_irq_on(sr);
    u32 out = O_PENDING;
    u8 code = 0;
    if (view_up())
        out = O_VIEW;
    else if (busy(xfer))
        out = O_BUSY;
    if (out != O_PENDING) {                                 /* wait (at most 10 s), then drop it */
        kc_waits++;
        if (FRAMES - j.at <= kc_wait)
            return;
        record(&j, O_DROPPED, out);
        kc_refused++;
        return;
    }
    u32 app = APP(), lib = LIB_GET(), pat = pattern_now();
    if (!app || !lib)
        out = O_BUSY;
    else if (j.base != NO_BASE && j.base != pat && j.cmd == CMD_KIT)
        out = O_PATTERN;
    else if (j.cmd == CMD_PRE)
        out = preset_save(&j, app, lib, &code);
    else if (j.op == OP_SAVE)
        out = kit_save(&j, app, lib, pat, &code);
    else
        out = kit_load(&j, app, lib, pat, &code);
    record(&j, out, code);
    if (out == O_DONE)
        kc_done++;
    else
        kc_refused++;
    notice(&j, out, pat);
}

static void make_stat(u32 app, u32 lib, int xfer)
{
    struct stat k, s;
    wish_memset_stub(&k, 0, sizeof k);
    wish_memset_stub(&s, 0, sizeof s);
    int slot = PROJ_SLOT(app);
    u32 pat = pattern_now(), t = (u32)UI_TRACK & 15u;
    u32 f = (slot >= 0 && slot < 128 && SLOT_STATE(lib, slot) == 5) ? S_SAVED : 0u;
    if (slot >= 0 && slot < 128 && (SLOT_WP(lib, slot) & 0xFFu))
        f |= S_WP;
    if (view_up() || busy(xfer))
        f |= S_VIEW;
    if (jq_on || jq.ticket)
        f |= S_JOB;
    k.b[0] = (u8)(slot >= 0 && slot < 128 ? slot : 0xFF);
    k.b[1] = (u8)f;
    k.b[2] = (u8)pat;
    copy(k.b + 3, (const u8 *)kit_of(app, one_kit(app) ? 128u : pat), 16u);
    s.b[0] = 0xFF;
    s.b[1] = (u8)(f & ~(u32)(S_SAVED | S_WP));
    s.b[2] = (u8)t;
    u8 *snd = sound_of(app, t);
    if (snd)
        copy(s.b + 3, snd + NAME_AT, 16u);
    k.one = (u8)one_kit(app);
    k.ok = s.ok = 1;
    k.at = s.at = FRAMES;
    u32 sr = lc_irq_off();
    wish_memcpy_stub(&st_kit, &k, sizeof k);
    wish_memcpy_stub(&st_pre, &s, sizeof s);
    want_stat = 0;
    lc_irq_on(sr);
}

/* page.c wr_poll, every UI pass (XFER: a sample transfer active) */
void kc_poll(int xfer)
{
    if (!jq_on && !jq.ticket && !want_stat && (int)(FRAMES - active_until) > 0)
        return;                                             /* no host: one compare */
    run_job(xfer);
    u32 app = APP(), lib = LIB_GET();
    if (!app || !lib)
        return;
    if (want_stat || (int)(active_until - FRAMES) > 0)
        make_stat(app, lib, xfer);
}
