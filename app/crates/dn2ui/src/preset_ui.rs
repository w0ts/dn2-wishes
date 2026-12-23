// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! "Load a preset into T<n>": the DN2's +Drive preset banks A..H in as many columns as the window holds (column-major, as the machine
//! picker), a filter, empty slots hidden or dimmed; a click previews the preset on the track (72 PRESET LOAD), then
//! Keep / Discard. Banks are listed when the window opens (once per session; Refresh lists the shown one again).
//! All DN2 I/O is the MIDI worker's (`preset_io`); this file only sends jobs and draws their answers.

use crate::preset_io::{PresetEvt, PresetJob, PresetSink};
use crate::preset_live::{preview_line, PresetCmd, PreviewView};
use crate::theme;
use egui::{self, RichText};
use std::sync::mpsc::{channel, Receiver, Sender};
use std::time::Duration;
use wishmidi::storage::{bank_letter, BANKS};
use wishmidi::{PresetBank, PresetEntry};

/// The window's first width holds this many columns; a wider window shows more (the User, 2026-12-20).
pub const LIST_COLS: usize = 4;
// smaller text, tighter lines (the User, 2026-12-20: "reduce the font size a bit and the interline space")
const CELL_W: f32 = 176.0;
const CELL_H: f32 = 18.0;
const TEXT_PT: f32 = 12.5;
const ICON_PX: f32 = 1.5;
const ICON_W: f32 = 14.0;

/// One bank as this session knows it.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum BankSlot {
    Unread,
    Loading,
    Ready(PresetBank),
    Failed(String),
}

pub struct PresetBrowser {
    /// The window is open for this track (0-based).
    track: Option<u8>,
    bank: u8,
    filter: String,
    show_empty: bool,
    banks: Vec<BankSlot>,
    preview: PreviewView,
    /// An op was sent and its answer has not come yet.
    waiting: bool,
    tx: Sender<PresetEvt>,
    rx: Receiver<PresetEvt>,
    /// Each preset's machine type, read off its file in the background (the User, 2026-12-20: "preset should
    /// display ... with the engine icon"); `None` = read, no sound record.
    types: std::collections::HashMap<(u8, u16), Option<u8>>,
    /// Type reads asked and not answered yet (one batch at a time, so other DN2 jobs wait at most one batch).
    typing: usize,
    /// A type read failed: no more this session (Refresh tries again).
    types_failed: bool,
    /// "Save as preset…" was pressed for this track (0-based); the app takes it ([`PresetBrowser::take_save_request`]).
    save_wanted: Option<u8>,
    /// Only presets of this machine, or of any third-party lamp (`u16::MAX` = OTHER) (the User, 2026-12-20: "search
    /// (free text and engine type)"; third-party lamps as one OTHER entry, the User via wishes, 2026-12-20).
    engine: Option<u16>,
    /// The preset the arrow keys move from: the last one previewed (bank, slot).
    cursor: Option<(u8, u16)>,
    /// Wishes 2.0's preset store pages asked (bank, first slot) in this store epoch, and that epoch.
    store_asked: std::collections::HashSet<(u8, u16)>,
    store_epoch: u32,
    /// This power-on's wide machines (LAMPS STATUS op 4): a preset's machine 64..95 is grouped by its owner.
    wide: Vec<wishmidi::lamps::Wide>,
    /// When the preset store's STATE was last asked (its serial says whether the list changed).
    state_at: Option<std::time::Instant>,
}

/// How often the open window asks the preset store's STATE.
const STORE_STATE_EVERY: Duration = Duration::from_secs(2);


impl Default for PresetBrowser {
    fn default() -> Self {
        Self::new()
    }
}

/// Rows per column for `n` cells in `cols` columns: the first column is filled top to bottom, then the next.
pub fn column_rows(n: usize, cols: usize) -> usize {
    n.div_ceil(cols.max(1)).max(1)
}

/// A preset's line: its text from the left (the User, 2026-12-20: "should still be left aligned like before"), a
/// hover fill, clickable when `enabled`.
fn list_cell(ui: &mut egui::Ui, text: RichText, enabled: bool) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(egui::vec2(CELL_W - ICON_W - 2.0, CELL_H), if enabled { egui::Sense::click() } else { egui::Sense::hover() });
    let label = text.text().to_string();
    resp.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Button, enabled, &label));
    if enabled && resp.hovered() {
        ui.painter().rect_filled(rect, 3.0, ui.visuals().widgets.hovered.weak_bg_fill);
    }
    let galley = egui::WidgetText::from(text).into_galley(ui, Some(egui::TextWrapMode::Truncate), rect.width() - 6.0, egui::TextStyle::Button);
    let color = if enabled { ui.visuals().text_color() } else { ui.visuals().weak_text_color() };
    ui.painter().galley(egui::pos2(rect.left() + 4.0, rect.center().y - galley.size().y / 2.0), galley, color);
    if enabled { resp.on_hover_cursor(egui::CursorIcon::PointingHand) } else { resp }
}

/// How many columns of cells fit `width`.
pub fn columns_for(width: f32) -> usize {
    ((width + 8.0) / (CELL_W + 8.0)).floor().max(1.0) as usize
}

/// The entries shown: occupied ones (and empty ones when asked) whose name or "A005"-style number holds the filter.
pub fn visible<'a>(bank: &'a PresetBank, filter: &str, show_empty: bool) -> Vec<&'a PresetEntry> {
    let f = filter.trim().to_lowercase();
    bank.entries
        .iter()
        .filter(|e| e.occupied || show_empty)
        .filter(|e| f.is_empty() || e.name.to_lowercase().contains(&f) || slot_code(bank.bank, e.slot).to_lowercase().contains(&f))
        .collect()
}

/// "A005".
pub fn slot_code(bank: u8, slot: u16) -> String {
    format!("{}{slot:03}", bank_letter(bank))
}

/// A bank tab's label: the letter and how many slots hold a preset (nothing until listed).
pub fn tab_label(b: u8, slot: &BankSlot) -> String {
    match slot {
        BankSlot::Ready(pb) => format!("{} {}", bank_letter(b), pb.used()),
        BankSlot::Loading => format!("{} …", bank_letter(b)),
        BankSlot::Failed(_) => format!("{} !", bank_letter(b)),
        BankSlot::Unread => bank_letter(b).to_string(),
    }
}

impl PresetBrowser {
    pub fn new() -> Self {
        let (tx, rx) = channel();
        PresetBrowser { track: None, bank: 0, filter: String::new(), show_empty: false, banks: vec![BankSlot::Unread; BANKS as usize], preview: PreviewView::default(), waiting: false, tx, rx, types: Default::default(), typing: 0, types_failed: false, save_wanted: None, engine: None, cursor: None, store_asked: Default::default(), store_epoch: 0, wide: Vec::new(), state_at: None }
    }

    pub fn is_open(&self) -> bool {
        self.track.is_some()
    }

    /// "Save as preset…" was pressed: the track and the bank shown. Taken once.
    pub fn take_save_request(&mut self) -> Option<(u8, u8)> {
        self.save_wanted.take().map(|t| (t, self.bank))
    }

    /// Open for track `track` (0-based): the banks not listed yet are listed (the shown one first), and STATE is read
    /// so a preview already pending on the DN2 shows.
    pub fn open(&mut self, track: u8, sink: &impl PresetSink) {
        self.track = Some(track.min(15));
        for k in 0..BANKS {
            let b = (self.bank + k) % BANKS;
            if matches!(self.banks[b as usize], BankSlot::Unread | BankSlot::Failed(_)) {
                self.list(b, sink);
            }
        }
        self.send(PresetCmd::State, sink);
    }

    fn list(&mut self, b: u8, sink: &impl PresetSink) {
        self.banks[b as usize] = BankSlot::Loading;
        sink.send_preset(PresetJob { cmd: PresetCmd::List { bank: b }, reply: self.tx.clone() });
    }


    fn send(&mut self, cmd: PresetCmd, sink: &impl PresetSink) {
        self.waiting = true;
        sink.send_preset(PresetJob { cmd, reply: self.tx.clone() });
    }

    fn take_events(&mut self) {
        while let Ok(e) = self.rx.try_recv() {
            match e {
                PresetEvt::Bank(b, r) if b < BANKS => {
                    self.banks[b as usize] = match r {
                        Ok(pb) => BankSlot::Ready(pb),
                        Err(m) => BankSlot::Failed(m),
                    }
                }
                PresetEvt::Bank(..) => {}
                PresetEvt::Type(b, s, r) => match r {
                    Ok(t) => {
                        self.types.insert((b, s), t);
                        self.typing = self.typing.saturating_sub(1);
                    }
                    Err(e) => {
                        // the rest of the batch is not read: nothing more is asked this session
                        eprintln!("preset {}: type not read: {e}", slot_code(b, s));
                        self.types_failed = true;
                        self.typing = 0;
                    }
                },
                PresetEvt::Preview(v) => {
                    self.preview = v;
                    self.waiting = false;
                }
            }
        }
    }

    /// The machines from Wishes 2.0's preset store list (93): the DN2 copies them from its own in-RAM directory, no
    /// file is opened (wishes, 2026-12-20), so the icons and the engine filter cost it nothing. The shown bank's pages
    /// are asked once per store epoch, only when the DN2 answers 92 / 93 (STATE first); an older DN2 shows names only.
    pub fn feed_store(&mut self, client: &crate::wedit_io::WeditClient, sink: &impl crate::wedit_io::WeditSink) {
        use crate::wedit_io::kit::KitJob;
        use wishmidi::kitstore::PRESET_SLOTS;
        if self.track.is_none() {
            return;
        }
        let kit = client.kit();
        if kit.epoch != self.store_epoch {
            (self.store_epoch, self.store_asked) = (kit.epoch, Default::default());
        }
        // STATE every 2 s while the window is open (wishes: not faster than ~1/s): wire 2's serial tells when the
        // list changed, and only then is it asked again
        if kit.supported != Some(false) && self.state_at.is_none_or(|t| t.elapsed() >= STORE_STATE_EVERY) {
            self.state_at = Some(std::time::Instant::now());
            client.kit_read(sink, KitJob::State);
        }
        if kit.supported != Some(true) {
            return;
        }
        let b = self.bank;
        let page = kit.preset_page() as u16;
        for first in (1..=PRESET_SLOTS).step_by(page as usize) {
            if self.store_asked.insert((b, first)) {
                let count = (PRESET_SLOTS + 1 - first).min(page) as u8;
                client.kit_read(sink, KitJob::PresetList { bank: b, first, count });
            }
        }
        for ((bank, slot), e) in &kit.presets {
            if e.used() {
                self.types.insert((*bank, *slot), e.machine);
            }
        }
    }

    /// This power-on's wide machines, from the lamps' read.
    pub fn set_wide(&mut self, wide: &[wishmidi::lamps::Wide]) {
        if self.wide != wide {
            self.wide = wide.to_vec();
        }
    }

    /// Every frame (the app's update): takes the worker's answers and draws the window when it is open.
    pub fn show(&mut self, ctx: &egui::Context, sink: &impl PresetSink) {
        self.take_events();
        let Some(t) = self.track else { return };
        // no machine icons: reading each preset off the +Drive for its machine loaded the DN2's CPU to 100 %, paced or
        // not (the User, 2026-12-20: "remove the icon in preset or make it work so that it does not kill the cpu")
        let mut open = true;
        let w = egui::Window::new(format!("Load a preset into T{}", t + 1))
            .id(egui::Id::unique("preset-browser"))
            .open(&mut open)
            .collapsible(false)
            .resizable(true)
            .default_size([LIST_COLS as f32 * (CELL_W + 8.0) + 24.0, 620.0]);
        crate::theme::window(w, ctx, "preset-browser").show(ctx, |ui| {
            crate::theme::inside(ui);
            self.body(ui, t, sink)
        });
        // Esc closes it (and discards a preview); Enter keeps the preview and closes (the User, 2026-12-20)
        if ctx.input(|i| i.key_pressed(egui::Key::Escape)) {
            open = false;
        }
        if self.preview.pending() && ctx.input(|i| i.key_pressed(egui::Key::Enter)) {
            self.send(PresetCmd::Keep, sink);
            self.track = None;
            return;
        }
        if !open {
            // closing it is the DN2's NO: a pending preview is discarded (the User, 2026-12-20: "the preset window
            // should discard when i close it")
            if self.preview.pending() {
                self.send(PresetCmd::Discard, sink);
            }
            self.track = None;
        }
        if self.waiting || self.preview.working || self.banks.contains(&BankSlot::Loading) {
            ctx.request_repaint_after(Duration::from_millis(200));
        }
    }

    pub(crate) fn body(&mut self, ui: &mut egui::Ui, t: u8, sink: &impl PresetSink) {
        self.bank_row(ui, sink);
        ui.horizontal(|ui| {
            ui.add(egui::TextEdit::singleline(&mut self.filter).hint_text("Filter by name or A005").desired_width(220.0));
            self.engine_pick(ui);
            ui.checkbox(&mut self.show_empty, "Show empty slots");
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if ui.button(format!("Save T{} as preset…", t + 1)).on_hover_text("Write this track's sound to a +Drive preset slot (asks first)").clicked() {
                    self.save_wanted = Some(t);
                }
            });
        });
        ui.add_space(4.0);
        self.list_area(ui, t, sink);
        ui.separator();
        self.preview_bar(ui, t, sink);
    }

    /// The engine filter: the machines the shown bank's presets use (known only from Wishes 2.0's preset list).
    fn engine_pick(&mut self, ui: &mut egui::Ui) {
        let mut there: Vec<u16> = self.types.iter().filter(|(k, _)| k.0 == self.bank).filter_map(|(_, m)| m.map(|t| engine_key(t, &self.wide))).collect();
        there.sort_unstable();
        there.dedup();
        let wide = &self.wide;
        let name = |k: u16| {
            if k == OTHER_ENGINES {
                "OTHER (lamps)".to_string()
            } else if let Some(w) = wide.iter().find(|w| w.ty as u16 == k) {
                w.name.clone()
            } else {
                obclient::machines::dn2_name(k as u8).map_or(format!("type {k}"), str::to_string)
            }
        };
        let shown = self.engine.map_or("All engines".to_string(), name);
        ui.add_enabled_ui(!there.is_empty(), |ui| {
            egui::ComboBox::new("preset-engine", "Engine").selected_text(shown).width(150.0).show_ui(ui, |ui| {
                ui.selectable_value(&mut self.engine, None, "All engines");
                for t in &there {
                    ui.selectable_value(&mut self.engine, Some(*t), name(*t));
                }
            });
        })
        .response
        .on_disabled_hover_text("The engines come from Wishes 2.0's preset list; this DN2 does not give them");
    }

    fn bank_row(&mut self, ui: &mut egui::Ui, sink: &impl PresetSink) {
        ui.horizontal(|ui| {
            for b in 0..BANKS {
                let on = b == self.bank;
                let text = RichText::new(tab_label(b, &self.banks[b as usize])).size(TEXT_PT).color(if on { theme::TEXT } else { theme::DIM });
                if ui.add(egui::Button::selectable(on, text)).on_hover_text(format!("Bank {}", bank_letter(b))).clicked() {
                    self.bank = b;
                }
            }
            let loading = self.banks[self.bank as usize] == BankSlot::Loading;
            let refresh = ui.add_enabled(!loading, egui::Button::new("Refresh")).on_hover_text(format!("List bank {} again from the DN2", bank_letter(self.bank)));
            if refresh.clicked() {
                let b = self.bank;
                self.types.retain(|k, _| k.0 != b);
                self.types_failed = false;
                self.list(b, sink);
            }
        });
    }

    fn list_area(&mut self, ui: &mut egui::Ui, t: u8, sink: &impl PresetSink) {
        let slot = self.banks[self.bank as usize].clone();
        let pb = match slot {
            BankSlot::Ready(pb) => pb,
            BankSlot::Failed(m) => {
                ui.add(egui::Label::new(RichText::new(m).color(theme::WARN)).wrap());
                return;
            }
            BankSlot::Loading | BankSlot::Unread => {
                ui.label(RichText::new(format!("Listing bank {} …", bank_letter(self.bank))).color(theme::DIM));
                return;
            }
        };
        let mut shown = visible(&pb, &self.filter, self.show_empty);
        if let Some(m) = self.engine {
            shown.retain(|e| self.types.get(&(pb.bank, e.slot)).copied().flatten().map(|t| engine_key(t, &self.wide)) == Some(m));
        }
        if shown.is_empty() {
            let why = if pb.used() == 0 { "This bank holds no preset." } else { "No preset matches the filter." };
            ui.label(RichText::new(why).color(theme::DIM));
            return;
        }
        // another track's preview must be answered first (the DN2 refuses a LOAD elsewhere with status 6)
        let other = self.preview.pending_track().filter(|p| *p != t);
        let cols = columns_for(ui.available_width() - 16.0);
        let rows = column_rows(shown.len(), cols);
        let mut picked: Option<PresetEntry> = None;
        // the arrow keys move from the last previewed preset: up / down one, left / right a column (the User,
        // 2026-12-20: "arrow keys should work in preset list"); left / right only while no text field has the keys
        if other.is_none() {
            let typing = ui.ctx().memory(|m| m.focused().is_some());
            let step = ui.ctx().input(|i| {
                if i.key_pressed(egui::Key::ArrowDown) {
                    1
                } else if i.key_pressed(egui::Key::ArrowUp) {
                    -1
                } else if i.key_pressed(egui::Key::ArrowRight) && !typing {
                    rows as i32
                } else if i.key_pressed(egui::Key::ArrowLeft) && !typing {
                    -(rows as i32)
                } else {
                    0
                }
            });
            if step != 0 {
                let at = self.cursor.filter(|c| c.0 == pb.bank).and_then(|c| shown.iter().position(|e| e.slot == c.1));
                let mut i = at.map_or(if step > 0 { -1 } else { shown.len() as i32 }, |i| i as i32) + step;
                while (0..shown.len() as i32).contains(&i) && !shown[i as usize].occupied {
                    i += step.signum();
                }
                if let Some(e) = usize::try_from(i).ok().and_then(|i| shown.get(i)) {
                    picked = Some((*e).clone());
                }
            }
        }
        egui::ScrollArea::vertical().auto_shrink([false, true]).max_height(ui.available_height() - 64.0).show(ui, |ui| {
            ui.spacing_mut().item_spacing.y = 0.0;
            ui.spacing_mut().button_padding.y = 1.0;
            ui.horizontal_top(|ui| {
                for col in 0..cols {
                    ui.vertical(|ui| {
                        ui.set_width(CELL_W);
                        for e in shown.iter().skip(col * rows).take(rows) {
                            let label = if e.occupied { format!("{:03}  {}", e.slot, e.name) } else { format!("{:03}  ·", e.slot) };
                            let here = self.cursor == Some((pb.bank, e.slot));
                            let text = RichText::new(label).size(TEXT_PT).color(if here { theme::ACCENT } else if e.occupied { theme::TEXT } else { theme::DIM });
                            let enabled = e.occupied && other.is_none();
                            // the machine's icon on the left, once its file is read
                            let icon = self.types.get(&(pb.bank, e.slot)).copied().flatten().and_then(crate::pixicons::machine);
                            let r = ui
                                .horizontal(|ui| {
                                    ui.spacing_mut().item_spacing.x = 2.0;
                                    let (at, _) = ui.allocate_exact_size(egui::vec2(ICON_W, CELL_H), egui::Sense::hover());
                                    if let Some(i) = &icon {
                                        let ty = self.types.get(&(pb.bank, e.slot)).copied().flatten().unwrap_or(0);
                                        crate::pixicons::paint(ui.painter(), at.center(), ICON_PX, i, family_colour(ty, &self.wide));
                                    }
                                    list_cell(ui, text, enabled)
                                })
                                .inner;
                            let r = if let Some(o) = other { r.on_disabled_hover_text(format!("T{} holds a preview: Keep or Discard it first", o + 1)) } else { r };
                            if r.on_hover_text(format!("Preview {} on T{}", slot_code(pb.bank, e.slot), t + 1)).clicked() {
                                picked = Some((*e).clone());
                            }
                        }
                    });
                }
            });
        });
        if let Some(e) = picked {
            self.cursor = Some((pb.bank, e.slot));
            self.send(PresetCmd::Load { bank: pb.bank, slot: e.slot, track: t, name: e.name }, sink);
        }
    }

    fn preview_bar(&mut self, ui: &mut egui::Ui, t: u8, sink: &impl PresetSink) {
        let line = if self.waiting && !self.preview.pending() { "Waiting for the DN2 …".to_string() } else { preview_line(&self.preview, t) };
        let mine = self.preview.pending_track() == Some(t);
        ui.horizontal(|ui| {
            ui.label(RichText::new(line).size(TEXT_PT).color(if mine { theme::ACCENT } else { theme::TEXT }));
            if self.preview.pending() {
                ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                    if ui.button("Discard").on_hover_text("Put the track's own sound back (the DN2's NO)").clicked() {
                        self.send(PresetCmd::Discard, sink);
                    }
                    if ui.button(RichText::new("Keep").color(theme::ACCENT)).on_hover_text("Keep the previewed sound on the track (the DN2's YES); nothing is saved").clicked() {
                        self.send(PresetCmd::Keep, sink);
                    }
                });
            }
        });
        if self.preview.name_differs {
            let named = self.preview.wanted.as_ref().map(|w| w.name.clone()).unwrap_or_default();
            ui.label(RichText::new(format!("The DN2 previews another name than the list's \"{named}\": the slot changed since it was listed (Refresh, or Discard)")).color(theme::WARN));
        }
        if !self.preview.msg.is_empty() {
            ui.add(egui::Label::new(RichText::new(&self.preview.msg).color(theme::WARN)).wrap());
        }
    }
}

/// The engine filter's entry for a machine type: its own, or [`OTHER_ENGINES`] for a third-party lamp machine: a wide
/// machine whose owner is not Wishes' (LAMPS STATUS op 4), or a type none of the app's machine tables names.
pub(crate) fn engine_key(t: u8, wide: &[wishmidi::lamps::Wide]) -> u16 {
    use obclient::machines::{CATEGORIES, RIFT, TRX_SD};
    if let Some(w) = wide.iter().find(|w| w.ty == t) {
        return if w.is_wishes() { t as u16 } else { OTHER_ENGINES };
    }
    let known = t == TRX_SD || RIFT.iter().any(|(r, _)| *r == t) || CATEGORIES.iter().any(|(_, ts)| ts.contains(&t));
    if known { t as u16 } else { OTHER_ENGINES }
}

/// A preset icon's colour: its machine's family, as the machine picker groups it (the User, 2026-12-20: "can we also
/// assign a color", answered "colour by engine, automatic").
pub(crate) fn family_colour(t: u8, wide: &[wishmidi::lamps::Wide]) -> egui::Color32 {
    use obclient::machines::{CATEGORIES, MD_MNM, RIFT, TRX_SD};
    let group = match wide.iter().find(|w| w.ty == t) {
        Some(w) => w.group(),
        None if RIFT.iter().any(|(r, _)| *r == t) => Some("RIFT"),
        None if t == TRX_SD => Some(MD_MNM),
        None => CATEGORIES.iter().find(|(_, ts)| ts.contains(&t)).map(|(n, _)| *n),
    };
    match group {
        Some("DN2") => theme::MODC,
        Some("WISHES") => theme::ACCENT,
        Some("DN2MK2") => theme::AMPC,
        Some("DT2") => egui::Color32::from_rgb(0xc8, 0xa0, 0xf0),
        Some(MD_MNM) => egui::Color32::from_rgb(0xe8, 0xd0, 0x70),
        Some("RIFT") => theme::FILT,
        _ => theme::DIM,
    }
}

/// The engine filter's one entry for every third-party lamp machine.
pub(crate) const OTHER_ENGINES: u16 = u16::MAX;

#[cfg(test)]
mod tests {
    use super::*;
    use egui_kittest::kittest::Queryable;
    use egui_kittest::Harness;
    use std::cell::RefCell;
    use wishmidi::live::{PresetHow, PresetState};

    #[test]
    fn icons_take_their_familys_colour() {
        assert_eq!(family_colour(0, &[]), theme::MODC, "FM TONE: DN2");
        assert_eq!(family_colour(51, &[]), theme::ACCENT, "ANALOG: Wishes");
        assert_eq!(family_colour(250, &[]), theme::DIM, "unknown: other");
        assert_ne!(family_colour(5, &[]), family_colour(18, &[]), "MD+MNM and DN2MK2 differ");
    }

    #[derive(Default)]
    struct Rec(RefCell<Vec<PresetCmd>>);

    impl PresetSink for Rec {
        fn send_preset(&self, job: PresetJob) {
            self.0.borrow_mut().push(job.cmd);
        }
    }

    fn bank(b: u8, used: &[(u16, &str)]) -> PresetBank {
        let entries = (1..=256u16)
            .map(|s| match used.iter().find(|(u, _)| *u == s) {
                Some((_, n)) => PresetEntry { slot: s, name: n.to_string(), occupied: true },
                None => PresetEntry { slot: s, name: String::new(), occupied: false },
            })
            .collect();
        PresetBank { bank: b, entries }
    }

    #[test]
    fn filter_and_empty_slots() {
        let pb = bank(1, &[(1, "BASS ONE"), (5, "Pad Air"), (200, "BASS TWO")]);
        assert_eq!(visible(&pb, "", false).len(), 3);
        assert_eq!(visible(&pb, "", true).len(), 256);
        assert_eq!(visible(&pb, "bass", false).iter().map(|e| e.slot).collect::<Vec<_>>(), [1, 200]);
        assert_eq!(visible(&pb, "b005", false).iter().map(|e| e.slot).collect::<Vec<_>>(), [5]);
        assert_eq!(visible(&pb, "b00", true).len(), 9, "B001..B009");
        assert_eq!(column_rows(3, 2), 2, "column-major: 2 left, 1 right");
        assert_eq!(column_rows(256, 4), 64);
        assert_eq!((columns_for(190.0), columns_for(1000.0), columns_for(10.0)), (1, 5, 1), "as many 190 px columns as fit");
        assert_eq!(tab_label(0, &BankSlot::Ready(pb.clone())), "A 3");
        assert_eq!(tab_label(7, &BankSlot::Unread), "H");
    }

    #[test]
    fn opening_lists_every_bank_not_read_yet_and_reads_the_state() {
        let rec = Rec::default();
        let mut b = PresetBrowser::new();
        b.bank = 2;
        b.banks[4] = BankSlot::Ready(bank(4, &[]));
        b.open(3, &rec);
        let cmds = rec.0.borrow().clone();
        let lists: Vec<u8> = cmds.iter().filter_map(|c| if let PresetCmd::List { bank } = c { Some(*bank) } else { None }).collect();
        assert_eq!(lists, [2, 3, 5, 6, 7, 0, 1], "the shown bank first, bank E kept from before");
        assert_eq!(cmds.last(), Some(&PresetCmd::State));
        assert!(b.is_open());
    }

    #[test]
    fn a_click_previews_and_keep_discard_follow() {
        let rec = Rec::default();
        let mut b = PresetBrowser::new();
        b.track = Some(2);
        b.banks[0] = BankSlot::Ready(bank(0, &[(5, "BASS ONE"), (9, "LEAD")]));
        {
            let mut h = Harness::builder().with_size(egui::vec2(760.0, 600.0)).build_ui(|ui| b.body(ui, 2, &rec));
            h.run();
            assert!(h.query_by_label("009  LEAD").is_some());
            h.get_by_label("005  BASS ONE").click();
            h.run();
        }
        assert_eq!(rec.0.borrow().last(), Some(&PresetCmd::Load { bank: 0, slot: 5, track: 2, name: "BASS ONE".into() }));
        // the DN2 answers: pending on T3
        b.preview.state = Some(PresetState { state: 1, track: 2, seconds: 1, how: PresetHow::None, machine: 0, name: "BASS ONE".into() });
        b.waiting = false;
        {
            let mut h = Harness::builder().with_size(egui::vec2(760.0, 600.0)).build_ui(|ui| b.body(ui, 2, &rec));
            h.run();
            assert!(h.query_by_label("Previewing BASS ONE on T3").is_some());
            h.get_by_label("Keep").click();
            h.run();
        }
        assert_eq!(rec.0.borrow().last(), Some(&PresetCmd::Keep), "{:?}", rec.0.borrow());
    }

    #[test]
    fn third_party_lamp_machines_share_one_other_entry() {
        let wide = [
            wishmidi::lamps::Wide { ty: 64, owner: 0x2000, machine: 3, name: "SOPHIE".into() },
            wishmidi::lamps::Wide { ty: 65, owner: 0x3F7F, machine: 400, name: "PD".into() },
        ];
        assert_eq!(engine_key(53, &wide), 53, "SOPHIE is Wishes'");
        assert_eq!(engine_key(36, &wide), 36, "FASCIA is RIFT's");
        assert_eq!(engine_key(0, &wide), 0);
        assert_eq!(engine_key(64, &wide), 64, "a Wishes owner's wide machine keeps its own entry");
        assert_eq!(engine_key(65, &wide), OTHER_ENGINES, "the test owner counts as OTHER");
        assert_eq!(engine_key(30, &wide), OTHER_ENGINES);
    }

    #[test]
    fn the_arrow_keys_preview_the_next_preset_and_skip_empty_slots() {
        let rec = Rec::default();
        let mut b = PresetBrowser::new();
        b.track = Some(0);
        b.show_empty = true;
        b.banks[0] = BankSlot::Ready(bank(0, &[(5, "BASS ONE"), (9, "LEAD")]));
        b.cursor = Some((0, 5));
        {
            let mut h = Harness::builder().with_size(egui::vec2(760.0, 600.0)).build_ui(|ui| b.body(ui, 0, &rec));
            h.run();
            h.key_press(egui::Key::ArrowDown);
            h.run();
        }
        assert_eq!(rec.0.borrow().last(), Some(&PresetCmd::Load { bank: 0, slot: 9, track: 0, name: "LEAD".into() }));
        assert_eq!(b.cursor, Some((0, 9)));
    }

    #[test]
    fn the_window_takes_the_workers_answers() {
        let rec = Rec::default();
        let mut b = PresetBrowser::new();
        b.open(0, &rec);
        let tx = b.tx.clone();
        tx.send(PresetEvt::Bank(0, Ok(bank(0, &[(1, "KICK"), (2, "SNARE")])))).unwrap();
        tx.send(PresetEvt::Bank(1, Err("bank B: a partial listing (35 of 256 entries) (3 tries)".into()))).unwrap();
        {
            let mut h = Harness::builder().with_size(egui::vec2(520.0, 700.0)).build_ui(|ui| b.show(&ui.ctx().clone(), &rec));
            h.run();
            assert!(h.query_by_label("Load a preset into T1").is_some());
            assert!(h.query_by_label("A 2").is_some() && h.query_by_label("B !").is_some() && h.query_by_label("C …").is_some());
            assert!(h.query_by_label("001  KICK").is_some());
            h.get_by_label("B !").click();
            h.run();
            assert!(h.query_all_by_label_contains("partial listing").next().is_some(), "the error, never a short bank");
        }
        assert_eq!(b.banks[1], BankSlot::Failed("bank B: a partial listing (35 of 256 entries) (3 tries)".into()));
    }

    #[test]
    fn another_tracks_preview_greys_the_list() {
        let rec = Rec::default();
        let mut b = PresetBrowser::new();
        b.banks[0] = BankSlot::Ready(bank(0, &[(5, "BASS ONE")]));
        b.preview.state = Some(PresetState { state: 1, track: 7, seconds: 1, how: PresetHow::None, machine: 0, name: "X".into() });
        {
            let mut h = Harness::builder().with_size(egui::vec2(760.0, 600.0)).build_ui(|ui| b.body(ui, 2, &rec));
            h.run();
            assert!(h.query_by_label("T8 holds a preview (X): Keep or Discard it first").is_some());
            h.get_by_label("005  BASS ONE").click();
            h.run();
        }
        assert!(rec.0.borrow().iter().all(|c| !matches!(c, PresetCmd::Load { .. })), "no LOAD while T8 holds a preview");
    }
}
