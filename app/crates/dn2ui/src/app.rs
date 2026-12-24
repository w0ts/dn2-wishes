// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The whole editor, drawn into the `egui::Ui` it is given (the app's window or the plugin's): link indicator and kit name on top, the 16-track strip, the selected track's pages, a status line.
//! Drawing lives in `view`; this file owns the connection, the throttled writes and the wishes poll.

mod undoing;

#[cfg(test)]
mod embedding_tests;

use crate::history::Past;
use crate::host::{Host, Kept};
use crate::link::LinkInfo;
use crate::midi::{Cmd, Evt, Midi};
use crate::model::Model;
use crate::monitor::{MonCmd, Monitor};
use crate::meter::MeterBank;
use crate::livectl::{LiveCmd, LiveView};
use crate::strips::{self, Dn2Side, MuteSolo, StripState};
use obaudio::mix::{master_gain, track_gains, MixGains};
use std::sync::{Arc, Mutex};
use crate::theme;
use crate::settings::Settings;
use crate::settings_ui::{self, Action};
use crate::view::{self, Header, Sel};
use egui::{self, RichText};
use obclient::{Event, Transport};
use std::collections::HashMap;
use std::sync::mpsc::{channel, Receiver};
use std::time::{Duration, Instant};

/// Between two sends of the knobs moved (a drag): about the DN2's own encoder pace (the User, 2026-12-20: "when move
/// params on the overbridge app, cpu goes over"). Measured 2026-12-20: the DN2 itself reports a turned knob at most
/// ~40 values a second; a two-knob graph drag at 25 ms sent ~80.
const SEND_INTERVAL: Duration = Duration::from_millis(40);
/// The app's own reads (the kit, the routes, the lamps) wait while parameters move, from the app or the DN2's own
/// knobs, and this long after: the DN2's CPU went over when they came in during knob moves (the User, 2026-12-20).
const QUIET: Duration = Duration::from_millis(1500);
/// A changed option is written to the settings file this long after the first change.
const SAVE_DEBOUNCE: Duration = Duration::from_secs(1);
/// The kit is read again this long after our last write: the DN2 may attach or change the sound's wishes link.
const REREAD_AFTER_WRITE: Duration = Duration::from_millis(400);
/// CUE VOL / CUE MIX while dragged: at most one CUE SET this often; the last value is always sent.
const CUE_LEVEL_INTERVAL: Duration = Duration::from_millis(50);
/// A dragged CUE VOL / MIX is shown as dragged this long, then as the DN2 answered.
const CUE_LEVEL_SHOW: Duration = Duration::from_millis(400);

struct Connected {
    transport: Box<dyn Transport>,
    rx: Receiver<Event>,
    model: Model,
    info: LinkInfo,
}

enum Link {
    Connecting(Receiver<Result<Connected, String>>),
    Up(Connected),
    /// Not connected: why, and when the next try starts by itself.
    Down(String, Instant),
}

/// How long the link waits before trying again by itself after a failure or a lost DN2.
const RETRY: Duration = Duration::from_secs(2);

/// macOS: the room the window buttons take at the bar's left (the bar is the title bar). Elsewhere the window has its own.
const TRAFFIC_LIGHTS_W: f32 = if cfg!(target_os = "macos") { 64.0 } else { 0.0 };
/// The settings' key, as the system writes it.
const SETTINGS_TIP: &str = if cfg!(target_os = "macos") { "Settings (Cmd+,)" } else { "Settings (Ctrl+,)" };

pub struct App {
    host: Host,
    /// The PLUGIN window (routing, the song's project) is open.
    host_open: bool,
    link: Link,
    selected: Sel,
    /// The open page tab (by name, so a rebuilt track keeps its tab when the page still exists).
    page: String,
    /// Latest value per control waiting to be sent (throttled).
    pending: HashMap<(u8, u16), u16>,
    sent: crate::sent::Sent,
    last_flush: Instant,
    /// A parameter last moved (ours sent, or the DN2 reported one): the reads wait for [`QUIET`].
    moved_at: Option<Instant>,
    /// A kit read is due at this time (after a write).
    reread_at: Option<Instant>,
    lamps: crate::lamps_poll::LampsPoll,
    monitor: Option<Monitor>,
    /// Before `midi`: dropped first, while the port is still open.
    #[cfg(feature = "launchpad")]
    pads: crate::launchpads::Pads,
    midi: Midi,
    /// The dn2-wishes cells' editing (command 90): READs shown, the user's values while a SET is pending, the notice.
    wedit_ui: crate::wedit_ui::WeditUi,
    /// The last MATRIX EDIT LIST asked: its track and when (the shown track's routes are listed every few seconds).
    mx_listed: Option<(u8, Instant)>,
    /// The preset browser ("Preset…" in a track's header).
    presets: crate::preset_ui::PresetBrowser,
    /// The KIT window and the preset SAVE window (commands 92 / 93), and the questions before their writes.
    kits: crate::kit_ui::KitUi,
    /// The DN2's whole project, kept on this Mac ("SNAPSHOTS" in the title bar).
    snapshots: crate::snapshots::Snapshots,
    auto_usb: bool,
    /// The app's track and the DN2's active track follow each other (the User, 2026-12-20: "remove the follow button. it
    /// should follow dn2-> app and app->dn2"): `seen` = the DN2's track last followed, `asked` = the track last sent
    /// to the DN2 (49 TRACK), so each choice is sent once.
    seen: Option<u8>,
    asked: Option<u8>,
    keeper_msg: String,
    /// The computer keyboard as a MIDI keyboard (`keynotes`).
    keynotes: crate::keynotes::KeyNotes,
    /// When the keyboard's octave last changed: its badge in the title bar is lit for a moment.
    octave_at: Option<Instant>,
    ctx: egui::Context,
    settings: Settings,
    /// What the settings file holds now, and since when `settings` differs from it (saved 1 s after a change).
    last_saved: Settings,
    dirty_since: Option<Instant>,
    settings_open: bool,
    /// Output device names for the Settings window, and when they were listed.
    devices: (Vec<String>, Option<Instant>),
    /// A picked machine (track, type): sent when the fresh kit read it asked for arrives.
    machine_job: Option<(u8, u8)>,
    /// A kit read arrived in this frame.
    fresh_kit: bool,
    past: Arc<Mutex<Past>>,
    /// An undo or redo that runs, and those asked for meanwhile (true = undo).
    restore: Option<crate::undo::Restore>,
    restores: std::collections::VecDeque<bool>,
    /// The last machine change's outcome, for the status line.
    note: String,
    /// MUTE / SOLO of the app's own mix (this Mac only).
    ms: MuteSolo,
    /// The app's mix gains, shared with the monitor's audio callbacks (survive a monitor restart).
    mix: Arc<MixGains>,
    /// MASTER's fader position (0..1).
    master: f32,
    /// The DN2's sequencer mutes and cue as live control last saw them (and the 30 1b messages since).
    live: LiveView,
    /// CUE VOL / MIX waiting to be sent, when the last was sent, and what the knobs show while dragged.
    cue_pending: Option<(u8, u8)>,
    cue_sent_at: Instant,
    cue_shown: Option<((u8, u8), Instant)>,
    /// The strips' meters, fed from the monitor's audio while it runs.
    bank: MeterBank,
    /// The editor's keys act this frame: always in its own window and the plugin; embedded, only while the pointer is
    /// over the editor (the embedding app keeps its keys otherwise).
    keys_here: bool,
}

/// `App::offline`'s link: takes everything, sends nothing.
struct NoDn2;

impl Transport for NoDn2 {
    fn connect(&mut self) -> obclient::Result<()> {
        Ok(())
    }
    fn read_kit(&mut self) -> obclient::Result<obclient::Kit> {
        Err(obclient::Error::State("no DN2: a saved kit"))
    }
    fn request_kit(&self) -> obclient::Result<()> {
        Ok(())
    }
    fn subscribe(&mut self) -> obclient::Result<Receiver<Event>> {
        Ok(channel().1)
    }
    fn set_parameter(&self, _track: u8, _id: u16, _value: u16) -> obclient::Result<()> {
        Ok(())
    }
    fn close(&mut self) {}
    fn describe(&self) -> String {
        "a saved kit, no DN2".into()
    }
}

fn start_connect(ctx: egui::Context) -> Link {
    let (tx, rx) = channel();
    std::thread::spawn(move || {
        let r = (|| {
            // B (direct USB) when Elektron's driver extension is off, A (the Engine) otherwise
            let (mut t, info) = crate::link::open_info(crate::link::Want::Auto)?;
            let kit = t.read_kit().map_err(|e| e.to_string())?;
            let rx = t.subscribe().map_err(|e| e.to_string())?;
            Ok(Connected { transport: t, rx, model: Model::new(kit), info })
        })();
        let _ = tx.send(r);
        ctx.request_repaint();
    });
    Link::Connecting(rx)
}

impl App {
    pub fn new(ctx: egui::Context, settings: Settings, host: Host) -> App {
        let link = start_connect(ctx.clone());
        let mut app = App::build(ctx.clone(), link, settings, host, Midi::start(ctx));
        if !app.host.is_window() {
            return app; // the host (or the app the editor is in) plays the sound; the USB mode is the app's business
        }
        #[cfg(feature = "launchpad")]
        {
            app.pads = crate::launchpads::Pads::new(&app.midi.tap, &app.settings.launchpad);
        }
        // the saved options: the app's output level, the monitor and the auto USB-mode switch as they were
        app.mix.set_master(master_gain(app.master));
        if app.settings.monitor {
            app.monitor = Some(Monitor::start(&app.settings, app.mix.clone()));
        }
        if app.auto_usb {
            app.midi.send(Cmd::Keeper(true));
        }
        app
    }

    /// The whole editor on a saved kit, with no DN2, no USB and no MIDI: for pictures and tests.
    pub fn offline(ctx: egui::Context, kit: obclient::Kit, settings: Settings, host: Host) -> App {
        App::over(ctx, kit, Box::new(NoDn2), channel().1, settings, host)
    }

    fn over(ctx: egui::Context, kit: obclient::Kit, transport: Box<dyn Transport>, rx: Receiver<Event>, settings: Settings, host: Host) -> App {
        let c = Connected { transport, rx, model: Model::new(kit), info: LinkInfo::dn2d() };
        App::build(ctx, Link::Up(c), settings, host, Midi::off())
    }

    fn build(ctx: egui::Context, link: Link, settings: Settings, host: Host, midi: Midi) -> App {
        let (kept, mix, auto_usb) = match &host {
            Host::Window => (Kept { ms: MuteSolo::default(), master: settings.master, view: settings.view }, Arc::new(MixGains::default()), settings.auto_usb),
            Host::Plugin(p) => (p.kept(), p.mix(), false),
            Host::Embedded(e) => (e.kept(), e.mix().unwrap_or_default(), false),
        };
        let Kept { ms, master, view } = kept;
        let past = match &host {
            Host::Window => Default::default(),
            Host::Plugin(p) => p.past(),
            Host::Embedded(e) => e.past(),
        };
        App {
            host,
            host_open: false,
            link,
            selected: view,
            page: "LFO1".to_string(),
            pending: HashMap::new(),
            sent: Default::default(),
            last_flush: Instant::now(),
            moved_at: None,
            reread_at: None,
            lamps: Default::default(),
            monitor: None,
            #[cfg(feature = "launchpad")]
            pads: crate::launchpads::Pads::off(),
            midi,
            wedit_ui: crate::wedit_ui::WeditUi::new(),
            mx_listed: None,
            presets: crate::preset_ui::PresetBrowser::new(),
            kits: crate::kit_ui::KitUi::new(),
            snapshots: crate::snapshots::Snapshots::new(),
            auto_usb,
            seen: None,
            asked: None,
            keeper_msg: String::new(),
            keynotes: Default::default(),
            octave_at: None,
            ctx,
            last_saved: settings.clone(),
            dirty_since: None,
            settings,
            settings_open: false,
            devices: (Vec::new(), None),
            machine_job: None,
            fresh_kit: false,
            past,
            restore: None,
            restores: Default::default(),
            note: String::new(),
            ms,
            mix,
            master,
            live: LiveView::default(),
            cue_pending: None,
            cue_sent_at: Instant::now(),
            cue_shown: None,
            bank: MeterBank::default(),
            keys_here: true,
        }
    }

    fn poll(&mut self) {
        let mut next = None;
        match &mut self.link {
            Link::Connecting(rx) => {
                if let Ok(r) = rx.try_recv() {
                    next = Some(match r {
                        Ok(mut c) => {
                            if let Some(p) = crate::learn::default_path() {
                                c.model.learned = crate::learn::Learned::load(&p);
                            }
                            // the strips' SEQ and CUE: the DN2's masks and cue, read once (MIXER, LIVE STATUS)
                            self.midi.send(Cmd::Live(LiveCmd::Sync));
                            self.lamps = Default::default();
                            // a (re)connect may follow a DN2 boot: command 90 starts afresh (its READs are forgotten);
                            // always asked: the app finds stock or Wishes by itself (the User, 2026-12-21: "it should be
                            // automatic. not a switch")
                            self.midi.wedit.start(&self.midi);
                            self.sent.forget();
                            self.fresh_kit = true;
                            Link::Up(c)
                        }
                        Err(e) => Link::Down(e, Instant::now() + RETRY),
                    });
                }
            }
            Link::Up(c) => {
                let mut reread = false;
                while let Ok(ev) = c.rx.try_recv() {
                    if let Event::Closed(why) = &ev {
                        next = Some(Link::Down(why.clone(), Instant::now() + RETRY));
                        break;
                    }
                    self.fresh_kit |= matches!(ev, Event::Kit(_));
                    if let Event::SeqMute { track, muted } = ev {
                        match self.live.seq_mute.as_mut() {
                            Some(m) => *m = if muted { *m | 1 << track } else { *m & !(1 << track) },
                            // the other tracks' mutes are not known yet: read the whole mask
                            None => self.midi.send(Cmd::Live(LiveCmd::Sync)),
                        }
                    }
                    match &ev {
                        Event::Param(p) => {
                            self.sent.heard(crate::model::Model::key(p.track, p.id));
                            self.moved_at = Some(Instant::now());
                        }
                        Event::Kit(_) => self.sent.forget(),
                        _ => {}
                    }
                    reread |= c.model.apply(&ev);
                }
                if c.model.learned.take_dirty() {
                    if let Some(p) = crate::learn::default_path() {
                        if let Err(e) = c.model.learned.save(&p) {
                            eprintln!("learned ids not saved: {e}");
                        }
                    }
                }
                // a machine type changed on the DN2: read the kit again, the pages are rebuilt when it arrives
                if reread {
                    let _ = c.transport.request_kit();
                }
                #[cfg(feature = "launchpad")]
                {
                    // the masks are read once the DN2 answered live control: it runs Wishes
                    let wishes = matches!(self.link, Link::Up(_)) && self.live.seq_mute.is_some();
                    self.pads.tick(wishes);
                }
                self.wishes_tick(Instant::now());
            }
            Link::Down(_, at) => {
                // a lost or absent DN2: try again by itself, and keep the window ticking until then
                let now = Instant::now();
                if now >= *at {
                    next = Some(start_connect(self.ctx.clone()));
                } else {
                    self.ctx.request_repaint_after(*at - now);
                }
            }
        }
        if let Some(l) = next {
            if !matches!(l, Link::Up(_)) {
                self.undo_stops();
            }
            self.link = l;
        }
    }

    /// Parameters are moving (or moved less than [`QUIET`] ago): the app's own reads wait.
    fn busy(&self, now: Instant) -> bool {
        self.moved_at.is_some_and(|t| now.saturating_duration_since(t) < QUIET) || self.ctx.input(|i| i.pointer.any_down())
    }

    /// The wishes poll: a kit read every 2 s (and after a write), the new links fetched over MIDI one at a time.
    fn wishes_tick(&mut self, now: Instant) {
        while let Ok(e) = self.midi.rx.try_recv() {
            match e {
                Evt::Fetched(l, r) => {
                    if let Link::Up(c) = &mut self.link {
                        c.model.wishes.on_result(&l, r, now);
                    }
                }
                Evt::Keeper(m) => self.keeper_msg = m,
                Evt::Live(v) => self.live = v,
                Evt::Lamps(got) => {
                    self.lamps.answered(got.is_some());
                    if let Link::Up(c) = &mut self.link {
                        c.model.set_lamps(got.unwrap_or_default());
                        self.wedit_ui.full = c.model.lamps.full_effects.clone();
                        self.presets.set_wide(&c.model.lamps.wide);
                    }
                }
            }
        }
        if self.busy(now) {
            return; // the reads wait: the kit, the links, the lamps (a write's reread stays due)
        }
        let Link::Up(c) = &mut self.link else { return };
        let write_reread = self.reread_at.is_some_and(|t| now >= t);
        if write_reread {
            self.reread_at = None;
        }
        // the periodic kit read waits while a command 90 drag runs (wishes' W2 advice); it stays due
        if (!self.midi.wedit.kit_poll_should_skip() && c.model.wishes.poll_due(now)) || write_reread {
            let _ = c.transport.request_kit();
        }
        // stock 1.12 has no wishes records or lamps: nothing to ask it beyond the kit
        if self.wedit_ui.stock() {
            return;
        }
        if let Some(l) = c.model.wishes.next_request() {
            self.midi.send(Cmd::Get(l));
        }
        // what is in use decides what fits
        let uses = crate::lamps_poll::uses(&c.model, &self.wedit_ui);
        if !self.midi.wedit.kit_poll_should_skip() && self.lamps.due(uses, now) {
            self.midi.send(Cmd::Lamps);
        }
    }

    fn flush(&mut self) {
        if self.pending.is_empty() {
            if let (false, Link::Up(c)) = (self.ctx.input(|i| i.pointer.any_down()), &mut self.link) {
                self.sent.settle().into_iter().for_each(|(t, id)| c.model.settle(t, id));
            }
            return;
        }
        if self.last_flush.elapsed() < SEND_INTERVAL {
            return;
        }
        if let Link::Up(c) = &self.link {
            for ((track, id), value) in self.pending.drain() {
                let track = if track == crate::model::KIT_TRACK { 0 } else { track };
                // the local value may carry a fraction (a drag); the DN2 gets the whole step that is shown
                let hi = crate::sent::step(value);
                if !self.sent.wanted((track, id), hi) {
                    continue;
                }
                // whole steps only, like Elektron's app (low byte 0)
                // routed by id: kit FX -> class 09, track level -> 0f, the rest -> 05 (obclient::send)
                if obclient::send::write(c.transport.as_ref(), track, id, (hi as u16) << 8).is_ok() {
                    self.sent.went((track, id), hi);
                    self.moved_at = Some(Instant::now());
                    self.reread_at = Some(Instant::now() + REREAD_AFTER_WRITE);
                }
            }
        }
        self.pending.clear();
        self.last_flush = Instant::now();
    }

    /// The master compressor's routing, the whole mask at once (class 0a, `obclient::comproute`); shown at once, the kit
    /// read after the write tells the truth. Not in the undo history (MASTER is played live).
    fn send_comp_route(&mut self, mask: u32, now: Instant) {
        let Link::Up(c) = &mut self.link else { return };
        match obclient::send::write_comp_route(c.transport.as_ref(), mask) {
            Ok(()) => {
                c.model.set_comp_route(mask, now);
                self.moved_at = Some(now);
                self.reread_at = Some(now + REREAD_AFTER_WRITE);
            }
            Err(e) => self.note = format!("compressor routing not sent: {e}"),
        }
    }

    fn top_bar(&mut self, ui: &mut egui::Ui) {
        // the bar is the window's title bar: dragging its empty part moves the window, a double click zooms it
        let bar = ui.max_rect();
        let window = self.host.is_window();
        let sense = if window { egui::Sense::click_and_drag() } else { egui::Sense::hover() };
        let drag = ui.interact(bar, ui.scope_id().with("titlebar"), sense);
        if drag.drag_started() {
            ui.ctx().send_viewport_cmd(egui::ViewportCommand::StartDrag);
        }
        if drag.double_clicked() {
            let max = ui.ctx().input(|i| i.viewport().maximized.unwrap_or(false));
            ui.ctx().send_viewport_cmd(egui::ViewportCommand::Maximized(!max));
        }
        ui.horizontal_centered(|ui| {
            if window {
                ui.add_space(TRAFFIC_LIGHTS_W);
            }
            let (state, dot) = match &self.link {
                Link::Connecting(_) => ("connecting…".to_string(), theme::WARN),
                Link::Up(c) => (format!("connected · {}", c.transport.describe()), theme::ACCENT),
                Link::Down(e, _) => (format!("{e}\ntrying again every 2 s; click to try now"), theme::WARN),
            };
            let up = if let Link::Up(c) = &self.link { Some((&c.info, c.model.kit.name.as_str())) } else { None };
            let status = view::header(ui, &Header { dot, state, link: up.map(|u| u.0), kit: up.map(|u| u.1) });
            if status.clicked() && matches!(self.link, Link::Down(..)) {
                self.link = start_connect(self.ctx.clone());
            }
            ui.add_space(12.0);
            let text = RichText::new("COMPACT").size(12.0).color(if self.settings.compact { theme::TEXT } else { theme::DIM });
            let tip = "On: the 16 track strips show only their names; the input, returns and master get shorter. Off: meters, faders and SEQ / M / S";
            if ui.add(egui::Button::selectable(self.settings.compact, text)).on_hover_text(tip).clicked() {
                self.settings.compact = !self.settings.compact;
            }
            self.octave_badge(ui);
            // KIT is Wishes' (commands 92 / 93): not on stock 1.12
            if !self.wedit_ui.stock() {
                let text = RichText::new("KIT").size(12.0).color(if self.kits.is_open() { theme::TEXT } else { theme::DIM });
                let tip = "Save the active pattern's kit, or load a kit into it: the project's 128 kits and the kit library (needs Wishes 2.0)";
                if ui.add(egui::Button::selectable(self.kits.is_open(), text)).on_hover_text(tip).clicked() {
                    self.kits.toggle();
                }
            }
            self.undo_buttons(ui);
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                // embedded in another app (Fades) the settings have nothing to set: no gear (the User: "the most useless popup ever")
                if !self.host.is_embedded() && crate::icons::button(ui, 20.0, crate::icons::gear).on_hover_text(SETTINGS_TIP).clicked() {
                    self.settings_open = true;
                }
                if self.host.is_plugin() {
                    let text = RichText::new("PLUGIN").size(12.0).color(if self.host_open { theme::TEXT } else { theme::DIM });
                    if ui.add(egui::Button::selectable(self.host_open, text)).on_hover_text("Which DN2 track plays on which output, and the song's project").clicked() {
                        self.host_open = !self.host_open;
                    }
                }
                let text = RichText::new("SNAPSHOTS").size(12.0).color(theme::DIM);
                if ui.add(egui::Button::new(text).frame(false)).on_hover_text("Keep the DN2's whole project on this Mac, or load one back").clicked() {
                    self.snapshots.open(&self.ctx);
                }
            });
        });
    }

    /// The plugin's question (another project on the DN2 than in the song ...), under the title bar until it is answered.
    fn host_question(&mut self, ui: &mut egui::Ui) {
        let Host::Plugin(p) = &mut self.host else { return };
        if p.needs_answer() {
            egui::Panel::top("host-question").frame(egui::Frame::new().fill(theme::PANEL).inner_margin(egui::Margin::symmetric(14, 8))).show(ui, |ui| p.answer_ui(ui));
        }
    }

    fn host_window(&mut self, ctx: &egui::Context) {
        let Host::Plugin(p) = &mut self.host else { return };
        if self.host_open && settings_ui::close_shortcut(ctx) {
            self.host_open = false;
        }
        egui::Window::new("Plugin").open(&mut self.host_open).collapsible(false).resizable(false).anchor(egui::Align2::CENTER_CENTER, [0.0, 0.0]).show(ctx, |ui| p.page(ui));
    }

    fn snapshots_window(&mut self, ctx: &egui::Context) {
        if self.snapshots.show(ctx) {
            self.reread_at = Some(Instant::now() + REREAD_AFTER_WRITE);
        }
    }

    fn settings_window(&mut self, ctx: &egui::Context) {
        if self.keys_here && !self.host.is_embedded() && settings_ui::open_shortcut(ctx) {
            self.settings_open = true;
        }
        if !self.settings_open {
            return;
        }
        if self.host.is_window() && self.devices.1.is_none_or(|t| t.elapsed() > Duration::from_secs(2)) {
            self.devices = (output_devices(), Some(Instant::now()));
        }
        let view = settings_ui::View {
            settings: &self.settings,
            monitor_on: self.monitor.is_some(),
            status: self.monitor.as_ref().map(|m| m.status()),
            devices: &self.devices.0,
            auto_usb: self.auto_usb,
            plugin: !self.host.is_window(),
            embedded: self.host.is_embedded(),
        };
        let actions = settings_ui::window(ctx, &mut self.settings_open, &view);
        for a in actions {
            self.apply_setting(a);
        }
    }

    fn apply_setting(&mut self, a: Action) {
        match a {
            Action::Monitor(on) => self.monitor = if on { Some(Monitor::start(&self.settings, self.mix.clone())) } else { None },
            Action::AutoUsb(on) => {
                self.auto_usb = on;
                self.midi.send(Cmd::Keeper(on));
                if !on {
                    self.keeper_msg.clear();
                }
            }
            Action::Buffer(f) => {
                self.settings.buffer_frames = f;
                if let Some(m) = &self.monitor {
                    m.send(MonCmd::Buffer(f));
                }
            }
            Action::Output(o) => {
                self.settings.output = o.clone();
                if let Some(m) = &self.monitor {
                    m.send(MonCmd::Output(o));
                }
            }
            Action::Jitter(j) => {
                self.settings.jitter_ms = j;
                // the ring is sized when the input starts: a running monitor starts again with the new allowance
                if self.monitor.as_ref().is_some_and(|m| m.jitter_ms != j) {
                    self.monitor = None;
                    self.monitor = Some(Monitor::start(&self.settings, self.mix.clone()));
                }
            }
        }
        self.save_now();
    }

    /// Bring the saved options up to date with what the app shows now (not M / S / SEQ: they are live state).
    fn sync_settings(&mut self) {
        self.settings.monitor = self.monitor.is_some();
        self.settings.auto_usb = self.auto_usb;
        self.settings.master = self.master;
        self.settings.view = self.selected;
        #[cfg(feature = "launchpad")]
        {
            self.settings.launchpad = self.pads.saved();
        }
        let (inner, outer, minimized, full) = self.ctx.input(|i| {
            let v = i.viewport();
            (v.inner_rect, v.outer_rect, v.minimized.unwrap_or(false), v.fullscreen.unwrap_or(false))
        });
        if let (Some(i), Some(o), false, false) = (inner, outer, minimized, full) {
            if i.width() >= crate::winstate::MIN_SIZE.0 && i.height() >= crate::winstate::MIN_SIZE.1 {
                self.settings.window = Some(crate::winstate::WinGeom { x: o.min.x, y: o.min.y, w: i.width(), h: i.height() });
            }
        }
    }

    /// Keys 1-8 select tracks 1-8, Q-I tracks 9-16, P opens the preset window, 9 INPUT, 0 the send FX, - MASTER; not while a field has the keyboard, not with Cmd / Ctrl / Alt.
    fn key_select(&mut self, ctx: &egui::Context) {
        if !self.keys_here || ctx.egui_wants_keyboard_input() || self.presets.is_open() || self.kits.is_busy_ui() {
            return;
        }
        let picked = ctx.input(|i| {
            i.events.iter().find_map(|e| match e {
                // the physical key: Shift+1 is "!" as a logical key (macOS), and was missed (the User, 2026-12-17)
                egui::Event::Key { key, physical_key, pressed: true, repeat: false, modifiers, .. } if !modifiers.command && !modifiers.ctrl && !modifiers.alt => {
                    let k = physical_key.unwrap_or(*key);
                    // P: the preset window for the shown track (the User, 2026-12-20)
                    if k == egui::Key::P && !modifiers.shift {
                        return Some(None);
                    }
                    (!modifiers.shift).then(|| view::sel_for_key(k).map(Some)).flatten()
                }
                _ => None,
            })
        });
        match picked {
            Some(Some(sel)) => self.selected = sel,
            Some(None) => {
                if let Sel::Track(t) = self.selected {
                    self.presets.open(t, &self.midi);
                }
            }
            None => {}
        }
    }

    /// The computer keyboard's notes to the DN2's active track, live control's 53 PLAY (the User, 2026-12-20), in the app
    /// and in the plugin's window (the User, 2026-12-20: "can the keys works in the plugin ?"); in the plugin space stays
    /// the host's play / stop. Not while a text field has the keys; a release always goes out, and losing the focus ends
    /// every note.
    fn key_notes(&mut self, ctx: &egui::Context) {
        // in a host or another app, space stays theirs (play / stop); embedded, a press starts a note only while the
        // pointer is over the editor (a release always goes out)
        let plugin = !self.host.is_window();
        let typing = ctx.egui_wants_keyboard_input() || !self.keys_here;
        let events: Vec<(egui::Key, bool)> = ctx.input(|i| {
            i.events
                .iter()
                .filter_map(|e| match e {
                    egui::Event::Key { key, physical_key, pressed, repeat: false, modifiers, .. } if !modifiers.command && !modifiers.ctrl && !modifiers.alt => Some((physical_key.unwrap_or(*key), *pressed)),
                    egui::Event::WindowFocused(false) => Some((egui::Key::F35, false)),
                    _ => None,
                })
                .collect()
        });
        for (key, pressed) in events {
            if key == egui::Key::F35 {
                self.release_notes();
                continue;
            }
            if (pressed && typing) || (plugin && key == egui::Key::Space) {
                continue;
            }
            let Some(act) = self.keynotes.key(key, pressed) else { continue };
            use crate::keynotes::{note_name, NoteAct};
            use crate::play_live::PlayCmd;
            match act {
                NoteAct::On(n) => {
                    self.midi.send(Cmd::Play(PlayCmd::On(n)));
                    self.note = format!("note {} on the DN2's active track", note_name(n));
                }
                NoteAct::Off(n) => self.midi.send(Cmd::Play(PlayCmd::Off(n))),
                NoteAct::Octave(_) => self.octave_at = Some(Instant::now()),
            }
        }
    }

    /// The computer keyboard's octave in the title bar ("KEYS C4"), lit for 1.5 s after comma / period changed it (the
    /// User, 2026-12-20: "it should display the octave when i change it"). In the plugin too.
    fn octave_badge(&mut self, ui: &mut egui::Ui) {
        const LIT: Duration = Duration::from_millis(1500);
        let lit = self.octave_at.is_some_and(|t| t.elapsed() < LIT);
        if lit {
            ui.ctx().request_repaint_after(Duration::from_millis(100));
        }
        let o = self.keynotes.octave();
        let text = RichText::new(format!("KEYS C{o}")).size(12.0).strong().color(if lit { theme::BG } else { theme::DIM });
        let fill = if lit { theme::ACCENT } else { egui::Color32::TRANSPARENT };
        ui.add(egui::Label::new(egui::WidgetText::from(text).background_color(fill)).sense(egui::Sense::hover()))
            .on_hover_text(format!("The computer keyboard plays the DN2's active track: Z-M and S-J from C{o} (space = C{o}, not in the plugin); comma / period = octave down / up"));
    }

    /// Every held keyboard note ends (focus lost): one PLAY "all off" ends whatever PLAY started.
    fn release_notes(&mut self) {
        if !self.keynotes.release_all().is_empty() {
            self.midi.send(Cmd::Play(crate::play_live::PlayCmd::AllOff));
        }
    }

    /// The DN2's active track and the app's track follow each other: a change on the DN2 shows that track here; a
    /// track picked here (a strip, a key) is selected on the DN2 by 49 TRACK, once per choice.
    fn follow_dn2(&mut self) {
        let Link::Up(c) = &self.link else { return };
        let now = c.model.active_track;
        if now.is_some() && now != self.seen {
            self.selected = Sel::Track(now.unwrap_or(0));
            self.asked = now;
        }
        self.seen = now;
        if let Sel::Track(t) = self.selected {
            // the DN2 reports its track only when it changes: before that (`None`) the app's pick is sent too
            if now != Some(t) && self.asked != Some(t) {
                self.asked = Some(t);
                eprintln!("track: app picked T{}, the DN2 is on {}: TRACK sent", t + 1, now.map_or("an unknown track".to_string(), |n| format!("T{}", n + 1)));
                self.midi.send(Cmd::Play(crate::play_live::PlayCmd::Select(t)));
            }
        }
    }

    /// Write the settings file now.
    pub fn save_now(&mut self) {
        if !self.host.is_window() {
            return; // the file is the app's
        }
        self.sync_settings();
        self.dirty_since = None;
        self.last_saved = self.settings.clone();
        if let Some(p) = crate::settings::default_path() {
            if let Err(e) = self.settings.save(&p) {
                self.note = format!("settings not saved: {e}");
            }
        }
    }

    /// Each frame: a change of any saved option is written about a second later (and on quit).
    fn persist(&mut self) {
        // (see also `key_select`: the selected view is part of the saved options)
        let kept = Kept { ms: self.ms, master: self.master, view: self.selected };
        match &self.host {
            Host::Plugin(p) => return p.keep(kept),
            Host::Embedded(e) => return e.keep(kept),
            Host::Window => {}
        }
        self.sync_settings();
        if self.settings == self.last_saved {
            self.dirty_since = None;
            return;
        }
        let since = *self.dirty_since.get_or_insert_with(Instant::now);
        if since.elapsed() >= SAVE_DEBOUNCE {
            self.save_now();
        }
    }

    fn status_line(&self, ui: &mut egui::Ui) {
        let summary = match &self.link {
            Link::Up(c) => Some(c.model.wishes.summary()),
            _ => None,
        };
        let kit = self.midi.wedit.kit();
        let input = crate::status_bar::StatusInput {
            link: summary.as_deref(),
            firmware: self.wedit_ui.firmware(),
            note: &self.note,
            auto_usb: self.auto_usb,
            keeper: &self.keeper_msg,
            live: &self.live.msg,
            kit: &kit.msg,
            kit_ok: kit.msg_ok,
        };
        ui.horizontal_centered(|ui| {
            for (text, tone) in crate::status_bar::segments(&input) {
                let color = match tone {
                    crate::status_bar::Tone::Dim => theme::DIM,
                    crate::status_bar::Tone::Warn => theme::WARN,
                    crate::status_bar::Tone::Ok => theme::ACCENT,
                };
                ui.label(RichText::new(text).size(12.0).color(color));
            }
        });
    }

    fn body(&mut self, ui: &mut egui::Ui) {
        match &mut self.link {
            Link::Connecting(_) => {
                ui.add_space(40.0);
                ui.vertical_centered(|ui| ui.label(RichText::new("Connecting to the DN2…").color(theme::DIM)));
            }
            Link::Down(e, _) => {
                ui.add_space(40.0);
                ui.vertical_centered(|ui| ui.label(RichText::new(format!("Not connected: {e}. Trying again every 2 s…")).color(theme::WARN)));
            }
            Link::Up(c) => {
                let now = Instant::now();
                let view = self.midi.wedit.view();
                self.wedit_ui.begin(view, now);
                c.model.stock_fw = self.wedit_ui.stock();
                let target = match self.selected {
                    Sel::Track(t) if c.model.machine_type(t).is_some_and(|mt| mt != 4) => Some(t),
                    Sel::Fx(_) => Some(crate::wedit_ui::KIT),
                    _ => None,
                };
                let quiet = !self.busy(now);
                if let Some(t) = self.wedit_ui.read_wanted(target, quiet, now) {
                    self.midi.wedit.read(&self.midi, t);
                }
                if let Some(t) = target.filter(|t| quiet && *t < 16 && view_supported(&self.wedit_ui)) {
                    let due = self.mx_listed.is_none_or(|(lt, at)| lt != t || now.saturating_duration_since(at) >= MX_LIST_EVERY);
                    if due {
                        self.midi.wedit.mx_list(&self.midi, t);
                        self.mx_listed = Some((t, now));
                    }
                }
                self.undo_tick(now);
                let Link::Up(c) = &mut self.link else { return };
                let out = view::body(ui, &c.model, self.selected, &mut self.page, &mut self.wedit_ui);
                let rec = crate::record::Rec::new(ui.ctx(), &self.past, now);
                rec.wishes(&c.model, self.wedit_ui.take_edits());
                crate::wedit_ui::apply(&mut self.wedit_ui, &self.midi.wedit, &self.midi);
                let dragging = ui.ctx().input(|i| i.pointer.any_down());
                for (t, id, v) in out.edits {
                    let v = if dragging { v } else { crate::sent::nearest(v) };
                    rec.param(&c.model, t, id, v);
                    c.model.set_local(t, id, v);
                    self.pending.insert(crate::model::Model::key(t, id), v);
                }
                if let Some((t, ty)) = out.machine {
                    self.pick_machine(t, ty);
                }
                if let Some((t, f)) = out.filter {
                    self.pick_filter(t, f);
                }
                for e in &out.routes {
                    self.midi.wedit.mx_edit(&self.midi, e.track(), e.wire());
                }
                self.routes_sent(out.routes);
                if let Some(mask) = out.comp_route {
                    self.send_comp_route(mask, now);
                }
            }
        }
    }
}

/// The shown track's routes are listed again this often (the DN2's own edits show up).
const MX_LIST_EVERY: std::time::Duration = std::time::Duration::from_secs(2);

fn view_supported(w: &crate::wedit_ui::WeditUi) -> bool {
    w.supported()
}

impl App {
    /// What the strips show of the DN2: live control's view, a dragged CUE VOL / MIX for a moment.
    fn dn2_side(&self) -> Dn2Side {
        let cue = self.live.cue;
        let dragged = self.cue_shown.filter(|(_, at)| at.elapsed() < CUE_LEVEL_SHOW).map(|(v, _)| v);
        Dn2Side {
            seq_mute: self.live.seq_mute,
            cue_track: cue.and_then(|c| c.track()),
            cue_vol: dragged.map(|v| v.0).or(cue.map(|c| c.vol)),
            cue_mix: dragged.map(|v| v.1).or(cue.map(|c| c.mix)),
        }
    }

    /// The strips' clicks and drags: the app's mix at once, the DN2's through the MIDI worker.
    fn strip_actions(&mut self, out: &strips::StripOut) {
        if let Some((t, mute, solo)) = out.toggle {
            self.ms.mute[t as usize] = mute;
            self.ms.solo[t as usize] = solo;
            self.mix.set_tracks(track_gains(&self.ms.mute, &self.ms.solo));
        }
        if let Some(p) = out.master {
            self.master = p;
            self.mix.set_master(master_gain(p));
        }
        if let Some((track, muted)) = out.seq {
            self.midi.send(Cmd::Live(LiveCmd::SeqMute { track, muted }));
        }
        if let Some(t) = out.cue {
            self.midi.send(Cmd::Live(LiveCmd::Cue(t)));
        }
        if let Some(v) = out.cue_levels {
            self.cue_pending = Some(v);
            self.cue_shown = Some((v, Instant::now()));
        }
    }

    /// One CUE SET with VOL / MIX at most every `CUE_LEVEL_INTERVAL` while they move; the last value always goes.
    fn flush_cue_levels(&mut self) {
        if self.cue_sent_at.elapsed() < CUE_LEVEL_INTERVAL {
            return;
        }
        if let Some((vol, mix)) = self.cue_pending.take() {
            self.midi.send(Cmd::Live(LiveCmd::CueLevels { vol, mix }));
            self.cue_sent_at = Instant::now();
        }
    }

    /// Take the audio thread's peaks into the meters; with no monitor the meters are dark.
    fn poll_meters(&mut self) {
        match (&self.monitor, &self.host) {
            (Some(m), _) => self.bank.poll(&m.meters, Instant::now()),
            (None, Host::Plugin(p)) => self.bank.poll(&p.meters(), Instant::now()),
            (None, Host::Embedded(e)) => match e.meters() {
                Some(m) => self.bank.poll(&m, Instant::now()),
                None => self.bank = MeterBank::default(),
            },
            (None, Host::Window) => self.bank = MeterBank::default(),
        }
    }

    /// Meters to show: the monitor's, the plugin's, or the embedding app's when it has the DN2's audio.
    fn has_meters(&self) -> bool {
        self.monitor.is_some()
            || match &self.host {
                Host::Window => false,
                Host::Plugin(_) => true,
                Host::Embedded(e) => e.meters().is_some(),
            }
    }
}

/// The app's saved options (the plugin starts from them and never writes them).
pub fn load_settings() -> Settings {
    let Some(p) = crate::settings::default_path() else { return Settings::default() };
    Settings::load(&p).unwrap_or_else(|e| {
        eprintln!("settings: {e}; using the defaults");
        Settings::default()
    })
}

/// The output devices' names (CoreAudio), for the Settings window.
fn output_devices() -> Vec<String> {
    match obaudio::hal::list_devices() {
        Ok(d) => d.into_iter().filter(|d| d.out_channels > 0).map(|d| d.name).collect(),
        Err(e) => {
            eprintln!("output devices: {e}");
            Vec::new()
        }
    }
}

impl App {
    /// One frame of the whole editor.
    pub fn ui(&mut self, ui: &mut egui::Ui) {
        if self.host.is_embedded() {
            // our look in this Ui only; the keys only while the pointer is over the editor (not over a window above it)
            theme::scope(ui);
            self.keys_here = ui.rect_contains_pointer(ui.max_rect());
        }
        self.poll();
        self.flush();
        self.undo_keys(ui.ctx());
        egui::Panel::top("bar").exact_size(44.0).frame(egui::Frame::new().fill(theme::PANEL).inner_margin(egui::Margin::symmetric(14, 6))).show(ui, |ui| self.top_bar(ui));
        egui::Panel::bottom("status").exact_size(24.0).frame(egui::Frame::new().fill(theme::PANEL).inner_margin(egui::Margin::symmetric(14, 2))).show(ui, |ui| self.status_line(ui));
        self.host_question(ui);
        self.key_notes(ui.ctx());
        self.key_select(ui.ctx());
        self.follow_dn2();
        if let Some(t) = crate::machine_ui::take_preset_request(ui.ctx()) {
            self.presets.open(t, &self.midi);
        }
        self.presets.feed_store(&self.midi.wedit, &self.midi);
        self.presets.show(ui.ctx(), &self.midi);
        if let Some((t, bank)) = self.presets.take_save_request() {
            let midi = matches!(&self.link, Link::Up(c) if c.model.machine_type(t) == Some(4));
            self.kits.open_preset_save(t, bank, midi);
        }
        self.kits.show(ui.ctx(), &self.midi.wedit, &self.midi);
        self.poll_meters();
        let dn2 = self.dn2_side();
        let meters = self.has_meters();
        let strip_out = egui::Panel::top("tracks").exact_size(strips::rows_h(self.settings.compact) + 16.0).frame(egui::Frame::new().fill(theme::BG).inner_margin(egui::Margin::symmetric(14, 8))).show(ui, |ui| {
            let Link::Up(c) = &mut self.link else { return None };
            let st = StripState { bank: meters.then_some(&self.bank), ms: &self.ms, dn2, master: self.master, compact: self.settings.compact };
            let out = strips::strip_row(ui, &c.model, self.selected, &st);
            if let Some(t) = out.select {
                self.selected = t;
            }
            let rec = crate::record::Rec::new(ui.ctx(), &self.past, Instant::now());
            for (t, id, v) in &out.edits {
                rec.param(&c.model, *t, *id, *v);
                c.model.set_local(*t, *id, *v);
                self.pending.insert(crate::model::Model::key(*t, *id), *v);
            }
            // the stem mix follows the DN2's pattern volume (obaudio::mix, measured gain law)
            self.mix.set_stem(obaudio::mix::stem_gain(crate::widgets::Cx::new(&c.model, 0).val(0xa9)));
            Some(out)
        });
        if let Some(out) = strip_out.inner {
            self.strip_actions(&out);
        }
        self.flush_cue_levels();
        egui::CentralPanel::default().frame(egui::Frame::new().fill(theme::BG).inner_margin(egui::Margin::symmetric(14, 10))).show(ui, |ui| self.body(ui));
        self.settings_window(&ui.ctx().clone());
        self.snapshots_window(&ui.ctx().clone());
        self.host_window(&ui.ctx().clone());
        if ui.ctx().input(|i| i.viewport().close_requested()) {
            self.save_now();
        } else {
            self.persist();
        }
        let wait = if self.pending.is_empty() { Duration::from_millis(33) } else { SEND_INTERVAL };
        ui.ctx().request_repaint_after(wait);
    }
}
