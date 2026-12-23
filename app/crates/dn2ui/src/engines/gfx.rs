// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Small live graphs shared by the machine views: waveforms, envelopes, filter responses. Every graph is drawn
//! from the control values alone (a sketch of what the knobs do, as the filter and envelope graphs of the track
//! screen are), in a dark well, accent colour.

use crate::theme;
use crate::widgets::*;
use egui::{self, Align2, Color32, FontId, Pos2, Rect, Stroke, Vec2};
use std::f32::consts::TAU;

/// The value of `id` over its range, 0..1 (0 while unknown).
pub fn norm(cx: &Cx, id: u16) -> f32 {
    match cx.info(id) {
        Some(i) => ((i.value.unwrap_or(i.default) - i.min) / (i.max - i.min).max(1.0)).clamp(0.0, 1.0),
        None => 0.0,
    }
}

/// The text the control shows now ("SAW", "KICK", "+7"); empty while unknown.
pub fn name(cx: &Cx, id: u16) -> String {
    cx.info(id).and_then(|i| i.value.map(|v| i.text(v))).unwrap_or_default()
}

/// A well of `size` with its painter.
pub fn canvas(ui: &mut egui::Ui, size: Vec2) -> (egui::Painter, Rect) {
    well(ui, size)
}

/// A small caption in the well's top left.
pub fn tag(p: &egui::Painter, r: Rect, text: &str) {
    p.text(r.min + Vec2::new(6.0, 4.0), Align2::LEFT_TOP, text, FontId::proportional(10.5), theme::DIM);
}

/// A thin horizontal guide at `y` (0 bottom .. 1 top of the plot area).
pub fn guide(p: &egui::Painter, r: Rect, y: f32) {
    let r = r.shrink(6.0);
    let yy = r.max.y - r.height() * y;
    p.line_segment([Pos2::new(r.min.x, yy), Pos2::new(r.max.x, yy)], Stroke::new(1.0, theme::LINE));
}

/// A vertical guide at x (0..1).
pub fn vguide(p: &egui::Painter, r: Rect, x: f32, color: Color32) {
    let r = r.shrink(6.0);
    let xx = r.min.x + r.width() * x.clamp(0.0, 1.0);
    p.line_segment([Pos2::new(xx, r.min.y), Pos2::new(xx, r.max.y)], Stroke::new(1.0, color));
}

pub fn plot(p: &egui::Painter, r: Rect, pts: &[(f32, f32)], dots: bool) {
    polyline(p, r, pts, theme::ACCENT, dots);
}

fn frac(x: f32) -> f32 {
    x - x.floor()
}

/// A deterministic noise value 0..1 from an integer.
pub fn hash01(n: u32) -> f32 {
    let mut x = n.wrapping_mul(0x9E37_79B1) ^ 0x85EB_CA6B;
    x ^= x >> 15;
    x = x.wrapping_mul(0x2C1B_3C6D);
    x ^= x >> 12;
    (x & 0xffff) as f32 / 65535.0
}

/// `cycles` periods of a named oscillator wave (SAW, SQR/SQ/PULS, TRI, SIN, PWM, BOTH, NOIS) with pulse width `pw`
/// (0..1); y 0..1.
pub fn wave_pts(shape: &str, pw: f32, cycles: f32, n: usize) -> Vec<(f32, f32)> {
    let pw = pw.clamp(0.05, 0.95);
    let s = shape.to_ascii_uppercase();
    (0..=n)
        .map(|k| {
            let t = k as f32 / n as f32;
            let ph = frac(t * cycles);
            let saw = 1.0 - ph;
            let pulse = if ph < pw { 1.0 } else { 0.0 };
            let y = if s.starts_with("SAW") {
                saw
            } else if s.starts_with("SQ") || s.starts_with("PUL") || s.starts_with("PWM") {
                pulse
            } else if s.starts_with("TRI") {
                1.0 - (2.0 * ph - 1.0).abs()
            } else if s.starts_with("BOTH") || s.starts_with("MIX") {
                0.5 * (saw + pulse)
            } else if s.starts_with("NOI") {
                hash01((t * 97.0) as u32)
            } else if s == "OFF" {
                0.5
            } else {
                0.5 + 0.5 * (TAU * ph).sin()
            };
            (t, 0.1 + 0.8 * y)
        })
        .collect()
}

/// Filter response by the mode's name (LP12, LP24, BP, HP, NT, ...: any text with LP/BP/HP/N), cutoff and resonance
/// 0..1 (a sketch: corner position, slope by order, a peak with resonance).
pub fn filter_resp(mode: &str, cut: f32, res: f32) -> Vec<(f32, f32)> {
    let m = mode.to_ascii_uppercase();
    let order = if m.contains("24") || m.contains("L24") { 4 } else { 2 };
    let fc = 0.1 + 0.8 * cut.clamp(0.0, 1.0);
    let q = res.clamp(0.0, 1.0);
    (0..=72)
        .map(|n| {
            let f = (n as f32 / 72.0).max(0.004);
            let lp = 1.0 / (1.0 + (f / fc).powi(2 * order)).sqrt();
            let hp = 1.0 / (1.0 + (fc / f).powi(2 * order)).sqrt();
            let bq = 0.7 + 5.0 * q;
            let bp = 1.0 / (1.0 + (bq * (f / fc - fc / f)).powi(2)).sqrt();
            let body = if m.contains("BP") { bp } else if m.contains("HP") { hp } else if m.contains("NT") || m.ends_with('N') { 1.0 - 0.9 * bp } else { lp };
            let peak = q * 0.45 * (-((f - fc) / 0.05).powi(2)).exp();
            (f, (0.55 * body + peak).min(1.0))
        })
        .collect()
}

/// An exponential decay from 1 to 0 over the plot; `t` 0 (short) .. 1 (long).
pub fn decay_pts(t: f32) -> Vec<(f32, f32)> {
    let tau = 0.04 + 0.6 * t.clamp(0.0, 1.0);
    (0..=48)
        .map(|k| {
            let x = k as f32 / 48.0;
            (x, (-x / tau).exp())
        })
        .collect()
}

/// A phase-distorted sine (phase distortion 0.5 = none): `cycles` periods; y 0..1.
pub fn pd_sine(pd: f32, cycles: f32, n: usize) -> Vec<(f32, f32)> {
    let k = (pd.clamp(0.0, 1.0) - 0.5) * 1.6;
    (0..=n)
        .map(|i| {
            let t = i as f32 / n as f32;
            let ph = frac(t * cycles);
            let w = if ph < 0.5 { ph * (1.0 + k) } else { 0.5 * (1.0 + k) + (ph - 0.5) * (1.0 - k) };
            (t, 0.5 + 0.4 * (TAU * w).sin())
        })
        .collect()
}

/// An ADSR sketch from 0..1 values (the shape of `adsr_points`, which takes the 0..127 scale).
pub fn adsr(a: f32, d: f32, s: f32, r: f32) -> Vec<(f32, f32)> {
    adsr_points(0.0, a * 127.0, 0.0, d * 127.0, s * 127.0, r * 127.0)
}

/// A dot (a position marker) in a graph, x and y 0..1.
pub fn dot(p: &egui::Painter, r: Rect, x: f32, y: f32, rad: f32) {
    let r = r.shrink(6.0);
    p.circle_filled(Pos2::new(r.min.x + r.width() * x.clamp(0.0, 1.0), r.max.y - r.height() * y.clamp(0.0, 1.0)), rad, theme::ACCENT);
}

/// A vertical bar from the bottom at x (0..1) of height h (0..1).
pub fn bar(p: &egui::Painter, r: Rect, x: f32, h: f32, w: f32, color: Color32) {
    let r = r.shrink(6.0);
    let xx = r.min.x + r.width() * x.clamp(0.0, 1.0);
    let top = r.max.y - r.height() * h.clamp(0.0, 1.0);
    p.rect_filled(Rect::from_min_max(Pos2::new(xx - w / 2.0, top), Pos2::new(xx + w / 2.0, r.max.y)), 1.5, color);
}

/// The 0..1 value as an integer count from the text of a control ("16" of GRID, "1/8"): the first number in it.
pub fn count_of(text: &str) -> Option<u32> {
    let d: String = text.chars().skip_while(|c| !c.is_ascii_digit()).take_while(|c| c.is_ascii_digit()).collect();
    d.parse().ok()
}
