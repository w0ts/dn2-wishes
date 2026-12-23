/* 2.0 LAMPS STATUS op 3 (docs/design/dsp-load/plugins.md 3.4; for Multitone's Lamps tab): lamp I's genies, each with its
 * entry, its kind (the class of its WDSC description; 4 a wide machine's), in or refused and why, its place in load on use's pool now, and its
 * name. lamps.c notes one record a genie (a kind 1 entry) as it reads the lamp at power-on (lg_note), adds what the
 * genie's description says (lg_desc), and answers op 3 from the records (lg_reply). Nothing here reads a fixed address:
 * test/test_lampgen_c.py compiles this file for the host and holds it to dnfw.waverider.lamp (genies_reply).
 *
 * A record (LG_BYTES, in the tables' RAM below the lamp file's buffer: lamps.c LAMP_GEN):
 *   0 lamp i   1 entry j   2 kind (the description's class: 1 insert, 2 and 3 machine, 4 wide machine; 0 no description read)
 *   3 state (LG_IN, LG_OUT, LG_NODESC)   4 why (LG_W_*: 0 when in)   5 type (the description's; else the genie word's
 *   low byte)   6 unit k in the library (0xFF: none)   7 0   8 genie word (u16)   10 0, 0   12 name (12, zeros after;
 *   the filter units carry no description: their name is the base's, lg_filter_name) */

typedef unsigned int u32;
typedef unsigned char u8;

#define LG_BYTES 24u
#define LG_NAME 12u
#define LG_REPLY_FORMAT 1u
#define LG_PER_REPLY 8u                         /* records a reply carries: 4 + 8 x 18 = 148 of the reply's 156 bytes */
#define LG_OUT_BYTES 18u                        /* a record in the reply */
#define LG_NONE 0xFFu

#define DESC_MAGIC_LG 0x43534457u               /* "WDSC" in memory */
#define DESC_LEN_LG 72u
#define CLASS_INSERT_LG 1u
#define CLASS_MACHINE_LG 2u
#define CLASS_MACHINE3_LG 3u                    /* (plugins.md 10.9 #6) a machine genie with a record map: its name at 8 */
#define CLASS_WIDE_LG 4u                        /* (2026-12-18) a wide machine: class 3's bytes, its number after them */

#define LG_IN 0u                                /* in the library, its description taken (or none in the lamp) */
#define LG_OUT 1u                               /* refused at power-on: WHY says why */
#define LG_NODESC 2u                            /* in the library, its description refused: WHY says why */

static void lg_zero(u8 *p, u32 n)
{
    for (u32 k = 0; k < n; k++)
        p[k] = 0;
}

/* (2026-12-18) the filter units' names: they carry no description (the filter list keeps its types), so op 3 showed them
 * with no name. GENIE's: an A2 filter model (dnfw.waverider.lou FILT_KEY + its filter type 7..11) as M.SEL names it
 * (dnfw.waverider.msel), FILTER 2 (F2_KEY); 0 for any other genie */
#define LG_FILT_FIRST 0x407u
#define LG_FILT_LAST 0x40Bu
#define LG_F2 0x480u
static const char *lg_filter_name(u32 genie)
{
    static const char names[][LG_NAME + 1u] = {"ANALOG SVF", "ANALOG LADR", "ANALOG OTA", "ANALOG DIODE", "ANALOG MS-20"};
    if (genie >= LG_FILT_FIRST && genie <= LG_FILT_LAST)
        return names[genie - LG_FILT_FIRST];
    return genie == LG_F2 ? "FILTER 2" : 0;
}

/* record G: lamp LAMP's entry ENTRY, genie word GENIE; STATE, WHY; UNIT its library index (LG_NONE when out) */
void lg_note(u8 *g, u32 lamp, u32 entry, u32 genie, u32 state, u32 why, u32 unit)
{
    lg_zero(g, LG_BYTES);
    g[0] = (u8)lamp;
    g[1] = (u8)entry;
    g[3] = (u8)state;
    g[4] = (u8)why;
    g[5] = (u8)genie;
    g[6] = (u8)unit;
    g[8] = (u8)genie;
    g[9] = (u8)(genie >> 8);
    const char *s = lg_filter_name(genie);
    for (u32 k = 0; s && s[k]; k++)
        g[12u + k] = (u8)s[k];
}

/* the genie's description D (72 bytes, its entry inside the file and its CRC good); WHY 0 when lamps.c took it, else
 * why it was refused. A record already given a description keeps the first */
void lg_desc(u8 *g, const u8 *d, u32 why)
{
    u32 magic = (u32)d[0] | (u32)d[1] << 8 | (u32)d[2] << 16 | (u32)d[3] << 24;
    if (g[2] || magic != DESC_MAGIC_LG || d[4] < CLASS_INSERT_LG || d[4] > CLASS_WIDE_LG)
        return;
    g[2] = d[4];
    g[5] = d[5];
    const u8 *s = d[4] == CLASS_MACHINE_LG ? d + 65 : d + 8;
    u32 n = d[4] == CLASS_INSERT_LG ? 4u : 6u;   /* (lampdesc: a machine's name 6 characters at most, an insert's 4) */
    for (u32 k = 0; k < n && s[k] >= 0x20u && s[k] < 0x7Fu; k++)
        g[12u + k] = s[k];
    if (why && g[3] == LG_IN) {
        g[3] = LG_NODESC;
        g[4] = (u8)why;
    }
}

/* op 3 for lamp LAMP from genie FIRST: the records TAB (N of them, every lamp's); POOL(k) unit k's place in load on use's
 * pool now (lou.c lou_unit_state). Writes at RP + R -> the reply's new length:
 *   0 format (1)   1 genies of the lamp recorded   2 FIRST   3 m, the records that follow (0..8)
 *   then m records of 18 bytes: 0 entry j, 1 kind, 2 state, 3 why, 4 pool (0 not in the pool, 1 being copied in,
 *   2 LIVE, 3 refused by the plan: POOL FULL; 0xFF for a genie refused at power-on), 5 type, 6 name (12) */
u32 lg_reply(const u8 *tab, u32 n, u32 lamp, u32 first, u32 (*pool)(u32), u8 *rp, u32 r)
{
    u32 total = 0, m = 0, head = r;
    r += 4u;
    for (u32 i = 0; i < n; i++) {
        const u8 *g = tab + LG_BYTES * i;
        if (g[0] != lamp)
            continue;
        if (total >= first && m < LG_PER_REPLY) {
            u8 *o = rp + r;
            o[0] = g[1];
            o[1] = g[2];
            o[2] = g[3];
            o[3] = g[4];
            o[4] = g[6] == LG_NONE ? (u8)LG_NONE : (u8)pool(g[6]);
            o[5] = g[5];
            for (u32 k = 0; k < LG_NAME; k++)
                o[6u + k] = g[12u + k];
            r += LG_OUT_BYTES;
            m++;
        }
        total++;
    }
    rp[head] = LG_REPLY_FORMAT;
    rp[head + 1u] = (u8)total;
    rp[head + 2u] = (u8)first;
    rp[head + 3u] = (u8)m;
    return r;
}
