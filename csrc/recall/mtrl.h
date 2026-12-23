/* The recall trailer, format MTRL (docs/design/system/recall-records.md section 4): what a member firmware adds behind
 * the packed image of Overbridge's GET, so that a song in the computer carries everything of a project, and the
 * 16-byte mark in the image that says a trailer belongs to it.
 *
 *   0  magic 0x184D2A57, 4  size of what follows: an LZ4 skippable frame, both little-endian; the rest is big-endian
 *   8  'MTRL'  12 version 1  13 flags 0  14 sections u16  16 bytes after this header u32
 *   20 CRC-32 of the packed image in front of the trailer  24 CRC-32 of everything after this header
 *   28 the sections, numbers ascending: number u16, flags u16 (bit 15: must understand), bytes u32, data
 *
 * Section 1, the kernel's: stamp bytes u16, the stamp, records u16, then each record: kind u8, spelling u8, bytes u16,
 * h0 u32, h1 u32, the record. Section 3, Wishes': parts, tags ascending: tag u16, bytes u32, data (recall.h RP_*).
 *
 * Only bytes in, bytes out: no +Drive, no heap, no state. Every length is checked against what is there before it is
 * used; a trailer that fails one check is not used at all. Host tests: test/test_recall_trailer.py. */
#ifndef MTRL_H
#define MTRL_H

#include "../mtdata/mtdata.h"

#define MRL_LZ4_SKIP 0x184D2A57u
#define MRL_LZ4_FRAME 0x184D2204u
#define MRL_MAGIC 0x4D54524Cu           /* 'MTRL' */
#define MRL_VERSION 1u
#define MRL_HEAD 28u                    /* the skippable frame's 8 bytes and the header's 20 */
#define MRL_SEC_HEAD 8u
#define MRL_PART_HEAD 6u
#define MRL_REC_HEAD 12u
#define MRL_MUST 0x8000u                /* a section's flag: a reader that does not know it must ask */
#define MRL_SECTIONS 64u                /* more than that is no trailer of ours */

/* the mark: 16 bytes in the project settings' free bytes (558..573) of the image */
#define MRL_MARK_AT (12836864u + 558u)
#define MRL_MARK 16u
#define MRL_M_FOLLOWS 1u                /* a trailer follows the image */
#define MRL_M_NOT_MADE 2u               /* there was data for one, and it could not be made */

mt_u32 mrl_crc(mt_u32 crc, const mt_u8 *p, mt_u32 n);   /* zlib's CRC-32, CRC the one so far (0 to start) */
mt_u32 mrl_frame(const mt_u8 *p, mt_u32 n);              /* the LZ4 frame at P: its bytes, 0 when it is not whole */

/* -- writing: into P's CAP bytes; what does not fit only sets `full`, and mrl_end says 0. P 0: nothing is written, the
 * bytes are only counted (how large a block to ask for) */
struct mrl_w {
    mt_u8 *p;
    mt_u32 cap, at, sec, part, last;    /* the open section's and part's heads (0: none), the last section's number */
    mt_u16 n;
    mt_u8 full;
};
void mrl_begin(struct mrl_w *w, mt_u8 *p, mt_u32 cap);
void mrl_bytes(struct mrl_w *w, const mt_u8 *b, mt_u32 n);
void mrl_room(struct mrl_w *w, mt_u32 n);        /* N bytes left for the caller to fill */
void mrl_u8(struct mrl_w *w, mt_u32 v);
void mrl_u16(struct mrl_w *w, mt_u32 v);
void mrl_u32(struct mrl_w *w, mt_u32 v);
void mrl_section(struct mrl_w *w, mt_u32 number, mt_u32 flags);     /* (closes the one before) */
void mrl_part(struct mrl_w *w, mt_u32 tag);
void mrl_record(struct mrl_w *w, mt_u32 kind, mt_u32 spelling, mt_u32 h0, mt_u32 h1, const mt_u8 *rec, mt_u32 n);
mt_u32 mrl_end(struct mrl_w *w);        /* -> the trailer's bytes, 0: it did not fit or has no section */
mt_u32 mrl_body_crc(const mt_u8 *t);    /* a made trailer's CRC of its sections: the mark's */
void mrl_tie(mt_u8 *t, mt_u32 crc);     /* the CRC-32 of the packed image it goes behind, once that is packed */

/* -- reading */
enum { MRL_OK, MRL_NONE, MRL_FOREIGN, MRL_NEWER, MRL_DAMAGED, MRL_OTHER_IMAGE };
struct mrl_sec {
    mt_u32 number, flags, n;
    const mt_u8 *d;
};
struct mrl_rec {
    mt_u32 kind, spelling, n, h0, h1;
    const mt_u8 *rec;
};
/* N bytes at T, found behind a packed image whose CRC-32 is CRC -> MRL_OK: every check passed, the sections whole */
int mrl_check(const mt_u8 *t, mt_u32 n, mt_u32 crc);
/* of a checked trailer: the section at *AT (0 to start) -> 1 and *AT past it, 0: no more */
int mrl_next(const mt_u8 *t, mt_u32 *at, struct mrl_sec *s);
int mrl_find(const mt_u8 *t, mt_u32 number, struct mrl_sec *s);
/* section 1: the stamp, and where its records start (*AT, for mrl_rec) -> their number, -1: not whole */
int mrl_records(const struct mrl_sec *s, const mt_u8 **stamp, mt_u32 *stamp_n, mt_u32 *at);
int mrl_rec(const struct mrl_sec *s, mt_u32 *at, struct mrl_rec *r);    /* -> 1 and *AT past it, 0: not whole */
/* a section of parts: TAG's -> 1 and its bytes; 0: none. mrl_parts_ok: every part whole, tags ascending */
int mrl_part_find(const struct mrl_sec *s, mt_u32 tag, const mt_u8 **d, mt_u32 *n);
int mrl_parts_ok(const struct mrl_sec *s);

/* -- the mark */
void mrl_mark_make(mt_u8 *m, mt_u32 flags, mt_u32 body_crc);
int mrl_mark_read(const mt_u8 *m, mt_u32 *flags, mt_u32 *body_crc);     /* -> 1 a mark of ours, 0 none */

mt_u32 mrl_be16(const mt_u8 *p);
mt_u32 mrl_be32(const mt_u8 *p);

#endif
