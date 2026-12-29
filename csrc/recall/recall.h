/* Total Recall with our data (docs/design/system/recall-records.md): what Overbridge's GET adds behind the project's image,
 * and what its SET takes from there. mtrl.c the bytes; collect.c the records the image's links name; ours.c Wishes' own
 * section (inserts, send page 2, tuning, PERFORM), samples.c its sample list; get.c GET; set.c SET, pool.c the sample list
 * made live again. */
#ifndef RECALL_H
#define RECALL_H

#include "../wishes/wish.h"
#include "mtrl.h"
#include "stage.h"

#define TRC_IMAGE 12890116u             /* the image's bytes */
#define TRC_SETTINGS_LINK (12836864u + 544u)
/* stock's receiver takes an inner layer, and the same packed again for the wire, of 2,000,000 B for certain (2,090,147 B
 * measured, 2,105,151 refused). Bytes that cannot be packed grow by 4 in 64 KB and the frame's ends */
#define TRC_LIMIT 1990000u
#define TRC_NEW ((u32 (*)(u32))0x40120544u)                     /* operator new: 16-aligned, 0 without such a block */
#define TRC_DELETE ((void (*)(u32))0x40120550u)
#define TRC_LIVE_FRAMES (*(volatile u32 *)0x4058F8D4u)         /* 1,500 a second */

/* Wishes' section (number 3): its parts */
enum { RP_INSERTS = 1, RP_SEND2, RP_TUNING, RP_PERFORM, RP_FOLDERS, RP_SAMPLES, RP_CMP3 };
#define RP_INSERTS_N 256u
#define RP_SEND2_N 16u
#define RP_TUNING_N 196u
#define RP_PERFORM_N 201u
#define RP_CMP3_N 28u                   /* (2.2.0) CMP3's record (csrc/cmp3/cmp3.c cmp3_rec), last: after the sample list */
#define RP_SLOT 72u                     /* a sample slot's entry without its slices */

struct trc_vec { u32 begin, end, cap; };                        /* stock's std::vector<u8> */

/* the records an image's links name, each once (collect.c): in a block of its own */
#define TRC_LINKS (129u * 17u + 128u + 128u + 17u + 1u)         /* kits and their sounds, the pool, patterns, songs, settings */
#define TRC_HEADS 4096u
struct trc_link {
    u32 h0, h1, at;                     /* the hash; where its record goes in the trailer */
    u16 len;
    u8 kind, ver;                       /* the item the link sits in; the link's version, 0x80: its record is there */
};
struct trc_set {
    u8 io[512];                         /* a +Drive sector: 16-aligned, the block's first bytes */
    u32 n, bytes;                       /* links, their records with their heads */
    u16 head[TRC_HEADS];                /* h0 -> a link's number + 1 */
    struct trc_link l[TRC_LINKS];
};
void trc_clear(struct trc_set *s);
struct trc_link *trc_find(const struct trc_set *s, u32 h0, u32 h1);
struct trc_link *trc_add(struct trc_set *s, u32 kind, u32 ver, u32 h0, u32 h1, u32 len);   /* -> 0: there already, no room */
void trc_walk(struct trc_set *s, const u8 *image);
void trc_fill(struct trc_set *s, u8 *t);                        /* the records found, into T at their places */
int trc_fetch_cells(struct trc_set *s, u8 *t);                  /* the rest from the +Drive -> 0, -1 not read */

/* ours.c, samples.c: the parts of Wishes' section into W -> 0, -1 not read */
int trc_ours(struct mrl_w *w);
int trc_samples(struct mrl_w *w);
int trc_ours_default(void);             /* every one of them is a NEW project's */
int trc_samples_n(void);
int trc_settled(void);                  /* they are the live project's: no LOAD, NEW or recall still followed */

/* set.c, pool.c */
int trc_list_ok(const u8 *list, u32 n);         /* the sample list: every entry whole, its slot one there is, once */
int trc_busy(void);                             /* a recall is being made live */
u32 trc_kept_n(void);                           /* other firmwares' sections kept from the last recall: their bytes */
void trc_kept(struct mrl_w *w, u32 lo, u32 hi);
#define SMP_PL_NONE 0xFFFFFFFFu                 /* smp_pl_absent: the sample list could not be made */

/* set.c */
int trc_keep(u32 block, u32 n);                 /* other firmwares' sections from the +Drive: kept as a recall's -> 1 taken */
/* unsaved.c: what of a recalled project is in no image and no slot, on the +Drive */
int uns_recalled(u32 kept, u32 n);
void uns_poll(void);
/* csrc/wishes/store.c */
int wish_file_record(u32 kind, u32 spelling, u32 h0, u32 h1, const u8 *rec, u32 len, u8 *cell);

/* ask.c: the question about a song this firmware does not support */
enum { TQ_NONE, TQ_WAITS, TQ_YES, TQ_NO, TQ_CLOSED };           /* trc_q_last, as the host reads it */
extern volatile u32 trc_q_state, trc_q_last;
int trc_ask(const u8 *p, u32 n, const u8 *t);
int trc_ask_take(u32 *p, u32 *n);
void trc_ask_done(void);
void trc_ask_poll(void);

/* csrc/msel/lmiss.c: the missing-lamp box of the last recall, for the host (host.c). One word, so whole by itself: the
 * recall's number (trc_loads, its low 16 bits) << 16 | LB_ << 12 | LN_ << 8 | the genies missing (255 at most) */
extern volatile u32 lm_told;
enum { LB_NONE, LB_SOON, LB_WAITS, LB_YES, LB_NO, LB_CLOSED };  /* none; not known yet; open; its answer; gone without one */
enum { LN_STAYS, LN_LOADS, LN_LOADED, LN_FAILED };              /* what NO does or did with the project before */

void trc_say(const char *text, u32 dur_100ms);

/* why a GET sent no trailer (trc_why) */
enum { TW_SENT, TW_NOTHING, TW_BUSY, TW_MEMORY, TW_SIZE, TW_DRIVE, TW_CHANGED };
/* what a SET found behind the image (trc_result) */
enum { TR_NONE, TR_WHOLE, TR_EMPTY, TR_MISSING, TR_DAMAGED, TR_NEWER, TR_FOREIGN, TR_OTHER, TR_MEMORY, TR_N };
extern volatile u32 trc_gets, trc_why, trc_sent, trc_records, trc_lost;
extern volatile u32 trc_result, trc_missing, trc_loads;

#endif
