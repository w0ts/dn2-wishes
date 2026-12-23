// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Undo, redo and the machine change in the app: the title bar's arrows, the keys, and what `undo::Restore` asks for.

use super::{App, Link, REREAD_AFTER_WRITE};
use crate::history::{image, who, Past, Step, What};
use crate::matrix_ui::MatrixEdit;
use crate::model::{Model, KIT_TRACK};
use crate::undo::Restore;
use obclient::send::{check, set_machine, write, CLASS_SOUND_HEADER};
use std::sync::MutexGuard;
use std::time::Instant;

/// Presses that wait while an undo runs.
const QUEUE: usize = 20;

#[cfg(target_os = "macos")]
const KEYS: [&str; 2] = [" (Cmd+Z)", " (Shift+Cmd+Z)"];
#[cfg(not(target_os = "macos"))]
const KEYS: [&str; 2] = [" (Ctrl+Z)", " (Ctrl+Y)"];

impl App {
    fn past(&self) -> MutexGuard<'_, Past> {
        self.past.lock().unwrap_or_else(|p| p.into_inner())
    }

    fn ask(&mut self, undo: bool) {
        if self.restores.len() < QUEUE {
            self.restores.push_back(undo);
        }
    }

    /// The keys, in the app's own window only: in a host, Cmd+Z is the host's undo. A text field keeps them too.
    pub(super) fn undo_keys(&mut self, ctx: &egui::Context) {
        if ctx.input(|i| i.pointer.any_pressed()) {
            self.past().history.pressed();
        }
        if self.host.is_plugin() || !self.keys_here || ctx.egui_wants_keyboard_input() {
            return;
        }
        let keys: Vec<bool> = ctx.input(|i| {
            let key = |e: &egui::Event| match e {
                egui::Event::Key { key, pressed: true, modifiers, .. } if modifiers.command && !modifiers.alt => match key {
                    egui::Key::Z => Some(!modifiers.shift),
                    egui::Key::Y if !cfg!(target_os = "macos") => Some(false),
                    _ => None,
                },
                _ => None,
            };
            i.events.iter().filter_map(key).collect()
        });
        keys.into_iter().for_each(|undo| self.ask(undo));
    }

    /// The two arrows in the title bar; each says what it would do.
    pub(super) fn undo_buttons(&mut self, ui: &mut egui::Ui) {
        ui.add_space(8.0);
        let labels = {
            let p = self.past();
            [p.history.next_undo(), p.history.next_redo()].map(|s| s.map(|s| s.label.clone()))
        };
        let window = !self.host.is_plugin();
        for (k, (label, draw)) in labels.into_iter().zip([crate::icons::undo as fn(&egui::Painter, egui::Rect, egui::Color32), crate::icons::redo]).enumerate() {
            let word = ["Undo", "Redo"][k];
            let keys = if window { KEYS[k] } else { "" };
            let resp = ui.add_enabled_ui(label.is_some(), |ui| crate::icons::button(ui, 20.0, draw)).inner;
            resp.widget_info(|| egui::WidgetInfo::labeled(egui::Role::Button, label.is_some(), word));
            let resp = match label {
                Some(l) => resp.on_hover_text(format!("{word}: {l}{keys}")),
                None => resp.on_disabled_hover_text(format!("Nothing to {}{keys}", word.to_lowercase())),
            };
            if resp.clicked() {
                self.ask(k == 0);
            }
        }
    }

    /// The link is gone: what was on its way is not finished.
    pub(super) fn undo_stops(&mut self) {
        self.restores.clear();
        self.machine_job = None;
        if self.restore.take().is_some() {
            self.note = "The undo was not finished: the link to the DN2 was lost".into();
        }
    }

    /// A machine was picked: the kit is read first, so undo has the sound as it is now.
    pub(super) fn pick_machine(&mut self, track: u8, ty: u8) {
        let Link::Up(c) = &self.link else { return };
        if c.model.machine_type(track) == Some(ty) {
            return;
        }
        self.machine_job = Some((track, ty));
        self.fresh_kit = false;
        if let Err(e) = c.transport.request_kit() {
            self.machine_job = None;
            self.note = format!("T{}: no kit read, machine not changed: {e}", track + 1);
        }
    }

    /// FILTER 1's machine picked: a sound header with the machine kept (no kit read first: the record is current
    /// enough, only its filter byte changes).
    pub(super) fn pick_filter(&mut self, track: u8, filter: u8) {
        let Link::Up(c) = &self.link else { return };
        let Some(from) = c.model.filter_type(track).filter(|f| *f != filter) else { return };
        let (who, now) = (who(&c.model, track), Instant::now());
        let name = obclient::header::FILTERS.get(filter as usize).copied().unwrap_or("?");
        if self.send_filter(track, filter) {
            let step = Step::other(track, who, format!("T{} FILTER {name}", track + 1), What::Filter { from, to: filter }, now);
            let mut p = self.past();
            p.touched(track, now);
            p.history.add(step, false);
        }
    }

    /// Route edits went out: one step, taken back from the routes listed before them (none when one is not known).
    pub(super) fn routes_sent(&mut self, done: Vec<MatrixEdit>) {
        let Link::Up(c) = &self.link else { return };
        let Some(first) = done.first().copied() else { return };
        let t = first.track();
        let back: Option<Vec<MatrixEdit>> = done.iter().rev().map(|e| e.inverse(self.wedit_ui.mx(t))).collect();
        let Some(back) = back else { return };
        let now = Instant::now();
        let step = Step::other(t, who(&c.model, t), format!("T{} {}", t + 1, first.verb()), What::Routes { done, back }, now);
        let mut p = self.past();
        p.touched(t, now);
        p.history.add(step, false);
    }

    /// A route or FILTER 1 step, undone or redone at once.
    fn direct(&mut self, step: &Step, undo: bool) {
        match &step.what {
            What::Routes { done, back } => {
                for e in if undo { back } else { done } {
                    self.midi.wedit.mx_edit(&self.midi, e.track(), e.wire());
                }
                self.note = format!("{}: {}", if undo { "Undo" } else { "Redo" }, step.label);
            }
            What::Filter { from, to } => {
                let ok = step.track.is_some_and(|t| self.send_filter(t, if undo { *from } else { *to }));
                if ok {
                    self.note = format!("{}: {}", if undo { "Undo" } else { "Redo" }, step.label);
                }
            }
            _ => {}
        }
    }

    /// FILTER 1's machine to the DN2; the status line says how it went.
    fn send_filter(&mut self, track: u8, filter: u8) -> bool {
        let Link::Up(c) = &self.link else { return false };
        let name = obclient::header::FILTERS.get(filter as usize).copied().unwrap_or("?");
        let sent = c.model.kit.sounds.get(track as usize).ok_or_else(|| "no record".to_string()).and_then(|s| obclient::send::set_filter(c.transport.as_ref(), track, s.raw(), filter).map_err(|e| e.to_string()));
        let ok = sent.is_ok();
        self.note = match sent {
            Ok(()) => {
                if let Err(e) = c.transport.request_kit() {
                    eprintln!("kit read after the filter change: {e}");
                }
                self.reread_at = Some(Instant::now() + REREAD_AFTER_WRITE);
                format!("T{}: FILTER {name}", track + 1)
            }
            Err(e) => format!("T{}: filter not changed: {e}", track + 1),
        };
        ok
    }

    fn change_machine(&mut self, t: u8, ty: u8, now: Instant) {
        let Link::Up(c) = &self.link else { return };
        let m = &c.model;
        let (from, to) = (m.machine_name(t), m.catalog().machine_name(ty));
        let before = match image(m, t, self.wedit_ui.state(t).filter(|_| self.wedit_ui.editable(t))) {
            Ok(i) => i,
            Err(e) => {
                self.note = format!("T{}: machine not changed: {e}", t + 1);
                return;
            }
        };
        let step = Step::machine(t, who(m, t), format!("T{} {from} to {to}", t + 1), before, ty, now);
        let sent = m.kit.sounds.get(t as usize).ok_or_else(|| "no record".to_string()).and_then(|s| set_machine(c.transport.as_ref(), t, s.raw(), ty).map_err(|e| e.to_string()));
        if let Err(e) = sent {
            self.note = format!("T{}: machine change not sent: {e}", t + 1);
            return;
        }
        if let Err(e) = c.transport.request_kit() {
            eprintln!("kit read after the machine change: {e}");
        }
        self.reread_at = Some(now + REREAD_AFTER_WRITE);
        self.note = format!("T{}: {from} to {to}", t + 1);
        let mut p = self.past();
        p.touched(t, now);
        p.history.add(step, false);
    }

    /// Takes the next waiting undo or redo.
    fn undo_next(&mut self) {
        let Some(undo) = self.restores.pop_front() else { return };
        let Link::Up(c) = &self.link else { return };
        let mut p = self.past();
        let (word, next) = if undo { ("Undo", p.history.next_undo()) } else { ("Redo", p.history.next_redo()) };
        let Some(next) = next else { return };
        if !next.fits(&c.model, undo) {
            let track = next.track;
            p.history.forget(track);
            drop(p);
            self.note = format!("{word}: T{} holds another sound now, its earlier changes are forgotten", track.unwrap_or(0) + 1);
            return;
        }
        let step = if undo { p.history.undo() } else { p.history.redo() };
        drop(p);
        let Some(step) = step else { return };
        if step.direct() {
            self.direct(&step, undo);
            return;
        }
        let record = step.track.and_then(|t| c.model.kit.sounds.get(t as usize)).map(|s| s.raw());
        match if undo { Ok(Restore::undo(&step)) } else { Restore::redo(&step, record) } {
            Ok(r) => self.restore = Some(r),
            Err(e) => self.note = format!("{word}: {e}"),
        }
    }

    /// Each frame with a link: the kit reads go to the history, a picked machine goes out, an undo takes its next step.
    pub(super) fn undo_tick(&mut self, now: Instant) {
        let fresh = std::mem::take(&mut self.fresh_kit);
        if let (true, Link::Up(c)) = (fresh, &self.link) {
            self.past().kit_read(&c.model.kit, now);
        }
        if self.restore.is_none() {
            if let Some((t, ty)) = self.machine_job {
                if fresh {
                    self.machine_job = None;
                    self.change_machine(t, ty, now);
                }
                return;
            }
            let idle = self.pending.is_empty() && !self.ctx.input(|i| i.pointer.any_down());
            if idle {
                self.undo_next();
            }
        }
        let Some(mut r) = self.restore.take() else { return };
        let Link::Up(c) = &mut self.link else { return };
        let todo = r.tick(now, &c.model, &mut self.wedit_ui, fresh);
        self.wedit_ui.take_edits(); // the undo's own
        let mut failed = None;
        if let Some(h) = &todo.header {
            failed = check(CLASS_SOUND_HEADER, h).and_then(|m| c.transport.send_checked(&m)).err();
        }
        for (track, id, value) in todo.writes {
            let to = if track == KIT_TRACK { 0 } else { track };
            match write(c.transport.as_ref(), to, id, value) {
                Ok(()) => {
                    let key = Model::key(to, id);
                    self.pending.remove(&key);
                    self.sent.heard(key);
                    c.model.set_local(to, id, value);
                    self.reread_at = Some(now + REREAD_AFTER_WRITE);
                }
                Err(e) => failed = Some(e),
            }
        }
        if todo.ask_kit {
            failed = c.transport.request_kit().err().or(failed);
        }
        if let Some(t) = todo.read {
            self.midi.wedit.read(&self.midi, t);
        }
        if let Some(t) = r.track {
            self.past().touched(t, now);
        }
        match (failed, todo.done) {
            (Some(e), _) => {
                self.note = format!("Undo stopped, not everything is back: {e}");
                self.restores.clear();
            }
            (None, Some(done)) => self.note = done,
            (None, None) => {
                self.restore = Some(r);
                self.ctx.request_repaint_after(std::time::Duration::from_millis(10));
            }
        }
    }
}

#[cfg(test)]
#[path = "undoing_tests.rs"]
mod tests;

#[cfg(test)]
#[path = "undoing_live.rs"]
mod live;
