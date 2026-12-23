// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The small controls of the channel strips: the track buttons (SEQ, CUE, M, S), MASTER's own fader (the app's
//! output level) and the DN2's CUE VOL / CUE MIX. Drawing and pointer handling only; `strips` decides what they mean.

use egui::{self, Align2, Color32, FontId, Pos2, Rect, Sense, Stroke, Vec2};
use obaudio::mix::{master_db, MASTER_UNITY};

use crate::theme;

/// The cue's colour: the DN2 lights a cued track's [TRIG] magenta.
pub const CUE: Color32 = Color32::from_rgb(0xc8, 0x82, 0xe6);

/// A two-state button; `known` false draws it dashed (the DN2's state not read yet). True when clicked.
pub fn button(ui: &mut egui::Ui, id: egui::Id, rect: Rect, label: &str, on: bool, known: bool, color: Color32, tip: &str) -> bool {
    let resp = ui.interact(rect, id, Sense::click());
    let p = ui.painter_at(rect);
    let fill = if on { color } else if resp.hovered() { theme::LINE } else { theme::CARD };
    p.rect_filled(rect, 4.0, fill);
    let stroke = if on { color } else if known { theme::LINE } else { theme::DIM.gamma_multiply(0.5) };
    p.rect_stroke(rect, 4.0, Stroke::new(1.0, stroke), egui::StrokeKind::Inside);
    let fg = if on { theme::BG } else if known { theme::TEXT } else { theme::DIM };
    p.text(rect.center(), Align2::CENTER_CENTER, label, FontId::proportional(10.0), fg);
    resp.on_hover_text(tip).clicked()
}

/// MASTER's fader: position 0..1 (the law in `obaudio::mix`), a mark at 0 dB; double-click = 0 dB. The new position.
pub fn master_fader(ui: &mut egui::Ui, id: egui::Id, rect: Rect, pos: f32) -> Option<f32> {
    let resp = ui.interact(rect, id, Sense::click_and_drag());
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 3.0, theme::WELL);
    p.rect_stroke(rect, 3.0, Stroke::new(1.0, theme::LINE), egui::StrokeKind::Inside);
    let inner = rect.shrink(2.0);
    let y_of = |t: f32| inner.bottom() - inner.height() * t;
    let mut new = None;
    if resp.double_clicked() {
        new = Some(MASTER_UNITY);
    } else if resp.dragged() || resp.clicked() {
        if let Some(at) = resp.interact_pointer_pos() {
            new = Some(((inner.bottom() - at.y) / inner.height()).clamp(0.0, 1.0));
        }
    }
    let shown = new.unwrap_or(pos);
    if shown > 0.0 {
        p.rect_filled(Rect::from_min_max(Pos2::new(inner.left(), y_of(shown)), inner.max), 2.0, theme::ACCENT);
    }
    let unity = y_of(MASTER_UNITY);
    p.line_segment([Pos2::new(rect.left(), unity), Pos2::new(rect.right(), unity)], Stroke::new(1.0, theme::TEXT));
    resp.on_hover_text(format!("App output level (this Mac only, the DN2 untouched): {}. Double-click: 0 dB", db_text(shown)));
    new
}

pub fn db_text(pos: f32) -> String {
    if pos <= 0.0 {
        "off".into()
    } else {
        format!("{:+.1} dB", master_db(pos))
    }
}

/// A horizontal 0..127 control the width of the strip: VOL as a bar, MIX as a crossfader MAIN..CUE with a centre
/// mark. `None` value = not read from the DN2 yet (drawn empty). The value while dragged.
pub fn cue_control(ui: &mut egui::Ui, id: egui::Id, rect: Rect, value: Option<u8>, crossfader: bool, tip: &str) -> Option<u8> {
    let resp = ui.interact(rect, id, Sense::click_and_drag());
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 3.0, theme::WELL);
    p.rect_stroke(rect, 3.0, Stroke::new(1.0, if resp.hovered() { CUE } else { theme::LINE }), egui::StrokeKind::Inside);
    let inner = rect.shrink2(Vec2::new(3.0, 2.0));
    let mut new = None;
    if resp.dragged() || resp.clicked() {
        if let Some(at) = resp.interact_pointer_pos() {
            new = Some((((at.x - inner.left()) / inner.width()).clamp(0.0, 1.0) * 127.0).round() as u8);
        }
    }
    let shown = new.or(value);
    let x_of = |v: u8| inner.left() + inner.width() * v as f32 / 127.0;
    let font = FontId::proportional(8.5);
    if crossfader {
        let mid = inner.center().x;
        p.line_segment([Pos2::new(mid, rect.top() + 1.0), Pos2::new(mid, rect.bottom() - 1.0)], Stroke::new(1.0, theme::DIM));
        p.text(Pos2::new(inner.left(), inner.center().y), Align2::LEFT_CENTER, "M", font.clone(), theme::DIM);
        p.text(Pos2::new(inner.right(), inner.center().y), Align2::RIGHT_CENTER, "C", font, theme::DIM);
        if let Some(v) = shown {
            let x = x_of(v);
            p.rect_filled(Rect::from_center_size(Pos2::new(x, inner.center().y), Vec2::new(4.0, inner.height())), 1.0, CUE);
        }
    } else {
        if let Some(v) = shown {
            p.rect_filled(Rect::from_min_max(inner.min, Pos2::new(x_of(v), inner.bottom())), 1.0, CUE.gamma_multiply(0.8));
        }
        p.text(inner.center(), Align2::CENTER_CENTER, "VOL", font, theme::TEXT);
    }
    let now = shown.map_or("not read yet".to_string(), |v| v.to_string());
    resp.on_hover_text(format!("{tip} Now: {now}"));
    new
}
