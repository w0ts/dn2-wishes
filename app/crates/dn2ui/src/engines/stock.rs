// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The stock Digitone II machines that had only grouped tables: WAVETONE (1), FM DRUM (2), SWARMER (3). The same
//! panels as the machines' own pages (oscillators, modulators, noise), with the sketch of what each group shapes.

use super::gfx::*;
use super::kit::*;
use crate::algo;
use crate::graph_edit::{self as ge, EnvAxes};
use crate::screen_graphs as sg;
use crate::theme;
use crate::widgets::*;
use egui::{self, Vec2};

pub fn wavetone() -> Layout {
    Layout(build_wavetone)
}

pub fn fm_drum() -> Layout {
    Layout(build_fm_drum)
}

pub fn swarmer() -> Layout {
    Layout(build_swarmer)
}

// ---------------------------------------------------------------------------------------------------- WaveTone

fn build_wavetone(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![
            Spec::new("Oscillator 1").gfx(110.0, 70.0, osc1).pull(Some(0x0100), None).row(&[C::F(0x00fe, "Tune"), C::F(0x00ff, "Wave"), C::F(0x0107, "Table")]).row(&[C::F(0x0106, "Offset"), C::F(0x0100, "Phase Dist"), C::F(0x0101, "Level")]),
            Spec::new("Oscillator 2").gfx(110.0, 70.0, osc2).pull(Some(0x0104), None).row(&[C::F(0x0102, "Tune"), C::F(0x0103, "Wave"), C::F(0x010b, "Table")]).row(&[C::F(0x010a, "Offset"), C::F(0x0104, "Phase Dist"), C::F(0x0105, "Level")]),
        ],
        vec![
            Spec::new("Mod  ·  Drift  ·  Reset").row(&[C::F(0x0108, "Osc Mod"), C::F(0x010d, "Drift"), C::F(0x0109, "Phase Reset")]),
            Spec::new("Master").row(&[C::F(0x0119, "Tune"), C::F(0x011a, "Fine")]),
            Spec::new("Noise filter").gfx(110.0, 60.0, noise_band).row(&[C::F(0x0113, "Base"), C::F(0x0114, "Width")]),
        ],
        vec![
            Spec::new("Noise").row(&[C::F(0x0112, "Level"), C::F(0x0115, "Type"), C::F(0x0116, "Character")]),
            Spec::new("Noise envelope").gfx(150.0, 60.0, noise_env).row(&[C::F(0x010f, "Attack"), C::F(0x0110, "Hold"), C::F(0x0111, "Decay")]),
        ],
    ];
    with_rest(cx, cols, &[])
}

fn osc1(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &pd_sine(norm(cx, 0x0100), 2.0, 120), false);
    tag(&p, r, "phase distortion");
}

fn osc2(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &pd_sine(norm(cx, 0x0104), 2.0, 120), false);
    tag(&p, r, "phase distortion");
}

fn noise_band(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let pts = trapezoid_points(norm(cx, 0x0113) * 127.0, norm(cx, 0x0114) * 127.0);
    polyline(&p, r, &pts, theme::ACCENT, true);
    band_edit(ui, cx, r, &pts, "noise-band", (0x0113, 0x0114));
}

fn noise_env(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let pts = adsr_points(0.0, norm(cx, 0x010f) * 127.0, norm(cx, 0x0110) * 127.0, norm(cx, 0x0111) * 127.0, 0.0, 0.0);
    polyline(&p, r, &pts, theme::ACCENT, true);
    let a = EnvAxes { atk: sg::scaled(cx, 0x010f, "Attack"), hold: sg::scaled(cx, 0x0110, "Hold"), dec: sg::scaled(cx, 0x0111, "Decay"), ..Default::default() };
    sg::engine(ui, cx, "noise-env", &ge::adsr_handles(r, a));
}

/// A band graph's handles: its base and width knobs.
fn band_edit(ui: &mut egui::Ui, cx: &Cx, r: egui::Rect, pts: &[(f32, f32)], name: &str, (base, width): (u16, u16)) {
    if let (Some(b), Some(w)) = (sg::scaled(cx, base, "Base"), sg::scaled(cx, width, "Width")) {
        sg::engine(ui, cx, name, &ge::band_handles(r, pts, b, w));
    }
}

// ---------------------------------------------------------------------------------------------------- FM Drum

fn build_fm_drum(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![
            Spec::new("Algorithm").gfx(150.0, 120.0, drum_algo).row(&chips(0x013f, 7, 28.0, true)),
            Spec::new("Body").row(&[C::F(0x013c, "Tune"), C::F(0x0142, "Feedback"), C::F(0x0143, "Wave Fold")]).row(&[C::F(0x0140, "Op C Wave"), C::F(0x0141, "Op AB Wave"), C::F(0x014e, "Op C Phase")]),
        ],
        vec![
            Spec::new("Modulator A").gfx(110.0, 70.0, mod_a).row(&[C::F(0x0146, "Ratio"), C::F(0x0144, "Decay"), C::F(0x0145, "End"), C::F(0x0147, "Mod")]),
            Spec::new("Modulator B").gfx(110.0, 70.0, mod_b).row(&[C::F(0x014a, "Ratio"), C::F(0x0148, "Decay"), C::F(0x0149, "End"), C::F(0x014b, "Mod")]),
        ],
        vec![
            Spec::new("Sweep  ·  Hold  ·  Level").row(&[C::F(0x013d, "Time"), C::F(0x013e, "Depth"), C::F(0x014c, "Hold")]).row(&[C::F(0x014d, "Decay"), C::F(0x014f, "Level")]),
            Spec::new("Noise").row(&[C::F(0x015b, "Level"), C::F(0x0155, "Decay"), C::F(0x0154, "Hold"), C::F(0x015a, "Grain")]).row(&[C::T(0x0152, "Reset"), C::T(0x0153, "Ring Mod")]),
        ],
        vec![
            Spec::new("Noise filter").gfx(110.0, 60.0, drum_band).row(&[C::F(0x0158, "Base"), C::F(0x0159, "Width")]),
            // one above the other (the User, 2026-12-20: "can be vertical")
            Spec::new("Transient").row(&[C::F(0x0156, "Transient")]).row(&[C::F(0x0157, "Level")]),
        ],
    ];
    with_rest(cx, cols, &[])
}

fn drum_algo(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let cur = cx.val(0x013f).max(0.0) as usize;
    algo::diagram(ui, size, &algo::FM_DRUM, cur);
}

fn mod_env(ui: &mut egui::Ui, cx: &Cx, size: Vec2, dec: u16, end: u16) {
    let (p, r) = canvas(ui, size);
    polyline(&p, r, &op_env_points(0.0, 0.0, norm(cx, dec) * 127.0, norm(cx, end) * 127.0), theme::ACCENT, true);
    let hs = ge::op_env_handles(r, None, None, sg::scaled(cx, dec, "Decay"), sg::scaled(cx, end, "End"));
    sg::engine(ui, cx, &format!("mod-env-{dec}"), &hs);
}

fn mod_a(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    mod_env(ui, cx, size, 0x0144, 0x0145);
}

fn mod_b(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    mod_env(ui, cx, size, 0x0148, 0x0149);
}

fn drum_band(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let pts = trapezoid_points(norm(cx, 0x0158) * 127.0, norm(cx, 0x0159) * 127.0);
    polyline(&p, r, &pts, theme::ACCENT, true);
    band_edit(ui, cx, r, &pts, "drum-band", (0x0158, 0x0159));
}

// ---------------------------------------------------------------------------------------------------- Swarmer

fn build_swarmer(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![Spec::new("Main oscillator").gfx(130.0, 76.0, main_wave).pull(Some(0x017f), None).row(&[C::F(0x017f, "Waveform"), C::F(0x0180, "Octave"), C::F(0x017c, "Tune")])],
        vec![Spec::new("Swarm").gfx(130.0, 76.0, swarm).pull(Some(0x017d), Some(0x017e)).row(&[C::F(0x0183, "Waveform"), C::F(0x017d, "Detune"), C::F(0x017e, "Mix"), C::F(0x0181, "Animation")])],
        vec![Spec::new("Noise").row(&[C::F(0x0182, "Modulation")])],
    ];
    with_rest(cx, cols, &[])
}

/// The waveform knob sweeps sine - triangle - saw - square (a sketch).
fn morph(t: f32) -> Vec<(f32, f32)> {
    let shapes = ["SIN", "TRI", "SAW", "SQ"];
    let x = t.clamp(0.0, 1.0) * 3.0;
    let i = (x.floor() as usize).min(2);
    let f = x - i as f32;
    let (a, b) = (wave_pts(shapes[i], 0.5, 2.0, 120), wave_pts(shapes[i + 1], 0.5, 2.0, 120));
    a.iter().zip(&b).map(|(p, q)| (p.0, p.1 * (1.0 - f) + q.1 * f)).collect()
}

fn main_wave(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &morph(norm(cx, 0x017f)), false);
}

/// The swarm's voices fanned out around the centre by DET, as many lit as the mix.
fn swarm(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (det, mix) = (norm(cx, 0x017d), norm(cx, 0x017e));
    for i in -3i32..=3 {
        let x = 0.5 + i as f32 * (0.02 + 0.1 * det);
        let c = if i == 0 { theme::ACCENT } else { theme::ACCENT.gamma_multiply(0.25 + 0.6 * mix) };
        bar(&p, r, x, 0.8 - 0.05 * i.abs() as f32, 3.0, c);
    }
    tag(&p, r, "voices");
}
