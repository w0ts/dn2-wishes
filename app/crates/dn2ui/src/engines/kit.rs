// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The shared kit of the custom engine views: a view is a list of COLUMNS of titled panels; a panel holds small
//! live graphs (`G`) and rows of controls (`C`: a `field` knob, a `toggle`, a strip of choice chips). Panel sizes
//! are computed from the content, so a column is as wide as its widest panel and the columns wrap like
//! `flow_panels` does. All values go through `field` / `toggle` / `Cx::set` (no new writes); a parameter the
//! track's machine variant does not have is left out.

use super::{label_of, EngineView, Kind};
use crate::shape_edit::{draw_pulled, Pull};
use crate::theme;
use crate::widgets::*;
use egui::{self, Align2, FontId, Rect, Sense, Stroke, Vec2};

/// One `field` cell: 68 wide, as tall as `widgets::FIELD_H` (so the panels follow the field's look).
pub const CELL: Vec2 = Vec2::new(68.0, FIELD_H);
/// One `toggle`.
pub const TOGGLE: Vec2 = Vec2::new(50.0, 34.0);
const CHIP_H: f32 = 22.0;
const CHIP_GAP: f32 = 3.0;
/// Panel margins: 8 + 8 sideways; 26 for the title and 6 below.
pub(super) const PAD: Vec2 = Vec2::new(16.0, 32.0);
pub(super) const GAP: f32 = 6.0;
pub(super) const VGAP: f32 = 4.0;
const COL_GAP: f32 = 8.0;

/// A graph painter: draws into a well of this size.
pub type Draw = fn(&mut egui::Ui, &Cx, Vec2);

/// One control of a row.
#[derive(Clone, Copy)]
pub enum C {
    /// A number box with our label.
    F(u16, &'static str),
    /// A number box labelled by the table (the short name, or the full one when it is not unique).
    A(u16),
    /// The same for a named choice: a click on its name opens the list.
    Menu(u16),
    /// An on/off switch.
    T(u16, &'static str),
    /// A strip of the choices of a named control (`per_row` chips of `w` points each). `write`: a click sets the
    /// choice; a selector that swaps the whole machine (MODL, ENGN, TYPE) is shown, never written from here.
    Chips { id: u16, per_row: usize, w: f32, write: bool },
}

impl C {
    fn id(&self) -> u16 {
        match *self {
            C::F(i, _) | C::A(i) | C::Menu(i) | C::T(i, _) | C::Chips { id: i, .. } => i,
        }
    }
}

#[derive(Clone, Copy)]
pub struct G {
    pub size: Vec2,
    pub draw: Draw,
    /// The knobs a drag on the picture moves.
    pub pull: Option<Pull>,
}

/// One titled panel: graphs and rows of controls.
pub struct Spec {
    pub title: &'static str,
    pub rows: Vec<Vec<C>>,
    pub gfx: Vec<G>,
    pub below: bool,
    /// The width of a knob's cell.
    pub cell: f32,
}

impl Spec {
    pub fn new(title: &'static str) -> Spec {
        Spec { title, rows: Vec::new(), gfx: Vec::new(), below: false, cell: CELL.x }
    }

    pub fn row(mut self, row: &[C]) -> Spec {
        self.rows.push(row.to_vec());
        self
    }

    pub fn gfx(mut self, w: f32, h: f32, draw: Draw) -> Spec {
        self.gfx.push(G { size: Vec2::new(w, h), draw, pull: None });
        self
    }

    /// The last picture is dragged to edit its knobs: sideways moves `x`, up and down moves `y`.
    pub fn pull(mut self, x: Option<u16>, y: Option<u16>) -> Spec {
        if let Some(g) = self.gfx.last_mut() {
            g.pull = Some(Pull { x, y });
        }
        self
    }

    /// The graphs above the rows instead of beside them.
    pub fn below(mut self) -> Spec {
        self.below = true;
        self
    }

    /// Narrower (or wider) knob cells than [`CELL`].
    pub fn cell(mut self, w: f32) -> Spec {
        self.cell = w;
        self
    }

    /// Every id the panel asks for.
    pub fn ids(&self) -> Vec<u16> {
        self.rows.iter().flatten().map(C::id).collect()
    }
}

/// Fields labelled by the table, `per_row` to a row.
pub fn auto_rows(spec: Spec, ids: &[u16], per_row: usize) -> Spec {
    ids.chunks(per_row.max(1)).fold(spec, |s, ch| s.row(&ch.iter().map(|i| C::A(*i)).collect::<Vec<_>>()))
}

pub fn chips(id: u16, per_row: usize, w: f32, write: bool) -> Vec<C> {
    vec![C::Chips { id, per_row, w, write }]
}

/// The machine's selector when `id` is it: its choices are the catalog's names (the control's own text can be a
/// plain knob number, as on the Machinedrum's TYPE).
fn selector_of(cx: &Cx, id: u16) -> Option<obclient::catalog::Selector> {
    let t = cx.m.machine_type(cx.track)?;
    cx.m.catalog().machine(t)?.selector.clone().filter(|s| s.id == id)
}

/// The choices of a named control: (text, first value that shows it), in value order.
pub fn names_of(cx: &Cx, id: u16) -> Vec<(String, f32)> {
    if let Some(sel) = selector_of(cx, id) {
        let first = |n: usize| (0..=127u8).find(|v| cx.m.machine_type(cx.track).and_then(|t| cx.m.catalog().selector_choice(t, *v)) == Some(n));
        return sel.choices.iter().enumerate().map(|(n, c)| (c.clone(), first(n).map_or(n as f32, f32::from))).collect();
    }
    let Some(i) = cx.info(id) else { return Vec::new() };
    let (lo, hi) = (i.min.max(0.0) as u16, i.max.clamp(0.0, 255.0) as u16);
    let mut out: Vec<(String, f32)> = Vec::new();
    for v in lo..=hi {
        let t = i.text(v as f32);
        if !t.is_empty() && out.last().map(|x| x.0 != t).unwrap_or(true) {
            out.push((t, v as f32));
        }
    }
    out
}

/// The index of the current choice in `names_of`.
fn current(cx: &Cx, id: u16, names: &[(String, f32)]) -> Option<usize> {
    if selector_of(cx, id).is_some() {
        return cx.m.selector_choice(cx.track);
    }
    let v = cx.info(id)?.value?;
    names.iter().rposition(|(_, first)| *first <= v + 0.001)
}

// ----------------------------------------------------------------------------------------------------- measuring

fn kept(cx: &Cx, spec: &Spec) -> Vec<Vec<C>> {
    spec.rows.iter().map(|r| r.iter().copied().filter(|c| cx.has_machine(c.id())).collect::<Vec<_>>()).filter(|r| !r.is_empty()).collect()
}

fn row_size(cx: &Cx, row: &[C], cell: f32) -> Vec2 {
    if let Some(C::Chips { id, per_row, w, .. }) = row.first() {
        let n = names_of(cx, *id).len().max(1);
        let cols = n.min(*per_row) as f32;
        let rows = n.div_ceil(*per_row) as f32;
        let chips = Vec2::new(cols * w + (cols - 1.0) * CHIP_GAP, rows * CHIP_H + (rows - 1.0) * CHIP_GAP);
        // cells after the chips sit beside them (SOPHIE's Tune beside its models)
        return match row.get(1..).filter(|r| !r.is_empty()) {
            Some(rest) => {
                let r = row_size(cx, rest, cell);
                Vec2::new(chips.x + GAP + r.x, chips.y.max(r.y))
            }
            None => chips,
        };
    }
    let w: f32 = row.iter().map(|c| if matches!(c, C::T(..)) { TOGGLE.x } else { cell }).sum::<f32>() + GAP * (row.len() as f32 - 1.0);
    let h = row.iter().map(|c| if matches!(c, C::T(..)) { TOGGLE.y } else { CELL.y }).fold(0.0, f32::max);
    Vec2::new(w, h)
}

/// The panel's kept rows and its size (title width included); `None` when nothing is left in it.
fn measure(cx: &Cx, spec: &Spec) -> Option<(Vec<Vec<C>>, Vec2)> {
    let rows = kept(cx, spec);
    if rows.is_empty() && spec.gfx.is_empty() {
        return None;
    }
    let sizes: Vec<Vec2> = rows.iter().map(|r| row_size(cx, r, spec.cell)).collect();
    let rw = sizes.iter().map(|s| s.x).fold(0.0, f32::max);
    let rh = sizes.iter().map(|s| s.y).sum::<f32>() + VGAP * (sizes.len() as f32 - 1.0).max(0.0);
    let gw = spec.gfx.iter().map(|g| g.size.x).sum::<f32>() + GAP * (spec.gfx.len() as f32 - 1.0).max(0.0);
    let gh = spec.gfx.iter().map(|g| g.size.y).fold(0.0, f32::max);
    let (w, h) = match (spec.gfx.is_empty(), rows.is_empty(), spec.below) {
        (true, ..) => (rw, rh),
        (_, true, _) => (gw, gh),
        (_, _, true) => (gw.max(rw), gh + VGAP + rh),
        _ => (gw + GAP + rw, gh.max(rh)),
    };
    let title_w = spec.title.chars().count() as f32 * 7.6 + 24.0;
    Some((rows, Vec2::new((w + PAD.x).max(title_w), h + PAD.y)))
}

/// One column as written in a view: each panel with its kept rows and size (the page packs the panels themselves).
struct Col {
    panels: Vec<(Spec, Vec<Vec<C>>, Vec2)>,
}

fn columns(cx: &Cx, cols: Vec<Vec<Spec>>) -> Vec<Col> {
    cols.into_iter()
        .filter_map(|c| {
            let panels: Vec<(Spec, Vec<Vec<C>>, Vec2)> = c.into_iter().filter_map(|s| measure(cx, &s).map(|(r, z)| (s, r, z))).collect();
            if panels.is_empty() {
                return None;
            }
            Some(Col { panels })
        })
        .collect()
}

/// A panel for every parameter of the machine that no panel asks for (a safety net: nothing is lost).
pub fn with_rest(cx: &Cx, mut cols: Vec<Vec<Spec>>, skip: &[u16]) -> Vec<Vec<Spec>> {
    let placed: Vec<u16> = cols.iter().flatten().flat_map(|s| s.ids()).chain(skip.iter().copied()).collect();
    let rest: Vec<u16> = cx.machine_ids().into_iter().filter(|i| !placed.contains(i)).collect();
    if !rest.is_empty() {
        cols.push(vec![auto_rows(Spec::new("Other"), &rest, 4)]);
    }
    cols
}

// ----------------------------------------------------------------------------------------------------- drawing

fn draw_chips(ui: &mut egui::Ui, cx: &mut Cx, id: u16, per_row: usize, w: f32, write: bool) {
    let names = names_of(cx, id);
    let cur = current(cx, id, &names);
    let per = per_row.max(1);
    ui.vertical(|ui| {
        ui.spacing_mut().item_spacing = Vec2::splat(CHIP_GAP);
        for (r, chunk) in names.chunks(per).enumerate() {
            ui.horizontal(|ui| {
                for (k, (text, value)) in chunk.iter().enumerate() {
                    let on = cur == Some(r * per + k);
                    let sense = if write { Sense::click() } else { Sense::hover() };
                    let (rect, resp) = ui.allocate_exact_size(Vec2::new(w, CHIP_H), sense);
                    let p = ui.painter_at(rect);
                    let hot = write && resp.hovered();
                    p.rect_filled(rect, 4.0, if on { theme::ACCENT.gamma_multiply(0.28) } else { theme::WELL });
                    p.rect_stroke(rect, 4.0, Stroke::new(1.0, if on || hot { theme::ACCENT } else { theme::LINE }), egui::StrokeKind::Inside);
                    let font = FontId::proportional(12.0);
                    p.text(rect.center(), Align2::CENTER_CENTER, crate::knob::fit(&p, text, font.clone(), w - 4.0), font, if on { theme::TEXT } else { theme::DIM });
                    if write && resp.clicked() {
                        // a selector's choice covers a range of values: its middle, so rounding cannot change the choice
                        let top = cx.info(id).map_or(127.0, |i| i.max);
                        let v = if selector_of(cx, id).is_some() { middle(&names, r * per + k, top) } else { *value };
                        cx.set(id, v);
                    }
                }
            });
        }
    });
}

/// The line of a field that shows its value.
const VALUE_H: f32 = 16.0;
const MENU_H: f32 = 340.0;

/// A choice as a knob whose value opens the list of names.
fn menu(ui: &mut egui::Ui, cx: &mut Cx, id: u16, width: f32) {
    let label = label_of(cx, id);
    let cell = ui.scope(|ui| field_w(ui, cx, id, &label, width)).response.rect;
    let line = Rect::from_min_max(egui::pos2(cell.min.x, cell.max.y - VALUE_H), cell.max);
    let resp = ui.interact(line, ui.scope_id().with(("choice", id)), Sense::click()).on_hover_cursor(egui::CursorIcon::PointingHand);
    let (at, color) = (line.right_center() - Vec2::new(5.0, 0.0), if resp.hovered() { theme::ACCENT } else { theme::DIM });
    let corner = |x: f32, y: f32| at + Vec2::new(x, y);
    ui.painter().add(egui::Shape::convex_polygon(vec![corner(-3.0, -2.0), corner(3.0, -2.0), corner(0.0, 2.5)], color, Stroke::NONE));
    egui::Popup::menu(&resp).show(|ui| {
        let names = names_of(cx, id);
        let cur = current(cx, id, &names);
        let top = cx.info(id).map_or(127.0, |i| i.max);
        egui::ScrollArea::vertical().max_height(MENU_H).show(ui, |ui| {
            for (n, (text, _)) in names.iter().enumerate() {
                if ui.selectable_label(cur == Some(n), text).clicked() {
                    cx.set(id, middle(&names, n, top));
                }
            }
        });
    });
}

/// The value in the middle of choice `n`'s part of the range 0..`top`: rounding on the way cannot change the choice.
pub(crate) fn middle(names: &[(String, f32)], n: usize, top: f32) -> f32 {
    let last = names.get(n + 1).map_or(top, |x| x.1 - 1.0);
    ((names[n].1 + last) / 2.0).floor()
}

fn draw_row(ui: &mut egui::Ui, cx: &mut Cx, row: &[C], cell: f32) {
    if let Some(C::Chips { id, per_row, w, write }) = row.first() {
        match row.get(1..).filter(|r| !r.is_empty()) {
            Some(rest) => {
                ui.horizontal_top(|ui| {
                    ui.spacing_mut().item_spacing.x = GAP;
                    ui.vertical(|ui| draw_chips(ui, cx, *id, *per_row, *w, *write));
                    draw_row(ui, cx, rest, cell);
                });
            }
            None => draw_chips(ui, cx, *id, *per_row, *w, *write),
        }
        return;
    }
    ui.horizontal(|ui| {
        for c in row {
            match *c {
                C::F(id, l) => field_w(ui, cx, id, l, cell),
                C::A(id) => {
                    let l = label_of(cx, id);
                    field_w(ui, cx, id, &l, cell)
                }
                C::Menu(id) => menu(ui, cx, id, cell),
                C::T(id, l) => toggle(ui, cx, id, l),
                C::Chips { .. } => {}
            }
        }
    });
}

fn draw_panel(ui: &mut egui::Ui, cx: &mut Cx, rect: Rect, spec: &Spec, rows: &[Vec<C>]) {
    panel_at(ui, rect, spec.title, theme::ACCENT, |ui| {
        let controls = |ui: &mut egui::Ui, cx: &mut Cx| {
            ui.vertical(|ui| {
                for r in rows {
                    draw_row(ui, cx, r, spec.cell);
                }
            });
        };
        let graphs = |ui: &mut egui::Ui, cx: &mut Cx| {
            for g in &spec.gfx {
                draw_pulled(ui, cx, g.size, g.draw, g.pull);
            }
        };
        // without a graph there is nothing to put above
        if spec.below && !spec.gfx.is_empty() {
            ui.horizontal(|ui| graphs(ui, cx));
            controls(ui, cx);
        } else {
            ui.horizontal_top(|ui| {
                graphs(ui, cx);
                controls(ui, cx);
            });
        }
    });
}

/// A view made of columns of panels.
pub struct Layout(pub fn(&Cx) -> Vec<Vec<Spec>>);

impl EngineView for Layout {
    fn kind(&self) -> Kind {
        Kind::Custom
    }

    fn height(&self, cx: &Cx, width: f32) -> f32 {
        let cols = columns(cx, (self.0)(cx));
        crate::pack::pack_shapes(&shape_sizes(&cols), width, COL_GAP).1
    }

    /// Every panel its own box, in the columns' order, in rows that fill the width, every box of a row as tall as
    /// the row; short boxes stack and a panel takes the shape that fits its row (`kitgrid.rs`; the User, 2026-12-20).
    fn synth(&self, ui: &mut egui::Ui, cx: &mut Cx) {
        let cols = columns(cx, (self.0)(cx));
        let width = ui.available_width();
        let (spots, total, picks) = crate::pack::pack_shapes(&shape_sizes(&cols), width, COL_GAP);
        let (area, _) = ui.allocate_exact_size(Vec2::new(width, total), Sense::hover());
        for (n, ((spec, rows, _), s)) in cols.iter().flat_map(|c| c.panels.iter()).zip(&spots).enumerate() {
            let rect = Rect::from_min_size(area.min + Vec2::new(s.x, s.y), Vec2::new(s.w, s.h));
            match grids(spec, rows).get(picks[n]) {
                Some(g) => draw_grid(ui, cx, rect, spec, rows, g),
                None => draw_panel(ui, cx, rect, spec, rows),
            }
        }
    }
}

/// A panel's grid shapes, or none when it keeps its own rows.
fn grids(spec: &Spec, rows: &[Vec<C>]) -> Vec<super::kitgrid::Grid> {
    if super::kitgrid::eligible(spec, rows) { super::kitgrid::shapes(spec, rows) } else { Vec::new() }
}

/// Each panel's shapes as `(width, height)`, its natural one first.
fn shape_sizes(cols: &[Col]) -> Vec<Vec<(f32, f32)>> {
    cols.iter()
        .flat_map(|c| c.panels.iter())
        .map(|(spec, rows, size)| {
            let g = grids(spec, rows);
            if g.is_empty() { vec![(size.x, size.y)] } else { g.iter().map(|g| (g.size.x, g.size.y)).collect() }
        })
        .collect()
}

/// A panel drawn as a grid: the picture in its block of slots, the knobs in the others, in reading order.
fn draw_grid(ui: &mut egui::Ui, cx: &mut Cx, rect: Rect, spec: &Spec, rows: &[Vec<C>], g: &super::kitgrid::Grid) {
    let controls: Vec<C> = rows.iter().flatten().copied().collect();
    let (picture, cells) = super::kitgrid::slots(spec, g, controls.len());
    let origin = rect.min + Vec2::new(PAD.x / 2.0, PAD.y - 6.0);
    panel_at(ui, rect, spec.title, theme::ACCENT, |_| {});
    if let (Some(r), Some(gfx)) = (picture, spec.gfx.first()) {
        let r = r.translate(origin.to_vec2());
        ui.scope_builder(egui::UiBuilder::new().max_rect(r), |ui| draw_pulled(ui, cx, r.size(), gfx.draw, gfx.pull));
    }
    for (c, r) in controls.iter().zip(&cells) {
        let r = r.translate(origin.to_vec2());
        ui.scope_builder(egui::UiBuilder::new().max_rect(r), |ui| match *c {
            C::F(id, l) => field_w(ui, cx, id, l, spec.cell),
            C::A(id) => {
                let l = label_of(cx, id);
                field_w(ui, cx, id, &l, spec.cell)
            }
            C::Menu(id) => menu(ui, cx, id, spec.cell),
            C::T(..) | C::Chips { .. } => {}
        });
    }
    ui.advance_cursor_after_rect(rect);
}


#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_choice_is_written_in_the_middle_of_its_part() {
        let names: Vec<(String, f32)> = [0.0, 22.0, 43.0].iter().map(|v| (v.to_string(), *v)).collect();
        assert_eq!((middle(&names, 0, 127.0), middle(&names, 1, 127.0), middle(&names, 2, 127.0)), (10.0, 32.0, 85.0));
    }
}

/// The ids of the track's machine that no panel of `cols` asks for (for the tests).
#[cfg(test)]
pub fn unplaced(cx: &Cx, cols: &[Vec<Spec>]) -> Vec<u16> {
    let placed: Vec<u16> = cols.iter().flatten().flat_map(|s| s.ids()).collect();
    cx.machine_ids().into_iter().filter(|i| !placed.contains(i)).collect()
}
