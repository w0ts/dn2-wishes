// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! SOPHIE (type 53): Sophie's percussion. Seven models (FUSE STAK SPLT SHRD PIPE BOOM KICK); its own decay, the
//! non-integer modulator ratios (COLR), the metal / feedback FM, the pitch sweep and a bit crusher.

use super::gfx::*;
use super::kit::*;
use crate::theme;
use crate::widgets::*;
use egui::{self, Vec2};

const DCAY: u16 = 0x00fe;
const COLR: u16 = 0x0102;
const METL: u16 = 0x0110;
const FBK: u16 = 0x0101;
const SWEP: u16 = 0x0112;
const CRSH: u16 = 0x0113;
const TUNE: u16 = 0x0116;
const MODL: u16 = 0x0100;

pub fn view() -> Layout {
    Layout(build)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![
            // the models on two lines with Tune beside them (the User, 2026-12-20: "toggles could be on two lines or 3,
            // next to the knob")
            Spec::new("Model").row(&[chips(MODL, 4, 46.0, true), vec![C::F(TUNE, "Tune")]].concat()),
            Spec::new("Body  ·  Pitch sweep").gfx(130.0, 70.0, decay).gfx(130.0, 70.0, sweep).row(&[C::F(DCAY, "Decay"), C::F(SWEP, "Sweep")]),
        ],
        vec![
            Spec::new("Metal  ·  Colour  ·  Feedback").gfx(130.0, 70.0, partials).row(&[C::F(COLR, "Colour"), C::F(METL, "Metal"), C::F(FBK, "Feedback")]),
            Spec::new("Crush").gfx(130.0, 70.0, crush).row(&[C::F(CRSH, "Crush")]),
        ],
    ];
    with_rest(cx, cols, &[])
}

fn decay(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &decay_pts(norm(cx, DCAY)), false);
    tag(&p, r, "amplitude");
}

/// The pitch envelope: it starts SWEP away from the note (up or down; the middle is none) and settles.
fn sweep(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let depth = (norm(cx, SWEP) - 0.5) * 2.0;
    guide(&p, r, 0.5);
    let pts: Vec<(f32, f32)> = (0..=48)
        .map(|k| {
            let t = k as f32 / 48.0;
            (t, 0.5 + 0.42 * depth * (-t / 0.12).exp())
        })
        .collect();
    plot(&p, r, &pts, false);
    tag(&p, r, "pitch");
}

/// The carrier and the modulators: lines at the carrier's frequency and at ratios that leave the integers more
/// with COLR; their height is the FM depth (METL), a feedback tail grows with FBK.
fn partials(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (colr, metl, fbk) = (norm(cx, COLR), norm(cx, METL), norm(cx, FBK));
    bar(&p, r, 0.12, 0.85, 4.0, theme::ACCENT);
    for (i, base) in [1.0f32, 2.0, 3.0, 4.0, 5.0].iter().enumerate() {
        let ratio = base + colr * 0.9 * (0.4 + 0.15 * i as f32) + 0.07 * i as f32 * colr;
        let x = 0.12 + (ratio - 1.0) * 0.2;
        bar(&p, r, x, (0.15 + 0.7 * metl) * (1.0 - 0.14 * i as f32) + 0.1 * fbk, 3.0, theme::ACCENT.gamma_multiply(0.7));
    }
    tag(&p, r, "ratios");
}

/// A sine through the crusher: sample hold and fewer levels with CRSH.
fn crush(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let c = norm(cx, CRSH);
    let hold = 1 + (c * c * 14.0) as usize;
    let levels = (2.0f32).powf((7.0 - 6.0 * c).max(1.0));
    let pts: Vec<(f32, f32)> = (0..=96)
        .flat_map(|k| {
            let kh = k / hold * hold;
            let y = 0.5 + 0.42 * (std::f32::consts::TAU * kh as f32 / 48.0).sin();
            let q = (y * levels).round() / levels;
            let x = k as f32 / 96.0;
            [(x, q)]
        })
        .collect();
    plot(&p, r, &pts, false);
}
