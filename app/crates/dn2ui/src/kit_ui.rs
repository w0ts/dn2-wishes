// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The KIT window (title bar): the project's 128 pattern kits and the kit library (banks A..H of 128) side by side, with
//! SAVE (the active pattern's kit to the selected slot) and LOAD (the selected kit into the active pattern), over
//! commands 92 / 93 (`wedit_io::kit`). Names come in pages of 7 as rows scroll into view. Every write asks first
//! (`kit_confirm`); a used target asks a second, explicit "Overwrite 'OLD'?". Nothing is sent on its own.

use crate::kit_confirm::{self, library_code, pattern_code, Answer, Flow, Step};
use crate::preset_save_ui::PresetSave;
use crate::theme;
use crate::wedit_io::kit::{KitJob, KitView, KitWrite, NEEDS_20};
use crate::wedit_io::{WeditClient, WeditSink};
use egui::RichText;
use std::collections::{BTreeMap, HashSet};
use std::time::{Duration, Instant};
use wishmidi::kitstore::{self, Entry, KitState};

const ROW_H: f32 = 18.0;
const LIST_H: f32 = 260.0;
const TEXT_PT: f32 = 12.5;
/// STATE is read again this often while a window is open.
const STATE_EVERY: Duration = Duration::from_secs(2);

/// Which list a selection or a request belongs to.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Where {
    Project,
    Library,
}

impl Where {
    fn wire(self) -> u8 {
        match self {
            Where::Project => kitstore::WHERE_PROJECT,
            Where::Library => kitstore::WHERE_LIBRARY,
        }
    }

    fn size(self) -> u16 {
        match self {
            Where::Project => kitstore::PROJECT_KITS,
            Where::Library => kitstore::LIBRARY_KITS,
        }
    }

    fn code(self, i: u16) -> String {
        match self {
            Where::Project => pattern_code(i),
            Where::Library => library_code(i),
        }
    }
}

pub struct KitUi {
    open: bool,
    bank: u8,
    selected: Option<(Where, u16)>,
    /// The name a library SAVE gives (empty: the kit's own).
    name: String,
    /// Pages asked since the lists were last cleared: (where, first index).
    asked: HashSet<(u8, u16)>,
    epoch: u32,
    state_at: Option<Instant>,
    confirm: Option<Flow>,
    /// Writes sent; the DN2's `writes_done` catching up means the last one ended.
    sent: u32,
    pub(crate) preset: PresetSave,
}

impl Default for KitUi {
    fn default() -> Self {
        Self::new()
    }
}

impl KitUi {
    pub fn new() -> Self {
        KitUi { open: false, bank: 0, selected: None, name: String::new(), asked: HashSet::new(), epoch: 0, state_at: None, confirm: None, sent: 0, preset: PresetSave::default() }
    }

    pub fn is_open(&self) -> bool {
        self.open
    }

    pub fn toggle(&mut self) {
        self.open = !self.open;
        self.state_at = None;
    }

    /// The preset browser's "Save as preset": the window for track `t` (0-based), starting in `bank`.
    pub fn open_preset_save(&mut self, t: u8, bank: u8, midi_track: bool) {
        self.preset.open(t, bank, midi_track);
        self.state_at = None;
    }

    /// Any of the windows, or a question, is up (the keys 1-8 stay out of text fields and dialogs).
    pub fn is_busy_ui(&self) -> bool {
        self.open || self.preset.is_open() || self.confirm.is_some()
    }

    fn waiting(&self, kit: &KitView) -> bool {
        self.sent > kit.writes_done
    }

    /// Every frame: the windows and the question, when they are up.
    pub fn show(&mut self, ctx: &egui::Context, client: &WeditClient, sink: &impl WeditSink) {
        let kit = client.kit();
        self.show_with(ctx, &kit, client, sink);
    }

    pub(crate) fn show_with(&mut self, ctx: &egui::Context, kit: &KitView, client: &WeditClient, sink: &impl WeditSink) {
        if kit.epoch != self.epoch {
            (self.epoch, self.asked) = (kit.epoch, HashSet::new());
            self.preset.forget_pages();
        }
        if !(self.open || self.preset.is_open()) && self.confirm.is_none() {
            return;
        }
        self.poll_state(ctx, kit, client, sink);
        if self.open {
            let mut open = true;
            let w = egui::Window::new("Kits").id(egui::Id::unique("kit-window")).open(&mut open).collapsible(false).resizable(true).default_size([720.0, 520.0]);
            theme::window(w, ctx, "kits").show(ctx, |ui| {
                theme::inside(ui);
                self.body(ui, kit, client, sink)
            });
            self.open &= open;
        }
        if let Some(flow) = self.preset.show(ctx, kit, client, sink, self.waiting(kit)) {
            self.confirm = Some(flow);
        }
        self.answer(ctx, client, sink);
    }

    fn poll_state(&mut self, ctx: &egui::Context, kit: &KitView, client: &WeditClient, sink: &impl WeditSink) {
        if kit.supported == Some(false) || self.waiting(kit) {
            return;
        }
        if self.state_at.is_none_or(|t| t.elapsed() >= STATE_EVERY) {
            client.kit_read(sink, KitJob::State);
            self.state_at = Some(Instant::now());
        }
        ctx.request_repaint_after(STATE_EVERY);
    }

    fn answer(&mut self, ctx: &egui::Context, client: &WeditClient, sink: &impl WeditSink) {
        let Some(flow) = &mut self.confirm else { return };
        match kit_confirm::show(ctx, flow) {
            Answer::Waiting => {}
            Answer::No => self.confirm = None,
            Answer::Yes => {
                if let Some(write) = flow.yes() {
                    client.kit_write(sink, write);
                    self.sent += 1;
                    self.confirm = None;
                }
            }
        }
    }

    fn body(&mut self, ui: &mut egui::Ui, kit: &KitView, client: &WeditClient, sink: &impl WeditSink) {
        let waiting = self.waiting(kit);
        ui.horizontal(|ui| {
            match &kit.state {
                Some(s) => ui.label(RichText::new(format!("Active pattern {} · kit {}", pattern_code(s.pattern as u16), if s.kit_name.is_empty() { "(unnamed)" } else { &s.kit_name })).size(TEXT_PT)),
                None => ui.label(RichText::new("Asking the DN2 …").size(TEXT_PT).color(theme::DIM)),
            };
            ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
                if ui.add_enabled(!waiting, egui::Button::new("Refresh")).on_hover_text("Read the DN2's kit lists again").clicked() {
                    self.asked.clear();
                    self.state_at = None;
                    client.kit_read(sink, KitJob::State);
                }
            });
        });
        if kit.supported == Some(false) {
            ui.add_space(8.0);
            ui.label(RichText::new(NEEDS_20).color(theme::WARN));
            return;
        }
        ui.add_space(4.0);
        ui.horizontal_top(|ui| {
            ui.vertical(|ui| {
                ui.set_width(300.0);
                ui.label(RichText::new("Project kits (this project's 128 patterns)").size(TEXT_PT).color(theme::DIM));
                self.list(ui, Where::Project, kit, client, sink);
            });
            ui.add_space(16.0);
            ui.vertical(|ui| {
                ui.set_width(340.0);
                self.bank_row(ui);
                self.list(ui, Where::Library, kit, client, sink);
            });
        });
        ui.separator();
        self.actions(ui, kit, waiting);
        if !kit.msg.is_empty() {
            ui.add(egui::Label::new(RichText::new(&kit.msg).size(TEXT_PT).color(if kit.msg_ok { theme::ACCENT } else { theme::WARN })).wrap());
        }
    }

    fn bank_row(&mut self, ui: &mut egui::Ui) {
        ui.horizontal(|ui| {
            ui.label(RichText::new("Library").size(TEXT_PT).color(theme::DIM));
            for b in 0..kitstore::PRESET_BANKS {
                let on = b == self.bank;
                let letter = ((b'A' + b) as char).to_string();
                let text = RichText::new(&letter).size(TEXT_PT).color(if on { theme::TEXT } else { theme::DIM });
                if ui.add(egui::Button::selectable(on, text)).on_hover_text(format!("Library bank {letter}: kits {}..{}", b as u16 * 128 + 1, b as u16 * 128 + 128)).clicked() {
                    self.bank = b;
                }
            }
        });
    }

    /// One list, its rows lazily named: the rows in view whose page is unknown are asked for.
    fn list(&mut self, ui: &mut egui::Ui, w: Where, kit: &KitView, client: &WeditClient, sink: &impl WeditSink) {
        let (map, base, rows): (&BTreeMap<u16, Entry>, u16, usize) = match w {
            Where::Project => (&kit.project, 0, 128),
            Where::Library => (&kit.library, self.bank as u16 * 128, 128),
        };
        let active = kit.state.as_ref().map(|s| s.pattern as u16);
        let mut want: Vec<u16> = Vec::new();
        let mut picked = None;
        egui::ScrollArea::vertical().id_salt(match w {
            Where::Project => "kit-project",
            Where::Library => "kit-library",
        }).auto_shrink([false, false]).max_height(LIST_H).show_rows(ui, ROW_H, rows, |ui, range| {
            ui.spacing_mut().item_spacing.y = 0.0;
            for r in range {
                let idx = base + r as u16;
                let e = map.get(&idx);
                if e.is_none() {
                    want.push(idx);
                }
                let is_active = e.is_some_and(Entry::active) || (w == Where::Project && active == Some(idx));
                let on = self.selected == Some((w, idx));
                if kit_row(ui, &w.code(idx), e, on, is_active).clicked() {
                    picked = Some((w, idx));
                }
            }
        });
        if picked.is_some() {
            self.selected = picked;
        }
        let page = kit.kit_page() as u16;
        for idx in want {
            let first = idx / page * page;
            if self.asked.insert((w.wire(), first)) {
                let count = (w.size() - first).min(page) as u8;
                client.kit_read(sink, KitJob::KitList { where_: w.wire(), first, count });
            }
        }
    }

    fn actions(&mut self, ui: &mut egui::Ui, kit: &KitView, waiting: bool) {
        let entry = |w: Where, i: u16| match w {
            Where::Project => kit.project.get(&i),
            Where::Library => kit.library.get(&i),
        };
        let sel = self.selected;
        let line = match sel {
            Some((w, i)) => format!("Selected: {} {}{}", match w { Where::Project => "project", Where::Library => "library" }, w.code(i), entry(w, i).filter(|e| e.used()).map(|e| format!("  '{}'", e.name)).unwrap_or_default()),
            None => "Select a slot, then SAVE (the active pattern's kit goes there) or LOAD (it goes into the active pattern).".to_string(),
        };
        ui.label(RichText::new(line).size(TEXT_PT));
        ui.horizontal(|ui| {
            ui.label(RichText::new("Name").size(TEXT_PT).color(theme::DIM));
            let hint = kit.state.as_ref().map(|s| format!("(the kit's own: {})", s.kit_name)).unwrap_or_default();
            ui.add(egui::TextEdit::singleline(&mut self.name).char_limit(kitstore::NAME_LEN).desired_width(160.0).hint_text(hint)).on_hover_text("The name a library SAVE gives; empty keeps the kit's own. The project's slots keep the kit's name.");
        });
        let (save_block, load_block) = self.blocks(kit, waiting, sel.map(|(w, i)| (w, entry(w, i))));
        ui.horizontal(|ui| {
            let save = ui.add_enabled(save_block.is_none(), egui::Button::new("SAVE")).on_hover_text("Write the active pattern's kit to the selected slot (asks first)");
            let save = match &save_block { Some(b) => save.on_disabled_hover_text(b), None => save };
            let load = ui.add_enabled(load_block.is_none(), egui::Button::new("LOAD")).on_hover_text("Replace the active pattern's kit with the selected one (asks first)");
            let load = match &load_block { Some(b) => load.on_disabled_hover_text(b), None => load };
            if let (Some((w, i)), Some(st)) = (sel, &kit.state) {
                if save.clicked() {
                    self.confirm = Some(save_flow(w, i, entry(w, i), st, &self.name));
                }
                if load.clicked() {
                    self.confirm = Some(load_flow(w, i, entry(w, i), st));
                }
            }
        });
    }

    /// Why SAVE / LOAD cannot be pressed now (the tooltip), or `None`.
    fn blocks(&self, kit: &KitView, waiting: bool, sel: Option<(Where, Option<&Entry>)>) -> (Option<String>, Option<String>) {
        let general = if kit.supported == Some(false) {
            Some(NEEDS_20.to_string())
        } else if waiting {
            Some("waiting for the DN2 to finish the last write".to_string())
        } else {
            match (&kit.state, sel) {
                (None, _) => Some("the DN2's state is not read yet".to_string()),
                (_, None) => Some("select a slot first".to_string()),
                (Some(s), Some((w, _))) => s.blocked(w == Where::Project).map(|b| format!("not now: {b}")),
            }
        };
        let (Some((w, e)), None) = (sel, &general) else { return (general.clone(), general) };
        let save = e.filter(|e| e.write_protected()).map(|_| "that slot is write-protected".to_string());
        let load = (w == Where::Library && !e.is_some_and(Entry::used)).then(|| "that library slot is empty".to_string());
        (save, load)
    }
}

fn kit_row(ui: &mut egui::Ui, code: &str, e: Option<&Entry>, selected: bool, active: bool) -> egui::Response {
    let (rect, resp) = ui.allocate_exact_size(egui::vec2(ui.available_width(), ROW_H), egui::Sense::click());
    let name = match e {
        Some(e) if e.used() => e.name.clone(),
        Some(_) => "·".to_string(),
        None => "…".to_string(),
    };
    let label = format!("{code}  {name}{}", if active { " (active)" } else { "" });
    resp.widget_info(|| egui::WidgetInfo::selected(egui::Role::Button, true, selected, &label));
    if selected {
        ui.painter().rect_filled(rect, 3.0, ui.visuals().selection.bg_fill);
    } else if resp.hovered() {
        ui.painter().rect_filled(rect, 3.0, ui.visuals().widgets.hovered.weak_bg_fill);
    }
    if active {
        ui.painter().circle_filled(egui::pos2(rect.left() + 7.0, rect.center().y), 3.0, theme::ACCENT);
    }
    let used = e.is_some_and(Entry::used);
    let galley = egui::WidgetText::from(RichText::new(format!("{code}  {name}")).size(TEXT_PT)).into_galley(ui, Some(egui::TextWrapMode::Truncate), rect.width() - 20.0, egui::TextStyle::Button);
    let color = if used { ui.visuals().text_color() } else { ui.visuals().weak_text_color() };
    ui.painter().galley(egui::pos2(rect.left() + 16.0, rect.center().y - galley.size().y / 2.0), galley, color);
    resp.on_hover_cursor(egui::CursorIcon::PointingHand)
}

fn quoted(name: &str) -> String {
    if name.is_empty() { "(unnamed)".into() } else { format!("'{name}'") }
}

/// SAVE: the active pattern's kit to slot `i`. A used library slot, or another pattern's project slot, asks a second
/// question and sends OVERWRITE after it.
fn save_flow(w: Where, i: u16, target: Option<&Entry>, st: &KitState, name: &str) -> Flow {
    let own = w == Where::Project && i == st.pattern as u16;
    // the project's slots keep the kit's own name; only the library takes another
    let kit_name = if name.trim().is_empty() || w == Where::Project { st.kit_name.clone() } else { name.trim().to_string() };
    let slot = w.code(i);
    let place = match w { Where::Project => format!("project slot {slot}"), Where::Library => format!("library slot {slot}") };
    let body = match (w, own) {
        (Where::Project, true) => "The active pattern's kit is written to this project's saved copy for the pattern.".to_string(),
        (Where::Project, false) => format!("Pattern {slot}'s kit in the project is replaced by pattern {}'s kit.", pattern_code(st.pattern as u16)),
        (Where::Library, _) => "The kit is written to the +Drive's kit library.".to_string(),
    };
    let first = Step { title: format!("Save kit {} to {place}?", quoted(&kit_name)), body, yes: "Save".into(), overwrite: false };
    let used = target.filter(|e| e.used());
    let second = match (w, own, used) {
        (Where::Project, false, _) => Some(Step { title: format!("Overwrite {}?", quoted(target.map_or("", |e| &e.name))), body: format!("Pattern {slot} already has a kit. It will be replaced."), yes: "Overwrite".into(), overwrite: true }),
        (Where::Library, _, Some(e)) => Some(Step { title: format!("Overwrite {}?", quoted(&e.name)), body: format!("Library slot {slot} already holds this kit. It will be replaced."), yes: "Overwrite".into(), overwrite: true }),
        _ => None,
    };
    let write = KitWrite::KitSave {
        where_: w.wire(),
        target: if own { kitstore::OWN_PATTERN } else { i },
        overwrite: second.is_some(),
        base_pattern: st.pattern,
        name: if w == Where::Library { name.trim().to_string() } else { String::new() },
        label: format!("Kit {} saved to {place}", quoted(&kit_name)),
    };
    Flow::new(first, second, write)
}

/// LOAD: kit `i` into the active pattern (the project's own slot is stock's RELOAD).
fn load_flow(w: Where, i: u16, src: Option<&Entry>, st: &KitState) -> Flow {
    let own = w == Where::Project && i == st.pattern as u16;
    let what = match (w, own) {
        (Where::Project, true) => format!("Reload the active pattern's kit from the project's saved copy ({})?", pattern_code(i)),
        (Where::Project, false) => format!("Load kit {} (pattern {}) into the active pattern?", quoted(src.map_or("", |e| &e.name)), pattern_code(i)),
        (Where::Library, _) => format!("Load kit {} (library {}) into the active pattern?", quoted(src.map_or("", |e| &e.name)), library_code(i)),
    };
    let body = format!("Unsaved changes in the pattern's kit ({}) are lost.", quoted(&st.kit_name));
    let write = KitWrite::KitLoad { where_: w.wire(), source: if own { kitstore::OWN_PATTERN } else { i }, base_pattern: st.pattern, label: format!("Kit loaded into pattern {}", pattern_code(st.pattern as u16)) };
    Flow::new(Step { title: what, body, yes: "Load".into(), overwrite: false }, None, write)
}

#[cfg(test)]
mod tests;
