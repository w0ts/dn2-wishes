// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Carries an undo or a redo out: the values go back to the DN2 in an order it takes them. Pure: [`Restore::tick`] says
//! each frame what to send; the app sends it.
//!
//! 1. The sound header, when the machine goes back (the only message that changes a machine; the DN2 then gives it its
//!    defaults), and a kit read that shows the machine.
//! 2. The values by Overbridge, about a hundred a second as Elektron's app sends them. What hangs on a machine or a
//!    selector is compared with the kit just read, and only what differs is sent; then the kit is read once more.
//! 3. The values by command 90: the types first, then what differs under them.
//!
//! What did not come back is said in the status line, never passed over.

use crate::history::{leads, Change, Image, Key, Step, Stored, What};
use crate::model::Model;
use crate::wedit_ui::{state_value, WeditUi};
use std::collections::VecDeque;
use std::time::{Duration, Instant};
use wishmidi::wedit::WeditItem;

/// Between two values by Overbridge.
const WRITE_GAP: Duration = Duration::from_millis(10);
/// The most values in one frame.
const BURST: u32 = 4;
/// The DN2 has stored the last value before the kit is read.
const SETTLE: Duration = Duration::from_millis(250);
/// A kit read is asked for again after this, and given up after [`KIT_TIMEOUT`].
const KIT_AGAIN: Duration = Duration::from_millis(400);
const KIT_TIMEOUT: Duration = Duration::from_secs(3);
/// A round of command 90 edits is judged once the READ after it is there, or after this long.
const ROUND: Duration = Duration::from_secs(2);
/// At least this long: the edits have left for the DN2.
const ROUND_MIN: Duration = Duration::from_millis(60);
const ROUNDS: u8 = 4;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Phase {
    Start,
    /// The header went out: the kit must show the machine.
    Machine { since: Instant, asked: Instant },
    Values { last: Instant },
    /// The values went out at `since`: read the kit and compare.
    Look { since: Instant, asked: Option<Instant> },
    /// A READ of the track was asked for while the view stood at `rev`.
    Read { since: Instant, rev: u64 },
    /// Edits went out at `since` (`None`: not yet).
    Wishes { since: Option<Instant>, round: u8 },
    End,
}

/// What the app does for it this frame.
#[derive(Debug, Default, PartialEq, Eq)]
pub struct Do {
    pub header: Option<Vec<u8>>,
    /// (track as in `Model::key`, id, value)
    pub writes: Vec<(u8, u16, u16)>,
    pub ask_kit: bool,
    /// READ this track by command 90.
    pub read: Option<u8>,
    /// It is over: the status line's text.
    pub done: Option<String>,
}

#[derive(Debug)]
pub struct Restore {
    pub track: Option<u8>,
    title: String,
    header: Option<(Vec<u8>, u8)>,
    /// Sent as they are.
    now: VecDeque<(u8, u16, u16)>,
    /// The track's values that must equal these in the kit.
    compare: Vec<Stored>,
    /// Types first; the first `own` are the step's own changes, the rest what may have moved with them.
    wishes: Vec<(u8, WeditItem, u16)>,
    own: usize,
    phase: Phase,
    /// The values were compared and sent once already.
    again: bool,
    lost: Vec<String>,
}

impl Restore {
    fn new(step: &Step, word: &str) -> Restore {
        Restore { track: step.track, title: format!("{word}: {}", step.label), header: None, now: VecDeque::new(), compare: Vec::new(), wishes: Vec::new(), own: 0, phase: Phase::Start, again: false, lost: Vec::new() }
    }

    fn take(&mut self, changes: &[Change], value: impl Fn(&Change) -> u16) {
        for c in changes {
            match c.key {
                Key::Param { track, id } => self.now.push_back((track, id, value(c))),
                Key::Wishes { track, item } => self.wishes.push((track, item, value(c))),
            }
        }
        self.wishes.sort_by_key(|w| !leads(w.1));
        self.own = self.wishes.len();
    }

    pub fn undo(step: &Step) -> Restore {
        let mut r = Restore::new(step, "Undo");
        match &step.what {
            What::Values { changes, follow } => {
                r.take(changes, |c| c.before);
                r.compare = follow.params.clone();
                let own = r.wishes.clone();
                r.wishes.extend(follow.wishes.iter().filter(|f| !own.iter().any(|o| (o.0, o.1) == (f.0, f.1))));
            }
            What::Machine { before: Image { machine, header, params, wishes }, .. } => {
                r.header = Some((header.clone(), *machine));
                r.compare = params.clone();
                r.wishes = wishes.clone();
            }
            What::Routes { .. } | What::Filter { .. } => {}
        }
        r
    }

    /// `record`: the track's sound as it is now (a machine is committed from it).
    pub fn redo(step: &Step, record: Option<&[u8]>) -> Result<Restore, String> {
        let mut r = Restore::new(step, "Redo");
        match &step.what {
            What::Values { changes, .. } => r.take(changes, |c| c.after),
            What::Machine { to, .. } => {
                let (t, rec) = (step.track.ok_or("no track")?, record.ok_or("no record")?);
                r.header = Some((obclient::header::build(t, rec, *to).map_err(|e| e.to_string())?, *to));
            }
            What::Routes { .. } | What::Filter { .. } => {}
        }
        Ok(r)
    }

    fn end(&mut self) -> Do {
        self.phase = Phase::End;
        let lost = if self.lost.is_empty() { String::new() } else { format!(", but not: {}", self.lost.join(", ")) };
        Do { done: Some(format!("{}{lost}", self.title)), ..Do::default() }
    }

    /// The compared values that the kit does not hold.
    fn differing(&self, m: &Model) -> Vec<Stored> {
        let Some(t) = self.track else { return Vec::new() };
        self.compare.iter().filter(|w| m.kit.cell_word(t as usize, w.cell).is_some_and(|v| v != w.word)).cloned().collect()
    }

    fn send(&mut self, values: &[Stored]) {
        let t = self.track.unwrap_or(0);
        self.now.extend(values.iter().filter_map(|w| Some((t, w.id, w.send?))));
    }

    fn after_values(&mut self, w: &mut WeditUi, now: Instant) -> Do {
        if self.wishes.is_empty() {
            return self.end();
        }
        if self.own == 0 {
            // a machine went back: what the DN2 holds under it now must be read first
            self.phase = Phase::Read { since: now, rev: w.rev() };
            return Do { read: self.track, ..Do::default() };
        }
        for (t, i, v) in &self.wishes[..self.own] {
            w.set_wire(*t, *i, *v);
        }
        self.phase = Phase::Wishes { since: Some(now), round: 1 };
        Do::default()
    }

    /// `fresh`: a kit read arrived since the last call (the model holds it).
    pub fn tick(&mut self, now: Instant, m: &Model, w: &mut WeditUi, fresh: bool) -> Do {
        match self.phase {
            Phase::Start => match &self.header {
                Some((h, _)) => {
                    self.phase = Phase::Machine { since: now, asked: now };
                    Do { header: Some(h.clone()), ask_kit: true, ..Do::default() }
                }
                None => {
                    self.phase = Phase::Values { last: now - WRITE_GAP };
                    self.tick(now, m, w, false)
                }
            },
            Phase::Machine { since, asked } => {
                let want = self.header.as_ref().map(|h| h.1);
                if fresh && self.track.and_then(|t| m.machine_type(t)) == want {
                    let left = self.differing(m);
                    self.send(&left);
                    self.phase = Phase::Values { last: now };
                    return Do::default();
                }
                if now.saturating_duration_since(since) >= KIT_TIMEOUT {
                    self.lost.push("the machine (the DN2 did not change it)".into());
                    return self.end();
                }
                if now.saturating_duration_since(asked) >= KIT_AGAIN {
                    self.phase = Phase::Machine { since, asked: now };
                    return Do { ask_kit: true, ..Do::default() };
                }
                Do::default()
            }
            Phase::Values { last } => {
                let due = (now.saturating_duration_since(last).as_millis() / WRITE_GAP.as_millis()) as u32;
                let n = (due.min(BURST) as usize).min(self.now.len());
                let writes: Vec<_> = self.now.drain(..n).collect();
                if n > 0 {
                    self.phase = Phase::Values { last: now };
                }
                if !self.now.is_empty() {
                    return Do { writes, ..Do::default() };
                }
                if !self.compare.is_empty() {
                    self.phase = Phase::Look { since: now, asked: None };
                    return Do { writes, ..Do::default() };
                }
                Do { writes, ..self.after_values(w, now) }
            }
            Phase::Look { since, asked } => {
                if let (Some(_), true) = (asked, fresh) {
                    let left = self.differing(m);
                    if left.is_empty() || self.again {
                        let t = self.track.unwrap_or(0);
                        self.lost.extend(left.iter().map(|w| m.param_label(t, w.id)));
                        return self.after_values(w, now);
                    }
                    self.again = true;
                    self.send(&left);
                    self.phase = Phase::Values { last: now };
                    return Do::default();
                }
                if now.saturating_duration_since(since) >= KIT_TIMEOUT {
                    self.lost.push("a check of the values (no kit read)".into());
                    return self.after_values(w, now);
                }
                let due = asked.map_or(now.saturating_duration_since(since) >= SETTLE, |a| now.saturating_duration_since(a) >= KIT_AGAIN);
                if due {
                    self.phase = Phase::Look { since, asked: Some(now) };
                }
                Do { ask_kit: due, ..Do::default() }
            }
            Phase::Read { since, rev } => {
                let waited = now.saturating_duration_since(since);
                if waited >= ROUND || (w.rev() != rev && !w.busy()) {
                    self.phase = Phase::Wishes { since: None, round: 0 };
                }
                Do::default()
            }
            Phase::Wishes { since, round } => self.wishes_round(now, w, since, round),
            Phase::End => Do::default(),
        }
    }

    fn wishes_round(&mut self, now: Instant, w: &mut WeditUi, since: Option<Instant>, round: u8) -> Do {
        let waited = since.map_or(ROUND, |s| now.saturating_duration_since(s));
        if waited < ROUND_MIN || (w.busy() && waited < ROUND) {
            return Do::default();
        }
        let mut left: Vec<_> = self.wishes.iter().copied().filter(|(t, i, v)| w.state(*t).and_then(|s| state_value(s, *i)) != Some(*v)).collect();
        if left.is_empty() {
            return self.end();
        }
        if round >= ROUNDS || !w.editable(left[0].0) {
            self.lost.extend(left.iter().map(|(_, i, _)| i.name()));
            return self.end();
        }
        // a type brings its own values: those under it go in the next round
        let types = left.iter().any(|(_, i, _)| leads(*i));
        left.retain(|(_, i, _)| leads(*i) == types);
        for (t, i, v) in left {
            w.set_wire(t, i, v);
        }
        self.phase = Phase::Wishes { since: Some(now), round: round + 1 };
        Do::default()
    }
}

#[cfg(test)]
#[path = "undo_tests.rs"]
mod tests;
