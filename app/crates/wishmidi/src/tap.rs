// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2's MIDI port shared with a Launchpad (the `launchpad` crate): the port stays the app's one `WishesLink`
//! (Windows opens a MIDI port once), and the Launchpad sends and hears through it.
//!
//! - Out: only what [`allowed`] lets through: live-control requests numbered in the Launchpad's own range.
//! - In: every SysEx and the transport's real-time bytes (clock, start, continue, stop) go to the listener too.

use crate::frame::{self, EOX, HEADER};
use midir::MidiOutputConnection;
use std::ops::RangeInclusive;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex, MutexGuard, PoisonError, Weak};
use std::time::{Duration, Instant};

/// The request numbers that are the Launchpad's; [`crate::Seq`] never gives one of them, so neither takes the
/// other's reply for its own.
pub const LAUNCHPAD_SEQS: RangeInclusive<u16> = 0x6000..=0x6FFF;
/// The live-control commands a Launchpad sends: LIVE to TRANSPORT (44..=61 without the pushes and the project-wide
/// ones), LOOP, LENGTH, GRID SPEED, STEP NOTES, STEP MUTE, CUE SET. Not ERASE ALL (70), REMOVE FIRMWARE (71), PRESET
/// (72), nor any store command.
pub const LAUNCHPAD_CMDS: [u8; 22] = [44, 45, 46, 48, 49, 50, 51, 53, 54, 55, 56, 57, 58, 59, 60, 61, 68, 69, 73, 74, 75, 76];
/// The pushes live control sends unasked for a Launchpad: the notes (47) and the playheads (79).
const PUSHES: [u8; 2] = [47, 79];

pub type Listener = Box<dyn Fn(&[u8]) + Send>;

fn locked<T>(m: &Mutex<T>) -> MutexGuard<'_, T> {
    m.lock().unwrap_or_else(PoisonError::into_inner)
}

/// An output connection the link and the tap both send through, one whole message at a time.
pub(crate) struct Out(Mutex<MidiOutputConnection>);

impl Out {
    pub(crate) fn new(out: MidiOutputConnection) -> Arc<Self> {
        Arc::new(Self(Mutex::new(out)))
    }

    pub(crate) fn send(&self, bytes: &[u8]) -> Result<(), midir::SendError> {
        locked(&self.0).send(bytes)
    }
}

/// Is this a request a Launchpad may send?
pub fn allowed(msg: &[u8]) -> bool {
    let Some(body) = msg.strip_prefix(&HEADER[..]).and_then(|m| m.strip_suffix(&[EOX])) else { return false };
    let d = frame::unpack7(body);
    d.len() >= 3 && LAUNCHPAD_SEQS.contains(&u16::from_be_bytes([d[0], d[1]])) && LAUNCHPAD_CMDS.contains(&d[2])
}

/// The Launchpad's end of the port. It lives as long as the app; the port behind it comes and goes.
#[derive(Default)]
pub struct Tap {
    /// The app looks for a Launchpad (the plugin and an embedded editor do not).
    wanted: AtomicBool,
    /// When the DN2 was last heard (or listening began).
    heard: Mutex<Option<Instant>>,
    out: Mutex<Weak<Out>>,
    listener: Mutex<Option<Listener>>,
}

impl std::fmt::Debug for Tap {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("Tap").field("open", &self.is_open()).finish_non_exhaustive()
    }
}

impl Tap {
    pub(crate) fn set_out(&self, out: &Arc<Out>) {
        *locked(&self.out) = Arc::downgrade(out);
    }

    pub fn is_open(&self) -> bool {
        locked(&self.out).strong_count() > 0
    }

    /// One whole request; `false`: not sent (no port, not [`allowed`], a dead port).
    pub fn send(&self, msg: &[u8]) -> bool {
        let out = locked(&self.out).upgrade();
        allowed(msg) && out.is_some_and(|o| o.send(msg).is_ok())
    }

    pub fn listen(&self, to: Option<Listener>) {
        *locked(&self.heard) = to.is_some().then(Instant::now);
        *locked(&self.listener) = to;
    }

    pub fn want(&self) {
        self.wanted.store(true, Ordering::Relaxed);
    }

    pub fn wanted(&self) -> bool {
        self.wanted.load(Ordering::Relaxed)
    }

    /// A Launchpad plays and the DN2 has not been heard for `after` (it is asked several times a second): the port may
    /// be dead. True once per `after`.
    pub fn silent(&self, after: Duration) -> bool {
        let mut heard = locked(&self.heard);
        let silent = self.listened() && heard.is_some_and(|at| at.elapsed() >= after);
        if silent {
            *heard = Some(Instant::now());
        }
        silent
    }

    pub fn listened(&self) -> bool {
        locked(&self.listener).is_some()
    }

    /// A whole message from the DN2. `true`: it was for the Launchpad alone.
    pub(crate) fn hear(&self, msg: &[u8]) -> bool {
        if !matches!(msg.first(), Some(0xF0 | 0xF8 | 0xFA | 0xFB | 0xFC)) {
            return false;
        }
        let listener = locked(&self.listener);
        let Some(to) = listener.as_ref() else { return false };
        to(msg);
        *locked(&self.heard) = Some(Instant::now());
        frame::decode_reply(msg).is_some_and(|r| PUSHES.contains(&r.cmd) || LAUNCHPAD_SEQS.contains(&r.seq))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::frame::{encode, pack7};

    fn reply(seq: u16, cmd: u8) -> Vec<u8> {
        let [h, l] = seq.to_be_bytes();
        let mut m = HEADER.to_vec();
        m.extend(pack7(&[h, l, cmd | 0x80, 0]));
        m.push(EOX);
        m
    }

    #[test]
    fn the_listener_hears_sysex_and_transport_and_keeps_its_own_replies_from_the_app() {
        let tap = Tap::default();
        assert!(!tap.hear(&reply(0x6001, 44)), "nobody listens: the app's");
        let got = Arc::new(Mutex::new(0));
        let n = Arc::clone(&got);
        tap.listen(Some(Box::new(move |_| *locked(&n) += 1)));
        assert!(tap.hear(&reply(0x6001, 44)) && tap.hear(&reply(3, 47)) && tap.hear(&reply(3, 79)));
        assert!(!tap.hear(&reply(0x7A01, 44)), "the app's reply stays the app's");
        assert!(!tap.hear(&reply(5, 91)), "the notice 91 too");
        assert!(!tap.hear(&[0xF8]));
        assert_eq!(*locked(&got), 6);
        tap.hear(&[0x90, 60, 100]);
        assert_eq!(*locked(&got), 6, "notes and CCs are not heard");
    }

    #[test]
    fn silence_is_told_only_while_a_launchpad_listens() {
        let tap = Tap::default();
        assert!(!tap.silent(Duration::ZERO));
        tap.listen(Some(Box::new(|_| {})));
        assert!(tap.silent(Duration::ZERO) && !tap.silent(Duration::from_secs(60)));
        tap.listen(None);
        assert!(!tap.silent(Duration::ZERO));
    }

    #[test]
    fn without_a_port_nothing_is_sent() {
        let tap = Tap::default();
        assert!(!tap.is_open() && !tap.send(&encode(0x6000, 44, &[0])));
    }

    #[test]
    fn the_apps_own_numbers_skip_the_launchpads() {
        let mut s = crate::Seq::new();
        for _ in 0..0x9000 {
            assert!(!LAUNCHPAD_SEQS.contains(&s.next()));
        }
    }
}
