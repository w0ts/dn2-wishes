// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The only place the GUI touches MIDI: one worker thread owning the DN2's MIDI port pair (wishmidi).
//!
//! - `Cmd::Get`: one record by its link (read-only GET, one at a time: the app sends the next one only after the
//!   answer, `wpoll`). The port is opened on the first request and again after an error.
//! - The USB-mode keeper (`Cmd::Keeper(true)`) can send SWITCH to Overbridge mode and SWITCH BACK when switched off
//!   or on quit. It is off unless the user ticks "Auto-switch USB mode (needs Wishes 2.0)".
//! - The strips' live control (`Cmd::Live`, `livectl`): only wishmidi's `LiveRequest` allow-list (LIVE STATUS / ON
//!   with no push / OFF, MIXER, MUTE SET of the sequencer mute, CUE SET), and only on a SEQ / CUE / cue-knob action or
//!   the read when the link comes up; LIVE OFF on quit when live control is ours.
//! - The preset browser (`Cmd::Preset`, `preset_io`): the +Drive preset bank LISTING (stock's file API, List only)
//!   and 72 PRESET LOAD / KEEP / DISCARD / STATE (a preview on a track; no SAVE), under the same lease.
//! - LAMPS STATUS (`Cmd::Lamps`, `wishmidi::lamps`): which machines the lamps hold and what the DSP has no
//!   room for; read when the link comes up, after a change and every 10 s (`app`).
//! - 53 PLAY (`Cmd::Play`, `play_live`): the computer keyboard's note on / off on the DN2's active track, under the same
//!   lease (stock's [TRIG] key path; the DN2 ends every note PLAY started when live control ends).
//! - Command 90 WISHES EDIT (`Cmd::Wedit`, `wedit_io`): READ a track, SET one item (coalesced), the NOTICES lease.
//! - A Launchpad (`launchpads`, the app only) sends its live-control requests through this port (`Midi::tap`).
//!   Nothing else is ever sent over MIDI from the GUI.

use crate::livectl::{LiveCmd, LiveDriver, LiveView};
use obclient::Link;
use std::sync::mpsc::{channel, Receiver, RecvTimeoutError, Sender};
use std::sync::Arc;
use std::time::{Duration, Instant};
use wishmidi::tap::Tap;
use wishmidi::{exchange_usb_mode_reopening, fetch_record, record, Decoded, Error, LiveWire, Reopen, Seq, UsbModeKeeper, UsbModeRequest, UsbModeWire, Wire, WishesLink};

pub enum Cmd {
    Get(Link),
    Keeper(bool),
    /// What the DN2's lamps hold and what does not fit (read-only; `wishmidi::lamps`).
    Lamps,
    Live(LiveCmd),
    /// The preset browser (`preset_io`): a bank listing (read only) or 72 PRESET under the same live-control lease.
    Preset(crate::preset_io::PresetJob),
    /// Command 90 WISHES EDIT (`wedit_io`): READ, SET (coalesced), the NOTICES lease.
    Wedit(crate::wedit_io::WeditJob),
    /// A note from the computer keyboard (`keynotes`): 53 PLAY on the DN2's active track (`play_live`).
    Play(crate::play_live::PlayCmd),
    Quit,
}

pub enum Evt {
    Fetched(Link, Result<Decoded, String>),
    /// The keeper's state in words, for the settings line.
    Keeper(String),
    /// The lamps' machine types (none: a firmware without lamps).
    /// `None`: this firmware has no lamps (it is not asked again).
    Lamps(Option<wishmidi::lamps::Lamps>),
    /// The DN2's sequencer mutes and cue as live control last saw them.
    Live(LiveView),
}

pub struct Midi {
    tx: Sender<Cmd>,
    pub rx: Receiver<Evt>,
    /// The UI's side of command 90 (): the latest READs, the pending tickets, the kit poller's hook.
    pub wedit: crate::wedit_io::WeditClient,
    /// The Launchpad's end of the port.
    pub tap: Arc<Tap>,
    /// The worker, joined on drop so that its SWITCH BACK (bounded to about 5 s) finishes before the app exits.
    worker: Option<std::thread::JoinHandle<()>>,
}

impl Midi {
    pub fn start(ctx: egui::Context) -> Midi {
        let (tx, wrx) = channel::<Cmd>();
        let (wtx, rx) = channel::<Evt>();
        let wedit = crate::wedit_io::WeditClient::new();
        let wedit_worker = crate::wedit_io::WeditWorker::new(&wedit);
        let tap = Arc::<Tap>::default();
        let port = Arc::clone(&tap);
        let worker = std::thread::spawn(move || worker(wrx, wtx, ctx, wedit_worker, &port));
        Midi { tx, rx, wedit, tap, worker: Some(worker) }
    }

    /// No MIDI at all: nothing is opened and what is sent goes nowhere (`App::offline`).
    pub fn off() -> Midi {
        Midi { tx: channel().0, rx: channel().1, wedit: crate::wedit_io::WeditClient::new(), tap: Arc::default(), worker: None }
    }

    pub fn send(&self, c: Cmd) {
        let _ = self.tx.send(c);
    }
}

impl Drop for Midi {
    fn drop(&mut self) {
        let _ = self.tx.send(Cmd::Quit);
        if let Some(w) = self.worker.take() {
            if w.join().is_err() {
                eprintln!("midi: the MIDI worker panicked while quitting (the USB mode may not have been switched back)");
            }
        }
    }
}

/// GET one record over any wire (the real port, or a simulated unit in the tests).
pub fn get_record<W: Wire>(w: &mut W, seq: &mut Seq, link: &Link) -> Result<Decoded, String> {
    match fetch_record(w, seq, link) {
        Ok(rec) => Ok(record::decode(*link, &rec)),
        Err(wishmidi::Error::NotHere) => Err("the DN2 has no such record (no sound in RAM, no +Drive cell)".to_string()),
        Err(e) => Err(e.to_string()),
    }
}

/// One step of the keeper over any wire: what is due, sent, answered. Pure of threads; `None` wire = not open.
pub struct KeeperDriver {
    keeper: UsbModeKeeper,
    started: bool,
    /// The DN2's port is gone (the keeper was told); `port_up` tells it when it is back.
    down: bool,
}

impl KeeperDriver {
    pub fn new(now: Instant) -> Self {
        KeeperDriver { keeper: UsbModeKeeper::new(Default::default(), now), started: false, down: false }
    }

    pub fn message(&self) -> String {
        self.keeper.message()
    }

    pub fn is_done(&self) -> bool {
        self.keeper.is_done()
    }

    pub fn quit(&mut self, now: Instant) -> Option<UsbModeRequest> {
        self.keeper.quit(now)
    }

    pub fn first(&mut self, now: Instant) -> Option<UsbModeRequest> {
        if self.started {
            return None;
        }
        self.started = true;
        self.keeper.start(now)
    }

    pub fn tick(&mut self, now: Instant) -> Option<UsbModeRequest> {
        self.keeper.tick(now)
    }

    /// The port vanished (no port with the unit's name): tell the keeper once. It then sends nothing until `port_up`.
    pub fn port_down(&mut self, now: Instant) {
        if !self.down {
            self.down = true;
            let _ = self.keeper.on_port_gone(now);
        }
    }

    /// The port is there again: the keeper's next request (a READ), once per outage.
    pub fn port_up(&mut self, now: Instant) -> Option<UsbModeRequest> {
        if !self.down {
            return None;
        }
        self.down = false;
        self.keeper.on_port_back(now)
    }

    /// Send `req` and everything the keeper asks next, until it has nothing more to send. Every request goes through
    /// the reopening path (the port is made current first; a READ with no answer reopens it and asks once more), so
    /// the DN2's USB re-enumeration, which renames its port, never leaves this long-running worker on a dead handle.
    pub fn run<W: UsbModeWire + Reopen>(&mut self, w: &mut W, mut req: Option<UsbModeRequest>, now: Instant) -> Result<(), String> {
        let mut guard = 0;
        while let Some(r) = req.take() {
            guard += 1;
            if guard > 8 {
                break;
            }
            let reply = match exchange_usb_mode_reopening(w, &r) {
                Ok(reply) => reply,
                Err(Error::NoPort { .. }) => {
                    self.port_down(now);
                    return Ok(());
                }
                Err(e) => return Err(e.to_string()),
            };
            req = match reply {
                Some(rep) => self.keeper.on_frame_reply(now, &rep),
                None => self.keeper.on_timeout(now),
            };
        }
        Ok(())
    }
}

/// A Launchpad plays and the DN2 was not heard for this long: the port is looked at again.
const LAUNCHPAD_SILENCE: Duration = Duration::from_secs(5);

/// The port as the Launchpad needs it: shared with it after every open, and opened again when it went dead under it
/// (the DN2 re-enumerates with each USB mode).
fn serve_launchpad(link: &mut Option<WishesLink>, tap: &Arc<Tap>) {
    if !tap.wanted() {
        return;
    }
    // a Launchpad plugged in later shows only once this thread (the first with a MIDI client) takes the news
    wishmidi::platform::deliver_setup_changes();
    if tap.silent(LAUNCHPAD_SILENCE) && open(link).and_then(|l| l.ensure_current()).is_err() {
        *link = None;
    }
    if let Some(l) = link {
        l.share(tap);
    }
}

fn worker(rx: Receiver<Cmd>, tx: Sender<Evt>, ctx: egui::Context, mut wedit: crate::wedit_io::WeditWorker, tap: &Arc<Tap>) {
    let mut link: Option<WishesLink> = None;
    let mut seq = Seq::new();
    let mut keeper: Option<KeeperDriver> = None;
    let mut last_msg = String::new();
    let mut live = LiveDriver::new();
    let mut player = crate::play_live::Player::default();
    let mut last_live = LiveView::default();
    let mut presets = crate::preset_io::PresetWorker::new();
    loop {
        match rx.recv_timeout(wedit.next_wait().min(Duration::from_millis(250))) {
            Ok(Cmd::Quit) | Err(RecvTimeoutError::Disconnected) => {
                wedit.shutdown(&mut link);
                if let Some(l) = link.as_mut() {
                    live.off(l);
                }
                if let (Some(k), Some(l)) = (keeper.as_mut(), link.as_mut()) {
                    let now = Instant::now();
                    let req = k.quit(now);
                    let _ = k.run(l, req, now);
                    let end = Instant::now() + Duration::from_secs(5);
                    while !k.is_done() && Instant::now() < end {
                        std::thread::sleep(Duration::from_millis(100));
                        let now = Instant::now();
                        let req = k.tick(now);
                        if k.run(l, req, now).is_err() {
                            break;
                        }
                    }
                }
                return;
            }
            Ok(Cmd::Get(l)) => {
                let result = open(&mut link).map_err(|e| e.to_string()).and_then(|w| get_record(w, &mut seq, &l));
                if result.is_err() {
                    link = None;
                }
                let _ = tx.send(Evt::Fetched(l, result));
                ctx.request_repaint();
            }
            Ok(Cmd::Keeper(on)) => {
                if on && keeper.is_none() {
                    keeper = Some(KeeperDriver::new(Instant::now()));
                } else if !on {
                    if let (Some(k), Some(l)) = (keeper.as_mut(), link.as_mut()) {
                        let now = Instant::now();
                        let req = k.quit(now);
                        let _ = k.run(l, req, now);
                    }
                    keeper = None;
                }
            }
            Ok(Cmd::Lamps) => {
                let got = open(&mut link).map_err(|e| e.to_string()).and_then(|w| wishmidi::lamps::read(w, &mut seq).map_err(|e| e.to_string()));
                match got {
                    Ok(got) => {
                        let _ = tx.send(Evt::Lamps(got));
                        ctx.request_repaint();
                    }
                    Err(e) => {
                        eprintln!("the DN2's lamps were not read: {e}");
                        link = None;
                    }
                }
            }
            Ok(Cmd::Live(c)) => match open(&mut link) {
                Ok(w) => {
                    live.handle(w, c, Instant::now());
                    // a port gone dead after the DN2's re-enumeration: opened afresh at the next request
                    if live.view().msg.contains("no answer") || live.view().msg.contains("MIDI:") {
                        link = None;
                    }
                }
                Err(e) => {
                    live.forget();
                    live.handle(&mut NoWire(e.to_string()), c, Instant::now());
                    link = None;
                }
            },
            Ok(Cmd::Preset(job)) => presets.handle(&mut link, &mut live, job, &ctx),
            Ok(Cmd::Wedit(job)) => wedit.handle(&mut link, job, &ctx),
            Ok(Cmd::Play(p)) => match open(&mut link) {
                Ok(w) => {
                    if let Err(e) = player.handle(w, &mut live, p, Instant::now()) {
                        eprintln!("keyboard note {p:?}: {e}");
                        if e.contains("no answer") || e.contains("MIDI") {
                            link = None;
                        }
                    }
                }
                Err(e) => {
                    eprintln!("keyboard note {p:?}: {e}");
                    link = None;
                }
            },
            Err(RecvTimeoutError::Timeout) => {}
        }
        presets.tick(&mut link, &mut live, &ctx);
        wedit.tick(&mut link, &ctx);
        serve_launchpad(&mut link, tap);
        if live.is_on() {
            if let Some(l) = link.as_mut() {
                live.tick(l, Instant::now());
            }
        }
        if live.view() != &last_live {
            last_live = live.view().clone();
            let _ = tx.send(Evt::Live(last_live.clone()));
            ctx.request_repaint();
        }
        if let Some(k) = keeper.as_mut() {
            let now = Instant::now();
            let r = match open(&mut link) {
                Ok(w) => {
                    let req = k.port_up(now).or_else(|| k.first(now)).or_else(|| k.tick(now));
                    k.run(w, req, now)
                }
                Err(Error::NoPort { .. }) => {
                    k.port_down(now);
                    Ok(())
                }
                Err(e) => Err(e.to_string()),
            };
            if r.is_err() {
                link = None;
            }
            let msg = match r {
                Err(e) => format!("USB MODE: {e}"),
                Ok(()) => k.message(),
            };
            if msg != last_msg {
                last_msg = msg.clone();
                let _ = tx.send(Evt::Keeper(msg));
                ctx.request_repaint();
            }
        }
    }
}

/// The port could not be opened: every live request fails with this reason (nothing is sent).
struct NoWire(String);

impl LiveWire for NoWire {
    fn exchange_live(&mut self, _req: &wishmidi::LiveRequest) -> Result<Option<wishmidi::frame::Reply>, Error> {
        Err(Error::Midi(self.0.clone()))
    }
}

fn open(link: &mut Option<WishesLink>) -> Result<&mut WishesLink, Error> {
    if link.is_none() {
        *link = Some(WishesLink::open()?);
    }
    link.as_mut().ok_or_else(|| Error::Midi("no MIDI port".to_string()))
}

#[cfg(test)]
mod tests {
    use super::*;
    use wishmidi::frame::Reply;
    use wishmidi::{Error, KeeperState, Request};

    /// A wire that never answers (stock firmware).
    struct Silent {
        sent: usize,
    }

    impl UsbModeWire for Silent {
        fn exchange_usb_mode(&mut self, _r: &UsbModeRequest) -> Result<Option<Reply>, Error> {
            self.sent += 1;
            Ok(None)
        }
    }

    impl Reopen for Silent {
        fn reopen(&mut self) -> Result<(), Error> {
            Ok(())
        }
        fn ensure_current(&mut self) -> Result<bool, Error> {
            Ok(false)
        }
    }

    /// The old handle is dead: it answers only after `reopen`; `gone` = no port with the unit's name at all.
    struct Stale {
        reopened: bool,
        reopens: u32,
        gone: bool,
        asked: Vec<u8>,
    }

    impl UsbModeWire for Stale {
        fn exchange_usb_mode(&mut self, r: &UsbModeRequest) -> Result<Option<Reply>, Error> {
            self.asked.push(r.op());
            // not a decodable USB MODE answer: the wire counts it as answered, the keeper ignores it
            Ok(self.reopened.then(|| Reply { seq: r.seq(), cmd: 0x57, status: 0, data: vec![] }))
        }
    }

    impl Reopen for Stale {
        fn reopen(&mut self) -> Result<(), Error> {
            self.reopens += 1;
            self.reopened = true;
            Ok(())
        }
        fn ensure_current(&mut self) -> Result<bool, Error> {
            if self.gone {
                return Err(Error::NoPort { want: "Elektron Digitone II".into(), outputs: vec![], inputs: vec![] });
            }
            Ok(false)
        }
    }

    #[test]
    fn a_read_on_a_dead_handle_reopens_and_is_not_taken_for_stock_firmware() {
        let now = Instant::now();
        let mut d = KeeperDriver::new(now);
        let mut w = Stale { reopened: false, reopens: 0, gone: false, asked: vec![] };
        let first = d.first(now);
        d.run(&mut w, first, now).unwrap();
        assert_eq!((w.reopens, w.asked.len()), (1, 2), "reopened once, the READ asked again");
        assert_ne!(d.keeper.state(), &KeeperState::NotSupported { no_answer: true });
    }

    #[test]
    fn a_vanished_port_tells_the_keeper_once_and_it_reads_again_when_the_port_is_back() {
        let now = Instant::now();
        let mut d = KeeperDriver::new(now);
        let mut w = Stale { reopened: true, reopens: 0, gone: true, asked: vec![] };
        let first = d.first(now);
        d.run(&mut w, first, now).unwrap();
        assert!(w.asked.is_empty(), "nothing is sent to a port that is not there");
        assert!(d.port_up(now).is_some(), "the port is back: one READ");
        assert!(d.port_up(now).is_none(), "once per outage");
    }

    impl Wire for Silent {
        fn exchange(&mut self, _r: &Request) -> Result<Option<Reply>, Error> {
            Ok(None)
        }
        fn pause(&mut self, _d: Duration) {}
    }

    #[test]
    fn a_unit_that_does_not_answer_is_not_supported_after_the_read_and_one_retry() {
        let now = Instant::now();
        let mut d = KeeperDriver::new(now);
        let mut w = Silent { sent: 0 };
        let first = d.first(now);
        d.run(&mut w, first, now).unwrap();
        assert_eq!(w.sent, 2, "the READ, then once more after the reopen");
        assert_eq!(d.keeper.state(), &KeeperState::NotSupported { no_answer: true });
        assert!(d.message().contains("Wishes 2.0"));
        assert!(d.first(now).is_none(), "started once");
    }

    #[test]
    fn a_record_that_does_not_answer_is_an_error_not_a_hang() {
        let l = Link { version: 1, h0: 1, h1: 2, len: 16 };
        let r = get_record(&mut Silent { sent: 0 }, &mut Seq::new(), &l);
        assert!(r.is_err());
    }
}
