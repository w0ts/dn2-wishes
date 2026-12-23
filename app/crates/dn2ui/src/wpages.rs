// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The dn2-wishes pages of a sound track: FILTER 2, ENV2, LFO 4 and ROUTES (`obclient::wishes`).
//!
//! Their values live in the sound's wishes record on the DN2; the kit object carries only the link to it and
//! Overbridge has no parameter id for any of them. So the app fetches the record over MIDI (`wpoll`, wishmidi's
//! read-only GET) and shows the decoded values here. Every control is read-only ("edit on the DN2"): nothing on
//! these pages is ever sent to the DN2.

use crate::model::Model;
use crate::pages::{KnobDef, Page, Row};
use crate::wpoll::View;
use obclient::wishes::{self, WishParam};
use wishmidi::record::{Env4, ParamValue};

const EDIT_ON_DN2: &str = "read-only here (no Overbridge id), edit on the DN2";

fn wknob(p: &WishParam, v: Option<f32>) -> KnobDef {
    KnobDef {
        id: None,
        short: p.short.to_string(),
        name: p.name.to_string(),
        place: Some(p.place.to_string()),
        min: p.min,
        max: p.max,
        default: p.default,
        value: v.map(|v| (v.clamp(0.0, 255.0) as u16) << 8),
        live: false,
    }
}

/// The value of `p` among the decoded ones (None = the set was not decoded).
fn pick(vals: Option<&[ParamValue]>, p: &WishParam) -> Option<f32> {
    vals?.iter().find(|v| v.param.short == p.short).map(ParamValue::shown)
}

fn wrow(label: &str, set: &[WishParam], shorts: &[&str], vals: Option<&[ParamValue]>) -> Row {
    let knobs = shorts.iter().filter_map(|s| set.iter().find(|p| p.short == *s)).map(|p| wknob(p, pick(vals, p))).collect();
    Row { label: label.to_string(), knobs }
}

/// What this kit read and the poll say about the track's record.
fn link_note(view: &View, when_none: &str) -> String {
    match view {
        View::NoLink => format!("no dn2-wishes record linked in this kit read (no record on the DN2 = {when_none}); {EDIT_ON_DN2}"),
        View::Pending(l) => format!("dn2-wishes record {:08x}{:08x} ({} B, link v{}): reading it over MIDI...; {EDIT_ON_DN2}", l.h0, l.h1, l.len, l.version),
        View::Failed(l, why) => format!("dn2-wishes record {:08x}{:08x} ({} B): MIDI read failed ({why}), tried again every 10 s; {EDIT_ON_DN2}", l.h0, l.h1, l.len),
        View::Got(d) => format!("dn2-wishes record {:08x}{:08x} ({} B, link v{}) read over MIDI; {EDIT_ON_DN2}", d.link.h0, d.link.h1, d.link.len, d.link.version),
    }
}

fn got<'a>(view: &View<'a>) -> Option<&'a wishmidi::Decoded> {
    if let View::Got(d) = view {
        Some(d)
    } else {
        None
    }
}

/// FILTER 2: the DN2's FLTR 3/4 (filter 1's FLTR 1/2 for FILTER 2's type), 4/4, and its ROUT / MIX on FLTR 2/4,
/// picked in FILTER 2 SEL.
pub fn filter2_page(m: &Model, track: u8) -> Page {
    let f = wishes::FILTER2;
    let view = m.wishes_view(track);
    let d = got(&view);
    // a record without the field = TYPE OFF: the firmware's defaults
    let defaults: Vec<ParamValue>;
    let vals: Option<&[ParamValue]> = match d {
        Some(d) => match &d.filter2 {
            Some(v) => Some(v),
            None => {
                defaults = f.iter().map(|p| ParamValue { param: p, value: None }).collect();
                Some(&defaults)
            }
        },
        None => None,
    };
    let mut note = link_note(&view, "TYPE OFF");
    if let Some(d) = d {
        match &d.filter2 {
            None => note.push_str("; no FILTER 2 field in the record: TYPE OFF"),
            Some(v) => {
                let t = v.first().and_then(|t| t.value).unwrap_or(0) as usize;
                note.push_str(&format!("; TYPE = {}", wishes::FILTER2_TYPES.get(t).copied().unwrap_or("?")));
            }
        }
    }
    Page {
        name: "FILTER 2".into(),
        rows: vec![
            wrow("SEL", f, &["TYPE"], vals),
            wrow("3/4", f, &["ATK", "DEC", "SUS", "REL", "FREQ", "RES", "G", "ENV"], vals),
            wrow("2/4", f, &["PAR", "MIX"], vals),
            wrow("4/4", f, &["DEL", "DRIV", "KEY.T", "RSET", "BASE", "WDTH", "BW.RT"], vals),
        ],
        note: Some(note),
        lines: Vec::new(),
    }
}

/// The record's WT_MX_ENV values when it is `want` (ENV2 or LFO 4); a record without the field = the defaults.
fn env4_vals(view: &View, want: Env4) -> (Option<Vec<ParamValue>>, bool) {
    match got(view) {
        Some(d) if d.env4 == want => (Some(d.env4_params.clone()), true),
        Some(_) => (None, false),
        None => (None, true),
    }
}

/// ENV2: the DN2's AMP 2/2 (stock's AMP page layout with ENV2's values; G DEST, H DEP).
pub fn env2_page(m: &Model, track: u8) -> Page {
    let view = m.wishes_view(track);
    let (vals, is_env2) = env4_vals(&view, Env4::Env2);
    let mut note = link_note(&view, "stock's AMP envelope defaults, DEP 100 %");
    if !is_env2 {
        note.push_str("; ENV2's RSET is OFF in this record: the same bytes are LFO 4 (see LFO4)");
    }
    Page {
        name: "ENV2".into(),
        rows: vec![wrow("", wishes::ENV2, &["ATK", "HOLD", "DEC", "SUS", "REL", "RSET", "MODE", "DEST", "DEP"], vals.as_deref())],
        note: Some(note),
        lines: Vec::new(),
    }
}

/// LFO 4: ENV2 with RSET turned to OFF (the same 8 bytes); the DN2's MOD 4/4, shown only while it is on.
pub fn lfo4_page(m: &Model, track: u8) -> Page {
    let view = m.wishes_view(track);
    let (vals, is_lfo4) = env4_vals(&view, Env4::Lfo4);
    let mut note = format!("LFO 4 runs while ENV2's RSET is OFF and shares ENV2's bytes; {}", link_note(&view, "LFO 4 off"));
    if !is_lfo4 {
        note.push_str("; LFO 4 is off in this record (ENV2 runs)");
    }
    Page {
        name: "LFO4".into(),
        rows: vec![wrow("", wishes::LFO4, &["DEST", "DEP", "SPH", "FADE", "SPD", "MULT", "WAVE", "MODE"], vals.as_deref())],
        note: Some(note),
        lines: Vec::new(),
    }
}

const SOURCES: [&str; 5] = ["LFO1", "LFO2", "LFO3", "ENV1", "ENV2/LFO4"];

/// A route's destination slot in words: a sound parameter of this track's machine, else the ranges `wishes::Route` names.
fn dest_name(m: &Model, track: u8, dest: u8) -> String {
    if let Some(r) = m.track_view(track).rows.iter().find(|r| r.param.slot == dest as i32) {
        return format!("SYN {} ({})", r.param.short, r.param.name);
    }
    match dest {
        0xC0..=0xCD => format!("INSERT knob {}", dest - 0xC0 + 1),
        0xCE..=0xDB => format!("FILTER 2 knob {}", dest - 0xCE + 1),
        0xDC => "SPREAD".to_string(),
        0xE0..=0xFF => format!("ENV2 knob {}", dest - 0xE0 + 1),
        _ => format!("slot {dest}"),
    }
}

/// ROUTES: the modulation routes of the wishes record, one line each.
pub fn routes_page(m: &Model, track: u8) -> Page {
    let view = m.wishes_view(track);
    let lines = match got(&view) {
        Some(d) if d.routes.is_empty() => vec!["no routes in the record".to_string()],
        Some(d) => d
            .routes
            .iter()
            .map(|r| {
                let src = SOURCES.get(r.source as usize).copied().unwrap_or("?");
                format!("{src:<10} -> {}   depth {:#06x}{}", dest_name(m, track, r.dest), r.depth, if r.muted { "   (muted)" } else { "" })
            })
            .collect(),
        None => Vec::new(),
    };
    Page { name: "ROUTES".into(), rows: Vec::new(), note: Some(link_note(&view, "no extra routes")), lines }
}

#[cfg(test)]
mod tests {
    use super::*;
    use obclient::Kit;
    use std::time::Instant;
    use wishmidi::record;

    fn model() -> Model {
        Model::new(Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap())
    }

    fn tlv(fields: &[(u16, &[u8])]) -> Vec<u8> {
        fields.iter().flat_map(|(t, v)| [&t.to_be_bytes()[..], &(v.len() as u16).to_be_bytes()[..], v].concat()).collect()
    }

    /// T4's record, as the DN2 would answer: FILTER 2 type 7, ENV2 ATK 10, one route.
    fn with_record(m: &mut Model, env: [u8; 8]) {
        let flt = [7u8, 13, 0, 0, 64, 127, 0, 20, 90, 0, 0, 64, 0, 64, 0, 0, 0, 127, 0, 2];
        let rts = [4u8, 40, 0x48, 0x00, 0xC1, 46, 0x40, 0x00];
        let rec = tlv(&[(wishes::WT_MX_ROUTES, &rts), (wishes::WT_MX_ENV, &env), (wishes::WT_FLT2, &flt)]);
        let l = m.wishes_link(3).unwrap();
        m.wishes.on_result(&l, Ok(record::decode(l, &rec)), Instant::now());
    }

    fn val(p: &Page, short: &str) -> Option<u16> {
        p.rows.iter().flat_map(|r| r.knobs.iter()).find(|k| k.short == short).unwrap().value.map(|v| v >> 8)
    }

    #[test]
    fn without_a_record_every_wishes_control_is_read_only_and_unknown() {
        let m = model();
        for p in [filter2_page(&m, 3), env2_page(&m, 3), lfo4_page(&m, 3)] {
            let knobs: Vec<&KnobDef> = p.rows.iter().flat_map(|r| r.knobs.iter()).collect();
            assert!(!knobs.is_empty(), "{}", p.name);
            assert!(knobs.iter().all(|k| k.id.is_none() && k.value.is_none()), "{}", p.name);
            assert!(p.read_only());
        }
        assert_eq!(filter2_page(&m, 3).rows.iter().map(|r| r.knobs.len()).sum::<usize>(), wishes::FILTER2.len());
        assert_eq!(env2_page(&m, 3).rows[0].knobs.len(), wishes::ENV2.len());
        assert_eq!(lfo4_page(&m, 3).rows[0].knobs.len(), wishes::LFO4.len());
    }

    #[test]
    fn the_note_says_whether_the_kit_links_a_record() {
        let m = model();
        // T4 links bbaee49e51cf5ea0 (16 B); T5 links nothing
        let linked = filter2_page(&m, 3).note.unwrap();
        assert!(linked.contains("bbaee49e51cf5ea0") && linked.contains("16 B") && linked.contains("reading"), "{linked}");
        let none = env2_page(&m, 4).note.unwrap();
        assert!(none.contains("no dn2-wishes record") && none.contains("defaults"), "{none}");
        assert!(lfo4_page(&m, 4).note.unwrap().contains("LFO 4 off"));
    }

    #[test]
    fn a_fetched_record_fills_the_pages() {
        let mut m = model();
        with_record(&mut m, [10, 127, 30, 90, 20, 1, 1, 0]);
        let f = filter2_page(&m, 3);
        assert_eq!((val(&f, "TYPE"), val(&f, "FREQ"), val(&f, "RES")), (Some(7), Some(90), Some(20)));
        assert!(f.note.as_deref().unwrap().contains("TYPE = SVF"), "{:?}", f.note);
        let e = env2_page(&m, 3);
        assert_eq!((val(&e, "ATK"), val(&e, "DEP"), val(&e, "DEST")), (Some(10), Some(127), Some(40)));
        // ENV2 is on: LFO 4 shows nothing, and says so
        let l = lfo4_page(&m, 3);
        assert_eq!(val(&l, "SPD"), None);
        assert!(l.note.as_deref().unwrap().contains("LFO 4 is off"));
        let r = routes_page(&m, 3);
        assert_eq!(r.lines.len(), 1);
        assert!(r.lines[0].starts_with("ENV2/LFO4") && r.lines[0].contains("0x4800"), "{:?}", r.lines);
    }

    #[test]
    fn a_record_with_rset_off_is_lfo4_not_env2() {
        let mut m = model();
        with_record(&mut m, [100, 3, 64, 2, 5, 0, 2, 0]);
        let l = lfo4_page(&m, 3);
        assert_eq!((val(&l, "SPD"), val(&l, "MULT"), val(&l, "WAVE")), (Some(100), Some(3), Some(2)));
        assert_eq!(val(&env2_page(&m, 3), "ATK"), None);
    }

    #[test]
    fn a_record_without_a_filter2_field_shows_type_off() {
        let mut m = model();
        let l = m.wishes_link(3).unwrap();
        m.wishes.on_result(&l, Ok(record::decode(l, &tlv(&[(wishes::WT_MX_ENV, &[8, 127, 32, 96, 24, 1, 1, 0])]))), Instant::now());
        let f = filter2_page(&m, 3);
        assert_eq!((val(&f, "TYPE"), val(&f, "WDTH")), (Some(0), Some(127)));
        assert!(f.note.as_deref().unwrap().contains("TYPE OFF"));
    }
}
