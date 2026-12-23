// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2MK2 FM+ machines: FM+ STAT (18), FM+ PAR (19), FM+ DYN (20). Each is a few ramped sine operators that move
//! the carrier's phase, with a one-pole TONE low-pass: STAT has operator 2 modulating operator 1 (both with
//! feedback), PAR three operators summed into the carrier, DYN two with envelopes on frequency and volume.

use super::gfx::*;
use super::kit::*;
use crate::theme;
use crate::widgets::*;
use egui::{self, Align2, FontId, Pos2, Rect, Stroke, Vec2};

pub fn stat() -> Layout {
    Layout(build_stat)
}

pub fn par() -> Layout {
    Layout(build_par)
}

pub fn dyn_() -> Layout {
    Layout(build_dyn)
}

fn build_stat(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![Spec::new("Structure").gfx(260.0, 96.0, structure)],
        vec![
            Spec::new("Operator 1  (carrier)").row(&[C::F(0x00fe, "Frequency"), C::F(0x0102, "Fine"), C::F(0x0110, "Envelope"), C::F(0x0101, "Feedback")]),
            Spec::new("Operator 2  (modulator)").row(&[C::F(0x0112, "Frequency"), C::F(0x0113, "Volume")]),
        ],
        vec![Spec::new("Output").row(&[C::F(0x0116, "Tone"), C::F(0x0100, "Tune")])],
    ];
    with_rest(cx, cols, &[])
}

fn build_par(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![Spec::new("Structure").gfx(260.0, 116.0, structure)],
        vec![
            Spec::new("Operator 1").row(&[C::F(0x00fe, "Frequency"), C::F(0x0102, "Envelope")]),
            Spec::new("Operator 2").row(&[C::F(0x0110, "Frequency"), C::F(0x0101, "Envelope")]),
        ],
        vec![Spec::new("Operator 3").row(&[C::F(0x0112, "Frequency"), C::F(0x0113, "Envelope")]), Spec::new("Output").row(&[C::F(0x0116, "Tone"), C::F(0x0100, "Tune")])],
    ];
    with_rest(cx, cols, &[])
}

fn build_dyn(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![Spec::new("Structure").gfx(260.0, 96.0, structure)],
        vec![
            Spec::new("Operator 1  (frequency and volume envelopes)").row(&[C::F(0x00fe, "Frequency"), C::F(0x0102, "Freq Env"), C::F(0x0110, "Volume"), C::F(0x0101, "Vol Env")]),
            Spec::new("Operator 2").row(&[C::F(0x0112, "Frequency"), C::F(0x0113, "Envelope"), C::F(0x0116, "Feedback")]),
        ],
        vec![Spec::new("Output").row(&[C::F(0x0100, "Tune")])],
    ];
    with_rest(cx, cols, &[])
}

fn node(p: &egui::Painter, at: Pos2, label: &str, w: f32) -> Rect {
    let r = Rect::from_center_size(at, Vec2::new(w, 24.0));
    p.rect_filled(r, 4.0, theme::PANEL);
    p.rect_stroke(r, 4.0, Stroke::new(1.5, theme::ACCENT), egui::StrokeKind::Inside);
    p.text(at, Align2::CENTER_CENTER, label, FontId::proportional(11.5), theme::TEXT);
    r
}

fn arrow(p: &egui::Painter, a: Pos2, b: Pos2) {
    let d = (b - a).normalized();
    let n = Vec2::new(-d.y, d.x);
    p.line_segment([a, b], Stroke::new(1.5, theme::ACCENT));
    p.line_segment([b, b - d * 6.0 + n * 3.5], Stroke::new(1.5, theme::ACCENT));
    p.line_segment([b, b - d * 6.0 - n * 3.5], Stroke::new(1.5, theme::ACCENT));
}

/// A feedback loop over a node, as thick as the feedback amount (0..1).
fn feedback(p: &egui::Painter, top: Pos2, amount: f32) {
    let s = Stroke::new(1.0 + 2.5 * amount, theme::ACCENT.gamma_multiply(0.35 + 0.65 * amount));
    p.line_segment([top + Vec2::new(-9.0, 0.0), top + Vec2::new(-9.0, -11.0)], s);
    p.line_segment([top + Vec2::new(-9.0, -11.0), top + Vec2::new(9.0, -11.0)], s);
    arrow(p, top + Vec2::new(9.0, -11.0), top + Vec2::new(9.0, -1.0));
}

/// A tiny decaying curve: an envelope on a parameter.
fn env_glyph(p: &egui::Painter, at: Pos2, amount: f32) {
    let pts: Vec<Pos2> = (0..=12).map(|k| {
        let x = k as f32 / 12.0;
        at + Vec2::new(x * 26.0, -14.0 * amount.max(0.1) * (-x * 3.0).exp())
    }).collect();
    p.add(egui::Shape::line(pts, Stroke::new(1.2, theme::FILT)));
}

fn structure(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let c = r.center();
    let ty = cx.m.machine_type(cx.track).unwrap_or(18);
    let out = |at: Pos2| {
        node(&p, at, "TONE", 46.0);
        arrow(&p, at + Vec2::new(23.0, 0.0), at + Vec2::new(46.0, 0.0));
        p.text(at + Vec2::new(54.0, 0.0), Align2::LEFT_CENTER, "out", FontId::proportional(11.0), theme::DIM);
    };
    match ty {
        19 => {
            let sum = c + Vec2::new(10.0, 0.0);
            for (i, (lbl, env)) in [("Op 1", 0x0102u16), ("Op 2", 0x0101), ("Op 3", 0x0113)].iter().enumerate() {
                let at = Pos2::new(r.min.x + 50.0, r.min.y + 22.0 + i as f32 * 36.0);
                node(&p, at, lbl, 44.0);
                if norm(cx, *env) > 0.5 {
                    feedback(&p, at + Vec2::new(0.0, -12.0), norm(cx, *env) * 2.0 - 1.0);
                }
                arrow(&p, at + Vec2::new(22.0, 0.0), sum - Vec2::new(8.0, 0.0) + Vec2::new(0.0, (i as f32 - 1.0) * 4.0));
            }
            p.circle_stroke(sum, 8.0, Stroke::new(1.5, theme::ACCENT));
            p.text(sum, Align2::CENTER_CENTER, "+", FontId::proportional(12.0), theme::TEXT);
            arrow(&p, sum + Vec2::new(8.0, 0.0), sum + Vec2::new(30.0, 0.0));
            out(sum + Vec2::new(54.0, 0.0));
        }
        20 => {
            let (a, b) = (c + Vec2::new(-60.0, 8.0), c + Vec2::new(20.0, 8.0));
            node(&p, a, "Op 2", 44.0);
            feedback(&p, a + Vec2::new(0.0, -12.0), norm(cx, 0x0116));
            env_glyph(&p, a + Vec2::new(-14.0, -22.0), norm(cx, 0x0113));
            node(&p, b, "Op 1", 44.0);
            env_glyph(&p, b + Vec2::new(-14.0, -22.0), norm(cx, 0x0102));
            arrow(&p, a + Vec2::new(22.0, 0.0), b - Vec2::new(22.0, 0.0));
            arrow(&p, b + Vec2::new(22.0, 0.0), b + Vec2::new(34.0, 0.0));
            p.text(b + Vec2::new(38.0, 0.0), Align2::LEFT_CENTER, "out", FontId::proportional(11.0), theme::DIM);
        }
        _ => {
            let (a, b) = (c + Vec2::new(-70.0, 8.0), c + Vec2::new(-8.0, 8.0));
            node(&p, a, "Op 2", 44.0);
            feedback(&p, a + Vec2::new(0.0, -12.0), (norm(cx, 0x0113) * 2.0 - 1.0).max(0.0));
            node(&p, b, "Op 1", 44.0);
            feedback(&p, b + Vec2::new(0.0, -12.0), (norm(cx, 0x0101) * 2.0 - 1.0).max(0.0));
            arrow(&p, a + Vec2::new(22.0, 0.0), b - Vec2::new(22.0, 0.0));
            arrow(&p, b + Vec2::new(22.0, 0.0), b + Vec2::new(36.0, 0.0));
            out(b + Vec2::new(60.0, 0.0));
        }
    }
    tag(&p, r, "phase modulation");
}
