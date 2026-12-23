// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! What the window draws, from a `Model` alone (no transport): the app and `--render-pages` use the same code.

use crate::knob::{knob, KnobSpec};
use crate::link::LinkInfo;
use crate::model::Model;
use crate::pages::{track_pages, Page};
use crate::theme;
use egui::{self, Color32, RichText, Sense, Stroke, Vec2};

/// The left part of the top bar.
pub struct Header<'a> {
    pub dot: Color32,
    pub state: String,
    pub link: Option<&'a LinkInfo>,
    pub kit: Option<&'a str>,
}

/// The status button's short text: the DN2 and how it is reached, or the link's state.
pub fn status_text(h: &Header) -> String {
    match h.link {
        Some(l) if l.letter == "B" => "DN2 · USB".to_string(),
        Some(_) => "DN2 · via Engine".to_string(),
        None if h.state.starts_with("connecting") => "connecting…".to_string(),
        None if h.state.starts_with("saved kit") => "offline".to_string(),
        None => "not connected".to_string(),
    }
}

/// The title bar's left part (the User, 2026-12-17: "a connect/status button"): a button with the link's dot and a
/// short word (the whole state, the link and why in its tooltip), then the kit's name. Returns the button's response.
pub fn header(ui: &mut egui::Ui, h: &Header) -> egui::Response {
    // B (direct USB) is the normal case; A (Engine) is the fallback and is shown in the warning colour
    let edge = match h.link {
        Some(l) if l.letter != "B" => theme::WARN,
        Some(_) => theme::LINE,
        None => h.dot,
    };
    let inner = egui::Frame::new().stroke(Stroke::new(1.0, edge)).corner_radius(6).inner_margin(egui::Margin::symmetric(8, 3)).show(ui, |ui| {
        ui.horizontal(|ui| {
            let (dot, _) = ui.allocate_exact_size(Vec2::splat(10.0), Sense::hover());
            ui.painter().circle_filled(dot.center(), 4.5, h.dot);
            ui.label(RichText::new(status_text(h)).size(13.0).color(theme::TEXT));
        });
    });
    let mut tip = h.state.clone();
    if let Some(l) = h.link {
        tip.push_str(&format!("\n{}: {}", l.label(), l.why));
    }
    let r = ui.interact(inner.response.rect, ui.scope_id().with("status"), Sense::click()).on_hover_text(tip);
    if r.hovered() {
        ui.ctx().set_cursor_icon(egui::CursorIcon::PointingHand);
    }
    if let Some(k) = h.kit {
        ui.add_space(14.0);
        ui.label(RichText::new(k).size(16.0).strong().color(theme::TEXT));
    }
    r
}

/// The three send FX, each with its own view (a click on its strip).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum FxKind {
    Delay,
    Reverb,
    Chorus,
}

/// What a click on the strips selects: a track's screen, the MASTER view (the mixer with the compressor beside it),
/// one send FX's panel, or the INPUT view.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Sel {
    Track(u8),
    Master,
    /// The external input (a click on the INPUT strip).
    Input,
    Fx(FxKind),
}

impl Sel {
    /// The name saved in the settings file: `t1`..`t16`, `master`, `delay`, `reverb`, `chorus`.
    pub fn key(self) -> String {
        match self {
            Sel::Track(t) => format!("t{}", t + 1),
            Sel::Master => "master".into(),
            Sel::Input => "input".into(),
            Sel::Fx(FxKind::Delay) => "delay".into(),
            Sel::Fx(FxKind::Reverb) => "reverb".into(),
            Sel::Fx(FxKind::Chorus) => "chorus".into(),
        }
    }

    pub fn from_key(key: &str) -> Option<Sel> {
        match key {
            "kit" => Some(Sel::Master), // the KIT page is gone: an old saved view opens MASTER
            "master" => Some(Sel::Master),
            "input" => Some(Sel::Input),
            "delay" => Some(Sel::Fx(FxKind::Delay)),
            "reverb" => Some(Sel::Fx(FxKind::Reverb)),
            "chorus" => Some(Sel::Fx(FxKind::Chorus)),
            _ => key.strip_prefix('t').and_then(|n| n.parse::<u8>().ok()).filter(|n| (1..=16).contains(n)).map(|n| Sel::Track(n - 1)),
        }
    }

    /// The tab for `--render-pages --tab NAME`: the keys, and the old names (`mixer` = master, `sendfx` = delay).
    pub fn from_tab(name: &str) -> Option<Sel> {
        match name {
            "mixer" => Some(Sel::Master),
            "sendfx" | "send-fx" => Some(Sel::Fx(FxKind::Delay)),
            _ => Sel::from_key(name),
        }
    }
}

/// One strip cell: a frame, highlighted when selected.
pub(crate) fn cell_frame(ui: &egui::Ui, rect: egui::Rect, hovered: bool, sel: bool) -> egui::Painter {
    let p = ui.painter_at(rect);
    p.rect_filled(rect, 6.0, if sel { theme::CARD } else if hovered { theme::PANEL } else { theme::BG });
    p.rect_stroke(rect, 6.0, Stroke::new(if sel { 1.5 } else { 1.0 }, if sel { theme::ACCENT } else { theme::LINE }), egui::StrokeKind::Inside);
    p
}

/// What the body did this frame: value edits (track, id, wire u16) and a machine change asked for (track, type).
#[derive(Debug, Default)]
pub struct Out {
    pub edits: Vec<(u8, u16, u16)>,
    pub machine: Option<(u8, u8)>,
    /// FILTER 1's machine asked for (track, filter type).
    pub filter: Option<(u8, u8)>,
    /// Route edits asked for (MATRIX EDIT).
    pub routes: Vec<crate::matrix_ui::MatrixEdit>,
    /// The master compressor's routing asked for: the whole new mask (`obclient::comproute`).
    pub comp_route: Option<u32>,
}

/// The selected track's screen or a kit-wide tab.
pub fn body(ui: &mut egui::Ui, m: &Model, sel: Sel, page: &mut String, w: &mut crate::wedit_ui::WeditUi) -> Out {
    match sel {
        Sel::Track(t) => {
            let (mut machine, mut filter, mut routes) = (None, None, Vec::new());
            let edits = if m.machine_type(t).is_some_and(|mt| mt != 4) { crate::screen::track_screen(ui, m, t, page, &mut machine, &mut filter, &mut routes, w) } else { pages_body(ui, m, t, page, &mut machine) };
            Out { edits: edits.into_iter().map(|(id, v)| (t, id, v)).collect(), machine: machine.map(|ty| (t, ty)), filter: filter.map(|f| (t, f)), routes, comp_route: None }
        }
        Sel::Master => crate::mixer::mixer(ui, m),
        Sel::Input => crate::input_view::input_view(ui, m),
        Sel::Fx(kind) => Out { edits: crate::sendfx::fx_view(ui, m, kind, w), machine: None, filter: None, routes: Vec::new(), comp_route: None },
    }
}

/// Title, page tabs and the open page (MIDI tracks).
fn pages_body(ui: &mut egui::Ui, m: &Model, t: u8, page: &mut String, machine_pick: &mut Option<u8>) -> Vec<(u16, u16)> {
    let variant = m.track_view(t).variant.map(str::to_string);
    let pages = track_pages(m, t);
    ui.horizontal(|ui| {
        *machine_pick = crate::machine_ui::header_picker(ui, m, t);
        if let Some(v) = variant {
            ui.label(RichText::new(format!("· {v}")).size(16.0).color(theme::ACCENT));
        }
    });
    ui.add_space(6.0);
    if pages.is_empty() {
        ui.label(RichText::new("No parameters known for this machine yet.").color(theme::DIM));
        return Vec::new();
    }
    if !pages.iter().any(|p| p.name == *page) {
        *page = pages[0].name.clone();
    }
    page_tabs(ui, &pages, page);
    ui.add_space(8.0);
    match pages.iter().find(|p| p.name == *page) {
        Some(open) => page_body(ui, open),
        None => Vec::new(),
    }
}

fn page_tabs(ui: &mut egui::Ui, pages: &[Page], open: &mut String) {
    ui.horizontal_wrapped(|ui| {
        for p in pages {
            let on = p.name == *open;
            let text = RichText::new(&p.name).size(13.0).color(theme::TEXT);
            if ui.selectable_label(on, text).clicked() {
                *open = p.name.clone();
            }
        }
    });
}

/// The rows of one page; returns the edits.
pub(crate) fn page_body(ui: &mut egui::Ui, page: &Page) -> Vec<(u16, u16)> {
    let mut edits = Vec::new();
    if page.read_only() || page.rows.is_empty() {
        ui.label(RichText::new("read-only here: edit on the DN2").size(12.0).strong().color(theme::WARN));
    }
    if let Some(n) = &page.note {
        ui.add(egui::Label::new(RichText::new(n).size(12.0).color(theme::DIM)).wrap());
    }
    ui.add_space(4.0);
    egui::ScrollArea::vertical().show(ui, |ui| {
        for row in &page.rows {
            ui.horizontal(|ui| {
                ui.spacing_mut().item_spacing = Vec2::new(6.0, 6.0);
                if !row.label.is_empty() {
                    ui.add_sized([34.0, 108.0], egui::Label::new(RichText::new(&row.label).size(12.0).color(theme::DIM)));
                }
                for k in &row.knobs {
                    let spec = KnobSpec {
                        short: &k.short,
                        name: &k.name,
                        place: k.place.as_deref(),
                        min: k.min,
                        max: k.max,
                        default: k.default,
                        value: k.value.map(|v| v as f32 / 256.0),
                        live: k.live,
                        // a control without an Overbridge id (dn2-wishes values) is never sent
                        read_only: k.id.is_none(),
                    };
                    let turned = knob(ui, &spec);
                    if let (Some(id), Some(v)) = (k.id, turned) {
                        edits.push((id, (v.clamp(0.0, 127.99) * 256.0).round() as u16));
                    }
                }
            });
            ui.add_space(4.0);
        }
        for l in &page.lines {
            ui.label(RichText::new(l).monospace().size(13.0).color(theme::TEXT));
        }
    });
    edits
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_view_round_trips_through_its_key_and_bad_keys_are_none() {
        let mut all = vec![Sel::Master, Sel::Input, Sel::Fx(FxKind::Delay), Sel::Fx(FxKind::Reverb), Sel::Fx(FxKind::Chorus)];
        all.extend((0..16).map(Sel::Track));
        for s in all {
            assert_eq!(Sel::from_key(&s.key()), Some(s));
        }
        for bad in ["", "t0", "t17", "t", "tx", "Master", "mixer"] {
            assert_eq!(Sel::from_key(bad), None, "{bad}");
        }
    }

    #[test]
    fn the_old_tab_names_still_work() {
        assert_eq!(Sel::from_tab("mixer"), Some(Sel::Master));
        assert_eq!(Sel::from_tab("sendfx"), Some(Sel::Fx(FxKind::Delay)));
        assert_eq!(Sel::from_tab("chorus"), Some(Sel::Fx(FxKind::Chorus)));
        assert_eq!(Sel::from_tab("nope"), None);
        // the KIT page is gone: an old saved "kit" (or --tab kit) opens MASTER
        assert_eq!(Sel::from_key("kit"), Some(Sel::Master));
        assert_eq!(Sel::from_tab("kit"), Some(Sel::Master));
    }
}

/// The view a key selects: 1-8 = tracks 1-8, Q-I = tracks 9-16 (the physical key);
/// 9 / 0 / - / = = DELAY / REVERB / CHORUS / MASTER, the row of keys after the eight (the User, 2026-12-17).
pub fn sel_for_key(key: egui::Key) -> Option<Sel> {
    use egui::Key::*;
    if let Some(n) = [Num1, Num2, Num3, Num4, Num5, Num6, Num7, Num8].iter().position(|k| *k == key) {
        return Some(Sel::Track(n as u8));
    }
    // the row under them, Q..I, tracks 9-16 (the User, 2026-12-20: "make the keys q to o select the 9/16 tracks
    // (not shift 1-8)")
    if let Some(n) = [Q, W, E, R, T, Y, U, I].iter().position(|k| *k == key) {
        return Some(Sel::Track(n as u8 + 8));
    }
    match key {
        // 9 INPUT, 0 the send FX, - MASTER (the User, 2026-12-20)
        Num9 => Some(Sel::Input),
        Num0 => Some(Sel::Fx(FxKind::Delay)),
        Minus => Some(Sel::Master),
        _ => None,
    }
}

#[cfg(test)]
mod key_tests {
    use super::*;

    #[test]
    fn number_keys_pick_tracks_and_shift_the_upper_eight() {
        assert_eq!(sel_for_key(egui::Key::Num1), Some(Sel::Track(0)));
        assert_eq!(sel_for_key(egui::Key::Num8), Some(Sel::Track(7)));
        assert_eq!(sel_for_key(egui::Key::Q), Some(Sel::Track(8)));
        assert_eq!(sel_for_key(egui::Key::I), Some(Sel::Track(15)));
        assert_eq!(sel_for_key(egui::Key::A), None);
    }

    #[test]
    fn the_keys_after_the_eight_open_the_sends_and_master() {
        assert_eq!(sel_for_key(egui::Key::Num9), Some(Sel::Input));
        assert_eq!(sel_for_key(egui::Key::Num0), Some(Sel::Fx(FxKind::Delay)));
        assert_eq!(sel_for_key(egui::Key::Minus), Some(Sel::Master));
        assert_eq!(sel_for_key(egui::Key::Equals), None);
    }
}
