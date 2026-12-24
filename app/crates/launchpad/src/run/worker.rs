// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Launchpad thread: while a box that runs Wishes is there, it looks
//! for a Launchpad every two seconds; once one is there it runs the
//! Launchpad's pages against the box (`crate::host::Host`), sending to the Launchpad and to the box's MIDI port as soon as
//! something comes in or falls due. What the Launchpad asks of the deck's
//! play goes back to the app (`Session`).

use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender};
use std::sync::{Arc, Mutex, PoisonError};
use std::time::{Duration, Instant};

use crate::host::{Facts, Host, Out, Session};
use crate::lpx::Model;
use crate::prefs::Prefs;

pub use crate::host::PadPort;

use super::Line;

/// How often the thread looks for a Launchpad, and whether its ports are
/// still listed.
const LOOK_EVERY: Duration = Duration::from_secs(2);
/// The longest the thread sleeps while a Launchpad runs.
const LONGEST_SLEEP: Duration = Duration::from_millis(100);

/// What reaches the thread.
#[derive(Debug)]
pub enum Event {
    /// A message from the Launchpad.
    Pad(Vec<u8>),
    /// A message from the box.
    Dn2(Vec<u8>),
    /// The deck's play, the clock and Link, as they stand.
    Facts(Facts),
    /// The ports a DJ controller of the person's uses.
    Taken(Vec<String>),
    /// Leave: the Launchpad back to its own mode, live control given back.
    Quit,
}

/// An open Launchpad.
pub trait Pad: Send + std::fmt::Debug {
    /// Sends one whole message; `false` when it could not go.
    fn send(&mut self, port: PadPort, bytes: &[u8]) -> bool;
}

/// How the thread finds and opens a Launchpad (the tests' stands in).
pub trait Opener: Send {
    /// A Launchpad among the ports, none of `taken`, opened; its messages
    /// go to `events`. The name is the port its lights go to.
    fn open(
        &mut self,
        taken: &[String],
        events: &Sender<Event>,
    ) -> Option<(&'static Model, String, Box<dyn Pad>)>;
    /// Whether the port named so is still listed.
    fn still_there(&mut self, name: &str) -> bool;
}

/// A Launchpad running against the box.
struct Running {
    pad: Box<dyn Pad>,
    name: String,
    host: Host,
}

/// The thread's state.
pub struct Worker {
    line: Arc<dyn Line>,
    opener: Box<dyn Opener>,
    events: Sender<Event>,
    sessions: Sender<Session>,
    prefs: Arc<Mutex<Prefs>>,
    running: Option<Running>,
    facts: Facts,
    taken: Vec<String>,
    /// No deck: the box's own transport is started, stopped and shown.
    dn2_leads: bool,
    /// Another program has the Launchpad now (`Launchpads::leave_while`).
    leave_while: fn() -> bool,
    start: Instant,
    looked: Option<Instant>,
}

impl Worker {
    pub fn new(
        line: Arc<dyn Line>,
        opener: Box<dyn Opener>,
        events: Sender<Event>,
        sessions: Sender<Session>,
        prefs: Arc<Mutex<Prefs>>,
        taken: Vec<String>,
        dn2_leads: bool,
        leave_while: fn() -> bool,
    ) -> Self {
        Self {
            line,
            opener,
            events,
            sessions,
            prefs,
            running: None,
            facts: Facts::default(),
            taken,
            dn2_leads,
            leave_while,
            start: Instant::now(),
            looked: None,
        }
    }

    /// Runs until `Quit` comes or the app's side goes.
    pub fn run(mut self, inbox: &Receiver<Event>) {
        loop {
            let wait = self.wait();
            match inbox.recv_timeout(wait) {
                Ok(Event::Quit) | Err(RecvTimeoutError::Disconnected) => break,
                Ok(event) => self.take(event),
                Err(RecvTimeoutError::Timeout) => {}
            }
            self.look();
            self.pump();
        }
        self.leave();
    }

    fn now_ms(&self) -> u32 {
        // Wrapping milliseconds, as the Launchpad's rules count them.
        let ms = self.start.elapsed().as_millis() & u128::from(u32::MAX);
        u32::try_from(ms).unwrap_or_default()
    }

    fn wait(&self) -> Duration {
        let Some(run) = &self.running else {
            return LOOK_EVERY;
        };
        let ms = run.host.next_wake_ms(self.now_ms());
        Duration::from_millis(u64::from(ms)).min(LONGEST_SLEEP)
    }

    fn take(&mut self, event: Event) {
        let now = self.now_ms();
        match event {
            Event::Pad(msg) => {
                if let Some(run) = &mut self.running {
                    run.host.from_pad(&msg, now);
                }
            }
            Event::Dn2(msg) => {
                if let Some(run) = &mut self.running {
                    run.host.from_dn2(&msg, now);
                }
            }
            Event::Facts(facts) => {
                self.facts = facts;
                if let Some(run) = &mut self.running {
                    run.host.facts(facts);
                }
            }
            Event::Taken(taken) => self.taken = taken,
            Event::Quit => {}
        }
    }

    /// Every two seconds: a Launchpad that went is let go, one that came is
    /// opened.
    fn look(&mut self) {
        if self.looked.is_some_and(|at| at.elapsed() < LOOK_EVERY) {
            return;
        }
        self.looked = Some(Instant::now());
        if (self.leave_while)() {
            self.leave();
            return;
        }
        if let Some(run) = &self.running {
            let name = run.name.clone();
            if !self.opener.still_there(&name) || self.taken.contains(&name) {
                log::info!("Launchpad: {name} went");
                self.leave();
            }
            return;
        }
        let Some((model, name, pad)) = self.opener.open(&self.taken, &self.events) else {
            return;
        };
        let prefs = *self.prefs.lock().unwrap_or_else(PoisonError::into_inner);
        let mut host = Host::new(model, prefs);
        if self.dn2_leads {
            host = host.dn2_leads();
        }
        host.facts(self.facts);
        let events = self.events.clone();
        self.line.listen(Some(Box::new(move |m| {
            drop(events.send(Event::Dn2(m.to_vec())));
        })));
        self.running = Some(Running { pad, name, host });
    }

    fn pump(&mut self) {
        let now = self.now_ms();
        let Some(run) = &mut self.running else {
            return;
        };
        let out = run.host.pump(now);
        *self.prefs.lock().unwrap_or_else(PoisonError::into_inner) = run.host.prefs();
        self.deliver(&out);
    }

    /// The Launchpad let go: its notes end, live control is given back,
    /// the Launchpad goes back to its own mode.
    fn leave(&mut self) {
        let now = self.now_ms();
        let Some(run) = &mut self.running else {
            return;
        };
        let out = run.host.end(now);
        self.deliver(&out);
        self.line.listen(None);
        self.running = None;
    }

    fn deliver(&mut self, out: &Out) {
        for msg in &out.dn2 {
            self.line.send(msg);
        }
        if let Some(run) = &mut self.running {
            for (port, msg) in &out.pad {
                run.pad.send(*port, msg);
            }
        }
        if let Some(session) = out.session
            && self.sessions.send(session).is_err()
        {
            log::debug!("Launchpad: the app went before its play");
        }
    }
}
