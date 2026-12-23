// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Streaming stereo resampler (4-point Catmull-Rom cubic interpolation) and the
//! ring-fill rate controller that keeps the input and output clocks in step.
//!
//! The resampler is pull based: `next` asks a closure for input frames only when
//! it needs them, so it works directly on top of a lock-free ring buffer. It never
//! allocates. Its intrinsic delay is 2 input frames (the interpolation window).
//! Catmull-Rom is a cubic interpolator: far better than linear, but without a
//! low-pass filter, so large downward rate changes (96k -> 44.1k) would alias.
//! The DN2 runs at 48 kHz and outputs are 44.1/48/96 kHz, where this is adequate.

pub type Frame = [f32; 2];

/// Intrinsic delay of the interpolator, in input frames.
pub const RESAMPLER_DELAY_FRAMES: f64 = 2.0;

#[derive(Debug, Clone)]
pub struct Resampler {
    hist: [Frame; 4],
    /// Position between hist[1] and hist[2], in [0, 1).
    frac: f64,
    /// Input frames to consume before the next output can be produced.
    need: u32,
}

impl Default for Resampler {
    fn default() -> Self {
        Self::new()
    }
}

impl Resampler {
    pub fn new() -> Self {
        Self { hist: [[0.0; 2]; 4], frac: 0.0, need: 4 }
    }

    /// Where the next output frame lies, in input frames from the next one to be pulled (negative: already pulled).
    pub fn ahead(&self) -> f64 {
        self.need as f64 + self.frac - 3.0
    }

    /// Forget all history (used after an underrun or a device change).
    pub fn reset(&mut self) {
        *self = Self::new();
    }

    /// Produce one output frame. `ratio` = input frames consumed per output frame
    /// (in_rate / out_rate). Returns None if `pull` ran dry; state is kept, so the
    /// call can simply be repeated once more input is available.
    #[inline]
    pub fn next<F: FnMut() -> Option<Frame>>(&mut self, ratio: f64, pull: &mut F) -> Option<Frame> {
        while self.need > 0 {
            let f = pull()?;
            self.hist = [self.hist[1], self.hist[2], self.hist[3], f];
            self.need -= 1;
        }
        let t = self.frac as f32;
        let out = [
            catmull_rom(self.hist[0][0], self.hist[1][0], self.hist[2][0], self.hist[3][0], t),
            catmull_rom(self.hist[0][1], self.hist[1][1], self.hist[2][1], self.hist[3][1], t),
        ];
        self.frac += ratio;
        let whole = self.frac.floor();
        self.frac -= whole;
        self.need = whole as u32;
        Some(out)
    }
}

#[inline]
fn catmull_rom(y0: f32, y1: f32, y2: f32, y3: f32, t: f32) -> f32 {
    let a = -0.5 * y0 + 1.5 * y1 - 1.5 * y2 + 0.5 * y3;
    let b = y0 - 2.5 * y1 + 2.0 * y2 - 0.5 * y3;
    let c = -0.5 * y0 + 0.5 * y2;
    ((a * t + b) * t + c) * t + y1
}

/// Turns the smoothed ring fill into a resampling ratio: a ring that is fuller than
/// the target is drained a little faster, an emptier one a little slower. This
/// absorbs the clock difference between two audio devices (tens of ppm up to a
/// few hundred) without ever dropping or repeating a block.
#[derive(Debug, Clone)]
pub struct FillController {
    nominal: f64,
    target: f64,
    avg: f64,
    smooth: f64,
    gain: f64,
    max_adjust: f64,
}

impl FillController {
    pub fn new(in_rate: f64, out_rate: f64, target_frames: f64) -> Self {
        Self { nominal: in_rate / out_rate, target: target_frames, avg: target_frames, smooth: 0.05, gain: 0.02, max_adjust: 0.005 }
    }

    pub fn nominal_ratio(&self) -> f64 {
        self.nominal
    }

    pub fn target(&self) -> f64 {
        self.target
    }

    /// Feed the current ring fill (frames); returns the ratio to use for this block.
    pub fn update(&mut self, fill_frames: f64) -> f64 {
        self.avg += self.smooth * (fill_frames - self.avg);
        let e = (self.avg - self.target) / self.target.max(1.0);
        let adj = (e * self.gain).clamp(-self.max_adjust, self.max_adjust);
        self.nominal * (1.0 + adj)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(rs: &mut Resampler, ratio: f64, input: &[Frame], n_out: usize) -> Vec<Frame> {
        let mut i = 0;
        let mut pull = || {
            let f = input.get(i).copied();
            i += 1;
            f
        };
        let mut out = Vec::new();
        for _ in 0..n_out {
            match rs.next(ratio, &mut pull) {
                Some(f) => out.push(f),
                None => break,
            }
        }
        out
    }

    #[test]
    fn unity_ratio_is_exact_identity() {
        let input: Vec<Frame> = (0..64).map(|i| [i as f32 * 0.01, -(i as f32) * 0.02]).collect();
        let mut rs = Resampler::new();
        let out = run(&mut rs, 1.0, &input, 60);
        assert!(out.len() >= 59);
        for (k, f) in out.iter().enumerate() {
            assert_eq!(*f, input[k + 1], "frame {k}");
        }
    }

    #[test]
    fn dc_is_preserved_at_any_ratio() {
        for ratio in [48000.0 / 44100.0, 44100.0 / 48000.0, 0.5, 2.0, 1.0003] {
            let input = vec![[0.25f32, -0.5]; 4000];
            let mut rs = Resampler::new();
            let out = run(&mut rs, ratio, &input, 3000);
            assert!(out.len() > 1000);
            for f in &out {
                assert!((f[0] - 0.25).abs() < 1e-5 && (f[1] + 0.5).abs() < 1e-5);
            }
        }
    }

    #[test]
    fn output_count_follows_ratio() {
        let input = vec![[0.0f32; 2]; 48000];
        let mut rs = Resampler::new();
        let out = run(&mut rs, 48000.0 / 44100.0, &input, usize::MAX);
        // 48000 input frames at 48k -> about 44100 output frames at 44.1k
        assert!((out.len() as i64 - 44100).abs() < 10, "got {}", out.len());
    }

    #[test]
    fn sine_keeps_its_frequency_and_amplitude_48k_to_44k1() {
        let f = 1000.0f64;
        let input: Vec<Frame> = (0..48000)
            .map(|n| {
                let s = (2.0 * std::f64::consts::PI * f * n as f64 / 48000.0).sin() as f32 * 0.5;
                [s, s]
            })
            .collect();
        let mut rs = Resampler::new();
        let out = run(&mut rs, 48000.0 / 44100.0, &input, usize::MAX);
        // compare with the ideal sine sampled at 44.1k (the interpolator runs 2 input frames behind)
        let mut max_err = 0.0f32;
        for (k, o) in out.iter().enumerate().skip(8).take(40000) {
            let t_in = 1.0 + k as f64 * 48000.0 / 44100.0; // position in input frames (first output = input frame 1)
            let ideal = (2.0 * std::f64::consts::PI * f * t_in / 48000.0).sin() as f32 * 0.5;
            max_err = max_err.max((o[0] - ideal).abs());
        }
        assert!(max_err < 2e-3, "max error {max_err}");
    }

    #[test]
    fn starved_input_keeps_state_and_resumes() {
        let input: Vec<Frame> = (0..40).map(|i| [i as f32, i as f32]).collect();
        let mut rs = Resampler::new();
        let mut a = run(&mut rs, 1.0, &input[..20], 100);
        let b = run(&mut rs, 1.0, &input[20..], 100);
        a.extend(b);
        for (k, f) in a.iter().enumerate() {
            assert_eq!(f[0], (k + 1) as f32);
        }
        assert!(a.len() >= 35);
    }

    #[test]
    fn controller_nominal_when_on_target() {
        let mut c = FillController::new(48000.0, 44100.0, 1000.0);
        let r = c.update(1000.0);
        assert!((r - 48000.0 / 44100.0).abs() < 1e-12);
    }

    #[test]
    fn controller_direction_and_clamp() {
        let mut c = FillController::new(48000.0, 48000.0, 1000.0);
        let mut r = 1.0;
        for _ in 0..500 {
            r = c.update(5000.0);
        }
        assert!(r > 1.0 && r <= 1.005 + 1e-9);
        let mut c = FillController::new(48000.0, 48000.0, 1000.0);
        for _ in 0..500 {
            r = c.update(0.0);
        }
        assert!(r < 1.0 && r >= 0.995 - 1e-9);
    }

    /// Producer clock 300 ppm faster than the consumer: with the controller the fill
    /// stays bounded; without it the ring would grow without limit.
    #[test]
    fn controller_absorbs_clock_drift() {
        let in_rate = 48000.0 * 1.0003;
        let out_rate = 48000.0;
        let block = 512.0;
        let mut c = FillController::new(in_rate, out_rate, 1000.0);
        let mut fill = 1000.0f64;
        let mut worst: f64 = 0.0;
        for blk in 0..20000 {
            // one output block of 512 frames at out_rate
            let ratio = c.update(fill);
            fill -= block * ratio;
            // input produced during the same wall time
            fill += block * in_rate / out_rate;
            if blk > 5000 {
                worst = worst.max((fill - 1000.0).abs());
            }
        }
        assert!(worst < 200.0, "fill wandered {worst} frames from target");
    }
}
