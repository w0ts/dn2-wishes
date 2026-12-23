// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Not macOS: the sound devices through `cpal` (Windows: WASAPI, shared mode). Windows decides the block size there
//! (its device period, usually 10 ms), so a buffer setting can only make it longer.

use super::{DevId, DeviceInfo, Error, Event, Result};
use crate::stream::OutputState;
use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::mpsc::Sender;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Scope {
    Input,
    Output,
}

/// How often the devices are looked at (cpal tells nothing by itself about devices we do not play on).
const LOOK_EVERY: Duration = Duration::from_millis(500);
/// Windows' usual shared-mode period, when the device does not say.
const PERIOD_MS: u32 = 10;

fn err(what: &str, e: impl std::fmt::Display) -> Error {
    Error(format!("{what}: {e}"))
}

fn id_of(d: &cpal::Device) -> Option<DevId> {
    // FNV-1a over the system's own id text
    let text = d.id().ok()?.to_string();
    Some(text.bytes().fold(0x811c_9dc5u32, |h, b| (h ^ b as u32).wrapping_mul(0x0100_0193)))
}

fn device(id: DevId) -> Result<cpal::Device> {
    cpal::default_host().output_devices().map_err(|e| err("cannot list the sound outputs", e))?.find(|d| id_of(d) == Some(id)).ok_or_else(|| Error("the sound output is gone".into()))
}

fn info(d: &cpal::Device) -> Option<DeviceInfo> {
    let c = d.default_output_config().ok()?;
    let rate = c.sample_rate() as f64;
    Some(DeviceInfo { id: id_of(d)?, name: d.description().ok()?.name().to_string(), in_channels: 0, out_channels: c.channels() as u32, rate, rates: vec![(rate, rate)] })
}

/// The outputs (this program never records).
pub fn list_devices() -> Result<Vec<DeviceInfo>> {
    Ok(cpal::default_host().output_devices().map_err(|e| err("cannot list the sound outputs", e))?.filter_map(|d| info(&d)).collect())
}

pub fn default_output() -> Result<DevId> {
    cpal::default_host().default_output_device().and_then(|d| id_of(&d)).ok_or_else(|| Error("no default output device".into()))
}

/// The smallest block the device plays in shared mode.
pub fn buffer_frames(id: DevId) -> u32 {
    let Ok(c) = device(id).and_then(|d| d.default_output_config().map_err(|e| err("output format", e))) else { return 0 };
    match c.buffer_size() {
        cpal::SupportedBufferSize::Range { min, .. } if *min > 0 => *min,
        _ => c.sample_rate() * PERIOD_MS / 1000,
    }
}

/// The buffer the stream will have if `frames` are asked for; `Output::start` asks for it.
pub fn set_buffer_frames(id: DevId, frames: u32) -> Result<u32> {
    Ok(frames.max(buffer_frames(id)))
}

/// cpal does not tell the device's own latency.
pub fn fixed_latency_frames(_id: DevId, _scope: Scope) -> u32 {
    0
}

/// Shared mode converts from 32-bit float on every device.
pub fn streams_are_float32(_id: DevId, _scope: Scope) -> bool {
    true
}

/// The sound output of one device, playing an `OutputState`.
pub struct Output {
    stream: Option<cpal::Stream>,
    /// Taken by the callback for each block; nobody else wants it while the stream runs.
    state: Arc<Mutex<Option<Box<OutputState>>>>,
}

impl Output {
    pub fn start(dev: &DeviceInfo, frames: u32, state: Box<OutputState>) -> std::result::Result<Output, (Error, Box<OutputState>)> {
        let shared = Arc::new(Mutex::new(Some(state)));
        let back = |e: Error| {
            let s = shared.lock().unwrap_or_else(|p| p.into_inner()).take();
            (e, s.expect("the state put there above"))
        };
        match open(dev, frames, shared.clone()) {
            Ok(stream) => Ok(Output { stream: Some(stream), state: shared }),
            Err(e) => Err(back(e)),
        }
    }

    /// Stop the callback and take the state back (keeps the ring's consumer alive).
    pub fn stop(mut self) -> Option<Box<OutputState>> {
        // the stream's drop ends its thread
        self.stream.take();
        self.state.lock().unwrap_or_else(|p| p.into_inner()).take()
    }
}

fn open(dev: &DeviceInfo, frames: u32, state: Arc<Mutex<Option<Box<OutputState>>>>) -> Result<cpal::Stream> {
    let d = device(dev.id)?;
    let nc = dev.out_channels.max(1) as usize;
    let config = cpal::StreamConfig { channels: nc as cpal::ChannelCount, sample_rate: dev.rate as cpal::SampleRate, buffer_size: cpal::BufferSize::Fixed(frames) };
    let play = move |out: &mut [f32], _: &cpal::OutputCallbackInfo| {
        out.fill(0.0);
        let Ok(mut held) = state.try_lock() else { return };
        let Some(st) = held.as_mut() else { return };
        st.render(out.len() / nc, |k, [l, r]| {
            if nc == 1 {
                out[k] = 0.5 * (l + r);
            } else {
                out[k * nc] = l;
                out[k * nc + 1] = r;
            }
        });
    };
    // a device that goes: its callback stops, the engine's watchdog and `Watch` see it
    let told = |e: cpal::Error| eprintln!("sound output: {e}");
    let s = d.build_output_stream(config, play, told, None).map_err(|e| err("cannot open the sound output", e))?;
    s.play().map_err(|e| err("cannot start the sound output", e))?;
    Ok(s)
}

/// Tells about changes of the devices and of the default output for as long as it lives.
pub struct Watch {
    stop: Arc<AtomicBool>,
}

impl Watch {
    pub fn start(tx: Sender<(Event, Instant)>) -> Result<Watch> {
        let stop = Arc::new(AtomicBool::new(false));
        let flag = stop.clone();
        let look = || {
            let mut ids: Vec<DevId> = list_devices().map(|d| d.iter().map(|d| d.id).collect()).unwrap_or_default();
            ids.sort_unstable();
            (default_output().ok(), ids)
        };
        std::thread::Builder::new()
            .name("sound devices".into())
            .spawn(move || {
                let mut last = look();
                while !flag.load(Relaxed) {
                    std::thread::sleep(LOOK_EVERY);
                    let now = look();
                    let ev = if now.0 != last.0 { Some(Event::DefaultOutputChanged) } else { (now.1 != last.1).then_some(Event::DevicesChanged) };
                    last = now;
                    if ev.is_some_and(|e| tx.send((e, Instant::now())).is_err()) {
                        return;
                    }
                }
            })
            .map_err(|e| err("cannot watch the sound devices", e))?;
        Ok(Watch { stop })
    }
}

impl Drop for Watch {
    fn drop(&mut self) {
        self.stop.store(true, Relaxed);
    }
}
