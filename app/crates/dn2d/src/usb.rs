// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The DN2 over USB: interface 3 through `obusb::UsbTransport` (raw bodies), interfaces 1-2 through
//! `obusb::AudioPipe` writing straight into the shared ring from its real-time thread.

use crate::backend::{Backend, Deliver, FromDevice};
use crate::follow::Allow;
use crate::shm::RingWriter;
use crate::stream::Stream;
use obclient::Transport;
use obusb::transport::Inbound;
use obusb::{AudioOptions, AudioPipe, AudioStats, UsbTransport};
use std::sync::Arc;

pub struct UsbBackend {
    sync: Allow,
    opts: AudioOptions,
    link: Option<UsbTransport>,
    forwarder: Option<std::thread::JoinHandle<()>>,
    pipe: Option<AudioPipe>,
    stats: Arc<AudioStats>,
}

impl UsbBackend {
    pub fn new(opts: AudioOptions, sync: Allow) -> UsbBackend {
        UsbBackend { sync, opts, link: None, forwarder: None, pipe: None, stats: Arc::new(AudioStats::default()) }
    }

    /// What its audio pipe is started with.
    pub fn options(&self) -> AudioOptions {
        self.opts
    }
}

impl Backend for UsbBackend {
    fn kind(&self) -> &'static str {
        "USB"
    }

    fn firmware(&self) -> Box<dyn crate::firmware::Firmware> {
        Box::new(crate::firmware::MidiFirmware::default())
    }

    fn open(&mut self, mut deliver: Deliver) -> Result<Option<String>, String> {
        let Ok(info) = obusb::find_dn2() else { return Ok(None) };
        let mut t = UsbTransport::new();
        t.connect().map_err(|e| e.to_string())?;
        let rx = t.take_raw().ok_or("the USB link gave no reader")?;
        let fwd = std::thread::Builder::new()
            .name("dn2d-usb-forward".into())
            .spawn(move || {
                // ends when the transport's reader stops (close) and drops its sender
                while let Ok(m) = rx.recv() {
                    match m {
                        Inbound::Body(b) => deliver(FromDevice::Body(b)),
                        Inbound::Failed(e) => deliver(FromDevice::Failed(format!("USB read failed: {e}"))),
                    }
                }
            })
            .map_err(|e| e.to_string())?;
        self.link = Some(t);
        self.forwarder = Some(fwd);
        Ok(Some(info.product_string().unwrap_or("Digitone II").to_string()))
    }

    fn send(&mut self, body: &[u8]) -> Result<(), String> {
        self.link.as_ref().ok_or("no DN2")?.send_body(body).map_err(|e| e.to_string())
    }

    fn close(&mut self) {
        self.stop_audio();
        if let Some(mut t) = self.link.take() {
            t.close();
        }
        if let Some(f) = self.forwarder.take() {
            let _ = f.join();
        }
    }

    fn start_audio(&mut self, writer: RingWriter, log: &mut dyn FnMut(String)) -> Result<(), String> {
        let pipe = AudioPipe::start(self.opts, self.stats.clone(), Stream::new(writer, self.sync), log)?;
        log(format!("audio: \"{}\" streaming into the shared ring", pipe.name()));
        self.pipe = Some(pipe);
        Ok(())
    }

    fn stop_audio(&mut self) -> Option<String> {
        let mut p = self.pipe.take()?;
        p.stop();
        p.failure()
    }

    fn audio_alive(&self) -> bool {
        self.pipe.as_ref().is_some_and(AudioPipe::is_running)
    }

    fn audio_status(&self) -> Option<String> {
        Some(self.stats.line())
    }

    /// The configured transfer, while the pipe runs.
    fn transfer_frames(&self) -> u32 {
        if self.pipe.is_some() { self.opts.frames_per_transfer() as u32 } else { 0 }
    }
}

impl Drop for UsbBackend {
    fn drop(&mut self) {
        self.close();
    }
}
