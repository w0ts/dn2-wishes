// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! "Load a preset into a track": the +Drive preset banks LISTED (wishmidi `storage`, stock's file API, read only) and
//! dn2-wishes live control 72 PRESET (LOAD as a preview, KEEP, DISCARD, STATE). Pure of threads: the MIDI worker
//! (`preset_io`) drives it over the real port, the tests over a simulated unit.
//!
//! Rules read in dn2-wishes (`docs/design/live-control/live-control.md` "Stage 14", `docs/design/ui/preset-to-track.md`,
//! `csrc/livectl/preset.c` lc_preset_rx):
//! - every op, STATE included, needs live control ON, else status 4; the lease is `LiveDriver`'s (one lease for the
//!   app: `LiveDriver::hold`), and a status 4 takes it again once (nothing was queued);
//! - LOAD answers "queued" (state 2); its outcome is STATE's, after the DN2's next UI pass: STATE is polled once a
//!   second while a LOAD, a preview or a KEEP / DISCARD is in progress (`POLL`), the first time sooner (`FIRST_POLL`);
//! - status 6 at once: another track holds a preview; a LOAD on the same track while pending previews the new preset
//!   and DISCARD still returns the track's own sound;
//! - KEEP / DISCARD with nothing pending: status 0, `was` 0 (answered on the DN2 first: not an error);
//! - a link drop leaves the preview pending on the DN2 (no timer); STATE shows it when the link is back.
//!
//! There is no SAVE anywhere: LOAD only changes a track's sound, and only until KEEP.

use crate::livectl::LiveDriver;
use std::time::{Duration, Instant};
use wishmidi::frame::Reply;
use wishmidi::live::{self, LiveError, LiveRequest, PresetHow, PresetState, CMD_PRESET, MIN_PROTO_PRESET, ST_LEASE, ST_OK};
use wishmidi::storage::{self, MsgIds, PresetBank, StorageWire};
use wishmidi::{Error, LiveWire};

/// STATE every this long while something is in progress.
pub const POLL: Duration = Duration::from_secs(1);
/// The first STATE after a LOAD / KEEP / DISCARD (the DN2 applies it at its next UI pass).
pub const FIRST_POLL: Duration = Duration::from_millis(300);

/// What the browser asks for.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum PresetCmd {
    /// List bank 0..7 (read only).
    List { bank: u8 },
    /// Preview preset `slot` (1..256) of `bank` on `track` (0..15); `name` is the listed one (checked against STATE's).
    Load { bank: u8, slot: u16, track: u8, name: String },
    Keep,
    Discard,
    /// Read STATE once.
    State,
    /// Read the machine type of these presets of `bank` (their files, read only), one answer each.
    Types { bank: u8, slots: Vec<u16> },
}

/// The machine type stored in a preset file: its sound record starts at 0x24 (the `be ef ba ce` magic), the type at
/// record +244 (as in a kit; measured on A001, 2026-12-20: 407 bytes, H_KICK at record +12).
pub fn preset_machine(file: &[u8]) -> Option<u8> {
    const REC: usize = 0x24;
    (file.get(REC..REC + 4)? == obclient::kit::MAGIC).then(|| file.get(REC + obclient::kit::TYPE_OFFSET).copied()).flatten()
}

/// What was asked to LOAD.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Wanted {
    pub bank: u8,
    pub slot: u16,
    pub track: u8,
    pub name: String,
}

/// What the browser shows of the preview.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct PreviewView {
    /// The last STATE read.
    pub state: Option<PresetState>,
    pub wanted: Option<Wanted>,
    /// How the last preview ended, in words ("" while none has ended).
    pub outcome: String,
    /// The DN2 previews another name than the list showed (the slot changed since it was listed).
    pub name_differs: bool,
    /// The last refusal or failure in words; empty when all went well.
    pub msg: String,
    /// A request is in progress (STATE being polled).
    pub working: bool,
}

impl PreviewView {
    /// A preview is up (or a LOAD queued) on the DN2.
    pub fn pending(&self) -> bool {
        self.state.as_ref().is_some_and(PresetState::busy)
    }

    /// The track the preview is on, while pending.
    pub fn pending_track(&self) -> Option<u8> {
        self.state.as_ref().filter(|s| s.busy()).map(|s| s.track)
    }
}

pub struct PresetDriver {
    ids: MsgIds,
    view: PreviewView,
    next_poll: Option<Instant>,
}

impl Default for PresetDriver {
    fn default() -> Self {
        Self::new()
    }
}

fn ask<W: LiveWire>(w: &mut W, req: Result<LiveRequest, LiveError>) -> Result<Reply, String> {
    let req = req.map_err(|e| e.to_string())?;
    match w.exchange_live(&req) {
        Ok(Some(r)) => Ok(r),
        Ok(None) => Err("DN2: no answer to live control (stock firmware, or another program holds the MIDI port)".into()),
        Err(Error::NoPort { .. }) => Err("DN2: no MIDI port".into()),
        Err(e) => Err(format!("DN2: {e}")),
    }
}

impl PresetDriver {
    pub fn new() -> Self {
        PresetDriver { ids: MsgIds::new(), view: PreviewView::default(), next_poll: None }
    }

    pub fn view(&self) -> &PreviewView {
        &self.view
    }

    /// STATE is being polled.
    pub fn polling(&self) -> bool {
        self.next_poll.is_some()
    }

    /// The machine type of one preset (its file read: open, chunks, close), or why not.
    pub fn machine_of<W: StorageWire>(&mut self, w: &mut W, bank: u8, slot: u16) -> Result<Option<u8>, String> {
        // only as far as the machine byte
        const NEED: usize = 0x24 + obclient::kit::TYPE_OFFSET + 1;
        wishmidi::storage_read::read_preset_upto(w, &mut self.ids, bank, slot, NEED).map(|f| preset_machine(&f)).map_err(|e| e.to_string())
    }

    /// One preset bank, whole, or why not (in words).
    pub fn list<W: StorageWire>(&mut self, w: &mut W, bank: u8) -> Result<PresetBank, String> {
        storage::list_bank(w, &mut self.ids, bank).map_err(|e| storage::explain(bank, &e))
    }

    /// One PRESET op under the shared lease; a status 4 takes the lease again and asks once more.
    fn op<W: LiveWire>(&mut self, w: &mut W, live: &mut LiveDriver, make: impl Fn(u16) -> Result<LiveRequest, LiveError>, now: Instant) -> Result<Reply, String> {
        let proto = live.hold(w, now)?;
        if proto < MIN_PROTO_PRESET {
            return Err(format!("DN2: live protocol {proto}: PRESET needs {MIN_PROTO_PRESET} (update Wishes on the DN2)"));
        }
        for attempt in 0..2 {
            let r = ask(w, make(live.next_seq()))?;
            match r.status {
                ST_OK => return Ok(r),
                ST_LEASE if attempt == 0 => {
                    live.lease_lost();
                    live.hold(w, now)?;
                }
                s => return Err(live::status_text(CMD_PRESET, s)),
            }
        }
        Err(live::status_text(CMD_PRESET, ST_LEASE))
    }

    /// A live-control op (LOAD, KEEP, DISCARD, STATE). `List` is the worker's (it answers a bank, not a view).
    pub fn handle<W: LiveWire>(&mut self, w: &mut W, live: &mut LiveDriver, cmd: PresetCmd, now: Instant) {
        let r = match cmd {
            PresetCmd::List { .. } | PresetCmd::Types { .. } => Ok(()),
            PresetCmd::Load { bank, slot, track, name } => self.load(w, live, Wanted { bank, slot, track, name }, now),
            PresetCmd::Keep => self.answer(w, live, true, now),
            PresetCmd::Discard => self.answer(w, live, false, now),
            PresetCmd::State => self.read_state(w, live, now),
        };
        match r {
            Ok(()) => self.view.msg.clear(),
            Err(e) => self.fail(e, now),
        }
        self.view.working = self.polling();
    }

    fn load<W: LiveWire>(&mut self, w: &mut W, live: &mut LiveDriver, want: Wanted, now: Instant) -> Result<(), String> {
        if want.track > 15 {
            return Err(format!("track {}", want.track));
        }
        eprintln!("preset: LOAD {}{:03} into T{}", storage::bank_letter(want.bank), want.slot, want.track + 1);
        let (bank, slot, track) = (want.bank, want.slot, want.track);
        let r = self.op(w, live, |s| LiveRequest::preset_load(s, bank, slot, track), now)?;
        if live::preset_load_ack(&r.data).is_none() {
            return Err("DN2: PRESET LOAD answer too short".into());
        }
        self.view.wanted = Some(want);
        self.view.outcome.clear();
        self.view.name_differs = false;
        self.next_poll = Some(now + FIRST_POLL);
        Ok(())
    }

    fn answer<W: LiveWire>(&mut self, w: &mut W, live: &mut LiveDriver, keep: bool, now: Instant) -> Result<(), String> {
        eprintln!("preset: {}", if keep { "KEEP" } else { "DISCARD" });
        let r = if keep { self.op(w, live, LiveRequest::preset_keep, now)? } else { self.op(w, live, LiveRequest::preset_discard, now)? };
        match live::preset_was(&r.data) {
            // nothing was pending: answered on the DN2 first (YES / NO), or dropped there; STATE says how
            Some(0) => self.read_state(w, live, now),
            Some(_) => {
                self.next_poll = Some(now + FIRST_POLL);
                Ok(())
            }
            None => Err("DN2: PRESET answer too short".into()),
        }
    }

    fn read_state<W: LiveWire>(&mut self, w: &mut W, live: &mut LiveDriver, now: Instant) -> Result<(), String> {
        let r = self.op(w, live, LiveRequest::preset_state, now)?;
        let s = PresetState::decode(&r.data).ok_or("DN2: PRESET STATE answer too short")?;
        self.apply_state(s, now);
        Ok(())
    }

    fn apply_state(&mut self, s: PresetState, now: Instant) {
        if s.busy() {
            self.next_poll = Some(now + POLL);
            self.view.name_differs = s.state == live::PRESET_PENDING
                && !s.name.is_empty()
                && self.view.wanted.as_ref().is_some_and(|w| !w.name.is_empty() && !w.name.trim().eq_ignore_ascii_case(&s.name));
        } else {
            self.next_poll = None;
            self.view.name_differs = false;
            if s.how != PresetHow::None {
                self.view.outcome = s.how.text();
            }
        }
        self.view.state = Some(s);
    }

    /// Every worker pass: STATE when it is due (once a second while something is in progress).
    pub fn tick<W: LiveWire>(&mut self, w: &mut W, live: &mut LiveDriver, now: Instant) {
        if self.next_poll.is_none_or(|t| now < t) {
            return;
        }
        match self.read_state(w, live, now) {
            Ok(()) => self.view.msg.clear(),
            Err(e) => self.fail(e, now),
        }
        self.view.working = self.polling();
    }

    /// A failure in words. While a preview is pending on the DN2, STATE goes on being asked once a second (the link
    /// may be back); otherwise the polling stops.
    fn fail(&mut self, e: String, now: Instant) {
        self.view.msg = e;
        self.next_poll = self.view.pending().then_some(now + POLL);
    }
}

/// The preview line for the browser of track `t` (0-based).
pub fn preview_line(v: &PreviewView, t: u8) -> String {
    let name = |s: &PresetState| if s.name.is_empty() { "a preset".to_string() } else { s.name.clone() };
    match &v.state {
        Some(s) if s.state == live::PRESET_QUEUED && s.name.is_empty() => {
            let what = v.wanted.as_ref().map(|w| format!("{}{:03} {}", storage::bank_letter(w.bank), w.slot, w.name)).unwrap_or_default();
            format!("Loading {} …", what.trim_end())
        }
        Some(s) if s.busy() && s.track == t => format!("Previewing {} on T{}", name(s), s.track + 1),
        Some(s) if s.busy() => format!("T{} holds a preview ({}): Keep or Discard it first", s.track + 1, name(s)),
        _ if v.working => "Loading …".to_string(),
        _ => v.outcome.clone(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use wishmidi::frame;

    /// A simulated DN2: live control (44) and 72 PRESET as `preset.c` answers them; the UI pass runs after each request.
    struct Unit {
        lc_on: u8,
        proto: u8,
        /// 0 none, 1 pending.
        st: u8,
        trk: u8,
        how: u8,
        name: [u8; 16],
        queue: Vec<(u8, u8)>,
        /// What a LOAD of each (bank, slot) previews; missing = empty slot.
        library: Vec<((u8, u16), &'static str)>,
        last_load: Option<(u8, u16)>,
        sent: Vec<Vec<u8>>,
        /// The DN2's YES / NO pressed at the next UI pass.
        press: Option<bool>,
        silent: bool,
    }

    impl Unit {
        fn new() -> Self {
            Unit { lc_on: 0, proto: 18, st: 0, trk: 0, how: 0, name: [0; 16], queue: vec![], library: vec![((0, 5), "BASS ONE")], last_load: None, sent: vec![], press: None, silent: false }
        }
        fn cmds(&self) -> Vec<(u8, Vec<u8>)> {
            self.sent.iter().map(|m| frame::unpack7(&m[6..m.len() - 1])).map(|b| (b[2], b[3..].to_vec())).collect()
        }
        fn ui_pass(&mut self) {
            if let Some(yes) = self.press.take() {
                if self.st == 1 {
                    self.st = 0;
                    self.how = if yes { 3 } else { 4 };
                }
            }
            for (op, trk) in std::mem::take(&mut self.queue) {
                match op {
                    0 => match self.last_load.and_then(|k| self.library.iter().find(|(l, _)| *l == k)) {
                        Some((_, n)) => {
                            self.st = 1;
                            self.trk = trk;
                            self.name = [0; 16];
                            self.name[..n.len()].copy_from_slice(n.as_bytes());
                        }
                        None => self.how = 7,
                    },
                    1 if self.st == 1 => {
                        self.st = 0;
                        self.how = 1;
                    }
                    2 if self.st == 1 => {
                        self.st = 0;
                        self.how = 2;
                    }
                    _ => {}
                }
            }
        }
        fn preset(&mut self, a: &[u8]) -> (u8, Vec<u8>) {
            if self.lc_on == 0 {
                return (4, vec![]);
            }
            match a[0] {
                3 => {
                    let state = if self.st != 0 { self.st } else if self.queue.is_empty() { 0 } else { 2 };
                    let mut d = vec![state, self.trk, 0, 3, self.how, 9];
                    d.extend_from_slice(if self.st != 0 { &self.name } else { &[0; 16] });
                    (0, d)
                }
                0 => {
                    let (bank, slot, t) = (a[1], u16::from_be_bytes([a[2], a[3]]), a[4]);
                    if self.st == 1 && t != self.trk {
                        self.how = 6;
                        return (6, vec![]);
                    }
                    self.last_load = Some((bank, slot));
                    self.queue.push((0, t));
                    (0, [vec![2, t, 0], vec![0; 16]].concat())
                }
                op => {
                    if self.st == 0 && self.queue.is_empty() {
                        return (0, vec![0, 0]);
                    }
                    self.queue.push((op, 0));
                    (0, vec![0, self.st.max(1)])
                }
            }
        }
    }

    impl LiveWire for Unit {
        fn exchange_live(&mut self, req: &LiveRequest) -> Result<Option<Reply>, Error> {
            self.sent.push(req.bytes().to_vec());
            if self.silent {
                return Ok(None);
            }
            let b = frame::unpack7(&req.bytes()[6..req.bytes().len() - 1]);
            let (cmd, a) = (b[2], &b[3..]);
            let (status, data) = match cmd {
                44 => {
                    match a[0] {
                        1 => self.lc_on = a[1],
                        2 => self.lc_on = 0,
                        _ => {}
                    }
                    let mut d = vec![0u8; 131];
                    d[0] = self.proto;
                    d[1] = self.lc_on;
                    (0, d)
                }
                72 => self.preset(a),
                _ => (2, vec![]),
            };
            let r = Reply { seq: req.seq(), cmd, status, data };
            self.ui_pass();
            Ok(Some(r))
        }
    }

    fn load(bank: u8, slot: u16, track: u8, name: &str) -> PresetCmd {
        PresetCmd::Load { bank, slot, track, name: name.into() }
    }

    #[test]
    fn a_load_turns_live_control_on_queues_and_state_shows_the_preview() {
        let mut u = Unit::new();
        let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
        let t0 = Instant::now();
        d.handle(&mut u, &mut live, load(0, 5, 2, "BASS ONE"), t0);
        assert_eq!(d.view().msg, "");
        assert_eq!(u.cmds(), vec![(44, vec![0]), (44, vec![1, 0x10]), (72, vec![0, 0, 0, 5, 2])]);
        assert!(d.polling());
        d.tick(&mut u, &mut live, t0 + Duration::from_millis(100));
        assert_eq!(u.cmds().len(), 3, "the first STATE waits FIRST_POLL");
        d.tick(&mut u, &mut live, t0 + FIRST_POLL);
        assert_eq!(u.cmds()[3], (72, vec![3]));
        assert!(d.view().pending());
        assert_eq!(d.view().pending_track(), Some(2));
        assert_eq!(preview_line(d.view(), 2), "Previewing BASS ONE on T3");
        assert!(!d.view().name_differs);
        // polled once a second while pending
        u.sent.clear();
        d.tick(&mut u, &mut live, t0 + FIRST_POLL + Duration::from_millis(500));
        assert!(u.sent.is_empty());
        d.tick(&mut u, &mut live, t0 + FIRST_POLL + POLL);
        assert_eq!(u.cmds(), vec![(72, vec![3])]);
    }

    #[test]
    fn keep_and_discard_end_the_preview_and_say_how() {
        for (keep, op, words) in [(true, 1u8, "kept"), (false, 2, "discarded")] {
            let mut u = Unit::new();
            let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
            let t0 = Instant::now();
            d.handle(&mut u, &mut live, load(0, 5, 0, "BASS ONE"), t0);
            d.tick(&mut u, &mut live, t0 + FIRST_POLL);
            assert!(d.view().pending());
            u.sent.clear();
            d.handle(&mut u, &mut live, if keep { PresetCmd::Keep } else { PresetCmd::Discard }, t0 + Duration::from_secs(2));
            assert_eq!(u.cmds(), vec![(72, vec![op])]);
            d.tick(&mut u, &mut live, t0 + Duration::from_secs(3));
            assert!(!d.view().pending() && !d.polling());
            assert!(d.view().outcome.starts_with(words), "{}", d.view().outcome);
            assert_eq!(preview_line(d.view(), 0), d.view().outcome);
        }
    }

    #[test]
    fn an_answer_on_the_dn2_first_is_not_an_error() {
        let mut u = Unit::new();
        let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
        let t0 = Instant::now();
        d.handle(&mut u, &mut live, load(0, 5, 0, "BASS ONE"), t0);
        d.tick(&mut u, &mut live, t0 + FIRST_POLL);
        u.press = Some(false); // NO on the DN2
        d.tick(&mut u, &mut live, t0 + FIRST_POLL + POLL);
        d.tick(&mut u, &mut live, t0 + FIRST_POLL + POLL * 2);
        assert!(!d.view().pending());
        assert!(d.view().outcome.contains("on the DN2 (NO)"), "{}", d.view().outcome);
        // a late Keep from the browser: status 0, was 0, then STATE: no error
        u.sent.clear();
        d.handle(&mut u, &mut live, PresetCmd::Keep, t0 + Duration::from_secs(5));
        assert_eq!(u.cmds(), vec![(72, vec![1]), (72, vec![3])]);
        assert_eq!(d.view().msg, "");
    }

    #[test]
    fn an_empty_slot_and_another_tracks_preview_are_said_in_words() {
        let mut u = Unit::new();
        let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
        let t0 = Instant::now();
        d.handle(&mut u, &mut live, load(1, 9, 0, ""), t0);
        d.tick(&mut u, &mut live, t0 + FIRST_POLL);
        assert!(d.view().outcome.contains("empty"), "{}", d.view().outcome);
        assert!(!d.polling());
        d.handle(&mut u, &mut live, load(0, 5, 0, "BASS ONE"), t0 + Duration::from_secs(1));
        d.tick(&mut u, &mut live, t0 + Duration::from_secs(2));
        d.handle(&mut u, &mut live, load(0, 5, 4, "BASS ONE"), t0 + Duration::from_secs(3));
        assert!(d.view().msg.contains("another track"), "{}", d.view().msg);
        assert_eq!(preview_line(d.view(), 4), "T1 holds a preview (BASS ONE): Keep or Discard it first");
        assert!(d.polling(), "the preview on T1 is still polled");
    }

    #[test]
    fn a_renamed_slot_is_flagged_never_discarded_by_itself() {
        let mut u = Unit::new();
        let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
        let t0 = Instant::now();
        d.handle(&mut u, &mut live, load(0, 5, 0, "OLD NAME"), t0);
        d.tick(&mut u, &mut live, t0 + FIRST_POLL);
        assert!(d.view().name_differs);
        assert!(u.cmds().iter().all(|(c, a)| *c != 72 || a[0] != 2), "no DISCARD sent by the driver");
    }

    #[test]
    fn a_lost_lease_is_taken_again_once_and_old_builds_are_refused_in_words() {
        let mut u = Unit::new();
        let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
        let t0 = Instant::now();
        d.handle(&mut u, &mut live, PresetCmd::State, t0);
        u.lc_on = 0; // the DN2 dropped it
        u.sent.clear();
        d.handle(&mut u, &mut live, PresetCmd::State, t0);
        assert_eq!(u.cmds(), vec![(72, vec![3]), (44, vec![0]), (44, vec![1, 0x10]), (72, vec![3])]);
        assert_eq!(d.view().msg, "");
        let mut u = Unit::new();
        u.proto = 14;
        let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
        d.handle(&mut u, &mut live, load(0, 5, 0, "X"), t0);
        assert!(d.view().msg.contains("needs 15"), "{}", d.view().msg);
        assert!(u.cmds().iter().all(|(c, _)| *c != 72), "nothing sent to a build without the command");
        let mut u = Unit::new();
        u.silent = true;
        let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
        d.handle(&mut u, &mut live, load(0, 5, 0, "X"), t0);
        assert!(d.view().msg.contains("no answer"));
        assert!(!d.polling());
    }

    #[test]
    fn a_pending_preview_keeps_the_shared_lease_from_its_idle_off() {
        let mut u = Unit::new();
        let (mut live, mut d) = (LiveDriver::new(), PresetDriver::new());
        let t0 = Instant::now();
        d.handle(&mut u, &mut live, load(0, 5, 0, "BASS ONE"), t0);
        let mut t = t0;
        for _ in 0..90 {
            t += POLL;
            d.tick(&mut u, &mut live, t);
            live.tick(&mut u, t);
        }
        assert!(live.is_on() && u.lc_on != 0, "90 s pending: still on");
        assert!(d.view().pending());
    }

    #[test]
    fn only_preset_requests_are_built_here_and_never_a_save() {
        let me = include_str!("preset_live.rs").split("#[cfg(test)]").next().unwrap();
        let allowed = ["preset_load(", "preset_keep", "preset_discard", "preset_state"];
        for call in me.split("LiveRequest::").skip(1) {
            assert!(allowed.iter().any(|a| call.starts_with(a)), "LiveRequest::{}", &call[..call.len().min(20)]);
        }
        for (name, src) in [("preset_ui.rs", include_str!("preset_ui.rs")), ("preset_io.rs", include_str!("preset_io.rs")), ("preset_cli.rs", include_str!("preset_cli.rs")), ("midi.rs", include_str!("midi.rs"))] {
            let src = src.split("#[cfg(test)]").next().unwrap();
            assert!(!src.contains("LiveRequest::"), "{name} builds a live request");
            assert!(!src.contains("StorageRequest::"), "{name} builds a storage request");
        }
    }
}
