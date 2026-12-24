// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The send FX views (DELAY / REVERB / CHORUS, each opened by a click on its strip) and the master compressor /
//! overdrive panel (beside the mixer in the MASTER view). Every value is kit-wide (the kit's FX
//! block, `obclient::send::kit_fx_cell`), live with the DN2's changes, written with class 09 (track field 0x10).
//! The pictures are drawn from the values: echo taps from time / feedback / ping-pong, filter bands, the decay and
//! shelving curves, the chorus sweep, the compressor's transfer curve. The send FX pictures are edited by dragging
//! their handles (`fx_handles`, `graph_edit`).

use crate::fx_handles as fxh;
use crate::graph_edit::{self as ge, Axis, Handle};
use crate::model::Model;
use crate::theme;
use crate::view::FxKind;
use crate::wedit_ui::{ChoiceSpec, KnobSpec, WeditUi};
use crate::widgets::*;
use egui::{self, Pos2, Rect, RichText, Stroke, Vec2};
use wishmidi::wedit::{KitItem, WeditItem, ACTIVE_TRACK};

const GAP: f32 = 8.0;
/// A knob row and the gap above it.
const ROW: f32 = FIELD_H + 4.0;
/// A send FX panel's title and bottom margin (`panel_at`).
const FRAME_H: f32 = 32.0;
/// The least height of a panel's picture; it takes what a taller row leaves over.
const GRAPH_H: f32 = 88.0;
/// DELAY's four knobs and its page-2 four in one row (inside width).
const DELAY_ONE_ROW_W: f32 = 8.0 * 68.0 + 7.0 * 6.0 + PAGE2_SPACE;
/// The space before the page-2 knobs when they share the row.
const PAGE2_SPACE: f32 = 12.0;
/// CHORUS with its picture beside its seven knobs, and the knobs' width there.
const CHORUS_WIDE_W: f32 = 760.0;
const CHORUS_KNOBS_W: f32 = 7.0 * 68.0 + 6.0 * 6.0;
/// The hover line of a handle whose value cannot be written.
const RO_TIP: &str = "read-only here: set on the DN2";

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

/// At the right of a panel's title bar: why its TYPE cannot be read, or that the picked effect does not fit on the
/// DN2 (no row of its own).
fn kit_status(ui: &mut egui::Ui, w: &WeditUi, rect: Rect, title: &str, item: KitItem, names: &[&str]) {
    let picked = w.value(ACTIVE_TRACK, WeditItem::Kit(item)).and_then(|v| names.get(v as usize));
    // LONG runs FDN8's code (measured 2026-12-19)
    let code = picked.map(|n| if *n == "LONG" { "FDN8" } else { n });
    let (text, color) = if !w.editable(ACTIVE_TRACK) {
        (crate::inserts::NOT_READABLE, theme::DIM)
    } else if crate::inserts::effects().iter().any(|e| Some(e.name.as_str()) == code && w.full.contains(&e.ty)) {
        ("no room on the DN2: it does not run", theme::WARN)
    } else {
        return;
    };
    title_bar_right(ui, rect, title, |ui| {
        ui.label(RichText::new(text).size(12.0).color(color));
    });
}

/// A kit FX page-2 knob (command 90, area 5), 0..127.
fn kit_knob(ui: &mut egui::Ui, w: &mut WeditUi, item: KitItem, label: &str, name: &str, enabled: bool) {
    w.knob(ui, ACTIVE_TRACK, &KnobSpec { label: label.into(), name: name.into(), item: WeditItem::Kit(item), cell: Cell::for_width(68.0), min: 0.0, max: 127.0, default: 0.0, names: None, fallback: None, enabled, ro_tip: if w.editable(ACTIVE_TRACK) { "the STOCK effect has no second page".into() } else { KIT_RO_TIP.into() } });
}

/// A picture's handles: hit-test, drag, write through the same ids as the fields.
fn graph(ui: &mut egui::Ui, cx: &Cx, name: &str, handles: &[Handle], color: egui::Color32) {
    let out = ge::run(ui, ui.scope_id().with(("graph", name)), handles, color, RO_TIP);
    ge::apply(out, cx, None);
}

fn axis(cx: &Cx, id: u16, label: &str) -> Option<Axis> {
    Axis::stock(cx, id, label, false)
}

/// A panel's picture across its width, as high as `rows` knob rows leave it.
fn picture(ui: &mut egui::Ui, rows: usize) -> (egui::Painter, Rect) {
    let h = (ui.available_height() - rows as f32 * ROW).max(GRAPH_H);
    well(ui, Vec2::new(ui.available_width(), h))
}

/// A HP / LP band picture with its two handles.
fn band(ui: &mut egui::Ui, cx: &Cx, name: &str, width: f32, (hp, lp): (u16, u16), color: egui::Color32) {
    let (p, r) = well(ui, Vec2::new(width, FIELD_H));
    polyline(&p, r, &band_points(cx.val(hp), cx.val(lp)), color, true);
    let hs = match (axis(cx, hp, "HP filter"), axis(cx, lp, "LP filter")) {
        (Some(h), Some(l)) => fxh::band(r, &band_points(cx.val(hp), cx.val(lp)), h, l),
        _ => Vec::new(),
    };
    graph(ui, cx, name, &hs, color);
}

fn delay_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect) {
    panel_at(ui, rect, "DELAY", theme::FILT, |ui| {
        let one_row = ui.available_width() >= DELAY_ONE_ROW_W;
        let (p, r) = picture(ui, if one_row { 2 } else { 3 });
        let mid = r.center().y;
        p.line_segment([Pos2::new(r.min.x + 4.0, mid), Pos2::new(r.max.x - 4.0, mid)], Stroke::new(1.0, theme::LINE));
        let pingpong = cx.val(0x78) >= 0.5;
        for (x, h, left) in echo_taps(cx.val(0x77), cx.val(0x7a), pingpong) {
            let at = fxh::tap_pos(r, x, h, left);
            p.line_segment([Pos2::new(at.x, mid), at], Stroke::new(2.0, theme::FILT));
            p.circle_filled(at, 2.5 + 2.0 * h, theme::FILT);
        }
        p.text(r.left_top() + Vec2::new(6.0, 8.0), egui::Align2::LEFT_CENTER, "L", egui::FontId::proportional(10.0), theme::DIM);
        p.text(r.left_bottom() + Vec2::new(6.0, -8.0), egui::Align2::LEFT_CENTER, "R", egui::FontId::proportional(10.0), theme::DIM);
        if let (Some(t), Some(f)) = (axis(cx, 0x77, "Time"), axis(cx, 0x7a, "Feedback")) {
            graph(ui, cx, "echo", &[fxh::echo(r, t, f, pingpong)], theme::FILT);
        }
        let ours = kit_ours(w, KitItem::Delay, &["XDLY", "STOCK"]);
        let page2 = |ui: &mut egui::Ui, w: &mut WeditUi| {
            for (p, l, n) in [(1, "Slew", "Delay page 2 B: slew"), (2, "Knee", "Delay page 2 C: knee"), (3, "Width", "Delay page 2 D: width"), (4, "Input", "Delay page 2 E: input")] {
                kit_knob(ui, w, KitItem::DelayP2(p), l, n, ours);
            }
        };
        let main = |ui: &mut egui::Ui, cx: &mut Cx| {
            for (id, l) in [(0x77, "Time"), (0x79, "Width"), (0x7a, "Feedback")] {
                field(ui, cx, id, l);
            }
            toggle(ui, cx, 0x78, "Ping-pong");
        };
        if one_row {
            ui.horizontal(|ui| {
                main(ui, cx);
                ui.add_space(PAGE2_SPACE);
                page2(ui, w);
            });
        } else {
            ui.horizontal(|ui| page2(ui, w));
            ui.horizontal(|ui| main(ui, cx));
        }
        ui.horizontal(|ui| {
            let graph_w = (ui.available_width() - 4.0 * (68.0 + 6.0)).clamp(90.0, 260.0);
            band(ui, cx, "delay-band", graph_w, (0x7b, 0x7c), theme::FILT);
            for (id, l) in [(0x7b, "HP filter"), (0x7c, "LP filter"), (0x7d, "Reverb"), (0x7f, "Volume")] {
                field(ui, cx, id, l);
            }
        });
    });
    kit_head(ui, w, rect, "DELAY", KitItem::Delay, &["XDLY", "STOCK"], "DELAY");
    kit_status(ui, w, rect, "DELAY", KitItem::Delay, &["XDLY", "STOCK"]);
}

/// The reverb tail: exponential decay over the pre-delay.
pub(crate) fn decay_points(pre: f32, dec: f32) -> Vec<(f32, f32)> {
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
pub(crate) fn shelf_points(freq: f32, gain: f32) -> Vec<(f32, f32)> {
    let f = (freq / 127.0).clamp(0.05, 0.95);
    let g = 0.15 + (gain / 127.0).clamp(0.0, 1.0) * 0.7;
    vec![(0.0, 0.85), (f - 0.05, 0.85), (f + 0.05, g), (1.0, g)]
}

fn reverb_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect) {
    panel_at(ui, rect, "REVERB", theme::MODC, |ui| {
        let (p, r) = picture(ui, 2);
        polyline(&p, r, &decay_points(cx.val(0x82), cx.val(0x83)), theme::MODC, false);
        if let (Some(pre), Some(dec)) = (axis(cx, 0x82, "Pre-delay"), axis(cx, 0x83, "Decay")) {
            graph(ui, cx, "decay", &fxh::decay(r, pre, dec), theme::MODC);
        }
        ui.horizontal(|ui| {
            let ours = kit_ours(w, KitItem::Reverb, &["FDN8", "STOCK", "LONG"]);
            for (id, l) in [(0x82, "Pre-delay"), (0x83, "Decay"), (0x89, "Volume")] {
                field(ui, cx, id, l);
            }
            ui.add_space(PAGE2_SPACE);
            for (p, l, n) in [(0, "Diffusion", "Reverb page 2 A: diffusion"), (1, "Width", "Reverb page 2 B: width"), (2, "Freeze", "Reverb page 2 C: freeze")] {
                kit_knob(ui, w, KitItem::ReverbP2(p), l, n, ours);
            }
        });
        ui.horizontal(|ui| {
            let graph_w = ((ui.available_width() - 4.0 * 68.0 - 5.0 * 6.0) / 2.0).clamp(90.0, 220.0);
            let (p, r) = well(ui, Vec2::new(graph_w, FIELD_H));
            polyline(&p, r, &shelf_points(cx.val(0x84), cx.val(0x85)), theme::MODC, true);
            if let (Some(f), Some(g)) = (axis(cx, 0x84, "Shelf freq"), axis(cx, 0x85, "Shelf gain")) {
                graph(ui, cx, "shelf", &[fxh::shelf(r, f, g)], theme::MODC);
            }
            field(ui, cx, 0x84, "Shelf freq");
            field(ui, cx, 0x85, "Shelf gain");
            band(ui, cx, "reverb-band", graph_w, (0x86, 0x87), theme::MODC);
            field(ui, cx, 0x86, "HP filter");
            field(ui, cx, 0x87, "LP filter");
        });
    });
    kit_head(ui, w, rect, "REVERB", KitItem::Reverb, &["FDN8", "STOCK", "LONG"], "REVERB");
    kit_status(ui, w, rect, "REVERB", KitItem::Reverb, &["FDN8", "STOCK", "LONG"]);
}

/// The sweep: a sine whose depth and speed follow DPTH / SPD, drawn twice apart by WIDTH; its first crest is the
/// handle.
fn sweep(ui: &mut egui::Ui, cx: &Cx, p: &egui::Painter, r: Rect) {
    let (d, s, wd) = (cx.val(0x6e) / 127.0, fxh::sweep_cycles(cx.val(0x6f)), cx.val(0x71) / 127.0);
    for (phase, color) in [(0.0f32, theme::AMPC), (wd * std::f32::consts::PI, theme::AMPC.gamma_multiply(0.5))] {
        let pts: Vec<(f32, f32)> = (0..=64).map(|i| i as f32 / 64.0).map(|x| (x, 0.5 + 0.42 * d * (x * s * std::f32::consts::TAU + phase).sin())).collect();
        polyline(p, r, &pts, color, false);
    }
    if let (Some(depth), Some(speed)) = (axis(cx, 0x6e, "Depth"), axis(cx, 0x6f, "Speed")) {
        graph(ui, cx, "sweep", &[fxh::sweep(r, depth, speed)], theme::AMPC);
    }
}

fn chorus_panel(ui: &mut egui::Ui, cx: &mut Cx, w: &mut WeditUi, rect: Rect) {
    const MAIN: [(u16, &str); 4] = [(0x6e, "Depth"), (0x6f, "Speed"), (0x71, "Width"), (0x70, "HP filter")];
    const SENDS: [(u16, &str); 3] = [(0x72, "Delay"), (0x73, "Reverb"), (0x75, "Volume")];
    panel_at(ui, rect, "CHORUS", theme::AMPC, |ui| {
        if rect.width() >= CHORUS_WIDE_W {
            // one row: the picture, then the seven knobs
            ui.horizontal_top(|ui| {
                let size = Vec2::new(ui.available_width() - CHORUS_KNOBS_W - 6.0, ui.available_height());
                let (p, r) = well(ui, size);
                sweep(ui, cx, &p, r);
                for (id, l) in MAIN.into_iter().chain(SENDS) {
                    field(ui, cx, id, l);
                }
            });
        } else {
            let (p, r) = picture(ui, 2);
            sweep(ui, cx, &p, r);
            for row in [&MAIN[..], &SENDS[..]] {
                ui.horizontal(|ui| {
                    for &(id, l) in row {
                        field(ui, cx, id, l);
                    }
                });
            }
        }
    });
    kit_head(ui, w, rect, "CHORUS", KitItem::Chorus, &["STOCK", "JUNO"], "CHORUS");
    kit_status(ui, w, rect, "CHORUS", KitItem::Chorus, &["STOCK", "JUNO"]);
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

/// Where the three panels go in `width`, each as high as its content: all three side by side when they fit, else
/// DELAY beside REVERB with CHORUS in one row under them, else under each other.
fn layout(width: f32) -> (Vec<crate::pack::Spot>, f32) {
    let columns = [3.0, 2.0].into_iter().find(|n| width + 0.5 >= n * FX_PANEL_W + (n - 1.0) * GAP).unwrap_or(1.0);
    let column = (width - (columns - 1.0) * GAP) / columns;
    let delay_rows = if column - 16.0 >= DELAY_ONE_ROW_W { 2.0 } else { 3.0 };
    let height = |rows: f32| FRAME_H + GRAPH_H + rows * ROW;
    let chorus = if columns < 3.0 && width >= CHORUS_WIDE_W { (CHORUS_WIDE_W, FRAME_H + GRAPH_H) } else { (FX_PANEL_W, height(2.0)) };
    crate::pack::pack(&[(FX_PANEL_W, height(delay_rows)), (FX_PANEL_W, height(2.0)), chorus], width, GAP)
}

/// The send FX view (a click on any return strip): DELAY, REVERB and CHORUS on one page (the User, 2026-12-20: "the 3
/// return effect could fit on one common page"; placed by [`layout`]).
/// Returns the edits (track 0: kit FX ids are routed by id, not by track).
pub fn fx_view(ui: &mut egui::Ui, m: &Model, _kind: FxKind, w: &mut WeditUi) -> Vec<(u8, u16, u16)> {
    let mut cx = Cx::new(m, 0);
    ui.label(RichText::new(format!("RETURN FX  ·  {}", m.kit.name)).size(20.0).strong().color(theme::TEXT));
    w.show_note(ui);
    ui.add_space(4.0);
    ui.spacing_mut().item_spacing = Vec2::new(GAP, GAP);
    let width = ui.available_width();
    let (spots, total) = layout(width);
    let (area, _) = ui.allocate_exact_size(Vec2::new(width, total), egui::Sense::hover());
    let at = |i: usize| Rect::from_min_size(area.min + Vec2::new(spots[i].x, spots[i].y), Vec2::new(spots[i].w, spots[i].h));
    delay_panel(ui, &mut cx, w, at(0));
    reverb_panel(ui, &mut cx, w, at(1));
    chorus_panel(ui, &mut cx, w, at(2));
    cx.flush_late(); // the pictures' handles write through `set_late`
    cx.edits.into_iter().map(|(id, v)| (0, id, v)).collect()
}

/// The narrowest a send FX panel holds its widest row (REVERB's two small graphs and four knobs; DELAY's page-2 row).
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
    fn the_panels_are_as_high_as_their_content() {
        // the 960 window: under each other, CHORUS in one row
        let (s, total) = layout(932.0);
        assert!(s.iter().all(|x| x.x == 0.0 && x.w == 932.0));
        assert_eq!((s[0].h, s[1].h, s[2].h), (260.0, 260.0, 120.0));
        assert_eq!(total, 656.0);
        // DELAY beside REVERB, CHORUS across the page
        let (s, total) = layout(1532.0);
        assert_eq!((s[0].y, s[1].y, s[2].y, s[2].w), (0.0, 0.0, 268.0, 1532.0));
        assert_eq!(total, 388.0);
        // a half too narrow for DELAY's eight knobs: two knob rows
        assert_eq!(layout(1100.0).0[0].h, 330.0);
        // all three side by side
        let (s, total) = layout(1700.0);
        assert!(s.iter().all(|x| x.y == 0.0));
        assert_eq!(total, 330.0);
    }

    #[test]
    fn dragging_the_chorus_crest_down_writes_the_depth() {
        use std::cell::RefCell;
        let m = Model::new(obclient::Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap());
        let panel = Rect::from_min_size(Pos2::ZERO, Vec2::new(900.0, FRAME_H + GRAPH_H));
        // the picture: what the seven knobs leave of the panel's inside
        let well = Rect::from_min_size(Pos2::new(8.0, 26.0), Vec2::new(panel.width() - 16.0 - CHORUS_KNOBS_W - 6.0, GRAPH_H));
        let cx = Cx::new(&m, 0);
        let crest = fxh::sweep(well, axis(&cx, 0x6e, "Depth").unwrap(), axis(&cx, 0x6f, "Speed").unwrap()).pos;
        let edits = RefCell::new(Vec::new());
        let mut w = WeditUi::wishes_dn2();
        let mut h = egui_kittest::Harness::builder().with_size(panel.size()).build_ui(|ui| {
            let mut cx = Cx::new(&m, 0);
            chorus_panel(ui, &mut cx, &mut w, panel);
            cx.flush_late();
            edits.borrow_mut().extend(cx.edits);
        });
        h.run();
        h.drag_at(crest);
        h.run();
        h.hover_at(crest + Vec2::new(0.0, 20.0));
        h.run();
        h.drop_at(crest + Vec2::new(0.0, 20.0));
        h.run();
        let edits = edits.borrow();
        assert!(edits.iter().any(|e| e.0 == 0x6e && f32::from(e.1) / 256.0 < cx.val(0x6e)), "{edits:?}");
    }

    #[test]
    fn band_stays_ordered() {
        for (h, l) in [(0.0, 127.0), (127.0, 0.0), (64.0, 64.0)] {
            let b = band_points(h, l);
            assert!(b.windows(2).all(|w| w[1].0 >= w[0].0), "{h} {l}");
        }
    }
}
