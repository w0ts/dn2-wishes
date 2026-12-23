// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The app's side of dn2-wishes live command 90 WISHES EDIT (wishmidi `wedit`, `design/wishes-edit-wire.md`): READ a
//! track, SET one item (a knob drag is coalesced), keep the NOTICES lease while the app runs, re-READ the tracks a
//! push 91 names, and publish what the UI shows. It runs on the app's one MIDI worker (`midi.rs`, `Cmd::Wedit`):
//! the port stays the worker's.
//!
//! - [`WeditDriver`]: pure of threads and of the port (tests drive it over a simulated unit).
//! - [`WeditWorker`]: the worker's side (owns the driver, publishes into [`WeditShared`]).
//! - [`WeditClient`]: the UI's side. `Midi::wedit` is the app's one. `view()` answers the latest states, the pending
//!   tickets and the last reason; `kit_poll_should_skip()` is the hook for the `0e` kit poller.
//!
//! Nothing here asks for live control: command 90 has its own lease (NOTICES) and its own status list.

use crate::midi::{Cmd, Midi};

use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};
use wishmidi::frame::Reply;
use wishmidi::live::{self, LiveError, LiveRequest, LiveStatus};
use wishmidi::wedit::{Area, NoticesAck, Reason, SetAck, Status, WeditError, WeditItem, WeditState, ACTIVE_TRACK, NO_GEN_CHECK};
use wishmidi::{supports_wedit, Error, LiveWire, Push, PushWire, Seq, Wire, WishesLink};

/// The NOTICES lease asked for, and how often it is renewed (half of it).
pub const NOTICES_LEASE_S: u16 = 60;
pub const NOTICES_RENEW: Duration = Duration::from_secs(30);
/// A failed renewal is tried again after this.
pub const NOTICES_RETRY: Duration = Duration::from_secs(5);
/// At most one SET per item per this long; the last value wins.
pub const SET_GAP: Duration = Duration::from_millis(30);
/// A READ answered status 5: ask again after this, at most [`MAX_READ_TRIES`] times in all.
pub const READ_RETRY_GAP: Duration = Duration::from_millis(50);
pub const MAX_READ_TRIES: u32 = 10;
/// A ticket the DN2 never reported (it kept only the last 8) is forgotten after this.
pub const PENDING_EXPIRY: Duration = Duration::from_secs(5);
/// A SET this recent counts as "a drag runs" for the kit poller even when the UI did not say so.
pub const DRAG_HOLD: Duration = Duration::from_millis(400);
/// The worker's longest sleep between passes.
pub const IDLE_WAIT: Duration = Duration::from_millis(250);
const PENDING_MAX: usize = 64;
/// A queue entry is remembered this long after its SET, so the next one is spaced by [`SET_GAP`].
const QUEUE_KEEP: Duration = Duration::from_secs(1);

/// A SET the DN2 queued and has not yet reported on.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PendingSet {
    pub ticket: u8,
    /// 0..=15, or 255 for a kit FX item.
    pub track: u8,
    pub item: WeditItem,
    pub value: u16,
    pub sent: Instant,
}

/// How a SET ended on the DN2.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SetResult {
    pub ticket: u8,
    pub track: u8,
    pub item: WeditItem,
    pub value: u16,
    pub reason: Reason,
}

impl SetResult {
    /// For the UI's line: "FILTER 2 FREQ: the track is locked on the DN2".
    pub fn text(&self) -> String {
        format!("{}: {}", self.item.name(), self.reason.text())
    }
}

/// What the UI reads.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct WeditView {
    /// `None` until the DN2's live protocol is read; `Some(false)` = no command 90 (Wishes older than protocol 19).
    pub supported: Option<bool>,
    /// Whether the DN2 answers Wishes' live control at all: `Some(false)` when LIVE STATUS gets no answer (stock 1.12: the
    /// app then hides what only Wishes has), `None` before it was asked.
    pub wishes: Option<bool>,
    /// The latest READ of each track.
    pub tracks: [Option<WeditState>; 16],
    /// SETs the DN2 queued and has not reported on.
    pub pending: Vec<PendingSet>,
    /// The latest SET to end, whatever its reason.
    pub last_reason: Option<SetResult>,
    /// The latest SET that ended with a reason that is not fine (not done, not superseded).
    pub last_problem: Option<SetResult>,
    /// The NOTICES lease is on (the DN2 said so).
    pub notices_on: bool,
    /// The last refusal or failure in words; empty when all went well.
    pub msg: String,
    /// Each track's live routes (MATRIX EDIT LIST, command 88), when read.
    pub mx: [Option<wishmidi::mxedit::MxList>; 16],
    /// The last route edit's outcome or failure in words; empty before any.
    pub mx_msg: String,
    /// The DN2's kit and preset store (commands 92 / 93), when read.
    pub kit: Arc<kit::KitView>,
    /// Counts every change of this view.
    pub rev: u64,
}

impl WeditView {
    pub fn track(&self, t: u8) -> Option<&WeditState> {
        self.tracks.get(t as usize).and_then(Option::as_ref)
    }
}

struct Queued {
    track: u8,
    item: WeditItem,
    value: u16,
    last_sent: Option<Instant>,
    dirty: bool,
}

pub struct WeditDriver {
    seq: Seq,
    view: WeditView,
    queue: Vec<Queued>,
    /// Tracks to READ again (a push named them, a drag ended).
    want_read: u16,
    touched: u16,
    touched_kit: bool,
    /// Tracks (and the kit) with a SET of ours sent since their last READ, or still on its way at that READ.
    run: u16,
    run_kit: bool,
    /// The kit's generation from the last READ of any track.
    kit_gen: Option<u8>,
    /// While `Some`, the NOTICES lease is wanted; the next renewal is due then.
    notices_due: Option<Instant>,
    link_dead: bool,
    changed: bool,
    pause: fn(Duration),
}

impl Default for WeditDriver {
    fn default() -> Self {
        Self::new()
    }
}

impl WeditDriver {
    pub fn new() -> Self {
        Self::with_pause(std::thread::sleep)
    }

    /// `pause` is the wait between a READ's retries (the tests give a no-op).
    pub fn with_pause(pause: fn(Duration)) -> Self {
        WeditDriver { seq: Seq::new(), view: WeditView::default(), queue: Vec::new(), want_read: 0, touched: 0, touched_kit: false, run: 0, run_kit: false, kit_gen: None, notices_due: None, link_dead: false, changed: false, pause }
    }

    pub fn view(&self) -> &WeditView {
        &self.view
    }

    /// The view changed since the last call (publish it).
    pub fn take_changed(&mut self) -> bool {
        std::mem::take(&mut self.changed)
    }

    /// The port did not answer (reopen it at the next request).
    /// Drops every READ, queued SET and pending ticket: after a DN2 boot (or a lost link) the generations and tickets
    /// of before mean nothing (wishes: gens are not reset to a fixed value at boot; a boot = a fresh READ).
    pub fn forget(&mut self) {
        self.view.tracks = Default::default();
        self.view.mx = Default::default();
        self.view.kit = Default::default();
        self.view.pending.clear();
        self.queue.clear();
        self.want_read = 0;
        (self.run, self.run_kit, self.kit_gen) = (0, false, None);
        self.touch();
    }

    pub fn take_link_dead(&mut self) -> bool {
        std::mem::take(&mut self.link_dead)
    }

    pub fn notices_held(&self) -> bool {
        self.notices_due.is_some()
    }

    pub fn set_msg(&mut self, m: impl Into<String>) {
        let m = m.into();
        if self.view.msg != m {
            self.view.msg = m;
            self.touch();
        }
    }

    fn touch(&mut self) {
        self.view.rev += 1;
        self.changed = true;
    }

    fn ask<W: LiveWire>(&mut self, w: &mut W, make: impl FnOnce(u16) -> Result<LiveRequest, LiveError>) -> Result<Reply, String> {
        let req = make(self.seq.next()).map_err(|e| e.to_string())?;
        match w.exchange_live(&req) {
            Ok(Some(r)) => Ok(r),
            Ok(None) => {
                self.link_dead = true;
                Err("DN2: no answer to live control (stock firmware, or another program holds the MIDI port)".into())
            }
            Err(Error::NoPort { .. }) => {
                self.link_dead = true;
                Err("DN2: no MIDI port".into())
            }
            Err(e) => {
                self.link_dead = true;
                Err(format!("DN2: {e}"))
            }
        }
    }

    /// The live protocol is read (LIVE STATUS needs no live control) and, from protocol 19, the NOTICES lease is taken.
    pub fn start<W: LiveWire + Wire>(&mut self, w: &mut W, now: Instant) {
        self.forget();
        let r = match self.ask(w, LiveRequest::status) {
            Ok(r) => r,
            Err(e) => {
                // no answer at all over a working link: a DN2 without Wishes (stock 1.12). Expected, not an error: no
                // message (the User, 2026-12-21: "when connected to dn2 stock it should not display an error message")
                if e.starts_with("DN2: no answer") {
                    return self.found_stock();
                }
                return self.set_msg(e);
            }
        };
        // status 2 to LIVE STATUS is not enough to tell (2026-12-21, read in the firmware sources):
        // - stock 1.12 under Multitone stage 1: its debug channel (multitone kit/csrc/multitone/s1dbg.c, head 3 from
        //   Multitone 1.0.1) answers every 7D 01 command but the test channel's (33..43, 80) with status 2: LIVE,
        //   USB MODE and HELLO too (what the User's "stock" DN2 said: "LIVE refused");
        // - a Wishes build from before live control (sampler/link.c smp_rx before 2026-11-23) answers LIVE with 2 too,
        //   but HELLO (1) with 0 and its link protocol, as every Wishes build does.
        // Every Wishes with live control answers LIVE STATUS (sub 0) with 0, REMOTE CONTROL on or off (livectl/live.c).
        // So HELLO decides: 0 = Wishes, 2 or nothing = stock.
        if r.status == live::ST_ARGS {
            return match wishmidi::hello(w, &mut self.seq) {
                Ok(_) => self.found_wishes_without_live(),
                Err(Error::Status { .. } | Error::NoAnswer(_)) => self.found_stock(),
                Err(e) => self.set_msg(format!("DN2: {e}")),
            };
        }
        if self.view.wishes != Some(true) {
            self.view.wishes = Some(true);
            self.touch();
        }
        if r.status != live::ST_OK {
            return self.set_msg(live::status_text(live::CMD_LIVE, r.status));
        }
        let Some(s) = LiveStatus::decode(&r.data) else { return self.set_msg("DN2: LIVE STATUS too short") };
        let ok = supports_wedit(s.proto);
        if self.view.supported != Some(ok) {
            self.view.supported = Some(ok);
            self.touch();
        }
        if !ok {
            return self.set_msg(format!("DN2: live protocol {}: editing needs {} (update Wishes on the DN2)", s.proto, wishmidi::wedit::MIN_PROTO_WEDIT));
        }
        self.renew_notices(w, now);
    }

    /// The DN2 runs stock firmware: the app shows stock's parts only, and says nothing about the Wishes it lacks.
    fn found_stock(&mut self) {
        if self.view.wishes != Some(false) {
            self.view.wishes = Some(false);
            self.touch();
        }
        self.set_msg("");
    }

    /// A Wishes build older than live control: Wishes' parts show (read from its records), nothing can be edited.
    fn found_wishes_without_live(&mut self) {
        if self.view.wishes != Some(true) || self.view.supported != Some(false) {
            self.view.wishes = Some(true);
            self.view.supported = Some(false);
            self.touch();
        }
        self.set_msg(format!("DN2: this Wishes has no live control: editing needs live protocol {} (update Wishes on the DN2)", wishmidi::wedit::MIN_PROTO_WEDIT));
    }

    fn renew_notices<W: LiveWire>(&mut self, w: &mut W, now: Instant) {
        let r = self.ask(w, |s| LiveRequest::wedit_notices(s, NOTICES_LEASE_S));
        let ack = r.and_then(|r| match Status::from_byte(r.status) {
            Status::Ok => NoticesAck::decode(&r.data).ok_or_else(|| "DN2: NOTICES answer too short".to_string()),
            s => Err(s.text()),
        });
        match ack {
            Ok(a) => {
                self.notices_due = Some(now + NOTICES_RENEW);
                if self.view.notices_on != a.on {
                    self.view.notices_on = a.on;
                    self.touch();
                }
                if self.view.msg.starts_with("NOTICES") {
                    self.set_msg("");
                }
            }
            Err(e) => {
                self.notices_due = Some(now + NOTICES_RETRY);
                self.set_msg(format!("NOTICES: {e}"));
            }
        }
    }

    /// The lease is given back (NOTICES 0): the app is quitting, or editing is off.
    pub fn stop<W: LiveWire>(&mut self, w: &mut W) {
        if self.notices_due.take().is_none() {
            return;
        }
        let _ = self.ask(w, |s| LiveRequest::wedit_notices(s, 0));
        if self.view.notices_on {
            self.view.notices_on = false;
            self.touch();
        }
    }

    /// READ one track (0..=15, or 255 = the DN2's active one) into the view; status 5 is asked again after
    /// [`READ_RETRY_GAP`], at most [`MAX_READ_TRIES`] times.
    pub fn read<W: LiveWire>(&mut self, w: &mut W, track: u8, now: Instant) -> Result<(), String> {
        for _ in 0..MAX_READ_TRIES {
            let r = self.ask(w, |s| LiveRequest::wedit_read(s, track))?;
            match Status::from_byte(r.status) {
                Status::Ok => {
                    let st = WeditState::decode(&r.data).ok_or("DN2: WISHES EDIT READ answer too short")?;
                    self.store(st, now);
                    return Ok(());
                }
                Status::AskAgain => (self.pause)(READ_RETRY_GAP),
                s => return Err(s.text()),
            }
        }
        Err(format!("DN2: track {} is still being read after {MAX_READ_TRIES} tries", track.wrapping_add(1)))
    }

    fn store(&mut self, st: WeditState, now: Instant) {
        let t = st.track;
        if t > 15 {
            return;
        }
        self.want_read &= !(1 << t);
        self.reconcile(&st, now);
        // a SET still on its way moves the generation after this READ: it stays a run of ours
        let waits = |kit: bool| self.view.pending.iter().any(|p| (p.item.area() == Area::KitFx) == kit && (kit || p.track == t));
        let (track_waits, kit_waits) = (waits(false), waits(true));
        self.run = self.run & !(1 << t) | (track_waits as u16) << t;
        self.run_kit = kit_waits;
        self.kit_gen = Some(st.kit_gen);
        self.view.tracks[t as usize] = Some(st);
        self.touch();
    }

    /// Tickets in this READ's last 8 end their pending SETs; a ticket that never shows up is forgotten after a while.
    fn reconcile(&mut self, st: &WeditState, now: Instant) {
        let mut ended = Vec::new();
        self.view.pending.retain(|p| {
            if p.track != st.track && p.track != ACTIVE_TRACK {
                return true;
            }
            match st.result_of(p.ticket) {
                Some(reason) => {
                    ended.push(SetResult { ticket: p.ticket, track: p.track, item: p.item, value: p.value, reason });
                    false
                }
                None => now.saturating_duration_since(p.sent) < PENDING_EXPIRY,
            }
        });
        for r in ended {
            // now and then "done" comes one READ before the new value (measured 2026-12-19): read once more, or the knob
            // would stay at the old one
            if r.reason == Reason::Done && st.track < 16 && crate::wedit_ui::state_value(st, r.item) != Some(r.value) {
                self.want_read |= 1 << st.track;
            }
            if !r.reason.is_fine() {
                self.view.last_problem = Some(r.clone());
            }
            self.view.last_reason = Some(r);
        }
    }

    /// A SET from the UI. A value outside the static range is refused here (the DN2 would answer status 2); the rest is
    /// queued: one SET per item per [`SET_GAP`], the last value wins. Call [`WeditDriver::flush`] (or `tick`) after.
    pub fn queue_set(&mut self, track: u8, item: WeditItem, value: u16) -> Result<(), WeditError> {
        let checked = match self.view.track(track) {
            Some(st) => item.check_for(value, st),
            None => item.check(value),
        };
        if let Err(e) = checked {
            self.set_msg(e.to_string());
            return Err(e);
        }
        let track = if item.area() == Area::KitFx { ACTIVE_TRACK } else { track };
        match self.queue.iter_mut().find(|q| q.track == track && q.item == item) {
            Some(q) => {
                q.value = value;
                q.dirty = true;
            }
            None => self.queue.push(Queued { track, item, value, last_sent: None, dirty: true }),
        }
        Ok(())
    }

    /// The base gen a SET carries: the track gen of the last READ (areas 0..=4), the kit gen (area 5), or no check. Only
    /// the first SET after a READ is checked: our own SETs move the generation, and the DN2 counts them as one run from
    /// where the run began, not from a READ in its middle, so a later one would be refused as stale (measured 2026-12-19).
    fn base_gen(&self, track: u8, item: WeditItem) -> u8 {
        if item.area() == Area::KitFx {
            return self.kit_gen.filter(|_| !self.run_kit).unwrap_or(NO_GEN_CHECK);
        }
        if track < 16 && self.run & 1 << track != 0 {
            return NO_GEN_CHECK;
        }
        self.view.track(track).map_or(NO_GEN_CHECK, |s| s.track_gen)
    }

    /// Sends every queued SET whose item has not been sent in the last [`SET_GAP`].
    pub fn flush<W: LiveWire>(&mut self, w: &mut W, now: Instant) {
        for i in 0..self.queue.len() {
            let q = &self.queue[i];
            if !q.dirty || q.last_sent.is_some_and(|t| now.saturating_duration_since(t) < SET_GAP) {
                continue;
            }
            let (track, item, value) = (q.track, q.item, q.value);
            let gen = self.base_gen(track, item);
            self.queue[i].last_sent = Some(now);
            let r = self.ask(w, |s| LiveRequest::wedit_set(s, track, item, value, gen));
            match r {
                Ok(r) => match Status::from_byte(r.status) {
                    Status::Ok => match SetAck::decode(&r.data) {
                        Some(ack) => {
                            self.queue[i].dirty = false;
                            self.pending_add(PendingSet { ticket: ack.ticket, track, item, value, sent: now });
                            if item.area() == Area::KitFx {
                                self.run_kit = true;
                            } else if track < 16 {
                                self.run |= 1 << track;
                            }
                            self.mark_touched(track);
                        }
                        None => {
                            self.queue[i].dirty = false;
                            self.set_msg("DN2: WISHES EDIT SET answer too short");
                        }
                    },
                    // the queue of 8 is full: the same value is asked again after the gap
                    Status::AskAgain => {}
                    s => {
                        self.queue[i].dirty = false;
                        self.set_msg(s.text());
                    }
                },
                Err(e) => {
                    self.queue[i].dirty = false;
                    self.set_msg(e);
                }
            }
        }
        self.queue.retain(|q| q.dirty || q.last_sent.is_some_and(|t| now.saturating_duration_since(t) < QUEUE_KEEP));
    }

    fn pending_add(&mut self, p: PendingSet) {
        if self.view.pending.len() >= PENDING_MAX {
            self.view.pending.remove(0);
        }
        self.view.pending.push(p);
        self.touch();
    }

    fn mark_touched(&mut self, track: u8) {
        if track < 16 {
            self.touched |= 1 << track;
        } else {
            self.touched_kit = true;
        }
    }

    fn known_mask(&self) -> u16 {
        self.view.tracks.iter().enumerate().fold(0u16, |m, (t, s)| if s.is_some() { m | (1 << t) } else { m })
    }

    /// A push 91: the tracks it names (all known ones when the kit changed) are READ again.
    pub fn on_push(&mut self, p: &Push) {
        let known = self.known_mask();
        self.want_read |= p.changed & known;
        if p.kit_changed {
            self.want_read |= known;
        }
    }

    /// A drag ended: the tracks it touched are READ once (the kit's values come with any track's READ).
    pub fn end_drag(&mut self) {
        self.want_read |= std::mem::take(&mut self.touched);
        if std::mem::take(&mut self.touched_kit) {
            let known = self.known_mask();
            if known != 0 {
                self.want_read |= 1 << known.trailing_zeros();
            }
        }
    }

    /// Something is due at `now` (the worker opens the port only then).
    pub fn io_due(&self, now: Instant, dragging: bool) -> bool {
        self.queue.iter().any(|q| q.dirty && q.last_sent.is_none_or(|t| now.saturating_duration_since(t) >= SET_GAP))
            || self.notices_due.is_some_and(|t| now >= t)
            || self.reads_due(dragging)
    }

    fn reads_due(&self, dragging: bool) -> bool {
        !dragging && self.readable() != 0
    }

    /// The tracks to READ now: not a track with a SET still waiting in the queue.
    fn readable(&self) -> u16 {
        let busy = self.queue.iter().filter(|q| q.dirty).fold(0u16, |m, q| if q.track < 16 { m | (1 << q.track) } else { m });
        self.want_read & !busy
    }

    /// How long the worker may sleep before something is due.
    pub fn next_wait(&self, now: Instant, dragging: bool) -> Duration {
        let mut wait = IDLE_WAIT;
        for q in self.queue.iter().filter(|q| q.dirty) {
            let due = q.last_sent.map_or(Duration::ZERO, |t| (t + SET_GAP).saturating_duration_since(now));
            wait = wait.min(due.max(Duration::from_millis(1)));
        }
        if self.reads_due(dragging) {
            wait = wait.min(Duration::from_millis(10));
        }
        if let Some(t) = self.notices_due {
            wait = wait.min(t.saturating_duration_since(now).max(Duration::from_millis(1)));
        }
        wait
    }

    /// One worker pass: due SETs, the lease renewal, the READs a push or a drag's end asked for.
    pub fn tick<W: LiveWire>(&mut self, w: &mut W, now: Instant, dragging: bool) {
        self.flush(w, now);
        if self.notices_due.is_some_and(|t| now >= t) {
            self.renew_notices(w, now);
        }
        if dragging {
            return;
        }
        let todo = self.readable();
        for t in (0..16u8).filter(|t| todo & (1 << t) != 0) {
            if let Err(e) = self.read(w, t, now) {
                self.want_read &= !(1 << t);
                self.set_msg(e);
            }
        }
    }
}

/// What the UI asks of the worker.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum WeditJob {
    /// Read the live protocol and take the NOTICES lease (kept until `Stop` or quit).
    Start,
    Stop,
    Read { track: u8 },
    Set { track: u8, item: WeditItem, value: u16 },
    /// A drag ended: READ what it touched, once.
    EndDrag,
    /// MATRIX EDIT (88): LIST a track's routes; send one route edit, then LIST until its reason is back.
    MxList { track: u8 },
    MxEdit { track: u8, edit: wishmidi::mxedit::MxEdit },
    /// KIT (92) and PRESET STORE (93): reads, and the writes the User confirmed.
    Kit(kit::KitJob),
}

/// Where the client sends its jobs: the app's MIDI worker (tests record them).
pub trait WeditSink {
    fn send_wedit(&self, job: WeditJob);
}

impl WeditSink for Midi {
    fn send_wedit(&self, job: WeditJob) {
        self.send(Cmd::Wedit(job));
    }
}

/// What the worker and the UI share.
pub struct WeditShared {
    view: Mutex<WeditView>,
    dragging: AtomicBool,
    last_set_ms: AtomicU64,
    epoch: Instant,
}

impl WeditShared {
    fn ms(&self) -> u64 {
        self.epoch.elapsed().as_millis() as u64 + 1
    }
}

/// The UI's side: cheap to clone, thread safe.
#[derive(Clone)]
pub struct WeditClient {
    shared: Arc<WeditShared>,
}

impl Default for WeditClient {
    fn default() -> Self {
        Self::new()
    }
}

impl WeditClient {
    pub fn new() -> Self {
        WeditClient { shared: Arc::new(WeditShared { view: Mutex::new(WeditView::default()), dragging: AtomicBool::new(false), last_set_ms: AtomicU64::new(0), epoch: Instant::now() }) }
    }

    /// The latest view (a copy).
    pub fn view(&self) -> WeditView {
        self.shared.view.lock().unwrap_or_else(|e| e.into_inner()).clone()
    }

    /// The latest READ of one track.
    pub fn track(&self, t: u8) -> Option<WeditState> {
        self.shared.view.lock().unwrap_or_else(|e| e.into_inner()).track(t).cloned()
    }

    /// The `0e` kit poller skips its periodic read while this is true (wishes' W2 advice): a drag runs, or a SET went
    /// out in the last [`DRAG_HOLD`]. The release reads once (`end_drag`).
    pub fn kit_poll_should_skip(&self) -> bool {
        if self.shared.dragging.load(Ordering::Relaxed) {
            return true;
        }
        let last = self.shared.last_set_ms.load(Ordering::Relaxed);
        last != 0 && self.shared.ms().saturating_sub(last) < DRAG_HOLD.as_millis() as u64
    }

    /// The UI says a drag starts (true) or is over (false: prefer [`WeditClient::end_drag`]).
    pub fn set_dragging(&self, on: bool) {
        self.shared.dragging.store(on, Ordering::Relaxed);
    }

    pub fn start(&self, sink: &impl WeditSink) {
        sink.send_wedit(WeditJob::Start);
    }

    pub fn stop(&self, sink: &impl WeditSink) {
        sink.send_wedit(WeditJob::Stop);
    }

    pub fn read(&self, sink: &impl WeditSink, track: u8) {
        sink.send_wedit(WeditJob::Read { track });
    }

    /// SET one item. A value the DN2 would refuse (status 2) is refused here, with the reason in words, and nothing is
    /// sent. A drag calls this on every change: the worker sends at most one SET per item per 30 ms.
    pub fn set(&self, sink: &impl WeditSink, track: u8, item: WeditItem, value: u16) -> Result<(), WeditError> {
        match self.track(track) {
            Some(st) => item.check_for(value, &st)?,
            None => item.check(value)?,
        }
        self.shared.last_set_ms.store(self.shared.ms(), Ordering::Relaxed);
        sink.send_wedit(WeditJob::Set { track, item, value });
        Ok(())
    }

    /// LIST a track's live routes (command 88).
    pub fn mx_list(&self, sink: &impl WeditSink, track: u8) {
        sink.send_wedit(WeditJob::MxList { track });
    }

    /// One route edit (command 88); the view's `mx_msg` says how it ended.
    pub fn mx_edit(&self, sink: &impl WeditSink, track: u8, edit: wishmidi::mxedit::MxEdit) {
        sink.send_wedit(WeditJob::MxEdit { track, edit });
    }

    /// The kit and preset store as the DN2 last told (a cheap copy).
    pub fn kit(&self) -> Arc<kit::KitView> {
        self.shared.view.lock().unwrap_or_else(|e| e.into_inner()).kit.clone()
    }

    /// A read of the kit store (STATE, a LIST page).
    pub fn kit_read(&self, sink: &impl WeditSink, job: kit::KitJob) {
        debug_assert!(!matches!(job, kit::KitJob::Write(_)));
        sink.send_wedit(WeditJob::Kit(job));
    }

    /// A write: only after the User's yes in the app's confirm dialog (`kit_confirm`).
    pub fn kit_write(&self, sink: &impl WeditSink, write: kit::KitWrite) {
        sink.send_wedit(WeditJob::Kit(kit::KitJob::Write(write)));
    }

    /// The drag is over: the kit poller may read again, and the touched tracks are READ once.
    pub fn end_drag(&self, sink: &impl WeditSink) {
        self.shared.dragging.store(false, Ordering::Relaxed);
        self.shared.last_set_ms.store(0, Ordering::Relaxed);
        sink.send_wedit(WeditJob::EndDrag);
    }
}

/// The worker's side; lives in `midi.rs`'s worker thread.
pub struct WeditWorker {
    driver: WeditDriver,
    shared: Arc<WeditShared>,
}

impl WeditWorker {
    pub fn new(client: &WeditClient) -> Self {
        WeditWorker { driver: WeditDriver::new(), shared: client.shared.clone() }
    }

    fn dragging(&self) -> bool {
        self.shared.dragging.load(Ordering::Relaxed)
    }

    /// How long the worker's loop may wait for its next command.
    pub fn next_wait(&self) -> Duration {
        self.driver.next_wait(Instant::now(), self.dragging())
    }

    pub fn handle(&mut self, link: &mut Option<WishesLink>, job: WeditJob, ctx: &egui::Context) {
        let now = Instant::now();
        match job {
            WeditJob::Stop => self.run(link, |d, w| d.stop(w)),
            WeditJob::EndDrag => {
                self.driver.end_drag();
                self.run(link, |d, w| d.tick(w, now, false));
            }
            WeditJob::Start => self.run(link, |d, w| d.start(w, now)),
            job => {
                if self.driver.view().supported.is_none() {
                    self.run(link, |d, w| d.start(w, now));
                }
                if self.driver.view().supported == Some(true) {
                    match job {
                        WeditJob::Read { track } => self.run(link, |d, w| {
                            if let Err(e) = d.read(w, track, now) {
                                d.set_msg(e);
                            }
                        }),
                        WeditJob::MxList { track } => self.run(link, |d, w| {
                            if let Err(e) = d.mx_list(w, track) {
                                d.set_mx_msg(e);
                            }
                        }),
                        WeditJob::MxEdit { track, edit } => self.run(link, |d, w| d.mx_edit(w, track, edit)),
                        WeditJob::Kit(k) => self.run(link, |d, w| d.kit_job(w, k)),
                        WeditJob::Set { track, item, value } => {
                            let _ = self.driver.queue_set(track, item, value);
                            self.run(link, |d, w| d.flush(w, now));
                        }
                        _ => {}
                    }
                } else if matches!(job, WeditJob::Kit(_)) {
                    self.driver.kit_needs_20();
                }
            }
        }
        self.publish(ctx);
    }

    /// Every worker pass: pushes in, due SETs out, the lease, the READs.
    pub fn tick(&mut self, link: &mut Option<WishesLink>, ctx: &egui::Context) {
        if let Some(l) = link.as_mut().filter(|_| self.driver.notices_held()) {
            if let Ok(frames) = l.poll_pushes(Duration::ZERO) {
                for p in frames.iter().filter_map(Push::from_reply) {
                    self.driver.on_push(&p);
                }
            }
        }
        let (now, dragging) = (Instant::now(), self.dragging());
        if self.driver.io_due(now, dragging) {
            self.run(link, |d, w| d.tick(w, now, dragging));
        }
        self.publish(ctx);
    }

    /// The app quits: the lease is given back.
    pub fn shutdown(&mut self, link: &mut Option<WishesLink>) {
        if let Some(l) = link.as_mut() {
            self.driver.stop(l);
        }
    }

    fn run(&mut self, link: &mut Option<WishesLink>, f: impl FnOnce(&mut WeditDriver, &mut WishesLink)) {
        match open(link) {
            Ok(w) => f(&mut self.driver, w),
            Err(e) => self.driver.set_msg(format!("DN2: {e}")),
        }
        if self.driver.take_link_dead() {
            // opened afresh at the next request (a dead handle after the DN2's re-enumeration); a re-enumeration may
            // be a boot: what was read before is forgotten
            *link = None;
            self.driver.forget();
        }
    }

    fn publish(&mut self, ctx: &egui::Context) {
        if self.driver.take_changed() {
            *self.shared.view.lock().unwrap_or_else(|e| e.into_inner()) = self.driver.view().clone();
            ctx.request_repaint();
        }
    }
}

fn open(link: &mut Option<WishesLink>) -> Result<&mut WishesLink, Error> {
    if link.is_none() {
        *link = Some(WishesLink::open()?);
    }
    link.as_mut().ok_or_else(|| Error::Midi("no MIDI port".to_string()))
}

mod mx;
pub mod kit;

#[cfg(test)]
mod tests {
    use super::*;
    use std::cell::RefCell;
    use wishmidi::frame;
    use wishmidi::wedit::{EnvItem, F2Item, FxSlot, InsertField, KitItem};

    /// A simulated DN2 answering command 90 as the doc says.
    struct Unit {
        proto: u8,
        /// READ answers status 5 this many times first.
        busy_reads: u32,
        /// SET answers status 5 this many times first.
        busy_sets: u32,
        next_ticket: u8,
        /// Every request seen: (cmd, op, args after the op).
        log: Vec<(u8, u8, Vec<u8>)>,
        /// What READ shows: tickets ended (ticket, reason), newest first.
        results: Vec<(u8, u8)>,
        notices_on: bool,
        lease: u16,
        gen: u8,
        /// The generation rule of wishes' wedit.c: each SET is applied at once and moves the generation; `(own, base)`.
        run: Option<(u8, u8)>,
        /// HELLOs asked.
        hellos: u32,
    }

    impl Unit {
        fn new() -> Self {
            Unit { proto: 19, busy_reads: 0, busy_sets: 0, next_ticket: 1, log: vec![], results: vec![], notices_on: false, lease: 0, gen: 9, run: None, hellos: 0 }
        }

        fn sets(&self) -> Vec<Vec<u8>> {
            self.log.iter().filter(|(c, o, _)| *c == 90 && *o == 1).map(|(_, _, a)| a.clone()).collect()
        }

        fn ops(&self, op: u8) -> usize {
            self.log.iter().filter(|(c, o, _)| *c == 90 && *o == op).count()
        }

        fn read_data(&self, track: u8) -> Vec<u8> {
            let mut d = vec![0u8; 88];
            d[0] = 1;
            d[2] = track;
            d[3] = self.gen;
            d[4] = 4;
            for (k, (t, r)) in self.results.iter().take(8).enumerate() {
                d[7 + 2 * k] = *t;
                d[8 + 2 * k] = *r;
            }
            d[87] = self.notices_on as u8;
            d
        }
    }

    impl Wire for Unit {
        fn exchange(&mut self, r: &wishmidi::Request) -> Result<Option<Reply>, Error> {
            self.hellos += 1;
            Ok(Some(Reply { seq: r.seq(), cmd: r.cmd(), status: 0, data: vec![0, 3] }))
        }
    }

    impl LiveWire for Unit {
        fn exchange_live(&mut self, req: &LiveRequest) -> Result<Option<Reply>, Error> {
            let b = frame::unpack7(&req.bytes()[6..req.bytes().len() - 1]);
            let (seq, cmd) = (u16::from_be_bytes([b[0], b[1]]), b[2]);
            let rep = |status: u8, data: Vec<u8>| Ok(Some(Reply { seq, cmd, status, data }));
            if cmd == 44 {
                let mut d = vec![0u8; 131];
                d[0] = self.proto;
                return rep(0, d);
            }
            assert_eq!(cmd, 90, "only 44 and 90 are sent");
            if self.proto < 19 {
                return rep(2, vec![]);
            }
            let op = b[3];
            self.log.push((cmd, op, b[4..].to_vec()));
            match op {
                0 if self.busy_reads > 0 => {
                    self.busy_reads -= 1;
                    rep(5, vec![])
                }
                0 => rep(0, self.read_data(if b[4] == 255 { 2 } else { b[4] })),
                1 if self.busy_sets > 0 => {
                    self.busy_sets -= 1;
                    rep(5, vec![])
                }
                1 => {
                    let t = self.next_ticket;
                    self.next_ticket += 1;
                    if let Some((own, base)) = self.run {
                        let g = b[9];
                        let stale = g != NO_GEN_CHECK && g != self.gen && !(self.gen == own && g == base);
                        self.results.insert(0, (t, if stale { 13 } else { 0 }));
                        if !stale {
                            let base = if own == self.gen { base } else { self.gen };
                            self.gen += 1;
                            self.run = Some((self.gen, base));
                        }
                    }
                    rep(0, vec![1, 1, t, 1, b[4]])
                }
                2 => {
                    let lease = u16::from_be_bytes([b[4], b[5]]);
                    self.lease = lease;
                    self.notices_on = lease != 0;
                    rep(0, vec![1, 2, b[4], b[5], self.notices_on as u8])
                }
                _ => rep(2, vec![]),
            }
        }
    }

    fn t0() -> Instant {
        Instant::now()
    }

    fn driver() -> WeditDriver {
        WeditDriver::with_pause(|_| {})
    }

    const FREQ: WeditItem = WeditItem::Filter2(F2Item::Freq);

    #[test]
    fn start_reads_the_protocol_and_takes_the_lease() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        d.start(&mut u, now);
        assert_eq!(d.view().supported, Some(true));
        assert!(d.view().notices_on && d.notices_held());
        assert_eq!(u.lease, NOTICES_LEASE_S);
        assert_eq!(u.log[0], (90, 2, vec![0, 60]));
        // renewed at half the lease: not before, once after
        d.tick(&mut u, now + Duration::from_secs(29), false);
        assert_eq!(u.ops(2), 1);
        d.tick(&mut u, now + Duration::from_secs(30), false);
        assert_eq!(u.ops(2), 2);
        d.tick(&mut u, now + Duration::from_secs(31), false);
        assert_eq!(u.ops(2), 2);
        d.tick(&mut u, now + Duration::from_secs(60), false);
        assert_eq!(u.ops(2), 3);
        // stop gives it back, once
        d.stop(&mut u);
        assert_eq!((u.lease, d.view().notices_on, d.notices_held()), (0, false, false));
        d.stop(&mut u);
        assert_eq!(u.ops(2), 4);
    }

    #[test]
    fn an_old_wishes_has_no_editing_and_gets_nothing_sent() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        u.proto = 18;
        d.start(&mut u, now);
        assert_eq!(d.view().supported, Some(false));
        assert!(d.view().msg.contains("19") && !d.notices_held());
        assert!(u.log.is_empty());
    }

    #[test]
    fn read_asks_again_on_status_5_and_gives_up_after_10() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        u.busy_reads = 3;
        assert_eq!(d.read(&mut u, 2, now), Ok(()));
        assert_eq!(u.ops(0), 4);
        assert_eq!(d.view().track(2).unwrap().track_gen, 9);
        let mut u = Unit::new();
        u.busy_reads = 99;
        let e = d.read(&mut u, 1, now).unwrap_err();
        assert_eq!(u.ops(0), MAX_READ_TRIES as usize);
        assert!(e.contains("10 tries"), "{e}");
        // a READ of 255 lands on the track the DN2 names
        let mut u = Unit::new();
        d.read(&mut u, 255, now).unwrap();
        assert!(d.view().track(2).is_some());
    }

    #[test]
    fn a_drag_is_coalesced_to_one_set_per_item_per_30_ms_last_value_wins() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        d.read(&mut u, 1, now).unwrap();
        let ms = Duration::from_millis;
        d.queue_set(1, FREQ, 100).unwrap();
        d.flush(&mut u, now);
        assert_eq!(u.sets().len(), 1, "the first goes at once");
        for (k, v) in [(5u64, 200u16), (10, 300), (15, 400), (20, 500)] {
            d.queue_set(1, FREQ, v).unwrap();
            d.flush(&mut u, now + ms(k));
        }
        assert_eq!(u.sets().len(), 1, "nothing inside the 30 ms");
        assert!(d.io_due(now + ms(30), false) && !d.io_due(now + ms(29), false));
        d.tick(&mut u, now + ms(30), false);
        let sets = u.sets();
        assert_eq!(sets.len(), 2);
        assert_eq!(sets[1][3..5], 500u16.to_be_bytes(), "the last value");
        // another item is not held back by the first one
        d.queue_set(1, WeditItem::Filter2(F2Item::Mix), 5).unwrap();
        d.flush(&mut u, now + ms(31));
        assert_eq!(u.sets().len(), 3);
        // the SET carries the track gen of the READ (9) and the item bytes: track 1, area 0, item 8
        assert_eq!(sets[0], vec![1, 0, 8, 0, 100, 9]);
        // the tickets are pending, per set
        assert_eq!(d.view().pending.len(), 3);
    }

    #[test]
    fn our_own_edits_are_never_stale_whenever_a_read_falls_between_them() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        u.run = Some((0xFF, 0));
        d.read(&mut u, 1, now).unwrap();
        for k in 0..12u64 {
            let at = now + Duration::from_millis(40 * k);
            d.queue_set(1, FREQ, 100 + k as u16).unwrap();
            d.flush(&mut u, at);
            if k % 3 == 1 {
                d.read(&mut u, 1, at).unwrap();
            }
        }
        d.read(&mut u, 1, now + Duration::from_secs(1)).unwrap();
        assert_eq!(d.view().last_problem, None);
        assert_eq!(u.gen, 9 + 12, "every one was applied");
        // somebody else's change after our READ is still noticed
        u.gen += 1;
        d.queue_set(1, FREQ, 50).unwrap();
        d.flush(&mut u, now + Duration::from_secs(2));
        assert_eq!(u.results[0].1, 13);
    }

    #[test]
    fn a_done_with_the_old_value_is_read_once_more() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        d.read(&mut u, 1, now).unwrap();
        let shown = crate::wedit_ui::state_value(d.view().track(1).unwrap(), FREQ).unwrap();
        for (sec, value, again) in [(1, shown + 1, true), (2, shown, false)] {
            d.queue_set(1, FREQ, value).unwrap();
            d.flush(&mut u, now + Duration::from_secs(sec));
            let ticket = d.view().pending[0].ticket;
            u.results = vec![(ticket, 0)];
            d.read(&mut u, 1, now).unwrap();
            assert!(d.view().pending.is_empty());
            assert_eq!(d.want_read & 2 != 0, again, "{value}");
            d.want_read = 0;
        }
    }

    #[test]
    fn a_set_with_no_read_has_no_gen_check_and_a_kit_set_goes_to_track_255() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        d.queue_set(3, WeditItem::FxAmount(FxSlot::B), 7).unwrap();
        d.queue_set(3, WeditItem::Kit(KitItem::Reverb), 2).unwrap();
        d.flush(&mut u, now);
        let sets = u.sets();
        assert_eq!(sets[0], vec![3, 3, 1, 0, 7, 0xFF]);
        assert_eq!(sets[1], vec![255, 5, 2, 0, 2, 0xFF]);
        assert_eq!(d.view().pending[1].track, ACTIVE_TRACK);
        // with a READ in hand that shows the kit SET's end, the kit gen (4) is used
        u.results = vec![(2, 0), (1, 0)];
        d.read(&mut u, 3, now).unwrap();
        d.queue_set(3, WeditItem::Kit(KitItem::Delay), 1).unwrap();
        d.flush(&mut u, now + Duration::from_millis(100));
        assert_eq!(u.sets()[2], vec![255, 5, 1, 0, 1, 4]);
    }

    #[test]
    fn a_full_queue_is_asked_again_and_bad_values_never_leave() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        u.busy_sets = 1;
        d.queue_set(0, WeditItem::Filter2(F2Item::G), 5).unwrap();
        d.flush(&mut u, now);
        assert!(d.view().pending.is_empty());
        d.flush(&mut u, now + Duration::from_millis(10));
        assert_eq!(u.sets().len(), 1, "waits out the gap");
        d.flush(&mut u, now + Duration::from_millis(31));
        assert_eq!((u.sets().len(), d.view().pending.len()), (2, 1));
        // out of range or a hole: refused before the queue
        assert!(d.queue_set(0, WeditItem::Insert(InsertField::PGain), 31).is_err());
        assert!(d.queue_set(0, WeditItem::Insert(InsertField::Auto), 5).is_err());
        assert!(d.queue_set(0, WeditItem::Kit(KitItem::DelayP2(0)), 5).is_err());
        assert!(d.queue_set(0, WeditItem::EnvLfo(EnvItem::Rset), 3).is_err());
        d.flush(&mut u, now + Duration::from_secs(1));
        assert_eq!(u.sets().len(), 2);
        assert!(!d.view().msg.is_empty());
    }

    #[test]
    fn a_read_ends_the_tickets_it_lists_and_keeps_the_last_reason() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        d.read(&mut u, 1, now).unwrap();
        d.queue_set(1, FREQ, 10).unwrap();
        d.queue_set(1, WeditItem::Filter2(F2Item::Mix), 10).unwrap();
        d.queue_set(1, WeditItem::Filter2(F2Item::Res), 10).unwrap();
        d.flush(&mut u, now);
        assert_eq!(d.view().pending.len(), 3);
        // ticket 1 done, 2 superseded, 3 locked (reason 10)
        u.results = vec![(3, 10), (2, 16), (1, 0)];
        d.read(&mut u, 1, now + Duration::from_millis(50)).unwrap();
        assert!(d.view().pending.is_empty());
        let last = d.view().last_reason.clone().unwrap();
        assert_eq!((last.ticket, last.reason), (3, Reason::Locked));
        assert_eq!(d.view().last_problem.as_ref().unwrap().text(), "FILTER 2 RES: the track is locked on the DN2");
        // a fine ending does not replace the problem
        d.queue_set(1, FREQ, 20).unwrap();
        d.flush(&mut u, now + Duration::from_millis(100));
        u.results = vec![(4, 0)];
        d.read(&mut u, 1, now + Duration::from_millis(150)).unwrap();
        assert_eq!(d.view().last_reason.as_ref().unwrap().reason, Reason::Done);
        assert_eq!(d.view().last_problem.as_ref().unwrap().reason, Reason::Locked);
        // a ticket that never shows is forgotten after 5 s
        d.queue_set(1, FREQ, 30).unwrap();
        d.flush(&mut u, now + Duration::from_millis(200));
        u.results = vec![];
        d.read(&mut u, 1, now + Duration::from_secs(2)).unwrap();
        assert_eq!(d.view().pending.len(), 1);
        d.read(&mut u, 1, now + Duration::from_secs(6)).unwrap();
        assert!(d.view().pending.is_empty());
    }

    fn push(changed: u16, kit: bool) -> Push {
        Push { seq: 1, changed, kit_changed: kit, track_gen: [0; 16], kit_gen: 0 }
    }

    #[test]
    fn a_push_reads_again_only_the_known_tracks_it_names() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        d.read(&mut u, 1, now).unwrap();
        d.read(&mut u, 2, now).unwrap();
        let reads = u.ops(0);
        // the first push after NOTICES names every track: only the two known ones are read
        d.on_push(&push(0xFFFF, true));
        assert!(d.io_due(now, false));
        d.tick(&mut u, now, false);
        assert_eq!(u.ops(0), reads + 2);
        // track 2 only; track 5 was never read
        d.on_push(&push(0b100100, false));
        d.tick(&mut u, now, false);
        assert_eq!(u.ops(0), reads + 3);
        // a kit change reads every known track
        d.on_push(&push(0, true));
        d.tick(&mut u, now, false);
        assert_eq!(u.ops(0), reads + 5);
        assert!(!d.io_due(now, false));
    }

    #[test]
    fn nothing_is_read_during_a_drag_and_the_release_reads_once() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        d.read(&mut u, 1, now).unwrap();
        d.read(&mut u, 2, now).unwrap();
        let reads = u.ops(0);
        d.queue_set(1, FREQ, 1).unwrap();
        d.queue_set(2, WeditItem::Kit(KitItem::Chorus), 1).unwrap();
        d.flush(&mut u, now);
        d.on_push(&push(0b110, false));
        d.tick(&mut u, now + Duration::from_millis(50), true);
        assert_eq!(u.ops(0), reads, "a drag runs");
        d.end_drag();
        d.tick(&mut u, now + Duration::from_millis(60), false);
        // tracks 1 and 2 (the pushed ones) once each; the kit's read is track 1's
        assert_eq!(u.ops(0), reads + 2);
        d.end_drag();
        assert!(!d.io_due(now + Duration::from_millis(100), false));
    }

    #[test]
    fn a_track_with_a_set_waiting_is_not_read() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        d.read(&mut u, 1, now).unwrap();
        let reads = u.ops(0);
        d.queue_set(1, FREQ, 1).unwrap();
        d.flush(&mut u, now);
        d.queue_set(1, FREQ, 2).unwrap();
        d.on_push(&push(0b10, false));
        d.tick(&mut u, now + Duration::from_millis(10), false);
        assert_eq!(u.ops(0), reads, "the newer SET is still queued");
        d.tick(&mut u, now + Duration::from_millis(30), false);
        assert_eq!(u.ops(0), reads + 1, "sent, then read");
    }

    #[test]
    fn the_worker_sleeps_only_until_something_is_due() {
        let (mut d, mut u, now) = (driver(), Unit::new(), t0());
        assert_eq!(d.next_wait(now, false), IDLE_WAIT);
        d.start(&mut u, now);
        assert_eq!(d.next_wait(now, false), IDLE_WAIT, "the renewal is 30 s away: the idle wait");
        d.read(&mut u, 1, now).unwrap();
        d.queue_set(1, FREQ, 1).unwrap();
        d.flush(&mut u, now);
        d.queue_set(1, FREQ, 2).unwrap();
        let w = d.next_wait(now + Duration::from_millis(10), false);
        assert!(w <= Duration::from_millis(20) && w >= Duration::from_millis(1), "{w:?}");
        d.on_push(&push(0b10, false));
        d.flush(&mut u, now + Duration::from_millis(40));
        assert_eq!(d.next_wait(now + Duration::from_millis(40), false), Duration::from_millis(10));
        assert_eq!(d.next_wait(now + Duration::from_millis(40), true), IDLE_WAIT);
    }

    /// A firmware as each answers 7D 01, read in its sources (2026-12-21): what LIVE STATUS (44) and HELLO (1) get.
    /// `None`: no answer at all.
    struct Fw {
        live: Option<u8>,
        hello: Option<u8>,
        hellos: u32,
    }

    impl Fw {
        /// (a) Multitone stage 1 running stock 1.12: s1dbg.c answers 2 to everything but the test channel.
        fn stage1_stock() -> Self {
            Fw { live: Some(live::ST_ARGS), hello: Some(live::ST_ARGS), hellos: 0 }
        }
        /// Stock 1.12 alone (or under a stage 1 older than Multitone 1.0.1, without the debug channel): silent.
        fn stock_alone() -> Self {
            Fw { live: None, hello: None, hellos: 0 }
        }
        /// (b) A Wishes build from before live control (smp_rx's else: status 2), with its sample link's HELLO.
        fn old_wishes() -> Self {
            Fw { live: Some(live::ST_ARGS), hello: Some(0), hellos: 0 }
        }
    }

    impl LiveWire for Fw {
        fn exchange_live(&mut self, r: &LiveRequest) -> Result<Option<Reply>, Error> {
            Ok(self.live.map(|status| Reply { seq: r.seq(), cmd: r.cmd(), status, data: vec![] }))
        }
    }

    impl Wire for Fw {
        fn exchange(&mut self, r: &wishmidi::Request) -> Result<Option<Reply>, Error> {
            assert_eq!(r.cmd(), wishmidi::request::CMD_HELLO, "only HELLO is asked");
            self.hellos += 1;
            // HELLO's data: u16 link protocol (3), then the build's numbers
            Ok(self.hello.map(|status| Reply { seq: r.seq(), cmd: r.cmd(), status, data: if status == 0 { vec![0, 3, 0, 0, 0, 0, 0, 0, 0, 0] } else { vec![] } }))
        }
        fn pause(&mut self, _d: Duration) {}
    }

    #[test]
    fn stage_1_on_stock_answers_status_2_and_is_stock_with_no_message() {
        let mut fw = Fw::stage1_stock();
        let mut d = driver();
        assert_eq!(d.view().wishes, None, "not asked yet");
        d.start(&mut fw, t0());
        assert_eq!((d.view().wishes, d.view().supported, d.view().msg.as_str()), (Some(false), None, ""));
        assert_eq!(fw.hellos, 1, "status 2 to LIVE: HELLO asked once to tell");
    }

    #[test]
    fn stock_alone_is_silent_and_is_stock_without_a_hello() {
        let mut fw = Fw::stock_alone();
        let mut d = driver();
        d.start(&mut fw, t0());
        assert_eq!((d.view().wishes, d.view().msg.as_str()), (Some(false), ""));
        assert_eq!(fw.hellos, 0);
    }

    #[test]
    fn a_wishes_without_live_control_keeps_its_wishes_parts_read_only() {
        let mut d = driver();
        d.start(&mut Fw::old_wishes(), t0());
        assert_eq!((d.view().wishes, d.view().supported), (Some(true), Some(false)), "Wishes, nothing editable");
        assert!(d.view().msg.contains("update Wishes"), "{}", d.view().msg);
    }

    #[test]
    fn wishes_2_answers_live_status_and_is_wishes() {
        let mut u = Unit::new();
        let mut d = driver();
        d.start(&mut Fw::stage1_stock(), t0());
        assert_eq!(d.view().wishes, Some(false));
        // the DN2 boots Wishes 2.0 later: the next start shows its parts and takes edits
        d.start(&mut u, t0());
        assert_eq!((d.view().wishes, d.view().supported), (Some(true), Some(true)));
        assert_eq!(u.hellos, 0, "a LIVE STATUS answer needs no HELLO");
    }

    #[test]
    fn a_dead_port_is_flagged_and_nothing_else_breaks() {
        struct Dead;
        impl LiveWire for Dead {
            fn exchange_live(&mut self, _r: &LiveRequest) -> Result<Option<Reply>, Error> {
                Ok(None)
            }
        }
        impl Wire for Dead {
            fn exchange(&mut self, _r: &wishmidi::Request) -> Result<Option<Reply>, Error> {
                Ok(None)
            }
            fn pause(&mut self, _d: Duration) {}
        }
        let (mut d, now) = (driver(), t0());
        d.start(&mut Dead, now);
        assert!(d.take_link_dead() && !d.take_link_dead());
        assert_eq!(d.view().wishes, Some(false), "no answer over the link: stock firmware, said by the view, not a message");
        assert!(d.read(&mut Dead, 1, now).is_err() && d.take_link_dead());
    }

    #[derive(Default)]
    struct Rec(RefCell<Vec<WeditJob>>);

    impl WeditSink for Rec {
        fn send_wedit(&self, job: WeditJob) {
            self.0.borrow_mut().push(job);
        }
    }

    #[test]
    fn the_client_refuses_bad_values_and_tells_the_kit_poller_to_wait() {
        let (c, rec) = (WeditClient::new(), Rec::default());
        assert!(!c.kit_poll_should_skip());
        assert!(c.set(&rec, 0, WeditItem::Insert(InsertField::PGain), 20).is_err());
        assert!(rec.0.borrow().is_empty(), "nothing queued for a refused value");
        c.set(&rec, 0, FREQ, 0x7F00).unwrap();
        assert_eq!(rec.0.borrow()[0], WeditJob::Set { track: 0, item: FREQ, value: 0x7F00 });
        assert!(c.kit_poll_should_skip(), "a SET just went out");
        c.end_drag(&rec);
        assert!(!c.kit_poll_should_skip());
        assert_eq!(rec.0.borrow()[1], WeditJob::EndDrag);
        c.set_dragging(true);
        assert!(c.kit_poll_should_skip());
        c.set_dragging(false);
        assert!(!c.kit_poll_should_skip());
        c.start(&rec);
        c.read(&rec, 4);
        c.stop(&rec);
        assert_eq!(rec.0.borrow()[2..], [WeditJob::Start, WeditJob::Read { track: 4 }, WeditJob::Stop]);
        // the view the worker publishes is what the client reads
        let mut v = WeditView::default();
        v.supported = Some(true);
        v.msg = "x".into();
        *c.shared.view.lock().unwrap() = v;
        assert_eq!(c.view().supported, Some(true));
        assert_eq!(c.view().msg, "x");
    }
}
