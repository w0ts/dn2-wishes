// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Total Recall as two jobs without any I/O: the owner feeds every body from the DN2 and the time, and sends what the
//! job returns. [`Copy`] reads the project (once, as Elektron's plugin does; length, sum and contents are checked, a
//! damaged answer is asked again); [`Restore`] loads one and reads it back.

use crate::recall::{Project, Trailers};
use crate::recall_same::follows;
use crate::recall_wire::*;
use std::time::{Duration, Instant};

/// Without a piece. The first one came after 2.2-2.3 s for a nearly empty project.
const COPY_TIMEOUT: Duration = Duration::from_secs(20);
const READY_TIMEOUT: Duration = Duration::from_secs(3);
/// Measured 4.9 s. Stock refuses without a word, so a limit is the only sign of it.
const LOAD_TIMEOUT: Duration = Duration::from_secs(60);
/// Answers asked for at most when they are damaged.
const TRIES: u32 = 3;
/// When to read back, after state 2, until the answer is what was sent. On the DN2 (2026-12-18) the image was complete about 1 s
/// after state 2 with nothing sent (its id changes earlier and proves nothing); with GETs sent one after the other from
/// state 2 on, the third still had an old value. So: first a wait, then pauses.
pub const READ_BACK_AT: [Duration; 3] = [Duration::from_secs(5), Duration::from_secs(15), Duration::from_secs(30)];

#[derive(Debug, Clone, PartialEq)]
pub enum End {
    Copied(Box<Project>),
    /// Loaded (state 2) and read back; `same` = the DN2 now holds exactly what was sent.
    Restored { now: Box<Project>, same: bool },
    /// The DN2 kept its project: somebody answered NO there.
    Cancelled,
    Failed(String),
}

/// What to send now, and the end if this was it.
#[derive(Debug, Default, PartialEq)]
pub struct Next {
    pub send: Vec<Vec<u8>>,
    pub end: Option<End>,
    /// For the log.
    pub note: Option<String>,
}

impl Next {
    fn send(send: Vec<Vec<u8>>) -> Next {
        Next { send, ..Next::default() }
    }
    fn end(end: End) -> Next {
        Next { end: Some(end), ..Next::default() }
    }
    fn fail(why: impl Into<String>) -> Next {
        Next::end(End::Failed(why.into()))
    }
}

/// Sequence numbers of one job's messages.
struct Seq(u8);

impl Seq {
    fn next(&mut self) -> u8 {
        self.0 = self.0.wrapping_add(1);
        self.0
    }
}

pub struct Copy {
    seq: Seq,
    asm: Assembler,
    pub asked: u32,
    /// Asked at most this often while the answer is damaged.
    pub tries: u32,
    until: Instant,
    /// Bytes of the last whole answer, as sent.
    pub wire_len: usize,
}

impl Copy {
    pub fn start(seq: u8, now: Instant) -> (Copy, Next) {
        let mut c = Copy { seq: Seq(seq), asm: Assembler::default(), asked: 0, tries: TRIES, until: now, wire_len: 0 };
        let first = c.ask(now);
        (c, first)
    }

    fn ask(&mut self, now: Instant) -> Next {
        self.asked += 1;
        self.until = now + COPY_TIMEOUT;
        Next::send(vec![get_body(self.seq.next())])
    }

    pub fn on_body(&mut self, b: &[u8], now: Instant) -> Next {
        let got = match self.asm.add(b) {
            Ok(None) => {
                if b.get(14..16) == Some(&[0x21, OBJ_PROJECT]) {
                    self.until = now + COPY_TIMEOUT;
                }
                return Next::default();
            }
            Ok(Some(wire)) => {
                self.wire_len = wire.len();
                Project::from_wire(&wire)
            }
            Err(e) => Err(e),
        };
        match got {
            Ok(p) => Next::end(End::Copied(Box::new(p))),
            Err(e) if self.asked >= self.tries => Next::fail(e.to_string()),
            Err(_) => self.ask(now),
        }
    }

    pub fn tick(&mut self, now: Instant) -> Next {
        if now < self.until {
            return Next::default();
        }
        Next::fail("the DN2 did not send its project")
    }
}

enum Phase {
    /// `50 04` and `50 0b` sent.
    Opening,
    /// SET sent.
    Loading,
    /// State 2 came at `since`; `copy` runs, or the next one waits for its time. `reads` = started so far.
    ReadingBack { since: Instant, reads: usize, copy: Option<Copy> },
}

pub struct Restore {
    seq: Seq,
    project: Project,
    trailers: Trailers,
    wire: Vec<u8>,
    phase: Phase,
    until: Option<Instant>,
    /// When to read back, after state 2.
    pub read_at: Vec<Duration>,
    /// For each read-back, as in [`Copy`].
    pub tries: u32,
    /// Send nothing when it ends early, for tests: somebody looks at the DN2 first.
    pub leave_open: bool,
}

impl Restore {
    /// `trailers` = `Keep` only for a DN2 that says it knows them. Nothing is sent when the project cannot be.
    /// `id` marks the project on the DN2 as this recall's.
    pub fn start(seq: u8, id: u32, project: Project, trailers: Trailers, now: Instant) -> crate::Result<(Restore, Next)> {
        let wire = project.to_wire(trailers)?;
        let mut seq = Seq(seq);
        let open = vec![session_body(seq.next(), Session::Mark(id)), session_body(seq.next(), Session::Restore)];
        let r = Restore { seq, project, trailers, wire, phase: Phase::Opening, until: Some(now + READY_TIMEOUT), read_at: READ_BACK_AT.to_vec(), tries: TRIES, leave_open: false };
        Ok((r, Next::send(open)))
    }

    /// The project went out and nothing came back yet: the DN2 loads it, or asks on its own screen.
    pub fn waiting(&self) -> bool {
        matches!(self.phase, Phase::Loading)
    }

    pub fn project(&self) -> &Project {
        &self.project
    }

    pub fn trailers(&self) -> Trailers {
        self.trailers
    }

    /// Give up from outside. A SET already sent may still load.
    pub fn cancel(&mut self) -> Next {
        self.close("stopped")
    }

    fn close(&mut self, why: &str) -> Next {
        let send = match self.phase {
            Phase::ReadingBack { .. } => Vec::new(),
            _ if self.leave_open => Vec::new(),
            _ => vec![session_body(self.seq.next(), Session::Close)],
        };
        Next { send, ..Next::fail(why) }
    }

    pub fn on_body(&mut self, b: &[u8], now: Instant) -> Next {
        if let Phase::ReadingBack { copy, .. } = &mut self.phase {
            let n = copy.as_mut().map(|c| c.on_body(b, now)).unwrap_or_default();
            return self.read_back(n, now);
        }
        let Some(state) = session_state(b) else { return Next::default() };
        match self.phase {
            Phase::Opening if state == STATE_READY => {
                self.phase = Phase::Loading;
                // a DN2 that asks waits for a person: no limit
                self.until = (self.trailers == Trailers::Cut).then(|| now + LOAD_TIMEOUT);
                match set_bodies(self.seq.next(), &self.wire) {
                    Ok(bodies) => Next { note: Some("SET goes out".into()), ..Next::send(bodies) },
                    Err(e) => self.close(&e.to_string()),
                }
            }
            Phase::Loading if state == STATE_LOADED => {
                self.phase = Phase::ReadingBack { since: now, reads: 0, copy: None };
                self.until = None;
                Next { note: Some("state 2: loaded".into()), ..Next::default() }
            }
            Phase::Loading if STATE_CANCELLED.contains(&state) => Next::end(End::Cancelled),
            _ => Next::default(),
        }
    }

    fn read_back(&mut self, n: Next, at: Instant) -> Next {
        let Phase::ReadingBack { since, reads, copy } = &mut self.phase else { return n };
        match n.end {
            Some(End::Copied(now)) => {
                *copy = None;
                let differs = follows(&now, &self.project, self.trailers);
                let same = differs.is_none();
                let note = Some(format!("read back, {:.1} s after state 2: {}", (at - *since).as_secs_f64(), differs.as_deref().unwrap_or("as sent")));
                let end = (same || *reads >= self.read_at.len()).then_some(End::Restored { now, same });
                Next { send: n.send, end, note }
            }
            Some(End::Failed(why)) => Next::fail(format!("the project was loaded, but reading it back failed: {why}")),
            end => Next { end, ..n },
        }
    }

    pub fn tick(&mut self, now: Instant) -> Next {
        if let Phase::ReadingBack { since, reads, copy } = &mut self.phase {
            let n = match (copy.as_mut(), self.read_at.get(*reads)) {
                (Some(c), _) => c.tick(now),
                (None, Some(at)) if now >= *since + *at => {
                    let (mut c, first) = Copy::start(self.seq.next(), now);
                    c.tries = self.tries;
                    *copy = Some(c);
                    *reads += 1;
                    let note = Some(format!("asking for the read-back {:.1} s after state 2", (now - *since).as_secs_f64()));
                    Next { note, ..first }
                }
                _ => Next::default(),
            };
            return self.read_back(n, now);
        }
        if self.until.is_none_or(|t| now < t) {
            return Next::default();
        }
        match self.phase {
            Phase::Opening => self.close("the DN2 did not get ready for the recall"),
            _ => self.close("the DN2 did not load the project (it refuses without saying why)"),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::recall::tests::{GET, SET};
    use crate::recall_wire::{answer_bodies as answer, state_body as state};

    fn project() -> Project {
        Project::from_wire(SET).unwrap()
    }

    /// The same project with one value changed, as a GET answer.
    fn changed() -> Vec<u8> {
        let mut image = project().image().to_vec();
        image[0xae_02ec] ^= 1;
        Project::from_image(&image).unwrap().to_wire(Trailers::Cut).unwrap()
    }

    fn feed(mut f: impl FnMut(&[u8]) -> Next, bodies: Vec<Vec<u8>>) -> Next {
        let mut last = Next::default();
        for b in bodies {
            assert_eq!(last, Next::default(), "only the last piece acts");
            last = f(&b);
        }
        last
    }

    #[test]
    fn a_damaged_answer_is_asked_again() {
        let t = Instant::now();
        let (mut c, first) = Copy::start(0, t);
        assert_eq!(first.send, vec![get_body(1)]);
        let damaged = || {
            let mut a = answer(3, GET);
            a[7][100] ^= 1;
            a
        };
        assert_eq!(feed(|b| c.on_body(b, t), damaged()).send, vec![get_body(2)]);
        let n = feed(|b| c.on_body(b, t), answer(2, GET));
        assert!(matches!(n.end, Some(End::Copied(p)) if p.inner() == project().inner()));

        let (mut c, _) = Copy::start(0, t);
        let ends: Vec<_> = (0..TRIES).map(|_| feed(|b| c.on_body(b, t), damaged()).end).collect();
        assert!(matches!(ends[..], [None, None, Some(End::Failed(_))]));
    }

    #[test]
    fn a_lost_piece_costs_one_try() {
        let t = Instant::now();
        let (mut c, _) = Copy::start(0, t);
        let mut holed = answer(1, GET);
        holed.remove(2);
        let sent: Vec<_> = holed.iter().flat_map(|b| c.on_body(b, t).send).collect();
        assert_eq!(sent, vec![get_body(2)], "asked again once, not once per piece left");
        let n = feed(|b| c.on_body(b, t), answer(2, GET));
        assert!(matches!(n.end, Some(End::Copied(_))));
    }

    #[test]
    fn a_silent_dn2_ends_the_copy() {
        let t = Instant::now();
        let (mut c, _) = Copy::start(0, t);
        assert_eq!(c.tick(t + Duration::from_secs(19)), Next::default());
        assert!(matches!(c.tick(t + COPY_TIMEOUT).end, Some(End::Failed(_))));
    }

    fn loading(trailers: Trailers, t: Instant) -> Restore {
        let (mut r, first) = Restore::start(0, 0xabcd, project(), trailers, t).unwrap();
        assert_eq!(first.send, vec![session_body(1, Session::Mark(0xabcd)), session_body(2, Session::Restore)]);
        let set = r.on_body(&state(0x0b), t);
        assert_eq!(set.send.len(), 8);
        assert!(set.send.iter().all(|b| b[14..16] == [0x10, 0x1d]));
        assert_eq!(r.on_body(&state(0x0b), t), Next::default(), "the SET goes out once");
        r
    }

    #[test]
    fn a_recall_loads_and_reads_back() {
        let t = Instant::now();
        let s = |n| t + Duration::from_secs(n);
        let mut r = loading(Trailers::Cut, t);
        assert_eq!(r.on_body(&state(2), t).send.len(), 0, "the image lags: not at once");
        assert_eq!(r.tick(s(4)).send.len(), 0);
        assert_eq!(r.tick(s(5)).send.len(), 1);
        let n = feed(|b| r.on_body(b, s(8)), answer(1, &changed()));
        assert_eq!((n.send.len(), n.end), (0, None), "a difference is read again later");
        assert_eq!(n.note.unwrap(), "read back, 8.0 s after state 2: 1 image bytes differ (0xae02ec..=0xae02ec)");
        assert_eq!(r.tick(s(14)).send.len(), 0);
        assert_eq!(r.tick(s(15)).send.len(), 1);
        assert_eq!(r.tick(s(16)).send.len(), 0);
        let n = feed(|b| r.on_body(b, s(18)), answer(2, GET));
        assert!(matches!(n.end, Some(End::Restored { same: true, .. })));
        // the DN2 holds something else afterwards: said, not hidden
        let mut r = loading(Trailers::Cut, t);
        r.on_body(&state(2), t);
        let ends = [5, 15, 30].map(|at| {
            assert_eq!(r.tick(s(at)).send.len(), 1);
            feed(|b| r.on_body(b, s(at + 3)), answer(at as u32, &changed())).end
        });
        assert!(matches!(ends, [None, None, Some(End::Restored { same: false, .. })]));
    }

    #[test]
    fn nothing_is_sent_before_the_dn2_is_ready() {
        let t = Instant::now();
        let (mut r, _) = Restore::start(0, 0xabcd, project(), Trailers::Cut, t).unwrap();
        assert_eq!(r.on_body(&state(2), t), Next::default());
        let n = r.tick(t + READY_TIMEOUT);
        assert_eq!(n.send, vec![session_body(3, Session::Close)]);
        assert!(matches!(n.end, Some(End::Failed(_))));
    }

    #[test]
    fn stock_refuses_silently_but_a_question_may_take_all_day() {
        let t = Instant::now();
        let mut r = loading(Trailers::Cut, t);
        let n = r.tick(t + LOAD_TIMEOUT);
        assert_eq!((n.send.len(), matches!(n.end, Some(End::Failed(_)))), (1, true));

        let mut r = loading(Trailers::Keep, t);
        let day = t + Duration::from_secs(86_400);
        assert_eq!(r.tick(day), Next::default());
        assert!(r.waiting());
        assert_eq!(r.on_body(&state(3), day).end, Some(End::Cancelled));
    }

    #[test]
    fn a_stop_closes_the_session() {
        let mut r = loading(Trailers::Keep, Instant::now());
        let n = r.cancel();
        assert_eq!(n.send.len(), 1);
        assert!(matches!(n.end, Some(End::Failed(_))));
        let mut r = loading(Trailers::Keep, Instant::now());
        r.leave_open = true;
        assert_eq!(r.cancel().send.len(), 0);
    }
}
