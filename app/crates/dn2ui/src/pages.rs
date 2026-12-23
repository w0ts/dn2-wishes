// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The pages of one track, built from params.json and the kit's values. A sound track: SYN, FILTER 1, FILTER 2,
//! ENV1/AMP, ENV2, LFO1-4, FX (dn2-wishes' names on the DN2; FILTER 2, ENV2 and LFO 4 come from `wpages`); a MIDI
//! track: SRC, CC VALUE, CC SELECT. No egui in here: the window and `--dump-pages` both read it.

use crate::model::Model;
use crate::wpages;
use obclient::layout;
use obclient::Param;

/// One control.
#[derive(Debug, Clone, PartialEq)]
pub struct KnobDef {
    /// Overbridge parameter id; `None` = it has none (dn2-wishes values, the stored DEP): read-only, never sent.
    pub id: Option<u16>,
    pub short: String,
    pub name: String,
    /// The DN2's knob place ("1A") where the table gives one.
    pub place: Option<String>,
    pub min: f32,
    pub max: f32,
    pub default: f32,
    /// u16 as on the wire (high byte = the value); `None` = unknown ("—").
    pub value: Option<u16>,
    pub live: bool,
}

#[derive(Debug, Clone, PartialEq)]
pub struct Row {
    pub label: String,
    pub knobs: Vec<KnobDef>,
}

#[derive(Debug, Clone, PartialEq, Default)]
pub struct Page {
    pub name: String,
    pub rows: Vec<Row>,
    /// What is not certain about this page (shown under its title).
    pub note: Option<String>,
    /// Plain text lines under the knobs (the ROUTES page).
    pub lines: Vec<String>,
}

impl Page {
    /// No control of the page can be sent: its values are read-only here ("edit on the DN2").
    pub fn read_only(&self) -> bool {
        let mut knobs = self.rows.iter().flat_map(|r| r.knobs.iter());
        knobs.clone().next().is_some() && knobs.all(|k| k.id.is_none())
    }
}

const FILTER_NOTE: &str = "Multi-Mode filter ids; the filter type itself is not located in the kit yet";

fn knob(p: &Param, value: Option<(u16, bool)>) -> KnobDef {
    KnobDef {
        id: Some(p.id),
        short: p.short.clone(),
        name: p.name.clone(),
        place: p.knob.clone(),
        min: p.min,
        max: p.max,
        default: p.default,
        value: value.map(|v| v.0),
        live: value.map(|v| v.1).unwrap_or(false),
    }
}

/// A non-machine parameter: its cell comes from `layout::common_cell`, its MIDI-record cell from its slot.
fn common_knob(m: &Model, track: u8, id: u16, midi: bool) -> Option<KnobDef> {
    let p = m.catalog().common(id)?;
    let cell = if midi { layout::machine_cell(p.slot) } else { layout::common_cell(id) };
    Some(knob(p, m.value_at(track, id, cell)))
}

fn row(m: &Model, track: u8, label: &str, ids: &[u16], midi: bool) -> Row {
    Row { label: label.to_string(), knobs: ids.iter().filter_map(|id| common_knob(m, track, *id, midi)).collect() }
}

fn page(name: &str, rows: Vec<Row>, note: Option<&str>) -> Page {
    Page { name: name.to_string(), rows, note: note.map(str::to_string), lines: Vec::new() }
}

/// SYN: rows by the knob place's digit ("1A".."2H") if every parameter has one, else 8 knobs a row in table order.
fn syn_rows(m: &Model, track: u8) -> Vec<Row> {
    let view = m.track_view(track);
    let knobs: Vec<KnobDef> = view.rows.iter().map(|r| knob(r.param, r.value.map(|v| (v, r.live)))).collect();
    if knobs.is_empty() {
        return Vec::new();
    }
    let places: Option<Vec<(char, char)>> = knobs
        .iter()
        .map(|k| {
            let mut c = k.place.as_deref()?.chars();
            Some((c.next()?, c.next()?))
        })
        .collect();
    if let Some(places) = places {
        let mut keyed: Vec<((char, char), KnobDef)> = places.into_iter().zip(knobs).collect();
        keyed.sort_by_key(|(k, _)| *k);
        let mut rows: Vec<Row> = Vec::new();
        for ((page, _), k) in keyed {
            let label = page.to_string();
            match rows.last_mut() {
                Some(r) if r.label == label => r.knobs.push(k),
                _ => rows.push(Row { label, knobs: vec![k] }),
            }
        }
        return rows;
    }
    knobs.chunks(8).enumerate().map(|(i, c)| Row { label: (i + 1).to_string(), knobs: c.to_vec() }).collect()
}

const LFO_DEP_NOTE: &str = "DEP is the LFO's attenuverter on dn2-wishes (kept in the wishes record): only a live \
value shows; ST.DEP = the kit's stored DEP (route depth x attenuverter, what a stock unit plays), read-only";

fn lfo_page(m: &Model, track: u8, n: u16) -> Page {
    let b = 10 * (n - 1);
    let dep = 0x57 + b;
    // as the reference shows them: DEST, DEP, SPH, FADE, SPD, MULT, WAVE, MODE
    let ids = [0x52 + b, dep, 0x55 + b, 0x51 + b, 0x4f + b, 0x50 + b, 0x53 + b, 0x56 + b];
    let mut r = row(m, track, "", &ids, false);
    if let Some(k) = r.knobs.iter_mut().find(|k| k.id == Some(dep)) {
        // the kit's DEP cell is the stored form, not the knob the DN2 shows: the knob keeps only a live value
        let live = m.value_at(track, dep, None);
        k.value = live.map(|v| v.0);
        k.live = live.is_some();
        let stored = m.kit_value(track, layout::common_cell(dep));
        let st = KnobDef { id: None, short: "ST.DEP".into(), name: "Stored depth (kit)".into(), place: None, value: stored, live: false, ..k.clone() };
        r.knobs.push(st);
    }
    page(&format!("LFO{n}"), vec![r], Some(LFO_DEP_NOTE))
}

pub fn midi_pages(m: &Model, track: u8) -> Vec<Page> {
    let src = [0xab, 0xac, 0xb2, 0xad, 0xae, 0xaf, 0xb0, 0xb1];
    let seq = |from: u16, n: u16| -> Vec<u16> { (from..from + n).collect() };
    vec![
        page("SRC", vec![row(m, track, "", &src, true)], None),
        page("CC VALUE", vec![row(m, track, "1-8", &seq(0xb4, 8), true), row(m, track, "9-16", &seq(0xbc, 8), true)], None),
        page("CC SELECT", vec![row(m, track, "1-8", &seq(0xc5, 8), true), row(m, track, "9-16", &seq(0xcd, 8), true)], None),
    ]
}

/// Every page of the track; MIDI tracks (type 4) get their MIDI pages.
pub fn track_pages(m: &Model, track: u8) -> Vec<Page> {
    if m.machine_type(track) == Some(4) {
        return midi_pages(m, track);
    }
    let mut pages = Vec::new();
    let syn = syn_rows(m, track);
    if !syn.is_empty() {
        pages.push(page("SYN", syn, None));
    } else if m.is_unknown_engine(track) {
        // an engine the tables do not know: the generic view (P25..P64)
        pages.extend(crate::engines::generic_page(m, track));
    }
    pages.push(page(
        "FILTER 1",
        vec![
            row(m, track, "", &[0x29, 0x27, 0x28, 0x34, 0x36, 0x37, 0x38, 0x3f], false),
            row(m, track, "ENV", &[0x2f, 0x30, 0x31, 0x32, 0x33, 0x35], false),
        ],
        Some(FILTER_NOTE),
    ));
    pages.push(wpages::filter2_page(m, track));
    pages.push(page(
        "ENV1/AMP",
        vec![row(m, track, "ENV", &[0x40, 0x41, 0x42, 0x43, 0x44, 0x45, 0x4d, 0x4c], false), row(m, track, "OUT", &[0x4a, 0x4b], false)],
        None,
    ));
    pages.push(wpages::env2_page(m, track));
    for n in 1..=3 {
        pages.push(lfo_page(m, track, n));
    }
    pages.push(wpages::lfo4_page(m, track));
    pages.push(page(
        "FX",
        vec![row(m, track, "INSERT", &[0x127, 0x128, 0x129, 0x12a, 0x12b], false), row(m, track, "SENDS", &[0x47, 0x48, 0x46], false)],
        None,
    ));
    pages.push(wpages::routes_page(m, track));
    pages
}

/// "PAGE SHORT (Name)" for an id that arrived on `track`: every page of the track is searched, then the common
/// table (`None` = no such parameter).
pub fn id_label(m: &Model, track: u8, id: u16) -> Option<String> {
    for p in track_pages(m, track) {
        if let Some(k) = p.rows.iter().flat_map(|r| r.knobs.iter()).find(|k| k.id == Some(id)) {
            return Some(format!("{} {} ({})", p.name, k.short, k.name));
        }
    }
    let c = m.catalog().common(id)?;
    Some(format!("{} {} ({})", c.page.as_deref().unwrap_or("common"), c.short, c.name))
}

/// Text form of the pages for `--dump-pages`.
pub fn dump(pages: &[Page]) -> String {
    let mut out = String::new();
    for p in pages {
        out.push_str(&format!("[{}]{}\n", p.name, p.note.as_deref().map(|n| format!("  ({n})")).unwrap_or_default()));
        for r in &p.rows {
            let cells: Vec<String> = r
                .knobs
                .iter()
                .map(|k| {
                    let v = k.value.map(|v| (v >> 8).to_string()).unwrap_or_else(|| "—".into());
                    let place = k.place.as_deref().map(|p| format!("{p} ")).unwrap_or_default();
                    let ro = if k.id.is_none() { " ro" } else { "" };
                    format!("{place}{}={v} [{}..{}]{ro}", k.short, k.min, k.max)
                })
                .collect();
            out.push_str(&format!("  {:<6} {}\n", r.label, cells.join("  ")));
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    use obclient::Kit;

    fn model() -> Model {
        Model::new(Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap())
    }

    fn find<'a>(pages: &'a [Page], page: &str, short: &str) -> &'a KnobDef {
        pages.iter().find(|p| p.name == page).unwrap().rows.iter().flat_map(|r| r.knobs.iter()).find(|k| k.short == short).unwrap()
    }

    fn hi(k: &KnobDef) -> Option<u16> {
        k.value.map(|v| v >> 8)
    }

    #[test]
    fn default_preset_t5_shows_the_table_defaults_on_every_page() {
        // T5 is "PRESET 5", a fresh FM Tone: every mapped cell holds the params.json default
        let m = model();
        let pages = track_pages(&m, 4);
        assert_eq!(pages.iter().map(|p| p.name.as_str()).collect::<Vec<_>>(), ["SYN", "FILTER 1", "FILTER 2", "ENV1/AMP", "ENV2", "LFO1", "LFO2", "LFO3", "LFO4", "FX", "ROUTES"]);
        for (page, short, want) in [
            ("FILTER 1", "FREQ", 127),
            ("FILTER 1", "ENV", 64),
            ("FILTER 1", "DEC", 64),
            ("FILTER 1", "WDTH", 127),
            ("ENV1/AMP", "ATK", 8),
            ("ENV1/AMP", "HOLD", 127),
            ("ENV1/AMP", "DEC", 32),
            ("ENV1/AMP", "SUS", 96),
            ("ENV1/AMP", "REL", 24),
            ("ENV1/AMP", "PAN", 64),
            ("ENV1/AMP", "VOL", 110),
            ("LFO1", "SPD", 112),
            ("LFO1", "MULT", 1),
            ("LFO1", "WAVE", 1),
            ("LFO2", "MULT", 3),
            ("LFO3", "FADE", 64),
            ("FX", "DEL", 0),
        ] {
            assert_eq!(hi(find(&pages, page, short)), Some(want), "{page} {short}");
        }
        // SYN: FM Tone's table defaults too (ALGO 0, RTOC 3, HARM 63)
        assert_eq!(hi(find(&pages, "SYN", "RTOC")), Some(3));
        assert_eq!(hi(find(&pages, "SYN", "HARM")), Some(63));
        // T3's live kit holds delay send 105 in rec+214 (the second send cell)
        assert_eq!(hi(find(&pages, "FX", "REV")), Some(0));
        // key tracking: off
        assert_eq!(find(&pages, "FILTER 1", "KEY.T").value, Some(0));
    }

    #[test]
    fn syn_rows_follow_the_knob_places() {
        let m = model();
        let pages = track_pages(&m, 2); // T3 DRUM (dn2-wishes): places 1A..2H
        let syn = &pages[0];
        assert_eq!(syn.rows[0].label, "1");
        assert_eq!(syn.rows[0].knobs[0].short, "TUNE");
        assert_eq!(syn.rows[0].knobs[1].short, "DCAY");
        assert_eq!(syn.rows[1].label, "2");
        assert!(syn.rows.iter().all(|r| r.knobs.len() <= 8));
        // a stock machine without places: rows of 8 in table order
        let fm = track_pages(&m, 4);
        assert_eq!(fm[0].rows[0].knobs.len(), 8);
        assert_eq!(fm[0].rows[0].knobs[0].short, "ALGO");
    }

    #[test]
    fn midi_track_gets_midi_pages_with_the_record_values() {
        let m = model();
        let pages = track_pages(&m, 0); // T1 is a MIDI track
        assert_eq!(pages.iter().map(|p| p.name.as_str()).collect::<Vec<_>>(), ["SRC", "CC VALUE", "CC SELECT"]);
        assert_eq!(hi(find(&pages, "SRC", "PB")), Some(32));
        assert_eq!(hi(find(&pages, "CC SELECT", "SEL1")), Some(70));
        assert_eq!(hi(find(&pages, "CC SELECT", "SEL16")), Some(85));
        assert_eq!(hi(find(&pages, "CC VALUE", "VAL1")), Some(0));
    }

    #[test]
    fn live_values_win_and_dump_prints_dashes_for_unmapped() {
        let mut m = model();
        m.set_local(4, 0x27, 0x2000);
        let pages = track_pages(&m, 4);
        let f = find(&pages, "FILTER 1", "FREQ");
        assert_eq!((hi(f), f.live), (Some(0x20), true));
        let d = dump(&pages);
        assert!(d.contains("[FILTER 1]") && d.contains("KEY.T=—") && d.contains("FREQ=32"));
        // the dn2-wishes pages print read-only controls as such
        assert!(d.contains("[FILTER 2]") && d.contains("SEL TYPE=— [0..11] ro"), "{d}");
    }

    #[test]
    fn lfo_dep_shows_only_a_live_value_and_the_stored_dep_beside_it() {
        let mut m = model();
        let pages = track_pages(&m, 1); // T2 FM Drum, no link: stored DEP 0x7f (0x7ffe)
        let dep = find(&pages, "LFO1", "DEP");
        assert_eq!((dep.id, dep.value), (Some(0x57), None));
        let st = find(&pages, "LFO1", "ST.DEP");
        assert_eq!((st.id, hi(st)), (None, Some(m.kit.sounds[1].cell_value(86).unwrap() as u16)));
        m.set_local(1, 0x61, 0x7f00); // LFO2 DEP turned live
        let pages = track_pages(&m, 1);
        assert_eq!(hi(find(&pages, "LFO2", "DEP")), Some(0x7f));
        assert!(find(&pages, "LFO2", "DEP").live);
        // every page of a sound track: a knob with an id is a stock parameter, the rest are read-only
        for p in &pages {
            for k in p.rows.iter().flat_map(|r| r.knobs.iter()) {
                if let Some(id) = k.id {
                    assert!(id <= obclient::transport::MAX_PARAM_ID, "{} {}", p.name, k.short);
                }
            }
        }
    }
}
