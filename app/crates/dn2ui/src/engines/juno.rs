// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! JUNO (type 57): the Juno-106 voice. One DCO (saw, pulse, sub square, noise), the high-pass switch, the 24 dB
//! ladder with the VCF envelope (ADSR), PWM by hand or by the envelope, the range switch.

use super::gfx::*;
use super::kit::*;
use crate::screen_graphs as sg;
use crate::widgets::*;
use egui::{self, Vec2};

const WAVE: u16 = 0x00fe;
const PW: u16 = 0x0102;
const SUB: u16 = 0x0110;
const NOIS: u16 = 0x0101;
const CUT: u16 = 0x0112;
const RES: u16 = 0x0113;
const KEY: u16 = 0x0116;
const HPF: u16 = 0x0100;
const ENV: u16 = 0x00ff;
const ATK: u16 = 0x0106;
const DEC: u16 = 0x010a;
const SUS: u16 = 0x0104;
const REL: u16 = 0x0103;
const PWM: u16 = 0x0114;
const RNGE: u16 = 0x010f;

pub fn view() -> Layout {
    Layout(build)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![
            Spec::new("DCO").gfx(150.0, 80.0, dco).pull(Some(PW), Some(SUB)).row(&chips(WAVE, 4, 40.0, true)).row(&chips(RNGE, 3, 40.0, true)).row(&[C::F(PW, "Pulse Width"), C::F(SUB, "Sub"), C::F(NOIS, "Noise")]).row(&chips(PWM, 2, 40.0, true)),
        ],
        vec![
            Spec::new("VCF").gfx(170.0, 80.0, filter).row(&chips(HPF, 4, 40.0, true)).row(&[C::F(CUT, "Cutoff"), C::F(RES, "Resonance"), C::F(KEY, "Key"), C::F(ENV, "Env Depth")]),
            Spec::new("VCF envelope").gfx(170.0, 80.0, env).row(&[C::F(ATK, "Attack"), C::F(DEC, "Decay"), C::F(SUS, "Sustain"), C::F(REL, "Release")]),
        ],
    ];
    with_rest(cx, cols, &[])
}

/// The DCO's sources one above the other: the saw or pulse, and the sub square an octave down.
fn dco(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let w = name(cx, WAVE);
    let pw = 0.5 + 0.45 * norm(cx, PW);
    let pts: Vec<(f32, f32)> = match w.as_str() {
        "OFF" => vec![(0.0, 0.5), (1.0, 0.5)],
        "SAW" => wave_pts("SAW", 0.5, 3.0, 150),
        "PULS" | "PULSE" => wave_pts("PUL", pw, 3.0, 150),
        _ => wave_pts("BOTH", pw, 3.0, 150),
    };
    let sub = norm(cx, SUB);
    plot(&p, r, &pts, false);
    if sub > 0.02 {
        let s: Vec<(f32, f32)> = wave_pts("SQ", 0.5, 1.5, 150).into_iter().map(|(x, y)| (x, 0.1 + (y - 0.1) * sub * 0.5)).collect();
        polyline(&p, r, &s, crate::theme::FILT, false);
    }
    tag(&p, r, &format!("{w}  ·  sub"));
}

fn filter(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &filter_resp("LP24", norm(cx, CUT), norm(cx, RES)), false);
    tag(&p, r, "24 dB ladder");
}

fn env(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &adsr(norm(cx, ATK), norm(cx, DEC), norm(cx, SUS), norm(cx, REL)), true);
    let a = crate::graph_edit::EnvAxes { atk: sg::scaled(cx, ATK, "Attack"), dec: sg::scaled(cx, DEC, "Decay"), sus: sg::scaled(cx, SUS, "Sustain"), rel: sg::scaled(cx, REL, "Release"), ..Default::default() };
    sg::engine(ui, cx, "juno-env", &crate::graph_edit::adsr_handles(r, a));
}
