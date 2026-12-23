// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! MONOMACHINE (type 6): five engines behind one selector, ENGN: SID 6581, DPRO-WAVE, DPRO-DDRW, DPRO-DENS, VO-6.
//! The engine decides what the knobs are (the track's own list for that engine), so the panels are picked by the
//! selector's choice, each with the graph of what that engine does.

use super::gfx::*;
use super::kit::*;
use crate::theme;
use crate::widgets::*;
use egui::{self, Vec2};

const ENGN: u16 = 0x0100;
const TUNE: u16 = 0x010d;
// the places of the first page, the same ids for every engine
const A: u16 = 0x00fe;
const B: u16 = 0x0102;
const C3: u16 = 0x0110;
const D: u16 = 0x0101;
const E: u16 = 0x0112;
const F: u16 = 0x0113;
const G7: u16 = 0x0116;

pub fn view() -> Layout {
    Layout(build)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let head = Spec::new("Engine").row(&chips(ENGN, 5, 84.0, true)).row(&[C::F(TUNE, "Tune")]);
    let engine = cx.m.selector_choice(cx.track).unwrap_or(0);
    let mut cols = vec![vec![head]];
    cols.extend(match engine {
        0 => vec![
            vec![Spec::new("Pulse").gfx(130.0, 76.0, pulse).pull(Some(A), None).row(&[C::A(A), C::A(B), C::A(C3)])],
            vec![Spec::new("Waveform  ·  Modulation").row(&[C::A(D), C::A(E), C::A(F), C::A(G7)])],
        ],
        1 => vec![
            vec![Spec::new("Wave position").gfx(130.0, 76.0, wave_pos).pull(Some(B), None).row(&[C::A(A), C::A(B), C::A(C3), C::A(D)])],
            vec![Spec::new("Sync").row(&[C::A(E), C::A(F)])],
        ],
        2 => vec![
            vec![Spec::new("Wave 1  >  Wave 2").gfx(130.0, 76.0, cross).pull(Some(B), None).row(&[C::A(A), C::A(B), C::A(C3), C::A(D)])],
            vec![Spec::new("Bit reduction  ·  Detune").row(&[C::A(E), C::A(F), C::A(G7)])],
        ],
        3 => vec![vec![Spec::new("Pitch stack").gfx(130.0, 76.0, stack).row(&[C::A(A), C::A(B), C::A(C3), C::A(D)])]],
        _ => vec![
            vec![Spec::new("Vowel").gfx(130.0, 76.0, formants).row(&[C::A(A), C::A(B), C::A(C3), C::A(D)])],
            vec![Spec::new("Consonant").row(&[C::A(E), C::A(F), C::A(G7)])],
        ],
    });
    with_rest(cx, cols, &[])
}

fn pulse(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &wave_pts("PUL", 0.08 + 0.84 * norm(cx, A), 2.5, 160), false);
    tag(&p, r, "pulse width");
}

/// Wave position: from a sine towards a saw (the table's neighbours).
fn wave_pos(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let w = norm(cx, B);
    let (s, q) = (wave_pts("SIN", 0.5, 2.0, 120), wave_pts("SAW", 0.5, 2.0, 120));
    let pts: Vec<(f32, f32)> = s.iter().zip(&q).map(|(a, b)| (a.0, a.1 * (1.0 - w) + b.1 * w)).collect();
    plot(&p, r, &pts, false);
}

/// Wave 1 fading to wave 2 by the mix.
fn cross(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let m = norm(cx, B);
    let (a, b) = (wave_pts("SAW", 0.5, 2.0, 120), wave_pts("SQ", 0.5, 2.0, 120));
    polyline(&p, r, &a, theme::ACCENT.gamma_multiply(1.0 - 0.7 * m), false);
    polyline(&p, r, &b, theme::FILT.gamma_multiply(0.3 + 0.7 * m), false);
}

fn stack(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    bar(&p, r, 0.12, 0.8, 5.0, theme::ACCENT);
    for (i, id) in [A, B, C3].iter().enumerate() {
        bar(&p, r, 0.12 + 0.8 * norm(cx, *id), 0.7 - 0.1 * i as f32, 4.0, theme::ACCENT.gamma_multiply(0.7));
    }
    tag(&p, r, "pitches");
}

/// Two formant peaks on a spectrum.
fn formants(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (f1, f2) = (0.1 + 0.8 * norm(cx, A), 0.1 + 0.8 * norm(cx, B));
    let pts: Vec<(f32, f32)> = (0..=100)
        .map(|k| {
            let x = k as f32 / 100.0;
            let g = |c: f32, w: f32| (-((x - c) / w).powi(2)).exp();
            (x, 0.08 + 0.8 * (g(f1, 0.07) * 0.9 + g(f2, 0.06) * 0.7).min(1.0))
        })
        .collect();
    plot(&p, r, &pts, false);
    tag(&p, r, "formants");
}
