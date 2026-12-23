// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The matrix's egui pieces: a modulator's output port (drag it onto a knob), a knob's right-click menu, a knob's
//! route badge, and the ROUTES table. Each returns what the user asked for as a [`MatrixEdit`]; nothing here sends
//! anything (the app sends the edits with MATRIX EDIT, command 88). While `MatrixCx::writable` is false, every
//! edit item is shown disabled with [`READ_ONLY_WHY`] and no edit is returned.

use crate::matrix::{depth_text, Origin, RouteRow, Source, TrackMatrix, NEW_DEPTH};
use crate::theme;
use egui::{self, Align2, Color32, FontId, Pos2, Rect, Response, Sense, Stroke, Vec2};

/// The tooltip of every disabled edit item.
pub const READ_ONLY_WHY: &str = "needs Wishes 2.0 on the DN2 (MATRIX EDIT, command 88)";
/// The same as a line of text, where a menu or the table has room.
pub const READ_ONLY_NOTE: &str = "Route edits need Wishes 2.0 on the DN2 (MATRIX EDIT, command 88); edit them on the DN2 until then.";

/// The drag payload: a modulator's output on a track.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct PortDrag {
    pub track: u8,
    pub source: Source,
}

/// A route edit the user asked for (sent by the app as a MATRIX EDIT, never from here).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum MatrixEdit {
    Add { track: u8, source: Source, dest: u8, depth: u16 },
    Mute { track: u8, source: Source, dest: u8, on: bool },
    Depth { track: u8, source: Source, dest: u8, depth: u16 },
    Remove { track: u8, source: Source, dest: u8 },
}

impl MatrixEdit {
    pub fn track(self) -> u8 {
        match self {
            MatrixEdit::Add { track, .. } | MatrixEdit::Mute { track, .. } | MatrixEdit::Depth { track, .. } | MatrixEdit::Remove { track, .. } => track,
        }
    }

    /// The edit that takes this one back, from the routes the DN2 listed before it (`None`: not known, e.g. a route
    /// removed that the list did not show).
    pub fn inverse(self, list: Option<&wishmidi::mxedit::MxList>) -> Option<MatrixEdit> {
        let was = |source: Source, dest: u8| list.and_then(|l| l.routes.iter().find(|r| r.src == source.byte() && r.dest == dest)).copied();
        Some(match self {
            MatrixEdit::Add { track, source, dest, .. } => MatrixEdit::Remove { track, source, dest },
            MatrixEdit::Remove { track, source, dest } => MatrixEdit::Add { track, source, dest, depth: was(source, dest)?.depth },
            MatrixEdit::Depth { track, source, dest, .. } => MatrixEdit::Depth { track, source, dest, depth: was(source, dest)?.depth },
            MatrixEdit::Mute { track, source, dest, .. } => MatrixEdit::Mute { track, source, dest, on: was(source, dest)?.muted },
        })
    }

    /// A few words for the undo arrows.
    pub fn verb(self) -> &'static str {
        match self {
            MatrixEdit::Add { .. } => "route added",
            MatrixEdit::Remove { .. } => "route removed",
            MatrixEdit::Depth { .. } => "route amount",
            MatrixEdit::Mute { .. } => "route mute",
        }
    }

    /// The command-88 edit that does it.
    pub fn wire(self) -> wishmidi::mxedit::MxEdit {
        use wishmidi::mxedit::MxEdit;
        match self {
            MatrixEdit::Add { source, dest, depth, .. } => MxEdit::Add { src: source.byte(), dest, depth },
            MatrixEdit::Mute { source, dest, on, .. } => MxEdit::Mute { src: source.byte(), dest, on },
            MatrixEdit::Depth { source, dest, depth, .. } => MxEdit::Depth { src: source.byte(), dest, depth },
            MatrixEdit::Remove { source, dest, .. } => MxEdit::Remove { src: source.byte(), dest },
        }
    }
}

pub struct MatrixCx<'a> {
    pub track: u8,
    pub matrix: &'a TrackMatrix,
    /// A destination code's name for this track (`matrix::dest_name` with the track's machine).
    pub name: &'a dyn Fn(u8) -> String,
    pub writable: bool,
}

impl MatrixCx<'_> {
    pub(crate) fn label(&self, s: Source) -> &'static str {
        s.label(self.matrix.env4)
    }

    fn count(&self, s: Source) -> String {
        format!("{}/{}", self.matrix.used(s), s.cap())
    }

    fn row_text(&self, r: &RouteRow, with_dest: bool) -> String {
        let who = if with_dest { (self.name)(r.dest) } else { self.label(r.source).to_string() };
        let state = [(r.origin == Origin::First, "DEST"), (r.muted, "MUTE"), (!r.heard, "SILENT")]
            .iter()
            .filter(|(on, _)| *on)
            .map(|(_, t)| *t)
            .collect::<Vec<_>>()
            .join(" ");
        format!("{who}  {}  {state}", depth_text(r.depth)).trim_end().to_string()
    }
}

/// A modulator's output port for its tab (LFO1-3, ENV1, ENV2): a jack and its count of routes ("3/11"). Writable: drag it onto
/// a knob ([`knob_drop`]). Its hover lists the source's routes.
/// Returns a route edit picked in the source's routes list (a click on the jack opens it).
pub fn source_port(ui: &mut egui::Ui, cx: &MatrixCx, source: Source) -> Option<MatrixEdit> {
    let id = egui::Id::unique(("matrix_port", cx.track, source.byte()));
    let draw = |ui: &mut egui::Ui| port_body(ui, cx, source);
    let resp = if cx.writable { ui.dnd_drag_source(id, PortDrag { track: cx.track, source }, draw).response } else { draw(ui) };
    // a click (no drag) on the jack: the source's routes, as the DN2's matrix page shows them
    let click = ui.interact(resp.rect, id.with("routes"), Sense::click()).on_hover_cursor(egui::CursorIcon::PointingHand);
    let mut tip = format!("{} OUT {}: click for its routes", cx.label(source), cx.count(source));
    tip.push_str(if cx.writable { ", drag onto a parameter to route it" } else { "\n" });
    if !cx.writable {
        tip.push_str(READ_ONLY_WHY);
    }
    let click = click.on_hover_text(tip);
    let mut out = None;
    egui::Popup::menu(&click).close_behavior(egui::PopupCloseBehavior::CloseOnClickOutside).show(|ui| {
        ui.label(egui::RichText::new(format!("{} OUT  {}", cx.label(source), cx.count(source))).strong().color(source.color()));
        let rows = cx.matrix.from_source(source);
        if rows.is_empty() {
            ui.label(egui::RichText::new("no routes: drag the jack onto a parameter").color(theme::DIM));
        }
        for r in rows {
            ui.horizontal(|ui| {
                ui.label(cx.row_text(r, true));
                out = out.or(edit_buttons(ui, cx, r));
            });
        }
        if !cx.writable {
            ui.label(egui::RichText::new(READ_ONLY_NOTE).size(11.0).color(theme::DIM));
        }
    });
    out
}

fn port_body(ui: &mut egui::Ui, cx: &MatrixCx, source: Source) -> Response {
    // the jack and the count only: the colour says whose it is (the User, 2026-12-20: "remove the text from the
    // modulation buttons"); the name stays in the hover and the accessible label
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(64.0, 24.0), Sense::hover());
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 12.0, theme::CARD);
    let col = source.color();
    p.rect_stroke(rect, 12.0, Stroke::new(1.0, col), egui::StrokeKind::Inside);
    let jack = Pos2::new(rect.min.x + 12.0, rect.center().y);
    p.circle_filled(jack, 6.0, theme::WELL);
    p.circle_stroke(jack, 6.0, Stroke::new(1.5, col));
    p.circle_filled(jack, 2.0, if cx.matrix.from_source(source).is_empty() { theme::DIM } else { col });
    let f = FontId::proportional(11.5);
    p.text(Pos2::new(rect.max.x - 8.0, rect.center().y), Align2::RIGHT_CENTER, cx.count(source), f, theme::DIM);
    let label = format!("{} OUT {}", cx.label(source), cx.count(source));
    resp.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Label, true, label.clone()));
    resp
}

/// Call with a knob's response: lights the knob while a port is dragged over it (accent: the firmware would take
/// it, warn: it would refuse, with why) and returns an Add on release.
pub fn knob_drop(ui: &egui::Ui, resp: &Response, cx: &MatrixCx, dest: u8) -> Option<MatrixEdit> {
    let hover = resp.dnd_hover_payload::<PortDrag>()?;
    let ok = hover.track == cx.track && cx.writable && cx.matrix.check_add(hover.source, dest).is_ok();
    let color = if ok { theme::ACCENT } else { theme::WARN };
    ui.painter().rect_stroke(resp.rect.expand(2.0), 6.0, Stroke::new(2.0, color), egui::StrokeKind::Outside);
    let why = match cx.matrix.check_add(hover.source, dest) {
        _ if hover.track != cx.track => "another track's modulator",
        _ if !cx.writable => "read only",
        Err(e) => e.text(),
        Ok(Origin::First) => "as its DEST",
        Ok(Origin::Record) => "a matrix route",
    };
    let at = resp.rect.center_bottom() + Vec2::new(0.0, 10.0);
    ui.painter().text(at, Align2::CENTER_TOP, format!("{} -> {}: {why}", cx.label(hover.source), (cx.name)(dest)), FontId::proportional(11.0), color);
    let dropped = resp.dnd_release_payload::<PortDrag>()?;
    ok.then_some(MatrixEdit::Add { track: cx.track, source: dropped.source, dest, depth: NEW_DEPTH })
}

/// A knob's right-click menu: `lead` first (the caller's own items, e.g. "Type a value..."), then "Modulate by" > the
/// sources and the knob's routes (depth, mute, remove).
pub fn knob_menu(resp: &Response, cx: &MatrixCx, dest: u8, lead: impl FnOnce(&mut egui::Ui)) -> Option<MatrixEdit> {
    let mut out = None;
    resp.context_menu(|ui| {
        lead(ui);
        out = menu_body(ui, cx, dest);
    });
    out
}

/// What an edit asks, in words (for the status line while nothing can send it).
pub fn describe(e: &MatrixEdit, cx: &MatrixCx) -> String {
    match *e {
        MatrixEdit::Add { source, dest, depth, .. } => format!("route {} -> {} at {}", cx.label(source), (cx.name)(dest), depth_text(depth)),
        MatrixEdit::Mute { source, dest, on, .. } => format!("{} {} -> {}", if on { "mute" } else { "unmute" }, cx.label(source), (cx.name)(dest)),
        MatrixEdit::Depth { source, dest, depth, .. } => format!("depth {} -> {} to {}", cx.label(source), (cx.name)(dest), depth_text(depth)),
        MatrixEdit::Remove { source, dest, .. } => format!("remove {} -> {}", cx.label(source), (cx.name)(dest)),
    }
}

/// The menu's contents (public for the offscreen test and for a caller with its own menu).
pub fn menu_body(ui: &mut egui::Ui, cx: &MatrixCx, dest: u8) -> Option<MatrixEdit> {
    let mut out = None;
    ui.label(egui::RichText::new((cx.name)(dest)).strong().color(theme::MODC));
    let rows = cx.matrix.into_dest(dest);
    if rows.is_empty() {
        ui.label(egui::RichText::new("no routes").color(theme::DIM));
    }
    for r in rows {
        ui.horizontal(|ui| {
            ui.label(cx.row_text(r, false));
            out = out.or(edit_buttons(ui, cx, r));
        });
    }
    ui.separator();
    ui.menu_button("Modulate by", |ui| {
        for s in Source::ALL {
            let check = cx.matrix.check_add(s, dest);
            let text = format!("{}  ({})", cx.label(s), cx.count(s));
            let b = ui.add_enabled(cx.writable && check.is_ok(), egui::Button::new(text));
            let why = if cx.writable { check.err().map(|e| e.text()).unwrap_or("") } else { READ_ONLY_WHY };
            if b.on_disabled_hover_text(why).clicked() {
                out = Some(MatrixEdit::Add { track: cx.track, source: s, dest, depth: NEW_DEPTH });
                ui.close();
            }
        }
    });
    if !cx.writable {
        ui.label(egui::RichText::new(READ_ONLY_NOTE).size(11.0).color(theme::DIM));
    }
    out
}

/// A route's depth as a value dragged sideways (-64..+63); sent once, when the drag ends or a typed value is entered
/// (each edit makes the DN2 apply it and the app LIST it again).
fn depth_drag(ui: &mut egui::Ui, cx: &MatrixCx, r: &RouteRow) -> Option<MatrixEdit> {
    let id = egui::Id::unique(("route_depth", cx.track, r.source.byte(), r.dest));
    let shown_now = (i32::from(r.depth) - i32::from(crate::matrix::NONE)) / 0x100;
    let held: Option<i32> = ui.ctx().data(|d| d.get_temp(id));
    let mut v = held.unwrap_or(shown_now);
    let resp = ui
        .add_enabled(cx.writable, egui::DragValue::new(&mut v).range(-64..=63).speed(0.3).custom_formatter(|n, _| format!("{:+}", n as i32)))
        .on_hover_text("depth: drag sideways or double-click to type; 0 removes the route")
        .on_disabled_hover_text(READ_ONLY_WHY);
    if resp.dragged() || resp.has_focus() {
        ui.ctx().data_mut(|d| d.insert_temp(id, v));
        return None;
    }
    let done = held.is_some();
    ui.ctx().data_mut(|d| d.remove::<i32>(id));
    (done && v != shown_now).then(|| MatrixEdit::Depth { track: cx.track, source: r.source, dest: r.dest, depth: crate::matrix::depth_of(v) })
}

fn edit_buttons(ui: &mut egui::Ui, cx: &MatrixCx, r: &RouteRow) -> Option<MatrixEdit> {
    let (t, s, d) = (cx.track, r.source, r.dest);
    if let Some(e) = depth_drag(ui, cx, r) {
        return Some(e);
    }
    let mute = ui.add_enabled(cx.writable, egui::Button::new(if r.muted { "Unmute" } else { "Mute" }).small()).on_disabled_hover_text(READ_ONLY_WHY);
    let remove = ui.add_enabled(cx.writable, egui::Button::new("Remove").small()).on_disabled_hover_text(READ_ONLY_WHY);
    if mute.clicked() {
        Some(MatrixEdit::Mute { track: t, source: s, dest: d, on: !r.muted })
    } else if remove.clicked() {
        Some(MatrixEdit::Remove { track: t, source: s, dest: d })
    } else {
        None
    }
}

/// The routes into a knob as arcs outside its ring, one per route in its source's colour (dim when muted or not
/// heard): each spans the route's depth from the knob's value `at` (0..1 of the sweep), as far as the depth reaches
/// (+-64 = half the sweep). `held`: a depth being dragged for route `held.0` (shown instead of the route's).
pub fn route_arcs(painter: &egui::Painter, c: Pos2, r: f32, at: f32, cx: &MatrixCx, dest: u8, held: Option<(usize, u16)>) {
    for (k, row) in cx.matrix.into_dest(dest).iter().enumerate().take(3) {
        let depth = held.filter(|h| h.0 == k).map_or(row.depth, |h| h.1);
        let span = depth_shown(depth) as f32 / 128.0;
        let (a, b) = ((at).clamp(0.0, 1.0), (at + span).clamp(0.0, 1.0));
        let color = if row.muted || !row.heard { theme::DIM.gamma_multiply(0.6) } else { row.source.color() };
        let rr = r + 3.0 + 3.0 * k as f32;
        let (from, to) = (crate::widgets::ARC_START + crate::widgets::ARC_SWEEP * a.min(b), crate::widgets::ARC_START + crate::widgets::ARC_SWEEP * a.max(b));
        if to - from > 0.01 {
            painter.add(egui::Shape::line(crate::widgets::arc_points(c, rr, from, to), Stroke::new(2.0, color)));
        } else {
            painter.circle_filled(c + Vec2::angled(from) * rr, 1.5, color);
        }
    }
}

/// A depth word as the DN2 shows it: -64..+63.
pub fn depth_shown(depth: u16) -> i32 {
    (i32::from(depth) - i32::from(crate::matrix::NONE)) / 0x100
}

/// The badge of a knob with routes: a dot at `rect`'s top right (dim when every route into it is muted or silent),
/// with the count when more than one.
pub fn route_badge(painter: &egui::Painter, rect: Rect, cx: &MatrixCx, dest: u8) {
    let rows = cx.matrix.into_dest(dest);
    if rows.is_empty() {
        return;
    }
    let live = rows.iter().find(|r| !r.muted && r.heard);
    let c = Pos2::new(rect.max.x - 6.0, rect.min.y + 6.0);
    let color: Color32 = live.map_or(theme::DIM, |r| r.source.color());
    painter.circle_filled(c, 5.0, color);
    if rows.len() > 1 {
        painter.text(c, Align2::CENTER_CENTER, rows.len().to_string(), FontId::proportional(8.5), theme::WELL);
    }
}

/// The ROUTES tab: the counts, then every route of the track (source, destination, depth, state) with Mute / Remove.
pub use crate::route_table::routes_table;

#[cfg(test)]
mod tests {
    use super::*;
    use crate::matrix::KitSide;
    use egui_kittest::kittest::Queryable;
    use egui_kittest::Harness;
    use obclient::Link;

    fn matrix() -> TrackMatrix {
        let tlv = |t: u16, v: &[u8]| [&t.to_be_bytes()[..], &(v.len() as u16).to_be_bytes()[..], v].concat();
        let rec = tlv(obclient::wishes::WT_MX_ROUTES, &[4, 40, 0x48, 0, 0x80, 67, 0x30, 0]);
        let d = wishmidi::record::decode(Link { version: 1, h0: 1, h1: 2, len: 0 }, &rec);
        TrackMatrix::build(Some(&d), KitSide { lfo_dest: [40 << 8, 0, 0], lfo_dep: [0x5000, 0x4000, 0x4000] })
    }

    fn name(code: u8) -> String {
        match code {
            40 => "FM Drum Tune".into(),
            67 => "Filter Frequency".into(),
            c => format!("slot {c}"),
        }
    }

    fn draw(ui: &mut egui::Ui, m: &TrackMatrix, writable: bool) {
        let cx = MatrixCx { track: 2, matrix: m, name: &name, writable };
        ui.horizontal(|ui| {
            for s in Source::ALL {
                let _ = source_port(ui, &cx, s);
            }
        });
        let (rect, _) = ui.allocate_exact_size(Vec2::new(68.0, 48.0), Sense::click());
        route_badge(ui.painter(), rect, &cx, 40);
        menu_body(ui, &cx, 40);
        let _ = routes_table(ui, &cx);
    }

    #[test]
    fn the_pieces_draw_offscreen_and_show_the_routes() {
        let m = matrix();
        let mut h = Harness::builder().with_size(Vec2::new(720.0, 520.0)).build_ui(|ui| draw(ui, &m, false));
        h.run();
        for text in ["LFO1 OUT", "ENV2 OUT", "DESTINATION", "Filter Frequency", "Modulate by"] {
            assert!(h.query_all_by_label_contains(text).next().is_some(), "{text}");
        }
        assert!(h.query_by_label("LFO1  +16  DEST").is_some(), "the first route in the knob's menu");
        assert!(h.query_by_label("ENV2  +8").is_some());
        assert_eq!(h.query_all_by_label("Mute").count() + h.query_all_by_label("Unmute").count(), 5, "menu 2 + table 3");
        assert!(h.query_all_by_label(READ_ONLY_NOTE).next().is_some());
        if let Ok(dir) = std::env::var("DN2APP_MATRIX_PNG") {
            let img = h.render().expect("offscreen render");
            img.save(format!("{dir}/matrix_pieces.png")).expect("png");
        }
    }

    #[test]
    fn read_only_returns_no_edit_and_writable_offers_the_checked_sources() {
        let m = matrix();
        let mut got = None;
        let mut h = Harness::builder().with_size(Vec2::new(720.0, 520.0)).build_ui(|ui| {
            let cx = MatrixCx { track: 2, matrix: &m, name: &name, writable: false };
            got = got.or(routes_table(ui, &cx).first().copied());
        });
        h.run();
        for b in h.query_all_by_label("Remove") {
            b.click();
        }
        h.run();
        drop(h);
        assert_eq!(got, None, "read only: no edit");
        let mut got = None;
        let mut h = Harness::builder().with_size(Vec2::new(720.0, 520.0)).build_ui(|ui| {
            let cx = MatrixCx { track: 2, matrix: &m, name: &name, writable: true };
            got = got.or(routes_table(ui, &cx).first().copied());
        });
        h.run();
        h.query_all_by_label("Remove").next().expect("a Remove button").click();
        h.run();
        drop(h);
        assert_eq!(got, Some(MatrixEdit::Remove { track: 2, source: Source::Lfo1, dest: 40 }));
    }
}
