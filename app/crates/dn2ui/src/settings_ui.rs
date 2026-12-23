// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Settings window (Cmd+, or the Settings button; Esc or Cmd+W closes it): Audio (output buffer, USB jitter
//! allowance, output device, the live latency and underruns) and General (the wishes poll, USB mode).

use crate::monitor::MonStatus;
use crate::settings::{Settings, BUFFER_SIZES, JITTER_RANGE_MS};
use crate::theme;
use egui::{self, RichText};

/// A change made in the window this frame.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Action {
    Buffer(Option<u32>),
    Jitter(u32),
    Output(Option<String>),
    Monitor(bool),
    AutoUsb(bool),
}

/// Everything the window shows.
pub struct View<'a> {
    pub settings: &'a Settings,
    pub monitor_on: bool,
    pub status: Option<MonStatus>,
    /// Output devices by name.
    pub devices: &'a [String],
    pub auto_usb: bool,
    /// In the plugin the host plays the sound, and the options are the app's.
    pub plugin: bool,
    /// Inside another app (`Host::Embedded`; `plugin` is set too: that app plays the sound).
    pub embedded: bool,
}

/// True when Cmd+, was pressed this frame (macOS's Settings shortcut).
pub fn open_shortcut(ctx: &egui::Context) -> bool {
    ctx.input_mut(|i| i.consume_key(egui::Modifiers::COMMAND, egui::Key::Comma))
}

/// True when Esc or Cmd+W was pressed this frame (only asked while the window is open).
pub fn close_shortcut(ctx: &egui::Context) -> bool {
    ctx.input_mut(|i| i.consume_key(egui::Modifiers::NONE, egui::Key::Escape) || i.consume_key(egui::Modifiers::COMMAND, egui::Key::W))
}

fn section(ui: &mut egui::Ui, title: &str) {
    ui.add_space(6.0);
    ui.label(RichText::new(title).size(14.0).strong().color(theme::ACCENT));
    ui.separator();
}

fn audio(ui: &mut egui::Ui, v: &View, out: &mut Vec<Action>) {
    section(ui, "Audio");
    let mut on = v.monitor_on;
    if ui.checkbox(&mut on, "Monitor DN2 main out").changed() {
        out.push(Action::Monitor(on));
    }
    let running = v.status.as_ref().and_then(|s| s.output.clone());
    egui::Grid::new("audio-grid").num_columns(2).spacing([16.0, 8.0]).show(ui, |ui| {
        let lb = ui.label("Output buffer").id;
        let shown = match (v.settings.buffer_frames, &running) {
            (Some(f), _) => format!("{f} frames"),
            (None, Some((_, f))) => format!("device default ({f} frames)"),
            (None, None) => "device default".into(),
        };
        egui::ComboBox::from_id_salt("buffer").selected_text(shown).width(200.0).show_ui(ui, |ui| {
            if ui.selectable_label(v.settings.buffer_frames.is_none(), "device default").clicked() {
                out.push(Action::Buffer(None));
            }
            for f in BUFFER_SIZES {
                if ui.selectable_label(v.settings.buffer_frames == Some(f), format!("{f} frames")).clicked() {
                    out.push(Action::Buffer(Some(f)));
                }
            }
        })
        .response
        .labelled_by(lb);
        ui.end_row();
        ui.label("USB jitter allowance");
        let mut j = v.settings.jitter_ms;
        let r = ui.add(egui::Slider::new(&mut j, JITTER_RANGE_MS.0..=JITTER_RANGE_MS.1).suffix(" ms").text("late USB delivery allowed"));
        if r.changed() {
            out.push(Action::Jitter(j));
        }
        ui.end_row();
        let ld = ui.label("Output device").id;
        let shown = v.settings.output.clone().unwrap_or_else(|| "follow the system output".into());
        egui::ComboBox::from_id_salt("output").selected_text(shown).width(260.0).show_ui(ui, |ui| {
            if ui.selectable_label(v.settings.output.is_none(), "follow the system output").clicked() {
                out.push(Action::Output(None));
            }
            for d in v.devices {
                if ui.selectable_label(v.settings.output.as_deref() == Some(d.as_str()), d).clicked() {
                    out.push(Action::Output(Some(d.clone())));
                }
            }
        })
        .response
        .labelled_by(ld);
        ui.end_row();
    });
    ui.add_space(4.0);
    let line = match (&v.status, v.monitor_on) {
        (_, false) => "monitor off".to_string(),
        (Some(s), true) => match (&s.latency, &s.output) {
            (Some(l), Some((dev, f))) => format!("latency {}\n{} underrun(s) since start  ·  {} to \"{dev}\", buffer {f} frames", l.line(), s.underruns, s.source),
            _ => format!("starting…  ·  {} underrun(s) since start", s.underruns),
        },
        (None, true) => "starting…".to_string(),
    };
    ui.label(RichText::new(line).monospace().size(12.0).color(theme::TEXT));
    ui.add(egui::Label::new(RichText::new("The buffer and the device restart only the output stream (the USB input keeps running). The jitter allowance sizes the ring: it restarts the monitor (input too).").size(11.5).color(theme::DIM)).wrap());
}

fn general(ui: &mut egui::Ui, v: &View, out: &mut Vec<Action>) {
    // no Wishes switch: the app asks the DN2 and shows stock's or Wishes' parts by itself (the User, 2026-12-21: "it
    // should be automatic. not a switch"); the USB mode is the app's business, so the plugin has no General section
    if v.plugin {
        return;
    }
    section(ui, "General");
    let mut a = v.auto_usb;
    if ui.checkbox(&mut a, "Auto-switch USB mode (needs Wishes 2.0 on the DN2)").changed() {
        out.push(Action::AutoUsb(a));
    }
}

/// The window; `open` goes false when it is closed (its x, Esc, Cmd+W).
pub fn window(ctx: &egui::Context, open: &mut bool, v: &View) -> Vec<Action> {
    let mut out = Vec::new();
    if *open && close_shortcut(ctx) {
        *open = false;
    }
    let w = egui::Window::new("Settings").open(open).collapsible(false).resizable(false).default_width(560.0).anchor(egui::Align2::CENTER_TOP, [0.0, 80.0]);
    theme::window(w, ctx, "settings").show(ctx, |ui| {
        theme::inside(ui);
        ui.set_width(560.0);
        if !v.plugin {
            audio(ui, v, &mut out);
        }
        general(ui, v, &mut out);
        ui.add_space(4.0);
        let text = if v.embedded { "The app the editor is in plays the sound  ·  Esc closes" } else if v.plugin { "The host plays the sound: its buffer and device are set there, the safety buffer under PLUGIN  ·  Esc closes" } else { if cfg!(target_os = "macos") { "Saved in ~/Library/Application Support/Wishes/settings.json  ·  Esc or Cmd+W closes" } else { "Saved in %APPDATA%\\Wishes\\settings.json  ·  Esc or Ctrl+W closes" } };
        ui.label(RichText::new(text).size(11.0).color(theme::DIM));
    });
    out
}
