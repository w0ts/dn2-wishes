// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The thread with a fake Launchpad and a fake port: no MIDI port is opened.

use std::sync::mpsc::Sender;
use std::sync::{Arc, Mutex, PoisonError};
use std::time::{Duration, Instant};

use wishmidi::frame::{EOX, HEADER, encode, pack7, unpack7};

use super::worker::{Event, Opener, Pad};
use super::{Launchpads, Line, Listener};
use crate::host::{Facts, PadPort, Session};
use crate::live::types::{CMD_LIVE, CMD_TRANSPORT, TR_PLAY};
use crate::lpx::Model;

#[derive(Default)]
struct Seen {
    to_pad: Vec<(PadPort, Vec<u8>)>,
    to_dn2: Vec<Vec<u8>>,
    pad_events: Option<Sender<Event>>,
    plugged: bool,
}

type Shared = Arc<Mutex<Seen>>;

fn seen(s: &Shared) -> std::sync::MutexGuard<'_, Seen> {
    s.lock().unwrap_or_else(PoisonError::into_inner)
}

/// A box that answers LIVE and TRANSPORT.
struct FakeLine {
    seen: Shared,
    listener: Mutex<Option<Listener>>,
}

impl std::fmt::Debug for FakeLine {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("FakeLine")
    }
}

impl Line for FakeLine {
    fn send(&self, bytes: &[u8]) -> bool {
        let b = unpack7(&bytes[6..bytes.len() - 1]);
        seen(&self.seen).to_dn2.push(b.clone());
        let data = match (b[2], b.get(3)) {
            (CMD_LIVE, Some(0)) => vec![0u8; 31],
            (CMD_LIVE, _) => vec![],
            (CMD_TRANSPORT, Some(&op)) => vec![if op == 255 { 0 } else { op }],
            _ => return true,
        };
        let mut body = vec![b[0], b[1], b[2] | 0x80, 0];
        body.extend(data);
        let mut msg = HEADER.to_vec();
        msg.extend(pack7(&body));
        msg.push(EOX);
        if let Some(to) = &*self.listener.lock().unwrap_or_else(PoisonError::into_inner) {
            to(&msg);
        }
        true
    }
    fn listen(&self, to: Option<Listener>) {
        *self.listener.lock().unwrap_or_else(PoisonError::into_inner) = to;
    }
}

#[derive(Debug)]
struct FakePad(Shared);

impl std::fmt::Debug for Seen {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("Seen")
    }
}

impl Pad for FakePad {
    fn send(&mut self, port: PadPort, bytes: &[u8]) -> bool {
        seen(&self.0).to_pad.push((port, bytes.to_vec()));
        true
    }
}

struct FakeOpener(Shared);

impl Opener for FakeOpener {
    fn open(
        &mut self,
        taken: &[String],
        events: &Sender<Event>,
    ) -> Option<(&'static Model, String, Box<dyn Pad>)> {
        let mut s = seen(&self.0);
        if !s.plugged || taken.iter().any(|t| t == "LPX MIDI") {
            return None;
        }
        s.pad_events = Some(events.clone());
        let model = crate::lpx::find("LPX MIDI")?;
        Some((model, "LPX MIDI".into(), Box::new(FakePad(Arc::clone(&self.0)))))
    }
    fn still_there(&mut self, _: &str) -> bool {
        seen(&self.0).plugged
    }
}

struct Rig {
    pads: Launchpads,
    seen: Shared,
    line: Arc<FakeLine>,
}

fn rig(dn2_leads: bool) -> Rig {
    let shared = Shared::default();
    seen(&shared).plugged = true;
    let for_opener = Arc::clone(&shared);
    let mut pads = Launchpads::with_opener(Arc::new(move || {
        Some(Box::new(FakeOpener(Arc::clone(&for_opener))) as Box<dyn Opener>)
    }));
    if dn2_leads {
        pads = pads.dn2_leads();
    }
    let line = Arc::new(FakeLine { seen: Arc::clone(&shared), listener: Mutex::new(None) });
    Rig { pads, seen: shared, line }
}

impl Rig {
    fn frame(&mut self, taken: &[String]) -> Vec<Session> {
        let line: Arc<dyn Line> = self.line.clone();
        self.pads.tick(Some(line), Facts::default(), taken)
    }

    fn until(&mut self, what: &str, done: impl Fn(&Seen) -> bool) -> Vec<Session> {
        let (start, mut out) = (Instant::now(), Vec::new());
        while !done(&seen(&self.seen)) {
            assert!(start.elapsed() < Duration::from_secs(5), "never: {what}");
            out.extend(self.frame(&[]));
            std::thread::sleep(Duration::from_millis(5));
        }
        out
    }

    fn press_start_stop(&mut self) {
        self.until("live control on", |s| {
            s.to_dn2.iter().any(|b| b[2..4] == [CMD_LIVE, 1])
        });
        // the transport's probe answered
        std::thread::sleep(Duration::from_millis(250));
        let events = seen(&self.seen).pad_events.clone().expect("opened");
        for v in [127, 0] {
            events.send(Event::Pad(vec![0xB0, 49, v])).expect("the thread runs");
        }
    }
}

fn mode(s: &Seen, on: u8) -> bool {
    s.to_pad
        .iter()
        .any(|(_, m)| m.starts_with(&[0xF0, 0x00, 0x20, 0x29, 0x02, 0x0C, 0x0E, on]))
}

#[test]
fn it_runs_while_the_box_is_there_and_gives_the_launchpad_back() {
    let mut r = rig(false);
    assert!(r.pads.tick(None, Facts::default(), &[]).is_empty() && !r.pads.runs());
    r.until("the programmer mode", |s| mode(s, 1));
    r.pads.tick(None, Facts::default(), &[]);
    assert!(!r.pads.runs());
    let start = Instant::now();
    while !mode(&seen(&r.seen), 0) {
        assert!(start.elapsed() < Duration::from_secs(5), "never back in its own mode");
        std::thread::sleep(Duration::from_millis(5));
    }
}

#[test]
fn without_a_deck_start_goes_to_the_box_and_never_to_the_app() {
    let mut r = rig(true);
    r.press_start_stop();
    let play = |s: &Seen| s.to_dn2.iter().any(|b| b[2..] == [CMD_TRANSPORT, TR_PLAY]);
    assert!(r.until("TRANSPORT PLAY", play).is_empty());
}

#[test]
fn with_a_deck_start_goes_to_the_app_and_never_to_the_box() {
    let mut r = rig(false);
    r.press_start_stop();
    let (start, mut got) = (Instant::now(), Vec::new());
    while got.is_empty() && start.elapsed() < Duration::from_secs(5) {
        got = r.frame(&[]);
        std::thread::sleep(Duration::from_millis(5));
    }
    assert_eq!(got, [Session::Toggle]);
    assert!(!seen(&r.seen).to_dn2.iter().any(|b| b[2] == CMD_TRANSPORT));
}

#[test]
fn a_launchpad_the_app_uses_for_something_else_is_left_alone() {
    let mut r = rig(false);
    r.frame(&["LPX MIDI".into()]);
    std::thread::sleep(Duration::from_millis(200));
    assert!(seen(&r.seen).pad_events.is_none(), "never opened");
}

#[test]
fn it_lets_go_while_another_program_has_the_launchpad_and_comes_back() {
    use std::sync::atomic::{AtomicBool, Ordering};
    static OTHER: AtomicBool = AtomicBool::new(true);
    let mut r = rig(true);
    r.pads = std::mem::replace(&mut r.pads, Launchpads::detached())
        .leave_while(|| OTHER.load(Ordering::Relaxed));
    r.frame(&[]);
    std::thread::sleep(Duration::from_millis(200));
    assert!(seen(&r.seen).pad_events.is_none(), "never opened");
    OTHER.store(false, Ordering::Relaxed);
    r.until("the programmer mode", |s| mode(s, 1));
    OTHER.store(true, Ordering::Relaxed);
    r.until("back in its own mode", |s| mode(s, 0));
}

#[test]
fn quitting_waits_until_the_launchpad_is_back_in_its_own_mode() {
    let mut r = rig(true);
    r.until("the programmer mode", |s| mode(s, 1));
    r.pads.quit();
    assert!(mode(&seen(&r.seen), 0), "no frame needed after it");
}

#[test]
fn the_settings_come_back_and_garbage_is_the_defaults() {
    let mut a = Launchpads::detached();
    let changed = crate::prefs::Prefs { octave: 5, ..Default::default() };
    a.load_prefs(&changed.to_bytes());
    assert_eq!(a.prefs_bytes(), changed.to_bytes());
    a.load_prefs(b"garbage");
    assert_eq!(a.prefs_bytes(), crate::prefs::Prefs::default().to_bytes());
}

/// Every command this crate can send passes the shared port's gate.
#[test]
fn the_ports_gate_takes_the_launchpads_requests_and_nothing_else() {
    use wishmidi::tap::allowed;
    for cmd in crate::live::replies::OURS {
        assert!(allowed(&encode(crate::live::seq::FIRST, cmd, &[0])), "{cmd}");
    }
    assert!(!allowed(&encode(1, CMD_LIVE, &[0])), "the app's own numbers");
    for cmd in [70u8, 71, 72, 84, 87, 92, 93] {
        assert!(!allowed(&encode(crate::live::seq::FIRST, cmd, &[0])), "{cmd}");
    }
    assert!(!allowed(&[0x90, 60, 100]));
}
