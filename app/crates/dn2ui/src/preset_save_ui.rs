// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! "Save T3's sound as a preset": bank A..H, slot 1..256, a name, SAVE (command 93). The slot's state (free, or the name
//! it holds) is read from the DN2 as the User picks it; a used slot asks a second, explicit "Overwrite 'OLD'?".

use crate::kit_confirm::{Flow, Step};
use crate::preset_ui::slot_code;
use crate::theme;
use crate::wedit_io::kit::{KitJob, KitView, KitWrite, NEEDS_20};
use crate::wedit_io::{WeditClient, WeditSink};
use egui::RichText;
use std::collections::HashSet;
use wishmidi::kitstore::{self, Entry};

const TEXT_PT: f32 = 12.5;

#[derive(Default)]
pub struct PresetSave {
    track: Option<u8>,
    midi_track: bool,
    bank: u8,
    slot: u16,
    name: String,
    asked: HashSet<(u8, u16)>,
    /// The slot follows the bank's first empty one until the User picks a slot (the User, 2026-12-20: "it should
    /// pick the first slot empty in the bank").
    auto: bool,
}

impl PresetSave {
    pub fn is_open(&self) -> bool {
        self.track.is_some()
    }

    pub fn open(&mut self, t: u8, bank: u8, midi_track: bool) {
        (self.track, self.midi_track, self.bank) = (Some(t.min(15)), midi_track, bank.min(7));
        (self.slot, self.auto) = (1, true);
    }

    /// The lists were cleared (a write ended): ask the slot's page again.
    pub fn forget_pages(&mut self) {
        self.asked.clear();
    }

    /// Draws the window; the question to ask when SAVE was pressed.
    pub fn show(&mut self, ctx: &egui::Context, kit: &KitView, client: &WeditClient, sink: &impl WeditSink, waiting: bool) -> Option<Flow> {
        let t = self.track?;
        let mut open = true;
        let mut flow = None;
        let w = egui::Window::new(format!("Save T{}'s sound as a preset", t + 1)).id(egui::Id::unique("preset-save")).open(&mut open).collapsible(false).resizable(false);
        theme::window(w, ctx, "preset-save").show(ctx, |ui| {
            theme::inside(ui);
            flow = self.body(ui, t, kit, client, sink, waiting);
        });
        if !open {
            self.track = None;
        }
        flow
    }

    fn entry<'a>(&self, kit: &'a KitView) -> Option<&'a Entry> {
        kit.presets.get(&(self.bank, self.slot))
    }

    fn body(&mut self, ui: &mut egui::Ui, t: u8, kit: &KitView, client: &WeditClient, sink: &impl WeditSink, waiting: bool) -> Option<Flow> {
        if kit.supported == Some(false) {
            ui.label(RichText::new(NEEDS_20).color(theme::WARN));
            return None;
        }
        ui.horizontal(|ui| {
            ui.label(RichText::new("Bank").size(TEXT_PT).color(theme::DIM));
            for b in 0..kitstore::PRESET_BANKS {
                let on = b == self.bank;
                let letter = ((b'A' + b) as char).to_string();
                if ui.add(egui::Button::selectable(on, RichText::new(&letter).size(TEXT_PT).color(if on { theme::TEXT } else { theme::DIM }))).on_hover_text(format!("Preset bank {letter}")).clicked() {
                    (self.bank, self.slot, self.auto) = (b, 1, true);
                }
            }
        });
        ui.horizontal(|ui| {
            ui.label(RichText::new("Slot").size(TEXT_PT).color(theme::DIM));
            let r = ui.add(egui::DragValue::new(&mut self.slot).range(1..=kitstore::PRESET_SLOTS)).on_hover_text("1..256 (starts at the bank's first empty slot)");
            if r.changed() {
                self.auto = false;
            }
            ui.label(RichText::new("Name").size(TEXT_PT).color(theme::DIM));
            ui.add(egui::TextEdit::singleline(&mut self.name).char_limit(kitstore::NAME_LEN).desired_width(150.0).hint_text("(the sound's own name)"));
        });
        if self.auto {
            self.find_free(kit);
        }
        self.ask_page(kit, client, sink);
        let code = slot_code(self.bank, self.slot);
        let entry = self.entry(kit);
        let line = match entry {
            None => format!("{code}: reading the slot …"),
            Some(e) if e.used() => format!("{code} holds '{}'", e.name),
            Some(_) => format!("{code} is free"),
        };
        ui.label(RichText::new(line).size(TEXT_PT));
        let block = self.block(kit, entry, waiting);
        let mut flow = None;
        ui.horizontal(|ui| {
            let r = ui.add_enabled(block.is_none(), egui::Button::new("SAVE")).on_hover_text("Write the track's sound to the +Drive as this preset (asks first)");
            let r = match &block { Some(b) => r.on_disabled_hover_text(b), None => r };
            if r.clicked() {
                flow = Some(self.flow(t, entry));
            }
        });
        if !kit.msg.is_empty() {
            ui.add(egui::Label::new(RichText::new(&kit.msg).size(TEXT_PT).color(if kit.msg_ok { theme::ACCENT } else { theme::WARN })).wrap());
        }
        flow
    }

    /// The bank's first empty slot: walks the listed slots from 1; at the first one not listed yet it stops there (its
    /// page is asked for) and goes on next frame.
    fn find_free(&mut self, kit: &KitView) {
        for k in 1..=kitstore::PRESET_SLOTS {
            match kit.presets.get(&(self.bank, k)) {
                Some(e) if e.used() => continue,
                Some(_) => {
                    (self.slot, self.auto) = (k, false);
                    return;
                }
                None => {
                    self.slot = k;
                    return;
                }
            }
        }
        self.auto = false; // every slot is used: stays on the last one looked at
    }

    /// The slot's page, once per epoch.
    fn ask_page(&mut self, kit: &KitView, client: &WeditClient, sink: &impl WeditSink) {
        if kit.presets.contains_key(&(self.bank, self.slot)) {
            return;
        }
        let page = kit.preset_page() as u16;
        let first = (self.slot - 1) / page * page + 1;
        if self.asked.insert((self.bank, first)) {
            let count = (kitstore::PRESET_SLOTS + 1 - first).min(page) as u8;
            client.kit_read(sink, KitJob::PresetList { bank: self.bank, first, count });
        }
    }

    fn block(&self, kit: &KitView, entry: Option<&Entry>, waiting: bool) -> Option<String> {
        if self.midi_track {
            Some("a MIDI track has no preset (the DN2 refuses it too)".into())
        } else if waiting {
            Some("waiting for the DN2 to finish the last write".into())
        } else if let Some(b) = kit.pstate.as_ref().and_then(|s| s.blocked()) {
            Some(format!("not now: {b}"))
        } else if kit.pstate.is_none() {
            Some("the DN2's state is not read yet".into())
        } else if entry.is_none() {
            Some("the slot is still being read".into())
        } else if entry.is_some_and(Entry::write_protected) {
            Some("that slot is write-protected".into())
        } else {
            None
        }
    }

    fn flow(&self, t: u8, entry: Option<&Entry>) -> Flow {
        let name = self.name.trim().to_string();
        let code = slot_code(self.bank, self.slot);
        let shown = if name.is_empty() { format!("T{}'s sound", t + 1) } else { format!("'{name}'") };
        let first = Step { title: format!("Save {shown} as preset {code}?"), body: format!("T{}'s sound is written to the +Drive's preset library.", t + 1), yes: "Save".into(), overwrite: false };
        let used = entry.filter(|e| e.used());
        let second = used.map(|e| Step { title: format!("Overwrite '{}'?", e.name), body: format!("Preset {code} already holds it. It will be replaced."), yes: "Overwrite".into(), overwrite: true });
        let write = KitWrite::PresetSave { track: t, bank: self.bank, slot: self.slot, overwrite: second.is_some(), name, label: format!("Preset {code} saved") };
        Flow::new(first, second, write)
    }
}
