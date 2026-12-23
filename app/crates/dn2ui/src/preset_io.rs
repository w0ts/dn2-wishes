// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The preset browser's DN2 I/O, on the app's one MIDI worker (`midi.rs`, `Cmd::Preset`): the port, its single
//! request in flight and the live-control lease stay the worker's. A job carries its answer channel, so nothing in
//! `midi.rs`'s events changes; STATE is polled from the worker's loop (`PresetWorker::tick`).

use crate::livectl::LiveDriver;
use crate::midi::{Cmd, Midi};
use crate::preset_live::{PresetCmd, PresetDriver, PreviewView};

use std::sync::mpsc::Sender;
use std::time::Instant;
use wishmidi::frame::Reply;
use wishmidi::{Error, LiveRequest, LiveWire, PresetBank, WishesLink};

/// The pause between two presets' machine reads (the icons), so the DN2 is never kept busy by them.
const TYPE_GAP: std::time::Duration = std::time::Duration::from_millis(150);

/// What the worker answers.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum PresetEvt {
    /// A bank listed whole, or why not.
    Bank(u8, Result<PresetBank, String>),
    /// A preset's machine type (`None`: the file holds no sound record we know); an `Err` ends the job's batch.
    Type(u8, u16, Result<Option<u8>, String>),
    /// The preview as the DN2 last answered (after every op, and when a poll changed it).
    Preview(PreviewView),
}

/// One request for the worker, with the channel its answers go to.
pub struct PresetJob {
    pub cmd: PresetCmd,
    pub reply: Sender<PresetEvt>,
}

/// Where the browser sends its jobs: the app's MIDI worker (tests record them).
pub trait PresetSink {
    fn send_preset(&self, job: PresetJob);
}

impl PresetSink for Midi {
    fn send_preset(&self, job: PresetJob) {
        self.send(Cmd::Preset(job));
    }
}

/// The worker's side; lives in `midi.rs`'s worker thread.
#[derive(Default)]
pub struct PresetWorker {
    driver: PresetDriver,
    reply: Option<Sender<PresetEvt>>,
    last: PreviewView,
}

impl PresetWorker {
    pub fn new() -> Self {
        Self::default()
    }

    /// One job: a listing (read only) or a PRESET op under the worker's live-control lease.
    pub fn handle(&mut self, link: &mut Option<WishesLink>, live: &mut LiveDriver, job: PresetJob, ctx: &egui::Context) {
        self.reply = Some(job.reply.clone());
        match job.cmd {
            PresetCmd::List { bank } => {
                let r = match open(link) {
                    Ok(w) => self.driver.list(w, bank),
                    Err(e) => Err(format!("DN2: {e}")),
                };
                if r.is_err() {
                    // opened afresh at the next request (a dead handle after the DN2's re-enumeration)
                    *link = None;
                }
                let _ = job.reply.send(PresetEvt::Bank(bank, r));
            }
            PresetCmd::Types { bank, slots } => {
                for slot in slots {
                    let r = match open(link) {
                        Ok(w) => self.driver.machine_of(w, bank, slot),
                        Err(e) => Err(format!("DN2: {e}")),
                    };
                    let failed = r.is_err();
                    let _ = job.reply.send(PresetEvt::Type(bank, slot, r));
                    if failed {
                        *link = None;
                        break;
                    }
                    // a pause between presets: the DN2 reads its +Drive in its own time, not back to back
                    std::thread::sleep(TYPE_GAP);
                }
            }
            cmd => {
                self.run(link, live, |d, w, l, now| d.handle(w, l, cmd, now));
                self.last = self.driver.view().clone();
                let _ = job.reply.send(PresetEvt::Preview(self.last.clone()));
            }
        }
        ctx.request_repaint();
    }

    /// Every worker pass: STATE when due; the browser is told only of a change.
    pub fn tick(&mut self, link: &mut Option<WishesLink>, live: &mut LiveDriver, ctx: &egui::Context) {
        if !self.driver.polling() {
            return;
        }
        self.run(link, live, |d, w, l, now| d.tick(w, l, now));
        if self.driver.view() != &self.last {
            self.last = self.driver.view().clone();
            if let Some(tx) = &self.reply {
                let _ = tx.send(PresetEvt::Preview(self.last.clone()));
            }
            ctx.request_repaint();
        }
    }

    fn run(&mut self, link: &mut Option<WishesLink>, live: &mut LiveDriver, f: impl FnOnce(&mut PresetDriver, &mut Port, &mut LiveDriver, Instant)) {
        let now = Instant::now();
        let opened = open(link);
        let ok = opened.is_ok();
        let mut port = match opened {
            Ok(w) => Port::Open(w),
            Err(e) => Port::Closed(e.to_string()),
        };
        if !ok {
            live.forget();
        }
        f(&mut self.driver, &mut port, live, now);
        let m = &self.driver.view().msg;
        if !ok || m.contains("no answer") || m.contains("MIDI:") {
            // opened afresh at the next request (a dead handle after the DN2's re-enumeration)
            *link = None;
        }
    }
}

/// The port, or why it could not be opened (then every request fails with that reason and nothing is sent).
enum Port<'a> {
    Open(&'a mut WishesLink),
    Closed(String),
}

impl LiveWire for Port<'_> {
    fn exchange_live(&mut self, req: &LiveRequest) -> Result<Option<Reply>, Error> {
        match self {
            Port::Open(l) => l.exchange_live(req),
            Port::Closed(e) => Err(Error::Midi(e.clone())),
        }
    }
}

fn open(link: &mut Option<WishesLink>) -> Result<&mut WishesLink, Error> {
    if link.is_none() {
        *link = Some(WishesLink::open()?);
    }
    link.as_mut().ok_or_else(|| Error::Midi("no MIDI port".to_string()))
}
