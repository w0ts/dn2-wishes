// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Snapshots: the DN2's whole project kept on this Mac (the app's side of Total Recall, design/total-recall.md).
//! dn2d copies and loads; this window lists the files, asks before a load, and says how it went. A load always keeps
//! what the DN2 held before as a snapshot of its own.

use crate::theme;
use dn2d::recall::{write_file, News};
use dn2d::{Client, ClientEvent};
use egui::{self, RichText};
use std::path::{Path, PathBuf};
use std::sync::mpsc::{channel, Receiver};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

const SUFFIX: &str = ".dn2r";

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Entry {
    pub file: PathBuf,
    /// Milliseconds since 1970.
    pub at: u64,
    pub name: String,
}

/// `<ms>-<name>.dn2r`.
fn entry(file: PathBuf) -> Option<Entry> {
    let (at, name) = file.file_name()?.to_str()?.strip_suffix(SUFFIX)?.split_once('-')?;
    let name = match name.strip_prefix("before-recall-") {
        Some(n) => format!("{}  (before a load)", n.replace('_', " ")),
        None => name.replace('_', " "),
    };
    Some(Entry { at: at.parse().ok()?, name, file })
}

/// Newest first.
fn list(dir: &Path) -> Vec<Entry> {
    let mut v: Vec<Entry> = std::fs::read_dir(dir).into_iter().flatten().flatten().filter_map(|e| entry(e.path())).collect();
    v.sort_by_key(|e| std::cmp::Reverse(e.at));
    v
}

fn now_ms() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_millis() as u64).unwrap_or(0)
}

fn age(ms: u64) -> String {
    let s = ms / 1000;
    let many = |n: u64, what: &str| format!("{n} {what}{} ago", if n == 1 { "" } else { "s" });
    match s {
        0..=59 => "just now".into(),
        60..=3599 => many(s / 60, "minute"),
        3600..=86_399 => many(s / 3600, "hour"),
        _ => many(s / 86_400, "day"),
    }
}

/// Keep a copy dn2d made, named after its project.
fn keep(dir: &Path, copy: &Path) -> Result<String, String> {
    let p = obclient::recall::Project::from_inner(std::fs::read(copy).map_err(|e| e.to_string())?).map_err(|e| e.to_string())?;
    let name: String = p.name().chars().map(|c| if c.is_ascii_alphanumeric() { c } else { '_' }).collect();
    write_file(dir, &format!("{}-{name}{SUFFIX}", now_ms()), p.inner())?;
    Ok(p.name())
}

enum Dn2d {
    Off,
    Connecting(Receiver<Result<Client, String>>),
    Up(Client, Receiver<ClientEvent>),
}

pub struct Snapshots {
    open: bool,
    dir: PathBuf,
    entries: Vec<Entry>,
    dn2d: Dn2d,
    busy: bool,
    asking: bool,
    /// The load waiting for a yes; `true` = the DN2 does not say it takes all of it (no firmware does yet).
    confirm: Option<(Entry, bool)>,
    loading: Option<Entry>,
    line: String,
}

impl Snapshots {
    pub fn new() -> Snapshots {
        Snapshots::in_dir(dn2d::paths::default_snapshots())
    }

    pub fn in_dir(dir: PathBuf) -> Snapshots {
        Snapshots { open: false, dir, entries: Vec::new(), dn2d: Dn2d::Off, busy: false, asking: false, confirm: None, loading: None, line: String::new() }
    }

    /// Made-up entries, for a picture.
    pub fn demo() -> Snapshots {
        let at = |min: u64, name: &str| Entry { file: PathBuf::new(), at: now_ms() - min * 60_000, name: name.into() };
        let mut s = Snapshots::in_dir(PathBuf::new());
        s.open = true;
        s.entries = vec![at(0, "LIVE SET"), at(12, "NEW PROJECT  (before a load)"), at(3000, "DUB 4")];
        s
    }

    pub fn open(&mut self, ctx: &egui::Context) {
        self.open = true;
        self.entries = list(&self.dir);
        if !matches!(self.dn2d, Dn2d::Off) {
            return;
        }
        if !crate::link::use_dn2d() {
            self.line = "Snapshots need dn2d (the app was started with --no-dn2d).".into();
            return;
        }
        let (tx, rx) = channel();
        let ctx = ctx.clone();
        std::thread::spawn(move || {
            let _ = tx.send(Client::connect(crate::link::dn2d_options("dn2app snapshots")));
            ctx.request_repaint();
        });
        self.dn2d = Dn2d::Connecting(rx);
    }

    /// Takes dn2d's news. True when the DN2 holds another project now: read it again.
    fn poll(&mut self) -> bool {
        if let Dn2d::Connecting(rx) = &self.dn2d {
            match rx.try_recv() {
                Ok(Ok(c)) => match c.take_events() {
                    Some(ev) => self.dn2d = Dn2d::Up(c, ev),
                    None => self.fail("dn2d gave no events".into()),
                },
                Ok(Err(e)) => self.fail(e),
                Err(_) => {}
            }
        }
        let events: Vec<ClientEvent> = match &self.dn2d {
            Dn2d::Up(_, ev) => ev.try_iter().collect(),
            _ => Vec::new(),
        };
        events.into_iter().fold(false, |changed, e| self.on_event(e) || changed)
    }

    fn fail(&mut self, why: String) {
        (self.dn2d, self.busy, self.loading, self.line) = (Dn2d::Off, false, None, why);
    }

    fn on_event(&mut self, e: ClientEvent) -> bool {
        match e {
            ClientEvent::Lost(why) => self.fail(why),
            ClientEvent::Reconnected | ClientEvent::Device(None) if self.busy => {
                (self.busy, self.loading) = (false, None);
                self.line = "Interrupted: the DN2 or dn2d went away.".into();
            }
            ClientEvent::Recall { mine, news } => return self.on_news(mine, news),
            _ => {}
        }
        false
    }

    fn on_news(&mut self, mine: bool, news: News) -> bool {
        let loaded = matches!(news, News::Loaded { snapshot: Some(_), .. });
        if !mine || !self.busy {
            return loaded; // the plugin's recall
        }
        self.asking = news == News::Asking;
        let running = matches!(news, News::Copying | News::Loading | News::Asking);
        self.line = match news {
            News::Copying => "Copying the DN2's project ...".into(),
            News::Loading => "Loading into the DN2 ...".into(),
            News::Asking => "The DN2 asks: answer YES or NO there.".into(),
            News::Copied { file } => match keep(&self.dir, &file) {
                Ok(name) => format!("Snapshot of \"{name}\" taken."),
                Err(e) => format!("The snapshot was not kept: {e}"),
            },
            News::Loaded { snapshot: None, .. } => "The DN2 already holds this project: nothing was sent.".into(),
            News::Loaded { missing: Some(m), .. } => format!("Loaded, but not all of it: {m}. What it held before is the newest snapshot."),
            News::Loaded { same: true, .. } => "Loaded. It has no slot on the DN2 until you save it there.".into(),
            News::Loaded { same: false, .. } => "Loaded, but the DN2 reads back something else. What it held before is the newest snapshot.".into(),
            News::Cancelled { .. } => "NO was answered on the DN2: nothing was loaded.".into(),
            News::AnotherProject => "The DN2 went back to another project at its question about missing lamps.".into(),
            News::WouldCut => {
                self.confirm = self.loading.take().map(|e| (e, true));
                String::new()
            }
            News::Busy => "Another copy or load is running. Try again in a moment.".into(),
            News::Off => "Not available: it needs stock firmware or Wishes 2.0 on the DN2 (or it is switched off).".into(),
            News::Failed(why) => format!("Failed: {why}"),
        };
        if !running {
            (self.busy, self.loading) = (false, None);
            self.entries = list(&self.dir);
        }
        loaded
    }

    fn ask(&mut self, f: impl FnOnce(&Client) -> Result<(), String>) {
        if let Dn2d::Up(c, _) = &self.dn2d {
            match f(c) {
                Ok(()) => self.busy = true,
                Err(e) => self.line = e,
            }
        }
    }

    fn load(&mut self, e: Entry, cut_ok: bool) {
        self.ask(|c| c.recall_load(&e.file, cut_ok));
        self.loading = self.busy.then_some(e);
    }

    /// Every frame. True when the DN2 holds another project now.
    pub fn show(&mut self, ctx: &egui::Context) -> bool {
        let changed = self.poll();
        if self.busy || matches!(self.dn2d, Dn2d::Connecting(_)) {
            ctx.request_repaint_after(Duration::from_millis(100));
        }
        let mut open = self.open;
        let w = egui::Window::new("Snapshots").open(&mut open).collapsible(false).default_size([520.0, 420.0]).pivot(egui::Align2::CENTER_TOP).default_pos([ctx.content_rect().center().x, 80.0]);
        crate::theme::window(w, ctx, "snapshots").show(ctx, |ui| {
            crate::theme::inside(ui);
            self.body(ui)
        });
        self.open = open;
        if !self.open && !self.busy {
            self.dn2d = Dn2d::Off; // dn2d has one client less
            self.confirm = None;
        }
        changed
    }

    fn body(&mut self, ui: &mut egui::Ui) {
        let ready = matches!(self.dn2d, Dn2d::Up(..)) && !self.busy;
        ui.horizontal(|ui| {
            let tip = "Keeps the DN2's whole project on this Mac. The samples stay on the DN2.";
            if ui.add_enabled(ready, egui::Button::new("Take a snapshot")).on_hover_text(tip).clicked() {
                self.ask(Client::recall_copy);
            }
            ui.label(RichText::new(&self.line).color(theme::DIM));
            if self.busy && self.asking && ui.button("Stop waiting").clicked() {
                self.ask(Client::recall_cancel);
            }
        });
        ui.separator();
        if let Some((e, cuts)) = self.confirm.clone() {
            self.question(ui, e, cuts);
            return;
        }
        if self.entries.is_empty() {
            ui.label(RichText::new("No snapshots yet.").color(theme::DIM));
        }
        let now = now_ms();
        let mut pick = None;
        egui::ScrollArea::vertical().auto_shrink([false, false]).show(ui, |ui| {
            egui::Grid::new("snapshots").num_columns(3).spacing([24.0, 8.0]).striped(true).show(ui, |ui| {
                for e in &self.entries {
                    ui.label(&e.name);
                    ui.label(RichText::new(age(now.saturating_sub(e.at))).color(theme::DIM));
                    if ui.add_enabled(ready, egui::Button::new("Load")).clicked() {
                        pick = Some(e.clone());
                    }
                    ui.end_row();
                }
            });
        });
        if let Some(e) = pick {
            self.confirm = Some((e, true));
        }
    }

    fn question(&mut self, ui: &mut egui::Ui, e: Entry, cuts: bool) {
        ui.label(RichText::new(format!("Load \"{}\" into the DN2?", e.name)).size(16.0));
        ui.label("It replaces the project on the DN2 and stops playback. The app keeps a snapshot of the current one first.");
        if cuts {
            ui.label(RichText::new("With Wishes on the DN2, inserts, send page 2, tuning and the sample list are not loaded: they stay from the project before. If you save it on the DN2, use a NEW slot.").color(theme::WARN));
        }
        ui.add_space(8.0);
        ui.horizontal(|ui| {
            if ui.button("Load it").clicked() {
                self.confirm = None;
                self.load(e, cuts);
            }
            if ui.button("Cancel").clicked() {
                self.confirm = None;
            }
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const GET: &[u8] = include_bytes!("../../../testdata/recall_get.raw");

    fn dir(tag: &str) -> PathBuf {
        let d = std::env::temp_dir().join(format!("dn2app-snap-{tag}-{}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(&d).unwrap();
        d
    }

    #[test]
    fn the_list_is_newest_first_and_skips_other_files() {
        let d = dir("list");
        for n in ["1000-NEW_PROJECT.dn2r", "3000-before-recall-LIVE_SET.dn2r", "2000-A.dn2r.part", "notes.txt", "x-A.dn2r"] {
            std::fs::write(d.join(n), b"").unwrap();
        }
        let names: Vec<_> = list(&d).into_iter().map(|e| (e.at, e.name)).collect();
        assert_eq!(names, [(3000, "LIVE SET  (before a load)".to_string()), (1000, "NEW PROJECT".to_string())]);
        assert_eq!((age(59_000), age(60_000), age(7_300_000), age(90_000_000)), ("just now".into(), "1 minute ago".into(), "2 hours ago".into(), "1 day ago".into()));
        let _ = std::fs::remove_dir_all(d);
    }

    #[test]
    fn a_copy_is_kept_and_a_load_that_would_cut_asks_again() {
        let d = dir("news");
        let mut s = Snapshots::in_dir(d.join("kept"));
        let copy = d.join("copy");
        std::fs::write(&copy, obclient::recall::Project::from_wire(GET).unwrap().inner()).unwrap();
        s.busy = true;
        assert!(!s.on_news(true, News::Copying) && s.busy);
        assert!(!s.on_news(true, News::Copied { file: copy }) && !s.busy);
        assert_eq!(s.entries.len(), 1, "{}", s.line);
        assert_eq!(s.entries[0].name, "NEW PROJECT");
        (s.busy, s.loading) = (true, Some(s.entries[0].clone()));
        s.on_news(true, News::WouldCut);
        assert!(matches!(&s.confirm, Some((_, true))) && !s.busy);
        assert!(s.on_news(false, News::Loaded { same: true, snapshot: Some("/x".into()), missing: None }), "the plugin loaded a song: read the DN2 again");
        let _ = std::fs::remove_dir_all(d);
    }

    #[test]
    fn the_window_draws_the_list_and_the_question() {
        let d = dir("draw");
        std::fs::write(d.join("1000-NEW_PROJECT.dn2r"), b"").unwrap();
        let mut s = Snapshots::in_dir(d.clone());
        s.entries = list(&d);
        s.open = true;
        let draw = |s: &mut Snapshots| {
            let mut h = egui_kittest::Harness::new_ui(|ui| s.body(ui));
            h.run();
            format!("{:?}", h.root())
        };
        assert!(draw(&mut s).contains("NEW PROJECT"));
        s.confirm = Some((s.entries[0].clone(), true));
        let q = draw(&mut s);
        assert!(q.contains("Load it") && q.contains("NEW slot"), "{q}");
        let _ = std::fs::remove_dir_all(d);
    }
}
