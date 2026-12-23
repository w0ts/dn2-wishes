// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! ANALOG 2 (type 51): two band-limited oscillators with hard sync, a swarm of copies of the first, noise, drive,
//! a stereo width, plus a legato glide. No filter of its own since Wishes 2.0 (wishes claude/a2nofilt, 2026-12-20): the
//! track's FILTER 1 (an ANALOG type among them) does the filtering.

use super::gfx::*;
use super::kit::*;
use crate::theme;
use crate::widgets::*;
use egui::{self, Vec2};

const WAVE: u16 = 0x00fe;
const DTN: u16 = 0x0102;
const MIX: u16 = 0x0110;
const NOIS: u16 = 0x0101;
const SWRM: u16 = 0x00ff;
const SDTN: u16 = 0x010a;
const DRFT: u16 = 0x0114;
const SYNC: u16 = 0x0104;
const WAV2: u16 = 0x0103;
const SEMI: u16 = 0x0106;
const DRV: u16 = 0x0116;
const WDTH: u16 = 0x010d;
const GLID: u16 = 0x0105;
const GLTY: u16 = 0x0115;
/// The filter it had until Wishes 2.0 (FLT2, CUT, RES, KTR): still in the catalog, never shown.
pub(super) const OLD_FILTER: [u16; 4] = [0x010f, 0x0112, 0x0113, 0x0100];

pub fn view() -> Layout {
    Layout(build)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let cols = vec![
        vec![
            Spec::new("Oscillator 1").gfx(130.0, 74.0, osc1).row(&chips(WAVE, 3, 38.0, true)),
            Spec::new("Oscillator 2").gfx(130.0, 74.0, osc2).pull(Some(SEMI), None).row(&chips(WAV2, 3, 38.0, true)).row(&[C::F(SEMI, "Semitones"), C::F(DTN, "Detune")]).row(&chips(SYNC, 2, 38.0, true)),
        ],
        vec![
            Spec::new("Mix  ·  Noise  ·  Drive").row(&[C::F(MIX, "Osc Mix"), C::F(NOIS, "Noise"), C::F(DRV, "Drive"), C::F(DRFT, "Drift")]),
            Spec::new("Swarm").gfx(130.0, 74.0, swarm).pull(Some(SDTN), None).row(&chips(SWRM, 4, 30.0, true)).row(&[C::F(SDTN, "Spread"), C::F(WDTH, "Width")]),
            Spec::new("Glide").row(&chips(GLTY, 3, 44.0, true)).row(&[C::F(GLID, "Time")]),
        ],
    ];
    with_rest(cx, cols, &OLD_FILTER)
}

fn osc1(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    plot(&p, r, &wave_pts(&name(cx, WAVE), 0.5, 2.5, 140), false);
    tag(&p, r, &name(cx, WAVE));
}

/// Osc 2's wave ("=1" follows osc 1); with SYNC on, a faint marker where osc 1 restarts it.
fn osc2(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let own = name(cx, WAV2);
    let shape = if own == "=1" { name(cx, WAVE) } else { own.clone() };
    let semi = (norm(cx, SEMI) - 0.5) * 2.0;
    let cycles = 2.5 * 2f32.powf(semi * 1.0);
    let synced = name(cx, SYNC) == "ON";
    if synced {
        for k in 1..3 {
            vguide(&p, r, k as f32 / 2.5, theme::FILT.gamma_multiply(0.6));
        }
    }
    plot(&p, r, &wave_pts(&shape, 0.5, cycles, 160), false);
    tag(&p, r, &format!("{own}{}", if synced { " · synced" } else { "" }));
}

/// The osc 1 copies: the middle one and 1..6 copies spread by SDTN.
fn swarm(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let n: usize = name(cx, SWRM).parse().unwrap_or(0);
    let spread = 0.05 + 0.4 * norm(cx, SDTN);
    bar(&p, r, 0.5, 0.8, 4.0, theme::ACCENT);
    for i in 0..n {
        let side = if i % 2 == 0 { 1.0 } else { -1.0 };
        let k = (i / 2 + 1) as f32;
        bar(&p, r, 0.5 + side * spread * k / 3.0, 0.8 - 0.06 * k, 3.0, theme::ACCENT.gamma_multiply(0.6));
    }
    tag(&p, r, &format!("{} copies", n));
}
