// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! What dn2d drives: the DN2 over USB (`UsbBackend`) or a fake one for tests and `dn2d --fake` (`FakeBackend`).

use crate::firmware::Firmware;
use crate::shm::RingWriter;

/// What the device side hands to dn2d's hub.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum FromDevice {
    /// One body from EP 0x82.
    Body(Vec<u8>),
    /// The message link died (unplugged, read failed).
    Failed(String),
}

/// Called from the device's reader thread for every body.
pub type Deliver = Box<dyn FnMut(FromDevice) + Send>;

pub trait Backend: Send {
    /// What it is, for the log ("USB", "fake").
    fn kind(&self) -> &'static str;
    /// How to ask its firmware about a recall.
    fn firmware(&self) -> Box<dyn Firmware>;
    /// Look for the DN2 and claim its message interface. `Ok(None)` = not there now (try later); `Ok(Some(name))` =
    /// claimed, bodies now go to `deliver`; `Err` = there but not usable (the reason is for the log).
    fn open(&mut self, deliver: Deliver) -> Result<Option<String>, String>;
    /// One body on EP 0x02 (blocks until the USB write ended).
    fn send(&mut self, body: &[u8]) -> Result<(), String>;
    /// Release everything (audio too). Safe to call twice.
    fn close(&mut self);
    /// Claim the audio interfaces and stream into `writer` (one transfer at a time, real-time thread).
    fn start_audio(&mut self, writer: RingWriter, log: &mut dyn FnMut(String)) -> Result<(), String>;
    /// Stop the stream and release interfaces 1-2. Returns the stream's failure, if it ended by one.
    fn stop_audio(&mut self) -> Option<String>;
    /// Is the stream still running?
    fn audio_alive(&self) -> bool;
    /// The stream's counters, one line.
    fn audio_status(&self) -> Option<String>;
    /// Frames the running stream delivers at once (what readers must hold as one burst); 0 = not known.
    fn transfer_frames(&self) -> u32 {
        0
    }
}
