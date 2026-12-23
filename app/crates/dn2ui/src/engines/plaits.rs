// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! PLAITS (type 55): Mutable Instruments' engines. MODL picks the engine (WS VA FM ADD SWRM NOIS PART STRG MDAL BD SD
//! HH); HARM, TIMB and MORP are its three macro knobs, FINE and TUNE the note.

use super::gfx::*;
use super::kit::*;
use crate::theme;
use crate::widgets::*;
use egui::{self, Vec2};

const HARM: u16 = 0x00fe;
const TIMB: u16 = 0x0102;
const MORP: u16 = 0x0110;
const FINE: u16 = 0x0113;
const TUNE: u16 = 0x0116;
const MODL: u16 = 0x0100;

pub fn view() -> Layout {
    Layout(build)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![
            Spec::new("Engine").row(&chips(MODL, 7, 46.0, true)),
            Spec::new("Macro knobs").gfx(150.0, 110.0, pad).pull(Some(HARM), Some(TIMB)).row(&[C::F(HARM, "Harmonics"), C::F(TIMB, "Timbre"), C::F(MORP, "Morph")]),
        ],
        vec![Spec::new("Note").gfx(110.0, 70.0, pitch).row(&[C::F(TUNE, "Tune"), C::F(FINE, "Fine")])],
    ];
    with_rest(cx, cols, &[])
}

/// HARMONICS across, TIMBRE up; MORPH is the size of the dot (the engine's name in the corner).
fn pad(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let (h, t, m) = (norm(cx, HARM), norm(cx, TIMB), norm(cx, MORP));
    guide(&p, r, 0.5);
    vguide(&p, r, 0.5, theme::LINE);
    dot(&p, r, h, t, 3.0 + 7.0 * m);
    tag(&p, r, &name(cx, MODL));
}

/// The note: the semitone offset and the cents as a position on a ruler.
fn pitch(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    guide(&p, r, 0.5);
    let x = (norm(cx, TUNE) + (norm(cx, FINE) - 0.5) / 49.0).clamp(0.0, 1.0);
    vguide(&p, r, 0.5, theme::LINE);
    vguide(&p, r, x, theme::ACCENT);
    tag(&p, r, &format!("{}  {}", name(cx, TUNE), name(cx, FINE)));
}
