// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The live pictures over the knobs of RIFT's pages: one for each page of the ten machines, drawn from the page's own
//! values (sketches of what the knobs do, as the other machines' graphs are). A knob is named by its label on the DN2; a
//! label the machine does not have reads 0.

use super::gfx::*;
use super::kit::Draw;
use crate::theme;
use crate::widgets::*;
use egui::{self, Align2, Color32, FontId, Painter, Pos2, Rect, Stroke, Vec2};
use obclient::catalog::MachineInfo;
use obclient::Catalog;
use std::f32::consts::{PI, TAU};

/// The picture of page `n` of a machine.
pub fn of(type_id: u8, n: u32) -> Option<Draw> {
    Some(match (type_id, n) {
        (36, 1) => exciters,
        (36, 2) => resonators,
        (36, 3) => spectral,
        (36, 4) => onset,
        (37, 1) => ranks,
        (37, 2) => pipes,
        (37, 3) => percussion,
        (37, 4) => breath,
        (38, 1) | (42, 1) | (47, 1) => particles,
        (38, 2) => scrape,
        (38, 3) => voices,
        (38, 4) => gesture,
        (39, 1) => lfos,
        (39, 2) => blocks_a,
        (39, 3) => blocks_b,
        (39, 4) => blocks_c,
        (40, 1) => hit,
        (40, 2) => circuit,
        (40, 3) => charge,
        (40, 4) => network,
        (41, 1) => orbit,
        (41, 2) => land,
        (42, 2) => two_resonators,
        (43, 1) => cluster,
        (43, 2) => body,
        (44, 1) => sweep,
        (44, 2) => lowpass,
        (47, 2) => bands,
        (47, 3) => lives,
        _ => return None,
    })
}

/// The second line of a picture (exciter B, body B, LFO 2).
const SECOND: Color32 = theme::WARN;
const STEPS: usize = 120;

fn machine(cx: &Cx) -> Option<&'static MachineInfo> {
    Catalog::embedded().machine(cx.m.machine_type(cx.track)?)
}

/// The value 0..1 of the knob labelled `short`.
fn at(cx: &Cx, short: &str) -> f32 {
    let p = machine(cx).and_then(|m| m.params.iter().find(|p| p.short == short));
    p.map_or(0.0, |p| norm(cx, p.id))
}

/// The same for the knob in place `knob` ("2A": page 2, place A), whatever its name is now.
fn place(cx: &Cx, knob: &str) -> f32 {
    let p = machine(cx).and_then(|m| m.params.iter().find(|p| p.knob.as_deref() == Some(knob)));
    p.map_or(0.0, |p| norm(cx, p.id))
}

/// The choice the knob labelled `short` shows.
fn pick(cx: &Cx, short: &str) -> String {
    let p = machine(cx).and_then(|m| m.params.iter().find(|p| p.short == short));
    p.map(|p| name(cx, p.id)).unwrap_or_default()
}

/// y = f(x) over the whole well, both 0..1.
fn curve(p: &Painter, r: Rect, color: Color32, f: impl Fn(f32) -> f32) {
    let pts: Vec<(f32, f32)> = (0..=STEPS).map(|k| k as f32 / STEPS as f32).map(|x| (x, f(x).clamp(0.0, 1.0))).collect();
    polyline(p, r, &pts, color, false);
}

/// Noise -1..1 that changes `rate` times over the well.
fn noise(x: f32, rate: f32, seed: u32) -> f32 {
    2.0 * hash01((x * rate) as u32 + seed) - 1.0
}

fn point(r: Rect, x: f32, y: f32) -> Pos2 {
    let r = r.shrink(6.0);
    Pos2::new(r.min.x + r.width() * x, r.max.y - r.height() * y)
}

fn bump(x: f32, at: f32, width: f32) -> f32 {
    (-((x - at) / width).powi(2)).exp()
}

// ------------------------------------------------------------------------------------------------------------ FASCIA

/// One exciter over the note's start: its own motion under the exciter decay.
fn excite(kind: &str, x: f32, dec: f32, dust: f32, tzfm: f32) -> f32 {
    let tail = (-x / (0.05 + 0.6 * dec)).exp();
    match kind {
        "STRIKE" => bump(x, 0.03, 0.035) * 1.6 + 0.3 * tail * (90.0 * x).sin(),
        "BLOW" => (1.0 - (-x / 0.1).exp()) * tail.sqrt() * (0.7 + 0.5 * noise(x, 110.0, 3)),
        "BOW" => (1.0 - (-x / 0.15).exp()) * tail.sqrt() * (2.0 * (x * 12.0).fract() - 1.0),
        "DUST" => if hash01((x * 60.0) as u32 + 40) < 0.08 + 0.5 * dust { tail.sqrt() } else { 0.0 },
        "PULSE" => if (x * 9.0).fract() < 0.2 { tail.sqrt() } else { 0.0 },
        _ => tail.sqrt() * (40.0 * x + 8.0 * tzfm * (17.0 * x).sin()).sin(),
    }
}

/// FASCIA 1: exciter A over exciter B, as loud as the mix makes them.
fn exciters(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (mix, dec, dust, tzfm) = (at(cx, "MIX"), at(cx, "DEC"), at(cx, "DUST"), at(cx, "TZFM"));
    guide(&p, r, 0.5);
    for (short, color, level) in [("TYPB", SECOND, mix), ("TYPA", theme::ACCENT, 1.0 - mix)] {
        let kind = pick(cx, short);
        curve(&p, r, color, |x| 0.5 + 0.48 * level.max(0.08) * excite(&kind, x, dec, dust, tzfm));
    }
}

/// A body's partials over its lowest, as far as they are drawn (sketches: the membrane's and the bar's are the textbook's).
fn ratios(body: &str) -> &'static [f32] {
    match body {
        "MEMB" => &[1.0, 1.59, 2.14, 2.3, 2.65, 2.92, 3.16, 3.5, 3.6],
        "PLATE" => &[1.0, 1.7, 2.5, 3.1, 4.0, 4.9, 5.6, 6.8],
        "BAR" => &[1.0, 2.76, 5.4, 8.9],
        "VIBE" => &[1.0, 4.0, 9.0],
        "CHIME" => &[1.0, 1.5, 2.0, 2.67, 3.4, 4.2, 5.1],
        "BELL" => &[0.5, 1.0, 1.2, 1.5, 2.0, 2.5, 3.0, 4.0],
        "GLASS" => &[1.0, 2.3, 4.2, 6.6, 9.3],
        "TUBE" => &[1.0, 3.0, 5.0, 7.0, 9.0],
        "STRING" => &[1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0],
        _ => &[],
    }
}

/// FASCIA 2: the partials of body A and body B: DAMP takes the high ones, POS the ones with a node there.
fn resonators(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (damp, pos, stretch) = (at(cx, "DAMP"), 0.05 + 0.45 * at(cx, "POS"), 1.0 + 0.3 * (at(cx, "GEOM") - 0.5));
    for (short, color, off) in [("BODB", SECOND, 0.008), ("BODA", theme::ACCENT, 0.0)] {
        for k in ratios(&pick(cx, short)) {
            let h = (-0.18 * k * (0.2 + 1.4 * damp)).exp() * (0.5 + 0.5 * (PI * pos * k).sin().abs());
            bar(&p, r, 0.02 + k.powf(stretch) / 10.5 + off, h, 3.0, color);
        }
    }
}

/// FASCIA 3: the spectrum after the stage: LPG closes it, FORM puts a peak in, SIDE and FOLD add to the top.
fn spectral(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (form, lpg, fold, side) = (at(cx, "FORM"), at(cx, "LPG"), at(cx, "FOLD"), at(cx, "SIDE"));
    let (shift, ring) = (0.25 * (at(cx, "SHIFT") - 0.5), at(cx, "RING"));
    let cut = 1.05 - 0.8 * lpg;
    vguide(&p, r, 0.15 + 0.7 * form, theme::LINE);
    curve(&p, r, theme::ACCENT, |x| {
        let f = x - shift;
        let comb = (f * (60.0 + 60.0 * ring)).sin().abs().powf(1.5);
        let slope = (-f.max(0.0) * (2.6 - 1.8 * fold - 0.5 * side)).exp();
        (0.06 + comb * slope * 0.7 + 0.35 * bump(x, 0.15 + 0.7 * form, 0.08)) / (1.0 + (x / cut).powi(8))
    });
}

/// FASCIA 4: the note's start: ATK's rise, the click on it, BUZZ and WATR on what follows.
fn onset(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (atk, click, buzz, water) = (0.01 + 0.4 * at(cx, "ATK"), at(cx, "CLIK"), at(cx, "BUZZ"), at(cx, "WATR"));
    curve(&p, r, theme::ACCENT, |x| {
        let body = (x / atk).min(1.0) * (-(x - atk).max(0.0) * 2.2).exp() * 0.75;
        body * (1.0 - 0.35 * buzz * (x * 45.0).fract()) * (1.0 - 0.4 * water * (0.5 + 0.5 * (x * 38.0).sin()))
    });
    if click > 0.0 {
        curve(&p, r, SECOND, |x| click * bump(x, 0.02, 0.02));
    }
    caption(&p, r, &format!("{} · {}", pick(cx, "CTYP"), pick(cx, "XMOD")));
}

/// A caption in the well's top right, where the curves are low.
fn caption(p: &Painter, r: Rect, text: &str) {
    p.text(r.right_top() + Vec2::new(-6.0, 4.0), Align2::RIGHT_TOP, text, FontId::proportional(10.5), theme::DIM);
}

// ------------------------------------------------------------------------------------------------------------- ORGAN

/// ORGAN 1: how far each rank is drawn, the deepest on the left.
fn ranks(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    const RANKS: [&str; 7] = ["16FT", "8FT", "4FT", "NAZ", "2FT", "TIER", "1FT"];
    for (i, n) in RANKS.iter().enumerate() {
        let x = (i as f32 + 0.5) / RANKS.len() as f32;
        bar(&p, r, x, 1.0, 14.0, theme::LINE);
        bar(&p, r, x, at(cx, n), 14.0, theme::ACCENT);
    }
}

/// ORGAN 2: a pipe speaks (SPCH) with its chiff, then holds, shaken by the tremulant.
fn pipes(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (chiff, speech, trem, rate) = (at(cx, "CHIFF"), 0.02 + 0.2 * at(cx, "SPCH"), at(cx, "TREM"), 3.0 + 14.0 * at(cx, "RATE"));
    let wind = 0.45 + 0.4 * at(cx, "WIND");
    curve(&p, r, theme::ACCENT, |x| {
        let up = 1.0 - (-x / speech).exp();
        wind * up * (1.0 - 0.5 * trem * (0.5 - 0.5 * (TAU * rate * x).cos())) + 0.5 * chiff * bump(x, speech, speech) * noise(x, 90.0, 11)
    });
}

/// ORGAN 3: the percussion's decay and the key click over the rotor's turn.
fn percussion(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (rotor, speed) = (at(cx, "ROTR"), 2.0 + 10.0 * at(cx, "RSPD"));
    curve(&p, r, SECOND, |x| 0.3 + 0.25 * rotor * (TAU * speed * x).sin());
    let (perc, dec, click) = (at(cx, "PERC"), 0.05 + 0.5 * at(cx, "PDEC"), at(cx, "KCLK"));
    curve(&p, r, theme::ACCENT, |x| (0.9 * perc * (-x / dec).exp()).max(click * bump(x, 0.01, 0.012)));
}

/// ORGAN 4: the breath: BLOM opens it, PRES lifts it, TURB roughens it.
fn breath(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (amount, rough, bloom, press) = (at(cx, "BRTH"), at(cx, "TURB"), 0.02 + 0.5 * at(cx, "BLOM"), at(cx, "PRES"));
    let level = |x: f32| (1.0 - (-x / bloom).exp()) * (0.35 + 0.4 * press);
    curve(&p, r, theme::LINE, level);
    curve(&p, r, theme::ACCENT, |x| level(x) + (0.04 + 0.3 * amount) * noise(x, 40.0 + 80.0 * rough, 23) * (0.3 + 0.7 * rough));
}

// ------------------------------------------------------------------------------------ SILT, SPALL, STRATA, CONTOUR

/// SILT, SPALL, STRATA 1: more DENSITY more grains, more SIZE (GRAIN) larger ones; COHESION and CLUMP draw them together.
fn particles(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let grain = at(cx, "SIZE").max(at(cx, "GRAIN"));
    let pull = 0.8 * at(cx, "COHE").max(at(cx, "CLMP"));
    for n in 0..(4.0 + 90.0 * at(cx, "DENS")) as u32 {
        let (x, y) = (hash01(2 * n + 1), hash01(2 * n + 2));
        let home = (0.5 + (x * 4.0).floor()) / 4.0;
        dot(&p, r, x + (home - x) * pull, y + (0.5 - y) * 0.7 * pull, 0.8 + 2.6 * grain * (0.4 + 0.6 * hash01(n + 500)));
    }
}

/// SILT 2: the rosin-rough surface, pressed in at POS.
fn scrape(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (press, pos) = (at(cx, "PRESS"), 0.08 + 0.84 * at(cx, "POS"));
    let rough = 0.02 + 0.16 * at(cx, "ROSIN").max(at(cx, "SCRAP"));
    let surface = |x: f32| 0.62 - 0.45 * press * bump(x, pos, 0.12) + rough * noise(x, 90.0, 5);
    curve(&p, r, theme::ACCENT, surface);
    dot(&p, r, pos, 0.62 - 0.45 * press + 0.2, 4.0);
}

/// SILT 3: the voices, SPRD apart, each with its vibrato and drift.
fn voices(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let n = 1 + (7.0 * at(cx, "VOICE")).round() as u32;
    let (spread, vib, drift, gliss) = (at(cx, "SPRD"), at(cx, "VIBR"), at(cx, "DRIFT"), at(cx, "GLISS"));
    for k in 0..n {
        let lane = if n == 1 { 0.0 } else { k as f32 / (n - 1) as f32 - 0.5 };
        let phase = hash01(k + 60) * TAU;
        let color = if k == 0 { theme::ACCENT } else { theme::ACCENT.gamma_multiply(0.55) };
        curve(&p, r, color, |x| {
            let glide = 0.35 * gliss * (-x / 0.15).exp() * if k % 2 == 0 { -1.0 } else { 1.0 };
            0.5 + lane * (0.08 + 0.8 * spread) + 0.06 * vib * (30.0 * x + phase).sin() + 0.12 * drift * (4.0 * x + phase).sin() + glide
        });
    }
}

/// SILT 4: the gesture's motion, the material under it.
fn gesture(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (gest, shape) = (pick(cx, "GEST"), pick(cx, "SHAPE"));
    let bend = |y: f32| match shape.as_str() {
        "SOFT" => (PI * y / 2.0).sin(),
        "EXP" => y * y,
        "CHAOTIC" => y,
        _ => y,
    };
    let chaos = if shape == "CHAOTIC" { 0.2 } else { 0.0 };
    curve(&p, r, theme::ACCENT, |x| {
        let y = match gest.as_str() {
            "SCRAPE" => 0.5 + 0.4 * noise(x, 45.0, 9),
            "STACC" => if (x * 6.0).fract() < 0.35 { 1.0 } else { 0.0 },
            "TREMO" => 0.5 + 0.5 * (TAU * 12.0 * x).sin(),
            "SPICC" => (1.0 - (x * 8.0).fract()).powi(3),
            "LEGNO" => (1.0 - (x * 4.0).fract()).powi(6),
            "GLISS" => x,
            "FRACT" => (1.0 - (x * (2.0 + 8.0 * x)).fract()).powi(2),
            "SWELL" => (PI * x).sin(),
            "QUAKE" => (0.5 + 0.5 * noise(x, 70.0, 31)) * (1.0 - x).powf(0.6),
            _ => (x / 0.15).min(1.0) * ((1.0 - x) / 0.25).min(1.0),
        };
        0.06 + 0.8 * bend(y.clamp(0.0, 1.0)) + chaos * noise(x, 60.0, 77)
    });
    caption(&p, r, &pick(cx, "MAT"));
}

/// CONTOUR 1: the orbit over the land: SIZE X / Y, CENTRE X / Y, ROTATION.
fn orbit(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (sx, sy, rot) = (0.3 * at(cx, "SIZX"), 0.3 * at(cx, "SIZY"), TAU * at(cx, "ROT"));
    let (mx, my) = (0.5 + 0.4 * (at(cx, "CNTX") - 0.5), 0.5 + 0.4 * (at(cx, "CNTY") - 0.5));
    guide(&p, r, 0.5);
    vguide(&p, r, 0.5, theme::LINE);
    let pts: Vec<(f32, f32)> = (0..=96)
        .map(|k| {
            let a = TAU * k as f32 / 96.0;
            let (x, y) = (sx * a.cos(), sy * a.sin());
            (mx + x * rot.cos() - y * rot.sin(), my + x * rot.sin() + y * rot.cos())
        })
        .collect();
    plot(&p, r, &pts, false);
}

/// CONTOUR 2: a cut through the land the orbit runs over: SURF's shape, folded, warped and made rough.
fn land(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (surf, morph, warp, fold) = (pick(cx, "SURF"), at(cx, "MORPH"), at(cx, "WARP"), at(cx, "FOLD"));
    let (fm, grit) = (at(cx, "FM"), at(cx, "GRIT"));
    for (k, color) in [theme::LINE, theme::ACCENT.gamma_multiply(0.5), theme::ACCENT].into_iter().enumerate() {
        let depth = 1.0 - k as f32 * 0.5;
        curve(&p, r, color, |x| {
            let t = TAU * (2.0 * x + 0.15 * depth) + 2.0 * warp * (TAU * x).sin() + 3.0 * fm * (TAU * 5.0 * x).sin();
            let s = match surf.as_str() {
                "FOLD" => ((1.0 + 2.5 * morph) * t.sin()).sin(),
                "CHEB" => ((2.0 + 4.0 * morph).round() * t.sin().clamp(-1.0, 1.0).acos()).cos(),
                "FM" => (t + (1.0 + 4.0 * morph) * (2.0 * t).sin()).sin(),
                "RING" => t.sin() * ((2.0 + 3.0 * morph) * t).sin(),
                "EDGE" => (t.sin() * (2.0 + 12.0 * morph)).tanh(),
                "CHAOS" => t.sin() * (1.0 - morph) + morph * noise(x, 50.0, 13),
                "BITS" => { let q = 2.0 + 8.0 * (1.0 - morph); (t.sin() * q).round() / q }
                _ => t.sin() * (1.0 - 0.4 * morph) + 0.4 * morph * (2.0 * t).sin(),
            };
            let s = ((1.0 + 2.0 * fold) * s).sin() / if fold > 0.0 { 1.0 } else { 0.85 };
            0.25 + 0.2 * depth + 0.25 * s + 0.12 * grit * noise(x, 110.0, 41)
        });
    }
}

/// SPALL 2: the particles' spectrum through the two resonators; RING makes them narrower, MIX louder.
fn two_resonators(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (mix, width) = (at(cx, "MIX"), 0.12 - 0.1 * at(cx, "RING"));
    let dry = |x: f32| 0.25 * (1.0 - mix) * (1.0 + 0.5 * noise(x, 80.0, 17));
    for (short, color) in [("FRQB", SECOND), ("FRQA", theme::ACCENT)] {
        let f = 0.06 + 0.88 * at(cx, short);
        curve(&p, r, color, |x| dry(x) + (0.1 + 0.8 * mix) * bump(x, f, width));
    }
    caption(&p, r, &pick(cx, "ALG"));
}

// ------------------------------------------------------------------------------------------------ LIGATURE, JUNCTION

/// LIGATURE 1: the patch's two LFOs, as fast as they run beside each other.
fn lfos(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    guide(&p, r, 0.5);
    for (short, color) in [("LFO2", SECOND), ("LFO1", theme::ACCENT)] {
        let cycles = 0.5 * 30f32.powf(at(cx, short));
        curve(&p, r, color, |x| 0.5 + 0.4 * (TAU * cycles * x).sin());
    }
    caption(&p, r, &pick(cx, "PATCH"));
}

/// Blocks `first`.. of LIGATURE's patch, four boxes: what each one is, and its two settings as bars.
fn blocks(ui: &mut egui::Ui, cx: &Cx, size: Vec2, page: u32) {
    let (p, r) = canvas(ui, size);
    let rows = cx.m.track_view(cx.track).rows;
    let at_knob = |k: &str| rows.iter().find(|r| r.param.knob.as_deref() == Some(k));
    let inner = r.shrink(4.0);
    let w = (inner.width() - 3.0 * 4.0) / 4.0;
    for (k, pair) in ["AB", "CD", "EF", "GH"].into_iter().enumerate() {
        let b = Rect::from_min_size(inner.min + Vec2::new(k as f32 * (w + 4.0), 0.0), Vec2::new(w, inner.height()));
        let knobs: Vec<String> = pair.chars().map(|c| format!("{page}{c}")).collect();
        // "Block 3: Oscillator TUNE"; "Block 3: empty"
        let long = at_knob(&knobs[0]).map(|r| r.param.name.clone()).unwrap_or_default();
        let what = long.split_once(": ").map_or("", |x| x.1);
        let used = !what.is_empty() && what != "empty";
        let kind = what.rsplit_once(' ').map_or(what, |x| x.0);
        p.rect_stroke(b, 3.0, Stroke::new(1.0, if used { theme::ACCENT.gamma_multiply(0.6) } else { theme::LINE }), egui::StrokeKind::Inside);
        let font = FontId::proportional(10.5);
        let text = if used { kind } else { "empty" };
        p.text(b.center_top() + Vec2::new(0.0, 4.0), Align2::CENTER_TOP, crate::knob::fit(&p, text, font.clone(), w - 6.0), font, if used { theme::TEXT } else { theme::DIM });
        if !used {
            continue;
        }
        for (n, knob) in knobs.iter().enumerate() {
            let line = Rect::from_min_size(Pos2::new(b.left() + 6.0, b.bottom() - 14.0 + 6.0 * n as f32), Vec2::new(w - 12.0, 3.0));
            p.rect_filled(line, 1.0, theme::LINE);
            let v = place(cx, knob);
            p.rect_filled(Rect::from_min_size(line.min, Vec2::new(line.width() * v, 3.0)), 1.0, if n == 0 { theme::ACCENT } else { SECOND });
        }
    }
}

fn blocks_a(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    blocks(ui, cx, size, 2);
}

fn blocks_b(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    blocks(ui, cx, size, 3);
}

fn blocks_c(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    blocks(ui, cx, size, 4);
}

/// JUNCTION 1: the hit's decay, PUNCH on its start.
fn hit(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (punch, tau) = (at(cx, "PNCH"), 0.04 + 0.6 * at(cx, "DEC"));
    let env = |x: f32| (-x / tau).exp() * (0.7 + 0.3 * punch * (-x / 0.06).exp());
    curve(&p, r, theme::LINE, env);
    curve(&p, r, theme::ACCENT, |x| 0.5 + 0.48 * env(x) * (TAU * (9.0 * x + 1.6 * punch * (1.0 - (-x / 0.05).exp()))).sin());
    caption(&p, r, &pick(cx, "TYPE"));
}

/// JUNCTION 2: the circuit's eight values along one wire.
fn circuit(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let x = |k: usize| (k as f32 + 0.5) / 8.0;
    p.line_segment([point(r, 0.0, 0.5), point(r, 1.0, 0.5)], Stroke::new(1.0, theme::LINE));
    for (k, c) in "ABCDEFGH".chars().enumerate() {
        let v = place(cx, &format!("2{c}"));
        p.line_segment([point(r, x(k), 0.5), point(r, x(k), 0.05 + 0.9 * v)], Stroke::new(1.5, theme::ACCENT.gamma_multiply(0.6)));
        p.circle_filled(point(r, x(k), 0.05 + 0.9 * v), 3.5, theme::ACCENT);
    }
}

/// JUNCTION 3: the charge pulse: how much, how long, which way, how steep.
fn charge(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (q, long, slew) = (at(cx, "QNTY"), 0.06 + 0.5 * at(cx, "PULS"), 0.004 + 0.2 * at(cx, "SLEW"));
    let (way, mem) = (2.0 * at(cx, "POL") - 1.0, at(cx, "MEM"));
    guide(&p, r, 0.5);
    curve(&p, r, theme::ACCENT, |x| {
        let t = x - 0.08;
        let up = (t / slew).clamp(0.0, 1.0);
        let down = ((t - long) / slew).clamp(0.0, 1.0);
        let rest = 0.4 * mem * if t > long { (-(t - long) / 0.25).exp() } else { 0.0 };
        0.5 + 0.46 * q * way * (up - down + rest * down)
    });
}

/// JUNCTION 4: the network's topology: its nodes and which of them are wired.
fn network(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let topo = pick(cx, "TOPO");
    let ring: Vec<(f32, f32)> = (0..8).map(|k| TAU * k as f32 / 8.0).map(|a| (0.5 + 0.16 * a.cos(), 0.5 + 0.42 * a.sin())).collect();
    let grid = |cols: usize| -> Vec<(f32, f32)> { (0..cols * 2).map(|k| (0.22 + 0.56 * (k % cols) as f32 / (cols - 1) as f32, if k < cols { 0.8 } else { 0.2 })).collect() };
    let (nodes, wires): (Vec<(f32, f32)>, Vec<(usize, usize)>) = match topo.as_str() {
        "RING" => (ring, (0..8).map(|k| (k, (k + 1) % 8)).collect()),
        "LATT" => (grid(5), (0..4).flat_map(|k| [(k, k + 1), (k + 5, k + 6)]).chain((0..5).map(|k| (k, k + 5))).collect()),
        "BRCH" => (vec![(0.2, 0.5), (0.4, 0.8), (0.4, 0.2), (0.6, 0.95), (0.6, 0.65), (0.6, 0.35), (0.6, 0.05)], vec![(0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6)]),
        "BRDG" => (vec![(0.25, 0.5), (0.5, 0.9), (0.5, 0.1), (0.75, 0.5)], vec![(0, 1), (0, 2), (1, 3), (2, 3), (1, 2)]),
        "LAM" => (grid(5), (0..4).flat_map(|k| [(k, k + 1), (k + 5, k + 6)]).collect()),
        _ => ((0..8).map(|k| (0.12 + 0.76 * k as f32 / 7.0, 0.5)).collect(), (0..7).map(|k| (k, k + 1)).collect()),
    };
    for (a, b) in wires {
        p.line_segment([point(r, nodes[a].0, nodes[a].1), point(r, nodes[b].0, nodes[b].1)], Stroke::new(1.5, theme::ACCENT.gamma_multiply(0.6)));
    }
    for (x, y) in nodes {
        p.circle_filled(point(r, x, y), 3.0, theme::ACCENT);
    }
    tag(&p, r, &topo);
    caption(&p, r, &pick(cx, "JUNC"));
}

// ---------------------------------------------------------------------------------------- CONTACT, CHORUS, STRATA 2-3

/// CONTACT 1: hits of the input, the line they must cross (SENS), and the cluster each one starts.
fn cluster(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (gain, line, n) = (0.3 + 0.7 * at(cx, "GAIN"), 0.95 - 0.85 * at(cx, "SENS"), 1 + (6.0 * at(cx, "CLST")).round() as u32);
    guide(&p, r, line);
    for (k, level) in [0.95, 0.45, 0.75, 0.25].into_iter().enumerate() {
        let (x, h) = (0.06 + 0.24 * k as f32, level * gain);
        bar(&p, r, x, h, 3.0, theme::DIM);
        for c in 0..if h >= line { n } else { 0 } {
            bar(&p, r, x + 0.02 + 0.026 * c as f32, h * (1.0 - 0.12 * c as f32), 2.5, theme::ACCENT);
        }
    }
    caption(&p, r, &pick(cx, "SRC"));
}

/// CONTACT 2: the body's partials: SIZE moves them, SPRD stretches them, DAMP and BRIT weigh them.
fn body(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (spread, big, damp, bright) = (0.8 + 0.6 * at(cx, "SPRD"), at(cx, "SIZE"), at(cx, "DAMP"), at(cx, "BRIT"));
    for k in 1..=9u32 {
        let f = (k as f32).powf(spread) * (0.16 - 0.1 * big);
        if f > 1.0 {
            break;
        }
        bar(&p, r, f, (-(k as f32 - 1.0) * (0.1 + 0.5 * damp + 0.3 * (1.0 - bright))).exp(), 4.0, theme::ACCENT);
    }
}

/// CHORUS 1: the delay moving round DEL by DEP, at SPD; FB's repeats behind it.
fn sweep(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (del, dep, cycles, fb) = (0.15 + 0.7 * at(cx, "DEL"), 0.35 * at(cx, "DEP"), 1.0 + 7.0 * at(cx, "SPD"), at(cx, "FB"));
    guide(&p, r, del);
    let line = |x: f32| del + dep * (TAU * cycles * x).sin();
    for k in (1..4).rev() {
        curve(&p, r, theme::ACCENT.gamma_multiply(0.6 * fb.powi(k)), |x| line(x - 0.02 * k as f32) - 0.08 * k as f32);
    }
    curve(&p, r, theme::ACCENT, line);
}

/// CHORUS 2: the lowpass.
fn lowpass(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    polyline(&p, r, &filter_resp("LP12", at(cx, "LP"), 0.0), theme::ACCENT, false);
}

/// STRATA 2: its bands: BLUR widens them, SHFT moves them, BED lays noise under them.
fn bands(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (width, shift, bed) = (0.012 + 0.07 * at(cx, "BLUR"), 0.3 * (at(cx, "SHFT") - 0.5), at(cx, "BED"));
    let (warp, form) = (0.7 + 0.8 * at(cx, "WARP"), 0.15 + 0.7 * at(cx, "FORM"));
    curve(&p, r, theme::DIM, |x| 0.3 * bed * (0.8 + 0.2 * noise(x, 100.0, 51)));
    curve(&p, r, theme::ACCENT, |x| {
        let peaks = (1..=7).map(|k| bump(x, 0.05 + (k as f32 / 7.5).powf(warp) * 0.9 + shift, width) * (0.35 + 0.6 * bump(k as f32 / 7.5, form, 0.3))).fold(0.0, f32::max);
        0.04 + peaks
    });
}

/// STRATA 3: lives of grains: BRTH's rise, DETH's fall, SPRD apart.
fn lives(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (rise, fall, apart) = (0.02 + 0.25 * at(cx, "BRTH"), 0.04 + 0.4 * at(cx, "DETH"), 0.04 + 0.2 * at(cx, "SPRD"));
    for k in (0..4).rev() {
        let start = 0.02 + apart * k as f32;
        let color = if k == 0 { theme::ACCENT } else { theme::ACCENT.gamma_multiply(0.75 - 0.17 * k as f32) };
        curve(&p, r, color, |x| {
            let t = x - start;
            let y = if t < 0.0 { 0.0 } else if t < rise { t / rise } else { (-(t - rise) / fall * 1.8).exp() };
            0.03 + (0.92 - 0.14 * k as f32) * y
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_page_of_every_rift_machine_has_its_picture() {
        for (t, n) in obclient::machines::RIFT {
            let m = Catalog::embedded().machine(t).unwrap();
            for page in 1..=m.pages.len() as u32 {
                assert!(of(t, page).is_some(), "{n} page {page}");
            }
        }
        assert!(of(5, 1).is_none());
    }

    /// Every label a picture asks for is a knob of one of the machines that use it (a label nobody has reads 0).
    #[test]
    fn the_labels_the_pictures_ask_for_exist() {
        let src = include_str!("riftgfx.rs").split("#[cfg(test)]").next().unwrap();
        let known: std::collections::HashSet<&str> = obclient::machines::RIFT.iter().flat_map(|r| &Catalog::embedded().machine(r.0).unwrap().params).map(|p| p.short.as_str()).collect();
        for call in ["at(cx, \"", "pick(cx, \""] {
            for s in src.split(call).skip(1) {
                let label = s.split('"').next().unwrap();
                assert!(known.contains(label), "{label}");
            }
        }
    }
}
