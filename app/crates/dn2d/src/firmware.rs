// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! What dn2d asks the firmware about a recall, over its SysEx channel on USB MIDI (`wishmidi::recall`): which firmware it
//! is, does it take its own data back with a project, and how does the recall stand? All only read. No answer (stock, the
//! MIDI port taken by another program on Windows) = it does not take it.

use std::sync::mpsc::{channel, Receiver, Sender, TryRecvError};
use wishmidi::recall::{build_info, recall_status, BuildInfo, RecallStatus};
use wishmidi::{Seq, WishesLink};

/// Which firmware runs on the DN2, told as dn2ui tells it (`wedit_io.rs`): HELLO answered = Wishes; HELLO refused
/// (status 2: stock under Multitone stage 1) or not answered (stock alone) = stock.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum Kind {
    /// Not asked, or the port could not be used.
    #[default]
    Unknown,
    Stock,
    Wishes { version: Option<String> },
}

#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct Told {
    pub takes_trailers: bool,
    pub status: Option<RecallStatus>,
    pub kind: Kind,
}

/// Never blocks: `ask`, then `told` until it has the answer.
pub trait Firmware: Send {
    /// Does nothing while an answer is awaited.
    fn ask(&mut self);
    fn told(&mut self) -> Option<Told>;
    /// No more questions for now: the port is let go.
    fn done(&mut self);
}

#[derive(Default)]
pub struct MidiFirmware {
    worker: Option<(Sender<()>, Receiver<Told>)>,
    waiting: bool,
}

/// The port, whether the DN2 behind it takes trailers and its firmware (asked once).
type Known = Option<(WishesLink, bool, Kind)>;

/// BUILDINFO's bit 15 is Wishes 2.0's. Without it HELLO decides (stock under Multitone stage 1 answers BUILDINFO too).
fn kind_of(link: &mut WishesLink, seq: &mut Seq, build: Option<&BuildInfo>) -> Result<Kind, wishmidi::Error> {
    let version = build.and_then(|b| b.version.clone());
    if build.is_some_and(BuildInfo::takes_trailers) {
        return Ok(Kind::Wishes { version });
    }
    match wishmidi::hello(link, seq) {
        Ok(_) => Ok(Kind::Wishes { version }),
        Err(wishmidi::Error::Status { .. } | wishmidi::Error::NoAnswer(_)) => Ok(Kind::Stock),
        Err(e) => Err(e),
    }
}

fn ask_now(known: &mut Known, seq: &mut Seq) -> Result<Told, wishmidi::Error> {
    if known.is_none() {
        let mut link = WishesLink::open()?;
        // asked twice: one lost answer must not cut the song's data off
        let build = match build_info(&mut link, seq)? {
            Some(b) => Some(b),
            None => build_info(&mut link, seq)?,
        };
        let kind = kind_of(&mut link, seq, build.as_ref())?;
        crate::hub::log(&format!("recall: the firmware is {kind:?}"));
        *known = Some((link, build.is_some_and(|b| b.takes_trailers()), kind));
    }
    Ok(match known {
        Some((link, true, kind)) => Told { takes_trailers: true, status: recall_status(link, seq)?, kind: kind.clone() },
        Some((_, false, kind)) => Told { kind: kind.clone(), ..Told::default() },
        None => Told::default(),
    })
}

fn work(asked: Receiver<()>, answers: Sender<Told>) {
    let (mut known, mut seq) = (None, Seq::new());
    for () in asked {
        let told = ask_now(&mut known, &mut seq).unwrap_or_else(|e| {
            crate::hub::log(&format!("recall: the firmware was not asked: {e}"));
            known = None;
            Told::default()
        });
        if answers.send(told).is_err() {
            return;
        }
    }
}

impl Firmware for MidiFirmware {
    fn ask(&mut self) {
        if self.waiting {
            return;
        }
        if self.worker.is_none() {
            let (ask, asked) = channel();
            let (answer, answers) = channel();
            match std::thread::Builder::new().name("dn2d-firmware".into()).spawn(move || work(asked, answer)) {
                Ok(_) => self.worker = Some((ask, answers)),
                Err(e) => crate::hub::log(&format!("recall: no thread to ask the firmware: {e}")),
            }
        }
        // without a worker `told` says so at once
        self.waiting = true;
        if let Some((ask, _)) = &self.worker {
            let _ = ask.send(()); // a worker that ended shows in `told`
        }
    }

    fn told(&mut self) -> Option<Told> {
        if !self.waiting {
            return None;
        }
        let got = match self.worker.as_ref().map(|(_, a)| a.try_recv()) {
            Some(Ok(t)) => t,
            Some(Err(TryRecvError::Empty)) => return None,
            Some(Err(TryRecvError::Disconnected)) | None => {
                self.worker = None;
                Told::default()
            }
        };
        self.waiting = false;
        Some(got)
    }

    fn done(&mut self) {
        (self.worker, self.waiting) = (None, false);
    }
}
