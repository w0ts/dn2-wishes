// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Digitakt II sample machines on the DN2: ONESHOT (8), WERP (9), STRETCH (10), REPITCH (11), GRID (12),
//! SLICE (13), FLEX (17). One family: the sample (slot, play mode, level, tune), the region drawn on a bar (start,
//! end, loop, slice grid, segments), and the recorder every sample machine carries (arm, destination, source ...).

use super::gfx::*;
use super::kit::*;
use crate::theme;
use crate::widgets::*;
use egui::{self, Pos2, Rect, Stroke, Vec2};

const TUNE: u16 = 0x00fe;
const PLAY: u16 = 0x0110;
const SAMP: u16 = 0x0112;
const LEV: u16 = 0x0101;
const STRT: u16 = 0x00ff;
const LEN: u16 = 0x0114;
const LOOP: u16 = 0x0113;
const SEG: u16 = 0x0102;
const MODE: u16 = 0x0111;
const BARS: u16 = 0x0100;
const SLCE: u16 = 0x0113;
const SLEN: u16 = 0x0116;
const GRID: u16 = 0x00ff;
const BUF: u16 = 0x0104;
const ARM: u16 = 0x0107;
const DEST: u16 = 0x0108;
const THRS: u16 = 0x0103;
const SRC: u16 = 0x010d;
const RLEN: u16 = 0x010f;
const CHAN: u16 = 0x0115;
const RSTRT: u16 = 0x010b;

pub fn view() -> Layout {
    Layout(build)
}

fn build(cx: &Cx) -> Vec<Vec<Spec>> {
    let t = cx.m.machine_type(cx.track).unwrap_or(8);
    let mut sample = Spec::new("Sample").row(&[C::A(SAMP), C::A(LEV), C::A(TUNE)]).row(&chips(PLAY, 4, 70.0, true));
    if t == 9 {
        sample = sample.row(&chips(MODE, 4, 70.0, true));
    }
    let region = match t {
        8 | 17 => Spec::new("Region").gfx(230.0, 74.0, region).below().row(&[C::A(STRT), C::A(LEN), C::A(LOOP), C::A(BUF)]),
        9 => Spec::new("Segments").gfx(230.0, 74.0, region).below().row(&[C::A(SEG), C::A(BARS)]),
        10 | 11 => Spec::new("Region  ·  Length").gfx(230.0, 74.0, region).below().row(&[C::A(STRT), C::A(LEN), C::A(BARS)]),
        12 => Spec::new("Slice grid").gfx(230.0, 74.0, region).below().row(&[C::A(GRID), C::A(SLCE), C::A(SLEN)]),
        _ => Spec::new("Slice").gfx(230.0, 74.0, region).below().row(&[C::A(SLCE), C::A(SLEN)]),
    };
    let recorder = Spec::new("Recorder").row(&[C::T(ARM, "Arm"), C::A(DEST), C::A(SRC), C::A(THRS)]).row(&[C::A(RLEN), C::A(CHAN), C::A(RSTRT)]);
    with_rest(cx, vec![vec![sample], vec![region], vec![recorder]], &[])
}

/// The sample as a bar of made-up peaks (the app does not hold the sample): the played part lit, solid markers at
/// its ends, a dotted one at the loop point, grid ticks on GRID, segment ticks on WERP.
fn region(ui: &mut egui::Ui, cx: &Cx, size: Vec2) {
    let (p, r) = canvas(ui, size);
    let t = cx.m.machine_type(cx.track).unwrap_or(8);
    let has = |id: u16| cx.has_machine(id);
    let (mut s, mut e) = (0.0f32, 1.0f32);
    let mut ticks = 0u32;
    let mut mark = None;
    match t {
        12 | 13 => {
            let n = if t == 12 { count_of(&name(cx, GRID)).unwrap_or(16) } else { 16 };
            let k = count_of(&name(cx, SLCE)).unwrap_or(0).max(1).min(n);
            let len = count_of(&name(cx, SLEN)).unwrap_or(1).max(1);
            s = (k - 1) as f32 / n as f32;
            e = (s + len as f32 / n as f32).min(1.0);
            ticks = n;
        }
        9 => ticks = count_of(&name(cx, SEG).replace("1/", "")).unwrap_or(8).min(32),
        _ => {
            s = norm(cx, STRT);
            e = if has(LEN) { (s + norm(cx, LEN)).min(1.0) } else { 1.0 };
            if has(LOOP) && t != 12 && name(cx, PLAY).contains("LOOP") {
                mark = Some(norm(cx, LOOP));
            }
        }
    }
    let a = r.shrink2(Vec2::new(8.0, 10.0));
    let n = (a.width() / 3.0) as usize;
    for i in 0..n {
        let x = i as f32 / n as f32;
        let amp = (0.12 + 0.88 * (-x * 2.2).exp()) * (0.35 + 0.65 * hash01(i as u32 * 7 + 3));
        let lit = x >= s && x <= e;
        let xx = a.min.x + a.width() * x;
        let h = a.height() * 0.5 * amp;
        p.line_segment([Pos2::new(xx, a.center().y - h), Pos2::new(xx, a.center().y + h)], Stroke::new(2.0, if lit { theme::ACCENT } else { theme::LINE }));
    }
    for k in 1..ticks {
        let xx = a.min.x + a.width() * k as f32 / ticks as f32;
        p.line_segment([Pos2::new(xx, a.min.y), Pos2::new(xx, a.max.y)], Stroke::new(1.0, theme::DIM.gamma_multiply(0.5)));
    }
    for x in [s, e] {
        let xx = a.min.x + a.width() * x;
        p.line_segment([Pos2::new(xx, r.min.y + 3.0), Pos2::new(xx, r.max.y - 3.0)], Stroke::new(2.0, theme::TEXT));
    }
    if let Some(l) = mark {
        let xx = a.min.x + a.width() * l;
        let mut y = r.min.y + 3.0;
        while y < r.max.y - 3.0 {
            p.line_segment([Pos2::new(xx, y), Pos2::new(xx, (y + 4.0).min(r.max.y - 3.0))], Stroke::new(1.5, theme::FILT));
            y += 8.0;
        }
    }
    let label = match t {
        9 => format!("segment {}", name(cx, SEG)),
        10 | 11 => format!("{} bar(s)", name(cx, BARS)),
        _ => String::new(),
    };
    if !label.is_empty() {
        tag(&p, Rect::from_min_size(r.min, r.size()), &label);
    }
}
