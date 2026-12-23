// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! Peak levels of the DN2's 42 input channels, written by the audio callbacks and read by the UI.
//! No allocation, no lock: one relaxed atomic per channel (the f32 bits of a non-negative peak order like the
//! values, so `fetch_max` keeps the highest) and a frame counter that tells the reader the audio is running.

use obusb::audio::IN_CHANNELS;
use std::sync::atomic::{AtomicU32, AtomicU64, Ordering::Relaxed};

pub struct Meters {
    peaks: [AtomicU32; IN_CHANNELS],
    frames: AtomicU64,
}

impl Default for Meters {
    fn default() -> Self {
        Meters { peaks: std::array::from_fn(|_| AtomicU32::new(0)), frames: AtomicU64::new(0) }
    }
}

impl Meters {
    /// Audio thread: the peaks of one block (`frames` frames) per channel.
    #[inline]
    pub fn note(&self, peaks: &[f32; IN_CHANNELS], frames: usize) {
        for (slot, p) in self.peaks.iter().zip(peaks) {
            slot.fetch_max(p.to_bits(), Relaxed);
        }
        self.frames.fetch_add(frames as u64, Relaxed);
    }

    /// UI: the highest peak of channel `ch` since the last take (and reset it).
    pub fn take(&self, ch: usize) -> f32 {
        self.peaks.get(ch).map_or(0.0, |s| f32::from_bits(s.swap(0, Relaxed)))
    }

    /// Frames seen since the start: it grows while audio flows.
    pub fn frames(&self) -> u64 {
        self.frames.load(Relaxed)
    }
}

/// The per-channel absolute peaks of `n` interleaved frames of `stride` channels (the first 42 channels).
#[inline]
pub fn block_peaks(samples: &[f32], n: usize, stride: usize, out: &mut [f32; IN_CHANNELS]) {
    let chs = stride.min(IN_CHANNELS);
    for k in 0..n {
        let row = &samples[k * stride..k * stride + chs];
        for (o, s) in out.iter_mut().zip(row) {
            *o = o.max(s.abs());
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn block_peaks_take_the_largest_magnitude_per_channel() {
        let mut s = vec![0.0f32; 3 * IN_CHANNELS];
        s[2] = 0.25;
        s[IN_CHANNELS + 2] = -0.75;
        s[2 * IN_CHANNELS + 41] = 0.5;
        let mut p = [0.0; IN_CHANNELS];
        block_peaks(&s, 3, IN_CHANNELS, &mut p);
        assert_eq!((p[2], p[41], p[0]), (0.75, 0.5, 0.0));
    }

    #[test]
    fn take_returns_the_peak_once_and_the_frame_counter_grows() {
        let m = Meters::default();
        let mut p = [0.0; IN_CHANNELS];
        p[3] = 0.5;
        m.note(&p, 7);
        p[3] = 0.25;
        m.note(&p, 7);
        assert_eq!(m.take(3), 0.5);
        assert_eq!(m.take(3), 0.0);
        assert_eq!(m.frames(), 14);
    }
}
