//! The audio path inside the host's callback: dn2d's 42-channel ring at 48 kHz -> 21 stereo buses resampled to the
//! host's rate -> the routing matrix -> 21 stereo outputs.
//!
//! Reuses the app monitor's pieces (crates/obaudio): `Resampler` (Catmull-Rom, 2 input frames of delay), one per
//! bus, all fed the same ratio so they stay in lockstep; `FillController`, which steers the ratio so the ring's fill
//! stays on its target (this absorbs the drift between the DN2's clock and the host's); `sizing::ring_target` for
//! that target. Nothing here allocates, locks or makes a syscall after `Engine::new`.

use crate::routing::{MAIN_SOURCE, OUTPUTS, SOURCES, SOURCE_LEFT};
use dn2d::shm::{CAPACITY, CHANNELS, MARGIN};
use obaudio::meters::{block_peaks, Meters};
use obaudio::mix::{Check, Snapshot, MAIN, TRACKS};
use obaudio::resample::{FillController, Resampler, RESAMPLER_DELAY_FRAMES};
use obaudio::sizing::{ring_target, BACKLOG_TARGETS};

/// The DN2's rate (dn2d's ring).
pub const IN_RATE: f64 = 48_000.0;
/// Frames per USB transfer: what lands in the ring at once.
pub const BURST_FRAMES: u32 = 168;

/// Where the engine reads the DN2's frames from: dn2d's `RingReader` (and a fake in the tests).
pub trait FrameSource {
    /// Frames ready to read.
    fn available(&self) -> u64;
    /// The index of the next frame to read.
    fn position(&self) -> u64;
    /// Up to `max` frames of all 42 channels, interleaved, into `out`; 0 when empty or after an overrun.
    fn read_all(&mut self, out: &mut [f32], max: usize) -> usize;
    /// Drop up to `frames` frames without reading them.
    fn skip(&mut self, frames: u64) -> u64;
}

impl FrameSource for dn2d::RingReader {
    fn available(&self) -> u64 {
        dn2d::RingReader::available(self)
    }
    fn position(&self) -> u64 {
        dn2d::RingReader::position(self)
    }
    fn read_all(&mut self, out: &mut [f32], max: usize) -> usize {
        dn2d::RingReader::read_all(self, out, max)
    }
    fn skip(&mut self, frames: u64) -> u64 {
        dn2d::RingReader::skip(self, frames)
    }
}

/// Counters for the editor.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq)]
pub struct EngineStats {
    /// The ring ran dry inside a block (the rest of the block is silent, then it primes again).
    pub underruns: u64,
    /// A backlog (the host stopped calling for a while) was dropped down to the target.
    pub backlogs: u64,
    /// Input frames consumed.
    pub frames_in: u64,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
enum Phase {
    /// Silent until the ring holds the target, then trimmed to it.
    Priming,
    Running,
}

pub struct Engine {
    host_rate: f64,
    max_block: usize,
    /// Fill target, input frames.
    target: f64,
    safety_ms: u32,
    ctl: FillController,
    rs: [Resampler; SOURCES],
    /// Input frames read from the ring but not consumed yet, 42 interleaved channels.
    staging: Vec<f32>,
    staged: usize,
    stage_cap: usize,
    /// Planar output scratch: OUTPUTS x 2 channels x max_block.
    out: Vec<f32>,
    phase: Phase,
    played: Option<f64>,
    pub stats: EngineStats,
}

/// The fill target (input frames) for a host block size, rate and safety allowance (ms).
pub fn target_frames(max_block: usize, host_rate: f64, safety_ms: u32) -> f64 {
    let jitter = (safety_ms as f64 / 1000.0 * IN_RATE).round() as u32;
    ring_target(BURST_FRAMES, max_block as u32, IN_RATE, host_rate, jitter)
}

/// The latency the plugin reports, in host samples: the fill target plus the resampler's look-ahead.
pub fn latency_samples(max_block: usize, host_rate: f64, safety_ms: u32) -> u32 {
    ((target_frames(max_block, host_rate, safety_ms) + RESAMPLER_DELAY_FRAMES) * host_rate / IN_RATE).round() as u32
}

/// Above this fill, the backlog is dropped. Never more than the ring can hold before the reader would be overrun.
fn backlog_limit(target: f64, max_block: usize) -> f64 {
    let ring_room = (CAPACITY as u64 - MARGIN) as f64 - max_block as f64 * 2.0;
    (target * BACKLOG_TARGETS).min(ring_room).max(target + 2.0 * BURST_FRAMES as f64)
}

impl Engine {
    /// Allocates: call off the audio thread (the plugin's `initialize`).
    pub fn new(host_rate: f64, max_block: usize, safety_ms: u32) -> Engine {
        let max_block = max_block.max(1);
        // the most input one block can need: the steered ratio is at most 0.5 % above nominal
        let stage_cap = (max_block as f64 * IN_RATE / host_rate * 1.01).ceil() as usize + 16;
        let target = target_frames(max_block, host_rate, safety_ms);
        Engine {
            host_rate,
            max_block,
            target,
            safety_ms,
            ctl: FillController::new(IN_RATE, host_rate, target),
            rs: std::array::from_fn(|_| Resampler::new()),
            staging: vec![0.0; stage_cap * CHANNELS],
            staged: 0,
            stage_cap,
            out: vec![0.0; OUTPUTS * 2 * max_block],
            phase: Phase::Priming,
            played: None,
            stats: EngineStats::default(),
        }
    }

    pub fn max_block(&self) -> usize {
        self.max_block
    }

    pub fn safety_ms(&self) -> u32 {
        self.safety_ms
    }

    pub fn host_rate(&self) -> f64 {
        self.host_rate
    }

    pub fn target(&self) -> f64 {
        self.target
    }

    pub fn latency_samples(&self) -> u32 {
        latency_samples(self.max_block, self.host_rate, self.safety_ms)
    }

    /// A new safety allowance: a new target, then prime again. Real-time safe.
    pub fn set_safety_ms(&mut self, ms: u32) {
        self.safety_ms = ms;
        self.target = target_frames(self.max_block, self.host_rate, ms);
        self.restart();
    }

    /// Forget the stream position (a new reader, a reset): prime again. Real-time safe.
    pub fn restart(&mut self) {
        self.phase = Phase::Priming;
        self.staged = 0;
        self.ctl = FillController::new(IN_RATE, self.host_rate, self.target);
        for r in &mut self.rs {
            r.reset();
        }
    }

    /// The ring frame (with its fraction) that the last block's first sample played; `None` = it was silent.
    pub fn played(&self) -> Option<f64> {
        self.played
    }

    pub fn is_running(&self) -> bool {
        self.phase == Phase::Running
    }

    /// One output channel of the last `render` (port 0..16, ch 0..2), `n` frames.
    pub fn output(&self, port: usize, ch: usize, n: usize) -> &[f32] {
        let base = (port * 2 + ch) * self.max_block;
        &self.out[base..base + n.min(self.max_block)]
    }

    /// Render `n` (<= max_block) frames of every output from `src`, routed by `routes` (per source: 0 = off,
    /// 1..=16 = that output). Silence while priming. Real-time safe.
    ///
    /// `mix` = the editor's strips: a muted track's bus is silent, and MAIN is then built from the tracks that are left
    /// (obaudio::mix, as in the app); MASTER is MAIN's level. `meters` gets the peaks of what was played.
    pub fn render(&mut self, src: &mut impl FrameSource, routes: &[u8; SOURCES], mix: &Snapshot, meters: &Meters, n: usize) {
        let n = n.min(self.max_block);
        for port in 0..OUTPUTS * 2 {
            self.out[port * self.max_block..port * self.max_block + n].fill(0.0);
        }
        self.played = None;
        let Some(ratio) = self.steer(src) else { return };
        self.played = Some(src.position() as f64 - self.staged as f64 + self.rs[0].ahead());
        self.stage(src, n, ratio);
        let consumed = self.resample_all(routes, mix, n, ratio);
        let mut peaks = [0.0; CHANNELS];
        block_peaks(&self.staging, consumed, CHANNELS, &mut peaks);
        meters.note(&peaks, consumed);
        self.stats.frames_in += consumed as u64;
        // keep the unconsumed frames for the next block
        self.staging.copy_within(consumed * CHANNELS..self.staged * CHANNELS, 0);
        self.staged -= consumed;
    }

    /// Priming, backlog and the steered ratio. `None` = stay silent this block.
    fn steer(&mut self, src: &mut impl FrameSource) -> Option<f64> {
        let fill = src.available() as f64 + self.staged as f64;
        match self.phase {
            Phase::Priming => {
                if fill < self.target {
                    return None;
                }
                // start exactly on the target: the latency the host was told
                src.skip((fill - self.target).floor() as u64);
                self.phase = Phase::Running;
                Some(self.ctl.update(self.target))
            }
            Phase::Running => {
                if fill > backlog_limit(self.target, self.max_block) {
                    self.stats.backlogs += 1;
                    src.skip((fill - self.target).floor() as u64);
                    return Some(self.ctl.update(self.target));
                }
                Some(self.ctl.update(fill))
            }
        }
    }

    /// Top the staging area up to what `n` output frames at `ratio` can consume.
    fn stage(&mut self, src: &mut impl FrameSource, n: usize, ratio: f64) {
        let want = ((n as f64 * ratio).ceil() as usize + 4).min(self.stage_cap);
        if want > self.staged {
            let got = src.read_all(&mut self.staging[self.staged * CHANNELS..], want - self.staged);
            self.staged += got;
        }
    }

    /// Run every bus's resampler over the block and add it to its output. Returns the input frames consumed (the
    /// same for every bus: same ratio, same history length). A dry ring mid-block = an underrun: prime again.
    fn resample_all(&mut self, routes: &[u8; SOURCES], mix: &Snapshot, n: usize, ratio: f64) -> usize {
        let (staging, staged, mb) = (&self.staging, self.staged, self.max_block);
        let mut consumed = 0;
        let mut produced = n;
        for (s, rs) in self.rs.iter_mut().enumerate() {
            let left = SOURCE_LEFT[s];
            let mut cur = 0usize;
            let mut pull = || {
                (cur < staged).then(|| {
                    let row = &staging[cur * CHANNELS..(cur + 1) * CHANNELS];
                    let f = match s {
                        MAIN_SOURCE if mix.active => mix.frame(CHANNELS, |c| row[c], MAIN, &mut Check::default()),
                        MAIN_SOURCE => [row[left] * mix.master, row[left + 1] * mix.master],
                        t if t < TRACKS => [row[left] * mix.track[t], row[left + 1] * mix.track[t]],
                        _ => [row[left], row[left + 1]],
                    };
                    cur += 1;
                    f
                })
            };
            let port = routes[s] as usize;
            let mut made = 0;
            while made < n {
                let Some(f) = rs.next(ratio, &mut pull) else { break };
                if (1..=OUTPUTS).contains(&port) {
                    let base = (port - 1) * 2 * mb;
                    self.out[base + made] += f[0];
                    self.out[base + mb + made] += f[1];
                }
                made += 1;
            }
            consumed = cur;
            produced = made;
        }
        if produced < n {
            self.stats.underruns += 1;
            self.phase = Phase::Priming;
            for r in &mut self.rs {
                r.reset();
            }
            self.ctl = FillController::new(IN_RATE, self.host_rate, self.target);
            return self.staged; // drop what is left: priming starts from the ring again
        }
        consumed
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::routing::default_routes;
    use obaudio::mix::MixGains;

    /// A fake ring: frame `n` of channel `c` is `val(c, n)`; `produce` adds frames as the DN2 would.
    struct Fake {
        written: u64,
        pos: u64,
    }

    fn val(c: usize, n: u64) -> f32 {
        // a slow ramp per channel, distinct per channel
        ((n % 1000) as f32 / 1000.0) * 0.5 + c as f32 / 100.0
    }

    impl FrameSource for Fake {
        fn available(&self) -> u64 {
            self.written - self.pos
        }
        fn position(&self) -> u64 {
            self.pos
        }
        fn read_all(&mut self, out: &mut [f32], max: usize) -> usize {
            let n = (self.available() as usize).min(max).min(out.len() / CHANNELS);
            for k in 0..n {
                for c in 0..CHANNELS {
                    out[k * CHANNELS + c] = val(c, self.pos + k as u64);
                }
            }
            self.pos += n as u64;
            n
        }
        fn skip(&mut self, frames: u64) -> u64 {
            let n = frames.min(self.available());
            self.pos += n;
            n
        }
    }

    /// Every bus on an output of its own, 4 blocks after the start.
    fn played(mix: &MixGains, meters: &Meters) -> Vec<f32> {
        let mut routes = [0; SOURCES];
        (routes[0], routes[1], routes[16], routes[MAIN_SOURCE]) = (1, 2, 3, 4);
        let mut e = Engine::new(48_000.0, 256, 5);
        let mut src = Fake { written: 4096, pos: 0 };
        for _ in 0..4 {
            src.written += 256;
            e.render(&mut src, &routes, &mix.snapshot(), meters, 256);
        }
        (0..4).map(|port| e.output(port, 0, 256).iter().fold(0.0f32, |m, v| m.max(v.abs()))).collect()
    }

    #[test]
    fn a_muted_track_is_silent_on_its_output_and_gone_from_main() {
        let (mix, meters) = (MixGains::default(), Meters::default());
        let open = played(&mix, &meters);
        assert!(open.iter().all(|v| *v > 0.0), "{open:?}");
        assert!(meters.frames() > 0 && meters.take(2) > 0.0, "the strips' meters see the tracks");
        let mut gains = [1.0; TRACKS];
        gains[0] = 0.0;
        mix.set_tracks(gains);
        mix.set_stem(1.0);
        let muted = played(&mix, &meters);
        assert_eq!(muted[0], 0.0, "T1's own output");
        assert_eq!(muted[1..3], open[1..3], "T2 and IN play on");
        // each bus is the same ramp plus its channel's offset: T2's left is channel 4
        let ramp = muted[1] - val(4, 0);
        let all = (1..TRACKS).map(|t| 2 + 2 * t).chain([34, 36, 38]).map(|c| val(c, 0) + ramp).sum::<f32>();
        assert!((muted[3] - all).abs() / all < 0.05, "MAIN is the sum of the rest: {} against {all}", muted[3]);
        mix.set_master(0.0);
        let down = played(&mix, &meters);
        assert_eq!(down[3], 0.0, "MASTER is MAIN's level");
        assert_eq!(down[1], open[1], "and only MAIN's");
    }

    #[test]
    fn latency_is_the_target_plus_the_resampler() {
        // 48 kHz host, 256-frame blocks, 10 ms: 168 + 256 + 480 + 64 = 968 frames, + 2 = 970 samples
        assert_eq!(target_frames(256, 48_000.0, 10), 968.0);
        assert_eq!(latency_samples(256, 48_000.0, 10), 970);
        // 44.1 kHz: the input frames are converted to host samples
        let t = target_frames(512, 44_100.0, 32);
        assert_eq!(latency_samples(512, 44_100.0, 32), ((t + 2.0) * 44_100.0 / 48_000.0).round() as u32);
    }

    #[test]
    fn silent_while_priming_then_steady_with_unity_ratio() {
        let mut e = Engine::new(48_000.0, 256, 5);
        let mut src = Fake { written: 0, pos: 0 };
        let routes = default_routes();
        // the DN2 delivers 168 frames per 3.5 ms; the host pulls 256 per 5.33 ms
        let mut t_in = 0.0f64;
        let mut primed_at = None;
        for blk in 0..2000 {
            let t_out = blk as f64 * 256.0 / 48_000.0;
            while t_in <= t_out {
                src.written += 168;
                t_in += 168.0 / 48_000.0;
            }
            e.render(&mut src, &routes, &MixGains::default().snapshot(), &Meters::default(), 256);
            if e.is_running() && primed_at.is_none() {
                primed_at = Some(blk);
            }
        }
        assert!(primed_at.unwrap() < 10, "primed within a few blocks");
        assert_eq!(e.stats.underruns, 0);
        assert_eq!(e.stats.backlogs, 0);
        // the fill stays near the target
        let fill = src.available() as f64 + e.staged as f64;
        assert!((fill - e.target()).abs() < 300.0, "fill {fill} target {}", e.target());
        // MAIN (channels 0/1) is on Out 1 by default: a ramp of the right channel, not silence
        let o = e.output(0, 0, 256);
        assert!(o.iter().any(|&v| v != 0.0));
        let r = e.output(0, 1, 256);
        assert!((r[10] - o[10] - 0.01).abs() < 1e-3, "right = left + 1/100 (channel 1 vs 0)");
    }

    #[test]
    fn routing_sums_sources_on_a_shared_output_and_off_is_silent() {
        let mut e = Engine::new(48_000.0, 128, 2);
        let mut src = Fake { written: 4000, pos: 0 };
        let mut routes = [0u8; SOURCES];
        routes[0] = 3; // T1 (channels 2/3) -> Out 3
        routes[1] = 3; // T2 (channels 4/5) -> Out 3
        for _ in 0..3 {
            src.written += 128;
            e.render(&mut src, &routes, &MixGains::default().snapshot(), &Meters::default(), 128);
        }
        assert!(e.is_running());
        // Out 3 left = T1 L + T2 L = 2 x ramp + (2 + 4) / 100
        let o = e.output(2, 0, 128);
        let ramp_pair = o[50] - 0.06;
        assert!((0.0..=1.0).contains(&ramp_pair), "{}", o[50]);
        for port in [0, 1, 3, 15] {
            assert!(e.output(port, 0, 128).iter().all(|&v| v == 0.0), "port {port} silent");
        }
    }

    #[test]
    fn an_empty_ring_underruns_then_primes_again() {
        let mut e = Engine::new(48_000.0, 256, 2);
        let mut src = Fake { written: 2000, pos: 0 };
        let routes = default_routes();
        e.render(&mut src, &routes, &MixGains::default().snapshot(), &Meters::default(), 256);
        assert!(e.is_running());
        for _ in 0..10 {
            e.render(&mut src, &routes, &MixGains::default().snapshot(), &Meters::default(), 256); // nothing new arrives
        }
        assert!(e.stats.underruns >= 1);
        assert!(!e.is_running());
        src.written += 5000;
        e.render(&mut src, &routes, &MixGains::default().snapshot(), &Meters::default(), 256);
        assert!(e.is_running(), "primed again once the ring holds the target");
    }

    #[test]
    fn a_backlog_is_dropped_to_the_target() {
        let mut e = Engine::new(48_000.0, 256, 2);
        let mut src = Fake { written: 2000, pos: 0 };
        let routes = default_routes();
        e.render(&mut src, &routes, &MixGains::default().snapshot(), &Meters::default(), 256);
        src.written += 14_000; // the host stopped calling for ~300 ms
        e.render(&mut src, &routes, &MixGains::default().snapshot(), &Meters::default(), 256);
        assert_eq!(e.stats.backlogs, 1);
        let fill = src.available() as f64 + e.staged as f64;
        assert!(fill <= e.target() + 10.0, "fill {fill}");
    }

    #[test]
    fn drift_is_steered_at_44k1() {
        // DN2 300 ppm fast against a 44.1 kHz host with 512-frame blocks
        let mut e = Engine::new(44_100.0, 512, 10);
        let mut src = Fake { written: 0, pos: 0 };
        let routes = default_routes();
        let in_rate = 48_000.0 * 1.0003;
        let mut t_in = 0.0f64;
        // the fill the controller steers: at the start of each block, before it consumes; mean per third of the run
        let mut sums = [0.0f64; 3];
        let mut worst = 0.0f64;
        let blocks = 30_000;
        for blk in 0..blocks {
            let t_out = blk as f64 * 512.0 / 44_100.0;
            while t_in <= t_out {
                src.written += 168;
                t_in += 168.0 / in_rate;
            }
            let fill = src.available() as f64 + e.staged as f64;
            if blk >= blocks / 3 {
                worst = worst.max((fill - e.target()).abs());
            }
            sums[blk * 3 / blocks] += fill / (blocks / 3) as f64;
            e.render(&mut src, &routes, &MixGains::default().snapshot(), &Meters::default(), 512);
        }
        assert_eq!((e.stats.underruns, e.stats.backlogs), (0, 0));
        // bounded by one transfer (168) plus the controller's steady error for 300 ppm
        assert!(worst < 168.0 + 40.0, "fill wandered {worst} frames from {}", e.target());
        assert!((sums[2] - sums[1]).abs() < 5.0, "the mean fill does not grow: {sums:?}");
    }

    #[test]
    fn set_safety_changes_the_latency() {
        let mut e = Engine::new(48_000.0, 256, 10);
        let a = e.latency_samples();
        e.set_safety_ms(20);
        assert_eq!(e.latency_samples(), a + 480);
        assert!(!e.is_running());
    }
}
