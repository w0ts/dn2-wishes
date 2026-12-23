// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Engine views: a machine the app KNOWS gets a custom view (its SYNTH area organised by function in titled
//! panels, with live graphics); a machine it does NOT know gets the generic view (the 40 machine slots as P25..P64,
//! ids learned live). The registry is `view_for`, keyed by the machine type. The filter, amp, LFO and FX areas are
//! common to every engine (`screen`), not part of a view.
//!
//! - custom, full: FM Tone (type 0), dn2-wishes Drum (56)
//! - custom, built from the shared kit (`kit`: columns of panels with small live graphs), one file each: WaveTone,
//!   FM Drum, Swarmer (`stock`), MachineDrum (`md`), Monomachine (`mnm`), the sample machines (`sampler`), FM+
//!   (`fmplus`), Analog 2, Drone, Sophie, TB-303, Plaits, Juno
//! - known, data-driven: a machine in params.json without a view (one panel of fields, table order)
//! - generic: any type not in params.json

mod analog2;
mod drone;
mod fmplus;
pub(crate) mod gfx;
mod juno;
mod kit;
mod kitgrid;
mod md;
mod mnm;
mod plaits;
mod rift;
mod riftgfx;
mod sampler;
mod sophie;
mod stock;
mod tb303;

use crate::algo;
use crate::model::Model;
use crate::pages::{KnobDef, Page, Row};
use crate::theme;
use crate::graph_edit::Axis;
use crate::widgets::*;
use egui::{self, Vec2};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Kind {
    Custom,
    DataDriven,
    Generic,
}

pub trait EngineView {
    fn kind(&self) -> Kind;
    /// Height of the SYNTH area's inside.
    fn height(&self, cx: &Cx, width: f32) -> f32;
    fn synth(&self, ui: &mut egui::Ui, cx: &mut Cx);
}

/// In params.json (a machine with parameters)? Everything else is an unknown engine. MIDI (4) has its own pages.
pub fn is_known(m: &Model, machine_type: u8) -> bool {
    m.catalog().machine(machine_type).is_some_and(|i| !i.params.is_empty())
}

/// The registry: the view of a machine type.
pub fn view_for(m: &Model, machine_type: u8) -> Box<dyn EngineView> {
    match machine_type {
        0 => Box::new(FmTone),
        56 => Box::new(Drum),
        t if !is_known(m, t) => Box::new(Generic),
        t => match custom(t) {
            Some(l) => Box::new(l),
            None => Box::new(DataDriven),
        },
    }
}

/// The custom views built from the shared kit (`engines/kit.rs`), one file per machine or family.
fn custom(t: u8) -> Option<kit::Layout> {
    Some(match t {
        1 => stock::wavetone(),
        2 => stock::fm_drum(),
        3 => stock::swarmer(),
        5 => md::view(),
        obclient::machines::TRX_SD => md::trx_sd(),
        6 => mnm::view(),
        8..=13 | 17 => sampler::view(),
        18 => fmplus::stat(),
        19 => fmplus::par(),
        20 => fmplus::dyn_(),
        51 => analog2::view(),
        52 => drone::view(),
        53 => sophie::view(),
        54 => tb303::view(),
        55 => plaits::view(),
        57 => juno::view(),
        t if obclient::machines::RIFT.iter().any(|(r, _)| *r == t) => rift::view(),
        _ => return None,
    })
}

/// The header line of an unknown engine's SYNTH area.
pub fn banner(m: &Model, track: u8) -> Option<String> {
    let t = m.machine_type(track)?;
    (t != 4 && !is_known(m, t)).then(|| format!("machine type {t} · unknown engine: generic view"))
}

// ------------------------------------------------------------------------------------------------------ FM Tone

pub struct FmTone;

/// FM Tone's Algorithm panel: the numbers in a column beside the diagram (the User, 2026-12-20: "algo selector could
/// be vertical to save space, next to visual").
const ALGO_W: f32 = 176.0;

/// FM Tone's panel heights, all from the field cell's height (`FIELD_H`): the three columns are as tall as the
/// tallest one (macros + phase reset + harmonics) and the other two stretch their graphs to match.
fn fm_heights() -> (f32, f32, f32) {
    let f = FIELD_H;
    let col3 = (82.0 + f) + 62.0 + (36.0 + 2.0 * f) + 16.0;
    let col2 = (36.0 + 2.0 * f) + (36.0 + f) + 8.0;
    let col1 = 2.0 * (84.0 + f) + 8.0;
    (col3, (col3 - col2).max(0.0), (col3 - col1).max(0.0) / 2.0)
}

/// FM Tone's four columns (algorithm, ratios + key tracking, the two envelopes, harmonics + macros), all as tall
/// as the tallest.
fn fm_sizes(total: f32) -> [Vec2; 4] {
    [ALGO_W, 300.0, 366.0, 330.0].map(|w| Vec2::new(w, total))
}

/// Where FM Tone's columns go: side by side when the view is wide enough, wrapped onto more rows when not.
fn fm_rects(ui: &mut egui::Ui, total: f32) -> [egui::Rect; 4] {
    let sizes = fm_sizes(total);
    let width = ui.available_width();
    let (area, _) = ui.allocate_exact_size(Vec2::new(width, flow_height(&sizes, width)), egui::Sense::hover());
    let at = flow_rects(&sizes, width);
    std::array::from_fn(|i| at[i].translate(area.min.to_vec2()))
}

fn op_env(ui: &mut egui::Ui, cx: &mut Cx, title: &str, ids: [u16; 7]) {
    let [del, atk, rst, dec, end, trg, lev] = ids;
    let extra = fm_heights().2;
    panel(ui, Vec2::new(366.0, 84.0 + FIELD_H + extra), title, theme::ACCENT, |ui| {
        ui.horizontal(|ui| {
            let (p, r) = well(ui, Vec2::new(222.0, 44.0 + extra));
            polyline(&p, r, &op_env_points(cx.val(del), cx.val(atk), cx.val(dec), cx.val(end)), theme::ACCENT, true);
            let hs = crate::graph_edit::op_env_handles(r, Axis::stock(cx, del, "Delay", false), Axis::stock(cx, atk, "Attack", false), Axis::stock(cx, dec, "Decay", false), Axis::stock(cx, end, "End", false));
            crate::screen_graphs::engine(ui, cx, &format!("fm-op-{del}"), &hs);
            toggle(ui, cx, rst, "Reset");
            toggle(ui, cx, trg, "Trig");
        });
        ui.horizontal(|ui| {
            for (id, l) in [(del, "Delay"), (atk, "Attack"), (dec, "Decay"), (end, "End"), (lev, "Level")] {
                field(ui, cx, id, l);
            }
        });
    });
}

impl EngineView for FmTone {
    fn kind(&self) -> Kind {
        Kind::Custom
    }

    fn height(&self, _cx: &Cx, width: f32) -> f32 {
        flow_height(&fm_sizes(fm_heights().0), width) + 4.0
    }

    fn synth(&self, ui: &mut egui::Ui, cx: &mut Cx) {
        let (total, extra_mid, _) = fm_heights();
        let rects = fm_rects(ui, total);
        let mut col = |i: usize| {
            let mut c = ui.new_child(egui::UiBuilder::new().max_rect(rects[i]).layout(egui::Layout::top_down(egui::Align::Min)));
            c.spacing_mut().item_spacing = Vec2::new(8.0, 8.0);
            c
        };
        {
            let ui = &mut col(0);
            panel(ui, Vec2::new(ALGO_W, total), "Algorithm", theme::ACCENT, |ui| {
                let cur = cx.val(0x00d6).max(0.0) as usize;
                ui.horizontal_top(|ui| {
                    ui.spacing_mut().item_spacing = Vec2::new(4.0, 2.0);
                    crate::widgets::choice_column(ui, cx, 0x00d6);
                    algo::diagram(ui, Vec2::new(ui.available_width(), 160.0 + extra_mid), &algo::FM_TONE, cur);
                });
                field(ui, cx, 0x00dd, "X-Y Mix");
            });
        }
        {
            let ui = &mut col(1);
            ui.vertical(|ui| {
                ui.spacing_mut().item_spacing = Vec2::new(8.0, 8.0);
                panel(ui, Vec2::new(300.0, 36.0 + 2.0 * FIELD_H), "Ratios  ·  Ratio Offset", theme::ACCENT, |ui| {
                    ui.horizontal(|ui| {
                        for (id, l) in [(0x00d8, "A"), (0x00d9, "B1 / B2"), (0x00d7, "C")] {
                            field_w(ui, cx, id, l, if id == 0x00d9 { 88.0 } else { 68.0 });
                        }
                    });
                    ui.horizontal(|ui| {
                        for (id, l) in [(0x00e0, "Off A"), (0x00e1, "Off B1"), (0x00e2, "Off B2"), (0x00df, "Off C")] {
                            field(ui, cx, id, l);
                        }
                    });
                });
                // the knobs only (the User, 2026-12-20: "key tracking needs only the knobs. why two controls")
                panel(ui, Vec2::new(300.0, 36.0 + FIELD_H + extra_mid), "Key tracking", theme::ACCENT, |ui| {
                    ui.horizontal(|ui| {
                        for (id, l) in [(0x0139, "Operator A"), (0x013a, "Operator B1"), (0x013b, "Operator B2")] {
                            field_w(ui, cx, id, l, 88.0);
                        }
                    });
                });
            });
        }
        {
            let ui = &mut col(2);
            ui.vertical(|ui| {
                ui.spacing_mut().item_spacing = Vec2::new(8.0, 8.0);
                op_env(ui, cx, "Envelope Operator A", [0x00ed, 0x00e4, 0x00ef, 0x00e5, 0x00e6, 0x00ee, 0x00e7]);
                op_env(ui, cx, "Envelope Operator B", [0x00f0, 0x00e8, 0x00f2, 0x00e9, 0x00ea, 0x00f1, 0x00eb]);
            });
        }
        {
            let ui = &mut col(3);
            ui.vertical(|ui| {
                ui.spacing_mut().item_spacing = Vec2::new(8.0, 8.0);
                panel(ui, Vec2::new(330.0, 82.0 + FIELD_H), "Harmonics  ·  Detune  ·  Feedback", theme::ACCENT, |ui| {
                    ui.horizontal(|ui| {
                        let (p, r) = well(ui, Vec2::new(86.0, 46.0));
                        // the harmonics knob blends towards a brighter wave: a sine at the low end, more upper partials above
                        let h = ((cx.val(0x00da) - 37.0) / 52.0).clamp(0.0, 1.0);
                        let pts: Vec<(f32, f32)> = (0..=48)
                            .map(|k| {
                                let t = k as f32 / 48.0;
                                let ph = std::f32::consts::TAU * 1.5 * t;
                                (t, 0.5 + 0.38 * (ph.sin() + h * 0.35 * (3.0 * ph).sin()) / (1.0 + 0.35 * h))
                            })
                            .collect();
                        polyline(&p, r, &pts, theme::ACCENT, false);
                        for (id, l) in [(0x00da, "Harmonics"), (0x00db, "Detune"), (0x00dc, "Feedback")] {
                            field(ui, cx, id, l);
                        }
                    });
                });
                panel(ui, Vec2::new(330.0, 62.0), "Phase reset", theme::ACCENT, |ui| choice(ui, cx, 0x00f3));
                panel(ui, Vec2::new(330.0, 36.0 + 2.0 * FIELD_H), "Macros (A / B pairs)", theme::ACCENT, |ui| {
                    ui.horizontal(|ui| {
                        for (id, l) in [(0x00f5, "Pitch all"), (0x00f6, "Pitch A+B2"), (0x00f7, "Ratio all"), (0x00f8, "AB level")] {
                            field(ui, cx, id, l);
                        }
                    });
                    ui.horizontal(|ui| {
                        for (id, l) in [(0x00f9, "AB attack"), (0x00fa, "AB decay"), (0x00fb, "AB end"), (0x00fc, "AB delay")] {
                            field(ui, cx, id, l);
                        }
                    });
                });
            });
        }
    }
}

// ------------------------------------------------------------------------------------------------ grouped panels

#[derive(Clone, Copy)]
pub struct Group {
    pub title: &'static str,
    pub ids: &'static [u16],
}

/// dn2-wishes Drum: its variant's parameters by what they shape (the variant's own list decides what shows).
const DRUM: &[Group] = &[
    Group { title: "Body", ids: &[0x00fe, 0x0102, 0x00ff, 0x0106, 0x010a] },
    Group { title: "Pitch sweep", ids: &[0x0110, 0x0101, 0x010f, 0x010d] },
    Group { title: "Click & noise", ids: &[0x0112, 0x0113, 0x0104, 0x0103] },
    Group { title: "Drive & velocity", ids: &[0x0116, 0x0114] },
];

const PER_ROW: usize = 6;

/// One panel to draw: its title, its fields, its graphic.
struct Entry {
    title: String,
    ids: Vec<u16>,
}

/// The panels a track's machine gets from `groups` (only the fields it has), plus "Other" for the rest.
fn entries(cx: &Cx, groups: &[Group], skip: &[u16]) -> Vec<Entry> {
    let known: Vec<u16> = groups.iter().flat_map(|g| g.ids.iter().copied()).chain(skip.iter().copied()).collect();
    let rest: Vec<u16> = cx.machine_ids().into_iter().filter(|id| !known.contains(id)).collect();
    let mut v: Vec<Entry> = groups
        .iter()
        .map(|g| Entry { title: g.title.to_string(), ids: g.ids.iter().copied().filter(|id| cx.has_machine(*id)).collect() })
        .filter(|e| !e.ids.is_empty())
        .collect();
    if !rest.is_empty() {
        v.push(Entry { title: "Other".into(), ids: rest });
    }
    v
}

/// Titled panels flowing left to right and wrapping, placed by rectangle (top aligned).
fn flow_panels(ui: &mut egui::Ui, cx: &mut Cx, groups: &[Group], skip: &[u16]) {
    let list = entries(cx, groups, skip);
    let sizes: Vec<Vec2> = list.iter().map(|e| group_size(e.ids.len())).collect();
    let width = ui.available_width();
    let (area, _) = ui.allocate_exact_size(Vec2::new(width, flow_height(&sizes, width)), egui::Sense::hover());
    for (e, r) in list.iter().zip(flow_rects(&sizes, width)) {
        group_panel(ui, cx, r.translate(area.min.to_vec2()), e);
    }
}

/// The size of a group's panel for `n` fields.
fn group_size(n: usize) -> Vec2 {
    let cols = n.min(PER_ROW);
    let rows = n.div_ceil(PER_ROW);
    Vec2::new((cols as f32 * 72.0 + 20.0).max(150.0), 38.0 + rows as f32 * (FIELD_H + 6.0))
}

fn panel_sizes(cx: &Cx, groups: &[Group], skip: &[u16]) -> Vec<Vec2> {
    entries(cx, groups, skip).iter().map(|e| group_size(e.ids.len())).collect()
}

/// Offsets of panels flowing left to right and wrapping at `width` (8 px gaps), each row as tall as its tallest.
/// Where blocks of these sizes go in an area `width` wide: rows that fill the width, every block of a row as tall as
/// the row (`pack.rs`; the User, 2026-12-20). Rectangles relative to the area's top left.
pub fn flow_rects(sizes: &[Vec2], width: f32) -> Vec<egui::Rect> {
    let blocks: Vec<(f32, f32)> = sizes.iter().map(|s| (s.x, s.y)).collect();
    crate::pack::pack(&blocks, width, 8.0).0.iter().map(|s| egui::Rect::from_min_size(egui::pos2(s.x, s.y), Vec2::new(s.w, s.h))).collect()
}

pub fn flow_height(sizes: &[Vec2], width: f32) -> f32 {
    let blocks: Vec<(f32, f32)> = sizes.iter().map(|s| (s.x, s.y)).collect();
    crate::pack::pack(&blocks, width, 8.0).1
}

/// The label of a field: the short name, or the full name when the short one is not unique on this machine.
fn label_of(cx: &Cx, id: u16) -> String {
    let Some(i) = cx.info(id) else { return String::new() };
    let dup = cx.machine_ids().iter().filter(|o| cx.info(**o).is_some_and(|x| x.short == i.short)).count() > 1;
    if dup { i.name } else { i.short }
}

fn group_panel(ui: &mut egui::Ui, cx: &mut Cx, rect: egui::Rect, e: &Entry) {
    panel_at(ui, rect, &e.title, theme::ACCENT, |ui| {
        ui.horizontal_top(|ui| {
            ui.vertical(|ui| {
                for chunk in e.ids.chunks(PER_ROW) {
                    ui.horizontal(|ui| {
                        for id in chunk {
                            let label = label_of(cx, *id);
                            field(ui, cx, *id, &label);
                        }
                    });
                }
            });
        });
    });
}

pub struct DataDriven;

impl EngineView for DataDriven {
    fn kind(&self) -> Kind {
        Kind::DataDriven
    }

    fn height(&self, cx: &Cx, width: f32) -> f32 {
        let per_row = ((width / 72.0) as usize).max(1);
        8.0 + cx.machine_ids().len().div_ceil(per_row) as f32 * (FIELD_H + 6.0)
    }

    fn synth(&self, ui: &mut egui::Ui, cx: &mut Cx) {
        let ids = cx.machine_ids();
        ui.horizontal_wrapped(|ui| {
            for id in ids {
                let label = label_of(cx, id);
                field(ui, cx, id, &label);
            }
        });
    }
}

// ------------------------------------------------------------------------------------------------------- Drum

/// dn2-wishes Drum (56): the variant chips (KICK, CLAP ...) and the variant's own parameters by function.
pub struct Drum;

impl EngineView for Drum {
    fn kind(&self) -> Kind {
        Kind::Custom
    }

    fn height(&self, cx: &Cx, width: f32) -> f32 {
        // the drum-type row: its chips only (the TYPE knob went: the User, 2026-12-20)
        28.0 + flow_height(&panel_sizes(cx, DRUM, &[0x0100]), width)
    }

    fn synth(&self, ui: &mut egui::Ui, cx: &mut Cx) {
        let (choices, current) = variants(cx);
        // the TYPE knob's values per drum type: a click sets the middle of the type's part of the range
        let values = kit::names_of(cx, 0x0100);
        let top = cx.info(0x0100).map_or(127.0, |i| i.max);
        ui.horizontal(|ui| {
            ui.label(egui::RichText::new("Drum type").size(12.0).color(theme::DIM));
            for (n, c) in choices.iter().enumerate() {
                let on = n == current;
                let color = if on { theme::TEXT } else { theme::DIM };
                if ui.selectable_label(on, egui::RichText::new(c).size(12.5).color(color)).clicked() && !on && n < values.len() {
                    cx.set(0x0100, kit::middle(&values, n, top));
                }
            }
        });
        flow_panels(ui, cx, DRUM, &[0x0100]);
    }
}

fn variants(cx: &Cx) -> (Vec<String>, usize) {
    let m = cx.m;
    let Some(t) = m.machine_type(cx.track) else { return (Vec::new(), 0) };
    let Some(sel) = m.catalog().machine(t).and_then(|i| i.selector.as_ref()) else { return (Vec::new(), 0) };
    let cur = m.track_view(cx.track).variant.and_then(|v| sel.choices.iter().position(|c| c == v)).unwrap_or(0);
    (sel.choices.clone(), cur)
}

// ---------------------------------------------------------------------------------------------------- Generic

/// An engine the tables do not know: the machine window's 40 slots as P25..P64, 8 per row, raw 0..127 from the
/// kit. A slot is writable once its id has been learned (`Model::learned`).
pub struct Generic;

pub const GENERIC_PER_ROW: usize = 8;

impl EngineView for Generic {
    fn kind(&self) -> Kind {
        Kind::Generic
    }

    fn height(&self, _cx: &Cx, _width: f32) -> f32 {
        5.0 * (FIELD_H + 8.0) + 34.0
    }

    fn synth(&self, ui: &mut egui::Ui, cx: &mut Cx) {
        let Some(t) = cx.m.machine_type(cx.track) else { return };
        let learned = cx.m.learned.len();
        ui.label(egui::RichText::new(format!("{learned} id(s) learned so far; turn a knob on the DN2 to learn its slot. Raw 0..127 values from the kit.")).size(12.0).color(theme::DIM));
        for row in 0..5 {
            ui.horizontal(|ui| {
                for k in 0..GENERIC_PER_ROW {
                    let slot = 25 + (row * GENERIC_PER_ROW + k) as i32;
                    let id = cx.m.learned.id_for_slot(t, slot);
                    let (info, tip) = slot_info(cx, slot, id);
                    let writable = id.is_some();
                    if let Some(v) = field_raw(ui, &format!("P{slot}"), Some(&info), writable, &tip) {
                        if let Some(id) = id {
                            cx.set(id, v);
                        }
                    }
                }
            });
        }
    }
}

/// The facts of one slot of an unknown engine: raw 0..127, the live value when its id is known.
fn slot_info(cx: &Cx, slot: i32, id: Option<u16>) -> (Info, String) {
    let raw = cx.m.kit.sounds.get(cx.track as usize).and_then(|s| s.slot_value(slot));
    let (value, live) = match id.and_then(|i| cx.m.value_at(cx.track, i, obclient::layout::machine_cell(slot))) {
        Some((v, live)) => (Some(v as f32 / 256.0), live),
        None => (raw.map(f32::from), false),
    };
    let name = match id {
        Some(i) => format!("P{slot} (id {i:#06x})"),
        None => format!("P{slot} (id not learned: read-only)"),
    };
    (Info::plain(format!("P{slot}"), name.clone(), 0.0, 127.0, 0.0, value, live), name)
}

/// The generic view as a `Page` (for `--dump-pages` and the page tabs): P25..P64, 8 per row.
pub fn generic_page(m: &Model, track: u8) -> Option<Page> {
    let t = m.machine_type(track)?;
    let cx = Cx::new(m, track);
    let rows = (0..5)
        .map(|r| Row {
            label: format!("{}", r + 1),
            knobs: (0..GENERIC_PER_ROW)
                .map(|k| {
                    let slot = 25 + (r * GENERIC_PER_ROW + k) as i32;
                    let id = m.learned.id_for_slot(t, slot);
                    let (i, name) = slot_info(&cx, slot, id);
                    KnobDef { id, short: i.short, name, place: None, min: 0.0, max: 127.0, default: 0.0, value: i.value.map(|v| (v * 256.0) as u16), live: i.live }
                })
                .collect(),
        })
        .collect();
    Some(Page { name: "SYN".into(), rows, note: banner(m, track), ..Page::default() })
}

#[cfg(test)]
mod tests {
    use super::*;
    use obclient::Kit;

    fn model() -> Model {
        Model::new(Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap())
    }

    /// kit_probe with T6 turned into machine type 99 (an engine nobody knows).
    pub fn model_99() -> Model {
        let mut raw = include_bytes!("../../../testdata/kit_probe.raw").to_vec();
        raw[obclient::kit::SOUND_BASE + obclient::kit::SOUND_LEN * 5 + obclient::kit::TYPE_OFFSET] = 99;
        Model::new(Kit::parse(&raw).unwrap())
    }

    /// kit_probe with T1 turned into machine `t`.
    fn model_as(t: u8) -> Model {
        let mut raw = include_bytes!("../../../testdata/kit_probe.raw").to_vec();
        raw[obclient::kit::SOUND_BASE + obclient::kit::TYPE_OFFSET] = t;
        Model::new(Kit::parse(&raw).unwrap())
    }

    #[test]
    fn the_registry_picks_custom_for_every_known_machine_and_generic_for_unknown() {
        let m = model();
        let kind = |t: u8| view_for(&m, t).kind();
        for t in [0u8, 1, 2, 3, 5, 6, 8, 9, 10, 11, 12, 13, 17, 18, 19, 20, 51, 52, 53, 54, 55, 56, 57] {
            assert_eq!(kind(t), Kind::Custom, "machine {t}");
        }
        assert_eq!((kind(99), kind(200)), (Kind::Generic, Kind::Generic));
        assert!(is_known(&m, 0) && !is_known(&m, 99) && !is_known(&m, 4));
    }

    #[test]
    fn a_click_on_a_choices_name_opens_its_list_and_sets_the_one_picked() {
        let m = model_as(36);
        let typa = m.catalog().machine(36).unwrap().params[0].id;
        let edits = std::cell::RefCell::new(Vec::new());
        {
            let mut h = egui_kittest::Harness::builder().with_size(egui::vec2(1300.0, 700.0)).build_ui(|ui| {
                let mut cx = Cx::new(&m, 0);
                view_for(&m, 36).synth(ui, &mut cx);
                edits.borrow_mut().extend(cx.edits);
            });
            h.run();
            // the value line of the first knob of the first panel, under the page's picture
            let at = egui::pos2(8.0 + 8.0 + 32.0, 8.0 + 26.0 + 48.0 + 4.0 + FIELD_H - 8.0);
            h.hover_at(at);
            h.run();
            h.drag_at(at);
            h.run();
            h.drop_at(at);
            h.run();
            assert!(edits.borrow().is_empty(), "opening the list writes nothing");
            use egui_kittest::kittest::Queryable;
            h.get_by_label("PULSE").click();
            h.run();
        }
        // six names over 0..120: PULSE is the fifth
        let &[(id, raw)] = &edits.borrow()[..] else { panic!("{:?}", edits.borrow()) };
        assert_eq!(id, typa);
        assert_eq!(m.catalog().machine(36).unwrap().params[0].choices[4], "PULSE");
        assert!((80..100).contains(&(raw >> 8)), "{}", raw >> 8);
    }

    #[test]
    fn every_custom_view_places_every_parameter_of_its_machine() {
        for t in [1u8, 2, 3, 5, 6, 8, 9, 10, 11, 12, 13, 17, 18, 19, 20, 36, 37, 38, 39, 40, 41, 42, 43, 44, 47, 51, 52, 53, 54, 55, 57] {
            let m = model_as(t);
            let cx = Cx::new(&m, 0);
            let cols = (custom(t).expect("a layout").0)(&cx);
            assert!(cols.iter().flatten().all(|s| s.title != "Other"), "machine {t}: a parameter has no panel of its own");
            let retired: &[u16] = if t == 51 { &analog2::OLD_FILTER } else { &[] };
            assert!(kit::unplaced(&cx, &cols).iter().all(|i| retired.contains(i)), "machine {t}");
        }
    }

    #[test]
    fn panels_wrap_and_the_height_follows() {
        let s = [Vec2::new(400.0, 100.0), Vec2::new(400.0, 60.0), Vec2::new(400.0, 80.0)];
        assert_eq!(flow_height(&s, 1300.0), 100.0);
        assert_eq!(flow_height(&s, 850.0), 100.0 + 8.0 + 80.0);
        assert_eq!(flow_height(&s, 500.0), 100.0 + 8.0 + 60.0 + 8.0 + 80.0);
        assert_eq!(flow_height(&[], 500.0), 0.0);
    }

    #[test]
    fn fm_tone_places_every_parameter() {
        let m = model();
        let mach = m.catalog().machine(0).unwrap();
        let src = include_str!("engines.rs");
        for p in &mach.params {
            assert!(src.contains(&format!("0x{:04x}", p.id)), "FM Tone {} {:#06x} is on no panel", p.short, p.id);
        }
    }

    #[test]
    fn a_lamp_machine_the_app_knows_gets_its_page_and_groups_as_other() {
        let mut m = model_as(64);
        let wide = |ty, owner, machine, name: &str| wishmidi::lamps::Wide { ty, owner, machine, name: name.into() };
        m.set_lamps(wishmidi::lamps::Lamps { wide: vec![wide(64, 0x3F7F, 400, "PD"), wide(65, 0x2106, 0, "NEWONE"), wide(66, 0x2001, 3, "FM+ X")], ..Default::default() });
        assert!(!m.is_unknown_engine(0) && banner(&m, 0).is_none());
        assert_eq!(m.machine_name(0), "PD");
        let p = &crate::pages::track_pages(&m, 0)[0];
        let shorts: Vec<&str> = p.rows.iter().flat_map(|r| &r.knobs).map(|k| k.short.as_str()).collect();
        assert_eq!(shorts, ["PD", "CURV", "DET", "FOLD"]);
        let other = m.machine_groups().into_iter().find(|(n, _)| *n == obclient::machines::OTHER).unwrap();
        assert!(other.1.contains(&64) && other.1.contains(&65) && !other.1.contains(&66));
        assert!(m.machine_groups().iter().any(|(n, ts)| *n == "DN2MK2" && ts.contains(&66)), "dn2mk2's owner: its own column");
    }

    #[test]
    fn a_wide_sound_is_its_lamps_machine_once_its_record_and_the_lamps_are_read() {
        // the DN2's kit read gives TERRAIN's sound as byte 0xFE (2026-12-21, T9 "type 254"); its record's WTYPE says 0x3F7F:404
        let mut raw = include_bytes!("../../../testdata/kit_probe.raw").to_vec();
        raw[obclient::kit::SOUND_BASE + obclient::kit::SOUND_LEN * 3 + obclient::kit::TYPE_OFFSET] = 0xFE;
        let mut m = Model::new(Kit::parse(&raw).unwrap());
        assert_eq!(m.machine_type(3), Some(0xFE), "unknown until the record is read");
        let tlv = |f: &[(u16, &[u8])]| -> Vec<u8> { f.iter().flat_map(|(t, v)| [&t.to_be_bytes()[..], &(v.len() as u16).to_be_bytes()[..], v].concat()).collect() };
        let rec = tlv(&[(0x4001, &tlv(&[(0x4006, &(0x7Fu16 << 9 | 404).to_be_bytes())])), (3, &tlv(&[(obclient::wishes::WT_MX_ENV, &[8, 127, 32, 96, 24, 1, 1, 0])]))]);
        let l = obclient::Link { version: 2, ..m.wishes_link(3).unwrap() };
        m.wishes.on_result(&m.wishes_link(3).unwrap(), Ok(wishmidi::record::decode(l, &rec)), std::time::Instant::now());
        assert_eq!(m.machine_type(3), Some(0xFE), "no lamp has it yet");
        let wide = |ty, owner, machine, name: &str| wishmidi::lamps::Wide { ty, owner, machine, name: name.into() };
        m.set_lamps(wishmidi::lamps::Lamps { wide: vec![wide(64, 0x3F7F, 400, "PD"), wide(68, 0x3F7F, 404, "TERRN")], ..Default::default() });
        assert_eq!(m.machine_type(3), Some(68));
        assert_eq!(m.machine_name(3), "TERRN");
        assert_eq!(crate::pixicons::machine_in(m.catalog(), 68), crate::pixicons::parse(&["...#...", "..#.#..", ".#...#.", "#..#..#", "..#.#.."]), "its lamp's icon");
        assert!(crate::pixicons::machine_in(m.catalog(), 64).is_some(), "PD's");
        assert!(!m.is_unknown_engine(3) && banner(&m, 3).is_none());
        let p = &crate::pages::track_pages(&m, 3)[0];
        assert_eq!(p.rows.iter().flat_map(|r| &r.knobs).count(), 40);
        let bank = m.catalog().machine(68).unwrap().params.iter().find(|p| p.short == "BANK").unwrap();
        let rule = crate::format::machine_rule(bank, 68, false, None);
        assert_eq!((rule.text(0), rule.text(127 << 8)), ("CLSC".to_string(), "CHEB".to_string()));
    }

    #[test]
    fn the_dn2s_own_t8_record_names_digikits_analog() {
        // T8's record as the DN2 answered GET on 2026-12-21 (82 B, link v2; its kit byte 0xFE): WTYPE 0xff91 = 0x3F7F:401
        let hex = "0001000640060002ff91000300440013000c7ffe40007ffe40007ffe40000017000207000019001501004f54484552000000414e414c4f4700414e4100001a001101010007574953484553000046444e3800";
        let rec: Vec<u8> = (0..hex.len()).step_by(2).map(|i| u8::from_str_radix(&hex[i..i + 2], 16).unwrap()).collect();
        let mut raw = include_bytes!("../../../testdata/kit_probe.raw").to_vec();
        raw[obclient::kit::SOUND_BASE + obclient::kit::SOUND_LEN * 3 + obclient::kit::TYPE_OFFSET] = 0xFE;
        let mut m = Model::new(Kit::parse(&raw).unwrap());
        let link = m.wishes_link(3).unwrap();
        m.wishes.on_result(&link, Ok(wishmidi::record::decode(obclient::Link { version: 2, ..link }, &rec)), std::time::Instant::now());
        let wide = |ty, machine, name: &str| wishmidi::lamps::Wide { ty, owner: 0x3F7F, machine, name: name.into() };
        m.set_lamps(wishmidi::lamps::Lamps { wide: vec![wide(64, 400, "PD"), wide(65, 401, "ANALOG"), wide(66, 402, "BD")], ..Default::default() });
        assert_eq!((m.machine_type(3), m.machine_name(3).as_str()), (Some(65), "ANALOG"));
    }

    #[test]
    fn an_unknown_type_gets_the_generic_page_with_a_banner() {
        let m = model_99();
        assert!(m.is_unknown_engine(5) && !m.is_unknown_engine(4));
        assert!(banner(&m, 5).unwrap().contains("type 99") && banner(&m, 4).is_none());
        let p = generic_page(&m, 5).unwrap();
        assert_eq!((p.rows.len(), p.rows[0].knobs.len(), p.rows[0].knobs[0].short.as_str()), (5, 8, "P25"));
        assert_eq!(p.rows[4].knobs[7].short, "P64");
        assert!(p.rows.iter().flat_map(|r| &r.knobs).all(|k| k.id.is_none() && k.value.is_some()), "read-only with raw kit values");
        assert_eq!(crate::pages::track_pages(&m, 5)[0].name, "SYN");
    }

    #[test]
    fn a_learned_id_makes_its_slot_writable_and_named() {
        let mut m = model_99();
        m.learned.insert(99, 0x0321, 40);
        let k = &generic_page(&m, 5).unwrap().rows[1].knobs[7]; // slot 25 + 8 + 7 = 40
        assert_eq!((k.short.as_str(), k.id), ("P40", Some(0x0321)));
        assert!(k.name.contains("0x0321"), "{}", k.name);
    }
}
