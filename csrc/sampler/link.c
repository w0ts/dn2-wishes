/* The sample link on the ColdFire (v0.16, docs/design/sampling/sampler.md): your samples on the +Drive,
 * loaded into the DSP's pool; the DSP's recordings saved back to the +Drive.
 *
 *   computer --USB SysEx--> smp_rx --> the +Drive's pool image (eMMC, 64 KB at a time)
 *   +Drive --smp_poll, 64 KB a chunk--> the TDM link (smp_tdm, a 124-word packet a period)
 *        --> the pool (DSP DDR); the recorder's commands the same way, into the command block
 *   DSP --SEND, the TDM link back (smp_tdm)--> 64 KB at a time --> the +Drive
 *
 * The +Drive keeps an IMAGE of the pool as the DSP holds it, byte for byte: directory,
 * names, then each sound's frames (dnfw.sampler.live.pool_bytes), and since v0.16 the
 * recorder's slots too. Ours is a region of the eMMC the DN2 never uses: the stock
 * storage code reads and writes nothing above 2,224 MiB (docs/research/storage/drive-storage-research.md);
 * ours starts at sector 0x600000 (3 GiB): a header sector, then the image. Read and
 * written through the stock block driver (0x4012c87a / 0x4012ca60, under its own mutex),
 * and only inside that region and inside the device.
 *
 * Loading: at power-on (and after a send), the image's directory decides what is read:
 * each slot's frames, then the directory last, so no slot points at frames not yet there.
 * Every chunk is checked: the DSP adds up the words it now holds (VERIFY) and the sums
 * must be the ColdFire's own. A chunk that does not check out is sent again; seven times
 * wrong and loading stops (STATUS reports the link down). v0.20: nothing goes by the
 * frame's words any more: the words at 2650.. that v0.14..v0.19 used are the DSP's
 * per-track routing (docs/research/sharc/link-research.md, "Who sets the two tables"), and writing
 * packets there is what made the stock voices buzz after a sample track was used.
 *
 * The TDM link (docs/research/sharc/link-research.md): ColdFire -> DSP in slots 8..15, which stock never
 * fills with data and the DSP never reads; DSP -> ColdFire in slots 14..15, which neither
 * side's stock code touches. Each slot carries a 16-bit unit under the tag byte 0xA5
 * (dnfw.sampler.machines), so either justification of the 24 bits on the wire decodes.
 *
 * SysEx: F0 00 20 3C 7D 01 <pack7 body> F7, over USB only.
 *   request  <u16 seq, u8 cmd, args>        reply  <u16 seq, u8 cmd|0x80, u8 status, data>
 *   1 HELLO   -> u16 proto (3), u32 image bytes the +Drive can hold, u32 pool's DSP address
 *   2 WRITE   u32 offset, data -> into the image being sent (after BEGIN, in order)
 *   3 STATUS  -> u32 image bytes, u32 load state, u32 bytes loaded, u32 chunks retried,
 *                u32 fast link (1 on, 0 set aside), u32 frames
 *   4 CLEAR   -> nothing (kept for the old tool)
 *   5 SAVE    -> nothing to do: the image is the +Drive's (u32 its bytes)
 *   6 LOAD    -> load the +Drive's image into the DSP again
 *   7 FORGET  -> the +Drive's image is marked empty (its header sector zeroed)
 *   8 BEGIN   u32 bytes -> a new image follows (the old one is marked empty first)
 *   9 END     -> the image is complete: its header is written, and it is loaded
 *  24 DIAG    -> v0.34: u32 guard wipes, u32 slot | type << 8, u32 where, u32 slots mask,
 *                u32 periods since the last wipe, u32 load %, u32 load peak (permille),
 *                u32 slots ever skipped for time, u32 periods, u32 frames, then the last
 *                SCAN's: u32 non-finite words, u32 the first one's index (0xFFFFFFFF none),
 *                u32 done (its sequence, low 16, when the range is scanned), u32 its sequence
 *  25 SCAN    u32 DSP byte address, u32 words -> u16 seq: the DSP counts the non-finite
 *                words there, VERIFY_CHUNK a block (docs/research/coldfire/timing-model.md)
 *  26 DROP    u8 folder -> v0.35: an empty library folder (not INCOMING or RECORDED) removed;
 *                status 1 if it is not empty or not there (lib.c, with 16..23)
 *  32 TLM     -> 2026-11-11: the telemetry frame (docs/guides/tools/device-tests.md), 32 words, read only: the build
 *                id, the DSP and ColdFire loads, the heap, the load labels, the insert skips, the
 *                HOLD counters, the A2 filter counts, each slot's cost
 *  44..46    2026-11-23: live control (csrc/livectl/live.c, docs/design/live-control/live-control.md): LIVE, MIXER, STEPS;
 *                47 is the unit's own push (the notes the sequencer plays), never a request; 48 STEP, 49 TRACK
 *                (stage 2, edit.c); 50 SCALE, 51 PATTERNS, 52 SONG (stage 4, info.c, read-only); 53 PLAY, 54 MESSAGE
 *                (stage 5, play.c, msg.c); 55 SCALE SET, 56 MIXER SET, 57 MUTE SET (stage 6, set.c); 58 RECORD (stage 7,
 *                rec.c); 59 CHAIN, 60 PATTERN, 61 TRANSPORT (stage 8, seq.c); 62 JANK PAGE, 64 JANK OPEN (jank.c), 65 LINK
 *                MODE (linkmode.c) (stage 9; 63 JANK KEY and 66 LINK REQUEST are the unit's pushes, never requests)
 *  33..43    2026-11-11: the test channel (csrc/devtest/devtest.c, docs/guides/tools/remote-ui-protocol.md): BUILDINFO,
 *                SWITCH, PEEK, COUNTERS, TRACE, STATE, SCREEN, ARM, KEY, PROFILE (prof.c); a test build only
 *  81 TAILS   u16 K -> up085 (link 10; upstream v0.82's 34, link 9): u32 count, then four entries from K: u16 k, the name's
 *                letters 24..35 (LIST sends 0..23)
 *  82 FTAILS  u8 F -> up085 (upstream v0.82's 35): four folders from F: the name's letters 24..30 (FOLDERS sends 0..23)
 * 102 PAGE    u8 op, u16 from -> 2026-12-25: the library's samples (op 0) or folders (op 1), a long page (lib.c lib_page)
 * 103 RENAME  u8 kind (0 a sample, 1 a folder), u16 k, its name -> 2026-12-25: nothing; refused (1): lib.c smp_lib_name_set
 * 104 USED IN u8 op, ... -> 2026-12-25: which projects use each sample of the library, or an identity set: usedin.c smp_uin_rx
 *  83 PEEK    u32 offset -> up085 (upstream v0.83's 36, its link 10): it, then 112 bytes of the +Drive's pool image there
 *                (read only; status 1 outside the image or while an image is being sent)
 *  27 ENTRY   u8 slot -> v0.35: its 16-byte pool entry (base, frames, rate, format word, little
 *                endian), its 8-byte short name, u32 the pool's DSP address
 *
 * Nothing here writes anything but its own RAM, the eMMC region above and the TDM slots
 * above. It never writes the frame (CTL_FRAME): test_sources checks the C for it.
 */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;
#include "banks.h"                              /* v0.65: global slots, banks B..D's pages */
#include "slice_select.h"
#include "frame.h"                              /* bytes a frame of each format; STEREO */

#define SYSEX_SEND ((int (*)(const u8 *, u32, void *, u32))0x401236D2u)  /* (buf, len, abort*, port) */
#define PORT_USB 2
#define FRAMES (*(volatile u32 *)0x4058F8D4u)

/* dnfw.sampler.machines' constants come from the build (cpage.py's defines): SMP_MIRROR,
 * SMP_POOL_DDR, POOL_BYTES, the link's and the pool's, the recorder's, the commands', the
 * TDM link's */
#if !defined(POOL_BYTES) || !defined(REC_OFFSET) || !defined(REC_END) || !defined(TX_WORDS) || !defined(SMP_MIRROR)
#error "the sampler's constants are passed by the build (dnfw.waverider.cpage)"
#endif
/* v0.22: recordings go into [REC_OFFSET, REC_END) of the pool (96..128 MB), wherever there
 * is room, and into any slot (rec.c's DEST): a directory entry whose frames lie there is a
 * recording, kept on the +Drive and kept when the host tool sends a new image. Yours are
 * below it and above it, to POOL_BYTES (400 MB): the host tool skips the recordings' area. */
#define REC_BYTES (LIB_AREA - REC_OFFSET)         /* v0.23: the slice area follows; v0.26: the tables first; v0.65: banks B..D's pages;
                                                   * 2026-12-20: the lamps' library store (LIB_AREA, below bank B's page) */
/* v0.65: K is a global slot (banks.h): bank A's are DIR's, as before */
#define ENTRY(k) (page_of(G_BANK(k)) + 8u + 16u * G_SLOT(k))
#define NAME(k) (page_of(G_BANK(k)) + NAMES_OFFSET + NAME_BYTES * G_SLOT(k))
_Static_assert(SMP_MIRROR_BYTES >= 0x10000u + 3u * 0x10000u, "the stages fit in our RAM");

#include "../include/reply.h"
#define REPLY_TAIL_AT 0xA9Cu                                        /* 0x800053a4 + 0xa9c: the DSP's status */
/* OS 1.12: stock's SSI buffers moved +0x8000 (not BSS's +0x1000): the TX base is the
 * operand of stock's addi.l at 0x4002608a, 0x4e6e0100 in 1.11 and 0x4e6e8100 in 1.12 (all 8
 * operand sites in the ISR, same addresses in both images); RX is TX - 0x1000 in both.
 * port_os112.py's literal scan skips the 0x4e uncached alias, so these were left at 1.11's. */
#define TDM_TX(h) ((volatile u32 *)(0x4E6E8100u + ((u32)(h) << 11)))
#define TDM_RX(h) ((volatile u32 *)(0x4E6E7100u + ((u32)(h) << 11)))

#ifndef TLM_BUILD
#define TLM_BUILD 0x00470001u                 /* the telemetry frame's build id: 0.47, frame format 1 */
#endif
#define PROTO 10                                /* link 10 (up085: upstream v0.82/v0.83's TAILS 34, FTAILS 35, PEEK 36 renumbered 81, 82, 83: 33..43 are our test channel); link 9 (2026-12-01, upstream v0.79's link 8 renumbered: 32 and 33 are our TLM and test channel): MOVE (77), MOVE FOLDER (78); link 8: READ (11), POOL (14), LIB ENTRY (15): reading back (docs/design/sampling/sampler.md); v0.40: FOLDER IN (30), TREE (31): folders in folders; v0.35: DROP (26); v0.31: the library (16..23); v0.22: 400 MB, the recordings' area a hole */
#define BLK_READ  ((int (*)(u32, u32, void *))0x4012C87Au)          /* (sector, bytes, buf) -> 0 ok */
#define BLK_WRITE ((int (*)(u32, u32, const void *))0x4012CA60u)
#define BLK_READY (*(volatile u32 *)0x4461C68Cu)                    /* the device is up */
#define BLK_SECTORS (*(volatile u32 *)0x4461C6B0u)                  /* its size, sectors */
#ifndef STORE_SECTOR
#define STORE_SECTOR 0x600000u
#endif
#ifndef STORE_FLOOR
#define STORE_FLOOR 0x458000u                                       /* the stock store's end */
#endif
#define STORE_SECTORS (1u + POOL_BYTES / 512u)
#define STORE_MAGIC_V1 0x444E3250u                                  /* 'DN2P' (v0.13..v0.15) */
#define STORE_MAGIC 0x444E3251u                                     /* 'DN2Q' (v0.16) */
#define BANKS_MAGIC 0x314B4E42u                                     /* 'BNK1' (v0.65): words 5..9 of the header */
#define RQ_MAX 600
/* 2026-11-11: 160-byte replies (the test channel's SCREEN chunks). 2026-12-20 (KIT / PRESET STORE wire 2, kitcmd.c LINK_RP):
 * LIST pages of 99 presets, 1,990 B. The limit is stock's USB IN ring, not SYSEX_SEND (it sends any length, 144 B a transfer
 * descriptor): 4,091 B of 4-byte USB MIDI events, 3 SysEx bytes each; a reply as long as this one leaves 1,024 B of it
 * free, the headroom live control's pushes leave stock's own senders (live.c USB_HEADROOM). A reply that does not fit
 * the ring's room at that moment is left out (usbbox.c ubx_send_ok), and the host asks again */
#define RP_MAX 1992u
#define TX_MAX (6u + RP_MAX + (RP_MAX + 6u) / 7u + 1u)
_Static_assert((TX_MAX + 2u) / 3u * 4u <= 4091u - 1024u, "the longest reply leaves stock's senders 1,024 B of the ring");

#define CHUNK 0x10000u                          /* 64 KB */
#define CHUNK_WORDS (CHUNK / 4u)
#define DIR_BYTES DATA_OFFSET                   /* the directory page: directory and names */
_Static_assert(CMD_OFFSET % 4u == 0 && CMD_OFFSET >= 8u + 16u * POOL_SLOTS + NAME_BYTES * POOL_SLOTS,
               "the command block lies after the directory and the names");
#define OVERVIEW_W 100
/* v0.39: the library sample each slot was loaded from (dnfw.sampler.machines LIBID_OFFSET) */
#define LIBID(k) (page_of(G_BANK(k)) + LIBID_OFFSET + 4u * G_SLOT(k))
_Static_assert(LIBID_OFFSET >= META_PTR + 12u && LIBID_OFFSET % 4u == 0 && LIBID_OFFSET + 4u * REC_FIRST <= CMD_OFFSET,
               "the slots' library identities lie between the meta pointer and the command block");
/* the per-track inserts' values (dnfw.inserts.design.GEN_OFFSET; 2026-11-10, two slots a track): the
 * change word, a zero, 56 packed words (32 records x eight 7-bit fields), right after the command block,
 * inside the directory page, which loads never write past CMD_OFFSET (16 x 8 bytes at 0xf80 until then) */
#define INS_OFFSET 0xF18u
#define INS_WORDS 58u
#define INS_REPEAT 3u
#define LOU_WAIT 64u                            /* (load on use) periods a page waits for an inserts' refresh to ride in */
/* 2026-11-11: the send pages' second page (csrc/fxpage): the Delay engine's change word and five float words, the Reverb engine's the same
 * (dnfw.xdly.design.EX), in the directory page's 0xED0..0xEFF, which was BOUNCE's buffer directory's tail (BUF_DIR .. 0xECF; BOUNCE is gone from
 * the ColdFire). Kept in the mirror's page too, so a load's page carries them */
/* 2026-11-13: TAPE's PGAIN, a byte an insert record (csrc/inserts ins_tpg_words; dnfw.inserts.design.TP_PG_DDR), in the
 * READY page after its two words (the arbiter: TABLE_READY + 0x100 .. + 0x120, unread by the table decode; sends and
 * page loads skip it). K_READY writes that whole page once a boot, so these go only after it (smp_tables 2), and once
 * more when it turns 2 */
#define TPG_OFFSET (TABLE_READY + 0x100u)
#define TPG_WORDS 8u
#define FXP_OFFSET 0xED0u
#define FXP_WORDS 12u
_Static_assert(FXP_OFFSET >= 0xE10u + 192u && FXP_OFFSET + 4u * FXP_WORDS <= CMD_OFFSET,
               "the second pages' values lie after BOUNCE's buffer directory, before the command block");
_Static_assert(INS_OFFSET >= CMD_OFFSET + 4u * CMD_WORDS && INS_OFFSET + 4u * INS_WORDS <= DIR_BYTES,
               "the inserts' values lie after the command block, inside the directory page");

/* our RAM (the mirror's 5 MB, laid out anew in v0.16) */
#define DIR ((u8 *)SMP_MIRROR)                                      /* the image's directory page */
#define OVERVIEW ((u8 *)(SMP_MIRROR + 0x1000u))                     /* 128 x 100 column peaks */
#define SLICE_MAX 64                                                /* v0.19, SLICE: a slot's slices */
#define SLICECOL ((u8 *)(SMP_MIRROR + 0x5000u))                     /* 128 x 64 slice starts, columns */
_Static_assert(0x1000u + POOL_SLOTS * OVERVIEW_W <= 0x5000u && 0x5000u + POOL_SLOTS * SLICE_MAX <= 0x10000u,
               "the overview and the slice columns fit below the stages");
#define STAGE(k) ((u8 *)(SMP_MIRROR + 0x10000u + (u32)(k) * CHUNK))   /* 0: loading, 1: saving, 2: upload, 3: analysis */
/* v0.23: the slice area's copy (SLICE_TABLE_BYTES a slot), the analysis' envelope and its
 * fine waveform */
#define SLICE_TB 768u
#define SLAREA_BYTES (POOL_SLOTS * SLICE_TB)
#define SLAREA ((u8 *)(SMP_MIRROR + 0x50000u))
#define ENV_MAX 16384u
#define ENV ((u32 *)(SMP_MIRROR + 0x68000u))
#define HIRES_W 1024u
#define HIRES ((u8 *)(SMP_MIRROR + 0x78000u))
_Static_assert(0x50000u + SLAREA_BYTES <= 0x68000u && 0x68000u + 4u * ENV_MAX <= 0x78000u
               && 0x78000u + HIRES_W <= SMP_MIRROR_BYTES, "the slice editor's RAM fits");
_Static_assert(SLICE_AREA + SLAREA_BYTES <= REC_END && SLICE_AREA % 512u == 0, "the slice area");

/* v0.65 banks: a page's RAM (A: DIR; B..D: BANK_RAM's copies) and its offset in the pool; a global
 * slot's overview, slice columns, slice table (its RAM copy and its pool offset) */
static u8 *page_of(u32 b) { return b ? BPAGE(b) : DIR; }
static u32 page_off(u32 b) { return b ? BPAGE_OFF(b) : 0u; }
#define OVW(k) ((u32)(k) < POOL_SLOTS ? OVERVIEW + OVERVIEW_W * (u32)(k) : BOVERVIEW(k))
#define SCOL(k) ((u32)(k) < POOL_SLOTS ? SLICECOL + SLICE_MAX * (u32)(k) : BSLICECOL(k))
#define SLTB(k) ((G_BANK(k) ? BPAGE(G_BANK(k)) + BANK_SLICES : SLAREA) + SLICE_TB * G_SLOT(k))
#define SLOFF(k) ((G_BANK(k) ? BPAGE_OFF(G_BANK(k)) + BANK_SLICES : SLICE_AREA) + SLICE_TB * G_SLOT(k))
_Static_assert(BANK_SLICES + SLAREA_BYTES <= BANK_PAGE && BANK_META + 0x2000u <= BANK_SLICES, "a bank's page");
/* banks B..D in use: not while an old recording lies where their pages go (smp_bank_blocked) */
int smp_bank_blocked __attribute__((section(".data"))) = 0;
extern int smp_dir_ok;
int smp_bank_live(int b)
{
    if (b == 0)
        return 1;
    if (b < 0 || b >= BANK_N || smp_bank_blocked || !smp_dir_ok)
        return 0;
    /* nor while another project's list names frames there (an older firmware's recording):
     * the pages are never written over them (pools.c's reserved extents; smp_pl_banks_clash: that question's answer,
     * kept while the extents are the same, 2026-12-17) */
    extern int smp_pl_banks_clash(void);
    if (smp_pl_banks_clash())
        return 0;
    const u8 *p = BPAGE(b);
    return ((u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24) == BANK_MAGIC;
}
/* the RAM a pool offset's bytes come from, for the pages and the slice areas: 0 none */
static u8 *ram_of(u32 off)
{
    if (off < DIR_BYTES)
        return DIR + off;
    if (off >= SLICE_AREA && off < SLICE_AREA + SLAREA_BYTES)
        return SLAREA + (off - SLICE_AREA);
    if (off >= BANK_AREA && off < BANK_AREA + 3u * BANK_PAGE)
        return BPAGE(1u + (off - BANK_AREA) / BANK_PAGE) + (off - BANK_AREA) % BANK_PAGE;
    return 0;
}

static u8 rq[RQ_MAX] __attribute__((section(".data")));
/* v0.40: the longest reply, LIST's four entries, is 132 bytes (4 + 4 + 4 x 31): rp was 96 and
 * LIST ran on into rq (read before, so harmless, but never meant). Packed, 132 fits TX_MAX */
static u8 rp[RP_MAX] __attribute__((section(".data")));   /* 2026-11-11: 160, the test channel's (devtest.c); RP_MAX above */
static u8 tx[TX_MAX] __attribute__((section(".data")));
#ifdef WR_SEC_LINK_HDR                                  /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC, 2026-12-12); one sector */
static u32 *const hdr = (u32 *)WR_SEC_LINK_HDR;
#else
static u32 hdr[128] __attribute__((section(".data"), aligned(16)));   /* one sector */
#endif
int smp_booted __attribute__((section(".data"))) = 0;
u32 smp_cmds __attribute__((section(".data"))) = 0;                /* commands sent */
u32 smp_hi __attribute__((section(".data"))) = 0;                  /* the image's bytes (0: none) */
u32 smp_walk __attribute__((section(".data"))) = 0;                /* bytes loaded into the DSP */
int smp_dir_ok __attribute__((section(".data"))) = 0;            /* DIR holds a whole directory */
#define dir_ok smp_dir_ok
/* v0.22: the DSP's RAM check this power-on (dnfw.sampler.machines.CMD_PROBE): until it has
 * passed, nothing loads past RAM_PROVEN (what ran on the instrument before v0.22) */
/* 2026-11-19: the check is sent only once the DSP's status checks out (our DSP program runs: on the unit
 * it came up ~1,500 periods after the ColdFire's first, and the one probe sent at period 92 was lost),
 * and sent again, a new sequence, while the DSP has not taken it */
int smp_ram __attribute__((section(".data"))) = 0;               /* 0 not yet, 1 passed, 2 failed, 3 no answer */
static u32 ram_top __attribute__((section(".data"))) = RAM_PROVEN;
#define RAM_SEQS 8u                                              /* the probes sent lately: any may be the one taken */
static u32 ram_seqs[RAM_SEQS] __attribute__((section(".data"))) = {0};
static u32 ram_sent_n __attribute__((section(".data"))) = 0;     /* probes sent this power-on */
static u32 ram_boot __attribute__((section(".data"))) = 0;       /* periods at smp_boot's start */
static u32 ram_first __attribute__((section(".data"))) = 0;      /* periods at the first probe sent */
static u32 ram_last __attribute__((section(".data"))) = 0;       /* periods at the last probe sent */
u32 smp_ram_at __attribute__((section(".data"))) = 0;            /* periods at the verdict (for the checks) */
static int rec_keep __attribute__((section(".data"))) = 0;        /* a send merges DIR's recordings (v0.22) */

static u32 checksum(const u8 *p, u32 n)
{
    u32 a = 1, b = 0;
    for (u32 k = 0; k < n; k++) {
        a += p[k];
        b += a;
    }
    return b << 16 ^ a;
}

u32 le32(const u8 *p)                           /* one copy in the chunk (room, 2026-12-05): le32 / put_le32 / put32 / get32, used by others */
{
    return p[0] | p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
}

void put_le32(u8 *p, u32 v)
{
    p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24;
}

/* -- commands to the DSP: a queue, each sent for a few frames ------------------------------ */

#define CMDQ 8
#ifndef CMD_WORDS
#define CMD_WORDS 6u
#endif
#define CMD_REPEAT 8u
static volatile u32 cmdq[CMDQ][6] __attribute__((section(".data")));
static volatile u32 cmd_head __attribute__((section(".data"))) = 0;   /* written by the UI */
static volatile u32 cmd_tail __attribute__((section(".data"))) = 0;   /* by the audio ISR */
static volatile u32 cmd_left __attribute__((section(".data"))) = 0;
static u32 cmd_seq __attribute__((section(".data"))) = 0;

/* the DSP's next command (dnfw.sampler.program.recorder); -> its sequence number, which
 * the DSP acts on once. A full queue drops the oldest. */
static void span_drop(u32 lo, u32 hi);
/* v0.41: the UI's sequence numbers keep bit 15 of their low half clear: a buffer take's
 * (rectrig.c) has it set, and the DSP echoes the low half (rec.c tells them apart by it) */
static u32 next_seq(void)
{
    ++cmd_seq;
    if (cmd_seq & 0x8000u)
        cmd_seq += 0x8000u;
    return cmd_seq;
}

/* v0.41 (QREC, rectrig.c): a command's words with its sequence number, not queued: the
 * audio interrupt sends it at its boundary (smp_tdm) -> the sequence number */
u32 smp_command_words(u32 *w, u32 cmd, u32 src, u32 chan, u32 thres, u32 dest_frames)
{
    if (cmd == 1 || cmd == 2 || cmd == 5)
        span_drop(REC_OFFSET, REC_END);
    w[0] = next_seq();
    w[1] = cmd;
    w[2] = src;
    w[3] = chan;
    w[4] = thres;
    w[5] = dest_frames;
    smp_cmds++;
    return w[0];
}

u32 smp_command(u32 cmd, u32 src, u32 chan, u32 thres, u32 dest_frames)
{
    if (cmd == 1 || cmd == 2 || cmd == 5)       /* v0.38: ARM, NOW, ARM_PLAY: the DSP writes there */
        span_drop(REC_OFFSET, REC_END);
    u32 h = cmd_head;
    if (h - cmd_tail >= CMDQ)
        cmd_tail = h - CMDQ + 1;
    volatile u32 *c = cmdq[h % CMDQ];
    c[0] = next_seq();
    c[1] = cmd;
    c[2] = src;
    c[3] = chan;
    c[4] = thres;
    c[5] = dest_frames;
    smp_cmds++;
    cmd_head = h + 1;
    return cmd_seq;
}

/* the DSP's status from the SPI reply's tail, if it checks out: 16 halves */
int smp_status(u16 *out)
{
    u32 sum = LINK_SEED, at;
    do {                                        /* (2026-12-02, reply.h) a flip meanwhile (a task preempted by the
                                                   audio interrupt): the newer reply, read again */
        at = REPLY_AT(REPLY_TAIL_AT);
        for (int k = 0; k < 16; k++)
            out[k] = ((volatile u16 *)at)[k];
    } while (at != REPLY_AT(REPLY_TAIL_AT));
    for (int k = 0; k < 15; k++)
        sum += out[k];
    return (out[0] & 0xFF00u) == STATUS_MAGIC && (u16)sum == out[15];
}

/* -- what is being sent to the DSP: a job of pool words, from a stage ------------------------ */

static const u8 *volatile job_data __attribute__((section(".data"))) = 0;
static volatile u32 job_base __attribute__((section(".data"))) = 0;   /* its first word's offset */
static volatile u32 job_n __attribute__((section(".data"))) = 0;      /* its words */
static volatile u32 job_fast_next __attribute__((section(".data"))) = 0;
static volatile int fast_on __attribute__((section(".data"))) = 1;   /* the TDM link: 0 once a load gave up */
static volatile u32 rx_seq __attribute__((section(".data"))) = 0;
u32 smp_tdm_sent __attribute__((section(".data"))) = 0;
u32 smp_tdm_heard __attribute__((section(".data"))) = 0;

/* from the audio ISR (hooks.S, smp_tdm_hook), every period, after stock has filled its
 * half H of the transmit window: our packet into slots 8..15; and the DSP's, if any, out
 * of slots 14..15 of the receive window */
static volatile u8 *rx_dest __attribute__((section(".data"))) = 0; /* where SEND's words go */
static volatile u32 rx_base __attribute__((section(".data"))) = 0;   /* their first word's offset */
static volatile u32 rx_n __attribute__((section(".data"))) = 0;
static volatile u32 rx_have[CHUNK_WORDS / TX_WORDS / 32 + 1] __attribute__((section(".data")));

volatile u32 smp_periods __attribute__((section(".data"))) = 0;   /* smp_tdm's calls */
#define periods smp_periods
/* v0.25: each track's play position as the DSP last sent it (POS_NONE: none; else its
 * fraction of the sample x POS_ONE), and when (periods) */
volatile u16 smp_pos[16] __attribute__((section(".data"))) = {0};
volatile u32 smp_pos_at __attribute__((section(".data"))) = 0;
/* v0.40: when each voice's note began (periods): its position appeared, or jumped (a new
 * note on the same voice), as the DSP's packets show it */
volatile u32 smp_pos_born[16] __attribute__((section(".data"))) = {0};
#define POS_JUMP (POS_ONE / 8u)                 /* more than any packet's advance: a new note */

void smp_pos_in(const volatile u16 *p)          /* the 16 voices' positions of a DSP packet */
{
    for (int t = 0; t < 16; t++) {
        u32 nv = p[t], ov = smp_pos[t];
        if (nv != POS_NONE && (ov == POS_NONE || (nv > ov ? nv - ov : ov - nv) > POS_JUMP))
            smp_pos_born[t] = periods;
        smp_pos[t] = (u16)nv;
    }
    smp_pos_at = periods;
}
/* v0.30: when the DSP's frame guard last left each slot silent (periods, 0 never): the
 * PERC and Monomachine pages show CPU, in place of the tempo, while any is recent (a user: VO-6 went silent after a
 * second -- this tells a DSP-time skip from anything else) */
volatile u32 smp_skip_at[16] __attribute__((section(".data"))) = {0};

int smp_skipped(int t)                          /* skipped within the last half second */
{
    if (t < 0 || t > 15 || !smp_skip_at[t])
        return 0;
    return (int)(periods - smp_skip_at[t]) < 750;   /* v0.40 review: signed (the stamp is | 1) */
}

/* v0.32: the DSP's load, the peak of the last half second, from the idle packets (unit 18,
 * permille; dnfw.perc.guard.meter); -1 while none came in the last second */
volatile u32 smp_load_peak __attribute__((section(".data"))) = 0;
volatile u32 smp_load_at __attribute__((section(".data"))) = 0;
volatile u32 smp_load_seen __attribute__((section(".data"))) = 0;

/* v0.34: the DSP's output guard's record (dnfw.perc.guard BLOWN_*; docs/research/coldfire/timing-model.md):
 * from the idle packets' units 19..22. A voice that went non-finite was wiped; this says
 * which, its machine, and where its memory first held a non-finite word, so the unit itself
 * can say what poisons a voice (the owner's O13: P-I machines dead on the same voices) */
volatile u32 smp_blown_count __attribute__((section(".data"))) = 0;   /* the DSP's count (16-bit) */
volatile u32 smp_blown_info __attribute__((section(".data"))) = 0;    /* slot | type << 8 */
volatile u32 smp_blown_where __attribute__((section(".data"))) = 0xFFFF;
volatile u32 smp_blown_mask __attribute__((section(".data"))) = 0;    /* slots, cumulative this power-on */
volatile u32 smp_blown_at __attribute__((section(".data"))) = 0;      /* periods | 1 when the count last moved */
static u32 scan_seq __attribute__((section(".data"))) = 0;           /* the last SCAN's sequence (SysEx 25) */

int smp_blown_recent(void)                      /* the last two seconds */
{
    return smp_blown_at && (int)(periods - smp_blown_at) < 3000;   /* v0.40 review: signed */
}

int smp_dsp_load(void)
{
    if (!smp_load_seen || (int)(periods - smp_load_seen) > 1500)  /* v0.40 review: signed */
        return -1;
    return (int)((smp_load_peak + 5u) / 10u);      /* percent */
}

/* 2026-11-10: the DSP's count of insert blocks passed through for time (unit 23, guard INS_SKIPS),
 * and when it last moved (periods | 1, 0 never) */
volatile u32 smp_ins_skips __attribute__((section(".data"))) = 0;
volatile u32 smp_ins_skip_at __attribute__((section(".data"))) = 0;
/* 2026-11-12 (round 13): units 42..57, the insert blocks left out per type (guard.INS_TSKIP: types 0..13, then the
 * inserts' gate's two counts), low 16 bits, cumulative; DIAG (cmd 24) sends them after its words */
volatile u16 smp_ins_tskip[16] __attribute__((section(".data"))) = {0};
/* units 58..61, each insert pass's least room before its deadline since the last packet (the A2 filters, pre, post,
 * bus: room = unit x 16 - 2^19 cycles; 0xFFFF none seen), unit 62 the guard's TAIL / 16 (DIAG sends them too) */
volatile u16 smp_ins_room[4] __attribute__((section(".data"))) = {0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF};
volatile u16 smp_ins_tail __attribute__((section(".data"))) = 0;
/* 2026-11-13 (the VOICE BUDGET, csrc/load): the same rooms as the LAST idle packet gave them (not held to the least),
 * and when (periods | 1; 0 never): the budget's measure of what the DSP can still take */
volatile u16 smp_room_now[4] __attribute__((section(".data"))) = {0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF};
volatile u32 smp_room_at __attribute__((section(".data"))) = 0;

int smp_skipped_any(void)                       /* any voice, or an insert block, within the last half second */
{
    for (int t = 0; t < 16; t++)
        if (smp_skipped(t))
            return 1;
    return smp_ins_skip_at && (int)(periods - smp_ins_skip_at) < 750;
}

/* 2026-11-11 (the telemetry frame, SysEx 32): the DSP's per-slot cost / 16 (units 24..39) and the A2
 * filter pass's voices filtered and left dry (units 40, 41), as the last idle packet sent them.
 * A slot's cost is never 0 once our voices run: the guard runs every slot's voice code every block,
 * sounding or not (measured on the unit 2026-11-11 21:40, cycles a block: idle 1,300..1,500 (one
 * 2,880), a held note 16,000..28,000, just after its release 2,300..3,300). So the frame's "slots
 * sounding" (word 23) counts the slots over TLM_SOUNDING, not the slots with a cost. */
#define TLM_SOUNDING (8000u / 16u)
volatile u16 smp_tlm_cost[16] __attribute__((section(".data"))) = {0};
/* 2026-11-26 (link-wd): the DSP's frame guard record from its link packets (LK_MAGIC, every 64th idle packet, on the
 * TDM link: it arrives with the SPI link dead): DROPS, DROP_MASK, SAME, SPI_PAGE, SPI_NEW, SPI_RUN, SPI_RUN_MAX, the
 * last frame counter, blocks with no new frame now and the most, STALE, FADES, FADE_MASK, IN_MASK (dnfw.perc.fresh,
 * each held at 0xFFFF);
 * smp_lk_at the period of the last one (| 1), smp_lk_n how many came. Nothing in the firmware reads them. */
volatile u16 smp_lk[LK_UNITS] __attribute__((section(".data"))) = {0};
volatile u32 smp_lk_at __attribute__((section(".data"))) = 0;
volatile u32 smp_lk_n __attribute__((section(".data"))) = 0;
volatile u16 smp_tlm_nfil __attribute__((section(".data"))) = 0;
volatile u16 smp_tlm_ndry __attribute__((section(".data"))) = 0;

/* track T's playhead as a fraction x POS_ONE, or -1: none (nothing playing, or no news from
 * the DSP for a while) */
/* v0.30: the DSP sends a position per VOICE (its slot's state), not per track; with the
 * DN2's voice allocation track t's notes play on any voice (docs/research/sharc/link-research.md: the
 * ColdFire's slot -> track table 0x80005308, which the frame builder sends as the DSP's
 * routing). v0.25..v0.29 drew voice t's position for track t: right only while voice t
 * played track t (the owner: the playing-slice marker lagged the sound). Now the voices
 * the table gives to track t, the newest note's; none there: voice t's, as before.
 * v0.40 (owner: "the slice machine's on-screen indicators are a little slow to catch up"):
 * v0.30..v0.39 took the voice whose position was LOWEST as the newest note's: on SLICE, a
 * slice later in the sample played after an earlier one (still sounding on its voice, its
 * release) was not shown until the earlier one ended. Now the voice whose note began last
 * (smp_pos_born), the lowest position only between notes begun in the same period. */
#define SLOT_TRACK ((volatile u32 *)0x80005308u)
int smp_playhead(int t)
{
    if (t < 0 || t > 15 || periods - smp_pos_at > 64u)
        return -1;
    u32 best = POS_NONE, age = 0;
    for (int v = 0; v < 16; v++) {
        u32 tr = SLOT_TRACK[v], pos = smp_pos[v], a = periods - smp_pos_born[v];
        if (tr != (u32)t || pos == POS_NONE)
            continue;
        if (best == POS_NONE || a < age || (a == age && pos < best)) {
            best = pos;
            age = a;
        }
    }
    if (best == POS_NONE)
        best = smp_pos[t];
    return best == POS_NONE ? -1 : (int)best;
}

/* v0.38 (pools.c): a project LOAD or NEW in the OS's task bumps smp_blank_req (hooks.S);
 * the next packets, ahead of any job, empty the DSP's 128 directory entries, so from the
 * moment the OS starts on another project no sample track plays the old pool's samples.
 * Not checked (pools.c's K_BLANK, checked, follows); the job in flight is sent again. */
volatile u32 smp_blank_req __attribute__((section(".data"))) = 0;
static u32 blank_seen __attribute__((section(".data"))) = 0;
static u32 blank_left __attribute__((section(".data"))) = 0;
#define ENTRY_WORDS (4u * POOL_SLOTS)
#define BLANK_PACKETS ((ENTRY_WORDS + RX_WORDS - 1u) / RX_WORDS)
u32 smp_blank_sent __attribute__((section(".data"))) = 0;

/* v0.41 (rectrig.c): a REC trig's command, and a QREC take's at its boundary, each sent as a
 * queued one is (CMD_REPEAT packets), ahead of the queue but never in the middle of a queued
 * command's repeats (the DSP would take that one again after: a STOP would end the take) */
extern volatile u32 rt_w[6], rt_gen, q_w[6], q_fire;
static u32 rt_seen __attribute__((section(".data"))) = 0;
static u32 q_seen __attribute__((section(".data"))) = 0;
static u32 rt_left __attribute__((section(".data"))) = 0;
static u32 rt_cw[CMD_WORDS] __attribute__((section(".data")));
u32 smp_rt_sent __attribute__((section(".data"))) = 0;     /* (for the checks) */

static int rt_take(volatile u32 *w, volatile u32 *gen, u32 *seen)
{
    u32 g = *gen;
    if (g == *seen)
        return 0;
    for (int j = 0; j < CMD_WORDS; j++)
        rt_cw[j] = w[j];
    if (*gen != g)
        return 0;                               /* rewritten as it was read: the next period */
    *seen = g;
    rt_left = CMD_REPEAT;
    return 1;
}

u32 smp_rx_sh __attribute__((section(".data"))) = 0;
u32 f2_sent __attribute__((section(".data"))) = 0;      /* 2026-11-22: FILTER 2's packets sent (the checks; 2026-11-26:
                                                         * two a change, the slots and the header) */
u32 as_sent __attribute__((section(".data"))) = 0;     /* 2026-11-20: AMP ON/OFF's mask the DSP was last sent (the checks) */   /* the receive slots' justification (scope.c) */

/* the second page's words: a directory page job (loads, the power-on page) wrote over them, send again after it;
 * and whether the DSP holds non-default ones (smp_tdm) */
static u32 fxp_pending __attribute__((section(".data"))) = 0;
static int fxp_sent_active __attribute__((section(".data"))) = 0;

/* (2.0 load on use, smp_tdm) the inserts' packet is due: taken here (*W, *OFF); CAN a request page waits and no other kind
 * does -> 2 the page goes in its place, the packet being only a refresh (neither change word moved; one of them moves by 1
 * when its area's words differ from its last packet's), else 1 the inserts' packet goes. In the padding before a hot pin
 * (cpage.HOT lou_ride): smp_tdm stays within its own */
__attribute__((noinline)) int lou_ride(const u32 **w, u32 *off, int can)
{
    extern u32 ins_chg, ins_chg2;               /* (csrc/inserts: the change words last sent) */
    extern const u32 *ins_take(u32 *off);
    u32 c = ins_chg + ins_chg2;
    *w = ins_take(off);
    return can && c == ins_chg + ins_chg2 ? 2 : 1;
}

/* csrc/stocklink (skl_tx_after): a packet sent writes every unit 0..255, all of slots 8..15 in all 32 frames */
_Static_assert(4u + 2u * RX_WORDS == 252u, "stocklink: a sent packet fills TDM slots 8..15 of every frame");

void smp_tdm(u32 h)
{
    periods++;                                  /* (2.0 load on use plans in the UI pass, lou.c lou_poll: 2026-12-15, the click) */
    extern void scope_tap(u32 h);
    scope_tap(h);                               /* the oscilloscope (csrc/scope): reads only */
    u32 cw[CMD_WORDS];
    if (smp_blank_req != blank_seen) {
        blank_seen = smp_blank_req;
        blank_left = BLANK_PACKETS;
        job_fast_next = job_n;                  /* (its check fails: the loader sends it again) */
    }
    if (!rt_left && !cmd_left && !rt_take(rt_w, &rt_gen, &rt_seen))
        rt_take(q_w, &q_fire, &q_seen);
    int is_rt = rt_left != 0;
    int is_cmd = is_rt || cmd_tail != cmd_head;
    /* the per-track inserts' values (csrc/inserts): INS_WORDS at INS_OFFSET. (2026-11-20, the User: their knobs locked and
     * modulated) one group of 4 records packed every block, every group every 8 blocks (ins_period: the same work with
     * or without modulation), and one packet every 8 blocks in a fixed phase, after the last group (only a command goes
     * first); its change word moves only when its words differ. A lost packet: the next carries the same. A trig that
     * changes a track's locked values sends its group in the next block (ins_urgent). (Until then: after each change,
     * INS_REPEAT times) */
    extern void ins_period(void);
    extern int ins_due;
    extern const u32 *ins_take(u32 *off);   /* (2026-11-28: area 1, then area 2 the next send) */
    ins_period();
    const u32 *ins_w = 0;
    u32 ins_off = INS_OFFSET;
    int ins_left = !is_cmd && ins_due;          /* (the kinds below wait while it is due) */
    /* the send pages' second page (csrc/fxpage): after a change of its values, and after a directory page job that
     * covered its words (a load's page writes zeros there); only when something is not at its default, or the DSP
     * holds words that are not (the DSP reads a change word 0 as the old constants): nothing is sent at power-on or
     * for a project that never used the page. Not in the mirror's page: the mirror is the image, checksummed */
    extern u32 fxp_gen;
    extern void fxp_words(u32 *w);
    extern int fxp_active(void);
    static u32 fxp_seen_gen __attribute__((section(".data"))) = 0;
    static u32 fxp_left __attribute__((section(".data"))) = 0;
    static u32 fxp_w[FXP_WORDS] __attribute__((section(".data")));
    int job_running = job_data && job_fast_next < job_n;
    if (!is_cmd && !ins_left && !fxp_left && (fxp_gen != fxp_seen_gen || (fxp_pending && !job_running))) {
        fxp_seen_gen = fxp_gen;
        fxp_pending = 0;
        int act = fxp_active();
        if (act || fxp_sent_active) {
            fxp_words(fxp_w);
            fxp_sent_active = act;
            fxp_left = INS_REPEAT;
        }
    }
    extern u32 ins_tpg_gen, ins_tpg_w[TPG_WORDS];   /* (2026-11-20) TAPE's PGAIN, its own change word (csrc/inserts) */
    extern int smp_tables;
    static u32 tpg_seen __attribute__((section(".data"))) = 0;
    static u32 tpg_left __attribute__((section(".data"))) = 0;
    static int tpg_after_ready __attribute__((section(".data"))) = 0;
    static u32 tpg_w[TPG_WORDS] __attribute__((section(".data")));
    if (!is_cmd && !ins_left && !fxp_left && !tpg_left && smp_tables == 2 && (ins_tpg_gen != tpg_seen || !tpg_after_ready)) {
        tpg_seen = ins_tpg_gen;
        tpg_after_ready = 1;
        for (u32 k = 0; k < TPG_WORDS; k++)
            tpg_w[k] = ins_tpg_w[k];
        tpg_left = INS_REPEAT;
    }
    /* 2026-11-20 (the mixer meters, csrc/meter/mixer.c): LV_WANT (or 0) at LV_WANT_OFF, the READY page's word after
     * TAPE's PGAIN words, while a mixer page with meters is up: the DSP sends its levels packets only then. After the
     * READY page (smp_tables 2, which zeroes it), at each change, INS_REPEAT times; and again every 2 s while asked
     * (a lost packet heals) */
    extern volatile u32 mix_want;
    static u32 lvw_sent __attribute__((section(".data"))) = 0;
    static u32 lvw_left __attribute__((section(".data"))) = 0;
    static u32 lvw_at __attribute__((section(".data"))) = 0;
    static u32 lvw_w __attribute__((section(".data"))) = 0;
    if (!is_cmd && !ins_left && !fxp_left && !tpg_left && !lvw_left && smp_tables == 2) {
        u32 want = mix_want ? 1u : 0u;
        if (want != lvw_sent || (want && periods - lvw_at >= 3000u)) {
            lvw_sent = want;
            lvw_at = periods;
            lvw_w = want ? LV_WANT : 0u;
            lvw_left = INS_REPEAT;
        }
    }
    /* 2026-11-20 (AMP ON/OFF, csrc/msel/ampsw.c): AS_MAGIC | as_mask (the tracks whose sound is a drum with AMP OFF) at
     * AS_POOL_OFF, the READY page's word after LV_WANT's (ampsw.asm reads it every block). After the READY page
     * (smp_tables 2, which zeroes it), at each change, INS_REPEAT times; and every 2 s while a bit is set */
    extern u32 as_mask;
    static u32 asw_left __attribute__((section(".data"))) = 0;
    static u32 asw_at __attribute__((section(".data"))) = 0;
    static u32 asw_w __attribute__((section(".data"))) = 0;
    static int asw_ready __attribute__((section(".data"))) = 0;
    if (!is_cmd && !ins_left && !fxp_left && !tpg_left && !lvw_left && !asw_left && smp_tables == 2) {
        u32 m = as_mask & 0xFFFFu;
        if (!asw_ready || m != as_sent || (m && periods - asw_at >= 3000u)) {
            asw_ready = 1;
            as_sent = m;
            asw_at = periods;
            asw_w = AS_MAGIC | m;
            asw_left = INS_REPEAT;
        }
    }
    /* 2026-11-22 (FILTER 2, csrc/filter2/f2.c): its words for f2.asm (it reads them every block). After the READY page
     * (smp_tables 2, which zeroes its header: every slot off), when they moved, at most every 2 periods, every 4 while a
     * sample job runs (the User: the loads keep most packets); once (a lost packet: the next change, or the heal every
     * 2 s while a voice is ON). 2026-11-26 (4 words a slot, dnfw.filter2.design): two packets, the slots' F2_SLOT_WORDS
     * at F2_SLOTS_OFF (the pool's area after PARA's rows, not zeroed at boot) first, then the header's F2_HDR_WORDS
     * (MAGIC | counter, ON | PAR) at F2_POOL_OFF (the READY page's words after AMP ON/OFF's): a header never reaches the
     * DSP ahead of its slots */
    extern int f2_take(u32 *w, u32 *seen);
    static u32 f2_seen __attribute__((section(".data"))) = 0;
    static u32 f2_left __attribute__((section(".data"))) = 0;
    static u32 f2_at __attribute__((section(".data"))) = 0;
    static u32 f2_heal __attribute__((section(".data"))) = 0;
    static u32 f2_w[F2_WORDS] __attribute__((section(".data")));
    if (!is_cmd && !ins_left && !fxp_left && !tpg_left && !lvw_left && !asw_left && !f2_left && smp_tables == 2
        && periods - f2_at >= (job_running ? 4u : 2u)) {
        if (f2_w[1] && periods - f2_heal >= 3000u)
            f2_seen--;                          /* (the heal: the same words again) */
        if (f2_take(f2_w, &f2_seen)) {
            f2_at = f2_heal = periods;
            f2_left = 2;                        /* the slots, then the header */
        }
    }
    /* 2026-11-28 (the debug monitor's DSP mailbox, csrc/devtest/monitor.c, dnfw.waverider.mbx): its two request words
     * for mbx.asm (it reads them every block) at MBX_POOL_OFF, the READY page's words after FILTER 2's. Sent when the
     * monitor has a new request, INS_REPEAT times (a lost packet: the next ones), after every other kind */
    extern int mbx_take(u32 *w);
    static u32 mbx_left __attribute__((section(".data"))) = 0;
    static u32 mbx_w[2] __attribute__((section(".data")));
    if (!is_cmd && !ins_left && !fxp_left && !tpg_left && !lvw_left && !asw_left && !f2_left && !mbx_left && smp_tables == 2
        && mbx_take(mbx_w))
        mbx_left = INS_REPEAT;
    /* (2.0 load on use, csrc/sampler/lou.c) its request page, 4 + 2 m words at LOU_REQ_OFF (wr_ld reads it every block
     * and acts on a seq once): INS_REPEAT times (a lost packet: the next ones; no answer in 1 s: lou.c asks again); taken
     * here, sent below */
    extern u32 lou_take(const u32 **w);
    extern u32 lou_left;                        /* (lou.c's: it plans nothing while the last page still goes out) */
    static u32 lou_n __attribute__((section(".data"))) = 0;
    static const u32 *lou_w __attribute__((section(".data"))) = 0;
    if (!lou_left && smp_tables == 2 && (lou_n = lou_take(&lou_w)) != 0u)
        lou_left = INS_REPEAT;
    /* (2026-11-16..17 the TDM link sent PARA's chord rows here; since 2026-11-17 they ride in each voice's own frame
     * words, csrc/para/one.c pv_out: the link's row came a period or more after the voice's note-on) */
    /* (2026-12-23, louisr: a packet of its own cost ~1,900 instructions in its period, 3 times a request; the limit is 300)
     * the page takes the place of a packet that goes anyway: the inserts' packet (every 8 periods, area 1 then area 2)
     * when it is only a refresh (lou_ride: the DSP holds its words already; it is dropped as a lost packet would be, the
     * next refresh 8 periods later). The page then reaches the DSP within ~8 periods of its plan (was the next period).
     * A page that found no refresh in LOU_WAIT periods (the inserts' words changing at every packet: modulation) goes in
     * a packet of its own, as before */
    extern u32 lou_sent_at;                     /* (lou.c's: the period it posted the page) */
    int can = lou_left && !is_cmd && !(fxp_left | tpg_left | lvw_left | asw_left | f2_left | mbx_left);
    int slot = ins_left ? lou_ride(&ins_w, &ins_off, can) : can && periods - lou_sent_at >= LOU_WAIT ? 2 : 0;
    int is_ins = slot & 1;
    int is_fxp = !is_cmd && !is_ins && fxp_left;
    int is_tpg = !is_cmd && !is_ins && !is_fxp && tpg_left;
    int is_lvw = !is_cmd && !is_ins && !is_fxp && !is_tpg && lvw_left;
    int is_asw = !is_cmd && !is_ins && !is_fxp && !is_tpg && !is_lvw && asw_left;
    int is_f2 = !is_cmd && !is_ins && !is_fxp && !is_tpg && !is_lvw && !is_asw && f2_left;
    int is_mbx = !is_cmd && !is_ins && !is_fxp && !is_tpg && !is_lvw && !is_asw && !is_f2 && mbx_left;
    int is_lou = slot >> 1;                     /* (lou_ride: no other kind waits) */
    int is_blank = !is_cmd && !is_ins && !is_fxp && !is_tpg && !is_lvw && !is_asw && !is_f2 && !is_mbx && !is_lou
                   && blank_left;
    if (is_rt)
        for (int j = 0; j < CMD_WORDS; j++)
            cw[j] = rt_cw[j];
    else if (is_cmd)                            /* a command first: the command block's words */
        for (int j = 0; j < CMD_WORDS; j++)
            cw[j] = cmdq[cmd_tail % CMDQ][j];
    if (is_cmd || is_ins || is_fxp || is_tpg || is_lvw || is_asw || is_f2 || is_mbx || is_lou || is_blank
        || (job_data && job_fast_next < job_n)) {
        volatile u32 *t = TDM_TX(h);
        u32 k = job_fast_next, n = job_n - k, off = job_base + k;
        if (is_cmd) {
            k = 0;
            n = CMD_WORDS;
            off = CMD_OFFSET / 4u;
        } else if (is_ins) {
            k = 0;
            n = INS_WORDS;
            off = ins_off / 4u;
        } else if (is_fxp) {
            k = 0;
            n = FXP_WORDS;
            off = FXP_OFFSET / 4u;
        } else if (is_tpg) {
            k = 0;
            n = TPG_WORDS;
            off = TPG_OFFSET / 4u;
        } else if (is_lvw) {
            k = 0;
            n = 1;
            off = LV_WANT_OFF / 4u;
        } else if (is_asw) {
            k = 0;
            n = 1;
            off = AS_POOL_OFF / 4u;
        } else if (is_f2) {
            k = 0;
            n = f2_left == 2u ? F2_SLOT_WORDS : F2_HDR_WORDS;
            off = (f2_left == 2u ? F2_SLOTS_OFF : F2_POOL_OFF) / 4u;
        } else if (is_mbx) {
            k = 0;
            n = 2;
            off = MBX_POOL_OFF / 4u;
        } else if (is_lou) {
            k = 0;
            n = lou_n;
            off = LOU_REQ_OFF / 4u;
        } else if (is_blank) {
            u32 at = (BLANK_PACKETS - blank_left) * RX_WORDS;
            k = 0;
            off = 2u + at;                      /* the entries: bytes 8 .. 8 + 16 x 128 */
            n = ENTRY_WORDS - at < RX_WORDS ? ENTRY_WORDS - at : RX_WORDS;
        } else if (n > RX_WORDS) {
            n = RX_WORDS;
        }
        u32 sum = LINK_SEED, u;
        static u32 seq __attribute__((section(".data"))) = 0;
#define UNIT(i, v) do { u = (v) & 0xFFFFu; t[16 * ((i) >> 3) + 8 + ((i) & 7)] = TDM_TAG << 16 | u; sum += u; } while (0)
        UNIT(0, RX_MAGIC);
        UNIT(1, seq);
        UNIT(2, off);
        UNIT(3, off >> 16);
        {   /* the RX_WORDS words, units 4 + 2 j (low half) and 5 + 2 j (high): (2026-11-21, the User's CPU) the source
             * picked once (the same order of kinds as before), the words written by csrc/sampler/hooks.S tdm_units: the
             * same stores in the same order, the same sum */
            extern u32 tdm_units(volatile u32 *q, const u32 *src, u32 nn, const u8 *job, u32 sum, u32 tag);
            const u32 *src = is_cmd ? cw : is_ins ? ins_w : is_fxp ? fxp_w : is_tpg ? tpg_w : is_lvw ? &lvw_w
                             : is_asw ? &asw_w : is_f2 ? (f2_left == 2u ? f2_w + F2_HDR_WORDS : f2_w) : is_mbx ? mbx_w : is_lou ? lou_w : 0;
            u32 nn = is_blank ? 0u : n < RX_WORDS ? n : RX_WORDS;
            sum = tdm_units(t + 8 + 4, src, nn, src || !nn ? (const u8 *)0 : job_data + 4u * k, sum,
                            (u32)TDM_TAG << 16);
        }
        UNIT(252, n);
        UNIT(253, 0);
        UNIT(254, 0);
        t[16 * 31 + 8 + 7] = TDM_TAG << 16 | (sum & 0xFFFFu);
#undef UNIT
        seq++;
        if (is_ins) {
            /* (ins_take counted it; nothing left to send) */
        } else if (is_fxp) {
            fxp_left--;
        } else if (is_tpg) {
            tpg_left--;
        } else if (is_lvw) {
            lvw_left--;
        } else if (is_asw) {
            asw_left--;
        } else if (is_f2) {
            f2_left--;
            f2_sent++;
        } else if (is_mbx) {
            mbx_left--;
        } else if (is_lou) {
            lou_left--;
        } else if (is_blank) {
            blank_left--;
            smp_blank_sent++;
        } else if (!is_cmd)
            job_fast_next = k + n;
        else if (is_rt) {
            if (--rt_left == 0)
                smp_rt_sent++;
        } else if (++cmd_left >= CMD_REPEAT) {    /* sent a few times: one may be lost */
            cmd_left = 0;
            cmd_tail++;
        }
        smp_tdm_sent++;
    }
    extern void mix_clip_in(void);
    mix_clip_in();                              /* 2026-11-20: the DSP's clip word in the SPI reply (csrc/meter/mixer.c;
                                                 * Overbridge / USB main's peaks and clip are the DSP's too since the
                                                 * same day: the ColdFire no longer reads its TDM words) */
    /* the DSP's packet: 64 units in slots 14..15, frame by frame */
    volatile u32 *r = TDM_RX(h);
    u16 v[64];
    u32 sum = LINK_SEED, w0 = r[14], sh;
    /* the justification, from the magic: right (TAG << 16 | v, as stock's slots arrive)
     * or left (TAG << 24 | v << 8); then every unit is read the same way */
    if (((w0 >> 16) & 0xFF) == TDM_TAG && ((u16)w0 == TX_MAGIC || (u16)w0 == POS_MAGIC || (u16)w0 == LV_MAGIC
                                           || (u16)w0 == CLIP_MAGIC || (u16)w0 == LK_MAGIC || (u16)w0 == MBX_MAGIC))
        sh = 0;
    else if ((w0 >> 24) == TDM_TAG && ((u16)(w0 >> 8) == TX_MAGIC || (u16)(w0 >> 8) == POS_MAGIC
                                       || (u16)(w0 >> 8) == LV_MAGIC || (u16)(w0 >> 8) == CLIP_MAGIC
                                       || (u16)(w0 >> 8) == LK_MAGIC || (u16)(w0 >> 8) == MBX_MAGIC))
        sh = 8;
    else
        return;
    /* the 64 units, two a TDM frame row (slots 14 and 15, 16 words apart), read in the same order and stopped at
     * the same unit as before (2026-11-18, the User's CPU: the row pointer stepped, not worked out per unit:
     * ~1,300 instructions a frame fewer; the same words read, the same v[] and sum) */
    const volatile u32 *q = r + 14, *last = r + 14 + 16 * 31;
    u16 *pv = v;
    for (;;) {
        /* (2026-11-30, cpu3: the uncached reads were ~1 % of the CPU, two single reads a row, ~0.5 % each) the row's
         * two slots in one movem: one bus burst; the same two words (a read of the second when the first fails is
         * a read of the same TDM word, no side effect) */
#ifdef __m68k__
        register u32 ra __asm__("d0");
        register u32 rb __asm__("d1");
        __asm__ volatile ("movem.l (%2),%0-%1" : "=d"(ra), "=d"(rb) : "a"(q) : "memory");
#else
        u32 ra = q[0], rb = q[1];
#endif
        u32 a = ra >> sh;
        if (((a >> 16) & 0xFF) != TDM_TAG)
            return;
        *pv++ = (u16)a;
        sum += (u16)a;
        u32 b = rb >> sh;
        if (((b >> 16) & 0xFF) != TDM_TAG)
            return;
        *pv++ = (u16)b;
        if (q == last)
            break;                              /* v[63], the sum itself: not summed */
        sum += (u16)b;
        q += 16;
    }
    if ((u16)sum != v[63])
        return;
    smp_rx_sh = sh;
    if (v[0] == CLIP_MAGIC) {                   /* 2026-11-20 (clip-inner): the voice slots that clipped or limited */
        extern void mix_inner_in(u32 slots, u32 tracks, u32 rets);  /* (csrc/meter/mixer.c: the CLIP label, "!") */
        mix_inner_in(v[1], v[2], v[3]);
        return;
    }
    if (v[0] == MBX_MAGIC) {                    /* 2026-11-28: the answer to the debug monitor's DSP peek (csrc/devtest/monitor.c) */
        extern void mbx_in(const u16 *u);
        if ((v[1] & 0xF000u) == LD_OUT_TAG) {   /* (2.0 load on use) wr_ld's page: its answer (csrc/sampler/lou.c) */
            extern void lou_in(const u16 *u);
            lou_in(v + 1);
        }
        mbx_in(v + 1);
        return;
    }
    if (v[0] == LK_MAGIC) {                     /* 2026-11-26 (link-wd): the DSP's frame guard record, kept as sent */
        for (u32 k = 0; k < LK_UNITS; k++)      /* (dnfw.sampler.machines LK_*: read by the host, scripts/link_capture) */
            smp_lk[k] = v[1 + k];
        smp_lk_at = periods | 1u;
        smp_lk_n++;
        return;
    }
    if (v[0] == LV_MAGIC) {                     /* 2026-11-20: the mixer meters' peaks (csrc/meter/mixer.c) */
        extern void mix_lvl_in(const u16 *u);
        mix_lvl_in(v + 1);
        return;
    }
    if (v[0] == POS_MAGIC) {                    /* v0.25: idle, the voices' play positions */
        extern void skc_packet(const u16 *u, u32 now);
        skc_packet(v, periods);                 /* 2026-11-22: what the guard left out, since power-on (csrc/meter/skips.c;
                                                 * first: it reads the previous packet's stamps below) */
        smp_pos_in(v + 1);
        for (int t = 0; t < 16; t++)            /* v0.30: the slots the DSP's guard skipped */
            if (v[17] >> t & 1u)
                smp_skip_at[t] = periods | 1u;
        if (v[18] <= 1000u && v[18] != 0) {     /* v0.32: the DSP's load (permille), its peak */
            if (v[18] >= smp_load_peak || periods - smp_load_at > 750u) {   /* over half a second */
                smp_load_peak = v[18];
                smp_load_at = periods;
            }
            smp_load_seen = periods | 1u;
        }
        if (v[23] != smp_ins_skips) {           /* 2026-11-10: the insert blocks passed through for time */
            smp_ins_skips = v[23];
            smp_ins_skip_at = periods | 1u;
        }
        for (int t = 0; t < 16; t++)            /* 2026-11-12: units 42..57, the insert skips per type */
            smp_ins_tskip[t] = v[42 + t];
        for (int t = 0; t < 4; t++) {           /*   58..61, each insert pass's least room (kept: the least */
            if (v[58 + t] < smp_ins_room[t])    /*   until DIAG reads it) */
                smp_ins_room[t] = v[58 + t];
            smp_room_now[t] = v[58 + t];        /* (2026-11-13: and as given, for the VOICE BUDGET) */
        }
        smp_room_at = periods | 1u;
        smp_ins_tail = v[62];
        for (int t = 0; t < 16; t++)            /* 2026-11-11: units 24..41, the telemetry frame's */
            smp_tlm_cost[t] = v[24 + t];
        smp_tlm_nfil = v[40];
        smp_tlm_ndry = v[41];
        smp_blown_mask |= v[19];                /* v0.34: the output guard's record */
        if (v[22] != smp_blown_count) {
            smp_blown_count = v[22];
            smp_blown_info = v[20];
            smp_blown_where = v[21];
            smp_blown_at = periods | 1u;
        }
        return;
    }
    if (v[0] != TX_MAGIC)
        return;
    smp_tdm_heard++;
    rx_seq = v[1];
    u32 off = v[2] | (u32)v[3] << 16, n = v[62];
    if (!rx_dest || n > TX_WORDS || off < rx_base || off + n > rx_base + rx_n)
        return;
    volatile u8 *d = rx_dest + (off - rx_base) * 4u;
    for (u32 j = 0; j < n; j++) {
        u32 w = v[4 + 2 * j] | (u32)v[5 + 2 * j] << 16;
        d[4 * j] = w; d[4 * j + 1] = w >> 8; d[4 * j + 2] = w >> 16; d[4 * j + 3] = w >> 24;
    }
    u32 p = (off - rx_base) / TX_WORDS;         /* SEND's packets start at multiples of 29 */
    rx_have[p >> 5] |= 1u << (p & 31);
}

/* -- the +Drive's image ------------------------------------------------------------------- */

/* the region is ours and inside the device, or nothing is touched */
static int store_ok(void)
{
    return BLK_READY && BLK_SECTORS >= STORE_SECTOR + STORE_SECTORS
           && STORE_SECTOR >= STORE_FLOOR;                            /* above the stock store */
}

static int image_read(u32 off, u32 bytes, void *buf)              /* OFF, BYTES: 512-aligned */
{
    if (!store_ok() || off + bytes > POOL_BYTES || (off | bytes) & 511u)
        return -1;
    return BLK_READ(STORE_SECTOR + 1u + off / 512u, bytes, buf);
}

static void span_drop(u32 lo, u32 hi);
static void ahead_drop(u32 lo, u32 hi);
extern int smp_er_lock;                         /* v0.39: ERASE MOD DATA under way or done (erase.c) */
static int image_write(u32 off, u32 bytes, const void *buf)
{
    if (smp_er_lock || !store_ok() || off + bytes > POOL_BYTES || (off | bytes) & 511u)
        return -1;
    span_drop(off, off + bytes);                /* v0.38: the DSP's copy there is the old one */
    ahead_drop(off, off + bytes);               /* 2.1.1: and the loader's chunk ahead, read from there */
    return BLK_WRITE(STORE_SECTOR + 1u + off / 512u, bytes, buf);
}

static int header_write(u32 bytes)              /* 0 marks the image empty */
{
    if (smp_er_lock || !store_ok())
        return -1;
    for (int k = 0; k < 128; k++)
        hdr[k] = 0;
    if (bytes) {
        hdr[0] = STORE_MAGIC;
        hdr[1] = 2;
        hdr[2] = bytes;
        hdr[3] = checksum(DIR, DIR_BYTES);
        hdr[4] = ~hdr[0] ^ hdr[2] ^ hdr[3];
        if (!smp_bank_blocked) {                /* v0.65: banks B..D's directory pages (older */
            hdr[5] = BANKS_MAGIC;               /* firmware reads none of this) */
            for (u32 b = 1; b < BANK_N; b++)    /* (a bank with nothing in it: 0, not written) */
                hdr[5 + b] = smp_bank_live((int)b) && le32(BPAGE(b) + 4) ? checksum(BPAGE(b), DIR_BYTES) : 0u;
            hdr[9] = hdr[5] ^ hdr[6] ^ hdr[7] ^ hdr[8] ^ 0x5A5A5A5Au;
        }
    }
    return BLK_WRITE(STORE_SECTOR, 512u, hdr);
}

/* v0.65: bank B..D's page, empty: its magic, count 0, its meta block's head, every slot in no folder */
static void bank_blank(u32 b)
{
    u8 *p = BPAGE(b);
    for (u32 j = 0; j < BANK_PAGE; j++)
        p[j] = 0;
    put_le32(p, BANK_MAGIC);
    put_le32(p + BANK_META, META_MAGIC);
    put_le32(p + BANK_META + 4, 1u);
    for (u32 s = 0; s < POOL_SLOTS; s++)
        p[BANK_META + 12u + META_FOLDERS * META_FOLDER_BYTES + META_SLOT_BYTES * s] = 0xFF;
}

static int is_recording(u32 k);
static u32 bimg_sum[BANK_N] __attribute__((section(".data")));   /* each page's sum as the image holds it (0: not known) */
#define PAGE_USED (BANK_SLICES + SLAREA_BYTES)
/* v0.65: the pages as the image's header names them (after DIR checked out): each whole page read
 * from the image, its directory part checked against the header; an older image's, or one that
 * does not check out, empty. Banks B..D stay off while one of bank A's recordings (an older
 * firmware's, made before the pages took that room) lies where they go */
static void banks_read(void)
{
    smp_bank_blocked = 0;
    for (u32 k = 0; k < POOL_SLOTS; k++) {
        if (!is_recording(k))
            continue;
        u32 a = le32(DIR + 8u + 16u * k) - SMP_POOL_DDR, z = a + le32(DIR + 12u + 16u * k) * 2u;
        if (a < TABLE_AREA && z > BANK_AREA)
            smp_bank_blocked = 1;
    }
    int hok = hdr[5] == BANKS_MAGIC && hdr[9] == (hdr[5] ^ hdr[6] ^ hdr[7] ^ hdr[8] ^ 0x5A5A5A5Au);
    for (u32 b = 1; b < BANK_N; b++) {
        int ok = 0;
        if (!smp_bank_blocked && hok && hdr[5 + b]) {
            ok = 1;
            for (u32 o = 0; o < BANK_PAGE && ok; o += CHUNK)
                ok = image_read(BPAGE_OFF(b) + o, BANK_PAGE - o < CHUNK ? BANK_PAGE - o : CHUNK, BPAGE(b) + o) == 0;
            ok = ok && le32(BPAGE(b)) == BANK_MAGIC && checksum(BPAGE(b), DIR_BYTES) == hdr[5 + b]
                 && le32(BPAGE(b) + 4) <= POOL_SLOTS;
        }
        bimg_sum[b] = ok ? checksum(BPAGE(b), PAGE_USED) : 0u;
        if (!ok)
            bank_blank(b);
        u8 *m = BPAGE(b) + BANK_META;           /* every string ends inside its field */
        for (u32 s = 0; s < POOL_SLOTS; s++)
            m[12u + META_FOLDERS * META_FOLDER_BYTES + META_SLOT_BYTES * s + META_SLOT_BYTES - 1u] = 0;
        if (le32(m) != META_MAGIC)
            put_le32(m, META_MAGIC);
    }
}

/* -> the image's bytes if the header is ours and the directory page checks out (it is
 * then in DIR), else 0. v0.13..v0.15's images ('DN2P') are the same layout. */
static u32 header_read(void)
{
    if (!store_ok() || BLK_READ(STORE_SECTOR, 512u, hdr) != 0)
        return 0;
    u32 bytes = hdr[2];
    if ((hdr[0] != STORE_MAGIC && hdr[0] != STORE_MAGIC_V1) || bytes < DIR_BYTES
        || bytes > POOL_BYTES || hdr[4] != (~hdr[0] ^ hdr[2] ^ hdr[3]))
        return 0;
    if (image_read(0, DIR_BYTES, DIR) != 0 || le32(DIR) != POOL_MAGIC)
        return 0;
    if (hdr[0] == STORE_MAGIC && checksum(DIR, DIR_BYTES) != hdr[3])
        return 0;
    smp_dir_ok = 1;                             /* (banks_read's own reads go by it) */
    banks_read();
    return bytes;
}

/* -- the pages' view of the pool ------------------------------------------------------------ */

int smp_count(void)
{
    if (!dir_ok)
        return 0;                               /* v0.17: no image, no samples (no test sounds) */
    u32 count = le32(DIR + 4);
    return count > POOL_SLOTS ? -1 : (int)count;
}

const char *smp_name(int k)
{
    if (k < 0 || k >= SMP_ALL)
        return "";
    return (const char *)NAME(k);
}

/* v0.65: global slot K is one a page holds (bank A's any; B..D's 0..126 of a live bank) */
static int g_ok(int k)
{
    return k >= 0 && k < SMP_ALL && (k < POOL_SLOTS || (G_SLOT(k) < 127u && smp_bank_live((int)G_BANK(k))));
}

int smp_bank_count(int b)                       /* v0.65: a bank's page's count */
{
    return smp_bank_live(b) ? (b ? (int)le32(BPAGE(b) + 4) : smp_count()) : 0;
}

/* slot K's waveform, OVERVIEW_W column peaks 0..255, or 0 if none has been seen */
const u8 *smp_overview(int k)
{
    if (!g_ok(k))
        return 0;
    const u8 *o = OVW(k);
    for (int j = 0; j < OVERVIEW_W; j++)
        if (o[j])
            return o;
    return 0;
}

/* v0.19, SLICE: global slot K's slices (its entry's byte 13) and where its table lies in the
 * pool (after its frames, on a word: dnfw.sampler.live.pool_bytes) */
static u32 slice_table(int k, u32 *n)
{
    const u8 *e = ENTRY(k);
    u32 addr = le32(e), fr = le32(e + 4), fmt = e[12];
    *n = e[13] > SLICE_MAX ? SLICE_MAX : e[13];
    if (e[14] & 1)                              /* v0.23: made on the instrument: the slice area's */
        return SLOFF(k);                        /* (v0.65: its bank's) */
    return ((addr - SMP_POOL_DDR) + fr * FRAME_BYTES(fmt) + 3u) & ~3u;
}

/* the slices' starts as overview columns, for the page; 0xFF where none */
const u8 *smp_slices(int k, int *n)
{
    if (!g_ok(k) || !dir_ok)
        return 0;
    u32 ns;
    slice_table(k, &ns);
    *n = (int)ns;
    return ns ? SCOL(k) : 0;
}

static void slices_add(u32 off, u32 bytes, const u8 *buf)
{
    if (!dir_ok)
        return;
    for (int k = 0; k < SMP_ALL; k++) {
        if (!g_ok(k))
            continue;
        const u8 *e = ENTRY(k);
        u32 ns, fr = le32(e + 4);
        if (le32(e) < SMP_POOL_DDR || fr < 2)
            continue;
        u32 t = slice_table(k, &ns);
        for (u32 j = 0; j < ns; j++) {
            u32 at = t + 12u * j;                           /* slice j's start */
            if (at < off || at + 4u > off + bytes)
                continue;
            u32 s = le32(buf + (at - off));
            SCOL(k)[j] = (u8)(s >= fr ? OVERVIEW_W - 1 : s / (fr / (OVERVIEW_W - 1) + 1u));
        }
    }
}

static void overview_clear(int k)
{
    u8 *o = OVW(k);
    for (u32 j = 0; j < OVERVIEW_W; j++)
        o[j] = 0;
}

#if STEREO
/* a stereo frame at P: the mono mix, half of left and right; the louder side's size, 0..32767 */
static int st_mix(const u8 *p)
{
    return ((short)(p[0] | p[1] << 8) + (short)(p[2] | p[3] << 8)) >> 1;
}

static int st_loud(const u8 *p)
{
    int l = (short)(p[0] | p[1] << 8), r = (short)(p[2] | p[3] << 8);
    if (l < 0) l = -l;
    if (r < 0) r = -r;
    if (r > l) l = r;
    return l > 32767 ? 32767 : l;
}
#endif

/* the overview of the slots whose frames lie in [OFF, OFF + BYTES) of the pool, from BUF */
static void overview_add(u32 off, u32 bytes, const u8 *buf)
{
    if (!dir_ok)
        return;
    for (int k = 0; k < SMP_ALL; k++) {
        if (!g_ok(k))
            continue;
        const u8 *e = ENTRY(k);
        u32 addr = le32(e), fr = le32(e + 4), fmt = e[12];
        if (addr < SMP_POOL_DDR || fr < 2 || (fmt != 1 && !IS_ST(fmt)))
            continue;
        u32 lo = addr - SMP_POOL_DDR, hi = lo + fr * FRAME_BYTES(fmt);
        if (hi <= off || lo >= off + bytes)
            continue;
        u8 *o = OVW(k);
        u32 a = lo > off ? lo : off, b = hi < off + bytes ? hi : off + bytes;
#if STEREO
        if (IS_ST(fmt)) {                       /* the louder side, every 16th frame (a word a frame, on a word) */
            for (u32 x = a & ~3u; x + 3 < b; x += 64) {
                u32 col = ((x - lo) >> 8) * OVERVIEW_W / ((fr >> 6) + 1);
                u8 pk = (u8)(st_loud(buf + (x - off)) >> 7);
                if (col < OVERVIEW_W && pk > o[col])
                    o[col] = pk;
            }
            continue;
        }
#endif
        for (u32 x = a & ~1u; x + 1 < b; x += 32) {            /* every 16th frame will do */
            if (x < lo)
                continue;
            u32 i = (x - lo) / 2u;
            int s = (short)(buf[x - off] | buf[x - off + 1] << 8);
            if (s < 0) s = -s;
            u32 col = (i >> 6) * OVERVIEW_W / ((fr >> 6) + 1);     /* 32-bit: no libgcc */
            u8 pk = (u8)(s >> 7);
            if (col < OVERVIEW_W && pk > o[col])
                o[col] = pk;
        }
    }
}

/* -- loading the image into the DSP -------------------------------------------------------- */

enum { L_IDLE, L_READ, L_SEND, L_VERIFY, L_DONE };
int smp_lstate __attribute__((section(".data"))) = L_IDLE;
static u32 l_slot __attribute__((section(".data"))) = 0;        /* the range being loaded */
static u32 l_off __attribute__((section(".data"))) = 0;         /* in it, bytes */
static u32 l_end __attribute__((section(".data"))) = 0;
static u32 l_chunk_off __attribute__((section(".data"))) = 0;   /* the chunk in the stage */
static u32 l_chunk_bytes __attribute__((section(".data"))) = 0;
static u32 l_vseq __attribute__((section(".data"))) = 0;
static u32 l_since __attribute__((section(".data"))) = 0;
static u32 l_tries __attribute__((section(".data"))) = 0;
u32 smp_retries __attribute__((section(".data"))) = 0;
static u16 st[16] __attribute__((section(".data")));

/* the next range to load: first the directory page with every entry empty (the names and
 * the count, so the page can name the slots, and nothing points at frames not yet there);
 * then each used slot's frames, the recorder's included, and at once that slot's entry,
 * so a slot plays as soon as it is in; last the whole directory page again. -> 0 when done */
enum { K_BLANK, K_FRAMES, K_ENTRY, K_FULL, K_AREA, K_TABLES, K_READY, K_PREVIEW, K_HEAD, K_LIB };
/* v0.38 (the testers' "new samples are silent until a restart"): the DSP plays a slot below
 * REC_FIRST only if it is below the directory's count (word 1; dnfw.sampler.program.start),
 * and only the whole page (BLANK, FULL: a power-on or a project's load) carried the count.
 * A slot added live (LOAD TO PROJECT, a recording, a send's slot) past the count the DSP
 * last had stayed silent until the next power-on. Since v0.33 a recording goes into the
 * first empty slot, mostly the one at the count. K_HEAD: the page's first 8 bytes (the
 * magic and the count, at least smp_head_min), sent after every live entry and when a
 * recording starts. */
int smp_head_due __attribute__((section(".data"))) = 0;
u32 smp_head_min __attribute__((section(".data"))) = 0;     /* a recording's slot + 1 */
u32 smp_heads __attribute__((section(".data"))) = 0;        /* heads that checked out (the gate) */
static int area_push __attribute__((section(".data"))) = -1;    /* one slot's table to the DSP */
static int l_area_read __attribute__((section(".data"))) = 0;   /* K_AREA from the +Drive (else from the copy) */
int smp_area_ok(void);
static int l_kind __attribute__((section(".data"))) = K_BLANK;
static int l_entry __attribute__((section(".data"))) = -1;       /* the entry due next (a global slot) */
/* v0.92: a slot that fails its sum is read once more before it counts as bad (RIFT's v0.36 K-B6 second read):
 * one bad read of the +Drive never marks a slot or moves its sample */
static int l_again_due __attribute__((section(".data"))) = -1;   /* the slot to read again next */
static int l_again __attribute__((section(".data"))) = -1;       /* the slot last read again */
u32 smp_pl_again __attribute__((section(".data"))) = 0;           /* second reads (the gate's) */
/* v0.65: the pages whose blank (power-on, a switch), whole (the load's end) copy, count (a live
 * entry) or slice area is still to go to the DSP: bit b, bank b */
static u32 l_blank_m __attribute__((section(".data"))) = 0;
static u32 l_full_m __attribute__((section(".data"))) = 0;
static u32 head_m __attribute__((section(".data"))) = 0;
static u32 area_m __attribute__((section(".data"))) = 0;
static u32 live_pages(void)
{
    u32 m = 0;
    for (int b = 0; b < BANK_N; b++)
        if (smp_bank_live(b))
            m |= 1u << b;
    return m;
}
static u32 low_bit(u32 m)
{
    u32 b = 0;
    while (!(m & 1u << b))
        b++;
    return b;
}

/* v0.26: the tables (TABLE_LOAD: magic, length, data), sent before anything else at
 * power-on, the +Drive's image or not; READY's magic once every chunk checked out */
#define TBL ((const u8 *)TABLE_LOAD)
int smp_tables __attribute__((section(".data"))) = 0;   /* 0 not yet, 1 sending, 2 sent, -1 none */
static u32 tbl_sum __attribute__((section(".data"))) = 0;   /* the shipped bytes' checksum, sent in READY */
extern u32 smp_lamps_lib;                       /* 2.0 lamps (lamps.c): the library's bytes, sent right after the tables */
/* (2026-12-20, plugins.md 3.7) into its own store (LIB_AREA, K_LIB), each piece rebuilt from the lamps' files */
extern int smp_lamps_lib_get(u32 off, u32 n, u8 *dst);
u32 smp_lamps_lib_bad __attribute__((section(".data"))) = 0;   /* pieces a lamp's file did not read back for (PEEK) */
extern int smp_lamps_ring;                      /* lamps.c: the ring is taken (PROFILE START refused until smp_tables 2) */
_Static_assert(LIB_AREA % 512u == 0 && LIB_STORE % 512u == 0 && LIB_AREA + LIB_STORE == BANK_AREA, "the lamps' store");
static u32 tbl_bytes(void)
{
    if (le32(TBL) != TABLE_MAGIC)
        return 0;
    u32 n = (le32(TBL + 4) + 511u) & ~511u;
    return n && n <= TABLE_ROOM - 512u ? n : 0;
}

static u32 lib_bytes(void)                      /* the library's bytes as sent: whole sectors, within its store */
{
    u32 n = (smp_lamps_lib + 511u) & ~511u;
    return n <= LIB_STORE ? n : 0;
}


/* v0.31: the order the slots load in (the owner: the pool is slow to load at power-on):
 * first the samples the kit's sample tracks are set to (SAMP, as the page reads it), so the
 * pattern plays while the rest comes in; then every other slot, in order. A slot plays as
 * soon as it is in (its entry follows its frames), whatever the order. No kit yet: in order. */
u16 smp_l_order[SMP_ALL] __attribute__((section(".data")));   /* v0.65: global slots */
static int l_order_ok __attribute__((section(".data"))) = 0;
u32 smp_walk_total __attribute__((section(".data"))) = 0;   /* the frames' bytes due this load */
#define L_KIT (*(volatile u32 *)0x800052A0u)
#define L_TYPE(t) (*(volatile signed char *)(L_KIT + 52u + 1163u * (u32)(t) + 0xDEu))
extern int smp_samp_of(int track);

static void load_order(void)
{
    u8 taken[SMP_ALL];
    int n = 0;
    for (int k = 0; k < SMP_ALL; k++)
        taken[k] = 0;
    extern u32 smp_samp_word(int track);
    if (L_KIT)
        for (int t = 0; t < 16; t++) {
            int ty = L_TYPE(t), g = smp_word_g(smp_samp_word(t));   /* v0.65: its bank's slot */
            if (ty < 8 || ty > 13 || g < 0 || taken[g])
                continue;
            taken[g] = 1;
            smp_l_order[n++] = (u16)g;
        }
    for (int k = 0; k < SMP_ALL; k++)
        if (!taken[k])
            smp_l_order[n++] = (u16)k;
    l_order_ok = 1;
}

/* -- v0.38: what the DSP's memory holds, and each slot's sum (pools.c) ---------------------
 * A SPAN is a stretch of the pool (a slot's frames, sector-rounded, as slot_range reads
 * them) that the loader sent this power-on and the DSP checked: the DSP holds the image's
 * bytes there. A switch to a project whose slot is the same span sends only its entry. A
 * span is dropped when anything else is written there: the image (image_write), the DSP by
 * another kind of range (tables, the preview, the slice area's copy), or a recording (the
 * recordings' area, at ARM/NOW). Its SUM is the loader's of those bytes (checksum's, run on
 * across the chunks); pools.c keeps each slot's in its list and asks for it again when the
 * list is loaded (smp_pl_expect): frames that no longer match are not given to the DSP. */
#define SPAN_MAX 256u
#define SPAN_BYTES 176u
#define SPAN(i) ((u8 *)(SMP_MIRROR + 0x220000u + SPAN_BYTES * (u32)(i)))   /* lo, hi, sum, 100 + 64 columns */
#define SSUM(k) ((u32)(k) < POOL_SLOTS ? (u8 *)(SMP_MIRROR + 0x22C000u + 20u * (u32)(k)) : BSSUM(k))   /* a slot's sum, and its entry */
_Static_assert(0x220000u + SPAN_MAX * SPAN_BYTES <= 0x22C000u && 0x22C000u + 20u * POOL_SLOTS <= SMP_MIRROR_BYTES,
               "the spans and the sums fit");
_Static_assert(12u + OVERVIEW_W + SLICE_MAX <= SPAN_BYTES, "a span holds its columns");
static u32 span_n __attribute__((section(".data"))) = 0;
static u32 span_next __attribute__((section(".data"))) = 0;
static u32 l_sa __attribute__((section(".data"))) = 1, l_sb __attribute__((section(".data"))) = 0;
static u32 l_span_lo __attribute__((section(".data"))) = 0;
static u32 pl_bad[SMP_ALL / 32] __attribute__((section(".data"))) = {0};   /* slots whose frames did not match (v0.65: global) */
u32 smp_pl_skipped __attribute__((section(".data"))) = 0;   /* slots a switch did not need to send */
u32 smp_pl_mismatch __attribute__((section(".data"))) = 0;  /* slots whose sum did not match */
extern u32 smp_pl_expect(int k, const u8 *e);
extern int smp_pl_busy(void);
extern void smp_pl_changed(void);
extern u32 smp_pl_clash(u32 lo, u32 hi);
extern u32 smp_pl_next(u32 at);
extern int smp_pl_res_count(void);
extern u32 smp_pl_res_end(int i);
int smp_slot_empty(int k);

static void span_drop(u32 lo, u32 hi)
{
    for (u32 i = 0; i < span_n; i++) {
        u32 a = le32(SPAN(i)), b = le32(SPAN(i) + 4);
        if (a < hi && lo < b)
            put_le32(SPAN(i) + 4, a);           /* empty: never matches again */
    }
}

static int span_find(u32 lo, u32 hi)
{
    for (u32 i = 0; i < span_n; i++)
        if (le32(SPAN(i)) == lo && le32(SPAN(i) + 4) == hi && hi > lo)
            return (int)i;
    return -1;
}

static void span_add(u32 lo, u32 hi, u32 sum, int k)
{
    int i = span_find(lo, hi);
    if (i < 0) {
        for (u32 j = 0; j < span_n && i < 0; j++)       /* a dropped one's place */
            if (le32(SPAN(j)) == le32(SPAN(j) + 4))
                i = (int)j;
        if (i < 0 && span_n < SPAN_MAX)
            i = (int)span_n++;
        if (i < 0)
            i = (int)(span_next++ % SPAN_MAX);
    }
    u8 *sp = SPAN(i);
    put_le32(sp, lo);
    put_le32(sp + 4, hi);
    put_le32(sp + 8, sum);
    for (u32 j = 0; j < OVERVIEW_W; j++)
        sp[12 + j] = OVW(k)[j];
    for (u32 j = 0; j < SLICE_MAX; j++)
        sp[12 + OVERVIEW_W + j] = SCOL(k)[j];
}

static void ssum_set(int k, u32 sum)
{
    u8 *x = SSUM(k);
    put_le32(x, sum);
    for (int j = 0; j < 16; j++)
        x[4 + j] = ENTRY(k)[j];
}

/* slot K's sum, if the loader has read its frames for the entry it has now; 0: not known */
u32 smp_pl_slot_sum(int k)
{
    if (!g_ok(k) || !dir_ok || smp_slot_empty(k))
        return 0;
    const u8 *x = SSUM(k);
    for (int j = 0; j < 16; j++)
        if (x[4 + j] != ENTRY(k)[j])
            return 0;
    return le32(x);
}

static int bad(u32 k) { return k < (u32)SMP_ALL && (pl_bad[k >> 5] >> (k & 31) & 1u); }

/* -- v0.92: samples coming back (POOL FULL in a new project: a tester's report, 2026-12-07) ---
 * Every project's list used to hold its samples' room for good, deleted projects' too, so after
 * enough projects a new one's LOAD TO PROJECT said POOL FULL. Now, when the pool has no room
 * left over (pool_room's second look, pools.c smp_pl_soft), another project's library sample
 * gives its room. That project's slot then fails its sum when it is loaded again: instead of
 * being emptied (smp_pl_bad_fix), it is queued here and comes back from the +Drive library,
 * found by its LIBID, into the pool's own room, its entry as it was but for the address. Until
 * then it stays bad: every directory page sent to the DSP blanks its entry (silent, never wrong),
 * and its list keeps naming it, so a project left before its samples came back loses nothing.
 * Bank A's slots below the recorder's and (2026-12-18, csrc/recall: a recall on another DN2) banks B..D's; a recording, a slot with no library identity, or
 * one with a slice table after its frames is emptied as before. smp_pl_reload 0: none of this
 * (the gate's control) */
int smp_pl_reload __attribute__((section(".data"))) = 1;
static u32 bk_m[SMP_ALL / 32] __attribute__((section(".data"))) = {0};    /* slots to come back (their entries kept) */
static u32 bk_gen __attribute__((section(".data"))) = 1;               /* a load voids the queue */
u32 smp_bk_queued __attribute__((section(".data"))) = 0;               /* the gate reads these */
u32 smp_bk_back __attribute__((section(".data"))) = 0;
u32 smp_bk_lost __attribute__((section(".data"))) = 0;
u32 smp_bk_why __attribute__((section(".data"))) = 0;                 /* the last let go's reason (the gate's notes) */
static u32 lib_id(u32 sum, u32 addr);

static int bk_on(u32 k) { return k < (u32)SMP_ALL && (bk_m[k >> 5] >> (k & 31) & 1u); }

static void bk_queue(int k)
{
    if (!smp_pl_reload || k < 0 || k >= SMP_ALL || (k >= REC_FIRST && !G_BANK(k)) || is_recording((u32)k))
        return;
    const u8 *e = ENTRY(k);
    u32 id = le32(LIBID(k)), ns;
    (void)slice_table(k, &ns);
    if (!id || (ns && !(e[14] & 1)))
        return;
    bk_m[(u32)k >> 5] |= 1u << (k & 31);
    smp_bk_queued++;
}

/* samples still to come back (the in-flight one counted by link.c's caller) */
int smp_bk_pending(void)
{
    int n = 0;
    for (u32 j = 0; j < SMP_ALL / 32; j++)      /* (asked every UI pass: a word without one costs nothing) */
        for (u32 m = bk_m[j]; m; m &= m - 1u)
            n++;
    return n;
}

/* a slot's frames all read and checked: its sum; against what its list recorded */
static void slot_done(void)
{
    int k = l_entry;
    u32 s = l_sb << 16 ^ l_sa;
    if (!s)
        s = 1;
    u32 want = smp_pl_expect(k, ENTRY(k));
    if (want && want != s && l_again != k) {    /* v0.92: the first failure: read it once more */
        l_again = k;
        l_again_due = k;
        smp_pl_again++;
        l_entry = -1;
        return;
    }
    if (want && want != s) {
        pl_bad[(u32)k >> 5] |= 1u << (k & 31);  /* not given to the DSP: silent, never wrong */
        smp_pl_mismatch++;
        l_entry = -1;
        bk_queue(k);                            /* v0.92: back from the library, if it has it */
        return;
    }
    ssum_set(k, s);
    span_add(l_span_lo, l_end, s, k);
}

/* slot K's frames as the next range (then its entry) -> 0: nothing to load */
static int slot_range(u32 k)
{
    if (!g_ok((int)k))
        return 0;
    const u8 *e = ENTRY(k);
    u32 addr = le32(e), fr = le32(e + 4), fmt = e[12];
    if (addr < SMP_POOL_DDR + DATA_OFFSET || fr == 0)
        return 0;
    u32 lo = addr - SMP_POOL_DDR, bytes = fr * FRAME_BYTES(fmt);
    u32 ns, tbl = slice_table((int)k, &ns);             /* v0.19: and its slices, if any */
    if (ns && !(e[14] & 1))
        bytes = tbl - lo + 12u * ns;
    if (e[14] & 1)
        area_m |= 1u << G_BANK(k);                      /* (v0.65: its bank's slice area) */
    if (lo >= ram_top || bytes > ram_top - lo)             /* v0.22: past the RAM proven */
        return 0;
    if (lo < TABLE_AREA + TABLE_ROOM && lo + bytes > TABLE_AREA)
        return 0;                                           /* v0.26: over the tables (an old recording) */
    if (lo < LIB_AREA + LIB_STORE && lo + bytes > LIB_AREA)
        return 0;                                           /* 2026-12-20: over the lamps' store (an old recording) */
    l_kind = K_FRAMES;
    l_off = lo & ~511u;
    l_end = (lo + bytes + 511u) & ~511u;
    if (l_end > ram_top)
        l_end = ram_top;
    l_entry = (int)k;
    l_sa = 1;                                   /* v0.38: the slot's sum, from its first chunk */
    l_sb = 0;
    l_span_lo = l_off;
    int i = span_find(l_off, l_end);
    if (i >= 0) {                               /* the DSP holds these bytes already */
        u32 sum = le32(SPAN(i) + 8), want = smp_pl_expect((int)k, e);
        if (!want || want == sum) {
            for (u32 j = 0; j < OVERVIEW_W; j++)
                OVW(k)[j] = SPAN(i)[12 + j];
            for (u32 j = 0; j < SLICE_MAX; j++)
                SCOL(k)[j] = SPAN(i)[12 + OVERVIEW_W + j];
            ssum_set((int)k, sum);
            smp_walk += l_end - l_off;
            smp_pl_skipped++;
            l_kind = K_ENTRY;                   /* only the entry */
            l_off = page_off(G_BANK(k)) + 8u + 16u * G_SLOT(k);
            l_end = l_off + 16u;
            l_entry = -1;
        }
    }
    return 1;
}

static int next_range(void)
{
    if (smp_tables == 1 && l_kind != K_TABLES && l_kind != K_LIB && l_kind != K_READY) {
        l_kind = K_TABLES;
        l_off = TABLE_AREA;
        l_end = TABLE_AREA + tbl_bytes();
        return 1;
    }
    if (smp_tables == 1 && l_kind == K_TABLES && lib_bytes()) {   /* 2026-12-20: then the lamps' library, into its store */
        l_kind = K_LIB;
        l_off = LIB_AREA;
        l_end = LIB_AREA + lib_bytes();
        return 1;
    }
    if (smp_tables == 1 && (l_kind == K_TABLES || l_kind == K_LIB)) {
        l_kind = K_READY;
        l_off = TABLE_READY;
        l_end = TABLE_READY + 512u;
        return 1;
    }
    if (smp_tables == 1) {                      /* READY checked out */
        smp_tables = 2;
        l_kind = K_BLANK;
        l_end = 0;
        if (!dir_ok)
            return 0;
    }
    if (smp_head_due && dir_ok && l_slot > (u32)SMP_ALL) {   /* v0.38: the magic and the count */
        smp_head_due = 0;
        head_m |= 1u;
    }
    if (head_m && dir_ok && l_slot > (u32)SMP_ALL) {   /* v0.65: a page's (bank A's first) */
        u32 b = low_bit(head_m);
        head_m &= ~(1u << b);
        if (smp_bank_live((int)b)) {
            l_kind = K_HEAD;
            l_off = page_off(b);
            l_end = l_off + 8u;
            return 1;
        }
    }
    while (l_blank_m) {                         /* v0.65: each live page, up to the command */
        u32 b = low_bit(l_blank_m);             /* block (the DSP's), its entries empty */
        l_blank_m &= ~(1u << b);
        if (smp_bank_live((int)b)) {
            l_kind = K_BLANK;
            l_off = page_off(b);
            l_end = l_off + CMD_OFFSET;
            return 1;
        }
    }
    if (area_push >= 0) {                       /* v0.23: one slot's slice table */
        l_kind = K_AREA;
        l_area_read = 0;
        l_off = SLOFF(area_push);
        l_end = l_off + SLICE_TB;
        area_push = -1;
        return 1;
    }
    if (l_entry >= 0) {
        l_kind = K_ENTRY;
        l_off = page_off(G_BANK(l_entry)) + 8u + 16u * G_SLOT(l_entry);
        l_end = l_off + 16u;
        l_entry = -1;
        return 1;
    }
    if (l_slot == 0 && !l_order_ok)
        load_order();
    if (l_again_due >= 0) {                     /* v0.92: the second read, straight after the first */
        int k = l_again_due;
        l_again_due = -1;
        if (slot_range((u32)k))
            return 1;
    }
    while (l_slot < (u32)SMP_ALL)
        if (slot_range(smp_l_order[l_slot++]))
            return 1;
    while (l_slot == (u32)SMP_ALL && area_m) {  /* v0.23: the slice areas, before the pages */
        u32 b = low_bit(area_m);
        area_m &= ~(1u << b);
        if (b == 0 && smp_area_ok()) {          /* bank A's from the +Drive */
            l_kind = K_AREA;
            l_area_read = 1;
            l_off = SLICE_AREA;
            l_end = SLICE_AREA + SLAREA_BYTES;
            return 1;
        }
        if (b && smp_bank_live((int)b)) {       /* v0.65: B..D's from their pages' copies */
            l_kind = K_AREA;
            l_area_read = 0;
            l_off = BPAGE_OFF(b) + BANK_SLICES;
            l_end = l_off + SLAREA_BYTES;
            return 1;
        }
    }
    if (l_slot == (u32)SMP_ALL) {               /* last: the whole directory pages */
        l_slot++;
        l_full_m = live_pages();
    }
    while (l_full_m) {
        u32 b = low_bit(l_full_m);
        l_full_m &= ~(1u << b);
        if (smp_bank_live((int)b)) {
            l_kind = K_FULL;
            l_off = page_off(b);
            l_end = l_off + CMD_OFFSET;
            return 1;
        }
    }
    return 0;
}

static void job_start(const u8 *data, u32 off, u32 bytes)
{
    job_data = 0;
    job_base = off / 4u;
    job_n = bytes / 4u;
    job_fast_next = 0;
    job_data = data;
}

/* (2026-12-18) a block's check is over (or given up): a page that went over the send pages' second page: their words again.
 * Until this day they went as soon as the page was out, so before its check: they were in the DSP's sums and not in ours,
 * every try failed, and a project with a value there had its samples' load given up after seven */
static void block_over(u32 off, u32 bytes)
{
    if (off < FXP_OFFSET + 4u * FXP_WORDS && off + bytes > FXP_OFFSET)
        fxp_pending = 1;
}

static int job_sent(void)
{
    return job_fast_next >= job_n;
}

/* the two sums VERIFY makes (dnfw.sampler.program.verify_step) of the pool's words as they
 * are in memory (little-endian), over BUF: *A, *B. (2.1.1, load speed: once, as the chunk is read, not after its check;
 * the words read in place, no call a word.) BYTES nonzero: and the slot's byte sums of the chunk alone, from 0 (*X the
 * bytes' sum, *Y the sum of the running sums), which the check's pass joins to the slot's sum: the same sums as the
 * byte loop that ran after each check until 2.1.1 */
static void sums(const u8 *buf, u32 words, u32 *a, u32 *b, int bytes, u32 *x, u32 *y)
{
    u32 wa = 0, wb = 0, bx = 0, by = 0;
    const u8 *p = buf, *end = buf + 4u * words;
    if (bytes)
        for (; p < end; p += 4) {
            u32 b0 = p[0], b1 = p[1], b2 = p[2], b3 = p[3];
            wa += b0 | b1 << 8 | b2 << 16 | b3 << 24;
            wb += wa;
            bx += b0; by += bx;
            bx += b1; by += bx;
            bx += b2; by += bx;
            bx += b3; by += bx;
        }
    else
        for (; p < end; p += 4) {
            wa += p[0] | p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
            wb += wa;
        }
    *a = wa;
    *b = wb;
    *x = bx;
    *y = by;
}

static int is_recording(u32 k);
int smp_is_recording(int k)                     /* v0.25: the browser's "recorded" folder */
{
    return k >= 0 && k < POOL_SLOTS && is_recording((u32)k);
}

/* -- v0.25: the long names and folders (the import tool's; dnfw.sampler.machines META_*) -- */
#define META ((u8 *)(SMP_MIRROR + 0x80000u))
#define META_ROOM 0x2000u
_Static_assert(META_BYTES <= META_ROOM && 0x80000u + META_ROOM <= SMP_MIRROR_BYTES, "the meta block fits");
_Static_assert(META_PTR + 12u <= CMD_OFFSET, "the meta pointer lies before the command block");
int smp_meta_ok __attribute__((section(".data"))) = 0;
#define meta_ok smp_meta_ok

static void meta_read(void)
{
    meta_ok = 0;
    if (!dir_ok || le32(DIR + META_PTR) != META_PTR_MAGIC)
        return;
    u32 off = le32(DIR + META_PTR + 4), n = le32(DIR + META_PTR + 8);
    if (n < META_BYTES || n > META_ROOM || (off & 511u) || off < DATA_OFFSET || off + n > smp_hi
        || (off < REC_END && off + n > REC_OFFSET))
        return;
    n = (n + 511u) & ~511u;
    if (n > META_ROOM || image_read(off, n, META) != 0 || le32(META) != META_MAGIC)
        return;
    META[12 + META_FOLDERS * META_FOLDER_BYTES - 1] = 0;
    for (u32 f = 0; f < META_FOLDERS; f++)          /* every string ends inside its field */
        META[12 + META_FOLDER_BYTES * f + META_FOLDER_BYTES - 1] = 0;
    for (u32 k = 0; k < POOL_SLOTS; k++)
        META[12 + META_FOLDERS * META_FOLDER_BYTES + META_SLOT_BYTES * k + META_SLOT_BYTES - 1] = 0;
    meta_ok = 1;
}

static const u8 *meta_slot(int k)              /* v0.65: a bank's own meta block (its page's) */
{
    const u8 *m = G_BANK(k) ? BPAGE(G_BANK(k)) + BANK_META : META;
    return m + 12 + META_FOLDERS * META_FOLDER_BYTES + META_SLOT_BYTES * G_SLOT(k);
}
static int meta_has(int k)                      /* its meta block is there */
{
    return G_BANK(k) ? g_ok(k) : meta_ok;
}

/* slot K's long name (the tool's), if it has one and the instrument's own short name is
 * still what the tool made of it (its stem: upper case, A-Z 0-9 space _ # -, seven at most:
 * a rename on the instrument wins); else its short name */
const char *smp_long_name(int k)
{
    if (!g_ok(k))
        return "";
    const char *sh = smp_name(k);
    if (!meta_has(k))
        return sh;
    const char *ln = (const char *)meta_slot(k) + 4;
    if (!ln[0])
        return sh;
    char st[8];
    int n = 0;
    for (int j = 0; ln[j] && n < 7; j++) {
        char c = ln[j];
        if (c >= 'a' && c <= 'z')
            c = (char)(c - 32);
        if ((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == ' ' || c == '_' || c == '#' || c == '-')
            st[n++] = c;
    }
    st[n] = 0;
    for (int j = 0; j < 8; j++) {
        if (st[j] != sh[j])
            return sh;
        if (!st[j])
            break;
    }
    return ln;
}

int smp_folder_count(void)
{
    return meta_ok ? (int)(le32(META + 8) > META_FOLDERS ? META_FOLDERS : le32(META + 8)) : 0;
}

const char *smp_folder_name(int f)
{
    if (f < 0 || f >= smp_folder_count())
        return "";
    return (const char *)META + 12 + META_FOLDER_BYTES * (u32)f;
}

int smp_folder_of(int k)                        /* -1: in no folder */
{
    if (!g_ok(k) || !meta_has(k))
        return -1;
    int f = meta_slot(k)[0];                    /* (v0.65: banks B..D's name bank A's folders) */
    return f < smp_folder_count() ? f : -1;
}

void smp_load(void)                             /* load (again) whatever the image holds */
{
    smp_hi = header_read();
    dir_ok = smp_hi != 0;
    meta_read();
    if (smp_tables == 0) {                      /* v0.26: the tables, once, first */
        extern void smp_lamps_build(u32 key);   /* 2.0 lamps: their DSP units after the tables, sent with them; READY's */
        u32 key = le32(TBL) == TABLE_MAGIC && le32(TBL + 4) <= TABLE_ROOM - 512u ? checksum(TBL + 8, le32(TBL + 4)) : 0;
        smp_lamps_build(key);                   /* sum stays the tables' own (the base's key), the library has its own */
        smp_tables = tbl_bytes() ? 1 : -1;
        if (smp_tables == 1)                    /* 2026-11-12: READY's second word (dnfw.sampler.machines TABLE_SUM_AT) */
            tbl_sum = key;
    }
    if (!dir_ok && smp_tables != 1) {
        smp_lstate = L_IDLE;
        return;
    }
    for (int k = 0; k < SMP_ALL; k++) {         /* v0.65: every bank's */
        for (u32 j = 0; j < OVERVIEW_W; j++)
            OVW(k)[j] = 0;
        for (u32 j = 0; j < SLICE_MAX; j++)
            SCOL(k)[j] = 0;
    }
    smp_walk = 0;
    smp_walk_total = 0;                         /* v0.31: the frames due, for LOADING n% */
    for (int k = 0; k < SMP_ALL; k++) {
        if (!g_ok(k))
            continue;
        const u8 *e = ENTRY(k);
        u32 addr = le32(e), fr = le32(e + 4);
        if (addr >= SMP_POOL_DDR + DATA_OFFSET && fr)
            smp_walk_total += fr * FRAME_BYTES(e[12]);
    }
    l_order_ok = 0;
    fast_on = 1;
    smp_head_min = 0;                           /* v0.38: the whole page carries DIR's count */
    smp_head_due = 0;
    head_m = 0;
    area_m = 0;
    for (u32 k = 0; k < SMP_ALL / 32; k++)      /* v0.38: this load finds its own */
        pl_bad[k] = 0;
    for (u32 k = 0; k < SMP_ALL / 32; k++)      /* v0.92: and its own samples to come back */
        bk_m[k] = 0;
    bk_gen++;
    l_again = l_again_due = -1;                 /* v0.92: each load reads again for itself */
    l_slot = 0;
    l_kind = K_BLANK;
    l_entry = -1;
    l_end = 0;
    l_blank_m = dir_ok ? live_pages() : 0u;     /* v0.65: each page blank first */
    l_full_m = 0;
    smp_lstate = next_range() ? L_READ : L_DONE;
}

/* v0.33: +DRIVE's preview (FUNC + YES on a library sample, as the DT2's: its first ten
 * seconds through the main mix while held). The sample is not in the pool, so its first
 * PREVIEW_BYTES go from the +Drive to a stretch of the DSP's pool no slot uses (pool_room),
 * through the loader's checked path, and never to the +Drive's image; the DSP plays them
 * from there (CMD_PREVIEW at PREVIEW_AT) once the first PV_START bytes are in. */
#define PREVIEW_AT 0xFFFFu                  /* dnfw.sampler.program.PREVIEW_AT, PREVIEW_BYTES */
#define PREVIEW_BYTES (10u * 48000u * 2u)
#define PV_START 0x8000u                    /* playback starts once 32 KB are in (44 ms of link; it plays 96 KB/s,
                                             * the link fills ~744 KB/s, so the lead only grows). Was 128 KB */
#define PV_CHUNK 0x4000u                    /* a preview moves in 16 KB pieces: a move cuts the one in flight sooner */
static int pv_k __attribute__((section(".data"))) = -1;     /* the library entry, -1 none */
static u32 pv_off __attribute__((section(".data"))) = 0;
static u32 pv_bytes __attribute__((section(".data"))) = 0;
int smp_pv_state __attribute__((section(".data"))) = 0;  /* 0 none, 1 asked, 2 loading, 3 playing */
/* The transfer's own copy of which library sample and where (taken when it starts). A move asks
 * the next preview while the last one's transfer still runs; that transfer used to read pv_k and
 * pv_off, by then the next one's, failed, and cancelled the NEXT preview (pv_k = -1): silence. */
static int lpv_k __attribute__((section(".data"))) = -1;
static u32 lpv_off __attribute__((section(".data"))) = 0;
#if STEREO
/* a stereo sample's preview: its mono mix goes to the DSP (its preview player reads one int16 a frame), by the +DRIVE
 * preview's own way. PV_K is a stereo library entry, or PV_SLOT + a stereo slot of the pool (its frames from the image);
 * the DSP is never asked to play a stereo slot in place. PV_SRC: its first byte in the pool's image (a slot's; 0 for an
 * entry), PV_FR: its frames, 0 for a mono sample (then every line below is as it was); LPV_* the transfer's own, as above */
#define PV_SLOT 0x10000
static u32 pv_src __attribute__((section(".data"))) = 0, pv_fr __attribute__((section(".data"))) = 0;
static u32 pv_lp __attribute__((section(".data"))) = 0;
static u32 lpv_src __attribute__((section(".data"))) = 0, lpv_fr __attribute__((section(".data"))) = 0;

/* bytes [AT, AT + N) of the mix of the preview in transfer into BUF, N a multiple of 512 up to PV_CHUNK -> 0, or -1.
 * BUF (a stage, 64 KB) holds the frames read, then the mix over them: a frame's mix lies at or below the frame */
static int pv_mix(u32 at, u32 n, u8 *buf)
{
    extern int smp_lib_read(int k, u32 off, u32 bytes, void *b);
    u32 f0 = at / 2u, nf = n / 2u, have = lpv_fr > f0 ? lpv_fr - f0 : 0;
    if (have > nf)
        have = nf;
    u32 src = lpv_src + 4u * f0, lo = src & ~511u, hi = (src + 4u * have + 511u) & ~511u;
    if (have && (lpv_k >= PV_SLOT ? hi > POOL_BYTES || image_read(lo, hi - lo, buf) != 0
                                  : smp_lib_read(lpv_k, lo, hi - lo, buf) != 0))
        return -1;
    const u8 *p = buf + (src - lo);
    for (u32 i = 0; i < have; i++) {
        int m = st_mix(p + 4u * i);
        buf[2u * i] = (u8)m;
        buf[2u * i + 1u] = (u8)(m >> 8);
    }
    for (u32 i = 2u * have; i < n; i++)         /* past its end: silence */
        buf[i] = 0;
    return 0;
}
#endif

#if WR_STOREPROBE
/* 2.0's store probe (a test build; dnfw.waverider.storeprobe, docs/design/dsp-load/store-probe.md): 86 STORE PROBE moves
 * BYTES into a free stretch of the DSP's pool over the link as a load does (K_PROBE: CHUNK pieces, each VERIFYed), from
 * the ColdFire's RAM (its tables: route b) or from a +Drive library entry (route c), and keeps the link periods, the
 * +Drive's read ticks (DTCN0, 132 MHz) and the guard's counts (csrc/meter/skips.c) before and after */
#define K_PROBE (K_LIB + 1)
#define SP_DTCN0 (*(volatile u32 *)0xFC07000Cu)
enum { SP_IDLE, SP_ASKED, SP_RUNNING, SP_DONE, SP_FAILED, SP_NOROOM };
static int sp_state __attribute__((section(".data"))) = SP_IDLE;
static u32 sp_src __attribute__((section(".data"))) = 0;          /* 1 RAM, 2 +Drive */
static int sp_k __attribute__((section(".data"))) = -1;
static u32 sp_bytes __attribute__((section(".data"))) = 0;
static u32 sp_off __attribute__((section(".data"))) = 0;
static u32 sp_p0 __attribute__((section(".data"))) = 0, sp_p1 __attribute__((section(".data"))) = 0;   /* periods */
static u32 sp_c0 __attribute__((section(".data"))) = 0, sp_c1 __attribute__((section(".data"))) = 0;   /* DTCN0 */
static u32 sp_read __attribute__((section(".data"))) = 0;         /* DTCN0 ticks inside smp_lib_read */
static u32 sp_reads __attribute__((section(".data"))) = 0;
static u32 sp_retry0 __attribute__((section(".data"))) = 0, sp_retries __attribute__((section(".data"))) = 0;
static u32 sp_skc[2][4] __attribute__((section(".data"))) = {{0}};  /* before, after: notes, cuts, blocks out, wipes */
void put32(u8 *p, u32 v);

static void sp_counts(u32 *c)
{
    extern u32 skc_notes, skc_cuts, skc_ins_blocks, skc_wipes;
    c[0] = skc_notes;
    c[1] = skc_cuts;
    c[2] = skc_ins_blocks;
    c[3] = skc_wipes;
}

/* the probe's load ended (load_poll, as its last piece checks out or the link gives up): OK 1 all in */
static void sp_end(int ok)
{
    sp_p1 = periods;
    sp_c1 = SP_DTCN0;
    sp_retries = smp_retries - sp_retry0;
    sp_counts(sp_skc[1]);
    sp_state = ok ? SP_DONE : SP_FAILED;
}
#endif

/* 2.1.1 (load speed, docs/design/sampling/load-speed.md): a slot's frames go a chunk ahead. While the DSP checks chunk N,
 * chunk N + 1 (the same range's next, K_FRAMES only) is already read into the other stage and on the link; its check is
 * asked as soon as N's passed. The DSP receives one range while it sums another (dnfw.sampler.program: tdm_rx and
 * verify_step each block). A chunk that fails is sent again alone (the one ahead waits, read, and goes after it); the one
 * ahead is never taken unless it is the very next chunk of the range still loading. Its bytes are the image's: an image
 * write over them drops it (it is read again). Every other kind, and every chunk's check, as before */
#define STAGE_B ((u8 *)(SMP_MIRROR + 0x230000u))   /* the second stage: the mirror's free part above the sums */
_Static_assert(0x22C000u + 20u * POOL_SLOTS <= 0x230000u && 0x230000u + CHUNK <= 0x300000u,
               "the second stage lies between the slots' sums and the library's extension");
static u8 *l_buf __attribute__((section(".data"))) = 0;          /* the chunk in flight's bytes: STAGE(0) or STAGE_B */
static u32 l_wa __attribute__((section(".data"))), l_wb __attribute__((section(".data")));   /* their VERIFY sums */
static u32 l_bx __attribute__((section(".data"))), l_by __attribute__((section(".data")));   /* their byte sums */
static int a_on __attribute__((section(".data"))) = 0;           /* the chunk ahead: 0 none, 1 read, 2 read and its job on */
static u8 *a_buf __attribute__((section(".data"))) = 0;
static u32 a_off __attribute__((section(".data"))) = 0, a_bytes __attribute__((section(".data"))) = 0;
static u32 a_wa __attribute__((section(".data"))), a_wb __attribute__((section(".data")));
static u32 a_bx __attribute__((section(".data"))), a_by __attribute__((section(".data")));

static void ahead_drop(u32 lo, u32 hi)          /* (image_write) the image changes in [LO, HI) */
{
    if (a_on && lo < a_off + a_bytes && hi > a_off)
        a_on = 0;
}

/* the chunk at OFF, N bytes, of the range loading (l_kind), into BUF -> 0, or -1: stop (the state is L_IDLE) */
static int chunk_read(u8 *buf, u32 off, u32 n)
{
    if (l_kind == K_TABLES || l_kind == K_LIB || l_kind == K_READY || l_kind == K_PREVIEW || (l_kind == K_AREA && !l_area_read))
        span_drop(off, off + n);                        /* v0.38: not the image's bytes */
#if WR_STOREPROBE
    if (l_kind == K_PROBE)
        span_drop(off, off + n);
#endif
    if (l_kind == K_AREA) {                             /* v0.23: from the copy */
        u8 *ram = ram_of(off);                          /* (v0.65: bank A's or a page's) */
        if (!ram)
            return -1;
        if (l_area_read) {
            if (image_read(off, n, buf) != 0)
                return -1;
            for (u32 k = 0; k < n; k++)
                ram[k] = buf[k];
        } else {
            for (u32 k = 0; k < n; k++)
                buf[k] = ram[k];
        }
        slices_add(off, n, buf);
    } else if (l_kind == K_TABLES) {                    /* v0.26: from the ColdFire's RAM */
        u32 len = le32(TBL + 4), o = off - TABLE_AREA;
        for (u32 k = 0; k < n; k++, o++)                /* the tables, then zeros */
            buf[k] = o < len ? TBL[8u + o] : 0u;
    } else if (l_kind == K_LIB) {                       /* 2026-12-20: the lamps' library, from their files */
        if (smp_lamps_lib_get(off - LIB_AREA, n, buf) != 0)
            smp_lamps_lib_bad++;                        /* (zeros there: the DSP's sum refuses it, the lamps stay out) */
    } else if (l_kind == K_READY) {
        for (u32 k = 0; k < n; k++)
            buf[k] = 0;
        put_le32(buf, TABLE_MAGIC);
        put_le32(buf + TABLE_SUM_AT, tbl_sum);          /* this build's tables, not another's (SM.table_sum) */
        put_le32(buf + LD_LIB_READY_AT, LD_LIB_READY);  /* 2.0: and THIS boot's library (lamps.c) is in: the DSP's
                                                         * loader cleared the word in its first block (dnfw.waverider.loader) */
    } else if (l_kind == K_PREVIEW) {                   /* v0.33: +DRIVE's preview, from the library */
        extern int smp_lib_read(int k, u32 off, u32 bytes, void *buf);
#if STEREO
        if (lpv_k < 0 || (lpv_fr ? pv_mix(off - lpv_off, n, buf)
                                 : smp_lib_read(lpv_k, off - lpv_off, n, buf)) != 0) {
#else
        if (lpv_k < 0 || smp_lib_read(lpv_k, off - lpv_off, n, buf) != 0) {
#endif
            if (lpv_k >= 0 && pv_k == lpv_k && smp_pv_state >= 2)
                pv_k = -1;                              /* the +Drive refused this very one */
            lpv_k = -1;
            return -1;
        }
#if WR_STOREPROBE
    } else if (l_kind == K_PROBE) {                     /* the store probe: from the +Drive (timed) or from RAM */
        if (sp_src == 2) {
            extern int smp_lib_read(int k, u32 off, u32 bytes, void *buf);
            u32 t = SP_DTCN0;
            int bad = smp_lib_read(sp_k, off - sp_off, n, buf);
            sp_read += SP_DTCN0 - t;
            sp_reads++;
            if (bad) {
                sp_end(0);
                return -1;
            }
        } else {
            u32 len = le32(TBL + 4), j = len ? (off - sp_off) % len : 0;
            for (u32 k = 0; k < n; k++) {
                buf[k] = len ? TBL[8u + j] : (u8)k;
                if (++j >= len)
                    j = 0;
            }
        }
#endif
    } else if (l_kind == K_FRAMES) {
        if (image_read(off, n, buf) != 0)
            return -1;                                  /* the +Drive refused: stop */
        overview_add(off, n, buf);
        slices_add(off, n, buf);
    } else {                                            /* a directory page's: from its RAM */
        u8 *ram = ram_of(off);                          /* (v0.65: bank A's DIR, or B..D's) */
        u32 pb = off < BANK_AREA ? 0u : 1u + (off - BANK_AREA) / BANK_PAGE, base = page_off(pb);
        if (!ram || off + n > base + DIR_BYTES)
            return -1;
        for (u32 k = 0; k < n; k++)
            buf[k] = ram[k];
        if (off == 0 && n >= 8u && le32(DIR + 4) < smp_head_min && smp_head_min <= POOL_SLOTS)
            put_le32(buf + 4, smp_head_min);            /* v0.38: a recording's slot is counted */
        if (l_kind == K_BLANK)
            for (u32 k = base + 8u; k < base + 8u + 16u * POOL_SLOTS; k++)
                if (k >= off && k < off + n)
                    buf[k - off] = 0;
        for (u32 s = 0; s < POOL_SLOTS; s++) {          /* v0.38: frames that did not match */
            u32 at = base + 8u + 16u * s;
            if (bad(pb * POOL_SLOTS + s) && at >= off && at + 16u <= off + n)
                for (u32 j = 0; j < 16; j++)
                    buf[at + j - off] = 0;
        }
    }
    return 0;
}

/* (L_SEND, as the chunk in flight's check is asked) the range's next chunk: read into the other stage and on the link */
static void ahead_start(void)
{
    if (a_on == 2 || l_kind != K_FRAMES || !fast_on)
        return;
    u32 o = l_chunk_off + l_chunk_bytes;
    if (a_on == 1 && a_off == o) {                      /* read already (the one in flight was sent again): its job */
        job_start(a_buf, a_off, a_bytes);
        a_on = 2;
        return;
    }
    a_on = 0;
    if (o >= l_end)
        return;
    u32 n = l_end - o < CHUNK ? l_end - o : CHUNK;
    u8 *b = l_buf == STAGE(0) ? STAGE_B : STAGE(0);
    if (image_read(o, n, b) != 0)
        return;                                         /* (no chunk ahead: the plain path reads it, and stops there) */
    a_buf = b;
    a_off = o;
    a_bytes = n;
    a_on = 2;
    job_start(b, o, n);                                 /* on the link at once; the rest meanwhile */
    overview_add(o, n, b);
    slices_add(o, n, b);
    sums(b, n / 4u, &a_wa, &a_wb, l_entry >= 0, &a_bx, &a_by);
}

static void load_poll(void)
{
    if (smp_lstate == L_READ) {
        a_on = 0;                                       /* (a new range, or one cut short: nothing ahead) */
        u32 n = l_end - l_off, cap = l_kind == K_PREVIEW ? PV_CHUNK : CHUNK;
        if (n > cap)
            n = cap;
        l_buf = STAGE(0);
        if (chunk_read(l_buf, l_off, n) != 0) {
            smp_lstate = L_IDLE;
            return;
        }
        l_chunk_off = l_off;
        l_chunk_bytes = n;
        l_tries = 0;
        job_start(l_buf, l_off, n);                     /* on the link at once, */
        sums(l_buf, n / 4u, &l_wa, &l_wb, l_kind == K_FRAMES && l_entry >= 0, &l_bx, &l_by);   /* summed meanwhile */
        l_since = 0;
        smp_lstate = L_SEND;
        return;
    }
    if (smp_lstate == L_SEND) {
        if (!job_sent())
            return;
        /* the check at once (2.1.1; until then 6 periods later, in a later pass): the command goes out after every
         * packet of the job (one stream, the interrupt writes them in order), and the DSP takes a command in the block's
         * recorder(), after that block's tdm_rx, so its sums start on every word sent before it
         * (dnfw.sampler.program run_recorder). A word missing for any reason: the sums differ, the chunk goes again */
        l_vseq = smp_command(CMD_VERIFY, l_chunk_off / 4u, l_chunk_bytes / 4u, 0, 0) & 0xFFFFu;
        l_since = periods;
        smp_lstate = L_VERIFY;
        ahead_start();                                  /* and the chunk ahead read and sent meanwhile */
        return;
    }
    if (smp_lstate != L_VERIFY)
        return;
    int ok = smp_status(st);
    if (ok && st[14] == l_vseq) {
        if ((st[10] | (u32)st[11] << 16) == l_wa && (st[12] | (u32)st[13] << 16) == l_wb) {
            block_over(l_chunk_off, l_chunk_bytes);
            if (l_kind == K_FRAMES)
                smp_walk += l_chunk_bytes;
            if (l_kind == K_FRAMES && l_entry >= 0) {   /* v0.38: the slot's sum runs on (the chunk's own sums, joined) */
                l_sb += l_chunk_bytes * l_sa + l_by;
                l_sa += l_bx;
            }
            l_off += l_chunk_bytes;
            if (l_kind == K_FRAMES && l_entry >= 0 && l_off >= l_end)
                slot_done();
            if (l_kind == K_ENTRY && l_slot > (u32)SMP_ALL && l_off >= l_end)   /* v0.38: a live entry: */
                head_m |= 1u << (l_off - 16u < BANK_AREA ? 0u : 1u + (l_off - 16u - BANK_AREA) / BANK_PAGE);   /* its page's count next */
            if (l_kind == K_HEAD && l_off >= l_end)
                smp_heads++;
#if WR_STOREPROBE
            if (l_kind == K_PROBE && l_off >= l_end)
                sp_end(1);
#endif
            if (a_on && a_off == l_off && l_off < l_end && l_kind == K_FRAMES) {   /* the chunk ahead is the next: in flight */
                l_buf = a_buf;
                l_chunk_off = a_off;
                l_chunk_bytes = a_bytes;
                l_wa = a_wa;
                l_wb = a_wb;
                l_bx = a_bx;
                l_by = a_by;
                l_tries = 0;
                if (a_on == 1)
                    job_start(l_buf, l_chunk_off, l_chunk_bytes);
                a_on = 0;
                l_since = 0;
                smp_lstate = L_SEND;
                load_poll();                            /* (its packets may all be out: its check at once) */
                return;
            }
            a_on = 0;
            smp_lstate = l_off < l_end || next_range() ? L_READ : L_DONE;
            if (smp_lstate == L_READ)
                load_poll();                            /* (the next chunk read in this pass, not the next) */
            return;
        }
    } else if (periods - l_since < 1500u) {
        return;                                         /* a second for the DSP to answer */
    }
    smp_retries++;                                      /* wrong, or no answer: again */
    if (++l_tries > 6) {
        fast_on = 0;                                    /* nothing gets through: stop */
        a_on = 0;
        block_over(l_chunk_off, l_chunk_bytes);
        if (l_kind == K_PREVIEW && pv_k == lpv_k && smp_pv_state >= 2)
            pv_k = -1;                                  /* v0.33: and no preview of half of it */
        if (l_kind == K_PREVIEW)
            lpv_k = -1;
#if WR_STOREPROBE
        if (l_kind == K_PROBE)
            sp_end(0);
#endif
        smp_lstate = L_IDLE;
        return;
    }
    if (a_on == 2)
        a_on = 1;                                       /* (the one ahead waits, read: it goes after this one) */
    job_start(l_buf, l_chunk_off, l_chunk_bytes);
    l_since = 0;
    smp_lstate = L_SEND;
}

/* -- saving the recorder's slots to the image ------------------------------------------------ */

extern int rec_state;
extern u32 rec_frames;
extern int rec_dest_taken;                      /* the slot the last recording went into */
int smp_saved __attribute__((section(".data"))) = 0;      /* 1 saved, -1 failed, 0 neither */
static int sstate __attribute__((section(".data"))) = 0;
static u32 s_slot __attribute__((section(".data"))) = 0;
static u32 s_off __attribute__((section(".data"))) = 0;  /* bytes, in the pool */
static u32 s_end __attribute__((section(".data"))) = 0;
static u32 s_n __attribute__((section(".data"))) = 0;    /* this window's words */
static u32 s_since __attribute__((section(".data"))) = 0;
static u32 s_tries __attribute__((section(".data"))) = 0;
static u32 s_frames __attribute__((section(".data"))) = 0;
static u32 s_peak __attribute__((section(".data"))) = 0;      /* v0.25: for the normalising */
/* v0.63 (the owner: saving a FLEX buffer normalised it, and the slot shares the frames the
 * buffer is still playing, so the playing take jumped to full scale): set by rec.c's bn_save
 * before smp_save_recording, the save keeps its frames as they lie -- saved, never normalised.
 * The RECORDER's own saves still normalise (v0.41). s_keep is the save's copy */
u32 smp_save_keep __attribute__((section(".data"))) = 0;
/* v0.64.1 merge: set with smp_save_keep when the kept take is stored 1 / TAKE_HEAD of its level (a FLEX
 * take of a track, machines.py TAKE_HEAD): its entry's format word gets TAKE_HEAD_BIT (bit 17), which the
 * DSP reads as it reads a FLEX buffer's mark, so the slot plays at the buffer's level (never normalised).
 * s_head is the save's copy */
u32 smp_save_head __attribute__((section(".data"))) = 0;
static u32 s_head __attribute__((section(".data"))) = 0;
#define TAKE_HEAD_BIT (1u << 17)
static u32 s_keep __attribute__((section(".data"))) = 0;
static u32 s_place __attribute__((section(".data"))) = 0;

/* v0.33: where the recorder's save is (the recorder's NORMALIZING waits on it): a value that
 * changes while it moves, 0 when none runs */
u32 smp_save_mark(void)
{
    /* v0.41 (the owner: NORMALIZING sat for minutes, then the RECORDER came back; the take
     * was fine): v0.33..v0.40's mark held only the save's own place, which stands still while
     * the normalised take goes back to the DSP (state 4: the loader's read, send and check, a
     * long take's for a while), and while state 3 waits for the loader to be free (a page's
     * samples loading, a preview, LOAD TO PROJECT). v0.40 normalises every take, so every take
     * took that road, and the 20-second watchdog in rec.c gave up on a save that was moving.
     * The loader's place is in the mark now: only a save in which nothing moves for 20 s ends it */
    if (!sstate)
        return 0u;
    return (s_off ^ (u32)sstate << 28 ^ s_tries << 24
            ^ (sstate >= 3 ? l_off * 2654435761u ^ (u32)smp_lstate << 20 : 0u)) | 1u;
}

static int is_recording(u32 k)                  /* slot K's frames lie in the recordings' area */
{
    const u8 *e = ENTRY(k);
    u32 a = le32(e), f = le32(e + 4);
    return dir_ok && a >= SMP_POOL_DDR + REC_OFFSET && a < SMP_POOL_DDR + REC_END && f;
}

/* slot K holds nothing (SAMP K + 1) */
int smp_slot_empty(int k)
{
    if (k < 0 || k >= SMP_ALL)
        return 0;
    if (!dir_ok || !g_ok(k))
        return 1;
    const u8 *e = ENTRY(k);
    return le32(e) < SMP_POOL_DDR + DATA_OFFSET || le32(e + 4) == 0;
}

/* v0.23: the slice area is free (no recording of v0.22's reaches into it) */
int smp_area_ok(void)
{
    for (u32 k = 0; k < POOL_SLOTS; k++) {
        if (!is_recording(k))
            continue;
        u32 a = le32(ENTRY(k)) - SMP_POOL_DDR, b = a + le32(ENTRY(k) + 4) * 2u;
        if (b > SLICE_AREA && a < SLICE_AREA + SLAREA_BYTES)
            return 0;
    }
    return 1;
}

/* where a recording into slot DEST may go: the largest stretch of the recordings' area
 * that no other slot's recording uses (DEST's own old one is free: the recording replaces
 * it). -> its start, bytes into the area, a multiple of 512; *ROOM its length */
u32 smp_rec_place(int dest, u32 *room)
{
    u32 best = 0, best_len = 0;
    /* v0.38: and every other project's recordings (pools.c): their ends are candidates too,
     * and nothing starts inside one or runs into one. v0.88 (from RIFT; the owner: "the 32 MB
     * record space MUST clear with a new project"): no more. Every list but the open one kept its
     * takes' room for good (a deleted project's too), until an empty project said NO ROOM. The
     * area is the open project's: another project's take recorded over is held silent when that
     * project loads (pools.c area_entry), never played as these frames */
    const int skip_pl = 1;
    int nres = skip_pl ? 0 : smp_pl_res_count();
    extern u32 rt_rplace[BUF_HALVES], rt_rbytes[BUF_HALVES], rt_nx_place[BUF_N], rt_nx_need[BUF_N];   /* v0.44: 16 halves, 8 next places */
    for (int c = -1; c < POOL_SLOTS + nres + BUF_HALVES + BUF_N; c++) {    /* each candidate start: 0, or a recording's end */
        u32 s = 0;
        if (c >= POOL_SLOTS + nres) {           /* v0.41: a buffer take's end, or a next place's */
            int i = c - POOL_SLOTS - nres;
            u32 a = i < BUF_HALVES ? rt_rplace[i] : rt_nx_place[i - BUF_HALVES];
            u32 z = a + (i < BUF_HALVES ? rt_rbytes[i] : rt_nx_need[i - BUF_HALVES]);
            if (z == a || (i < BUF_HALVES && BUF_SLOT0 + i == dest))
                continue;
            s = (z + 511u) & ~511u;
        } else if (c >= POOL_SLOTS) {
            u32 z = smp_pl_res_end(c - POOL_SLOTS);
            if (z <= REC_OFFSET || z >= REC_OFFSET + REC_BYTES)
                continue;
            s = (z - REC_OFFSET + 511u) & ~511u;
        } else if (c >= 0) {
            if (c == dest || !is_recording((u32)c))
                continue;
            const u8 *e = ENTRY(c);
            s = (le32(e) - SMP_POOL_DDR - REC_OFFSET + le32(e + 4) * 2u + 511u) & ~511u;
        }
        if (s >= REC_BYTES)
            continue;
        u32 next = REC_BYTES;
        int inside = 0;
        for (int k = 0; k < POOL_SLOTS; k++) {
            if (k == dest || !is_recording((u32)k))
                continue;
            const u8 *e = ENTRY(k);
            u32 a = le32(e) - SMP_POOL_DDR - REC_OFFSET, b = a + le32(e + 4) * 2u;
            if (a <= s && s < b)
                inside = 1;
            if (a >= s && a < next)
                next = a & ~511u;
        }
        if (!skip_pl && smp_pl_clash(REC_OFFSET + s, REC_OFFSET + s + 1u))
            inside = 1;
        extern int rt_regions(int dest, u32 s, u32 *next);   /* v0.41: the buffers' takes, and their next places */
        if (rt_regions(dest, s, &next))
            inside = 1;
        u32 nx = skip_pl ? 0xFFFFFFFFu : smp_pl_next(REC_OFFSET + s);
        if (nx != 0xFFFFFFFFu && nx - REC_OFFSET < next)
            next = (nx - REC_OFFSET) & ~511u;
        if (!inside && next > s && next - s > best_len) {
            best = s;
            best_len = next - s;
        }
    }
    *room = best_len;
    return best;
}

/* v0.88: what holds the recordings' area when there is no room for a take: 1 the FLEX / REC-trig
 * buffers' takes or next places (rectrig.c), 0 this project's own recordings (UNLOAD ONE) */
int smp_rec_held(void)
{
    extern u32 rt_rbytes[BUF_HALVES], rt_nx_need[BUF_N];
    for (int i = 0; i < BUF_HALVES; i++)
        if (rt_rbytes[i])
            return 1;
    for (int i = 0; i < BUF_N; i++)
        if (rt_nx_need[i])
            return 1;
    return 0;
}

/* v0.88: any slot of bank A's 0..122 empty now (NO FREE SLOT only when none is) */
int rec_any_empty(void)
{
    for (int k = 0; k < 123; k++)
        if (smp_slot_empty(k))
            return 1;
    return 0;
}

/* from rec.c when a recording is done: into slot SLOT, its frames at OFF bytes into the
 * recordings' area, FRAMES of them */
void smp_save_recording(int slot, u32 off, u32 frames)
{
    if (!store_ok() || frames == 0 || sstate || slot < 0 || slot >= POOL_SLOTS - 1 || off >= REC_BYTES)
        return;
    if (frames > (REC_BYTES - off) / 2u)
        frames = (REC_BYTES - off) / 2u;
    s_slot = (u32)slot;
    s_place = off;
    s_frames = frames;
    s_off = REC_OFFSET + off;
    s_end = s_off + ((frames * 2u + 511u) & ~511u);
    /* v0.22: the slot's entry first (as the DSP already has it), so the frames read back
     * draw the slot's own waveform (overview_add), and none of an older one's is left */
    if (!dir_ok) {                                   /* no image yet: an empty pool */
        for (u32 k = 0; k < DIR_BYTES; k++)
            DIR[k] = 0;
        put_le32(DIR, POOL_MAGIC);
        dir_ok = 1;
    }
    s_head = smp_save_keep && smp_save_head ? TAKE_HEAD_BIT : 0u;   /* v0.64.1 merge */
    u8 *e = ENTRY(slot);
    if (slot < REC_FIRST)
        put_le32(LIBID(slot), 0);                /* v0.39: a recording: no library sample's */
    put_le32(e, SMP_POOL_DDR + REC_OFFSET + off);
    put_le32(e + 4, frames);
    put_le32(e + 8, 0x3F800000u);                    /* rate 1.0 */
    put_le32(e + 12, 1u | s_head);                   /* int16 (v0.64.1: + the take's mark) */
    overview_clear(slot);
    smp_saved = 0;
    s_peak = 0;
    s_keep = smp_save_keep;
    smp_save_keep = 0;
    smp_save_head = 0;
    sstate = 1;
}

/* v0.25: the largest |frame| of the recording in the window BUF (bytes [OFF, OFF + BYTES) of
 * the pool), for the normalising after the save */
static void peak_add(u32 off, u32 bytes, const u8 *buf)
{
    u32 lo = REC_OFFSET + s_place, hi = lo + s_frames * 2u;
    u32 a = lo > off ? lo : off, b = hi < off + bytes ? hi : off + bytes;
    for (u32 x = a & ~1u; x + 1 < b; x += 2) {
        int v = (short)(buf[x - off] | buf[x - off + 1] << 8);
        if (v < 0) v = -v;
        if ((u32)v > s_peak) s_peak = (u32)v;
    }
}

/* v0.25: the recording brought to full scale, as the DT2 normalises one (its peak to
 * NORM_PEAK), in the +Drive's copy, a chunk a pass; then the loader's own path (read,
 * sent, checked) gives the DSP the same frames */
/* v0.30: to -6 dB, and by at most +24 dB (a user, and the owner: "incredibly loud" -- full
 * scale sat far above the DN2's own machines, and a quiet take's noise came up with it).
 * v0.41 (the owner: a resampled take came out ~6 dB under what was played, "just record and
 * normalize like the DT2 does"): to full scale, the take's peak to 32,767, as the DT2, the
 * Octatrack and the Digitakt do right after a recording -- ANY take that is not all zero,
 * however quiet (the owner: recording silence and normalising it gives a noise source to
 * ping filters and FX with, as on those). No gain cap and no floor; a take of exact zeros
 * stays zero, one already at full scale is untouched. The one guardrail: never clip. The
 * gain is (32,767 << 16) / peak, floored, so the peak lands on 32,767 at most (a peak of 1:
 * x32,767; v * gi stays within int16 since |v| <= peak) */
#define NORM_PEAK 32767u
static void norm_chunk(void)
{
    u32 lo = REC_OFFSET + s_place, hi = lo + s_frames * 2u;
    u32 n = s_end - s_off;
    if (n > CHUNK)
        n = CHUNK;
    u8 *b = STAGE(1);
    if (image_read(s_off, n, b) != 0) {
        sstate = 0;
        smp_saved = -1;
        return;
    }
    u32 g = (NORM_PEAK << 16) / s_peak;               /* the gain, 16 fractional bits */
    int gi = (int)(g >> 16), gf = (int)(g & 0xFFFFu);
    u32 a = lo > s_off ? lo : s_off, e = hi < s_off + n ? hi : s_off + n;
    for (u32 x = a & ~1u; x + 1 < e; x += 2) {
        int v = (short)(b[x - s_off] | b[x - s_off + 1] << 8);
        int w = v * gi + ((v * gf) >> 16);
        if (w > 32767) w = 32767;
        if (w < -32768) w = -32768;
        b[x - s_off] = (u8)w;
        b[x - s_off + 1] = (u8)((u32)w >> 8);
    }
    if (image_write(s_off, n, b) != 0) {
        sstate = 0;
        smp_saved = -1;
        return;
    }
    s_off += n;
}

int smp_norm_state(void)                        /* 1 normalising, 0 not */
{
    return sstate >= 3;
}

int smp_work_pct(void)                          /* how far the save, or the normalising, is */
{
    u32 lo = (REC_OFFSET + s_place) & ~511u, span = s_end > lo ? s_end - lo : 1u, at;
    if (sstate == 4)
        at = l_off > lo ? l_off - lo : 0u;
    else if (sstate >= 1)
        at = s_off > lo ? s_off - lo : 0u;
    else
        return 100;
    if (sstate == 3 || sstate == 4)             /* the normalising: the +Drive, then the DSP */
        return (int)((sstate == 3 ? 0u : 50u) + (at >> 8) * 50u / ((span >> 8) + 1u));
    return (int)((at >> 8) * 100u / ((span >> 8) + 1u));
}

static void save_window(void)
{
    u32 n = s_end - s_off;
    if (n > CHUNK)
        n = CHUNK;
    s_n = n / 4u;
    for (u32 k = 0; k < sizeof rx_have / sizeof rx_have[0]; k++)
        rx_have[k] = 0;
    rx_dest = 0;
    rx_base = s_off / 4u;
    rx_n = s_n;
    rx_dest = STAGE(1);
    smp_command(CMD_SEND, s_off / 4u, s_n, 0, 0);
    s_since = periods;
    s_tries = 0;
    sstate = 2;
}

static int window_whole(void)
{
    u32 packets = (s_n + TX_WORDS - 1) / TX_WORDS;
    for (u32 p = 0; p < packets; p++)
        if (!(rx_have[p >> 5] & 1u << (p & 31)))
            return 0;
    return 1;
}

static void save_poll(void)
{
    if (sstate == 3) {                          /* v0.25: normalising the +Drive's copy */
        if (s_off < s_end) {
            norm_chunk();
            return;
        }
        if (smp_lstate != L_DONE && smp_lstate != L_IDLE)
            return;
        u32 lo = (REC_OFFSET + s_place) & ~511u;   /* then the DSP's, as the loader loads */
        overview_clear((int)s_slot);
        l_kind = K_FRAMES;
        l_off = lo;
        l_end = s_end;
        l_entry = -1;
        l_slot = (u32)SMP_ALL + 1u;
        area_push = -1;
        fast_on = 1;
        smp_lstate = L_READ;
        sstate = 4;
        return;
    }
    if (sstate == 4) {
        if (smp_lstate == L_DONE || smp_lstate == L_IDLE) {
            sstate = 0;
            smp_saved = smp_lstate == L_DONE ? 1 : -1;
        }
        return;
    }
    if (sstate == 1) {
        save_window();
    } else if (sstate == 2) {
        if (window_whole()) {
            rx_dest = 0;
            if (image_write(s_off, s_n * 4u, STAGE(1)) != 0) {
                sstate = 0;
                smp_saved = -1;
                return;
            }
            overview_add(s_off, s_n * 4u, STAGE(1));
            peak_add(s_off, s_n * 4u, STAGE(1));
            s_off += s_n * 4u;
            if (s_off < s_end) {
                save_window();
                return;
            }
            /* the slot's directory entry and name, into the image's directory page */
            u8 *e = ENTRY(s_slot);
            put_le32(e, SMP_POOL_DDR + REC_OFFSET + s_place);
            put_le32(e + 4, s_frames);
            put_le32(e + 8, 0x3F800000u);                    /* rate 1.0 */
            put_le32(e + 12, 1u | s_head);                   /* int16 (v0.64.1: + the take's mark) */
            u8 *nm = NAME(s_slot);                           /* REC + the slot, as SAMP shows it */
            u32 sn = s_slot + 1;
            nm[0] = 'R'; nm[1] = 'E'; nm[2] = 'C';
            nm[3] = (u8)('0' + sn / 100); nm[4] = (u8)('0' + sn / 10 % 10); nm[5] = (u8)('0' + sn % 10);
            nm[6] = 0; nm[7] = 0;
            if (le32(DIR + 4) < s_slot + 1)                  /* the count covers it */
                put_le32(DIR + 4, s_slot + 1);
            u32 bytes = smp_hi > s_end ? smp_hi : s_end;
            if (image_write(0, DIR_BYTES, DIR) != 0 || header_write(bytes) != 0) {
                sstate = 0;
                smp_saved = -1;
                return;
            }
            smp_hi = bytes;
            smp_pl_changed();                                /* v0.38: into the project's list */
            smp_head_due = 1;                                /* v0.38: and the count to the DSP */
            if (!s_keep && s_peak > 0u && s_peak < NORM_PEAK) {     /* not all zero, under full scale: normalised (v0.41); a FLEX save never (v0.63) */
                s_off = (REC_OFFSET + s_place) & ~511u;
                sstate = 3;
                return;
            }
            sstate = 0;
            smp_saved = 1;
        } else if (periods - s_since > 3000u) {               /* two seconds: ask again */
            if (++s_tries > 3) {
                rx_dest = 0;
                sstate = 0;
                smp_saved = -1;                              /* the link back is not there */
                return;
            }
            smp_command(CMD_SEND, s_off / 4u, s_n, 0, 0);
            s_since = periods;
        }
    }
}

/* -- v0.22: after a recording, the DT2's TRIM and NAME (rec.c) -------------------------------- */

static int dir_due __attribute__((section(".data"))) = 0;       /* DIR to the +Drive when idle (v0.65: bit b, bank b's page) */
#define DUE(k) (1 << G_BANK(k))
static int push_slot __attribute__((section(".data"))) = -1;    /* an entry the DSP must take */
/* v0.29: and the ones behind it (a multi-select DELETE changes many at once; each goes to
 * the DSP in turn, as one does) */
static u32 push_more[SMP_ALL / 32] __attribute__((section(".data"))) = {0};   /* (v0.65: global slots) */

static void push_entry(int k)
{
    if (push_slot < 0 || push_slot == k)
        push_slot = k;
    else if (k >= 0 && k < SMP_ALL)
        push_more[k >> 5] |= 1u << (k & 31);
}
static int area_slot_due __attribute__((section(".data"))) = -1; /* v0.23: a slot's slice table to the +Drive and the DSP */

void smp_push_slot(int k)                       /* v0.44: a slot's entry to the DSP (a BOUNCE take saved) */
{
    push_entry(k);
}

/* slot K's frames: 0 if none */
u32 smp_frames(int k)
{
    if (!g_ok(k) || smp_slot_empty(k))
        return 0;
    return le32(ENTRY(k) + 4);
}

/* slot K keeps frames [S, E) of what it holds: its entry moves (on an even frame, so the
 * address stays on a word), its waveform is redrawn from the columns it keeps */
int smp_trim(int k, u32 s, u32 e)
{
    u32 n = smp_frames(k);
    s &= ~1u;
    if (!n || e > n || s + 64u > e)
        return -1;
    u8 *en = ENTRY(k);
    put_le32(en, le32(en) + (STEREO ? FRAME_BYTES(en[12]) : 2u) * s);
    put_le32(en + 4, e - s);
    u8 *o = OVW(k), t[OVERVIEW_W];
    for (u32 j = 0; j < OVERVIEW_W; j++) {
        u32 f = s + (e - s) / OVERVIEW_W * j;
        u32 c = (f >> 6) * OVERVIEW_W / ((n >> 6) + 1);
        t[j] = o[c < OVERVIEW_W ? c : OVERVIEW_W - 1];
    }
    for (u32 j = 0; j < OVERVIEW_W; j++)
        o[j] = t[j];
    dir_due |= DUE(k);
    push_entry(k);
    return 0;
}

/* slot K forgets its sound (FUNC + NO on TRIM): an empty slot again, its room free */
void smp_discard(int k)
{
    if (!g_ok(k) || G_SLOT(k) >= POOL_SLOTS - 1 || !dir_ok)
        return;
    u8 *en = ENTRY(k);
    for (int j = 0; j < 16; j++)
        en[j] = 0;
    u8 *nm = NAME(k);
    for (int j = 0; j < NAME_BYTES; j++)
        nm[j] = 0;
    if (G_SLOT(k) < REC_FIRST || G_BANK(k))
        put_le32(LIBID(k), 0);                   /* v0.39: no library sample's any more */
    overview_clear(k);
    dir_due |= DUE(k);
    push_entry(k);
}

/* slot K's name (NAME_BYTES - 1 characters at most) */
void smp_rename(int k, const char *name)
{
    if (!g_ok(k) || !dir_ok)
        return;
    u8 *nm = NAME(k);
    int j = 0;
    for (; j < NAME_BYTES - 1 && name[j]; j++)
        nm[j] = (u8)name[j];
    for (; j < NAME_BYTES; j++)
        nm[j] = 0;
    dir_due |= DUE(k);
}

/* v0.46: a name from the naming screen (up to 35 characters): the short name its stem (upper
 * case, A-Z 0-9 space _ # -, seven at most: as LOAD TO PROJECT makes one), and, where the
 * pool keeps long names, the whole of it, so smp_long_name shows it and the +DRIVE browser
 * matches it to its library copy (smp_lib_slot_of) */
static void stem7(const char *ln, char *st);
static int meta_due __attribute__((section(".data"))) = 0;    /* META to the +Drive when idle (v0.65: bit b, bank b's) */
void smp_name_set(int k, const char *name)
{
    if (!g_ok(k) || !dir_ok || !name[0])
        return;
    char st[8];
    stem7(name, st);
    smp_rename(k, st[0] ? st : name);
    if (meta_has(k)) {
        u8 *m = (u8 *)meta_slot(k);
        u32 j = 0;
        for (; j < META_NAME_BYTES - 1 && name[j]; j++)
            m[4 + j] = (u8)name[j];
        for (; j < META_NAME_BYTES; j++)
            m[4 + j] = 0;
        meta_due |= DUE(k);
    }
}

/* -- v0.23: the slice editor's side (slice.c) ------------------------------------------------ */

static int an_state __attribute__((section(".data"))) = 0;      /* 0 idle, 1 running, 2 done, -1 failed */
static int an_slot __attribute__((section(".data"))) = -1;
#define D_ __attribute__((section(".data")))
static u32 an_lo D_ = 0, an_hi D_ = 0, an_at D_ = 0;           /* bytes into the image */
static u32 an_hop D_ = 64, an_n D_ = 0, an_acc D_ = 0, an_cnt D_ = 0;   /* frames a step; steps */
static int an_tries D_ = 0;                                      /* v0.40: the chunk's refused reads */
#define AN_TRIES 8
#if STEREO
static u32 an_fb D_ = 2u;                                        /* the slot's bytes a frame */
#else
#define an_fb 2u
#endif

#if STEREO
int smp_slot_st(int k)                          /* slot K holds a stereo sample */
{
    return smp_frames(k) && IS_ST(ENTRY(k)[12]);
}
#endif

/* slot K's frames and whether its frames are int16 (all that dn2samples and the recorder make), of one side or two */
u32 smp_slot_frames(int k, int *i16)
{
    u32 n = smp_frames(k);
    if (i16)
        *i16 = n && (ENTRY(k)[12] == 1 || IS_ST(ENTRY(k)[12]));
    return n;
}

/* v0.62 (impbox): the slice editor's deep zoom and its zero-crossing snap read a few frames of
 * the sample itself from the +Drive: frames [F0, F0 + N) of slot K (int16 only, N at most
 * FINE_MAX), at once, only while nothing else of ours reads or writes. -> the first frame's
 * bytes (little-endian int16), 0 if not now or not possible */
#define FINE_MAX 8192u
#define FINE ((u8 *)(SMP_MIRROR + 0x79000u))
_Static_assert(0x78000u + HIRES_W <= 0x79000u && 0x79000u + 2u * FINE_MAX + 512u <= 0x80000u,
               "the editor's frames lie between the fine waveform and the meta block");
u32 smp_fine_reads __attribute__((section(".data"))) = 0;
#if STEREO
/* a stereo slot's come as one side's: their mix (LOUD 0: the zero-crossing snap), or the louder side's sample of each
 * frame (LOUD 1: the drawing, as the waveforms are). Read into the analysis' stage, idle whenever this runs */
_Static_assert(4u * FINE_MAX + 512u <= CHUNK, "the editor's stereo frames fit the stage");
static const u8 *fine_st(u32 lo, u32 n, int loud)
{
    u32 a = lo & ~511u, b = (lo + 4u * n + 511u) & ~511u;
    if (b > POOL_BYTES || image_read(a, b - a, STAGE(3)) != 0)
        return 0;
    const u8 *p = STAGE(3) + (lo - a);
    for (u32 i = 0; i < n; i++, p += 4) {
        int m = st_mix(p);
        if (loud) {
            int l = (short)(p[0] | p[1] << 8), r = (short)(p[2] | p[3] << 8);
            m = (r < 0 ? -r : r) > (l < 0 ? -l : l) ? r : l;
        }
        FINE[2u * i] = (u8)m;
        FINE[2u * i + 1u] = (u8)(m >> 8);
    }
    smp_fine_reads++;
    return FINE;
}
int smp_fine_loud __attribute__((section(".data"))) = 0;   /* slice.c's fine_view sets it around its read */
#endif
const u8 *smp_frames_read(int k, u32 f0, u32 n)
{
    int i16;
    u32 fr = smp_slot_frames(k, &i16);
    if (!fr || !i16 || !n || n > FINE_MAX || f0 >= fr || n > fr - f0 || !store_ok()
        || sstate || an_state == 1 || (smp_lstate != L_DONE && smp_lstate != L_IDLE) || is_recording(k))
        return 0;
#if STEREO
    if (IS_ST(ENTRY(k)[12]))
        return fine_st(le32(ENTRY(k)) - SMP_POOL_DDR + 4u * f0, n, smp_fine_loud);
#endif
    u32 lo = le32(ENTRY(k)) - SMP_POOL_DDR + 2u * f0;
    u32 a = lo & ~511u, b = (lo + 2u * n + 511u) & ~511u;
    if (b - a > 2u * FINE_MAX + 512u || image_read(a, b - a, FINE) != 0)
        return 0;
    smp_fine_reads++;
    return FINE + (lo - a);
}

/* 2.1 (the User, 2026-12-25), the stored analysis (peaks.c, DN2Y; docs/design/sampling/load-speed.md 14): the
 * analysed slot's first AN_ONS transients, as energy steps (the frame: the step x an_hop), made once at the analysis'
 * end, or read with its fine waveform from the slot's record at its start (then no frame is read) */
#define AN_ONS 128u
static u16 an_ons[AN_ONS] __attribute__((section(".data")));
static u32 an_ons_n D_ = 0;
static u32 an_key D_ = 0;                                        /* the slot's identity when the analysis started */
extern u32 smp_pk_key(int k);
extern u32 smp_pk_get(int k, u32 fmt, u32 bytes, u8 *ovw, int *ovw_ok, u8 *hires, u16 *ons);
extern void smp_pk_put(int k, u32 key, u32 fmt, u32 bytes, const u8 *ovw, const u8 *hires, const u16 *ons, u32 n);
extern void smp_pk_poll(void);

/* read slot K's frames from the +Drive, a chunk a UI pass: the fine waveform (HIRES_W
 * column peaks 0..255) and the energy envelope the transient finder reads */
int smp_analyse(int k)
{
    int i16;
    u32 n = smp_slot_frames(k, &i16);
    if (!n || !i16 || an_state == 1 || !store_ok())
        return -1;
    an_slot = k;
    an_lo = le32(ENTRY(k)) - SMP_POOL_DDR;
#if STEREO
    an_fb = FRAME_BYTES(ENTRY(k)[12]);
#endif
    an_hi = an_lo + an_fb * n;
    an_at = an_lo & ~511u;
    an_hop = n / ENV_MAX + 1u;
    if (an_hop < 64u)
        an_hop = 64u;
    an_n = 0;
    an_acc = 0;
    an_cnt = 0;
    an_tries = 0;
    for (u32 j = 0; j < HIRES_W; j++)
        HIRES[j] = 0;
    an_ons_n = 0;
    an_key = smp_pk_key(k);
    u8 ovw[OVERVIEW_W];
    int ovw_ok = 0;
    u32 r = an_key ? smp_pk_get(k, ENTRY(k)[12], an_hi - an_lo, ovw, &ovw_ok, HIRES, an_ons) : 0u;
    if (r) {                                    /* 2.1: the slot's record: done at once */
        an_ons_n = r;
        if (ovw_ok && !smp_overview(k))
            for (u32 j = 0; j < OVERVIEW_W; j++)
                OVW(k)[j] = ovw[j];
        an_at = an_hi;
        an_state = 2;
        return 0;
    }
    an_state = 1;
    return 0;
}

/* v0.40 (a user: EDIT SLICE POINTS and CREATE SLICE GRID "sometimes return CANNOT READ IT;
 * repeatedly selecting eventually works"): the slice menus' start of the read. smp_analyse
 * refuses while any read runs, and the recorder's TRIM starts one on every saved take (rec.c),
 * 64 KB a UI pass: a long take's ran on for seconds after the recorder closed, and every
 * slice menu opened meanwhile said CANNOT READ IT. Here the menu's read comes first: another
 * slot's is dropped (TRIM falls back to its overview), the same slot's is kept. And it waits,
 * not fails, while the slot cannot be read yet: a pool switch under way, the +Drive not up,
 * the slot's take still being saved or normalised (its frames on the +Drive not yet final),
 * LOAD TO PROJECT still copying into it. -> 0 started (or running for K), 1 not now, -1 never
 * (no int16 sample there, no store) */
static int lp_into(int k);
int smp_analyse_ui(int k)
{
    if (smp_pl_busy() || !BLK_READY)
        return 1;
    if (!g_ok(k))
        return -1;
    if ((sstate && s_slot == (u32)k) || lp_into(k))
        return 1;
    int i16;
    if (!smp_slot_frames(k, &i16) || !i16 || !store_ok())
        return -1;
    if (an_state == 1 && an_slot == k)
        return 0;
    if (an_state == 1)
        an_state = 0;
    return smp_analyse(k) == 0 ? 0 : -1;
}

int smp_analysis(int *pct)
{
    if (pct)
        *pct = an_state == 1 && an_hi > an_lo ? (int)((an_at - (an_lo & ~511u)) / ((an_hi - an_lo) / 100u + 1u)) : 100;
    return an_state;
}

int smp_analysis_slot(void) { return an_slot; }   /* v0.33: whose the analysis is */
void smp_analyse_cancel(void) { if (an_state == 1) an_state = 0; }   /* v0.33: NO left it */

const u8 *smp_hires(void)
{
    return HIRES;
}

/* (2.1.1, load speed) N frames from P, the slot's frame I first: their column peaks into HIRES, their energy steps into
 * ENV. The values a loop over every frame computed until 2.1.1 (a column's index and the frame's index were a divide a
 * frame each, every sum and count a load and a store a frame): here runs of frames that share a column and an energy
 * step (at most 64, never across either's end), their peak and their energy in registers, the column's index once a run */
static __attribute__((noinline)) void an_scan(const u8 *p, u32 i, u32 n, u32 den)
{
    u32 acc = an_acc, cnt = an_cnt, nn = an_n, hop = an_hop;
    u8 *hr = HIRES;
    u32 col = (i >> 6) * HIRES_W / den;
    u32 cur = col < HIRES_W ? hr[col] : 0u;
    while (n) {
        u32 m = 64u - (i & 63u);
        if (m > hop - cnt)
            m = hop - cnt;
        if (m > n)
            m = n;
        n -= m;
        i += m;
        cnt += m;
#if STEREO
        if (an_fb == 4u) {                              /* the louder side, for the drawing and the transients */
            for (const u8 *e = p + 4u * m; p < e; p += 4) {
                u32 a = (u32)st_loud(p), pk = a >> 7, q = a >> 6;
                if (pk > cur)
                    cur = pk;
                acc += q * q;
            }
        } else
#endif
        for (const u8 *e = p + 2u * m; p < e; p += 2) {
            int v = (short)(p[0] | p[1] << 8);
            u32 a = (u32)(v < 0 ? -v : v), pk = (a >> 7) & 0xFFu, q = a >> 6;
            if (pk > cur)
                cur = pk;
            acc += q * q;
        }
        if (cnt == hop) {
            if (nn < ENV_MAX)
                ENV[nn++] = acc / hop;
            acc = 0;
            cnt = 0;
        }
        if (!(i & 63u)) {                               /* the next frame starts a column */
            if (col < HIRES_W)
                hr[col] = (u8)cur;
            col = (i >> 6) * HIRES_W / den;
            cur = col < HIRES_W ? hr[col] : 0u;
        }
    }
    if (col < HIRES_W)
        hr[col] = (u8)cur;
    an_acc = acc;
    an_cnt = cnt;
    an_n = nn;
}

/* (2.1) the first AN_ONS transients of the envelope, as energy steps, into an_ons: until 2.1 smp_onsets' own loop,
 * run each time with its MOST */
static void onsets_make(void)
{
    u32 top = 0;
    for (u32 k = 0; k < an_n; k++)
        if (ENV[k] > top)
            top = ENV[k];
    u32 floor = top / 10000u, gap = 2400u / an_hop;
    if (gap < 1u)
        gap = 1u;
    u32 c = 0;
    an_ons[c++] = 0;
    u32 last = 0;
    for (u32 k = 1; k < an_n && c < AN_ONS; k++) {
        u32 lo = k > 4u ? k - 4u : 0u, sum = 0;
        for (u32 j = lo; j < k; j++)
            sum += ENV[j] / 4u;
        u32 prev = sum * 4u / (k - lo);
        if (ENV[k] > floor && ENV[k] / 4u > prev && k - last >= gap
            && k * an_hop - an_ons[c - 1] * an_hop >= 2400u) {
            an_ons[c++] = (u16)k;
            last = k;
        }
    }
    an_ons_n = c;
}

/* one chunk of the analysis -> 1 when another may follow in this pass */
static int analyse_chunk(void)
{
    u32 n = an_hi - an_at;
    if (n > CHUNK)
        n = CHUNK;
    n = (n + 511u) & ~511u;
    if (image_read(an_at, n, STAGE(3)) != 0) {
        if (++an_tries < AN_TRIES)              /* v0.40: a refused read is tried again, the */
            return 0;                           /* next passes; AN_TRIES refusals in a row: failed */
        an_state = -1;
        return 0;
    }
    an_tries = 0;
    u32 frames = (an_hi - an_lo) / an_fb, den = (frames >> 6) + 1u;
    u32 x = an_at, lim = an_at + n < an_hi - 1u ? an_at + n : an_hi - 1u;
    if (x < an_lo)
        x += (an_lo - x + an_fb - 1u) / an_fb * an_fb;  /* the first frame at or past the slot's start */
    if (x < lim)
        an_scan(STAGE(3) + (x - an_at), (x - an_lo) / an_fb, (lim - x + an_fb - 1u) / an_fb, den);
    an_at += n;
    if (an_at >= an_hi) {
        an_state = 2;
        onsets_make();
        if (an_key)                             /* 2.1: its record, for the next time (the overview when whole) */
            smp_pk_put(an_slot, an_key, ENTRY(an_slot)[12], an_hi - an_lo,
                       (smp_lstate == L_DONE || smp_lstate == L_IDLE) ? smp_overview(an_slot) : 0, HIRES, an_ons,
                       an_ons_n);
    }
    return an_state == 1;
}

/* (2.1.1, load speed) chunks while this pass has spent less than AN_BUDGET periods on them, AN_MOST at most (one until
 * 2.1.1): the slice editor's waveform and the transients the grids are made from, sooner */
#define AN_BUDGET 45u
#define AN_MOST 4u
static void analyse_poll(void)
{
    if (an_state != 1)
        return;
    for (u32 t0 = periods, c = 1; analyse_chunk() && c < AN_MOST && periods - t0 < AN_BUDGET; c++)
        ;
}

/* the transients of the analysed slot, as the host tool finds them (dn2samples.onsets):
 * where the energy jumps fourfold over the last four steps, 50 ms apart at least. -> how
 * many starts (the first 0), at most MOST. (2.1: the first AN_ONS, made once at the analysis' end by onsets_make, or
 * the slot's record's: the finder walks the steps in time order and stops at MOST, so its answer for MOST is the first
 * MOST of its answer for AN_ONS) */
int smp_onsets(u32 *out, int most)
{
    if (an_state != 2 || most < 1)
        return 0;
    u32 c = (u32)most < an_ons_n ? (u32)most : an_ons_n;
    for (u32 j = 0; j < c; j++)
        out[j] = an_ons[j] * an_hop;
    return (int)c;
}

/* slot K's slices into T (start, end, loop each): -> how many. From the slice area's copy
 * or, made by the host tool, read from the +Drive */
int smp_slices_get(int k, u32 *t)
{
    if (!g_ok(k) || !dir_ok)
        return 0;
    const u8 *e = ENTRY(k);
    u32 ns, at = slice_table(k, &ns);
    if (!ns)
        return 0;
    const u8 *src;
    if (e[14] & 1) {
        src = SLTB(k);
    } else {
        u32 a0 = at & ~511u, nb = ((at + 12u * ns + 511u) & ~511u) - a0;
        if (nb > CHUNK || image_read(a0, nb, STAGE(3)) != 0)
            return 0;
        src = STAGE(3) + (at - a0);
    }
    for (u32 j = 0; j < 3u * ns; j++)
        t[j] = le32(src + 4u * j);
    return (int)ns;
}

/* slot K's slices from T (N of them, sorted by start): kept in the slice area, on the
 * +Drive and in the DSP (the table first, then the entry that points at it) */
int smp_slices_set(int k, const u32 *t, int n)
{
    if (!g_ok(k) || G_SLOT(k) >= POOL_SLOTS - 1 || !dir_ok || n < 0 || n > SLICE_MAX
        || (!G_BANK(k) && !smp_area_ok()) || !smp_frames(k))
        return -1;
    u32 fr = smp_frames(k);
    u8 *tb = SLTB(k);
    for (u32 j = 0; j < SLICE_TB; j++)
        tb[j] = 0;
    for (int j = 0; j < 3 * n; j++)
        put_le32(tb + 4 * j, t[j] > fr ? fr : t[j]);
    u8 *e = ENTRY(k);
    e[13] = (u8)n;
    e[14] = (u8)(n ? e[14] | 1u : e[14] & ~1u);
    for (int j = 0; j < SLICE_MAX; j++)
        SCOL(k)[j] = 0;
    for (int j = 0; j < n; j++) {
        u32 st = t[3 * j];
        SCOL(k)[j] = (u8)(st >= fr ? OVERVIEW_W - 1 : st / (fr / (OVERVIEW_W - 1) + 1u));
    }
    area_slot_due = k;                          /* to the +Drive, then the DSP */
    dir_due |= DUE(k);
    push_entry(k);
    return 0;
}

/* the directory to the +Drive, and a changed entry to the DSP, once nothing else runs */
static void edits_poll(void)
{
    if (sstate || (smp_lstate != L_DONE && smp_lstate != L_IDLE))
        return;
    if (dir_due) {
        u32 bytes = smp_hi;
        for (u32 k = 0; k < POOL_SLOTS; k++) {          /* the image runs to its last recording */
            if (!is_recording(k))
                continue;
            u32 a = le32(ENTRY(k)) - SMP_POOL_DDR + le32(ENTRY(k) + 4) * 2u;
            if (a > bytes)
                bytes = a;
        }
        bytes = (bytes + 511u) & ~511u;
        if (bytes < DIR_BYTES)
            bytes = DIR_BYTES;
        /* v0.65: every page that changed first (banks B..D's whole directory page), then the
         * header that checks them all */
        int ok = !(dir_due & 1) || image_write(0, DIR_BYTES, DIR) == 0;
        for (u32 b = 1; b < BANK_N && ok; b++)
            if (dir_due & (1 << b) && smp_bank_live((int)b)) {
                bimg_sum[b] = 0;                        /* (the image's copy: not the whole known) */
                ok = image_write(BPAGE_OFF(b), DIR_BYTES, BPAGE(b)) == 0;
                if (bytes < TABLE_AREA)
                    bytes = TABLE_AREA;                 /* the image runs past the pages */
            }
        dir_due = 0;
        if (ok && header_write(bytes) == 0) {
            smp_hi = bytes;
            smp_pl_changed();                       /* v0.38: into the project's list, at once */
        }
        return;
    }
    if (meta_due & 1 && meta_ok && le32(DIR + META_PTR) == META_PTR_MAGIC) {   /* v0.46: the long names */
        meta_due &= ~1;
        u32 mo = le32(DIR + META_PTR + 4), mn = (le32(DIR + META_PTR + 8) + 511u) & ~511u;
        image_write(mo, mn, META);
        return;
    }
    meta_due &= ~1;
    if (meta_due) {                                 /* v0.65: a bank's, in its page */
        u32 b = low_bit((u32)meta_due);
        meta_due &= ~(1 << b);
        if (smp_bank_live((int)b)) {
            bimg_sum[b] = 0;
            image_write(BPAGE_OFF(b) + BANK_META, BANK_SLICES - BANK_META, BPAGE(b) + BANK_META);
        }
        return;
    }
    if (area_slot_due >= 0) {                       /* v0.23: the slot's table's sectors */
        u32 so = SLOFF(area_slot_due);
        u32 a0 = so & ~511u;
        u32 a1 = (so + SLICE_TB + 511u) & ~511u;
        u8 *ram = ram_of(a0);
        if (G_BANK(area_slot_due))
            bimg_sum[G_BANK(area_slot_due)] = 0;
        if (ram)
            image_write(a0, a1 - a0, ram);
        u32 top = G_BANK(area_slot_due) ? TABLE_AREA : SLICE_AREA + SLAREA_BYTES;
        if (smp_hi < top && header_write(top) == 0)
            smp_hi = top;
        if (!smp_pl_busy())
            area_push = area_slot_due;              /* the table goes before the entry */
        area_slot_due = -1;
        smp_pl_changed();                           /* v0.38: the list takes the table too */
    }
    if (smp_pl_busy())                              /* v0.38: a switch: nothing of the old pool */
        return;                                     /*   goes to the DSP */
    if (push_slot < 0)                              /* v0.29: the next one waiting */
        for (int k = 0; k < SMP_ALL; k++)
            if (push_more[k >> 5] & (1u << (k & 31))) {
                push_more[k >> 5] &= ~(1u << (k & 31));
                push_slot = k;
                break;
            }
    if (push_slot >= 0 && fast_on) {                /* the loader's own path: sent, checked */
        l_entry = push_slot;
        push_slot = -1;
        l_slot = (u32)SMP_ALL + 1u;
        smp_lstate = next_range() ? L_READ : L_DONE;
    } else if (smp_head_due && fast_on && dir_ok) { /* v0.38: the count, on its own (a recording began) */
        l_entry = -1;
        l_slot = (u32)SMP_ALL + 1u;
        smp_lstate = next_range() ? L_READ : L_DONE;
    }
}

/* v0.38: a recording into slot K has begun (rec.c): the DSP plays it as it records only if
 * its count covers K, so the count goes to the DSP now (the directory itself takes the slot
 * when the recording is saved) */
void smp_count_cover(int k)
{
    if (k < 0 || k >= REC_FIRST)
        return;                                     /* the DSP's own slots need no count */
    if ((u32)k + 1u > smp_head_min)
        smp_head_min = (u32)k + 1u;
    smp_head_due = 1;
}

/* -- v0.31: LOAD TO PROJECT: a library sample (lib.c) into the first empty pool slot ----------
 * Queued from the browser; one at a time, one 64 KB chunk a pass while the loader and the
 * saver are idle: room in the pool's own areas (first fit among the slots' extents and the
 * meta block), the frames copied +Drive to +Drive, the slot's entry and name, the directory
 * saved, then that slot sent to the DSP by the loader's own checked path. */
extern int smp_lib_used(int k);
extern u32 smp_lib_frames(int k);
extern int smp_lib_fmt(int k);
extern u32 smp_lib_rate(int k);
extern const char *smp_lib_name(int k);
extern int smp_lib_read(int k, u32 off, u32 bytes, void *buf);
extern u8 *smp_lib_stage(void);
extern int smp_lib_busy(void);
#define LPQ 512                                 /* v0.84: was 16 (more ticked were dropped); the pool's slots are fewer. Ours had 128 (every user slot, SAMP 1..122, at once): 512 holds that and every bank's */
/* v0.92: in our RAM (the mirror, past the editor's frames: FINE ends at 0x7D200, META starts at 0x80000),
 * not in the page renderer's image, which it filled with 1 KB of zeros; it needs none (head and tail
 * say what holds a value) */
#define lp_q ((short *)(SMP_MIRROR + 0x7E000u))
_Static_assert(0x79000u + 2u * 8192u + 512u <= 0x7E000u && 0x7E000u + 2u * LPQ <= 0x80000u,
               "LOAD TO PROJECT's queue lies between the editor's frames and the meta block");
static u32 lp_head __attribute__((section(".data"))) = 0, lp_tail __attribute__((section(".data"))) = 0;
static int lp_k __attribute__((section(".data"))) = -1;      /* the library entry being copied */
static int lp_slot __attribute__((section(".data"))) = -1;
static int lp_into(int k) { return lp_k >= 0 && lp_slot == k; }   /* v0.40: LOAD TO PROJECT copying into K */
static u32 lp_off __attribute__((section(".data"))) = 0, lp_bytes __attribute__((section(".data"))) = 0;
static u32 lp_at __attribute__((section(".data"))) = 0;
int smp_lp_done __attribute__((section(".data"))) = 0;       /* loaded since the browser asked */
int smp_lp_full __attribute__((section(".data"))) = 0;       /* refused: no slot or no room */
int smp_lp_bank __attribute__((section(".data"))) = 0;       /* v0.65: the bank LOAD TO PROJECT fills first */
static int one_due __attribute__((section(".data"))) = -1;    /* a slot for the DSP, when idle */

u32 smp_lp_queued __attribute__((section(".data"))) = 0;    /* ever queued (the gate reads it) */

int smp_lib_load(int k)                          /* -> 0 queued */
{
    if (!smp_lib_used(k) || lp_head - lp_tail >= LPQ)
        return -1;
    lp_q[lp_head++ % LPQ] = (short)k;
    smp_lp_queued++;
    return 0;
}

int smp_lib_pending(void) { return (int)(lp_head - lp_tail) + (lp_k >= 0); }

/* v0.84 (kittito, 2026-11-12: "selecting several samples does not load them all"; moog, 11-01:
 * LOAD TO PROJ "nothing happens" with the pool full): the queue held 16 and v0.31..v0.83 dropped
 * the rest of a LOAD TO PROJECT without a word; it holds 512 now, more than the pool's slots.
 * When the pool has no slot or no room left (smp_lp_full, set by lp_poll), what is still queued
 * is let go and our MESSAGE box says so, once: "FULL: n NOT LOADED" (rec_poll calls this) */
u32 smp_lp_told __attribute__((section(".data"))) = 0;      /* POOL FULL said (for the gate) */
u32 smp_lp_left __attribute__((section(".data"))) = 0;      /* how many it let go, the last time */
int smp_bk_busy(void);
u32 smp_bk_told __attribute__((section(".data"))) = 0;      /* SAMPLES COMING BACK said (for the gate) */
void smp_fb_load_poll(void)
{
    static u32 told_at __attribute__((section(".data"))) = 0;
    static u32 bk_told_gen __attribute__((section(".data"))) = 0;
    if (bk_told_gen != bk_gen && smp_bk_busy()) {  /* v0.92: once a load, while its samples come back */
        bk_told_gen = bk_gen;
        /* in our MESSAGE box, as every notice of ours (msg.c lc_msg_local; the User, 2026-12-02/03), not stock's
         * title-bar pop-up as upstream's ("SAMPLES COMING BACK: %d" on 1.11's 0x446478c8): the box holds 20
         * letters, so the count is left out */
        extern void lc_msg_local(const char *text, u32 dur_100ms);
        lc_msg_local("SAMPLES COMING BACK", 20u);   /* 2 s, as the FULL notice below */
        smp_bk_told++;
    }
    if (!smp_lp_full)
        return;
    u32 left = 1u + (lp_head - lp_tail);        /* the one refused and those still queued */
    lp_tail = lp_head;
    smp_lp_full = 0;
    smp_lp_left = left;
    u32 now = *(volatile u32 *)0x4058F8D4u;      /* the UI's clock, 1,500 a second (1.12) */
    if (smp_lp_told && now - told_at < 1500u)
        return;                                 /* (one burst, said once) */
    told_at = now;
    /* in our MESSAGE box, as every notice of ours (msg.c lc_msg_local; the User, 2026-12-02/03), not
     * stock's pop-up as upstream's: its 20 letters hold "FULL: n NOT LOADED" with n up to 999 (upstream's
     * "POOL FULL: n NOT LOADED" is 25 with three digits) */
    char text[24];
    u32 m = 0;
    for (const char *c = "FULL: "; *c; c++)
        text[m++] = *c;
    char dig[4];
    u32 nd = 0, v = left > 999u ? 999u : left;
    do {
        dig[nd++] = (char)('0' + v % 10u);
        v /= 10u;
    } while (v);
    while (nd)
        text[m++] = dig[--nd];
    for (const char *c = " NOT LOADED"; *c; c++)
        text[m++] = *c;
    text[m] = 0;
    extern void lc_msg_local(const char *text, u32 dur_100ms);
    lc_msg_local(text, 20u);                    /* 2 s, as jump.c's and usbnote.c's */
    smp_lp_told++;
}

/* the pool slot holding library entry K (same frames, same short name), or -1 */
static void stem7(const char *ln, char *st)
{
    int n = 0;
    for (int j = 0; ln[j] && n < 7; j++) {
        char c = ln[j];
        if (c >= 'a' && c <= 'z')
            c = (char)(c - 32);
        if ((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == ' ' || c == '_' || c == '#' || c == '-')
            st[n++] = c;
    }
    st[n] = 0;
}

/* v0.39: the identity LOAD TO PROJECT gives a slot: the library sample's frames' adler-32
 * (lib.c's +16: the same audio wherever it lies, and a deleted entry's hole refilled reads
 * as another) mixed with the slot's own pool address (a slot whose frames were replaced
 * since no longer matches); never 0, which is none */
extern u32 smp_lib_sum(int k);
static u32 lib_id(u32 sum, u32 addr)
{
    u32 id = sum ^ (addr * 0x9E3779B1u);
    return id ? id : 1u;
}

int smp_lib_slot_of(int k)
{
    if (!dir_ok || !smp_lib_used(k))
        return -1;
    char st[8];
    const char *ln = smp_lib_name(k);
    stem7(ln, st);
    u32 fr = smp_lib_frames(k), rate = smp_lib_rate(k), fmt = (u32)smp_lib_fmt(k), sum = smp_lib_sum(k);
    /* v0.85: which banks are live, once a call (smp_bank_live walks the reserved extents; it was
     * asked twice for every slot of every bank, for every row the +DRIVE browser drew: a third of
     * the browser's time). Nothing in this loop changes it */
    u32 live = 0;
    for (int b = 1; b < BANK_N; b++)
        if (smp_bank_live(b))
            live |= 1u << b;
    for (int s = 0; s < SMP_ALL; s++) {         /* v0.65: every bank's (A's below the recorder's) */
        if (s < POOL_SLOTS ? s >= REC_FIRST : (G_SLOT(s) >= 127u || !(live >> G_BANK(s) & 1u)))
            continue;
        const u8 *e = ENTRY(s);
        /* the entry's frames, rate and format first; then smp_slot_empty's own test (dir_ok and g_ok
         * hold here: dir_ok above, g_ok by the bank's bit) */
        if (le32(e + 4) != fr || le32(e + 8) != rate || le32(e + 12) != fmt
            || le32(e) < SMP_POOL_DDR + DATA_OFFSET || le32(e + 4) == 0)
            continue;
        /* v0.39: only the slot LOAD TO PROJECT filled from this very sample. v0.38 went by the
         * frames and the names alone, and a pack's samples of one length (one tempo's loops,
         * padded one-shots) whose names are one for their 35 characters, or for their stem's
         * seven where the pool has no long names, all read as the first loaded: shown in its
         * slot, previewed as it, never loaded themselves (the owner, v0.38). A slot with no
         * identity (an older pool's, a recording, the host tools') matches nothing: such a
         * sample previews from the +Drive and loads into a slot of its own, never as another */
        if (le32(LIBID(s)) != lib_id(sum, le32(e)))
            continue;
        const char *nm = smp_name(s);
        int j = 0;
        while (j < 8 && st[j] == nm[j] && st[j])
            j++;
        if (j == 8 || st[j] != nm[j])
            continue;
        /* v0.35: the slot's long name too, where it has one (LOAD TO PROJ writes it): two
         * library samples of one length whose names differ past their seventh character
         * (a pack's "808 KICK A" and "808 KICK B") read as one, so the second never loaded
         * (Pablo, v0.33: "some of them don't update") */
        if (meta_has(s)) {
            const u8 *m = (const u8 *)meta_slot(s);
            if (m[0] == 0xFF && m[4]) {
                u32 i = 0;
                while (i < META_NAME_BYTES - 1 && m[4 + i] && m[4 + i] == (u8)ln[i])
                    i++;
                if (!(i == META_NAME_BYTES - 1 || (!m[4 + i] && !ln[i])))
                    continue;
            }
        }
        return s;
    }
    return -1;
}

static int clashes(u32 a, u32 z, u32 lo, u32 hi) { return a < hi && lo < z; }

/* BYTES (512-rounded) of room in the pool's areas -> its offset, or 0 */
static u32 pool_room_in(u32 bytes)
{
    static const u32 seg[2][2] = {{DATA_OFFSET, REC_OFFSET}, {REC_END, POOL_BYTES}};
    for (int g = 0; g < 2; g++) {
        u32 cand = seg[g][0], top = seg[g][1] < ram_top ? seg[g][1] : ram_top;
        int passes = SMP_ALL + 2 + smp_pl_res_count();        /* (each pass moves CAND on, or ends) */
        for (int pass = 0; pass <= passes; pass++) {
            int moved = 0;
            if (cand + bytes > top)
                break;
            u32 z = smp_pl_clash(cand, cand + bytes);       /* v0.38: another project's extents */
            if (z) {
                cand = z;
                moved = 1;
                continue;
            }
            for (u32 s = 0; s < (u32)SMP_ALL; s++) {           /* v0.65: every bank's */
                if (!g_ok((int)s))
                    continue;
                const u8 *e = ENTRY(s);
                u32 addr = le32(e), fr = le32(e + 4);
                if (addr < SMP_POOL_DDR + DATA_OFFSET || !fr)
                    continue;
                u32 lo = addr - SMP_POOL_DDR, n = fr * FRAME_BYTES(e[12]), ns, tbl = slice_table((int)s, &ns);
                if (ns && !(e[14] & 1))
                    n = tbl - lo + 12u * ns;
                u32 hi = (lo + n + 511u) & ~511u;
                if (clashes(cand, cand + bytes, lo & ~511u, hi)) {
                    cand = hi;
                    moved = 1;
                }
            }
            if (le32(DIR + META_PTR) == META_PTR_MAGIC) {
                u32 mo = le32(DIR + META_PTR + 4), mn = (le32(DIR + META_PTR + 8) + 511u) & ~511u;
                if (clashes(cand, cand + bytes, mo, mo + mn)) {
                    cand = mo + mn;
                    moved = 1;
                }
            }
            if (clashes(cand, cand + bytes, TABLE_AREA, SLICE_AREA + SLAREA_BYTES)) {
                cand = SLICE_AREA + SLAREA_BYTES;
                moved = 1;
            }
            if (!moved)
                return cand + bytes <= top ? cand : 0;
        }
    }
    return 0;
}

/* v0.92 (POOL FULL in a new project): with SOFT, when the pool has no room left over from every
 * project's samples, the room another project's library sample holds (pools.c smp_pl_soft): that
 * sample comes back from the library when its project is loaded again (bk_queue). A LOAD TO
 * PROJECT and a sample coming back may; a preview never does */
u32 smp_pl_soft_used __attribute__((section(".data"))) = 0;      /* rooms so found (the gate reads it) */
static u32 pool_room(u32 bytes, int soft)
{
    extern int smp_pl_on, smp_pl_soft;
    u32 off = pool_room_in(bytes);
    if (off || !soft || !smp_pl_on || !smp_pl_reload)
        return off;
    smp_pl_soft = 1;
    off = pool_room_in(bytes);
    smp_pl_soft = 0;
    if (off)
        smp_pl_soft_used++;
    return off;
}

u32 smp_pool_room(u32 bytes, int soft) { return pool_room((bytes + 511u) & ~511u, soft); }   /* (the gate) */

#if WR_STOREPROBE
/* smp_boot, right after load_poll: a probe whose load stopped without sp_end (the link went idle), or its start once the
 * link is free (as lp_poll's) */
static void sp_poll(void)
{
    if (sp_state == SP_RUNNING && (l_kind != K_PROBE || smp_lstate == L_IDLE)) {
        sp_end(0);
        return;
    }
    if (sp_state != SP_ASKED || smp_tables == 1 || smp_pl_busy() || sstate || smp_pv_state
        || (smp_lstate != L_DONE && smp_lstate != L_IDLE) || smp_lib_busy())
        return;
    u32 off = pool_room((sp_bytes + 511u) & ~511u, 0);
    if (!off) {
        sp_state = SP_NOROOM;
        return;
    }
    sp_off = off;
    l_kind = K_PROBE;
    l_off = off;
    l_end = off + sp_bytes;
    l_slot = (u32)SMP_ALL + 1u;
    l_entry = -1;
    sp_read = sp_reads = 0;
    sp_retry0 = smp_retries;
    sp_counts(sp_skc[0]);
    sp_p0 = periods;
    sp_c0 = SP_DTCN0;
    sp_state = SP_RUNNING;
    smp_lstate = L_READ;
}

/* 86 STORE PROBE: op 0 the state; 1 BYTES (u32 at 4) from RAM; 2 BYTES of library entry K (u16 at 8) from the +Drive.
 * The reply (big-endian words): state, source, entry, bytes, pool offset, periods at the start and the end, DTCN0 at the
 * start and the end, read ticks, reads, retries, the guard's counts before (4), after (4), now (4), periods now */
static u32 sp_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    u32 op = n >= 4 ? rq[3] : 0;
    if (op == 1 || op == 2) {
        extern int smp_lib_used(int k);
        u32 b = n >= 8 ? le32(rq + 4) : 0;
        int k = n >= 10 ? (int)(rq[8] | rq[9] << 8) : -1;
        if (sp_state == SP_ASKED || sp_state == SP_RUNNING) {
            *st = 5;
            return r;
        }
        if (!b || b > CHUNK * 4u || (b & 3u) || (op == 2 && (k < 0 || !smp_lib_used(k)))) {
            *st = 1;
            return r;
        }
        sp_src = op;
        sp_k = op == 2 ? k : -1;
        sp_bytes = b;
        sp_off = 0;
        sp_p0 = sp_p1 = sp_c0 = sp_c1 = sp_read = sp_reads = sp_retries = 0;
        sp_state = SP_ASKED;
    } else if (op != 0) {
        *st = 2;
        return r;
    }
    u32 now[4];
    sp_counts(now);
    const u32 w[] = {(u32)sp_state, sp_src, (u32)sp_k, sp_bytes, sp_off, sp_p0, sp_p1, sp_c0, sp_c1, sp_read, sp_reads,
                     sp_retries, sp_skc[0][0], sp_skc[0][1], sp_skc[0][2], sp_skc[0][3], sp_skc[1][0], sp_skc[1][1],
                     sp_skc[1][2], sp_skc[1][3], now[0], now[1], now[2], now[3], periods};
    for (u32 i = 0; i < sizeof w / sizeof w[0]; i++) {
        put32(rp + r, w[i]);
        r += 4;
    }
    return r;
}
#endif

int smp_lib_preview(int k)                       /* -> 0: asked; -1: not now */
{
    extern int smp_lib_used(int k), smp_lib_fmt(int k);
    extern u32 smp_lib_frames(int k);
    if (!smp_lib_used(k) || !smp_lib_fmt(k) || smp_tables == 1 || !dir_ok || smp_pl_busy())
        return -1;                              /* int16 only (the DSP's preview reads int16) */
    u32 b = smp_lib_frames(k) * 2u;
    if (b > PREVIEW_BYTES)
        b = PREVIEW_BYTES;
    b = (b + 511u) & ~511u;
    u32 off = pool_room(b, 0);
    if (!off || off > POOL_BYTES - PREVIEW_BYTES)
        return -1;                              /* (the DSP holds a preview below that: the review) */
    pv_k = k;
    pv_off = off;
    pv_bytes = b;
#if STEREO
    pv_fr = IS_ST(smp_lib_fmt(k)) ? smp_lib_frames(k) : 0;
    pv_src = pv_lp = 0;
#endif
    smp_pv_state = 1;
    return 0;
}

#if STEREO
/* frames [S, E) of slot K, a stereo sample, as their mix; LOOP plays them round -> 0: asked; -1: not now, or not one.
 * PREVIEW_BYTES (10 s) at most. smp_lib_preview_stop stops it */
int smp_st_preview(int k, u32 s, u32 e, int loop)
{
    if (!smp_slot_st(k) || smp_tables == 1 || smp_pl_busy() || e > smp_frames(k) || s >= e)
        return -1;
    u32 b = e - s > PREVIEW_BYTES / 2u ? PREVIEW_BYTES : (2u * (e - s) + 511u) & ~511u;
    u32 off = pool_room(b, 0);
    if (!off || off > POOL_BYTES - PREVIEW_BYTES)
        return -1;
    pv_k = PV_SLOT + k;
    pv_off = off;
    pv_bytes = b;
    pv_fr = e - s;
    pv_src = le32(ENTRY(k)) - SMP_POOL_DDR + 4u * s;
    pv_lp = loop != 0;
    smp_pv_state = 1;
    return 0;
}
#endif

void smp_lib_preview_stop(void)
{
    if (smp_pv_state == 3)
        smp_command(CMD_PREVIEW, PREVIEW_AT, 0, 0, 0);
    if (l_kind == K_PREVIEW && lpv_k >= 0 && smp_lstate != L_IDLE && smp_lstate != L_DONE) {
        l_end = l_off;                          /* the chunk in flight is the last (playing or not: */
        lpv_k = -1;                             /* a stopped preview no longer holds the link) */
    }
    smp_pv_state = 0;
    pv_k = -1;
}

static void pv_poll(void)
{
    if (smp_pv_state == 2 && pv_k < 0)
        smp_pv_state = 0;                           /* the +Drive refused it */
    if (smp_pv_state == 2 && (l_kind != K_PREVIEW || smp_lstate == L_DONE || smp_lstate == L_IDLE
                          || l_off - pv_off >= (pv_bytes < PV_START ? pv_bytes : PV_START))) {
        /* up085: upstream v0.85's rate word (its stepped preview) not taken: the DSP side does not fit the
         * uploader's 1 MiB (docs/history/upstream-history.md, v0.85). Word for word, as before */
#if STEREO
        if (pv_fr)                              /* a stereo one: its own length, and round if asked */
            smp_command(CMD_PREVIEW, PREVIEW_AT, pv_off, pv_fr < pv_bytes / 2u ? pv_fr : pv_bytes / 2u, pv_lp);
        else
#endif
        smp_command(CMD_PREVIEW, PREVIEW_AT, pv_off, (pv_bytes / 2u), 0);
        smp_pv_state = 3;
    }
}

/* v0.92: the next slot to come back -> 1 one started (or let go), 0 none queued. Its library
 * entry by its LIBID (the library sum mixed with the address it had) and its frames and format;
 * its room by pool_room's second look too. Not found, no room, or the slot changed since it was
 * queued: let go (counted), and the next smp_pl_bad_fix empties it as before */
static int lp_back __attribute__((section(".data"))) = 0;       /* 1: lp_k comes back into lp_slot */
static u32 lp_back_gen __attribute__((section(".data"))) = 0;
/* slot K still names library entry LI as it did (its address and LIBID the pair, its frames and
 * format the entry's) and is still held silent: else it changed since */
static int bk_same(u32 k, int li)
{
    const u8 *e = ENTRY(k);
    return bad(k) && smp_lib_used(li) && le32(e + 4) == smp_lib_frames(li) && e[12] == (u8)smp_lib_fmt(li)
           && lib_id(smp_lib_sum(li), le32(e)) == le32(LIBID(k));
}

static int bk_next(void)
{
    extern int smp_lib_cap(void), smp_lib_state, smp_lib_count(void);
    if (smp_lib_state != 2)
        return 0;                                    /* the library not read yet (a power-on): wait */
    for (u32 k = 0; k < (u32)SMP_ALL; k++) {
        if (!bk_m[k >> 5])
            k |= 31u;                                /* (none in this word) */
        if (!bk_on(k))
            continue;
        const u8 *e = ENTRY(k);                      /* (queued until it is back or let go: smp_pl_bad_fix
                                                      * leaves a queued slot as it is, the copy in flight too) */
        u32 fr = le32(e + 4), fmt = e[12];
        int li = -1, cap = smp_lib_cap();
        for (int j = 0; j < cap && li < 0; j++)
            if (bk_same(k, j))
                li = j;
        if (li < 0) {
            bk_m[k >> 5] &= ~(1u << (k & 31));
            smp_bk_lost++;                           /* not in the library, or changed since */
            smp_bk_why = 1u << 24 | (bad(k) ? 2u : 0u) | (smp_lib_count() ? 1u : 0u);
            return 1;
        }
        u32 bytes = (fr * FRAME_BYTES(fmt) + 511u) & ~511u;
        u32 off = pool_room(bytes, 1);
        if (!off) {
            bk_m[k >> 5] &= ~(1u << (k & 31));
            smp_bk_lost++;                           /* the pool full even so */
            smp_bk_why = 2u << 24;
            return 1;
        }
        lp_k = li;
        lp_slot = (int)k;
        lp_off = off;
        lp_bytes = bytes;
        lp_at = 0;
        lp_back = 1;
        lp_back_gen = bk_gen;
        return 1;
    }
    return 0;
}

int smp_bk_busy(void) { return smp_bk_pending(); }   /* (the pop-up, the gate: the one in flight counted) */

#define LP_BUDGET 30u                           /* periods: 20 ms */
#define LP_MOST 4u
static void lp_poll(void)
{
    pv_poll();
    if (smp_pl_busy())                                   /* v0.38: a switch */
        return;
    if (sstate || (smp_lstate != L_DONE && smp_lstate != L_IDLE) || smp_lib_busy())
        return;
    if (smp_pv_state == 1) {                             /* v0.33: +DRIVE's preview */
        if (smp_tables == 1 || pv_k < 0) {
            smp_pv_state = 0;
            return;
        }
        l_kind = K_PREVIEW;
        lpv_k = pv_k;
        lpv_off = pv_off;
#if STEREO
        lpv_src = pv_src;
        lpv_fr = pv_fr;
#endif
        l_off = pv_off;
        l_end = pv_off + pv_bytes;
        l_slot = (u32)SMP_ALL + 1u;
        l_entry = -1;
        smp_pv_state = 2;
        smp_lstate = L_READ;
        return;
    }
    if (one_due >= 0) {                              /* the copied slot to the DSP */
        if (slot_range((u32)one_due)) {
            l_slot = (u32)SMP_ALL + 1u;
            smp_lstate = L_READ;
        }
        one_due = -1;
        return;
    }
    if (lp_k < 0) {
        if (dir_ok && bk_next())                     /* v0.92: this project's samples first */
            return;
        if (lp_head == lp_tail)
            return;
        int k = lp_q[lp_tail++ % LPQ];
        if (!smp_lib_used(k) || smp_lib_slot_of(k) >= 0)
            return;                                  /* gone, or already in the pool */
        if (!dir_ok) {                               /* no pool yet: an empty directory */
            for (u32 b = 0; b < DIR_BYTES; b++)
                DIR[b] = 0;
            put_le32(DIR, POOL_MAGIC);
            dir_ok = 1;
            smp_hi = DIR_BYTES;
        }
        /* v0.65: the first empty slot of the list's bank, then of the banks after it (and A's
         * before it), bank A's below the recorder's, B..D's 0..126 */
        int s = -1;
        for (int i = 0; i < BANK_N && s < 0; i++) {
            int b = (smp_lp_bank + i) % BANK_N;
            if (!smp_bank_live(b))
                continue;
            for (int j = 0; j < (b ? 127 : REC_FIRST) && s < 0; j++)
                if (smp_slot_empty(G_OF(b, j)))
                    s = G_OF(b, j);
        }
        u32 bytes = (smp_lib_frames(k) * FRAME_BYTES(smp_lib_fmt(k)) + 511u) & ~511u;
        u32 off = s >= 0 ? pool_room(bytes, 1) : 0;    /* (v0.92: other projects' library samples give room) */
        if (!off) {
            smp_lp_full = 1;
            return;
        }
        lp_k = k;
        lp_slot = s;
        lp_off = off;
        lp_bytes = bytes;
        lp_at = 0;
        return;
    }
    /* (2.1.1, load speed) chunks while this pass has spent less than LP_BUDGET periods on them, LP_MOST at most: on the
     * DN2 a chunk's read and write take ~16 ms, so mostly two a pass (one until 2.1.1) */
    for (u32 t0 = periods, c = 0;; c++) {
        u32 n = lp_bytes - lp_at;
        if (n > CHUNK)
            n = CHUNK;
        u8 *buf = smp_lib_stage();
        if (smp_lib_read(lp_k, lp_at, n, buf) != 0 || image_write(lp_off + lp_at, n, buf) != 0) {
            lp_k = -1;                               /* the +Drive refused: this one stops */
            if (lp_back) {
                bk_m[(u32)lp_slot >> 5] &= ~(1u << (lp_slot & 31));
                smp_bk_lost++;                       /* (v0.92: one coming back stays silent) */
                smp_bk_why = 3u << 24;
            }
            lp_back = 0;
            return;
        }
        lp_at += n;
        if (lp_at >= lp_bytes)
            break;
        if (c + 1u >= LP_MOST || periods - t0 >= LP_BUDGET)
            return;
    }
    if (lp_back) {                                   /* v0.92: back: its entry as it was, at its new place */
        lp_back = 0;
        if (lp_back_gen == bk_gen)                   /* (a newer load cleared the queue: its own now) */
            bk_m[(u32)lp_slot >> 5] &= ~(1u << (lp_slot & 31));
        if (lp_back_gen == bk_gen && bk_same((u32)lp_slot, lp_k)) {
            u8 *eb = ENTRY(lp_slot);
            put_le32(eb, SMP_POOL_DDR + lp_off);
            put_le32(LIBID(lp_slot), lib_id(smp_lib_sum(lp_k), SMP_POOL_DDR + lp_off));
            pl_bad[(u32)lp_slot >> 5] &= ~(1u << (lp_slot & 31));    /* given to the DSP from now */
            if (smp_hi < lp_off + lp_bytes)
                smp_hi = lp_off + lp_bytes;
            overview_clear(lp_slot);
            dir_due |= DUE(lp_slot);
            one_due = lp_slot;
            smp_bk_back++;
        } else {
            smp_bk_lost++;                           /* another load since, or the slot changed */
            smp_bk_why = 4u << 24 | (lp_back_gen == bk_gen ? 1u : 0u) | (bad((u32)lp_slot) ? 2u : 0u);
        }
        lp_k = -1;
        return;
    }
    u8 *e = ENTRY(lp_slot);                          /* done: the entry, the name */
    put_le32(e, SMP_POOL_DDR + lp_off);
    put_le32(e + 4, smp_lib_frames(lp_k));
    put_le32(e + 8, smp_lib_rate(lp_k));
    put_le32(e + 12, (u32)smp_lib_fmt(lp_k));
    put_le32(LIBID(lp_slot), lib_id(smp_lib_sum(lp_k), SMP_POOL_DDR + lp_off));   /* v0.39: which sample */
    char st[8];
    stem7(smp_lib_name(lp_k), st);
    smp_rename(lp_slot, st);
    u8 *pg = page_of(G_BANK(lp_slot));               /* its page's count covers it */
    if (le32(pg + 4) < G_SLOT(lp_slot) + 1u)
        put_le32(pg + 4, G_SLOT(lp_slot) + 1u);
    if (G_BANK(lp_slot)) {                           /* v0.65: a bank's meta, in its page */
        u8 *m = (u8 *)meta_slot(lp_slot);
        const char *ln = smp_lib_name(lp_k);
        m[0] = 0xFF;
        u32 j = 0;
        for (; j < META_NAME_BYTES - 1 && ln[j]; j++)
            m[4 + j] = (u8)ln[j];
        for (; j < META_NAME_BYTES; j++)
            m[4 + j] = 0;
        meta_due |= DUE(lp_slot);
    } else if (meta_ok) {                            /* its long name; in no folder */
        u8 *m = (u8 *)meta_slot(lp_slot);
        const char *ln = smp_lib_name(lp_k);
        m[0] = 0xFF;
        u32 j = 0;
        for (; j < META_NAME_BYTES - 1 && ln[j]; j++)
            m[4 + j] = (u8)ln[j];
        for (; j < META_NAME_BYTES; j++)
            m[4 + j] = 0;
        u32 mo = le32(DIR + META_PTR + 4), mn = (le32(DIR + META_PTR + 8) + 511u) & ~511u;
        image_write(mo, mn, META);
    }
    if (smp_hi < lp_off + lp_bytes)
        smp_hi = lp_off + lp_bytes;
    overview_clear(lp_slot);
    dir_due |= DUE(lp_slot);                         /* saved when idle (edits_poll) */
    one_due = lp_slot;
    smp_lp_done++;
    lp_k = -1;
}

/* -- v0.46: a recording into +DRIVE > RECORDED, as the DT2 keeps every sampled take -----------
 * Queued when a recording is named (rec.c: the FILE NAME's YES or NO, as it goes on to ASSIGN).
 * The recording's own save is untouched: it is in the pool first, as it always was, so nothing
 * here can lose it. Then, one chunk a pass while the loader, the saver, a switch, a send and
 * LOAD TO PROJECT are all idle and the directory is saved: its frames are read back from the
 * pool and written into free library sectors by lib.c's send path, and the library entry goes
 * in last (one sector), in RECORDED, under the recording's name. Only then is the slot marked
 * as that library sample (LIBID, as LOAD TO PROJECT marks it), so the +DRIVE browser shows it
 * loaded. A power cut anywhere leaves the library without it or with all of it, and the pool as
 * it was. The library full, or no +Drive library: the recording stays in the pool only (the
 * owner's fallback), and the recorder's line says so. The slot changed meanwhile (dropped,
 * trimmed, another recording): the copy stops, and nothing names what it wrote */
extern int smp_lib_put_begin(u32 frames, int fmt, u32 rate, const char *name);
extern int smp_lib_put(const u8 *p, u32 m);
extern int smp_lib_put_end(void);
extern void smp_lib_put_abort(void);
#define RSQ 8
#define LIB_NAME_MAX 35                             /* lib.c's LIB_NAME - 1 */
static signed char rs_q[RSQ] __attribute__((section(".data")));
static char rs_nm[RSQ][LIB_NAME_MAX + 1] __attribute__((section(".data")));   /* the name it goes in under */
static u32 rs_head __attribute__((section(".data"))) = 0, rs_tail __attribute__((section(".data"))) = 0;
static int rs_slot __attribute__((section(".data"))) = -1;    /* the recording being copied */
static u32 rs_addr __attribute__((section(".data"))) = 0, rs_frames __attribute__((section(".data"))) = 0;
static u32 rs_bytes __attribute__((section(".data"))) = 0, rs_at __attribute__((section(".data"))) = 0;
u32 smp_rs_done __attribute__((section(".data"))) = 0;        /* recordings put into RECORDED (the gate reads it) */
int smp_rs_last __attribute__((section(".data"))) = 0;        /* 1 on the +Drive, 2 the library full, 3 not now (no library) */

void smp_rec_store_named(int k, const char *name)   /* rec.c: recording K is named NAME */
{
    if (k < 0 || k >= REC_FIRST || rs_head - rs_tail >= RSQ)
        return;
    char *d = rs_nm[rs_head % RSQ];
    u32 j = 0;
    for (; j < LIB_NAME_MAX && name && name[j]; j++)
        d[j] = name[j];
    d[j] = 0;
    rs_q[rs_head++ % RSQ] = (signed char)k;
}

static void rs_poll(void)
{
    if (smp_pl_busy() || sstate || dir_due || lp_k >= 0 || lp_head != lp_tail
        || (smp_lstate != L_DONE && smp_lstate != L_IDLE) || smp_pv_state == 1 || smp_pv_state == 2 || smp_er_lock)
        return;
    if (rs_slot < 0) {
        if (rs_head == rs_tail)
            return;
        extern int smp_lib_busy(void);
        if (smp_lib_busy())
            return;                                  /* a send from the computer: after it */
        int k = rs_q[rs_tail % RSQ];
        if (!dir_ok || !store_ok() || smp_slot_empty(k) || le32(LIBID(k)) != 0) {
            rs_tail++;                               /* gone, or already a library sample's */
            return;
        }
        const u8 *e = ENTRY(k);
        u32 addr = le32(e), frames = le32(e + 4), fmt = le32(e + 12) & ~TAKE_HEAD_BIT;   /* v0.64.1: as stored */
        u32 bytes = frames * FRAME_BYTES(fmt);
        if (addr < SMP_POOL_DDR || addr - SMP_POOL_DDR + bytes > POOL_BYTES || !frames || fmt > 1u) {
            rs_tail++;
            return;
        }
        const char *name = rs_nm[rs_tail % RSQ];        /* as named on the naming screen */
        int r = smp_lib_put_begin(frames, (int)fmt, le32(e + 8), name[0] ? name : smp_name(k));
        if (r == 4)
            return;                                  /* the computer started a send: later */
        rs_tail++;
        if (r) {
            smp_rs_last = r == 2 ? 2 : 3;
            return;
        }
        rs_slot = k;
        rs_addr = addr;
        rs_frames = frames;
        rs_bytes = bytes;
        rs_at = 0;
        return;
    }
    const u8 *e = ENTRY(rs_slot);
    if (smp_slot_empty(rs_slot) || le32(e) != rs_addr || le32(e + 4) != rs_frames) {
        smp_lib_put_abort();                         /* the slot changed: stop */
        rs_slot = -1;
        return;
    }
    u32 n = rs_bytes - rs_at;
    if (n > 0xF000u)
        n = 0xF000u;
    u32 src = rs_addr - SMP_POOL_DDR + rs_at;        /* (a trimmed take starts on any even frame) */
    u32 lo = src & ~511u, hi = (src + n + 511u) & ~511u;
    if (hi > POOL_BYTES || image_read(lo, hi - lo, STAGE(0)) != 0 || smp_lib_put(STAGE(0) + (src - lo), n) != 0) {
        smp_lib_put_abort();
        rs_slot = -1;
        smp_rs_last = 3;
        return;
    }
    rs_at += n;
    if (rs_at < rs_bytes)
        return;
    extern u32 smp_lib_sum(int k);
    int lk = smp_lib_put_end();
    if (lk >= 0) {
        put_le32(LIBID(rs_slot), lib_id(smp_lib_sum(lk), rs_addr));   /* the slot: that sample */
        dir_due |= 1;
        smp_rs_done++;
        smp_rs_last = 1;
    } else {
        smp_rs_last = 3;
    }
    rs_slot = -1;
}

/* the RAM check's timing, in audio periods (1,500 a second) */
#define RAM_RESEND 150u          /* 0.1 s with the probe not taken: send it again (a new sequence) */
#define RAM_WAIT 6000u           /* four seconds from the first probe sent, and no verdict: no answer */
#define RAM_GIVE_UP 22500u       /* 15 s from the boot and the DSP's status never checked out: no answer */

static int ram_seq_sent(u16 s)  /* one of the probes sent lately? */
{
    u32 n = ram_sent_n < RAM_SEQS ? ram_sent_n : RAM_SEQS;
    for (u32 k = 0; k < n; k++)
        if ((u16)ram_seqs[k] == s)
            return 1;
    return 0;
}

static void ram_send(void)
{
    if (!ram_sent_n)
        ram_first = periods;
    ram_seqs[ram_sent_n % RAM_SEQS] = smp_command(CMD_PROBE, 0, 0, 0, 0);
    ram_sent_n++;
    ram_last = periods;
}

/* the RAM check's next step: -> its verdict once there is one (1 passed, 2 failed, 3 no answer), else 0.
 * The DSP's status checks out only once our DSP program runs (it writes it every block); h[1] is the last
 * command it took, h[4] the check's state (0 never run, 3 running, 1 passed, 2 failed) */
static int ram_check_poll(void)
{
    u16 h[16];
    int alive = smp_status(h);
    int taken = alive && ram_sent_n && ram_seq_sent(h[1]);
    if (taken && (h[4] == 1 || h[4] == 2))
        return h[4];
    if (alive && !taken && h[4] != 3 && (!ram_sent_n || periods - ram_last >= RAM_RESEND))
        ram_send();
    if (ram_sent_n && periods - ram_first > RAM_WAIT)
        return 3;
    if (!ram_sent_n && periods - ram_boot > RAM_GIVE_UP)
        return 3;
    return 0;
}

/* from the UI loop (page.c's wr_poll), every pass */
void smp_boot(void)
{
    if (!smp_booted && BLK_READY) {
        /* v0.22: first the DSP's RAM check (about 0.7 s once the DSP runs); then the image loads,
         * past RAM_PROVEN only if the check passed */
        smp_booted = 1;
        span_n = 0;                                     /* v0.38: the DSP holds nothing yet */
        for (int k = 0; k < SMP_ALL; k++)              /* (v0.65: every bank's) */
            put_le32(SSUM(k), 0);
        smp_ram = 0;                                    /* this power-on's verdict, not an older one */
        ram_top = RAM_PROVEN;
        ram_sent_n = 0;
        ram_boot = periods;
    }
    if (smp_booted == 1) {
        smp_ram = ram_check_poll();
        if (!smp_ram)
            return;
        smp_ram_at = periods;
        ram_top = smp_ram == 1 ? POOL_BYTES : RAM_PROVEN;
        smp_booted = 2;
        extern void smp_lib_boot(void);
        smp_lib_boot();                                 /* v0.31: the library's index (lib.c) */
        extern int smp_pl_boot(void);
        if (!smp_pl_boot())                             /* v0.38: the project's own pool (pools.c) */
            smp_load();
    }
    extern void smp_pl_poll(void);
    smp_pl_poll();                                      /* v0.38: a LOAD, a NEW, a slot changed */
    {                                                   /* v0.41: a buffer take writes the recordings' area */
        extern volatile u32 rt_gen;
        static u32 rt_span_seen __attribute__((section(".data"))) = 0;
        if (rt_gen != rt_span_seen) {
            rt_span_seen = rt_gen;
            span_drop(REC_OFFSET, REC_END);
        }
    }
    extern void ins_store_poll(void);
    ins_store_poll();                                   /* 2026-11-10: the inserts' record per project */
    load_poll();
#if WR_STOREPROBE
    sp_poll();                                          /* 2.0's store probe (a test build) */
#endif
    save_poll();
    edits_poll();
    lp_poll();                                          /* v0.31: LOAD TO PROJECT */
    rs_poll();                                          /* v0.46: a recording into +DRIVE > RECORDED */
    analyse_poll();
    if (an_state != 1 && (smp_lstate == L_IDLE || smp_lstate == L_DONE))
        smp_pk_poll();                                  /* 2.1: the stored analysis' directory and sweep (peaks.c), */
                                                        /* only while no load and no analysis reads the +Drive */
    extern void smp_id_poll(void);
    smp_id_poll();                                      /* 2026-12-10: the identities, the sidecar, USED IN (ident.c) */
}

/* -- 2026-12-10: what ident.c (the sample identity, the sidecar) needs of the pool here --------------------------- */

/* global slot K's directory entry: its frames' address, frames, format (as stored) and library id (0: none; bank A's
 * recorder slots keep none) -> 0, or -1 for an empty slot or one no page holds */
/* (2026-12-17, load-2.0 cut 1) the identity engine asks this of all SMP_ALL slots at every UI pass: g_ok once (it was
 * twice, through smp_slot_empty) and the entry's words read in place (le32 is one copy, called), the same answers */
static inline __attribute__((always_inline)) u32 le32_in(const u8 *p)
{
    return p[0] | p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
}
int smp_id_slot(int k, u32 *addr, u32 *frames, u32 *fmt, u32 *libid)
{
    if (!dir_ok || (u32)k >= (u32)SMP_ALL)      /* (smp_slot_empty's tests and g_ok's, here in line) */
        return -1;
    u32 b = G_BANK(k), s = G_SLOT(k);
    const u8 *pg = DIR;                         /* (page_of(b), ENTRY's and LIBID's page) */
    if (b) {                                    /* (g_ok: smp_bank_live, in line but for the extents' question) */
        extern int smp_pl_banks_clash(void);
        pg = BPAGE(b);
        if (s >= 127u || smp_bank_blocked || le32_in(pg) != BANK_MAGIC || smp_pl_banks_clash())
            return -1;
    }
    const u8 *e = pg + 8u + 16u * s;
    u32 a = le32_in(e), fr = le32_in(e + 4);
    if (a < SMP_POOL_DDR + DATA_OFFSET || fr == 0)
        return -1;
    *addr = a;
    *frames = fr;
    *fmt = le32_in(e + 12) & ~TAKE_HEAD_BIT;
    *libid = k < POOL_SLOTS && k >= REC_FIRST ? 0u : le32_in(pg + LIBID_OFFSET + 4u * s);
    return 0;
}

/* nothing else of ours reads or writes the pool's image, nor is a recording or a buffer take running (rs_poll's
 * test, and the recorder's) */
int smp_id_quiet(void)
{
    extern int rec_running(void);
    return !(smp_pl_busy() || sstate || dir_due || lp_k >= 0 || lp_head != lp_tail || rs_slot >= 0 || an_state == 1
             || (smp_lstate != L_DONE && smp_lstate != L_IDLE) || smp_pv_state == 1 || smp_pv_state == 2
             || smp_er_lock || rec_running());
}

/* BYTES (at most 4 KB) of the frames at pool address ADDR from byte OFF, read from the pool's image into BUF (4,608 B,
 * 16-aligned: whole sectors) -> where they start in BUF, 0 when not */
const u8 *smp_id_frames(u32 addr, u32 off, u32 bytes, u8 *buf)
{
    if (bytes > 4096u || addr < SMP_POOL_DDR)
        return 0;
    u32 src = addr - SMP_POOL_DDR + off, lo = src & ~511u, hi = (src + bytes + 511u) & ~511u;
    if (hi > POOL_BYTES || hi - lo > 4608u || image_read(lo, hi - lo, buf) != 0)
        return 0;
    return buf + (src - lo);
}

/* -- v0.38: what pools.c (per-project pools) needs of the pool here ---------------------------- */

u8 *smp_pl_dirp(void) { return DIR; }
u8 *smp_pl_metap(void) { return META; }
u8 *smp_pl_areap(void) { return SLAREA; }
int smp_pl_image_read(u32 off, u32 bytes, void *buf) { return image_read(off, bytes, buf); }
int smp_pl_image_write(u32 off, u32 bytes, const void *buf) { return image_write(off, bytes, buf); }

/* v0.65: banks B..D's pages for pools.c: B's RAM (dir + meta + slice area), an empty one, and the
 * whole of each written into the image (before the header that checks them: smp_pl_dir_commit) */
u8 *smp_pl_bankp(int b) { return b >= 1 && b < BANK_N ? BPAGE(b) : 0; }
void smp_pl_bank_blank(int b) { if (b >= 1 && b < BANK_N) bank_blank((u32)b); }
int smp_pl_banks_write(void)
{
    if (smp_bank_blocked)
        return 0;
    for (u32 b = 1; b < BANK_N; b++) {
        if (!le32(BPAGE(b) + 4))
            continue;                           /* nothing in it: the header says so (word 0) */
        u32 s = checksum(BPAGE(b), PAGE_USED);
        if (s == bimg_sum[b])
            continue;                           /* the image holds it already */
        for (u32 o = 0; o < PAGE_USED; o += CHUNK) {
            u32 n = PAGE_USED - o < CHUNK ? PAGE_USED - o : CHUNK;
            if (image_write(BPAGE_OFF(b) + o, n, BPAGE(b) + o) != 0) {
                bimg_sum[b] = 0;
                return -1;
            }
        }
        bimg_sum[b] = s;
    }
    return 0;
}

void smp_pl_read_image(void)                    /* the image's directory and meta block, as they are */
{
    smp_hi = header_read();
    dir_ok = smp_hi != 0;
    meta_read();
}

int smp_pl_dir_commit(u32 bytes)                /* DIR as the image's directory page, and its header */
{
    if (image_write(0, DIR_BYTES, DIR) != 0 || header_write(bytes) != 0)
        return -1;
    smp_hi = bytes;
    return 0;
}

/* a switch begins: the recorder stopped (its take kept in the old pool), LOAD TO PROJECT's
 * queue and the preview dropped, the loader's work dropped, and the DSP's directory sent
 * with every entry empty (checked) */
void smp_pl_quiesce(void)
{
    extern void rec_halt(void);
    rec_halt();
    smp_lib_preview_stop();
    lp_head = lp_tail;
    lp_k = -1;
    one_due = -1;
    if (an_state == 1)
        an_state = 0;
    push_slot = -1;
    for (int k = 0; k < SMP_ALL / 32; k++)
        push_more[k] = 0;
    area_push = -1;
    if (smp_tables == 1)                        /* power-on's tables: no sample is in yet */
        return;
    job_data = 0;
    smp_lstate = L_IDLE;
    if (!dir_ok)
        return;
    l_slot = (u32)SMP_ALL + 1u;                 /* the pages blank, then nothing else */
    l_entry = -1;
    area_m = 0;
    head_m = 0;
    l_full_m = 0;
    l_blank_m = live_pages();                   /* (v0.65: banks B..D's too) */
    fast_on = 1;
    smp_lstate = next_range() ? L_READ : L_DONE;
}

/* nothing of the old pool is still moving -> 1. FORCE (six seconds): a recording's save
 * that cannot finish (the link back down) is cut */
int smp_pl_idle(int force)
{
    extern int rec_busy(void);
    int quiet = smp_tables != 1 && (smp_lstate == L_DONE || smp_lstate == L_IDLE) && !sstate
                && !dir_due && area_slot_due < 0 && lp_k < 0;
    if (quiet && (force || !rec_busy()))
        return 1;
    if (!force)
        return 0;
    if (sstate) {
        rx_dest = 0;
        sstate = 0;
        smp_saved = -1;
    }
    if (smp_tables != 1 && smp_lstate != L_DONE && smp_lstate != L_IDLE) {
        job_data = 0;
        smp_lstate = L_IDLE;
    }
    return 0;                                   /* edits_poll writes what is due, then it is */
}

int smp_pl_list_ok(void)                        /* the pool's state whole on the +Drive and in RAM */
{
    return !dir_due && area_slot_due < 0 && !sstate;
}

int smp_pl_bad_any(void)
{
    u32 a = 0;
    for (int k = 0; k < SMP_ALL / 32; k++)
        a |= pl_bad[k] & ~bk_m[k];   /* (v0.92: not those coming back) */
    return a != 0;
}

/* the slots whose frames did not match their list: emptied (their names kept), and
 * the directory written so the list says so */
void smp_pl_bad_fix(void)
{
    for (u32 k = 0; k < (u32)SMP_ALL; k++) {
        if (!bad(k) || bk_on(k))                /* (v0.92: one coming back keeps its entry, silent) */
            continue;
        u8 *en = ENTRY(k);
        for (int j = 0; j < 16; j++)
            en[j] = 0;
        overview_clear((int)k);
        dir_due |= DUE(k);
    }
    for (u32 k = 0; k < SMP_ALL / 32; k++)
        pl_bad[k] &= bk_m[k];      /* (v0.92: those coming back stay bad until back) */
    dir_due |= 1;
}

/* -- USB ------------------------------------------------------------------------------------ */

static u32 up_bytes __attribute__((section(".data"))) = 0;       /* BEGIN's size; 0: none */
static u32 up_block __attribute__((section(".data"))) = 0xFFFFFFFFu;   /* STAGE(2)'s offset */
static u32 up_fill __attribute__((section(".data"))) = 0;

static int up_flush(void)
{
    if (up_block == 0xFFFFFFFFu)
        return 0;
    u32 n = up_fill;
    if (n == 0)
        return 0;
    n = (n + 511u) & ~511u;
    if (up_block == 0) {                        /* the directory page: yours, and the */
        u8 *nd = STAGE(2);                      /* recordings kept (v0.22: in any slot) */
        u32 count = le32(nd + 4);
        for (u32 k = 0; k < POOL_SLOTS - 1 && rec_keep; k++) {
            if (!is_recording(k))
                continue;
            u32 j = k;                          /* its own slot, if the new image leaves it */
            if (le32(nd + 8 + 16 * j + 4) != 0) {           /* empty; else the first empty */
                for (j = 0; j < POOL_SLOTS - 1 && le32(nd + 8 + 16 * j + 4) != 0; j++)
                    ;
                if (j >= POOL_SLOTS - 1)
                    continue;                   /* no room: it is not kept */
            }
            for (u32 b = 0; b < 16; b++)
                nd[8 + 16 * j + b] = ENTRY(k)[b];
            for (u32 b = 0; b < NAME_BYTES; b++)
                nd[NAMES_OFFSET + NAME_BYTES * j + b] = NAME(k)[b];
            if (count < j + 1)
                count = j + 1;
        }
        put_le32(nd + 4, count);
        for (u32 k = 0; k < DIR_BYTES; k++)
            DIR[k] = nd[k];
        rec_keep = 0;
    }
    int r = image_write(up_block, n, STAGE(2));
    up_block = 0xFFFFFFFFu;
    up_fill = 0;
    return r;
}

static u32 unpack7(const u8 *src, u32 n, u8 *dst, u32 room)
{
    u32 out = 0;
    while (n) {
        u8 top = *src++;
        n--;
        for (int k = 0; k < 7 && n; k++) {
            u8 b = *src++ & 0x7F;
            n--;
            if (top & (0x40 >> k))
                b |= 0x80;
            if (out < room)
                dst[out++] = b;
        }
    }
    return out;
}

static u32 pack7(const u8 *src, u32 n, u8 *dst)
{
    u32 out = 0;
    while (n) {
        u8 *head = dst + out++;
        u8 top = 0;
        for (int k = 0; k < 7 && n; k++, n--) {
            u8 b = *src++;
            if (b & 0x80)
                top |= 0x40 >> k;
            dst[out++] = b & 0x7F;
        }
        *head = top;
    }
    return out;
}

void put32(u8 *p, u32 v)
{
    p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v;
}

u32 get32(const u8 *p)
{
    return (u32)p[0] << 24 | (u32)p[1] << 16 | (u32)p[2] << 8 | p[3];
}

static const u8 sx_hdr[6] = {0xF0, 0x00, 0x20, 0x3C, 0x7D, 0x01};

/* from the SysEx router (hooks.S, smp_rx_hook): MSG F0..F7, LEN bytes, from SOURCE.
 * Anything not ours, or not from USB, is left to the router as it was. */
/* no jump table: gcc makes one of the command chain, and its 16 bit offsets sit in .text, where the ColdFire
 * check (cbuild's scale 8 test over the disassembly) reads an offset pair as a scaled index instruction */
/* 2026-11-11 (the User: the load labels while flashing are "not relevant and scary"): FRAMES | 1 when the last
 * large Elektron SysEx that is not ours arrived (an OS upgrade from Transfer is a stream of them, the RPC's
 * OsUpgradeWrite; a sample or project transfer too); meter.c shows no load label within 2 s of one */
volatile u32 smp_bulk_at __attribute__((section(".data"))) = 0;
#define BULK_BYTES 128u

int smp_link_sending(void) { return up_bytes != 0; }   /* link 8: a whole-image send between BEGIN and END */

int smp_bulk_recent(void)
{
    return smp_bulk_at && (int)(FRAMES - smp_bulk_at) < 3000;
}

__attribute__((optimize("no-jump-tables")))
void smp_rx(const u8 *msg, u32 len, u32 source)
{
    extern void ubx_rx(const u8 *msg, u32 len, u32 source);
    ubx_rx(msg, len, source);                   /* 2026-11-26: the USB black box (csrc/livectl/usbbox.c), every SysEx */
    if (len >= BULK_BYTES && msg[1] == 0x00 && msg[2] == 0x20 && msg[3] == 0x3C && msg[4] != 0x7D)
        smp_bulk_at = FRAMES | 1u;
    if (source != 2 && source != 4)
        return;
    {   /* 2026-11-28 the transfer pause (pause.c): a transfer message with the "pause engine" bit, ours (7D 01) or
         * Multitone's (7D 03), before either is routed */
        extern int xfer_wants_pause(const u8 *msg, u32 len);
        extern void ps_stamp(void);
        if (xfer_wants_pause(msg, len))
            ps_stamp();
    }
    if (len > 6 && msg[4] == 0x7D && msg[5] == 0x03) {   /* 2026-11-25 (ours): Multitone's guest receiver */
        extern int mt_rx(const u8 *msg, u32 len, u32 source);   /* (csrc/multitone/guestrx.c) */
        mt_rx(msg, len, source);
        return;
    }
    if (len < 10 || len > 7 + (RQ_MAX * 8) / 7)
        return;
    for (int k = 0; k < 6; k++)
        if (msg[k] != sx_hdr[k])
            return;
    if (msg[len - 1] != 0xF7)
        return;
    u32 n = unpack7(msg + 6, len - 7, rq, RQ_MAX);
    if (n < 3)
        return;
    u8 cmd = rq[2];
    u32 r = 4;
    rp[0] = rq[0];
    rp[1] = rq[1];
    rp[2] = cmd | 0x80;
    rp[3] = 0;
    if (cmd == 1) {                             /* HELLO */
        rp[r++] = 0; rp[r++] = PROTO;
        put32(rp + r, REC_OFFSET); r += 4;      /* the image's room for yours below the hole */
        put32(rp + r, SMP_POOL_DDR); r += 4;
        put32(rp + r, REC_END); r += 4;         /* v0.22 (link 4): yours again from here */
        put32(rp + r, POOL_BYTES); r += 4;      /*   to here */
        put32(rp + r, (u32)smp_ram); r += 4;    /*   the RAM check: 1 passed (all loads), 2 failed, 3 no answer */
    } else if (cmd == 2) {                      /* WRITE, in order, after BEGIN */
        u32 at = n >= 7 ? get32(rq + 3) : 0, k = n >= 7 ? n - 7 : 0;
        if (!up_bytes || n < 7 || at > up_bytes || k > up_bytes - at || at + k > POOL_BYTES
            || (at < REC_END && at + k > REC_OFFSET)) {        /* v0.22: never the recordings' */
            rp[3] = 1;
        } else {
            for (u32 j = 0; j < k; j++) {
                u32 a = at + j, b = a & ~(CHUNK - 1u);
                if (b != up_block) {
                    if (up_flush() != 0) {
                        rp[3] = 3;
                        break;
                    }
                    up_block = b;
                    for (u32 z = 0; z < CHUNK; z++)
                        STAGE(2)[z] = 0;
                }
                STAGE(2)[a - b] = rq[7 + j];
                if (a - b + 1 > up_fill)
                    up_fill = a - b + 1;
            }
            put32(rp + r, at + k); r += 4;
        }
    } else if (cmd == 3) {                      /* STATUS */
        put32(rp + r, smp_hi); r += 4;
        put32(rp + r, (u32)smp_lstate); r += 4;
        put32(rp + r, smp_walk); r += 4;
        put32(rp + r, smp_retries); r += 4;
        put32(rp + r, (u32)fast_on); r += 4;
        put32(rp + r, FRAMES); r += 4;
        put32(rp + r, (u32)smp_ram); r += 4;    /* v0.22 */
    } else if (cmd == 4 || cmd == 5) {          /* CLEAR, SAVE: nothing to do */
        put32(rp + r, smp_hi); r += 4;
    } else if (cmd == 6) {                      /* LOAD */
        if (smp_pl_busy())                      /* v0.38: not during a project switch */
            rp[3] = 1;
        else
            smp_load();
        if (!smp_hi)
            rp[3] = 1;
        put32(rp + r, smp_hi); r += 4;
    } else if (cmd == 7) {                      /* FORGET */
        extern void smp_pl_reset(void), smp_pl_after_send(void);
        if (smp_pl_busy()) {
            rp[3] = 1;
        } else {
            smp_pl_reset();                     /* v0.38: every project's pool goes with it */
            if (header_write(0) != 0)
                rp[3] = 1;
            smp_hi = 0;
            smp_pl_after_send();
        }
    } else if (cmd == 8) {                      /* BEGIN */
        u32 bytes = n >= 7 ? get32(rq + 3) : 0;
        extern void smp_pl_reset(void);
        if (bytes < DIR_BYTES || bytes > POOL_BYTES || smp_pl_busy()) {
            rp[3] = 1;
        } else if (smp_pl_reset(), header_write(0) != 0) {   /* v0.38: a whole new pool, every project's */
            rp[3] = 1;
        } else {
            smp_lstate = L_IDLE;                    /* no load runs while the image changes */
            job_data = 0;
            rec_keep = dir_ok;                  /* DIR holds the old image's directory: */
            up_bytes = bytes;                   /* its recordings are merged into the new */
            up_block = 0xFFFFFFFFu;
            up_fill = 0;
        }
    } else if (cmd == 9) {                      /* END */
        u32 bytes = up_bytes;
        if (up_flush() != 0)
            up_bytes = 0;                       /* -> refused below */
        if (up_bytes && le32(DIR) == POOL_MAGIC)
            dir_ok = 1;                         /* DIR is the new directory, recordings merged */
        for (u32 k = 0; k < POOL_SLOTS; k++) {  /* the image runs to its last recording too */
            if (!is_recording(k))
                continue;
            const u8 *e = ENTRY(k);
            u32 a = le32(e), f = le32(e + 4);
            if (a - SMP_POOL_DDR + f * 2u > bytes)
                bytes = a - SMP_POOL_DDR + f * 2u;
        }
        bytes = (bytes + 511u) & ~511u;
        if (bytes > POOL_BYTES)
            bytes = POOL_BYTES;
        if (!up_bytes || le32(DIR) != POOL_MAGIC || image_write(0, DIR_BYTES, DIR) != 0
            || header_write(bytes) != 0) {
            rp[3] = 1;
        } else {
            smp_load();
            extern void smp_pl_after_send(void);
            smp_pl_after_send();                /* v0.38: the legacy list: every project shares it */
        }
        up_bytes = 0;
        put32(rp + r, smp_hi); r += 4;
    } else if (cmd == 10) {                     /* DIR (v0.22, link 4): five slots from K */
        u32 k = n >= 4 ? rq[3] : 0;
        put32(rp + r, dir_ok ? (u32)smp_count() : 0); r += 4;
        for (u32 j = 0; j < 5; j++, k++) {
            u32 off = 0, fr = 0;
            if (dir_ok && k < POOL_SLOTS && !smp_slot_empty((int)k)) {
                off = le32(ENTRY(k)) - SMP_POOL_DDR;
                fr = le32(ENTRY(k) + 4);
            }
            put32(rp + r, off); r += 4;
            put32(rp + r, fr); r += 4;
            for (u32 c = 0; c < 8; c++)
                rp[r++] = dir_ok && k < POOL_SLOTS && fr ? NAME(k)[c] : 0;
        }
#if STEREO                                       /* the five's formats, after all an older page reads */
        for (u32 j = 0; j < 5; j++)
            rp[r++] = dir_ok && k - 5u + j < POOL_SLOTS ? ENTRY(k - 5u + j)[12] : 0;
#endif
    } else if (cmd == 12 || cmd == 13) {        /* 2026-11-13: a wishes record, PUT and GET (csrc/wishes/store.c) */
        extern u32 wish_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = wish_rx(cmd, rq, n, rp, r, &rp[3]);
    } else if (cmd == 11 || cmd == 14) {        /* link 8: READ a sector's quarter, POOL (linkread.c) */
        extern u32 smp_lr_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = smp_lr_rx(cmd, rq, n, rp, r, &rp[3]);
    } else if (cmd == 27) {                     /* v0.35: ENTRY K -> the slot's 16-byte entry as the DSP reads it, */
        u32 k = n >= 4 ? rq[3] : 0xFFu;          /*   its 8-byte name, u32 the pool's DSP address (for dn2diag's */
        for (u32 c = 0; c < 16; c++)            /*   own entry check: a slot that previews but will not play, M5) */
            rp[r++] = dir_ok && k < POOL_SLOTS ? ENTRY(k)[c] : 0;
        for (u32 c = 0; c < 8; c++)
            rp[r++] = dir_ok && k < POOL_SLOTS ? NAME(k)[c] : 0;
        put32(rp + r, SMP_POOL_DDR); r += 4;
#if WR_STOREPROBE
    } else if (cmd == 86) {                     /* 2.0's store probe (a test build): 86 STORE PROBE */
        r = sp_rx(rq, n, rp, r, &rp[3]);
#endif
    } else if (cmd == 88) {                     /* 2.0: 88 MATRIX EDIT (csrc/matrix/mxedit.c; 89 MATRIX NOTICE is a push) */
        extern u32 mxe_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = mxe_rx(rq, n, rp, r, &rp[3]);
    } else if (cmd == 90) {                     /* 2.0: 90 WISHES EDIT (csrc/livectl/wedit.c; 91 WISHES NOTICE is a push) */
        extern u32 we_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = we_rx(rq, n, rp, r, &rp[3]);
    } else if (cmd == 92) {                     /* 2.0: 92 KIT, save / load a kit (csrc/kitcmd/kitcmd.c) */
        extern u32 kc_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = kc_rx(rq, n, rp, r, &rp[3]);
    } else if (cmd == 93) {                     /* 2.0: 93 PRESET STORE, save a track's sound as a preset (kitcmd.c) */
        extern u32 ps_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = ps_rx(rq, n, rp, r, &rp[3]);
    } else if (cmd == 84 || cmd == 85) {        /* 2.0 lamps (lamps.c): 84 LAMPS STATUS, 85 LAMP ORDER */
        extern u32 smp_lamps_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = smp_lamps_rx(cmd, rq, n, rp, r, &rp[3]);
    } else if ((cmd >= 15 && cmd <= 23) || cmd == 26 || cmd == 30 || cmd == 31 || cmd == 77 || cmd == 78 || cmd == 81 || cmd == 82 || cmd == 102 || cmd == 103) {   /* link 8: 15 LIB ENTRY */   /* v0.31 (link 5): the +Drive's library (lib.c); v0.40 30, 31; link 9: 77 MOVE, 78 MOVE FOLDER (upstream v0.79's 32, 33); up085: 81 TAILS, 82 FTAILS (upstream v0.82's 34, 35) */
        extern u32 smp_lib_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = smp_lib_rx(cmd, rq, n, rp, r, &rp[3]);
    } else if (cmd == 104) {                    /* 2026-12-25: USED IN, the projects of each library sample (usedin.c) */
        extern u32 smp_uin_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = smp_uin_rx(rq, n, rp, r, &rp[3]);
    } else if (cmd == 28) {                     /* v0.39: ERASE MOD DATA, "ERASE" -> started at the */
        static const u8 word[5] = {'E', 'R', 'A', 'S', 'E'};     /* next UI pass (erase.c); the */
        int ok = n >= 8;                        /* page asks twice first */
        for (int k = 0; ok && k < 5; k++)
            ok = rq[3 + k] == word[k];
        extern int smp_er_req, smp_er_state;
        if (!ok || smp_er_state == 1 || smp_er_state == 2 || smp_er_state == 3)
            rp[3] = 1;
        else
            smp_er_req = 1;
    } else if ((cmd == 70 && n >= 11) || (cmd == 71 && n >= 10)) {
        /* 2026-11-26 (eraseall.c): 70 ERASE ALL MOD DATA, "ERASEALL"; 71 REMOVE FIRMWARE, "REMOVE" + u8 the slot
         * (1..63). Started at the next UI pass, as 28's; status 1 when refused here, any later refusal in 29's reply */
        static const u8 w70[8] = {'E', 'R', 'A', 'S', 'E', 'A', 'L', 'L'}, w71[6] = {'R', 'E', 'M', 'O', 'V', 'E'};
        const u8 *w = cmd == 70 ? w70 : w71;
        int ok = 1, len = cmd == 70 ? 8 : 6;
        for (int k = 0; ok && k < len; k++)
            ok = rq[3 + k] == w[k];
        extern int smp_er_req, smp_er_state;
        extern u32 smp_er_req_slot;
        if (!ok || smp_er_req || smp_er_state == 1 || smp_er_state == 2)
            rp[3] = 1;
        else {
            smp_er_req_slot = cmd == 71 ? rq[9] : 0;
            smp_er_req = cmd == 70 ? 2 : 3;     /* (erase.c's poll: 2 ERASE ALL, 3 REMOVE FIRMWARE) */
        }
    } else if (cmd == 29) {                     /* v0.39: ERASE STATUS (erase.c's smp_er_status) */
        extern u32 smp_er_status(u8 *rp, u32 r);
        r = smp_er_status(rp, r);
    } else if (cmd == 32 && n >= 3) {           /* 2026-11-11: TLM -> the telemetry frame, 32 words (read only) */
        extern void mtr_tlm(u32 *w);
        extern volatile u32 hold_count, hold_drops, hold_seq;
        extern int ins_full_any(void);
        u32 w[32];
        for (int k = 0; k < 32; k++)
            w[k] = 0;
        w[0] = 0x544C4D31u;                     /* 'TLM1' */
        w[1] = TLM_BUILD;
        w[2] = FRAMES;
        w[3] = periods;
        mtr_tlm(w + 4);                         /* 4..14: D, C, heap, labels and their ages */
        u32 sk = 0, cost = 0, voices = 0;
        for (int t = 0; t < 16; t++) {
            if (smp_skipped(t))
                sk |= 1u << t;
            u32 c = smp_tlm_cost[t];
            cost += c;
            voices += c > TLM_SOUNDING;
            w[24 + (t >> 1)] |= c << ((t & 1) ? 0 : 16);     /* two slots to a word, slot 0 high */
        }
        w[15] = sk | (u32)(ins_full_any() != 0) << 16;
        w[16] = smp_ins_skips;
        w[17] = smp_ins_skip_at ? periods - smp_ins_skip_at : 0xFFFFFFFFu;
        w[18] = hold_count;
        w[19] = hold_drops;
        w[20] = hold_seq;
        w[21] = (u32)smp_tlm_nfil | (u32)smp_tlm_ndry << 16;
        w[22] = cost << 4;
        w[23] = voices;
        for (int k = 0; k < 32; k++) {
            put32(rp + r, w[k]); r += 4;
        }
    } else if (cmd == 24) {                     /* v0.34: DIAG -> the DSP's guard record and load */
        put32(rp + r, smp_blown_count); r += 4;
        put32(rp + r, smp_blown_info); r += 4;
        put32(rp + r, smp_blown_where); r += 4;
        put32(rp + r, smp_blown_mask); r += 4;
        put32(rp + r, smp_blown_at ? ((int)(periods - smp_blown_at) < 0 ? 0u : periods - smp_blown_at) : 0xFFFFFFFFu); r += 4;
        put32(rp + r, (u32)smp_dsp_load()); r += 4;
        put32(rp + r, smp_load_peak); r += 4;
        u32 sk = 0;
        for (int t = 0; t < 16; t++)
            if (smp_skip_at[t])
                sk |= 1u << t;
        put32(rp + r, sk); r += 4;
        put32(rp + r, periods); r += 4;
        put32(rp + r, FRAMES); r += 4;
        /* and the last SCAN's result (VERIFY's status halves: count, first index, done seq) */
        u16 h[16];
        int ok = smp_status(h);
        put32(rp + r, ok ? ((u32)h[11] << 16 | h[10]) : 0xFFFFFFFFu); r += 4;
        put32(rp + r, ok ? ((u32)h[13] << 16 | h[12]) : 0xFFFFFFFFu); r += 4;
        put32(rp + r, ok ? h[14] : 0); r += 4;
        put32(rp + r, scan_seq); r += 4;
        for (int t = 0; t < 16; t += 2) {       /* 2026-11-12: the insert skips per type (two a word, low first) */
            put32(rp + r, (u32)smp_ins_tskip[t] | (u32)smp_ins_tskip[t + 1] << 16); r += 4;
        }
        put32(rp + r, (u32)smp_ins_room[0] | (u32)smp_ins_room[1] << 16); r += 4;   /* the least room since */
        put32(rp + r, (u32)smp_ins_room[2] | (u32)smp_ins_room[3] << 16); r += 4;   /* the last DIAG, then */
        put32(rp + r, smp_ins_tail); r += 4;    /* TAIL / 16 */
        for (int t = 0; t < 4; t++)
            smp_ins_room[t] = 0xFFFF;
    } else if (cmd == 83) {                     /* up085 (link 10; upstream v0.83's 36): PEEK u32 offset -> it, 112 bytes */
        /* of the pool image on the +Drive as it is now (the active project's directory, meta,
         * slices and frames: the computer saves a project's samples). Read only, one sector
         * kept; outside the image, or with the store not ready, status 1 and nothing read */
#ifdef WR_SEC_LINK_PEEK                                  /* stock's block read fills it by DMA: outside the C chunk (pages.py DMA_SEC, 2026-12-12) */
        static u8 *const pk_sec = (u8 *)WR_SEC_LINK_PEEK;
#else
        static u8 pk_sec[512] __attribute__((section(".data")));
#endif
        static u32 pk_at __attribute__((section(".data"))) = 0xFFFFFFFFu;
        u32 off = n >= 7 ? get32(rq + 3) : 0xFFFFFFFFu;
        if (off >= POOL_BYTES || off + 112u > POOL_BYTES || up_bytes) {
            rp[3] = 1;
        } else {
            put32(rp + r, off); r += 4;
            for (u32 c = 0; c < 112u; c++) {
                u32 at = (off + c) & ~511u;
                if (at != pk_at) {
                    if (image_read(at, 512u, pk_sec) != 0) {
                        pk_at = 0xFFFFFFFFu;
                        rp[3] = 1;
                        r = 4;
                        break;
                    }
                    pk_at = at;
                }
                rp[r++] = pk_sec[(off + c) & 511u];
            }
        }
    } else if (cmd == 25) {                     /* v0.34: SCAN u32 address, u32 words -> u16 seq */
        if (n < 11) {
            rp[3] = 1;
        } else {
            scan_seq = smp_command(CMD_SCAN, get32(rq + 3), get32(rq + 7), 0, 0);
            rp[r++] = scan_seq >> 8; rp[r++] = scan_seq;
        }
    } else if (cmd == 39) {                     /* 2026-11-26: USBBOX, the USB black box (usbbox.c): read only, always */
        extern u32 ubx_req(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = ubx_req(rq, n, rp, r, &rp[3]);
    } else if ((cmd >= 33 && cmd <= 43 && cmd != 39) || cmd == 80) {   /* 2026-11-11: the test channel (csrc/devtest, a test build); 43 PROFILE; 80 the debug monitor (2026-11-28) */
        extern u32 dt_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        { extern void trc_cap(u8 *d, u32 n);
        u32 r0 = r;
        if (cmd == 43 && n >= 4 && rq[3] == 1u && smp_lamps_ring && smp_tables != 2 && smp_tables != -1)
            rp[3] = 5;                                      /* (2026-12-19) PROFILE START: busy, its ring holds the lamps' library until it is sent */
        else
            r = dt_rx(cmd, rq, n, rp, r, &rp[3]);
        if (cmd == 33 && !rp[3])
            trc_cap(rp + r0, r - r0); }         /* BUILDINFO: our records travel with a recall (csrc/recall/host.c) */
    } else if ((cmd >= 44 && cmd <= 65 && cmd != 47 && cmd != 63) || (cmd >= 67 && cmd <= 69) || cmd == 72) {   /* 2026-11-23: live control (csrc/livectl, docs/design/live-control/live-control.md): LIVE, MIXER, STEPS; 2026-11-24 STEP, TRACK; stage 4 SCALE, PATTERNS, SONG; stage 5 PLAY, MESSAGE; stage 6 SCALE / MIXER / MUTE SET; stage 7 RECORD; stage 8 CHAIN / PATTERN / TRANSPORT; stage 9 JANK PAGE / JANK OPEN / LINK MODE (63, 66: pushes only) */
        extern u32 lc_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = lc_rx(cmd, rq, n, rp, r, &rp[3]);
    } else if ((cmd >= 73 && cmd <= 76) || cmd == 94 || cmd == 100) {   /* 94 TRACK FILL (csrc/livectl/tfill.c, 2026-12-21) */   /* 100 DEBUG LOG (csrc/livectl/dbglog.c, 2026-12-11; NOT 77:
                                                 * 77 / 78 are MOVE / MOVE FOLDER, link 9, above); 76 CUE SET (csrc/cue; 2026-12-01: it was never routed, status 2 on the unit); 2026-11-30 stage 15 (the Launchpad's step commands): 73 GRID SPEED, 74 STEP NOTES, 75 STEP MUTE (70 / 71 are Multitone's, 72 PRESET) */
        extern u32 lc_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = lc_rx(cmd, rq, n, rp, r, &rp[3]);
    } else if (cmd == 87) {                     /* 2026-12-17: USB MODE, a host's temporary USB mode (csrc/usbfs/usbtmp.c,
                                                 * docs/design/system/usb-temp-mode.md) */
        extern u32 ut_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = ut_rx(rq, n, rp, r, &rp[3]);
    } else if (cmd == 101) {                    /* 2026-12-25: USB TRANSFER, raw blocks (csrc/usbfs/usbxfer.c) */
        extern u32 xf_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
        r = xf_rx(rq, n, rp, r, &rp[3]);
    } else {
        rp[3] = 2;
    }
    for (int k = 0; k < 6; k++)
        tx[k] = sx_hdr[k];
    u32 m = 6 + pack7(rp, r, tx + 6);
    tx[m++] = 0xF7;
    /* 2026-11-26 (docs/research/coldfire/usb-stall.md): a host that has stopped reading leaves stock's IN ring or its transfer
     * descriptors full, and stock's sender then spins (or waits) in this, the MIDI task, until its 50 ms watchdog
     * gives up on the host: the reply is left out instead (the host is not reading it), and counted */
    extern int ubx_send_ok(u32 len, u32 keep);
    extern void ubx_sent(u32 cmd, u32 len);
    extern volatile u32 ubx_reply_skips, ubx_send_at;
    if (!ubx_send_ok(m, 0)) {
        ubx_reply_skips++;
        return;
    }
    ubx_send_at = FRAMES | 1u;
    SYSEX_SEND(tx, m, 0, PORT_USB);
    ubx_send_at = 0;
    ubx_sent(cmd, m);
    extern void ut_sent(u32 cmd);
    ut_sent(cmd);                                           /* 2026-12-17: USB MODE's switch waits for its accept to be out (usbtmp.c) */
    extern void lc_rt_kick(void);
    lc_rt_kick();                                           /* 2026-12-03: live control's notes / playhead this reply held (livectl/rt.c) */
}

/* -- v0.25: an LFO (or any modulation) on SAMP steps through the loaded samples ----------
 *
 * The ColdFire applies modulation each tick into the per-voice parameter mirror the frame
 * is built from (0x400db390(mirror); docs/research/parameters/engine-state.md): mirror block b's parameter s
 * at the mirror base (MIRROR_CELL) + 34 + 202 b + 2 s, the sound on voice b at 0x800052A8 + 4 b. SAMP
 * modulated over the 128 slots mostly landed on empty ones, so a note played nothing.
 * Here, after the stock apply, a sample machine's modulated SAMP is moved by the same
 * number of steps through the slots that hold something, from the one SAMP is set to
 * (wrapping round them), as the DT2's project slots, which hold only loaded samples. An
 * unmodulated SAMP, and every other parameter and machine, are left as stock wrote them.
 *
 * v0.40 (a user on v0.39: "the p-locked trig doesn't play the sample you lock it to ... it
 * changes when you move the default track SAMP value, so the p-lock seems relative"): what
 * the voice is set to is its TARGET cell (the smoother's source, 0x80003af0, the same
 * layout as the mirror; docs/design/modulation/slides.md), which holds the sound's value or the trig's p-lock
 * (stock's lock applier 0x400db1f6 writes it, and jumps the smoother there). v0.25..v0.39
 * took the sound's own SAMP (and SLCE) instead, so a lock was a "modulation" of lock - SAMP,
 * scaled by mod_scale to n/128 of it over the n loaded samples and counted from the track's
 * SAMP: about one sample per 5 or 6 lock values with 20-odd loaded, moving with the track's
 * SAMP. Now the modulation is what the stock apply added on top of the target, and it steps
 * from the target: a locked trig plays its slot (or slice) exactly. */
#define MOD_APPLY ((void (*)(void *))0x400DB390u)
#define MIRROR_CELL(b, s) ((volatile u16 *)(0x800068E4u + 34u + 202u * (u32)(b) + 2u * (u32)(s)))
#define TARGET_CELL(b, s) ((volatile u16 *)(0x80003AF0u + 34u + 202u * (u32)(b) + 2u * (u32)(s)))
#define VOICE_SOUND(b) (*(u8 *volatile *)(0x800052A8u + 4u * (u32)(b)))
#define SAMP_SLOT 43                            /* SAMP's frame slot (sound + 20 + 2 x 43) */
#define FLEX_BUF_SLOT 35                        /* v0.53: FLEX's BUF (record 244; rectrig.c SLOT_BUF) */
/* the only cell written, block 0's lowest of them, lies past the frame (CTL_FRAME, 2,748
 * bytes: test_sources): the mirror is not the frame, and nothing here touches the frame */
_Static_assert(0x800068E4u + 34u + 2u * SAMP_SLOT >= 0x80005E60u + 2748u, "SAMP's mirror cells lie past the frame");
#define SOUND_TYPE 0xDE

/* v0.29: the modulation's reach follows its depth (the owner: depth did not move it as it
 * should). The stock apply moves SAMP by up to 127 slot steps at full depth; over a pool of
 * N loaded samples that wrapped round them many times, so any depth past a few sounded the
 * same. Now the offset is scaled: full depth reaches N loaded samples either way, half
 * depth N / 2, and it stops at the first and last loaded sample (as the DT2's slots stop at
 * their ends) rather than wrapping. SLICE (a SLICE track's SLCE on a slice, not NOTE)
 * likewise: full depth reaches the sample's slice count, held between its first and last
 * slice -- never past them, and never down onto NOTE. */
static int mod_scale(int k, int n)              /* a stock offset (+-127) -> +-n, rounded */
{
    int x = k * n;
    return (x >= 0 ? x + 64 : x - 64) / 128;
}

#define SLCE_SLOT 44                            /* SLCE's frame slot (sound + 20 + 2 x 44) */
#define STRETCH_TYPE 10
#define GRID_TYPE 12
#define SLICE_TYPE 13
#define BARS_SLOT 29                            /* BARS' (dnfw.sampler.machines.BARS_REC) */
#define OCT_SLOT 48                             /* SLICE's and GRID's OCT (dnfw.sampler.machines.OCT_REC) */

/* v0.45 (the owner, v0.44: scrolling SAMP past the loaded samples, trigs played the last
 * loaded one): the frame's smoother (0x400db28e, before this) glides every parameter toward
 * the sound's, SAMP and SLCE too, so for a while after SAMP moves, the heard value differs
 * from the set one -- which this code took for modulation and moved onto the loaded slots,
 * at the end of the list clamped to the last one, every frame. A slot number (and a slice)
 * never glides: before the modulation is added, a sample voice's SAMP and SLCE are set to
 * the sound's (or the lock's) value, in the mirror and in the smoother's state, so what the
 * stock apply adds on top is the modulation alone. */
#define SMOOTH_STATE(b, s) ((volatile u32 *)(0x8000DE60u + 4u * (101u * (u32)(b) + 17u + (u32)(s))))

static u32 snap_slots(void)                     /* v0.77: returns the sample and FLEX voices */
{
    u32 vm = 0;
    for (u32 b = 0; b < 16; b++) {
        u8 *snd = VOICE_SOUND(b);
        if (!snd)
            continue;
        if (snd[SOUND_TYPE] == BOUNCE_TYPE)
            vm |= 1u << b;
        if (snd[SOUND_TYPE] < 8 || snd[SOUND_TYPE] > 13)
            continue;
        vm |= 1u << b;
        u16 s = *TARGET_CELL(b, SAMP_SLOT);
        *MIRROR_CELL(b, SAMP_SLOT) = s;
        *SMOOTH_STATE(b, SAMP_SLOT) = (u32)s << 16;
        if (snd[SOUND_TYPE] == SLICE_TYPE) {
            u16 c = *TARGET_CELL(b, SLCE_SLOT);
            *MIRROR_CELL(b, SLCE_SLOT) = c;
            *SMOOTH_STATE(b, SLCE_SLOT) = (u32)c << 16;
        }
    }
    return vm;
}

/* v0.65 (hooks.S smp_lfo_hook, after the LFOs): a sample voice's SAMP keeps its bank -- the LFOs
 * add a raw offset to the whole word, low byte too, which would move a slot of bank A's into B.
 * 2026-12-25: SLICE's and GRID's OCT and STRETCH's ALGO, one slot, stay as set or locked, never moved (the low byte is a mark:
 * slice_octave.h, algo.h); REPITCH, between them, has nothing in it.
 * One pointer, the targets', walks the voices and each cell is an offset from it: the routine's place is pinned
 * (cpage.HOT, 78 B), and with OCT and BARS it is 76 B.
 * BARS: its low byte, 16's and 32's mark, from the target as SAMP's (every sample machine: only STRETCH and REPITCH read it), so a
 * modulated 8 never turns into a mark, and 16 stays 16 while the value is in 8's zone. */
#define TO_MIRROR (((u32)MIRROR_CELL(0, 0) - (u32)TARGET_CELL(0, 0)) / 2u)       /* words, from a target cell to its mirror cell */
void smp_lfo_fix(void)
{
    volatile u16 *tc = TARGET_CELL(0, SAMP_SLOT);
    for (u32 b = 0; b < 16; b++, tc += 101) {
        const u8 *snd = VOICE_SOUND(b);
        if (!snd)
            continue;
        u32 k = (u32)snd[SOUND_TYPE] - 8u;
        if (k > 13u - 8u)
            continue;
        if (k >= STRETCH_TYPE - 8u)
            tc[TO_MIRROR + (OCT_SLOT - SAMP_SLOT)] = tc[OCT_SLOT - SAMP_SLOT];
        ((volatile u8 *)&tc[TO_MIRROR + (BARS_SLOT - SAMP_SLOT)])[1] = ((volatile u8 *)&tc[BARS_SLOT - SAMP_SLOT])[1];
        u16 t = *tc;
        if (t & 0x8000u)
            continue;                           /* a FLEX buffer: smp_mod_apply's own */
        ((volatile u8 *)&tc[TO_MIRROR])[1] = (u8)t;       /* the low byte */
    }
}

/* SLICE's SLCE under modulation, for voice B playing global slot SLOT. (2026-12-21, the merge of upstream v1.13: out of
 * smp_mod_apply, whose place among the frame's hot routines is pinned (cpage.HOT) and full: SLCE's slice 64 grew it 28 B.
 * Only a SLICE voice calls it, once a frame.) */
static __attribute__((noinline)) void slce_mod(u32 b, int slot)
{
    u32 sset = *TARGET_CELL(b, SLCE_SLOT) >> 8;  /* the sound's or the lock's: slice (smp_slice_number), 0 NOTE */
    volatile u16 *scell = MIRROR_CELL(b, SLCE_SLOT);
    int sk = (int)(*scell >> 8) - (int)sset;
    int ns = 0;
    if (sk == 0 || smp_slice_number((int)sset) == 0 || slot < 0 || !smp_slices(slot, &ns) || ns < 1)
        return;
    int sl = smp_slice_number((int)sset) + mod_scale(sk, ns);
    if (sl < 1) sl = 1;
    if (sl > ns) sl = ns;
    *scell = (u16)((u32)smp_slice_raw(sl) << 8);
}


void smp_mod_apply(void *mirror)
{
    u32 vm = snap_slots();
    MOD_APPLY(mirror);
    extern void pf_apply(void);
    pf_apply();                                 /* v0.69: PERFORM's offsets on top (perf.c) */
    extern void rt_frame(void);
    rt_frame();                                 /* v0.41: QPLAY switches and QREC starts on their step */
    extern void fxs_frame(void);
    fxs_frame();                                /* 2026-11-28: FX 1/3's swaps: stock's BR / OVER / SRR held at 0 (csrc/fxswap) */
    extern void cue_frame(void);
    cue_frame();                                /* 2026-11-30: CUE to USB: TO MAIN, the sends, the USB pair (csrc/cue) */
    /* v0.49 FLEX: each FLEX voice hears its buffer (or OFF), with or without a pool directory.
     * v0.44..v0.48 did this after the return below, so with no pool image (a unit nothing was
     * sent to) a BOUNCE voice never got its buffer: SAMP 0, silence (emu_coupled_flex) */
    for (u32 b = 0; b < 16; b++) {
        if (!(vm >> b & 1u))                    /* v0.77: only the voices snap_slots found (one scan
                                                 * a frame, not two; the modulation, PERFORM and
                                                 * rt_frame between allocate no voice) */
            continue;
        u8 *snd = VOICE_SOUND(b);
        if (!snd)
            continue;
        if (snd[SOUND_TYPE] >= 8 && snd[SOUND_TYPE] <= 13) {
            /* v0.55: a sample machine on a FLEX buffer (its SAMP the buffer's code, the sound's
             * or a lock's) hears the buffer's playing half, or OFF while it is empty */
            extern int rt_samp_buf(u32 samp);
            extern u32 rt_buf_samp(u32 buf);
            int fb = rt_samp_buf((u32)(*TARGET_CELL(b, SAMP_SLOT) >> 8));
            if (fb >= 0) {
                volatile u16 *cell = MIRROR_CELL(b, SAMP_SLOT);
                u32 want = rt_buf_samp((u32)fb);
                if ((u32)(*cell >> 8) != want)
                    *cell = (u16)(want << 8);
            }
            continue;
        }
        if (snd[SOUND_TYPE] != BOUNCE_TYPE)
            continue;
        /* v0.53 (NiKo: a BUF lock on a playback trig was ignored): the voice plays the buffer its
         * own BUF names (the voice's target, the step's lock applied), not the track's; FLEX REC
         * still records into the track's BUF (rt_buf_of) */
        extern u32 rt_buf_samp(u32 buf), rt_buf_value(u32 v);
        u32 ot = SLOT_TRACK[b];                 /* the voice's track */
        volatile u16 *cell = MIRROR_CELL(b, SAMP_SLOT);
        u32 want = ot < 16 ? rt_buf_samp(rt_buf_value((u32)(*TARGET_CELL(b, FLEX_BUF_SLOT) >> 8))) : 0;
        if ((u32)(*cell >> 8) != want)
            *cell = (u16)(want << 8);
    }
    if (!dir_ok)
        return;
    /* v0.33: the loaded slots, listed once a frame and only if a voice needs them (this runs
     * in the audio interrupt, 1,500 times a second: v0.25..v0.32 walked the 128 slots twice
     * for every modulated voice, up to 4,096 checks a frame with SAMP modulated on 16) */
    /* v0.65: per bank, the target's (its word's low byte); the bank stays on the remapped value */
    u8 loaded[POOL_SLOTS];
    int nl = -1, lbank = -1;
    for (u32 b = 0; b < 16; b++) {
        u8 *snd = VOICE_SOUND(b);
        if (!snd)
            continue;
        if (snd[SOUND_TYPE] < 8 || snd[SOUND_TYPE] > 13)
            continue;                           /* not a sample machine */
        u32 tw = *TARGET_CELL(b, SAMP_SLOT);
        u32 set = tw >> 8;                      /* the sound's or the lock's: 0 OFF, k: slot k - 1 */
        if (set > POOL_SLOTS)
            continue;                           /* v0.55: a FLEX buffer (above) */
        int bank = smp_word_bank(tw);
        volatile u16 *cell = MIRROR_CELL(b, SAMP_SLOT);
        int heard = *cell >> 8;
        int k = heard - (int)set;
        if (k != 0 && set != 0 && set <= POOL_SLOTS) {
            if (nl < 0 || lbank != bank) {
                nl = 0;
                lbank = bank;
                for (int j = 0; j < (bank ? 127 : POOL_SLOTS); j++)
                    if (!smp_slot_empty(G_OF(bank, j)))
                        loaded[nl++] = (u8)j;
            }
            int n = nl, at = -1, exact = 0;     /* the loaded slots; the last at or below SAMP's */
            for (int i = 0; i < nl && loaded[i] <= (int)set - 1; i++) {
                at = i;
                exact = loaded[i] == (int)set - 1;
            }
            if (n > 0) {
                int off = mod_scale(k, n);
                /* SAMP on an empty slot sits between two loaded ones: a step up is the one
                 * above, a step down the one below */
                int base = exact ? at : (off > 0 ? at : at + 1);
                int idx = base + off;
                if (idx < 0) idx = 0;
                if (idx > n - 1) idx = n - 1;
                *cell = (u16)((loaded[idx] + 1) << 8 | BANK_TAG(bank));   /* the idx-th loaded slot, in its bank */
            }
        }
        if (snd[SOUND_TYPE] == SLICE_TYPE)
            slce_mod(b, smp_word_g(*cell));     /* the sample it plays, after the above (v0.65: global) */
    }
}
