// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! COMPRESSOR ROUTING in the MASTER view, under the compressor: which sources feed the master compressor (the DN2's
//! KIT menu > COMPRESSOR ROUTING, what Elektron's plugin shows as Tracks / External IN / Send). Tracks 1-8 above a
//! COMPRESSOR bar, 9-16 below it, then the external input (L, R) and the send FX. A click flips one source, as a TRIG
//! key on the DN2 does; with the input stereo (Dual off) L and R move together. MIDI tracks have no audio: their keys
//! are off, as on the DN2. The mask is read from the kit and written whole (`obclient::comproute`, class 0a).

use crate::theme;
use crate::widgets::panel_at;
use egui::{self, Align2, Color32, FontId, Pos2, Rect, Response, Sense, Stroke, Vec2};
use obclient::comproute::{self, Source};

pub const TITLE: &str = "COMPRESSOR ROUTING";
/// The panel's height in the MASTER view.
pub const PANEL_H: f32 = 150.0;
const CELL_H: f32 = 22.0;
const CELL_GAP: f32 = 4.0;
const BAR_H: f32 = 16.0;
const ROW_GAP: f32 = 6.0;
const LABEL_W: f32 = 46.0;

/// What the panel shows: the mask (`None` until the kit is read), Dual Mono, and which tracks are MIDI tracks.
pub struct RouteView {
    pub mask: Option<u32>,
    pub dual: bool,
    pub midi: [bool; 16],
}

/// The panel at `rect`; returns the new mask when a source was clicked.
pub fn panel(ui: &mut egui::Ui, rect: Rect, v: &RouteView) -> Option<u32> {
    let mut clicked = None;
    panel_at(ui, rect, TITLE, theme::ACCENT, |ui| clicked = body(ui, v));
    let mask = v.mask?;
    clicked.map(|src| comproute::toggled(mask, src, v.dual))
}

fn body(ui: &mut egui::Ui, v: &RouteView) -> Option<Source> {
    let inner = ui.max_rect();
    let cell_w = (inner.width() - 7.0 * CELL_GAP) / 8.0;
    let row = |n: usize, y: f32| Rect::from_min_size(Pos2::new(inner.left() + n as f32 * (cell_w + CELL_GAP), y), Vec2::new(cell_w, CELL_H));
    let top = inner.top();
    let bar = Rect::from_min_size(Pos2::new(inner.left(), top + CELL_H + ROW_GAP), Vec2::new(inner.width(), BAR_H));
    let low = bar.bottom() + ROW_GAP;
    let mut clicked = None;
    for t in 0..16u8 {
        let (n, y) = ((t % 8) as usize, if t < 8 { top } else { low });
        let r = row(n, y);
        let src = Source::Track(t);
        let on = v.mask.map(|m| comproute::is_on(m, src));
        wire(ui, r, bar, t < 8, on == Some(true) && !v.midi[t as usize]);
        let midi = v.midi[t as usize];
        let tip = if midi { format!("T{}: a MIDI track has no audio (the DN2 does not route it)", t + 1) } else { source_tip(&format!("T{}", t + 1), on) };
        if cell(ui, r, &format!("{}", t + 1), on, !midi, &tip).clicked() {
            clicked = Some(src);
        }
    }
    compressor_bar(ui, bar, v);
    let y = low + CELL_H + ROW_GAP + 4.0;
    clicked.or(inputs_and_fx(ui, inner, y, cell_w, v))
}

/// The bottom line: "EXT IN" L R (joined while stereo), then "SEND" FX.
fn inputs_and_fx(ui: &mut egui::Ui, inner: Rect, y: f32, cell_w: f32, v: &RouteView) -> Option<Source> {
    let p = ui.painter_at(inner);
    let label = |x: f32, text: &str| p.text(Pos2::new(x, y + CELL_H / 2.0), Align2::LEFT_CENTER, text, FontId::proportional(10.5), theme::DIM);
    label(inner.left(), "EXT IN");
    let at = |x: f32| Rect::from_min_size(Pos2::new(x, y), Vec2::new(cell_w, CELL_H));
    let (l, r) = (at(inner.left() + LABEL_W), at(inner.left() + LABEL_W + cell_w + CELL_GAP));
    if !v.dual {
        // the link: L and R are one stereo input
        let linked = v.mask.is_some_and(|m| comproute::is_on(m, Source::InL) && comproute::is_on(m, Source::InR));
        p.line_segment([Pos2::new(l.right(), l.center().y), Pos2::new(r.left(), r.center().y)], Stroke::new(2.0, if linked { theme::ACCENT } else { theme::LINE }));
    }
    let fx_x = inner.right() - cell_w;
    label(fx_x - LABEL_W + 8.0, "SEND");
    let mut clicked = None;
    let link_note = if v.dual { "" } else { "\nThe input is stereo (Dual off): L and R move together." };
    for (rect, text, src) in [(l, "L", Source::InL), (r, "R", Source::InR), (at(fx_x), "FX", Source::Fx)] {
        let on = v.mask.map(|m| comproute::is_on(m, src));
        let name = match src {
            Source::InL => "External input L",
            Source::InR => "External input R",
            _ => "The send FX returns (delay, reverb, chorus)",
        };
        let note = if src == Source::Fx { "" } else { link_note };
        if cell(ui, rect, text, on, true, &format!("{}{note}", source_tip(name, on))).clicked() {
            clicked = Some(src);
        }
    }
    clicked
}

fn source_tip(name: &str, on: Option<bool>) -> String {
    match on {
        Some(true) => format!("{name} feeds the compressor. Click: it goes around it."),
        Some(false) => format!("{name} goes around the compressor. Click: it feeds it."),
        None => format!("{name}: waiting for the kit"),
    }
}

/// One source's key: lit while it feeds the compressor; "—" while the mask is not known.
fn cell(ui: &mut egui::Ui, rect: Rect, text: &str, on: Option<bool>, enabled: bool, tip: &str) -> Response {
    let usable = enabled && on.is_some();
    let resp = ui.interact(rect, ui.scope_id().with(("comproute", text, rect.min.x as i32, rect.min.y as i32)), if usable { Sense::click() } else { Sense::hover() });
    let lit = on == Some(true) && enabled;
    resp.widget_info(|| egui::WidgetInfo::selected(egui::Role::CheckBox, usable, lit, text));
    let p = ui.painter_at(rect);
    let fill = if lit { theme::ACCENT } else { theme::WELL };
    p.rect_filled(rect, 4.0, fill);
    let edge = if usable && resp.hovered() { theme::TEXT } else if lit { theme::ACCENT } else { theme::LINE };
    p.rect_stroke(rect, 4.0, Stroke::new(1.0, edge), egui::StrokeKind::Inside);
    let color = if lit { theme::BG } else if usable { theme::TEXT } else { theme::DIM.gamma_multiply(0.6) };
    let shown = if on.is_none() || !enabled { "—" } else { text };
    p.text(rect.center(), Align2::CENTER_CENTER, shown, FontId::proportional(12.0), color);
    resp.on_hover_text(tip)
}

/// A short line from a routed track's key into the COMPRESSOR bar.
fn wire(ui: &egui::Ui, key: Rect, bar: Rect, above: bool, on: bool) {
    let (a, b) = if above { (key.center_bottom(), Pos2::new(key.center().x, bar.top())) } else { (Pos2::new(key.center().x, bar.bottom()), key.center_top()) };
    let color: Color32 = if on { theme::ACCENT } else { theme::LINE.gamma_multiply(0.5) };
    ui.painter().line_segment([a, b], Stroke::new(if on { 2.0 } else { 1.0 }, color));
}

/// The bar names how many sources feed it (a MIDI track's bit counts for nothing: it has no audio).
fn compressor_bar(ui: &egui::Ui, bar: Rect, v: &RouteView) {
    let p = ui.painter_at(bar);
    p.rect_filled(bar, 3.0, theme::CARD);
    p.rect_stroke(bar, 3.0, Stroke::new(1.0, theme::ACCENT.gamma_multiply(0.7)), egui::StrokeKind::Inside);
    let n = v.mask.map(|m| (0..19u32).filter(|b| m >> b & 1 == 1 && !v.midi.get(*b as usize).copied().unwrap_or(false)).count());
    let text = match n {
        Some(n) => format!("COMPRESSOR  ·  {n} in"),
        None => "COMPRESSOR".to_string(),
    };
    p.text(bar.center(), Align2::CENTER_CENTER, text, FontId::proportional(10.5), theme::TEXT);
}

#[cfg(test)]
mod tests {
    use super::*;
    use egui_kittest::kittest::{NodeT, Queryable};
    use egui_kittest::Harness;

    const KIT: &[u8] = include_bytes!("../../../testdata/kit_probe.raw");

    fn view(mask: Option<u32>, dual: bool) -> RouteView {
        let mut midi = [false; 16];
        midi[0] = true; // kit_probe's T1 is a MIDI track
        RouteView { mask, dual, midi }
    }

    /// Draw the panel, click the key labelled `label` (if any), and return what the panel asked for.
    fn press(v: &RouteView, label: Option<&str>) -> Option<u32> {
        let mut got = None;
        let mut h = Harness::builder().with_size(Vec2::new(330.0, PANEL_H)).build_ui(|ui| {
            let r = ui.max_rect();
            got = got.or(panel(ui, r, v));
        });
        h.run();
        if let Some(l) = label {
            h.query_by_label(l).unwrap_or_else(|| panic!("a key {l}")).click();
            h.run();
        }
        if let Ok(dir) = std::env::var("DN2APP_COMPROUTE_PNG") {
            let img = h.render().expect("offscreen render");
            img.save(format!("{dir}/comproute-{}.png", label.unwrap_or("none"))).expect("png");
        }
        drop(h);
        got
    }

    #[test]
    fn the_captured_kit_draws_every_key_and_a_click_flips_one_source() {
        let mask = comproute::read(KIT);
        assert_eq!(mask, Some(0xffff));
        let v = view(mask, false);
        assert_eq!(press(&v, None), None);
        assert_eq!(press(&v, Some("3")), Some(0xfffb), "T3 off");
        assert_eq!(press(&v, Some("16")), Some(0x7fff), "T16 off");
        assert_eq!(press(&v, Some("FX")), Some(0x4_ffff), "the send FX on");
        assert_eq!(press(&v, Some("L")), Some(0x3_ffff), "stereo input: L and R together");
        assert_eq!(press(&view(mask, true), Some("R")), Some(0x2_ffff), "Dual on: R alone");
    }

    #[test]
    fn midi_tracks_and_an_unread_kit_take_no_click() {
        // T1 is MIDI: its key shows "—" and takes no click
        let v = view(Some(0xffff), false);
        let mut got = None;
        let mut h = Harness::builder().with_size(Vec2::new(330.0, PANEL_H)).build_ui(|ui| {
            let r = ui.max_rect();
            got = got.or(panel(ui, r, &v));
        });
        h.run();
        let t1 = h.query_by_label("1").expect("T1's key");
        t1.click();
        h.run();
        drop(h);
        assert_eq!(got, None, "a MIDI track's key does nothing");
        // no kit yet: nothing to flip
        assert_eq!(press(&view(None, false), Some("2")), None);
    }

    #[test]
    fn the_master_view_has_the_panel() {
        let model = crate::model::Model::new(obclient::Kit::parse(KIT).unwrap());
        let mut h = Harness::builder().with_size(Vec2::new(1500.0, 800.0)).build_ui(|ui| {
            let _ = crate::mixer::mixer(ui, &model);
        });
        h.run();
        // the keys are checkboxes the accessibility tree names: one per source, the captured kit's state
        for (text, on) in [("2", true), ("16", true), ("L", false), ("R", false), ("FX", false)] {
            let k = h.query_by_label(text).unwrap_or_else(|| panic!("key {text}"));
            assert_eq!(k.accesskit_node().toggled(), Some(if on { egui::accesskit::Toggled::True } else { egui::accesskit::Toggled::False }), "{text}");
        }
        if let Ok(dir) = std::env::var("DN2APP_COMPROUTE_PNG") {
            let img = h.render().expect("offscreen render");
            img.save(format!("{dir}/master.png")).expect("png");
        }
    }
}
