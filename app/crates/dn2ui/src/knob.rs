// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! A labelled knob: drag up/down to change, double-click for the default. Shows "—" while the value is unknown.

use crate::theme;
use egui::{self, Align2, FontId, Pos2, Sense, Shape, Stroke, Vec2};

pub struct KnobSpec<'a> {
    pub short: &'a str,
    pub name: &'a str,
    pub place: Option<&'a str>,
    pub min: f32,
    pub max: f32,
    pub default: f32,
    /// Current value on the 0..127 scale (fractions allowed), `None` = unknown.
    pub value: Option<f32>,
    pub live: bool,
    /// No Overbridge id: shown, never changed or sent ("edit on the DN2").
    pub read_only: bool,
}

/// `text` cut with "…" so that it fits `max` points in `font` (the whole text when it fits).
pub fn fit(p: &egui::Painter, text: &str, font: FontId, max: f32) -> String {
    let width = |t: &str| p.layout_no_wrap(t.to_string(), font.clone(), theme::TEXT).size().x;
    if width(text) <= max {
        return text.to_string();
    }
    let chars: Vec<char> = text.chars().collect();
    for n in (1..chars.len()).rev() {
        let cut: String = chars[..n].iter().collect::<String>().trim_end().to_string() + "…";
        if width(&cut) <= max {
            return cut;
        }
    }
    "…".to_string()
}

const SIZE: Vec2 = Vec2::new(84.0, 108.0);
const START: f32 = 0.75 * std::f32::consts::PI; // 135 degrees, bottom-left
const SWEEP: f32 = 1.5 * std::f32::consts::PI;

fn arc(center: Pos2, r: f32, from: f32, to: f32) -> Vec<Pos2> {
    let n = ((to - from).abs() * 12.0).ceil().max(2.0) as usize;
    (0..=n).map(|i| {
        let a = from + (to - from) * i as f32 / n as f32;
        center + Vec2::new(a.cos(), a.sin()) * r
    }).collect()
}

/// Returns the new value if the user changed it this frame.
pub fn knob(ui: &mut egui::Ui, spec: &KnobSpec) -> Option<f32> {
    let sense = if spec.read_only { Sense::hover() } else { Sense::click_and_drag() };
    let (rect, resp) = ui.allocate_exact_size(SIZE, sense);
    let span = (spec.max - spec.min).max(1.0);
    let mut changed = None;
    if resp.dragged() {
        let fine = if ui.input(|i| i.modifiers.shift) { 0.25 } else { 1.0 };
        let base = spec.value.unwrap_or(spec.default);
        let next = (base - resp.drag_delta().y * span / 150.0 * fine).clamp(spec.min, spec.max);
        if spec.value != Some(next) {
            changed = Some(next);
        }
    }
    if resp.double_clicked() && spec.value != Some(spec.default) {
        changed = Some(spec.default);
    }
    let shown = changed.or(spec.value);

    let p = ui.painter_at(rect);
    let hover = resp.hovered() || resp.dragged();
    p.rect_filled(rect, 8.0, if hover { theme::CARD } else { theme::PANEL });
    p.text(rect.center_top() + Vec2::new(0.0, 10.0), Align2::CENTER_CENTER, spec.short, FontId::proportional(13.0), theme::TEXT);
    let c = rect.center_top() + Vec2::new(0.0, 52.0);
    let r = 22.0;
    p.add(Shape::line(arc(c, r, START, START + SWEEP), Stroke::new(4.0, theme::LINE)));
    match shown {
        Some(v) => {
            let t = ((v - spec.min) / span).clamp(0.0, 1.0);
            let end = START + SWEEP * t;
            let color = if spec.read_only {
                theme::DIM
            } else if spec.live {
                theme::ACCENT
            } else {
                theme::ACCENT.gamma_multiply(0.6)
            };
            if t > 0.002 {
                p.add(Shape::line(arc(c, r, START, end), Stroke::new(4.0, color)));
            }
            let tip = c + Vec2::new(end.cos(), end.sin()) * (r - 3.0);
            p.line_segment([c + Vec2::new(end.cos(), end.sin()) * 6.0, tip], Stroke::new(2.0, theme::TEXT));
            p.text(rect.center_bottom() - Vec2::new(0.0, 26.0), Align2::CENTER_CENTER, format!("{}", v.round() as i32), FontId::monospace(14.0), theme::TEXT);
        }
        None => {
            p.text(c, Align2::CENTER_CENTER, "—", FontId::proportional(18.0), theme::DIM);
            p.text(rect.center_bottom() - Vec2::new(0.0, 26.0), Align2::CENTER_CENTER, "—", FontId::monospace(14.0), theme::DIM);
        }
    }
    let sub = match spec.place {
        Some(pl) => format!("{pl}  {}", spec.name),
        None => spec.name.to_string(),
    };
    let font = FontId::proportional(10.0);
    let sub = fit(&p, &sub, font.clone(), rect.width() - 6.0);
    p.text(rect.center_bottom() - Vec2::new(0.0, 9.0), Align2::CENTER_CENTER, sub, font, theme::DIM);
    let tip = if spec.read_only {
        format!("{} ({}..{}, default {})  read-only here: edit on the DN2", spec.name, spec.min, spec.max, spec.default)
    } else {
        format!("{} ({}..{}, default {})  double-click: default, shift: fine", spec.name, spec.min, spec.max, spec.default)
    };
    resp.on_hover_text(tip);
    changed
}
