// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! macOS: the DN2's sound from the CoreAudio device of Elektron's driver (option A).

use crate::hal::{self, input_proc, DeviceInfo, IoHandle, Scope};
use crate::source::{AudioSource, SourceInfo};
use crate::stream::InputState;
use std::ffi::c_void;

/// The CoreAudio input device (option A).
pub struct CoreAudioSource {
    /// `None`: whatever the Digitone II is called.
    name: Option<String>,
    dev: Option<DeviceInfo>,
    handle: Option<IoHandle>,
    state: *mut InputState,
}

impl CoreAudioSource {
    pub fn new(name: Option<String>) -> Self {
        CoreAudioSource { name, dev: None, handle: None, state: std::ptr::null_mut() }
    }
}

impl AudioSource for CoreAudioSource {
    fn describe(&self) -> String {
        format!("CoreAudio \"{}\"", self.name.as_deref().unwrap_or("Digitone II"))
    }

    fn probe(&mut self, devs: &[DeviceInfo]) -> Result<Option<SourceInfo>, String> {
        let found = match &self.name {
            Some(n) => hal::find_by_name(devs, n),
            None => hal::find_dn2(devs),
        };
        let Some(dev) = found else { return Ok(None) };
        if !hal::streams_are_float32(dev.id, Scope::Input) {
            return Err(format!("\"{}\" input is not 32-bit float PCM; unsupported", dev.name));
        }
        self.dev = Some(dev.clone());
        Ok(Some(SourceInfo {
            name: dev.name.clone(),
            rate: dev.rate,
            channels: dev.in_channels,
            burst_frames: hal::buffer_frames(dev.id),
            fixed_latency_frames: hal::fixed_latency_frames(dev.id, Scope::Input),
            jitter_frames: 0,
        }))
    }

    fn start(&mut self, input: InputState) -> Result<(), String> {
        let dev = self.dev.as_ref().ok_or("probe first")?;
        let state = Box::into_raw(Box::new(input));
        match IoHandle::start(dev.id, input_proc, state as *mut c_void) {
            Ok(h) => {
                self.handle = Some(h);
                self.state = state;
                Ok(())
            }
            Err(e) => {
                drop(unsafe { Box::from_raw(state) });
                Err(e.to_string())
            }
        }
    }

    fn alive(&self, devs: &[DeviceInfo]) -> bool {
        self.dev.as_ref().is_some_and(|d| devs.iter().any(|x| x.id == d.id && x.name == d.name))
    }

    fn stop(&mut self) {
        // order matters: the handle (and its callback) must stop before the state is freed
        self.handle.take();
        if !self.state.is_null() {
            drop(unsafe { Box::from_raw(self.state) });
            self.state = std::ptr::null_mut();
        }
    }
}

impl Drop for CoreAudioSource {
    fn drop(&mut self) {
        self.stop();
    }
}
