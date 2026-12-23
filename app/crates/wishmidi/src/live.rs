// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! dn2-wishes live control, the few requests the app's track strips need (dn2-wishes
//! `docs/design/live-control/live-control.md`, `csrc/livectl/live.c` `lc_rx`, `csrc/livectl/set.c`, `csrc/cue/cue.c`).
//!
//! A [`LiveRequest`] is NOT a [`crate::request::Request`] (that type stays the read-only HELLO / GET) nor a USB MODE
//! request: it is sent only through [`crate::link::LiveWire`]. Its constructors are the whole allow-list:
//!
//! | cmd | what | args |
//! |---|---|---|
//! | 44 LIVE | STATUS (read; answers with REMOTE CONTROL off too) | `u8 0` |
//! | 44 LIVE | ON with `what` = 2 (`LC_DAC`: no note push, no step push, VOL still applied on the DN2) | `u8 1, u8 2` |
//! | 44 LIVE | OFF | `u8 2` |
//! | 45 MIXER | read: mute and solo masks, the 16 tracks' mixer bytes | none |
//! | 57 MUTE SET | the sequencer MUTE mask only (`which` 0; solo is never sent) | `u8 0, u16 mask` |
//! | 76 CUE SET | the cue: mode 0 off / 1 DIM / 2 BRIGHT, at most one track; optional VOL and MIX | `u8 mode, u16 mask [, u8 vol, u8 mix]` |
//!
//! | 49 TRACK | select the DN2's active track, as [TRK] + [TRIG n] (the app's track choice follows to the DN2) | `u8 track` |
//! | 53 PLAY | a note on / off on a track as its [TRIG] keys play it (the computer keyboard, `keynotes`) | `u8 track, u8 op, u8 note, u8 vel` |
//!
//! | 72 PRESET | 0 LOAD a +Drive preset into a track as a preview / 1 KEEP / 2 DISCARD / 3 STATE (read) | `u8 op [, u8 bank, u16 slot, u8 track]` |
//!
//! | 90 WISHES EDIT | 0 READ a track's 88 bytes / 1 SET one item / 2 NOTICES lease for the push 91 (`wedit.rs`) | `u8 op, ...` |
//! | 92 KIT | 0 STATE / 1 LIST / 2 SAVE / 3 LOAD (WRITES: after the User's yes, never retried; `kitstore.rs`) | `u8 op, ...` |
//! | 93 PRESET STORE | 0 STATE / 1 LIST / 2 SAVE (WRITES, as 92) | `u8 op, ...` |
//!
//! 44's sub 3 (ERASE), 53 PLAY's op 2 (the track's own note), the step writes and every other live command cannot be built here. 72 PRESET has no SAVE:
//! LOAD only changes a track's sound, as a preview; KEEP keeps it as the DN2's YES does, DISCARD puts the track's own
//! sound back (dn2-wishes `docs/design/live-control/live-control.md` "Stage 14", `csrc/livectl/preset.c`).
//!
//! The rules read in the code (2026-12-17): every live request answers status 7 while REMOTE CONTROL is OFF, except
//! LIVE STATUS. MUTE SET needs live control ON (`lc_on != 0`, set by LIVE ON with a non-zero `what`; LIVE ON `{1, 0}`
//! turns it OFF), else status 4. Any live request renews the 10 s lease. CUE SET does not test `lc_on` (only REMOTE
//! CONTROL), and the DN2 clears any cue at its next UI pass unless its USB mode is USB CUE (`cue_poll`, `usbcue_on`).

use crate::frame::{self, Reply};

pub const CMD_LIVE: u8 = 44;
pub const CMD_MIXER: u8 = 45;
pub const CMD_MUTE_SET: u8 = 57;
pub const CMD_CUE_SET: u8 = 76;
pub const CMD_PRESET: u8 = 72;
/// 53 PLAY (dn2-wishes `docs/design/live-control/live-control.md` "53 PLAY", `csrc/livectl/play.c`): stock's own
/// note on / off of a track's [TRIG] keys; every note it starts is counted and ended when live control ends.
pub const CMD_PLAY: u8 = 53;
/// 49 TRACK with an argument: the UI task selects that track at its next pass through stock's select (live-control
/// stage 2). Without one it is a read (not built here).
pub const CMD_TRACK: u8 = 49;
pub const PLAY_OFF: u8 = 0;
pub const PLAY_ON: u8 = 1;
pub const PLAY_ALL_OFF: u8 = 3;
/// PLAY's track 255: the DN2's active track.
pub const PLAY_ACTIVE_TRACK: u8 = 255;
/// PLAY came with live control's stage 5 (protocol 4).
pub const MIN_PROTO_PLAY: u8 = 4;
pub use crate::wedit::CMD_WEDIT;
/// Every command byte a [`LiveRequest`] can carry.
pub const ALLOWED_LIVE: [u8; 11] = [CMD_LIVE, CMD_MIXER, CMD_MUTE_SET, CMD_CUE_SET, CMD_TRACK, CMD_PLAY, CMD_PRESET, CMD_WEDIT, crate::mxedit::CMD_MXEDIT, crate::kitstore::CMD_KIT, crate::kitstore::CMD_PSTORE];
/// PRESET's ops: 0 LOAD, 1 KEEP, 2 DISCARD, 3 STATE (`preset.c` O_LOAD..O_STATE). There is no other.
pub const PRESET_LOAD: u8 = 0;
pub const PRESET_KEEP: u8 = 1;
pub const PRESET_DISCARD: u8 = 2;
pub const PRESET_STATE: u8 = 3;
pub const PRESET_OPS: [u8; 4] = [PRESET_LOAD, PRESET_KEEP, PRESET_DISCARD, PRESET_STATE];
/// LOAD's track 255: the DN2's active track.
pub const PRESET_ACTIVE_TRACK: u8 = 255;
/// The first live protocol with 72 PRESET (an older build answers it with status 2).
pub const MIN_PROTO_PRESET: u8 = 13;
/// LIVE's subs this crate can send: 0 STATUS, 1 ON, 2 OFF (never 3 ERASE).
pub const LIVE_SUBS: [u8; 3] = [0, 1, 2];
/// LIVE ON's `what` bit 1, `LC_DAC` (protocol 15): live control on with no note push and no step push.
pub const WHAT_NO_PUSH: u8 = 0x02;
/// LIVE ON's `what` bit 4, `LC_APP` (protocol 18, Wishes 2.0, claude/v2-next ebf11eb4): live control on for an app,
/// nothing pushed and NO popup on the DN2 (the User, 2026-12-17: "No popup for the app").
pub const WHAT_APP: u8 = 0x10;
/// The first live protocol that takes `what` = 0x10.
pub const MIN_PROTO_APP: u8 = 18;
/// The LIVE ON bit this app sends to a DN2 speaking live protocol `proto`.
pub fn own_bit(proto: u8) -> u8 {
    if proto >= MIN_PROTO_APP { WHAT_APP } else { WHAT_NO_PUSH }
}

/// The first live protocol that takes `what` = 2 (an older build answers status 2).
pub const MIN_PROTO_NO_PUSH: u8 = 15;
/// The first live protocol whose LIVE STATUS carries the cue (bytes 125..130).
pub const MIN_PROTO_CUE: u8 = 14;
/// Where the cue's 6 bytes start in LIVE STATUS.
pub const CUE_AT: usize = 125;

pub const ST_OK: u8 = 0;
pub const ST_ARGS: u8 = 2;
pub const ST_LEASE: u8 = 4;
pub const ST_FULL: u8 = 5;
/// PRESET only: not now (another track holds a preview).
pub const ST_NOW: u8 = 6;
pub const ST_REMOTE_OFF: u8 = 7;

/// CUE SET's modes.
pub const CUE_OFF: u8 = 0;
pub const CUE_DIM: u8 = 1;
pub const CUE_BRIGHT: u8 = 2;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum LiveError {
    /// Bit 15 of the sequence number is the link's "pause engine" bit: never set here.
    SeqBit15(u16),
    /// A CUE SET the DN2 would refuse (mode over 2, more than one track, VOL / MIX over 127).
    BadArgs(String),
}

impl std::fmt::Display for LiveError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            LiveError::SeqBit15(s) => write!(f, "sequence number {s:#06x} has bit 15 set (the pause-engine bit)"),
            LiveError::BadArgs(m) => write!(f, "{m}"),
        }
    }
}

impl std::error::Error for LiveError {}

/// One allow-listed live-control request.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct LiveRequest {
    seq: u16,
    cmd: u8,
    msg: Vec<u8>,
}

impl LiveRequest {
    /// 44 LIVE STATUS (read). Renews the lease while live control is on.
    pub fn status(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_LIVE, &[0])
    }

    /// 44 LIVE ON, `what` = 2: live control on, nothing pushed (the DN2 shows "JANK ON").
    pub fn on_no_push(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_LIVE, &[1, WHAT_NO_PUSH])
    }

    /// 44 LIVE ON, `what` = 0x10 (`LC_APP`, protocol 18): live control on, nothing pushed, no popup.
    pub fn on_app(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_LIVE, &[1, WHAT_APP])
    }

    /// The LIVE ON this app sends to a DN2 speaking live protocol `proto`: the app role from 18, else `what` = 2.
    pub fn on_for(seq: u16, proto: u8) -> Result<Self, LiveError> {
        if proto >= MIN_PROTO_APP {
            Self::on_app(seq)
        } else {
            Self::on_no_push(seq)
        }
    }

    /// 44 LIVE ON with this app's bit (as `on_for`) and every bit another host holds (`held`: LIVE STATUS byte 1 read
    /// just before; the User, 2026-12-20: each host keeps the other's bits, e.g. Fades' `LC_OBCUE` 0x20).
    pub fn on_keeping(seq: u16, proto: u8, held: u8) -> Result<Self, LiveError> {
        let own = own_bit(proto);
        Self::on_what(seq, own | (held & !own))
    }

    /// Instead of LIVE OFF while another host holds bits: LIVE ON with only theirs (`held` without this app's bit).
    /// `None`: nobody else holds any, send [`LiveRequest::off`].
    pub fn off_keeping(seq: u16, proto: u8, held: u8) -> Option<Result<Self, LiveError>> {
        let others = held & !own_bit(proto);
        (others != 0).then(|| Self::on_what(seq, others))
    }

    fn on_what(seq: u16, what: u8) -> Result<Self, LiveError> {
        if what == 0 || what >= 0x80 {
            return Err(LiveError::BadArgs(format!("LIVE ON what {what:#04x}")));
        }
        Self::build(seq, CMD_LIVE, &[1, what])
    }

    /// 44 LIVE OFF.
    pub fn off(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_LIVE, &[2])
    }

    /// 45 MIXER (read).
    pub fn mixer(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_MIXER, &[])
    }

    /// 57 MUTE SET, `which` 0: the whole sequencer MUTE mask (bit t = track t + 1).
    pub fn mute_set(seq: u16, mask: u16) -> Result<Self, LiveError> {
        let [hi, lo] = mask.to_be_bytes();
        Self::build(seq, CMD_MUTE_SET, &[0, hi, lo])
    }

    /// 76 CUE SET without VOL / MIX: `mode` 0..2, `mask` at most one bit (0 or mode 0 = no cue).
    pub fn cue_set(seq: u16, mode: u8, mask: u16) -> Result<Self, LiveError> {
        check_cue(mode, mask)?;
        let [hi, lo] = mask.to_be_bytes();
        Self::build(seq, CMD_CUE_SET, &[mode, hi, lo])
    }

    /// 76 CUE SET with VOL (0..127, the USB out volume) and MIX (0..127, 0 main alone, 127 the cue alone).
    pub fn cue_set_full(seq: u16, mode: u8, mask: u16, vol: u8, mix: u8) -> Result<Self, LiveError> {
        check_cue(mode, mask)?;
        if vol > 127 || mix > 127 {
            return Err(LiveError::BadArgs(format!("CUE SET VOL {vol} / MIX {mix}: 0..127")));
        }
        let [hi, lo] = mask.to_be_bytes();
        Self::build(seq, CMD_CUE_SET, &[mode, hi, lo, vol, mix])
    }

    /// 72 PRESET LOAD: preset `slot` (1..256) of bank `bank` (0..7 = A..H) into track `track` (0..15, or
    /// [`PRESET_ACTIVE_TRACK`]) as a preview. Answered "queued" (state 2); the outcome is STATE's.
    pub fn preset_load(seq: u16, bank: u8, slot: u16, track: u8) -> Result<Self, LiveError> {
        if bank > 7 || !(1..=256).contains(&slot) || (track > 15 && track != PRESET_ACTIVE_TRACK) {
            return Err(LiveError::BadArgs(format!("PRESET LOAD bank {bank} slot {slot} track {track}: bank 0..7, slot 1..256, track 0..15 or 255")));
        }
        let [hi, lo] = slot.to_be_bytes();
        Self::build(seq, CMD_PRESET, &[PRESET_LOAD, bank, hi, lo, track])
    }

    /// 49 TRACK: the DN2's active track becomes `track` (0..15).
    pub fn track_select(seq: u16, track: u8) -> Result<Self, LiveError> {
        if track > 15 {
            return Err(LiveError::BadArgs(format!("TRACK {track}: 0..15")));
        }
        Self::build(seq, CMD_TRACK, &[track])
    }

    /// 53 PLAY note on: `note` (0..127) at `vel` (1..127; 0 = the track's VEL) on `track` (0..15, or
    /// [`PLAY_ACTIVE_TRACK`]).
    pub fn play_on(seq: u16, track: u8, note: u8, vel: u8) -> Result<Self, LiveError> {
        if (track > 15 && track != PLAY_ACTIVE_TRACK) || note > 127 || vel > 127 {
            return Err(LiveError::BadArgs(format!("PLAY on track {track} note {note} vel {vel}: track 0..15 or 255, note and vel 0..127")));
        }
        Self::build(seq, CMD_PLAY, &[track, PLAY_ON, note, vel])
    }

    /// 53 PLAY note off of a note PLAY started on `track` (a key the User holds on the DN2 is left alone).
    pub fn play_off(seq: u16, track: u8, note: u8) -> Result<Self, LiveError> {
        if (track > 15 && track != PLAY_ACTIVE_TRACK) || note > 127 {
            return Err(LiveError::BadArgs(format!("PLAY off track {track} note {note}: track 0..15 or 255, note 0..127")));
        }
        Self::build(seq, CMD_PLAY, &[track, PLAY_OFF, note, 0])
    }

    /// 53 PLAY: every note PLAY holds, on every track, off.
    pub fn play_all_off(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_PLAY, &[PLAY_ACTIVE_TRACK, PLAY_ALL_OFF, 0, 0])
    }

    /// 72 PRESET KEEP: the previewed sound stays (as the DN2's YES).
    pub fn preset_keep(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_PRESET, &[PRESET_KEEP])
    }

    /// 72 PRESET DISCARD: the track's own sound comes back (as the DN2's NO).
    pub fn preset_discard(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_PRESET, &[PRESET_DISCARD])
    }

    /// 72 PRESET STATE (read; needs live control on like every PRESET op).
    pub fn preset_state(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, CMD_PRESET, &[PRESET_STATE])
    }

    /// 90 WISHES EDIT READ: track 0..15, or [`crate::wedit::ACTIVE_TRACK`]. Status 5 = ask again after a UI pass.
    pub fn wedit_read(seq: u16, track: u8) -> Result<Self, LiveError> {
        let args = crate::wedit::read_args(track)?;
        Self::build(seq, CMD_WEDIT, &args)
    }

    /// 90 WISHES EDIT SET: one item, `value` inside its static range, `base_gen` the READ's track gen (areas 0..4) or
    /// kit gen (area 5), or [`crate::wedit::NO_GEN_CHECK`]. Answered with a ticket; its end is in the next READ.
    pub fn wedit_set(seq: u16, track: u8, item: crate::wedit::WeditItem, value: u16, base_gen: u8) -> Result<Self, LiveError> {
        let args = crate::wedit::set_args(track, item, value, base_gen)?;
        Self::build(seq, CMD_WEDIT, &args)
    }

    /// 90 WISHES EDIT NOTICES: the push 91 comes for `lease_s` seconds (0 = off, 1..=3600); renew before it ends.
    pub fn wedit_notices(seq: u16, lease_s: u16) -> Result<Self, LiveError> {
        let args = crate::wedit::notices_args(lease_s)?;
        Self::build(seq, CMD_WEDIT, &args)
    }

    /// 88 MATRIX EDIT LIST: one track's live routes (0..=15, or 255 = the active one).
    pub fn mx_list(seq: u16, track: u8) -> Result<Self, LiveError> {
        let args = crate::mxedit::list_args(track).map_err(LiveError::BadArgs)?;
        Self::build(seq, crate::mxedit::CMD_MXEDIT, &args)
    }

    /// 88 MATRIX EDIT ADD / DEPTH / MUTE / REMOVE: answered QUEUED with a ticket; its reason comes in the next LIST.
    pub fn mx_edit(seq: u16, track: u8, e: crate::mxedit::MxEdit, base_gen: u8) -> Result<Self, LiveError> {
        let args = crate::mxedit::edit_args(track, e, base_gen).map_err(LiveError::BadArgs)?;
        Self::build(seq, crate::mxedit::CMD_MXEDIT, &args)
    }

    /// 92 KIT STATE (read).
    pub fn kit_state(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, crate::kitstore::CMD_KIT, &crate::kitstore::state_args())
    }

    /// 92 KIT LIST (read): kit names, `where_` 0 project / 1 library.
    pub fn kit_list(seq: u16, where_: u8, first: u16, count: u8) -> Result<Self, LiveError> {
        let args = crate::kitstore::kit_list_args(where_, first, count).map_err(LiveError::BadArgs)?;
        Self::build(seq, crate::kitstore::CMD_KIT, &args)
    }

    /// 92 KIT SAVE: WRITES the DN2's project or kit library. Only after the User's yes; never retried.
    pub fn kit_save(seq: u16, where_: u8, target: u16, overwrite: bool, base_pattern: u8, name: &str) -> Result<Self, LiveError> {
        let args = crate::kitstore::kit_save_args(where_, target, overwrite, base_pattern, name).map_err(LiveError::BadArgs)?;
        Self::build(seq, crate::kitstore::CMD_KIT, &args)
    }

    /// 92 KIT LOAD: replaces the active pattern's kit. Only after the User's yes; never retried.
    pub fn kit_load(seq: u16, where_: u8, source: u16, base_pattern: u8) -> Result<Self, LiveError> {
        let args = crate::kitstore::kit_load_args(where_, source, base_pattern).map_err(LiveError::BadArgs)?;
        Self::build(seq, crate::kitstore::CMD_KIT, &args)
    }

    /// 93 PRESET STORE STATE (read).
    pub fn pstore_state(seq: u16) -> Result<Self, LiveError> {
        Self::build(seq, crate::kitstore::CMD_PSTORE, &crate::kitstore::state_args())
    }

    /// 93 PRESET STORE LIST (read): preset names of `bank`.
    pub fn pstore_list(seq: u16, bank: u8, first: u16, count: u8) -> Result<Self, LiveError> {
        let args = crate::kitstore::preset_list_args(bank, first, count).map_err(LiveError::BadArgs)?;
        Self::build(seq, crate::kitstore::CMD_PSTORE, &args)
    }

    /// 93 PRESET STORE SAVE: WRITES a preset to the +Drive. Only after the User's yes; never retried.
    pub fn pstore_save(seq: u16, track: u8, bank: u8, slot: u16, overwrite: bool, name: &str) -> Result<Self, LiveError> {
        let args = crate::kitstore::preset_save_args(track, bank, slot, overwrite, name).map_err(LiveError::BadArgs)?;
        Self::build(seq, crate::kitstore::CMD_PSTORE, &args)
    }

    fn build(seq: u16, cmd: u8, args: &[u8]) -> Result<Self, LiveError> {
        if seq & 0x8000 != 0 {
            return Err(LiveError::SeqBit15(seq));
        }
        debug_assert!(ALLOWED_LIVE.contains(&cmd));
        Ok(Self { seq, cmd, msg: frame::encode(seq, cmd, args) })
    }

    pub fn seq(&self) -> u16 {
        self.seq
    }

    pub fn cmd(&self) -> u8 {
        self.cmd
    }

    /// The whole message, `F0 .. F7`.
    pub fn bytes(&self) -> &[u8] {
        &self.msg
    }
}

fn check_cue(mode: u8, mask: u16) -> Result<(), LiveError> {
    if mode > CUE_BRIGHT {
        return Err(LiveError::BadArgs(format!("CUE SET mode {mode}: 0..2")));
    }
    if mask & mask.wrapping_sub(1) != 0 {
        return Err(LiveError::BadArgs(format!("CUE SET mask {mask:#06x}: one track at most")));
    }
    Ok(())
}

/// The cue's 6 bytes (CUE SET's answer, LIVE STATUS 125..130).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct CueState {
    /// The DN2's cue mode (FUNC held in it).
    pub keys: bool,
    /// 0 none, 1 DIM, 2 BRIGHT.
    pub mode: u8,
    pub mask: u16,
    pub vol: u8,
    pub mix: u8,
}

impl CueState {
    pub fn decode(d: &[u8]) -> Option<Self> {
        let d = d.get(..6)?;
        Some(Self { keys: d[0] != 0, mode: d[1], mask: u16::from_be_bytes([d[2], d[3]]), vol: d[4], mix: d[5] })
    }

    /// The cued track (0-based), if any.
    pub fn track(&self) -> Option<u8> {
        (self.mode != CUE_OFF && self.mask != 0).then(|| self.mask.trailing_zeros() as u8)
    }
}

/// LIVE STATUS's parts the app reads.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct LiveStatus {
    pub proto: u8,
    /// LIVE ON's `what` bits now (0 = live control off).
    pub on: u8,
    pub lease_s: u8,
    pub cue: Option<CueState>,
}

impl LiveStatus {
    pub fn decode(d: &[u8]) -> Option<Self> {
        if d.len() < 3 {
            return None;
        }
        let cue = if d[0] >= MIN_PROTO_CUE { d.get(CUE_AT..).and_then(CueState::decode) } else { None };
        Some(Self { proto: d[0], on: d[1], lease_s: d[2], cue })
    }
}

/// MIXER's masks.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct MixerMasks {
    pub mute: u16,
    pub solo: u16,
    pub active_track: u8,
}

impl MixerMasks {
    pub fn decode(d: &[u8]) -> Option<Self> {
        let d = d.get(..9)?;
        let w = |k: usize| u32::from_be_bytes([d[k], d[k + 1], d[k + 2], d[k + 3]]) as u16;
        Some(Self { mute: w(0), solo: w(4), active_track: d[8] })
    }
}

/// How the last preview ended (STATE's `how`, `preset.c` H_NONE..H_EMPTY).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum PresetHow {
    None,
    KeptByHost,
    DiscardedByHost,
    KeptOnDn2,
    DiscardedOnDn2,
    /// The kit or the UI pattern changed under it: nothing restored.
    Dropped,
    /// Not now (a stock question, a popup, the JANK page, a MIDI track, ...).
    Refused,
    /// The slot is empty or unreadable: nothing changed.
    Empty,
    Unknown(u8),
}

impl PresetHow {
    pub fn from_byte(b: u8) -> Self {
        match b {
            0 => PresetHow::None,
            1 => PresetHow::KeptByHost,
            2 => PresetHow::DiscardedByHost,
            3 => PresetHow::KeptOnDn2,
            4 => PresetHow::DiscardedOnDn2,
            5 => PresetHow::Dropped,
            6 => PresetHow::Refused,
            7 => PresetHow::Empty,
            b => PresetHow::Unknown(b),
        }
    }

    pub fn text(&self) -> String {
        match self {
            PresetHow::None => "".into(),
            PresetHow::KeptByHost => "kept".into(),
            PresetHow::DiscardedByHost => "discarded: the track's own sound is back".into(),
            PresetHow::KeptOnDn2 => "kept on the DN2 (YES)".into(),
            PresetHow::DiscardedOnDn2 => "discarded on the DN2 (NO): the track's own sound is back".into(),
            PresetHow::Dropped => "dropped: the kit or the pattern changed on the DN2 (nothing restored)".into(),
            PresetHow::Refused => "refused by the DN2: not now (a question or popup up, or a MIDI track)".into(),
            PresetHow::Empty => "the slot is empty or unreadable: nothing changed".into(),
            PresetHow::Unknown(b) => format!("ended with code {b}"),
        }
    }
}

/// STATE's answer: `u8 state, u8 track, u16 seconds, u8 how, u8 machine, name[16]`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PresetState {
    /// 0 none, 1 pending, 2 a LOAD queued.
    pub state: u8,
    /// 0-based: the previewed track while pending, else the DN2's active track.
    pub track: u8,
    pub seconds: u16,
    pub how: PresetHow,
    pub machine: u8,
    /// The previewed sound's name (empty when nothing is pending).
    pub name: String,
}

pub const PRESET_NONE: u8 = 0;
pub const PRESET_PENDING: u8 = 1;
pub const PRESET_QUEUED: u8 = 2;

impl PresetState {
    pub fn decode(d: &[u8]) -> Option<Self> {
        let d = d.get(..22)?;
        Some(Self {
            state: d[0],
            track: d[1],
            seconds: u16::from_be_bytes([d[2], d[3]]),
            how: PresetHow::from_byte(d[4]),
            machine: d[5],
            name: preset_name(&d[6..22]),
        })
    }

    /// A preview is up or a LOAD waits for the DN2's next UI pass.
    pub fn busy(&self) -> bool {
        self.state == PRESET_PENDING || self.state == PRESET_QUEUED
    }
}

/// LOAD's answer: `u8 state (2 queued), u8 track (0-based)` (then a zero machine and name).
pub fn preset_load_ack(d: &[u8]) -> Option<(u8, u8)> {
    d.get(..2).map(|d| (d[0], d[1]))
}

/// KEEP / DISCARD's answer: `u8 0, u8 was` (the state before; 0 = nothing was pending).
pub fn preset_was(d: &[u8]) -> Option<u8> {
    d.get(1).copied()
}

/// A NUL-padded ASCII name of up to 16 bytes, trimmed.
fn preset_name(b: &[u8]) -> String {
    let end = b.iter().position(|&c| c == 0).unwrap_or(b.len());
    b[..end].iter().map(|&c| if (0x20..0x7F).contains(&c) { c as char } else { '?' }).collect::<String>().trim_end().to_string()
}

/// A reply's status in words, for the strip's line.
pub fn status_text(cmd: u8, st: u8) -> String {
    match st {
        ST_OK => "ok".into(),
        ST_NOW if cmd == CMD_PRESET => "DN2: not now (another track holds a preview: Keep or Discard it first)".into(),
        ST_ARGS if cmd == CMD_PRESET => format!("DN2: PRESET refused (Wishes older than live protocol {MIN_PROTO_PRESET}, or a bad bank / slot / track)"),
        ST_REMOTE_OFF => "DN2: REMOTE CONTROL is off (SETTINGS > SYSTEM > USB CONFIG)".into(),
        ST_LEASE => "DN2: live control is not on (LIVE ON first, or the 10 s lease ran out)".into(),
        ST_FULL => "DN2: 16 writes already waiting, try again".into(),
        ST_ARGS if cmd == CMD_LIVE => "DN2: LIVE refused (Wishes older than live protocol 15?)".into(),
        ST_ARGS => format!("DN2: command {cmd} refused its arguments (status 2)"),
        s => format!("DN2: command {cmd} answered status {s}"),
    }
}

/// Does `r` answer `req`?
pub fn answers(r: &Reply, req: &LiveRequest) -> bool {
    r.seq == req.seq() && r.cmd == req.cmd()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn hex(b: &[u8]) -> String {
        b.iter().map(|x| format!("{x:02x}")).collect::<Vec<_>>().join(" ")
    }

    /// body = u16 seq, u8 cmd, args; pack7 groups of 7 behind one top-bits byte (frame.rs).
    #[test]
    fn frames_are_byte_exact() {
        // seq 0x7a01: 7a 01 | cmd | args, every byte under 0x80 so each top-bits byte is 00
        assert_eq!(hex(LiveRequest::status(0x7a01).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 01 2c 00 f7");
        assert_eq!(hex(LiveRequest::on_no_push(0x7a02).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 02 2c 01 02 f7");
        assert_eq!(hex(LiveRequest::on_app(0x7a02).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 02 2c 01 10 f7");
        assert_eq!(LiveRequest::on_for(0x7a02, 17).unwrap().bytes(), LiveRequest::on_no_push(0x7a02).unwrap().bytes(), "below 18: what 2");
        assert_eq!(LiveRequest::on_for(0x7a02, 18).unwrap().bytes(), LiveRequest::on_app(0x7a02).unwrap().bytes(), "18 and up: the app role");
        assert_eq!(hex(LiveRequest::off(0x7a03).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 03 2c 02 f7");
        assert_eq!(hex(LiveRequest::mixer(0x7a04).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 04 2d f7");
        // MUTE SET which 0, mask 0x8005 (T1, T3, T16): body 7a 05 39 00 80 05 -> top bits 0x04 (5th byte 0x80)
        assert_eq!(hex(LiveRequest::mute_set(0x7a05, 0x8005).unwrap().bytes()), "f0 00 20 3c 7d 01 04 7a 05 39 00 00 05 f7");
        // CUE SET BRIGHT on T2: 7a 06 4c 02 00 02
        assert_eq!(hex(LiveRequest::cue_set(0x7a06, CUE_BRIGHT, 0x0002).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 06 4c 02 00 02 f7");
        // CUE SET off
        assert_eq!(hex(LiveRequest::cue_set(0x7a07, CUE_OFF, 0).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 07 4c 00 00 00 f7");
        // CUE SET with VOL 100, MIX 64 on T16 (mask 0x8000): 7a 08 4c 02 80 00 64 | 40 -> two groups
        assert_eq!(
            hex(LiveRequest::cue_set_full(0x7a08, CUE_BRIGHT, 0x8000, 100, 64).unwrap().bytes()),
            "f0 00 20 3c 7d 01 04 7a 08 4c 02 00 00 64 00 40 f7"
        );
    }

    #[test]
    fn the_frames_unpack_to_the_documented_bodies() {
        let body = |r: LiveRequest| frame::unpack7(&r.bytes()[6..r.bytes().len() - 1]);
        assert_eq!(body(LiveRequest::mute_set(0x10, 0xffff).unwrap()), [0x00, 0x10, 57, 0, 0xff, 0xff]);
        assert_eq!(body(LiveRequest::cue_set_full(0x11, 1, 0x0100, 127, 0).unwrap()), [0x00, 0x11, 76, 1, 0x01, 0x00, 127, 0]);
        assert_eq!(body(LiveRequest::on_no_push(0x12).unwrap()), [0x00, 0x12, 44, 1, 2]);
    }

    #[test]
    fn refused_arguments_never_make_a_request() {
        assert!(LiveRequest::cue_set(1, 3, 1).is_err(), "mode over 2");
        assert!(LiveRequest::cue_set(1, 2, 0b11).is_err(), "two tracks");
        assert!(LiveRequest::cue_set_full(1, 2, 1, 128, 0).is_err());
        assert!(LiveRequest::cue_set_full(1, 2, 1, 0, 128).is_err());
        assert_eq!(LiveRequest::status(0x8001), Err(LiveError::SeqBit15(0x8001)));
        assert!(LiveRequest::mute_set(0x8000, 0).is_err());
    }

    #[test]
    fn only_the_allow_listed_commands_and_subs_exist() {
        assert_eq!(ALLOWED_LIVE, [44, 45, 57, 76, 49, 53, 72, 90, 88, 92, 93]);
        let all = [
            LiveRequest::status(1).unwrap(),
            LiveRequest::on_no_push(2).unwrap(),
            LiveRequest::off(3).unwrap(),
            LiveRequest::mixer(4).unwrap(),
            LiveRequest::mute_set(5, 1).unwrap(),
            LiveRequest::cue_set(6, 1, 1).unwrap(),
            LiveRequest::cue_set_full(7, 0, 0, 1, 2).unwrap(),
            LiveRequest::on_app(8).unwrap(),
            LiveRequest::preset_load(9, 0, 1, 0).unwrap(),
            LiveRequest::preset_keep(10).unwrap(),
            LiveRequest::preset_discard(11).unwrap(),
            LiveRequest::preset_state(12).unwrap(),
            LiveRequest::wedit_read(13, 0).unwrap(),
            LiveRequest::wedit_set(14, 0, crate::wedit::WeditItem::FxAmount(crate::wedit::FxSlot::A), 1, 0).unwrap(),
            LiveRequest::wedit_notices(15, 60).unwrap(),
            LiveRequest::mx_list(16, 255).unwrap(),
            LiveRequest::mx_edit(17, 0, crate::mxedit::MxEdit::Remove { src: 0, dest: 40 }, 0xFF).unwrap(),
            LiveRequest::kit_state(18).unwrap(),
            LiveRequest::kit_list(19, 1, 0, 7).unwrap(),
            LiveRequest::kit_save(20, 1, 5, false, 0xFF, "X").unwrap(),
            LiveRequest::kit_load(21, 1, 5, 0).unwrap(),
            LiveRequest::pstore_state(22).unwrap(),
            LiveRequest::pstore_list(23, 0, 1, 7).unwrap(),
            LiveRequest::pstore_save(24, 0, 0, 1, false, "X").unwrap(),
            LiveRequest::play_on(25, 255, 60, 100).unwrap(),
            LiveRequest::play_off(26, 3, 60).unwrap(),
            LiveRequest::play_all_off(27).unwrap(),
            LiveRequest::track_select(28, 15).unwrap(),
        ];
        for r in &all {
            assert!(ALLOWED_LIVE.contains(&r.cmd()));
            let b = frame::unpack7(&r.bytes()[6..r.bytes().len() - 1]);
            match b[2] {
                CMD_LIVE => assert!(LIVE_SUBS.contains(&b[3]), "LIVE sub {}", b[3]),
                CMD_MUTE_SET => assert_eq!(b[3], 0, "MUTE SET: the mute mask only, never solo"),
                CMD_PLAY => assert!([PLAY_OFF, PLAY_ON, PLAY_ALL_OFF].contains(&b[4]), "PLAY op {}: on, off, all off only", b[4]),
                crate::mxedit::CMD_MXEDIT => assert!(b[3] <= crate::mxedit::OP_REMOVE, "MATRIX EDIT op {}: LIST, ADD, DEPTH, MUTE, REMOVE only", b[3]),
                crate::kitstore::CMD_KIT => assert!(b[3] <= crate::kitstore::OP_LOAD, "KIT op {}: STATE, LIST, SAVE, LOAD only", b[3]),
                crate::kitstore::CMD_PSTORE => assert!(b[3] <= crate::kitstore::OP_SAVE, "PRESET STORE op {}: STATE, LIST, SAVE only", b[3]),
                CMD_PRESET => assert!(PRESET_OPS.contains(&b[3]), "PRESET op {}: LOAD, KEEP, DISCARD, STATE only (no SAVE)", b[3]),
                _ => {}
            }
            if b[2] == CMD_LIVE && b[3] == 1 {
                assert!(b[4] == WHAT_NO_PUSH || b[4] == WHAT_APP, "LIVE ON never asks for a push: what {:#x}", b[4]);
            }
        }
        // the read-only allow-list is untouched
        assert_eq!(crate::request::ALLOWED, [1, 13]);
        // the constructors are the only way in: the source builds nothing but these eleven commands
        let src = include_str!("live.rs").split("#[cfg(test)]").next().unwrap();
        assert_eq!(src.matches("Self::build(seq, ").count(), 29);
        for line in src.lines().filter(|l| l.contains("Self::build(seq, ")) {
            assert!(["CMD_LIVE", "CMD_MIXER", "CMD_MUTE_SET", "CMD_CUE_SET", "CMD_TRACK", "CMD_PLAY", "CMD_PRESET", "CMD_WEDIT", "CMD_MXEDIT", "CMD_KIT", "CMD_PSTORE"].iter().any(|c| line.contains(c)), "{line}");
        }
    }

    /// `preset.c` lc_preset_rx reads rq[3] op, rq[4] bank, rq[5..7] slot (big-endian), rq[7] track after u16 seq, u8 cmd.
    #[test]
    fn preset_frames_are_byte_exact() {
        // LOAD H256 into the active track: 7a 10 48 00 07 01 00 | ff -> the second group's top bit for ff (0x40)
        assert_eq!(hex(LiveRequest::preset_load(0x7a10, 7, 256, 255).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 10 48 00 07 01 00 40 7f f7");
        // LOAD A001 into T1: 7a 11 48 00 00 00 01 | 00
        assert_eq!(hex(LiveRequest::preset_load(0x7a11, 0, 1, 0).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 11 48 00 00 00 01 00 00 f7");
        assert_eq!(hex(LiveRequest::preset_keep(0x7a12).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 12 48 01 f7");
        assert_eq!(hex(LiveRequest::preset_discard(0x7a13).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 13 48 02 f7");
        assert_eq!(hex(LiveRequest::preset_state(0x7a14).unwrap().bytes()), "f0 00 20 3c 7d 01 00 7a 14 48 03 f7");
        let body = |r: LiveRequest| frame::unpack7(&r.bytes()[6..r.bytes().len() - 1]);
        assert_eq!(body(LiveRequest::preset_load(0x20, 3, 0x00FF, 15).unwrap()), [0x00, 0x20, 72, 0, 3, 0x00, 0xFF, 15]);
        // what preset.c refuses with status 2 is never built
        for (b, s, t) in [(8, 1, 0), (0, 0, 0), (0, 257, 0), (0, 1, 16), (0, 1, 254)] {
            assert!(LiveRequest::preset_load(1, b, s, t).is_err(), "bank {b} slot {s} track {t}");
        }
        assert!(LiveRequest::preset_state(0x8000).is_err());
    }

    #[test]
    fn preset_answers_decode() {
        // STATE pending on T3 for 0x0102 s, how 0, machine 5, "BASS ONE" NUL padded
        let mut d = vec![1, 2, 0x01, 0x02, 0, 5];
        let mut name = b"BASS ONE".to_vec();
        name.resize(16, 0);
        d.extend_from_slice(&name);
        let s = PresetState::decode(&d).unwrap();
        assert_eq!(s, PresetState { state: 1, track: 2, seconds: 258, how: PresetHow::None, machine: 5, name: "BASS ONE".into() });
        assert!(s.busy());
        // nothing pending, the last one kept on the DN2
        let mut d = vec![0u8; 22];
        d[4] = 3;
        let s = PresetState::decode(&d).unwrap();
        assert_eq!((s.busy(), s.how, s.name.as_str()), (false, PresetHow::KeptOnDn2, ""));
        assert_eq!(PresetState::decode(&d[..21]), None, "a name shorter than 16 bytes");
        for (b, h) in [(0, PresetHow::None), (1, PresetHow::KeptByHost), (2, PresetHow::DiscardedByHost), (4, PresetHow::DiscardedOnDn2), (5, PresetHow::Dropped), (6, PresetHow::Refused), (7, PresetHow::Empty), (9, PresetHow::Unknown(9))] {
            assert_eq!(PresetHow::from_byte(b), h);
        }
        assert!(PresetHow::Empty.text().contains("empty"));
        assert_eq!(preset_load_ack(&[2, 4, 0]), Some((2, 4)));
        assert_eq!(preset_was(&[0, 1]), Some(1));
        assert_eq!(preset_was(&[0]), None);
        assert!(status_text(CMD_PRESET, ST_NOW).contains("another track"));
        assert!(status_text(CMD_PRESET, ST_ARGS).contains("13"));
    }

    #[test]
    fn answers_decode() {
        let mut st = vec![0u8; 131];
        st[0] = 17;
        st[1] = 2;
        st[2] = 9;
        st[CUE_AT..].copy_from_slice(&[0, 2, 0x00, 0x04, 100, 64]);
        let s = LiveStatus::decode(&st).unwrap();
        assert_eq!((s.proto, s.on, s.lease_s), (17, 2, 9));
        assert_eq!(s.cue, Some(CueState { keys: false, mode: 2, mask: 4, vol: 100, mix: 64 }));
        assert_eq!(s.cue.unwrap().track(), Some(2));
        assert_eq!(CueState::default().track(), None);
        // protocol 13: no cue part
        st[0] = 13;
        assert_eq!(LiveStatus::decode(&st).unwrap().cue, None);
        let mut mx = vec![0u8; 106];
        mx[..9].copy_from_slice(&[0, 0, 0x80, 0x05, 0, 0, 0, 0x02, 3]);
        assert_eq!(MixerMasks::decode(&mx), Some(MixerMasks { mute: 0x8005, solo: 2, active_track: 3 }));
        assert_eq!(MixerMasks::decode(&mx[..8]), None);
    }
}
