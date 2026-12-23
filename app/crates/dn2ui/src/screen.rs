// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The whole track screen in one view (as Elektron's own editor groups it, our own look): SYNTH on top (the engine's
//! view), then dense panels packed by their content: BASE / WIDTH FILTER, FILTER, FILTER 2, AMP, ENV2 (LFO 4 while
//! ENV2 is OFF), INSERT, MODULATION (tabs) and FX. The filter, amp, LFO and FX areas are common to every engine; only
//! the SYNTH area depends on the machine (`engines`).

use crate::engines::{banner, view_for, Kind};
use crate::format;
use crate::screen_graphs as sg;
use crate::inserts::{self, InsertState};
use crate::wedit_ui::{self, ChoiceSpec, KnobSpec, WeditUi};
use crate::matrix::{self, Source, TrackMatrix};
use crate::matrix_ui::{self, MatrixEdit};
use crate::model::Model;
use crate::pages::{KnobDef, Page};
use crate::pack::pack;
use crate::shape_edit::{self, Ax, LfoEdit, LfoPic};
use crate::theme;
use crate::widgets::*;
use crate::wpages;
use crate::wpoll::View;
use egui::{self, Align2, FontId, Rect, RichText, Vec2};
use obclient::layout;
use obclient::machines::StarList;
use obclient::wishes::FILTER2_TYPES;
use wishmidi::wedit::{EnvItem, FxSlot, InsertField, WeditItem};
use wishmidi::record::Env4;

/// The tabs of the modulation area: the LFOs and the routes. FILTER 2 and ENV2 are panels of their own.
pub const MOD_TABS: [&str; 4] = ["LFO1", "LFO2", "LFO3", "ROUTES"];
/// With ENV2 OFF, LFO 4 is a tab beside the other LFOs and looks like them (the User, 2026-12-20: "lfo4 should be in
/// the moduation frame. and look like other lfos").
pub const MOD_TABS_LFO4: [&str; 5] = ["LFO1", "LFO2", "LFO3", "LFO4", "ROUTES"];

/// The tabs of a track.
pub fn mod_tabs(lfo4: bool) -> &'static [&'static str] {
    if lfo4 { &MOD_TABS_LFO4 } else { &MOD_TABS }
}

/// ENV2 is OFF and LFO 4 runs in its place: the DN2's READ when there is one, else the record's.
fn lfo4_on(cx: &Cx, w: &WeditUi) -> bool {
    !w.stock() && w.lfo4(cx.track).filter(|_| w.editable(cx.track)).unwrap_or_else(|| cx.matrix().is_some_and(|x| x.env4 == Env4::Lfo4))
}

/// The track's routes as the screen shows them: LFO1-3's DEST and DEP from the kit (live values first), the rest from
/// the wishes record when it was read.
pub fn track_matrix(m: &Model, t: u8) -> TrackMatrix {
    let get = |id: u16| {
        if matrix::LFO_DEP_IDS.contains(&id) {
            m.kit_value(t, layout::common_cell(id)) // the stored depth, not the live attenuverter knob
        } else {
            m.value_at(t, id, layout::common_cell(id)).map(|v| v.0)
        }
    };
    let dec = match m.wishes_view(t) {
        View::Got(d) => Some(d),
        _ => None,
    };
    TrackMatrix::build(dec, matrix::kit_side(get))
}

// ------------------------------------------------------------------------------------------------------ the packing

const GAP: f32 = 8.0;
/// The least height of a graph strip; a panel on a taller line gets the rest.
const STRIP_H: f32 = 54.0;
const TABS_H: f32 = 24.0;
const CHOICE_H: f32 = 24.0;
const LFO_STRIP_H: f32 = 40.0;
const PITCH: f32 = CELL_W + CELL_GAP;

/// The panels below the synth view.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Panel {
    Base,
    Filter,
    Base2,
    Filter2,
    Amp,
    Env2,
    Insert,
    Modulation,
    Fx,
}

/// The reading order: the filters, then the amp and the effects, then what modulates them.
const ORDER: [Panel; 9] = [Panel::Base, Panel::Filter, Panel::Base2, Panel::Filter2, Panel::Amp, Panel::Insert, Panel::Fx, Panel::Modulation, Panel::Env2];
fn panel_w(cols: f32) -> f32 {
    cols * PITCH - CELL_GAP + 2.0 * PANEL_C_SIDE
}

fn rows_h(n: usize) -> f32 {
    n as f32 * Cell::COMPACT.h + (n as f32 - 1.0).max(0.0) * ROW_GAP
}

/// A panel with a graph strip over `rows` rows of cells.
fn strip_panel_h(strip: f32, rows: usize) -> f32 {
    PANEL_C_TOP + strip + ROW_GAP + rows_h(rows) + PANEL_C_BOTTOM
}

/// `(narrowest width, natural height)` of a panel: the width that holds its cells, the height of its content.
fn spec(p: Panel) -> (f32, f32) {
    match p {
        Panel::Base => (panel_w(2.0), PANEL_C_TOP + STRIP_H + ROW_GAP + rows_h(1) + ROW_GAP + CHOICE_H + PANEL_C_BOTTOM),
        Panel::Filter => (panel_w(6.0), strip_panel_h(STRIP_H, 2)),
        Panel::Base2 => spec(Panel::Base),
        Panel::Filter2 => (panel_w(6.0), strip_panel_h(STRIP_H, 2)),
        Panel::Amp => (panel_w(6.0), strip_panel_h(STRIP_H, 2)),
        Panel::Env2 => (panel_w(5.0), strip_panel_h(STRIP_H, 2)),
        Panel::Insert => (panel_w(INSERT_COLS as f32), strip_panel_h(0.0, 2) - GAP),
        Panel::Modulation => (panel_w(8.0), PANEL_C_TOP + TABS_H + ROW_GAP + LFO_STRIP_H + ROW_GAP + rows_h(1) + PANEL_C_BOTTOM),
        Panel::Fx => (panel_w(6.0), PANEL_C_TOP + rows_h(2) + PANEL_C_BOTTOM),
    }
}


/// `machine_pick` gets the machine type chosen in the SYNTH header's selector this frame (the app asks to confirm).
/// `w` carries the dn2-wishes cells' editing (command 90): what they show, what they ask for.
/// The lower panels in their order. Stock 1.12 has no FILTER 2 (nor its BASE / WIDTH), ENV2 / LFO 4 or INSERT: their
/// panels go, and the others pack up with no hole (the User, 2026-12-21).
fn panels(stock: bool) -> Vec<Panel> {
    ORDER.iter().copied().filter(|p| !(stock && matches!(p, Panel::Base2 | Panel::Filter2 | Panel::Env2 | Panel::Insert))).collect()
}

pub fn track_screen(ui: &mut egui::Ui, m: &Model, t: u8, tab: &mut String, machine_pick: &mut Option<u8>, filter_pick: &mut Option<u8>, routes: &mut Vec<MatrixEdit>, w: &mut WeditUi) -> Vec<(u16, u16)> {
    // the DN2's live routes when MATRIX EDIT answers (newer than the kit and the record), else the kit's and record's
    // stock firmware: no modulation matrix (the User, 2026-12-21: "no modulation matrix. the good old way"): no route
    // badges, jacks, drop targets or route menus; each LFO's own DEST / DEPTH are stock's parameters
    let mut cx = if w.stock() {
        Cx::new(m, t)
    } else {
        let matrix = w.mx(t).map(TrackMatrix::from_list).unwrap_or_else(|| track_matrix(m, t));
        Cx::new(m, t).with_matrix(matrix, w.mx_editable(t))
    };
    let mx_msg = w.mx_msg().to_string();
    let view = m.track_view(t).variant.map(str::to_string);
    ui.horizontal(|ui| {
        *machine_pick = crate::machine_ui::header_picker(ui, m, t);
        if let Some(v) = view {
            ui.label(RichText::new(format!("· {v}")).size(16.0).color(theme::ACCENT));
        }
        // the track's level (the DN2's LEVEL / DATA knob on every page; the User, 2026-12-20: "level button for each
        // track is missing. put it here")
        ui.add_space(12.0);
        level_slider(ui, &mut cx);
        if let Some(b) = banner(m, t) {
            ui.label(RichText::new(b).size(14.0).strong().color(theme::WARN));
        }
        if !mx_msg.is_empty() {
            ui.label(RichText::new(&mx_msg).size(13.0).color(theme::WARN));
        }
        if m.no_room(t) {
            ui.label(RichText::new("no room on the DN2: this track is silent").size(13.0).color(theme::WARN));
        }
        w.show_note(ui);
    });
    ui.add_space(4.0);
    egui::ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
        ui.spacing_mut().item_spacing = Vec2::new(GAP, GAP);
        let avail = ui.available_width();
        // the instrument on top, always; then the modulators and effects, always in the same order (the User, 2026-12-20)
        if let Some(mt) = m.machine_type(t) {
            let engine = view_for(m, mt);
            // no "SYNTH · machine" title: the header right above names the machine (the User, 2026-12-17)
            let title = match engine.kind() {
                Kind::DataDriven => "fields in table order (no custom view yet)".to_string(),
                _ => String::new(),
            };
            let h = engine.height(&cx, avail - 16.0) + if title.is_empty() { 14.0 } else { 34.0 };
            let (rect, _) = ui.allocate_exact_size(Vec2::new(avail, h), egui::Sense::hover());
            panel_at(ui, rect, &title, theme::ACCENT, |ui| engine.synth(ui, &mut cx));
        }
        ui.add_space(2.0);
        let order = panels(w.stock());
        let specs: Vec<(f32, f32)> = order.iter().map(|p| spec(*p)).collect();
        let (spots, total) = pack(&specs, avail, GAP);
        let (area, _) = ui.allocate_exact_size(Vec2::new(avail, total), egui::Sense::hover());
        for (p, s) in order.iter().zip(&spots) {
            let rect = Rect::from_min_size(area.min + Vec2::new(s.x, s.y), Vec2::new(s.w, s.h));
            let strip = STRIP_H + s.extra_h;
            match p {
                Panel::Base => band_panel(ui, &mut cx, rect, strip),
                Panel::Filter => filter_panel(ui, &mut cx, rect, strip),
                Panel::Base2 => band2_panel(ui, &mut cx, w, rect, strip),
                Panel::Filter2 => filter2_panel(ui, &mut cx, w, rect, strip),
                Panel::Amp => amp_panel(ui, &mut cx, rect, strip),
                Panel::Env2 => env2_panel(ui, &mut cx, w, rect, strip),
                Panel::Insert => insert_panel(ui, &mut cx, w, rect),
                Panel::Modulation => modulation_panel(ui, &mut cx, w, rect, tab),
                Panel::Fx => fx_panel(ui, &mut cx, w, rect),
            }
        }
    });
    if let Some(said) = cx.with_mcx(|mcx| cx.matrix_edits.iter().map(|e| matrix_ui::describe(e, mcx)).collect::<Vec<_>>()) {
        for s in said {
            eprintln!("route edit: {s}");
        }
    }
    routes.append(&mut cx.matrix_edits);
    cx.flush_late(); // the graphs' handles write through `set_late`
    *filter_pick = cx.filter_pick;
    cx.edits
}

// ---------------------------------------------------------------------------------------------------------- pieces

/// The track's level (Track Level, LEV, 0x0a: the DN2's LEVEL / DATA knob on the track's pages) as a slider in the
/// header (the User, 2026-12-20: "it should be a slider"). Double-click: 100, the DN2's default.
fn level_slider(ui: &mut egui::Ui, cx: &mut Cx) {
    const ID: u16 = 0x0a;
    let v = cx.info(ID).and_then(|i| i.value);
    let (r, resp) = ui.allocate_exact_size(Vec2::new(150.0, 20.0), egui::Sense::click_and_drag());
    let p = ui.painter_at(r);
    p.rect_filled(r, 4.0, theme::WELL);
    if let Some(v) = v {
        let k = (v / 127.0).clamp(0.0, 1.0);
        p.rect_filled(Rect::from_min_size(r.min, Vec2::new(r.width() * k, r.height())), 4.0, theme::ACCENT.gamma_multiply(0.45));
    }
    let edge = if resp.hovered() || resp.dragged() { theme::ACCENT } else { theme::LINE };
    p.rect_stroke(r, 4.0, egui::Stroke::new(1.0, edge), egui::StrokeKind::Inside);
    let text = v.map_or("LEVEL —".to_string(), |v| format!("LEVEL {}", v as i32));
    p.text(r.center(), Align2::CENTER_CENTER, text, FontId::proportional(12.0), theme::TEXT);
    let resp = resp.on_hover_text("Track level: the DN2's LEVEL / DATA knob on this track's pages (0..127); drag, double-click: 100");
    if resp.double_clicked() {
        cx.set(ID, 100.0);
    } else if let Some(at) = resp.interact_pointer_pos().filter(|_| resp.dragged() || resp.clicked()) {
        let n = (((at.x - r.min.x) / r.width()).clamp(0.0, 1.0) * 127.0).round();
        if v != Some(n) {
            cx.set(ID, n);
        }
    }
}

/// Wells side by side across the panel, with these shares of its width, each `h` high.
fn wells(ui: &mut egui::Ui, h: f32, shares: &[f32]) -> Vec<(egui::Painter, Rect)> {
    let room = ui.available_width() - CELL_GAP * (shares.len() as f32 - 1.0);
    let total: f32 = shares.iter().sum();
    ui.horizontal(|ui| shares.iter().map(|s| well(ui, Vec2::new(room * s / total, h))).collect()).inner
}

/// The ENV1 / ENV2 output port, in the panel's title row.
fn port_at(ui: &mut egui::Ui, cx: &mut Cx, rect: Rect, source: Source) {
    if cx.m.stock_fw {
        return; // the routes are Wishes'
    }
    let at = Rect::from_min_size(rect.right_top() + Vec2::new(-68.0, 1.0), Vec2::new(64.0, 24.0));
    let edit = cx.with_mcx(|mcx| ui.scope_builder(egui::UiBuilder::new().max_rect(at), |ui| matrix_ui::source_port(ui, mcx, source)).inner).flatten();
    cx.matrix_edits.extend(edit);
    // the scope moved the cursor: put it back below the panel
    ui.advance_cursor_after_rect(rect);
}

fn band_panel(ui: &mut egui::Ui, cx: &mut Cx, rect: Rect, strip: f32) {
    panel_compact(ui, rect, "BASE / WIDTH", theme::FILT, |ui| {
        let (p, r) = well(ui, Vec2::new(ui.available_width(), strip));
        polyline(&p, r, &trapezoid_points(cx.val(0x37), cx.val(0x38)), theme::FILT, true);
        sg::band(ui, cx, r, theme::FILT);
        ui.horizontal(|ui| {
            field_c(ui, cx, 0x37, "Base", 1.0, None);
            field_c(ui, cx, 0x38, "Width", 1.0, None);
        });
        choice_named(ui, cx, 0x3f, &["Pre", "Post"]);
    });
}

/// FILTER 2's BASE / WIDTH as FILTER 1's panel (the User, 2026-12-20: "filter two also has this, no ?"): the band, Base,
/// Width, Pre / Post (BW.RT).
fn band2_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect, strip: f32) {
    let p = wpages::filter2_page(cx.m, cx.track);
    let (base, width) = (live_of(&p, w, cx.track, "BASE"), live_of(&p, w, cx.track, "WDTH"));
    let track = cx.track;
    if f2_off(&p, w, track) {
        // FILTER 2 OFF: nothing to show (the User, 2026-12-20: "when off both these should be empty")
        panel_compact(ui, rect, "BASE / WIDTH 2", theme::FILT, |_| {});
        return;
    }
    panel_compact(ui, rect, "BASE / WIDTH 2", theme::FILT, |ui| {
        let (pt, r) = well(ui, Vec2::new(ui.available_width(), strip));
        polyline(&pt, r, &trapezoid_points(base, width), theme::FILT, true);
        sg::band2(ui, cx, w, &p, r, theme::FILT);
        ui.horizontal(|ui| {
            for (s, l) in [("BASE", "Base"), ("WDTH", "Width")] {
                if let Some(k) = knob_of(&p, s) {
                    wish_cell_as(ui, cx, w, &p.name, k, Look { cols: 1.0, label: l, names: None });
                }
            }
        });
        let item = WeditItem::Filter2(wishmidi::wedit::F2Item::BwRt);
        let cur = w.value(track, item);
        let editable = w.editable(track);
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 2.0;
            ui.spacing_mut().button_padding.x = 3.0;
            for (n, o) in ["Pre", "Post"].iter().enumerate() {
                let on = cur == Some(n as u16);
                let r = ui.add_enabled(editable, egui::Button::selectable(on, RichText::new(*o).size(12.5).color(if on { theme::TEXT } else { theme::DIM })));
                let r = r.on_hover_text("The band before (Pre) or after (Post) FILTER 2").on_disabled_hover_text("read-only here: needs Wishes 2.0 on the DN2");
                if r.clicked() && !on {
                    w.set(track, item, n as f32);
                }
            }
        });
    });
}

/// FILTER 1's own knobs per machine (`obclient::header::FILTERS` order): each machine has its own parameters on the
/// DN2 (params.json: MULTI-MODE 0x27-0x29, LOWPASS 4 0x2a-0x2b, EQUALIZER 0x2c-0x2e, COMB - 0x39-0x3b, LEGACY
/// 0x3c-0x3e, COMB + 0x15c-0x15e); the envelope, Env depth and Key track are shared.
pub fn filter1_knobs(machine: u8) -> &'static [(u16, &'static str)] {
    match machine {
        1 => &[(0x2a, "Freq"), (0x2b, "Res")],
        2 => &[(0x2c, "Freq"), (0x2d, "Gain"), (0x2e, "Q")],
        3 => &[(0x39, "Freq"), (0x3a, "Feedback"), (0x3b, "LPF")],
        4 => &[(0x3c, "Freq"), (0x3d, "Res"), (0x3e, "Type")],
        5 => &[(0x15c, "Freq"), (0x15d, "Feedback"), (0x15e, "LPF")],
        // the ANALOG filters read Multi-Mode's records; the third is their MODE (csrc/msel/msel.c)
        7..=11 => &[(0x27, "Freq"), (0x28, "Res"), (0x29, "Mode")],
        _ => &[(0x27, "Freq"), (0x28, "Res"), (0x29, "Type")],
    }
}

fn filter_panel(ui: &mut egui::Ui, cx: &mut Cx, rect: Rect, strip: f32) {
    let machine = cx.m.filter_type(cx.track).unwrap_or(0);
    let knobs = filter1_knobs(machine);
    let curve = (knobs[0].0, knobs[1].0);
    let third = knobs.get(2).map_or(0.0, |k| cx.val(k.0));
    panel_compact(ui, rect, "FILTER", theme::FILT, |ui| {
        let w = wells(ui, strip, &[2.0, 3.0]);
        polyline(&w[0].0, w[0].1, &crate::widgets::filter1_points(machine, cx.val(curve.0), cx.val(curve.1), third), theme::FILT, false);
        let env = adsr_points(cx.val(0x2f), cx.val(0x30), 0.0, cx.val(0x31), cx.val(0x32), cx.val(0x33));
        polyline(&w[1].0, w[1].1, &env, theme::FILT, true);
        sg::filter1(ui, cx, w[0].1, theme::FILT, curve, machine, third);
        sg::filter1_env(ui, cx, w[1].1, theme::FILT);
        ui.horizontal(|ui| {
            for &(id, l) in knobs.iter().chain(&[(0x34, "Env depth"), (0x36, "Key track")]) {
                field_c(ui, cx, id, l, 1.0, None);
            }
        });
        ui.horizontal(|ui| {
            for (id, l) in [(0x2f, "Delay"), (0x30, "Attack"), (0x31, "Decay"), (0x32, "Sustain"), (0x33, "Release")] {
                field_c(ui, cx, id, l, 1.0, None);
            }
        });
    });
    // FILTER 1's machine in the title bar (the User, 2026-12-20: "filter one misses the engine selection"): the sound
    // record's filter type, changed through a sound header (common 0x29 "Filter Type" is something else)
    // the same list as FILTER 2's but OFF (the User, 2026-12-20); stock 1.12 has only its six
    let groups = filter_groups(false, cx.m.stock_fw);
    let cur = cx.m.filter_type(cx.track);
    title_bar(ui, rect, "FILTER", |ui| {
        if let Some(v) = crate::machine_ui::grouped_chip(ui, &groups, cur, true, "FILTER 1's machine: click to pick (sent in the sound header)", Some(StarList::Filter1)) {
            cx.filter_pick = Some(v);
        }
        // RST beside the machine, as FILTER 2's (the User, 2026-12-20: "reset should be in the same position (left)")
        let on = cx.info(0x35).and_then(|i| i.value).map(|v| v >= 0.5);
        if rst_chip(ui, on, true, "Envelope reset: each note restarts the filter envelope (click to switch)") {
            cx.set(0x35, if on == Some(true) { 0.0 } else { 1.0 });
        }
    });
}

fn amp_panel(ui: &mut egui::Ui, cx: &mut Cx, rect: Rect, strip: f32) {
    panel_compact(ui, rect, "AMP", theme::AMPC, |ui| {
        let (p, r) = well(ui, Vec2::new(ui.available_width(), strip));
        // AHD (MODE 0) has no sustain or release, as ENV2's AHD (the User, 2026-12-20: "they should be the same")
        let adsr = cx.val(0x4c) >= 0.5;
        let (sus, rel) = if adsr { (cx.val(0x44), cx.val(0x45)) } else { (0.0, 0.0) };
        let env = adsr_points(cx.val(0x40), cx.val(0x41), cx.val(0x42), cx.val(0x43), sus, rel);
        polyline(&p, r, &env, theme::AMPC, true);
        sg::amp_env(ui, cx, r, theme::AMPC, adsr);
        ui.horizontal(|ui| {
            for (id, l) in [(0x40, "Delay"), (0x41, "Attack"), (0x42, "Hold"), (0x43, "Decay"), (0x44, "Sustain"), (0x45, "Release")] {
                field_c(ui, cx, id, l, 1.0, None);
            }
        });
        ui.horizontal(|ui| {
            // Pan only: BALANCE (0x49) is the same control (the User, 2026-12-20: "pan and balance are the same")
            for (id, l) in [(0x4a, "Pan"), (0x4b, "Volume")] {
                field_c(ui, cx, id, l, 1.0, None);
            }
        });
    });
    title_bar(ui, rect, "AMP", |ui| {
        head_field(ui, cx, 0x4c, "Mode");
        let on = cx.info(0x4d).and_then(|i| i.value).map(|v| v >= 0.5);
        if rst_chip(ui, on, true, "Envelope reset: each note restarts the amp envelope (click to switch)") {
            cx.set(0x4d, if on == Some(true) { 0.0 } else { 1.0 });
        }
    });
    port_at(ui, cx, rect, Source::Env1);
}

// ------------------------------------------------------------------------------------- the dn2-wishes panels

/// A knob of a wishes page as a destination code: FILTER 2's and ENV2's knobs can be routed to, LFO 4's cannot.
fn wishes_dest(page: &str, short: &str) -> Option<u8> {
    match page {
        "FILTER 2" => matrix::dest_of_filter2(short),
        "ENV2" => matrix::dest_of_env2(short),
        _ => None,
    }
}

pub(crate) fn knob_of<'a>(p: &'a Page, short: &str) -> Option<&'a KnobDef> {
    p.rows.iter().flat_map(|r| r.knobs.iter()).find(|k| k.short == short)
}

/// A wishes value as shown: the record's, else the firmware's default.
fn shown_of(p: &Page, short: &str) -> f32 {
    knob_of(p, short).map(|k| k.value.map(|v| (v >> 8) as f32).unwrap_or(k.default)).unwrap_or(0.0)
}

/// A cell (labelled by `info.short`) with the track's modulation hook when `dest` is a destination a route can reach; with its response.
fn hooked_cell(ui: &mut egui::Ui, cx: &mut Cx, info: &Info, writable: bool, tip: &str, cell: Cell, dest: Option<u8>) -> (Option<f32>, egui::Response) {
    let mut edit: Option<MatrixEdit> = None;
    let hooked = dest.and_then(|d| cx.with_mcx(|mcx| field_cell_r(ui, &info.short, Some(info), writable, tip, cell, Some(Hook { cx: mcx, dest: d, edit: &mut edit }))));
    let out = match hooked {
        Some(r) => r,
        None => field_cell_r(ui, &info.short, Some(info), writable, tip, cell, None),
    };
    cx.matrix_edits.extend(edit);
    out
}

/// One wishes knob as a compact cell (it has no Overbridge id; the right-click menu and the drop target of its
/// modulation come with it, as on every knob). It is editable (command 90) while the track's READ is in hand, else
/// read-only from the record: edit on the DN2.
fn wish_cell(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, page: &str, k: &KnobDef, cols: f32) {
    wish_cell_as(ui, cx, w, page, k, Look { cols, label: &k.short, names: None });
}

/// How a wishes cell is drawn: its width in columns, its label, its value names.
struct Look<'a> {
    cols: f32,
    label: &'a str,
    names: Option<Vec<String>>,
}

/// [`wish_cell`] with its own label and value names (LFO 4's cells, drawn as LFO1-3's).
fn wish_cell_as(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, page: &str, k: &KnobDef, look: Look) {
    let Look { cols, label, names } = look;
    let cell = Cell::compact(cols);
    let fallback = k.value.map(|v| v as f32 / 256.0);
    let ro_tip = format!("{} ({}..{})  read-only here: edit on the DN2", k.name, k.min, k.max);
    let item = wedit_ui::item_for(page, &k.short);
    let (info, writable) = match item {
        Some(item) => w.knob_info(cx.track, &KnobSpec { label: label.to_string(), name: k.name.clone(), item, cell, min: k.min, max: k.max, default: k.default, names, fallback, enabled: true, ro_tip: String::new() }),
        None => {
            let mut i = Info::plain(label.to_string(), k.name.clone(), k.min, k.max, k.default, fallback, false);
            i.names = names;
            (i, false)
        }
    };
    let tip = if writable { WeditUi::edit_tip(&info) } else { ro_tip };
    let (new, resp) = hooked_cell(ui, cx, &info, writable, &tip, cell, wishes_dest(page, &k.short));
    if let (true, Some(item)) = (writable, item) {
        w.finish(cx.track, item, new, &resp);
    }
}

/// The pick list of a wishes knob that is a choice, if it is one.
fn wish_choice(page: &str, k: &KnobDef) -> Option<ChoiceSpec> {
    let list = |names: &[&str]| names.iter().enumerate().map(|(i, n)| (i as u16, n.to_string())).collect::<Vec<_>>();
    let (options, short) = match (page, k.short.as_str()) {
        ("FILTER 2", "TYPE") => (list(&FILTER2_TYPES), Some(list(&TYPE_SHORT))),
        ("ENV2", "RSET") => (list(&RSET_NAMES), None),
        ("ENV2", "MODE") => (list(&["AHD", "ADSR"]), None),
        _ => return None,
    };
    let item = wedit_ui::item_for(page, &k.short)?;
    Some(ChoiceSpec { label: k.short.clone(), item, cell: Cell::compact(1.0), options, short, fallback: k.value.map(|v| v >> 8), ro_tip: format!("{}  read-only here: edit on the DN2", k.name), effects: false })
}

/// ENV2's RSET as a reset switch (values 0, 1); its third value, 2, is ENV2 OFF (LFO 4 runs in its place), picked in
/// the panel's title bar (the User, 2026-12-20: "when env2 is off, we should have LFo4": the list said OFF for "reset
/// off", read as ENV2 off).
const RSET_NAMES: [&str; 2] = ["OFF", "ON"];

/// ENV2 ON / OFF in the title bar of ENV2's panel (and of LFO 4's, which is ENV2 OFF): RSET 2 is OFF; ON gives it
/// RSET OFF back.
fn env2_onoff(ui: &mut egui::Ui, w: &mut WeditUi, track: u8, off: bool) {
    let tip = if w.editable(track) { "ENV2 OFF: a 4th LFO runs in its place (RSET's third position on the DN2)" } else { "ENV2 ON / OFF; read-only here: needs Wishes 2.0 on the DN2" };
    // ON / OFF: a click switches
    let resp = flip_chip(ui, Some(if off { "ENV2 OFF" } else { "ON" }), w.editable(track), tip);
    if resp.clicked() && w.editable(track) {
        w.set(track, WeditItem::EnvLfo(EnvItem::Rset), if off { 0.0 } else { 2.0 });
    }
}

/// A row of wishes cells: the shorts in order (one cell each), then `extra` (a pick list the page adds).
fn wish_row(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, p: &Page, shorts: &[&str], extra: Option<&ChoiceSpec>) {
    ui.horizontal(|ui| {
        for s in shorts {
            let Some(k) = knob_of(p, s) else { continue };
            match wish_choice(&p.name, k) {
                Some(c) => w.choice(ui, cx.track, &c),
                None => wish_cell(ui, cx, w, &p.name, k, 1.0),
            }
        }
        if let Some(c) = extra {
            w.choice(ui, cx.track, c);
        }
    });
}


/// The wishes settings shown in a panel's title bar instead of its rows: FILTER 2's TYPE, ENV2's MODE, the RSETs.
const HEAD_SHORTS: [&str; 3] = ["TYPE", "MODE", "RSET"];

fn without<'a>(row: &[&'a str], drop: [&str; 3]) -> Vec<&'a str> {
    row.iter().copied().filter(|s| !drop.contains(s)).collect()
}

/// A wishes value as the graphs draw it: the READ's (or the user's), else the record's.
pub(crate) fn live_of(p: &Page, w: &WeditUi, track: u8, short: &str) -> f32 {
    let live = wedit_ui::item_for(&p.name, short).filter(|_| w.editable(track)).and_then(|i| w.native(track, i));
    live.unwrap_or_else(|| shown_of(p, short))
}

/// FILTER 2's TYPE as the short names that fit a cell.
const TYPE_SHORT: [&str; 12] = ["OFF", "MULTI", "LP4", "EQ", "COMB-", "LEGACY", "COMB+", "SVF", "LADR", "OTA", "DIOD", "MS20"];

/// FILTER 2's cells by row, in the order the panel lays them out (every one of `obclient::wishes::FILTER2`).
pub const FILTER2_ROWS: [&[&str]; 2] = [&["TYPE", "FREQ", "RES", "G", "ENV", "KEY.T", "DRIV"], &["DEL", "ATK", "DEC", "SUS", "REL"]];
/// FILTER 2's cells in its title bar: MIX (a slider), PAR (SER / PAR), RSET (RST).
pub const F2_HEAD_CELLS: [&str; 3] = ["MIX", "PAR", "RSET"];
/// FILTER 2's band, in its own BASE / WIDTH panel.
pub const BAND2_CELLS: [&str; 3] = ["BASE", "WDTH", "BW.RT"];
/// ENV2's cells, and LFO 4's, by row.
pub const ENV2_ROWS: [&[&str]; 2] = [&["ATK", "HOLD", "DEC", "SUS", "REL"], &["MODE", "RSET", "DEP"]];
/// ENV2's knobs not shown: DEST (its routes are the ROUTES table's; the User, 2026-12-20: "the env2 dest does nothing").
pub const ENV2_HIDDEN: [&str; 1] = ["DEST"];
pub const LFO4_ROWS: [&[&str]; 2] = [&["SPD", "MULT", "FADE", "DEST", "WAVE"], &["SPH", "MODE", "DEP"]];

/// FILTER 2 beside FILTER with the same look: the response curve (by its TYPE) and the envelope, the knobs in rows.
fn filter2_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect, strip: f32) {
    let p = wpages::filter2_page(cx.m, cx.track);
    let live = |short: &str| live_of(&p, w, cx.track, short);
    let has_ty = w.editable(cx.track) || knob_of(&p, "TYPE").is_some_and(|k| k.value.is_some());
    let ty = has_ty.then(|| live("TYPE") as usize);
    let title = "FILTER 2";
    if f2_off(&p, w, cx.track) {
        panel_compact(ui, rect, title, theme::FILT, |_| {});
        // OFF picks from the same columns as every other type
        if let Some(c) = knob_of(&p, "TYPE").and_then(|k| wish_choice(&p.name, k)) {
            title_bar(ui, rect, title, |ui| f2_type_chip(ui, w, cx.track, &c));
        }
        return;
    }
    let (curve, env) = (crate::widgets::filter2_points_g(ty.unwrap_or(0), live("FREQ"), live("RES"), live("G")), adsr_points(live("DEL"), live("ATK"), 0.0, live("DEC"), live("SUS"), live("REL")));
    panel_compact(ui, rect, title, theme::FILT, |ui| {
        let wl = wells(ui, strip, &[2.0, 3.0]);
        polyline(&wl[0].0, wl[0].1, &curve, theme::FILT, false);
        polyline(&wl[1].0, wl[1].1, &env, theme::FILT, true);
        sg::filter2(ui, cx, w, &p, ty.unwrap_or(0), wl[0].1, theme::FILT);
        sg::filter2_env(ui, cx, w, &p, wl[1].1, theme::FILT);
        // FILTER 1's names and order (the User, 2026-12-20: "align filter one and two as much as possible"); RSET is
        // the title bar's RST
        let names = filter2_labels(ty.unwrap_or(0));
        for row in FILTER2_ROWS {
            ui.horizontal(|ui| {
                for s in without(row, HEAD_SHORTS).into_iter().filter(|s| *s != "RSET") {
                    let Some(k) = knob_of(&p, s) else { continue };
                    let label = names.iter().find(|(n, _)| *n == s).map_or(s, |(_, l)| *l);
                    match wish_choice(&p.name, k) {
                        Some(c) => w.choice(ui, cx.track, &c),
                        None => wish_cell_as(ui, cx, w, &p.name, k, Look { cols: 1.0, label, names: None }),
                    }
                }
            });
        }
    });
    let track = cx.track;
    if let Some(c) = knob_of(&p, "TYPE").and_then(|k| wish_choice(&p.name, k)) {
        let item = WeditItem::Filter2(wishmidi::wedit::F2Item::Rset);
        title_bar(ui, rect, title, |ui| {
            f2_type_chip(ui, w, track, &c);
            let on = w.value(track, item).map(|v| v != 0);
            let tip = if w.editable(track) { "Envelope reset: each note restarts FILTER 2's envelope (click to switch)" } else { "Envelope reset; read-only here: needs Wishes 2.0 on the DN2" };
            if rst_chip(ui, on, w.editable(track), tip) {
                w.set(track, item, if on == Some(true) { 0.0 } else { 1.0 });
            }
        });
    }
    // the routing and the mix together on the right (the User, 2026-12-20: "parallel and serial should be a toggle on
    // the title bar of filter two. together with the mix knob")
    title_bar_right(ui, rect, title, |ui| {
        f2_mix(ui, w, track);
        f2_par(ui, w, track);
    });
}

/// FILTER 2's MIX as a slider and its routing SER / PAR as a switch, in the title bar (the User, 2026-12-20: "mix
/// serial/parallel should be a slider in the filter 2 title bar"). On the DN2 (Wishes 2.0) both are on FLTR 2/4 while
/// FILTER 2 is on: ROUT on B (SER / PAR), MIX on C. SER = after FILTER 1, PAR = beside it on the dry sound.
fn f2_mix(ui: &mut egui::Ui, w: &mut WeditUi, track: u8) {
    use wishmidi::wedit::F2Item;
    let (mix, par) = (WeditItem::Filter2(F2Item::Mix), WeditItem::Filter2(F2Item::Par));
    let editable = w.editable(track);
    let ro = "read-only here: needs Wishes 2.0 on the DN2";
    let _ = par;
    let v = w.value(track, mix).map(f32::from);
    let (r, resp) = ui.allocate_exact_size(Vec2::new(58.0, 16.0), if editable { egui::Sense::click_and_drag() } else { egui::Sense::hover() });
    let p = ui.painter_at(r);
    p.rect_filled(r, 3.0, theme::WELL);
    if let Some(v) = v {
        let k = (v / 127.0).clamp(0.0, 1.0);
        p.rect_filled(Rect::from_min_size(r.min, Vec2::new(r.width() * k, r.height())), 3.0, theme::FILT.gamma_multiply(0.55));
        p.text(r.center(), Align2::CENTER_CENTER, format!("MIX {}", v as i32), FontId::proportional(10.5), theme::TEXT);
    } else {
        p.text(r.center(), Align2::CENTER_CENTER, "MIX —", FontId::proportional(10.5), theme::DIM);
    }
    let tip = format!("FILTER 2's mix: how much of it is heard (0..127); drag{}", if editable { ", double-click: 127" } else { "" });
    let resp = if editable { resp.on_hover_text(tip) } else { resp.on_hover_text(ro) };
    if editable {
        if resp.double_clicked() {
            w.set(track, mix, 127.0);
        } else if let Some(at) = resp.interact_pointer_pos().filter(|_| resp.dragged() || resp.clicked()) {
            let n = (((at.x - r.min.x) / r.width()).clamp(0.0, 1.0) * 127.0).round();
            if v != Some(n) {
                w.set(track, mix, n);
            }
        }
    }
}

/// FILTER 2's routing as a SER / PAR switch beside its TYPE: SER = after FILTER 1, PAR = beside it on the dry sound
/// (on the DN2: FLTR 2/4's ROUT).
fn f2_par(ui: &mut egui::Ui, w: &mut WeditUi, track: u8) {
    let par = WeditItem::Filter2(wishmidi::wedit::F2Item::Par);
    let editable = w.editable(track);
    let on = w.value(track, par).map(|v| v != 0);
    let text = match on { Some(true) => "PAR", Some(false) => "SER", None => "SER" };
    let tip = if editable { "SER: FILTER 2 after FILTER 1; PAR: beside it, on the dry sound (the DN2: FLTR 2/4, ROUT). Click to switch" } else { "SER / PAR; read-only here: needs Wishes 2.0 on the DN2" };
    // one word, a click switches (the User, 2026-12-20: "this is also a toggle")
    let resp = flip_chip(ui, on.map(|_| text), editable, tip);
    if editable && resp.clicked() {
        w.set(track, par, if on == Some(true) { 0.0 } else { 1.0 });
    }
}

/// FILTER 2 is OFF (TYPE 0, known: from the DN2 or the record).
fn f2_off(p: &Page, w: &WeditUi, track: u8) -> bool {
    let known = w.editable(track) || knob_of(p, "TYPE").is_some_and(|k| k.value.is_some());
    known && live_of(p, w, track, "TYPE") < 0.5
}

/// FILTER 2's TYPE chip: the filter columns (OFF on top of DN2's).
fn f2_type_chip(ui: &mut egui::Ui, w: &mut WeditUi, track: u8, c: &crate::wedit_ui::ChoiceSpec) {
    let editable = w.editable(track);
    let cur = if editable { w.value(track, c.item).map(|v| v as u8) } else { c.fallback.map(|v| v as u8) };
    let tip = if editable { "FILTER 2's type: click to pick" } else { "FILTER 2's type; read-only here: needs Wishes 2.0 on the DN2" };
    if let Some(v) = crate::machine_ui::grouped_chip(ui, &filter_groups(true, false), cur, editable, tip, Some(StarList::Filter2)) {
        w.set(track, c.item, f32::from(v));
    }
}

/// The filter list in the machine list's layout: DN2's six, then Wishes' ANALOG five (not on stock); FILTER 2 has
/// OFF on top (its TYPE: 1..6 = FILTER 1's 0..5, 7..11 = 7..11).
fn filter_groups(f2: bool, stock: bool) -> Vec<(&'static str, Vec<(u8, &'static str)>)> {
    let names = obclient::header::FILTERS;
    let dn2: Vec<(u8, &str)> = (0..6u8).map(|v| (if f2 { v + 1 } else { v }, names[v as usize])).collect();
    let dn2 = if f2 { [vec![(0, "OFF")], dn2].concat() } else { dn2 };
    let mut g = vec![("DN2", dn2)];
    if !stock {
        g.push(("WISHES", (7..12u8).map(|v| (v, names[v as usize])).collect()));
    }
    g
}

/// FILTER 2's cells under FILTER 1's names: RES and G as FILTER 1's machine of the same TYPE names its second and third
/// knobs (TYPE 1..6), an ANALOG type's G is its MODE.
fn filter2_labels(ty: usize) -> Vec<(&'static str, &'static str)> {
    let knobs = match ty {
        1..=6 => filter1_knobs(ty as u8 - 1),
        7..=11 => filter1_knobs(ty as u8),
        _ => &[(0, "Freq"), (0, "Res"), (0, "Mode")],
    };
    let mut v = vec![("FREQ", "Freq"), ("RES", knobs[1].1), ("ENV", "Env depth"), ("KEY.T", "Key track"), ("BASE", "Base"), ("WDTH", "Width"), ("BW.RT", "Band at")];
    v.push(("G", knobs.get(2).map_or("G", |k| k.1)));
    v.extend([("DEL", "Delay"), ("ATK", "Attack"), ("DEC", "Decay"), ("SUS", "Sustain"), ("REL", "Release"), ("MIX", "Mix"), ("DRIV", "Drive"), ("PAR", "Parallel")]);
    v
}

/// ENV2 beside AMP with the same look: its envelope and the knobs. While it is OFF, LFO 4 runs in its place and has
/// its tab in MODULATION; the panel keeps only its ON / OFF.
fn env2_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect, strip: f32) {
    let off = lfo4_on(cx, w);
    let track = cx.track;
    if off {
        panel_compact(ui, rect, "ENV2", Source::Env2.color(), |ui| {
            let (pt, r) = well(ui, Vec2::new(ui.available_width(), strip));
            pt.text(r.center(), Align2::CENTER_CENTER, "OFF: LFO 4 runs in its place (MODULATION, LFO4)", FontId::proportional(11.0), theme::DIM);
        });
        title_bar(ui, rect, "ENV2", |ui| env2_onoff(ui, w, track, true));
        return;
    }
    let p = wpages::env2_page(cx.m, track);
    let live = |short: &str| live_of(&p, w, track, short);
    let adsr = live("MODE") >= 0.5;
    let (hold, sus, rel) = if adsr { (0.0, live("SUS"), live("REL")) } else { (live("HOLD"), 0.0, 0.0) };
    let pts = adsr_points(0.0, live("ATK"), hold, live("DEC"), sus, rel);
    panel_compact(ui, rect, "ENV2", Source::Env2.color(), |ui| {
        let (pt, r) = well(ui, Vec2::new(ui.available_width(), strip));
        polyline(&pt, r, &pts, Source::Env2.color(), true);
        sg::env2(ui, cx, w, &p, adsr, r, Source::Env2.color());
        for row in ENV2_ROWS {
            wish_row(ui, cx, w, &p, &without(row, HEAD_SHORTS), None);
        }
    });
    let mode = knob_of(&p, "MODE").and_then(|k| wish_choice(&p.name, k));
    title_bar(ui, rect, "ENV2", |ui| {
        env2_onoff(ui, w, track, false);
        if let Some(c) = &mode {
            w.head_choice(ui, track, c);
        }
        // RSET as RST, beside the mode, as AMP's and the filters' (the User, 2026-12-20: "reset for both env should be
        // in the title bar"); its third value (2) is ENV2 OFF, the ON / OFF chip's
        let item = WeditItem::EnvLfo(EnvItem::Rset);
        let on = w.value(track, item).map(|v| v == 1);
        let tip = if w.editable(track) { "Envelope reset: each note restarts ENV2 (click to switch)" } else { "Envelope reset; read-only here: needs Wishes 2.0 on the DN2" };
        if rst_chip(ui, on, w.editable(track), tip) {
            w.set(track, item, if on == Some(true) { 0.0 } else { 1.0 });
        }
    });
    port_at(ui, cx, rect, Source::Env2);
}

/// LFO 4 (ENV2 OFF) as the other LFOs' tab: its shape, then DEST DEP SPH FADE SPD MULT MODE.
fn lfo4_tab(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi) {
    let track = cx.track;
    let p = wpages::lfo4_page(cx.m, track);
    let wave = live_of(&p, w, track, "WAVE").max(0.0) as usize;
    let editable = w.editable(track);
    let ax = |short: &str| {
        let k = knob_of(&p, short);
        Ax { min: k.map_or(0.0, |k| k.min), max: k.map_or(127.0, |k| k.max), val: live_of(&p, w, track, short) }
    };
    let pic = LfoPic { wave, speed: ax("SPD"), depth: ax("DEP"), phase: ax("SPH"), editable, ro_tip: "(read-only here: edit on the DN2)", color: Source::Env2.color() };
    let size = lfo_pic_size(ui);
    ui.horizontal(|ui| {
        let (picked, edit, resp) = shape_picker(ui, &pic, size);
        if !editable {
            return;
        }
        w.watch(&resp);
        if let Some(n) = picked {
            w.set(track, WeditItem::EnvLfo(EnvItem::Sus), n as f32);
        }
        for (v, item) in [(edit.speed, EnvItem::Atk), (edit.depth, EnvItem::HKnob), (edit.phase, EnvItem::Rel)] {
            if let Some(v) = v {
                w.set(track, WeditItem::EnvLfo(item), v);
            }
        }
    });
    // LFO1's lists name LFO 4's MULT and MODE values too (the same tables on the DN2)
    let labels = |cx: &Cx, id: u16, n: usize| cx.info(id).map(|i| i.labels()).filter(|l| l.len() == n);
    // LFO 4's page is drawn with LFO1's own records on the DN2 (env2_page.c L4_PLACE): the same texts, 0..127 each
    let texts = |cx: &Cx, id: u16| cx.info(id).filter(|i| (126.5..128.5).contains(&(i.max - i.min))).map(|i| (0..=127).map(|v| i.text(i.min + v as f32)).collect::<Vec<_>>());
    let cells: [(&str, &str, f32, Option<Vec<String>>); 6] = [
        // stored 0..127 with 64 = none: shown signed, as LFO1-3's Depth
        ("DEP", "Depth", 1.0, Some((0..=127).map(|v: i32| if v == 64 { "0".to_string() } else { format!("{:+}", v - 64) }).collect())),
        ("SPH", "Phase", 1.0, texts(cx, 0x55)),
        ("FADE", "Fade", 1.0, texts(cx, 0x51)),
        ("SPD", "Speed", 1.0, texts(cx, 0x4f)),
        ("MULT", "Mult", 1.0, labels(cx, 0x50, 24)),
        ("MODE", "Mode", 1.0, labels(cx, 0x56, 5)),
    ];
    ui.horizontal(|ui| {
        lfo4_dest(ui, cx);
        for (short, label, cols, names) in cells {
            if let Some(k) = knob_of(&p, short) {
                wish_cell_as(ui, cx, w, &p.name, k, Look { cols, label, names });
            }
        }
    });
}

/// LFO 4's Destination: its first route. A pick replaces it (REMOVE the old, ADD the new with the old's depth) through
/// MATRIX EDIT; "None" removes it.
fn lfo4_dest(ui: &mut egui::Ui, cx: &mut Cx) {
    let Some((cur, offers, writable)) = cx.with_mcx(|m| {
        let cur = m.matrix.from_source(Source::Env2).first().map(|r| (r.dest, r.depth));
        let offers: Vec<(u8, String)> = (1..=255u8).filter(|c| Some(*c) == cur.map(|x| x.0) || m.matrix.check_add(Source::Env2, *c).is_ok()).map(|c| (c, (m.name)(c))).collect();
        let name = cur.map_or("None".to_string(), |x| (m.name)(x.0));
        ((cur, name), offers, m.writable)
    }) else {
        return;
    };
    let ((cur, name), track) = (cur, cx.track);
    let tip = if writable { "LFO 4's destination (its first route): pick one" } else { matrix_ui::READ_ONLY_WHY };
    let resp = choice_cell(ui, "Destination", Some(&name), writable, tip, Cell::compact(2.0));
    let mut picked: Option<Option<u8>> = None;
    egui::Popup::menu(&resp).close_behavior(egui::PopupCloseBehavior::CloseOnClickOutside).show(|ui| {
        egui::ScrollArea::vertical().max_height(320.0).show(ui, |ui| {
            if ui.selectable_label(cur.is_none(), "None").clicked() {
                picked = Some(None);
                ui.close();
            }
            for (c, n) in &offers {
                if ui.selectable_label(cur.map(|x| x.0) == Some(*c), n).clicked() {
                    picked = Some(Some(*c));
                    ui.close();
                }
            }
        });
    });
    let Some(new) = picked.filter(|n| *n != cur.map(|x| x.0)) else { return };
    if let Some((old, _)) = cur {
        cx.matrix_edits.push(MatrixEdit::Remove { track, source: Source::Env2, dest: old });
    }
    if let Some(d) = new {
        let depth = cur.map_or(crate::matrix::NEW_DEPTH, |x| x.1);
        cx.matrix_edits.push(MatrixEdit::Add { track, source: Source::Env2, dest: d, depth });
    }
}

// --------------------------------------------------------------------------------------------------- modulation

/// The modulator whose output port a tab shows.
fn tab_source(tab: &str) -> Option<Source> {
    match tab {
        "LFO1" => Some(Source::Lfo1),
        "LFO2" => Some(Source::Lfo2),
        "LFO3" => Some(Source::Lfo3),
        "LFO4" => Some(Source::Env2),
        _ => None,
    }
}

fn modulation_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect, tab: &mut String) {
    let tabs = mod_tabs(lfo4_on(cx, w));
    if !tabs.contains(&tab.as_str()) {
        *tab = tabs[0].to_string();
    }
    panel_compact(ui, rect, "MODULATION", theme::MODC, |ui| match tabs.iter().position(|n| *n == tab.as_str()) {
        Some(n) if n < 3 => lfo_tab(ui, cx, n as u16),
        _ if tab.as_str() == "LFO4" => lfo4_tab(ui, cx, w),
        _ => routes_tab(ui, cx),
    });
    // the title bar (the User, 2026-12-20): the LFOs as 1 2 3 4 on the left; ROUTES, then the shown LFO's OUT, on
    // the right
    // each LFO in its source's colour, as its OUT jack and its arcs (the User, 2026-12-20: "color the 1/2/3/4")
    let tab_button = |ui: &mut egui::Ui, tab: &mut String, name: &str, text: &str| {
        let col = tab_source(name).map_or(theme::TEXT, Source::color);
        let on = name == tab.as_str();
        let galley = ui.painter().layout_no_wrap(text.to_string(), egui::FontId::proportional(12.5), if on { theme::BG } else { col });
        let (r, resp) = ui.allocate_exact_size(galley.size() + Vec2::new(14.0, 6.0), egui::Sense::click());
        let resp = resp.on_hover_text(name).on_hover_cursor(egui::CursorIcon::PointingHand);
        if on {
            ui.painter().rect_filled(r, 5.0, col);
        } else {
            ui.painter().rect_stroke(r, 5.0, egui::Stroke::new(1.0, col.gamma_multiply(if resp.hovered() { 1.0 } else { 0.45 })), egui::StrokeKind::Inside);
        }
        ui.painter().galley(r.center() - galley.size() / 2.0, galley, col);
        resp.widget_info(|| egui::WidgetInfo::selected(egui::Role::Button, true, on, name));
        if resp.clicked() {
            *tab = name.to_string();
        }
    };
    title_bar(ui, rect, "MODULATION", |ui| {
        ui.label(RichText::new("LFO").size(11.0).color(theme::DIM));
        for name in tabs.iter().filter(|n| n.starts_with("LFO")) {
            tab_button(ui, tab, name, &name[3..]);
        }
        // ROUTES right after the LFO buttons (the User, 2026-12-20); the routes table is Wishes' (MATRIX EDIT)
        if !w.stock() {
            tab_button(ui, tab, "ROUTES", "ROUTES");
        }
    });
    title_bar_right(ui, rect, "MODULATION", |ui| {
        if let Some(source) = tab_source(tab) {
            let edit = if cx.m.stock_fw { None } else { cx.with_mcx(|mcx| matrix_ui::source_port(ui, mcx, source)).flatten() };
            cx.matrix_edits.extend(edit);
        }
    });
}

/// The LFO picture: the panel's whole width, and the height the row of cells below leaves (the User, 2026-12-20:
/// "graph and button must use space better").
fn lfo_pic_size(ui: &egui::Ui) -> Vec2 {
    // the panel keeps its height: the strip takes the room the tabs row had before they went to the title bar
    Vec2::new(ui.available_width(), LFO_STRIP_H + TABS_H + ROW_GAP)
}

/// LFO `n` (0..2): the shape and the wave strip, then DEST DEP SPH FADE SPD MULT MODE as cells.
fn lfo_tab(ui: &mut egui::Ui, cx: &mut Cx, n: u16) {
    let b = 10 * n;
    let wave = cx.val(0x53 + b).max(0.0) as usize;
    let ax = |id: u16| cx.info(id).map_or(Ax { min: 0.0, max: 127.0, val: 0.0 }, |i| Ax { min: i.min, max: i.max, val: i.value.unwrap_or(i.default) });
    let pic = LfoPic { wave, speed: ax(0x4f + b), depth: ax(0x57 + b), phase: ax(0x55 + b), editable: true, ro_tip: "", color: [Source::Lfo1, Source::Lfo2, Source::Lfo3][n as usize].color() };
    let size = lfo_pic_size(ui);
    ui.horizontal(|ui| {
        let (picked, edit, _) = shape_picker(ui, &pic, size);
        if let Some(w) = picked {
            cx.set(0x53 + b, w as f32);
        }
        for (v, id) in [(edit.speed, 0x4f), (edit.depth, 0x57), (edit.phase, 0x55)] {
            if let Some(v) = v {
                cx.set(id + b, v);
            }
        }
    });
    let modes = cx.info(0x56 + b).map(|i| i.labels()).unwrap_or_default();
    let modes: Vec<&str> = modes.iter().map(String::as_str).collect();
    ui.horizontal(|ui| {
        field_c(ui, cx, 0x52 + b, "Destination", 2.0, None);
        for (id, l) in [(0x57, "Depth"), (0x55, "Phase"), (0x51, "Fade"), (0x4f, "Speed"), (0x50, "Mult")] {
            field_c(ui, cx, id + b, l, 1.0, None);
        }
        field_c(ui, cx, 0x56 + b, "Mode", 1.0, Some(&modes));
    });
}

/// The LFO's shape as one picture; a click (left or right) opens the shapes to pick from (the User, 2026-12-20: "this
/// can be just one waveform and right click or click to change with a popup"), a drag edits Speed, Depth and Phase
/// (`shape_edit`). Returns the shape picked, the values the drag asks for and the picture's response.
fn shape_picker(ui: &mut egui::Ui, pic: &LfoPic, size: Vec2) -> (Option<usize>, LfoEdit, egui::Response) {
    let wave = pic.wave;
    let (resp, edit) = shape_edit::lfo_picture(ui, size, pic);
    if resp.secondary_clicked() && pic.editable {
        egui::Popup::toggle_id(ui.ctx(), egui::Popup::default_response_id(&resp));
    }
    let mut picked = None;
    egui::Popup::menu(&resp).show(|ui| {
        ui.horizontal(|ui| {
            ui.spacing_mut().item_spacing.x = 4.0;
            for (w, name) in format::tables::WAVES.iter().enumerate() {
                let (r, c) = ui.allocate_exact_size(Vec2::new(40.0, 34.0), egui::Sense::click());
                let well_r = Rect::from_min_size(r.min, Vec2::new(40.0, 22.0));
                let p = ui.painter_at(r);
                let on = w == wave;
                p.rect_filled(well_r, 4.0, if c.hovered() { theme::PANEL } else { theme::WELL });
                polyline(&p, well_r, &lfo_shape(w, 16), if on { pic.color } else { theme::DIM }, false);
                p.text(r.center_bottom() - Vec2::new(0.0, 5.0), Align2::CENTER_CENTER, *name, FontId::proportional(9.5), if on { theme::TEXT } else { theme::DIM });
                if c.clicked() {
                    picked = Some(w);
                    ui.close();
                }
            }
        });
    });
    (picked, edit, resp)
}

/// ROUTES: dn2-wishes' routes read over MIDI (a table; it scrolls inside the panel when it is long).
fn routes_tab(ui: &mut egui::Ui, cx: &mut Cx) {
    egui::ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
        let edits = cx.with_mcx(|mcx| matrix_ui::routes_table(ui, mcx)).unwrap_or_default();
        cx.matrix_edits.extend(edits);
    });
}

// ------------------------------------------------------------------------------------------------------- FX area

/// FX 1/3's amount knob (stock's record 301 / 304 / 302): command 90's area 3 while the track is read, else the
/// Overbridge cell it always was.
fn fx_amount(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, id: u16, slot: FxSlot, label: &str) {
    let Some(mut info) = cx.info(id).filter(|_| w.editable(cx.track)) else { return field_c(ui, cx, id, label, 1.0, None) };
    let item = WeditItem::FxAmount(slot);
    let spec = KnobSpec { label: label.to_string(), name: info.name.clone(), item, cell: Cell::compact(1.0), min: info.min, max: info.max, default: info.default, names: None, fallback: info.value, enabled: true, ro_tip: String::new() };
    let (live, writable) = w.knob_info(cx.track, &spec);
    info.value = live.value;
    info.live = live.live;
    let dest = cx.dest_of(id);
    let tip = WeditUi::edit_tip(&info);
    let (new, resp) = hooked_cell(ui, cx, &Info { short: label.to_string(), ..info }, writable, &tip, Cell::compact(1.0), dest);
    if writable {
        w.finish(cx.track, item, new, &resp);
    }
}

fn fx_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect) {
    let swaps = w.swaps(cx.track).or_else(|| inserts::fx_swaps(cx.m, cx.track));
    // FX 1/3's knobs A (bit redux), B (overdrive) and C (SRR) can run another effect: the label then names it
    let label = |pick: Option<u8>, own: &'static str| match pick {
        Some(p) if p > 0 => inserts::type_name(p),
        _ => own.to_string(),
    };
    let pick = |i: usize| swaps.map(|s| s[i]);
    let (track, ro_tip) = (cx.track, "FX 1/3 swap: the effect this knob runs (stock = its own). Read-only here: set on the DN2");
    panel_compact(ui, rect, "FX", theme::MODC, |ui| {
        ui.horizontal(|ui| {
            fx_amount(ui, cx, w, 0x127, FxSlot::A, &label(pick(0), "Bit redux"));
            fx_amount(ui, cx, w, 0x128, FxSlot::C, &label(pick(2), "SRR"));
            fx_amount(ui, cx, w, 0x12a, FxSlot::B, &label(pick(1), "Overdrive"));
            for (id, l) in [(0x47, "Dly send"), (0x48, "Rev send"), (0x46, "Chr send")] {
                field_c(ui, cx, id, l, 1.0, None);
            }
        });
        ui.horizontal(|ui| {
            // the swaps are Wishes' (stock runs each knob's own effect)
            for &(l, slot, i, stock) in fx_swaps(w.stock()) {
                let spec = ChoiceSpec { label: l.into(), item: WeditItem::FxSwap(slot), cell: Cell::compact(1.0), options: wedit_ui::swap_options(stock), short: None, fallback: pick(i).map(u16::from), ro_tip: ro_tip.into(), effects: true };
                w.choice(ui, track, &spec);
            }
            // the routes as Pre / Post toggles, named after the effect their slot runs (the User, 2026-12-20: "these
            // should be toggles. and use the name of the fx selected")
            fx_route(ui, cx, 0x129, &format!("{} route", label(pick(2), "SRR")));
            fx_route(ui, cx, 0x12b, &format!("{} route", label(pick(1), "Overdrive")));
        });
        let full: Vec<String> = [0, 2, 1].into_iter().filter_map(pick).filter(|p| w.full.contains(p)).map(inserts::type_name).collect();
        if !full.is_empty() {
            ui.label(RichText::new(format!("{}: {}", full.join(", "), inserts::NO_ROOM)).size(12.0).color(theme::WARN));
        }
    });
}

/// FX 1/3's swap selectors (label, slot, index in the swaps, the knob's own effect). Wishes' only: stock 1.12 runs each
/// knob's own effect, so a stock DN2 gets none. The routes beside them (SR.RT, OD.RT) are stock's parameters and stay.
fn fx_swaps(stock: bool) -> &'static [(&'static str, FxSlot, usize, &'static str)] {
    if stock { &[] } else { &[("BR swap", FxSlot::A, 0, "BR"), ("SRR swap", FxSlot::C, 2, "SRR"), ("OD swap", FxSlot::B, 1, "OVER")] }
}

/// An FX route (Pre / Post) as a labelled two-way toggle.
fn fx_route(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str) {
    ui.vertical(|ui| {
        ui.spacing_mut().item_spacing.y = 2.0;
        ui.label(RichText::new(label).size(11.0).color(theme::DIM));
        choice_named(ui, cx, id, &["Pre", "Post"]);
    });
}

/// The INSERT slot: TYPE, MIX and the knobs of the effect it runs, named and in the order of its page on the DN2;
/// editable (command 90) while the track is read, else "—" and the one-line note.
fn insert_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect) {
    let track = cx.track;
    let st: Option<InsertState> = w.insert(track);
    let effect = st.and_then(|s| inserts::effect(s.ty));
    let tip = "INSERT of this track (per project on the DN2). Read-only here: needs Wishes 2.0 on the DN2";
    let ty = ChoiceSpec { label: "TYPE".into(), item: WeditItem::Insert(InsertField::Type), cell: Cell::compact(1.0), options: wedit_ui::insert_options(), short: None, fallback: None, ro_tip: tip.into(), effects: true };
    panel_compact(ui, rect, "INSERT", theme::MODC, |ui| {
        let places = effect.map(|e| e.places.as_slice()).unwrap_or_default();
        let (top, rest) = places.split_at(places.len().min(INSERT_COLS - 1));
        let name = effect.map(|e| e.name.as_str()).unwrap_or_default();
        ui.horizontal(|ui| {
            if !places.is_empty() {
                let mix = KnobSpec { label: "MIX".into(), name: format!("{name}: MIX"), item: WeditItem::Insert(InsertField::Mix), cell: Cell::compact(1.0), min: 0.0, max: 127.0, default: 0.0, names: None, fallback: None, enabled: true, ro_tip: tip.into() };
                w.knob(ui, track, &mix);
            }
            top.iter().for_each(|p| insert_place(ui, track, w, name, p, tip));
        });
        ui.horizontal(|ui| rest.iter().for_each(|p| insert_place(ui, track, w, name, p, tip)));
    });
    // its TYPE in the title bar, like FILTER 2's (the User, 2026-12-20)
    // its state as an icon beside it, the sentence on hover (the User, 2026-12-20: "the message could be an icon in
    // the title bar, saving space")
    title_bar(ui, rect, "INSERT", |ui| {
        w.head_choice(ui, track, &ty);
        insert_state_icon(ui, st.as_ref());
    });
}

/// The INSERT panel's cells a row.
const INSERT_COLS: usize = 5;

/// One of the effect's places: a switch or a knob whose value reads as on the DN2.
fn insert_place(ui: &mut egui::Ui, track: u8, w: &mut WeditUi, effect: &str, p: &inserts::Place, tip: &str) {
    let item = WeditItem::Insert(p.field);
    if p.switch {
        let words = [p.texts[0].as_str(), p.texts[127].as_str()];
        return w.toggle_named(ui, track, item, &p.label, words, tip);
    }
    let (min, max) = if p.field == InsertField::PGain { (32.0, 95.0) } else { (0.0, 127.0) };
    let spec = KnobSpec { label: p.label.clone(), name: format!("{effect}: {}", p.label), item, cell: Cell::compact(1.0), min, max, default: p.default.into(), names: Some(p.texts.clone()), fallback: None, enabled: true, ro_tip: tip.into() };
    w.knob(ui, track, &spec);
}

/// The line over the cells: the effect with its icon, and what it does now.
fn insert_state_icon(ui: &mut egui::Ui, st: Option<&InsertState>) {
    let (text, color, ok) = match st {
        Some(s) if s.ty == 0 => ("OFF: pick a TYPE".to_string(), theme::DIM, true),
        Some(s) => (format!("{}: {}", inserts::type_name(s.ty), s.state_text()), if s.state == 2 { theme::MODC } else { theme::WARN }, s.state == 2),
        None => (inserts::NOT_READABLE.to_string(), theme::DIM, false),
    };
    let (r, resp) = ui.allocate_exact_size(Vec2::splat(16.0), egui::Sense::hover());
    let p = ui.painter_at(r);
    if ok {
        p.circle_filled(r.center(), 4.0, color);
    } else {
        // a warning triangle with its "!"
        let c = r.center();
        p.add(egui::Shape::convex_polygon(vec![c + Vec2::new(0.0, -7.0), c + Vec2::new(7.0, 6.0), c + Vec2::new(-7.0, 6.0)], color, egui::Stroke::NONE));
        p.line_segment([c + Vec2::new(0.0, -3.0), c + Vec2::new(0.0, 2.0)], egui::Stroke::new(1.5, theme::PANEL));
        p.circle_filled(c + Vec2::new(0.0, 4.0), 0.9, theme::PANEL);
    }
    resp.on_hover_text(text);
}

#[cfg(test)]
mod tests {
    use super::*;
    use obclient::wishes::{ENV2, FILTER2, LFO4};

    fn model() -> Model {
        Model::new(obclient::Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap())
    }

    fn specs() -> Vec<(f32, f32)> {
        ORDER.iter().map(|p| spec(*p)).collect()
    }

    #[test]
    fn the_panels_keep_one_order_and_each_row_fills_the_width() {
        for w in [944.0, 1264.0, 1584.0, 1712.0, 2400.0] {
            let rows = crate::pack::rows(&specs(), w, GAP);
            let flat: Vec<usize> = rows.iter().flatten().copied().collect();
            assert_eq!(flat, (0..ORDER.len()).collect::<Vec<_>>(), "{w}: the same order at every width");
            let (spots, _) = pack(&specs(), w, GAP);
            for row in &rows {
                let last = spots[*row.last().unwrap()];
                assert!((last.x + last.w - w).abs() < 0.01, "{w}: a row ends at the right edge");
                assert!(row.iter().all(|&i| spots[i].h == spots[row[0]].h), "{w}: a row's panels are equally tall");
            }
        }
        assert_eq!(crate::pack::rows(&specs(), 100.0, GAP).len(), ORDER.len(), "a very narrow area: one panel a row");
    }

    #[test]
    fn on_stock_the_wishes_panels_go_and_the_rest_packs_with_no_hole() {
        let stock = panels(true);
        assert_eq!(stock, [Panel::Base, Panel::Filter, Panel::Amp, Panel::Fx, Panel::Modulation]);
        assert_eq!(panels(false), ORDER);
        let few: Vec<(f32, f32)> = stock.iter().map(|p| spec(*p)).collect();
        for w in [944.0, 1264.0, 1584.0, 2400.0] {
            let (spots, total) = pack(&few, w, GAP);
            for row in crate::pack::rows(&few, w, GAP) {
                let last = spots[*row.last().unwrap()];
                assert!((last.x + last.w - w).abs() < 0.01, "{w}: a row ends at the right edge");
            }
            assert!(total <= pack(&specs(), w, GAP).1, "{w}: never taller than with Wishes' panels");
        }
    }

    #[test]
    fn the_lower_part_is_much_shorter_than_the_old_three_rows() {
        // before: three rows of 274 px with the 8 px gaps (and two more wrapped lines at 960 px)
        let old_960 = 274.0 * 3.0 + 8.0 * 2.0 + 274.0 + 8.0;
        for w in [944.0, 1264.0, 1584.0] {
            let h = pack(&specs(), w, GAP).1;
            // the narrowest window: one order at every width (the User, 2026-12-20) costs it a fourth row (734 px)
            let share = if w < 1000.0 { 0.7 } else { 0.65 };
            assert!(h < share * old_960, "{w}: {h} vs {old_960}");
        }
    }

    #[test]
    fn the_cell_rows_hold_every_filter2_env2_and_lfo4_knob_once() {
        let each = |rows: &[&[&str]], set: &[obclient::wishes::WishParam]| {
            let mut shown: Vec<&str> = rows.iter().flat_map(|r| r.iter().copied()).collect();
            shown.sort();
            let mut want: Vec<&str> = set.iter().map(|p| p.short).collect();
            want.sort();
            assert_eq!(shown, want);
        };
        each(&[FILTER2_ROWS[0], FILTER2_ROWS[1], &BAND2_CELLS, &F2_HEAD_CELLS], FILTER2);
        each(&[ENV2_ROWS[0], ENV2_ROWS[1], &ENV2_HIDDEN], ENV2);
        each(&LFO4_ROWS, LFO4);
        // and the pages the cells are looked up in carry all of them
        let m = model();
        for (p, set) in [(wpages::filter2_page(&m, 3), FILTER2), (wpages::env2_page(&m, 3), ENV2), (wpages::lfo4_page(&m, 3), LFO4)] {
            for w in set {
                assert!(knob_of(&p, w.short).is_some(), "{} {}", p.name, w.short);
            }
        }
    }

    #[test]
    fn each_filter_machine_shows_its_own_knobs_from_the_catalog() {
        let c = obclient::Catalog::embedded();
        for m in 0..6u8 {
            let k = filter1_knobs(m);
            assert_eq!(k[0].1, "Freq", "machine {m}");
            for (id, _) in k {
                assert!(c.common(*id).is_some(), "machine {m}: {id:#x} is a stock parameter");
            }
        }
        assert_eq!(filter1_knobs(2)[2], (0x2e, "Q"));
        assert_eq!(filter1_knobs(5)[1], (0x15d, "Feedback"));
    }

    #[test]
    fn the_mod_tabs_are_the_lfos_and_the_routes() {
        assert_eq!(mod_tabs(false), MOD_TABS);
        assert_eq!(mod_tabs(true), MOD_TABS_LFO4);
        assert!(!MOD_TABS.contains(&"ENV2") && !MOD_TABS.contains(&"FILTER 2") && !MOD_TABS.contains(&"LFO4"));
    }

    #[test]
    fn on_stock_firmware_only_stocks_parts_show() {
        let mut m = model();
        let shows = |m: &Model, mut w: WeditUi, label: &str| {
            let (mut tab, mut pick) = ("LFO1".to_string(), None);
            let h = egui_kittest::Harness::builder().with_size(Vec2::new(1280.0, 1600.0)).build_ui(|ui| {
                track_screen(ui, m, 3, &mut tab, &mut pick, &mut None, &mut Vec::new(), &mut w);
            });
            let found = egui_kittest::kittest::Queryable::query_all_by_label_contains(&h, label).next().is_some();
            drop(h);
            found
        };
        // what the tree can find: ROUTES (button), ENV2 (its chip), ENV1 OUT (the jack); the FX swaps: `fx_swaps`
        let wishes_only = ["ROUTES", "ENV2", "ENV1 OUT"];
        assert!(fx_swaps(true).is_empty() && fx_swaps(false).len() == 3);
        for l in wishes_only {
            assert!(shows(&m, WeditUi::wishes_dn2(), l), "{l} shows on Wishes");
        }
        m.stock_fw = true;
        for l in wishes_only {
            assert!(!shows(&m, WeditUi::stock_dn2(), l), "{l} is not on stock 1.12");
            // before the DN2 answered: stock's parts only, so nothing flashes on and off (the User, 2026-12-21)
            assert!(!shows(&m, WeditUi::new(), l), "{l} waits for Wishes' answer");
        }
        for l in ["FILTER", "Destination", "SRR route", "Overdrive route", "Pan"] {
            assert!(shows(&m, WeditUi::stock_dn2(), l), "{l} is stock's");
        }
    }

    #[test]
    fn the_track_screen_draws_with_and_without_a_record() {
        let m = model();
        let mut tab = "ENV2".to_string(); // an old tab name from before the panels: falls back to the first
        let mut pick = None;
        let mut h = egui_kittest::Harness::builder().with_size(Vec2::new(944.0, 1400.0)).build_ui(|ui| {
            track_screen(ui, &m, 3, &mut tab, &mut pick, &mut None, &mut Vec::new(), &mut WeditUi::wishes_dn2());
        });
        h.run();
        drop(h);
        assert_eq!(tab, "LFO1");
    }
}
