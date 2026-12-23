// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! KIT (command 92) and PRESET STORE (command 93) on the WISHES EDIT worker: STATE and LIST reads (status 5 is asked
//! again), and the three writes. A write is sent ONCE (the User said yes in the app); the worker then reads STATE until
//! the write's ticket has an outcome, and says it in `kit.msg`. A write is never retried, and nothing here starts one.

use super::{WeditDriver, MAX_READ_TRIES, READ_RETRY_GAP};
use std::collections::BTreeMap;
use std::sync::Arc;
use std::time::Duration;
use wishmidi::frame::Reply;
use wishmidi::kitstore::{self, Entry, KitState, Page, PresetStoreState, Ticket, CMD_KIT, CMD_PSTORE, OUTCOME_PENDING};
use wishmidi::live::{LiveError, LiveRequest};
use wishmidi::LiveWire;

/// After a write: STATE is read this often, at most [`OUTCOME_POLLS`] times (a job waits on the DN2 up to 10 s).
pub const OUTCOME_GAP: Duration = Duration::from_millis(150);
pub const OUTCOME_POLLS: u32 = 80;
/// What the status line says when the DN2 has no command 92 / 93.
pub const NEEDS_20: &str = "needs Wishes 2.0 (next test build)";

/// What the UI shows of the DN2's kit and preset store.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct KitView {
    /// `None` until asked; `Some(false)` = the DN2 did not answer 92 / 93 (an older build).
    pub supported: Option<bool>,
    pub state: Option<KitState>,
    pub pstate: Option<PresetStoreState>,
    /// The project's kits by pattern (0..127), the library's by index (0..1023), the presets by (bank, slot).
    pub project: BTreeMap<u16, Entry>,
    pub library: BTreeMap<u16, Entry>,
    pub presets: BTreeMap<(u8, u16), Entry>,
    /// The last outcome or failure in words, and whether it was a success.
    pub msg: String,
    pub msg_ok: bool,
    /// Writes that ended (done or not); the UI compares it with the writes it sent.
    pub writes_done: u32,
    /// Bumped when a write changed what the lists show (they are asked again).
    pub epoch: u32,
}

impl KitView {
    /// The LIST page for the presets: wire 2's largest (99: a bank in 3 requests) once STATE said so, else wire 1's 7.
    pub fn preset_page(&self) -> u8 {
        self.pstate.as_ref().and_then(|s| s.serials).map_or(wishmidi::kitstore::LIST_PAGE, |s| s.page_max)
    }

    /// The LIST page for the kits (92's STATE).
    pub fn kit_page(&self) -> u8 {
        self.state.as_ref().and_then(|s| s.serials).map_or(wishmidi::kitstore::LIST_PAGE, |s| s.page_max)
    }
}

/// A write, as the User confirmed it. `label` is the success text for the status line.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum KitWrite {
    KitSave { where_: u8, target: u16, overwrite: bool, base_pattern: u8, name: String, label: String },
    KitLoad { where_: u8, source: u16, base_pattern: u8, label: String },
    PresetSave { track: u8, bank: u8, slot: u16, overwrite: bool, name: String, label: String },
}

impl KitWrite {
    fn cmd(&self) -> u8 {
        match self {
            KitWrite::PresetSave { .. } => CMD_PSTORE,
            _ => CMD_KIT,
        }
    }

    fn request(&self, seq: u16) -> Result<LiveRequest, LiveError> {
        match self {
            KitWrite::KitSave { where_, target, overwrite, base_pattern, name, .. } => LiveRequest::kit_save(seq, *where_, *target, *overwrite, *base_pattern, name),
            KitWrite::KitLoad { where_, source, base_pattern, .. } => LiveRequest::kit_load(seq, *where_, *source, *base_pattern),
            KitWrite::PresetSave { track, bank, slot, overwrite, name, .. } => LiveRequest::pstore_save(seq, *track, *bank, *slot, *overwrite, name),
        }
    }

    fn label(&self) -> &str {
        match self {
            KitWrite::KitSave { label, .. } | KitWrite::KitLoad { label, .. } | KitWrite::PresetSave { label, .. } => label,
        }
    }
}

/// What the UI asks of the kit side of the worker.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum KitJob {
    /// STATE of 92 and 93.
    State,
    KitList { where_: u8, first: u16, count: u8 },
    PresetList { bank: u8, first: u16, count: u8 },
    Write(KitWrite),
}

enum KitErr {
    /// No answer at all.
    NoAnswer,
    /// Status 2 (bad arguments) to a read: a build without these commands answers a STATE that way.
    Refused(u8),
    Text(String),
}

impl From<String> for KitErr {
    fn from(s: String) -> Self {
        KitErr::Text(s)
    }
}

impl WeditDriver {
    fn kit_mut(&mut self) -> &mut KitView {
        Arc::make_mut(&mut self.view.kit)
    }

    fn kit_say(&mut self, msg: impl Into<String>, ok: bool) {
        let msg = msg.into();
        if self.view.kit.msg != msg || self.view.kit.msg_ok != ok {
            let k = self.kit_mut();
            (k.msg, k.msg_ok) = (msg, ok);
            self.touch();
        }
    }

    /// The live protocol has no command 90, so no 92 / 93 either: the kit side says so.
    pub fn kit_needs_20(&mut self) {
        if self.view.kit.supported != Some(false) {
            self.kit_mut().supported = Some(false);
            self.touch();
        }
        self.kit_say(NEEDS_20, false);
    }

    fn kit_ask<W: LiveWire>(&mut self, w: &mut W, make: impl FnOnce(u16) -> Result<LiveRequest, LiveError>) -> Result<Reply, KitErr> {
        let req = make(self.seq.next()).map_err(|e| KitErr::Text(e.to_string()))?;
        match w.exchange_live(&req) {
            Ok(Some(r)) => Ok(r),
            Ok(None) => Err(KitErr::NoAnswer),
            Err(e) => {
                self.link_dead = true;
                Err(KitErr::Text(format!("DN2: {e}")))
            }
        }
    }

    /// A read: status 5 is asked again; the data of status 0.
    fn kit_read<W: LiveWire>(&mut self, w: &mut W, cmd: u8, make: impl Fn(u16) -> Result<LiveRequest, LiveError>) -> Result<Vec<u8>, KitErr> {
        for _ in 0..MAX_READ_TRIES {
            let r = self.kit_ask(w, &make)?;
            match r.status {
                0 => return Ok(r.data),
                5 => (self.pause)(READ_RETRY_GAP),
                2 => return Err(KitErr::Refused(cmd)),
                s => return Err(KitErr::Text(kitstore::status_text(cmd, s))),
            }
        }
        Err(KitErr::Text(format!("{}: still not ready after {MAX_READ_TRIES} tries", kitstore::status_text(cmd, 5))))
    }

    /// A LIST without an answer: once more; still none from a DN2 known to have 92 / 93 is a lost answer in words.
    fn list_again(&mut self, e: KitErr, again: impl FnOnce(&mut Self) -> Result<(), KitErr>) -> Result<(), KitErr> {
        if !matches!(e, KitErr::NoAnswer) {
            return Err(e);
        }
        match again(self) {
            Err(KitErr::NoAnswer) if self.view.kit.supported == Some(true) => Err(KitErr::Text("DN2: a list answer was lost twice (its USB buffer was full)".into())),
            r => r,
        }
    }

    fn kit_states<W: LiveWire>(&mut self, w: &mut W) -> Result<(), KitErr> {
        // STATE takes no arguments: refusing them means the build has no command 92 / 93 (the User saw "refused the
        // arguments" on today's DN2, 2026-12-20)
        let none = |e| if let KitErr::Refused(_) = e { KitErr::NoAnswer } else { e };
        let d = self.kit_read(w, CMD_KIT, LiveRequest::kit_state).map_err(none)?;
        let st = KitState::decode(&d).ok_or_else(|| KitErr::Text("DN2: KIT STATE answer malformed".into()))?;
        let d = self.kit_read(w, CMD_PSTORE, LiveRequest::pstore_state).map_err(none)?;
        let ps = PresetStoreState::decode(&d).ok_or_else(|| KitErr::Text("DN2: PRESET STORE STATE answer malformed".into()))?;
        let k = self.kit_mut();
        k.supported = Some(true);
        // wire 2: a list is asked again only when its serial changed (any SAVE, delete, rename or project load; the
        // serials are compared for equality only)
        let old = (k.state.as_ref().and_then(|s| s.serials), k.pstate.as_ref().and_then(|s| s.serials));
        let new = (st.serials, ps.serials);
        let mut changed = false;
        if let (Some(o), Some(n)) = (old.1, new.1) {
            if o.presets != n.presets {
                k.presets.clear();
                changed = true;
            }
        }
        if let (Some(o), Some(n)) = (old.0, new.0) {
            if o.library_kits != n.library_kits {
                k.library.clear();
                changed = true;
            }
            if o.project_kits != n.project_kits {
                k.project.clear();
                changed = true;
            }
        }
        if changed {
            k.epoch += 1;
        }
        k.state = Some(st);
        k.pstate = Some(ps);
        self.touch();
        Ok(())
    }

    fn kit_page<W: LiveWire>(&mut self, w: &mut W, where_: u8, first: u16, count: u8) -> Result<(), KitErr> {
        let d = self.kit_read(w, CMD_KIT, |s| LiveRequest::kit_list(s, where_, first, count))?;
        let p = Page::decode_kits(&d).filter(|p| p.place == where_).ok_or_else(|| KitErr::Text("DN2: KIT LIST answer malformed".into()))?;
        let k = self.kit_mut();
        k.supported = Some(true);
        let map = if where_ == kitstore::WHERE_PROJECT { &mut k.project } else { &mut k.library };
        for e in p.entries {
            map.insert(e.index, e);
        }
        self.touch();
        Ok(())
    }

    fn preset_page<W: LiveWire>(&mut self, w: &mut W, bank: u8, first: u16, count: u8) -> Result<(), KitErr> {
        let d = self.kit_read(w, CMD_PSTORE, |s| LiveRequest::pstore_list(s, bank, first, count))?;
        let p = Page::decode_presets(&d).filter(|p| p.place == bank).ok_or_else(|| KitErr::Text("DN2: PRESET STORE LIST answer malformed".into()))?;
        let k = self.kit_mut();
        k.supported = Some(true);
        for e in p.entries {
            k.presets.insert((bank, e.index), e);
        }
        self.touch();
        Ok(())
    }

    /// One job. A read that fails says why in `kit.msg`; a read without any answer marks the DN2 as without 92 / 93.
    pub fn kit_job<W: LiveWire>(&mut self, w: &mut W, job: KitJob) {
        let r = match job {
            KitJob::State => self.kit_states(w),
            // a large LIST answer that finds the DN2's USB ring full is dropped (wishes, wire 2): asked once more, and a
            // DN2 that answered 92 / 93 before is not taken for one without them
            KitJob::KitList { where_, first, count } => self.kit_page(w, where_, first, count).or_else(|e| self.list_again(e, |me| me.kit_page(w, where_, first, count))),
            KitJob::PresetList { bank, first, count } => self.preset_page(w, bank, first, count).or_else(|e| self.list_again(e, |me| me.preset_page(w, bank, first, count))),
            KitJob::Write(k) => return self.kit_write(w, k),
        };
        match r {
            Ok(()) => {
                if self.view.kit.supported == Some(true) && self.view.kit.msg == NEEDS_20 {
                    self.kit_say("", true);
                }
            }
            Err(KitErr::NoAnswer) => self.kit_needs_20(),
            Err(KitErr::Refused(cmd)) => self.kit_say(kitstore::status_text(cmd, 2), false),
            Err(KitErr::Text(t)) => self.kit_say(t, false),
        }
    }

    /// Sends the write once, then reads STATE until its ticket has an outcome (or about 12 s have passed).
    fn kit_write<W: LiveWire>(&mut self, w: &mut W, k: KitWrite) {
        let (text, ok) = match self.kit_write_inner(w, &k) {
            Ok(()) => (k.label().to_string(), true),
            Err(KitErr::NoAnswer) => (format!("{NEEDS_20}, or the DN2 did not answer: nothing was written as far as known, and nothing is retried"), false),
            Err(KitErr::Refused(cmd)) => (kitstore::status_text(cmd, 2), false),
            Err(KitErr::Text(t)) => (t, false),
        };
        let v = self.kit_mut();
        v.writes_done += 1;
        v.epoch += 1;
        v.project.clear();
        v.library.clear();
        v.presets.clear();
        self.kit_say(text, ok);
        self.touch();
    }

    fn kit_write_inner<W: LiveWire>(&mut self, w: &mut W, k: &KitWrite) -> Result<(), KitErr> {
        let cmd = k.cmd();
        let r = self.kit_ask(w, |s| k.request(s))?;
        if r.status != 0 {
            // 5 and 6 included: a write is never asked again behind the User's back
            return Err(KitErr::Text(kitstore::status_text(cmd, r.status)));
        }
        let t = Ticket::decode(&r.data).ok_or_else(|| KitErr::Text("DN2: the write's answer is malformed".into()))?;
        for _ in 0..OUTCOME_POLLS {
            (self.pause)(OUTCOME_GAP);
            let found = if cmd == CMD_KIT {
                let d = self.kit_read(w, CMD_KIT, LiveRequest::kit_state)?;
                KitState::decode(&d).ok_or_else(|| KitErr::Text("DN2: KIT STATE answer malformed".into()))?.result(t.ticket)
            } else {
                let d = self.kit_read(w, CMD_PSTORE, LiveRequest::pstore_state)?;
                PresetStoreState::decode(&d).ok_or_else(|| KitErr::Text("DN2: PRESET STORE STATE answer malformed".into()))?.result(t.ticket)
            };
            match found {
                Some(r) if r.outcome == 0 => return Ok(()),
                Some(r) if r.outcome != OUTCOME_PENDING => return Err(KitErr::Text(format!("Not written: {}", kitstore::outcome_text(r.outcome, r.code)))),
                _ => {}
            }
        }
        Err(KitErr::Text(format!("The DN2 has not reported the outcome of job {} after 12 s: look at the DN2 before trying again", t.ticket)))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::wedit_io::WeditDriver;
    use std::cell::RefCell;
    use wishmidi::frame::{self, Reply};
    use wishmidi::Error;

    /// A unit with commands 92 / 93: a write is applied at the Nth STATE read after it.
    struct Unit {
        answer: bool,
        write_status: u8,
        states_until_done: u32,
        outcome: u8,
        pending: Option<u8>,
        done: Option<(u8, u8)>,
        sent: RefCell<Vec<Vec<u8>>>,
        /// A wire-2 build: its preset directory serial (STATE asked with the trailing 2 answers 66 bytes).
        serial: Option<u32>,
    }

    fn name16(s: &str) -> Vec<u8> {
        let mut v = s.as_bytes().to_vec();
        v.resize(16, 0);
        v
    }

    impl Unit {
        fn state(&self, cmd: u8) -> Vec<u8> {
            // section 5: ver, op 0, slot (92) / 0xFF (93), flags, pattern / track, name[16], 4 x 8-byte result
            let mut d = if cmd == CMD_KIT { [vec![1, 0, 2, 1, 4], name16("KIT FOUR")].concat() } else { [vec![1, 0, 0xFF, 0, 2], name16("PAD")].concat() };
            let mut results = vec![0u8; 32];
            if let Some((t, o)) = self.done {
                results[..8].copy_from_slice(&[t, cmd, 2, 1, 0, 9, o, 0]);
            } else if let Some(t) = self.pending {
                results[..8].copy_from_slice(&[t, cmd, 2, 1, 0, 9, OUTCOME_PENDING, 0]);
            }
            d.extend(results);
            if let Some(s) = self.serial {
                d[0] = 2;
                d.extend(s.to_be_bytes());
                d.extend([0u8; 8]);
                d.push(99);
            }
            d
        }
    }

    impl LiveWire for Unit {
        fn exchange_live(&mut self, req: &LiveRequest) -> Result<Option<Reply>, Error> {
            let b = frame::unpack7(&req.bytes()[6..req.bytes().len() - 1]);
            self.sent.borrow_mut().push(b[2..].to_vec());
            if !self.answer {
                return Ok(None);
            }
            let (seq, cmd, op) = (u16::from_be_bytes([b[0], b[1]]), b[2], b[3]);
            let (status, data) = match op {
                0 => {
                    if self.pending.is_some() {
                        if self.states_until_done == 0 {
                            self.done = Some((self.pending.take().unwrap(), self.outcome));
                        } else {
                            self.states_until_done -= 1;
                        }
                    }
                    (0, self.state(cmd))
                }
                1 => {
                    let n = b[7];
                    let first = u16::from_be_bytes([b[5], b[6]]);
                    let mut d = vec![1, 1, b[4], b[5], b[6], n];
                    for k in 0..n as u16 {
                        d.extend((first + k).to_be_bytes());
                        d.push(1);
                        if cmd == CMD_PSTORE {
                            d.push(14);
                        }
                        d.extend(name16(&format!("N{}", first + k)));
                    }
                    (0, d)
                }
                op => {
                    if self.write_status == 0 {
                        self.pending = Some(9);
                    }
                    (self.write_status, vec![1, op, 9])
                }
            };
            Ok(Some(Reply { seq, cmd, status, data }))
        }
    }

    fn unit() -> Unit {
        Unit { answer: true, write_status: 0, states_until_done: 2, outcome: 0, pending: None, done: None, sent: RefCell::new(Vec::new()), serial: None }
    }

    fn save() -> KitWrite {
        KitWrite::KitSave { where_: 1, target: 9, overwrite: true, base_pattern: 4, name: "NEW".into(), label: "Kit saved to library slot A010".into() }
    }

    #[test]
    fn wire_2_pages_a_bank_by_99_and_asks_it_again_only_when_its_serial_changes() {
        let mut d = WeditDriver::with_pause(|_| {});
        let mut u = Unit { serial: Some(5), ..unit() };
        d.kit_job(&mut u, KitJob::State);
        assert_eq!(d.view().kit.preset_page(), 99);
        d.kit_job(&mut u, KitJob::PresetList { bank: 0, first: 1, count: 99 });
        let epoch = d.view().kit.epoch;
        d.kit_job(&mut u, KitJob::State);
        assert_eq!((d.view().kit.presets.len(), d.view().kit.epoch), (99, epoch), "same serial: the list stands");
        u.serial = Some(6);
        d.kit_job(&mut u, KitJob::State);
        assert!(d.view().kit.presets.is_empty() && d.view().kit.epoch > epoch, "a new serial: asked again");
        assert_eq!(unit().state(CMD_PSTORE).len(), 53);
        assert_eq!(WeditDriver::with_pause(|_| {}).view().kit.preset_page(), 7, "wire 1: 7 a page");
    }

    #[test]
    fn state_and_pages_fill_the_view() {
        let mut d = WeditDriver::with_pause(|_| {});
        let mut u = unit();
        d.kit_job(&mut u, KitJob::State);
        d.kit_job(&mut u, KitJob::KitList { where_: 1, first: 126, count: 7 });
        d.kit_job(&mut u, KitJob::PresetList { bank: 2, first: 1, count: 3 });
        let k = &d.view().kit;
        assert_eq!(k.supported, Some(true));
        assert_eq!(k.state.as_ref().unwrap().kit_name, "KIT FOUR");
        assert_eq!(k.library.len(), 7);
        assert_eq!(k.library[&130].name, "N130");
        assert_eq!(k.presets[&(2, 3)].machine, Some(14));
        assert!(k.project.is_empty());
    }

    #[test]
    fn a_write_is_sent_once_and_its_outcome_waited_for() {
        let mut d = WeditDriver::with_pause(|_| {});
        let mut u = unit();
        d.kit_job(&mut u, KitJob::Write(save()));
        let sent = u.sent.borrow().clone();
        let writes: Vec<_> = sent.iter().filter(|m| m[1] == 2).collect();
        assert_eq!(writes.len(), 1, "one SAVE, never retried");
        assert_eq!(writes[0][..7], [92, 2, 1, 0, 9, 1, 4], "KIT SAVE, library, slot 9, OVERWRITE, base pattern 4");
        assert_eq!(writes[0][7..10], *b"NEW");
        assert_eq!(sent.iter().filter(|m| m[1] == 0).count(), 3, "STATE until the ticket's outcome is in");
        let k = &d.view().kit;
        assert_eq!((k.msg.as_str(), k.msg_ok, k.writes_done), ("Kit saved to library slot A010", true, 1));
        assert!(k.epoch > 0 && k.library.is_empty(), "the lists are asked again");
    }

    #[test]
    fn a_refused_write_says_why_and_nothing_is_retried() {
        let mut d = WeditDriver::with_pause(|_| {});
        let mut u = Unit { outcome: 3, ..unit() };
        d.kit_job(&mut u, KitJob::Write(save()));
        assert!(d.view().kit.msg.starts_with("Not written: the target is in use"));
        assert!(!d.view().kit.msg_ok);
        let mut u = Unit { write_status: 6, ..unit() };
        d.kit_job(&mut u, KitJob::Write(save()));
        assert!(d.view().kit.msg.contains("not now"));
        let mut u = Unit { write_status: 5, ..unit() };
        d.kit_job(&mut u, KitJob::Write(save()));
        assert_eq!(u.sent.borrow().len(), 1, "status 5 on a write is shown, not asked again");
        assert_eq!(d.view().kit.writes_done, 3);
    }

    #[test]
    fn a_pending_job_that_never_ends_is_reported() {
        let mut d = WeditDriver::with_pause(|_| {});
        let mut u = Unit { states_until_done: u32::MAX, ..unit() };
        d.kit_job(&mut u, KitJob::Write(save()));
        assert!(d.view().kit.msg.contains("not reported the outcome"));
    }

    #[test]
    fn an_older_dn2_is_told_apart() {
        let mut d = WeditDriver::with_pause(|_| {});
        let mut u = Unit { answer: false, ..unit() };
        d.kit_job(&mut u, KitJob::State);
        assert_eq!(d.view().kit.supported, Some(false));
        assert_eq!(d.view().kit.msg, NEEDS_20);
        assert!(!d.take_link_dead(), "a missing command is not a dead link");
        d.kit_job(&mut u, KitJob::Write(save()));
        assert!(d.view().kit.msg.contains(NEEDS_20));
        assert_eq!(u.sent.borrow().len(), 2, "one STATE, one SAVE: no retry");
    }
}
