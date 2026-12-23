// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! TB-303 (type 54): an Open303 acid bass. Oscillator (saw .. square), filter with its envelope, and the per-step
//! accent and slide (p-locked on the steps), drawn as a four-step pattern.

use super::gfx::*;
use super::kit::*;
use crate::theme;
use crate::widgets::*;
use egui::{self, Pos2, Rect, Stroke, Vec2};

const CUT: u16 = 0x00fe;
const RES: u16 = 0x0102;
const ENV: u16 = 0x0110;
const DEC: u16 = 0x0101;
const ACC: u16 = 0x0112;
const SLID: u16 = 0x0113;
const WAVE: u16 = 0x0116;
const TUNE: u16 = 0x0100;

pub fn view() -> Layout {
    Layout(build)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![Spec::new("Oscillator").gfx(130.0, 80.0, osc).pull(Some(WAVE), None).row(&[C::F(WAVE, "Saw / Sq"), C::F(TUNE, "Tune")])],
        vec![Spec::new("Filter  ·  Envelope").gfx(130.0, 80.0, filter).gfx(120.0, 80.0, env).row(&[C::F(CUT, "Cutoff"), C::F(RES, "Resonance"), C::F(ENV, "Env Mod"), C::F(DEC, "Decay")])],
        vec![Spec::new("Accent  ·  Slide  (per step)").gfx(150.0, 80.0, steps).row(&[C::F(ACC, "Accent"), C::F(SLID, "Slide")])],
    ];
    with_rest(cx, cols, &[])
}

/// Saw blended into square by WAVE (Open303's blend).
fn osc(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let b = norm(cx, WAVE);
    let pts: Vec<(f32, f32)> = (0..=120)
        .map(|k| {
            let t = k as f32 / 120.0;
            let ph = (t * 2.0).fract();
            let saw = 1.0 - ph;
            let sq = if ph < 0.5 { 1.0 } else { 0.0 };
            (t, 0.1 + 0.8 * (saw * (1.0 - b) + sq * b))
        })
        .collect();
    plot(&p, r, &pts, false);
    tag(&p, r, if b < 0.5 { "saw" } else { "square" });
}

fn filter(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    // the 303's 18 dB/oct ladder: a steeper slope than the 12 dB sketch, a resonance peak
    plot(&p, r, &filter_resp("LP24", norm(cx, CUT), norm(cx, RES)), false);
    tag(&p, r, "cutoff / resonance");
}

/// The filter envelope: it starts ENV above the cutoff and falls back over DEC.
fn env(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (depth, d) = (norm(cx, ENV), norm(cx, DEC));
    let base = 0.2;
    let pts: Vec<(f32, f32)> = decay_pts(d).into_iter().map(|(x, y)| (x, base + (0.9 - base) * depth * y)).collect();
    guide(&p, r, base);
    plot(&p, r, &pts, false);
    tag(&p, r, "filter env");
}

/// Four steps: step 2 accented (a taller, brighter bar by ACC), steps 3 and 4 tied by a slide whose reach is SLID.
fn steps(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (acc, slide) = (norm(cx, ACC), norm(cx, SLID));
    let area = r.shrink(8.0);
    let w = area.width() / 4.0;
    let heights = [0.38, 0.48 + 0.4 * acc, 0.42, 0.55];
    let mut tops = [Pos2::ZERO; 4];
    for (i, h) in heights.iter().enumerate() {
        let x0 = area.min.x + w * i as f32 + 3.0;
        let top = area.max.y - area.height() * h;
        let bar = Rect::from_min_max(Pos2::new(x0, top), Pos2::new(x0 + w - 6.0, area.max.y));
        let hot = i == 1;
        let color = if hot { theme::ACCENT.gamma_multiply(0.35 + 0.65 * acc) } else { theme::ACCENT.gamma_multiply(0.35) };
        p.rect_filled(bar, 2.0, color);
        tops[i] = Pos2::new(x0 + (w - 6.0) / 2.0, top);
    }
    // the slide: a line from step 3's note up to step 4's, drawn thicker and longer with SLID
    let width = 1.0 + 3.0 * slide;
    p.line_segment([tops[2], tops[3]], Stroke::new(width, theme::FILT));
    p.text(Pos2::new(tops[1].x, area.min.y - 2.0), egui::Align2::CENTER_TOP, "ACC", egui::FontId::proportional(10.5), theme::DIM);
    p.text(Pos2::new((tops[2].x + tops[3].x) / 2.0, area.min.y - 2.0), egui::Align2::CENTER_TOP, "SLIDE", egui::FontId::proportional(10.5), theme::DIM);
}
