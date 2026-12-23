// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! "Monitor DN2 main out": obaudio's monitor on its own thread (it follows the system output, or the device the
//! Settings pin). The Settings window changes its output buffer and device through a command channel (only the
//! output stream restarts) and reads its latency and underruns from a shared status.

use crate::settings::{Latency, Settings};
use obaudio::engine::{Config, Engine};
use obaudio::mix::MixGains;
use obaudio::source::{AudioSource, UsbSource};
use obaudio::source_dn2d::Dn2dSource;
use obusb::AudioOptions;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::mpsc::{channel, Receiver, RecvTimeoutError, Sender};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

/// A change the Settings window asks for while the monitor runs.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum MonCmd {
    /// Output buffer in frames (`None`: the device's own size). Restarts the output stream only.
    Buffer(Option<u32>),
    /// Output device by name (`None`: follow the system output).
    Output(Option<String>),
}

/// What the Settings window shows about the running monitor.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct MonStatus {
    pub latency: Option<Latency>,
    /// Underruns since the monitor started (the engine's counter restarts with each output stream; summed here).
    pub underruns: u64,
    /// The running output: device name and buffer in frames.
    pub output: Option<(String, u32)>,
    /// "USB (B)" or "Overbridge device (A)".
    pub source: String,
}

pub struct Monitor {
    stop: Arc<AtomicBool>,
    thread: Option<JoinHandle<()>>,
    tx: Sender<MonCmd>,
    pub status: Arc<Mutex<MonStatus>>,
    /// Peaks of the DN2's 42 channels, written by the audio callbacks (the strips' meters).
    pub meters: Arc<obaudio::meters::Meters>,
    /// The jitter allowance it was started with (a change needs a restart of the input).
    pub jitter_ms: u32,
}

impl Monitor {
    pub fn start(s: &Settings, mix: Arc<MixGains>) -> Monitor {
        let stop = Arc::new(AtomicBool::new(false));
        let status = Arc::new(Mutex::new(MonStatus::default()));
        let (tx, rx) = channel();
        let meters = Arc::new(obaudio::meters::Meters::default());
        let (flag, st, set, mt) = (stop.clone(), status.clone(), s.clone(), (meters.clone(), mix));
        let thread = std::thread::spawn(move || run(flag, rx, st, set, mt));
        Monitor { stop, thread: Some(thread), tx, status, meters, jitter_ms: s.jitter_ms }
    }

    pub fn send(&self, c: MonCmd) {
        // the thread ends only when the monitor is dropped: a failed send means it already stopped (it said why)
        if self.tx.send(c).is_err() {
            eprintln!("monitor: not running, setting not applied");
        }
    }

    pub fn status(&self) -> MonStatus {
        self.status.lock().map(|s| s.clone()).unwrap_or_default()
    }
}

impl Drop for Monitor {
    fn drop(&mut self) {
        self.stop.store(true, Ordering::Relaxed);
        if let Some(t) = self.thread.take() {
            let _ = t.join();
        }
    }
}

/// Underruns summed across output restarts: the engine's counter goes back to 0 with each new output stream.
#[derive(Debug, Default, Clone, Copy)]
pub struct UnderrunSum {
    base: u64,
    last: u64,
}

impl UnderrunSum {
    pub fn update(&mut self, now: u64) -> u64 {
        if now < self.last {
            self.base += self.last;
        }
        self.last = now;
        self.base + now
    }
}

/// The once-a-second line of the mix check: does the stem sum (16 tracks + 3 returns, unity) equal the DN2's Main?
/// Nothing while Main is silent (below -80 dBFS).
pub fn check_line((main, resid): (f32, f32)) -> Option<String> {
    if main < 1e-4 {
        return None;
    }
    let db = |x: f32| 20.0 * x.max(1e-9).log10();
    Some(format!("mix check: Main peak {:.1} dBFS, Main - (tracks + returns) peak {:.1} dBFS ({:.1} dB under Main)", db(main), db(resid), db(main) - db(resid)))
}

fn apply(engine: &mut Engine, c: MonCmd) {
    match c {
        MonCmd::Buffer(f) => engine.set_output_buffer(f),
        MonCmd::Output(name) => {
            engine.set_pinned_output(name);
        }
    }
}

fn publish(engine: &Engine, sum: &mut UnderrunSum, status: &Mutex<MonStatus>) {
    let lat = engine.latency_estimate().map(|(_, i, r, o)| Latency { input_ms: i, ring_ms: r, output_ms: o });
    let under = sum.update(engine.stats.underruns.load(Ordering::Relaxed) as u64);
    if let Ok(mut s) = status.lock() {
        s.latency = lat;
        s.underruns = under;
        s.output = engine.output_info();
    }
}

/// The same loop as `dn2-monitor`, created inside the thread (the engine holds raw pointers). The source follows the
/// link the app picked: the DN2's USB blocks when Elektron's driver is off (B: from dn2d's shared ring, or in this
/// process with --no-dn2d), the Engine's shared block through dn2d otherwise (A; with --no-dn2d the Mac's CoreAudio device).
fn run(stop: Arc<AtomicBool>, rx_cmd: Receiver<MonCmd>, status: Arc<Mutex<MonStatus>>, s: Settings, (meters, mix): (Arc<obaudio::meters::Meters>, Arc<MixGains>)) {
    let cfg = Config { channels: [0, 1], gain: 1.0, tone: None };
    let (source, what): (Box<dyn AudioSource>, &str) = match obusb::choose_link() {
        obusb::LinkChoice::Usb if crate::link::use_dn2d() => {
            println!("monitor: the DN2's audio over USB through dn2d (B), jitter allowance {} ms", s.jitter_ms);
            (Box::new(Dn2dSource::new(crate::link::dn2d_options("dn2app monitor"), s.jitter_ms as f64)), "USB via dn2d (B)")
        }
        obusb::LinkChoice::Usb => {
            println!("monitor: the DN2's audio straight over USB (B), jitter allowance {} ms", s.jitter_ms);
            (Box::new(UsbSource::new(AudioOptions { jitter_ms: s.jitter_ms as f64, ..AudioOptions::default() })), "USB (B)")
        }
        // Elektron's driver on: dn2d reads the Engine's shared block for the app and the plugins (dn2d::engine_audio)
        obusb::LinkChoice::Engine(why) if crate::link::use_dn2d() => {
            println!("monitor: the DN2's audio through the Overbridge Engine via dn2d (A: {why})");
            (Box::new(Dn2dSource::new(crate::link::dn2d_options("dn2app monitor"), s.jitter_ms as f64)), "Overbridge Engine via dn2d (A)")
        }
        #[cfg(target_os = "macos")]
        obusb::LinkChoice::Engine(why) => {
            println!("monitor: the Overbridge CoreAudio device (A: {why})");
            (Box::new(obaudio::source_coreaudio::CoreAudioSource::new(None)), "Overbridge device (A)")
        }
        // dn2d keeps looking for the DN2
        #[cfg(not(target_os = "macos"))]
        obusb::LinkChoice::Engine(why) => {
            println!("monitor: waiting for the DN2 ({why})");
            (Box::new(Dn2dSource::new(crate::link::dn2d_options("dn2app monitor"), s.jitter_ms as f64)), "USB via dn2d (B)")
        }
    };
    if let Ok(mut st) = status.lock() {
        st.source = what.to_string();
    }
    let Ok((mut engine, rx)) = Engine::new(cfg, source) else {
        eprintln!("monitor: cannot start");
        return;
    };
    engine.meters = meters;
    engine.mix = mix.clone();
    engine.set_output_buffer(s.buffer_frames);
    engine.pinned_output = s.output.clone();
    engine.reconcile();
    let mut sum = UnderrunSum::default();
    let mut next_tick = Instant::now() + Duration::from_secs(1);
    while !stop.load(Ordering::Relaxed) {
        while let Ok(c) = rx_cmd.try_recv() {
            apply(&mut engine, c);
            publish(&engine, &mut sum, &status);
        }
        match rx.recv_timeout(Duration::from_millis(50)) {
            Ok((ev, at)) => {
                engine.handle_event(ev, at);
            }
            Err(RecvTimeoutError::Timeout) => {}
            Err(RecvTimeoutError::Disconnected) => break,
        }
        if Instant::now() >= next_tick {
            next_tick += Duration::from_secs(1);
            engine.tick();
            if let Some(line) = check_line(mix.take_check()) {
                println!("{line}");
            }
            publish(&engine, &mut sum, &status);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn underruns_sum_across_output_restarts() {
        let mut s = UnderrunSum::default();
        assert_eq!(s.update(0), 0);
        assert_eq!(s.update(3), 3);
        assert_eq!(s.update(5), 5);
        assert_eq!(s.update(0), 5, "a new output stream starts its counter at 0");
        assert_eq!(s.update(2), 7);
    }

    #[test]
    fn the_check_line_says_how_far_under_main_the_difference_is() {
        assert_eq!(check_line((0.0, 0.0)), None);
        let l = check_line((1.0, 0.001)).unwrap();
        assert!(l.contains("Main peak 0.0 dBFS") && l.contains("(60.0 dB under Main)"), "{l}");
    }
}
