// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The track screen's filter and envelope graphs with their handles (`graph_edit`): what each panel's graph draws and
//! the knobs its points stand for. The panels (`screen.rs`) draw the curve, then call these with the same well.

use crate::graph_edit::{self as ge, Axis, EnvAxes, Handle, Knob};
use crate::pages::Page;
use crate::screen::{knob_of, live_of};
use crate::wedit_ui::{self, WeditUi};
use crate::widgets::{trapezoid_points, Cx};
use egui::{Color32, Rect};

/// The hover line of a handle whose knob cannot be written now.
const RO_TIP: &str = "read-only here: edit on the DN2";

fn stock(cx: &Cx, id: u16, label: &str) -> Option<Axis> {
    Axis::stock(cx, id, label, false)
}

/// A dn2-wishes knob of page `p` as an axis; it is writable while the track's READ is in hand.
fn wish(p: &Page, w: &WeditUi, track: u8, short: &str, label: &str) -> Option<Axis> {
    let (k, item) = (knob_of(p, short)?, wedit_ui::item_for(&p.name, short)?);
    let writable = w.editable(track) && w.native(track, item).is_some();
    let cur = live_of(p, w, track, short);
    Some(Axis { knob: Knob::Wish(item), label: label.to_string(), min: k.min, max: k.max, default: k.default, cur, shown: format!("{}", cur.floor() as i32), writable, scaled: false })
}

fn go(ui: &mut egui::Ui, cx: &Cx, w: Option<&mut WeditUi>, name: &str, hs: &[Handle], color: Color32) {
    let out = ge::run(ui, ui.scope_id().with(("graph", name)), hs, color, RO_TIP);
    ge::apply(out, cx, w);
}

/// BASE / WIDTH's band.
pub fn band(ui: &mut egui::Ui, cx: &Cx, r: Rect, color: Color32) {
    let hs = match (stock(cx, 0x37, "Base"), stock(cx, 0x38, "Width")) {
        (Some(b), Some(w)) => ge::band_handles(r, &trapezoid_points(cx.val(0x37), cx.val(0x38)), b, w),
        _ => Vec::new(),
    };
    go(ui, cx, None, "band", &hs, color);
}

/// FILTER 2's BASE / WIDTH band.
pub fn band2(ui: &mut egui::Ui, cx: &Cx, w: &mut WeditUi, p: &Page, r: Rect, color: Color32) {
    let t = cx.track;
    let hs = match (wish(p, w, t, "BASE", "Base"), wish(p, w, t, "WDTH", "Width")) {
        (Some(b), Some(wd)) => {
            let pts = trapezoid_points(b.graph_now(), wd.graph_now());
            ge::band_handles(r, &pts, b, wd)
        }
        _ => Vec::new(),
    };
    go(ui, cx, Some(w), "band2", &hs, color);
}

/// FILTER's response curve: `freq` and `res` are the filter machine's own two first knobs.
pub fn filter1(ui: &mut egui::Ui, cx: &Cx, r: Rect, color: Color32, (freq, res): (u16, u16), machine: u8, third: f32) {
    // the combs have no corner to hold (as FILTER 2's)
    let hs: Vec<Handle> = match machine {
        3 | 5 => Vec::new(),
        _ => stock(cx, freq, "Freq").map(|f| ge::corner_handle(r, f, stock(cx, res, "Res"), move |f, b| crate::widgets::filter1_points(machine, f, b, third))).into_iter().collect(),
    };
    go(ui, cx, None, "filter1", &hs, color);
}

/// FILTER's envelope (no hold: its knobs are delay, attack, decay, sustain, release).
pub fn filter1_env(ui: &mut egui::Ui, cx: &Cx, r: Rect, color: Color32) {
    let a = EnvAxes { delay: stock(cx, 0x2f, "Delay"), atk: stock(cx, 0x30, "Attack"), dec: stock(cx, 0x31, "Decay"), sus: stock(cx, 0x32, "Sustain"), rel: stock(cx, 0x33, "Release"), hold: None };
    go(ui, cx, None, "filter1env", &ge::adsr_handles(r, a), color);
}

/// AMP's envelope.
pub fn amp_env(ui: &mut egui::Ui, cx: &Cx, r: Rect, color: Color32, adsr: bool) {
    let a = EnvAxes { delay: stock(cx, 0x40, "Delay"), atk: stock(cx, 0x41, "Attack"), hold: stock(cx, 0x42, "Hold"), dec: stock(cx, 0x43, "Decay"), ..Default::default() };
    // AHD: no sustain or release handles (ENV2's AHD the same)
    let a = if adsr { EnvAxes { sus: stock(cx, 0x44, "Sustain"), rel: stock(cx, 0x45, "Release"), ..a } } else { a };
    go(ui, cx, None, "amp", &ge::adsr_handles(r, a), color);
}

/// FILTER 2's response curve of type `ty`: types with a corner (not OFF, not the combs) get a handle.
pub fn filter2(ui: &mut egui::Ui, cx: &Cx, w: &mut WeditUi, p: &Page, ty: usize, r: Rect, color: Color32) {
    let hs: Vec<Handle> = match (ty, wish(p, w, cx.track, "FREQ", "Freq")) {
        (0 | 4 | 6, _) | (_, None) => Vec::new(),
        (_, Some(f)) => {
            let g = wish(p, w, cx.track, "G", "G").map_or(0.0, |a| a.graph_now());
            vec![ge::corner_handle(r, f, wish(p, w, cx.track, "RES", "Res"), move |f, r| crate::widgets::filter2_points_g(ty, f, r, g))]
        }
    };
    go(ui, cx, Some(w), "filter2", &hs, color);
}

/// FILTER 2's envelope.
pub fn filter2_env(ui: &mut egui::Ui, cx: &Cx, w: &mut WeditUi, p: &Page, r: Rect, color: Color32) {
    let t = cx.track;
    let a = EnvAxes { delay: wish(p, w, t, "DEL", "Delay"), atk: wish(p, w, t, "ATK", "Attack"), dec: wish(p, w, t, "DEC", "Decay"), sus: wish(p, w, t, "SUS", "Sustain"), rel: wish(p, w, t, "REL", "Release"), hold: None };
    go(ui, cx, Some(w), "filter2env", &ge::adsr_handles(r, a), color);
}

/// ENV2's envelope: AHD (attack, hold, decay) or ADSR (attack, decay, sustain, release), by its MODE.
pub fn env2(ui: &mut egui::Ui, cx: &Cx, w: &mut WeditUi, p: &Page, adsr: bool, r: Rect, color: Color32) {
    let t = cx.track;
    let a = if adsr {
        EnvAxes { atk: wish(p, w, t, "ATK", "Attack"), dec: wish(p, w, t, "DEC", "Decay"), sus: wish(p, w, t, "SUS", "Sustain"), rel: wish(p, w, t, "REL", "Release"), ..Default::default() }
    } else {
        EnvAxes { atk: wish(p, w, t, "ATK", "Attack"), hold: wish(p, w, t, "HOLD", "Hold"), dec: wish(p, w, t, "DEC", "Decay"), ..Default::default() }
    };
    go(ui, cx, Some(w), "env2", &ge::adsr_handles(r, a), color);
}

/// An engine view's graph: its handles, in the accent colour (`name` tells it from the other graphs of the page).
pub fn engine(ui: &mut egui::Ui, cx: &Cx, name: &str, hs: &[Handle]) {
    go(ui, cx, None, name, hs, crate::theme::ACCENT);
}

/// A stock knob scaled over its range as an engine graph draws it (`norm * 127`).
pub fn scaled(cx: &Cx, id: u16, label: &str) -> Option<Axis> {
    Axis::stock(cx, id, label, true)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::model::Model;
    use egui::{Pos2, Vec2};
    use std::cell::RefCell;

    #[test]
    fn dragging_the_amp_attack_handle_writes_only_the_attack() {
        let m = Model::new(obclient::Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap());
        let (edits, at) = (RefCell::new(Vec::new()), RefCell::new(Vec::new()));
        let mut h = egui_kittest::Harness::builder().with_size(Vec2::new(400.0, 200.0)).build_ui(|ui| {
            let mut cx = Cx::new(&m, 3);
            let (p, r) = crate::widgets::well(ui, Vec2::new(300.0, 80.0));
            let env = crate::widgets::adsr_points(cx.val(0x40), cx.val(0x41), cx.val(0x42), cx.val(0x43), cx.val(0x44), cx.val(0x45));
            crate::widgets::polyline(&p, r, &env, crate::theme::AMPC, true);
            amp_env(ui, &cx, r, crate::theme::AMPC, true);
            cx.flush_late();
            edits.borrow_mut().extend(cx.edits.clone());
            *at.borrow_mut() = vec![crate::widgets::plot_at(r, env[2].0, env[2].1)];
        });
        h.run();
        let from: Pos2 = at.borrow()[0];
        h.hover_at(from);
        h.run();
        h.drag_at(from);
        h.run();
        edits.borrow_mut().clear();
        h.hover_at(from + Vec2::new(40.0, 0.0));
        h.run();
        let moved = edits.borrow().clone();
        assert!(moved.iter().any(|e| e.0 == 0x41), "attack written: {moved:?}");
        assert!(moved.iter().all(|e| e.0 == 0x41), "only attack: {moved:?}");
    }
}
