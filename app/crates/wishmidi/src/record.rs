// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! A wishes record, decoded with the layouts `obclient::wishes` already defines.
//!
//! The record (TLV, `csrc/wishes/tlv.c`) is checked against its link first: length and the two xxHash32 words
//! (seeds 'WISH' and 'N2MX', `src/dnfw/wishes/record.py hash_of`). Then FILTER 2 (WT_FLT2, 20 B), ENV2 / LFO 4
//! (WT_MX_ENV, 8 B), the matrix routes (WT_MX_ROUTES, 4 B each) and the LFO attenuverters (WT_MX_LFO, 12 B:
//! per LFO 1..3 `u16 A, u16 D`, `csrc/matrix/atten.c`) are read out of it.

use obclient::wishes::{self, Link, Route, WishParam};

/// 'WISH' and 'N2MX' as big-endian words (`csrc/wishes/tlv.c` TAG4).
const SEED0: u32 = u32::from_be_bytes(*b"WISH");
const SEED1: u32 = u32::from_be_bytes(*b"N2MX");

/// The record's hash words.
pub fn hash_of(rec: &[u8]) -> (u32, u32) {
    (wishes::xxh32(rec, SEED0), wishes::xxh32(rec, SEED1))
}

/// Whether `rec` is the record `link` names (length and both hash words).
pub fn matches(link: &Link, rec: &[u8]) -> bool {
    rec.len() == link.len as usize && hash_of(rec) == (link.h0, link.h1)
}

/// `csrc/wishes/tlv.c` `wish_tlv_valid` / `record.py valid`: fields (tag u16, length u16, value) in strictly
/// ascending tag order, filling the record exactly.
pub fn spelled_ok(rec: &[u8]) -> bool {
    let (mut i, mut last) = (0usize, -1i32);
    if rec.is_empty() || rec.len() > wishes::REC_MAX as usize {
        return false;
    }
    while i < rec.len() {
        if i + 4 > rec.len() {
            return false;
        }
        let tag = u16::from_be_bytes([rec[i], rec[i + 1]]);
        let n = u16::from_be_bytes([rec[i + 2], rec[i + 3]]) as usize;
        if i32::from(tag) <= last || i + 4 + n > rec.len() {
            return false;
        }
        last = i32::from(tag);
        i += 4 + n;
    }
    true
}

/// One parameter as the DN2 shows it.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct ParamValue {
    pub param: &'static WishParam,
    /// 0..127 (or the field's own range); `None` = the record has no such field (the firmware's default applies).
    pub value: Option<u8>,
}

impl ParamValue {
    /// The value the DN2 shows: the record's, else the firmware's default.
    pub fn shown(&self) -> f32 {
        self.value.map(f32::from).unwrap_or(self.param.default)
    }
}

/// One LFO's attenuverter (WT_MX_LFO).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Attenuverter {
    /// 1..3.
    pub lfo: u8,
    /// A as last saved: stock's DEP cell as the knob has it (the high byte is the knob, 64 = 0) **[I]**.
    pub a: u16,
    /// D: the LFO's first route's depth, stock's DEP units (0x4000 adds nothing).
    pub depth: u16,
}

/// Which of the two sources the record's WT_MX_ENV field is.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Env4 {
    Env2,
    Lfo4,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Decoded {
    pub link: Link,
    /// FILTER 2: `None` = no WT_FLT2 field (TYPE OFF).
    pub filter2: Option<Vec<ParamValue>>,
    /// FILTER 2's FREQ with its fine byte (u16, x 256), when the field is there.
    pub filter2_freq16: Option<u16>,
    /// WT_MX_ENV is ENV2's, or LFO 4's while its RSET byte is 2.
    pub env4: Env4,
    /// ENV2's or LFO 4's parameters (whichever `env4` says); every value `None` when the field is absent.
    pub env4_params: Vec<ParamValue>,
    pub routes: Vec<Route>,
    /// LFO1..3's "first route muted" marks (`0xC0 | l` entries of WT_MX_ROUTES, `csrc/matrix/routes.c`): the DEST
    /// slot that was muted. The mark mutes the first route only while the sound's DEST is still that slot.
    pub first_marks: [Option<u8>; 3],
    pub attenuverters: Option<[Attenuverter; 3]>,
    /// The FX 1/3 swap picks (A BR, B OVER, C SRR; 0 = stock). No field = all stock.
    pub fx1: [u8; 3],
    /// Tags of the record's fields (version 1: its own; version 2: those inside section 3).
    pub tags: Vec<u16>,
    /// The kernel's WTYPE (a sound on a wide machine: with the stored byte 0x80..0xFE it names the lamp's machine).
    pub wtype: Option<u16>,
}

fn values(rec: &[u8], version: u8, set: &'static [WishParam]) -> Vec<ParamValue> {
    set.iter().map(|p| ParamValue { param: p, value: wishes::value(rec, version, p) }).collect()
}

/// Reads the fields of a record whose link says `link`. Does not check the hash (see [`matches`]).
pub fn decode(link: Link, rec: &[u8]) -> Decoded {
    let v = link.version;
    let filter2_field = wishes::field(rec, v, wishes::WT_FLT2);
    let env = wishes::field(rec, v, wishes::WT_MX_ENV);
    let env4 = if env.and_then(|e| e.get(6)).copied() == Some(wishes::ENV2_OFF_LFO4) { Env4::Lfo4 } else { Env4::Env2 };
    let atten = wishes::field(rec, v, wishes::WT_MX_LFO).filter(|f| f.len() >= 12).map(|f| {
        let w = |i: usize| u16::from_be_bytes([f[i], f[i + 1]]);
        [0usize, 1, 2].map(|l| Attenuverter { lfo: l as u8 + 1, a: w(4 * l), depth: w(4 * l + 2) })
    });
    let ours = if v == 2 { section3(rec) } else { Some(rec) };
    Decoded {
        link,
        filter2: filter2_field.map(|_| values(rec, v, wishes::FILTER2)),
        filter2_freq16: filter2_field.and_then(|f| Some(u16::from_be_bytes([*f.get(8)?, *f.get(9)?]))),
        env4,
        env4_params: values(rec, v, if env4 == Env4::Lfo4 { wishes::LFO4 } else { wishes::ENV2 }),
        routes: wishes::field(rec, v, wishes::WT_MX_ROUTES).map(wishes::routes).unwrap_or_default(),
        first_marks: wishes::field(rec, v, wishes::WT_MX_ROUTES).map(first_marks).unwrap_or_default(),
        attenuverters: atten,
        fx1: wishes::field(rec, v, wishes::WT_FX1).filter(|f| f.len() >= 3).map(|f| [f[0], f[1], f[2]]).unwrap_or([0; 3]),
        tags: ours.map(tags_of).unwrap_or_default(),
        wtype: wishes::wtype(rec, v),
    }
}

/// The marks `0xC0 | l` (l 0..2) of a WT_MX_ROUTES value: LFO l's first route muted, byte 1 the DEST it muted
/// (`routes.c` mxr_is_mark, mxr_mark_at: the first mark of an LFO counts).
fn first_marks(v: &[u8]) -> [Option<u8>; 3] {
    let mut out = [None; 3];
    for e in v.chunks_exact(4) {
        let l = (e[0] & 3) as usize;
        if e[0] & 0xC0 == 0xC0 && l < 3 && out[l].is_none() {
            out[l] = Some(e[1]);
        }
    }
    out
}

fn section3(rec: &[u8]) -> Option<&[u8]> {
    let mut k = 0;
    while k + 4 <= rec.len() {
        let t = u16::from_be_bytes([rec[k], rec[k + 1]]);
        let n = u16::from_be_bytes([rec[k + 2], rec[k + 3]]) as usize;
        let v = rec.get(k + 4..k + 4 + n)?;
        if t & 0x3fff == 3 {
            return Some(v);
        }
        k += 4 + n;
    }
    None
}

fn tags_of(rec: &[u8]) -> Vec<u16> {
    let mut out = Vec::new();
    let mut k = 0;
    while k + 4 <= rec.len() {
        out.push(u16::from_be_bytes([rec[k], rec[k + 1]]));
        k += 4 + u16::from_be_bytes([rec[k + 2], rec[k + 3]]) as usize;
    }
    out
}

fn line(s: &mut String, name: &str, ps: &[ParamValue]) {
    let cells: Vec<String> = ps
        .iter()
        .map(|p| match p.value {
            Some(x) => format!("{}={}", p.param.short, x),
            None => format!("{}=({})", p.param.short, p.param.default),
        })
        .collect();
    s.push_str(&format!("  {name}: {}\n", cells.join(" ")));
}

/// A multi-line text of a decoded record, for the headless option.
pub fn report(d: &Decoded) -> String {
    let mut s = format!("record {:08x}{:08x} ({} B, link v{}); fields {:04x?}\n", d.link.h0, d.link.h1, d.link.len, d.link.version, d.tags);
    if let Some(w) = d.wtype {
        s.push_str(&format!("  WTYPE {w:#06x}: a wide machine, owner low bits {:#04x}, machine {}\n", w >> 9, w & 0x1FF));
    }
    match &d.filter2 {
        Some(f) => line(&mut s, "FILTER 2", f),
        None => s.push_str("  FILTER 2: no field (TYPE OFF)\n"),
    }
    let name = if d.env4 == Env4::Lfo4 { "LFO 4" } else { "ENV2" };
    line(&mut s, name, &d.env4_params);
    if d.routes.is_empty() {
        s.push_str("  routes: none\n");
    }
    for r in &d.routes {
        s.push_str(&format!("  route: source {} -> slot {} depth {:#06x}{}\n", r.source, r.dest, r.depth, if r.muted { " (muted)" } else { "" }));
    }
    for (l, m) in d.first_marks.iter().enumerate() {
        if let Some(slot) = m {
            s.push_str(&format!("  LFO{} first route muted (DEST slot {slot})\n", l + 1));
        }
    }
    match &d.attenuverters {
        Some(a) => {
            for x in a {
                s.push_str(&format!("  LFO{} attenuverter: A {:#06x} (knob {}), first route depth {:#06x}\n", x.lfo, x.a, x.a >> 8, x.depth));
            }
        }
        None => s.push_str("  LFO attenuverters: no field\n"),
    }
    s
}

#[cfg(test)]
mod tests {
    use super::*;

    /// dn2-wishes' own hash code (`record.py hash_of`) over this record, run on 2026-12-17 (see the module test below).
    const REC: &str = "0010000c0428480080325000c12e4000001100080a7f1e5a140101000013000c400048003f8050004000400000150014070d0000407f00145a80004000400000007f0002";

    fn rec() -> Vec<u8> {
        (0..REC.len() / 2).map(|i| u8::from_str_radix(&REC[2 * i..2 * i + 2], 16).unwrap()).collect()
    }

    fn link() -> Link {
        Link { version: 1, h0: 0x7087_26e7, h1: 0xea37_4603, len: 68 }
    }

    #[test]
    fn the_hash_is_the_python_clients() {
        assert_eq!(hash_of(&rec()), (0x7087_26e7, 0xea37_4603));
        assert!(matches(&link(), &rec()));
        let mut bad = rec();
        bad[30] ^= 1;
        assert!(!matches(&link(), &bad));
        assert!(!matches(&link(), &rec()[..67]));
        assert!(spelled_ok(&rec()));
        assert!(!spelled_ok(&rec()[..67]));
        assert!(!spelled_ok(&[0, 0x11, 0, 0, 0, 0x10, 0, 0])); // tags not ascending
    }

    #[test]
    fn the_fields_are_read_out() {
        let d = decode(link(), &rec());
        assert_eq!(d.tags, [0x10, 0x11, 0x13, 0x15]);
        let f = d.filter2.as_ref().unwrap();
        let get = |ps: &[ParamValue], s: &str| ps.iter().find(|p| p.param.short == s).unwrap().value;
        assert_eq!((get(f, "TYPE"), get(f, "G"), get(f, "ENV"), get(f, "RES"), get(f, "FREQ"), get(f, "DEC")), (Some(7), Some(13), Some(64), Some(20), Some(90), Some(64)));
        assert_eq!(d.filter2_freq16, Some(90 * 256 + 128));
        assert_eq!(d.env4, Env4::Env2);
        assert_eq!((get(&d.env4_params, "ATK"), get(&d.env4_params, "SUS"), get(&d.env4_params, "DEP"), get(&d.env4_params, "DEST")), (Some(10), Some(90), Some(127), Some(40)));
        assert_eq!(d.routes.len(), 2);
        assert_eq!(d.routes[0], Route { source: 4, dest: 40, depth: 0x4800, muted: false });
        assert_eq!(d.routes[1], Route { source: 0, dest: 50, depth: 0x5000, muted: true });
        // the third entry, c1 2e 40 00: LFO2's first route (DEST slot 46) muted
        assert_eq!(d.first_marks, [None, Some(46), None]);
        assert_eq!(first_marks(&[0xC2, 30, 0x40, 0, 0xC2, 31, 0x40, 0, 0xC3, 9, 0, 0]), [None, None, Some(30)], "first mark of an LFO; l 3 is none");
        let a = d.attenuverters.unwrap();
        assert_eq!(a[0], Attenuverter { lfo: 1, a: 0x4000, depth: 0x4800 });
        assert_eq!(a[1], Attenuverter { lfo: 2, a: 0x3f80, depth: 0x5000 });
        assert_eq!(a[2], Attenuverter { lfo: 3, a: 0x4000, depth: 0x4000 });
        let text = report(&d);
        assert!(text.contains("FILTER 2: TYPE=7") && text.contains("ENV2: ATK=10") && text.contains("LFO2 attenuverter"), "{text}");
    }

    #[test]
    fn lfo4_is_env2_with_rset_2_and_missing_fields_are_none() {
        let mut r = rec();
        let at = 4 + 12 + 4 + 6; // routes (12 B), then WT_MX_ENV's value: byte 6 = RSET
        r[at] = 2;
        let d = decode(link(), &r);
        assert_eq!(d.env4, Env4::Lfo4);
        assert!(d.env4_params.iter().any(|p| p.param.short == "SPD"));
        let empty = decode(link(), &[]);
        assert!(empty.filter2.is_none() && empty.attenuverters.is_none() && empty.routes.is_empty());
        assert!(empty.env4_params.iter().all(|p| p.value.is_none()));
        assert_eq!(empty.env4_params[0].shown(), 8.0); // ENV2 ATK's default
    }

    #[test]
    fn a_version_2_record_reads_section_3() {
        let inner = rec();
        let mut v2 = Vec::new();
        v2.extend_from_slice(&[0x00, 0x01, 0x00, 0x02, 0xAA, 0xBB, 0x00, 0x03]);
        v2.extend_from_slice(&(inner.len() as u16).to_be_bytes());
        v2.extend_from_slice(&inner);
        let d = decode(Link { version: 2, ..link() }, &v2);
        assert_eq!(d.tags, [0x10, 0x11, 0x13, 0x15]);
        assert!(d.filter2.is_some() && d.attenuverters.is_some());
    }
}
