// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! MACHINEDRUM (type 5): 34 drum models behind one selector, TYPE (TRX, EFM, GND, PI). The model decides the first
//! seven knobs (the track's own list for that model); every model shares amp modulation, the EQ and the band filter,
//! and its last knob (CLIP, DIST, room tune ...).

use super::gfx::*;
use super::kit::*;
use crate::graph_edit as ge;
use crate::screen_graphs as sg;
use crate::theme;
use crate::widgets::*;
use egui::{self, Vec2};

const TYPE: u16 = 0x010d;
const AMD: u16 = 0x00ff;
const AMF: u16 = 0x0106;
const EQF: u16 = 0x010a;
const EQG: u16 = 0x0104;
const FLTF: u16 = 0x0103;
const FLTW: u16 = 0x0114;
const FLTQ: u16 = 0x010f;
const LAST: u16 = 0x0100;
const DEC: u16 = 0x0102;
const COMMON: [u16; 10] = [TYPE, AMD, AMF, EQF, EQG, FLTF, FLTW, FLTQ, LAST, DEC];

pub fn view() -> Layout {
    Layout(build)
}

/// TRX-SD (type 58), the snare alone: its eight knobs in the order of its page on the DN2.
pub fn trx_sd() -> Layout {
    Layout(|_| {
        let body = [PTCH, DEC, BUMP, BENV].map(C::A);
        let top = [SNAP, TONE, TUNE, CLIP].map(C::A);
        vec![
            vec![Spec::new("Body").gfx(220.0, 80.0, snare_body).row(&body)],
            vec![Spec::new("Snap  ·  Output").gfx(220.0, 80.0, snare_snap).row(&top)],
        ]
    })
}

const PTCH: u16 = 0x00fe;
const BUMP: u16 = 0x0110;
const BENV: u16 = 0x0101;
const SNAP: u16 = 0x0112;
const TONE: u16 = 0x0113;
const TUNE: u16 = 0x0116;
const CLIP: u16 = 0x010d;

/// The drum's swing: PTCH its speed, BUMP and BENV a faster start, DEC how long it rings.
fn snare_body(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (f, bump, fall, dec) = (5.0 + 9.0 * norm(cx, PTCH), 8.0 * norm(cx, BUMP), 0.03 + 0.2 * norm(cx, BENV), 0.06 + 0.5 * norm(cx, DEC));
    guide(&p, r, 0.5);
    let pts: Vec<(f32, f32)> = (0..=160)
        .map(|k| {
            let x = k as f32 / 160.0;
            let turns = f * x + bump * fall * (1.0 - (-x / fall).exp());
            (x, 0.5 + 0.45 * (-x / dec).exp() * (std::f32::consts::TAU * turns).sin())
        })
        .collect();
    plot(&p, r, &pts, false);
}

/// The noise over it: SNAP its level, TONE how fine it is, CLIP squares it.
fn snare_snap(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (level, step, clip) = (norm(cx, SNAP), 1 + (4.0 * (1.0 - norm(cx, TONE))) as u32, 1.0 + 5.0 * norm(cx, CLIP));
    guide(&p, r, 0.5);
    let noise = |k: u32| (((k / step).wrapping_mul(2654435761) >> 16) & 0xff) as f32 / 127.5 - 1.0;
    let pts: Vec<(f32, f32)> = (0..=160u32)
        .map(|k| {
            let x = k as f32 / 160.0;
            (x, 0.5 + 0.45 * (clip * level * (-x / 0.3).exp() * noise(k)).clamp(-1.0, 1.0))
        })
        .collect();
    plot(&p, r, &pts, false);
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let voice: Vec<u16> = cx.machine_ids().into_iter().filter(|i| !COMMON.contains(i) || *i == DEC).collect();
    let cols = vec![
        vec![
            Spec::new("Model").row(&chips(TYPE, 12, 50.0, true)),
            auto_rows(Spec::new("Voice").gfx(150.0, 80.0, voice_env), &voice, 4),
        ],
        vec![
            Spec::new("Amp modulation").gfx(130.0, 70.0, amp_mod).row(&[C::A(AMD), C::A(AMF)]),
            Spec::new("EQ").gfx(130.0, 70.0, eq).row(&[C::A(EQF), C::A(EQG)]),
        ],
        vec![
            Spec::new("Filter  ·  Output").gfx(130.0, 70.0, band).row(&[C::A(FLTF), C::A(FLTW), C::A(FLTQ), C::A(LAST)]),
        ],
    ];
    with_rest(cx, cols, &[])
}

/// The voice's decay (the model's DEC knob).
fn voice_env(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &decay_pts(norm(cx, DEC)), false);
    tag(&p, r, &name(cx, TYPE));
}

/// A decay with a tremolo of AMD depth at AMF rate on it.
fn amp_mod(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (depth, rate) = (norm(cx, AMD), 2.0 + 10.0 * norm(cx, AMF));
    let pts: Vec<(f32, f32)> = decay_pts(0.6)
        .into_iter()
        .map(|(x, y)| (x, y * (1.0 - depth * 0.5 * (1.0 - (std::f32::consts::TAU * rate * x).cos()) / 2.0 * 1.6).max(0.0)))
        .collect();
    plot(&p, r, &pts, false);
}

/// A bell at EQF, up or down with EQG (the middle is flat).
fn eq(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (fc, g) = (0.1 + 0.8 * norm(cx, EQF), (norm(cx, EQG) - 0.5) * 2.0);
    guide(&p, r, 0.5);
    let pts: Vec<(f32, f32)> = (0..=80)
        .map(|k| {
            let x = k as f32 / 80.0;
            (x, 0.5 + 0.4 * g * (-((x - fc) / 0.12).powi(2)).exp())
        })
        .collect();
    plot(&p, r, &pts, false);
}

/// The band filter: base and width, with the Q lifting its edges.
fn band(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let q = norm(cx, FLTQ);
    let mut pts = trapezoid_points(norm(cx, FLTF) * 127.0, norm(cx, FLTW) * 127.0);
    for pt in pts.iter_mut() {
        if pt.1 > 0.0 {
            pt.1 = (pt.1 + 0.15 * q).min(1.0);
        }
    }
    polyline(&p, r, &pts, theme::ACCENT, true);
    if let (Some(b), Some(w)) = (sg::scaled(cx, FLTF, "Base"), sg::scaled(cx, FLTW, "Width")) {
        sg::engine(ui, cx, "md-band", &ge::band_handles(r, &pts, b, w));
    }
}
