// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Where the DN2's audio comes from, in front of the ring + resampler + fill controller:
//! - `CoreAudioSource` (macOS, `source_coreaudio`): the Overbridge CoreAudio device "Digitone II NAME" (option A, Elektron's driver);
//! - `UsbSource`: the DN2's own USB audio blocks (option B, `obusb::AudioPipe`), no Elektron software.
//!
//! Either way the DN2 is the clock master and the output side follows it through the fill controller.

use crate::meters::block_peaks;
use crate::hal::DeviceInfo;
use crate::stream::InputState;
use obusb::audio::{IN_CHANNELS, SAMPLE_RATE};
use obusb::{AudioOptions, AudioPipe, AudioStats};
use std::sync::Arc;
use std::time::{Duration, Instant};

/// What a source delivers once started.
#[derive(Debug, Clone, PartialEq)]
pub struct SourceInfo {
    pub name: String,
    pub rate: f64,
    pub channels: u32,
    /// Frames that arrive at once (the device buffer, or one USB transfer).
    pub burst_frames: u32,
    /// Latency before the frames reach us, beyond one burst.
    pub fixed_latency_frames: u32,
    /// How much later than one burst a delivery may come (thread stalls): the ring keeps this much more.
    pub jitter_frames: u32,
}

pub trait AudioSource {
    /// What it looks for, for messages.
    fn describe(&self) -> String;
    /// Is it there and usable now? `Ok(None)` = not now (try again later); `Err` = there but unusable.
    fn probe(&mut self, devs: &[DeviceInfo]) -> Result<Option<SourceInfo>, String>;
    /// Start pushing the chosen pair of channels into `input` (after a successful `probe`).
    fn start(&mut self, input: InputState) -> Result<(), String>;
    /// While running: is it still alive?
    fn alive(&self, devs: &[DeviceInfo]) -> bool;
    fn stop(&mut self);
    /// One more status line, if the source has its own counters.
    fn status(&self) -> Option<String> {
        None
    }
}

/// Minimum time between two USB start attempts (a failing start must not hammer the DN2).
const USB_RETRY: Duration = Duration::from_secs(2);

/// The DN2's USB audio blocks (option B).
pub struct UsbSource {
    opts: AudioOptions,
    pipe: Option<AudioPipe>,
    last_try: Option<Instant>,
    stats: Arc<AudioStats>,
    /// Start steps and failures, for the report.
    pub log: Vec<String>,
}

impl UsbSource {
    pub fn new(opts: AudioOptions) -> Self {
        UsbSource { opts, pipe: None, last_try: None, stats: Arc::new(AudioStats::default()), log: Vec::new() }
    }

    /// The counters of every pipe this source started (they add on across restarts).
    pub fn stats(&self) -> Arc<AudioStats> {
        self.stats.clone()
    }
}

/// The sink of the USB pipe: picks two of the 42 channels and feeds the ring.
pub(crate) fn usb_sink(mut input: InputState) -> impl FnMut(&[f32], usize) + Send + 'static {
    let [l, r] = input.channels;
    move |s: &[f32], n: usize| {
        if let Some(m) = &input.meters {
            let mut peaks = [0.0f32; IN_CHANNELS];
            block_peaks(s, n, IN_CHANNELS, &mut peaks);
            m.note(&peaks, n);
        }
        match input.mix.as_ref().map(|m| m.snapshot()) {
            Some(snap) => {
                let mut check = crate::mix::Check::default();
                input.feed((0..n).map(|k| {
                    let row = &s[k * IN_CHANNELS..(k + 1) * IN_CHANNELS];
                    snap.frame(IN_CHANNELS, |c| row[c], [l, r], &mut check)
                }));
                if let Some(m) = &input.mix {
                    m.note_check(&check);
                }
            }
            None => input.feed((0..n).map(|k| [s[k * IN_CHANNELS + l], s[k * IN_CHANNELS + r]])),
        }
    }
}

impl AudioSource for UsbSource {
    fn describe(&self) -> String {
        "the DN2 over USB (direct, interfaces 1-2)".into()
    }

    fn probe(&mut self, _devs: &[DeviceInfo]) -> Result<Option<SourceInfo>, String> {
        if self.last_try.is_some_and(|t| t.elapsed() < USB_RETRY) {
            return Ok(None);
        }
        let opts = self.opts.checked()?;
        Ok(Some(SourceInfo {
            name: "Digitone II (USB direct)".into(),
            rate: SAMPLE_RATE,
            channels: IN_CHANNELS as u32,
            burst_frames: opts.frames_per_transfer() as u32,
            fixed_latency_frames: 0,
            jitter_frames: opts.jitter_frames(),
        }))
    }

    fn start(&mut self, input: InputState) -> Result<(), String> {
        self.last_try = Some(Instant::now());
        let mut log = Vec::new();
        let r = AudioPipe::start(self.opts, self.stats.clone(), usb_sink(input), &mut |l| log.push(l));
        for l in &log {
            println!("usb: {l}");
        }
        self.log.extend(log);
        let pipe = r.inspect_err(|e| self.log.push(format!("start failed: {e}")))?;
        self.pipe = Some(pipe);
        Ok(())
    }

    fn alive(&self, _devs: &[DeviceInfo]) -> bool {
        self.pipe.as_ref().is_some_and(AudioPipe::is_running)
    }

    fn stop(&mut self) {
        if let Some(mut p) = self.pipe.take() {
            p.stop();
            if let Some(f) = p.failure() {
                println!("usb: stopped after a failure: {f}");
                self.log.push(f);
            }
        }
    }

    fn status(&self) -> Option<String> {
        Some(self.stats.line())
    }
}

impl Drop for UsbSource {
    fn drop(&mut self) {
        self.stop();
    }
}
