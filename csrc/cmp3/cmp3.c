/* CMP3, the 3-band master compressor's resident part (docs/design/effects/digiwerk-stage2.md; dnfw.cmp3): what stays in
 * the C chunk while the pages and the offset rule are a ColdFire module of the wish-fx lamp (csrc/cmp3/module.c, the
 * hook CF_HOOK_CMP3; the User, 2026-12-28: "Pool only, CMP3 waits"). Inert without the module: TYPE reads STOCK, nothing
 * is sent to the DSP (its unit is not wanted: the master's CJUMP goes to the stock compressor), the pages are stock's.
 *
 *   - cmp3_rec: the project's record (dnfw.cmp3.design REC_*: TYPE, XLO, XHI, 3 x 6 band values, 6 references), kept as
 *     saved by csrc/inserts/store.c ('CMP3' block) whether or not the module is in, so a project keeps its CMP3 values
 *     through a build without it;
 *     The record rides in Total Recall too (csrc/recall: Wishes' part 7, RP_CMP3; the User, 2026-12-28);
 *   - cmp3_on: the module is in and TYPE is CMP3 (genies.c fxg_wants_global: CMP3's unit wanted);
 *   - cmp3_hook: the module's entry (op, a, b) -> 0 "not handled" (cf_stub) without it; the module's ops: 1 BEGIN (page.c
 *     wr_screen, before stock draws), 2 CELL (wr_cell: stock drew cell A), 3 POP (rec.c smp_ui_pop: item A; 1 = ours,
 *     dropped), 4 DRAW (canvas A, after stock), 5 WORDS (the 22 words into A), 6 TITLE (ins.c ins_page_title: the
 *     title's std::string A; 1 = the module set it);
 *   - cmp3_ptr: the base's words the module reads and writes, by number (a keyed module links against the C link's text
 *     symbols only: dnfw.waverider.cflamp.build);
 *   - cmp3_poll (page.c wr_poll, once a UI loop): the module's 22 parameter words (design.PAR_NAMES), a new change word
 *     when they changed; link.c sends cmp3_w (the change word, then the 22) to the READY page (CMP3_POOL_OFF). */

typedef unsigned int u32;
typedef unsigned char u8;

#if !defined(CF_HOOK_CMP3) || !defined(CMP3_REC_BYTES) || !defined(CMP3_PAR_WORDS) || !defined(CMP3_DEF)
#error "the constants are passed by the build (dnfw.waverider.cpage)"
#endif

#ifndef D_                                      /* (a host test: empty) */
#define D_ __attribute__((section(".data")))
#endif

#define OP_WORDS 5u                             /* (module.c) the 22 words into A, 1 */
#define TYPE_CMP3 1u

typedef int (*cf_fn)(int a, int b, int c, int d);
extern cf_fn cf_hook[];
int cf_stub(int a, int b, int c, int d);

u8 cmp3_rec[CMP3_REC_BYTES] D_ = CMP3_DEF;
u32 cmp3_w[1 + CMP3_PAR_WORDS] D_;              /* the change word (never 0 once set), the 22 words: link.c's */

int cmp3_hook(u32 op, u32 a, u32 b)
{
    return cf_hook[CF_HOOK_CMP3]((int)op, (int)a, (int)b, 0);
}

/* (module.c) 0 the record, 1 ins_edits (store.c saves on its move), 2 smp_overlay_dirty (page.c redraws), 3 mtr_func_ended
 * (meter.c: this FUNC release took the system meter down, no tap) */
void *cmp3_ptr(u32 k)
{
    extern u32 ins_edits, mtr_func_ended;
    extern int smp_overlay_dirty;
    switch (k) {                                /* (a switch: an initialised local array is a memcpy, which the link lacks) */
    case 0u: return cmp3_rec;
    case 1u: return &ins_edits;
    case 2u: return &smp_overlay_dirty;
    case 3u: return &mtr_func_ended;
    default: return (void *)0;
    }
}

int cmp3_on(void)
{
    return cf_hook[CF_HOOK_CMP3] != cf_stub && cmp3_rec[0] == TYPE_CMP3;
}

/* (store.c) a NEW project, a project saved before, a recall */
void cmp3_defaults(void)
{
    static const u8 d[CMP3_REC_BYTES] = CMP3_DEF;
    for (u32 k = 0; k < CMP3_REC_BYTES; k++)
        cmp3_rec[k] = d[k];
}

void cmp3_record(u8 *f)
{
    for (u32 k = 0; k < CMP3_REC_BYTES; k++)
        f[k] = cmp3_rec[k];
}

void cmp3_set_record(const u8 *f)
{
    for (u32 k = 0; k < CMP3_REC_BYTES; k++)
        cmp3_rec[k] = f[k];
}

/* (csrc/recall/ours.c) 1: the record is a NEW project's (Total Recall then needs nothing of ours) */
int cmp3_default(void)
{
    static const u8 d[CMP3_REC_BYTES] = CMP3_DEF;
    for (u32 k = 0; k < CMP3_REC_BYTES; k++)
        if (cmp3_rec[k] != d[k])
            return 0;
    return 1;
}

/* (csrc/recall/set.c, before ins_st_recall) a recall: HOW 1 the trailer's record F, 2 a NEW project's, 0 all stays */
void cmp3_recall(int how, const u8 *f)
{
    if (how == 2)
        cmp3_defaults();
    else if (how == 1 && f)
        cmp3_set_record(f);
}

void cmp3_poll(void)
{
    u32 w[CMP3_PAR_WORDS], k, diff = 0;
    if (!cmp3_hook(OP_WORDS, (u32)w, 0))
        return;                                 /* (no module: nothing to send, the page reads gen 0) */
    for (k = 0; k < CMP3_PAR_WORDS; k++) {
        diff |= w[k] ^ cmp3_w[1 + k];
        cmp3_w[1 + k] = w[k];
    }
    if (diff || !cmp3_w[0])
        cmp3_w[0] = cmp3_w[0] + 1u ? cmp3_w[0] + 1u : 1u;
}
