/* 2.0 lamps, stage 2 M2 (docs/design/dsp-load/plugins.md 3.2 and 4): the lamp files in the +Drive's library (lib.c,
 * entries of format LIB_LAMP_FMT) read at power-on, checked, and their DSP units put together into ONE library right
 * after the DSP's tables in the ColdFire's RAM, so link.c sends it with the tables, before READY. The DSP's loader
 * (dnfw.waverider.loader, wr_ld) checks the library again (its sum, every unit's place and patches) and makes each
 * unit live.
 *
 * A lamp file (all words little-endian, as the DSP reads them; dnfw.waverider.lamp is the reference that writes it):
 *   0  'WLMP'               4  format 1 or 2 (u16), header bytes 64 (u16)  8  id (8)     16 version major, minor (u16)
 *   20 name (12)            32 order hint (u8), libs (u8, 0..8), entries (u16, 1..64)
 *   36 base key: the tables' checksum of the base it was built for (READY's), an exact match; (format 2) 0: an ABI lamp
 *   40 (format 2, an ABI lamp) the lamp ABI it needs, major << 16 | minimum minor; else 0
 *   44 total bytes        48 CRC-32 of bytes 64..total        52 CRC-32 of bytes 0..51        56 0 (the ColdFire's ABI:
 *   kind 3, later), 0
 *   then the libs it needs, 12 bytes each (name 8, major u16, minimum minor u16), then the entries, 24 bytes each
 *   (kind u8, 0, genie u16, version u16, 0, offset u32, length u32, CRC-32 of its bytes u32, 0), then their bytes.
 *   Kind 1, a DSP unit, entry version 2 (stage 3 item 4; version 1 is refused): one unit record of the loader's library
 *   (plugins.md 3.1: 'WUNT', machine, link place, n, p, sum, r, 0, then n code words, then p patches) and its r
 *   relocations (dnfw.waverider.reloc), exactly 4 x (8 + n + 3p + r) bytes. Its relocations are checked here (each one
 *   inside the unit at its link place, each byte one relocation's alone) and the record goes into the library whole,
 *   relocations kept, its header on LD_PAD_ALIGN bytes in DDR (library format 3, load on use: wr_ld copies the unit to
 *   an L2 place when a slot needs it and moves it there; csrc/sampler/lou.c asks for it). Kind 2 (stage 3 item 3), an insert
 *   genie's description, 72 bytes (dnfw.waverider.lampdesc: 'WDSC', class, type, masks, name, labels, defaults, swap
 *   holds, swap MIX, icon), taken into smp_lamps_desc for the insert pages and lists (csrc/inserts/genies.c).
 *
 * An ABI lamp (ABI 1.0, plugins.md 12; format 2, key 0) loads only on a base of exactly its lamp ABI (LD_ABI,
 * lamp_abi.json: the same major AND minor; the User, 2026-12-25: "refuse. wrong abi."). A lamp of another ABI is skipped
 * quietly (LS_OTHER, "for another Wishes version"): different Multitone slots run different Wishes, so their lamps share the
 * +Drive (1.0's beside 1.1's); it is no error and no notice, and it never stands in the way of a lamp of its id that fits
 * (it is never in, so the one id, one lamp rule, LS_DUP, never counts it). (2.0.0 took a lamp of an older minor too, and
 * said LS_ABI for the rest.) Its version (+16) is its ABI and a build (1.1.0: major u16, minor u8, build u8; the build
 * goes up when the lamp changes at the same ABI; shown only). Its units are entries of version 3:
 * the record holds no base address. Each reference to the base holds an import's link value (the import's index in
 * this base's ABI_IMPORTS: a routine's 24-bit field LD_CODE_LINK + i, a data block's 32-bit field LD_DATA_LINK +
 * (i << LD_DATA_SHIFT) + its offset), named by one import word after the record (the entry's u16 at 6 counts them:
 * bit 31 a block, i << 20, the instruction's byte offset); each patch site is named by its link in LD_SITE_LINK's window
 * (kind << 16 + 8 x index: a step table's, a genie table's, the walk's entry: a JUMP and its two patches, its relocation
 * word the link; 4 x index: a lookup word). abi_resolve writes this base's addresses (LD_IMPORTS, LD_SITES) into the
 * record before any other check, and refuses the unit (W_IMPORT) when anything does not hold exactly: an index past the
 * list, a kind, an offset, a field that does not hold its link, two references on one instruction, a site past its
 * table. A wrong import is refused, never followed. The library gets the resolved record without the import words; the
 * body's copy (cache_lamp) resolves the file's bytes again the same way.
 *
 * What is refused (LAMPS STATUS says why; the rest plays on):
 *   the whole lamp  a read the +Drive refused; a header that is not a lamp's; a CRC; another base's key; a lib it
 *                   needs (M2: no lamp provides a lib yet, so any lib it names is missing). (Not refused: skipped) an ABI
 *                   lamp of another lamp ABI, LS_OTHER
 *   one genie       an entry outside the file or with a bad CRC; a unit record that does not check (its magic, sizes,
 *                   code sum, its link place inside the pool); a relocation that does not check (reloc.py); a
 *                   machine an earlier unit has; no room left in the library; a description that does not check (desc_take), or of a type an earlier
 *                   description has. "Earlier": the lamps in LAMP ORDER's order (then their order hint, then
 *                   their place in the library's index).
 *
 * A WIDE machine (2026-12-18, docs/design/dsp-load/wide-types-adoption.md): the lamp names its machine by a lamp owner's number
 * (0x2000..0x3F7F, given once and never again) and a machine number (0..511), not by a type byte. Its unit's genie word is
 * WIDE_BIT | owner << 9 | machine, its description class 4: class 3's bytes with type 64, then the same word as its last 4
 * bytes. At power-on the two get one runtime type byte, 64..95, in the order the lamps are read (wide_slot; a 33rd is
 * refused, alone); its record in the library has that slot's genie word, and its patches are written again for that
 * slot's place in the walk's table (wide_patch). The slot never goes into a sound: csrc/wishes stores the number.
 *
 * LAMPS STATUS op 3 (plugins.md 3.4): each genie's record (lampgen.c) at LAMP_GEN, below the lamp file's buffer.
 * RAM (declared in dnfw.mods.waverider.ram): the library from TABLE_LOAD + 8 + the tables' length; a lamp file is read
 * at LAMP_BUF (LAMP_FILE_MAX at most); the status records at LAMP_STAT, to the end of the tables' RAM. Nothing here
 * writes the +Drive but LAMP ORDER (one index sector, lib.c). */

typedef unsigned int u32;
typedef unsigned short u16;
typedef unsigned char u8;

#if !defined(TABLE_LOAD) || !defined(TABLE_RAM_MAX) || !defined(TABLE_ROOM) || !defined(LD_POOL_DM) || !defined(LD_ABI) \
    || !defined(INS_GENIE_MASK) || !defined(LD_RELOC_MAX) || !defined(INS_DESC_BYTES) || !defined(MACH_GENIE_HI) || !defined(MACH_DESC3_BYTES) || !defined(MACH_REC3_LO) || !defined(MACH_WREC2) || !defined(MACH_DESC3_KNOBS) \
    || !defined(LAMP_LIB_RAM) || !defined(LAMP_LIB_BYTES) || !defined(LOU_AREA) || !defined(LD_PAD_ALIGN) || !defined(TABLE_AREA) || !defined(LD_WIDE_GTAB) || !defined(WIDE_N) \
    || !defined(LIB_AREA) || !defined(LIB_STORE) || !defined(LD_NIMPORTS) || !defined(LD_IMPORTS) \
    || !defined(LD_IMPORT_EXT) || !defined(LD_SITES) || !defined(LD_SITE_N) || !defined(LD_SITE_STRIDE) || !defined(LD_NSITES) || !defined(LD_IMPORTS_MAX)
#error "the constants are passed by the build (dnfw.waverider.cpage)"
#endif

#ifndef D_                                      /* (test/lamps3_host.c: empty) */
#define D_
#endif

u32 le32(const u8 *p);
void put_le32(u8 *p, u32 v);
extern int smp_lib_state;
extern void smp_lib_boot(void);
extern int smp_lib_lamps(void), smp_lib_lamp_entry(int i), smp_lib_lamp_of(int k);
extern u32 smp_lib_lamp_bytes(int i), smp_lib_lamp_order(int i);
extern int smp_lib_lamp_read(int i, u32 off, u32 bytes, void *buf);
extern int smp_lib_lamp_set_order(int i, u32 order);

#define TBL ((u8 *)(unsigned long)TABLE_LOAD)
#define LAMP_END (TABLE_LOAD + TABLE_RAM_MAX)
#define LAMP_MAX 32
#define LAMP_STAT_BYTES 160u
#define LAMP_STAT (LAMP_END - LAMP_MAX * LAMP_STAT_BYTES)
#define LAMP_FILE_MAX 0x20000u
#define LAMP_BUF (LAMP_STAT - LAMP_FILE_MAX)
#define ST(i) ((u8 *)(unsigned long)(LAMP_STAT + LAMP_STAT_BYTES * (u32)(i)))
_Static_assert((LAMP_BUF & 511u) == 0u, "a lamp file is read into whole, aligned sectors");
/* (2.2, Voyce: a 0.85 MB lamp) a big lamp: a file past LAMP_FILE_MAX, up to the library's store. Its first LAMP_FILE_MAX
 * bytes (piece 0) hold the header, the entry table, every entry but the last whole, and the last entry's start: a unit
 * whose record runs to the file's end, its code, patches, relocations and areas' table in piece 0 (unit_take), only its
 * constant data and its import words past it. The rest is read 64 KB at a time (a window) into the ring: the CRCs, the
 * record's sum past piece 0 and each window's word sum, as one pass; the import words kept in the ring (BIG_IMP). As
 * link.c sends the library, piece 0 is read again and patched as a small lamp's file is, and the windows past it two at a
 * time, each window held to its sum: the bytes sent are the bytes checked (dnfw.waverider.lamp BIG_MAX) */
#define LIB_CACHE ((LAMP_LIB_RAM + 4u * LD_LIB_HDR + 511u) & ~511u)
#define LAMP_BIG_MAX LIB_STORE
#define BIG_WIN 0x10000u
#define BIG_WINS (LAMP_BIG_MAX / BIG_WIN)
#define BIG_LAMPS 2u
#define BIG_BUF (LIB_CACHE + LAMP_FILE_MAX)     /* two windows: the stream's at power-on, the send's after it */
#define BIG_IMP(b) ((u8 *)(unsigned long)(BIG_BUF + 2u * BIG_WIN + 4u * LD_IMPORTS_MAX * (u32)(b)))
_Static_assert(BIG_BUF + 2u * BIG_WIN + 4u * LD_IMPORTS_MAX * BIG_LAMPS <= LAMP_LIB_RAM + LAMP_LIB_BYTES,
               "piece 0, two windows and the big lamps' imports fit the ring past the header");
_Static_assert(LAMP_FILE_MAX % BIG_WIN == 0u && LAMP_BIG_MAX % BIG_WIN == 0u, "piece 0 and the store: whole windows");
static u32 big_n D_;                            /* the big lamps read at this power-on */
static int big_lamp[BIG_LAMPS] D_;              /* each one's lamp (index) */
static u32 big_foff[BIG_LAMPS] D_;              /* its big unit's record (offset in the file) */
static u32 big_wsum[BIG_LAMPS][BIG_WINS] D_;    /* each window's word sum, as read at power-on */
/* (LAMPS STATUS op 3) the genies' records (lampgen.c), every lamp's, in the order they were read: below the file's buffer,
 * the library's room ends there */
#define LAMP_GEN_MAX 256u                       /* (2026-12-20: 128 until the store) */
#define LG_BYTES 24u
#define LAMP_GEN (LAMP_BUF - LAMP_GEN_MAX * LG_BYTES)
#define GEN(g) ((u8 *)(unsigned long)(LAMP_GEN + LG_BYTES * (u32)(g)))
#define LG_IN 0u
#define LG_OUT 1u
#define LG_NONE 0xFFu
void lg_note(u8 *g, u32 lamp, u32 entry, u32 genie, u32 state, u32 why, u32 unit);
void lg_desc(u8 *g, const u8 *d, u32 why);
u32 lg_reply(const u8 *tab, u32 n, u32 lamp, u32 first, u32 (*pool)(u32), u8 *rp, u32 r);
extern u32 lou_unit_state(u32 k);

#define LAMP_MAGIC 0x504D4C57u                  /* "WLMP" in memory */
#define LAMP_HDR 64u
#define LAMP_LIB 12u
#define LAMP_LIBS_MAX 8u
#define LAMP_ENTRY 24u
#define LAMP_ENTRIES_MAX 64u
#define KIND_UNIT 1u
#define KIND_DESC 2u                            /* (2.0 stage 3 item 3) an insert genie's description (dnfw.waverider.lampdesc) */
#define KIND_CF 3u                              /* (lamp ABI 1.2, layer B) a ColdFire module (cfmods.c, dnfw.waverider.cflamp) */
u32 cf_check(const u8 *r, u32 len);
int cf_same(const u8 *r, u32 len);
void cf_commit(const u8 *r);
u32 cf_base_key(void);
extern u32 cf_mods_in, cf_pool_used;
#define DESC_MAGIC 0x43534457u                  /* "WDSC" in memory */
#define DESC_BYTES INS_DESC_BYTES           /* (item 6) 72: the place map at 66 */
#define DESC_MAX 64u                            /* (2026-12-20: 48 until the store) */
/* (plugins.md 10.9 #6, dnfw.waverider.lampdesc MachineDesc3) a machine genie with a record map: class 3, 24 + 10 n bytes
 * and 8 a choice name */
#define CLASS_M3 3u
#define DESC3_HDR 24u
#define DESC3_KNOB 10u
#define DESC3_KNOBS MACH_DESC3_KNOBS          /* 40 (2026-12-20, docs/design/dsp-load/wide-40.md; 32 before) */
#define DESC3_CNAME 8u
#define DESC3_CHOICES 32u
#define DESC3_NAMES 64u
#define DESC3_BYTES MACH_DESC3_BYTES       /* 936 (dnfw.waverider.lampdesc BYTES3_MAX) */
_Static_assert(DESC3_BYTES == DESC3_HDR + DESC3_KNOB * DESC3_KNOBS + DESC3_CNAME * DESC3_NAMES,
               "a class 3 description: 24 + 10 x 40 + 8 x 64 bytes");
#define CLASS_WIDE 4u                      /* (2026-12-18) class 3's bytes, then the wide word (4): taken as class 3 on its slot */
#define DESC3_MAX 64u                      /* (RIFT's and 32 wide ones; 48 until 2026-12-20) */
#define DESC3_POOL 24576u                  /* every class 3 description taken, one after another (kept: the page renderer's span is the bound, 2026-12-20) */

/* a lamp's state (its status record's byte 2) */
#define LS_OK 0                                 /* accepted, every genie in */
#define LS_PART 1                               /* accepted, some genies refused (the record's mask says which) */
#define LS_READ 2                               /* the +Drive refused the read */
#define LS_FORM 3                               /* not a lamp: header, format, sizes */
#define LS_CRC 4                                /* a CRC failed (header or body) */
#define LS_BASE 5                               /* built for another base */
#define LS_BIG 6                                /* larger than the store (LAMP_BIG_MAX), a big lamp not laid out as one,
                                                   or past BIG_LAMPS */
#define LS_LIB 7                                /* a lib it needs is missing */
#define LS_UNSEEN 8                             /* past LAMP_MAX: not read */
#define LS_DUP 9                                /* a lamp with the same id is in already (earlier in LAMP ORDER) */
#define LS_ABI 10                               /* (2.0.0 only: never given since 2.1, LS_OTHER) */
#define LS_OTHER 11                             /* (2.1) an ABI lamp of another lamp ABI: for another Wishes version, skipped
                                                   quietly (no error, no notice) */
#define LS_CF 12                                /* (lamp ABI 1.2) its ColdFire part refused (the record's byte 150: why): the
                                                   lamp whole, nothing of it taken */

/* the status record (LAMP_STAT_BYTES each, lamp index order): 0 entry k (u16), 2 state, 3 genies (kind-1 entries),
 * 4 genies in, 5 libs, 6 version major, 8 minor (u16), 10 order hint, 11 0, 12 order (LAMP ORDER), 16 id (8),
 * 24 name (12), 36 base key in the file, 40 its bytes, 44 the refused entries' mask (entry j: bit j, 0..31),
 * 48 the libs, 12 bytes each (as in the file), (ABI 1.0) 144 the lamp ABI it needs (0: a keyed lamp), (lamp ABI 1.2) 148
 * 1 when it has a ColdFire part (a kind 3 entry), 149 1 when that part is in, 150 its why when refused (W_ENTRY, W_CF...:
 * the lamp LS_CF), 151 0 */
#define ST_ABI 144u
#define ST_CF 148u

u32 smp_lamps_lib D_ = 0;                       /* the library's bytes after the tables (link.c sends them too) */
u32 smp_lamps_key D_ = 0;                       /* this base's key: the tables' checksum, READY's */
u32 smp_lamps_gen D_ = 0;                       /* (lou.c plan_due) bumped as smp_lamps_build starts and ends */
u32 smp_lamps_units D_ = 0;                     /* units in the library */
int smp_lamps_n D_ = 0;                         /* lamps seen (the status records) */
u32 smp_lamps_ngen D_ = 0;                      /* (op 3) the genie records at LAMP_GEN */
/* (item 3) the insert genies' descriptions taken, as the lamp has them (csrc/inserts/genies.c reads them): the base keeps
 * no copy, so with no lamp the type is not listed */
u8 smp_lamps_desc[DESC_MAX][DESC_BYTES] D_;
u32 smp_lamps_ndesc D_ = 0;
/* (10.9 #6) the class 3 descriptions taken, as the lamp has them (csrc/msel/mgenie.c mg_desc3 hands them out); a type one
 * description, class 2 or 3 */
u8 smp_lamps_d3pool[DESC3_POOL] D_;            /* (exported: the rift step puts a description in as desc_take does) */
u16 smp_lamps_d3at[DESC3_MAX] D_;             /* description k at smp_lamps_d3pool + smp_lamps_d3at[k] */
static u32 d3_used D_ = 0;
u32 smp_lamps_ndesc3 D_ = 0;

/* (2026-12-18) the wide machines' runtime slots: type byte WIDE_FIRST + k is machine smp_wide[k] (WIDE_BIT | owner << 9 |
 * machine; 0: free). Given in the order the lamps are read at power-on, the same until the next one; smp_wide_gen counts
 * the builds (csrc/wishes/wide.c resolves the sounds again). smp_wide_d3[k]: its description at smp_lamps_d3pool, + 1 */
#define WIDE_BIT 0x80000000u
#define WIDE_OWNER_LO 0x2000u                  /* (registry/lamps.txt) lamps' owners; a firmware's numbers are never a lamp's */
#define WIDE_OWNER_HI 0x3F7Fu
_Static_assert(WIDE_FIRST >= 64u && WIDE_FIRST + WIDE_N <= 128u, "a slot is a positive type byte no built-in machine has");
u32 smp_wide[WIDE_N] D_;
u32 smp_wide_n D_ = 0, smp_wide_gen D_ = 0;
u16 smp_wide_d3[WIDE_N] D_;                     /* (exported: the widesel step) */

u32 smp_wide_word(u32 type)                    /* type byte TYPE's wide machine (WIDE_BIT | owner << 9 | machine), or 0 */
{
    return type - WIDE_FIRST < smp_wide_n ? smp_wide[type - WIDE_FIRST] : 0u;
}

u32 smp_wide_slot(u32 word)                    /* the wide machine WORD's type byte, or 0: no lamp that is in has it */
{
    for (u32 k = 0; k < smp_wide_n; k++)
        if (smp_wide[k] == word)
            return WIDE_FIRST + k;
    return 0;
}

static int wide_ok(u32 word)
{
    u32 owner = (word & ~WIDE_BIT) >> 9;
    return (word & WIDE_BIT) && owner >= WIDE_OWNER_LO && owner <= WIDE_OWNER_HI;
}

static u32 wide_join(u32 word)                 /* WORD's slot, a new one when it has none; 0: all WIDE_N taken */
{
    u32 t = smp_wide_slot(word);
    if (t || smp_wide_n >= WIDE_N)
        return t;
    smp_wide[smp_wide_n] = word;
    return WIDE_FIRST + smp_wide_n++;
}

const u8 *smp_lamps_d3(u32 type)               /* type TYPE's class 3 description, or 0 (mgenie.c mg_desc3, lou.c) */
{
    if (type >= WIDE_FIRST)
        return type < WIDE_FIRST + WIDE_N && smp_wide_d3[type - WIDE_FIRST]
               ? smp_lamps_d3pool + smp_wide_d3[type - WIDE_FIRST] - 1u : 0;
    for (u32 k = 0; k < smp_lamps_ndesc3; k++)
        if (smp_lamps_d3pool[smp_lamps_d3at[k] + 5u] == type)
            return smp_lamps_d3pool + smp_lamps_d3at[k];
    return 0;
}

static const u32 crc_nib[16] = {
    0x00000000u, 0x1DB71064u, 0x3B6E20C8u, 0x26D930ACu, 0x76DC4190u, 0x6B6B51F4u, 0x4DB26158u, 0x5005713Cu,
    0xEDB88320u, 0xF00F9344u, 0xD6D6A3E8u, 0xCB61B38Cu, 0x9B64C2B0u, 0x86D3D2D4u, 0xA00AE278u, 0xBDBDF21Cu};

static u32 crc32_on(u32 crc, const u8 *p, u32 n)   /* zlib's crc32(p, crc): CRC-32 on from CRC, a nibble at a time */
{
    u32 c = ~crc;
    for (u32 k = 0; k < n; k++) {
        c ^= p[k];
        c = (c >> 4) ^ crc_nib[c & 15u];
        c = (c >> 4) ^ crc_nib[c & 15u];
    }
    return ~c;
}

static u32 crc32(const u8 *p, u32 n) { return crc32_on(0u, p, n); }   /* CRC-32 (zlib's) */

static u16 le16(const u8 *p) { return (u16)(p[0] | p[1] << 8); }

/* (2.0.1, the User's choice) the newest lamp of an id replaces the older. lib.c's END of a lamp, entry K, once its
 * index sector is written: its first sector read into F (lib.c's LSTAGE, free after the last chunk's write); when it
 * starts a lamp ('WLMP' and its header's CRC-32 at +52), every OTHER lamp entry whose first sector holds 'WLMP', the
 * same id (+8, 8 bytes) and (2.1) the same lamp ABI word (+40; 0 a keyed lamp's) is deleted exactly as DELETE (22) deletes
 * it. A lamp of the id for another lamp ABI stays: another slot's Wishes needs it (the User, 2026-12-25). The new entry is complete first, the old ones go
 * after: a power cut between them leaves both, which power-on holds to one id, one lamp (LS_DUP, as for duplicates an
 * older firmware left). A read that fails deletes nothing it would have decided. The lamp list is in entry order and a
 * delete takes its index out (lib.c used_all): the walk goes down, so the indices below N keep their lamps. The id and
 * the magic are compared as they lie in memory (the magic 'WLMP' read big-endian). Small on purpose: in the hot text's
 * padding (cpage.HOT), as 2.0.0's .text had 58 bytes before .rodata's window */
extern int smp_lib_delete(int k);
void smp_lamp_replace(int k, u8 *f)
{
    const u32 *w = (const u32 *)f;
    int n = smp_lib_lamps(), i = smp_lib_lamp_of(k);
    if (i < 0 || smp_lib_lamp_read(i, 0, 512u, f) || crc32(f, 52u) != le32(f + 52) || w[0] != 0x574C4D50u)
        return;
    u32 a = w[2], b = w[3], c = w[10];
    while (n-- > 0)
        if (n != i && !smp_lib_lamp_read(n, 0, 512u, f) && w[0] == 0x574C4D50u && w[2] == a && w[3] == b && w[10] == c)
            smp_lib_delete(smp_lib_lamp_entry(n));
}

static void copy(u8 *d, const u8 *s, u32 n)
{
    for (u32 k = 0; k < n; k++)
        d[k] = s[k];
}

/* the library being made. (2026-12-20, plugins.md 3.7) It has its own store in the DSP's pool (LIB_AREA, LIB_STORE bytes);
 * the ColdFire keeps no copy of its body: each unit's source is noted (u_*) and smp_lamps_lib_get rebuilds any piece of it
 * from the lamp's file as link.c sends it (K_LIB). Only the header is kept, at the ring's start (LAMP_LIB_RAM) */
static u32 lib_room D_, lib_used D_, lib_sum D_, lib_ddr D_;   /* lib_ddr: the body's offset in the DSP's pool */
static int lib_lamp D_ = -1;                    /* the lamp lamp_one reads now (its index), for unit_take's note */
static u8 u_lamp[LD_MAX_UNITS] D_;              /* unit k: its lamp (index), */
static u8 u_slot[LD_MAX_UNITS] D_;              /* its wide slot (0: not a wide machine), */
static u32 u_foff[LD_MAX_UNITS] D_;             /* its record's offset in the lamp's file, */
static u32 u_len[LD_MAX_UNITS] D_;              /* the record's bytes, */
static u32 u_at[LD_MAX_UNITS] D_;               /* its place in the body (after its pad), */
static u32 u_adr[LD_MAX_UNITS] D_;              /* (wide) its JUMP's address */
static u16 u_ni[LD_MAX_UNITS] D_;               /* (ABI 1.0) its import words after the record (an entry of version 3), */
static u8 u_abi[LD_MAX_UNITS] D_;               /* 1: an ABI unit (abi_resolve again as the body is copied) */
/* (load on use) the units in, in library order (the DSP's unit index k): each one's genie word (its header's word 1) and
 * code words. csrc/sampler/lou.c plans the pool's copies with them */
u32 smp_lamps_umach[LD_MAX_UNITS] D_;
u32 smp_lamps_ucode[LD_MAX_UNITS] D_;
/* (plugins.md 10.9) each unit's areas for lou.c, a word each (dnfw.waverider.lou.area_word): its room in words, log2 of
 * its alignment, its fallback (L1 -> L2, L2 -> DDR), its kind; 0 no area j */
u32 smp_lamps_uarea[LD_MAX_UNITS][LD_AREA_MAX] D_;
u16 smp_lamps_ukey[LD_MAX_UNITS][LD_AREA_MAX] D_;    /* (10.9) each area's F_SHARED key, 0: its own room */

/* (item 4) of the NP patches at PAT, the one that writes byte A (its mask's byte there 0; ABI 1.0: other patches of A's
 * word may write its other bytes, as two neighbouring sites' do, the DSP applying and taking back each patch alone):
 * that byte of its value, else 0 (none, or two write it) */
static const u8 *patch_byte(const u8 *pat, u32 np, u32 a)
{
    const u8 *hit = 0;
    u32 seen = 0;
    for (u32 j = 0; j < np; j++) {
        if (le32(pat + 12u * j) != (a & ~3u) || ((le32(pat + 12u * j + 4u) >> (8u * (a & 3u))) & 0xFFu))
            continue;
        seen++;
        hit = pat + 12u * j + 8u + (a & 3u);
    }
    return seen == 1u ? hit : 0;
}

/* (item 4) the lamp's record R (N code words, P patches, NR relocations after them; linked at PLACE) -> each relocation's
 * 24-bit address (dnfw.waverider.reloc: bytes 4, 5, 2 of its 48-bit instruction, in the code or in the bytes its patches
 * write) checked to be inside the unit at its link place, the relocations rising, each at least 6 bytes after the last
 * (one 48-bit instruction each: no byte two relocations touch, without a list of them); 0, or 1 refused. (load on
 * use) nothing moves here: wr_ld moves the unit to its L2 place when a slot needs it, with the same checks */
/* (plugins.md 10.9, dnfw.waverider.reloc parse_areas) the record's areas: header word 7 = A | W << 8, W words after the
 * NR relocations (A pairs, then the const areas' bytes, each padded to a word), LEN its bytes -> each area's room in
 * TOTAL (a voice's stride x VOICES for a per-voice one), *NA their count; 0, or 1 refused */
static int areas_check(const u8 *r, u32 len, u32 n, u32 p, u32 nr, u32 *total, u32 *aw, u16 *ak, u32 *na)
{
    u32 w7 = le32(r + 28u), a = w7 & 0xFFu, nw = w7 >> 8;
    u32 at = 4u * (LD_UNIT_HDR + n + 3u * p + nr);
    if (a > LD_AREA_MAX || nw < 2u * a || nw > (len - at) / 4u || len != at + 4u * nw)
        return 1;
    u32 data = at + 8u * a;
    for (u32 j = 0; j < a; j++) {
        u32 w0 = le32(r + at + 8u * j), size = le32(r + at + 8u * j + 4u);
        u32 kind = w0 >> LD_KIND_SHIFT, fl = (w0 >> LD_FLAGS_SHIFT) & 0xFFu, al = (w0 >> LD_ALIGN_SHIFT) & 0xFu;
        u32 key = w0 & LD_KEY_MASK;
        if (kind < LD_A_L2 || kind > LD_A_CONST || (fl & ~LD_F_ALL)
            || ((fl & LD_F_FALLBACK) && kind != LD_A_L2 && kind != LD_A_L1) || (kind == LD_A_CONST && fl)
            || !key != !(fl & LD_F_SHARED) || ((fl & LD_F_SHARED) && !(fl & LD_F_NOZERO))
            || al < LD_ALIGN_LOG_MIN || al > LD_ALIGN_LOG_MAX || size == 0u || size > LD_AREA_SPAN)
            return 1;
        for (u32 i = 0; i < j; i++)             /* one key once in a unit */
            if (key && ak[i] == key)
                return 1;
        ak[j] = (u16)key;
        u32 st = (size + (1u << al) - 1u) & ~((1u << al) - 1u);
        u32 t = (fl & LD_F_PERVOICE) ? st * LD_VOICES : st;
        if (t > LD_AREA_SPAN)
            return 1;
        total[j] = t;
        aw[j] = t >> 2 | al << LOU_AW_ALIGN_SHIFT | ((fl & LD_F_FALLBACK) ? LOU_AW_FALLBACK : 0u)
                | kind << LOU_AW_KIND_SHIFT;
        if (kind == LD_A_CONST) {
            if (size > len - data)
                return 1;
            data += (size + 3u) & ~3u;
        }
    }
    *na = a;
    return data != len;
}

static int reloc_check(const u8 *r, u32 n, u32 p, u32 nr, u32 place, const u32 *total, u32 na)
{
    static const u8 fld[3] = {4u, 5u, 2u};
    u32 code_at = 4u * LD_UNIT_HDR, pat_at = 4u * (LD_UNIT_HDR + n);
    u32 lo = LD_VISA_SW + (place - LD_VISA_DM) / 2u;
    u32 last = 0;
    for (u32 k = 0; k < nr; k++) {
        u32 w = le32(r + pat_at + 12u * p + 4u * k), sp[3];
        u32 key = (w & LD_DATA_BIT) ? (w & LD_OFF_MASK) : w;
        if (k && (key < last || key - last < 6u))   /* rising, an instruction's 6 bytes apart at least */
            return 1;
        last = key;
        if (w & LD_DATA_BIT) {                  /* (10.9) a reference into area j: the instruction's low 32 bits */
            u32 j = (w >> LD_AREA_SHIFT) & 3u, off = w & LD_OFF_MASK;
            if (j >= na || (off & 1u) || off + 6u > 4u * n)
                return 1;
            const u8 *x = r + code_at + off;
            u32 v = (u32)x[4] | (u32)x[5] << 8 | (u32)x[2] << 16 | (u32)x[3] << 24;
            u32 link = LD_AREA_LINK0 + (j << 24);
            if (v < link || v - link >= total[j])
                return 1;
            continue;
        }
        for (u32 i = 0; i < 3u; i++) {
            if (w < 4u * n) {                   /* an instruction of the code, by its byte offset */
                if ((w & 1u) || w + 6u > 4u * n)
                    return 1;
                sp[i] = code_at + w + fld[i];
            } else {                            /* a JUMP a patch writes, by its DM address */
                const u8 *b = patch_byte(r + pat_at, p, w + fld[i]);
                if (!b)
                    return 1;
                sp[i] = (u32)(b - r);
            }
        }
        u32 v = (u32)r[sp[0]] | (u32)r[sp[1]] << 8 | (u32)r[sp[2]] << 16;
        if (v + 1u < lo || v > lo + 2u * n)     /* an address of the unit's own, at its link place */
            return 1;
    }
    return 0;
}

/* (LAMPS STATUS op 3, lampgen.c) why a genie is refused: its entry (outside the file, its CRC), its unit record (the
 * entry's version, magic, sizes, code sum, link place), a relocation, a machine an earlier unit has, no room left in the
 * library (bytes or units); its description: one that does not check, one of a type an earlier description has */
#define W_ENTRY 1
#define W_RECORD 2
#define W_RELOC 3
#define W_DUP 4
#define W_ROOM 5
#define W_DESC 6
#define W_DESC_DUP 7
#define W_WIDE 8                                /* (2026-12-18) WIDE_N wide machines are in: no runtime slot left */
#define W_IMPORT 9                              /* (ABI 1.0) an import or a site that does not resolve (abi_resolve) */
#define W_CF 10u                                /* (lamp ABI 1.2) the ColdFire part: its record (cfmods.c), */
#define W_CF_KEY 11u                            /* ... another build's, */
#define W_CF_ROOM 12u                           /* ... no room left in the pool, */
#define W_CF_DUP 13u                            /* ... a hook an earlier lamp took */

/* (2026-12-18) a wide unit's way into the dispatch: ONE entry of the walk's table, its slot's JUMP (6 bytes: 3E 06 hh 00 ll
 * mm, the unit's address hh mm ll) at LD_WIDE_GTAB + 6 (slot - WIDE_FIRST). The lamp's record is built for slot WIDE_FIRST.
 * The JUMP at A to ADR as the record's two patches (address, mask, value; loader.patches: only the address's bytes change) */
static void wide_patch(u32 a, u32 adr, u32 *w)
{
    u32 v[6] = {0xFFu, 0xFFu, adr >> 16 & 0xFFu, 0xFFu, adr & 0xFFu, adr >> 8 & 0xFFu};
    for (u32 j = 0; j < 2u; j++) {
        u32 at = (a & ~3u) + 4u * j, mask = 0, val = 0;
        for (u32 b = 0; b < 4u; b++) {
            u32 k = at + b - a;                 /* this byte's place in the JUMP, past 5: none of it */
            if (k == 2u || k == 4u || k == 5u)
                val |= v[k] << (8u * b);
            else
                mask |= 0xFFu << (8u * b);
        }
        w[3u * j] = at;
        w[3u * j + 1u] = mask;
        w[3u * j + 2u] = val;
    }
}

/* the wide record R (checked: reloc_check) has exactly slot WIDE_FIRST's two patches and their one relocation, its last:
 * 0, the JUMP's address in *ADR; 1 refused */
static int wide_record_bad(const u8 *r, u32 n, u32 p, u32 nr, u32 *adr)
{
    const u8 *pat = r + 4u * (LD_UNIT_HDR + n);
    u32 w[6];
    if (p != 2u || nr == 0u || le32(pat + 24u + 4u * (nr - 1u)) != LD_WIDE_GTAB
        || (nr > 1u && !(le32(pat + 24u + 4u * (nr - 2u)) & LD_DATA_BIT) && le32(pat + 24u + 4u * (nr - 2u)) >= 4u * n))
        return 1;
    const u8 *h = patch_byte(pat, 2u, LD_WIDE_GTAB + 2u), *l = patch_byte(pat, 2u, LD_WIDE_GTAB + 4u);
    const u8 *m = patch_byte(pat, 2u, LD_WIDE_GTAB + 5u);
    if (!h || !l || !m)
        return 1;
    *adr = (u32)*h << 16 | (u32)*m << 8 | *l;
    wide_patch(LD_WIDE_GTAB, *adr, w);
    for (u32 k = 0; k < 6u; k++)
        if (le32(pat + 4u * k) != w[k])
            return 1;
    return 0;
}

/* (ABI 1.0) the imports' and sites' tables of this base (dnfw.waverider.abirec.build_tables) */
static const u32 imp_adr[LD_NIMPORTS] = LD_IMPORTS;     /* each import's address: a routine's sw, a block's base */
static const u32 imp_ext[LD_NIMPORTS] = LD_IMPORT_EXT;  /* a block's bytes (a reference's offset below), 0 a routine */
static const u32 site_dm[LD_NSITES] = LD_SITES;        /* each site kind's first DM address ... */
static const u32 site_n[LD_NSITES] = LD_SITE_N;        /* ... and its entry count (two arrays: no 8-byte stride) */
static const u8 site_stride[LD_NSITES] = LD_SITE_STRIDE;    /* 6 a JUMP, 4 a word */
#define SITE_END (LD_SITE_LINK + ((u32)LD_NSITES << LD_SITE_KIND_SHIFT))

static u32 rkey(u32 w) { return (w & LD_DATA_BIT) ? (w & LD_OFF_MASK) : w; }

/* a site's link L -> its DM address here; 0: no such site (WORD: a lookup word's, else a JUMP's) */
static u32 site_real(u32 l, int word)
{
    if (l < LD_SITE_LINK || l >= SITE_END)
        return 0;
    u32 kind = (l - LD_SITE_LINK) >> LD_SITE_KIND_SHIFT, off = (l - LD_SITE_LINK) & ((1u << LD_SITE_KIND_SHIFT) - 1u);
    u32 st = site_stride[kind], ls = st == 4u ? 4u : 8u;
    if ((st == 4u) != (word != 0) || off % ls || off / ls >= site_n[kind])
        return 0;
    return site_dm[kind] + st * (off / ls);
}

/* the ABI unit R (LEN bytes: the record, its import words not counted), IMP its NI import words -> 0 resolved in place
 * (this base's addresses in its code, its sites' patches and relocations, its code sum again), 1 refused: nothing is
 * followed that does not check, and a refused record is never taken (unit_take) */
static int abi_resolve(u8 *r, u32 len, const u8 *imp, u32 ni)
{
    static const u8 f24[3] = {4u, 5u, 2u}, f32[4] = {4u, 5u, 2u, 3u};
    if (len < 4u * LD_UNIT_HDR || ni > LD_IMPORTS_MAX)
        return 1;
    u32 n = le32(r + 12), p = le32(r + 16), nr = le32(r + 24), s = 0;
    if (n == 0u || n > LD_POOL_BYTES / 4u || p > LD_MAX_PATCHES || nr > LD_RELOC_MAX
        || 4u * (LD_UNIT_HDR + n + 3u * p + nr) > len)
        return 1;
    u8 *code = r + 4u * LD_UNIT_HDR, *pat = code + 4u * n, *rel = pat + 12u * p;
    for (u32 k = 0; k < n; k++)
        s += le32(code + 4u * k);
    if (s != le32(r + 20))                      /* the linked code's sum, as the lamp was made */
        return 1;
    for (u32 j = 0; j < p; j++) {               /* a lookup word's site: its patch's address */
        u32 a = le32(pat + 12u * j);
        if (a >= LD_SITE_LINK && a < SITE_END + 8u && !le32(pat + 12u * j + 4u)) {
            u32 x = site_real(a, 1);
            if (!x)
                return 1;
            put_le32(pat + 12u * j, x);
        }
    }
    for (u32 k = 0; k < nr; k++) {              /* a JUMP's site: its two patches and its relocation */
        u32 l = le32(rel + 4u * k), x, w[6], j0 = p, j1 = p;
        if ((l & LD_DATA_BIT) || l < LD_SITE_LINK || l >= SITE_END)
            continue;
        x = site_real(l, 0);
        const u8 *h = patch_byte(pat, p, l + 2u), *lo = patch_byte(pat, p, l + 4u), *m = patch_byte(pat, p, l + 5u);
        if (!x || !h || !lo || !m)
            return 1;
        u32 adr = (u32)*h << 16 | (u32)*m << 8 | *lo;
        wide_patch(l, adr, w);
        for (u32 j = 0; j < p; j++) {           /* its two patches: exactly the JUMP's (the link is on a word) */
            u32 a = le32(pat + 12u * j);
            if (a == w[0])
                j0 = j0 == p ? j : p + 1u;
            else if (a == w[3])
                j1 = j1 == p ? j : p + 1u;
        }
        if (j0 >= p || j1 >= p || le32(pat + 12u * j0 + 4u) != w[1] || le32(pat + 12u * j0 + 8u) != w[2]
            || le32(pat + 12u * j1 + 4u) != w[4] || le32(pat + 12u * j1 + 8u) != w[5])
            return 1;
        wide_patch(x, adr, w);
        for (u32 i = 0; i < 3u; i++)
            put_le32(pat + 12u * j0 + 4u * i, w[i]), put_le32(pat + 12u * j1 + 4u * i, w[3u + i]);
        put_le32(rel + 4u * k, x);
    }
    for (u32 j = 0; j < p; j++)                 /* no patch left in the window: each site one of the record's */
        if (le32(pat + 12u * j) >= LD_SITE_LINK && le32(pat + 12u * j) < SITE_END + 8u)
            return 1;
    for (u32 k = 1; k < nr; k++) {              /* the relocations rising again (a site's address is not its link) */
        u32 w = le32(rel + 4u * k), i = k;
        while (i && rkey(le32(rel + 4u * (i - 1u))) > rkey(w)) {
            put_le32(rel + 4u * i, le32(rel + 4u * (i - 1u)));
            i--;
        }
        put_le32(rel + 4u * i, w);
    }
    u32 q = 0, last = 0;
    for (u32 t = 0; t < ni; t++) {              /* the imports: rising, each alone on its instruction */
        u32 iw = le32(imp + 4u * t), i = (iw >> LD_IMP_IDX_SHIFT) & LD_IMP_IDX_MAX, at = iw & LD_IMP_OFF_MASK;
        u32 data = iw >> 31, v = 0;
        if (i >= LD_NIMPORTS || data != (imp_ext[i] != 0u) || (at & 1u) || at + 6u > 4u * n || (t && at < last + 6u))
            return 1;
        last = at;
        while (q < nr && rkey(le32(rel + 4u * q)) + 6u <= at)
            q++;                                /* (the relocations rise: the first one that may touch AT) */
        if (q < nr && rkey(le32(rel + 4u * q)) < at + 6u && rkey(le32(rel + 4u * q)) < 4u * n)
            return 1;
        u8 *x = code + at;
        if (data) {
            for (u32 b = 0; b < 4u; b++)
                v |= (u32)x[f32[b]] << (8u * b);
            u32 link = LD_DATA_LINK + (i << LD_DATA_SHIFT);
            if (v < link || v - link >= imp_ext[i])
                return 1;
            v = imp_adr[i] + (v - link);
            for (u32 b = 0; b < 4u; b++)
                x[f32[b]] = (u8)(v >> (8u * b));
        } else {
            for (u32 b = 0; b < 3u; b++)
                v |= (u32)x[f24[b]] << (8u * b);
            if (v != LD_CODE_LINK + i)
                return 1;
            for (u32 b = 0; b < 3u; b++)
                x[f24[b]] = (u8)(imp_adr[i] >> (8u * b));
        }
    }
    s = 0;
    for (u32 k = 0; k < n; k++)
        s += le32(code + 4u * k);
    put_le32(r + 20, s);
    return 0;
}

/* entry E's unit record (R, LEN bytes, word aligned; VERSION the entry's) -> 0 taken into the library, else why (W_*).
 * (format 3, load on use) taken whole, its relocations kept; its header on LD_PAD_ALIGN bytes in DDR (MDMA1's bursts):
 * zero words before it, counted in the room and the sum. (ABI 1.0) ABI: the lamp is an ABI lamp, its units version 3
 * (NI import words after the record, resolved here first: abi_resolve, in the lamp's buffer); a keyed lamp's version 2.
 * (2.2, a big lamp's last unit) only its first HAVE bytes are in the buffer: its code, patches, relocations and areas'
 * table must lie there (else W_RECORD), the import words are at IMP (0: after the record) and TAIL is the sum of the
 * record's words past HAVE (the stream's) */
static int unit_take(u8 *r, u32 len, u32 have, const u8 *imp, u32 tail, u32 version, u32 ni, int abi)
{
    if (version != (abi ? LD_UNIT_ENTRY_ABI : LD_UNIT_ENTRY_VERSION) || len < 4u * LD_UNIT_HDR || (len & 3u)
        || le32(r) != LD_UNIT_MAGIC || (!abi && ni) || ni > LD_IMPORTS_MAX || 4u * ni > len - 4u * LD_UNIT_HDR)
        return W_RECORD;
    len -= 4u * ni;
    have = have < len ? have : len;             /* (a small lamp's unit: all of it) */
    if (have < 4u * LD_UNIT_HDR || (have & 3u))
        return W_RECORD;
    if (abi && abi_resolve(r, have, imp ? imp : r + len, ni))   /* (its code and patches in the buffer, or refused) */
        return W_IMPORT;
    u32 mach = le32(r + 4), place = le32(r + 8), n = le32(r + 12), p = le32(r + 16), sum = le32(r + 20);
    u32 nr = le32(r + 24), na_w = le32(r + 28) & 0xFFu, total[LD_AREA_MAX], aw[LD_AREA_MAX], na = 0;
    u16 ak[LD_AREA_MAX];
    for (u32 j = 0; j < LD_AREA_MAX; j++)       /* (one by one: an initialiser of both is a memset call) */
        aw[j] = 0, ak[j] = 0;
    if (n == 0u || n > LD_POOL_BYTES / 4u || p > LD_MAX_PATCHES || nr > LD_RELOC_MAX
        || 4u * (LD_UNIT_HDR + n + 3u * p + nr) > len || na_w > LD_AREA_MAX
        || 4u * (LD_UNIT_HDR + n + 3u * p + nr) + 8u * na_w > have      /* (a small lamp's: areas_check's own bound) */
        || areas_check(r, len, n, p, nr, total, aw, ak, &na))
        return W_RECORD;
    u32 off = place - LD_POOL_DM;               /* the link place, as an offset from the pool: never a signed address */
    if ((place & 3u) || off >= LD_POOL_BYTES || 4u * n > LD_POOL_BYTES - off)
        return W_RECORD;
    u32 s = 0, pad = (0u - (lib_ddr + lib_used)) & (LD_PAD_ALIGN - 1u);
    for (u32 k = 0; k < n; k++)
        s += le32(r + 4u * (LD_UNIT_HDR + k));
    if (s != sum)
        return W_RECORD;
    if (smp_lamps_units >= LD_MAX_UNITS || lib_used > lib_room || pad + len > lib_room - lib_used)
        return W_ROOM;
    u32 wide = mach & WIDE_BIT ? mach : 0u, slot = 0, adr = 0;
    if (wide) {                                 /* (2026-12-18) its slot's genie word; a new slot only once it is taken */
        if (!wide_ok(wide))
            return W_RECORD;
        slot = smp_wide_slot(wide);
        if (!slot && smp_wide_n >= WIDE_N)
            return W_WIDE;
        mach = LOU_MACH_ID + (slot ? slot : WIDE_FIRST + smp_wide_n);
    } else if ((mach & LOU_ID_MASK) - LOU_MACH_ID - WIDE_FIRST < WIDE_N)
        return W_RECORD;                        /* a slot is given here alone */
    for (u32 u = 0; u < smp_lamps_units; u++)   /* a machine an earlier unit has */
        if (smp_lamps_umach[u] == mach)
            return W_DUP;
    if (reloc_check(r, n, p, nr, place, total, na) || (wide && wide_record_bad(r, n, p, nr, &adr)))
        return W_RELOC;
    if (wide)
        slot = wide_join(wide);
    u32 k0 = smp_lamps_units;
    u_lamp[k0] = (u8)lib_lamp;
    u_slot[k0] = (u8)slot;
    u_foff[k0] = (u32)(r - (const u8 *)LAMP_BUF);
    u_len[k0] = len;
    u_at[k0] = lib_used + pad;
    u_adr[k0] = adr;
    u_ni[k0] = (u16)ni;
    u_abi[k0] = (u8)abi;
    for (u32 k = 0; k < have; k += 4u)          /* the record's sum as the library has it (the pad's zeros add nothing) */
        lib_sum += le32(r + k);
    lib_sum += tail;                            /* (a big lamp's last unit: its words past piece 0, summed as they were read) */
    if (wide) {                                 /* the library's record: the slot's word, its JUMP, the JUMP's relocation */
        u32 a = LD_WIDE_GTAB + 6u * (slot - WIDE_FIRST), w[6];
        const u8 *pat = r + 4u * (LD_UNIT_HDR + n);
        wide_patch(a, adr, w);
        lib_sum += mach - le32(r + 4u);
        for (u32 k = 0; k < 6u; k++)
            lib_sum += w[k] - le32(pat + 4u * k);
        lib_sum += a - le32(pat + 24u + 4u * (nr - 1u));
    }
    smp_lamps_umach[smp_lamps_units] = mach;
    smp_lamps_ucode[smp_lamps_units] = n;
    for (u32 j = 0; j < LD_AREA_MAX; j++)
        smp_lamps_uarea[smp_lamps_units][j] = aw[j], smp_lamps_ukey[smp_lamps_units][j] = ak[j];
    lib_used += pad + len;
    smp_lamps_units++;
    return 0;
}
/* (item 3) entry E's description (D, LEN bytes) -> 0 taken, else why (W_DESC, W_DESC_DUP): its size, magic, class (1 an insert), a type this
 * base runs as an insert genie (INS_GENIE_MASK), a type an earlier description has, masks of 6 bits, the switches' and
 * the swaps' values, its texts ended by zeros, (item 6) a place map that is a permutation of 0..5 (dnfw.waverider.lampdesc.parse refuses the same);
 * (item 7) or a machine's, class 2 (mach_desc_bad). One description a class and type */
static int text_ok(const u8 *s, u32 n)          /* ASCII, then only zeros, and a zero at the end or within N */
{
    u32 k = 0;
    while (k < n && s[k])
        if (s[k++] >= 0x80u)
            return 0;
    for (u32 z = k; z < n; z++)
        if (s[z])
            return 0;
    return 1;
}
/* (item 7) a machine's (class 2, dnfw.waverider.lampdesc MachineDesc): a type the base keeps for machine genies
 * (MACH_GENIE_HI: bit t - 32; (2.0 stage 2) MACH_GENIE_LO: a stock-range type a lamp brings, MACHINEDRUM 5), one page, its texts ended by zeros (the name and the short name not empty), the defaults
 * knobs, the icon 7 bits a row -> 0 well formed */
static int mach_desc_bad(const u8 *d)
{
    int kept = d[5] < 32u ? (int)(MACH_GENIE_LO >> d[5] & 1u) : d[5] < 64u && (MACH_GENIE_HI >> (d[5] - 32u) & 1u);
    if (!kept || d[6] != 1u || d[7] || !d[8] || !d[65]
        || !text_ok(d + 8, 4u) || d[11] || !text_ok(d + 65, 7u) || d[71])
        return 1;
    for (u32 k = 0; k < 8u; k++)
        if (!text_ok(d + 12u + 5u * k, 5u) || d[12u + 5u * k + 4u] || d[52u + k] > 127u)
            return 1;
    for (u32 r = 0; r < 5u; r++)
        if (d[60u + r] >= 0x80u)
            return 1;
    return 0;
}
/* (10.9 #6) a class 3 description of LEN bytes -> 0 well formed: a type kept for machine genies (as class 2's), pages =
 * ceil(n / 8), n 1..40 (1..5 pages), its texts ended by zeros (the name, the short name and every label not empty), the icon 7 bits a
 * row, the defaults knobs, each record one a machine track stores (MACH_REC3_LO: bit r - 208 for 208..239, MACH_REC3_HI:
 * bit r - 240 for 240..262; dnfw.waverider.lampdesc MACHINE_RECORDS; a wide machine's (class 4) its own 40: MACH_WREC0..2, bit
 * r - 206 from 206, lampdesc WIDE_RECORDS) and named once, each top 0..127, each choice count
 * 0 or 2..32, 64 names at most, the size 24 + 10 n + 8 x the names, and every name 1..7 characters ended by zeros */
static const u32 wrec[3] = {MACH_WREC0, MACH_WREC1, MACH_WREC2};

static int knob3_bad(const u8 *d, u32 k, int wide)
{
    const u8 *kn = d + DESC3_HDR + DESC3_KNOB * k;
    u32 rec = (u32)kn[6] | (u32)kn[7] << 8;
    int ok = wide ? rec >= 206u && rec < 302u && (wrec[(rec - 206u) >> 5] >> ((rec - 206u) & 31u) & 1u)
                  : (rec >= 208u && rec < 240u && (MACH_REC3_LO >> (rec - 208u) & 1u))
                    || (rec >= 240u && rec < 272u && (MACH_REC3_HI >> (rec - 240u) & 1u));
    if (!kn[0] || !text_ok(kn, 5u) || kn[4] || kn[5] > 127u || !ok || kn[8] > 127u || kn[9] == 1u
        || kn[9] > DESC3_CHOICES)
        return 1;
    for (u32 j = 0; j < k; j++) {
        const u8 *o = d + DESC3_HDR + DESC3_KNOB * j;
        if (o[6] == kn[6] && o[7] == kn[7])
            return 1;
    }
    return 0;
}

static int desc3_bad(const u8 *d, u32 len, int wide)  /* (2026-12-18) WIDE: a class 4's, its type WIDE_FIRST in the file */
{
    u32 n = d[7], names = 0;
    int kept = wide ? d[5] == WIDE_FIRST : d[5] < 32u ? (int)(MACH_GENIE_LO >> d[5] & 1u) : d[5] < 64u && (MACH_GENIE_HI >> (d[5] - 32u) & 1u);
    if (!kept || n == 0u || n > DESC3_KNOBS || d[6] != (n + 7u) / 8u || len < DESC3_HDR + DESC3_KNOB * n
        || !d[8] || !text_ok(d + 8, 7u) || d[14] || !d[15] || !text_ok(d + 15, 4u) || d[18])
        return 1;
    for (u32 r = 0; r < 5u; r++)
        if (d[19u + r] >= 0x80u)
            return 1;
    for (u32 k = 0; k < n; k++) {
        if (knob3_bad(d, k, wide))
            return 1;
        names += d[DESC3_HDR + DESC3_KNOB * k + 9u];
    }
    if (names > DESC3_NAMES || len != DESC3_HDR + DESC3_KNOB * n + DESC3_CNAME * names)
        return 1;
    for (const u8 *nm = d + DESC3_HDR + DESC3_KNOB * n; nm < d + len; nm += DESC3_CNAME)
        if (!nm[0] || !text_ok(nm, DESC3_CNAME) || nm[DESC3_CNAME - 1u])
            return 1;
    return 0;
}

static int type_described(u32 type)             /* a machine description (class 2 or 3) of TYPE taken already */
{
    for (u32 k = 0; k < smp_lamps_ndesc; k++)
        if (smp_lamps_desc[k][4] == 2u && smp_lamps_desc[k][5] == type)
            return 1;
    return smp_lamps_d3(type) != 0;
}

static int desc_take(const u8 *d, u32 len)
{
    if (len >= DESC3_HDR && le32(d) == DESC_MAGIC && (d[4] == CLASS_M3 || d[4] == CLASS_WIDE)) {   /* (10.9 #6) a record map */
        u32 type = d[5], word = 0;
        int wide = d[4] == CLASS_WIDE;
        if (wide) {                             /* (2026-12-18) class 3's bytes, then the machine's number */
            len -= 4u;
            if (len < DESC3_HDR || (len & 1u))
                return W_DESC;
            const u8 *e = d + len;              /* (a description of an odd number of names is on 2 bytes) */
            word = (u32)e[0] | (u32)e[1] << 8 | (u32)e[2] << 16 | (u32)e[3] << 24;
            if (!wide_ok(word))
                return W_DESC;
        }
        if (len > DESC3_BYTES || smp_lamps_ndesc3 >= DESC3_MAX || len > DESC3_POOL - d3_used || desc3_bad(d, len, wide))
            return W_DESC;
        if (wide) {
            type = smp_wide_slot(word);
            if (type && smp_wide_d3[type - WIDE_FIRST])
                return W_DESC_DUP;
            if (!type && !(type = wide_join(word)))
                return W_WIDE;
            smp_wide_d3[type - WIDE_FIRST] = (u16)(d3_used + 1u);
        } else if (type_described(type))
            return W_DESC_DUP;
        u8 *o = smp_lamps_d3pool + d3_used;
        smp_lamps_d3at[smp_lamps_ndesc3++] = (u16)d3_used;
        copy(o, d, len);
        o[4] = CLASS_M3;                        /* what every reader sees: a class 3 description on its type byte */
        o[5] = (u8)type;
        d3_used += len;
        return 0;
    }
    if (len != DESC_BYTES || le32(d) != DESC_MAGIC || smp_lamps_ndesc >= DESC_MAX)
        return W_DESC;
    if (d[4] == 2u) {                           /* (item 7) a machine genie's */
        if (mach_desc_bad(d))
            return W_DESC;
        goto unique;
    }
    if (d[4] != 1u || d[5] >= 32u || !(INS_GENIE_MASK >> d[5] & 1u)
        || (d[6] | d[7]) >= 0x40u || d[60] > 1u || !d[8])
        return W_DESC;
    u32 seen = 0;                               /* (item 6) the place map: each field 0..5 once */
    for (u32 k = 0; k < 6u; k++)
        seen |= d[66u + k] < 6u ? 1u << d[66u + k] : 0x40u;
    if (seen != 0x3Fu)
        return W_DESC;
    for (u32 r = 0; r < 5u; r++)                /* the icon: 5 rows of 7 bits */
        if (d[61u + r] >= 0x80u)
            return W_DESC;
    if (!text_ok(d + 8, 4u))
        return W_DESC;
    for (u32 k = 0; k < 6u; k++)
        if (!text_ok(d + 12u + 6u * k, 6u) || d[12u + 6u * k + 5u] || d[48u + k] > 127u
            || (d[54u + k] > 127u && d[54u + k] != 0xFFu))
            return W_DESC;
    if (d[54] != 0xFFu)                         /* K1 is a swap's amount: never held */
        return W_DESC;
unique:
    for (u32 k = 0; k < smp_lamps_ndesc; k++)
        if (smp_lamps_desc[k][4] == d[4] && smp_lamps_desc[k][5] == d[5])
            return W_DESC_DUP;
    if (d[4] == 2u && type_described(d[5]))     /* (10.9 #6) a class 3 of the type taken earlier */
        return W_DESC_DUP;
    copy(smp_lamps_desc[smp_lamps_ndesc++], d, DESC_BYTES);
    return 0;
}

/* lamp I (read at LAMP_BUF): its state */
static int id_in(const u8 *st)                 /* a lamp read before this one (in LAMP ORDER) and in has its id */
{
    for (int k = 0; k < smp_lamps_n; k++) {
        const u8 *o = ST(k);
        if (o == st || (o[2] != LS_OK && o[2] != LS_PART))
            continue;
        u32 b = 0;
        while (b < 8u && o[16 + b] == st[16 + b])
            b++;
        if (b == 8u)
            return 1;
    }
    return 0;
}

/* (2026-12-19) why a description of genie (LO, HI: its word's low byte, its high nibble) of the lamp whose genie records
 * start at GEN0 is not taken: the why of the first of the genie's units that is refused, 0 when all are in. Before, a
 * machine whose unit found no room stayed in MACHINE SEL and played nothing */
static u32 unit_out(u32 gen0, u8 lo, u8 hi)
{
    for (u32 g = gen0; g < smp_lamps_ngen; g++)
        if (GEN(g)[8] == lo && (GEN(g)[9] & 0x0Fu) == hi && GEN(g)[3] == LG_OUT)
            return GEN(g)[4];
    return 0;
}

/* (2.1, the User 2026-12-25) an ABI lamp of lamp ABI A (major << 16 | minor) fits this base: exactly its ABI */
static int abi_fits(u32 a)
{
    return a == LD_ABI;
}

/* (lamp ABI 1.2) the lamp's ColdFire part: at most one kind 3 entry, inside the file, its CRC good, and cf_check's yes ->
 * 0 (*R the record, or 0 when the lamp has none), else the why (the entry's bit set in *MASK). (2.2.0, POOL22) A record
 * already in byte for byte (cf_same: RIFT's page in each RIFT lamp) -> 0, *R 0 and *SAME 1: nothing more to take */
static u32 cf_part(const u8 *f, u32 table_end, u32 total, u32 ents, const u8 **r, u32 *mask, int *same)
{
    for (u32 j = 0; j < ents; j++) {
        const u8 *e = f + LAMP_HDR + LAMP_ENTRY * j;   /* (no libs here: LS_LIB came first) */
        if (e[0] != KIND_CF)
            continue;
        u32 off = le32(e + 8), len = le32(e + 12);
        u32 why = *r || *same ? W_CF
                : off < table_end || (off & 3u) || len > total || off > total - len || crc32(f + off, len) != le32(e + 16)
                ? W_ENTRY : cf_same(f + off, len) ? 0u : cf_check(f + off, len);
        if (why) {
            if (j < 32u)
                *mask |= 1u << j;
            *r = 0;
            *same = 0;
            return why;
        }
        if (cf_same(f + off, len))
            *same = 1;
        else
            *r = f + off;
    }
    return 0;
}

static u32 word_sum(const u8 *p, u32 n)
{
    u32 s = 0;
    for (u32 k = 0; k < n; k += 4u)
        s += le32(p + k);
    return s;
}

/* (2.2) a big lamp's layout, F its piece 0 (TAB_END its entry table's end, ENTS entries, BYTES the file): the last entry a
 * unit from piece 0 to the file's end, every other entry inside piece 0 -> 1 */
static int big_laid_out(const u8 *f, u32 table_end, u32 ents, u32 bytes)
{
    for (u32 j = 0; j < ents; j++) {
        const u8 *e = f + LAMP_HDR + LAMP_ENTRY * j;   /* (no libs: LS_LIB comes before any entry is read) */
        u32 off = le32(e + 8), len = le32(e + 12);
        if (off < table_end || (off & 3u) || len > bytes || off > bytes - len)
            return 0;
        if (j + 1u < ents ? off + len > LAMP_FILE_MAX : e[0] != KIND_UNIT || off + len != bytes || off >= LAMP_FILE_MAX)
            return 0;
    }
    return 1;
}

/* (2.2) big lamp B (lamp I, BYTES, piece 0 in F): the whole file read once, a window at a time (piece 0's two from F, the
 * rest into BIG_BUF): the body's CRC, its last entry's CRC (at OFF, LEN bytes with NI import words), the record's words
 * past piece 0 summed into *TAIL, its import words copied to BIG_IMP(B), each window's word sum noted -> 0, LS_READ */
static int big_stream(int i, u32 b, const u8 *f, u32 bytes, u32 off, u32 len, u32 ni, u32 *body, u32 *ent, u32 *tail)
{
    u32 cb = 0, ce = 0, t = 0, ie = off + len, ia = ie - 4u * ni;   /* [ia, ie): the import words */
    u8 *imp = BIG_IMP(b);
    for (u32 w = 0; w < bytes / BIG_WIN + (bytes % BIG_WIN != 0u); w++) {
        u32 a = w * BIG_WIN, n = bytes - a < BIG_WIN ? bytes - a : BIG_WIN;
        const u8 *p = f + a;
        if (a >= LAMP_FILE_MAX) {
            if (smp_lib_lamp_read(i, a, n, (void *)(unsigned long)BIG_BUF) != 0)
                return LS_READ;
            p = (const u8 *)(unsigned long)BIG_BUF;
        }
        big_wsum[b][w] = word_sum(p, n);
        u32 h = a < LAMP_HDR ? LAMP_HDR - a : 0u;                   /* the body: past the header */
        cb = crc32_on(cb, p + h, n - h);
        u32 lo = a > off ? a : off, hi = a + n < ie ? a + n : ie;  /* the last entry's part in this window */
        if (lo < hi)
            ce = crc32_on(ce, p + (lo - a), hi - lo);
        lo = a > LAMP_FILE_MAX ? a : LAMP_FILE_MAX, hi = a + n < ia ? a + n : ia;   /* its record's words past piece 0 */
        if (lo < hi)
            t += word_sum(p + (lo - a), hi - lo);
        lo = a > ia ? a : ia, hi = a + n < ie ? a + n : ie;        /* its import words */
        for (u32 k = lo; k < hi; k++)
            imp[k - ia] = p[k - a];
    }
    *body = cb, *ent = ce, *tail = t;
    return 0;
}

static int lamp_one(int i, u8 *st)
{
    u8 *f = (u8 *)LAMP_BUF;
    u32 bytes = smp_lib_lamp_bytes(i);
    put_le32(st + 40, bytes);
    int big = bytes > LAMP_FILE_MAX;            /* (2.2) a big lamp: piece 0 here, the rest streamed (big_stream) */
    if (bytes > LAMP_BIG_MAX || (big && big_n >= BIG_LAMPS))
        return LS_BIG;
    if (bytes < LAMP_HDR)
        return LS_FORM;
    if (smp_lib_lamp_read(i, 0, big ? LAMP_FILE_MAX : bytes, (void *)LAMP_BUF) != 0)
        return LS_READ;
    lib_lamp = i;                               /* (2026-12-20) unit_take notes each unit's lamp */
    u32 libs = f[33], ents = le16(f + 34), total = le32(f + 44);
    u32 form = le16(f + 4);
    if (le32(f) != LAMP_MAGIC || form < 1u || form > 2u || le16(f + 6) != LAMP_HDR || total != bytes
        || libs > LAMP_LIBS_MAX || ents == 0u || ents > LAMP_ENTRIES_MAX || LAMP_HDR + LAMP_LIB * libs + LAMP_ENTRY * ents > total)
        return LS_FORM;
    u32 big_ent = 0, big_tail = 0, big_b = big_n;  /* (2.2) the big lamp's last entry: its CRC and its words past piece 0 */
    if (big) {
        u32 tab_end = LAMP_HDR + LAMP_ENTRY * ents;
        if (libs || !big_laid_out(f, tab_end, ents, bytes))
            return LS_BIG;
        const u8 *e = f + LAMP_HDR + LAMP_ENTRY * (ents - 1u);
        u32 off = le32(e + 8), body = 0;
        if (le16(e + 6) > LD_IMPORTS_MAX || 4u * le16(e + 6) > le32(e + 12))
            return LS_BIG;                      /* (its import words: within the entry, BIG_IMP's room) */
        int rs = big_stream(i, big_b, f, bytes, off, le32(e + 12), le16(e + 6), &body, &big_ent, &big_tail);
        if (rs)
            return rs;
        if (crc32(f, 52u) != le32(f + 52) || body != le32(f + 48))
            return LS_CRC;
        big_lamp[big_b] = i;
        big_foff[big_b] = off;
        big_n++;
    } else if (crc32(f, 52u) != le32(f + 52) || crc32(f + LAMP_HDR, total - LAMP_HDR) != le32(f + 48))
        return LS_CRC;
    copy(st + 16, f + 8, 8u);                   /* id, version, name, order hint, libs, base key */
    put_le32(st + 6, le32(f + 16));
    copy(st + 24, f + 20, 12u);
    st[10] = f[32];
    st[5] = (u8)libs;
    put_le32(st + 36, le32(f + 36));
    copy(st + 48, f + LAMP_HDR, LAMP_LIB * libs);
    int abi = form == 2u && le32(f + 36) == 0u; /* (ABI 1.0) an ABI lamp: its ABI, not a base key */
    put_le32(st + ST_ABI, abi ? le32(f + 40) : 0u);
    if (abi && !abi_fits(le32(f + 40)))         /* another Wishes version's lamp: skipped, quietly */
        return LS_OTHER;
    if (!abi && le32(f + 36) != smp_lamps_key)
        return LS_BASE;
    if (libs)                                   /* M2: no lamp provides a lib yet */
        return LS_LIB;
    if (id_in(st))                              /* the gate's hostile lamps (plugins.md 9): one id, one lamp in */
        return LS_DUP;
    u32 table_end = LAMP_HDR + LAMP_LIB * libs + LAMP_ENTRY * ents, mask = 0, genies = 0, in = 0, dbad = 0;
    const u8 *cfr = 0;                          /* (lamp ABI 1.2) its ColdFire part, checked before any part is taken */
    int cfsame = 0;                             /* (2.2.0) ... or already in (cf_same) */
    u32 cfwhy = cf_part(f, table_end, total, ents, &cfr, &mask, &cfsame);
    st[ST_CF] = (u8)(cfr != 0 || cfsame || cfwhy);
    st[ST_CF + 2u] = (u8)cfwhy;
    if (cfwhy) {
        put_le32(st + 44, mask);
        return LS_CF;
    }
    u32 gen0 = smp_lamps_ngen;                  /* (op 3) this lamp's genie records from here */
    u8 dwhy[LAMP_ENTRIES_MAX];                  /* (op 3) each description's why (0 taken) */
    for (u32 q = 0; q < 2u * ents; q++) {       /* the units first, then the descriptions (a genie's parts may follow its own) */
        u32 j = q < ents ? q : q - ents;
        const u8 *e = f + LAMP_HDR + LAMP_LIB * libs + LAMP_ENTRY * j;
        if (e[0] != (q < ents ? KIND_UNIT : KIND_DESC)) /* kinds 3 (cf_part, above) and 4.. (presets: later stages) */
            continue;
        u32 off = le32(e + 8), len = le32(e + 12);
        int last = big && j + 1u == ents;       /* (2.2) the big lamp's last unit: its CRC is the stream's */
        int bad = off < table_end || (off & 3u) || len > total || off > total - len
                  || (last ? big_ent : crc32(f + off, len)) != le32(e + 16);
        if (e[0] == KIND_DESC) {                /* (item 3) a description: no genie of its own (its unit is one) */
            u32 why = bad ? W_ENTRY : unit_out(gen0, e[2], e[3]);
            if (!why)
                why = (u32)desc_take(f + off, len);
            bad = why != 0;
            dbad |= (u32)bad;
            dwhy[j] = (u8)why;
            if (bad && j < 32u)
                mask |= 1u << j;
            continue;
        }
        genies++;
        u32 why = bad ? W_ENTRY
                : last ? (u32)unit_take(f + off, len, LAMP_FILE_MAX - off, BIG_IMP(big_b), big_tail, le16(e + 4), le16(e + 6), abi)
                : (u32)unit_take(f + off, len, len, 0, 0u, le16(e + 4), le16(e + 6), abi);
        in += !why;
        if (why && j < 32u)
            mask |= 1u << j;
        if (smp_lamps_ngen < LAMP_GEN_MAX)
            lg_note(GEN(smp_lamps_ngen++), (u32)i, j, le16(e + 2), why ? LG_OUT : LG_IN, why,
                    why ? LG_NONE : smp_lamps_units - 1u);
    }
    for (u32 j = 0; j < ents; j++) {            /* (op 3) each genie's description: its kind, type and name */
        const u8 *e = f + LAMP_HDR + LAMP_LIB * libs + LAMP_ENTRY * j;
        u32 off = le32(e + 8), len = le32(e + 12);
        if (e[0] != KIND_DESC || dwhy[j] == W_ENTRY || len < DESC3_HDR || len > DESC3_BYTES + 4u
            || (len != DESC_BYTES && f[off + 4u] != CLASS_M3 && f[off + 4u] != CLASS_WIDE))     /* (W_ENTRY: outside the file or its CRC) */
            continue;
        for (u32 g = gen0; g < smp_lamps_ngen; g++)
            if (GEN(g)[8] == e[2] && (GEN(g)[9] & 0x0Fu) == e[3])   /* (a genie's parts: one description) */
                lg_desc(GEN(g), f + off, dwhy[j]);
        if (f[off + 4u] == CLASS_WIDE && !dwhy[j]) {   /* (2026-12-18) its type byte: the runtime slot it got */
            const u8 *w = f + off + len - 4u;
            u32 t = smp_wide_slot((u32)w[0] | (u32)w[1] << 8 | (u32)w[2] << 16 | (u32)w[3] << 24);
            for (u32 g = gen0; g < smp_lamps_ngen; g++)
                if (GEN(g)[8] == e[2] && (GEN(g)[9] & 0x0Fu) == e[3] && GEN(g)[2] == CLASS_WIDE)
                    GEN(g)[5] = (u8)t;
        }
    }
    st[3] = (u8)genies;
    st[4] = (u8)in;
    put_le32(st + 44, mask);
    if (cfr) {                                  /* last: the ColdFire part (its hooks' words written last of all) */
        cf_commit(cfr);
        st[ST_CF + 1u] = 1;
    } else if (cfsame)
        st[ST_CF + 1u] = 1;                     /* (its module in already, from an earlier lamp) */
    return in == genies && !dbad ? LS_OK : LS_PART;
}

/* (2026-12-19) the profiler's ring (csrc/devtest/prof.c, PROF_RAM: its state, then the samples) is the library's room from
 * here until the tables are sent: a run, or the last load's after a restart that kept the RAM, ends (PROFILE STOP), its
 * block says "never started" (the gate word hooks.S reads, then the magic), and link.c refuses PROFILE START meanwhile */
int smp_lamps_ring D_ = 0;                      /* 1: taken at this power-on (link.c refuses PROFILE START until the tables are sent) */
static void ring_take(void)
{
    extern u32 prof_rx(const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st);
    static const u8 stop[4] = {0, 0, 43, 2};    /* (seq, PROFILE, STOP) */
    volatile u32 *p = (volatile u32 *)PROF_RAM;
    u8 reply[96], st = 0;
    smp_lamps_ring = 1;
    prof_rx(stop, 4u, reply, 0, &st);
    p[22] = 0;                                  /* prof.c W_AUDIO_GATE */
    p[0] = 0;                                   /* W_MAGIC */
}

/* (2026-12-20, plugins.md 3.7) the body is rebuilt from the lamps' files as link.c sends it (K_LIB): the ring past the header
 * holds one lamp's file at a time, read again from the +Drive and checked as lamp_one checked it (sizes, both CRCs: the
 * bytes it took), its wide units patched as unit_take counted them in the sum. The units lie in lamp order (LAMP ORDER),
 * so each file is read once a power-on */
_Static_assert(LIB_CACHE + LAMP_FILE_MAX <= LAMP_LIB_RAM + LAMP_LIB_BYTES, "a lamp's file fits the ring past the header");
static int lib_cached D_ = -1;                  /* the lamp whose file the ring holds, -1 none */
static int lib_failed D_ = -1;                  /* the lamp whose file did not read back, -1 none */

#define LIB_TRIES 3                             /* (issue 10) one bad read would keep EVERY lamp out (the body has one sum) */
u32 smp_lamps_reread D_ = 0;                    /* (the checks) files read again after a read that did not check */

static int big_of(int i)                        /* (2.2) lamp I's place among the big lamps, or -1 */
{
    for (u32 b = 0; b < big_n; b++)
        if (big_lamp[b] == i)
            return (int)b;
    return -1;
}

static int cache_read(int i)                    /* one try at cache_lamp: the file read whole, so nothing of a try before stays */
{
    u8 *f = (u8 *)(unsigned long)LIB_CACHE;
    u32 bytes = smp_lib_lamp_bytes(i);
    int b = big_of(i);                          /* (2.2) a big lamp: piece 0 alone, each of its two windows held to its sum */
    if (b >= 0) {
        if (bytes <= LAMP_FILE_MAX || bytes > LAMP_BIG_MAX || smp_lib_lamp_read(i, 0, LAMP_FILE_MAX, f) != 0
            || le32(f + 44) != bytes || crc32(f, 52u) != le32(f + 52))
            return -1;
        for (u32 w = 0; w < LAMP_FILE_MAX / BIG_WIN; w++)
            if (word_sum(f + w * BIG_WIN, BIG_WIN) != big_wsum[b][w])
                return -1;
    } else if (bytes < LAMP_HDR || bytes > LAMP_FILE_MAX || smp_lib_lamp_read(i, 0, bytes, f) != 0 || le32(f + 44) != bytes
               || crc32(f, 52u) != le32(f + 52) || crc32(f + LAMP_HDR, bytes - LAMP_HDR) != le32(f + 48))
        return -1;
    for (u32 k = 0; k < smp_lamps_units; k++) { /* (ABI 1.0) its ABI units resolved again, as unit_take did */
        if (u_lamp[k] != (u8)i || !u_abi[k])
            continue;
        int bu = b >= 0 && u_foff[k] == big_foff[b];  /* (the big unit: piece 0's part of it, its imports in BIG_IMP) */
        u32 have = bu ? LAMP_FILE_MAX - u_foff[k] : u_len[k];
        if (abi_resolve(f + u_foff[k], have < u_len[k] ? have : u_len[k],
                        bu ? BIG_IMP(b) : f + u_foff[k] + u_len[k], u_ni[k]))
            return -1;
    }
    for (u32 k = 0; k < smp_lamps_units; k++) {
        if (u_lamp[k] != (u8)i || !u_slot[k])
            continue;
        u8 *r = f + u_foff[k];                  /* (the same bytes unit_take checked: its offsets hold) */
        u32 n = le32(r + 12), nr = le32(r + 24), a = LD_WIDE_GTAB + 6u * (u_slot[k] - WIDE_FIRST), w[6];
        u8 *pat = r + 4u * (LD_UNIT_HDR + n);
        wide_patch(a, u_adr[k], w);
        put_le32(r + 4u, smp_lamps_umach[k]);
        for (u32 j = 0; j < 6u; j++)
            put_le32(pat + 4u * j, w[j]);
        put_le32(pat + 24u + 4u * (nr - 1u), a);
    }
    return 0;
}

static int cache_lamp(int i)                    /* -> 0 lamp I's file in the ring as the library has its units, else -1 */
{
    if (lib_cached == i)
        return 0;
    if (lib_failed == i)
        return -1;
    lib_cached = -1;
    for (int t = 0; t < LIB_TRIES; t++) {
        smp_lamps_reread += t > 0;
        if (cache_read(i) == 0) {
            lib_cached = i;
            return 0;
        }
    }
    lib_failed = i;
    return -1;
}

/* (2.2) a big lamp's windows past piece 0: two at a time in BIG_BUF, each held to the sum big_stream noted */
static int win_lamp D_ = -1;                    /* the lamp whose windows BIG_BUF holds, -1 none */
static u32 win_at D_;                           /* ... from this file offset (two windows) */

static int win_read(int i, int b, u32 at)       /* one try: the windows from AT (a window's start) -> 0 */
{
    u32 bytes = smp_lib_lamp_bytes(i), n = bytes - at < 2u * BIG_WIN ? bytes - at : 2u * BIG_WIN;
    const u8 *p = (const u8 *)(unsigned long)BIG_BUF;
    if (at < LAMP_FILE_MAX || at >= bytes || smp_lib_lamp_read(i, at, n, (void *)(unsigned long)BIG_BUF) != 0)
        return -1;
    for (u32 o = 0; o < n; o += BIG_WIN) {
        u32 m = n - o < BIG_WIN ? n - o : BIG_WIN;
        if (word_sum(p + o, m) != big_wsum[b][(at + o) / BIG_WIN])
            return -1;
    }
    return 0;
}

/* the big lamp I's (B) bytes [FO, FO + N) of its file, N at most a window, into DST -> 0, else -1 */
static int big_copy(int i, int b, u32 fo, u32 n, u8 *dst)
{
    if (fo < LAMP_FILE_MAX) {                   /* piece 0's part: from the ring's patched copy */
        u32 c = LAMP_FILE_MAX - fo < n ? LAMP_FILE_MAX - fo : n;
        copy(dst, (const u8 *)(unsigned long)LIB_CACHE + fo, c);
        fo += c, dst += c, n -= c;
        if (!n)
            return 0;
    }
    if (win_lamp != i || fo < win_at || fo + n > win_at + 2u * BIG_WIN) {
        u32 at = fo / BIG_WIN * BIG_WIN, t = 0;
        win_lamp = -1;
        for (; t < LIB_TRIES && win_read(i, b, at) != 0; t++)
            smp_lamps_reread++;
        if (t == LIB_TRIES)
            return -1;
        win_lamp = i, win_at = at;
    }
    copy(dst, (const u8 *)(unsigned long)BIG_BUF + (fo - win_at), n);
    return 0;
}

/* link.c (K_LIB): the library's bytes [OFF, OFF + N) (its header, then the body; zeros past its end) into DST -> 0, else -1:
 * a lamp's file did not read back as it was (its units' bytes are zeros there: the DSP's body sum refuses the library, the
 * lamps stay out, the samples load as ever) */
int smp_lamps_lib_get(u32 off, u32 n, u8 *dst)
{
    const u8 *head = (const u8 *)(unsigned long)LAMP_LIB_RAM;
    u32 h = 4u * LD_LIB_HDR;
    int bad = 0;
    for (u32 j = 0; j < n; j++)
        dst[j] = off + j < h ? head[off + j] : 0u;
    if (off + n <= h)
        return 0;
    u32 lo = off < h ? 0u : off - h, hi = off + n - h;     /* the body's [lo, hi) */
    for (u32 k = 0; k < smp_lamps_units; k++) {
        u32 a = u_at[k], z = a + u_len[k];
        if (z <= lo || a >= hi)
            continue;
        if (cache_lamp(u_lamp[k]) != 0) {
            bad = 1;
            continue;
        }
        u32 s = a > lo ? a : lo, e = z < hi ? z : hi;
        int b = big_of(u_lamp[k]);
        if (b < 0)
            copy(dst + (s + h - off), (const u8 *)(unsigned long)LIB_CACHE + u_foff[k] + (s - a), e - s);
        else if (big_copy(u_lamp[k], b, u_foff[k] + (s - a), e - s, dst + (s + h - off)) != 0)
            bad = 1;                            /* (2.2) a window that did not read back: zeros there, as a small lamp's */
    }
    return bad ? -1 : 0;
}

/* power-on (link.c smp_load, before the tables go): KEY the tables' checksum. Writes the library
 * (an empty one when there is no lamp: the DSP's loader then has nothing to do) and sets smp_lamps_lib */
static void lamps_build(u32 key)
{
    smp_lamps_lib = 0;
    smp_lamps_units = 0;
    smp_lamps_n = 0;
    smp_lamps_ngen = 0;
    smp_lamps_ndesc = 0;
    smp_lamps_ndesc3 = 0;
    d3_used = 0;
    smp_wide_n = 0;
    for (u32 k = 0; k < WIDE_N; k++)
        smp_wide[k] = 0, smp_wide_d3[k] = 0;
    smp_lamps_key = key;
    if (le32(TBL) != TABLE_MAGIC)
        return;
    /* (2026-12-20, plugins.md 3.7) the library has its own store in the pool (LIB_AREA, LIB_STORE bytes, below bank B's
     * page); the tables keep their room (up to LOU_AREA before READY's page: lou.c's request, the DSP's slots and unit
     * index). Its header is kept at the profiler's ring's start (LAMP_LIB_RAM); the rest of the ring caches one lamp's file
     * while link.c sends the body (smp_lamps_lib_get), until the DSP has it (smp_tables 2), nothing after */
    u32 len = le32(TBL + 4);
    u8 *lib = (u8 *)(unsigned long)LAMP_LIB_RAM;
    if ((len & 3u) || len > LAMP_GEN - TABLE_LOAD - 8u || len > TABLE_ROOM - 512u - LOU_AREA)
        return;
    ring_take();
    lib_cached = -1;
    lib_failed = -1;
    big_n = 0;                                  /* (2.2) no big lamp read yet, no window held */
    win_lamp = -1;
    lib_room = LIB_STORE - 4u * LD_LIB_HDR;
    lib_used = 0;
    lib_ddr = LIB_AREA + 4u * LD_LIB_HDR;       /* the body's place in the pool (the pool itself on LD_PAD_ALIGN) */
    lib_sum = 0;
    lib_lamp = -1;
    if (smp_lib_state == 0)
        smp_lib_boot();
    int n = smp_lib_lamps();
    int ord[LAMP_MAX];
    smp_lamps_n = n < LAMP_MAX ? n : LAMP_MAX;
    for (int i = 0; i < smp_lamps_n; i++) {
        u8 *st = ST(i);
        for (u32 b = 0; b < LAMP_STAT_BYTES; b++)
            st[b] = 0;
        st[0] = (u8)smp_lib_lamp_entry(i);
        st[1] = (u8)(smp_lib_lamp_entry(i) >> 8);
        put_le32(st + 12, smp_lib_lamp_order(i));
        st[2] = LS_UNSEEN;
        ord[i] = i;
    }
    for (int i = 1; i < smp_lamps_n; i++)       /* LAMP ORDER, then (once read) nothing else: the index order */
        for (int j = i; j > 0 && le32(ST(ord[j - 1]) + 12) > le32(ST(ord[j]) + 12); j--) {
            int t = ord[j];
            ord[j] = ord[j - 1];
            ord[j - 1] = t;
        }
    for (int i = 0; i < smp_lamps_n; i++)
        ST(ord[i])[2] = (u8)lamp_one(ord[i], ST(ord[i]));
    put_le32(lib, LD_LIB_MAGIC);
    put_le32(lib + 4, LD_VERSION);
    put_le32(lib + 8, smp_lamps_units);
    put_le32(lib + 12, lib_used / 4u);
    put_le32(lib + 16, lib_sum);
    smp_lamps_lib = 4u * LD_LIB_HDR + lib_used;
    extern void ins_genies_ready(void);         /* (item 3) the insert genies' knobs to their descriptions' defaults */
    ins_genies_ready();
    extern void mg_ready(void);                 /* (item 7) the machine genies: their pages, MACHINE SEL's rows */
    mg_ready();
}

/* (2026-12-19) the genies the last power-on refused for want of room in the library (W_ROOM), for the box lou.c shows once:
 * "NO ROOM: NAME", " +M" when M more were (a genie's parts one; past 9: 9); the name its description's (8 characters at
 * most), else its lamp's. OUT: 24 bytes; -> how many, 0 none (OUT unchanged) */
u32 smp_lamps_noroom(char *out)
{
    static const char head[] = "NO ROOM: ";
    u32 n = 0, o = 0;
    for (u32 g = 0; g < smp_lamps_ngen; g++) {
        const u8 *r = GEN(g);
        int seen = r[3] != LG_OUT || r[4] != W_ROOM;
        for (u32 j = 0; j < g && !seen; j++)
            seen = GEN(j)[0] == r[0] && GEN(j)[8] == r[8] && (GEN(j)[9] & 0x0Fu) == (r[9] & 0x0Fu)
                   && GEN(j)[3] == LG_OUT && GEN(j)[4] == W_ROOM;
        if (seen || n++)
            continue;
        const u8 *nm = r[12] ? r + 12 : ST(r[0]) + 24;
        for (; head[o]; o++)
            out[o] = head[o];
        for (u32 k = 0; k < 8u && nm[k] >= 0x20u && nm[k] < 0x7Fu; k++)
            out[o++] = (char)nm[k];
    }
    if (n > 1u) {
        out[o++] = ' ', out[o++] = '+';
        out[o++] = (char)('0' + (n > 10u ? 9u : n - 1u));
    }
    if (n)
        out[o] = 0;
    return n;
}

void smp_lamps_build(u32 key)
{
    smp_lamps_gen++;                            /* (lou.c plan_due: the units' table changes; a plan is due) */
    lamps_build(key);
    smp_lamps_gen++;
    smp_wide_gen++;                             /* (csrc/wishes) the slots are given: the sounds waiting for one look again */
}

/* (2026-12-18) STATUS op 4: the wide machines from slot FIRST on (0..31): 0 format (1), 1 how many are in, 2 FIRST, 3 m that
 * follow (0..WIDE_PER_REPLY), then 14 bytes each: 0 its type byte now (64..95), 1 0, 2 owner (u16), 4 machine (u16), 6 name (8,
 * zeros after: its description's; none: zeros). A host that needs a machine's number (a sound written from outside, the
 * manager's lists) has it here: the type byte is this power-on's only */
#define WIDE_PER_REPLY 8u
static u32 wide_reply(u32 first, u8 *rp, u32 r)
{
    u32 m = first >= smp_wide_n ? 0u : smp_wide_n - first;
    m = m < WIDE_PER_REPLY ? m : WIDE_PER_REPLY;
    rp[r++] = 1;
    rp[r++] = (u8)smp_wide_n;
    rp[r++] = (u8)first;
    rp[r++] = (u8)m;
    for (u32 k = first; k < first + m; k++) {
        u32 w = smp_wide[k] & ~WIDE_BIT;
        const u8 *d = smp_lamps_d3(WIDE_FIRST + k);
        rp[r++] = (u8)(WIDE_FIRST + k);
        rp[r++] = 0;
        rp[r++] = (u8)(w >> 9);
        rp[r++] = (u8)(w >> 17);
        rp[r++] = (u8)w;
        rp[r++] = (u8)(w >> 8 & 1u);
        for (u32 j = 0; j < 8u; j++)
            rp[r++] = d && j < 7u ? d[8u + j] : 0;
    }
    return r;
}

u32 lamps_crc32_on(u32 crc, const u8 *p, u32 n) { return crc32_on(crc, p, n); }   /* (cfmods.c: the CF base key) */

/* (lamp ABI 1.2) STATUS op 5 A B (u32 each, little-endian): 0 format (1), 1 modules in, 2 0 (u16), 4 the pool's bytes
 * used, 8 the pool's place, 12 its bytes, 16 this build's CF base key, 20 1 when the probe hook is a module's (0: the
 * stub), 21..23 0, 24 the probe's answer to (A, B) (the stub's 0). The DN2 check of the cache steps: a module's answer
 * is cflamp.probe_want's */
typedef int (*cf_fn)(int a, int b, int c, int d);
extern cf_fn cf_hook[];
int cf_stub(int a, int b, int c, int d);
static u32 cf_reply(const u8 *rq, u32 n, u8 *rp, u32 r)
{
    u32 a = n >= 8u ? le32(rq + 4) : 0u, b = n >= 12u ? le32(rq + 8) : 0u;
    rp[r] = 1;
    rp[r + 1u] = (u8)cf_mods_in;
    rp[r + 2u] = rp[r + 3u] = 0;
    put_le32(rp + r + 4u, cf_pool_used);
    put_le32(rp + r + 8u, CF_POOL);
    put_le32(rp + r + 12u, CF_POOL_BYTES);
    put_le32(rp + r + 16u, cf_base_key());
    cf_fn h = cf_hook[CF_HOOK_PROBE];
    rp[r + 20u] = (u8)(h != cf_stub);
    rp[r + 21u] = rp[r + 22u] = rp[r + 23u] = 0;
    put_le32(rp + r + 24u, (u32)h((int)a, (int)b, 0, 0));
    return r + 28u;
}

/* the SysEx commands (link.c's smp_rx): 84 LAMPS STATUS, 85 LAMP ORDER -> the reply's length; *ST its status */
u32 smp_lamps_rx(u32 cmd, const u8 *rq, u32 n, u8 *rp, u32 r, u8 *st)
{
    if (cmd == 84) {                            /* STATUS: 0 the summary; 1 I lamp I's record; 2 I its libs; 3 I G its genies; 4 K the wide machines from slot K */
        u32 op = n >= 4 ? rq[3] : 0, i = n >= 5 ? rq[4] : 0;
        if (op == 0) {
            put_le32(rp + r, smp_lamps_key); r += 4;
            put_le32(rp + r, 0); r += 4;            /* the ColdFire's ABI (kind 3: later) */
            rp[r++] = (u8)smp_lamps_n;
            rp[r++] = (u8)smp_lamps_units;
            put_le32(rp + r, smp_lamps_lib); r += 4;
            rp[r++] = 2;                            /* this reply's format (2: the lamp ABI after the entries) */
            rp[r++] = (u8)smp_lib_lamps();          /* lamp entries in the library now (a new one counts at power-on) */
            put_le32(rp + r, LD_ABI); r += 4;       /* the base's lamp ABI, major << 16 | minor (lamp_abi.json) */
            return r;
        }
        if (op == 4)
            return wide_reply(i, rp, r);
        if (op == 5)                            /* (lamp ABI 1.2) 5 A B: the ColdFire modules, and the probe hook called */
            return cf_reply(rq, n, rp, r);
        if (i >= (u32)smp_lamps_n || op > 4) {
            *st = 1;
            return r;
        }
        if (op == 3)                            /* 3 I G: lamp I's genies from G (lampgen.c, plugins.md 3.4) */
            return lg_reply(GEN(0), smp_lamps_ngen, i, n >= 6 ? rq[5] : 0u, lou_unit_state, rp, r);
        if (op == 1) {                          /* its record, then (ABI 1.0) the lamp ABI it needs (0: a keyed lamp) */
            copy(rp + r, ST(i), 48u);
            copy(rp + r + 48u, ST(i) + ST_ABI, 4u);
            copy(rp + r + 52u, ST(i) + ST_CF, 4u);  /* (lamp ABI 1.2) its ColdFire modules, taken, the first why */
            return r + 56u;
        }
        u32 libs = ST(i)[5];                    /* each lib: as the file names it, then its state: 1 missing */
        rp[r++] = (u8)libs;
        for (u32 j = 0; j < libs && j < LAMP_LIBS_MAX; j++) {
            copy(rp + r, ST(i) + 48u + LAMP_LIB * j, LAMP_LIB);
            r += LAMP_LIB;
            rp[r++] = 1;
        }
        return r;
    }
    if (cmd == 85) {                            /* ORDER entry k (u16), order (u32): at the next power-on */
        int k = n >= 5 ? (int)(rq[3] | rq[4] << 8) : -1;
        int i = k >= 0 ? smp_lib_lamp_of(k) : -1;
        if (n < 9 || i < 0 || smp_lib_lamp_set_order(i, le32(rq + 5)) != 0)
            *st = 1;
        return r;
    }
    *st = 2;
    return r;
}
