// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! MASTER view (a click on the MASTER strip): the MIXER with the master compressor beside it. The mixer: one strip
//! per track (level, pan, the three sends), the input (IN, or IN L / IN R with Dual on), the FX returns and the pattern volume (the input also has its own
//! INPUT view, `input_view`). Levels and sends are live values: the kit's cells plus the DN2's `30 05`; writes go
//! through `obclient::send` (track level: class 0f, sends: class 05, returns: class 09).
//!
//! Under the compressor: COMPRESSOR ROUTING (`comproute_ui`, the kit's mask at 5956, written whole with class 0a).
//!
//! Not here, with the reason: mute / solo (ids 0x0007 / 0x0008 change nothing in the kit when written: no proven
//! write), the per-track "audio to" (the `11` object, not decoded).

use crate::model::Model;
use crate::theme;
use crate::view::Out;
use crate::widgets::*;
use egui::{self, Align2, FontId, Rect, RichText, Vec2};

const STRIP_W: f32 = 36.0;
const BAR_H: f32 = 70.0;
const MIXER_H: f32 = 452.0;
const GAP: f32 = 8.0;

/// The edits of one control area, tagged with their track.
fn take(out: &mut Out, cx: Cx) {
    let t = cx.track;
    out.edits.extend(cx.edits.into_iter().map(|(id, v)| (t, id, v)));
}

/// The strip's head: its name over a second line.
fn strip_head(ui: &mut egui::Ui, top: &str, sub: &str, color: egui::Color32) {
    let (r, _) = ui.allocate_exact_size(Vec2::new(STRIP_W, 30.0), egui::Sense::hover());
    let p = ui.painter_at(r);
    let tf = FontId::proportional(if top.chars().count() > 4 { 10.5 } else { 12.5 });
    p.text(r.center_top() + Vec2::new(0.0, 7.0), Align2::CENTER_CENTER, crate::knob::fit(&p, top, tf.clone(), STRIP_W - 1.0), tf, color);
    let f = FontId::proportional(10.0);
    p.text(r.center_top() + Vec2::new(0.0, 22.0), Align2::CENTER_CENTER, crate::knob::fit(&p, sub, f.clone(), STRIP_W - 2.0), f, theme::DIM);
}

/// A level bar with its number below.
fn level(ui: &mut egui::Ui, cx: &mut Cx, id: u16, label: &str) {
    ui.vertical_centered(|ui| {
        vbar(ui, cx, id, BAR_H);
        field_w(ui, cx, id, label, STRIP_W);
    });
}

fn track_strip(ui: &mut egui::Ui, m: &Model, t: u8, out: &mut Out) {
    let mut cx = Cx::new(m, t);
    ui.vertical(|ui| {
        ui.set_width(STRIP_W);
        let midi = m.machine_type(t) == Some(obclient::machines::MIDI);
        strip_head(ui, &format!("T{}", t + 1), &m.machine_name(t), if m.active_track == Some(t) { theme::ACCENT } else { theme::TEXT });
        if midi {
            ui.add_space(BAR_H / 2.0);
            ui.label(RichText::new("MIDI\nno audio").size(11.0).color(theme::DIM));
            return;
        }
        level(ui, &mut cx, obclient::send::ID_TRACK_LEVEL, "Level");
        field_w(ui, &mut cx, 0x4a, "Pan", STRIP_W);
        field_w(ui, &mut cx, 0x47, "Delay", STRIP_W);
        field_w(ui, &mut cx, 0x48, "Reverb", STRIP_W);
        field_w(ui, &mut cx, 0x46, "Chorus", STRIP_W);
    });
    take(out, cx);
}

/// One input mixer column (the DN2's external input, kit-wide ids, class 09): title, sub line, the ids of Level,
/// Pan / Balance, Delay, Reverb, Chorus, and the pan row's label. Dual off: one column; Dual on (0x9c): IN L and IN R.
type InCol = (&'static str, &'static str, [u16; 5], &'static str);

const ID_DUAL: u16 = 0x9c;

fn input_cols(dual: bool) -> Vec<InCol> {
    if dual {
        vec![("IN L", "mono", [0x8e, 0x91, 0x97, 0x9a, 0x94], "Pan"), ("IN R", "mono", [0x8f, 0x92, 0x98, 0x9b, 0x95], "Pan")]
    } else {
        vec![("IN", "", [0x8d, 0x90, 0x96, 0x99, 0x93], "Balance")]
    }
}

/// One input column. The first one's head carries the Stereo / Split mono toggle in the sub line.
fn input_strip(ui: &mut egui::Ui, m: &Model, col: &InCol, first: bool, dual: bool, out: &mut Out) {
    let (title, sub, ids, pan) = *col;
    let mut cx = Cx::new(m, 0);
    ui.vertical(|ui| {
        ui.set_width(STRIP_W);
        strip_head(ui, title, sub, theme::FILT);
        if first {
            // the head's second line is the toggle: "L+R" (stereo) / "Split" (the mode now), a click flips it
            let r = egui::Rect::from_min_size(ui.min_rect().left_top() + Vec2::new(0.0, 16.0), Vec2::new(STRIP_W, 14.0));
            let tip = if dual { "Split mono (Dual on): IN L and IN R. Click for Stereo (ganged)." } else { "Stereo: L and R ganged. Click for Split mono (Dual on: IN L and IN R)." };
            let resp = ui.put(r, egui::Button::new(RichText::new(if dual { "Split" } else { "L+R" }).size(9.5).color(theme::ACCENT)).small().frame(true)).on_hover_text(tip);
            if resp.clicked() {
                cx.set(ID_DUAL, if dual { 0.0 } else { 1.0 });
            }
        }
        level(ui, &mut cx, ids[0], "Level");
        field_w(ui, &mut cx, ids[1], pan, STRIP_W);
        field_w(ui, &mut cx, ids[2], "Delay", STRIP_W);
        field_w(ui, &mut cx, ids[3], "Reverb", STRIP_W);
        field_w(ui, &mut cx, ids[4], "Chorus", STRIP_W);
    });
    take(out, cx);
}

fn return_strip(ui: &mut egui::Ui, m: &Model, name: &str, id: u16, color: egui::Color32, out: &mut Out) {
    let mut cx = Cx::new(m, 0);
    ui.vertical(|ui| {
        ui.set_width(STRIP_W);
        strip_head(ui, name, "return", color);
        level(ui, &mut cx, id, "Vol");
    });
    take(out, cx);
}

fn strips(ui: &mut egui::Ui, m: &Model, rect: Rect, out: &mut Out) {
    panel_at(ui, rect, "MIXER", theme::ACCENT, |ui| {
        egui::ScrollArea::horizontal().show(ui, |ui| {
            ui.horizontal_top(|ui| {
                ui.spacing_mut().item_spacing.x = 3.0;
                for t in 0..16u8 {
                    track_strip(ui, m, t, out);
                }
                ui.separator();
                let dual = Cx::new(m, 0).val(ID_DUAL) >= 0.5;
                for (k, col) in input_cols(dual).iter().enumerate() {
                    input_strip(ui, m, col, k == 0, dual, out);
                }
                ui.separator();
                return_strip(ui, m, "Delay", 0x7f, theme::FILT, out);
                return_strip(ui, m, "Reverb", 0x89, theme::MODC, out);
                return_strip(ui, m, "Chorus", 0x75, theme::AMPC, out);
                ui.separator();
                let mut cx = Cx::new(m, 0);
                ui.vertical(|ui| {
                    ui.set_width(STRIP_W);
                    strip_head(ui, "Pattern", "volume", theme::TEXT);
                    level(ui, &mut cx, 0xa9, "Vol");
                    field_w(ui, &mut cx, 0x9e, "Overdrive", STRIP_W);
                });
                take(out, cx);
            });
        });
    });
}

fn not_here(ui: &mut egui::Ui, rect: Rect) {
    panel_at(ui, rect, "NOT IN THIS VIEW", theme::DIM, |ui| {
        for l in [
            "Mute / solo: writing ids 0x0007 / 0x0008 changed nothing in the kit (emulator, OS 1.12): no proven Overbridge write. The strips' SEQ buttons mute through Wishes live control (MUTE SET); M / S are the app's own mix.",
            "\"Audio to\" (main / FX per track): the 11 object is not decoded yet.",
            "Track level: class 0f; FX returns, pattern volume, overdrive: class 09 (kit-wide). The external input: columns IN after T16, its own INPUT view and strip.",
        ] {
            ui.add(egui::Label::new(RichText::new(l).size(11.5).color(theme::DIM)).wrap());
        }
    });
}

pub fn mixer(ui: &mut egui::Ui, m: &Model) -> Out {
    let mut out = Out::default();
    ui.label(RichText::new(format!("MASTER  ·  {}", m.kit.name)).size(20.0).strong().color(theme::TEXT));
    ui.add_space(4.0);
    ui.spacing_mut().item_spacing = Vec2::new(GAP, GAP);
    let w = ui.available_width();
    // the mixer and, beside it, the master compressor / overdrive; the mixer scrolls when it is too wide
    let comp_w = (w * 0.26).clamp(300.0, 330.0);
    let (row, _) = ui.allocate_exact_size(Vec2::new(w, MIXER_H), egui::Sense::hover());
    let r = split_row(row, &[w - comp_w - GAP, comp_w], GAP);
    strips(ui, m, r[0], &mut out);
    let mut cx = Cx::new(m, 0);
    crate::sendfx::master_panel(ui, &mut cx, r[1]);
    take(&mut out, cx);
    // under the compressor its routing; beside it, what this view does not show
    let (row, _) = ui.allocate_exact_size(Vec2::new(w, crate::comproute_ui::PANEL_H), egui::Sense::hover());
    let r = split_row(row, &[w - comp_w - GAP, comp_w], GAP);
    not_here(ui, r[0]);
    out.comp_route = crate::comproute_ui::panel(ui, r[1], &route_view(m));
    out
}

/// The routing as the panel shows it: the mask (the app's last write for a moment, else the kit's), Dual, the MIDI tracks.
fn route_view(m: &Model) -> crate::comproute_ui::RouteView {
    let midi = std::array::from_fn(|t| m.machine_type(t as u8) == Some(obclient::machines::MIDI));
    crate::comproute_ui::RouteView { mask: m.comp_route(std::time::Instant::now()), dual: Cx::new(m, 0).val(ID_DUAL) >= 0.5, midi }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_input_columns_are_one_stereo_or_two_split_mono_with_the_input_pages_ids() {
        let one = input_cols(false);
        assert_eq!(one.iter().map(|c| (c.0, c.2, c.3)).collect::<Vec<_>>(), vec![("IN", [0x8d, 0x90, 0x96, 0x99, 0x93], "Balance")]);
        let two = input_cols(true);
        assert_eq!(two.iter().map(|c| (c.0, c.2)).collect::<Vec<_>>(), vec![("IN L", [0x8e, 0x91, 0x97, 0x9a, 0x94]), ("IN R", [0x8f, 0x92, 0x98, 0x9b, 0x95])]);
    }
}
