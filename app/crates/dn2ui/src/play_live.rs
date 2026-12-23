// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The computer keyboard's notes (`keynotes`) as dn2-wishes live control's 53 PLAY on the DN2's ACTIVE track (the
//! User, 2026-12-20: "it should not play on a midi channel! it should send a command to the dn2 to play on current
//! channel"): stock's own note on / off of the track's [TRIG] keys, whatever the MIDI settings. Every note PLAY starts
//! is counted on the DN2 and ended there when live control ends, so a lost note off cannot leave a note hanging.
//! Pure of threads: the MIDI worker (`midi.rs`) drives it under the shared lease (`livectl::LiveDriver::hold`).

use crate::livectl::{ask, LiveDriver};
use std::collections::HashMap;
use std::time::Instant;
use wishmidi::live::{self, CMD_PLAY, CMD_TRACK, MIN_PROTO_PLAY, PLAY_ACTIVE_TRACK, ST_LEASE, ST_OK};
use wishmidi::{LiveRequest, LiveWire};

/// One keyboard event for the worker.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PlayCmd {
    /// A note on the active track, at the track's own VEL (as its [TRIG] keys).
    On(u8),
    Off(u8),
    /// Every note PLAY holds, on every track (the window lost the keyboard).
    AllOff,
    /// 49 TRACK: the DN2's active track becomes this one (0..15), the app's track choice (the User, 2026-12-20: "it
    /// should follow dn2-> app and app->dn2").
    Select(u8),
}

#[derive(Default)]
pub struct Player {
    /// The track each sounding note went to (the DN2 answers the active track's number): its note off goes there, even
    /// when the active track changed while the key was held.
    played: HashMap<u8, u8>,
}

impl Player {
    pub fn handle<W: LiveWire>(&mut self, w: &mut W, live: &mut LiveDriver, cmd: PlayCmd, now: Instant) -> Result<(), String> {
        let off_track = match cmd {
            PlayCmd::Off(n) => self.played.get(&n).copied().unwrap_or(PLAY_ACTIVE_TRACK),
            _ => PLAY_ACTIVE_TRACK,
        };
        let make = |seq: u16| match cmd {
            PlayCmd::On(n) => LiveRequest::play_on(seq, PLAY_ACTIVE_TRACK, n, 0),
            PlayCmd::Off(n) => LiveRequest::play_off(seq, off_track, n),
            PlayCmd::AllOff => LiveRequest::play_all_off(seq),
            PlayCmd::Select(t) => LiveRequest::track_select(seq, t),
        };
        let proto = live.hold(w, now)?;
        if proto < MIN_PROTO_PLAY {
            return Err(format!("DN2: live protocol {proto}: PLAY needs {MIN_PROTO_PLAY} (update Wishes on the DN2)"));
        }
        for attempt in 0..2 {
            let r = ask(w, make(live.next_seq()))?;
            if let PlayCmd::Select(t) = cmd {
                eprintln!("live: TRACK T{} -> status {} data {:02x?}", t + 1, r.status, r.data);
            }
            match r.status {
                ST_OK => {
                    match cmd {
                        PlayCmd::On(n) => {
                            self.played.insert(n, r.data.first().copied().unwrap_or(PLAY_ACTIVE_TRACK));
                        }
                        PlayCmd::Off(n) => {
                            self.played.remove(&n);
                        }
                        PlayCmd::AllOff => self.played.clear(),
                        PlayCmd::Select(_) => {}
                    }
                    return Ok(());
                }
                ST_LEASE if attempt == 0 => {
                    live.lease_lost();
                    live.hold(w, now)?;
                }
                s => return Err(live::status_text(if matches!(cmd, PlayCmd::Select(_)) { CMD_TRACK } else { CMD_PLAY }, s)),
            }
        }
        Err(live::status_text(CMD_PLAY, ST_LEASE))
    }
}
