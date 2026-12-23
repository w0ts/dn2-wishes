// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! DRONE (type 52): four sine generators whose phases move each other (COUPLE) through a soft cubic (CHARACTER),
//! in a topology (PAIRS, CHAIN, RING); spread ratios, drift, tone, a binaural beat and a legato glide.

use super::gfx::*;
use super::kit::*;
use crate::theme;
use crate::widgets::*;
use egui::{self, Align2, FontId, Stroke, Vec2};

const SPRD: u16 = 0x00fe;
const CPL: u16 = 0x0102;
const TOPO: u16 = 0x0110;
const CHAR: u16 = 0x0101;
const DRFT: u16 = 0x0112;
const TONE: u16 = 0x0113;
const BEAT: u16 = 0x0116;
const DTUN: u16 = 0x0100;
const GLID: u16 = 0x00ff;
const GLTY: u16 = 0x0106;
const OCT: u16 = 0x010a;
const HOLD: u16 = 0x010f;

pub fn view() -> Layout {
    Layout(build)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![Spec::new("Network").gfx(150.0, 110.0, network).row(&chips(TOPO, 3, 44.0, true)).row(&[C::F(SPRD, "Spread"), C::F(CPL, "Couple"), C::F(CHAR, "Character")])],
        vec![
            Spec::new("Generators").gfx(130.0, 80.0, ratios).row(&[C::F(DTUN, "Detune"), C::F(DRFT, "Drift"), C::F(TONE, "Tone"), C::F(BEAT, "Binaural")]),
            Spec::new("Pitch").row(&chips(OCT, 7, 40.0, true)).row(&chips(GLTY, 2, 44.0, true)).row(&[C::F(GLID, "Glide"), C::T(HOLD, "Hold")]),
        ],
    ];
    with_rest(cx, cols, &[])
}

/// The four generators as nodes; the arrows follow the topology and are thicker with COUPLE.
fn network(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let c = r.center();
    let rad = (r.height().min(r.width()) / 2.0 - 16.0).max(10.0);
    let node = |i: usize| c + Vec2::new(-1.0 + 2.0 * (i % 2) as f32, -1.0 + 2.0 * (i / 2) as f32) * Vec2::new(rad * 1.3, rad * 0.75);
    // clockwise order 0,1,3,2 around the box, as generator numbers 0..3
    let ring = [0usize, 1, 3, 2];
    let topo = name(cx, TOPO);
    let edges: Vec<(usize, usize)> = match topo.as_str() {
        "PAIR" => vec![(0, 1), (1, 0), (2, 3), (3, 2)],
        "CHN" => vec![(0, 1), (1, 2), (2, 3)],
        _ => vec![(0, 1), (1, 2), (2, 3), (3, 0)],
    };
    let w = 1.0 + 3.0 * norm(cx, CPL);
    for (a, b) in edges {
        let (pa, pb) = (node(ring[a]), node(ring[b]));
        let d = (pb - pa).normalized();
        let off = Vec2::new(-d.y, d.x) * 3.0;
        let (s, e) = (pa + d * 11.0 + off, pb - d * 11.0 + off);
        p.line_segment([s, e], Stroke::new(w, theme::ACCENT.gamma_multiply(0.8)));
        p.line_segment([e, e - d * 6.0 + Vec2::new(-d.y, d.x) * 3.0], Stroke::new(1.5, theme::ACCENT));
        p.line_segment([e, e - d * 6.0 - Vec2::new(-d.y, d.x) * 3.0], Stroke::new(1.5, theme::ACCENT));
    }
    for k in 0..4 {
        let at = node(ring[k]);
        p.circle_filled(at, 10.0, theme::PANEL);
        p.circle_stroke(at, 10.0, Stroke::new(1.5, theme::ACCENT));
        p.text(at, Align2::CENTER_CENTER, format!("{}", ring[k] + 1), FontId::proportional(11.0), theme::TEXT);
    }
    tag(&p, r, &topo);
}

/// The four ratios 1 : 1 + s/4 : 1 + s/2 : 1 + s as bars across (pitch rises to the right).
fn ratios(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let s = norm(cx, SPRD) * 2.0 - 0.0; // a sketch: the spread's span is the knob's share of the width
    for (i, f) in [0.0f32, 0.25, 0.5, 1.0].iter().enumerate() {
        let x = 0.1 + 0.8 * (f * s / 2.0).min(1.0);
        bar(&p, r, x, 0.85 - 0.12 * i as f32, 4.0, theme::ACCENT.gamma_multiply(1.0 - 0.15 * i as f32));
    }
    tag(&p, r, "ratios");
}
