// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The strips' writes to the DN2 over dn2-wishes live control (wishmidi `live`): the sequencer MUTE (57 MUTE SET) and
//! the CUE (76 CUE SET, with its VOL and MIX). Pure of threads: the MIDI worker (`midi.rs`) drives it over the real
//! port, the tests over a simulated unit.
//!
//! Rules read in dn2-wishes (`csrc/livectl/live.c` `lc_rx`, `set.c` `lc_set_rx`, `csrc/cue/cue.c` `cue_rx`):
//! - MUTE SET needs live control ON: LIVE ON with a non-zero `what` (here 2, `LC_DAC`: no note push, no step push;
//!   `what` 0 would turn it OFF), then a live request at least every 10 s (here LIVE STATUS + MIXER every 5 s).
//!   Live control is turned on at the first SEQ press only, and OFF again after a minute without a SEQ write, and on
//!   quit.
//! - The mute mask is absolute: MIXER is read right before each MUTE SET so the other tracks' mutes are kept.
//! - CUE SET needs only REMOTE CONTROL ON (it does not test live control); a status 4 from a later build is answered
//!   by LIVE ON and one more try. The DN2 drops any cue at its next UI pass unless its USB mode is USB CUE.
//! - REMOTE CONTROL OFF: every request but LIVE STATUS answers status 7.

use std::time::{Duration, Instant};
use wishmidi::frame::Reply;
use wishmidi::live::{self, CueState, LiveRequest, LiveStatus, MixerMasks, CUE_BRIGHT, CUE_OFF, ST_LEASE, ST_OK};
use wishmidi::{Error, LiveWire, Seq};

/// A live request every this long keeps the 10 s lease.
pub const RENEW: Duration = Duration::from_secs(5);
/// Live control is turned off this long after the last SEQ write.
pub const IDLE_OFF: Duration = Duration::from_secs(60);
/// A cue state older than this is read again before VOL / MIX are sent with it.
pub const CUE_FRESH: Duration = Duration::from_millis(500);

/// What the strips ask for.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum LiveCmd {
    /// Read the masks and the cue (the link came up).
    Sync,
    /// Track `track` (0-based) sequencer-muted or not.
    SeqMute { track: u8, muted: bool },
    /// The cue on this track, or none.
    Cue(Option<u8>),
    /// The cue's VOL and MIX (0..127), the cued track kept.
    CueLevels { vol: u8, mix: u8 },
}

/// What the strips show of the DN2's side.
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct LiveView {
    /// The sequencer mute mask, `None` until read.
    pub seq_mute: Option<u16>,
    pub cue: Option<CueState>,
    /// Live control on (our lease).
    pub on: bool,
    /// The last refusal or failure in words; empty when all went well.
    pub msg: String,
}

pub struct LiveDriver {
    seq: Seq,
    view: LiveView,
    proto: Option<u8>,
    /// Live control on since, and the last renewal.
    on_since: Option<Instant>,
    renewed: Option<Instant>,
    last_write: Option<Instant>,
    cue_read: Option<Instant>,
}

impl Default for LiveDriver {
    fn default() -> Self {
        Self::new()
    }
}

/// One request out, its reply in; `Err` in words.
pub(crate) fn ask<W: LiveWire>(w: &mut W, req: Result<LiveRequest, live::LiveError>) -> Result<Reply, String> {
    let req = req.map_err(|e| e.to_string())?;
    match w.exchange_live(&req) {
        Ok(Some(r)) => Ok(r),
        Ok(None) => Err("DN2: no answer to live control (stock firmware, or another program holds the MIDI port)".into()),
        Err(Error::NoPort { .. }) => Err("DN2: no MIDI port".into()),
        Err(e) => Err(format!("DN2: {e}")),
    }
}

impl LiveDriver {
    pub fn new() -> Self {
        LiveDriver { seq: Seq::new(), view: LiveView::default(), proto: None, on_since: None, renewed: None, last_write: None, cue_read: None }
    }

    pub fn view(&self) -> &LiveView {
        &self.view
    }

    /// The link went away: what was known of the DN2 is stale.
    pub fn forget(&mut self) {
        self.view = LiveView { msg: self.view.msg.clone(), ..LiveView::default() };
        self.on_since = None;
        self.renewed = None;
        self.proto = None;
    }

    fn fail(&mut self, e: String) {
        self.view.msg = e;
    }

    fn read_status<W: LiveWire>(&mut self, w: &mut W, now: Instant) -> Result<LiveStatus, String> {
        let r = ask(w, LiveRequest::status(self.seq.next()))?;
        if r.status != ST_OK {
            return Err(live::status_text(live::CMD_LIVE, r.status));
        }
        let s = LiveStatus::decode(&r.data).ok_or("DN2: LIVE STATUS too short")?;
        self.proto = Some(s.proto);
        if let Some(c) = s.cue {
            self.view.cue = Some(c);
            self.cue_read = Some(now);
        }
        if self.on_since.is_some() && s.on == 0 {
            self.on_since = None;
        }
        self.view.on = self.on_since.is_some();
        Ok(s)
    }

    fn read_mixer<W: LiveWire>(&mut self, w: &mut W) -> Result<MixerMasks, String> {
        let r = ask(w, LiveRequest::mixer(self.seq.next()))?;
        if r.status != ST_OK {
            return Err(live::status_text(live::CMD_MIXER, r.status));
        }
        let m = MixerMasks::decode(&r.data).ok_or("DN2: MIXER answer too short")?;
        self.view.seq_mute = Some(m.mute);
        Ok(m)
    }

    fn live_on<W: LiveWire>(&mut self, w: &mut W, now: Instant) -> Result<(), String> {
        // read just before: another host's bits (Fades' cue 0x20) are sent back with ours, never erased
        let s = self.read_status(w, now)?;
        let (proto, held) = (s.proto, s.on);
        if proto < live::MIN_PROTO_NO_PUSH {
            return Err(format!("DN2: live protocol {proto}: LIVE ON without a note push needs {} (update Wishes on the DN2)", live::MIN_PROTO_NO_PUSH));
        }
        let role = if proto >= live::MIN_PROTO_APP { "what 0x10: the app, no popup" } else { "what 2: no push; the DN2 shows JANK ON" };
        eprintln!("live: LIVE ON ({role}; held before {held:#04x})");
        let r = ask(w, LiveRequest::on_keeping(self.seq.next(), proto, held))?;
        if r.status != ST_OK {
            return Err(live::status_text(live::CMD_LIVE, r.status));
        }
        self.on_since = Some(now);
        self.renewed = Some(now);
        self.view.on = true;
        Ok(())
    }

    /// LIVE OFF (idle, or quitting). Nothing when live control is not ours. While another host holds bits of its own
    /// (Fades' cue), only this app's bit goes: LIVE ON with theirs instead of OFF.
    pub fn off<W: LiveWire>(&mut self, w: &mut W) {
        if self.on_since.take().is_none() {
            return;
        }
        self.view.on = false;
        let held = self.read_status(w, Instant::now()).map(|s| (s.proto, s.on));
        let req = match held {
            Ok((proto, on)) => LiveRequest::off_keeping(self.seq.next(), proto, on),
            Err(_) => None,
        };
        let req = match req {
            Some(r) => {
                eprintln!("live: own bit off, another host's bits kept");
                r
            }
            None => {
                eprintln!("live: LIVE OFF");
                LiveRequest::off(self.seq.next())
            }
        };
        if let Err(e) = ask(w, req) {
            self.fail(e);
        }
    }

    pub fn handle<W: LiveWire>(&mut self, w: &mut W, cmd: LiveCmd, now: Instant) {
        let r = match cmd {
            LiveCmd::Sync => self.sync(w, now),
            LiveCmd::SeqMute { track, muted } => self.seq_mute(w, track, muted, now),
            LiveCmd::Cue(t) => self.cue(w, t, now),
            LiveCmd::CueLevels { vol, mix } => self.cue_levels(w, vol, mix, now),
        };
        match r {
            Ok(()) => self.view.msg.clear(),
            Err(e) => self.fail(e),
        }
    }

    fn sync<W: LiveWire>(&mut self, w: &mut W, now: Instant) -> Result<(), String> {
        self.read_status(w, now)?;
        self.read_mixer(w).map(|_| ())
    }

    fn seq_mute<W: LiveWire>(&mut self, w: &mut W, track: u8, muted: bool, now: Instant) -> Result<(), String> {
        if track > 15 {
            return Err(format!("track {track}"));
        }
        if self.on_since.is_none() {
            self.live_on(w, now)?;
        }
        // the mask is absolute: the DN2's own, read now, with this one bit changed
        let fresh = self.read_mixer(w)?.mute;
        let bit = 1u16 << track;
        let mask = if muted { fresh | bit } else { fresh & !bit };
        self.last_write = Some(now);
        for attempt in 0..2 {
            eprintln!("live: MUTE SET mask {mask:#06x} (T{} {})", track + 1, if muted { "muted" } else { "unmuted" });
            let r = ask(w, LiveRequest::mute_set(self.seq.next(), mask))?;
            match r.status {
                ST_OK => {
                    // the DN2 applies it at its next UI pass; the 30 1b messages and the next MIXER read confirm it
                    self.view.seq_mute = Some(mask);
                    return Ok(());
                }
                ST_LEASE if attempt == 0 => {
                    self.on_since = None;
                    self.live_on(w, now)?;
                }
                s => return Err(live::status_text(live::CMD_MUTE_SET, s)),
            }
        }
        Err(live::status_text(live::CMD_MUTE_SET, ST_LEASE))
    }

    fn cue_send<W: LiveWire>(&mut self, w: &mut W, mode: u8, mask: u16, levels: Option<(u8, u8)>, now: Instant) -> Result<(), String> {
        for attempt in 0..2 {
            let req = match levels {
                Some((vol, mix)) => {
                    eprintln!("live: CUE SET mode {mode} mask {mask:#06x} VOL {vol} MIX {mix}");
                    LiveRequest::cue_set_full(self.seq.next(), mode, mask, vol, mix)
                }
                None => {
                    eprintln!("live: CUE SET mode {mode} mask {mask:#06x}");
                    LiveRequest::cue_set(self.seq.next(), mode, mask)
                }
            };
            let r = ask(w, req)?;
            match r.status {
                ST_OK => {
                    self.view.cue = CueState::decode(&r.data);
                    self.cue_read = Some(now);
                    return Ok(());
                }
                ST_LEASE if attempt == 0 => self.live_on(w, now)?,
                s => return Err(live::status_text(live::CMD_CUE_SET, s)),
            }
        }
        Err(live::status_text(live::CMD_CUE_SET, ST_LEASE))
    }

    fn cue<W: LiveWire>(&mut self, w: &mut W, track: Option<u8>, now: Instant) -> Result<(), String> {
        match track {
            Some(t) if t < 16 => self.cue_send(w, CUE_BRIGHT, 1 << t, None, now),
            Some(t) => Err(format!("track {t}")),
            None => self.cue_send(w, CUE_OFF, 0, None, now),
        }
    }

    /// VOL and MIX with the cue as the DN2 has it now (read again when the last reading is older than `CUE_FRESH`),
    /// so a knob never clears or moves the cued track.
    fn cue_levels<W: LiveWire>(&mut self, w: &mut W, vol: u8, mix: u8, now: Instant) -> Result<(), String> {
        if self.cue_read.is_none_or(|t| now.duration_since(t) > CUE_FRESH) || self.view.cue.is_none() {
            self.read_status(w, now)?;
        }
        let c = self.view.cue.ok_or("DN2: its live status has no cue part (Wishes older than live protocol 14)")?;
        let (mode, mask) = match c.track() {
            Some(_) => (c.mode, c.mask),
            None => (CUE_OFF, 0),
        };
        self.cue_send(w, mode, mask, Some((vol.min(127), mix.min(127))), now)
    }

    /// Every worker pass: renew the lease while live control is ours; off after a minute without a SEQ write.
    pub fn tick<W: LiveWire>(&mut self, w: &mut W, now: Instant) {
        if self.on_since.is_none() {
            return;
        }
        if self.last_write.is_none_or(|t| now.duration_since(t) >= IDLE_OFF) {
            self.off(w);
            return;
        }
        if self.renewed.is_some_and(|t| now.duration_since(t) < RENEW) {
            return;
        }
        self.renewed = Some(now);
        let r = self.read_status(w, now).and_then(|s| {
            if s.on == 0 {
                Err("DN2: live control ended (lease, REMOTE CONTROL or USB); the next SEQ press turns it on again".to_string())
            } else {
                Ok(())
            }
        });
        let r = r.and_then(|()| self.read_mixer(w).map(|_| ()));
        if let Err(e) = r {
            self.fail(e);
        }
    }

    /// Is live control ours now (a LIVE OFF is due on quit)?
    pub fn is_on(&self) -> bool {
        self.on_since.is_some()
    }

    /// For the preset loader (`preset_live`), which shares this lease: live control on if it is not ours, and the
    /// idle minute counted from now (a preview pending keeps it on). Answers the DN2's live protocol.
    pub fn hold<W: LiveWire>(&mut self, w: &mut W, now: Instant) -> Result<u8, String> {
        if self.on_since.is_none() {
            self.live_on(w, now)?;
        }
        self.last_write = Some(now);
        self.proto.ok_or_else(|| "DN2: live protocol not read".to_string())
    }

    /// The next sequence number of this lease's requests.
    pub fn next_seq(&mut self) -> u16 {
        self.seq.next()
    }

    /// A request answered status 4: live control is not ours any more (the next `hold` turns it on again).
    pub fn lease_lost(&mut self) {
        self.on_since = None;
        self.view.on = false;
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use wishmidi::frame;

    /// A simulated DN2 answering as `lc_rx` does.
    struct Unit {
        remote: bool,
        lc_on: u8,
        proto: u8,
        mute: u16,
        cue: CueState,
        /// USB CUE active: otherwise the cue is cleared after each request (the next UI pass).
        usb_cue: bool,
        sent: Vec<Vec<u8>>,
        silent: bool,
    }

    impl Unit {
        fn new() -> Self {
            Unit { remote: true, lc_on: 0, proto: 17, mute: 0, cue: CueState { vol: 127, mix: 127, ..CueState::default() }, usb_cue: true, sent: vec![], silent: false }
        }
        fn cue_bytes(&self) -> Vec<u8> {
            let [hi, lo] = self.cue.mask.to_be_bytes();
            vec![self.cue.keys as u8, self.cue.mode, hi, lo, self.cue.vol, self.cue.mix]
        }
        fn bodies(&self) -> Vec<Vec<u8>> {
            self.sent.iter().map(|m| frame::unpack7(&m[6..m.len() - 1])).collect()
        }
        fn cmds(&self) -> Vec<(u8, Vec<u8>)> {
            self.bodies().into_iter().map(|b| (b[2], b[3..].to_vec())).collect()
        }
    }

    impl LiveWire for Unit {
        fn exchange_live(&mut self, req: &LiveRequest) -> Result<Option<Reply>, Error> {
            self.sent.push(req.bytes().to_vec());
            if self.silent {
                return Ok(None);
            }
            let b = frame::unpack7(&req.bytes()[6..req.bytes().len() - 1]);
            let (cmd, args) = (b[2], &b[3..]);
            let mut st = 0u8;
            let mut data = vec![];
            if !self.remote && !(cmd == 44 && args.first() == Some(&0)) {
                st = 7;
            } else {
                match cmd {
                    44 => {
                        match args[0] {
                            1 => self.lc_on = args.get(1).copied().unwrap_or(1),
                            2 => self.lc_on = 0,
                            _ => {}
                        }
                        data = vec![0u8; 131];
                        data[0] = self.proto;
                        data[1] = self.lc_on;
                        data[125..].copy_from_slice(&self.cue_bytes());
                    }
                    45 => {
                        data = vec![0u8; 106];
                        data[2..4].copy_from_slice(&self.mute.to_be_bytes());
                    }
                    57 if self.lc_on == 0 => st = 4,
                    57 => {
                        self.mute = u16::from_be_bytes([args[1], args[2]]);
                        data = args.to_vec();
                    }
                    76 => {
                        self.cue.mode = args[0];
                        self.cue.mask = u16::from_be_bytes([args[1], args[2]]);
                        if args.len() == 5 {
                            self.cue.vol = args[3];
                            self.cue.mix = args[4];
                        }
                        data = self.cue_bytes();
                    }
                    _ => st = 2,
                }
            }
            if !self.usb_cue {
                self.cue.mode = 0;
                self.cue.mask = 0;
            }
            Ok(Some(Reply { seq: req.seq(), cmd, status: st, data }))
        }
    }

    #[test]
    fn the_first_seq_press_turns_live_control_on_reads_the_mask_and_keeps_the_other_mutes() {
        let mut u = Unit::new();
        u.mute = 0b1000_0000_0000_0001; // T1 and T16 already muted on the DN2
        let mut d = LiveDriver::new();
        let t0 = Instant::now();
        d.handle(&mut u, LiveCmd::SeqMute { track: 2, muted: true }, t0);
        assert_eq!(d.view().msg, "");
        assert_eq!(u.cmds(), vec![(44, vec![0]), (44, vec![1, 2]), (45, vec![]), (57, vec![0, 0x80, 0x05])]);
        assert_eq!(u.mute, 0x8005);
        assert_eq!(d.view().seq_mute, Some(0x8005));
        assert!(d.view().on && d.is_on());
        // unmute T1: no second LIVE ON; MIXER read again first
        u.sent.clear();
        d.handle(&mut u, LiveCmd::SeqMute { track: 0, muted: false }, t0);
        assert_eq!(u.cmds(), vec![(45, vec![]), (57, vec![0, 0x80, 0x04])]);
    }

    #[test]
    fn the_lease_is_renewed_every_5_s_and_ends_after_a_minute_idle() {
        let mut u = Unit::new();
        let mut d = LiveDriver::new();
        let t0 = Instant::now();
        d.tick(&mut u, t0);
        assert!(u.sent.is_empty(), "nothing sent before a SEQ press");
        d.handle(&mut u, LiveCmd::SeqMute { track: 0, muted: true }, t0);
        u.sent.clear();
        d.tick(&mut u, t0 + Duration::from_secs(2));
        assert!(u.sent.is_empty(), "renewed only every 5 s");
        d.tick(&mut u, t0 + Duration::from_secs(5));
        assert_eq!(u.cmds(), vec![(44, vec![0]), (45, vec![])]);
        u.sent.clear();
        d.tick(&mut u, t0 + IDLE_OFF);
        assert_eq!(u.cmds(), vec![(44, vec![0]), (44, vec![2])], "LIVE OFF after a minute without a write (STATUS first)");
        assert!(!d.is_on() && u.lc_on == 0);
        u.sent.clear();
        d.tick(&mut u, t0 + IDLE_OFF + RENEW);
        assert!(u.sent.is_empty());
    }

    #[test]
    fn remote_control_off_and_old_builds_are_said_in_words_and_nothing_is_written() {
        let mut u = Unit::new();
        u.remote = false;
        let mut d = LiveDriver::new();
        d.handle(&mut u, LiveCmd::SeqMute { track: 0, muted: true }, Instant::now());
        assert!(d.view().msg.contains("REMOTE CONTROL is off"), "{}", d.view().msg);
        assert!(u.cmds().iter().all(|(c, _)| *c != 57));
        let mut u = Unit::new();
        u.proto = 14;
        let mut d = LiveDriver::new();
        d.handle(&mut u, LiveCmd::SeqMute { track: 0, muted: true }, Instant::now());
        assert!(d.view().msg.contains("needs 15"), "{}", d.view().msg);
        assert_eq!(u.cmds(), vec![(44, vec![0])], "no LIVE ON with a push on an old build");
        let mut u = Unit::new();
        u.silent = true;
        let mut d = LiveDriver::new();
        d.handle(&mut u, LiveCmd::Sync, Instant::now());
        assert!(d.view().msg.contains("no answer"));
    }

    #[test]
    fn a_lost_lease_is_taken_again_once() {
        let mut u = Unit::new();
        let mut d = LiveDriver::new();
        let t0 = Instant::now();
        d.handle(&mut u, LiveCmd::SeqMute { track: 0, muted: true }, t0);
        u.lc_on = 0; // the DN2 dropped it (10 s without a request)
        u.sent.clear();
        d.handle(&mut u, LiveCmd::SeqMute { track: 1, muted: true }, t0);
        assert_eq!(u.cmds(), vec![(45, vec![]), (57, vec![0, 0, 3]), (44, vec![0]), (44, vec![1, 2]), (57, vec![0, 0, 3])]);
        assert_eq!(u.mute, 3);
    }

    #[test]
    fn another_hosts_bits_are_kept_on_and_off() {
        let mut u = Unit { proto: 21, ..Unit::new() };
        u.lc_on = 0x20; // Fades holds the cue pair
        let mut d = LiveDriver::new();
        let t0 = Instant::now();
        d.handle(&mut u, LiveCmd::SeqMute { track: 0, muted: true }, t0);
        assert_eq!(u.lc_on, 0x30, "ours added to Fades' 0x20");
        u.sent.clear();
        d.off(&mut u);
        assert_eq!(u.cmds(), vec![(44, vec![0]), (44, vec![1, 0x20])], "only ours goes: Fades' bit stays on");
        assert_eq!(u.lc_on, 0x20);
        u.lc_on = 0x10;
        d.handle(&mut u, LiveCmd::SeqMute { track: 1, muted: true }, t0);
        u.sent.clear();
        d.off(&mut u);
        assert_eq!(u.cmds(), vec![(44, vec![0]), (44, vec![2])], "nobody else: LIVE OFF");
    }

    #[test]
    fn cue_needs_no_live_on_and_the_dn2s_answer_is_shown() {
        let mut u = Unit::new();
        let mut d = LiveDriver::new();
        let t0 = Instant::now();
        d.handle(&mut u, LiveCmd::Cue(Some(4)), t0);
        assert_eq!(u.cmds(), vec![(76, vec![2, 0, 0x10])]);
        assert_eq!(d.view().cue.and_then(|c| c.track()), Some(4));
        assert!(!d.is_on());
        d.handle(&mut u, LiveCmd::Cue(None), t0);
        assert_eq!(u.cmds()[1], (76, vec![0, 0, 0]));
        assert_eq!(d.view().cue.and_then(|c| c.track()), None);
    }

    #[test]
    fn moving_vol_or_mix_keeps_the_cued_track() {
        let mut u = Unit::new();
        let mut d = LiveDriver::new();
        let t0 = Instant::now();
        d.handle(&mut u, LiveCmd::Cue(Some(15)), t0);
        u.sent.clear();
        d.handle(&mut u, LiveCmd::CueLevels { vol: 100, mix: 64 }, t0 + Duration::from_millis(10));
        assert_eq!(u.cmds(), vec![(76, vec![2, 0x80, 0x00, 100, 64])], "fresh state: no read, mode and mask kept");
        assert_eq!((u.cue.mode, u.cue.mask, u.cue.vol, u.cue.mix), (2, 0x8000, 100, 64));
        // the cue was moved on the DN2 meanwhile: an old reading is refreshed first, its track kept
        u.cue.mask = 0x0002;
        u.sent.clear();
        d.handle(&mut u, LiveCmd::CueLevels { vol: 90, mix: 64 }, t0 + Duration::from_secs(2));
        assert_eq!(u.cmds(), vec![(44, vec![0]), (76, vec![2, 0x00, 0x02, 90, 64])]);
        // no cue: VOL alone, mode 0
        d.handle(&mut u, LiveCmd::Cue(None), t0 + Duration::from_secs(2));
        u.sent.clear();
        d.handle(&mut u, LiveCmd::CueLevels { vol: 80, mix: 10 }, t0 + Duration::from_secs(2));
        assert_eq!(u.cmds(), vec![(76, vec![0, 0, 0, 80, 10])]);
    }

    #[test]
    fn only_this_file_builds_live_requests_and_only_the_allow_listed_ones() {
        let non_test = |src: &'static str| src.split("#[cfg(test)]").next().unwrap();
        for (name, src) in [("app.rs", include_str!("app.rs")), ("midi.rs", include_str!("midi.rs")), ("strips.rs", include_str!("strips.rs")), ("strip_ctl.rs", include_str!("strip_ctl.rs"))] {
            assert!(!non_test(src).contains("LiveRequest::"), "{name} builds a live request");
        }
        let me = non_test(include_str!("livectl.rs"));
        let allowed = ["status(", "on_no_push(", "on_for(", "on_keeping(", "off_keeping(", "off(", "mixer(", "mute_set(", "cue_set(", "cue_set_full("];
        for call in me.split("LiveRequest::").skip(1) {
            assert!(allowed.iter().any(|a| call.starts_with(a)), "LiveRequest::{}", &call[..call.len().min(20)]);
        }
    }

    #[test]
    fn outside_usb_cue_the_dn2_drops_the_cue_and_the_next_reading_shows_it() {
        let mut u = Unit::new();
        u.usb_cue = false;
        let mut d = LiveDriver::new();
        let t0 = Instant::now();
        d.handle(&mut u, LiveCmd::Cue(Some(1)), t0);
        assert_eq!(d.view().cue.and_then(|c| c.track()), Some(1), "the answer echoes the cue");
        d.handle(&mut u, LiveCmd::Sync, t0);
        assert_eq!(d.view().cue.and_then(|c| c.track()), None, "cleared at the DN2's next pass");
    }
}
