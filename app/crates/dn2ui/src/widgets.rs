// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The building blocks of the track screen: titled panels, value controls bound to an Overbridge id (`Cx`), and
//! the live graphics (envelope curves, filter response, waveforms, the FM algorithm diagram). Our own look; the
//! function (what is grouped, what is drawn) follows what each engine does.

use crate::format::{self, Rule};
use crate::knob::fit;
use crate::matrix::{self, TrackMatrix};
use crate::matrix_ui::{self, MatrixCx, MatrixEdit};
use crate::model::Model;
use crate::theme;
use egui::{self, Align2, Color32, FontId, Pos2, Rect, RichText, Sense, Shape, Stroke, Vec2};
use obclient::Param;
use std::collections::HashMap;

/// One control's facts and value (native units: the wire u16 / 256).
#[derive(Debug, Clone)]
pub struct Info {
    pub short: String,
    pub name: String,
    pub min: f32,
    pub max: f32,
    pub default: f32,
    pub value: Option<f32>,
    pub live: bool,
    /// How the value reads (the DN2's display rule).
    pub rule: Rule,
    /// Composed names per value (LFO destinations), instead of the rule.
    pub names: Option<Vec<String>>,
}

impl Info {
    /// A plain-number control (an engine whose display rules are not known).
    pub fn plain(short: String, name: String, min: f32, max: f32, default: f32, value: Option<f32>, live: bool) -> Info {
        Info { short, name, min, max, default, value, live, rule: Rule::Int, names: None }
    }

    /// The text of a native value (wire u16 / 256).
    pub fn text(&self, v: f32) -> String {
        let raw = (v.clamp(0.0, 255.99) * 256.0).round() as u16;
        match &self.names {
            Some(n) => n.get((raw >> 8) as usize).cloned().unwrap_or_else(|| (raw >> 8).to_string()),
            None => self.rule.text(raw),
        }
    }

    /// The value typed text stands for (native units), if any.
    pub fn parse(&self, s: &str) -> Option<f32> {
        let (lo, hi) = (self.min.max(0.0) as u8, self.max.clamp(0.0, 255.0) as u8);
        format::parse(self.rule, s, lo, hi, self.names.as_deref()).map(|raw| raw as f32 / 256.0)
    }

    /// The choices of a choice control: one text per value from min to max.
    pub fn labels(&self) -> Vec<String> {
        (self.min.max(0.0) as u16..=self.max.clamp(0.0, 255.0) as u16).map(|v| self.text(v as f32)).collect()
    }
}

/// The track's values by id, and the edits the controls make this frame.
pub struct Cx<'a> {
    pub m: &'a Model,
    pub track: u8,
    machine: HashMap<u16, (Param, Option<(u16, bool)>)>,
    /// A stock (Elektron) machine: its parameters read with the DN2's display rules.
    stock: bool,
    /// The machine's type id and its selector's choice (the display rules of the machines that are not stock).
    kind: (u8, Option<usize>),
    pub edits: Vec<(u16, u16)>,
    /// The track's modulation matrix (set on the track screen only: other screens' fields have no routes).
    mx: Option<MxData>,
    /// Route edits asked for this frame (none while the matrix is read only).
    pub matrix_edits: Vec<MatrixEdit>,
    /// FILTER 1's machine picked this frame (it goes out in a sound header, not as a value).
    pub filter_pick: Option<u8>,
    /// Edits asked for by drawing code that only holds `&Cx` (the engines' graph handles): `flush_late` moves them to `edits`.
    late: std::cell::RefCell<Vec<(u16, u16)>>,
}

/// What names a destination on this track: the matrix and the machine's parameters.
struct MxData {
    matrix: TrackMatrix,
    writable: bool,
    machine: String,
    params: Vec<Param>,
}

/// LFO DEP ids: the kit cell is the stored form, not the knob, so only a live value shows.
const LFO_DEP: [u16; 3] = [0x57, 0x61, 0x6b];

impl<'a> Cx<'a> {
    pub fn new(m: &'a Model, track: u8) -> Cx<'a> {
        let machine = m.track_view(track).rows.iter().map(|r| (r.param.id, (r.param.clone(), r.value.map(|v| (v, r.live))))).collect();
        let stock = m.machine_type(track).and_then(|t| m.catalog().machine(t)).is_some_and(|i| i.whose == "Elektron");
        let kind = (m.machine_type(track).unwrap_or(u8::MAX), m.selector_choice(track));
        Cx { m, track, machine, stock, kind, edits: Vec::new(), mx: None, matrix_edits: Vec::new(), filter_pick: None, late: Default::default() }
    }

    /// The same with the track's modulation matrix: its fields get route badges, a drop target and the menu.
    /// `writable`: route edits can be sent (Wishes 2.0's MATRIX EDIT answers for this track).
    pub fn with_matrix(mut self, matrix: TrackMatrix, writable: bool) -> Cx<'a> {
        let params = self.machine.values().map(|(p, _)| p.clone()).collect();
        self.mx = Some(MxData { matrix, writable, machine: self.m.machine_name(self.track), params });
        self
    }

    /// The track's matrix, if this screen has one.
    pub fn matrix(&self) -> Option<&TrackMatrix> {
        self.mx.as_ref().map(|x| &x.matrix)
    }

    /// Run `f` with the matrix's context, or `None` without a matrix.
    pub fn with_mcx<R>(&self, f: impl FnOnce(&MatrixCx) -> R) -> Option<R> {
        let x = self.mx.as_ref()?;
        let c = self.m.catalog();
        let name = |code: u8| matrix::dest_name(code, &x.machine, &x.params, c);
        Some(f(&MatrixCx { track: self.track, matrix: &x.matrix, name: &name, writable: x.writable }))
    }

    /// The destination code a route to control `id` uses (its firmware slot, when a route can reach it).
    pub fn dest_of(&self, id: u16) -> Option<u8> {
        let p = match self.machine.get(&id) {
            Some((p, _)) => p,
            None => self.m.catalog().common(id)?,
        };
        matrix::dest_of_param(p)
    }

    /// Is `id` one of this track's machine parameters (the current variant's list)?
    pub fn has_machine(&self, id: u16) -> bool {
        self.machine.contains_key(&id)
    }

    /// The machine parameters in table order.
    pub fn machine_ids(&self) -> Vec<u16> {
        let mut v: Vec<(i32, u16)> = self.machine.values().map(|(p, _)| (p.slot, p.id)).collect();
        v.sort();
        v.into_iter().map(|x| x.1).collect()
    }

    pub fn info(&self, id: u16) -> Option<Info> {
        let (p, v, own) = match self.machine.get(&id) {
            Some((p, v)) => (p.clone(), *v, true),
            None => {
                let p = self.m.catalog().common(id)?.clone();
                let cell = if LFO_DEP.contains(&id) { None } else { obclient::layout::common_cell(id) };
                let v = self.m.value_at(self.track, id, cell);
                (p, v, false)
            }
        };
        let rule = if own { format::machine_rule(&p, self.kind.0, self.stock, self.kind.1) } else { format::rule_for(&p, true) };
        let names = (rule == Rule::Dest).then(|| self.dest_names(p.max));
        Some(Info { short: p.short, name: p.name, min: p.min, max: p.max, default: p.default, value: v.map(|v| v.0 as f32 / 256.0), live: v.is_some_and(|v| v.1), rule, names })
    }

    /// The names of every LFO destination value on this track (machine name + long name, see `format::dest`).
    fn dest_names(&self, max: f32) -> Vec<String> {
        let params: Vec<Param> = self.machine.values().map(|(p, _)| p.clone()).collect();
        let machine = self.m.machine_name(self.track);
        (0..=max.clamp(0.0, 255.0) as u16).map(|v| format::dest_text(v << 8, &machine, &params, self.m.catalog())).collect()
    }

    /// The value of `id`, or its default while unknown.
    pub fn val(&self, id: u16) -> f32 {
        self.info(id).map(|i| i.value.unwrap_or(i.default)).unwrap_or(0.0)
    }

    pub fn set(&mut self, id: u16, native: f32) {
        self.edits.push((id, wire_of(native)));
    }

    /// [`Cx::set`] for code that holds `&Cx` only (a graph in an engine view); `flush_late` makes it a real edit.
    pub fn set_late(&self, id: u16, native: f32) {
        self.late.borrow_mut().push((id, wire_of(native)));
    }

    /// The edits `set_late` collected join `edits`.
    pub fn flush_late(&mut self) {
        let late = std::mem::take(&mut *self.late.borrow_mut());
        self.edits.extend(late);
    }
}

fn wire_of(native: f32) -> u16 {
    (native.clamp(0.0, 127.99) * 256.0).round() as u16
}

pub fn fmt_value(i: &Info, v: f32) -> String {
    i.text(v)
}

// ---------------------------------------------------------------------------------------------------------- panels

/// A titled box of an exact size; `add` fills its inside.
pub fn panel(ui: &mut egui::Ui, size: Vec2, title: &str, title_color: Color32, add: impl FnOnce(&mut egui::Ui)) {
    let (rect, _) = ui.allocate_exact_size(size, Sense::hover());
    panel_at(ui, rect, title, title_color, add);
}

/// The same at an explicit rectangle (rows of panels are laid out by rectangle, not by the cursor).
pub fn panel_at(ui: &mut egui::Ui, rect: Rect, title: &str, title_color: Color32, add: impl FnOnce(&mut egui::Ui)) {
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 6.0, theme::PANEL);
    p.rect_stroke(rect, 6.0, Stroke::new(1.0, theme::LINE), egui::StrokeKind::Inside);
    let top = if title.is_empty() { 6.0 } else { 26.0 };
    if !title.is_empty() {
        p.text(rect.center_top() + Vec2::new(0.0, 13.0), Align2::CENTER_CENTER, title, FontId::proportional(13.0), title_color);
    }
    let inner = Rect::from_min_max(rect.min + Vec2::new(8.0, top), rect.max - Vec2::new(8.0, 6.0));
    ui.scope_builder(egui::UiBuilder::new().max_rect(inner).layout(egui::Layout::top_down(egui::Align::Min)), |ui| {
        ui.spacing_mut().item_spacing = Vec2::new(6.0, 4.0);
        add(ui)
    });
    // the scope leaves the cursor below its content: put it back below the panel's own rect (already allocated)
    ui.advance_cursor_after_rect(rect);
}

/// A titled box for the dense track page: a 26 px title row, 6 px sides, tighter spacing inside.
pub fn panel_compact(ui: &mut egui::Ui, rect: Rect, title: &str, title_color: Color32, add: impl FnOnce(&mut egui::Ui)) {
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 6.0, theme::PANEL);
    p.rect_stroke(rect, 6.0, Stroke::new(1.0, theme::LINE), egui::StrokeKind::Inside);
    p.text(rect.center_top() + Vec2::new(0.0, PANEL_C_TOP / 2.0), Align2::CENTER_CENTER, title, FontId::proportional(12.5), title_color);
    let inner = Rect::from_min_max(rect.min + Vec2::new(PANEL_C_SIDE, PANEL_C_TOP), rect.max - Vec2::new(PANEL_C_SIDE, PANEL_C_BOTTOM));
    ui.scope_builder(egui::UiBuilder::new().max_rect(inner).layout(egui::Layout::top_down(egui::Align::Min)), |ui| {
        ui.spacing_mut().item_spacing = Vec2::new(CELL_GAP, ROW_GAP);
        add(ui)
    });
    ui.advance_cursor_after_rect(rect);
}

/// Controls in a compact panel's title bar, at its LEFT end, before the centred title (the User, 2026-12-20: "it would
/// make sense to have it on the left for all the items that have one, and on the right we have the modulation icon").
/// Drawn after the panel.
pub fn title_bar(ui: &mut egui::Ui, rect: Rect, title: &str, head: impl FnOnce(&mut egui::Ui)) {
    let title_w = ui.painter().layout_no_wrap(title.to_string(), FontId::proportional(12.5), theme::TEXT).size().x;
    let end = rect.center().x - title_w / 2.0 - 8.0;
    let bar = Rect::from_min_max(egui::pos2(rect.min.x + PANEL_C_SIDE, rect.min.y + 2.0), egui::pos2(end, rect.min.y + PANEL_C_TOP - 2.0));
    if bar.width() > 20.0 {
        ui.scope_builder(egui::UiBuilder::new().max_rect(bar).layout(egui::Layout::left_to_right(egui::Align::Center)), |ui| {
            ui.spacing_mut().item_spacing.x = 4.0;
            head(ui)
        });
    }
}

/// Controls in a compact panel's title bar, between the centred title and the panel's RIGHT end, laid out from the
/// right (the output jack first). Drawn after the panel.
pub fn title_bar_right(ui: &mut egui::Ui, rect: Rect, title: &str, head: impl FnOnce(&mut egui::Ui)) {
    let title_w = ui.painter().layout_no_wrap(title.to_string(), FontId::proportional(12.5), theme::TEXT).size().x;
    let start = rect.center().x + title_w / 2.0 + 8.0;
    let bar = Rect::from_min_max(egui::pos2(start, rect.min.y + 1.0), egui::pos2(rect.max.x - 4.0, rect.min.y + PANEL_C_TOP.max(26.0)));
    if bar.width() > 20.0 {
        ui.scope_builder(egui::UiBuilder::new().max_rect(bar).layout(egui::Layout::right_to_left(egui::Align::Center)), |ui| {
            ui.spacing_mut().item_spacing.x = 8.0;
            head(ui)
        });
    }
    ui.advance_cursor_after_rect(rect);
}

/// A small chip for a title bar: the value and a drawn triangle down (a list), or between two triangles left and
/// right (a value dragged sideways); "—" while unknown. Drawn shapes, not glyphs: the fonts have no arrows.
/// A two-way setting in a title bar: its current word, a click switches it (no list: the User, 2026-12-20, "all the
/// button that are toggle dont need a popup ... just click to change the label").
pub fn flip_chip(ui: &mut egui::Ui, text: Option<&str>, enabled: bool, tip: &str) -> egui::Response {
    let color = if enabled { theme::TEXT } else { theme::DIM };
    let galley = ui.painter().layout_no_wrap(text.unwrap_or("—").to_string(), FontId::proportional(11.0), color);
    let size = Vec2::new(galley.size().x + 16.0, galley.size().y + 4.0);
    let (rect, resp) = ui.allocate_exact_size(size, if enabled { Sense::click() } else { Sense::hover() });
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 4.0, theme::WELL);
    let edge = if enabled && resp.hovered() { theme::ACCENT } else { theme::DIM.gamma_multiply(0.5) };
    p.rect_stroke(rect, 4.0, Stroke::new(1.0, edge), egui::StrokeKind::Inside);
    p.galley(rect.min + Vec2::new(8.0, 2.0), galley, color);
    resp.on_hover_text(tip)
}

pub fn head_chip(ui: &mut egui::Ui, text: Option<&str>, list: bool, enabled: bool, tip: &str) -> egui::Response {
    let color = if enabled { theme::TEXT } else { theme::DIM };
    let galley = ui.painter().layout_no_wrap(text.unwrap_or("—").to_string(), FontId::proportional(11.0), color);
    let (lead, tail) = if list { (6.0, 16.0) } else { (14.0, 14.0) };
    let size = Vec2::new(galley.size().x + lead + tail, galley.size().y + 4.0);
    let sense = match (enabled, list) {
        (false, _) => Sense::hover(),
        (true, true) => Sense::click(),
        (true, false) => Sense::click_and_drag(),
    };
    let (rect, resp) = ui.allocate_exact_size(size, sense);
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 4.0, theme::WELL);
    if enabled && (resp.hovered() || resp.dragged()) {
        p.rect_stroke(rect, 4.0, Stroke::new(1.0, theme::ACCENT), egui::StrokeKind::Inside);
    }
    p.galley(rect.min + Vec2::new(lead, 2.0), galley, color);
    let tri = |pts: [egui::Pos2; 3]| p.add(egui::Shape::convex_polygon(pts.to_vec(), color, Stroke::NONE));
    let cy = rect.center().y;
    if list {
        let x = rect.max.x - 10.0;
        tri([egui::pos2(x - 3.5, cy - 2.0), egui::pos2(x + 3.5, cy - 2.0), egui::pos2(x, cy + 2.5)]);
    } else {
        let (l, r) = (rect.min.x + 7.0, rect.max.x - 7.0);
        tri([egui::pos2(l - 2.5, cy), egui::pos2(l + 2.0, cy - 3.5), egui::pos2(l + 2.0, cy + 3.5)]);
        tri([egui::pos2(r + 2.5, cy), egui::pos2(r - 2.0, cy - 3.5), egui::pos2(r - 2.0, cy + 3.5)]);
    }
    resp.on_hover_text(tip)
}

/// A track control in a title bar: a list (up to 16 values) opens on click, a wider range is dragged sideways.
pub fn head_field(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str) {
    let Some(info) = cx.info(id) else { return };
    let list = info.max - info.min < 16.0;
    let text = info.value.map(|v| info.text(v));
    if list && info.max - info.min < 1.5 {
        // two values: a click switches
        let resp = flip_chip(ui, text.as_deref(), true, &format!("{}\n{label}: click to switch", info.name));
        if resp.clicked() {
            let v = info.value.unwrap_or(info.min);
            cx.set(id, if v >= info.min + 0.5 { info.min } else { info.max });
        }
        return;
    }
    let tip = if list { format!("{label}: click to pick") } else { format!("{label}: drag sideways to change") };
    let resp = head_chip(ui, text.as_deref(), list, true, &format!("{}\n{tip}", info.name));
    if list {
        let min = info.min.max(0.0);
        let cur = info.value.map(|v| (v - min).max(0.0) as usize);
        let mut picked = None;
        egui::Popup::menu(&resp).show(|ui| {
            // the styled grid of the FX swaps' popup (the User, 2026-12-20: "use the styled popup we had")
            ui.spacing_mut().item_spacing = Vec2::splat(2.0);
            let labels = info.labels();
            for (r, row) in labels.chunks(3).enumerate() {
                ui.horizontal(|ui| {
                    for (k, l) in row.iter().enumerate() {
                        let n = r * 3 + k;
                        if crate::pixicons::cell(ui, Vec2::new(96.0, 30.0), None, l, cur == Some(n), theme::DIM) {
                            picked = Some(min + n as f32);
                            ui.close();
                        }
                    }
                });
            }
        });
        if let Some(v) = picked {
            cx.set(id, v);
        }
    } else if resp.dragged() {
        let base = info.value.unwrap_or(info.default);
        let next = (base + resp.drag_delta().x * (info.max - info.min) / 200.0).clamp(info.min, info.max);
        if next.round() != base.round() {
            cx.set(id, next.round());
        }
    }
}

/// The filter envelope's reset as a title-bar switch "RST", lit while on (the User, 2026-12-20: "make it more clear
/// like a rst"; FILTER 1 and FILTER 2 the same). Returns true when clicked.
pub fn rst_chip(ui: &mut egui::Ui, on: Option<bool>, enabled: bool, tip: &str) -> bool {
    let lit = on == Some(true);
    let color = if lit { theme::FILT } else { theme::DIM };
    let galley = ui.painter().layout_no_wrap("RST".to_string(), FontId::proportional(11.0), color);
    let size = Vec2::new(galley.size().x + 16.0, galley.size().y + 4.0);
    let (rect, resp) = ui.allocate_exact_size(size, if enabled { Sense::click() } else { Sense::hover() });
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 4.0, theme::WELL);
    let edge = if lit { theme::FILT } else if enabled && resp.hovered() { theme::ACCENT } else { theme::DIM.gamma_multiply(0.5) };
    p.rect_stroke(rect, 4.0, Stroke::new(1.0, edge), egui::StrokeKind::Inside);
    p.galley(rect.min + Vec2::new(8.0, 2.0), galley, color);
    let state = match on { Some(true) => "ON", Some(false) => "OFF", None => "not read yet" };
    resp.on_hover_text(format!("{tip}: {state}")).clicked()
}

/// A named list in a title bar: the chip shows the current name, a click opens the styled grid with each name's icon.
/// Returns the index picked this frame.
pub fn list_chip(ui: &mut egui::Ui, names: &[String], cur: Option<usize>, tip: &str) -> Option<usize> {
    let text = cur.and_then(|n| names.get(n)).map(String::as_str);
    if names.len() == 2 {
        let resp = flip_chip(ui, text, true, tip);
        return resp.clicked().then(|| if cur == Some(1) { 0 } else { 1 });
    }
    let resp = head_chip(ui, text, true, true, tip);
    let cell = crate::wedit_ui::list_cell(ui, names.iter().map(String::as_str));
    let mut picked = None;
    egui::Popup::menu(&resp).show(|ui| {
        ui.spacing_mut().item_spacing = Vec2::splat(2.0);
        for (r, row) in names.chunks(3).enumerate() {
            ui.horizontal(|ui| {
                for (k, l) in row.iter().enumerate() {
                    let n = r * 3 + k;
                    if crate::pixicons::cell(ui, cell, crate::pixicons::named(l), l, cur == Some(n), theme::DIM) {
                        picked = Some(n);
                        ui.close();
                    }
                }
            });
        }
    });
    picked
}

/// The compact panel's title row, side and bottom padding, and the gap between two rows of cells.
pub const PANEL_C_TOP: f32 = 26.0;
pub const PANEL_C_SIDE: f32 = 6.0;
pub const PANEL_C_BOTTOM: f32 = 5.0;
pub const ROW_GAP: f32 = 3.0;

/// Rectangles side by side across `row`, with these shares of the width and `gap` between them.
pub fn split_row(row: Rect, shares: &[f32], gap: f32) -> Vec<Rect> {
    let total: f32 = shares.iter().sum();
    let room = row.width() - gap * (shares.len() as f32 - 1.0);
    let mut x = row.min.x;
    shares
        .iter()
        .map(|s| {
            let w = room * s / total;
            let r = Rect::from_min_size(Pos2::new(x, row.min.y), Vec2::new(w, row.height()));
            x += w + gap;
            r
        })
        .collect()
}

// ---------------------------------------------------------------------------------------------------------- controls

fn base_for(i: &Info) -> f32 {
    i.value.unwrap_or(i.default)
}

/// Drag a value (vertical drag; shift = fine; double-click = default). Returns the new value if it changed.
fn drag_value(ui: &egui::Ui, resp: &egui::Response, i: &Info) -> Option<f32> {
    let span = (i.max - i.min).max(1.0);
    let mut out = None;
    if resp.dragged() {
        let fine = if ui.input(|x| x.modifiers.shift) { 0.25 } else { 1.0 };
        let next = (base_for(i) - resp.drag_delta().y * span / 150.0 * fine).clamp(i.min, i.max);
        if i.value != Some(next) {
            out = Some(next);
        }
    }
    if resp.double_clicked() && i.value != Some(i.default) {
        out = Some(i.default);
    }
    out
}

/// A number box with its label above and a thin level line below. `None` info = "—" (nothing to show).
/// Returns the new value when dragged this frame (only when `writable`).
pub fn field_raw(ui: &mut egui::Ui, label: &str, info: Option<&Info>, writable: bool, tip: &str) -> Option<f32> {
    field_raw_w(ui, label, info, writable, tip, 68.0)
}

/// Typed entry over a field's box (the knob's menu, "Type a value...", opens it; Enter sets the value, Escape or a
/// click away closes it).
fn typed_entry(ui: &mut egui::Ui, resp: &egui::Response, bx: Rect, i: &Info) -> Option<f32> {
    let key = resp.id.with("typed");
    let mut s: String = ui.data(|d| d.get_temp(key))?;
    let edit = ui.put(bx, egui::TextEdit::singleline(&mut s).font(FontId::monospace(13.0)).align(Align2::CENTER_CENTER));
    if !edit.has_focus() && !edit.lost_focus() {
        edit.request_focus();
    }
    if edit.lost_focus() {
        ui.data_mut(|d| d.remove::<String>(key));
        return if ui.input(|x| x.key_pressed(egui::Key::Enter)) { i.parse(&s) } else { None };
    }
    ui.data_mut(|d| d.insert_temp(key, s));
    None
}

/// The menu's "Type a value..." item: it opens the typed entry over the field (`typed_entry`) with the shown text.
fn type_item(ui: &mut egui::Ui, key: egui::Id, start: String) {
    if ui.button("Type a value…").clicked() {
        ui.data_mut(|d| d.insert_temp(key, start));
        ui.close();
    }
}

/// The same box at a chosen width (long texts such as LFO destinations).
pub fn field_raw_w(ui: &mut egui::Ui, label: &str, info: Option<&Info>, writable: bool, tip: &str, width: f32) -> Option<f32> {
    field_mx(ui, label, info, writable, tip, width, None)
}

/// A knob's modulation context: the track's matrix, the knob's destination code, and where a route edit asked for goes.
pub struct Hook<'a> {
    pub cx: &'a MatrixCx<'a>,
    pub dest: u8,
    pub edit: &'a mut Option<MatrixEdit>,
}

/// Height of a control cell: label, the knob, its value text.
pub const FIELD_H: f32 = 66.0;
/// The same for a narrow cell (the mixer strips).
pub const NARROW_H: f32 = 54.0;
/// The size and inner layout of a control cell.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Cell {
    pub w: f32,
    pub h: f32,
    label_pt: f32,
    label_y: f32,
    pub value_pt: f32,
    knob_top: f32,
    rmax: f32,
    pub box_h: f32,
}

impl Cell {
    pub const DEFAULT: Cell = Cell { w: 68.0, h: FIELD_H, label_pt: 11.5, label_y: 7.0, value_pt: 12.0, knob_top: 16.0, rmax: 17.0, box_h: 15.0 };
    pub const NARROW: Cell = Cell { w: 46.0, h: NARROW_H, label_pt: 10.5, label_y: 7.0, value_pt: 10.5, knob_top: 16.0, rmax: 12.0, box_h: 15.0 };
    /// The dense panels of the track page: 48 px high, a 10 px knob.
    pub const COMPACT: Cell = Cell { w: CELL_W, h: 48.0, label_pt: 10.5, label_y: 6.0, value_pt: 11.0, knob_top: 12.0, rmax: 10.0, box_h: 14.0 };

    /// The stock cell for a width (under 50 px = the narrow one of the mixer strips).
    pub fn for_width(width: f32) -> Cell {
        Cell { w: width, ..if width < 50.0 { Cell::NARROW } else { Cell::DEFAULT } }
    }

    /// A compact cell `cols` cells wide.
    pub fn compact(cols: f32) -> Cell {
        Cell { w: CELL_W * cols + CELL_GAP * (cols - 1.0), ..Cell::COMPACT }
    }
}

/// Width of a compact cell, and the gap between two.
pub const CELL_W: f32 = 52.0;
pub const CELL_GAP: f32 = 2.0;

pub(crate) const ARC_START: f32 = 0.75 * std::f32::consts::PI;
pub(crate) const ARC_SWEEP: f32 = 1.5 * std::f32::consts::PI;
/// Scroll points that make one step.
const SCROLL_STEP: f32 = 12.0;

pub(crate) fn arc_points(c: Pos2, r: f32, from: f32, to: f32) -> Vec<Pos2> {
    let n = ((to - from).abs() * 10.0).ceil().max(2.0) as usize;
    (0..=n).map(|k| c + Vec2::angled(from + (to - from) * k as f32 / n as f32) * r).collect()
}

/// A parameter whose default sits in the middle of its range (Pan, Balance, detune) reads from the centre.
fn is_bipolar(i: &Info) -> bool {
    let span = i.max - i.min;
    span >= 2.0 && i.default > i.min && (i.default - (i.min + span / 2.0)).abs() <= span * 0.04
}

/// The wheel: one step per `SCROLL_STEP` points, up = more. A knob takes the scroll only when the mouse rested on it before
/// the scroll began: scrolling the page must not turn the knobs that pass under the mouse.
fn scroll_value(ui: &egui::Ui, resp: &egui::Response, i: &Info) -> Option<f32> {
    let key = resp.id.with("scroll");
    if !resp.hovered() {
        ui.data_mut(|d| d.remove::<f32>(key));
        return None;
    }
    let dy = ui.input(|x| x.smooth_scroll_delta.y);
    let rested = ui.data(|d| d.get_temp::<f32>(key));
    if dy == 0.0 {
        ui.data_mut(|d| d.insert_temp(key, rested.unwrap_or(0.0)));
        return None;
    }
    let Some(rest) = rested else {
        // one more frame after the scroll, to see that it ended
        ui.ctx().request_repaint();
        return None;
    };
    ui.input_mut(|x| x.smooth_scroll_delta = Vec2::ZERO);
    let acc = rest + dy;
    let steps = (acc / SCROLL_STEP).trunc();
    ui.data_mut(|d| d.insert_temp(key, acc - steps * SCROLL_STEP));
    if steps == 0.0 {
        return None;
    }
    let next = (base_for(i).round() + steps).clamp(i.min, i.max);
    (i.value != Some(next)).then_some(next)
}

/// The knob itself: a track arc, the value arc (from the minimum, or from the centre when bipolar), the pointer.
fn paint_knob(p: &egui::Painter, c: Pos2, r: f32, i: Option<&Info>, shown: Option<f32>, writable: bool, hot: bool) {
    let w = (r * 0.2).clamp(2.5, 4.0);
    p.add(Shape::line(arc_points(c, r - w / 2.0, ARC_START, ARC_START + ARC_SWEEP), Stroke::new(w, theme::LINE)));
    p.circle_filled(c, r - w - 2.0, if hot { theme::CARD } else { theme::WELL });
    let (Some(i), Some(v)) = (i, shown) else {
        p.text(c, Align2::CENTER_CENTER, "—", FontId::proportional(14.0), theme::DIM);
        return;
    };
    let t = ((v - i.min) / (i.max - i.min).max(1.0)).clamp(0.0, 1.0);
    let color = if !writable { theme::DIM } else if i.live { theme::ACCENT } else { theme::ACCENT.gamma_multiply(0.6) };
    let end = ARC_START + ARC_SWEEP * t;
    let from = if is_bipolar(i) { ARC_START + ARC_SWEEP / 2.0 } else { ARC_START };
    if (end - from).abs() > 0.01 {
        p.add(Shape::line(arc_points(c, r - w / 2.0, from.min(end), from.max(end)), Stroke::new(w, color)));
    }
    if is_bipolar(i) {
        let d = Vec2::angled(ARC_START + ARC_SWEEP / 2.0);
        p.line_segment([c + d * (r + 1.0), c + d * (r - w - 0.5)], Stroke::new(1.0, theme::DIM));
    }
    let d = Vec2::angled(end);
    p.line_segment([c + d * (r * 0.28), c + d * (r - w - 3.0)], Stroke::new(2.0, if writable { theme::TEXT } else { theme::DIM }));
}

/// One control as a knob: its label above, the value as the DN2 reads it below. Drag, shift = fine, wheel = a step,
/// double-click = default; the right-click menu carries "Type a value...", then "Modulate by" and the knob's routes.
/// `info` = None draws "—". Returns the new value when changed this frame (only when `writable`).
pub fn field_mx(ui: &mut egui::Ui, label: &str, info: Option<&Info>, writable: bool, tip: &str, width: f32, hook: Option<Hook>) -> Option<f32> {
    field_cell(ui, label, info, writable, tip, Cell::for_width(width), hook)
}

/// The same in a cell of a chosen size (`Cell::COMPACT` for the dense panels of the track page).
pub fn field_cell(ui: &mut egui::Ui, label: &str, info: Option<&Info>, writable: bool, tip: &str, cell: Cell, hook: Option<Hook>) -> Option<f32> {
    field_cell_r(ui, label, info, writable, tip, cell, hook).0
}

/// [`field_cell`] with the cell's response too (the dn2-wishes cells watch it for the start and the end of a drag).
pub fn field_cell_r(ui: &mut egui::Ui, label: &str, info: Option<&Info>, writable: bool, tip: &str, cell: Cell, mut hook: Option<Hook>) -> (Option<f32>, egui::Response) {
    let width = cell.w;
    let sense = if info.is_some() && writable {
        Sense::click_and_drag()
    } else if hook.is_some() {
        Sense::click()
    } else {
        Sense::hover()
    };
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(width, cell.h), sense);
    let p = ui.painter_at(rect);
    let lf = FontId::proportional(cell.label_pt);
    p.text(rect.center_top() + Vec2::new(0.0, cell.label_y), Align2::CENTER_CENTER, fit(&p, label, lf.clone(), rect.width() - 1.0), lf, theme::DIM);
    let r = ((width - 8.0) / 2.0).clamp(10.0f32.min(cell.rmax), cell.rmax);
    let c = Pos2::new(rect.center().x, rect.min.y + cell.knob_top + r + 1.0);
    let knob_rect = Rect::from_center_size(c, Vec2::splat(2.0 * r + 2.0));
    let bx = Rect::from_min_size(Pos2::new(rect.min.x + 1.0, rect.max.y - cell.box_h - 1.0), Vec2::new(rect.width() - 2.0, cell.box_h));
    let hot = writable && info.is_some() && (resp.hovered() || resp.dragged());
    let Some(i) = info else {
        paint_knob(&p, c, r, None, None, false, false);
        p.text(bx.center(), Align2::CENTER_CENTER, "—", FontId::monospace(12.0), theme::DIM);
        return (None, resp.on_hover_text(tip));
    };
    // Option-drag (Alt) on a modulated knob: the depth of its first route, not the value (the User, 2026-12-20:
    // "moduation route amount")
    let depth_drag = hook.as_ref().and_then(|h| route_depth_drag(ui, &resp, h));
    let typed = if writable { typed_entry(ui, &resp, bx, i) } else { None };
    let free = depth_drag.is_none();
    let new = typed.or_else(|| if writable && free { drag_value(ui, &resp, i).or_else(|| scroll_value(ui, &resp, i)) } else { None });
    let shown = new.or(i.value);
    paint_knob(&p, c, r, Some(i), shown, writable, hot);
    if let (Some(h), Some(v)) = (hook.as_ref(), shown) {
        let at = (v - i.min) / (i.max - i.min).max(1.0);
        let held = depth_drag.and_then(|d| d.held);
        matrix_ui::route_arcs(&p, c, r, at, h.cx, h.dest, held.map(|d| (0, d)));
        if let Some(d) = held {
            let rows = h.cx.matrix.into_dest(h.dest);
            if let Some(row) = rows.first() {
                p.text(bx.center() - Vec2::new(0.0, cell.box_h + 2.0), Align2::CENTER_BOTTOM, format!("{:+}", matrix_ui::depth_shown(d)), FontId::monospace(11.0), row.source.color());
            }
        }
    }
    let vf = FontId::monospace(cell.value_pt);
    let text = shown.map(|v| fmt_value(i, v)).unwrap_or_else(|| "—".into());
    let typing = ui.data(|d| d.get_temp::<String>(resp.id.with("typed"))).is_some();
    if !typing {
        p.text(bx.center(), Align2::CENTER_CENTER, fit(&p, &text, vf.clone(), bx.width() - 1.0), vf, if shown.is_some() { theme::TEXT } else { theme::DIM });
    }
    let key = resp.id.with("typed");
    let start = i.value.map(|v| i.text(v)).unwrap_or_default();
    match hook.as_mut() {
        Some(h) => {
            matrix_ui::route_badge(&p, knob_rect, h.cx, h.dest);
            let dropped = matrix_ui::knob_drop(ui, &resp, h.cx, h.dest);
            let dropped = dropped.or(depth_drag.and_then(|d| d.done));
            let lead = |ui: &mut egui::Ui| {
                if writable {
                    type_item(ui, key, start);
                    ui.separator();
                }
            };
            let menu = matrix_ui::knob_menu(&resp, h.cx, h.dest, lead);
            *h.edit = h.edit.or(dropped).or(menu);
        }
        None if writable => {
            resp.context_menu(|ui| type_item(ui, key, start));
        }
        None => {}
    }
    (new, resp.on_hover_text(tip))
}

/// An Option-drag on a modulated knob: the depth held while it runs, the edit when it ends.
#[derive(Clone, Copy)]
struct DepthDrag {
    held: Option<u16>,
    done: Option<MatrixEdit>,
}

fn route_depth_drag(ui: &egui::Ui, resp: &egui::Response, h: &Hook) -> Option<DepthDrag> {
    let rows = h.cx.matrix.into_dest(h.dest);
    let row = *rows.first()?;
    if !h.cx.writable {
        return None;
    }
    let key = resp.id.with("route_depth");
    let held: Option<f32> = ui.ctx().data(|d| d.get_temp(key));
    let alt = ui.input(|i| i.modifiers.alt);
    let start = held.is_none() && resp.drag_started() && alt;
    if held.is_none() && !start {
        return (alt && resp.hovered()).then_some(DepthDrag { held: None, done: None });
    }
    let mut v = held.unwrap_or(matrix_ui::depth_shown(row.depth) as f32);
    if resp.dragged() {
        let d = resp.drag_delta();
        v = (v + (d.x - d.y) * 0.25).clamp(-64.0, 63.0);
    }
    let depth = crate::matrix::depth_of(v.round() as i32);
    if resp.drag_stopped() || !resp.dragged() && !start {
        ui.ctx().data_mut(|d| d.remove::<f32>(key));
        let done = (depth != row.depth).then_some(MatrixEdit::Depth { track: h.cx.track, source: row.source, dest: row.dest, depth });
        return Some(DepthDrag { held: None, done });
    }
    ui.ctx().data_mut(|d| d.insert_temp(key, v));
    Some(DepthDrag { held: Some(depth), done: None })
}

/// A cell that picks one of a list: its label above, a chip with a drop arrow, the picked name below. The caller opens
/// the list (`egui::Popup::menu` on the returned response) when `enabled`; `text` None draws "—".
pub fn choice_cell(ui: &mut egui::Ui, label: &str, text: Option<&str>, enabled: bool, tip: &str, cell: Cell) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(cell.w, cell.h), if enabled { Sense::click() } else { Sense::hover() });
    let p = ui.painter_at(rect);
    let lf = FontId::proportional(cell.label_pt);
    p.text(rect.center_top() + Vec2::new(0.0, cell.label_y), Align2::CENTER_CENTER, fit(&p, label, lf.clone(), rect.width() - 1.0), lf, theme::DIM);
    let r = ((cell.w - 8.0) / 2.0).clamp(10.0f32.min(cell.rmax), cell.rmax);
    let c = Pos2::new(rect.center().x, rect.min.y + cell.knob_top + r + 1.0);
    let chip = Rect::from_center_size(c, Vec2::new(cell.w - 12.0, 2.0 * r - 2.0));
    let hot = enabled && resp.hovered();
    p.rect_filled(chip, 4.0, if hot { theme::CARD } else { theme::WELL });
    p.rect_stroke(chip, 4.0, Stroke::new(1.0, if enabled { theme::ACCENT.gamma_multiply(0.6) } else { theme::LINE }), egui::StrokeKind::Inside);
    let tip_c = chip.center();
    let tri = vec![tip_c + Vec2::new(-4.0, -2.0), tip_c + Vec2::new(4.0, -2.0), tip_c + Vec2::new(0.0, 3.0)];
    p.add(Shape::convex_polygon(tri, if enabled { theme::ACCENT } else { theme::DIM }, Stroke::NONE));
    let bx = Rect::from_min_size(Pos2::new(rect.min.x + 1.0, rect.max.y - cell.box_h - 1.0), Vec2::new(rect.width() - 2.0, cell.box_h));
    let vf = FontId::monospace(cell.value_pt);
    p.text(bx.center(), Align2::CENTER_CENTER, fit(&p, text.unwrap_or("—"), vf.clone(), bx.width() - 1.0), vf, if text.is_some() { theme::TEXT } else { theme::DIM });
    resp.on_hover_text(tip)
}

/// A number box bound to an id.
pub fn field(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str) {
    field_w(ui, cx, id, label, 68.0);
}

/// A number box bound to an id, at a chosen width.
pub fn field_w(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str, width: f32) {
    field_in(ui, cx, id, label, Cell::for_width(width), None);
}

/// A compact cell bound to an id (`cols` cells wide); `names` replaces the value text (a choice shown as a knob).
pub fn field_c(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str, cols: f32, names: Option<&[&str]>) {
    field_in(ui, cx, id, label, Cell::compact(cols), names);
}

fn field_in(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str, cell: Cell, names: Option<&[&str]>) {
    let mut info = cx.info(id);
    if let (Some(i), Some(n)) = (info.as_mut(), names) {
        i.names = Some(n.iter().map(|s| s.to_string()).collect());
    }
    let tip = info.as_ref().map(tip_of).unwrap_or_default();
    let dest = cx.dest_of(id);
    let mut edit = None;
    let new = match dest.and_then(|d| cx.with_mcx(|mcx| field_cell(ui, label, info.as_ref(), true, &tip, cell, Some(Hook { cx: mcx, dest: d, edit: &mut edit })))) {
        Some(v) => v,
        None => field_cell(ui, label, info.as_ref(), true, &tip, cell, None),
    };
    cx.matrix_edits.extend(edit);
    if let Some(v) = new {
        cx.set(id, v);
    }
}

/// A control's hover text: its name, range and default as the DN2 shows them, and how to edit it.
pub fn tip_of(i: &Info) -> String {
    format!("{} ({} .. {}, default {})\ndrag, shift: fine, double-click: default, right-click: type a value, route a modulator", i.name, i.text(i.min), i.text(i.max), i.text(i.default))
}

/// A vertical level bar bound to an id.
pub fn vbar(ui: &mut egui::Ui, cx: &mut Cx, id: u16, h: f32) {
    let info = cx.info(id);
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(16.0, h), Sense::click_and_drag());
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 3.0, theme::WELL);
    p.rect_stroke(rect, 3.0, Stroke::new(1.0, theme::LINE), egui::StrokeKind::Inside);
    let Some(i) = info else { return };
    let new = drag_value(ui, &resp, &i);
    if let Some(v) = new {
        cx.set(id, v);
    }
    if let Some(v) = new.or(i.value) {
        let t = ((v - i.min) / (i.max - i.min).max(1.0)).clamp(0.0, 1.0);
        let fill = Rect::from_min_max(Pos2::new(rect.min.x + 2.0, rect.max.y - 2.0 - (h - 4.0) * t), rect.max - Vec2::splat(2.0));
        p.rect_filled(fill, 2.0, if i.live { theme::ACCENT } else { theme::ACCENT.gamma_multiply(0.6) });
    }
    resp.on_hover_text(format!("{} ({}..{})", i.name, i.min, i.max));
}

/// A row of named choices, named by the parameter's display rule (one per value from its min to its max).
pub fn choice(ui: &mut egui::Ui, cx: &mut Cx, id: u16) {
    let labels = cx.info(id).map(|i| i.labels()).unwrap_or_default();
    let names: Vec<&str> = labels.iter().map(String::as_str).collect();
    choice_named(ui, cx, id, &names);
}

/// A row of choices with labels of our own (a narrow place); the value is the index from the minimum. One line:
/// the labels share the row's width.
pub fn choice_named(ui: &mut egui::Ui, cx: &mut Cx, id: u16, options: &[&str]) {
    let info = cx.info(id);
    let min = info.as_ref().map(|i| i.min.max(0.0)).unwrap_or(0.0);
    let cur = info.as_ref().and_then(|i| i.value).map(|v| (v - min).max(0.0) as usize);
    ui.horizontal(|ui| {
        ui.spacing_mut().item_spacing.x = 2.0;
        ui.spacing_mut().button_padding.x = 3.0;
        for (n, o) in options.iter().enumerate() {
            let on = cur == Some(n);
            if ui.selectable_label(on, RichText::new(*o).size(12.5).color(if on { theme::TEXT } else { theme::DIM })).clicked() {
                cx.set(id, min + n as f32);
            }
        }
    });
}

/// A column of choices (an algorithm's numbers beside its diagram): one per row, the value's own labels.
pub fn choice_column(ui: &mut egui::Ui, cx: &mut Cx, id: u16) {
    let info = cx.info(id);
    let labels = info.as_ref().map(|i| i.labels()).unwrap_or_default();
    let min = info.as_ref().map(|i| i.min.max(0.0)).unwrap_or(0.0);
    let cur = info.as_ref().and_then(|i| i.value).map(|v| (v - min).max(0.0) as usize);
    ui.vertical(|ui| {
        ui.spacing_mut().item_spacing.y = 1.0;
        ui.spacing_mut().button_padding = Vec2::new(5.0, 1.0);
        for (n, o) in labels.iter().enumerate() {
            let on = cur == Some(n);
            if ui.selectable_label(on, RichText::new(o).size(12.5).color(if on { theme::TEXT } else { theme::DIM })).clicked() {
                cx.set(id, min + n as f32);
            }
        }
    });
}

/// An on/off switch (value 0 / 1) with its label.
pub fn toggle(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str) {
    toggle_in(ui, cx, id, label, Vec2::new(50.0, 34.0), 10.0);
}

/// The same in a compact cell (one cell wide, the switch at the bottom).
pub fn toggle_c(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str) {
    toggle_in(ui, cx, id, label, Vec2::new(CELL_W, Cell::COMPACT.h), 14.0);
}

fn toggle_in(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str, size: Vec2, up: f32) {
    let on = cx.info(id).and_then(|i| i.value).is_some_and(|v| v >= 0.5);
    if switch_cell(ui, label, on, true, size, up, "").clicked() {
        cx.set(id, if on { 0.0 } else { 1.0 });
    }
}

/// An on/off switch with its label; `enabled` false draws it dim and takes no click.
pub fn switch_cell(ui: &mut egui::Ui, label: &str, on: bool, enabled: bool, size: Vec2, up: f32, tip: &str) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(size, if enabled { Sense::click() } else { Sense::hover() });
    let p = ui.painter_at(rect);
    p.text(rect.center_top() + Vec2::new(0.0, if size.y < 40.0 { 7.0 } else { 6.0 }), Align2::CENTER_CENTER, label, FontId::proportional(if size.y < 40.0 { 11.5 } else { 10.5 }), theme::DIM);
    let sw = Rect::from_center_size(rect.center_bottom() - Vec2::new(0.0, up), Vec2::new(30.0, 14.0));
    p.rect_filled(sw, 7.0, theme::WELL);
    p.rect_stroke(sw, 7.0, Stroke::new(1.0, theme::LINE), egui::StrokeKind::Inside);
    let x = if on { sw.max.x - 7.0 } else { sw.min.x + 7.0 };
    p.circle_filled(Pos2::new(x, sw.center().y), 5.0, if on && enabled { theme::ACCENT } else { theme::DIM });
    if tip.is_empty() {
        resp
    } else {
        resp.on_hover_text(tip)
    }
}

// ---------------------------------------------------------------------------------------------------------- graphics

/// A dark well of a size; returns the painter and its rect.
pub fn well(ui: &mut egui::Ui, size: Vec2) -> (egui::Painter, Rect) {
    let (rect, _) = ui.allocate_exact_size(size, Sense::hover());
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 4.0, theme::WELL);
    (p, rect)
}

/// The plot area inside a well.
fn plot_area(r: Rect) -> Rect {
    r.shrink(6.0)
}

/// The screen point of a graph point (x and y 0..1) in the well `r`.
pub fn plot_at(r: Rect, x: f32, y: f32) -> Pos2 {
    let r = plot_area(r);
    Pos2::new(r.min.x + r.width() * x.clamp(0.0, 1.0), r.max.y - r.height() * y.clamp(0.0, 1.0))
}

/// The graph point (x and y, 0..1 inside the plot, not clamped) of a screen point: `plot_at`'s inverse.
pub fn plot_norm(r: Rect, p: Pos2) -> (f32, f32) {
    let r = plot_area(r);
    ((p.x - r.min.x) / r.width().max(1.0), (r.max.y - p.y) / r.height().max(1.0))
}

fn to_screen(r: Rect, pts: &[(f32, f32)]) -> Vec<Pos2> {
    pts.iter().map(|(x, y)| plot_at(r, *x, *y)).collect()
}

pub fn polyline(p: &egui::Painter, r: Rect, pts: &[(f32, f32)], color: Color32, dots: bool) {
    let s = to_screen(r, pts);
    p.add(Shape::line(s.clone(), Stroke::new(1.6, color)));
    if dots {
        for q in s {
            p.circle_filled(q, 2.5, color);
        }
    }
}

/// Segment widths of an envelope: each time value 0..127 takes a share; the sustain plateau a fixed one.
/// A time knob's width in a graph: 0 takes none (the DN2 draws ATK 0 and REL 0 as straight lines; the User,
/// 2026-12-20, with a shot of its AMP page).
fn share(v: f32) -> f32 {
    0.2 * (v / 127.0).clamp(0.0, 1.0)
}

/// The widths of an envelope's seven segments (before they are normalised): delay, attack, hold, decay, the sustain
/// plateau, release, and the flat after it at 0 (as the DN2's page: the release ends before the right edge).
pub fn adsr_segs(delay: f32, atk: f32, hold: f32, dec: f32, rel: f32) -> [f32; 7] {
    [share(delay) * 0.5, share(atk), share(hold) * 0.5, share(dec), 0.18, share(rel), 0.06]
}

/// The factor each of `adsr_segs`' segments takes of `share` (the plateau and the tail have none).
pub const ADSR_F: [f32; 7] = [0.5, 1.0, 0.5, 1.0, 0.0, 1.0, 0.0];

/// The time value (0..127) whose segment is `seg` wide when it takes the factor `f` of `share`: `share`'s inverse.
pub fn time_of_seg(seg: f32, f: f32) -> f32 {
    ((seg / f) / 0.2).clamp(0.0, 1.0) * 127.0
}

/// Delay - attack - hold - decay - sustain plateau - release, normalised to 0..1 (x and level).
pub fn adsr_points(delay: f32, atk: f32, hold: f32, dec: f32, sus: f32, rel: f32) -> Vec<(f32, f32)> {
    let segs = adsr_segs(delay, atk, hold, dec, rel);
    let total: f32 = segs.iter().sum();
    let s = (sus / 127.0).clamp(0.0, 1.0);
    let mut x = 0.0;
    let mut out = vec![(0.0, 0.0)];
    for (n, level) in [(0, 0.0), (1, 1.0), (2, 1.0), (3, s), (4, s), (5, 0.0), (6, 0.0)] {
        x += segs[n] / total;
        out.push((x, level));
    }
    out
}

/// The widths of an operator envelope's four segments: delay, attack, decay, the flat end.
pub fn op_env_segs(delay: f32, atk: f32, dec: f32) -> [f32; 4] {
    [share(delay) * 0.6, share(atk), share(dec), 0.3]
}

/// The factors of `op_env_segs`' segments (the flat end has none).
pub const OP_ENV_F: [f32; 4] = [0.6, 1.0, 1.0, 0.0];

/// A one-shot operator envelope (FM Tone): delay at 0, attack up to 1, decay down to the end level, then flat.
pub fn op_env_points(delay: f32, atk: f32, dec: f32, end: f32) -> Vec<(f32, f32)> {
    let segs = op_env_segs(delay, atk, dec);
    let total: f32 = segs.iter().sum();
    let e = (end / 127.0).clamp(0.0, 1.0);
    let mut x = 0.0;
    let mut out = vec![(0.0, 0.0)];
    for (n, level) in [(0, 0.0), (1, 1.0), (2, e), (3, e)] {
        x += segs[n] / total;
        out.push((x, level));
    }
    out
}

/// Where a filter graph puts the corner of cutoff `freq` (0..127), x 0..1.
pub fn corner_x(freq: f32) -> f32 {
    0.08 + 0.84 * (freq / 127.0).clamp(0.0, 1.0)
}

/// The cutoff (0..127) whose corner stands at x: `corner_x`'s inverse.
pub fn freq_of_corner(x: f32) -> f32 {
    ((x - 0.08) / 0.84).clamp(0.0, 1.0) * 127.0
}

/// Schematic multimode low-pass response: the corner at `freq` (0..127), a peak that grows with `res`.
pub fn filter_points(freq: f32, res: f32) -> Vec<(f32, f32)> {
    let fc = corner_x(freq);
    let q = (res / 127.0).clamp(0.0, 1.0);
    (0..=64)
        .map(|n| {
            let f = n as f32 / 64.0;
            let r = f / fc;
            let body = 1.0 / (1.0 + r.powi(4)).sqrt();
            let peak = q * 0.45 * (-((f - fc) / 0.05).powi(2)).exp();
            (f, (0.55 * body + peak).min(1.0))
        })
        .collect()
}

/// FILTER 1's response by its machine (`filter1_knobs`' order: 0 MULTI-MODE, 1 LOWPASS 4, 2 EQUALIZER, 3 COMB -,
/// 4 LEGACY LP/HP, 5 COMB +) from its three knobs, each 0..127 but LEGACY's TYPE (0 LP, 1 HP, 2 OFF): MULTI-MODE's
/// TYPE sweeps low-pass, band-pass, high-pass; EQUALIZER's GAIN is centred on 64 and its Q narrows the bell; a comb's
/// FREQ spaces its teeth, FDBK deepens them, LPF rolls its top off (the User, 2026-12-20: the G knob changes the
/// shape on the DN2, the picture did not). The drawing is ours, not the DSP's.
pub fn filter1_points(machine: u8, freq: f32, b: f32, c: f32) -> Vec<(f32, f32)> {
    let fc = corner_x(freq);
    let q = (b / 127.0).clamp(0.0, 1.0);
    let peak = |f: f32| q * 0.45 * (-((f - fc) / 0.05).powi(2)).exp();
    let lp = |f: f32, o: i32| 1.0 / (1.0 + (f / fc).powi(o)).sqrt();
    let hp = |f: f32, o: i32| 1.0 / (1.0 + (fc / f.max(0.004)).powi(o)).sqrt();
    let bp = |f: f32| {
        let f = f.max(0.004);
        1.0 / (1.0 + ((0.7 + 5.0 * q) * (f / fc - fc / f)).powi(2)).sqrt()
    };
    let at = |n: usize, k: usize| n as f32 / k as f32;
    match machine {
        1 => (0..=64).map(|n| at(n, 64)).map(|f| (f, (0.55 * lp(f, 8) + peak(f)).min(1.0))).collect(),
        2 => {
            let w = 0.25 - 0.2 * (c / 127.0).clamp(0.0, 1.0);
            (0..=64).map(|n| at(n, 64)).map(|f| (f, 0.5 + (b - 64.0) / 127.0 * 0.8 * (-((f - fc) / w).powi(2)).exp())).collect()
        }
        3 | 5 => {
            let teeth = 2.0 + 6.0 * (1.0 - freq / 127.0).clamp(0.0, 1.0);
            let sign = if machine == 3 { -1.0 } else { 1.0 };
            let top = corner_x(c);
            (0..=96)
                .map(|n| at(n, 96))
                .map(|f| {
                    let roll = 1.0 / (1.0 + (f / top).powi(4)).sqrt();
                    (f, roll * (0.5 + sign * (0.1 + 0.3 * q) * (std::f32::consts::TAU * teeth * f).cos()))
                })
                .collect()
        }
        7..=11 => {
            // an ANALOG filter's MODE in five steps: LP12 LP24 BP HP NOTCH (13 38 64 89 114)
            let mode = ["LP12", "LP24", "BP", "HP", "NT"][((c / 25.6) as usize).min(4)];
            crate::engines::gfx::filter_resp(mode, freq / 127.0, q)
        }
        4 => match c.round() as i32 {
            2 => vec![(0.0, 0.55), (1.0, 0.55)],
            1 => (0..=64).map(|n| at(n, 64)).map(|f| (f, (0.55 * hp(f, 4) + peak(f)).min(1.0))).collect(),
            _ => (0..=64).map(|n| at(n, 64)).map(|f| (f, (0.55 * lp(f, 4) + peak(f)).min(1.0))).collect(),
        },
        _ => {
            // TYPE 0 low-pass .. 64 band-pass .. 127 high-pass, crossfaded
            let t = (c / 127.0).clamp(0.0, 1.0) * 2.0;
            (0..=64)
                .map(|n| at(n, 64))
                .map(|f| {
                    let body = if t <= 1.0 { (1.0 - t) * lp(f, 4) + t * bp(f) } else { (2.0 - t) * bp(f) + (t - 1.0) * hp(f, 4) };
                    (f, (0.55 * body + peak(f)).min(1.0))
                })
                .collect()
        }
    }
}

/// FILTER 2's response with its G knob: TYPE 1..6 are FILTER 1's machines 0..5 (G their third knob), drawn as
/// `filter1_points`; the others as `filter2_points`.
pub fn filter2_points_g(kind: usize, freq: f32, res: f32, g: f32) -> Vec<(f32, f32)> {
    match kind {
        1..=6 => filter1_points(kind as u8 - 1, freq, res, g),
        // FILTER 2's TYPE 7..11 are FILTER 1's ANALOG machines 7..11
        7..=11 => filter1_points(kind as u8, freq, res, g),
        _ => filter2_points(kind, freq, res),
    }
}

/// Schematic response of FILTER 2 by its TYPE (`obclient::wishes::FILTER2_TYPES`: 0 OFF, 1 MULTI-MODE, 2 LOWPASS 4,
/// 3 EQUALIZER, 4 COMB -, 5 LEGACY LP/HP, 6 COMB +, 7 SVF, 8 LADR, 9 OTA, 10 DIOD, 11 MS20); the drawing is ours, the
/// corner follows FREQ and the peak or gain RES (an equalizer's gain is centred on 64).
pub fn filter2_points(kind: usize, freq: f32, res: f32) -> Vec<(f32, f32)> {
    let fc = corner_x(freq);
    let q = (res / 127.0).clamp(0.0, 1.0);
    let curve = |slope: i32, peak: f32| -> Vec<(f32, f32)> {
        (0..=64)
            .map(|n| {
                let f = n as f32 / 64.0;
                let body = 1.0 / (1.0 + (f / fc).powi(slope)).sqrt();
                (f, (0.55 * body + q * peak * (-((f - fc) / 0.05).powi(2)).exp()).min(1.0))
            })
            .collect()
    };
    match kind {
        0 => vec![(0.0, 0.5), (1.0, 0.5)],
        2 | 8 => curve(8, 0.45),
        3 => (0..=64).map(|n| (n as f32 / 64.0, 0.5 + (res - 64.0) / 127.0 * 0.8 * (-((n as f32 / 64.0 - fc) / 0.12).powi(2)).exp())).collect(),
        4 | 6 => {
            let teeth = 2.0 + 6.0 * (1.0 - freq / 127.0).clamp(0.0, 1.0);
            let sign = if kind == 4 { -1.0 } else { 1.0 };
            (0..=96).map(|n| (n as f32 / 96.0, 0.5 + sign * (0.15 + 0.3 * q) * (std::f32::consts::TAU * teeth * n as f32 / 96.0).cos())).collect()
        }
        10 | 11 => curve(4, 0.6),
        _ => curve(4, 0.45),
    }
}

/// The base / width band: the pass band runs from BASE up to BASE + WIDTH (the manual's description: BASE is the
/// highpass, WIDTH the distance up to the lowpass; the drawing is ours). Both ends sit at their share of 0..=127 and
/// the top end stops at the right edge, where the band stays open. The slopes shrink with a narrow band, so x
/// never goes backwards and the two sides cannot cross (base 127 / width 36 drew an X before).
pub fn trapezoid_points(base: f32, width: f32) -> Vec<(f32, f32)> {
    const TOP: f32 = 0.8;
    let lo = (base / 127.0).clamp(0.0, 1.0);
    let hi = ((base + width.max(0.0)) / 127.0).clamp(lo, 1.0);
    let s = (0.06f32).min((hi - lo) / 2.0);
    if hi >= 1.0 {
        // the lowpass is at the top: the band is open up to the right edge
        let rise = (lo + 2.0 * s).min(1.0);
        return vec![(0.0, 0.0), (lo, 0.0), (rise, TOP), (1.0, TOP)];
    }
    vec![(0.0, 0.0), (lo, 0.0), (lo + s, TOP), (hi - s, TOP), (hi, 0.0), (1.0, 0.0)]
}

/// One cycle of the LFO shapes in the value's order TRI SINE SQR SAW EXPO RAMP RAND (the order and names are the
/// DN2's, measured; the drawn shapes, such as SAW falling and RAMP rising, are ours).
pub fn lfo_shape(wave: usize, n: usize) -> Vec<(f32, f32)> {
    (0..=n).map(|k| (k as f32 / n as f32, crate::shape_edit::lfo_at(wave, k as f32 / n as f32))).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_row_is_split_by_shares_with_gaps_and_fills_the_width() {
        let row = Rect::from_min_size(Pos2::new(10.0, 0.0), Vec2::new(1000.0, 100.0));
        let r = split_row(row, &[2.0, 4.0, 4.0], 8.0);
        assert_eq!(r.len(), 3);
        assert!((r[0].min.x - 10.0).abs() < 1e-3 && (r[2].max.x - 1010.0).abs() < 1e-3);
        assert!((r[1].min.x - r[0].max.x - 8.0).abs() < 1e-3);
    }

    #[test]
    fn scrolling_the_page_turns_no_knob_that_passes_under_the_mouse() {
        use egui_kittest::Harness;
        // a page of knobs under a gap; the state is the turned values
        let mut h = Harness::builder().with_size(Vec2::new(200.0, 200.0)).build_ui_state(
            |ui, turned: &mut Vec<f32>| {
                egui::ScrollArea::vertical().show(ui, |ui| {
                    ui.add_space(150.0);
                    for k in 0..12 {
                        let i = Info::plain("K".into(), "K".into(), 0.0, 127.0, 64.0, Some(64.0), true);
                        let resp = ui.push_id(k, |ui| ui.allocate_exact_size(Vec2::new(150.0, 60.0), Sense::click_and_drag()).1).inner;
                        turned.extend(scroll_value(ui, &resp, &i));
                    }
                });
            },
            Vec::new(),
        );
        let wheel = |h: &mut Harness<Vec<f32>>, y: f32| {
            h.event(egui::Event::MouseWheel { unit: egui::MouseWheelUnit::Point, delta: Vec2::new(0.0, y), phase: egui::TouchPhase::Move, source: egui::MouseWheelSource::Unknown, modifiers: egui::Modifiers::NONE });
            h.step();
        };
        h.event(egui::Event::PointerMoved(Pos2::new(60.0, 60.0)));
        h.run();
        for _ in 0..8 {
            wheel(&mut h, -40.0);
        }
        h.run();
        assert!(h.state().is_empty(), "the page scrolled, no knob moved: {:?}", h.state());
        // the mouse rests on a knob now: the next scroll is the knob's
        for _ in 0..3 {
            wheel(&mut h, 40.0);
        }
        h.run();
        assert!(!h.state().is_empty() && h.state().iter().all(|v| *v > 64.0), "{:?}", h.state());
    }

    #[test]
    fn envelopes_run_from_0_to_1_in_order() {
        for pts in [adsr_points(0.0, 8.0, 127.0, 32.0, 96.0, 24.0), adsr_points(127.0, 127.0, 127.0, 127.0, 0.0, 127.0), op_env_points(0.0, 0.0, 32.0, 127.0)] {
            assert!(pts.windows(2).all(|w| w[1].0 >= w[0].0), "{pts:?}");
            assert!((pts.last().unwrap().0 - 1.0).abs() < 1e-4);
            assert!(pts.iter().all(|(x, y)| (0.0..=1.0001).contains(x) && (0.0..=1.0).contains(y)));
        }
    }

    #[test]
    fn filter_1s_third_knob_changes_its_shape() {
        let y = |m: u8, c: f32, x: f32| {
            let p = filter1_points(m, 64.0, 0.0, c);
            p.iter().min_by(|a, b| (a.0 - x).abs().total_cmp(&(b.0 - x).abs())).unwrap().1
        };
        // MULTI-MODE: TYPE 0 passes the lows, 127 the highs
        assert!(y(0, 0.0, 0.05) > 0.4 && y(0, 0.0, 0.98) < 0.2);
        assert!(y(0, 127.0, 0.05) < 0.2 && y(0, 127.0, 0.98) > 0.4);
        let mid = y(0, 64.0, 0.5);
        assert!(mid > y(0, 64.0, 0.05) + 0.2 && mid > y(0, 64.0, 0.98) + 0.1, "64 = band-pass");
        // LEGACY: 0 LP, 1 HP, 2 OFF (flat)
        assert!(y(4, 0.0, 0.05) > y(4, 1.0, 0.05) && y(4, 1.0, 0.98) > y(4, 0.0, 0.98));
        assert_eq!(filter1_points(4, 64.0, 0.0, 2.0), vec![(0.0, 0.55), (1.0, 0.55)]);
        // EQUALIZER: a bigger Q, a narrower bell; the combs' LPF rolls the top off
        let eq = |q: f32| filter1_points(2, 64.0, 127.0, q).iter().filter(|p| p.1 > 0.7).count();
        assert!(eq(127.0) < eq(0.0));
        assert!(y(3, 20.0, 0.95).abs() < y(3, 127.0, 0.95).abs() + 1e-6);
    }

    #[test]
    fn a_higher_sustain_is_a_higher_plateau_and_a_lower_cutoff_moves_the_corner_left() {
        let hi = adsr_points(0.0, 8.0, 0.0, 32.0, 120.0, 24.0);
        let lo = adsr_points(0.0, 8.0, 0.0, 32.0, 20.0, 24.0);
        assert!(hi[4].1 > lo[4].1);
        let at = |pts: &[(f32, f32)]| pts.iter().position(|p| p.1 < 0.3).unwrap();
        assert!(at(&filter_points(30.0, 0.0)) < at(&filter_points(100.0, 0.0)));
        // resonance raises the response at the corner
        let peak = |r: f32| filter_points(64.0, r).iter().map(|p| p.1).fold(0.0, f32::max);
        assert!(peak(120.0) > peak(0.0));
    }

    #[test]
    fn the_band_widens_with_width_and_shifts_with_base() {
        let a = trapezoid_points(0.0, 127.0);
        assert_eq!(a.last().unwrap(), &(1.0, 0.8), "base 0 + width 127: open up to the right edge");
        let b = trapezoid_points(60.0, 20.0);
        assert!(b[1].0 > 0.0 && b[4].0 < 1.0 && b[4].0 > b[1].0);
        assert!((b[1].0 - 60.0 / 127.0).abs() < 1e-6 && (b[4].0 - 80.0 / 127.0).abs() < 1e-6, "ends at their share of 0..=127");
        for base in 0..=127 {
            for width in [0, 1, 5, 36, 127] {
                let p = trapezoid_points(base as f32, width as f32);
                assert!(p.windows(2).all(|w| w[1].0 >= w[0].0), "x goes backwards at base {base} width {width}: {p:?}");
                assert!(p.iter().all(|q| (0.0..=1.0).contains(&q.0)), "x off the graph at base {base} width {width}");
            }
        }
        assert_eq!(lfo_shape(2, 8).len(), 9);
    }
}
