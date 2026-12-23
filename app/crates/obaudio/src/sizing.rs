// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! How full the ring is kept (the fill target the controller steers to) and how big it is.
//!
//! The output callback pulls one output buffer's worth of input frames at a time; the source delivers a burst at a
//! time (one USB transfer = 168 frames, 3.5 ms). Just before a burst lands the fill is at its lowest. If a delivery
//! comes late by J (a stalled thread), the output keeps pulling for J more: the target must hold J of frames more.
//! So: target = burst + one output buffer (in input frames) + jitter + a small margin. The latency the ring adds is
//! about target / input rate.

/// Frames kept on top of the computed need (resampler look-ahead, callback timing noise).
pub const MARGIN_FRAMES: f64 = 64.0;
/// The ring never shrinks below the old fixed size (about 340 ms at 48 kHz).
pub const MIN_RING_FRAMES: usize = 16_384;
/// The output callback drops a backlog above this many targets (stream.rs): the ring must hold more than that.
pub const BACKLOG_TARGETS: f64 = 6.0;

/// The fill target in input frames.
pub fn ring_target(burst_frames: u32, out_buf_frames: u32, in_rate: f64, out_rate: f64, jitter_frames: u32) -> f64 {
    burst_frames as f64 + out_buf_frames as f64 * in_rate / out_rate + jitter_frames as f64 + MARGIN_FRAMES
}

/// Ring capacity for a source, before the output is known: room for the backlog rule with an output buffer of up
/// to 4,096 frames.
pub fn ring_capacity(burst_frames: u32, jitter_frames: u32) -> usize {
    let worst_target = ring_target(burst_frames, 4096, 1.0, 1.0, jitter_frames);
    ((worst_target * (BACKLOG_TARGETS + 2.0)) as usize).next_power_of_two().max(MIN_RING_FRAMES)
}

#[cfg(test)]
mod tests {
    use super::*;

    const RATE: f64 = 48_000.0;
    const BURST: u32 = 168; // 24 blocks x 7 frames = 3.5 ms

    /// A ring fed by bursts of `BURST` frames every 3.5 ms, drained by an output of `out_buf` frames at `out_rate`.
    /// Deliveries due during the stall [stall_at, stall_at + stall) all land at its end (the USB queue held them).
    /// The output primes as stream.rs does: first callback with fill >= target, trimmed to target. Returns the lowest
    /// fill seen just before a pull, minus the pull (negative = underrun), over the given phase of the output clock.
    fn simulate(target: f64, out_buf: u32, out_rate: f64, stall_at: f64, stall: f64, phase: f64) -> f64 {
        let p = BURST as f64 / RATE;
        let q = out_buf as f64 / out_rate;
        let pull = out_buf as f64 * RATE / out_rate;
        let end = stall_at + stall + 0.5;
        // a burst is complete at (n + 1) x P; inside the stall it lands at the stall's end
        let delivery = |n: u64| {
            let t = (n + 1) as f64 * p;
            if t >= stall_at && t < stall_at + stall {
                stall_at + stall
            } else {
                t
            }
        };
        let mut fill = 0.0f64;
        let mut primed = false;
        let mut worst = f64::MAX;
        let (mut n_in, mut next_out) = (0u64, phase * q);
        while next_out < end {
            if delivery(n_in) <= next_out {
                fill += BURST as f64;
                n_in += 1;
            } else {
                let (n, f) = pull_once(fill, target, pull, &mut primed);
                fill = f;
                worst = worst.min(n);
                next_out += q;
            }
        }
        worst
    }

    /// One output callback: (fill minus what it needs, the new fill). Unprimed callbacks need nothing.
    fn pull_once(fill: f64, target: f64, pull: f64, primed: &mut bool) -> (f64, f64) {
        let mut fill = fill;
        if !*primed {
            if fill < target {
                return (f64::MAX, fill);
            }
            fill = target;
            *primed = true;
        }
        let left = fill - pull;
        (left, left.max(0.0))
    }

    fn worst_over_phases(target: f64, out_buf: u32, out_rate: f64, stall: f64) -> f64 {
        (0..20)
            .flat_map(|ph| (0..7).map(move |s| (ph, s)))
            .map(|(ph, s)| simulate(target, out_buf, out_rate, 1.0 + s as f64 * 0.0005, stall, ph as f64 / 20.0))
            .fold(f64::MAX, f64::min)
    }

    #[test]
    fn target_formula() {
        // 168 + 512 x 48000 / 44100 + 1536 + 64
        let t = ring_target(BURST, 512, RATE, 44_100.0, 1536);
        assert!((t - (168.0 + 557.279 + 1536.0 + 64.0)).abs() < 0.01, "{t}");
        assert!((t / RATE * 1000.0 - 48.4).abs() < 0.1); // ms of ring latency with the 32 ms default
    }

    #[test]
    fn no_stall_never_underruns() {
        for (buf, rate) in [(512, 44_100.0), (512, 48_000.0), (128, 48_000.0), (1024, 44_100.0)] {
            let t = ring_target(BURST, buf, RATE, rate, 0);
            assert!(worst_over_phases(t, buf, rate, 0.0) >= 0.0, "buf {buf} @ {rate}");
        }
    }

    /// The default 32 ms allowance survives the 33.3 ms gap measured on 2026-12-17 (a stall of 29.8 ms + one transfer).
    #[test]
    fn default_jitter_absorbs_the_measured_worst_gap() {
        let jitter = (0.032 * RATE) as u32;
        for (buf, rate) in [(512, 44_100.0), (512, 48_000.0), (128, 48_000.0), (1024, 44_100.0)] {
            let t = ring_target(BURST, buf, RATE, rate, jitter);
            let w = worst_over_phases(t, buf, rate, 0.0298);
            assert!(w >= 0.0, "buf {buf} @ {rate}: short by {w}");
        }
    }

    /// The old target (no jitter allowance) underruns on the 9.7 ms gap measured with 4 in flight (2026-12-17,
    /// WH-1000XM4 44.1 kHz buffer 512): the measured underrun, reproduced; and a 10 ms allowance absorbs it.
    #[test]
    fn old_target_underruns_on_a_10_ms_gap() {
        let old = ring_target(BURST, 512, RATE, 44_100.0, 0);
        assert!(worst_over_phases(old, 512, 44_100.0, 0.0097 - 0.0035) < 0.0);
        let ten = ring_target(BURST, 512, RATE, 44_100.0, 480);
        assert!(worst_over_phases(ten, 512, 44_100.0, 0.0097) >= 0.0);
    }

    #[test]
    fn a_stall_beyond_the_allowance_does_underrun() {
        let t = ring_target(BURST, 512, RATE, 44_100.0, 480); // 10 ms
        assert!(worst_over_phases(t, 512, 44_100.0, 0.040) < 0.0);
    }

    #[test]
    fn capacity_holds_the_backlog_rule() {
        for jitter in [0, 1536, (0.5 * RATE) as u32] {
            // 0, the 32 ms default, the 500 ms maximum
            let cap = ring_capacity(BURST, jitter);
            assert!(cap >= MIN_RING_FRAMES && cap.is_power_of_two());
            assert!(cap as f64 > ring_target(BURST, 4096, RATE, RATE, jitter) * BACKLOG_TARGETS, "jitter {jitter}");
        }
        // the default: 64 Ki frames = 512 KiB of stereo f32
        assert_eq!(ring_capacity(BURST, 1536), 65_536);
    }
}
