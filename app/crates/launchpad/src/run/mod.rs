// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! A Launchpad drives a box that runs Wishes, by itself: no setting,
//! nothing on screen. It runs while the app has such a box's MIDI port
//! (`Line`) and a Launchpad is plugged in that nothing else of the app's
//! uses; it stops when either goes. Its pads play and edit the box over the
//! box's own MIDI port; its start and stop come out as `Session`s for the
//! app's play button, or, where the app has none (`dn2_leads`), start and
//! stop the box itself.

#[cfg(any(target_os = "macos", windows))]
mod midi;
pub mod ports;
pub mod worker;

#[cfg(test)]
mod tests;

use std::sync::mpsc::{Receiver, Sender, channel};
use std::sync::{Arc, Mutex, PoisonError};
use std::time::{Duration, Instant};

use crate::host::{Facts, Session};
use crate::prefs::Prefs;
use worker::{Event, Opener, Worker};

/// Who hears the box's messages.
pub type Listener = Box<dyn Fn(&[u8]) + Send>;

/// The box's MIDI port, shared with the app that opened it.
pub trait Line: Send + Sync + std::fmt::Debug {
    /// Sends one whole message now; `false` when the port is not open.
    fn send(&self, bytes: &[u8]) -> bool;
    /// Every `SysEx` and transport real-time byte the box sends from now on
    /// goes to `to` (`None`: nobody listens any more). `to` runs on the
    /// port's own thread.
    fn listen(&self, to: Option<Listener>);
}

/// Makes the opener a new Launchpad thread looks with.
pub type MakeOpener = Arc<dyn Fn() -> Option<Box<dyn Opener>> + Send + Sync>;

/// How long the quit waits for the Launchpad to leave: it sends a few
/// messages, done in a few milliseconds.
const QUIT_WAIT: Duration = Duration::from_millis(500);

/// The Launchpad thread, while one runs.
struct Thread {
    line: Arc<dyn Line>,
    events: Sender<Event>,
    sessions: Receiver<Session>,
    facts: Option<Facts>,
    taken: Vec<String>,
    handle: std::thread::JoinHandle<()>,
}

/// The Launchpad side of an app.
pub struct Launchpads {
    thread: Option<Thread>,
    /// The Launchpad's pages' settings, kept while the app runs.
    prefs: Arc<Mutex<Prefs>>,
    opener: MakeOpener,
    dn2_leads: bool,
    leave_while: fn() -> bool,
}

impl std::fmt::Debug for Launchpads {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Launchpads")
            .field("runs", &self.runs())
            .finish_non_exhaustive()
    }
}

impl Default for Launchpads {
    /// Launchpads on the system's MIDI ports (macOS and Windows).
    fn default() -> Self {
        #[cfg(any(target_os = "macos", windows))]
        let opener: MakeOpener = Arc::new(|| Some(Box::new(midi::System) as Box<dyn Opener>));
        #[cfg(not(any(target_os = "macos", windows)))]
        let opener: MakeOpener = Arc::new(|| None);
        Self::with_opener(opener)
    }
}

impl Launchpads {
    /// Launchpads found by `opener` (the tests' stand-ins).
    pub fn with_opener(opener: MakeOpener) -> Self {
        Self {
            thread: None,
            prefs: Arc::default(),
            opener,
            dn2_leads: false,
            leave_while: || false,
        }
    }

    /// Never looks at a MIDI port.
    pub fn detached() -> Self {
        Self::with_opener(Arc::new(|| None))
    }

    /// For an app without a play button for the box.
    #[must_use]
    pub fn dn2_leads(mut self) -> Self {
        self.dn2_leads = true;
        self
    }

    /// The Launchpad is let go, and not looked for, while `other` says so
    /// (asked every two seconds, on the Launchpad's thread).
    #[must_use]
    pub fn leave_while(mut self, other: fn() -> bool) -> Self {
        self.leave_while = other;
        self
    }

    /// The Launchpad pages' settings as saved (`Prefs::to_bytes`).
    pub fn prefs_bytes(&self) -> Vec<u8> {
        self.prefs
            .lock()
            .unwrap_or_else(PoisonError::into_inner)
            .to_bytes()
    }

    /// Takes the settings saved in `bytes` (anything unreadable: the
    /// defaults, field by field).
    pub fn load_prefs(&mut self, bytes: &[u8]) {
        *self.prefs.lock().unwrap_or_else(PoisonError::into_inner) = Prefs::from_bytes(bytes);
    }

    /// A Launchpad thread runs (a Launchpad may not be there yet).
    pub fn runs(&self) -> bool {
        self.thread.is_some()
    }

    /// Once a frame: the port of the box that runs Wishes (`None`: none),
    /// the app's play, clock and Link (`facts`) and the MIDI ports the app
    /// uses for something else (`taken`). Gives the starts and stops the
    /// Launchpad asked of the app.
    pub fn tick(
        &mut self,
        line: Option<Arc<dyn Line>>,
        facts: Facts,
        taken: &[String],
    ) -> Vec<Session> {
        let same = match (&self.thread, &line) {
            (Some(t), Some(line)) => Arc::ptr_eq(&t.line, line),
            (None, None) => true,
            _ => false,
        };
        if !same {
            self.stop();
            if let Some(line) = line {
                self.start(line, taken);
            }
        }
        let Some(thread) = &mut self.thread else {
            return Vec::new();
        };
        if thread.facts != Some(facts) {
            thread.facts = Some(facts);
            drop(thread.events.send(Event::Facts(facts)));
        }
        if thread.taken != taken {
            thread.taken = taken.to_vec();
            drop(thread.events.send(Event::Taken(taken.to_vec())));
        }
        thread.sessions.try_iter().collect()
    }

    fn start(&mut self, line: Arc<dyn Line>, taken: &[String]) {
        let Some(opener) = (self.opener)() else {
            return;
        };
        let (events, inbox) = channel();
        let (sessions_tx, sessions) = channel();
        let worker = Worker::new(
            Arc::clone(&line),
            opener,
            events.clone(),
            sessions_tx,
            Arc::clone(&self.prefs),
            taken.to_vec(),
            self.dn2_leads,
            self.leave_while,
        );
        let spawned = std::thread::Builder::new()
            .name("launchpad".into())
            .spawn(move || worker.run(&inbox));
        let handle = match spawned {
            Ok(handle) => handle,
            Err(e) => {
                log::warn!("Launchpad: {e}");
                return;
            }
        };
        self.thread = Some(Thread {
            line,
            events,
            sessions,
            facts: None,
            taken: taken.to_vec(),
            handle,
        });
    }

    /// The thread leaves by itself: the Launchpad back to its own mode,
    /// live control given back.
    fn stop(&mut self) {
        if let Some(thread) = self.thread.take() {
            drop(thread.events.send(Event::Quit));
        }
    }

    /// The app quits: the thread leaves (the Launchpad's pads dark, back to
    /// its own mode, live control given back), waited for a moment so the
    /// app does not end before it (the User, 2026-12-23).
    pub fn quit(&mut self) {
        let Some(thread) = self.thread.take() else {
            return;
        };
        drop(thread.events.send(Event::Quit));
        let start = Instant::now();
        while !thread.handle.is_finished() && start.elapsed() < QUIT_WAIT {
            std::thread::sleep(Duration::from_millis(5));
        }
        if !thread.handle.is_finished() {
            log::warn!("Launchpad: still leaving at quit");
        }
    }
}

impl Drop for Launchpads {
    fn drop(&mut self) {
        self.stop();
    }
}
