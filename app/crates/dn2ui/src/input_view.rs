// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! INPUT view (a click on the INPUT strip): the DN2's external input. One page: the mode (Stereo, or Split mono =
//! Dual on, id 0x9c), then the level, pan / balance and the three sends. All ids are kit-wide (class 09) and are
//! written through the same `Cx` path as before (they were the MASTER view's EXTERNAL IN panel).
//! Stereo: 0x8d Level, 0x90 Balance, 0x93 Chorus, 0x96 Delay, 0x99 Reverb.
//! Split mono: L 0x8e 0x91 0x94 0x97 0x9a, R 0x8f 0x92 0x95 0x98 0x9b (Level, Pan, Chorus, Delay, Reverb).

use crate::model::Model;
use crate::theme;
use crate::view::Out;
use crate::widgets::*;
use egui::{self, RichText, Vec2};

/// The id of the Dual switch.
const ID_DUAL: u16 = 0x9c;

/// One mode button of the pair.
fn mode_button(ui: &mut egui::Ui, label: &str, on: bool) -> bool {
    let text = RichText::new(label).size(15.0).strong().color(if on { theme::ACCENT } else { theme::TEXT });
    ui.add_sized(Vec2::new(150.0, 34.0), egui::Button::new(text).selected(on)).clicked()
}

pub fn input_view(ui: &mut egui::Ui, m: &Model) -> Out {
    let mut out = Out::default();
    let mut cx = Cx::new(m, 0);
    ui.label(RichText::new(format!("INPUT  ·  {}", m.kit.name)).size(20.0).strong().color(theme::TEXT));
    ui.add_space(8.0);
    let dual = cx.val(ID_DUAL) >= 0.5;
    ui.horizontal(|ui| {
        ui.label(RichText::new("Mode").size(13.0).color(theme::DIM));
        if mode_button(ui, "Stereo", !dual) && dual {
            cx.set(ID_DUAL, 0.0);
        }
        if mode_button(ui, "Split mono", dual) && !dual {
            cx.set(ID_DUAL, 1.0);
        }
    });
    ui.add_space(4.0);
    let what = if dual { "Split mono (Dual on): L and R are two inputs, each with its own level, pan and sends. They are the strips IN L and IN R." } else { "Stereo: L and R ganged as one input with one level, a balance and the sends. It is the strip IN." };
    ui.add(egui::Label::new(RichText::new(what).size(12.0).color(theme::DIM)).wrap());
    ui.add_space(12.0);
    ui.spacing_mut().item_spacing = Vec2::new(10.0, 10.0);
    if dual {
        for (side, ids) in [("L", [0x8e, 0x91, 0x94, 0x97, 0x9a]), ("R", [0x8f, 0x92, 0x95, 0x98, 0x9b])] {
            ui.horizontal(|ui| {
                ui.label(RichText::new(format!("IN {side}")).size(15.0).strong().color(theme::FILT));
                for (id, l) in ids.iter().zip(["Level", "Pan", "Chorus", "Delay", "Reverb"]) {
                    field(ui, &mut cx, *id, l);
                }
            });
        }
    } else {
        ui.horizontal(|ui| {
            ui.label(RichText::new("IN").size(15.0).strong().color(theme::FILT));
            for (id, l) in [(0x8d, "Level"), (0x90, "Balance"), (0x93, "Chorus"), (0x96, "Delay"), (0x99, "Reverb")] {
                field(ui, &mut cx, id, l);
            }
        });
    }
    ui.add_space(12.0);
    ui.add(egui::Label::new(RichText::new("Not here yet: M / S for the input (the app's mix does not add the DN2's Input L/R yet, and its gain into Main is not measured). No SEQ or CUE: the sequencer has no input track.").size(11.5).color(theme::DIM)).wrap());
    let t = cx.track;
    out.edits.extend(cx.edits.into_iter().map(|(id, v)| (t, id, v)));
    out
}
