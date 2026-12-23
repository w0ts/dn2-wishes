// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The seam between the UI and the wire. A later firmware-SysEx transport implements the same trait.

use crate::error::Result;
use crate::kit::Kit;
use std::sync::mpsc::Receiver;

/// The highest Overbridge parameter id of OS 1.12 (protocol.md: 321 records, ids 0x0000..0x0183). dn2-wishes adds no
/// id: its FILTER 2, ENV2, LFO 4 and matrix values have none, so nothing above this may ever be written.
pub const MAX_PARAM_ID: u16 = 0x0183;

/// A parameter changed on the DN2 (knob turned, p-lock, preset load...).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ParamChange {
    /// 0-based track.
    pub track: u8,
    /// Overbridge parameter id (design/params.json).
    pub id: u16,
    /// High byte = the 0..127 value, low byte = fine.
    pub value: u16,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Event {
    Param(ParamChange),
    /// The active track changed on the DN2 (0-based).
    ActiveTrack(u8),
    /// A track's sequencer mute changed on the DN2 (`30 1b`, id 0x0008; 0-based track). Measured 2026-12-17:
    /// [FUNC] + [TRIG] on the DN2 sends it, value 01 muted / 00 unmuted.
    SeqMute { track: u8, muted: bool },
    /// A kit object arrived that `Transport::request_kit` asked for.
    Kit(Box<Kit>),
    /// The link ended (the reason is for the user).
    Closed(String),
}

pub trait Transport: Send {
    /// Open the session. Must be paired with [`Transport::close`] (also done on drop).
    fn connect(&mut self) -> Result<()>;
    /// Read the active kit (read only).
    fn read_kit(&mut self) -> Result<Kit>;
    /// Ask for the active kit again while subscribed; it arrives as `Event::Kit` (machine type changed on the DN2).
    fn request_kit(&self) -> Result<()>;
    /// Start delivering changes from the DN2. Call once, after `connect`.
    fn subscribe(&mut self) -> Result<Receiver<Event>>;
    /// Set a parameter on the DN2 (`value`: high byte = the 0..127 value, low byte = fine).
    fn set_parameter(&self, track: u8, id: u16, value: u16) -> Result<()>;
    /// Send a message that passed the allow-list (`crate::send`: classes 05, 06, 09, 0f only), in an `e0` async body
    /// on the plugin channel (never the Engine's 46000). A transport without it refuses.
    fn send_checked(&self, _msg: &crate::send::Checked) -> Result<()> {
        Err(crate::Error::State("this link cannot send sound headers, kit FX or track levels"))
    }
    /// End the session and release every port. Safe to call twice.
    fn close(&mut self);
    /// A short name for the top bar.
    fn describe(&self) -> String;
}
