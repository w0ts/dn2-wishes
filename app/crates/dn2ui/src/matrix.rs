// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The dn2-wishes modulation matrix of one track, as the app reads it (read-only: dn2-wishes has no remote route
//! write; see "Writing" below).
//!
//! A track's routes (dn2-wishes `csrc/matrix/routes.c`, `matrix.c`, the User 2026-11-18: "the matrix is the truth"):
//! - **LFO1-3's first route** is stock's DEST and DEP cells of the sound (Overbridge ids 0x0052/0x0057, 0x005c/0x0061,
//!   0x0066/0x006b). Its own depth is the record's WT_MX_LFO D when the field is there (DEP is then the LFO's
//!   attenuverter, `atten.c`), else DEP [R]. A mark `0xC0 | l` in WT_MX_ROUTES mutes it while DEST is still the slot
//!   the mark names (`routes.c` mxr_first_muted) [R].
//! - **The record's routes** (WT_MX_ROUTES, 4 bytes: source, destination code, depth u16): sources 0 LFO1, 1 LFO2,
//!   2 LFO3, 3 ENV1 (stock's AMP envelope), 4 ENV2 (or LFO 4 while ENV2's RSET byte is 2). Bit 7 of the source:
//!   muted [R].
//! - **Limits** [R]: LFO1-3 share a pool of 11 (their three DESTs and the record's LFO routes, `routes.h` MXR_POOL);
//!   the frame hears the record's first 8 LFO routes in record order (`matrix.c` MX_LFO; an older record's extra
//!   routes are kept, listed and silent); ENV1 and ENV2 have 4 each (ENV_CAP). An LFO's controls (slots 1..24) can
//!   only be an LFO's first route; ENV2 never into its own knobs (0xE0..0xE7); the inserts', FILTER 2's, SPREAD's
//!   and ENV2's knobs are record routes only.
//! - **Depth**: stock DEP's units, 0..0x7ffe, 0x4000 adds nothing; the DN2 prints `(depth - 0x4000) / 256` as "%+d"
//!   (`dest_pop.c`, `routes_pop.c`) [R].
//!
//! **Writing** [R]: every route edit in the firmware is made by the DN2's own popups (`dest_pop.c`, `routes_pop.c`,
//! through `mxr_put` -> `wish_put` on the live sound). The SysEx PUT (12) only files a record on the +Drive and fills
//! sounds already waiting for that hash; it never changes a live sound's record or link (`store.c` put_rx,
//! travel_poll, fill). No live-control command touches the matrix. So [`check_add`](TrackMatrix::check_add) and the
//! UI's edit intents (`matrix_ui::MatrixEdit`) describe what the firmware would allow; nothing sends them.

use crate::format::dest_text;
use obclient::{Catalog, Param};
use wishmidi::record::Env4;
use wishmidi::Decoded;

/// A depth that adds nothing, and the top of a depth (stock DEP's units).
pub const NONE: u16 = 0x4000;
pub const DEP_TOP: u16 = 0x7FFE;
/// LFO1-3's shared pool (`routes.h` MXR_POOL: 8 record routes + the three DESTs).
pub const LFO_POOL: usize = 11;
/// The record's LFO routes the frame hears (`matrix.c` MX_LFO).
pub const LFO_HEARD: usize = 8;
/// Each envelope's routes (`matrix.c` MX_ENVR, `routes_pop.c` ENV_CAP).
pub const ENV_CAP: usize = 4;
/// The depth the DN2 gives a route made with YES on an empty row: +32 (`routes_pop.c` YES_DEPTH).
pub const NEW_DEPTH: u16 = depth_of(32);
/// Overbridge ids of LFO1-3's DEST and DEP (records 78/83, 88/93, 98/103; design/params.json).
pub const LFO_DEST_IDS: [u16; 3] = [0x0052, 0x005c, 0x0066];
pub const LFO_DEP_IDS: [u16; 3] = [0x0057, 0x0061, 0x006b];

/// Destination codes above the voice row's slots (`matrix.c`).
pub const INS_DEST: u8 = 0xC0;
pub const F2_DEST: u8 = 0xCE;
pub const SP_DEST: u8 = 0xDC;
pub const E2_DEST: u8 = 0xE0;
/// FILTER 2's kinds, destination 0xCE + k (`csrc/filter2/f2.h`); "" = no destination (TYPE retired, the pad).
const F2_NAMES: [&str; 14] = ["", "G", "DRIV", "KEY.T", "FREQ", "RES", "ENV", "MIX", "ATK", "DEC", "SUS", "REL", "DEL", ""];
/// ENV2's knobs, destination 0xE0 + k (`matrix.c` MX_E2_DEST).
const E2_NAMES: [&str; 8] = ["ATK", "HOLD", "DEC", "SUS", "REL", "MODE", "RSET", "H"];

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum Source {
    Lfo1,
    Lfo2,
    Lfo3,
    Env1,
    Env2,
}

impl Source {
    pub const ALL: [Source; 5] = [Source::Lfo1, Source::Lfo2, Source::Lfo3, Source::Env1, Source::Env2];

    pub fn from_byte(b: u8) -> Option<Source> {
        Source::ALL.get(b as usize).copied()
    }

    pub fn byte(self) -> u8 {
        self as u8
    }

    /// 0..2 for LFO1-3.
    pub fn lfo(self) -> Option<usize> {
        (self.byte() < 3).then_some(self.byte() as usize)
    }

    /// The name the DN2 shows; ENV2 reads "LFO4" while ENV2 is OFF (RSET 2).
    pub fn label(self, env4: Env4) -> &'static str {
        match (self, env4) {
            (Source::Lfo1, _) => "LFO1",
            (Source::Lfo2, _) => "LFO2",
            (Source::Lfo3, _) => "LFO3",
            (Source::Env1, _) => "ENV1",
            (Source::Env2, Env4::Lfo4) => "LFO4",
            (Source::Env2, Env4::Env2) => "ENV2",
        }
    }

    /// The source's colour: its routes' arcs on the knobs and its OUT jack.
    pub fn color(self) -> egui::Color32 {
        match self {
            Source::Lfo1 => crate::theme::MODC,
            Source::Lfo2 => egui::Color32::from_rgb(0xb8, 0x96, 0xf0),
            Source::Lfo3 => egui::Color32::from_rgb(0xe8, 0xcc, 0x6a),
            Source::Env1 => crate::theme::AMPC,
            Source::Env2 => egui::Color32::from_rgb(0x7c, 0xd6, 0x8a),
        }
    }

    /// Routes this source may hold: the LFOs' shared pool, or the envelope's own four.
    pub fn cap(self) -> usize {
        if self.lfo().is_some() { LFO_POOL } else { ENV_CAP }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DestKind {
    /// Slots 1..24: an LFO's own controls (LFO `lfo` 0..2).
    LfoControl { lfo: u8 },
    /// Slots 25..100: a sound parameter's cell (the machine's 25..64, filter / amp / sends / FX 65..100).
    Sound,
    /// 0xC0 + 7 j + i: insert slot `slot` (0, 1), knob `knob` (0..5 = K1..K6, 6 = MIX).
    Insert { slot: u8, knob: u8 },
    /// 0xCF..0xDA: FILTER 2's kind k (1 G .. 12 DEL).
    Filter2(u8),
    /// 0xDC: the VOICE menu's SPREAD.
    Spread,
    /// 0xE0..0xE7: ENV2's knob k (ATK HOLD DEC SUS REL MODE RSET H).
    Env2Knob(u8),
    /// 0, 0xCE (retired TYPE), 0xDB (pad), and every other code.
    NotADest,
}

pub fn dest_kind(code: u8) -> DestKind {
    match code {
        1..=24 => DestKind::LfoControl { lfo: (code - 1) / 8 },
        25..=100 => DestKind::Sound,
        c if (INS_DEST..F2_DEST).contains(&c) => DestKind::Insert { slot: (c - INS_DEST) / 7, knob: (c - INS_DEST) % 7 },
        c if (F2_DEST..SP_DEST).contains(&c) && !F2_NAMES[(c - F2_DEST) as usize].is_empty() => DestKind::Filter2(c - F2_DEST),
        SP_DEST => DestKind::Spread,
        c if (E2_DEST..E2_DEST + 8).contains(&c) => DestKind::Env2Knob(c - E2_DEST),
        _ => DestKind::NotADest,
    }
}

/// A destination's name: the stock slots through the catalog (as LFO DEST is shown), ours by their knob names.
pub fn dest_name(code: u8, machine: &str, params: &[Param], c: &Catalog) -> String {
    match dest_kind(code) {
        DestKind::LfoControl { .. } | DestKind::Sound => dest_text(u16::from(code) << 8, machine, params, c),
        DestKind::Insert { slot, knob: 6 } => format!("Insert {} MIX", slot + 1),
        DestKind::Insert { slot, knob } => format!("Insert {} K{}", slot + 1, knob + 1),
        DestKind::Filter2(k) => format!("Filter 2 {}", F2_NAMES[k as usize]),
        DestKind::Spread => "Voice Spread".to_string(),
        DestKind::Env2Knob(k) => format!("ENV2 {}", E2_NAMES[k as usize]),
        DestKind::NotADest => format!("dest {code:#04x}"),
    }
}

/// A stock parameter's destination code: its slot, when it is one a route can reach (1..100).
pub fn dest_of_param(p: &Param) -> Option<u8> {
    u8::try_from(p.slot).ok().filter(|s| (1..=100).contains(s))
}

/// FILTER 2's knob (`obclient::wishes::FILTER2` short name) as a destination code.
pub fn dest_of_filter2(short: &str) -> Option<u8> {
    F2_NAMES.iter().position(|n| !n.is_empty() && *n == short).map(|k| F2_DEST + k as u8)
}

/// ENV2's knob (`obclient::wishes::ENV2` short name; DEP is H) as a destination code.
pub fn dest_of_env2(short: &str) -> Option<u8> {
    let short = if short == "DEP" { "H" } else { short };
    E2_NAMES.iter().position(|n| *n == short).map(|k| E2_DEST + k as u8)
}

/// The depth as the DN2 prints it: `(depth - 0x4000) / 256`, signed, cut toward 0 ("+12", "-3", "+0").
pub fn depth_text(depth: u16) -> String {
    format!("{:+}", (i32::from(depth) - i32::from(NONE)) / 0x100)
}

/// The depth word of a shown depth (-64..+63), clamped to 0..0x7ffe.
pub const fn depth_of(shown: i32) -> u16 {
    let word = NONE as i32 + shown * 0x100;
    if word < 0 {
        0
    } else if word > DEP_TOP as i32 {
        DEP_TOP
    } else {
        word as u16
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Origin {
    /// An LFO's first route: stock's DEST and DEP.
    First,
    /// A route of the wishes record.
    Record,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct RouteRow {
    pub source: Source,
    pub dest: u8,
    pub depth: u16,
    pub muted: bool,
    pub origin: Origin,
    /// False for a record route past what the frame hears (an older record's 9th+ LFO route): kept, silent.
    pub heard: bool,
}

/// What the kit read gives: LFO1-3's DEST and DEP cells as wire words (high byte the value).
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct KitSide {
    pub lfo_dest: [u16; 3],
    pub lfo_dep: [u16; 3],
}

/// LFO1-3's DEST and DEP from a value lookup by Overbridge id (e.g. the model's live-or-kit value).
pub fn kit_side(get: impl Fn(u16) -> Option<u16>) -> KitSide {
    KitSide { lfo_dest: LFO_DEST_IDS.map(|id| get(id).unwrap_or(0)), lfo_dep: LFO_DEP_IDS.map(|id| get(id).unwrap_or(NONE)) }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Refusal {
    NotADestination,
    AlreadyRouted,
    /// LFO1-3's 11 are used.
    PoolFull,
    /// The envelope's 4 are used.
    EnvFull,
    /// An LFO control can only be an LFO's first route, and this LFO's DEST is taken (or the source is no LFO).
    LfoControlFirstOnly,
    /// An LFO into its own controls [I: stock's list rule, mod_lfo_mask, not read here].
    OwnControl,
    /// ENV2 into its own knobs (it would land after ENV2 stepped).
    Env2OwnKnob,
}

impl Refusal {
    pub fn text(self) -> &'static str {
        match self {
            Refusal::NotADestination => "not a destination",
            Refusal::AlreadyRouted => "already routed (change its depth)",
            Refusal::PoolFull => "LFO1-3's 11 routes are used",
            Refusal::EnvFull => "this envelope's 4 routes are used",
            Refusal::LfoControlFirstOnly => "an LFO control takes only an LFO's DEST, and it is in use",
            Refusal::OwnControl => "an LFO cannot reach its own controls",
            Refusal::Env2OwnKnob => "ENV2 cannot reach its own knobs",
        }
    }
}

/// One track's routes, first routes first, then the record's in record order.
#[derive(Debug, Clone, PartialEq)]
pub struct TrackMatrix {
    pub rows: Vec<RouteRow>,
    pub env4: Env4,
    /// The track's wishes record was read (false: no link, or not fetched yet; only the LFO DESTs are known).
    pub record: bool,
}

impl TrackMatrix {
    pub fn build(dec: Option<&Decoded>, kit: KitSide) -> TrackMatrix {
        let mut rows = Vec::new();
        for (l, src) in [Source::Lfo1, Source::Lfo2, Source::Lfo3].into_iter().enumerate() {
            let slot = (kit.lfo_dest[l] >> 8) as u8;
            if slot == 0 {
                continue;
            }
            let depth = dec.and_then(|d| d.attenuverters).map(|a| a[l].depth).unwrap_or(kit.lfo_dep[l]);
            let muted = slot > 24 && dec.is_some_and(|d| d.first_marks[l] == Some(slot));
            rows.push(RouteRow { source: src, dest: slot, depth, muted, origin: Origin::First, heard: true });
        }
        let (mut lfo_n, mut env_n) = (0usize, [0usize; 2]);
        for r in dec.map(|d| d.routes.as_slice()).unwrap_or_default() {
            let Some(source) = Source::from_byte(r.source) else { continue };
            let heard = match source.lfo() {
                Some(_) => {
                    lfo_n += 1;
                    lfo_n <= LFO_HEARD
                }
                None => {
                    let n = &mut env_n[(source.byte() - 3) as usize];
                    *n += 1;
                    *n <= ENV_CAP
                }
            };
            rows.push(RouteRow { source, dest: r.dest, depth: r.depth, muted: r.muted, origin: Origin::Record, heard });
        }
        TrackMatrix { rows, env4: dec.map(|d| d.env4).unwrap_or(Env4::Env2), record: dec.is_some() }
    }

    /// The DN2's live routes (MATRIX EDIT LIST): what the DN2 runs now, newer than the kit and the record.
    pub fn from_list(l: &wishmidi::mxedit::MxList) -> TrackMatrix {
        let rows = l
            .routes
            .iter()
            .filter_map(|r| {
                let source = Source::from_byte(r.src)?;
                Some(RouteRow { source, dest: r.dest, depth: r.depth, muted: r.muted, origin: if r.first { Origin::First } else { Origin::Record }, heard: !r.silent })
            })
            .collect();
        let env4 = if l.has(wishmidi::mxedit::FLAG_LFO4) { Env4::Lfo4 } else { Env4::Env2 };
        TrackMatrix { rows, env4, record: true }
    }

    pub fn into_dest(&self, dest: u8) -> Vec<&RouteRow> {
        self.rows.iter().filter(|r| r.dest == dest).collect()
    }

    pub fn from_source(&self, s: Source) -> Vec<&RouteRow> {
        self.rows.iter().filter(|r| r.source == s).collect()
    }

    /// Routes counted against `s`'s cap: every LFO route for an LFO (the shared pool), the envelope's own otherwise.
    pub fn used(&self, s: Source) -> usize {
        match s.lfo() {
            Some(_) => self.rows.iter().filter(|r| r.source.lfo().is_some()).count(),
            None => self.from_source(s).len(),
        }
    }

    /// Where a new route `s` -> `dest` would go, or why the firmware refuses it (the popups' rules).
    pub fn check_add(&self, s: Source, dest: u8) -> Result<Origin, Refusal> {
        let kind = dest_kind(dest);
        if kind == DestKind::NotADest {
            return Err(Refusal::NotADestination);
        }
        if self.rows.iter().any(|r| r.source == s && r.dest == dest) {
            return Err(Refusal::AlreadyRouted);
        }
        if s == Source::Env2 && matches!(kind, DestKind::Env2Knob(_)) {
            return Err(Refusal::Env2OwnKnob);
        }
        let dest_free = s.lfo().is_some() && !self.rows.iter().any(|r| r.source == s && r.origin == Origin::First);
        if let DestKind::LfoControl { lfo } = kind {
            if s.lfo() == Some(lfo as usize) {
                return Err(Refusal::OwnControl);
            }
            if !dest_free {
                return Err(Refusal::LfoControlFirstOnly);
            }
        }
        if self.used(s) >= s.cap() {
            return Err(if s.lfo().is_some() { Refusal::PoolFull } else { Refusal::EnvFull });
        }
        Ok(if dest_free && dest <= 100 { Origin::First } else { Origin::Record })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use obclient::Link;

    fn tlv(fields: &[(u16, &[u8])]) -> Vec<u8> {
        fields.iter().flat_map(|(t, v)| [&t.to_be_bytes()[..], &(v.len() as u16).to_be_bytes()[..], v].concat()).collect()
    }

    fn decoded(routes: &[u8], lfo: Option<&[u8]>, env: Option<&[u8]>) -> Decoded {
        let mut f: Vec<(u16, &[u8])> = vec![(obclient::wishes::WT_MX_ROUTES, routes)];
        if let Some(e) = env {
            f.push((obclient::wishes::WT_MX_ENV, e));
        }
        if let Some(l) = lfo {
            f.push((obclient::wishes::WT_MX_LFO, l));
        }
        wishmidi::record::decode(Link { version: 1, h0: 1, h1: 2, len: 0 }, &tlv(&f))
    }

    #[test]
    fn first_routes_come_from_dest_and_the_record_depth() {
        // LFO1 DEST slot 40 (DEP 0x7f00 = the attenuverter), LFO2 DEST 46 muted by its mark; ENV2 -> 40, LFO1 -> 0xCF
        let rts = [0xC1, 46, 0x40, 0, 4, 40, 0x48, 0, 0, 0xCF, 0x30, 0];
        let lfo = [0x7f, 0, 0x50, 0, 0x40, 0, 0x44, 0, 0x40, 0, 0x40, 0];
        let d = decoded(&rts, Some(&lfo), None);
        let kit = KitSide { lfo_dest: [40 << 8, 46 << 8, 0], lfo_dep: [0x7f00, 0x7f00, NONE] };
        let m = TrackMatrix::build(Some(&d), kit);
        let first = |s| *m.rows.iter().find(|r| r.source == s && r.origin == Origin::First).unwrap();
        assert_eq!(first(Source::Lfo1), RouteRow { source: Source::Lfo1, dest: 40, depth: 0x5000, muted: false, origin: Origin::First, heard: true });
        assert!(first(Source::Lfo2).muted && first(Source::Lfo2).depth == 0x4400);
        assert_eq!(m.rows.len(), 4);
        assert_eq!(m.into_dest(40).len(), 2);
        assert_eq!(m.used(Source::Lfo3), 3, "LFO1-3 share one pool: two DESTs + one record route");
        assert_eq!(m.used(Source::Env2), 1);
        // no WT_MX_LFO: DEP is the depth; no record at all: only the DESTs
        let m = TrackMatrix::build(None, kit);
        assert_eq!((m.rows.len(), m.rows[0].depth, m.record), (2, 0x7f00, false));
        assert!(!m.rows[1].muted);
    }

    #[test]
    fn a_mark_mutes_only_the_dest_it_names() {
        let d = decoded(&[0xC0, 41, 0x40, 0], None, None);
        let m = TrackMatrix::build(Some(&d), KitSide { lfo_dest: [40 << 8, 0, 0], lfo_dep: [NONE; 3] });
        assert!(!m.rows[0].muted, "DEST moved from outside: a new route, it plays");
    }

    #[test]
    fn the_frame_hears_eight_lfo_routes_and_four_per_envelope() {
        let mut rts = Vec::new();
        for k in 0..11u8 {
            rts.extend_from_slice(&[k % 3, 30 + k, 0x50, 0]);
        }
        let m = TrackMatrix::build(Some(&decoded(&rts, None, None)), KitSide::default());
        let heard: Vec<bool> = m.rows.iter().map(|r| r.heard).collect();
        assert_eq!(heard, [true, true, true, true, true, true, true, true, false, false, false]);
        assert_eq!(m.check_add(Source::Lfo1, 60), Err(Refusal::PoolFull));
        assert!(m.check_add(Source::Env1, 60).is_ok());
    }

    #[test]
    fn the_popups_rules_are_kept() {
        let d = decoded(&[4, 30, 0x50, 0, 4, 31, 0x50, 0, 4, 32, 0x50, 0, 4, 33, 0x50, 0], None, None);
        let m = TrackMatrix::build(Some(&d), KitSide { lfo_dest: [0, 50 << 8, 0], lfo_dep: [NONE; 3] });
        assert_eq!(m.check_add(Source::Env2, 34), Err(Refusal::EnvFull));
        assert_eq!(m.check_add(Source::Env2, 30), Err(Refusal::AlreadyRouted));
        assert_eq!(m.check_add(Source::Env1, 0xE0), Ok(Origin::Record));
        let empty = TrackMatrix::build(None, KitSide::default());
        assert_eq!(empty.check_add(Source::Env2, 0xE3), Err(Refusal::Env2OwnKnob));
        assert_eq!(m.check_add(Source::Lfo1, 40), Ok(Origin::First), "LFO1's DEST is free");
        assert_eq!(m.check_add(Source::Lfo2, 40), Ok(Origin::Record), "LFO2's DEST is taken");
        assert_eq!(m.check_add(Source::Lfo1, 0xC3), Ok(Origin::Record), "an insert knob is a record route only");
        assert_eq!(m.check_add(Source::Lfo1, 9), Ok(Origin::First), "LFO2's SPEED as LFO1's DEST");
        assert_eq!(m.check_add(Source::Lfo2, 1), Err(Refusal::LfoControlFirstOnly));
        assert_eq!(m.check_add(Source::Env1, 1), Err(Refusal::LfoControlFirstOnly));
        assert_eq!(m.check_add(Source::Lfo1, 3), Err(Refusal::OwnControl));
        for bad in [0u8, 0xCE, 0xDB, 101, 0xBF, 0xE8, 0xFF] {
            assert_eq!(m.check_add(Source::Env1, bad), Err(Refusal::NotADestination), "{bad:#x}");
        }
    }

    #[test]
    fn destinations_are_classified_and_named() {
        let c = Catalog::embedded();
        let drum = c.track_params(2, None).params;
        let name = |code| dest_name(code, "FM Drum", drum, c);
        assert_eq!(name(38), "FM Drum End B");
        assert_eq!(name(67), "Filter Frequency");
        assert_eq!(name(1), "LFO1 Speed");
        assert_eq!((name(0xC0), name(0xC6), name(0xC7), name(0xCD)), ("Insert 1 K1".into(), "Insert 1 MIX".into(), "Insert 2 K1".into(), "Insert 2 MIX".into()));
        assert_eq!((name(0xCF), name(0xD2), name(0xDA)), ("Filter 2 G".into(), "Filter 2 FREQ".into(), "Filter 2 DEL".into()));
        assert_eq!((name(0xDC), name(0xE0), name(0xE7)), ("Voice Spread".into(), "ENV2 ATK".into(), "ENV2 H".into()));
        assert_eq!(name(0xCE), "dest 0xce");
        assert_eq!((dest_of_filter2("FREQ"), dest_of_filter2("TYPE"), dest_of_filter2("BASE")), (Some(0xD2), None, None));
        assert_eq!((dest_of_env2("ATK"), dest_of_env2("DEP"), dest_of_env2("DEST")), (Some(0xE0), Some(0xE7), None));
        let freq = c.common(0x0027).unwrap();
        assert_eq!(dest_of_param(freq), Some(67));
        assert_eq!(dest_of_param(c.common(0x0024).unwrap()), Some(93), "portamento time, slot 93");
    }

    #[test]
    fn depth_reads_as_the_dn2_prints_it() {
        assert_eq!((depth_text(0x4000), depth_text(0x4800), depth_text(0x7ffe), depth_text(0), depth_text(0x3f80)), ("+0".into(), "+8".into(), "+63".into(), "-64".into(), "+0".into()));
        assert_eq!(depth_text(0x3e00), "-2");
        assert_eq!((depth_of(0), depth_of(32), depth_of(63), depth_of(64), depth_of(-64), depth_of(-99)), (NONE, NEW_DEPTH, 0x7f00, DEP_TOP, 0, 0));
        assert_eq!(kit_side(|id| (id == 0x005c).then_some(12 << 8)), KitSide { lfo_dest: [0, 12 << 8, 0], lfo_dep: [NONE; 3] });
    }
}
