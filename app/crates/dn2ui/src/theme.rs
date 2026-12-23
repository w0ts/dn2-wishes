// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Our own look: dark, flat, one accent.

use egui::{self, Color32, CornerRadius, Stroke};

pub const BG: Color32 = Color32::from_rgb(0x12, 0x14, 0x18);
pub const PANEL: Color32 = Color32::from_rgb(0x1a, 0x1d, 0x23);
pub const CARD: Color32 = Color32::from_rgb(0x22, 0x26, 0x2d);
pub const LINE: Color32 = Color32::from_rgb(0x32, 0x37, 0x40);
pub const TEXT: Color32 = Color32::from_rgb(0xe4, 0xe7, 0xec);
pub const DIM: Color32 = Color32::from_rgb(0xa4, 0xac, 0xb8);
pub const ACCENT: Color32 = Color32::from_rgb(0x4c, 0xc9, 0xb0);
/// Panel title colours (text, >= 4.5:1 on PANEL) for the filter, amp and modulation areas.
pub const FILT: Color32 = Color32::from_rgb(0xe8, 0xa8, 0x78);
pub const AMPC: Color32 = Color32::from_rgb(0xf0, 0x9a, 0x9a);
pub const MODC: Color32 = Color32::from_rgb(0x8a, 0xb8, 0xf0);
/// The dark well behind a drawn curve.
pub const WELL: Color32 = Color32::from_rgb(0x0e, 0x10, 0x13);
pub const WARN: Color32 = Color32::from_rgb(0xe0, 0x8a, 0x4a);

/// The app's and the plugin's window: our look for the whole context (always dark).
pub fn apply(ctx: &egui::Context) {
    // always dark: eframe follows the macOS theme, and in light mode egui used its own light visuals (light-blue
    // selection, white text on it) instead of ours (seen in the live window, 2026-12-17)
    ctx.set_theme(egui::ThemePreference::Dark);
    ctx.set_visuals_of(egui::Theme::Dark, visuals());
}

/// The whole style a context gets from [`apply`]: egui's dark style with our visuals.
pub fn style() -> egui::Style {
    egui::Style { visuals: visuals(), ..egui::Theme::Dark.default_style() }
}

/// [`style`], built once: set on the embedded editor's `Ui`s every frame.
fn shared_style() -> std::sync::Arc<egui::Style> {
    static STYLE: std::sync::OnceLock<std::sync::Arc<egui::Style>> = std::sync::OnceLock::new();
    STYLE.get_or_init(|| std::sync::Arc::new(style())).clone()
}

/// The key under which the editor marks a context it is embedded in (`Host::Embedded`); never set by the window or
/// the plugin, so their windows stay exactly as egui draws them.
fn embedded_id() -> egui::Id {
    egui::Id::unique("dn2ui-embedded-look")
}

/// Embedded in another app: our look inside this `Ui` only (and, through [`window`], the editor's own windows); the
/// context's style and theme are left as the app set them.
pub fn scope(ui: &mut egui::Ui) {
    ui.ctx().data_mut(|d| d.insert_temp(embedded_id(), true));
    ui.set_style(shared_style());
}

pub(crate) fn embedded(ctx: &egui::Context) -> bool {
    ctx.data(|d| d.get_temp::<bool>(embedded_id())).unwrap_or(false)
}

/// One of the editor's floating windows: when the editor is embedded, framed in our look and with an id of our own
/// (`name`: a window's id is its title by default, and the embedding app may have a "Settings" too); as before
/// otherwise.
pub fn window<'a>(w: egui::Window<'a>, ctx: &egui::Context, name: &str) -> egui::Window<'a> {
    if embedded(ctx) {
        w.frame(egui::Frame::window(&shared_style())).id(embedded_id().with(name))
    } else {
        w
    }
}

/// The editor's modal: framed in our look when the editor is embedded; as before otherwise.
pub fn modal(m: egui::Modal, ctx: &egui::Context) -> egui::Modal {
    if embedded(ctx) {
        m.frame(egui::Frame::popup(&shared_style()))
    } else {
        m
    }
}

/// The contents of one of the editor's floating windows or its modal: our look when the editor is embedded (the
/// context's style is the embedding app's); nothing changes otherwise.
pub fn inside(ui: &mut egui::Ui) {
    if embedded(ui.ctx()) {
        ui.set_style(shared_style());
    }
}

/// Our visuals: dark, flat, one accent.
pub fn visuals() -> egui::Visuals {
    let mut v = egui::Visuals::dark();
    v.panel_fill = BG;
    v.window_fill = PANEL;
    v.extreme_bg_color = PANEL;
    // every widget state gets the bright text colour explicitly: labels, checkbox and tab text, strong text
    // (`RichText::strong` and widget text ignore override_text_color in places and fell back to dark grey)
    v.override_text_color = Some(TEXT);
    for w in [&mut v.widgets.noninteractive, &mut v.widgets.inactive, &mut v.widgets.hovered, &mut v.widgets.active, &mut v.widgets.open] {
        w.fg_stroke = Stroke::new(1.0, TEXT);
    }
    v.selection.bg_fill = ACCENT.gamma_multiply(0.5);
    v.selection.stroke = Stroke::new(1.0, ACCENT);
    for w in [&mut v.widgets.noninteractive, &mut v.widgets.inactive, &mut v.widgets.hovered, &mut v.widgets.active] {
        w.corner_radius = CornerRadius::same(6);
    }
    v.widgets.inactive.bg_fill = CARD;
    v.widgets.inactive.weak_bg_fill = CARD;
    v.widgets.hovered.bg_fill = LINE;
    v.widgets.hovered.weak_bg_fill = LINE;
    v
}

#[cfg(test)]
mod tests {
    use super::*;

    /// WCAG relative luminance and contrast ratio.
    pub fn contrast(a: Color32, b: Color32) -> f32 {
        fn lin(c: u8) -> f32 {
            let c = c as f32 / 255.0;
            if c <= 0.03928 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) }
        }
        let l = |c: Color32| 0.2126 * lin(c.r()) + 0.7152 * lin(c.g()) + 0.0722 * lin(c.b());
        let (x, y) = (l(a), l(b));
        (x.max(y) + 0.05) / (x.min(y) + 0.05)
    }

    #[test]
    fn every_text_colour_reads_on_every_background() {
        for bg in [BG, PANEL, CARD] {
            for (name, fg) in [("TEXT", TEXT), ("DIM", DIM), ("ACCENT", ACCENT), ("WARN", WARN), ("FILT", FILT), ("AMPC", AMPC), ("MODC", MODC)] {
                let c = contrast(fg, bg);
                assert!(c >= 4.5, "{name} on {bg:?} is only {c:.2}:1");
            }
        }
    }

    #[test]
    fn widget_text_is_bright_in_every_state() {
        let ctx = egui::Context::default();
        apply(&ctx);
        let v = ctx.global_style().visuals.clone();
        for w in [v.widgets.noninteractive, v.widgets.inactive, v.widgets.hovered, v.widgets.active, v.widgets.open] {
            assert!(contrast(w.fg_stroke.color, BG) >= 4.5);
            assert!(contrast(w.fg_stroke.color, CARD) >= 4.5);
        }
    }

    /// A character without a glyph is drawn as a box.
    #[test]
    fn the_fonts_have_every_special_character_we_write() {
        let ctx = egui::Context::default();
        apply(&ctx);
        ctx.run_ui(Default::default(), |_| {}).textures_delta.clear();
        for c in "·—…".chars() {
            for id in [egui::FontId::proportional(12.0), egui::FontId::monospace(12.0)] {
                assert!(ctx.fonts_mut(|f| f.has_glyph(&id, c)), "{c} in {id:?}");
            }
        }
    }
}
