// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2-wishes' own sound data: FILTER 2, ENV2, LFO 4 and the modulation matrix's routes.
//!
//! None of it is in Elektron's 359-byte stored sound. dn2-wishes keeps it in a **wishes record** of its own (a TLV
//! list, up to 488 B) in RAM and in +Drive cells filed by the record's hash; the stored sound carries only a 14-byte
//! **link** to it, in the lane stock neither keeps nor reads: lane ids 4, 8, .. 28 = stored bytes 36, 44, .. 84
//! (dn2-wishes `csrc/wishes/wish.h` WL_*, `docs/design/system/wishes-record.md`). Those are the cells stage 2a called
//! the LFO region's "spare" cells. So a kit read over Overbridge (`0e`) gives the link, never the values: the values
//! are reached only through dn2-wishes' own SysEx channel (GET, command 13, by hash), not through Overbridge.
//!
//! This module decodes the link and holds the fields' layouts (names, ranges, defaults as the DN2 shows them), so the
//! pages can name every parameter and a later reader of the record (SysEx GET) can fill them.

/// Lane id `k` of the stored sound is record byte `28 + 2k` (big-endian u16).
pub const fn lane_offset(id: usize) -> usize {
    28 + 2 * id
}

/// The link's lane ids: head ('W', version), h0 hi, h0 lo, h1 hi, h1 lo, length, check (`wish.h` WL_ID_*).
pub const LINK_IDS: [usize; 7] = [4, 8, 12, 16, 20, 24, 28];
/// The same as record offsets: 36, 44, 52, 60, 68, 76, 84.
pub const LINK_CELLS: [usize; 7] = [lane_offset(4), lane_offset(8), lane_offset(12), lane_offset(16), lane_offset(20), lane_offset(24), lane_offset(28)];
/// A kit's own link: stored kit bytes 10,416..10,429, contiguous (wishes-record.md, "Every item type").
pub const KIT_LINK_AT: usize = 10_416;
/// A record's largest size (one +Drive cell).
pub const REC_MAX: u16 = 488;
const LINK_MAGIC: u8 = 0x57; // 'W'

/// A decoded link: the record it names (on the DN2's +Drive), not the record itself.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Link {
    /// 1: the record is dn2-wishes' fields alone; 2: Multitone's envelope (dn2-wishes' fields are section 3).
    pub version: u8,
    pub h0: u32,
    pub h1: u32,
    pub len: u16,
}

/// A sound record's link, `None` for stock's zeros, another firmware's lane bytes or a failed check.
pub fn sound_link(record: &[u8]) -> Option<Link> {
    let mut b = [0u8; 14];
    for (i, off) in LINK_CELLS.iter().enumerate() {
        b[2 * i..2 * i + 2].copy_from_slice(record.get(*off..*off + 2)?);
    }
    link_decode(&b)
}

/// A kit object's own link (stored kit bytes 10,416..), `None` when absent.
pub fn kit_link(kit: &[u8]) -> Option<Link> {
    link_decode(kit.get(KIT_LINK_AT..KIT_LINK_AT + 14)?)
}

/// 14 bytes `'W' version | h0 | h1 | len | check`, big-endian (Multitone `mt_link_decode`).
pub fn link_decode(b: &[u8]) -> Option<Link> {
    if b.len() < 14 || b[0] != LINK_MAGIC || !(1..=2).contains(&b[1]) {
        return None;
    }
    let be16 = |i: usize| u16::from_be_bytes([b[i], b[i + 1]]);
    let be32 = |i: usize| u32::from_be_bytes([b[i], b[i + 1], b[i + 2], b[i + 3]]);
    let (head, h0, h1, len, check) = (be16(0), be32(2), be32(6), be16(10), be16(12));
    if len == 0 || len > REC_MAX || check != link_check(head, h0, h1, len) {
        return None;
    }
    Some(Link { version: b[1], h0, h1, len })
}

/// Multitone `mt_link_check`: xxHash32 of nothing, seeded by the link's words, folded to 16 bits.
fn link_check(head: u16, h0: u32, h1: u32, len: u16) -> u16 {
    let x = xxh32(&[], head as u32 ^ h0 ^ h1.rotate_left(7) ^ (len as u32) << 16);
    (x ^ x >> 16) as u16
}

const P1: u32 = 0x9E37_79B1;
const P2: u32 = 0x85EB_CA77;
const P3: u32 = 0xC2B2_AE3D;
const P4: u32 = 0x27D4_EB2F;
const P5: u32 = 0x1656_67B1;

/// xxHash32 (the reference algorithm; Multitone `mt_xxh32`).
pub fn xxh32(data: &[u8], seed: u32) -> u32 {
    let le = |i: usize| u32::from_le_bytes([data[i], data[i + 1], data[i + 2], data[i + 3]]);
    let round = |v: u32, lane: u32| v.wrapping_add(lane.wrapping_mul(P2)).rotate_left(13).wrapping_mul(P1);
    let n = data.len();
    let mut k = 0;
    let mut h = if n >= 16 {
        let mut v = [seed.wrapping_add(P1).wrapping_add(P2), seed.wrapping_add(P2), seed, seed.wrapping_sub(P1)];
        while k + 16 <= n {
            for (i, vi) in v.iter_mut().enumerate() {
                *vi = round(*vi, le(k + 4 * i));
            }
            k += 16;
        }
        v[0].rotate_left(1).wrapping_add(v[1].rotate_left(7)).wrapping_add(v[2].rotate_left(12)).wrapping_add(v[3].rotate_left(18))
    } else {
        seed.wrapping_add(P5)
    };
    h = h.wrapping_add(n as u32);
    while k + 4 <= n {
        h = h.wrapping_add(le(k).wrapping_mul(P3)).rotate_left(17).wrapping_mul(P4);
        k += 4;
    }
    while k < n {
        h = h.wrapping_add((data[k] as u32).wrapping_mul(P5)).rotate_left(11).wrapping_mul(P1);
        k += 1;
    }
    h ^= h >> 15;
    h = h.wrapping_mul(P2);
    h ^= h >> 13;
    h = h.wrapping_mul(P3);
    h ^ h >> 16
}

// -- the record's fields (dn2-wishes csrc/wishes/wish.h) -------------------------------------------------------------

pub const WT_MX_ROUTES: u16 = 0x0010;
pub const WT_MX_ENV: u16 = 0x0011;
pub const WT_MX_LFO: u16 = 0x0013;
pub const WT_FLT2: u16 = 0x0015;
/// The FX 1/3 swap picks (3 bytes: A BR, B OVER, C SRR): 0 stock, else an insert type number. No field = all stock.
pub const WT_FX1: u16 = 0x0016;
pub const WT_MX_SETUP: u16 = 0x0018;
/// 1 byte, value 1: this sound's FILTER 1 ANALOG type was converted to the one-filter ANALOG (old sounds get DEL 0 once;
/// Wishes 2.0). The app keeps it as it is.
pub const WT_A1F: u16 = 0x001B;
/// Multitone's envelope: dn2-wishes' fields are section 3 of a version-2 record.
const SEC_WISHES: u16 = 3;
const TAG_NUMBER: u16 = 0x3fff;

/// A field's value in a record (version 1: our fields alone; version 2: inside section 3). `None` = no field.
pub fn field(rec: &[u8], version: u8, tag: u16) -> Option<&[u8]> {
    let ours = if version == 2 { tlv_find(rec, |t| t & TAG_NUMBER == SEC_WISHES)? } else { rec };
    tlv_find(ours, |t| t == tag)
}

/// Multitone's kernel: section 1 of a version-2 record (`spec/envelope.md`).
const SEC_KERNEL: u16 = 1;
/// The kernel's WTYPE field (tag 0x4006, bit 14 the tie to the stock part): a sound's wide machine, `(owner & 0x7F) << 9 |
/// machine` (Multitone `spec/envelope.md` 3.1).
const KT_WTYPE: u16 = 0x0006;

/// A sound record's WTYPE (u16), if it has one: only a version-2 record (an envelope) carries the kernel's section.
pub fn wtype(rec: &[u8], version: u8) -> Option<u16> {
    if version != 2 {
        return None;
    }
    let kernel = tlv_find(rec, |t| t & TAG_NUMBER == SEC_KERNEL)?;
    match tlv_find(kernel, |t| t & TAG_NUMBER == KT_WTYPE)? {
        &[hi, lo] => Some(u16::from_be_bytes([hi, lo])),
        _ => None,
    }
}

/// A stored machine byte that names a wide machine (0x80..0xFE; 255 is stock's own value): the sound's record says which
/// (its WTYPE). The DN2's kit read gives a wide sound this byte, never its runtime type 64..95.
pub fn is_wide_byte(b: u8) -> bool {
    b & 0x80 != 0 && b != 0xFF
}

/// The wide machine a stored byte and its WTYPE name: (lamp owner, machine). The byte holds `0x80 | owner >> 7`, WTYPE the
/// owner's low 7 bits and the 9-bit machine (spec/envelope.md 3.1).
pub fn wide_machine(byte: u8, wtype: u16) -> Option<(u16, u16)> {
    is_wide_byte(byte).then(|| (((byte & 0x7F) as u16) << 7 | wtype >> 9, wtype & 0x1FF))
}

fn tlv_find(rec: &[u8], want: impl Fn(u16) -> bool) -> Option<&[u8]> {
    let mut k = 0;
    while k + 4 <= rec.len() {
        let t = u16::from_be_bytes([rec[k], rec[k + 1]]);
        let n = u16::from_be_bytes([rec[k + 2], rec[k + 3]]) as usize;
        let v = rec.get(k + 4..k + 4 + n)?;
        if want(t) {
            return Some(v);
        }
        k += 4 + n;
    }
    None
}

/// Where a parameter's value sits in the record.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum At {
    /// Byte `i` of field `tag`.
    Byte(u16, usize),
    /// Byte `i` of field `tag`, stored as `127 - knob` (ENV2's / LFO 4's DEP: 0 = +63 = 100 %).
    Inverted(u16, usize),
    /// The slot of the first route from matrix source `s` in WT_MX_ROUTES (ENV2's and LFO 4's DEST), 0 = none.
    FirstRoute(u8),
}

/// One parameter of FILTER 2, ENV2 or LFO 4, as the DN2 shows it.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct WishParam {
    pub short: &'static str,
    pub name: &'static str,
    /// The DN2's knob place on its page.
    pub place: &'static str,
    pub min: f32,
    pub max: f32,
    /// The value when the sound has no field (dn2-wishes' defaults).
    pub default: f32,
    pub at: At,
}

const fn wp(short: &'static str, name: &'static str, place: &'static str, max: f32, default: f32, at: At) -> WishParam {
    WishParam { short, name, place, min: 0.0, max, default, at }
}

/// FILTER 2, WT_FLT2 (20 bytes; `csrc/filter2/f2.h` V_*, defaults `f2.c` DEF). No field = TYPE OFF.
/// Places: FLTR 3/4 = filter 1's FLTR 1/2 for the type; FLTR 2/4 (filter 1's second page) has DEL on A and, while FILTER 2
/// is on, ROUT (PAR) on B and MIX on C; FLTR 4/4 has DEL on A, B empty, DRIV on C (wishes claude/a2nofilt, 2026-12-20).
/// The field is version 3 since Wishes 2.0: a version-2 field with an ANALOG type is read by the DN2 with DEL 0.
pub const FILTER2: &[WishParam] = &[
    wp("TYPE", "Filter 2 type (FILTER 2 SEL)", "SEL", 11.0, 0.0, At::Byte(WT_FLT2, 0)),
    wp("FREQ", "Frequency", "3E", 127.0, 127.0, At::Byte(WT_FLT2, 8)),
    wp("RES", "Resonance / Gain / Feedback (by type)", "3F", 127.0, 0.0, At::Byte(WT_FLT2, 7)),
    wp("G", "The type's third knob (TYPE, Q, LPF, MODE)", "3G", 127.0, 0.0, At::Byte(WT_FLT2, 1)),
    wp("ENV", "Env. depth (64 = 0)", "3H", 127.0, 64.0, At::Byte(WT_FLT2, 4)),
    wp("ATK", "Attack", "3A", 127.0, 0.0, At::Byte(WT_FLT2, 10)),
    wp("DEC", "Decay", "3B", 127.0, 64.0, At::Byte(WT_FLT2, 11)),
    wp("SUS", "Sustain", "3C", 127.0, 0.0, At::Byte(WT_FLT2, 12)),
    wp("REL", "Release", "3D", 127.0, 64.0, At::Byte(WT_FLT2, 13)),
    wp("DEL", "Env. delay", "4A", 127.0, 0.0, At::Byte(WT_FLT2, 14)),
    wp("MIX", "Mix", "2C", 127.0, 127.0, At::Byte(WT_FLT2, 5)),
    wp("PAR", "Routing 0 SER, 1 PAR (ROUT)", "2B", 1.0, 0.0, At::Byte(WT_FLT2, 6)),
    wp("DRIV", "Drive", "4C", 127.0, 0.0, At::Byte(WT_FLT2, 2)),
    wp("KEY.T", "Key tracking %", "4", 100.0, 0.0, At::Byte(WT_FLT2, 3)),
    wp("RSET", "Env. reset", "4", 1.0, 0.0, At::Byte(WT_FLT2, 15)),
    wp("BASE", "Base", "4", 127.0, 0.0, At::Byte(WT_FLT2, 16)),
    wp("WDTH", "Width", "4", 127.0, 127.0, At::Byte(WT_FLT2, 17)),
    wp("BW.RT", "Base-width routing 0 PRE, 1 POST", "4", 1.0, 0.0, At::Byte(WT_FLT2, 18)),
];

/// FILTER 2's TYPE values (`f2.h`): 0 OFF, then filter 1's types.
pub const FILTER2_TYPES: [&str; 12] = ["OFF", "MULTI-MODE", "LOWPASS 4", "EQUALIZER", "COMB -", "LEGACY LP/HP", "COMB +", "SVF", "LADR", "OTA", "DIOD", "MS20"];

/// Matrix source 4 is ENV2 (or LFO 4 when ENV2 is OFF).
pub const SRC_ENV2: u8 = 4;

/// ENV2, WT_MX_ENV (8 bytes: ATK HOLD DEC SUS REL MODE RSET H; `csrc/matrix/env2_page.c`). No field = stock's AMP
/// envelope defaults (records 62..66, 73, 74), H 100 %. The page is AMP 2/2 (ADSR places; AHD: B HOLD, C DEC).
pub const ENV2: &[WishParam] = &[
    wp("ATK", "Attack", "A", 127.0, 8.0, At::Byte(WT_MX_ENV, 0)),
    wp("HOLD", "Hold (AHD)", "B", 127.0, 127.0, At::Byte(WT_MX_ENV, 1)),
    wp("DEC", "Decay", "B", 127.0, 32.0, At::Byte(WT_MX_ENV, 2)),
    wp("SUS", "Sustain", "C", 127.0, 96.0, At::Byte(WT_MX_ENV, 3)),
    wp("REL", "Release", "D", 127.0, 24.0, At::Byte(WT_MX_ENV, 4)),
    wp("RSET", "Reset 0 off, 1 on, 2 OFF (= LFO 4)", "E", 2.0, 1.0, At::Byte(WT_MX_ENV, 6)),
    wp("MODE", "Mode 0 AHD, 1 ADSR", "F", 1.0, 1.0, At::Byte(WT_MX_ENV, 5)),
    wp("DEST", "First route's destination (slot)", "G", 255.0, 0.0, At::FirstRoute(SRC_ENV2)),
    wp("DEP", "Attenuverter (64 = 0, 127 = 100 %)", "H", 127.0, 127.0, At::Inverted(WT_MX_ENV, 7)),
];

/// ENV2's RSET byte value that turns ENV2 off and LFO 4 on (`matrix.c` K_LFO4).
pub const ENV2_OFF_LFO4: u8 = 2;

/// LFO 4: the same WT_MX_ENV bytes while byte 6 = 2 (`env2_page.c`, matrix.md "LFO 4"); LFO1's records' ranges.
/// The page is MOD 4/4. DEST is the first route from source 4.
pub const LFO4: &[WishParam] = &[
    wp("SPD", "Speed", "A", 127.0, 112.0, At::Byte(WT_MX_ENV, 0)),
    wp("MULT", "Multiplier", "B", 23.0, 1.0, At::Byte(WT_MX_ENV, 1)),
    wp("FADE", "Fade in/out", "C", 127.0, 64.0, At::Byte(WT_MX_ENV, 2)),
    wp("DEST", "First route's destination (slot)", "D", 255.0, 0.0, At::FirstRoute(SRC_ENV2)),
    wp("WAVE", "Waveform", "E", 6.0, 1.0, At::Byte(WT_MX_ENV, 3)),
    wp("SPH", "Start phase (SLEW when WAVE is RND)", "F", 127.0, 0.0, At::Byte(WT_MX_ENV, 4)),
    wp("MODE", "Trig mode", "G", 4.0, 0.0, At::Byte(WT_MX_ENV, 5)),
    wp("DEP", "Attenuverter (64 = 0, 127 = 100 %)", "H", 127.0, 127.0, At::Inverted(WT_MX_ENV, 7)),
];

/// A parameter's 0..127 value in a record (`rec`, its link version), `None` when its field is absent.
pub fn value(rec: &[u8], version: u8, p: &WishParam) -> Option<u8> {
    match p.at {
        At::Byte(tag, i) => field(rec, version, tag)?.get(i).copied(),
        At::Inverted(tag, i) => field(rec, version, tag)?.get(i).map(|b| 127 - (*b).min(127)),
        At::FirstRoute(s) => routes(field(rec, version, WT_MX_ROUTES)?).into_iter().find(|r| r.source == s).map(|r| r.dest),
    }
}

/// One route of WT_MX_ROUTES (4 bytes: source, destination, depth u16 BE; `csrc/matrix/matrix.c`).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Route {
    /// 0 LFO1, 1 LFO2, 2 LFO3, 3 ENV1, 4 ENV2 (LFO 4 when ENV2 is OFF).
    pub source: u8,
    /// 25..100 a sound parameter's slot; 0xC0.. the inserts' knobs; 0xCE.. FILTER 2's; 0xDC SPREAD; 0xE0.. ENV2's.
    pub dest: u8,
    /// Stock DEP's units, 0..0x7ffe; 0x4000 adds nothing.
    pub depth: u16,
    pub muted: bool,
}

const MX_MUTED: u8 = 0x80;
const MX_FIRST: u8 = 0x40;
const MX_SRCS: u8 = 5;

/// The routes of a WT_MX_ROUTES value, in record order. "LFO l's first route muted" marks (0xC0 | l) are not
/// routes (the route itself is the sound's stock DEST and DEP) and are left out, as are unknown sources.
pub fn routes(v: &[u8]) -> Vec<Route> {
    v.as_chunks::<4>()
        .0
        .iter()
        .filter(|e| e[0] & (MX_MUTED | MX_FIRST) != (MX_MUTED | MX_FIRST) && e[0] & !MX_MUTED < MX_SRCS)
        .map(|e| Route { source: e[0] & !MX_MUTED, dest: e[1], depth: u16::from_be_bytes([e[2], e[3]]), muted: e[0] & MX_MUTED != 0 })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::kit::{SOUND_BASE, SOUND_LEN};

    const KIT: &[u8] = include_bytes!("../../../testdata/kit_probe.raw");
    const KIT0: &[u8] = include_bytes!("../../../testdata/kit-with-links.raw");

    fn rec(kit: &[u8], t: usize) -> &[u8] {
        &kit[SOUND_BASE + SOUND_LEN * t..SOUND_BASE + SOUND_LEN * (t + 1)]
    }

    #[test]
    fn xxh32_matches_the_reference() {
        // vectors from Multitone's conformance model (mtkit/mtdata.py xxh32)
        assert_eq!(xxh32(b"", 0), 0x02cc_5d05);
        assert_eq!(xxh32(b"a", 0), 0x550d_7456);
        assert_eq!(xxh32(b"abc", 0), 0x32d1_53ff);
        let forty: Vec<u8> = (0..40).collect();
        assert_eq!(xxh32(&forty, 0x1234_5678), 0x826b_af60);
    }

    #[test]
    fn the_link_lane_is_the_lfo_regions_first_cells() {
        assert_eq!(LINK_CELLS, [36, 44, 52, 60, 68, 76, 84]);
    }

    #[test]
    fn captured_kits_carry_links_on_some_sounds() {
        // kit_probe.raw: T1 (MIDI) and T4 linked, every other sound none
        let t1 = sound_link(rec(KIT, 0)).unwrap();
        assert_eq!(t1, Link { version: 1, h0: 0x5def_5497, h1: 0xf02d_949c, len: 16 });
        let t4 = sound_link(rec(KIT, 3)).unwrap();
        assert_eq!((t4.h0, t4.h1, t4.len), (0xbbae_e49e, 0x51cf_5ea0, 16));
        for t in [1, 2, 4, 5, 6, 15] {
            assert_eq!(sound_link(rec(KIT, t)), None, "T{}", t + 1);
        }
        // the earlier read (obj2): T4 had none, T7 and T16 had T4's later link
        assert_eq!(sound_link(rec(KIT0, 3)), None);
        assert_eq!(sound_link(rec(KIT0, 6)), Some(t4));
        assert_eq!(sound_link(rec(KIT0, 15)), Some(t4));
        assert_eq!(kit_link(KIT), None);
    }

    #[test]
    fn a_damaged_link_is_no_link() {
        let mut r = rec(KIT, 0).to_vec();
        r[45] ^= 1; // a hash byte: the check fails
        assert_eq!(sound_link(&r), None);
        let mut r = rec(KIT, 0).to_vec();
        r[37] = 3; // link version 3: unknown
        assert_eq!(sound_link(&r), None);
    }

    fn tlv(fields: &[(u16, &[u8])]) -> Vec<u8> {
        fields.iter().flat_map(|(t, v)| [&t.to_be_bytes()[..], &(v.len() as u16).to_be_bytes()[..], v].concat()).collect()
    }

    #[test]
    fn fields_are_found_in_both_record_versions() {
        let env = [10u8, 127, 30, 90, 20, 1, 1, 0];
        let flt = [7u8, 13, 0, 0, 64, 127, 0, 20, 90, 0, 0, 64, 0, 64, 0, 0, 0, 127, 0, 2];
        // ENV2 first route into slot 40, depth +16; an LFO1 route muted into slot 50; LFO2's first-route mark
        let rts = [4u8, 40, 0x48, 0x00, 0x80, 50, 0x50, 0x00, 0xC1, 46, 0x40, 0x00];
        let v1 = tlv(&[(WT_MX_ROUTES, &rts), (WT_MX_ENV, &env), (WT_FLT2, &flt)]);
        let v2 = tlv(&[(1, &tlv(&[(1, b"x")])), (SEC_WISHES, &v1)]);
        for (rec, ver) in [(&v1, 1u8), (&v2, 2u8)] {
            assert_eq!(field(rec, ver, WT_MX_ENV), Some(&env[..]));
            assert_eq!(field(rec, ver, WT_MX_LFO), None);
            let get = |set: &[WishParam], short: &str| value(rec, ver, set.iter().find(|p| p.short == short).unwrap());
            assert_eq!(get(FILTER2, "TYPE"), Some(7));
            assert_eq!(get(FILTER2, "FREQ"), Some(90));
            assert_eq!(get(FILTER2, "RES"), Some(20));
            assert_eq!(get(FILTER2, "WDTH"), Some(127));
            assert_eq!(get(ENV2, "ATK"), Some(10));
            assert_eq!(get(ENV2, "DEP"), Some(127)); // stored 0 = 100 %
            assert_eq!(get(ENV2, "DEST"), Some(40));
            assert_eq!(get(LFO4, "WAVE"), Some(90)); // the same byte as ENV2's SUS
        }
        let r = routes(field(&v1, 1, WT_MX_ROUTES).unwrap());
        assert_eq!(r.len(), 2);
        assert_eq!(r[1], Route { source: 0, dest: 50, depth: 0x5000, muted: true });
    }

    #[test]
    fn a_wide_sound_names_its_machine_by_byte_and_wtype() {
        // TERRAIN (test owner 0x3F7F, machine 404): byte 0xFE, WTYPE (0x7F << 9 | 404) in the kernel's section, tag 0x4006
        let wt = (0x7Fu16 << 9 | 404).to_be_bytes();
        let v2 = tlv(&[(0x4001, &tlv(&[(0x0002, b"ab"), (0x4006, &wt)])), (SEC_WISHES, &tlv(&[(WT_MX_ENV, &[0; 8])]))]);
        let w = wtype(&v2, 2).unwrap();
        assert_eq!(wide_machine(0xFE, w), Some((0x3F7F, 404)));
        assert_eq!(wide_machine(0xC0, 3), Some((0x2000, 3)), "Wishes' owner 0x2000");
        assert_eq!(wtype(&v2, 1), None, "a version-1 record has no kernel section");
        assert_eq!(wtype(&tlv(&[(1, &tlv(&[(0x4006, b"x")]))]), 2), None, "WTYPE is 2 bytes");
        assert_eq!((wide_machine(0x33, w), wide_machine(0xFF, w)), (None, None), "narrow bytes and stock's 255");
        assert!(is_wide_byte(0x80) && is_wide_byte(0xFE) && !is_wide_byte(0x7F) && !is_wide_byte(0xFF));
    }

    #[test]
    fn no_field_is_none_and_defaults_are_the_firmwares() {
        assert_eq!(value(&[], 1, &FILTER2[0]), None);
        let d = |set: &[WishParam], s: &str| set.iter().find(|p| p.short == s).unwrap().default;
        assert_eq!((d(FILTER2, "TYPE"), d(FILTER2, "ENV"), d(FILTER2, "MIX"), d(FILTER2, "DEC")), (0.0, 64.0, 127.0, 64.0));
        assert_eq!((d(ENV2, "ATK"), d(ENV2, "HOLD"), d(ENV2, "DEC"), d(ENV2, "SUS"), d(ENV2, "REL")), (8.0, 127.0, 32.0, 96.0, 24.0));
        // every FILTER 2 byte 0..18 is used once (19 is the version)
        let mut bytes: Vec<usize> = FILTER2.iter().filter_map(|p| if let At::Byte(_, i) = p.at { Some(i) } else { None }).collect();
        bytes.sort();
        assert_eq!(bytes, (0..19).filter(|i| *i != 9).collect::<Vec<_>>()); // 9 = FREQ's fine byte
    }
}
