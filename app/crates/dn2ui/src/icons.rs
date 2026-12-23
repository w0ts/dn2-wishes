// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Icons drawn with the painter: the app's fonts (Ubuntu Light and egui's few icons) have no gear or pencil glyph.

use egui::{self, Color32, Pos2, Rect, Sense, Shape, Stroke, Vec2};
use std::f32::consts::TAU;

/// A gear: a ring with eight teeth and a hole, inside `r`.
pub fn gear(p: &egui::Painter, r: Rect, color: Color32) {
    let c = r.center();
    let outer = r.width().min(r.height()) / 2.0;
    let body = outer * 0.68;
    for k in 0..8 {
        let a = k as f32 * TAU / 8.0;
        let dir = Vec2::new(a.cos(), a.sin());
        p.line_segment([c + dir * (body - 1.0), c + dir * outer], Stroke::new(outer * 0.32, color));
    }
    p.circle_stroke(c, body - outer * 0.14, Stroke::new(outer * 0.3, color));
}

/// A pencil from the lower left (its tip) to the upper right, inside `r`.
pub fn pencil(p: &egui::Painter, r: Rect, color: Color32) {
    let s = r.width().min(r.height());
    let tip = Pos2::new(r.left() + s * 0.12, r.bottom() - s * 0.12);
    let end = Pos2::new(r.right() - s * 0.12, r.top() + s * 0.12);
    let along = (end - tip).normalized();
    let side = Vec2::new(-along.y, along.x) * s * 0.11;
    let nib = tip + along * s * 0.24;
    p.add(Shape::convex_polygon(vec![nib + side, nib - side, end - side, end + side], color, Stroke::NONE));
    p.add(Shape::convex_polygon(vec![tip, nib - side, nib + side], color, Stroke::NONE));
}

/// An arrow that bends back to the left (undo), inside `r`.
pub fn undo(p: &egui::Painter, r: Rect, color: Color32) {
    bent_arrow(p, r, color, 1.0);
}

/// The same to the right (redo).
pub fn redo(p: &egui::Painter, r: Rect, color: Color32) {
    bent_arrow(p, r, color, -1.0);
}

fn bent_arrow(p: &egui::Painter, r: Rect, color: Color32, dir: f32) {
    let s = r.width().min(r.height());
    let at = |x: f32, y: f32| r.center() + Vec2::new(dir * x * s, y * s);
    let (c, radius) = (at(0.1, 0.12), 0.26);
    // from the head over the top, down the far side and back under it
    let arc = (0..=14).map(|k| -TAU / 4.0 + k as f32 / 14.0 * TAU / 2.0).map(|a| c + Vec2::new(dir * a.cos(), a.sin()) * radius * s);
    let line: Vec<Pos2> = std::iter::once(at(-0.22, -0.14)).chain(arc).chain([at(-0.16, 0.38)]).collect();
    p.add(Shape::line(line, Stroke::new(s * 0.1, color)));
    p.add(Shape::convex_polygon(vec![at(-0.46, -0.14), at(-0.2, -0.36), at(-0.2, 0.08)], color, Stroke::NONE));
}

/// A frameless icon button of `size`: the icon in DIM, brighter when hovered.
pub fn button(ui: &mut egui::Ui, size: f32, draw: fn(&egui::Painter, Rect, Color32)) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(Vec2::splat(size), Sense::click());
    let color = if resp.hovered() { crate::theme::TEXT } else { crate::theme::DIM };
    draw(ui.painter(), rect.shrink(size * 0.1), color);
    resp
}
