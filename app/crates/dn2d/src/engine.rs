// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2 through Elektron's Overbridge Engine (option A) as a dn2d backend: the same bodies as interface 3 on USB, carried
//! by the Engine's plugin port (46010, design/protocol.md). Elektron's plugin does its Total Recall exactly this way
//! (localhost recordings of 2026-12-18, design/capture-recall-results.md: `50 04`, `50 0b`, GET `20 1d`, SET `10 1d` on
//! 46010), so dn2d's recall runs unchanged on it. For a computer with
//! Elektron's driver on: Windows always (design/windows.md), the Mac when its driver extension holds the DN2 (the User,
//! 2026-12-21: "both ways").
//!
//! The Engine serves one client at a time: dn2d is that client for the app and every plugin instance together.

use crate::backend::{Backend, Deliver, FromDevice};
use crate::shm::RingWriter;
use obclient::{OverbridgeTransport, Transport};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::Arc;
use std::thread::JoinHandle;

/// The Engine's audio is read on Windows and macOS only (`engine_audio.rs`).
pub const NO_AUDIO: &str = "the DN2's audio through Elektron's Overbridge Engine is read on Windows and macOS only";

#[derive(Default)]
pub struct EngineBackend {
    /// What may go to the DN2 of the host's song, in the Engine's extra bytes (`follow.rs`).
    sync: crate::follow::Allow,
    link: Option<OverbridgeTransport>,
    reader: Option<(Arc<AtomicBool>, JoinHandle<()>)>,
    #[cfg(any(windows, target_os = "macos"))]
    audio: Option<crate::engine_audio::EngineAudio>,
    audio_stats: Arc<crate::engine_audio::Stats>,
}

impl EngineBackend {
    pub fn new(sync: crate::follow::Allow) -> EngineBackend {
        let mut e = EngineBackend::default();
        e.sync = sync;
        e
    }
}

impl Backend for EngineBackend {
    fn kind(&self) -> &'static str {
        "Overbridge Engine"
    }

    fn firmware(&self) -> Box<dyn crate::firmware::Firmware> {
        Box::new(crate::firmware::MidiFirmware::default())
    }

    /// Connects to the Engine; the caller has checked that Elektron's driver holds a DN2 (an Engine without one answers
    /// nothing until a timeout).
    fn open(&mut self, mut deliver: Deliver) -> Result<Option<String>, String> {
        self.close();
        let mut t = OverbridgeTransport::new();
        t.connect().map_err(|e| e.to_string())?;
        let mut bodies = t.take_bodies().map_err(|e| e.to_string())?;
        let stop = Arc::new(AtomicBool::new(false));
        let st = stop.clone();
        let reader = std::thread::Builder::new()
            .name("dn2d-engine-read".into())
            .spawn(move || {
                while !st.load(Relaxed) {
                    match bodies.next_frame() {
                        Ok(Some(b)) => deliver(FromDevice::Body(b)),
                        Ok(None) => {}
                        Err(e) => {
                            if !st.load(Relaxed) {
                                deliver(FromDevice::Failed(format!("Overbridge Engine link: {e}")));
                            }
                            break;
                        }
                    }
                }
            })
            .map_err(|e| e.to_string())?;
        let name = t.describe();
        self.link = Some(t);
        self.reader = Some((stop, reader));
        Ok(Some(format!("Digitone II ({name})")))
    }

    fn send(&mut self, body: &[u8]) -> Result<(), String> {
        self.link.as_ref().ok_or("no DN2")?.send_body(body).map_err(|e| e.to_string())
    }

    fn close(&mut self) {
        self.stop_audio();
        if let Some((stop, _)) = &self.reader {
            stop.store(true, Relaxed);
        }
        // closing the sockets ends the reader's blocking read
        if let Some(mut t) = self.link.take() {
            t.close();
        }
        if let Some((_, r)) = self.reader.take() {
            let _ = r.join();
        }
    }

    #[cfg(any(windows, target_os = "macos"))]
    fn start_audio(&mut self, writer: RingWriter, log: &mut dyn FnMut(String)) -> Result<(), String> {
        let id = self.link.as_ref().and_then(|t| t.stream_id()).ok_or("the Engine gave no audio stream id")?.to_string();
        self.audio_stats = Arc::new(crate::engine_audio::Stats::default());
        // the host's song in the Engine's extra bytes, a word a frame as on USB (follow.rs ENGINE_SLOT)
        let sink = crate::stream::Stream::for_engine(writer, self.sync);
        let a = crate::engine_audio::EngineAudio::start(&id, sink, self.audio_stats.clone())?;
        log(format!("audio: \"{}\" streaming into the shared ring", a.name()));
        self.audio = Some(a);
        Ok(())
    }

    #[cfg(not(any(windows, target_os = "macos")))]
    fn start_audio(&mut self, _writer: RingWriter, _log: &mut dyn FnMut(String)) -> Result<(), String> {
        Err(NO_AUDIO.into())
    }

    #[cfg(any(windows, target_os = "macos"))]
    fn stop_audio(&mut self) -> Option<String> {
        self.audio.take()?.stop()
    }

    #[cfg(not(any(windows, target_os = "macos")))]
    fn stop_audio(&mut self) -> Option<String> {
        None
    }

    #[cfg(any(windows, target_os = "macos"))]
    fn audio_alive(&self) -> bool {
        self.audio.as_ref().is_some_and(|a| a.is_running())
    }

    #[cfg(not(any(windows, target_os = "macos")))]
    fn audio_alive(&self) -> bool {
        false
    }

    fn audio_status(&self) -> Option<String> {
        Some(self.audio_stats.line())
    }

    /// The Engine's own block, as its newest one said (0 before the first; never dn2d's USB setting).
    fn transfer_frames(&self) -> u32 {
        u32::try_from(self.audio_stats.block_frames.load(Relaxed)).unwrap_or(0)
    }
}

impl Drop for EngineBackend {
    fn drop(&mut self) {
        self.close();
    }
}

/// Which of the two links dn2d's DN2 is on now.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Active {
    Usb,
    Engine,
}

/// dn2d's DN2 by whichever link the computer allows, chosen at every open: direct USB (B) when the interfaces are free,
/// Elektron's Engine (A) when its driver holds them, on Windows and on the Mac alike. dn2d is then the Engine's one client
/// for the app and the plugins (the app's own A link goes through dn2d, `dn2ui::link`).
pub struct AutoBackend {
    usb: crate::usb::UsbBackend,
    engine: EngineBackend,
    active: Option<Active>,
}

/// What `choose` decided for one open.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Pick {
    Usb,
    Engine,
    /// No DN2 in OVERBRIDGE mode: try later.
    Absent,
    /// There, but neither link can use it (the reason).
    Unusable(String),
}

/// The pick for these owners (1-3 as `obusb::owners` reads them) on a system that may use the Engine.
pub fn choose(owners: &[obusb::InterfaceOwner], engine_allowed: bool) -> Pick {
    match obusb::owners::decide(owners) {
        obusb::LinkChoice::Usb => Pick::Usb,
        _ if owners.is_empty() => Pick::Absent,
        _ if engine_allowed && owners.iter().any(|o| o.owner.as_deref().is_some_and(obusb::owners::is_elektron_driver)) => Pick::Engine,
        // Elektron's driver on, but the Engine not to be used: B's claim gives the reason
        _ if !engine_allowed => Pick::Usb,
        obusb::LinkChoice::Engine(why) => Pick::Unusable(why),
    }
}

impl AutoBackend {
    pub fn new(usb: crate::usb::UsbBackend, sync: crate::follow::Allow) -> AutoBackend {
        AutoBackend { usb, engine: EngineBackend::new(sync), active: None }
    }

    /// What direct USB (B) streams with.
    pub fn usb_options(&self) -> obusb::AudioOptions {
        self.usb.options()
    }

    fn current(&mut self) -> Option<&mut dyn Backend> {
        match self.active? {
            Active::Usb => Some(&mut self.usb),
            Active::Engine => Some(&mut self.engine),
        }
    }
}

impl Backend for AutoBackend {
    fn kind(&self) -> &'static str {
        match self.active {
            Some(Active::Engine) => self.engine.kind(),
            _ => self.usb.kind(),
        }
    }

    fn firmware(&self) -> Box<dyn crate::firmware::Firmware> {
        self.usb.firmware()
    }

    fn open(&mut self, deliver: Deliver) -> Result<Option<String>, String> {
        self.close();
        let pick = match obusb::owners::interface_owners() {
            Ok(o) => choose(&o, true),
            // B's own search then says what is wrong
            Err(_) if !cfg!(windows) => Pick::Usb,
            Err(e) => Pick::Unusable(e),
        };
        let (active, r) = match pick {
            Pick::Usb => (Active::Usb, self.usb.open(deliver)),
            Pick::Engine => (Active::Engine, self.engine.open(deliver)),
            Pick::Absent => return Ok(None),
            Pick::Unusable(why) => return Err(why),
        };
        if matches!(r, Ok(Some(_))) {
            self.active = Some(active);
        }
        r
    }

    fn send(&mut self, body: &[u8]) -> Result<(), String> {
        self.current().ok_or("no DN2")?.send(body)
    }

    fn close(&mut self) {
        if let Some(b) = self.current() {
            b.close();
        }
        self.active = None;
    }

    fn start_audio(&mut self, writer: RingWriter, log: &mut dyn FnMut(String)) -> Result<(), String> {
        self.current().ok_or("no DN2")?.start_audio(writer, log)
    }

    fn stop_audio(&mut self) -> Option<String> {
        self.current()?.stop_audio()
    }

    fn audio_alive(&self) -> bool {
        match self.active {
            Some(Active::Usb) => self.usb.audio_alive(),
            Some(Active::Engine) => self.engine.audio_alive(),
            None => false,
        }
    }

    fn audio_status(&self) -> Option<String> {
        match self.active {
            Some(Active::Usb) => self.usb.audio_status(),
            Some(Active::Engine) => self.engine.audio_status(),
            None => None,
        }
    }

    fn transfer_frames(&self) -> u32 {
        match self.active {
            Some(Active::Usb) => self.usb.transfer_frames(),
            Some(Active::Engine) => self.engine.transfer_frames(),
            None => 0,
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use obusb::InterfaceOwner;

    fn all(owner: Option<&str>) -> Vec<InterfaceOwner> {
        (1..=3).map(|number| InterfaceOwner { number, owner: owner.map(str::to_string) }).collect()
    }

    #[test]
    fn elektrons_driver_picks_the_engine_on_both_systems() {
        assert_eq!(choose(&all(Some("OverbridgeUSBDriver")), true), Pick::Engine);
        assert_eq!(choose(&all(Some("se_elektron_overbridge_driverkit_driver")), true), Pick::Engine);
        assert_eq!(choose(&all(Some("se_elektron_overbridge_driverkit_driver")), false), Pick::Usb);
    }

    #[test]
    fn free_interfaces_pick_usb_and_nothing_waits() {
        assert_eq!(choose(&all(None), true), Pick::Usb);
        assert_eq!(choose(&[], true), Pick::Absent);
    }

    /// Through the Engine the stream's burst is the Engine's block, never the USB setting: 0 until its first block.
    #[test]
    fn the_engine_reports_its_own_block_not_the_usb_transfer() {
        let e = EngineBackend::new(crate::follow::Allow::Off);
        assert_eq!(e.transfer_frames(), 0);
        e.audio_stats.note(crate::engine_audio::Head { counter: 1, frames: 128, channels_in: 42 }, std::time::Instant::now(), &mut None);
        assert_eq!(e.transfer_frames(), 128);
        let usb = crate::usb::UsbBackend::new(obusb::AudioOptions { blocks_per_transfer: 12, ..Default::default() }, crate::follow::Allow::Off);
        let mut auto = AutoBackend::new(usb, crate::follow::Allow::Off);
        assert_eq!(auto.transfer_frames(), 0, "nothing open: not known");
        auto.engine = e;
        auto.active = Some(Active::Engine);
        assert_eq!(auto.transfer_frames(), 128, "the Engine's 128, not B's 84");
        auto.active = Some(Active::Usb);
        assert_eq!(auto.transfer_frames(), 0, "B without a running pipe");
    }

    #[test]
    fn no_driver_is_unusable_with_its_reason() {
        let p = choose(&all(Some(obusb::owners_win::NO_DRIVER)), true);
        assert!(matches!(&p, Pick::Unusable(why) if why.contains("no driver")), "{p:?}");
    }
}
