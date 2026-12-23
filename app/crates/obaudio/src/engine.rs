// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The monitor engine: owns the input stream and the output stream, follows the
//! system default output, and reconnects when devices come and go.

pub use crate::hal::Event;
use crate::hal::{self, DeviceInfo, Error, Result, Scope};
use crate::resample::{FillController, Resampler, RESAMPLER_DELAY_FRAMES};
use crate::sizing::{ring_capacity, ring_target};
use crate::source::{AudioSource, SourceInfo};
use crate::stream::{InputState, OutputState, Stats};
use std::sync::mpsc::{channel, Receiver};
use std::sync::Arc;
use std::time::{Duration, Instant};

pub struct Config {
    /// Zero-based input channels for left and right.
    pub channels: [usize; 2],
    pub gain: f32,
    /// Level of a test tone replacing the input audio (linear), if any.
    pub tone: Option<f32>,
}

struct OutputStream {
    info: DeviceInfo,
    buf_frames: u32,
    /// The ring's fill target (input frames) its controller steers to.
    target: f64,
    play: hal::Output,
}

pub struct Engine {
    cfg: Config,
    pub stats: Arc<Stats>,
    /// Peaks of the 42 input channels (the app's meters read them).
    pub meters: Arc<crate::meters::Meters>,
    /// The app's mix (MUTE / SOLO / MASTER); all at unity by default, which plays `cfg.channels` unchanged.
    pub mix: Arc<crate::mix::MixGains>,
    source: Box<dyn AudioSource>,
    /// The running source's format (None while it is stopped).
    input: Option<SourceInfo>,
    /// Highest input peak since the start (for the end-of-run report).
    run_peak: f32,
    output: Option<OutputStream>,
    /// Output state while no output stream is running (so the ring survives).
    spare_out: Option<Box<OutputState>>,
    /// A name pinned by --simulate-switch: the output stays there, ignoring the system default.
    pub pinned_output: Option<String>,
    /// The output buffer this engine asks the device for (frames); `None` = the device's own size.
    out_buffer: Option<u32>,
    /// Each device's own buffer size before this engine first changed it (put back on `None`).
    orig_buffer: Vec<(hal::DevId, u32)>,
    started: Instant,
    last_in_frames: u64,
    last_out_frames: u64,
    stalled_in: u32,
    stalled_out: u32,
    /// Tells of device changes; `None` only while the engine is dropped.
    watch: Option<hal::Watch>,
    /// Print the per-second status lines (off for the soak, which prints its own).
    verbose: bool,
}

impl Engine {
    pub fn new(cfg: Config, source: Box<dyn AudioSource>) -> Result<(Engine, Receiver<(Event, Instant)>)> {
        let (tx, rx) = channel();
        let watch = Some(hal::Watch::start(tx)?);
        let e = Engine {
            cfg,
            stats: Arc::new(Stats::default()),
            meters: Arc::new(crate::meters::Meters::default()),
            mix: Arc::new(crate::mix::MixGains::default()),
            source,
            input: None,
            run_peak: 0.0,
            output: None,
            spare_out: None,
            pinned_output: None,
            out_buffer: None,
            orig_buffer: Vec::new(),
            started: Instant::now(),
            last_in_frames: 0,
            last_out_frames: 0,
            stalled_in: 0,
            stalled_out: 0,
            watch,
            verbose: true,
        };
        Ok((e, rx))
    }

    fn stamp(&self) -> String {
        format!("[{:7.3}s]", self.started.elapsed().as_secs_f64())
    }

    /// Reconcile everything with the current device list. Safe to call at any time.
    pub fn reconcile(&mut self) {
        let devs = match hal::list_devices() {
            Ok(d) => d,
            Err(e) => {
                eprintln!("{} cannot list devices: {e}", self.stamp());
                return;
            }
        };
        // drop streams whose device is gone (or whose id was reused for another device)
        if let Some(i) = &self.input {
            if !self.source.alive(&devs) {
                println!("{} input \"{}\" disappeared", self.stamp(), i.name);
                self.drop_input();
            }
        }
        if let Some(o) = &self.output {
            if !devs.iter().any(|d| d.id == o.info.id && d.name == o.info.name) {
                println!("{} output device \"{}\" disappeared", self.stamp(), o.info.name);
                self.drop_output();
            }
        }
        // the Overbridge device can come back under a new id
        if self.input.is_none() {
            self.try_start_input(&devs);
        }
        self.follow_output(&devs);
    }

    fn drop_input(&mut self) {
        self.source.stop();
        self.input = None;
        // the ring is tied to the input stream: the output restarts with a fresh one
        self.drop_output();
        self.spare_out = None;
    }

    fn drop_output(&mut self) {
        if let Some(o) = self.output.take() {
            self.spare_out = o.play.stop();
        }
    }

    fn try_start_input(&mut self, devs: &[DeviceInfo]) {
        let info = match self.source.probe(devs) {
            Ok(Some(i)) => i,
            Ok(None) => return,
            Err(e) => {
                eprintln!("{} {e}", self.stamp());
                return;
            }
        };
        let max_ch = self.cfg.channels[0].max(self.cfg.channels[1]) as u32 + 1;
        if info.channels < max_ch {
            eprintln!("{} \"{}\" has only {} input channels, need {}", self.stamp(), info.name, info.channels, max_ch);
            return;
        }
        let (producer, consumer) = rtrb::RingBuffer::new(ring_capacity(info.burst_frames, info.jitter_frames));
        let tone = self.cfg.tone.map(|a| (a, 0.0f32, std::f32::consts::TAU * 440.0 / info.rate as f32));
        let state = InputState { producer, channels: self.cfg.channels, stats: self.stats.clone(), tone, meters: Some(self.meters.clone()), mix: Some(self.mix.clone()) };
        match self.source.start(state) {
            Ok(()) => {
                // a fresh output state around the new ring; the controller is set on start
                self.spare_out = Some(Box::new(OutputState {
                    consumer,
                    resampler: Resampler::new(),
                    controller: FillController::new(info.rate, info.rate, 1024.0),
                    primed: false,
                    gain: self.cfg.gain,
                    stats: self.stats.clone(),
                }));
                self.last_in_frames = 0;
                self.stalled_in = 0;
                println!("{} input: \"{}\" ({} ch, using {} and {}) {} Hz, burst {} frames", self.stamp(), info.name, info.channels, self.cfg.channels[0] + 1, self.cfg.channels[1] + 1, info.rate, info.burst_frames);
                self.input = Some(info);
            }
            Err(e) => {
                eprintln!("{} cannot start input \"{}\": {e}", self.stamp(), info.name);
            }
        }
    }

    fn wanted_output(&self, devs: &[DeviceInfo]) -> Option<DeviceInfo> {
        if let Some(name) = &self.pinned_output {
            return hal::find_by_name(devs, name).cloned();
        }
        let id = hal::default_output().ok()?;
        devs.iter().find(|d| d.id == id).cloned()
    }

    fn follow_output(&mut self, devs: &[DeviceInfo]) {
        let Some(want) = self.wanted_output(devs) else { return };
        if self.input.is_none() {
            return;
        }
        if let Some(o) = &self.output {
            if o.info.id == want.id && o.info.name == want.name {
                return;
            }
        }
        self.drop_output();
        self.start_output(&want);
    }

    fn start_output(&mut self, dev: &DeviceInfo) {
        let Some(input) = &self.input else { return };
        let Some(mut state) = self.spare_out.take() else { return };
        if dev.out_channels == 0 || !hal::streams_are_float32(dev.id, Scope::Output) {
            eprintln!("{} output \"{}\" unsupported ({} out channels, float32 {})", self.stamp(), dev.name, dev.out_channels, hal::streams_are_float32(dev.id, Scope::Output));
            self.spare_out = Some(state);
            return;
        }
        let in_rate = input.rate;
        let out_rate = dev.rate;
        let orig = self.orig_buffer.iter().find(|(d, _)| *d == dev.id).map(|x| x.1);
        if self.out_buffer.is_some() && orig.is_none() {
            self.orig_buffer.push((dev.id, hal::buffer_frames(dev.id)));
        }
        let mut out_buf = hal::buffer_frames(dev.id);
        if let Some(f) = self.out_buffer.or(orig) {
            match hal::set_buffer_frames(dev.id, f) {
                Ok(n) => out_buf = n,
                Err(e) => eprintln!("{} output \"{}\": buffer {f} frames refused: {e}", self.stamp(), dev.name),
            }
        }
        // ring target: one input burst + one output block's worth of input + the source's jitter + margin
        let target = ring_target(input.burst_frames, out_buf, in_rate, out_rate, input.jitter_frames);
        state.controller = FillController::new(in_rate, out_rate, target);
        state.resampler.reset();
        state.primed = false;
        match hal::Output::start(dev, out_buf, state) {
            Ok(play) => {
                self.output = Some(OutputStream { info: dev.clone(), buf_frames: out_buf, target, play });
                self.stats.overruns.store(0, std::sync::atomic::Ordering::Relaxed);
                self.stats.underruns.store(0, std::sync::atomic::Ordering::Relaxed);
                self.last_out_frames = 0;
                self.stalled_out = 0;
                println!(
                    "{} output: \"{}\" ({} ch) {} Hz, buffer {} frames; ring target {:.0} frames ({:.1} ms, of which jitter allowance {:.1} ms)",
                    self.stamp(),
                    dev.name,
                    dev.out_channels,
                    out_rate,
                    out_buf,
                    target,
                    target / in_rate * 1000.0,
                    input.jitter_frames as f64 / in_rate * 1000.0
                );
                self.print_status();
            }
            Err((e, state)) => {
                self.spare_out = Some(state);
                eprintln!("{} cannot start output \"{}\": {e}", self.stamp(), dev.name);
            }
        }
    }

    /// Estimated end-to-end latency in milliseconds, with its parts.
    pub fn latency_estimate(&self) -> Option<(f64, f64, f64, f64)> {
        let i = self.input.as_ref()?;
        let o = self.output.as_ref()?;
        let in_rate = i.rate;
        let out_rate = o.info.rate;
        let in_ms = (i.fixed_latency_frames + i.burst_frames) as f64 / in_rate * 1000.0;
        let ring_ms = (self.stats.fill_frames.load(std::sync::atomic::Ordering::Relaxed) as f64 + RESAMPLER_DELAY_FRAMES) / in_rate * 1000.0;
        let out_ms = (hal::fixed_latency_frames(o.info.id, Scope::Output) + o.buf_frames) as f64 / out_rate * 1000.0;
        Some((in_ms + ring_ms + out_ms, in_ms, ring_ms, out_ms))
    }

    fn nominal_ratio(&self) -> f64 {
        match (&self.input, &self.output) {
            (Some(i), Some(o)) => i.rate / o.info.rate,
            _ => 0.0,
        }
    }

    /// One status line describing the current routing.
    pub fn print_status(&self) {
        let (Some(i), Some(o)) = (&self.input, &self.output) else {
            println!("{} status: input {} / output {}", self.stamp(), self.input.as_ref().map_or("none", |_| "ok"), self.output.as_ref().map_or("none", |_| "ok"));
            return;
        };
        let lat = self.latency_estimate().map(|l| format!("{:.1} ms (in {:.1} + ring {:.1} + out {:.1})", l.0, l.1, l.2, l.3)).unwrap_or_default();
        println!(
            "{} status: in \"{}\" {} Hz buf {} -> out \"{}\" {} Hz buf {} | nominal ratio {:.5} | est. latency {}",
            self.stamp(), i.name, i.rate, i.burst_frames, o.info.name, o.info.rate, o.buf_frames, self.nominal_ratio(), lat
        );
    }

    /// Called once per second: levels line, stall watchdog, retry of a missing input.
    pub fn tick(&mut self) {
        use std::sync::atomic::Ordering::Relaxed;
        let in_f = self.stats.in_frames.load(Relaxed);
        let out_f = self.stats.out_frames.load(Relaxed);
        let in_peak = self.stats.take_in_peak();
        self.run_peak = self.run_peak.max(in_peak);
        if self.verbose {
            if let Some(s) = self.source.status() {
                println!("{} {s}", self.stamp());
            }
            self.print_levels(in_peak, in_f, out_f);
        }
        self.watchdog(in_f, out_f);
    }

    /// Per-second status lines on (default) or off.
    pub fn set_verbose(&mut self, on: bool) {
        self.verbose = on;
    }

    /// The ring's fill target of the running output, in input frames.
    pub fn ring_target(&self) -> Option<f64> {
        self.output.as_ref().map(|o| o.target)
    }

    fn print_levels(&self, in_peak: f32, in_f: u64, out_f: u64) {
        use std::sync::atomic::Ordering::Relaxed;
        println!(
            "{} levels: in peak {:.4} ({:.1} dBFS) | out peak {:.4} | ring fill {} fr | ratio {:.5} | underruns {} overruns {} | in {} fr out {} fr",
            self.stamp(),
            in_peak,
            20.0 * in_peak.max(1e-9).log10(),
            self.stats.take_out_peak(),
            self.stats.fill_frames.load(Relaxed),
            self.stats.ratio(),
            self.stats.underruns.load(Relaxed),
            self.stats.overruns.load(Relaxed),
            in_f,
            out_f
        );
    }

    fn watchdog(&mut self, in_f: u64, out_f: u64) {
        // watchdog: a stream whose callback stopped (device alive in the list, but dead)
        if self.input.is_some() {
            self.stalled_in = if in_f == self.last_in_frames { self.stalled_in + 1 } else { 0 };
            if self.stalled_in >= 3 {
                println!("{} input stalled; restarting", self.stamp());
                self.drop_input();
            }
        }
        if self.output.is_some() {
            self.stalled_out = if out_f == self.last_out_frames { self.stalled_out + 1 } else { 0 };
            if self.stalled_out >= 3 {
                println!("{} output stalled; restarting", self.stamp());
                self.drop_output();
            }
        }
        self.last_in_frames = in_f;
        self.last_out_frames = out_f;
        if self.input.is_none() || self.output.is_none() {
            self.reconcile();
        }
    }

    /// Handle a notification; returns the time from the notification to a running new output.
    pub fn handle_event(&mut self, ev: Event, at: Instant) -> Option<Duration> {
        let before = self.output.as_ref().map(|o| (o.info.id, o.info.name.clone()));
        match ev {
            Event::DefaultOutputChanged => {
                if self.pinned_output.is_some() {
                    return None;
                }
                println!("{} system default output changed", self.stamp());
            }
            Event::DevicesChanged => {}
        }
        self.reconcile();
        let after = self.output.as_ref().map(|o| (o.info.id, o.info.name.clone()));
        if before != after && after.is_some() {
            let d = at.elapsed();
            println!("{} output moved in {:.1} ms from the notification", self.stamp(), d.as_secs_f64() * 1000.0);
            return Some(d);
        }
        None
    }

    /// Ask for an output buffer of `frames` (`None`: the device's own size). Restarts the output stream only: the
    /// input (the USB claim, the ring) keeps running.
    pub fn set_output_buffer(&mut self, frames: Option<u32>) {
        if self.out_buffer == frames {
            return;
        }
        self.out_buffer = frames;
        if self.output.is_some() {
            self.drop_output();
            self.reconcile();
        }
    }

    /// The running output: device name and buffer size in frames.
    pub fn output_info(&self) -> Option<(String, u32)> {
        self.output.as_ref().map(|o| (o.info.name.clone(), o.buf_frames))
    }

    pub fn set_pinned_output(&mut self, name: Option<String>) -> Option<Duration> {
        let t = Instant::now();
        self.pinned_output = name;
        let before = self.output.as_ref().map(|o| (o.info.id, o.info.name.clone()));
        self.reconcile();
        let after = self.output.as_ref().map(|o| (o.info.id, o.info.name.clone()));
        if before != after && after.is_some() {
            let d = t.elapsed();
            println!("{} output moved in {:.1} ms", self.stamp(), d.as_secs_f64() * 1000.0);
            return Some(d);
        }
        None
    }

    /// Highest input peak (linear) seen in the per-second level lines so far.
    pub fn run_peak(&self) -> f32 {
        self.run_peak
    }

    /// The source's own status line (USB counters), if it has one.
    pub fn source_status(&self) -> Option<String> {
        self.source.status()
    }

    pub fn input_missing(&self) -> Result<()> {
        if self.input.is_none() {
            Err(Error(format!("input {} not available", self.source.describe())))
        } else {
            Ok(())
        }
    }
}

impl Drop for Engine {
    fn drop(&mut self) {
        self.watch = None;
        self.output = None;
        self.source.stop();
        self.input = None;
    }
}
