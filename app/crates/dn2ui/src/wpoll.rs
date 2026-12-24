// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The poll logic for dn2-wishes' values (FILTER 2, ENV2, LFO 4, routes), pure: no port, no clock of its own.
//!
//! Every 2 s the app asks for the kit again (a cheap Overbridge read, A or B); each sound's 14-byte link names its
//! wishes record by hash. A record is content-addressed, so a hash already fetched is never stale. A link not yet
//! known is queued and fetched over MIDI with wishmidi's read-only GET, ONE request in flight. A failed fetch is
//! tried again after `RETRY` (the next kit read after that time queues it again).

use obclient::Link;
use std::collections::{HashMap, VecDeque};
use std::time::{Duration, Instant};
use wishmidi::Decoded;

pub const POLL_EVERY: Duration = Duration::from_secs(2);
pub const RETRY: Duration = Duration::from_secs(10);

/// A link as a hash key (`Link` has no `Hash`).
pub type Key = (u8, u32, u32, u16);

pub fn key(l: &Link) -> Key {
    (l.version, l.h0, l.h1, l.len)
}

#[derive(Debug, Clone)]
pub enum Fetch {
    /// Queued or in flight.
    Pending,
    Got(Box<Decoded>),
    Failed { why: String, at: Instant },
}

/// What a page shows for one track.
#[derive(Debug, Clone, Copy)]
pub enum View<'a> {
    /// The kit read links no record: stock sound, or never saved with one.
    NoLink,
    Pending(Link),
    Failed(Link, &'a str),
    Got(&'a Decoded),
}

#[derive(Debug)]
pub struct WishState {
    cache: HashMap<Key, Fetch>,
    queue: VecDeque<Link>,
    inflight: Option<Link>,
    last_poll: Option<Instant>,
    /// The user's setting: no MIDI at all while off.
    pub enabled: bool,
}

impl Default for WishState {
    fn default() -> Self {
        WishState { cache: HashMap::new(), queue: VecDeque::new(), inflight: None, last_poll: None, enabled: true }
    }
}

impl WishState {
    /// Time for the next kit read? (marks the poll as taken)
    pub fn poll_due(&mut self, now: Instant) -> bool {
        if !self.enabled {
            return false;
        }
        if self.last_poll.is_none_or(|t| now.duration_since(t) >= POLL_EVERY) {
            self.last_poll = Some(now);
            return true;
        }
        false
    }

    /// A kit read arrived: its links (one per track). Queues every record not yet known (once, even when several
    /// tracks share it) and every failed one whose retry time has come.
    pub fn on_kit(&mut self, links: &[Option<Link>], now: Instant) {
        for l in links.iter().flatten() {
            let k = key(l);
            let again = match self.cache.get(&k) {
                None => true,
                Some(Fetch::Failed { at, .. }) => now.duration_since(*at) >= RETRY,
                Some(_) => false,
            };
            if again {
                self.cache.insert(k, Fetch::Pending);
                self.queue.push_back(*l);
            }
        }
    }

    /// The next record to fetch, only when none is in flight (one request at a time).
    pub fn next_request(&mut self) -> Option<Link> {
        if !self.enabled || self.inflight.is_some() {
            return None;
        }
        let l = self.queue.pop_front()?;
        self.inflight = Some(l);
        Some(l)
    }

    pub fn on_result(&mut self, link: &Link, result: Result<Decoded, String>, now: Instant) {
        if self.inflight.as_ref().map(key) == Some(key(link)) {
            self.inflight = None;
        }
        let f = match result {
            Ok(d) => Fetch::Got(Box::new(d)),
            Err(why) => Fetch::Failed { why, at: now },
        };
        self.cache.insert(key(link), f);
    }

    pub fn view(&self, link: Option<Link>) -> View<'_> {
        let Some(l) = link else { return View::NoLink };
        match self.cache.get(&key(&l)) {
            Some(Fetch::Got(d)) => View::Got(d),
            Some(Fetch::Failed { why, .. }) => View::Failed(l, why),
            _ => View::Pending(l),
        }
    }

    /// For the status line: empty when every record is read; else what is still being read or failed.
    pub fn summary(&self) -> String {
        if !self.enabled {
            return "wishes values: off".into();
        }
        let got = self.cache.values().filter(|f| matches!(f, Fetch::Got(_))).count();
        let waiting = self.queue.len() + usize::from(self.inflight.is_some());
        let failed = self.cache.values().filter(|f| matches!(f, Fetch::Failed { .. })).count();
        let _ = got;
        match (waiting, failed) {
            (0, 0) => String::new(),
            (w, 0) => format!("reading the DN2's values ({w} to go)"),
            (_, f) => format!("{f} of the DN2's values could not be read"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use wishmidi::record;

    fn link(n: u32) -> Link {
        Link { version: 1, h0: n, h1: n + 1, len: 16 }
    }

    fn decoded(l: Link) -> Decoded {
        record::decode(l, &[])
    }

    #[test]
    fn the_kit_is_asked_for_every_two_seconds() {
        let t0 = Instant::now();
        let mut s = WishState::default();
        assert!(s.poll_due(t0));
        assert!(!s.poll_due(t0 + Duration::from_millis(1900)));
        assert!(s.poll_due(t0 + Duration::from_millis(2000)));
        s.enabled = false;
        assert!(!s.poll_due(t0 + Duration::from_secs(60)));
    }

    #[test]
    fn a_hash_is_fetched_once_one_request_in_flight() {
        let t0 = Instant::now();
        let mut s = WishState::default();
        // two tracks share one record, a third has another, a fourth none
        s.on_kit(&[Some(link(1)), Some(link(1)), Some(link(5)), None], t0);
        assert_eq!(s.next_request(), Some(link(1)));
        assert_eq!(s.next_request(), None, "the first request is still in flight");
        s.on_result(&link(1), Ok(decoded(link(1))), t0);
        assert_eq!(s.next_request(), Some(link(5)));
        s.on_result(&link(5), Ok(decoded(link(5))), t0);
        assert_eq!(s.next_request(), None);
        // the same links again (a later poll): nothing new; a changed hash: one new fetch
        s.on_kit(&[Some(link(1)), Some(link(1)), Some(link(5)), None], t0 + POLL_EVERY);
        assert_eq!(s.next_request(), None);
        s.on_kit(&[Some(link(9))], t0 + 2 * POLL_EVERY);
        assert_eq!(s.next_request(), Some(link(9)));
    }

    #[test]
    fn views_follow_the_state() {
        let t0 = Instant::now();
        let mut s = WishState::default();
        assert!(matches!(s.view(None), View::NoLink));
        s.on_kit(&[Some(link(1))], t0);
        assert!(matches!(s.view(Some(link(1))), View::Pending(_)));
        let l = s.next_request().unwrap();
        s.on_result(&l, Err("no answer".into()), t0);
        assert!(matches!(s.view(Some(link(1))), View::Failed(_, "no answer")));
        s.on_result(&l, Ok(decoded(l)), t0);
        assert!(matches!(s.view(Some(link(1))), View::Got(_)));
    }

    #[test]
    fn a_failed_record_is_asked_again_only_after_the_retry_time() {
        let t0 = Instant::now();
        let mut s = WishState::default();
        s.on_kit(&[Some(link(1))], t0);
        let l = s.next_request().unwrap();
        s.on_result(&l, Err("status 3".into()), t0);
        s.on_kit(&[Some(link(1))], t0 + Duration::from_secs(4));
        assert_eq!(s.next_request(), None);
        s.on_kit(&[Some(link(1))], t0 + RETRY);
        assert_eq!(s.next_request(), Some(link(1)));
    }

    #[test]
    fn switched_off_sends_nothing() {
        let t0 = Instant::now();
        let mut s = WishState { enabled: false, ..WishState::default() };
        s.on_kit(&[Some(link(1))], t0);
        assert_eq!(s.next_request(), None);
        assert_eq!(s.summary(), "wishes values: off");
    }
}
