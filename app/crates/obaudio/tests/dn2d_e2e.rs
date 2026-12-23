// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! End to end, offline: dn2d with a fake DN2 (42 channels, 24-block transfers at 48 kHz) -> shared memory ->
//! the monitor's `Dn2dSource` -> the rtrb ring its output side reads, and the meters. No USB, no CoreAudio.

use dn2d::daemon;
use dn2d::fake::{fake_sample, FakeBackend, FakeControl};
use dn2d::{ClientOptions, Config};
use obaudio::meters::Meters;
use obaudio::resample::Frame;
use obaudio::source::AudioSource;
use obaudio::source_dn2d::Dn2dSource;
use obaudio::stream::{InputState, Stats};
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering::Relaxed};
use std::sync::Arc;
use std::time::{Duration, Instant};

struct Dn2d {
    dir: PathBuf,
    stop: Arc<AtomicBool>,
    thread: Option<std::thread::JoinHandle<Result<(), daemon::DaemonError>>>,
    fake: FakeControl,
}

impl Dn2d {
    fn start(dir: &PathBuf) -> Dn2d {
        let mut cfg = Config::in_dir(dir.clone());
        cfg.idle_exit = None;
        cfg.retry = Duration::from_millis(100);
        let (backend, fake) = FakeBackend::new();
        let stop = Arc::new(AtomicBool::new(false));
        let s2 = stop.clone();
        let sock = cfg.socket();
        let thread = std::thread::spawn(move || daemon::run(cfg, Box::new(backend), s2));
        let end = Instant::now() + Duration::from_secs(3);
        while !sock.exists() && Instant::now() < end {
            std::thread::sleep(Duration::from_millis(10));
        }
        Dn2d { dir: dir.clone(), stop, thread: Some(thread), fake }
    }

    fn stop(&mut self) {
        self.stop.store(true, Relaxed);
        if let Some(t) = self.thread.take() {
            t.join().unwrap().unwrap();
        }
    }
}

impl Drop for Dn2d {
    fn drop(&mut self) {
        self.stop();
        let _ = std::fs::remove_dir_all(&self.dir);
    }
}

fn dir(tag: &str) -> PathBuf {
    let d = std::env::temp_dir().join(format!("dn2d-e2e-{tag}-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&d);
    std::fs::create_dir_all(&d).unwrap();
    d
}

fn opts(dir: &PathBuf) -> ClientOptions {
    ClientOptions { dir: dir.clone(), name: "monitor (test)".into(), spawn: None, connect_timeout: Duration::from_secs(3), reconnect: true }
}

fn input(meters: Arc<Meters>) -> (InputState, rtrb::Consumer<Frame>, Arc<Stats>) {
    let (producer, consumer) = rtrb::RingBuffer::new(48_000);
    let stats = Arc::new(Stats::default());
    (InputState { producer, channels: [0, 1], stats: stats.clone(), tone: None, meters: Some(meters), mix: None }, consumer, stats)
}

/// Pop `n` frames (waiting at most 3 s) and check they are consecutive frames of the fake's main L/R.
fn expect_consecutive(c: &mut rtrb::Consumer<Frame>, n: usize) {
    let end = Instant::now() + Duration::from_secs(3);
    let mut prev: Option<u64> = None;
    let mut got = 0;
    while got < n {
        let Ok(f) = c.pop() else {
            assert!(Instant::now() < end, "only {got} of {n} frames arrived");
            std::thread::sleep(Duration::from_millis(1));
            continue;
        };
        // channel 0 is a ramp over 4096 frames: recover the frame number from it
        let k = ((f[0] + 0.5) * 4096.0).round() as u64 % 4096;
        assert_eq!(f, [fake_sample(0, k), fake_sample(1, k)], "frame {got}");
        if let Some(p) = prev {
            assert_eq!(k, (p + 1) % 4096, "a gap after frame {got}");
        }
        prev = Some(k);
        got += 1;
    }
}

#[test]
fn the_monitor_source_plays_what_the_fake_dn2_sends() {
    let d = dir("play");
    let dn2d = Dn2d::start(&d);
    let meters = Arc::new(Meters::default());
    let mut src = Dn2dSource::new(opts(&d), 10.0);
    let info = src.probe(&[]).unwrap().expect("dn2d has the fake DN2");
    assert_eq!((info.channels, info.rate, info.burst_frames), (42, 48_000.0, 168));
    assert_eq!(info.jitter_frames, 480 + 48, "the jitter allowance plus the 1 ms poll");
    let (state, mut ring, stats) = input(meters.clone());
    src.start(state).unwrap();
    assert!(src.alive(&[]));
    // half a second of audio, every frame in order
    expect_consecutive(&mut ring, 24_000);
    assert_eq!(stats.overruns.load(Relaxed), 0);
    assert!(meters.take(0) > 0.4 && meters.take(41) > 0.1, "the strips' meters are fed");
    assert!(src.status().unwrap().starts_with("dn2d: streaming"), "{:?}", src.status());
    assert_eq!(dn2d.fake.audio_starts(), 1);
    // stop: dn2d stops streaming after its linger
    src.stop();
    let end = Instant::now() + Duration::from_secs(4);
    let mut streaming = true;
    while streaming && Instant::now() < end {
        std::thread::sleep(Duration::from_millis(50));
        let f = dn2d.fake.frames();
        std::thread::sleep(Duration::from_millis(50));
        streaming = dn2d.fake.frames() != f;
    }
    assert!(!streaming, "the stream stops when the monitor stops");
}

#[test]
fn the_monitor_source_follows_a_dn2d_restart() {
    let d = dir("restart");
    let mut first = Dn2d::start(&d);
    let mut src = Dn2dSource::new(opts(&d), 10.0);
    src.probe(&[]).unwrap().unwrap();
    let (state, mut ring, _) = input(Arc::new(Meters::default()));
    src.start(state).unwrap();
    expect_consecutive(&mut ring, 4800);
    first.stop();
    let second = Dn2d::start(&d);
    // the engine's reconcile: the source says it is not alive any more once the client is on the new dn2d
    let end = Instant::now() + Duration::from_secs(5);
    while src.alive(&[]) && Instant::now() < end {
        std::thread::sleep(Duration::from_millis(20));
    }
    assert!(!src.alive(&[]), "a new dn2d (new shared memory) ends the old reader");
    src.stop();
    // then the engine probes again (after the 2 s retry) and starts on the new region
    std::thread::sleep(Duration::from_millis(2100));
    src.probe(&[]).unwrap().expect("the new dn2d has the fake DN2");
    let (state, mut ring, _) = input(Arc::new(Meters::default()));
    src.start(state).unwrap();
    expect_consecutive(&mut ring, 4800);
    // 1 or 2: the reconnect itself re-asked for audio, then the restart of the source may outlast the linger
    assert!((1..=2).contains(&second.fake.audio_starts()));
}
