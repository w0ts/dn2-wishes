// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The send FX views (DELAY / REVERB / CHORUS, each opened by a click on its strip) and the master compressor /
//! overdrive panel (beside the mixer in the MASTER view). Every value is kit-wide (the kit's FX
//! block, `obclient::send::kit_fx_cell`), live with the DN2's changes, written with class 09 (track field 0x10).
//! The pictures are drawn from the values: echo taps from time / feedback / ping-pong, filter bands, the decay and
//! shelving curves, the chorus sweep, the compressor's transfer curve.

use crate::model::Model;
use crate::theme;
use crate::view::FxKind;
use crate::wedit_ui::{ChoiceSpec, KnobSpec, WeditUi};
use crate::widgets::*;
use egui::{self, Pos2, Rect, RichText, Stroke, Vec2};
use wishmidi::wedit::{KitItem, WeditItem, ACTIVE_TRACK};

const GAP: f32 = 8.0;
const ROW_H: f32 = 372.0;

/// A band-pass shape from a high-pass and a low-pass value (0..127 each).
pub fn band_points(hp: f32, lp: f32) -> Vec<(f32, f32)> {
    let (h, l) = ((hp / 127.0).clamp(0.0, 1.0), (lp / 127.0).clamp(0.0, 1.0));
    let (a, b) = (h * 0.85, (0.15 + l * 0.85).max(h * 0.85 + 0.02));
    let slope = ((b - a) * 0.3).min(0.08);
    vec![(0.0, 0.05), (a, 0.05), (a + slope, 0.85), (b - slope, 0.85), (b, 0.05), (1.0, 0.05)]
}

/// Echo taps: (time 0..1, height, left?) for delay time, feedback (0..127) and ping-pong.
pub fn echo_taps(time: f32, feedback: f32, pingpong: bool) -> Vec<(f32, f32, bool)> {
    let step = 0.04 + (time / 127.0).clamp(0.0, 1.0) * 0.3;
    let fb = (feedback / 127.0).clamp(0.0, 0.99);
    let mut out = Vec::new();
    let (mut x, mut h, mut left) = (0.02, 1.0f32, true);
    while x <= 1.0 && h > 0.03 && out.len() < 64 {
        out.push((x, h, left));
        x += step;
        h *= fb.max(0.05);
        if pingpong {
            left = !left;
        }
    }
    out
}

/// A compressor's transfer curve (input -> output, both 0..1) from THR (0..127) and the ratio.
pub fn comp_points(thr: f32, ratio: f32) -> Vec<(f32, f32)> {
    let t = (thr / 127.0).clamp(0.0, 1.0);
    let r = ratio.max(1.0);
    vec![(0.0, 0.0), (t, t), (1.0, t + (1.0 - t) / r)]
}

const KIT_RO_TIP: &str = "read-only here: set on the DN2 (needs Wishes live protocol 19)";

/// Whether the kit FX's picked TYPE (command 90, area 5; `names` are the values 0, 1, 2) is one of Wishes' own:
/// its second page's knobs do something.
fn kit_ours(w: &WeditUi, item: KitItem, names: &[&str]) -> bool {
    w.value(ACTIVE_TRACK, WeditItem::Kit(item)).is_some_and(|v| names.get(v as usize) != Some(&"STOCK"))
}

/// The kit FX's TYPE in its panel's title bar, a grid with icons; STOCK shows the stock effect's own name (the
/// User, 2026-12-20: "the type should also be at the top (general rule!) with icons").
fn kit_head(ui: &mut egui::Ui, w: &mut WeditUi, rect: Rect, title: &str, item: KitItem, names: &[&str], stock: &str) {
    let options = names.iter().enumerate().map(|(i, n)| (i as u16, if *n == "STOCK" { stock.to_string() } else { n.to_string() })).collect();
    let spec = ChoiceSpec { label: "TYPE".into(), item: WeditItem::Kit(item), cell: Cell::for_width(84.0), options, short: None, fallback: None, ro_tip: KIT_RO_TIP.into(), effects: false };
    title_bar(ui, rect, title, |ui| w.head_choice(ui, ACTIVE_TRACK, &spec));
}

/// Under a kit FX's knobs: why its TYPE cannot be read, while it cannot.
fn kit_note(ui: &mut egui::Ui, w: &WeditUi) {
    if !w.editable(ACTIVE_TRACK) {
        ui.label(RichText::new(crate::inserts::NOT_READABLE).size(12.0).color(theme::DIM));
    }
}

/// At the end of the TYPE row: the picked effect does not fit on the DN2.
fn kit_room(ui: &mut egui::Ui, w: &WeditUi, item: KitItem, names: &[&str]) {
    let picked = w.value(ACTIVE_TRACK, WeditItem::Kit(item)).and_then(|v| names.get(v as usize));
    // LONG runs FDN8's code (measured 2026-12-19)
    let code = picked.map(|n| if *n == "LONG" { "FDN8" } else { n });
    if crate::inserts::effects().iter().any(|e| Some(e.name.as_str()) == code && w.full.contains(&e.ty)) {
        ui.label(RichText::new("no room on the DN2: it does not run").size(12.0).color(theme::WARN));
    }
}

/// A kit FX page-2 knob (command 90, area 5), 0..127.
fn kit_knob(ui: &mut egui::Ui, w: &mut WeditUi, item: KitItem, label: &str, name: &str, enabled: bool) {
    w.knob(ui, ACTIVE_TRACK, &KnobSpec { label: label.into(), name: name.into(), item: WeditItem::Kit(item), cell: Cell::for_width(68.0), min: 0.0, max: 127.0, default: 0.0, names: None, fallback: None, enabled, ro_tip: if w.editable(ACTIVE_TRACK) { "the STOCK effect has no second page".into() } else { KIT_RO_TIP.into() } });
}

fn delay_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect) {
    panel_at(ui, rect, "DELAY", theme::FILT, |ui| {
        let (p, r) = well(ui, Vec2::new(ui.available_width(), 96.0));
        let mid = r.center().y;
        p.line_segment([Pos2::new(r.min.x + 4.0, mid), Pos2::new(r.max.x - 4.0, mid)], Stroke::new(1.0, theme::LINE));
        for (x, h, left) in echo_taps(cx.val(0x77), cx.val(0x7a), cx.val(0x78) >= 0.5) {
            let px = r.min.x + 6.0 + x * (r.width() - 12.0);
            let dy = h * (r.height() / 2.0 - 8.0);
            let y = if left { mid - dy } else { mid + dy };
            p.line_segment([Pos2::new(px, mid), Pos2::new(px, y)], Stroke::new(2.0, theme::FILT));
            p.circle_filled(Pos2::new(px, y), 2.5 + 2.0 * h, theme::FILT);
        }
        p.text(r.left_top() + Vec2::new(6.0, 8.0), egui::Align2::LEFT_CENTER, "L", egui::FontId::proportional(10.0), theme::DIM);
        p.text(r.left_bottom() + Vec2::new(6.0, -8.0), egui::Align2::LEFT_CENTER, "R", egui::FontId::proportional(10.0), theme::DIM);
        ui.horizontal(|ui| {
            let ours = kit_ours(w, KitItem::Delay, &["XDLY", "STOCK"]);
            for (p, l, n) in [(1, "Slew", "Delay page 2 B: slew"), (2, "Knee", "Delay page 2 C: knee"), (3, "Width", "Delay page 2 D: width"), (4, "Input", "Delay page 2 E: input")] {
                kit_knob(ui, w, KitItem::DelayP2(p), l, n, ours);
            }
            kit_room(ui, w, KitItem::Delay, &["XDLY", "STOCK"]);
        });
        kit_note(ui, w);
        ui.horizontal(|ui| {
            for (id, l) in [(0x77, "Time"), (0x79, "Width"), (0x7a, "Feedback")] {
                field(ui, cx, id, l);
            }
            toggle(ui, cx, 0x78, "Ping-pong");
        });
        ui.horizontal(|ui| {
            let (p, r) = well(ui, Vec2::new(120.0, 44.0));
            polyline(&p, r, &band_points(cx.val(0x7b), cx.val(0x7c)), theme::FILT, true);
            for (id, l) in [(0x7b, "HP filter"), (0x7c, "LP filter"), (0x7d, "Reverb"), (0x7f, "Volume")] {
                field(ui, cx, id, l);
            }
        });
    });
    kit_head(ui, w, rect, "DELAY", KitItem::Delay, &["XDLY", "STOCK"], "DELAY");
}

/// The reverb tail: exponential decay over the pre-delay.
fn decay_points(pre: f32, dec: f32) -> Vec<(f32, f32)> {
    let p0 = (pre / 127.0) * 0.3;
    let k = 1.5 + (1.0 - (dec / 127.0).clamp(0.0, 1.0)) * 12.0;
    let mut v = vec![(0.0, 0.0), (p0, 0.0), (p0, 0.95)];
    for i in 1..=24 {
        let x = p0 + (1.0 - p0) * i as f32 / 24.0;
        v.push((x, 0.95 * (-k * (x - p0)).exp()));
    }
    v
}

/// The feedback shelving: flat, then a step at FREQ to the level GAIN sets.
fn shelf_points(freq: f32, gain: f32) -> Vec<(f32, f32)> {
    let f = (freq / 127.0).clamp(0.05, 0.95);
    let g = 0.15 + (gain / 127.0).clamp(0.0, 1.0) * 0.7;
    vec![(0.0, 0.85), (f - 0.05, 0.85), (f + 0.05, g), (1.0, g)]
}

fn reverb_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect) {
    panel_at(ui, rect, "REVERB", theme::MODC, |ui| {
        let (p, r) = well(ui, Vec2::new(ui.available_width(), 96.0));
        polyline(&p, r, &decay_points(cx.val(0x82), cx.val(0x83)), theme::MODC, false);
        ui.horizontal(|ui| {
            let ours = kit_ours(w, KitItem::Reverb, &["FDN8", "STOCK", "LONG"]);
            for (p, l, n) in [(0, "Diffusion", "Reverb page 2 A: diffusion"), (1, "Width", "Reverb page 2 B: width"), (2, "Freeze", "Reverb page 2 C: freeze")] {
                kit_knob(ui, w, KitItem::ReverbP2(p), l, n, ours);
            }
            kit_room(ui, w, KitItem::Reverb, &["FDN8", "STOCK", "LONG"]);
        });
        kit_note(ui, w);
        ui.horizontal(|ui| {
            for (id, l) in [(0x82, "Pre-delay"), (0x83, "Decay"), (0x89, "Volume")] {
                field(ui, cx, id, l);
            }
        });
        ui.horizontal(|ui| {
            let (p, r) = well(ui, Vec2::new(90.0, 44.0));
            polyline(&p, r, &shelf_points(cx.val(0x84), cx.val(0x85)), theme::MODC, true);
            field(ui, cx, 0x84, "Shelf freq");
            field(ui, cx, 0x85, "Shelf gain");
            let (p, r) = well(ui, Vec2::new(90.0, 44.0));
            polyline(&p, r, &band_points(cx.val(0x86), cx.val(0x87)), theme::MODC, true);
            field(ui, cx, 0x86, "HP filter");
            field(ui, cx, 0x87, "LP filter");
        });
    });
    kit_head(ui, w, rect, "REVERB", KitItem::Reverb, &["FDN8", "STOCK", "LONG"], "REVERB");
}

fn chorus_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect) {
    panel_at(ui, rect, "CHORUS", theme::AMPC, |ui| {
        // the sweep: a sine whose depth and speed follow DPTH / SPD, drawn twice apart by WIDTH
        let (p, r) = well(ui, Vec2::new(ui.available_width(), 96.0));
        let (d, s, wd) = (cx.val(0x6e) / 127.0, 1.0 + cx.val(0x6f) / 127.0 * 6.0, cx.val(0x71) / 127.0);
        for (phase, color) in [(0.0f32, theme::AMPC), (wd * std::f32::consts::PI, theme::AMPC.gamma_multiply(0.5))] {
            let pts: Vec<(f32, f32)> = (0..=64).map(|i| i as f32 / 64.0).map(|x| (x, 0.5 + 0.42 * d * (x * s * std::f32::consts::TAU + phase).sin())).collect();
            polyline(&p, r, &pts, color, false);
        }
        ui.horizontal(|ui| {
            kit_room(ui, w, KitItem::Chorus, &["STOCK", "JUNO"]);
        });
        kit_note(ui, w);
        ui.horizontal(|ui| {
            for (id, l) in [(0x6e, "Depth"), (0x6f, "Speed"), (0x71, "Width"), (0x70, "HP filter")] {
                field(ui, cx, id, l);
            }
        });
        ui.horizontal(|ui| {
            for (id, l) in [(0x72, "Delay"), (0x73, "Reverb"), (0x75, "Volume")] {
                field(ui, cx, id, l);
            }
        });
    });
    kit_head(ui, w, rect, "CHORUS", KitItem::Chorus, &["STOCK", "JUNO"], "CHORUS");
}

/// The ratio a RAT value reads as ("4.00" -> 4.0), from the DN2's display rule.
fn ratio_of(cx: &Cx) -> f32 {
    let Some(i) = cx.info(0xa4) else { return 4.0 };
    let v = i.value.unwrap_or(i.default);
    i.text(v).trim_end_matches(":1").parse::<f32>().unwrap_or(1.0 + v)
}

/// The master compressor / overdrive panel: the MASTER view puts it beside the mixer. The fields wrap, so it
/// holds from a narrow rect (the 960 minimum) up to a wide one.
pub(crate) fn master_panel(ui: &mut egui::Ui, cx: &mut Cx, rect: Rect) {
    panel_at(ui, rect, "COMPRESSOR  ·  OVERDRIVE", theme::ACCENT, |ui| {
        let (p, r) = well(ui, Vec2::new(ui.available_width(), 110.0));
        p.line_segment([r.left_bottom(), r.right_top()], Stroke::new(1.0, theme::LINE));
        polyline(&p, r, &comp_points(cx.val(0xa0), ratio_of(cx)), theme::ACCENT, true);
        ui.add_space(4.0);
        ui.horizontal_wrapped(|ui| {
            for (id, l) in [(0xa0, "Threshold"), (0xa4, "Ratio"), (0xa1, "Attack"), (0xa2, "Release"), (0xa3, "Makeup"), (0xa8, "Dry/wet"), (0xa7, "SC filter")] {
                field(ui, cx, id, l);
            }
            field_w(ui, cx, 0xa6, "SC source", 96.0);
        });
        ui.add_space(4.0);
        ui.horizontal_wrapped(|ui| {
            field(ui, cx, 0x9e, "Overdrive");
            field(ui, cx, 0xa9, "Pattern vol");
        });
        ui.add(egui::Label::new(RichText::new("kit-wide values; written with class 09").size(11.0).color(theme::DIM)).wrap());
    });
}

/// The send FX view (a click on any return strip): DELAY, REVERB and CHORUS side by side on one page (the User,
/// 2026-12-20: "the 3 return effect could fit on one common page"); a narrow window puts them under each other.
/// Returns the edits (track 0: kit FX ids are routed by id, not by track).
pub fn fx_view(ui: &mut egui::Ui, m: &Model, _kind: FxKind, w: &mut WeditUi) -> Vec<(u8, u16, u16)> {
    let mut cx = Cx::new(m, 0);
    ui.label(RichText::new(format!("RETURN FX  ·  {}", m.kit.name)).size(20.0).strong().color(theme::TEXT));
    w.show_note(ui);
    ui.add_space(4.0);
    ui.spacing_mut().item_spacing = Vec2::new(GAP, GAP);
    let width = ui.available_width();
    let (spots, total) = crate::pack::pack(&[(FX_PANEL_W, ROW_H); 3], width, GAP);
    let (area, _) = ui.allocate_exact_size(Vec2::new(width, total), egui::Sense::hover());
    let at = |i: usize| Rect::from_min_size(area.min + Vec2::new(spots[i].x, spots[i].y), Vec2::new(spots[i].w, spots[i].h));
    delay_panel(ui, &mut cx, w, at(0));
    reverb_panel(ui, &mut cx, w, at(1));
    chorus_panel(ui, &mut cx, w, at(2));
    cx.edits.into_iter().map(|(id, v)| (0, id, v)).collect()
}

/// The narrowest a send FX panel holds its widest row (REVERB's two small graphs and four knobs).
const FX_PANEL_W: f32 = 520.0;

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn echo_taps_decay_and_alternate_in_pingpong() {
        let t = echo_taps(32.0, 64.0, true);
        assert!(t.len() > 2);
        assert!(t.windows(2).all(|w| w[1].1 < w[0].1 && w[1].0 > w[0].0 && w[1].2 != w[0].2));
        assert!(echo_taps(32.0, 64.0, false).iter().all(|x| x.2));
        assert!(echo_taps(0.0, 127.0, false).len() <= 64);
    }

    #[test]
    fn compressor_curve_bends_at_the_threshold() {
        let c = comp_points(63.5, 4.0);
        assert_eq!(c[1], (0.5, 0.5));
        assert!((c[2].1 - 0.625).abs() < 1e-6);
        assert_eq!(comp_points(127.0, 4.0)[2], (1.0, 1.0));
    }

    #[test]
    fn band_stays_ordered() {
        for (h, l) in [(0.0, 127.0), (127.0, 0.0), (64.0, 64.0)] {
            let b = band_points(h, l);
            assert!(b.windows(2).all(|w| w[1].0 >= w[0].0), "{h} {l}");
        }
    }
}
