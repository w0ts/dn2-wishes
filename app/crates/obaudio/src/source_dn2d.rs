// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! `Dn2dSource`: the DN2's audio from dn2d's shared ring (option B with dn2d owning the USB, design/dn2d.md).
//!
//! A reader thread (time-constraint policy, 1 ms period) polls the ring and feeds the same sink the in-process USB
//! pipe fed (`usb_sink`: meters, the app's mix, the rtrb ring). The poll adds 0-1 ms; the ring's fill target gets
//! that 1 ms on top of the jitter allowance. dn2d streams while this source runs (AUDIO on) and stops 2 s after.

use crate::hal::DeviceInfo;
use crate::source::{usb_sink, AudioSource, SourceInfo};
use crate::stream::InputState;
use dn2d::shm::CHANNELS;
use dn2d::{Client, ClientOptions, RingReader, Shm};
use obusb::audio::SAMPLE_RATE;
use obusb::rt::{self, RtPolicy, RT_OK};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::sync::Arc;
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

/// The reader's poll period.
pub const POLL: Duration = Duration::from_millis(1);
/// One USB transfer (24 blocks of 7 frames): what arrives at once.
const BURST_FRAMES: u32 = 168;
/// Frames read per loop at most (4 transfers).
const CHUNK: usize = 4 * BURST_FRAMES as usize;
/// Minimum time between two attempts to reach dn2d.
const RETRY: Duration = Duration::from_secs(2);

/// The reader's counters.
#[derive(Debug, Default)]
pub struct ReaderStats {
    pub frames: AtomicU64,
    pub overruns: AtomicU64,
    pub lost_frames: AtomicU64,
}

struct Reader {
    stop: Arc<AtomicBool>,
    thread: JoinHandle<()>,
}

pub struct Dn2dSource {
    opts: ClientOptions,
    jitter_ms: f64,
    client: Option<Client>,
    generation: u64,
    reader: Option<Reader>,
    last_try: Option<Instant>,
    stats: Arc<ReaderStats>,
    /// Start steps and failures, for the report.
    pub log: Vec<String>,
}

impl Dn2dSource {
    pub fn new(opts: ClientOptions, jitter_ms: f64) -> Dn2dSource {
        Dn2dSource { opts, jitter_ms, client: None, generation: 0, reader: None, last_try: None, stats: Arc::new(ReaderStats::default()), log: Vec::new() }
    }

    pub fn stats(&self) -> Arc<ReaderStats> {
        self.stats.clone()
    }

    fn jitter_frames(&self) -> u32 {
        ((self.jitter_ms / 1000.0 + POLL.as_secs_f64()) * SAMPLE_RATE).round() as u32
    }
}

fn read_loop(mut r: RingReader, mut sink: impl FnMut(&[f32], usize), stop: Arc<AtomicBool>, stats: Arc<ReaderStats>) {
    if rt::set_current_thread(&RtPolicy::for_period(POLL)) != RT_OK {
        obusb::raise_thread_priority();
    }
    let mut buf = vec![0.0f32; CHUNK * CHANNELS];
    let (mut overruns, mut lost) = (0u64, 0u64);
    while !stop.load(Relaxed) {
        let n = r.read_all(&mut buf, CHUNK);
        if n > 0 {
            sink(&buf[..n * CHANNELS], n);
            stats.frames.fetch_add(n as u64, Relaxed);
            continue; // more may be waiting: read again before sleeping
        }
        if r.overruns != overruns {
            stats.overruns.fetch_add(r.overruns - overruns, Relaxed);
            stats.lost_frames.fetch_add(r.lost_frames - lost, Relaxed);
            (overruns, lost) = (r.overruns, r.lost_frames);
        }
        std::thread::sleep(POLL);
    }
}

impl AudioSource for Dn2dSource {
    fn describe(&self) -> String {
        "the DN2 over USB through dn2d".into()
    }

    fn probe(&mut self, _devs: &[DeviceInfo]) -> Result<Option<SourceInfo>, String> {
        if self.last_try.is_some_and(|t| t.elapsed() < RETRY) {
            return Ok(None);
        }
        self.last_try = Some(Instant::now());
        if self.client.is_none() {
            let c = Client::connect(self.opts.clone()).inspect_err(|e| self.log.push(format!("dn2d: {e}")))?;
            self.client = Some(c);
        }
        let Some(c) = self.client.as_ref() else { return Ok(None) };
        let Some(dev) = c.device() else { return Ok(None) };
        Ok(Some(SourceInfo {
            name: format!("{dev} (USB via dn2d)"),
            rate: SAMPLE_RATE,
            channels: CHANNELS as u32,
            burst_frames: BURST_FRAMES,
            fixed_latency_frames: 0,
            jitter_frames: self.jitter_frames(),
        }))
    }

    fn start(&mut self, input: InputState) -> Result<(), String> {
        let c = self.client.as_ref().ok_or("probe first")?;
        let shm = Shm::open(&c.shm_name())?;
        c.set_audio(true)?;
        self.generation = c.generation();
        let reader = RingReader::new(shm);
        let stop = Arc::new(AtomicBool::new(false));
        let (st, stats, sink) = (stop.clone(), self.stats.clone(), usb_sink(input));
        let thread = std::thread::Builder::new().name("dn2d-monitor-reader".into()).spawn(move || read_loop(reader, sink, st, stats)).map_err(|e| e.to_string())?;
        self.log.push(format!("reading dn2d's ring (pid {}), poll {} ms", c.daemon_pid(), POLL.as_millis()));
        self.reader = Some(Reader { stop, thread });
        Ok(())
    }

    /// Alive while the reader runs and dn2d is the one it mapped (a restarted dn2d has a new region).
    fn alive(&self, _devs: &[DeviceInfo]) -> bool {
        self.reader.as_ref().is_some_and(|r| !r.thread.is_finished()) && self.client.as_ref().is_some_and(|c| c.generation() == self.generation)
    }

    fn stop(&mut self) {
        if let Some(r) = self.reader.take() {
            r.stop.store(true, Relaxed);
            let _ = r.thread.join();
        }
        if let Some(c) = &self.client {
            let _ = c.set_audio(false);
        }
    }

    fn status(&self) -> Option<String> {
        let (on, err) = self.client.as_ref().map(Client::audio).unwrap_or((false, Some("no dn2d".into())));
        Some(format!(
            "dn2d: {}, read {} frames, overruns {} ({} frames lost)",
            match (on, err) {
                (true, _) => "streaming".to_string(),
                (false, Some(e)) => format!("off ({e})"),
                (false, None) => "off".to_string(),
            },
            self.stats.frames.load(Relaxed),
            self.stats.overruns.load(Relaxed),
            self.stats.lost_frames.load(Relaxed)
        ))
    }
}

impl Drop for Dn2dSource {
    fn drop(&mut self) {
        self.stop();
    }
}
