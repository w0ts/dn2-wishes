// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! ROUTES: the track's modulation matrix as an editable table (the User, 2026-12-20: "make it nicer, so that we can
//! edit, add, remove"). One row per route: its source, a destination that can be picked again, an amount bar to drag,
//! mute and remove; a last row adds a route. Every change goes out as MATRIX EDIT (command 88) edits.

use crate::matrix::{depth_of, Source, NEW_DEPTH};
use crate::matrix_ui::{depth_shown, MatrixCx, MatrixEdit, READ_ONLY_WHY};
use crate::theme;
use egui::{Align2, FontId, Rect, RichText, Sense, Stroke, Vec2};

const BAR_W: f32 = 150.0;
const ROW_H: f32 = 22.0;

/// The table; returns the edits made this frame (a new destination is a REMOVE then an ADD).
pub fn routes_table(ui: &mut egui::Ui, cx: &MatrixCx) -> Vec<MatrixEdit> {
    let mut out = Vec::new();
    counts(ui, cx);
    if !cx.matrix.record {
        ui.label(RichText::new("only LFO1-3's DESTs known (no wishes record)").size(11.0).color(theme::WARN));
    }
    ui.add_space(4.0);
    // the destination takes what the other columns leave
    let dest_w = (ui.available_width() - 54.0 - BAR_W - 62.0 - 68.0 - 4.0 * 12.0 - 12.0).clamp(140.0, 340.0);
    egui::Grid::new(("route_table", cx.track)).striped(true).num_columns(5).spacing([12.0, 4.0]).min_row_height(ROW_H).show(ui, |ui| {
        for h in ["SOURCE", "DESTINATION", "AMOUNT", "", ""] {
            ui.label(RichText::new(h).size(11.0).color(theme::DIM));
        }
        ui.end_row();
        for r in &cx.matrix.rows {
            let (t, s, d) = (cx.track, r.source, r.dest);
            let why = [(r.origin == crate::matrix::Origin::First, "the LFO's stock DEST/DEP"), (r.muted, "muted"), (!r.heard, "kept but not heard (past what the frame plays)")].iter().filter(|x| x.0).map(|x| x.1).collect::<Vec<_>>().join(", ");
            source_pill(ui, cx.label(s), s.color(), !r.muted && r.heard).on_hover_text(if why.is_empty() { "playing" } else { &why });
            if let Some(nd) = dest_pick(ui, cx, s, Some(d), dest_w, egui::Id::unique(("route_dest", t, s.byte(), d))) {
                out.push(MatrixEdit::Remove { track: t, source: s, dest: d });
                out.push(MatrixEdit::Add { track: t, source: s, dest: nd, depth: r.depth });
            }
            let key = egui::Id::unique(("route_amount", t, s.byte(), d));
            if let Some(depth) = amount_bar(ui, key, r.depth, s.color(), cx.writable) {
                out.push(MatrixEdit::Depth { track: t, source: s, dest: d, depth });
            }
            let mute = ui.add_enabled(cx.writable, egui::Button::new(if r.muted { "Unmute" } else { "Mute" }).small().selected(r.muted)).on_disabled_hover_text(READ_ONLY_WHY);
            if mute.clicked() {
                out.push(MatrixEdit::Mute { track: t, source: s, dest: d, on: !r.muted });
            }
            let remove = ui.add_enabled(cx.writable, egui::Button::new("Remove").small()).on_disabled_hover_text(READ_ONLY_WHY);
            if remove.clicked() {
                out.push(MatrixEdit::Remove { track: t, source: s, dest: d });
            }
            ui.end_row();
        }
        out.extend(add_row(ui, cx, dest_w));
    });
    out
}

/// The sources' route counts, in their colours: LFO1-3 share one pool.
fn counts(ui: &mut egui::Ui, cx: &MatrixCx) {
    ui.horizontal(|ui| {
        ui.spacing_mut().item_spacing.x = 14.0;
        for (name, s) in [("LFO1-3", Source::Lfo1), (cx.label(Source::Env1), Source::Env1), (cx.label(Source::Env2), Source::Env2)] {
            ui.label(RichText::new(format!("{name}  {}/{}", cx.matrix.used(s), s.cap())).size(12.0).color(s.color()));
        }
    });
}

fn source_pill(ui: &mut egui::Ui, label: &str, color: egui::Color32, live: bool) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(54.0, ROW_H - 4.0), Sense::hover());
    let col = if live { color } else { theme::DIM };
    ui.painter().rect_filled(rect, 9.0, col.gamma_multiply(0.18));
    ui.painter().rect_stroke(rect, 9.0, Stroke::new(1.0, col), egui::StrokeKind::Inside);
    ui.painter().text(rect.center(), Align2::CENTER_CENTER, label, FontId::proportional(12.0), col);
    resp
}

/// A destination button; its list offers what the source may still route to (and the current one). Typing filters it.
fn dest_pick(ui: &mut egui::Ui, cx: &MatrixCx, s: Source, cur: Option<u8>, dest_w: f32, id: egui::Id) -> Option<u8> {
    let text = cur.map_or("pick a destination".to_string(), |d| (cx.name)(d));
    let resp = ui.add_enabled(cx.writable, egui::Button::new("").min_size(Vec2::new(dest_w, ROW_H - 4.0))).on_disabled_hover_text(READ_ONLY_WHY);
    resp.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Button, cx.writable, &text));
    let tc = if cur.is_none() || !cx.writable { theme::DIM } else { theme::TEXT };
    let font = FontId::proportional(13.0);
    let shown = crate::knob::fit(ui.painter(), &text, font.clone(), dest_w - 28.0);
    ui.painter().text(egui::pos2(resp.rect.min.x + 8.0, resp.rect.center().y), Align2::LEFT_CENTER, shown, font, tc);
    let c = egui::pos2(resp.rect.max.x - 10.0, resp.rect.center().y);
    let tri = vec![c + Vec2::new(-4.0, -2.0), c + Vec2::new(4.0, -2.0), c + Vec2::new(0.0, 3.0)];
    ui.painter().add(egui::Shape::convex_polygon(tri, if cx.writable { theme::DIM } else { theme::LINE }, Stroke::NONE));
    let mut picked = None;
    egui::Popup::menu(&resp).id(id).close_behavior(egui::PopupCloseBehavior::CloseOnClickOutside).show(|ui| {
        let fkey = id.with("filter");
        let mut filter: String = ui.data(|d| d.get_temp(fkey)).unwrap_or_default();
        ui.add(egui::TextEdit::singleline(&mut filter).hint_text("search").desired_width(dest_w));
        ui.data_mut(|d| d.insert_temp(fkey, filter.clone()));
        let f = filter.to_lowercase();
        egui::ScrollArea::vertical().max_height(320.0).show(ui, |ui| {
            for c in 1..=255u8 {
                if Some(c) != cur && cx.matrix.check_add(s, c).is_err() {
                    continue;
                }
                let n = (cx.name)(c);
                if !f.is_empty() && !n.to_lowercase().contains(&f) {
                    continue;
                }
                if ui.selectable_label(Some(c) == cur, n).clicked() {
                    picked = Some(c);
                    ui.close();
                }
            }
        });
    });
    picked.filter(|p| Some(*p) != cur)
}

/// The amount, -64..+63, as a bar from the middle in the source's colour: drag sideways, double-click = 0 is refused
/// (0 removes a route), so it goes back to the depth it had. Gives the depth when a drag ends.
fn amount_bar(ui: &mut egui::Ui, key: egui::Id, depth: u16, color: egui::Color32, writable: bool) -> Option<u16> {
    let (rect, resp) = ui.allocate_exact_size(Vec2::new(BAR_W, ROW_H - 4.0), if writable { Sense::drag() } else { Sense::hover() });
    let held: Option<f32> = ui.data(|d| d.get_temp(key));
    let mut v = held.unwrap_or(depth_shown(depth) as f32);
    if resp.dragged() {
        let fine = if ui.input(|i| i.modifiers.shift) { 0.1 } else { 1.0 };
        v = (v + resp.drag_delta().x * 127.0 / BAR_W * fine).clamp(-64.0, 63.0);
        ui.data_mut(|d| d.insert_temp(key, v));
    }
    paint_bar(ui, rect, v, color, writable, resp.hovered() || resp.dragged());
    let resp = resp.on_hover_text(if writable { "amount: drag sideways (shift = fine)" } else { READ_ONLY_WHY });
    if resp.drag_stopped() {
        ui.data_mut(|d| d.remove::<f32>(key));
        let n = v.round() as i32;
        return (n != depth_shown(depth) && n != 0).then(|| depth_of(n));
    }
    None
}

fn paint_bar(ui: &egui::Ui, rect: Rect, v: f32, color: egui::Color32, writable: bool, hot: bool) {
    let p = ui.painter();
    p.rect_filled(rect, 4.0, if hot { theme::CARD } else { theme::WELL });
    let mid = rect.center().x;
    let x = mid + v / 64.0 * rect.width() / 2.0;
    let fill = Rect::from_x_y_ranges(mid.min(x)..=mid.max(x), rect.y_range().shrink(3.0));
    p.rect_filled(fill, 2.0, if writable { color.gamma_multiply(0.75) } else { theme::DIM.gamma_multiply(0.6) });
    p.line_segment([egui::pos2(mid, rect.min.y + 2.0), egui::pos2(mid, rect.max.y - 2.0)], Stroke::new(1.0, theme::LINE));
    p.text(rect.center(), Align2::CENTER_CENTER, format!("{:+}", v.round() as i32), FontId::monospace(12.0), theme::TEXT);
}

/// The last row: a source, a destination, an amount, then ADD.
fn add_row(ui: &mut egui::Ui, cx: &MatrixCx, dest_w: f32) -> Option<MatrixEdit> {
    let key = egui::Id::unique(("route_add", cx.track));
    let (mut sb, mut dest, mut amount): (u8, Option<u8>, f32) = ui.data(|d| d.get_temp(key)).unwrap_or((0, None, depth_shown(NEW_DEPTH) as f32));
    let s = Source::from_byte(sb).unwrap_or(Source::Lfo1);
    let mut out = None;
    let btn = egui::Button::new(RichText::new(cx.label(s)).color(s.color())).min_size(Vec2::new(54.0, ROW_H - 4.0));
    let resp = ui.add_enabled(cx.writable, btn).on_hover_text("the new route's source").on_disabled_hover_text(READ_ONLY_WHY);
    egui::Popup::menu(&resp).show(|ui| {
        for x in Source::ALL {
            if ui.selectable_label(x == s, RichText::new(cx.label(x)).color(x.color())).clicked() {
                sb = x.byte();
                ui.close();
            }
        }
    });
    let s = Source::from_byte(sb).unwrap_or(Source::Lfo1);
    let full = cx.matrix.used(s) >= s.cap();
    if let Some(d) = dest_pick(ui, cx, s, dest, dest_w, key.with("dest")) {
        dest = Some(d);
    }
    let dest = dest.filter(|d| cx.matrix.check_add(s, *d).is_ok());
    if let Some(d) = amount_bar(ui, key.with("amount"), depth_of(amount.round() as i32), s.color(), cx.writable) {
        amount = depth_shown(d) as f32;
    }
    let ok = cx.writable && dest.is_some() && !full;
    let why = if full { "this source has no route left" } else { "pick a destination first" };
    if ui.add_enabled(ok, egui::Button::new(RichText::new("+ Add route").strong())).on_disabled_hover_text(why).clicked() {
        out = dest.map(|d| MatrixEdit::Add { track: cx.track, source: s, dest: d, depth: depth_of(amount.round() as i32) });
    }
    let dest = if out.is_some() { None } else { dest };
    ui.data_mut(|d| d.insert_temp(key, (sb, dest, amount)));
    ui.end_row();
    out
}
